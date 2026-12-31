#!/usr/bin/env python3
"""Pure-stdlib unit tests for blender_multi_robot_commercial_animator.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import blender_multi_robot_commercial_animator as mr


class TestMultiRobotCommercialAnimator(unittest.TestCase):
    def test_gaitlite_w1_manifest_and_dry_run(self) -> None:
        m = mr.build_robot_manifest("gaitlite_w1", fps=24)
        self.assertEqual(m["tier"], "light")
        self.assertIn("LIGHT", m["display_name"])
        self.assertEqual(m["total_frames"], 960)
        self.assertAlmostEqual(m["duration_s"], 40.0, delta=0.05)
        self.assertEqual(len(m["stages"]), 10)
        self.assertEqual(len(m["real_kicad_pcbs"]), 2)
        self.assertGreater(m["totals"]["real_pcb_footprints"], 300)

        prev = 0
        for st in m["stages"]:
            self.assertEqual(st["start"], prev + 1)
            prev = st["end"]
        self.assertEqual(prev, 960)

        prev_h = 0
        for ev in m["hud_events"]:
            self.assertEqual(ev["start"], prev_h + 1)
            prev_h = ev["end"]
        self.assertEqual(prev_h, 960)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gl.json"
            subprocess.run([sys.executable, str(SCRIPT_DIR / "blender_multi_robot_commercial_animator.py"), "--robot", "light", "--dry-run", "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["robot"], "gaitlite_w1")
            self.assertEqual(data["tier"], "light")

    def test_titanstride_h48_manifest_and_dry_run(self) -> None:
        m = mr.build_robot_manifest("titanstride_h48", fps=24)
        self.assertEqual(m["tier"], "heavy")
        self.assertIn("HEAVY", m["display_name"])
        self.assertEqual(m["total_frames"], 1320)
        self.assertAlmostEqual(m["duration_s"], 55.0, delta=0.05)
        self.assertEqual(len(m["stages"]), 14)
        self.assertEqual(len(m["real_kicad_pcbs"]), 3)
        self.assertGreater(m["totals"]["real_pcb_footprints"], 550)

        prev = 0
        for st in m["stages"]:
            self.assertEqual(st["start"], prev + 1)
            prev = st["end"]
        self.assertEqual(prev, 1320)

        prev_h = 0
        for ev in m["hud_events"]:
            self.assertEqual(ev["start"], prev_h + 1)
            prev_h = ev["end"]
        self.assertEqual(prev_h, 1320)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ts.json"
            subprocess.run([sys.executable, str(SCRIPT_DIR / "blender_multi_robot_commercial_animator.py"), "--robot", "heavy", "--dry-run", "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["robot"], "titanstride_h48")
            self.assertEqual(data["tier"], "heavy")


if __name__ == "__main__":
    unittest.main()
