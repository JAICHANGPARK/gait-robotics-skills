#!/usr/bin/env python3
"""Multi-robot commercial 3D assembly showcase animator for Blender 5.3.1.

Supports the two remaining flagship sample robots (complementing EXO-12DOF in
``blender_step_by_step_assembly_animator.py``):
  * ``gaitlite_w1``     — GaitLite-W1 (2.1 kg daily hip assist, 241 real B-Rep solids,
                          2 real KiCad 10 PCBs, 30.0 s / 720 frames @ 24 fps)
  * ``titanstride_h48`` — TitanStride-H48 (110 kg heavy 48V SCI, 141 real B-Rep solids,
                          3 real KiCad 10 PCBs, 50.0 s / 1,200 frames @ 24 fps,
                          open-air O126 28:1 QDD hero build, stationary bolted IP68 fan
                          frames with separate spinning 7-blade circular impellers)

Pure Python 3 stdlib at module top level. ``build123d``, ``bpy``, ``bmesh``, and
``mathutils`` are imported lazily inside functions only. Never calls
``read_factory_settings()``.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import runpy
import shutil
import subprocess
import sys
import types
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_FPS = 24
TOTAL_FRAMES = 720

ROBOT_ALIASES: Dict[str, str] = {
    "light": "gaitlite_w1",
    "heavy": "titanstride_h48",
}

ROBOT_PROFILES: Dict[str, Dict[str, Any]] = {
    "gaitlite_w1": {
        "tier": "light",
        "display_name": "LIGHT (GaitLite-W1) — 2.1 kg Daily Hip Assist",
        "cad_script": "samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.py",
        "pcb_dir": "samples/gaitlite-w1-daily-wearable/pcb_driver",
        "default_out_dir": "samples/gaitlite-w1-daily-wearable/sim",
        "mp4_name": "gaitlite_w1_commercial_assembly.mp4",
        "gif_name": "gaitlite_w1_commercial_assembly.gif",
        "sheet_name": "gaitlite_w1_assembly_contact_sheet.png",
        "manifest_name": "gaitlite_w1_assembly_manifest.json",
        "total_frames": 960,
        "floor_z_m": -0.340,
        "ring_center": [0.0, 0.0],
        "ring_radii": [0.40, 0.26],
        "orbit_center": [0.0, 0.0, -0.11],
        "orbit_radius": 1.18,
        "orbit_z_base": 0.14,
        "orbit_z_arc": 0.20,
        "stages": [
            {"stage": 1, "name": "12N14P Hip BLDC: Stator, 12 Copper Coils & 14 N52SH Magnets", "start": 1, "end": 96},
            {"stage": 2, "name": "Hip QDD Planetary Stage, Domed Cover & M3 Fasteners", "start": 97, "end": 168},
            {"stage": 3, "name": "Spine Arch, TMP117 Probe & KiCad GaitLite-4L Mainboard", "start": 169, "end": 268},
            {"stage": 4, "name": "21.6V 6S1P 21700 Cells, Nickel Busbars, BMS-6S PCB & Pack", "start": 269, "end": 380},
            {"stage": 5, "name": "XT30/BMS Cable Harness, PC-ABS Clamshell & Battery Dock", "start": 381, "end": 480},
            {"stage": 6, "name": "Waist Wings, AP Sliders, Front HMI Pod & Quick-Release Belt", "start": 481, "end": 564},
            {"stage": 7, "name": "Hip QDD 3-Phase/Encoder Harnesses, Thigh Sliders & Paddles", "start": 565, "end": 664},
            {"stage": 8, "name": "MACRO 1: Bilateral Waist Width (+36 mm) & AP Fit Slider", "start": 665, "end": 756},
            {"stage": 9, "name": "MACRO 2: Thigh Telescoping Collar & Slider (+35 mm)", "start": 757, "end": 844},
            {"stage": 10, "name": "GaitLite-W1 (2.1 kg Daily Hip Assist) — 360° Hero Orbit", "start": 845, "end": 960},
        ],
        "hud_events": [
            {"start": 1, "end": 96, "text": "LIGHT · 01 / 10  12N14P Hip BLDC: Stator, 12 Coils & 14 N52SH Magnets"},
            {"start": 97, "end": 168, "text": "LIGHT · 02 / 10  Hip QDD Planetary Stage, Domed Cover & M3 Fasteners"},
            {"start": 169, "end": 268, "text": "LIGHT · 03 / 10  Spine Arch, TMP117 Probe & KiCad GaitLite-4L Mainboard"},
            {"start": 269, "end": 380, "text": "LIGHT · 04 / 10  21.6V 6S1P 21700 Cells, Nickel Busbars, BMS-6S PCB & Pack"},
            {"start": 381, "end": 480, "text": "LIGHT · 05 / 10  XT30/BMS Cable Harness, PC-ABS Clamshell & Battery Dock"},
            {"start": 481, "end": 564, "text": "LIGHT · 06 / 10  Waist Wings, AP Sliders, Front HMI Pod & Quick-Release Belt"},
            {"start": 565, "end": 664, "text": "LIGHT · 07 / 10  Hip QDD 3-Phase/Encoder Harnesses, Thigh Sliders & Paddles"},
            {"start": 665, "end": 756, "text": "LIGHT · MACRO 1  Bilateral Waist Width (+36 mm) & AP Fit Slider"},
            {"start": 757, "end": 844, "text": "LIGHT · MACRO 2  Thigh Telescoping Collar & Slider (+35 mm)"},
            {"start": 845, "end": 960, "text": "LIGHT (GaitLite-W1)  2.1 kg Daily Hip Assist — Complete"},
        ],
        "pcbs": {
            "mainboard_4l": {
                "file": "gaitlite_4l_mainboard.kicad_pcb",
                "label": "REAL_PCB_GaitLite_4L_Mainboard",
                "stage": 3,
                "rig_group": "root",
                "center_m": [0.0, -0.0778, 0.026],
                "euler_deg": [90.0, 0.0, 0.0],
                "screw_dir": [0.0, -1.0, 0.0],
                "thickness_mm": 1.6,
                "standoff_len_m": 0.0,
            },
            "bms_6s_4l": {
                "file": "gaitlite_bms_6s_4l.kicad_pcb",
                "label": "REAL_PCB_GaitLite_BMS_6S_4L",
                "stage": 4,
                "rig_group": "root",
                "center_m": [0.0, -0.1195, 0.026],
                "euler_deg": [90.0, 0.0, 0.0],
                "screw_dir": [0.0, -1.0, 0.0],
                "thickness_mm": 1.6,
                "standoff_len_m": 0.0,
            },
        },
        "skip_prefixes": (
            "LW_103_",
            "LW_108C_GaitLite_BMS_6S_4L_PCB",
            "FST_LW_PCB_",
        ),
        "sheet_frames": [68, 152, 246, 332, 444, 540, 610, 718, 920],
    },
    "titanstride_h48": {
        "tier": "heavy",
        "display_name": "HEAVY (TitanStride-H48) — 110 kg Heavy 48V SCI",
        "cad_script": "samples/heavy-48v-gait-assist/cad/build_titanstride_h48_cad.py",
        "pcb_dir": "samples/heavy-48v-gait-assist/pcb_eda",
        "default_out_dir": "samples/heavy-48v-gait-assist/sim",
        "mp4_name": "titanstride_h48_commercial_assembly.mp4",
        "gif_name": "titanstride_h48_commercial_assembly.gif",
        "sheet_name": "titanstride_h48_assembly_contact_sheet.png",
        "manifest_name": "titanstride_h48_assembly_manifest.json",
        "total_frames": 1320,
        "floor_z_m": 0.000,
        "ring_center": [-0.08, 0.0],
        "ring_radii": [0.68, 0.46],
        "orbit_center": [-0.08, 0.0, 0.72],
        "orbit_radius": 2.95,
        "orbit_z_base": 1.05,
        "orbit_z_arc": 0.34,
        "stages": [
            {"stage": 1, "name": "Heavy O126 BLDC: 18-Tooth Stator, 216 Copper Turns & 20 Magnets", "start": 1, "end": 128},
            {"stage": 2, "name": "28:1 Wolfrom Gears, 16 RB8016 Rollers, Finned Housing & Joint-6L PCB", "start": 129, "end": 236},
            {"stage": 3, "name": "Telescoping Pelvis Beam, TR12 Lead-Screw, Spine Rails & LSO", "start": 237, "end": 328},
            {"stage": 4, "name": "48V 15S4P 32700 Pack, Standoffs & Real KiCad Hub-8L + BMS-4L PCBs", "start": 329, "end": 436},
            {"stage": 5, "name": "200W Heatsink, Stationary IP68 Fan Frames & 7-Blade Impellers", "start": 437, "end": 544},
            {"stage": 6, "name": "Bilateral Hip Columns, Gusseted C-Arms & Heavy O126 Hip QDDs", "start": 545, "end": 636},
            {"stage": 7, "name": "2-Piece Telescoping Thigh Spars, 17-4PH Pins & KAFO Shells", "start": 637, "end": 728},
            {"stage": 8, "name": "O126 Knee QDDs, 2-Piece Telescoping Shank Spars & AFO Shells", "start": 729, "end": 820},
            {"stage": 9, "name": "O104 Ankle QDDs, RB6013 CRB, Footplates & 48V/CAN Harnesses", "start": 821, "end": 904},
            {"stage": 10, "name": "MACRO 1: 200W Regen Bay — Stationary Fan Frames & Spinning Impellers", "start": 905, "end": 1004},
            {"stage": 11, "name": "MACRO 2: Waist Width Adjuster — External Dial & Sync TR12 Lead-Screw", "start": 1005, "end": 1092},
            {"stage": 12, "name": "MACRO 3: Thigh Telescoping Spar — 17-4PH Detent Pin Release (+45 mm)", "start": 1093, "end": 1176},
            {"stage": 13, "name": "MACRO 4: Shank Telescoping Spar — 17-4PH Detent Pin Release (+45 mm)", "start": 1177, "end": 1248},
            {"stage": 14, "name": "TitanStride-H48 (110 kg Heavy 48V SCI) — 3-Axis Adjustable Complete", "start": 1249, "end": 1320},
        ],
        "hud_events": [
            {"start": 1, "end": 128, "text": "HEAVY · 01 / 14  O126 BLDC: 18-Tooth Stator, 216 Copper Turns & 20 Magnets"},
            {"start": 129, "end": 236, "text": "HEAVY · 02 / 14  28:1 Wolfrom Gears, 16 RB8016 Rollers & Joint-6L PCB"},
            {"start": 237, "end": 328, "text": "HEAVY · 03 / 14  Telescoping Pelvis Beam, TR12 Screw, Spine & LSO"},
            {"start": 329, "end": 436, "text": "HEAVY · 04 / 14  48V 15S4P Pack, Standoffs & KiCad Hub-8L + BMS-4L PCBs"},
            {"start": 437, "end": 544, "text": "HEAVY · 05 / 14  200W Heatsink, Stationary IP68 Fan Frames & Impellers"},
            {"start": 545, "end": 636, "text": "HEAVY · 06 / 14  Hip Columns, Gusseted C-Arms & Heavy O126 Hip QDDs"},
            {"start": 637, "end": 728, "text": "HEAVY · 07 / 14  2-Piece Telescoping Thigh Spars, 17-4PH Pins & KAFO"},
            {"start": 729, "end": 820, "text": "HEAVY · 08 / 14  O126 Knee QDDs, Telescoping Shank Spars & AFO Shells"},
            {"start": 821, "end": 904, "text": "HEAVY · 09 / 14  O104 Ankle QDDs, RB6013 CRB, Footplates & Harnesses"},
            {"start": 905, "end": 1004, "text": "HEAVY · MACRO 1  200W Regen Bay: Stationary Frames & Spinning Impellers"},
            {"start": 1005, "end": 1092, "text": "HEAVY · MACRO 2  Waist Width Adjuster: External Dial & TR12 Screw (+60 mm)"},
            {"start": 1093, "end": 1176, "text": "HEAVY · MACRO 3  Thigh Telescoping Spar: 17-4PH Pin Release (+45 mm)"},
            {"start": 1177, "end": 1248, "text": "HEAVY · MACRO 4  Shank Telescoping Spar: 17-4PH Pin Release (+45 mm)"},
            {"start": 1249, "end": 1320, "text": "HEAVY (TitanStride-H48)  110 kg Heavy 48V SCI — Complete"},
        ],
        "pcbs": {
            "hub_8l": {
                "file": "titanstride_h48_hub_8l.kicad_pcb",
                "label": "REAL_PCB_TS_Hub_8L",
                "stage": 4,
                "rig_group": "root",
                "center_m": [-0.356, 0.0, 1.228],
                "euler_deg": [90.0, 0.0, -90.0],
                "screw_dir": [-1.0, 0.0, 0.0],
                "thickness_mm": 2.2,
                "standoff_len_m": 0.019,
            },
            "bms_4l": {
                "file": "titanstride_h48_bms_4l.kicad_pcb",
                "label": "REAL_PCB_TS_BMS_4L",
                "stage": 4,
                "rig_group": "root",
                "center_m": [-0.356, -0.0003, 1.1045],
                "euler_deg": [90.0, 0.0, -90.0],
                "screw_dir": [-1.0, 0.0, 0.0],
                "thickness_mm": 1.6,
                "standoff_len_m": 0.019,
            },
            "joint_6l": {
                "file": "titanstride_h48_joint_6l.kicad_pcb",
                "label": "REAL_PCB_TS_Joint_6L",
                "stage": 2,
                "rig_group": "hero_qdd",
                "center_m": [0.0, 0.2508, 0.920],
                "euler_deg": [90.0, 0.0, 0.0],
                "screw_dir": [0.0, -1.0, 0.0],
                "thickness_mm": 1.6,
                "standoff_len_m": 0.0,
            },
        },
        "skip_prefixes": (),
        "sheet_frames": [86, 228, 318, 422, 492, 956, 1054, 1136, 1214],
    },
}

TITANSTRIDE_MAT_RGBA: Dict[str, Tuple[float, float, float, float]] = {
    "Al7075-T6": (0.76, 0.80, 0.85, 1.0),
    "Al7075-T6_LoadPlate": (0.64, 0.69, 0.75, 1.0),
    "Al6061-T6_Anod": (0.14, 0.17, 0.22, 1.0),
    "Al7075+PMSM_28to1": (0.24, 0.28, 0.34, 1.0),
    "Al7075+PMSM_24to1": (0.26, 0.30, 0.36, 1.0),
    "Steel_4140": (0.58, 0.62, 0.68, 1.0),
    "Steel_17_4PH_Pin": (0.86, 0.16, 0.14, 1.0),
    "Brass_CuZn39Pb3": (0.86, 0.68, 0.24, 1.0),
    "Steel_52100_CRB": (0.70, 0.74, 0.79, 1.0),
    "Steel_12.9_Geomet": (0.16, 0.18, 0.21, 1.0),
    "Steel_Hardened_m6": (0.68, 0.72, 0.76, 1.0),
    "A4-80_SS": (0.84, 0.86, 0.90, 1.0),
    "PA12-CF": (0.10, 0.12, 0.15, 1.0),
    "PA12-CF_Fan_IP68": (0.055, 0.070, 0.095, 1.0),
    "PA12-CF_Amber": (0.94, 0.56, 0.08, 1.0),
    "PA12-CF_Yellow": (0.96, 0.78, 0.06, 1.0),
    "PA12_Red": (0.88, 0.12, 0.12, 1.0),
    "TPU_Soft_ISO10993": (0.06, 0.52, 0.64, 1.0),
    "LiFePO4_Pack": (0.09, 0.12, 0.16, 1.0),
}


def _repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[3]


def _load_kicad_parser():
    script_dir = str(pathlib.Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import blender_step_by_step_assembly_animator as base_anim  # type: ignore

    return base_anim.parse_kicad_pcb


def _classify_gaitlite_part(label: str) -> Tuple[int, str, str, str, int]:
    lb = label
    rig_group = "root"
    if lb.endswith("_L") or "_L_" in lb:
        if any(k in lb for k in ("LW_111", "LW_112", "LW_113", "LW_115", "LW_116")):
            rig_group = "waist_L"
        elif any(k in lb for k in ("LW_306", "LW_307", "LW_308", "LW_309", "LW_310", "LW_311", "LW_312", "LW_313", "FST_LW_Paddle")):
            rig_group = "thigh_L"
    elif lb.endswith("_R") or "_R_" in lb:
        if any(k in lb for k in ("LW_111", "LW_112", "LW_113", "LW_115", "LW_116", "LW_107B", "LW_107C")):
            rig_group = "waist_R"
        elif any(k in lb for k in ("LW_306", "LW_307", "LW_308", "LW_309", "LW_310", "LW_311", "LW_312", "LW_313", "FST_LW_Paddle")):
            rig_group = "thigh_R"

    if lb.startswith("LW_202_"):
        return 1, "part", "X_POS", rig_group, 2
    if lb.startswith("LW_203_"):
        m = re.search(r"(\d+)$", lb)
        idx = int(m.group(1)) if m else 1
        return 1, "part", "X_POS", rig_group, 8 + idx
    if lb.startswith(("LW_204B_", "LW_204_")):
        m = re.search(r"(\d+)$", lb)
        idx = int(m.group(1)) if m else 1
        return 1, "part", "X_POS", rig_group, 24 + (idx % 14)
    if lb.startswith(("LW_204C_", "LW_204D_")):
        return 1, "part", "X_NEG", rig_group, 34
    if lb.startswith(("LW_201_", "LW_201B_")):
        return 1, "part", "X_NEG", rig_group, 40
    if lb.startswith(("LW_205", "LW_206", "LW_207", "LW_208", "LW_209", "LW_210", "FST_LW_QDD", "FST_LW_Cap")):
        role = "bolt" if lb.startswith("FST_") else "part"
        return 2, role, "X_POS", rig_group, (34 if role == "bolt" else 14)
    if lb.startswith(("LW_101", "LW_102")):
        return 3, "part", "Y_NEG", rig_group, (6 if "LW_101B" in lb else 1)
    if lb == "LW_108B_XT30_PassThrough":
        return 4, "part", "Y_NEG", rig_group, 2
    if lb.startswith("LW_108"):
        return 4, "part", "Y_NEG", rig_group, 34
    if lb.startswith(("LW_107B_", "LW_107C_")):
        return 6, "part", "Z_POS", "waist_R", 20
    if lb.startswith(("LW_104", "LW_105", "LW_106", "LW_107", "LW_109", "LW_110", "FST_LW_Shell")):
        role = "bolt" if lb.startswith("FST_") else "part"
        ord_i = 28 if role == "bolt" else (18 if "LW_107" in lb else (14 if lb.startswith(("LW_105", "LW_106", "LW_109", "LW_110")) else 4))
        return 5, role, "Y_NEG", rig_group, ord_i
    if lb.startswith(("LW_111", "LW_112", "LW_113", "LW_114", "LW_115", "LW_116", "FST_LW_Wing", "FST_LW_Belt")):
        role = "bolt" if lb.startswith("FST_") else "part"
        return 6, role, "Y_NEG", rig_group, (32 if role == "bolt" else (24 if "114" in lb or "113" in lb else 10))
    if lb.startswith(("LW_3", "FST_LW_Arm", "FST_LW_Collar", "FST_LW_Paddle", "FST_LW_Yoke")):
        role = "bolt" if lb.startswith("FST_") else "part"
        return 7, role, "Z_NEG", rig_group, (34 if role == "bolt" else (22 if "308" in lb or "311" in lb or "312" in lb else 10))
    return 3, "part", "Y_NEG", rig_group, 10


def _classify_titanstride_part(label: str) -> Tuple[int, str, str, str, int]:
    """Return (stage, role, axis_hint, rig_group, sub_order) for TitanStride-H48 solids."""
    lb = label
    m_idx = re.search(r"(\d+)$", lb)
    idx = int(m_idx.group(1)) if m_idx else 0

    # Stage 02: Solo Hero Left Hip QDD (staged in RIG_TS_Hero_QDD)
    if lb == "TS_201_Hip_QDD_O126_L":
        return 2, "part", "Y_NEG", "hero_qdd", 16
    if lb == "TS_201B_Hip_CRB_RB8016_L":
        return 2, "part", "Y_POS", "hero_qdd", 20
    if lb == "TS_201_HipCarrier_L":
        return 2, "part", "Y_POS", "hero_qdd", 24
    if lb.startswith("FST_Hip_L_Dowel_m6_"):
        return 2, "dowel", "Y_POS", "hero_qdd", 26
    if lb.startswith("FST_Hip_L_M6_Geomet_"):
        return 2, "bolt", "Y_POS", "hero_qdd", 28 + max(0, idx - 1)
    if lb == "TS_204B_Hip_GuardBracket_L":
        return 2, "part", "Z_POS", "hero_qdd", 38
    if lb == "TS_204_Hip_PinchGuard_ISO13854_L":
        return 2, "part", "Z_POS", "hero_qdd", 40
    if lb.startswith("FST_HipGrd_M4_L_"):
        return 2, "bolt", "Z_POS", "hero_qdd", 42 + (idx % 3)

    # Stage 03: Telescoping Pelvis Beam, TR12 Lead-Screw, Dial, Spine Rails & LSO
    if lb == "TS_101_Pelvis_CrossBeam":
        return 3, "part", "Z_POS", "root", 0
    if lb == "TS_101D_Waist_BevelGearbox":
        return 3, "part", "Z_POS", "root", 2
    if lb == "TS_101C_Waist_SyncLeadScrew_TR12":
        return 3, "part", "Y_POS", "root", 4
    if lb == "TS_101E_Waist_BrassNut_L":
        return 3, "part", "Y_POS", "waist_L", 6
    if lb == "TS_101E_Waist_BrassNut_R":
        return 3, "part", "Y_NEG", "waist_R", 6
    if lb.startswith("FST_WaistNut_M4_L_"):
        return 3, "bolt", "Y_POS", "waist_L", 7
    if lb.startswith("FST_WaistNut_M4_R_"):
        return 3, "bolt", "Y_NEG", "waist_R", 7
    if lb == "TS_101B_Pelvis_TelescopeWing_L":
        return 3, "part", "Y_POS", "waist_L", 8
    if lb == "TS_101B_Pelvis_TelescopeWing_R":
        return 3, "part", "Y_NEG", "waist_R", 8
    if lb == "TS_101F_Waist_External_DialKnob":
        return 3, "part", "Z_POS", "root", 11
    if lb.startswith("TS_101G_Waist_LockKnob_"):
        return 3, "part", "Z_POS", "root", 13
    if lb == "TS_104_SpineRail_L":
        return 3, "part", "Z_POS", "root", 15
    if lb == "TS_104_SpineRail_R":
        return 3, "part", "Z_POS", "root", 17
    if lb == "TS_104C_Spine_CrossBrace":
        return 3, "part", "X_NEG", "root", 20
    if lb == "TS_104B_Top_Bridge":
        return 3, "part", "Z_POS", "root", 23
    if lb == "TS_110C_LSO_QuickDock_Plate":
        return 3, "part", "X_POS", "root", 27
    if lb == "TS_110_LSO_Pelvic_Shell_PA12CF":
        return 3, "part", "X_POS", "root", 33
    if lb == "TS_110B_LSO_SoftLiner_12mm_L":
        return 3, "part", "X_POS", "root", 38
    if lb == "TS_110B_LSO_SoftLiner_12mm_R":
        return 3, "part", "X_POS", "root", 40

    # Stage 04: Battery Cradle, 15S4P Pack & Rear Electronics Bay (Hub-8L/BMS-4L mount at sub_order 16..34)
    if lb == "TS_105B_Battery_Cradle_Shelf":
        return 4, "part", "X_NEG", "root", 0
    if lb == "TS_105_Battery_15S4P_32700":
        return 4, "part", "Z_POS", "root", 8
    if lb == "TS_106_Rear_Hub_Electronics_Bay":
        return 4, "part", "X_NEG", "root", 38
    if lb.startswith("TS_106B_Electronics_SubFrame_"):
        return 4, "part", "X_NEG", "root", 35

    # Stage 05: 200W Heatsink, Stationary IP68 Fan Frames, Shroud, Handlebar & E-Stop
    if lb == "TS_107_Regen_Dump_Heatsink_200W":
        return 5, "part", "X_NEG", "root", 0
    if lb == "TS_107C_IP68_CoolingFan_L":
        return 5, "part", "X_NEG", "root", 10
    if lb == "TS_107C_IP68_CoolingFan_R":
        return 5, "part", "X_NEG", "root", 12
    if lb == "TS_107B_Heatsink_TouchSafe_Shroud_PA12CF":
        return 5, "part", "X_NEG", "root", 30
    if lb == "TS_108_HandlePost_L":
        return 5, "part", "Z_POS", "root", 34
    if lb == "TS_108_HandlePost_R":
        return 5, "part", "Z_POS", "root", 35
    if lb == "TS_108B_Operator_HandleBar":
        return 5, "part", "Z_POS", "root", 38
    if lb == "TS_109_EStop_Guard_O56":
        return 5, "part", "Z_POS", "root", 41
    if lb == "TS_109B_EStop_Mushroom_O40":
        return 5, "part", "Z_POS", "root", 43

    # Stage 06: Bilateral Hip Columns, Gusseted C-Arms & Right Hip QDD (+ Left Hero QDD returns via rig!)
    if lb == "TS_102_HipColumn_L":
        return 6, "part", "Y_POS", "waist_L", 0
    if lb == "TS_102_HipColumn_R":
        return 6, "part", "Y_NEG", "waist_R", 2
    if lb == "TS_103_HipBridge_L":
        return 6, "part", "Y_POS", "waist_L", 8
    if lb == "TS_103_HipBridge_R":
        return 6, "part", "Y_NEG", "waist_R", 10
    if lb == "TS_201_Hip_QDD_O126_R":
        return 6, "part", "Y_NEG", "waist_R", 16
    if lb == "TS_201B_Hip_CRB_RB8016_R":
        return 6, "part", "Y_NEG", "waist_R", 20
    if lb == "TS_201_HipCarrier_R":
        return 6, "part", "Y_NEG", "waist_R", 24
    if lb.startswith("FST_Hip_R_Dowel_m6_"):
        return 6, "dowel", "Y_NEG", "waist_R", 26
    if lb.startswith("FST_Hip_R_M6_Geomet_"):
        return 6, "bolt", "Y_NEG", "waist_R", 28 + max(0, idx - 1)
    if lb == "TS_204B_Hip_GuardBracket_R":
        return 6, "part", "Z_POS", "waist_R", 38
    if lb == "TS_204_Hip_PinchGuard_ISO13854_R":
        return 6, "part", "Z_POS", "waist_R", 40
    if lb.startswith("FST_HipGrd_M4_R_"):
        return 6, "bolt", "Z_POS", "waist_R", 42 + (idx % 3)
    if lb.startswith("FST_PelvisHip_M6_L_"):
        return 6, "bolt", "Y_POS", "waist_L", 4 + (idx % 4)
    if lb.startswith("FST_PelvisHip_M6_R_"):
        return 6, "bolt", "Y_NEG", "waist_R", 4 + (idx % 4)
    if lb == "TS_206_Hip_HardStop_L":
        return 6, "part", "Z_POS", "waist_L", 39
    if lb == "TS_206_Hip_HardStop_R":
        return 6, "part", "Z_POS", "waist_R", 39

    # Stage 07: 2-Piece Telescoping Thigh Spars, 17-4PH Detent Pins & KAFO Shells
    if lb == "TS_301A_Thigh_UpperSleeve_L":
        return 7, "part", "Y_POS", "waist_L", 2
    if lb == "TS_301A_Thigh_UpperSleeve_R":
        return 7, "part", "Y_NEG", "waist_R", 4
    if lb == "TS_301B_Thigh_LowerSlideSpar_L":
        return 7, "part", "Z_NEG", "thigh_ext_L", 10
    if lb == "TS_301B_Thigh_LowerSlideSpar_R":
        return 7, "part", "Z_NEG", "thigh_ext_R", 12
    if lb == "TS_301C_Thigh_ClampCollar_L":
        return 7, "part", "Y_POS", "waist_L", 15
    if lb == "TS_301C_Thigh_ClampCollar_R":
        return 7, "part", "Y_NEG", "waist_R", 16
    if lb == "TS_301D_Thigh_DetentPin_174PH_L":
        return 7, "pin", "Y_POS", "waist_L", 18
    if lb == "TS_301D_Thigh_DetentPin_174PH_R":
        return 7, "pin", "Y_NEG", "waist_R", 19
    if lb.startswith("FST_ThighClamp_M6_L_"):
        return 7, "bolt", "Y_POS", "waist_L", 17 + (idx % 2)
    if lb.startswith("FST_ThighClamp_M6_R_"):
        return 7, "bolt", "Y_NEG", "waist_R", 17 + (idx % 2)
    if lb.startswith("FST_HipOut_L_Dowel_"):
        return 7, "dowel", "Y_POS", "waist_L", 6
    if lb.startswith("FST_HipOut_R_Dowel_"):
        return 7, "dowel", "Y_NEG", "waist_R", 6
    if lb.startswith("FST_HipOut_L_M6_"):
        return 7, "bolt", "Y_POS", "waist_L", 8 + (idx % 6)
    if lb.startswith("FST_HipOut_R_M6_"):
        return 7, "bolt", "Y_NEG", "waist_R", 8 + (idx % 6)
    if lb == "TS_302C_Thigh_ICR_DockRail_L":
        return 7, "part", "Y_NEG", "waist_L", 21
    if lb == "TS_302C_Thigh_ICR_DockRail_R":
        return 7, "part", "Y_POS", "waist_R", 22
    if lb == "TS_302_Thigh_KAFO_Shell_L":
        return 7, "part", "X_POS", "waist_L", 25
    if lb == "TS_302_Thigh_KAFO_Shell_R":
        return 7, "part", "X_POS", "waist_R", 27
    if lb == "TS_302B_Thigh_SoftLiner_12mm_L":
        return 7, "part", "X_POS", "waist_L", 31
    if lb == "TS_302B_Thigh_SoftLiner_12mm_R":
        return 7, "part", "X_POS", "waist_R", 33
    if lb.startswith("FST_ThighDock_OuterM5_L_"):
        return 7, "bolt", "Y_POS", "waist_L", 36 + (idx % 4)
    if lb.startswith("FST_ThighDock_OuterM5_R_"):
        return 7, "bolt", "Y_NEG", "waist_R", 38 + (idx % 4)

    # Stage 08: O126 Knee QDDs, RB8016 CRB, 2-Piece Telescoping Shank Spars & AFO Shells
    if lb == "TS_202_Knee_QDD_O126_L":
        return 8, "part", "Y_NEG", "thigh_ext_L", 0
    if lb == "TS_202_Knee_QDD_O126_R":
        return 8, "part", "Y_POS", "thigh_ext_R", 2
    if lb == "TS_202B_Knee_CRB_RB8016_L":
        return 8, "part", "Y_NEG", "thigh_ext_L", 6
    if lb == "TS_202B_Knee_CRB_RB8016_R":
        return 8, "part", "Y_POS", "thigh_ext_R", 7
    if lb == "TS_202_KneeCarrier_L":
        return 8, "part", "Y_NEG", "thigh_ext_L", 10
    if lb == "TS_202_KneeCarrier_R":
        return 8, "part", "Y_POS", "thigh_ext_R", 11
    if lb.startswith("FST_Knee_L_Dowel_m6_"):
        return 8, "dowel", "Y_NEG", "thigh_ext_L", 12
    if lb.startswith("FST_Knee_R_Dowel_m6_"):
        return 8, "dowel", "Y_POS", "thigh_ext_R", 12
    if lb.startswith("FST_Knee_L_M6_Geomet_"):
        return 8, "bolt", "Y_NEG", "thigh_ext_L", 14 + (idx % 7)
    if lb.startswith("FST_Knee_R_M6_Geomet_"):
        return 8, "bolt", "Y_POS", "thigh_ext_R", 14 + (idx % 7)
    if lb.startswith(("TS_205B_Knee_GuardBracket_",)):
        return 8, "part", "Z_POS", ("thigh_ext_L" if "_L" in lb else "thigh_ext_R"), 22
    if lb.startswith(("TS_205_Knee_PinchGuard_",)):
        return 8, "part", "Z_POS", ("thigh_ext_L" if "_L" in lb else "thigh_ext_R"), 24
    if lb.startswith("FST_KneeGrd_M4_"):
        return 8, "bolt", "Z_POS", ("thigh_ext_L" if "_L_" in lb else "thigh_ext_R"), 25 + (idx % 2)
    if lb.startswith("FST_KneeOut_L_Dowel_"):
        return 8, "dowel", "Y_POS", "thigh_ext_L", 12
    if lb.startswith("FST_KneeOut_R_Dowel_"):
        return 8, "dowel", "Y_NEG", "thigh_ext_R", 12
    if lb.startswith("FST_KneeOut_L_M6_"):
        return 8, "bolt", "Y_POS", "thigh_ext_L", 14 + (idx % 7)
    if lb.startswith("FST_KneeOut_R_M6_"):
        return 8, "bolt", "Y_NEG", "thigh_ext_R", 14 + (idx % 7)
    if lb == "TS_401A_Shank_UpperSleeve_L":
        return 8, "part", "Y_NEG", "thigh_ext_L", 26
    if lb == "TS_401A_Shank_UpperSleeve_R":
        return 8, "part", "Y_POS", "thigh_ext_R", 27
    if lb == "TS_401B_Shank_LowerSlideSpar_L":
        return 8, "part", "Z_NEG", "shank_ext_L", 29
    if lb == "TS_401B_Shank_LowerSlideSpar_R":
        return 8, "part", "Z_NEG", "shank_ext_R", 30
    if lb == "TS_401C_Shank_ClampCollar_L":
        return 8, "part", "Y_POS", "thigh_ext_L", 31
    if lb == "TS_401C_Shank_ClampCollar_R":
        return 8, "part", "Y_NEG", "thigh_ext_R", 31
    if lb == "TS_401D_Shank_DetentPin_174PH_L":
        return 8, "pin", "Y_POS", "thigh_ext_L", 32
    if lb == "TS_401D_Shank_DetentPin_174PH_R":
        return 8, "pin", "Y_NEG", "thigh_ext_R", 32
    if lb == "TS_207_Knee_HardStop_L":
        return 8, "part", "Z_POS", "thigh_ext_L", 23
    if lb == "TS_207_Knee_HardStop_R":
        return 8, "part", "Z_POS", "thigh_ext_R", 23
    if lb.startswith("FST_ShankClamp_M6_L_"):
        return 8, "bolt", "Y_POS", "thigh_ext_L", 31 + (idx % 2)
    if lb.startswith("FST_ShankClamp_M6_R_"):
        return 8, "bolt", "Y_NEG", "thigh_ext_R", 31 + (idx % 2)
    if lb.startswith("TS_402C_Shank_ICR_DockRail_"):
        return 8, "part", ("Y_NEG" if "_L" in lb else "Y_POS"), ("thigh_ext_L" if "_L" in lb else "thigh_ext_R"), 33
    if lb.startswith("TS_402_Shank_AFO_Shell_"):
        return 8, "part", "X_POS", ("thigh_ext_L" if "_L" in lb else "thigh_ext_R"), 35
    if lb.startswith("TS_402B_Shank_SoftLiner_"):
        return 8, "part", "X_POS", ("thigh_ext_L" if "_L" in lb else "thigh_ext_R"), 38
    if lb.startswith("FST_ShankDock_OuterM5_"):
        return 8, "bolt", ("Y_POS" if "_L_" in lb else "Y_NEG"), ("thigh_ext_L" if "_L_" in lb else "thigh_ext_R"), 40 + (idx % 3)

    # Stage 09: O104 Ankle QDDs, RB6013 CRB, Stirrups, Footplates & Heel Cups
    if lb == "TS_203_Ankle_QDD_O104_L":
        return 9, "part", "Y_POS", "shank_ext_L", 0
    if lb == "TS_203_Ankle_QDD_O104_R":
        return 9, "part", "Y_NEG", "shank_ext_R", 2
    if lb == "TS_203B_Ankle_CRB_RB6013_L":
        return 9, "part", "Y_POS", "shank_ext_L", 6
    if lb == "TS_203B_Ankle_CRB_RB6013_R":
        return 9, "part", "Y_NEG", "shank_ext_R", 7
    if lb == "TS_203_AnkleCarrier_L":
        return 9, "part", "Y_POS", "shank_ext_L", 10
    if lb == "TS_203_AnkleCarrier_R":
        return 9, "part", "Y_NEG", "shank_ext_R", 11
    if lb.startswith("FST_Ankle_L_Dowel_m6_"):
        return 9, "dowel", "Y_POS", "shank_ext_L", 12
    if lb.startswith("FST_Ankle_R_Dowel_m6_"):
        return 9, "dowel", "Y_NEG", "shank_ext_R", 12
    if lb.startswith("FST_Ankle_L_M6_Geomet_"):
        return 9, "bolt", "Y_POS", "shank_ext_L", 14 + (idx % 7)
    if lb.startswith("FST_Ankle_R_M6_Geomet_"):
        return 9, "bolt", "Y_NEG", "shank_ext_R", 14 + (idx % 7)
    if lb.startswith("FST_AnkleIn_L_Dowel_"):
        return 9, "dowel", "Y_NEG", "shank_ext_L", 12
    if lb.startswith("FST_AnkleIn_R_Dowel_"):
        return 9, "dowel", "Y_POS", "shank_ext_R", 12
    if lb.startswith("FST_AnkleIn_L_M6_"):
        return 9, "bolt", "Y_NEG", "shank_ext_L", 14 + (idx % 7)
    if lb.startswith("FST_AnkleIn_R_M6_"):
        return 9, "bolt", "Y_POS", "shank_ext_R", 14 + (idx % 7)
    if lb.startswith("FST_AnkleOut_L_Dowel_"):
        return 9, "dowel", "Y_POS", "shank_ext_L", 26
    if lb.startswith("FST_AnkleOut_R_Dowel_"):
        return 9, "dowel", "Y_NEG", "shank_ext_R", 26
    if lb.startswith("FST_AnkleOut_L_M6_"):
        return 9, "bolt", "Y_POS", "shank_ext_L", 27 + (idx % 5)
    if lb.startswith("FST_AnkleOut_R_M6_"):
        return 9, "bolt", "Y_NEG", "shank_ext_R", 27 + (idx % 5)
    if lb == "TS_501_AnkleStirrup_L":
        return 9, "part", "Y_POS", "shank_ext_L", 24
    if lb == "TS_501_AnkleStirrup_R":
        return 9, "part", "Y_NEG", "shank_ext_R", 25
    if lb == "TS_502_FootPlate_L":
        return 9, "part", "Z_NEG", "shank_ext_L", 28
    if lb == "TS_502_FootPlate_R":
        return 9, "part", "Z_NEG", "shank_ext_R", 29
    if lb == "TS_503_AFO_HeelCup_PA12CF_L":
        return 9, "part", "Z_POS", "shank_ext_L", 32
    if lb == "TS_503_AFO_HeelCup_PA12CF_R":
        return 9, "part", "Z_POS", "shank_ext_R", 33
    if lb == "TS_208_Ankle_HardStop_L":
        return 9, "part", "Z_POS", "shank_ext_L", 22
    if lb == "TS_208_Ankle_HardStop_R":
        return 9, "part", "Z_POS", "shank_ext_R", 22
    if lb == "TS_500_EPDM_RockerOutsole_L":
        return 9, "part", "Z_NEG", "shank_ext_L", 30
    if lb == "TS_500_EPDM_RockerOutsole_R":
        return 9, "part", "Z_NEG", "shank_ext_R", 30

    return 3, "part", "Z_POS", "root", 10


def _tessellate_solid(
    s: Any,
    label: str,
    stage: int,
    role: str,
    axis_hint: str,
    rig_group: str,
    sub_order: int,
    rgba: Tuple[float, float, float, float],
    tol_mm: float = 0.65,
) -> Optional[Dict[str, Any]]:
    bb = s.bounding_box()
    v_raw, t_raw = s.tessellate(tol_mm, 0.38)
    if not v_raw or not t_raw:
        return None
    return {
        "label": label,
        "stage": stage,
        "role": role,
        "axis_hint": axis_hint,
        "rig_group": rig_group,
        "sub_order": sub_order,
        "rgba": [round(float(v), 3) for v in rgba],
        "bbox_min_m": [round(bb.min.X * 0.001, 5), round(bb.min.Y * 0.001, 5), round(bb.min.Z * 0.001, 5)],
        "bbox_max_m": [round(bb.max.X * 0.001, 5), round(bb.max.Y * 0.001, 5), round(bb.max.Z * 0.001, 5)],
        "verts": [[round(v.X * 0.001, 5), round(v.Y * 0.001, 5), round(v.Z * 0.001, 5)] for v in v_raw],
        "tris": [[int(a), int(b), int(c)] for a, b, c in t_raw],
    }


def export_robot_brep_cache(robot: str, cache_path: pathlib.Path) -> Dict[str, Any]:
    """Export real Build123d B-Rep solids for ``gaitlite_w1`` or ``titanstride_h48``."""
    prof = ROBOT_PROFILES[robot]
    root = _repo_root()
    cad_path = root / prof["cad_script"]
    exported: List[Dict[str, Any]] = []

    if robot == "gaitlite_w1":
        ns = runpy.run_path(str(cad_path))
        for s in ns["solids"]:
            lb = s.label
            if lb.startswith(prof["skip_prefixes"]):
                continue
            st_num, role, ax_h, rig_g, sub_ord = _classify_gaitlite_part(lb)
            c = s.color
            rgba = tuple(float(v) for v in c) if c is not None else (0.74, 0.78, 0.84, 1.0)
            rec = _tessellate_solid(s, lb, st_num, role, ax_h, rig_g, sub_ord, rgba, tol_mm=0.65)
            if rec:
                exported.append(rec)
    elif robot == "titanstride_h48":
        # Stub matplotlib so build_titanstride_h48_cad.py imports cleanly in headless build123d env
        for mod_name in ("matplotlib", "matplotlib.pyplot", "mpl_toolkits", "mpl_toolkits.mplot3d", "mpl_toolkits.mplot3d.art3d"):
            if mod_name not in sys.modules:
                m = types.ModuleType(mod_name)
                if mod_name == "matplotlib":
                    m.use = lambda *a, **k: None  # type: ignore[attr-defined]
                if mod_name.endswith("art3d"):
                    m.Poly3DCollection = object  # type: ignore[attr-defined]
                sys.modules[mod_name] = m
        from build123d import Axis, Cylinder, Location

        ns = runpy.run_path(str(cad_path))
        parts, _ = ns["build_assembly"]()
        for s, meta in parts:
            lb = str(meta["name"])
            # Carve out front circular impeller bore on TS_107C fan frames so the real square
            # frame stays 100% stationary while a separate 7-blade impeller spins inside!
            if lb.startswith("TS_107C_IP68_CoolingFan_"):
                cy = 45.0 if lb.endswith("_L") else -45.0
                cz = 1165.0
                pocket = Cylinder(radius=35.8, height=12.0).rotate(Axis.Y, 90.0).move(Location((-430.0, cy, cz)))
                s_cut = s - pocket
                if not s_cut.is_valid or float(s_cut.volume) <= 0.0:
                    raise RuntimeError(f"Boolean pocket cut failed on {lb}")
                s = s_cut
            mat_name = str(meta.get("material", "Al7075-T6"))
            rgba = TITANSTRIDE_MAT_RGBA.get(mat_name, (0.72, 0.76, 0.82, 1.0))
            st_num, role, ax_h, rig_g, sub_ord = _classify_titanstride_part(lb)
            tol = 0.60 if lb.startswith(("TS_107C_", "TS_201_", "TS_202_", "TS_203_")) else 0.80
            rec = _tessellate_solid(s, lb, st_num, role, ax_h, rig_g, sub_ord, rgba, tol_mm=tol)
            if rec:
                exported.append(rec)
    else:
        raise ValueError(f"Unsupported robot: {robot}")

    payload = {
        "schema": "gait_multi_robot_brep_cache_v2",
        "robot": robot,
        "solid_count": len(exported),
        "solids": exported,
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return {
        "robot": robot,
        "cache_path": str(cache_path),
        "solid_count": len(exported),
        "size_mb": round(cache_path.stat().st_size / (1024 * 1024), 2),
    }


def build_robot_manifest(robot: str, fps: int = DEFAULT_FPS, pcb_dir: Optional[pathlib.Path] = None) -> Dict[str, Any]:
    prof = ROBOT_PROFILES[robot]
    total_frames = int(prof["total_frames"])
    pdir = pcb_dir or (_repo_root() / prof["pcb_dir"])
    parse_kicad_pcb = _load_kicad_parser()
    pcbs_summary: Dict[str, Any] = {}
    total_fps = total_traces = total_vias = 0
    for key, spec in prof["pcbs"].items():
        fp = pdir / spec["file"]
        if fp.exists():
            parsed = parse_kicad_pcb(fp)
            pcbs_summary[key] = {
                "file": spec["file"],
                "outline": parsed["outline"],
                "footprints": parsed["footprint_count"],
                "traces_fcu": parsed["trace_count_fcu"],
                "vias": parsed["via_count"],
                "mounting_holes": len(parsed["mounting_holes_mm"]),
            }
            total_fps += parsed["footprint_count"]
            total_traces += parsed["trace_count_fcu"]
            total_vias += parsed["via_count"]

    return {
        "schema": "gait_multi_robot_commercial_assembly_v2",
        "robot": robot,
        "tier": prof["tier"],
        "display_name": prof["display_name"],
        "fps": int(fps),
        "total_frames": total_frames,
        "duration_s": round(total_frames / float(fps), 2),
        "floor_z_m": prof["floor_z_m"],
        "stages": prof["stages"],
        "hud_events": prof["hud_events"],
        "real_kicad_pcbs": pcbs_summary,
        "totals": {
            "real_pcb_count": len(pcbs_summary),
            "real_pcb_footprints": total_fps,
            "real_pcb_traces_fcu": total_traces,
            "real_pcb_vias": total_vias,
        },
    }


def generate_robot_in_blender(
    robot: str,
    brep_cache_path: pathlib.Path,
    out_dir: pathlib.Path,
    fps: int = DEFAULT_FPS,
    render_keyframes: bool = True,
    render_video: bool = True,
    res_x: int = 960,
    res_y: int = 540,
    samples: int = 8,
    qa_frames: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Render commercial assembly showcase for ``gaitlite_w1`` or ``titanstride_h48``."""
    import bmesh
    import bpy
    from mathutils import Euler, Quaternion, Vector

    prof = ROBOT_PROFILES[robot]
    total_frames = int(prof["total_frames"])
    is_ts = robot == "titanstride_h48"
    parse_kicad_pcb = _load_kicad_parser()
    pcb_dir = _repo_root() / prof["pcb_dir"]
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
        bg.inputs["Color"].default_value = (0.025, 0.032, 0.048, 1.0)
        bg.inputs["Strength"].default_value = 0.62

    mat_cache: Dict[str, Any] = {}

    def get_mat(
        name: str,
        rgba: Tuple[float, float, float, float],
        metallic: float = 0.72,
        rough: float = 0.30,
        alpha: Optional[float] = None,
        emission: Optional[Tuple[float, float, float, float]] = None,
        em_strength: float = 3.0,
    ):
        a = alpha if alpha is not None else float(rgba[3])
        key = f"{name}_{round(rgba[0],2)}_{round(rgba[1],2)}_{round(rgba[2],2)}_{round(a,2)}_{1 if emission else 0}"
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
                bsdf.inputs["Alpha"].default_value = a
            if a < 0.99 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.55
            if emission is not None and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = em_strength
        if a < 0.99 and hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat_cache[key] = mat
        return mat

    pcb_mats = {
        "fr4_green": get_mat("fr4_green", (0.02, 0.28, 0.12, 1.0), metallic=0.05, rough=0.34),
        "fr4_teal": get_mat("fr4_teal", (0.02, 0.22, 0.24, 1.0), metallic=0.06, rough=0.33),
        "cu_trace": get_mat("cu_trace", (0.09, 0.48, 0.20, 1.0), metallic=0.45, rough=0.28),
        "gold": get_mat("gold", (0.96, 0.78, 0.20, 1.0), metallic=1.0, rough=0.16),
        "ic_dark": get_mat("ic_dark", (0.07, 0.08, 0.10, 1.0), metallic=0.06, rough=0.50),
        "stainless": get_mat("stainless", (0.86, 0.88, 0.92, 1.0), metallic=0.98, rough=0.18),
        "geomet": get_mat("geomet_bolt", (0.20, 0.23, 0.28, 1.0), metallic=0.94, rough=0.24),
        "brass": get_mat("brass", (0.88, 0.68, 0.22, 1.0), metallic=0.96, rough=0.22),
        "xt60_yellow": get_mat("xt60_yellow", (0.96, 0.75, 0.04, 1.0), metallic=0.0, rough=0.36),
        "phoenix_green": get_mat("phoenix_green", (0.08, 0.56, 0.24, 1.0), metallic=0.0, rough=0.42),
        "jst_white": get_mat("jst_white", (0.92, 0.91, 0.88, 1.0), metallic=0.0, rough=0.38),
        "al_cap": get_mat("al_cap", (0.16, 0.19, 0.24, 1.0), metallic=0.82, rough=0.26),
        "ferrite": get_mat("ferrite", (0.20, 0.21, 0.23, 1.0), metallic=0.25, rough=0.58),
        "fuse_body": get_mat("fuse_body", (0.86, 0.82, 0.72, 1.0), metallic=0.0, rough=0.50),
        "mlcc_tan": get_mat("mlcc_tan", (0.68, 0.52, 0.30, 1.0), metallic=0.05, rough=0.42),
        "led_green": get_mat("led_green", (0.10, 1.0, 0.35, 1.0), metallic=0.0, rough=0.2, emission=(0.12, 1.0, 0.4, 1.0)),
        "led_cyan": get_mat("led_cyan", (0.10, 0.88, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.10, 0.88, 1.0, 1.0)),
        "wire_red": get_mat("wire_red", (0.86, 0.10, 0.08, 1.0), metallic=0.05, rough=0.36),
        "wire_black": get_mat("wire_black", (0.06, 0.07, 0.09, 1.0), metallic=0.05, rough=0.42),
        "wire_teal": get_mat("wire_teal", (0.04, 0.68, 0.78, 1.0), metallic=0.10, rough=0.32),
        "wire_orange": get_mat("wire_orange", (0.95, 0.42, 0.06, 1.0), metallic=0.05, rough=0.36),
        "copper": get_mat("enameled_copper", (0.95, 0.36, 0.08, 1.0), metallic=0.96, rough=0.18),
        "nomex": get_mat("nomex_liner", (0.94, 0.93, 0.88, 1.0), metallic=0.0, rough=0.58),
        "si_steel": get_mat("si_steel", (0.24, 0.27, 0.32, 1.0), metallic=0.88, rough=0.30),
        "mag_n": get_mat("mag_red_n", (0.86, 0.12, 0.10, 1.0), metallic=0.45, rough=0.26),
        "mag_s": get_mat("mag_blue_s", (0.10, 0.36, 0.88, 1.0), metallic=0.45, rough=0.26),
        "gear_steel": get_mat("gear_steel", (0.64, 0.68, 0.74, 1.0), metallic=0.94, rough=0.22),
        "chrome_roller": get_mat("chrome_roller", (0.90, 0.92, 0.96, 1.0), metallic=0.99, rough=0.10),
        "impeller_blade": get_mat("impeller_blade", (0.26, 0.35, 0.46, 1.0), metallic=0.42, rough=0.32),
        "impeller_strip": get_mat("impeller_strip", (0.10, 0.90, 1.0, 1.0), metallic=0.10, rough=0.22, emission=(0.10, 0.90, 1.0, 1.0), em_strength=2.2),
    }

    stage_cols = {st["stage"]: bpy.data.collections.new(f"Stage_{st['stage']:02d}") for st in prof["stages"]}
    for c in stage_cols.values():
        root_col.children.link(c)
    studio_col = bpy.data.collections.new("Studio")
    root_col.children.link(studio_col)
    rig_col = bpy.data.collections.new("Rigs")
    root_col.children.link(rig_col)

    def _fcurves(anim_data):
        if not anim_data or not anim_data.action:
            return []
        act = anim_data.action
        fcs = []
        if hasattr(act, "layers") and act.layers:
            for ly in act.layers:
                for stp in getattr(ly, "strips", []):
                    for cb in getattr(stp, "channelbags", []):
                        fcs.extend(getattr(cb, "fcurves", []))
        elif hasattr(act, "fcurves"):
            fcs.extend(act.fcurves)
        return fcs

    def _set_interp(obj, interp: str, path_filter: Optional[str] = None, easing: Optional[str] = None):
        for fc in _fcurves(obj.animation_data):
            if path_filter and path_filter not in fc.data_path:
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if easing and hasattr(kp, "easing"):
                    kp.easing = easing

    def _set_curve_interp(curve_data, interp: str, path_filter: Optional[str] = None):
        for fc in _fcurves(curve_data.animation_data):
            if path_filter and path_filter not in fc.data_path:
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = interp

    def _key_vis(obj, hidden: bool, frame: int):
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
        for ch in obj.children:
            if ch.name.startswith(("RIG_", "MOD_")):
                continue
            _key_vis(ch, hidden, frame)

    def _animate_slide(obj, start_f: int, end_f: int, offset_vec: Vector, twist_axis: Optional[Vector] = None, twist_rad: float = 0.0):
        end_loc = obj.location.copy()
        if start_f > 1:
            _key_vis(obj, True, 1)
            _key_vis(obj, True, start_f - 1)
        _key_vis(obj, False, start_f)
        obj.location = end_loc + offset_vec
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

    def _animate_bolt(obj, start_f: int, end_f: int, axis_dir: Vector, approach_m: float = 0.042, engage_m: float = 0.0055, turns: float = 4.5):
        ax_n = axis_dir.normalized()
        end_loc = obj.location.copy()
        q_end = obj.rotation_euler.to_quaternion() if obj.rotation_mode != "QUATERNION" else obj.rotation_quaternion.copy()
        obj.rotation_mode = "QUATERNION"
        mid_f = max(start_f + 2, start_f + int(round((end_f - start_f) * 0.42)))
        if mid_f >= end_f:
            mid_f = end_f - 1
        if start_f > 1:
            _key_vis(obj, True, 1)
            _key_vis(obj, True, start_f - 1)
        _key_vis(obj, False, start_f)
        obj.location = end_loc + ax_n * approach_m
        obj.rotation_quaternion = q_end
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=start_f)
        obj.location = end_loc + ax_n * engage_m
        obj.keyframe_insert(data_path="location", frame=mid_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=mid_f)
        n_steps = 12
        for k in range(1, n_steps + 1):
            t = k / float(n_steps)
            fk = mid_f + t * (end_f - mid_f)
            obj.location = end_loc + ax_n * (engage_m * (1.0 - t))
            obj.rotation_quaternion = Quaternion(ax_n, -turns * 2.0 * math.pi * (1.0 - t)) @ q_end
            obj.keyframe_insert(data_path="location", frame=fk)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=fk)
        _set_interp(obj, "LINEAR", "location")
        _set_interp(obj, "LINEAR", "rotation_quaternion")
        _set_interp(obj, "CONSTANT", "hide_")

    def _add_box(bm, sx: float, sy: float, sz: float, center=(0.0, 0.0, 0.0)):
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            v.co.x = v.co.x * sx + center[0]
            v.co.y = v.co.y * sy + center[1]
            v.co.z = v.co.z * sz + center[2]

    def _add_cyl(bm, r: float, h: float, segs: int = 16, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            if axis == "X":
                v.co.x, v.co.y, v.co.z = z + center[0], y + center[1], -x + center[2]
            elif axis == "Y":
                v.co.x, v.co.y, v.co.z = x + center[0], z + center[1], -y + center[2]
            else:
                v.co.x, v.co.y, v.co.z = x + center[0], y + center[1], z + center[2]

    def _add_ring(bm, r_out: float, r_in: float, t: float, segs: int = 36, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        hz = t * 0.5

        def _pt3(u: float, v: float, w: float):
            if axis == "X":
                return (center[0] + w, center[1] + v, center[2] - u)
            if axis == "Y":
                return (center[0] + u, center[1] + w, center[2] - v)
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
        """Chamfered 20-segment socket-head cap screw with recessed hex socket & thread rings."""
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

    def _make_washer_mesh(name: str, od_m: float, id_m: float, t_m: float, mat):
        bm = bmesh.new()
        _add_ring(bm, od_m * 0.5, id_m * 0.5, t_m, segs=20)
        return _finish_bm(bm, name, mat, smooth=True)

    def _make_hex_standoff(name: str, f2f_m: float, h_m: float, bore_m: float, mat):
        r_out, r_in, n = f2f_m / math.sqrt(3.0), bore_m * 0.5, 6
        bm = bmesh.new()
        ob = [bm.verts.new((r_out * math.cos(2 * math.pi * k / n), r_out * math.sin(2 * math.pi * k / n), -h_m * 0.5)) for k in range(n)]
        ot = [bm.verts.new((r_out * math.cos(2 * math.pi * k / n), r_out * math.sin(2 * math.pi * k / n), h_m * 0.5)) for k in range(n)]
        ib = [bm.verts.new((r_in * math.cos(2 * math.pi * k / n), r_in * math.sin(2 * math.pi * k / n), -h_m * 0.5)) for k in range(n)]
        it = [bm.verts.new((r_in * math.cos(2 * math.pi * k / n), r_in * math.sin(2 * math.pi * k / n), h_m * 0.5)) for k in range(n)]
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
            bm.faces.new((ib[kn], ib[k], it[k], it[kn]))
            bm.faces.new((ob[kn], ob[k], ib[k], ib[kn]))
            bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
        return _finish_bm(bm, name, mat, smooth=False)

    def _align_z_to(vec: Vector) -> Quaternion:
        return Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())

    def _dir_vec(hint: str) -> Vector:
        return {
            "X_POS": Vector((1.0, 0.0, 0.0)), "X_NEG": Vector((-1.0, 0.0, 0.0)),
            "Y_POS": Vector((0.0, 1.0, 0.0)), "Y_NEG": Vector((0.0, -1.0, 0.0)),
            "Z_POS": Vector((0.0, 0.0, 1.0)), "Z_NEG": Vector((0.0, 0.0, -1.0)),
        }.get(hint, Vector((0.0, -1.0, 0.0)))

    def _make_empty(name: str, parent=None):
        e = bpy.data.objects.new(name, None)
        rig_col.objects.link(e)
        if parent is not None:
            e.parent = parent
        return e

    rig_root = _make_empty("RIG_Root")
    rigs: Dict[str, Any] = {"root": rig_root}
    rotor_sub = None
    if robot == "gaitlite_w1":
        rigs["waist_L"] = _make_empty("RIG_GL_Waist_L", rig_root)
        rigs["waist_R"] = _make_empty("RIG_GL_Waist_R", rig_root)
        rigs["thigh_L"] = _make_empty("RIG_GL_Thigh_L", rigs["waist_L"])
        rigs["thigh_R"] = _make_empty("RIG_GL_Thigh_R", rigs["waist_R"])
    else:
        rigs["waist_L"] = _make_empty("RIG_TS_Waist_L", rig_root)
        rigs["waist_R"] = _make_empty("RIG_TS_Waist_R", rig_root)
        rigs["thigh_ext_L"] = _make_empty("RIG_TS_ThighExt_L", rigs["waist_L"])
        rigs["thigh_ext_R"] = _make_empty("RIG_TS_ThighExt_R", rigs["waist_R"])
        rigs["shank_ext_L"] = _make_empty("RIG_TS_ShankExt_L", rigs["thigh_ext_L"])
        rigs["shank_ext_R"] = _make_empty("RIG_TS_ShankExt_R", rigs["thigh_ext_R"])
        rigs["hero_qdd"] = _make_empty("RIG_TS_Hero_QDD", rigs["waist_L"])
        rotor_sub = _make_empty("MOD_TS_Rotor_Sub", rigs["hero_qdd"])
        rotor_sub.location = Vector((0.0, 0.272, 0.920))
        rotor_sub.rotation_mode = "QUATERNION"

    # Build B-Rep solids
    st_by_num = {int(s["stage"]): s for s in prof["stages"]}
    spin_objs: Dict[str, Any] = {}
    pin_objs: Dict[str, Any] = {}
    shroud_cutaway_mat = None
    gl_bat_cutaway_mat = None
    gl_shell_cutaway_mat = None
    bolt_count = 0

    for sd in sorted(brep_data["solids"], key=lambda x: (x["stage"], x.get("sub_order", 0))):
        lb = sd["label"]
        st_num = int(sd["stage"])
        st = st_by_num[st_num]
        st_s, st_e = int(st["start"]), int(st["end"])
        span = max(8, st_e - st_s)
        sub_ord = int(sd.get("sub_order", 0))
        bs = st_s + min(span - 8, int(round(sub_ord * span / 48.0)))
        be = min(st_e, bs + (18 if is_ts else 16))
        col = stage_cols[st_num]
        rig_obj = rigs.get(sd.get("rig_group", "root"), rig_root)
        rgba = tuple(sd["rgba"])

        if robot == "gaitlite_w1" and lb == "LW_108_Battery_21V6_Cassette":
            rgba = (0.11, 0.14, 0.18, 1.0)
        elif robot == "gaitlite_w1" and lb == "LW_104_PCABS_Rear_Clamshell":
            rgba = (0.90, 0.92, 0.94, 1.0)

        is_shroud_cutaway = is_ts and lb == "TS_107B_Heatsink_TouchSafe_Shroud_PA12CF"
        is_gl_bat_cutaway = robot == "gaitlite_w1" and lb == "LW_108_Battery_21V6_Cassette"
        is_gl_shell_cutaway = robot == "gaitlite_w1" and lb == "LW_104_PCABS_Rear_Clamshell"
        is_glass = is_ts and lb == "TS_106_Rear_Hub_Electronics_Bay"
        is_em = robot == "gaitlite_w1" and "LW_106_Cyan_LED_Ring" in lb
        is_plastic = any(k in lb for k in ("Shell", "Clamshell", "Pad", "Liner", "Cover", "Guard", "Shroud", "Battery", "Belt", "Handle", "Dial", "Flap", "HeelCup", "Strap", "RF_Window", "CoolingFan", "EStop"))
        alpha_ov = 0.22 if is_glass else None

        if is_shroud_cutaway:
            base_mat = get_mat("ts_shroud_base", rgba, metallic=0.05, rough=0.48, alpha=1.0)
            mat = base_mat.copy()
            mat.name = "MAT_TS_107B_Shroud_Cutaway"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            shroud_cutaway_mat = mat
        elif is_gl_bat_cutaway:
            base_mat = get_mat("gl_bat_base", rgba, metallic=0.06, rough=0.45, alpha=1.0)
            mat = base_mat.copy()
            mat.name = "MAT_LW_108_Battery_Cutaway"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            gl_bat_cutaway_mat = mat
        elif is_gl_shell_cutaway:
            base_mat = get_mat("gl_shell_base", rgba, metallic=0.04, rough=0.38, alpha=1.0)
            mat = base_mat.copy()
            mat.name = "MAT_LW_104_Clamshell_Cutaway"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            gl_shell_cutaway_mat = mat
        else:
            mat = get_mat(
                lb[:14], rgba,
                metallic=(0.04 if (is_glass or is_plastic or is_em) else 0.86),
                rough=(0.30 if is_glass else (0.48 if is_plastic else 0.26)),
                alpha=alpha_ov,
                emission=((0.06, 0.88, 1.0, 1.0) if is_em else None),
            )

        bmin, bmax = Vector(sd["bbox_min_m"]), Vector(sd["bbox_max_m"])
        ctr = (bmin + bmax) * 0.5
        size = bmax - bmin
        ax_v = _dir_vec(sd.get("axis_hint", "Y_NEG"))

        # Replace raw TitanStride cylinder fastener solids with real chamfered hex-socket SHCS bolts!
        if is_ts and sd["role"] == "bolt":
            d_m = 0.006 if "M6" in lb else (0.004 if "M4" in lb else 0.005)
            bmat = pcb_mats["geomet"] if "Geomet" in lb else pcb_mats["stainless"]
            len_m = 0.018 if d_m >= 0.006 else (0.012 if d_m <= 0.004 else 0.016)
            span_ax = abs(size.x * ax_v.x) + abs(size.y * ax_v.y) + abs(size.z * ax_v.z)
            obj = _make_shcs_bolt(lb, d_m, len_m, bmat)
            # Seat head proud along +ax_v while threaded shank enters into the real flange bore
            obj.location = ctr - ax_v * (max(span_ax, d_m) * 0.45)
            obj.rotation_mode = "QUATERNION"
            obj.rotation_quaternion = _align_z_to(ax_v)
            col.objects.link(obj)
            obj.parent = rig_obj
            _animate_bolt(obj, bs, min(st_e, bs + 18), ax_v, approach_m=0.052, engage_m=0.006, turns=4.5)
            bolt_count += 1
            continue

        mesh = bpy.data.meshes.new(lb)
        mesh.from_pydata(sd["verts"], [], sd["tris"])
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", [any(k in lb for k in ("Shell", "Clamshell", "Cover", "Shroud", "Liner")) or is_glass or is_shroud_cutaway] * len(mesh.polygons))
        obj = bpy.data.objects.new(lb, mesh)
        obj.data.materials.append(mat)
        col.objects.link(obj)
        obj.parent = rig_obj

        # Center-pivot rotating mechanisms: GaitLite rotor bell & TitanStride waist dial / TR12 lead-screw
        if robot == "gaitlite_w1" and lb == "LW_204_Rotor_Bell_Shaft_R":
            me = obj.data
            for vt in me.vertices:
                vt.co -= ctr
            me.update()
            obj.location = ctr
            obj.rotation_mode = "XYZ"
            spin_objs[lb] = obj
        elif is_ts and lb == "TS_101F_Waist_External_DialKnob":
            piv = Vector((-0.145, 0.0, 1.055))
            me = obj.data
            for vt in me.vertices:
                vt.co -= piv
            me.update()
            obj.location = piv
            obj.rotation_mode = "XYZ"
            spin_objs[lb] = obj
        elif is_ts and lb == "TS_101C_Waist_SyncLeadScrew_TR12":
            piv = Vector((-0.145, 0.0, 0.990))
            me = obj.data
            for vt in me.vertices:
                vt.co -= piv
            me.update()
            obj.location = piv
            obj.rotation_mode = "XYZ"
            spin_objs[lb] = obj
        elif is_ts and sd["role"] == "pin":
            pin_objs[lb] = obj

        if sd["role"] == "bolt":
            obj.rotation_mode = "QUATERNION"
            _animate_bolt(obj, bs, min(st_e, bs + 14), ax_v, approach_m=0.032, engage_m=0.0045, turns=3.5)
            bolt_count += 1
        elif sd["role"] == "dowel":
            _animate_slide(obj, bs, min(st_e, bs + 14), ax_v * 0.048)
        else:
            slide_len = 0.095 if is_ts else 0.052
            if is_ts and st_num == 2 and lb == "TS_201_Hip_QDD_O126_L":
                bs, be, slide_len = 180, 196, 0.085
            elif is_ts and st_num == 2 and lb == "TS_201B_Hip_CRB_RB8016_L":
                bs, be, slide_len = 172, 186, 0.068
            elif is_ts and st_num == 2 and lb == "TS_201_HipCarrier_L":
                bs, be, slide_len = 192, 206, 0.072
            elif is_ts and st_num == 5 and lb.startswith("TS_107C_IP68_CoolingFan_"):
                bs, be, slide_len = (454, 470, 0.080) if lb.endswith("_L") else (456, 472, 0.080)
            elif is_ts and st_num == 5 and lb == "TS_107B_Heatsink_TouchSafe_Shroud_PA12CF":
                bs, be, slide_len = 500, 518, 0.098
            _animate_slide(obj, bs, be, ax_v * slide_len)

    # Animate GaitLite rotor bell spin
    for lb, obj in spin_objs.items():
        if "Rotor_Bell" in lb:
            for f, ang in ((1, 0.0), (54, 0.0), (92, math.pi * 2.0), (total_frames, math.pi * 2.0)):
                obj.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
                obj.keyframe_insert(data_path="rotation_euler", frame=f)
            _set_interp(obj, "LINEAR", "rotation_euler")

    # ------------------------------------------------------------------
    # TitanStride-H48 Flagship Procedural Sub-Assemblies
    # ------------------------------------------------------------------
    if is_ts and rotor_sub is not None:
        st1_col, st2_col, st3_col, st4_col, st5_col = (stage_cols[k] for k in (1, 2, 3, 4, 5))
        hero_rig = rigs["hero_qdd"]
        y_st = 0.272
        z_st = 0.920

        # ---- A. Act I (Stage 01): Heavy O126 mm 18N20P BLDC Hero Build (axis along Y!) ----
        # 1) 18-Tooth Laminated Silicon-Steel Stator Core (Y = 0.262..0.282)
        bm_st = bmesh.new()
        _add_ring(bm_st, 0.0285, 0.0220, 0.020, segs=48, center=(0.0, y_st, z_st), axis="Y")
        for tk in range(18):
            ang = 2.0 * math.pi * tk / 18.0
            ca, sa = math.cos(ang), math.sin(ang)
            # Tooth shank + slight pole shoe
            for r_mid, r_len, tw in ((0.0345, 0.0124, 0.0044), (0.0403, 0.0016, 0.0072)):
                for v in bmesh.ops.create_cube(bm_st, size=1.0)["verts"]:
                    u_l = v.co.x * r_len + r_mid
                    t_l = v.co.z * tw
                    w_l = v.co.y * 0.020
                    v.co.x = u_l * ca - t_l * sa
                    v.co.z = z_st + u_l * sa + t_l * ca
                    v.co.y = y_st + w_l
        stator_obj = _finish_bm(bm_st, "TS_BLDC_18Tooth_Stator_Core", pcb_mats["si_steel"], smooth=False)
        st1_col.objects.link(stator_obj)
        stator_obj.parent = hero_rig
        _animate_slide(stator_obj, 1, 14, Vector((0.0, -0.065, 0.0)))

        # 2) 18 White Nomex Slot-Liner Collars + 216 Gleaming Enameled Copper Wire Loops (18 x 12)
        for tk in range(18):
            ang = 2.0 * math.pi * tk / 18.0
            ca, sa = math.cos(ang), math.sin(ang)

            def _lpt(u: float, t_val: float, w_val: float):
                return (u * ca - t_val * sa, y_st + w_val, z_st + u * sa + t_val * ca)

            bm_n = bmesh.new()
            for dt_s in (0.00265, -0.00265):
                for v in bmesh.ops.create_cube(bm_n, size=1.0)["verts"]:
                    v.co = Vector(_lpt(0.0344 + v.co.x * 0.0108, dt_s + v.co.z * 0.00065, v.co.y * 0.0218))
            liner = _finish_bm(bm_n, f"TS_BLDC_Nomex_Liner_{tk+1:02d}", pcb_mats["nomex"], smooth=False)
            st1_col.objects.link(liner)
            liner.parent = hero_rig
            ls = 10 + (tk // 3) * 2
            _animate_slide(liner, ls, ls + 10, Vector((0.0, 0.048, 0.0)))

            bm_c = bmesh.new()
            wire_r = 0.00062
            for layer_i in range(2):
                half_t = 0.00315 + layer_i * 0.00105
                half_w = 0.0112 + layer_i * 0.00085
                rc = 0.0011
                corners = (
                    (half_t - rc, half_w - rc, 0.0),
                    (-half_t + rc, half_w - rc, 90.0),
                    (-half_t + rc, -half_w + rc, 180.0),
                    (half_t - rc, -half_w + rc, 270.0),
                )
                loop_pts = [
                    (cv + rc * math.cos(math.radians(a0 + s_i * 30.0)), cw + rc * math.sin(math.radians(a0 + s_i * 30.0)))
                    for cv, cw, a0 in corners
                    for s_i in range(3)
                ]
                n_lp = len(loop_pts)
                for turn_i in range(6):
                    u_c = 0.0300 + turn_i * 0.00165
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
            coil = _finish_bm(bm_c, f"TS_BLDC_Wound_Coil_{tk+1:02d}", pcb_mats["copper"], smooth=True)
            st1_col.objects.link(coil)
            coil.parent = hero_rig
            cs = 22 + (tk % 3) * 8 + (tk // 3) * 4
            _animate_slide(coil, cs, cs + 12, Vector((0.0, 0.052, 0.0)))

        # 3) 3-Phase Copper Star Bus Ring (Y = 0.2595)
        bm_bus = bmesh.new()
        _add_ring(bm_bus, 0.0272, 0.0246, 0.0018, segs=40, center=(0.0, 0.2595, z_st), axis="Y")
        bus_obj = _finish_bm(bm_bus, "TS_BLDC_3Phase_Star_BusRing", pcb_mats["copper"], smooth=True)
        st1_col.objects.link(bus_obj)
        bus_obj.parent = hero_rig
        _animate_slide(bus_obj, 60, 72, Vector((0.0, -0.045, 0.0)))

        # 4) Outer Rotor Flux Bell (open outboard face so 20 Red-N / Blue-S magnets & 216 copper turns shine!)
        bm_bell = bmesh.new()
        _add_ring(bm_bell, 0.0495, 0.0448, 0.022, segs=48, center=(0.0, 0.0, 0.0), axis="Y")
        _add_ring(bm_bell, 0.0495, 0.0405, 0.0028, segs=48, center=(0.0, -0.011, 0.0), axis="Y")
        bell_obj = _finish_bm(bm_bell, "TS_BLDC_Rotor_Flux_Bell", pcb_mats["si_steel"], smooth=True)
        st1_col.objects.link(bell_obj)
        bell_obj.parent = rotor_sub
        _animate_slide(bell_obj, 64, 76, Vector((0.0, 0.036, 0.0)))

        for mk in range(20):
            a0 = (mk - 0.42) * (2.0 * math.pi / 20.0)
            a1 = (mk + 0.42) * (2.0 * math.pi / 20.0)
            bm_m = bmesh.new()
            n_arc = 5
            r_in_m, r_out_m, hy_m = 0.0418, 0.0447, 0.010
            angs = [a0 + (a1 - a0) * i / float(n_arc - 1) for i in range(n_arc)]
            ib = [bm_m.verts.new((r_in_m * math.cos(a), -hy_m, r_in_m * math.sin(a))) for a in angs]
            it = [bm_m.verts.new((r_in_m * math.cos(a), hy_m, r_in_m * math.sin(a))) for a in angs]
            ob = [bm_m.verts.new((r_out_m * math.cos(a), -hy_m, r_out_m * math.sin(a))) for a in angs]
            ot = [bm_m.verts.new((r_out_m * math.cos(a), hy_m, r_out_m * math.sin(a))) for a in angs]
            for i in range(n_arc - 1):
                bm_m.faces.new((ib[i], ib[i + 1], it[i + 1], it[i]))
                bm_m.faces.new((ob[i + 1], ob[i], ot[i], ot[i + 1]))
                bm_m.faces.new((it[i], it[i + 1], ot[i + 1], ot[i]))
                bm_m.faces.new((ob[i], ob[i + 1], ib[i + 1], ib[i]))
            bm_m.faces.new((ob[0], ib[0], it[0], ot[0]))
            bm_m.faces.new((ib[-1], ob[-1], ot[-1], it[-1]))
            mag_mat = pcb_mats["mag_n"] if (mk % 2 == 0) else pcb_mats["mag_s"]
            mag_obj = _finish_bm(bm_m, f"TS_BLDC_Magnet_{mk+1:02d}_{'N' if mk % 2 == 0 else 'S'}", mag_mat, smooth=True)
            st1_col.objects.link(mag_obj)
            mag_obj.parent = rotor_sub
            ms = 68 + (mk % 10)
            _animate_slide(mag_obj, ms, ms + 8, Vector((0.0, -0.028, 0.0)))

        # Animate concentric rotor glide (+0.088 m outboard -> seats over stator) + 360° open-air spin!
        rotor_sub.location = Vector((0.0, y_st + 0.088, z_st))
        rotor_sub.rotation_quaternion = Quaternion(Vector((0.0, 1.0, 0.0)), 0.0)
        rotor_sub.keyframe_insert(data_path="location", frame=1)
        rotor_sub.keyframe_insert(data_path="location", frame=82)
        rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=1)
        rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=96)
        rotor_sub.location = Vector((0.0, y_st, z_st))
        rotor_sub.keyframe_insert(data_path="location", frame=96)
        rotor_sub.keyframe_insert(data_path="location", frame=total_frames)
        for k in range(1, 17):
            fk = 96 + int(round((k / 16.0) * (126 - 96)))
            rotor_sub.rotation_quaternion = Quaternion(Vector((0.0, 1.0, 0.0)), (k / 16.0) * 2.0 * math.pi)
            rotor_sub.keyframe_insert(data_path="rotation_quaternion", frame=fk)
        _set_interp(rotor_sub, "EXPO", "location", easing="EASE_OUT")
        _set_interp(rotor_sub, "LINEAR", "rotation_quaternion")

        # ---- B. Act I (Stage 02): 28:1 Heavy Wolfrom Gears & 16 Alternating RB8016 Rollers ----
        def _make_spur_gear(name: str, r_base: float, r_tip: float, r_bore: float, width: float, n_teeth: int, mat):
            bm = bmesh.new()
            _add_ring(bm, r_base, r_bore, width, segs=max(32, n_teeth * 2), axis="Y")
            for k in range(n_teeth):
                ang = 2.0 * math.pi * k / float(n_teeth)
                ca, sa = math.cos(ang), math.sin(ang)
                tw = (2.0 * math.pi * r_base / float(n_teeth)) * 0.44
                th = r_tip - r_base + 0.001
                for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
                    u_l = r_base - 0.0005 + (v.co.x + 0.5) * th
                    t_l = v.co.z * tw
                    w_l = v.co.y * width
                    v.co.x = u_l * ca - t_l * sa
                    v.co.z = u_l * sa + t_l * ca
                    v.co.y = w_l
            return _finish_bm(bm, name, mat, smooth=False)

        sun_g = _make_spur_gear("TS_QDD_Wolfrom_Sun_Z24", 0.0135, 0.0160, 0.0085, 0.016, 20, pcb_mats["gear_steel"])
        sun_g.location = Vector((0.0, 0.295, z_st))
        st2_col.objects.link(sun_g)
        sun_g.parent = hero_rig
        _animate_slide(sun_g, 130, 148, Vector((0.0, 0.056, 0.0)), twist_axis=Vector((0.0, 1.0, 0.0)), twist_rad=math.pi)

        for pk in range(3):
            pang = math.radians(pk * 120.0 + 30.0)
            pg = _make_spur_gear(f"TS_QDD_Wolfrom_Planet_{pk+1}", 0.0112, 0.0136, 0.0052, 0.018, 16, pcb_mats["gear_steel"])
            pg.location = Vector((0.0290 * math.cos(pang), 0.295, z_st + 0.0290 * math.sin(pang)))
            st2_col.objects.link(pg)
            pg.parent = hero_rig
            _animate_slide(pg, 138 + pk * 3, 156 + pk * 3, Vector((0.0, 0.062, 0.0)), twist_axis=Vector((0.0, 1.0, 0.0)), twist_rad=-math.pi)

        bm_rg = bmesh.new()
        _add_ring(bm_rg, 0.0495, 0.0435, 0.018, segs=48, axis="Y")
        for tk in range(36):
            ang = 2.0 * math.pi * tk / 36.0
            ca, sa = math.cos(ang), math.sin(ang)
            for v in bmesh.ops.create_cube(bm_rg, size=1.0)["verts"]:
                u_l = 0.0424 + (v.co.x + 0.5) * 0.0020
                t_l = v.co.z * 0.0028
                w_l = v.co.y * 0.018
                v.co.x = u_l * ca - t_l * sa
                v.co.z = u_l * sa + t_l * ca
                v.co.y = w_l
        ring_g = _finish_bm(bm_rg, "TS_QDD_Wolfrom_Ring_Gear", pcb_mats["gear_steel"], smooth=False)
        ring_g.location = Vector((0.0, 0.295, z_st))
        st2_col.objects.link(ring_g)
        ring_g.parent = hero_rig
        _animate_slide(ring_g, 146, 162, Vector((0.0, 0.058, 0.0)))

        # 16 Alternating ±45° RB8016 Crossed Chrome-Steel Rollers
        for rk in range(16):
            ang = 2.0 * math.pi * rk / 16.0
            r_pcd = 0.0335
            bm_r = bmesh.new()
            _add_cyl(bm_r, 0.0026, 0.0056, segs=12, axis="Z")
            tilt = math.radians(45.0 if (rk % 2 == 0) else -45.0)
            ro = _finish_bm(bm_r, f"TS_QDD_RB8016_Roller_{rk+1:02d}", pcb_mats["chrome_roller"], smooth=True)
            ro.location = Vector((r_pcd * math.cos(ang), 0.313, z_st + r_pcd * math.sin(ang)))
            ro.rotation_euler = Euler((0.0, ang, tilt), "XYZ")
            st2_col.objects.link(ro)
            ro.parent = hero_rig
            _animate_slide(ro, 162 + (rk // 2), 174 + (rk // 2), Vector((0.0, 0.042, 0.0)))

        # ---- C. Stationary IP68 Fan Frames' Separate Spinning 7-Blade Circular Impellers ----
        def _build_7blade_impeller(name: str, center_xyz: Tuple[float, float, float], spin_sign: float):
            bm = bmesh.new()
            # Central rotor hub cylinder (recessed cleanly inside R=35.8 mm stationary bore, X=[-434.2, -425.0])
            _add_cyl(bm, 0.0138, 0.0092, segs=28, center=(0.0, 0.0, 0.0), axis="X")
            # 7 aerodynamic swept & pitched blades (4 radial stations, 18° sweep, 32° pitch)
            r_vals = (0.0130, 0.0200, 0.0275, 0.0344)
            chord_vals = (0.0082, 0.0110, 0.0128, 0.0116)
            pitch_rad = math.radians(32.0) * spin_sign
            thick = 0.0014
            for bk in range(7):
                theta0 = 2.0 * math.pi * bk / 7.0
                sec_rings = []
                for ri, r_c in enumerate(r_vals):
                    ang = theta0 + spin_sign * math.radians(ri * 6.0)
                    ch = chord_vals[ri] * 0.5
                    # Blade cross-section in local (axial X, tangential T) rotated by pitch angle
                    c_p, s_p = math.cos(pitch_rad), math.sin(pitch_rad)
                    local_prof = [
                        (-ch, -thick * 0.5),
                        (ch, -thick * 0.5),
                        (ch, thick * 0.5),
                        (-ch, thick * 0.5),
                    ]
                    ring = []
                    for u_c, v_c in local_prof:
                        lx = u_c * s_p + v_c * c_p
                        lt = u_c * c_p - v_c * s_p
                        ang_pt = ang + lt / max(r_c, 0.010)
                        ring.append(bm.verts.new((lx, r_c * math.cos(ang_pt), r_c * math.sin(ang_pt))))
                    sec_rings.append(ring)
                for ri in range(len(sec_rings) - 1):
                    r0, r1 = sec_rings[ri], sec_rings[ri + 1]
                    for si in range(4):
                        sn = (si + 1) % 4
                        bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
                bm.faces.new(list(reversed(sec_rings[0])))
                bm.faces.new(sec_rings[-1])
            imp = _finish_bm(bm, name, pcb_mats["impeller_blade"], smooth=True)
            # Brushed stainless center cap + high-contrast balance index strip for unmistakable rotation!
            bm_cap = bmesh.new()
            _add_cyl(bm_cap, 0.0066, 0.0012, segs=24, center=(-0.0049, 0.0, 0.0), axis="X")
            cap = _finish_bm(bm_cap, f"{name}_Cap", pcb_mats["stainless"], smooth=True)
            cap.parent = imp
            bm_idx = bmesh.new()
            _add_box(bm_idx, 0.0010, 0.0020, 0.0082, center=(-0.0054, 0.0, 0.0052))
            idx_obj = _finish_bm(bm_idx, f"{name}_Index", pcb_mats["impeller_strip"], smooth=False)
            idx_obj.parent = imp

            imp.location = Vector(center_xyz)
            imp.rotation_mode = "XYZ"
            st5_col.objects.link(imp)
            st5_col.objects.link(cap)
            st5_col.objects.link(idx_obj)
            imp.parent = rig_root
            return imp

        imp_l = _build_7blade_impeller("TS_107C_Impeller_L", (-0.4295, 0.045, 1.165), 1.0)
        imp_r = _build_7blade_impeller("TS_107C_Impeller_R", (-0.4295, -0.045, 1.165), -1.0)
        _animate_slide(imp_l, 464, 478, Vector((-0.058, 0.0, 0.0)))
        _animate_slide(imp_r, 466, 480, Vector((-0.058, 0.0, 0.0)))
        # Continuous smooth impeller spin from frame 498 through 1200 (~2.3 rev/s @ 24 fps)
        for imp_obj, sgn in ((imp_l, 1.0), (imp_r, -1.0)):
            for f, ang in ((1, 0.0), (498, 0.0), (total_frames, sgn * 16.0 * 2.0 * math.pi)):
                imp_obj.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
                imp_obj.keyframe_insert(data_path="rotation_euler", frame=f)
            _set_interp(imp_obj, "LINEAR", "rotation_euler")

        # ---- D. Real Procedural SHCS Bolts Securing QuickDock, Cradle, Heatsink, Fan Frames & Shroud ----
        def _place_bolt(name: str, loc_xyz, axis_xyz, d_m: float, len_m: float, sf: int, ef: int, col, mat_key: str = "stainless", parent_obj=None, with_washer: bool = False):
            nonlocal bolt_count
            ax_v = Vector(axis_xyz).normalized()
            pt = Vector(loc_xyz)
            if with_washer:
                wo = _make_washer_mesh(f"W_{name}", d_m * 2.1, d_m * 1.06, d_m * 0.22, pcb_mats["stainless"])
                wo.location = pt
                wo.rotation_mode = "QUATERNION"
                wo.rotation_quaternion = _align_z_to(ax_v)
                col.objects.link(wo)
                wo.parent = parent_obj or rig_root
                _animate_slide(wo, max(1, sf - 3), min(ef - 4, sf + 7), ax_v * 0.036)
                pt = pt + ax_v * (d_m * 0.22)
            bo = _make_shcs_bolt(name, d_m, len_m, pcb_mats[mat_key])
            bo.location = pt
            bo.rotation_mode = "QUATERNION"
            bo.rotation_quaternion = _align_z_to(ax_v)
            col.objects.link(bo)
            bo.parent = parent_obj or rig_root
            _animate_bolt(bo, sf, ef, ax_v, approach_m=0.046, engage_m=0.0055, turns=4.5)
            bolt_count += 1

        # Stage 03: 4x M6 LSO QuickDock bolts
        for bi, (by, bz) in enumerate(((-0.085, 0.980), (0.085, 0.980), (-0.085, 1.002), (0.085, 1.002))):
            _place_bolt(f"BOLT_TS_LSO_Dock_M6_{bi+1}", (-0.101, by, bz), (1.0, 0.0, 0.0), 0.006, 0.020, 292 + bi * 2, 310 + bi * 2, st3_col, with_washer=True)

        # Stage 04: 4x M6 Battery Cradle bolts
        for bi, (by, bz) in enumerate(((-0.135, 0.968), (0.135, 0.968), (-0.135, 1.012), (0.135, 1.012))):
            _place_bolt(f"BOLT_TS_BatCradle_M6_{bi+1}", (-0.335, by, bz), (-1.0, 0.0, 0.0), 0.006, 0.020, 342 + bi * 2, 360 + bi * 2, st4_col, with_washer=True)

        # Stage 05: 4x M5 Heatsink bolts + 8x M4 Fan Frame bolts + 4x M4 Shroud Flange bolts
        for bi, (by, bz) in enumerate(((-0.084, 1.081), (0.084, 1.081), (-0.084, 1.249), (0.084, 1.249))):
            _place_bolt(f"BOLT_TS_Heatsink_M5_{bi+1}", (-0.395, by, bz), (-1.0, 0.0, 0.0), 0.005, 0.018, 448 + bi * 2, 466 + bi * 2, st5_col, with_washer=True)
        fan_bolt_i = 0
        for cy_f in (0.045, -0.045):
            for dy in (-0.03575, 0.03575):
                for dz in (-0.03575, 0.03575):
                    fan_bolt_i += 1
                    _place_bolt(
                        f"BOLT_TS_FanFrame_M4_{fan_bolt_i}",
                        (-0.435, cy_f + dy, 1.165 + dz),
                        (-1.0, 0.0, 0.0),
                        0.004,
                        0.018,
                        476 + fan_bolt_i * 2,
                        494 + fan_bolt_i * 2,
                        st5_col,
                        with_washer=True,
                    )
        for bi, (by, bz) in enumerate(((-0.104, 1.066), (0.104, 1.066), (-0.104, 1.264), (0.104, 1.264))):
            _place_bolt(f"BOLT_TS_Shroud_M4_{bi+1}", (-0.392, by, bz), (-1.0, 0.0, 0.0), 0.004, 0.014, 510 + bi * 2, 526 + bi * 2, st5_col)

        # ---- E. Ghost-Fade Cutaway on Touch-Safe Shroud during Macro 1 (Frames 926..990) ----
        if shroud_cutaway_mat is not None and shroud_cutaway_mat.node_tree is not None:
            bsdf = shroud_cutaway_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None and "Alpha" in bsdf.inputs:
                a_inp = bsdf.inputs["Alpha"]
                for fr, val in ((1, 1.0), (914, 1.0), (926, 0.06), (990, 0.06), (1004, 1.0), (total_frames, 1.0)):
                    a_inp.default_value = val
                    a_inp.keyframe_insert(data_path="default_value", frame=fr)

        # ---- F. 3-Axis Mechanical Sizing Macros (Waist ±30 mm, Thigh +45 mm, Shank +45 mm) ----
        def _key_loc(ro, keys):
            for f, xyz in keys:
                ro.location = Vector(xyz)
                ro.keyframe_insert(data_path="location", frame=f)
            _set_interp(ro, "BEZIER", "location")

        # MACRO 2 (1005..1092): Waist Width via External Dial + Sync TR12 Lead-Screw (±30 mm/side)
        if "TS_101F_Waist_External_DialKnob" in spin_objs:
            d_obj = spin_objs["TS_101F_Waist_External_DialKnob"]
            for f, ang in ((1, 0.0), (1018, 0.0), (1050, 6.0 * 2.0 * math.pi), (1062, 6.0 * 2.0 * math.pi), (1086, 0.0), (total_frames, 0.0)):
                d_obj.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
                d_obj.keyframe_insert(data_path="rotation_euler", frame=f)
            _set_interp(d_obj, "BEZIER", "rotation_euler")
        if "TS_101C_Waist_SyncLeadScrew_TR12" in spin_objs:
            s_obj = spin_objs["TS_101C_Waist_SyncLeadScrew_TR12"]
            for f, ang in ((1, 0.0), (1018, 0.0), (1050, 6.0 * 2.0 * math.pi), (1062, 6.0 * 2.0 * math.pi), (1086, 0.0), (total_frames, 0.0)):
                s_obj.rotation_euler = Euler((0.0, ang, 0.0), "XYZ")
                s_obj.keyframe_insert(data_path="rotation_euler", frame=f)
            _set_interp(s_obj, "BEZIER", "rotation_euler")

        _key_loc(rigs["waist_L"], [(1, (0, 0, 0)), (1018, (0, 0, 0)), (1050, (0, 0.030, 0)), (1062, (0, 0.030, 0)), (1086, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_loc(rigs["waist_R"], [(1, (0, 0, 0)), (1018, (0, 0, 0)), (1050, (0, -0.030, 0)), (1062, (0, -0.030, 0)), (1086, (0, 0, 0)), (total_frames, (0, 0, 0))])

        # MACRO 3 (1093..1176): Thigh Telescoping (+45 mm) & MACRO 4 (1177..1248): Shank Telescoping (+45 mm)
        _key_loc(rigs["thigh_ext_L"], [(1, (0, 0, 0)), (1112, (0, 0, 0)), (1134, (0, 0, -0.045)), (1148, (0, 0, -0.045)), (1170, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_loc(rigs["thigh_ext_R"], [(1, (0, 0, 0)), (1112, (0, 0, 0)), (1134, (0, 0, -0.045)), (1148, (0, 0, -0.045)), (1170, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_loc(rigs["shank_ext_L"], [(1, (0, 0, 0)), (1192, (0, 0, 0)), (1212, (0, 0, -0.045)), (1224, (0, 0, -0.045)), (1242, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _key_loc(rigs["shank_ext_R"], [(1, (0, 0, 0)), (1192, (0, 0, 0)), (1212, (0, 0, -0.045)), (1224, (0, 0, -0.045)), (1242, (0, 0, 0)), (total_frames, (0, 0, 0))])

        # Floor-contact compensation so footplates stay flush on Z=0.000 m during BOTH leg extensions!
        _key_loc(rig_root, [
            (1, (0, 0, 0)),
            (1112, (0, 0, 0)), (1134, (0, 0, 0.045)), (1148, (0, 0, 0.045)), (1170, (0, 0, 0)),
            (1192, (0, 0, 0)), (1212, (0, 0, 0.045)), (1224, (0, 0, 0.045)), (1242, (0, 0, 0)),
            (total_frames, (0, 0, 0)),
        ])

        # Animate 17-4PH detent pins pulling out, waiting for slide, and snapping back locked!
        for p_name, p_obj in pin_objs.items():
            sgn_y = 1.0 if p_name.endswith("_L") else -1.0
            if "Thigh_DetentPin" in p_name:
                pull = sgn_y * 0.022
                p_keys = [
                    (1102, (0, 0, 0)), (1112, (0, pull, 0)), (1134, (0, pull, 0)), (1142, (0, 0, 0)),
                    (1148, (0, 0, 0)), (1154, (0, pull, 0)), (1170, (0, pull, 0)), (1175, (0, 0, 0)),
                    (total_frames, (0, 0, 0)),
                ]
            else:
                pull = sgn_y * 0.020
                p_keys = [
                    (1184, (0, 0, 0)), (1192, (0, pull, 0)), (1212, (0, pull, 0)), (1218, (0, 0, 0)),
                    (1224, (0, 0, 0)), (1229, (0, pull, 0)), (1242, (0, pull, 0)), (1247, (0, 0, 0)),
                    (total_frames, (0, 0, 0)),
                ]
            for f, xyz in p_keys:
                p_obj.location = Vector(xyz)
                p_obj.keyframe_insert(data_path="location", frame=f)
            _set_interp(p_obj, "BEZIER", "location")

    # ------------------------------------------------------------------
    # Build REAL KiCad 10 .kicad_pcb boards with open mounting holes, F.Cu traces, vias & 3D footprints!
    # ------------------------------------------------------------------
    pcb_stats: Dict[str, Any] = {}
    for key, spec in prof["pcbs"].items():
        parsed = parse_kicad_pcb(pcb_dir / spec["file"])
        outline = parsed["outline"]
        t_m = float(spec["thickness_mm"]) * 0.001
        st_num = int(spec["stage"])
        st = st_by_num[st_num]
        col = stage_cols[st_num]
        rig_obj = rigs.get(spec.get("rig_group", "root"), rig_root)

        bm_sub = bmesh.new()
        if outline["shape"] == "annulus":
            _add_ring(bm_sub, outline["r_outer_mm"] * 0.001, outline["r_inner_mm"] * 0.001, t_m, segs=48)
            sub_mat = pcb_mats["fr4_teal"]
        else:
            w, h, cr = outline["width_mm"] * 0.001, outline["height_mm"] * 0.001, 0.003
            pts2d = [
                (cx_s + cr * math.cos(math.radians(a0 + s_i * 22.5)), cy_s + cr * math.sin(math.radians(a0 + s_i * 22.5)))
                for cx_s, cy_s, a0 in ((w * 0.5 - cr, h * 0.5 - cr, 0.0), (-w * 0.5 + cr, h * 0.5 - cr, 90.0), (-w * 0.5 + cr, -h * 0.5 + cr, 180.0), (w * 0.5 - cr, -h * 0.5 + cr, 270.0))
                for s_i in range(5)
            ]
            bot = [bm_sub.verts.new((x, y, -t_m * 0.5)) for x, y in pts2d]
            top = [bm_sub.verts.new((x, y, t_m * 0.5)) for x, y in pts2d]
            bm_sub.faces.new(list(reversed(bot)))
            bm_sub.faces.new(top)
            for k in range(len(pts2d)):
                kn = (k + 1) % len(pts2d)
                bm_sub.faces.new((bot[k], bot[kn], top[kn], top[k]))
            sub_mat = pcb_mats["fr4_green"]

        parent_obj = _finish_bm(bm_sub, spec["label"], sub_mat)
        parent_obj.location = Vector(spec["center_m"])
        parent_obj.rotation_euler = Euler([math.radians(a) for a in spec["euler_deg"]], "XYZ")
        col.objects.link(parent_obj)
        parent_obj.parent = rig_obj

        if parsed["mounting_holes_mm"]:
            bm_cut = bmesh.new()
            for mh in parsed["mounting_holes_mm"]:
                _add_cyl(bm_cut, 0.0016, t_m * 3.0, segs=16, center=(mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, 0.0))
            cutter = _finish_bm(bm_cut, f"_CUT_{key}", sub_mat)
            cutter.location = parent_obj.location.copy()
            cutter.rotation_euler = parent_obj.rotation_euler.copy()
            col.objects.link(cutter)
            cutter.parent = rig_obj
            bpy.context.view_layer.update()
            mod = parent_obj.modifiers.new(name="Drill_MH", type="BOOLEAN")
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

        def _gbm(mk: str):
            if mk not in batches:
                batches[mk] = bmesh.new()
            return batches[mk]

        z_top = t_m * 0.5
        bm_cu = _gbm("cu_trace")
        for x1, y1, x2, y2, w in parsed["traces_fcu"]:
            dx, dy = x2 - x1, y2 - y1
            sl = math.hypot(dx, dy)
            if sl < 1e-4:
                continue
            hw = max(w, 0.22) * 0.0005
            nx, ny = -dy / sl * hw, dx / sl * hw
            zt = z_top + 0.00009
            bm_cu.faces.new((
                bm_cu.verts.new((x1 * 0.001 + nx, y1 * 0.001 + ny, zt)),
                bm_cu.verts.new((x1 * 0.001 - nx, y1 * 0.001 - ny, zt)),
                bm_cu.verts.new((x2 * 0.001 - nx, y2 * 0.001 - ny, zt)),
                bm_cu.verts.new((x2 * 0.001 + nx, y2 * 0.001 + ny, zt)),
            ))

        bm_gold = _gbm("gold")
        for vx, vy, vs in parsed["vias"]:
            _add_cyl(bm_gold, max(vs, 0.55) * 0.0005, 0.00018, segs=6, center=(vx * 0.001, vy * 0.001, z_top + 0.00010))
        for mh in parsed["mounting_holes_mm"]:
            mx, my = mh["x_mm"] * 0.001, mh["y_mm"] * 0.001
            _add_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=18, center=(mx, my, z_top + 0.00012))
            _add_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=18, center=(mx, my, -z_top - 0.00012))

        for fp in parsed["footprints"]:
            pkg = fp["pkg"]
            kind = pkg["kind"]
            if kind in ("mounting_hole", "fiducial"):
                continue
            fx, fy = fp["x_mm"] * 0.001, fp["y_mm"] * 0.001
            ang = math.radians(fp["rot_deg"])
            ca, sa = math.cos(ang), math.sin(ang)
            mk = pkg.get("mat", "ic_dark")
            if kind == "ecap":
                hm = pkg["h_mm"] * 0.001
                _add_cyl(_gbm(mk), pkg["diam_mm"] * 0.0005, hm, segs=14, center=(fx, fy, z_top + hm * 0.5))
            else:
                sx, sy, hm = pkg.get("sx_mm", 2.0) * 0.001, pkg.get("sy_mm", 1.5) * 0.001, pkg.get("h_mm", 0.8) * 0.001
                bm_t = _gbm(mk)
                for v in bmesh.ops.create_cube(bm_t, size=1.0)["verts"]:
                    lx, ly, lz = v.co.x * sx, v.co.y * sy, v.co.z * hm
                    v.co.x, v.co.y, v.co.z = lx * ca - ly * sa + fx, lx * sa + ly * ca + fy, lz + z_top + hm * 0.5

        for mk, bm_t in batches.items():
            if len(bm_t.verts) == 0:
                bm_t.free()
                continue
            ch = _finish_bm(bm_t, f"{spec['label']}_{mk}", pcb_mats[mk], smooth=(mk == "ecap"))
            ch.parent = parent_obj
            col.objects.link(ch)

        sdir = Vector(spec["screw_dir"]).normalized()
        if is_ts and key == "joint_6l":
            p_start, p_end = 196, 212
        elif is_ts and key == "bms_4l":
            p_start, p_end = 368, 386
        elif is_ts and key == "hub_8l":
            p_start, p_end = 376, 394
        elif robot == "gaitlite_w1" and key == "mainboard_4l":
            p_start, p_end = 196, 218
        elif robot == "gaitlite_w1" and key == "bms_6s_4l":
            p_start, p_end = 314, 332
        else:
            p_start = int(st["start"]) + 16
            p_end = min(int(st["end"]) - 8, p_start + 22)
        _animate_slide(parent_obj, p_start, p_end, sdir * 0.068)

        # Real brass standoffs, stainless washers & M3/M2.5 spinning SHCS bolts at TRUE mounting holes (H1..H4)!
        if (is_ts or robot == "gaitlite_w1") and parsed["mounting_holes_mm"]:
            rot_mat = parent_obj.rotation_euler.to_matrix()
            so_len = float(spec.get("standoff_len_m", 0.0))
            bolt_d = 0.0025 if robot == "gaitlite_w1" else 0.003
            bolt_len = 0.006 if robot == "gaitlite_w1" else 0.010
            m_holes = [mh for mh in parsed["mounting_holes_mm"] if str(mh.get("ref", "")).startswith("H")] or parsed["mounting_holes_mm"]
            for idx, mh in enumerate(m_holes):
                wpt = parent_obj.location + rot_mat @ Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, z_top + 0.0003))
                if so_len > 0.0:
                    so_pt = parent_obj.location + rot_mat @ Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, -z_top - so_len * 0.5))
                    so_obj = _make_hex_standoff(f"SO_{key}_M3_{idx+1:02d}", 0.0055, so_len, 0.0032, pcb_mats["brass"])
                    so_obj.location = so_pt
                    so_obj.rotation_mode = "QUATERNION"
                    so_obj.rotation_quaternion = _align_z_to(sdir)
                    col.objects.link(so_obj)
                    so_obj.parent = rig_obj
                    _animate_slide(so_obj, p_start - 10 + (idx % 4), p_start - 1 + (idx % 4), sdir * 0.042)
                wo = _make_washer_mesh(f"W_{key}_M{25 if bolt_d < 0.003 else 3}_{idx+1:02d}", 0.0055 if bolt_d < 0.003 else 0.007, bolt_d + 0.0002, 0.0006, pcb_mats["stainless"])
                wo.location = wpt
                wo.rotation_mode = "QUATERNION"
                wo.rotation_quaternion = _align_z_to(sdir)
                col.objects.link(wo)
                wo.parent = rig_obj
                _animate_slide(wo, p_end - 4 + (idx % 5), p_end + 4 + (idx % 5), sdir * 0.036)
                bo = _make_shcs_bolt(f"BOLT_{key}_M{25 if bolt_d < 0.003 else 3}_{idx+1:02d}", bolt_d, bolt_len, pcb_mats["stainless"])
                bo.location = wpt + sdir * 0.0006
                bo.rotation_mode = "QUATERNION"
                bo.rotation_quaternion = _align_z_to(sdir)
                col.objects.link(bo)
                bo.parent = rig_obj
                _animate_bolt(bo, p_end - 2 + (idx % 5), min(int(st["end"]), p_end + 14 + (idx % 5)), sdir, approach_m=0.040, engage_m=0.0045, turns=4.0)
                bolt_count += 1

        pcb_stats[key] = {"footprints": parsed["footprint_count"], "traces_fcu": parsed["trace_count_fcu"], "vias": parsed["via_count"]}

    # Solo Window for TitanStride Hero Left Hip QDD (visible Act I 1..236, parked 237..559, docks Stage 06 560..586!)
    if is_ts:
        hero_rig = rigs["hero_qdd"]

        def _set_hero_solo(obj):
            if not obj.name.startswith(("RIG_", "MOD_")):
                obj.scale = (1.0, 1.0, 1.0)
                obj.keyframe_insert(data_path="scale", frame=1)
                obj.keyframe_insert(data_path="scale", frame=236)
                obj.scale = (0.0001, 0.0001, 0.0001)
                obj.keyframe_insert(data_path="scale", frame=237)
                obj.keyframe_insert(data_path="scale", frame=559)
                obj.scale = (1.0, 1.0, 1.0)
                obj.keyframe_insert(data_path="scale", frame=560)
                obj.keyframe_insert(data_path="scale", frame=total_frames)
                _set_interp(obj, "CONSTANT", "scale")
            for ch in obj.children:
                _set_hero_solo(ch)

        _set_hero_solo(hero_rig)
        hero_rig.location = Vector((0.0, 0.0, 0.0))
        hero_rig.keyframe_insert(data_path="location", frame=1)
        hero_rig.keyframe_insert(data_path="location", frame=559)
        hero_rig.location = Vector((0.0, 0.115, 0.0))
        hero_rig.keyframe_insert(data_path="location", frame=560)
        hero_rig.location = Vector((0.0, 0.0, 0.0))
        hero_rig.keyframe_insert(data_path="location", frame=586)
        hero_rig.keyframe_insert(data_path="location", frame=total_frames)
        for fc in _fcurves(hero_rig.animation_data):
            for kp in fc.keyframe_points:
                if kp.co[0] <= 559:
                    kp.interpolation = "CONSTANT"
                elif kp.co[0] < 586:
                    kp.interpolation = "EXPO"
                    if hasattr(kp, "easing"):
                        kp.easing = "EASE_OUT"
                else:
                    kp.interpolation = "CONSTANT"

    # Bilateral 48V / CAN-FD cable harnesses + 3D connector plugs
    def _add_cable(
        name: str,
        pts: List[Tuple[float, float, float]],
        r_m: float,
        mat_key: str,
        sf: int,
        ef: int,
        col,
        parent_obj=None,
        plug_a: str = "none",
        plug_b: str = "none",
    ):
        cd = bpy.data.curves.new(name=f"CRV_{name}", type="CURVE")
        cd.dimensions = "3D"
        cd.resolution_u = 8
        cd.bevel_depth = r_m
        cd.bevel_resolution = 4
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, pxyz in enumerate(pts):
            sp.points[i].co = (pxyz[0], pxyz[1], pxyz[2], 1.0)
        obj = bpy.data.objects.new(name, cd)
        obj.data.materials.append(pcb_mats[mat_key])
        col.objects.link(obj)
        obj.parent = parent_obj or rig_root
        _key_vis(obj, True, 1)
        _key_vis(obj, True, sf - 1)
        _key_vis(obj, False, sf)
        cd.bevel_factor_start = 0.0
        cd.bevel_factor_end = 0.02
        cd.keyframe_insert(data_path="bevel_factor_end", frame=sf)
        cd.bevel_factor_end = 1.0
        cd.keyframe_insert(data_path="bevel_factor_end", frame=ef)
        _set_curve_interp(cd, "BEZIER", "bevel_factor_end")
        _set_interp(obj, "CONSTANT", "hide_")

        for tag, pt_xyz, pk, pf in (("A", pts[0], plug_a, sf), ("B", pts[-1], plug_b, ef - 4)):
            if pk == "none":
                continue
            sx, sy, sz = (0.015, 0.010, 0.011) if "xt60" in pk else ((0.012, 0.009, 0.010) if "phoenix" in pk else (0.008, 0.006, 0.006))
            bm_p = bmesh.new()
            _add_box(bm_p, sx, sy, sz, center=pt_xyz)
            po = _finish_bm(bm_p, f"PLUG_{name}_{tag}", pcb_mats[pk], smooth=False)
            col.objects.link(po)
            po.parent = parent_obj or rig_root
            _animate_slide(po, max(1, pf), min(total_frames, pf + 8), Vector((0.0, 0.0, 0.018)))

    if robot == "gaitlite_w1":
        # ---- Procedural 6x 21700 Li-Ion Cylindrical Cells + 5 Nickel Series Busbars (Stage 04) ----
        mat_cell_blue = get_mat("gl_21700_wrap", (0.06, 0.38, 0.78, 1.0), metallic=0.35, rough=0.28)
        mat_cell_ring = get_mat("gl_21700_ring", (0.92, 0.94, 0.96, 1.0), metallic=0.04, rough=0.45)
        mat_nickel = get_mat("gl_nickel_bus", (0.84, 0.86, 0.90, 1.0), metallic=0.92, rough=0.22)
        cell_xs = (-0.05375, -0.03225, -0.01075, 0.01075, 0.03225, 0.05375)
        cell_y, cell_z = -0.1078, 0.0260
        for ci, cx_c in enumerate(cell_xs):
            bm_cb = bmesh.new()
            _add_cyl(bm_cb, 0.0102, 0.0685, segs=24, center=(cx_c, cell_y, cell_z), axis="Z")
            co = _finish_bm(bm_cb, f"GL_21700_Cell_{ci+1}", mat_cell_blue, smooth=True)
            stage_cols[4].objects.link(co)
            co.parent = rig_root
            _animate_slide(co, 272 + ci * 4, 286 + ci * 4, Vector((0.0, -0.075, 0.0)))

            bm_cr = bmesh.new()
            _add_ring(bm_cr, 0.0098, 0.0046, 0.0012, segs=20, center=(cx_c, cell_y, cell_z + 0.0344))
            ro = _finish_bm(bm_cr, f"GL_21700_Ring_{ci+1}", mat_cell_ring, smooth=True)
            stage_cols[4].objects.link(ro)
            ro.parent = rig_root
            _animate_slide(ro, 272 + ci * 4, 286 + ci * 4, Vector((0.0, -0.075, 0.0)))

            bm_cc = bmesh.new()
            _add_cyl(bm_cc, 0.0045, 0.0018, segs=18, center=(cx_c, cell_y, cell_z + 0.0351), axis="Z")
            _add_cyl(bm_cc, 0.0085, 0.0010, segs=18, center=(cx_c, cell_y, cell_z - 0.0345), axis="Z")
            to = _finish_bm(bm_cc, f"GL_21700_Cap_{ci+1}", pcb_mats["stainless"], smooth=True)
            stage_cols[4].objects.link(to)
            to.parent = rig_root
            _animate_slide(to, 272 + ci * 4, 286 + ci * 4, Vector((0.0, -0.075, 0.0)))

        # 5 bright nickel spot-welded 6S1P series bus strips
        bus_pairs = ((0, 1, 0.0608), (2, 3, 0.0608), (4, 5, 0.0608), (1, 2, -0.0088), (3, 4, -0.0088))
        for bi, (i0, i1, bz) in enumerate(bus_pairs):
            bm_nb = bmesh.new()
            mid_x = 0.5 * (cell_xs[i0] + cell_xs[i1])
            _add_box(bm_nb, 0.0310, 0.0110, 0.0012, center=(mid_x, cell_y, bz))
            bo_n = _finish_bm(bm_nb, f"GL_Nickel_Bus_{bi+1}", mat_nickel, smooth=False)
            stage_cols[4].objects.link(bo_n)
            bo_n.parent = rig_root
            _animate_slide(bo_n, 302 + bi * 2, 310 + bi * 2, Vector((0.0, -0.065, 0.0)))

        # ---- Animated X-Ray Cutaways on LW_108 Cassette & LW_104 Clamshell (Solid Opaque in Finale!) ----
        if gl_bat_cutaway_mat is not None and gl_bat_cutaway_mat.node_tree is not None:
            bsdf = gl_bat_cutaway_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None and "Alpha" in bsdf.inputs:
                a_inp = bsdf.inputs["Alpha"]
                for fr, val in ((1, 0.24), (466, 0.24), (478, 1.0), (total_frames, 1.0)):
                    a_inp.default_value = val
                    a_inp.keyframe_insert(data_path="default_value", frame=fr)
        if gl_shell_cutaway_mat is not None and gl_shell_cutaway_mat.node_tree is not None:
            bsdf = gl_shell_cutaway_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None and "Alpha" in bsdf.inputs:
                a_inp = bsdf.inputs["Alpha"]
                for fr, val in ((1, 1.0), (412, 1.0), (422, 0.20), (466, 0.20), (478, 1.0), (total_frames, 1.0)):
                    a_inp.default_value = val
                    a_inp.keyframe_insert(data_path="default_value", frame=fr)

        # ---- 13 Realistic Plugged Cable Harnesses ----
        # Stage 03: Lumbar TMP117 skin temperature probe -> GaitLite-4L Mainboard
        _add_cable("CBL_GL_TMP117_Skin", [(0.045, -0.066, 0.038), (0.048, -0.075, 0.048), (0.0505, -0.082, 0.0548)], 0.0018, "wire_orange", 228, 248, stage_cols[3], plug_b="jst_white")
        # Stage 04: 6S1P 21700 Cells -> GaitLite-BMS-6S-4L PCB
        _add_cable("CBL_GL_Cell_Pos", [(-0.0538, -0.108, 0.060), (-0.042, -0.118, 0.045), (-0.0245, -0.123, 0.025)], 0.0030, "wire_red", 328, 344, stage_cols[4], plug_b="phoenix_green")
        _add_cable("CBL_GL_Cell_Neg", [(0.0538, -0.108, -0.008), (0.015, -0.116, 0.002), (-0.018, -0.123, 0.019)], 0.0030, "wire_black", 331, 347, stage_cols[4], plug_b="phoenix_green")
        _add_cable("CBL_GL_Balance_7P", [(-0.032, -0.108, 0.061), (-0.025, -0.119, 0.054), (-0.020, -0.123, 0.0428)], 0.0022, "wire_orange", 334, 350, stage_cols[4], plug_b="jst_white")
        # Stage 05: Battery Pack -> Mainboard through LW_108B XT30 pass-through (visible in X-ray cutaway!)
        _add_cable("CBL_GL_Bat_XT30_Pos", [(0.0245, -0.124, 0.0183), (0.048, -0.113, 0.014), (0.052, -0.096, 0.012), (0.0606, -0.082, 0.009)], 0.0034, "wire_red", 424, 444, stage_cols[5], plug_a="xt60_yellow", plug_b="phoenix_green")
        _add_cable("CBL_GL_Bat_XT30_Neg", [(0.0245, -0.124, 0.0123), (0.044, -0.113, 0.010), (0.046, -0.096, 0.010), (0.055, -0.082, 0.006)], 0.0034, "wire_black", 428, 448, stage_cols[5], plug_a="xt60_yellow", plug_b="phoenix_green")
        _add_cable("CBL_GL_BMS_Host_CAN", [(0.022, -0.123, 0.0428), (0.038, -0.111, 0.028), (0.044, -0.096, 0.015), (0.0355, -0.082, -0.0005)], 0.0020, "wire_teal", 434, 456, stage_cols[5], plug_a="jst_white", plug_b="jst_white")
        # Stage 07: Bilateral 3-Phase U/V/W + AS5047P Encoder + Right Front HMI Pod clearing outer waist wings cleanly
        for side, sx in (("L", -1.0), ("R", 1.0)):
            _add_cable(f"CBL_GL_MotU_{side}", [(sx * 0.055, -0.082, 0.004), (sx * 0.120, -0.078, 0.016), (sx * 0.193, -0.076, 0.018), (sx * 0.200, -0.038, 0.012), (sx * 0.196, -0.008, 0.006)], 0.0026, "wire_red", 572, 594, stage_cols[7], plug_a="phoenix_green", plug_b="phoenix_green")
            _add_cable(f"CBL_GL_MotV_{side}", [(sx * 0.050, -0.082, 0.001), (sx * 0.120, -0.078, 0.012), (sx * 0.194, -0.076, 0.014), (sx * 0.201, -0.038, 0.008), (sx * 0.196, -0.008, 0.002)], 0.0024, "wire_orange", 576, 598, stage_cols[7])
            _add_cable(f"CBL_GL_MotW_{side}", [(sx * 0.045, -0.082, -0.002), (sx * 0.120, -0.078, 0.008), (sx * 0.195, -0.076, 0.010), (sx * 0.201, -0.038, 0.004), (sx * 0.196, -0.008, -0.002)], 0.0024, "wire_black", 580, 602, stage_cols[7])
            _add_cable(f"CBL_GL_Enc_{side}", [(sx * 0.035, -0.082, 0.048), (sx * 0.118, -0.078, 0.034), (sx * 0.193, -0.076, 0.032), (sx * 0.200, -0.036, 0.022), (sx * 0.196, -0.006, 0.014)], 0.0020, "wire_teal", 586, 608, stage_cols[7], plug_a="jst_white", plug_b="jst_white")
        _add_cable("CBL_GL_HMI_Pod_R", [(0.0495, -0.082, -0.0025), (0.115, -0.078, 0.038), (0.192, -0.074, 0.041), (0.198, -0.020, 0.042), (0.188, 0.012, 0.041)], 0.0018, "wire_teal", 594, 616, stage_cols[7], plug_a="jst_white", plug_b="jst_white")

        def _kr(ro, keys):
            for f, xyz in keys:
                ro.location = Vector(xyz)
                ro.keyframe_insert(data_path="location", frame=f)
            _set_interp(ro, "BEZIER", "location")

        # MACRO 1 (665..756): Waist Width ±18 mm & MACRO 2 (757..844): Thigh Telescoping -35 mm
        _kr(rigs["waist_L"], [(1, (0, 0, 0)), (680, (0, 0, 0)), (710, (-0.018, 0, 0)), (726, (-0.018, 0, 0)), (748, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _kr(rigs["waist_R"], [(1, (0, 0, 0)), (680, (0, 0, 0)), (710, (0.018, 0, 0)), (726, (0.018, 0, 0)), (748, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _kr(rigs["thigh_L"], [(1, (0, 0, 0)), (772, (0, 0, 0)), (800, (0, 0, -0.035)), (816, (0, 0, -0.035)), (836, (0, 0, 0)), (total_frames, (0, 0, 0))])
        _kr(rigs["thigh_R"], [(1, (0, 0, 0)), (772, (0, 0, 0)), (800, (0, 0, -0.035)), (816, (0, 0, -0.035)), (836, (0, 0, 0)), (total_frames, (0, 0, 0))])
    else:
        hero_rig = rigs["hero_qdd"]
        # Act I: 3-Phase U/V/W hollow-bore wires from star bus ring to Joint-6L PCB
        for ph_nm, mk, off_x, off_z, sf in (
            ("U", "wire_red", -0.010, 0.018, 210),
            ("V", "wire_orange", 0.0, 0.021, 214),
            ("W", "wire_teal", 0.010, 0.018, 218),
        ):
            _add_cable(
                f"CBL_TS_Hero_Ph{ph_nm}",
                [(off_x, 0.259, 0.920 + off_z), (off_x, 0.255, 0.920 + off_z + 0.008), (off_x, 0.2508, 0.920 + off_z + 0.012)],
                0.0022, mk, sf, sf + 10, stage_cols[2], parent_obj=hero_rig, plug_b="jst_white",
            )
        # Stage 04: Internal 48V XT60 battery-to-BMS, BMS-to-Hub power & CAN-FD harnesses
        _add_cable("CBL_TS_Bat_to_BMS_Pos", [(-0.335, -0.055, 1.075), (-0.348, -0.055, 1.080), (-0.358, -0.055, 1.095)], 0.0046, "wire_red", 400, 412, stage_cols[4], plug_a="xt60_yellow", plug_b="xt60_yellow")
        _add_cable("CBL_TS_Bat_to_BMS_Neg", [(-0.335, -0.035, 1.075), (-0.348, -0.035, 1.080), (-0.358, -0.035, 1.095)], 0.0046, "wire_black", 402, 414, stage_cols[4], plug_b="xt60_yellow")
        _add_cable("CBL_TS_BMS_to_Hub_48V", [(-0.360, 0.048, 1.132), (-0.364, 0.048, 1.168), (-0.360, 0.048, 1.196)], 0.0040, "wire_red", 406, 418, stage_cols[4], plug_a="phoenix_green", plug_b="phoenix_green")
        _add_cable("CBL_TS_BMS_to_Hub_CAN", [(-0.360, -0.018, 1.132), (-0.364, -0.018, 1.168), (-0.360, -0.018, 1.196)], 0.0022, "wire_teal", 409, 421, stage_cols[4], plug_a="jst_white", plug_b="jst_white")
        # Stage 05: Hub-to-Fan PWM control leads
        for side, cy_f in (("L", 0.045), ("R", -0.045)):
            _add_cable(f"CBL_TS_Fan_PWM_{side}", [(-0.362, cy_f, 1.215), (-0.398, cy_f, 1.215), (-0.422, cy_f, 1.198)], 0.0020, "wire_orange", 488, 502, stage_cols[5], plug_a="jst_white")
        # Stage 09: Bilateral 48V + CAN-FD leg harnesses routed cleanly around battery & behind detent pins!
        for side, s in (("L", 1.0), ("R", -1.0)):
            _add_cable(f"CBL_TS_48V_Hip_{side}", [(-0.34, s * 0.10, 1.058), (-0.31, s * 0.165, 1.038), (-0.18, s * 0.232, 1.015), (-0.04, s * 0.27, 0.96)], 0.0045, "wire_red", 864, 882, stage_cols[9], parent_obj=rig_root, plug_a="xt60_yellow", plug_b="phoenix_green")
            _add_cable(f"CBL_TS_48V_Thigh_{side}", [(-0.042, s * 0.34, 0.88), (-0.048, s * 0.345, 0.72), (-0.042, s * 0.33, 0.56)], 0.0042, "wire_red", 870, 886, stage_cols[9], parent_obj=rigs[f"waist_{side}"], plug_a="phoenix_green", plug_b="phoenix_green")
            _add_cable(f"CBL_TS_CAN_Thigh_{side}", [(-0.032, s * 0.34, 0.88), (-0.038, s * 0.345, 0.72), (-0.032, s * 0.33, 0.56)], 0.0028, "wire_teal", 874, 890, stage_cols[9], parent_obj=rigs[f"waist_{side}"], plug_a="jst_white", plug_b="jst_white")
            _add_cable(f"CBL_TS_48V_Shank_{side}", [(-0.042, s * 0.258, 0.46), (-0.046, s * 0.255, 0.29), (-0.040, s * 0.262, 0.12)], 0.0042, "wire_red", 878, 896, stage_cols[9], parent_obj=rigs[f"thigh_ext_{side}"], plug_a="phoenix_green", plug_b="phoenix_green")
            _add_cable(f"CBL_TS_CAN_Shank_{side}", [(-0.032, s * 0.258, 0.46), (-0.036, s * 0.255, 0.29), (-0.030, s * 0.262, 0.12)], 0.0028, "wire_teal", 882, 900, stage_cols[9], parent_obj=rigs[f"thigh_ext_{side}"], plug_a="jst_white", plug_b="jst_white")

    # Seamless Studio Floor + Glowing Cyan Rings + 3-Point Studio Lighting
    fz = float(prof["floor_z_m"])
    rcx, rcy = prof["ring_center"]
    rr1, rr2 = prof["ring_radii"]
    bm_fl = bmesh.new()
    _add_box(bm_fl, 22.0, 22.0, 0.012, center=(0.0, 0.0, fz - 0.006))
    studio_col.objects.link(_finish_bm(bm_fl, "STUDIO_Floor", get_mat("floor", (0.04, 0.05, 0.075, 1.0), metallic=0.08, rough=0.68)))
    bm_rg = bmesh.new()
    _add_ring(bm_rg, rr1, rr1 - 0.014, 0.002, segs=64, center=(rcx, rcy, fz + 0.001))
    _add_ring(bm_rg, rr2, rr2 - 0.009, 0.002, segs=64, center=(rcx, rcy, fz + 0.001))
    studio_col.objects.link(_finish_bm(bm_rg, "STUDIO_Floor_Rings", get_mat("floor_ring", (0.06, 0.62, 0.78, 1.0), metallic=0.2, rough=0.4, emission=(0.06, 0.58, 0.76, 1.0), em_strength=1.4)))

    def _add_light(name: str, loc, rot_deg, energy: float, size: float, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot_deg]
        studio_col.objects.link(lo)

    if robot == "gaitlite_w1":
        _add_light("KEY_Light", (0.95, -1.25, 0.85), (62.0, 0.0, 38.0), 72.0, 1.6, (1.0, 0.96, 0.91))
        _add_light("FILL_Light", (-1.05, -0.95, 0.45), (72.0, 0.0, -45.0), 38.0, 1.8, (0.78, 0.88, 1.0))
        _add_light("RIM_Light", (0.35, 1.15, 0.75), (58.0, 0.0, 162.0), 66.0, 1.3, (0.85, 0.93, 1.0))
    else:
        _add_light("KEY_Light", (2.2, -2.4, 2.3), (58.0, 0.0, 42.0), 118.0, 3.0, (1.0, 0.96, 0.91))
        _add_light("FILL_Light", (-2.4, -2.0, 1.6), (68.0, 0.0, -48.0), 52.0, 3.2, (0.78, 0.88, 1.0))
        _add_light("RIM_Light", (-2.0, 2.2, 2.2), (62.0, 0.0, -138.0), 84.0, 2.6, (0.85, 0.93, 1.0))
        # Controlled rear fill for the 200W cooling bay, real KiCad PCBs & 7-blade impellers
        _add_light("REAR_FAN_Light", (-1.55, 0.45, 1.48), (66.0, 0.0, -72.0), 22.0, 1.4, (0.88, 0.94, 1.0))

    cam_target = bpy.data.objects.new("CAM_Target", None)
    studio_col.objects.link(cam_target)
    cam_data = bpy.data.cameras.new("HERO_Camera")
    cam_data.lens, cam_data.clip_start, cam_data.clip_end = 36.0, 0.01, 45.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new("HERO_Camera", cam_data)
    studio_col.objects.link(cam_obj)
    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target, trk.track_axis, trk.up_axis = cam_target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = cam_obj

    if robot == "gaitlite_w1":
        target_keys = [
            (1, 0.205, 0.0, 0.0), (168, 0.205, 0.0, 0.0),
            # Stage 03: Spine Arch, TMP117 Probe & Mainboard PCB
            (172, 0.0, -0.072, 0.026), (268, 0.0, -0.078, 0.026),
            # Stage 04: 6x 21700 Cells, Nickel Busbars, BMS-6S PCB & Graphite Pack
            (272, 0.0, -0.114, 0.026), (380, 0.0, -0.118, 0.026),
            # Stage 05: XT30/BMS Cable Harness Cutaway & Clamshell
            (386, 0.028, -0.104, 0.022), (466, 0.028, -0.104, 0.022), (480, 0.0, -0.095, 0.026),
            # Stage 06: Waist Wings, AP Sliders, HMI Pod & Quick-Release Belt
            (488, 0.0, -0.01, 0.01), (564, 0.0, -0.01, 0.01),
            # Stage 07: Wing Cable Closeup -> Full Legs & Paddles
            (572, 0.145, -0.048, 0.018), (618, 0.145, -0.048, 0.018), (664, 0.0, 0.0, -0.11),
            # Stage 08: MACRO 1 Waist Width
            (680, 0.0, -0.02, 0.01), (756, 0.0, -0.02, 0.01),
            # Stage 09: MACRO 2 Thigh Telescoping
            (772, 0.232, 0.0, -0.19), (844, 0.232, 0.0, -0.19),
            # Stage 10: 360° Solid Hero Orbit
            (860, 0.0, 0.0, -0.11), (960, 0.0, 0.0, -0.11),
        ]
        orbit_keys = [
            (1, 0.36, -0.18, 0.06), (68, 0.34, -0.20, 0.08), (152, 0.38, -0.18, 0.06),
            # Stage 03: Rear 3/4 closeup on GaitLite-4L Mainboard + 4x M2.5 bolts
            (172, 0.16, -0.34, 0.10), (246, 0.10, -0.32, 0.08), (268, -0.12, -0.34, 0.10),
            # Stage 04: Hero sweep on 6x blue 21700 cells, nickel busbars, BMS-6S PCB & pack
            (272, 0.18, -0.38, 0.14), (332, -0.12, -0.36, 0.10), (366, 0.14, -0.36, 0.12), (380, 0.18, -0.38, 0.13),
            # Stage 05: XT30 + BMS CAN harness cutaway closeup -> solid clamshell
            (388, 0.20, -0.34, 0.11), (444, 0.22, -0.30, 0.09), (466, 0.20, -0.32, 0.10), (480, 0.26, -0.44, 0.14),
            # Stage 06: Waist wings, belt & HMI pod
            (488, 0.38, -0.56, 0.16), (564, 0.42, -0.58, 0.15),
            # Stage 07: Rear-right waist wing cable closeup -> full robot
            (572, 0.32, -0.28, 0.10), (610, 0.30, -0.26, 0.09), (664, 0.62, -0.68, 0.08),
            # Stage 08: MACRO 1 Waist Width
            (680, 0.28, -0.44, 0.18), (718, 0.24, -0.42, 0.18), (756, -0.22, -0.44, 0.18),
            # Stage 09: MACRO 2 Thigh Telescoping
            (772, 0.48, -0.22, -0.14), (844, 0.46, -0.24, -0.15),
        ]
        for k in range(1, 13):
            fk = 844 + int(round(k * (960 - 844) / 12.0))
            ang = math.radians(-125.0 + k * 30.0)
            z_a = 0.14 + 0.18 * math.sin(math.pi * (k / 12.0))
            orbit_keys.append((fk, round(1.18 * math.cos(ang), 3), round(1.18 * math.sin(ang), 3), round(z_a, 3)))
    else:
        target_keys = [
            # Act I: Solo Hero Heavy O126 QDD bench
            (1, 0.0, 0.285, 0.920),
            (128, 0.0, 0.295, 0.920),
            (196, 0.0, 0.298, 0.920),
            (236, 0.0, 0.268, 0.920),
            # Stage 03: Pelvis, Spine Rails & LSO
            (242, -0.11, 0.0, 1.09),
            (328, -0.11, 0.0, 1.09),
            # Stage 04: Battery & Real KiCad Hub-8L / BMS-4L PCBs
            (336, -0.34, 0.0, 1.15),
            (436, -0.35, 0.0, 1.16),
            # Stage 05: 200W Heatsink, Stationary Fan Frames & 7-Blade Impellers
            (446, -0.422, 0.0, 1.165),
            (518, -0.422, 0.0, 1.165),
            (544, -0.22, 0.0, 1.28),
            # Stages 06-09: Full bilateral robot assembly
            (562, 0.0, 0.10, 0.94),
            (636, 0.0, -0.10, 0.92),
            (728, 0.0, 0.08, 0.72),
            (820, 0.0, 0.06, 0.44),
            (904, 0.0, 0.04, 0.26),
            # MACRO 1: Rear 200W cooling bay (ghosted shroud -> stationary frames + spinning blades!)
            (920, -0.422, 0.0, 1.165),
            (996, -0.422, 0.0, 1.165),
            # MACRO 2: Waist Width Adjuster (external top dial, rear window lead-screw & ±30 mm wings!)
            (1018, -0.145, 0.0, 1.015),
            (1086, -0.145, 0.0, 1.015),
            # MACRO 3: Left Thigh 2-piece telescoping spar & 17-4PH detent pin (+45 mm!)
            (1106, 0.0, 0.342, 0.695),
            (1170, 0.0, 0.342, 0.695),
            # MACRO 4: Left Shank 2-piece telescoping spar & 17-4PH detent pin (+45 mm!)
            (1188, 0.0, 0.246, 0.295),
            (1242, 0.0, 0.246, 0.295),
            # Finale: 360° Hero Orbit
            (1258, -0.08, 0.0, 0.72),
            (1320, -0.08, 0.0, 0.72),
        ]
        orbit_keys = [
            # Act I BLDC (outboard +Y hero angle, seeing 18 teeth, 216 copper turns & 20 N/S magnets!)
            (1, 0.24, 0.50, 1.00),
            (62, 0.22, 0.54, 1.01),
            (112, 0.27, 0.58, 1.02),
            (128, 0.25, 0.56, 1.00),
            # Act I Stage 02: Wolfrom gears, RB8016 rollers, finned housing & Joint-6L PCB
            (166, 0.24, 0.54, 1.00),
            (196, 0.22, 0.52, 0.99),
            (218, 0.22, 0.02, 0.99),
            (236, 0.24, 0.02, 0.98),
            # Stage 03: Pelvis & LSO
            (244, 0.95, -1.08, 1.38),
            (328, 0.88, 0.96, 1.32),
            # Stage 04: Rear Hub-8L & BMS-4L PCBs close-up
            (338, -0.96, -0.44, 1.24),
            (402, -0.82, -0.18, 1.20),
            (436, -0.86, 0.26, 1.20),
            # Stage 05: Stationary IP68 Fan Frames + 7-Blade Impellers + Handlebar/E-Stop
            (450, -0.86, -0.26, 1.22),
            (494, -0.78, -0.14, 1.19),
            (516, -0.86, 0.28, 1.24),
            (544, -0.92, 0.62, 1.62),
            # Stages 06-09: Full bilateral assembly
            (562, 0.86, 1.08, 1.18),
            (636, 0.88, -1.10, 1.16),
            (728, 1.24, -1.06, 0.98),
            (820, 1.18, 1.12, 0.72),
            (904, 1.28, -1.10, 0.54),
            # MACRO 1: Dead-center rear macro of stationary square fan frames & spinning blades
            (920, -0.78, -0.14, 1.20),
            (956, -0.74, -0.04, 1.18),
            (996, -0.78, 0.14, 1.18),
            # MACRO 2: Front-top 3/4 view showing amber external waist dial, lock knobs & BOTH wings!
            (1018, 0.56, -0.44, 1.38),
            (1054, 0.62, 0.06, 1.36),
            (1086, 0.56, 0.44, 1.38),
            # MACRO 3: Close-up lateral 3/4 of Left Thigh telescoping spar & red 17-4PH pin (glare-free!)
            (1106, 0.40, 0.72, 0.74),
            (1136, 0.38, 0.69, 0.71),
            (1170, 0.40, 0.72, 0.74),
            # MACRO 4: Close-up lateral 3/4 of Left Shank telescoping spar & unobstructed red 17-4PH pin
            (1188, 0.36, 0.62, 0.34),
            (1214, 0.34, 0.58, 0.32),
            (1242, 0.36, 0.62, 0.34),
        ]
        for k in range(1, 13):
            fk = 1248 + int(round(k * (1320 - 1248) / 12.0))
            ang = math.radians(-35.0 + k * 30.0)
            z_a = 1.05 + 0.34 * math.sin(math.pi * (k / 12.0))
            orbit_keys.append((fk, round(-0.08 + 2.95 * math.cos(ang), 3), round(2.95 * math.sin(ang), 3), round(z_a, 3)))

    for f, tx, ty, tz in target_keys:
        cam_target.location = (tx, ty, tz)
        cam_target.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_target, "BEZIER", "location")
    for f, cx, cy, cz in orbit_keys:
        cam_obj.location = (cx, cy, cz)
        cam_obj.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_obj, "BEZIER", "location")

    # Razor-sharp close-plane camera-parented HUD (opaque dark slate for 100% contrast!)
    hud_s = 0.125
    bm_hud = bmesh.new()
    _add_box(bm_hud, 0.32 * hud_s, 0.0148 * hud_s, 0.0008 * hud_s)
    hud_bar = _finish_bm(bm_hud, "HUD_Banner_Bar", get_mat("hud_bg", (0.015, 0.022, 0.042, 1.0), metallic=0.0, rough=0.95, alpha=1.0))
    hud_bar.parent = cam_obj
    hud_bar.location = (0.0, -0.090 * hud_s, -0.36 * hud_s)
    studio_col.objects.link(hud_bar)

    hud_txt_mat = get_mat("hud_text", (0.94, 0.97, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.94, 0.97, 1.0, 1.0), em_strength=1.6)
    for ev_i, ev in enumerate(prof["hud_events"]):
        ft = bpy.data.curves.new(name=f"HUD_TXT_{ev_i+1:02d}", type="FONT")
        ft.body = ev["text"]
        ft.size = 0.0061 * hud_s
        ft.align_x = "CENTER"
        ft.align_y = "CENTER"
        tobj = bpy.data.objects.new(f"HUD_TXT_{ev_i+1:02d}", ft)
        tobj.data.materials.append(hud_txt_mat)
        tobj.parent = cam_obj
        tobj.location = (0.0, -0.090 * hud_s, -0.356 * hud_s)
        studio_col.objects.link(tobj)
        if ev["start"] > 1:
            _key_vis(tobj, True, 1)
            _key_vis(tobj, True, ev["start"] - 1)
        _key_vis(tobj, False, ev["start"])
        if ev["end"] < total_frames:
            _key_vis(tobj, True, ev["end"] + 1)
        _set_interp(tobj, "CONSTANT", "hide_")

    # Save manifest
    manifest = build_robot_manifest(robot=robot, fps=fps, pcb_dir=pcb_dir)
    manifest["real_brep_solids"] = brep_data["solid_count"]
    manifest["animated_bolts"] = bolt_count
    manifest_path = out_dir / prof["manifest_name"]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    result: Dict[str, Any] = {
        "robot": robot,
        "out_dir": str(out_dir),
        "manifest_path": str(manifest_path),
        "real_brep_solids": brep_data["solid_count"],
        "real_kicad_pcbs": pcb_stats,
        "animated_bolts": bolt_count,
        "total_frames": total_frames,
    }

    if qa_frames:
        qa_paths = []
        for fr in qa_frames:
            fr_i = max(1, min(total_frames, int(fr)))
            scene.frame_set(fr_i)
            qp = out_dir / f"qa_frame_{fr_i:04d}.png"
            scene.render.filepath = str(qp)
            bpy.ops.render.render(write_still=True)
            qa_paths.append(str(qp))
        result["qa_frames"] = qa_paths

    ffmpeg_bin = shutil.which("ffmpeg")
    if render_keyframes:
        kf_dir = out_dir / f"kf_tmp_{robot}"
        kf_dir.mkdir(parents=True, exist_ok=True)
        kp_list = []
        for idx, fr in enumerate(prof["sheet_frames"]):
            scene.frame_set(fr)
            kp = kf_dir / f"st_{idx+1:02d}.png"
            scene.render.filepath = str(kp)
            bpy.ops.render.render(write_still=True)
            kp_list.append(kp)
        if ffmpeg_bin and len(kp_list) == 9:
            sheet_png = out_dir / prof["sheet_name"]
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-pattern_type", "glob", "-i", str(kf_dir / "st_*.png"),
                "-filter_complex", "scale=480:270,tile=3x3:margin=6:padding=6:color=0x0b0f18",
                str(sheet_png),
            ], check=True)
            result["contact_sheet_png"] = str(sheet_png)
        shutil.rmtree(kf_dir, ignore_errors=True)

    if render_video:
        frames_dir = out_dir / f"frames_tmp_{robot}"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.resolution_x = min(int(res_x), 960)
        scene.render.resolution_y = min(int(res_y), 540)
        for f in range(1, total_frames + 1):
            scene.frame_set(f)
            scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        if ffmpeg_bin:
            mp4_path = out_dir / prof["mp4_name"]
            gif_path = out_dir / prof["gif_name"]
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)), "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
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
    p = argparse.ArgumentParser(description="Multi-robot commercial 3D assembly animator (GaitLite-W1 & TitanStride-H48).")
    p.add_argument("--robot", choices=tuple(list(ROBOT_PROFILES.keys()) + list(ROBOT_ALIASES.keys())), required=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--out", default="")
    p.add_argument("--export-brep-cache", default="")
    p.add_argument("--brep-cache", default="")
    p.add_argument("--out-dir", default="")
    p.add_argument("--render-keyframes", action="store_true")
    p.add_argument("--render-video", action="store_true")
    p.add_argument("--qa-frames", default="", help="Comma-separated frame indices to render as full QA stills.")
    p.add_argument("--fps", type=int, default=DEFAULT_FPS)
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    p.add_argument("--samples", type=int, default=8)
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args(sys.argv[1:])
    robot_key = ROBOT_ALIASES.get(args.robot, args.robot)
    prof = ROBOT_PROFILES[robot_key]
    if args.export_brep_cache:
        print(json.dumps(export_robot_brep_cache(robot_key, pathlib.Path(args.export_brep_cache)), indent=2))
        return
    if args.dry_run:
        m = build_robot_manifest(robot_key, fps=args.fps)
        if args.out:
            op = pathlib.Path(args.out)
            op.parent.mkdir(parents=True, exist_ok=True)
            op.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Wrote {robot_key} manifest to {op}")
        else:
            print(json.dumps(m["totals"], indent=2))
        return
    if not args.brep_cache:
        raise SystemExit("Provide --brep-cache <path> (generated with --export-brep-cache).")
    qa_list = [int(x.strip()) for x in args.qa_frames.split(",") if x.strip()] if args.qa_frames else None
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else (_repo_root() / prof["default_out_dir"])
    res = generate_robot_in_blender(
        robot=robot_key,
        brep_cache_path=pathlib.Path(args.brep_cache),
        out_dir=out_dir,
        fps=args.fps,
        render_keyframes=args.render_keyframes,
        render_video=args.render_video,
        res_x=args.res_x,
        res_y=args.res_y,
        samples=args.samples,
        qa_frames=qa_list,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
