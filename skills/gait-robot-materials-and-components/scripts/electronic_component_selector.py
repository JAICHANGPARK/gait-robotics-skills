#!/usr/bin/env python3
"""Lightweight high-reliability electronic component selector (eGaN vs Si MOSFET & clean stack).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

POWER_FETS: dict[str, dict[str, Any]] = {
    "epc2302_gan_qfn": {
        "name": "EPC2302 (100 V eGaN, 3x5 mm QFN)",
        "tech": "eGaN",
        "v_ds_v": 100.0,
        "r_ds_25c_mohm": 1.8,
        "rds_hot_factor_100c": 1.38,
        "q_g_nc": 18.0,
        "q_rr_nc": 0.0,
        "v_gs_v": 5.0,
        "t_sw_ns": 6.0,
        "dead_time_ns": 20,
        "footprint_mm2": 15.0,
        "heatsink_g_per_w": 6.5,
        "emc_difficulty": "medium-high (strict Kelvin gate loop required)",
        "sourcing": "DigiKey / Mouser / EPC",
    },
    "epc2218_gan_lga": {
        "name": "EPC2218 (100 V eGaN, Chip-Scale LGA)",
        "tech": "eGaN",
        "v_ds_v": 100.0,
        "r_ds_25c_mohm": 3.2,
        "rds_hot_factor_100c": 1.38,
        "q_g_nc": 11.8,
        "q_rr_nc": 0.0,
        "v_gs_v": 5.0,
        "t_sw_ns": 5.5,
        "dead_time_ns": 20,
        "footprint_mm2": 6.8,
        "heatsink_g_per_w": 6.5,
        "emc_difficulty": "high (fine-pitch LGA SMT + strict layout)",
        "sourcing": "DigiKey / Mouser / EPC",
    },
    "infineon_optimos6_100v": {
        "name": "Infineon OptiMOS 6 100 V (SuperSO8/TOLT Si)",
        "tech": "Si_MOSFET",
        "v_ds_v": 100.0,
        "r_ds_25c_mohm": 2.7,
        "rds_hot_factor_100c": 1.55,
        "q_g_nc": 48.0,
        "q_rr_nc": 65.0,
        "v_gs_v": 10.0,
        "t_sw_ns": 22.0,
        "dead_time_ns": 180,
        "footprint_mm2": 30.0,
        "heatsink_g_per_w": 8.0,
        "emc_difficulty": "low (rugged, easy 4/6-layer EMC pass)",
        "sourcing": "DigiKey / Mouser / Infineon",
    },
    "ti_nexfet_100v": {
        "name": "TI NexFET 100 V (SON 5x6 Si)",
        "tech": "Si_MOSFET",
        "v_ds_v": 100.0,
        "r_ds_25c_mohm": 3.1,
        "rds_hot_factor_100c": 1.58,
        "q_g_nc": 45.0,
        "q_rr_nc": 60.0,
        "v_gs_v": 10.0,
        "t_sw_ns": 24.0,
        "dead_time_ns": 180,
        "footprint_mm2": 30.0,
        "heatsink_g_per_w": 8.0,
        "emc_difficulty": "low (good second-source equivalent)",
        "sourcing": "DigiKey / Mouser / TI",
    },
    "legacy_to220_si": {
        "name": "Legacy TO-220 100 V Si MOSFET (Anti-pattern)",
        "tech": "Si_TO220",
        "v_ds_v": 100.0,
        "r_ds_25c_mohm": 8.0,
        "rds_hot_factor_100c": 1.70,
        "q_g_nc": 95.0,
        "q_rr_nc": 140.0,
        "v_gs_v": 10.0,
        "t_sw_ns": 45.0,
        "dead_time_ns": 300,
        "footprint_mm2": 150.0,
        "heatsink_g_per_w": 12.0,
        "emc_difficulty": "low (but bulky & heavy heatsink)",
        "sourcing": "Legacy distributors",
    },
}

SOURCING_HUBS = {
    "electronics": [
        {"name": "DigiKey", "url": "https://www.digikey.com/", "use": "Active stock, PDF datasheets, AEC-Q100 filters"},
        {"name": "Mouser", "url": "https://www.mouser.com/", "use": "Second-source verification & automotive/medical ICs"},
        {"name": "Octopart", "url": "https://octopart.com/", "use": "Cross-distributor pricing, lifecycle & ECAD symbols"},
        {"name": "LCSC", "url": "https://www.lcsc.com/", "use": "Cost-optimized prototyping & PCBA stocking"},
    ],
    "mechanical_and_materials": [
        {"name": "MISUMI", "url": "https://www.misumi-ec.com/", "use": "Al 7075, Ti-6Al-4V, bearings, precision shafts & STEP CAD"},
        {"name": "McMaster-Carr", "url": "https://www.mcmaster.com/", "use": "ISO 4762 Grade 12.9 bolts, Nord-Lock, IP54 O-rings, GFRP barrier sheets"},
        {"name": "igus", "url": "https://www.igus.com/", "use": "Lubrication-free silent drylin bushings & chainflex cables"},
    ],
}

DATASHEET_VERIFICATION_CHECKLIST = [
    "Confirm lifecycle status is ACTIVE (avoid NRND / Last-Time-Buy / Obsolete parts).",
    "Verify V_DS >= 1.5 x V_clamp and use hot R_DS(on) at T_j = 100–125 C (not 25 C headline).",
    "Verify MLCC DC-bias curve with >= 2x voltage derating (X7R/C0G AEC-Q200).",
    "Confirm Kelvin shunt continuous power <= 50% of rated wattage and TCR <= 50 ppm/C.",
    "Archive supplier certificates: UL 94 V-0 yellow card, EN 10204 3.1 mill cert, ISO 10993 cuffs, RoHS/REACH.",
    "Record MPN, lot code, and pin-compatible second source for ISO 13485 / DHF traceability.",
]


def compare_power_fets(
    v_bus_v: float = 48.0,
    v_clamp_v: float = 56.0,
    i_rms_a: float = 15.0,
    f_sw_khz: float = 40.0,
    prioritize_weight: bool = True,
) -> dict[str, Any]:
    """Compare 3-phase 6-FET inverter losses, PCB area, heatsink mass & derating."""
    f_hz = f_sw_khz * 1e3
    v_ds_min_req = 1.5 * v_clamp_v
    rows: list[dict[str, Any]] = []

    for key, fet in POWER_FETS.items():
        r_hot_ohm = (fet["r_ds_25c_mohm"] * 1e-3) * fet["rds_hot_factor_100c"]
        # 3-phase sinusoidal RMS conduction loss: 3 * I_rms^2 * R_ds(hot)
        p_cond_w = 3.0 * (i_rms_a**2) * r_hot_ohm
        # Switching loss across 6 FETs (approx average half-cycle overlap)
        p_sw_w = 6.0 * 0.5 * v_bus_v * (i_rms_a * 0.9) * (fet["t_sw_ns"] * 1e-9) * f_hz
        # Gate-drive loss across 6 FETs
        p_gate_w = 6.0 * (fet["q_g_nc"] * 1e-9) * fet["v_gs_v"] * f_hz
        # Body diode reverse-recovery loss (3 half-bridges, 0 for eGaN!)
        p_qrr_w = 3.0 * (fet["q_rr_nc"] * 1e-9) * v_bus_v * f_hz

        p_total_w = p_cond_w + p_sw_w + p_gate_w + p_qrr_w
        area_6fet_mm2 = 6.0 * fet["footprint_mm2"]
        est_heatsink_g = p_total_w * fet["heatsink_g_per_w"]
        vds_ok = fet["v_ds_v"] >= v_ds_min_req

        rows.append({
            "fet_key": key,
            "name": fet["name"],
            "tech": fet["tech"],
            "v_ds_v": fet["v_ds_v"],
            "vds_derating_ok": vds_ok,
            "p_cond_w": round(p_cond_w, 3),
            "p_sw_w": round(p_sw_w, 3),
            "p_gate_w": round(p_gate_w, 3),
            "p_qrr_w": round(p_qrr_w, 3),
            "p_total_6fet_w": round(p_total_w, 3),
            "dead_time_ns": fet["dead_time_ns"],
            "area_6fet_mm2": round(area_6fet_mm2, 1),
            "est_heatsink_mass_g": round(est_heatsink_g, 1),
            "emc_difficulty": fet["emc_difficulty"],
            "sourcing": fet["sourcing"],
        })

    passing = [r for r in rows if r["vds_derating_ok"]]
    if prioritize_weight:
        passing.sort(key=lambda r: (r["p_total_6fet_w"], r["est_heatsink_mass_g"], r["area_6fet_mm2"]))
    else:
        # Prioritize low EMC difficulty & fast certification
        passing.sort(key=lambda r: (0 if r["tech"] == "Si_MOSFET" else 1, r["p_total_6fet_w"]))

    return {
        "inputs": {
            "v_bus_v": v_bus_v,
            "v_clamp_v": v_clamp_v,
            "v_ds_min_required_v": round(v_ds_min_req, 1),
            "i_rms_a": i_rms_a,
            "f_sw_khz": f_sw_khz,
            "prioritize_weight": prioritize_weight,
        },
        "recommended_fet": passing[0] if passing else None,
        "comparison": rows,
    }


def recommend_clean_hardware_stack(
    profile: str = "complete_sci_12dof",
    v_bus_v: float = 48.0,
    v_clamp_v: float = 56.0,
    i_rms_a: float = 15.0,
    f_sw_khz: float = 40.0,
    prioritize_weight: bool = True,
) -> dict[str, Any]:
    """Recommend complete lightweight, rugged & clean cable-hidden component stack."""
    fet_analysis = compare_power_fets(v_bus_v, v_clamp_v, i_rms_a, f_sw_khz, prioritize_weight)
    is_lightweight = profile == "lightweight_hip_qdd"
    return {
        "schema": "gait_robot_lightweight_components_v1",
        "profile": profile,
        "power_stage": fet_analysis,
        "clean_packaging_architecture": {
            "motor_and_gearbox": (
                "Compact hollow-shaft QDD frameless BLDC (T-Motor / CubeMars / Maxon)"
                if is_lightweight
                else "Hollow-shaft frameless BLDC + hollow-bore harmonic drive (through-bore silicone cable routing)"
            ),
            "joint_driver_pcb": "6-layer annular ring PCB tucked behind motor stator (3 oz Cu or GaN ultra-compact)",
            "distal_sensor_pcb": "Rigid-Flex ankle/foot IMU + FSR strip (eliminates bulky wire-to-board headers)",
            "wiring_aesthetic": "100% internal joint-bore high-flex silicone harness (>= 8x OD bend radius, 3-zone EMI)",
            "outer_enclosure": "UL 94 V-0 PC/ABS or CF-PEEK snap/gasket shrouds with IP54 perimeter silicone seal",
            "patient_interface": "Medical platinum silicone / USP Class VI TPU / breathable liner (ISO 10993-5/-10/-23)",
            "battery_chemistry_choice": (
                "Li-ion 21700 NMC (IEC 62133-2) — highest Wh/kg for < 3 kg daily wearable"
                if is_lightweight
                else "LiFePO4 32700 (IEC 62133-2) — superior thermal stability for clinical SCI (or 21700 NMC if ultra-light priority)"
            ),
            "passives_and_mcus": "AEC-Q100 MCU/gate drivers, AEC-Q200 X7R/C0G MLCCs (>= 2x V_rated), <= 50 ppm/C Kelvin shunts",
        },
        "sourcing_hubs": SOURCING_HUBS,
        "datasheet_verification_checklist": DATASHEET_VERIFICATION_CHECKLIST,
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Select lightweight high-reliability electronic components for gait robots.")
    p.add_argument(
        "--profile",
        choices=("lightweight_hip_qdd", "clinical_6dof_incomplete", "complete_sci_12dof"),
        default="complete_sci_12dof",
    )
    p.add_argument("--v-bus", type=float, default=48.0)
    p.add_argument("--v-clamp", type=float, default=56.0)
    p.add_argument("--i-rms", type=float, default=15.0)
    p.add_argument("--f-sw-khz", type=float, default=40.0)
    p.add_argument("--prioritize-weight", action="store_true")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--out", default="")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        output = {
            "sci_12dof_weight_priority_40khz": recommend_clean_hardware_stack(
                "complete_sci_12dof", 48.0, 56.0, 15.0, 40.0, True
            ),
            "sci_12dof_emc_priority_40khz": recommend_clean_hardware_stack(
                "complete_sci_12dof", 48.0, 56.0, 15.0, 40.0, False
            ),
        }
    else:
        output = recommend_clean_hardware_stack(
            profile=args.profile,
            v_bus_v=args.v_bus,
            v_clamp_v=args.v_clamp,
            i_rms_a=args.i_rms,
            f_sw_khz=args.f_sw_khz,
            prioritize_weight=args.prioritize_weight,
        )
    text = json.dumps(output, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote lightweight component selection to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
