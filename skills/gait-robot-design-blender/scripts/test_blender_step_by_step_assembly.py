#!/usr/bin/env python3
"""Pure-stdlib unit tests for 14-stage bottom-up modular blender_step_by_step_assembly_animator.py."""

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
        self.assertIn("J_BAT", hub["key_connectors_mm"])
        self.assertIn("J_CAN_R", hub["key_connectors_mm"])

        ring = asm.parse_kicad_pcb(PCB_DIR / "gait_exo_joint_ring_6l.kicad_pcb")
        self.assertEqual(ring["outline"]["shape"], "annulus")
        self.assertAlmostEqual(ring["outline"]["r_outer_mm"], 47.0, delta=0.5)
        self.assertAlmostEqual(ring["outline"]["r_inner_mm"], 13.0, delta=0.5)
        self.assertEqual(len(ring["mounting_holes_mm"]), 4)
        self.assertIn("J_PHASE_UVW", ring["key_connectors_mm"])

        bms = asm.parse_kicad_pcb(PCB_DIR / "gait_exo_bms_charger_4l.kicad_pcb")
        self.assertEqual(bms["outline"]["shape"], "rounded_rect")
        self.assertAlmostEqual(bms["outline"]["width_mm"], 124.0, delta=0.5)
        self.assertEqual(len(bms["mounting_holes_mm"]), 4)
        self.assertIn("J_PACK_48V", bms["key_connectors_mm"])

    def test_manifest_14_stages_covers_stackup_and_dry_run(self) -> None:
        m = asm.build_step_assembly_manifest(fps=24, pcb_dir=PCB_DIR)
        self.assertEqual(len(m["stages"]), 14)
        self.assertEqual(m["total_frames"], 780)
        self.assertAlmostEqual(m["duration_s"], 32.5, delta=0.05)

        prev_end = 0
        for st in m["stages"]:
            self.assertEqual(st["start"], prev_end + 1)
            self.assertGreater(st["end"], st["start"])
            prev_end = st["end"]
        self.assertEqual(prev_end, 780)

        self.assertEqual(len(m["hud_events"]), 16)
        prev_h = 0
        for ev in m["hud_events"]:
            self.assertEqual(ev["start"], prev_h + 1)
            prev_h = ev["end"]
        self.assertEqual(prev_h, 780)

        # Verify exact zero-collision Ankle & Hip stackup invariants
        sk = m["stackup_mm"]
        self.assertAlmostEqual(sk["hip_qdd_x_r"] + 78.1, sk["thigh_x_r"] - 10.0, delta=0.2)
        self.assertAlmostEqual(sk["knee_qdd_x_r"] - 78.1, sk["thigh_x_r"], delta=0.2)
        self.assertAlmostEqual(sk["ankle_qdd_x_r"] - 54.5, sk["foot_x_r"] + 82.5, delta=0.2)
        self.assertGreater(sk["thigh_x_r"] - 10.0, sk["shank_x_r"])

        self.assertGreaterEqual(len(m["product_covers"]), 5)
        self.assertGreaterEqual(len(m["cable_harnesses"]), 14)
        sz = m["sizing_motions"]["thigh_shank_telescope_mm"]
        self.assertAlmostEqual(sz["thigh_ext_mm"] + sz["shank_ext_mm"], sz["root_lift_mm"], delta=0.01)

        script = str(SCRIPT_DIR / "blender_step_by_step_assembly_animator.py")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "manifest.json"
            subprocess.run([sys.executable, script, "--dry-run", "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "gait_robot_real_cad_kicad_assembly_v4")

    def test_commercial_mode_manifest_and_macro_sizing(self) -> None:
        m = asm.build_step_assembly_manifest(fps=24, pcb_dir=PCB_DIR, mode="commercial")
        self.assertEqual(m["tier"], "normal")
        self.assertIn("NORMAL", m["display_name"])
        self.assertEqual(m["mode"], "commercial")
        self.assertEqual(len(m["stages"]), 17)
        self.assertEqual(m["total_frames"], 1320)
        self.assertAlmostEqual(m["duration_s"], 55.0, delta=0.05)

        prev_end = 0
        for st in m["stages"]:
            self.assertEqual(st["start"], prev_end + 1)
            self.assertGreater(st["end"], st["start"])
            prev_end = st["end"]
        self.assertEqual(prev_end, 1320)

        prev_h = 0
        for ev in m["hud_events"]:
            self.assertEqual(ev["start"], prev_h + 1)
            prev_h = ev["end"]
        self.assertEqual(prev_h, 1320)

        sm = m["sizing_motions"]
        self.assertIn("waist_width_macro", sm)
        self.assertIn("thigh_telescope_macro", sm)
        self.assertIn("shank_telescope_macro", sm)
        self.assertAlmostEqual(
            sm["thigh_telescope_macro"]["thigh_ext_mm"] + sm["shank_telescope_macro"]["shank_ext_mm"],
            sm["shank_telescope_macro"]["total_root_lift_mm"],
            delta=0.01,
        )

        script = str(SCRIPT_DIR / "blender_step_by_step_assembly_animator.py")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "commercial_manifest.json"
            subprocess.run([sys.executable, script, "--mode", "commercial", "--dry-run", "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["mode"], "commercial")
            self.assertEqual(data["total_frames"], 1320)


if __name__ == "__main__":
    unittest.main()
