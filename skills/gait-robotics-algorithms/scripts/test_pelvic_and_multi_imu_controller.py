#!/usr/bin/env python3
"""Unit tests for pelvic-driven gait intent, hip-hiking compensation & multi-IMU fusion."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pelvic_and_multi_imu_gait_controller as pmig  # noqa: E402


class TestPelvicAndMultiImuController(unittest.TestCase):
    def test_trunk_pelvis_separation(self) -> None:
        q_s1 = pmig.rpy_to_quat(0.0, math.radians(6.0), 0.0)
        q_t8 = pmig.rpy_to_quat(0.0, math.radians(18.0), 0.0)
        res = pmig.separate_trunk_and_pelvis(q_s1, q_t8)
        self.assertFalse(res["single_imu_lumbar_uncertainty"])
        self.assertEqual(res["gain_scale"], 1.0)
        self.assertAlmostEqual(math.degrees(res["pelvis_rpy_rad"][1]), 6.0, delta=0.05)
        self.assertAlmostEqual(math.degrees(res["lumbar_rpy_rad"][1]), 12.0, delta=0.05)

        single = pmig.separate_trunk_and_pelvis(q_s1, None)
        self.assertTrue(single["single_imu_lumbar_uncertainty"])
        self.assertEqual(single["gain_scale"], 0.85)

    def test_pelvic_intent_trigger_and_debounce(self) -> None:
        trig = pmig.PelvicIntentTrigger()
        # Short 40 ms burst should NOT trigger
        for _ in range(8):
            r = trig.step(math.radians(6.0), math.radians(-4.0), math.radians(4.0), 0.3, 500.0, 200.0, 0.005)
            self.assertEqual(r["intent_event"], "NONE")
            self.assertEqual(r["pelvic_compliance_scale"], 1.0)

        # Reset via neutral posture
        trig.step(0.0, 0.0, 0.0, 0.0, 350.0, 350.0, 0.005)

        # Sustained 90 ms pelvic cue triggers STEP_INTENT_RIGHT and releases compliance
        events = []
        last = {}
        for _ in range(18):
            last = trig.step(math.radians(6.0), math.radians(-4.0), math.radians(4.0), 0.3, 520.0, 200.0, 0.005)
            events.append(last["intent_event"])
        self.assertIn("STEP_INTENT_RIGHT", events)
        self.assertEqual(last["pelvic_compliance_scale"], 0.25)
        self.assertTrue(last["refractory_active"])

        # During refractory lockout (<450 ms), cannot double-trigger
        for _ in range(40):
            r2 = trig.step(math.radians(6.0), math.radians(-4.0), math.radians(4.0), 0.3, 520.0, 200.0, 0.005)
            self.assertEqual(r2["intent_event"], "NONE")

    def test_hip_hiking_and_circumduction_boost(self) -> None:
        comp = pmig.PelvicCompensationController()
        norm = comp.step(0.75, math.radians(2.0), math.radians(3.0), math.radians(2.0), dt_s=0.005)
        self.assertFalse(norm["compensation_detected"])
        self.assertEqual(norm["delta_tau_hip_flex_nm"], 0.0)
        self.assertEqual(norm["delta_tau_knee_flex_nm"], 0.0)
        self.assertEqual(norm["delta_tau_ankle_df_nm"], 0.0)

        last = {}
        for _ in range(30):
            last = comp.step(0.75, math.radians(9.0), math.radians(12.0), math.radians(11.0), dt_s=0.005)
        self.assertTrue(last["compensation_detected"])
        self.assertGreater(last["delta_tau_hip_flex_nm"], 0.0)
        self.assertLessEqual(last["delta_tau_hip_flex_nm"], 22.0)
        self.assertLessEqual(last["delta_tau_knee_flex_nm"], 18.0)
        self.assertLessEqual(last["delta_tau_ankle_df_nm"], 12.0)
        self.assertLess(last["anti_fight_pelvic_pd_scale"], 1.0)

    def test_encoder_vs_multi_imu_mismatch_fallback(self) -> None:
        fusion = pmig.DistributedJointImuFusion()
        q_p = pmig.rpy_to_quat(0.0, 0.0, 0.0)
        q_t = pmig.rpy_to_quat(0.0, math.radians(20.0), 0.0)
        q_s = pmig.rpy_to_quat(0.0, math.radians(50.0), 0.0)
        q_f = pmig.rpy_to_quat(0.0, math.radians(45.0), 0.0)

        ok = fusion.step(q_p, q_t, q_s, q_f, math.radians(21.0), math.radians(30.0), math.radians(-5.0), dt_s=0.005)
        self.assertEqual(ok["fault"], "OK")
        self.assertEqual(ok["torque_cap_scale"], 1.0)

        # Inject 12 deg encoder slip over 60 ms
        last = {}
        for _ in range(12):
            last = fusion.step(q_p, q_t, q_s, q_f, math.radians(32.0), math.radians(30.0), math.radians(-5.0), dt_s=0.005)
        self.assertEqual(last["fault"], "ENCODER_IMU_MISMATCH")
        self.assertTrue(last["using_imu_fallback"])
        self.assertEqual(last["torque_cap_scale"], 0.40)
        self.assertAlmostEqual(last["q_hip_rad"], math.radians(20.0), delta=0.01)

    def test_world_frame_gravity_compensation_with_pelvic_tilt(self) -> None:
        fusion = pmig.DistributedJointImuFusion()
        q_p = pmig.rpy_to_quat(0.0, math.radians(15.0), 0.0)
        q_t = pmig.rpy_to_quat(0.0, math.radians(25.0), 0.0)
        q_s = pmig.rpy_to_quat(0.0, math.radians(55.0), 0.0)
        q_f = pmig.rpy_to_quat(0.0, math.radians(50.0), 0.0)
        res = fusion.step(q_p, q_t, q_s, q_f, math.radians(10.0), math.radians(30.0), math.radians(-5.0), dt_s=0.005)

        l_t, l_s, m_t, m_s, c = 0.43, 0.42, 7.5, 3.5, 0.433
        exp_knee = m_s * pmig.G_ACCEL * (l_s * c) * math.sin(math.radians(55.0))
        exp_hip = m_t * pmig.G_ACCEL * (l_t * c) * math.sin(math.radians(25.0)) + m_s * pmig.G_ACCEL * (
            l_t * math.sin(math.radians(25.0)) + (l_s * c) * math.sin(math.radians(55.0))
        )
        self.assertAlmostEqual(res["tau_g_knee_world_nm"], exp_knee, delta=0.01)
        self.assertAlmostEqual(res["tau_g_hip_world_nm"], exp_hip, delta=0.01)
        self.assertGreater(abs(res["tau_g_hip_world_nm"] - res["tau_g_hip_vertical_ref_nm"]), 5.0)

    def test_nan_safety_guard(self) -> None:
        sep = pmig.separate_trunk_and_pelvis((float("nan"), 0.0, 0.0, 1.0))
        self.assertTrue(sep["nan_fault"])
        self.assertEqual(sep["gain_scale"], 0.0)

        trig = pmig.PelvicIntentTrigger()
        it = trig.step(float("nan"), 0.0, 0.0, 0.0, 500.0, 200.0, 0.005)
        self.assertTrue(it["nan_fault"])
        self.assertEqual(it["intent_event"], "NONE")

        comp = pmig.PelvicCompensationController()
        cp = comp.step(0.75, float("inf"), 0.0, 0.0, 0.005)
        self.assertTrue(cp["nan_fault"])
        self.assertEqual(cp["delta_tau_hip_flex_nm"], 0.0)

        fusion = pmig.DistributedJointImuFusion()
        fr = fusion.step((1.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), float("nan"), 0.0, 0.0, 0.005)
        self.assertEqual(fr["torque_cap_scale"], 0.0)
        self.assertTrue(fr["using_imu_fallback"])

    def test_cli_demo_and_json_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            rc = pmig.main(["--demo", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            rep = json.loads((out_dir / "pelvic_multi_imu_report.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(rep["trunk_pelvis_separation"]["lumbar_flex_deg"], 12.0, delta=0.1)
            self.assertTrue((out_dir / "pelvic_multi_imu_gait.h").is_file())
            self.assertTrue((out_dir / "pelvic_multi_imu_gait.hpp").is_file())

    def test_c99_and_cpp20_live_compile_and_parity(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        cxx = shutil.which("clang++") or shutil.which("g++")
        if not cc or not cxx:
            self.skipTest("No C/C++ compiler available")

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            pmig.emit_c99_header(tdir / "pelvic_multi_imu_gait.h")
            pmig.emit_cpp20_header(tdir / "pelvic_multi_imu_gait.hpp")

            c_src = tdir / "check.c"
            c_src.write_text(
                r"""#include <assert.h>
