#!/usr/bin/env python3
"""Multi-IMU 3D Spatial Frame, Sensor-to-Segment Calibration, Whole-Body
Skeleton/CoM/XCoM, Stance-Anchored 3D Odometry & Optional Layer-1 VIO Fusion.

Skill #1 (`gait-robotics-algorithms`) — Python 3 standard library only.
World / anatomical coordinate convention (ISB / REP-103 right-handed):
  +X: forward (anterior), +Y: left (medial-lateral), +Z: up (superior).
Quaternion convention: Hamilton [w, x, y, z].

Anatomical sign note (right-hand rule around +Y left axis):
  * For upward trunk segments along (0, 0, +L), forward lean +theta maps to
    pitch_y = +theta so x' = +L * sin(theta) > 0.
  * For downward leg segments along (0, 0, -L), forward flexion +phi maps to
    pitch_y = -phi so x' = +L * sin(phi) > 0.

Provides:
  1. Static gravity + functional gyro PCA sensor-to-segment auto-calibration (R_sb).
  2. 11-landmark world-frame 3D skeleton + Winter (2009) segment-mass-weighted CoM.
  3. Stance-foot anchor-transfer 3D trajectory across arbitrary headings/turns.
  4. ZARU (Zero Angular Rate Update) standing yaw-bias estimation & drift tracking.
  5. Optional Layer-1 bounded VIO / RGB-D / UWB fusion (stale/confidence/outlier gates).
  6. Hof (2005) 3D XCoM & MoS stability margin + 11-state motion classifier.
  7. Zero-heap ISO C99 (.h) and C++20 (.hpp) firmware header codegen.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import asdict, dataclass, field
from typing import Any

G_ACCEL = 9.80665

Vec3 = tuple[float, float, float]
Quat = tuple[float, float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]


# ---------------------------------------------------------------------------
# 1. Quaternion, Rotation Matrix & Vector Math (Hamilton [w, x, y, z])
# ---------------------------------------------------------------------------


def _is_finite_vec3(v: Vec3) -> bool:
    return math.isfinite(v[0]) and math.isfinite(v[1]) and math.isfinite(v[2])


def _is_finite_quat(q: Quat) -> bool:
    return all(math.isfinite(c) for c in q)


def _v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(a: Vec3) -> float:
    return math.sqrt(_v_dot(a, a))


def _v_normalize(a: Vec3) -> Vec3:
    n = _v_norm(a)
    if n < 1e-12:
        raise ValueError("Cannot normalize near-zero vector.")
    return (a[0] / n, a[1] / n, a[2] / n)


def wrap_angle_rad(angle: float) -> float:
    """Wrap angle to (-pi, pi]."""
    a = (angle + math.pi) % (2.0 * math.pi) - math.pi
    if a <= -math.pi:
        a += 2.0 * math.pi
    return a


def quat_norm(q: Quat) -> float:
    return math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3])


def quat_normalize(q: Quat) -> Quat:
    n = quat_norm(q)
    if n < 1e-12:
        raise ValueError("Cannot normalize near-zero quaternion.")
    return (q[0] / n, q[1] / n, q[2] / n, q[3] / n)


def quat_conj(q: Quat) -> Quat:
    return (q[0], -q[1], -q[2], -q[3])


def quat_mul(a: Quat, b: Quat) -> Quat:
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def quat_rotate_vec(q: Quat, v: Vec3) -> Vec3:
    qn = quat_normalize(q)
    vq: Quat = (0.0, v[0], v[1], v[2])
    res = quat_mul(quat_mul(qn, vq), quat_conj(qn))
    return (res[1], res[2], res[3])


def quat_from_rpy(roll_rad: float, pitch_rad: float, yaw_rad: float) -> Quat:
    """ZYX Euler (R = Rz(yaw) * Ry(pitch) * Rx(roll)) to Hamilton [w, x, y, z]."""
    cr = math.cos(0.5 * roll_rad)
    sr = math.sin(0.5 * roll_rad)
    cp = math.cos(0.5 * pitch_rad)
    sp = math.sin(0.5 * pitch_rad)
    cy = math.cos(0.5 * yaw_rad)
    sy = math.sin(0.5 * yaw_rad)
    return quat_normalize(
        (
            cr * cp * cy + sr * sp * sy,
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy,
        )
    )


def segment_quat_from_anatomical(roll_rad: float, pitch_rad: float, yaw_rad: float) -> Quat:
    """ZYX world quaternion consistent with right-hand rule around +Y (left).

    Downward limbs [0, 0, -L]: forward flexion phi > 0 corresponds to pitch_y = -phi.
    Upward trunk   [0, 0, +L]: forward lean theta > 0 corresponds to pitch_y = +theta.
    """
    return quat_from_rpy(roll_rad, pitch_rad, yaw_rad)


def quat_to_rpy(q: Quat) -> Vec3:
    """Convert Hamilton [w, x, y, z] quaternion to ZYX (roll, pitch, yaw) radians."""
    w, x, y, z = quat_normalize(q)
    sinr_cosp = 2.0 * (w * x + y * z)
    cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    sinp = 2.0 * (w * y - z * x)
    if sinp >= 1.0:
        pitch = 0.5 * math.pi
    elif sinp <= -1.0:
        pitch = -0.5 * math.pi
    else:
        pitch = math.asin(sinp)

    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(siny_cosp, cosy_cosp)
    return (roll, pitch, yaw)


def quat_to_rotmat(q: Quat) -> Mat3:
    w, x, y, z = quat_normalize(q)
    return (
        (1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - w * z), 2.0 * (x * z + w * y)),
        (2.0 * (x * y + w * z), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - w * x)),
        (2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)),
    )


def rotmat_to_quat(r: Mat3) -> Quat:
    """Shepperd's method converting proper 3x3 rotation matrix to Hamilton [w, x, y, z]."""
    m00, m01, m02 = r[0]
    m10, m11, m12 = r[1]
    m20, m21, m22 = r[2]
    tr = m00 + m11 + m22
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        q = (0.25 * s, (m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s)
    elif m00 > m11 and m00 > m22:
        s = math.sqrt(1.0 + m00 - m11 - m22) * 2.0
        q = ((m21 - m12) / s, 0.25 * s, (m01 + m10) / s, (m02 + m20) / s)
    elif m11 > m22:
        s = math.sqrt(1.0 + m11 - m00 - m22) * 2.0
        q = ((m02 - m20) / s, (m01 + m10) / s, 0.25 * s, (m12 + m21) / s)
    else:
        s = math.sqrt(1.0 + m22 - m00 - m11) * 2.0
        q = ((m10 - m01) / s, (m02 + m20) / s, (m12 + m21) / s, 0.25 * s)
    return quat_normalize(q)


def mat3_mul_vec(m: Mat3, v: Vec3) -> Vec3:
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def mat3_det(m: Mat3) -> float:
    return (
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    )


def mat3_ortho_err(m: Mat3) -> float:
    """Frobenius norm of M^T M - I."""
    err_sq = 0.0
    for i in range(3):
        for j in range(3):
            val = m[0][i] * m[0][j] + m[1][i] * m[1][j] + m[2][i] * m[2][j]
            target = 1.0 if i == j else 0.0
            diff = val - target
            err_sq += diff * diff
    return math.sqrt(err_sq)


def _jacobi_eig_sym3(mat: list[list[float]], max_iter: int = 40) -> tuple[list[float], list[Vec3]]:
    """Exact deterministic Jacobi eigensolver for a real symmetric 3x3 matrix.

    Returns eigenvalues sorted descending and corresponding unit eigenvectors.
    """
    a = [row[:] for row in mat]
    v = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]

    for _ in range(max_iter):
        # Find largest off-diagonal element
        p, q = 0, 1
        max_val = abs(a[0][1])
        for i, j in ((0, 2), (1, 2)):
            if abs(a[i][j]) > max_val:
                max_val = abs(a[i][j])
                p, q = i, j
        if max_val < 1e-13:
            break

        diff = a[q][q] - a[p][p]
        if abs(diff) < 1e-15:
            theta = 0.25 * math.pi if a[p][q] >= 0.0 else -0.25 * math.pi
        else:
            tau = diff / (2.0 * a[p][q])
            t = math.copysign(1.0 / (abs(tau) + math.sqrt(1.0 + tau * tau)), tau)
            c = 1.0 / math.sqrt(1.0 + t * t)
            s = t * c
            theta = None
        if theta is not None:
            c = math.cos(theta)
            s = math.sin(theta)

        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        a[p][p] = c * c * app - 2.0 * s * c * apq + s * s * aqq
        a[q][q] = s * s * app + 2.0 * s * c * apq + c * c * aqq
        a[p][q] = 0.0
        a[q][p] = 0.0
        r = 3 - p - q
        arp, arq = a[r][p], a[r][q]
        a[r][p] = c * arp - s * arq
        a[p][r] = a[r][p]
        a[r][q] = s * arp + c * arq
        a[q][r] = a[r][q]

        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq

    pairs = [
        (a[i][i], _v_normalize((v[0][i], v[1][i], v[2][i])))
        for i in range(3)
    ]
    pairs.sort(key=lambda item: item[0], reverse=True)
    return [p[0] for p in pairs], [p[1] for p in pairs]


# ---------------------------------------------------------------------------
# 2. Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SensorToSegmentCalibration:
    r_sb: Mat3
    q_sb: Quat
    gravity_norm_m_s2: float
    calibration_mode: str
    gyro_axis_confidence: float
    valid: bool
    reason: str


@dataclass(frozen=True)
class SpatialAnthropometry:
    mass_kg: float = 75.0
    pelvis_width_m: float = 0.34
    thigh_len_m: float = 0.43
    shank_len_m: float = 0.42
    ankle_height_m: float = 0.075
    foot_len_m: float = 0.26
    foot_width_m: float = 0.10
    trunk_len_m: float = 0.52


@dataclass(frozen=True)
class SegmentQuaternions:
    pelvis: Quat
    l_thigh: Quat
    l_shank: Quat
    l_foot: Quat
    r_thigh: Quat
    r_shank: Quat
    r_foot: Quat
    trunk: Quat | None = None


@dataclass(frozen=True)
class WorldSkeletonFrame:
    landmarks: dict[str, Vec3]
    com_world: Vec3
    body_heading_rad: float
    trunk_pitch_rad: float
    trunk_roll_rad: float
    swing_foot_clearance_m: float
    double_support_closure_err_m: float
    trunk_fallback_used: bool
    valid: bool


