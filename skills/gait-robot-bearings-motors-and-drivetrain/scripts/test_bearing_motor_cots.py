#!/usr/bin/env python3
"""Unit tests for bearing life (ISO 281/THK), motor blueprint & COTS compatibility engine."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bearing_motor_cots_and_assembly_designer as bm


class TestBearingMotorCots(unittest.TestCase):
    def test_thk_crossed_roller_passes_while_single_ball_fails(self) -> None:
        ru = bm.analyze_bearing_life("THK_RU66", f_radial_n=1000.0, f_axial_n=400.0, moment_nm=120.0)
        ball = bm.analyze_bearing_life("BALL_6806_2RS", f_radial_n=1000.0, f_axial_n=400.0, moment_nm=120.0)
        self.assertTrue(ru["ok"], f"Expected THK_RU66 PASS: {ru}")
        self.assertFalse(ball["ok"])
        self.assertTrue(ball["single_bearing_moment_warning"])

    def test_overturning_moment_monotonicity(self) -> None:
        low = bm.analyze_bearing_life("THK_RU66", moment_nm=40.0)
        high = bm.analyze_bearing_life("THK_RU66", moment_nm=160.0)
        self.assertGreater(high["pc_n"], low["pc_n"])
        self.assertLess(high["l10_mrev"], low["l10_mrev"])
        self.assertLess(high["l10_hours"], low["l10_hours"])

    def test_cots_motor_recommender_hollow_shaft_filter(self) -> None:
        hollow = bm.recommend_cots_motors(required_joint_torque_nm=25.0, gear_ratio=10.0, require_hollow_shaft=True)
        self.assertGreaterEqual(len(hollow), 3)
        self.assertTrue(all(x["hollow_shaft"] for x in hollow))
        any_m = bm.recommend_cots_motors(required_joint_torque_nm=14.0, gear_ratio=10.0, require_hollow_shaft=False)
        self.assertTrue(any(x["key"] == "tmotor_ak80_9" for x in any_m))

    def test_integrated_driver_conflict_caught(self) -> None:
        res = bm.check_motor_driver_compatibility("tmotor_ak80_9", "odrive_pro")
        self.assertFalse(res["compatible"])
        self.assertFalse(res["gates"]["no_double_driver"])
        self.assertTrue(any("INTEGRATED_DRIVER_CONFLICT" in r for r in res["reasons"]))

    def test_clinical_sci_sto_gate(self) -> None:
        ok_elmo = bm.check_motor_driver_compatibility("kollmorgen_tbm2g_085", "elmo_gold_twitter", clinical_sci=True)
        bad_moteus = bm.check_motor_driver_compatibility("kollmorgen_tbm2g_085", "mjbots_moteus", clinical_sci=True)
        self.assertTrue(ok_elmo["compatible"], f"Expected Elmo PASS: {ok_elmo}")
        self.assertFalse(bad_moteus["compatible"])
        self.assertFalse(bad_moteus["gates"]["clinical_sto_ok"])

    def test_low_inductance_pwm_ripple_20khz_vs_80khz(self) -> None:
        r20 = bm.check_motor_driver_compatibility("tq_ilm_70x18", "custom_stm32g474_drv8353", f_sw_khz=20.0)
        r80 = bm.check_motor_driver_compatibility("tq_ilm_70x18", "custom_stm32g474_drv8353", f_sw_khz=80.0)
        self.assertFalse(r20["gates"]["pwm_ripple_ok"])
        self.assertTrue(r80["gates"]["pwm_ripple_ok"])
        self.assertTrue(r80["compatible"])

    def test_export_4_file_package_and_valid_svg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = bm.export_motor_and_bearing_package(tmp)
            self.assertEqual(len(paths), 4)
            root = Path(tmp)
            ET.fromstring((root / "motor_exploded_assembly.svg").read_text(encoding="utf-8"))
            sop = (root / "MOTOR_FABRICATION_AND_ASSEMBLY_SOP.md").read_text(encoding="utf-8")
            self.assertIn("non-magnetic feeler shims", sop.lower())
            self.assertIn("Hi-Pot", sop)
            rep = json.loads((root / "bearing_motor_compat_report.json").read_text(encoding="utf-8"))
            self.assertTrue(rep["bearing"]["ok"])
            self.assertTrue(rep["selected_pair"]["compatible"])
            with (root / "cots_motor_driver_compatibility.csv").open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), len(bm.COTS_MOTORS) * len(bm.COTS_DRIVERS))


if __name__ == "__main__":
    unittest.main()
