#!/usr/bin/env python3
"""
Pelvic-Driven Gait Intent, Hip-Hiking Compensation & Distributed Multi-IMU Fusion.

Pure Python 3 standard library ONLY.
Exploits distributed IMUs across the backpack (T8 upper trunk), sacrum (S1
PelvicHub-8L), and per-joint segment rings (15x ICM-42688-P) to support
pelvic-driven walkers instead of fighting their natural compensations:

  1. Trunk vs. Pelvis Separation: q_lumbar = conj(q_pelvis_s1) * q_backpack_t8
  2. Pelvic-Driven Step Intent Trigger: pre-swing forward tilt + lateral shift +
     stance load + yaw advance with dwell debounce (80 ms), refractory lockout
     (450 ms), and temporary anti-fight pelvic compliance release (0.25x).
  3. Hip-Hiking & Circumduction Compensation: detects swing-side obliquity (>6.5 deg),
     pelvic yaw (>10 deg), or thigh abduction (>8 deg) and boosts hip/knee/ankle
     clearance torques (C1-smooth, IEC 80601-2-78 clamped & slew-limited).
  4. Distributed Joint-IMU Fusion: relative SO(3) joint angles cross-checked
     against encoders (6 deg / 50 ms mismatch -> IMU fallback & 0.40x torque cap),
     plus world-frame gravity feedforward compensating 10-20 deg pelvic tilt.
  5. Zero-heap Embedded C99 (.h) & Modern C++20 (.hpp) firmware header export.

DISCLAIMER: For research, simulation, and engineering prototyping only.
Requires accredited IEC 80601-2-78 / IEC 62304 / ISO 14971 verification and
regulatory clearance prior to human clinical use.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


G_ACCEL = 9.80665
Quat = Tuple[float, float, float, float]  # (w, x, y, z)


# ---------------------------------------------------------------------------
# 1. Quaternion & REP-103 ZYX Helpers
# ---------------------------------------------------------------------------

def quat_normalize(q: Quat) -> Quat:
    w, x, y, z = q
    if not all(math.isfinite(c) for c in (w, x, y, z)):
        return (1.0, 0.0, 0.0, 0.0)
    n = math.sqrt(w * w + x * x + y * y + z * z)
    if n < 1e-12:
        return (1.0, 0.0, 0.0, 0.0)
    return (w / n, x / n, y / n, z / n)


def quat_conj(q: Quat) -> Quat:
    return (q[0], -q[1], -q[2], -q[3])


def quat_mul(a: Quat, b: Quat) -> Quat:
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return quat_normalize((
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ))


def quat_to_rpy(q: Quat) -> Tuple[float, float, float]:
    """Convert unit quaternion [w, x, y, z] to ZYX (roll, pitch, yaw) radians."""
    w, x, y, z = quat_normalize(q)
    sinr_cosp = 2.0 * (w * x + y * z)
    cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    sinp = max(-1.0, min(1.0, 2.0 * (w * y - z * x)))
    pitch = math.asin(sinp)

    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(siny_cosp, cosy_cosp)
    return roll, pitch, yaw


def rpy_to_quat(roll: float, pitch: float, yaw: float) -> Quat:
    """Convert ZYX (roll, pitch, yaw) radians to unit quaternion [w, x, y, z]."""
    cr, sr = math.cos(0.5 * roll), math.sin(0.5 * roll)
    cp, sp = math.cos(0.5 * pitch), math.sin(0.5 * pitch)
    cy, sy = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return quat_normalize((
        cr * cp * cy + sr * sp * sy,
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
    ))


def relative_segment_rpy(q_parent: Quat, q_child: Quat) -> Tuple[float, float, float]:
    """Return child orientation expressed in parent frame as ZYX (roll, pitch, yaw)."""
    return quat_to_rpy(quat_mul(quat_conj(q_parent), q_child))


def _clamp(v: float, lo: float, hi: float) -> float:
    if not math.isfinite(v):
        return 0.0
    return max(lo, min(hi, v))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 2. Trunk (Backpack T8) vs. Pelvis (Sacrum S1) Separation
# ---------------------------------------------------------------------------

def separate_trunk_and_pelvis(
    q_pelvis_s1: Quat,
    q_backpack_t8: Optional[Quat] = None,
) -> Dict[str, Any]:
    """Separate true pelvic orientation from lumbar/upper-trunk lean.

    If q_backpack_t8 is omitted (single-IMU mode), flags lumbar uncertainty and
    applies a conservative 0.85 gain scale.
    """
    if not all(math.isfinite(c) for c in q_pelvis_s1):
        return {
            "pelvis_rpy_rad": (0.0, 0.0, 0.0),
            "lumbar_rpy_rad": (0.0, 0.0, 0.0),
            "trunk_rpy_rad": (0.0, 0.0, 0.0),
            "single_imu_lumbar_uncertainty": True,
            "gain_scale": 0.0,
            "nan_fault": True,
        }
    p_rpy = quat_to_rpy(q_pelvis_s1)
    if q_backpack_t8 is None:
        return {
            "pelvis_rpy_rad": p_rpy,
            "lumbar_rpy_rad": (0.0, 0.0, 0.0),
            "trunk_rpy_rad": p_rpy,
            "single_imu_lumbar_uncertainty": True,
            "gain_scale": 0.85,
            "nan_fault": False,
        }
    if not all(math.isfinite(c) for c in q_backpack_t8):
        return {
            "pelvis_rpy_rad": p_rpy,
            "lumbar_rpy_rad": (0.0, 0.0, 0.0),
            "trunk_rpy_rad": p_rpy,
            "single_imu_lumbar_uncertainty": True,
            "gain_scale": 0.85,
            "nan_fault": True,
        }
    t_rpy = quat_to_rpy(q_backpack_t8)
    l_rpy = relative_segment_rpy(q_pelvis_s1, q_backpack_t8)
    return {
        "pelvis_rpy_rad": p_rpy,
        "lumbar_rpy_rad": l_rpy,
        "trunk_rpy_rad": t_rpy,
        "single_imu_lumbar_uncertainty": False,
        "gain_scale": 1.0,
        "nan_fault": False,
    }


# ---------------------------------------------------------------------------
# 3. Pelvic-Driven Step Intent Trigger (Anti-Fight Compliance Release)
# ---------------------------------------------------------------------------

@dataclass
class PelvicIntentConfig:
    pitch_thresh_rad: float = math.radians(4.0)
    roll_thresh_rad: float = math.radians(3.0)
    yaw_thresh_rad: float = math.radians(3.0)
    yaw_vel_thresh_rad_s: float = math.radians(15.0)
    stance_grf_ratio_min: float = 0.58
    dwell_s: float = 0.08
    refractory_s: float = 0.45
    release_duration_s: float = 0.25
    compliance_release_scale: float = 0.25


class PelvicIntentTrigger:
    """Detects pre-swing pelvic propulsion to initiate steps without fighting the user."""

    def __init__(self, cfg: Optional[PelvicIntentConfig] = None) -> None:
        self.cfg = cfg or PelvicIntentConfig()
        self._dwell_left_s = 0.0
        self._dwell_right_s = 0.0
        self._refractory_s = 0.0
        self._release_s = 0.0

    def reset(self) -> None:
        self._dwell_left_s = 0.0
        self._dwell_right_s = 0.0
        self._refractory_s = 0.0
        self._release_s = 0.0

    def step(
        self,
        pelvic_pitch_rad: float,
        pelvic_roll_rad: float,
        pelvic_yaw_rad: float,
        pelvic_yaw_vel_rad_s: float,
        grf_left_n: float,
        grf_right_n: float,
        dt_s: float,
    ) -> Dict[str, Any]:
        """Update intent state machine.

        Sign convention:
          - pelvic_pitch_rad > 0: forward pelvic tilt (propulsion cue)
          - pelvic_roll_rad > 0: weight shift onto RIGHT stance -> step LEFT swing
          - pelvic_roll_rad < 0: weight shift onto LEFT stance -> step RIGHT swing
        """
        vals = (pelvic_pitch_rad, pelvic_roll_rad, pelvic_yaw_rad, pelvic_yaw_vel_rad_s, grf_left_n, grf_right_n, dt_s)
        if not all(math.isfinite(x) for x in vals) or dt_s <= 0.0:
            return {
                "intent_event": "NONE",
                "pelvic_compliance_scale": 1.0,
                "refractory_active": self._refractory_s > 0.0,
                "nan_fault": True,
            }

        self._refractory_s = max(0.0, self._refractory_s - dt_s)
        self._release_s = max(0.0, self._release_s - dt_s)

        total_grf = max(0.0, grf_left_n) + max(0.0, grf_right_n)
        ratio_l = (max(0.0, grf_left_n) / total_grf) if total_grf > 1e-3 else 0.5
        ratio_r = (max(0.0, grf_right_n) / total_grf) if total_grf > 1e-3 else 0.5

        pitch_ok = pelvic_pitch_rad >= self.cfg.pitch_thresh_rad
        yaw_ok = (abs(pelvic_yaw_rad) >= self.cfg.yaw_thresh_rad) or (
            abs(pelvic_yaw_vel_rad_s) >= self.cfg.yaw_vel_thresh_rad_s
        )
        # Allow pure pitch+roll+load or with yaw advance (yaw reinforces intent)
        right_shift_ok = (pelvic_roll_rad >= self.cfg.roll_thresh_rad) and (ratio_r >= self.cfg.stance_grf_ratio_min)
        left_shift_ok = (pelvic_roll_rad <= -self.cfg.roll_thresh_rad) and (ratio_l >= self.cfg.stance_grf_ratio_min)

        event = "NONE"
        if self._refractory_s <= 0.0:
            if pitch_ok and left_shift_ok:
                self._dwell_right_s += dt_s
                self._dwell_left_s = 0.0
            elif pitch_ok and right_shift_ok:
                self._dwell_left_s += dt_s
                self._dwell_right_s = 0.0
            else:
                self._dwell_left_s = 0.0
                self._dwell_right_s = 0.0

            if self._dwell_right_s >= self.cfg.dwell_s:
                event = "STEP_INTENT_RIGHT"
                self._dwell_right_s = 0.0
                self._refractory_s = self.cfg.refractory_s
                self._release_s = self.cfg.release_duration_s
            elif self._dwell_left_s >= self.cfg.dwell_s:
                event = "STEP_INTENT_LEFT"
                self._dwell_left_s = 0.0
                self._refractory_s = self.cfg.refractory_s
                self._release_s = self.cfg.release_duration_s
        else:
            self._dwell_left_s = 0.0
            self._dwell_right_s = 0.0

        compliance_scale = self.cfg.compliance_release_scale if self._release_s > 0.0 else 1.0
        return {
            "intent_event": event,
            "yaw_reinforced": yaw_ok,
            "pelvic_compliance_scale": compliance_scale,
            "refractory_active": self._refractory_s > 0.0,
            "grf_ratio_left": round(ratio_l, 3),
            "grf_ratio_right": round(ratio_r, 3),
            "nan_fault": False,
        }


# ---------------------------------------------------------------------------
# 4. Hip-Hiking & Circumduction Clearance Compensation
# ---------------------------------------------------------------------------

@dataclass
class HipHikingConfig:
    swing_phase_lo: float = 0.62
    swing_phase_hi: float = 0.90
    hip_hiking_start_rad: float = math.radians(6.5)
    hip_hiking_full_rad: float = math.radians(12.0)
    yaw_start_rad: float = math.radians(10.0)
    yaw_full_rad: float = math.radians(18.0)
    circum_start_rad: float = math.radians(8.0)
    circum_full_rad: float = math.radians(15.0)
    max_hip_flex_boost_nm: float = 22.0
    max_knee_flex_boost_nm: float = 18.0
    max_ankle_df_boost_nm: float = 12.0
    max_slew_nm_s: float = 350.0


class PelvicCompensationController:
    """Translates swing-phase hip-hiking/circumduction into clearance assist instead of pelvic lock."""

    def __init__(self, cfg: Optional[HipHikingConfig] = None) -> None:
        self.cfg = cfg or HipHikingConfig()
        self._prev_hip = 0.0
        self._prev_knee = 0.0
        self._prev_ankle = 0.0

    def _slew(self, target: float, prev: float, limit: float, dt_s: float) -> float:
        clamped = _clamp(target, 0.0, limit)
        max_step = self.cfg.max_slew_nm_s * max(dt_s, 1e-4)
        return _clamp(prev + _clamp(clamped - prev, -max_step, max_step), 0.0, limit)

    def step(
        self,
        gait_phase: float,
        swing_hip_hiking_rad: float,
        pelvic_yaw_rad: float,
        thigh_abduction_rad: float,
        dt_s: float = 0.005,
    ) -> Dict[str, Any]:
        vals = (gait_phase, swing_hip_hiking_rad, pelvic_yaw_rad, thigh_abduction_rad, dt_s)
        if not all(math.isfinite(x) for x in vals) or dt_s <= 0.0:
            return {
                "compensation_detected": False,
                "severity": 0.0,
                "delta_tau_hip_flex_nm": 0.0,
                "delta_tau_knee_flex_nm": 0.0,
                "delta_tau_ankle_df_nm": 0.0,
                "anti_fight_pelvic_pd_scale": 1.0,
                "nan_fault": True,
            }

        in_swing = self.cfg.swing_phase_lo <= gait_phase <= self.cfg.swing_phase_hi
        if not in_swing:
            severity = 0.0
        else:
            s_hike = _smoothstep(self.cfg.hip_hiking_start_rad, self.cfg.hip_hiking_full_rad, abs(swing_hip_hiking_rad))
            s_yaw = _smoothstep(self.cfg.yaw_start_rad, self.cfg.yaw_full_rad, abs(pelvic_yaw_rad))
            s_circ = _smoothstep(self.cfg.circum_start_rad, self.cfg.circum_full_rad, abs(thigh_abduction_rad))
            severity = max(s_hike, s_yaw, s_circ)

        t_hip = self._slew(severity * self.cfg.max_hip_flex_boost_nm, self._prev_hip, self.cfg.max_hip_flex_boost_nm, dt_s)
        t_knee = self._slew(severity * self.cfg.max_knee_flex_boost_nm, self._prev_knee, self.cfg.max_knee_flex_boost_nm, dt_s)
        t_ankle = self._slew(severity * self.cfg.max_ankle_df_boost_nm, self._prev_ankle, self.cfg.max_ankle_df_boost_nm, dt_s)
        self._prev_hip, self._prev_knee, self._prev_ankle = t_hip, t_knee, t_ankle

        # Yield pelvic PD proportionally when patient is actively hiking/rotating to clear foot
        anti_fight_scale = 1.0 - 0.65 * severity
        return {
            "compensation_detected": severity > 0.05,
            "severity": round(severity, 4),
            "delta_tau_hip_flex_nm": round(t_hip, 4),
            "delta_tau_knee_flex_nm": round(t_knee, 4),
            "delta_tau_ankle_df_nm": round(t_ankle, 4),
            "anti_fight_pelvic_pd_scale": round(anti_fight_scale, 4),
            "nan_fault": False,
        }


# ---------------------------------------------------------------------------
# 5. Distributed Joint-IMU Fusion, Encoder Cross-Check & World-Frame Gravity
# ---------------------------------------------------------------------------

@dataclass
class JointImuFusionConfig:
    thigh_len_m: float = 0.43
    shank_len_m: float = 0.42
    thigh_com_ratio: float = 0.433   # Winter (2009)
    shank_com_ratio: float = 0.433
    thigh_mass_kg: float = 7.5
    shank_mass_kg: float = 3.5
    mismatch_thresh_rad: float = math.radians(6.0)
    mismatch_dwell_s: float = 0.05
    degraded_torque_cap: float = 0.40


class DistributedJointImuFusion:
    """Fuses pelvic/thigh/shank/foot IMUs with joint encoders and world-frame gravity."""

    def __init__(self, cfg: Optional[JointImuFusionConfig] = None) -> None:
        self.cfg = cfg or JointImuFusionConfig()
        self._mismatch_time_s = 0.0
        self._fault_latched = False

    def reset(self) -> None:
        self._mismatch_time_s = 0.0
        self._fault_latched = False

    def step(
        self,
        q_pelvis: Quat,
        q_thigh: Quat,
        q_shank: Quat,
        q_foot: Quat,
        q_hip_enc_rad: float,
        q_knee_enc_rad: float,
        q_ankle_enc_rad: float,
        dt_s: float = 0.005,
    ) -> Dict[str, Any]:
        scalars = (q_hip_enc_rad, q_knee_enc_rad, q_ankle_enc_rad, dt_s)
        quats = q_pelvis + q_thigh + q_shank + q_foot
        if not all(math.isfinite(x) for x in scalars + quats) or dt_s <= 0.0:
            return {
                "fault": "NAN_INPUT_FAULT",
                "torque_cap_scale": 0.0,
                "using_imu_fallback": True,
                "q_hip_rad": 0.0,
                "q_knee_rad": 0.0,
                "q_ankle_rad": 0.0,
                "tau_g_hip_world_nm": 0.0,
                "tau_g_knee_world_nm": 0.0,
                "tau_g_hip_vertical_ref_nm": 0.0,
            }

        # Relative SO(3) joint pitch angles from distributed IMUs
        q_hip_imu = relative_segment_rpy(q_pelvis, q_thigh)[1]
        q_knee_imu = relative_segment_rpy(q_thigh, q_shank)[1]
        q_ankle_imu = relative_segment_rpy(q_shank, q_foot)[1]

        res_hip = abs(q_hip_enc_rad - q_hip_imu)
        res_knee = abs(q_knee_enc_rad - q_knee_imu)
        res_ankle = abs(q_ankle_enc_rad - q_ankle_imu)
        max_res = max(res_hip, res_knee, res_ankle)

        if max_res > self.cfg.mismatch_thresh_rad:
            self._mismatch_time_s += dt_s
        else:
            self._mismatch_time_s = 0.0
            self._fault_latched = False

        if self._mismatch_time_s >= self.cfg.mismatch_dwell_s:
            self._fault_latched = True

        if self._fault_latched:
            out_hip, out_knee, out_ankle = q_hip_imu, q_knee_imu, q_ankle_imu
            cap = self.cfg.degraded_torque_cap
            fault = "ENCODER_IMU_MISMATCH"
        else:
            out_hip, out_knee, out_ankle = q_hip_enc_rad, q_knee_enc_rad, q_ankle_enc_rad
            cap = 1.0
            fault = "OK"

        # World-frame gravity feedforward using true IMU inclinations (fixes pelvic-tilt error)
        thigh_world_pitch = quat_to_rpy(q_thigh)[1]
        shank_world_pitch = quat_to_rpy(q_shank)[1]
        l_t_com = self.cfg.thigh_len_m * self.cfg.thigh_com_ratio
        l_s_com = self.cfg.shank_len_m * self.cfg.shank_com_ratio

        tau_g_knee_world = self.cfg.shank_mass_kg * G_ACCEL * l_s_com * math.sin(shank_world_pitch)
        tau_g_hip_world = (
            self.cfg.thigh_mass_kg * G_ACCEL * l_t_com * math.sin(thigh_world_pitch)
            + self.cfg.shank_mass_kg * G_ACCEL * (
                self.cfg.thigh_len_m * math.sin(thigh_world_pitch)
                + l_s_com * math.sin(shank_world_pitch)
            )
        )

        # Reference assuming vertical pelvis (pelvis_pitch == 0)
        th_vert = q_hip_enc_rad
        sh_vert = q_hip_enc_rad + q_knee_enc_rad
        tau_g_hip_vert = (
            self.cfg.thigh_mass_kg * G_ACCEL * l_t_com * math.sin(th_vert)
            + self.cfg.shank_mass_kg * G_ACCEL * (
                self.cfg.thigh_len_m * math.sin(th_vert)
                + l_s_com * math.sin(sh_vert)
            )
        )

        return {
            "fault": fault,
            "using_imu_fallback": self._fault_latched,
            "torque_cap_scale": cap,
            "max_residual_deg": round(math.degrees(max_res), 3),
            "q_hip_rad": round(out_hip, 5),
            "q_knee_rad": round(out_knee, 5),
            "q_ankle_rad": round(out_ankle, 5),
            "q_hip_imu_rad": round(q_hip_imu, 5),
            "q_knee_imu_rad": round(q_knee_imu, 5),
            "q_ankle_imu_rad": round(q_ankle_imu, 5),
            "tau_g_hip_world_nm": round(tau_g_hip_world, 4),
            "tau_g_knee_world_nm": round(tau_g_knee_world, 4),
            "tau_g_hip_vertical_ref_nm": round(tau_g_hip_vert, 4),
        }


# ---------------------------------------------------------------------------
# 6. Zero-Heap C99 (.h) & C++20 (.hpp) Codegen
# ---------------------------------------------------------------------------

def emit_c99_header(path: Path) -> None:
    """Emit zero-heap Embedded C99 pelvic_multi_imu_gait.h header."""
    code = r"""#ifndef PELVIC_MULTI_IMU_GAIT_H
