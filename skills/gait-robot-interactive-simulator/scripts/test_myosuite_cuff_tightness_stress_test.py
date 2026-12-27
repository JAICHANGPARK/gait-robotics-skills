#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_cuff_tightness_stress_test.py."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_cuff_tightness_stress_test as ct  # noqa: E402


class TestMyoSuiteCuffTightness(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_cuff_gate_pass_and_fail(self) -> None:
        good = ct.evaluate_cuff_tightness_pass(max_foot_clr_cm=8.7, toe_drag_pct=22.0, cuff_drift_mm=4.2)
        self.assertTrue(good["passed"], good["failed_checks"])
        bad = ct.evaluate_cuff_tightness_pass(max_foot_clr_cm=1.4, toe_drag_pct=92.0, cuff_drift_mm=18.5)
        self.assertFalse(bad["passed"])
        for k in ("clearance_safe_ok", "low_toe_drag_ok", "cuff_drift_ok"):
            self.assertIn(k, bad["failed_checks"])

    def test_sweep_levels_monotonic_and_collared(self) -> None:
        self.assertEqual(len(ct.CUFF_LEVELS), 5)
        srs = [lv["solref"] for lv in ct.CUFF_LEVELS]
        self.assertEqual(srs, sorted(srs))
        # Guard against unrealistic mid-air ghost-detachment regression (was 0.145s / 650 mm)
        self.assertLessEqual(max(srs), 0.040)
        effs = [lv["torque_eff"] for lv in ct.CUFF_LEVELS]
        self.assertEqual(effs, sorted(effs, reverse=True))
        self.assertAlmostEqual(effs[0], 1.00, places=2)
        self.assertLessEqual(effs[-1], 0.30)


if __name__ == "__main__":
    unittest.main()
