#!/usr/bin/env python3
"""Unit tests for subsystem_cutaway_explainer.py & explainer_qa_and_quote_verifier.py."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
sys.path.insert(0, str(SCRIPT_DIR))

import explainer_qa_and_quote_verifier as qa  # noqa: E402
import subsystem_cutaway_explainer as sce  # noqa: E402


class TestCutawayExplainerAndQA(unittest.TestCase):
    def test_01_all_builtin_subsystems_pass_validation(self) -> None:
        self.assertEqual(len(sce.BUILTIN_SUBSYSTEMS), 6)
        for sid in sorted(sce.BUILTIN_SUBSYSTEMS):
            rep = sce.validate_subject(sce.get_builtin_subject(sid))
            self.assertTrue(rep["ok"], f"{sid} failed validation: {rep['errors']}")
            self.assertEqual(len(rep["errors"]), 0)
            self.assertGreaterEqual(rep["metrics"]["part_count"], 8)
            self.assertGreaterEqual(rep["metrics"]["step_count"], 4)

    def test_02_floating_part_and_self_parent_rejected(self) -> None:
        subj = sce.get_builtin_subject("qdd_actuator")
        subj["parts"][3]["support_parent"] = "ghost_bracket"
        rep = sce.validate_subject(subj)
        self.assertFalse(rep["ok"])
        self.assertIn("FLOATING_PART", {e["code"] for e in rep["errors"]})

        subj2 = sce.get_builtin_subject("qdd_actuator")
        subj2["parts"][3]["support_parent"] = subj2["parts"][3]["id"]
        rep2 = sce.validate_subject(subj2)
        self.assertFalse(rep2["ok"])
        self.assertIn("FLOATING_PART", {e["code"] for e in rep2["errors"]})

    def test_03_unsourced_claim_rejected(self) -> None:
        subj = sce.get_builtin_subject("sto_safety_brake")
        subj["facts"][0]["source_quote"] = ""
        rep = sce.validate_subject(subj)
        self.assertFalse(rep["ok"])
        self.assertIn("UNSOURCED_CLAIM", {e["code"] for e in rep["errors"]})

        subj2 = sce.get_builtin_subject("sto_safety_brake")
        subj2["side_boxes"][0]["source_path"] = ""
        rep2 = sce.validate_subject(subj2)
        self.assertFalse(rep2["ok"])
        self.assertIn("UNSOURCED_CLAIM", {e["code"] for e in rep2["errors"]})

    def test_04_readability_and_step_budgets_enforced(self) -> None:
        subj = sce.get_builtin_subject("battery_bms_pack")
        subj["intro"] = " ".join(["word"] * 52)
        subj["steps"] = subj["steps"][:2]
        rep = sce.validate_subject(subj)
        self.assertFalse(rep["ok"])
        codes = {e["code"] for e in rep["errors"]}
        self.assertIn("INTRO_TOO_LONG", codes)
        self.assertIn("STEP_COUNT_OUT_OF_RANGE", codes)

    def test_05_custom_from_json_cli_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            custom = sce.get_builtin_subject("bowden_hip_drive")
            custom["id"] = "custom_hip_unit"
            custom_json = tmp_path / "custom_in.json"
            custom_json.write_text(json.dumps(custom, ensure_ascii=False), encoding="utf-8")
            out_dir = tmp_path / "out"

            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "subsystem_cutaway_explainer.py"), "--from-json", str(custom_json), "--out-dir", str(out_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((out_dir / "custom_hip_unit_subject.json").is_file())
            self.assertTrue((out_dir / "custom_hip_unit_cutaway_explainer.html").is_file())
            self.assertTrue((out_dir / "custom_hip_unit_validation_report.json").is_file())

    def test_06_all_builtin_html_offline_and_js_syntax(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            for sid in sorted(sce.BUILTIN_SUBSYSTEMS):
                p = tmp_path / f"{sid}.html"
                p.write_text(sce.build_explainer_html(sce.get_builtin_subject(sid)), encoding="utf-8")
                audit = qa.audit_html_static(p)
                self.assertTrue(audit["ok"], f"{sid} static HTML audit failed: {audit['errors']}")
                if audit["node_checked"]:
                    self.assertTrue(audit["node_ok"], f"{sid} JS syntax error: {audit['errors']}")

    def test_07_all_builtin_quotes_verified_local(self) -> None:
        for sid in sorted(sce.BUILTIN_SUBSYSTEMS):
            qrep = qa.verify_subject_quotes(sce.get_builtin_subject(sid), repo_root=REPO_ROOT)
            self.assertTrue(qrep["ok"], f"{sid} quote check failed: {qrep['results']}")
            self.assertEqual(qrep["verified"], qrep["total"], f"{sid} had unverified quotes: {qrep['results']}")
            self.assertEqual(qrep["failed"], 0)

    def test_08_corrupted_quote_detected(self) -> None:
        subj = sce.get_builtin_subject("foot_grf_sensor")
        subj["facts"][0]["source_quote"] = "THIS QUOTE DEFINITELY DOES NOT EXIST IN ANY DOC FILE"
        qrep = qa.verify_subject_quotes(subj, repo_root=REPO_ROOT)
        self.assertFalse(qrep["ok"])
        statuses = {r["status"] for r in qrep["results"]}
        self.assertIn("QUOTE_MISMATCH", statuses)

    def test_09_visual_qa_contact_sheet_without_browser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            html_file = tmp_path / "crossed_roller_bearing_cutaway_explainer.html"
            html_file.write_text(sce.build_explainer_html(sce.get_builtin_subject("crossed_roller_bearing")), encoding="utf-8")
            vrep = qa.run_visual_qa(html_file, tmp_path / "qa_out", capture=False)
            self.assertTrue(vrep["ok"], vrep["static_audit"]["errors"])
            self.assertEqual(len(vrep["captures"]), 4)
            self.assertTrue(pathlib.Path(vrep["contact_sheet"]).is_file())
            self.assertTrue((tmp_path / "qa_out" / f"{html_file.stem}_visual_qa_report.json").is_file())

    def test_10_cli_all_validate_only(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "subsystem_cutaway_explainer.py"), "--all", "--validate-only"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["count"], 6)


if __name__ == "__main__":
    unittest.main()
