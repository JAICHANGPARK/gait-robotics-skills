#!/usr/bin/env python3
"""Unit tests for 9-axis IMU + Magnetometer selector & datasheet validator."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from imu_9axis_selector_and_validator import (
    DEPRECATED_PARTS,
    IMU_9AXIS_CATALOG,
    default_gaitlite_design,
    recommend_9axis_imu,
    validate_imu_circuit,
)


class TestImu9AxisSelector(unittest.TestCase):
    def test_catalog_has_7_verified_profiles_and_deprecated_list(self) -> None:
        self.assertEqual(len(IMU_9AXIS_CATALOG), 7)
        self.assertIn("ICM-20948", DEPRECATED_PARTS)
        self.assertIn("BMX160", DEPRECATED_PARTS)

    def test_gaitlite_default_icm42688p_bmm350_passes(self) -> None:
        res = validate_imu_circuit("icm42688p_bmm350", default_gaitlite_design())
        self.assertTrue(res["all_checks_ok"], res["issues"])
        self.assertEqual(res["issue_count"], 0)
        self.assertEqual(res["warnings"], [])

    def test_bmm350_3v3_on_vdd_is_caught_as_damage_risk(self) -> None:
        bad = default_gaitlite_design()
        bad["mag_vdd_v"] = 3.3
        res = validate_imu_circuit("icm42688p_bmm350", bad)
        self.assertFalse(res["all_checks_ok"])
        self.assertTrue(any("DAMAGE RISK" in msg for msg in res["issues"]))

    def test_bmm350_missing_crst_cap_and_ldo_caught(self) -> None:
        bad = default_gaitlite_design()
        bad["mag_caps_uf"]["CRST"] = 0.1
        bad["has_dedicated_1v8_ldo"] = False
        bad["bypass_tied_to_gnd"] = False
        res = validate_imu_circuit("icm42688p_bmm350", bad)
        self.assertFalse(res["all_checks_ok"])
        self.assertGreaterEqual(res["issue_count"], 3)

    def test_simplified_8pin_imu_footprint_rejected(self) -> None:
        bad = default_gaitlite_design()
        bad["imu_pins"] = 8
        res = validate_imu_circuit("icm42688p_bmm350", bad)
        self.assertFalse(res["all_checks_ok"])
        self.assertTrue(any("pin count mismatch" in msg for msg in res["issues"]))

    def test_recommendations_cover_key_tradeoffs(self) -> None:
        self.assertEqual(recommend_9axis_imu()["recommended_profile"], "icm42688p_bmm350")
        self.assertEqual(recommend_9axis_imu(require_single_3v3=True)["recommended_profile"], "icm42688p_mmc5983ma")
        self.assertEqual(recommend_9axis_imu(require_edge_mlc=True)["recommended_profile"], "lsm6dsv16x_lis3mdl")
        self.assertEqual(recommend_9axis_imu(require_onboard_fusion=True)["recommended_profile"], "bno085_sip")
        self.assertEqual(recommend_9axis_imu(require_ultra_low_power=True)["recommended_profile"], "bmi323_bmm350")
        self.assertEqual(recommend_9axis_imu(high_vibration=True)["recommended_profile"], "icm45686_bmm350")


if __name__ == "__main__":
    unittest.main()
