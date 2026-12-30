#!/usr/bin/env python3
"""Export 100% of ALL non-COTS mechanical hardware parts of a gait robot as 3D-printable STL + multi-plate .3MF packs.

Runs via:
  uv run --with build123d --with trimesh --with matplotlib --with pillow python \
    skills/gait-robot-design-blender/scripts/export_all_parts_3dp_pack.py --preset all

Features:
  - Read-only solid extraction from build123d scripts & .step files (monkey-patches export_step/stl/gltf).
  - Explicit COTS vs Printable partitioning with ZERO silent omissions (writes cots_excluded_manifest.json).
  - Deduplicates repeated numbered instances (e.g. Planet_1..3 -> qty_per_robot=3 or 36 across 12 joints).
  - Optimal flat Z=0 bed orientation (lowest Z bounding box among principal axis orientations).
  - Auto-splits parts > 250 mm along longest XY axis into _SplitA_250mm / _SplitB_250mm desktop-ready halves
    (plus full 1-piece backup in oversized_industrial_stl/ for >=300 mm SLS/LPBF beds).
  - Honest 3-Tier process & safety classification:
      * TIER1_METAL_LPBF_OR_PA12CF_PROTO : Real human load-bearing = Metal LPBF (Ti-6Al-4V / AlSi10Mg / 17-4PH);
                                           Desktop PA12-CF/PETG-CF = FIT-CHECK & BENCH PROTOTYPE ONLY!
      * TIER2_PA12CF_SLS_OR_FDM_DIRECT   : Direct-use functional print (SLS/MJF PA12 or FDM PA12-CF/PC-ABS/ASA)
      * TIER3_TPU_95A_85A_DIRECT         : Direct-use elastomeric print (FDM TPU 95A / 85A)
  - Verifies watertight manifold via trimesh (with automatic normal/hole repair fallback).
  - Packs all printable parts onto 250 x 250 mm build plates -> multi-object slicer-ready .3mf files
    using write_3mf_from_meshes() from mold_and_3dp_dfm_audit.py.
  - Renders crisp A1-style build-plate contact sheets (assets/EXO_AllParts_3DP_BuildPlates.png,
    assets/GW1_AllParts_3DP_BuildPlates.png) using real projected XY mesh silhouettes.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import re
import runpy
import shutil
import sys
import tempfile
import time
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

warnings.filterwarnings("ignore", category=DeprecationWarning)

_MISSING_DEP: Optional[ImportError] = None
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPoly, Rectangle
    import numpy as np
    import trimesh

    import build123d as b3d
    from build123d import Box, Location, Rotation
except ImportError as _exc:
    _MISSING_DEP = _exc

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
ASSETS_DIR = REPO_ROOT / "assets"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from mold_and_3dp_dfm_audit import write_3mf_from_meshes  # noqa: E402

BED_XY = 250.0
BED_Z = 250.0
PLATE_MARGIN = 6.0
PART_GAP = 5.5

# Tessellation tuned for crisp functional print geometry + compact GitHub-friendly file sizes
STL_LIN_TOL = 0.22
STL_ANG_TOL = 0.35

# Explicit COTS exclusion regexes (recorded in cots_excluded_manifest.json)
COTS_PATTERNS: List[Tuple[str, str]] = [
    (r"^FST_", "Standard fastener / dowel / brass insert / hex standoff (COTS ISO/DIN)"),
    (r"Bearing|CRB_RB|CRB_Roller|RU42|6806|6802", "Rolling-element bearing / race / roller (COTS hardened steel)"),
    (r"HGR15|HGW15", "Precision linear guide rail / carriage (COTS HIWIN)"),
    (r"Magnet|Stator_Coil|Stator_Core|Brake_Copper|Brake_24V_Stator|Brake_Friction", "Electromagnetic motor/brake coil, core, magnet, or friction disc (COTS/wound)"),
    (r"LoadCell", "Strain-gauge GRF load cell sensor (COTS)"),
    (r"_PCB$|_PCB_|STM32|nRF54|EtherCAT|PMIC|DRV8316|BQ25792|MOSFET|DCLink_Cap|MCU_DRV", "Electronic PCB / IC / capacitor (see KiCad 10 PCB & Gerber packages)"),
    (r"ORing|Bulkhead|XT60|USBC_PD_Port|Pogo_Power_Dock|USB_C_USB4105|microSD_DM3AT|TMP1075_Hub|TMP117_Skin_Probe", "Elastomer O-ring / electrical connector / IC sensor (COTS)"),
    (r"Belt_Strap", "Woven textile webbing strap (COTS sewing / nylon)"),
]

TIER1 = "TIER1_METAL_LPBF_OR_PA12CF_PROTO"
TIER2 = "TIER2_PA12CF_SLS_OR_FDM_DIRECT"
TIER3 = "TIER3_TPU_95A_85A_DIRECT"

TIER_META: Dict[str, Dict[str, Any]] = {
    TIER1: {
        "short": "T1: Metal LPBF / PA12-CF Proto",
        "color": "#2563EB",
        "bg": "#EFF6FF",
        "material": "LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY)",
        "layer_mm": 0.20,
        "walls": 6,
        "infill_pct": 60,
        "safety": "LOAD-BEARING: MUST use Metal LPBF/CNC for human weight! Desktop FDM/PA12-CF = prototype/fit-check ONLY.",
    },
    TIER2: {
        "short": "T2: PA12-CF / SLS Direct",
        "color": "#0D9488",
        "bg": "#F0FDFA",
        "material": "SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use)",
        "layer_mm": 0.20,
        "walls": 4,
        "infill_pct": 40,
        "safety": "DIRECT FUNCTIONAL PRINT: Safe for covers, housings, cuffs, pods, collars & buckles (0.20 mm, 4 walls, 40% gyroid).",
    },
    TIER3: {
        "short": "T3: TPU 95A/85A Direct",
        "color": "#7C3AED",
        "bg": "#F5F3FF",
        "material": "FDM TPU 95A / 85A (direct-use elastomer)",
        "layer_mm": 0.20,
        "walls": 3,
        "infill_pct": 25,
        "safety": "DIRECT ELASTOMER PRINT: Skin pads, rocker outsoles, footbeds, toe bumpers & button guards (ISO 10993 sleeve if direct skin).",
    },
}


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _is_cots(label: str) -> Optional[str]:
    for pat, reason in COTS_PATTERNS:
        if re.search(pat, label, flags=re.IGNORECASE):
            return reason
    return None


def _classify_tier(label: str) -> str:
    u = label.upper()
    # Use token-boundary regexes so "OUTPUT" never matches "TPU" and "PADDLE" never matches "PAD"!
    if re.search(r"(^|_)(TPU|EVA|EPDM|OUTSOLE|FOOTBED|PAD|LINER|BUMPER|DOOR|FLAP)(_|$)", u) or "BUTTON_GUARD" in u or "IP54_USBC" in u or "IP54_IO" in u:
        return TIER3
    # Explicit Tier 1 load-bearing structural parts BEFORE generic Tier 2 keywords
    if any(k in u for k in ("CNC_", "TI64", "CFRP_", "CLEVIS", "OUTPUT_FLANGE", "OUTPUT_ARM", "BWS_", "GRAB_HANDLE", "GRAB_BRACKET", "TIEBAR", "GUSSET", "WIDTH_ARM", "SLIDER", "SPINE", "STIRRUP", "YOKE", "PLANET", "SUN_GEAR", "RING_GEAR", "ROTOR_BELL", "STATOR_LAM", "FINNED_HOUSING", "QDD_201", "QDD_202", "QDD_203", "QDD_204", "LENGTH_RAIL", "AP_SLIDER", "PIVOT_PIN", "HARDSTOP", "DETENT_PIN", "DETENT_PLUNGER", "INDEX_PIN", "HEIGHT_LOCK", "ABDUCTION")):
        return TIER1
    # Tier 2: Covers, shells, pods, cuffs, paddles, collars, buckles, levers, ducts, windows, dials, latches
    if any(k in u for k in (
        "PCABS", "PA12", "SHROUD", "COVER", "SHELL", "FAIRING", "GUARD", "COWL",
        "CUFF", "PADDLE", "POD", "CASSETTE", "DUCT", "COOL", "RF_WINDOW", "LED_",
        "BEZEL", "TRIM", "DIAL", "BUTTON", "BTN_", "COLLAR", "LEVER",
        "BUCKLE", "FIDLOCK", "LADDERLOCK", "PULLTAB", "RACEWAY", "LATCH",
        "HEEL_COUNTER", "STRAP_ARCH", "ESTOP_MUSHROOM", "ESTOP_YELLOW", "CLAMSHELL", "HMI", "CHARGE_DOCK",
    )):
        return TIER2
    return TIER1


def _canonical_name(label: str) -> str:
    """Strip trailing numeric instance indices like _1, _02, _L/_R only for numbered duplicates (keep _L/_R distinct)."""
    # Collapse trailing _1, _2, _01, _18 etc.
    m = re.match(r"^(.*)_(\d{1,2})$", label)
    if m:
        return m.group(1)
    # Collapse trailing _-1_-48 style indices? Keep clean
    return label


def _sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")


def load_script_solids(script_path: pathlib.Path, fn_fallback: Optional[str] = None) -> List[Any]:
    orig_step = getattr(b3d, "export_step", None)
    orig_stl = getattr(b3d, "export_stl", None)
    orig_gltf = getattr(b3d, "export_gltf", None)
    b3d.export_step = _noop
    b3d.export_stl = _noop
    if orig_gltf is not None:
        b3d.export_gltf = _noop
    try:
        ns = runpy.run_path(str(script_path), run_name="not_main")
    finally:
        if orig_step is not None:
            b3d.export_step = orig_step
        if orig_stl is not None:
            b3d.export_stl = orig_stl
        if orig_gltf is not None:
            b3d.export_gltf = orig_gltf
    raw = ns.get("solids")
    if (not raw or callable(raw)) and fn_fallback and fn_fallback in ns:
        raw = ns[fn_fallback]()
    if isinstance(raw, tuple):
        raw = raw[0]
    out = []
    for s in raw or []:
        lbl = getattr(s, "label", "") or "UNNAMED"
        if hasattr(s, "solids") and len(s.solids()) > 1:
            for i, sub in enumerate(s.solids(), 1):
                sub.label = getattr(sub, "label", "") or f"{lbl}_{i}"
                out.append(sub)
        else:
            out.append(s)
    return out


def load_step_solids(step_path: pathlib.Path, prefix: str) -> List[Any]:
    shape = b3d.import_step(str(step_path))
    ss = list(shape.solids()) if hasattr(shape, "solids") else [shape]
    out = []
    for i, s in enumerate(ss, 1):
        s.label = prefix if len(ss) == 1 else f"{prefix}_{i}"
        out.append(s)
    return out


def orient_flat_z0(solid: Any) -> Tuple[Any, Tuple[float, float, float]]:
    """Choose principal axis rotation minimizing Z height (flattest, fewest supports) & seat at (0,0,minZ=0)."""
    candidates = [
        Rotation(0, 0, 0),
        Rotation(90, 0, 0),
        Rotation(0, 90, 0),
    ]
    best_s = solid
    best_score = (1e18, 1e18)
    best_dims = (0.0, 0.0, 0.0)
    for rot in candidates:
        s_r = solid.moved(rot) if rot != Rotation(0, 0, 0) else solid
        bb = s_r.bounding_box()
        sx, sy, sz = float(bb.size.X), float(bb.size.Y), float(bb.size.Z)
        # Prefer smallest Z; break ties by placing longer edge along X
        score = (sz, -max(sx, sy))
        if score < best_score:
            best_score = score
            if sx < sy:
                s_r = s_r.moved(Rotation(0, 0, 90))
                bb = s_r.bounding_box()
                sx, sy, sz = float(bb.size.X), float(bb.size.Y), float(bb.size.Z)
            best_s = s_r
            best_dims = (sx, sy, sz)
    bb = best_s.bounding_box()
    cx = 0.5 * (float(bb.min.X) + float(bb.max.X))
    cy = 0.5 * (float(bb.min.Y) + float(bb.max.Y))
    seated = best_s.moved(Location((-cx, -cy, -float(bb.min.Z))))
    return seated, best_dims


def split_oversized_solid(solid: Any, limit: float = BED_XY) -> List[Tuple[str, Any]]:
    """Split any solid exceeding `limit` mm in X or Y cleanly using native OCCT split() (or trimesh fallback)."""
    bb = solid.bounding_box()
    sx, sy, sz = float(bb.size.X), float(bb.size.Y), float(bb.size.Z)
    if sx <= limit and sy <= limit and sz <= BED_Z:
        return [("", solid)]
    cx = 0.5 * (float(bb.min.X) + float(bb.max.X))
    cy = 0.5 * (float(bb.min.Y) + float(bb.max.Y))
    cz = 0.5 * (float(bb.min.Z) + float(bb.max.Z))
    if sx >= sy:
        cut_plane = b3d.Plane(origin=(cx, cy, cz), z_dir=(1.0, 0.0, 0.0))
    else:
        cut_plane = b3d.Plane(origin=(cx, cy, cz), z_dir=(0.0, 1.0, 0.0))
    try:
        a = b3d.split(solid, bisect_by=cut_plane, keep=b3d.Keep.BOTTOM)
        b = b3d.split(solid, bisect_by=cut_plane, keep=b3d.Keep.TOP)
        if a is not None and b is not None:
            a_bb = a.bounding_box()
            b_bb = b.bounding_box()
            if float(a_bb.size.X) > 1.0 and float(b_bb.size.X) > 1.0:
                a_o = orient_flat_z0(a)[0]
                b_o = orient_flat_z0(b)[0]
                out: List[Tuple[str, Any]] = []
                for lbl_s, piece in (("_SplitA", a_o), ("_SplitB", b_o)):
                    pbb = piece.bounding_box()
                    if float(pbb.size.X) > limit or float(pbb.size.Y) > limit:
                        sub = split_oversized_solid(piece, limit)
                        for sl, sp in sub:
                            out.append((f"{lbl_s}{sl}", sp))
                    else:
                        out.append((f"{lbl_s}_250mm", piece))
                return out
    except Exception as exc:
        print(f"   [split warn] OCCT split failed ({exc}); using box fallback")
    pad = 25.0
    if sx >= sy:
        half_a = Box(sx * 0.5 + pad, sy + pad, sz + pad).moved(Location((cx - (sx * 0.25 + pad * 0.5), cy, cz)))
        half_b = Box(sx * 0.5 + pad, sy + pad, sz + pad).moved(Location((cx + (sx * 0.25 + pad * 0.5), cy, cz)))
    else:
        half_a = Box(sx + pad, sy * 0.5 + pad, sz + pad).moved(Location((cx, cy - (sy * 0.25 + pad * 0.5), cz)))
        half_b = Box(sx + pad, sy * 0.5 + pad, sz + pad).moved(Location((cx, cy + (sy * 0.25 + pad * 0.5), cz)))
    a = solid & half_a
    b = solid & half_b
    return [("_SplitA_250mm", orient_flat_z0(a)[0]), ("_SplitB_250mm", orient_flat_z0(b)[0])]


def solid_to_verified_trimesh(solid: Any, stl_out: pathlib.Path, tmp_dir: pathlib.Path) -> Tuple[trimesh.Trimesh, Dict[str, Any]]:
    """Export solid to binary STL, load in trimesh, repair normals/holes if needed, and verify manifold & Z=0."""
    tmp_stl = tmp_dir / f"{stl_out.stem}.stl"
    b3d.export_stl(solid, str(tmp_stl), tolerance=STL_LIN_TOL, angular_tolerance=STL_ANG_TOL)
    mesh = trimesh.load(str(tmp_stl), force="mesh")
    if not isinstance(mesh, trimesh.Trimesh):
        mesh = trimesh.util.concatenate(mesh.dump())
    # Re-seat exact Z=0 and center XY
    bmin, bmax = mesh.bounds
    cx, cy = 0.5 * (bmin[0] + bmax[0]), 0.5 * (bmin[1] + bmax[1])
    mesh.apply_translation([-cx, -cy, -bmin[2]])
    # Repair minor OpenCASCADE stitch seams if needed
    repaired = False
    if not mesh.is_watertight:
        trimesh.repair.fix_normals(mesh)
        trimesh.repair.fix_inversion(mesh)
        trimesh.repair.fill_holes(mesh)
        repaired = True
    mesh.export(str(stl_out), file_type="stl")
    ext = mesh.extents
    stats = {
        "bbox_mm": [round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)],
        "z_min_mm": round(float(mesh.bounds[0][2]), 4),
        "triangles": int(len(mesh.faces)),
        "volume_cm3": round(abs(float(mesh.volume)) / 1000.0, 2),
        "is_watertight": bool(mesh.is_watertight),
        "repaired": repaired,
        "fits_250mm": bool(ext[0] <= BED_XY + 0.5 and ext[1] <= BED_XY + 0.5 and ext[2] <= BED_Z + 0.5),
        "stl_kb": round(stl_out.stat().st_size / 1024.0, 1),
    }
    return mesh, stats


def pack_into_plates(items: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
    """Shelf bin-packing of parts onto 250 x 250 mm build plates."""
    # Sort tallest Y descending for tight packing
    ordered = sorted(items, key=lambda d: (d["stats"]["bbox_mm"][1], d["stats"]["bbox_mm"][0]), reverse=True)
    plates: List[List[Dict[str, Any]]] = []
    cur_plate: List[Dict[str, Any]] = []
    x = PLATE_MARGIN
    y = PLATE_MARGIN
    shelf_h = 0.0
    usable = BED_XY - PLATE_MARGIN

    for it in ordered:
        sx, sy, _sz = it["stats"]["bbox_mm"]
        if sx > BED_XY - 2 * PLATE_MARGIN or sy > BED_XY - 2 * PLATE_MARGIN:
            # Give large nearly-full-bed part its own dedicated centered plate
            plates.append([{**it, "tx": BED_XY * 0.5, "ty": BED_XY * 0.5}])
            continue
        if x + sx > usable:
            x = PLATE_MARGIN
            y += shelf_h + PART_GAP
            shelf_h = 0.0
        if y + sy > usable:
            if cur_plate:
                plates.append(cur_plate)
            cur_plate = []
            x = PLATE_MARGIN
            y = PLATE_MARGIN
            shelf_h = 0.0
        cur_plate.append({**it, "tx": x + sx * 0.5, "ty": y + sy * 0.5})
        x += sx + PART_GAP
        shelf_h = max(shelf_h, sy)
    if cur_plate:
        plates.append(cur_plate)
    return plates


def render_contact_sheet(
    robot_title: str,
    robot_code: str,
    plates_info: List[Dict[str, Any]],
    total_unique: int,
    total_cots: int,
    out_png: pathlib.Path,
    asset_png: pathlib.Path,
) -> None:
    """Draw crisp A1-style build-plate contact sheet with real projected XY footprints on 250x250 mm beds."""
    n = len(plates_info)
    cols = min(4, max(2, math.ceil(math.sqrt(n * 1.4))))
    rows = max(1, math.ceil(n / cols))
    fig_w = max(15.5, cols * 3.9)
    fig_h = max(9.6, rows * 4.0 + 2.2)
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=140)

    ax_bg = fig.add_axes([0, 0, 1, 1], zorder=0)
    ax_bg.set_xlim(0, 1); ax_bg.set_ylim(0, 1); ax_bg.axis("off")
    ax_bg.add_patch(Rectangle((0, 0), 1, 1, facecolor="#F8FAFC", edgecolor="none"))
    ax_bg.add_patch(Rectangle((0.01, 0.905), 0.98, 0.085, facecolor="#0F172A", edgecolor="#0F172A"))
    ax_bg.text(0.025, 0.958, f"{robot_title} — ALL-PARTS 3D-PRINTABLE BUILD PLATES (250 × 250 × 250 mm)", color="#FFFFFF", fontsize=13.0, fontweight="bold", va="center")
    ax_bg.text(0.025, 0.925, f"100% Non-COTS Mechanical Hardware Exported ({total_unique} Unique Printables · {n} Multi-Object .3MF Plates · {total_cots} COTS Excluded w/ Manifest)", color="#CBD5E1", fontsize=8.4, va="center")
    ax_bg.text(0.975, 0.946, f"{n} PLATES READY", color="#052E16", fontsize=9.0, fontweight="bold", ha="right", va="center",
               bbox=dict(boxstyle="round,pad=0.32", facecolor="#34D399", edgecolor="#10B981"))

    # Footer legend + honest safety notice (clean spacing, zero overlap)
    ax_bg.add_patch(Rectangle((0.01, 0.012), 0.98, 0.056, facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=0.8))
    lx = 0.025
    for t_key in (TIER1, TIER2, TIER3):
        tm = TIER_META[t_key]
        ax_bg.add_patch(Rectangle((lx, 0.032), 0.015, 0.016, facecolor=tm["bg"], edgecolor=tm["color"], lw=1.6))
        ax_bg.text(lx + 0.020, 0.040, tm["short"], fontsize=6.9, fontweight="bold", color="#0F172A", va="center")
        lx += 0.165
    ax_bg.text(0.975, 0.040, "SAFETY: Tier 1 load-bearing frames MUST be Metal LPBF/CNC for human weight (Desktop PA12-CF = prototype/fit-check ONLY).",
               fontsize=6.4, color="#991B1B", fontweight="bold", ha="right", va="center")

    top_y = 0.888
    bot_y = 0.082
    pad_x = 0.018
    pad_y = 0.020
    cell_w = (1.0 - 2 * pad_x) / cols
    cell_h = (top_y - bot_y) / rows

    for idx, pinfo in enumerate(plates_info):
        r = idx // cols
        c = idx % cols
        x0 = pad_x + c * cell_w + 0.008
        y0 = top_y - (r + 1) * cell_h + pad_y * 0.5
        aw = cell_w - 0.016
        ah = cell_h - pad_y
        ax = fig.add_axes([x0, y0, aw, ah], zorder=2)
        tm = TIER_META[pinfo["tier"]]
        ax.set_facecolor("#FFFFFF")
        ax.add_patch(Rectangle((0, 0), BED_XY, BED_XY, facecolor=tm["bg"], edgecolor=tm["color"], lw=1.8, zorder=1))
        # 50 mm build-plate grid
        for g in (50, 100, 150, 200):
            ax.plot([g, g], [0, BED_XY], color="#CBD5E1", lw=0.45, ls=":", zorder=1)
            ax.plot([0, BED_XY], [g, g], color="#CBD5E1", lw=0.45, ls=":", zorder=1)
        for item in pinfo["items"]:
            mesh: trimesh.Trimesh = item["mesh"]
            tx, ty = item["tx"], item["ty"]
            # Real XY silhouette via convex hull or 2D triangle footprint sample
            verts2 = mesh.vertices[:, :2]
            try:
                from scipy.spatial import ConvexHull  # optional
                hull = ConvexHull(verts2)
                poly = verts2[hull.vertices] + np.array([tx, ty])
                ax.add_patch(MplPoly(poly, closed=True, facecolor=tm["color"], edgecolor="#0F172A", alpha=0.35, lw=0.65, zorder=3))
            except Exception:
                sx, sy, _ = item["stats"]["bbox_mm"]
                ax.add_patch(Rectangle((tx - sx * 0.5, ty - sy * 0.5), sx, sy, facecolor=tm["color"], edgecolor="#0F172A", alpha=0.32, lw=0.65, zorder=3))
            # Compact short label inside footprint only when large enough to avoid spillover
            sx, sy, _ = item["stats"]["bbox_mm"]
            if sx >= 42 and sy >= 20:
                short_lbl = item["name"].replace("_SplitA_250mm", "_A").replace("_SplitB_250mm", "_B")
                if len(short_lbl) > 15:
                    short_lbl = short_lbl[:14] + "…"
                ax.text(tx, ty, short_lbl, ha="center", va="center", fontsize=4.5, fontweight="bold", color="#0F172A", zorder=4)
        ax.set_xlim(-6, BED_XY + 6)
        ax.set_ylim(-6, BED_XY + 6)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        short_t = {TIER1: "T1", TIER2: "T2", TIER3: "T3"}[pinfo["tier"]]
        ax.set_title(f"Plate {idx+1:02d} · {short_t} · {len(pinfo['items'])} parts", fontsize=7.2, fontweight="bold", color="#0F172A", pad=4)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    asset_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=140)
    plt.close(fig)
    shutil.copy2(out_png, asset_png)
    print(f"[{robot_code}] Saved contact sheet -> {asset_png.name}")


def write_korean_guide(
    robot_title: str,
    out_dir: pathlib.Path,
    plates_info: List[Dict[str, Any]],
    manifest_rows: List[Dict[str, Any]],
    cots_rows: List[Dict[str, Any]],
    oversized_list: List[str],
) -> None:
    n_t1 = sum(1 for r in manifest_rows if r["tier"] == TIER1)
    n_t2 = sum(1 for r in manifest_rows if r["tier"] == TIER2)
    n_t3 = sum(1 for r in manifest_rows if r["tier"] == TIER3)
    n_wt = sum(1 for r in manifest_rows if r["is_watertight"])
    lines = [
        f"# {robot_title} — 전 부품 3D 프린팅 출력 가이드 (`250 × 250 × 250 mm`)",
        "",
        f"> **요약:** 비-COTS 전 기계 부품 **`{len(manifest_rows)}`개** (수밀/매니폴드 검증 **`{n_wt}/{len(manifest_rows)}`**, `Z=0` 평면 안착)를 **`{len(plates_info)}`장의 `.3mf` 빌드 플레이트**로 자동 패킹했습니다. 베어링·볼트·모터 코일·PCB·O링 등 COTS **`{len(cots_rows)}`개**는 [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)에 전량 기록했습니다.",
        "",
        "## 1. 안전 및 공정 3-Tier 분류 (반드시 준수!)",
        "",
        "| Tier | 부품 수 | 권장 공정 / 소재 | 출력 설정 | 안전 주의사항 |",
        "| :--- | :---: | :--- | :--- | :--- |",
        f"| **Tier 1** | `{n_t1}` | **금속 LPBF** (`Ti-6Al-4V` / `AlSi10Mg` / `17-4PH`) 또는 **데스크톱 `PA12-CF`** | `0.20 mm` · `6 walls` · `60% gyroid` | **실제 환자 하중 착용 시 반드시 금속 LPBF/CNC 사용!** 데스크톱 `PA12-CF`/`PETG-CF`는 **핏체크·벤치 프로토타입 전용** |",
        f"| **Tier 2** | `{n_t2}` | `SLS/MJF PA12` 또는 `FDM PA12-CF / PC-ABS / ASA` | `0.20 mm` · `4 walls` · `40% gyroid` | 외장 커버·하우징·커프·패들·칼라·버클 **실사용 직접 출력 가능** |",
        f"| **Tier 3** | `{n_t3}` | `FDM TPU 95A / 85A` | `0.20 mm` · `3 walls` · `25% gyroid` | 쿠션 패드·밑창·풋베드·토범퍼 **실사용 직접 출력 가능** (피부 접촉 시 `ISO 10993` 슬리브 병용) |",
        "",
        "## 2. `250 mm` 초과 대형 부품 자동 분할 내역",
        "",
    ]
    if oversized_list:
        for nm in oversized_list:
            lines.append(f"- **`{nm}`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)")
    else:
        lines.append("- 해당 없음 (모든 부품이 단일 `250 × 250 × 250 mm` 베드에 그대로 적재됩니다.)")
    lines += [
        "",
        "## 3. 슬라이서(Bambu Studio / PrusaSlicer / OrcaSlicer) 바로 출력 `.3mf` 목록",
        "",
        "| 플레이트 `.3mf` | Tier | 부품 수 | 소재 / 안전 |",
        "| :--- | :--- | :---: | :--- |",
    ]
    for p in plates_info:
        lines.append(f"| [`plates_3mf/{p['plate_name']}.3mf`](./plates_3mf/{p['plate_name']}.3mf) | `{p['tier_short']}` | `{len(p['items'])}` | {TIER_META[p['tier']]['material']} |")
    lines += [
        "",
        "## 4. 상세 파일",
        "- 개별 `Z=0` STL 전체: `parts_stl/*.stl`",
        "- 메타데이터/수밀 검증 결과: [`PRINT_3DP_MANIFEST.json`](./PRINT_3DP_MANIFEST.json)",
        "- 슬라이싱 설정/BOM 표: [`PRINT_3DP_BOM_AND_SETTINGS.csv`](./PRINT_3DP_BOM_AND_SETTINGS.csv)",
        "- 제외된 COTS 정량 목록: [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)",
    ]
    (out_dir / "3DP_PRINT_GUIDE.ko.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def process_robot(
    robot_code: str,
    robot_title: str,
    source_groups: List[Tuple[str, int, List[Any]]],
    out_dir: pathlib.Path,
    asset_png: pathlib.Path,
) -> Dict[str, Any]:
    """Process all solids for one robot into STLs, multi-plate .3MFs, JSON/CSV manifests, guide & contact sheet."""
    t0 = time.time()
    parts_dir = out_dir / "parts_stl"
    plates_dir = out_dir / "plates_3mf"
    oversized_dir = out_dir / "oversized_industrial_stl"
    for d in (parts_dir, plates_dir, oversized_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    cots_rows: List[Dict[str, Any]] = []
    # Deduplicate by (group_name, canonical_name) keeping first solid geometry & accumulating qty
    unique_map: Dict[Tuple[str, str], Dict[str, Any]] = {}

    for grp_name, grp_mult, solids in source_groups:
        for s in solids:
            lbl = getattr(s, "label", "") or "UNNAMED"
            reason = _is_cots(lbl)
            if reason:
                cots_rows.append({"module": grp_name, "part_name": lbl, "qty_module": 1, "qty_robot": grp_mult, "reason": reason})
                continue
            cname = _canonical_name(lbl)
            key = (grp_name, cname)
            if key not in unique_map:
                unique_map[key] = {"module": grp_name, "name": cname, "solid": s, "qty_robot": grp_mult, "instances": [lbl]}
            else:
                unique_map[key]["qty_robot"] += grp_mult
                unique_map[key]["instances"].append(lbl)

    print(f"[{robot_code}] Partitioned: {len(unique_map)} unique printable parts, {len(cots_rows)} COTS solid instances excluded")

    printable_items: List[Dict[str, Any]] = []
    oversized_names: List[str] = []

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = pathlib.Path(td)
        for (_grp, cname), entry in sorted(unique_map.items()):
            tier = _classify_tier(cname)
            seated, dims = orient_flat_z0(entry["solid"])
            if dims[0] > BED_XY or dims[1] > BED_XY or dims[2] > BED_Z:
                oversized_names.append(f"{cname} ({dims[0]:.0f}×{dims[1]:.0f}×{dims[2]:.0f} mm)")
                # Save full 1-piece backup for >=300 mm industrial SLS/LPBF beds
                solid_to_verified_trimesh(seated, oversized_dir / f"{_sanitize_filename(cname)}_FULL.stl", tmp_dir)
                halves = split_oversized_solid(seated, BED_XY)
            else:
                halves = [("", seated)]

            for suffix, h_solid in halves:
                final_name = f"{cname}{suffix}"
                # Ensure flat Z=0 after split
                h_seated, _hdims = orient_flat_z0(h_solid)
                stl_path = parts_dir / f"{_sanitize_filename(final_name)}.stl"
                mesh, stats = solid_to_verified_trimesh(h_seated, stl_path, tmp_dir)
                printable_items.append({
                    "name": final_name,
                    "source_part": cname,
                    "module": entry["module"],
                    "tier": tier,
                    "qty_robot": entry["qty_robot"],
                    "is_split": bool(suffix),
                    "stl_rel": f"parts_stl/{stl_path.name}",
                    "stats": stats,
                    "mesh": mesh,
                })

    # Pack plates grouped by Tier
    plates_info: List[Dict[str, Any]] = []
    p_idx = 1
    for tier in (TIER1, TIER2, TIER3):
        t_items = [it for it in printable_items if it["tier"] == tier]
        if not t_items:
            continue
        t_short_code = {TIER1: "T1_LPBF_PA12CF", TIER2: "T2_PA12CF_SLS", TIER3: "T3_TPU"}[tier]
        packed = pack_into_plates(t_items)
        for sub_i, plate_items in enumerate(packed, 1):
            pname = f"{robot_code}_Plate_{p_idx:02d}_{t_short_code}"
            p3mf_meshes = []
            for it in plate_items:
                m: trimesh.Trimesh = it["mesh"]
                p3mf_meshes.append({
                    "name": it["name"],
                    "vertices": m.vertices.tolist(),
                    "triangles": m.faces.tolist(),
                    "translation": (float(it["tx"]), float(it["ty"]), 0.0),
                })
            out_3mf = plates_dir / f"{pname}.3mf"
            write_3mf_from_meshes(out_3mf, p3mf_meshes, unit="millimeter", title=pname)
            plates_info.append({
                "plate_name": pname,
                "tier": tier,
                "tier_short": TIER_META[tier]["short"],
                "file_rel": f"plates_3mf/{out_3mf.name}",
                "size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
                "items": plate_items,
            })
            p_idx += 1

    # Write JSON manifests & CSV BOM
    manifest_rows = [
        {k: v for k, v in it.items() if k != "mesh"} | it["stats"]
        for it in printable_items
    ]
    for r in manifest_rows:
        r.pop("stats", None)

    summary = {
        "robot": robot_code,
        "title": robot_title,
        "bed_mm": [BED_XY, BED_XY, BED_Z],
        "unique_printable_parts": len(unique_map),
        "exported_stl_files": len(printable_items),
        "oversized_auto_split_count": len(oversized_names),
        "oversized_parts": oversized_names,
        "cots_excluded_instances": len(cots_rows),
        "plates_3mf_count": len(plates_info),
        "watertight_count": sum(1 for r in manifest_rows if r["is_watertight"]),
        "fits_250mm_count": sum(1 for r in manifest_rows if r["fits_250mm"]),
        "tier_counts": {
            TIER1: sum(1 for r in manifest_rows if r["tier"] == TIER1),
            TIER2: sum(1 for r in manifest_rows if r["tier"] == TIER2),
            TIER3: sum(1 for r in manifest_rows if r["tier"] == TIER3),
        },
        "total_stl_mb": round(sum(p.stat().st_size for p in parts_dir.glob("*.stl")) / (1024 * 1024), 2),
        "total_3mf_mb": round(sum(p.stat().st_size for p in plates_dir.glob("*.3mf")) / (1024 * 1024), 2),
        "total_oversized_mb": round(sum(p.stat().st_size for p in oversized_dir.glob("*.stl")) / (1024 * 1024), 2),
        "plates": [
            {
                "plate_name": p["plate_name"],
                "tier": p["tier"],
                "file_rel": p["file_rel"],
                "size_kb": p["size_kb"],
                "part_count": len(p["items"]),
                "parts": [it["name"] for it in p["items"]],
            }
            for p in plates_info
        ],
        "parts": manifest_rows,
    }
    (out_dir / "PRINT_3DP_MANIFEST.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "cots_excluded_manifest.json").write_text(json.dumps({"robot": robot_code, "count": len(cots_rows), "items": cots_rows}, indent=2, ensure_ascii=False), encoding="utf-8")

    with (out_dir / "PRINT_3DP_BOM_AND_SETTINGS.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Part_Name", "Module", "Qty_Per_Robot", "Tier", "Recommended_Material", "Layer_mm", "Walls", "Infill_pct", "BBox_mm", "Watertight", "Fits_250mm", "STL_KB", "STL_File"])
        for r in manifest_rows:
            tm = TIER_META[r["tier"]]
            w.writerow([r["name"], r["module"], r["qty_robot"], r["tier"], tm["material"], tm["layer_mm"], tm["walls"], tm["infill_pct"], "x".join(str(x) for x in r["bbox_mm"]), r["is_watertight"], r["fits_250mm"], r["stl_kb"], r["stl_rel"]])

    # Contact sheet + Korean guide
    render_contact_sheet(
        robot_title,
        robot_code,
        plates_info,
        len(printable_items),
        len(cots_rows),
        out_dir / f"{robot_code}_AllParts_3DP_BuildPlates.png",
        asset_png,
    )
    write_korean_guide(robot_title, out_dir, plates_info, manifest_rows, cots_rows, oversized_names)
    print(
        f"[{robot_code}] DONE in {time.time() - t0:.1f}s | "
        f"STLs={summary['exported_stl_files']} (WT={summary['watertight_count']}, <=250={summary['fits_250mm_count']}) | "
        f"Plates={summary['plates_3mf_count']} | STL={summary['total_stl_mb']}MB, 3MF={summary['total_3mf_mb']}MB, Over={summary['total_oversized_mb']}MB"
    )
    return summary


def run_exo() -> Dict[str, Any]:
    exo_brep = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
    exo_cov = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/product_design_covers"
    groups = [
        ("ASM100_Pelvis", 1, load_script_solids(exo_brep / "asm100_pelvis_chassis_shell.py")),
        ("ASM200_QDD", 6, load_script_solids(exo_brep / "asm200_qdd_joint_actuator.py")),
        ("ASM300_Thigh", 2, load_script_solids(exo_brep / "asm300_thigh_telescoping_module.py")),
        ("ASM400_Shank", 2, load_script_solids(exo_brep / "asm400_shank_telescoping_module.py")),
        ("ASM500_Foot", 2, load_script_solids(exo_brep / "asm500_afo_shoe_adjuster_module.py", fn_fallback="build_asm500")),
        ("CoolingDuct", 1, load_step_solids(exo_brep / "pelvic_cooling_duct_heatsink.step", "PEL_COOL_DUCT")),
        ("ID_Cover_01", 1, load_step_solids(exo_cov / "EXO_ID_01_Pelvis_Aero_Cowl.step", "EXO_ID_01_Pelvis_Aero_Cowl")),
        ("ID_Cover_01B", 1, load_step_solids(exo_cov / "EXO_ID_01B_IP54_IO_Flap.step", "EXO_ID_01B_IP54_IO_Flap")),
        ("ID_Cover_02", 6, load_step_solids(exo_cov / "EXO_ID_02_QDD_Joint_Shroud.step", "EXO_ID_02_QDD_Joint_Shroud")),
        ("ID_Cover_03", 2, load_step_solids(exo_cov / "EXO_ID_03_Thigh_Fairing_Shell.step", "EXO_ID_03_Thigh_Fairing_Shell")),
        ("ID_Cover_04", 2, load_step_solids(exo_cov / "EXO_ID_04_Shank_Shin_Guard.step", "EXO_ID_04_Shank_Shin_Guard")),
    ]
    return process_robot(
        "EXO",
        "EXO-12DOF Complete-SCI Clinical Exoskeleton",
        groups,
        REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts",
        ASSETS_DIR / "EXO_AllParts_3DP_BuildPlates.png",
    )


def run_gw1() -> Dict[str, Any]:
    gw1_cad = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad"
    groups = [
        ("GW1_Complete", 1, load_script_solids(gw1_cad / "gaitlite_w1_complete.py")),
    ]
    return process_robot(
        "GW1",
        "GaitLite-W1 Daily Wearable Hip Exoskeleton (2.364 kg ≤ 2.50 kg)",
        groups,
        gw1_cad / "print_3dp_all_parts",
        ASSETS_DIR / "GW1_AllParts_3DP_BuildPlates.png",
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=["exo", "gaitlite", "all"], default="all")
    args = ap.parse_args()
    if _MISSING_DEP is not None:
        print(f"ERROR: Optional CAD dependency missing ({_MISSING_DEP}). Run with: uv run --with build123d --with trimesh --with matplotlib --with pillow python {pathlib.Path(__file__).name}", file=sys.stderr)
        return 2
    if args.preset in ("exo", "all"):
        run_exo()
    if args.preset in ("gaitlite", "all"):
        run_gw1()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
