#!/usr/bin/env python3
"""Unit tests for the quantitative one-stop safety standards compliance verifier."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import safety_standards_compliance_verifier as verifier


class TestSafetyStandardsComplianceVerifier(unittest.TestCase):
    def _check_map(self, result: dict) -> dict:
        return {c["check_id"]: c for c in result["checks"]}

    def test_demo_profiles_medical_personal_and_unsafe(self) -> None:
        demo = verifier._demo_profiles()

        med = demo["compliant_medical_12dof_sci"]
        self.assertEqual(med["summary"]["total_checks"], 14)
        self.assertEqual(med["summary"]["compliance_score_pct"], 100.0)
        self.assertEqual(med["summary"]["fail_count"], 0)
        self.assertTrue(med["summary"]["compliant_for_pre_submission"])

        care = demo["compliant_personal_care_iso13482"]
        self.assertEqual(care["summary"]["total_checks"], 14)
        self.assertEqual(care["summary"]["compliance_score_pct"], 100.0)
        self.assertEqual(care["summary"]["fail_count"], 0)
        self.assertTrue(care["summary"]["compliant_for_pre_submission"])

        unsafe = demo["unsafe_prototype_violations"]
        self.assertFalse(unsafe["summary"]["compliant_for_pre_submission"])
        cm = self._check_map(unsafe)
        for check_id in (
            "KINEMATIC_ROM_AND_HARDSTOP",
            "BIOMECH_CUFF_PRESSURE_AND_SHEAR",
            "PINCH_CRUSH_AND_SHEAR_GEOMETRY",
            "STRUCTURAL_FATIGUE_AND_ANTI_3DP",
            "FUNCTIONAL_SAFETY_STO_AND_ESTOP",
            "ELECTRICAL_SELV_ISOLATION_LEAKAGE",
            "THERMAL_SKIN_AND_BATTERY_LIMITS",
            "ACOUSTIC_NOISE_EMISSION",
            "EMC_AND_RF_WIRELESS_COMPLIANCE",
            "REALTIME_SW_AI_AND_CYBERSECURITY",
        ):
            self.assertEqual(cm[check_id]["status"], "FAIL", msg=f"Expected FAIL for {check_id}")

        self.assertGreater(cm["KINEMATIC_ROM_AND_HARDSTOP"]["computed_metrics"]["hard_stop_impact_energy_j"], 2.5)
        self.assertLess(cm["KINEMATIC_ROM_AND_HARDSTOP"]["computed_metrics"]["hard_stop_torque_ratio_x"], 2.0)

    def test_cuff_pressure_physics_and_boundaries(self) -> None:
        calc = verifier._compute_cuff_pressure_from_torque(torque_nm=8.0, lever_arm_m=0.18, cuff_area_cm2=120.0)
        self.assertIsNotNone(calc)
        # F = 8 / 0.18 = 44.44 N; A = 0.012 m^2; P = 3.70 kPa (~27.8 mmHg <= 32 mmHg)
        self.assertAlmostEqual(calc["pressure_kpa"], 3.70, places=2)
        self.assertAlmostEqual(calc["pressure_mmhg"], 27.78, places=1)

        # Medical warning band (4.27 < P <= 6.0 kPa)
        spec_warn = verifier.build_template_spec("medical_raca")
        spec_warn["biomech_interface"]["sustained_cuff_pressure_kpa"] = 5.0
        g_warn = self._check_map(verifier.verify_safety_standards(spec_warn))["BIOMECH_CUFF_PRESSURE_AND_SHEAR"]
        self.assertEqual(g_warn["status"], "PARTIAL")

        # Personal care intact skin allows 5.0 kPa as PARTIAL and 11.0 kPa as FAIL
        spec_care = verifier.build_template_spec("personal_care_iso13482")
        spec_care["biomech_interface"]["sustained_cuff_pressure_kpa"] = 11.0
        g_fail = self._check_map(verifier.verify_safety_standards(spec_care))["BIOMECH_CUFF_PRESSURE_AND_SHEAR"]
        self.assertEqual(g_fail["status"], "FAIL")

    def test_iso13854_pinch_gap_boundaries(self) -> None:
        for gap, expected in ((2.0, "PASS"), (3.9, "PASS"), (4.0, "FAIL"), (12.0, "FAIL"), (24.9, "FAIL"), (25.0, "PASS")):
            spec = verifier.build_template_spec("medical_raca")
            spec["pinch_geometry"]["min_exposed_moving_gap_mm"] = gap
            res = self._check_map(verifier.verify_safety_standards(spec))["PINCH_CRUSH_AND_SHEAR_GEOMETRY"]
            self.assertEqual(res["status"], expected, msg=f"gap={gap}")

    def test_init_template_roundtrip_and_project_dir_hydration(self) -> None:
        script = str(SCRIPT_DIR / "safety_standards_compliance_verifier.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for track in ("medical_raca", "personal_care_iso13482"):
                tpl = root / f"{track}.json"
                md = root / f"{track}.md"
                subprocess.run([sys.executable, script, "--init-template", str(tpl), "--track", track], check=True)
                subprocess.run([sys.executable, script, "--spec", str(tpl), "--md-out", str(md)], check=True)
                text = md.read_text(encoding="utf-8")
                self.assertIn("14-Check Quantitative Matrix", text)
                self.assertIn("100.0%", text)

            # Minimal project directory must NEVER fabricate unverified lab passes
            proj = root / "sample_robot"
            proj.mkdir()
            (proj / "pcb_thermal_report.json").write_text(json.dumps({"high_ambient_35c": {"t_skin_peak_c": 39.5}}), encoding="utf-8")
            (proj / "biomech_interface.json").write_text(
                json.dumps({"sustained_cuff_pressure_kpa": 3.5, "peak_cuff_pressure_kpa": 20.0, "min_exposed_moving_gap_mm": 2.0, "rotating_joints_guarded": True, "telescoping_pinch_covers": True, "acoustic_noise_dba": 57.0}),
                encoding="utf-8",
            )
            hydrated, discovered = verifier.hydrate_spec_from_project_dir(proj, track="medical_raca")
            self.assertIn("pcb_thermal", discovered)
            self.assertIn("biomech_interface", discovered)
            res = verifier.verify_safety_standards(hydrated)
            self.assertFalse(res["summary"]["compliant_for_pre_submission"])
            cm = self._check_map(res)
            self.assertEqual(cm["ACOUSTIC_NOISE_EMISSION"]["status"], "PASS")
            self.assertEqual(cm["EMC_AND_RF_WIRELESS_COMPLIANCE"]["status"], "FAIL")
            self.assertEqual(cm["BATTERY_FIRE_AND_INGRESS"]["status"], "FAIL")

            # An SBOM that lists no component is not SBOM evidence
            for components, expected in (([], False), ([{"type": "library", "name": "Eigen"}], True)):
                (proj / "sbom.cdx.json").write_text(
                    json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.5", "components": components}),
                    encoding="utf-8",
                )
                hydrated, _ = verifier.hydrate_spec_from_project_dir(proj, track="medical_raca")
                self.assertIs(hydrated["software_ai_cyber"]["sbom_generated"], expected)


if __name__ == "__main__":
    unittest.main()
