#!/usr/bin/env python3
"""Unit tests for mechanical_detail_primitives.py (pure Python 3 stdlib)."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import mechanical_detail_primitives as mdp  # noqa: E402


class TestMechanicalDetailPrimitives(unittest.TestCase):
    def _assert_valid_closed_poly(self, pts, min_pts: int = 8) -> None:
        self.assertGreaterEqual(len(pts), min_pts)
        self.assertAlmostEqual(pts[0][0], pts[-1][0], places=6)
        self.assertAlmostEqual(pts[0][1], pts[-1][1], places=6)
        for x, y in pts:
            self.assertTrue(math.isfinite(x) and math.isfinite(y))

    def test_01_gaitlite_planetary_mesh_exact(self) -> None:
        z_s, z_p, z_r, m = 18, 12, 42, 0.90
        self.assertEqual(z_s + 2 * z_p, z_r)
        a_center = 0.5 * m * (z_s + z_p)
        self.assertAlmostEqual(a_center, 13.50, places=4)
        for z, internal in [(z_s, False), (z_p, False), (z_r, True)]:
            pts = mdp.involute_gear_profile(z, m, internal=internal)
            self._assert_valid_closed_poly(pts)
        # Internal ring gear tip radius < pitch < root
        sp_r = mdp.gear_geometry_spec(z_r, m, internal=True)
        self.assertLess(sp_r["d_tip"], sp_r["d_pitch"])
        self.assertGreater(sp_r["d_root"], sp_r["d_pitch"])

    def test_02_exo12dof_hollow_planetary_mesh_exact(self) -> None:
        z_s, z_p, z_r, m = 30, 12, 54, 1.15
        self.assertEqual(z_s + 2 * z_p, z_r)
        self.assertAlmostEqual(0.5 * m * (z_s + z_p), 24.15, places=4)
        sp_s = mdp.gear_geometry_spec(z_s, m, internal=False)
        self.assertGreater(sp_s["d_root"], 26.4)  # clears hollow Ø26.4 cable bore
        enlarged = mdp.enlarged_tooth_profile(z_s, m, n_teeth=3)
        self.assertGreater(len(enlarged["tooth_poly"]), 40)
        self.assertGreater(len(enlarged["pitch_arc"]), 20)

    def test_03_deep_groove_bearings(self) -> None:
        for id_mm, od_mm, w, sh in [(15.0, 24.0, 5.0, "ZZ"), (30.0, 42.0, 7.0, "2RS")]:
            b = mdp.deep_groove_bearing_section(id_mm, od_mm, w, shield_type=sh)
            self.assertAlmostEqual(b["r_pitch"], 0.25 * (id_mm + od_mm), places=5)
            self.assertAlmostEqual(b["upper"]["ball_center"][1], b["r_pitch"], places=5)
            self.assertGreater(len(b["upper"]["outer_race"]), 10)
            self.assertEqual(len(b["upper"]["shields"]), 2)
            self.assertEqual(b["shield_type"], sh)

    def test_04_crossed_roller_bearings(self) -> None:
        for id_mm, od_mm, w, n_r in [(38.4, 54.0, 4.0, 16), (48.0, 78.0, 4.9, 16)]:
            cb = mdp.crossed_roller_bearing_section(id_mm, od_mm, w, n_rollers=n_r)
            self.assertEqual(len(cb["front_rollers"]), n_r)
            self.assertEqual(cb["upper"]["roller_angle_deg"], 45.0)
            self.assertEqual(cb["lower"]["roller_angle_deg"], -45.0)
            self._assert_valid_closed_poly(cb["upper"]["roller"], min_pts=5)

    def test_05_iso4762_fasteners_and_iso6410(self) -> None:
        expected = {"M2.5": 4.5, "M3": 5.5, "M4": 7.0, "M5": 8.5}
        for sz, dk in expected.items():
            v = mdp.iso4762_shcs_views(sz, 10.0)
            self.assertAlmostEqual(v["spec"]["dk"], dk, places=3)
            self.assertEqual(len(v["hex_poly"]), 7)
            self.assertEqual(len(v["thread_minor_lines"]), 2)
            # ISO 6410 3/4 thread circle spans ~270° (46 samples at 6° step)
            self.assertGreaterEqual(len(v["thread_end_3q_arc"]), 40)

    def test_06_nordlock_and_dowel_views(self) -> None:
        nd = mdp.nordlock_and_dowel_views("M5", dowel_d_mm=4.0, dowel_l_mm=12.0)
        self.assertGreater(nd["washer_d_out"], nd["washer_d_in"])
        self.assertEqual(len(nd["washer_cam_line"]), 7)
        self._assert_valid_closed_poly(nd["dowel_outline"])


if __name__ == "__main__":
    unittest.main()
