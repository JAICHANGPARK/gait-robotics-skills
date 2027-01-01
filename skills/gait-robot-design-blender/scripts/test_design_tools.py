#!/usr/bin/env python3
"""Unit test suite for gait-robot-design-blender scripts (Python 3 stdlib only)."""

from __future__ import annotations

import ast
import pathlib
import unittest
import xml.etree.ElementTree as ET

import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from actuator_sizing import (
    GearboxSpec,
    JointRequirement,
    MotorSpec,
    _demo_presets,
    compute_augmentation_factor,
    estimate_battery_pack,
    evaluate_actuator,
    evaluate_regenerative_torque,
)
from blender_exoskeleton_generator import build_exoskeleton_spec
from urdf_mjcf_exporter import (
    compute_anthropometry,
    generate_mjcf,
    generate_urdf,
    validate_inertia_tensor,
)


class TestActuatorSizing(unittest.TestCase):
    def test_reflected_inertia_and_presets_pass(self) -> None:
        presets = _demo_presets()
        qdd = presets["incomplete_qdd"]["actuator"]
        sci = presets["complete_sci_harmonic"]["actuator"]

        self.assertTrue(qdd["all_ok"], f"QDD preset failed: {qdd}")
        self.assertTrue(sci["all_ok"], f"SCI preset failed: {sci}")

        # Verify J_ref = N^2 * J_rotor scaling
        self.assertAlmostEqual(qdd["reflected_inertia_kg_m2"], 81.0 * 6.0e-5, places=6)
        self.assertAlmostEqual(sci["reflected_inertia_kg_m2"], 3600.0 * 4.5e-5, places=6)
        self.assertGreater(sci["reflected_inertia_kg_m2"], qdd["reflected_inertia_kg_m2"] * 20.0)

    def test_undervoltage_and_overcurrent_detection(self) -> None:
        weak_motor = MotorSpec(
            name="Weak-24V",
            kt_nm_a=0.10,
            r_ohm=1.5,
            j_rotor_kg_m2=2e-5,
            mass_kg=0.2,
            v_bus_v=12.0,
            i_cont_a=2.0,
            i_peak_a=5.0,
            max_rpm=2000.0,
        )
        gear = GearboxSpec(ratio=10.0, efficiency=0.85, mass_kg=0.2, backdrivable=True, topology="qdd")
        req = JointRequirement("hip", peak_torque_nm=30.0, rms_torque_nm=10.0, peak_vel_rad_s=4.0, rms_vel_rad_s=1.5)
        rep = evaluate_actuator(weak_motor, gear, req)
        self.assertFalse(rep.all_ok)
        self.assertFalse(rep.torque_ok)
        self.assertFalse(rep.continuous_thermal_ok)
        self.assertFalse(rep.voltage_ok)

    def test_battery_pack_scaling(self) -> None:
        b2 = estimate_battery_pack(avg_elec_power_w=100.0, duration_hours=2.0, v_bus_v=48.0, dod=0.8, efficiency=0.9)
        b4 = estimate_battery_pack(avg_elec_power_w=100.0, duration_hours=4.0, v_bus_v=48.0, dod=0.8, efficiency=0.9)
        self.assertAlmostEqual(b2["required_energy_wh"], 200.0 / 0.72, places=2)
        self.assertAlmostEqual(b4["required_energy_wh"], 2.0 * b2["required_energy_wh"], places=1)

    def test_mooney_augmentation_factor_distal_penalty(self) -> None:
        af_foot = compute_augmentation_factor(pos_power_w=12.0, interface_eff=1.0, foot_kg=1.0)
        af_waist = compute_augmentation_factor(pos_power_w=12.0, interface_eff=1.0, waist_kg=1.0)
        # Moving 1 kg from foot (14.8 W/kg) to waist (3.3 W/kg) saves exactly 11.5 W
        self.assertAlmostEqual(af_waist["augmentation_factor_w"] - af_foot["augmentation_factor_w"], 11.5, places=2)

        # Yandell (2017) interface compliance reduces delivered power
        af_soft = compute_augmentation_factor(pos_power_w=12.0, interface_eff=0.75, waist_kg=1.0)
        self.assertLess(af_soft["augmentation_factor_w"], af_waist["augmentation_factor_w"])

    def test_rotor_accel_torque_regen_and_dq_voltage_ellipse(self) -> None:
        m_dq = MotorSpec(
            name="PMSM-DQ", kt_nm_a=0.14, r_ohm=0.22, j_rotor_kg_m2=6e-5,
            mass_kg=0.5, v_bus_v=48.0, i_cont_a=15.0, i_peak_a=35.0, max_rpm=4000.0,
            l_ph_h=95e-6, pole_pairs=21,
        )
        m_dc = MotorSpec(
            name="PMSM-DC", kt_nm_a=0.14, r_ohm=0.22, j_rotor_kg_m2=6e-5,
            mass_kg=0.5, v_bus_v=48.0, i_cont_a=15.0, i_peak_a=35.0, max_rpm=4000.0,
        )
        gear = GearboxSpec(ratio=9.0, efficiency=0.90, mass_kg=0.25, backdrivable=True, topology="qdd")
        req0 = JointRequirement("hip", peak_torque_nm=25.0, rms_torque_nm=10.0, peak_vel_rad_s=3.5, rms_vel_rad_s=1.4, peak_accel_rad_s2=0.0)
        req_a = JointRequirement("hip", peak_torque_nm=25.0, rms_torque_nm=10.0, peak_vel_rad_s=3.5, rms_vel_rad_s=1.4, peak_accel_rad_s2=100.0)
        r0 = evaluate_actuator(m_dc, gear, req0)
        ra = evaluate_actuator(m_dq, gear, req_a)
        self.assertGreater(ra.rotor_accel_torque_nm, 0.0)
        self.assertGreater(ra.required_motor_peak_torque_nm, r0.required_motor_peak_torque_nm)
        self.assertGreater(ra.required_v_peak_v, evaluate_actuator(m_dc, gear, req_a).required_v_peak_v)
        # Regenerative braking returns less torque than motoring demand
        tau_mot = abs(evaluate_regenerative_torque(20.0, 2.0, 10.0, 0.85))
        tau_reg = abs(evaluate_regenerative_torque(20.0, -2.0, 10.0, 0.85))
        self.assertGreater(tau_mot, tau_reg)


