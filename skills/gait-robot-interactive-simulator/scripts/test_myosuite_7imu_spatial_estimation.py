#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_myosuite_7imu_spatial_estimation.py."""
from __future__ import annotations

import math
import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_7imu_spatial_estimation as sim7  # noqa: E402


class TestMyoSuite7ImuSpatialEstimation(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top-level import")

    def test_myolegs_to_isb_mapping(self) -> None:
        # Anterior in MyoLegs (-Y) -> Anterior in ISB (+X)
        vf = sim7.map_myolegs_vec_to_isb((0.0, -1.0, 0.0))
        self.assertAlmostEqual(vf[0], 1.0, places=6)
        self.assertAlmostEqual(vf[1], 0.0, places=6)
        self.assertAlmostEqual(vf[2], 0.0, places=6)
        # Left in MyoLegs (+X) -> Left in ISB (+Y)
        vl = sim7.map_myolegs_vec_to_isb((1.0, 0.0, 0.0))
        self.assertAlmostEqual(vl[0], 0.0, places=6)
        self.assertAlmostEqual(vl[1], 1.0, places=6)
        # Identity relative rotation stays identity
        eye = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        r_id = sim7.map_myolegs_rot_to_isb(eye, eye)
        for i in range(3):
            for j in range(3):
                self.assertAlmostEqual(r_id[i][j], eye[i][j], places=6)

    def test_7imu_estimator_roundtrip(self) -> None:
        est_mod = sim7._load_estimator_module()
        est = est_mod.MultiImuSpatialEstimator()
        q_id = (1.0, 0.0, 0.0, 0.0)
        q7 = est_mod.build_quats_from_exo_7imu(q_id, q_id, q_id, q_id, q_id, q_id, q_id)
        out = est.update(est_mod.SpatialImuSample(t_s=0.01, quats=q7, left_in_stance=True, right_in_stance=True))
        self.assertTrue(out.valid)
        self.assertIsNotNone(out.skeleton)
        self.assertTrue(out.skeleton.trunk_fallback_used)
        self.assertAlmostEqual(out.skeleton.com_world[2], out.com_world_pos[2], places=5)
        self.assertTrue(math.isfinite(out.mos_polygon_m))


if __name__ == "__main__":
    unittest.main()
