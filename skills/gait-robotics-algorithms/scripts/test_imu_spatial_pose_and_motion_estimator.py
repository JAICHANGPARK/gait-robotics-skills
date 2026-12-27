#!/usr/bin/env python3
"""Unit tests for multi-IMU 3D spatial frame, SO(3) math, Markley mean, MTC, hull MoS & VIO fusion."""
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

        mapped_z = isf.apply_sensor_to_segment_vec(static_acc[0], cal.r_sb)
        mapped_y = isf.apply_sensor_to_segment_vec(hint_y, cal.r_sb)
        self.assertLess(_vec_angle_deg(mapped_z, (0.0, 0.0, 1.0)), 0.5)
        self.assertLess(_vec_angle_deg(mapped_y, (0.0, 1.0, 0.0)), 1.0)

    def test_s2s_orientation_transform_exact_3d_arbitrary_mount(self) -> None:
        q_sb = isf.quat_from_rpy(math.radians(33.0), math.radians(-41.0), math.radians(118.0))
        q_wb_true = isf.quat_from_rpy(math.radians(-14.0), math.radians(27.0), math.radians(-73.0))
        # Since v_W = R_WS v_S = R_WB R_SB v_S, raw sensor orientation is q_WS = q_WB (*) q_SB
        q_ws_raw = isf.quat_mul(q_wb_true, q_sb)
        q_wb_rec = isf.apply_sensor_to_segment_orientation(q_ws_raw, q_sb)
        self.assertLess(isf._quat_geodesic_deg(q_wb_true, q_wb_rec), 1e-5)

    def test_markley_quaternion_average_order_and_sign_invariance(self) -> None:
        q1 = isf.quat_from_rpy(math.radians(2.0), math.radians(-18.0), math.radians(10.0))
        q2 = isf.quat_from_rpy(math.radians(-1.0), math.radians(-20.0), math.radians(11.0))
        q3 = isf.quat_from_rpy(math.radians(0.5), math.radians(-19.5), math.radians(9.5))
        r_a = isf.fuse_redundant_imu_cluster([q1, q2, q3], max_outlier_deg=10.0)
        # Reorder and flip antipodal signs
        neg_q2 = (-q2[0], -q2[1], -q2[2], -q2[3])
        neg_q3 = (-q3[0], -q3[1], -q3[2], -q3[3])
        r_b = isf.fuse_redundant_imu_cluster([neg_q3, q1, neg_q2], max_outlier_deg=10.0)
        self.assertTrue(r_a.valid and r_b.valid)
        self.assertEqual(r_a.inlier_count, 3)
        self.assertEqual(r_b.inlier_count, 3)
        self.assertLess(isf._quat_geodesic_deg(r_a.quat, r_b.quat), 1e-8)

    def test_world_skeleton_neutral_standing_and_com(self) -> None:
        anthro = isf.SpatialAnthropometry()
        quats = isf.make_anatomical_pose_quats()
        skel = isf.reconstruct_world_skeleton(quats, anthro=anthro, anchor_mode="DOUBLE_SUPPORT")
        self.assertTrue(skel.valid)
        expected_pelvis_z = anthro.ankle_height_m + anthro.shank_len_m + anthro.thigh_len_m
        for key in ("l_foot", "l_heel", "l_toe", "r_foot", "r_heel", "r_toe"):
            self.assertAlmostEqual(skel.landmarks[key][2], 0.0, places=6)
        self.assertAlmostEqual(skel.landmarks["l_heel"][0], -0.25 * anthro.foot_len_m, places=6)
        self.assertAlmostEqual(skel.landmarks["l_toe"][0], 0.75 * anthro.foot_len_m, places=6)
        self.assertAlmostEqual(skel.landmarks["l_ankle"][2], anthro.ankle_height_m, places=6)
        self.assertAlmostEqual(skel.landmarks["pelvis"][2], expected_pelvis_z, places=6)
        self.assertAlmostEqual(skel.landmarks["trunk"][2], expected_pelvis_z + anthro.trunk_len_m, places=6)
        self.assertAlmostEqual(skel.landmarks["l_hip"][1], 0.5 * anthro.pelvis_width_m, places=6)
        self.assertAlmostEqual(skel.landmarks["r_hip"][1], -0.5 * anthro.pelvis_width_m, places=6)
        self.assertGreater(skel.com_world[2], expected_pelvis_z - 0.05)
        self.assertLess(skel.com_world[2], expected_pelvis_z + 0.15)
        self.assertAlmostEqual(skel.double_support_closure_err_m, 0.0, places=6)

    def test_so3_joint_angle_roundtrip_and_foot_drop_mtc(self) -> None:
        args = dict(
            pelvis_rpy=(math.radians(-6.0), math.radians(11.0), math.radians(24.0)),
            l_hip_flex_rad=math.radians(32.0),
            l_hip_abd_rad=math.radians(9.0),
            l_knee_flex_rad=math.radians(48.0),
            l_ankle_df_rad=math.radians(-25.0),  # Plantarflexed foot-drop
            l_ankle_inv_rad=math.radians(7.0),
            r_hip_flex_rad=math.radians(-8.0),
            r_hip_abd_rad=math.radians(5.0),
            r_knee_flex_rad=math.radians(12.0),
            r_ankle_df_rad=math.radians(6.0),
            r_ankle_inv_rad=math.radians(-4.0),
            heading_rad=math.radians(35.0),
        )
        quats = isf.make_anatomical_pose_quats(**args)
        rec = isf.extract_anatomical_joint_angles(quats)
        for key in (
            "l_hip_flex_rad", "l_hip_abd_rad", "l_knee_flex_rad", "l_ankle_df_rad", "l_ankle_inv_rad",
            "r_hip_flex_rad", "r_hip_abd_rad", "r_knee_flex_rad", "r_ankle_df_rad", "r_ankle_inv_rad",
        ):
            self.assertAlmostEqual(rec[key], args[key], places=6)

        # Foot drop MUST pull toe tip downward relative to ankle-floor projection
        q_drop = isf.make_anatomical_pose_quats(
            l_hip_flex_rad=math.radians(20.0),
            l_knee_flex_rad=math.radians(25.0),
            l_ankle_df_rad=math.radians(-30.0),
        )
        sk_drop = isf.reconstruct_world_skeleton(q_drop, anchor_mode="RIGHT_FOOT")
        self.assertLess(sk_drop.landmarks["l_toe"][2], sk_drop.landmarks["l_foot"][2] - 0.04)
        self.assertAlmostEqual(sk_drop.swing_foot_clearance_m, min(
            sk_drop.landmarks["l_heel"][2], sk_drop.landmarks["l_toe"][2], sk_drop.landmarks["l_foot"][2]
        ), places=6)

    def test_anatomical_flexion_sign_and_swing_clearance(self) -> None:
        quats = isf.make_anatomical_pose_quats(
            l_hip_flex_rad=math.radians(30.0),
            l_knee_flex_rad=math.radians(45.0),
            l_ankle_df_rad=math.radians(10.0),
        )
        skel = isf.reconstruct_world_skeleton(quats, anchor_mode="RIGHT_FOOT")
        self.assertTrue(skel.valid)
        self.assertGreater(skel.landmarks["l_knee"][0], skel.landmarks["l_hip"][0] + 0.15)
        self.assertGreater(skel.swing_foot_clearance_m, 0.04)

    def test_tilted_world_yaw_rate_and_sampling_rate_invariance(self) -> None:
        # Pelvis tilted 25 deg pitch, -10 deg roll while rotating purely around world +Z at 0.80 rad/s
        q_tilt = isf.make_anatomical_pose_quats(pelvis_rpy=(math.radians(-10.0), math.radians(25.0), 0.0))
        omega_world_true = (0.0, 0.0, 0.80)
        omega_body = isf.quat_rotate_vec(isf.quat_conj(q_tilt.pelvis), omega_world_true)
        # Confirm naive body gyro z differs significantly from world yaw rate
        self.assertGreater(abs(omega_body[2] - 0.80), 0.07)

        est = isf.MultiImuSpatialEstimator()
        out = est.update(isf.SpatialImuSample(0.0, q_tilt, True, True, pelvis_gyro_rad_s=omega_body))
        self.assertAlmostEqual(out.pelvis_yaw_rate_rad_s, 0.80, delta=1e-4)

        # Sampling-rate invariance: 10 s at 50 Hz vs 1000 Hz
        def _run_rate(dt: float) -> float:
            e = isf.MultiImuSpatialEstimator()
            q = isf.make_anatomical_pose_quats()
            steps = int(round(10.0 / dt))
            res = None
            for i in range(steps + 1):
                # Non-stationary walking (single stance) so uncertainty propagates
                res = e.update(isf.SpatialImuSample(i * dt, q, True, False, (0.0, 0.0, 0.1)))
            assert res is not None
            return res.yaw_uncertainty_rad

        u_50 = _run_rate(0.02)
        u_1000 = _run_rate(0.001)
        self.assertAlmostEqual(u_50, u_1000, places=6)

    def test_convex_hull_mos_exact_inside_and_outside_support(self) -> None:
        # Build a skewed double-support hull where naive axis-aligned bbox disagrees
        hull = isf._convex_hull_2d([(0.0, 0.0), (0.5, 0.0), (0.5, 0.15), (0.0, 0.15), (0.25, 0.45)])
        # Inside centroid
        self.assertGreater(isf.signed_dist_to_convex_polygon((0.25, 0.15), hull), 0.05)
        # Outside diagonal edge (0.05, 0.40) even though inside [0, 0.5] x [0, 0.45] bbox!
        self.assertLess(isf.signed_dist_to_convex_polygon((0.05, 0.40), hull), -0.05)

        est = isf.MultiImuSpatialEstimator()
        out = est.update(isf.SpatialImuSample(0.0, isf.make_anatomical_pose_quats(), True, True))
        self.assertGreater(out.mos_polygon_m, 0.04)

    def test_multi_step_straight_walk_and_90deg_turn_3d_trajectory(self) -> None:
        est = isf.MultiImuSpatialEstimator()
        dt = 0.02
        t = 0.0
        heading = 0.0
        states: set[str] = set()
        last = None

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
        self.assertGreater(last.pelvis_world_pos[0], 0.6)
        self.assertIn("LEVEL_WALKING", states)

        for _ in range(25):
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

        s_stale = est.update(
            isf.SpatialImuSample(0.02, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 0.2, 0.0, base_pos[2]), 0.0, age_ms=250.0, confidence=0.95))
        )
        self.assertEqual(s_stale.vio_gate_status, "STALE_DROPOUT")
        self.assertAlmostEqual(s_stale.pelvis_world_pos[0], base_pos[0], places=6)

        s_low = est.update(
            isf.SpatialImuSample(0.04, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 0.2, 0.0, base_pos[2]), 0.0, age_ms=30.0, confidence=0.40))
        )
        self.assertEqual(s_low.vio_gate_status, "LOW_CONFIDENCE")
        self.assertAlmostEqual(s_low.pelvis_world_pos[0], base_pos[0], places=6)

        s_out = est.update(
            isf.SpatialImuSample(0.06, q, True, True, external_pose=isf.ExternalPoseUpdate((base_pos[0] + 3.0, 0.0, base_pos[2]), 0.0, age_ms=30.0, confidence=0.95))
        )
        self.assertEqual(s_out.vio_gate_status, "REJECTED_OUTLIER")
        self.assertAlmostEqual(s_out.pelvis_world_pos[0], base_pos[0], places=6)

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

        base = isf.make_anatomical_pose_quats()
        bad_nan = isf.SegmentQuaternions((float("nan"), 0.0, 0.0, 0.0), base.l_thigh, base.l_shank, base.l_foot, base.r_thigh, base.r_shank, base.r_foot, base.trunk)
        f1 = est.update(isf.SpatialImuSample(0.02, bad_nan, True, True))
        self.assertFalse(f1.valid)
        self.assertEqual(f1.motion_state, "FAULT_INVALID_IMU")

        bad_zero = isf.SegmentQuaternions((0.0, 0.0, 0.0, 0.0), base.l_thigh, base.l_shank, base.l_foot, base.r_thigh, base.r_shank, base.r_foot, base.trunk)
        f2 = est.update(isf.SpatialImuSample(0.04, bad_zero, True, True))
        self.assertFalse(f2.valid)
        self.assertEqual(f2.motion_state, "FAULT_INVALID_IMU")

        rec = est.update(isf.SpatialImuSample(0.06, isf.make_anatomical_pose_quats(), True, True))
        self.assertTrue(rec.valid)
        self.assertAlmostEqual(rec.pelvis_world_pos[2], good.pelvis_world_pos[2], places=6)

    def test_exo_7imu_logical_preset_matches_hardware(self) -> None:
        self.assertEqual(isf.HARDWARE_IMU_PRESETS["EXO_7IMU_LOGICAL"]["physical_imu_count"], 7)
        q_ref = isf.make_anatomical_pose_quats(l_hip_flex_rad=0.3, r_knee_flex_rad=0.2)
        q7 = isf.build_quats_from_exo_7imu(q_ref.pelvis, q_ref.l_thigh, q_ref.r_thigh, q_ref.l_shank, q_ref.r_shank, q_ref.l_foot, q_ref.r_foot)
        self.assertIsNone(q7.trunk)
        sk = isf.reconstruct_world_skeleton(q7)
        self.assertTrue(sk.valid and sk.trunk_fallback_used)

    def test_exo_15imu_redundant_cluster_rejects_faulty_jointring(self) -> None:
        self.assertEqual(isf.HARDWARE_IMU_PRESETS["EXO_15IMU_REDUNDANT"]["physical_imu_count"], 15)
        q_good = isf.quat_from_rpy(0.0, math.radians(-20.0), 0.0)
        q_good_2 = isf.quat_from_rpy(0.0, math.radians(-21.0), 0.0)
        q_bad = isf.quat_from_rpy(0.0, math.radians(15.0), 0.0)
        q_foot_flex = isf.quat_from_rpy(0.0, math.radians(-30.0), 0.0)  # Distal foot flexed 30° from shank!
        q15, diag = isf.build_quats_from_exo_15imu(
            (1.0, 0.0, 0.0, 0.0),
            [q_good, q_good_2, q_bad],
            [(1.0, 0.0, 0.0, 0.0)] * 3,
            (1.0, 0.0, 0.0, 0.0),
            (1.0, 0.0, 0.0, 0.0),
            [(1.0, 0.0, 0.0, 0.0)] * 2,
            [(1.0, 0.0, 0.0, 0.0)] * 2,
            q_foot_flex,
            (1.0, 0.0, 0.0, 0.0),
        )
        self.assertEqual(diag["l_hip_cluster"]["inlier_count"], 2)
        self.assertEqual(diag["l_hip_cluster"]["outlier_count"], 1)
        self.assertEqual(diag["total_outliers_rejected"], 1)
        _, fused_pitch, _ = isf.quat_to_rpy(q15.l_thigh)
        self.assertAlmostEqual(math.degrees(fused_pitch), -20.5, delta=0.5)
        # Verify FootGRF-4L stayed separate from shank (NO cross-joint fusion!)
        self.assertAlmostEqual(diag["l_ankle_foot_rel_angle_deg"], 30.0, delta=0.2)
        self.assertLess(isf._quat_geodesic_deg(q15.l_foot, q_foot_flex), 1e-5)

    def test_gaitlite_1imu_2enc_preset_reconstructs_thighs(self) -> None:
        self.assertEqual(isf.HARDWARE_IMU_PRESETS["GAITLITE_1IMU_2ENC"]["physical_imu_count"], 1)
        waist_q = isf.quat_from_rpy(0.0, math.radians(5.0), math.radians(20.0))
        q_gl = isf.build_quats_from_gaitlite_1imu_2enc(waist_q, math.radians(35.0), 0.0, assumed_knee_coupling=0.8)
        self.assertIsNone(q_gl.trunk)
        sk = isf.reconstruct_world_skeleton(q_gl, anchor_mode="RIGHT_FOOT")
        self.assertTrue(sk.valid and sk.trunk_fallback_used)
        self.assertGreater(sk.swing_foot_clearance_m, 0.04)

    def test_bmm350_mag_disturbance_and_motor_emi_gating(self) -> None:
        dip = math.radians(54.0)
        m_clean = (50.0 * math.cos(dip), 0.0, -50.0 * math.sin(dip))
        q_lvl = (1.0, 0.0, 0.0, 0.0)
        r_ok = isf.gate_bmm350_magnetometer_heading(m_clean, q_lvl, motor_current_a=4.0)
        self.assertTrue(r_ok.valid)
        self.assertEqual(r_ok.status, "ACCEPTED")
        self.assertAlmostEqual(r_ok.heading_rad, 0.0, places=4)

        self.assertEqual(isf.gate_bmm350_magnetometer_heading(m_clean, q_lvl, motor_current_a=24.0).status, "REJECTED_MOTOR_EMI")
        self.assertEqual(isf.gate_bmm350_magnetometer_heading((90.0 * math.cos(dip), 0.0, -90.0 * math.sin(dip)), q_lvl).status, "REJECTED_NORM_DISTURBANCE")
        dip_bad = math.radians(20.0)
        self.assertEqual(isf.gate_bmm350_magnetometer_heading((50.0 * math.cos(dip_bad), 0.0, -50.0 * math.sin(dip_bad)), q_lvl).status, "REJECTED_DIP_DISTURBANCE")

        est = isf.MultiImuSpatialEstimator()
        est.update(isf.SpatialImuSample(0.0, isf.make_anatomical_pose_quats(), True, True))
        s_mag_ok = est.update(isf.SpatialImuSample(0.02, isf.make_anatomical_pose_quats(heading_rad=0.10), True, True, bmm350_mag_ut=m_clean, motor_current_a=2.0))
        self.assertEqual(s_mag_ok.mag_gate_status, "ACCEPTED")
        self.assertEqual(s_mag_ok.drift_mode, "IMU_MAG_9AXIS_FUSED")
        s_mag_emi = est.update(isf.SpatialImuSample(0.04, isf.make_anatomical_pose_quats(heading_rad=0.10), True, True, bmm350_mag_ut=m_clean, motor_current_a=20.0))
        self.assertEqual(s_mag_emi.mag_gate_status, "REJECTED_MOTOR_EMI")

    def test_bmm350_tilted_3d_heading_and_declination_exact(self) -> None:
        north_az = math.radians(30.0)
        dip = math.radians(54.0)
        # True magnetic vector in world frame
        m_world = (
            50.0 * math.cos(dip) * math.cos(north_az),
            50.0 * math.cos(dip) * math.sin(north_az),
            -50.0 * math.sin(dip),
        )
        yaw_true = math.radians(65.0)
        q_pelvis = isf.quat_from_rpy(math.radians(18.0), math.radians(-24.0), yaw_true)
        # Measure in tilted body frame
        m_body = isf.quat_rotate_vec(isf.quat_conj(q_pelvis), m_world)
        res = isf.gate_bmm350_magnetometer_heading(m_body, q_pelvis, mag_world_north_yaw_rad=north_az)
        self.assertTrue(res.valid)
        self.assertAlmostEqual(math.degrees(res.heading_rad), 65.0, delta=1e-3)
        self.assertAlmostEqual(res.dip_deg, 54.0, delta=1e-3)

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

        q_drop = isf.make_anatomical_pose_quats(
            l_hip_flex_rad=math.radians(20.0),
            l_knee_flex_rad=math.radians(25.0),
            l_ankle_df_rad=math.radians(-30.0),
        )
        py_drop = isf.reconstruct_world_skeleton(q_drop, anchor_mode="RIGHT_FOOT")

        north_az = math.radians(30.0)
        dip = math.radians(54.0)
        m_world = (50.0 * math.cos(dip) * math.cos(north_az), 50.0 * math.cos(dip) * math.sin(north_az), -50.0 * math.sin(dip))
        q_tilted = isf.quat_from_rpy(math.radians(18.0), math.radians(-24.0), math.radians(65.0))
        m_body = isf.quat_rotate_vec(isf.quat_conj(q_tilted), m_world)
        omega_body = isf.quat_rotate_vec(isf.quat_conj(q_tilted), (0.0, 0.0, 0.80))

        q_sb = isf.quat_from_rpy(math.radians(33.0), math.radians(-41.0), math.radians(118.0))
        q_ws_raw = isf.quat_mul(q_tilted, q_sb)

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

