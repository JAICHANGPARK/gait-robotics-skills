#!/usr/bin/env python3
"""Multi-IMU 3D Spatial Frame, Sensor-to-Segment Calibration, Whole-Body
Skeleton/CoM/XCoM, Stance-Anchored 3D Odometry & Optional Layer-1 VIO Fusion.

Skill #1 (`gait-robotics-algorithms`) — Python 3 standard library only.
World / anatomical coordinate convention (ISB / REP-103 right-handed):
  +X: forward (anterior), +Y: left (medial-lateral), +Z: up (superior).
Quaternion convention: Hamilton [w, x, y, z].

Anatomical sign conventions (right-hand rule around world/body axes):
  * Pitch around +Y (left):
      - Upward trunk [0, 0, +L]: forward lean +theta -> pitch_y = +theta (x' = +L sin theta).
      - Downward leg [0, 0, -L]: forward flexion +phi -> pitch_y = -phi (x' = +L sin phi).
      - Knee flexion +psi (shank bends backward wrt thigh): pitch_y = +psi.
      - Ankle dorsiflexion +delta (toes pull upward): pitch_y = -delta.
  * Roll around +X (forward):
      - Left hip abduction (+alpha, leg swings left +Y): roll_x = +alpha.
      - Right hip abduction (+alpha, leg swings right -Y): roll_x = -alpha.
      - Left ankle inversion (+beta, sole turns medially -Y): roll_x = -beta.
      - Right ankle inversion (+beta, sole turns medially +Y): roll_x = +beta.

Theoretical foundations:
  1. Static gravity + deterministic N x N symmetric Jacobi PCA (R_sb).
  2. Markley (2007) exact 4x4 SO(3) quaternion averaging (order/sign invariant).
  3. Exact SO(3) parent->child kinematic chain & Cardan relative joint extractor.
  4. True 3D heel/toe landmarks, Winter (2009) anatomical foot CoM & true MTC.
  5. Andrew's monotone-chain 2D convex hull support polygon & signed MoS.
  6. 3-axis ZARU gyro bias, world-frame omega_W & sampling-rate-invariant Allan drift.
  7. Gimbal-safe BMM350 tilt compensation + world-North heading alignment + EMI gate.
  8. Optional Layer-1 bounded VIO / RGB-D / UWB fusion + zero-heap C99/C++20 codegen.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import asdict, dataclass
from typing import Any

G_ACCEL = 9.80665

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Quat = tuple[float, float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]


# ---------------------------------------------------------------------------
# 1. Quaternion, Rotation Matrix, Vector Math & Symmetric Jacobi Eigensolver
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
    """ZYX world quaternion consistent with right-hand rule around +Y (left)."""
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


def _jacobi_eig_sym(mat: list[list[float]], max_iter: int = 80, tol: float = 1e-14) -> tuple[list[float], list[tuple[float, ...]]]:
    """Exact deterministic Jacobi eigensolver for any real symmetric N x N matrix.

    Returns eigenvalues sorted descending and corresponding unit eigenvectors.
    """
    n = len(mat)
    a = [row[:] for row in mat]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for _ in range(max_iter):
        p, q = 0, 1
        max_val = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                val = abs(a[i][j])
                if val > max_val:
                    max_val = val
                    p, q = i, j
        if max_val < tol:
            break

        diff = a[q][q] - a[p][p]
        if abs(diff) < 1e-15:
            theta = 0.25 * math.pi if a[p][q] >= 0.0 else -0.25 * math.pi
            c = math.cos(theta)
            s = math.sin(theta)
        else:
            tau = diff / (2.0 * a[p][q])
            t = math.copysign(1.0 / (abs(tau) + math.sqrt(1.0 + tau * tau)), tau)
            c = 1.0 / math.sqrt(1.0 + t * t)
            s = t * c

        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        a[p][p] = c * c * app - 2.0 * s * c * apq + s * s * aqq
        a[q][q] = s * s * app + 2.0 * s * c * apq + c * c * aqq
        a[p][q] = 0.0
        a[q][p] = 0.0
        for r in range(n):
            if r == p or r == q:
                continue
            arp, arq = a[r][p], a[r][q]
            a[r][p] = c * arp - s * arq
            a[p][r] = a[r][p]
            a[r][q] = s * arp + c * arq
            a[q][r] = a[r][q]

        for k in range(n):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq

    pairs: list[tuple[float, tuple[float, ...]]] = []
    for i in range(n):
        col = [v[k][i] for k in range(n)]
        cn = math.sqrt(sum(x * x for x in col))
        u = tuple(x / cn for x in col) if cn > 1e-15 else tuple(1.0 if k == i else 0.0 for k in range(n))
        pairs.append((a[i][i], u))
    pairs.sort(key=lambda item: item[0], reverse=True)
    return [item[0] for item in pairs], [item[1] for item in pairs]


def _jacobi_eig_sym3(mat: list[list[float]], max_iter: int = 40) -> tuple[list[float], list[Vec3]]:
    """Convenience 3x3 wrapper around _jacobi_eig_sym."""
    vals, vecs = _jacobi_eig_sym(mat, max_iter=max_iter)
    return vals, [(u[0], u[1], u[2]) for u in vecs]


def apply_sensor_to_segment_vec(v_s: Vec3, r_sb: Mat3) -> Vec3:
    """Transform a vector measured in sensor frame S into anatomical body frame B (v_B = R_SB * v_S)."""
    return mat3_mul_vec(r_sb, v_s)


def apply_sensor_to_segment_orientation(q_ws_raw: Quat, q_sb: Quat) -> Quat:
    """Recover world-to-segment orientation q_WB from raw world-to-sensor q_WS and R_SB quaternion q_SB.

    Since v_W = R_WS v_S = R_WS R_SB^T v_B, we have q_WB = q_WS (*) conj(q_SB).
    """
    return quat_normalize(quat_mul(quat_normalize(q_ws_raw), quat_conj(quat_normalize(q_sb))))


# ---------------------------------------------------------------------------
# 2. 2D Convex Hull & Signed Distance to Support Polygon (Andrew's Monotone Chain)
# ---------------------------------------------------------------------------


def _cross_2d(o: Vec2, a: Vec2, b: Vec2) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _convex_hull_2d(points: list[Vec2]) -> list[Vec2]:
    """Return CCW 2D convex hull vertices (Andrew's monotone chain)."""
    pts = sorted(set((round(p[0], 12), round(p[1], 12)) for p in points))
    if len(pts) <= 2:
        return pts
    lower: list[Vec2] = []
    for p in pts:
        while len(lower) >= 2 and _cross_2d(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: list[Vec2] = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross_2d(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _point_to_segment_dist(p: Vec2, a: Vec2, b: Vec2) -> float:
    abx = b[0] - a[0]
    aby = b[1] - a[1]
    len_sq = abx * abx + aby * aby
    if len_sq < 1e-18:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = ((p[0] - a[0]) * abx + (p[1] - a[1]) * aby) / len_sq
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - (a[0] + t * abx), p[1] - (a[1] + t * aby))


def signed_dist_to_convex_polygon(p: Vec2, hull_ccw: list[Vec2]) -> float:
    """Exact signed Euclidean distance from 2D point p to CCW convex hull boundary.

    Returns > 0 strictly inside, 0 on boundary, < 0 strictly outside.
    """
    n = len(hull_ccw)
    if n == 0:
        return 0.0
    if n == 1:
        return -math.hypot(p[0] - hull_ccw[0][0], p[1] - hull_ccw[0][1])
    if n == 2:
        return -_point_to_segment_dist(p, hull_ccw[0], hull_ccw[1])
    inside = True
    min_dist = float("inf")
    for i in range(n):
        a = hull_ccw[i]
        b = hull_ccw[(i + 1) % n]
        if _cross_2d(a, b, p) < -1e-12:
            inside = False
        d = _point_to_segment_dist(p, a, b)
        if d < min_dist:
            min_dist = d
    return min_dist if inside else -min_dist


# ---------------------------------------------------------------------------
# 3. Data Structures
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
    bmm350_mag_ut: Vec3 | None = None
    motor_current_a: float = 0.0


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
    mag_ref_field_ut: float = 50.0
    mag_ref_dip_deg: float = 54.0
    mag_max_norm_err_frac: float = 0.20
    mag_max_dip_err_deg: float = 12.0
    mag_max_motor_current_a: float = 15.0
    mag_yaw_alpha: float = 0.05
    mag_world_north_yaw_rad: float = 0.0


@dataclass(frozen=True)
class SpatialStateEstimate:
    t_s: float
    skeleton: WorldSkeletonFrame | None
    pelvis_world_pos: Vec3
    com_world_pos: Vec3
    com_world_vel: Vec3
    xcom_world_xy: Vec2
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
    mag_gate_status: str = "NONE"
    mos_polygon_m: float = 0.0


@dataclass(frozen=True)
class ClusterFusionResult:
    quat: Quat
    inlier_count: int
    outlier_count: int
    max_spread_deg: float
    valid: bool


@dataclass(frozen=True)
class Bmm350MagGateResult:
    heading_rad: float
    field_norm_ut: float
    dip_deg: float
    status: str
    valid: bool


HARDWARE_IMU_PRESETS: dict[str, dict[str, Any]] = {
    "EXO_7IMU_LOGICAL": {
        "physical_imu_count": 7,
        "logical_node_count": 7,
        "boards": {
            "waist_backpack": "PelvicHub-8L (ICM-42688-P + BMM350, 9-axis)",
            "hip_lr": "2x JointRing-6L representative hip cluster (L/R)",
            "knee_lr": "2x JointRing-6L knee driver PCB (L/R)",
            "ankle_foot_lr": "2x FootGRF-4L or ankle JointRing-6L (L/R)",
        },
        "has_separate_trunk_imu": False,
        "has_bmm350": True,
    },
    "EXO_15IMU_REDUNDANT": {
        "physical_imu_count": 15,
        "logical_node_count": 7,
        "boards": {
            "waist_backpack": "1x PelvicHub-8L (ICM-42688-P + BMM350, 9-axis)",
            "hip_lr": "6x JointRing-6L (3-DOF cluster per side, Markley outlier-voted -> thigh)",
            "shank_lr": "2x knee + 4x proximal ankle JointRing-6L (Markley outlier-voted -> shank)",
            "foot_lr": "2x FootGRF-4L (dedicated distal foot orientation + 4-ch GRF)",
        },
        "has_separate_trunk_imu": False,
        "has_bmm350": True,
    },
    "GAITLITE_1IMU_2ENC": {
        "physical_imu_count": 1,
        "logical_node_count": 3,
        "boards": {
            "waist": "1x GaitLite-4L (ICM-42688-P + BMM350, 9-axis)",
            "hip_lr_encoders": "2x bilateral hip absolute encoders (L/R)",
        },
        "has_separate_trunk_imu": False,
        "has_bmm350": True,
    },
}


# ---------------------------------------------------------------------------
# 4. Markley (2007) SO(3) Cluster Averaging, BMM350 Gate & Hardware Presets
# ---------------------------------------------------------------------------


def _quat_geodesic_deg(a: Quat, b: Quat) -> float:
    dot = abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3])
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def fuse_redundant_imu_cluster(quats: list[Quat], max_outlier_deg: float = 8.0) -> ClusterFusionResult:
    """Fuse redundant segment-ring IMUs using outlier rejection + Markley (2007) SO(3) mean.

    Exact principal eigenvector of M = (1/N) * sum(q_i q_i^T):
      * Order-independent
      * Antipodal-invariant (q == -q)
      * Globally chordal-L2 optimal on SO(3)
    """
    valid_qs: list[Quat] = []
    for q in quats:
        if _is_finite_quat(q):
            qn = quat_norm(q)
            if 0.5 <= qn <= 1.5:
                valid_qs.append(quat_normalize(q))

    if not valid_qs:
        return ClusterFusionResult((1.0, 0.0, 0.0, 0.0), 0, len(quats), 0.0, False)
    if len(valid_qs) == 1:
        q0 = valid_qs[0]
        if q0[0] < 0.0:
            q0 = (-q0[0], -q0[1], -q0[2], -q0[3])
        return ClusterFusionResult(q0, 1, len(quats) - 1, 0.0, True)

    inliers: list[Quat] = []
    outliers = len(quats) - len(valid_qs)
    if len(valid_qs) >= 3:
        for i, qi in enumerate(valid_qs):
            dists = sorted(_quat_geodesic_deg(qi, qj) for j, qj in enumerate(valid_qs) if j != i)
            if len(dists) == 2:
                # 3-IMU majority vote: agrees with at least 1 peer within threshold
                peer_d = dists[0]
            else:
                mid = len(dists) // 2
                peer_d = 0.5 * (dists[mid - 1] + dists[mid]) if len(dists) % 2 == 0 else dists[mid]
            if peer_d <= max_outlier_deg:
                inliers.append(qi)
            else:
                outliers += 1
        if not inliers:
            return ClusterFusionResult(valid_qs[0], 0, len(quats), 180.0, False)
    else:
        inliers = list(valid_qs)

    # Markley (2007) 4x4 symmetric scatter matrix M = (1/N) * sum(q q^T)
    inv_n = 1.0 / float(len(inliers))
    m = [[0.0] * 4 for _ in range(4)]
    for q in inliers:
        for i in range(4):
            for j in range(4):
                m[i][j] += q[i] * q[j]
    for i in range(4):
        for j in range(4):
            m[i][j] *= inv_n

    _, eigvecs = _jacobi_eig_sym(m, max_iter=80, tol=1e-14)
    q_bar = eigvecs[0]
    if q_bar[0] < 0.0:
        q_bar = (-q_bar[0], -q_bar[1], -q_bar[2], -q_bar[3])
    fused = quat_normalize((q_bar[0], q_bar[1], q_bar[2], q_bar[3]))
    max_spread = max(_quat_geodesic_deg(fused, q) for q in inliers)
    return ClusterFusionResult(fused, len(inliers), outliers, max_spread, True)


