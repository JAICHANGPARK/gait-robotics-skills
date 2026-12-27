#!/usr/bin/env python3
"""Unit tests for gait-robot-iec62304-sw-lifecycle-cm (pure Python stdlib)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from iec62304_cm_compliance_auditor import audit_sw_cm_dossier, render_audit_markdown
from iec62304_sw_cm_generator import generate_sw_cm_dossier, resolve_documentation_profile


def _gate_map(report: dict) -> dict[str, dict]:
    return {g["gate_id"]: g for g in report["gates"]}


class TestIEC62304SwCmAndLifecycle(unittest.TestCase):
    def test_profile_class_a_b_c_clause_8_9_always_full(self) -> None:
        for sc in ("A", "B", "C"):
            prof = resolve_documentation_profile(safety_class=sc, fda_level="auto", markets=["all"])
            self.assertTrue(prof["clause_8_mandatory_full"])
            self.assertTrue(prof["clause_9_mandatory_full"])
            self.assertIn("FULL", prof["iec62304_clauses"]["8_configuration_management"])
            self.assertIn("FULL", prof["iec62304_clauses"]["9_problem_resolution"])

        prof_a = resolve_documentation_profile("A", serious_injury_risk=False)
        prof_c = resolve_documentation_profile("C", serious_injury_risk=True)
        self.assertEqual(prof_a["iec62304_clauses"]["5.5_unit_verification"], "5.5.1 only")
        self.assertIn("FULL", prof_c["iec62304_clauses"]["5.4_detailed_design"])
        self.assertIn("segregation", prof_c["iec62304_clauses"]["5.3_architecture"])

    def test_fda_documentation_level_auto_derivation(self) -> None:
        self.assertEqual(
            resolve_documentation_profile("C", "auto", serious_injury_risk=False)["fda_level"],
            "enhanced",
        )
        self.assertEqual(
            resolve_documentation_profile("B", "auto", serious_injury_risk=True)["fda_level"],
            "enhanced",
        )
        self.assertEqual(
            resolve_documentation_profile("A", "auto", serious_injury_risk=False)["fda_level"],
            "basic",
        )
        self.assertEqual(
            resolve_documentation_profile("B", "basic", serious_injury_risk=True)["fda_level"],
            "basic",
        )

    def test_generate_full_10_file_dossier_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            manifest = generate_sw_cm_dossier(out_dir=out, safety_class="C", fda_level="auto", markets=["all"])
            self.assertEqual(manifest["counts"]["dossier_files"], 10)
            self.assertEqual(len(manifest["files_sha256"]), 10)
            for fname, expected_sha in manifest["files_sha256"].items():
                fp = out / fname
                self.assertTrue(fp.exists(), f"Missing generated file: {fname}")
                actual_sha = hashlib.sha256(fp.read_bytes()).hexdigest()
                self.assertEqual(actual_sha, expected_sha)
            self.assertTrue((out / "sw_cm_dossier_manifest.json").exists())

    def test_sbom_cyclonedx_1_5_schema_and_soup_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out)
            sbom = json.loads((out / "09_SBOM_CycloneDX.json").read_text(encoding="utf-8"))
            self.assertEqual(sbom["bomFormat"], "CycloneDX")
            self.assertEqual(sbom["specVersion"], "1.5")
            self.assertTrue(sbom["serialNumber"].startswith("urn:uuid:"))
            self.assertGreaterEqual(len(sbom["components"]), 5)
            names = {c["name"] for c in sbom["components"]}
            self.assertIn("FreeRTOS-Kernel", names)
            self.assertIn("ROS 2 Jazzy Jalisco", names)

    def test_clean_dossier_passes_all_12_audit_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out, safety_class="C", fda_level="enhanced")
            report = audit_sw_cm_dossier(out, safety_class="C", fda_level="enhanced")
            self.assertEqual(report["total_gates"], 12)
            self.assertEqual(report["passed_gates"], 12, f"Failed gates: {[g for g in report['gates'] if g['status'] != 'PASS']}")
            self.assertEqual(report["readiness_score_pct"], 100.0)
            self.assertEqual(report["critical_failures"], 0)
            self.assertEqual(report["major_failures"], 0)
            self.assertTrue(report["release_ready"])

    def test_fault_injection_floating_soup_version_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out)
            soup_file = out / "03_SOUP_Inventory_and_Risk_Eval.csv"
            txt = soup_file.read_text(encoding="utf-8").replace("11.1.0", ">=11.0.0")
            soup_file.write_text(txt, encoding="utf-8")
            gm = _gate_map(audit_sw_cm_dossier(out))
            self.assertEqual(gm["SOUP_VERSION_PINNING"]["status"], "FAIL")

    def test_fault_injection_traceability_orphan_and_failed_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out)
            tr_file = out / "06_Bidirectional_Traceability_Matrix.csv"
            txt = tr_file.read_text(encoding="utf-8").replace("TST-HIL-STO-001,PASS", "TST-HIL-STO-001,FAIL")
            txt = txt.replace("CI-L0-002", "CI-DOES-NOT-EXIST")
            tr_file.write_text(txt, encoding="utf-8")
            gm = _gate_map(audit_sw_cm_dossier(out))
            self.assertEqual(gm["BIDIRECTIONAL_TRACEABILITY_ZERO_ORPHANS"]["status"], "FAIL")
            self.assertIn("FAIL", gm["BIDIRECTIONAL_TRACEABILITY_ZERO_ORPHANS"]["message"])

    def test_fault_injection_unmitigated_critical_anomaly_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out)
            pr_file = out / "05_Problem_Resolution_and_Unresolved_Anomalies.md"
            txt = pr_file.read_text(encoding="utf-8")
            injected = (
                "| `ANOM-2026-999` | `OPEN` | `CRITICAL` | `Layer-0 / CI-L0-001` | "
                "STO relay sticks closed | Severe injury | UNMITIGATED BLOCKER |\n"
            )
            txt = txt.replace("## 4. Clause 9.6 Trend Analysis", injected + "\n## 4. Clause 9.6 Trend Analysis")
            pr_file.write_text(txt, encoding="utf-8")
            gm = _gate_map(audit_sw_cm_dossier(out))
            self.assertEqual(gm["UNRESOLVED_ANOMALIES_JUSTIFIED"]["status"], "FAIL")

    def test_fault_injection_corrupted_sha256_and_manifest_tamper_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dossier"
            generate_sw_cm_dossier(out_dir=out)
            ci_file = out / "02_CI_Baseline_Register.csv"
            lines = ci_file.read_text(encoding="utf-8").splitlines()
            # Corrupt SHA-256 of first data row to non-hex string
            parts = lines[1].split(",")
            parts[6] = "NOT_A_VALID_SHA256"
            lines[1] = ",".join(parts)
            ci_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            gm = _gate_map(audit_sw_cm_dossier(out))
            self.assertEqual(gm["CI_BASELINE_SHA256_INTEGRITY"]["status"], "FAIL")
            self.assertEqual(gm["GIT_CUSTODIAL_HYGIENE"]["status"], "FAIL")

    def test_live_repo_scan_and_markdown_audit_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "sample_repo"
            repo.mkdir()
            (repo / "motor_guard.c").write_text("int clamp_torque(int x) { return x > 100 ? 100 : x; }\n", encoding="utf-8")
            (repo / "helper.py").write_text("def ok(): return True\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init"], capture_output=True, check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], capture_output=True, check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test User"], capture_output=True, check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], capture_output=True, check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], capture_output=True, check=True)

            out = Path(tmp) / "dossier"
            manifest = generate_sw_cm_dossier(out_dir=out, repo_dir=repo)
            self.assertTrue(manifest["git_info"]["has_git"])
            self.assertGreaterEqual(manifest["counts"]["ci_items"], 12)  # 10 default + 2 repo files
            ci_txt = (out / "02_CI_Baseline_Register.csv").read_text(encoding="utf-8")
            expected_sha = hashlib.sha256((repo / "motor_guard.c").read_bytes()).hexdigest()
            self.assertIn(expected_sha, ci_txt)

            report = audit_sw_cm_dossier(out, repo_dir=repo)
            self.assertTrue(report["release_ready"])
            self.assertEqual(report["passed_gates"], 12)
            md = render_audit_markdown(report)
            self.assertIn("IEC 62304 Software Configuration Management Audit Report", md)
            self.assertIn("100.0%", md)


if __name__ == "__main__":
    unittest.main()
