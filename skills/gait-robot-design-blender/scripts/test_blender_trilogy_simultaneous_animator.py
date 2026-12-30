#!/usr/bin/env python3
"""Pure-stdlib unit tests for blender_trilogy_simultaneous_animator.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import blender_trilogy_simultaneous_animator as tri


class TestTrilogySimultaneousAnimator(unittest.TestCase):
    def test_trilogy_manifest_and_dry_run(self) -> None:
        m = tri.build_trilogy_manifest(fps=24)
        self.assertEqual(m["total_frames"], 1080)
        self.assertAlmostEqual(m["duration_s"], 45.0, delta=0.05)
        self.assertEqual(len(m["stages"]), 9)
        self.assertEqual(len(m["hud_events"]), 9)
        self.assertEqual(m["totals"]["robot_count"], 3)
        self.assertEqual(m["totals"]["real_pcb_count"], 8)
        self.assertGreater(m["totals"]["real_pcb_footprints"], 1400)
        self.assertIn("gaitlite_w1", m["robots"])
        self.assertIn("exo_12dof", m["robots"])
        self.assertIn("titanstride_h48", m["robots"])
        self.assertEqual(m["robots"]["titanstride_h48"]["tier"], "heavy")
        self.assertEqual(m["robots"]["exo_12dof"]["tier"], "normal")
        self.assertEqual(m["robots"]["gaitlite_w1"]["tier"], "light")
        self.assertIn("HEAVY", m["robots"]["titanstride_h48"]["display_name"])
        self.assertIn("NORMAL", m["robots"]["exo_12dof"]["display_name"])
        self.assertIn("LIGHT", m["robots"]["gaitlite_w1"]["display_name"])

        prev = 0
        for st in m["stages"]:
            self.assertEqual(st["start"], prev + 1)
            prev = st["end"]
        self.assertEqual(prev, 1080)

        prev_h = 0
        for ev in m["hud_events"]:
            self.assertEqual(ev["start"], prev_h + 1)
            prev_h = ev["end"]
        self.assertEqual(prev_h, 1080)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "trilogy.json"
            subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "blender_trilogy_simultaneous_animator.py"), "--dry-run", "--out", str(out)],
                check=True,
            )
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["totals"]["real_pcb_count"], 8)


if __name__ == "__main__":
    unittest.main()
