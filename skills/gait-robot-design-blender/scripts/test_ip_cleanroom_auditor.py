#!/usr/bin/env python3
"""Unit tests for Clean-Room Originality & IP/Trademark Hygiene Auditor."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ip_cleanroom_auditor as ipa  # noqa: E402


class TestIpCleanroomAuditor(unittest.TestCase):
    def test_catches_competitor_imitation_cues(self) -> None:
        sample = "Inspired by ReWalk, EksoNR, Indego, Atalante X, and WalkON Suit F1."
        hits = ipa.scan_text(sample, "test.md")
        terms = {h["term"] for h in hits}
        for exp in ("ReWalk", "EksoNR", "Indego", "Atalante", "WalkON"):
            self.assertIn(exp, terms)

    def test_catches_closure_trademarks_and_ignores_board(self) -> None:
        dirty = "Use Boa® L6 dial, Fidlock buckle, and Velcro strap on PowerBoard."
        hits = ipa.scan_text(dirty, "test.md")
        terms = {h["term"] for h in hits}
        self.assertEqual(terms, {"Boa", "Fidlock", "Velcro"})

        clean = "Cam-ratchet ladder strap with twin-tab quick-release buckle and hook-and-loop strap on MainBoard."
        self.assertEqual(ipa.scan_text(clean, "clean.md"), [])

    def test_excludes_regulatory_predicate_paths(self) -> None:
        self.assertTrue(ipa._is_excluded("skills/gait-robot-medical-certification/references/01.md", "01.md"))
        self.assertTrue(ipa._is_excluded("skills/gait-robot-validation-regulatory/scripts/check.py", "check.py"))
        self.assertTrue(ipa._is_excluded("skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py", "ip_cleanroom_auditor.py"))
        self.assertFalse(ipa._is_excluded("skills/gait-robot-design-blender/SKILL.md", "SKILL.md"))

    def test_live_repo_cleanroom_gate_passes(self) -> None:
        findings, files_scanned = ipa.scan_repo(REPO_ROOT)
        self.assertGreater(files_scanned, 50)
        self.assertEqual(
            findings,
            [],
            f"Clean-room IP violations remain ({len(findings)}): {findings[:10]}",
        )


if __name__ == "__main__":
    unittest.main()
