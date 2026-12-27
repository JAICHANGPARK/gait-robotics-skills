#!/usr/bin/env python3
"""Unit tests for pure-stdlib motor_frame_leg_assembly_sheet.py."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import motor_frame_leg_assembly_sheet as mfl  # noqa: E402


class TestMotorFrameLegAssemblySheet(unittest.TestCase):
    def test_exo12dof_coupling_and_leg_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = mfl.generate_motor_frame_and_leg_sheets("exo12dof", pathlib.Path(td))
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["sheet_count"], 2)
            cpl = pathlib.Path(rep["svg_paths"][0]).read_text(encoding="utf-8")
            leg = pathlib.Path(rep["svg_paths"][1]).read_text(encoding="utf-8")
            ET.fromstring(cpl)
            ET.fromstring(leg)
            for tok in ("Loctite 222", "Loctite 243", "Loctite 263", "Loctite 609", "SF 7649", "NO ANAEROBIC", "Dykem Cross-Check", "ISO 2338", "30%", "70%", "100%"):
                self.assertIn(tok, cpl)
            for tok in ("SECTION A–A", "MGN12H ±15 mm", "G10/GFRP", "Y-AXIS NEUTRAL", "L1", "L6", "SF7649"):
                self.assertIn(tok, leg)

    def test_gaitlite_coupling_and_leg_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = mfl.generate_motor_frame_and_leg_sheets("gaitlite", pathlib.Path(td))
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["sheet_count"], 2)
            cpl = pathlib.Path(rep["svg_paths"][0]).read_text(encoding="utf-8")
            leg = pathlib.Path(rep["svg_paths"][1]).read_text(encoding="utf-8")
            ET.fromstring(cpl)
            ET.fromstring(leg)
            for tok in ("LW-111", "LW-201", "LW-208", "LW-301", "Loctite 243", "Loctite 609", "NO ANAEROBIC"):
                self.assertIn(tok, cpl)
            for tok in ("GW1-LEG-301", "Ø6 H7 ±12°", "LW-304", "LW-306", "G10", "L1", "L6"):
                self.assertIn(tok, leg)


if __name__ == "__main__":
    unittest.main()
