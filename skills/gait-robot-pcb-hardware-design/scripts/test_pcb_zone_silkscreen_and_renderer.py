#!/usr/bin/env python3
"""Unit tests for pcb_zone_silkscreen_and_renderer.py (pure stdlib top-level)."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import pcb_zone_silkscreen_and_renderer as zr
import apple_pcb_layout_hygiene as hygiene


REPO_ROOT = Path(__file__).resolve().parents[3]
HEAVY_HUB = REPO_ROOT / "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb"
HEAVY_JOINT = REPO_ROOT / "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb"
LIGHT_MAIN = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb"


class TestPcbZoneSilkscreenAndRenderer(unittest.TestCase):
    def test_segment_clipping_against_pad_obstacle(self) -> None:
        obs = [(4.0, -1.0, 6.0, 1.0)]
        segs = zr.clip_segment_against_obstacles(0.0, 0.0, 10.0, 0.0, obs, outline=None, min_len=0.5)
        self.assertEqual(len(segs), 2)
        self.assertAlmostEqual(segs[0][0], 0.0, places=3)
        self.assertAlmostEqual(segs[0][2], 4.0, places=3)
        self.assertAlmostEqual(segs[1][0], 6.0, places=3)
        self.assertAlmostEqual(segs[1][2], 10.0, places=3)

    def test_segment_clipping_against_courtyard_body_away_from_pads(self) -> None:
        # Simulate an aluminum capacitor body spanning Y[38.5..49.5] whose pads are only at the edges
        body_obs = [(103.2, 38.5, 116.7, 49.5), (117.2, 38.5, 130.7, 49.5)]
        segs = zr.clip_segment_against_obstacles(100.5, 43.0, 174.5, 43.0, body_obs, outline=None, min_len=0.9)
        self.assertEqual(len(segs), 2)
        self.assertAlmostEqual(segs[0][2], 103.2, places=2)
        self.assertAlmostEqual(segs[1][0], 130.7, places=2)
        for sx1, sy1, sx2, sy2 in segs:
            for b in body_obs:
                self.assertIsNone(zr._segment_rect_interval(sx1, sy1, sx2, sy2, b))

    def test_parallel_double_line_detector_catches_offset_lines(self) -> None:
        bad_lines = [
            zr.SilkLine(10.0, 60.0, 80.0, 60.0, 0.22),
            zr.SilkLine(10.0, 61.0, 80.0, 61.0, 0.22),
        ]
        self.assertEqual(zr._count_parallel_double_lines(bad_lines), 1)

        good_lines = [
            zr.SilkLine(10.0, 60.0, 80.0, 60.0, 0.22),
            zr.SilkLine(10.0, 76.0, 80.0, 76.0, 0.22),
        ]
        self.assertEqual(zr._count_parallel_double_lines(good_lines), 0)

    def test_divider_straddle_detector_catches_0402_passive(self) -> None:
        fp = zr.FootprintInfo(
            ref="R_TEST",
            val="10k",
            fp_name="R_0402",
            layer="F.Cu",
            x=20.0,
            y=30.0,
            rot_deg=0.0,
            body_bbox=(19.1, 29.5, 20.9, 30.5),
        )
        board = zr.ParsedBoard(
            path=Path("synthetic.kicad_pcb"),
            outline=zr.BoardOutline(kind="rect", x_min=0.0, y_min=0.0, x_max=50.0, y_max=50.0),
            footprints=[fp],
            segments=[],
            vias=[],
            top_zones=[],
            existing_silk_lines=[],
            existing_silk_texts=[],
        )
        hits_bad = zr._count_divider_straddles(board, [(10.0, 30.0, 40.0, 30.0)], clearance=0.06)
        self.assertEqual(len(hits_bad), 1)
        self.assertEqual(hits_bad[0][0], "R_TEST")
        hits_good = zr._count_divider_straddles(board, [(10.0, 28.5, 40.0, 28.5)], clearance=0.06)
        self.assertEqual(len(hits_good), 0)

    def test_parse_rect_and_annular_outlines(self) -> None:
        hub = zr.parse_kicad_pcb(HEAVY_HUB)
        self.assertEqual(hub.outline.kind, "rect")
        self.assertAlmostEqual(hub.outline.x_max - hub.outline.x_min, 176.0, places=1)
        self.assertAlmostEqual(hub.outline.y_max - hub.outline.y_min, 110.0, places=1)
        # Verify true courtyard/body bbox is parsed (C_48_BULK1 body wider than pad span)
        bulk = next(fp for fp in hub.footprints if fp.ref == "C_48_BULK1")
        self.assertGreater(bulk.body_bbox[3] - bulk.body_bbox[1], 9.0)

        joint = zr.parse_kicad_pcb(HEAVY_JOINT)
        self.assertEqual(joint.outline.kind, "annular")
        self.assertGreater(joint.outline.r_out, 50.0)
        self.assertGreater(joint.outline.r_in, 10.0)

    def test_apply_is_idempotent_and_collision_free(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_pcb = Path(td) / "titanstride_h48_hub_8l.kicad_pcb"
            shutil.copy2(HEAVY_HUB, tmp_pcb)
            r1 = zr.apply_zone_silkscreen(tmp_pcb)
            r2 = zr.apply_zone_silkscreen(tmp_pcb)
            self.assertTrue(r1["ok"])
            self.assertTrue(r2["ok"])
            self.assertEqual(r1["zone_lines"], r2["zone_lines"])
            self.assertEqual(r1["zone_texts"], r2["zone_texts"])
            self.assertEqual(r2["pad_collisions"], 0)
            self.assertEqual(r2["body_collisions"], 0)
            self.assertEqual(r2["parallel_double_lines"], 0)
            self.assertEqual(r2["divider_straddles"], 0)
            self.assertEqual(r2["outer_straddles"], 0)
            self.assertEqual(r2["dropped_titles"], [])
            self.assertEqual(r2["dropped_callouts"], [])
            self.assertEqual(r2["outside_outline"], 0)
            self.assertGreaterEqual(r2["min_text_height_mm"], 0.85)

    def test_preserves_apple_matte_black_enig_hygiene(self) -> None:
        orig_txt = HEAVY_HUB.read_text(encoding="utf-8", errors="replace")
        self.assertRegex(orig_txt, r'\(layer\s+"F\.Mask"\s+\(type\s+"Top Solder Mask"\)\s+\(color\s+"Black"\)')
        self.assertRegex(orig_txt, r'\(layer\s+"B\.Mask"\s+\(type\s+"Bottom Solder Mask"\)\s+\(color\s+"Black"\)')
        self.assertIn('(copper_finish "ENIG")', orig_txt)
        h = hygiene.audit_apple_hygiene(HEAVY_HUB, require_fiducials=True, require_ict=True)
        self.assertTrue(h["checks"]["enig_surface_finish"])
        self.assertTrue(h["checks"]["rf_keepout_present"])
        self.assertTrue(h["checks"]["gnd_stitching_vias_ge_20"])
        self.assertTrue(h["checks"]["global_fiducials_ge_3"])
        self.assertTrue(h["checks"]["ict_test_points_ge_4"])

    def test_all_10_robot_boards_pass_audit(self) -> None:
        for _, _, rel in zr.ALL_ROBOT_BOARDS:
            p = REPO_ROOT / rel
            res = zr.audit_zone_silkscreen(p)
            self.assertTrue(res["ok"], f"Audit failed for {rel}: {res}")
            self.assertEqual(res["pad_collisions"], 0, rel)
            self.assertEqual(res["body_collisions"], 0, rel)
            self.assertEqual(res["parallel_double_lines"], 0, rel)
            self.assertEqual(res["divider_straddles"], 0, rel)
            self.assertEqual(res["outer_straddles"], 0, rel)
            self.assertEqual(res["dropped_titles"], [], rel)
            self.assertEqual(res["dropped_callouts"], [], rel)
            self.assertEqual(res["outside_outline"], 0, rel)
            self.assertGreaterEqual(res["min_text_height_mm"], 0.85, rel)

    def test_render_outputs_valid_png(self) -> None:
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("Pillow not installed in this environment")
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / "light_topview.png"
            zr.render_pcb_topview(LIGHT_MAIN, out_png=out_png, theme="studio_green", px_per_mm=4.0)
            self.assertTrue(out_png.exists())
            self.assertGreater(out_png.stat().st_size, 10_000)


if __name__ == "__main__":
    unittest.main()
