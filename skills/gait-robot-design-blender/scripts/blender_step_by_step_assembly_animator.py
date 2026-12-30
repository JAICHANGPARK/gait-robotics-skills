#!/usr/bin/env python3
"""Real-CAD & Real-KiCad Blender 5.3.1 step-by-step exoskeleton assembly animator.

Combines:
  1) Real ``EXO-12DOF`` B-Rep hardware solids from ``asm100_pelvis_chassis_shell.py``
     (CNC Al 7075 truss spine, HIWIN HGR15R rails & HGW15CC carriages, width arms,
     forward hip C-arches, 15S4P LiFePO4 battery cassette, E-stop, grab handles,
     BWS D-rings, sculpted IP54 outer shell) + mated ``asm200_qdd_joint_actuator.py``
     (24-fin housing, 18-slot copper stator, Wolfrom 2-stage involute gears,
     RB9016 crossed-roller bearing, 48V holding brake, manual release cam).
  2) Real routed KiCad 10 ``.kicad_pcb`` boards parsed directly (pure stdlib):
     - ``gait_exo_pelvic_hub_8l.kicad_pcb`` (136x96 R3, 246 FPs, 2,197 F.Cu traces)
     - ``gait_exo_joint_ring_6l.kicad_pcb`` (OD 94 / ID 26, 148 FPs, 1,408 F.Cu traces)
     - ``gait_exo_bms_charger_4l.kicad_pcb`` (124x76 R3, 158 FPs, 1,309 F.Cu traces)
  3) Physically realistic fastener kinematics (quaternion local-axis rotation,
     ZERO gimbal lock): washer seats first -> bolt slides coaxially with 0 deg
     spin to hole entry -> bolt advances linearly while spinning continuously
     at metric pitch (sub-keyed every 90 deg so SLERP never flips backward) ->
     rear hex nuts thread onto exposed through-bolt tips.

Pure Python 3 stdlib at module top level so ``--dry-run`` and CI unit tests
run without Blender or build123d. ``build123d``, ``bpy``, ``bmesh``, and
``mathutils`` are imported lazily inside functions only.

Usage:
  1) Dry-run & real KiCad manifest verification (pure stdlib):
       uv run python blender_step_by_step_assembly_animator.py --dry-run --out manifest.json

  2) Export real B-Rep solid cache (build123d):
       uv run --offline --with build123d python blender_step_by_step_assembly_animator.py \\
         --export-brep-cache samples/blender-step-assembly/_brep_cache.json

  3) Build .blend & render stills/MP4/GIF/contact sheet in Blender 5.3.1:
       blender --background --python blender_step_by_step_assembly_animator.py -- \\
         --brep-cache samples/blender-step-assembly/_brep_cache.json \\
         --out-dir samples/blender-step-assembly \\
         --save-blend --render-keyframes --render-video --samples 16 --res-x 1280 --res-y 720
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
    {"stage": 7, "name": "Thermal Barrier, 15S4P Battery & Standoffs", "start": 175, "end": 204},
    {"stage": 8, "name": "Real KiCad PelvicHub-8L & BMS-Charger-4L", "start": 205, "end": 236},
    {"stage": 9, "name": "Handles, BWS D-Rings, Duct, Vents & E-Stop", "start": 237, "end": 262},
    {"stage": 10, "name": "EPDM O-Ring, Sculpted Shell & M3 Bolts", "start": 263, "end": 288},
]

TOTAL_FRAMES = 312
DEFAULT_FPS = 24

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

    # 1. Edge.Cuts outline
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

    # 2. Copper trace segments (F.Cu) & vias
    traces_fcu: List[List[float]] = []
    for m in re.finditer(
        r'\(segment\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)\s+\(width\s+([-\d.]+)\)\s+\(layer\s+"([^"]+)"\)',
        txt,
    ):
        x1, y1, x2, y2, w, layer = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)), m.group(6)
        if layer == "F.Cu":
            # Flip Y -> +Y up in PCB local frame (KiCad Y is downward)
            traces_fcu.append([round(x1 - cx_mm, 3), round(-(y1 - cy_mm), 3), round(x2 - cx_mm, 3), round(-(y2 - cy_mm), 3), round(w, 3)])

    vias: List[List[float]] = []
    for m in re.finditer(r"\(via\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)\s+\(size\s+([-\d.]+)\)", txt):
        vx, vy, vs = float(m.group(1)), float(m.group(2)), float(m.group(3))
        vias.append([round(vx - cx_mm, 3), round(-(vy - cy_mm), 3), round(vs, 3)])

    # 3. Footprints & Mounting holes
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
        if ref in ("J_BAT", "J_PACK_48V", "J_CHG_58V", "J_CHG_DOCK", "U_H7", "U_ECAT", "U_MCU", "J_PHASE_UVW"):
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


def _classify_brep_part(label: str) -> Tuple[int, str, Optional[str]]:
    """Map real EXO-12DOF B-Rep solid labels to (stage 1..10, fastener_role, screw_hint)."""
    lb = label
    # Stage 1: Spine, lumbar inner shell, pad, skin temp probes
    if any(k in lb for k in ("PEL_101_", "PEL_109_", "PEL_113_", "PEL_121_")):
        return 1, "part", None
    # Stage 2: HIWIN rails, detent rack & 16x M4 rail bolts
    if "FST_P04_" in lb:
        return 2, "bolt", "Y_NEG"
    if any(k in lb for k in ("PEL_104_", "PEL_107_Detent_Scale")):
        return 2, "part", None
    # Stage 3: Carriages, width arms, collars, levers, C-arches & elbow bolts
    if "FST_P16_" in lb:
        return 3, "bolt", "Y_NEG"
    if any(k in lb for k in ("PEL_105_", "PEL_102_", "PEL_102B_", "PEL_106_", "PEL_107_Width")):
        return 3, "part", None
    # Stage 4: Hip flanges, AP sliders, abd clevises & 12x M6 hip bolts
    if "FST_P01_" in lb:
        side_dir = "X_POS" if "_R_" in lb else "X_NEG"
        return 4, "bolt", side_dir
    if any(k in lb for k in ("PEL_103_", "PEL_103B_", "PEL_103C_")):
        return 4, "part", None
    # Stage 5: ASM-200A QDD core (housing, hard-stops, brake, stator, coils, rotor, Wolfrom gears, CRB)
    if lb.startswith("QDD_") and not any(k in lb for k in ("QDD_202", "QDD_226", "QDD_228", "QDD_229", "QDD_230")):
        if "QDD_203_" in lb or "QDD_222_" in lb:
            return 5, "part", None
        return 5, "part", None
    if any(k in lb for k in ("FST_Q02_", "FST_Q04_")):
        return 5, "bolt", "X_POS"
    # Stage 6: Output flange, dowels, M6 output bolts, M3 standoffs, shroud, bezel, O-ring, washers & M3 bolts
    if "FST_Q01_" in lb:
        return 6, "bolt", "X_NEG"
    if "FST_Q03_" in lb:
        return 6, "dowel", "X_NEG"
    if "FST_Q07_" in lb:
        return 6, "standoff", "X_POS"
    if "FST_Q06W_" in lb:
        return 6, "washer", "X_POS"
    if "FST_Q05_" in lb:
        return 6, "bolt", "X_POS"
    if any(k in lb for k in ("QDD_202_", "QDD_228_", "QDD_229_", "QDD_230_")):
        return 6, "part", None
    # Stage 7: Thermal barrier, 15S4P battery cassette, handle, busbar PDB, PelvicHub standoffs
    if "FST_P10_" in lb:
        return 7, "standoff", "Y_NEG"
    if any(k in lb for k in ("PEL_128_", "PEL_115_", "PEL_114C_")):
        return 7, "part", None
    # Stage 9: Handles, BWS D-rings, cooling duct, IP54 vents, E-stop, doors, charge dock
    if any(k in lb for k in ("PEL_125", "PEL_126", "PEL_COOL", "PEL_127", "PEL_129", "PEL_116", "PEL_119", "PEL_120", "PEL_110", "PEL_111")):
        return 9, "part", None
    # Stage 10: EPDM O-ring, sculpted white shell, battery hatch & perimeter fasteners
    if any(k in lb for k in ("PEL_112_", "PEL_108", "FST_P08", "FST_P09")):
        if "FST_" in lb:
            return 10, ("insert" if "Insert" in lb else "bolt"), "Y_NEG"
        return 10, "part", None
    # Fallback by prefix
    if lb.startswith("FST_"):
        return 10, "bolt", "Y_NEG"
    if lb.startswith("QDD_"):
        return 5, "part", None
    return 9, "part", None


def export_real_exo_brep_cache(brep_dir: pathlib.Path, cache_path: pathlib.Path, tolerance_mm: float = 0.45) -> Dict[str, Any]:
    """Lazily load build123d, assemble ASM-100 + mated ASM-200A, tessellate to temporary JSON."""
    import runpy
    from build123d import Axis, Location

    ns100 = runpy.run_path(str(brep_dir / "asm100_pelvis_chassis_shell.py"))
    ns200 = runpy.run_path(str(brep_dir / "asm200_qdd_joint_actuator.py"))

    raw_solids: List[Any] = []
    for s in ns100["solids"]:
        if not s.label.startswith(SKIP_PLACEHOLDER_PREFIXES):
            raw_solids.append(s)

    # Mate ASM-200A Right Hip QDD flush onto PEL_103_Hip_Flange_PCD68_R (X=+194.1, Y=+116.6, Z=0)
    # QDD_202 outer flange face is Z=78.1 -> rotate Y -90 deg (Z->-X), shift X = 194.1 + 78.1 = 272.2
    for s in ns200["solids"]:
        if s.label.startswith(SKIP_PLACEHOLDER_PREFIXES):
            continue
        mated = s.rotate(Axis.Y, -90.0).moved(Location((272.2, 116.6, 0.0)))
        mated.label = s.label
        mated.color = s.color
        raw_solids.append(mated)

    exported: List[Dict[str, Any]] = []
    for s in raw_solids:
        bb = s.bounding_box()
        verts_raw, tris_raw = s.tessellate(tolerance_mm, 0.35)
        if not verts_raw or not tris_raw:
            continue
        # Convert mm -> m (rounded 4 decimals to keep JSON compact)
        verts = [[round(v.X * 0.001, 5), round(v.Y * 0.001, 5), round(v.Z * 0.001, 5)] for v in verts_raw]
        tris = [[int(a), int(b), int(c)] for a, b, c in tris_raw]
        c = s.color
        rgba = [round(float(v), 3) for v in (c if c is not None else (0.72, 0.75, 0.80, 1.0))]
        stage, role, axis_hint = _classify_brep_part(s.label)
        exported.append({
            "label": s.label,
            "stage": stage,
            "role": role,
            "axis_hint": axis_hint,
            "rgba": rgba,
            "bbox_min_m": [round(bb.min.X * 0.001, 5), round(bb.min.Y * 0.001, 5), round(bb.min.Z * 0.001, 5)],
            "bbox_max_m": [round(bb.max.X * 0.001, 5), round(bb.max.Y * 0.001, 5), round(bb.max.Z * 0.001, 5)],
            "verts": verts,
            "tris": tris,
        })

    # Exact world placement of the 3 real KiCad 10 boards (meters, REP-103)
    pcb_placements = {
        "pelvic_hub_8l": {
            "stage": 8,
            "label": "REAL_PCB_PelvicHub_8L",
            # PEL_114: X=[4,140] -> cx=72, Y=[-60.2,-58.0] -> cy=-59.1, Z=[-48,48] -> cz=0
            "center_m": [0.072, -0.0591, 0.0],
            # Local PCB +X -> world +X, local +Y -> world +Z, local +Z (components) -> world -Y
            "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0],
            "bolt_len_m": 0.0085,
            "standoff_len_m": 0.0049,
        },
        "bms_charger_4l": {
            "stage": 8,
            "label": "REAL_PCB_BMS_Charger_4L",
            # PEL_114B: X=[-128,-4] -> cx=-66, Y=[-121.6,-120.0] -> cy=-120.8, Z=[10,86] -> cz=48
            "center_m": [-0.066, -0.1208, 0.048],
            "euler_deg": [90.0, 0.0, 0.0],
            "screw_dir": [0.0, -1.0, 0.0],
            "bolt_len_m": 0.0080,
            "standoff_len_m": 0.0040,
        },
        "joint_ring_6l": {
            "stage": 6,
            "label": "REAL_PCB_JointRing_6L",
            # QDD_226: local Z=[6.8,8.4] -> after rotY(-90) + move(272.2,116.6,0): X=[263.8,265.4] -> cx=264.6
            "center_m": [0.2646, 0.1166, 0.0],
            # Local PCB +Z (components) -> world +X (outboard toward camera!)
            "euler_deg": [0.0, 90.0, 0.0],
            "screw_dir": [1.0, 0.0, 0.0],
            "bolt_len_m": 0.0075,
            "standoff_len_m": 0.0036,
        },
    }

    payload = {
        "schema": "exo12dof_real_brep_cache_v1",
        "solid_count": len(exported),
        "pcb_placements": pcb_placements,
        "solids": exported,
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return {
        "cache_path": str(cache_path),
        "solid_count": len(exported),
        "size_mb": round(cache_path.stat().st_size / (1024 * 1024), 2),
    }


def _fastener_kinematics_spec(axis_dir: Tuple[float, float, float], pitch_m: float = 0.0007, turns: float = 4.0) -> Dict[str, Any]:
    """Return realistic 2-phase coaxial approach -> helical pitch-coupled thread-in parameters."""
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
    """Build pure-stdlib assembly manifest summarizing the 10 stages, real KiCad PCBs & fastener rules."""
    pdir = pcb_dir or _default_pcb_dir()
    pcbs_summary: Dict[str, Any] = {}
    total_fps = 0
    total_traces = 0
    total_vias = 0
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
        "schema": "gait_robot_real_cad_kicad_assembly_v2",
        "coordinate_system": "REP-103 (meters, Z-up)",
        "fps": int(fps),
        "total_frames": TOTAL_FRAMES,
        "duration_s": round(TOTAL_FRAMES / float(fps), 2),
        "stages": STAGES,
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
    """Build real EXO-12DOF CAD + real KiCad 10 PCBs + realistic quaternion fasteners in Blender 5.3.1."""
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
        bg.inputs["Strength"].default_value = 1.2

    mat_cache: Dict[str, Any] = {}

    def get_rgba_mat(name: str, rgba: Tuple[float, float, float, float], metallic: float = 0.72, rough: float = 0.30, alpha_override: Optional[float] = None, emission: Optional[Tuple[float, float, float, float]] = None):
        alpha = alpha_override if alpha_override is not None else float(rgba[3])
        key = f"{name}_{round(rgba[0],2)}_{round(rgba[1],2)}_{round(rgba[2],2)}_{round(alpha,2)}"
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
                    bsdf.inputs["Emission Strength"].default_value = 4.5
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
    }

    stage_cols = {}
    for st in STAGES:
        c = bpy.data.collections.new(f"Stage_{st['stage']:02d}")
        root_col.children.link(c)
        stage_cols[st["stage"]] = c
    studio_col = bpy.data.collections.new("Studio")
    root_col.children.link(studio_col)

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

    def _key_vis_rec(obj, hidden: bool, frame: int):
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
        for ch in obj.children:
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
        """Physically realistic 2-phase fastener animation using QUATERNIONs (ZERO gimbal lock!).

        Phase 1 (start_f .. mid_f): pure coaxial slide from approach_m -> engage_m (0 deg spin).
        Phase 2 (mid_f   .. end_f): linear pitch-coupled advance engage_m -> 0 while rotating
        continuously around ``axis_dir_world`` with sub-keyframes every 90 deg.
        """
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

        # Phase 1: Straight coaxial approach (zero rotation!)
        obj.location = end_loc + axis_n * approach_m
        obj.rotation_quaternion = q_seated
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=start_f)

        obj.location = end_loc + axis_n * engage_m
        obj.rotation_quaternion = q_seated
        obj.keyframe_insert(data_path="location", frame=mid_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=mid_f)

        # Phase 2: Pitch-coupled helical thread-in with sub-keys so SLERP spins strictly forward
        total_rad = turns * 2.0 * math.pi
        n_steps = max(8, int(turns * 4))
        for k in range(1, n_steps + 1):
            t = k / float(n_steps)
            fk = mid_f + t * (end_f - mid_f)
            theta = -total_rad * (1.0 - t)  # arrives at 0 rad cleanly at end_f
            # Left-multiply by world-axis quaternion -> pure spin around bolt shaft, ZERO wobble!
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
        """Detailed ISO 4762 SHCS with chamfered head, recessed hex socket & raised threads."""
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
        # Shank extends toward -Z from seating plane Z=0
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
        segs = 20
        ro, ri, hz = od_m * 0.5, id_m * 0.5, t_m * 0.5
        ob = [bm.verts.new((ro * math.cos(2 * math.pi * k / segs), ro * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        ot = [bm.verts.new((ro * math.cos(2 * math.pi * k / segs), ro * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        ib = [bm.verts.new((ri * math.cos(2 * math.pi * k / segs), ri * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        it = [bm.verts.new((ri * math.cos(2 * math.pi * k / segs), ri * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
            bm.faces.new((ib[kn], ib[k], it[k], it[kn]))
            bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
            bm.faces.new((ob[kn], ob[k], ib[k], ib[kn]))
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
    # 1. Build ALL real EXO-12DOF B-Rep solids (ASM-100 + mated ASM-200A)
    # ------------------------------------------------------------------
    stage_buckets: Dict[int, List[Dict[str, Any]]] = {i: [] for i in range(1, 11)}
    for sd in brep_data["solids"]:
        stage_buckets[int(sd["stage"])].append(sd)

    def _obj_from_brep_solid(sd: Dict[str, Any]):
        lb = sd["label"]
        rgba = tuple(sd["rgba"])
        is_shell_translucent = lb in ("PEL_108_PCABS_White_Backpack_Shell", "PEL_108B_Battery_QuickSwap_Hatch", "QDD_228_PCABS_White_Shroud")
        alpha_ov = 0.16 if "PEL_108" in lb else (0.26 if "QDD_228" in lb else None)
        metallic = 0.08 if is_shell_translucent else (0.10 if any(k in lb for k in ("Pad", "Liner", "ORing", "Baffle", "Barrier", "Window", "Battery", "Handle")) else 0.85)
        rough = 0.10 if is_shell_translucent else (0.55 if metallic < 0.2 else 0.28)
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
            bmin = Vector(sd["bbox_min_m"])
            bmax = Vector(sd["bbox_max_m"])
            center = (bmin + bmax) * 0.5
            size = bmax - bmin

            if role == "bolt" and any(k in lb for k in ("FST_P04", "FST_P16", "FST_P01", "FST_Q01", "FST_Q05", "FST_P08", "FST_P09")):
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                dims_sorted = sorted([size.x, size.y, size.z])
                if "M6" in lb:
                    d_m = 0.006
                elif "M4" in lb:
                    d_m = 0.004
                else:
                    d_m = 0.003
                total_len = max(dims_sorted[2], d_m * 2.5)
                head_pos = center + axis_v * (total_len * 0.5 - d_m * 1.0)
                obj = _make_shcs_bolt(lb, d_m, max(total_len - d_m * 1.0, d_m * 1.6), pcb_mats["stainless"])
                obj.location = head_pos
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = _align_z_to(axis_v)
                col.objects.link(obj)
                off = min(st_e - st_s - 10, (fastener_idx % 8) * 1)
                bs = st_s + (6 if st_num in (2, 3, 4, 6) else 4) + off
                be = min(st_e, bs + 14)
                _animate_fastener_2phase(obj, bs, be, axis_v, approach_m=0.042, engage_m=0.006, turns=4.0)
                bolt_anim_count += 1

                # Add real rear ISO 4032 hex nut on through-bolts (C-arch elbow FST_P16)
                if "FST_P16" in lb:
                    nut_pos = center - axis_v * (total_len * 0.5 + d_m * 0.45)
                    nut = _make_hex_mesh(f"NUT_{lb}", d_m * 1.68, d_m * 0.85, d_m * 0.96, pcb_mats["stainless"])
                    nut.location = nut_pos
                    nut.rotation_mode = "QUATERNION"
                    nut.rotation_quaternion = _align_z_to(-axis_v)
                    col.objects.link(nut)
                    ns = min(st_e - 8, bs + 4)
                    _animate_fastener_2phase(nut, ns, st_e, -axis_v, approach_m=0.036, engage_m=0.005, turns=4.0)
                    nut_anim_count += 1

                fastener_idx += 1
            elif role == "standoff":
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                # Shift origin to center for clean wobble-free spin!
                obj.location = (0.0, 0.0, 0.0)
                _animate_slide(obj, st_s + 8, min(st_e, st_s + 22), axis_v * 0.038)
            elif role == "washer":
                axis_v = _dir_vec_from_hint(sd["axis_hint"])
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                _animate_slide(obj, st_s + 2, min(st_e, st_s + 14), axis_v * 0.034)
            else:
                obj = _obj_from_brep_solid(sd)
                col.objects.link(obj)
                # Subtle clean directional assembly slide per stage
                if st_num == 1:
                    slide = Vector((0.0, 0.08, 0.0)) if "PEL_109" in lb or "PEL_113" in lb or "PEL_121" in lb else Vector((0.0, 0.0, 0.08))
                elif st_num == 2:
                    slide = Vector((0.0, -0.055, 0.0))
                elif st_num == 3:
                    sx_s = 0.065 if ("_R" in lb or "_1_" in lb) else -0.065
                    slide = Vector((sx_s, -0.035, 0.0))
                elif st_num == 4:
                    slide = Vector((0.065 if "_R" in lb else -0.065, 0.0, 0.0))
                elif st_num == 5:
                    slide = Vector((0.055, 0.0, 0.0))
                elif st_num == 6:
                    slide = Vector((0.065 if ("QDD_228" in lb or "QDD_229" in lb or "QDD_230" in lb) else 0.045, 0.0, 0.0))
                elif st_num == 7:
                    slide = Vector((0.0, -0.075, 0.0))
                elif st_num == 9:
                    slide = Vector((0.0, -0.065, 0.02))
                else:
                    slide = Vector((0.0, -0.095, 0.0))
                dur = 12 if "QDD_228" not in lb and "PEL_108" not in lb else 15
                s_off = 0 if not ("QDD_228" in lb or "QDD_229" in lb or "QDD_230" in lb) else 8
                _animate_slide(obj, min(st_e - 4, st_s + s_off), min(st_e, st_s + s_off + dur), slide)

    # ------------------------------------------------------------------
    # 2. Build ALL 3 REAL KiCad 10 .kicad_pcb 3D boards (merged batches!)
    # ------------------------------------------------------------------
    def _build_real_kicad_pcb(key: str, placement: Dict[str, Any]):
        pcb_path = pcb_dir / REAL_PCB_FILES[key]
        parsed = parse_kicad_pcb(pcb_path)
        outline = parsed["outline"]
        t_m = parsed["thickness_mm"] * 0.001
        st_num = int(placement["stage"])
        st_s = int(STAGES[st_num - 1]["start"])
        st_e = int(STAGES[st_num - 1]["end"])
        col = stage_cols[st_num]

        # Substrate FR-4 mesh in local PCB XY plane (Z in [-t/2, +t/2], components on +Z)
        bm_sub = bmesh.new()
        if outline["shape"] == "annulus":
            ro = outline["r_outer_mm"] * 0.001
            ri = outline["r_inner_mm"] * 0.001
            segs = 48
            hz = t_m * 0.5
            ob = [bm_sub.verts.new((ro * math.cos(2 * math.pi * k / segs), ro * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
            ot = [bm_sub.verts.new((ro * math.cos(2 * math.pi * k / segs), ro * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
            ib = [bm_sub.verts.new((ri * math.cos(2 * math.pi * k / segs), ri * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
            it = [bm_sub.verts.new((ri * math.cos(2 * math.pi * k / segs), ri * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
            for k in range(segs):
                kn = (k + 1) % segs
                bm_sub.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
                bm_sub.faces.new((ib[kn], ib[k], it[k], it[kn]))
                bm_sub.faces.new((ot[k], ot[kn], it[kn], it[k]))
                bm_sub.faces.new((ob[kn], ob[k], ib[k], ib[kn]))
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

        # Merged material-batched bmeshes for ALL copper traces, vias, ENIG pads & ALL footprints
        batches: Dict[str, Any] = {}

        def get_bm(mkey: str):
            if mkey not in batches:
                batches[mkey] = bmesh.new()
            return batches[mkey]

        z_top = t_m * 0.5
        # 1) ALL F.Cu copper traces as flat elevated quads (visible routing!)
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

        # 2) ALL vias & mounting hole ENIG rings
        bm_gold = get_bm("gold")
        for vx, vy, vs in parsed["vias"]:
            _add_cyl(bm_gold, max(vs, 0.55) * 0.0005, 0.00018, segs=6, center=(vx * 0.001, vy * 0.001, z_top + 0.00010))
        for mh in parsed["mounting_holes_mm"]:
            _add_cyl(bm_gold, 0.0032, 0.00022, segs=16, center=(mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, z_top + 0.00011))

        # 3) ALL real KiCad footprints at exact (x, y, rot_deg)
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

            # Real pads (gold)
            for px, py, pw, ph in fp["pads"][:24]:
                rx = (px * ca - py * sa) * 0.001 + fx
                ry = (px * sa + py * ca) * 0.001 + fy
                res_p = bmesh.ops.create_cube(bm_gold, size=1.0)
                for v in res_p["verts"]:
                    lx, ly = v.co.x * (pw * 0.001), v.co.y * (ph * 0.001)
                    v.co.x = lx * ca - ly * sa + rx
                    v.co.y = lx * sa + ly * ca + ry
                    v.co.z = v.co.z * 0.00018 + z_top + 0.00010

            # 3D package body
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

        # Slide real PCB cleanly onto its standoffs
        sdir = Vector(placement["screw_dir"]).normalized()
        _animate_slide(parent_obj, st_s, min(st_e - 10, st_s + 14), sdir * 0.068)

        # Real 1:1 washers + M3 SHCS bolts threading coaxially into EVERY parsed H1..H4 hole!
        rot_mat = parent_obj.rotation_euler.to_matrix()
        w_start_base = min(st_e - 8, st_s + 12)
        b_start_base = min(st_e - 6, st_s + 14)
        for idx, mh in enumerate(parsed["mounting_holes_mm"]):
            local_pt = Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, z_top + 0.0003))
            world_pt = parent_obj.location + rot_mat @ local_pt
            # Washer first
            w_obj = _make_washer_mesh(f"WASHER_{key}_M3_{idx+1:02d}", 0.007, 0.0032, 0.0007, pcb_mats["stainless"])
            w_obj.location = world_pt
            w_obj.rotation_mode = "QUATERNION"
            w_obj.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(w_obj)
            _animate_slide(w_obj, w_start_base + idx, min(st_e, w_start_base + idx + 6), sdir * 0.042)
            # Bolt 2-phase coaxial drop -> helical thread-in!
            b_obj = _make_shcs_bolt(f"BOLT_{key}_M3_{idx+1:02d}", 0.003, placement["bolt_len_m"], pcb_mats["stainless"])
            b_obj.location = world_pt + sdir * 0.0007
            b_obj.rotation_mode = "QUATERNION"
            b_obj.rotation_quaternion = _align_z_to(sdir)
            col.objects.link(b_obj)
            _animate_fastener_2phase(b_obj, b_start_base + idx, st_e, sdir, approach_m=0.046, engage_m=0.0045, turns=4.5)
            # Add BMS brass standoffs in Stage 7 if bms_charger_4l
            if key == "bms_charger_4l":
                so_pt = parent_obj.location + rot_mat @ Vector((mh["x_mm"] * 0.001, mh["y_mm"] * 0.001, -t_m * 0.5 - placement["standoff_len_m"] * 0.5))
                so_obj = _make_hex_mesh(f"STANDOFF_bms_M3_{idx+1:02d}", 0.0055, placement["standoff_len_m"], 0.0028, pcb_mats["brass"])
                so_obj.location = so_pt
                so_obj.rotation_mode = "QUATERNION"
                so_obj.rotation_quaternion = _align_z_to(sdir)
                stage_cols[7].objects.link(so_obj)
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

    # Seamless wide matte studio floor (below pelvis Z=-0.115 -> Z=-0.16)
    bm_fl = bmesh.new()
    _add_box(bm_fl, 14.0, 14.0, 0.010, center=(0.0, 0.0, -0.155))
    fl_obj = _finish_bm(bm_fl, "STUDIO_Floor", get_rgba_mat("floor", (0.04, 0.05, 0.07, 1.0), metallic=0.05, rough=0.72))
    studio_col.objects.link(fl_obj)

    # 3-Point Studio Area Lights aimed cleanly from rear-right (-Y, +X, +Z)
    def _add_light(name: str, loc, rot_deg, energy: float, size: float, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot_deg]
        studio_col.objects.link(lo)

    _add_light("KEY_Light", (0.90, -1.05, 0.72), (56.0, 0.0, 40.0), 58.0, 1.0, (1.0, 0.96, 0.91))
    _add_light("FILL_Light", (-0.85, -0.90, 0.45), (66.0, 0.0, -45.0), 32.0, 1.2, (0.78, 0.88, 1.0))
    _add_light("RIM_Light", (0.35, 0.95, 0.78), (52.0, 0.0, 162.0), 38.0, 0.9, (0.85, 0.93, 1.0))

    # Hero Camera positioned on rear-right (-Y, +X, +Z) showing real PCBs, rails, battery & QDD!
    cam_target = bpy.data.objects.new("CAM_Target", None)
    cam_target.location = (0.045, -0.020, 0.005)
    studio_col.objects.link(cam_target)

    cam_data = bpy.data.cameras.new("HERO_Camera")
    cam_data.lens = 40.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 25.0
    cam_obj = bpy.data.objects.new("HERO_Camera", cam_data)
    studio_col.objects.link(cam_obj)
    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target = cam_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.camera = cam_obj

    orbit_keys = [
        (1, 0.42, -0.78, 0.24),
        (58, 0.48, -0.72, 0.22),
        (116, 0.62, -0.58, 0.20),
        (148, 0.68, -0.18, 0.14),   # Clear view of Right Hip QDD core, coils & gears
        (174, 0.70, -0.22, 0.16),   # Real JointRing-6L PCB & shroud M3 bolts
        (204, 0.36, -0.74, 0.20),
        (236, 0.05, -0.66, 0.08),   # Crisp close-up of real KiCad PelvicHub-8L & BMS-Charger-4L!
        (288, 0.48, -0.74, 0.24),
        (312, 0.64, -0.60, 0.22),
    ]
    for f, cx, cy, cz in orbit_keys:
        cam_obj.location = (cx, cy, cz)
        cam_obj.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_obj, "BEZIER", "location")

    manifest = build_step_assembly_manifest(fps=fps, pcb_dir=pcb_dir)
    manifest["real_brep_solids"] = brep_data["solid_count"]
    manifest["animated_bolts_with_2phase_helical_spin"] = bolt_anim_count
    manifest["animated_nuts_with_2phase_helical_spin"] = nut_anim_count
    manifest_path = out_dir / "assembly_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    result: Dict[str, Any] = {
        "out_dir": str(out_dir),
        "manifest_path": str(manifest_path),
        "real_brep_solids": brep_data["solid_count"],
        "real_kicad_pcbs": pcb_stats,
        "animated_bolts": bolt_anim_count,
        "animated_nuts": nut_anim_count,
    }

    if save_blend:
        blend_path = out_dir / "gait_robot_step_assembly.blend"
        scene.frame_set(TOTAL_FRAMES)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        result["blend_path"] = str(blend_path)

    if render_keyframes:
        kf_dir = out_dir / "keyframes_tmp"
        kf_dir.mkdir(parents=True, exist_ok=True)
        kp_list = []
        for st in STAGES:
            scene.frame_set(int(st["end"]))
            kp = kf_dir / f"stage_{st['stage']:02d}.png"
            scene.render.filepath = str(kp)
            bpy.ops.render.render(write_still=True)
            kp_list.append(kp)

        # Dedicated close-up verification renders
        for fname, frame in (
            ("keyframe_stage02_bolts_mid.png", 44),
            ("keyframe_stage06_qdd_bolts.png", 174),
            ("keyframe_stage08_real_pcbs.png", 236),
            ("keyframe_stage10_final.png", TOTAL_FRAMES),
        ):
            scene.frame_set(frame)
            op = out_dir / fname
            scene.render.filepath = str(op)
            bpy.ops.render.render(write_still=True)
            result[fname] = str(op)

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and len(kp_list) == 10:
            contact_png = out_dir / "assembly_stages_contact_sheet.png"
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-pattern_type", "glob", "-i", str(kf_dir / "stage_*.png"),
                "-filter_complex", "scale=640:360,tile=2x5:margin=6:padding=6:color=0x0b0f18",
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
                "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(mp4_path),
            ], check=True)
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)),
                "-i", str(frames_dir / "frame_%04d.png"),
                "-vf", "fps=12,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
                str(gif_path),
            ], check=True)
            result["mp4_path"] = str(mp4_path)
            result["gif_path"] = str(gif_path)
        shutil.rmtree(frames_dir, ignore_errors=True)

    return result


def _parse_args(argv: List[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description="Real EXO-12DOF CAD + real KiCad 10 Blender 5.3.1 assembly animator.")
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
