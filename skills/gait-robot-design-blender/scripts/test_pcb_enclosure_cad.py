#!/usr/bin/env python3
"""Unit tests for pcb_enclosure_cad_generator.py."""

from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pcb_enclosure_cad_generator as enc


class TestPcbEnclosureCadGenerator(unittest.TestCase):
    def test_all_presets_pass_dfm_dfa_gates(self) -> None:
        for key, cfg in enc.ENCLOSURE_PRESETS.items():
            spec = enc.evaluate_enclosure_dfm_dfa(cfg)
            self.assertTrue(spec["all_dfm_dfa_ok"], f"Preset {key} failed: {spec['checks']}")
            sq = spec["sealing_and_thermal"]["o_ring_squeeze_pct"]
            self.assertTrue(15.0 <= sq <= 25.0, f"{key} o-ring squeeze {sq}%")
            tp = spec["sealing_and_thermal"]["thermal_pad_squeeze_pct"]
            self.assertTrue(15.0 <= tp <= 35.0, f"{key} thermal pad squeeze {tp}%")

    def test_bad_draft_wall_and_oring_fail(self) -> None:
        bad = dict(enc.ENCLOSURE_PRESETS["pelvic_ip54_backplane_battery_case"])
        bad["draft_angle_deg"] = 0.0
        bad["wall_mm"] = 0.8
        bad["o_ring_groove_depth_mm"] = 1.9  # Only 5% squeeze
        spec = enc.evaluate_enclosure_dfm_dfa(bad)
        self.assertFalse(spec["all_dfm_dfa_ok"])
        self.assertFalse(spec["checks"]["draft_angle_ok"])
        self.assertFalse(spec["checks"]["wall_thickness_ok"])
        self.assertFalse(spec["checks"]["o_ring_squeeze_15_25_pct_ok"])

    def test_poka_yoke_pins_are_asymmetric(self) -> None:
        for key in ("annular_joint_driver_case", "pelvic_ip54_backplane_battery_case"):
            pins = enc.evaluate_enclosure_dfm_dfa(enc.ENCLOSURE_PRESETS[key])["factory_dfa"]["poka_yoke_pins"]
            self.assertEqual(len(pins), 2)
            p1, p2 = pins[0], pins[1]
            # Under 180-deg rotation, (x, y) maps to (-x, -y); ensure p2 != -p1
            dist_from_sym = abs(p1["x_mm"] + p2["x_mm"]) + abs(p1["y_mm"] + p2["y_mm"])
            self.assertGreater(dist_from_sym, 1.0, f"{key} Poka-Yoke pins are symmetric!")

    def test_export_package_syntax_and_blender_safety(self) -> None:
        for key in ("annular_joint_driver_case", "pelvic_ip54_backplane_battery_case"):
            spec = enc.evaluate_enclosure_dfm_dfa(enc.ENCLOSURE_PRESETS[key])
            with tempfile.TemporaryDirectory() as tmp:
                files = enc.export_enclosure_cad_package(tmp, spec)
                self.assertEqual(len(files), 5)

                b123 = (Path(tmp) / "enclosure_build123d.py").read_text(encoding="utf-8")
                ast.parse(b123)
                self.assertIn("export_step", b123)

                bpy_src = (Path(tmp) / "enclosure_blender_bpy.py").read_text(encoding="utf-8")
                ast.parse(bpy_src)
                self.assertNotIn("read_factory_settings", bpy_src)

                scad = (Path(tmp) / "enclosure_openscad.scad").read_text(encoding="utf-8")
                self.assertEqual(scad.count("{"), scad.count("}"))

                sop = (Path(tmp) / "FACTORY_ASSEMBLY_SOP.md").read_text(encoding="utf-8")
                self.assertIn("Poka-Yoke", sop)
                self.assertIn("N·m", sop)


if __name__ == "__main__":
    unittest.main()
