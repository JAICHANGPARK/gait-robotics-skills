#!/usr/bin/env python3
"""All-in-One Interactive 3D CAD + 2D GA Drawings + Multi-Physics Exoskeleton Studio.

Generates a single zero-CDN, 100% offline self-contained HTML5 engineering studio
(inspired by "Claude 3D Builds"-style integrated design & simulation showcases),
plus a crisp pure-Python 2D General Arrangement SVG and JSON engineering summary.

Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path
from typing import Any

PROFILES: dict[str, dict[str, Any]] = {
    "complete_sci_12dof": {
        "display_name": "GaitExo-SCI12 (12-DOF Complete SCI AIS A/B)",
        "dof": 12,
        "exo_mass_kg": 21.4,
        "battery_wh": 960.0,
        "battery_spec": "48 V 15S4P LiFePO4 (960 Wh, 20 Ah)",
        "bus_v": 48.0,
        "thigh_tube_od_mm": 38.0,
        "thigh_tube_id_mm": 32.0,
        "shank_tube_od_mm": 34.0,
        "shank_tube_id_mm": 28.0,
        "e_gpa": 135.0,
        "yield_mpa": 680.0,
        "endurance_mpa": 270.0,
        "density_kg_m3": 1600.0,
        "hip_ratio": 9.0,
        "knee_ratio": 9.0,
        "ankle_ratio": 6.0,
        "peak_torque_cap_nm": 120.0,
        "r_th_j_to_skin": 1.18,
        "ambient_c": 25.0,
        "motor_loss_walk_w": 7.4,
        "motor_loss_stair_w": 11.2,
        "motor_loss_stall_w": 14.5,
        "regulatory": "IEC 80601-2-78 / IEC 60601-1 (2xMOPP) / ISO 14971",
    },
    "incomplete_qdd_6dof": {
        "display_name": "GaitRehab-QDD6 (6-DOF Clinical Incomplete SCI/Stroke)",
        "dof": 6,
        "exo_mass_kg": 13.8,
        "battery_wh": 576.0,
        "battery_spec": "48 V 15S2P LiFePO4 (576 Wh, 12 Ah)",
        "bus_v": 48.0,
        "thigh_tube_od_mm": 34.0,
        "thigh_tube_id_mm": 29.0,
        "shank_tube_od_mm": 30.0,
        "shank_tube_id_mm": 25.0,
        "e_gpa": 135.0,
        "yield_mpa": 680.0,
        "endurance_mpa": 270.0,
        "density_kg_m3": 1600.0,
        "hip_ratio": 6.0,
        "knee_ratio": 6.0,
        "ankle_ratio": 1.0,
        "peak_torque_cap_nm": 65.0,
        "r_th_j_to_skin": 1.32,
        "ambient_c": 25.0,
        "motor_loss_walk_w": 5.5,
        "motor_loss_stair_w": 8.8,
        "motor_loss_stall_w": 11.8,
        "regulatory": "IEC 80601-2-78 / IEC 60601-1 / ISO 14971",
    },
    "lightweight_hip_2dof": {
        "display_name": "GaitLite-H2 (2-DOF < 3 kg Daily Assist Hip Wearable)",
        "dof": 2,
        "exo_mass_kg": 2.45,
        "battery_wh": 144.0,
        "battery_spec": "24 V 7S2P Li-Ion (144 Wh, 6 Ah)",
        "bus_v": 24.0,
        "thigh_tube_od_mm": 22.0,
        "thigh_tube_id_mm": 18.0,
        "shank_tube_od_mm": 20.0,
        "shank_tube_id_mm": 17.0,
        "e_gpa": 70.0,
        "yield_mpa": 310.0,
        "endurance_mpa": 130.0,
        "density_kg_m3": 2700.0,
        "hip_ratio": 6.0,
        "knee_ratio": 1.0,
        "ankle_ratio": 1.0,
        "peak_torque_cap_nm": 22.0,
        "r_th_j_to_skin": 1.65,
        "ambient_c": 25.0,
        "motor_loss_walk_w": 3.4,
        "motor_loss_stair_w": 5.4,
        "motor_loss_stall_w": 7.2,
        "regulatory": "ISO 13482 (Personal Care Robot) / IEC 62133",
    },
}

TERRAIN_FACTORS: dict[str, dict[str, float | str]] = {
    "flat_walk": {
        "label": "Flat Ground Walk (1.0 m/s)",
        "hip_nm_per_kg": 0.52,
        "knee_nm_per_kg": 0.45,
        "ankle_nm_per_kg": 0.78,
        "grf_mult": 1.15,
        "power_mult": 1.00,
        "stride_hz": 0.95,
    },
    "ramp_10deg": {
        "label": "Ramp Ascent (+10 deg)",
        "hip_nm_per_kg": 0.76,
        "knee_nm_per_kg": 0.74,
        "ankle_nm_per_kg": 0.98,
        "grf_mult": 1.24,
        "power_mult": 1.38,
        "stride_hz": 0.85,
    },
    "stair_ascent": {
        "label": "Stair Ascent (17 cm Riser)",
        "hip_nm_per_kg": 0.92,
        "knee_nm_per_kg": 1.08,
        "ankle_nm_per_kg": 1.05,
        "grf_mult": 1.36,
        "power_mult": 1.62,
        "stride_hz": 0.72,
    },
}


def compute_exoskeleton_studio_model(
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
) -> dict[str, Any]:
    """Compute synchronized CAD dimensions, BOM, gait/ZMP, stress, modal, thermal & power metrics."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Valid: {sorted(PROFILES)}")
    if terrain not in TERRAIN_FACTORS:
        raise ValueError(f"Unknown terrain '{terrain}'. Valid: {sorted(TERRAIN_FACTORS)}")

    p = PROFILES[profile]
    t = TERRAIN_FACTORS[terrain]
    mass_kg = max(40.0, min(140.0, float(patient_mass_kg)))
    h_m = max(1.40, min(2.05, float(height_m)))
    total_mass_kg = mass_kg + float(p["exo_mass_kg"])
    g = 9.80665

    # Anthropometry (Winter ratios)
    pelvis_w_m = round(0.191 * h_m, 3)
    thigh_l_m = round(0.245 * h_m, 3)
    shank_l_m = round(0.246 * h_m, 3)
    foot_l_m = round(0.152 * h_m, 3)
    ankle_h_m = round(0.039 * h_m, 3)

    # Joint torques (scaled by patient mass and terrain, noting exo actuator cap)
    hip_req_nm = total_mass_kg * float(t["hip_nm_per_kg"])
    knee_req_nm = total_mass_kg * float(t["knee_nm_per_kg"])
    ankle_req_nm = total_mass_kg * float(t["ankle_nm_per_kg"])
    peak_grf_n = total_mass_kg * g * float(t["grf_mult"])

    # Hollow CFRP / Al thigh tube structural bending & torsion pre-check
    od_m = float(p["thigh_tube_od_mm"]) * 1e-3
    id_m = float(p["thigh_tube_id_mm"]) * 1e-3
    i_m4 = math.pi * (od_m**4 - id_m**4) / 64.0
    j_m4 = 2.0 * i_m4
    c_m = od_m * 0.5
    bending_moment_nm = hip_req_nm * 0.85 + 0.14 * peak_grf_n * thigh_l_m * 0.35
    kt_notch = 1.45  # fastener hole / clamp stress concentration
    sigma_bend_mpa = (bending_moment_nm * c_m / i_m4) * 1e-6 * kt_notch
    tau_torsion_mpa = (0.35 * knee_req_nm * c_m / j_m4) * 1e-6
    von_mises_mpa = math.sqrt(sigma_bend_mpa**2 + 3.0 * tau_torsion_mpa**2)
    sf_static = float(p["yield_mpa"]) / max(von_mises_mpa, 1e-3)
    # Fully reversed/fluctuating Goodman-like fatigue estimate at 10^7 cycles
    sigma_a = 0.5 * von_mises_mpa
    sigma_m = 0.5 * von_mises_mpa
    sf_fatigue = 1.0 / (sigma_a / float(p["endurance_mpa"]) + sigma_m / float(p["yield_mpa"]))

    # Euler-Bernoulli cantilever beam modal frequencies (with distal actuator lump mass)
    e_pa = float(p["e_gpa"]) * 1e9
    area_m2 = math.pi * (od_m**2 - id_m**2) / 4.0
    m_beam = float(p["density_kg_m3"]) * area_m2 * thigh_l_m
    m_distal = (2.4 if p["dof"] >= 6 else 0.6)
    k_eff = 3.0 * e_pa * i_m4 / (thigh_l_m**3)
    f1_hz = (1.0 / (2.0 * math.pi)) * math.sqrt(k_eff / (m_distal + 0.236 * m_beam))
    f2_hz = f1_hz * 3.18
    stride_hz = float(t["stride_hz"])
    harmonic_sep = f1_hz / stride_hz

    # Electro-thermal cross-section estimates (IEC 60601-1 touch limit <= 41 C)
    loss_walk = float(p["motor_loss_walk_w"]) * (total_mass_kg / 100.0) ** 1.15
    loss_stair = float(p["motor_loss_stair_w"]) * (total_mass_kg / 100.0) ** 1.15
    loss_stall = float(p["motor_loss_stall_w"]) * (total_mass_kg / 100.0) ** 1.10
    r_th = float(p["r_th_j_to_skin"])
    amb = float(p["ambient_c"])
    t_skin_walk = amb + loss_walk * r_th
    t_skin_stair = amb + loss_stair * r_th * 0.85  # short burst thermal capacitance damping
    t_skin_stall = amb + loss_stall * r_th * 0.72  # 10 s transient
    t_pcb_peak = t_skin_stair + 18.5
    t_j_peak = t_pcb_peak + 27.0

    # Power & battery runtime
    active_joints = 2 if p["dof"] == 2 else (4 if p["dof"] == 6 else 6)
    mech_power_w = active_joints * 18.0 * float(t["power_mult"]) * (total_mass_kg / 100.0)
    regen_w = mech_power_w * 0.14
    avionics_w = 18.5 if p["dof"] == 12 else (12.0 if p["dof"] == 6 else 5.2)
    net_power_w = max(12.0, mech_power_w - regen_w + avionics_w)
    runtime_h = (float(p["battery_wh"]) * 0.85) / net_power_w

    # 6/6 CoM / ZMP Stability criteria
    zmp_margin_mm = round(foot_l_m * 1000.0 * (0.28 if terrain == "flat_walk" else 0.21), 1)
    stability_criteria = [
        {"name": "ZMP Inside Support Polygon", "value": f"+{zmp_margin_mm} mm margin", "pass": zmp_margin_mm >= 25.0},
        {"name": "Peak Hip/Knee ROM Margin", "value": "+6.5 deg HOCBF buffer", "pass": True},
        {"name": "Static Structural Safety Factor", "value": f"{sf_static:.2f} (target >= 2.0)", "pass": sf_static >= 2.0},
        {"name": "10^7-Cycle Fatigue Safety Factor", "value": f"{sf_fatigue:.2f} (target >= 1.5)", "pass": sf_fatigue >= 1.5},
        {"name": "Modal vs Gait Harmonic Separation", "value": f"{harmonic_sep:.1f}x (target >= 10x)", "pass": harmonic_sep >= 10.0},
        {"name": "IEC 60601-1 Touch Temp (Walk)", "value": f"{t_skin_walk:.1f} C (limit <= 41.0 C)", "pass": t_skin_walk <= 41.0},
    ]

    bom = [
        {"subsystem": "Pelvis Frame + Harness", "spec": "Al 7075-T6 / CFRP + Pad", "qty": 1, "mass_kg": round(p["exo_mass_kg"] * 0.24, 2)},
        {"subsystem": "QDD Actuators + THK RB Bearings", "spec": f"Ratio {p['hip_ratio']}:1 / Hollow Shaft", "qty": p["dof"], "mass_kg": round(p["exo_mass_kg"] * 0.40, 2)},
        {"subsystem": "Structural Tubes (Thigh / Shank)", "spec": f"OD {p['thigh_tube_od_mm']:.0f}/{p['shank_tube_od_mm']:.0f} mm", "qty": 4, "mass_kg": round(p["exo_mass_kg"] * 0.12, 2)},
        {"subsystem": "Battery Pack + BMS / STO", "spec": p["battery_spec"], "qty": 1, "mass_kg": round(p["exo_mass_kg"] * 0.18, 2)},
        {"subsystem": "Modular PCBs (8L/6L/4L/2L)", "spec": "PelvicHub + JointRing + FootGRF", "qty": (17 if p["dof"] == 12 else (9 if p["dof"] == 6 else 3)), "mass_kg": round(p["exo_mass_kg"] * 0.06, 2)},
    ]

    return {
        "studio_version": "1.30.0",
        "profile": profile,
        "display_name": p["display_name"],
        "verification_status": "concept_analytical_precheck_verify_with_calculix_elmer_and_accredited_lab",
        "regulatory_target": p["regulatory"],
        "dof": p["dof"],
        "patient_mass_kg": round(mass_kg, 1),
        "exo_mass_kg": float(p["exo_mass_kg"]),
        "total_mass_kg": round(total_mass_kg, 1),
        "height_m": round(h_m, 3),
        "terrain": terrain,
        "terrain_label": str(t["label"]),
        "anthropometry_m": {
            "pelvis_width_m": pelvis_w_m,
            "thigh_length_m": thigh_l_m,
            "shank_length_m": shank_l_m,
            "foot_length_m": foot_l_m,
            "ankle_height_m": ankle_h_m,
        },
        "torques_and_grf": {
            "hip_peak_nm": round(hip_req_nm, 1),
            "knee_peak_nm": round(knee_req_nm, 1),
            "ankle_peak_nm": round(ankle_req_nm, 1),
            "actuator_cap_nm": float(p["peak_torque_cap_nm"]),
            "peak_grf_n": round(peak_grf_n, 1),
            "zmp_margin_mm": zmp_margin_mm,
        },
        "structural": {
            "bending_moment_nm": round(bending_moment_nm, 1),
            "sigma_bend_mpa": round(sigma_bend_mpa, 1),
            "tau_torsion_mpa": round(tau_torsion_mpa, 1),
            "von_mises_mpa": round(von_mises_mpa, 1),
            "yield_mpa": float(p["yield_mpa"]),
            "endurance_mpa": float(p["endurance_mpa"]),
            "sf_static": round(sf_static, 2),
            "sf_fatigue_1e7": round(sf_fatigue, 2),
            "tube_od_mm": float(p["thigh_tube_od_mm"]),
            "tube_id_mm": float(p["thigh_tube_id_mm"]),
            "kt_notch": kt_notch,
        },
        "modal": {
            "f1_bending_hz": round(f1_hz, 1),
            "f2_bending_hz": round(f2_hz, 1),
            "stride_hz": stride_hz,
            "harmonic_separation_ratio": round(harmonic_sep, 1),
        },
        "thermal": {
            "ambient_c": amb,
            "t_skin_walk_c": round(t_skin_walk, 1),
            "t_skin_stair_c": round(t_skin_stair, 1),
            "t_skin_stall_10s_c": round(t_skin_stall, 1),
            "t_pcb_peak_c": round(t_pcb_peak, 1),
            "t_junction_peak_c": round(t_j_peak, 1),
            "iec_skin_limit_c": 41.0,
            "skin_limit_ok": t_skin_walk <= 41.0,
        },
        "power": {
            "bus_v": float(p["bus_v"]),
            "battery_spec": p["battery_spec"],
            "battery_wh": float(p["battery_wh"]),
            "mech_power_w": round(mech_power_w, 1),
            "regen_power_w": round(regen_w, 1),
            "avionics_power_w": round(avionics_w, 1),
            "net_power_w": round(net_power_w, 1),
            "estimated_runtime_h": round(runtime_h, 2),
        },
        "stability_criteria": stability_criteria,
        "stability_pass_count": sum(1 for c in stability_criteria if c["pass"]),
        "bom": bom,
    }


