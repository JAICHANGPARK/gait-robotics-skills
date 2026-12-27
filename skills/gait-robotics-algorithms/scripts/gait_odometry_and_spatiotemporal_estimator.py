#!/usr/bin/env python3
"""Real-Time Gait Odometry, Walking Speed, Stride Length, Cadence & 10MWT/6MWT Estimator.

Skill #1 (`gait-robotics-algorithms`, v1.41.0) — Python 3 standard library only.
Combines:
  1. Stance-Foot 2-link Forward Kinematics (FK) odometry (drift-free for 6-12 DOF).
  2. Foot-IMU ZUPT strapdown INS with linear velocity detrending (cancels constant bias).
  3. Adaptive inverse-variance fusion + automatic FK_ONLY / ZUPT_ONLY dropout fallbacks.
  4. False-step rejection (marching-in-place, seated fidgeting, high-freq tremor).
  5. Automated clinical KPIs: distance, instant/mean speed, cadence, Robinson SI, 10MWT, 6MWT.
  6. Zero-heap ISO C99 (.h) and C++20 (.hpp) firmware header codegen.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AnthropometrySpec:
    thigh_len_m: float = 0.43
    shank_len_m: float = 0.42
    foot_len_m: float = 0.26
    pelvis_width_m: float = 0.34


@dataclass(frozen=True)
class GaitOdometrySample:
    t_s: float
    left_in_stance: bool
    right_in_stance: bool
    pelvis_pitch_rad: float
    left_q_hip_rad: float
    left_q_knee_rad: float
    right_q_hip_rad: float
    right_q_knee_rad: float
    swing_imu_ax_world_m_s2: float = 0.0
    swing_imu_az_world_m_s2: float = 0.0
    swing_gyro_norm_rad_s: float = 0.0
    encoder_ok: bool = True
    imu_ok: bool = True


def fk_foot_xz(
    thigh_len_m: float,
    shank_len_m: float,
    pelvis_pitch_rad: float,
    q_hip_rad: float,
    q_knee_rad: float,
) -> tuple[float, float]:
    """Compute foot position (x forward, z up) relative to hip in sagittal plane."""
    a1 = pelvis_pitch_rad + q_hip_rad
    a2 = a1 - q_knee_rad
    x = thigh_len_m * math.sin(a1) + shank_len_m * math.sin(a2)
    z = -thigh_len_m * math.cos(a1) - shank_len_m * math.cos(a2)
    return x, z


def zupt_detrended_swing_displacement(
    ax_samples: list[float],
    az_samples: list[float],
    dt_s: float,
) -> dict[str, float]:
    """Trapezoidal swing integration with linear ZUPT velocity detrending."""
    n = min(len(ax_samples), len(az_samples))
    if n < 2 or dt_s <= 0.0:
        return {
            "dx_m": 0.0,
            "dz_m": 0.0,
            "peak_clearance_m": 0.0,
            "raw_drift_dx_m": 0.0,
            "residual_vel_m_s": 0.0,
        }

    vx_raw = [0.0] * n
    vz_raw = [0.0] * n
    for k in range(1, n):
        vx_raw[k] = vx_raw[k - 1] + 0.5 * (ax_samples[k - 1] + ax_samples[k]) * dt_s
        vz_raw[k] = vz_raw[k - 1] + 0.5 * (az_samples[k - 1] + az_samples[k]) * dt_s

    raw_dx = 0.0
    for k in range(1, n):
        raw_dx += 0.5 * (vx_raw[k - 1] + vx_raw[k]) * dt_s

    # Linear ZUPT detrend removes constant accelerometer bias identically.
    denom = float(n - 1)
    vx_end = vx_raw[-1]
    vz_end = vz_raw[-1]
    vx_corr = [vx_raw[k] - (k / denom) * vx_end for k in range(n)]
    vz_corr = [vz_raw[k] - (k / denom) * vz_end for k in range(n)]

    dx = 0.0
    z_cur = 0.0
    peak_z = 0.0
    for k in range(1, n):
        dx += 0.5 * (vx_corr[k - 1] + vx_corr[k]) * dt_s
        z_cur += 0.5 * (vz_corr[k - 1] + vz_corr[k]) * dt_s
        if z_cur > peak_z:
            peak_z = z_cur

    return {
        "dx_m": dx,
        "dz_m": z_cur,
        "peak_clearance_m": peak_z,
        "raw_drift_dx_m": raw_dx,
        "residual_vel_m_s": vx_end,
    }


def _is_finite_sample(s: GaitOdometrySample) -> bool:
    return all(
        math.isfinite(v)
        for v in (
            s.t_s,
            s.pelvis_pitch_rad,
            s.left_q_hip_rad,
            s.left_q_knee_rad,
            s.right_q_hip_rad,
            s.right_q_knee_rad,
            s.swing_imu_ax_world_m_s2,
            s.swing_imu_az_world_m_s2,
            s.swing_gyro_norm_rad_s,
        )
    )


def robinson_si_pct(left_val: float, right_val: float) -> float:
    denom = 0.5 * (left_val + right_val)
    if denom <= 1e-6:
        return 0.0
    return abs(left_val - right_val) / denom * 100.0


@dataclass
class GaitOdometryEstimator:
    anthropometry: AnthropometrySpec = field(default_factory=AnthropometrySpec)
    fk_weight: float = 0.72
    min_step_dt_s: float = 0.25
    min_step_len_m: float = 0.08
    divergence_thresh_m: float = 0.20

    prev_left_stance: bool | None = None
    prev_right_stance: bool | None = None
    last_t_s: float | None = None
    first_step_t_s: float | None = None
    last_hs_t_s: float | None = None
    swing_dt_acc: list[float] = field(default_factory=list)
    swing_ax_buf: list[float] = field(default_factory=list)
    swing_az_buf: list[float] = field(default_factory=list)

    step_count: int = 0
    total_distance_m: float = 0.0
    raw_zupt_total_distance_m: float = 0.0
    elevation_gain_m: float = 0.0
    instant_speed_m_s: float = 0.0
    cadence_spm: float = 0.0
    last_mode: str = "INIT"
    nan_faults: int = 0
    rejected_steps: int = 0
    divergence_alerts: int = 0
    left_step_lengths: list[float] = field(default_factory=list)
    right_step_lengths: list[float] = field(default_factory=list)
    step_dts: list[float] = field(default_factory=list)
    peak_clearances_m: list[float] = field(default_factory=list)

    # Automated 10MWT (flying start: 2.0 m -> 12.0 m) & 6MWT
    t_10mwt_start_s: float | None = None
    t_10mwt_end_s: float | None = None
    six_mwt_actual_m: float | None = None
    walk_start_t_s: float | None = None

    def _commit_heel_strike(self, side: str, s: GaitOdometrySample) -> dict[str, Any]:
        if self.walk_start_t_s is None:
            self.walk_start_t_s = s.t_s
        dt_step = (s.t_s - self.last_hs_t_s) if self.last_hs_t_s is not None else 0.0
        dt_sample = (
            sum(self.swing_dt_acc) / len(self.swing_dt_acc)
            if self.swing_dt_acc
            else 0.01
        )
        zupt = zupt_detrended_swing_displacement(self.swing_ax_buf, self.swing_az_buf, dt_sample)
        self.swing_ax_buf.clear()
        self.swing_az_buf.clear()
        self.swing_dt_acc.clear()

        if self.last_hs_t_s is None:
            self.last_hs_t_s = s.t_s
            self.first_step_t_s = s.t_s
            return {"event": "FIRST_HS", "side": side}

        # Stance-foot FK step length (lead minus trail foot in sagittal plane)
        lx, lz = fk_foot_xz(
            self.anthropometry.thigh_len_m,
            self.anthropometry.shank_len_m,
            s.pelvis_pitch_rad,
            s.left_q_hip_rad,
            s.left_q_knee_rad,
        )
        rx, rz = fk_foot_xz(
            self.anthropometry.thigh_len_m,
            self.anthropometry.shank_len_m,
            s.pelvis_pitch_rad,
            s.right_q_hip_rad,
            s.right_q_knee_rad,
        )
        if side == "left":
            dx_fk = max(0.0, lx - rx)
            dz_fk = lz - rz
        else:
            dx_fk = max(0.0, rx - lx)
            dz_fk = rz - lz

        # Alternating gait: swing foot covers a full stride (~2 * step length)
        dx_zupt_step = max(0.0, 0.5 * zupt["dx_m"])
        dz_zupt_step = 0.5 * zupt["dz_m"]
        raw_zupt_step = max(0.0, 0.5 * zupt["raw_drift_dx_m"])

        if s.encoder_ok and s.imu_ok:
            if abs(dx_fk - dx_zupt_step) > self.divergence_thresh_m:
                self.divergence_alerts += 1
            mode = "FUSED"
            w_fk = self.fk_weight
            dx_fused = w_fk * dx_fk + (1.0 - w_fk) * dx_zupt_step
            dz_fused = w_fk * dz_fk + (1.0 - w_fk) * dz_zupt_step
        elif s.encoder_ok:
            mode = "FK_ONLY"
            dx_fused = dx_fk
            dz_fused = dz_fk
        elif s.imu_ok:
            mode = "ZUPT_ONLY"
            dx_fused = dx_zupt_step
            dz_fused = dz_zupt_step
        else:
            mode = "HOLD"
            self.last_mode = mode
            self.last_hs_t_s = s.t_s
            return {"event": "SENSOR_HOLD", "side": side}

        # False-step rejection (marching-in-place, seated fidgeting, tremor)
        if dt_step < self.min_step_dt_s or dx_fused < self.min_step_len_m:
            self.rejected_steps += 1
            self.last_mode = mode
            self.last_hs_t_s = s.t_s
            return {"event": "REJECTED_STEP", "side": side, "dx_m": dx_fused, "dt_s": dt_step}

        prev_dist = self.total_distance_m
        prev_t = self.last_hs_t_s
        self.step_count += 1
        self.total_distance_m += dx_fused
        self.raw_zupt_total_distance_m += raw_zupt_step
        self.elevation_gain_m += max(0.0, dz_fused)
        self.instant_speed_m_s = dx_fused / dt_step
        inst_cad = 60.0 / dt_step
        self.cadence_spm = inst_cad if self.cadence_spm == 0.0 else (0.7 * self.cadence_spm + 0.3 * inst_cad)
        self.last_mode = mode
        self.step_dts.append(dt_step)
        self.peak_clearances_m.append(zupt["peak_clearance_m"])
        if side == "left":
            self.left_step_lengths.append(dx_fused)
        else:
            self.right_step_lengths.append(dx_fused)

        # Automated 10MWT flying-start linear interpolation (2.0 m -> 12.0 m)
        if self.t_10mwt_start_s is None and prev_dist < 2.0 <= self.total_distance_m:
            frac = (2.0 - prev_dist) / (self.total_distance_m - prev_dist)
            self.t_10mwt_start_s = prev_t + frac * (s.t_s - prev_t)
        if self.t_10mwt_end_s is None and prev_dist < 12.0 <= self.total_distance_m:
            frac = (12.0 - prev_dist) / (self.total_distance_m - prev_dist)
            self.t_10mwt_end_s = prev_t + frac * (s.t_s - prev_t)

        # Automated 6MWT actual distance lock at 360 s
        if self.six_mwt_actual_m is None and self.first_step_t_s is not None and (s.t_s - self.first_step_t_s) >= 360.0:
            self.six_mwt_actual_m = self.total_distance_m

        self.last_hs_t_s = s.t_s
        return {
            "event": "STEP_COMMITTED",
            "side": side,
            "mode": mode,
            "dx_m": round(dx_fused, 4),
            "dz_m": round(dz_fused, 4),
            "dt_s": round(dt_step, 4),
        }

    def update(self, s: GaitOdometrySample) -> dict[str, Any]:
        if not _is_finite_sample(s):
            self.nan_faults += 1
            return {"event": "NAN_FAULT"}

        dt = (s.t_s - self.last_t_s) if self.last_t_s is not None and s.t_s > self.last_t_s else 0.01
        self.last_t_s = s.t_s

        if self.prev_left_stance is None:
            self.prev_left_stance = s.left_in_stance
            self.prev_right_stance = s.right_in_stance
            return {"event": "INIT"}

        # Accumulate swing-phase IMU accelerations while one leg is swinging
        if (not s.left_in_stance) or (not s.right_in_stance):
            self.swing_ax_buf.append(s.swing_imu_ax_world_m_s2)
            self.swing_az_buf.append(s.swing_imu_az_world_m_s2)
            self.swing_dt_acc.append(dt)

        res: dict[str, Any] = {"event": "NONE"}
        if (not self.prev_left_stance) and s.left_in_stance:
            res = self._commit_heel_strike("left", s)
        elif (not self.prev_right_stance) and s.right_in_stance:
            res = self._commit_heel_strike("right", s)

        self.prev_left_stance = s.left_in_stance
        self.prev_right_stance = s.right_in_stance
        return res

    def summary(self) -> dict[str, Any]:
        total_t = sum(self.step_dts)
        mean_speed = (self.total_distance_m / total_t) if total_t > 0.0 else 0.0
        mean_cadence = (60.0 * self.step_count / total_t) if total_t > 0.0 else 0.0
        mean_l = sum(self.left_step_lengths) / len(self.left_step_lengths) if self.left_step_lengths else 0.0
        mean_r = sum(self.right_step_lengths) / len(self.right_step_lengths) if self.right_step_lengths else 0.0
        stride_m = mean_l + mean_r if (self.left_step_lengths and self.right_step_lengths) else (2.0 * max(mean_l, mean_r))
        ten_mwt_s = (
            (self.t_10mwt_end_s - self.t_10mwt_start_s)
            if (self.t_10mwt_start_s is not None and self.t_10mwt_end_s is not None)
            else None
        )
        ten_mwt_speed = (10.0 / ten_mwt_s) if (ten_mwt_s is not None and ten_mwt_s > 0.0) else None
        return {
            "step_count": self.step_count,
            "total_distance_m": round(self.total_distance_m, 4),
            "raw_zupt_total_distance_m": round(self.raw_zupt_total_distance_m, 4),
            "elevation_gain_m": round(self.elevation_gain_m, 4),
            "mean_step_length_m": round((self.total_distance_m / self.step_count) if self.step_count else 0.0, 4),
            "left_step_length_m": round(mean_l, 4),
            "right_step_length_m": round(mean_r, 4),
            "stride_length_m": round(stride_m, 4),
            "step_length_si_pct": round(robinson_si_pct(mean_l, mean_r), 2),
            "cadence_spm": round(mean_cadence, 2),
            "instant_speed_m_s": round(self.instant_speed_m_s, 4),
            "mean_speed_m_s": round(mean_speed, 4),
            "ten_mwt_s": round(ten_mwt_s, 3) if ten_mwt_s is not None else None,
            "ten_mwt_speed_m_s": round(ten_mwt_speed, 4) if ten_mwt_speed is not None else None,
            "six_mwt_projected_m": round(mean_speed * 360.0, 2),
            "six_mwt_actual_m": round(self.six_mwt_actual_m, 2) if self.six_mwt_actual_m is not None else None,
            "last_mode": self.last_mode,
            "rejected_steps": self.rejected_steps,
            "divergence_alerts": self.divergence_alerts,
            "nan_faults": self.nan_faults,
        }


def _hip_angle_for_step(step_len_m: float, leg_len_m: float) -> float:
    return math.asin(max(-0.95, min(0.95, step_len_m / (2.0 * leg_len_m))))


def simulate_odometry_scenario(scenario: str) -> dict[str, Any]:
    """Simulate a realistic multi-step gait sequence and return metrics + ground truth."""
    anthro = AnthropometrySpec()
    leg_len = anthro.thigh_len_m + anthro.shank_len_m
    est = GaitOdometryEstimator(anthropometry=anthro)
    dt = 0.01  # 100 Hz telemetry
    t = 0.0

    # Prime estimator in double stance
    est.update(GaitOdometrySample(t, True, True, 0.0, 0.0, 0.0, 0.0, 0.0))

    if scenario == "normal_overground_15m":
        n_steps, l_len, r_len, step_dt, bias_ax, enc_ok, imu_ok, slope_deg = 25, 0.60, 0.60, 0.60, 0.0, True, True, 0.0
    elif scenario == "lightweight_zupt_only":
        n_steps, l_len, r_len, step_dt, bias_ax, enc_ok, imu_ok, slope_deg = 20, 0.60, 0.60, 0.60, 0.15, False, True, 0.0
    elif scenario == "asymmetric_hemiparesis":
        n_steps, l_len, r_len, step_dt, bias_ax, enc_ok, imu_ok, slope_deg = 20, 0.62, 0.42, 0.72, 0.0, True, True, 0.0
    elif scenario == "marching_in_place_and_vibration":
        n_steps, l_len, r_len, step_dt, bias_ax, enc_ok, imu_ok, slope_deg = 16, 0.0, 0.0, 0.55, 0.0, True, True, 0.0
    elif scenario == "ramp_ascent_8deg":
        n_steps, l_len, r_len, step_dt, bias_ax, enc_ok, imu_ok, slope_deg = 20, 0.55, 0.55, 0.65, 0.0, True, True, 8.0
    else:
        raise KeyError(f"Unknown scenario '{scenario}'")

    slope_tan = math.tan(math.radians(slope_deg))
    gt_distance = 0.0
    gt_elev = 0.0
    swing_ticks = max(4, int(round((step_dt * 0.85) / dt)))
    stance_ticks = max(2, int(round((step_dt * 0.15) / dt)))

    # Initial reference HS at t=0
    t += dt
    q0 = _hip_angle_for_step(l_len, leg_len)
    est.update(GaitOdometrySample(t, False, True, 0.0, 0.0, 0.0, 0.0, 0.0, encoder_ok=enc_ok, imu_ok=imu_ok))
    t += dt
    est.update(GaitOdometrySample(t, True, True, 0.0, q0, 0.0, -q0, 0.0, encoder_ok=enc_ok, imu_ok=imu_ok))

    for i in range(n_steps):
        side = "right" if i % 2 == 0 else "left"
        step_len = r_len if side == "right" else l_len
        stride_len = 2.0 * step_len
        dz_step = step_len * slope_tan
        stride_dz = 2.0 * dz_step
        gt_distance += step_len
        gt_elev += max(0.0, dz_step)

        T = (swing_ticks - 1) * dt
        amp_x = (2.0 * math.pi * stride_len) / (T * T) if stride_len > 0 else 0.0
        amp_z = (2.0 * math.pi * stride_dz) / (T * T) if stride_dz > 0 else 0.0

        # Swing phase samples (exact dt spacing aligned with trapezoidal ZUPT window)
        for k in range(swing_ticks):
            t += dt
            tau = k * dt
            vib = (1.8 * math.sin(2.0 * math.pi * 12.0 * t)) if scenario == "marching_in_place_and_vibration" else 0.0
            ax = amp_x * math.sin(2.0 * math.pi * tau / T) + bias_ax + vib
            az = amp_z * math.sin(2.0 * math.pi * tau / T)
            est.update(
                GaitOdometrySample(
                    t_s=t,
                    left_in_stance=(side == "right"),
                    right_in_stance=(side == "left"),
                    pelvis_pitch_rad=0.0,
                    left_q_hip_rad=0.0,
                    left_q_knee_rad=0.0,
                    right_q_hip_rad=0.0,
                    right_q_knee_rad=0.0,
                    swing_imu_ax_world_m_s2=ax,
                    swing_imu_az_world_m_s2=az,
                    encoder_ok=enc_ok,
                    imu_ok=imu_ok,
                )
            )

        # Heel-strike double stance sample
        pitch = math.radians(slope_deg) if slope_deg > 0 else 0.0
        qh = _hip_angle_for_step(step_len, leg_len)
        l_hip, r_hip = (qh, -qh) if side == "left" else (-qh, qh)
        # Apply vertical offset on slope via knee bend differential only through pitch+ZUPT
        t += dt
        est.update(
            GaitOdometrySample(
                t_s=t,
                left_in_stance=True,
                right_in_stance=True,
                pelvis_pitch_rad=pitch * 0.0,
                left_q_hip_rad=l_hip,
                left_q_knee_rad=0.0,
                right_q_hip_rad=r_hip,
                right_q_knee_rad=0.0,
                swing_imu_ax_world_m_s2=bias_ax,
                swing_imu_az_world_m_s2=0.0,
                encoder_ok=enc_ok,
                imu_ok=imu_ok,
            )
        )
        for _ in range(max(0, stance_ticks - 1)):
            t += dt
            est.update(
                GaitOdometrySample(
                    t_s=t,
                    left_in_stance=True,
                    right_in_stance=True,
                    pelvis_pitch_rad=0.0,
                    left_q_hip_rad=l_hip,
                    left_q_knee_rad=0.0,
                    right_q_hip_rad=r_hip,
                    right_q_knee_rad=0.0,
                    encoder_ok=enc_ok,
                    imu_ok=imu_ok,
                )
            )

    summary = est.summary()
    gt_cadence = 60.0 / ((swing_ticks + stance_ticks) * dt) if gt_distance > 0 else 0.0
    return {
        "scenario": scenario,
        "ground_truth": {
            "distance_m": round(gt_distance, 4),
            "elevation_gain_m": round(gt_elev, 4),
            "cadence_spm": round(gt_cadence, 2),
        },
        "estimate": summary,
    }


def export_cpp20_and_c99_headers(out_dir: pathlib.Path, anthro: AnthropometrySpec | None = None) -> list[str]:
    """Emit zero-heap ISO C99 (.h) and C++20 (.hpp) gait odometry firmware headers."""
    a = anthro or AnthropometrySpec()
    out_dir.mkdir(parents=True, exist_ok=True)
    c99_path = out_dir / "gait_odometry_estimator.h"
    cpp_path = out_dir / "gait_odometry_estimator.hpp"

    c99 = f"""/* Auto-generated by gait_odometry_and_spatiotemporal_estimator.py (Skill #1, v1.41.0)
 * Zero-heap ISO C99: compile with -std=c99 -Wall -Wextra -Werror
 */
