#!/usr/bin/env python3
"""Complete-paralysis (SCI AIS A/B) 12-DOF whole-body anthropometric & balance simulator.

Zero-dependency (Python 3 stdlib only). Covers:
  - PatientAnthropometry with explicit overrides for waist/trunk, pelvis width,
    thigh length, shank length, ankle height, foot length, and foot width
  - Combined human + exoskeleton CoM height and sagittal/frontal ZMP support polygon
  - Exact 2-link sagittal FK & analytic IK (singularity-safe)
  - Physics-scaled 12-DOF torque envelope (hip pitch/roll/yaw, knee, ankle pitch/roll)
  - Coupled Sagittal (X) + Frontal (Y) 3D-LIPM weight-shift 4-step walking simulation
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

from balance_and_mpc import LIPMBalanceController, quintic_swing_trajectory


@dataclass
class PatientAnthropometry:
    height_m: float = 1.72
    mass_kg: float = 70.0
    pelvis_width_m: float | None = None
    trunk_height_m: float | None = None
    thigh_len_m: float | None = None
    shank_len_m: float | None = None
    ankle_height_m: float | None = None
    foot_len_m: float | None = None
    foot_width_m: float | None = None

    def __post_init__(self) -> None:
        if self.height_m <= 0.5 or self.mass_kg <= 15.0:
            raise ValueError("height_m must be > 0.5 and mass_kg > 15.0")
        h = self.height_m
        if self.pelvis_width_m is None:
            self.pelvis_width_m = round(0.191 * h, 4)
        if self.trunk_height_m is None:
            self.trunk_height_m = round(0.288 * h, 4)
        if self.thigh_len_m is None:
            self.thigh_len_m = round(0.245 * h, 4)
        if self.shank_len_m is None:
            self.shank_len_m = round(0.246 * h, 4)
        if self.ankle_height_m is None:
            self.ankle_height_m = round(0.039 * h, 4)
        if self.foot_len_m is None:
            self.foot_len_m = round(0.152 * h, 4)
        if self.foot_width_m is None:
            self.foot_width_m = round(0.055 * h, 4)

        for name in (
            "pelvis_width_m", "trunk_height_m", "thigh_len_m",
            "shank_len_m", "ankle_height_m", "foot_len_m", "foot_width_m",
        ):
            val = getattr(self, name)
            if val is None or val <= 0.0:
                raise ValueError(f"{name} must be strictly positive")

    @property
    def hip_height_m(self) -> float:
        assert self.thigh_len_m and self.shank_len_m and self.ankle_height_m
        return self.thigh_len_m + self.shank_len_m + self.ankle_height_m


def compute_combined_com_height(anthro: PatientAnthropometry, exo_mass_kg: float = 16.5) -> float:
    """Compute mass-weighted combined human + exoskeleton CoM height z_c (m)."""
    assert anthro.trunk_height_m is not None
    human_com_z = anthro.hip_height_m + 0.18 * anthro.trunk_height_m
    exo_com_z = anthro.hip_height_m - 0.04
    total = anthro.mass_kg + exo_mass_kg
    return (anthro.mass_kg * human_com_z + exo_mass_kg * exo_com_z) / total


def compute_support_polygon(anthro: PatientAnthropometry) -> Dict[str, float]:
    """Compute single-foot and double-stance ZMP support polygon bounds (m)."""
    assert anthro.foot_len_m and anthro.foot_width_m and anthro.pelvis_width_m
    return {
        "foot_heel_x_m": round(-0.30 * anthro.foot_len_m, 4),
        "foot_toe_x_m": round(0.70 * anthro.foot_len_m, 4),
        "foot_half_width_y_m": round(0.50 * anthro.foot_width_m, 4),
        "double_stance_half_width_y_m": round(0.50 * anthro.pelvis_width_m + 0.50 * anthro.foot_width_m, 4),
    }


def forward_kinematics_leg_sagittal(
    hip_xz: Tuple[float, float],
    hip_rad: float,
    knee_rad: float,
    thigh_len: float,
    shank_len: float,
) -> Tuple[float, float]:
    """Sagittal FK returning ankle (x, z) for hip flexion (+) and knee flexion (+)."""
    x_a = hip_xz[0] + thigh_len * math.sin(hip_rad) + shank_len * math.sin(hip_rad - knee_rad)
    z_a = hip_xz[1] - thigh_len * math.cos(hip_rad) - shank_len * math.cos(hip_rad - knee_rad)
    return x_a, z_a


def inverse_kinematics_leg_sagittal(
    hip_xz: Tuple[float, float],
    ankle_xz: Tuple[float, float],
    thigh_len: float,
    shank_len: float,
    foot_pitch_rad: float = 0.0,
    eps: float = 1e-4,
) -> Tuple[float, float, float, bool]:
    """Exact analytic 2-link sagittal IK returning (hip_rad, knee_rad, ankle_rad, reachable)."""
    dx = ankle_xz[0] - hip_xz[0]
    dz = ankle_xz[1] - hip_xz[1]
    r_raw = math.hypot(dx, dz)
    r_min = abs(thigh_len - shank_len) + eps
    r_max = thigh_len + shank_len - eps
    reachable = (r_min <= r_raw <= r_max)
    r = max(r_min, min(r_max, r_raw))

    cos_qk = (r * r - thigh_len * thigh_len - shank_len * shank_len) / (2.0 * thigh_len * shank_len)
    cos_qk = max(-1.0, min(1.0, cos_qk))
    knee_rad = math.acos(cos_qk)  # >= 0 knee flexion

    psi = math.atan2(dx, -dz)
    phi = math.atan2(shank_len * math.sin(knee_rad), thigh_len + shank_len * math.cos(knee_rad))
    hip_rad = psi + phi
    ankle_rad = foot_pitch_rad - (hip_rad - knee_rad)
    return hip_rad, knee_rad, ankle_rad, reachable


def compute_12dof_torque_envelope(anthro: PatientAnthropometry, exo_mass_kg: float = 16.5) -> Dict[str, Dict[str, float]]:
    """Compute physics-scaled peak and RMS torque requirements (Nm) for all 6 DOFs per leg."""
    assert (
        anthro.pelvis_width_m and anthro.thigh_len_m and anthro.shank_len_m
        and anthro.foot_len_m and anthro.foot_width_m
    )
    g = 9.81
    m_tot = anthro.mass_kg + exo_mass_kg
    # Normalized scaling factors around standard 70 kg adult
    # Explicit geometric moment arms: pelvis_width, thigh_len, shank_len, foot_len, foot_width
    hip_pitch_peak = 0.95 * m_tot * g * (0.24 * anthro.thigh_len_m)
    hip_roll_peak = 0.52 * m_tot * g * (0.50 * anthro.pelvis_width_m)
    hip_yaw_peak = 0.22 * m_tot * g * (0.12 * anthro.pelvis_width_m)
    knee_pitch_peak = 0.72 * m_tot * g * (0.22 * anthro.shank_len_m)
    ankle_pitch_peak = 1.45 * m_tot * g * (0.35 * anthro.foot_len_m)
    ankle_roll_peak = 0.50 * m_tot * g * (0.50 * anthro.foot_width_m)

    def pack(peak: float) -> Dict[str, float]:
        return {"peak_nm": round(peak, 2), "rms_nm": round(peak * 0.36, 2)}

    return {
        "hip_pitch": pack(hip_pitch_peak),
        "hip_roll": pack(hip_roll_peak),
        "hip_yaw": pack(hip_yaw_peak),
        "knee_pitch": pack(knee_pitch_peak),
        "ankle_pitch": pack(ankle_pitch_peak),
        "ankle_roll": pack(ankle_roll_peak),
    }


def simulate_complete_sci_walk(
    anthro: PatientAnthropometry,
    num_steps: int = 4,
    step_length_m: float = 0.24,
    step_time_s: float = 1.0,
    swing_clearance_m: float = 0.055,
) -> Dict:
    """Simulate coupled Sagittal (X) + Frontal (Y) 3D-LIPM walk with exact bilateral IK."""
    assert (
        anthro.pelvis_width_m and anthro.thigh_len_m and anthro.shank_len_m
        and anthro.ankle_height_m and anthro.foot_len_m and anthro.foot_width_m
    )
    z_c = compute_combined_com_height(anthro)
    poly = compute_support_polygon(anthro)
    dt = 0.04
    horizon = 30
    ctrl_x = LIPMBalanceController(com_height_m=z_c, dt=dt, horizon=horizon, jerk_weight=1e-6, icp_terminal_weight=6.0)
    ctrl_y = LIPMBalanceController(com_height_m=z_c, dt=dt, horizon=horizon, jerk_weight=1e-6, icp_terminal_weight=6.0)

    half_p = 0.5 * anthro.pelvis_width_m
    foot_x_lo = poly["foot_heel_x_m"]
    foot_x_hi = poly["foot_toe_x_m"]
    foot_half_y = poly["foot_half_width_y_m"]
    ds_half_y = poly["double_stance_half_width_y_m"]

    total_s = (num_steps + 1.5) * step_time_s
    total_ticks = int(round(total_s / dt))

    def stance_info(t: float) -> Tuple[float, float, float, float, float, float]:
        # Returns (ref_x, x_min, x_max, ref_y, y_min, y_max)
        if t < 0.4:
            return 0.0, foot_x_lo, foot_x_hi, 0.0, -ds_half_y, ds_half_y
        s_float = (t - 0.4) / step_time_s
        idx = int(s_float)
        if idx >= num_steps:
            xf = num_steps * step_length_m
            return xf, xf + foot_x_lo, xf + foot_x_hi, 0.0, -ds_half_y, ds_half_y
        phase = s_float - idx
        x_c = idx * step_length_m
        # Alternate lateral target between right (-half_p) and left (+half_p)
        side_y = -half_p if (idx % 2 == 0) else half_p
        if phase < 0.25 or phase > 0.85:
            # Double support: wide lateral margin allows safe CoM shift
            return x_c, x_c + foot_x_lo, x_c + foot_x_hi, 0.0, -ds_half_y, ds_half_y
        # Single support: enforce true stance-foot lateral support polygon bounds.
        return x_c, x_c + foot_x_lo, x_c + foot_x_hi, side_y, side_y - foot_half_y, side_y + foot_half_y

    sx = [0.0, 0.0, 0.0]
    sy = [0.0, 0.0, 0.0]
    zmp_x_viol = 0
    zmp_y_viol = 0
    max_ik_err = 0.0
    rom_viol = 0
    hip_z = anthro.hip_height_m - 0.02  # slight knee bend avoids singularity

    for k in range(total_ticks):
        t = k * dt
        xr, xlo, xhi, yr, ylo, yhi = [], [], [], [], [], []
        for i in range(horizon):
            a, b, c, d, e, f = stance_info(t + (i + 1) * dt)
            xr.append(a); xlo.append(b); xhi.append(c)
            yr.append(d); ylo.append(e); yhi.append(f)

        ux, _ = ctrl_x.solve_mpc(sx, xr, xlo, xhi)
        uy, _ = ctrl_y.solve_mpc(sy, yr, ylo, yhi)
        sx = ctrl_x.propagate(sx, ux)
        sy = ctrl_y.propagate(sy, uy)

        px = ctrl_x.compute_zmp(sx[0], sx[2])
        py = ctrl_y.compute_zmp(sy[0], sy[2])
        if px < xlo[0] - 0.015 or px > xhi[0] + 0.015:
            zmp_x_viol += 1
        if py < ylo[0] - 0.015 or py > yhi[0] + 0.015:
            zmp_y_viol += 1

        # Compute bilateral swing-foot IK sample around current CoM
        swing_tau = ((t - 0.4) / step_time_s) % 1.0 if t >= 0.4 else 0.0
        fx, fz = quintic_swing_trajectory(swing_tau, -0.08, 0.12, swing_clearance_m)
        hip_xz = (0.0, hip_z)
        ankle_xz = (fx, anthro.ankle_height_m + fz)
        qh, qk, qa, ok = inverse_kinematics_leg_sagittal(
            hip_xz, ankle_xz, anthro.thigh_len_m, anthro.shank_len_m
        )
        fk_x, fk_z = forward_kinematics_leg_sagittal(hip_xz, qh, qk, anthro.thigh_len_m, anthro.shank_len_m)
        max_ik_err = max(max_ik_err, math.hypot(fk_x - ankle_xz[0], fk_z - ankle_xz[1]))
        if not ok or not (-0.55 <= qh <= 1.25) or not (-0.05 <= qk <= 1.70) or not (-0.65 <= qa <= 0.65):
            rom_viol += 1

    return {
        "anthropometry": asdict(anthro),
        "combined_com_height_m": round(z_c, 4),
        "support_polygon_m": poly,
        "torque_envelope_12dof": compute_12dof_torque_envelope(anthro),
        "walk_sim": {
            "num_steps": num_steps,
            "total_ticks": total_ticks,
            "final_com_x_m": round(sx[0], 4),
            "final_com_y_m": round(sy[0], 4),
            "zmp_x_violations": zmp_x_viol,
            "zmp_y_violations": zmp_y_viol,
            "ik_max_fk_err_m": round(max_ik_err, 8),
            "rom_violations": rom_viol,
            "foot_half_width_y_m": round(foot_half_y, 4),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="12-DOF complete-SCI full-body simulator")
    parser.add_argument("--height", type=float, default=1.72)
    parser.add_argument("--mass", type=float, default=70.0)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--trunk-height", type=float, default=None)
    parser.add_argument("--thigh-len", type=float, default=None)
    parser.add_argument("--shank-len", type=float, default=None)
    parser.add_argument("--ankle-height", type=float, default=None)
    parser.add_argument("--foot-len", type=float, default=None)
    parser.add_argument("--foot-width", type=float, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    anthro = PatientAnthropometry(
        height_m=args.height,
        mass_kg=args.mass,
        pelvis_width_m=args.pelvis_width,
        trunk_height_m=args.trunk_height,
        thigh_len_m=args.thigh_len,
        shank_len_m=args.shank_len,
        ankle_height_m=args.ankle_height,
        foot_len_m=args.foot_len,
        foot_width_m=args.foot_width,
    )
    has_override = (
        args.height != 1.72
        or args.mass != 70.0
        or any(
            v is not None
            for v in (
                args.pelvis_width,
                args.trunk_height,
                args.thigh_len,
                args.shank_len,
                args.ankle_height,
                args.foot_len,
                args.foot_width,
            )
        )
    )
    if args.demo or has_override:
        print(json.dumps(simulate_complete_sci_walk(anthro), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