#include <math.h>
#include "pelvic_multi_imu_gait.h"
int main(void) {
    pmig_state_t st;
    pmig_init(&st);
    pmig_output_t out;
    int triggered = 0;
    for (int i = 0; i < 20; ++i) {
        out = pmig_step(&st, 5.5f * PMIG_DEG_TO_RAD, -4.0f * PMIG_DEG_TO_RAD, 520.0f, 200.0f,
                        0.75f, 9.5f * PMIG_DEG_TO_RAD, 10.5f * PMIG_DEG_TO_RAD,
                        25.0f * PMIG_DEG_TO_RAD, 55.0f * PMIG_DEG_TO_RAD,
                        10.0f * PMIG_DEG_TO_RAD, 10.0f * PMIG_DEG_TO_RAD, 0.005f);
        if (out.intent == PMIG_INTENT_RIGHT) triggered = 1;
    }
    assert(triggered == 1);
    assert(fabsf(out.pelvic_compliance_scale - 0.25f) < 0.01f);
    assert(out.delta_tau_hip_nm > 0.0f && out.delta_tau_hip_nm <= 22.0f);
    assert(out.torque_cap_scale == 1.0f);
    assert(fabsf(out.tau_g_knee_world_nm - (3.5f * 9.80665f * 0.42f * 0.433f * sinf(55.0f * PMIG_DEG_TO_RAD))) < 0.02f);
    for (int i = 0; i < 12; ++i) {
        out = pmig_step(&st, 0.0f, 0.0f, 350.0f, 350.0f, 0.2f, 0.0f, 0.0f,
                        0.0f, 0.0f, 25.0f * PMIG_DEG_TO_RAD, 10.0f * PMIG_DEG_TO_RAD, 0.005f);
    }
    assert(out.encoder_imu_mismatch == 1U && fabsf(out.torque_cap_scale - 0.40f) < 0.01f);
    return 0;
}
""",
                encoding="utf-8",
            )
            subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_src), "-lm", "-o", str(tdir / "check_c")], check=True)
            subprocess.run([str(tdir / "check_c")], check=True)

            cpp_src = tdir / "check.cpp"
            cpp_src.write_text(
                r"""#include <cassert>