int main(void) {{
    isf_estimator_t est;
    isf_init(&est, isf_default_anthro(), isf_default_cfg());

    isf_sample_t s0;
    s0.t_s = 0.0f;
    s0.quats.pelvis  = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.trunk   = (isf_quat_t){{1.0f, 0.0f, 0.0f, 0.0f}};
    s0.quats.l_thigh = (isf_quat_t){{{q_drop.l_thigh[0]:.8f}f, {q_drop.l_thigh[1]:.8f}f, {q_drop.l_thigh[2]:.8f}f, {q_drop.l_thigh[3]:.8f}f}};
    s0.quats.l_shank = (isf_quat_t){{{q_drop.l_shank[0]:.8f}f, {q_drop.l_shank[1]:.8f}f, {q_drop.l_shank[2]:.8f}f, {q_drop.l_shank[3]:.8f}f}};
    s0.quats.l_foot  = (isf_quat_t){{{q_drop.l_foot[0]:.8f}f, {q_drop.l_foot[1]:.8f}f, {q_drop.l_foot[2]:.8f}f, {q_drop.l_foot[3]:.8f}f}};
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
    assert(fabsf(o0.skeleton.l_toe.z - {py_drop.landmarks["l_toe"][2]:.8f}f) < 1e-4f);
    assert(fabsf(o0.skeleton.swing_foot_clearance_m - {py_drop.swing_foot_clearance_m:.8f}f) < 1e-4f);

    /* Tilted world yaw rate */
    isf_estimator_t est_t;
    isf_init(&est_t, isf_default_anthro(), isf_default_cfg());
    isf_sample_t st = s0;
    st.quats.pelvis = (isf_quat_t){{{q_tilted[0]:.8f}f, {q_tilted[1]:.8f}f, {q_tilted[2]:.8f}f, {q_tilted[3]:.8f}f}};
    st.pelvis_gyro_rad_s = (isf_vec3_t){{{omega_body[0]:.8f}f, {omega_body[1]:.8f}f, {omega_body[2]:.8f}f}};
    isf_output_t ot = isf_update(&est_t, &st);
    assert(fabsf(ot.pelvis_yaw_rate_rad_s - 0.80f) < 1e-3f);

    /* Exact S2S orientation recovery */
    isf_quat_t q_ws = {{{q_ws_raw[0]:.8f}f, {q_ws_raw[1]:.8f}f, {q_ws_raw[2]:.8f}f, {q_ws_raw[3]:.8f}f}};
    isf_quat_t q_sb = {{{q_sb[0]:.8f}f, {q_sb[1]:.8f}f, {q_sb[2]:.8f}f, {q_sb[3]:.8f}f}};
    isf_quat_t q_rec = isf_apply_s2s_quat(q_ws, q_sb);
    assert(isf_qgeo_deg(q_rec, st.quats.pelvis) < 1e-3f);

    /* Markley 3-IMU outlier vote */
    isf_quat_t qg = {{1.0f, 0.0f, 0.0f, 0.0f}};
    isf_quat_t qb = {{0.9396926f, 0.0f, 0.3420201f, 0.0f}};
    isf_cluster_result_t cr = isf_fuse_3imu_cluster(qg, (isf_quat_t){{-1.0f, 0.0f, 0.0f, 0.0f}}, qb, 8.0f);
    assert(cr.valid && cr.inlier_count == 2 && cr.outlier_count == 1);

    /* Tilted BMM350 + declination */
    isf_vec3_t mb = {{{m_body[0]:.8f}f, {m_body[1]:.8f}f, {m_body[2]:.8f}f}};
    isf_mag_gate_result_t mok = isf_gate_bmm350_mag(mb, st.quats.pelvis, 50.0f, 54.0f, 0.20f, 12.0f, 3.0f, 15.0f, {north_az:.8f}f);
    assert(mok.valid && fabsf(mok.heading_rad - {math.radians(65.0):.8f}f) < 1e-3f);
    isf_mag_gate_result_t memi = isf_gate_bmm350_mag(mb, st.quats.pelvis, 50.0f, 54.0f, 0.20f, 12.0f, 25.0f, 15.0f, {north_az:.8f}f);
    assert(!memi.valid && memi.status == ISF_MAG_REJECTED_MOTOR_EMI);

    /* NaN fail-safe */
    s0.t_s = 0.02f;
    s0.quats.pelvis.w = NAN;
    isf_output_t o2 = isf_update(&est, &s0);
    assert(!o2.valid && o2.motion_state == ISF_MOTION_FAULT_INVALID_IMU);
    printf("C99_PARITY_OK\\n");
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
    s.quats.l_thigh = {{{q_drop.l_thigh[0]:.8f}f, {q_drop.l_thigh[1]:.8f}f, {q_drop.l_thigh[2]:.8f}f, {q_drop.l_thigh[3]:.8f}f}};
    s.quats.l_shank = {{{q_drop.l_shank[0]:.8f}f, {q_drop.l_shank[1]:.8f}f, {q_drop.l_shank[2]:.8f}f, {q_drop.l_shank[3]:.8f}f}};
    s.quats.l_foot  = {{{q_drop.l_foot[0]:.8f}f, {q_drop.l_foot[1]:.8f}f, {q_drop.l_foot[2]:.8f}f, {q_drop.l_foot[3]:.8f}f}};
    s.quats.r_thigh = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.r_shank = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.r_foot  = {{1.0f, 0.0f, 0.0f, 0.0f}};
    s.quats.has_trunk = true;
    s.left_in_stance = false;
    s.right_in_stance = true;

    const auto out = est.update(s);
    assert(out.valid);
    assert(std::fabs(out.skeleton.l_toe.z - {py_drop.landmarks["l_toe"][2]:.8f}f) < 1e-4f);
    assert(std::fabs(out.skeleton.swing_foot_clearance_m - {py_drop.swing_foot_clearance_m:.8f}f) < 1e-4f);

    const isf_quat_t q_tilted{{{q_tilted[0]:.8f}f, {q_tilted[1]:.8f}f, {q_tilted[2]:.8f}f, {q_tilted[3]:.8f}f}};
    const isf_vec3_t mb{{{m_body[0]:.8f}f, {m_body[1]:.8f}f, {m_body[2]:.8f}f}};
    const auto mok = gait_robotics::MultiImuSpatialFrameEstimator::gate_bmm350_mag(mb, q_tilted, 50.0f, 54.0f, 0.20f, 12.0f, 2.0f, 15.0f, {north_az:.8f}f);
    assert(mok.valid && std::fabs(mok.heading_rad - {math.radians(65.0):.8f}f) < 1e-3f);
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
