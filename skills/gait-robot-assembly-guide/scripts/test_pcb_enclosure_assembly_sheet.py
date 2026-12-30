#!/usr/bin/env python3
"""Unit tests for pcb_enclosure_assembly_sheet.py (pure Python 3 stdlib)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcb_enclosure_assembly_sheet as gen  # noqa: E402


class TestPCBEnclosureAssemblySheet(unittest.TestCase):
    def test_preset_all_white_paper_and_three_stations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "all_pcba.svg"
            rep = gen.generate_pcb_enclosure_assembly_svg("all", out)
            self.assertEqual(rep["station_count"], 3)
            svg = out.read_text(encoding="utf-8")
            self.assertIn('fill="#FFFFFF"', svg)
            self.assertIn("PelvicHub-8L", svg)
            self.assertIn("JointRing-6L", svg)
            self.assertIn("GaitLite-4L", svg)

    def test_hardware_integration_keywords_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "all_pcba.svg"
            gen.generate_pcb_enclosure_assembly_svg("all", out)
            svg = out.read_text(encoding="utf-8")
            for kw in ("TIM", "Poka-Yoke", "Star-GND", "Torque", "Radial Blower", "AS5047P", "BLE 6.0 RF Window", "Aerogel", "XT60", "15S4P", "LiFePO4", "6S1P", "21700", "XT30", "BMS"):
                self.assertIn(kw, svg, f"Missing required assembly annotation: {kw}")

    def test_preset_exo12dof_only_has_two_stations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "exo.svg"
            rep = gen.generate_pcb_enclosure_assembly_svg("exo12dof", out)
            self.assertEqual(rep["station_count"], 2)
            svg = out.read_text(encoding="utf-8")
            self.assertIn("PelvicHub-8L", svg)
            self.assertIn("JointRing-6L", svg)
            self.assertNotIn("GaitLite-4L", svg)

    def test_preset_gaitlite_only_has_one_station(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gl.svg"
            rep = gen.generate_pcb_enclosure_assembly_svg("gaitlite", out)
            self.assertEqual(rep["station_count"], 1)
            svg = out.read_text(encoding="utf-8")
            self.assertIn("GaitLite-4L", svg)
            self.assertNotIn("JointRing-6L", svg)

    def test_cli_runs_cleanly(self) -> None:
        script = SCRIPT_DIR / "pcb_enclosure_assembly_sheet.py"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cli_out.svg"
            proc = subprocess.run(
                [sys.executable, str(script), "--preset", "all", "--out-svg", str(out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