@dataclass(frozen=True)
class ExternalPoseUpdate:
    pos_world_m: Vec3
    yaw_rad: float
    age_ms: float
    confidence: float
    source: str = "VIO_RGBD"


@dataclass(frozen=True)
class SpatialImuSample:
    t_s: float
    quats: SegmentQuaternions
    left_in_stance: bool
    right_in_stance: bool
    pelvis_gyro_rad_s: Vec3 = (0.0, 0.0, 0.0)
    floor_z_m: float = 0.0
    external_pose: ExternalPoseUpdate | None = None


@dataclass(frozen=True)
class SpatialEstimatorConfig:
    max_vio_age_ms: float = 200.0
    min_vio_confidence: float = 0.70
    max_vio_pos_residual_m: float = 0.75
    max_vio_yaw_residual_rad: float = 0.50
    vio_pos_alpha: float = 0.25
    vio_yaw_alpha: float = 0.25
    zaru_gyro_thresh_rad_s: float = 0.04
    zaru_min_dwell_s: float = 0.25
    zaru_bias_alpha: float = 0.08
    max_yaw_bias_rad_s: float = 0.05
    gyro_rw_rad_s_sqrthz: float = 0.003
    residual_yaw_bias_rad_s: float = 0.004


@dataclass(frozen=True)
class SpatialStateEstimate:
    t_s: float
    skeleton: WorldSkeletonFrame | None
    pelvis_world_pos: Vec3
    com_world_pos: Vec3
    com_world_vel: Vec3
    xcom_world_xy: tuple[float, float]
    mos_ap_m: float
    mos_ml_m: float
    body_heading_rad: float
    pelvis_yaw_rate_rad_s: float
    yaw_bias_rad_s: float
    yaw_uncertainty_rad: float
    cumulative_distance_m: float
    net_displacement_m: float
    anchor_mode: str
    drift_mode: str
    vio_gate_status: str
    motion_state: str
    valid: bool
    fault_code: str = "NONE"


def make_anatomical_pose_quats(
    pelvis_rpy: Vec3 = (0.0, 0.0, 0.0),
    trunk_lean_rad: float = 0.0,
    l_hip_flex_rad: float = 0.0,
    l_knee_flex_rad: float = 0.0,
    l_ankle_df_rad: float = 0.0,
    r_hip_flex_rad: float = 0.0,
    r_knee_flex_rad: float = 0.0,
    r_ankle_df_rad: float = 0.0,
    heading_rad: float = 0.0,
    trunk_roll_rad: float = 0.0,
) -> SegmentQuaternions:
    """Construct world-frame SegmentQuaternions from intuitive anatomical angles.

    Flexion angles (hip, knee, ankle dorsiflexion, trunk forward lean) are positive.
    """
    q_head = quat_from_rpy(0.0, 0.0, heading_rad)
    q_pelvis = quat_mul(q_head, quat_from_rpy(pelvis_rpy[0], pelvis_rpy[1], pelvis_rpy[2]))
    q_trunk = quat_mul(q_head, segment_quat_from_anatomical(trunk_roll_rad, trunk_lean_rad, 0.0))

    l_thigh_pitch = pelvis_rpy[1] - l_hip_flex_rad
    l_shank_pitch = l_thigh_pitch + l_knee_flex_rad
    l_foot_pitch = -l_ankle_df_rad + 0.0 * l_shank_pitch

    r_thigh_pitch = pelvis_rpy[1] - r_hip_flex_rad
    r_shank_pitch = r_thigh_pitch + r_knee_flex_rad
    r_foot_pitch = -r_ankle_df_rad + 0.0 * r_shank_pitch

    return SegmentQuaternions(
        pelvis=q_pelvis,
        trunk=q_trunk,
        l_thigh=quat_mul(q_head, segment_quat_from_anatomical(0.0, l_thigh_pitch, 0.0)),
        l_shank=quat_mul(q_head, segment_quat_from_anatomical(0.0, l_shank_pitch, 0.0)),
        l_foot=quat_mul(q_head, segment_quat_from_anatomical(0.0, l_foot_pitch, 0.0)),
        r_thigh=quat_mul(q_head, segment_quat_from_anatomical(0.0, r_thigh_pitch, 0.0)),
        r_shank=quat_mul(q_head, segment_quat_from_anatomical(0.0, r_shank_pitch, 0.0)),
        r_foot=quat_mul(q_head, segment_quat_from_anatomical(0.0, r_foot_pitch, 0.0)),
    )


# ---------------------------------------------------------------------------
# 3. Sensor-to-Segment Auto-Calibration (Static Gravity + Functional Gyro PCA)
# ---------------------------------------------------------------------------


def calibrate_sensor_to_segment(
    static_accel_samples: list[Vec3],
    functional_gyro_samples: list[Vec3] | None = None,
    mediolateral_hint_b: Vec3 | None = None,
    fallback_forward_hint_b: Vec3 = (1.0, 0.0, 0.0),
) -> SensorToSegmentCalibration:
    """Compute rotation matrix R_sb mapping sensor-frame vectors into body frame.

    Uses rows [x_b_in_s, y_b_in_s, z_b_in_s] so that v_b = R_sb * v_s.
    """
    identity: Mat3 = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    if not static_accel_samples:
        return SensorToSegmentCalibration(
            r_sb=identity,
            q_sb=(1.0, 0.0, 0.0, 0.0),
            gravity_norm_m_s2=0.0,
            calibration_mode="INVALID",
            gyro_axis_confidence=0.0,
            valid=False,
            reason="EMPTY_STATIC_ACCEL",
        )
    if not all(_is_finite_vec3(s) for s in static_accel_samples):
        return SensorToSegmentCalibration(
            r_sb=identity,
            q_sb=(1.0, 0.0, 0.0, 0.0),
            gravity_norm_m_s2=0.0,
            calibration_mode="INVALID",
            gyro_axis_confidence=0.0,
            valid=False,
            reason="NON_FINITE_ACCEL",
        )
    if not _is_finite_vec3(fallback_forward_hint_b):
        return SensorToSegmentCalibration(
            r_sb=identity,
            q_sb=(1.0, 0.0, 0.0, 0.0),
            gravity_norm_m_s2=0.0,
            calibration_mode="INVALID",
            gyro_axis_confidence=0.0,
            valid=False,
            reason="NON_FINITE_HINT",
        )

    n_acc = float(len(static_accel_samples))
    a_mean: Vec3 = (
        sum(s[0] for s in static_accel_samples) / n_acc,
        sum(s[1] for s in static_accel_samples) / n_acc,
        sum(s[2] for s in static_accel_samples) / n_acc,
    )
    g_norm = _v_norm(a_mean)
    if abs(g_norm - G_ACCEL) > 2.5:
        return SensorToSegmentCalibration(
            r_sb=identity,
            q_sb=(1.0, 0.0, 0.0, 0.0),
            gravity_norm_m_s2=g_norm,
            calibration_mode="INVALID",
            gyro_axis_confidence=0.0,
            valid=False,
            reason="GRAVITY_NORM_OUT_OF_RANGE",
        )

    # Specific force during upright standing points along +Z_world (upward reaction force).
    z_b_in_s = _v_normalize(a_mean)

    use_pca = False
    gyro_conf = 0.0
    v1_gyro: Vec3 = (0.0, 1.0, 0.0)
    if functional_gyro_samples:
        if all(_is_finite_vec3(g) for g in functional_gyro_samples):
            n_g = float(len(functional_gyro_samples))
            rms_sq = sum(_v_dot(g, g) for g in functional_gyro_samples) / n_g
            if math.sqrt(rms_sq) >= 0.25:
                cov = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
                for g in functional_gyro_samples:
                    for i in range(3):
                        for j in range(3):
                            cov[i][j] += g[i] * g[j]
                for i in range(3):
                    for j in range(3):
                        cov[i][j] /= n_g
                eigvals, eigvecs = _jacobi_eig_sym3(cov)
                eig_sum = max(sum(max(ev, 0.0) for ev in eigvals), 1e-12)
                gyro_conf = max(eigvals[0], 0.0) / eig_sum
                v1_gyro = eigvecs[0]
                proj = _v_sub(v1_gyro, _v_scale(z_b_in_s, _v_dot(v1_gyro, z_b_in_s)))
                if _v_norm(proj) > 1e-3:
                    use_pca = True
                    y_raw = _v_normalize(proj)
                    sign_ref = (
                        mediolateral_hint_b
                        if mediolateral_hint_b is not None and _is_finite_vec3(mediolateral_hint_b)
                        else _v_cross(z_b_in_s, fallback_forward_hint_b)
                    )
                    if _v_norm(sign_ref) > 1e-6 and _v_dot(y_raw, sign_ref) < 0.0:
                        y_raw = _v_scale(y_raw, -1.0)
                    y_b_in_s = y_raw
                    x_b_in_s = _v_normalize(_v_cross(y_b_in_s, z_b_in_s))
                    y_b_in_s = _v_normalize(_v_cross(z_b_in_s, x_b_in_s))
                    mode = "STATIC_PLUS_FUNCTIONAL_PCA"

    if not use_pca:
        fwd_proj = _v_sub(
            fallback_forward_hint_b,
            _v_scale(z_b_in_s, _v_dot(fallback_forward_hint_b, z_b_in_s)),
        )
        if _v_norm(fwd_proj) < 1e-6:
            alt_hint: Vec3 = (0.0, 1.0, 0.0)
            fwd_proj = _v_sub(alt_hint, _v_scale(z_b_in_s, _v_dot(alt_hint, z_b_in_s)))
        x_b_in_s = _v_normalize(fwd_proj)
        y_b_in_s = _v_normalize(_v_cross(z_b_in_s, x_b_in_s))
        x_b_in_s = _v_normalize(_v_cross(y_b_in_s, z_b_in_s))
        mode = "STATIC_GRAVITY_ONLY"

    r_sb: Mat3 = (x_b_in_s, y_b_in_s, z_b_in_s)
    det = mat3_det(r_sb)
    ortho_err = mat3_ortho_err(r_sb)
    if det <= 0.999 or ortho_err >= 1e-6:
        return SensorToSegmentCalibration(
            r_sb=identity,
            q_sb=(1.0, 0.0, 0.0, 0.0),
            gravity_norm_m_s2=g_norm,
            calibration_mode="INVALID",
            gyro_axis_confidence=gyro_conf,
            valid=False,
            reason="ORTHONORMALITY_CHECK_FAILED",
        )

    return SensorToSegmentCalibration(
        r_sb=r_sb,
        q_sb=rotmat_to_quat(r_sb),
        gravity_norm_m_s2=g_norm,
        calibration_mode=mode,
        gyro_axis_confidence=gyro_conf,
        valid=True,
        reason="OK",
    )


