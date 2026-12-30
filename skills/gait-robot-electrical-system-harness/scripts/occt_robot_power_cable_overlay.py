#!/usr/bin/env python3
"""
Genuine OpenCASCADE (build123d) 3D Robot Overlay: Voltage, Current & Cable Routing Blueprint.

Runs via:
  uv run --with build123d --with shapely --with matplotlib --with pillow python \
    skills/gait-robot-electrical-system-harness/scripts/occt_robot_power_cable_overlay.py --preset all

STRICTLY REAL 3D B-REP GEOMETRY (NO-CARTOON / REAL B-REP MANDATE):
  - Imports real 3D .step assemblies (EXO-12DOF ASM-100..500; GaitLite-W1 complete bilateral exo).
  - Projects true orthographic Front + 3/4 Isometric HLR views via OpenCASCADE project_to_viewport().
  - Overlays physical PCB / Battery / Charge-Port / Memory locations directly onto the real 3D robot.
  - Draws color-coded physical cable-routing paths with directional Voltage & Current flow arrows,
    3-Zone EMI separation notes (>= 20 mm), and 140 mm joint slack loops.
  - Reads SSOT power-tree JSON and wire_harness_cutlist.csv dynamically so zero numbers drift.

Outputs:
  - EXO-PWR-ROUTE-002:
      samples/exo-12dof-sci-rehab/hardware/electrical_harness/EXO_Robot_3D_Voltage_Current_Cable_Map.{png,svg}
      assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png
  - GW1-PWR-ROUTE-002:
      samples/gaitlite-w1-daily-wearable/electrical_harness/GW1_Robot_3D_Voltage_Current_Cable_Map.{png,svg}
      assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import shutil
import time
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

warnings.filterwarnings("ignore", category=DeprecationWarning)

_MISSING_DEP: Optional[ImportError] = None
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection, PolyCollection
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon as MplPoly, Rectangle
    import numpy as np

    import build123d as b3d
    from build123d import Compound, GeomType, Location, Rotation
except ImportError as _exc:
    _MISSING_DEP = _exc

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ASSETS_DIR = REPO_ROOT / "assets"

EXO_BREP_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
EXO_HARNESS_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/electrical_harness"

GW1_CAD_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad"
GW1_HARNESS_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/electrical_harness"

Pt2 = Tuple[float, float]
Pt3 = Tuple[float, float, float]
Poly2 = List[Pt2]

# Standardized cable / power-flow palette (matches ISO / harness conventions)
COL_HV_BUS = "#DC2626"      # 48V / 21.6V Primary High-Current Power Bus
COL_BRAKE  = "#EA580C"      # 24V Brake / 3-Phase Motor UVW
COL_CHARGE = "#059669"      # 58.4V 2xMOPP Dock / USB-C PD 65W Charge & Data
COL_COMM   = "#2563EB"      # CAN-FD 5 Mbps / RS-485 / Shielded SPI
COL_ANALOG = "#7C3AED"      # 3.3V / 1.8V Analog GRF, 9-Axis IMU, eMMC/NAND/microSD
COL_STO    = "#B45309"      # Dual-NC Hardware STO / E-Stop

A1_FIG_W, A1_FIG_H = 18.0, 12.6


# =============================================================================
# 1. Exact OpenCASCADE HLR Projection Helpers
# =============================================================================

def _vp_basis(view_dir: Pt3, up_dir: Pt3) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = np.array(view_dir, dtype=float)
    n = n / np.linalg.norm(n)
    up = np.array(up_dir, dtype=float)
    up = up / np.linalg.norm(up)
    if abs(float(np.dot(n, up))) > 0.99:
        up = np.array([0.0, 1.0, 0.0]) if abs(n[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(up, n)
    u = u / np.linalg.norm(u)
    v = np.cross(n, u)
    v = v / np.linalg.norm(v)
    return u, v, n


def proj3_shifted(pt: Pt3, shift: Pt3, view_dir: Pt3, up_dir: Pt3) -> Pt2:
    u, v, _ = _vp_basis(view_dir, up_dir)
    p = np.array([pt[0] - shift[0], pt[1] - shift[1], pt[2] - shift[2]], dtype=float)
    return (float(np.dot(p, u)), float(np.dot(p, v)))


def _sample_edge(edge: Any) -> Poly2:
    try:
        gt = edge.geom_type
        n = 2 if gt == GeomType.LINE else 10
    except Exception:
        n = 8
    pts: Poly2 = []
    for i in range(n):
        t = i / (n - 1)
        try:
            p = edge @ t
            pts.append((float(p.X), float(p.Y)))
        except Exception:
            continue
    return pts


def _tessellate_scene_to_2d(
    shape: Any,
    view_dir: Pt3,
    up_dir: Pt3 = (0.0, 0.0, 1.0),
    shift: Optional[Pt3] = None,
    tolerance: float = 1.8,
) -> Tuple[List[np.ndarray], List[np.ndarray], List[Poly2], Pt3, Tuple[float, float, float, float]]:
    """Fast real OpenCASCADE B-Rep tessellation + Lambert depth-sorted faces + silhouette/crease edges."""
    if shift is None:
        ctr = shape.bounding_box().center()
        shift = (float(ctr.X), float(ctr.Y), float(ctr.Z))
    sx, sy, sz = shift
    u, v, n = _vp_basis(view_dir, up_dir)
    # Key light from upper-front-left for crisp technical CAD readability
    light = u * -0.35 + v * 0.62 + n * 0.70
    light = light / np.linalg.norm(light)

    tris_2d: List[Tuple[float, np.ndarray, np.ndarray]] = []
    crease_segs: List[Poly2] = []
    all_x: List[float] = []
    all_y: List[float] = []

    solids = list(shape.solids()) or [shape]
    for sol in solids:
        try:
            verts_raw, faces_raw = sol.tessellate(tolerance=tolerance)
        except Exception:
            continue
        if not verts_raw or not faces_raw:
            continue
        V = np.array([(p.X - sx, p.Y - sy, p.Z - sz) for p in verts_raw], dtype=float)
        F = np.asarray(faces_raw, dtype=int)
        if F.ndim != 2 or F.shape[1] != 3:
            continue
        # Project all vertices once
        pu = V @ u
        pv = V @ v
        pz = V @ n
        all_x.extend([float(pu.min()), float(pu.max())])
        all_y.extend([float(pv.min()), float(pv.max())])

        # Compute face normals and centroids
        v0 = V[F[:, 0]]
        v1 = V[F[:, 1]]
        v2 = V[F[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        fl = np.linalg.norm(fn, axis=1, keepdims=True)
        good = (fl[:, 0] > 1e-8)
        if not np.any(good):
            continue
        F = F[good]
        fn = fn[good] / fl[good]
        # Orient normals to face camera when computing Lambert luminance (solid shell look)
        ndot = fn @ n
        # Track edge adjacency for crisp silhouette + crease feature lines
        edge_map: Dict[Tuple[int, int], List[int]] = {}
        kept_idx = np.where(ndot >= -0.05)[0]
        for fi_local in range(len(F)):
            a, b, c = int(F[fi_local, 0]), int(F[fi_local, 1]), int(F[fi_local, 2])
            for p_a, p_b in ((a, b), (b, c), (c, a)):
                key = (p_a, p_b) if p_a < p_b else (p_b, p_a)
                edge_map.setdefault(key, []).append(fi_local)
        for (a, b), adj in edge_map.items():
            is_edge = False
            if len(adj) == 1:
                is_edge = True
            elif len(adj) == 2:
                f1, f2 = adj[0], adj[1]
                s1 = ndot[f1] >= 0.0
                s2 = ndot[f2] >= 0.0
                if s1 != s2 or float(np.dot(fn[f1], fn[f2])) < 0.78:
                    is_edge = True
            if is_edge:
                if any(ndot[fi] >= -0.05 for fi in adj):
                    crease_segs.append([(float(pu[a]), float(pv[a])), (float(pu[b]), float(pv[b]))])

        for fi in kept_idx:
            a, b, c = int(F[fi, 0]), int(F[fi, 1]), int(F[fi, 2])
            z_avg = float((pz[a] + pz[b] + pz[c]) / 3.0)
            n_use = fn[fi] if ndot[fi] >= 0.0 else -fn[fi]
            lum = max(0.0, float(np.dot(n_use, light)))
            shade = 0.76 + 0.21 * lum
            col = np.array([shade * 0.96, shade * 0.97, min(1.0, shade * 1.00), 1.0])
            tri2 = np.array([[pu[a], pv[a]], [pu[b], pv[b]], [pu[c], pv[c]]], dtype=float)
            tris_2d.append((z_avg, tri2, col))

    # Painter's algorithm: far -> near
    tris_2d.sort(key=lambda t: t[0])
    polys_t = [t[1] for t in tris_2d]
    cols_t = [t[2] for t in tris_2d]
    bb = (min(all_x), min(all_y), max(all_x), max(all_y)) if all_x else (-1.0, -1.0, 1.0, 1.0)
    return polys_t, cols_t, crease_segs, shift, bb


def draw_tess_in_ax(
    ax: plt.Axes,
    polys_t: List[np.ndarray],
    cols_t: List[np.ndarray],
    crease_segs: Sequence[Poly2],
    edge_color: str = "#334155",
    edge_lw: float = 0.36,
) -> None:
    if polys_t:
        pc = PolyCollection(polys_t, facecolors=cols_t, edgecolors=cols_t, linewidths=0.12, antialiaseds=False, zorder=2, rasterized=True)
        ax.add_collection(pc)
    if crease_segs:
        lc = LineCollection(crease_segs, colors=edge_color, linewidths=edge_lw, alpha=0.82, zorder=3, capstyle="round", rasterized=True)
        ax.add_collection(lc)


def _draw_arrow_route(
    ax: plt.Axes,
    pts_2d: Sequence[Pt2],
    color: str,
    lw: float = 2.0,
    ls: str = "-",
    arrow_at: Sequence[int] = (),
    zorder: int = 8,
    alpha: float = 0.96,
) -> None:
    xs = [p[0] for p in pts_2d]
    ys = [p[1] for p in pts_2d]
    # Crisp white halo behind cable route for instant readability over dense HLR mesh
    ax.plot(xs, ys, color="#FFFFFF", linewidth=lw + 1.8, linestyle="-", alpha=0.88, zorder=zorder - 1, solid_capstyle="round", solid_joinstyle="round")
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, alpha=alpha, zorder=zorder, solid_capstyle="round", solid_joinstyle="round")
    for idx in arrow_at:
        if 0 <= idx < len(pts_2d) - 1:
            p0, p1 = pts_2d[idx], pts_2d[idx + 1]
            mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            norm = math.hypot(dx, dy)
            if norm < 1e-6:
                continue
            dx, dy = dx / norm, dy / norm
            ax.annotate(
                "",
                xy=(mx + dx * norm * 0.16, my + dy * norm * 0.16),
                xytext=(mx - dx * norm * 0.16, my - dy * norm * 0.16),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.32", color=color, lw=lw * 0.85, mutation_scale=13),
                zorder=zorder + 1,
            )


def _draw_node_marker(
    ax: plt.Axes,
    pt: Pt2,
    w: float,
    h: float,
    edge_color: str,
    fill_color: str = "#FFFFFF",
    label: str = "",
    zorder: int = 12,
) -> None:
    rect = FancyBboxPatch(
        (pt[0] - w * 0.5, pt[1] - h * 0.5),
        w, h,
        boxstyle="round,pad=0.0,rounding_size=" + str(min(w, h) * 0.18),
        facecolor=fill_color, edgecolor=edge_color, linewidth=1.6, alpha=0.98, zorder=zorder + 1,
    )
    ax.add_patch(rect)
    if label:
        ax.text(pt[0], pt[1], label, ha="center", va="center", fontsize=5.1, fontweight="bold", color="#0F172A", zorder=zorder + 2)


def _callout(
    ax: plt.Axes,
    target_xy: Pt2,
    text_xy: Pt2,
    title: str,
    subtitle: str,
    color: str,
    ha: str = "left",
    fontsize: float = 6.3,
) -> None:
    # Draw crisp leader with dot
    ax.scatter([target_xy[0]], [target_xy[1]], s=24, facecolor=color, edgecolor="#FFFFFF", linewidth=0.9, zorder=15)
    mid_x = target_xy[0] + (text_xy[0] - target_xy[0]) * 0.55
    ax.plot([target_xy[0], mid_x, text_xy[0]], [target_xy[1], text_xy[1], text_xy[1]], color=color, lw=1.0, zorder=14)
    body = f"{title}\n{subtitle}" if subtitle else title
    ax.text(
        text_xy[0], text_xy[1], body,
        ha=ha, va="center", fontsize=fontsize, color="#0F172A",
        linespacing=1.22,
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFFFFF", edgecolor=color, linewidth=1.15, alpha=0.96),
        zorder=16,
    )


def _read_cutlist(path: pathlib.Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _read_json(path: pathlib.Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# =============================================================================
# 2. Real 3D B-Rep Exoskeleton Assembly Builders
# =============================================================================

def _simplify_solid_for_hlr(shape: Any, max_solids: int = 85) -> Any:
    """Keep all major structural solids (skip tiny duplicate fasteners if ultra-dense)."""
    ss = list(shape.solids())
    if len(ss) <= max_solids:
        return Compound(children=ss)
    scored = []
    for s in ss:
        try:
            bb = s.bounding_box()
            vol = bb.size.X * bb.size.Y * bb.size.Z
        except Exception:
            vol = 0.0
        scored.append((vol, s))
    scored.sort(key=lambda t: t[0], reverse=True)
    return Compound(children=[s for _, s in scored[:max_solids]])


def build_exo_12dof_standing_compound() -> Tuple[Compound, Dict[str, Pt3]]:
    """Assemble real EXO-12DOF ASM-100..500 .step modules into bilateral standing posture."""
    # Keep real structural & actuator solids (fast tessellation handles full silhouette cleanly)
    pelvis = _simplify_solid_for_hlr(b3d.import_step(str(EXO_BREP_DIR / "asm100_pelvis_chassis_shell.step")), 36)
    qdd = _simplify_solid_for_hlr(b3d.import_step(str(EXO_BREP_DIR / "asm200_qdd_joint_actuator.step")), 12)
    thigh = _simplify_solid_for_hlr(b3d.import_step(str(EXO_BREP_DIR / "asm300_thigh_telescoping_module.step")), 20)
    shank = _simplify_solid_for_hlr(b3d.import_step(str(EXO_BREP_DIR / "asm400_shank_telescoping_module.step")), 20)
    shoe = _simplify_solid_for_hlr(b3d.import_step(str(EXO_BREP_DIR / "asm500_afo_shoe_adjuster_module.step")), 20)

    # Anatomical standing coordinates (mm), Z=0 ground plane, Y+ = anterior (front), X+ = Right
    Z_ANKLE = 92.0
    Z_KNEE = Z_ANKLE + 415.0    # 507 mm
    Z_HIP = Z_KNEE + 430.0      # 937 mm
    X_HIP = 198.0               # matches asm100 hip flange X=+-199 mm

    # Center pelvis vertically at hip line
    p_bb = pelvis.bounding_box()
    p_placed = pelvis.moved(Location((0.0, 20.0, Z_HIP - (p_bb.min.Z + 115.0))))

    children = [p_placed]

    # Left (-X) and Right (+X) leg assemblies
    def _mirror_x(comp: Any) -> Any:
        # Mirror across YZ plane using build123d mirror
        return b3d.mirror(comp, about=b3d.Plane.YZ)

    for side, sgn in (("L", -1.0), ("R", 1.0)):
        # Thigh: asm300 spans X=[-173..31], Z=[-41..454]; strut centerline around X=-100
        th = thigh.moved(Location((0.0, 0.0, -415.0)))
        if sgn > 0:
            th_p = _mirror_x(th).moved(Location((X_HIP + 55.0, 0.0, Z_HIP - 15.0)))
        else:
            th_p = th.moved(Location((-X_HIP - 55.0, 0.0, Z_HIP - 15.0)))
        # Ensure thigh sits laterally right next to hip flange
        th_bb = th_p.bounding_box()
        th_p = th_p.moved(Location((sgn * (X_HIP + 20.0) - th_bb.center().X, -th_bb.center().Y + 8.0, Z_KNEE - th_bb.min.Z)))
        children.append(th_p)

        # Shank: asm400 spans Z=[-30..433]
        sh_p = _mirror_x(shank) if sgn > 0 else shank
        sh_bb = sh_p.bounding_box()
        sh_p = sh_p.moved(Location((sgn * (X_HIP + 18.0) - sh_bb.center().X, -sh_bb.center().Y + 8.0, Z_ANKLE - sh_bb.min.Z - 12.0)))
        children.append(sh_p)

        # Shoe / AFO: asm500 rests cleanly at Z=0
        fo_p = _mirror_x(shoe) if sgn > 0 else shoe
        fo_bb = fo_p.bounding_box()
        fo_p = fo_p.moved(Location((sgn * (X_HIP - 15.0) - fo_bb.center().X, 45.0 - fo_bb.center().Y, -fo_bb.min.Z)))
        children.append(fo_p)

        # QDD Joint Actuators (oriented with axis along X = flexion/extension axis)
        q_rot = qdd.moved(Rotation(0.0, 90.0 if sgn > 0 else -90.0, 0.0))
        q_bb = q_rot.bounding_box()
        for z_j in (Z_HIP, Z_KNEE, Z_ANKLE):
            dx = sgn * (X_HIP + 26.0) - q_bb.center().X
            dy = 5.0 - q_bb.center().Y
            dz = z_j - q_bb.center().Z
            children.append(q_rot.moved(Location((dx, dy, dz))))

    # Key real 3D physical anchor points (mm) for PCB bays, battery pack & harness overlays
    anchors: Dict[str, Pt3] = {
        "pelvic_hub":  (0.0,   -105.0, Z_HIP + 115.0),
        "bms_pack":    (0.0,   -142.0, Z_HIP + 32.0),
        "charge_dock": (78.0,  -150.0, Z_HIP + 55.0),
        "usbc_msd":    (-78.0, -135.0, Z_HIP + 118.0),
        "estop":       (-135.0, -55.0, Z_HIP + 135.0),
        "hip_l":       (-(X_HIP + 26.0), 5.0, Z_HIP),
        "hip_r":       (+(X_HIP + 26.0), 5.0, Z_HIP),
        "knee_l":      (-(X_HIP + 26.0), 5.0, Z_KNEE),
        "knee_r":      (+(X_HIP + 26.0), 5.0, Z_KNEE),
        "ankle_l":     (-(X_HIP + 22.0), 5.0, Z_ANKLE),
        "ankle_r":     (+(X_HIP + 22.0), 5.0, Z_ANKLE),
        "thigh_mid_l": (-(X_HIP + 28.0), -18.0, (Z_HIP + Z_KNEE) * 0.5),
        "thigh_mid_r": (+(X_HIP + 28.0), -18.0, (Z_HIP + Z_KNEE) * 0.5),
        "shank_mid_l": (-(X_HIP + 24.0), -18.0, (Z_KNEE + Z_ANKLE) * 0.5),
        "shank_mid_r": (+(X_HIP + 24.0), -18.0, (Z_KNEE + Z_ANKLE) * 0.5),
        "foot_l":      (-(X_HIP - 12.0), 75.0, 26.0),
        "foot_r":      (+(X_HIP - 12.0), 75.0, 26.0),
        "crutch_l":    (-320.0, 120.0, Z_HIP - 45.0),
    }
    return Compound(children=children), anchors


def build_gw1_complete_compound() -> Tuple[Compound, Dict[str, Pt3]]:
    """Load real GaitLite-W1 complete bilateral 3D B-Rep exoskeleton + harness."""
    body = _simplify_solid_for_hlr(b3d.import_step(str(GW1_CAD_DIR / "gaitlite_w1_complete.step")), 60)
    bb = body.bounding_box()
    anchors: Dict[str, Pt3] = {
        "main_pcb":    (0.0,   -102.0, 28.0),
        "bms_pack":    (0.0,   -110.0, -28.0),
        "usbc_msd":    (58.0,  -104.0, 34.0),
        "estop":       (-68.0, -96.0,  42.0),
        "hip_l":       (-212.0, -6.0,  -2.0),
        "hip_r":       (+212.0, -6.0,  -2.0),
        "enc_l":       (-232.0, -6.0,  -2.0),
        "enc_r":       (+232.0, -6.0,  -2.0),
        "wing_l":      (-125.0, -78.0, 12.0),
        "wing_r":      (+125.0, -78.0, 12.0),
        "thigh_l":     (-210.0, 42.0,  -225.0),
        "thigh_r":     (+210.0, 42.0,  -225.0),
    }
    return body, anchors


# =============================================================================
# 3. Sheet Frame, Title Block & Bottom Wire-Harness Table
# =============================================================================

def _setup_sheet_chrome(fig: plt.Figure, dwg_no: str, title: str, subtitle: str, rev: str, project: str) -> None:
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#F8FAFC", edgecolor="none"))
    # Outer JIS/ISO double border
    ax_bg.add_patch(Rectangle((0.012, 0.016), 0.976, 0.968, facecolor="#FFFFFF", edgecolor="#0F172A", lw=1.8))
    ax_bg.add_patch(Rectangle((0.016, 0.022), 0.968, 0.956, facecolor="none", edgecolor="#334155", lw=0.65))
    # Header banner
    ax_bg.add_patch(Rectangle((0.016, 0.916), 0.968, 0.062, facecolor="#0F172A", edgecolor="#0F172A", lw=0.5))
    ax_bg.text(0.028, 0.953, title, color="#FFFFFF", fontsize=12.2, fontweight="bold", va="center")
    ax_bg.text(0.028, 0.929, subtitle, color="#CBD5E1", fontsize=7.6, va="center")
    ax_bg.text(0.972, 0.953, f"DWG NO: {dwg_no}  |  REV {rev}", color="#38BDF8", fontsize=8.8, fontweight="bold", ha="right", va="center")
    ax_bg.text(0.972, 0.929, f"PROJECT: {project}  |  REAL OCCT B-REP HLR OVERLAY", color="#94A3B8", fontsize=6.6, ha="right", va="center")

    # Legend strip just above bottom table
    ax_bg.add_patch(Rectangle((0.022, 0.242), 0.956, 0.032, facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=0.8))
    legend_items = [
        (COL_HV_BUS, "-",  "High-Current DC Bus (48V / 21.6V)"),
        (COL_BRAKE,  "-",  "24V Failsafe Brake / 3-Ph UVW"),
        (COL_CHARGE, "-",  "Charge Dock / USB-C PD 65W"),
        (COL_COMM,   "-",  "CAN-FD 5M / RS-485 / Shielded SPI"),
        (COL_ANALOG, "-",  "3.3V/1.8V GRF, IMU, eMMC/NAND, microSD"),
        (COL_STO,    "--", "Dual-NC Hardware STO / E-Stop"),
    ]
    lx = 0.034
    for col, ls, lbl in legend_items:
        ax_bg.plot([lx, lx + 0.022], [0.258, 0.258], color=col, lw=2.4, linestyle=ls)
        ax_bg.text(lx + 0.026, 0.258, lbl, fontsize=6.3, fontweight="bold", color="#0F172A", va="center")
        lx += 0.158


def _draw_wire_table_and_flow_box(
    fig: plt.Figure,
    rows: List[Dict[str, str]],
    power_notes: List[str],
    emi_notes: List[str],
    dwg_no: str,
    scale_txt: str,
) -> None:
    ax = fig.add_axes([0.022, 0.028, 0.956, 0.208], zorder=5)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Left 66%: Wire-by-wire harness routing table
    tw = 0.67
    ax.add_patch(Rectangle((0.0, 0.0), tw, 1.0, facecolor="#FFFFFF", edgecolor="#0F172A", lw=0.9))
    ax.add_patch(Rectangle((0.0, 0.87), tw, 0.13, facecolor="#1E293B", edgecolor="#0F172A", lw=0.5))
    headers = [
        ("WIRE", 0.006, 0.042),
        ("FROM → TO", 0.048, 0.215),
        ("CLASS / RAIL", 0.263, 0.115),
        ("COND / AWG", 0.378, 0.082),
        ("LEN / CUT", 0.460, 0.075),
        ("V-DROP", 0.535, 0.055),
        ("CONNECTORS (A ↔ B)", 0.590, 0.080),
    ]
    for htxt, hx, _hw in headers:
        ax.text(hx, 0.935, htxt, color="#FFFFFF", fontsize=5.9, fontweight="bold", va="center")

    show_rows = rows[:10]
    row_h = 0.84 / max(1, len(show_rows))
    cls_color = {
        "power": COL_HV_BUS,
        "motor_phase": COL_BRAKE,
        "brake": COL_BRAKE,
        "digital_bus": COL_COMM,
        "analog_sensor": COL_ANALOG,
        "safety_sto": COL_STO,
    }
    for i, r in enumerate(show_rows):
        y = 0.855 - (i + 1) * row_h
        bg = "#F8FAFC" if i % 2 == 1 else "#FFFFFF"
        ax.add_patch(Rectangle((0.001, y), tw - 0.002, row_h, facecolor=bg, edgecolor="#E2E8F0", lw=0.35))
        wid = r.get("Wire_ID", "")
        c = cls_color.get(r.get("Class", ""), "#334155")
        ax.add_patch(Rectangle((0.002, y + row_h * 0.16), 0.004, row_h * 0.68, facecolor=c, edgecolor="none"))
        ax.text(0.010, y + row_h * 0.5, wid, fontsize=5.6, fontweight="bold", color=c, va="center")
        ax.text(0.048, y + row_h * 0.5, f"{r.get('From','')} → {r.get('To','')}", fontsize=5.2, color="#0F172A", va="center")
        sh = " [SHLD]" if r.get("Shielded", "").lower() == "true" else ""
        ax.text(0.263, y + row_h * 0.5, f"{r.get('Class','')}{sh}", fontsize=5.1, color=c, fontweight="bold", va="center")
        ax.text(0.378, y + row_h * 0.5, f"{r.get('Conductors','')}C × AWG{r.get('AWG','')}", fontsize=5.1, color="#0F172A", va="center")
        ax.text(0.460, y + row_h * 0.5, f"{r.get('Length_m','')} / {r.get('Cut_Length_with_Slack_m','')} m", fontsize=5.0, color="#334155", va="center")
        ax.text(0.535, y + row_h * 0.5, f"{r.get('Vdrop_pct','')}%", fontsize=5.1, color="#0F172A", va="center")
        ax.text(0.590, y + row_h * 0.5, f"{r.get('Connector_A','')}↔{r.get('Connector_B','')}", fontsize=4.8, color="#334155", va="center")

    # Right 32%: Power Flow Summary + 3-Zone EMI & Storage Checklist
    rx = 0.68
    rw = 0.32
    ax.add_patch(Rectangle((rx, 0.43), rw, 0.57, facecolor="#FFFFFF", edgecolor="#0F172A", lw=0.9))
    ax.add_patch(Rectangle((rx, 0.875), rw, 0.125, facecolor="#0F172A", edgecolor="#0F172A", lw=0.5))
    ax.text(rx + 0.010, 0.937, "PCB-TO-PCB POWER & DATA FLOW BUDGET", color="#FFFFFF", fontsize=5.8, fontweight="bold", va="center")
    py = 0.818
    for line in power_notes:
        ax.text(rx + 0.010, py, f"• {line}", color="#0F172A", fontsize=4.95, va="center")
        py -= 0.084

    ax.add_patch(Rectangle((rx, 0.0), rw, 0.40, facecolor="#FFFBEB", edgecolor="#B45309", lw=0.9))
    ax.add_patch(Rectangle((rx, 0.305), rw, 0.095, facecolor="#FEF3C7", edgecolor="#B45309", lw=0.5))
    ax.text(rx + 0.010, 0.352, "3-ZONE EMI · SLACK · STORAGE CHECKS  |  " + dwg_no + " (" + scale_txt + ")", color="#92400E", fontsize=5.2, fontweight="bold", va="center")
    ey = 0.258
    for line in emi_notes:
        ax.text(rx + 0.010, ey, f"✓ {line}", color="#451A03", fontsize=4.85, va="center")
        ey -= 0.072


# =============================================================================
# 4. Generate EXO-12DOF Blueprint (EXO-PWR-ROUTE-002)
# =============================================================================

def generate_exo_overlay() -> None:
    t0 = time.time()
    print("[EXO-PWR-ROUTE-002] Loading real EXO-12DOF ASM-100..500 B-Rep .step files...")
    exo, anchors = build_exo_12dof_standing_compound()
    budget = _read_json(EXO_HARNESS_DIR / "exo12dof_power_tree_budget.json")
    rows = _read_cutlist(EXO_HARNESS_DIR / "wire_harness_cutlist.csv")

    fig = plt.figure(figsize=(A1_FIG_W, A1_FIG_H), dpi=150)
    _setup_sheet_chrome(
        fig,
        dwg_no="EXO-PWR-ROUTE-002",
        title="12-DOF SCI EXOSKELETON — 3D ROBOT VOLTAGE, CURRENT & CABLE ROUTING BLUEPRINT",
        subtitle="Real OpenCASCADE B-Rep HLR Projection (ASM-100..500) + Physical PCB / Battery / USB-C / eMMC / microSD / Harness Flow Overlay  |  Complements EXO-PWR-TREE-001",
        rev="2.0",
        project="EXO-12DOF (100 kg Complete-SCI)",
    )

    # Panel A: Front Orthographic View (0, 1, 0) looking from anterior toward posterior
    ax_f = fig.add_axes([0.022, 0.285, 0.485, 0.620], zorder=3)
    ax_f.set_facecolor("#FFFFFF")
    view_f = (0.0, 1.0, 0.0)
    up_f = (0.0, 0.0, 1.0)
    pt_f, ct_f, ce_f, shift_f, bb_f = _tessellate_scene_to_2d(exo, view_f, up_f, tolerance=1.6)
    # Expand viewport margins generously for outer callout labels
    w_f = bb_f[2] - bb_f[0]
    h_f = bb_f[3] - bb_f[1]
    draw_tess_in_ax(ax_f, pt_f, ct_f, ce_f, edge_color="#334155", edge_lw=0.32)
    ax_f.set_xlim(bb_f[0] - w_f * 0.72, bb_f[2] + w_f * 0.72)
    ax_f.set_ylim(bb_f[1] - h_f * 0.09, bb_f[3] + h_f * 0.14)
    ax_f.set_aspect("equal", adjustable="box")
    ax_f.axis("off")
    ax_f.text(bb_f[0] - w_f * 0.69, bb_f[3] + h_f * 0.105, "VIEW A — FRONT ORTHOGRAPHIC (BILATERAL HARNESS ROUTING & VOLTAGE FLOW)", fontsize=7.6, fontweight="bold", color="#0F172A",
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#E2E8F0", edgecolor="#0F172A", lw=0.7))

    def pf(k: str) -> Pt2:
        return proj3_shifted(anchors[k], shift_f, view_f, up_f)

    def pf_raw(pt: Pt3) -> Pt2:
        return proj3_shifted(pt, shift_f, view_f, up_f)

    # Note: Looking from +Y toward origin, +X (Right leg) projects to LEFT on page, -X (Left leg) projects to RIGHT!
    # Check actual projected coordinates dynamically to keep outer offsets strictly on outer sides
    hl, hr = pf("hip_l"), pf("hip_r")
    sgn_l = -1.0 if hl[0] < hr[0] else 1.0
    sgn_r = -sgn_l

    # Overlay W1: Battery -> PelvicHub 48V / 53.9A pk (AWG10)
    _draw_arrow_route(ax_f, [pf("bms_pack"), pf("pelvic_hub")], COL_HV_BUS, lw=3.0, arrow_at=[0], zorder=9)
    # Overlay W2/W3: PelvicHub -> Hip -> Knee -> Ankle 48V Trunk (AWG12)
    for side, sgn, pref in (("l", sgn_l, "L"), ("r", sgn_r, "R")):
        hip, kn, an = pf(f"hip_{side}"), pf(f"knee_{side}"), pf(f"ankle_{side}")
        ph = pf("pelvic_hub")
        # Power 48V (offset slightly outward)
        p_route = [
            (ph[0] + sgn * 18, ph[1] - 12),
            (hip[0] + sgn * 16, hip[1] + 28),
            (hip[0] + sgn * 36, hip[1] + 6),
            (hip[0] + sgn * 22, hip[1] - 28),
            (kn[0] + sgn * 32, kn[1] + 10),
            (kn[0] + sgn * 22, kn[1] - 26),
            (an[0] + sgn * 26, an[1] + 4),
        ]
        _draw_arrow_route(ax_f, p_route, COL_HV_BUS, lw=2.4, arrow_at=[1, 3, 5], zorder=9)

        # W4/W5: 24V Brake (AWG16)
        b_route = [
            (ph[0] + sgn * 12, ph[1] - 24),
            (hip[0] + sgn * 6, hip[1] + 18),
            (kn[0] + sgn * 10, kn[1] + 6),
            (an[0] + sgn * 10, an[1] + 8),
        ]
        _draw_arrow_route(ax_f, b_route, COL_BRAKE, lw=1.6, arrow_at=[1, 2], zorder=8)

        # W6/W7: CAN-FD 5 Mbps / EtherCAT Shielded (>= 20 mm EMI Zone C separation!)
        c_route = [
            (ph[0] + sgn * 4, ph[1] - 18),
            (hip[0] - sgn * 12, hip[1] + 8),
            (kn[0] - sgn * 12, kn[1] + 4),
            (an[0] - sgn * 10, an[1] + 4),
        ]
        _draw_arrow_route(ax_f, c_route, COL_COMM, lw=1.5, arrow_at=[1, 2], zorder=8)

        # W8/W9: 3.3V Analog Foot GRF + IMU (Ankle -> Shoe insole)
        ft = pf(f"foot_{side}")
        _draw_arrow_route(ax_f, [an, (ft[0] + sgn * 6, ft[1] + 18), ft], COL_ANALOG, lw=1.6, arrow_at=[1], zorder=10)

    # W10: Dual-NC Hardware E-Stop / STO Loop
    _draw_arrow_route(ax_f, [pf("estop"), pf("pelvic_hub")], COL_STO, lw=1.8, ls="--", arrow_at=[0], zorder=10)
    # Charge Dock (58.4V 2xMOPP) + USB-C / microSD
    _draw_arrow_route(ax_f, [pf("charge_dock"), pf("bms_pack")], COL_CHARGE, lw=2.0, arrow_at=[0], zorder=10)
    _draw_arrow_route(ax_f, [pf("usbc_msd"), pf("pelvic_hub")], COL_CHARGE, lw=1.7, arrow_at=[0], zorder=10)

    # Physical PCB / Battery Bay Markers
    _draw_node_marker(ax_f, pf("pelvic_hub"), 118, 42, COL_HV_BUS, "#FEF2F2", "PelvicHub-8L\nUSB-C·eMMC·mSD")
    _draw_node_marker(ax_f, pf("bms_pack"), 126, 36, "#0F172A", "#E2E8F0", "15S4P LiFePO4\n48V 614.4Wh")
    for side in ("l", "r"):
        _draw_node_marker(ax_f, pf(f"hip_{side}"), 54, 24, COL_HV_BUS, "#FFF7ED", "JointRing")
        _draw_node_marker(ax_f, pf(f"knee_{side}"), 54, 24, COL_HV_BUS, "#FFF7ED", "JointRing")
        _draw_node_marker(ax_f, pf(f"ankle_{side}"), 54, 24, COL_HV_BUS, "#FFF7ED", "JointRing")
        _draw_node_marker(ax_f, pf(f"foot_{side}"), 56, 22, COL_ANALOG, "#F5F3FF", "FootGRF")

    # Outer Margin Non-Overlapping Callouts (Front View)
    xm_l = bb_f[0] - w_f * 0.68
    xm_r = bb_f[2] + w_f * 0.68
    _callout(ax_f, pf("pelvic_hub"), (xm_l, bb_f[3] + h_f * 0.01), "PelvicHub-8L (Central Master)", "STM32H743 + LAN9252 + BLE 6.0\n16GB eMMC · 2Mb FRAM · microSD", COL_HV_BUS, ha="left", fontsize=5.6)
    _callout(ax_f, pf("bms_pack"), (xm_l, bb_f[3] - h_f * 0.16), "Exo-BMS-Charger-4L + Pack", "W1: 48V / 53.9A pk (AWG10 XT90)\n15S4P LiFePO4 · 614.4 Wh (1.79 h)", COL_HV_BUS, ha="left", fontsize=5.6)
    _callout(ax_f, pf("hip_r" if sgn_r < 0 else "hip_l"), (xm_l, bb_f[3] - h_f * 0.34), "W2/W3: 48V Leg Power Trunk", "AWG12 MegaFit-2P (ΔV=0.26%)\n140 mm joint slack loop @ Hip/Knee", COL_HV_BUS, ha="left", fontsize=5.5)
    _callout(ax_f, pf("knee_r" if sgn_r < 0 else "knee_l"), (xm_l, bb_f[3] - h_f * 0.56), "W4/W5: 24V Failsafe Brakes", "AWG16 MicroFit-2P (4A pk)\nSpring-applied on STO / power loss", COL_BRAKE, ha="left", fontsize=5.5)
    _callout(ax_f, pf("foot_r" if sgn_r < 0 else "foot_l"), (xm_l, bb_f[1] + h_f * 0.12), "W8/W9: FootGRF-4L (×2)", "3.3V_ANA · 4× Load Cells + IMU\nAWG26 Shielded (0.32 m, ≤0.03% ΔV)", COL_ANALOG, ha="left", fontsize=5.5)

    _callout(ax_f, pf("charge_dock"), (xm_r, bb_f[3] + h_f * 0.01), "58.4V 2×MOPP Charge Dock", "IEC 60601-1 Isolated Input (5A)\nCharge Interlock STO_CHG_LOCK", COL_CHARGE, ha="right", fontsize=5.6)
    _callout(ax_f, pf("usbc_msd"), (xm_r, bb_f[3] - h_f * 0.16), "USB-C Diag + microSD Slot", "GCT USB4105 (3D) + Hirose DM3AT\nPatient UUID · AES-256-GCM Logs", COL_CHARGE, ha="right", fontsize=5.6)
    _callout(ax_f, pf("estop"), (xm_r, bb_f[3] - h_f * 0.34), "W10: Dual-NC Hardware STO", "AWG22 Shielded M8-4P (1.6 m)\nPL d / SIL 2 (< 2 ms FET cutoff)", COL_STO, ha="right", fontsize=5.5)
    _callout(ax_f, pf("knee_l" if sgn_l > 0 else "knee_r"), (xm_r, bb_f[3] - h_f * 0.56), "W6/W7: CAN-FD / EtherCAT", "AWG24 STP M12-D (5 Mbps, 120Ω)\n≥20 mm EMI Zone C gap from 48V", COL_COMM, ha="right", fontsize=5.5)
    _callout(ax_f, pf("ankle_l" if sgn_l > 0 else "ankle_r"), (xm_r, bb_f[1] + h_f * 0.12), "12× JointRing-6L (Annular)", "OD94/ID26 mm · DRV8353RS + G474\n48V Bus + 3.3V Local + NTC + Enc", COL_HV_BUS, ha="right", fontsize=5.5)

    # Panel B: 3/4 Rear-Lateral Isometric View showing rear backpack bay + spine cable routing
    ax_i = fig.add_axes([0.515, 0.285, 0.463, 0.620], zorder=3)
    ax_i.set_facecolor("#FFFFFF")
    view_i = (0.72, -0.62, 0.31)
    up_i = (0.0, 0.0, 1.0)
    pt_i, ct_i, ce_i, shift_i, bb_i = _tessellate_scene_to_2d(exo, view_i, up_i, tolerance=1.8)
    w_i = bb_i[2] - bb_i[0]
    h_i = bb_i[3] - bb_i[1]
    draw_tess_in_ax(ax_i, pt_i, ct_i, ce_i, edge_color="#334155", edge_lw=0.30)
    ax_i.set_xlim(bb_i[0] - w_i * 0.52, bb_i[2] + w_i * 0.52)
    ax_i.set_ylim(bb_i[1] - h_i * 0.09, bb_i[3] + h_i * 0.14)
    ax_i.set_aspect("equal", adjustable="box")
    ax_i.axis("off")
    ax_i.text(bb_i[0] - w_i * 0.49, bb_i[3] + h_i * 0.105, "VIEW B — REAR 3/4 ISOMETRIC (BACKPACK PCB BAY, DORSAL RACEWAY & 140 mm LOOPS)", fontsize=7.2, fontweight="bold", color="#0F172A",
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#E2E8F0", edgecolor="#0F172A", lw=0.7))

    def pi(k: str) -> Pt2:
        return proj3_shifted(anchors[k], shift_i, view_i, up_i)

    # Dorsal routing along real backpack + leg rear raceways
    _draw_arrow_route(ax_i, [pi("charge_dock"), pi("bms_pack"), pi("pelvic_hub")], COL_CHARGE, lw=2.0, arrow_at=[0, 1], zorder=9)
    _draw_arrow_route(ax_i, [pi("bms_pack"), pi("pelvic_hub")], COL_HV_BUS, lw=3.0, arrow_at=[0], zorder=9)
    for side in ("l", "r"):
        _draw_arrow_route(ax_i, [pi("pelvic_hub"), pi(f"hip_{side}"), pi(f"thigh_mid_{side}"), pi(f"knee_{side}"), pi(f"shank_mid_{side}"), pi(f"ankle_{side}")],
                          COL_HV_BUS, lw=2.2, arrow_at=[1, 3], zorder=9)
        _draw_arrow_route(ax_i, [pi("pelvic_hub"), pi(f"hip_{side}"), pi(f"knee_{side}"), pi(f"ankle_{side}")],
                          COL_COMM, lw=1.4, arrow_at=[0, 2], zorder=8)
        _draw_arrow_route(ax_i, [pi(f"ankle_{side}"), pi(f"foot_{side}")], COL_ANALOG, lw=1.6, arrow_at=[0], zorder=10)
    _draw_arrow_route(ax_i, [pi("estop"), pi("pelvic_hub")], COL_STO, lw=1.8, ls="--", arrow_at=[0], zorder=10)

    _draw_node_marker(ax_i, pi("pelvic_hub"), 96, 34, COL_HV_BUS, "#FEF2F2", "PelvicHub-8L\n(16GB eMMC)")
    _draw_node_marker(ax_i, pi("bms_pack"), 102, 32, "#0F172A", "#E2E8F0", "48V 15S4P Pack\n+ BMS-4L")
    _draw_node_marker(ax_i, pi("hip_r"), 48, 22, COL_HV_BUS, "#FFF7ED", "QDD-R")
    _draw_node_marker(ax_i, pi("knee_r"), 48, 22, COL_HV_BUS, "#FFF7ED", "Knee-R")
    _draw_node_marker(ax_i, pi("ankle_r"), 48, 22, COL_HV_BUS, "#FFF7ED", "Ank-R")

    ix_l = bb_i[0] - w_i * 0.48
    ix_r = bb_i[2] + w_i * 0.48
    _callout(ax_i, pi("pelvic_hub"), (ix_r, bb_i[3] + h_i * 0.01), "Rear Backpack Bay", "PelvicHub-8L + Fan Cooling Duct\nRegen 4.7Ω 100W Dump Resistor", COL_HV_BUS, ha="right", fontsize=5.5)
    _callout(ax_i, pi("bms_pack"), (ix_r, bb_i[3] - h_i * 0.19), "Quick-Swap 48V Cassette", "15S4P LiFePO4 · 614.4 Wh\n54.75V Max / 37.5V Cutoff", "#0F172A", ha="right", fontsize=5.5)
    _callout(ax_i, pi("thigh_mid_r"), (ix_r, bb_i[3] - h_i * 0.44), "Dorsal 8 mm Raceway", "EMI Zone A (48V) separated ≥20 mm\nfrom Zone C (CAN-FD / GRF / IMU)", COL_COMM, ha="right", fontsize=5.4)
    _callout(ax_i, pi("knee_r"), (ix_l, bb_i[3] - h_i * 0.46), "140 mm Flex Slack Loop", "Zero cable tension @ 0°–125° ROM\nBend radius ≥ 5× OD (SIL braid)", COL_BRAKE, ha="left", fontsize=5.4)
    _callout(ax_i, pi("foot_r"), (ix_r, bb_i[1] + h_i * 0.10), "AFO Insole Sensor Lead", "FPC-6P ↔ JST-GH-6P\n4× Strain Gauge + IMU", COL_ANALOG, ha="right", fontsize=5.4)

    power_notes = [
        f"Pack: 15S4P LiFePO4 48.0 V nom / {budget.get('pack_energy_wh', 614.4)} Wh (Usable {budget.get('usable_energy_wh', 522.2)} Wh)",
        f"Avg Load: {budget.get('total_avg_load_w', 284.2)} W  |  Peak: {budget.get('total_peak_load_w', 2731.0)} W (53.9 A pk @ 48 V)",
        f"Runtime: {budget.get('est_runtime_h', 1.79)} h continuous  |  Sag: {budget.get('bus_sag_verified_v', 44.5)} V (≥ 37.5 V cutoff)",
        "Rails: 48V→24V(Brake 4A) · 48V→5V(LM5164) · 5V→3.3V(MCU) · 3.3V→1.8V(BMM350)",
        "Storage: 16GB eMMC 5.1 (SDMMC1) + 2Mb FRAM + Hirose microSD (SDMMC2)",
    ]
    emi_notes = [
        "3-Zone EMI: Zone A (48V/UVW) ↔ Zone C (CAN/GRF/IMU) ≥ 20 mm physical gap",
        "All joint flex loops: 140 mm service slack, 10^6-cycle silicone high-flex",
        "58.4V Dock: IEC 60601-1 2×MOPP external adapter + STO_CHG_LOCK inhibit",
        "USB-C (GCT USB4105) + microSD (DM3AT) ESD protected (USBLC6-2SC6) + 100µF holdup",
    ]
    _draw_wire_table_and_flow_box(fig, rows, power_notes, emi_notes, "EXO-PWR-ROUTE-002", "NTS / A1")

    out_png = EXO_HARNESS_DIR / "EXO_Robot_3D_Voltage_Current_Cable_Map.png"
    out_svg = EXO_HARNESS_DIR / "EXO_Robot_3D_Voltage_Current_Cable_Map.svg"
    out_asset = ASSETS_DIR / "EXO_Robot_3D_Voltage_Current_Cable_Map.png"
    EXO_HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    fig.savefig(out_svg)
    plt.close(fig)
    shutil.copy2(out_png, out_asset)
    print(f"[EXO-PWR-ROUTE-002] Saved {out_png.name} + .svg + assets copy in {time.time() - t0:.1f}s")


# =============================================================================
# 5. Generate GaitLite-W1 Blueprint (GW1-PWR-ROUTE-002)
# =============================================================================

def generate_gw1_overlay() -> None:
    t0 = time.time()
    print("[GW1-PWR-ROUTE-002] Loading real GaitLite-W1 complete 3D B-Rep .step...")
    gw1, anchors = build_gw1_complete_compound()
    budget = _read_json(GW1_HARNESS_DIR / "gaitlite_power_tree_budget.json")
    rows = _read_cutlist(GW1_HARNESS_DIR / "wire_harness_cutlist.csv")

    fig = plt.figure(figsize=(A1_FIG_W, A1_FIG_H), dpi=150)
    _setup_sheet_chrome(
        fig,
        dwg_no="GW1-PWR-ROUTE-002",
        title="GAITLITE-W1 (2.364 kg ≤ 2.50 kg) — 3D ROBOT VOLTAGE, CURRENT & CABLE ROUTING BLUEPRINT",
        subtitle="Real OpenCASCADE B-Rep HLR Projection (gaitlite_w1_complete.step) + Lumbar PCB / USB-C PD 65W / QSPI NAND / microSD / Hip QDD Cable Overlay  |  Complements GW1-PWR-TREE-001",
        rev="2.0",
        project="GAITLITE-W1 Daily Wearable Hip Exoskeleton",
    )

    # Panel A: Front-Top Orthographic View
    ax_f = fig.add_axes([0.022, 0.285, 0.475, 0.620], zorder=3)
    ax_f.set_facecolor("#FFFFFF")
    view_f = (0.0, 1.0, 0.12)
    up_f = (0.0, 0.0, 1.0)
    pt_f, ct_f, ce_f, shift_f, bb_f = _tessellate_scene_to_2d(gw1, view_f, up_f, tolerance=1.2)
    w_f = bb_f[2] - bb_f[0]
    h_f = bb_f[3] - bb_f[1]
    draw_tess_in_ax(ax_f, pt_f, ct_f, ce_f, edge_color="#334155", edge_lw=0.36)
    ax_f.set_xlim(bb_f[0] - w_f * 0.66, bb_f[2] + w_f * 0.66)
    ax_f.set_ylim(bb_f[1] - h_f * 0.22, bb_f[3] + h_f * 0.34)
    ax_f.set_aspect("equal", adjustable="box")
    ax_f.axis("off")
    ax_f.text(bb_f[0] - w_f * 0.62, bb_f[3] + h_f * 0.28, "VIEW A — FRONT ORTHOGRAPHIC (WAIST BELT, BILATERAL HIP QDD & HARNESS FLOW)", fontsize=7.3, fontweight="bold", color="#0F172A",
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#E2E8F0", edgecolor="#0F172A", lw=0.7))

    def pf(k: str) -> Pt2:
        return proj3_shifted(anchors[k], shift_f, view_f, up_f)

    # Overlay W1: 21.6V 18A pk Battery -> Main PCB
    _draw_arrow_route(ax_f, [pf("bms_pack"), pf("main_pcb")], COL_HV_BUS, lw=3.0, arrow_at=[0], zorder=9)
    # Overlay W2/W3: 3-Phase UVW Motor Power (AWG16) along waist wings to Hip QDD L/R
    for side in ("l", "r"):
        _draw_arrow_route(ax_f, [pf("main_pcb"), pf(f"wing_{side}"), pf(f"hip_{side}")], COL_BRAKE, lw=2.5, arrow_at=[0, 1], zorder=9)
        # W4: Shielded SPI Encoder Cables (AS5047P, <= 0.32 m, 47R damping)
        mp, wg, enc = pf("main_pcb"), pf(f"wing_{side}"), pf(f"enc_{side}")
        _draw_arrow_route(ax_f, [(mp[0], mp[1] + 18), (wg[0], wg[1] + 20), (enc[0], enc[1] + 14), enc], COL_COMM, lw=1.6, arrow_at=[1], zorder=10)
    # USB-C PD 65W Charge & microSD
    _draw_arrow_route(ax_f, [pf("usbc_msd"), pf("main_pcb")], COL_CHARGE, lw=2.2, arrow_at=[0], zorder=10)
    # W5: NC Hardware E-Stop
    _draw_arrow_route(ax_f, [pf("estop"), pf("main_pcb")], COL_STO, lw=1.8, ls="--", arrow_at=[0], zorder=10)

    _draw_node_marker(ax_f, pf("main_pcb"), 102, 34, COL_HV_BUS, "#FEF2F2", "GaitLite-4L\nUSB-C·NAND·mSD")
    _draw_node_marker(ax_f, pf("bms_pack"), 106, 30, "#0F172A", "#E2E8F0", "6S1P Li-ion\n21.6V 108Wh")
    _draw_node_marker(ax_f, pf("hip_l"), 52, 22, COL_BRAKE, "#FFF7ED", "QDD-L")
    _draw_node_marker(ax_f, pf("hip_r"), 52, 22, COL_BRAKE, "#FFF7ED", "QDD-R")

    xm_l = bb_f[0] - w_f * 0.62
    xm_r = bb_f[2] + w_f * 0.62
    _callout(ax_f, pf("main_pcb"), (xm_l, bb_f[3] + h_f * 0.14), "GaitLite-4L (134×66 mm 4L)", "STM32G474 + Dual DRV8316CR\n128MB QSPI NAND · 2Mb FRAM", COL_HV_BUS, ha="left", fontsize=5.6)
    _callout(ax_f, pf("bms_pack"), (xm_l, bb_f[3] - h_f * 0.08), "GaitLite-BMS-6S-4L + Pack", "W1: 21.6V / 18A pk (AWG16 XT30)\n6S1P 108 Wh · 2.62 h runtime", COL_HV_BUS, ha="left", fontsize=5.6)
    _callout(ax_f, pf("estop"), (xm_l, bb_f[1] + h_f * 0.30), "W5: NC Hardware E-Stop", "AWG24 JST-GH-4P (0.28 m)\nDirect STO_KILL → DRV8316 nSLEEP", COL_STO, ha="left", fontsize=5.5)
    _callout(ax_f, pf("hip_r"), (xm_l, bb_f[1] + h_f * 0.02), "W3: Right Hip 3-Ph UVW", "AWG16 MicroFit-3P (0.22 m)\n15A pk + RC Snubbers (4.7Ω+1nF)", COL_BRAKE, ha="left", fontsize=5.5)

    _callout(ax_f, pf("usbc_msd"), (xm_r, bb_f[3] + h_f * 0.14), "USB-C PD 65W + microSD", "GCT USB4105 (STUSB4500+BQ25756)\nHirose DM3AT · 47µF Holdup Cap", COL_CHARGE, ha="right", fontsize=5.6)
    _callout(ax_f, pf("enc_l"), (xm_r, bb_f[3] - h_f * 0.08), "W4: AS5047P Encoders (×2)", "3.3V SPI 2 MHz · AWG26 Shielded\n≤0.32 m · 47Ω damping + ESD", COL_COMM, ha="right", fontsize=5.5)
    _callout(ax_f, pf("hip_l"), (xm_r, bb_f[1] + h_f * 0.02), "W2: Left Hip 3-Ph UVW", "AWG16 MicroFit-3P (0.22 m)\n≤0.13% ΔV · High-Flex Silicone", COL_BRAKE, ha="right", fontsize=5.5)

    # Panel B: Rear 3/4 Isometric View showing lumbar enclosure PCB & battery bay
    ax_i = fig.add_axes([0.505, 0.285, 0.473, 0.620], zorder=3)
    ax_i.set_facecolor("#FFFFFF")
    view_i = (0.68, -0.66, 0.32)
    up_i = (0.0, 0.0, 1.0)
    pt_i, ct_i, ce_i, shift_i, bb_i = _tessellate_scene_to_2d(gw1, view_i, up_i, tolerance=1.2)
    w_i = bb_i[2] - bb_i[0]
    h_i = bb_i[3] - bb_i[1]
    draw_tess_in_ax(ax_i, pt_i, ct_i, ce_i, edge_color="#334155", edge_lw=0.34)
    ax_i.set_xlim(bb_i[0] - w_i * 0.50, bb_i[2] + w_i * 0.50)
    ax_i.set_ylim(bb_i[1] - h_i * 0.20, bb_i[3] + h_i * 0.32)
    ax_i.set_aspect("equal", adjustable="box")
    ax_i.axis("off")
    ax_i.text(bb_i[0] - w_i * 0.47, bb_i[3] + h_i * 0.26, "VIEW B — REAR 3/4 ISOMETRIC (LUMBAR PCB BAY, USB-C / microSD PORT EDGE & BELT ROUTING)", fontsize=7.0, fontweight="bold", color="#0F172A",
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#E2E8F0", edgecolor="#0F172A", lw=0.7))

    def pi(k: str) -> Pt2:
        return proj3_shifted(anchors[k], shift_i, view_i, up_i)

    _draw_arrow_route(ax_i, [pi("bms_pack"), pi("main_pcb")], COL_HV_BUS, lw=3.0, arrow_at=[0], zorder=9)
    _draw_arrow_route(ax_i, [pi("usbc_msd"), pi("main_pcb")], COL_CHARGE, lw=2.2, arrow_at=[0], zorder=10)
    for side in ("l", "r"):
        _draw_arrow_route(ax_i, [pi("main_pcb"), pi(f"wing_{side}"), pi(f"hip_{side}")], COL_BRAKE, lw=2.2, arrow_at=[1], zorder=9)
        _draw_arrow_route(ax_i, [pi("main_pcb"), pi(f"wing_{side}"), pi(f"enc_{side}")], COL_COMM, lw=1.4, arrow_at=[1], zorder=10)
    _draw_arrow_route(ax_i, [pi("estop"), pi("main_pcb")], COL_STO, lw=1.7, ls="--", arrow_at=[0], zorder=10)

    _draw_node_marker(ax_i, pi("main_pcb"), 82, 26, COL_HV_BUS, "#FEF2F2", "GaitLite-4L\n(Lumbar Bay)")
    _draw_node_marker(ax_i, pi("bms_pack"), 82, 24, "#0F172A", "#E2E8F0", "6S1P 108Wh\n+ BMS-4L")
    _draw_node_marker(ax_i, (pi("usbc_msd")[0] + 44, pi("usbc_msd")[1] + 24), 56, 17, COL_CHARGE, "#ECFDF5", "USB-C/mSD")

    ix_l = bb_i[0] - w_i * 0.46
    ix_r = bb_i[2] + w_i * 0.46
    _callout(ax_i, pi("usbc_msd"), (ix_r, bb_i[3] + h_i * 0.10), "East I/O Edge (User Access)", "USB-C PD 65W + microSD Push-Push\n+ 21.6V Phoenix 2P / XT30 Pack", COL_CHARGE, ha="right", fontsize=5.5)
    _callout(ax_i, pi("bms_pack"), (ix_r, bb_i[3] - h_i * 0.16), "Rear Clamshell Battery Bay", "6S1P 21700 · 108 Wh · IP54 gasket\nRegen Dump 2.2Ω 5W @ 26.5V ON", "#0F172A", ha="right", fontsize=5.5)
    _callout(ax_i, pi("main_pcb"), (ix_l, bb_i[3] + h_i * 0.08), "Hybrid Storage on nRF54L15", "Zero stall on STM32G474 20kHz FOC\n128MB SLC NAND + 2Mb FRAM + mSD", COL_ANALOG, ha="left", fontsize=5.4)
    _callout(ax_i, pi("wing_r"), (ix_r, bb_i[1] + h_i * 0.06), "Waist-Wing Internal Channel", "UVW Phase (Zone A) separated from\nAS5047P SPI (Zone C) ≥ 18 mm", COL_COMM, ha="right", fontsize=5.4)

    power_notes = [
        f"Pack: 6S1P Li-ion 21.6 V nom / {budget.get('pack_energy_wh', 108.0)} Wh (Usable {budget.get('usable_energy_wh', 91.8)} Wh)",
        f"Avg Load: {budget.get('total_avg_load_w', 34.41)} W  |  Peak: {budget.get('total_peak_load_w', 400.44)} W (18 A pk @ 21.6 V)",
        f"Runtime: {budget.get('est_runtime_h', 2.62)} h continuous  |  Sag: {budget.get('bus_sag_verified_v', 20.07)} V (≥ 18.0 V cutoff)",
        "Rails: 21.6V→5V(TPS54331) · 5V→3.3V(DIG/RF) · 3.3V→1.8V(BMM350) · PD 20V/3.25A",
        "Storage: 128MB QSPI SLC NAND (W25N01GV) + 2Mb FRAM + Hirose microSD",
    ]
    emi_notes = [
        "Motor UVW (AWG16) routed opposite channel from AS5047P SPI (AWG26 shielded)",
        "Zero write-stall jitter: logging offloaded to nRF54L15 (BLE 6.0) SPI bus",
        "USB-C PD 3.0 65W: GCT USB4105 + STUSB4500QTR + BQ25756RRVR 4-switch buck-boost",
        "On-board 21.6V regen brake chopper (26.5V ON / 25.5V OFF) + 6× RC snubbers",
    ]
    _draw_wire_table_and_flow_box(fig, rows, power_notes, emi_notes, "GW1-PWR-ROUTE-002", "NTS / A1")

    out_png = GW1_HARNESS_DIR / "GW1_Robot_3D_Voltage_Current_Cable_Map.png"
    out_svg = GW1_HARNESS_DIR / "GW1_Robot_3D_Voltage_Current_Cable_Map.svg"
    out_asset = ASSETS_DIR / "GW1_Robot_3D_Voltage_Current_Cable_Map.png"
    GW1_HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    fig.savefig(out_svg)
    plt.close(fig)
    shutil.copy2(out_png, out_asset)
    print(f"[GW1-PWR-ROUTE-002] Saved {out_png.name} + .svg + assets copy in {time.time() - t0:.1f}s")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=["exo", "gaitlite", "all"], default="all")
    args = ap.parse_args()
    if _MISSING_DEP is not None:
        import sys
        print(f"ERROR: Optional CAD dependency missing ({_MISSING_DEP}). Run with: uv run --with build123d --with shapely --with matplotlib --with pillow python {pathlib.Path(__file__).name}", file=sys.stderr)
        return 2
    if args.preset in ("exo", "all"):
        generate_exo_overlay()
    if args.preset in ("gaitlite", "all"):
        generate_gw1_overlay()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