#define PELVIC_MULTI_IMU_GAIT_H

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PMIG_G_ACCEL                (9.80665f)
#define PMIG_DEG_TO_RAD             (0.017453292519943295f)
#define PMIG_MISMATCH_RAD           (6.0f * PMIG_DEG_TO_RAD)
#define PMIG_MISMATCH_DWELL_S       (0.05f)
#define PMIG_DEGRADED_TORQUE_CAP    (0.40f)
#define PMIG_COMPLIANCE_RELEASE     (0.25f)

typedef enum {
    PMIG_INTENT_NONE = 0,
    PMIG_INTENT_LEFT = 1,
    PMIG_INTENT_RIGHT = 2
} pmig_intent_t;

typedef struct {
    float dwell_left_s;
    float dwell_right_s;
    float refractory_s;
    float release_s;
    float prev_hip_boost;
    float prev_knee_boost;
    float prev_ankle_boost;
    float mismatch_time_s;
    uint8_t mismatch_latched;
} pmig_state_t;

typedef struct {
    pmig_intent_t intent;
    float pelvic_compliance_scale;
    float delta_tau_hip_nm;
    float delta_tau_knee_nm;
    float delta_tau_ankle_nm;
    float tau_g_hip_world_nm;
    float tau_g_knee_world_nm;
    float torque_cap_scale;
    uint8_t encoder_imu_mismatch;
} pmig_output_t;

