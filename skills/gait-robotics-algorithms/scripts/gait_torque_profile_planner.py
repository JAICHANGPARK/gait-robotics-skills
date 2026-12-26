#!/usr/bin/env python3
"""Gait-phase (0-100%) continuous support + phase-burst torque profile planner.

Python 3 standard library only. Explicitly decomposes each joint's torque curve:
  tau_total(phi) = tau_continuous_support(phi) + tau_phase_burst(phi)
Supports all 6 clinical disorders, all 5 locomotion terrains, patient masses from
45-130 kg, and emits zero-heap C++20 (.hpp) and Embedded C99 (.h) 101-point LUTs.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from typing import Any, Dict, List


DISORDER_SUPPORT_SCALE: Dict[str, Dict[str, float]] = {
    "complete_sci": {"cont": 1.00, "burst": 1.00, "hip_roll": 1.00, "ankle_df_boost": 1.00},
    "stroke_hemiparesis": {"cont": 0.55, "burst": 0.65, "hip_roll": 0.55, "ankle_df_boost": 1.10},
    "foot_drop": {"cont": 0.12, "burst": 0.55, "hip_roll": 0.15, "ankle_df_boost": 1.50},
    "cp_crouch": {"cont": 0.65, "burst": 0.70, "hip_roll": 0.50, "ankle_df_boost": 0.90},
    "parkinsons_fog": {"cont": 0.25, "burst": 0.45, "hip_roll": 0.30, "ankle_df_boost": 0.85},
    "geriatric_frailty": {"cont": 0.30, "burst": 0.40, "hip_roll": 0.30, "ankle_df_boost": 0.80},
}

TERRAIN_MULTIPLIERS: Dict[str, Dict[str, float]] = {
    "level_walk": {"scale": 1.00, "stride_freq_hz": 0.85},
    "ramp_ascent": {"scale": 1.28, "stride_freq_hz": 0.78},
    "ramp_descent": {"scale": 1.22, "stride_freq_hz": 0.80},
    "stair_ascent": {"scale": 1.65, "stride_freq_hz": 0.62},
    "stair_descent": {"scale": 1.45, "stride_freq_hz": 0.65},
}


def _gauss(phi_pct: float, center: float, sigma: float) -> float:
    return math.exp(-0.5 * ((phi_pct - center) / sigma) ** 2)


def _smooth_stance(phi_pct: float) -> float:
    """Smooth [0, 1] envelope active across stance (0-62%)."""
    if phi_pct <= 2.0:
        return 0.5 * (1.0 - math.cos(math.pi * phi_pct / 2.0))
    if phi_pct <= 54.0:
        return 1.0
    if phi_pct <= 64.0:
        return 0.5 * (1.0 + math.cos(math.pi * (phi_pct - 54.0) / 10.0))
    return 0.0


def _rms(vals: List[float]) -> float:
    return math.sqrt(sum(v * v for v in vals) / max(len(vals), 1))


def plan_gait_torque_profile(
    mass_kg: float = 70.0,
    height_m: float = 1.72,
    pelvis_width_m: float | None = None,
    disorder: str = "complete_sci",
    terrain: str = "level_walk",
) -> Dict[str, Any]:
    if disorder not in DISORDER_SUPPORT_SCALE:
        raise ValueError(f"Unknown disorder '{disorder}'. Choices: {sorted(DISORDER_SUPPORT_SCALE)}")
    if terrain not in TERRAIN_MULTIPLIERS:
        raise ValueError(f"Unknown terrain '{terrain}'. Choices: {sorted(TERRAIN_MULTIPLIERS)}")
    if mass_kg < 25.0 or mass_kg > 160.0:
        raise ValueError("mass_kg must be in [25, 160]")

    pw = pelvis_width_m if pelvis_width_m is not None else round(0.191 * height_m, 4)
    ds = DISORDER_SUPPORT_SCALE[disorder]
    tm = TERRAIN_MULTIPLIERS[terrain]
    t_scale = tm["scale"]
    freq_hz = tm["stride_freq_hz"]
    omega_base = 2.0 * math.pi * freq_hz

    # Physical torque scaling references (70 kg, 1.72 m baseline Winter 2009 norms)
    mh_scale = (mass_kg / 70.0) * (height_m / 1.72)
    hip_roll_hold = mass_kg * 0.52 * 9.81 * (0.5 * pw) * 0.85 * ds["hip_roll"] * t_scale

    joints = ("hip_pitch", "hip_roll", "knee_pitch", "ankle_pitch", "ankle_roll")
    curves: Dict[str, Dict[str, List[float]]] = {
        j: {"continuous_support_nm": [], "phase_burst_nm": [], "total_nm": [], "vel_rad_s": []}
        for j in joints
    }

    for pct in range(101):
        phi = float(pct)
        st = _smooth_stance(phi)
        rad = 2.0 * math.pi * (phi / 100.0)

        # 1. Hip Pitch: continuous stance extension + LR stabilization + ISw flexion burst
        hp_cont = 18.0 * mh_scale * ds["cont"] * t_scale * (0.65 * st + 0.35 * (1.0 - st))
        hp_burst = mh_scale * ds["burst"] * t_scale * (
            48.0 * _gauss(phi, 8.0, 6.0)      # LR extension support
            - 40.0 * _gauss(phi, 70.0, 7.0)   # ISw flexion acceleration
        )
        hp_vel = 0.45 * omega_base * math.cos(rad)

        # 2. Hip Roll: continuous coronal pelvis-leveling torque during single-limb stance
        hr_cont = hip_roll_hold * (0.85 * st + 0.15)
        hr_burst = 0.18 * hip_roll_hold * _gauss(phi, 22.0, 9.0)
        hr_vel = 0.10 * omega_base * math.cos(rad)

        # 3. Knee Pitch: continuous stance anti-buckle + LR shock absorption + ISw swing lift
        kp_cont = 14.0 * mh_scale * ds["cont"] * t_scale * (0.85 * st + 0.15 * (1.0 - st))
        kp_burst = mh_scale * ds["burst"] * t_scale * (
            40.0 * _gauss(phi, 10.0, 6.0)     # LR anti-buckle / shock absorption
            + 26.0 * _gauss(phi, 68.0, 7.0)   # ISw clearance flexion
        )
        kp_vel = 0.65 * omega_base * math.sin(rad)

        # 4. Ankle Pitch: continuous stance plantar support + PSw peak push-off + MSw DF boost
        ap_cont = 20.0 * mh_scale * ds["cont"] * t_scale * st
        ap_burst = mh_scale * t_scale * (
            90.0 * ds["burst"] * _gauss(phi, 49.0, 7.0)           # TSt/PSw peak push-off
            - 12.0 * ds["ankle_df_boost"] * _gauss(phi, 78.0, 9.0)  # MSw dorsiflexion (MTC)
        )
        ap_vel = 0.55 * omega_base * math.sin(2.0 * rad)

        # 5. Ankle Roll: subtle continuous mediolateral CoP stabilization
        ar_cont = 8.0 * mh_scale * ds["hip_roll"] * t_scale * st
        ar_burst = 10.0 * mh_scale * ds["hip_roll"] * t_scale * _gauss(phi, 25.0, 10.0)
        ar_vel = 0.08 * omega_base * math.cos(rad)

        for j, c_val, b_val, vel in (
            ("hip_pitch", hp_cont, hp_burst, hp_vel),
            ("hip_roll", hr_cont, hr_burst, hr_vel),
            ("knee_pitch", kp_cont, kp_burst, kp_vel),
            ("ankle_pitch", ap_cont, ap_burst, ap_vel),
            ("ankle_roll", ar_cont, ar_burst, ar_vel),
        ):
            curves[j]["continuous_support_nm"].append(round(c_val, 3))
            curves[j]["phase_burst_nm"].append(round(b_val, 3))
            curves[j]["total_nm"].append(round(c_val + b_val, 3))
            curves[j]["vel_rad_s"].append(round(vel, 4))

    active_windows = {
        "hip_pitch": ["LR 2-12% (ext support)", "MSt 12-35% (continuous)", "ISw 62-75% (flex burst)"],
        "hip_roll": ["MSt 12-35% (coronal pelvis leveling)"],
        "knee_pitch": ["LR 2-12% (anti-buckle/shock)", "ISw 62-75% (clearance lift)"],
        "ankle_pitch": ["TSt/PSw 38-60% (peak push-off)", "MSw 75-87% (DF / MTC boost)"],
        "ankle_roll": ["MSt 12-40% (mediolateral CoP balance)"],
    }

    summary: Dict[str, Any] = {}
    bilateral_mech_power_rms = 0.0
    bilateral_mech_power_peak = 0.0
    for j in joints:
        tot = curves[j]["total_nm"]
        cont = curves[j]["continuous_support_nm"]
        vel = curves[j]["vel_rad_s"]
        # Real positive mechanical power demand (eccentric braking does not draw battery power)
        pwr_pos = [max(0.0, t * v) for t, v in zip(tot, vel)]
        pwr_abs = [abs(t * v) for t, v in zip(tot, vel)]
        peak_idx = max(range(len(tot)), key=lambda idx: abs(tot[idx]))
        p_rms = sum(pwr_pos) / len(pwr_pos)
        p_pk = max(pwr_abs)
        bilateral_mech_power_rms += 2.0 * p_rms
        bilateral_mech_power_peak += 2.0 * p_pk
        summary[j] = {
            "tau_rms_nm": round(_rms(tot), 2),
            "tau_peak_nm": round(abs(tot[peak_idx]), 2),
            "continuous_support_rms_nm": round(_rms(cont), 2),
            "peak_phase_pct": peak_idx,
            "mech_power_rms_w": round(p_rms, 2),
            "mech_power_peak_w": round(p_pk, 2),
            "active_windows": active_windows[j],
        }

    return {
        "patient": {"mass_kg": mass_kg, "height_m": height_m, "pelvis_width_m": pw},
        "disorder": disorder,
        "terrain": terrain,
        "terrain_torque_scale": t_scale,
        "stride_freq_hz": freq_hz,
        "total_bilateral_mech_power_rms_w": round(bilateral_mech_power_rms, 2),
        "total_bilateral_mech_power_peak_w": round(bilateral_mech_power_peak, 2),
        "joints": summary,
        "curves_101": curves,
    }


def _fmt_arr(vals: List[float]) -> str:
    return ", ".join(f"{v:.2f}" for v in vals)


def export_cpp20_torque_lut(profile: Dict[str, Any]) -> str:
    c = profile["curves_101"]
    return f"""// Zero-heap C++20 Gait-Phase Torque Profile LUT (0-100%, 101 points)
