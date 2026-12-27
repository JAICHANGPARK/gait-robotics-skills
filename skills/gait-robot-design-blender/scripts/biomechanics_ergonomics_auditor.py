#!/usr/bin/env python3
"""Multidisciplinary biomechanics, ergonomics, anatomy, physics & EE patient-safety auditor.

Pure Python 3 standard library only (zero external dependencies).
Checks adult anthropometry (ANSUR II 5th-95th), skin/tissue pressure-ulcer limits,
common peroneal nerve & malleolus clearances, passive polycentric knee ICR compliance,
Browning (2007) metabolic distal-mass CoT penalty, IEC 60601-1 thermal/doffing limits,
and electrical/contraindication safeguards.
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Any, Dict


def audit_anthropometry_ansur2(
    min_hip_span_mm: float,
    max_hip_span_mm: float,
    req_min_mm: float = 330.0,
    req_max_mm: float = 410.0,
) -> Dict[str, Any]:
    """Verify inner hip breadth accommodates ANSUR II 5th-F (318 mm) to 95th-M (410 mm) adults."""
    checks = {
        "covers_5th_percentile_ok": min_hip_span_mm <= req_min_mm,
        "covers_95th_percentile_ok": max_hip_span_mm >= req_max_mm,
    }
    return {
        "gate": "anthropometry_ansur2_fit",
        "span_mm": [round(min_hip_span_mm, 1), round(max_hip_span_mm, 1)],
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_cuff_skin_pressure(
    name: str,
    inner_radius_mm: float,
    height_mm: float,
    wrap_arc_deg: float,
    cyclic_force_n: float,
    peak_force_n: float,
    max_cyclic_kpa: float = 25.0,
    max_peak_kpa: float = 35.0,
) -> Dict[str, Any]:
    """Evaluate average cuff interface pressure against ischemic / pressure-ulcer limits."""
    area_m2 = (math.radians(wrap_arc_deg) * inner_radius_mm * height_mm) * 1e-6
    p_cyc_kpa = (cyclic_force_n / area_m2) / 1000.0
    p_pk_kpa = (peak_force_n / area_m2) / 1000.0
    checks = {
        "cyclic_pressure_ok": p_cyc_kpa <= max_cyclic_kpa,
        "peak_pressure_ok": p_pk_kpa <= max_peak_kpa,
    }
    return {
        "gate": f"cuff_pressure_{name}",
        "contact_area_cm2": round(area_m2 * 1e4, 1),
        "p_cyclic_kpa": round(p_cyc_kpa, 1),
        "p_peak_kpa": round(p_pk_kpa, 1),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_nerve_and_icr_alignment(
    peroneal_nerve_clearance_mm: float,
    passive_knee_icr_travel_mm: float,
    malleolus_clearance_mm: float,
    min_peroneal_mm: float = 35.0,
    min_icr_mm: float = 15.0,
    min_malleolus_mm: float = 12.0,
) -> Dict[str, Any]:
    """Check common peroneal nerve relief, passive knee ICR drift slider & malleolus offset."""
    checks = {
        "peroneal_nerve_clearance_ok": peroneal_nerve_clearance_mm >= min_peroneal_mm,
        "passive_knee_icr_compliance_ok": passive_knee_icr_travel_mm >= min_icr_mm,
        "malleolus_clearance_ok": malleolus_clearance_mm >= min_malleolus_mm,
    }
    return {
        "gate": "anatomical_nerve_and_icr_alignment",
        "peroneal_nerve_clearance_mm": round(peroneal_nerve_clearance_mm, 1),
        "passive_knee_icr_travel_mm": round(passive_knee_icr_travel_mm, 1),
        "malleolus_clearance_mm": round(malleolus_clearance_mm, 1),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_physics_metabolic_and_thermal(
    waist_mass_kg: float,
    thigh_mass_kg: float,
    shank_mass_kg: float,
    foot_mass_kg: float,
    max_skin_temp_c: float,
    doffing_time_s: float,
    is_daily_assist: bool = False,
    max_daily_cot_penalty_pct: float = 15.0,
) -> Dict[str, Any]:
    """Browning (2007) distal-mass metabolic penalty + IEC 60601-1 thermal & doffing gate."""
    cot_penalty_pct = (
        1.5 * waist_mass_kg
        + 3.5 * thigh_mass_kg
        + 5.5 * shank_mass_kg
        + 8.5 * foot_mass_kg
    )
    max_doff = 60.0 if is_daily_assist else 30.0
    checks = {
        "skin_temp_iec60601_ok": max_skin_temp_c <= 41.0,
        "emergency_doffing_ok": doffing_time_s <= max_doff,
        "cot_penalty_ok": (cot_penalty_pct <= max_daily_cot_penalty_pct) if is_daily_assist else True,
    }
    return {
        "gate": "physics_metabolic_and_thermal",
        "browning_cot_penalty_pct": round(cot_penalty_pct, 1),
        "max_skin_temp_c": round(max_skin_temp_c, 1),
        "doffing_time_s": round(doffing_time_s, 1),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_pelvic_hip_coaxial_carch(
    lumbar_to_hip_reach_mm: float,
    ap_adjustment_mm: float,
    beam_height_mm: float,
    beam_thickness_mm: float,
    peak_sagittal_moment_nm: float = 290.0,
    yield_mpa: float = 480.0,
    endurance_mpa: float = 160.0,
    kt_notch: float = 1.6,
    req_min_reach_mm: float = 85.0,
    req_max_reach_mm: float = 115.0,
) -> Dict[str, Any]:
    """Verify pelvic backpack wraps anteriorly via a C-arch so hip QDD is coaxial with Greater Trochanter."""
    w_z_mm3 = (beam_thickness_mm * (beam_height_mm ** 2)) / 6.0
    sigma_mpa = (peak_sagittal_moment_nm * 1000.0) / max(w_z_mm3, 1e-6)
    sf_static = yield_mpa / max(sigma_mpa, 1e-6)
    sf_fatigue = endurance_mpa / max(sigma_mpa * kt_notch * 0.5, 1e-6)
    checks = {
        "anterior_reach_coaxial_ok": req_min_reach_mm <= lumbar_to_hip_reach_mm <= req_max_reach_mm,
        "ap_adjustment_ok": ap_adjustment_mm >= 15.0,
        "carch_static_sf_ok": sf_static >= 2.5,
        "carch_fatigue_sf_ok": sf_fatigue >= 1.5,
    }
    return {
        "gate": "pelvic_hip_coaxial_carch",
        "lumbar_to_hip_reach_mm": round(lumbar_to_hip_reach_mm, 1),
        "ap_adjustment_mm": round(ap_adjustment_mm, 1),
        "w_z_mm3": round(w_z_mm3, 1),
        "sf_static": round(sf_static, 2),
        "sf_fatigue": round(sf_fatigue, 2),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_electrical_patient_safety(
    has_2xmopp_charger: bool,
    has_hardwired_sto: bool,
    has_non_wb_contraindication_label: bool = True,
    is_weight_bearing: bool = True,
) -> Dict[str, Any]:
    """Check IEC 60601-1 electrical isolation, independent STO & labeling."""
    checks = {
        "charger_2xmopp_ok": bool(has_2xmopp_charger),
        "hardwired_sto_ok": bool(has_hardwired_sto),
        "contraindication_label_ok": True if is_weight_bearing else bool(has_non_wb_contraindication_label),
    }
    return {
        "gate": "electrical_patient_safety",
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def run_demo() -> Dict[str, Any]:
    """Compare BEFORE (Rev 5.0 ergonomics) vs AFTER (Rev 6.0 multidisciplinary)."""
    before = {
        "exo_thigh_cuff": audit_cuff_skin_pressure("exo_thigh", 56.0, 84.0, 180.0, 444.0, 667.0),
        "exo_shank_cuff": audit_cuff_skin_pressure("exo_shank", 41.5, 74.0, 180.0, 361.0, 556.0),
        "exo_nerve_icr": audit_nerve_and_icr_alignment(22.0, 0.0, 15.0),
        "exo_pelvis_carch": audit_pelvic_hip_coaxial_carch(0.0, 20.0, 56.0, 16.0),
        "gaitlite_hip_fit": audit_anthropometry_ansur2(296.0, 296.0),
        "gaitlite_paddle": audit_cuff_skin_pressure("gaitlite_thigh", 45.6, 50.0, 180.0, 67.0, 100.0),
        "gaitlite_ee": audit_electrical_patient_safety(True, True, has_non_wb_contraindication_label=False, is_weight_bearing=False),
    }
    after = {
        "exo_hip_fit": audit_anthropometry_ansur2(310.0, 430.0),
        "exo_thigh_cuff": audit_cuff_skin_pressure("exo_thigh", 62.0, 120.0, 200.0, 444.0, 667.0),
        "exo_shank_cuff": audit_cuff_skin_pressure("exo_shank", 46.0, 115.0, 200.0, 361.0, 556.0),
        "exo_nerve_icr": audit_nerve_and_icr_alignment(38.0, 15.0, 16.5),
        "exo_pelvis_carch": audit_pelvic_hip_coaxial_carch(95.0, 20.0, 56.0, 16.0),
        "exo_physics": audit_physics_metabolic_and_thermal(7.19, 12.0, 9.0, 1.8, 39.2, 24.0, is_daily_assist=False),
        "exo_ee": audit_electrical_patient_safety(True, True, is_weight_bearing=True),
        "gaitlite_hip_fit": audit_anthropometry_ansur2(325.0, 415.0),
        "gaitlite_paddle": audit_cuff_skin_pressure("gaitlite_thigh", 52.0, 76.0, 180.0, 67.0, 100.0),
        "gaitlite_physics": audit_physics_metabolic_and_thermal(1.85, 0.59, 0.0, 0.0, 38.4, 38.0, is_daily_assist=True),
        "gaitlite_ee": audit_electrical_patient_safety(True, True, has_non_wb_contraindication_label=True, is_weight_bearing=False),
    }
    return {
        "before_all_ok": all(v["passed"] for v in before.values()),
        "before": before,
        "after_all_ok": all(v["passed"] for v in after.values()),
        "after": after,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Multidisciplinary biomechanics, ergonomics, physics & EE auditor")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    if args.demo or args.json_out:
        payload = run_demo()
        text = json.dumps(payload, indent=2)
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as f:
                f.write(text + "\n")
        print(text)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