def gate_bmm350_magnetometer_heading(
    mag_body_ut: Vec3,
    q_pelvis: Quat,
    ref_field_ut: float = 50.0,
    ref_dip_deg: float = 54.0,
    max_norm_err_frac: float = 0.20,
    max_dip_err_deg: float = 12.0,
    motor_current_a: float = 0.0,
    max_motor_current_a: float = 15.0,
    mag_world_north_yaw_rad: float = 0.0,
) -> Bmm350MagGateResult:
    """Gimbal-safe tilt-compensated BMM350 heading with world-North alignment & EMI gate.

    If magnetic North lies at world azimuth `mag_world_north_yaw_rad` (+CCW from world +X),
    world heading satisfies: heading_rad = wrap(atan2(-m_h.y, m_h.x) + mag_world_north_yaw_rad).
    """
    if (
        not _is_finite_vec3(mag_body_ut)
        or not _is_finite_quat(q_pelvis)
        or not math.isfinite(motor_current_a)
        or not math.isfinite(mag_world_north_yaw_rad)
    ):
        return Bmm350MagGateResult(0.0, 0.0, 0.0, "INVALID", False)
    if quat_norm(q_pelvis) < 0.5:
        return Bmm350MagGateResult(0.0, 0.0, 0.0, "INVALID", False)
    field_norm = _v_norm(mag_body_ut)
    if field_norm < 1e-3 or ref_field_ut <= 0.0:
        return Bmm350MagGateResult(0.0, field_norm, 0.0, "INVALID", False)

    # Exact yaw-removed tilt quaternion: q_rp = conj(Rz(yaw)) * q_pelvis = Ry(pitch) * Rx(roll)
    _, _, yaw = quat_to_rpy(q_pelvis)
    q_rp = quat_mul(quat_conj(quat_from_rpy(0.0, 0.0, yaw)), quat_normalize(q_pelvis))
    m_h = quat_rotate_vec(q_rp, mag_body_ut)
    horiz_norm = math.hypot(m_h[0], m_h[1])
    dip_deg = math.degrees(math.atan2(-m_h[2], horiz_norm))
    heading_rad = wrap_angle_rad(math.atan2(-m_h[1], m_h[0]) + mag_world_north_yaw_rad)

    if abs(motor_current_a) > max_motor_current_a:
        return Bmm350MagGateResult(heading_rad, field_norm, dip_deg, "REJECTED_MOTOR_EMI", False)
    if abs(field_norm - ref_field_ut) / ref_field_ut > max_norm_err_frac:
        return Bmm350MagGateResult(heading_rad, field_norm, dip_deg, "REJECTED_NORM_DISTURBANCE", False)
    if abs(dip_deg - ref_dip_deg) > max_dip_err_deg:
        return Bmm350MagGateResult(heading_rad, field_norm, dip_deg, "REJECTED_DIP_DISTURBANCE", False)
    return Bmm350MagGateResult(heading_rad, field_norm, dip_deg, "ACCEPTED", True)


def build_quats_from_exo_7imu(
    backpack_pelvis: Quat,
    l_hip_thigh: Quat,
    r_hip_thigh: Quat,
    l_knee_shank: Quat,
    r_knee_shank: Quat,
    l_ankle_foot: Quat,
    r_ankle_foot: Quat,
) -> SegmentQuaternions:
    """Build SegmentQuaternions from the 7-logical-node EXO layout (trunk=None -> pelvis fallback)."""
    return SegmentQuaternions(
        pelvis=backpack_pelvis,
        l_thigh=l_hip_thigh,
        l_shank=l_knee_shank,
        l_foot=l_ankle_foot,
        r_thigh=r_hip_thigh,
        r_shank=r_knee_shank,
        r_foot=r_ankle_foot,
        trunk=None,
    )


def build_quats_from_exo_15imu(
    pelvic_hub_q: Quat,
    l_hip_cluster_3: list[Quat],
    r_hip_cluster_3: list[Quat],
    l_knee_q: Quat,
    r_knee_q: Quat,
    l_ankle_cluster_2: list[Quat],
    r_ankle_cluster_2: list[Quat],
    l_foot_grf_q: Quat,
    r_foot_grf_q: Quat,
    max_outlier_deg: float = 8.0,
) -> tuple[SegmentQuaternions, dict[str, Any]]:
    """Build SegmentQuaternions from all 15 EXO-12DOF physical IMUs with kinematic separation.

    - 3-board hip clusters -> fused into thigh orientation (Markley outlier vote).
    - Rigid shank cluster (knee + 2 proximal ankle rings) -> fused into shank orientation.
    - Distal FootGRF-4L IMU -> kept separate as foot orientation (NEVER fused across flexing ankle).
    """
    lh = fuse_redundant_imu_cluster(l_hip_cluster_3, max_outlier_deg=max_outlier_deg)
    rh = fuse_redundant_imu_cluster(r_hip_cluster_3, max_outlier_deg=max_outlier_deg)
    ls = fuse_redundant_imu_cluster([l_knee_q, *l_ankle_cluster_2], max_outlier_deg=max_outlier_deg)
    rs = fuse_redundant_imu_cluster([r_knee_q, *r_ankle_cluster_2], max_outlier_deg=max_outlier_deg)
    l_foot_q = quat_normalize(l_foot_grf_q) if _is_finite_quat(l_foot_grf_q) and quat_norm(l_foot_grf_q) >= 0.5 else ls.quat
    r_foot_q = quat_normalize(r_foot_grf_q) if _is_finite_quat(r_foot_grf_q) and quat_norm(r_foot_grf_q) >= 0.5 else rs.quat

    quats = SegmentQuaternions(
        pelvis=pelvic_hub_q,
        l_thigh=lh.quat,
        l_shank=ls.quat,
        l_foot=l_foot_q,
        r_thigh=rh.quat,
        r_shank=rs.quat,
        r_foot=r_foot_q,
        trunk=None,
    )
    diag = {
        "preset": "EXO_15IMU_REDUNDANT",
        "l_hip_cluster": asdict(lh),
        "r_hip_cluster": asdict(rh),
        "l_shank_cluster": asdict(ls),
        "r_shank_cluster": asdict(rs),
        "l_ankle_foot_rel_angle_deg": round(_quat_geodesic_deg(ls.quat, l_foot_q), 3),
        "r_ankle_foot_rel_angle_deg": round(_quat_geodesic_deg(rs.quat, r_foot_q), 3),
        "total_outliers_rejected": lh.outlier_count + rh.outlier_count + ls.outlier_count + rs.outlier_count,
    }
    return quats, diag