// Disorder: {profile['disorder']} | Terrain: {profile['terrain']} | Mass: {profile['patient']['mass_kg']:.1f} kg
#pragma once
#include <algorithm>
#include <array>
#include <cmath>

namespace gait_lut {{

struct TorqueProfileLUT {{
  static constexpr std::array<double, 101> kHipPitchNm = {{{_fmt_arr(c['hip_pitch']['total_nm'])}}};
  static constexpr std::array<double, 101> kHipRollNm = {{{_fmt_arr(c['hip_roll']['total_nm'])}}};
  static constexpr std::array<double, 101> kKneePitchNm = {{{_fmt_arr(c['knee_pitch']['total_nm'])}}};
  static constexpr std::array<double, 101> kAnklePitchNm = {{{_fmt_arr(c['ankle_pitch']['total_nm'])}}};
  static constexpr std::array<double, 101> kAnkleRollNm = {{{_fmt_arr(c['ankle_roll']['total_nm'])}}};

  static constexpr double sample_nm(const std::array<double, 101>& lut, double phase_0_1) noexcept {{
    const double p = std::clamp(phase_0_1, 0.0, 1.0) * 100.0;
    const size_t i0 = static_cast<size_t>(p);
    const size_t i1 = std::min(i0 + 1, static_cast<size_t>(100));
    const double u = p - static_cast<double>(i0);
    return lut[i0] + u * (lut[i1] - lut[i0]);
  }}
}};

}}  // namespace gait_lut
"""


def export_c99_torque_lut(profile: Dict[str, Any]) -> str:
    c = profile["curves_101"]
    return f"""/* Embedded C99 Gait-Phase Torque Profile LUT (0-100%, 101 points, zero malloc) */
