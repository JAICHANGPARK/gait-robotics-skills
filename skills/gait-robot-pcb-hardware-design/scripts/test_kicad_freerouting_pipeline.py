#!/usr/bin/env python3
"""Unit tests for kicad_freerouting_pipeline.py (pure Python 3 stdlib)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_freerouting_pipeline import discover_eda_tools, summarize_kicad_drc_json


class TestKicadFreeroutingPipeline(unittest.TestCase):
    def test_discover_eda_tools_returns_expected_keys(self) -> None:
        tools = discover_eda_tools()
        for key in ("kicad_cli", "kicad_python", "java", "freerouting_jar"):
            self.assertIn(key, tools)

    def test_summarize_drc_clean_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.json"
            p.write_text(json.dumps({
                "kicad_version": "10.0.9",
                "violations": [{"severity": "warning", "type": "silk_over_copper", "description": "minor"}],
                "unconnected_items": [],
            }), encoding="utf-8")
            s = summarize_kicad_drc_json(p)
            self.assertTrue(s["passed"])
            self.assertEqual(s["error_count"], 0)
            self.assertEqual(s["warning_count"], 1)
            self.assertEqual(s["unconnected_count"], 0)

    def test_summarize_drc_catches_errors_and_unconnected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text(json.dumps({
                "kicad_version": "10.0.9",
                "violations": [
                    {"severity": "error", "type": "clearance", "description": "pad clearance 0.08 < 0.12"},
                    {"severity": "error", "type": "shorting_items", "description": "GND shorted to 3V3"},
                ],
                "unconnected_items": [{"description": "Missing connection U1-1 to R1-1"}],
            }), encoding="utf-8")
            s = summarize_kicad_drc_json(p)
            self.assertFalse(s["passed"])
            self.assertEqual(s["error_count"], 2)
            self.assertEqual(s["unconnected_count"], 1)
            self.assertEqual(s["violation_types"]["clearance"], 1)
            self.assertEqual(s["violation_types"]["shorting_items"], 1)


if __name__ == "__main__":
    unittest.main()
