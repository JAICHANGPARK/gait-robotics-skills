#!/usr/bin/env python3
"""Unit tests for the offline WebGL PBR Claude 3D Builds-parity Studio (v1.33.0)."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import exoskeleton_3d_builds_studio as studio  # noqa: E402


class TestExoskeleton3DBuildsStudio(unittest.TestCase):
    def test_all_profiles_valid(self) -> None:
        for prof in ("complete_sci_12dof", "incomplete_qdd_6dof", "lightweight_hip_2dof"):
            m = studio.compute_exoskeleton_studio_model(profile=prof, patient_mass_kg=80.0)
            self.assertEqual(m["profile"], prof)
            self.assertEqual(len(m["stability_criteria"]), 6)
            self.assertGreater(m["exo_mass_kg"], 0.0)
            self.assertGreater(m["power"]["estimated_runtime_h"], 0.0)
            self.assertIn("calculix", m["verification_status"].lower())

    def test_mass_and_terrain_monotonicity(self) -> None:
        m60 = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=60.0, terrain="flat_walk")
        m100 = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=100.0, terrain="flat_walk")
        m100_stair = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=100.0, terrain="stair_ascent")
        self.assertGreater(m100["torques_and_grf"]["knee_peak_nm"], m60["torques_and_grf"]["knee_peak_nm"])
        self.assertGreater(m100["structural"]["von_mises_mpa"], m60["structural"]["von_mises_mpa"])
        self.assertGreater(m100_stair["torques_and_grf"]["knee_peak_nm"], m100["torques_and_grf"]["knee_peak_nm"])
        self.assertGreater(m100_stair["structural"]["von_mises_mpa"], m100["structural"]["von_mises_mpa"])

    def test_thermal_iec_60601_limit_check(self) -> None:
        light = studio.compute_exoskeleton_studio_model("lightweight_hip_2dof", patient_mass_kg=65.0, terrain="flat_walk")
        self.assertTrue(light["thermal"]["skin_limit_ok"])
        self.assertEqual(light["thermal"]["iec_skin_limit_c"], 41.0)
        heavy = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=130.0, terrain="stair_ascent")
        self.assertGreater(heavy["thermal"]["t_skin_walk_c"], light["thermal"]["t_skin_walk_c"])

    def test_offline_html_zero_external_cdn_and_all_7_tabs(self) -> None:
        m = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=100.0)
        html_txt = studio.generate_studio_html(m)
        self.assertIsNone(re.search(r'<script[^>]+src=["\']https?://', html_txt, re.I))
        self.assertIsNone(re.search(r'<link[^>]+href=["\']https?://', html_txt, re.I))
        for tab_id in ("pane-cad3d", "pane-ga2d", "pane-gait", "pane-stress", "pane-modal", "pane-thermal", "pane-build"):
            self.assertIn(tab_id, html_txt)
        self.assertIn("CONCEPT", html_txt)
        self.assertIn("CalculiX", html_txt)

    def test_webgl_pbr_and_claude_3d_builds_parity_tokens(self) -> None:
        m = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=100.0)
        html_txt = studio.generate_studio_html(m)
        for token in (
            "gl_FrontFacing", "uClipOn", "createShader", "hudCanvas", "glCanvas",
            'id="importFileInput"', "handleImportFile",
            'id="partEditW"', 'id="partEditH"', 'id="partEditD"', 'id="partOffX"', 'id="partColorInput"',
            "lassoPts", 'data-tool="measure"', 'data-tool="change"',
            'id="hipAngleSlider"', 'id="kneeAngleSlider"', 'id="loadForceSlider"',
            "buildLive3mfBytes", "buildLiveBinaryStl", "buildLiveStep", "buildLiveGlb", "buildLiveObj",
            'id="dl3mfBtn"', 'id="dlStlBtn"', 'id="dlStepBtn"', 'id="dlGlbBtn"',
        ):
            self.assertIn(token, html_txt, f"Missing v1.33.0 parity feature: {token}")

    def test_2d_ga_svg_structure(self) -> None:
        m = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=95.0)
        svg = studio.generate_2d_ga_drawing_svg(m)
        self.assertTrue(svg.startswith("<svg"))
        for token in ("CONCEPT", "ANTERIOR", "LATERAL", "SECTION C-C", "MASS &amp; SUBSYSTEM BOM"):
            self.assertIn(token, svg)

    def test_export_studio_bundle_13_files_incl_glb(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            paths = studio.export_studio_bundle(td, profile="complete_sci_12dof", patient_mass_kg=100.0, terrain="stair_ascent")
            self.assertEqual(len(paths), 13)
            for key in ("html_studio", "ga_drawing_svg", "engineering_summary_json", "stl", "3mf", "step", "glb", "obj", "mtl", "cad_script_py", "cutting_template_svg", "assembly_guide_md", "bom_csv"):
                p = Path(paths[key])
                self.assertTrue(p.exists(), f"Missing {key}: {p}")
                self.assertGreater(p.stat().st_size, 150)
            loaded = json.loads(Path(paths["engineering_summary_json"]).read_text(encoding="utf-8"))
            self.assertEqual(loaded["studio_version"], "1.33.0")

    def test_import_file_roundtrip_into_studio_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            paths1 = studio.export_studio_bundle(src, profile="lightweight_hip_2dof")
            dst = Path(td) / "reimported"
            paths2 = studio.export_studio_bundle(dst, imported_file=paths1["3mf"])
            self.assertEqual(len(paths2), 13)
            self.assertIn("imported_model", Path(paths2["html_studio"]).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
