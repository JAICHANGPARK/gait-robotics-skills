#!/usr/bin/env python3
"""Unit tests for the offline Claude 3D Builds-parity Exoskeleton Studio."""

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

    def test_claude_3d_builds_interactive_controls_present(self) -> None:
        m = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=100.0)
        html_txt = studio.generate_studio_html(m)
        for token in (
            'data-tool="measure"',
            'data-tool="change"',
            'id="clipXOn"',
            'id="clipYOn"',
            'id="clipZOn"',
            'id="clipXFlip"',
            'id="shadeMode"',
            'id="camPresets"',
            'id="partsList"',
            'id="pelvisWInput"',
            'id="thighOdInput"',
            'id="wallInput"',
            'id="boreIdInput"',
            'id="pushBtn"',
            'id="estopBtn"',
            'id="dlStlBtn"',
            'id="dlObjBtn"',
            'id="dlBomBtn"',
            'id="dlPinsBtn"',
            'clipPolyAgainstPlane',
            'buildLiveStlAscii',
        ):
            self.assertIn(token, html_txt, f"Missing Claude 3D Builds feature token: {token}")

    def test_2d_ga_svg_structure(self) -> None:
        m = studio.compute_exoskeleton_studio_model("complete_sci_12dof", patient_mass_kg=95.0)
        svg = studio.generate_2d_ga_drawing_svg(m)
        self.assertTrue(svg.startswith("<svg"))
        for token in ("CONCEPT", "ANTERIOR", "LATERAL", "SECTION C-C", "MASS &amp; SUBSYSTEM BOM"):
            self.assertIn(token, svg)

    def test_export_studio_bundle_12_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            paths = studio.export_studio_bundle(td, profile="complete_sci_12dof", patient_mass_kg=100.0, terrain="stair_ascent")
            self.assertEqual(len(paths), 12)
            for key in ("html_studio", "ga_drawing_svg", "engineering_summary_json", "stl", "3mf", "step", "obj", "mtl", "cad_script_py", "cutting_template_svg", "assembly_guide_md", "bom_csv"):
                p = Path(paths[key])
                self.assertTrue(p.exists(), f"Missing {key}: {p}")
                self.assertGreater(p.stat().st_size, 150)
            loaded = json.loads(Path(paths["engineering_summary_json"]).read_text(encoding="utf-8"))
            self.assertEqual(loaded["studio_version"], "1.31.0")
            self.assertEqual(loaded["dof"], 12)


if __name__ == "__main__":
    unittest.main()