# ---------------------------------------------------------------------------
# 4. Whole-Body 3D World-Frame Skeleton & Winter (2009) CoM Reconstruction
# ---------------------------------------------------------------------------


def _quats_valid(quats: SegmentQuaternions) -> bool:
    items = [
        quats.pelvis,
        quats.l_thigh,
        quats.l_shank,
        quats.l_foot,
        quats.r_thigh,
        quats.r_shank,
        quats.r_foot,
    ]
    if quats.trunk is not None:
        items.append(quats.trunk)
    for q in items:
        if not _is_finite_quat(q):
            return False
        qn = quat_norm(q)
        if qn < 0.5 or qn > 1.5:
            return False
    return True


def reconstruct_world_skeleton(
    quats: SegmentQuaternions,
    anthro: SpatialAnthropometry = SpatialAnthropometry(),
    anchor_mode: str = "DOUBLE_SUPPORT",
    anchor_world_pos: Vec3 = (0.0, 0.0, 0.0),
    yaw_correction_rad: float = 0.0,
) -> WorldSkeletonFrame:
    """Reconstruct 11-landmark 3D skeleton + Winter (2009) CoM in world frame."""
    if not _quats_valid(quats) or not _is_finite_vec3(anchor_world_pos) or not math.isfinite(yaw_correction_rad):
        return WorldSkeletonFrame(
            landmarks={},
            com_world=(0.0, 0.0, 0.0),
            body_heading_rad=0.0,
            trunk_pitch_rad=0.0,
            trunk_roll_rad=0.0,
            swing_foot_clearance_m=0.0,
            double_support_closure_err_m=0.0,
            trunk_fallback_used=quats.trunk is None,
            valid=False,
        )

    q_corr = quat_from_rpy(0.0, 0.0, yaw_correction_rad)
    q_pelvis = quat_mul(q_corr, quat_normalize(quats.pelvis))
    trunk_fallback = quats.trunk is None
    q_trunk = q_pelvis if quats.trunk is None else quat_mul(q_corr, quat_normalize(quats.trunk))
    q_l_thigh = quat_mul(q_corr, quat_normalize(quats.l_thigh))
    q_l_shank = quat_mul(q_corr, quat_normalize(quats.l_shank))
    q_l_foot = quat_mul(q_corr, quat_normalize(quats.l_foot))
    q_r_thigh = quat_mul(q_corr, quat_normalize(quats.r_thigh))
    q_r_shank = quat_mul(q_corr, quat_normalize(quats.r_shank))
    q_r_foot = quat_mul(q_corr, quat_normalize(quats.r_foot))

    # Pelvis-relative 3D positions
    pelvis_rel: Vec3 = (0.0, 0.0, 0.0)
    trunk_rel = _v_add(pelvis_rel, quat_rotate_vec(q_trunk, (0.0, 0.0, anthro.trunk_len_m)))

    half_w = 0.5 * anthro.pelvis_width_m
    l_hip_rel = quat_rotate_vec(q_pelvis, (0.0, half_w, 0.0))
    l_knee_rel = _v_add(l_hip_rel, quat_rotate_vec(q_l_thigh, (0.0, 0.0, -anthro.thigh_len_m)))
    l_ankle_rel = _v_add(l_knee_rel, quat_rotate_vec(q_l_shank, (0.0, 0.0, -anthro.shank_len_m)))
    l_foot_rel = _v_add(l_ankle_rel, quat_rotate_vec(q_l_foot, (0.0, 0.0, -anthro.ankle_height_m)))

    r_hip_rel = quat_rotate_vec(q_pelvis, (0.0, -half_w, 0.0))
    r_knee_rel = _v_add(r_hip_rel, quat_rotate_vec(q_r_thigh, (0.0, 0.0, -anthro.thigh_len_m)))
    r_ankle_rel = _v_add(r_knee_rel, quat_rotate_vec(q_r_shank, (0.0, 0.0, -anthro.shank_len_m)))
    r_foot_rel = _v_add(r_ankle_rel, quat_rotate_vec(q_r_foot, (0.0, 0.0, -anthro.ankle_height_m)))

    # Anchor shift
    if anchor_mode == "LEFT_FOOT":
        anchor_rel = l_foot_rel
    elif anchor_mode == "RIGHT_FOOT":
        anchor_rel = r_foot_rel
    elif anchor_mode == "PELVIS_FREE":
        anchor_rel = pelvis_rel
    else:
        anchor_rel = _v_scale(_v_add(l_foot_rel, r_foot_rel), 0.5)

    shift = _v_sub(anchor_world_pos, anchor_rel)
    landmarks: dict[str, Vec3] = {
        "pelvis": _v_add(pelvis_rel, shift),
        "trunk": _v_add(trunk_rel, shift),
        "l_hip": _v_add(l_hip_rel, shift),
        "l_knee": _v_add(l_knee_rel, shift),
        "l_ankle": _v_add(l_ankle_rel, shift),
        "l_foot": _v_add(l_foot_rel, shift),
        "r_hip": _v_add(r_hip_rel, shift),
        "r_knee": _v_add(r_knee_rel, shift),
        "r_ankle": _v_add(r_ankle_rel, shift),
        "r_foot": _v_add(r_foot_rel, shift),
    }

    # Winter (2009) segment mass fractions (sum = 1.000)
    def _lerp(a: Vec3, b: Vec3, frac: float) -> Vec3:
        return (
            a[0] + frac * (b[0] - a[0]),
            a[1] + frac * (b[1] - a[1]),
            a[2] + frac * (b[2] - a[2]),
        )

    hat_com = _lerp(landmarks["pelvis"], landmarks["trunk"], 0.50)
    lt_com = _lerp(landmarks["l_hip"], landmarks["l_knee"], 0.433)
    rt_com = _lerp(landmarks["r_hip"], landmarks["r_knee"], 0.433)
    ls_com = _lerp(landmarks["l_knee"], landmarks["l_ankle"], 0.433)
    rs_com = _lerp(landmarks["r_knee"], landmarks["r_ankle"], 0.433)
    lf_com = landmarks["l_foot"]
    rf_com = landmarks["r_foot"]

    com_world: Vec3 = (
        0.678 * hat_com[0]
        + 0.100 * (lt_com[0] + rt_com[0])
        + 0.0465 * (ls_com[0] + rs_com[0])
        + 0.0145 * (lf_com[0] + rf_com[0]),
        0.678 * hat_com[1]
        + 0.100 * (lt_com[1] + rt_com[1])
        + 0.0465 * (ls_com[1] + rs_com[1])
        + 0.0145 * (lf_com[1] + rf_com[1]),
        0.678 * hat_com[2]
        + 0.100 * (lt_com[2] + rt_com[2])
        + 0.0465 * (ls_com[2] + rs_com[2])
        + 0.0145 * (lf_com[2] + rf_com[2]),
    )
    landmarks["com"] = com_world

    _, _, heading = quat_to_rpy(q_pelvis)
    trunk_roll, trunk_pitch, _ = quat_to_rpy(q_trunk)

    if anchor_mode == "LEFT_FOOT":
        swing_clear = landmarks["r_foot"][2] - anchor_world_pos[2]
        closure_err = 0.0
    elif anchor_mode == "RIGHT_FOOT":
        swing_clear = landmarks["l_foot"][2] - anchor_world_pos[2]
        closure_err = 0.0
    elif anchor_mode == "DOUBLE_SUPPORT":
        swing_clear = 0.0
        closure_err = abs(landmarks["l_foot"][2] - landmarks["r_foot"][2])
    else:
        swing_clear = 0.0
        closure_err = 0.0

    return WorldSkeletonFrame(
        landmarks=landmarks,
        com_world=com_world,
        body_heading_rad=heading,
        trunk_pitch_rad=trunk_pitch,
        trunk_roll_rad=trunk_roll,
        swing_foot_clearance_m=swing_clear,
        double_support_closure_err_m=closure_err,
        trunk_fallback_used=trunk_fallback,
        valid=True,
    )


# ---------------------------------------------------------------------------
# 5. Motion Classifier & Stance-Anchored 3D Estimator + ZARU + Layer-1 VIO
# ---------------------------------------------------------------------------


def classify_patient_spatial_motion(
    valid: bool,
    trunk_pitch_rad: float,
    trunk_roll_rad: float,
    com_vel: Vec3,
    xcom_ap_fwd_excess_m: float,
    xcom_ap_back_excess_m: float,
    com_vel_ap_m_s: float,
    mos_ml_m: float,
    pelvis_yaw_rate_rad_s: float,
    anchor_mode: str,
) -> str:
    """Classify patient spatial motion into 11 clinically meaningful states."""
    if not valid:
        return "FAULT_INVALID_IMU"
    if trunk_pitch_rad > 0.60 or (xcom_ap_fwd_excess_m > 0.08 and com_vel_ap_m_s > 0.15):
        return "FALL_RISK_FORWARD"
    if trunk_pitch_rad < -0.45 or (xcom_ap_back_excess_m > 0.08 and com_vel_ap_m_s < -0.15):
        return "FALL_RISK_BACKWARD"
    if abs(trunk_roll_rad) > 0.45:
        return "FALL_RISK_LATERAL"
    ml_thresh = -0.05 if anchor_mode == "DOUBLE_SUPPORT" else -0.22
    if mos_ml_m < ml_thresh and anchor_mode != "PELVIS_FREE":
        return "LATERAL_SWAY_INSTABILITY"
    if com_vel[2] > 0.20:
        return "SIT_TO_STAND"
    if com_vel[2] < -0.20:
        return "STAND_TO_SIT"
    if pelvis_yaw_rate_rad_s > 0.35:
        return "TURNING_LEFT"
    if pelvis_yaw_rate_rad_s < -0.35:
        return "TURNING_RIGHT"
    if math.hypot(com_vel[0], com_vel[1]) > 0.12:
        return "LEVEL_WALKING"
    return "STANDING_STILL"


