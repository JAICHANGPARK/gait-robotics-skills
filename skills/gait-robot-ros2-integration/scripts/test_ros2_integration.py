#!/usr/bin/env python3
"""Unit tests for gait-robot-ros2-integration generator and validator."""

from __future__ import annotations

import pathlib
import tempfile
import unittest

import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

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

    def test_controllers_yaml_contains_patient_anthropometry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = pathlib.Path(tmp) / "gait_exo_ros2_control"
            generate_ros2_package(
                pkg,
                mode="complete_sci",
                patient_mass_kg=92.5,
                thigh_len_m=0.460,
                shank_len_m=0.445,
                foot_len_m=0.280,
                foot_width_m=0.105,
                ankle_height_m=0.075,
                pelvis_width_m=0.290,
            )
            yaml_text = (pkg / "config/controllers.yaml").read_text(encoding="utf-8")
            self.assertIn("anthropometry:", yaml_text)
            self.assertIn("patient_mass_kg: 92.500", yaml_text)
            self.assertIn("thigh_len_m: 0.4600", yaml_text)
            self.assertIn("shank_len_m: 0.4450", yaml_text)
            self.assertIn("foot_len_m: 0.2800", yaml_text)
            self.assertIn("foot_width_m: 0.1050", yaml_text)
            self.assertIn("ankle_height_m: 0.0750", yaml_text)
            self.assertIn("pelvis_width_m: 0.2900", yaml_text)
            val = validate_ros2_package(pkg)
            self.assertTrue(val["all_ok"], f"Anthropometry package validation failed: {val}")


if __name__ == "__main__":
    unittest.main()
