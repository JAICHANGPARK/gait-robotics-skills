#!/usr/bin/env python3
"""Unit tests for gait-robot-vision-perception skill scripts."""

from __future__ import annotations

import pathlib
import sys
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from camera_mount_and_fov_designer import CAMERA_PRESETS, design_camera_mount
from vision_terrain_analyzer import (
    VisionTerrainSupervisor,
    analyze_depth_map,
    synthesize_depth_map,
)


class TestCameraMountAndFov(unittest.TestCase):
    def test_all_presets_and_xml_valid(self) -> None:
        for preset in CAMERA_PRESETS:
            spec = design_camera_mount(preset=preset, mount="pelvis_front", user_height_m=1.72, emit_xml=True)
            self.assertLess(spec["near_blind_zone_m"], spec["far_ground_lookahead_m"])
            self.assertTrue(spec["bystander_face_privacy_ok"], f"privacy failed for {preset}")
            self.assertGreater(spec["max_exposure_ms_for_1px_blur"], 0.0)
            # Ensure XML snippets parse cleanly when wrapped
            urdf_root = ET.fromstring(f"<robot>{spec['urdf_snippet']}</robot>")
            self.assertIsNotNone(urdf_root.find(".//link[@name='ego_rgbd_cam_optical_frame']"))
            mjcf_root = ET.fromstring(f"<body>{spec['mjcf_snippet']}</body>")
            self.assertIsNotNone(mjcf_root.find("camera[@name='ego_rgbd_cam']"))

    def test_invalid_upward_pitch_rejected(self) -> None:
        with self.assertRaises(ValueError):
            design_camera_mount(pitch_deg=10.0)


class TestVisionTerrainAnalyzer(unittest.TestCase):
    def test_all_seven_synthetic_scenes(self) -> None:
        expected = {
            "level_walk": "level_walk",
            "ramp_ascent": "ramp_ascent",
            "ramp_descent": "ramp_descent",
            "stair_ascent": "stair_ascent",
            "stair_descent": "stair_descent",
            "floor_obstacle": "floor_obstacle",
            "glare_dropout": "unknown",
        }
        for scene, exp_terrain in expected.items():
            dmap = synthesize_depth_map(scene)
            res = analyze_depth_map(dmap)
            self.assertEqual(res["terrain"], exp_terrain, f"scene={scene} got {res}")
            if scene == "stair_ascent":
                self.assertAlmostEqual(res["est_riser_m"], 0.17, delta=0.03)
                self.assertAlmostEqual(res["distance_to_first_step_m"], 0.90, delta=0.08)
                self.assertGreaterEqual(res["confidence"], 0.80)
            elif scene == "glare_dropout":
                self.assertEqual(res["fault"], "vision_degraded")
            elif scene == "floor_obstacle":
                self.assertTrue(res["obstacle_detected"])
                self.assertAlmostEqual(res["obstacle_distance_m"], 0.85, delta=0.08)

    def test_supervisor_hysteresis_and_stair_confirm(self) -> None:
        sup = VisionTerrainSupervisor(impairment="complete_sci", hysteresis_frames=3)
        stairs = analyze_depth_map(synthesize_depth_map("stair_ascent"))

        d1 = sup.update(stairs, frame_age_ms=33.0)
        d2 = sup.update(stairs, frame_age_ms=33.0)
        d3 = sup.update(stairs, frame_age_ms=33.0)
        self.assertFalse(d1["switched"])
        self.assertFalse(d2["switched"])
        self.assertFalse(d3["switched"])
        self.assertTrue(d3["requires_confirm"])
        self.assertEqual(d3["recommended_terrain"], "stair_ascent")

        # Incomplete QDD switches automatically after 3 frames
        sup_qdd = VisionTerrainSupervisor(impairment="incomplete_qdd", hysteresis_frames=3)
        for _ in range(3):
            dq = sup_qdd.update(stairs, frame_age_ms=33.0)
        self.assertTrue(dq["switched"])
        self.assertFalse(dq["requires_confirm"])

    def test_supervisor_watchdog_fallback_and_close_obstacle(self) -> None:
        sup = VisionTerrainSupervisor(impairment="complete_sci", obstacle_stop_dist_m=0.70)
        level = analyze_depth_map(synthesize_depth_map("level_walk"))
        stale = sup.update(level, frame_age_ms=260.0)
        self.assertTrue(stale["fallback_active"])
        self.assertEqual(stale["source"], "imu_fsr_nominal")

        close_obs = {
            "terrain": "floor_obstacle",
            "confidence": 0.92,
            "fault": None,
            "obstacle_detected": True,
            "obstacle_distance_m": 0.55,
            "obstacle_height_m": 0.10,
        }
        alert = sup.update(close_obs, frame_age_ms=33.0)
        self.assertTrue(alert["obstacle_alert"])
        self.assertTrue(alert["requires_confirm"])


if __name__ == "__main__":
    unittest.main()