def build_quats_from_gaitlite_1imu_2enc(
    waist_q: Quat,
    l_hip_enc_rad: float,
    r_hip_enc_rad: float,
    assumed_knee_coupling: float = 0.0,
) -> SegmentQuaternions:
    """Build SegmentQuaternions from GaitLite-W1 (1x waist 9-axis IMU + 2x hip encoders)."""
    _, _, yaw = quat_to_rpy(waist_q)
    q_level = quat_from_rpy(0.0, 0.0, yaw)
    l_thigh = quat_mul(waist_q, quat_from_rpy(0.0, -l_hip_enc_rad, 0.0))
    r_thigh = quat_mul(waist_q, quat_from_rpy(0.0, -r_hip_enc_rad, 0.0))
    l_shank = quat_mul(l_thigh, quat_from_rpy(0.0, assumed_knee_coupling * max(0.0, l_hip_enc_rad), 0.0))
    r_shank = quat_mul(r_thigh, quat_from_rpy(0.0, assumed_knee_coupling * max(0.0, r_hip_enc_rad), 0.0))
    return SegmentQuaternions(
        pelvis=waist_q,
        l_thigh=l_thigh,
        l_shank=l_shank,
        l_foot=q_level,
        r_thigh=r_thigh,
        r_shank=r_shank,
        r_foot=q_level,
        trunk=None,
    )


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
    l_hip_abd_rad: float = 0.0,
    r_hip_abd_rad: float = 0.0,
    l_ankle_inv_rad: float = 0.0,
    r_ankle_inv_rad: float = 0.0,
) -> SegmentQuaternions:
    """Construct exact SO(3) parent->child SegmentQuaternions from anatomical joint angles."""
    q_head = quat_from_rpy(0.0, 0.0, heading_rad)
    q_pelvis = quat_mul(q_head, quat_from_rpy(pelvis_rpy[0], pelvis_rpy[1], pelvis_rpy[2]))
    q_trunk = quat_mul(q_head, quat_from_rpy(trunk_roll_rad, trunk_lean_rad, 0.0))

    q_l_thigh = quat_mul(q_pelvis, quat_from_rpy(l_hip_abd_rad, -l_hip_flex_rad, 0.0))
    q_l_shank = quat_mul(q_l_thigh, quat_from_rpy(0.0, l_knee_flex_rad, 0.0))
    q_l_foot = quat_mul(q_l_shank, quat_from_rpy(-l_ankle_inv_rad, -l_ankle_df_rad, 0.0))

    q_r_thigh = quat_mul(q_pelvis, quat_from_rpy(-r_hip_abd_rad, -r_hip_flex_rad, 0.0))
    q_r_shank = quat_mul(q_r_thigh, quat_from_rpy(0.0, r_knee_flex_rad, 0.0))
    q_r_foot = quat_mul(q_r_shank, quat_from_rpy(r_ankle_inv_rad, -r_ankle_df_rad, 0.0))

    return SegmentQuaternions(
        pelvis=quat_normalize(q_pelvis),
        trunk=quat_normalize(q_trunk),
        l_thigh=quat_normalize(q_l_thigh),
        l_shank=quat_normalize(q_l_shank),
        l_foot=quat_normalize(q_l_foot),
        r_thigh=quat_normalize(q_r_thigh),
        r_shank=quat_normalize(q_r_shank),
        r_foot=quat_normalize(q_r_foot),
    )


def extract_anatomical_joint_angles(quats: SegmentQuaternions) -> dict[str, float]:
    """Extract exact relative SO(3) anatomical joint angles matching make_anatomical_pose_quats."""
    q_p = quat_normalize(quats.pelvis)
    q_lt = quat_normalize(quats.l_thigh)
    q_ls = quat_normalize(quats.l_shank)
    q_lf = quat_normalize(quats.l_foot)
    q_rt = quat_normalize(quats.r_thigh)
    q_rs = quat_normalize(quats.r_shank)
    q_rf = quat_normalize(quats.r_foot)

    lh_r, lh_p, _ = quat_to_rpy(quat_mul(quat_conj(q_p), q_lt))
    _, lk_p, _ = quat_to_rpy(quat_mul(quat_conj(q_lt), q_ls))
    la_r, la_p, _ = quat_to_rpy(quat_mul(quat_conj(q_ls), q_lf))

    rh_r, rh_p, _ = quat_to_rpy(quat_mul(quat_conj(q_p), q_rt))
    _, rk_p, _ = quat_to_rpy(quat_mul(quat_conj(q_rt), q_rs))
    ra_r, ra_p, _ = quat_to_rpy(quat_mul(quat_conj(q_rs), q_rf))

    return {
        "l_hip_flex_rad": -lh_p,
        "l_hip_abd_rad": lh_r,
        "l_knee_flex_rad": lk_p,
        "l_ankle_df_rad": -la_p,
        "l_ankle_inv_rad": -la_r,
        "r_hip_flex_rad": -rh_p,
        "r_hip_abd_rad": -rh_r,
        "r_knee_flex_rad": rk_p,
        "r_ankle_df_rad": -ra_p,
        "r_ankle_inv_rad": ra_r,
    }


# ---------------------------------------------------------------------------
# 5. Sensor-to-Segment Auto-Calibration (Static Gravity + Functional Gyro PCA)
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
        return SensorToSegmentCalibration(identity, (1.0, 0.0, 0.0, 0.0), 0.0, "INVALID", 0.0, False, "EMPTY_STATIC_ACCEL")
    if not all(_is_finite_vec3(s) for s in static_accel_samples):
        return SensorToSegmentCalibration(identity, (1.0, 0.0, 0.0, 0.0), 0.0, "INVALID", 0.0, False, "NON_FINITE_ACCEL")
    if not _is_finite_vec3(fallback_forward_hint_b):
        return SensorToSegmentCalibration(identity, (1.0, 0.0, 0.0, 0.0), 0.0, "INVALID", 0.0, False, "NON_FINITE_HINT")

    n_acc = float(len(static_accel_samples))
    a_mean: Vec3 = (
        sum(s[0] for s in static_accel_samples) / n_acc,
        sum(s[1] for s in static_accel_samples) / n_acc,
        sum(s[2] for s in static_accel_samples) / n_acc,
    )
    g_norm = _v_norm(a_mean)
    if abs(g_norm - G_ACCEL) > 2.5:
        return SensorToSegmentCalibration(identity, (1.0, 0.0, 0.0, 0.0), g_norm, "INVALID", 0.0, False, "GRAVITY_NORM_OUT_OF_RANGE")

    z_b_in_s = _v_normalize(a_mean)
    use_pca = False
    gyro_conf = 0.0
    if functional_gyro_samples and all(_is_finite_vec3(g) for g in functional_gyro_samples):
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
        fwd_proj = _v_sub(fallback_forward_hint_b, _v_scale(z_b_in_s, _v_dot(fallback_forward_hint_b, z_b_in_s)))
        if _v_norm(fwd_proj) < 1e-6:
            alt_hint: Vec3 = (0.0, 1.0, 0.0)
            fwd_proj = _v_sub(alt_hint, _v_scale(z_b_in_s, _v_dot(alt_hint, z_b_in_s)))
        x_b_in_s = _v_normalize(fwd_proj)
        y_b_in_s = _v_normalize(_v_cross(z_b_in_s, x_b_in_s))
        x_b_in_s = _v_normalize(_v_cross(y_b_in_s, z_b_in_s))
        mode = "STATIC_GRAVITY_ONLY"

    r_sb: Mat3 = (x_b_in_s, y_b_in_s, z_b_in_s)
    if mat3_det(r_sb) <= 0.999 or mat3_ortho_err(r_sb) >= 1e-6:
        return SensorToSegmentCalibration(identity, (1.0, 0.0, 0.0, 0.0), g_norm, "INVALID", gyro_conf, False, "ORTHONORMALITY_CHECK_FAILED")

    return SensorToSegmentCalibration(r_sb, rotmat_to_quat(r_sb), g_norm, mode, gyro_conf, True, "OK")


# ---------------------------------------------------------------------------
# 6. Whole-Body 3D World-Frame Skeleton, Heel/Toe MTC & Winter (2009) CoM
# ---------------------------------------------------------------------------