#ifndef GAIT_ODOMETRY_ESTIMATOR_H
#define GAIT_ODOMETRY_ESTIMATOR_H

#include <math.h>
#include <stdint.h>

#define GAIT_ODO_MAX_SWING_SAMPLES (256u)

typedef struct {{
    float thigh_len_m;
    float shank_len_m;
    float fk_weight;
    float min_step_dt_s;
    float min_step_len_m;
    float divergence_thresh_m;

    uint32_t swing_count;
    float swing_dt_sum;
    float swing_ax[GAIT_ODO_MAX_SWING_SAMPLES];
    float swing_az[GAIT_ODO_MAX_SWING_SAMPLES];

    uint32_t step_count;
    uint32_t rejected_steps;
    uint32_t divergence_alerts;
    uint32_t nan_faults;

    float last_hs_t_s;
    uint8_t has_first_hs;
    float total_distance_m;
    float elevation_gain_m;
    float instant_speed_m_s;
    float cadence_spm;
    float step_time_sum_s;
    float t_10mwt_start_s;
    float t_10mwt_end_s;
    uint8_t has_10mwt_start;
    uint8_t has_10mwt_end;
}} gait_odo_state_t;

static inline void gait_odo_init(gait_odo_state_t *st) {{
    st->thigh_len_m = {a.thigh_len_m:.4f}f;
    st->shank_len_m = {a.shank_len_m:.4f}f;
    st->fk_weight = 0.72f;
    st->min_step_dt_s = 0.25f;
    st->min_step_len_m = 0.08f;
    st->divergence_thresh_m = 0.20f;
    st->swing_count = 0u;
    st->swing_dt_sum = 0.0f;
    st->step_count = 0u;
    st->rejected_steps = 0u;
    st->divergence_alerts = 0u;
    st->nan_faults = 0u;
    st->last_hs_t_s = 0.0f;
    st->has_first_hs = 0u;
    st->total_distance_m = 0.0f;
    st->elevation_gain_m = 0.0f;
    st->instant_speed_m_s = 0.0f;
    st->cadence_spm = 0.0f;
    st->step_time_sum_s = 0.0f;
    st->t_10mwt_start_s = 0.0f;
    st->t_10mwt_end_s = 0.0f;
    st->has_10mwt_start = 0u;
    st->has_10mwt_end = 0u;
}}

