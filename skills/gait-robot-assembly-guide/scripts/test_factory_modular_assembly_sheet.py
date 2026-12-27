#!/usr/bin/env python3
"""Unit tests for factory_modular_assembly_sheet.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import factory_modular_assembly_sheet as fa  # noqa: E402


class TestFactoryModularAssemblySheet(unittest.TestCase):
    def test_01_generates_white_paper_iso_sheets_with_comm_and_torque(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for preset, token in (("gaitlite", "GW1-ASM-STD-001"), ("exo12dof", "EXO-ASM-STD-001")):
                out = Path(td) / f"{preset}_asm.svg"
                self.assertEqual(fa.main(["--preset", preset, "--out-svg", str(out)]), 0)
                txt = out.read_text(encoding="utf-8")
                ET.fromstring(txt)
                self.assertIn('fill="#FFFFFF"', txt)
                self.assertIn(token, txt)
                self.assertIn("Sensor/Comm:", txt)
                self.assertIn("Torque:", txt)
                self.assertIn("Mate:", txt)
                self.assertIn("LOCTITE KEY:", txt)
                self.assertIn("Fastener DFA:", txt)


if __name__ == "__main__":
    unittest.main()