/* Disorder: {profile['disorder']} | Terrain: {profile['terrain']} | Mass: {profile['patient']['mass_kg']:.1f} kg */
#ifndef GAIT_TORQUE_LUT_H
#define GAIT_TORQUE_LUT_H

static const double gait_lut_hip_pitch_nm[101] = {{{_fmt_arr(c['hip_pitch']['total_nm'])}}};
static const double gait_lut_hip_roll_nm[101] = {{{_fmt_arr(c['hip_roll']['total_nm'])}}};
static const double gait_lut_knee_pitch_nm[101] = {{{_fmt_arr(c['knee_pitch']['total_nm'])}}};
static const double gait_lut_ankle_pitch_nm[101] = {{{_fmt_arr(c['ankle_pitch']['total_nm'])}}};
static const double gait_lut_ankle_roll_nm[101] = {{{_fmt_arr(c['ankle_roll']['total_nm'])}}};

static inline double gait_lut_sample_nm(const double lut[101], double phase_0_1) {{
  double p = phase_0_1;
  if (p < 0.0) p = 0.0;
  if (p > 1.0) p = 1.0;
  p *= 100.0;
  int i0 = (int)p;
  int i1 = (i0 < 100) ? (i0 + 1) : 100;
  double u = p - (double)i0;
  return lut[i0] + u * (lut[i1] - lut[i0]);
}}

