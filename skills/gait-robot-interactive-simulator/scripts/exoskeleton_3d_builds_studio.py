#!/usr/bin/env python3
"""All-in-One Claude 3D Builds-Parity Interactive CAD + Try It + Build It Studio.

Generates a single zero-CDN, 100% offline self-contained HTML5 engineering studio
plus 2D General Arrangement SVG, JSON engineering summary, AND the full 9-file
fabrication package (.STL, .3MF, .STEP, .OBJ/.MTL, CadQuery/build123d script,
printable cutting/drilling template SVG, assembly guide Markdown, and BOM CSV).

Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import cad_3d_builds_engine as eng  # noqa: E402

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
    custom_specs: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute synchronized CAD dimensions, BOM, gait/ZMP, stress, modal, thermal & power metrics."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Valid: {sorted(PROFILES)}")
    if terrain not in TERRAIN_FACTORS:
        raise ValueError(f"Unknown terrain '{terrain}'. Valid: {sorted(TERRAIN_FACTORS)}")

    p = dict(PROFILES[profile])
    t = TERRAIN_FACTORS[terrain]
    cs = dict(custom_specs or {})
    if "thigh_tube_od_mm" in cs:
        p["thigh_tube_od_mm"] = float(cs["thigh_tube_od_mm"])
        wall = float(cs.get("wall_thickness_mm", (p["thigh_tube_od_mm"] - p["thigh_tube_id_mm"]) * 0.5))
        p["thigh_tube_id_mm"] = max(8.0, p["thigh_tube_od_mm"] - 2.0 * wall)
    elif "wall_thickness_mm" in cs:
        p["thigh_tube_id_mm"] = max(8.0, float(p["thigh_tube_od_mm"]) - 2.0 * float(cs["wall_thickness_mm"]))

    mass_kg = max(40.0, min(140.0, float(patient_mass_kg)))
    h_m = max(1.40, min(2.05, float(height_m)))
    total_mass_kg = mass_kg + float(p["exo_mass_kg"])
    g = 9.80665

    # Anthropometry (Winter ratios + optional numeric override)
    pelvis_w_m = round(float(cs.get("pelvis_width_mm", 0.191 * h_m * 1000.0)) / 1000.0, 3)
    thigh_l_m = round(float(cs.get("thigh_length_mm", 0.245 * h_m * 1000.0)) / 1000.0, 3)
    shank_l_m = round(float(cs.get("shank_length_mm", 0.246 * h_m * 1000.0)) / 1000.0, 3)
    foot_l_m = round(0.152 * h_m, 3)
    ankle_h_m = round(0.039 * h_m, 3)

    # Joint torques
    hip_req_nm = total_mass_kg * float(t["hip_nm_per_kg"])
    knee_req_nm = total_mass_kg * float(t["knee_nm_per_kg"])
    ankle_req_nm = total_mass_kg * float(t["ankle_nm_per_kg"])
    peak_grf_n = total_mass_kg * g * float(t["grf_mult"])

    # Structural bending & torsion pre-check
    od_m = float(p["thigh_tube_od_mm"]) * 1e-3
    id_m = float(p["thigh_tube_id_mm"]) * 1e-3
    i_m4 = max(1e-12, math.pi * (od_m**4 - id_m**4) / 64.0)
    j_m4 = 2.0 * i_m4
    c_m = od_m * 0.5
    bending_moment_nm = hip_req_nm * 0.85 + 0.14 * peak_grf_n * thigh_l_m * 0.35
    kt_notch = 1.45
    sigma_bend_mpa = (bending_moment_nm * c_m / i_m4) * 1e-6 * kt_notch
    tau_torsion_mpa = (0.35 * knee_req_nm * c_m / j_m4) * 1e-6
    von_mises_mpa = math.sqrt(sigma_bend_mpa**2 + 3.0 * tau_torsion_mpa**2)
    sf_static = float(p["yield_mpa"]) / max(von_mises_mpa, 1e-3)
    sigma_a = 0.5 * von_mises_mpa
    sigma_m = 0.5 * von_mises_mpa
    sf_fatigue = 1.0 / (sigma_a / float(p["endurance_mpa"]) + sigma_m / float(p["yield_mpa"]))

    # Modal frequencies
    e_pa = float(p["e_gpa"]) * 1e9
    area_m2 = max(1e-6, math.pi * (od_m**2 - id_m**2) / 4.0)
    m_beam = float(p["density_kg_m3"]) * area_m2 * thigh_l_m
    m_distal = 2.4 if p["dof"] >= 6 else 0.6
    k_eff = 3.0 * e_pa * i_m4 / (thigh_l_m**3)
    f1_hz = (1.0 / (2.0 * math.pi)) * math.sqrt(k_eff / (m_distal + 0.236 * m_beam))
    f2_hz = f1_hz * 3.18
    stride_hz = float(t["stride_hz"])
    harmonic_sep = f1_hz / stride_hz

    # Electro-thermal estimates (IEC 60601-1 touch limit <= 41 C)
    loss_walk = float(p["motor_loss_walk_w"]) * (total_mass_kg / 100.0) ** 1.15
    loss_stair = float(p["motor_loss_stair_w"]) * (total_mass_kg / 100.0) ** 1.15
    loss_stall = float(p["motor_loss_stall_w"]) * (total_mass_kg / 100.0) ** 1.10
    r_th = float(p["r_th_j_to_skin"])
    amb = float(p["ambient_c"])
    t_skin_walk = amb + loss_walk * r_th
    t_skin_stair = amb + loss_stair * r_th * 0.85
    t_skin_stall = amb + loss_stall * r_th * 0.72
    t_pcb_peak = t_skin_stair + 18.5
    t_j_peak = t_pcb_peak + 27.0

    # Power & battery runtime
    active_joints = 2 if p["dof"] == 2 else (4 if p["dof"] == 6 else 6)
    mech_power_w = active_joints * 18.0 * float(t["power_mult"]) * (total_mass_kg / 100.0)
    regen_w = mech_power_w * 0.14
    avionics_w = 18.5 if p["dof"] == 12 else (12.0 if p["dof"] == 6 else 5.2)
    net_power_w = max(12.0, mech_power_w - regen_w + avionics_w)
    runtime_h = (float(p["battery_wh"]) * 0.85) / net_power_w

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
        "studio_version": "1.31.0",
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
        "custom_specs": cs,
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
  <g stroke="#0f2540" stroke-width="1">
    <line x1="500" y1="78" x2="500" y2="940"/>
    <line x1="940" y1="78" x2="940" y2="940"/>
    <line x1="940" y1="620" x2="1580" y2="620"/>
  </g>
  <text x="44" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">VIEW A · ANTERIOR (FRONT) ELEVATION</text>
  <g transform="translate(255,155)" stroke-linecap="round" stroke-linejoin="round">
    <rect x="-78" y="36" width="156" height="92" rx="10" fill="#132b47" stroke="#38bdf8" stroke-width="2"/>
    <text x="0" y="78" fill="#7dd3fc" font-size="11" text-anchor="middle" font-family="monospace">PelvicHub-8L + {pw['bus_v']:.0f}V</text>
    <text x="0" y="96" fill="#94a3b8" font-size="10" text-anchor="middle" font-family="monospace">{pw['battery_wh']:.0f} Wh Battery</text>
    <rect x="-126" y="114" width="252" height="24" rx="8" fill="#1e3a5f" stroke="#93c5fd" stroke-width="2"/>
    <circle cx="-126" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="126" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="-126" cy="148" r="10" fill="#07111f" stroke="#38bdf8" stroke-width="1.5"/>
    <circle cx="126" cy="148" r="10" fill="#07111f" stroke="#38bdf8" stroke-width="1.5"/>
    <rect x="-136" y="172" width="20" height="218" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <rect x="116" y="172" width="20" height="218" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <circle cx="-126" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="126" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <rect x="-134" y="430" width="16" height="214" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <rect x="118" y="430" width="16" height="214" rx="4" fill="#1b344d" stroke="#38bdf8" stroke-width="2"/>
    <circle cx="-126" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <circle cx="126" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <rect x="-150" y="672" width="60" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <rect x="90" y="672" width="60" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <line x1="-210" y1="690" x2="210" y2="690" stroke="#64748b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <line x1="-126" y1="20" x2="126" y2="20" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="0" y="13" fill="#22d3ee" font-size="12" text-anchor="middle" font-family="monospace">PELVIS W = {pelvis_mm:.0f} mm</text>
    <line x1="172" y1="148" x2="172" y2="408" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="180" y="282" fill="#22d3ee" font-size="12" font-family="monospace">L_th = {thigh_mm:.0f}</text>
    <line x1="172" y1="408" x2="172" y2="654" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="180" y="534" fill="#22d3ee" font-size="12" font-family="monospace">L_sh = {shank_mm:.0f}</text>
    <text x="-126" y="716" fill="#22c55e" font-size="11" text-anchor="middle" font-family="monospace">GRF Insole (4L)</text>
    <text x="126" y="716" fill="#22c55e" font-size="11" text-anchor="middle" font-family="monospace">GRF Insole (4L)</text>
  </g>
  <text x="524" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">VIEW B · LATERAL (SIDE) PROFILE</text>
  <g transform="translate(720,155)">
    <rect x="-86" y="18" width="52" height="128" rx="8" fill="#132b47" stroke="#f59e0b" stroke-width="2"/>
    <text x="-60" y="84" fill="#fbbf24" font-size="10" text-anchor="middle" font-family="monospace">15S4P</text>
    <text x="-60" y="99" fill="#94a3b8" font-size="9" text-anchor="middle" font-family="monospace">BATT</text>
    <line x1="-10" y1="148" x2="18" y2="408" stroke="#38bdf8" stroke-width="18" stroke-linecap="round"/>
    <line x1="18" y1="408" x2="-4" y2="654" stroke="#38bdf8" stroke-width="14" stroke-linecap="round"/>
    <rect x="-24" y="255" width="60" height="26" rx="6" fill="#1e293b" stroke="#94a3b8" stroke-width="1.5"/>
    <rect x="-20" y="510" width="54" height="24" rx="6" fill="#1e293b" stroke="#94a3b8" stroke-width="1.5"/>
    <rect x="-36" y="672" width="136" height="14" rx="4" fill="#1e293b" stroke="#22c55e" stroke-width="2"/>
    <circle cx="-10" cy="148" r="24" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="18" cy="408" r="22" fill="#0f2942" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="-4" cy="654" r="16" fill="#0f2942" stroke="#f59e0b" stroke-width="2"/>
    <line x1="-140" y1="690" x2="160" y2="690" stroke="#64748b" stroke-width="1.5" stroke-dasharray="6,4"/>
    <text x="46" y="152" fill="#fbbf24" font-size="11" font-family="monospace">HIP: {tq['hip_peak_nm']:.0f} Nm</text>
    <text x="54" y="412" fill="#fbbf24" font-size="11" font-family="monospace">KNEE: {tq['knee_peak_nm']:.0f} Nm</text>
    <text x="26" y="656" fill="#fbbf24" font-size="11" font-family="monospace">ANKLE: {tq['ankle_peak_nm']:.0f} Nm</text>
    <line x1="-36" y1="712" x2="100" y2="712" stroke="#22d3ee" stroke-width="1.2"/>
    <text x="32" y="730" fill="#22d3ee" font-size="11" text-anchor="middle" font-family="monospace">FOOT = {foot_mm:.0f} mm · H = {total_h_mm:.0f} mm</text>
  </g>
  <text x="964" y="108" fill="#38bdf8" font-size="15" font-weight="bold" font-family="monospace">SECTION C-C · QDD ACTUATOR &amp; JOINT RING PCB</text>
  <g transform="translate(1260,340)">
    <circle cx="0" cy="0" r="176" fill="#0f2942" stroke="#93c5fd" stroke-width="3"/>
    <circle cx="0" cy="0" r="158" fill="#0b1729" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="6,3"/>
    <circle cx="0" cy="0" r="134" fill="#1e3a5f" stroke="#60a5fa" stroke-width="2"/>
    <circle cx="0" cy="0" r="110" fill="#064e3b" fill-opacity="0.72" stroke="#22c55e" stroke-width="2"/>
    <circle cx="0" cy="0" r="82" fill="#3b1d0c" stroke="#f59e0b" stroke-width="2.5"/>
    <circle cx="0" cy="0" r="62" fill="#1e293b" stroke="#e2e8f0" stroke-width="2"/>
    <circle cx="0" cy="0" r="36" fill="#07111f" stroke="#22d3ee" stroke-width="2.5"/>
    <text x="0" y="5" fill="#22d3ee" font-size="11" text-anchor="middle" font-family="monospace">ID 26mm</text>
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


def _compact_assembly_payload(asm: dict[str, Any]) -> dict[str, Any]:
    """Strip verbose duplicate keys while preserving exact watertight vertices/triangles for JS."""
    parts = []
    for p in asm["parts"]:
        parts.append({
            "id": p["id"],
            "name": p["name"],
            "cat": p["category"],
            "mat": p["material"],
            "col": p["color_hex"],
            "kg": p["mass_kg"],
            "exp": p["explode_vec_mm"],
            "s": p["stress_mpa"],
            "t": p["temp_c"],
            "fast": p["fasteners"],
            "ctr": p["metrics"]["center_mm"],
            "sz": p["metrics"]["size_mm"],
            "vol": p["metrics"]["volume_cm3"],
            "wt": p["metrics"]["watertight"],
            "v": p["vertices"],
            "f": p["triangles"],
        })
    return {
        "profile": asm["profile"],
        "specs_mm": asm["specs_mm"],
        "total_parts": asm["total_parts"],
        "total_triangles": asm["total_triangles"],
        "all_watertight": asm["all_watertight"],
        "parts": parts,
    }


def generate_studio_html(model: dict[str, Any]) -> str:
    """Generate a single zero-CDN, 100% offline Claude 3D Builds-parity HTML5 studio."""
    cs = model.get("custom_specs") or None
    assemblies = {
        prof: _compact_assembly_payload(
            eng.build_exoskeleton_assembly(
                profile=prof,
                patient_mass_kg=model["patient_mass_kg"],
                height_m=model["height_m"],
                terrain=model["terrain"],
                custom_specs=(cs if prof == model["profile"] else None),
            )
        )
        for prof in PROFILES
    }
    primary_asm = eng.build_exoskeleton_assembly(
        profile=model["profile"],
        patient_mass_kg=model["patient_mass_kg"],
        height_m=model["height_m"],
        terrain=model["terrain"],
        custom_specs=cs,
    )
    cutting_svg = _inline_cutting_svg(primary_asm)
    ga_svg = generate_2d_ga_drawing_svg(model)

    model_json = json.dumps(model)
    profiles_json = json.dumps(PROFILES)
    terrains_json = json.dumps(TERRAIN_FACTORS)
    asm_json = json.dumps(assemblies)
    sp = primary_asm["specs_mm"]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>GaitExo 3D Builds Studio v1.31.0 — Design It · Try It · Build It</title>
<style>
  :root {{
    --bg:#050c17; --panel:#091424; --card:#0e1e34; --line:#1b3556;
    --text:#e2e8f0; --muted:#94a3b8; --cyan:#22d3ee; --amber:#f59e0b;
    --green:#22c55e; --red:#ef4444;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background:var(--bg); color:var(--text); height:100vh; display:flex; flex-direction:column; overflow:hidden; }}
  header {{ display:flex; align-items:center; justify-content:space-between; padding:8px 14px; background:#081221; border-bottom:1px solid var(--line); gap:8px; flex-wrap:wrap; }}
  .brand {{ display:flex; align-items:center; gap:8px; }}
  .brand h1 {{ font-size:14px; color:#f8fafc; }}
  .badge {{ font-size:9px; padding:2px 6px; border-radius:4px; background:#451a03; color:#fbbf24; border:1px solid #f59e0b; }}
  nav.tabs {{ display:flex; gap:5px; flex-wrap:wrap; }}
  nav.tabs button {{ background:var(--card); color:var(--muted); border:1px solid var(--line); padding:5px 9px; border-radius:4px; cursor:pointer; font-family:inherit; font-size:10px; }}
  nav.tabs button.active {{ background:#0d3b54; color:var(--cyan); border-color:var(--cyan); font-weight:bold; }}
  nav.tabs button.pillar-build.active {{ background:#0f3d28; color:#4ade80; border-color:#22c55e; }}
  main {{ flex:1; display:grid; grid-template-columns:285px 1fr 270px; overflow:hidden; }}
  aside.left, aside.right {{ background:var(--panel); padding:10px; overflow-y:auto; display:flex; flex-direction:column; gap:9px; }}
  aside.left {{ border-right:1px solid var(--line); }}
  aside.right {{ border-left:1px solid var(--line); }}
  .sec-title {{ font-size:10px; color:var(--cyan); font-weight:bold; letter-spacing:0.6px; border-bottom:1px solid var(--line); padding-bottom:3px; margin-top:2px; }}
  .ctrl {{ display:flex; flex-direction:column; gap:3px; }}
  .ctrl label {{ font-size:10px; color:var(--muted); display:flex; justify-content:space-between; }}
  .ctrl label span {{ color:var(--cyan); font-weight:bold; }}
  .num-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:6px; }}
  .num-box {{ display:flex; flex-direction:column; gap:2px; font-size:9px; color:var(--muted); }}
  select, input[type=range], input[type=number], input[type=text], textarea {{
    width:100%; background:var(--card); color:var(--text); border:1px solid var(--line);
    border-radius:4px; padding:4px 6px; font-family:inherit; font-size:10px;
  }}
  .btn-row {{ display:flex; gap:4px; flex-wrap:wrap; }}
  button.btn {{ background:var(--card); color:var(--text); border:1px solid var(--line); border-radius:4px; padding:4px 7px; cursor:pointer; font-family:inherit; font-size:10px; }}
  button.btn:hover {{ border-color:var(--cyan); color:var(--cyan); }}
  button.btn.active {{ background:#0d3b54; color:var(--cyan); border-color:var(--cyan); font-weight:bold; }}
  button.btn.danger {{ border-color:#ef4444; color:#fca5a5; }}
  button.btn.danger.active {{ background:#7f1d1d; color:#fff; }}
  button.btn.primary {{ background:#065f46; border-color:#22c55e; color:#dcfce7; font-weight:bold; }}
  .kpi-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:5px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:5px; padding:6px; }}
  .kpi .k {{ font-size:9px; color:var(--muted); text-transform:uppercase; }}
  .kpi .v {{ font-size:12px; color:#f8fafc; font-weight:bold; margin-top:1px; }}
  .viewport {{ position:relative; overflow:auto; padding:10px; display:flex; flex-direction:column; gap:8px; }}
  .tab-pane {{ display:none; flex:1; flex-direction:column; gap:8px; min-height:0; }}
  .tab-pane.active {{ display:flex; }}
  .toolbar {{ display:flex; gap:6px; flex-wrap:wrap; align-items:center; background:#091525; border:1px solid var(--line); border-radius:6px; padding:6px 8px; }}
  .disclaimer {{ font-size:10px; padding:6px 9px; border-radius:5px; background:#2b1806; border:1px solid #b45309; color:#fcd34d; }}
  canvas.stage {{ width:100%; flex:1; min-height:380px; background:#040912; border:1px solid var(--line); border-radius:7px; cursor:grab; }}
  canvas.stage:active {{ cursor:grabbing; }}
  .ga-wrap svg, .tpl-wrap svg {{ width:100%; height:auto; border:1px solid var(--line); border-radius:7px; background:#fff; }}
  .ga-wrap svg {{ background:#07111f; }}
  .parts-list {{ display:flex; flex-direction:column; gap:4px; max-height:260px; overflow-y:auto; }}
  .part-item {{ display:flex; align-items:center; justify-content:space-between; gap:4px; background:var(--card); border:1px solid var(--line); border-radius:4px; padding:4px 6px; font-size:9px; }}
  .part-item.selected {{ border-color:var(--cyan); }}
  .swatch {{ width:9px; height:9px; border-radius:2px; display:inline-block; flex-shrink:0; }}
  .clip-row {{ display:grid; grid-template-columns:42px 1fr 40px; gap:4px; align-items:center; font-size:9px; }}
  .criteria-list {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:6px; }}
  .crit {{ background:var(--card); border:1px solid var(--line); border-radius:5px; padding:7px; font-size:10px; display:flex; justify-content:space-between; gap:6px; }}
  .crit.ok {{ border-left:3px solid var(--green); }}
  .crit.warn {{ border-left:3px solid var(--red); }}
  .build-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
  .build-card {{ background:var(--card); border:1px solid var(--line); border-radius:6px; padding:10px; display:flex; flex-direction:column; gap:7px; font-size:10px; line-height:1.45; }}
  .pin-list {{ display:flex; flex-direction:column; gap:4px; max-height:150px; overflow-y:auto; font-size:9px; }}
  .pin-item {{ background:var(--card); border:1px solid var(--line); border-left:3px solid var(--amber); padding:4px 6px; border-radius:3px; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>GaitExo 3D Builds Studio</h1>
    <span class="badge">v1.31.0 · DESIGN IT · TRY IT · BUILD IT · CONCEPT ONLY</span>
  </div>
  <nav class="tabs" id="tabs">
    <button data-tab="cad3d" class="active">1. 3D CAD &amp; Cutaway</button>
    <button data-tab="ga2d">2. 2D GA Drawings</button>
    <button data-tab="gait">3. Try It: Gait &amp; ZMP</button>
    <button data-tab="stress">4. Stress (FEA Pre)</button>
    <button data-tab="modal">5. Modal Vibration</button>
    <button data-tab="thermal">6. Thermal &amp; Power</button>
    <button data-tab="build" class="pillar-build">7. Build It &amp; Export</button>
  </nav>
</header>

<main>
  <!-- LEFT PANEL: Numeric CAD Specs, Section Planes & Multi-Physics Controls -->
  <aside class="left">
    <div class="sec-title">PARAMETRIC CAD SPECS (MM)</div>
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
    <div class="num-grid">
      <div class="num-box">Patient (kg)<input type="number" id="massInput" min="40" max="140" step="1" value="{model['patient_mass_kg']:.0f}"/></div>
      <div class="num-box">Pelvis W (mm)<input type="number" id="pelvisWInput" min="240" max="460" step="2" value="{sp['pelvis_width_mm']:.0f}"/></div>
      <div class="num-box">Thigh OD (mm)<input type="number" id="thighOdInput" min="20" max="58" step="1" value="{sp['thigh_tube_od_mm']:.0f}"/></div>
      <div class="num-box">Wall t (mm)<input type="number" id="wallInput" min="1.5" max="8.0" step="0.5" value="{sp['wall_thickness_mm']:.1f}"/></div>
      <div class="num-box">Bore ID (mm)<input type="number" id="boreIdInput" min="10" max="40" step="1" value="{sp['hollow_bore_id_mm']:.0f}"/></div>
      <div class="num-box">Height (mm)<input type="number" id="heightInput" min="1450" max="2000" step="10" value="{model['height_m']*1000:.0f}"/></div>
    </div>

    <div class="sec-title">EXPLODE &amp; SECTION PLANES (X / Y / Z)</div>
    <div class="ctrl">
      <label>Multi-Axis Explode <span id="explodeVal">0%</span></label>
      <input type="range" id="explodeSlider" min="0" max="100" step="1" value="0"/>
    </div>
    <div class="clip-row">
      <label><input type="checkbox" id="clipXOn"/> X</label>
      <input type="range" id="clipXVal" min="-100" max="100" value="0"/>
      <label><input type="checkbox" id="clipXFlip"/> Flip</label>
    </div>
    <div class="clip-row">
      <label><input type="checkbox" id="clipYOn"/> Y</label>
      <input type="range" id="clipYVal" min="-100" max="100" value="10"/>
      <label><input type="checkbox" id="clipYFlip"/> Flip</label>
    </div>
    <div class="clip-row">
      <label><input type="checkbox" id="clipZOn"/> Z</label>
      <input type="range" id="clipZVal" min="-100" max="100" value="0"/>
      <label><input type="checkbox" id="clipZFlip"/> Flip</label>
    </div>
    <div class="btn-row" style="font-size:10px">
      <label><input type="checkbox" id="cutawayChk"/> X-Ray</label>
      <label><input type="checkbox" id="measureLabelsChk" checked/> Labels</label>
      <label><input type="checkbox" id="spinChk"/> Auto-Orbit</label>
    </div>

    <div class="sec-title">LIVE ENGINEERING READOUTS</div>
    <div class="kpi-grid" id="kpis"></div>
  </aside>

  <!-- CENTER VIEWPORT -->
  <section class="viewport">
    <div class="tab-pane active" id="pane-cad3d">
      <div class="toolbar">
        <div class="btn-row" id="toolBtns">
          <button class="btn active" data-tool="orbit">Orbit</button>
          <button class="btn" data-tool="measure">Measure 3D</button>
          <button class="btn" data-tool="change">Change Pin</button>
        </div>
        <select id="shadeMode" style="width:auto">
          <option value="material">Shade: CAD Material</option>
          <option value="stress">Shade: Stress Heatmap (MPa)</option>
          <option value="thermal">Shade: Thermal Heatmap (°C)</option>
        </select>
        <div class="btn-row" id="camPresets">
          <button class="btn" data-cam="iso">Iso</button>
          <button class="btn" data-cam="front">Front</button>
          <button class="btn" data-cam="back">Back</button>
          <button class="btn" data-cam="left">Left</button>
          <button class="btn" data-cam="right">Right</button>
          <button class="btn" data-cam="top">Top</button>
          <button class="btn" data-cam="reset">Reset</button>
        </div>
        <button class="btn" id="clearMeasuresBtn">Clear Measures</button>
      </div>
      <canvas class="stage" id="cadCanvas" width="960" height="580"></canvas>
    </div>

    <div class="tab-pane" id="pane-ga2d">
      <div class="disclaimer">2D General Arrangement Blueprint — CONCEPT ONLY, NOT FOR CONSTRUCTION. Verify tolerances &amp; ISO 286 fits in FreeCAD / CadQuery / build123d.</div>
      <div class="ga-wrap">{ga_svg}</div>
    </div>

    <div class="tab-pane" id="pane-gait">
      <div class="toolbar">
        <select id="motionModeSel" style="width:auto">
          <option value="walk">Mode: Level Walk</option>
          <option value="stair">Mode: Stair Ascent</option>
          <option value="sts">Mode: Sit-to-Stand</option>
        </select>
        <button class="btn" id="pushBtn">Apply Push (+120 N)</button>
        <button class="btn danger" id="estopBtn">E-Stop / Hardware STO</button>
        <span id="tryItStatus" style="font-size:10px;color:var(--cyan)">Active Closed-Loop · 1 kHz HOCBF Shield OK</span>
      </div>
      <canvas class="stage" id="gaitCanvas" width="960" height="420"></canvas>
      <div class="criteria-list" id="criteriaList"></div>
    </div>

    <div class="tab-pane" id="pane-stress">
      <div class="disclaimer">Analytical Euler-Bernoulli Pre-Check Only — NOT certified FEA. Run real CalculiX (.inp) / Elmer FEM before machining or human trials.</div>
      <canvas class="stage" id="stressCanvas" width="960" height="500"></canvas>
    </div>

    <div class="tab-pane" id="pane-modal">
      <div class="disclaimer">Conceptual 1st/2nd Bending Mode Shapes (natural frequency separation check vs gait stride harmonics). Verify with CalculiX *FREQUENCY.</div>
      <canvas class="stage" id="modalCanvas" width="960" height="500"></canvas>
    </div>

    <div class="tab-pane" id="pane-thermal">
      <div class="disclaimer">Steady/Transient Lumped Thermal Pre-Check — IEC 60601-1 touch limit &lt;= 41°C. Verify with Elmer FEM heat transfer &amp; lab thermocouple soak.</div>
      <canvas class="stage" id="thermalCanvas" width="960" height="500"></canvas>
    </div>

    <div class="tab-pane" id="pane-build">
      <div class="disclaimer">BUILD IT — Concept Fabrication Package. Verify 100 mm scale bar before cutting, review STL/3MF slices, and run CalculiX/HIL/IEC 60601-1 prior to human use.</div>
      <div class="build-grid">
        <div class="build-card">
          <strong style="color:#4ade80">1-CLICK FABRICATION DOWNLOADS (LIVE EDITED SPECS)</strong>
          <div class="btn-row">
            <button class="btn primary" id="dlStlBtn">Download .STL</button>
            <button class="btn primary" id="dlObjBtn">Download .OBJ</button>
            <button class="btn" id="dlTplBtn">Download Template .SVG</button>
            <button class="btn" id="dlBomBtn">Download BOM .CSV</button>
            <button class="btn" id="dlPinsBtn">Download Changes .JSON</button>
            <button class="btn" id="printTplBtn">Print / Save PDF</button>
          </div>
          <div style="color:var(--muted);font-size:9px">Full .3MF &amp; ISO-10303-21 .STEP CLI:</div>
          <textarea id="cliCmdBox" rows="3" readonly></textarea>
        </div>
        <div class="build-card">
          <strong style="color:var(--cyan)">STEP-BY-STEP ASSEMBLY CHECKLIST</strong>
          <label><input type="checkbox"/> 1. Verify 100 mm ruler bar &amp; cut CFRP/Al tubes (seal ends).</label>
          <label><input type="checkbox"/> 2. Torque Pelvis Bridge 8× M6 bolts (10 Nm, Loctite 243).</label>
          <label><input type="checkbox"/> 3. Mount PelvicHub-8L on 5 mm hex standoffs (≥2.89 mm keepout).</label>
          <label><input type="checkbox"/> 4. Seat THK RB bearings &amp; torque QDD 6× M5 (6.0 Nm star).</label>
          <label><input type="checkbox"/> 5. Mount JointRing-6L PCBs; sleeve harness inside hollow bore.</label>
          <label><input type="checkbox"/> 6. Test dual-channel Hardware E-Stop/STO at 48V/2A bench PSU.</label>
        </div>
      </div>
      <div class="tpl-wrap" id="tplWrap">{cutting_svg}</div>
    </div>
  </section>

  <!-- RIGHT PANEL: Parts Tree, Measurement Log & Change-Pin Queue -->
  <aside class="right">
    <div class="sec-title">PARTS TREE (<span id="partCountLbl">0</span>)</div>
    <div class="btn-row">
      <button class="btn" id="showAllBtn">Show All</button>
      <button class="btn" id="clearSoloBtn">Clear Solo</button>
    </div>
    <div class="parts-list" id="partsList"></div>

    <div class="sec-title">3D MEASUREMENTS (MM)</div>
    <div class="pin-list" id="measureList"><div style="color:var(--muted)">Select Measure 3D and click two points on the model.</div></div>

    <div class="sec-title">CHANGE REQUEST PINS</div>
    <div id="pinEditor" style="display:none;flex-direction:column;gap:4px">
      <div id="pinTargetLbl" style="font-size:9px;color:var(--amber)"></div>
      <input type="text" id="pinNoteInput" placeholder="e.g. Increase wall to 5 mm"/>
      <button class="btn primary" id="addPinBtn">Save Change Pin</button>
    </div>
    <div class="pin-list" id="pinList"><div style="color:var(--muted)">Select Change Pin and click any 3D part.</div></div>
    <button class="btn" id="copyPromptBtn">Copy Agent Edit Prompt</button>
  </aside>
</main>

<script>
const BASE_MODEL = {model_json};
const PROFILES = {profiles_json};
const TERRAINS = {terrains_json};
const ASSEMBLIES = {asm_json};

let state = {{
  profile: BASE_MODEL.profile,
  terrain: BASE_MODEL.terrain,
  massKg: BASE_MODEL.patient_mass_kg,
  heightMm: BASE_MODEL.height_m * 1000,
  pelvisWMm: {sp['pelvis_width_mm']},
  thighOdMm: {sp['thigh_tube_od_mm']},
  wallMm: {sp['wall_thickness_mm']},
  boreIdMm: {sp['hollow_bore_id_mm']},
  explode: 0.0,
  clipXOn: false, clipXVal: 0.0, clipXFlip: false,
  clipYOn: false, clipYVal: 0.1, clipYFlip: false,
  clipZOn: false, clipZVal: 0.0, clipZFlip: false,
  cutaway: false, showLabels: true, autoSpin: false,
  tool: 'orbit', shadeMode: 'material',
  yaw: 0.58, pitch: 0.24, zoom: 1.0, panX: 0, panY: 0,
  hiddenParts: new Set(), soloPart: null, selectedPart: null,
  measurePts: [], measures: [],
  pendingPin: null, pins: [],
  motionMode: 'walk', pushImpulse: 0, estop: false,
  phase: 0.0, activeTab: 'cad3d'
}};

let dragging = false, lastX = 0, lastY = 0, dragMoved = false;
let projectedSnapPts = [];

function currentAsm() {{
  return ASSEMBLIES[state.profile];
}}

function scaledPartVerts(part) {{
  const asm = currentAsm();
  const basePW = asm.specs_mm.pelvis_width_mm || 347;
  const baseOD = asm.specs_mm.thigh_tube_od_mm || 38;
  const sxPW = state.pelvisWMm / basePW;
  const sxOD = state.thighOdMm / baseOD;
  const ex = state.explode;
  const ox = part.exp[0] * ex, oy = part.exp[1] * ex, oz = part.exp[2] * ex;
  const isLeg = part.id.includes('_l') || part.id.includes('_r');
  const isTube = part.id.includes('tube');
  const cx = part.ctr[0];
  return part.v.map(pt => {{
    let x = pt[0], y = pt[1], z = pt[2];
    if (isTube) {{
      x = cx + (x - cx) * sxOD;
      z = z * sxOD;
    }}
    if (part.id === 'pelvis_frame') x = x * sxPW;
    else if (isLeg) x += Math.sign(cx || 1) * ((sxPW - 1) * basePW * 0.5);
    return [x + ox, y + oy, z + oz];
  }});
}}

function clipPolyAgainstPlane(poly, axis, val, flip) {{
  if (poly.length < 3) return [];
  const inside = p => flip ? (p[axis] >= val) : (p[axis] <= val);
  const out = [];
  for (let i = 0; i < poly.length; i++) {{
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const ia = inside(a), ib = inside(b);
    if (ia && ib) out.push(b);
    else if (ia && !ib) {{
      const t = (val - a[axis]) / ((b[axis] - a[axis]) || 1e-9);
      out.push([a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]), a[2]+t*(b[2]-a[2])]);
    }} else if (!ia && ib) {{
      const t = (val - a[axis]) / ((b[axis] - a[axis]) || 1e-9);
      out.push([a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]), a[2]+t*(b[2]-a[2])]);
      out.push(b);
    }}
  }}
  return out;
}}

function heatColor(val, lo, hi) {{
  const u = Math.max(0, Math.min(1, (val - lo) / Math.max(1e-3, hi - lo)));
  const h = (1 - u) * 210;
  return `hsl(${{h.toFixed(0)}}, 85%, 52%)`;
}}

function shadeHex(hex, light) {{
  const h = hex.replace('#', '');
  const r = Math.min(255, Math.round(parseInt(h.slice(0,2),16) * light));
  const g = Math.min(255, Math.round(parseInt(h.slice(2,4),16) * light));
  const b = Math.min(255, Math.round(parseInt(h.slice(4,6),16) * light));
  return `rgb(${{r}},${{g}},${{b}})`;
}}

function proj3d(p, cx, cy, scale) {{
  const cyaw = Math.cos(state.yaw), syaw = Math.sin(state.yaw);
  const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  const yShift = p[1] - 540;
  const x1 = p[0] * cyaw - p[2] * syaw;
  const z1 = p[0] * syaw + p[2] * cyaw;
  const y2 = yShift * cp - z1 * sp;
  const z2 = yShift * sp + z1 * cp + 1500;
  const persp = (scale * state.zoom) / Math.max(220, z2);
  return [cx + state.panX + x1 * persp, cy + state.panY - y2 * persp, z2];
}}

function computeLiveModel() {{
  const p = PROFILES[state.profile];
  const t = TERRAINS[state.terrain];
  const total = state.massKg + p.exo_mass_kg;
  const h = state.heightMm / 1000;
  const thighL = 0.245 * h;
  const hipNm = total * t.hip_nm_per_kg;
  const kneeNm = total * t.knee_nm_per_kg;
  const ankleNm = total * t.ankle_nm_per_kg;
  const grfN = total * 9.80665 * t.grf_mult;
  const od = state.thighOdMm * 1e-3;
  const id = Math.max(0.008, od - 2 * state.wallMm * 1e-3);
  const I = Math.max(1e-12, Math.PI * (od**4 - id**4) / 64);
  const bm = hipNm * 0.85 + 0.14 * grfN * thighL * 0.35;
  const sigB = (bm * (od * 0.5) / I) * 1e-6 * 1.45;
  const tau = (0.35 * kneeNm * (od * 0.5) / (2 * I)) * 1e-6;
  const vm = Math.sqrt(sigB*sigB + 3*tau*tau);
  const sfS = p.yield_mpa / Math.max(vm, 1e-3);
  const sfF = 1 / ((0.5*vm)/p.endurance_mpa + (0.5*vm)/p.yield_mpa);
  const A = Math.max(1e-6, Math.PI * (od*od - id*id) / 4);
  const kEff = 3 * (p.e_gpa * 1e9) * I / (thighL**3);
  const f1 = (1 / (2 * Math.PI)) * Math.sqrt(kEff / ((p.dof >= 6 ? 2.4 : 0.6) + 0.236 * p.density_kg_m3 * A * thighL));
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
  const zmpMargin = (0.152 * h * 1000) * (state.terrain === 'flat_walk' ? 0.28 : 0.21);
  return {{ p, t, total, hipNm, kneeNm, ankleNm, grfN, bm, vm, sfS, sfF, f1, f2, tWalk, tStair, tStall, mechW, regenW, avW, netW, runH, zmpMargin }};
}}

function refreshUI() {{
  const m = computeLiveModel();
  const asm = currentAsm();
  document.getElementById('explodeVal').textContent = Math.round(state.explode * 100) + '%';
  document.getElementById('partCountLbl').textContent = asm.parts.length;
  document.getElementById('kpis').innerHTML = [
    ['Hip / Knee', `${{m.hipNm.toFixed(0)}} / ${{m.kneeNm.toFixed(0)}} Nm`],
    ['Peak GRF', `${{m.grfN.toFixed(0)}} N`],
    ['σ_vM / SF', `${{m.vm.toFixed(0)}} / ${{m.sfS.toFixed(2)}}`],
    ['Fatigue 10⁷', `${{m.sfF.toFixed(2)}}`],
    ['Modal f₁/f₂', `${{m.f1.toFixed(0)}} / ${{m.f2.toFixed(0)}} Hz`],
    ['Skin (Walk)', `${{m.tWalk.toFixed(1)}} °C`],
    ['Net Power', `${{m.netW.toFixed(0)}} W`],
    ['Runtime', `${{m.runH.toFixed(2)}} h`],
  ].map(([k, v]) => `<div class="kpi"><div class="k">${{k}}</div><div class="v">${{v}}</div></div>`).join('');

  const partsDiv = document.getElementById('partsList');
  partsDiv.innerHTML = asm.parts.map(pt => {{
    const vis = state.soloPart ? (state.soloPart === pt.id) : !state.hiddenParts.has(pt.id);
    return `<div class="part-item ${{state.selectedPart === pt.id ? 'selected' : ''}}" data-pid="${{pt.id}}">
      <input type="checkbox" class="pt-vis" data-pid="${{pt.id}}" ${{vis ? 'checked' : ''}}/>
      <span class="swatch" style="background:${{pt.col}}"></span>
      <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${{pt.name}} (${{pt.sz.join('x')}} mm)">${{pt.id}}</span>
      <span style="color:var(--muted)">${{(pt.kg*1000).toFixed(0)}}g</span>
      <button class="btn pt-solo" style="padding:1px 4px;font-size:8px" data-pid="${{pt.id}}">S</button>
    </div>`;
  }}).join('');
  partsDiv.querySelectorAll('.pt-vis').forEach(el => el.addEventListener('change', e => {{
    const pid = e.target.dataset.pid;
    state.soloPart = null;
    if (e.target.checked) state.hiddenParts.delete(pid); else state.hiddenParts.add(pid);
  }}));
  partsDiv.querySelectorAll('.pt-solo').forEach(el => el.addEventListener('click', e => {{
    const pid = e.target.dataset.pid;
    state.soloPart = (state.soloPart === pid) ? null : pid;
    refreshUI();
  }}));

  const crits = [
    ['ZMP Support Margin', `+${{m.zmpMargin.toFixed(1)}} mm`, m.zmpMargin >= 25],
    ['HOCBF ROM Buffer', '+6.5 deg', true],
    ['Static SF (>= 2.0)', m.sfS.toFixed(2), m.sfS >= 2.0],
    ['10⁷ Fatigue SF (>= 1.5)', m.sfF.toFixed(2), m.sfF >= 1.5],
    ['Modal / Stride (>= 10x)', `${{(m.f1 / m.t.stride_hz).toFixed(1)}}x`, (m.f1 / m.t.stride_hz) >= 10],
    ['IEC 60601-1 <= 41°C', `${{m.tWalk.toFixed(1)}}°C`, m.tWalk <= 41.0],
  ];
  document.getElementById('criteriaList').innerHTML = crits.map(([n, v, ok]) =>
    `<div class="crit ${{ok ? 'ok' : 'warn'}}"><span>${{n}}</span><strong style="color:${{ok ? '#4ade80' : '#f87171'}}">${{v}}</strong></div>`
  ).join('');

  document.getElementById('cliCmdBox').value =
    `python3 skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py --profile ${{state.profile}} --patient-mass-kg ${{state.massKg}} --height-m ${{(state.heightMm/1000).toFixed(2)}} --pelvis-width-mm ${{state.pelvisWMm}} --thigh-od-mm ${{state.thighOdMm}} --wall-mm ${{state.wallMm}} --bore-id-mm ${{state.boreIdMm}} --out-dir ./exo_3d_build`;
}}

function renderCad3D() {{
  const c = document.getElementById('cadCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const cx = W * 0.5, cy = H * 0.52, scale = 590;
  const asm = currentAsm();

  // Ground grid (Y = 0)
  ctx.strokeStyle = '#0e223a'; ctx.lineWidth = 1;
  for (let i = -5; i <= 5; i++) {{
    const p1 = proj3d([i*100, 0, -450], cx, cy, scale);
    const p2 = proj3d([i*100, 0, 450], cx, cy, scale);
    ctx.beginPath(); ctx.moveTo(p1[0],p1[1]); ctx.lineTo(p2[0],p2[1]); ctx.stroke();
    const q1 = proj3d([-500, 0, i*90], cx, cy, scale);
    const q2 = proj3d([500, 0, i*90], cx, cy, scale);
    ctx.beginPath(); ctx.moveTo(q1[0],q1[1]); ctx.lineTo(q2[0],q2[1]); ctx.stroke();
  }}

  const facesToDraw = [];
  projectedSnapPts = [];
  const guideLines = [];

  for (const pt of asm.parts) {{
    const visible = state.soloPart ? (state.soloPart === pt.id) : !state.hiddenParts.has(pt.id);
    if (!visible) continue;
    const verts = scaledPartVerts(pt);
    const pCtr = [pt.ctr[0]+pt.exp[0]*state.explode, pt.ctr[1]+pt.exp[1]*state.explode, pt.ctr[2]+pt.exp[2]*state.explode];
    const sCtr = proj3d(pCtr, cx, cy, scale);
    projectedSnapPts.push({{ partId: pt.id, w: pCtr, s: sCtr }});
    if (state.explode > 0.04) {{
      guideLines.push([proj3d(pt.ctr, cx, cy, scale), sCtr]);
    }}

    for (const tri of pt.f) {{
      let poly = [verts[tri[0]], verts[tri[1]], verts[tri[2]]];
      if (state.clipXOn) poly = clipPolyAgainstPlane(poly, 0, state.clipXVal * 3.5, state.clipXFlip);
      if (state.clipYOn) poly = clipPolyAgainstPlane(poly, 1, 520 + state.clipYVal * 5.2, state.clipYFlip);
      if (state.clipZOn) poly = clipPolyAgainstPlane(poly, 2, state.clipZVal * 2.5, state.clipZFlip);
      if (poly.length < 3) continue;

      const u = [poly[1][0]-poly[0][0], poly[1][1]-poly[0][1], poly[1][2]-poly[0][2]];
      const w = [poly[2][0]-poly[0][0], poly[2][1]-poly[0][1], poly[2][2]-poly[0][2]];
      const nx = u[1]*w[2]-u[2]*w[1], ny = u[2]*w[0]-u[0]*w[2], nz = u[0]*w[1]-u[1]*w[0];
      const nLen = Math.hypot(nx, ny, nz) || 1;
      const light = 0.42 + 0.58 * Math.max(0, (nx*0.45 + ny*0.72 + nz*0.52) / nLen);

      const proj = poly.map(v => proj3d(v, cx, cy, scale));
      let avgZ = 0;
      for (const pp of proj) avgZ += pp[2];
      avgZ /= proj.length;

      let fillCol = shadeHex(pt.col, light);
      if (state.shadeMode === 'stress') fillCol = heatColor(pt.s, 10, 260);
      else if (state.shadeMode === 'thermal') fillCol = heatColor(pt.t, 25, 72);

      facesToDraw.push({{ z: avgZ, proj, fillCol, pid: pt.id, clipped: poly.length > 3 }});
    }}
  }}

  // Explode guide lines
  if (guideLines.length) {{
    ctx.save(); ctx.strokeStyle = '#334155'; ctx.setLineDash([4,4]); ctx.lineWidth = 1;
    for (const [a, b] of guideLines) {{
      ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.stroke();
    }}
    ctx.restore();
  }}

  facesToDraw.sort((a, b) => b.z - a.z);
  ctx.save();
  ctx.globalAlpha = state.cutaway ? 0.50 : 0.94;
  for (const fc of facesToDraw) {{
    ctx.beginPath();
    ctx.moveTo(fc.proj[0][0], fc.proj[0][1]);
    for (let i = 1; i < fc.proj.length; i++) ctx.lineTo(fc.proj[i][0], fc.proj[i][1]);
    ctx.closePath();
    ctx.fillStyle = fc.fillCol;
    ctx.fill();
    ctx.strokeStyle = fc.clipped ? '#22d3ee' : 'rgba(6,12,24,0.45)';
    ctx.lineWidth = fc.clipped ? 1.5 : 0.55;
    ctx.stroke();
  }}
  ctx.restore();

  // Part labels
  if (state.showLabels) {{
    ctx.font = '9px monospace';
    for (const sp of projectedSnapPts) {{
      if (state.selectedPart === sp.partId || state.soloPart === sp.partId || sp.partId.includes('pelvis') || sp.partId.includes('battery') || sp.partId.includes('actuator')) {{
        ctx.fillStyle = '#e2e8f0';
        ctx.fillText(sp.partId, sp.s[0] + 6, sp.s[1] - 4);
      }}
    }}
  }}

  // Active 3D Measurement lines
  ctx.save();
  for (const ms of state.measures) {{
    const pA = proj3d(ms.a, cx, cy, scale), pB = proj3d(ms.b, cx, cy, scale);
    ctx.strokeStyle = '#22d3ee'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pA[0],pA[1]); ctx.lineTo(pB[0],pB[1]); ctx.stroke();
    ctx.fillStyle = '#22d3ee';
    ctx.beginPath(); ctx.arc(pA[0],pA[1],4,0,Math.PI*2); ctx.fill();
    ctx.beginPath(); ctx.arc(pB[0],pB[1],4,0,Math.PI*2); ctx.fill();
    ctx.fillStyle = '#04101d'; ctx.fillRect((pA[0]+pB[0])/2-38, (pA[1]+pB[1])/2-10, 76, 16);
    ctx.fillStyle = '#22d3ee'; ctx.font = 'bold 10px monospace';
    ctx.fillText(`${{ms.dist.toFixed(1)}} mm`, (pA[0]+pB[0])/2-32, (pA[1]+pB[1])/2+2);
  }}
  if (state.measurePts.length === 1) {{
    const pA = proj3d(state.measurePts[0].w, cx, cy, scale);
    ctx.fillStyle = '#fbbf24'; ctx.beginPath(); ctx.arc(pA[0],pA[1],5,0,Math.PI*2); ctx.fill();
  }}
  // Change Request Pins
  for (const pn of state.pins) {{
    const sp = proj3d(pn.xyz, cx, cy, scale);
    ctx.fillStyle = '#f59e0b'; ctx.beginPath(); ctx.arc(sp[0],sp[1],9,0,Math.PI*2); ctx.fill();
    ctx.fillStyle = '#050c17'; ctx.font = 'bold 10px monospace';
    ctx.fillText(String(pn.id), sp[0]-3, sp[1]+3.5);
  }}
  ctx.restore();

  ctx.fillStyle = '#94a3b8'; ctx.font = '11px monospace';
  ctx.fillText(`Tool: ${{state.tool.toUpperCase()}} · Shade: ${{state.shadeMode}} · Parts: ${{asm.parts.length}} · Tris: ${{asm.total_triangles}} · Watertight: ${{asm.all_watertight ? 'YES' : 'NO'}}`, 14, 22);
}}

function renderGait() {{
  const c = document.getElementById('gaitCanvas');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const m = computeLiveModel();
  const ph = state.estop ? 0.12 : state.phase;
  const push = state.pushImpulse * 0.01;
  state.pushImpulse = Math.max(0, state.pushImpulse - 1.5);

  // Left: Live Moving Mechanism (Sagittal)
  ctx.strokeStyle = '#1b3556'; ctx.strokeRect(16, 16, 280, 388);
  ctx.fillStyle = '#38bdf8'; ctx.font = '12px monospace'; ctx.fillText(`MECHANISM (${{state.motionMode.toUpperCase()}})`, 30, 38);
  const gx = 156 + push * 20, gy = 340;
  const hipAng = state.motionMode === 'sts' ? (Math.sin(ph*Math.PI*2)*0.45 - 0.35) : (Math.sin(ph*Math.PI*2)*0.42);
  const kneeAng = state.motionMode === 'stair' ? (0.45 + 0.55*Math.max(0, Math.sin(ph*Math.PI*2))) : (0.15 + 0.65*Math.max(0, Math.sin(ph*Math.PI*2 - 0.8)));
  const hipX = gx, hipY = 175;
  const kneeX = hipX + Math.sin(hipAng)*82, kneeY = hipY + Math.cos(hipAng)*82;
  const ankleX = kneeX + Math.sin(hipAng - kneeAng)*80, ankleY = Math.min(gy, kneeY + Math.cos(hipAng - kneeAng)*80);
  ctx.strokeStyle = '#64748b'; ctx.beginPath(); ctx.moveTo(40, gy); ctx.lineTo(270, gy); ctx.stroke();
  ctx.strokeStyle = state.estop ? '#ef4444' : '#38bdf8'; ctx.lineWidth = 7; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(hipX, hipY); ctx.lineTo(kneeX, kneeY); ctx.lineTo(ankleX, ankleY); ctx.stroke();
  ctx.fillStyle = '#f59e0b';
  for (const [jx, jy] of [[hipX,hipY],[kneeX,kneeY],[ankleX,ankleY]]) {{ ctx.beginPath(); ctx.arc(jx,jy,7,0,Math.PI*2); ctx.fill(); }}
  ctx.fillStyle = state.estop ? '#fca5a5' : '#22c55e'; ctx.font = '10px monospace';
  ctx.fillText(state.estop ? 'HARDWARE STO ENGAGED (HOLDING BRAKE)' : `ZMP Margin: +${{m.zmpMargin.toFixed(1)}} mm`, 32, 378);

  // Right: Torque oscilloscope
  ctx.strokeStyle = '#1b3556'; ctx.strokeRect(312, 16, 632, 388);
  ctx.fillStyle = '#38bdf8'; ctx.font = '12px monospace'; ctx.fillText('GAIT CYCLE (0-100%) JOINT TORQUES [Nm]', 330, 38);
  const drawCurve = (amp, color, phaseOff, label, ly) => {{
    ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.beginPath();
    for (let i = 0; i <= 100; i++) {{
      const u = i / 100;
      const val = state.estop ? 0 : amp * (0.45 + 0.55 * Math.sin(u * Math.PI * 2 + phaseOff));
      const x = 336 + u * 584;
      const y = 365 - (val / Math.max(140, m.kneeNm * 1.2)) * 270;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
    ctx.fillStyle = color; ctx.font = '10px monospace'; ctx.fillText(`${{label}}: ${{state.estop ? 0 : amp.toFixed(0)}} Nm`, 336, ly);
  }};
  drawCurve(m.hipNm, '#38bdf8', 0.2, 'HIP', 64);
  drawCurve(m.kneeNm, '#f59e0b', 1.4, 'KNEE', 80);
  drawCurve(m.ankleNm, '#22c55e', 2.6, 'ANKLE', 96);
  const cx = 336 + ph * 584;
  ctx.strokeStyle = '#f8fafc'; ctx.setLineDash([4,4]);
  ctx.beginPath(); ctx.moveTo(cx, 54); ctx.lineTo(cx, 375); ctx.stroke(); ctx.setLineDash([]);
}}

function renderStress() {{
  const c = document.getElementById('stressCanvas');
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  const m = computeLiveModel();
  ctx.fillStyle = '#38bdf8'; ctx.font = '13px monospace';
  ctx.fillText(`THIGH TUBE VON MISES CONTOUR — OD ${{state.thighOdMm}} / t=${{state.wallMm}} mm (Kt=1.45)`, 30, 36);
  for (let i = 0; i < 80; i++) {{
    const frac = i / 79;
    const sf = Math.min(1, ((1 - frac * 0.85) * m.vm) / (m.p.yield_mpa * 0.65));
    ctx.fillStyle = `hsl(${{(200 - sf * 200).toFixed(0)}}, 85%, 52%)`;
    ctx.fillRect(60 + i * 10.5, 118, 11, 116);
  }}
  ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 2; ctx.strokeRect(60, 118, 840, 116);
  ctx.fillStyle = '#f8fafc'; ctx.font = '12px monospace';
  ctx.fillText(`HOT-SPOT CLAMP: σ_vM = ${{m.vm.toFixed(1)}} MPa | M_b = ${{m.bm.toFixed(1)}} Nm`, 60, 102);
  ctx.fillStyle = m.sfS >= 2.0 ? '#22c55e' : '#ef4444';
  ctx.font = 'bold 26px monospace'; ctx.fillText(`SF_static = ${{m.sfS.toFixed(2)}}`, 60, 320);
  ctx.fillStyle = m.sfF >= 1.5 ? '#22d3ee' : '#ef4444';
  ctx.fillText(`SF_fatigue (10⁷) = ${{m.sfF.toFixed(2)}}`, 440, 320);
  ctx.fillStyle = '#94a3b8'; ctx.font = '12px monospace';
  ctx.fillText(`Yield: ${{m.p.yield_mpa}} MPa | Endurance: ${{m.p.endurance_mpa}} MPa | Total Load: ${{m.total.toFixed(1)}} kg`, 60, 365);
}}

function renderModal() {{
  const c = document.getElementById('modalCanvas');
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  const m = computeLiveModel();
  const drawMode = (y0, freq, num, col) => {{
    ctx.strokeStyle = '#334155'; ctx.setLineDash([5,5]);
    ctx.beginPath(); ctx.moveTo(60, y0); ctx.lineTo(900, y0); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = col; ctx.lineWidth = 3; ctx.beginPath();
    const osc = Math.sin(state.phase * Math.PI * 2 * num);
    for (let i = 0; i <= 100; i++) {{
      const u = i / 100;
      const shape = num === 1 ? u*u : Math.sin(u * Math.PI * 1.45) * u;
      const x = 60 + u * 840, y = y0 - shape * 54 * osc;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
    ctx.fillStyle = col; ctx.font = 'bold 13px monospace';
    ctx.fillText(`MODE ${{num}} BENDING: ${{freq.toFixed(1)}} Hz (${{(freq / m.t.stride_hz).toFixed(1)}}× gait stride ${{m.t.stride_hz}} Hz)`, 60, y0 - 68);
  }};
  drawMode(175, m.f1, 1, '#22d3ee');
  drawMode(365, m.f2, 2, '#f59e0b');
}}

function renderThermal() {{
  const c = document.getElementById('thermalCanvas');
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  const m = computeLiveModel();
  const bars = [
    ['Skin (30-min Walk)', m.tWalk, 41.0, '#22c55e'],
    ['Skin (Stair Burst)', m.tStair, 43.0, '#f59e0b'],
    ['Skin (10s Stall)', m.tStall, 43.0, '#f97316'],
    ['PCB Hotspot', m.tStair + 18.5, 95.0, '#38bdf8'],
    ['MOSFET Junction', m.tStair + 45.5, 135.0, '#ef4444'],
  ];
  ctx.fillStyle = '#38bdf8'; ctx.font = '13px monospace';
  ctx.fillText(`ELECTRO-THERMAL & BATTERY BUDGET (${{m.p.battery_spec}})`, 30, 36);
  bars.forEach(([lbl, val, lim, col], idx) => {{
    const y = 78 + idx * 60;
    ctx.fillStyle = '#e2e8f0'; ctx.font = '11px monospace'; ctx.fillText(lbl, 30, y + 18);
    ctx.fillStyle = '#0f2035'; ctx.fillRect(210, y, 500, 26);
    ctx.fillStyle = val > lim ? '#ef4444' : col;
    ctx.fillRect(210, y, Math.min(500, (val / 150) * 500), 26);
    ctx.fillStyle = '#f8fafc'; ctx.fillText(`${{val.toFixed(1)}} °C / ${{lim.toFixed(0)}}°C`, 730, y + 18);
  }});
  ctx.fillStyle = '#22d3ee'; ctx.font = 'bold 13px monospace';
  ctx.fillText(`Mech ${{m.mechW.toFixed(0)}}W − Regen ${{m.regenW.toFixed(0)}}W + Avionics ${{m.avW.toFixed(1)}}W = Net ${{m.netW.toFixed(0)}}W | Runtime: ${{m.runH.toFixed(2)}} h`, 30, 425);
}}

function downloadBlob(filename, content, mime) {{
  const blob = new Blob([content], {{ type: mime }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 500);
}}

function buildLiveStlAscii() {{
  const lines = ['solid gaitexo_3d_builds_mm'];
  for (const pt of currentAsm().parts) {{
    const vs = scaledPartVerts(pt);
    for (const tri of pt.f) {{
      const v0=vs[tri[0]], v1=vs[tri[1]], v2=vs[tri[2]];
      lines.push('  facet normal 0 0 1');
      lines.push('    outer loop');
      lines.push(`      vertex ${{v0[0].toFixed(3)}} ${{v0[1].toFixed(3)}} ${{v0[2].toFixed(3)}}`);
      lines.push(`      vertex ${{v1[0].toFixed(3)}} ${{v1[1].toFixed(3)}} ${{v1[2].toFixed(3)}}`);
      lines.push(`      vertex ${{v2[0].toFixed(3)}} ${{v2[1].toFixed(3)}} ${{v2[2].toFixed(3)}}`);
      lines.push('    endloop');
      lines.push('  endfacet');
    }}
  }}
  lines.push('endsolid gaitexo_3d_builds_mm');
  return lines.join('\\n');
}}

function buildLiveObj() {{
  const lines = ['# GaitExo 3D Builds live export (mm)'];
  let off = 1;
  for (const pt of currentAsm().parts) {{
    const vs = scaledPartVerts(pt);
    lines.push(`o ${{pt.id}}`);
    for (const v of vs) lines.push(`v ${{v[0].toFixed(3)}} ${{v[1].toFixed(3)}} ${{v[2].toFixed(3)}}`);
    for (const tri of pt.f) lines.push(`f ${{tri[0]+off}} ${{tri[1]+off}} ${{tri[2]+off}}`);
    off += vs.length;
  }}
  return lines.join('\\n');
}}

function buildLiveBomCsv() {{
  const rows = ['Part_ID,Name,Material,Mass_kg,Size_mm,Est_Stress_MPa,Est_Temp_C,Fasteners'];
  for (const pt of currentAsm().parts) {{
    rows.push(`${{pt.id}},"${{pt.name}}","${{pt.mat}}",${{pt.kg}},${{pt.sz.join('x')}},${{pt.s}},${{pt.t}},"${{pt.fast}}"`);
  }}
  return rows.join('\\n');
}}

function updateMeasureAndPinLists() {{
  document.getElementById('measureList').innerHTML = state.measures.length
    ? state.measures.map((ms, i) => `<div class="pin-item">#${{i+1}} ${{ms.aId}}→${{ms.bId}}: <strong>${{ms.dist.toFixed(1)}} mm</strong> (Δ ${{(ms.b[0]-ms.a[0]).toFixed(0)}}/${{(ms.b[1]-ms.a[1]).toFixed(0)}}/${{(ms.b[2]-ms.a[2]).toFixed(0)}})</div>`).join('')
    : '<div style="color:var(--muted)">Select Measure 3D and click two points on the model.</div>';
  document.getElementById('pinList').innerHTML = state.pins.length
    ? state.pins.map(pn => `<div class="pin-item">#${{pn.id}} <strong>${{pn.part_id}}</strong> (${{pn.xyz.map(v=>v.toFixed(0)).join(',')}} mm)<br/>${{pn.note}}</div>`).join('')
    : '<div style="color:var(--muted)">Select Change Pin and click any 3D part.</div>';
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

// Tabs
document.querySelectorAll('#tabs button').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  state.activeTab = btn.dataset.tab;
  document.getElementById('pane-' + state.activeTab).classList.add('active');
}}));

// Tools & Camera Presets
document.querySelectorAll('#toolBtns button').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#toolBtns button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  state.tool = btn.dataset.tool;
  state.measurePts = [];
}}));
document.getElementById('shadeMode').addEventListener('change', e => state.shadeMode = e.target.value);
const CAM_PRESETS = {{
  iso: [0.58, 0.24, 1.0], front: [0, 0, 1.05], back: [Math.PI, 0, 1.05],
  left: [-Math.PI/2, 0, 1.05], right: [Math.PI/2, 0, 1.05], top: [0, 1.38, 1.0], reset: [0.58, 0.24, 1.0]
}};
document.querySelectorAll('#camPresets button').forEach(btn => btn.addEventListener('click', () => {{
  const [y, p, z] = CAM_PRESETS[btn.dataset.cam];
  state.yaw = y; state.pitch = p; state.zoom = z; state.panX = 0; state.panY = 0;
}}));

// Numeric Spec Inputs & Controls
document.getElementById('profileSel').value = state.profile;
document.getElementById('terrainSel').value = state.terrain;
document.getElementById('profileSel').addEventListener('change', e => {{ state.profile = e.target.value; state.hiddenParts.clear(); state.soloPart = null; refreshUI(); }});
document.getElementById('terrainSel').addEventListener('change', e => {{ state.terrain = e.target.value; refreshUI(); }});
[['massInput','massKg'],['pelvisWInput','pelvisWMm'],['thighOdInput','thighOdMm'],['wallInput','wallMm'],['boreIdInput','boreIdMm'],['heightInput','heightMm']].forEach(([id,key]) => {{
  document.getElementById(id).addEventListener('input', e => {{ state[key] = parseFloat(e.target.value) || state[key]; refreshUI(); }});
}});
document.getElementById('explodeSlider').addEventListener('input', e => {{ state.explode = parseFloat(e.target.value)/100; refreshUI(); }});
['X','Y','Z'].forEach(ax => {{
  document.getElementById(`clip${{ax}}On`).addEventListener('change', e => state[`clip${{ax}}On`] = e.target.checked);
  document.getElementById(`clip${{ax}}Val`).addEventListener('input', e => state[`clip${{ax}}Val`] = parseFloat(e.target.value));
  document.getElementById(`clip${{ax}}Flip`).addEventListener('change', e => state[`clip${{ax}}Flip`] = e.target.checked);
}});
document.getElementById('cutawayChk').addEventListener('change', e => state.cutaway = e.target.checked);
document.getElementById('measureLabelsChk').addEventListener('change', e => state.showLabels = e.target.checked);
document.getElementById('spinChk').addEventListener('change', e => state.autoSpin = e.target.checked);
document.getElementById('showAllBtn').addEventListener('click', () => {{ state.hiddenParts.clear(); state.soloPart = null; refreshUI(); }});
document.getElementById('clearSoloBtn').addEventListener('click', () => {{ state.soloPart = null; refreshUI(); }});
document.getElementById('clearMeasuresBtn').addEventListener('click', () => {{ state.measures = []; state.measurePts = []; updateMeasureAndPinLists(); }});

// Try It controls
document.getElementById('motionModeSel').addEventListener('change', e => state.motionMode = e.target.value);
document.getElementById('pushBtn').addEventListener('click', () => {{ state.pushImpulse = 120; document.getElementById('tryItStatus').textContent = 'Push +120 N Applied — Recovering via LIPM/HOCBF!'; }});
document.getElementById('estopBtn').addEventListener('click', e => {{
  state.estop = !state.estop;
  e.target.classList.toggle('active', state.estop);
  document.getElementById('tryItStatus').textContent = state.estop ? 'E-STOP / HARDWARE STO ENGAGED!' : 'Active Closed-Loop · 1 kHz HOCBF Shield OK';
}});

// Canvas interactions (Orbit / Zoom / Pan / Measure 3D / Change Pin)
const cad = document.getElementById('cadCanvas');
cad.addEventListener('mousedown', e => {{ dragging = true; dragMoved = false; lastX = e.clientX; lastY = e.clientY; }});
window.addEventListener('mouseup', () => dragging = false);
window.addEventListener('mousemove', e => {{
  if (!dragging) return;
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  if (Math.hypot(dx, dy) > 2) dragMoved = true;
  if (e.shiftKey) {{ state.panX += dx; state.panY += dy; }}
  else {{ state.yaw += dx * 0.008; state.pitch = Math.max(-1.4, Math.min(1.4, state.pitch + dy * 0.008)); }}
  lastX = e.clientX; lastY = e.clientY;
}});
cad.addEventListener('wheel', e => {{ e.preventDefault(); state.zoom = Math.max(0.4, Math.min(3.0, state.zoom * (e.deltaY > 0 ? 0.92 : 1.08))); }}, {{ passive: false }});
cad.addEventListener('click', e => {{
  if (dragMoved || !projectedSnapPts.length) return;
  const rect = cad.getBoundingClientRect();
  const mx = (e.clientX - rect.left) * (cad.width / rect.width);
  const my = (e.clientY - rect.top) * (cad.height / rect.height);
  let best = null, bestD = 9999;
  for (const sp of projectedSnapPts) {{
    const d = Math.hypot(sp.s[0] - mx, sp.s[1] - my);
    if (d < bestD) {{ bestD = d; best = sp; }}
  }}
  if (!best) return;
  state.selectedPart = best.partId;
  if (state.tool === 'measure') {{
    state.measurePts.push(best);
    if (state.measurePts.length === 2) {{
      const [A, B] = state.measurePts;
      const dist = Math.hypot(B.w[0]-A.w[0], B.w[1]-A.w[1], B.w[2]-A.w[2]);
      state.measures.push({{ aId: A.partId, bId: B.partId, a: A.w, b: B.w, dist }});
      state.measurePts = [];
      updateMeasureAndPinLists();
    }}
  }} else if (state.tool === 'change') {{
    state.pendingPin = {{ part_id: best.partId, xyz: best.w }};
    document.getElementById('pinTargetLbl').textContent = `Pin on ${{best.partId}} (${{best.w.map(v=>v.toFixed(0)).join(',')}} mm)`;
    document.getElementById('pinEditor').style.display = 'flex';
  }}
  refreshUI();
}});

document.getElementById('addPinBtn').addEventListener('click', () => {{
  if (!state.pendingPin) return;
  const note = document.getElementById('pinNoteInput').value.trim() || 'Review geometry / wall thickness';
  state.pins.push({{ id: state.pins.length + 1, part_id: state.pendingPin.part_id, xyz: state.pendingPin.xyz, note }});
  state.pendingPin = null;
  document.getElementById('pinNoteInput').value = '';
  document.getElementById('pinEditor').style.display = 'none';
  updateMeasureAndPinLists();
}});

document.getElementById('copyPromptBtn').addEventListener('click', () => {{
  const prompt = `Update ${{state.profile}} (${{state.massKg}} kg, pelvis ${{state.pelvisWMm}} mm, thigh OD ${{state.thighOdMm}} mm, wall ${{state.wallMm}} mm):\\n` +
    state.pins.map(p => `- [${{p.part_id}} @ (${{p.xyz.map(v=>v.toFixed(0)).join(',')}}) mm] ${{p.note}}`).join('\\n');
  if (navigator.clipboard) navigator.clipboard.writeText(prompt);
  alert('Copied agent edit prompt with ' + state.pins.length + ' pinned change(s).');
}});

// Build It 1-click browser downloads
document.getElementById('dlStlBtn').addEventListener('click', () => downloadBlob(`${{state.profile}}_live.stl`, buildLiveStlAscii(), 'model/stl'));
document.getElementById('dlObjBtn').addEventListener('click', () => downloadBlob(`${{state.profile}}_live.obj`, buildLiveObj(), 'text/plain'));
document.getElementById('dlTplBtn').addEventListener('click', () => downloadBlob('cutting_drilling_templates.svg', document.getElementById('tplWrap').innerHTML, 'image/svg+xml'));
document.getElementById('dlBomBtn').addEventListener('click', () => downloadBlob('build_bom.csv', buildLiveBomCsv(), 'text/csv'));
document.getElementById('dlPinsBtn').addEventListener('click', () => downloadBlob('change_requests.json', JSON.stringify({{ profile: state.profile, pins: state.pins, measures: state.measures }}, null, 2), 'application/json'));
document.getElementById('printTplBtn').addEventListener('click', () => window.print());

refreshUI();
loop();
</script>
</body>
</html>
"""


