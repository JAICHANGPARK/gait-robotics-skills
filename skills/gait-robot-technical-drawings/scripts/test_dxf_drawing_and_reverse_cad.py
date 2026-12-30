#!/usr/bin/env python3
"""Pure-stdlib unit tests for dxf_drawing_and_reverse_cad.py (incl. negative tests)."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dxf_drawing_and_reverse_cad as mod  # noqa: E402

SYNTHETIC_DXF = "\n".join([
    "0", "SECTION",
    "2", "ENTITIES",
    "0", "DIMENSION",
    "8", "Dimension",
    "70", "32",
    "1", "126.00",
    "42", "63.000",
    "0", "DIMENSION",
    "8", "Dimension",
    "70", "35",
    "1", "%%C32.0 H7",
    "42", "32.000",
    "0", "ENDSEC",
    "0", "EOF",
    "",
])


class TestDxfDrawingAndReverseCad(unittest.TestCase):
    def test_01_decode_dimtype_bitfields(self) -> None:
        self.assertEqual(mod.decode_dxf_dimtype(0x00), "linear")
        self.assertEqual(mod.decode_dxf_dimtype(0x21), "aligned")
        self.assertEqual(mod.decode_dxf_dimtype(0x22), "angular")
        self.assertEqual(mod.decode_dxf_dimtype(0x23), "diameter")
        self.assertEqual(mod.decode_dxf_dimtype(0x24), "radius")
        self.assertEqual(mod.decode_dxf_dimtype(0x25), "ordinate")

    def test_02_stdlib_ascii_dxf_dim_parser(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "sample.dxf"
            p.write_text(SYNTHETIC_DXF, encoding="utf-8")
            rows = mod.parse_ascii_dxf_dimensions(p)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["kind"], "linear")
            self.assertEqual(rows[0]["text"], "126.00")
            self.assertAlmostEqual(rows[0]["measured_mm"], 63.0, places=3)
            self.assertEqual(rows[1]["kind"], "diameter")
            self.assertIn("32.0", rows[1]["text"])

    def test_03_rejects_missing_and_malformed_dxf(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = pathlib.Path(td) / "nope.dxf"
            with self.assertRaises(FileNotFoundError):
                mod.parse_ascii_dxf_dimensions(missing)
            bad = pathlib.Path(td) / "bad.dxf"
            bad.write_text("not a dxf", encoding="utf-8")
            with self.assertRaises(ValueError):
                mod.parse_ascii_dxf_dimensions(bad)

    def test_04_cli_demo_exits_zero(self) -> None:
        self.assertEqual(mod.main(["demo"]), 0)


if __name__ == "__main__":
    unittest.main()