def _quats_valid(quats: SegmentQuaternions) -> bool:
    items = [quats.pelvis, quats.l_thigh, quats.l_shank, quats.l_foot, quats.r_thigh, quats.r_shank, quats.r_foot]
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
    """Reconstruct 3D world-frame skeleton (incl. heel/toe), Winter CoM & true 3D MTC."""
    if not _quats_valid(quats) or not _is_finite_vec3(anchor_world_pos) or not math.isfinite(yaw_correction_rad):
        return WorldSkeletonFrame({}, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.0, 0.0, quats.trunk is None, False)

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

    pelvis_rel: Vec3 = (0.0, 0.0, 0.0)
    trunk_rel = quat_rotate_vec(q_trunk, (0.0, 0.0, anthro.trunk_len_m))
    half_w = 0.5 * anthro.pelvis_width_m

    l_hip_rel = quat_rotate_vec(q_pelvis, (0.0, half_w, 0.0))
    l_knee_rel = _v_add(l_hip_rel, quat_rotate_vec(q_l_thigh, (0.0, 0.0, -anthro.thigh_len_m)))
    l_ankle_rel = _v_add(l_knee_rel, quat_rotate_vec(q_l_shank, (0.0, 0.0, -anthro.shank_len_m)))
    l_foot_rel = _v_add(l_ankle_rel, quat_rotate_vec(q_l_foot, (0.0, 0.0, -anthro.ankle_height_m)))
    l_heel_rel = _v_add(l_ankle_rel, quat_rotate_vec(q_l_foot, (-0.25 * anthro.foot_len_m, 0.0, -anthro.ankle_height_m)))
    l_toe_rel = _v_add(l_ankle_rel, quat_rotate_vec(q_l_foot, (0.75 * anthro.foot_len_m, 0.0, -anthro.ankle_height_m)))

    r_hip_rel = quat_rotate_vec(q_pelvis, (0.0, -half_w, 0.0))
    r_knee_rel = _v_add(r_hip_rel, quat_rotate_vec(q_r_thigh, (0.0, 0.0, -anthro.thigh_len_m)))
    r_ankle_rel = _v_add(r_knee_rel, quat_rotate_vec(q_r_shank, (0.0, 0.0, -anthro.shank_len_m)))
    r_foot_rel = _v_add(r_ankle_rel, quat_rotate_vec(q_r_foot, (0.0, 0.0, -anthro.ankle_height_m)))
    r_heel_rel = _v_add(r_ankle_rel, quat_rotate_vec(q_r_foot, (-0.25 * anthro.foot_len_m, 0.0, -anthro.ankle_height_m)))
    r_toe_rel = _v_add(r_ankle_rel, quat_rotate_vec(q_r_foot, (0.75 * anthro.foot_len_m, 0.0, -anthro.ankle_height_m)))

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
        "l_heel": _v_add(l_heel_rel, shift),
        "l_toe": _v_add(l_toe_rel, shift),
        "r_hip": _v_add(r_hip_rel, shift),
        "r_knee": _v_add(r_knee_rel, shift),
        "r_ankle": _v_add(r_ankle_rel, shift),
        "r_foot": _v_add(r_foot_rel, shift),
        "r_heel": _v_add(r_heel_rel, shift),
        "r_toe": _v_add(r_toe_rel, shift),
    }

    def _lerp(a: Vec3, b: Vec3, frac: float) -> Vec3:
        return (a[0] + frac * (b[0] - a[0]), a[1] + frac * (b[1] - a[1]), a[2] + frac * (b[2] - a[2]))

    # Winter (2009) Table 4.1 segment mass fractions (sum = 1.000) & anatomical CoM
    hat_com = _lerp(landmarks["pelvis"], landmarks["trunk"], 0.50)
    lt_com = _lerp(landmarks["l_hip"], landmarks["l_knee"], 0.433)
    rt_com = _lerp(landmarks["r_hip"], landmarks["r_knee"], 0.433)
    ls_com = _lerp(landmarks["l_knee"], landmarks["l_ankle"], 0.433)
    rs_com = _lerp(landmarks["r_knee"], landmarks["r_ankle"], 0.433)
    lf_com = _lerp(landmarks["l_heel"], landmarks["l_toe"], 0.50)
    rf_com = _lerp(landmarks["r_heel"], landmarks["r_toe"], 0.50)

    com_world: Vec3 = (
        0.678 * hat_com[0] + 0.100 * (lt_com[0] + rt_com[0]) + 0.0465 * (ls_com[0] + rs_com[0]) + 0.0145 * (lf_com[0] + rf_com[0]),
        0.678 * hat_com[1] + 0.100 * (lt_com[1] + rt_com[1]) + 0.0465 * (ls_com[1] + rs_com[1]) + 0.0145 * (lf_com[1] + rf_com[1]),
        0.678 * hat_com[2] + 0.100 * (lt_com[2] + rt_com[2]) + 0.0465 * (ls_com[2] + rs_com[2]) + 0.0145 * (lf_com[2] + rf_com[2]),
    )
    landmarks["com"] = com_world

    _, _, heading = quat_to_rpy(q_pelvis)
    trunk_roll, trunk_pitch, _ = quat_to_rpy(q_trunk)

    if anchor_mode == "LEFT_FOOT":
        swing_clear = min(landmarks["r_heel"][2], landmarks["r_toe"][2], landmarks["r_foot"][2]) - anchor_world_pos[2]
        closure_err = 0.0
    elif anchor_mode == "RIGHT_FOOT":
        swing_clear = min(landmarks["l_heel"][2], landmarks["l_toe"][2], landmarks["l_foot"][2]) - anchor_world_pos[2]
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
# 7. Motion Classifier & Stance-Anchored 3D Estimator + ZARU + VIO + Convex Hull MoS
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
    """Real-time stance-anchored 3D skeleton, convex-hull MoS, 3-axis ZARU & VIO/Mag estimator."""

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
        self._initial_pelvis_xy: Vec2 = (0.0, 0.0)
        self._prev_pelvis_xy: Vec2 = (0.0, 0.0)
        self._prev_com_world: Vec3 = (0.0, 0.0, 0.0)
        self._com_vel_ema: Vec3 = (0.0, 0.0, 0.0)
        self._cumulative_dist_m = 0.0
        self._yaw_correction_rad = 0.0
        self._gyro_bias_rad_s: Vec3 = (0.0, 0.0, 0.0)
        # Sampling-rate-invariant Allan-variance yaw uncertainty states
        self._yaw_arw_var = 0.01 * 0.01
        self._yaw_bias_drift = 0.0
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

    def _foot_corners_xy(self, ankle_world: Vec3, q_foot_world: Quat) -> list[Vec2]:
        hx_min = -0.25 * self.anthro.foot_len_m
        hx_max = 0.75 * self.anthro.foot_len_m
        hy = 0.50 * self.anthro.foot_width_m
        corners: list[Vec2] = []
        for lx in (hx_min, hx_max):
            for ly in (-hy, hy):
                p = _v_add(ankle_world, quat_rotate_vec(q_foot_world, (lx, ly, -self.anthro.ankle_height_m)))
                corners.append((p[0], p[1]))
        return corners

    def _compute_mos(
        self,
        skel: WorldSkeletonFrame,
        quats: SegmentQuaternions,
        com_vel: Vec3,
        anchor_mode: str,
        floor_z_m: float,
    ) -> tuple[Vec2, float, float, float, float, float, float]:
        eff_h = max(skel.com_world[2] - floor_z_m, 0.35)
        omega_0 = math.sqrt(G_ACCEL / eff_h)
        xcom_xy: Vec2 = (skel.com_world[0] + com_vel[0] / omega_0, skel.com_world[1] + com_vel[1] / omega_0)

        q_corr = quat_from_rpy(0.0, 0.0, self._yaw_correction_rad)
        corners_xy: list[Vec2] = []
        if anchor_mode in ("LEFT_FOOT", "DOUBLE_SUPPORT", "PELVIS_FREE"):
            corners_xy.extend(self._foot_corners_xy(skel.landmarks["l_ankle"], quat_mul(q_corr, quat_normalize(quats.l_foot))))
        if anchor_mode in ("RIGHT_FOOT", "DOUBLE_SUPPORT", "PELVIS_FREE"):
            corners_xy.extend(self._foot_corners_xy(skel.landmarks["r_ankle"], quat_mul(q_corr, quat_normalize(quats.r_foot))))

        hull = _convex_hull_2d(corners_xy)
        mos_poly = signed_dist_to_convex_polygon(xcom_xy, hull)

        cos_h = math.cos(skel.body_heading_rad)
        sin_h = math.sin(skel.body_heading_rad)
        ox, oy = skel.landmarks["pelvis"][0], skel.landmarks["pelvis"][1]

        def _to_ap_ml(px: float, py: float) -> Vec2:
            dx = px - ox
            dy = py - oy
            return (dx * cos_h + dy * sin_h, -dx * sin_h + dy * cos_h)

        xcom_ap, xcom_ml = _to_ap_ml(xcom_xy[0], xcom_xy[1])
        vel_ap = com_vel[0] * cos_h + com_vel[1] * sin_h
        ap_vals = [_to_ap_ml(cx, cy)[0] for cx, cy in corners_xy]
        ml_vals = [_to_ap_ml(cx, cy)[1] for cx, cy in corners_xy]
        ap_min, ap_max = min(ap_vals), max(ap_vals)
        ml_min, ml_max = min(ml_vals), max(ml_vals)

        mos_ap = min(xcom_ap - ap_min, ap_max - xcom_ap)
        mos_ml = min(xcom_ml - ml_min, ml_max - xcom_ml)
        fwd_excess = xcom_ap - ap_max
        back_excess = ap_min - xcom_ap
        return xcom_xy, mos_ap, mos_ml, mos_poly, fwd_excess, back_excess, vel_ap

    def update(self, sample: SpatialImuSample) -> SpatialStateEstimate:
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
                yaw_bias_rad_s=self._gyro_bias_rad_s[2],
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
                mag_gate_status="SKIPPED_FAULT",
                mos_polygon_m=0.0,
            )

        dt = max(0.0, sample.t_s - self._prev_t_s) if self._initialized else 0.0
        anchor_mode = self._compute_anchor_mode(sample.left_in_stance, sample.right_in_stance)

        # 3-axis ZARU standing gyro-bias estimation
        gyro_norm = _v_norm(sample.pelvis_gyro_rad_s)
        zaru_active = False
        if self._initialized and sample.left_in_stance and sample.right_in_stance and gyro_norm <= self.cfg.zaru_gyro_thresh_rad_s:
            self._zaru_dwell_s += dt
            if self._zaru_dwell_s >= self.cfg.zaru_min_dwell_s:
                zaru_active = True
                a = self.cfg.zaru_bias_alpha
                lim = self.cfg.max_yaw_bias_rad_s
                self._gyro_bias_rad_s = (
                    max(-lim, min(lim, (1.0 - a) * self._gyro_bias_rad_s[0] + a * sample.pelvis_gyro_rad_s[0])),
                    max(-lim, min(lim, (1.0 - a) * self._gyro_bias_rad_s[1] + a * sample.pelvis_gyro_rad_s[1])),
                    max(-lim, min(lim, (1.0 - a) * self._gyro_bias_rad_s[2] + a * sample.pelvis_gyro_rad_s[2])),
                )
        else:
            self._zaru_dwell_s = 0.0

        # Exact world-frame yaw bias compensation + sampling-rate-invariant Allan drift
        q_pelvis_corr = quat_mul(quat_from_rpy(0.0, 0.0, self._yaw_correction_rad), quat_normalize(sample.quats.pelvis))
        if self._initialized and dt > 0.0:
            world_bias_z = quat_rotate_vec(q_pelvis_corr, self._gyro_bias_rad_s)[2]
            self._yaw_correction_rad = wrap_angle_rad(self._yaw_correction_rad - world_bias_z * dt)
            q_pelvis_corr = quat_mul(quat_from_rpy(0.0, 0.0, self._yaw_correction_rad), quat_normalize(sample.quats.pelvis))
            if not zaru_active:
                self._yaw_arw_var += (self.cfg.gyro_rw_rad_s_sqrthz ** 2) * dt
                self._yaw_bias_drift += self.cfg.residual_yaw_bias_rad_s * dt
                self._yaw_uncertainty_rad = math.sqrt(self._yaw_arw_var + self._yaw_bias_drift ** 2)

        # Anchor transfer
        if not self._initialized:
            self._anchor_world_pos = (0.0, 0.0, sample.floor_z_m)
        elif anchor_mode != self._prev_anchor_mode:
            if anchor_mode == "LEFT_FOOT":
                self._anchor_world_pos = (self._l_foot_world[0], self._l_foot_world[1], sample.floor_z_m)
            elif anchor_mode == "RIGHT_FOOT":
                self._anchor_world_pos = (self._r_foot_world[0], self._r_foot_world[1], sample.floor_z_m)
            elif anchor_mode == "DOUBLE_SUPPORT":
                self._anchor_world_pos = (
                    0.5 * (self._l_foot_world[0] + self._r_foot_world[0]),
                    0.5 * (self._l_foot_world[1] + self._r_foot_world[1]),
                    sample.floor_z_m,
                )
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
                    self._yaw_arw_var = max(0.02 * 0.02, self._yaw_arw_var * ((1.0 - ya) ** 2))
                    self._yaw_bias_drift *= (1.0 - ya)
                    self._yaw_uncertainty_rad = math.sqrt(self._yaw_arw_var + self._yaw_bias_drift ** 2)
                    skel = reconstruct_world_skeleton(
                        sample.quats,
                        anthro=self.anthro,
                        anchor_mode=anchor_mode,
                        anchor_world_pos=self._anchor_world_pos,
                        yaw_correction_rad=self._yaw_correction_rad,
                    )
                    vio_status = "ACCEPTED"
                    drift_mode = "IMU_VIO_FUSED"

        # Optional BMM350 3-axis magnetometer heading fusion (only when VIO not accepted)
        mag_status = "NONE"
        if sample.bmm350_mag_ut is not None and vio_status != "ACCEPTED":
            q_pelvis_corr = quat_mul(quat_from_rpy(0.0, 0.0, self._yaw_correction_rad), quat_normalize(sample.quats.pelvis))
            mag_res = gate_bmm350_magnetometer_heading(
                sample.bmm350_mag_ut,
                q_pelvis_corr,
                ref_field_ut=self.cfg.mag_ref_field_ut,
                ref_dip_deg=self.cfg.mag_ref_dip_deg,
                max_norm_err_frac=self.cfg.mag_max_norm_err_frac,
                max_dip_err_deg=self.cfg.mag_max_dip_err_deg,
                motor_current_a=sample.motor_current_a,
                max_motor_current_a=self.cfg.mag_max_motor_current_a,
                mag_world_north_yaw_rad=self.cfg.mag_world_north_yaw_rad,
            )
            if mag_res.valid:
                mag_err = wrap_angle_rad(mag_res.heading_rad - skel.body_heading_rad)
                if abs(mag_err) <= self.cfg.max_vio_yaw_residual_rad:
                    ma = self.cfg.mag_yaw_alpha
                    self._yaw_correction_rad = wrap_angle_rad(self._yaw_correction_rad + ma * mag_err)
                    self._yaw_arw_var = max(0.05 * 0.05, self._yaw_arw_var * ((1.0 - ma) ** 2))
                    self._yaw_bias_drift *= (1.0 - ma)
                    self._yaw_uncertainty_rad = math.sqrt(self._yaw_arw_var + self._yaw_bias_drift ** 2)
                    skel = reconstruct_world_skeleton(
                        sample.quats,
                        anthro=self.anthro,
                        anchor_mode=anchor_mode,
                        anchor_world_pos=self._anchor_world_pos,
                        yaw_correction_rad=self._yaw_correction_rad,
                    )
                    drift_mode = "IMU_MAG_9AXIS_FUSED"
                    mag_status = "ACCEPTED"
                else:
                    mag_status = "REJECTED_RESIDUAL"
            else:
                mag_status = mag_res.status

        # Exact world-frame angular velocity omega_W = R_WB * (omega_B - b_B)
        q_pelvis_corr = quat_mul(quat_from_rpy(0.0, 0.0, self._yaw_correction_rad), quat_normalize(sample.quats.pelvis))
        omega_world = quat_rotate_vec(q_pelvis_corr, _v_sub(sample.pelvis_gyro_rad_s, self._gyro_bias_rad_s))
        pelvis_yaw_rate = omega_world[2]

        pelvis_now = skel.landmarks["pelvis"]
        com_now = skel.com_world
        if not self._initialized:
            self._initial_pelvis_xy = (pelvis_now[0], pelvis_now[1])
            self._prev_pelvis_xy = (pelvis_now[0], pelvis_now[1])
            self._prev_com_world = com_now
            self._com_vel_ema = (0.0, 0.0, 0.0)
        else:
            self._cumulative_dist_m += math.hypot(
                pelvis_now[0] - self._prev_pelvis_xy[0],
                pelvis_now[1] - self._prev_pelvis_xy[1],
            )
            if dt > 1e-6:
                raw_vel = _v_scale(_v_sub(com_now, self._prev_com_world), 1.0 / dt)
                alpha_v = 0.45
                self._com_vel_ema = (
                    (1.0 - alpha_v) * self._com_vel_ema[0] + alpha_v * raw_vel[0],
                    (1.0 - alpha_v) * self._com_vel_ema[1] + alpha_v * raw_vel[1],
                    (1.0 - alpha_v) * self._com_vel_ema[2] + alpha_v * raw_vel[2],
                )

        xcom_xy, mos_ap, mos_ml, mos_poly, fwd_exc, back_exc, vel_ap = self._compute_mos(
            skel, sample.quats, self._com_vel_ema, anchor_mode, sample.floor_z_m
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

        self._initialized = True
        self._prev_t_s = sample.t_s
        self._prev_anchor_mode = anchor_mode
        self._l_foot_world = skel.landmarks["l_foot"]
        self._r_foot_world = skel.landmarks["r_foot"]
        self._pelvis_world = pelvis_now
        self._prev_pelvis_xy = (pelvis_now[0], pelvis_now[1])
        self._prev_com_world = com_now
        self._prev_heading_rad = skel.body_heading_rad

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
            yaw_bias_rad_s=self._gyro_bias_rad_s[2],
            yaw_uncertainty_rad=self._yaw_uncertainty_rad,
            cumulative_distance_m=self._cumulative_dist_m,
            net_displacement_m=math.hypot(
                pelvis_now[0] - self._initial_pelvis_xy[0],
                pelvis_now[1] - self._initial_pelvis_xy[1],
            ),
            anchor_mode=anchor_mode,
            drift_mode=drift_mode,
            vio_gate_status=vio_status,
            motion_state=motion_state,
            valid=True,
            fault_code="NONE",
            mag_gate_status=mag_status,
            mos_polygon_m=mos_poly,
        )


