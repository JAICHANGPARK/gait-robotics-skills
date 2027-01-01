#!/usr/bin/env python3
"""Unit tests for hierarchical 1,000+ part mechanical assembly eBOM, fasteners, galvanic & mating."""

import tempfile
import unittest
from pathlib import Path

import sys

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from mechanical_assembly_bom_cad import compute_master_assembly_ebom, export_assembly_package


class TestMechanicalAssemblyBomCad(unittest.TestCase):
    def setUp(self) -> None:
        self.ebom = compute_master_assembly_ebom(height_cm=178.0, body_mass_kg=90.0)

    def test_part_count_over_1000_and_all_6_modules(self) -> None:
        s = self.ebom["summary"]
        self.assertGreaterEqual(s["total_physical_part_instances"], 1000)
        self.assertGreaterEqual(s["total_iso_fastener_and_hardware_instances"], 350)
        self.assertGreaterEqual(s["major_modules"], 6)
        self.assertTrue(self.ebom["all_checks_ok"], f"Failed checks: {self.ebom['checks']}")

    def test_fastener_engagement_preload_and_clearance(self) -> None:
        self.assertGreaterEqual(len(self.ebom["fastener_audit"]), 8)
        for fc in self.ebom["fastener_audit"]:
            self.assertTrue(fc["ok"], f"Fastener check failed: {fc}")
            self.assertLessEqual(fc["proof_utilization"], 0.78)
            self.assertGreaterEqual(fc["tool_radial_clr_mm"], fc["min_tool_clr_mm"])

    def test_galvanic_and_medical_compliance_gates(self) -> None:
        c = self.ebom["checks"]
        self.assertTrue(c["galvanic_cfrp_al_isolated_ok"])
        self.assertTrue(c["ul94_v0_shells_ok"])
        self.assertTrue(c["iso10993_skin_liners_ok"])
        self.assertTrue(c["iec80601_rom_hard_stops_ok"])
        self.assertTrue(c["ble6_rf_window_ok"])
        self.assertGreaterEqual(self.ebom["summary"]["raw_cfrp_al_galvanic_delta_v_sce"], 0.9)

    def test_export_package_writes_all_5_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            files = export_assembly_package(self.ebom, Path(td))
            self.assertEqual(len(files), 5)
            for f in files:
                p = Path(f)
                self.assertTrue(p.exists() and p.stat().st_size > 100, f"Missing/empty: {f}")


if __name__ == "__main__":
    unittest.main()
