#!/usr/bin/env python3
"""Unit tests for gait-robot-ros2-integration generator and validator."""

from __future__ import annotations

import pathlib
import tempfile
import unittest

from ros2_package_generator import generate_ros2_package
from ros2_qos_and_urdf_validator import validate_ros2_package


class TestROS2Integration(unittest.TestCase):
    def test_generate_and_validate_both_modes(self) -> None:
        for mode, expected_hip_max in (("incomplete_qdd", "35.0"), ("complete_sci", "70.0")):
            with tempfile.TemporaryDirectory() as tmp:
                pkg = pathlib.Path(tmp) / "gait_exo_ros2_control"
                gen = generate_ros2_package(pkg, mode=mode)
                self.assertEqual(gen["files_generated"], 15)

                val = validate_ros2_package(pkg)
                self.assertTrue(val["all_ok"], f"Validation failed for {mode}: {val}")
                self.assertTrue(val["checks"]["cpp20_core_compile_and_run_ok"])
                self.assertTrue(val["checks"]["sdf_1khz_ok"])
                self.assertTrue(val["checks"]["gazebo_launch_ast_ok"])

                yaml_text = (pkg / "config/controllers.yaml").read_text(encoding="utf-8")
                self.assertIn(f"left_hip_pitch: {expected_hip_max}", yaml_text)

    def test_generate_with_vision_enabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = pathlib.Path(tmp) / "gait_exo_ros2_control"
            gen = generate_ros2_package(pkg, mode="complete_sci", include_vision=True)
            self.assertEqual(gen["files_generated"], 16)
            self.assertTrue((pkg / "config/vision_perception.yaml").exists())
            val = validate_ros2_package(pkg)
            self.assertTrue(val["all_ok"], f"Vision package validation failed: {val}")
            gz_launch = (pkg / "launch/gazebo_sim.launch.py").read_text(encoding="utf-8")
            self.assertIn("/camera/depth_image", gz_launch)


if __name__ == "__main__":
    unittest.main()