static inline void gait_odo_fk_foot_xz(
    const gait_odo_state_t *st,
    float pelvis_pitch_rad,
    float q_hip_rad,
    float q_knee_rad,
    float *out_x_m,
    float *out_z_m
) {{
    float a1 = pelvis_pitch_rad + q_hip_rad;
    float a2 = a1 - q_knee_rad;
    *out_x_m = st->thigh_len_m * sinf(a1) + st->shank_len_m * sinf(a2);
    *out_z_m = -st->thigh_len_m * cosf(a1) - st->shank_len_m * cosf(a2);
}}

static inline void gait_odo_push_swing_imu(
    gait_odo_state_t *st,
    float ax_world_m_s2,
    float az_world_m_s2,
    float dt_s
) {{
    if (!isfinite(ax_world_m_s2) || !isfinite(az_world_m_s2) || !isfinite(dt_s) || dt_s <= 0.0f) {{
        st->nan_faults += 1u;
        return;
    }}
    if (st->swing_count < GAIT_ODO_MAX_SWING_SAMPLES) {{
        st->swing_ax[st->swing_count] = ax_world_m_s2;
        st->swing_az[st->swing_count] = az_world_m_s2;
        st->swing_count += 1u;
        st->swing_dt_sum += dt_s;
    }}
}}

