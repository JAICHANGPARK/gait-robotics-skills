#!/usr/bin/env python3
"""Unit tests for lego_manual_booklet_generator.py (pure Python 3 stdlib)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import lego_manual_booklet_generator as lm  # noqa: E402


class TestLegoManualBookletGenerator(unittest.TestCase):
    def test_01_gaitlite_w1_plan_passes_all_invariants(self) -> None:
        plan = lm.build_manual_plan("gaitlite_w1")
        audit = lm.validate_manual_plan(plan)
        self.assertTrue(audit["all_ok"], f"Audit failed: {audit}")
        self.assertEqual(audit["step_count"], 12)
        self.assertEqual(audit["bag_count"], 8)
        self.assertGreaterEqual(audit["cable_step_count"], 2)

    def test_02_exo_12dof_plan_passes_all_invariants(self) -> None:
        plan = lm.build_manual_plan("exo_12dof")
        audit = lm.validate_manual_plan(plan)
        self.assertTrue(audit["all_ok"], f"Audit failed: {audit}")
        self.assertEqual(audit["step_count"], 14)
        self.assertEqual(audit["bag_count"], 9)
        self.assertGreaterEqual(audit["cable_step_count"], 3)

    def test_03_catches_battery_not_last(self) -> None:
        plan = lm.build_manual_plan("gaitlite_w1")
        plan["steps"][0]["is_battery_last"] = True
        audit = lm.validate_manual_plan(plan)
        self.assertFalse(audit["all_ok"])
        self.assertFalse(audit["checks"]["battery_last"])

    def test_04_catches_cable_after_cover_close(self) -> None:
        plan = lm.build_manual_plan("gaitlite_w1")
        plan["steps"][1]["is_cover_close"] = True
        # Move cover close BEFORE step 8 cable
        plan["steps"][-1]["is_cover_close"] = False
        audit = lm.validate_manual_plan(plan)
        self.assertFalse(audit["all_ok"])
        self.assertFalse(audit["checks"]["cable_before_cover"])

    def test_05_flipbook_html_supports_dual_edition_and_offline_mode(self) -> None:
        plan = lm.build_manual_plan("gaitlite_w1")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "flip.html"
            lm.generate_flipbook_html(plan, {}, None, None, None, out)
            txt = out.read_text(encoding="utf-8")
        self.assertIn("Hybrid (Nano Banana 3", txt)
        self.assertIn("Pure Engineering (100% CAD)", txt)
        self.assertIn("J_MOT_L", txt)
        self.assertNotIn("https://", txt)


if __name__ == "__main__":
    unittest.main()
