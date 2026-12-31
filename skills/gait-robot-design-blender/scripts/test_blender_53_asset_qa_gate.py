#!/usr/bin/env python3
"""Unit tests for blender_53_asset_qa_gate.py (pure Python 3 stdlib top-level)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
SCRIPT = SCRIPT_DIR / "blender_53_asset_qa_gate.py"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import blender_53_asset_qa_gate as bqa  # noqa: E402


class TestBlender53AssetQaGate(unittest.TestCase):
    def test_profile_evaluation_web_render_print(self) -> None:
        clean = {
            "file_mb": 9.2,
            "mesh_objects": 21,
            "total_vertices": 342114,
            "total_triangles": 188474,
            "materials_count": 21,
            "empty_material_slots": 0,
            "unassigned_material_objects": 0,
            "non_manifold_edges": 0,
            "boundary_edges": 0,
            "wire_edges": 0,
            "zero_area_faces": 0,
            "negative_scale_objects": 0,
            "unapplied_scale_objects": 0,
            "inverted_closed_shells": 0,
            "ground_z_m": 0.0,
        }
        for prof in ("web_viewer", "render", "print"):
            ok, errs, warns = bqa.evaluate_qa_metrics(clean, profile=prof)
            self.assertTrue(ok, f"{prof}: {errs}")
            self.assertEqual(warns, [])

        # Defect injection: non_manifold + boundary fail `print`, warn in `render`
        open_mesh = dict(clean, non_manifold_edges=5, boundary_edges=12)
        ok_r, errs_r, warns_r = bqa.evaluate_qa_metrics(open_mesh, profile="render")
        self.assertTrue(ok_r, errs_r)
        self.assertTrue(any("non_manifold" in w for w in warns_r))
        ok_p, errs_p, _ = bqa.evaluate_qa_metrics(open_mesh, profile="print")
        self.assertFalse(ok_p)
        self.assertTrue(any("non_manifold" in e for e in errs_p))
        self.assertTrue(any("boundary" in e for e in errs_p))

        # Hard web_viewer defects
        bad = dict(clean, negative_scale_objects=1, empty_material_slots=2, file_mb=18.5)
        ok_w, errs_w, _ = bqa.evaluate_qa_metrics(bad, profile="web_viewer", max_mb=15.0)
        self.assertFalse(ok_w)
        joined = " ".join(errs_w)
        self.assertIn("negative_scale_objects", joined)
        self.assertIn("empty_material_slots", joined)
        self.assertIn("file_exceeds_max_mb", joined)

    def test_camera_framing_pass_clip_behind_and_underfilled(self) -> None:
        cam = {"location": (2.5, 2.0, 1.3), "target": (0.0, 0.0, 0.72), "lens_mm": 42.0, "res_x": 1280, "res_y": 960}
        good_bb = [{"min": (-0.43, -0.35, 0.0), "max": (0.20, 0.35, 1.46)}]
        r_ok = bqa.evaluate_camera_framing(cam, good_bb)
        self.assertTrue(r_ok["pass"], r_ok)
        self.assertGreater(r_ok["fill"], 0.35)

        # Too close -> edge clip
        close_cam = dict(cam, location=(0.8, 0.6, 0.75))
        r_clip = bqa.evaluate_camera_framing(close_cam, good_bb)
        self.assertFalse(r_clip["pass"])
        self.assertTrue(any("clip_" in e for e in r_clip["errors"]), r_clip["errors"])

        # Subject behind camera
        behind_bb = [{"min": (4.0, 3.0, 1.0), "max": (5.0, 4.0, 2.0)}]
        r_beh = bqa.evaluate_camera_framing(cam, behind_bb)
        self.assertFalse(r_beh["pass"])
        self.assertTrue(any("behind_camera" in e for e in r_beh["errors"]), r_beh["errors"])

        # Tiny subject -> underfilled
        tiny_bb = [{"min": (-0.05, -0.05, 0.68), "max": (0.05, 0.05, 0.78)}]
        r_uf = bqa.evaluate_camera_framing(cam, tiny_bb, min_fill=0.4)
        self.assertFalse(r_uf["pass"])
        self.assertTrue(r_uf["underfilled"])

    def test_cli_help_and_demo(self) -> None:
        h = subprocess.run([sys.executable, str(SCRIPT), "--help"], check=True, capture_output=True, text=True)
        self.assertIn("qa", h.stdout)
        self.assertIn("frame-check", h.stdout)
        self.assertIn("review-shots", h.stdout)
        d = subprocess.run([sys.executable, str(SCRIPT), "frame-check", "--demo", "--require-pass"], check=True, capture_output=True, text=True)
        data = json.loads(d.stdout)
        self.assertTrue(data["pass"], data)

    def test_live_blender53_roundtrip_qa(self) -> None:
        if not bqa.find_blender_executable():
            self.skipTest("Blender executable not installed")
        glb = REPO_ROOT / "samples/heavy-48v-gait-assist/cad/titanstride_h48_web_viewer.glb"
        if not glb.exists():
            self.skipTest("TitanStride GLB missing")
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "qa", str(glb), "--profile", "web_viewer", "--max-mb", "15.0", "--require-pass"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, f"stderr={r.stderr}\nstdout={r.stdout}")
        rep = json.loads(r.stdout)
        self.assertTrue(rep["pass"], rep["errors"])
        self.assertGreaterEqual(rep["metrics"]["mesh_objects"], 20)
        self.assertEqual(rep["metrics"]["empty_material_slots"], 0)
        self.assertNotIn("bpy", sys.modules)


if __name__ == "__main__":
    unittest.main()
