#!/usr/bin/env python3
"""Unit tests for pure-stdlib iso_drawing_engine.py."""

from __future__ import annotations

import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import sys

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from iso_drawing_engine import ZONE_ROWS, IsoDrawingSheet, _demo_sheet


class TestIsoDrawingEngine(unittest.TestCase):
    def test_demo_svg_is_well_formed_xml(self) -> None:
        svg = _demo_sheet().to_svg()
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn('viewBox="0 0 841.0 594.0"', svg)

    def test_iso5457_zone_grid_present(self) -> None:
        sh = IsoDrawingSheet()
        sh.draw_border_and_zones()
        svg = sh.to_svg()
        for i in range(1, 17):
            self.assertIn(f">{i}</text>", svg)
        for ch in ZONE_ROWS:
            self.assertIn(f">{ch}</text>", svg)

    def test_iso7200_title_block_fields_and_status_banner(self) -> None:
        sh = IsoDrawingSheet(
            drawing_no="GW1-GA-101",
            title="GENERAL ARRANGEMENT",
            status="PROTOTYPE — FOR DFM / RFQ REVIEW",
            scale="1:2",
            sheet_no="1 of 4",
        )
        sh.draw_title_block()
        svg = sh.to_svg()
        for token in ("GW1-GA-101", "GENERAL ARRANGEMENT", "PROTOTYPE — FOR DFM / RFQ REVIEW", "1 of 4", "1:2", "REV"):
            self.assertIn(token, svg)

    def test_hatching_patterns_defined(self) -> None:
        svg = _demo_sheet().to_svg()
        for pat in ("hatch45", "hatch135", "hatch_wide", "hatch_cross"):
            self.assertIn(f'id="{pat}"', svg)
        self.assertIn('fill="url(#hatch45)"', svg)

    def test_dimensions_and_callouts_render_arrowheads(self) -> None:
        svg = _demo_sheet().to_svg()
        self.assertIn('marker-start="url(#arrowStart)"', svg)
        self.assertIn('marker-end="url(#arrowEnd)"', svg)
        self.assertIn("120.0 mm", svg)
        self.assertIn("Hatched Cut Region", svg)

    def test_checks_table_and_save_svg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "sheet.svg"
            _demo_sheet().save_svg(out)
            self.assertTrue(out.exists())
            txt = out.read_text(encoding="utf-8")
            self.assertIn("CHECKS ON THE ARRANGEMENT", txt)
            self.assertIn("1922.2", txt)
            self.assertIn("PASS", txt)


if __name__ == "__main__":
    unittest.main()
