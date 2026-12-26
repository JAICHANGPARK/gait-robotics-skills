#!/usr/bin/env python3
"""Unit tests for Wearable Exoskeleton Adjustable Sizing & Molded IP54 Shell CAD Generator."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wearable_sizing_enclosure_cad as wsc


class TestWearableSizingEnclosureCad(unittest.TestCase):
    def test_mechanical_safety_factors_and_ip54(self) -> None:
        sp = wsc.compute_wearable_sizing_spec(height_cm=175.0, body_mass_kg=100.0)
        self.assertTrue(sp["all_checks_ok"], f"Failed: {sp}")
        self.assertTrue(sp["enclosure_ip54"]["ip54_ok"])
        self.assertEqual(len(sp["adjusters"]), 6)
        for adj in sp["adjusters"]:
            self.assertGreaterEqual(adj["pin_shear_sf"], 3.0)
            self.assertGreaterEqual(adj["euler_buckling_sf"], 3.0)
            if adj["cable_slack_mm"] > 0:
                self.assertGreaterEqual(adj["cable_slack_mm"], adj["stroke_mm"] + 15.0)
            self.assertTrue(adj["ok"])

    def test_patient_height_scaling(self) -> None:
        s_short = wsc.compute_wearable_sizing_spec(height_cm=155.0, body_mass_kg=55.0)
        s_tall = wsc.compute_wearable_sizing_spec(height_cm=195.0, body_mass_kg=100.0)
        self.assertLess(s_short["target_dimensions_mm"]["pelvis_width"], s_tall["target_dimensions_mm"]["pelvis_width"])
        self.assertLess(s_short["target_dimensions_mm"]["thigh_len"], s_tall["target_dimensions_mm"]["thigh_len"])
        self.assertLess(s_short["target_dimensions_mm"]["shank_len"], s_tall["target_dimensions_mm"]["shank_len"])
        self.assertLess(s_short["target_dimensions_mm"]["shoe_len"], s_tall["target_dimensions_mm"]["shoe_len"])
        self.assertLess(s_short["target_dimensions_mm"]["ankle_height"], s_tall["target_dimensions_mm"]["ankle_height"])

    def test_scad_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = wsc.compute_wearable_sizing_spec(178.0, 90.0)
            scad_p = Path(tmp) / "wearable_adjustable_exoskeleton.scad"
            wsc.export_openscad(sp, scad_p)
            txt = scad_p.read_text(encoding="utf-8")
            self.assertIn("telescoping_limb", txt)
            self.assertIn("joint_pod_shell", txt)
            self.assertGreater(len(txt), 400)


if __name__ == "__main__":
    unittest.main()
