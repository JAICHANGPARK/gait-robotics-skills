#!/usr/bin/env python3
"""Unit tests for cable_harness_nailboard_generator.py (pure Python 3 stdlib)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cable_harness_nailboard_generator as ng  # noqa: E402


class TestCableHarnessNailboardGenerator(unittest.TestCase):
    def test_01_both_presets_generate_valid_svg_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for preset, min_wires in (("gaitlite", 8), ("exo12dof", 8)):
                svg_p = Path(td) / f"{preset}.svg"
                js_p = Path(td) / f"{preset}.json"
                rc = ng.main(["--preset", preset, "--out-svg", str(svg_p), "--out-json", str(js_p)])
                self.assertEqual(rc, 0)
                txt = svg_p.read_text(encoding="utf-8")
                self.assertIn("<svg", txt)
                self.assertIn("360°", txt)
                man = json.loads(js_p.read_text(encoding="utf-8"))
                self.assertGreaterEqual(man["wire_count"], min_wires)

    def test_02_reads_real_cutlist_csv(self) -> None:
        csv_p = Path.home() / ".gemini" / "antigravity" / "scratch" / "lightweight-daily-hip-robot/electrical_harness/wire_harness_cutlist.csv"
        if not csv_p.exists():
            self.skipTest("Sample CSV absent")
        wires = ng.load_cutlist(csv_p)
        self.assertGreaterEqual(len(wires), 5)


if __name__ == "__main__":
    unittest.main()
