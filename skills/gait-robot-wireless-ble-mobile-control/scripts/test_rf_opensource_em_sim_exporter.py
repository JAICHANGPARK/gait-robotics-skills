#!/usr/bin/env python3
"""Unit tests for open-source RF/EM simulation suite exporter."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rf_opensource_em_sim_exporter as rfem


class TestRfOpensourceEmSimExporter(unittest.TestCase):
    def test_tool_catalog_complete(self) -> None:
        ids = {t["id"] for t in rfem.OPENSOURCE_RF_EM_TOOLS}
        for req in ("openems", "gerber2ems", "palace", "scikit_rf", "ngspice_rf", "elmer_fem", "paraview_fairbeam"):
            self.assertIn(req, ids)

    def test_2g45_vs_5g5_scaling_and_tissue_phantom(self) -> None:
        s2 = rfem.compute_analytical_rf_seed(2.45)
        s5 = rfem.compute_analytical_rf_seed(5.5)
        self.assertEqual(s2["analysis_mode"], "analytical_precheck_not_fullwave")
        self.assertLess(s5["lambda_g_fr4_mm"], s2["lambda_g_fr4_mm"])
        self.assertLess(s5["via_fence_lambda20_mm"], s2["via_fence_lambda20_mm"])
        self.assertLess(s5["via_fence_lambda20_mm"], 1.6)
        self.assertLess(rfem.compute_analytical_rf_seed(5.8)["via_fence_lambda20_mm"], 1.5)
        self.assertGreater(s5["tissue_phantom"]["sigma_s_m"], s2["tissue_phantom"]["sigma_s_m"])

    def test_exports_6_valid_solver_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = rfem.export_opensource_rf_sim_suite(td, band_ghz=2.45, enclosure="aluminum", body_separation_mm=12.0)
            self.assertEqual(res["files_exported"], 6)
            root = Path(td)
            manifest = json.loads((root / "rf_em_sim_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["enclosure"], "aluminum")
            self.assertIn("Sim4Life", manifest["commercial_sar_reference_note"])

    def test_exported_python_scripts_ast_valid(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rfem.export_opensource_rf_sim_suite(td, band_ghz=5.5, enclosure="pc_abs")
            root = Path(td)
            ast.parse((root / "openems_pcb_antenna_and_sar.py").read_text(encoding="utf-8"))
            ast.parse((root / "skrf_postprocess_vna_and_s11.py").read_text(encoding="utf-8"))

    def test_exported_json_configs_valid(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rfem.export_opensource_rf_sim_suite(td, band_ghz=2.45, enclosure="cfrp")
            root = Path(td)
            g2e = json.loads((root / "gerber2ems_stackup.json").read_text(encoding="utf-8"))
            self.assertEqual(len(g2e["ports"]), 1)
            pal = json.loads((root / "palace_rf_enclosure_fem.json").read_text(encoding="utf-8"))
            self.assertEqual(pal["Problem"]["Type"], "Driven")
            self.assertTrue(len(pal["Boundaries"]["PEC"]["Attributes"]) > 0)

    def test_exported_ngspice_lpf_deck_valid(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rfem.export_opensource_rf_sim_suite(td, band_ghz=2.45)
            cir = (Path(td) / "ngspice_rf_pi_match_and_lpf.cir").read_text(encoding="utf-8")
            self.assertIn(".ac dec", cir)
            self.assertIn("s21_h2", cir)
            self.assertIn("s21_h3", cir)
            self.assertIn(".end", cir)


if __name__ == "__main__":
    unittest.main()
