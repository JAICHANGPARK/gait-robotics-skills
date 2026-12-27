#!/usr/bin/env python3
"""Unit tests for pure-stdlib system_power_tree_diagram.py."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import system_power_tree_diagram as spt  # noqa: E402


class TestSystemPowerTreeDiagram(unittest.TestCase):
    def test_exo12dof_8_rails_valid_svg_and_budget(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = spt.generate_power_tree("exo12dof", pathlib.Path(td))
            self.assertTrue(rep["ok"])
            self.assertEqual(rep["count"], 1)
            item = rep["outputs"][0]
            self.assertEqual(item["rail_count"], 8)
            self.assertTrue(item["brownout_margin_ok"])
            svg = pathlib.Path(item["svg_path"]).read_text(encoding="utf-8")
            ET.fromstring(svg)
            for tok in ("2×MOPP", "BQ76952", "+48V_MOTOR_SW", "+48V_UNSW", "+24V_BRAKE", "+12V_FAN_AUX", "+5V_SYS", "+5V_ISO", "+3.3V_MCU", "+3.3V_ANA", "+1.8V_VDDIO", "TPS7A2033", "STO", "54 V Clamp"):
                self.assertIn(tok, svg)
            b = json.loads(pathlib.Path(item["json_path"]).read_text(encoding="utf-8"))
            self.assertGreater(b["est_runtime_h"], 1.5)
            self.assertGreater(b["total_avg_input_w"], b["total_avg_load_w"])

    def test_gaitlite_6_rails_valid_svg_and_budget(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = spt.generate_power_tree("gaitlite", pathlib.Path(td))
            self.assertTrue(rep["ok"])
            item = rep["outputs"][0]
            self.assertEqual(item["rail_count"], 6)
            self.assertTrue(item["brownout_margin_ok"])
            svg = pathlib.Path(item["svg_path"]).read_text(encoding="utf-8")
            ET.fromstring(svg)
            for tok in ("USB-C PD", "BQ25756", "BQ76942", "BQ34Z100", "+21.6V_MOTOR_SW", "+21.6V_UNSW", "+5V_SYS", "+3.3V_MCU", "+3.3V_RF", "+3.3V_ANA", "+1.8V_VDDIO", "nRF54L15"):
                self.assertIn(tok, svg)
            b = json.loads(pathlib.Path(item["json_path"]).read_text(encoding="utf-8"))
            self.assertGreater(b["est_runtime_h"], 2.0)

    def test_all_preset_outputs_both(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rep = spt.generate_power_tree("all", pathlib.Path(td))
            self.assertEqual(rep["count"], 2)


if __name__ == "__main__":
    unittest.main()