class MultiImuSpatialEstimator:
    """Real-time stance-anchored 3D skeleton, CoM/XCoM, ZARU & Layer-1 VIO estimator."""

    def __init__(
        self,
        anthro: SpatialAnthropometry = SpatialAnthropometry(),
        cfg: SpatialEstimatorConfig = SpatialEstimatorConfig(),
    ) -> None:
        self.anthro = anthro
        self.cfg = cfg
        self.reset()

    def reset(self) -> None:
        self._initialized = False
        self._prev_t_s = 0.0
        self._prev_anchor_mode = "DOUBLE_SUPPORT"
        self._anchor_world_pos: Vec3 = (0.0, 0.0, 0.0)
        self._l_foot_world: Vec3 = (0.0, 0.5 * self.anthro.pelvis_width_m, 0.0)
        self._r_foot_world: Vec3 = (0.0, -0.5 * self.anthro.pelvis_width_m, 0.0)
        self._pelvis_world: Vec3 = (0.0, 0.0, 0.0)
        self._initial_pelvis_xy: tuple[float, float] = (0.0, 0.0)
        self._prev_pelvis_xy: tuple[float, float] = (0.0, 0.0)
        self._prev_com_world: Vec3 = (0.0, 0.0, 0.0)
        self._com_vel_ema: Vec3 = (0.0, 0.0, 0.0)
        self._cumulative_dist_m = 0.0
        self._yaw_correction_rad = 0.0
        self._yaw_bias_rad_s = 0.0
        self._yaw_uncertainty_rad = 0.01
        self._zaru_dwell_s = 0.0
        self._prev_heading_rad = 0.0

    def _compute_anchor_mode(self, left_st: bool, right_st: bool) -> str:
        if left_st and right_st:
            return "DOUBLE_SUPPORT"
        if left_st:
            return "LEFT_FOOT"
        if right_st:
            return "RIGHT_FOOT"
        return "PELVIS_FREE"

    def _compute_mos(
        self,
        skel: WorldSkeletonFrame,
        com_vel: Vec3,
        anchor_mode: str,
        floor_z_m: float,
    ) -> tuple[tuple[float, float], float, float, float, float, float]:
        eff_h = max(skel.com_world[2] - floor_z_m, 0.35)
        omega_0 = math.sqrt(G_ACCEL / eff_h)
        xcom_x = skel.com_world[0] + com_vel[0] / omega_0
        xcom_y = skel.com_world[1] + com_vel[1] / omega_0

        cos_h = math.cos(skel.body_heading_rad)
        sin_h = math.sin(skel.body_heading_rad)
        ox, oy = skel.landmarks["pelvis"][0], skel.landmarks["pelvis"][1]

        def _to_ap_ml(px: float, py: float) -> tuple[float, float]:
            dx = px - ox
            dy = py - oy
            return (dx * cos_h + dy * sin_h, -dx * sin_h + dy * cos_h)

        xcom_ap, xcom_ml = _to_ap_ml(xcom_x, xcom_y)
        vel_ap = com_vel[0] * cos_h + com_vel[1] * sin_h

        feet: list[Vec3] = []
        if anchor_mode == "LEFT_FOOT":
            feet = [skel.landmarks["l_foot"]]
        elif anchor_mode == "RIGHT_FOOT":
            feet = [skel.landmarks["r_foot"]]
        else:
            feet = [skel.landmarks["l_foot"], skel.landmarks["r_foot"]]

        ap_vals: list[float] = []
        ml_vals: list[float] = []
        for ft in feet:
            fap, fml = _to_ap_ml(ft[0], ft[1])
            ap_vals.append(fap)
            ml_vals.append(fml)

        ap_min = min(ap_vals) - 0.25 * self.anthro.foot_len_m
        ap_max = max(ap_vals) + 0.75 * self.anthro.foot_len_m
        ml_min = min(ml_vals) - 0.50 * self.anthro.foot_width_m
        ml_max = max(ml_vals) + 0.50 * self.anthro.foot_width_m

        mos_ap = min(xcom_ap - ap_min, ap_max - xcom_ap)
        mos_ml = min(xcom_ml - ml_min, ml_max - xcom_ml)
        fwd_excess = xcom_ap - ap_max
        back_excess = ap_min - xcom_ap
        return (xcom_x, xcom_y), mos_ap, mos_ml, fwd_excess, back_excess, vel_ap

    def update(self, sample: SpatialImuSample) -> SpatialStateEstimate:
        # Strict validation guard before mutating internal state
        if (
            not math.isfinite(sample.t_s)
            or not math.isfinite(sample.floor_z_m)
            or not _is_finite_vec3(sample.pelvis_gyro_rad_s)
            or not _quats_valid(sample.quats)
        ):
            return SpatialStateEstimate(
                t_s=sample.t_s if math.isfinite(sample.t_s) else 0.0,
                skeleton=None,
                pelvis_world_pos=self._pelvis_world,
                com_world_pos=self._prev_com_world,
                com_world_vel=(0.0, 0.0, 0.0),
                xcom_world_xy=(self._prev_com_world[0], self._prev_com_world[1]),
                mos_ap_m=0.0,
                mos_ml_m=0.0,
                body_heading_rad=self._prev_heading_rad,
                pelvis_yaw_rate_rad_s=0.0,
                yaw_bias_rad_s=self._yaw_bias_rad_s,
                yaw_uncertainty_rad=self._yaw_uncertainty_rad,
                cumulative_distance_m=self._cumulative_dist_m,
                net_displacement_m=math.hypot(
                    self._pelvis_world[0] - self._initial_pelvis_xy[0],
                    self._pelvis_world[1] - self._initial_pelvis_xy[1],
                ),
                anchor_mode=self._prev_anchor_mode,
                drift_mode="PURE_IMU_LOCAL_FRAME",
                vio_gate_status="SKIPPED_FAULT",
                motion_state="FAULT_INVALID_IMU",
                valid=False,
                fault_code="NON_FINITE_OR_INVALID_QUAT",
            )

        dt = max(0.0, sample.t_s - self._prev_t_s) if self._initialized else 0.0
        anchor_mode = self._compute_anchor_mode(sample.left_in_stance, sample.right_in_stance)

        # ZARU standing yaw-bias estimation
        gyro_norm = _v_norm(sample.pelvis_gyro_rad_s)
        zaru_active = False
        if self._initialized and sample.left_in_stance and sample.right_in_stance and gyro_norm <= self.cfg.zaru_gyro_thresh_rad_s:
            self._zaru_dwell_s += dt
            if self._zaru_dwell_s >= self.cfg.zaru_min_dwell_s:
                zaru_active = True
                a = self.cfg.zaru_bias_alpha
                raw_bias = (1.0 - a) * self._yaw_bias_rad_s + a * sample.pelvis_gyro_rad_s[2]
                lim = self.cfg.max_yaw_bias_rad_s
                self._yaw_bias_rad_s = max(-lim, min(lim, raw_bias))
        else:
            self._zaru_dwell_s = 0.0

        # Active yaw-bias removal + uncertainty propagation
        if self._initialized and dt > 0.0:
            self._yaw_correction_rad = wrap_angle_rad(self._yaw_correction_rad - self._yaw_bias_rad_s * dt)
            if not zaru_active:
                self._yaw_uncertainty_rad += (
                    self.cfg.residual_yaw_bias_rad_s * dt
                    + self.cfg.gyro_rw_rad_s_sqrthz * math.sqrt(dt)
                )

        # Anchor management
        if not self._initialized:
            self._anchor_world_pos = (0.0, 0.0, sample.floor_z_m)
        elif anchor_mode != self._prev_anchor_mode:
            if anchor_mode == "LEFT_FOOT":
                self._anchor_world_pos = (self._l_foot_world[0], self._l_foot_world[1], sample.floor_z_m)
            elif anchor_mode == "RIGHT_FOOT":
                self._anchor_world_pos = (self._r_foot_world[0], self._r_foot_world[1], sample.floor_z_m)
            elif anchor_mode == "DOUBLE_SUPPORT":
                mx = 0.5 * (self._l_foot_world[0] + self._r_foot_world[0])
                my = 0.5 * (self._l_foot_world[1] + self._r_foot_world[1])
                self._anchor_world_pos = (mx, my, sample.floor_z_m)
            else:
                self._anchor_world_pos = self._pelvis_world

        skel = reconstruct_world_skeleton(
            sample.quats,
            anthro=self.anthro,
            anchor_mode=anchor_mode,
            anchor_world_pos=self._anchor_world_pos,
            yaw_correction_rad=self._yaw_correction_rad,
        )

        # Optional Layer-1 VIO / RGB-D / UWB bounded fusion
        vio_status = "NONE"
        drift_mode = "PURE_IMU_LOCAL_FRAME"
        ext = sample.external_pose
        if ext is not None:
            if (
                not _is_finite_vec3(ext.pos_world_m)
                or not math.isfinite(ext.yaw_rad)
                or not math.isfinite(ext.age_ms)
                or not math.isfinite(ext.confidence)
            ):
                vio_status = "REJECTED_OUTLIER"
            elif ext.age_ms < 0.0 or ext.age_ms > self.cfg.max_vio_age_ms:
                vio_status = "STALE_DROPOUT"
            elif ext.confidence < self.cfg.min_vio_confidence:
                vio_status = "LOW_CONFIDENCE"
            else:
                pos_err = _v_sub(ext.pos_world_m, skel.landmarks["pelvis"])
                yaw_err = wrap_angle_rad(ext.yaw_rad - skel.body_heading_rad)
                if _v_norm(pos_err) > self.cfg.max_vio_pos_residual_m or abs(yaw_err) > self.cfg.max_vio_yaw_residual_rad:
                    vio_status = "REJECTED_OUTLIER"
                else:
                    pa = self.cfg.vio_pos_alpha
                    ya = self.cfg.vio_yaw_alpha
                    self._anchor_world_pos = _v_add(self._anchor_world_pos, _v_scale(pos_err, pa))
                    self._yaw_correction_rad = wrap_angle_rad(self._yaw_correction_rad + ya * yaw_err)
                    self._yaw_uncertainty_rad = max(
                        0.02,
                        (1.0 - ya) * self._yaw_uncertainty_rad + ya * 0.02,
                    )
                    skel = reconstruct_world_skeleton(
                        sample.quats,
                        anthro=self.anthro,
                        anchor_mode=anchor_mode,
                        anchor_world_pos=self._anchor_world_pos,
                        yaw_correction_rad=self._yaw_correction_rad,
                    )
                    vio_status = "ACCEPTED"
                    drift_mode = "IMU_VIO_FUSED"

        pelvis_now = skel.landmarks["pelvis"]
        com_now = skel.com_world

        if not self._initialized:
            self._initial_pelvis_xy = (pelvis_now[0], pelvis_now[1])
            self._prev_pelvis_xy = (pelvis_now[0], pelvis_now[1])
            self._prev_com_world = com_now
            self._com_vel_ema = (0.0, 0.0, 0.0)
            pelvis_yaw_rate = sample.pelvis_gyro_rad_s[2] - self._yaw_bias_rad_s
        else:
            step_dx = pelvis_now[0] - self._prev_pelvis_xy[0]
            step_dy = pelvis_now[1] - self._prev_pelvis_xy[1]
            self._cumulative_dist_m += math.hypot(step_dx, step_dy)
            if dt > 1e-6:
                raw_vel = _v_scale(_v_sub(com_now, self._prev_com_world), 1.0 / dt)
                alpha_v = 0.45
                self._com_vel_ema = (
                    (1.0 - alpha_v) * self._com_vel_ema[0] + alpha_v * raw_vel[0],
                    (1.0 - alpha_v) * self._com_vel_ema[1] + alpha_v * raw_vel[1],
                    (1.0 - alpha_v) * self._com_vel_ema[2] + alpha_v * raw_vel[2],
                )
            pelvis_yaw_rate = sample.pelvis_gyro_rad_s[2] - self._yaw_bias_rad_s

        xcom_xy, mos_ap, mos_ml, fwd_exc, back_exc, vel_ap = self._compute_mos(
            skel, self._com_vel_ema, anchor_mode, sample.floor_z_m
        )

        motion_state = classify_patient_spatial_motion(
            valid=True,
            trunk_pitch_rad=skel.trunk_pitch_rad,
            trunk_roll_rad=skel.trunk_roll_rad,
            com_vel=self._com_vel_ema,
            xcom_ap_fwd_excess_m=fwd_exc,
            xcom_ap_back_excess_m=back_exc,
            com_vel_ap_m_s=vel_ap,
            mos_ml_m=mos_ml,
            pelvis_yaw_rate_rad_s=pelvis_yaw_rate,
            anchor_mode=anchor_mode,
        )

        # Persist state
        self._initialized = True
        self._prev_t_s = sample.t_s
        self._prev_anchor_mode = anchor_mode
        self._l_foot_world = skel.landmarks["l_foot"]
        self._r_foot_world = skel.landmarks["r_foot"]
        self._pelvis_world = pelvis_now
        self._prev_pelvis_xy = (pelvis_now[0], pelvis_now[1])
        self._prev_com_world = com_now
        self._prev_heading_rad = skel.body_heading_rad

        net_disp = math.hypot(
            pelvis_now[0] - self._initial_pelvis_xy[0],
            pelvis_now[1] - self._initial_pelvis_xy[1],
        )

        return SpatialStateEstimate(
            t_s=sample.t_s,
            skeleton=skel,
            pelvis_world_pos=pelvis_now,
            com_world_pos=com_now,
            com_world_vel=self._com_vel_ema,
            xcom_world_xy=xcom_xy,
            mos_ap_m=mos_ap,
            mos_ml_m=mos_ml,
            body_heading_rad=skel.body_heading_rad,
            pelvis_yaw_rate_rad_s=pelvis_yaw_rate,
            yaw_bias_rad_s=self._yaw_bias_rad_s,
            yaw_uncertainty_rad=self._yaw_uncertainty_rad,
            cumulative_distance_m=self._cumulative_dist_m,
            net_displacement_m=net_disp,
            anchor_mode=anchor_mode,
            drift_mode=drift_mode,
            vio_gate_status=vio_status,
            motion_state=motion_state,
            valid=True,
            fault_code="NONE",
        )


