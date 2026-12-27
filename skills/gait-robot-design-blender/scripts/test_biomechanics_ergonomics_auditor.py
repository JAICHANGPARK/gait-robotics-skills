#!/usr/bin/env python3
"""Unit tests for biomechanics_ergonomics_auditor.py (pure stdlib)."""

from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import biomechanics_ergonomics_auditor as bio  # noqa: E402


class TestBiomechanicsErgonomicsAuditor(unittest.TestCase):
    def test_ansur2_hip_breadth_catches_narrow_gaitlite(self) -> None:
        self.assertFalse(bio.audit_anthropometry_ansur2(296.0, 296.0)["passed"])
        self.assertTrue(bio.audit_anthropometry_ansur2(325.0, 415.0)["passed"])
        self.assertTrue(bio.audit_anthropometry_ansur2(310.0, 430.0)["passed"])

    def test_cuff_skin_pressure_ulcer_gate(self) -> None:
        old_thg = bio.audit_cuff_skin_pressure("thg", 56.0, 84.0, 180.0, 444.0, 667.0)
        self.assertFalse(old_thg["passed"])
        new_thg = bio.audit_cuff_skin_pressure("thg", 62.0, 120.0, 200.0, 444.0, 667.0)
        self.assertTrue(new_thg["passed"])
        self.assertLessEqual(new_thg["p_cyclic_kpa"], 25.0)
        self.assertLessEqual(new_thg["p_peak_kpa"], 35.0)

        old_shk = bio.audit_cuff_skin_pressure("shk", 41.5, 74.0, 180.0, 361.0, 556.0)
        self.assertFalse(old_shk["passed"])
        new_shk = bio.audit_cuff_skin_pressure("shk", 46.0, 115.0, 200.0, 361.0, 556.0)
        self.assertTrue(new_shk["passed"])

    def test_nerve_and_icr_alignment(self) -> None:
        self.assertFalse(bio.audit_nerve_and_icr_alignment(22.0, 0.0, 15.0)["passed"])
        self.assertTrue(bio.audit_nerve_and_icr_alignment(38.0, 15.0, 16.5)["passed"])

    def test_physics_metabolic_and_thermal(self) -> None:
        ok_daily = bio.audit_physics_metabolic_and_thermal(1.85, 0.59, 0.0, 0.0, 38.4, 38.0, is_daily_assist=True)
        self.assertTrue(ok_daily["passed"])
        bad_temp = bio.audit_physics_metabolic_and_thermal(1.85, 0.59, 0.0, 0.0, 43.0, 38.0, is_daily_assist=True)
        self.assertFalse(bad_temp["passed"])
        self.assertIn("skin_temp_iec60601_ok", bad_temp["failed_checks"])

    def test_electrical_and_contraindication_gate(self) -> None:
        self.assertFalse(bio.audit_electrical_patient_safety(True, True, False, is_weight_bearing=False)["passed"])
        self.assertTrue(bio.audit_electrical_patient_safety(True, True, True, is_weight_bearing=False)["passed"])
        self.assertFalse(bio.audit_electrical_patient_safety(False, True, True, is_weight_bearing=True)["passed"])

    def test_pelvic_hip_coaxial_carch(self) -> None:
        missing = bio.audit_pelvic_hip_coaxial_carch(0.0, 20.0, 56.0, 16.0)
        self.assertFalse(missing["passed"])
        self.assertIn("anterior_reach_coaxial_ok", missing["failed_checks"])
        thin = bio.audit_pelvic_hip_coaxial_carch(95.0, 20.0, 28.0, 8.0)
        self.assertFalse(thin["passed"])
        self.assertIn("carch_static_sf_ok", thin["failed_checks"])
        ok = bio.audit_pelvic_hip_coaxial_carch(95.0, 20.0, 56.0, 16.0)
        self.assertTrue(ok["passed"], ok["failed_checks"])
        self.assertGreaterEqual(ok["sf_static"], 10.0)
        self.assertGreaterEqual(ok["sf_fatigue"], 4.0)

    def test_demo_before_fails_after_passes(self) -> None:
        d = bio.run_demo()
        self.assertFalse(d["before_all_ok"])
        self.assertTrue(d["after_all_ok"])


if __name__ == "__main__":
    unittest.main()
