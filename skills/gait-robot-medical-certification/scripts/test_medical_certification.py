#!/usr/bin/env python3
"""Unit tests for gait-robot-medical-certification planner & gap auditor."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import medical_cert_gap_auditor as auditor
import regulatory_pathway_planner as planner


class TestRegulatoryPathwayPlanner(unittest.TestCase):
    def test_complete_sci_home_ai_all_markets(self) -> None:
        plan = planner.plan_regulatory_pathway(
            markets="all",
            use_setting="personal_home",
            impairment="complete_sci",
            has_ai_vision=True,
            has_rl=True,
            has_wireless=True,
        )
        self.assertEqual(plan["device_profile"]["recommended_sw_safety_class"], "Class C")
        self.assertIn("Class B", plan["device_profile"]["recommended_emc_class"])
        self.assertEqual(plan["device_profile"]["recommended_ip_rating"], "IP54")

        j = plan["jurisdictions"]
        self.assertIn("Class 3", j["MFDS"]["device_class"])
        self.assertEqual(j["MFDS"]["clinical_trial_trigger"], "required")

        self.assertEqual(j["FDA"]["product_code"], "PHL")
        self.assertEqual(len(j["FDA"]["special_controls"]), 5)
        self.assertTrue(j["FDA"]["cyber_device_524b"])
        self.assertTrue(j["FDA"]["ai_pccp_applicable"])

        self.assertEqual(j["EU_MDR"]["device_class"], "Class IIb")
        self.assertIn("Rule 9", j["EU_MDR"]["classification_rule"])
        self.assertIn("Rule 11", j["EU_MDR"]["classification_rule"])

    def test_soft_exosuit_clinic_lower_tier(self) -> None:
        plan = planner.plan_regulatory_pathway(
            markets="MFDS,EU_MDR",
            use_setting="hospital_rehab",
            impairment="soft_exosuit",
        )
        self.assertEqual(plan["device_profile"]["recommended_sw_safety_class"], "Class B")
        self.assertIn("Class A", plan["device_profile"]["recommended_emc_class"])
        self.assertEqual(plan["jurisdictions"]["MFDS"]["device_class"], "Class 2 (2등급)")
        self.assertEqual(plan["jurisdictions"]["MFDS"]["clinical_trial_trigger"], "conditional")
        self.assertEqual(plan["jurisdictions"]["EU_MDR"]["device_class"], "Class IIa")
        self.assertNotIn("FDA", plan["jurisdictions"])

    def test_invalid_market_raises(self) -> None:
        with self.assertRaises(ValueError):
            planner.plan_regulatory_pathway(markets="MARS")

    def test_non_medical_wellness_iso13482_routing(self) -> None:
        plan = planner.plan_regulatory_pathway(
            markets="all",
            use_setting="personal_home",
            has_wireless=True,
            non_medical_wellness=True,
        )
        self.assertEqual(plan["pathway_type"], "non_medical_personal_care_iso13482")
        self.assertIn("regulatory_boundary_warning", plan)
        joined = "\n".join(plan["applicable_standards"])
        self.assertIn("ISO 13482:2014", joined)
        self.assertIn("ASTM F48", joined)
        self.assertIn("ISO 13849-1:2023", joined)
        self.assertIn("ISO 13854", joined)
        self.assertIn("EU Machinery Regulation (EU) 2023/1230", joined)


class TestMedicalCertGapAuditor(unittest.TestCase):
    def _gate_map(self, audit: dict) -> dict:
        return {g["gate_id"]: g for g in audit["gates"]}

    def test_prototype_catches_critical_gaps_and_bom_mismatch(self) -> None:
        demo = auditor._demo_profiles()
        proto = demo["prototype_100kg_sci"]
        gm = self._gate_map(proto)

        self.assertEqual(proto["summary"]["total_gates"], 20)
        self.assertFalse(proto["summary"]["submission_ready"])
        self.assertEqual(gm["CONFIG_BOM_CONSISTENCY"]["status"], "FAIL")
        self.assertIn("15S2P", gm["CONFIG_BOM_CONSISTENCY"]["observed_evidence"])
        self.assertIn("15S4P", gm["CONFIG_BOM_CONSISTENCY"]["observed_evidence"])
        self.assertEqual(gm["BIOCOMPATIBILITY_ISO10993"]["status"], "FAIL")
        self.assertEqual(gm["EMC_ACCREDITED_LAB"]["status"], "FAIL")
        self.assertEqual(gm["CYBERSECURITY_524B_SBOM"]["status"], "FAIL")
        self.assertEqual(gm["THERMAL_SKIN_LIMIT"]["status"], "PASS")
        self.assertEqual(gm["LAYER0_DETERMINISTIC_SAFETY"]["status"], "PASS")
        self.assertEqual(gm["RISK_MGMT_ISO14971"]["status"], "PARTIAL")
        self.assertEqual(gm["ISO5363_WALKING_RACA_TESTS"]["status"], "FAIL")
        self.assertEqual(gm["BIOMECH_CUFF_PINCH_ACOUSTIC"]["status"], "FAIL")
        self.assertEqual(gm["FUNC_SAFETY_ISO13849_STO"]["status"], "FAIL")
        self.assertEqual(gm["STRUCTURAL_ANTI3DP_PREHUMAN"]["status"], "FAIL")

    def test_high_ambient_thermal_threshold_boundaries(self) -> None:
        hot_fail = {
            "pcb_thermal": {
                "level_walk_30min": {"t_skin_peak_c": 34.0},
                "high_ambient_35c_walk": {"t_skin_peak_c": 44.2},
            }
        }
        g_fail = self._gate_map(auditor.audit_robot_design(hot_fail))["THERMAL_SKIN_LIMIT"]
        self.assertEqual(g_fail["status"], "FAIL")
        self.assertIn("high_ambient_35c_walk", g_fail["observed_evidence"])

        hot_warn = {
            "pcb_thermal": {
                "level_walk_30min": {"t_skin_peak_c": 34.0},
                "high_ambient_35c_walk": {"t_skin_peak_c": 42.1},
            }
        }
        g_warn = self._gate_map(auditor.audit_robot_design(hot_warn))["THERMAL_SKIN_LIMIT"]
        self.assertEqual(g_warn["status"], "PARTIAL")

    def test_cert_ready_candidate_reaches_100_percent(self) -> None:
        demo = auditor._demo_profiles()
        ready = demo["cert_ready_submission_candidate"]
        self.assertEqual(ready["summary"]["readiness_score_pct"], 100.0)
        self.assertEqual(ready["summary"]["open_critical_gaps"], 0)
        self.assertEqual(ready["summary"]["open_major_gaps"], 0)
        self.assertTrue(ready["summary"]["submission_ready"])

    def test_sbom_without_components_fails_cyber_gate(self) -> None:
        cyber = {"stride_threat_model": True, "signed_ota": True, "pen_test_passed": True}
        cases = [
            ("sbom_cdx", {"bomFormat": "CycloneDX", "specVersion": "1.5"}, "FAIL"),
            ("sbom_cdx", {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": []}, "FAIL"),
            ("sbom_spdx", {"spdxVersion": "SPDX-2.3", "packages": []}, "FAIL"),
            ("sbom_cdx", {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [{"type": "library", "name": "Eigen"}]}, "PASS"),
            ("sbom_spdx", {"spdxVersion": "SPDX-2.3", "packages": [{"name": "Eigen"}]}, "PASS"),
            ("sbom_spdx", {"@graph": [{"type": "software_Package", "name": "Eigen"}]}, "PASS"),
        ]
        for key, sbom, expected in cases:
            with self.subTest(sbom=sbom):
                gates = self._gate_map(auditor.audit_robot_design({"cyber_524b": cyber, key: sbom}))
                self.assertEqual(gates["CYBERSECURITY_524B_SBOM"]["status"], expected)

    def test_project_directory_discovery_and_markdown_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hw" / "pcb").mkdir(parents=True)
            (root / "hw" / "electrical").mkdir(parents=True)
            (root / "hw" / "pcb" / "pcb_thermal_report.json").write_text(
                json.dumps({"level_walk_30min": {"t_skin_peak_c": 36.5}}),
                encoding="utf-8",
            )
            (root / "hw" / "electrical" / "electrical_system_spec.json").write_text(
                json.dumps({"ip_rating": "IP54", "battery_pack": {"config": "15S4P", "iec_standard": "IEC 62133-2"}}),
                encoding="utf-8",
            )
            (root / "sbom.cdx.json").write_text(
                json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.5"}),
                encoding="utf-8",
            )
            artifacts, paths = auditor.collect_project_artifacts(root)
            self.assertIn("pcb_thermal", artifacts)
            self.assertIn("electrical_spec", artifacts)
            self.assertIn("sbom_cdx", artifacts)
            self.assertEqual(paths["pcb_thermal"], "hw/pcb/pcb_thermal_report.json")

            audit = auditor.audit_robot_design(artifacts, artifact_paths=paths)
            md = auditor.render_markdown_report(audit, title="Temp Robot Audit")
            self.assertIn("# Temp Robot Audit", md)
            self.assertIn("Prioritized Design Modification Plan", md)
            self.assertIn("THERMAL_SKIN_LIMIT", md)


if __name__ == "__main__":
    unittest.main()