#endif /* GAIT_TORQUE_LUT_H */
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan 0-100% continuous + phase-burst gait torque profiles")
    parser.add_argument("--mass", type=float, default=70.0)
    parser.add_argument("--height", type=float, default=1.72)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--disorder", choices=sorted(DISORDER_SUPPORT_SCALE), default="complete_sci")
    parser.add_argument("--terrain", choices=sorted(TERRAIN_MULTIPLIERS), default="level_walk")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.out_dir:
        out = pathlib.Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        prof = plan_gait_torque_profile(args.mass, args.height, args.pelvis_width, args.disorder, args.terrain)
        (out / "gait_torque_profile.json").write_text(json.dumps(prof, indent=2), encoding="utf-8")
        (out / "gait_torque_lut.hpp").write_text(export_cpp20_torque_lut(prof), encoding="utf-8")
        (out / "gait_torque_lut.h").write_text(export_c99_torque_lut(prof), encoding="utf-8")
        print(json.dumps({"wrote_dir": str(out), "joints": prof["joints"]}, indent=2))
    elif args.demo:
        demo = {}
        for m in (70.0, 100.0, 120.0):
            p = plan_gait_torque_profile(m, 1.72 if m < 90 else 1.82, None, args.disorder, args.terrain)
            demo[f"{int(m)}kg"] = {
                "bilateral_mech_power_rms_w": p["total_bilateral_mech_power_rms_w"],
                "ankle_pitch": p["joints"]["ankle_pitch"],
                "hip_pitch": p["joints"]["hip_pitch"],
                "knee_pitch": p["joints"]["knee_pitch"],
            }
        print(json.dumps(demo, indent=2))
    else:
        p = plan_gait_torque_profile(args.mass, args.height, args.pelvis_width, args.disorder, args.terrain)
        p.pop("curves_101", None)
        print(json.dumps(p, indent=2))


if __name__ == "__main__":
    main()
