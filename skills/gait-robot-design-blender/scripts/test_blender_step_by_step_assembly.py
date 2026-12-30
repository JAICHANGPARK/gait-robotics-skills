#!/usr/bin/env python3
"""Pure-stdlib unit tests for real-CAD & real-KiCad blender_step_by_step_assembly_animator.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
PCB_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"
sys.path.insert(0, str(SCRIPT_DIR))

import blender_step_by_step_assembly_animator as asm


class TestBlenderStepByStepAssembly(unittest.TestCase):
    def test_parse_real_kicad_pcbs(self) -> None:
        hub = asm.parse_kicad_pcb(PCB_DIR / "gait_exo_pelvic_hub_8l.kicad_pcb")
        self.assertEqual(hub["outline"]["shape"], "rounded_rect")
        self.assertAlmostEqual(hub["outline"]["width_mm"], 136.0, delta=0.5)
        self.assertAlmostEqual(hub["outline"]["height_mm"], 96.0, delta=0.5)
        self.assertEqual(len(hub["mounting_holes_mm"]), 4)
        self.assertGreaterEqual(hub["footprint_count"], 200)
        self.assertGreaterEqual(hub["trace_count_fcu"], 1000)

        ring = asm.parse_kicad_pcb(PCB_DIR / "gait_exo_joint_ring_6l.kicad_pcb")
        self.assertEqual(ring["outline"]["shape"], "annulus")
        self.assertAlmostEqual(ring["outline"]["r_outer_mm"], 47.0, delta=0.5)
        self.assertAlmostEqual(ring["outline"]["r_inner_mm"], 13.0, delta=0.5)
        self.assertEqual(len(ring["mounting_holes_mm"]), 4)
        self.assertGreaterEqual(ring["footprint_count"], 120)

        bms = asm.parse_kicad_pcb(PCB_DIR / "gait_exo_bms_charger_4l.kicad_pcb")
        self.assertEqual(bms["outline"]["shape"], "rounded_rect")
        self.assertAlmostEqual(bms["outline"]["width_mm"], 124.0, delta=0.5)
        self.assertAlmostEqual(bms["outline"]["height_mm"], 76.0, delta=0.5)
        self.assertEqual(len(bms["mounting_holes_mm"]), 4)
        self.assertGreaterEqual(bms["footprint_count"], 140)

    def test_manifest_stages_fastener_kinematics_and_dry_run(self) -> None:
        m = asm.build_step_assembly_manifest(fps=24, pcb_dir=PCB_DIR)
        self.assertEqual(len(m["stages"]), 10)
        self.assertEqual(m["total_frames"], 312)

        prev_end = 0
        for st in m["stages"]:
            self.assertGreater(st["start"], prev_end)
            self.assertGreater(st["end"], st["start"])
            prev_end = st["end"]

        self.assertEqual(m["totals"]["real_pcb_count"], 3)
        self.assertGreaterEqual(m["totals"]["real_pcb_footprints"], 500)
        for fk in m["fastener_kinematics"].values():
            self.assertEqual(fk["rotation_mode"], "QUATERNION")
            self.assertGreater(fk["approach_m"], fk["engage_m"])
            self.assertGreaterEqual(fk["turns"], 3.0)

        script = str(SCRIPT_DIR / "blender_step_by_step_assembly_animator.py")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "manifest.json"
            subprocess.run([sys.executable, script, "--dry-run", "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "gait_robot_real_cad_kicad_assembly_v2")


if __name__ == "__main__":
    unittest.main()