# ---------------------------------------------------------------------------
# 6. Zero-Heap ISO C99 (.h) & C++20 (.hpp) Firmware Codegen
# ---------------------------------------------------------------------------

_C99_HEADER = r"""#ifndef IMU_SPATIAL_FRAME_ESTIMATOR_H
#define IMU_SPATIAL_FRAME_ESTIMATOR_H

#include <math.h>
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ISF_G_ACCEL 9.80665f
#define ISF_PI 3.14159265358979323846f

typedef struct {
    float x;
    float y;
    float z;
} isf_vec3_t;

typedef struct {
    float w;
    float x;
    float y;
    float z;
} isf_quat_t;

typedef enum {
    ISF_ANCHOR_DOUBLE_SUPPORT = 0,
    ISF_ANCHOR_LEFT_FOOT = 1,
    ISF_ANCHOR_RIGHT_FOOT = 2,
    ISF_ANCHOR_PELVIS_FREE = 3
} isf_anchor_mode_t;

typedef enum {
    ISF_VIO_NONE = 0,
    ISF_VIO_ACCEPTED = 1,
    ISF_VIO_STALE_DROPOUT = 2,
    ISF_VIO_LOW_CONFIDENCE = 3,
    ISF_VIO_REJECTED_OUTLIER = 4
} isf_vio_status_t;

typedef enum {
    ISF_MOTION_FAULT_INVALID_IMU = 0,
    ISF_MOTION_STANDING_STILL = 1,
    ISF_MOTION_LEVEL_WALKING = 2,
    ISF_MOTION_TURNING_LEFT = 3,
    ISF_MOTION_TURNING_RIGHT = 4,
    ISF_MOTION_SIT_TO_STAND = 5,
    ISF_MOTION_STAND_TO_SIT = 6,
    ISF_MOTION_LATERAL_SWAY_INSTABILITY = 7,
    ISF_MOTION_FALL_RISK_FORWARD = 8,
    ISF_MOTION_FALL_RISK_BACKWARD = 9,
    ISF_MOTION_FALL_RISK_LATERAL = 10
} isf_motion_state_t;

typedef struct {
    float pelvis_width_m;
    float thigh_len_m;
    float shank_len_m;
    float ankle_height_m;
    float foot_len_m;
    float foot_width_m;
    float trunk_len_m;
} isf_anthro_t;

typedef struct {
    float max_vio_age_ms;
    float min_vio_confidence;
    float max_vio_pos_residual_m;
    float max_vio_yaw_residual_rad;
    float vio_pos_alpha;
    float vio_yaw_alpha;
    float zaru_gyro_thresh_rad_s;
    float zaru_min_dwell_s;
    float zaru_bias_alpha;
    float max_yaw_bias_rad_s;
} isf_cfg_t;

typedef struct {
    isf_quat_t pelvis;
    isf_quat_t trunk;
    isf_quat_t l_thigh;
    isf_quat_t l_shank;
    isf_quat_t l_foot;
    isf_quat_t r_thigh;
    isf_quat_t r_shank;
    isf_quat_t r_foot;
    bool has_trunk;
} isf_segment_quats_t;

typedef struct {
    isf_vec3_t pelvis;
    isf_vec3_t trunk;
    isf_vec3_t l_hip;
    isf_vec3_t l_knee;
    isf_vec3_t l_ankle;
    isf_vec3_t l_foot;
    isf_vec3_t r_hip;
    isf_vec3_t r_knee;
    isf_vec3_t r_ankle;
    isf_vec3_t r_foot;
    isf_vec3_t com;
    float body_heading_rad;
    float trunk_pitch_rad;
    float trunk_roll_rad;
    float swing_foot_clearance_m;
    bool valid;
} isf_skeleton_t;

typedef struct {
    bool present;
    isf_vec3_t pos_world_m;
    float yaw_rad;
    float age_ms;
    float confidence;
} isf_external_pose_t;

typedef struct {
    float t_s;
    isf_segment_quats_t quats;
    bool left_in_stance;
    bool right_in_stance;
    isf_vec3_t pelvis_gyro_rad_s;
    float floor_z_m;
    isf_external_pose_t ext_pose;
} isf_sample_t;

typedef struct {
    isf_skeleton_t skeleton;
    isf_vec3_t com_world_vel;
    float xcom_world_x;
    float xcom_world_y;
    float mos_ap_m;
    float mos_ml_m;
    float body_heading_rad;
    float yaw_bias_rad_s;
    float cumulative_distance_m;
    isf_anchor_mode_t anchor_mode;
    isf_vio_status_t vio_status;
    isf_motion_state_t motion_state;
    bool valid;
} isf_output_t;

typedef struct {
    isf_anthro_t anthro;
    isf_cfg_t cfg;
    bool initialized;
    float prev_t_s;
    isf_anchor_mode_t prev_anchor;
    isf_vec3_t anchor_world;
    isf_vec3_t l_foot_world;
    isf_vec3_t r_foot_world;
    isf_vec3_t pelvis_world;
    float prev_pelvis_x;
    float prev_pelvis_y;
    isf_vec3_t prev_com;
    isf_vec3_t com_vel_ema;
    float cumulative_distance_m;
    float yaw_correction_rad;
    float yaw_bias_rad_s;
    float zaru_dwell_s;
} isf_estimator_t;

static inline bool isf_finite3(isf_vec3_t v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

static inline float isf_qnorm(isf_quat_t q) {
    return sqrtf(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
}

static inline bool isf_qvalid(isf_quat_t q) {
    if (!(isfinite(q.w) && isfinite(q.x) && isfinite(q.y) && isfinite(q.z))) {
        return false;
    }
    float n = isf_qnorm(q);
    return (n >= 0.5f && n <= 1.5f);
}

static inline isf_quat_t isf_qnormed(isf_quat_t q) {
    float n = isf_qnorm(q);
    isf_quat_t out = {1.0f, 0.0f, 0.0f, 0.0f};
    if (n > 1e-6f) {
        float inv = 1.0f / n;
        out.w = q.w * inv;
        out.x = q.x * inv;
        out.y = q.y * inv;
        out.z = q.z * inv;
    }
    return out;
}

static inline isf_quat_t isf_qmul(isf_quat_t a, isf_quat_t b) {
    isf_quat_t out;
    out.w = a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z;
    out.x = a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y;
    out.y = a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x;
    out.z = a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w;
    return out;
}

static inline isf_quat_t isf_qconj(isf_quat_t q) {
    isf_quat_t out = {q.w, -q.x, -q.y, -q.z};
    return out;
}

static inline isf_vec3_t isf_qrot(isf_quat_t q, isf_vec3_t v) {
    isf_quat_t qn = isf_qnormed(q);
    isf_quat_t vq = {0.0f, v.x, v.y, v.z};
    isf_quat_t r = isf_qmul(isf_qmul(qn, vq), isf_qconj(qn));
    isf_vec3_t out = {r.x, r.y, r.z};
    return out;
}

static inline isf_vec3_t isf_vadd(isf_vec3_t a, isf_vec3_t b) {
    isf_vec3_t out = {a.x + b.x, a.y + b.y, a.z + b.z};
    return out;
}

static inline isf_vec3_t isf_vsub(isf_vec3_t a, isf_vec3_t b) {
    isf_vec3_t out = {a.x - b.x, a.y - b.y, a.z - b.z};
    return out;
}

static inline isf_vec3_t isf_vlerp(isf_vec3_t a, isf_vec3_t b, float t) {
    isf_vec3_t out = {
        a.x + t * (b.x - a.x),
        a.y + t * (b.y - a.y),
        a.z + t * (b.z - a.z)
    };
    return out;
}

static inline float isf_wrap_angle(float a) {
    float x = fmodf(a + ISF_PI, 2.0f * ISF_PI);
    if (x < 0.0f) {
        x += 2.0f * ISF_PI;
    }
    x -= ISF_PI;
    if (x <= -ISF_PI) {
        x += 2.0f * ISF_PI;
    }
    return x;
}

static inline isf_quat_t isf_qyaw(float yaw_rad) {
    isf_quat_t q = {cosf(0.5f * yaw_rad), 0.0f, 0.0f, sinf(0.5f * yaw_rad)};
    return q;
}

static inline void isf_q_to_rpy(isf_quat_t q, float *roll, float *pitch, float *yaw) {
    isf_quat_t qn = isf_qnormed(q);
    *roll = atan2f(2.0f * (qn.w * qn.x + qn.y * qn.z), 1.0f - 2.0f * (qn.x * qn.x + qn.y * qn.y));
    float sp = 2.0f * (qn.w * qn.y - qn.z * qn.x);
    if (sp >= 1.0f) {
        *pitch = 0.5f * ISF_PI;
    } else if (sp <= -1.0f) {
        *pitch = -0.5f * ISF_PI;
    } else {
        *pitch = asinf(sp);
    }
    *yaw = atan2f(2.0f * (qn.w * qn.z + qn.x * qn.y), 1.0f - 2.0f * (qn.y * qn.y + qn.z * qn.z));
}

static inline isf_anthro_t isf_default_anthro(void) {
    isf_anthro_t a = {0.34f, 0.43f, 0.42f, 0.075f, 0.26f, 0.10f, 0.52f};
    return a;
}

static inline isf_cfg_t isf_default_cfg(void) {
    isf_cfg_t c = {200.0f, 0.70f, 0.75f, 0.50f, 0.25f, 0.25f, 0.04f, 0.25f, 0.08f, 0.05f};
    return c;
}

static inline void isf_init(isf_estimator_t *est, isf_anthro_t anthro, isf_cfg_t cfg) {
    est->anthro = anthro;
    est->cfg = cfg;
    est->initialized = false;
    est->prev_t_s = 0.0f;
    est->prev_anchor = ISF_ANCHOR_DOUBLE_SUPPORT;
    est->anchor_world = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    est->l_foot_world = (isf_vec3_t){0.0f, 0.5f * anthro.pelvis_width_m, 0.0f};
    est->r_foot_world = (isf_vec3_t){0.0f, -0.5f * anthro.pelvis_width_m, 0.0f};
    est->pelvis_world = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    est->prev_pelvis_x = 0.0f;
    est->prev_pelvis_y = 0.0f;
    est->prev_com = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    est->com_vel_ema = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    est->cumulative_distance_m = 0.0f;
    est->yaw_correction_rad = 0.0f;
    est->yaw_bias_rad_s = 0.0f;
    est->zaru_dwell_s = 0.0f;
}

static inline bool isf_quats_valid(const isf_segment_quats_t *q) {
    if (!isf_qvalid(q->pelvis) || !isf_qvalid(q->l_thigh) || !isf_qvalid(q->l_shank) ||
        !isf_qvalid(q->l_foot) || !isf_qvalid(q->r_thigh) || !isf_qvalid(q->r_shank) ||
        !isf_qvalid(q->r_foot)) {
        return false;
    }
    if (q->has_trunk && !isf_qvalid(q->trunk)) {
        return false;
    }
    return true;
}

static inline isf_skeleton_t isf_reconstruct_skeleton(
    const isf_segment_quats_t *q,
    const isf_anthro_t *a,
    isf_anchor_mode_t anchor_mode,
    isf_vec3_t anchor_world,
    float yaw_correction_rad
) {
    isf_skeleton_t sk;
    sk.valid = false;
    sk.body_heading_rad = 0.0f;
    sk.trunk_pitch_rad = 0.0f;
    sk.trunk_roll_rad = 0.0f;
    sk.swing_foot_clearance_m = 0.0f;
    if (!isf_quats_valid(q) || !isf_finite3(anchor_world) || !isfinite(yaw_correction_rad)) {
        return sk;
    }

    isf_quat_t qc = isf_qyaw(yaw_correction_rad);
    isf_quat_t qp = isf_qmul(qc, isf_qnormed(q->pelvis));
    isf_quat_t qt = q->has_trunk ? isf_qmul(qc, isf_qnormed(q->trunk)) : qp;
    isf_quat_t qlt = isf_qmul(qc, isf_qnormed(q->l_thigh));
    isf_quat_t qls = isf_qmul(qc, isf_qnormed(q->l_shank));
    isf_quat_t qlf = isf_qmul(qc, isf_qnormed(q->l_foot));
    isf_quat_t qrt = isf_qmul(qc, isf_qnormed(q->r_thigh));
    isf_quat_t qrs = isf_qmul(qc, isf_qnormed(q->r_shank));
    isf_quat_t qrf = isf_qmul(qc, isf_qnormed(q->r_foot));

    float hw = 0.5f * a->pelvis_width_m;
    isf_vec3_t p_rel = {0.0f, 0.0f, 0.0f};
    isf_vec3_t tr_rel = isf_qrot(qt, (isf_vec3_t){0.0f, 0.0f, a->trunk_len_m});

    isf_vec3_t lh_rel = isf_qrot(qp, (isf_vec3_t){0.0f, hw, 0.0f});
    isf_vec3_t lk_rel = isf_vadd(lh_rel, isf_qrot(qlt, (isf_vec3_t){0.0f, 0.0f, -a->thigh_len_m}));
    isf_vec3_t la_rel = isf_vadd(lk_rel, isf_qrot(qls, (isf_vec3_t){0.0f, 0.0f, -a->shank_len_m}));
    isf_vec3_t lf_rel = isf_vadd(la_rel, isf_qrot(qlf, (isf_vec3_t){0.0f, 0.0f, -a->ankle_height_m}));

    isf_vec3_t rh_rel = isf_qrot(qp, (isf_vec3_t){0.0f, -hw, 0.0f});
    isf_vec3_t rk_rel = isf_vadd(rh_rel, isf_qrot(qrt, (isf_vec3_t){0.0f, 0.0f, -a->thigh_len_m}));
    isf_vec3_t ra_rel = isf_vadd(rk_rel, isf_qrot(qrs, (isf_vec3_t){0.0f, 0.0f, -a->shank_len_m}));
    isf_vec3_t rf_rel = isf_vadd(ra_rel, isf_qrot(qrf, (isf_vec3_t){0.0f, 0.0f, -a->ankle_height_m}));

    isf_vec3_t anc_rel;
    if (anchor_mode == ISF_ANCHOR_LEFT_FOOT) {
        anc_rel = lf_rel;
    } else if (anchor_mode == ISF_ANCHOR_RIGHT_FOOT) {
        anc_rel = rf_rel;
    } else if (anchor_mode == ISF_ANCHOR_PELVIS_FREE) {
        anc_rel = p_rel;
    } else {
        anc_rel = isf_vlerp(lf_rel, rf_rel, 0.5f);
    }

    isf_vec3_t sh = isf_vsub(anchor_world, anc_rel);
    sk.pelvis = isf_vadd(p_rel, sh);
    sk.trunk = isf_vadd(tr_rel, sh);
    sk.l_hip = isf_vadd(lh_rel, sh);
    sk.l_knee = isf_vadd(lk_rel, sh);
    sk.l_ankle = isf_vadd(la_rel, sh);
    sk.l_foot = isf_vadd(lf_rel, sh);
    sk.r_hip = isf_vadd(rh_rel, sh);
    sk.r_knee = isf_vadd(rk_rel, sh);
    sk.r_ankle = isf_vadd(ra_rel, sh);
    sk.r_foot = isf_vadd(rf_rel, sh);

    isf_vec3_t hat = isf_vlerp(sk.pelvis, sk.trunk, 0.50f);
    isf_vec3_t lt = isf_vlerp(sk.l_hip, sk.l_knee, 0.433f);
    isf_vec3_t rt = isf_vlerp(sk.r_hip, sk.r_knee, 0.433f);
    isf_vec3_t ls = isf_vlerp(sk.l_knee, sk.l_ankle, 0.433f);
    isf_vec3_t rs = isf_vlerp(sk.r_knee, sk.r_ankle, 0.433f);

    sk.com.x = 0.678f * hat.x + 0.100f * (lt.x + rt.x) + 0.0465f * (ls.x + rs.x) + 0.0145f * (sk.l_foot.x + sk.r_foot.x);
    sk.com.y = 0.678f * hat.y + 0.100f * (lt.y + rt.y) + 0.0465f * (ls.y + rs.y) + 0.0145f * (sk.l_foot.y + sk.r_foot.y);
    sk.com.z = 0.678f * hat.z + 0.100f * (lt.z + rt.z) + 0.0465f * (ls.z + rs.z) + 0.0145f * (sk.l_foot.z + sk.r_foot.z);

    float pr = 0.0f, pp = 0.0f, py = 0.0f, ty = 0.0f;
    isf_q_to_rpy(qp, &pr, &pp, &py);
    sk.body_heading_rad = py;
    isf_q_to_rpy(qt, &sk.trunk_roll_rad, &sk.trunk_pitch_rad, &ty);

    if (anchor_mode == ISF_ANCHOR_LEFT_FOOT) {
        sk.swing_foot_clearance_m = sk.r_foot.z - anchor_world.z;
    } else if (anchor_mode == ISF_ANCHOR_RIGHT_FOOT) {
        sk.swing_foot_clearance_m = sk.l_foot.z - anchor_world.z;
    } else {
        sk.swing_foot_clearance_m = 0.0f;
    }
    sk.valid = true;
    return sk;
}

static inline isf_output_t isf_update(isf_estimator_t *est, const isf_sample_t *s) {
    isf_output_t out;
    out.valid = false;
    out.motion_state = ISF_MOTION_FAULT_INVALID_IMU;
    out.vio_status = ISF_VIO_NONE;
    out.anchor_mode = est->prev_anchor;
    out.com_world_vel = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    out.xcom_world_x = est->prev_com.x;
    out.xcom_world_y = est->prev_com.y;
    out.mos_ap_m = 0.0f;
    out.mos_ml_m = 0.0f;
    out.body_heading_rad = 0.0f;
    out.yaw_bias_rad_s = est->yaw_bias_rad_s;
    out.cumulative_distance_m = est->cumulative_distance_m;
    out.skeleton.valid = false;

    if (!isfinite(s->t_s) || !isfinite(s->floor_z_m) || !isf_finite3(s->pelvis_gyro_rad_s) ||
        !isf_quats_valid(&s->quats)) {
        return out;
    }

    float dt = est->initialized ? (s->t_s - est->prev_t_s) : 0.0f;
    if (dt < 0.0f) {
        dt = 0.0f;
    }

    isf_anchor_mode_t am;
    if (s->left_in_stance && s->right_in_stance) {
        am = ISF_ANCHOR_DOUBLE_SUPPORT;
    } else if (s->left_in_stance) {
        am = ISF_ANCHOR_LEFT_FOOT;
    } else if (s->right_in_stance) {
        am = ISF_ANCHOR_RIGHT_FOOT;
    } else {
        am = ISF_ANCHOR_PELVIS_FREE;
    }

    float gnorm = sqrtf(
        s->pelvis_gyro_rad_s.x * s->pelvis_gyro_rad_s.x +
        s->pelvis_gyro_rad_s.y * s->pelvis_gyro_rad_s.y +
        s->pelvis_gyro_rad_s.z * s->pelvis_gyro_rad_s.z
    );
    if (est->initialized && s->left_in_stance && s->right_in_stance && gnorm <= est->cfg.zaru_gyro_thresh_rad_s) {
        est->zaru_dwell_s += dt;
        if (est->zaru_dwell_s >= est->cfg.zaru_min_dwell_s) {
            float a = est->cfg.zaru_bias_alpha;
            float b = (1.0f - a) * est->yaw_bias_rad_s + a * s->pelvis_gyro_rad_s.z;
            if (b > est->cfg.max_yaw_bias_rad_s) b = est->cfg.max_yaw_bias_rad_s;
            if (b < -est->cfg.max_yaw_bias_rad_s) b = -est->cfg.max_yaw_bias_rad_s;
            est->yaw_bias_rad_s = b;
        }
    } else {
        est->zaru_dwell_s = 0.0f;
    }

    if (est->initialized && dt > 0.0f) {
        est->yaw_correction_rad = isf_wrap_angle(est->yaw_correction_rad - est->yaw_bias_rad_s * dt);
    }

    if (!est->initialized) {
        est->anchor_world = (isf_vec3_t){0.0f, 0.0f, s->floor_z_m};
    } else if (am != est->prev_anchor) {
        if (am == ISF_ANCHOR_LEFT_FOOT) {
            est->anchor_world = (isf_vec3_t){est->l_foot_world.x, est->l_foot_world.y, s->floor_z_m};
        } else if (am == ISF_ANCHOR_RIGHT_FOOT) {
            est->anchor_world = (isf_vec3_t){est->r_foot_world.x, est->r_foot_world.y, s->floor_z_m};
        } else if (am == ISF_ANCHOR_DOUBLE_SUPPORT) {
            est->anchor_world = (isf_vec3_t){
                0.5f * (est->l_foot_world.x + est->r_foot_world.x),
                0.5f * (est->l_foot_world.y + est->r_foot_world.y),
                s->floor_z_m
            };
        } else {
            est->anchor_world = est->pelvis_world;
        }
    }

    isf_skeleton_t sk = isf_reconstruct_skeleton(&s->quats, &est->anthro, am, est->anchor_world, est->yaw_correction_rad);

    isf_vio_status_t vs = ISF_VIO_NONE;
    if (s->ext_pose.present) {
        if (!isf_finite3(s->ext_pose.pos_world_m) || !isfinite(s->ext_pose.yaw_rad) ||
            !isfinite(s->ext_pose.age_ms) || !isfinite(s->ext_pose.confidence)) {
            vs = ISF_VIO_REJECTED_OUTLIER;
        } else if (s->ext_pose.age_ms < 0.0f || s->ext_pose.age_ms > est->cfg.max_vio_age_ms) {
            vs = ISF_VIO_STALE_DROPOUT;
        } else if (s->ext_pose.confidence < est->cfg.min_vio_confidence) {
            vs = ISF_VIO_LOW_CONFIDENCE;
        } else {
            isf_vec3_t perr = isf_vsub(s->ext_pose.pos_world_m, sk.pelvis);
            float pn = sqrtf(perr.x * perr.x + perr.y * perr.y + perr.z * perr.z);
            float yerr = isf_wrap_angle(s->ext_pose.yaw_rad - sk.body_heading_rad);
            if (pn > est->cfg.max_vio_pos_residual_m || fabsf(yerr) > est->cfg.max_vio_yaw_residual_rad) {
                vs = ISF_VIO_REJECTED_OUTLIER;
            } else {
                float pa = est->cfg.vio_pos_alpha;
                float ya = est->cfg.vio_yaw_alpha;
                est->anchor_world.x += pa * perr.x;
                est->anchor_world.y += pa * perr.y;
                est->anchor_world.z += pa * perr.z;
                est->yaw_correction_rad = isf_wrap_angle(est->yaw_correction_rad + ya * yerr);
                sk = isf_reconstruct_skeleton(&s->quats, &est->anthro, am, est->anchor_world, est->yaw_correction_rad);
                vs = ISF_VIO_ACCEPTED;
            }
        }
    }

    if (!est->initialized) {
        est->com_vel_ema = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    } else {
        float dx = sk.pelvis.x - est->prev_pelvis_x;
        float dy = sk.pelvis.y - est->prev_pelvis_y;
        est->cumulative_distance_m += sqrtf(dx * dx + dy * dy);
        if (dt > 1e-6f) {
            float av = 0.45f;
            est->com_vel_ema.x = (1.0f - av) * est->com_vel_ema.x + av * (sk.com.x - est->prev_com.x) / dt;
            est->com_vel_ema.y = (1.0f - av) * est->com_vel_ema.y + av * (sk.com.y - est->prev_com.y) / dt;
            est->com_vel_ema.z = (1.0f - av) * est->com_vel_ema.z + av * (sk.com.z - est->prev_com.z) / dt;
        }
    }

    float eff_h = sk.com.z - s->floor_z_m;
    if (eff_h < 0.35f) eff_h = 0.35f;
    float omega0 = sqrtf(ISF_G_ACCEL / eff_h);
    float xcom_x = sk.com.x + est->com_vel_ema.x / omega0;
    float xcom_y = sk.com.y + est->com_vel_ema.y / omega0;

    float ch = cosf(sk.body_heading_rad);
    float sh = sinf(sk.body_heading_rad);
    float dx_x = xcom_x - sk.pelvis.x;
    float dy_x = xcom_y - sk.pelvis.y;
    float xcom_ap = dx_x * ch + dy_x * sh;
    float xcom_ml = -dx_x * sh + dy_x * ch;
    float vel_ap = est->com_vel_ema.x * ch + est->com_vel_ema.y * sh;

    float lf_ap = (sk.l_foot.x - sk.pelvis.x) * ch + (sk.l_foot.y - sk.pelvis.y) * sh;
    float lf_ml = -(sk.l_foot.x - sk.pelvis.x) * sh + (sk.l_foot.y - sk.pelvis.y) * ch;
    float rf_ap = (sk.r_foot.x - sk.pelvis.x) * ch + (sk.r_foot.y - sk.pelvis.y) * sh;
    float rf_ml = -(sk.r_foot.x - sk.pelvis.x) * sh + (sk.r_foot.y - sk.pelvis.y) * ch;

    float ap_min = lf_ap, ap_max = lf_ap, ml_min = lf_ml, ml_max = lf_ml;
    if (am == ISF_ANCHOR_RIGHT_FOOT) {
        ap_min = rf_ap; ap_max = rf_ap; ml_min = rf_ml; ml_max = rf_ml;
    } else if (am != ISF_ANCHOR_LEFT_FOOT) {
        ap_min = (lf_ap < rf_ap) ? lf_ap : rf_ap;
        ap_max = (lf_ap > rf_ap) ? lf_ap : rf_ap;
        ml_min = (lf_ml < rf_ml) ? lf_ml : rf_ml;
        ml_max = (lf_ml > rf_ml) ? lf_ml : rf_ml;
    }
    ap_min -= 0.25f * est->anthro.foot_len_m;
    ap_max += 0.75f * est->anthro.foot_len_m;
    ml_min -= 0.50f * est->anthro.foot_width_m;
    ml_max += 0.50f * est->anthro.foot_width_m;

    float mos_ap = ((xcom_ap - ap_min) < (ap_max - xcom_ap)) ? (xcom_ap - ap_min) : (ap_max - xcom_ap);
    float mos_ml = ((xcom_ml - ml_min) < (ml_max - xcom_ml)) ? (xcom_ml - ml_min) : (ml_max - xcom_ml);
    float fwd_exc = xcom_ap - ap_max;
    float back_exc = ap_min - xcom_ap;
    float yr = s->pelvis_gyro_rad_s.z - est->yaw_bias_rad_s;

    isf_motion_state_t ms = ISF_MOTION_STANDING_STILL;
    float ml_thresh = (am == ISF_ANCHOR_DOUBLE_SUPPORT) ? -0.05f : -0.22f;
    if (sk.trunk_pitch_rad > 0.60f || (fwd_exc > 0.08f && vel_ap > 0.15f)) {
        ms = ISF_MOTION_FALL_RISK_FORWARD;
    } else if (sk.trunk_pitch_rad < -0.45f || (back_exc > 0.08f && vel_ap < -0.15f)) {
        ms = ISF_MOTION_FALL_RISK_BACKWARD;
    } else if (fabsf(sk.trunk_roll_rad) > 0.45f) {
        ms = ISF_MOTION_FALL_RISK_LATERAL;
    } else if (mos_ml < ml_thresh && am != ISF_ANCHOR_PELVIS_FREE) {
        ms = ISF_MOTION_LATERAL_SWAY_INSTABILITY;
    } else if (est->com_vel_ema.z > 0.20f) {
        ms = ISF_MOTION_SIT_TO_STAND;
    } else if (est->com_vel_ema.z < -0.20f) {
        ms = ISF_MOTION_STAND_TO_SIT;
    } else if (yr > 0.35f) {
        ms = ISF_MOTION_TURNING_LEFT;
    } else if (yr < -0.35f) {
        ms = ISF_MOTION_TURNING_RIGHT;
    } else if (hypotf(est->com_vel_ema.x, est->com_vel_ema.y) > 0.12f) {
        ms = ISF_MOTION_LEVEL_WALKING;
    }

    est->initialized = true;
    est->prev_t_s = s->t_s;
    est->prev_anchor = am;
    est->l_foot_world = sk.l_foot;
    est->r_foot_world = sk.r_foot;
    est->pelvis_world = sk.pelvis;
    est->prev_pelvis_x = sk.pelvis.x;
    est->prev_pelvis_y = sk.pelvis.y;
    est->prev_com = sk.com;

    out.skeleton = sk;
    out.com_world_vel = est->com_vel_ema;
    out.xcom_world_x = xcom_x;
    out.xcom_world_y = xcom_y;
    out.mos_ap_m = mos_ap;
    out.mos_ml_m = mos_ml;
    out.body_heading_rad = sk.body_heading_rad;
    out.yaw_bias_rad_s = est->yaw_bias_rad_s;
    out.cumulative_distance_m = est->cumulative_distance_m;
    out.anchor_mode = am;
    out.vio_status = vs;
    out.motion_state = ms;
    out.valid = true;
    return out;
}

#ifdef __cplusplus
}
#endif

#endif
"""