static inline float pmig_clamp(float v, float lo, float hi) {
    if (!isfinite(v)) return 0.0f;
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

static inline float pmig_smoothstep(float e0, float e1, float x) {
    if (e1 <= e0) return (x >= e1) ? 1.0f : 0.0f;
    const float t = pmig_clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

static inline void pmig_init(pmig_state_t* st) {
    st->dwell_left_s = 0.0f;
    st->dwell_right_s = 0.0f;
    st->refractory_s = 0.0f;
    st->release_s = 0.0f;
    st->prev_hip_boost = 0.0f;
    st->prev_knee_boost = 0.0f;
    st->prev_ankle_boost = 0.0f;
    st->mismatch_time_s = 0.0f;
    st->mismatch_latched = 0U;
}

static inline pmig_output_t pmig_step(
    pmig_state_t* st,
    float pelvic_pitch_rad,
    float pelvic_roll_rad,
    float grf_left_n,
    float grf_right_n,
    float gait_phase,
    float swing_hip_hiking_rad,
    float thigh_abduction_rad,
    float thigh_world_pitch_rad,
    float shank_world_pitch_rad,
    float q_hip_enc_rad,
    float q_hip_imu_rad,
    float dt_s
) {
    pmig_output_t out = {PMIG_INTENT_NONE, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0U};
    if (!isfinite(pelvic_pitch_rad) || !isfinite(pelvic_roll_rad) || !isfinite(dt_s) || dt_s <= 0.0f) {
        out.torque_cap_scale = 0.0f;
        return out;
    }

    st->refractory_s = (st->refractory_s > dt_s) ? (st->refractory_s - dt_s) : 0.0f;
    st->release_s = (st->release_s > dt_s) ? (st->release_s - dt_s) : 0.0f;

    const float tot_grf = (grf_left_n > 0.0f ? grf_left_n : 0.0f) + (grf_right_n > 0.0f ? grf_right_n : 0.0f);
    const float ratio_l = (tot_grf > 1e-3f) ? ((grf_left_n > 0.0f ? grf_left_n : 0.0f) / tot_grf) : 0.5f;
    const float ratio_r = (tot_grf > 1e-3f) ? ((grf_right_n > 0.0f ? grf_right_n : 0.0f) / tot_grf) : 0.5f;

    if (st->refractory_s <= 0.0f && pelvic_pitch_rad >= 4.0f * PMIG_DEG_TO_RAD) {
        if (pelvic_roll_rad <= -3.0f * PMIG_DEG_TO_RAD && ratio_l >= 0.58f) {
            st->dwell_right_s += dt_s;
            st->dwell_left_s = 0.0f;
        } else if (pelvic_roll_rad >= 3.0f * PMIG_DEG_TO_RAD && ratio_r >= 0.58f) {
            st->dwell_left_s += dt_s;
            st->dwell_right_s = 0.0f;
        } else {
            st->dwell_left_s = 0.0f;
            st->dwell_right_s = 0.0f;
        }
        if (st->dwell_right_s >= 0.08f) {
            out.intent = PMIG_INTENT_RIGHT;
            st->dwell_right_s = 0.0f;
            st->refractory_s = 0.45f;
            st->release_s = 0.25f;
        } else if (st->dwell_left_s >= 0.08f) {
            out.intent = PMIG_INTENT_LEFT;
            st->dwell_left_s = 0.0f;
            st->refractory_s = 0.45f;
            st->release_s = 0.25f;
        }
    }
    out.pelvic_compliance_scale = (st->release_s > 0.0f) ? PMIG_COMPLIANCE_RELEASE : 1.0f;

    float sev = 0.0f;
    if (gait_phase >= 0.62f && gait_phase <= 0.90f) {
        const float s_hike = pmig_smoothstep(6.5f * PMIG_DEG_TO_RAD, 12.0f * PMIG_DEG_TO_RAD, fabsf(swing_hip_hiking_rad));
        const float s_circ = pmig_smoothstep(8.0f * PMIG_DEG_TO_RAD, 15.0f * PMIG_DEG_TO_RAD, fabsf(thigh_abduction_rad));
        sev = (s_hike > s_circ) ? s_hike : s_circ;
    }
    const float max_step = 350.0f * dt_s;
    out.delta_tau_hip_nm = pmig_clamp(st->prev_hip_boost + pmig_clamp(sev * 22.0f - st->prev_hip_boost, -max_step, max_step), 0.0f, 22.0f);
    out.delta_tau_knee_nm = pmig_clamp(st->prev_knee_boost + pmig_clamp(sev * 18.0f - st->prev_knee_boost, -max_step, max_step), 0.0f, 18.0f);
    out.delta_tau_ankle_nm = pmig_clamp(st->prev_ankle_boost + pmig_clamp(sev * 12.0f - st->prev_ankle_boost, -max_step, max_step), 0.0f, 12.0f);
    st->prev_hip_boost = out.delta_tau_hip_nm;
    st->prev_knee_boost = out.delta_tau_knee_nm;
    st->prev_ankle_boost = out.delta_tau_ankle_nm;

    if (fabsf(q_hip_enc_rad - q_hip_imu_rad) > PMIG_MISMATCH_RAD) {
        st->mismatch_time_s += dt_s;
    } else {
        st->mismatch_time_s = 0.0f;
        st->mismatch_latched = 0U;
    }
    if (st->mismatch_time_s >= PMIG_MISMATCH_DWELL_S) {
        st->mismatch_latched = 1U;
    }
    out.encoder_imu_mismatch = st->mismatch_latched;
    out.torque_cap_scale = st->mismatch_latched ? PMIG_DEGRADED_TORQUE_CAP : 1.0f;

    const float l_t = 0.43f, l_s = 0.42f, m_t = 7.5f, m_s = 3.5f, c = 0.433f;
    out.tau_g_knee_world_nm = m_s * PMIG_G_ACCEL * (l_s * c) * sinf(shank_world_pitch_rad);
    out.tau_g_hip_world_nm = m_t * PMIG_G_ACCEL * (l_t * c) * sinf(thigh_world_pitch_rad)
        + m_s * PMIG_G_ACCEL * (l_t * sinf(thigh_world_pitch_rad) + (l_s * c) * sinf(shank_world_pitch_rad));
    return out;
}

#ifdef __cplusplus
}
#endif

#endif /* PELVIC_MULTI_IMU_GAIT_H */
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")


def emit_cpp20_header(path: Path) -> None:
    """Emit zero-heap Modern C++20 pelvic_multi_imu_gait.hpp header."""
    code = r"""#ifndef PELVIC_MULTI_IMU_GAIT_HPP
#define PELVIC_MULTI_IMU_GAIT_HPP

#include <cmath>
#include <cstdint>

namespace gait_pelvic {

inline constexpr float kG = 9.80665f;
inline constexpr float kDeg2Rad = 0.017453292519943295f;
inline constexpr float kMismatchRad = 6.0f * kDeg2Rad;
inline constexpr float kMismatchDwellS = 0.05f;
inline constexpr float kDegradedTorqueCap = 0.40f;
inline constexpr float kComplianceRelease = 0.25f;

enum class StepIntent : uint8_t {
    None = 0,
    Left = 1,
    Right = 2
};

struct Output {
    StepIntent intent{StepIntent::None};
    float pelvic_compliance_scale{1.0f};
    float delta_tau_hip_nm{0.0f};
    float delta_tau_knee_nm{0.0f};
    float delta_tau_ankle_nm{0.0f};
    float tau_g_hip_world_nm{0.0f};
    float tau_g_knee_world_nm{0.0f};
    float torque_cap_scale{1.0f};
    bool encoder_imu_mismatch{false};
};

class PelvicMultiImuController {
public:
    static constexpr float clamp(float v, float lo, float hi) noexcept {
        if (!std::isfinite(v)) return 0.0f;
        return (v < lo) ? lo : ((v > hi) ? hi : v);
    }

    static constexpr float smoothstep(float e0, float e1, float x) noexcept {
        if (e1 <= e0) return (x >= e1) ? 1.0f : 0.0f;
        const float t = clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
        return t * t * (3.0f - 2.0f * t);
    }

    Output step(
        float pelvic_pitch_rad,
        float pelvic_roll_rad,
        float grf_left_n,
        float grf_right_n,
        float gait_phase,
        float swing_hip_hiking_rad,
        float thigh_abduction_rad,
        float thigh_world_pitch_rad,
        float shank_world_pitch_rad,
        float q_hip_enc_rad,
        float q_hip_imu_rad,
        float dt_s
    ) noexcept {
        Output out{};
        if (!std::isfinite(pelvic_pitch_rad) || !std::isfinite(pelvic_roll_rad) || !std::isfinite(dt_s) || dt_s <= 0.0f) {
            out.torque_cap_scale = 0.0f;
            return out;
        }

        refractory_s_ = (refractory_s_ > dt_s) ? (refractory_s_ - dt_s) : 0.0f;
        release_s_ = (release_s_ > dt_s) ? (release_s_ - dt_s) : 0.0f;

        const float gl = (grf_left_n > 0.0f) ? grf_left_n : 0.0f;
        const float gr = (grf_right_n > 0.0f) ? grf_right_n : 0.0f;
        const float tot = gl + gr;
        const float ratio_l = (tot > 1e-3f) ? (gl / tot) : 0.5f;
        const float ratio_r = (tot > 1e-3f) ? (gr / tot) : 0.5f;

        if (refractory_s_ <= 0.0f && pelvic_pitch_rad >= 4.0f * kDeg2Rad) {
            if (pelvic_roll_rad <= -3.0f * kDeg2Rad && ratio_l >= 0.58f) {
                dwell_right_s_ += dt_s;
                dwell_left_s_ = 0.0f;
            } else if (pelvic_roll_rad >= 3.0f * kDeg2Rad && ratio_r >= 0.58f) {
                dwell_left_s_ += dt_s;
                dwell_right_s_ = 0.0f;
            } else {
                dwell_left_s_ = 0.0f;
                dwell_right_s_ = 0.0f;
            }
            if (dwell_right_s_ >= 0.08f) {
                out.intent = StepIntent::Right;
                dwell_right_s_ = 0.0f;
                refractory_s_ = 0.45f;
                release_s_ = 0.25f;
            } else if (dwell_left_s_ >= 0.08f) {
                out.intent = StepIntent::Left;
                dwell_left_s_ = 0.0f;
                refractory_s_ = 0.45f;
                release_s_ = 0.25f;
            }
        }
        out.pelvic_compliance_scale = (release_s_ > 0.0f) ? kComplianceRelease : 1.0f;

        float sev = 0.0f;
        if (gait_phase >= 0.62f && gait_phase <= 0.90f) {
            const float s_hike = smoothstep(6.5f * kDeg2Rad, 12.0f * kDeg2Rad, std::fabs(swing_hip_hiking_rad));
            const float s_circ = smoothstep(8.0f * kDeg2Rad, 15.0f * kDeg2Rad, std::fabs(thigh_abduction_rad));
            sev = (s_hike > s_circ) ? s_hike : s_circ;
        }
        const float max_step = 350.0f * dt_s;
        prev_hip_ = clamp(prev_hip_ + clamp(sev * 22.0f - prev_hip_, -max_step, max_step), 0.0f, 22.0f);
        prev_knee_ = clamp(prev_knee_ + clamp(sev * 18.0f - prev_knee_, -max_step, max_step), 0.0f, 18.0f);
        prev_ankle_ = clamp(prev_ankle_ + clamp(sev * 12.0f - prev_ankle_, -max_step, max_step), 0.0f, 12.0f);
        out.delta_tau_hip_nm = prev_hip_;
        out.delta_tau_knee_nm = prev_knee_;
        out.delta_tau_ankle_nm = prev_ankle_;

        if (std::fabs(q_hip_enc_rad - q_hip_imu_rad) > kMismatchRad) {
            mismatch_time_s_ += dt_s;
        } else {
            mismatch_time_s_ = 0.0f;
            mismatch_latched_ = false;
        }
        if (mismatch_time_s_ >= kMismatchDwellS) {
            mismatch_latched_ = true;
        }
        out.encoder_imu_mismatch = mismatch_latched_;
        out.torque_cap_scale = mismatch_latched_ ? kDegradedTorqueCap : 1.0f;

        constexpr float l_t = 0.43f, l_s = 0.42f, m_t = 7.5f, m_s = 3.5f, c = 0.433f;
        out.tau_g_knee_world_nm = m_s * kG * (l_s * c) * std::sin(shank_world_pitch_rad);
        out.tau_g_hip_world_nm = m_t * kG * (l_t * c) * std::sin(thigh_world_pitch_rad)
            + m_s * kG * (l_t * std::sin(thigh_world_pitch_rad) + (l_s * c) * std::sin(shank_world_pitch_rad));
        return out;
    }

private:
    float dwell_left_s_{0.0f};
    float dwell_right_s_{0.0f};
    float refractory_s_{0.0f};
    float release_s_{0.0f};
    float prev_hip_{0.0f};
    float prev_knee_{0.0f};
    float prev_ankle_{0.0f};
    float mismatch_time_s_{0.0f};
    bool mismatch_latched_{false};
};

}  // namespace gait_pelvic

#endif  // PELVIC_MULTI_IMU_GAIT_HPP
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")


# ---------------------------------------------------------------------------
# 7. Demo & CLI
# ---------------------------------------------------------------------------

def run_demo() -> Dict[str, Any]:
    q_s1 = rpy_to_quat(0.0, math.radians(6.0), 0.0)
    q_t8 = rpy_to_quat(0.0, math.radians(18.0), 0.0)
    sep = separate_trunk_and_pelvis(q_s1, q_t8)

    trigger = PelvicIntentTrigger()
    intent_res: Dict[str, Any] = {}
    for _ in range(18):  # 90 ms @ 5 ms
        intent_res = trigger.step(
            pelvic_pitch_rad=math.radians(5.5),
            pelvic_roll_rad=math.radians(-4.2),
            pelvic_yaw_rad=math.radians(4.0),
            pelvic_yaw_vel_rad_s=math.radians(18.0),
            grf_left_n=520.0,
            grf_right_n=210.0,
            dt_s=0.005,
        )

    comp = PelvicCompensationController()
    comp_res: Dict[str, Any] = {}
    for _ in range(25):
        comp_res = comp.step(
            gait_phase=0.74,
            swing_hip_hiking_rad=math.radians(9.5),
            pelvic_yaw_rad=math.radians(12.0),
            thigh_abduction_rad=math.radians(10.5),
            dt_s=0.005,
        )

    fusion = DistributedJointImuFusion()
    q_p = rpy_to_quat(0.0, math.radians(15.0), 0.0)
    q_t = rpy_to_quat(0.0, math.radians(25.0), 0.0)
    q_s = rpy_to_quat(0.0, math.radians(55.0), 0.0)
    q_f = rpy_to_quat(0.0, math.radians(50.0), 0.0)
    fusion_res = fusion.step(
        q_pelvis=q_p, q_thigh=q_t, q_shank=q_s, q_foot=q_f,
        q_hip_enc_rad=math.radians(10.0),
        q_knee_enc_rad=math.radians(30.0),
        q_ankle_enc_rad=math.radians(-5.0),
        dt_s=0.005,
    )

    return {
        "trunk_pelvis_separation": {
            "pelvis_pitch_deg": round(math.degrees(sep["pelvis_rpy_rad"][1]), 3),
            "trunk_pitch_deg": round(math.degrees(sep["trunk_rpy_rad"][1]), 3),
            "lumbar_flex_deg": round(math.degrees(sep["lumbar_rpy_rad"][1]), 3),
            "single_imu_lumbar_uncertainty": sep["single_imu_lumbar_uncertainty"],
        },
        "pelvic_intent_trigger": intent_res,
        "hip_hiking_compensation": comp_res,
        "distributed_joint_imu_fusion": fusion_res,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Pelvic-Driven Gait Intent & Multi-IMU Fusion Controller")
    parser.add_argument("--demo", action="store_true", help="Run demo scenarios and print JSON")
    parser.add_argument("--out-dir", type=Path, help="Export JSON summary + C99/C++20 headers")
    parser.add_argument("--emit-c", type=Path, help="Write zero-heap C99 pelvic_multi_imu_gait.h")
    parser.add_argument("--emit-cpp", type=Path, help="Write zero-heap C++20 pelvic_multi_imu_gait.hpp")
    args = parser.parse_args(argv)

    if args.emit_c:
        emit_c99_header(args.emit_c)
    if args.emit_cpp:
        emit_cpp20_header(args.emit_cpp)

    report = run_demo()
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "pelvic_multi_imu_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        emit_c99_header(args.out_dir / "pelvic_multi_imu_gait.h")
        emit_cpp20_header(args.out_dir / "pelvic_multi_imu_gait.hpp")

    if args.demo or (not args.emit_c and not args.emit_cpp):
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
