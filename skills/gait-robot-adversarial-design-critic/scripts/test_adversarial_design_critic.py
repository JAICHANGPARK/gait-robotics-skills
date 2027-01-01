#!/usr/bin/env python3
"""Unit & fault-injection tests for adversarial_design_critic.py (pure Python 3 stdlib)."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import adversarial_design_critic as critic  # noqa: E402


class TestAdversarialDesignCritic(unittest.TestCase):
    def test_demo_clean_passes_and_flawed_is_blocked(self) -> None:
        good, bad = critic._demo_specs()
        r_good = critic.critique_spec(good)
        r_bad = critic.critique_spec(bad)

        self.assertEqual(r_good["verdict"], "READY_FOR_HIL_BENCH")
        self.assertEqual(r_good["critical_count"], 0)
        self.assertEqual(r_good["score_0_100"], 100)

        self.assertEqual(r_bad["verdict"], "BLOCK_RELEASE")
        self.assertGreaterEqual(r_bad["critical_count"], 7)
        bad_ids = {f["id"] for f in r_bad["findings"] if f["severity"] == critic.CRITICAL}
        for must_catch in ("CRIT-01", "CRIT-02", "CRIT-03", "CRIT-04", "CRIT-06", "CRIT-07", "CRIT-09", "CRIT-12"):
            self.assertIn(must_catch, bad_ids)

    def test_synthetic_dir_catches_missing_firmware_adjusters_and_local_path(self) -> None:
        forbidden = "/" + "Users" + "/dev/leak.step"
        with tempfile.TemporaryDirectory() as td:
            rdir = pathlib.Path(td) / "heavy_broken_robot"
            cad_d = rdir / "cad"
            pcb_d = rdir / "pcb"
            cad_d.mkdir(parents=True)
            pcb_d.mkdir(parents=True)
            (cad_d / "build_cad.py").write_text(
                f'STACKUP_MM = {{"thigh_x_r": 185.5, "foot_x_r": 118.5}}\n# {forbidden}\n',
                encoding="utf-8",
            )
            (pcb_d / "bad_drc.json").write_text(
                '{"violations": [{"severity": "error", "type": "short"}], "unconnected_items": [1]}',
                encoding="utf-8",
            )
            res = critic.critique_robot_dir(rdir, robot_class="heavy_clinical")
            self.assertEqual(res["verdict"], "BLOCK_RELEASE")
            crit_ids = {f["id"] for f in res["findings"] if f["severity"] == critic.CRITICAL}
            for must_catch in ("CRIT-01", "CRIT-02", "CRIT-03", "CRIT-04", "CRIT-06", "CRIT-07", "CRIT-12"):
                self.assertIn(must_catch, crit_ids, f"Missing {must_catch} in {crit_ids}")

    def test_markdown_renderer_ko_and_en(self) -> None:
        good, bad = critic._demo_specs()
        reports = [critic.critique_spec(good), critic.critique_spec(bad)]
        md_ko = critic.render_markdown_report(reports, lang="ko")
        md_en = critic.render_markdown_report(reports, lang="en")
        self.assertIn("적대적 설계 비평 리포트", md_ko)
        self.assertIn("BLOCK_RELEASE", md_ko)
        self.assertIn("Adversarial Red-Team Design Critique Report", md_en)
        self.assertIn("READY_FOR_HIL_BENCH", md_en)

    def test_live_all_3_production_samples_have_zero_critical(self) -> None:
        for rel in (
            "samples/heavy-48v-gait-assist",
            "samples/exo-12dof-sci-rehab",
            "samples/gaitlite-w1-daily-wearable",
        ):
            res = critic.critique_robot_dir(REPO_ROOT / rel)
            crits = [f for f in res["findings"] if f["severity"] == critic.CRITICAL]
            self.assertEqual(
                res["critical_count"],
                0,
                f"{rel} had CRITICAL findings: {crits}",
            )


if __name__ == "__main__":
    unittest.main()
