#!/usr/bin/env python3
"""Unit tests for gait-robot-user-personalization-hilo (pure stdlib + live C99/C++20 compile)."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from hilo_personalization_engine import (
    PARAM_NAMES,
    USER_CLINICAL_BOUNDS,
    LockedWeightContextAdapter,
    SafeHiLOSupervisor,
    calibrate_user_baseline,
    eval_assist_waveform_nm,
    evaluate_session_progression,
    export_user_profile_bundle,
    run_simulated_hilo_session,
)


class TestHiLOPersonalization(unittest.TestCase):
    def test_calibration_healthy_vs_clinical_profiles(self) -> None:
        h = calibrate_user_baseline("U-HEALTHY", "healthy_daily_walk", left_step_m=0.65, right_step_m=0.64)
        s = calibrate_user_baseline("U-STROKE", "stroke_hemiparesis", left_step_m=0.48, right_step_m=0.34)
        self.assertLess(h["baseline_metrics"]["robinson_si_pct"], 2.0)
        self.assertGreater(s["baseline_metrics"]["robinson_si_pct"], 25.0)
        self.assertGreater(s["initial_theta"]["asym_lr_ratio"], 1.0)
        self.assertEqual(USER_CLINICAL_BOUNDS["complete_sci"].min_assist_floor_pct, 60.0)

    def test_bo_converges_for_two_distinct_users(self) -> None:
        b = USER_CLINICAL_BOUNDS["stroke_hemiparesis"]
        target_a = {n: b.lo[i] + 0.25 * (b.hi[i] - b.lo[i]) for i, n in enumerate(PARAM_NAMES)}
        target_b = {n: b.lo[i] + 0.80 * (b.hi[i] - b.lo[i]) for i, n in enumerate(PARAM_NAMES)}
        res_a = run_simulated_hilo_session("stroke_hemiparesis", "bo", 20, target_a)
        res_b = run_simulated_hilo_session("stroke_hemiparesis", "bo", 20, target_b)
        self.assertGreater(res_a["improvement_pct"], 25.0)
        self.assertGreater(res_b["improvement_pct"], 25.0)
        self.assertNotAlmostEqual(
            res_a["best_safe_theta"]["peak_torque_nm"],
            res_b["best_safe_theta"]["peak_torque_nm"],
            places=1,
        )

    def test_cmaes_reduces_cost_within_bounds(self) -> None:
        b = USER_CLINICAL_BOUNDS["healthy_daily_walk"]
        target = {n: b.lo[i] + 0.78 * (b.hi[i] - b.lo[i]) for i, n in enumerate(PARAM_NAMES)}
        res = run_simulated_hilo_session("healthy_daily_walk", "cmaes", 24, target)
        self.assertLess(res["best_safe_cost"], res["initial_cost"])
        for i, n in enumerate(PARAM_NAMES):
            self.assertGreaterEqual(res["best_safe_theta"][n], b.lo[i] - 1e-6)
            self.assertLessEqual(res["best_safe_theta"][n], b.hi[i] + 1e-6)

    def test_single_trial_slew_limit_enforced(self) -> None:
        sup = SafeHiLOSupervisor("foot_drop", optimizer="bo")
        b = USER_CLINICAL_BOUNDS["foot_drop"]
        prev = sup.propose_next()
        sup.record_trial(prev, 2.0)
        for _ in range(10):
            cand = sup.propose_next()
            for i, name in enumerate(PARAM_NAMES):
                self.assertLessEqual(abs(cand[name] - prev[name]), b.max_delta_per_trial[i] + 1e-6)
            sup.record_trial(cand, 1.8)
            prev = cand

    def test_safety_rollback_on_discomfort_rom_or_thermal_fault(self) -> None:
        sup = SafeHiLOSupervisor("complete_sci", optimizer="bo")
        safe0 = sup.propose_next()
        sup.record_trial(safe0, 1.5)
        bad = dict(safe0)
        bad["peak_torque_nm"] = 66.0
        entry = sup.record_trial(bad, 0.5, rom_violation=True, skin_temp_c=42.1, discomfort_0_10=5.0)
        self.assertTrue(entry["safety_rollback"])
        self.assertIn("rom_violation", entry["unsafe_reasons"])
        self.assertIn("skin_temp_gt_41c", entry["unsafe_reasons"])
        self.assertIn("discomfort_ge_4", entry["unsafe_reasons"])
        self.assertAlmostEqual(
            entry["active_theta_after"]["peak_torque_nm"],
            safe0["peak_torque_nm"],
            places=4,
        )
        self.assertEqual(sup.rollback_count, 1)

    def test_locked_weight_rma_adapts_without_mutating_weights_sha256(self) -> None:
        adapter = LockedWeightContextAdapter(max_trim_nm=2.5)
        sha0 = adapter.verify_integrity()
        r1 = adapter.adapt([0.1, 0.0, 0.0, 0.0, 0.1])
        r2 = adapter.adapt([0.9, 0.8, 0.7, -0.5, 0.9])
        self.assertEqual(r1["weights_sha256"], sha0)
        self.assertEqual(r2["weights_sha256"], sha0)
        self.assertFalse(r2["weights_mutated"])
        self.assertNotAlmostEqual(r1["delta_torque_trim_nm"], r2["delta_torque_trim_nm"], places=3)
        self.assertLessEqual(abs(r2["delta_torque_trim_nm"]), 2.5)

    def test_rma_tamper_detection_raises(self) -> None:
        adapter = LockedWeightContextAdapter()
        adapter.w_out[0] += 0.01  # Unauthorized online mutation!
        with self.assertRaises(RuntimeError):
            adapter.adapt([0.2, 0.2, 0.2, 0.2, 0.2])

    def test_multi_session_weaning_respects_complete_sci_60pct_floor(self) -> None:
        sci_sessions = [
            {"speed_10mwt_m_s": 0.25, "robinson_si_pct": 12.0, "assist_pct": 70.0},
            {"speed_10mwt_m_s": 0.40, "robinson_si_pct": 6.0, "assist_pct": 65.0},
        ]
        res_sci = evaluate_session_progression("complete_sci", sci_sessions)
        self.assertTrue(res_sci["mcid_met_0_10_m_s"])
        self.assertEqual(res_sci["recommended_assist_pct"], 60.0)

        stroke_sessions = [
            {"speed_10mwt_m_s": 0.45, "robinson_si_pct": 22.0, "assist_pct": 70.0},
            {"speed_10mwt_m_s": 0.62, "robinson_si_pct": 10.0, "assist_pct": 65.0},
        ]
        res_st = evaluate_session_progression("stroke_hemiparesis", stroke_sessions)
        self.assertEqual(res_st["recommended_assist_pct"], 55.0)

    def test_assist_waveform_smooth_and_asymmetric_lr(self) -> None:
        theta = {
            "onset_pct": 20.0,
            "peak_pct": 45.0,
            "rise_pct": 12.0,
            "fall_pct": 12.0,
            "peak_torque_nm": 20.0,
            "asym_lr_ratio": 1.25,
        }
        tl = eval_assist_waveform_nm(0.45, "left", theta)
        tr = eval_assist_waveform_nm(0.45, "right", theta)
        self.assertGreater(tr, tl)
        self.assertAlmostEqual(eval_assist_waveform_nm(0.05, "right", theta), 0.0, places=6)

    def test_export_bundle_and_live_c99_cpp20_compile_parity(self) -> None:
        theta = {
            "onset_pct": 22.0,
            "peak_pct": 46.0,
            "rise_pct": 13.0,
            "fall_pct": 11.0,
            "peak_torque_nm": 21.5,
            "asym_lr_ratio": 1.18,
        }
        adapter = LockedWeightContextAdapter(max_trim_nm=2.5)
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp)
            meta = export_user_profile_bundle(td, "stroke_hemiparesis", theta, adapter)
            self.assertTrue((td / "user_profile.json").exists())
            prof = json.loads((td / "user_profile.json").read_text(encoding="utf-8"))
            self.assertEqual(prof["rma_weights_sha256"], meta["rma_weights_sha256"])

            py_r = eval_assist_waveform_nm(0.44, "right", theta)
            py_l = eval_assist_waveform_nm(0.44, "left", theta)

            clang = shutil.which("clang")
            clangpp = shutil.which("clang++")
            if clang:
                dc = td / "drv.c"
                dc.write_text(
                    f"""
