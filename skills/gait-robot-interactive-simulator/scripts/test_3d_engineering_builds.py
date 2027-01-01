#!/usr/bin/env python3
"""12 unit tests for gait-robot-3d-engineering-builds (Skill #19, v1.34.0)."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import engineering_twin_models as eng  # noqa: E402
import ga_drawing_sheets_svg as ga  # noqa: E402
import generate_3d_engineering_builds_studio as studio  # noqa: E402


class Test3DEngineeringBuilds(unittest.TestCase):
    def test_01_all_profiles_have_26plus_watertight_parts(self) -> None:
        for prof in eng.PROFILES:
            asm, twin = eng.build_full_engineering_assembly(profile=prof)
            self.assertGreaterEqual(asm["part_count"], 26, f"{prof} part count too low")
            self.assertTrue(asm["all_watertight"], f"{prof} has non-watertight part")
            self.assertGreater(asm["layer_counts"]["structure"], 0)
            self.assertGreater(asm["layer_counts"]["interior"], 8)
            self.assertGreater(asm["layer_counts"]["cuff"], 0)
            self.assertEqual(twin["profile"], prof)

    def test_02_every_part_positive_signed_volume(self) -> None:
        asm, _ = eng.build_full_engineering_assembly("complete_sci_12dof")
        for p in asm["parts"]:
            self.assertTrue(p["metrics"]["watertight"], p["id"])
            self.assertTrue(p["metrics"]["positive_signed_volume"], p["id"])
            self.assertGreater(p["metrics"]["volume_cm3"], 0.0, p["id"])

    def test_03_physics_mass_and_terrain_monotonicity(self) -> None:
        t_light = eng.compute_full_digital_twin("complete_sci_12dof", patient_mass_kg=55.0, terrain="flat_walk")
        t_heavy = eng.compute_full_digital_twin("complete_sci_12dof", patient_mass_kg=110.0, terrain="flat_walk")
        t_stair = eng.compute_full_digital_twin("complete_sci_12dof", patient_mass_kg=110.0, terrain="stair_ascent")
        self.assertGreater(t_heavy["torques_and_grf"]["hip_peak_nm"], t_light["torques_and_grf"]["hip_peak_nm"])
        self.assertGreater(t_stair["torques_and_grf"]["hip_peak_nm"], t_heavy["torques_and_grf"]["hip_peak_nm"])
        self.assertGreater(t_stair["component_fea"]["von_mises_mpa"], t_light["component_fea"]["von_mises_mpa"])
        self.assertGreater(t_light["component_fea"]["sf_static"], t_stair["component_fea"]["sf_static"])

    def test_04_thermal_hierarchy_and_2d_grid(self) -> None:
        twin = eng.compute_full_digital_twin("complete_sci_12dof", ambient_c=25.0)
        th = twin["thermal_2d_section"]
        self.assertGreater(th["t_mosfet_tj_c"], th["t_winding_c"])
        self.assertGreater(th["t_winding_c"], th["t_housing_outer_c"])
        self.assertGreater(th["t_housing_outer_c"], th["t_cuff_skin_c"])
        self.assertGreater(th["t_cuff_skin_c"], th["ambient_c"])
        self.assertEqual(len(th["temp_grid"]), th["grid_rows"])
        self.assertEqual(len(th["temp_grid"][0]), th["grid_cols"])
        self.assertEqual(len(th["wall_stack_layers"]), 6)

    def test_05_modal_and_bending_invariants(self) -> None:
        twin = eng.compute_full_digital_twin("complete_sci_12dof")
        modes = twin["modal"]["modes"]
        self.assertLess(modes[0]["freq_hz"], modes[1]["freq_hz"])
        self.assertLess(modes[1]["freq_hz"], modes[2]["freq_hz"])
        bp = twin["bending_moment_profiles"]
        self.assertEqual(set(bp.keys()), {"heel_strike", "push_off", "stair_ascent", "sit_to_stand"})
        self.assertGreater(bp["stair_ascent"]["peak_nm"], bp["heel_strike"]["peak_nm"])

    def test_06_stability_criteria_and_gz_curve(self) -> None:
        twin = eng.compute_full_digital_twin("complete_sci_12dof", patient_mass_kg=80.0, terrain="flat_walk")
        st = twin["stability"]
        self.assertEqual(st["total_criteria"], 6)
        self.assertEqual(len(st["criteria"]), 6)
        self.assertEqual(st["pass_count"], 6)
        self.assertGreater(len(st["gz_curve"]), 10)

    def test_07_ga_sheet_1_svg_valid_and_disclaimer(self) -> None:
        asm, twin = eng.build_full_engineering_assembly("complete_sci_12dof")
        svg = ga.render_ga_sheet_1_svg(asm, twin)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("GA-01", svg)
        self.assertIn("NOT FOR CONSTRUCTION", svg)
        self.assertIn("OUTBOARD PROFILE", svg)
        self.assertIn("CUTAWAY SECTION", svg)

    def test_08_ga_sheet_2_svg_valid_and_sections(self) -> None:
        asm, twin = eng.build_full_engineering_assembly("complete_sci_12dof")
        svg = ga.render_ga_sheet_2_svg(asm, twin)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("GA-02", svg)
        self.assertIn("NOT FOR CONSTRUCTION", svg)
        self.assertIn("QDD ACTUATOR CONCENTRIC SECTION", svg)
        self.assertIn("3-ZONE GRF SENSOR PLAN", svg)

    def test_09_binary_stl_and_3mf_exporters(self) -> None:
        asm, _ = eng.build_full_engineering_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            stl = Path(td) / "a.stl"
            tmf = Path(td) / "a.3mf"
            n_stl = eng.export_binary_stl(asm["parts"], stl)
            n_3mf = eng.export_3mf(asm["parts"], tmf)
            raw = stl.read_bytes()
            self.assertEqual(len(raw), 84 + 50 * n_stl)
            self.assertEqual(struct.unpack_from("<I", raw, 80)[0], n_stl)
            self.assertEqual(n_stl, n_3mf)
            with zipfile.ZipFile(tmf, "r") as zf:
                self.assertIn("3D/3dmodel.model", zf.namelist())
                self.assertIn("[Content_Types].xml", zf.namelist())
                ET.fromstring(zf.read("3D/3dmodel.model"))

    def test_10_step_glb_obj_exporters(self) -> None:
        asm, _ = eng.build_full_engineering_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            stp = Path(td) / "a.step"
            glb = Path(td) / "a.glb"
            obj = Path(td) / "a.obj"
            mtl = Path(td) / "a.mtl"
            eng.export_step_ap214(asm["parts"], stp)
            eng.export_glb(asm["parts"], glb)
            eng.export_obj_mtl(asm["parts"], obj, mtl)
            stxt = stp.read_text(encoding="utf-8")
            self.assertIn("ISO-10303-21;", stxt)
            self.assertIn("FACETED_BREP", stxt)
            gbytes = glb.read_bytes()
            magic, ver, length = struct.unpack_from("<III", gbytes, 0)
            self.assertEqual(magic, 0x46546C67)
            self.assertEqual(ver, 2)
            self.assertEqual(length, len(gbytes))
            self.assertIn("mtllib a.mtl", obj.read_text(encoding="utf-8"))
            self.assertIn("newmtl", mtl.read_text(encoding="utf-8"))

    def test_11_offline_html_12_modes_and_zero_cdn(self) -> None:
        asm, twin = eng.build_full_engineering_assembly("complete_sci_12dof")
        html = studio.render_studio_html(
            asm, twin, ga.render_ga_sheet_1_svg(asm, twin), ga.render_ga_sheet_2_svg(asm, twin)
        )
        # Zero external CDN URLs (excluding XML namespace URIs inside embedded JS 3MF exporter)
        for bad in ("cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com", "fonts.googleapis.com"):
            self.assertNotIn(bad, html)
        for mode in (
            "structure", "cutaway", "ga2d", "gaitlab", "stability", "modal",
            "energy", "thermal2d", "microsim", "envelope", "fea", "field_bending",
        ):
            self.assertIn(f'data-mode="{mode}"', html)
        for token in (
            "uModeAmp", "uClipAxis", "보기", "측정", "변경", "초기화",
            "ENLARGED 20× WALL-STACK", "이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다",
            "Meets", "Build it", "live3mf", "liveGlb", "liveStep",
        ):
            self.assertIn(token, html)

    def test_12_full_12_file_bundle_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = studio.export_engineering_builds_bundle(td, profile="incomplete_qdd_6dof")
            self.assertEqual(res["exported_count"], 12)
            self.assertTrue(res["all_watertight"])
            for path_str in res["exported"].values():
                self.assertTrue(Path(path_str).exists(), path_str)
                self.assertGreater(Path(path_str).stat().st_size, 100, path_str)
            rep = json.loads((Path(td) / "engineering_twin_report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep["verification_disclaimer"], eng.DISCLAIMER)


if __name__ == "__main__":
    unittest.main()
