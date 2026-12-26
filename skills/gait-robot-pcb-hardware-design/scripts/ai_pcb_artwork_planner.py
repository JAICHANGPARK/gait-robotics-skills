#!/usr/bin/env python3
"""AI-assisted PCB artwork constraint planner (Quilter/DeepPCB/Flux/atopile/KiCad 9/FreeRouting).

Python 3 standard library only. Enforces Hybrid Human-Locked Power/Isolation +
AI-Routed Logic rules for gait-rehabilitation motor-driver PCBs.
"""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any, Dict, List

try:
    from pcb_and_driver_designer import ROBOT_PCB_PROFILES, design_robot_pcb_suite
    from pcb_thermal_simulator import thermal_via_array_rth
except ImportError:
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from pcb_and_driver_designer import ROBOT_PCB_PROFILES, design_robot_pcb_suite
    from pcb_thermal_simulator import thermal_via_array_rth


def build_ai_artwork_plan(profile: str = "complete_sci_12dof", n_vias_per_fet: int = 16) -> Dict[str, Any]:
    if profile not in ROBOT_PCB_PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Choices: {sorted(ROBOT_PCB_PROFILES)}")

    spec = design_robot_pcb_suite(profile)
    bus = spec["bus_inputs"]
    v_bus = float(bus["v_bus_v"])
    i_cont = float(bus["i_cont_a"])
    i_peak = float(bus["i_peak_a"])
    iso = spec["isolation_iec60601_1"]
    type_bf = bool(iso["applied_part_type_bf"])

    # Physics-driven AI layout guardrails (e.g., Quilter sweet spot: <= 48 V, <= 10 A)
    full_ai_eligible = (v_bus <= 48.0) and (i_cont <= 10.0)
    layout_mode = "ai_assisted_with_locked_constraints" if full_ai_eligible else "hybrid_power_locked_required"

    ignore_classes = ["Power_Bus_Phase", "PGND", "Kelvin_Shunt_Sense"]
    if type_bf:
        ignore_classes.append("Patient_TypeBF_Iso")

    # Thermal via stitching grid (4x4 for 16 vias beneath exposed PQFN/LFPAK pad)
    grid_n = max(2, int(round(math.sqrt(n_vias_per_fet)))) if "math" in globals() else int(round(n_vias_per_fet ** 0.5))
    pitch_mm = 1.0
    offset = 0.5 * (grid_n - 1) * pitch_mm
    via_coords_mm = [
        {"x_mm": round(ix * pitch_mm - offset, 2), "y_mm": round(iy * pitch_mm - offset, 2), "drill_mm": 0.35, "vippo": True}
        for ix in range(grid_n)
        for iy in range(grid_n)
    ]

    manual_locked_zones: List[Dict[str, Any]] = [
        {
            "zone": "high_didt_halfbridge_loop",
            "rule": "Keep DC-link MLCC -> HS/LS MOSFET -> PGND loop <= 6.0 mm; place manually before AI routing.",
            "max_loop_mm": 6.0,
        },
        {
            "zone": "kelvin_shunt_4wire_sense",
            "rule": "Symmetric differential pair from inner shunt pads directly to INA; avoid switching-node crossing.",
            "length_match_mm": 0.5,
        },
        {
            "zone": "mosfet_thermal_via_matrix",
            "rule": "VIPPO / plugged plated-Cu thermal vias directly under exposed pads stitched to inner 2-3 oz planes.",
            "n_vias_per_fet": len(via_coords_mm),
            "rth_via_array_kw": round(thermal_via_array_rth(len(via_coords_mm)), 3),
            "pitch_mm": pitch_mm,
        },
        {
            "zone": "hardware_sto_gate_pulldown",
            "rule": "Hardwired dual-channel E-Stop pulls EN_GATE low independent of MCU firmware.",
        },
    ]
    if type_bf:
        manual_locked_zones.append({
            "zone": "iec60601_1_2xmopp_isolation_barrier",
            "rule": "Reinforced 2xMOPP creepage/clearance with 1.5 mm milled PCB isolation slot; zero copper crossover.",
            "milled_slot_mm": 1.5,
        })

    is_ethercat = "ethercat" in profile or profile in ("complete_sci_12dof", "clinical_6dof_incomplete")
    diff_bus = "EtherCAT_100ohm_diff" if is_ethercat else "CAN_FD_120ohm_diff"

    return {
        "profile": profile,
        "v_bus_v": v_bus,
        "i_cont_a": i_cont,
        "i_peak_a": i_peak,
        "cu_oz": bus["cu_oz"],
        "layers": bus["layers"],
        "full_ai_eligible": full_ai_eligible,
        "layout_mode": layout_mode,
        "manual_locked_zones": manual_locked_zones,
        "ai_routable_nets": [
            "MCU_SPI_Encoder",
            "MCU_I2C_IMU_Temp",
            "Gate_PWM_Logic_3v3",
            diff_bus,
            "SWD_Debug_Status_LED",
        ],
        "recommended_toolchain": {
            "primary_hac": "atopile + KiCad 9/10 IPC API (protobuf/pynng)",
            "ai_mcp_editor": "Kelvin (trykelvin.app, Rust/wgpu KiCad 10 MCP + DRC-diff review + native autorouter)",
            "ai_layout_candidate": "Quilter / Flux.ai" if full_ai_eligible else "DeepPCB (pre-placed power stage) + KiCad 9 / Kelvin",
            "open_source_autorouter": "Built-in A* (.kicad_pcb) or Specctra DSN -> FreeRouting -> .ses",
            "final_signoff": "KiCad 9/10 DRC (or Kelvin) + Cauer Thermal Sim + Ngspice Half-Bridge",
        },
        "freerouting_cli_args": [
            "-de", f"{profile}.dsn",
            "-do", f"{profile}.ses",
            f"--router.autorouter.ignore_net_classes={','.join(ignore_classes)}",
            "--router.max_passes=30",
        ],
        "ignored_net_classes": ignore_classes,
        "kicad9_ipc_plan": {
            "api_transport": "protobuf_pynng",
            "board_form_factor": "annular_joint_ring" if profile in ("complete_sci_12dof", "clinical_6dof_incomplete") else "compact_rectangular",
            "copper_pour_layers": ["In1.Cu_PGND", "In2.Cu_VBUS", "B.Cu_Thermal_Spread"],
            "phase_thermal_via_template_mm": via_coords_mm,
        },
        "recommended_ai_pcb_ecosystem": {
            "gemini_multimodal_review": {
                "models": ["Gemini Neon", "Gemini Carbon", "Gemini Helium"],
                "strengths": [
                    "100-page PDF datasheet pinout, C_out_max & voltage-domain cross-checking",
                    "<1 min layout pre-review before prototyping (human-gated)",
                    "Antigravity + KiCad/EasyEDA MCP orchestration",
                ],
                "known_pitfalls": [
                    "FFC/FPC top-vs-bottom contact orientation error (verified by Gate 16)",
                    "0.4 mm pitch QFN airwire bottlenecks (verified by Gate 18)",
                ],
            },
            "kicad_mcp_servers": [
                "oaslananka/kicad-mcp-pro (read-only default + human-gated write profiles)",
                "Seeed-Studio/kicad-mcp-server (KiCad 9+ analysis, ERC/DRC, pin tracing)",
                "mixelpixx/KiCAD-MCP-Server & Konnect (Rust KiCad 10 native plugin)",
                "circuit-synth/mcp-kicad-sch-api",
                "AdrianWild/REKonnect-KiCad",
            ],
            "github_pcb_skills": [
                "hminhphi/kicad-pcb-workflow (72 pitfalls + ~40 verification scripts)",
                "1999AZZAR/pcb-skill (233 KiCad 9+ commands, pre-flight & gated purchasing)",
                "dennishuang85/PCB-skills (8 golden routing rules, zero silent DRC drift)",
                "aklofas/kicad-happy (datasheet review, EMC/SPICE checks)",
                "nickkraakman/skidl-skills (multi-agent SKiDL Orchestrator/ERC Reviewer)",
            ],
            "hardware_as_code": [
                "atopile/atopile (.ato -> KiCad)",
                "tscircuit (React/TypeScript JSX -> PCB/2D/3D)",
                "devbisme/skidl (Python -> KiCad netlist)",
                "Kelvin (trykelvin.app, GPL-3.0 Rust/wgpu KiCad 10 MCP)",
                "OpenPE (open-power-electronics.github.io, KiCad 10 power/thermal/EMC)",
                "Backplane Works (backplaneworks.com, MIT)",
            ],
            "primepcb_acceptance_gates": ["Builds", "Works", "Fits", "Craft"],
        },
    }