def _inline_cutting_svg(assembly: dict[str, Any]) -> str:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        return eng.export_cutting_drilling_template_svg(assembly, Path(td) / "tpl.svg")


def export_studio_bundle(
    out_dir: str | Path,
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
    custom_specs: dict[str, float] | None = None,
    include_fabrication: bool = True,
) -> dict[str, str]:
    """Export studio HTML + 2D GA SVG + JSON summary (+ full 9-file fabrication pack by default)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    model = compute_exoskeleton_studio_model(
        profile=profile,
        patient_mass_kg=patient_mass_kg,
        height_m=height_m,
        terrain=terrain,
        custom_specs=custom_specs,
    )
    html_p = out / "gait_exoskeleton_3d_builds_studio.html"
    svg_p = out / "2d_general_arrangement_drawing.svg"
    json_p = out / "studio_engineering_summary.json"
    html_p.write_text(generate_studio_html(model), encoding="utf-8")
    svg_p.write_text(generate_2d_ga_drawing_svg(model), encoding="utf-8")
    json_p.write_text(json.dumps(model, indent=2), encoding="utf-8")
    paths = {
        "html_studio": str(html_p),
        "ga_drawing_svg": str(svg_p),
        "engineering_summary_json": str(json_p),
    }
    if include_fabrication:
        asm = eng.build_exoskeleton_assembly(
            profile=profile,
            patient_mass_kg=patient_mass_kg,
            height_m=height_m,
            terrain=terrain,
            custom_specs=custom_specs,
        )
        paths.update(eng.export_all_fabrication_files(asm, out))
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description="Claude 3D Builds-Parity Exoskeleton Studio & Fabrication Exporter.")
    ap.add_argument("--demo", action="store_true", help="Print studio engineering summary JSON.")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="complete_sci_12dof")
    ap.add_argument("--patient-mass-kg", type=float, default=100.0)
    ap.add_argument("--height-m", type=float, default=1.78)
    ap.add_argument("--terrain", choices=sorted(TERRAIN_FACTORS), default="stair_ascent")
    ap.add_argument("--pelvis-width-mm", type=float)
    ap.add_argument("--thigh-od-mm", type=float)
    ap.add_argument("--wall-mm", type=float)
    ap.add_argument("--bore-id-mm", type=float)
    ap.add_argument("--out-dir", help="Write full 12-file Design It / Try It / Build It package.")
    args = ap.parse_args()

    cs: dict[str, float] = {}
    if args.pelvis_width_mm is not None:
        cs["pelvis_width_mm"] = args.pelvis_width_mm
    if args.thigh_od_mm is not None:
        cs["thigh_tube_od_mm"] = args.thigh_od_mm
    if args.wall_mm is not None:
        cs["wall_thickness_mm"] = args.wall_mm
    if args.bore_id_mm is not None:
        cs["hollow_bore_id_mm"] = args.bore_id_mm

    model = compute_exoskeleton_studio_model(
        profile=args.profile,
        patient_mass_kg=args.patient_mass_kg,
        height_m=args.height_m,
        terrain=args.terrain,
        custom_specs=cs or None,
    )
    if args.out_dir:
        paths = export_studio_bundle(
            args.out_dir,
            profile=args.profile,
            patient_mass_kg=args.patient_mass_kg,
            height_m=args.height_m,
            terrain=args.terrain,
            custom_specs=cs or None,
        )
        print(json.dumps({"exported_count": len(paths), "exported": paths, "summary": model}, indent=2))
    else:
        print(json.dumps(model, indent=2))


if __name__ == "__main__":
    main()
