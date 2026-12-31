#!/usr/bin/env python3
"""Unit tests for pcb_placement_and_postroute_auditor.py."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcb_placement_and_postroute_auditor as ppa  # noqa: E402


class TestPlacementAndPostRouteAuditor(unittest.TestCase):
    def test_placement_check_good_and_bad(self) -> None:
        good = {
            "board": {"w": 60, "h": 40, "origin": [0, 0], "shape": "rect"},
            "edge_band_mm": 1.5,
            "keepouts": [{"name": "m3", "circle": [3, 3, 3.0], "side": "both", "allow": ["H1"]}],
            "rules": [
                {"id": "B1", "kind": "near", "a": "U1", "b": "C1", "max_mm": 6.0},
                {"id": "B4", "kind": "apart", "a": "Y1", "b": "Q1", "min_mm": 12.0},
            ],
            "parts": [
                {"ref": "H1", "class": "mech", "side": "both", "x": 3, "y": 3, "w": 3.2, "h": 3.2},
                {"ref": "U1", "class": "ic", "side": "top", "x": 20, "y": 20, "w": 6, "h": 6},
                {"ref": "C1", "class": "passive", "side": "top", "x": 25, "y": 20, "w": 2, "h": 1},
                {"ref": "Y1", "class": "passive", "side": "top", "x": 12, "y": 10, "w": 3, "h": 2},
                {"ref": "Q1", "class": "power", "side": "top", "x": 45, "y": 25, "w": 6, "h": 6},
            ],
        }
        r_good = ppa.check_placement(good)
        self.assertTrue(r_good["ok"], f"Unexpected error: {r_good}")
        self.assertEqual(r_good["occupancy"]["top"]["verdict"], "relaxed")

        bad = dict(good)
        bad["parts"] = [
            {"ref": "U1", "class": "ic", "side": "top", "x": 20, "y": 20, "w": 6, "h": 6},
            {"ref": "C1", "class": "passive", "side": "top", "x": 35, "y": 20, "w": 2, "h": 1},
            {"ref": "Y1", "class": "passive", "side": "top", "x": 22, "y": 21, "w": 3, "h": 2},
            {"ref": "Q1", "class": "power", "side": "top", "x": 26, "y": 21, "w": 6, "h": 6},
        ]
        r_bad = ppa.check_placement(bad)
        codes = {e["code"] for e in r_bad["errors"]}
        self.assertFalse(r_bad["ok"])
        self.assertIn("OVERLAP", codes)
        self.assertIn("FAR", codes)
        self.assertIn("CLOSE", codes)

    def test_baseline_diff_detects_locked_move_and_outline(self) -> None:
        base = {
            "board": {"w": 100.0, "h": 80.0},
            "parts": [
                {"ref": "J1", "x": 10.0, "y": 10.0, "rot": 0.0, "w": 8.0, "h": 4.0, "side": "top", "locked": True},
                {"ref": "R1", "x": 30.0, "y": 20.0, "rot": 0.0, "w": 2.0, "h": 1.0, "side": "top", "locked": False},
            ],
        }
        cur = {
            "board": {"w": 98.0, "h": 80.0},
            "parts": [
                {"ref": "J1", "x": 10.5, "y": 10.0, "rot": 0.0, "w": 8.0, "h": 4.0, "side": "top", "locked": True},
                {"ref": "R1", "x": 45.0, "y": 25.0, "rot": 90.0, "w": 2.0, "h": 1.0, "side": "top", "locked": False},
            ],
        }
        res = ppa.diff_baselines(base, cur)
        self.assertFalse(res["ok"])
        codes = {e["code"] for e in res["errors"]}
        self.assertIn("MOVED", codes)
        self.assertIn("OUTLINE", codes)
        self.assertEqual(res["watched_count"], 1)

    def test_postroute_audit_catches_narrow_power_and_noisy_near_fb(self) -> None:
        pcb = """(kicad_pcb (version 20240108)
  (net 0 "") (net 1 "48V_BUS") (net 2 "SW_NODE") (net 3 "FB")
  (segment (start 10 10) (end 20 10) (width 0.20) (layer "F.Cu") (net 1))
  (segment (start 15 15) (end 25 15) (width 0.30) (layer "F.Cu") (net 2))
  (segment (start 15 15.4) (end 25 15.4) (width 0.15) (layer "F.Cu") (net 3))
  (via (at 20 10) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1))
)
"""
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "mini.kicad_pcb"
            p.write_text(pcb, encoding="utf-8")
            res = ppa.audit_postroute(p)
            self.assertEqual(res["narrow_power_nets_count"], 1)
            self.assertGreaterEqual(res["noisy_sensitive_hits_count"], 1)
            self.assertEqual(res["power_path_rating_table"][0]["weakest_element"], "via_array")
            self.assertEqual(res["summary"], "REVIEW")

    def test_postroute_audit_kicad10_multiline_string_nets_and_via_dfm(self) -> None:
        pcb = """(kicad_pcb (version 20260101)
  (general (thickness 2.0))
  (segment
    (start 10 10)
    (end 20 10)
    (width 0.80)
    (layer "F.Cu")
    (net "V48_RAW")
  )
  (segment
    (start 20 10)
    (end 30 10)
    (width 0.80)
    (layer "B.Cu")
    (net "V48_RAW")
  )
  (via
    (at 20 10)
    (size 0.4)
    (drill 0.2)
    (layers "F.Cu" "B.Cu")
    (net "V48_RAW")
  )
)
"""
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "k10.kicad_pcb"
            p.write_text(pcb, encoding="utf-8")
            res = ppa.audit_postroute(p)
            self.assertEqual(res["total_vias"], 1)
            self.assertAlmostEqual(res["via_dfm"]["min_drill_mm"], 0.2)
            self.assertAlmostEqual(res["via_dfm"]["min_annular_ring_mm"], 0.1)
            self.assertAlmostEqual(res["via_dfm"]["max_aspect_ratio"], 10.0)
            self.assertEqual(res["via_dfm"]["count_lt_0p25_drill"], 1)
            self.assertEqual(len(res["via_dfm"]["single_via_power_nets"]), 1)
            self.assertEqual(res["via_dfm"]["single_via_power_nets"][0]["net"], "V48_RAW")

    def test_calculators_and_impedance(self) -> None:
        tw = ppa.calc_trace_width(5.0, copper_oz=1.0, temp_rise_c=10.0, outer=True)
        self.assertTrue(2.0 <= tw["width_mm"] <= 3.6, tw)
        vc = ppa.calc_via_current(0.30, 20.0, 10.0, 0.7)
        self.assertTrue(0.3 <= vc["derated_a"] <= 1.2, vc)
        # 50-ohm approx microstrip on FR4 (h=0.2, w=0.36, er=4.5)
        z = ppa.solve_impedance_2d_field(0.36, 0.20, 0.035, 4.5)
        self.assertTrue(40.0 <= z["z0_ohm"] <= 62.0, z)
        # USB 90-ohm differential approx (h=0.18, w=0.24, gap=0.18, er=4.5)
        zd = ppa.solve_impedance_2d_field(0.24, 0.18, 0.035, 4.5, diff_gap_mm=0.18)
        self.assertTrue(72.0 <= zd["zdiff_ohm"] <= 112.0, zd)


if __name__ == "__main__":
    unittest.main()
