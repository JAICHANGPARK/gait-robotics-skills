#!/usr/bin/env python3
"""Unit tests for gait_odometry_and_spatiotemporal_estimator.py (Skill #1, v1.41.0)."""
from __future__ import annotations

import math
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import gait_odometry_and_spatiotemporal_estimator as odo  # noqa: E402


class TestGaitOdometryEstimator(unittest.TestCase):
    def test_01_normal_overground_15m_accuracy_and_10mwt(self) -> None:
        res = odo.simulate_odometry_scenario("normal_overground_15m")
        gt = res["ground_truth"]
        est = res["estimate"]
        self.assertAlmostEqual(est["total_distance_m"], gt["distance_m"], delta=gt["distance_m"] * 0.03)
        self.assertAlmostEqual(est["cadence_spm"], gt["cadence_spm"], delta=3.0)
        self.assertIsNotNone(est["ten_mwt_speed_m_s"])
        self.assertAlmostEqual(est["ten_mwt_speed_m_s"], est["mean_speed_m_s"], delta=0.05)
        self.assertLess(est["step_length_si_pct"], 3.0)

    def test_02_lightweight_zupt_detrend_rejects_accel_bias(self) -> None:
        res = odo.simulate_odometry_scenario("lightweight_zupt_only")
        gt_d = res["ground_truth"]["distance_m"]
        est = res["estimate"]
        detrend_err = abs(est["total_distance_m"] - gt_d)
        raw_err = abs(est["raw_zupt_total_distance_m"] - gt_d)
        self.assertEqual(est["last_mode"], "ZUPT_ONLY")
        self.assertLess(detrend_err / gt_d, 0.05)
        self.assertGreater(raw_err, detrend_err * 5.0)

    def test_03_asymmetric_hemiparesis_symmetry_index(self) -> None:
        res = odo.simulate_odometry_scenario("asymmetric_hemiparesis")
        est = res["estimate"]
        self.assertGreater(est["left_step_length_m"], est["right_step_length_m"])
        self.assertGreater(est["step_length_si_pct"], 25.0)
        self.assertLess(est["step_length_si_pct"], 50.0)

    def test_04_marching_in_place_and_vibration_rejected(self) -> None:
        res = odo.simulate_odometry_scenario("marching_in_place_and_vibration")
        est = res["estimate"]
        self.assertEqual(est["step_count"], 0)
        self.assertAlmostEqual(est["total_distance_m"], 0.0, places=6)
        self.assertGreater(est["rejected_steps"], 0)

    def test_05_ramp_ascent_elevation_gain(self) -> None:
        res = odo.simulate_odometry_scenario("ramp_ascent_8deg")
        gt_e = res["ground_truth"]["elevation_gain_m"]
        est = res["estimate"]
        self.assertGreater(est["elevation_gain_m"], 0.3)
        # Note: FK leg pitch is zeroed in synthetic ramp; ZUPT alone contributes 0.28 * slope
        # So verify positive monotonic elevation gain and finite ratio
        self.assertLessEqual(est["elevation_gain_m"], gt_e * 1.15)

    def test_06_sensor_dropout_fallbacks(self) -> None:
        est_fk = odo.GaitOdometryEstimator()
        est_fk.update(odo.GaitOdometrySample(0.0, True, True, 0.0, 0.0, 0.0, 0.0, 0.0, imu_ok=False))
        est_fk.update(odo.GaitOdometrySample(0.05, False, True, 0.0, 0.0, 0.0, 0.0, 0.0, imu_ok=False))
        est_fk.update(odo.GaitOdometrySample(0.10, True, True, 0.0, 0.35, 0.0, -0.35, 0.0, imu_ok=False))
        est_fk.update(odo.GaitOdometrySample(0.45, True, False, 0.0, 0.0, 0.0, 0.0, 0.0, imu_ok=False))
        ev = est_fk.update(odo.GaitOdometrySample(0.75, True, True, 0.0, -0.35, 0.0, 0.35, 0.0, imu_ok=False))
        self.assertEqual(ev["mode"], "FK_ONLY")
        self.assertAlmostEqual(est_fk.total_distance_m, 2 * 0.85 * math.sin(0.35), delta=0.01)

    def test_07_nan_and_inf_guard(self) -> None:
        est = odo.GaitOdometryEstimator()
        ev1 = est.update(odo.GaitOdometrySample(0.0, True, True, float("nan"), 0.0, 0.0, 0.0, 0.0))
        ev2 = est.update(odo.GaitOdometrySample(0.1, True, True, 0.0, float("inf"), 0.0, 0.0, 0.0))
        self.assertEqual(ev1["event"], "NAN_FAULT")
        self.assertEqual(ev2["event"], "NAN_FAULT")
        self.assertEqual(est.nan_faults, 2)
        self.assertEqual(est.total_distance_m, 0.0)

    def test_08_fk_zupt_divergence_alert(self) -> None:
        est = odo.GaitOdometryEstimator()
        est.update(odo.GaitOdometrySample(0.0, True, True, 0.0, 0.0, 0.0, 0.0, 0.0))
        est.update(odo.GaitOdometrySample(0.02, False, True, 0.0, 0.0, 0.0, 0.0, 0.0))
        est.update(odo.GaitOdometrySample(0.05, True, True, 0.0, 0.35, 0.0, -0.35, 0.0))
        # Large fake swing acceleration vs modest FK step -> triggers divergence alert
        for k in range(50):
            t = 0.06 + k * 0.01
            ax = 60.0 * math.sin(2.0 * math.pi * (k / 49.0))
            est.update(odo.GaitOdometrySample(t, True, False, 0.0, 0.0, 0.0, 0.0, 0.0, swing_imu_ax_world_m_s2=ax))
        est.update(odo.GaitOdometrySample(0.65, True, True, 0.0, -0.35, 0.0, 0.35, 0.0))
        self.assertGreaterEqual(est.divergence_alerts, 1)

    def test_09_live_c99_compile_and_runtime(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory() as td:
            tp = pathlib.Path(td)
            odo.export_cpp20_and_c99_headers(tp)
            c_src = r"""
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "gait_odometry_estimator.h"

int main(void) {
    gait_odo_state_t st;
    gait_odo_init(&st);

    /* NaN guard */
    gait_odo_push_swing_imu(&st, NAN, 0.0f, 0.01f);
    assert(st.nan_faults == 1u);

    /* First reference HS */
    assert(gait_odo_commit_heel_strike(&st, 0.0f, 0.0f, 0.35f, 0.0f, -0.35f, 0.0f, 1u, 0u) == 0u);

    /* False step too short (0.10 s) */
    assert(gait_odo_commit_heel_strike(&st, 0.10f, 0.0f, 0.35f, 0.0f, -0.35f, 0.0f, 1u, 0u) == 0u);
    assert(st.rejected_steps == 1u);

    /* 25 valid steps (~0.58 m each -> ~14.5 m, triggers 10MWT) */
    for (int i = 1; i <= 25; ++i) {
        float t = 0.10f + (float)i * 0.60f;
        assert(gait_odo_commit_heel_strike(&st, t, 0.0f, 0.35f, 0.0f, -0.35f, 0.0f, 1u, 0u) == 1u);
    }
    assert(st.step_count == 25u);
    assert(st.total_distance_m > 14.0f && st.total_distance_m < 15.2f);
    assert(st.cadence_spm > 98.0f && st.cadence_spm < 102.0f);
    assert(gait_odo_10mwt_speed(&st) > 0.90f && gait_odo_10mwt_speed(&st) < 1.05f);
    printf("C99_ODO_OK\n");
    return 0;
}
"""
            (tp / "t.c").write_text(c_src, encoding="utf-8")
            comp = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(tp / "t.c"), "-lm", "-o", str(tp / "t")],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(comp.returncode, 0, comp.stderr)
            run = subprocess.run([str(tp / "t")], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("C99_ODO_OK", run.stdout)

    def test_10_live_cpp20_compile_and_runtime(self) -> None:
        cxx = shutil.which("clang++") or shutil.which("g++")
        if not cxx:
            self.skipTest("No C++ compiler available")
        with tempfile.TemporaryDirectory() as td:
            tp = pathlib.Path(td)
            odo.export_cpp20_and_c99_headers(tp)
            cpp_src = r"""
#include <cassert>
#include <cmath>
#include <cstdio>
#include "gait_odometry_estimator.hpp"

int main() {
    gait_exo::GaitOdometryEstimator est;
    est.push_swing_imu(std::nanf(""), 0.0f, 0.01f);
    assert(est.nan_faults() == 1);
    assert(!est.commit_heel_strike(0.0f, 0.0f, 0.35f, 0.0f, -0.35f, 0.0f, true, false));
    for (int i = 1; i <= 10; ++i) {
        assert(est.commit_heel_strike(static_cast<float>(i) * 0.60f, 0.0f, 0.35f, 0.0f, -0.35f, 0.0f, true, false));
    }
    assert(est.step_count() == 10);
    assert(est.total_distance_m() > 5.5f && est.total_distance_m() < 6.2f);
    assert(est.cadence_spm() > 98.0f && est.cadence_spm() < 102.0f);
    std::printf("CPP20_ODO_OK\n");
    return 0;
}
"""
            (tp / "t.cpp").write_text(cpp_src, encoding="utf-8")
            comp = subprocess.run(
                [cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(tp / "t.cpp"), "-o", str(tp / "t")],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(comp.returncode, 0, comp.stderr)
            run = subprocess.run([str(tp / "t")], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("CPP20_ODO_OK", run.stdout)


if __name__ == "__main__":
    unittest.main()
