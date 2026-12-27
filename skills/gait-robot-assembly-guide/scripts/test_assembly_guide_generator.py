#!/usr/bin/env python3
"""Unit tests for assembly_guide_generator.py (pure Python 3 stdlib)."""

from __future__ import annotations

import copy
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import assembly_guide_generator as agg  # noqa: E402


SCRATCH_ROOT = Path.home() / ".gemini" / "antigravity" / "scratch"
GAITLITE_BOM = SCRATCH_ROOT / "lightweight-daily-hip-robot/cad/manufacturing_bom.csv"
EXO12_EBOM = SCRATCH_ROOT / "heavy-sci-100kg-robot/hardware/master_assembly_cad/master_assembly_ebom.json"


class TestAssemblyGuideGenerator(unittest.TestCase):
    def test_01_real_gaitlite_bom_100pct_pass(self) -> None:
        if not GAITLITE_BOM.exists():
            self.skipTest("Local GaitLite BOM absent")
        bom = agg.load_gaitlite_bom_csv(GAITLITE_BOM)
        self.assertEqual(len(bom), 51)
        plan = agg.build_gaitlite_plan(bom, lang="ko")
        res = agg.validate_assembly_plan(plan, bom)
        self.assertTrue(res["all_checks_ok"], f"Failed: {res}")
        self.assertEqual(res["bom_coverage_pct"], 100.0)
        self.assertEqual(res["missing_parts"], [])
        self.assertEqual(res["unknown_parts"], [])
        self.assertEqual(res["qty_mismatches"], [])
        self.assertEqual(res["bom_total_instances"], 146)

    def test_02_real_exo12dof_ebom_100pct_pass(self) -> None:
        if not EXO12_EBOM.exists():
            self.skipTest("Local Exo12DOF eBOM absent")
        bom, meta = agg.load_exo12dof_ebom_json(EXO12_EBOM)
        self.assertEqual(len(bom), 160)
        plan = agg.build_exo12dof_plan(bom, ebom_meta=meta, lang="ko")
        res = agg.validate_assembly_plan(plan, bom)
        self.assertTrue(res["all_checks_ok"], f"Failed: {res}")
        self.assertEqual(res["bom_coverage_pct"], 100.0)
        self.assertEqual(res["missing_parts"], [])
        self.assertEqual(res["unknown_parts"], [])
        self.assertEqual(res["qty_mismatches"], [])
        self.assertEqual(res["bom_total_instances"], 1993)

    def test_03_cycle_detection(self) -> None:
        bom = agg._demo_gaitlite_bom()
        plan = agg.build_gaitlite_plan(bom, lang="en")
        bad = copy.deepcopy(plan)
        bad["steps"][0]["depends_on"] = ["GL-09"]  # cycle back from last step
        res = agg.validate_assembly_plan(bad, bom)
        self.assertFalse(res["dag_acyclic"])
        self.assertFalse(res["all_checks_ok"])

    def test_04_missing_bom_part_caught(self) -> None:
        bom = agg._demo_gaitlite_bom()
        plan = agg.build_gaitlite_plan(bom, lang="ko")
        bad = copy.deepcopy(plan)
        for s in bad["steps"]:
            s["parts"] = [p for p in s["parts"] if p["part_no"] != "LW-101"]
        res = agg.validate_assembly_plan(bad, bom)
        self.assertFalse(res["safety_checks"]["bom_reconciled"])
        self.assertIn("LW-101", res["missing_parts"])
        self.assertLess(res["bom_coverage_pct"], 100.0)

    def test_05_battery_before_pcba_caught(self) -> None:
        bom = agg._demo_gaitlite_bom()
        plan = agg.build_gaitlite_plan(bom, lang="en")
        bad = copy.deepcopy(plan)
        # Move battery step GL-09 to depend on nothing and force GL-03 (PCBA) to depend on GL-09
        for s in bad["steps"]:
            if s["step_id"] == "GL-09":
                s["depends_on"] = []
            elif s["step_id"] == "GL-03":
                s["depends_on"] = ["GL-09"]
            elif s["step_id"] == "GL-08":
                s["depends_on"] = ["GL-07"]
        res = agg.validate_assembly_plan(bad, bom)
        self.assertFalse(res["safety_checks"]["battery_last"])
        self.assertFalse(res["all_checks_ok"])

    def test_06_over_torque_and_missing_esd_caught(self) -> None:
        bom = agg._demo_gaitlite_bom()
        plan = agg.build_gaitlite_plan(bom, lang="en")
        bad = copy.deepcopy(plan)
        for s in bad["steps"]:
            if s["step_id"] == "GL-03":
                s["esd_required"] = False
                s["torques"].append({"joint": "Test", "thread": "M3", "qty": 1, "torque_nm": 4.5, "retention": "dry"})
        res = agg.validate_assembly_plan(bad, bom)
        self.assertFalse(res["safety_checks"]["esd_on_pcba"])
        self.assertFalse(res["safety_checks"]["torque_within_iso"])
        self.assertFalse(res["all_checks_ok"])

    def test_07_end_to_end_export_and_mermaid_dag(self) -> None:
        bom = agg._demo_gaitlite_bom()
        plan = agg.build_gaitlite_plan(bom, lang="ko")
        res = agg.validate_assembly_plan(plan, bom)
        with tempfile.TemporaryDirectory() as td:
            paths = agg.write_exports(plan, bom, res, Path(td))
            md = Path(paths["markdown"]).read_text(encoding="utf-8")
            self.assertIn("```mermaid", md)
            self.assertIn("flowchart TD", md)
            self.assertIn("QC-08", md)
            for tok in ("Loctite 222", "Loctite 243", "Loctite 263", "Loctite 609", "SF 7649", "DFA"):
                self.assertIn(tok, md)
            self.assertTrue(Path(paths["json"]).exists())
            self.assertTrue(Path(paths["csv"]).exists())
            csv_lines = Path(paths["csv"]).read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(csv_lines), len(plan["steps"]) + 1)


if __name__ == "__main__":
    unittest.main()