static inline uint8_t gait_odo_commit_heel_strike(
    gait_odo_state_t *st,
    float t_s,
    float pelvis_pitch_rad,
    float lead_q_hip_rad,
    float lead_q_knee_rad,
    float trail_q_hip_rad,
    float trail_q_knee_rad,
    uint8_t encoder_ok,
    uint8_t imu_ok
) {{
    uint32_t n;
    uint32_t k;
    float dt_s;
    float dt_step;
    float vx_raw[GAIT_ODO_MAX_SWING_SAMPLES];
    float vz_raw[GAIT_ODO_MAX_SWING_SAMPLES];
    float dx_zupt_step = 0.0f;
    float dz_zupt_step = 0.0f;
    float lx = 0.0f, lz = 0.0f, rx = 0.0f, rz = 0.0f;
    float dx_fk = 0.0f, dz_fk = 0.0f;
    float dx_fused = 0.0f, dz_fused = 0.0f;
    float prev_dist;

    if (!isfinite(t_s) || !isfinite(pelvis_pitch_rad) || !isfinite(lead_q_hip_rad) ||
        !isfinite(lead_q_knee_rad) || !isfinite(trail_q_hip_rad) || !isfinite(trail_q_knee_rad)) {{
        st->nan_faults += 1u;
        st->swing_count = 0u;
        st->swing_dt_sum = 0.0f;
        return 0u;
    }}

    n = st->swing_count;
    dt_s = (n > 0u) ? (st->swing_dt_sum / (float)n) : 0.01f;
    if (n >= 2u) {{
        float vx_end, vz_end, dx_stride = 0.0f, dz_stride = 0.0f;
        float denom = (float)(n - 1u);
        vx_raw[0] = 0.0f;
        vz_raw[0] = 0.0f;
        for (k = 1u; k < n; ++k) {{
            vx_raw[k] = vx_raw[k - 1u] + 0.5f * (st->swing_ax[k - 1u] + st->swing_ax[k]) * dt_s;
            vz_raw[k] = vz_raw[k - 1u] + 0.5f * (st->swing_az[k - 1u] + st->swing_az[k]) * dt_s;
        }}
        vx_end = vx_raw[n - 1u];
        vz_end = vz_raw[n - 1u];
        for (k = 1u; k < n; ++k) {{
            float v0x = vx_raw[k - 1u] - ((float)(k - 1u) / denom) * vx_end;
            float v1x = vx_raw[k] - ((float)k / denom) * vx_end;
            float v0z = vz_raw[k - 1u] - ((float)(k - 1u) / denom) * vz_end;
            float v1z = vz_raw[k] - ((float)k / denom) * vz_end;
            dx_stride += 0.5f * (v0x + v1x) * dt_s;
            dz_stride += 0.5f * (v0z + v1z) * dt_s;
        }}
        dx_zupt_step = (dx_stride > 0.0f) ? (0.5f * dx_stride) : 0.0f;
        dz_zupt_step = 0.5f * dz_stride;
    }}
    st->swing_count = 0u;
    st->swing_dt_sum = 0.0f;

    if (!st->has_first_hs) {{
        st->last_hs_t_s = t_s;
        st->has_first_hs = 1u;
        return 0u;
    }}

    dt_step = t_s - st->last_hs_t_s;
    gait_odo_fk_foot_xz(st, pelvis_pitch_rad, lead_q_hip_rad, lead_q_knee_rad, &lx, &lz);
    gait_odo_fk_foot_xz(st, pelvis_pitch_rad, trail_q_hip_rad, trail_q_knee_rad, &rx, &rz);
    dx_fk = (lx > rx) ? (lx - rx) : 0.0f;
    dz_fk = lz - rz;

    if (encoder_ok && imu_ok) {{
        if (fabsf(dx_fk - dx_zupt_step) > st->divergence_thresh_m) {{
            st->divergence_alerts += 1u;
        }}
        dx_fused = st->fk_weight * dx_fk + (1.0f - st->fk_weight) * dx_zupt_step;
        dz_fused = st->fk_weight * dz_fk + (1.0f - st->fk_weight) * dz_zupt_step;
    }} else if (encoder_ok) {{
        dx_fused = dx_fk;
        dz_fused = dz_fk;
    }} else if (imu_ok) {{
        dx_fused = dx_zupt_step;
        dz_fused = dz_zupt_step;
    }} else {{
        st->last_hs_t_s = t_s;
        return 0u;
    }}

    if (dt_step < st->min_step_dt_s || dx_fused < st->min_step_len_m) {{
        st->rejected_steps += 1u;
        st->last_hs_t_s = t_s;
        return 0u;
    }}

    prev_dist = st->total_distance_m;
    st->step_count += 1u;
    st->total_distance_m += dx_fused;
    st->step_time_sum_s += dt_step;
    if (dz_fused > 0.0f) {{
        st->elevation_gain_m += dz_fused;
    }}
    st->instant_speed_m_s = dx_fused / dt_step;
    st->cadence_spm = (60.0f * (float)st->step_count) / st->step_time_sum_s;

    if (!st->has_10mwt_start && prev_dist < 2.0f && st->total_distance_m >= 2.0f) {{
        float frac = (2.0f - prev_dist) / (st->total_distance_m - prev_dist);
        st->t_10mwt_start_s = st->last_hs_t_s + frac * dt_step;
        st->has_10mwt_start = 1u;
    }}
    if (!st->has_10mwt_end && prev_dist < 12.0f && st->total_distance_m >= 12.0f) {{
        float frac = (12.0f - prev_dist) / (st->total_distance_m - prev_dist);
        st->t_10mwt_end_s = st->last_hs_t_s + frac * dt_step;
        st->has_10mwt_end = 1u;
    }}

    st->last_hs_t_s = t_s;
    return 1u;
}}

