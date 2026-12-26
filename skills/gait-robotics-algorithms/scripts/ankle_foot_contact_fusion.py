#!/usr/bin/env python3
"""Ankle & foot-contact triple-fusion calculator (4-zone FSR + IMU/Encoder + Motor Observer).

Python 3 standard library only. Computes:
  - Total vertical GRF, CoP (x, y, normalized [0, 1]), heel/toe load shares & polygon margin
  - 3 independent contact probabilities with 2-of-3 fault isolation & weight renormalization
  - 5-state Perry rocker sub-phases (HEEL_STRIKE, FLAT_FOOT, HEEL_OFF, PRE_SWING_TOE_OFF, SWING)
  - Ankle moment (F_z * x_cop or sensorless tau_ext), mechanical power & Swing MTC trip-risk flag
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from typing import Any, Dict, List


G = 9.81


def _clamp(x: float, lo: float, hi: float) -> float:
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


@dataclass(frozen=True)
class FootGeometry:
    body_mass_kg: float = 70.0
    foot_len_m: float = 0.27
    foot_width_m: float = 0.10
    ankle_height_m: float = 0.07
    foot_inertia_kgm2: float = 0.012
    ankle_damping_nms_rad: float = 0.15

    @property
    def x_heel_m(self) -> float:
        return -0.25 * self.foot_len_m

    @property
    def x_toe_m(self) -> float:
        return 0.75 * self.foot_len_m

    @property
    def y_half_m(self) -> float:
        return 0.45 * self.foot_width_m


@dataclass(frozen=True)
class AnkleSensorFrame:
    heel_med_n: float
    heel_lat_n: float
    toe_med_n: float
    toe_lat_n: float
    foot_gyro_y_rad_s: float
    foot_accel_z_mps2: float
    ankle_q_rad: float
    ankle_qd_rad_s: float
    ankle_qdd_rad_s2: float
    motor_iq_a: float
    kt_nm_a: float = 0.12
    gear_ratio: float = 16.0
    toe_height_m: float = 0.0


class AnkleFootTripleFusion:
    """Triple-modality foot-contact fusion with 2-of-3 fault isolation."""

    def __init__(self, geom: FootGeometry | None = None, disagree_frames: int = 5) -> None:
        self.geom = geom or FootGeometry()
        self.disagree_frames = disagree_frames
        self.weight_n = self.geom.body_mass_kg * G
        self._fsr_in_contact = False
        self._fused_in_contact = False
        self._fault_counts: Dict[str, int] = {"fsr": 0, "imu_enc": 0, "motor": 0}
        self.faulted_sensors: set[str] = set()

    def reset(self) -> None:
        self._fsr_in_contact = False
        self._fused_in_contact = False
        self._fault_counts = {"fsr": 0, "imu_enc": 0, "motor": 0}
        self.faulted_sensors.clear()

    def update(self, frame: AnkleSensorFrame) -> Dict[str, Any]:
        g = self.geom
        # --- 1. Plantar 4-Zone FSR / Load Cell ---
        forces = (frame.heel_med_n, frame.heel_lat_n, frame.toe_med_n, frame.toe_lat_n)
        fsr_valid = all(math.isfinite(f) and -2.0 <= f <= 3.0 * self.weight_n for f in forces)
        if fsr_valid:
            hm = max(0.0, frame.heel_med_n)
            hl = max(0.0, frame.heel_lat_n)
            tm = max(0.0, frame.toe_med_n)
            tl = max(0.0, frame.toe_lat_n)
            total_grf = hm + hl + tm + tl
            if self._fsr_in_contact:
                if total_grf < 0.04 * self.weight_n:
                    self._fsr_in_contact = False
            else:
                if total_grf > 0.08 * self.weight_n:
                    self._fsr_in_contact = True
            p_fsr = _clamp(total_grf / (0.18 * self.weight_n), 0.0, 1.0)
            if total_grf > 5.0:
                x_cop = ((hm + hl) * g.x_heel_m + (tm + tl) * g.x_toe_m) / total_grf
                y_cop = ((hl + tl) * g.y_half_m - (hm + tm) * g.y_half_m) / total_grf
                heel_share = (hm + hl) / total_grf
                toe_share = (tm + tl) / total_grf
                cop_norm = _clamp((x_cop - g.x_heel_m) / max(g.x_toe_m - g.x_heel_m, 1e-6), 0.0, 1.0)
                margin_x = min(x_cop - g.x_heel_m, g.x_toe_m - x_cop)
                margin_y = g.y_half_m - abs(y_cop)
                cop_margin_m = min(margin_x, margin_y)
            else:
                x_cop, y_cop, heel_share, toe_share, cop_norm, cop_margin_m = 0.0, 0.0, 0.0, 0.0, 0.5, 0.0
        else:
            total_grf, x_cop, y_cop, heel_share, toe_share, cop_norm, cop_margin_m = 0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.0
            p_fsr = 0.5
            self.faulted_sensors.add("fsr")

        # --- 2. Foot/Shank IMU + Ankle Encoder ---
        imu_valid = (
            math.isfinite(frame.foot_gyro_y_rad_s)
            and math.isfinite(frame.foot_accel_z_mps2)
            and math.isfinite(frame.toe_height_m)
            and math.isfinite(frame.ankle_qd_rad_s)
        )
        if imu_valid:
            zupt_score = _clamp(1.0 - max(0.0, abs(frame.foot_gyro_y_rad_s) - 0.55) / 1.8, 0.0, 1.0)
            height_score = _clamp(1.0 - max(0.0, frame.toe_height_m - 0.015) / 0.035, 0.0, 1.0)
            shock_bonus = 0.35 if frame.foot_accel_z_mps2 > 14.5 else 0.0
            p_imu = _clamp(0.50 * zupt_score + 0.50 * height_score + shock_bonus, 0.0, 1.0)
        else:
            p_imu = 0.5
            self.faulted_sensors.add("imu_enc")

        # --- 3. Ankle Motor-Current External Torque Observer ---
        motor_valid = (
            math.isfinite(frame.motor_iq_a)
            and math.isfinite(frame.ankle_qd_rad_s)
            and math.isfinite(frame.ankle_qdd_rad_s2)
        )
        if motor_valid:
            tau_motor = frame.kt_nm_a * frame.gear_ratio * frame.motor_iq_a
            tau_int = g.foot_inertia_kgm2 * frame.ankle_qdd_rad_s2 + g.ankle_damping_nms_rad * frame.ankle_qd_rad_s
            tau_ext = tau_motor - tau_int
            p_motor = _clamp((abs(tau_ext) - 1.2) / 5.5, 0.0, 1.0)
        else:
            tau_ext = 0.0
            p_motor = 0.5
            self.faulted_sensors.add("motor")

        # --- 2-of-3 Fault Voting (only when all 3 are numerically valid) ---
        if fsr_valid and imu_valid and motor_valid:
            probs = {"fsr": p_fsr, "imu_enc": p_imu, "motor": p_motor}
            for ch in ("fsr", "imu_enc", "motor"):
                others = [probs[o] for o in probs if o != ch]
                if abs(others[0] - others[1]) < 0.30 and abs(probs[ch] - 0.5 * (others[0] + others[1])) > 0.60:
                    self._fault_counts[ch] += 1
                    if self._fault_counts[ch] >= self.disagree_frames:
                        self.faulted_sensors.add(ch)
                else:
                    self._fault_counts[ch] = 0

        # --- Dynamic Weight Renormalization ---
        base_w = {"fsr": 0.50, "imu_enc": 0.25, "motor": 0.25}
        active_w = {k: (0.0 if k in self.faulted_sensors else v) for k, v in base_w.items()}
        w_sum = sum(active_w.values())
        if w_sum <= 1e-6:
            p_fused = 0.5
        else:
            p_fused = (active_w["fsr"] * p_fsr + active_w["imu_enc"] * p_imu + active_w["motor"] * p_motor) / w_sum

        if self._fused_in_contact:
            if p_fused < 0.38:
                self._fused_in_contact = False
        else:
            if p_fused > 0.58:
                self._fused_in_contact = True

        # --- 5-State Perry Rocker Sub-Phase Classifier ---
        fsr_healthy = "fsr" not in self.faulted_sensors
        if not self._fused_in_contact:
            phase = "SWING"
        elif fsr_healthy and total_grf > 5.0:
            if toe_share >= 0.65 and frame.ankle_qd_rad_s < -0.45:
                phase = "PRE_SWING_TOE_OFF"
            elif toe_share >= 0.65:
                phase = "HEEL_OFF"
            elif heel_share >= 0.65:
                phase = "HEEL_STRIKE"
            else:
                phase = "FLAT_FOOT"
        else:
            # 2-of-3 degraded mode (FSR faulted): infer rocker phase from IMU + motor observer
            if frame.foot_accel_z_mps2 > 14.0:
                phase = "HEEL_STRIKE"
            elif frame.ankle_qd_rad_s < -0.45 and abs(tau_ext) > 3.5:
                phase = "PRE_SWING_TOE_OFF"
            elif frame.ankle_q_rad > 0.08:
                phase = "HEEL_OFF"
            else:
                phase = "FLAT_FOOT"

        # --- Ankle Moment, Power & Foot-Drop MTC Trip Risk ---
        est_ankle_moment_nm = (total_grf * x_cop) if (fsr_healthy and total_grf > 5.0) else tau_ext
        qd_safe = frame.ankle_qd_rad_s if math.isfinite(frame.ankle_qd_rad_s) else 0.0
        ankle_power_w = est_ankle_moment_nm * qd_safe
        mtc_mm = (max(0.0, frame.toe_height_m) * 1000.0) if math.isfinite(frame.toe_height_m) else 0.0
        trip_risk = (phase == "SWING") and (mtc_mm < 15.0)

        return {
            "in_contact": self._fused_in_contact,
            "phase": phase,
            "p_fused": round(p_fused, 3),
            "p_channels": {"fsr": round(p_fsr, 3), "imu_enc": round(p_imu, 3), "motor": round(p_motor, 3)},
            "faulted_sensors": sorted(self.faulted_sensors),
            "degraded_2of3": bool(self.faulted_sensors),
            "total_grf_n": round(total_grf, 2),
            "x_cop_m": round(x_cop, 4),
            "y_cop_m": round(y_cop, 4),
            "cop_norm_0_1": round(cop_norm, 3),
            "cop_margin_m": round(cop_margin_m, 4),
            "heel_share": round(heel_share, 3),
            "toe_share": round(toe_share, 3),
            "tau_ext_obs_nm": round(tau_ext, 2),
            "est_ankle_moment_nm": round(est_ankle_moment_nm, 2),
            "ankle_mech_power_w": round(ankle_power_w, 2),
            "mtc_mm": round(mtc_mm, 1),
            "foot_drop_trip_risk": trip_risk,
        }


def simulate_gait_cycle(
    body_mass_kg: float = 70.0,
    foot_len_m: float = 0.27,
    foot_width_m: float = 0.10,
    inject_fsr_fault: bool = False,
    inject_foot_drop: bool = False,
) -> Dict[str, Any]:
    """Simulate a 1.2 s (1,200 ticks @ 1 kHz) gait cycle across all 5 rocker phases."""
    geom = FootGeometry(body_mass_kg=body_mass_kg, foot_len_m=foot_len_m, foot_width_m=foot_width_m)
    fusion = AnkleFootTripleFusion(geom)
    weight_n = geom.body_mass_kg * G

    seen_phases: List[str] = []
    correct_contact = 0
    total_steps = 1200
    peak_grf = 0.0
    peak_moment = 0.0
    peak_power = 0.0
    min_swing_mtc = 1e9
    trip_alerts = 0
    cop_min, cop_max = 1.0, 0.0
    last_faulted: List[str] = []

    for k in range(total_steps):
        p = k / total_steps  # gait cycle fraction [0, 1)
        gt_contact = p < 0.62

        if p < 0.10:  # HEEL_STRIKE
            grf = weight_n * (0.45 + 5.5 * p)
            h_frac, t_frac = 0.90, 0.10
            gyro_y, az, aq, aqd, tau_ext_gt, toe_h = 0.35, 16.0 if p < 0.03 else 9.81, -0.06, -0.25, -8.0, 0.0
        elif p < 0.35:  # FLAT_FOOT
            grf = weight_n * 1.05
            h_frac, t_frac = 0.52, 0.48
            gyro_y, az, aq, aqd, tau_ext_gt, toe_h = 0.10, 9.81, 0.02, 0.25, 22.0, 0.0
        elif p < 0.50:  # HEEL_OFF
            grf = weight_n * 1.08
            h_frac, t_frac = 0.18, 0.82
            gyro_y, az, aq, aqd, tau_ext_gt, toe_h = 0.45, 9.81, 0.14, 0.35, 58.0, 0.0
        elif p < 0.62:  # PRE_SWING_TOE_OFF
            u = (p - 0.50) / 0.12
            grf = weight_n * max(0.18, 1.08 * (1.0 - 0.80 * u))
            h_frac, t_frac = 0.05, 0.95
            gyro_y, az, aq, aqd, tau_ext_gt, toe_h = 0.90, 9.81, 0.10, -2.20, 42.0 * (1.0 - 0.65 * u), 0.005
        else:  # SWING
            u = (p - 0.62) / 0.38
            grf = 0.0
            h_frac, t_frac = 0.0, 0.0
            gyro_y, az, aq, aqd, tau_ext_gt = 2.8, 9.81, -0.05, 0.8, 0.4
            peak_mtc = 0.008 if inject_foot_drop else 0.024
            base_mtc = 0.003 if inject_foot_drop else 0.016
            toe_h = peak_mtc * math.sin(math.pi * u) + base_mtc

        if inject_fsr_fault and 0.15 <= p <= 0.55:
            hm = hl = tm = tl = 0.0
        else:
            hm = 0.50 * grf * h_frac
            hl = 0.50 * grf * h_frac
            tm = 0.50 * grf * t_frac
            tl = 0.50 * grf * t_frac

        kt, gear = 0.12, 16.0
        iq = (tau_ext_gt + geom.ankle_damping_nms_rad * aqd) / (kt * gear)
        res = fusion.update(AnkleSensorFrame(hm, hl, tm, tl, gyro_y, az, aq, aqd, 0.0, iq, kt, gear, toe_h))

        if res["in_contact"] == gt_contact:
            correct_contact += 1
        if not seen_phases or seen_phases[-1] != res["phase"]:
            if res["phase"] not in seen_phases:
                seen_phases.append(res["phase"])
        peak_grf = max(peak_grf, res["total_grf_n"])
        peak_moment = max(peak_moment, abs(res["est_ankle_moment_nm"]))
        peak_power = max(peak_power, abs(res["ankle_mech_power_w"]))
        if res["in_contact"] and res["total_grf_n"] > 10.0:
            cop_min = min(cop_min, res["cop_norm_0_1"])
            cop_max = max(cop_max, res["cop_norm_0_1"])
        if res["phase"] == "SWING":
            min_swing_mtc = min(min_swing_mtc, res["mtc_mm"])
        if res["foot_drop_trip_risk"]:
            trip_alerts += 1
        last_faulted = res["faulted_sensors"]

    return {
        "body_mass_kg": body_mass_kg,
        "inject_fsr_fault": inject_fsr_fault,
        "inject_foot_drop": inject_foot_drop,
        "contact_accuracy_pct": round(100.0 * correct_contact / total_steps, 2),
        "phases_visited": seen_phases,
        "peak_grf_n": round(peak_grf, 2),
        "peak_ankle_moment_nm": round(peak_moment, 2),
        "peak_ankle_power_w": round(peak_power, 2),
        "cop_excursion_0_1": [round(cop_min, 3), round(cop_max, 3)] if cop_max >= cop_min else [0.0, 0.0],
        "min_swing_mtc_mm": round(min_swing_mtc, 1) if min_swing_mtc < 1e8 else 0.0,
        "foot_drop_trip_alerts": trip_alerts,
        "faulted_sensors": last_faulted,
        "degraded_2of3": bool(last_faulted),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ankle & foot-contact triple-fusion calculator")
    parser.add_argument("--body-mass", type=float, default=70.0)
    parser.add_argument("--foot-len", type=float, default=0.27)
    parser.add_argument("--foot-width", type=float, default=0.10)
    parser.add_argument("--inject-fsr-fault", action="store_true")
    parser.add_argument("--inject-foot-drop", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.demo:
        out = {
            "nominal_gait": simulate_gait_cycle(args.body_mass, args.foot_len, args.foot_width),
            "fsr_open_circuit_2of3": simulate_gait_cycle(args.body_mass, args.foot_len, args.foot_width, inject_fsr_fault=True),
            "foot_drop_low_mtc": simulate_gait_cycle(args.body_mass, args.foot_len, args.foot_width, inject_foot_drop=True),
        }
        print(json.dumps(out, indent=2))
    else:
        print(json.dumps(simulate_gait_cycle(args.body_mass, args.foot_len, args.foot_width, args.inject_fsr_fault, args.inject_foot_drop), indent=2))


if __name__ == "__main__":
    main()
