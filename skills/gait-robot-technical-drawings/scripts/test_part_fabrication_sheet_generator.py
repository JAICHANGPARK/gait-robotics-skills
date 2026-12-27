#!/usr/bin/env python3
"""Unit tests for pure-stdlib part_fabrication_sheet_generator.py."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import part_fabrication_sheet_generator as pfg  # noqa: E402


class TestPartFabricationSheetGenerator(unittest.TestCase):
    def test_exo12dof_3_sheets_18_parts_valid_svg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            rep = pfg.generate_part_fabrication_sheets("exo12dof", out)
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["sheet_count"], 3)
            self.assertEqual(rep["part_count"], 18)
            for p_str in rep["svg_paths"]:
                txt = pathlib.Path(p_str).read_text(encoding="utf-8")
                ET.fromstring(txt)  # Must be valid XML
                self.assertIn("PROTOTYPE — FOR CNC / MOLD RFQ", txt)
                self.assertIn("H7", txt)
                self.assertIn("Ra ", txt)
            joined = "\n".join(pathlib.Path(s).read_text(encoding="utf-8") for s in rep["svg_paths"])
            for token in ("PEL-101", "PEL-103", "PEL-125/126", "QDD-201", "QDD-202", "THG-301", "THG-302", "THG-304", "THG-305", "THG-307", "SHK-401/402", "FT-502B", "FT-501", "FT-504", "THG-309", "PEL-108", "THG-303", "G10", "NO anaerobic Loctite", "SF 7649"):
                self.assertIn(token, joined)

    def test_gaitlite_2_sheets_12_parts_valid_svg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            rep = pfg.generate_part_fabrication_sheets("gaitlite", out)
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["sheet_count"], 2)
            self.assertEqual(rep["part_count"], 12)
            for p_str in rep["svg_paths"]:
                txt = pathlib.Path(p_str).read_text(encoding="utf-8")
                ET.fromstring(txt)
            joined = "\n".join(pathlib.Path(s).read_text(encoding="utf-8") for s in rep["svg_paths"])
            for token in ("LW-102", "LW-111", "LW-112", "LW-201", "LW-204", "LW-208", "LW-301", "LW-303/302", "LW-304", "LW-306", "LW-307", "LW-308/104", "k6", "g6", "PCD Ø35.00", "G10"):
                self.assertIn(token, joined)

    def test_all_preset_generates_5_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = pfg.generate_part_fabrication_sheets("all", pathlib.Path(td))
            self.assertEqual(rep["sheet_count"], 5)
            self.assertEqual(rep["part_count"], 30)


if __name__ == "__main__":
    unittest.main()
