#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_incomplete_sci_aan.py."""
from __future__ import annotations

import math
import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_incomplete_sci_aan as inc  # noqa: E402


class TestMyoSuiteIncompleteSciAan(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_asymmetric_ais_cd_muscle_profile(self) -> None:
        # Left leg (42%) stronger than right leg (28%) in hip flexor swing burst
        r_flex = max(inc.compute_incomplete_sci_muscle_ctrl("iliacus_r", t, 0.36, False, False) for t in [i * 0.05 for i in range(60)])
        l_flex = max(inc.compute_incomplete_sci_muscle_ctrl("iliacus_l", t, 0.36, False, False) for t in [i * 0.05 for i in range(60)])
        self.assertGreater(l_flex, r_flex)
        # AAN preserves higher voluntary activation than rigid 100% stiff position
        stiff_a = max(inc.compute_incomplete_sci_muscle_ctrl("vaslat_l", t, 0.36, True, False) for t in [i * 0.05 for i in range(60)])
        aan_a = max(inc.compute_incomplete_sci_muscle_ctrl("vaslat_l", t, 0.36, True, True) for t in [i * 0.05 for i in range(60)])
        self.assertGreater(aan_a, stiff_a)

    def test_aan_impedance_deadband_and_ramp(self) -> None:
        self.assertAlmostEqual(inc.compute_aan_impedance_scale(math.radians(3.0)), 0.22, places=3)
        self.assertAlmostEqual(inc.compute_aan_impedance_scale(math.radians(5.0)), 0.22, places=3)
        mid = inc.compute_aan_impedance_scale(math.radians(12.5))
        self.assertGreater(mid, 0.45)
        self.assertLess(mid, 0.65)
        self.assertAlmostEqual(inc.compute_aan_impedance_scale(math.radians(25.0)), 0.85, places=3)

    def test_outcome_gate(self) -> None:
        bare = {"mean_pelvis_z_m": 0.78, "max_r_foot_clr_cm": 3.0, "distance_m": 1.0, "mean_exo_power_w": 0.0, "human_work_share_pct": 100.0}
        stiff = {"mean_pelvis_z_m": 0.93, "max_r_foot_clr_cm": 9.5, "distance_m": 2.0, "mean_exo_power_w": 95.0, "human_work_share_pct": 18.0}
        aan = {"mean_pelvis_z_m": 0.92, "max_r_foot_clr_cm": 8.8, "distance_m": 1.9, "mean_exo_power_w": 62.0, "human_work_share_pct": 34.0}
        self.assertTrue(inc.evaluate_incomplete_sci_aan_outcome(bare, stiff, aan)["passed"])
        bad = dict(aan, mean_exo_power_w=110.0)
        res = inc.evaluate_incomplete_sci_aan_outcome(bare, stiff, bad)
        self.assertFalse(res["passed"])
        self.assertIn("aan_saves_exo_power_ok", res["failed_checks"])


if __name__ == "__main__":
    unittest.main()
