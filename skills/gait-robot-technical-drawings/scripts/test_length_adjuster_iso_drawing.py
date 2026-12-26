#!/usr/bin/env python3
"""Unit tests for length_adjuster_iso_drawing.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import length_adjuster_iso_drawing as la  # noqa: E402


class TestLengthAdjusterIsoDrawing(unittest.TestCase):
    def test_01_generates_both_presets_with_dual_lock_and_slack(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for preset, token in (("gaitlite", "GW1-ADJ-701"), ("exo12dof", "EXO-ADJ-801")):
                out = Path(td) / f"{preset}_adj.svg"
                self.assertEqual(la.main(["--preset", preset, "--out-svg", str(out)]), 0)
                txt = out.read_text(encoding="utf-8")
                self.assertIn(token, txt)
                self.assertIn("SECTION B–B", txt)
                self.assertIn("Internal Cable Slack Loop", txt)
                self.assertIn("0 N Connector Pull", txt)


if __name__ == "__main__":
    unittest.main()