class TestUrdfMjcfExporter(unittest.TestCase):
    def test_anthropometry_winter_ratios(self) -> None:
        h = 1.80
        a = compute_anthropometry(h, 75.0, "incomplete_qdd")
        self.assertAlmostEqual(a["thigh_len_m"], 0.245 * h, places=3)
        self.assertAlmostEqual(a["shank_len_m"], 0.246 * h, places=3)
        self.assertAlmostEqual(a["foot_len_m"], 0.152 * h, places=3)

    def test_inertia_validation_rejects_invalid(self) -> None:
        self.assertTrue(validate_inertia_tensor(0.02, 0.03, 0.04))
        self.assertFalse(validate_inertia_tensor(0.0, 0.03, 0.04))
        self.assertFalse(validate_inertia_tensor(0.01, 0.01, 0.05))  # violates triangle inequality

    def test_urdf_and_mjcf_well_formed_and_valid(self) -> None:
        for mode in ("incomplete_qdd", "complete_sci"):
            urdf_str = generate_urdf(1.75, 70.0, mode)
            root = ET.fromstring(urdf_str)
            self.assertEqual(root.tag, "robot")
            self.assertEqual(len(root.findall("link")), 7)
            self.assertEqual(len(root.findall("joint")), 6)

            for link in root.findall("link"):
                inert = link.find("./inertial/inertia")
                self.assertIsNotNone(inert)
                ixx = float(inert.attrib["ixx"])
                iyy = float(inert.attrib["iyy"])
                izz = float(inert.attrib["izz"])
                self.assertTrue(validate_inertia_tensor(ixx, iyy, izz), f"Bad inertia on {link.attrib['name']}")

            for joint in root.findall("joint"):
                lim = joint.find("limit")
                self.assertIsNotNone(lim)
                self.assertLess(float(lim.attrib["lower"]), float(lim.attrib["upper"]))

            mjcf_str = generate_mjcf(1.75, 70.0, mode)
            mj_root = ET.fromstring(mjcf_str)
            self.assertEqual(mj_root.tag, "mujoco")
            self.assertEqual(len(mj_root.findall("./actuator/motor")), 6)
            expected_arm = "0.0350" if mode == "complete_sci" else "0.0050"
            self.assertEqual(mj_root.find("./default/joint").attrib["armature"], expected_arm)

    def test_urdf_ros2_control_tag(self) -> None:
        urdf_ros2 = generate_urdf(1.75, 70.0, "incomplete_qdd", include_ros2_control=True)
        root = ET.fromstring(urdf_ros2)
        rc = root.find("ros2_control")
        self.assertIsNotNone(rc)
        self.assertEqual(len(rc.findall("joint")), 6)

    def test_custom_anthropometry_and_12dof(self) -> None:
        a = compute_anthropometry(
            1.70, 82.0, "complete_sci",
            pelvis_width_m=0.38, thigh_len_m=0.45, shank_len_m=0.41,
            foot_len_m=0.28, foot_width_m=0.11, ankle_height_m=0.075, dof_mode="12dof",
        )
        self.assertAlmostEqual(a["pelvis_width_m"], 0.38, places=4)
        self.assertAlmostEqual(a["hip_height_m"], 0.45 + 0.41 + 0.075, places=4)

        urdf12 = generate_urdf(
            1.70, 82.0, "complete_sci", include_ros2_control=True, dof_mode="12dof",
            pelvis_width_m=0.38, thigh_len_m=0.45, shank_len_m=0.41,
            foot_len_m=0.28, foot_width_m=0.11, ankle_height_m=0.075,
        )
        root = ET.fromstring(urdf12)
        self.assertEqual(len(root.findall("joint")), 12)
        self.assertEqual(len(root.find("ros2_control").findall("joint")), 12)
        for link in root.findall("link"):
            inert = link.find("./inertial/inertia")
            self.assertTrue(validate_inertia_tensor(
                float(inert.attrib["ixx"]), float(inert.attrib["iyy"]), float(inert.attrib["izz"])
            ))

        mjcf12 = generate_mjcf(1.70, 82.0, "complete_sci", dof_mode="12dof", pelvis_width_m=0.38)
        mj_root = ET.fromstring(mjcf12)
        self.assertEqual(len(mj_root.findall("./actuator/motor")), 12)

    def test_mjcf_phri_grf_sensors_and_terrains(self) -> None:
        for terrain, expect_geom in (("flat", None), ("slope", "rehab_ramp_5deg"), ("uneven", "bump_1")):
            xml_str = generate_mjcf(1.72, 70.0, "complete_sci", dof_mode="12dof", terrain=terrain, include_phri=True)
            mj_root = ET.fromstring(xml_str)
            self.assertEqual(len(mj_root.findall("./actuator/motor")), 12)
            self.assertIn("human_torso", xml_str)
            self.assertIn("thigh_cuff_phri", xml_str)
            self.assertIn("shank_cuff_phri", xml_str)
            sensors = mj_root.find("sensor")
            self.assertIsNotNone(sensors)
            self.assertEqual(len(sensors.findall("touch")), 8)
            self.assertEqual(len(sensors.findall("accelerometer")), 1)
            self.assertEqual(len(sensors.findall("gyro")), 1)
            self.assertEqual(len(sensors.findall("jointpos")), 12)
            if expect_geom:
                geom_names = {g.attrib.get("name") for g in mj_root.findall(".//geom")}
                self.assertIn(expect_geom, geom_names)

    def test_camera_and_stairs_export(self) -> None:
        urdf_xml = generate_urdf(1.72, 70.0, "complete_sci", include_ros2_control=True, dof_mode="12dof", include_camera=True, camera_mount="pelvis_front")
        urdf_root = ET.fromstring(urdf_xml)
        self.assertIsNotNone(urdf_root.find(".//link[@name='ego_rgbd_cam_optical_frame']"))
        self.assertIsNotNone(urdf_root.find(".//sensor[@name='ego_rgbd_cam']"))

        mjcf_xml = generate_mjcf(1.72, 70.0, "complete_sci", dof_mode="12dof", terrain="stairs", include_camera=True, camera_mount="pelvis_front")
        mj_root = ET.fromstring(mjcf_xml)
        self.assertIsNotNone(mj_root.find(".//camera[@name='ego_rgbd_cam']"))
        geom_names = {g.attrib.get("name") for g in mj_root.findall(".//geom")}
        for step in ("stair_step_1", "stair_step_2", "stair_step_3", "ego_rgbd_cam_geom"):
            self.assertIn(step, geom_names)


class TestBlenderGenerator(unittest.TestCase):
    def test_dry_run_spec_consistency(self) -> None:
        spec = build_exoskeleton_spec(1.75, 70.0, "incomplete_qdd", num_frames=60)
        d = spec["dimensions_m"]
        self.assertEqual(len(spec["links"]), 7)
        self.assertEqual(len(spec["joints"]), 6)
        self.assertEqual(spec["keyframes_count"], 60)
        self.assertAlmostEqual(
            d["hip_z"],
            d["thigh_len"] + d["shank_len"] + d["ankle_z"],
            places=3,
        )

    def test_no_read_factory_settings_call(self) -> None:
        script_path = pathlib.Path(__file__).with_name("blender_exoskeleton_generator.py")
        tree = ast.parse(script_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                self.assertNotEqual(
                    node.attr,
                    "read_factory_settings",
                    "Forbidden call to read_factory_settings() detected!",
                )
            if isinstance(node, ast.Name):
                self.assertNotEqual(node.id, "read_factory_settings")


if __name__ == "__main__":
    unittest.main()