_CPP20_HEADER = r"""#ifndef IMU_SPATIAL_FRAME_ESTIMATOR_HPP
#define IMU_SPATIAL_FRAME_ESTIMATOR_HPP

#include "imu_spatial_frame_estimator.h"

namespace gait_robotics {

class MultiImuSpatialFrameEstimator {
public:
    explicit MultiImuSpatialFrameEstimator(
        isf_anthro_t anthro = isf_default_anthro(),
        isf_cfg_t cfg = isf_default_cfg()
    ) noexcept {
        isf_init(&state_, anthro, cfg);
    }

    void reset() noexcept {
        isf_init(&state_, state_.anthro, state_.cfg);
    }

    [[nodiscard]] isf_output_t update(const isf_sample_t& sample) noexcept {
        return isf_update(&state_, &sample);
    }

    [[nodiscard]] static isf_skeleton_t reconstruct_skeleton(
        const isf_segment_quats_t& q,
        const isf_anthro_t& anthro,
        isf_anchor_mode_t anchor_mode,
        isf_vec3_t anchor_world,
        float yaw_correction_rad = 0.0f
    ) noexcept {
        return isf_reconstruct_skeleton(&q, &anthro, anchor_mode, anchor_world, yaw_correction_rad);
    }

    [[nodiscard]] float yaw_bias_rad_s() const noexcept { return state_.yaw_bias_rad_s; }
    [[nodiscard]] float cumulative_distance_m() const noexcept { return state_.cumulative_distance_m; }

private:
    isf_estimator_t state_{};
};

}  // namespace gait_robotics

#endif
"""