#include <cmath>
#include "pelvic_multi_imu_gait.hpp"
int main() {
    gait_pelvic::PelvicMultiImuController ctrl;
    gait_pelvic::Output out{};
    bool triggered = false;
    for (int i = 0; i < 20; ++i) {
        out = ctrl.step(5.5f * gait_pelvic::kDeg2Rad, -4.0f * gait_pelvic::kDeg2Rad, 520.0f, 200.0f,
                        0.75f, 9.5f * gait_pelvic::kDeg2Rad, 10.5f * gait_pelvic::kDeg2Rad,
                        25.0f * gait_pelvic::kDeg2Rad, 55.0f * gait_pelvic::kDeg2Rad,
                        10.0f * gait_pelvic::kDeg2Rad, 10.0f * gait_pelvic::kDeg2Rad, 0.005f);
        if (out.intent == gait_pelvic::StepIntent::Right) triggered = true;
    }
    assert(triggered);
    assert(std::fabs(out.pelvic_compliance_scale - 0.25f) < 0.01f);
    assert(out.delta_tau_hip_nm > 0.0f && out.delta_tau_hip_nm <= 22.0f);
    assert(std::fabs(out.tau_g_knee_world_nm - (3.5f * 9.80665f * 0.42f * 0.433f * std::sin(55.0f * gait_pelvic::kDeg2Rad))) < 0.02f);
    for (int i = 0; i < 12; ++i) {
        out = ctrl.step(0.0f, 0.0f, 350.0f, 350.0f, 0.2f, 0.0f, 0.0f,
                        0.0f, 0.0f, 25.0f * gait_pelvic::kDeg2Rad, 10.0f * gait_pelvic::kDeg2Rad, 0.005f);
    }
    assert(out.encoder_imu_mismatch && std::fabs(out.torque_cap_scale - 0.40f) < 0.01f);
    return 0;
}
""",
                encoding="utf-8",
            )
            subprocess.run([cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_src), "-lm", "-o", str(tdir / "check_cpp")], check=True)
            subprocess.run([str(tdir / "check_cpp")], check=True)


if __name__ == "__main__":
    unittest.main()
