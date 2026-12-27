#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_hospital_rehab_assist.py."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_hospital_rehab_assist as rehab  # noqa: E402


class TestMyoSuiteHospitalRehabAssist(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top-level import")

    def test_vertical_load_conservation_all_modes(self) -> None:
        bw = 916.0
        for mode in rehab.SUPPORT_MODES:
            out = rehab.allocate_hospital_rehab_support_forces(
                support_mode=mode,
                total_bw_n=bw,
                floor_grf_n=600.0,
                vertical_support_n=316.0,
                lat_force_n=12.0,
                trunk_rot_torque_nm=180.0,
            )
            self.assertAlmostEqual(out["bws_n"] + out["crutch_n"], 316.0, places=1)
            self.assertGreaterEqual(out["pt_hand_force_n"], 0.0)
            self.assertLessEqual(out["pt_hand_force_n"], 180.0)
            if rehab.SUPPORT_MODES[mode]["crutches"]:
                self.assertGreater(out["crutch_n"], 0.0)
                self.assertGreater(out["crutch_pct_bw"], 0.0)
            else:
                self.assertEqual(out["crutch_n"], 0.0)

    def test_support_modes_nonempty_and_valid(self) -> None:
        self.assertGreaterEqual(len(rehab.SUPPORT_MODES), 4)
        for mode, cfg in rehab.SUPPORT_MODES.items():
            self.assertTrue(cfg["rear_pt"] or cfg["side_pt"] or cfg["crutches"])
            self.assertGreater(cfg["freq_hz"], 0.25)
            self.assertLess(cfg["freq_hz"], 0.50)


if __name__ == "__main__":
    unittest.main()