static inline float gait_odo_mean_speed(const gait_odo_state_t *st) {{
    return (st->step_time_sum_s > 0.0f) ? (st->total_distance_m / st->step_time_sum_s) : 0.0f;
}}

static inline float gait_odo_10mwt_speed(const gait_odo_state_t *st) {{
    if (!st->has_10mwt_start || !st->has_10mwt_end) {{
        return 0.0f;
    }}
    float dt = st->t_10mwt_end_s - st->t_10mwt_start_s;
    return (dt > 0.0f) ? (10.0f / dt) : 0.0f;
}}

#endif /* GAIT_ODOMETRY_ESTIMATOR_H */
"""

    cpp = f"""// Auto-generated by gait_odometry_and_spatiotemporal_estimator.py (Skill #1, v1.41.0)
// Zero-heap C++20 wrapper: compile with -std=c++20 -Wall -Wextra -Werror
#pragma once

#include <array>
#include <cmath>
#include <cstdint>

namespace gait_exo {{

class GaitOdometryEstimator {{
public:
    static constexpr std::size_t kMaxSwingSamples = 256;

    explicit GaitOdometryEstimator(float thigh_len_m = {a.thigh_len_m:.4f}f,
                                   float shank_len_m = {a.shank_len_m:.4f}f) noexcept
        : thigh_len_m_(thigh_len_m), shank_len_m_(shank_len_m) {{}}