# ---------------------------------------------------------------------------
# 8. Zero-Heap ISO C99 (.h) & C++20 (.hpp) Firmware Codegen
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

typedef struct { float x; float y; float z; } isf_vec3_t;
typedef struct { float w; float x; float y; float z; } isf_quat_t;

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
    ISF_MAG_NONE = 0,
    ISF_MAG_ACCEPTED = 1,
    ISF_MAG_INVALID = 2,
    ISF_MAG_REJECTED_MOTOR_EMI = 3,
    ISF_MAG_REJECTED_NORM_DISTURBANCE = 4,
    ISF_MAG_REJECTED_DIP_DISTURBANCE = 5
} isf_mag_status_t;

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
    float gyro_rw_rad_s_sqrthz;
    float residual_yaw_bias_rad_s;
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
    isf_vec3_t l_heel;
    isf_vec3_t l_toe;
    isf_vec3_t r_hip;
    isf_vec3_t r_knee;
    isf_vec3_t r_ankle;
    isf_vec3_t r_foot;
    isf_vec3_t r_heel;
    isf_vec3_t r_toe;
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
    float pelvis_yaw_rate_rad_s;
    float yaw_bias_rad_s;
    float yaw_uncertainty_rad;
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
    isf_vec3_t gyro_bias_rad_s;
    float yaw_arw_var;
    float yaw_bias_drift;
    float yaw_uncertainty_rad;
    float zaru_dwell_s;
} isf_estimator_t;

typedef struct {
    float heading_rad;
    float field_norm_ut;
    float dip_deg;
    isf_mag_status_t status;
    bool valid;
} isf_mag_gate_result_t;

typedef struct {
    isf_quat_t quat;
    int inlier_count;
    int outlier_count;
    bool valid;
} isf_cluster_result_t;

