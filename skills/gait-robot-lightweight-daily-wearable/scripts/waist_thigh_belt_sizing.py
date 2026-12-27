#!/usr/bin/env python3
"""Waist and thigh circumferential belt sizing, retention, and pressure calculator.

Pure Python 3 standard library only — zero external dependencies.

Models everyday hip-assist wearables (e.g. GaitLite-W1, WIM S/EX, Hypershell/Dnsys class)
where the robot secures to the wearer via a waist belt (with dual ladder-lock adjusters +
front twin-tab quick-release buckle) and bilateral circumferential thigh wrap straps
(with quick-release magnetic buckles, ladder-lock adjusters, and hook-and-loop cinch pull-tabs).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict

# Supported anthropometric fit envelopes (cm)
WAIST_MIN_CM = 68.0
WAIST_MAX_CM = 118.0
THIGH_MIN_CM = 38.0
THIGH_MAX_CM = 66.0
THIGH_LEN_MIN_CM = 35.0
THIGH_LEN_MAX_CM = 47.0

# Rigid waist-wing sizing hardware (GaitLite-W1 C-arch wing envelope)
WAIST_WING_MIN_MM = 260.0
WAIST_WING_MAX_MM = 390.0
WAIST_DETENT_PITCH_MM = 5.0
WAIST_TAIL_MIN_MM = 110.0

# Thigh telescoping slider (60 mm travel, 10 mm × 6 detents)
THIGH_SLIDER_TRAVEL_MM = 60.0
THIGH_SLIDER_PITCH_MM = 10.0

# Material / safety limits
GRAVITY_M_S2 = 9.81
HEEL_STRIKE_DYN_FACTOR = 2.5
CLOTHING_FRICTION_MU = 0.45
WAIST_CONTINUOUS_PRESSURE_LIMIT_KPA = 8.0
THIGH_PADDLE_AREA_CM2 = 68.0
THIGH_BURST_PRESSURE_LIMIT_KPA = 35.0
WEBBING_ULTIMATE_TENSILE_N = 2000.0
WEBBING_MIN_SF = 10.0
MAG_BUCKLE_SHEAR_RATING_N = 350.0
MAG_BUCKLE_MIN_SF = 4.0
DONNING_TIME_LIMIT_S = 25.0


def _snap_to_pitch(value_mm: float, pitch_mm: float, lo_mm: float, hi_mm: float) -> float:
    snapped = round(value_mm / pitch_mm) * pitch_mm
    return max(lo_mm, min(hi_mm, snapped))


def evaluate_waist_thigh_belts(
    waist_circumference_cm: float = 84.0,
    thigh_circumference_cm: float = 52.0,
    thigh_length_cm: float = 41.0,
    robot_mass_kg: float = 1.88,
    peak_hip_torque_nm: float = 20.0,
    thigh_lever_arm_m: float = 0.28,
    waist_belt_width_mm: float = 38.0,
    thigh_strap_width_mm: float = 32.0,
) -> Dict[str, Any]:
    """Compute fit, belt adjustment tails, friction retention, contact pressure, and safety factors."""
    if waist_circumference_cm <= 0 or thigh_circumference_cm <= 0 or thigh_length_cm <= 0:
        raise ValueError("Circumference and length inputs must be positive.")
    if robot_mass_kg <= 0 or peak_hip_torque_nm < 0 or thigh_lever_arm_m <= 0:
        raise ValueError("Mass and lever arm must be positive; torque must be non-negative.")
    if waist_belt_width_mm <= 0 or thigh_strap_width_mm <= 0:
        raise ValueError("Belt/strap widths must be positive.")

    waist_fit_ok = WAIST_MIN_CM <= waist_circumference_cm <= WAIST_MAX_CM
    thigh_fit_ok = THIGH_MIN_CM <= thigh_circumference_cm <= THIGH_MAX_CM
    thigh_length_fit_ok = THIGH_LEN_MIN_CM <= thigh_length_cm <= THIGH_LEN_MAX_CM

    # Map waist circumference (68–118 cm) linearly to rear wing span (260–390 mm), snapped to 5 mm detents
    waist_frac = (waist_circumference_cm - WAIST_MIN_CM) / (WAIST_MAX_CM - WAIST_MIN_CM)
    waist_wing_width_mm = _snap_to_pitch(
        WAIST_WING_MIN_MM + waist_frac * (WAIST_WING_MAX_MM - WAIST_WING_MIN_MM),
        WAIST_DETENT_PITCH_MM,
        WAIST_WING_MIN_MM,
        WAIST_WING_MAX_MM,
    )

    # Full waist belt webbing cut accommodates maximum waist (118 cm) + 2×110 mm ladder-lock cinch tails
    # Subtract the rigid C-arch rear core/wing span that already bridges the back of the pelvis
    max_webbing_total_mm = WAIST_MAX_CM * 10.0 - WAIST_WING_MAX_MM + 2.0 * WAIST_TAIL_MIN_MM
    active_webbing_mm = waist_circumference_cm * 10.0 - waist_wing_width_mm
    waist_webbing_tail_per_side_mm = max(0.0, (max_webbing_total_mm - active_webbing_mm) * 0.5)
    waist_tail_ok = waist_webbing_tail_per_side_mm >= WAIST_TAIL_MIN_MM - 1e-6

    # Thigh slider detent index (0..6 across 60 mm stroke @ 10 mm pitch)
    thigh_len_frac = (thigh_length_cm - THIGH_LEN_MIN_CM) / (THIGH_LEN_MAX_CM - THIGH_LEN_MIN_CM)
    thigh_slider_offset_mm = _snap_to_pitch(
        thigh_len_frac * THIGH_SLIDER_TRAVEL_MM,
        THIGH_SLIDER_PITCH_MM,
        0.0,
        THIGH_SLIDER_TRAVEL_MM,
    )

    # Thigh wrap-strap loop sizing: total cut accommodates max thigh (66 cm) + 90 mm hook-and-loop overlap margin
    thigh_strap_total_mm = THIGH_MAX_CM * 10.0 + 90.0
    thigh_strap_tail_mm = max(0.0, thigh_strap_total_mm - thigh_circumference_cm * 10.0)

    # Waist belt vertical anti-slip retention under dynamic heel-strike loading
    waist_vertical_load_n = robot_mass_kg * GRAVITY_M_S2 * HEEL_STRIKE_DYN_FACTOR
    # Capstan/radial clamp: normal force N_total = F_vert / mu; for hoop tension T around full band,
    # total radial force integrated over 2*pi is 2*pi*T -> T_waist = F_vert / (2 * pi * mu)
    waist_hoop_tension_n = waist_vertical_load_n / (2.0 * math.pi * CLOTHING_FRICTION_MU)
    waist_radius_m = (waist_circumference_cm * 0.01) / (2.0 * math.pi)
    waist_band_width_m = waist_belt_width_mm * 0.001
    # Hoop pressure p = T / (r * w) (equivalently F_vert / (mu * C * w))
    waist_contact_pressure_kpa = (waist_hoop_tension_n / (waist_radius_m * waist_band_width_m)) / 1000.0
    waist_pressure_ok = waist_contact_pressure_kpa <= WAIST_CONTINUOUS_PRESSURE_LIMIT_KPA

    # Thigh tangential force, anterior paddle burst pressure, and posterior wrap-strap tension
    thigh_tangential_force_n = peak_hip_torque_nm / thigh_lever_arm_m
    thigh_paddle_area_m2 = THIGH_PADDLE_AREA_CM2 * 1e-4
    thigh_paddle_pressure_kpa = (thigh_tangential_force_n / thigh_paddle_area_m2) / 1000.0
    thigh_pressure_ok = thigh_paddle_pressure_kpa <= THIGH_BURST_PRESSURE_LIMIT_KPA

    # Posterior wrap strap shares reaction across two branches (medial + lateral)
    thigh_wrap_strap_tension_n = thigh_tangential_force_n * 0.5
    thigh_webbing_sf = (
        WEBBING_ULTIMATE_TENSILE_N / thigh_wrap_strap_tension_n
        if thigh_wrap_strap_tension_n > 0
        else float("inf")
    )
    thigh_buckle_sf = (
        MAG_BUCKLE_SHEAR_RATING_N / thigh_wrap_strap_tension_n
        if thigh_wrap_strap_tension_n > 0
        else float("inf")
    )
    waist_webbing_sf = WEBBING_ULTIMATE_TENSILE_N / waist_hoop_tension_n
    waist_buckle_sf = MAG_BUCKLE_SHEAR_RATING_N / waist_hoop_tension_n

    webbing_sf_ok = min(thigh_webbing_sf, waist_webbing_sf) >= WEBBING_MIN_SF
    buckle_sf_ok = min(thigh_buckle_sf, waist_buckle_sf) >= MAG_BUCKLE_MIN_SF

    # Donning time breakdown (seconds): twin-tab QR waist 4 s + dual ladder-lock 4 s + L/R thigh buckles 6 s + L/R hook-and-loop cinch 6 s
    donning_breakdown_s = {
        "waist_fidlock_s": 4.0,
        "waist_dual_ladderlock_s": 4.0,
        "thigh_lr_mag_buckles_s": 6.0,
        "thigh_lr_velcro_cinch_s": 6.0,
    }
    donning_time_est_s = sum(donning_breakdown_s.values())
    donning_ok = donning_time_est_s <= DONNING_TIME_LIMIT_S

    checks = {
        "waist_fit_ok": waist_fit_ok,
        "thigh_fit_ok": thigh_fit_ok,
        "thigh_length_fit_ok": thigh_length_fit_ok,
        "waist_tail_ok": waist_tail_ok,
        "waist_pressure_ok": waist_pressure_ok,
        "thigh_pressure_ok": thigh_pressure_ok,
        "webbing_sf_ok": webbing_sf_ok,
        "buckle_sf_ok": buckle_sf_ok,
        "donning_ok": donning_ok,
    }

    return {
        "inputs": {
            "waist_circumference_cm": round(waist_circumference_cm, 2),
            "thigh_circumference_cm": round(thigh_circumference_cm, 2),
            "thigh_length_cm": round(thigh_length_cm, 2),
            "robot_mass_kg": round(robot_mass_kg, 3),
            "peak_hip_torque_nm": round(peak_hip_torque_nm, 2),
            "thigh_lever_arm_m": round(thigh_lever_arm_m, 3),
            "waist_belt_width_mm": round(waist_belt_width_mm, 1),
            "thigh_strap_width_mm": round(thigh_strap_width_mm, 1),
        },
        "fit_ranges_cm": {
            "waist_cm": [WAIST_MIN_CM, WAIST_MAX_CM],
            "thigh_cm": [THIGH_MIN_CM, THIGH_MAX_CM],
            "thigh_length_cm": [THIGH_LEN_MIN_CM, THIGH_LEN_MAX_CM],
        },
        "waist_fit_ok": waist_fit_ok,
        "thigh_fit_ok": thigh_fit_ok,
        "thigh_length_fit_ok": thigh_length_fit_ok,
        "waist_wing_width_mm": round(waist_wing_width_mm, 1),
        "waist_webbing_tail_per_side_mm": round(waist_webbing_tail_per_side_mm, 1),
        "waist_vertical_load_n": round(waist_vertical_load_n, 2),
        "waist_hoop_tension_n": round(waist_hoop_tension_n, 2),
        "waist_contact_pressure_kpa": round(waist_contact_pressure_kpa, 3),
        "waist_webbing_sf": round(waist_webbing_sf, 2),
        "waist_buckle_sf": round(waist_buckle_sf, 2),
        "thigh_slider_offset_mm": round(thigh_slider_offset_mm, 1),
        "thigh_strap_tail_mm": round(thigh_strap_tail_mm, 1),
        "thigh_tangential_force_n": round(thigh_tangential_force_n, 2),
        "thigh_paddle_pressure_kpa": round(thigh_paddle_pressure_kpa, 2),
        "thigh_wrap_strap_tension_n": round(thigh_wrap_strap_tension_n, 2),
        "thigh_webbing_sf": round(thigh_webbing_sf, 2) if math.isfinite(thigh_webbing_sf) else None,
        "thigh_buckle_sf": round(thigh_buckle_sf, 2) if math.isfinite(thigh_buckle_sf) else None,
        "donning_time_est_s": round(donning_time_est_s, 1),
        "donning_breakdown_s": donning_breakdown_s,
        "limits": {
            "waist_continuous_pressure_limit_kpa": WAIST_CONTINUOUS_PRESSURE_LIMIT_KPA,
            "thigh_burst_pressure_limit_kpa": THIGH_BURST_PRESSURE_LIMIT_KPA,
            "webbing_min_sf": WEBBING_MIN_SF,
            "mag_buckle_min_sf": MAG_BUCKLE_MIN_SF,
            "donning_time_limit_s": DONNING_TIME_LIMIT_S,
            "waist_tail_min_mm": WAIST_TAIL_MIN_MM,
        },
        "checks": checks,
        "all_checks_ok": all(checks.values()),
    }


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Waist and thigh circumferential belt sizing calculator.")
    p.add_argument("--demo", action="store_true", help="Run with nominal GaitLite-W1 parameters.")
    p.add_argument("--waist-cm", type=float, default=84.0)
    p.add_argument("--thigh-cm", type=float, default=52.0)
    p.add_argument("--thigh-length-cm", type=float, default=41.0)
    p.add_argument("--robot-mass-kg", type=float, default=1.88)
    p.add_argument("--peak-torque-nm", type=float, default=20.0)
    p.add_argument("--thigh-lever-arm-m", type=float, default=0.28)
    p.add_argument("--out-json", type=Path, default=None, help="Optional path to save JSON report.")
    return p


def main() -> int:
    args = _build_parser().parse_args()
    res = evaluate_waist_thigh_belts(
        waist_circumference_cm=args.waist_cm,
        thigh_circumference_cm=args.thigh_cm,
        thigh_length_cm=args.thigh_length_cm,
        robot_mass_kg=args.robot_mass_kg,
        peak_hip_torque_nm=args.peak_torque_nm,
        thigh_lever_arm_m=args.thigh_lever_arm_m,
    )
    txt = json.dumps(res, indent=2, ensure_ascii=False)
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0 if res["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
