#!/usr/bin/env python3
"""Unit tests for motor_driver_matcher_and_schematic.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import motor_driver_matcher_and_schematic as mdm


class TestMotorDriverMatcherAndSchematic(unittest.TestCase):
    def test_low_inductance_fails_20khz_passes_80khz_gan(self) -> None:
        motor = mdm.MOTOR_PRESETS["low_inductance_qdd_48v"]
        m20 = mdm.analyze_motor_driver_match(motor, f_sw_khz=20.0)
        m80 = mdm.analyze_motor_driver_match(motor, f_sw_khz=80.0)

        self.assertFalse(m20["analysis"]["ripple_ok"])
        self.assertTrue(m80["analysis"]["ripple_ok"])
        self.assertTrue(m80["analysis"]["recommend_gan"])
        self.assertIn("EPC2302", m80["analysis"]["recommended_custom_topology"])

    def test_complete_sci_cots_matching(self) -> None:
        motor = mdm.MOTOR_PRESETS["complete_sci_frameless_48v"]
        res = mdm.analyze_motor_driver_match(motor, f_sw_khz=40.0)
        self.assertIn("synapticon_somanet_circulo_9", res["compatible_cots_keys"])
        self.assertIn("elmo_platinum_twitter_50a", res["compatible_cots_keys"])
        self.assertNotIn("moteus_r4_11", res["compatible_cots_keys"])
        self.assertNotIn("odrive_pro", res["compatible_cots_keys"])

    def test_undervoltage_bus_flagged(self) -> None:
        motor = dict(mdm.MOTOR_PRESETS["complete_sci_frameless_48v"])
        motor["v_bus_v"] = 24.0
        res = mdm.analyze_motor_driver_match(motor, f_sw_khz=40.0)
        self.assertFalse(res["analysis"]["voltage_margin_ok"])

    def test_export_7block_schematic_package(self) -> None:
        res = mdm.analyze_motor_driver_match(mdm.MOTOR_PRESETS["complete_sci_frameless_48v"], f_sw_khz=40.0)
        with tempfile.TemporaryDirectory() as tmp:
            files = mdm.export_7block_schematic_package(tmp, res)
            self.assertEqual(len(files), 4)
            # Check JSON valid
            loaded = json.loads((Path(tmp) / "motor_driver_match_report.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded["schema"], "motor_driver_match_report_v1")
            # Check Mermaid valid
            mmd = (Path(tmp) / "motor_driver_7block_schematic.mmd").read_text(encoding="utf-8")
            self.assertIn("flowchart LR", mmd)
            self.assertIn("EN_GATE_HW", mmd)
            # Check CSV has 14+ net rows
            csv_lines = (Path(tmp) / "motor_driver_netlist_pinmap.csv").read_text(encoding="utf-8").splitlines()
            self.assertGreaterEqual(len(csv_lines), 15)
            # Check KiCad S-expression balanced parentheses
            sch = (Path(tmp) / "motor_driver_3phase_starter.kicad_sch").read_text(encoding="utf-8")
            self.assertEqual(sch.count("("), sch.count(")"))
            self.assertIn("(kicad_sch", sch)


if __name__ == "__main__":
    unittest.main()
