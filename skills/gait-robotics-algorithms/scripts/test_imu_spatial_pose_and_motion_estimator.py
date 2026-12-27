#!/usr/bin/env python3
"""Unit tests for multi-IMU 3D spatial frame, calibration, skeleton, ZARU & VIO fusion."""
from __future__ import annotations

import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import imu_spatial_pose_and_motion_estimator as isf


def _vec_angle_deg(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    na = math.sqrt(sum(c * c for c in a))
    nb = math.sqrt(sum(c * c for c in b))
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (na * nb)))
    return math.degrees(math.acos(dot))


class TestImuSpatialPoseAndMotionEstimator(unittest.TestCase):
    def test_sensor_to_segment_calibration_static_and_pca(self) -> None:
        # Arbitrary 3D mounting rotation: body -> sensor
        q_bs = isf.quat_conj(isf.quat_from_rpy(math.radians(28.0), math.radians(-22.0), math.radians(47.0)))
        r_bs = isf.quat_to_rotmat(q_bs)
        static_acc = [isf.mat3_mul_vec(r_bs, (0.0, 0.0, isf.G_ACCEL)) for _ in range(25)]
        func_gyro = [
            isf.mat3_mul_vec(r_bs, (0.02 * math.cos(0.3 * i), 2.1 * math.sin(0.2 * i), 0.01 * math.sin(0.5 * i)))
            for i in range(60)
        ]
        hint_y = isf.mat3_mul_vec(r_bs, (0.0, 1.0, 0.0))
        cal = isf.calibrate_sensor_to_segment(static_acc, func_gyro, mediolateral_hint_b=hint_y)

        self.assertTrue(cal.valid)
        self.assertEqual(cal.calibration_mode, "STATIC_PLUS_FUNCTIONAL_PCA")
        self.assertGreater(cal.gyro_axis_confidence, 0.99)
        self.assertAlmostEqual(isf.mat3_det(cal.r_sb), 1.0, places=6)
        self.assertLess(isf.mat3_ortho_err(cal.r_sb), 1e-6)

        mapped_z = isf.mat3_mul_vec(cal.r_sb, static_acc[0])
        mapped_y = isf.mat3_mul_vec(cal.r_sb, hint_y)
        self.assertLess(_vec_angle_deg(mapped_z, (0.0, 0.0, 1.0)), 0.5)
        self.assertLess(_vec_angle_deg(mapped_y, (0.0, 1.0, 0.0)), 1.0)

    def test_world_skeleton_neutral_standing_and_com(self) -> None:
        anthro = isf.SpatialAnthropometry()
        quats = isf.make_anatomical_pose_quats()
        skel = isf.reconstruct_world_skeleton(quats, anthro=anthro, anchor_mode="DOUBLE_SUPPORT")
        self.assertTrue(skel.valid)
        expected_pelvis_z = anthro.ankle_height_m + anthro.shank_len_m + anthro.thigh_len_m
        self.assertAlmostEqual(skel.landmarks["l_foot"][2], 0.0, places=6)
        self.assertAlmostEqual(skel.landmarks["r_foot"][2], 0.0, places=6)
        self.assertAlmostEqual(skel.landmarks["l_ankle"][2], anthro.ankle_height_m, places=6)
        self.assertAlmostEqual(skel.landmarks["pelvis"][2], expected_pelvis_z, places=6)
        self.assertAlmostEqual(skel.landmarks["trunk"][2], expected_pelvis_z + anthro.trunk_len_m, places=6)
        self.assertAlmostEqual(skel.landmarks["l_hip"][1], 0.5 * anthro.pelvis_width_m, places=6)
        self.assertAlmostEqual(skel.landmarks["r_hip"][1], -0.5 * anthro.pelvis_width_m, places=6)
        # Adult CoM sits roughly 5-12 cm above pelvis height in this HAT-midpoint model
        self.assertGreater(skel.com_world[2], expected_pelvis_z - 0.05)
        self.assertLess(skel.com_world[2], expected_pelvis_z + 0.15)
        self.assertAlmostEqual(skel.double_support_closure_err_m, 0.0, places=6)

    def test_anatomical_flexion_sign_and_swing_clearance(self) -> None:
        quats = isf.make_anatomical_pose_quats(
            l_hip_flex_rad=math.radians(30.0),
            l_knee_flex_rad=math.radians(45.0),
            l_ankle_df_rad=math.radians(10.0),
        )
        skel = isf.reconstruct_world_skeleton(quats, anchor_mode="RIGHT_FOOT")
        self.assertTrue(skel.valid)
        # Hip flexion moves left knee forward (+X)
        self.assertGreater(skel.landmarks["l_knee"][0], skel.landmarks["l_hip"][0] + 0.15)
        # Combined flexion lifts swing foot well above ground
        self.assertGreater(skel.swing_foot_clearance_m, 0.04)

    def test_multi_step_straight_walk_and_90deg_turn_3d_trajectory(self) -> None:
        est = isf.MultiImuSpatialEstimator()
        dt = 0.02
        t = 0.0
        heading = 0.0
        states: set[str] = set()
        last = None

        # 3 straight steps along +X
        for s_idx in range(3):
            l_swing = (s_idx % 2 == 0)
            for k in range(25):
                frac = k / 24.0
                sw_h = -0.22 + 0.44 * frac
                sw_k = 0.45 * math.sin(math.pi * frac)
                st_h = 0.22 - 0.44 * frac
                q = (
                    isf.make_anatomical_pose_quats(l_hip_flex_rad=sw_h, l_knee_flex_rad=sw_k, r_hip_flex_rad=st_h, heading_rad=heading)
                    if l_swing
                    else isf.make_anatomical_pose_quats(l_hip_flex_rad=st_h, r_hip_flex_rad=sw_h, r_knee_flex_rad=sw_k, heading_rad=heading)
                )
                last = est.update(isf.SpatialImuSample(t, q, not l_swing, l_swing, (0.0, 0.0, 0.0)))
                states.add(last.motion_state)
                t += dt

        assert last is not None
        x_after_straight = last.pelvis_world_pos[0]
        self.assertGreater(x_after_straight, 0.6)
        self.assertIn("LEVEL_WALKING", states)

        # Turn left 90 deg and take 2 more steps along +Y
        for k in range(25):
            heading += math.radians(90.0) / 25.0
            yaw_rate = math.radians(90.0) / (25 * dt)
            q = isf.make_anatomical_pose_quats(heading_rad=heading)
            last = est.update(isf.SpatialImuSample(t, q, True, True, (0.0, 0.0, yaw_rate)))
            states.add(last.motion_state)
            t += dt

        self.assertIn("TURNING_LEFT", states)
        y_before_walk = last.pelvis_world_pos[1]
        for s_idx in range(2):
            l_swing = (s_idx % 2 == 0)
            for k in range(25):
                frac = k / 24.0
                sw_h = -0.22 + 0.44 * frac
                sw_k = 0.45 * math.sin(math.pi * frac)
                st_h = 0.22 - 0.44 * frac
                q = (
                    isf.make_anatomical_pose_quats(l_hip_flex_rad=sw_h, l_knee_flex_rad=sw_k, r_hip_flex_rad=st_h, heading_rad=heading)
                    if l_swing
                    else isf.make_anatomical_pose_quats(l_hip_flex_rad=st_h, r_hip_flex_rad=sw_h, r_knee_flex_rad=sw_k, heading_rad=heading)
                )
                last = est.update(isf.SpatialImuSample(t, q, not l_swing, l_swing, (0.0, 0.0, 0.0)))
                t += dt

        self.assertGreater(last.pelvis_world_pos[1] - y_before_walk, 0.4)
        self.assertGreater(last.cumulative_distance_m, last.net_displacement_m)

    def test_zaru_standing_yaw_bias_estimation(self) -> None:
        est = isf.MultiImuSpatialEstimator()
        q = isf.make_anatomical_pose_quats()
        bias = 0.015
        out = None
        for i in range(120):
            out = est.update(isf.SpatialImuSample(i * 0.02, q, True, True, (0.0, 0.0, bias)))
        assert out is not None
        self.assertAlmostEqual(out.yaw_bias_rad_s, bias, delta=0.002)
        self.assertAlmostEqual(out.pelvis_yaw_rate_rad_s, 0.0, delta=0.003)

    def test_layer1_vio_fusion_and_outlier_stale_rejection(self) -> None:
        est = isf.MultiImuSpatialEstimator()
        q = isf.make_anatomical_pose_quats()
        s0 = est.update(isf.SpatialImuSample(0.0, q, True, True))
        base_pos = s0.pelvis_world_pos

        # Stale rejected
        s_stale = est.update(
            isf.SpatialImuSample(0.02, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 0.2, 0.0, base_pos[2]), 0.0, age_ms=250.0, confidence=0.95))
        )
        self.assertEqual(s_stale.vio_gate_status, "STALE_DROPOUT")
        self.assertAlmostEqual(s_stale.pelvis_world_pos[0], base_pos[0], places=6)

        # Low confidence rejected
        s_low = est.update(
            isf.SpatialImuSample(0.04, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 0.2, 0.0, base_pos[2]), 0.0, age_ms=30.0, confidence=0.40))
        )
        self.assertEqual(s_low.vio_gate_status, "LOW_CONFIDENCE")
        self.assertAlmostEqual(s_low.pelvis_world_pos[0], base_pos[0], places=6)

        # Outlier (+3.0 m jump) rejected
        s_out = est.update(
            isf.SpatialImuSample(0.06, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 3.0, 0.0, base_pos[2]), 0.0, age_ms=30.0, confidence=0.95))
        )
        self.assertEqual(s_out.vio_gate_status, "REJECTED_OUTLIER")
        self.assertAlmostEqual(s_out.pelvis_world_pos[0], base_pos[0], places=6)

        # Valid bounded update accepted (alpha=0.25 -> +0.10 m)
        s_ok = est.update(
            isf.SpatialImuSample(0.08, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 0.40, 0.0, base_pos[2]), 0.10, age_ms=30.0, confidence=0.95))
        )
        self.assertEqual(s_ok.vio_gate_status, "ACCEPTED")
        self.assertEqual(s_ok.drift_mode, "IMU_VIO_FUSED")
        self.assertAlmostEqual(s_ok.pelvis_world_pos[0], base_pos[0] + 0.10, places=5)
        self.assertAlmostEqual(s_ok.body_heading_rad, 0.025, places=5)

    def test_sit_to_stand_and_fall_risk_classification(self) -> None:
        self.assertEqual(
            isf.classify_patient_spatial_motion(True, 0.1, 0.0, (0.0, 0.0, 0.35), 0.0, 0.0, 0.0, 0.05, 0.0, "DOUBLE_SUPPORT"),
            "SIT_TO_STAND",
        )
        self.assertEqual(
            isf.classify_patient_spatial_motion(True, 0.72, 0.0, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.05, 0.0, "DOUBLE_SUPPORT"),
            "FALL_RISK_FORWARD",
        )
        self.assertEqual(
            isf.classify_patient_spatial_motion(True, 0.0, 0.55, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.05, 0.0, "DOUBLE_SUPPORT"),
            "FALL_RISK_LATERAL",
        )

    def test_nan_and_corrupt_quaternion_failsafe(self) -> None:
        est = isf.MultiImuSpatialEstimator()
        good = est.update(isf.SpatialImuSample(0.0, isf.make_anatomical_pose_quats(), True, True))
        self.assertTrue(good.valid)

        bad_nan = isf.make_anatomical_pose_quats()
        bad_nan = isf.SegmentQuaternions(
            pelvis=(float("nan"), 0.0, 0.0, 0.0),
            l_thigh=bad_nan.l_thigh,
            l_shank=bad_nan.l_shank,
            l_foot=bad_nan.l_foot,
            r_thigh=bad_nan.r_thigh,
            r_shank=bad_nan.r_shank,
            r_foot=bad_nan.r_foot,
            trunk=bad_nan.trunk,
        )
        f1 = est.update(isf.SpatialImuSample(0.02, bad_nan, True, True))
        self.assertFalse(f1.valid)
        self.assertEqual(f1.motion_state, "FAULT_INVALID_IMU")

        bad_zero = isf.SegmentQuaternions(
            pelvis=(0.0, 0.0, 0.0, 0.0),
            l_thigh=bad_nan.l_thigh,
            l_shank=bad_nan.l_shank,
            l_foot=bad_nan.l_foot,
            r_thigh=bad_nan.r_thigh,
            r_shank=bad_nan.r_shank,
            r_foot=bad_nan.r_foot,
            trunk=bad_nan.trunk,
        )
        f2 = est.update(isf.SpatialImuSample(0.04, bad_zero, True, True))
        self.assertFalse(f2.valid)
        self.assertEqual(f2.motion_state, "FAULT_INVALID_IMU")

        # Internal state remains clean after faults
        rec = est.update(isf.SpatialImuSample(0.06, isf.make_anatomical_pose_quats(), True, True))
        self.assertTrue(rec.valid)
        self.assertAlmostEqual(rec.pelvis_world_pos[2], good.pelvis_world_pos[2], places=6)

    def test_cli_demo_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = pathlib.Path(td)
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "imu_spatial_pose_and_motion_estimator.py"), "--demo", "--out-dir", str(out_dir)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("STATIC_PLUS_FUNCTIONAL_PCA", proc.stdout)
            summary = json.loads((out_dir / "imu_spatial_frame_summary.json").read_text(encoding="utf-8"))
            self.assertTrue(summary["calibration_valid"])
            self.assertEqual(summary["vio_accepted_count"], 1)
            self.assertEqual(summary["vio_rejected_count"], 1)
            self.assertTrue((out_dir / "imu_spatial_frame_estimator.h").exists())
            self.assertTrue((out_dir / "imu_spatial_frame_estimator.hpp").exists())

    def test_c99_and_cpp20_compile_and_parity(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        cxx = shutil.which("clang++") or shutil.which("g++")
        if not cc or not cxx:
            self.skipTest("C/C++ compiler not available")

        # Python reference values
        q_flex = isf.make_anatomical_pose_quats(
            l_hip_flex_rad=math.radians(30.0),
            l_knee_flex_rad=math.radians(45.0),
            l_ankle_df_rad=math.radians(10.0),
        )
        py_flex = isf.reconstruct_world_skeleton(q_flex, anchor_mode="RIGHT_FOOT")

        with tempfile.TemporaryDirectory() as td:
            out_dir = pathlib.Path(td)
            isf.export_firmware_headers(out_dir)

            c_src = out_dir / "parity.c"
            c_bin = out_dir / "parity_c"
            c_src.write_text(
                f"""
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "imu_spatial_frame_estimator.h"

static void run_checks(void) {{
    isf_estimator_t est;
    isf_init(&est, isf_default_anthro(), isf_default_cfg());

    isf_sample_t s0;
    s0.t_s = 0.0f;
    s0.quats.pelvis = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.trunk  = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.l_thigh = (isf_quat_t){{{q_flex.l_thigh[0]:.8f}f, {q_flex.l_thigh[1]:.8f}f, {q_flex.l_thigh[2]:.8f}f, {q_flex.l_thigh[3]:.8f}f}};
    s0.quats.l_shank = (isf_quat_t){{{q_flex.l_shank[0]:.8f}f, {q_flex.l_shank[1]:.8f}f, {q_flex.l_shank[2]:.8f}f, {q_flex.l_shank[3]:.8f}f}};
    s0.quats.l_foot  = (isf_quat_t){{{q_flex.l_foot[0]:.8f}f, {q_flex.l_foot[1]:.8f}f, {q_flex.l_foot[2]:.8f}f, {q_flex.l_foot[3]:.8f}f}};
    s0.quats.r_thigh = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.r_shank = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.r_foot  = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.has_trunk = true;
    s0.left_in_stance = false;
    s0.right_in_stance = true;
    s0.pelvis_gyro_rad_s = (isf_vec3_t){{0.0f, 0.0f, 0.0f}};
    s0.floor_z_m = 0.0f;
    s0.ext_pose.present = false;
    s0.ext_pose.pos_world_m = (isf_vec3_t){{0.0f, 0.0f, 0.0f}};
    s0.ext_pose.yaw_rad = 0.0f;
    s0.ext_pose.age_ms = 0.0f;
    s0.ext_pose.confidence = 0.0f;

    isf_output_t o0 = isf_update(&est, &s0);
    assert(o0.valid);
    assert(fabsf(o0.skeleton.swing_foot_clearance_m - {py_flex.swing_foot_clearance_m:.8f}f) < 1e-4f);
    assert(fabsf(o0.skeleton.com.z - {py_flex.com_world[2]:.8f}f) < 1e-4f);

    /* VIO outlier gate */
    s0.t_s = 0.02f;
    s0.ext_pose.present = true;
    s0.ext_pose.pos_world_m = (isf_vec3_t){{5.0f, 0.0f, 0.9f}};
    s0.ext_pose.age_ms = 20.0f;
    s0.ext_pose.confidence = 0.95f;
    isf_output_t o1 = isf_update(&est, &s0);
    assert(o1.vio_status == ISF_VIO_REJECTED_OUTLIER);

    /* NaN fail-safe */
    s0.t_s = 0.04f;
    s0.quats.pelvis.w = NAN;
    isf_output_t o2 = isf_update(&est, &s0);
    assert(!o2.valid);
    assert(o2.motion_state == ISF_MOTION_FAULT_INVALID_IMU);
    printf("C99_PARITY_OK\\n");
}}

int main(void) {{
    run_checks();
    return 0;
}}
""",
                encoding="utf-8",
            )
            subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_src), "-lm", "-o", str(c_bin)], check=True)
            c_res = subprocess.run([str(c_bin)], capture_output=True, text=True, check=True)
            self.assertIn("C99_PARITY_OK", c_res.stdout)

            cpp_src = out_dir / "parity.cpp"
            cpp_bin = out_dir / "parity_cpp"
            cpp_src.write_text(
                f"""
#include <cassert>
#include <cmath>
#include <cstdio>
#include "imu_spatial_frame_estimator.hpp"

int main() {{
    gait_robotics::MultiImuSpatialFrameEstimator est;
    isf_sample_t s{{}};
    s.t_s = 0.0f;
    s.quats.pelvis = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.trunk  = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.l_thigh = {{{q_flex.l_thigh[0]:.8f}f, {q_flex.l_thigh[1]:.8f}f, {q_flex.l_thigh[2]:.8f}f, {q_flex.l_thigh[3]:.8f}f}};
    s.quats.l_shank = {{{q_flex.l_shank[0]:.8f}f, {q_flex.l_shank[1]:.8f}f, {q_flex.l_shank[2]:.8f}f, {q_flex.l_shank[3]:.8f}f}};
    s.quats.l_foot  = {{{q_flex.l_foot[0]:.8f}f, {q_flex.l_foot[1]:.8f}f, {q_flex.l_foot[2]:.8f}f, {q_flex.l_foot[3]:.8f}f}};
    s.quats.r_thigh = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.r_shank = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.r_foot  = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.has_trunk = true;
    s.left_in_stance = false;
    s.right_in_stance = true;

    const auto out = est.update(s);
    assert(out.valid);
    assert(std::fabs(out.skeleton.swing_foot_clearance_m - {py_flex.swing_foot_clearance_m:.8f}f) < 1e-4f);
    assert(std::fabs(out.skeleton.l_knee.x - {py_flex.landmarks["l_knee"][0]:.8f}f) < 1e-4f);
    std::printf("CPP20_PARITY_OK\\n");
    return 0;
}}
""",
                encoding="utf-8",
            )
            subprocess.run([cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_src), "-lm", "-o", str(cpp_bin)], check=True)
            cpp_res = subprocess.run([str(cpp_bin)], capture_output=True, text=True, check=True)
            self.assertIn("CPP20_PARITY_OK", cpp_res.stdout)


if __name__ == "__main__":
    unittest.main()