static inline bool isf_finite3(isf_vec3_t v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

static inline float isf_qnorm(isf_quat_t q) {
    return sqrtf(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
}

static inline bool isf_qvalid(isf_quat_t q) {
    if (!(isfinite(q.w) && isfinite(q.x) && isfinite(q.y) && isfinite(q.z))) return false;
    float n = isf_qnorm(q);
    return (n >= 0.5f && n <= 1.5f);
}

static inline isf_quat_t isf_qnormed(isf_quat_t q) {
    float n = isf_qnorm(q);
    isf_quat_t out = {1.0f, 0.0f, 0.0f, 0.0f};
    if (n > 1e-6f) {
        float inv = 1.0f / n;
        out.w = q.w * inv; out.x = q.x * inv; out.y = q.y * inv; out.z = q.z * inv;
    }
    return out;
}

static inline isf_quat_t isf_qmul(isf_quat_t a, isf_quat_t b) {
    return (isf_quat_t){
        a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
        a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
        a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
        a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w
    };
}

static inline isf_quat_t isf_qconj(isf_quat_t q) {
    return (isf_quat_t){q.w, -q.x, -q.y, -q.z};
}

static inline isf_quat_t isf_apply_s2s_quat(isf_quat_t q_ws_raw, isf_quat_t q_sb) {
    return isf_qnormed(isf_qmul(isf_qnormed(q_ws_raw), isf_qconj(isf_qnormed(q_sb))));
}

static inline isf_vec3_t isf_qrot(isf_quat_t q, isf_vec3_t v) {
    isf_quat_t qn = isf_qnormed(q);
    isf_quat_t vq = {0.0f, v.x, v.y, v.z};
    isf_quat_t r = isf_qmul(isf_qmul(qn, vq), isf_qconj(qn));
    return (isf_vec3_t){r.x, r.y, r.z};
}

static inline isf_vec3_t isf_vadd(isf_vec3_t a, isf_vec3_t b) {
    return (isf_vec3_t){a.x + b.x, a.y + b.y, a.z + b.z};
}

static inline isf_vec3_t isf_vsub(isf_vec3_t a, isf_vec3_t b) {
    return (isf_vec3_t){a.x - b.x, a.y - b.y, a.z - b.z};
}

static inline isf_vec3_t isf_vlerp(isf_vec3_t a, isf_vec3_t b, float t) {
    return (isf_vec3_t){a.x + t * (b.x - a.x), a.y + t * (b.y - a.y), a.z + t * (b.z - a.z)};
}

static inline float isf_wrap_angle(float a) {
    float x = fmodf(a + ISF_PI, 2.0f * ISF_PI);
    if (x < 0.0f) x += 2.0f * ISF_PI;
    x -= ISF_PI;
    if (x <= -ISF_PI) x += 2.0f * ISF_PI;
    return x;
}

static inline isf_quat_t isf_qyaw(float yaw_rad) {
    return (isf_quat_t){cosf(0.5f * yaw_rad), 0.0f, 0.0f, sinf(0.5f * yaw_rad)};
}

static inline isf_quat_t isf_qpitch(float pitch_rad) {
    return (isf_quat_t){cosf(0.5f * pitch_rad), 0.0f, sinf(0.5f * pitch_rad), 0.0f};
}

static inline void isf_q_to_rpy(isf_quat_t q, float *roll, float *pitch, float *yaw) {
    isf_quat_t qn = isf_qnormed(q);
    *roll = atan2f(2.0f * (qn.w * qn.x + qn.y * qn.z), 1.0f - 2.0f * (qn.x * qn.x + qn.y * qn.y));
    float sp = 2.0f * (qn.w * qn.y - qn.z * qn.x);
    if (sp >= 1.0f) *pitch = 0.5f * ISF_PI;
    else if (sp <= -1.0f) *pitch = -0.5f * ISF_PI;
    else *pitch = asinf(sp);
    *yaw = atan2f(2.0f * (qn.w * qn.z + qn.x * qn.y), 1.0f - 2.0f * (qn.y * qn.y + qn.z * qn.z));
}

static inline isf_anthro_t isf_default_anthro(void) {
    return (isf_anthro_t){0.34f, 0.43f, 0.42f, 0.075f, 0.26f, 0.10f, 0.52f};
}

static inline isf_cfg_t isf_default_cfg(void) {
    return (isf_cfg_t){200.0f, 0.70f, 0.75f, 0.50f, 0.25f, 0.25f, 0.04f, 0.25f, 0.08f, 0.05f, 0.003f, 0.004f};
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
    est->gyro_bias_rad_s = (isf_vec3_t){0.0f, 0.0f, 0.0f};
    est->yaw_arw_var = 0.01f * 0.01f;
    est->yaw_bias_drift = 0.0f;
    est->yaw_uncertainty_rad = 0.01f;
    est->zaru_dwell_s = 0.0f;
}

static inline bool isf_quats_valid(const isf_segment_quats_t *q) {
    if (!isf_qvalid(q->pelvis) || !isf_qvalid(q->l_thigh) || !isf_qvalid(q->l_shank) ||
        !isf_qvalid(q->l_foot) || !isf_qvalid(q->r_thigh) || !isf_qvalid(q->r_shank) ||
        !isf_qvalid(q->r_foot)) return false;
    if (q->has_trunk && !isf_qvalid(q->trunk)) return false;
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
    if (!isf_quats_valid(q) || !isf_finite3(anchor_world) || !isfinite(yaw_correction_rad)) return sk;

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
    isf_vec3_t lhe_rel = isf_vadd(la_rel, isf_qrot(qlf, (isf_vec3_t){-0.25f * a->foot_len_m, 0.0f, -a->ankle_height_m}));
    isf_vec3_t lto_rel = isf_vadd(la_rel, isf_qrot(qlf, (isf_vec3_t){0.75f * a->foot_len_m, 0.0f, -a->ankle_height_m}));

    isf_vec3_t rh_rel = isf_qrot(qp, (isf_vec3_t){0.0f, -hw, 0.0f});
    isf_vec3_t rk_rel = isf_vadd(rh_rel, isf_qrot(qrt, (isf_vec3_t){0.0f, 0.0f, -a->thigh_len_m}));
    isf_vec3_t ra_rel = isf_vadd(rk_rel, isf_qrot(qrs, (isf_vec3_t){0.0f, 0.0f, -a->shank_len_m}));
    isf_vec3_t rf_rel = isf_vadd(ra_rel, isf_qrot(qrf, (isf_vec3_t){0.0f, 0.0f, -a->ankle_height_m}));
    isf_vec3_t rhe_rel = isf_vadd(ra_rel, isf_qrot(qrf, (isf_vec3_t){-0.25f * a->foot_len_m, 0.0f, -a->ankle_height_m}));
    isf_vec3_t rto_rel = isf_vadd(ra_rel, isf_qrot(qrf, (isf_vec3_t){0.75f * a->foot_len_m, 0.0f, -a->ankle_height_m}));

    isf_vec3_t anc_rel;
    if (anchor_mode == ISF_ANCHOR_LEFT_FOOT) anc_rel = lf_rel;
    else if (anchor_mode == ISF_ANCHOR_RIGHT_FOOT) anc_rel = rf_rel;
    else if (anchor_mode == ISF_ANCHOR_PELVIS_FREE) anc_rel = p_rel;
    else anc_rel = isf_vlerp(lf_rel, rf_rel, 0.5f);

    isf_vec3_t sh = isf_vsub(anchor_world, anc_rel);
    sk.pelvis = isf_vadd(p_rel, sh);
    sk.trunk = isf_vadd(tr_rel, sh);
    sk.l_hip = isf_vadd(lh_rel, sh);
    sk.l_knee = isf_vadd(lk_rel, sh);
    sk.l_ankle = isf_vadd(la_rel, sh);
    sk.l_foot = isf_vadd(lf_rel, sh);
    sk.l_heel = isf_vadd(lhe_rel, sh);
    sk.l_toe = isf_vadd(lto_rel, sh);
    sk.r_hip = isf_vadd(rh_rel, sh);
    sk.r_knee = isf_vadd(rk_rel, sh);
    sk.r_ankle = isf_vadd(ra_rel, sh);
    sk.r_foot = isf_vadd(rf_rel, sh);
    sk.r_heel = isf_vadd(rhe_rel, sh);
    sk.r_toe = isf_vadd(rto_rel, sh);

    isf_vec3_t hat = isf_vlerp(sk.pelvis, sk.trunk, 0.50f);
    isf_vec3_t lt = isf_vlerp(sk.l_hip, sk.l_knee, 0.433f);
    isf_vec3_t rt = isf_vlerp(sk.r_hip, sk.r_knee, 0.433f);
    isf_vec3_t ls = isf_vlerp(sk.l_knee, sk.l_ankle, 0.433f);
    isf_vec3_t rs = isf_vlerp(sk.r_knee, sk.r_ankle, 0.433f);
    isf_vec3_t lf_c = isf_vlerp(sk.l_heel, sk.l_toe, 0.50f);
    isf_vec3_t rf_c = isf_vlerp(sk.r_heel, sk.r_toe, 0.50f);

    sk.com.x = 0.678f * hat.x + 0.100f * (lt.x + rt.x) + 0.0465f * (ls.x + rs.x) + 0.0145f * (lf_c.x + rf_c.x);
    sk.com.y = 0.678f * hat.y + 0.100f * (lt.y + rt.y) + 0.0465f * (ls.y + rs.y) + 0.0145f * (lf_c.y + rf_c.y);
    sk.com.z = 0.678f * hat.z + 0.100f * (lt.z + rt.z) + 0.0465f * (ls.z + rs.z) + 0.0145f * (lf_c.z + rf_c.z);

    float pr = 0.0f, pp = 0.0f, py = 0.0f, ty = 0.0f;
    isf_q_to_rpy(qp, &pr, &pp, &py);
    sk.body_heading_rad = py;
    isf_q_to_rpy(qt, &sk.trunk_roll_rad, &sk.trunk_pitch_rad, &ty);

    if (anchor_mode == ISF_ANCHOR_LEFT_FOOT) {
        float mz = (sk.r_heel.z < sk.r_toe.z) ? sk.r_heel.z : sk.r_toe.z;
        if (sk.r_foot.z < mz) mz = sk.r_foot.z;
        sk.swing_foot_clearance_m = mz - anchor_world.z;
    } else if (anchor_mode == ISF_ANCHOR_RIGHT_FOOT) {
        float mz = (sk.l_heel.z < sk.l_toe.z) ? sk.l_heel.z : sk.l_toe.z;
        if (sk.l_foot.z < mz) mz = sk.l_foot.z;
        sk.swing_foot_clearance_m = mz - anchor_world.z;
    } else {
        sk.swing_foot_clearance_m = 0.0f;
    }
    sk.valid = true;
    return sk;
}

static inline float isf_clamp(float x, float lo, float hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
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
    out.pelvis_yaw_rate_rad_s = 0.0f;
    out.yaw_bias_rad_s = est->gyro_bias_rad_s.z;
    out.yaw_uncertainty_rad = est->yaw_uncertainty_rad;
    out.cumulative_distance_m = est->cumulative_distance_m;
    out.skeleton.valid = false;

    if (!isfinite(s->t_s) || !isfinite(s->floor_z_m) || !isf_finite3(s->pelvis_gyro_rad_s) || !isf_quats_valid(&s->quats)) {
        return out;
    }
    float dt = est->initialized ? (s->t_s - est->prev_t_s) : 0.0f;
    if (dt < 0.0f) dt = 0.0f;

    isf_anchor_mode_t am = (s->left_in_stance && s->right_in_stance) ? ISF_ANCHOR_DOUBLE_SUPPORT
        : (s->left_in_stance ? ISF_ANCHOR_LEFT_FOOT
        : (s->right_in_stance ? ISF_ANCHOR_RIGHT_FOOT : ISF_ANCHOR_PELVIS_FREE));

    float gnorm = sqrtf(
        s->pelvis_gyro_rad_s.x * s->pelvis_gyro_rad_s.x +
        s->pelvis_gyro_rad_s.y * s->pelvis_gyro_rad_s.y +
        s->pelvis_gyro_rad_s.z * s->pelvis_gyro_rad_s.z
    );
    bool zaru_active = false;
    if (est->initialized && s->left_in_stance && s->right_in_stance && gnorm <= est->cfg.zaru_gyro_thresh_rad_s) {
        est->zaru_dwell_s += dt;
        if (est->zaru_dwell_s >= est->cfg.zaru_min_dwell_s) {
            zaru_active = true;
            float a = est->cfg.zaru_bias_alpha;
            float lim = est->cfg.max_yaw_bias_rad_s;
            est->gyro_bias_rad_s.x = isf_clamp((1.0f - a) * est->gyro_bias_rad_s.x + a * s->pelvis_gyro_rad_s.x, -lim, lim);
            est->gyro_bias_rad_s.y = isf_clamp((1.0f - a) * est->gyro_bias_rad_s.y + a * s->pelvis_gyro_rad_s.y, -lim, lim);
            est->gyro_bias_rad_s.z = isf_clamp((1.0f - a) * est->gyro_bias_rad_s.z + a * s->pelvis_gyro_rad_s.z, -lim, lim);
        }
    } else {
        est->zaru_dwell_s = 0.0f;
    }

    isf_quat_t qp_corr = isf_qmul(isf_qyaw(est->yaw_correction_rad), isf_qnormed(s->quats.pelvis));
    if (est->initialized && dt > 0.0f) {
        float wbias_z = isf_qrot(qp_corr, est->gyro_bias_rad_s).z;
        est->yaw_correction_rad = isf_wrap_angle(est->yaw_correction_rad - wbias_z * dt);
        qp_corr = isf_qmul(isf_qyaw(est->yaw_correction_rad), isf_qnormed(s->quats.pelvis));
        if (!zaru_active) {
            est->yaw_arw_var += (est->cfg.gyro_rw_rad_s_sqrthz * est->cfg.gyro_rw_rad_s_sqrthz) * dt;
            est->yaw_bias_drift += est->cfg.residual_yaw_bias_rad_s * dt;
            est->yaw_uncertainty_rad = sqrtf(est->yaw_arw_var + est->yaw_bias_drift * est->yaw_bias_drift);
        }
    }

    if (!est->initialized) {
        est->anchor_world = (isf_vec3_t){0.0f, 0.0f, s->floor_z_m};
    } else if (am != est->prev_anchor) {
        if (am == ISF_ANCHOR_LEFT_FOOT) est->anchor_world = (isf_vec3_t){est->l_foot_world.x, est->l_foot_world.y, s->floor_z_m};
        else if (am == ISF_ANCHOR_RIGHT_FOOT) est->anchor_world = (isf_vec3_t){est->r_foot_world.x, est->r_foot_world.y, s->floor_z_m};
        else if (am == ISF_ANCHOR_DOUBLE_SUPPORT) {
            est->anchor_world = (isf_vec3_t){0.5f * (est->l_foot_world.x + est->r_foot_world.x), 0.5f * (est->l_foot_world.y + est->r_foot_world.y), s->floor_z_m};
        } else est->anchor_world = est->pelvis_world;
    }

    isf_skeleton_t sk = isf_reconstruct_skeleton(&s->quats, &est->anthro, am, est->anchor_world, est->yaw_correction_rad);

    isf_vio_status_t vs = ISF_VIO_NONE;
    if (s->ext_pose.present) {
        if (!isf_finite3(s->ext_pose.pos_world_m) || !isfinite(s->ext_pose.yaw_rad) ||
            !isfinite(s->ext_pose.age_ms) || !isfinite(s->ext_pose.confidence)) vs = ISF_VIO_REJECTED_OUTLIER;
        else if (s->ext_pose.age_ms < 0.0f || s->ext_pose.age_ms > est->cfg.max_vio_age_ms) vs = ISF_VIO_STALE_DROPOUT;
        else if (s->ext_pose.confidence < est->cfg.min_vio_confidence) vs = ISF_VIO_LOW_CONFIDENCE;
        else {
            isf_vec3_t perr = isf_vsub(s->ext_pose.pos_world_m, sk.pelvis);
            float pn = sqrtf(perr.x * perr.x + perr.y * perr.y + perr.z * perr.z);
            float yerr = isf_wrap_angle(s->ext_pose.yaw_rad - sk.body_heading_rad);
            if (pn > est->cfg.max_vio_pos_residual_m || fabsf(yerr) > est->cfg.max_vio_yaw_residual_rad) vs = ISF_VIO_REJECTED_OUTLIER;
            else {
                float pa = est->cfg.vio_pos_alpha, ya = est->cfg.vio_yaw_alpha;
                est->anchor_world.x += pa * perr.x;
                est->anchor_world.y += pa * perr.y;
                est->anchor_world.z += pa * perr.z;
                est->yaw_correction_rad = isf_wrap_angle(est->yaw_correction_rad + ya * yerr);
                float nv = est->yaw_arw_var * (1.0f - ya) * (1.0f - ya);
                est->yaw_arw_var = (nv < 0.0004f) ? 0.0004f : nv;
                est->yaw_bias_drift *= (1.0f - ya);
                est->yaw_uncertainty_rad = sqrtf(est->yaw_arw_var + est->yaw_bias_drift * est->yaw_bias_drift);
                sk = isf_reconstruct_skeleton(&s->quats, &est->anthro, am, est->anchor_world, est->yaw_correction_rad);
                vs = ISF_VIO_ACCEPTED;
            }
        }
    }

    qp_corr = isf_qmul(isf_qyaw(est->yaw_correction_rad), isf_qnormed(s->quats.pelvis));
    isf_vec3_t omega_w = isf_qrot(qp_corr, isf_vsub(s->pelvis_gyro_rad_s, est->gyro_bias_rad_s));
    float yr = omega_w.z;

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

    float ch = cosf(sk.body_heading_rad), sh = sinf(sk.body_heading_rad);
    float xcom_ap = (xcom_x - sk.pelvis.x) * ch + (xcom_y - sk.pelvis.y) * sh;
    float xcom_ml = -(xcom_x - sk.pelvis.x) * sh + (xcom_y - sk.pelvis.y) * ch;
    float vel_ap = est->com_vel_ema.x * ch + est->com_vel_ema.y * sh;

    float lf_ap = (sk.l_foot.x - sk.pelvis.x) * ch + (sk.l_foot.y - sk.pelvis.y) * sh;
    float lf_ml = -(sk.l_foot.x - sk.pelvis.x) * sh + (sk.l_foot.y - sk.pelvis.y) * ch;
    float rf_ap = (sk.r_foot.x - sk.pelvis.x) * ch + (sk.r_foot.y - sk.pelvis.y) * sh;
    float rf_ml = -(sk.r_foot.x - sk.pelvis.x) * sh + (sk.r_foot.y - sk.pelvis.y) * ch;

    float ap_min = lf_ap, ap_max = lf_ap, ml_min = lf_ml, ml_max = lf_ml;
    if (am == ISF_ANCHOR_RIGHT_FOOT) { ap_min = rf_ap; ap_max = rf_ap; ml_min = rf_ml; ml_max = rf_ml; }
    else if (am != ISF_ANCHOR_LEFT_FOOT) {
        ap_min = (lf_ap < rf_ap) ? lf_ap : rf_ap; ap_max = (lf_ap > rf_ap) ? lf_ap : rf_ap;
        ml_min = (lf_ml < rf_ml) ? lf_ml : rf_ml; ml_max = (lf_ml > rf_ml) ? lf_ml : rf_ml;
    }
    ap_min -= 0.25f * est->anthro.foot_len_m;
    ap_max += 0.75f * est->anthro.foot_len_m;
    ml_min -= 0.50f * est->anthro.foot_width_m;
    ml_max += 0.50f * est->anthro.foot_width_m;

    float mos_ap = ((xcom_ap - ap_min) < (ap_max - xcom_ap)) ? (xcom_ap - ap_min) : (ap_max - xcom_ap);
    float mos_ml = ((xcom_ml - ml_min) < (ml_max - xcom_ml)) ? (xcom_ml - ml_min) : (ml_max - xcom_ml);
    float ml_thresh = (am == ISF_ANCHOR_DOUBLE_SUPPORT) ? -0.05f : -0.22f;

    isf_motion_state_t ms = ISF_MOTION_STANDING_STILL;
    if (sk.trunk_pitch_rad > 0.60f || ((xcom_ap - ap_max) > 0.08f && vel_ap > 0.15f)) ms = ISF_MOTION_FALL_RISK_FORWARD;
    else if (sk.trunk_pitch_rad < -0.45f || ((ap_min - xcom_ap) > 0.08f && vel_ap < -0.15f)) ms = ISF_MOTION_FALL_RISK_BACKWARD;
    else if (fabsf(sk.trunk_roll_rad) > 0.45f) ms = ISF_MOTION_FALL_RISK_LATERAL;
    else if (mos_ml < ml_thresh && am != ISF_ANCHOR_PELVIS_FREE) ms = ISF_MOTION_LATERAL_SWAY_INSTABILITY;
    else if (est->com_vel_ema.z > 0.20f) ms = ISF_MOTION_SIT_TO_STAND;
    else if (est->com_vel_ema.z < -0.20f) ms = ISF_MOTION_STAND_TO_SIT;
    else if (yr > 0.35f) ms = ISF_MOTION_TURNING_LEFT;
    else if (yr < -0.35f) ms = ISF_MOTION_TURNING_RIGHT;
    else if (hypotf(est->com_vel_ema.x, est->com_vel_ema.y) > 0.12f) ms = ISF_MOTION_LEVEL_WALKING;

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
    out.pelvis_yaw_rate_rad_s = yr;
    out.yaw_bias_rad_s = est->gyro_bias_rad_s.z;
    out.yaw_uncertainty_rad = est->yaw_uncertainty_rad;
    out.cumulative_distance_m = est->cumulative_distance_m;
    out.anchor_mode = am;
    out.vio_status = vs;
    out.motion_state = ms;
    out.valid = true;
    return out;
}

static inline float isf_qgeo_deg(isf_quat_t a, isf_quat_t b) {
    float d = fabsf(a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z);
    if (d > 1.0f) d = 1.0f;
    return 2.0f * acosf(d) * (180.0f / ISF_PI);
}

static inline isf_quat_t isf_markley_mean4(const isf_quat_t *inliers, int n) {
    float m[4][4] = {{0}};
    float v[4][4] = {{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}};
    for (int k = 0; k < n; ++k) {
        float q[4] = {inliers[k].w, inliers[k].x, inliers[k].y, inliers[k].z};
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                m[i][j] += q[i] * q[j];
    }
    for (int it = 0; it < 40; ++it) {
        int p = 0, q = 1;
        float mx = 0.0f;
        for (int i = 0; i < 4; ++i)
            for (int j = i + 1; j < 4; ++j)
                if (fabsf(m[i][j]) > mx) { mx = fabsf(m[i][j]); p = i; q = j; }
        if (mx < 1e-7f) break;
        float diff = m[q][q] - m[p][p], c, s;
        if (fabsf(diff) < 1e-9f) {
            float th = (m[p][q] >= 0.0f) ? (0.25f * ISF_PI) : (-0.25f * ISF_PI);
            c = cosf(th); s = sinf(th);
        } else {
            float tau = diff / (2.0f * m[p][q]);
            float t = copysignf(1.0f / (fabsf(tau) + sqrtf(1.0f + tau * tau)), tau);
            c = 1.0f / sqrtf(1.0f + t * t); s = t * c;
        }
        float app = m[p][p], aqq = m[q][q], apq = m[p][q];
        m[p][p] = c*c*app - 2.0f*s*c*apq + s*s*aqq;
        m[q][q] = s*s*app + 2.0f*s*c*apq + c*c*aqq;
        m[p][q] = m[q][p] = 0.0f;
        for (int r = 0; r < 4; ++r) {
            if (r == p || r == q) continue;
            float rp = m[r][p], rq = m[r][q];
            m[r][p] = m[p][r] = c * rp - s * rq;
            m[r][q] = m[q][r] = s * rp + c * rq;
        }
        for (int k = 0; k < 4; ++k) {
            float vp = v[k][p], vq = v[k][q];
            v[k][p] = c * vp - s * vq;
            v[k][q] = s * vp + c * vq;
        }
    }
    int best = 0;
    for (int i = 1; i < 4; ++i) if (m[i][i] > m[best][best]) best = i;
    isf_quat_t out = {v[0][best], v[1][best], v[2][best], v[3][best]};
    if (out.w < 0.0f) { out.w = -out.w; out.x = -out.x; out.y = -out.y; out.z = -out.z; }
    return isf_qnormed(out);
}

static inline isf_cluster_result_t isf_fuse_3imu_cluster(
    isf_quat_t q0, isf_quat_t q1, isf_quat_t q2, float max_outlier_deg
) {
    isf_quat_t raw[3] = {q0, q1, q2};
    isf_quat_t valid_q[3];
    int nv = 0;
    for (int i = 0; i < 3; ++i) if (isf_qvalid(raw[i])) valid_q[nv++] = isf_qnormed(raw[i]);
    isf_cluster_result_t res = {{1.0f, 0.0f, 0.0f, 0.0f}, 0, 3 - nv, false};
    if (nv == 0) return res;
    if (nv < 3) { res.quat = valid_q[0]; res.inlier_count = nv; res.valid = true; return res; }
    isf_quat_t inl[3];
    int ni = 0;
    for (int i = 0; i < 3; ++i) {
        float d0 = isf_qgeo_deg(valid_q[i], valid_q[(i + 1) % 3]);
        float d1 = isf_qgeo_deg(valid_q[i], valid_q[(i + 2) % 3]);
        if (((d0 < d1) ? d0 : d1) <= max_outlier_deg) inl[ni++] = valid_q[i];
        else res.outlier_count++;
    }
    if (ni == 0) { res.quat = valid_q[0]; return res; }
    res.quat = isf_markley_mean4(inl, ni);
    res.inlier_count = ni;
    res.valid = true;
    return res;
}

static inline isf_mag_gate_result_t isf_gate_bmm350_mag(
    isf_vec3_t mag_body_ut,
    isf_quat_t q_pelvis,
    float ref_field_ut,
    float ref_dip_deg,
    float max_norm_err_frac,
    float max_dip_err_deg,
    float motor_current_a,
    float max_motor_current_a,
    float mag_world_north_yaw_rad
) {
    isf_mag_gate_result_t r = {0.0f, 0.0f, 0.0f, ISF_MAG_INVALID, false};
    if (!isf_finite3(mag_body_ut) || !isf_qvalid(q_pelvis) || !isfinite(motor_current_a) || !isfinite(mag_world_north_yaw_rad)) return r;
    float fn = sqrtf(mag_body_ut.x * mag_body_ut.x + mag_body_ut.y * mag_body_ut.y + mag_body_ut.z * mag_body_ut.z);
    if (fn < 1e-3f || ref_field_ut <= 0.0f) return r;
    float roll = 0.0f, pitch = 0.0f, yaw = 0.0f;
    isf_q_to_rpy(q_pelvis, &roll, &pitch, &yaw);
    isf_quat_t q_rp = isf_qmul(isf_qconj(isf_qyaw(yaw)), isf_qnormed(q_pelvis));
    isf_vec3_t mh = isf_qrot(q_rp, mag_body_ut);
    float dip = atan2f(-mh.z, hypotf(mh.x, mh.y)) * (180.0f / ISF_PI);
    float hdg = isf_wrap_angle(atan2f(-mh.y, mh.x) + mag_world_north_yaw_rad);
    r.heading_rad = hdg; r.field_norm_ut = fn; r.dip_deg = dip;

    if (fabsf(motor_current_a) > max_motor_current_a) { r.status = ISF_MAG_REJECTED_MOTOR_EMI; return r; }
    if (fabsf(fn - ref_field_ut) / ref_field_ut > max_norm_err_frac) { r.status = ISF_MAG_REJECTED_NORM_DISTURBANCE; return r; }
    if (fabsf(dip - ref_dip_deg) > max_dip_err_deg) { r.status = ISF_MAG_REJECTED_DIP_DISTURBANCE; return r; }
    r.status = ISF_MAG_ACCEPTED;
    r.valid = true;
    return r;
}

static inline isf_segment_quats_t isf_build_gaitlite_quats(
    isf_quat_t waist_q, float l_hip_enc_rad, float r_hip_enc_rad, float assumed_knee_coupling
) {
    float rr = 0.0f, pp = 0.0f, yaw = 0.0f;
    isf_q_to_rpy(waist_q, &rr, &pp, &yaw);
    isf_quat_t qlvl = isf_qyaw(yaw);
    float lk = (l_hip_enc_rad > 0.0f) ? (assumed_knee_coupling * l_hip_enc_rad) : 0.0f;
    float rk = (r_hip_enc_rad > 0.0f) ? (assumed_knee_coupling * r_hip_enc_rad) : 0.0f;
    isf_segment_quats_t q;
    q.pelvis = waist_q; q.trunk = waist_q; q.has_trunk = false;
    q.l_thigh = isf_qmul(waist_q, isf_qpitch(-l_hip_enc_rad));
    q.l_shank = isf_qmul(q.l_thigh, isf_qpitch(lk));
    q.l_foot = qlvl;
    q.r_thigh = isf_qmul(waist_q, isf_qpitch(-r_hip_enc_rad));
    q.r_shank = isf_qmul(q.r_thigh, isf_qpitch(rk));
    q.r_foot = qlvl;
    return q;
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

    void reset() noexcept { isf_init(&state_, state_.anthro, state_.cfg); }

    [[nodiscard]] isf_output_t update(const isf_sample_t& sample) noexcept {
        return isf_update(&state_, &sample);
    }

    [[nodiscard]] static isf_quat_t apply_s2s_quat(isf_quat_t q_ws_raw, isf_quat_t q_sb) noexcept {
        return isf_apply_s2s_quat(q_ws_raw, q_sb);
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

    [[nodiscard]] static isf_mag_gate_result_t gate_bmm350_mag(
        isf_vec3_t mag_body_ut,
        isf_quat_t q_pelvis,
        float ref_field_ut = 50.0f,
        float ref_dip_deg = 54.0f,
        float max_norm_err_frac = 0.20f,
        float max_dip_err_deg = 12.0f,
        float motor_current_a = 0.0f,
        float max_motor_current_a = 15.0f,
        float mag_world_north_yaw_rad = 0.0f
    ) noexcept {
        return isf_gate_bmm350_mag(
            mag_body_ut, q_pelvis, ref_field_ut, ref_dip_deg,
            max_norm_err_frac, max_dip_err_deg, motor_current_a, max_motor_current_a,
            mag_world_north_yaw_rad
        );
    }

    [[nodiscard]] static isf_cluster_result_t fuse_3imu_cluster(
        isf_quat_t q0, isf_quat_t q1, isf_quat_t q2, float max_outlier_deg = 8.0f
    ) noexcept {
        return isf_fuse_3imu_cluster(q0, q1, q2, max_outlier_deg);
    }

    [[nodiscard]] static isf_segment_quats_t build_gaitlite_quats(
        isf_quat_t waist_q, float l_hip_enc_rad, float r_hip_enc_rad, float assumed_knee_coupling = 0.0f
    ) noexcept {
        return isf_build_gaitlite_quats(waist_q, l_hip_enc_rad, r_hip_enc_rad, assumed_knee_coupling);
    }

    [[nodiscard]] float yaw_bias_rad_s() const noexcept { return state_.gyro_bias_rad_s.z; }
    [[nodiscard]] float yaw_uncertainty_rad() const noexcept { return state_.yaw_uncertainty_rad; }
    [[nodiscard]] float cumulative_distance_m() const noexcept { return state_.cumulative_distance_m; }

private:
    isf_estimator_t state_{};
};

}  // namespace gait_robotics

#endif
"""


def render_c99_header() -> str:
    return _C99_HEADER


def render_cpp20_header() -> str:
    return _CPP20_HEADER


def export_firmware_headers(out_dir: pathlib.Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    h_path = out_dir / "imu_spatial_frame_estimator.h"
    hpp_path = out_dir / "imu_spatial_frame_estimator.hpp"
    h_path.write_text(render_c99_header(), encoding="utf-8")
    hpp_path.write_text(render_cpp20_header(), encoding="utf-8")
    return {"c99_header": str(h_path), "cpp20_header": str(hpp_path)}


# ---------------------------------------------------------------------------
# 9. Synthetic Demo Scenario & CLI
# ---------------------------------------------------------------------------


def run_demo() -> dict[str, Any]:
    r_true_bs = quat_to_rotmat(quat_conj(quat_from_rpy(math.radians(18), math.radians(-12), math.radians(35))))
    static_acc = [mat3_mul_vec(r_true_bs, (0.0, 0.0, G_ACCEL)) for _ in range(20)]
    func_gyro = [mat3_mul_vec(r_true_bs, (0.0, 1.8 * math.sin(0.25 * i), 0.0)) for i in range(40)]
    cal = calibrate_sensor_to_segment(static_acc, func_gyro, mediolateral_hint_b=mat3_mul_vec(r_true_bs, (0.0, 1.0, 0.0)))

    est = MultiImuSpatialEstimator()
    dt = 0.02
    t = 0.0
    heading = 0.0
    states: list[str] = []
    vio_accepted = 0
    vio_rejected = 0
    last_out: SpatialStateEstimate | None = None

    for _ in range(30):
        q = make_anatomical_pose_quats(heading_rad=heading)
        last_out = est.update(SpatialImuSample(t, q, True, True, (0.0, 0.0, 0.012)))
        states.append(last_out.motion_state)
        t += dt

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
                q = make_anatomical_pose_quats(l_hip_flex_rad=hip_sw, l_knee_flex_rad=knee_sw, r_hip_flex_rad=hip_st, heading_rad=heading)
                l_st, r_st = False, True
            else:
                q = make_anatomical_pose_quats(l_hip_flex_rad=hip_st, r_hip_flex_rad=hip_sw, r_knee_flex_rad=knee_sw, heading_rad=heading)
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

    q_nom = make_anatomical_pose_quats()
    q_exo7 = build_quats_from_exo_7imu(q_nom.pelvis, q_nom.l_thigh, q_nom.r_thigh, q_nom.l_shank, q_nom.r_shank, q_nom.l_foot, q_nom.r_foot)
    sk_exo7 = reconstruct_world_skeleton(q_exo7)

    q_fault = quat_from_rpy(0.0, math.radians(28.0), 0.0)
    q_exo15, d15 = build_quats_from_exo_15imu(
        q_nom.pelvis, [q_nom.l_thigh, q_nom.l_thigh, q_fault], [q_nom.r_thigh] * 3,
        q_nom.l_shank, q_nom.r_shank, [q_nom.l_shank] * 2, [q_nom.r_shank] * 2,
        q_nom.l_foot, q_nom.r_foot,
    )
    sk_exo15 = reconstruct_world_skeleton(q_exo15)

    q_gl = build_quats_from_gaitlite_1imu_2enc(q_nom.pelvis, math.radians(35.0), 0.0, assumed_knee_coupling=0.8)
    sk_gl = reconstruct_world_skeleton(q_gl)

    dip_rad = math.radians(54.0)
    clean_mag = (50.0 * math.cos(dip_rad), 0.0, -50.0 * math.sin(dip_rad))
    mag_emi = gate_bmm350_magnetometer_heading(clean_mag, q_nom.pelvis, motor_current_a=22.0)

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
        "final_mos_polygon_m": round(last_out.mos_polygon_m, 4),
        "vio_accepted_count": vio_accepted,
        "vio_rejected_count": vio_rejected,
        "unique_motion_states": sorted(set(states)),
        "hardware_presets": {
            "exo_7imu_ok": sk_exo7.valid and sk_exo7.trunk_fallback_used,
            "exo_15imu_outliers_isolated": d15["total_outliers_rejected"],
            "exo_15imu_ok": sk_exo15.valid,
            "gaitlite_1imu_2enc_ok": sk_gl.valid,
            "bmm350_emi_rejected": mag_emi.status == "REJECTED_MOTOR_EMI",
        },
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
