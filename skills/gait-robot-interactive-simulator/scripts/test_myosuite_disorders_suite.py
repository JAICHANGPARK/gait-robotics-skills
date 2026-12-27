#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_disorders_suite.py."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_disorders_suite as suite  # noqa: E402

SAMPLE_80_MUSCLES = [
    f"{base}_{side}"
    for side in ("r", "l")
    for base in (
        "addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx",
        "bflh", "bfsh", "edl", "ehl", "fdl", "fhl", "gaslat", "gasmed",
        "glmax1", "glmax2", "glmax3", "glmed1", "glmed2", "glmed3",
        "glmin1", "glmin2", "glmin3", "grac", "iliacus", "perbrev", "perlong",
        "piri", "psoas", "recfem", "sart", "semimem", "semiten", "soleus",
        "tfl", "tibant", "tibpost", "vasint", "vaslat", "vasmed",
    )
]


class TestMyoSuiteDisordersSuite(unittest.TestCase):
    def test_pure_stdlib_import(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"Heavy package {heavy} leaked at import time")

    def test_all_disorders_bounded_80_muscles(self) -> None:
        self.assertEqual(len(SAMPLE_80_MUSCLES), 80)
        for disorder in suite.ALL_DISORDER_KEYS:
            for with_exo in (False, True):
                for t in (0.0, 1.5, 4.5, 7.5):
                    for nm in SAMPLE_80_MUSCLES:
                        v = suite.compute_disorder_muscle_ctrl(disorder, nm, t, 0.38, with_exo)
                        self.assertGreaterEqual(v, 0.0)
                        self.assertLessEqual(v, 1.0)

    def test_stroke_asymmetry_and_spasticity(self) -> None:
        tib_r = suite.compute_disorder_muscle_ctrl("stroke_hemiplegia", "tibant_r", 2.0, 0.38, False)
        sol_r = suite.compute_disorder_muscle_ctrl("stroke_hemiplegia", "soleus_r", 2.0, 0.38, False)
        rf_r = suite.compute_disorder_muscle_ctrl("stroke_hemiplegia", "recfem_r", 2.0, 0.38, False)
        self.assertLessEqual(tib_r, 0.02)
        self.assertGreaterEqual(sol_r, 0.45)
        self.assertGreaterEqual(rf_r, 0.40)

    def test_cp_crouch_bilateral_hamstring_spasticity(self) -> None:
        for side in ("r", "l"):
            bf = suite.compute_disorder_muscle_ctrl("cp_crouch", f"bflh_{side}", 1.2, 0.36, False)
            ps = suite.compute_disorder_muscle_ctrl("cp_crouch", f"psoas_{side}", 1.2, 0.36, False)
            gl = suite.compute_disorder_muscle_ctrl("cp_crouch", f"glmax1_{side}", 1.2, 0.36, False)
            self.assertGreaterEqual(bf, 0.60)
            self.assertGreaterEqual(ps, 0.45)
            self.assertLessEqual(gl, 0.12)

    def test_parkinsons_fog_window_surge(self) -> None:
        pre = suite.compute_disorder_muscle_ctrl("parkinsons_fog", "vaslat_r", 2.0, 0.38, False)
        mid = suite.compute_disorder_muscle_ctrl("parkinsons_fog", "vaslat_r", 4.5, 0.38, False)
        self.assertGreater(mid, pre + 0.10)

    def test_sarcopenia_global_weakness(self) -> None:
        vals = [
            suite.compute_disorder_muscle_ctrl("sarcopenia_frailty", nm, 1.0, 0.40, False)
            for nm in SAMPLE_80_MUSCLES
        ]
        self.assertLess(sum(vals) / len(vals), 0.12)

    def test_footdrop_trendelenburg_deficits(self) -> None:
        self.assertEqual(suite.compute_disorder_muscle_ctrl("footdrop_trendelenburg", "tibant_r", 1.8, 0.38, False), 0.0)
        self.assertEqual(suite.compute_disorder_muscle_ctrl("footdrop_trendelenburg", "glmed1_r", 1.8, 0.38, False), 0.02)
        self.assertGreaterEqual(suite.compute_disorder_muscle_ctrl("footdrop_trendelenburg", "soleus_r", 1.8, 0.38, False), 0.30)


if __name__ == "__main__":
    unittest.main()