def render_atopile_starter(plan: Dict[str, Any]) -> str:
    """Emit a clean Git-diffable atopile hardware-as-code starter specification."""
    iso_comment = (
        "    # IEC 60601-1 2xMOPP isolation barrier: 1.5 mm milled slot required"
        if "Patient_TypeBF_Iso" in plan["ignored_net_classes"]
        else "    # Non-Type-BF board: standard reinforced functional spacing"
    )
    return f"""# Auto-generated atopile starter constraints ({plan['profile']})
# Layout mode: {plan['layout_mode']}
# Pair with KiCad 9 IPC API for final placement, pours, and DRC sign-off.

module GaitExoDriverBoard:
    # Electrical operating envelope
    v_bus_v = {plan['v_bus_v']}V
    i_cont_a = {plan['i_cont_a']}A
    i_peak_a = {plan['i_peak_a']}A
    cu_weight_oz = {plan['cu_oz']}
    layer_count = {plan['layers']}

    # Locked manual power/safety zones (do NOT delegate to generic autorouter)
    max_didt_loop_mm = 6.0
    kelvin_sense_match_mm = 0.5
    thermal_vias_per_fet = {plan['manual_locked_zones'][2]['n_vias_per_fet']}
    hardware_sto_enabled = True
{iso_comment}
"""