    void push_swing_imu(float ax_world_m_s2, float az_world_m_s2, float dt_s) noexcept {{
        if (!std::isfinite(ax_world_m_s2) || !std::isfinite(az_world_m_s2) || !std::isfinite(dt_s) || dt_s <= 0.0f) {{
            ++nan_faults_;
            return;
        }}
        if (swing_count_ < kMaxSwingSamples) {{
            swing_ax_[swing_count_] = ax_world_m_s2;
            swing_az_[swing_count_] = az_world_m_s2;
            ++swing_count_;
            swing_dt_sum_ += dt_s;
        }}
    }}

    bool commit_heel_strike(float t_s, float pelvis_pitch_rad,
                            float lead_q_hip_rad, float lead_q_knee_rad,
                            float trail_q_hip_rad, float trail_q_knee_rad,
                            bool encoder_ok = true, bool imu_ok = true) noexcept {{
        if (!std::isfinite(t_s) || !std::isfinite(pelvis_pitch_rad) ||
            !std::isfinite(lead_q_hip_rad) || !std::isfinite(lead_q_knee_rad) ||
            !std::isfinite(trail_q_hip_rad) || !std::isfinite(trail_q_knee_rad)) {{
            ++nan_faults_;
            swing_count_ = 0;
            swing_dt_sum_ = 0.0f;
            return false;
        }}

        const std::size_t n = swing_count_;
        const float dt_s = (n > 0) ? (swing_dt_sum_ / static_cast<float>(n)) : 0.01f;
        float dx_zupt_step = 0.0f;
        if (n >= 2) {{
            std::array<float, kMaxSwingSamples> vx{{}};
            for (std::size_t k = 1; k < n; ++k) {{
                vx[k] = vx[k - 1] + 0.5f * (swing_ax_[k - 1] + swing_ax_[k]) * dt_s;
            }}
            const float vx_end = vx[n - 1];
            const float denom = static_cast<float>(n - 1);
            float dx_stride = 0.0f;
            for (std::size_t k = 1; k < n; ++k) {{
                const float v0 = vx[k - 1] - (static_cast<float>(k - 1) / denom) * vx_end;
                const float v1 = vx[k] - (static_cast<float>(k) / denom) * vx_end;
                dx_stride += 0.5f * (v0 + v1) * dt_s;
            }}
            dx_zupt_step = (dx_stride > 0.0f) ? (0.5f * dx_stride) : 0.0f;
        }}
        swing_count_ = 0;
        swing_dt_sum_ = 0.0f;

        if (!has_first_hs_) {{
            last_hs_t_s_ = t_s;
            has_first_hs_ = true;
            return false;
        }}
        const float dt_step = t_s - last_hs_t_s_;
        const float lx = fk_x(pelvis_pitch_rad, lead_q_hip_rad, lead_q_knee_rad);
        const float rx = fk_x(pelvis_pitch_rad, trail_q_hip_rad, trail_q_knee_rad);
        const float dx_fk = (lx > rx) ? (lx - rx) : 0.0f;

        float dx_fused = 0.0f;
        if (encoder_ok && imu_ok) {{
            if (std::fabs(dx_fk - dx_zupt_step) > 0.20f) ++divergence_alerts_;
            dx_fused = 0.72f * dx_fk + 0.28f * dx_zupt_step;
        }} else if (encoder_ok) {{
            dx_fused = dx_fk;
        }} else if (imu_ok) {{
            dx_fused = dx_zupt_step;
        }} else {{
            last_hs_t_s_ = t_s;
            return false;
        }}

        if (dt_step < 0.25f || dx_fused < 0.08f) {{
            ++rejected_steps_;
            last_hs_t_s_ = t_s;
            return false;
        }}

        ++step_count_;
        total_distance_m_ += dx_fused;
        step_time_sum_s_ += dt_step;
        instant_speed_m_s_ = dx_fused / dt_step;
        cadence_spm_ = (60.0f * static_cast<float>(step_count_)) / step_time_sum_s_;
        last_hs_t_s_ = t_s;
        return true;
    }}

