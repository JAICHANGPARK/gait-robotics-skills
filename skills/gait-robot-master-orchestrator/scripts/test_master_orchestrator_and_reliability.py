#!/usr/bin/env python3
"""Unit & live end-to-end integration tests for gait-robot-master-orchestrator (pure stdlib)."""
from __future__ import annotations

import csv
import json
import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import master_robot_orchestrator as orch  # noqa: E402
import reliability_and_hil_trust_auditor as rel  # noqa: E402
import verify_all_skills_reliability as verifier  # noqa: E402


class TestMasterOrchestratorAndReliability(unittest.TestCase):
    def test_ssot_derivation_all_7_profiles(self) -> None:
        self.assertEqual(len(orch.PROFILES), 7)
        for prof in orch.PROFILES:
            ssot = orch.build_robot_ssot(prof, 175.0, 80.0, 41.0, ["MFDS", "FDA"])
            self.assertEqual(ssot["profile"], prof)
            self.assertLessEqual(ssot["skin_temp_limit_c"], 41.0)
            self.assertGreater(ssot["anthropometry"]["thigh_len_m"], 0.35)
            self.assertGreater(ssot["anthropometry"]["foot_len_m"], 0.24)
            self.assertEqual(ssot["total_system_mass_kg"], round(80.0 + ssot["robot_mass_kg"], 2))

    def test_asme_vv40_16corner_sweep_pass_sci_and_lightweight(self) -> None:
        for prof, h_cm, m_kg in (
            ("complete_sci_12dof", 175.0, 95.0),
            ("lightweight_daily_hip", 170.0, 70.0),
            ("heavy_48v_gait_assist", 180.0, 120.0),
        ):
            ssot = orch.build_robot_ssot(prof, h_cm, m_kg, 42.0)
            vv = rel.run_asme_vv40_corner_sweep(ssot)
            self.assertEqual(vv["corners_total"], 16)
            self.assertTrue(vv["passed"], f"{prof} failed corners: {vv['failed_corners']} worst={vv['worst_case']}")
            self.assertEqual(vv["corners_passed"], 16)
            self.assertLessEqual(vv["worst_case"]["skin_temp_c"], 41.0)
            self.assertLessEqual(vv["worst_case"]["svpwm_peak_pct"], 92.0)

    def test_asme_vv40_catches_undersized_motor_and_battery(self) -> None:
        bad_ssot = orch.build_robot_ssot("complete_sci_12dof", 175.0, 100.0, 42.0)
        bad_ssot["drivetrain"]["hip_gear_ratio"] = 12.0  # severely under-geared -> high Iq, SVPWM & thermal overload
        bad_ssot["electrical"]["pack_esr_ohm"] = 0.25    # severely degraded battery ESR
        bad_ssot["skin_thermal_rise_nom_c"] = 12.0
        vv = rel.run_asme_vv40_corner_sweep(bad_ssot)
        self.assertFalse(vv["passed"])
        self.assertGreater(len(vv["failed_corners"]), 0)

    def test_hil_bench_protocol_and_template_csv(self) -> None:
        ssot = orch.build_robot_ssot("complete_sci_12dof", 175.0, 95.0, 42.0)
        with tempfile.TemporaryDirectory() as td:
            od = pathlib.Path(td)
            proto = rel.generate_hil_bench_protocol(ssot, od)
            self.assertEqual(len(proto["tests"]), 8)
            self.assertTrue((od / "hil_bench_protocol.json").exists())
            csv_p = od / "hil_bench_template.csv"
            self.assertTrue(csv_p.exists())
            with csv_p.open(encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[0][0], "time_s")
            self.assertGreaterEqual(len(rows), 4)

    def test_hil_residual_auditor_pass_and_recalibrate_fail(self) -> None:
        sim_s = [
            {"torque_nm": 100.0, "iq_a": 20.0, "vbus_v": 47.4},
            {"torque_nm": 180.0, "iq_a": 36.0, "vbus_v": 46.8},
            {"torque_nm": 240.0, "iq_a": 47.5, "vbus_v": 46.1},
        ]
        hil_good = [
            {"torque_nm": 102.0, "iq_a": 20.5, "vbus_v": 47.2},
            {"torque_nm": 176.0, "iq_a": 35.1, "vbus_v": 46.5},
            {"torque_nm": 245.0, "iq_a": 48.2, "vbus_v": 45.8},
        ]
        ok_res = rel.audit_sim_vs_hil_residuals(sim_s, hil_good, 2.8, 38.4, 48.0)
        self.assertEqual(ok_res["verdict"], "VALIDATED_PASS")
        self.assertTrue(ok_res["passed"])

        hil_bad = [
            {"torque_nm": 130.0, "iq_a": 26.0, "vbus_v": 43.0},
            {"torque_nm": 150.0, "iq_a": 31.0, "vbus_v": 42.0},
            {"torque_nm": 205.0, "iq_a": 41.0, "vbus_v": 41.0},
        ]
        bad_res = rel.audit_sim_vs_hil_residuals(sim_s, hil_bad, 7.5, 43.2, 48.0)
        self.assertEqual(bad_res["verdict"], "RECALIBRATE_REQUIRED")
        self.assertFalse(bad_res["passed"])
        for k in ("torque_rmse_ok", "vbus_err_ok", "estop_latency_ok", "skin_temp_ok"):
            self.assertIn(k, bad_res["failed_checks"])

    def test_end_to_end_orchestration_complete_sci_12dof(self) -> None:
        ssot = orch.build_robot_ssot("complete_sci_12dof", 175.0, 95.0, 42.0)
        with tempfile.TemporaryDirectory() as td:
            res = orch.run_full_orchestration(ssot, pathlib.Path(td), REPO_ROOT)
            self.assertTrue(res["overall_passed"], res)
            self.assertEqual(res["consistency"]["gates_passed"], 10)
            self.assertEqual(res["asme_vv40"]["corners_passed"], 16)
            self.assertGreaterEqual(res["consistency"]["artifact_count"], 15)

    def test_end_to_end_orchestration_heavy_48v_gait_assist(self) -> None:
        ssot = orch.build_robot_ssot("heavy_48v_gait_assist", 180.0, 120.0, 44.0)
        with tempfile.TemporaryDirectory() as td:
            res = orch.run_full_orchestration(ssot, pathlib.Path(td), REPO_ROOT)
            self.assertTrue(res["overall_passed"], res)
            names = {r["name"] for r in res["stages"]}
            self.assertIn("adversarial_critic_demo", names)
            self.assertIn("foc_driver_c99", names)
            self.assertEqual(res["asme_vv40"]["corners_passed"], 16)

    def test_end_to_end_orchestration_lightweight_daily_hip(self) -> None:
        ssot = orch.build_robot_ssot("lightweight_daily_hip", 170.0, 70.0, 40.0)
        with tempfile.TemporaryDirectory() as td:
            res = orch.run_full_orchestration(ssot, pathlib.Path(td), REPO_ROOT)
            self.assertTrue(res["overall_passed"], res)
            names = {r["name"] for r in res["stages"]}
            self.assertIn("waist_thigh_belts", names)
            self.assertIn("lightweight_dfm", names)

    def test_cross_domain_consistency_catches_injected_failure(self) -> None:
        ssot = orch.build_robot_ssot("complete_sci_12dof", 175.0, 95.0, 42.0)
        fake_stages = [{"group": "A", "name": "x", "passed": False}]
        fake_vv = {"passed": False, "corners_passed": 12, "worst_case": {"skin_temp_c": 44.0}}
        with tempfile.TemporaryDirectory() as td:
            c = orch.audit_cross_domain_consistency(ssot, fake_stages, fake_vv, pathlib.Path(td))
            self.assertFalse(c["passed"])
            for g in ("all_stages_rc_zero", "all_5_domains_covered", "skin_temp_limit_enforced", "asme_vv40_16corners_pass"):
                self.assertIn(g, c["failed_gates"])

    def test_human_signoff_checklist_enforces_physical_boundaries(self) -> None:
        ssot = orch.build_robot_ssot("complete_sci_12dof", 175.0, 95.0, 42.0)
        vv = rel.run_asme_vv40_corner_sweep(ssot)
        with tempfile.TemporaryDirectory() as td:
            p = orch._write_human_signoff_checklist(ssot, vv, pathlib.Path(td))
            txt = p.read_text(encoding="utf-8")
            for token in ("HIL Dynamometer Bench", "IEC 60601-1", "ISO 10993", "IRB", "datasheet pinmap"):
                self.assertIn(token, txt)

    def test_sha256_artifact_manifest_integrity(self) -> None:
        ssot = orch.build_robot_ssot("lightweight_daily_hip", 170.0, 70.0, 40.0)
        with tempfile.TemporaryDirectory() as td:
            od = pathlib.Path(td)
            orch.run_full_orchestration(ssot, od, REPO_ROOT)
            manifest = json.loads((od / "robot_ssot_manifest.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(manifest["artifact_count"], 15)
            # Re-verify every recorded SHA-256 matches file bytes on disk
            for rel_path, digest in manifest["artifacts_sha256"].items():
                fp = od / rel_path
                self.assertTrue(fp.exists(), rel_path)
                self.assertEqual(orch._sha256_file(fp), digest, rel_path)

    def test_ci_production_samples_pcb_and_brep_parity(self) -> None:
        report = verifier.run_repo_reliability_audit(REPO_ROOT, run_live_orchestration=False)
        self.assertTrue(report["passed"], report["errors"])
        self.assertTrue(report["checks"]["production_samples_pcb_datasheet_and_brep_parity_ok"])
        self.assertTrue(report["checks"]["hil_selftest_and_rules15_ok"])
        self.assertEqual(report["production_samples_audit"]["pcb_boards_passed"], "7/7")
        self.assertEqual(report["production_samples_audit"]["pcb_sch_parity"], "7/7")
        self.assertEqual(report["production_samples_audit"]["schematic_zoning_clean"], "7/7")
        self.assertEqual(report["production_samples_audit"]["dossier_brep_svgs"], "11/11")
        self.assertTrue(report["production_samples_audit"]["exo_interboard_parity_ok"])


if __name__ == "__main__":
    unittest.main()
