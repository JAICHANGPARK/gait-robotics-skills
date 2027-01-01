#!/usr/bin/env python3
"""Unit tests for the Open-Source CAD/CAE/Web3D workbench builder & interference auditor."""

from __future__ import annotations

import json
import py_compile
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opensource_cad_cae_web3d_builder as wb


class TestOpensourceCadCaeWeb3d(unittest.TestCase):
    def test_baseline_assembly_passes_all_7_interfaces(self) -> None:
        p = wb.MotorAssemblyParams()
        rep = wb.audit_assembly_interference(p)
        self.assertTrue(rep["all_checks_ok"])
        self.assertEqual(rep["total_interfaces"], 7)
        self.assertEqual(rep["interference_count"], 0)
        self.assertTrue(rep["assumptions"])
        self.assertEqual(len(rep["named_parts"]), 9)

    def test_shaft_diameter_change_without_propagate_flags_collisions(self) -> None:
        p = wb.MotorAssemblyParams()
        _, rep = wb.propagate_shaft_diameter(p, p.shaft_od_mm + 4.0, auto_propagate=False)
        self.assertFalse(rep["all_checks_ok"])
        self.assertGreaterEqual(rep["interference_count"], 3)
        for part in ("bearing_front", "bearing_rear", "rotor_core", "output_flange_or_pulley"):
            self.assertIn(part, rep["mismatched_parts"])

    def test_shaft_diameter_auto_propagate_resolves_collisions(self) -> None:
        p = wb.MotorAssemblyParams()
        upd, rep = wb.propagate_shaft_diameter(p, p.shaft_od_mm + 4.0, auto_propagate=True)
        self.assertTrue(rep["all_checks_ok"], f"Unexpected collisions: {rep}")
        self.assertEqual(rep["interference_count"], 0)
        self.assertAlmostEqual(upd.bearing_id_mm, p.shaft_od_mm + 4.0, places=3)

    def test_rotor_stator_airgap_collision_caught(self) -> None:
        p = wb.MotorAssemblyParams(rotor_od_mm=66.0, stator_id_mm=65.4)
        rep = wb.audit_assembly_interference(p)
        self.assertFalse(rep["all_checks_ok"])
        ag = next(c for c in rep["interfaces"] if c["interface"] == "rotor_od_vs_stator_id_airgap")
        self.assertFalse(ag["ok"])
        self.assertLess(ag["clearance_mm"], 0.0)

    def test_hollow_shaft_precheck_monotonic_and_guarded(self) -> None:
        s1 = wb.compute_hollow_shaft_precheck(26.0, 16.0, 60.0, 450.0)
        s2 = wb.compute_hollow_shaft_precheck(32.0, 16.0, 60.0, 450.0)
        self.assertEqual(s1["solver_status"], "analytic_precheck_only_run_calculix_for_fea")
        self.assertLess(s2["von_mises_mpa"], s1["von_mises_mpa"])
        self.assertGreater(s2["safety_factor"], s1["safety_factor"])
        with self.assertRaises(ValueError):
            wb.compute_hollow_shaft_precheck(20.0, 20.0, 60.0, 450.0)

    def test_exports_9_file_bundle_and_compiles_generated_python(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = wb.MotorAssemblyParams()
            paths = wb.export_opensource_workbench_bundle(p, tmp)
            self.assertEqual(len(paths), 9)
            root = Path(tmp)

            for py_name in (
                "motor_assembly_cadquery.py",
                "shaft_and_brackets_build123d.py",
                "assembly_inspect_freecad.py",
                "motor_em_pyleecan.py",
            ):
                py_compile.compile(str(root / py_name), doraise=True)

            audit = json.loads((root / "assembly_interference_audit.json").read_text(encoding="utf-8"))
            self.assertTrue(audit["all_checks_ok"])
            html = (root / "viewer_threejs_and_model_viewer.html").read_text(encoding="utf-8")
            self.assertIn("VISUAL PROTOTYPE ONLY", html)
            self.assertIn("model-viewer", html)
            self.assertIn("end_windings", html)


if __name__ == "__main__":
    unittest.main()