#include <assert.h>
#include <math.h>
#include "hilo_user_profile.h"
int main(void) {{
  double tr = hilo_eval_assist_nm(0.44, 1, &HILO_DEFAULT_PROFILE);
  double tl = hilo_eval_assist_nm(0.44, 0, &HILO_DEFAULT_PROFILE);
  assert(fabs(tr - ({py_r:.10f})) < 1e-6);
  assert(fabs(tl - ({py_l:.10f})) < 1e-6);
  return 0;
}}
""",
                    encoding="utf-8",
                )
                exe_c = td / "drv_c"
                subprocess.run([clang, "-std=c99", "-Wall", "-Wextra", "-Werror", str(dc), "-lm", "-o", str(exe_c)], check=True)
                subprocess.run([str(exe_c)], check=True)
            if clangpp:
                dp = td / "drv.cpp"
                dp.write_text(
                    f"""
#include <cassert>
#include <cmath>
#include "hilo_user_profile.hpp"
int main() {{
  gait_hilo::UserProfile p;
  assert(std::abs(p.eval_assist_nm(0.44, true) - ({py_r:.10f})) < 1e-6);
  assert(std::abs(p.eval_assist_nm(0.44, false) - ({py_l:.10f})) < 1e-6);
  return 0;
}}
""",
                    encoding="utf-8",
                )
                exe_p = td / "drv_cpp"
                subprocess.run([clangpp, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(dp), "-o", str(exe_p)], check=True)
                subprocess.run([str(exe_p)], check=True)


if __name__ == "__main__":
    unittest.main()
