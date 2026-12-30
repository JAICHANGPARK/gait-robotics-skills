#!/usr/bin/env python3
"""Real-CAD & Real-KiCad Blender 5.3.1 13-stage full-robot exoskeleton assembly animator.

Combines:
  1) Real ``EXO-12DOF`` B-Rep hardware solids from ``asm100_pelvis_chassis_shell.py``
     (CNC Al 7075 truss spine, HIWIN HGR15R rails & HGW15CC carriages, width arms,
     forward hip C-arches, dark charcoal 15S4P LiFePO4 battery cassette, E-stop,
     internal Ti tie-bars & BWS gussets, grab handles, BWS D-rings, sculpted IP54 shell)
     + mated ``asm200_qdd_joint_actuator.py`` (24-fin housing, 18-slot copper stator,
     Wolfrom 2-stage involute gears, RB9016 CRB, 48V brake)
     + full bilateral Stage 12 lower limbs (``asm200``, ``asm200b``, ``asm300``,
     ``asm400``, ``asm500``, gimbals ``GMB_271/272/273``).
  2) Real OpenCASCADE drilled screw/bolt through-holes & clearance bores on structural
     frames/brackets/shell/QDD housings + real Blender BOOLEAN open Ø3.2 mm holes and
     hollow annular ENIG gold rings at ``H1..H4`` on ALL 3 KiCad 10 PCBs.
  3) Real routed KiCad 10 ``.kicad_pcb`` boards parsed directly (pure stdlib):
     - ``gait_exo_pelvic_hub_8l.kicad_pcb`` (136x96 R3, 246 FPs, 1,908+ F.Cu traces)
     - ``gait_exo_joint_ring_6l.kicad_pcb`` (OD 94 / ID 26, 148 FPs, 1,121+ F.Cu traces)
     - ``gait_exo_bms_charger_4l.kicad_pcb`` (124x76 R3, 158 FPs, 949+ F.Cu traces)
  4) Stage 9 color-coded 3D cable harnesses & snap-in plugs connecting EXACT parsed
     KiCad connector sockets (48V main XT60, 58.4V charge XT60, 15S balance ribbons,
     BMS CAN-FD, E-Stop/STO, HMI LED, Right Hip 48V + teal CAN-FD, 3-phase U/V/W,
     brake lead) + bilateral leg cables in Stage 12.
  5) Stage 11 dedicated close-up of Therapist Grab Handles & BWS D-Ring assembly
     (internal tie-bars/gussets pre-installed in Stage 7 before the shell closes).
  6) Stage 13 live sizing-adjustment motions (HIWIN waist width slide ±32/-18 mm +
     thigh +50 mm / shank +45 mm telescoping with root lifted +95 mm so AFO soles
     stay planted on Z=-0.900 m floor) + 360° full-robot turntable showcase.
  7) Camera-parented dark HUD caption bar + crisp FONT labels (no ffmpeg drawtext).

Pure Python 3 stdlib at module top level so ``--dry-run`` and CI unit tests
run without Blender or build123d. ``build123d``, ``bpy``, ``bmesh``, and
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
    {"stage": 1, "name": "CNC Spine, Lumbar Shell & Skin Probes", "start": 1, "end": 28},
    {"stage": 2, "name": "HIWIN HGR15R Rails & 16x M4 Bolts", "start": 29, "end": 58},
    {"stage": 3, "name": "Carriages, Width Arms, C-Arches & Nuts", "start": 59, "end": 88},
    {"stage": 4, "name": "Hip Flanges, AP Sliders & 12x M6 Bolts", "start": 89, "end": 116},
    {"stage": 5, "name": "QDD Actuator Core, Stator, Gears & CRB", "start": 117, "end": 148},
    {"stage": 6, "name": "Output Flange, Real JointRing-6L & Shroud", "start": 149, "end": 174},
    {"stage": 7, "name": "Battery, Tie-Bars, Gussets & Standoffs", "start": 175, "end": 204},
    {"stage": 8, "name": "Real KiCad PelvicHub-8L & BMS-Charger-4L", "start": 205, "end": 236},
    {"stage": 9, "name": "Color-Coded 3D Cable Harnesses & Plugs", "start": 237, "end": 288},
    {"stage": 10, "name": "EPDM O-Ring, Sculpted Shell & Top E-Stop", "start": 289, "end": 322},
    {"stage": 11, "name": "Grab Handles & BWS D-Rings (Close-Up)", "start": 323, "end": 376},
    {"stage": 12, "name": "Full Bilateral EXO-12DOF Lower Limbs", "start": 377, "end": 448},
    {"stage": 13, "name": "Live Sizing Demo & 360° Turntable", "start": 449, "end": 648},
]

STAGE_HUD_EVENTS: List[Dict[str, Any]] = [
    {"start": 1, "end": 28, "text": "01 / 13  CNC Al7075 Spine, Lumbar Shell & Skin Probes"},
    {"start": 29, "end": 58, "text": "02 / 13  HIWIN HGR15R Dual Rails + 16x M4 Bolts (Drilled Holes)"},
    {"start": 59, "end": 88, "text": "03 / 13  HGW15CC Carriages, Width Arms, C-Arches & Rear Hex Nuts"},
    {"start": 89, "end": 116, "text": "04 / 13  Hip PCD68 Flanges, AP Sliders & 12x M6 Bolts"},
    {"start": 117, "end": 148, "text": "05 / 13  Right Hip QDD Actuator: Stator, Wolfrom Gears & CRB"},
    {"start": 149, "end": 174, "text": "06 / 13  Output Flange, Real JointRing-6L PCB & Shroud Bolts"},
    {"start": 175, "end": 204, "text": "07 / 13  15S4P Battery, Internal Tie-Bars & BWS Gussets + Bolts"},
    {"start": 205, "end": 236, "text": "08 / 13  Real KiCad PelvicHub-8L & BMS-Charger-4L (Open H1-H4)"},
    {"start": 237, "end": 288, "text": "09 / 13  Color-Coded 3D Cable Harnesses & Snap-In Plugs"},
    {"start": 289, "end": 322, "text": "10 / 13  Cooling Duct, LED Bar, Translucent Shell & E-Stop"},
    {"start": 323, "end": 376, "text": "11 / 13  Therapist Grab Handles & BWS D-Rings (Close-Up)"},
    {"start": 377, "end": 448, "text": "12 / 13  Full Bilateral EXO-12DOF Lower Limbs & Leg Cables"},
    {"start": 449, "end": 488, "text": "13A / 13  Waist Width Adjustment: HIWIN Slide (+64 / -36 mm)"},
    {"start": 489, "end": 542, "text": "13B / 13  Thigh (+50 mm) & Shank (+45 mm) Telescoping (Planted)"},
    {"start": 543, "end": 648, "text": "13C / 13  Full EXO-12DOF Assembled Showcase (360° Turntable)"},
]

TOTAL_FRAMES = 648
DEFAULT_FPS = 24
FLOOR_Z_M = -0.900

# Placeholders replaced 1:1 by real parsed KiCad 10 .kicad_pcb 3D boards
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

# Declarative cable harness specs (resolved against exact parsed KiCad sockets!)
CABLE_HARNESS_SPECS: List[Dict[str, Any]] = [
    {"name": "CBL_48V_Main_Pos", "color_key": "wire_red", "radius_m": 0.0024, "plug_a": "xt60_yellow", "plug_b": "xt60_yellow", "route": "bat_to_hub_pos", "stage": 9},
    {"name": "CBL_48V_Main_Neg", "color_key": "wire_black", "radius_m": 0.0024, "plug_a": "none", "plug_b": "none", "route": "bat_to_hub_neg", "stage": 9},
    {"name": "CBL_58V_Charge_Pos", "color_key": "wire_orange", "radius_m": 0.0020, "plug_a": "xt60_yellow", "plug_b": "phoenix_green", "route": "chg_to_bms_pos", "stage": 9},
    {"name": "CBL_58V_Charge_Neg", "color_key": "wire_black", "radius_m": 0.0020, "plug_a": "none", "plug_b": "none", "route": "chg_to_bms_neg", "stage": 9},
    {"name": "CBL_15S_Balance_A", "color_key": "wire_ribbon", "radius_m": 0.0017, "plug_a": "jst_white", "plug_b": "none", "route": "bal_a", "stage": 9},
    {"name": "CBL_15S_Balance_B", "color_key": "wire_ribbon", "radius_m": 0.0017, "plug_a": "jst_white", "plug_b": "none", "route": "bal_b", "stage": 9},
    {"name": "CBL_BMS_CAN_FD", "color_key": "wire_teal", "radius_m": 0.0015, "plug_a": "jst_white", "plug_b": "jst_white", "route": "bms_can", "stage": 9},
    {"name": "CBL_EStop_STO", "color_key": "wire_yellow", "radius_m": 0.0016, "plug_a": "jst_white", "plug_b": "none", "route": "estop_sto", "stage": 9},
    {"name": "CBL_HMI_LED", "color_key": "wire_cyan", "radius_m": 0.0013, "plug_a": "jst_white", "plug_b": "none", "route": "hmi_led", "stage": 9},
    {"name": "CBL_HipR_48V_Pos", "color_key": "wire_red", "radius_m": 0.0022, "plug_a": "phoenix_green", "plug_b": "none", "route": "hipr_pwr_pos", "stage": 9},
    {"name": "CBL_HipR_48V_Neg", "color_key": "wire_black", "radius_m": 0.0022, "plug_a": "none", "plug_b": "none", "route": "hipr_pwr_neg", "stage": 9},
    {"name": "CBL_HipR_CAN_FD", "color_key": "wire_teal", "radius_m": 0.0018, "plug_a": "jst_white", "plug_b": "jst_white", "route": "hipr_can", "stage": 9},
    {"name": "CBL_HipR_Phase_U", "color_key": "wire_red", "radius_m": 0.0016, "plug_a": "phoenix_green", "plug_b": "none", "route": "phase_u", "stage": 9},
    {"name": "CBL_HipR_Phase_V", "color_key": "wire_yellow", "radius_m": 0.0016, "plug_a": "none", "plug_b": "none", "route": "phase_v", "stage": 9},
    {"name": "CBL_HipR_Phase_W", "color_key": "wire_blue", "radius_m": 0.0016, "plug_a": "none", "plug_b": "none", "route": "phase_w", "stage": 9},
    {"name": "CBL_HipR_Brake_48V", "color_key": "wire_orange", "radius_m": 0.0012, "plug_a": "jst_white", "plug_b": "none", "route": "brake_r", "stage": 9},
]

SIZING_MOTIONS_SPEC: Dict[str, Any] = {
    "waist_width_slide_mm": {"start": 449, "peak_wide": 466, "peak_narrow": 479, "reset": 488, "wide_each_side_mm": 32.0, "narrow_each_side_mm": -18.0},
    "thigh_shank_telescope_mm": {"start": 489, "hold_start": 509, "hold_end": 524, "reset": 542, "thigh_ext_mm": 50.0, "shank_ext_mm": 45.0, "root_lift_mm": 95.0, "floor_z_mm": -900.0},
    "turntable_360": {"start": 543, "end": 648},
}


def _default_repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[3]


def _default_pcb_dir() -> pathlib.Path:
    return _default_repo_root() / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"


def _default_brep_dir() -> pathlib.Path:
    return _default_repo_root() / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"


def _classify_kicad_footprint(fp_name: str, ref: str, val: str, bw_mm: float, bh_mm: float) -> Dict[str, Any]:
    """Classify a KiCad footprint into a realistic 3D package bucket & dimensions (mm)."""
    fn = fp_name.lower()
    rn = ref.upper()
    vn = val.upper()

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
    if "jst_gh" in fn or "jst_xh" in fn or "jst_" in fn:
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
            "ref": ref,
            "val": val,
            "fp": fp_name,
            "layer": layer,
            "x_mm": round(lx, 3),
            "y_mm": round(ly, 3),
            "rot_deg": round(frot, 2),
            "bw_mm": round(bw, 3),
            "bh_mm": round(bh, 3),
            "pads": pad_list if info["kind"] != "mounting_hole" else [],
            "pkg": info,
        })

    return {
        "name": pcb_path.stem,
        "path": pcb_path.name,
        "outline": outline,
        "thickness_mm": 2.2 if "8l" in pcb_path.name else 1.6,
        "mounting_holes_mm": mounting_holes_mm,
        "key_connectors_mm": key_connectors_mm,
        "trace_count_fcu": len(traces_fcu),
        "via_count": len(vias),
        "footprint_count": len(footprints),
        "traces_fcu": traces_fcu,
        "vias": vias,
        "footprints": footprints,
    }


def _classify_brep_part(label: str) -> Tuple[int, str, Optional[str], str]:
    """Map real EXO-12DOF B-Rep solid labels to (stage 1..13, role, screw_hint, rig_group)."""
    lb = label
    # Determine sizing rig group for Stage 13 live width adjustment
    rig_group = "root"
    if any(k in lb for k in (
        "PEL_105_HGW15CC_Carriage_-1", "PEL_102_Width_Arm_L", "PEL_102B_Forward_Hip_CArch_L",
        "PEL_106_Split_Collar_L", "PEL_107_Width_Cam_Lever_L",
        "PEL_103_Hip_Flange_PCD68_L", "PEL_103B_AP_Slider_L", "PEL_103C_Abd_Clevis_L",
        "FST_P16_CArch_Elbow_M6_L", "FST_P01_Hip_M6_L",
    )):
        rig_group = "pelvis_L"
    elif any(k in lb for k in (
        "PEL_105_HGW15CC_Carriage_1", "PEL_102_Width_Arm_R", "PEL_102B_Forward_Hip_CArch_R",
        "PEL_106_Split_Collar_R", "PEL_107_Width_Cam_Lever_R",
        "PEL_103_Hip_Flange_PCD68_R", "PEL_103B_AP_Slider_R", "PEL_103C_Abd_Clevis_R",
        "FST_P16_CArch_Elbow_M6_R", "FST_P01_Hip_M6_R",
    )) or lb.startswith("QDD_") or lb.startswith("FST_Q"):
        rig_group = "pelvis_R"

    # Stage 1: Spine, lumbar inner shell, pad, skin temp probes
    if any(k in lb for k in ("PEL_101_", "PEL_109_", "PEL_113_", "PEL_121_")):
        return 1, "part", None, rig_group
    # Stage 2: HIWIN rails, detent rack & 16x M4 rail bolts
    if "FST_P04_" in lb:
        return 2, "bolt", "Y_NEG", rig_group
    if any(k in lb for k in ("PEL_104_", "PEL_107_Detent_Scale")):
        return 2, "part", None, rig_group
    # Stage 3: Carriages, width arms, collars, levers, C-arches & elbow bolts
    if "FST_P16_" in lb:
        return 3, "bolt", "Y_NEG", rig_group
    if any(k in lb for k in ("PEL_105_", "PEL_102_", "PEL_102B_", "PEL_106_", "PEL_107_Width")):
        return 3, "part", None, rig_group
    # Stage 4: Hip flanges, AP sliders, abd clevises & 12x M6 hip bolts
    if "FST_P01_" in lb:
        side_dir = "X_POS" if "_R_" in lb else "X_NEG"
        return 4, "bolt", side_dir, rig_group
    if any(k in lb for k in ("PEL_103_", "PEL_103B_", "PEL_103C_")):
        return 4, "part", None, rig_group
    # Stage 5: ASM-200A QDD core
    if any(k in lb for k in ("FST_Q02_", "FST_Q04_")):
        return 5, "bolt", "X_POS", rig_group
    if lb.startswith("QDD_") and not any(k in lb for k in ("QDD_202", "QDD_226", "QDD_228", "QDD_229", "QDD_230")):
        return 5, "part", None, rig_group
    # Stage 6: Output flange, dowels, M6 output bolts, M3 standoffs, shroud, bezel, O-ring, washers & M3 bolts
    if "FST_Q01_" in lb:
        return 6, "bolt", "X_NEG", rig_group
    if "FST_Q03_" in lb:
        return 6, "dowel", "X_NEG", rig_group
    if "FST_Q07_" in lb:
        return 6, "standoff", "X_POS", rig_group
    if "FST_Q06W_" in lb:
        return 6, "washer", "X_POS", rig_group
    if "FST_Q05_" in lb:
        return 6, "bolt", "X_POS", rig_group
    if any(k in lb for k in ("QDD_202_", "QDD_228_", "QDD_229_", "QDD_230_")):
        return 6, "part", None, rig_group
    # Stage 7: Thermal barrier, 15S4P battery, internal tie-bars & BWS gussets (mounted before shell closes!)
    if "FST_P10_" in lb:
        return 7, "standoff", "Y_NEG", rig_group
    if any(k in lb for k in ("PEL_128_", "PEL_115_", "PEL_114C_", "PEL_125B_", "PEL_126B_")):
        return 7, "part", None, rig_group
    # Stage 11: External Therapist Grab Handle brackets/bars & BWS D-rings/pads (step-by-step close-up!)
    if any(k in lb for k in ("PEL_125_Grab_Bracket", "PEL_125_Therapist_Grab_Handle", "PEL_126_BWS_Pad", "PEL_126_BWS_Harness_DRing")):
        return 11, "part", None, rig_group
    # Stage 10: Cooling duct, vents, LED bar, O-ring, shell, hatch, charge dock, E-stop & M3 bolts
    if "FST_P08" in lb:
        return 10, "bolt", "Y_NEG", rig_group
    if "FST_P07" in lb:
        return 10, "insert", "Y_NEG", rig_group
    if any(k in lb for k in ("PEL_112_", "PEL_108", "PEL_COOL", "PEL_127", "PEL_129", "PEL_116", "PEL_119", "PEL_120", "PEL_110", "PEL_111")):
        return 10, "part", None, rig_group
    if lb.startswith("FST_"):
        return 10, "bolt", "Y_NEG", rig_group
    if lb.startswith("QDD_"):
        return 5, "part", None, rig_group
    return 10, "part", None, rig_group


def _thigh_is_lower(label: str) -> bool:
    return any(label.startswith(p) for p in ("THG_305_", "THG_302_", "FST_T03_", "FST_T04_"))


def _shank_is_lower(label: str) -> bool:
    return any(label.startswith(p) for p in ("SHK_405_", "SHK_402_", "FST_S05_", "FST_S06_"))


def _drill_solid_cylinders(solid: Any, holes: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float]]) -> Tuple[Any, int]:
    """Boolean-subtract clearance cylinders (origin, axis, radius_mm, length_mm) via OpenCASCADE."""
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
                    ang_deg = math.degrees(math.acos(dot))
                    cyl = cyl.rotate(Axis((0, 0, 0), tuple(rot_ax)), ang_deg)
            cyl = cyl.moved(Location(origin))
            res = cur.cut(cyl)
            if res is not None and len(res.solids()) > 0:
                cur = res
                ok_count += 1
        except Exception:
            continue
    cur.label = orig_label
    cur.color = orig_color
    return cur, ok_count


def export_real_exo_brep_cache(brep_dir: pathlib.Path, cache_path: pathlib.Path, tolerance_mm: float = 0.45) -> Dict[str, Any]:
    """Lazily load build123d, drill REAL OpenCASCADE screw holes, export pelvis + bilateral lower limbs."""
    import runpy
    from build123d import Align, Axis, Box, Color, Compound, Cylinder, Location, Plane

    ns100 = runpy.run_path(str(brep_dir / "asm100_pelvis_chassis_shell.py"))
    ns200 = runpy.run_path(str(brep_dir / "asm200_qdd_joint_actuator.py"))
    ns200b = runpy.run_path(str(brep_dir / "asm200b_compact_qdd_actuator.py"))
    ns300 = runpy.run_path(str(brep_dir / "asm300_thigh_telescoping_module.py"))
    ns400 = runpy.run_path(str(brep_dir / "asm400_shank_telescoping_module.py"))
    ns500 = runpy.run_path(str(brep_dir / "asm500_afo_shoe_adjuster_module.py"))

    asm100_solids = [s for s in ns100["solids"] if not s.label.startswith(SKIP_PLACEHOLDER_PREFIXES)]
    # Mate Right Hip QDD flush onto PEL_103_Hip_Flange_PCD68_R (X=+194.1, Y=116.6, Z=0)
    asm200_r_solids = []
    for s in ns200["solids"]:
        if s.label.startswith(SKIP_PLACEHOLDER_PREFIXES):
            continue
        mated = s.rotate(Axis.Y, -90.0).moved(Location((272.2, 116.6, 0.0)))
        mated.label = s.label
        mated.color = s.color
        asm200_r_solids.append(mated)

    # Build exact hole-drilling lists from real fastener centers (clearance = d/2 + 0.3 mm)
    rail_holes_y = [(-105.0 + i * 30.0, -20.0, z_r) for z_r in (-48.0, 48.0) for i in range(8)]
    spine_holes = [((x, -12.0, z), (0, 1, 0), 2.2, 34.0) for (x, _, z) in rail_holes_y]
    # Add internal tie-bar & BWS gusset spine M5 holes
    for sx in (-1.0, 1.0):
        for z_tb in (-60.0, 60.0):
            spine_holes.append(((sx * 136.5, -6.0, z_tb), (0, 1, 0), 2.6, 26.0))
        spine_holes.append(((sx * 116.0, -6.0, 72.0), (0, 1, 0), 2.6, 26.0))

    rail1_holes = [((-105.0 + i * 30.0, -19.5, -48.0), (0, 1, 0), 2.3, 28.0) for i in range(8)]
    rail2_holes = [((-105.0 + i * 30.0, -19.5, 48.0), (0, 1, 0), 2.3, 28.0) for i in range(8)]

    elbow_holes_l = [((-176.0, -44.0, z), (0, 1, 0), 3.3, 48.0) for z in (-18.0, 18.0)]
    elbow_holes_r = [((176.0, -44.0, z), (0, 1, 0), 3.3, 48.0) for z in (-18.0, 18.0)]

    hip_pcd_holes_r = []
    hip_pcd_holes_l = []
    for k in range(6):
        ang = math.radians(k * 60.0)
        hy = 116.6 + 34.0 * math.cos(ang)
        hz = 34.0 * math.sin(ang)
        hip_pcd_holes_r.append(((189.0, hy, hz), (1, 0, 0), 3.3, 44.0))
        hip_pcd_holes_l.append(((-189.0, hy, hz), (1, 0, 0), 3.3, 44.0))

    shell_holes = []
    for x_s in (-132.0, -44.0, 44.0, 132.0):
        for z_s in (-96.0, 96.0):
            shell_holes.append(((x_s, -138.0, z_s), (0, 1, 0), 1.85, 24.0))
    for sx in (-1.0, 1.0):
        for z_tb in (-60.0, 60.0):
            shell_holes.append(((sx * 134.0, -138.0, z_tb), (0, 1, 0), 3.3, 26.0))
        shell_holes.append(((sx * 116.0, -36.0, 114.0), (0, 0, 1), 3.3, 20.0))

    qdd_housing_holes = []
    for s in asm200_r_solids:
        if s.label.startswith("FST_Q04_"):
            bb = s.bounding_box()
            qdd_housing_holes.append((((bb.min.X + bb.max.X) * 0.5, (bb.min.Y + bb.max.Y) * 0.5, (bb.min.Z + bb.max.Z) * 0.5), (1, 0, 0), 2.3, 28.0))
        elif s.label.startswith("FST_Q05_"):
            bb = s.bounding_box()
            qdd_housing_holes.append((((bb.min.X + bb.max.X) * 0.5, (bb.min.Y + bb.max.Y) * 0.5, (bb.min.Z + bb.max.Z) * 0.5), (1, 0, 0), 1.85, 28.0))
    qdd_flange_holes = []
    for s in asm200_r_solids:
        if s.label.startswith("FST_Q01_"):
            bb = s.bounding_box()
            qdd_flange_holes.append((((bb.min.X + bb.max.X) * 0.5, (bb.min.Y + bb.max.Y) * 0.5, (bb.min.Z + bb.max.Z) * 0.5), (1, 0, 0), 3.3, 36.0))

    drilled_total = 0
    raw_solids: List[Any] = []
    for s in asm100_solids:
        lb = s.label
        # Fix battery pale-blue tint -> unmistakable matte dark charcoal-slate
        if "PEL_115_Battery_48V_15S4P_Cassette" in lb:
            s.color = Color(0.09, 0.11, 0.15, 1.0)
        holes: List[Any] = []
        if lb == "PEL_101_CNC_Al7075_Pelvic_Spine":
            holes = spine_holes
        elif lb == "PEL_104_HGR15R_Rail_1":
            holes = rail1_holes
        elif lb == "PEL_104_HGR15R_Rail_2":
            holes = rail2_holes
        elif lb == "PEL_102_Width_Arm_L":
            holes = elbow_holes_l
        elif lb == "PEL_102_Width_Arm_R":
            holes = elbow_holes_r
        elif lb == "PEL_102B_Forward_Hip_CArch_L":
            holes = elbow_holes_l + hip_pcd_holes_l
        elif lb == "PEL_102B_Forward_Hip_CArch_R":
            holes = elbow_holes_r + hip_pcd_holes_r
        elif lb == "PEL_103_Hip_Flange_PCD68_L":
            holes = hip_pcd_holes_l
        elif lb == "PEL_103_Hip_Flange_PCD68_R":
            holes = hip_pcd_holes_r
        elif lb == "PEL_108_PCABS_White_Backpack_Shell":
            holes = shell_holes
        elif lb.startswith("PEL_125_Grab_Bracket_"):
            sx = -1.0 if "_L_" in lb else 1.0
            zt = -60.0 if lb.endswith("_1") else 60.0
            holes = [((sx * 134.0, -152.0, zt), (0, 1, 0), 3.3, 36.0), ((sx * 134.0, -163.0, zt), (1, 0, 0), 2.7, 26.0)]
        elif lb.startswith("PEL_125B_Internal_TieBar_"):
            sx = -1.0 if "_L_" in lb else 1.0
            zt = -60.0 if lb.endswith("_1") else 60.0
            holes = [((sx * 136.5, -130.0, zt), (0, 1, 0), 3.3, 24.0), ((sx * 136.5, -16.0, zt), (0, 1, 0), 2.7, 24.0)]
        elif lb.startswith("PEL_126_BWS_Pad_"):
            sx = -1.0 if "_L" in lb else 1.0
            holes = [((sx * 116.0, -36.0, 117.2), (0, 0, 1), 3.3, 16.0)]
        elif lb.startswith("PEL_126B_Internal_Gusset_"):
            sx = -1.0 if "_L" in lb else 1.0
            holes = [((sx * 116.0, -18.0, 106.0), (0, 0, 1), 3.3, 20.0)]

        if holes:
            s, cnt = _drill_solid_cylinders(s, holes)
            drilled_total += cnt
        raw_solids.append(s)

    for s in asm200_r_solids:
        lb = s.label
        holes = []
        if lb == "QDD_201_Finned_Al7075_Housing":
            holes = qdd_housing_holes
        elif lb == "QDD_202_Output_Flange_PCD52":
            holes = qdd_flange_holes
        elif lb == "QDD_228_PCABS_White_Shroud":
            holes = [h for h in qdd_housing_holes if h[2] < 2.0]
        if holes:
            s, cnt = _drill_solid_cylinders(s, holes)
            drilled_total += cnt
        raw_solids.append(s)

    # Export Pelvis + Right Hip hero solids at crisp tolerance=0.45 mm
    exported: List[Dict[str, Any]] = []
    for s in raw_solids:
        bb = s.bounding_box()
        verts_raw, tris_raw = s.tessellate(tolerance_mm, 0.35)
        if not verts_raw or not tris_raw:
            continue
        verts = [[round(v.X * 0.001, 5), round(v.Y * 0.001, 5), round(v.Z * 0.001, 5)] for v in verts_raw]
        tris = [[int(a), int(b), int(c)] for a, b, c in tris_raw]
        c = s.color
        rgba = [round(float(v), 3) for v in (c if c is not None else (0.72, 0.75, 0.80, 1.0))]
        stage, role, axis_hint, rig_group = _classify_brep_part(s.label)
        exported.append({
            "label": s.label,
            "stage": stage,
            "role": role,
            "axis_hint": axis_hint,
            "rig_group": rig_group,
            "rgba": rgba,
            "bbox_min_m": [round(bb.min.X * 0.001, 5), round(bb.min.Y * 0.001, 5), round(bb.min.Z * 0.001, 5)],
            "bbox_max_m": [round(bb.max.X * 0.001, 5), round(bb.max.Y * 0.001, 5), round(bb.max.Z * 0.001, 5)],
            "verts": verts,
            "tris": tris,
        })

    # ------------------------------------------------------------------
    # Export Stage 12 Full Bilateral Lower Limbs (color-merged per rig_group!)
    # ------------------------------------------------------------------
    def _merge_solids_by_color(sols_list: List[Any], group_name: str, rig_group: str, tol_mm: float = 0.90) -> List[Dict[str, Any]]:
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

        out_list = []
        for idx, (rgba, bk) in enumerate(buckets.items()):
            out_list.append({
                "label": f"{group_name}_{idx:02d}",
                "stage": 12,
                "role": "limb",
                "axis_hint": None,
                "rig_group": rig_group,
                "rgba": list(rgba),
                "bbox_min_m": bk["bmin"],
                "bbox_max_m": bk["bmax"],
                "verts": bk["verts"],
                "tris": bk["tris"],
            })
        return out_list

    def _xform_solids(src: List[Any], loc: Any, rot_axis: Any = None, rot_deg: float = 0.0) -> List[Any]:
        out = []
        for s in src:
            sh = s
            if rot_axis is not None and abs(rot_deg) > 1e-4:
                sh = sh.rotate(rot_axis, rot_deg)
            sh = sh.moved(loc)
            sh.label = s.label
            sh.color = s.color
            out.append(sh)
        return out

    qdd_a_raw = list(ns200["solids"])
    qdd_b_raw = list(ns200b["solids"])
    thg_raw = list(ns300["solids"])
    shk_raw = list(ns400["solids"])
    afo_raw, _ = ns500["build_asm500"]()

    y_hip, z_hip, z_knee, z_ankle, z_floor = 116.6, 0.0, -420.0, -820.0, -900.0
    limb_batches: List[Dict[str, Any]] = []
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

    for side, sx in (("L", -1.0), ("R", 1.0)):
        # CNC cylindrical PCD68->PCD52 adapter flange connecting Hip Flex QDD (X=±266) cleanly to Thigh clevis (X=±304)
        bridge = Cylinder(radius=34.0, height=40.0, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.Y, 90.0).moved(Location((sx * 283.0, y_hip, z_hip)))
        bridge.label = f"BRG_Hip_Coupler_{side}"
        bridge.color = Color(0.24, 0.28, 0.34, 1.0)
        limb_batches.extend(_merge_solids_by_color([bridge], f"LIMB_HipBridge_{side}", f"pelvis_{side}"))

        # Left Hip Flex ASM-200A (Right Hip Flex already built hero-quality in Stages 5–6!)
        if side == "L":
            lh_flex = _xform_solids(qdd_a_raw, Location((-272.2, y_hip, z_hip)), Axis.Y, 90.0)
            limb_batches.extend(_merge_solids_by_color(lh_flex, "LIMB_HipFlex_L", "pelvis_L"))

        # Thigh ASM-300 split Upper (stays on pelvis_side) vs Lower slider+clevis (thigh_ext_side)
        thg_src = _mirror_yz(thg_raw) if side == "L" else thg_raw
        thg_all = _xform_solids(thg_src, Location((sx * 304.0, y_hip, z_knee)))
        thg_up = [s for s in thg_all if not _thigh_is_lower(s.label)]
        thg_lo = [s for s in thg_all if _thigh_is_lower(s.label)]
        limb_batches.extend(_merge_solids_by_color(thg_up, f"LIMB_ThighUp_{side}", f"pelvis_{side}"))
        limb_batches.extend(_merge_solids_by_color(thg_lo, f"LIMB_ThighLo_{side}", f"thigh_ext_{side}"))

        # Knee ASM-200A rides on thigh_ext_side at exact exo12dof_full_assembly.py mate (QDD_202 flush inside THG_302)
        knee_qdd = _xform_solids(qdd_a_raw, Location((sx * 224.0, y_hip, z_knee)), Axis.Y, sx * 90.0)
        limb_batches.extend(_merge_solids_by_color(knee_qdd, f"LIMB_Knee_{side}", f"thigh_ext_{side}"))

        # Shank ASM-400 split Upper (thigh_ext_side) vs Lower slider+clevis (shank_ext_side)
        shk_src = _mirror_yz(shk_raw) if side == "L" else shk_raw
        shk_all = _xform_solids(shk_src, Location((sx * 304.0, y_hip, z_ankle)))
        shk_up = [s for s in shk_all if not _shank_is_lower(s.label)]
        shk_lo = [s for s in shk_all if _shank_is_lower(s.label)]
        limb_batches.extend(_merge_solids_by_color(shk_up, f"LIMB_ShankUp_{side}", f"thigh_ext_{side}"))
        limb_batches.extend(_merge_solids_by_color(shk_lo, f"LIMB_ShankLo_{side}", f"shank_ext_{side}"))

        # Ankle DF ASM-200B facing outboard, GMB_273 Ti-6Al-4V bracket, Ankle Inv/Ev ASM-200B & AFO footplate
        ank_df = _xform_solids(qdd_b_raw, Location((sx * 240.0, y_hip, z_ankle)), Axis.Y, -sx * 90.0)
        limb_batches.extend(_merge_solids_by_color(ank_df, f"LIMB_AnkleDF_{side}", f"shank_ext_{side}"))

        gmb_b1 = Box(44.0, 32.0, 10.0, align=(Align.MIN, Align.CENTER, Align.CENTER))
        gmb_b2 = Box(10.0, 32.0, 44.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((44.0, 0.0, 0.0)))
        gmb3 = gmb_b1.fuse(gmb_b2)
        if side == "L":
            try:
                gmb3 = gmb3.mirror(Plane.YZ)
            except Exception:
                pass
        gmb3 = gmb3.moved(Location((sx * 230.0, y_hip - 36.0, z_ankle)))
        gmb3.label = f"GMB_273_{side}"
        gmb3.color = Color(0.66, 0.63, 0.57, 1.0)
        limb_batches.extend(_merge_solids_by_color([gmb3], f"LIMB_GMB273_{side}", f"shank_ext_{side}"))

        ank_ie = _xform_solids(qdd_b_raw, Location((sx * 220.0, y_hip - 64.0, z_ankle)), Axis.X, -90.0)
        limb_batches.extend(_merge_solids_by_color(ank_ie, f"LIMB_AnkleIE_{side}", f"shank_ext_{side}"))

        # Mirror Left AFO footplate across Plane.YZ so FootGRF pod sits outboard!
        afo_src = _mirror_yz(afo_raw) if side == "L" else afo_raw
        afo_all = _xform_solids(afo_src, Location((sx * 198.0, y_hip, z_floor)))
        limb_batches.extend(_merge_solids_by_color(afo_all, f"LIMB_AFO_{side}", f"shank_ext_{side}"))

    exported.extend(limb_batches)

    pcb_placements = {
        "pelvic_hub_8l": {
            "stage": 8,
            "rig_group": "root",
            "label": "REAL_PCB_PelvicHub_8L",
            "center_m": [0.072, -0.0591, 0.0],
            "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0],
            "bolt_len_m": 0.0085,
            "standoff_len_m": 0.0049,
        },
        "bms_charger_4l": {
            "stage": 8,
            "rig_group": "root",
            "label": "REAL_PCB_BMS_Charger_4L",
            "center_m": [-0.066, -0.1208, 0.048],
            "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0],
            "bolt_len_m": 0.0080,
            "standoff_len_m": 0.0040,
        },
        "joint_ring_6l": {
            "stage": 6,
            "rig_group": "pelvis_R",
            "label": "REAL_PCB_JointRing_6L",
            "center_m": [0.2646, 0.1166, 0.0],
            "euler_deg": [0.0, 90.0, 0.0],
            "screw_dir": [1.0, 0.0, 0.0],
            "bolt_len_m": 0.0075,
            "standoff_len_m": 0.0036,
        },
    }

    payload = {
        "schema": "exo12dof_real_brep_cache_v2",
        "solid_count": len(exported),
        "drilled_hole_count": drilled_total,
        "limb_batch_count": len(limb_batches),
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
        "size_mb": round(cache_path.stat().st_size / (1024 * 1024), 2),
    }


def _fastener_kinematics_spec(axis_dir: Tuple[float, float, float], pitch_m: float = 0.0007, turns: float = 4.0) -> Dict[str, Any]:
    engage_m = round(pitch_m * turns, 5)
    return {
        "axis_dir": list(axis_dir),
        "approach_m": 0.046,
        "engage_m": max(engage_m, 0.0045),
        "pitch_m": pitch_m,
        "turns": turns,
        "approach_frac": 0.42,
        "rotation_mode": "QUATERNION",
    }


def build_step_assembly_manifest(fps: int = DEFAULT_FPS, pcb_dir: Optional[pathlib.Path] = None) -> Dict[str, Any]:
    pdir = pcb_dir or _default_pcb_dir()
    pcbs_summary: Dict[str, Any] = {}
    total_fps = total_traces = total_vias = 0
    for key, fname in REAL_PCB_FILES.items():
        fp = pdir / fname
        if fp.exists():
            parsed = parse_kicad_pcb(fp)
            pcbs_summary[key] = {
                "file": fname,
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
        "schema": "gait_robot_real_cad_kicad_assembly_v3",
        "coordinate_system": "REP-103 (meters, Z-up)",
        "fps": int(fps),
        "total_frames": TOTAL_FRAMES,
        "duration_s": round(TOTAL_FRAMES / float(fps), 2),
        "floor_z_m": FLOOR_Z_M,
        "stages": STAGES,
        "hud_events": STAGE_HUD_EVENTS,
        "cable_harnesses": CABLE_HARNESS_SPECS,
        "sizing_motions": SIZING_MOTIONS_SPEC,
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
    samples: int = 16,
) -> Dict[str, Any]:
    """Build full 13-stage EXO-12DOF assembly with real holes, cables, handles, legs & sizing demo."""
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Quaternion, Vector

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
    scene.frame_end = TOTAL_FRAMES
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

    def get_rgba_mat(name: str, rgba: Tuple[float, float, float, float], metallic: float = 0.72, rough: float = 0.30, alpha_override: Optional[float] = None, emission: Optional[Tuple[float, float, float, float]] = None, em_strength: float = 4.5):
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
                bsdf.inputs["Coat Weight"].default_value = 0.75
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
        # Color-coded cable jacket materials
        "wire_red": get_rgba_mat("wire_red", (0.86, 0.10, 0.08, 1.0), metallic=0.05, rough=0.36),
        "wire_black": get_rgba_mat("wire_black", (0.06, 0.07, 0.09, 1.0), metallic=0.05, rough=0.42),
        "wire_orange": get_rgba_mat("wire_orange", (0.95, 0.42, 0.06, 1.0), metallic=0.05, rough=0.36),
        "wire_yellow": get_rgba_mat("wire_yellow", (0.96, 0.80, 0.06, 1.0), metallic=0.05, rough=0.36),
        "wire_teal": get_rgba_mat("wire_teal", (0.04, 0.68, 0.78, 1.0), metallic=0.10, rough=0.32),
        "wire_cyan": get_rgba_mat("wire_cyan", (0.18, 0.84, 0.96, 1.0), metallic=0.05, rough=0.32),
        "wire_blue": get_rgba_mat("wire_blue", (0.12, 0.34, 0.88, 1.0), metallic=0.05, rough=0.36),
        "wire_ribbon": get_rgba_mat("wire_ribbon", (0.68, 0.72, 0.78, 1.0), metallic=0.08, rough=0.45),
    }

    stage_cols = {}
    for st in STAGES:
        c = bpy.data.collections.new(f"Stage_{st['stage']:02d}")
        root_col.children.link(c)
        stage_cols[st["stage"]] = c
    studio_col = bpy.data.collections.new("Studio")
    root_col.children.link(studio_col)
    rig_col = bpy.data.collections.new("Rigs")
    root_col.children.link(rig_col)

    # Create sizing RIG hierarchy — ALL rest at (0,0,0) for frames 1..448 so assembly stays world-exact!
    def _make_empty(name: str, parent=None):
        e = bpy.data.objects.new(name, None)
        e.location = (0.0, 0.0, 0.0)
        rig_col.objects.link(e)
        if parent is not None:
            e.parent = parent
        return e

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

    def _attach_rig(obj, rig_key: str):
        obj.parent = rigs.get(rig_key, rig_root)

    def _set_interp(obj, interp: str, path_filter: Optional[str] = None):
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
            if ch.name.startswith("RIG_"):
                continue
            _key_vis_rec(ch, hidden, frame)

    def _animate_slide(obj, start_f: int, end_f: int, offset_vec: Vector):
        end_loc = obj.location.copy()
        start_loc = end_loc + offset_vec
        if start_f > 1:
            _key_vis_rec(obj, True, 1)
            _key_vis_rec(obj, True, start_f - 1)
        _key_vis_rec(obj, False, start_f)
        obj.location = start_loc
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.location = end_loc
        obj.keyframe_insert(data_path="location", frame=end_f)
        _set_interp(obj, "BEZIER", "location")
        _set_interp(obj, "CONSTANT", "hide_")
        for ch in obj.children:
            if not ch.name.startswith("RIG_"):
                _set_interp(ch, "CONSTANT", "hide_")

    def _animate_fastener_2phase(
        obj,
        start_f: int,
        end_f: int,
        axis_dir_world: Vector,
        approach_m: float = 0.044,
        engage_m: float = 0.0055,
        turns: float = 4.0,
    ):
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
            theta = -total_rad * (1.0 - t)
            qk = Quaternion(axis_n, theta) @ q_seated
            obj.location = end_loc + axis_n * (engage_m * (1.0 - t))
            obj.rotation_quaternion = qk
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

    def _add_annular_ring(bm, r_out: float, r_in: float, t: float, segs: int = 20, center=(0.0, 0.0, 0.0)):
        cx, cy, cz = center
        hz = t * 0.5
        ob = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / segs), cy + r_out * math.sin(2 * math.pi * k / segs), cz - hz)) for k in range(segs)]
        ot = [bm.verts.new((cx + r_out * math.cos(2 * math.pi * k / segs), cy + r_out * math.sin(2 * math.pi * k / segs), cz + hz)) for k in range(segs)]
        ib = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / segs), cy + r_in * math.sin(2 * math.pi * k / segs), cz - hz)) for k in range(segs)]
        it = [bm.verts.new((cx + r_in * math.cos(2 * math.pi * k / segs), cy + r_in * math.sin(2 * math.pi * k / segs), cz + hz)) for k in range(segs)]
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
        hd = d_m * 1.65
        hh = d_m * 1.0
        bm = bmesh.new()
        r_out = hd * 0.5
        r_sock = hd * 0.28
        n_outer = 20
        ch = hh * 0.14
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
        n_rings = max(4, min(11, int((shank_l * 0.75) / pitch)))
        for k in range(n_rings):
            zz = -shank_l + pitch * 0.6 + k * (shank_l * 0.72 / n_rings)
            _add_cyl(bm, d_m * 0.535, pitch * 0.44, segs=16, center=(0.0, 0.0, zz))
        return _finish_bm(bm, name, mat, smooth=False)

    def _make_hex_mesh(name: str, f2f_m: float, h_m: float, bore_m: float, mat):
        r_out = f2f_m / math.sqrt(3.0)
        r_in = bore_m * 0.5
        bm = bmesh.new()
        n = 6
        ch = h_m * 0.15
        rzs = [-h_m * 0.5, -h_m * 0.5 + ch, h_m * 0.5 - ch, h_m * 0.5]
        rrs = [r_out * 0.89, r_out, r_out, r_out * 0.89]
        ors, irs = [], []
        for rz, rr in zip(rzs, rrs):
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

    def _dir_vec_from_hint(hint: Optional[str]) -> Vector:
        return {
            "X_POS": Vector((1.0, 0.0, 0.0)),
            "X_NEG": Vector((-1.0, 0.0, 0.0)),
            "Y_POS": Vector((0.0, 1.0, 0.0)),
            "Y_NEG": Vector((0.0, -1.0, 0.0)),
            "Z_POS": Vector((0.0, 0.0, 1.0)),
            "Z_NEG": Vector((0.0, 0.0, -1.0)),
        }.get(hint or "Y_NEG", Vector((0.0, -1.0, 0.0)))

    # ------------------------------------------------------------------
    # 1. Build ALL real EXO-12DOF B-Rep solids + bilateral lower limbs
    # ------------------------------------------------------------------
    stage_buckets: Dict[int, List[Dict[str, Any]]] = {st["stage"]: [] for st in STAGES}
    for sd in brep_data["solids"]:
        stage_buckets[int(sd["stage"])].append(sd)

    def _obj_from_brep_solid(sd: Dict[str, Any]):
        lb = sd["label"]
        rgba = tuple(sd["rgba"])
        if "PEL_115_Battery_48V_15S4P_Cassette" in lb:
            rgba = (0.09, 0.11, 0.15, 1.0)
        is_shell_translucent = lb in ("PEL_108_PCABS_White_Backpack_Shell", "PEL_108B_Battery_QuickSwap_Hatch", "QDD_228_PCABS_White_Shroud")
        alpha_ov = 0.12 if "PEL_108" in lb else (0.24 if "QDD_228" in lb else None)
        metallic = 0.04 if is_shell_translucent else (0.12 if any(k in lb for k in ("Pad", "Liner", "ORing", "Baffle", "Barrier", "Window", "Battery", "Handle")) else 0.85)
        rough = 0.34 if is_shell_translucent else (0.52 if metallic < 0.2 else 0.28)
        em = (0.05, 0.88, 1.0, 1.0) if "LED_Status_Bar" in lb else None
        mat = get_rgba_mat(lb[:14], rgba, metallic=metallic, rough=rough, alpha_override=alpha_ov, emission=em)

        mesh = bpy.data.meshes.new(lb)
        mesh.from_pydata(sd["verts"], [], sd["tris"])
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
        obj = bpy.data.objects.new(lb, mesh)
        obj.data.materials.append(mat)
        return obj

    bolt_anim_count = 0
    nut_anim_count = 0

    for st_info in STAGES:
        st_num = int(st_info["stage"])
        st_s = int(st_info["start"])
        st_e = int(st_info["end"])
        col = stage_cols[st_num]
        items = stage_buckets[st_num]
        fastener_idx = 0
        for sd in items:
            lb = sd["label"]
            role = sd["role"]
            rig_key = sd.get("rig_group", "root")
            bmin = Vector(sd["bbox_min_m"])
            bmax = Vector(sd["bbox_max_m"])
            center = (bmin + bmax) * 0.5
            size = bmax - bmin

            if role == "bolt" and any(k in lb for k in ("FST_P04", "FST_P16", "FST_P01", "FST_Q01", "FST_Q05", "FST_P08", "FST_P09")):
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                dims_sorted = sorted([size.x, size.y, size.z])
                d_m = 0.006 if "M6" in lb else (0.004 if "M4" in lb else 0.003)
                total_len = max(dims_sorted[2], d_m * 2.5)
                head_pos = center + axis_v * (total_len * 0.5 - d_m * 1.0)
                obj = _make_shcs_bolt(lb, d_m, max(total_len - d_m * 1.0, d_m * 1.6), pcb_mats["stainless"])
                obj.location = head_pos
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = _align_z_to(axis_v)
                col.objects.link(obj)
                _attach_rig(obj, rig_key)
                off = min(st_e - st_s - 10, (fastener_idx % 8) * 1)
                bs = st_s + (6 if st_num in (2, 3, 4, 6) else 4) + off
                be = min(st_e, bs + 14)
                _animate_fastener_2phase(obj, bs, be, axis_v, approach_m=0.042, engage_m=0.006, turns=4.0)
                bolt_anim_count += 1

                if "FST_P16" in lb:
                    nut_pos = center - axis_v * (total_len * 0.5 + d_m * 0.45)
                    nut = _make_hex_mesh(f"NUT_{lb}", d_m * 1.68, d_m * 0.85, d_m * 0.96, pcb_mats["stainless"])
                    nut.location = nut_pos
                    nut.rotation_mode = "QUATERNION"
                    nut.rotation_quaternion = _align_z_to(-axis_v)
                    col.objects.link(nut)
                    _attach_rig(nut, rig_key)
                    ns = min(st_e - 8, bs + 4)
                    _animate_fastener_2phase(nut, ns, st_e, -axis_v, approach_m=0.036, engage_m=0.005, turns=4.0)
                    nut_anim_count += 1

                fastener_idx += 1
            elif role == "standoff":
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                _attach_rig(obj, rig_key)
                _animate_slide(obj, st_s + 8, min(st_e, st_s + 22), axis_v * 0.038)
            elif role == "washer":
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                _attach_rig(obj, rig_key)
                _animate_slide(obj, st_s + 2, min(st_e, st_s + 14), axis_v * 0.034)
            elif role == "limb":
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                _attach_rig(obj, rig_key)
                # Staggered vertical/outboard drop-in for Stage 12 bilateral limbs
                sx_s = -0.06 if ("_L_" in lb or rig_key.endswith("_L")) else 0.06
                if "Hip" in lb:
                    s_off, dur, slide = 0, 14, Vector((sx_s, 0.0, 0.0))
                elif "Thigh" in lb:
                    s_off, dur, slide = 10, 16, Vector((sx_s, 0.0, 0.05))
                elif "Knee" in lb:
                    s_off, dur, slide = 22, 14, Vector((sx_s, 0.0, 0.0))
                elif "Shank" in lb:
                    s_off, dur, slide = 32, 16, Vector((sx_s, 0.0, 0.05))
                elif "Ankle" in lb or "GMB" in lb:
                    s_off, dur, slide = 44, 14, Vector((sx_s * 0.8, 0.0, 0.0))
                else:
                    s_off, dur, slide = 54, 16, Vector((0.0, 0.0, -0.06))
                _animate_slide(obj, st_s + s_off, min(st_e, st_s + s_off + dur), slide)
            else:
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                _attach_rig(obj, rig_key)
                if st_num == 1:
                    slide = Vector((0.0, 0.08, 0.0)) if any(k in lb for k in ("PEL_109", "PEL_113", "PEL_121")) else Vector((0.0, 0.0, 0.08))
                    s_off, dur = 0, 12
                elif st_num == 2:
                    slide, s_off, dur = Vector((0.0, -0.055, 0.0)), 0, 12
                elif st_num == 3:
                    sx_s = 0.065 if ("_R" in lb or "_1_" in lb) else -0.065
                    slide, s_off, dur = Vector((sx_s, -0.035, 0.0)), 0, 12
                elif st_num == 4:
                    slide, s_off, dur = Vector((0.065 if "_R" in lb else -0.065, 0.0, 0.0)), 0, 12
                elif st_num == 5:
                    slide, s_off, dur = Vector((0.055, 0.0, 0.0)), 0, 12
                elif st_num == 6:
                    slide = Vector((0.065 if any(k in lb for k in ("QDD_228", "QDD_229", "QDD_230")) else 0.045, 0.0, 0.0))
                    s_off = 8 if any(k in lb for k in ("QDD_228", "QDD_229", "QDD_230")) else 0
                    dur = 15 if "QDD_228" in lb else 12
                elif st_num == 7:
                    slide = Vector((0.0, -0.075, 0.0)) if "PEL_125B" not in lb and "PEL_126B" not in lb else Vector((0.0, -0.05, 0.03))
                    s_off = 10 if ("PEL_125B" in lb or "PEL_126B" in lb) else 0
                    dur = 12
                elif st_num == 10:
                    slide, s_off, dur = Vector((0.0, -0.095, 0.0)), 0, 15
                elif st_num == 11:
                    # Ordered sub-sequence: brackets (0) -> BWS pads/D-rings (22) -> grip bars (38)
                    if "Grab_Bracket" in lb:
                        slide, s_off, dur = Vector((0.0, -0.065, 0.0)), 0, 10
                    elif "BWS_Pad" in lb:
                        slide, s_off, dur = Vector((0.0, 0.0, 0.065)), 20, 10
                    elif "BWS_Harness_DRing" in lb:
                        slide, s_off, dur = Vector((0.0, 0.0, 0.085)), 24, 10
                    else:  # Therapist Grab Handle vertical grip bars
                        slide, s_off, dur = Vector((0.0, -0.075, 0.025)), 38, 10
                else:
                    slide, s_off, dur = Vector((0.0, -0.075, 0.0)), 0, 12
                _animate_slide(obj, min(st_e - 4, st_s + s_off), min(st_e, st_s + s_off + dur), slide)

    # Extra explicit mechanical fasteners for Stage 7 (internal spine bolts) & Stage 11 (grab handles + BWS D-rings)!
    st7_col = stage_cols[7]
    for sx in (-1.0, 1.0):
        for z_tb in (-0.060, 0.060):
            # Internal tie-bar M5 spine bolt (inside shell before shell closes!)
            ax = Vector((0.0, -1.0, 0.0))
            b = _make_shcs_bolt(f"BOLT_TIEBAR_SPINE_{'L' if sx < 0 else 'R'}_{int(z_tb*1000)}", 0.005, 0.016, pcb_mats["stainless"])
            b.location = Vector((sx * 0.1365, -0.014, z_tb))
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = _align_z_to(ax)
            st7_col.objects.link(b)
            _attach_rig(b, "root")
            _animate_fastener_2phase(b, 190, 204, ax, approach_m=0.038, engage_m=0.006, turns=4.0)
            bolt_anim_count += 1
        # Internal BWS gusset M5 spine bolt
        ax = Vector((0.0, -1.0, 0.0))
        bg_b = _make_shcs_bolt(f"BOLT_BWS_GUSSET_{'L' if sx < 0 else 'R'}", 0.005, 0.016, pcb_mats["stainless"])
        bg_b.location = Vector((sx * 0.116, -0.016, 0.078))
        bg_b.rotation_mode = "QUATERNION"
        bg_b.rotation_quaternion = _align_z_to(ax)
        st7_col.objects.link(bg_b)
        _attach_rig(bg_b, "root")
        _animate_fastener_2phase(bg_b, 192, 204, ax, approach_m=0.038, engage_m=0.006, turns=4.0)
        bolt_anim_count += 1

    st11_col = stage_cols[11]
    for sx_i, sx in enumerate((-1.0, 1.0)):
        side = "L" if sx < 0 else "R"
        for z_i, z_tb in enumerate((-0.060, 0.060)):
            # 1) M6×28 tie-bar through-bolt + washer clamping Grab Bracket through shell into internal Ti TieBar
            ax_y = Vector((0.0, -1.0, 0.0))
            w = _make_washer_mesh(f"WASHER_GRAB_{side}_{z_i+1}", 0.013, 0.0064, 0.0014, pcb_mats["stainless"])
            w.location = Vector((sx * 0.134, -0.1635, z_tb))
            w.rotation_mode = "QUATERNION"
            w.rotation_quaternion = _align_z_to(ax_y)
            st11_col.objects.link(w)
            _attach_rig(w, "root")
            _animate_slide(w, 332 + z_i, 338 + z_i, ax_y * 0.044)

            bm6 = _make_shcs_bolt(f"BOLT_GRAB_TIEBAR_M6_{side}_{z_i+1}", 0.006, 0.028, pcb_mats["stainless"])
            bm6.location = Vector((sx * 0.134, -0.1645, z_tb))
            bm6.rotation_mode = "QUATERNION"
            bm6.rotation_quaternion = _align_z_to(ax_y)
            st11_col.objects.link(bm6)
            _attach_rig(bm6, "root")
            _animate_fastener_2phase(bm6, 334 + z_i, 348 + z_i, ax_y, approach_m=0.052, engage_m=0.008, turns=4.5)
            bolt_anim_count += 1

            # 2) M5 grip-lock bolt holding vertical Therapist Grab Handle inside bracket clevis
            ax_x = Vector((sx, 0.0, 0.0))
            bm5 = _make_shcs_bolt(f"BOLT_GRAB_GRIP_M5_{side}_{z_i+1}", 0.005, 0.020, pcb_mats["stainless"])
            bm5.location = Vector((sx * 0.146, -0.168, z_tb))
            bm5.rotation_mode = "QUATERNION"
            bm5.rotation_quaternion = _align_z_to(ax_x)
            st11_col.objects.link(bm5)
            _attach_rig(bm5, "root")
            _animate_fastener_2phase(bm5, 366 + z_i, 376, ax_x, approach_m=0.042, engage_m=0.006, turns=4.0)
            bolt_anim_count += 1

        # 3) 2× M6 vertical bolts clamping orange BWS D-ring pad into internal Ti gusset
        for dy_i, dy in enumerate((-0.007, 0.007)):
            ax_z = Vector((0.0, 0.0, 1.0))
            bbws = _make_shcs_bolt(f"BOLT_BWS_DRING_M6_{side}_{dy_i+1}", 0.006, 0.024, pcb_mats["stainless"])
            bbws.location = Vector((sx * 0.116, -0.036 + dy, 0.1195))
            bbws.rotation_mode = "QUATERNION"
            bbws.rotation_quaternion = _align_z_to(ax_z)
            st11_col.objects.link(bbws)
            _attach_rig(bbws, "root")
            _animate_fastener_2phase(bbws, 350 + dy_i, 364 + dy_i, ax_z, approach_m=0.048, engage_m=0.008, turns=4.5)
            bolt_anim_count += 1

    # ------------------------------------------------------------------
    # 2. Build ALL 3 REAL KiCad 10 .kicad_pcb 3D boards (real open H1-H4 holes!)
    # ------------------------------------------------------------------
    pcb_world_info: Dict[str, Dict[str, Any]] = {}

    def _build_real_kicad_pcb(key: str, placement: Dict[str, Any]):
        nonlocal bolt_anim_count
        pcb_path = pcb_dir / REAL_PCB_FILES[key]
        parsed = parse_kicad_pcb(pcb_path)
        outline = parsed["outline"]
        t_m = parsed["thickness_mm"] * 0.001
        st_num = int(placement["stage"])
        st_s = int(STAGES[st_num - 1]["start"])
        st_e = int(STAGES[st_num - 1]["end"])
        col = stage_cols[st_num]
        rig_key = placement.get("rig_group", "root")

        bm_sub = bmesh.new()
        if outline["shape"] == "annulus":
            ro = outline["r_outer_mm"] * 0.001
            ri = outline["r_inner_mm"] * 0.001
            _add_annular_ring(bm_sub, ro, ri, t_m, segs=48)
            sub_mat = pcb_mats["fr4_teal"]
        else:
            w = outline["width_mm"] * 0.001
            h = outline["height_mm"] * 0.001
            cr = outline.get("corner_r_mm", 3.0) * 0.001
            pts2d = []
            for cx_s, cy_s, a0 in ((w * 0.5 - cr, h * 0.5 - cr, 0.0), (-w * 0.5 + cr, h * 0.5 - cr, 90.0), (-w * 0.5 + cr, -h * 0.5 + cr, 180.0), (w * 0.5 - cr, -h * 0.5 + cr, 270.0)):
                for s in range(5):
                    ang = math.radians(a0 + s * 22.5)
                    pts2d.append((cx_s + cr * math.cos(ang), cy_s + cr * math.sin(ang)))
            bot = [bm_sub.verts.new((x, y, -t_m * 0.5)) for x, y in pts2d]
            top = [bm_sub.verts.new((x, y, t_m * 0.5)) for x, y in pts2d]
            bm_sub.faces.new(list(reversed(bot)))
            bm_sub.faces.new(top)
            n = len(pts2d)
            for k in range(n):
                kn = (k + 1) % n
                bm_sub.faces.new((bot[k], bot[kn], top[kn], top[k]))
            sub_mat = pcb_mats["fr4_green"]

        parent_obj = _finish_bm(bm_sub, placement["label"], sub_mat, smooth=False)
        parent_obj.location = Vector(placement["center_m"])
        parent_obj.rotation_euler = Euler([math.radians(a) for a in placement["euler_deg"]], "XYZ")
        col.objects.link(parent_obj)
        _attach_rig(parent_obj, rig_key)

        # REAL open Ø3.2 mm BOOLEAN DIFFERENCE drilled holes at H1..H4!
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
            mod.solver = "EXACT" if hasattr(mod, "solver") else "FAST"
            mod.object = cutter
            bpy.ops.object.select_all(action="DESELECT")
            parent_obj.select_set(True)
            bpy.context.view_layer.objects.active = parent_obj
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception:
                parent_obj.modifiers.remove(mod)
            bpy.data.objects.remove(cutter, do_unlink=True)

        # Merged material-batched bmeshes
        batches: Dict[str, Any] = {}

        def get_bm(mkey: str):
            if mkey not in batches:
                batches[mkey] = bmesh.new()
            return batches[mkey]

        z_top = t_m * 0.5
        bm_cu = get_bm("cu_trace")
        for x1, y1, x2, y2, w in parsed["traces_fcu"]:
            dx, dy = x2 - x1, y2 - y1
            seg_len = math.hypot(dx, dy)
            if seg_len < 1e-4:
                continue
            hw = max(w, 0.22) * 0.0005
            nx, ny = -dy / seg_len * hw, dx / seg_len * hw
            z_tr = z_top + 0.00009
            v0 = bm_cu.verts.new((x1 * 0.001 + nx, y1 * 0.001 + ny, z_tr))
            v1 = bm_cu.verts.new((x1 * 0.001 - nx, y1 * 0.001 - ny, z_tr))
            v2 = bm_cu.verts.new((x2 * 0.001 - nx, y2 * 0.001 - ny, z_tr))
            v3 = bm_cu.verts.new((x2 * 0.001 + nx, y2 * 0.001 + ny, z_tr))
            bm_cu.faces.new((v0, v1, v2, v3))

        # Vias + HOLLOW annular ENIG gold rings & plated barrels at H1..H4 (open see-through holes!)
        bm_gold = get_bm("gold")
        for vx, vy, vs in parsed["vias"]:
            _add_cyl(bm_gold, max(vs, 0.55) * 0.0005, 0.00018, segs=6, center=(vx * 0.001, vy * 0.001, z_top + 0.00010))
        for mh in parsed["mounting_holes_mm"]:
            mx, my = mh["x_mm"] * 0.001, mh["y_mm"] * 0.001
            _add_annular_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=20, center=(mx, my, z_top + 0.00012))
            _add_annular_ring(bm_gold, 0.0031, 0.00162, 0.00024, segs=20, center=(mx, my, -z_top - 0.00012))
            _add_annular_ring(bm_gold, 0.00172, 0.00158, t_m + 0.0001, segs=20, center=(mx, my, 0.0))

        for fp in parsed["footprints"]:
            fx = fp["x_mm"] * 0.001
            fy = fp["y_mm"] * 0.001
            ang = math.radians(fp["rot_deg"])
            ca, sa = math.cos(ang), math.sin(ang)
            pkg = fp["pkg"]
            kind = pkg["kind"]
            if kind in ("mounting_hole", "fiducial"):
                continue

            def _add_rot_box(mkey: str, sx_m: float, sy_m: float, sz_m: float, zc_m: float):
                bm_t = get_bm(mkey)
                res = bmesh.ops.create_cube(bm_t, size=1.0)
                for v in res["verts"]:
                    lx, ly, lz = v.co.x * sx_m, v.co.y * sy_m, v.co.z * sz_m
                    v.co.x = lx * ca - ly * sa + fx
                    v.co.y = lx * sa + ly * ca + fy
                    v.co.z = lz + zc_m

            def _add_rot_cyl(mkey: str, r_m: float, h_m: float, zc_m: float, segs: int = 16):
                bm_t = get_bm(mkey)
                res = bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=segs, radius1=r_m, radius2=r_m, depth=h_m)
                for v in res["verts"]:
                    v.co.x += fx
                    v.co.y += fy
                    v.co.z += zc_m

            for px, py, pw, ph in fp["pads"][:24]:
                rx = (px * ca - py * sa) * 0.001 + fx
                ry = (px * sa + py * ca) * 0.001 + fy
                res_p = bmesh.ops.create_cube(bm_gold, size=1.0)
                for v in res_p["verts"]:
                    lx, ly = v.co.x * (pw * 0.001), v.co.y * (ph * 0.001)
                    v.co.x = lx * ca - ly * sa + rx
                    v.co.y = lx * sa + ly * ca + ry
                    v.co.z = v.co.z * 0.00018 + z_top + 0.00010

            if kind == "ecap":
                hm = pkg["h_mm"] * 0.001
                _add_rot_cyl(pkg["mat"], pkg["diam_mm"] * 0.0005, hm, z_top + hm * 0.5, segs=18)
                _add_rot_cyl("stainless", pkg["diam_mm"] * 0.00046, 0.0004, z_top + hm + 0.0001, segs=18)
            elif kind == "ic":
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _add_rot_box(pkg["mat"], sx, sy, hm, z_top + hm * 0.5 + 0.0002)
                if pkg.get("leads"):
                    _add_rot_box("stainless", pkg["lead_w"] * 0.001, pkg["lead_h"] * 0.001, 0.00045, z_top + 0.0003)
            elif kind == "xt60":
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _add_rot_box("xt60_yellow", sx, sy, hm, z_top + hm * 0.5)
                _add_rot_cyl("gold", 0.0019, hm * 0.65, z_top + hm * 0.55, segs=10)
            elif kind in ("phoenix", "jst", "pinheader", "shield", "inductor", "fuse", "led", "smd_cap", "smd_res"):
                sx, sy, hm = pkg["sx_mm"] * 0.001, pkg["sy_mm"] * 0.001, pkg["h_mm"] * 0.001
                _add_rot_box(pkg["mat"], sx, sy, hm, z_top + hm * 0.5 + 0.0001)
                if kind in ("smd_cap", "smd_res", "fuse"):
                    _add_rot_box("stainless", sx * 1.08, sy * 0.96, hm * 0.96, z_top + hm * 0.5 + 0.0001)

        for mkey, bm_t in batches.items():
            if len(bm_t.verts) == 0:
                bm_t.free()
                continue
            ch_obj = _finish_bm(bm_t, f"{placement['label']}_{mkey}", pcb_mats[mkey], smooth=(mkey == "ecap"))
            ch_obj.parent = parent_obj
            col.objects.link(ch_obj)

        sdir = Vector(placement["screw_dir"]).normalized()
        rot_mat = parent_obj.rotation_euler.to_matrix()
        # Store exact seated world coordinates of parsed KiCad connector sockets BEFORE slide keys mutate location!
        conns_world: Dict[str, Vector] = {}
        for ref, (cx_mm, cy_mm) in parsed["key_connectors_mm"].items():
            conns_world[ref] = parent_obj.location + rot_mat @ Vector((cx_mm * 0.001, cy_mm * 0.001, z_top + 0.009))
        pcb_world_info[key] = {"conns": conns_world, "sdir": sdir, "rig_key": rig_key, "center": parent_obj.location.copy()}

        _animate_slide(parent_obj, st_s, min(st_e - 10, st_s + 14), sdir * 0.068)

        w_start_base = min(st_e - 8, st_s + 12)
        b_start_base = min(st_e - 6, st_s + 14)
        for idx, mh in enumerate(parsed["mounting_holes_mm"]):
            local_pt = Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, z_top + 0.0003))
            world_pt = parent_obj.location + rot_mat @ local_pt
            w_obj = _make_washer_mesh(f"WASHER_{key}_M3_{idx+1:02d}", 0.007, 0.0032, 0.0007, pcb_mats["stainless"])
            w_obj.location = world_pt
            w_obj.rotation_mode = "QUATERNION"
            w_obj.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(w_obj)
            _attach_rig(w_obj, rig_key)
            _animate_slide(w_obj, w_start_base + idx, min(st_e, w_start_base + idx + 6), sdir * 0.042)

            b_obj = _make_shcs_bolt(f"BOLT_{key}_M3_{idx+1:02d}", 0.003, placement["bolt_len_m"], pcb_mats["stainless"])
            b_obj.location = world_pt + sdir * 0.0007
            b_obj.rotation_mode = "QUATERNION"
            b_obj.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(b_obj)
            _attach_rig(b_obj, rig_key)
            _animate_fastener_2phase(b_obj, b_start_base + idx, st_e, sdir, approach_m=0.046, engage_m=0.0045, turns=4.5)
            bolt_anim_count += 1

            if key == "bms_charger_4l":
                so_pt = parent_obj.location + rot_mat @ Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, -t_m * 0.5 - placement["standoff_len_m"] * 0.5))
                so_obj = _make_hex_mesh(f"STANDOFF_bms_M3_{idx+1:02d}", 0.0055, placement["standoff_len_m"], 0.0028, pcb_mats["brass"])
                so_obj.location = so_pt
                so_obj.rotation_mode = "QUATERNION"
                so_obj.rotation_quaternion = _align_z_to(sdir)
                st7_col.objects.link(so_obj)
                _attach_rig(so_obj, "root")
                _animate_fastener_2phase(so_obj, 188 + idx, 202, sdir, approach_m=0.036, engage_m=0.004, turns=3.0)

        return parsed, parent_obj

    pcb_stats = {}
    for key, pl in brep_data["pcb_placements"].items():
        parsed_pcb, _ = _build_real_kicad_pcb(key, pl)
        pcb_stats[key] = {
            "footprints": parsed_pcb["footprint_count"],
            "traces_fcu": parsed_pcb["trace_count_fcu"],
            "vias": parsed_pcb["via_count"],
            "mounting_holes": len(parsed_pcb["mounting_holes_mm"]),
        }

    # ------------------------------------------------------------------
    # 3. Stage 9 & 12 Color-Coded 3D Cable Harnesses & Snap-In Plugs
    # ------------------------------------------------------------------
    def _make_animated_cable(name: str, pts: List[Tuple[float, float, float]], radius_m: float, mat_key: str, start_f: int, end_f: int, col, rig_key: str = "root", plug_a: str = "none", plug_b: str = "none"):
        cdata = bpy.data.curves.new(name=f"CRV_{name}", type="CURVE")
        cdata.dimensions = "3D"
        cdata.resolution_u = 10
        cdata.bevel_depth = radius_m
        cdata.bevel_resolution = 4
        cdata.use_fill_caps = True
        sp = cdata.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (px, py, pz) in enumerate(pts):
            sp.points[i].co = (px, py, pz, 1.0)
        obj = bpy.data.objects.new(name, cdata)
        obj.data.materials.append(pcb_mats[mat_key])
        col.objects.link(obj)
        _attach_rig(obj, rig_key)

        if start_f > 1:
            _key_vis_rec(obj, True, 1)
            _key_vis_rec(obj, True, start_f - 1)
        _key_vis_rec(obj, False, start_f)
        cdata.bevel_factor_start = 0.0
        cdata.bevel_factor_end = 0.02
        cdata.keyframe_insert(data_path="bevel_factor_end", frame=start_f)
        cdata.bevel_factor_end = 1.0
        cdata.keyframe_insert(data_path="bevel_factor_end", frame=end_f)
        _set_curve_interp(cdata, "BEZIER", "bevel_factor_end")
        _set_interp(obj, "CONSTANT", "hide_")

        def _spawn_plug(tag: str, p_xyz: Tuple[float, float, float], pmat_key: str, pf: int):
            if pmat_key == "none":
                return
            sx, sy, sz = (0.011, 0.008, 0.009) if "xt60" in pmat_key else ((0.009, 0.007, 0.008) if "phoenix" in pmat_key else (0.006, 0.005, 0.005))
            bm_p = bmesh.new()
            _add_box(bm_p, sx, sy, sz)
            pobj = _finish_bm(bm_p, f"PLUG_{name}_{tag}", pcb_mats[pmat_key])
            pobj.location = Vector(p_xyz)
            col.objects.link(pobj)
            _attach_rig(pobj, rig_key)
            _animate_slide(pobj, max(start_f, pf - 4), min(TOTAL_FRAMES, pf + 6), Vector((0.0, -0.022, 0.0)) if p_xyz[0] < 0.22 else Vector((0.022, 0.0, 0.0)))

        _spawn_plug("A", pts[0], plug_a, start_f + 2)
        _spawn_plug("B", pts[-1], plug_b, end_f - 4)
        return obj

    hc = pcb_world_info["pelvic_hub_8l"]["conns"]
    bc = pcb_world_info["bms_charger_4l"]["conns"]
    jc = pcb_world_info["joint_ring_6l"]["conns"]

    def _pt(v: Vector, dx=0.0, dy=0.0, dz=0.0) -> Tuple[float, float, float]:
        return (v.x + dx, v.y + dy, v.z + dz)

    def _resolve_route(rkey: str) -> List[Tuple[float, float, float]]:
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
        j_pwr = jc.get("J_PWR_48V", Vector((0.273, 0.077, 0.0)))
        j_bus_in = jc.get("J_BUS_IN", Vector((0.273, 0.154, 0.012)))
        j_phase = jc.get("J_PHASE_UVW", Vector((0.273, 0.111, -0.039)))
        j_brake = jc.get("J_BRAKE", Vector((0.273, 0.136, 0.032)))

        routes = {
            "bat_to_hub_pos": [_pt(j_pack), _pt(j_pack, 0.028, -0.008, -0.020), (0.040, -0.112, -0.020), _pt(j_bat, 0.0, -0.012, 0.002), _pt(j_bat, 0.0, 0.0, 0.002)],
            "bat_to_hub_neg": [_pt(j_pack, 0.0, 0.0, -0.004), _pt(j_pack, 0.028, -0.008, -0.026), (0.040, -0.112, -0.028), _pt(j_bat, 0.0, -0.012, -0.003), _pt(j_bat, 0.0, 0.0, -0.003)],
            "chg_to_bms_pos": [(-0.149, -0.094, 0.004), (-0.142, -0.125, 0.036), (-0.132, -0.138, 0.068), _pt(j_chg, 0.0, -0.006, 0.002), _pt(j_chg, 0.0, 0.0, 0.002)],
            "chg_to_bms_neg": [(-0.149, -0.094, -0.003), (-0.142, -0.125, 0.028), (-0.132, -0.138, 0.060), _pt(j_chg, 0.0, -0.006, -0.003), _pt(j_chg, 0.0, 0.0, -0.003)],
            "bal_a": [_pt(j_bal_a), _pt(j_bal_a, 0.0, -0.006, 0.014), (-0.053, -0.118, 0.099), (-0.053, -0.090, 0.095)],
            "bal_b": [_pt(j_bal_b), _pt(j_bal_b, 0.0, -0.006, 0.014), (-0.028, -0.118, 0.099), (-0.028, -0.090, 0.095)],
            "bms_can": [_pt(j_can_bms), (0.005, -0.126, 0.006), (0.024, -0.096, 0.006), (0.044, -0.072, 0.012)],
            "estop_sto": [_pt(j_estop), (0.036, -0.088, 0.025), (0.020, -0.084, 0.096), (0.0, -0.068, 0.114)],
            "hmi_led": [_pt(j_hmi), (0.096, -0.088, -0.030), (0.096, -0.128, 0.025), (0.060, -0.142, 0.052)],
            # Right Hip 48V + CAN-FD routed along C-arch cleanly to real JointRing-6L sockets!
            "hipr_pwr_pos": [_pt(j_chg_out), (0.146, -0.066, 0.030), (0.176, -0.042, 0.022), (0.176, 0.052, 0.014), (0.214, 0.072, 0.006), (0.264, 0.074, 0.004), _pt(j_pwr, 0.0, 0.0, 0.002)],
            "hipr_pwr_neg": [_pt(j_chg_out, 0.0, 0.0, -0.005), (0.146, -0.066, 0.022), (0.176, -0.042, 0.014), (0.176, 0.052, 0.006), (0.214, 0.072, -0.002), (0.264, 0.074, -0.004), _pt(j_pwr, 0.0, 0.0, -0.002)],
            "hipr_can": [_pt(j_can_r), (0.136, -0.064, 0.044), (0.174, -0.036, 0.034), (0.176, 0.090, 0.032), (0.228, 0.150, 0.024), (0.278, 0.154, 0.016), _pt(j_bus_in)],
            "phase_u": [_pt(j_phase, 0.0, -0.004, 0.0), (0.279, 0.104, -0.046), (0.254, 0.098, -0.048), (0.236, 0.106, -0.028)],
            "phase_v": [_pt(j_phase), (0.279, 0.111, -0.047), (0.254, 0.112, -0.049), (0.236, 0.116, -0.028)],
            "phase_w": [_pt(j_phase, 0.0, 0.004, 0.0), (0.279, 0.118, -0.046), (0.254, 0.126, -0.048), (0.236, 0.126, -0.028)],
            "brake_r": [_pt(j_brake), (0.281, 0.136, 0.038), (0.258, 0.136, 0.042), (0.238, 0.128, 0.030)],
        }
        return routes[rkey]

    st9_col = stage_cols[9]
    for ci, cspec in enumerate(CABLE_HARNESS_SPECS):
        sf = 238 + (ci % 8) * 4
        ef = min(286, sf + 20)
        _make_animated_cable(
            cspec["name"],
            _resolve_route(cspec["route"]),
            cspec["radius_m"],
            cspec["color_key"],
            sf,
            ef,
            st9_col,
            rig_key="root",
            plug_a=cspec["plug_a"],
            plug_b=cspec["plug_b"],
        )

    # Bilateral Stage 12 leg cables — segmented per telescoping rig so cables stay anchored during Stage 13!
    st12_col = stage_cols[12]
    for side, sx in (("L", -1.0), ("R", 1.0)):
        # Upper thigh segment (Hip -> Thigh inner slider) — moves with pelvis_side
        _make_animated_cable(
            f"CBL_ThighUp_48V_{side}",
            [(sx * 0.275, 0.132, -0.045), (sx * 0.304, 0.138, -0.140), (sx * 0.304, 0.138, -0.250)],
            0.0032, "wire_red", 426, 438, st12_col, rig_key=f"pelvis_{side}",
        )
        _make_animated_cable(
            f"CBL_ThighUp_CANFD_{side}",
            [(sx * 0.275, 0.142, -0.045), (sx * 0.304, 0.146, -0.140), (sx * 0.304, 0.146, -0.250)],
            0.0024, "wire_teal", 428, 440, st12_col, rig_key=f"pelvis_{side}",
        )
        # Telescoping slack bridge + Knee -> Upper Shank (moves with thigh_ext_side, anchored inside raceway!)
        _make_animated_cable(
            f"CBL_Knee_48V_{side}",
            [(sx * 0.304, 0.138, -0.195), (sx * 0.304, 0.138, -0.320), (sx * 0.285, 0.136, -0.420), (sx * 0.304, 0.134, -0.540), (sx * 0.304, 0.134, -0.640)],
            0.0032, "wire_red", 432, 444, st12_col, rig_key=f"thigh_ext_{side}",
        )
        _make_animated_cable(
            f"CBL_Knee_CANFD_{side}",
            [(sx * 0.304, 0.146, -0.195), (sx * 0.304, 0.146, -0.320), (sx * 0.285, 0.144, -0.420), (sx * 0.304, 0.142, -0.540), (sx * 0.304, 0.142, -0.640)],
            0.0024, "wire_teal", 434, 446, st12_col, rig_key=f"thigh_ext_{side}",
        )
        # Lower Shank -> Ankle (moves with shank_ext_side so NEVER detaches from ankle DF/IE!)
        _make_animated_cable(
            f"CBL_Ankle_48V_{side}",
            [(sx * 0.304, 0.134, -0.590), (sx * 0.304, 0.134, -0.735), (sx * 0.258, 0.126, -0.820)],
            0.0032, "wire_red", 436, 448, st12_col, rig_key=f"shank_ext_{side}",
        )
        _make_animated_cable(
            f"CBL_Ankle_CANFD_{side}",
            [(sx * 0.304, 0.142, -0.590), (sx * 0.304, 0.142, -0.735), (sx * 0.258, 0.136, -0.820)],
            0.0024, "wire_teal", 438, 448, st12_col, rig_key=f"shank_ext_{side}",
        )

    # ------------------------------------------------------------------
    # 4. Stage 13 Live Sizing-Adjustment Motions (Waist Slide + Telescoping!)
    # ------------------------------------------------------------------
    def _key_rig_loc(rig_obj, keys: List[Tuple[int, Tuple[float, float, float]]]):
        for f, xyz in keys:
            rig_obj.location = Vector(xyz)
            rig_obj.keyframe_insert(data_path="location", frame=f)
        _set_interp(rig_obj, "BEZIER", "location")

    # 13A: HIWIN rail waist width slide (0 -> +32 mm each side -> -18 mm each side -> 0)
    _key_rig_loc(rigs["pelvis_L"], [(1, (0, 0, 0)), (449, (0, 0, 0)), (464, (-0.032, 0, 0)), (472, (-0.032, 0, 0)), (479, (0.018, 0, 0)), (488, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_rig_loc(rigs["pelvis_R"], [(1, (0, 0, 0)), (449, (0, 0, 0)), (464, (0.032, 0, 0)), (472, (0.032, 0, 0)), (479, (-0.018, 0, 0)), (488, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])

    # 13B: Thigh (+50 mm) & Shank (+45 mm) telescoping + Root lift (+95 mm) so AFO soles stay planted!
    _key_rig_loc(rigs["thigh_ext_L"], [(1, (0, 0, 0)), (489, (0, 0, 0)), (509, (0, 0, -0.050)), (524, (0, 0, -0.050)), (542, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_rig_loc(rigs["thigh_ext_R"], [(1, (0, 0, 0)), (489, (0, 0, 0)), (509, (0, 0, -0.050)), (524, (0, 0, -0.050)), (542, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_rig_loc(rigs["shank_ext_L"], [(1, (0, 0, 0)), (489, (0, 0, 0)), (509, (0, 0, -0.045)), (524, (0, 0, -0.045)), (542, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_rig_loc(rigs["shank_ext_R"], [(1, (0, 0, 0)), (489, (0, 0, 0)), (509, (0, 0, -0.045)), (524, (0, 0, -0.045)), (542, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_rig_loc(rig_root, [(1, (0, 0, 0)), (489, (0, 0, 0)), (509, (0, 0, 0.095)), (524, (0, 0, 0.095)), (542, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])

    # ------------------------------------------------------------------
    # 5. Seamless Studio Floor at Z = -0.900 m (exact exo12dof floor!) + Reference Disc
    # ------------------------------------------------------------------
    bm_fl = bmesh.new()
    _add_box(bm_fl, 18.0, 18.0, 0.012, center=(0.0, 0.0, FLOOR_Z_M - 0.006))
    fl_obj = _finish_bm(bm_fl, "STUDIO_Floor", get_rgba_mat("floor", (0.04, 0.05, 0.075, 1.0), metallic=0.08, rough=0.68))
    studio_col.objects.link(fl_obj)

    bm_ring = bmesh.new()
    _add_annular_ring(bm_ring, 0.56, 0.545, 0.002, segs=64, center=(0.0, 0.12, FLOOR_Z_M + 0.001))
    _add_annular_ring(bm_ring, 0.36, 0.352, 0.002, segs=64, center=(0.0, 0.12, FLOOR_Z_M + 0.001))
    ring_obj = _finish_bm(bm_ring, "STUDIO_Floor_Rings", get_rgba_mat("floor_ring", (0.06, 0.62, 0.78, 1.0), metallic=0.2, rough=0.4, emission=(0.06, 0.58, 0.76, 1.0), em_strength=1.4))
    studio_col.objects.link(ring_obj)

    # 3-Point Studio Area Lights covering full height
    def _add_light(name: str, loc, rot_deg, energy: float, size: float, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot_deg]
        studio_col.objects.link(lo)

    _add_light("KEY_Light", (1.25, -1.65, 1.05), (62.0, 0.0, 38.0), 92.0, 2.2, (1.0, 0.96, 0.91))
    _add_light("FILL_Light", (-1.35, -1.35, 0.65), (72.0, 0.0, -45.0), 62.0, 2.2, (0.78, 0.88, 1.0))
    _add_light("RIM_Light", (0.45, 1.45, 0.95), (58.0, 0.0, 162.0), 82.0, 1.6, (0.85, 0.93, 1.0))

    # ------------------------------------------------------------------
    # 6. Hero Camera + Target + Camera-Parented Stage HUD Caption Banner!
    # ------------------------------------------------------------------
    cam_target = bpy.data.objects.new("CAM_Target", None)
    studio_col.objects.link(cam_target)

    cam_data = bpy.data.cameras.new("HERO_Camera")
    cam_data.lens = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 35.0
    cam_obj = bpy.data.objects.new("HERO_Camera", cam_data)
    studio_col.objects.link(cam_obj)
    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target = cam_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.camera = cam_obj

    # Camera target keys: pelvis center -> handles -> full robot center (floor + AFO clearly visible!)
    target_keys = [
        (1, 0.045, -0.020, 0.005),
        (204, 0.045, -0.020, 0.005),
        (236, 0.005, -0.090, 0.010),   # Real PCBs close-up
        (288, 0.085, -0.020, 0.010),   # Cable harnesses sweep
        (322, 0.020, -0.040, 0.015),
        (376, 0.000, -0.105, 0.025),   # Grab handles & BWS D-rings close-up!
        (448, 0.000, 0.080, -0.455),   # Full EXO-12DOF stance (both AFO feet well above HUD!)
        (488, 0.000, 0.020, -0.030),   # Waist slide close-up
        (542, 0.000, 0.080, -0.430),   # Full tall-fit telescoping view (feet planted!)
        (648, 0.000, 0.080, -0.455),   # 360° turntable
    ]
    for f, tx, ty, tz in target_keys:
        cam_target.location = (tx, ty, tz)
        cam_target.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_target, "BEZIER", "location")

    orbit_keys = [
        (1, 0.42, -0.78, 0.24),
        (58, 0.48, -0.72, 0.22),
        (116, 0.62, -0.58, 0.20),
        (148, 0.68, -0.18, 0.14),
        (174, 0.70, -0.22, 0.16),
        (204, 0.36, -0.74, 0.20),
        (236, 0.03, -0.64, 0.06),     # Crisp real KiCad PCBs close-up
        (288, 0.56, -0.52, 0.16),     # Color-coded 3D cables + Right Hip JointRing-6L
        (322, 0.46, -0.76, 0.24),
        (356, 0.42, -0.68, 0.22),     # Stage 11 grab handles & BWS D-rings
        (376, -0.38, -0.68, 0.24),    # Stage 11 end: ALL handles, brackets, D-rings & bolts seated!
        (410, 1.72, -1.96, -0.16),    # Full bilateral EXO-12DOF pull-back
        (448, 1.88, -2.14, -0.20),
        (468, 0.62, -0.94, 0.12),     # 13A Waist width wide close-up
        (488, 0.54, -0.94, 0.12),
        (516, 2.02, -2.30, -0.18),    # 13B Tall fit thigh+shank telescoping (FULL feet visible!)
        (542, 1.96, -2.22, -0.20),
    ]
    # Add 360° turntable (frames 543..648)
    for k in range(1, 13):
        fk = 542 + int(round(k * (648 - 542) / 12.0))
        ang = math.radians(-132.0 + k * 30.0)
        orbit_keys.append((fk, round(2.55 * math.cos(ang), 3), round(0.08 + 2.55 * math.sin(ang), 3), -0.12))

    for f, cx, cy, cz in orbit_keys:
        cam_obj.location = (cx, cy, cz)
        cam_obj.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_obj, "BEZIER", "location")

    # Sleek camera-parented translucent HUD banner cleanly inside bottom safe margin
    bm_hud = bmesh.new()
    _add_box(bm_hud, 0.30, 0.0148, 0.0008)
    hud_bar = _finish_bm(bm_hud, "HUD_Banner_Bar", get_rgba_mat("hud_bg", (0.02, 0.03, 0.06, 0.86), metallic=0.0, rough=0.85, alpha_override=0.86))
    hud_bar.parent = cam_obj
    hud_bar.location = (0.0, -0.090, -0.36)
    studio_col.objects.link(hud_bar)

    hud_txt_mat = get_rgba_mat("hud_text", (0.94, 0.97, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.94, 0.97, 1.0, 1.0), em_strength=1.5)
    for ev_i, ev in enumerate(STAGE_HUD_EVENTS):
        ft = bpy.data.curves.new(name=f"HUD_TXT_{ev_i+1:02d}", type="FONT")
        ft.body = ev["text"]
        ft.size = 0.0068
        ft.align_x = "CENTER"
        ft.align_y = "CENTER"
        tobj = bpy.data.objects.new(f"HUD_TXT_{ev_i+1:02d}", ft)
        tobj.data.materials.append(hud_txt_mat)
        tobj.parent = cam_obj
        tobj.location = (0.0, -0.090, -0.356)
        studio_col.objects.link(tobj)
        if ev["start"] > 1:
            _key_vis_rec(tobj, True, 1)
            _key_vis_rec(tobj, True, ev["start"] - 1)
        _key_vis_rec(tobj, False, ev["start"])
        if ev["end"] < TOTAL_FRAMES:
            _key_vis_rec(tobj, True, ev["end"] + 1)
        _set_interp(tobj, "CONSTANT", "hide_")

    # ------------------------------------------------------------------
    # 7. Manifest, Save .blend, Keyframes & Video Encoding
    # ------------------------------------------------------------------
    manifest = build_step_assembly_manifest(fps=fps, pcb_dir=pcb_dir)
    manifest["real_brep_solids"] = brep_data["solid_count"]
    manifest["drilled_hole_count"] = brep_data.get("drilled_hole_count", 0)
    manifest["limb_batch_count"] = brep_data.get("limb_batch_count", 0)
    manifest["animated_bolts_with_2phase_helical_spin"] = bolt_anim_count
    manifest["animated_nuts_with_2phase_helical_spin"] = nut_anim_count
    manifest_path = out_dir / "assembly_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    result: Dict[str, Any] = {
        "out_dir": str(out_dir),
        "manifest_path": str(manifest_path),
        "real_brep_solids": brep_data["solid_count"],
        "drilled_hole_count": brep_data.get("drilled_hole_count", 0),
        "real_kicad_pcbs": pcb_stats,
        "animated_bolts": bolt_anim_count,
        "animated_nuts": nut_anim_count,
        "total_frames": TOTAL_FRAMES,
    }

    if save_blend:
        blend_path = out_dir / "gait_robot_step_assembly.blend"
        scene.frame_set(448)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        result["blend_path"] = str(blend_path)

    if render_keyframes:
        kf_dir = out_dir / "keyframes_tmp"
        kf_dir.mkdir(parents=True, exist_ok=True)
        kp_list = []
        for st in STAGES[:12]:
            scene.frame_set(int(st["end"]))
            kp = kf_dir / f"stage_{st['stage']:02d}.png"
            scene.render.filepath = str(kp)
            bpy.ops.render.render(write_still=True)
            kp_list.append(kp)

        # Dedicated close-up verification renders (all 6 required QA PNGs)
        for fname, frame in (
            ("keyframe_stage08_real_pcbs.png", 236),
            ("keyframe_stage09_cables.png", 288),
            ("keyframe_stage11_handles.png", 376),
            ("keyframe_stage13_waist_wide.png", 468),
            ("keyframe_stage13_tall_fit.png", 516),
        ):
            scene.frame_set(frame)
            op = out_dir / fname
            scene.render.filepath = str(op)
            bpy.ops.render.render(write_still=True)
            result[fname] = str(op)

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and len(kp_list) == 12:
            contact_png = out_dir / "assembly_stages_contact_sheet.png"
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-pattern_type", "glob", "-i", str(kf_dir / "stage_*.png"),
                "-filter_complex", "scale=480:270,tile=3x4:margin=6:padding=6:color=0x0b0f18",
                str(contact_png),
            ], check=True)
            result["contact_sheet_png"] = str(contact_png)
        shutil.rmtree(kf_dir, ignore_errors=True)

    if render_video:
        frames_dir = out_dir / "frames_tmp"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.resolution_x = min(int(res_x), 960)
        scene.render.resolution_y = min(int(res_y), 540)
        for f in range(1, TOTAL_FRAMES + 1):
            scene.frame_set(f)
            scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            mp4_path = out_dir / "gait_robot_step_assembly.mp4"
            gif_path = out_dir / "gait_robot_step_assembly.gif"
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)),
                "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(mp4_path),
            ], check=True)
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)),
                "-i", str(frames_dir / "frame_%04d.png"),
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
    p = argparse.ArgumentParser(description="Real EXO-12DOF 13-stage full-robot Blender 5.3.1 assembly animator.")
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
    p.add_argument("--samples", type=int, default=16)
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args(sys.argv[1:])
    pcb_dir = pathlib.Path(args.pcb_dir) if args.pcb_dir else _default_pcb_dir()
    brep_dir = pathlib.Path(args.brep_dir) if args.brep_dir else _default_brep_dir()

    if args.export_brep_cache:
        info = export_real_exo_brep_cache(brep_dir, pathlib.Path(args.export_brep_cache))
        print(json.dumps(info, indent=2))
        return

    if args.dry_run:
        m = build_step_assembly_manifest(fps=args.fps, pcb_dir=pcb_dir)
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
        brep_cache_path=pathlib.Path(args.brep_cache),
        pcb_dir=pcb_dir,
        out_dir=pathlib.Path(args.out_dir),
        fps=args.fps,
        save_blend=args.save_blend,
        render_keyframes=args.render_keyframes,
        render_video=args.render_video,
        res_x=args.res_x,
        res_y=args.res_y,
        samples=args.samples,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
