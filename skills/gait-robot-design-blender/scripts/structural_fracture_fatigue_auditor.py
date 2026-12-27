#!/usr/bin/env python3
"""Closed-form structural fracture, 10^7-cycle notched fatigue & anti-3DP load-bearing gate.

Pure Python 3 standard library only (zero external dependencies).
Protects users of gait-robotics-skills from shipping wearables that can yield,
crack in fatigue, or catastrophically fracture under human stumble/impact loads.

NOTE: Passing this closed-form analytical gate does NOT replace native 3D FEA
(e.g., CalculiX/Gmsh, ANSYS, Abaqus) or physical dummy static (2.5x BW) and
cyclic fatigue (>= 1M cycles, ISO 22675 / IEC 80601-2-78) bench testing before
any human wear.
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Any, Dict, List


MATERIALS: Dict[str, Dict[str, float]] = {
    "Al_7075_T651": {"Sy": 503.0, "tau_y": 290.0, "Sf_1e7": 159.0, "E": 71700.0},
    "Ti_6Al_4V": {"Sy": 880.0, "tau_y": 508.0, "Sf_1e7": 450.0, "E": 113800.0},
    "17_4PH_H900": {"Sy": 1170.0, "tau_y": 675.0, "Sf_1e7": 550.0, "E": 196000.0},
    "CFRP_T700_QI": {"Sy": 350.0, "tau_y": 120.0, "Sf_1e7": 220.0, "E": 60000.0},
}

FORBIDDEN_3DP_LOAD_MATERIALS = {
    "pla",
    "petg",
    "abs",
    "asa",
    "tpu",
    "resin",
    "sla_resin",
    "pa12_fdm",
    "pa12_sls_unreinforced",
    "nylon_fdm",
}

FORBIDDEN_TOKENS = ("pla", "petg", "abs", "resin", "fdm", "unreinforced", "tpu")


def _rect_I(b: float, h: float) -> float:
    return b * (h ** 3) / 12.0


def _stadium_section(w: float, h: float, wall: float = 0.0) -> tuple[float, float, float]:
    """Return (Area, I_major_bending_W, I_minor_bending_H) for hollow/solid stadium."""

    def _solid(ow: float, oh: float) -> tuple[float, float, float]:
        r = oh / 2.0
        straight = max(0.0, ow - oh)
        i_rect_w = oh * (straight ** 3) / 12.0
        a_semi = 0.5 * math.pi * (r ** 2)
        i_semi_c = (math.pi / 8.0 - 8.0 / (9.0 * math.pi)) * (r ** 4)
        d_c = straight / 2.0 + 4.0 * r / (3.0 * math.pi)
        i_w = i_rect_w + 2.0 * (i_semi_c + a_semi * (d_c ** 2))
        i_h = straight * (oh ** 3) / 12.0 + math.pi * (r ** 4) / 4.0
        area = straight * oh + math.pi * (r ** 2)
        return area, i_w, i_h

    ao, iwo, iho = _solid(w, h)
    if wall > 0.0:
        iw_inner = w - 2.0 * wall
        ih_inner = h - 2.0 * wall
        if iw_inner <= 0.0 or ih_inner <= 0.0:
            raise ValueError(f"Wall {wall} mm exceeds stadium dimensions {w}x{h} mm")
        ai, iwi, ihi = _solid(iw_inner, ih_inner)
        return ao - ai, iwo - iwi, iho - ihi
    return ao, iwo, iho


def _rect_torsion_c1(b: float, t: float) -> float:
    """Roark Table 10.7 rectangular torsion constant c1 = alpha for b >= t."""
    long_s, short_s = max(b, t), min(b, t)
    ratio = long_s / short_s
    return 1.0 / (3.0 + 1.8 / ratio)


def check_load_bearing_materials(part_materials: Dict[str, str]) -> Dict[str, Any]:
    """HARD-REJECT 3D-printed thermoplastics/resins in primary load-bearing paths."""
    rejected: List[Dict[str, str]] = []
    for part, raw_mat in part_materials.items():
        norm = raw_mat.strip().lower().replace("-", "_").replace(" ", "_")
        bad = norm in FORBIDDEN_3DP_LOAD_MATERIALS
        if not bad:
            bad = any(tok in norm for tok in FORBIDDEN_TOKENS)
        if bad:
            rejected.append({
                "part": part,
                "material": raw_mat,
                "reason": "3D-printed thermoplastic/resin prohibited in primary load-bearing wearable paths (delamination/creep/brittle fracture risk).",
            })
    return {
        "gate": "no_3dp_thermoplastic_load_bearing",
        "checked_parts": len(part_materials),
        "rejected": rejected,
        "passed": len(rejected) == 0,
    }


def audit_afo_lyoke_and_bolts(
    saddle_w_mm: float,
    saddle_t_mm: float,
    mast_w_mm: float,
    mast_t_mm: float,
    clevis_net_w_mm: float,
    clevis_t_mm: float,
    bolt_spacing_mm: float,
    bolt_stress_area_mm2: float,
    material: str = "Ti_6Al_4V",
    stumble_force_n: float = 2500.0,
    ankle_torque_nm: float = 100.0,
    offset_saddle_mm: float = 46.0,
    offset_clevis_mm: float = 53.0,
    bolt_tau_y_mpa: float = 635.0,
    min_sf_static: float = 2.5,
    min_bolt_spacing_mm: float = 24.0,
) -> Dict[str, Any]:
    """Audit cantilevered ankle L-yoke saddle, mast, slotted clevis & height-lock bolt pair."""
    mat = MATERIALS[material]
    m_saddle = stumble_force_n * offset_saddle_mm  # N*mm
    m_clevis = stumble_force_n * offset_clevis_mm  # N*mm
    m_ankle = ankle_torque_nm * 1000.0             # N*mm

    sig_saddle = (m_saddle * (saddle_t_mm / 2.0)) / _rect_I(saddle_w_mm, saddle_t_mm)
    sig_mast = (m_saddle * (mast_t_mm / 2.0)) / _rect_I(mast_w_mm, mast_t_mm)
    sig_clevis = (m_clevis * (clevis_t_mm / 2.0)) / _rect_I(clevis_net_w_mm, clevis_t_mm)
    f_bolt_shear = m_ankle / bolt_spacing_mm
    tau_bolt = f_bolt_shear / bolt_stress_area_mm2

    sf_saddle = mat["Sy"] / sig_saddle
    sf_mast = mat["Sy"] / sig_mast
    sf_clevis = mat["Sy"] / sig_clevis
    sf_bolt = bolt_tau_y_mpa / tau_bolt

    checks = {
        "saddle_static_ok": sf_saddle >= min_sf_static,
        "mast_static_ok": sf_mast >= min_sf_static,
        "clevis_static_ok": sf_clevis >= min_sf_static,
        "bolt_spacing_ok": bolt_spacing_mm >= min_bolt_spacing_mm,
        "bolt_shear_ok": sf_bolt >= min_sf_static,
    }
    return {
        "gate": "afo_lyoke_and_bolts",
        "material": material,
        "saddle_stress_mpa": round(sig_saddle, 1),
        "saddle_sf_static": round(sf_saddle, 2),
        "mast_stress_mpa": round(sig_mast, 1),
        "mast_sf_static": round(sf_mast, 2),
        "clevis_stress_mpa": round(sig_clevis, 1),
        "clevis_sf_static": round(sf_clevis, 2),
        "bolt_spacing_mm": round(bolt_spacing_mm, 1),
        "bolt_shear_stress_mpa": round(tau_bolt, 1),
        "bolt_sf_shear": round(sf_bolt, 2),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_telescoping_slider_fatigue(
    outer_w_mm: float,
    outer_h_mm: float,
    wall_mm: float,
    length_mm: float,
    material: str,
    peak_moment_nm: float,
    cyclic_moment_nm: float,
    stumble_force_n: float = 2500.0,
    hole_d_mm: float = 6.05,
    hole_kf: float = 2.2,
    net_section_factor: float = 0.80,
    pin_d_mm: float = 6.0,
    pin_tau_y_mpa: float = 675.0,
    buckling_k: float = 1.2,
    min_sf_static: float = 2.5,
    min_sf_fatigue: float = 1.5,
    min_sf_buckling: float = 3.0,
    min_sf_pin: float = 3.0,
) -> Dict[str, Any]:
    """Audit telescoping limb inner slider for static yield, 10^7 notched fatigue, buckling & pin."""
    mat = MATERIALS[material]
    _area, _iw, ih = _stadium_section(outer_w_mm, outer_h_mm, wall_mm)
    c_minor = outer_h_mm / 2.0

    sig_peak_net = ((peak_moment_nm * 1000.0) * c_minor / ih) / net_section_factor
    sig_cyc_net = ((cyclic_moment_nm * 1000.0) * c_minor / ih) / net_section_factor
    sig_cyc_notched = sig_cyc_net * hole_kf

    sf_static = mat["Sy"] / sig_peak_net
    sf_fatigue = mat["Sf_1e7"] / sig_cyc_notched

    p_cr = (math.pi ** 2) * mat["E"] * ih / ((buckling_k * length_mm) ** 2)
    sf_buckling = p_cr / stumble_force_n

    tau_pin = stumble_force_n / (2.0 * math.pi * ((pin_d_mm / 2.0) ** 2))
    sf_pin_shear = pin_tau_y_mpa / tau_pin

    sig_bear = stumble_force_n / (2.0 * wall_mm * pin_d_mm)
    sf_bearing = mat["Sy"] / sig_bear

    checks = {
        "static_bending_ok": sf_static >= min_sf_static,
        "fatigue_1e7_notched_ok": sf_fatigue >= min_sf_fatigue,
        "euler_buckling_ok": sf_buckling >= min_sf_buckling,
        "pin_double_shear_ok": sf_pin_shear >= min_sf_pin,
        "hole_bearing_ok": sf_bearing >= min_sf_pin,
    }
    return {
        "gate": "telescoping_slider_fatigue",
        "material": material,
        "peak_net_stress_mpa": round(sig_peak_net, 1),
        "sf_static": round(sf_static, 2),
        "cyclic_notched_stress_mpa": round(sig_cyc_notched, 1),
        "sf_fatigue_1e7": round(sf_fatigue, 2),
        "euler_pcr_kn": round(p_cr / 1000.0, 2),
        "sf_buckling": round(sf_buckling, 2),
        "pin_shear_mpa": round(tau_pin, 1),
        "sf_pin_shear": round(sf_pin_shear, 2),
        "bearing_stress_mpa": round(sig_bear, 1),
        "sf_bearing": round(sf_bearing, 2),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_pelvis_rail_and_arm(
    rail_c0_n: float,
    rail_spacing_mm: float,
    arm_h_mm: float,
    arm_t_mm: float,
    arm_material: str = "Al_7075_T651",
    stumble_moment_nm: float = 250.0,
    hip_pitch_torque_nm: float = 120.0,
    min_sf_static: float = 2.5,
    min_sf_fatigue: float = 1.5,
) -> Dict[str, Any]:
    """Audit pelvic dual linear rail C0 capacity & width-arm torsion static/fatigue."""
    mat = MATERIALS[arm_material]
    f_stumble_couple = (stumble_moment_nm * 1000.0) / rail_spacing_mm
    f_pitch_pullout = (hip_pitch_torque_nm * 1000.0) / rail_spacing_mm
    sf_rail_stumble = rail_c0_n / f_stumble_couple
    sf_rail_pitch = rail_c0_n / f_pitch_pullout

    c1 = _rect_torsion_c1(arm_h_mm, arm_t_mm)
    tau_arm = (hip_pitch_torque_nm * 1000.0) / (c1 * arm_h_mm * (arm_t_mm ** 2))
    sf_arm_static = mat["tau_y"] / tau_arm
    tau_fat_allow = 0.50 * mat["Sf_1e7"]
    sf_arm_fatigue = tau_fat_allow / tau_arm

    checks = {
        "rail_stumble_c0_ok": sf_rail_stumble >= min_sf_static,
        "rail_pitch_c0_ok": sf_rail_pitch >= min_sf_static,
        "arm_torsion_static_ok": sf_arm_static >= min_sf_static,
        "arm_torsion_fatigue_ok": sf_arm_fatigue >= min_sf_fatigue,
    }
    return {
        "gate": "pelvis_rail_and_arm",
        "arm_material": arm_material,
        "rail_stumble_force_n": round(f_stumble_couple, 0),
        "rail_sf_stumble": round(sf_rail_stumble, 2),
        "rail_pitch_pullout_n": round(f_pitch_pullout, 0),
        "rail_sf_pitch": round(sf_rail_pitch, 2),
        "arm_torsion_mpa": round(tau_arm, 1),
        "arm_sf_static": round(sf_arm_static, 2),
        "arm_sf_fatigue": round(sf_arm_fatigue, 2),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_lightweight_lateral_impact(
    bridge_w_mm: float,
    bridge_t_mm: float,
    slider_w_mm: float,
    slider_t_mm: float,
    material: str = "Al_7075_T651",
    assist_torque_nm: float = 18.0,
    lateral_bump_moment_nm: float = 33.0,
    has_real_abduction_hinge: bool = True,
    min_sf_bump: float = 2.5,
) -> Dict[str, Any]:
    """Audit lightweight daily-assist wearable bridge, slider lateral bump & real hinge."""
    mat = MATERIALS[material]
    sig_bridge_sag = ((assist_torque_nm * 1000.0) * (bridge_w_mm / 2.0)) / _rect_I(bridge_t_mm, bridge_w_mm)
    sig_bridge_bump = ((lateral_bump_moment_nm * 1000.0) * (bridge_t_mm / 2.0)) / _rect_I(bridge_w_mm, bridge_t_mm)
    _, iw_s, ih_s = _stadium_section(slider_w_mm, slider_t_mm, 0.0)
    sig_slider_sag = ((assist_torque_nm * 1000.0) * (slider_w_mm / 2.0)) / iw_s
    sig_slider_bump = ((lateral_bump_moment_nm * 1000.0) * (slider_t_mm / 2.0)) / ih_s

    sf_bridge_sag = mat["Sy"] / sig_bridge_sag
    sf_bridge_bump = mat["Sy"] / sig_bridge_bump
    sf_slider_sag = mat["Sy"] / sig_slider_sag
    sf_slider_bump = mat["Sy"] / sig_slider_bump

    checks = {
        "bridge_sag_ok": sf_bridge_sag >= min_sf_bump,
        "bridge_bump_ok": sf_bridge_bump >= min_sf_bump,
        "slider_sag_ok": sf_slider_sag >= min_sf_bump,
        "slider_bump_ok": sf_slider_bump >= min_sf_bump,
        "real_abduction_hinge_ok": bool(has_real_abduction_hinge),
    }
    return {
        "gate": "lightweight_lateral_impact_and_hinge",
        "material": material,
        "bridge_sag_mpa": round(sig_bridge_sag, 1),
        "bridge_sf_sag": round(sf_bridge_sag, 2),
        "bridge_bump_mpa": round(sig_bridge_bump, 1),
        "bridge_sf_bump": round(sf_bridge_bump, 2),
        "slider_sag_mpa": round(sig_slider_sag, 1),
        "slider_sf_sag": round(sf_slider_sag, 2),
        "slider_bump_mpa": round(sig_slider_bump, 1),
        "slider_sf_bump": round(sf_slider_bump, 2),
        "has_real_abduction_hinge": bool(has_real_abduction_hinge),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def audit_asymmetric_coronal_lean(
    thigh_outer_w_mm: float,
    thigh_outer_h_mm: float,
    thigh_wall_mm: float,
    shank_outer_w_mm: float,
    shank_outer_h_mm: float,
    shank_wall_mm: float,
    slider_material: str,
    detent_hole_axis: str,
    hip_crb_c0_kn: float,
    hip_crb_dp_mm: float,
    ankle_crb_c0_kn: float,
    ankle_crb_dp_mm: float,
    ankle_saddle_w_mm: float,
    ankle_saddle_t_mm: float,
    ankle_clevis_net_w_mm: float,
    ankle_clevis_t_mm: float,
    ankle_material: str = "Ti_6Al_4V",
    stumble_force_n: float = 2500.0,
    hip_coronal_collapse_nm: float = 400.0,
    thigh_coronal_collapse_nm: float = 300.0,
    thigh_coronal_cyclic_nm: float = 150.0,
    shank_coronal_collapse_nm: float = 250.0,
    shank_coronal_cyclic_nm: float = 120.0,
    ankle_inv_ev_nm: float = 212.5,
    is_weight_bearing: bool = True,
    patient_requires_unilateral_weight_support: bool = True,
    min_sf_static: float = 2.5,
    min_sf_fatigue: float = 1.5,
) -> Dict[str, Any]:
    """Audit 100% single-leg left/right leaning (coronal collapse, hole axis, CRB C0, ankle inv/ev)."""
    smat = MATERIALS[slider_material]
    amat = MATERIALS[ankle_material]
    hole_on_neutral_axis = detent_hole_axis.strip().upper() == "Y"

    _, iw_t, _ = _stadium_section(thigh_outer_w_mm, thigh_outer_h_mm, thigh_wall_mm)
    _, iw_s, _ = _stadium_section(shank_outer_w_mm, shank_outer_h_mm, shank_wall_mm)

    if hole_on_neutral_axis:
        net_t, kf_t = 1.0, 1.15
        net_s, kf_s = 1.0, 1.15
    else:
        net_t, kf_t = 0.65, 2.40
        net_s, kf_s = 0.60, 2.40

    sig_t_pk = ((thigh_coronal_collapse_nm * 1000.0) * (thigh_outer_w_mm / 2.0) / iw_t) / net_t
    sig_t_fat = ((thigh_coronal_cyclic_nm * 1000.0) * (thigh_outer_w_mm / 2.0) / iw_t) / net_t * kf_t
    sig_s_pk = ((shank_coronal_collapse_nm * 1000.0) * (shank_outer_w_mm / 2.0) / iw_s) / net_s
    sig_s_fat = ((shank_coronal_cyclic_nm * 1000.0) * (shank_outer_w_mm / 2.0) / iw_s) / net_s * kf_s

    sf_thigh_cor_pk = smat["Sy"] / sig_t_pk
    sf_thigh_cor_fat = smat["Sf_1e7"] / sig_t_fat
    sf_shank_cor_pk = smat["Sy"] / sig_s_pk
    sf_shank_cor_fat = smat["Sf_1e7"] / sig_s_fat

    p0_hip_kn = (stumble_force_n + 2.0 * (hip_coronal_collapse_nm * 1000.0) / hip_crb_dp_mm) / 1000.0
    p0_ank_kn = (stumble_force_n + 2.0 * (ankle_inv_ev_nm * 1000.0) / ankle_crb_dp_mm) / 1000.0
    sf_hip_crb = hip_crb_c0_kn / p0_hip_kn
    sf_ank_crb = ankle_crb_c0_kn / p0_ank_kn

    sig_sad_inv = ((ankle_inv_ev_nm * 1000.0) * (ankle_saddle_t_mm / 2.0)) / _rect_I(ankle_saddle_w_mm, ankle_saddle_t_mm)
    sig_clv_inv = ((ankle_inv_ev_nm * 1000.0) * (ankle_clevis_t_mm / 2.0)) / _rect_I(ankle_clevis_net_w_mm, ankle_clevis_t_mm)
    sf_sad_inv = amat["Sy"] / sig_sad_inv
    sf_clv_inv = amat["Sy"] / sig_clv_inv

    weight_support_ok = (not patient_requires_unilateral_weight_support) or bool(is_weight_bearing)

    checks = {
        "detent_hole_neutral_axis_ok": hole_on_neutral_axis,
        "thigh_coronal_static_ok": sf_thigh_cor_pk >= min_sf_static,
        "thigh_coronal_fatigue_ok": sf_thigh_cor_fat >= min_sf_fatigue,
        "shank_coronal_static_ok": sf_shank_cor_pk >= min_sf_static,
        "shank_coronal_fatigue_ok": sf_shank_cor_fat >= min_sf_fatigue,
        "hip_crb_c0_ok": sf_hip_crb >= min_sf_static,
        "ankle_crb_c0_ok": sf_ank_crb >= min_sf_static,
        "ankle_saddle_inv_ok": sf_sad_inv >= min_sf_static,
        "ankle_clevis_inv_ok": sf_clv_inv >= min_sf_static,
        "weight_bearing_indication_ok": weight_support_ok,
    }
    return {
        "gate": "asymmetric_coronal_lean",
        "detent_hole_axis": detent_hole_axis.upper(),
        "thigh_coronal_sf_static": round(sf_thigh_cor_pk, 2),
        "thigh_coronal_sf_fatigue": round(sf_thigh_cor_fat, 2),
        "shank_coronal_sf_static": round(sf_shank_cor_pk, 2),
        "shank_coronal_sf_fatigue": round(sf_shank_cor_fat, 2),
        "hip_crb_p0_kn": round(p0_hip_kn, 2),
        "hip_crb_sf_c0": round(sf_hip_crb, 2),
        "ankle_crb_p0_kn": round(p0_ank_kn, 2),
        "ankle_crb_sf_c0": round(sf_ank_crb, 2),
        "ankle_saddle_inv_sf": round(sf_sad_inv, 2),
        "ankle_clevis_inv_sf": round(sf_clv_inv, 2),
        "weight_bearing_indication_ok": weight_support_ok,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "passed": all(checks.values()),
    }


def run_demo() -> Dict[str, Any]:
    """Compare BEFORE (Rev 4.0/5.0 vulnerable) vs AFTER (Rev 6.0 reinforced) audits."""
    before = {
        "materials": check_load_bearing_materials({
            "FT_502A": "Ti_6Al_4V",
            "THG_305": "Al_7075_T651",
            "SHK_405": "Al_7075_T651",
            "PEL_102": "Al_7075_T651",
            "LW_111": "Al_7075_T651",
        }),
        "asm500_afo": audit_afo_lyoke_and_bolts(
            saddle_w_mm=34.0, saddle_t_mm=4.0,
            mast_w_mm=30.0, mast_t_mm=7.0,
            clevis_net_w_mm=21.8, clevis_t_mm=6.5,
            bolt_spacing_mm=12.0, bolt_stress_area_mm2=14.2,
            material="Ti_6Al_4V",
        ),
        "asm300_thigh_slider": audit_telescoping_slider_fatigue(
            outer_w_mm=29.2, outer_h_mm=21.2, wall_mm=3.2, length_mm=350.0,
            material="Al_7075_T651", peak_moment_nm=120.0, cyclic_moment_nm=80.0,
        ),
        "asm400_shank_slider": audit_telescoping_slider_fatigue(
            outer_w_mm=25.4, outer_h_mm=18.4, wall_mm=2.8, length_mm=350.0,
            material="Al_7075_T651", peak_moment_nm=100.0, cyclic_moment_nm=65.0,
            net_section_factor=0.78,
        ),
        "asm100_pelvis": audit_pelvis_rail_and_arm(
            rail_c0_n=3920.0, rail_spacing_mm=96.0,
            arm_h_mm=52.0, arm_t_mm=11.0, arm_material="Al_7075_T651",
        ),
        "gaitlite_w1": audit_lightweight_lateral_impact(
            bridge_w_mm=16.0, bridge_t_mm=6.0,
            slider_w_mm=19.0, slider_t_mm=6.0,
            material="Al_7075_T651", has_real_abduction_hinge=False,
        ),
        "asymmetric_coronal": audit_asymmetric_coronal_lean(
            thigh_outer_w_mm=29.2, thigh_outer_h_mm=21.2, thigh_wall_mm=3.5,
            shank_outer_w_mm=25.4, shank_outer_h_mm=18.4, shank_wall_mm=3.5,
            slider_material="Ti_6Al_4V", detent_hole_axis="X",
            hip_crb_c0_kn=24.3, hip_crb_dp_mm=75.0,
            ankle_crb_c0_kn=11.5, ankle_crb_dp_mm=45.0,
            ankle_saddle_w_mm=38.0, ankle_saddle_t_mm=8.5,
            ankle_clevis_net_w_mm=29.4, ankle_clevis_t_mm=10.5,
        ),
    }
    after = {
        "materials": check_load_bearing_materials({
            "FT_502A": "Ti_6Al_4V",
            "FT_502B": "Ti_6Al_4V",
            "THG_305": "Ti_6Al_4V",
            "SHK_405": "Ti_6Al_4V",
            "PEL_102": "Al_7075_T651",
            "LW_111": "Al_7075_T651",
            "LW_306": "Al_7075_T651",
        }),
        "asm500_afo": audit_afo_lyoke_and_bolts(
            saddle_w_mm=38.0, saddle_t_mm=8.5,
            mast_w_mm=34.0, mast_t_mm=12.0,
            clevis_net_w_mm=29.4, clevis_t_mm=10.5,
            bolt_spacing_mm=28.0, bolt_stress_area_mm2=20.1,
            material="Ti_6Al_4V",
        ),
        "asm300_thigh_slider": audit_telescoping_slider_fatigue(
            outer_w_mm=29.2, outer_h_mm=21.2, wall_mm=3.5, length_mm=350.0,
            material="Ti_6Al_4V", peak_moment_nm=120.0, cyclic_moment_nm=80.0,
        ),
        "asm400_shank_slider": audit_telescoping_slider_fatigue(
            outer_w_mm=25.4, outer_h_mm=18.4, wall_mm=3.5, length_mm=350.0,
            material="Ti_6Al_4V", peak_moment_nm=100.0, cyclic_moment_nm=65.0,
            net_section_factor=0.78,
        ),
        "asm100_pelvis": audit_pelvis_rail_and_arm(
            rail_c0_n=25300.0, rail_spacing_mm=96.0,
            arm_h_mm=56.0, arm_t_mm=16.0, arm_material="Al_7075_T651",
        ),
        "gaitlite_w1": audit_lightweight_lateral_impact(
            bridge_w_mm=22.0, bridge_t_mm=9.5,
            slider_w_mm=19.0, slider_t_mm=9.0,
            material="Al_7075_T651", has_real_abduction_hinge=True,
        ),
        "asymmetric_coronal": audit_asymmetric_coronal_lean(
            thigh_outer_w_mm=29.2, thigh_outer_h_mm=21.2, thigh_wall_mm=3.5,
            shank_outer_w_mm=25.4, shank_outer_h_mm=18.4, shank_wall_mm=3.5,
            slider_material="Ti_6Al_4V", detent_hole_axis="Y",
            hip_crb_c0_kn=42.1, hip_crb_dp_mm=96.0,
            ankle_crb_c0_kn=24.3, ankle_crb_dp_mm=75.0,
            ankle_saddle_w_mm=40.0, ankle_saddle_t_mm=11.0,
            ankle_clevis_net_w_mm=31.4, ankle_clevis_t_mm=12.5,
        ),
    }
    return {
        "analysis_mode": "CLOSED_FORM_ANALYTICAL_AND_NOTCHED_FATIGUE",
        "fea_3d_status": "PENDING_NATIVE_CALCULIX_GMSH_BINARY",
        "pre_human_wear_gate": "REQUIRES_3D_FEA_AND_DUMMY_LOAD_TEST",
        "before_rev4": before,
        "before_all_ok": all(v["passed"] for v in before.values()),
        "after_rev5": after,
        "after_all_ok": all(v["passed"] for v in after.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Anti-fracture, 10^7-cycle notched fatigue & anti-3DP structural auditor"
    )
    parser.add_argument("--demo", action="store_true", help="Run Before (Rev 4.0) vs After (Rev 5.0) audit")
    parser.add_argument("--json-out", default="", help="Optional output path for JSON report")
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