def render_c99_header() -> str:
    """Return zero-heap ISO C99 firmware header."""
    return _C99_HEADER


def render_cpp20_header() -> str:
    """Return zero-heap C++20 firmware wrapper header."""
    return _CPP20_HEADER


def export_firmware_headers(out_dir: pathlib.Path) -> dict[str, str]:
    """Write C99 (.h) and C++20 (.hpp) headers to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    h_path = out_dir / "imu_spatial_frame_estimator.h"
    hpp_path = out_dir / "imu_spatial_frame_estimator.hpp"
    h_path.write_text(render_c99_header(), encoding="utf-8")
    hpp_path.write_text(render_cpp20_header(), encoding="utf-8")
    return {"c99_header": str(h_path), "cpp20_header": str(hpp_path)}


# ---------------------------------------------------------------------------
# 7. Synthetic Demo Scenario & CLI
# ---------------------------------------------------------------------------


def run_demo() -> dict[str, Any]:
    """Simulate calibration + 4 straight steps + 90-deg left turn + VIO fusion."""
    # 1. Sensor-to-segment calibration with rotated IMU (roll=18°, pitch=-12°, yaw=35°)
    r_true_bs = quat_to_rotmat(quat_conj(quat_from_rpy(math.radians(18), math.radians(-12), math.radians(35))))
    static_acc = [mat3_mul_vec(r_true_bs, (0.0, 0.0, G_ACCEL)) for _ in range(20)]
    func_gyro = [
        mat3_mul_vec(r_true_bs, (0.0, 1.8 * math.sin(0.25 * i), 0.0))
        for i in range(40)
    ]
    cal = calibrate_sensor_to_segment(static_acc, func_gyro, mediolateral_hint_b=mat3_mul_vec(r_true_bs, (0.0, 1.0, 0.0)))

    # 2. Multi-step walk + 90 deg left turn
    est = MultiImuSpatialEstimator()
    dt = 0.02
    t = 0.0
    heading = 0.0
    states: list[str] = []
    vio_accepted = 0
    vio_rejected = 0
    last_out: SpatialStateEstimate | None = None

    # Initial quiet standing (0.6 s) for ZARU with 0.012 rad/s gyro bias
    for _ in range(30):
        q = make_anatomical_pose_quats(heading_rad=heading)
        last_out = est.update(SpatialImuSample(t, q, True, True, (0.0, 0.0, 0.012)))
        states.append(last_out.motion_state)
        t += dt

    # 6 alternating gait steps (first 3 straight, last 3 turning left +30° each)
    for step_idx in range(6):
        left_swing = (step_idx % 2 == 0)
        turn_step = math.radians(30.0) if step_idx >= 3 else 0.0
        n_frames = 25
        for k in range(n_frames):
            frac = k / float(n_frames - 1)
            swing_bell = math.sin(math.pi * frac)
            hip_sw = -0.22 + 0.44 * frac
            knee_sw = 0.45 * swing_bell
            hip_st = 0.22 - 0.44 * frac
            heading += turn_step / float(n_frames)
            yaw_rate = (turn_step / (n_frames * dt)) + 0.012
            if left_swing:
                q = make_anatomical_pose_quats(
                    l_hip_flex_rad=hip_sw,
                    l_knee_flex_rad=knee_sw,
                    r_hip_flex_rad=hip_st,
                    heading_rad=heading,
                )
                l_st, r_st = False, True
            else:
                q = make_anatomical_pose_quats(
                    l_hip_flex_rad=hip_st,
                    r_hip_flex_rad=hip_sw,
                    r_knee_flex_rad=knee_sw,
                    heading_rad=heading,
                )
                l_st, r_st = True, False

            ext = None
            if step_idx == 2 and k == 10 and last_out is not None:
                ext = ExternalPoseUpdate(
                    pos_world_m=(last_out.pelvis_world_pos[0] + 0.06, last_out.pelvis_world_pos[1], last_out.pelvis_world_pos[2]),
                    yaw_rad=heading,
                    age_ms=35.0,
                    confidence=0.92,
                )
            elif step_idx == 4 and k == 10 and last_out is not None:
                ext = ExternalPoseUpdate(
                    pos_world_m=(last_out.pelvis_world_pos[0] + 3.0, last_out.pelvis_world_pos[1], last_out.pelvis_world_pos[2]),
                    yaw_rad=heading,
                    age_ms=35.0,
                    confidence=0.92,
                )

            last_out = est.update(SpatialImuSample(t, q, l_st, r_st, (0.0, 0.0, yaw_rate), external_pose=ext))
            states.append(last_out.motion_state)
            if last_out.vio_gate_status == "ACCEPTED":
                vio_accepted += 1
            elif last_out.vio_gate_status == "REJECTED_OUTLIER":
                vio_rejected += 1
            t += dt

    assert last_out is not None
    return {
        "calibration_mode": cal.calibration_mode,
        "calibration_valid": cal.valid,
        "gyro_axis_confidence": round(cal.gyro_axis_confidence, 4),
        "frames_processed": len(states),
        "final_pelvis_world_m": [round(c, 4) for c in last_out.pelvis_world_pos],
        "final_heading_deg": round(math.degrees(last_out.body_heading_rad), 2),
        "cumulative_distance_m": round(last_out.cumulative_distance_m, 4),
        "net_displacement_m": round(last_out.net_displacement_m, 4),
        "estimated_yaw_bias_rad_s": round(last_out.yaw_bias_rad_s, 5),
        "vio_accepted_count": vio_accepted,
        "vio_rejected_count": vio_rejected,
        "unique_motion_states": sorted(set(states)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-IMU 3D spatial frame, skeleton, ZARU & VIO estimator")
    parser.add_argument("--demo", action="store_true", help="Run calibration + walk + 90-deg turn demo")
    parser.add_argument("--out-dir", type=pathlib.Path, default=None, help="Export JSON summary + C99/C++20 headers")
    args = parser.parse_args()

    summary: dict[str, Any] = {}
    if args.demo or args.out_dir is None:
        summary = run_demo()
        print(json.dumps(summary, indent=2))
    if args.out_dir is not None:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        exported = export_firmware_headers(args.out_dir)
        if summary:
            sum_path = args.out_dir / "imu_spatial_frame_summary.json"
            sum_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            exported["summary_json"] = str(sum_path)
        print(json.dumps(exported, indent=2))


if __name__ == "__main__":
    main()