def export_ai_artwork_package(profile: str, out_dir: str | pathlib.Path) -> List[str]:
    plan = build_ai_artwork_plan(profile)
    root = pathlib.Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    paths = [
        root / "ai_layout_constraints.json",
        root / "kicad9_ipc_artwork_plan.json",
        root / "freerouting_cli_args.json",
        root / "board_constraints.ato",
    ]
    paths[0].write_text(json.dumps(plan, indent=2), encoding="utf-8")
    paths[1].write_text(json.dumps(plan["kicad9_ipc_plan"], indent=2), encoding="utf-8")
    paths[2].write_text(json.dumps({
        "args": plan["freerouting_cli_args"],
        "ignored_net_classes": plan["ignored_net_classes"],
    }, indent=2), encoding="utf-8")
    paths[3].write_text(render_atopile_starter(plan), encoding="utf-8")
    return [str(p) for p in paths]


def main() -> None:
    parser = argparse.ArgumentParser(description="AI-assisted PCB artwork & constraint planner")
    parser.add_argument("--profile", choices=sorted(ROBOT_PCB_PROFILES), default="complete_sci_12dof")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.out_dir:
        exported = export_ai_artwork_package(args.profile, args.out_dir)
        print(json.dumps({"profile": args.profile, "exported": exported}, indent=2))
    elif args.demo:
        print(json.dumps({
            p: {
                "layout_mode": build_ai_artwork_plan(p)["layout_mode"],
                "full_ai_eligible": build_ai_artwork_plan(p)["full_ai_eligible"],
                "ignored_net_classes": build_ai_artwork_plan(p)["ignored_net_classes"],
                "primary_toolchain": build_ai_artwork_plan(p)["recommended_toolchain"]["ai_layout_candidate"],
            }
            for p in ROBOT_PCB_PROFILES
        }, indent=2))
    else:
        print(json.dumps(build_ai_artwork_plan(args.profile), indent=2))


if __name__ == "__main__":
    main()
