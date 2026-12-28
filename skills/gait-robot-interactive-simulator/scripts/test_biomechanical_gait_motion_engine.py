#!/usr/bin/env python3
"""Unit & fault-injection tests for biomechanical_gait_motion_engine.py (pure stdlib)."""
from __future__ import annotations

import copy
import math
import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import biomechanical_gait_motion_engine as bme  # noqa: E402


class TestBiomechanicalGaitMotionEngine(unittest.TestCase):
    def test_literature_and_profile_contracts(self) -> None:
        self.assertGreaterEqual(len(bme.BIOMECHANICS_LITERATURE_SPEC["references"]), 5)
        self.assertEqual(len(bme.BIOMECHANICS_LITERATURE_SPEC["rancho_8_phases"]), 8)
        self.assertEqual(len(bme.GAIT_BIOMECHANICAL_PROFILES), 6)
        self.assertGreaterEqual(len(bme.ANATOMICAL_ROM_LIMITS_DEG), 16)

    def test_2link_ik_fk_round_trip_sub_0p1mm(self) -> None:
        hip = (0.12, 0.86)
        for ax, az in ((0.0, 0.075), (0.12, 0.075), (0.28, 0.075), (0.35, 0.14)):
            hf, kf = bme.solve_2link_leg_ik(hip, (ax, az), 0.43, 0.43)
            self.assertGreaterEqual(kf, 0.0)
            rx, rz = bme.forward_2link_leg_fk(hip, hf, kf, 0.43, 0.43)
            err_mm = math.hypot(rx - ax, rz - az) * 1000.0
            self.assertLess(err_mm, 0.1, f"IK/FK error too high: {err_mm} mm for {(ax, az)}")

    def test_all_6_profiles_pass_all_7_quality_checks(self) -> None:
        for pname in bme.GAIT_BIOMECHANICAL_PROFILES:
            cyc = bme.synthesize_hybrid_ik_fk_gait_cycle(pname, n_frames=120)
            rep = bme.audit_gait_motion_quality(cyc)
            self.assertTrue(rep["passed"], f"{pname} failed {rep['failed_checks']}: {rep['metrics']}")
            self.assertLess(rep["metrics"]["max_stance_foot_slip_mm"], 1.0)
            self.assertEqual(rep["metrics"]["rom_violation_count"], 0)
            self.assertLessEqual(rep["metrics"]["pelvis_thorax_counter_corr"], -0.70)
            self.assertLessEqual(rep["metrics"]["head_world_yaw_rms_deg"], 2.0)
            self.assertGreater(rep["metrics"]["elbow_lag_deg"], 0.0)
            self.assertGreater(rep["metrics"]["wrist_lag_deg"], rep["metrics"]["elbow_lag_deg"])

    def test_legacy_naive_fk_fails_multiple_quality_gates(self) -> None:
        leg = bme.synthesize_legacy_fk_naive_cycle("healthy_normal", n_frames=120)
        rep = bme.audit_gait_motion_quality(leg)
        self.assertFalse(rep["passed"])
        for g in ("stance_foot_slip_ok", "pelvis_thorax_counter_rot_ok", "head_stabilization_ok", "arm_follow_through_lag_ok"):
            self.assertIn(g, rep["failed_checks"], f"Expected legacy failure on {g}, got {rep['failed_checks']}")

    def test_fault_injection_rom_violation_caught(self) -> None:
        cyc = copy.deepcopy(bme.synthesize_hybrid_ik_fk_gait_cycle("healthy_normal"))
        cyc["frames"][10]["angles_deg"]["elbow_flex_deg_l"] = -12.0
        cyc["frames"][11]["angles_deg"]["wrist_radial_ulnar_deg_r"] = 48.0
        rep = bme.audit_gait_motion_quality(cyc)
        self.assertFalse(rep["passed"])
        self.assertIn("rom_limits_ok", rep["failed_checks"])
        self.assertGreaterEqual(rep["metrics"]["rom_violation_count"], 2)

    def test_fault_injection_joint_pop_caught(self) -> None:
        cyc = copy.deepcopy(bme.synthesize_hybrid_ik_fk_gait_cycle("healthy_normal"))
        cyc["frames"][30]["angles_deg"]["knee_flex_deg_r"] += 25.0
        rep = bme.audit_gait_motion_quality(cyc)
        self.assertFalse(rep["passed"])
        self.assertIn("no_joint_pop_ok", rep["failed_checks"])

    def test_fault_injection_loop_discontinuity_caught(self) -> None:
        cyc = copy.deepcopy(bme.synthesize_hybrid_ik_fk_gait_cycle("healthy_normal"))
        cyc["frames"][-1]["angles_deg"]["hip_flex_deg_r"] += 12.0
        rep = bme.audit_gait_motion_quality(cyc)
        self.assertFalse(rep["passed"])
        self.assertIn("loop_continuity_ok", rep["failed_checks"])

    def test_fault_injection_stance_foot_slip_caught(self) -> None:
        cyc = copy.deepcopy(bme.synthesize_hybrid_ik_fk_gait_cycle("healthy_normal"))
        ax, az = cyc["frames"][15]["ankle_xz_r"]
        cyc["frames"][15]["ankle_xz_r"] = (ax + 0.015, az)
        rep = bme.audit_gait_motion_quality(cyc)
        self.assertFalse(rep["passed"])
        self.assertIn("stance_foot_slip_ok", rep["failed_checks"])
        self.assertGreaterEqual(rep["metrics"]["max_stance_foot_slip_mm"], 15.0)


if __name__ == "__main__":
    unittest.main()
