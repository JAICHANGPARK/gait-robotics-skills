#!/usr/bin/env python3
"""14-stage bottom-up modular real-CAD, real-KiCad & real-ID-cover Blender 5.3.1 animator.

Builds small parts -> self-contained modules -> module-to-module mating -> real PC-ABS
industrial design product covers -> live sizing demo & 360° showcase:
  * Stages 01-03: ASM-200A QDD Actuator (motor core, 18 coils, Wolfrom gears, RB8016 CRB,
                  output flange, real JointRing-6L w/ open H1-H4, hollow-bore U/V/W wiring)
  * Stages 04-08: ASM-100 Pelvis (spine, rails, carriages, C-arches, battery, real PCBs,
                  drilled IP54 cable grommets, internal harnesses, shell, handles & BWS)
  * Stage  09:    ASM-300 Right Thigh built piece-by-piece (36 individual solids + raceway cables)
  * Stage  10:    ASM-400 Right Shank built piece-by-piece (36 individual solids + raceway cables)
  * Stage  11:    ASM-500 Right AFO Foot (59 solids) & ASM-200B Ankle DF (37 solids) piece-by-piece
  * Stage  12:    Module-to-Module Full-Robot Integration (zero-collision Hip/Knee/Ankle stackup)
                  + inter-module grommet harnesses & Knee/Ankle S-loops
  * Stage  13:    Real PC-ABS Industrial Design Product Covers (from build_exo12dof_product_covers.py)
  * Stage  14:    Live Sizing Demo (waist slide + thigh/shank telescoping planted on Z=-0.900 m)
                  + 360° finished product turntable.

Pure Python 3 stdlib at module top level. ``build123d``, ``bpy``, ``bmesh``, and
``mathutils`` are imported lazily inside functions only.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


STAGES: List[Dict[str, Any]] = [
    {"stage": 1, "name": "BLDC 18N20P Motor: Stator, Coils & Magnets", "start": 1, "end": 72},
    {"stage": 2, "name": "QDD Wolfrom 2-Stage Gears & RB8016 CRB", "start": 73, "end": 120},
    {"stage": 3, "name": "QDD Output Flange, JointRing-6L & Shroud", "start": 121, "end": 168},
    {"stage": 4, "name": "ASM-100 Spine, Lumbar Shell & HIWIN Rails", "start": 169, "end": 208},
    {"stage": 5, "name": "ASM-100 Carriages, C-Arches & Hip Flanges", "start": 209, "end": 248},
    {"stage": 6, "name": "Battery, Tie-Bars, Gussets & Real PCBs", "start": 249, "end": 288},
    {"stage": 7, "name": "Drilled IP54 Grommets & Internal Harnesses", "start": 289, "end": 336},
    {"stage": 8, "name": "Shell, E-Stop, Grab Handles & BWS D-Rings", "start": 337, "end": 388},
    {"stage": 9, "name": "ASM-300 Right Thigh (36 Real Parts)", "start": 389, "end": 436},
    {"stage": 10, "name": "ASM-400 Right Shank (36 Real Parts)", "start": 437, "end": 484},
    {"stage": 11, "name": "ASM-500 Foot & ASM-200B Ankle (96 Parts)", "start": 485, "end": 536},
    {"stage": 12, "name": "Module-to-Module Full-Robot Integration", "start": 537, "end": 612},
    {"stage": 13, "name": "PC-ABS Industrial Design Product Covers", "start": 613, "end": 668},
    {"stage": 14, "name": "Live Sizing Demo & 360° Product Showcase", "start": 669, "end": 780},
]

STAGE_HUD_EVENTS: List[Dict[str, Any]] = [
    {"start": 1, "end": 72, "text": "01 / 14  18N20P BLDC: 18 Coils (216 Turns) & 20 N/S Magnets"},
    {"start": 73, "end": 120, "text": "02 / 14  QDD Wolfrom 2-Stage Gears, RB8016 CRB & 16 Rollers"},
    {"start": 121, "end": 168, "text": "03 / 14  QDD Output Flange, JointRing-6L & Hollow-Bore Wiring"},
    {"start": 169, "end": 208, "text": "04 / 14  ASM-100 Spine, Lumbar Shell & HIWIN Rails + 16x M4"},
    {"start": 209, "end": 248, "text": "05 / 14  ASM-100 Carriages, C-Arches, Rear Nuts & Hip Flanges"},
    {"start": 249, "end": 288, "text": "06 / 14  15S4P Battery, Tie-Bars & Real KiCad PCBs (Open H1-H4)"},
    {"start": 289, "end": 336, "text": "07 / 14  Drilled IP54 Grommets & Internal Cavity Cable Routing"},
    {"start": 337, "end": 388, "text": "08 / 14  Shell, Top E-Stop, Therapist Handles & BWS D-Rings"},
    {"start": 389, "end": 436, "text": "09 / 14  ASM-300 Right Thigh Module (36 Parts + Raceway Cable)"},
    {"start": 437, "end": 484, "text": "10 / 14  ASM-400 Right Shank Module (36 Parts + Raceway Cable)"},
    {"start": 485, "end": 536, "text": "11 / 14  ASM-500 Foot & Coaxial ASM-200B Ankle DF (96 Parts)"},
    {"start": 537, "end": 612, "text": "12 / 14  Module-to-Module Full Integration & Grommet Harnesses"},
    {"start": 613, "end": 668, "text": "13 / 14  Real PC-ABS Industrial Design Product Covers"},
    {"start": 669, "end": 704, "text": "14A / 14  Waist Width Adjustment: HIWIN Slide (+64 / -36 mm)"},
    {"start": 705, "end": 732, "text": "14B / 14  Thigh (+50 mm) & Shank (+45 mm) Telescoping (Planted)"},
    {"start": 733, "end": 780, "text": "14C / 14  NORMAL (EXO-12DOF)  Complete Clinical 12-DOF Assembly"},
]

TOTAL_FRAMES = 780
DEFAULT_FPS = 24
FLOOR_Z_M = -0.900

SKIP_PLACEHOLDER_PREFIXES = (
    "PEL_114_PelvicHub_8L_PCB",
    "PEL_114_STM32H743",
    "PEL_114_MDBT50Q_nRF52840",
    "PEL_114_PMIC_Buck",
    "PEL_114_EtherCAT_LAN",
    "PEL_114_USB_C_USB4105",
    "PEL_114_microSD_DM3AT",
    "PEL_114_TMP1075_Hub",
    "PEL_114B_Exo_BMS_Charger_4L_PCB",
    "QDD_226_",
)

REAL_PCB_FILES = {
    "pelvic_hub_8l": "gait_exo_pelvic_hub_8l.kicad_pcb",
    "joint_ring_6l": "gait_exo_joint_ring_6l.kicad_pcb",
    "bms_charger_4l": "gait_exo_bms_charger_4l.kicad_pcb",
}

PRODUCT_COVER_SPECS: List[Dict[str, Any]] = [
    {"id": "EXO_ID_01_Pelvis_Aero_Cowl", "qty": 1, "target": "ASM-100 Pelvis Chassis"},
    {"id": "EXO_ID_01B_IP54_IO_Flap", "qty": 1, "target": "ASM-100 USB-C/microSD Bay"},
    {"id": "EXO_ID_02_QDD_Joint_Shroud", "qty": 4, "target": "Hip & Knee QDD (L/R)"},
    {"id": "EXO_ID_03_Thigh_Fairing_Shell", "qty": 2, "target": "ASM-300 Thigh Upper Tube (L/R)"},
    {"id": "EXO_ID_04_Shank_Shin_Guard", "qty": 2, "target": "ASM-400 Shank Upper Tube (L/R)"},
]

# Bench offsets (m) separating modules cleanly during bottom-up Stages 01-11 before mating at (0,0,0) in Stage 12!
MODULE_BENCH_OFFSETS_M: Dict[str, Tuple[float, float, float]] = {
    "MOD_HipR": (0.14, 0.0, 0.0),
    "MOD_ThighUp_R": (0.20, 0.0, 0.22),
    "MOD_ThighLo_R": (0.20, 0.0, 0.22),
    "MOD_ShankUp_R": (0.20, 0.0, 0.62),
    "MOD_ShankLo_R": (0.20, 0.0, 0.62),
    "MOD_Foot_R": (0.16, 0.0, 0.80),
}

CABLE_HARNESS_SPECS: List[Dict[str, Any]] = [
    {"name": "CBL_HipR_Phase_U", "color_key": "wire_red", "radius_m": 0.0014, "plug_a": "phoenix_green", "plug_b": "none", "route": "phase_u", "stage": 3},
    {"name": "CBL_HipR_Phase_V", "color_key": "wire_yellow", "radius_m": 0.0014, "plug_a": "none", "plug_b": "none", "route": "phase_v", "stage": 3},
    {"name": "CBL_HipR_Phase_W", "color_key": "wire_blue", "radius_m": 0.0014, "plug_a": "none", "plug_b": "none", "route": "phase_w", "stage": 3},
    {"name": "CBL_HipR_Brake_48V", "color_key": "wire_orange", "radius_m": 0.0011, "plug_a": "jst_white", "plug_b": "none", "route": "brake_r", "stage": 3},
    {"name": "CBL_48V_Main_Pos", "color_key": "wire_red", "radius_m": 0.0023, "plug_a": "xt60_yellow", "plug_b": "xt60_yellow", "route": "bat_to_hub_pos", "stage": 7},
    {"name": "CBL_48V_Main_Neg", "color_key": "wire_black", "radius_m": 0.0023, "plug_a": "none", "plug_b": "none", "route": "bat_to_hub_neg", "stage": 7},
    {"name": "CBL_58V_Charge_Pos", "color_key": "wire_orange", "radius_m": 0.0019, "plug_a": "xt60_yellow", "plug_b": "phoenix_green", "route": "chg_to_bms_pos", "stage": 7},
    {"name": "CBL_58V_Charge_Neg", "color_key": "wire_black", "radius_m": 0.0019, "plug_a": "none", "plug_b": "none", "route": "chg_to_bms_neg", "stage": 7},
    {"name": "CBL_15S_Balance_A", "color_key": "wire_ribbon", "radius_m": 0.0016, "plug_a": "jst_white", "plug_b": "none", "route": "bal_a", "stage": 7},
    {"name": "CBL_15S_Balance_B", "color_key": "wire_ribbon", "radius_m": 0.0016, "plug_a": "jst_white", "plug_b": "none", "route": "bal_b", "stage": 7},
    {"name": "CBL_BMS_CAN_FD", "color_key": "wire_teal", "radius_m": 0.0014, "plug_a": "jst_white", "plug_b": "jst_white", "route": "bms_can", "stage": 7},
    {"name": "CBL_EStop_STO", "color_key": "wire_yellow", "radius_m": 0.0015, "plug_a": "jst_white", "plug_b": "none", "route": "estop_sto", "stage": 7},
    {"name": "CBL_HMI_LED", "color_key": "wire_cyan", "radius_m": 0.0012, "plug_a": "jst_white", "plug_b": "none", "route": "hmi_led", "stage": 7},
    {"name": "CBL_HipR_48V_Pos", "color_key": "wire_red", "radius_m": 0.0021, "plug_a": "phoenix_green", "plug_b": "none", "route": "hipr_pwr_pos", "stage": 12},
    {"name": "CBL_HipR_48V_Neg", "color_key": "wire_black", "radius_m": 0.0021, "plug_a": "none", "plug_b": "none", "route": "hipr_pwr_neg", "stage": 12},
    {"name": "CBL_HipR_CAN_FD", "color_key": "wire_teal", "radius_m": 0.0017, "plug_a": "jst_white", "plug_b": "jst_white", "route": "hipr_can", "stage": 12},
]

SIZING_MOTIONS_SPEC: Dict[str, Any] = {
    "waist_width_slide_mm": {"start": 669, "peak_wide": 683, "peak_narrow": 696, "reset": 704, "wide_each_side_mm": 32.0, "narrow_each_side_mm": -18.0},
    "thigh_shank_telescope_mm": {"start": 705, "hold_start": 716, "hold_end": 724, "reset": 732, "thigh_ext_mm": 50.0, "shank_ext_mm": 45.0, "root_lift_mm": 95.0, "floor_z_mm": -900.0},
    "turntable_360": {"start": 733, "end": 780},
}

COMMERCIAL_TOTAL_FRAMES = 1320

COMMERCIAL_STAGES: List[Dict[str, Any]] = [
    {"stage": 1, "name": "18N20P BLDC Motor: Stator, 216-Turn Coils & 20 N/S Magnets", "start": 1, "end": 116},
    {"stage": 2, "name": "Wolfrom 2-Stage Gearbox & RB8016 Crossed-Roller Bearing", "start": 117, "end": 184},
    {"stage": 3, "name": "QDD Output Flange, JointRing-6L & Hollow-Bore Wiring", "start": 185, "end": 248},
    {"stage": 4, "name": "ASM-100 CNC Spine, Lumbar Shell & HIWIN HGR15R Rails", "start": 249, "end": 304},
    {"stage": 5, "name": "HIWIN Carriages, Split Collars, Cam Levers & Hip Flanges", "start": 305, "end": 360},
    {"stage": 6, "name": "15S4P Battery, Tie-Bars & Real KiCad PCBs (Open H1-H4)", "start": 361, "end": 416},
    {"stage": 7, "name": "Drilled IP54 Rubber Grommets & Internal Harnesses", "start": 417, "end": 472},
    {"stage": 8, "name": "Backpack Shell, Top E-Stop, Therapist Handles & BWS", "start": 473, "end": 536},
    {"stage": 9, "name": "ASM-300 Right Thigh Module (36 Real Parts + Raceway)", "start": 537, "end": 596},
    {"stage": 10, "name": "ASM-400 Right Shank Module (36 Real Parts + Raceway)", "start": 597, "end": 656},
    {"stage": 11, "name": "ASM-500 Foot & Coaxial ASM-200B Ankle DF (96 Parts)", "start": 657, "end": 720},
    {"stage": 12, "name": "Symmetrical Module-to-Module Integration & Harnesses", "start": 721, "end": 824},
    {"stage": 13, "name": "PC-ABS Industrial Design Product Covers (Crane Reveal)", "start": 825, "end": 900},
    {"stage": 14, "name": "MACRO 1: Backpack Waist Width Rail & Cam Lock (310–430 mm)", "start": 901, "end": 1016},
    {"stage": 15, "name": "MACRO 2: Thigh Telescoping Detent Pin & Collar (360–480 mm)", "start": 1017, "end": 1132},
    {"stage": 16, "name": "MACRO 3: Shank Telescoping Detent Pin & Collar (340–460 mm)", "start": 1133, "end": 1244},
    {"stage": 17, "name": "EXO-12DOF Commercial Hero Showcase (360° Crane Orbit)", "start": 1245, "end": 1320},
]

COMMERCIAL_HUD_EVENTS: List[Dict[str, Any]] = [
    {"start": 1, "end": 116, "text": "NORMAL · ACT I  18N20P BLDC Heart: 216-Turn Coils & 20 N/S Magnets"},
    {"start": 117, "end": 184, "text": "NORMAL · ACT I  Wolfrom 2-Stage Gears & RB8016 Crossed-Roller Bearing"},
    {"start": 185, "end": 248, "text": "NORMAL · ACT I  Output Flange, JointRing-6L & Hollow-Bore Wiring"},
    {"start": 249, "end": 304, "text": "NORMAL · ACT II  ASM-100 CNC Spine, Lumbar Shell & HIWIN HGR15R Rails"},
    {"start": 305, "end": 360, "text": "NORMAL · ACT II  Carriages, Split Collars, Cam Levers & Hip Flanges"},
    {"start": 361, "end": 416, "text": "NORMAL · ACT II  15S4P Battery & Real KiCad PCBs (Open H1-H4 Holes)"},
    {"start": 417, "end": 472, "text": "NORMAL · ACT II  IP54 Rubber Grommets & Internal Cavity Harnesses"},
    {"start": 473, "end": 536, "text": "NORMAL · ACT II  Shell, Top E-Stop, Therapist Handles & BWS D-Rings"},
    {"start": 537, "end": 596, "text": "NORMAL · ACT III  ASM-300 Right Thigh Module (36 Parts + Raceway)"},
    {"start": 597, "end": 656, "text": "NORMAL · ACT III  ASM-400 Right Shank Module (36 Parts + Raceway)"},
    {"start": 657, "end": 720, "text": "NORMAL · ACT III  ASM-500 Foot & Coaxial ASM-200B Ankle DF (96 Parts)"},
    {"start": 721, "end": 824, "text": "NORMAL · ACT III  Symmetrical Module Integration & Harnesses"},
    {"start": 825, "end": 900, "text": "NORMAL · ACT IV  PC-ABS Industrial Design Covers — Crane Reveal"},
    {"start": 901, "end": 934, "text": "NORMAL · WAIST FIT  External Top Dial -> Synced LH/RH Lead-Screw"},
    {"start": 935, "end": 1002, "text": "NORMAL · WAIST FIT  Dual HIWIN HGR15R (+64 / -36 mm) + IP54 Bellows"},
    {"start": 1003, "end": 1016, "text": "NORMAL · WAIST FIT  Self-Locking TR10x2 Hold — Cowl Restored"},
    {"start": 1017, "end": 1058, "text": "NORMAL · THIGH FIT  Flip Orange Cam -> Pull 6 mm Detent Pin Out (-Y)"},
    {"start": 1059, "end": 1094, "text": "NORMAL · THIGH FIT  Ti-6Al-4V Slider +50 mm (5x 10 mm Detent Holes)"},
    {"start": 1095, "end": 1132, "text": "NORMAL · THIGH FIT  Detent Pin Seats -> Cam Lever Clamps Shut"},
    {"start": 1133, "end": 1170, "text": "NORMAL · SHANK FIT  Flip Orange Cam -> Pull 6 mm Detent Pin Out (-Y)"},
    {"start": 1171, "end": 1204, "text": "NORMAL · SHANK FIT  Ti-6Al-4V Slider +40 mm (4x 10 mm Detent Holes)"},
    {"start": 1205, "end": 1244, "text": "NORMAL · SHANK FIT  Pin Seats & Locks (+90 mm Total, Soles Planted)"},
    {"start": 1245, "end": 1320, "text": "NORMAL (EXO-12DOF)  18 kg Clinical 12-DOF SCI — Complete"},
]

COMMERCIAL_SIZING_MOTIONS_SPEC: Dict[str, Any] = {
    "waist_width_macro": {
        "cowl_fade_start": 906,
        "cowl_clear": 918,
        "cam_open_start": 922,
        "cam_open_end": 934,
        "slide_wide_peak": 962,
        "slide_wide_hold": 970,
        "slide_narrow_peak": 992,
        "slide_reset": 1002,
        "cam_close_end": 1012,
        "cowl_restore": 1016,
        "wide_each_side_mm": 32.0,
        "narrow_each_side_mm": -18.0,
        "mechanism": "synced_lhrh_leadscrew_top_dial_ip54_bellows",
        "rail_length_mm": 272.0,
        "max_outward_stroke_per_side_mm": 33.0,
        "dial_turns_wide": 4.0,
    },
    "thigh_telescope_macro": {
        "cam_open_start": 1034,
        "cam_open_end": 1046,
        "pin_pull_end": 1058,
        "slide_end": 1094,
        "pin_lock_end": 1106,
        "cam_close_end": 1118,
        "thigh_ext_mm": 50.0,
        "detent_pitch_mm": 10.0,
        "detent_holes_traversed": 5,
        "pin_pull_mm": 14.0,
        "cam_open_deg": -72.0,
    },
    "shank_telescope_macro": {
        "cam_open_start": 1150,
        "cam_open_end": 1160,
        "pin_pull_end": 1170,
        "slide_end": 1204,
        "pin_lock_end": 1214,
        "cam_close_end": 1224,
        "shank_ext_mm": 40.0,
        "detent_pitch_mm": 10.0,
        "detent_holes_traversed": 4,
        "pin_pull_mm": 14.0,
        "cam_open_deg": -72.0,
        "total_root_lift_mm": 90.0,
        "floor_z_mm": -900.0,
    },
    "turntable_360": {"start": 1262, "end": 1320},
}

# Verified Zero-Collision Right-Leg Stackup (mm, Left leg is exact Plane.YZ mirror across X=0)
STACKUP_MM: Dict[str, Any] = {
    "y_hip": 116.6,
    "z_hip": 0.0,
    "z_knee": -420.0,
    "z_ankle": -820.0,
    "z_floor": -900.0,
    "hip_qdd_x_r": 194.9,      # rotY(+90) -> QDD_228 shroud @ 194.1, QDD_202 output @ [261.0, 273.0]
    "thigh_x_r": 283.0,        # THG_301/302 boss @ [273.0, 283.0] -> 0.0 mm flush to Hip QDD_202
    "knee_qdd_x_r": 361.1,     # rotY(-90) -> QDD_202 @ [283.0, 295.0] (flush THG_302), shroud @ 361.9
    "shank_x_r": 272.5,        # SHK_401/402 boss @ [262.5, 272.5] -> 0.5 mm clear of THG_302
    "ankle_qdd_x_r": 317.0,    # outboard of SHK_402: rotY(-90) -> QDC_251 @ [273.0, 305.0] (0.5 mm clear), QDC_252 @ [262.5, 267.0]
    "foot_x_r": 180.0,         # FT_502B outer @ 262.5 (0.0 mm flush to QDC_252 & aligned straight under thigh 185.5 / shank 193.5!)
}


def _default_repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[3]


def _default_pcb_dir() -> pathlib.Path:
    return _default_repo_root() / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"


def _default_brep_dir() -> pathlib.Path:
    return _default_repo_root() / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"


def _default_covers_dir() -> pathlib.Path:
    return _default_repo_root() / "samples/exo-12dof-sci-rehab/hardware/product_design_covers"


def _classify_kicad_footprint(fp_name: str, ref: str, val: str, bw_mm: float, bh_mm: float) -> Dict[str, Any]:
    fn, rn, vn = fp_name.lower(), ref.upper(), val.upper()
    if "mountinghole" in fn:
        return {"kind": "mounting_hole", "mat": "gold", "h_mm": 0.15}
    if "fiducial" in fn:
        return {"kind": "fiducial", "mat": "gold", "h_mm": 0.10}
    if "xt60" in fn:
        return {"kind": "xt60", "mat": "xt60_yellow", "sx_mm": max(bw_mm + 2.4, 15.5), "sy_mm": max(bh_mm + 2.2, 8.2), "h_mm": 14.5}
    if "xt30" in fn:
        return {"kind": "xt60", "mat": "xt60_yellow", "sx_mm": max(bw_mm + 1.8, 10.2), "sy_mm": max(bh_mm + 1.6, 5.2), "h_mm": 10.0}
    if "terminalblock_phoenix" in fn or "mkds" in fn:
        return {"kind": "phoenix", "mat": "phoenix_green", "sx_mm": max(bw_mm + 2.4, 10.2), "sy_mm": max(bh_mm + 5.8, 9.0), "h_mm": 12.0}
    if "jst_" in fn:
        is_xh = "jst_xh" in fn
        return {"kind": "jst", "mat": "jst_white", "sx_mm": max(bw_mm + 1.6, 5.5), "sy_mm": max(bh_mm + 1.0, 5.8 if is_xh else 4.5), "h_mm": 7.0 if is_xh else 4.4}
    if "pinheader" in fn:
        return {"kind": "pinheader", "mat": "ic_dark", "sx_mm": max(bw_mm + 1.0, 2.54), "sy_mm": max(bh_mm + 1.0, 2.54), "h_mm": 8.5}
    if "usb" in fn or "microsd" in fn or "dm3at" in fn:
        return {"kind": "shield", "mat": "stainless", "sx_mm": max(bw_mm, 8.9), "sy_mm": max(bh_mm, 7.3), "h_mm": 3.2}
    if "cp_elec" in fn:
        m = re.search(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", fp_name)
        diam = float(m.group(1)) if m else max(min(bw_mm, bh_mm), 6.3)
        ht = float(m.group(2)) if m else 10.0
        return {"kind": "ecap", "mat": "al_cap", "diam_mm": diam, "h_mm": ht}
    if "fuse" in fn or rn.startswith("F_"):
        return {"kind": "fuse", "mat": "fuse_body", "sx_mm": max(bw_mm, 3.2), "sy_mm": max(bh_mm, 1.6), "h_mm": 1.6}
    if "commonmodechoke" in fn or "l_bourns" in fn or "l_vishay" in fn or "srp1245" in fn or (rn.startswith("L_") and bw_mm > 3.0):
        ht = 4.5 if "srp1245" in fn else (2.2 if bw_mm < 6.0 else 3.8)
        return {"kind": "inductor", "mat": "ferrite", "sx_mm": max(bw_mm, 3.2), "sy_mm": max(bh_mm, 3.2), "h_mm": ht}
    if "led" in fn or rn.startswith("LED"):
        mat = "led_cyan" if ("CAN" in vn or "ECAT" in vn or "BLE" in vn or "LINK" in vn) else "led_green"
        return {"kind": "led", "mat": mat, "sx_mm": max(bw_mm, 1.6), "sy_mm": max(bh_mm, 0.9), "h_mm": 0.9}
    if any(k in fn for k in ("lqfp", "tqfp", "hvqfn", "qfn", "soic", "tssop", "sot-223", "sot-23", "tdson", "lga", "wlcsp", "dfb", "dfn")):
        if "lqfp-100" in fn or "lqfp-144" in fn:
            sx, sy, ht = 14.0, 14.0, 1.6
        elif "tqfp-64" in fn:
            sx, sy, ht = 10.0, 10.0, 1.4
        elif "hvqfn" in fn:
            sx, sy, ht = max(bw_mm - 0.6, 5.0), max(bh_mm - 0.6, 5.0), 1.0
        elif "tdson" in fn:
            sx, sy, ht = 5.2, 6.2, 1.2
        elif "soic-8" in fn:
            sx, sy, ht = 4.9, 3.9, 1.6
        else:
            sx, sy, ht = max(bw_mm * 0.80, 1.6), max(bh_mm * 0.80, 1.2), 1.0
        has_leads = any(k in fn for k in ("lqfp", "tqfp", "soic", "tssop", "sot-223", "sot-23"))
        return {"kind": "ic", "mat": "ic_dark", "sx_mm": sx, "sy_mm": sy, "h_mm": ht, "leads": has_leads, "lead_w": max(bw_mm, sx), "lead_h": max(bh_mm, sy)}
    if "crystal" in fn:
        return {"kind": "shield", "mat": "stainless", "sx_mm": max(bw_mm, 3.2), "sy_mm": max(bh_mm, 2.5), "h_mm": 0.9}
    if "c_" in fn or rn.startswith("C"):
        return {"kind": "smd_cap", "mat": "mlcc_tan", "sx_mm": max(bw_mm * 0.88, 1.0), "sy_mm": max(bh_mm * 0.92, 0.55), "h_mm": 0.9 if "1206" in fn else (0.7 if "0805" in fn else 0.5)}
    if "r_" in fn or rn.startswith("R") or "l_" in fn:
        return {"kind": "smd_res", "mat": "ic_dark", "sx_mm": max(bw_mm * 0.88, 1.0), "sy_mm": max(bh_mm * 0.92, 0.55), "h_mm": 0.65 if "2512" in fn else 0.45}
    return {"kind": "smd_res", "mat": "ic_dark", "sx_mm": max(bw_mm, 1.4), "sy_mm": max(bh_mm, 1.2), "h_mm": 0.8}


def parse_kicad_pcb(pcb_path: pathlib.Path) -> Dict[str, Any]:
    """Pure-stdlib parser extracting real outline, mounting holes, F.Cu traces, vias & footprints."""
    txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    circles: List[Tuple[float, float, float]] = []
    edge_pts: List[Tuple[float, float]] = []
    for tag in ("gr_line", "gr_circle", "gr_rect", "gr_arc"):
        for m in re.finditer(rf"\({tag}\b[\s\S]*?\n\t\)", txt):
            blk = m.group(0)
            if '"Edge.Cuts"' not in blk:
                continue
            if tag == "gr_circle":
                mc = re.search(r"\(center\s+([-\d.]+)\s+([-\d.]+)\)", blk)
                me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
                if mc and me:
                    cx, cy = float(mc.group(1)), float(mc.group(2))
                    ex, ey = float(me.group(1)), float(me.group(2))
                    circles.append((cx, cy, math.hypot(ex - cx, ey - cy)))
            else:
                for pkey in ("start", "end", "mid"):
                    mp = re.search(rf"\({pkey}\s+([-\d.]+)\s+([-\d.]+)\)", blk)
                    if mp:
                        edge_pts.append((float(mp.group(1)), float(mp.group(2))))

    if circles:
        radii = sorted(c[2] for c in circles)
        cx_mm, cy_mm = circles[0][0], circles[0][1]
        outline = {
            "shape": "annulus",
            "center_mm": [cx_mm, cy_mm],
            "r_inner_mm": round(radii[0], 3),
            "r_outer_mm": round(radii[-1], 3),
            "width_mm": round(radii[-1] * 2.0, 3),
            "height_mm": round(radii[-1] * 2.0, 3),
        }
    else:
        xs = [p[0] for p in edge_pts]
        ys = [p[1] for p in edge_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        cx_mm, cy_mm = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
        outline = {
            "shape": "rounded_rect",
            "center_mm": [cx_mm, cy_mm],
            "width_mm": round(max_x - min_x, 3),
            "height_mm": round(max_y - min_y, 3),
            "corner_r_mm": 3.0,
        }

    traces_fcu: List[List[float]] = []
    for m in re.finditer(
        r'\(segment\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)\s+\(width\s+([-\d.]+)\)\s+\(layer\s+"([^"]+)"\)',
        txt,
    ):
        x1, y1, x2, y2, w, layer = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), m.group(6)
        if layer == "F.Cu":
            traces_fcu.append([round(x1 - cx_mm, 3), round(-(y1 - cy_mm), 3), round(x2 - cx_mm, 3), round(-(y2 - cy_mm), 3), round(w, 3)])

    vias: List[List[float]] = []
    for m in re.finditer(r"\(via\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)\s+\(size\s+([-\d.]+)\)", txt):
        vx, vy, vs = float(m.group(1)), float(m.group(2)), float(m.group(3))
        vias.append([round(vx - cx_mm, 3), round(-(vy - cy_mm), 3), round(vs, 3)])

    footprints: List[Dict[str, Any]] = []
    mounting_holes_mm: List[Dict[str, Any]] = []
    key_connectors_mm: Dict[str, List[float]] = {}
    blocks = txt.split("\n\t(footprint ")[1:]
    for blk in blocks:
        fp_name = blk.split('"', 2)[1]
        m_at = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        m_ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        m_val = re.search(r'\(property\s+"Value"\s+"([^"]+)"', blk)
        m_lay = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not m_at:
            continue
        fx, fy, frot = float(m_at.group(1)), float(m_at.group(2)), float(m_at.group(3) or 0.0)
        lx, ly = fx - cx_mm, -(fy - cy_mm)
        ref = m_ref.group(1) if m_ref else ""
        val = m_val.group(1) if m_val else ""
        layer = m_lay.group(1) if m_lay else "F.Cu"
        pads = re.findall(
            r'\(pad\s+"[^"]*"\s+\w+\s+\w+\s+\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+[-\d.]+)?\)\s+\(size\s+([-\d.]+)\s+([-\d.]+)\)',
            blk,
        )
        pad_list = [[float(a), -float(b), float(w), float(h)] for a, b, w, h in pads]
        if pad_list:
            bw = max(px + pw * 0.5 for px, _, pw, _ in pad_list) - min(px - pw * 0.5 for px, _, pw, _ in pad_list)
            bh = max(py + ph * 0.5 for _, py, _, ph in pad_list) - min(py - ph * 0.5 for _, py, _, ph in pad_list)
        else:
            bw, bh = 1.6, 1.0
        info = _classify_kicad_footprint(fp_name, ref, val, bw, bh)
        if info["kind"] == "mounting_hole":
            mounting_holes_mm.append({"ref": ref, "x_mm": round(lx, 3), "y_mm": round(ly, 3), "diam_mm": 3.2})
        if ref.startswith("J_") or ref in ("U_H7", "U_ECAT", "U_MCU"):
            key_connectors_mm[ref] = [round(lx, 3), round(ly, 3)]
        footprints.append({
            "ref": ref, "val": val, "fp": fp_name, "layer": layer,
            "x_mm": round(lx, 3), "y_mm": round(ly, 3), "rot_deg": round(frot, 2),
            "bw_mm": round(bw, 3), "bh_mm": round(bh, 3),
            "pads": pad_list if info["kind"] != "mounting_hole" else [],
            "pkg": info,
        })

    return {
        "name": pcb_path.stem, "path": pcb_path.name, "outline": outline,
        "thickness_mm": 2.2 if "8l" in pcb_path.name else 1.6,
        "mounting_holes_mm": mounting_holes_mm, "key_connectors_mm": key_connectors_mm,
        "trace_count_fcu": len(traces_fcu), "via_count": len(vias),
        "footprint_count": len(footprints), "traces_fcu": traces_fcu,
        "vias": vias, "footprints": footprints,
    }


def _thigh_is_lower(label: str) -> bool:
    return any(label.startswith(p) for p in ("THG_305_", "THG_302_", "FST_T03_", "FST_T04_"))


def _shank_is_lower(label: str) -> bool:
    return any(label.startswith(p) for p in ("SHK_405_", "SHK_402_", "FST_S05_", "FST_S06_"))


def _classify_qdd_part(label: str) -> Tuple[int, str, str, int]:
    """Return (stage 1..3, role, screw_hint, sub_order 0..40) for Right Hip ASM-200A."""
    lb = label
    # Stage 01 (1..72): OPEN-AIR 18N20P BLDC -> Stator & Bearing -> 18 Wound Coils -> Rotor+20 Magnets -> Housing/Brake LAST!
    if "QDD_217_" in lb:
        return 1, "part", "X_POS", 0
    if "QDD_221_" in lb:
        return 1, "part", "X_POS", 2
    if "QDD_218_" in lb:
        m = re.search(r"(\d+)$", lb)
        idx = int(m.group(1)) if m else 1
        return 1, "part", "X_POS", 10 + idx
    if "QDD_219_" in lb:
        m = re.search(r"(\d+)$", lb)
        idx = int(m.group(1)) if m else 1
        return 1, "part", "X_POS", 26 + (idx % 10)
    if "QDD_220_" in lb:
        return 1, "part", "X_POS", 24
    if "QDD_201_" in lb:
        return 1, "part", "X_NEG", 40
    if "QDD_223_" in lb or "QDD_224_" in lb or "QDD_225B_" in lb:
        return 1, "part", "X_NEG", 42
    if "QDD_204_" in lb:
        return 1, "part", "X_POS", 44
    # Stage 02: Wolfrom 2-stage gearbox + RB8016 CRB
    if "QDD_210A_" in lb or "QDD_210K_" in lb:
        return 2, "part", "X_POS", 0
    if "QDD_211A_" in lb:
        return 2, "part", "X_POS", 5
    if "QDD_212A_" in lb or "QDD_213_" in lb:
        return 2, "part", "X_POS", 9
    if "QDD_210B_" in lb or "QDD_211B_" in lb:
        return 2, "part", "X_POS", 14
    if "QDD_212B_" in lb:
        return 2, "part", "X_POS", 18
    if "QDD_215_" in lb or "QDD_210C_" in lb:
        return 2, "part", "X_POS", 22
    if "QDD_205_" in lb or "QDD_206_" in lb:
        return 2, "part", "X_POS", 26
    if "QDD_207_" in lb:
        m = re.search(r"(\d+)$", lb)
        idx = int(m.group(1)) if m else 1
        return 2, "part", "X_POS", 28 + (idx % 16) // 2
    if "QDD_203_" in lb:
        return 2, "part", "X_POS", 36
    if "FST_Q04_" in lb:
        return 2, "bolt", "X_POS", 38
    # Stage 03: Output flange, dowels, bolts, standoffs, shroud, bezel, O-ring, washers & M3
    if "QDD_202_" in lb:
        return 3, "part", "X_POS", 2
    if "FST_Q03_" in lb:
        return 3, "dowel", "X_POS", 5
    if "FST_Q01_" in lb:
        return 3, "bolt", "X_POS", 8
    if "FST_Q07_" in lb:
        return 3, "standoff", "X_NEG", 12
    if "QDD_230_" in lb:
        return 3, "part", "X_NEG", 28
    if "QDD_228_" in lb or "QDD_229_" in lb:
        return 3, "part", "X_NEG", 31
    if "FST_Q06W_" in lb:
        return 3, "washer", "X_NEG", 34
    if "FST_Q05_" in lb:
        return 3, "bolt", "X_NEG", 36
    return 1, "part", "X_POS", 0


def _classify_pelvis_part(label: str) -> Tuple[int, str, Optional[str], str, int]:
    """Return (stage 4..8, role, screw_hint, rig_group, sub_order) for ASM-100 Pelvis."""
    lb = label
    rig_group = "root"
    if any(k in lb for k in (
        "PEL_105_HGW15CC_Carriage_-1", "PEL_102_Width_Arm_L", "PEL_102B_Forward_Hip_CArch_L",
        "PEL_106_Split_Collar_L", "PEL_107_Width_Cam_Lever_L", "PEL_107D_Brass_LeadNut_L",
        "PEL_103_Hip_Flange_PCD68_L", "PEL_103B_AP_Slider_L", "PEL_103C_Abd_Clevis_L",
        "FST_P16_CArch_Elbow_M6_L", "FST_P01_Hip_M6_L",
    )):
        rig_group = "pelvis_L"
    elif any(k in lb for k in (
        "PEL_105_HGW15CC_Carriage_1", "PEL_102_Width_Arm_R", "PEL_102B_Forward_Hip_CArch_R",
        "PEL_106_Split_Collar_R", "PEL_107_Width_Cam_Lever_R", "PEL_107D_Brass_LeadNut_R",
        "PEL_103_Hip_Flange_PCD68_R", "PEL_103B_AP_Slider_R", "PEL_103C_Abd_Clevis_R",
        "FST_P16_CArch_Elbow_M6_R", "FST_P01_Hip_M6_R",
    )):
        rig_group = "pelvis_R"

    if any(k in lb for k in ("PEL_101_", "PEL_109_", "PEL_113_", "PEL_121_")):
        return 4, "part", None, rig_group, 0
    if "FST_P04_" in lb:
        return 4, "bolt", "Y_NEG", rig_group, 18
    if any(k in lb for k in ("PEL_104_", "PEL_107_Detent_Scale", "PEL_107A_", "PEL_107B_", "PEL_107C_Vertical")):
        return 4, "part", None, rig_group, 10
    if "FST_P16_" in lb:
        return 5, "bolt", "Y_NEG", rig_group, 14
    if any(k in lb for k in ("PEL_105_", "PEL_102_", "PEL_102B_", "PEL_106_Split", "PEL_107_Width", "PEL_107D_")):
        return 5, "part", None, rig_group, 2
    if "FST_P01_" in lb:
        return 5, "bolt", ("X_POS" if "_R_" in lb else "X_NEG"), rig_group, 26
    if any(k in lb for k in ("PEL_103_", "PEL_103B_", "PEL_103C_")):
        return 5, "part", None, rig_group, 20
    if "FST_P10_" in lb:
        return 6, "standoff", "Y_NEG", rig_group, 14
    if any(k in lb for k in ("PEL_128_", "PEL_115_", "PEL_114C_", "PEL_125B_", "PEL_126B_")):
        return 6, "part", None, rig_group, 2 if "PEL_115" in lb or "PEL_128" in lb else 8
    if "FST_P08" in lb:
        return 8, "bolt", "Y_NEG", rig_group, 12
    if "FST_P07" in lb:
        return 8, "insert", "Y_NEG", rig_group, 8
    if any(k in lb for k in ("PEL_106B_", "PEL_107C_External")):
        return 8, "part", None, "root", 18
    if any(k in lb for k in ("PEL_125_Grab_Bracket",)):
        return 8, "part", None, rig_group, 20
    if any(k in lb for k in ("PEL_126_BWS_Pad", "PEL_126_BWS_Harness_DRing")):
        return 8, "part", None, rig_group, 30
    if any(k in lb for k in ("PEL_125_Therapist_Grab_Handle",)):
        return 8, "part", None, rig_group, 38
    return 8, "part", None, rig_group, 2


def _classify_thigh_part(label: str) -> Tuple[str, str, int]:
    """Return (role, screw_hint, sub_order 0..38) for ASM-300 Right Thigh piece-by-piece."""
    lb = label
    if "THG_301_" in lb: return "part", "X_NEG", 0
    if "FST_T_Hip_Dowel" in lb: return "dowel", "X_NEG", 3
    if "FST_T_Hip_M6" in lb: return "bolt", "X_NEG", 5
    if "THG_303_GFRP_Galvanic_Sleeve_Upper" in lb: return "part", "Z_POS", 8
    if "THG_304_" in lb: return "part", "Z_POS", 11
    if "THG_303_GFRP_Galvanic_Sleeve_Lower" in lb: return "part", "Z_NEG", 14
    if "THG_307_" in lb: return "part", "Z_NEG", 16
    if "FST_T01_" in lb: return "bolt", "Y_NEG", 18
    if "FST_T02_" in lb: return "nut", "Y_POS", 20
    if "THG_308_" in lb or "THG_309_" in lb: return "part", "Y_NEG", 21
    if "THG_305_" in lb: return "part", "Z_NEG", 23
    if "THG_302_" in lb: return "part", "Z_NEG", 26
    if "FST_T04_" in lb: return "dowel", "X_NEG", 28
    if "FST_T03_" in lb: return "bolt", "X_NEG", 29
    if "THG_310B_" in lb or "THG_310_" in lb or "THG_311_" in lb: return "part", "X_NEG", 31
    if "THG_312_" in lb or "THG_313_" in lb: return "part", "X_NEG", 33
    if "THG_306_" in lb: return "part", "Y_POS", 38  # Raceway cover snaps ON LAST over cables!
    return "part", "X_NEG", 20


def _classify_shank_part(label: str) -> Tuple[str, str, int]:
    """Return (role, screw_hint, sub_order 0..38) for ASM-400 Right Shank piece-by-piece."""
    lb = label
    if "SHK_401_" in lb: return "part", "X_NEG", 0
    if "FST_S04_" in lb: return "dowel", "X_NEG", 3
    if "FST_S01_" in lb: return "bolt", "X_NEG", 5
    if "SHK_403_GFRP_Galvanic_Sleeve_Upper" in lb: return "part", "Z_POS", 8
    if "SHK_404_" in lb: return "part", "Z_POS", 11
    if "SHK_403_GFRP_Galvanic_Sleeve_Lower" in lb: return "part", "Z_NEG", 14
    if "SHK_406_Teal_Split" in lb: return "part", "Z_NEG", 16
    if "FST_S02_" in lb: return "bolt", "Y_NEG", 18
    if "FST_S07_" in lb: return "nut", "Y_POS", 20
    if "SHK_407_" in lb or "SHK_406_Cam" in lb: return "part", "Y_NEG", 21
    if "SHK_405_" in lb: return "part", "Z_NEG", 23
    if "SHK_402_" in lb: return "part", "Z_NEG", 26
    if "FST_S06_" in lb: return "dowel", "X_NEG", 28
    if "FST_S05_" in lb: return "bolt", "X_NEG", 29
    if "SHK_408B_" in lb or "SHK_408_PA12" in lb or "SHK_409_" in lb: return "part", "X_NEG", 31
    if "SHK_408_Cam" in lb or "SHK_411_" in lb: return "part", "X_NEG", 33
    if "SHK_410_" in lb: return "part", "Y_POS", 38  # Raceway cover snaps ON LAST over cables!
    return "part", "X_NEG", 20


def _classify_foot_part(label: str) -> Tuple[str, str, int]:
    lb = label
    if "FT_507" in lb: return "part", "Z_NEG", 0
    if "FT_501A" in lb or "FT_501B" in lb: return "part", "Z_POS", 4
    if "FT_503_" in lb or "FT_501C" in lb or "FT_501D" in lb: return "part", "Z_POS", 7
    if "FST_F_Rail_M4" in lb: return "bolt", "Z_POS", 9
    if "FT_504" in lb or "FT_512" in lb: return "part", "Z_POS", 12
    if "FT_508" in lb: return "part", "Z_POS", 15
    if "FT_502A" in lb: return "part", "Z_POS", 18
    if "FST_F_Yoke_M6" in lb: return "bolt", "Z_NEG", 20
    if "FST_F02_" in lb: return "nut", "Z_POS", 22
    if "FT_502B" in lb or "FT_502C" in lb: return "part", "X_POS", 24
    if "FST_F09_Height" in lb: return "bolt", "X_POS", 26
    if "FST_F09_Stirrup" in lb: return "bolt", "X_POS", 28
    if "FT_509" in lb or "FT_501E" in lb or "FT_510" in lb: return "part", "Z_POS", 30
    if "FT_511" in lb or "FT_501F" in lb: return "part", "Z_POS", 32
    if "FT_505" in lb: return "part", "X_POS", 34
    return "part", "Z_POS", 16


def _classify_ankle_qdd_part(label: str) -> Tuple[str, str, int]:
    lb = label
    if "QDC_251_" in lb: return "part", "X_NEG", 30
    if "QDC_255_" in lb: return "part", "X_NEG", 32
    if "QDC_254_" in lb: return "part", "X_NEG", 34
    if "QDC_253_RB6013_Outer" in lb or "QDC_253_RB6013_Inner" in lb: return "part", "X_NEG", 36
    if "QDC_253_RB6013_Roller" in lb: return "part", "X_NEG", 38
    if "QDC_252_" in lb or "QDC_258_" in lb: return "part", "X_NEG", 40
    if "FST_C01_" in lb: return "bolt", "X_NEG", 42
    if "QDC_259_" in lb: return "standoff", "X_POS", 44
    if "QDC_256_" in lb: return "part", "X_POS", 45
    if "QDC_257_" in lb: return "part", "X_POS", 47
    return "part", "X_POS", 38


def _drill_solid_cylinders(solid: Any, holes: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float]]) -> Tuple[Any, int]:
    from build123d import Align, Axis, Cylinder, Location, Vector

    cur = solid
    ok_count = 0
    orig_label = solid.label
    orig_color = solid.color
    for origin, axis_t, rad_mm, len_mm in holes:
        try:
            cyl = Cylinder(radius=rad_mm, height=len_mm, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            ax = Vector(*axis_t).normalized()
            z_ax = Vector(0.0, 0.0, 1.0)
            dot = max(-1.0, min(1.0, z_ax.dot(ax)))
            if dot < 0.9999:
                if dot < -0.9999:
                    cyl = cyl.rotate(Axis.X, 180.0)
                else:
                    rot_ax = z_ax.cross(ax).normalized()
                    cyl = cyl.rotate(Axis((0, 0, 0), tuple(rot_ax)), math.degrees(math.acos(dot)))
            res = cur.cut(cyl.moved(Location(origin)))
            if res is not None and len(res.solids()) > 0:
                cur = res
                ok_count += 1
        except Exception:
            continue
    cur.label = orig_label
    cur.color = orig_color
    return cur, ok_count


def export_real_exo_brep_cache(brep_dir: pathlib.Path, cache_path: pathlib.Path, tolerance_mm: float = 0.45) -> Dict[str, Any]:
    """Export real hole-drilled B-Rep solids + individual right-leg modules + real PC-ABS covers."""
    import runpy
    from build123d import Axis, Color, Location, Plane

    covers_dir = brep_dir.parent / "product_design_covers"
    ns100 = runpy.run_path(str(brep_dir / "asm100_pelvis_chassis_shell.py"))
    ns200 = runpy.run_path(str(brep_dir / "asm200_qdd_joint_actuator.py"))
    ns200b = runpy.run_path(str(brep_dir / "asm200b_compact_qdd_actuator.py"))
    ns300 = runpy.run_path(str(brep_dir / "asm300_thigh_telescoping_module.py"))
    ns400 = runpy.run_path(str(brep_dir / "asm400_shank_telescoping_module.py"))
    ns500 = runpy.run_path(str(brep_dir / "asm500_afo_shoe_adjuster_module.py"))
    cov_ns = runpy.run_path(str(covers_dir / "build_exo12dof_product_covers.py"))

    def _xform_solids(src: List[Any], loc: Any, rot_axis: Any = None, rot_deg: float = 0.0) -> List[Any]:
        out = []
        for s in src:
            sh = s.rotate(rot_axis, rot_deg) if (rot_axis is not None and abs(rot_deg) > 1e-4) else s
            sh = sh.moved(loc)
            sh.label = s.label
            sh.color = s.color
            out.append(sh)
        return out

    def _mirror_yz(src: List[Any]) -> List[Any]:
        out = []
        for s in src:
            try:
                ms = s.mirror(Plane.YZ)
                ms.label = s.label
                ms.color = s.color
                out.append(ms)
            except Exception:
                out.append(s)
        return out

    def _ser(s: Any, stage: int, role: str, axis_hint: Optional[str], rig_group: str, mod_group: str, sub_order: int, tol_mm: float = 0.55) -> Optional[Dict[str, Any]]:
        bb = s.bounding_box()
        v_raw, t_raw = s.tessellate(tol_mm, 0.38)
        if not v_raw or not t_raw:
            return None
        c = s.color
        rgba = [round(float(v), 3) for v in (c if c is not None else (0.72, 0.75, 0.80, 1.0))]
        return {
            "label": s.label,
            "stage": stage,
            "role": role,
            "axis_hint": axis_hint,
            "rig_group": rig_group,
            "mod_group": mod_group,
            "sub_order": sub_order,
            "rgba": rgba,
            "bbox_min_m": [round(bb.min.X * 0.001, 5), round(bb.min.Y * 0.001, 5), round(bb.min.Z * 0.001, 5)],
            "bbox_max_m": [round(bb.max.X * 0.001, 5), round(bb.max.Y * 0.001, 5), round(bb.max.Z * 0.001, 5)],
            "verts": [[round(v.X * 0.001, 5), round(v.Y * 0.001, 5), round(v.Z * 0.001, 5)] for v in v_raw],
            "tris": [[int(a), int(b), int(cc)] for a, b, cc in t_raw],
        }

    def _merge_by_color(sols_list: List[Any], group_name: str, stage: int, rig_group: str, mod_group: str, sub_order: int = 0, tol_mm: float = 0.85) -> List[Dict[str, Any]]:
        buckets: Dict[Tuple[float, float, float, float], Dict[str, Any]] = {}
        for s in sols_list:
            v_raw, t_raw = s.tessellate(tol_mm, 0.45)
            if not v_raw or not t_raw:
                continue
            c = s.color
            rgba = tuple(round(float(v), 2) for v in (c if c is not None else (0.68, 0.71, 0.76, 1.0)))
            if rgba not in buckets:
                buckets[rgba] = {"verts": [], "tris": [], "bmin": [1e9, 1e9, 1e9], "bmax": [-1e9, -1e9, -1e9]}
            bk = buckets[rgba]
            base = len(bk["verts"])
            for v in v_raw:
                vx, vy, vz = round(v.X * 0.001, 4), round(v.Y * 0.001, 4), round(v.Z * 0.001, 4)
                bk["verts"].append([vx, vy, vz])
                if vx < bk["bmin"][0]: bk["bmin"][0] = vx
                if vy < bk["bmin"][1]: bk["bmin"][1] = vy
                if vz < bk["bmin"][2]: bk["bmin"][2] = vz
                if vx > bk["bmax"][0]: bk["bmax"][0] = vx
                if vy > bk["bmax"][1]: bk["bmax"][1] = vy
                if vz > bk["bmax"][2]: bk["bmax"][2] = vz
            for a, b, cc in t_raw:
                bk["tris"].append([base + int(a), base + int(b), base + int(cc)])
        return [
            {
                "label": f"{group_name}_{idx:02d}", "stage": stage, "role": "limb", "axis_hint": None,
                "rig_group": rig_group, "mod_group": mod_group, "sub_order": sub_order,
                "rgba": list(rgba), "bbox_min_m": bk["bmin"], "bbox_max_m": bk["bmax"],
                "verts": bk["verts"], "tris": bk["tris"],
            }
            for idx, (rgba, bk) in enumerate(buckets.items())
        ]

    # Exact Zero-Collision Mated Coords (mm)
    sk = STACKUP_MM
    y_hip, z_hip, z_knee, z_ankle, z_floor = sk["y_hip"], sk["z_hip"], sk["z_knee"], sk["z_ankle"], sk["z_floor"]

    # 1. Right Hip ASM-200A (CORRECT orientation: rotY(+90) so stator/shroud meets PEL_103 at X=194.1, QDD_202 PCD52 output @ X=273.0!)
    asm200_r = [
        s.rotate(Axis.Y, 90.0).moved(Location((sk["hip_qdd_x_r"], y_hip, z_hip)))
        for s in ns200["solids"]
        if not s.label.startswith(SKIP_PLACEHOLDER_PREFIXES)
    ]
    for dst, src in zip(asm200_r, [s for s in ns200["solids"] if not s.label.startswith(SKIP_PLACEHOLDER_PREFIXES)]):
        dst.label = src.label
        dst.color = src.color

    # 2. Drill REAL OpenCASCADE bolt holes + cable exit ports on ASM-100 & Right Hip ASM-200A!
    rail_holes_y = [(-120.0 + i * 30.0, -20.0, z_r) for z_r in (-48.0, 48.0) for i in range(9)]
    spine_holes = [((x, -12.0, z), (0, 1, 0), 2.2, 34.0) for (x, _, z) in rail_holes_y]
    for sx in (-1.0, 1.0):
        for z_tb in (-72.0, 72.0):
            spine_holes.append(((sx * 136.5, -6.0, z_tb), (0, 1, 0), 2.6, 26.0))
        spine_holes.append(((sx * 116.0, -6.0, 72.0), (0, 1, 0), 2.6, 26.0))

    rail1_holes = [((-120.0 + i * 30.0, -19.5, -48.0), (0, 1, 0), 2.3, 28.0) for i in range(9)]
    rail2_holes = [((-120.0 + i * 30.0, -19.5, 48.0), (0, 1, 0), 2.3, 28.0) for i in range(9)]
    elbow_holes_l = [((-176.0, -44.0, z), (0, 1, 0), 3.3, 48.0) for z in (-18.0, 18.0)]
    elbow_holes_r = [((176.0, -44.0, z), (0, 1, 0), 3.3, 48.0) for z in (-18.0, 18.0)]
    hip_pcd_holes_r, hip_pcd_holes_l = [], []
    for k in range(6):
        ang = math.radians(k * 60.0)
        hy, hz = y_hip + 34.0 * math.cos(ang), 34.0 * math.sin(ang)
        hip_pcd_holes_r.append(((189.0, hy, hz), (1, 0, 0), 3.3, 44.0))
        hip_pcd_holes_l.append(((-189.0, hy, hz), (1, 0, 0), 3.3, 44.0))

    shell_holes = [((xs, -138.0, zs), (0, 1, 0), 1.85, 24.0) for xs in (-132.0, -44.0, 44.0, 132.0) for zs in (-96.0, 96.0)]
    for sx in (-1.0, 1.0):
        for z_tb in (-72.0, 72.0):
            shell_holes.append(((sx * 134.0, -138.0, z_tb), (0, 1, 0), 3.3, 26.0))
        shell_holes.append(((sx * 116.0, -36.0, 114.0), (0, 0, 1), 3.3, 20.0))
        # REAL IP54 Cable Exit Ports (Z=+68 mm, strictly ABOVE PEL_102 Z_max=58 & PEL_102B Z_max=43!)
        shell_holes.append(((sx * 149.0, -64.0, 68.0), (1, 0, 0), 8.0, 20.0))
    # Top E-Stop cable bore + synchronized waist-width dial shaft bore + Left charge dock pass-through
    shell_holes.append(((0.0, -68.0, 114.0), (0, 0, 1), 5.5, 20.0))
    shell_holes.append(((0.0, -32.0, 114.0), (0, 0, 1), 5.2, 20.0))
    shell_holes.append(((-149.0, -94.0, 2.0), (1, 0, 0), 7.0, 20.0))

    qdd_housing_holes, qdd_flange_holes = [], []
    for s in asm200_r:
        bb = s.bounding_box()
        ctr = ((bb.min.X + bb.max.X) * 0.5, (bb.min.Y + bb.max.Y) * 0.5, (bb.min.Z + bb.max.Z) * 0.5)
        if s.label.startswith("FST_Q04_"):
            qdd_housing_holes.append((ctr, (1, 0, 0), 2.3, 28.0))
        elif s.label.startswith("FST_Q05_"):
            qdd_housing_holes.append((ctr, (1, 0, 0), 1.85, 28.0))
        elif s.label.startswith("FST_Q01_"):
            qdd_flange_holes.append((ctr, (1, 0, 0), 3.3, 36.0))
    # Cable port notch in QDD_228 top-rear edge so incoming harness enters cleanly
    qdd_shroud_holes = [h for h in qdd_housing_holes if h[2] < 2.0] + [((200.5, 116.6, 52.0), (0, 0, 1), 7.0, 22.0)]

    drilled_total = 0
    exported: List[Dict[str, Any]] = []

    # Export Right Hip ASM-200A (real stator, 20 N/S arc magnets, rotor; QDD_218 replaced by 216-turn Blender coils!)
    for s in asm200_r:
        lb = s.label
        if lb.startswith("QDD_218_"):
            continue
        holes = []
        if lb == "QDD_201_Finned_Al7075_Housing": holes = qdd_housing_holes
        elif lb == "QDD_202_Output_Flange_PCD52": holes = qdd_flange_holes
        elif lb == "QDD_228_PCABS_White_Shroud": holes = qdd_shroud_holes
        if holes:
            s, cnt = _drill_solid_cylinders(s, holes)
            drilled_total += cnt
        st_num, role, ax_h, sub_ord = _classify_qdd_part(lb)
        rec = _ser(s, st_num, role, ax_h, "pelvis_R", "MOD_HipR", sub_ord, tol_mm=tolerance_mm)
        if rec: exported.append(rec)

    # Export ASM-100 Pelvis (individual solids -> Stages 04-08!)
    for s in ns100["solids"]:
        lb = s.label
        if lb.startswith(SKIP_PLACEHOLDER_PREFIXES):
            continue
        if "PEL_115_Battery_48V_15S4P_Cassette" in lb:
            s.color = Color(0.09, 0.11, 0.15, 1.0)
        holes = []
        if lb == "PEL_101_CNC_Al7075_Pelvic_Spine": holes = spine_holes
        elif lb == "PEL_104_HGR15R_Rail_1": holes = rail1_holes
        elif lb == "PEL_104_HGR15R_Rail_2": holes = rail2_holes
        elif lb == "PEL_102_Width_Arm_L": holes = elbow_holes_l
        elif lb == "PEL_102_Width_Arm_R": holes = elbow_holes_r
        elif lb == "PEL_102B_Forward_Hip_CArch_L": holes = elbow_holes_l + hip_pcd_holes_l
        elif lb == "PEL_102B_Forward_Hip_CArch_R": holes = elbow_holes_r + hip_pcd_holes_r
        elif lb == "PEL_103_Hip_Flange_PCD68_L": holes = hip_pcd_holes_l
        elif lb == "PEL_103_Hip_Flange_PCD68_R": holes = hip_pcd_holes_r
        elif lb == "PEL_108_PCABS_White_Backpack_Shell": holes = shell_holes
        elif lb.startswith("PEL_125_Grab_Bracket_"):
            sx, zt = (-1.0 if "_L_" in lb else 1.0), (-72.0 if lb.endswith("_1") else 72.0)
            holes = [((sx * 134.0, -152.0, zt), (0, 1, 0), 3.3, 36.0), ((sx * 134.0, -163.0, zt), (1, 0, 0), 2.7, 26.0)]
        elif lb.startswith("PEL_125B_Internal_TieBar_"):
            sx, zt = (-1.0 if "_L_" in lb else 1.0), (-72.0 if lb.endswith("_1") else 72.0)
            holes = [((sx * 136.5, -130.0, zt), (0, 1, 0), 3.3, 24.0), ((sx * 136.5, -16.0, zt), (0, 1, 0), 2.7, 24.0)]
        elif lb.startswith("PEL_126_BWS_Pad_"):
            holes = [(((-1.0 if "_L" in lb else 1.0) * 116.0, -36.0, 117.2), (0, 0, 1), 3.3, 16.0)]
        elif lb.startswith("PEL_126B_Internal_Gusset_"):
            holes = [(((-1.0 if "_L" in lb else 1.0) * 116.0, -18.0, 106.0), (0, 0, 1), 3.3, 20.0)]
        if holes:
            s, cnt = _drill_solid_cylinders(s, holes)
            drilled_total += cnt
        st_num, role, ax_h, rig_g, sub_ord = _classify_pelvis_part(lb)
        rec = _ser(s, st_num, role, ax_h, rig_g, "root", sub_ord, tol_mm=tolerance_mm)
        if rec: exported.append(rec)

    # 3. Export Right Leg Modules PIECE-BY-PIECE (Stages 09, 10, 11!)
    qdd_a_raw = list(ns200["solids"])
    qdd_b_raw = list(ns200b["solids"])
    thg_raw = list(ns300["solids"])
    shk_raw = list(ns400["solids"])
    afo_raw, _ = ns500["build_asm500"]()

    # Right Thigh ASM-300 (36 individual solids -> Stage 09!)
    for s in _xform_solids(thg_raw, Location((sk["thigh_x_r"], y_hip, z_knee))):
        role, ax_h, sub_ord = _classify_thigh_part(s.label)
        is_lo = _thigh_is_lower(s.label)
        rec = _ser(s, 9, role, ax_h, ("thigh_ext_R" if is_lo else "pelvis_R"), ("MOD_ThighLo_R" if is_lo else "MOD_ThighUp_R"), sub_ord, tol_mm=0.65)
        if rec: exported.append(rec)

    # Right Shank ASM-400 (36 individual solids -> Stage 10!)
    for s in _xform_solids(shk_raw, Location((sk["shank_x_r"], y_hip, z_ankle))):
        role, ax_h, sub_ord = _classify_shank_part(s.label)
        is_lo = _shank_is_lower(s.label)
        rec = _ser(s, 10, role, ax_h, ("shank_ext_R" if is_lo else "thigh_ext_R"), ("MOD_ShankLo_R" if is_lo else "MOD_ShankUp_R"), sub_ord, tol_mm=0.65)
        if rec: exported.append(rec)

    # Right AFO Foot ASM-500 (59 individual solids -> Stage 11!)
    for s in _xform_solids(afo_raw, Location((sk["foot_x_r"], y_hip, z_floor))):
        role, ax_h, sub_ord = _classify_foot_part(s.label)
        rec = _ser(s, 11, role, ax_h, "shank_ext_R", "MOD_Foot_R", sub_ord, tol_mm=0.65)
        if rec: exported.append(rec)

    # Right Ankle DF ASM-200B (37 individual solids -> Stage 11, flush coaxial SHK_402 <-> QDC <-> FT_502B!)
    for s in _xform_solids(qdd_b_raw, Location((sk["ankle_qdd_x_r"], y_hip, z_ankle)), Axis.Y, -90.0):
        role, ax_h, sub_ord = _classify_ankle_qdd_part(s.label)
        rec = _ser(s, 11, role, ax_h, "shank_ext_R", "MOD_Foot_R", sub_ord, tol_mm=0.60)
        if rec: exported.append(rec)

    # 4. Export Knee QDDs (L/R) + Left Leg Modules color-merged (Stage 12 zero-collision stackup!)
    limb_batches: List[Dict[str, Any]] = []
    # Right Knee QDD (rotY -90 at X=361.1 -> QDD_202 flush to THG_302 @ 283.0!)
    rk_qdd = _xform_solids(qdd_a_raw, Location((sk["knee_qdd_x_r"], y_hip, z_knee)), Axis.Y, -90.0)
    limb_batches.extend(_merge_by_color(rk_qdd, "LIMB_Knee_R", 12, "thigh_ext_R", "root", 14))

    # Left Leg (exact Plane.YZ mirror of Right Leg!)
    lh_qdd = _xform_solids(qdd_a_raw, Location((-sk["hip_qdd_x_r"], y_hip, z_hip)), Axis.Y, -90.0)
    limb_batches.extend(_merge_by_color(lh_qdd, "LIMB_HipFlex_L", 12, "pelvis_L", "root", 6))

    thg_l = _xform_solids(_mirror_yz(thg_raw), Location((-sk["thigh_x_r"], y_hip, z_knee)))
    limb_batches.extend(_merge_by_color([s for s in thg_l if not _thigh_is_lower(s.label)], "LIMB_ThighUp_L", 12, "pelvis_L", "root", 10))
    limb_batches.extend(_merge_by_color([s for s in thg_l if _thigh_is_lower(s.label)], "LIMB_ThighLo_L", 12, "thigh_ext_L", "root", 12))

    lk_qdd = _xform_solids(qdd_a_raw, Location((-sk["knee_qdd_x_r"], y_hip, z_knee)), Axis.Y, 90.0)
    limb_batches.extend(_merge_by_color(lk_qdd, "LIMB_Knee_L", 12, "thigh_ext_L", "root", 14))

    shk_l = _xform_solids(_mirror_yz(shk_raw), Location((-sk["shank_x_r"], y_hip, z_ankle)))
    limb_batches.extend(_merge_by_color([s for s in shk_l if not _shank_is_lower(s.label)], "LIMB_ShankUp_L", 12, "thigh_ext_L", "root", 18))
    limb_batches.extend(_merge_by_color([s for s in shk_l if _shank_is_lower(s.label)], "LIMB_ShankLo_L", 12, "shank_ext_L", "root", 20))

    la_qdd = _xform_solids(qdd_b_raw, Location((-sk["ankle_qdd_x_r"], y_hip, z_ankle)), Axis.Y, 90.0)
    limb_batches.extend(_merge_by_color(la_qdd, "LIMB_AnkleDF_L", 12, "shank_ext_L", "root", 24))

    afo_l = _xform_solids(_mirror_yz(afo_raw), Location((-sk["foot_x_r"], y_hip, z_floor)))
    limb_batches.extend(_merge_by_color(afo_l, "LIMB_AFO_L", 12, "shank_ext_L", "root", 26))
    exported.extend(limb_batches)

    # 5. Export REAL Industrial Design PC-ABS Product Covers (Stage 13!)
    cover_count = 0
    c_pearl = Color(0.85, 0.88, 0.92, 1.0)
    c_slate = Color(0.18, 0.22, 0.28, 1.0)

    def _add_cover(shape: Any, label: str, rig_group: str, sub_order: int, col: Any = c_pearl):
        nonlocal cover_count
        shape.label = label
        shape.color = col
        rec = _ser(shape, 13, "cover", None, rig_group, "root", sub_order, tol_mm=0.75)
        if rec:
            exported.append(rec)
            cover_count += 1

    # Pelvis Aero Cowl: raw (360,168,70) -> rotX(+90) maps opening to +Y spine, dome to -Y rear!
    p_cowl = cov_ns["build_pelvis_aero_cowl"]().scale(1.0)
    p_cowl = p_cowl.rotate(Axis.X, 90.0).moved(Location((0.0, -78.0, 0.0)))
    p_cowl_rec = _ser(p_cowl, 13, "cover", None, "root", "root", 2, tol_mm=0.85)
    if p_cowl_rec:
        p_cowl_rec["label"] = "EXO_ID_01_Pelvis_Aero_Cowl"
        p_cowl_rec["rgba"] = [0.85, 0.88, 0.92, 1.0]
        p_cowl_rec["scale_xyz"] = [0.835, 1.0, 1.36]
        exported.append(p_cowl_rec)
        cover_count += 1

    p_flap = cov_ns["build_pelvis_io_flap"]().rotate(Axis.X, 90.0).moved(Location((-104.0, -150.5, -36.0)))
    _add_cover(p_flap, "EXO_ID_01B_IP54_IO_Flap", "root", 6, c_slate)

    # QDD Joint Shrouds (Hip L/R outboard @ ±283 mm & Knee L/R outboard @ ±326 mm!)
    q_shroud_raw = cov_ns["build_qdd_joint_shroud"]()
    for label, x_pos, rot_y, rig_g, ord_i in (
        ("EXO_ID_02_QDD_Shroud_Hip_R", 283.0, 90.0, "pelvis_R", 10),
        ("EXO_ID_02_QDD_Shroud_Hip_L", -283.0, -90.0, "pelvis_L", 12),
        ("EXO_ID_02_QDD_Shroud_Knee_R", 326.0, 90.0, "thigh_ext_R", 16),
        ("EXO_ID_02_QDD_Shroud_Knee_L", -326.0, -90.0, "thigh_ext_L", 18),
    ):
        qs = q_shroud_raw.rotate(Axis.Y, rot_y).moved(Location((x_pos, y_hip, (z_hip if "Hip" in label else z_knee))))
        _add_cover(qs, label, rig_g, ord_i, c_pearl)

    # Thigh Fairing Shells (upper tube THG_304 -> rides on pelvis_L/R so lower slider telescopes out!)
    thg_cov_raw = cov_ns["build_thigh_fairing_shell"]()
    for side, sx, ord_i in (("R", 1.0, 22), ("L", -1.0, 24)):
        tc = thg_cov_raw.rotate(Axis.Y, sx * 90.0).moved(Location((sx * 290.0, y_hip, -146.0)))
        t_rec = _ser(tc, 13, "cover", None, f"pelvis_{side}", "root", ord_i, tol_mm=0.80)
        if t_rec:
            t_rec["label"] = f"EXO_ID_03_Thigh_Fairing_{side}"
            t_rec["rgba"] = [0.85, 0.88, 0.92, 1.0]
            t_rec["scale_xyz"] = [0.82, 0.68, 0.68]
            exported.append(t_rec)
            cover_count += 1

    # Shank Shin Guards (upper tube SHK_404 -> rides on thigh_ext_L/R so lower slider telescopes out!)
    shk_cov_raw = cov_ns["build_shank_shin_guard"]()
    for side, sx, ord_i in (("R", 1.0, 28), ("L", -1.0, 30)):
        sc = shk_cov_raw.rotate(Axis.Y, sx * 90.0).moved(Location((sx * 278.0, y_hip, -558.0)))
        s_rec = _ser(sc, 13, "cover", None, f"thigh_ext_{side}", "root", ord_i, tol_mm=0.80)
        if s_rec:
            s_rec["label"] = f"EXO_ID_04_Shank_Shin_Guard_{side}"
            s_rec["rgba"] = [0.85, 0.88, 0.92, 1.0]
            s_rec["scale_xyz"] = [0.82, 0.68, 0.72]
            exported.append(s_rec)
            cover_count += 1

    pcb_placements = {
        "pelvic_hub_8l": {
            "stage": 6, "rig_group": "root", "mod_group": "root", "label": "REAL_PCB_PelvicHub_8L",
            "center_m": [0.072, -0.0591, 0.0], "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0], "bolt_len_m": 0.0085, "standoff_len_m": 0.0049,
        },
        "bms_charger_4l": {
            "stage": 6, "rig_group": "root", "mod_group": "root", "label": "REAL_PCB_BMS_Charger_4L",
            "center_m": [-0.066, -0.1208, 0.048], "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0], "bolt_len_m": 0.0080, "standoff_len_m": 0.0040,
        },
        "joint_ring_6l": {
            "stage": 3, "rig_group": "pelvis_R", "mod_group": "MOD_HipR", "label": "REAL_PCB_JointRing_6L",
            # QDD_226 local Z=[6.8,8.4] after rotY(+90) + move(194.9, 116.6, 0) -> X=[201.7, 203.3] -> cx=202.5, components face -X!
            "center_m": [0.2025, 0.1166, 0.0], "euler_deg": [0.0, -90.0, 0.0],
            "screw_dir": [-1.0, 0.0, 0.0], "bolt_len_m": 0.0075, "standoff_len_m": 0.0036,
        },
    }

    payload = {
        "schema": "exo12dof_real_brep_cache_v3",
        "solid_count": len(exported),
        "drilled_hole_count": drilled_total,
        "limb_batch_count": len(limb_batches),
        "cover_count": cover_count,
        "stackup_mm": STACKUP_MM,
        "pcb_placements": pcb_placements,
        "solids": exported,
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return {
        "cache_path": str(cache_path),
        "solid_count": len(exported),
        "drilled_hole_count": drilled_total,
        "limb_batch_count": len(limb_batches),
        "cover_count": cover_count,
        "size_mb": round(cache_path.stat().st_size / (1024 * 1024), 2),
    }


def _fastener_kinematics_spec(axis_dir: Tuple[float, float, float], pitch_m: float = 0.0007, turns: float = 4.0) -> Dict[str, Any]:
    engage_m = round(pitch_m * turns, 5)
    return {
        "axis_dir": list(axis_dir), "approach_m": 0.044, "engage_m": max(engage_m, 0.0045),
        "pitch_m": pitch_m, "turns": turns, "approach_frac": 0.42, "rotation_mode": "QUATERNION",
    }


def build_step_assembly_manifest(fps: int = DEFAULT_FPS, pcb_dir: Optional[pathlib.Path] = None, mode: str = "standard") -> Dict[str, Any]:
    is_commercial = mode == "commercial"
    active_stages = COMMERCIAL_STAGES if is_commercial else STAGES
    active_hud = COMMERCIAL_HUD_EVENTS if is_commercial else STAGE_HUD_EVENTS
    active_total = COMMERCIAL_TOTAL_FRAMES if is_commercial else TOTAL_FRAMES
    active_sizing = COMMERCIAL_SIZING_MOTIONS_SPEC if is_commercial else SIZING_MOTIONS_SPEC

    pdir = pcb_dir or _default_pcb_dir()
    pcbs_summary: Dict[str, Any] = {}
    total_fps = total_traces = total_vias = 0
    for key, fname in REAL_PCB_FILES.items():
        fp = pdir / fname
        if fp.exists():
            parsed = parse_kicad_pcb(fp)
            pcbs_summary[key] = {
                "file": fname, "outline": parsed["outline"],
                "footprints": parsed["footprint_count"], "traces_fcu": parsed["trace_count_fcu"],
                "vias": parsed["via_count"], "mounting_holes": len(parsed["mounting_holes_mm"]),
            }
            total_fps += parsed["footprint_count"]
            total_traces += parsed["trace_count_fcu"]
            total_vias += parsed["via_count"]

    return {
        "schema": "gait_robot_real_cad_kicad_assembly_v4",
        "tier": "normal",
        "display_name": "NORMAL (EXO-12DOF) — 18 kg Clinical 12-DOF SCI",
        "mode": mode,
        "coordinate_system": "REP-103 (meters, Z-up)",
        "fps": int(fps),
        "total_frames": active_total,
        "duration_s": round(active_total / float(fps), 2),
        "floor_z_m": FLOOR_Z_M,
        "stages": active_stages,
        "hud_events": active_hud,
        "stackup_mm": STACKUP_MM,
        "product_covers": PRODUCT_COVER_SPECS,
        "cable_harnesses": CABLE_HARNESS_SPECS,
        "sizing_motions": active_sizing,
        "fastener_kinematics": {
            "m3_pcb": _fastener_kinematics_spec((0.0, -1.0, 0.0), pitch_m=0.0005, turns=5.0),
            "m4_rail": _fastener_kinematics_spec((0.0, -1.0, 0.0), pitch_m=0.0007, turns=5.0),
            "m6_structural": _fastener_kinematics_spec((1.0, 0.0, 0.0), pitch_m=0.0010, turns=5.0),
        },
        "real_kicad_pcbs": pcbs_summary,
        "totals": {
            "real_pcb_count": len(pcbs_summary),
            "real_pcb_footprints": total_fps,
            "real_pcb_traces_fcu": total_traces,
            "real_pcb_vias": total_vias,
            "cable_harness_count": len(CABLE_HARNESS_SPECS),
            "product_cover_types": len(PRODUCT_COVER_SPECS),
        },
    }


def generate_assembly_in_blender(
    brep_cache_path: pathlib.Path,
    pcb_dir: pathlib.Path,
    out_dir: pathlib.Path,
    fps: int = DEFAULT_FPS,
    save_blend: bool = True,
    render_keyframes: bool = True,
    render_video: bool = True,
    res_x: int = 1280,
    res_y: int = 720,
    samples: int = 14,
    mode: str = "standard",
) -> Dict[str, Any]:
    """Build modular real-CAD assembly + real PC-ABS covers in Blender 5.3.1 (standard or commercial mode)."""
    import bmesh
    import bpy
    from mathutils import Euler, Quaternion, Vector

    is_commercial = mode == "commercial"
    active_stages = COMMERCIAL_STAGES if is_commercial else STAGES
    active_hud = COMMERCIAL_HUD_EVENTS if is_commercial else STAGE_HUD_EVENTS
    total_frames = COMMERCIAL_TOTAL_FRAMES if is_commercial else TOTAL_FRAMES
    st_by_num = {int(s["stage"]): s for s in active_stages}

    def _sf(st_num: int, frac: float) -> int:
        st = st_by_num[st_num]
        return int(round(st["start"] + max(0.0, min(1.0, frac)) * (st["end"] - st["start"])))

    out_dir.mkdir(parents=True, exist_ok=True)
    brep_data = json.loads(brep_cache_path.read_text(encoding="utf-8"))

    # Safe scene clear (NEVER call read_factory_settings)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block_col in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for b in list(block_col):
            if b.users == 0:
                block_col.remove(b)
    root_col = bpy.context.scene.collection
    for col in list(root_col.children):
        root_col.children.unlink(col)
        bpy.data.collections.remove(col)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = int(fps)
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = int(samples)
    scene.view_settings.view_transform = (
        "AgX" if "AgX" in [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    )
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.042, 0.052, 0.072, 1.0)
        bg.inputs["Strength"].default_value = 1.25

    mat_cache: Dict[str, Any] = {}

    def get_rgba_mat(name: str, rgba: Tuple[float, float, float, float], metallic: float = 0.72, rough: float = 0.30, alpha_override: Optional[float] = None, emission: Optional[Tuple[float, float, float, float]] = None, em_strength: float = 4.0):
        alpha = alpha_override if alpha_override is not None else float(rgba[3])
        key = f"{name}_{round(rgba[0],2)}_{round(rgba[1],2)}_{round(rgba[2],2)}_{round(alpha,2)}_{1 if emission else 0}"
        if key in mat_cache:
            return mat_cache[key]
        mat = bpy.data.materials.new(name=f"MAT_{key}")
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = rough
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = alpha
            if alpha < 0.99 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.55
            if emission is not None and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = em_strength
        if alpha < 0.99 and hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat_cache[key] = mat
        return mat

    pcb_mats = {
        "fr4_green": get_rgba_mat("fr4_green", (0.02, 0.28, 0.12, 1.0), metallic=0.05, rough=0.34),
        "fr4_teal": get_rgba_mat("fr4_teal", (0.02, 0.22, 0.24, 1.0), metallic=0.06, rough=0.33),
        "cu_trace": get_rgba_mat("cu_trace", (0.09, 0.48, 0.20, 1.0), metallic=0.45, rough=0.28),
        "gold": get_rgba_mat("gold", (0.96, 0.78, 0.20, 1.0), metallic=1.0, rough=0.16),
        "ic_dark": get_rgba_mat("ic_dark", (0.07, 0.08, 0.10, 1.0), metallic=0.06, rough=0.50),
        "stainless": get_rgba_mat("stainless", (0.86, 0.88, 0.92, 1.0), metallic=0.98, rough=0.18),
        "brass": get_rgba_mat("brass", (0.86, 0.68, 0.24, 1.0), metallic=0.96, rough=0.24),
        "xt60_yellow": get_rgba_mat("xt60_yellow", (0.96, 0.75, 0.04, 1.0), metallic=0.0, rough=0.36),
        "phoenix_green": get_rgba_mat("phoenix_green", (0.08, 0.56, 0.24, 1.0), metallic=0.0, rough=0.42),
        "jst_white": get_rgba_mat("jst_white", (0.92, 0.91, 0.88, 1.0), metallic=0.0, rough=0.38),
        "al_cap": get_rgba_mat("al_cap", (0.16, 0.19, 0.24, 1.0), metallic=0.82, rough=0.26),
        "ferrite": get_rgba_mat("ferrite", (0.20, 0.21, 0.23, 1.0), metallic=0.25, rough=0.58),
        "fuse_body": get_rgba_mat("fuse_body", (0.86, 0.82, 0.72, 1.0), metallic=0.0, rough=0.50),
        "mlcc_tan": get_rgba_mat("mlcc_tan", (0.68, 0.52, 0.30, 1.0), metallic=0.05, rough=0.42),
        "led_green": get_rgba_mat("led_green", (0.10, 1.0, 0.35, 1.0), metallic=0.0, rough=0.2, emission=(0.12, 1.0, 0.4, 1.0)),
        "led_cyan": get_rgba_mat("led_cyan", (0.10, 0.88, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.10, 0.88, 1.0, 1.0)),
        "rubber_grommet": get_rgba_mat("rubber_grommet", (0.04, 0.05, 0.06, 1.0), metallic=0.02, rough=0.72),
        "wire_red": get_rgba_mat("wire_red", (0.86, 0.10, 0.08, 1.0), metallic=0.05, rough=0.36),
        "wire_black": get_rgba_mat("wire_black", (0.06, 0.07, 0.09, 1.0), metallic=0.05, rough=0.42),
        "wire_orange": get_rgba_mat("wire_orange", (0.95, 0.42, 0.06, 1.0), metallic=0.05, rough=0.36),
        "wire_yellow": get_rgba_mat("wire_yellow", (0.96, 0.80, 0.06, 1.0), metallic=0.05, rough=0.36),
        "wire_teal": get_rgba_mat("wire_teal", (0.04, 0.68, 0.78, 1.0), metallic=0.10, rough=0.32),
        "wire_cyan": get_rgba_mat("wire_cyan", (0.18, 0.84, 0.96, 1.0), metallic=0.05, rough=0.32),
        "wire_blue": get_rgba_mat("wire_blue", (0.12, 0.34, 0.88, 1.0), metallic=0.05, rough=0.36),
        "wire_ribbon": get_rgba_mat("wire_ribbon", (0.68, 0.72, 0.78, 1.0), metallic=0.08, rough=0.45),
    }

    stage_cols = {st["stage"]: bpy.data.collections.new(f"Stage_{st['stage']:02d}") for st in active_stages}
    for c in stage_cols.values():
        root_col.children.link(c)
    studio_col = bpy.data.collections.new("Studio")
    root_col.children.link(studio_col)
    rig_col = bpy.data.collections.new("Rigs")
    root_col.children.link(rig_col)

    def _make_empty(name: str, parent=None):
        e = bpy.data.objects.new(name, None)
        e.location = (0.0, 0.0, 0.0)
        rig_col.objects.link(e)
        if parent is not None:
            e.parent = parent
        return e

    # Hierarchical Rig: RIG_Exo_Root -> RIG_Pelvis_Slide_{L,R} -> RIG_Thigh_Extend_{L,R} -> RIG_Shank_Extend_{L,R}
    rig_root = _make_empty("RIG_Exo_Root")
    rigs: Dict[str, Any] = {
        "root": rig_root,
        "pelvis_L": _make_empty("RIG_Pelvis_Slide_L", rig_root),
        "pelvis_R": _make_empty("RIG_Pelvis_Slide_R", rig_root),
    }
    rigs["thigh_ext_L"] = _make_empty("RIG_Thigh_Extend_L", rigs["pelvis_L"])
    rigs["thigh_ext_R"] = _make_empty("RIG_Thigh_Extend_R", rigs["pelvis_R"])
    rigs["shank_ext_L"] = _make_empty("RIG_Shank_Extend_L", rigs["thigh_ext_L"])
    rigs["shank_ext_R"] = _make_empty("RIG_Shank_Extend_R", rigs["thigh_ext_R"])

    # Module Parent Empties (hold right-side bench-assembled modules cleanly separated until Stage 12 mating!)
    mods: Dict[str, Any] = {
        "MOD_HipR": _make_empty("MOD_HipR", rigs["pelvis_R"]),
        "MOD_ThighUp_R": _make_empty("MOD_ThighUp_R", rigs["pelvis_R"]),
        "MOD_ThighLo_R": _make_empty("MOD_ThighLo_R", rigs["thigh_ext_R"]),
        "MOD_ShankUp_R": _make_empty("MOD_ShankUp_R", rigs["thigh_ext_R"]),
        "MOD_ShankLo_R": _make_empty("MOD_ShankLo_R", rigs["shank_ext_R"]),
        "MOD_Foot_R": _make_empty("MOD_Foot_R", rigs["shank_ext_R"]),
    }
    # Concentric outrunner rotor sub-empty (parented to MOD_HipR; keyframes added after _set_interp)
    rotor_sub = bpy.data.objects.new("MOD_Rotor_Sub", None)
    rotor_sub.location = Vector((0.2317, 0.1166, 0.0))
    rig_col.objects.link(rotor_sub)
    rotor_sub.parent = mods["MOD_HipR"]
    rotor_sub.rotation_mode = "QUATERNION"

    def _attach(obj, rig_key: str, mod_key: str = "root"):
        if mod_key in mods:
            obj.parent = mods[mod_key]
        else:
            obj.parent = rigs.get(rig_key, rig_root)

    def _set_interp(obj, interp: str, path_filter: Optional[str] = None, easing: Optional[str] = None):
        ad = obj.animation_data
        if not ad or not ad.action:
            return
        act = ad.action
        fcurves = []
        if hasattr(act, "layers") and act.layers:
            for layer in act.layers:
                for strip in getattr(layer, "strips", []):
                    for cb in getattr(strip, "channelbags", []):
                        fcurves.extend(getattr(cb, "fcurves", []))
        elif hasattr(act, "fcurves"):
            fcurves.extend(act.fcurves)
        for fc in fcurves:
            if path_filter and path_filter not in fc.data_path:
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if easing and hasattr(kp, "easing"):
                    kp.easing = easing

    # Animate concentric 20-pole rotor bell + magnets: outboard (+0.075 m) -> glides over stator -> spins 360°!
    r_hold_f = 74 if is_commercial else 49
    r_seat_f = 84 if is_commercial else 56
    r_spin_s = 82 if is_commercial else 54
    r_spin_e = 98 if is_commercial else 62
    r_spin_steps = 16 if is_commercial else 8
    rotor_sub.location = Vector((0.2317 + 0.075, 0.1166, 0.0))
    rotor_sub.rotation_quaternion = Quaternion(Vector((1.0, 0.0, 0.0)), 0.0)
    rotor_sub.keyframe_insert(data_path="location", frame=1)
    rotor_sub.keyframe_insert(data_path="location", frame=r_hold_f)
    rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=1)
    rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=r_spin_s)
    rotor_sub.location = Vector((0.2317, 0.1166, 0.0))
    rotor_sub.keyframe_insert(data_path="location", frame=r_seat_f)
    rotor_sub.keyframe_insert(data_path="location", frame=total_frames)
    for k in range(1, r_spin_steps + 1):
        fk = r_spin_s + int(round((k / float(r_spin_steps)) * (r_spin_e - r_spin_s)))
        rotor_sub.rotation_quaternion = Quaternion(Vector((1.0, 0.0, 0.0)), (k / float(r_spin_steps)) * 2.0 * math.pi)
        rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=fk)
    _set_interp(rotor_sub, "EXPO", "location", easing="EASE_OUT")
    _set_interp(rotor_sub, "LINEAR", "rotation_quaternion")

    def _set_curve_interp(curve_data, interp: str, path_filter: Optional[str] = None):
        ad = curve_data.animation_data
        if not ad or not ad.action:
            return
        act = ad.action
        fcurves = []
        if hasattr(act, "layers") and act.layers:
            for layer in act.layers:
                for strip in getattr(layer, "strips", []):
                    for cb in getattr(strip, "channelbags", []):
                        fcurves.extend(getattr(cb, "fcurves", []))
        elif hasattr(act, "fcurves"):
            fcurves.extend(act.fcurves)
        for fc in fcurves:
            if path_filter and path_filter not in fc.data_path:
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = interp

    def _key_vis_rec(obj, hidden: bool, frame: int):
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
        for ch in obj.children:
            if ch.name.startswith(("RIG_", "MOD_")):
                continue
            _key_vis_rec(ch, hidden, frame)

    def _animate_slide(obj, start_f: int, end_f: int, offset_vec: Vector, hide_after: Optional[int] = None, twist_axis: Optional[Vector] = None, twist_rad: float = 0.0):
        end_loc = obj.location.copy()
        start_loc = end_loc + offset_vec
        if start_f > 1:
            _key_vis_rec(obj, True, 1)
            _key_vis_rec(obj, True, start_f - 1)
        _key_vis_rec(obj, False, start_f)
        if hide_after is not None:
            _key_vis_rec(obj, True, hide_after)
        obj.location = start_loc
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.location = end_loc
        obj.keyframe_insert(data_path="location", frame=end_f)
        if twist_axis is not None and abs(twist_rad) > 1e-4:
            ax_n = twist_axis.normalized()
            q_end = obj.rotation_euler.to_quaternion() if obj.rotation_mode != "QUATERNION" else obj.rotation_quaternion.copy()
            obj.rotation_mode = "QUATERNION"
            for k in range(5):
                t = k / 4.0
                fk = start_f + t * (end_f - start_f)
                obj.rotation_quaternion = Quaternion(ax_n, -twist_rad * (1.0 - t)) @ q_end
                obj.keyframe_insert(data_path="rotation_quaternion", frame=fk)
            _set_interp(obj, "EXPO", "rotation_quaternion", easing="EASE_OUT")
        _set_interp(obj, "EXPO", "location", easing="EASE_OUT")
        _set_interp(obj, "CONSTANT", "hide_")
        for ch in obj.children:
            if not ch.name.startswith(("RIG_", "MOD_")):
                _set_interp(ch, "CONSTANT", "hide_")

    def _animate_fastener_2phase(obj, start_f: int, end_f: int, axis_dir_world: Vector, approach_m: float = 0.042, engage_m: float = 0.0055, turns: float = 4.0):
        axis_n = axis_dir_world.normalized()
        end_loc = obj.location.copy()
        q_seated = obj.rotation_euler.to_quaternion() if obj.rotation_mode != "QUATERNION" else obj.rotation_quaternion.copy()
        obj.rotation_mode = "QUATERNION"
        mid_f = max(start_f + 2, start_f + int(round((end_f - start_f) * 0.42)))
        if mid_f >= end_f:
            mid_f = end_f - 1
        if start_f > 1:
            _key_vis_rec(obj, True, 1)
            _key_vis_rec(obj, True, start_f - 1)
        _key_vis_rec(obj, False, start_f)
        obj.location = end_loc + axis_n * approach_m
        obj.rotation_quaternion = q_seated
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=start_f)
        obj.location = end_loc + axis_n * engage_m
        obj.rotation_quaternion = q_seated
        obj.keyframe_insert(data_path="location", frame=mid_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=mid_f)
        total_rad = turns * 2.0 * math.pi
        n_steps = max(8, int(turns * 4))
        for k in range(1, n_steps + 1):
            t = k / float(n_steps)
            fk = mid_f + t * (end_f - mid_f)
            obj.location = end_loc + axis_n * (engage_m * (1.0 - t))
            obj.rotation_quaternion = Quaternion(axis_n, -total_rad * (1.0 - t)) @ q_seated
            obj.keyframe_insert(data_path="location", frame=fk)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=fk)
        _set_interp(obj, "LINEAR", "rotation_quaternion")
        _set_interp(obj, "LINEAR", "location")
        _set_interp(obj, "CONSTANT", "hide_")

    def _add_box(bm, sx: float, sy: float, sz: float, center=(0.0, 0.0, 0.0)):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * sx + center[0]
            v.co.y = v.co.y * sy + center[1]
            v.co.z = v.co.z * sz + center[2]

    def _add_cyl(bm, r: float, h: float, segs: int = 16, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
        for v in res["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            if axis == "X":
                v.co.x, v.co.y, v.co.z = z + center[0], y + center[1], -x + center[2]
            elif axis == "Y":
                v.co.x, v.co.y, v.co.z = x + center[0], z + center[1], -y + center[2]
            else:
                v.co.x, v.co.y, v.co.z = x + center[0], y + center[1], z + center[2]

    def _add_annular_ring(bm, r_out: float, r_in: float, t: float, segs: int = 20, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        hz = t * 0.5
        def _pt3(u, v, w):
            if axis == "X": return (center[0] + w, center[1] + v, center[2] - u)
            if axis == "Y": return (center[0] + u, center[1] + w, center[2] - v)
            return (center[0] + u, center[1] + v, center[2] + w)
        ob = [bm.verts.new(_pt3(r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        ot = [bm.verts.new(_pt3(r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        ib = [bm.verts.new(_pt3(r_in * math.cos(2 * math.pi * k / segs), r_in * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        it = [bm.verts.new(_pt3(r_in * math.cos(2 * math.pi * k / segs), r_in * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
            bm.faces.new((ib[kn], ib[k], it[k], it[kn]))
            bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
            bm.faces.new((ob[kn], ob[k], ib[k], ib[kn]))

    def _finish_bm(bm, name: str, mat, smooth: bool = False):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat)
        return obj

    def _make_shcs_bolt(name: str, d_m: float, length_m: float, mat):
        hd, hh = d_m * 1.65, d_m * 1.0
        bm = bmesh.new()
        r_out, r_sock, n_outer, ch = hd * 0.5, hd * 0.28, 20, hh * 0.14
        _add_cyl(bm, r_out, hh - ch, segs=n_outer, center=(0.0, 0.0, (hh - ch) * 0.5))
        ob = [bm.verts.new((r_out * math.cos(2 * math.pi * k / n_outer), r_out * math.sin(2 * math.pi * k / n_outer), hh - ch)) for k in range(n_outer)]
        ot = [bm.verts.new(((r_out - ch * 0.6) * math.cos(2 * math.pi * k / n_outer), (r_out - ch * 0.6) * math.sin(2 * math.pi * k / n_outer), hh)) for k in range(n_outer)]
        st, sb = [], []
        for k in range(n_outer):
            ang = 2 * math.pi * k / n_outer
            sector = (ang % (math.pi / 3.0)) - (math.pi / 6.0)
            rr = r_sock * math.cos(math.pi / 6.0) / max(math.cos(sector), 0.72)
            st.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), hh)))
            sb.append(bm.verts.new((rr * 0.94 * math.cos(ang), rr * 0.94 * math.sin(ang), hh * 0.42)))
        for k in range(n_outer):
            kn = (k + 1) % n_outer
            bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
            bm.faces.new((ot[k], ot[kn], st[kn], st[k]))
            bm.faces.new((st[k], st[kn], sb[kn], sb[k]))
        bm.faces.new(list(reversed(sb)))
        shank_l = max(length_m, d_m * 1.5)
        _add_cyl(bm, d_m * 0.47, shank_l, segs=16, center=(0.0, 0.0, -shank_l * 0.5))
        pitch = max(d_m * 0.18, 0.00055)
        n_rings = max(4, min(10, int((shank_l * 0.75) / pitch)))
        for k in range(n_rings):
            zz = -shank_l + pitch * 0.6 + k * (shank_l * 0.72 / n_rings)
            _add_cyl(bm, d_m * 0.535, pitch * 0.44, segs=16, center=(0.0, 0.0, zz))
        return _finish_bm(bm, name, mat, smooth=False)

    def _make_hex_mesh(name: str, f2f_m: float, h_m: float, bore_m: float, mat):
        r_out, r_in, n, ch = f2f_m / math.sqrt(3.0), bore_m * 0.5, 6, h_m * 0.15
        bm = bmesh.new()
        ors, irs = [], []
        for rz, rr in zip([-h_m * 0.5, -h_m * 0.5 + ch, h_m * 0.5 - ch, h_m * 0.5], [r_out * 0.89, r_out, r_out, r_out * 0.89]):
            ors.append([bm.verts.new((rr * math.cos(2 * math.pi * k / n), rr * math.sin(2 * math.pi * k / n), rz)) for k in range(n)])
            irs.append([bm.verts.new((r_in * math.cos(2 * math.pi * k / n), r_in * math.sin(2 * math.pi * k / n), rz)) for k in range(n)])
        for ri in range(3):
            for k in range(n):
                kn = (k + 1) % n
                bm.faces.new((ors[ri][k], ors[ri][kn], ors[ri + 1][kn], ors[ri + 1][k]))
                bm.faces.new((irs[ri][kn], irs[ri][k], irs[ri + 1][k], irs[ri + 1][kn]))
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((ors[0][kn], ors[0][k], irs[0][k], irs[0][kn]))
            bm.faces.new((ors[3][k], ors[3][kn], irs[3][kn], irs[3][k]))
        return _finish_bm(bm, name, mat, smooth=False)

    def _make_washer_mesh(name: str, od_m: float, id_m: float, t_m: float, mat):
        bm = bmesh.new()
        _add_annular_ring(bm, od_m * 0.5, id_m * 0.5, t_m, segs=20)
        return _finish_bm(bm, name, mat, smooth=True)

    def _align_z_to(vec: Vector) -> Quaternion:
        return Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())

    def _dir_vec(hint: Optional[str]) -> Vector:
        return {
            "X_POS": Vector((1.0, 0.0, 0.0)), "X_NEG": Vector((-1.0, 0.0, 0.0)),
            "Y_POS": Vector((0.0, 1.0, 0.0)), "Y_NEG": Vector((0.0, -1.0, 0.0)),
            "Z_POS": Vector((0.0, 0.0, 1.0)), "Z_NEG": Vector((0.0, 0.0, -1.0)),
        }.get(hint or "Y_NEG", Vector((0.0, -1.0, 0.0)))

    # Keep bench-built Right-Side modules cleanly separated until Stage 12 AND hide inactive modules during solo build!
    s12_s = st_by_num[12]["start"]
    s12_e = st_by_num[12]["end"]

    def _set_module_solo_window(mobj, win_start: int, win_end: int, return_f: int = s12_s):
        # Hide module children cleanly outside its solo window & before Stage 12 integration
        def _walk(obj):
            if not obj.name.startswith(("RIG_", "MOD_")):
                # Solo window off -> temporarily park scale=0 (doesn't clobber per-part hide_render keyframes!)
                obj.scale = (1.0, 1.0, 1.0)
                obj.keyframe_insert(data_path="scale", frame=1)
                if win_end < return_f - 1:
                    obj.keyframe_insert(data_path="scale", frame=win_end)
                    obj.scale = (0.0001, 0.0001, 0.0001)
                    obj.keyframe_insert(data_path="scale", frame=win_end + 1)
                    obj.keyframe_insert(data_path="scale", frame=return_f - 1)
                    obj.scale = (1.0, 1.0, 1.0)
                    obj.keyframe_insert(data_path="scale", frame=return_f)
                obj.keyframe_insert(data_path="scale", frame=total_frames)
                _set_interp(obj, "CONSTANT", "scale")
            for ch in obj.children:
                _walk(ch)
        _walk(mobj)

    # Symmetrical Stage 12 exploded positions (NO pile-up!) + crisp EXPO EASE_OUT snap-lock
    mod_stage12_plan = {
        "MOD_HipR": (_sf(12, 0.02), _sf(12, 0.24), (0.14, 0.0, 0.0)),
        "MOD_ThighUp_R": (_sf(12, 0.18), _sf(12, 0.42), (0.22, 0.0, -0.04)),
        "MOD_ThighLo_R": (_sf(12, 0.18), _sf(12, 0.42), (0.22, 0.0, -0.04)),
        "MOD_ShankUp_R": (_sf(12, 0.41), _sf(12, 0.64), (0.22, 0.0, -0.08)),
        "MOD_ShankLo_R": (_sf(12, 0.41), _sf(12, 0.64), (0.22, 0.0, -0.08)),
        "MOD_Foot_R": (_sf(12, 0.52), _sf(12, 0.74), (0.18, 0.0, -0.06)),
    }
    for mk, off in MODULE_BENCH_OFFSETS_M.items():
        mobj = mods[mk]
        mate_s, mate_e, exp_off = mod_stage12_plan[mk]
        mobj.location = Vector(off)
        mobj.keyframe_insert(data_path="location", frame=1)
        mobj.keyframe_insert(data_path="location", frame=s12_s - 1)
        mobj.location = Vector(exp_off)
        mobj.keyframe_insert(data_path="location", frame=s12_s)
        mobj.keyframe_insert(data_path="location", frame=mate_s)
        mobj.location = Vector((0.0, 0.0, 0.0))
        mobj.keyframe_insert(data_path="location", frame=mate_e)
        mobj.keyframe_insert(data_path="location", frame=total_frames)
        # CONSTANT jump before Stage 12, crisp EXPO EASE_OUT snap mate_s->mate_e!
        ad = mobj.animation_data
        if ad and ad.action:
            act = ad.action
            fcs = []
            if hasattr(act, "layers") and act.layers:
                for ly in act.layers:
                    for stp in getattr(ly, "strips", []):
                        for cb in getattr(stp, "channelbags", []):
                            fcs.extend(getattr(cb, "fcurves", []))
            elif hasattr(act, "fcurves"):
                fcs.extend(act.fcurves)
            for fc in fcs:
                for kp in fc.keyframe_points:
                    fr = kp.co[0]
                    if fr <= s12_s - 1:
                        kp.interpolation = "CONSTANT"
                    elif fr < mate_e:
                        kp.interpolation = "EXPO"
                        if hasattr(kp, "easing"):
                            kp.easing = "EASE_OUT"
                    else:
                        kp.interpolation = "CONSTANT"

    # ------------------------------------------------------------------
    # 1. Build ALL exported solids (piece-by-piece QDD, Pelvis, Right Leg, Left Leg, Covers)
    # ------------------------------------------------------------------
    cutaway_mats: Dict[str, Any] = {}
    cutaway_label_map = {
        "EXO_ID_01_Pelvis_Aero_Cowl": "MAT_Pelvis_Cowl_Cutaway",
        "PEL_108_PCABS_White_Backpack_Shell": "MAT_Pelvis_Shell_Cutaway",
        "EXO_ID_03_Thigh_Fairing_R": "MAT_Thigh_Fairing_R_Cutaway",
        "EXO_ID_04_Shank_Shin_Guard_R": "MAT_Shank_Guard_R_Cutaway",
    }
    cam_pivot_map = {
        "PEL_107C_External_Waist_Dial_Knob": Vector((0.0, -0.032, 0.123)),
        "PEL_107C_Vertical_Drive_Shaft": Vector((0.0, -0.032, 0.058)),
        "PEL_107A_Sync_LeadScrew_LHRH": Vector((0.0, -0.028, 0.0)),
        "PEL_106B_IP54_Slide_Bellows_L": Vector((-0.1502, -0.0446, 0.0)),
        "PEL_106B_IP54_Slide_Bellows_R": Vector((0.1502, -0.0446, 0.0)),
        "THG_309_Cam_Lock_Lever": Vector((0.292, 0.0963, -0.2275)),
        "SHK_406_Cam_Lock_Lever": Vector((0.2815, 0.0981, -0.6378)),
    }
    mech_objs: Dict[str, Any] = {}
    mech_end_locs: Dict[str, Any] = {}

    def _obj_from_sd(sd: Dict[str, Any]):
        lb = sd["label"]
        role = sd["role"]
        rgba = tuple(sd["rgba"])
        if "PEL_115_Battery_48V_15S4P_Cassette" in lb:
            rgba = (0.09, 0.11, 0.15, 1.0)
        is_shell_trans = lb in ("PEL_108_PCABS_White_Backpack_Shell", "PEL_108B_Battery_QuickSwap_Hatch", "QDD_228_PCABS_White_Shroud")
        is_cover = role == "cover"
        alpha_ov = 0.13 if "PEL_108" in lb else (0.24 if "QDD_228" in lb else None)
        metallic = 0.04 if (is_shell_trans or is_cover) else (0.12 if any(k in lb for k in ("Pad", "Liner", "ORing", "Baffle", "Barrier", "Window", "Battery", "Handle", "Footbed", "Outsole")) else 0.85)
        rough = 0.34 if is_shell_trans else (0.48 if is_cover else (0.52 if metallic < 0.2 else 0.28))
        em = (0.05, 0.88, 1.0, 1.0) if "LED_Status_Bar" in lb else None
        mat = get_rgba_mat(lb[:16], rgba, metallic=metallic, rough=rough, alpha_override=alpha_ov, emission=em)
        if is_commercial and lb in cutaway_label_map:
            mat = mat.copy()
            mat.name = cutaway_label_map[lb]
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            cutaway_mats[lb] = mat

        verts = sd["verts"]
        if "scale_xyz" in sd:
            sx_k, sy_k, sz_k = sd["scale_xyz"]
            bmin = sd["bbox_min_m"]
            bmax = sd["bbox_max_m"]
            cx = (bmin[0] + bmax[0]) * 0.5
            cy = (bmin[1] + bmax[1]) * 0.5
            cz = (bmin[2] + bmax[2]) * 0.5
            verts = [[cx + (v[0] - cx) * sx_k, cy + (v[1] - cy) * sy_k, cz + (v[2] - cz) * sz_k] for v in verts]

        mesh = bpy.data.meshes.new(lb)
        mesh.from_pydata(verts, [], sd["tris"])
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", [is_cover] * len(mesh.polygons))
        obj = bpy.data.objects.new(lb, mesh)
        obj.data.materials.append(mat)
        return obj

    bolt_anim_count = 0
    nut_anim_count = 0
    slide_dur = 18 if is_commercial else 12
    bolt_dur = 18 if is_commercial else 12
    bolt_turns = 4.5 if is_commercial else 3.5
    stage_buckets: Dict[int, List[Dict[str, Any]]] = {st["stage"]: [] for st in active_stages}
    for sd in brep_data["solids"]:
        if int(sd["stage"]) in stage_buckets:
            stage_buckets[int(sd["stage"])].append(sd)

    for st_info in active_stages:
        st_num = int(st_info["stage"])
        if st_num > 13:
            continue
        st_s, st_e = int(st_info["start"]), int(st_info["end"])
        span = max(8, st_e - st_s)
        col = stage_cols[st_num]
        items = sorted(stage_buckets[st_num], key=lambda x: x.get("sub_order", 0))
        fastener_i = 0

        for sd in items:
            lb, role = sd["label"], sd["role"]
            rig_key, mod_key = sd.get("rig_group", "root"), sd.get("mod_group", "root")
            sub_ord = int(sd.get("sub_order", 0))
            bmin, bmax = Vector(sd["bbox_min_m"]), Vector(sd["bbox_max_m"])
            center, size = (bmin + bmax) * 0.5, bmax - bmin
            bs = st_s + min(span - 8, int(round(sub_ord * span / 48.0)))
            be = min(st_e, bs + slide_dur)

            if role == "bolt" and any(k in lb for k in ("FST_P04", "FST_P16", "FST_P01", "FST_Q01", "FST_Q04", "FST_Q05", "FST_P08", "FST_T", "FST_S", "FST_F", "FST_C01")):
                axis_v = _dir_vec(sd["axis_hint"])
                dims_sorted = sorted([size.x, size.y, size.z])
                d_m = 0.006 if "M6" in lb else (0.005 if "M5" in lb else (0.004 if "M4" in lb else 0.003))
                total_len = max(dims_sorted[2], d_m * 2.4)
                head_pos = center + axis_v * (total_len * 0.5 - d_m * 1.0)
                obj = _make_shcs_bolt(lb, d_m, max(total_len - d_m * 1.0, d_m * 1.5), pcb_mats["stainless"])
                obj.location = head_pos
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = _align_z_to(axis_v)
                col.objects.link(obj)
                _attach(obj, rig_key, mod_key)
                _animate_fastener_2phase(obj, bs, min(st_e, bs + bolt_dur), axis_v, approach_m=0.036, engage_m=0.005, turns=bolt_turns)
                bolt_anim_count += 1

                if "FST_P16" in lb:
                    nut_pos = center - axis_v * (total_len * 0.5 + d_m * 0.45)
                    nut = _make_hex_mesh(f"NUT_{lb}", d_m * 1.68, d_m * 0.85, d_m * 0.96, pcb_mats["stainless"])
                    nut.location = nut_pos
                    nut.rotation_mode = "QUATERNION"
                    nut.rotation_quaternion = _align_z_to(-axis_v)
                    col.objects.link(nut)
                    _attach(nut, rig_key, mod_key)
                    _animate_fastener_2phase(nut, min(st_e - 8, bs + 3), st_e, -axis_v, approach_m=0.032, engage_m=0.005, turns=bolt_turns)
                    nut_anim_count += 1
                fastener_i += 1
            elif role == "nut":
                axis_v = _dir_vec(sd["axis_hint"])
                obj = _obj_from_sd(sd)
                col.objects.link(obj)
                _attach(obj, rig_key, mod_key)
                _animate_slide(obj, bs, be, axis_v * 0.030)
                nut_anim_count += 1
            elif role == "cover":
                obj = _obj_from_sd(sd)
                col.objects.link(obj)
                _attach(obj, rig_key, mod_key)
                if "Pelvis_Aero_Cowl" in lb or "IO_Flap" in lb:
                    slide = Vector((0.0, -0.14, 0.0))
                elif "_R" in lb:
                    slide = Vector((0.12, 0.0, 0.0))
                else:
                    slide = Vector((-0.12, 0.0, 0.0))
                _animate_slide(obj, bs, min(st_e, bs + (24 if is_commercial else 16)), slide)
            elif role == "limb":
                obj = _obj_from_sd(sd)
                col.objects.link(obj)
                _attach(obj, rig_key, mod_key)
                sx_s = -1.0 if ("_L" in lb or rig_key.endswith("_L")) else 1.0
                if "HipFlex" in lb:
                    ls, le, slide = _sf(12, 0.02), _sf(12, 0.24), Vector((sx_s * 0.14, 0.0, 0.0))
                elif "Thigh" in lb:
                    ls, le, slide = _sf(12, 0.18), _sf(12, 0.42), Vector((sx_s * 0.22, 0.0, -0.04))
                elif "Knee" in lb:
                    ls, le, slide = _sf(12, 0.31), _sf(12, 0.52), Vector((sx_s * 0.24, 0.0, 0.0))
                elif "Shank" in lb:
                    ls, le, slide = _sf(12, 0.41), _sf(12, 0.64), Vector((sx_s * 0.22, 0.0, -0.08))
                else:  # AnkleDF & AFO Foot
                    ls, le, slide = _sf(12, 0.52), _sf(12, 0.74), Vector((sx_s * 0.18, 0.0, -0.06))
                _animate_slide(obj, ls, le, slide)
            else:
                obj = _obj_from_sd(sd)
                col.objects.link(obj)
                _attach(obj, rig_key, mod_key)
                ax_v = _dir_vec(sd["axis_hint"]) if sd["axis_hint"] else Vector((0.0, -0.055, 0.0))
                slide_len = 0.050 if st_num in (1, 2, 3, 9, 10, 11) else 0.068
                if st_num == 8 and "PEL_108" in lb:
                    ax_v, slide_len = Vector((0.0, -1.0, 0.0)), 0.095
                elif st_num == 8 and "BWS_" in lb:
                    ax_v, slide_len = Vector((0.0, 0.0, 1.0)), 0.075
                elif st_num == 8 and ("Grab_Bracket" in lb or "Grab_Handle" in lb):
                    ax_v, slide_len = Vector((0.0, -1.0, 0.0)), 0.065
                if is_commercial and lb in cam_pivot_map:
                    piv = cam_pivot_map[lb]
                    me = obj.data
                    for vt in me.vertices:
                        vt.co -= piv
                    me.update()
                    obj.location = piv.copy()
                    obj.rotation_mode = "XYZ"
                    mech_objs[lb] = obj
                if is_commercial and lb in ("THG_308_17_4PH_Detent_Pin_6mm", "SHK_407_17_4PH_Detent_Pin_6mm"):
                    mech_objs[lb] = obj
                    mech_end_locs[lb] = obj.location.copy()
                # Parent 20-pole rotor bell & curved N/S NdFeB magnets to concentric MOD_Rotor_Sub (live slide + 360° spin!)
                if st_num == 1 and (lb.startswith("QDD_219_") or lb.startswith("QDD_220_")):
                    piv = Vector((0.2317, 0.1166, 0.0))
                    me = obj.data
                    for vt in me.vertices:
                        vt.co -= piv
                    me.update()
                    obj.parent = rotor_sub
                    obj.location = Vector((0.0, 0.0, 0.0))
                    if is_commercial:
                        rs = 56 if "QDD_220_" in lb else (58 + (int(re.search(r"(\d+)$", lb).group(1)) % 8))
                        _animate_slide(obj, rs, min(75, rs + 10), Vector((-0.028, 0.0, 0.0)))
                    else:
                        rs = 34 if "QDD_220_" in lb else (36 + (int(re.search(r"(\d+)$", lb).group(1)) % 8))
                        _animate_slide(obj, rs, min(46, rs + 5), Vector((-0.028, 0.0, 0.0)))
                    continue
                # Crisp timing override for open-air Stage 01 (stator -> coils -> rotor -> housing/brake LAST!)
                if st_num == 1:
                    if is_commercial:
                        if "QDD_217_" in lb:
                            bs, be, ax_v, slide_len = 1, 12, Vector((1.0, 0.0, 0.0)), 0.045
                        elif "QDD_221_" in lb:
                            bs, be, ax_v, slide_len = 4, 14, Vector((1.0, 0.0, 0.0)), 0.045
                        elif "QDD_201_" in lb:
                            bs, be, ax_v, slide_len = 98, 114, Vector((-1.0, 0.0, 0.0)), 0.070
                        elif "QDD_223_" in lb or "QDD_224_" in lb or "QDD_225B_" in lb:
                            bs, be, ax_v, slide_len = 100, 115, Vector((-1.0, 0.0, 0.0)), 0.060
                        elif "QDD_204_" in lb:
                            bs, be, ax_v, slide_len = 102, 116, Vector((1.0, 0.0, 0.0)), 0.040
                    else:
                        if "QDD_217_" in lb:
                            bs, be, ax_v, slide_len = 1, 8, Vector((1.0, 0.0, 0.0)), 0.045
                        elif "QDD_221_" in lb:
                            bs, be, ax_v, slide_len = 3, 10, Vector((1.0, 0.0, 0.0)), 0.045
                        elif "QDD_201_" in lb:
                            bs, be, ax_v, slide_len = 60, 70, Vector((-1.0, 0.0, 0.0)), 0.070
                        elif "QDD_223_" in lb or "QDD_224_" in lb or "QDD_225B_" in lb:
                            bs, be, ax_v, slide_len = 62, 71, Vector((-1.0, 0.0, 0.0)), 0.060
                        elif "QDD_204_" in lb:
                            bs, be, ax_v, slide_len = 64, 72, Vector((1.0, 0.0, 0.0)), 0.040
                tw_ax, tw_rad = None, 0.0
                if st_num == 2 and any(k in lb for k in ("QDD_211A_Sun_Gear_S1_Z36", "QDD_215_Planet_Carrier_Plate")):
                    me = obj.data
                    ctr_v = Vector(((bmin.x + bmax.x) * 0.5, (bmin.y + bmax.y) * 0.5, (bmin.z + bmax.z) * 0.5))
                    for vt in me.vertices:
                        vt.co -= ctr_v
                    me.update()
                    obj.location = ctr_v
                    tw_ax, tw_rad = Vector((1.0, 0.0, 0.0)), math.pi
                _animate_slide(obj, bs, be, ax_v * slide_len, twist_axis=tw_ax, twist_rad=tw_rad)

    # Extra bolts for Stage 06 internal spine tie-bars/gussets & Stage 08 grab handles/BWS D-rings
    st6_col, st8_col = stage_cols[6], stage_cols[8]
    for sx in (-1.0, 1.0):
        side = "L" if sx < 0 else "R"
        for z_tb in (-0.072, 0.072):
            b = _make_shcs_bolt(f"BOLT_TIEBAR_SPINE_{side}_{int(z_tb*1000)}", 0.005, 0.016, pcb_mats["stainless"])
            b.location = Vector((sx * 0.1365, -0.014, z_tb))
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = _align_z_to(Vector((0, -1, 0)))
            st6_col.objects.link(b)
            _attach(b, "root")
            _animate_fastener_2phase(b, _sf(6, 0.38), _sf(6, 0.74), Vector((0, -1, 0)), approach_m=0.036, engage_m=0.005, turns=bolt_turns)
            bolt_anim_count += 1
        bg_b = _make_shcs_bolt(f"BOLT_BWS_GUSSET_{side}", 0.005, 0.016, pcb_mats["stainless"])
        bg_b.location = Vector((sx * 0.116, -0.016, 0.078))
        bg_b.rotation_mode = "QUATERNION"
        bg_b.rotation_quaternion = _align_z_to(Vector((0, -1, 0)))
        st6_col.objects.link(bg_b)
        _attach(bg_b, "root")
        _animate_fastener_2phase(bg_b, _sf(6, 0.44), _sf(6, 0.79), Vector((0, -1, 0)), approach_m=0.036, engage_m=0.005, turns=bolt_turns)
        bolt_anim_count += 1

        for z_i, z_tb in enumerate((-0.072, 0.072)):
            w = _make_washer_mesh(f"WASHER_GRAB_{side}_{z_i+1}", 0.013, 0.0064, 0.0014, pcb_mats["stainless"])
            w.location = Vector((sx * 0.134, -0.1635, z_tb))
            w.rotation_mode = "QUATERNION"
            w.rotation_quaternion = _align_z_to(Vector((0, -1, 0)))
            st8_col.objects.link(w)
            _attach(w, "root")
            _animate_slide(w, _sf(8, 0.45) + z_i, _sf(8, 0.57) + z_i, Vector((0, -0.042, 0)))
            bm6 = _make_shcs_bolt(f"BOLT_GRAB_TIEBAR_M6_{side}_{z_i+1}", 0.006, 0.028, pcb_mats["stainless"])
            bm6.location = Vector((sx * 0.134, -0.1645, z_tb))
            bm6.rotation_mode = "QUATERNION"
            bm6.rotation_quaternion = _align_z_to(Vector((0, -1, 0)))
            st8_col.objects.link(bm6)
            _attach(bm6, "root")
            _animate_fastener_2phase(bm6, _sf(8, 0.49) + z_i, _sf(8, 0.73) + z_i, Vector((0, -1, 0)), approach_m=0.048, engage_m=0.007, turns=bolt_turns)
            bolt_anim_count += 1
            bm5 = _make_shcs_bolt(f"BOLT_GRAB_GRIP_M5_{side}_{z_i+1}", 0.005, 0.020, pcb_mats["stainless"])
            bm5.location = Vector((sx * 0.146, -0.168, z_tb))
            bm5.rotation_mode = "QUATERNION"
            bm5.rotation_quaternion = _align_z_to(Vector((sx, 0, 0)))
            st8_col.objects.link(bm5)
            _attach(bm5, "root")
            _animate_fastener_2phase(bm5, _sf(8, 0.80) + z_i, st_by_num[8]["end"], Vector((sx, 0, 0)), approach_m=0.040, engage_m=0.005, turns=bolt_turns)
            bolt_anim_count += 1
        for dy_i, dy in enumerate((-0.007, 0.007)):
            bbws = _make_shcs_bolt(f"BOLT_BWS_DRING_M6_{side}_{dy_i+1}", 0.006, 0.024, pcb_mats["stainless"])
            bbws.location = Vector((sx * 0.116, -0.036 + dy, 0.1195))
            bbws.rotation_mode = "QUATERNION"
            bbws.rotation_quaternion = _align_z_to(Vector((0, 0, 1)))
            st8_col.objects.link(bbws)
            _attach(bbws, "root")
            _animate_fastener_2phase(bbws, _sf(8, 0.61) + dy_i, _sf(8, 0.84) + dy_i, Vector((0, 0, 1)), approach_m=0.044, engage_m=0.007, turns=bolt_turns)
            bolt_anim_count += 1

    # ------------------------------------------------------------------
    # 1B. Procedural REAL 18N20P Multi-Turn Enameled Copper Wire Coils (18x12 = 216 wire loops!),
    #     18 White Nomex Slot-Liner Collars & 3-Phase Copper Star Bus Ring on Hero MOD_HipR!
    # ------------------------------------------------------------------
    copper_mat = get_rgba_mat("bldc_enameled_copper", (0.92, 0.42, 0.11, 1.0), metallic=0.96, rough=0.19)
    nomex_mat = get_rgba_mat("bldc_nomex_liner", (0.94, 0.93, 0.88, 1.0), metallic=0.0, rough=0.58)
    st1_col = stage_cols[1]
    x_stator = 0.2317   # Z_mid = 36.8 mm -> 194.9 + 36.8 = 231.7 mm!
    y_stator = 0.1166

    def _build_coil_and_liner(tooth_idx: int, ang_deg: float):
        ar = math.radians(ang_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        # Tooth local frame: u = radial (+R), v = tangential, w = axial (+X)
        def _lpt(u, v, w):
            ry = u * ca - v * sa
            rz = u * sa + v * ca
            return (x_stator + w, y_stator + ry, rz)

        # 1) White Nomex slot-liner collar around tooth shank (R=24.5..31.1, tw=3.45, axial=±4.3 mm)
        bm_n = bmesh.new()
        for du, dv, sx_n, sy_n, sz_n in (
            (0.0278, 0.0020, 0.0086, 0.0066, 0.00055),
            (0.0278, -0.0020, 0.0086, 0.0066, 0.00055),
        ):
            res = bmesh.ops.create_cube(bm_n, size=1.0)
            for vt in res["verts"]:
                vt.co = Vector(_lpt(du + vt.co.y * sy_n, dv + vt.co.z * sz_n, vt.co.x * sx_n))
        liner_obj = _finish_bm(bm_n, f"BLDC_Nomex_Liner_{tooth_idx+1:02d}", nomex_mat, smooth=False)
        st1_col.objects.link(liner_obj)
        _attach(liner_obj, "pelvis_R", "MOD_HipR")
        ls = (12 + (tooth_idx // 3) * 2) if is_commercial else (8 + (tooth_idx // 3))
        _animate_slide(liner_obj, ls, ls + (10 if is_commercial else 6), Vector((0.032, 0.0, 0.0)))

        # 2) REAL Multi-Turn Wound Enameled Copper Wire Loops encircling EACH tooth shank!
        #    Tooth shank runs radially along u (24.0..31.4 mm), cross-section v=±1.6 mm, w=±4.0 mm.
        #    2 layers x 6 turns stacked radially along u = 12 unmistakable gleaming loops per tooth (216 total!)
        bm_c = bmesh.new()
        wire_r = 0.00046
        for layer_i in range(2):
            half_t = 0.00225 + layer_i * 0.00078     # wraps clearly outside ±1.6 mm steel tooth!
            half_w = 0.00445 + layer_i * 0.00055     # gleaming end-turns protrude clearly past ±4.0 mm iron stack!
            for turn_i in range(6):
                u_c = 0.0251 + turn_i * 0.00105
                # Rounded rectangle in (v, w) encircling the tooth shank at radial station u_c
                rc = 0.00085
                corners = (
                    (half_t - rc, half_w - rc, 0.0),
                    (-half_t + rc, half_w - rc, 90.0),
                    (-half_t + rc, -half_w + rc, 180.0),
                    (half_t - rc, -half_w + rc, 270.0),
                )
                loop_pts = []
                for cv, cw, a0 in corners:
                    for s_i in range(3):
                        aa = math.radians(a0 + s_i * 30.0)
                        loop_pts.append((cv + rc * math.cos(aa), cw + rc * math.sin(aa)))
                n_lp = len(loop_pts)
                rings = []
                for li in range(n_lp):
                    cv, cw = loop_pts[li]
                    nv, nw = loop_pts[(li + 1) % n_lp]
                    dv, dw = nv - cv, nw - cw
                    dl = math.hypot(dv, dw) or 1.0
                    ov, ow = -dw / dl, dv / dl
                    rings.append([
                        bm_c.verts.new(_lpt(u_c + wire_r, cv, cw)),
                        bm_c.verts.new(_lpt(u_c, cv + ov * wire_r, cw + ow * wire_r)),
                        bm_c.verts.new(_lpt(u_c - wire_r, cv, cw)),
                        bm_c.verts.new(_lpt(u_c, cv - ov * wire_r, cw - ow * wire_r)),
                    ])
                for li in range(n_lp):
                    r0, r1 = rings[li], rings[(li + 1) % n_lp]
                    for si in range(4):
                        sn = (si + 1) % 4
                        bm_c.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
        coil_obj = _finish_bm(bm_c, f"BLDC_Wound_Coil_{tooth_idx+1:02d}", copper_mat, smooth=True)
        st1_col.objects.link(coil_obj)
        _attach(coil_obj, "pelvis_R", "MOD_HipR")
        # Stagger in true 3-phase U -> V -> W order
        phase_grp = tooth_idx % 3
        if is_commercial:
            cs = 24 + phase_grp * 8 + (tooth_idx // 3) * 3
            _animate_slide(coil_obj, cs, cs + 12, Vector((0.036 * ca * 0.0 + 0.036, 0.0, 0.0)))
        else:
            cs = 16 + phase_grp * 5 + (tooth_idx // 3)
            _animate_slide(coil_obj, cs, cs + 7, Vector((0.036 * ca * 0.0 + 0.036, 0.0, 0.0)))

    for tk in range(18):
        _build_coil_and_liner(tk, tk * 20.0)

    # 3-phase copper star-point bus ring at stator inner end-turn (R = 22.8 mm, X = 0.2262)
    bm_bus = bmesh.new()
    _add_annular_ring(bm_bus, 0.0238, 0.0220, 0.0014, segs=36, center=(x_stator - 0.0056, y_stator, 0.0), axis="X")
    bus_obj = _finish_bm(bm_bus, "BLDC_3Phase_Star_BusRing", copper_mat, smooth=True)
    st1_col.objects.link(bus_obj)
    _attach(bus_obj, "pelvis_R", "MOD_HipR")
    _animate_slide(bus_obj, (54 if is_commercial else 32), (66 if is_commercial else 38), Vector((-0.030, 0.0, 0.0)))

    # ------------------------------------------------------------------
    # 2. Build ALL 3 REAL KiCad 10 .kicad_pcb boards (real open Ø3.2 mm H1-H4!)
    # ------------------------------------------------------------------
    pcb_world_info: Dict[str, Dict[str, Any]] = {}

    def _build_real_kicad_pcb(key: str, placement: Dict[str, Any]):
        nonlocal bolt_anim_count
        parsed = parse_kicad_pcb(pcb_dir / REAL_PCB_FILES[key])
        outline = parsed["outline"]
        t_m = parsed["thickness_mm"] * 0.001
        st_num = int(placement["stage"])
        st_s, st_e = int(st_by_num[st_num]["start"]), int(st_by_num[st_num]["end"])
        col = stage_cols[st_num]
        rig_key, mod_key = placement.get("rig_group", "root"), placement.get("mod_group", "root")

        bm_sub = bmesh.new()
        if outline["shape"] == "annulus":
            _add_annular_ring(bm_sub, outline["r_outer_mm"] * 0.001, outline["r_inner_mm"] * 0.001, t_m, segs=48)
            sub_mat = pcb_mats["fr4_teal"]
        else:
            w, h, cr = outline["width_mm"] * 0.001, outline["height_mm"] * 0.001, outline.get("corner_r_mm", 3.0) * 0.001
            pts2d = [
                (cx_s + cr * math.cos(math.radians(a0 + s * 22.5)), cy_s + cr * math.sin(math.radians(a0 + s * 22.5)))
                for cx_s, cy_s, a0 in ((w * 0.5 - cr, h * 0.5 - cr, 0.0), (-w * 0.5 + cr, h * 0.5 - cr, 90.0), (-w * 0.5 + cr, -h * 0.5 + cr, 180.0), (w * 0.5 - cr, -h * 0.5 + cr, 270.0))
                for s in range(5)
            ]
            bot = [bm_sub.verts.new((x, y, -t_m * 0.5)) for x, y in pts2d]
            top = [bm_sub.verts.new((x, y, t_m * 0.5)) for x, y in pts2d]
            bm_sub.faces.new(list(reversed(bot)))
            bm_sub.faces.new(top)
            for k in range(len(pts2d)):
                kn = (k + 1) % len(pts2d)
                bm_sub.faces.new((bot[k], bot[kn], top[kn], top[k]))
            sub_mat = pcb_mats["fr4_green"]

        parent_obj = _finish_bm(bm_sub, placement["label"], sub_mat)
        parent_obj.location = Vector(placement["center_m"])
        parent_obj.rotation_euler = Euler([math.radians(a) for a in placement["euler_deg"]], "XYZ")
        col.objects.link(parent_obj)
        _attach(parent_obj, rig_key, mod_key)

        if parsed["mounting_holes_mm"]:
            bm_cut = bmesh.new()
            for mh in parsed["mounting_holes_mm"]:
                _add_cyl(bm_cut, 0.0016, t_m * 3.0, segs=20, center=(mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, 0.0))
            cutter = _finish_bm(bm_cut, f"_CUTTER_{key}", sub_mat)
            cutter.location = parent_obj.location.copy()
            cutter.rotation_euler = parent_obj.rotation_euler.copy()
            col.objects.link(cutter)
            cutter.parent = parent_obj.parent
            bpy.context.view_layer.update()
            mod = parent_obj.modifiers.new(name="Drill_H1_H4", type="BOOLEAN")
            mod.operation = "DIFFERENCE"
            if hasattr(mod, "solver"):
                mod.solver = "EXACT"
            mod.object = cutter
            bpy.ops.object.select_all(action="DESELECT")
            parent_obj.select_set(True)
            bpy.context.view_layer.objects.active = parent_obj
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception:
                parent_obj.modifiers.remove(mod)
            bpy.data.objects.remove(cutter, do_unlink=True)

        batches: Dict[str, Any] = {}
        def get_bm(mk: str):
            if mk not in batches:
                batches[mk] = bmesh.new()
            return batches[mk]

        z_top = t_m * 0.5
        bm_cu = get_bm("cu_trace")
        for x1, y1, x2, y2, w in parsed["traces_fcu"]:
            dx, dy = x2 - x1, y2 - y1
            sl = math.hypot(dx, dy)
            if sl < 1e-4:
                continue
            hw = max(w, 0.22) * 0.0005
            nx, ny = -dy / sl * hw, dx / sl * hw
            z_tr = z_top + 0.00009
            bm_cu.faces.new((
                bm_cu.verts.new((x1 * 0.001 + nx, y1 * 0.001 + ny, z_tr)),
                bm_cu.verts.new((x1 * 0.001 - nx, y1 * 0.001 - ny, z_tr)),
                bm_cu.verts.new((x2 * 0.001 - nx, y2 * 0.001 - ny, z_tr)),
                bm_cu.verts.new((x2 * 0.001 + nx, y2 * 0.001 + ny, z_tr)),
            ))

        bm_gold = get_bm("gold")
        for vx, vy, vs in parsed["vias"]:
            _add_cyl(bm_gold, max(vs, 0.55) * 0.0005, 0.00018, segs=6, center=(vx * 0.001, vy * 0.001, z_top + 0.00010))
        for mh in parsed["mounting_holes_mm"]:
            mx, my = mh["x_mm"] * 0.001, mh["y_mm"] * 0.001
            _add_annular_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=20, center=(mx, my, z_top + 0.00012))
            _add_annular_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=20, center=(mx, my, -z_top - 0.00012))
            _add_annular_ring(bm_gold, 0.00172, 0.00158, t_m + 0.0001, segs=20, center=(mx, my, 0.0))

        for fp in parsed["footprints"]:
            fx, fy, ang = fp["x_mm"] * 0.001, fp["y_mm"] * 0.001, math.radians(fp["rot_deg"])
            ca, sa = math.cos(ang), math.sin(ang)
            pkg, kind = fp["pkg"], fp["pkg"]["kind"]
            if kind in ("mounting_hole", "fiducial"):
                continue
            def _rbox(mk, sx_m, sy_m, sz_m, zc_m):
                bm_t = get_bm(mk)
                for v in bmesh.ops.create_cube(bm_t, size=1.0)["verts"]:
                    lx, ly, lz = v.co.x * sx_m, v.co.y * sy_m, v.co.z * sz_m
                    v.co.x, v.co.y, v.co.z = lx * ca - ly * sa + fx, lx * sa + ly * ca + fy, lz + zc_m
            def _rcyl(mk, r_m, h_m, zc_m, segs=16):
                bm_t = get_bm(mk)
                for v in bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=segs, radius1=r_m, radius2=r_m, depth=h_m)["verts"]:
                    v.co.x += fx; v.co.y += fy; v.co.z += zc_m
            for px, py, pw, ph in fp["pads"][:24]:
                rx, ry = (px * ca - py * sa) * 0.001 + fx, (px * sa + py * ca) * 0.001 + fy
                for v in bmesh.ops.create_cube(bm_gold, size=1.0)["verts"]:
                    lx, ly = v.co.x * (pw * 0.001), v.co.y * (ph * 0.001)
                    v.co.x, v.co.y, v.co.z = lx * ca - ly * sa + rx, lx * sa + ly * ca + ry, v.co.z * 0.00018 + z_top + 0.00010
            if kind == "ecap":
                hm = pkg["h_mm"] * 0.001
                _rcyl(pkg["mat"], pkg["diam_mm"] * 0.0005, hm, z_top + hm * 0.5, 18)
                _rcyl("stainless", pkg["diam_mm"] * 0.00046, 0.0004, z_top + hm + 0.0001, 18)
            elif kind == "ic":
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _rbox(pkg["mat"], sx, sy, hm, z_top + hm * 0.5 + 0.0002)
                if pkg.get("leads"):
                    _rbox("stainless", pkg["lead_w"] * 0.001, pkg["lead_h"] * 0.001, 0.00045, z_top + 0.0003)
            elif kind == "xt60":
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _rbox("xt60_yellow", sx, sy, hm, z_top + hm * 0.5)
                _rcyl("gold", 0.0019, hm * 0.65, z_top + hm * 0.55, 10)
            else:
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _rbox(pkg["mat"], sx, sy, hm, z_top + hm * 0.5 + 0.0001)
                if kind in ("smd_cap", "smd_res", "fuse"):
                    _rbox("stainless", sx * 1.08, sy * 0.96, hm * 0.96, z_top + hm * 0.5 + 0.0001)

        for mk, bm_t in batches.items():
            if len(bm_t.verts) == 0:
                bm_t.free()
                continue
            ch_obj = _finish_bm(bm_t, f"{placement['label']}_{mk}", pcb_mats[mk], smooth=(mk == "ecap"))
            ch_obj.parent = parent_obj
            col.objects.link(ch_obj)

        sdir = Vector(placement["screw_dir"]).normalized()
        rot_mat = parent_obj.rotation_euler.to_matrix()
        conns_world = {ref: parent_obj.location + rot_mat @ Vector((cx_mm * 0.001, cy_mm * 0.001, z_top + 0.008)) for ref, (cx_mm, cy_mm) in parsed["key_connectors_mm"].items()}
        pcb_world_info[key] = {"conns": conns_world, "sdir": sdir, "rig_key": rig_key, "mod_key": mod_key}

        p_start = st_s + (14 if key == "joint_ring_6l" else 16)
        _animate_slide(parent_obj, p_start, min(st_e - 8, p_start + 12), sdir * 0.056)
        for idx, mh in enumerate(parsed["mounting_holes_mm"]):
            wpt = parent_obj.location + rot_mat @ Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, z_top + 0.0003))
            wo = _make_washer_mesh(f"WASHER_{key}_M3_{idx+1:02d}", 0.007, 0.0032, 0.0007, pcb_mats["stainless"])
            wo.location = wpt; wo.rotation_mode = "QUATERNION"; wo.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(wo); _attach(wo, rig_key, mod_key)
            _animate_slide(wo, p_start + 6 + idx, min(st_e, p_start + 12 + idx), sdir * 0.036)
            bo = _make_shcs_bolt(f"BOLT_{key}_M3_{idx+1:02d}", 0.003, placement["bolt_len_m"], pcb_mats["stainless"])
            bo.location = wpt + sdir * 0.0007; bo.rotation_mode = "QUATERNION"; bo.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(bo); _attach(bo, rig_key, mod_key)
            _animate_fastener_2phase(bo, p_start + 8 + idx, min(st_e, p_start + 18 + idx), sdir, approach_m=0.038, engage_m=0.004, turns=3.5)
            bolt_anim_count += 1
        return parsed

    pcb_stats = {}
    for key, pl in brep_data["pcb_placements"].items():
        p = _build_real_kicad_pcb(key, pl)
        pcb_stats[key] = {"footprints": p["footprint_count"], "traces_fcu": p["trace_count_fcu"], "vias": p["via_count"], "mounting_holes": len(p["mounting_holes_mm"])}

    # ------------------------------------------------------------------
    # 3. Real IP54 Rubber Cable Grommets + Zero-Clip Hollow-Bore & Raceway Harnesses!
    # ------------------------------------------------------------------
    def _add_grommet(name: str, center_xyz: Tuple[float, float, float], axis: str, r_out: float, r_in: float, thick: float, start_f: int, col, rig_key: str = "root", mod_key: str = "root"):
        bm = bmesh.new()
        _add_annular_ring(bm, r_out, r_in, thick, segs=24, center=center_xyz, axis=axis)
        go = _finish_bm(bm, name, pcb_mats["rubber_grommet"], smooth=True)
        col.objects.link(go)
        _attach(go, rig_key, mod_key)
        _animate_slide(go, start_f, start_f + 8, Vector((0.0, 0.0, 0.025)))
        return go

    st7_col, st12_col = stage_cols[7], stage_cols[12]
    _add_grommet("GRM_Hip_R", (0.150, -0.064, 0.068), "X", 0.0115, 0.0068, 0.007, _sf(7, 0.00), st7_col)
    _add_grommet("GRM_Hip_L", (-0.150, -0.064, 0.068), "X", 0.0115, 0.0068, 0.007, _sf(7, 0.02), st7_col)
    _add_grommet("GRM_Charge_58V", (-0.150, -0.094, 0.002), "X", 0.0105, 0.0058, 0.007, _sf(7, 0.04), st7_col)
    _add_grommet("GRM_EStop", (0.0, -0.068, 0.115), "Z", 0.0088, 0.0046, 0.007, _sf(7, 0.06), st7_col)
    _add_grommet("GRM_QDD_HipR", (0.2005, 0.1166, 0.052), "Z", 0.0092, 0.0052, 0.006, _sf(3, 0.49), stage_cols[3], "pelvis_R", "MOD_HipR")

    def _make_cable(name: str, pts: List[Tuple[float, float, float]], r_m: float, mat_key: str, sf: int, ef: int, col, rig_key: str = "root", mod_key: str = "root", plug_a: str = "none", plug_b: str = "none"):
        cd = bpy.data.curves.new(name=f"CRV_{name}", type="CURVE")
        cd.dimensions = "3D"; cd.resolution_u = 10; cd.bevel_depth = r_m; cd.bevel_resolution = 4; cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, pxyz in enumerate(pts):
            sp.points[i].co = (pxyz[0], pxyz[1], pxyz[2], 1.0)
        obj = bpy.data.objects.new(name, cd)
        obj.data.materials.append(pcb_mats[mat_key])
        col.objects.link(obj)
        _attach(obj, rig_key, mod_key)
        if sf > 1:
            _key_vis_rec(obj, True, 1)
            _key_vis_rec(obj, True, sf - 1)
        _key_vis_rec(obj, False, sf)
        cd.bevel_factor_start = 0.0; cd.bevel_factor_end = 0.02
        cd.keyframe_insert(data_path="bevel_factor_end", frame=sf)
        cd.bevel_factor_end = 1.0
        cd.keyframe_insert(data_path="bevel_factor_end", frame=ef)
        _set_curve_interp(cd, "BEZIER", "bevel_factor_end")
        _set_interp(obj, "CONSTANT", "hide_")
        for tag, pt_xyz, pk, pf in (("A", pts[0], plug_a, sf + 2), ("B", pts[-1], plug_b, ef - 4)):
            if pk == "none":
                continue
            sx, sy, sz = (0.011, 0.008, 0.009) if "xt60" in pk else ((0.009, 0.007, 0.008) if "phoenix" in pk else (0.006, 0.005, 0.005))
            bm_p = bmesh.new(); _add_box(bm_p, sx, sy, sz)
            po = _finish_bm(bm_p, f"PLUG_{name}_{tag}", pcb_mats[pk])
            po.location = Vector(pt_xyz)
            col.objects.link(po); _attach(po, rig_key, mod_key)
            _animate_slide(po, max(sf, pf - 3), min(total_frames, pf + 5), Vector((0.0, -0.020, 0.0)))
        return obj

    hc = pcb_world_info["pelvic_hub_8l"]["conns"]
    bc = pcb_world_info["bms_charger_4l"]["conns"]
    jc = pcb_world_info["joint_ring_6l"]["conns"]
    def _pt(v: Vector, dx=0.0, dy=0.0, dz=0.0) -> Tuple[float, float, float]:
        return (v.x + dx, v.y + dy, v.z + dz)

    # Stage 03: Hollow-bore 3-phase U/V/W + brake wires strictly inside Ø26 mm central shaft bore (R <= 9 mm)!
    j_phase = jc.get("J_PHASE_UVW", Vector((0.194, 0.111, -0.039)))
    j_brake = jc.get("J_BRAKE", Vector((0.194, 0.136, 0.032)))
    st3_col = stage_cols[3]
    cbl3_dur = 18 if is_commercial else 12
    for nm, mk, dy, fr in (("CBL_HipR_Phase_U", "wire_red", -0.004, 0.53), ("CBL_HipR_Phase_V", "wire_yellow", 0.0, 0.57), ("CBL_HipR_Phase_W", "wire_blue", 0.004, 0.62)):
        sf = _sf(3, fr)
        _make_cable(nm, [_pt(j_phase, -0.001, dy, 0.0), (0.195, 0.1166 + dy, -0.006), (0.218, 0.1166 + dy, -0.004), (0.232, 0.1166 + dy, 0.006)], 0.0014, mk, sf, min(st_by_num[3]["end"], sf + cbl3_dur), st3_col, "pelvis_R", "MOD_HipR", plug_a=("phoenix_green" if nm.endswith("_U") else "none"))
    sf_brk = _sf(3, 0.66)
    _make_cable("CBL_HipR_Brake_48V", [_pt(j_brake), (0.195, 0.119, 0.007), (0.214, 0.119, 0.007), (0.222, 0.119, 0.018)], 0.0011, "wire_orange", sf_brk, min(st_by_num[3]["end"], sf_brk + cbl3_dur), st3_col, "pelvis_R", "MOD_HipR", plug_a="jst_white")

    # Stage 07: Internal pelvis harnesses routed through drilled grommets (ZERO wall clipping!)
    j_bat = hc.get("J_BAT", Vector((0.126, -0.068, -0.030)))
    j_pack = bc.get("J_PACK_48V", Vector((-0.017, -0.130, 0.030)))
    j_chg = bc.get("J_CHG_58V", Vector((-0.116, -0.130, 0.071)))
    j_bal_a = bc.get("J_BAL_A", Vector((-0.053, -0.130, 0.080)))
    j_bal_b = bc.get("J_BAL_B", Vector((-0.028, -0.130, 0.080)))
    j_can_bms = bc.get("J_CAN_BMS", Vector((-0.020, -0.130, 0.015)))
    j_estop = hc.get("J_ESTOP", Vector((0.046, -0.068, -0.042)))
    j_hmi = hc.get("J_HMI_PANEL", Vector((0.086, -0.068, -0.044)))
    j_can_r = hc.get("J_CAN_R", Vector((0.096, -0.068, 0.044)))
    j_chg_out = hc.get("J_CHG_OUT", Vector((0.116, -0.068, 0.039)))

    cbl7_dur = 22 if is_commercial else 18
    for nm, pts, r_m, mk, fr, pa, pb in (
        ("CBL_48V_Main_Pos", [_pt(j_pack), _pt(j_pack, 0.028, -0.004, -0.020), (0.040, -0.112, -0.020), _pt(j_bat, 0.0, -0.008, 0.002), _pt(j_bat)], 0.0023, "wire_red", 0.11, "xt60_yellow", "xt60_yellow"),
        ("CBL_48V_Main_Neg", [_pt(j_pack, 0.0, 0.0, -0.004), _pt(j_pack, 0.028, -0.004, -0.026), (0.040, -0.112, -0.028), _pt(j_bat, 0.0, -0.008, -0.003), _pt(j_bat, 0.0, 0.0, -0.003)], 0.0023, "wire_black", 0.15, "none", "none"),
        ("CBL_58V_Charge_Pos", [(-0.150, -0.094, 0.004), (-0.142, -0.120, 0.032), (-0.132, -0.132, 0.064), _pt(j_chg, 0.0, -0.004, 0.002), _pt(j_chg)], 0.0019, "wire_orange", 0.21, "xt60_yellow", "phoenix_green"),
        ("CBL_58V_Charge_Neg", [(-0.150, -0.094, -0.002), (-0.142, -0.120, 0.024), (-0.132, -0.132, 0.056), _pt(j_chg, 0.0, -0.004, -0.003), _pt(j_chg, 0.0, 0.0, -0.003)], 0.0019, "wire_black", 0.25, "none", "none"),
        ("CBL_15S_Balance_A", [_pt(j_bal_a), _pt(j_bal_a, 0.0, -0.004, 0.014), (-0.053, -0.118, 0.099), (-0.053, -0.090, 0.095)], 0.0016, "wire_ribbon", 0.32, "jst_white", "none"),
        ("CBL_15S_Balance_B", [_pt(j_bal_b), _pt(j_bal_b, 0.0, -0.004, 0.014), (-0.028, -0.118, 0.099), (-0.028, -0.090, 0.095)], 0.0016, "wire_ribbon", 0.36, "jst_white", "none"),
        ("CBL_BMS_CAN_FD", [_pt(j_can_bms), (0.005, -0.124, 0.006), (0.024, -0.096, 0.006), (0.044, -0.072, 0.012)], 0.0014, "wire_teal", 0.45, "jst_white", "jst_white"),
        ("CBL_EStop_STO", [_pt(j_estop), (0.030, -0.080, 0.030), (0.012, -0.072, 0.092), (0.0, -0.068, 0.115)], 0.0015, "wire_yellow", 0.53, "jst_white", "none"),
        ("CBL_HMI_LED", [_pt(j_hmi), (0.094, -0.086, -0.030), (0.094, -0.124, 0.025), (0.060, -0.136, 0.052)], 0.0012, "wire_cyan", 0.62, "jst_white", "none"),
    ):
        sf = _sf(7, fr)
        _make_cable(nm, pts, r_m, mk, sf, min(st_by_num[7]["end"], sf + cbl7_dur), st7_col, "root", "root", plug_a=pa, plug_b=pb)

    # Stages 09 & 10: Right Thigh & Shank internal raceway wires laid INSIDE channel BEFORE covers snap shut!
    sk = STACKUP_MM
    txr, sxr = sk["thigh_x_r"] * 0.001, sk["shank_x_r"] * 0.001
    _make_cable("CBL_ThgR_Raceway_48V", [(txr - 0.002, 0.133, -0.050), (txr - 0.002, 0.133, -0.140), (txr - 0.002, 0.133, -0.220)], 0.0024, "wire_red", _sf(9, 0.57), _sf(9, 0.79), stage_cols[9], "pelvis_R", "MOD_ThighUp_R")
    _make_cable("CBL_ThgR_Raceway_CAN", [(txr + 0.002, 0.133, -0.050), (txr + 0.002, 0.133, -0.140), (txr + 0.002, 0.133, -0.220)], 0.0018, "wire_teal", _sf(9, 0.62), _sf(9, 0.83), stage_cols[9], "pelvis_R", "MOD_ThighUp_R")
    _make_cable("CBL_ShkR_Raceway_48V", [(sxr - 0.002, 0.132, -0.470), (sxr - 0.002, 0.132, -0.555), (sxr - 0.002, 0.132, -0.640)], 0.0024, "wire_red", _sf(10, 0.57), _sf(10, 0.79), stage_cols[10], "thigh_ext_R", "MOD_ShankUp_R")
    _make_cable("CBL_ShkR_Raceway_CAN", [(sxr + 0.002, 0.132, -0.470), (sxr + 0.002, 0.132, -0.555), (sxr + 0.002, 0.132, -0.640)], 0.0018, "wire_teal", _sf(10, 0.62), _sf(10, 0.83), stage_cols[10], "thigh_ext_R", "MOD_ShankUp_R")

    # Stage 12: Inter-module harnesses exiting DRILLED grommets GRM_Hip_R/L at Z=+68 (ABOVE PEL_102 Z_max=58!)
    _make_cable("CBL_HipR_48V_Pos", [_pt(j_chg_out), (0.128, -0.064, 0.068), (0.150, -0.064, 0.068), (0.180, -0.032, 0.068), (0.184, 0.072, 0.068), (0.2005, 0.1166, 0.052)], 0.0022, "wire_red", _sf(12, 0.63), _sf(12, 0.89), st12_col, "root", "root", plug_a="phoenix_green")
    _make_cable("CBL_HipR_CAN_FD", [_pt(j_can_r), (0.120, -0.064, 0.064), (0.150, -0.064, 0.064), (0.186, -0.028, 0.064), (0.190, 0.078, 0.064), (0.2005, 0.1166, 0.052)], 0.0017, "wire_teal", _sf(12, 0.65), _sf(12, 0.92), st12_col, "root", "root", plug_a="jst_white")
    _make_cable("CBL_HipL_48V_Pos", [(-0.080, -0.064, 0.068), (-0.150, -0.064, 0.068), (-0.180, -0.032, 0.068), (-0.184, 0.072, 0.068), (-0.2005, 0.1166, 0.052)], 0.0022, "wire_red", _sf(12, 0.68), _sf(12, 0.95), st12_col)
    _make_cable("CBL_HipL_CAN_FD", [(-0.080, -0.064, 0.064), (-0.150, -0.064, 0.064), (-0.186, -0.028, 0.064), (-0.190, 0.078, 0.064), (-0.2005, 0.1166, 0.052)], 0.0017, "wire_teal", _sf(12, 0.71), _sf(12, 0.97), st12_col)

    # Bilateral Knee & Ankle service loops + Left leg raceway harnesses (rigged to follow telescoping!)
    for side, sx, tx_m, sx_m in (("R", 1.0, txr, sxr), ("L", -1.0, -txr, -sxr)):
        if side == "L":
            _make_cable("CBL_ThgL_48V", [(tx_m - 0.002, 0.133, -0.050), (tx_m - 0.002, 0.133, -0.220)], 0.0024, "wire_red", _sf(12, 0.73), _sf(12, 0.92), st12_col, "pelvis_L")
            _make_cable("CBL_ShkL_48V", [(sx_m - 0.002, 0.132, -0.470), (sx_m - 0.002, 0.132, -0.640)], 0.0024, "wire_red", _sf(12, 0.76), _sf(12, 0.95), st12_col, "thigh_ext_L")
        _make_cable(f"CBL_KneeLoop_48V_{side}", [(tx_m, 0.133, -0.210), (tx_m, 0.152, -0.320), (sx_m, 0.156, -0.420), (sx_m, 0.132, -0.485)], 0.0026, "wire_red", _sf(12, 0.79), _sf(12, 0.97), st12_col, f"thigh_ext_{side}")
        _make_cable(f"CBL_KneeLoop_CAN_{side}", [(tx_m, 0.140, -0.210), (tx_m, 0.160, -0.320), (sx_m, 0.162, -0.420), (sx_m, 0.140, -0.485)], 0.0019, "wire_teal", _sf(12, 0.81), _sf(12, 0.97), st12_col, f"thigh_ext_{side}")
        _make_cable(f"CBL_AnkleLoop_48V_{side}", [(sx_m, 0.132, -0.610), (sx_m, 0.148, -0.720), (sx * 0.289, 0.136, -0.820)], 0.0022, "wire_red", _sf(12, 0.84), s12_e, st12_col, f"shank_ext_{side}")
        _make_cable(f"CBL_AnkleLoop_CAN_{side}", [(sx_m, 0.140, -0.610), (sx_m, 0.154, -0.720), (sx * 0.289, 0.144, -0.820)], 0.0016, "wire_teal", _sf(12, 0.87), s12_e, st12_col, f"shank_ext_{side}")

    # Solo-window visibility on MOD_* empties using scale=0 (doesn't clobber per-part hide_render keyframes!)
    for mk, w_end in (
        ("MOD_HipR", st_by_num[3]["end"]),
        ("MOD_ThighUp_R", st_by_num[9]["end"]),
        ("MOD_ThighLo_R", st_by_num[9]["end"]),
        ("MOD_ShankUp_R", st_by_num[10]["end"]),
        ("MOD_ShankLo_R", st_by_num[10]["end"]),
        ("MOD_Foot_R", st_by_num[11]["end"]),
    ):
        _set_module_solo_window(mods[mk], 1, w_end, s12_s)

    # Also hide Pelvis chassis during solo Thigh/Shank/Foot build (Stages 09-11), restoring at Stage 12!
    s8_e = st_by_num[8]["end"]
    s9_s = st_by_num[9]["start"]
    s11_e = st_by_num[11]["end"]
    for ch in rig_root.children:
        if ch.name.startswith(("RIG_", "MOD_")):
            continue
        ch.scale = (1.0, 1.0, 1.0)
        ch.keyframe_insert(data_path="scale", frame=1)
        ch.keyframe_insert(data_path="scale", frame=s8_e)
        ch.scale = (0.0001, 0.0001, 0.0001)
        ch.keyframe_insert(data_path="scale", frame=s9_s)
        ch.keyframe_insert(data_path="scale", frame=s11_e)
        ch.scale = (1.0, 1.0, 1.0)
        ch.keyframe_insert(data_path="scale", frame=s12_s)
        ch.keyframe_insert(data_path="scale", frame=total_frames)
        _set_interp(ch, "CONSTANT", "scale")
    for rk in ("pelvis_L", "pelvis_R"):
        for ch in rigs[rk].children:
            if ch.name.startswith(("RIG_", "MOD_")):
                continue
            ch.scale = (1.0, 1.0, 1.0)
            ch.keyframe_insert(data_path="scale", frame=1)
            ch.keyframe_insert(data_path="scale", frame=s8_e)
            ch.scale = (0.0001, 0.0001, 0.0001)
            ch.keyframe_insert(data_path="scale", frame=s9_s)
            ch.keyframe_insert(data_path="scale", frame=s11_e)
            ch.scale = (1.0, 1.0, 1.0)
            ch.keyframe_insert(data_path="scale", frame=s12_s)
            ch.keyframe_insert(data_path="scale", frame=total_frames)
            _set_interp(ch, "CONSTANT", "scale")

    # ------------------------------------------------------------------
    # 4. Live Sizing-Adjustment Motions (Standard quick demo OR Commercial 3x Macro Cutaways!)
    # ------------------------------------------------------------------
    def _key_rig(rig_obj, keys: List[Tuple[int, Tuple[float, float, float]]]):
        for f, xyz in keys:
            rig_obj.location = Vector(xyz)
            rig_obj.keyframe_insert(data_path="location", frame=f)
        _set_interp(rig_obj, "BEZIER", "location")

    def _key_node_alpha(mat, keys: List[Tuple[int, float]]):
        if mat is None or mat.node_tree is None:
            return
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is None or "Alpha" not in bsdf.inputs:
            return
        inp = bsdf.inputs["Alpha"]
        for f, val in keys:
            inp.default_value = float(val)
            inp.keyframe_insert(data_path="default_value", frame=f)
        ad = mat.node_tree.animation_data
        if ad and ad.action:
            act = ad.action
            fcs = []
            if hasattr(act, "layers") and act.layers:
                for ly in act.layers:
                    for stp in getattr(ly, "strips", []):
                        for cb in getattr(stp, "channelbags", []):
                            fcs.extend(getattr(cb, "fcurves", []))
            elif hasattr(act, "fcurves"):
                fcs.extend(act.fcurves)
            for fc in fcs:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"

    def _key_rot_euler(obj, keys: List[Tuple[int, Tuple[float, float, float]]]):
        if obj is None:
            return
        obj.rotation_mode = "XYZ"
        for f, rpy in keys:
            obj.rotation_euler = Euler(rpy, "XYZ")
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(obj, "BEZIER", "rotation_euler")

    def _key_pin_pull(obj, end_loc: Vector, open_s: int, pull_e: int, hold_e: int, close_e: int, pull_vec: Vector):
        if obj is None:
            return
        for f, loc in (
            (open_s - 1, end_loc),
            (pull_e, end_loc + pull_vec),
            (hold_e, end_loc + pull_vec),
            (close_e, end_loc),
            (total_frames, end_loc),
        ):
            obj.location = loc
            obj.keyframe_insert(data_path="location", frame=f)
        ad = obj.animation_data
        if ad and ad.action:
            act = ad.action
            fcs = []
            if hasattr(act, "layers") and act.layers:
                for ly in act.layers:
                    for stp in getattr(ly, "strips", []):
                        for cb in getattr(stp, "channelbags", []):
                            fcs.extend(getattr(cb, "fcurves", []))
            elif hasattr(act, "fcurves"):
                fcs.extend(act.fcurves)
            for fc in fcs:
                if "location" not in fc.data_path:
                    continue
                for kp in fc.keyframe_points:
                    if kp.co[0] >= open_s - 1:
                        kp.interpolation = "BEZIER"

    if is_commercial:
        # MACRO 1 (901..1016): Backpack Waist Width — Ghost Cowl & Temporarily Clear Battery/PCBs -> Unobstructed HIWIN Rail + Cam Levers!
        _key_node_alpha(cutaway_mats.get("EXO_ID_01_Pelvis_Aero_Cowl"), [(1, 1.0), (906, 1.0), (918, 0.06), (1006, 0.06), (1016, 1.0), (total_frames, 1.0)])
        _key_node_alpha(cutaway_mats.get("PEL_108_PCABS_White_Backpack_Shell"), [(1, 0.13), (906, 0.13), (918, 0.03), (1006, 0.03), (1016, 0.13), (total_frames, 0.13)])
        # Briefly clear battery, PCBs & internal rear-mounted harnesses during Macro 1 (916..1008) so BOTH HIWIN rails, 5 mm rack & cam levers are 100% unobstructed!
        def _macro1_clear(obj):
            if obj is None or obj.name.startswith(("RIG_", "MOD_")):
                return
            for f, sc in ((915, (1.0, 1.0, 1.0)), (916, (0.0001, 0.0001, 0.0001)), (1007, (0.0001, 0.0001, 0.0001)), (1008, (1.0, 1.0, 1.0))):
                obj.scale = sc
                obj.keyframe_insert(data_path="scale", frame=f)
            _set_interp(obj, "CONSTANT", "scale")
        for ch in list(rig_root.children):
            nm = ch.name
            if any(k in nm for k in (
                "PEL_115_Battery", "REAL_PCB_PelvicHub", "REAL_PCB_BMS",
                "PEL_114C_", "PEL_128_", "BOLT_pelvic_hub", "BOLT_bms_charger",
                "WASHER_pelvic_hub", "WASHER_bms_charger", "FST_P10_",
                "CBL_48V_Main", "CBL_58V_Charge", "CBL_15S_Balance",
                "CBL_BMS_CAN", "CBL_EStop_STO", "CBL_HMI_LED",
                "PLUG_CBL_48V", "PLUG_CBL_58V", "PLUG_CBL_15S",
                "PLUG_CBL_BMS", "PLUG_CBL_EStop", "PLUG_CBL_HMI",
                "PEL_125_Grab_", "PEL_125_Therapist_", "WASHER_GRAB_", "BOLT_GRAB_",
                "PEL_108B_", "PEL_110_", "PEL_111_",
                "PEL_112_", "PEL_117_", "PEL_118_", "PEL_119_",
                "PEL_120_", "PEL_127_", "PEL_129_", "EXO_ID_01B_",
            )):
                _macro1_clear(ch)
        # Synchronized top dial -> vertical shaft -> central bevel gearbox -> twin-handed TR10x2 lead-screw + IP54 bellows!
        _key_rot_euler(mech_objs.get("PEL_107C_External_Waist_Dial_Knob"), [(1, (0, 0, 0)), (934, (0, 0, 0)), (962, (0, 0, math.radians(1440.0))), (970, (0, 0, math.radians(1440.0))), (992, (0, 0, math.radians(-810.0))), (1002, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rot_euler(mech_objs.get("PEL_107C_Vertical_Drive_Shaft"), [(1, (0, 0, 0)), (934, (0, 0, 0)), (962, (0, 0, math.radians(1440.0))), (970, (0, 0, math.radians(1440.0))), (992, (0, 0, math.radians(-810.0))), (1002, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rot_euler(mech_objs.get("PEL_107A_Sync_LeadScrew_LHRH"), [(1, (0, 0, 0)), (934, (0, 0, 0)), (962, (math.radians(1440.0), 0, 0)), (970, (math.radians(1440.0), 0, 0)), (992, (math.radians(-810.0), 0, 0)), (1002, (0, 0, 0)), (total_frames, (0, 0, 0))])
        for b_nm in ("PEL_106B_IP54_Slide_Bellows_L", "PEL_106B_IP54_Slide_Bellows_R"):
            bobj = mech_objs.get(b_nm)
            if bobj is not None:
                for f, sx_val in ((933, 1.0), (962, 2.80), (970, 2.80), (992, 0.25), (1002, 1.0), (total_frames, 1.0)):
                    bobj.scale = (sx_val, 1.0, 1.0)
                    bobj.keyframe_insert(data_path="scale", frame=f)
                _set_interp(bobj, "BEZIER", "scale")
        _key_rig(rigs["pelvis_L"], [(1, (0, 0, 0)), (934, (0, 0, 0)), (962, (-0.032, 0, 0)), (970, (-0.032, 0, 0)), (992, (0.018, 0, 0)), (1002, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["pelvis_R"], [(1, (0, 0, 0)), (934, (0, 0, 0)), (962, (0.032, 0, 0)), (970, (0.032, 0, 0)), (992, (-0.018, 0, 0)), (1002, (0, 0, 0)), (total_frames, (0, 0, 0))])

        # MACRO 2 (1017..1132): Thigh Telescoping — Flip Cam -> Pull 6 mm Pin Out (-Y) -> Slide +50 mm (5x 10 mm holes) -> Lock!
        _key_node_alpha(cutaway_mats.get("EXO_ID_03_Thigh_Fairing_R"), [(1, 1.0), (1020, 1.0), (1030, 0.22), (1122, 0.22), (1132, 1.0), (total_frames, 1.0)])
        _key_rot_euler(mech_objs.get("THG_309_Cam_Lock_Lever"), [(1, (0, 0, 0)), (1034, (0, 0, 0)), (1046, (0, 0, math.radians(-72.0))), (1106, (0, 0, math.radians(-72.0))), (1118, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_pin_pull(mech_objs.get("THG_308_17_4PH_Detent_Pin_6mm"), mech_end_locs.get("THG_308_17_4PH_Detent_Pin_6mm", Vector((0.283, 0.114, -0.224))), 1046, 1058, 1094, 1106, Vector((0.0, -0.014, 0.0)))
        _key_rig(rigs["thigh_ext_L"], [(1, (0, 0, 0)), (1058, (0, 0, 0)), (1094, (0, 0, -0.050)), (total_frames, (0, 0, -0.050))])
        _key_rig(rigs["thigh_ext_R"], [(1, (0, 0, 0)), (1058, (0, 0, 0)), (1094, (0, 0, -0.050)), (total_frames, (0, 0, -0.050))])

        # MACRO 3 (1133..1244): Shank Telescoping — Flip Cam -> Pull 6 mm Pin Out (-Y) -> Slide +40 mm (4x 10 mm holes) -> Lock!
        _key_node_alpha(cutaway_mats.get("EXO_ID_04_Shank_Shin_Guard_R"), [(1, 1.0), (1136, 1.0), (1146, 0.22), (1234, 0.22), (1244, 1.0), (total_frames, 1.0)])
        _key_rot_euler(mech_objs.get("SHK_406_Cam_Lock_Lever"), [(1, (0, 0, 0)), (1150, (0, 0, 0)), (1160, (0, 0, math.radians(-72.0))), (1214, (0, 0, math.radians(-72.0))), (1224, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_pin_pull(mech_objs.get("SHK_407_17_4PH_Detent_Pin_6mm"), mech_end_locs.get("SHK_407_17_4PH_Detent_Pin_6mm", Vector((0.2725, 0.1142, -0.634))), 1160, 1170, 1204, 1214, Vector((0.0, -0.014, 0.0)))
        _key_rig(rigs["shank_ext_L"], [(1, (0, 0, 0)), (1170, (0, 0, 0)), (1204, (0, 0, -0.040)), (total_frames, (0, 0, -0.040))])
        _key_rig(rigs["shank_ext_R"], [(1, (0, 0, 0)), (1170, (0, 0, 0)), (1204, (0, 0, -0.040)), (total_frames, (0, 0, -0.040))])

        # Keep AFO soles 100% planted on Z=-0.900 m (+50 mm Thigh + 40 mm Shank = +90 mm total!)
        _key_rig(rig_root, [(1, (0, 0, 0)), (1058, (0, 0, 0)), (1094, (0, 0, 0.050)), (1170, (0, 0, 0.050)), (1204, (0, 0, 0.090)), (total_frames, (0, 0, 0.090))])
    else:
        _key_rig(rigs["pelvis_L"], [(1, (0, 0, 0)), (669, (0, 0, 0)), (683, (-0.032, 0, 0)), (690, (-0.032, 0, 0)), (696, (0.018, 0, 0)), (704, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["pelvis_R"], [(1, (0, 0, 0)), (669, (0, 0, 0)), (683, (0.032, 0, 0)), (690, (0.032, 0, 0)), (696, (-0.018, 0, 0)), (704, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["thigh_ext_L"], [(1, (0, 0, 0)), (705, (0, 0, 0)), (716, (0, 0, -0.050)), (724, (0, 0, -0.050)), (732, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["thigh_ext_R"], [(1, (0, 0, 0)), (705, (0, 0, 0)), (716, (0, 0, -0.050)), (724, (0, 0, -0.050)), (732, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["shank_ext_L"], [(1, (0, 0, 0)), (705, (0, 0, 0)), (716, (0, 0, -0.045)), (724, (0, 0, -0.045)), (732, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rigs["shank_ext_R"], [(1, (0, 0, 0)), (705, (0, 0, 0)), (716, (0, 0, -0.045)), (724, (0, 0, -0.045)), (732, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_rig(rig_root, [(1, (0, 0, 0)), (705, (0, 0, 0)), (716, (0, 0, 0.095)), (724, (0, 0, 0.095)), (732, (0, 0, 0)), (total_frames, (0, 0, 0))])

    # ------------------------------------------------------------------
    # 5. Seamless Studio Floor (Z=-0.900 m) + Lights + Camera Choreography + HUD
    # ------------------------------------------------------------------
    bm_fl = bmesh.new()
    _add_box(bm_fl, 18.0, 18.0, 0.012, center=(0.0, 0.0, FLOOR_Z_M - 0.006))
    studio_col.objects.link(_finish_bm(bm_fl, "STUDIO_Floor", get_rgba_mat("floor", (0.04, 0.05, 0.075, 1.0), metallic=0.08, rough=0.68)))

    bm_ring = bmesh.new()
    _add_annular_ring(bm_ring, 0.56, 0.545, 0.002, segs=64, center=(0.0, 0.12, FLOOR_Z_M + 0.001))
    _add_annular_ring(bm_ring, 0.36, 0.352, 0.002, segs=64, center=(0.0, 0.12, FLOOR_Z_M + 0.001))
    studio_col.objects.link(_finish_bm(bm_ring, "STUDIO_Floor_Rings", get_rgba_mat("floor_ring", (0.06, 0.62, 0.78, 1.0), metallic=0.2, rough=0.4, emission=(0.06, 0.58, 0.76, 1.0), em_strength=1.4)))

    def _add_light(name: str, loc, rot_deg, energy: float, size: float, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc; lo.rotation_euler = [math.radians(a) for a in rot_deg]
        studio_col.objects.link(lo)

    _add_light("KEY_Light", (1.25, -1.65, 1.05), (62.0, 0.0, 38.0), 105.0, 2.0, (1.0, 0.96, 0.91))
    _add_light("FILL_Light", (-1.35, -1.35, 0.65), (72.0, 0.0, -45.0), 54.0, 2.2, (0.78, 0.88, 1.0))
    _add_light("RIM_Light", (0.45, 1.45, 0.95), (58.0, 0.0, 162.0), 96.0, 1.5, (0.85, 0.93, 1.0))

    cam_target = bpy.data.objects.new("CAM_Target", None)
    studio_col.objects.link(cam_target)
    cam_data = bpy.data.cameras.new("HERO_Camera")
    cam_data.lens, cam_data.clip_start, cam_data.clip_end = 36.0, 0.01, 35.0
    cam_obj = bpy.data.objects.new("HERO_Camera", cam_data)
    studio_col.objects.link(cam_obj)
    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target, trk.track_axis, trk.up_axis = cam_target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = cam_obj

    # Full-frame orbital cameras + OPEN-AIR 18N20P BLDC Hero Stage 01 + Crane-In Cover Reveal + Macro Sizing!
    if is_commercial:
        target_keys = [
            (1, 0.372, 0.117, 0.0),          # Open-air stator core
            (72, 0.405, 0.117, 0.0),         # Coils + outboard 20-pole magnet rotor side-by-side
            (116, 0.375, 0.117, 0.0),        # Rotor seated & housing closed
            (176, 0.398, 0.117, 0.0),        # QDD solid CNC flange + counterbored retainer + 8x M4 bolts!
            (248, 0.375, 0.117, 0.0),
            (249, 0.02, -0.02, 0.0),         # Pelvis spine & rails
            (416, 0.00, -0.08, 0.01),        # Battery & PCBs
            (472, 0.02, -0.05, 0.04),        # Grommets & internal harnesses
            (536, 0.00, -0.10, 0.02),        # Shell, E-stop, handles & BWS
            (537, 0.483, 0.117, 0.01),       # MOD_Thigh full 420 mm center
            (596, 0.483, 0.117, 0.01),
            (597, 0.472, 0.117, 0.00),       # MOD_Shank full 400 mm center
            (656, 0.472, 0.117, 0.00),
            (657, 0.39, 0.15, -0.03),        # MOD_Foot + outboard ASM-200B Ankle bench
            (720, 0.39, 0.15, -0.03),
            (721, 0.0, 0.08, -0.455),        # Stage 12 symmetrical exploded -> mated
            (824, 0.0, 0.08, -0.455),
            (836, 0.0, -0.02, -0.04),        # Stage 13 crane-in: Pelvis cowl & Hip shrouds
            (866, 0.0, 0.08, -0.36),         # Stage 13 crane-down: Thighs & Knee shrouds
            (900, 0.0, 0.08, -0.455),        # Stage 13 hero pull-back
            # MACRO 1 (901..1016): Backpack Waist Width HIWIN Rails, Synced Lead-Screw, Top Dial & IP54 Bellows
            (918, 0.0, -0.028, 0.042),
            (1012, 0.0, -0.028, 0.042),
            # MACRO 2 (1017..1132): Thigh Collar, Cam Lever, Detent Pin & 10-Hole Slider (+50 mm root lift!)
            (1034, 0.285, 0.110, -0.240),
            (1058, 0.285, 0.110, -0.240),
            (1094, 0.285, 0.110, -0.190),
            (1132, 0.285, 0.110, -0.190),
            # MACRO 3 (1133..1244): Shank Collar, Cam Lever, Detent Pin & 12-Hole Slider (+40 mm root lift!)
            (1150, 0.275, 0.110, -0.642),
            (1170, 0.275, 0.110, -0.642),
            (1204, 0.275, 0.110, -0.602),
            (1244, 0.275, 0.110, -0.602),
            # Hero pull-back & slow 360° crane finale
            (1262, 0.0, 0.08, -0.42),
            (1320, 0.0, 0.08, -0.42),
        ]
        orbit_keys = [
            (1, 0.54, -0.14, 0.06),          # Open-air stator core
            (48, 0.56, -0.12, 0.09),         # 216-turn copper coils wrapping on
            (72, 0.28, -0.22, 0.08),         # Side-by-side: 18 wound coils + 20 N/S magnets!
            (92, 0.58, -0.16, 0.08),         # Coaxial rotor glide & 360° airgap spin
            (116, 0.64, -0.22, 0.10),        # Housing + brake close
            (156, 0.58, -0.26, 0.08),        # Wolfrom gears & RB8016 rollers close-up
            (176, 0.57, -0.10, 0.06),        # Dedicated QDD front flange + counterbored M4 retainer ring macro!
            (248, 0.10, -0.24, 0.10),        # Real JointRing-6L & hollow-bore wires
            (249, 0.42, -0.78, 0.22),        # Pelvis spine & rails
            (360, 0.58, -0.56, 0.20),
            (416, 0.02, -0.64, 0.06),        # Real KiCad PCBs
            (472, 0.48, -0.46, 0.24),        # Drilled grommets & internal cables
            (536, -0.40, -0.66, 0.24),       # Handles & BWS D-rings
            (537, 1.06, -0.56, 0.14),        # Thigh full-frame orbit
            (566, 1.12, 0.14, 0.10),
            (596, 1.04, 0.68, 0.14),
            (597, 1.04, -0.54, 0.14),        # Shank full-frame orbit
            (626, 1.10, 0.14, 0.10),
            (656, 1.02, 0.66, 0.14),
            (657, 0.76, -0.28, 0.12),        # Foot + Ankle full orbit
            (688, 0.72, -0.18, 0.04),
            (720, 0.66, 0.34, 0.08),
            (721, 1.92, -2.18, -0.16),       # Stage 12 dynamic full-body sweep
            (824, 1.78, -2.14, -0.22),
            (836, 1.10, -1.28, 0.10),        # Stage 13 crane-in: Pelvis cowl & Hip shrouds
            (866, 1.35, -1.55, -0.28),       # Stage 13 crane-down: Thighs & Knee shrouds
            (900, 1.90, -2.18, -0.16),       # Stage 13 hero pull-back
            # MACRO 1: Elevated 3/4 view showing external top dial, vertical shaft, bevel gearbox, TR10x2 screw, rails & IP54 bellows!
            (922, 0.28, -0.56, 0.30),
            (962, 0.10, -0.56, 0.28),
            (1002, -0.20, -0.56, 0.29),
            (1016, -0.14, -0.58, 0.30),
            # MACRO 2: Thigh Collar, Cam Lever, Pin & 10-Hole Slider (+50 mm tracking!)
            (1034, 0.56, -0.14, -0.18),
            (1058, 0.56, -0.14, -0.18),
            (1094, 0.54, -0.15, -0.13),
            (1132, 0.51, -0.16, -0.12),
            # MACRO 3: Shank Collar, Cam Lever, Pin & 12-Hole Slider (+40 mm tracking!)
            (1150, 0.54, -0.14, -0.58),
            (1170, 0.54, -0.14, -0.58),
            (1204, 0.52, -0.15, -0.54),
            (1244, 0.50, -0.16, -0.53),
            # Hero pull-back
            (1262, 1.98, -2.26, -0.18),
        ]
        for k in range(1, 13):
            fk = 1262 + int(round(k * (1320 - 1262) / 12.0))
            ang = math.radians(-132.0 + k * 30.0)
            z_arc = -0.18 + 0.30 * math.sin(math.pi * (k / 12.0))
            orbit_keys.append((fk, round(2.55 * math.cos(ang), 3), round(0.08 + 2.55 * math.sin(ang), 3), round(z_arc, 3)))

        # Keep optical DoF disabled so the camera-parented HUD stays razor-sharp in every macro & wide shot!
        cam_data.dof.use_dof = False
    else:
        target_keys = [
            (1, 0.372, 0.117, 0.0),         # Open-air stator core
            (48, 0.405, 0.117, 0.0),        # Coils + outboard 20-pole magnet rotor side-by-side!
            (72, 0.375, 0.117, 0.0),        # Rotor seated & housing closed
            (168, 0.375, 0.117, 0.0),
            (169, 0.02, -0.02, 0.0),        # Pelvis spine & rails
            (288, 0.00, -0.08, 0.01),       # Battery & PCBs
            (336, 0.02, -0.05, 0.04),       # Grommets & internal harnesses
            (388, 0.00, -0.10, 0.02),       # Shell, E-stop, handles & BWS
            (389, 0.483, 0.117, 0.01),      # MOD_Thigh full 420 mm center
            (436, 0.483, 0.117, 0.01),
            (437, 0.472, 0.117, 0.00),      # MOD_Shank full 400 mm center
            (484, 0.472, 0.117, 0.00),
            (485, 0.39, 0.15, -0.03),       # MOD_Foot + outboard ASM-200B Ankle bench
            (536, 0.39, 0.15, -0.03),
            (537, 0.0, 0.08, -0.455),       # Stage 12 symmetrical exploded -> mated
            (612, 0.0, 0.08, -0.455),
            (620, 0.0, -0.02, -0.04),       # Stage 13 crane-in: Pelvis cowl & Hip shrouds
            (642, 0.0, 0.08, -0.36),        # Stage 13 crane-down: Thighs & Knee shrouds
            (668, 0.0, 0.08, -0.455),       # Stage 13 hero pull-back
            (704, 0.0, 0.02, -0.03),        # Stage 14A waist slide
            (732, 0.0, 0.08, -0.43),        # Stage 14B tall fit
            (780, 0.0, 0.08, -0.455),       # Stage 14C 360° hero crane turntable
        ]
        orbit_keys = [
            (1, 0.54, -0.14, 0.06),         # Stage 01 tight open-air stator core!
            (30, 0.56, -0.12, 0.09),        # 18 gleaming multi-turn copper coils wrapping on!
            (48, 0.28, -0.22, 0.08),        # Side-by-side: ALL 18 wound coils + OPEN rotor showing ALL 20 N/S magnets!
            (60, 0.58, -0.16, 0.08),        # Rotor glides over stator (0.7 mm airgap) & spins 360°!
            (72, 0.64, -0.22, 0.10),        # Housing + brake slide over motor core
            (102, 0.58, -0.26, 0.08),       # Wolfrom gears & RB8016 rollers close-up
            (168, 0.10, -0.24, 0.10),       # Real JointRing-6L & hollow-bore wires
            (169, 0.42, -0.78, 0.22),       # Pelvis spine & rails
            (248, 0.58, -0.56, 0.20),
            (288, 0.02, -0.64, 0.06),       # Real KiCad PCBs
            (336, 0.48, -0.46, 0.24),       # Drilled grommets & internal cables
            (388, -0.40, -0.66, 0.24),      # Handles & BWS D-rings
            (389, 1.06, -0.56, 0.14),       # Thigh full-frame 0.88 m orbit
            (412, 1.12, 0.14, 0.10),
            (436, 1.04, 0.68, 0.14),
            (437, 1.04, -0.54, 0.14),       # Shank full-frame 0.86 m orbit
            (460, 1.10, 0.14, 0.10),
            (484, 1.02, 0.66, 0.14),
            (485, 0.76, -0.28, 0.12),       # Foot + Ankle full orbit
            (512, 0.72, -0.18, 0.04),
            (536, 0.66, 0.34, 0.08),
            (537, 1.92, -2.18, -0.16),      # Stage 12 dynamic full-body sweep
            (612, 1.78, -2.14, -0.22),
            (620, 1.10, -1.28, 0.10),       # Stage 13 crane-in: Pelvis cowl & Hip shrouds
            (642, 1.35, -1.55, -0.28),      # Stage 13 crane-down: Thighs & Knee shrouds
            (668, 1.90, -2.18, -0.16),      # Stage 13 hero pull-back
            (686, 0.62, -0.94, 0.12),       # 14A waist slide
            (704, 0.54, -0.94, 0.12),
            (720, 2.02, -2.30, -0.18),      # 14B tall fit
            (732, 1.96, -2.22, -0.18),
        ]
        for k in range(1, 13):
            fk = 732 + int(round(k * (780 - 732) / 12.0))
            ang = math.radians(-132.0 + k * 30.0)
            z_arc = -0.18 + 0.28 * math.sin(math.pi * (k / 12.0))
            orbit_keys.append((fk, round(2.55 * math.cos(ang), 3), round(0.08 + 2.55 * math.sin(ang), 3), round(z_arc, 3)))

    for f, tx, ty, tz in target_keys:
        cam_target.location = (tx, ty, tz)
        cam_target.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_target, "BEZIER", "location")
    for f, cx, cy, cz in orbit_keys:
        cam_obj.location = (cx, cy, cz)
        cam_obj.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_obj, "BEZIER", "location")

    # Sleek camera-parented HUD placed at z=-0.045 (outside clip_start=0.01, NEVER occluded by macro close-ups!)
    hud_s = 0.125
    bm_hud = bmesh.new()
    _add_box(bm_hud, 0.30 * hud_s, 0.0148 * hud_s, 0.0008 * hud_s)
    hud_bar = _finish_bm(bm_hud, "HUD_Banner_Bar", get_rgba_mat("hud_bg", (0.02, 0.03, 0.06, 0.88), metallic=0.0, rough=0.85, alpha_override=0.88))
    hud_bar.parent = cam_obj
    hud_bar.location = (0.0, -0.090 * hud_s, -0.36 * hud_s)
    studio_col.objects.link(hud_bar)

    hud_txt_mat = get_rgba_mat("hud_text", (0.94, 0.97, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.94, 0.97, 1.0, 1.0), em_strength=1.6)
    for ev_i, ev in enumerate(active_hud):
        ft = bpy.data.curves.new(name=f"HUD_TXT_{ev_i+1:02d}", type="FONT")
        ft.body = ev["text"]; ft.size = 0.0068 * hud_s; ft.align_x = "CENTER"; ft.align_y = "CENTER"
        tobj = bpy.data.objects.new(f"HUD_TXT_{ev_i+1:02d}", ft)
        tobj.data.materials.append(hud_txt_mat)
        tobj.parent = cam_obj; tobj.location = (0.0, -0.090 * hud_s, -0.356 * hud_s)
        studio_col.objects.link(tobj)
        if ev["start"] > 1:
            _key_vis_rec(tobj, True, 1)
            _key_vis_rec(tobj, True, ev["start"] - 1)
        _key_vis_rec(tobj, False, ev["start"])
        if ev["end"] < total_frames:
            _key_vis_rec(tobj, True, ev["end"] + 1)
        _set_interp(tobj, "CONSTANT", "hide_")

    # ------------------------------------------------------------------
    # 6. Save Manifest, .blend, Keyframes & Video Encoding
    # ------------------------------------------------------------------
    manifest = build_step_assembly_manifest(fps=fps, pcb_dir=pcb_dir, mode=mode)
    manifest["real_brep_solids"] = brep_data["solid_count"]
    manifest["drilled_hole_count"] = brep_data.get("drilled_hole_count", 0)
    manifest["cover_count"] = brep_data.get("cover_count", 0)
    manifest["animated_bolts"] = bolt_anim_count
    manifest["animated_nuts"] = nut_anim_count
    manifest_name = "commercial_manifest.json" if is_commercial else "assembly_manifest.json"
    manifest_path = out_dir / manifest_name
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    result: Dict[str, Any] = {
        "mode": mode, "out_dir": str(out_dir), "manifest_path": str(manifest_path),
        "real_brep_solids": brep_data["solid_count"], "drilled_hole_count": brep_data.get("drilled_hole_count", 0),
        "cover_count": brep_data.get("cover_count", 0), "real_kicad_pcbs": pcb_stats,
        "animated_bolts": bolt_anim_count, "animated_nuts": nut_anim_count, "total_frames": total_frames,
    }

    if save_blend:
        blend_name = "gait_robot_commercial_showcase.blend" if is_commercial else "gait_robot_step_assembly.blend"
        blend_path = out_dir / blend_name
        scene.frame_set(958 if is_commercial else 668)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        result["blend_path"] = str(blend_path)

    if render_keyframes:
        kf_dir = out_dir / "keyframes_tmp"
        kf_dir.mkdir(parents=True, exist_ok=True)
        ffmpeg_bin = shutil.which("ffmpeg")
        if is_commercial:
            for fname, frame in (
                ("commercial_qdd_flange_bolts.png", 176),
                ("commercial_macro_waist_rail.png", 958),
                ("commercial_macro_thigh_pin.png", 1082),
                ("commercial_macro_shank_pin.png", 1192),
            ):
                scene.frame_set(frame)
                op = out_dir / fname
                scene.render.filepath = str(op)
                bpy.ops.render.render(write_still=True)
                result[fname] = str(op)
            sheet_frames = [72, 92, 232, 396, 464, 588, 712, 896, 958, 1082, 1192, 1296]
            kp_list = []
            for idx, fr in enumerate(sheet_frames):
                scene.frame_set(fr)
                kp = kf_dir / f"comm_{idx+1:02d}.png"
                scene.render.filepath = str(kp)
                bpy.ops.render.render(write_still=True)
                kp_list.append(kp)
            if ffmpeg_bin and len(kp_list) == 12:
                contact_png = out_dir / "commercial_contact_sheet.png"
                subprocess.run([
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    "-pattern_type", "glob", "-i", str(kf_dir / "comm_*.png"),
                    "-filter_complex", "scale=480:270,tile=3x4:margin=6:padding=6:color=0x0b0f18",
                    str(contact_png),
                ], check=True)
                result["contact_sheet_png"] = str(contact_png)
        else:
            kp_list = []
            for st in STAGES:
                scene.frame_set(int(st["end"]) if st["stage"] < 14 else 720)
                kp = kf_dir / f"stage_{st['stage']:02d}.png"
                scene.render.filepath = str(kp)
                bpy.ops.render.render(write_still=True)
                kp_list.append(kp)

            # ALL 7 dedicated QA close-ups (+ contact sheet = 8 required PNGs!)
            for fname, frame in (
                ("keyframe_stage01_bldc_coils_magnets.png", 48),
                ("keyframe_stage02_qdd_motor_build.png", 102),
                ("keyframe_stage07_grommet_cables.png", 336),
                ("keyframe_stage09_thigh_build.png", 432),
                ("keyframe_stage11_ankle_closeup.png", 536),
                ("keyframe_stage12_module_mate.png", 612),
                ("keyframe_stage13_product_covers.png", 668),
                ("keyframe_stage14_tall_fit.png", 720),
            ):
                scene.frame_set(frame)
                op = out_dir / fname
                scene.render.filepath = str(op)
                bpy.ops.render.render(write_still=True)
                result[fname] = str(op)

            if ffmpeg_bin and len(kp_list) == 14:
                contact_png = out_dir / "assembly_stages_contact_sheet.png"
                subprocess.run([
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    "-pattern_type", "glob", "-i", str(kf_dir / "stage_*.png"),
                    "-filter_complex", "scale=480:270,tile=2x7:margin=6:padding=6:color=0x0b0f18",
                    str(contact_png),
                ], check=True)
                result["contact_sheet_png"] = str(contact_png)
        shutil.rmtree(kf_dir, ignore_errors=True)

    if render_video:
        frames_dir = out_dir / "frames_tmp"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.resolution_x = min(int(res_x), 960)
        scene.render.resolution_y = min(int(res_y), 540)
        for f in range(1, total_frames + 1):
            scene.frame_set(f)
            scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            mp4_name = "gait_robot_commercial_showcase.mp4" if is_commercial else "gait_robot_step_assembly.mp4"
            gif_name = "gait_robot_commercial_showcase.gif" if is_commercial else "gait_robot_step_assembly.gif"
            crf_val = "22" if is_commercial else "23"
            mp4_path = out_dir / mp4_name
            gif_path = out_dir / gif_name
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)), "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-crf", crf_val, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(mp4_path),
            ], check=True)
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)), "-i", str(frames_dir / "frame_%04d.png"),
                "-vf", "fps=8,scale=480:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96[p];[s1][p]paletteuse=dither=bayer",
                str(gif_path),
            ], check=True)
            result["mp4_path"] = str(mp4_path)
            result["gif_path"] = str(gif_path)
        shutil.rmtree(frames_dir, ignore_errors=True)

    return result


def _parse_args(argv: List[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description="Modular real-CAD/KiCad/ID-cover Blender 5.3.1 animator (standard or commercial mode).")
    p.add_argument("--mode", choices=("standard", "commercial"), default="standard")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--out", default="")
    p.add_argument("--export-brep-cache", default="")
    p.add_argument("--brep-dir", default="")
    p.add_argument("--pcb-dir", default="")
    p.add_argument("--brep-cache", default="")
    p.add_argument("--out-dir", default="./samples/blender-step-assembly")
    p.add_argument("--save-blend", action="store_true")
    p.add_argument("--render-keyframes", action="store_true")
    p.add_argument("--render-video", action="store_true")
    p.add_argument("--fps", type=int, default=DEFAULT_FPS)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--samples", type=int, default=14)
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args(sys.argv[1:])
    pcb_dir = pathlib.Path(args.pcb_dir) if args.pcb_dir else _default_pcb_dir()
    brep_dir = pathlib.Path(args.brep_dir) if args.brep_dir else _default_brep_dir()
    if args.export_brep_cache:
        print(json.dumps(export_real_exo_brep_cache(brep_dir, pathlib.Path(args.export_brep_cache)), indent=2))
        return
    if args.dry_run:
        m = build_step_assembly_manifest(fps=args.fps, pcb_dir=pcb_dir, mode=args.mode)
        if args.out:
            op = pathlib.Path(args.out)
            op.parent.mkdir(parents=True, exist_ok=True)
            op.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Wrote assembly manifest to {op}")
        else:
            print(json.dumps(m["totals"], indent=2))
        return
    if not args.brep_cache:
        raise SystemExit("Provide --brep-cache <path> (generated with --export-brep-cache).")
    res = generate_assembly_in_blender(
        brep_cache_path=pathlib.Path(args.brep_cache), pcb_dir=pcb_dir, out_dir=pathlib.Path(args.out_dir),
        fps=args.fps, save_blend=args.save_blend, render_keyframes=args.render_keyframes,
        render_video=args.render_video, res_x=args.res_x, res_y=args.res_y, samples=args.samples,
        mode=args.mode,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
