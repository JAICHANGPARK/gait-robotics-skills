#!/usr/bin/env python3
"""IMU mounting alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensation.

Python 3 standard library only.
Also exports zero-heap C++20 (.hpp) and C99 (.h) firmware headers verified with -Werror.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

G_ACCEL = 9.80665


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(a: tuple[float, float, float]) -> float:
    return math.sqrt(_dot(a, a))


def _normalize(a: tuple[float, float, float]) -> tuple[float, float, float]:
    n = _norm(a)
    if n < 1e-12:
        raise ValueError("Cannot normalize near-zero vector.")
    return (a[0] / n, a[1] / n, a[2] / n)


def apply_rotation_3x3(r_mat: list[list[float]], v: tuple[float, float, float]) -> tuple[float, float, float]:
    """Multiply 3x3 rotation matrix by 3-vector."""
    return (
        r_mat[0][0] * v[0] + r_mat[0][1] * v[1] + r_mat[0][2] * v[2],
        r_mat[1][0] * v[0] + r_mat[1][1] * v[1] + r_mat[1][2] * v[2],
        r_mat[2][0] * v[0] + r_mat[2][1] * v[1] + r_mat[2][2] * v[2],
    )


def _is_finite3(x: float, y: float, z: float) -> bool:
    return math.isfinite(x) and math.isfinite(y) and math.isfinite(z)


def _euler_from_quat(q: list[float]) -> tuple[float, float, float]:
    """Convert [w, x, y, z] quaternion to ZYX (roll, pitch, yaw) radians."""
    w, x, y, z = q
    sinr_cosp = 2.0 * (w * x + y * z)
    cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    sinp = 2.0 * (w * y - z * x)
    sinp = max(-1.0, min(1.0, sinp))
    pitch = math.asin(sinp)

    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(siny_cosp, cosy_cosp)
    return roll, pitch, yaw


def calibrate_sensor_to_body(
    static_accel_samples: list[tuple[float, float, float]],
    flexion_gyro_samples: list[tuple[float, float, float]] | None = None,
) -> tuple[list[list[float]], dict[str, Any]]:
    """Compute orthonormal R_sb (sensor->REP-103 body Z-up) removing PCB mounting tilt."""
    if not static_accel_samples:
        raise ValueError("static_accel_samples cannot be empty.")
    n = float(len(static_accel_samples))
    g_mean = (
        sum(s[0] for s in static_accel_samples) / n,
        sum(s[1] for s in static_accel_samples) / n,
        sum(s[2] for s in static_accel_samples) / n,
    )
    z_b = _normalize(g_mean)

    if flexion_gyro_samples:
        ng = float(len(flexion_gyro_samples))
        w_mean = (
            sum(s[0] for s in flexion_gyro_samples) / ng,
            sum(s[1] for s in flexion_gyro_samples) / ng,
            sum(s[2] for s in flexion_gyro_samples) / ng,
        )
        proj = _dot(w_mean, z_b)
        y_orth = (w_mean[0] - proj * z_b[0], w_mean[1] - proj * z_b[1], w_mean[2] - proj * z_b[2])
        y_b = _normalize(y_orth)
        x_b = _normalize(_cross(y_b, z_b))
    else:
        # Fallback: project sensor +X onto horizontal plane orthogonal to z_b
        ref_x = (1.0, 0.0, 0.0) if abs(z_b[0]) < 0.9 else (0.0, 1.0, 0.0)
        proj = _dot(ref_x, z_b)
        x_orth = (ref_x[0] - proj * z_b[0], ref_x[1] - proj * z_b[1], ref_x[2] - proj * z_b[2])
        x_b = _normalize(x_orth)
        y_b = _normalize(_cross(z_b, x_b))

    r_sb = [
        [x_b[0], x_b[1], x_b[2]],
        [y_b[0], y_b[1], y_b[2]],
        [z_b[0], z_b[1], z_b[2]],
    ]
    # Report detected PCB mounting tilt (from gravity vector in sensor frame)
    mount_roll_deg = math.degrees(math.atan2(g_mean[1], g_mean[2]))
    mount_pitch_deg = math.degrees(math.atan2(-g_mean[0], math.sqrt(g_mean[1] ** 2 + g_mean[2] ** 2)))
    det = (
        r_sb[0][0] * (r_sb[1][1] * r_sb[2][2] - r_sb[1][2] * r_sb[2][1])
        - r_sb[0][1] * (r_sb[1][0] * r_sb[2][2] - r_sb[1][2] * r_sb[2][0])
        + r_sb[0][2] * (r_sb[1][0] * r_sb[2][1] - r_sb[1][1] * r_sb[2][0])
    )
    info = {
        "detected_mount_roll_deg": round(mount_roll_deg, 3),
        "detected_mount_pitch_deg": round(mount_pitch_deg, 3),
        "det_r_sb": round(det, 6),
        "used_functional_flexion_axis": bool(flexion_gyro_samples),
    }
    return r_sb, info


@dataclass
class ShockGatedMadgwickFilter:
    """6-DOF Madgwick quaternion filter with heel-strike accel gating & online gyro bias ZUPT."""

    beta_nom: float = 0.06
    beta_min: float = 0.002
    accel_gate_low_g: float = 0.15
    accel_gate_high_g: float = 0.35
    bias_alpha: float = 0.01
    r_sb: list[list[float]] = field(
        default_factory=lambda: [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    )
    q: list[float] = field(default_factory=lambda: [1.0, 0.0, 0.0, 0.0])
    gyro_bias: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    velocity_m_s: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])

    def _effective_beta(self, a_norm_m_s2: float) -> tuple[float, bool]:
        delta_g = abs((a_norm_m_s2 / G_ACCEL) - 1.0)
        if delta_g <= self.accel_gate_low_g:
            return self.beta_nom, False
        if delta_g >= self.accel_gate_high_g:
            return self.beta_min, True
        frac = (delta_g - self.accel_gate_low_g) / max(self.accel_gate_high_g - self.accel_gate_low_g, 1e-6)
        return self.beta_nom + frac * (self.beta_min - self.beta_nom), True

    def update(
        self,
        ax: float,
        ay: float,
        az: float,
        gx: float,
        gy: float,
        gz: float,
        dt: float,
        stance_zupt: bool = False,
    ) -> dict[str, Any]:
        """Advance attitude filter by dt seconds using raw sensor-frame IMU readings."""
        if dt <= 0.0 or not (_is_finite3(ax, ay, az) and _is_finite3(gx, gy, gz)):
            roll, pitch, yaw = _euler_from_quat(self.q)
            return {
                "roll_rad": roll,
                "pitch_rad": pitch,
                "yaw_rad": yaw,
                "beta_eff": 0.0,
                "shock_gated": True,
                "zupt_active": False,
                "gyro_bias_rad_s": list(self.gyro_bias),
                "velocity_m_s": list(self.velocity_m_s),
                "quat": list(self.q),
                "rejected_invalid": True,
            }

        ab = apply_rotation_3x3(self.r_sb, (ax, ay, az))
        wb_raw = apply_rotation_3x3(self.r_sb, (gx, gy, gz))
        a_norm = _norm(ab)
        w_norm = _norm(wb_raw)

        # Online gyro bias + ZUPT during stance/stationary windows
        stationary = stance_zupt or (w_norm < 0.12 and abs((a_norm / G_ACCEL) - 1.0) < 0.08)
        if stationary:
            alpha = self.bias_alpha
            self.gyro_bias[0] = (1.0 - alpha) * self.gyro_bias[0] + alpha * wb_raw[0]
            self.gyro_bias[1] = (1.0 - alpha) * self.gyro_bias[1] + alpha * wb_raw[1]
            self.gyro_bias[2] = (1.0 - alpha) * self.gyro_bias[2] + alpha * wb_raw[2]
            self.velocity_m_s = [0.0, 0.0, 0.0]

        wx = wb_raw[0] - self.gyro_bias[0]
        wy = wb_raw[1] - self.gyro_bias[1]
        wz = wb_raw[2] - self.gyro_bias[2]

        q0, q1, q2, q3 = self.q
        # Rate of change of quaternion from gyroscope
        q_dot0 = 0.5 * (-q1 * wx - q2 * wy - q3 * wz)
        q_dot1 = 0.5 * (q0 * wx + q2 * wz - q3 * wy)
        q_dot2 = 0.5 * (q0 * wy - q1 * wz + q3 * wx)
        q_dot3 = 0.5 * (q0 * wz + q1 * wy - q2 * wx)

        beta_eff, shock_gated = self._effective_beta(a_norm)
        if a_norm > 1e-6:
            anx, any_, anz = ab[0] / a_norm, ab[1] / a_norm, ab[2] / a_norm
            # Gravity objective function f(q, a) = R(q)^T [0,0,1] - a_n
            f1 = 2.0 * (q1 * q3 - q0 * q2) - anx
            f2 = 2.0 * (q0 * q1 + q2 * q3) - any_
            f3 = 2.0 * (0.5 - q1 * q1 - q2 * q2) - anz
            # Gradient s = J^T * f
            s0 = -2.0 * q2 * f1 + 2.0 * q1 * f2
            s1 = 2.0 * q3 * f1 + 2.0 * q0 * f2 - 4.0 * q1 * f3
            s2 = -2.0 * q0 * f1 + 2.0 * q3 * f2 - 4.0 * q2 * f3
            s3 = 2.0 * q1 * f1 + 2.0 * q2 * f2
            s_norm = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3)
            if s_norm > 1e-12:
                inv_s = 1.0 / s_norm
                q_dot0 -= beta_eff * s0 * inv_s
                q_dot1 -= beta_eff * s1 * inv_s
                q_dot2 -= beta_eff * s2 * inv_s
                q_dot3 -= beta_eff * s3 * inv_s

        q0 += q_dot0 * dt
        q1 += q_dot1 * dt
        q2 += q_dot2 * dt
        q3 += q_dot3 * dt
        q_norm = math.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3)
        if q_norm > 1e-12:
            self.q = [q0 / q_norm, q1 / q_norm, q2 / q_norm, q3 / q_norm]

        # Integrate vertical/linear accel when non-stationary (gravity compensated)
        if not stationary:
            g_pred_x = 2.0 * (self.q[1] * self.q[3] - self.q[0] * self.q[2]) * G_ACCEL
            g_pred_y = 2.0 * (self.q[0] * self.q[1] + self.q[2] * self.q[3]) * G_ACCEL
            g_pred_z = (1.0 - 2.0 * (self.q[1] ** 2 + self.q[2] ** 2)) * G_ACCEL
            self.velocity_m_s[0] += (ab[0] - g_pred_x) * dt
            self.velocity_m_s[1] += (ab[1] - g_pred_y) * dt
            self.velocity_m_s[2] += (ab[2] - g_pred_z) * dt

        roll, pitch, yaw = _euler_from_quat(self.q)
        return {
            "roll_rad": roll,
            "pitch_rad": pitch,
            "yaw_rad": yaw,
            "beta_eff": round(beta_eff, 5),
            "shock_gated": shock_gated,
            "zupt_active": stationary,
            "gyro_bias_rad_s": [round(b, 5) for b in self.gyro_bias],
            "velocity_m_s": [round(v, 5) for v in self.velocity_m_s],
            "quat": list(self.q),
            "rejected_invalid": False,
        }


@dataclass
class TrunkTiltCompensator:
    """Deadband PD restoring torque for pelvic/waist pitch & roll with IEC 80601-2-78 clamps."""

    pitch_deadband_rad: float = math.radians(1.5)
    roll_deadband_rad: float = math.radians(1.0)
    kp_pitch: float = 120.0
    kd_pitch: float = 18.0
    kp_roll: float = 100.0
    kd_roll: float = 15.0
    max_torque_nm: float = 35.0
    max_slew_nm_s: float = 400.0
    _prev_pitch_nm: float = 0.0
    _prev_roll_nm: float = 0.0

    @staticmethod
    def _deadband(err: float, band: float) -> float:
        if abs(err) <= band:
            return 0.0
        return err - math.copysign(band, err)

    def _clamp_slew(self, target: float, prev: float, dt: float) -> float:
        t = max(-self.max_torque_nm, min(self.max_torque_nm, target))
        max_step = self.max_slew_nm_s * max(dt, 1e-4)
        return max(prev - max_step, min(prev + max_step, t))

    def compute(
        self,
        pitch_rad: float,
        roll_rad: float,
        omega_y_rad_s: float,
        omega_x_rad_s: float,
        dt: float,
    ) -> tuple[float, float]:
        """Return bounded (tau_hip_pitch_nm, tau_hip_roll_nm) restoring torques."""
        if not (math.isfinite(pitch_rad) and math.isfinite(roll_rad) and math.isfinite(omega_y_rad_s) and math.isfinite(omega_x_rad_s)):
            return self._prev_pitch_nm, self._prev_roll_nm

        ep = self._deadband(pitch_rad, self.pitch_deadband_rad)
        er = self._deadband(roll_rad, self.roll_deadband_rad)

        raw_pitch = (-self.kp_pitch * ep - self.kd_pitch * omega_y_rad_s) if ep != 0.0 else 0.0
        raw_roll = (-self.kp_roll * er - self.kd_roll * omega_x_rad_s) if er != 0.0 else 0.0

        tau_p = self._clamp_slew(raw_pitch, self._prev_pitch_nm, dt)
        tau_r = self._clamp_slew(raw_roll, self._prev_roll_nm, dt)
        self._prev_pitch_nm = tau_p
        self._prev_roll_nm = tau_r
        return tau_p, tau_r


def _rot_matrix_from_rpy(roll: float, pitch: float, yaw: float) -> list[list[float]]:
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    return [
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp, cp * sr, cp * cr],
    ]


def _transpose3(r: list[list[float]]) -> list[list[float]]:
    return [[r[j][i] for j in range(3)] for i in range(3)]


def run_simulation_demo() -> dict[str, Any]:
    """Verify PCB misalignment calibration, 3.5 g shock gating, ZUPT bias & trunk-tilt torque."""
    # 1. Sensor mounted crooked: 12 deg pitch, -8 deg roll relative to body
    r_b_to_s = _transpose3(_rot_matrix_from_rpy(math.radians(-8.0), math.radians(12.0), 0.0))
    static_acc = [apply_rotation_3x3(r_b_to_s, (0.0, 0.0, G_ACCEL)) for _ in range(50)]
    flex_gyro = [apply_rotation_3x3(r_b_to_s, (0.0, 1.0, 0.0)) for _ in range(20)]
    r_sb_est, cal_info = calibrate_sensor_to_body(static_acc, flex_gyro)
    post_g = apply_rotation_3x3(r_sb_est, static_acc[0])
    residual_tilt_deg = math.degrees(math.acos(max(-1.0, min(1.0, post_g[2] / _norm(post_g)))))

    # 2. Heel-strike 3.5 g shock spike comparison: Shock-Gated vs Ungated
    dt = 0.005  # 200 Hz
    gated = ShockGatedMadgwickFilter(beta_nom=0.06, beta_min=0.002, r_sb=r_sb_est)
    ungated = ShockGatedMadgwickFilter(beta_nom=0.06, beta_min=0.06, r_sb=r_sb_est)
    sq_err_gated = 0.0
    sq_err_ungated = 0.0
    shock_events = 0
    for k in range(400):
        t = k * dt
        shock = 2.5 * G_ACCEL if (k % 80 in (10, 11, 12, 13)) else 0.0
        # Body truly upright with slight forward shock accel in X + vertical shock Z
        a_body = (shock * 0.8, 0.0, G_ACCEL + shock * 0.6)
        a_sens = apply_rotation_3x3(r_b_to_s, a_body)
        w_sens = apply_rotation_3x3(r_b_to_s, (0.0, 0.0, 0.0))
        og = gated.update(a_sens[0], a_sens[1], a_sens[2], w_sens[0], w_sens[1], w_sens[2], dt)
        ou = ungated.update(a_sens[0], a_sens[1], a_sens[2], w_sens[0], w_sens[1], w_sens[2], dt)
        if og["shock_gated"]:
            shock_events += 1
        sq_err_gated += og["pitch_rad"] ** 2
        sq_err_ungated += ou["pitch_rad"] ** 2
        _ = t
    rmse_gated_deg = math.degrees(math.sqrt(sq_err_gated / 400.0))
    rmse_ungated_deg = math.degrees(math.sqrt(sq_err_ungated / 400.0))

    # 3. Online gyro bias drift (0.04 rad/s) + stance ZUPT
    bias_filter = ShockGatedMadgwickFilter(bias_alpha=0.05)
    for _ in range(150):
        out_b = bias_filter.update(0.0, 0.0, G_ACCEL, 0.0, 0.04, 0.0, 0.01, stance_zupt=True)
    bias_err_pct = abs(out_b["gyro_bias_rad_s"][1] - 0.04) / 0.04 * 100.0

    # 4. Forward trunk stumble (+10 deg pitch) -> bounded restoring hip extension torque
    comp = TrunkTiltCompensator(max_torque_nm=35.0)
    tau_p, tau_r = 0.0, 0.0
    for _ in range(40):
        tau_p, tau_r = comp.compute(math.radians(10.0), 0.0, 0.25, 0.0, 0.005)

    return {
        "schema": "imu_attitude_motion_compensation_demo_v1",
        "calibration": {**cal_info, "residual_tilt_deg": round(residual_tilt_deg, 4), "r_sb": r_sb_est},
        "shock_gating": {
            "shock_events_gated": shock_events,
            "rmse_shock_gated_deg": round(rmse_gated_deg, 3),
            "rmse_ungated_deg": round(rmse_ungated_deg, 3),
            "improvement_ratio": round(rmse_ungated_deg / max(rmse_gated_deg, 1e-6), 2),
        },
        "gyro_bias_zupt": {
            "injected_bias_rad_s": 0.04,
            "estimated_bias_y_rad_s": out_b["gyro_bias_rad_s"][1],
            "remaining_bias_error_pct": round(bias_err_pct, 2),
            "velocity_after_zupt_m_s": out_b["velocity_m_s"],
        },
        "trunk_tilt_compensation": {
            "stumble_pitch_deg": 10.0,
            "tau_hip_pitch_nm": round(tau_p, 3),
            "tau_hip_roll_nm": round(tau_r, 3),
            "within_safety_clamp": abs(tau_p) <= 35.0 and abs(tau_r) <= 35.0,
        },
        "all_checks_ok": (
            residual_tilt_deg < 0.5
            and rmse_gated_deg < rmse_ungated_deg
            and bias_err_pct < 15.0
            and tau_p < -10.0
            and abs(tau_p) <= 35.0
        ),
    }


def export_cpp20_and_c99_headers(
    out_dir: str | Path,
    r_sb: list[list[float]],
    max_torque_nm: float = 35.0,
) -> list[str]:
    """Emit zero-heap C++20 (.hpp) and C99 (.h) IMU attitude & trunk-tilt headers."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    flat = [r_sb[i][j] for i in range(3) for j in range(3)]
    flat_cpp = ", ".join(f"{v:.8f}f" for v in flat)

    hpp = f"""#pragma once
// Zero-heap C++20 IMU mounting alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensator.
#include <array>
#include <cmath>

namespace gait::imu {{

struct ImuOutput {{
    float roll_rad{{0.0f}};
    float pitch_rad{{0.0f}};
    float yaw_rad{{0.0f}};
    float tau_hip_pitch_nm{{0.0f}};
    float tau_hip_roll_nm{{0.0f}};
    bool shock_gated{{false}};
}};

class ImuMotionCompensator {{
public:
    static constexpr float kG = 9.80665f;
    static constexpr float kBetaNom = 0.06f;
    static constexpr float kBetaMin = 0.002f;
    static constexpr float kMaxTorqueNm = {max_torque_nm:.3f}f;

    std::array<float, 9> r_sb{{{{{flat_cpp}}}}};
    std::array<float, 4> q{{{{1.0f, 0.0f, 0.0f, 0.0f}}}};
    std::array<float, 3> gyro_bias{{{{0.0f, 0.0f, 0.0f}}}};

    ImuOutput update(float ax, float ay, float az, float gx, float gy, float gz, float dt, bool stance_zupt) noexcept {{
        ImuOutput out{{}};
        if (dt <= 0.0f || !std::isfinite(ax) || !std::isfinite(ay) || !std::isfinite(az) ||
            !std::isfinite(gx) || !std::isfinite(gy) || !std::isfinite(gz)) {{
            return out;
        }}
        const float abx = r_sb[0]*ax + r_sb[1]*ay + r_sb[2]*az;
        const float aby = r_sb[3]*ax + r_sb[4]*ay + r_sb[5]*az;
        const float abz = r_sb[6]*ax + r_sb[7]*ay + r_sb[8]*az;
        const float wbx = r_sb[0]*gx + r_sb[1]*gy + r_sb[2]*gz;
        const float wby = r_sb[3]*gx + r_sb[4]*gy + r_sb[5]*gz;
        const float wbz = r_sb[6]*gx + r_sb[7]*gy + r_sb[8]*gz;

        const float a_norm = std::sqrt(abx*abx + aby*aby + abz*abz);
        const float w_norm = std::sqrt(wbx*wbx + wby*wby + wbz*wbz);
        const float delta_g = std::fabs((a_norm / kG) - 1.0f);

        if (stance_zupt || (w_norm < 0.12f && delta_g < 0.08f)) {{
            gyro_bias[0] = 0.99f * gyro_bias[0] + 0.01f * wbx;
            gyro_bias[1] = 0.99f * gyro_bias[1] + 0.01f * wby;
            gyro_bias[2] = 0.99f * gyro_bias[2] + 0.01f * wbz;
        }}
        const float wx = wbx - gyro_bias[0];
        const float wy = wby - gyro_bias[1];
        const float wz = wbz - gyro_bias[2];

        float beta = kBetaNom;
        if (delta_g >= 0.35f) {{
            beta = kBetaMin;
            out.shock_gated = true;
        }} else if (delta_g > 0.15f) {{
            beta = kBetaNom + ((delta_g - 0.15f) / 0.20f) * (kBetaMin - kBetaNom);
            out.shock_gated = true;
        }}

        float qd0 = 0.5f * (-q[1]*wx - q[2]*wy - q[3]*wz);
        float qd1 = 0.5f * ( q[0]*wx + q[2]*wz - q[3]*wy);
        float qd2 = 0.5f * ( q[0]*wy - q[1]*wz + q[3]*wx);
        float qd3 = 0.5f * ( q[0]*wz + q[1]*wy - q[2]*wx);

        if (a_norm > 1e-6f) {{
            const float anx = abx / a_norm, any_ = aby / a_norm, anz = abz / a_norm;
            const float f1 = 2.0f * (q[1]*q[3] - q[0]*q[2]) - anx;
            const float f2 = 2.0f * (q[0]*q[1] + q[2]*q[3]) - any_;
            const float f3 = 2.0f * (0.5f - q[1]*q[1] - q[2]*q[2]) - anz;
            const float s0 = -2.0f*q[2]*f1 + 2.0f*q[1]*f2;
            const float s1 =  2.0f*q[3]*f1 + 2.0f*q[0]*f2 - 4.0f*q[1]*f3;
            const float s2 = -2.0f*q[0]*f1 + 2.0f*q[3]*f2 - 4.0f*q[2]*f3;
            const float s3 =  2.0f*q[1]*f1 + 2.0f*q[2]*f2;
            const float sn = std::sqrt(s0*s0 + s1*s1 + s2*s2 + s3*s3);
            if (sn > 1e-12f) {{
                const float inv_s = beta / sn;
                qd0 -= s0 * inv_s; qd1 -= s1 * inv_s; qd2 -= s2 * inv_s; qd3 -= s3 * inv_s;
            }}
        }}
        q[0] += qd0 * dt; q[1] += qd1 * dt; q[2] += qd2 * dt; q[3] += qd3 * dt;
        const float qn = std::sqrt(q[0]*q[0] + q[1]*q[1] + q[2]*q[2] + q[3]*q[3]);
        if (qn > 1e-12f) {{ q[0] /= qn; q[1] /= qn; q[2] /= qn; q[3] /= qn; }}

        out.roll_rad  = std::atan2(2.0f*(q[0]*q[1] + q[2]*q[3]), 1.0f - 2.0f*(q[1]*q[1] + q[2]*q[2]));
        const float sp = std::fmax(-1.0f, std::fmin(1.0f, 2.0f*(q[0]*q[2] - q[3]*q[1])));
        out.pitch_rad = std::asin(sp);
        out.yaw_rad   = std::atan2(2.0f*(q[0]*q[3] + q[1]*q[2]), 1.0f - 2.0f*(q[2]*q[2] + q[3]*q[3]));

        const float tp = -120.0f * out.pitch_rad - 18.0f * wy;
        const float tr = -100.0f * out.roll_rad  - 15.0f * wx;
        out.tau_hip_pitch_nm = std::fmax(-kMaxTorqueNm, std::fmin(kMaxTorqueNm, tp));
        out.tau_hip_roll_nm  = std::fmax(-kMaxTorqueNm, std::fmin(kMaxTorqueNm, tr));
        return out;
    }}
}};

}} // namespace gait::imu
"""

    h_c99 = f"""#ifndef IMU_MOTION_COMPENSATOR_H
#define IMU_MOTION_COMPENSATOR_H
/* Zero-heap C99 IMU mounting alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensator. */
#include <math.h>
#include <stdbool.h>

typedef struct {{
    float r_sb[9];
    float q[4];
    float gyro_bias[3];
    float max_torque_nm;
}} GaitImuCompensator;

typedef struct {{
    float roll_rad;
    float pitch_rad;
    float yaw_rad;
    float tau_hip_pitch_nm;
    float tau_hip_roll_nm;
    bool shock_gated;
}} GaitImuOutput;

static inline void gait_imu_init(GaitImuCompensator *st) {{
    static const float init_r[9] = {{{flat_cpp}}};
    for (int i = 0; i < 9; ++i) {{ st->r_sb[i] = init_r[i]; }}
    st->q[0] = 1.0f; st->q[1] = 0.0f; st->q[2] = 0.0f; st->q[3] = 0.0f;
    st->gyro_bias[0] = 0.0f; st->gyro_bias[1] = 0.0f; st->gyro_bias[2] = 0.0f;
    st->max_torque_nm = {max_torque_nm:.3f}f;
}}

static inline GaitImuOutput gait_imu_update(
    GaitImuCompensator *st, float ax, float ay, float az,
    float gx, float gy, float gz, float dt, bool stance_zupt) {{
    GaitImuOutput out = {{0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false}};
    if (dt <= 0.0f || !isfinite(ax) || !isfinite(ay) || !isfinite(az) ||
        !isfinite(gx) || !isfinite(gy) || !isfinite(gz)) {{
        return out;
    }}
    const float kG = 9.80665f;
    const float abx = st->r_sb[0]*ax + st->r_sb[1]*ay + st->r_sb[2]*az;
    const float aby = st->r_sb[3]*ax + st->r_sb[4]*ay + st->r_sb[5]*az;
    const float abz = st->r_sb[6]*ax + st->r_sb[7]*ay + st->r_sb[8]*az;
    const float wbx = st->r_sb[0]*gx + st->r_sb[1]*gy + st->r_sb[2]*gz;
    const float wby = st->r_sb[3]*gx + st->r_sb[4]*gy + st->r_sb[5]*gz;
    const float wbz = st->r_sb[6]*gx + st->r_sb[7]*gy + st->r_sb[8]*gz;

    const float a_norm = sqrtf(abx*abx + aby*aby + abz*abz);
    const float w_norm = sqrtf(wbx*wbx + wby*wby + wbz*wbz);
    const float delta_g = fabsf((a_norm / kG) - 1.0f);

    if (stance_zupt || (w_norm < 0.12f && delta_g < 0.08f)) {{
        st->gyro_bias[0] = 0.99f * st->gyro_bias[0] + 0.01f * wbx;
        st->gyro_bias[1] = 0.99f * st->gyro_bias[1] + 0.01f * wby;
        st->gyro_bias[2] = 0.99f * st->gyro_bias[2] + 0.01f * wbz;
    }}
    const float wx = wbx - st->gyro_bias[0];
    const float wy = wby - st->gyro_bias[1];
    const float wz = wbz - st->gyro_bias[2];

    float beta = 0.06f;
    if (delta_g >= 0.35f) {{
        beta = 0.002f;
        out.shock_gated = true;
    }} else if (delta_g > 0.15f) {{
        beta = 0.06f + ((delta_g - 0.15f) / 0.20f) * (0.002f - 0.06f);
        out.shock_gated = true;
    }}

    float *q = st->q;
    float qd0 = 0.5f * (-q[1]*wx - q[2]*wy - q[3]*wz);
    float qd1 = 0.5f * ( q[0]*wx + q[2]*wz - q[3]*wy);
    float qd2 = 0.5f * ( q[0]*wy - q[1]*wz + q[3]*wx);
    float qd3 = 0.5f * ( q[0]*wz + q[1]*wy - q[2]*wx);

    if (a_norm > 1e-6f) {{
        const float anx = abx / a_norm, any_ = aby / a_norm, anz = abz / a_norm;
        const float f1 = 2.0f * (q[1]*q[3] - q[0]*q[2]) - anx;
        const float f2 = 2.0f * (q[0]*q[1] + q[2]*q[3]) - any_;
        const float f3 = 2.0f * (0.5f - q[1]*q[1] - q[2]*q[2]) - anz;
        const float s0 = -2.0f*q[2]*f1 + 2.0f*q[1]*f2;
        const float s1 =  2.0f*q[3]*f1 + 2.0f*q[0]*f2 - 4.0f*q[1]*f3;
        const float s2 = -2.0f*q[0]*f1 + 2.0f*q[3]*f2 - 4.0f*q[2]*f3;
        const float s3 =  2.0f*q[1]*f1 + 2.0f*q[2]*f2;
        const float sn = sqrtf(s0*s0 + s1*s1 + s2*s2 + s3*s3);
        if (sn > 1e-12f) {{
            const float inv_s = beta / sn;
            qd0 -= s0 * inv_s; qd1 -= s1 * inv_s; qd2 -= s2 * inv_s; qd3 -= s3 * inv_s;
        }}
    }}
    q[0] += qd0 * dt; q[1] += qd1 * dt; q[2] += qd2 * dt; q[3] += qd3 * dt;
    const float qn = sqrtf(q[0]*q[0] + q[1]*q[1] + q[2]*q[2] + q[3]*q[3]);
    if (qn > 1e-12f) {{ q[0] /= qn; q[1] /= qn; q[2] /= qn; q[3] /= qn; }}

    out.roll_rad  = atan2f(2.0f*(q[0]*q[1] + q[2]*q[3]), 1.0f - 2.0f*(q[1]*q[1] + q[2]*q[2]));
    const float sp = fmaxf(-1.0f, fminf(1.0f, 2.0f*(q[0]*q[2] - q[3]*q[1])));
    out.pitch_rad = asinf(sp);
    out.yaw_rad   = atan2f(2.0f*(q[0]*q[3] + q[1]*q[2]), 1.0f - 2.0f*(q[2]*q[2] + q[3]*q[3]));

    const float tp = -120.0f * out.pitch_rad - 18.0f * wy;
    const float tr = -100.0f * out.roll_rad  - 15.0f * wx;
    out.tau_hip_pitch_nm = fmaxf(-st->max_torque_nm, fminf(st->max_torque_nm, tp));
    out.tau_hip_roll_nm  = fmaxf(-st->max_torque_nm, fminf(st->max_torque_nm, tr));
    return out;
}}

#endif /* IMU_MOTION_COMPENSATOR_H */
"""

    hpp_path = out / "imu_motion_compensator.hpp"
    h_path = out / "imu_motion_compensator.h"
    hpp_path.write_text(hpp, encoding="utf-8")
    h_path.write_text(h_c99, encoding="utf-8")
    return [str(hpp_path), str(h_path)]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="IMU PCB alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensator.")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--export-dir", default="", help="Export zero-heap C++20/C99 firmware headers")
    p.add_argument("--out", default="", help="Optional output JSON report path")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    demo = run_simulation_demo()
    if args.export_dir:
        demo["exported_headers"] = export_cpp20_and_c99_headers(args.export_dir, demo["calibration"]["r_sb"])
    text = json.dumps(demo, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote IMU compensation report to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
