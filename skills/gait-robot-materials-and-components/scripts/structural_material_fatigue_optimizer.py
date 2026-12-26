#!/usr/bin/env python3
"""Structural material, 10^7-cycle Goodman fatigue, galvanic & distal-mass optimizer.

Python 3 standard library only.
Analytical pre-FEA screening tool — does NOT replace full B-Rep nonlinear/fatigue FEA.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

# Verified mechanical, fatigue (10^7 cycles), and galvanic potential (V vs SCE) data
MATERIALS: dict[str, dict[str, Any]] = {
    "pla_3dprint": {
        "name": "PLA (FDM 3D Print — Anti-pattern)",
        "density_kg_m3": 1240.0,
        "yield_mpa": 45.0,
        "uts_mpa": 55.0,
        "fatigue_1e7_mpa": 12.0,
        "modulus_gpa": 3.2,
        "galvanic_v_sce": None,  # Insulator
        "ul94_v0": False,
        "relative_cost": 1.0,
        "note": "Z-layer delamination & creep; mockups only, never load-bearing gait links.",
    },
    "pc_abs_ul94v0": {
        "name": "PC/ABS (UL 94 V-0 Flame Retardant)",
        "density_kg_m3": 1180.0,
        "yield_mpa": 55.0,
        "uts_mpa": 62.0,
        "fatigue_1e7_mpa": 18.0,
        "modulus_gpa": 2.3,
        "galvanic_v_sce": None,
        "ul94_v0": True,
        "relative_cost": 1.6,
        "note": "Ideal for clean molded outer shrouds, guards, and IP54 battery covers.",
    },
    "cf_peek_30": {
        "name": "CF-PEEK (30% Carbon Fiber)",
        "density_kg_m3": 1400.0,
        "yield_mpa": 210.0,
        "uts_mpa": 250.0,
        "fatigue_1e7_mpa": 135.0,
        "modulus_gpa": 20.0,
        "galvanic_v_sce": 0.15,
        "ul94_v0": True,
        "relative_cost": 8.0,
        "note": "High-heat, clean slim molded structural covers and light brackets.",
    },
    "al_6061_t6": {
        "name": "Al 6061-T6",
        "density_kg_m3": 2700.0,
        "yield_mpa": 276.0,
        "uts_mpa": 310.0,
        "fatigue_1e7_mpa": 96.0,
        "modulus_gpa": 69.0,
        "galvanic_v_sce": -0.74,
        "ul94_v0": True,
        "relative_cost": 2.0,
        "note": "Good for lightly loaded spacers/jigs; weak for slim high-load SCI frames.",
    },
    "al_7075_t651": {
        "name": "Al 7075-T651",
        "density_kg_m3": 2810.0,
        "yield_mpa": 503.0,
        "uts_mpa": 572.0,
        "fatigue_1e7_mpa": 160.0,
        "modulus_gpa": 71.7,
        "galvanic_v_sce": -0.75,
        "ul94_v0": True,
        "relative_cost": 3.0,
        "note": "Strong CNC aluminum; isolate electrically if paired with CFRP!",
    },
    "cfrp_t700_qi": {
        "name": "CFRP T700/Epoxy (Quasi-Isotropic Layup)",
        "density_kg_m3": 1570.0,
        "yield_mpa": 650.0,
        "uts_mpa": 780.0,
        "fatigue_1e7_mpa": 420.0,
        "modulus_gpa": 55.0,
        "galvanic_v_sce": 0.25,
        "ul94_v0": False,
        "relative_cost": 6.5,
        "note": "Top specific strength/stiffness for thigh/shank tubes; add GFRP barrier vs Al.",
    },
    "ti_6al_4v": {
        "name": "Ti-6Al-4V (Grade 5, Annealed)",
        "density_kg_m3": 4430.0,
        "yield_mpa": 880.0,
        "uts_mpa": 950.0,
        "fatigue_1e7_mpa": 510.0,
        "modulus_gpa": 114.0,
        "galvanic_v_sce": -0.05,
        "ul94_v0": True,
        "relative_cost": 10.0,
        "note": "Best for slim joint housings, mechanical hard stops, CFRP inserts & bolts.",
    },
    "ss_17_4ph_h900": {
        "name": "17-4PH Stainless Steel (H900)",
        "density_kg_m3": 7800.0,
        "yield_mpa": 1170.0,
        "uts_mpa": 1310.0,
        "fatigue_1e7_mpa": 750.0,
        "modulus_gpa": 197.0,
        "galvanic_v_sce": -0.08,
        "ul94_v0": True,
        "relative_cost": 5.0,
        "note": "Extreme fatigue/shear strength for compact output shafts, spline hubs & pins.",
    },
}

# Distal metabolic cost penalty (% per +1 kg added bilateral, Browning et al. 2007 trend)
DISTAL_METABOLIC_PCT_PER_KG = {
    "pelvis": 1.0,
    "joint_housing": 2.2,
    "thigh_link": 2.6,
    "shank_link": 4.8,
    "ankle_foot": 8.5,
    "outer_cover": 2.6,
}

# Representative peak bending moments per kg of patient mass (complete-SCI / stair worst case)
ROLE_DEFAULTS = {
    "thigh_link": {"length_m": 0.43, "m_per_kg": 1.55, "od_mm": 34.0, "wall_mm": 2.5},
    "shank_link": {"length_m": 0.42, "m_per_kg": 1.25, "od_mm": 30.0, "wall_mm": 2.2},
    "joint_housing": {"length_m": 0.14, "m_per_kg": 2.10, "od_mm": 40.0, "wall_mm": 3.5},
    "outer_cover": {"length_m": 0.25, "m_per_kg": 0.18, "od_mm": 36.0, "wall_mm": 2.0},
}


def check_galvanic_pair(mat_a: str, mat_b: str) -> dict[str, Any]:
    """Evaluate electrochemical galvanic corrosion risk between two mated materials."""
    if mat_a not in MATERIALS or mat_b not in MATERIALS:
        raise ValueError(f"Unknown material key(s): {mat_a}, {mat_b}")
    va = MATERIALS[mat_a]["galvanic_v_sce"]
    vb = MATERIALS[mat_b]["galvanic_v_sce"]
    if va is None or vb is None:
        return {
            "pair": [mat_a, mat_b],
            "delta_v_sce": 0.0,
            "risk": "SAFE_NON_CONDUCTIVE",
            "mitigation": "At least one material is electrically insulating; no galvanic cell forms.",
        }
    dv = abs(float(va) - float(vb))
    if dv <= 0.15:
        risk = "SAFE"
        mitigation = "Direct contact acceptable under standard coating/sealing."
    elif dv <= 0.35:
        risk = "MODERATE_SEALANT_REQUIRED"
        mitigation = "Apply structural epoxy primer, anodizing/passivation, or wet-installed fasteners."
    else:
        risk = "HIGH_RISK_INSULATION_MANDATORY"
        mitigation = (
            "MANDATORY barrier: insert 0.2–0.5 mm fiberglass (GFRP) ply, structural adhesive film, "
            "or Ti-6Al-4V insert + non-conductive bolt sleeves/washers to prevent rapid anodic pitting."
        )
    return {
        "pair": [mat_a, mat_b],
        "potentials_v_sce": {mat_a: va, mat_b: vb},
        "delta_v_sce": round(dv, 3),
        "risk": risk,
        "mitigation": mitigation,
    }


def evaluate_link_material(
    material_key: str,
    part_role: str = "thigh_link",
    patient_mass_kg: float = 100.0,
    od_mm: float | None = None,
    wall_mm: float | None = None,
    length_m: float | None = None,
    m_peak_nm: float | None = None,
    k_f: float = 1.8,
    k_e: float = 0.85,
    sf_static_req: float = 2.5,
    sf_fatigue_req: float = 1.5,
) -> dict[str, Any]:
    """Evaluate a hollow circular tube link for static yield, 10^7 Goodman fatigue, mass & deflection."""
    if material_key not in MATERIALS:
        raise ValueError(f"Unknown material '{material_key}'. Choose from {sorted(MATERIALS)}")
    if part_role not in ROLE_DEFAULTS:
        raise ValueError(f"Unknown part_role '{part_role}'. Choose from {sorted(ROLE_DEFAULTS)}")

    mat = MATERIALS[material_key]
    rd = ROLE_DEFAULTS[part_role]
    od_m = (od_mm if od_mm is not None else rd["od_mm"]) * 1e-3
    wall_m = (wall_mm if wall_mm is not None else rd["wall_mm"]) * 1e-3
    if wall_m <= 0.0 or 2.0 * wall_m >= od_m:
        raise ValueError(f"Invalid tube wall thickness ({wall_m*1e3} mm) for OD ({od_m*1e3} mm).")

    id_m = od_m - 2.0 * wall_m
    len_m = length_m if length_m is not None else rd["length_m"]
    peak_nm = m_peak_nm if m_peak_nm is not None else patient_mass_kg * rd["m_per_kg"]
    alt_nm = 0.55 * peak_nm
    mean_nm = 0.45 * peak_nm

    area_m2 = (math.pi / 4.0) * (od_m**2 - id_m**2)
    i_m4 = (math.pi / 64.0) * (od_m**4 - id_m**4)
    z_m3 = i_m4 / (od_m / 2.0)

    sigma_max_mpa = (k_f * peak_nm / z_m3) * 1e-6
    sigma_alt_mpa = (k_f * alt_nm / z_m3) * 1e-6
    sigma_mean_mpa = (k_f * mean_nm / z_m3) * 1e-6

    sf_static = mat["yield_mpa"] / sigma_max_mpa
    se_eff_mpa = mat["fatigue_1e7_mpa"] * k_e
    goodman_denom = (sigma_alt_mpa / se_eff_mpa) + (sigma_mean_mpa / mat["uts_mpa"])
    sf_fatigue = 1.0 / goodman_denom if goodman_denom > 0.0 else float("inf")

    e_pa = mat["modulus_gpa"] * 1e9
    tip_deflection_mm = (peak_nm * (len_m**2) / (2.0 * e_pa * i_m4)) * 1e3
    link_mass_kg = mat["density_kg_m3"] * area_m2 * len_m
    metabolic_penalty_pct = link_mass_kg * DISTAL_METABOLIC_PCT_PER_KG[part_role]

    static_ok = sf_static >= sf_static_req
    fatigue_ok = sf_fatigue >= sf_fatigue_req
    passes_all = static_ok and fatigue_ok

    return {
        "material_key": material_key,
        "name": mat["name"],
        "part_role": part_role,
        "geometry": {"od_mm": round(od_m * 1e3, 2), "wall_mm": round(wall_m * 1e3, 2), "length_m": round(len_m, 3)},
        "m_peak_nm": round(peak_nm, 2),
        "sigma_max_mpa": round(sigma_max_mpa, 2),
        "sf_static": round(sf_static, 2),
        "sf_fatigue_1e7": round(sf_fatigue, 2),
        "tip_deflection_mm": round(tip_deflection_mm, 3),
        "link_mass_kg": round(link_mass_kg, 4),
        "link_mass_g": round(link_mass_kg * 1e3, 1),
        "distal_metabolic_penalty_pct": round(metabolic_penalty_pct, 3),
        "relative_cost": mat["relative_cost"],
        "ul94_v0": mat["ul94_v0"],
        "static_ok": static_ok,
        "fatigue_ok": fatigue_ok,
        "passes_all": passes_all,
        "note": mat["note"],
    }


def optimize_exoskeleton_materials(
    patient_mass_kg: float = 100.0,
    part_role: str = "thigh_link",
    od_mm: float | None = None,
    wall_mm: float | None = None,
    k_f: float = 1.8,
) -> dict[str, Any]:
    """Compare all 8 materials for a link role and recommend the lightest passing choice."""
    results = [
        evaluate_link_material(
            key,
            part_role=part_role,
            patient_mass_kg=patient_mass_kg,
            od_mm=od_mm,
            wall_mm=wall_mm,
            k_f=k_f,
        )
        for key in MATERIALS
    ]
    passing = sorted([r for r in results if r["passes_all"]], key=lambda r: r["link_mass_kg"])
    recommended = passing[0] if passing else None
    cost_pick = sorted(passing, key=lambda r: (r["relative_cost"], r["link_mass_kg"]))[0] if passing else None

    return {
        "schema": "gait_robot_material_fatigue_optimization_v1",
        "disclaimer": (
            "Analytical pre-FEA material screening only. Confirm final wall thicknesses, bolted "
            "joints, composite layups, and 10^6–10^7 cycle durability with B-Rep FEA and coupon tests."
        ),
        "inputs": {
            "patient_mass_kg": patient_mass_kg,
            "part_role": part_role,
            "k_f_notch": k_f,
            "sf_static_req": 2.5,
            "sf_fatigue_req": 1.5,
        },
        "recommended_lightest_passing": recommended,
        "recommended_best_cost_passing": cost_pick,
        "galvanic_checks": [
            check_galvanic_pair("cfrp_t700_qi", "al_7075_t651"),
            check_galvanic_pair("cfrp_t700_qi", "ti_6al_4v"),
            check_galvanic_pair("ti_6al_4v", "ss_17_4ph_h900"),
        ],
        "comparison": sorted(results, key=lambda r: (not r["passes_all"], r["link_mass_kg"])),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Optimize exoskeleton structural materials for fatigue & weight.")
    p.add_argument("--mass-kg", type=float, default=100.0)
    p.add_argument("--part-role", choices=sorted(ROLE_DEFAULTS), default="thigh_link")
    p.add_argument("--od-mm", type=float, default=None)
    p.add_argument("--wall-mm", type=float, default=None)
    p.add_argument("--k-f", type=float, default=1.8)
    p.add_argument("--compare-all", action="store_true")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--out", default="")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        output = {
            "thigh_100kg": optimize_exoskeleton_materials(100.0, "thigh_link"),
            "shank_100kg": optimize_exoskeleton_materials(100.0, "shank_link"),
            "joint_housing_100kg": optimize_exoskeleton_materials(100.0, "joint_housing"),
        }
    else:
        output = optimize_exoskeleton_materials(
            patient_mass_kg=args.mass_kg,
            part_role=args.part_role,
            od_mm=args.od_mm,
            wall_mm=args.wall_mm,
            k_f=args.k_f,
        )
    text = json.dumps(output, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote material optimization report to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