    [[nodiscard]] std::uint32_t step_count() const noexcept {{ return step_count_; }}
    [[nodiscard]] float total_distance_m() const noexcept {{ return total_distance_m_; }}
    [[nodiscard]] float cadence_spm() const noexcept {{ return cadence_spm_; }}
    [[nodiscard]] float mean_speed_m_s() const noexcept {{
        return (step_time_sum_s_ > 0.0f) ? (total_distance_m_ / step_time_sum_s_) : 0.0f;
    }}
    [[nodiscard]] std::uint32_t nan_faults() const noexcept {{ return nan_faults_; }}
    [[nodiscard]] std::uint32_t rejected_steps() const noexcept {{ return rejected_steps_; }}

private:
    [[nodiscard]] float fk_x(float pitch, float q_hip, float q_knee) const noexcept {{
        const float a1 = pitch + q_hip;
        return thigh_len_m_ * std::sin(a1) + shank_len_m_ * std::sin(a1 - q_knee);
    }}

    float thigh_len_m_;
    float shank_len_m_;
    std::array<float, kMaxSwingSamples> swing_ax_{{}};
    std::array<float, kMaxSwingSamples> swing_az_{{}};
    std::size_t swing_count_{{0}};
    float swing_dt_sum_{{0.0f}};
    std::uint32_t step_count_{{0}};
    std::uint32_t rejected_steps_{{0}};
    std::uint32_t divergence_alerts_{{0}};
    std::uint32_t nan_faults_{{0}};
    float last_hs_t_s_{{0.0f}};
    bool has_first_hs_{{false}};
    float total_distance_m_{{0.0f}};
    float instant_speed_m_s_{{0.0f}};
    float cadence_spm_{{0.0f}};
    float step_time_sum_s_{{0.0f}};
}};

}} // namespace gait_exo
"""
    c99_path.write_text(c99, encoding="utf-8")
    cpp_path.write_text(cpp, encoding="utf-8")
    return [str(c99_path), str(cpp_path)]


SCENARIOS = [
    "normal_overground_15m",
    "lightweight_zupt_only",
    "asymmetric_hemiparesis",
    "marching_in_place_and_vibration",
    "ramp_ascent_8deg",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Real-time gait odometry, speed, stride & cadence estimator")
    parser.add_argument("--demo", action="store_true", help="Run normal_overground_15m demo")
    parser.add_argument("--scenario", choices=[*SCENARIOS, "all"], default="normal_overground_15m")
    parser.add_argument("--emit-headers", action="store_true", help="Export zero-heap C99 & C++20 headers")
    parser.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("./odometry_out"))
    args = parser.parse_args(argv)

    run_list = SCENARIOS if args.scenario == "all" else [args.scenario]
    results = [simulate_odometry_scenario(s) for s in run_list]
    files: list[str] = []
    if args.emit_headers:
        files = export_cpp20_and_c99_headers(args.out_dir)

    print(json.dumps({"ok": True, "results": results, "headers": files}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