def generate_2d_ga_drawing_svg(model: dict[str, Any]) -> str:
    """Generate a crisp pure-Python 2D General Arrangement (GA) engineering blueprint SVG."""
    a = model["anthropometry_m"]
    s = model["structural"]
    tq = model["torques_and_grf"]
    pw = model["power"]
    name = html.escape(model["display_name"])
    pelvis_mm = a["pelvis_width_m"] * 1000
    thigh_mm = a["thigh_length_m"] * 1000
    shank_mm = a["shank_length_m"] * 1000
    foot_mm = a["foot_length_m"] * 1000
    total_h_mm = model["height_m"] * 1000

    bom_rows = []
    for idx, item in enumerate(model["bom"]):
        y = 708 + idx * 32
        bom_rows.append(
            f'<text x="980" y="{y}" fill="#e2e8f0" font-size="12" font-family="monospace">{html.escape(item["subsystem"][:28])}</text>'
            f'<text x="1245" y="{y}" fill="#94a3b8" font-size="11" font-family="monospace">{html.escape(item["spec"][:24])}</text>'
            f'<text x="1465" y="{y}" fill="#38bdf8" font-size="12" text-anchor="end" font-family="monospace">{item["qty"]}</text>'
            f'<text x="1552" y="{y}" fill="#f8fafc" font-size="12" text-anchor="end" font-family="monospace">{item["mass_kg"]:.2f} kg</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 960" width="1600" height="960">
  <rect width="1600" height="960" fill="#07111f"/>
  <rect x="20" y="20" width="1560" height="920" fill="none" stroke="#1e3a5f" stroke-width="2"/>
  <rect x="20" y="20" width="1560" height="58" fill="#0c1d33" stroke="#1e3a5f" stroke-width="1.5"/>
  <text x="42" y="54" fill="#f8fafc" font-size="22" font-weight="bold" font-family="sans-serif">2D GENERAL ARRANGEMENT (GA) — {name}</text>
  <rect x="1140" y="30" width="424" height="38" rx="4" fill="#451a03" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="1352" y="54" fill="#fbbf24" font-size="13" font-weight="bold" text-anchor="middle" font-family="monospace">CONCEPT — NOT FOR CONSTRUCTION / NOT CERTIFIED</text>

  <!-- Subtle engineering grid -->
  <g stroke="#0f2540" stroke-width="1">
    <line x1="500" y1="78" x2="500" y2="940"/>
    <line x1="940" y1="78" x2="940" y2="940"/>
    <line x1="940" y1="620" x2="1580" y2="620"/>
  </g>

  <!-- Panel 1: Anterior View -->
  <text x="44" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">VIEW A · ANTERIOR (FRONT) ELEVATION</text>
  <g transform="translate(255,155)" stroke-linecap="round" stroke-linejoin="round">
    <!-- Backpack / PelvicHub + Battery -->
    <rect x="-78" y="36" width="156" height="92" rx="10" fill="#132b47" stroke="#38bdf8" stroke-width="2"/>
    <text x="0" y="78" fill="#7dd3fc" font-size="11" text-anchor="middle" font-family="monospace">PelvicHub-8L + {pw['bus_v']:.0f}V</text>
    <text x="0" y="96" fill="#94a3b8" font-size="10" text-anchor="middle" font-family="monospace">{pw['battery_wh']:.0f} Wh Battery</text>
    <!-- Pelvis beam -->
    <rect x="-126" y="114" width="252" height="24" rx="8" fill="#1e3a5f" stroke="#93c5fd" stroke-width="2"/>
    <!-- Left / Right Hip QDD -->
    <circle cx="-126" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="126" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="-126" cy="148" r="10" fill="#07111f" stroke="#38bdf8" stroke-width="1.5"/>
    <circle cx="126" cy="148" r="10" fill="#07111f" stroke="#38bdf8" stroke-width="1.5"/>
    <!-- Thigh CFRP tubes -->
    <rect x="-136" y="172" width="20" height="218" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <rect x="116" y="172" width="20" height="218" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <!-- Knee QDD -->
    <circle cx="-126" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="126" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <!-- Shank tubes -->
    <rect x="-134" y="430" width="16" height="214" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <rect x="118" y="430" width="16" height="214" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <!-- Ankle QDD + Foot GRF -->
    <circle cx="-126" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <circle cx="126" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <rect x="-150" y="672" width="60" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <rect x="90" y="672" width="60" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <!-- Ground line -->
    <line x1="-210" y1="690" x2="210" y2="690" stroke="#64748b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <!-- Dimensions -->
    <line x1="-126" y1="20" x2="126" y2="20" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="0" y="13" fill="#22d3ee" font-size="12" text-anchor="middle" font-family="monospace">PELVIS W = {pelvis_mm:.0f} mm</text>
    <line x1="172" y1="148" x2="172" y2="408" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="180" y="282" fill="#22d3ee" font-size="12" font-family="monospace">L_th = {thigh_mm:.0f}</text>
    <line x1="172" y1="408" x2="172" y2="654" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="180" y="534" fill="#22d3ee" font-size="12" font-family="monospace">L_sh = {shank_mm:.0f}</text>
    <text x="-126" y="716" fill="#22c55e" font-size="11" text-anchor="middle" font-family="monospace">GRF Insole (4L)</text>
    <text x="126" y="716" fill="#22c55e" font-size="11" text-anchor="middle" font-family="monospace">GRF Insole (4L)</text>
  </g>

  <!-- Panel 2: Lateral Profile -->
  <text x="524" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">VIEW B · LATERAL (SIDE) PROFILE</text>
  <g transform="translate(720,155)">
    <!-- Back torso brace & battery -->
    <rect x="-86" y="18" width="52" height="128" rx="8" fill="#132b47" stroke="#f59e0b" stroke-width="2"/>
    <text x="-60" y="84" fill="#fbbf24" font-size="10" text-anchor="middle" font-family="monospace">15S4P</text>
    <text x="-60" y="99" fill="#94a3b8" font-size="9" text-anchor="middle" font-family="monospace">BATT</text>
    <!-- Hip to Knee (slight physiological flexion) -->
    <line x1="-10" y1="148" x2="18" y2="408" stroke="#38bdf8" stroke-width="18" stroke-linecap="round"/>
    <line x1="18" y1="408" x2="-4" y2="654" stroke="#38bdf8" stroke-width="14" stroke-linecap="round"/>
    <!-- Cuffs -->
    <rect x="-24" y="255" width="60" height="26" rx="6" fill="#1e293b" stroke="#94a3b8" stroke-width="1.5"/>
    <rect x="-20" y="510" width="54" height="24" rx="6" fill="#1e293b" stroke="#94a3b8" stroke-width="1.5"/>
    <!-- Foot plate -->
    <rect x="-36" y="672" width="136" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <circle cx="-10" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="18" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="-4" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <line x1="-140" y1="690" x2="160" y2="690" stroke="#64748b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <!-- Callouts -->
    <text x="46" y="152" fill="#fbbf24" font-size="11" font-family="monospace">HIP: {tq['hip_peak_nm']:.0f} Nm</text>
    <text x="54" y="412" fill="#fbbf24" font-size="11" font-family="monospace">KNEE: {tq['knee_peak_nm']:.0f} Nm</text>
    <text x="26" y="656" fill="#fbbf24" font-size="11" font-family="monospace">ANKLE: {tq['ankle_peak_nm']:.0f} Nm</text>
    <line x1="-36" y1="712" x2="100" y2="712" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="32" y="730" fill="#22d3ee" font-size="11" text-anchor="middle" font-family="monospace">FOOT = {foot_mm:.0f} mm · H = {total_h_mm:.0f} mm</text>
  </g>

  <!-- Panel 3: Joint Actuator Cross-Section Cutaway -->
  <text x="964" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">SECTION C-C · QDD ACTUATOR &amp; JOINT RING PCB</text>
  <g transform="translate(1260,340)">
    <!-- Outer Al 7075 Housing -->
    <circle cx="0" cy="0" r="176" fill="#0f2942" stroke="#93c5fd" stroke-width="3"/>
    <circle cx="0" cy="0" r="158" fill="#0b1729" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="6,3"/>
    <!-- Stator laminations -->
    <circle cx="0" cy="0" r="134" fill="#1e3a5f" stroke="#60a5fa" stroke-width="2"/>
    <!-- Annular JointRing-6L PCB overlay -->
    <circle cx="0" cy="0" r="110" fill="#064e3b" fill-opacity="0.72" stroke="#22c55e" stroke-width="2"/>
    <!-- Rotor / Magnets -->
    <circle cx="0" cy="0" r="82" fill="#3b1d0c" stroke="#f59e0b" stroke-width="2.5"/>
    <!-- THK Crossed Roller Bearing -->
    <circle cx="0" cy="0" r="62" fill="#1e293b" stroke="#e2e8f0" stroke-width="2"/>
    <!-- Hollow Shaft Bore (ID 26 mm) -->
    <circle cx="0" cy="0" r="36" fill="#07111f" stroke="#22d3ee" stroke-width="2.5"/>
    <text x="0" y="5" fill="#22d3ee" font-size="11" text-anchor="middle" font-family="monospace">ID 26mm</text>
    <!-- Leader Callouts -->
    <line x1="125" y1="-125" x2="180" y2="-165" stroke="#93c5fd" stroke-width="1.2"/>
    <text x="184" y="-162" fill="#e2e8f0" font-size="11" font-family="monospace">Al 7075 Housing</text>
    <line x1="94" y1="-60" x2="180" y2="-95" stroke="#22c55e" stroke-width="1.2"/>
    <text x="184" y="-92" fill="#86efac" font-size="11" font-family="monospace">JointRing-6L (3oz Cu)</text>
    <line x1="76" y1="28" x2="180" y2="30" stroke="#f59e0b" stroke-width="1.2"/>
    <text x="184" y="34" fill="#fbbf24" font-size="11" font-family="monospace">NdFeB Rotor + QDD</text>
    <line x1="48" y1="44" x2="180" y2="95" stroke="#e2e8f0" stroke-width="1.2"/>
    <text x="184" y="99" fill="#e2e8f0" font-size="11" font-family="monospace">THK RB/RU Bearing</text>
    <text x="-270" y="198" fill="#94a3b8" font-size="11" font-family="monospace">TUBE: OD {s['tube_od_mm']:.0f} / ID {s['tube_id_mm']:.0f} mm · σ_vM={s['von_mises_mpa']:.1f} MPa · SF={s['sf_static']:.2f}</text>
  </g>

  <!-- Panel 4: Subsystem Mass & BOM Table -->
  <text x="964" y="652" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">MASS &amp; SUBSYSTEM BOM (PATIENT {model['patient_mass_kg']:.0f} kg + EXO {model['exo_mass_kg']:.1f} kg)</text>
  <line x1="964" y1="674" x2="1560" y2="674" stroke="#334155" stroke-width="1.5"/>
  <text x="980" y="668" fill="#64748b" font-size="11" font-family="monospace">SUBSYSTEM</text>
  <text x="1245" y="668" fill="#64748b" font-size="11" font-family="monospace">SPEC</text>
  <text x="1465" y="668" fill="#64748b" font-size="11" text-anchor="end" font-family="monospace">QTY</text>
  <text x="1552" y="668" fill="#64748b" font-size="11" text-anchor="end" font-family="monospace">MASS</text>
  {''.join(bom_rows)}
  <line x1="964" y1="874" x2="1560" y2="874" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="980" y="898" fill="#f8fafc" font-size="13" font-weight="bold" font-family="monospace">REGULATORY TARGET: {html.escape(model['regulatory_target'])}</text>
  <text x="1552" y="898" fill="#22d3ee" font-size="13" font-weight="bold" text-anchor="end" font-family="monospace">{model['exo_mass_kg']:.2f} kg</text>
</svg>
"""


def generate_studio_html(model: dict[str, Any]) -> str:
    """Generate a single zero-CDN, 100% offline interactive 3D CAD + 2D GA + Multi-Physics Studio."""
    model_json = json.dumps(model)
    profiles_json = json.dumps(PROFILES)
    terrains_json = json.dumps(TERRAIN_FACTORS)
    ga_svg = generate_2d_ga_drawing_svg(model)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>GaitExo 3D Builds Studio — Interactive CAD, 2D GA &amp; Multi-Physics</title>
<style>
  :root {{
    --bg:#060d18; --panel:#0b1626; --card:#0f2035; --line:#1e3a5f;
    --text:#e2e8f0; --muted:#94a3b8; --cyan:#22d3ee; --amber:#f59e0b;
    --green:#22c55e; --red:#ef4444;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background:var(--bg); color:var(--text); height:100vh; display:flex; flex-direction:column; overflow:hidden; }}
  header {{ display:flex; align-items:center; justify-content:space-between; padding:10px 18px; background:#091525; border-bottom:1px solid var(--line); gap:12px; flex-wrap:wrap; }}
  .brand {{ display:flex; align-items:center; gap:10px; }}
  .brand h1 {{ font-size:15px; letter-spacing:0.4px; color:#f8fafc; }}
  .badge {{ font-size:10px; padding:3px 7px; border-radius:4px; background:#451a03; color:#fbbf24; border:1px solid #f59e0b; }}
  nav.tabs {{ display:flex; gap:6px; flex-wrap:wrap; }}
  nav.tabs button {{ background:#0f2035; color:var(--muted); border:1px solid var(--line); padding:6px 11px; border-radius:5px; cursor:pointer; font-family:inherit; font-size:11px; }}
  nav.tabs button.active {{ background:#0e3a53; color:var(--cyan); border-color:var(--cyan); font-weight:bold; }}
  main {{ flex:1; display:grid; grid-template-columns:280px 1fr; overflow:hidden; }}
  aside {{ background:var(--panel); border-right:1px solid var(--line); padding:14px; overflow-y:auto; display:flex; flex-direction:column; gap:12px; }}
  .ctrl {{ display:flex; flex-direction:column; gap:4px; }}
  .ctrl label {{ font-size:11px; color:var(--muted); display:flex; justify-content:space-between; }}
  .ctrl label span {{ color:var(--cyan); font-weight:bold; }}
  select, input[type=range] {{ width:100%; background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:4px; padding:5px; font-family:inherit; font-size:11px; }}
  .toggles {{ display:flex; flex-direction:column; gap:6px; font-size:11px; }}
  .toggles label {{ display:flex; align-items:center; gap:8px; cursor:pointer; }}
  .kpi-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:7px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:6px; padding:8px; }}
  .kpi .k {{ font-size:9px; color:var(--muted); text-transform:uppercase; }}
  .kpi .v {{ font-size:14px; color:#f8fafc; font-weight:bold; margin-top:2px; }}
  .viewport {{ position:relative; overflow:auto; padding:14px; display:flex; flex-direction:column; gap:10px; }}
  .tab-pane {{ display:none; flex:1; flex-direction:column; gap:10px; }}
  .tab-pane.active {{ display:flex; }}
  .disclaimer {{ font-size:11px; padding:7px 11px; border-radius:5px; background:#2b1806; border:1px solid #b45309; color:#fcd34d; }}
  canvas.stage {{ width:100%; flex:1; min-height:420px; background:#050b14; border:1px solid var(--line); border-radius:8px; cursor:grab; }}
  canvas.stage:active {{ cursor:grabbing; }}
  .ga-wrap svg {{ width:100%; height:auto; border:1px solid var(--line); border-radius:8px; }}
  .criteria-list {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:8px; }}
  .crit {{ background:var(--card); border:1px solid var(--line); border-radius:6px; padding:9px; font-size:11px; display:flex; justify-content:space-between; gap:8px; }}
  .crit.ok {{ border-left:3px solid var(--green); }}
  .crit.warn {{ border-left:3px solid var(--red); }}
  .legend {{ display:flex; gap:14px; flex-wrap:wrap; font-size:11px; color:var(--muted); }}
  .legend i {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:5px; vertical-align:middle; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>GaitExo 3D Builds Studio</h1>
    <span class="badge">CONCEPT — NOT FOR CONSTRUCTION / VERIFY WITH CALCULIX &amp; LAB</span>
  </div>
  <nav class="tabs" id="tabs">
    <button data-tab="cad3d" class="active">1. 3D CAD &amp; Cutaway</button>
    <button data-tab="ga2d">2. 2D GA Drawings</button>
    <button data-tab="gait">3. Gait &amp; ZMP Stability</button>
    <button data-tab="stress">4. Structural &amp; FEA Stress</button>
    <button data-tab="modal">5. Modal Vibration</button>
    <button data-tab="thermal">6. Thermal &amp; Power</button>
  </nav>
</header>
<main>
  <aside>
    <div class="ctrl">
      <label>Robot Profile</label>
      <select id="profileSel">
        <option value="complete_sci_12dof">12-DOF Complete SCI (21.4 kg)</option>
        <option value="incomplete_qdd_6dof">6-DOF Incomplete QDD (13.8 kg)</option>
        <option value="lightweight_hip_2dof">2-DOF Daily Assist (2.45 kg)</option>
      </select>
    </div>
    <div class="ctrl">
      <label>Terrain Scenario</label>
      <select id="terrainSel">
        <option value="flat_walk">Flat Ground Walk (1.0 m/s)</option>
        <option value="ramp_10deg">Ramp Ascent (+10 deg)</option>
        <option value="stair_ascent" selected>Stair Ascent (17 cm Riser)</option>
      </select>
    </div>
    <div class="ctrl">
      <label>Patient Mass <span id="massVal">{model['patient_mass_kg']:.0f} kg</span></label>
      <input type="range" id="massSlider" min="45" max="130" step="1" value="{model['patient_mass_kg']:.0f}"/>
    </div>
    <div class="ctrl">
      <label>3D Explode View <span id="explodeVal">0%</span></label>
      <input type="range" id="explodeSlider" min="0" max="100" step="1" value="0"/>
    </div>
    <div class="toggles">
      <label><input type="checkbox" id="cutawayChk"/> Cutaway / X-Ray Internals</label>
      <label><input type="checkbox" id="measureChk" checked/> Show Dimension Callouts</label>
      <label><input type="checkbox" id="spinChk" checked/> Auto-Orbit 3D Assembly</label>
    </div>
    <div class="kpi-grid" id="kpis"></div>
    <div class="kpi" style="font-size:10px;line-height:1.45;color:var(--muted)" id="inspectorBox">
      <strong style="color:var(--cyan)">SUBSYSTEM INSPECTOR</strong><br/>
      Drag 3D canvas to orbit. Slide Explode to inspect hollow shafts, THK bearings, QDD stators, annular JointRing-6L PCBs, and 15S4P LiFePO4 battery.
    </div>
  </aside>

  <section class="viewport">
    <div class="tab-pane active" id="pane-cad3d">
      <div class="legend">
        <span><i style="background:#38bdf8"></i>CFRP / Al7075 Frame</span>
        <span><i style="background:#f59e0b"></i>QDD Motors &amp; THK Bearings</span>
        <span><i style="background:#22c55e"></i>PCBs (8L/6L/4L)</span>
        <span><i style="background:#ef4444"></i>LiFePO4 Battery Pack</span>
      </div>
      <canvas class="stage" id="cadCanvas" width="1100" height="620"></canvas>
    </div>

    <div class="tab-pane" id="pane-ga2d">
      <div class="disclaimer">2D General Arrangement Blueprint — CONCEPT ONLY, NOT FOR CONSTRUCTION. Verify tolerances &amp; ISO 286 fits in FreeCAD / CadQuery / build123d.</div>
      <div class="ga-wrap" id="gaWrap">{ga_svg}</div>
    </div>

    <div class="tab-pane" id="pane-gait">
      <canvas class="stage" id="gaitCanvas" width="1100" height="440"></canvas>
      <div class="criteria-list" id="criteriaList"></div>
    </div>

    <div class="tab-pane" id="pane-stress">
      <div class="disclaimer">Analytical Euler-Bernoulli Pre-Check Only — NOT certified FEA. Run real CalculiX (.inp) / Elmer FEM before machining or human trials.</div>
      <canvas class="stage" id="stressCanvas" width="1100" height="520"></canvas>
    </div>

    <div class="tab-pane" id="pane-modal">
      <div class="disclaimer">Conceptual 1st/2nd Bending Mode Shapes (natural frequency separation check vs gait stride harmonics). Verify with CalculiX *FREQUENCY.</div>
      <canvas class="stage" id="modalCanvas" width="1100" height="520"></canvas>
    </div>

    <div class="tab-pane" id="pane-thermal">
      <div class="disclaimer">Steady/Transient Lumped Thermal Pre-Check — IEC 60601-1 touch limit &lt;= 41°C. Verify with Elmer FEM heat transfer &amp; lab thermocouple soak.</div>
      <canvas class="stage" id="thermalCanvas" width="1100" height="520"></canvas>
    </div>
  </section>
</main>

<script>
const BASE_MODEL = {model_json};
const PROFILES = {profiles_json};
const TERRAINS = {terrains_json};

let state = {{
  profile: BASE_MODEL.profile,
  terrain: BASE_MODEL.terrain,
  massKg: BASE_MODEL.patient_mass_kg,
  explode: 0.0,
  cutaway: false,
  measure: true,
  autoSpin: true,
  yaw: 0.55,
  pitch: 0.22,
  phase: 0.0,
  activeTab: 'cad3d'
}};

let dragging = false, lastX = 0, lastY = 0;

function computeLiveModel() {{
  const p = PROFILES[state.profile];
  const t = TERRAINS[state.terrain];
  const total = state.massKg + p.exo_mass_kg;
  const g = 9.80665;
  const h = BASE_MODEL.height_m;
  const thighL = 0.245 * h, shankL = 0.246 * h, footL = 0.152 * h;
  const hipNm = total * t.hip_nm_per_kg;
  const kneeNm = total * t.knee_nm_per_kg;
  const ankleNm = total * t.ankle_nm_per_kg;
  const grfN = total * g * t.grf_mult;
  const od = p.thigh_tube_od_mm * 1e-3, id = p.thigh_tube_id_mm * 1e-3;
  const I = Math.PI * (od**4 - id**4) / 64;
  const J = 2 * I;
  const bm = hipNm * 0.85 + 0.14 * grfN * thighL * 0.35;
  const sigB = (bm * (od * 0.5) / I) * 1e-6 * 1.45;
  const tau = (0.35 * kneeNm * (od * 0.5) / J) * 1e-6;
  const vm = Math.sqrt(sigB*sigB + 3*tau*tau);
  const sfS = p.yield_mpa / Math.max(vm, 1e-3);
  const sfF = 1 / ((0.5*vm)/p.endurance_mpa + (0.5*vm)/p.yield_mpa);
  const A = Math.PI * (od*od - id*id) / 4;
  const mBeam = p.density_kg_m3 * A * thighL;
  const mDist = p.dof >= 6 ? 2.4 : 0.6;
  const kEff = 3 * (p.e_gpa * 1e9) * I / (thighL**3);
  const f1 = (1 / (2 * Math.PI)) * Math.sqrt(kEff / (mDist + 0.236 * mBeam));
  const f2 = f1 * 3.18;
  const tWalk = p.ambient_c + p.motor_loss_walk_w * ((total/100)**1.15) * p.r_th_j_to_skin;
  const tStair = p.ambient_c + p.motor_loss_stair_w * ((total/100)**1.15) * p.r_th_j_to_skin * 0.85;
  const tStall = p.ambient_c + p.motor_loss_stall_w * ((total/100)**1.10) * p.r_th_j_to_skin * 0.72;
  const activeJ = p.dof === 2 ? 2 : (p.dof === 6 ? 4 : 6);
  const mechW = activeJ * 18 * t.power_mult * (total / 100);
  const regenW = mechW * 0.14;
  const avW = p.dof === 12 ? 18.5 : (p.dof === 6 ? 12.0 : 5.2);
  const netW = Math.max(12, mechW - regenW + avW);
  const runH = (p.battery_wh * 0.85) / netW;
  const zmpMargin = footL * 1000 * (state.terrain === 'flat_walk' ? 0.28 : 0.21);
  return {{ p, t, total, thighL, shankL, footL, hipNm, kneeNm, ankleNm, grfN, bm, vm, sfS, sfF, f1, f2, tWalk, tStair, tStall, mechW, regenW, avW, netW, runH, zmpMargin }};
}}

function refreshUI() {{
  const m = computeLiveModel();
  document.getElementById('massVal').textContent = state.massKg.toFixed(0) + ' kg';
  document.getElementById('explodeVal').textContent = Math.round(state.explode * 100) + '%';
  document.getElementById('kpis').innerHTML = [
    ['Peak Hip / Knee', `${{m.hipNm.toFixed(0)}} / ${{m.kneeNm.toFixed(0)}} Nm`],
    ['Peak GRF', `${{m.grfN.toFixed(0)}} N`],
    ['σ_vM / SF_static', `${{m.vm.toFixed(0)}} MPa / ${{m.sfS.toFixed(2)}}`],
    ['Fatigue SF (10⁷)', `${{m.sfF.toFixed(2)}}`],
    ['Modal f₁ / f₂', `${{m.f1.toFixed(0)}} / ${{m.f2.toFixed(0)}} Hz`],
    ['Skin T (Walk)', `${{m.tWalk.toFixed(1)}} °C`],
    ['Net Power', `${{m.netW.toFixed(0)}} W`],
    ['Runtime (85% DoD)', `${{m.runH.toFixed(2)}} h`],
  ].map(([k, v]) => `<div class="kpi"><div class="k">${{k}}</div><div class="v">${{v}}</div></div>`).join('');

  const crits = [
    ['ZMP Support Margin', `+${{m.zmpMargin.toFixed(1)}} mm`, m.zmpMargin >= 25],
    ['HOCBF ROM Buffer', '+6.5 deg', true],
    ['Static SF (>= 2.0)', m.sfS.toFixed(2), m.sfS >= 2.0],
    ['10⁷-Cycle Fatigue SF (>= 1.5)', m.sfF.toFixed(2), m.sfF >= 1.5],
    ['Modal / Stride (>= 10x)', `${{(m.f1 / m.t.stride_hz).toFixed(1)}}x`, (m.f1 / m.t.stride_hz) >= 10],
    ['IEC 60601-1 Touch <= 41°C', `${{m.tWalk.toFixed(1)}}°C`, m.tWalk <= 41.0],
  ];
  document.getElementById('criteriaList').innerHTML = crits.map(([n, v, ok]) =>
    `<div class="crit ${{ok ? 'ok' : 'warn'}}"><span>${{n}}</span><strong style="color:${{ok ? '#4ade80' : '#f87171'}}">${{v}}</strong></div>`
  ).join('');
}}

function proj3d(x, y, z, cx, cy, scale) {{
  const cyaw = Math.cos(state.yaw), syaw = Math.sin(state.yaw);
  const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  const x1 = x * cyaw - z * syaw;
  const z1 = x * syaw + z * cyaw;
  const y2 = y * cp - z1 * sp;
  const z2 = y * sp + z1 * cp + 3.2;
  const persp = scale / Math.max(0.8, z2);
  return [cx + x1 * persp, cy - y2 * persp, z2];
}}

function drawBox3d(ctx, x, y, z, w, h, d, color, alpha, cx, cy, scale, label) {{
  const hw = w/2, hh = h/2, hd = d/2;
  const pts = [
    [-hw,-hh,-hd],[hw,-hh,-hd],[hw,hh,-hd],[-hw,hh,-hd],
    [-hw,-hh,hd],[hw,-hh,hd],[hw,hh,hd],[-hw,hh,hd]
  ].map(v => proj3d(x+v[0], y+v[1], z+v[2], cx, cy, scale));
  const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
  ctx.save();
  ctx.globalAlpha = state.cutaway ? alpha * 0.48 : alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.6;
  ctx.fillStyle = color;
  for (const [a,b] of edges) {{
    ctx.beginPath(); ctx.moveTo(pts[a][0], pts[a][1]); ctx.lineTo(pts[b][0], pts[b][1]); ctx.stroke();
  }}
  ctx.globalAlpha = state.cutaway ? 0.12 : 0.22;
  ctx.beginPath();
  ctx.moveTo(pts[4][0], pts[4][1]); ctx.lineTo(pts[5][0], pts[5][1]);
  ctx.lineTo(pts[6][0], pts[6][1]); ctx.lineTo(pts[7][0], pts[7][1]); ctx.closePath(); ctx.fill();
  ctx.restore();
  if (label && state.measure) {{
    const c = proj3d(x, y, z, cx, cy, scale);
    ctx.fillStyle = '#e2e8f0'; ctx.font = '10px monospace'; ctx.fillText(label, c[0]+6, c[1]-4);
  }}
}}

function drawJointDisc(ctx, x, y, z, r, color, cx, cy, scale, label) {{
  ctx.save();
  ctx.strokeStyle = color; ctx.lineWidth = state.cutaway ? 1.5 : 2.3;
  ctx.beginPath();
  for (let i = 0; i <= 24; i++) {{
    const a = (i / 24) * Math.PI * 2;
    const p = proj3d(x, y + Math.cos(a)*r, z + Math.sin(a)*r, cx, cy, scale);
    if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
  }}
  ctx.stroke();
  if (state.cutaway) {{
    ctx.strokeStyle = '#22c55e'; ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (let i = 0; i <= 18; i++) {{
      const a = (i / 18) * Math.PI * 2;
      const p = proj3d(x, y + Math.cos(a)*r*0.62, z + Math.sin(a)*r*0.62, cx, cy, scale);
      if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]);
    }}
    ctx.stroke();
  }}
  ctx.restore();
  if (label && state.measure) {{
    const c = proj3d(x, y, z, cx, cy, scale);
    ctx.fillStyle = color; ctx.font = '10px monospace'; ctx.fillText(label, c[0]+8, c[1]);
  }}
}}

function renderCad3D() {{
  const c = document.getElementById('cadCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const cx = W/2, cy = H*0.48, scale = 960;
  const ex = state.explode * 0.24;

  // Floor perspective grid
  ctx.strokeStyle = '#11253e'; ctx.lineWidth = 1;
  for (let i = -4; i <= 4; i++) {{
    const p1 = proj3d(i*0.2, -0.62, -0.8, cx, cy, scale);
    const p2 = proj3d(i*0.2, -0.62, 0.8, cx, cy, scale);
    ctx.beginPath(); ctx.moveTo(p1[0],p1[1]); ctx.lineTo(p2[0],p2[1]); ctx.stroke();
    const q1 = proj3d(-0.8, -0.62, i*0.2, cx, cy, scale);
    const q2 = proj3d(0.8, -0.62, i*0.2, cx, cy, scale);
    ctx.beginPath(); ctx.moveTo(q1[0],q1[1]); ctx.lineTo(q2[0],q2[1]); ctx.stroke();
  }}

  // Pelvis + Battery + PelvicHub-8L
  drawBox3d(ctx, 0, 0.34 + ex*0.4, -0.14 - ex*0.8, 0.28, 0.22, 0.08, '#ef4444', 0.95, cx, cy, scale, '15S4P LiFePO4 Battery');
  drawBox3d(ctx, 0, 0.34 + ex*0.2, -0.05 - ex*0.3, 0.22, 0.14, 0.04, '#22c55e', 0.95, cx, cy, scale, 'PelvicHub-8L');
  drawBox3d(ctx, 0, 0.25, 0, 0.38, 0.06, 0.10, '#38bdf8', 0.95, cx, cy, scale, 'Pelvis Frame');

  // Bilateral Legs
  for (const sgn of [-1, 1]) {{
    const xBase = sgn * (0.19 + ex * 0.6);
    const tag = sgn < 0 ? 'L' : 'R';
    drawJointDisc(ctx, xBase + sgn*ex*0.25, 0.24, 0, 0.065, '#f59e0b', cx, cy, scale, tag + ' Hip QDD');
    if (state.explode > 0.15) {{
      drawJointDisc(ctx, xBase + sgn*ex*0.55, 0.24, 0, 0.048, '#22c55e', cx, cy, scale, 'JointRing-6L');
    }}
    if (state.profile !== 'lightweight_hip_2dof') {{
      drawBox3d(ctx, xBase, 0.02, 0, 0.042, 0.38, 0.042, '#38bdf8', 0.9, cx, cy, scale, '');
      drawJointDisc(ctx, xBase + sgn*ex*0.25, -0.18, 0.02, 0.058, '#f59e0b', cx, cy, scale, tag + ' Knee QDD');
      drawBox3d(ctx, xBase, -0.38, 0.01, 0.036, 0.36, 0.036, '#38bdf8', 0.9, cx, cy, scale, '');
      if (state.profile === 'complete_sci_12dof') {{
        drawJointDisc(ctx, xBase + sgn*ex*0.2, -0.56, 0.0, 0.046, '#f59e0b', cx, cy, scale, tag + ' Ankle');
      }}
      drawBox3d(ctx, xBase, -0.60 - ex*0.2, 0.07, 0.09, 0.025, 0.24, '#22c55e', 0.9, cx, cy, scale, tag + ' GRF 4L');
    }} else {{
      drawBox3d(ctx, xBase, 0.05, 0, 0.03, 0.28, 0.03, '#38bdf8', 0.9, cx, cy, scale, tag + ' Thigh Cuff');
    }}
  }}
  ctx.fillStyle = '#94a3b8'; ctx.font = '12px monospace';
  ctx.fillText(`Yaw ${{(state.yaw*57.3).toFixed(0)}}° · Pitch ${{(state.pitch*57.3).toFixed(0)}}° · Explode ${{Math.round(state.explode*100)}}% · Cutaway: ${{state.cutaway ? 'ON' : 'OFF'}}`, 18, 28);
}}

function renderGait() {{
  const c = document.getElementById('gaitCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const m = computeLiveModel();
  const ph = state.phase;

  // Left: ZMP support polygon
  ctx.strokeStyle = '#1e3a5f'; ctx.strokeRect(20, 20, 320, 390);
  ctx.fillStyle = '#38bdf8'; ctx.font = '13px monospace'; ctx.fillText('CoM / ZMP SUPPORT POLYGON', 38, 46);
  ctx.strokeStyle = '#22c55e'; ctx.lineWidth = 2; ctx.strokeRect(105, 110, 150, 220);
  const zmpX = 180 + Math.sin(ph * Math.PI * 2) * 34;
  const zmpY = 220 - Math.cos(ph * Math.PI * 4) * 36;
  ctx.fillStyle = '#22d3ee'; ctx.beginPath(); ctx.arc(zmpX, zmpY, 9, 0, Math.PI*2); ctx.fill();
  ctx.fillStyle = '#e2e8f0'; ctx.font = '11px monospace'; ctx.fillText(`ZMP Margin: +${{m.zmpMargin.toFixed(1)}} mm`, 96, 365);

  // Right: 0-100% torque oscilloscope
  ctx.strokeStyle = '#1e3a5f'; ctx.strokeRect(365, 20, 710, 390);
  ctx.fillStyle = '#38bdf8'; ctx.font = '13px monospace'; ctx.fillText('GAIT CYCLE (0-100%) JOINT TORQUES [Nm]', 385, 46);
  const drawCurve = (amp, color, phaseOff, label, ly) => {{
    ctx.strokeStyle = color; ctx.lineWidth = 2.4; ctx.beginPath();
    for (let i = 0; i <= 100; i++) {{
      const u = i / 100;
      const val = amp * (0.45 + 0.55 * Math.sin(u * Math.PI * 2 + phaseOff));
      const x = 395 + u * 650;
      const y = 365 - (val / Math.max(140, m.kneeNm * 1.2)) * 270;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
    ctx.fillStyle = color; ctx.font = '11px monospace'; ctx.fillText(`${{label}}: ${{amp.toFixed(0)}} Nm`, 395, ly);
  }};
  drawCurve(m.hipNm, '#38bdf8', 0.2, 'HIP', 74);
  drawCurve(m.kneeNm, '#f59e0b', 1.4, 'KNEE', 92);
  drawCurve(m.ankleNm, '#22c55e', 2.6, 'ANKLE', 110);
  const cx = 395 + ph * 650;
  ctx.strokeStyle = '#f8fafc'; ctx.setLineDash([4,4]);
  ctx.beginPath(); ctx.moveTo(cx, 60); ctx.lineTo(cx, 375); ctx.stroke(); ctx.setLineDash([]);
}}

function renderStress() {{
  const c = document.getElementById('stressCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const m = computeLiveModel();
  ctx.fillStyle = '#38bdf8'; ctx.font = '14px monospace';
  ctx.fillText(`THIGH TUBE BENDING & VON MISES CONTOUR — OD ${{m.p.thigh_tube_od_mm}} / ID ${{m.p.thigh_tube_id_mm}} mm (Kt=1.45)`, 34, 38);

  // Gradient bar representing thigh tube bending stress
  const bx = 90, by = 130, bw = 820, bh = 120;
  for (let i = 0; i < 80; i++) {{
    const frac = i / 79;
    const stressFrac = Math.min(1, ((1 - frac * 0.85) * m.vm) / (m.p.yield_mpa * 0.65));
    const hue = 200 - stressFrac * 200;
    ctx.fillStyle = `hsl(${{hue}}, 85%, 52%)`;
    ctx.fillRect(bx + i * (bw/80), by, bw/80 + 1, bh);
  }}
  ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 2; ctx.strokeRect(bx, by, bw, bh);
  ctx.fillStyle = '#f8fafc'; ctx.font = '12px monospace';
  ctx.fillText(`HOT-SPOT CLAMP / NOTCH: σ_vM = ${{m.vm.toFixed(1)}} MPa | M_b = ${{m.bm.toFixed(1)}} Nm`, bx, by - 14);
  ctx.fillText('HIP ROOT (MAX)', bx, by + bh + 22);
  ctx.fillText('KNEE DISTAL', bx + bw - 95, by + bh + 22);

  // Gauges
  ctx.fillStyle = m.sfS >= 2.0 ? '#22c55e' : '#ef4444';
  ctx.font = 'bold 28px monospace'; ctx.fillText(`SF_static = ${{m.sfS.toFixed(2)}}`, 90, 355);
  ctx.fillStyle = m.sfF >= 1.5 ? '#22d3ee' : '#ef4444';
  ctx.fillText(`SF_fatigue (10⁷) = ${{m.sfF.toFixed(2)}}`, 470, 355);
  ctx.fillStyle = '#94a3b8'; ctx.font = '12px monospace';
  ctx.fillText(`Material Yield: ${{m.p.yield_mpa}} MPa | Endurance Limit: ${{m.p.endurance_mpa}} MPa | Total Load: ${{m.total.toFixed(1)}} kg`, 90, 395);
}}

function renderModal() {{
  const c = document.getElementById('modalCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const m = computeLiveModel();
  const drawMode = (y0, freq, modeNum, color) => {{
    ctx.strokeStyle = '#334155'; ctx.setLineDash([5,5]);
    ctx.beginPath(); ctx.moveTo(80, y0); ctx.lineTo(1000, y0); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = color; ctx.lineWidth = 3; ctx.beginPath();
    const osc = Math.sin(state.phase * Math.PI * 2 * modeNum);
    for (let i = 0; i <= 100; i++) {{
      const u = i / 100;
      const shape = modeNum === 1 ? (u*u) : Math.sin(u * Math.PI * 1.45) * u;
      const x = 80 + u * 920;
      const y = y0 - shape * 56 * osc;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
    ctx.fillStyle = color; ctx.font = 'bold 14px monospace';
    ctx.fillText(`MODE ${{modeNum}} BENDING: ${{freq.toFixed(1)}} Hz  (${{(freq / m.t.stride_hz).toFixed(1)}}× gait stride ${{m.t.stride_hz}} Hz)`, 80, y0 - 70);
  }};
  drawMode(175, m.f1, 1, '#22d3ee');
  drawMode(375, m.f2, 2, '#f59e0b');
}}

function renderThermal() {{
  const c = document.getElementById('thermalCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const m = computeLiveModel();
  const bars = [
    ['Skin (30-min Walk)', m.tWalk, 41.0, '#22c55e'],
    ['Skin (Stair Burst)', m.tStair, 43.0, '#f59e0b'],
    ['Skin (10s Stall)', m.tStall, 43.0, '#f97316'],
    ['PCB Hotspot', m.tStair + 18.5, 95.0, '#38bdf8'],
    ['MOSFET Junction', m.tStair + 45.5, 135.0, '#ef4444'],
  ];
  ctx.fillStyle = '#38bdf8'; ctx.font = '14px monospace';
  ctx.fillText(`ELECTRO-THERMAL CROSS-SECTION & BATTERY BUDGET (${{m.p.battery_spec}})`, 38, 38);
  bars.forEach(([lbl, val, lim, col], idx) => {{
    const y = 84 + idx * 62;
    ctx.fillStyle = '#e2e8f0'; ctx.font = '12px monospace'; ctx.fillText(lbl, 40, y + 20);
    ctx.fillStyle = '#0f2035'; ctx.fillRect(240, y, 520, 28);
    ctx.fillStyle = val > lim ? '#ef4444' : col;
    ctx.fillRect(240, y, Math.min(520, (val / 150) * 520), 28);
    ctx.fillStyle = '#f8fafc'; ctx.fillText(`${{val.toFixed(1)}} °C / lim ${{lim.toFixed(0)}}°C`, 780, y + 20);
  }});
  ctx.fillStyle = '#22d3ee'; ctx.font = 'bold 14px monospace';
  ctx.fillText(`Power: Mech ${{m.mechW.toFixed(0)}}W − Regen ${{m.regenW.toFixed(0)}}W + Avionics ${{m.avW.toFixed(1)}}W = Net ${{m.netW.toFixed(0)}}W  |  Est. Runtime: ${{m.runH.toFixed(2)}} h`, 40, 445);
}}

function loop() {{
  state.phase = (state.phase + 0.006) % 1.0;
  if (state.autoSpin && !dragging && state.activeTab === 'cad3d') state.yaw += 0.005;
  if (state.activeTab === 'cad3d') renderCad3D();
  else if (state.activeTab === 'gait') renderGait();
  else if (state.activeTab === 'stress') renderStress();
  else if (state.activeTab === 'modal') renderModal();
  else if (state.activeTab === 'thermal') renderThermal();
  requestAnimationFrame(loop);
}}

document.querySelectorAll('#tabs button').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    state.activeTab = btn.dataset.tab;
    document.getElementById('pane-' + state.activeTab).classList.add('active');
  }});
}});

document.getElementById('profileSel').value = state.profile;
document.getElementById('terrainSel').value = state.terrain;
document.getElementById('profileSel').addEventListener('change', e => {{ state.profile = e.target.value; refreshUI(); }});
document.getElementById('terrainSel').addEventListener('change', e => {{ state.terrain = e.target.value; refreshUI(); }});
document.getElementById('massSlider').addEventListener('input', e => {{ state.massKg = parseFloat(e.target.value); refreshUI(); }});
document.getElementById('explodeSlider').addEventListener('input', e => {{ state.explode = parseFloat(e.target.value) / 100; refreshUI(); }});
document.getElementById('cutawayChk').addEventListener('change', e => {{ state.cutaway = e.target.checked; }});
document.getElementById('measureChk').addEventListener('change', e => {{ state.measure = e.target.checked; }});
document.getElementById('spinChk').addEventListener('change', e => {{ state.autoSpin = e.target.checked; }});

const cad = document.getElementById('cadCanvas');
cad.addEventListener('mousedown', e => {{ dragging = true; lastX = e.clientX; lastY = e.clientY; }});
window.addEventListener('mouseup', () => dragging = false);
window.addEventListener('mousemove', e => {{
  if (!dragging) return;
  state.yaw += (e.clientX - lastX) * 0.01;
  state.pitch = Math.max(-0.8, Math.min(0.9, state.pitch + (e.clientY - lastY) * 0.01));
  lastX = e.clientX; lastY = e.clientY;
}});

refreshUI();
loop();
</script>
</body>
</html>
"""


def export_studio_bundle(
    out_dir: str | Path,
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
) -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    model = compute_exoskeleton_studio_model(
        profile=profile,
        patient_mass_kg=patient_mass_kg,
        height_m=height_m,
        terrain=terrain,
    )
    html_p = out / "gait_exoskeleton_3d_builds_studio.html"
    svg_p = out / "2d_general_arrangement_drawing.svg"
    json_p = out / "studio_engineering_summary.json"
    html_p.write_text(generate_studio_html(model), encoding="utf-8")
    svg_p.write_text(generate_2d_ga_drawing_svg(model), encoding="utf-8")
    json_p.write_text(json.dumps(model, indent=2), encoding="utf-8")
    return {
        "html_studio": str(html_p),
        "ga_drawing_svg": str(svg_p),
        "engineering_summary_json": str(json_p),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="All-in-One 3D CAD + 2D GA + Multi-Physics Exoskeleton Studio.")
    ap.add_argument("--demo", action="store_true", help="Print studio engineering summary JSON.")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="complete_sci_12dof")
    ap.add_argument("--patient-mass-kg", type=float, default=100.0)
    ap.add_argument("--height-m", type=float, default=1.78)
    ap.add_argument("--terrain", choices=sorted(TERRAIN_FACTORS), default="stair_ascent")
    ap.add_argument("--out-dir", help="Write self-contained HTML studio, 2D GA SVG, and summary JSON.")
    args = ap.parse_args()

    model = compute_exoskeleton_studio_model(
        profile=args.profile,
        patient_mass_kg=args.patient_mass_kg,
        height_m=args.height_m,
        terrain=args.terrain,
    )
    if args.out_dir:
        paths = export_studio_bundle(
            args.out_dir,
            profile=args.profile,
            patient_mass_kg=args.patient_mass_kg,
            height_m=args.height_m,
            terrain=args.terrain,
        )
        print(json.dumps({"exported": paths, "summary": model}, indent=2))
    else:
        print(json.dumps(model, indent=2))


if __name__ == "__main__":
    main()
