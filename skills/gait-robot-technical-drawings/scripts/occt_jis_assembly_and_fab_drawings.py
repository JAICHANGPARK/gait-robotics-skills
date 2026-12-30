#!/usr/bin/env python3
"""
Genuine OpenCASCADE (build123d) -> JIS B 0001 / ISO 128 Monochrome Production Drawings.

Runs via:
  uv run --with build123d --with shapely --with matplotlib --with pillow python \
    skills/gait-robot-technical-drawings/scripts/occt_jis_assembly_and_fab_drawings.py --preset all

STRICTLY REAL 3D B-REP GEOMETRY (ZERO synthetic/cartoon boxes or pastel fills!):
  - Loads real named 3D B-Rep solids directly from build123d CAD scripts (read-only;
    export_step / export_stl are monkey-patched to no-ops during solid extraction).
  - Projects Hidden-Line-Removed (HLR) edges via OpenCASCADE project_to_viewport().
  - Cuts true planar cross-sections via build123d.section() and fills actual cut faces
    with monochrome JIS B 0001 material hatching (Al ///, Steel/Ti \\\\, CFRP xxx, etc.).
  - Renders true physically exploded 3D B-Rep isometric assemblies with dashed 3D
    explosion axes and exact projected JIS leader balloons anchored to real solid centroids.
  - Emits BOTH crisp monochrome A1 PNG (2481 x 1753 @ 150 DPI) and vector SVG.

11 Sheets Generated:
  EXO-12DOF (6 sheets):
    1. EXO_FAB01_Pelvis_QDD_Parts       (6 real parts: Front + Side + Iso + bbox dims)
    2. EXO_FAB02_Leg_Frame_Parts        (6 real parts)
    3. EXO_FAB03_Foot_Cuff_Mold_Parts   (6 real parts)
    4. EXO_Motor_Frame_Coupling_Loctite (Real mated PEL_103 + ASM200 + THG_301 exploded + 2:1 real section + PCD star + Loctite/DFA table)
    5. EXO_Sheet3_Legs_ASM300_400       (Real ASM-300 & ASM-400 exploded + REAL XZ & XY sections + JIS parts list)
    6. EXO_Factory_Modular_Assembly     (6 real exploded modules + MAT-01..06 + Loctite/DFA/QC)
  GaitLite-W1 (5 sheets):
    7. GW1_FAB01_Spine_Wings_QDD_Parts  (6 real parts)
    8. GW1_FAB02_Leg_Arm_Mold_Parts     (6 real parts)
    9. GW1_Motor_Frame_Coupling_Loctite (Real mated LW_111 + QDD_R + LW_301 exploded + 2:1 real section + PCD star + Loctite/DFA table)
   10. GW1_Sheet8_Leg_Frame_Assembly    (Real LW_201..313 exploded + assembled side + real section + JIS parts list)
   11. GW1_Factory_Modular_Assembly     (4 real exploded modules + Loctite/DFA/QC)
"""
from __future__ import annotations

import argparse
import math
import pathlib
import runpy
import shutil
import sys
import time
import warnings
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

warnings.filterwarnings("ignore", category=DeprecationWarning)

_MISSING_DEP: Optional[ImportError] = None
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.path import Path as MplPath
    from matplotlib.patches import Circle, PathPatch, Polygon as MplPoly, Rectangle
    import numpy as np

    import build123d as b3d
    from build123d import Compound, GeomType, Location, Plane, Solid, section
except ImportError as _exc:
    _MISSING_DEP = _exc

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ASSETS_DIR = REPO_ROOT / "assets"
EXO_CAD_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
EXO_DWG_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/drawings"
GW1_CAD_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad"
GW1_DWG_DIR = GW1_CAD_DIR / "drawings"

# A1 exact aspect ratio (841 x 594 mm)
A1_W, A1_H = 841.0, 594.0
FIG_W, FIG_H = 16.54, 11.68

Pt2 = Tuple[float, float]
Pt3 = Tuple[float, float, float]
Poly2 = List[Pt2]


# =============================================================================
# 1. Read-Only Real Solid Loader
# =============================================================================

def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def load_cad_solids(script_path: pathlib.Path, fn_fallback: Optional[str] = None) -> List[Solid]:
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
    if callable(raw) and fn_fallback and fn_fallback in ns:
        raw = ns[fn_fallback]()
    elif callable(raw):
        raw = []
    if (not raw) and fn_fallback and fn_fallback in ns:
        raw = ns[fn_fallback]()
    if isinstance(raw, tuple):
        raw = raw[0]
    out: List[Solid] = []
    for s in raw or []:
        if hasattr(s, "solids") and len(s.solids()) > 1:
            lbl = getattr(s, "label", "")
            for sub in s.solids():
                if not getattr(sub, "label", ""):
                    sub.label = lbl
                out.append(sub)
        else:
            out.append(s)
    return out


def pick_one(solids: Sequence[Any], *prefixes: str) -> Optional[Any]:
    for pref in prefixes:
        for s in solids:
            if getattr(s, "label", "").startswith(pref):
                return s
    return None


def pick_many(solids: Sequence[Any], *prefixes: str, exclude: Tuple[str, ...] = ()) -> List[Any]:
    out: List[Any] = []
    for s in solids:
        lbl = getattr(s, "label", "")
        if any(ex in lbl for ex in exclude):
            continue
        if any(lbl.startswith(pref) for pref in prefixes):
            out.append(s)
    return out


def bbox_dims(shapes: Sequence[Any]) -> Tuple[float, float, float]:
    c = Compound(children=list(shapes))
    bb = c.bounding_box()
    return (float(bb.size.X), float(bb.size.Y), float(bb.size.Z))


def bbox_center(shapes: Sequence[Any]) -> Pt3:
    c = Compound(children=list(shapes))
    bb = c.bounding_box()
    ctr = bb.center()
    return (float(ctr.X), float(ctr.Y), float(ctr.Z))


def move_shapes(shapes: Sequence[Any], dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> List[Any]:
    loc = Location((dx, dy, dz))
    return [s.moved(loc) for s in shapes]


def rotate_shapes(shapes: Sequence[Any], axis: Pt3, deg: float) -> List[Any]:
    ax = b3d.Axis((0, 0, 0), axis)
    return [s.rotate(ax, deg) for s in shapes]


# =============================================================================
# 2. Exact OpenCASCADE HLR & Real Section Hatching Helpers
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


def proj3(pt: Pt3, view_dir: Pt3, up_dir: Pt3) -> Pt2:
    u, v, _ = _vp_basis(view_dir, up_dir)
    p = np.array(pt, dtype=float)
    return (float(np.dot(p, u)), float(np.dot(p, v)))


def _sample_edge(edge: Any) -> Poly2:
    try:
        gt = edge.geom_type
        n = 2 if gt == GeomType.LINE else 16
    except Exception:
        n = 12
    pts: Poly2 = []
    for i in range(n):
        t = i / (n - 1)
        try:
            p = edge @ t
            pts.append((float(p.X), float(p.Y)))
        except Exception:
            continue
    return pts


def _hlr_raw_to_2d(
    edge_shape: Any,
    view_dir: Pt3,
    up_dir: Pt3,
) -> List[Poly2]:
    out: List[Poly2] = []
    if edge_shape is None:
        return out
    try:
        edges = edge_shape.edges()
    except Exception:
        return out
    for e in edges:
        pts = _sample_edge(e)
        if len(pts) >= 2:
            out.append(pts)
    return out


def hlr_project(
    shapes: Sequence[Any],
    view_dir: Pt3,
    up_dir: Pt3 = (0.0, 0.0, 1.0),
    include_hidden: bool = False,
    origin_shift: Optional[Pt3] = None,
) -> Tuple[List[Poly2], List[Poly2]]:
    if not shapes:
        return [], []
    if origin_shift is not None:
        loc = Location((-origin_shift[0], -origin_shift[1], -origin_shift[2]))
        comp = Compound(children=[s.moved(loc) for s in shapes])
    else:
        comp_raw = Compound(children=list(shapes))
        ctr = comp_raw.bounding_box().center()
        loc = Location((-float(ctr.X), -float(ctr.Y), -float(ctr.Z)))
        comp = Compound(children=[s.moved(loc) for s in shapes])
    # Scale view_dir far out (10 m) for true orthographic projection looking at (0, 0, 0)
    vd_n = np.array(view_dir, dtype=float)
    vd_n = vd_n / max(1e-9, float(np.linalg.norm(vd_n)))
    vp_origin = (float(vd_n[0] * 10000.0), float(vd_n[1] * 10000.0), float(vd_n[2] * 10000.0))
    try:
        vis, hid = comp.project_to_viewport(vp_origin, up_dir, look_at=(0.0, 0.0, 0.0))
    except Exception:
        return [], []
    vp = _hlr_raw_to_2d(vis, view_dir, up_dir)
    hp = _hlr_raw_to_2d(hid, view_dir, up_dir) if include_hidden else []
    return vp, hp


def _poly_bbox(polys: Sequence[Poly2]) -> Tuple[float, float, float, float]:
    xs: List[float] = []
    ys: List[float] = []
    for pl in polys:
        for px, py in pl:
            xs.append(px)
            ys.append(py)
    if not xs:
        return (-1.0, -1.0, 1.0, 1.0)
    return (min(xs), min(ys), max(xs), max(ys))


def _hatch_spec(label: str) -> Tuple[str, str]:
    u = label.upper()
    if any(k in u for k in ("CFRP", "CARBON", "T700")):
        return ("xxx", "#111111")
    if any(k in u for k in ("GFRP", "G10", "PCB", "SHIM")):
        return ("/////", "#2E2E2E")
    if any(k in u for k in ("TI64", "STEEL", "4140", "DOWEL", "GEAR", "RING", "SUN", "PLANET", "PIN", "RAIL", "ROTOR", "BRAKE", "CRB", "6806", "6802", "RB", "FST_")):
        return ("\\\\\\\\", "#1A1A1A")
    if any(k in u for k in ("TPU", "EVA", "EPDM", "ORING", "RUBBER", "OUTSOLE", "PAD", "LINER")):
        return ("..", "#444444")
    if any(k in u for k in ("PCABS", "PA12", "SHROUD", "SHELL", "CUFF", "PADDLE", "COLLAR", "CAM", "CAP")):
        return ("\\\\", "#3A3A3A")
    if any(k in u for k in ("COIL", "COPPER", "BRASS")):
        return ("++++", "#333333")
    return ("////", "#1F1F1F")


def _sample_wire_3d(wire: Any) -> List[Pt3]:
    pts: List[Pt3] = []
    for e in wire.edges():
        try:
            n = 2 if e.geom_type == GeomType.LINE else 12
        except Exception:
            n = 8
        for i in range(n - 1):
            t = i / max(1, n - 1)
            try:
                p = e @ t
                pts.append((float(p.X), float(p.Y), float(p.Z)))
            except Exception:
                continue
    return pts


def slice_section_faces(
    solids: Sequence[Any],
    plane: Plane,
) -> List[Dict[str, Any]]:
    """Cut real 3D solids with `plane` and return exact 2D polygons in plane (x_dir, y_dir) coords."""
    origin = np.array((plane.origin.X, plane.origin.Y, plane.origin.Z), dtype=float)
    xd = np.array((plane.x_dir.X, plane.x_dir.Y, plane.x_dir.Z), dtype=float)
    yd = np.array((plane.y_dir.X, plane.y_dir.Y, plane.y_dir.Z), dtype=float)

    def to2(pt: Pt3) -> Pt2:
        d = np.array(pt, dtype=float) - origin
        return (float(np.dot(d, xd)), float(np.dot(d, yd)))

    items: List[Dict[str, Any]] = []
    for s in solids:
        lbl = getattr(s, "label", "")
        try:
            sec = section(s, section_by=plane)
            faces = sec.faces()
        except Exception:
            continue
        if not faces:
            continue
        hatch, ec = _hatch_spec(lbl)
        for f in faces:
            ow = [to2(p) for p in _sample_wire_3d(f.outer_wire())]
            if len(ow) < 3:
                continue
            holes = []
            for iw in f.inner_wires():
                hp = [to2(p) for p in _sample_wire_3d(iw)]
                if len(hp) >= 3:
                    holes.append(hp)
            items.append({"label": lbl, "outer": ow, "holes": holes, "hatch": hatch, "ec": ec})
    return items


# =============================================================================
# 3. Monochrome JIS B 0001 / ISO 5457 / ISO 7200 Sheet Engine (Matplotlib -> PNG + SVG)
# =============================================================================

class JisSheet:
    def __init__(self, title: str, subtitle: str, dwg_no: str, project: str, rev: str = "5.0", sheet_idx: str = "1 / 1", scale: str = "NTS") -> None:
        self.title = title
        self.subtitle = subtitle
        self.dwg_no = dwg_no
        self.project = project
        self.rev = rev
        self.sheet_idx = sheet_idx
        self.scale = scale

        self.fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="#FFFFFF")
        self.ax = self.fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
        self.ax.set_xlim(0.0, A1_W)
        self.ax.set_ylim(A1_H, 0.0)  # +Y down (standard drafting sheet coordinates)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

        self.ix, self.iy = 15.0, 15.0
        self.iw, self.ih = A1_W - 30.0, A1_H - 30.0
        self._draw_frame()

    def _draw_frame(self) -> None:
        ax = self.ax
        ax.add_patch(Rectangle((7.0, 7.0), A1_W - 14.0, A1_H - 14.0, fill=False, ec="#0A0A0A", lw=1.6, zorder=10))
        ax.add_patch(Rectangle((self.ix, self.iy), self.iw, self.ih, fill=False, ec="#0A0A0A", lw=0.85, zorder=10))
        # ISO 5457 zone indices: 1..16 x A..M
        for i in range(16):
            zx = self.ix + (i + 0.5) * (self.iw / 16.0)
            ax.text(zx, 11.0, str(i + 1), ha="center", va="center", fontsize=6.0, fontweight="bold", family="DejaVu Sans")
            ax.text(zx, A1_H - 11.0, str(i + 1), ha="center", va="center", fontsize=6.0, fontweight="bold", family="DejaVu Sans")
            if i > 0:
                lx = self.ix + i * (self.iw / 16.0)
                ax.plot([lx, lx], [7.0, self.iy], color="#0A0A0A", lw=0.5)
                ax.plot([lx, lx], [self.iy + self.ih, A1_H - 7.0], color="#0A0A0A", lw=0.5)
        for j, ch in enumerate("ABCDEFGHIJKLM"):
            zy = self.iy + (j + 0.5) * (self.ih / 13.0)
            ax.text(11.0, zy, ch, ha="center", va="center", fontsize=6.0, fontweight="bold", family="DejaVu Sans")
            ax.text(A1_W - 11.0, zy, ch, ha="center", va="center", fontsize=6.0, fontweight="bold", family="DejaVu Sans")
            if j > 0:
                ly = self.iy + j * (self.ih / 13.0)
                ax.plot([7.0, self.ix], [ly, ly], color="#0A0A0A", lw=0.5)
                ax.plot([self.ix + self.iw, A1_W - 7.0], [ly, ly], color="#0A0A0A", lw=0.5)

        # Header title bar (pure monochrome ink)
        ax.text(self.ix + 8.0, self.iy + 11.5, self.title, ha="left", va="center", fontsize=12.6, fontweight="bold", color="#0A0A0A", family="DejaVu Sans")
        ax.text(self.ix + 8.0, self.iy + 21.0, self.subtitle, ha="left", va="center", fontsize=6.4, color="#333333", family="DejaVu Sans")
        ax.plot([self.ix, self.ix + self.iw], [self.iy + 27.0, self.iy + 27.0], color="#0A0A0A", lw=0.9)

    def panel_box(self, x: float, y: float, w: float, h: float, title: str, subtitle: str = "") -> Tuple[float, float, float, float]:
        ax = self.ax
        ax.add_patch(Rectangle((x, y), w, h, fill=False, ec="#0A0A0A", lw=0.75, zorder=2))
        ax.add_patch(Rectangle((x, y), w, 14.5 if subtitle else 11.0, facecolor="#F2F2F2", ec="#0A0A0A", lw=0.6, zorder=2))
        ax.text(x + 4.5, y + (5.8 if subtitle else 5.6), title, ha="left", va="center", fontsize=6.3, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=5)
        if subtitle:
            ax.text(x + 4.5, y + 11.2, subtitle, ha="left", va="center", fontsize=4.8, color="#333333", family="DejaVu Sans", zorder=5)
        hdr = 14.5 if subtitle else 11.0
        return (x + 2.5, y + hdr + 2.5, w - 5.0, h - hdr - 5.0)

    def draw_hlr_in_box(
        self,
        box: Tuple[float, float, float, float],
        vis_polys: Sequence[Poly2],
        hid_polys: Sequence[Poly2] = (),
        pad_frac: float = 0.14,
        vis_lw: float = 0.65,
        hid_lw: float = 0.28,
        bbox_override: Optional[Tuple[float, float, float, float]] = None,
    ) -> Callable[[Pt2], Pt2]:
        bx, by, bw, bh = box
        xmin, ymin, xmax, ymax = bbox_override if bbox_override else _poly_bbox(list(vis_polys) + list(hid_polys))
        dx = max(1e-3, xmax - xmin)
        dy = max(1e-3, ymax - ymin)
        sc = min((bw * (1.0 - pad_frac)) / dx, (bh * (1.0 - pad_frac)) / dy)
        ox = bx + (bw - dx * sc) * 0.5
        oy = by + (bh - dy * sc) * 0.5

        def tx(pt: Pt2) -> Pt2:
            return (ox + (pt[0] - xmin) * sc, oy + (ymax - pt[1]) * sc)

        if hid_polys:
            hsegs = [[tx(q) for q in pl] for pl in hid_polys if len(pl) >= 2]
            if hsegs:
                self.ax.add_collection(LineCollection(hsegs, colors="#888888", linewidths=hid_lw, linestyles=(0, (3.2, 2.2)), zorder=3))
        vsegs = [[tx(q) for q in pl] for pl in vis_polys if len(pl) >= 2]
        if vsegs:
            self.ax.add_collection(LineCollection(vsegs, colors="#0A0A0A", linewidths=vis_lw, capstyle="round", joinstyle="round", zorder=4))
        return tx

    def draw_section_in_box(
        self,
        box: Tuple[float, float, float, float],
        faces: Sequence[Dict[str, Any]],
        pad_frac: float = 0.16,
        lw: float = 0.65,
        bbox_override: Optional[Tuple[float, float, float, float]] = None,
    ) -> Callable[[Pt2], Pt2]:
        bx, by, bw, bh = box
        all_pts = [f["outer"] for f in faces]
        xmin, ymin, xmax, ymax = bbox_override if bbox_override else _poly_bbox(all_pts)
        dx = max(1e-3, xmax - xmin)
        dy = max(1e-3, ymax - ymin)
        sc = min((bw * (1.0 - pad_frac)) / dx, (bh * (1.0 - pad_frac)) / dy)
        ox = bx + (bw - dx * sc) * 0.5
        oy = by + (bh - dy * sc) * 0.5

        def tx(pt: Pt2) -> Pt2:
            return (ox + (pt[0] - xmin) * sc, oy + (ymax - pt[1]) * sc)

        plt.rcParams["hatch.linewidth"] = 0.35
        for f in faces:
            verts: List[Pt2] = []
            codes: List[int] = []
            rings = [f["outer"]] + list(f["holes"])
            for ring in rings:
                tr = [tx(pt) for pt in ring]
                if len(tr) < 3:
                    continue
                verts.append(tr[0])
                codes.append(MplPath.MOVETO)
                for q in tr[1:]:
                    verts.append(q)
                    codes.append(MplPath.LINETO)
                verts.append(tr[0])
                codes.append(MplPath.CLOSEPOLY)
            if not verts:
                continue
            path = MplPath(verts, codes)
            patch = PathPatch(path, facecolor="#FFFFFF", edgecolor=f["ec"], lw=lw, hatch=f["hatch"], zorder=4)
            self.ax.add_patch(patch)
        return tx

    def dim_h(self, x1: float, x2: float, y: float, label: str, fs: float = 4.9) -> None:
        ax = self.ax
        ax.annotate("", xy=(x2, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<|-|>", color="#111111", lw=0.45, mutation_scale=6.0), zorder=7)
        ax.text((x1 + x2) * 0.5, y - 0.8, label, ha="center", va="bottom", fontsize=fs, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", bbox=dict(boxstyle="square,pad=0.12", fc="#FFFFFF", ec="none"), zorder=8)

    def dim_v(self, y1: float, y2: float, x: float, label: str, fs: float = 4.9) -> None:
        ax = self.ax
        ax.annotate("", xy=(x, y2), xytext=(x, y1), arrowprops=dict(arrowstyle="<|-|>", color="#111111", lw=0.45, mutation_scale=6.0), zorder=7)
        ax.text(x - 1.0, (y1 + y2) * 0.5, label, ha="right", va="center", rotation=90, fontsize=fs, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", bbox=dict(boxstyle="square,pad=0.12", fc="#FFFFFF", ec="none"), zorder=8)

    def balloon(self, bx: float, by: float, tx: float, ty: float, text: str, r: float = 5.0, fs: float = 5.0) -> None:
        ax = self.ax
        ax.plot([tx, bx], [ty, by], color="#111111", lw=0.45, zorder=7)
        ax.add_patch(Circle((tx, ty), 0.9, facecolor="#0A0A0A", ec="#0A0A0A", lw=0.3, zorder=8))
        ax.add_patch(Circle((bx, by), r, facecolor="#FFFFFF", ec="#0A0A0A", lw=0.75, zorder=9))
        ax.text(bx, by, str(text), ha="center", va="center", fontsize=fs, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=10)

    def draw_table(self, x: float, y: float, col_widths: Sequence[float], title: str, headers: Sequence[str], rows: Sequence[Sequence[str]], row_h: float = 6.6, fs: float = 4.6) -> float:
        ax = self.ax
        tw = sum(col_widths)
        ax.add_patch(Rectangle((x, y), tw, 8.2, facecolor="#0A0A0A", ec="#0A0A0A", lw=0.6, zorder=3))
        ax.text(x + 3.0, y + 4.1, title, ha="left", va="center", fontsize=5.2, fontweight="bold", color="#FFFFFF", family="DejaVu Sans", zorder=5)
        hy = y + 8.2
        ax.add_patch(Rectangle((x, hy), tw, 6.8, facecolor="#E8E8E8", ec="#0A0A0A", lw=0.5, zorder=3))
        xc = x
        for lbl, cw in zip(headers, col_widths):
            ax.text(xc + 2.2, hy + 3.4, lbl, ha="left", va="center", fontsize=fs, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=5)
            xc += cw
        for ri, row in enumerate(rows):
            ry = hy + 6.8 + ri * row_h
            bg = "#F7F7F7" if ri % 2 else "#FFFFFF"
            ax.add_patch(Rectangle((x, ry), tw, row_h, facecolor=bg, ec="#888888", lw=0.35, zorder=3))
            xc = x
            for val, cw in zip(row, col_widths):
                ax.text(xc + 2.2, ry + row_h * 0.52, str(val), ha="left", va="center", fontsize=fs, color="#111111", family="DejaVu Sans", zorder=5)
                xc += cw
        return hy + 6.8 + len(rows) * row_h

    def draw_title_block(self, x: float, y: float, w: float, h: float, status: str = "PROTOTYPE — REAL B-REP / JIS B 0001") -> None:
        ax = self.ax
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#FFFFFF", ec="#0A0A0A", lw=1.2, zorder=6))
        ax.add_patch(Rectangle((x, y), w, 10.5, facecolor="#0A0A0A", ec="#0A0A0A", lw=0.8, zorder=7))
        ax.text(x + w * 0.5, y + 5.2, status, ha="center", va="center", fontsize=5.8, fontweight="bold", color="#FFFFFF", family="DejaVu Sans", zorder=8)
        ax.text(x + 4.0, y + 15.5, "PROJECT", fontsize=4.2, color="#555555", family="DejaVu Sans", zorder=8)
        ax.text(x + 4.0, y + 21.5, self.project, fontsize=5.6, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
        ax.plot([x, x + w], [y + 26.5, y + 26.5], color="#0A0A0A", lw=0.6, zorder=8)
        ax.text(x + 4.0, y + 31.5, "DRAWING TITLE", fontsize=4.2, color="#555555", family="DejaVu Sans", zorder=8)
        import textwrap
        t_lines = textwrap.wrap(self.title, width=48)[:2]
        if len(t_lines) == 1:
            ax.text(x + 4.0, y + 38.5, t_lines[0], fontsize=4.6, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
        else:
            ax.text(x + 4.0, y + 37.2, t_lines[0], fontsize=4.15, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
            ax.text(x + 4.0, y + 43.2, t_lines[1], fontsize=4.15, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
        # JIS Third-Angle Projection symbol on right
        sx, sy = x + w - 34.0, y + 36.5
        ax.add_patch(MplPoly([(sx - 12, sy - 3), (sx - 12, sy + 3), (sx - 2, sy + 5.5), (sx - 2, sy - 5.5)], closed=True, fill=False, ec="#0A0A0A", lw=0.6, zorder=8))
        ax.add_patch(Circle((sx + 7, sy), 5.5, fill=False, ec="#0A0A0A", lw=0.6, zorder=8))
        ax.add_patch(Circle((sx + 7, sy), 2.8, fill=False, ec="#0A0A0A", lw=0.5, zorder=8))
        ax.plot([sx - 15, sx + 15], [sy, sy], color="#444444", lw=0.35, ls="-.", zorder=7)
        ax.text(sx, sy + 8.5, "3RD ANGLE (JIS)", ha="center", va="center", fontsize=3.4, color="#333333", family="DejaVu Sans", zorder=8)

        ax.plot([x, x + w], [y + 49.0, y + 49.0], color="#0A0A0A", lw=0.6, zorder=8)
        cols = [("DWG NO", self.dwg_no, w * 0.34), ("UNITS", "mm", w * 0.13), ("SCALE", self.scale, w * 0.16), ("SIZE", "A1", w * 0.10), ("REV", self.rev, w * 0.10), ("SHEET", self.sheet_idx, w * 0.17)]
        xc = x
        for lbl, val, cw in cols:
            ax.plot([xc, xc], [y + 49.0, y + h], color="#0A0A0A", lw=0.5, zorder=8)
            ax.text(xc + 3.0, y + 54.0, lbl, fontsize=3.9, color="#555555", family="DejaVu Sans", zorder=8)
            ax.text(xc + 3.0, y + 63.0, val, fontsize=5.3, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
            xc += cw

    def save(self, png_path: pathlib.Path, svg_path: pathlib.Path, asset_png: Optional[pathlib.Path] = None) -> None:
        png_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(str(png_path), dpi=150, facecolor="#FFFFFF")
        self.fig.savefig(str(svg_path), format="svg", facecolor="#FFFFFF")
        plt.close(self.fig)
        if asset_png is not None:
            asset_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(png_path, asset_png)
        print(f"  SAVED {png_path.name} ({png_path.stat().st_size // 1024} KB)")


# =============================================================================
# 4. Shared Monochrome JIS Loctite / Coupling Tables
# =============================================================================

LOCTITE_ROWS = [
    ["PURPLE", "Loctite 222", "Low (Service)", "M2–M2.5 PCB standoffs, bezel", "24 h", "Easy removal, no strip"],
    ["BLUE", "Loctite 243", "Med (Oil-Tol.)", "ALL M3–M5 motor↔frame/rail", "24 h", "Primary std + Dykem mark"],
    ["RED", "Loctite 263", "High (Perm.)", "Ti-6Al-4V ROM hard-stop pins", "24 h", "250°C removal; NO service"],
    ["GREEN", "Loctite 609", "Retaining", "6802/RB8016/RB3510 Brg seats", "24 h", "Thin film; keep off rollers"],
    ["PRIMER", "SF 7649", "Activator", "Ti-6Al-4V / SS304 / Hard Anod.", "3–5 min", "Mandatory on passive metal"],
    ["BANNED", "NO ANAEROBIC", "Plastic Ban!", "PC/ABS, PA12-CF30, POM", "NEVER", "Brass insert / Nyloc / 425"],
]


# =============================================================================
# 5. Sheet Builders — Real OpenCASCADE B-Rep Only!
# =============================================================================

def _build_fab_sheet(
    title: str,
    subtitle: str,
    dwg_no: str,
    project: str,
    sheet_idx: str,
    parts: List[Dict[str, Any]],
    notes: List[str],
    out_png: pathlib.Path,
    out_svg: pathlib.Path,
    asset_png: pathlib.Path,
) -> None:
    sh = JisSheet(title, subtitle, dwg_no, project, rev="5.0", sheet_idx=sheet_idx, scale="1:1 / 1:2")
    gap = 6.0
    cols, rows = 3, 2
    gx, gy = sh.ix + 6.0, sh.iy + 32.0
    cw = (sh.iw - 12.0 - (cols - 1) * gap) / cols
    ch = 212.0
    sched_rows: List[List[str]] = []

    for idx, pt in enumerate(parts):
        r, c = idx // cols, idx % cols
        px, py = gx + c * (cw + gap), gy + r * (ch + gap)
        shapes = pt["shapes"]
        dx_mm, dy_mm, dz_mm = bbox_dims(shapes) if shapes else (0.0, 0.0, 0.0)
        sub_hdr = f'{pt["mat"]}  |  {pt["proc"]}  |  BBox {dx_mm:.1f}×{dy_mm:.1f}×{dz_mm:.1f} mm'
        inner = sh.panel_box(px, py, cw, ch, f'{pt["pn"]} · {pt["name"]}', sub_hdr)
        ix, iy, iw, ih = inner
        # 3 REAL HLR sub-views: Top-Left = Front, Top-Right = Side, Bottom = Isometric!
        v_top_h = ih * 0.49
        v_bot_h = ih * 0.40
        v_f = (ix, iy + 8.0, iw * 0.49, v_top_h - 8.0)
        v_s = (ix + iw * 0.51, iy + 8.0, iw * 0.49, v_top_h - 8.0)
        v_i = (ix + iw * 0.06, iy + v_top_h + 10.0, iw * 0.88, v_bot_h - 10.0)

        vd_f, ud_f = pt.get("front_view", ((0.0, -1.0, 0.0), (0.0, 0.0, 1.0)))
        vd_s, ud_s = pt.get("side_view", ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)))
        vd_i, ud_i = pt.get("iso_view", ((1.1, -1.35, 0.85), (0.0, 0.0, 1.0)))

        sh.ax.text(v_f[0] + v_f[2] * 0.5, iy + 4.0, "FRONT (HLR)", ha="center", va="center", fontsize=4.5, fontweight="bold", color="#333333")
        sh.ax.text(v_s[0] + v_s[2] * 0.5, iy + 4.0, "SIDE / END (HLR)", ha="center", va="center", fontsize=4.5, fontweight="bold", color="#333333")
        sh.ax.text(v_i[0] + v_i[2] * 0.5, iy + v_top_h + 5.0, "3D ISOMETRIC (OCCT B-REP)", ha="center", va="center", fontsize=4.5, fontweight="bold", color="#333333")

        fv, fh = hlr_project(shapes, vd_f, ud_f, include_hidden=True)
        sv, shid = hlr_project(shapes, vd_s, ud_s, include_hidden=True)
        iv, _ = hlr_project(shapes, vd_i, ud_i, include_hidden=False)

        sh.draw_hlr_in_box(v_f, fv, fh, pad_frac=0.16, vis_lw=0.6, hid_lw=0.22)
        sh.draw_hlr_in_box(v_s, sv, shid, pad_frac=0.16, vis_lw=0.6, hid_lw=0.22)
        sh.draw_hlr_in_box(v_i, iv, (), pad_frac=0.10, vis_lw=0.58)

        # Crisp spec footer inside cell
        fy = py + ch - 21.0
        sh.ax.plot([px, px + cw], [fy, fy], color="#AAAAAA", lw=0.45)
        sh.ax.text(px + 3.5, fy + 6.5, f'GD&T: {pt["gdt"]}   |   {pt["ra"]}   |   Fit/Key: {pt["fit"]}', fontsize=4.6, fontweight="bold", color="#0A0A0A", family="DejaVu Sans")
        sh.ax.text(px + 3.5, fy + 14.2, pt["note"], fontsize=4.35, color="#333333", family="DejaVu Sans")
        sched_rows.append([pt["pn"], pt["name"], pt["mat"], f"{dx_mm:.1f}×{dy_mm:.1f}×{dz_mm:.1f}", pt["gdt"]])

    # Bottom Band
    by = gy + rows * (ch + gap) + 3.0
    bh = (sh.iy + sh.ih) - by - 5.0
    sh.draw_table(gx, by, [44, 110, 56, 66, 46], "REAL B-REP CMM INSPECTION & FABRICATION SCHEDULE", ["PART NO", "NAME", "MATERIAL", "BBOX (mm)", "GD&T"], sched_rows, row_h=8.0, fs=4.25)
    # Notes box
    nx = gx + 328.0
    nw = 280.0
    sh.ax.add_patch(Rectangle((nx, by), nw, bh, fill=False, ec="#0A0A0A", lw=0.7))
    sh.ax.add_patch(Rectangle((nx, by), nw, 8.2, facecolor="#E8E8E8", ec="#0A0A0A", lw=0.5))
    sh.ax.text(nx + 3.5, by + 4.1, "GENERAL FABRICATION & SURFACE FINISH NOTES (JIS B 0001)", va="center", fontsize=4.9, fontweight="bold")
    for ni, nt in enumerate(notes):
        sh.ax.text(nx + 4.0, by + 16.5 + ni * 9.8, nt, fontsize=4.35, color="#111111", family="DejaVu Sans")
    sh.draw_title_block(gx + sh.iw - 214.0, by, 202.0, bh, status="REAL B-REP — FOR CNC / MOLD RFQ")
    sh.save(out_png, out_svg, asset_png)


def _draw_exploded_iso(
    sh: JisSheet,
    box: Tuple[float, float, float, float],
    groups: List[Tuple[str, List[Any], Pt3, str]],
    view_dir: Pt3 = (1.15, -1.35, 0.72),
    up_dir: Pt3 = (0.0, 0.0, 1.0),
    axis_pts: Optional[Tuple[Pt3, Pt3]] = None,
    vis_lw: float = 0.55,
    balloon_r: float = 4.6,
    balloon_side: str = "alt",
) -> None:
    """Physically translate real 3D solids, HLR-project together, draw 3D dashed axis + exact JIS balloons."""
    all_moved: List[Any] = []
    moved_groups: List[Tuple[str, List[Any], str]] = []
    for bal, shp_list, offset, desc in groups:
        if not shp_list:
            continue
        ms = move_shapes(shp_list, offset[0], offset[1], offset[2])
        all_moved.extend(ms)
        moved_groups.append((bal, ms, desc))

    if not all_moved:
        return
    full_ctr = bbox_center(all_moved)
    vp, _ = hlr_project(all_moved, view_dir, up_dir, include_hidden=False, origin_shift=full_ctr)

    # Compute EXACT 2D projected center for every balloon group via the SAME HLR shift!
    centers_2d: List[Tuple[str, Pt2, str]] = []
    for bal, ms, desc in moved_groups:
        gvp, _ = hlr_project(ms, view_dir, up_dir, include_hidden=False, origin_shift=full_ctr)
        if gvp:
            gx0, gy0, gx1, gy1 = _poly_bbox(gvp)
            centers_2d.append((bal, ((gx0 + gx1) * 0.5, (gy0 + gy1) * 0.5), desc))

    # Draw dashed 3D axis endpoints shifted by full_ctr
    bx_pts = list(vp)
    a1_raw: Optional[Pt2] = None
    a2_raw: Optional[Pt2] = None
    if axis_pts is not None:
        a1_s = (axis_pts[0][0] - full_ctr[0], axis_pts[0][1] - full_ctr[1], axis_pts[0][2] - full_ctr[2])
        a2_s = (axis_pts[1][0] - full_ctr[0], axis_pts[1][1] - full_ctr[1], axis_pts[1][2] - full_ctr[2])
        a1_raw = proj3(a1_s, view_dir, up_dir)
        a2_raw = proj3(a2_s, view_dir, up_dir)
        bx_pts.append([a1_raw, a2_raw])
    tx = sh.draw_hlr_in_box(box, vp, (), pad_frac=0.22, vis_lw=vis_lw, bbox_override=_poly_bbox(bx_pts))

    if a1_raw is not None and a2_raw is not None:
        a1 = tx(a1_raw)
        a2 = tx(a2_raw)
        sh.ax.plot([a1[0], a2[0]], [a1[1], a2[1]], color="#444444", lw=0.45, ls="-.", zorder=2)

    bx0, by0, bw0, bh0 = box
    # Place balloons cleanly on left/right margins sorted by screen Y to guarantee ZERO crossing!
    proj_pts = [(bal, tx(p2), desc) for bal, p2, desc in centers_2d]
    proj_pts.sort(key=lambda item: item[1][1])
    if balloon_side == "left":
        left_list, right_list = proj_pts, []
    elif balloon_side == "right":
        left_list, right_list = [], proj_pts
    else:
        left_list = [p for i, p in enumerate(proj_pts) if i % 2 == 0]
        right_list = [p for i, p in enumerate(proj_pts) if i % 2 == 1]

    for side_list, anchor_x in ((left_list, bx0 + balloon_r + 3.0), (right_list, bx0 + bw0 - balloon_r - 3.0)):
        if not side_list:
            continue
        ys = np.linspace(by0 + balloon_r + 4.0, by0 + bh0 - balloon_r - 4.0, len(side_list)) if len(side_list) > 1 else [by0 + bh0 * 0.5]
        for (bal, (px, py), _), by_t in zip(side_list, ys):
            # Clamp target dot strictly inside panel box so no leader ever escapes
            px_c = max(bx0 + 2.0, min(bx0 + bw0 - 2.0, px))
            py_c = max(by0 + 2.0, min(by0 + bh0 - 2.0, py))
            sh.balloon(anchor_x, float(by_t), px_c, py_c, bal, r=balloon_r, fs=4.4)


def build_all_exo(sheets_filter: Optional[set[str]]) -> None:
    print("Loading REAL EXO-12DOF B-Rep CAD solids (read-only)...")
    t0 = time.time()
    s100 = load_cad_solids(EXO_CAD_DIR / "asm100_pelvis_chassis_shell.py")
    s200 = load_cad_solids(EXO_CAD_DIR / "asm200_qdd_joint_actuator.py")
    s300 = load_cad_solids(EXO_CAD_DIR / "asm300_thigh_telescoping_module.py")
    s400 = load_cad_solids(EXO_CAD_DIR / "asm400_shank_telescoping_module.py")
    s500 = load_cad_solids(EXO_CAD_DIR / "asm500_afo_shoe_adjuster_module.py", fn_fallback="build_asm500")
    print(f"Loaded EXO solids in {time.time()-t0:.1f}s: A100={len(s100)} A200={len(s200)} A300={len(s300)} A400={len(s400)} A500={len(s500)}")
    proj = "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)"

    def want(k: str) -> bool:
        return sheets_filter is None or k in sheets_filter

    # --- 1. EXO_FAB01 ---
    if want("exo_fab01"):
        _build_fab_sheet(
            "12-DOF EXO — REAL B-REP PART FABRICATION 1: PELVIS & QDD (JIS B 0001)",
            "Actual OpenCASCADE HLR Projections (Front / Side / Isometric) · Exact Bounding-Box Dimensions · Mask H7/g6/k6 Before Hard Anodize",
            "EXO-FAB-01", proj, "1 / 3 (FAB)",
            [
                {"pn": "PEL-101", "name": "CNC Pelvic Spine Frame", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Hard Anod.", "shapes": pick_many(s100, "PEL_101"), "gdt": "□ 0.03 [A]", "ra": "Ra 0.8 rail", "fit": "2× HGR15R seat", "note": "Direct structural load path for PEL-125/126 handle & BWS D-ring."},
                {"pn": "PEL-102/102B", "name": "Width Arm + 95mm C-Arch (R)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Anod.", "shapes": pick_many(s100, "PEL_102_Width_Arm_R") + pick_many(s100, "PEL_102B_Forward_Hip_CArch_R"), "gdt": "∥ 0.02 [A]", "ra": "Ra 0.8", "fit": "310–430 mm / Y+116.6", "note": "Rev 6.2 wrap-around C-arch bridges rear arm to GT hip axis (+95 mm)."},
                {"pn": "PEL-103", "name": "Hip Flange Adapter (PCD68)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Mask H7", "shapes": pick_many(s100, "PEL_103_Hip_Flange_PCD68_R"), "gdt": "⊥ 0.03 [A]", "ra": "Ra 0.8 face", "fit": "Ø74 H7 spigot", "note": "6× M5×0.8-6H on PCD Ø68 + 2× Ø4 H7 ISO 2338 dowel pins."},
                {"pn": "PEL-115", "name": "48V 15S4P Battery Cassette", "mat": "UL94 V-0 + 60×Cells", "proc": "Pack + Quick-Swap Rail", "shapes": pick_many(s100, "PEL_115"), "gdt": "±0.20", "ra": "Matte", "fit": "XT60E-M blind-mate", "note": "614.4 Wh LiFePO4 cassette w/ rear grab handle & 58V dock."},
                {"pn": "QDD-201", "name": "Finned QDD Stator Housing", "mat": "Al 7075-T651", "proc": "Turn-Mill · 24 Fins", "shapes": pick_many(s200, "QDD_201"), "gdt": "◎ 0.015 [A]", "ra": "Ra 0.8 bore", "fit": "Ø80 H7 / Ø26 bore", "note": "24 radial cooling fins; 6× M5 PCD68 rear + 2× Ti64 ROM stops."},
                {"pn": "QDD-202", "name": "Sculpted Output Flange", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Hard Anod.", "shapes": pick_many(s200, "QDD_202"), "gdt": "◎ 0.010 [A]", "ra": "Ra 0.8 pilot", "fit": "PCD Ø52 / Ø42 g6", "note": "6× M5 Gr12.9 + 2× Ø4 m6 dowels mating to THG-301 / SHK-401."},
            ],
            [
                "1. ALL projections computed directly from real build123d B-Rep solids (0% synthetic).",
                "2. ISO 2768-mK applies to untoleranced dimensions. Break sharp edges C0.2–C0.3.",
                "3. Mask H7/g6/k6 bores & spigot pilots prior to Type III hard anodize (25–40 µm).",
                "4. Install stainless Heli-Coil inserts on M5 aluminum flanges for > 5 service cycles.",
                "5. Apply Loctite 243 (Blue) to M3–M5 metal threads; SF 7649 primer on Ti/SS.",
            ],
            EXO_DWG_DIR / "EXO_FAB01_Pelvis_QDD_Parts.png",
            EXO_DWG_DIR / "EXO_FAB01_Pelvis_QDD_Parts.svg",
            ASSETS_DIR / "exo12dof_fab01_pelvis_qdd_parts.png",
        )

    # --- 2. EXO_FAB02 ---
    if want("exo_fab02"):
        _build_fab_sheet(
            "12-DOF EXO — REAL B-REP PART FABRICATION 2: LEG FRAME PARTS (JIS B 0001)",
            "Actual OpenCASCADE HLR Projections of ASM-300 Thigh & ASM-400 Shank Custom CNC / CFRP Solids · Neutral Y-Axis Detent",
            "EXO-FAB-02", proj, "2 / 3 (FAB)",
            [
                {"pn": "THG-301", "name": "Upper Hip Clevis Yoke", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Anod.", "shapes": pick_many(s300, "THG_301"), "gdt": "⊥ 0.025 [A]", "ra": "Ra 0.8 boss", "fit": "PCD Ø52 (6×M5)", "note": "2× Ø4 H7 dowels + 36.2×28.2 stadium socket for G10+CFRP tube."},
                {"pn": "THG-302", "name": "Lower Knee Clevis Yoke", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Anod.", "shapes": pick_many(s300, "THG_302"), "gdt": "□ 0.020 [A]", "ra": "Ra 0.8 face", "fit": "PCD Ø68 (6×M4)", "note": "Direct knee motor coupling w/ MGN12H ±15 mm ICR rail mount."},
                {"pn": "THG-304", "name": "Aero-Oval CFRP Thigh Tube", "mat": "Toray T700 3K", "proc": "Bladder Mold · 3.2 wall", "shapes": pick_many(s300, "THG_304"), "gdt": "∥ 0.10 [A]", "ra": "UV Clear", "fit": "36×28 oval + Y-hole", "note": "Detent hole bored on coronal neutral Y-axis (0 sagittal notch!)."},
                {"pn": "THG-305", "name": "Keyed Ti64 Inner Slider", "mat": "Ti-6Al-4V / Al 7075", "proc": "CNC + Laser Scale", "shapes": pick_many(s300, "THG_305"), "gdt": "∥ 0.025 [A]", "ra": "Ra 0.8 OD", "fit": "10× Ø6.05 @10 mm", "note": "Anti-rotation keyway · 360–480 mm telescoping range (120 mm)."},
                {"pn": "THG-307", "name": "Teal Split-Clamp Collar", "mat": "Al 6061-T6", "proc": "CNC + Slit Saw · Teal", "shapes": pick_many(s300, "THG_307"), "gdt": "⊥ 0.030 [A]", "ra": "Ra 1.6", "fit": "2.0 mm pinch slit", "note": "2× M5 Gr12.9 ears + Ø6 H7 17-4PH detent pin & cam lever pivot."},
                {"pn": "SHK-401", "name": "Shank Upper Knee Clevis", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Anod.", "shapes": pick_many(s400, "SHK_401"), "gdt": "⊥ 0.025 [A]", "ra": "Ra 0.8 boss", "fit": "PCD Ø52 (6×M5)", "note": "2× Ø4 H7 dowels + 0.5 mm G10 galvanic seat + 140 mm cable loop."},
            ],
            [
                "1. ALL projections computed directly from real build123d ASM-300/400 solids.",
                "2. MANDATORY: Install 0.5 mm G10/GFRP sleeve (THG-303/SHK-403) before CFRP↔Al clamp.",
                "3. Bore Ø6.05 detent holes along Y-axis neutral plane — protects coronal bending SF.",
                "4. Verify H7/g6 sliding clearance over full 120 mm stroke with zero bind or rattle.",
                "5. Deburr cut CFRP edges wet with diamond stone; epoxy-seal exposed fiber ends.",
            ],
            EXO_DWG_DIR / "EXO_FAB02_Leg_Frame_Parts.png",
            EXO_DWG_DIR / "EXO_FAB02_Leg_Frame_Parts.svg",
            ASSETS_DIR / "exo12dof_fab02_leg_frame_parts.png",
        )

    # --- 3. EXO_FAB03 ---
    if want("exo_fab03"):
        _build_fab_sheet(
            "12-DOF EXO — REAL B-REP PART FABRICATION 3: AFO, CUFF, SHELL & G10 (JIS B 0001)",
            "Actual OpenCASCADE HLR Projections of ASM-500 Foot/Ankle, PA12-CF30 Cuff, PC/ABS Shell & Galvanic Sleeve Solids",
            "EXO-FAB-03", proj, "3 / 3 (FAB)",
            [
                {"pn": "FT-502A", "name": "Ti-6Al-4V Lower L-Yoke", "mat": "Ti-6Al-4V Gr 5", "proc": "5-Axis CNC · Peen", "shapes": pick_many(s500, "FT_502A"), "gdt": "⊥ 0.020 [A]", "ra": "Ra 0.8 fillet", "fit": "65–95 mm serrated", "note": "SF 7649 primer REQUIRED before Loctite 243/263 on Ti-6Al-4V."},
                {"pn": "FT-501A", "name": "CFRP Heel Chassis Deck", "mat": "Toray T700 3K", "proc": "Comp. Mold · UV Clear", "shapes": pick_many(s500, "FT_501A"), "gdt": "PROF 0.30 [A]", "ra": "Matte UV", "fit": "GRF pod pocket", "note": "Houses FootGRF-4L IP67 pod & length-adjuster rail seats."},
                {"pn": "FT-501C", "name": "Length Adjuster Rail (L)", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Hard Anod.", "shapes": pick_many(s500, "FT_501C_Al7075_Length_Rail_L"), "gdt": "□ 0.030 [A]", "ra": "Ra 0.8 rail", "fit": "220–300 mm (5 mm)", "note": "Side Ø4 quick-pin indexing (EU 35–46) w/ GFRP shim isolation."},
                {"pn": "THG-310", "name": "PA12-CF30 Thigh Cuff Shell", "mat": "PA12-CF30", "proc": "SLS / Inj. Mold", "shapes": pick_many(s300, "THG_310_PA12CF"), "gdt": "PROF 0.25 [A]", "ra": "Bead-Blast", "fit": "Cam-Ratchet + M4 plate", "note": "BAN: NO anaerobic Loctite on PA12-CF! Use Nyloc / steel plate."},
                {"pn": "PEL-108", "name": "PC/ABS Backpack Shell", "mat": "PC/ABS UL94 V-0", "proc": "Inj. Mold · 2.0° Draft", "shapes": pick_many(s100, "PEL_108"), "gdt": "PROF 0.20 [A]", "ra": "SPI C-2", "fit": "2.5 mm wall + O-ring", "note": "Heat-set M3 brass inserts @ 230°C; NO Loctite on PC/ABS!"},
                {"pn": "THG-303", "name": "G10/GFRP Galvanic Sleeve", "mat": "FR-4 / G10", "proc": "CNC Tube · 0.5 mm", "shapes": pick_many(s300, "THG_303_GFRP_Galvanic_Sleeve_Upper"), "gdt": "○ 0.05 [A]", "ra": "Ra 1.6", "fit": "> 10 MΩ barrier", "note": "Eliminates CFRP↔Al 7075 galvanic pitting in sweat/saline."},
            ],
            [
                "1. ALL projections computed directly from real build123d ASM-100/300/500 solids.",
                "2. PLASTIC CRAZING BAN: NEVER apply Loctite 222/243/263 directly on PC/ABS or PA12-CF.",
                "3. PASSIVE METAL PRIMER: Apply Loctite SF 7649 on Ti-6Al-4V & SS304 before threadlocker.",
                "4. Molding: Uniform 2.5±0.1 mm wall, 2.0° draft, max rib 0.6× wall (1.5 mm).",
                "5. All skin-contact TPU pads/liners (PEL-113/THG-311/SHK-409) comply w/ ISO 10993.",
            ],
            EXO_DWG_DIR / "EXO_FAB03_Foot_Cuff_Mold_Parts.png",
            EXO_DWG_DIR / "EXO_FAB03_Foot_Cuff_Mold_Parts.svg",
            ASSETS_DIR / "exo12dof_fab03_foot_cuff_mold_parts.png",
        )

    # --- 4. EXO_Motor_Frame_Coupling_Loctite ---
    if want("exo_cpl"):
        sh = JisSheet(
            "12-DOF EXO — REAL B-REP MOTOR-FRAME COUPLING, SECTION & LOCTITE (JIS B 0001)",
            "Actual OpenCASCADE Exploded Stack (PEL-103 ↔ ASM-200A QDD ↔ THG-301) · True 2:1 Hatched Axial Section · Star Torque & Loctite 222/243/263/609",
            "EXO-CPL-202", proj, "5.0", "CPL 1 / 1", "2:1 / NTS",
        )
        # Align QDD along X axis so PEL-103 (-X) mates to QDD back and THG-301 (+X) mates to QDD output!
        pel_fl = pick_many(s100, "PEL_103_Hip_Flange_PCD68_R")
        pel_c = bbox_center(pel_fl) if pel_fl else (0, 0, 0)
        pel_local = move_shapes(pel_fl, -pel_c[0], -pel_c[1], -pel_c[2])

        qdd_c = bbox_center(s200)
        # Rotate QDD from Z-axis to X-axis (90 deg around Y)
        qdd_rot = rotate_shapes(move_shapes(s200, -qdd_c[0], -qdd_c[1], -qdd_c[2]), (0, 1, 0), 90.0)
        thg_fl = pick_many(s300, "THG_301") + pick_many(s300, "FST_T_Hip")
        thg_c = bbox_center(pick_many(s300, "THG_301"))
        thg_local = move_shapes(thg_fl, -thg_c[0], -thg_c[1], -thg_c[2] - 25.0)

        # Panel 1 (Top-Left): TRUE 3D Exploded Isometric HLR
        p1 = sh.panel_box(sh.ix + 6, sh.iy + 32, 465, 290, "VIEW A — REAL 3D EXPLODED MOTOR ↔ FRAME COUPLING (OCCT HLR)", "PEL-103 (PCD Ø68) ↔ QDD-201 Housing / Gears / CRB / QDD-202 (PCD Ø52) ↔ THG-301 Yoke")
        q_house = pick_many(qdd_rot, "QDD_201", "QDD_204")
        q_motor = pick_many(qdd_rot, "QDD_217", "QDD_218", "QDD_220", "QDD_223", "QDD_224")
        q_gear = pick_many(qdd_rot, "QDD_210", "QDD_211", "QDD_212", "QDD_213", "QDD_214", "QDD_215")
        q_crb = pick_many(qdd_rot, "QDD_205", "QDD_206", "QDD_207", "QDD_203", "QDD_221")
        q_out = pick_many(qdd_rot, "QDD_202", "FST_Q01", "FST_Q03")
        _draw_exploded_iso(
            sh, p1,
            [
                ("1", pel_local, (-140.0, 0.0, 0.0), "PEL-103 Hip Flange"),
                ("2", q_house, (-72.0, 0.0, 0.0), "QDD-201 Housing"),
                ("3", q_motor, (-14.0, 0.0, 0.0), "Stator / Brake"),
                ("4", q_gear, (46.0, 0.0, 0.0), "2-Stage Planetary"),
                ("5", q_crb, (102.0, 0.0, 0.0), "RB6013/8016 CRB"),
                ("6", q_out, (152.0, 0.0, 0.0), "QDD-202 PCD52 + Dowels"),
                ("7", thg_local, (226.0, 0.0, 0.0), "THG-301 Thigh Clevis"),
            ],
            view_dir=(0.75, -1.35, 0.65),
            axis_pts=((-165.0, 0.0, 0.0), (255.0, 0.0, 0.0)),
            vis_lw=0.45,
        )

        # Panel 2 (Top-Right): TRUE 2:1 Hatched Axial Cross-Section of QDD
        p2 = sh.panel_box(sh.ix + 477, sh.iy + 32, 328, 178, "SECTION A–A — REAL 2:1 AXIAL QDD CUT (build123d.section)", "Hollow Ø26 Bore · Stator Fins · Planetary · CRB · Output Flange")
        sec_faces = slice_section_faces(qdd_rot, Plane.XZ)
        stx = sh.draw_section_in_box(p2, sec_faces, pad_frac=0.14, lw=0.55)
        sh.ax.text(p2[0] + 6, p2[1] + p2[3] - 4, "HATCH: /// Al 7075  |  \\\\\\ Steel/Ti/CRB  |  ++++ Cu Coil  |  \\\\ Polymer", fontsize=4.1, color="#222222")

        # Panel 3 (Middle-Right): REAL Axial Front HLR of QDD-202 Output Flange w/ Star-Pattern 1..6
        p3 = sh.panel_box(sh.ix + 477, sh.iy + 216, 328, 106, "VIEW B — REAL PCD Ø52 STAR TORQUE (30%→70%→100%)", "1→2→3→4→5→6 Opposing Order · 2× ISO 2338 Dowels Carry Shear")
        fl_only = pick_many(s200, "QDD_202")
        fv, _ = hlr_project(fl_only, (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), include_hidden=False)
        ftx = sh.draw_hlr_in_box((p3[0], p3[1], p3[2] * 0.44, p3[3]), fv, (), pad_frac=0.18, vis_lw=0.58)
        for ang_deg, lbl in ((-90, "1"), (90, "2"), (-30, "3"), (150, "4"), (30, "5"), (-150, "6")):
            bx_t, by_t = ftx((26.0 * math.cos(math.radians(ang_deg)), 26.0 * math.sin(math.radians(ang_deg))))
            sh.ax.add_patch(Circle((bx_t, by_t), 4.0, facecolor="#FFFFFF", ec="#0A0A0A", lw=0.65, zorder=9))
            sh.ax.text(bx_t, by_t, lbl, ha="center", va="center", fontsize=4.2, fontweight="bold", zorder=10)
        sh.ax.text(p3[0] + p3[2] * 0.48, p3[1] + 22, "DFA FASTENER MINIMIZATION:\n• 2× Ø4 m6 Dowels carry radial shear\n• Bolts carry axial preload ONLY\n• 6× M5 Gr12.9 = 10–12× bolt eq.\n• Use Heli-Coil (>5 teardown cycles)\n• Mark w/ Dykem Cross-Check paint", va="top", fontsize=4.5, color="#111111", family="DejaVu Sans")

        # Bottom Band: Loctite Matrix + MAT-01..06 + Title Block
        by = sh.iy + 328
        sh.draw_table(sh.ix + 6, by, [36, 56, 56, 118, 36, 98], "LOCTITE / RETAINING COMPOUND / ACTIVATOR MATRIX (METAL vs PLASTIC)", ["COLOR", "GRADE", "TYPE", "TARGET JOINTS", "CURE", "MANDATORY RULE"], LOCTITE_ROWS, row_h=9.6, fs=4.4)
        mat_rows = [
            ["MAT-01", "PEL-103 ↔ QDD-201", "Ø68 / Ø74 H7", "2×Ø4 m6", "9.8 Nm NL-X5", "Loctite 243"],
            ["MAT-02", "QDD-202 ↔ THG-301", "Ø52 / Ø42 g6", "2×Ø4 m6", "9.8 Nm NL-X5", "Loctite 243"],
            ["MAT-03", "THG-302 ↔ QDD-201", "Ø68 / Ø74 H7", "2×Ø3 m6", "4.9 Nm NL-X4", "Loctite 243"],
            ["MAT-04", "QDD-202 ↔ SHK-401", "Ø52 / Ø42 g6", "2×Ø4 m6", "9.8 Nm NL-X5", "Loctite 243"],
            ["MAT-05", "SHK-402 ↔ QDD-200B", "Ø42 / Ø34 H7", "2×Ø3 m6", "4.9 Nm NL-X4", "Loctite 243"],
            ["MAT-06", "QDD-200B ↔ FT-502B", "Ø42 / Ø34 H7", "2×Ø3 m6", "4.9 Nm NL-X4", "SF7649 + 243"],
        ]
        sh.draw_table(sh.ix + 412, by, [38, 86, 62, 46, 62, 99], "MATING INTERFACE SCHEDULE (1,004 FASTENERS · 4 HEX KEYS)", ["ID", "INTERFACE", "PCD / FIT", "DOWEL", "TORQUE", "LOCTITE"], mat_rows, row_h=9.6, fs=4.4)
        sh.draw_table(sh.ix + 6, by + 76, [394], "PRE-LOAD & SAFETY CHECKLIST", ["RULE"], [
            ["1. Degrease every tapped hole & SHCS with 99% IPA; verify thread engagement ≥ 1.8D–2.0D in Al 7075-T6."],
            ["2. Wait 10 min fixture / 24 h full cure at 22°C before dynamic gait torque testing or patient trials."],
            ["3. NEVER apply anaerobic Loctite directly on PC/ABS, PA12-CF30, or POM (stress crazing failure)."],
            ["4. Fastener DFA: M2.5 / M3 / M4 / M5 ISO 4762 only (4 hex keys cover entire 12-DOF exoskeleton)."],
        ], row_h=12.0, fs=4.4)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 76, 202.0, 68.0)
        sh.save(EXO_DWG_DIR / "EXO_Motor_Frame_Coupling_Loctite.png", EXO_DWG_DIR / "EXO_Motor_Frame_Coupling_Loctite.svg", ASSETS_DIR / "exo12dof_motor_frame_coupling_assembly.png")

    # --- 5. EXO_Sheet3_Legs_ASM300_400 (TRUE 3D EXPLODED + REAL SECTIONS!) ---
    if want("exo_legs"):
        sh = JisSheet(
            "12-DOF EXO — LEG FRAME EXPLODED ASSEMBLY & REAL SECTIONS (ASM-300 / ASM-400)",
            "Actual OpenCASCADE 3D B-Rep Exploded Stacks (79 Solids) · True XZ Longitudinal & XY Transverse Hatched Sections · JIS B 0001",
            "EXO-ASM340-301", proj, "5.0", "LEG 3 / 8", "1:3 / 1:1",
        )
        p1 = sh.panel_box(sh.ix + 6, sh.iy + 32, 268, 355, "ASM-300 THIGH — REAL 3D EXPLODED HLR", "31 Real Solids · 360–480 mm · ±15 mm ICR")
        _draw_exploded_iso(
            sh, p1,
            [
                ("1", pick_many(s300, "THG_301", "FST_T_Hip"), (0, 0, 145), "THG-301 Upper Clevis"),
                ("2", pick_many(s300, "THG_303_GFRP_Galvanic_Sleeve_Upper"), (0, 0, 92), "G10 Upper Sleeve"),
                ("3", pick_many(s300, "THG_304", "THG_306"), (0, 0, 40), "CFRP Tube + Raceway"),
                ("4", pick_many(s300, "THG_303_GFRP_Galvanic_Sleeve_Lower"), (0, 0, -4), "G10 Lower Sleeve"),
                ("5", pick_many(s300, "THG_307", "FST_T01"), (0, 0, -45), "Split Collar"),
                ("6", pick_many(s300, "THG_308", "THG_309"), (-68, 0, -45), "Detent Pin + Cam"),
                ("7", pick_many(s300, "THG_305"), (0, 0, -108), "Keyed Slider"),
                ("8", pick_many(s300, "THG_310", "THG_311", "THG_312"), (78, 0, -108), "ICR + Cuff + Cam-Ratchet"),
                ("9", pick_many(s300, "THG_302"), (0, 0, -172), "Lower Knee Clevis"),
            ],
            view_dir=(1.05, -1.25, 0.42),
            axis_pts=((0, 0, -185), (0, 0, 590)),
            vis_lw=0.46, balloon_r=4.3,
        )

        p2 = sh.panel_box(sh.ix + 280, sh.iy + 32, 268, 355, "ASM-400 SHANK — REAL 3D EXPLODED HLR", "33 Real Solids · 340–460 mm · PCD Ø52→Ø42")
        _draw_exploded_iso(
            sh, p2,
            [
                ("10", pick_many(s400, "SHK_401", "FST_S01", "FST_S04"), (0, 0, 145), "SHK-401 Knee Clevis"),
                ("11", pick_many(s400, "SHK_403_GFRP_Galvanic_Sleeve_Upper"), (0, 0, 92), "G10 Upper Sleeve"),
                ("12", pick_many(s400, "SHK_404", "SHK_410"), (0, 0, 40), "CFRP Shank Tube"),
                ("13", pick_many(s400, "SHK_406_Teal", "FST_S02"), (0, 0, -45), "Split Collar"),
                ("14", pick_many(s400, "SHK_407", "SHK_406_Cam"), (-68, 0, -45), "Detent Pin + Cam"),
                ("15", pick_many(s400, "SHK_405"), (0, 0, -108), "Keyed Shank Slider"),
                ("16", pick_many(s400, "SHK_408", "SHK_409"), (78, 0, -108), "ICR + Calf Cuff"),
                ("17", pick_many(s400, "SHK_402", "FST_S05", "FST_S06"), (0, 0, -172), "Ankle Clevis PCD42"),
            ],
            view_dir=(1.05, -1.25, 0.42),
            axis_pts=((0, 0, -185), (0, 0, 560)),
            vis_lw=0.46, balloon_r=4.3,
        )

        # Panel 3: REAL Longitudinal XZ Section A-A
        p3 = sh.panel_box(sh.ix + 554, sh.iy + 32, 251, 210, "SECTION A–A — REAL XZ CUT (ASM-300)", "Assembled B-Rep Wall, G10, Slider & Detent Holes")
        sec_xz = slice_section_faces(s300, Plane.XZ)
        sh.draw_section_in_box(p3, sec_xz, pad_frac=0.12, lw=0.52)

        # Panel 4: REAL Transverse XY Section B-B at detent height Z=196 mm
        p4 = sh.panel_box(sh.ix + 554, sh.iy + 248, 251, 139, "SECTION B–B — REAL XY CUT @ Z=196 mm", "CFRP Oval 36×28 (hatch: xxx) · G10 · Ti64 · Y-Pin")
        sec_xy = slice_section_faces(s300, Plane.XY.offset(196.0))
        sh.draw_section_in_box(p4, sec_xy, pad_frac=0.16, lw=0.58)

        # Bottom band: L1-L6 Assembly Sequence + Title Block
        by = sh.iy + 394
        l_rows = [
            ["L1", "Clean CFRP ends w/ 99% IPA; epoxy-bond 0.5 mm G10 sleeves (THG-303/SHK-403) before clamp.", "Epoxy Film", "> 10 MΩ DMM"],
            ["L2", "Press 2× ISO 2338 Ø4 dowels into THG-301/SHK-401; mate QDD-202 PCD Ø52; star-torque 6×M5.", "Loctite 243 + NL-X5", "9.8 Nm · DTI OK"],
            ["L3", "Slide keyed slider (THG-305/SHK-405) inside G10+CFRP; fit split collar & Y-axis Ø6 pin.", "243 Metal Ears Only", "1,000 N Pull"],
            ["L4", "Mount MGN12H ±15 mm ICR rail to knee clevis; star-torque 8×M3×10 (reduces shear −36%).", "Loctite 243 + NL-X3", "Smooth ±15 mm"],
            ["L5", "Bolt PA12-CF30 cuffs via steel backing plates (NO Loctite on plastic!) & attach cam-ratchet strap.", "Dry / Nyloc Only", "Zero pinch ROM"],
            ["L6", "Route W2/W4/W6 harness in dorsal 8 mm raceway w/ 140 mm slack loop to Shank & AFO.", "P-Clip + Braid", "0 N @ MAX stroke"],
        ]
        sh.draw_table(sh.ix + 6, by, [34, 344, 108, 104], "LEG FRAME ASSEMBLY SEQUENCE (L1–L6 · LOCTITE & QC GATES)", ["STEP", "ASSEMBLY ACTION (REAL B-REP PART NOS)", "LOCTITE / BARRIER", "TORQUE / QC"], l_rows, row_h=17.5, fs=4.6)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 56.0, 202.0, 68.0)
        sh.save(EXO_DWG_DIR / "EXO_Sheet3_Legs_ASM300_400.png", EXO_DWG_DIR / "EXO_Sheet3_Legs_ASM300_400.svg", ASSETS_DIR / "exo12dof_iso_sheet3_legs.png")

    # --- 6. EXO_Factory_Modular_Assembly ---
    if want("exo_mod"):
        sh = JisSheet(
            "12-DOF EXO — PRODUCTION MODULAR ASSEMBLY (REAL 3D B-REP · ISO 13485)",
            "6 Real OpenCASCADE Exploded Sub-Assemblies (365 Solids) · MAT-01..06 Interfaces · Sensor Comm · Loctite 222/243/263/609 · DFA",
            "EXO-ASM-STD-001", proj, "5.0", "ASM 1 / 1", "NTS",
        )
        mods = [
            ("MOD-1 · ASM-100 PELVIS & HUB", "PEL-103 Ø74 H7 → MOD-2 · XT60/M12/STO", [
                ("1", pick_many(s100, "PEL_101", "PEL_104", "PEL_105"), (0, 0, 0), "Spine"),
                ("2", pick_many(s100, "PEL_114"), (0, -70, 0), "PelvicHub-8L"),
                ("3", pick_many(s100, "PEL_115"), (0, -140, 0), "48V 15S4P"),
                ("4", pick_many(s100, "PEL_108", "PEL_110", "PEL_111", "PEL_116"), (0, -210, 0), "Shell"),
            ], (0.9, -1.4, 0.55)),
            ("MOD-2 · ASM-200A QDD (×12)", "PCD Ø68/Ø52 + 2×Ø4 m6 · J_BUS GH-4P", [
                ("5", pick_many(s200, "QDD_201", "QDD_204"), (0, 0, -45), "Housing"),
                ("6", pick_many(s200, "QDD_217", "QDD_218", "QDD_220", "QDD_223"), (0, 0, -5), "Stator"),
                ("7", pick_many(s200, "QDD_210", "QDD_211", "QDD_212", "QDD_215"), (0, 0, 42), "Gears"),
                ("8", pick_many(s200, "QDD_202", "QDD_205", "QDD_206", "QDD_203"), (0, 0, 92), "CRB+Flange"),
            ], (1.1, -1.2, 0.85)),
            ("MOD-3 · ASM-300 THIGH (×2)", "THG-301/302 · ±15 mm ICR · 140 mm Loop", [
                ("9", pick_many(s300, "THG_301"), (0, 0, 110), "Hip Clevis"),
                ("10", pick_many(s300, "THG_304", "THG_303"), (0, 0, 35), "G10+CFRP"),
                ("11", pick_many(s300, "THG_307", "THG_308", "THG_309"), (0, 0, -30), "Collar"),
                ("12", pick_many(s300, "THG_305", "THG_310", "THG_302"), (0, 0, -95), "Slider+Cuff"),
            ], (1.05, -1.25, 0.45)),
            ("MOD-4 · ASM-400 SHANK (×2)", "SHK-401 PCD52 → SHK-402 PCD42 · CAN-FD", [
                ("13", pick_many(s400, "SHK_401"), (0, 0, 110), "Knee Clevis"),
                ("14", pick_many(s400, "SHK_404", "SHK_403"), (0, 0, 35), "G10+CFRP"),
                ("15", pick_many(s400, "SHK_406", "SHK_407"), (0, 0, -30), "Collar"),
                ("16", pick_many(s400, "SHK_405", "SHK_408", "SHK_402"), (0, 0, -95), "Slider+Cuff"),
            ], (1.05, -1.25, 0.45)),
            ("MOD-5 · ASM-500 AFO & GRF (×2)", "FT-502B Ti64 · 4× GRF GH-4P · 120Ω", [
                ("17", pick_many(s500, "FT_502B", "FT_502C"), (0, 0, 90), "Ankle Clevis"),
                ("18", pick_many(s500, "FT_502A", "FT_509"), (0, 0, 40), "L-Yoke"),
                ("19", pick_many(s500, "FT_501A", "FT_501B", "FT_501C", "FT_504"), (0, 0, -10), "Deck+GRF"),
                ("20", pick_many(s500, "FT_507", "FT_508"), (0, 0, -55), "Outsole"),
            ], (1.1, -1.25, 0.65)),
            ("MOD-6 · EXO-ID COVERS & SEAL", "M3 Brass Inserts · NO LOCTITE ON PC/ABS", [
                ("21", pick_many(s100, "PEL_109", "PEL_113"), (0, 60, 0), "Lumbar+Pad"),
                ("22", pick_many(s100, "PEL_112"), (0, 0, 0), "EPDM O-ring"),
                ("23", pick_many(s200, "QDD_228", "QDD_229", "QDD_230"), (110, 0, 0), "QDD Shroud"),
            ], (0.95, -1.3, 0.72)),
        ]
        cw, ch, gap = 264.0, 178.0, 6.0
        for idx, (mt, ms, grps, vd) in enumerate(mods):
            r, c = idx // 3, idx % 3
            bx_m, by_m = sh.ix + 6 + c * (cw + gap), sh.iy + 32 + r * (ch + gap)
            inner = sh.panel_box(bx_m, by_m, cw, ch, mt, ms)
            _draw_exploded_iso(sh, inner, grps, view_dir=vd, vis_lw=0.42, balloon_r=3.9)

        by = sh.iy + 402
        trows = [
            ["1–4", "MOD-1", "ASM-100 Pelvis & Hub-8L", "PEL-103 Ø74 H7 → QDD", "XT60 · 58V · M12 · STO", "6×M5 · 9.8 Nm", "NL-X5 + 243", "Hi-Pot 4 kVAC"],
            ["5–8", "MOD-2", "ASM-200A QDD (×12)", "PCD Ø68/52 + 2×Ø4 m6", "J_BUS GH-4P", "6×M5 · 9.8 Nm", "243 / 263 / 609", "Brake ≥ 120 Nm"],
            ["9–12", "MOD-3", "ASM-300 Thigh (×2)", "±15 mm ICR · Y-Detent", "W2/W4/W6 140mm", "M5 9.8 / M4 4.9", "G10 + 243", "1,000 N Pull"],
            ["13–16", "MOD-4", "ASM-400 Shank (×2)", "PCD Ø52 → Ø42", "W6/W7 CAN-FD", "6×M5 · 9.8 Nm", "G10 + NL-X5 + 243", "0 Pinch ROM"],
            ["17–20", "MOD-5", "ASM-500 AFO/GRF (×2)", "FT-502B Ti-6Al-4V", "4× GRF + 120Ω", "6×M4 · 4.9 Nm", "SF7649 + 243", "Zero ≤ ±0.5 N"],
            ["21–23", "MOD-6", "Covers, Seals & Crutch", "Brass Heat-Set @230°C", "W11 RS-485", "M3 0.8 / M4 1.6", "NO LOCTITE!", "SWD + Asym FAT"],
        ]
        sh.draw_table(sh.ix + 6, by, [30, 38, 102, 86, 86, 62, 74, 114], "SHOP-FLOOR MODULAR ROUTING, MATING, SENSOR COMM, LOCTITE & QC (DFA: 4 HEX KEYS)", ["BAL", "MOD", "SUB-ASSEMBLY", "MATING", "COMM", "TORQUE", "LOCTITE", "EOL QC"], trows, row_h=12.0, fs=4.4)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 26.0, 202.0, 68.0)
        sh.save(EXO_DWG_DIR / "EXO_Factory_Modular_Assembly.png", EXO_DWG_DIR / "EXO_Factory_Modular_Assembly.svg", ASSETS_DIR / "exo12dof_modular_assembly_diagrams.png")


def build_all_gaitlite(sheets_filter: Optional[set[str]]) -> None:
    print("Loading REAL GaitLite-W1 B-Rep CAD solids (read-only)...")
    t0 = time.time()
    sg = load_cad_solids(GW1_CAD_DIR / "gaitlite_w1_complete.py")
    print(f"Loaded GaitLite solids in {time.time()-t0:.1f}s: GW1={len(sg)}")
    proj = "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)"

    def want(k: str) -> bool:
        return sheets_filter is None or k in sheets_filter

    # --- 7. GW1_FAB01 ---
    if want("gw1_fab01"):
        _build_fab_sheet(
            "GAITLITE-W1 — REAL B-REP PART FABRICATION 1: SPINE, WINGS & QDD (JIS B 0001)",
            "Actual OpenCASCADE HLR Projections (Front / Side / Isometric) · Exact BBox Dimensions · 6.00:1 Planetary (12+2×24=60)",
            "GW1-FAB-01", proj, "1 / 2 (FAB)",
            [
                {"pn": "LW-102", "name": "CNC Rear Spine Arch", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Clear Anod.", "shapes": pick_many(sg, "LW_102"), "gdt": "□ 0.05 [A]", "ra": "Ra 1.6 datum", "fit": "4× M2.5 standoffs", "note": "Main spine load arch; mounts GaitLite-4L & 2× Poka-Yoke pins."},
                {"pn": "LW-111", "name": "CNC Waist Wing (R)", "mat": "Al 7075-T6", "proc": "5-Axis CNC · Champagne", "shapes": pick_many(sg, "LW_111_Waist_Width_Wing_R"), "gdt": "⊥ 0.03 [A]", "ra": "Ra 0.8 boss", "fit": "Ø54 H7 / PCD Ø58", "note": "6× M3-6H + 2× Ø3 H7 dowels mating QDD pod (LW-201)."},
                {"pn": "LW-112", "name": "Waist Width Clamp (R)", "mat": "Al 6061-T6", "proc": "3-Axis CNC · Teal Anod.", "shapes": pick_many(sg, "LW_112_Waist_Clamp_Block_R"), "gdt": "∥ 0.03 [A]", "ra": "Ra 1.6", "fit": "330–420 mm ANSUR", "note": "2× M4×12 (3.0 Nm + Loctite 243) + Ø5.0 H7 detent bore."},
                {"pn": "LW-201", "name": "Finned QDD Housing (R)", "mat": "Al 7075-T6", "proc": "Turn-Mill · 24 Fins", "shapes": pick_many(sg, "LW_201_QDD_Finned_Housing_R"), "gdt": "◎ 0.015 [A]", "ra": "Ra 0.8 seat", "fit": "Ø54/Ø24/Ø55 H7", "note": "6802ZZ + THK RB3510 CRB seats; Loctite 609 thin film."},
                {"pn": "LW-204", "name": "Rotor Bell & Shaft (R)", "mat": "4140 HT 38HRC", "proc": "Lathe + Cyl. Grind", "shapes": pick_many(sg, "LW_204_Rotor_Bell_Shaft_R"), "gdt": "◎ 0.008 [A]", "ra": "Ra 0.8 jrnl", "fit": "Ø15 k6 / Ø12 k6", "note": "Integral sun shaft + 14-pole N52SH arc magnet seat."},
                {"pn": "LW-208", "name": "3-Pin Planet Carrier (R)", "mat": "Al 7075-T6", "proc": "5-Axis CNC · Hard Anod.", "shapes": pick_many(sg, "LW_208")[:1], "gdt": "◎ 0.010 [A]", "ra": "Ra 0.8 pins", "fit": "PCD Ø35 / Ø38.4 g6", "note": "3× Ø6 H7 @ R13.5 ±0.015; 6× M3-6H mating LW-301 arm."},
            ],
            [
                "1. ALL projections computed directly from real gaitlite_w1_complete.py B-Rep solids.",
                "2. Mask Ø54 H7 / Ø24 H7 / Ø55 H7 / Ø38.4 g6 bearing fits prior to anodizing.",
                "3. Gear train: Ring Z=60 / Planet Z=24 (×3) / Sun Z=12, m=0.85, DIN 6 (6.00:1).",
                "4. Fastener DFA: Single M3 hex key covers LW-111, LW-201, LW-208, LW-301 & cover.",
            ],
            GW1_DWG_DIR / "GW1_FAB01_Spine_Wings_QDD_Parts.png",
            GW1_DWG_DIR / "GW1_FAB01_Spine_Wings_QDD_Parts.svg",
            ASSETS_DIR / "gaitlite_fab01_spine_wings_qdd_parts.png",
        )

    # --- 8. GW1_FAB02 ---
    if want("gw1_fab02"):
        _build_fab_sheet(
            "GAITLITE-W1 — REAL B-REP PART FABRICATION 2: LEG ARM, SLIDER & SHELL (JIS B 0001)",
            "Actual OpenCASCADE HLR Projections of LW-301..308 & LW-104 Real 3D B-Rep Solids · Molding Draft & Galvanic Isolation",
            "GW1-FAB-02", proj, "2 / 2 (FAB)",
            [
                {"pn": "LW-301", "name": "Hip Output Arm + Hinge (R)", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Clear Anod.", "shapes": pick_many(sg, "LW_301_CNC_Hip_Output_Arm_R"), "gdt": "⊥ 0.025 [A]", "ra": "Ra 0.8 hub", "fit": "PCD Ø35 / Ø6 abd.", "note": "6× M3 + 2× Ø3 dowels + passive Ø6 H7 abduction hinge (±12°)."},
                {"pn": "LW-303", "name": "CFRP Thigh Blade (R)", "mat": "Toray T700 3K", "proc": "Bladder Mold · 2.5 wall", "shapes": pick_many(sg, "LW_303")[:1], "gdt": "∥ 0.10 [A]", "ra": "UV Clear", "fit": "24×14 oval + G10", "note": "Epoxy-bond LW-302 0.5 mm G10 sleeve inside clamp socket."},
                {"pn": "LW-304", "name": "Split Clamp Collar (R)", "mat": "Al 6061-T6", "proc": "CNC + Slit Saw · Teal", "shapes": pick_many(sg, "LW_304")[:1], "gdt": "⊥ 0.030 [A]", "ra": "Ra 1.6", "fit": "2.0 mm pinch slit", "note": "1× M4×14 (3.0 Nm + Loctite 243) + Ø5.2 quick-plunger boss."},
                {"pn": "LW-306", "name": "Keyed Length Slider (R)", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Hard Anod.", "shapes": pick_many(sg, "LW_306")[:1], "gdt": "∥ 0.025 [A]", "ra": "Ra 0.8 OD", "fit": "6× Ø5.1 @10 mm", "note": "60 mm tool-free adjustment; detent pull ≥ 400 N."},
                {"pn": "LW-308", "name": "PA12-CF30 Thigh Paddle (R)", "mat": "PA12-CF30", "proc": "SLS / Inj. Mold", "shapes": pick_many(sg, "LW_308")[:1], "gdt": "PROF 0.25 [A]", "ra": "Bead-Blast", "fit": "34×4.0 strap slots", "note": "124 cm² wrap area; NO anaerobic Loctite on PA12-CF!"},
                {"pn": "LW-104", "name": "PC/ABS Rear Clamshell", "mat": "PC/ABS UL94 V-0", "proc": "Inj. Mold · 2.0° Draft", "shapes": pick_many(sg, "LW_104_PCABS"), "gdt": "PROF 0.20 [A]", "ra": "SPI C-2", "fit": "2.5 mm wall + O-ring", "note": "4× M3 brass heat-set inserts @ 230°C; NO Loctite!"},
            ],
            [
                "1. ALL projections computed directly from real gaitlite_w1_complete.py B-Rep solids.",
                "2. PLASTIC CRAZING BAN: ZERO anaerobic Loctite on PC/ABS (LW-104) or PA12-CF (LW-308).",
                "3. Always fit LW-302 G10 0.5 mm sleeve on LW-303 CFRP blade before Al 6061 collar.",
                "4. Lightweight DFA: 62 screws total → 3 hex keys (M2.5=4, M3=44, M4=14).",
            ],
            GW1_DWG_DIR / "GW1_FAB02_Leg_Arm_Mold_Parts.png",
            GW1_DWG_DIR / "GW1_FAB02_Leg_Arm_Mold_Parts.svg",
            ASSETS_DIR / "gaitlite_fab02_leg_arm_mold_parts.png",
        )

    # Extract Right-side Hip QDD + Wing + Thigh solids cleanly
    lw_r_wing = [s for s in sg if getattr(s, "label", "").startswith("LW_111_Waist_Width_Wing_R")]
    lw_r_qdd = [s for s in sg if getattr(s, "label", "").startswith("LW_2") and "_R" in getattr(s, "label", "")]
    lw_r_arm = [s for s in sg if getattr(s, "label", "").startswith("LW_301") and "_R" in getattr(s, "label", "")]
    lw_r_leg = [s for s in sg if getattr(s, "label", "").startswith("LW_3") and "_R" in getattr(s, "label", "")]

    # --- 9. GW1_Motor_Frame_Coupling_Loctite ---
    if want("gw1_cpl"):
        sh = JisSheet(
            "GAITLITE-W1 — REAL B-REP MOTOR-FRAME COUPLING, SECTION & LOCTITE (JIS B 0001)",
            "Actual OpenCASCADE Exploded Stack (LW-111 Wing ↔ LW-201..210 QDD Pod ↔ LW-301 Output Arm) · True Hatched Section · Loctite/DFA",
            "GW1-CPL-202", proj, "5.0", "CPL 1 / 1", "2:1 / NTS",
        )
        c_q = bbox_center(lw_r_qdd) if lw_r_qdd else (0, 0, 0)
        wl = move_shapes(lw_r_wing, -c_q[0], -c_q[1], -c_q[2])
        ql = move_shapes(lw_r_qdd, -c_q[0], -c_q[1], -c_q[2])
        al = move_shapes(lw_r_arm, -c_q[0], -c_q[1], -c_q[2])

        p1 = sh.panel_box(sh.ix + 6, sh.iy + 32, 465, 290, "VIEW A — REAL 3D EXPLODED HIP QDD ↔ FRAME COUPLING (OCCT HLR)", "LW-111 Wing (PCD Ø58) ↔ LW-201 Housing / Rotor / 6:1 Gears / RB3510 ↔ LW-301 Output Arm (PCD Ø35)")
        _draw_exploded_iso(
            sh, p1,
            [
                ("1", wl, (-95, 0, 0), "LW-111 Waist Wing"),
                ("2", pick_many(ql, "LW_201"), (-40, 0, 0), "LW-201 Finned Housing"),
                ("3", pick_many(ql, "LW_202", "LW_203", "LW_204"), (12, 0, 0), "Stator / Rotor / 6802"),
                ("4", pick_many(ql, "LW_205", "LW_206", "LW_207", "LW_208"), (64, 0, 0), "6:1 Gear + Carrier"),
                ("5", pick_many(ql, "LW_209", "LW_210"), (114, 0, 0), "RB3510 CRB + Cap"),
                ("6", al, (172, 0, 0), "LW-301 Hip Output Arm"),
            ],
            view_dir=(0.8, -1.35, 0.62),
            axis_pts=((-125, 0, 0), (195, 0, 0)),
            vis_lw=0.46,
        )

        p2 = sh.panel_box(sh.ix + 477, sh.iy + 32, 328, 178, "SECTION A–A — REAL 2:1 AXIAL QDD CUT (build123d.section)", "Fins · Stator Coils · N52SH · 6:1 Planetary · RB3510 CRB")
        sec_faces = slice_section_faces(ql, Plane.XZ)
        if not sec_faces:
            sec_faces = slice_section_faces(ql, Plane.XY)
        sh.draw_section_in_box(p2, sec_faces, pad_frac=0.14, lw=0.55)
        sh.ax.text(p2[0] + 6, p2[1] + p2[3] - 4, "HATCH: /// Al 7075  |  \\\\\\ Steel/CRB  |  ++++ Cu Coil  |  \\\\ Polymer", fontsize=4.1, color="#222222")

        p3 = sh.panel_box(sh.ix + 477, sh.iy + 216, 328, 106, "VIEW B — REAL PCD Ø35 STAR TORQUE (30%→70%→100%)", "1→2→3→4→5→6 Opposing Order · 2× Ø3 m6 Dowels Carry Shear")
        car_only = pick_many(ql, "LW_208") or pick_many(ql, "LW_205")
        fv, _ = hlr_project(car_only if car_only else ql[:2], (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), include_hidden=False)
        ftx = sh.draw_hlr_in_box((p3[0], p3[1], p3[2] * 0.44, p3[3]), fv, (), pad_frac=0.18, vis_lw=0.58)
        for ang_deg, lbl in ((-90, "1"), (90, "2"), (-30, "3"), (150, "4"), (30, "5"), (-150, "6")):
            bx_t, by_t = ftx((17.5 * math.cos(math.radians(ang_deg)), 17.5 * math.sin(math.radians(ang_deg))))
            sh.ax.add_patch(Circle((bx_t, by_t), 3.6, facecolor="#FFFFFF", ec="#0A0A0A", lw=0.65, zorder=9))
            sh.ax.text(bx_t, by_t, lbl, ha="center", va="center", fontsize=4.0, fontweight="bold", zorder=10)
        sh.ax.text(p3[0] + p3[2] * 0.48, p3[1] + 22, "DFA FASTENER MINIMIZATION:\n• Total 62 screws across entire robot\n• 3 hex keys ONLY: M2.5 / M3 / M4\n• 2× Ø3 m6 dowels absorb hip shear\n• Tool-free slider & twin-tab QR straps\n• Mark w/ Dykem Cross-Check paint", va="top", fontsize=4.5, color="#111111", family="DejaVu Sans")

        by = sh.iy + 328
        sh.draw_table(sh.ix + 6, by, [36, 56, 56, 118, 36, 98], "LOCTITE / RETAINING COMPOUND / ACTIVATOR MATRIX (METAL vs PLASTIC)", ["COLOR", "GRADE", "TYPE", "TARGET JOINTS", "CURE", "MANDATORY RULE"], LOCTITE_ROWS, row_h=9.6, fs=4.4)
        gw_rows = [
            ["GW-01", "LW-102 ↔ LW-103 PCBA", "4×M2.5 Boss", "2×Ø2.5", "0.45 Nm", "Loctite 222"],
            ["GW-02", "LW-111 ↔ LW-201 Stator", "PCD Ø58 / Ø54", "2×Ø3 m6", "1.50 Nm", "Loctite 243"],
            ["GW-03", "LW-208 ↔ LW-301 Arm", "PCD Ø35 / Ø38.4", "2×Ø3 m6", "1.50 Nm", "Loctite 243"],
            ["GW-04", "LW-304 ↔ LW-302/303", "24.2×14.2 H7", "Ø4.6 Pin", "3.00 Nm", "G10 + 243 Metal"],
            ["GW-05", "6802ZZ / RB3510 Seats", "Ø24 / Ø55 H7", "—", "Arbor Press", "Loctite 609"],
            ["GW-06", "LW-104 / LW-308 Plastic", "M3 Brass Ins.", "Key Rib", "0.80 Nm", "NO LOCTITE!"],
        ]
        sh.draw_table(sh.ix + 412, by, [38, 86, 62, 46, 62, 99], "GAITLITE MATING INTERFACES (62 SCREWS · 3 HEX KEYS)", ["ID", "INTERFACE", "PCD / FIT", "DOWEL", "TORQUE", "LOCTITE"], gw_rows, row_h=9.6, fs=4.4)
        sh.draw_table(sh.ix + 6, by + 76, [394], "PRE-LOAD & SAFETY CHECKLIST", ["RULE"], [
            ["1. Degrease every metal tapped hole & SHCS with 99% IPA; verify engagement ≥ 1.8D–2.0D in Al 7075."],
            ["2. Wait 10 min fixture / 24 h full cure at 22°C before dynamic hip assist testing."],
            ["3. NEVER apply anaerobic Loctite on PC/ABS (LW-104), PA12-CF30 (LW-308) or POM buckles."],
            ["4. Fastener DFA: M2.5 (4), M3 (44), M4 (14) — 3 hex keys service the entire wearable."],
        ], row_h=12.0, fs=4.4)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 76, 202.0, 68.0)
        sh.save(GW1_DWG_DIR / "GW1_Motor_Frame_Coupling_Loctite.png", GW1_DWG_DIR / "GW1_Motor_Frame_Coupling_Loctite.svg", ASSETS_DIR / "gaitlite_motor_frame_coupling_assembly.png")

    # --- 10. GW1_Sheet8_Leg_Frame_Assembly ---
    if want("gw1_legs"):
        sh = JisSheet(
            "GAITLITE-W1 — THIGH ARM, ABDUCTION HINGE & CUFF EXPLODED ASSEMBLY (JIS B 0001)",
            "Actual OpenCASCADE 3D B-Rep Exploded Stack · Assembled Side HLR · Real Cross-Section · L1–L6 Assembly Sequence",
            "GW1-LEG-301", proj, "5.0", "LEG 8 / 8", "1:2 / 1:1",
        )
        cl = bbox_center(lw_r_leg) if lw_r_leg else (0, 0, 0)
        leg_loc = move_shapes(lw_r_leg, -cl[0], -cl[1], -cl[2])
        p1 = sh.panel_box(sh.ix + 6, sh.iy + 32, 370, 355, "RIGHT THIGH ARM — REAL 3D EXPLODED HLR", "LW-301..313 Actual B-Rep Solids · 60 mm Stroke · ±12° Abd. Hinge")
        _draw_exploded_iso(
            sh, p1,
            [
                ("1", pick_many(leg_loc, "LW_301"), (0, 0, 125), "LW-301 Output Arm"),
                ("2", pick_many(leg_loc, "LW_302"), (0, 0, 75), "LW-302 G10 0.5mm"),
                ("3", pick_many(leg_loc, "LW_303"), (0, 0, 28), "LW-303 CFRP Blade"),
                ("4", pick_many(leg_loc, "LW_304", "LW_305"), (-45, 0, -18), "Collar + Plunger"),
                ("5", pick_many(leg_loc, "LW_306"), (0, 0, -60), "LW-306 Keyed Slider"),
                ("6", pick_many(leg_loc, "LW_307"), (0, 0, -108), "LW-307 Yoke"),
                ("7", pick_many(leg_loc, "LW_308", "LW_309", "LW_310", "LW_311", "LW_312", "LW_313"), (60, 0, -125), "Paddle + Strap"),
            ],
            view_dir=(1.05, -1.25, 0.45),
            axis_pts=((0, 0, -145), (0, 0, 195)),
            vis_lw=0.50, balloon_r=4.6,
        )
        p2 = sh.panel_box(sh.ix + 382, sh.iy + 32, 200, 355, "ASSEMBLED SIDE VIEW (HLR)", "True Bounding Box Projection")
        lv, lhid = hlr_project(leg_loc, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), include_hidden=True)
        sh.draw_hlr_in_box(p2, lv, lhid, pad_frac=0.14, vis_lw=0.58)
        dx_, dy_, dz_ = bbox_dims(leg_loc) if leg_loc else (0, 0, 0)
        sh.ax.text(p2[0] + p2[2] * 0.5, p2[1] + p2[3] - 6, f"ACTUAL BBOX: {dx_:.1f} × {dy_:.1f} × {dz_:.1f} mm", ha="center", fontsize=4.8, fontweight="bold")

        p3 = sh.panel_box(sh.ix + 588, sh.iy + 32, 217, 355, "SECTION A–A — REAL YZ CUT", "LW-301 Hinge · G10 · CFRP · Slider")
        s_yz = slice_section_faces(leg_loc, Plane.YZ)
        if not s_yz:
            s_yz = slice_section_faces(leg_loc, Plane.XZ)
        sh.draw_section_in_box(p3, s_yz, pad_frac=0.14, lw=0.55)

        by = sh.iy + 394
        gl_rows = [
            ["L1", "Clean LW-303 CFRP blade end w/ 99% IPA; epoxy-bond LW-302 0.5 mm G10 sleeve.", "Epoxy Film", "> 10 MΩ DMM"],
            ["L2", "Seat 2× Ø3 dowels + mate LW-301 to LW-208 PCD Ø35; star-torque 6× M3×8.", "Loctite 243 (Blue)", "1.50 Nm + Stripe"],
            ["L3", "Install Ø6 H7 passive abduction hinge pin w/ polymer washers (±12° stop).", "PTFE Film", "0 lateral play"],
            ["L4", "Slide keyed LW-306 into LW-303; tighten LW-304 split collar (M4×14).", "243 Metal Ear Only", "3.0 Nm / ≥400 N"],
            ["L5", "Attach LW-307 yoke & LW-308 PA12-CF30 paddle (Nyloc / steel plate — NO Loctite!).", "Dry / Nyloc", "±8° self-align"],
            ["L6", "Snap LW-309 TPU pad, thread 32 mm twin-tab QR strap & clip W4 SPI cable dorsally.", "P-Clip + Slack", "0 pinch @ 60 mm"],
        ]
        sh.draw_table(sh.ix + 6, by, [34, 344, 108, 104], "THIGH ARM ASSEMBLY SEQUENCE (L1–L6 · LOCTITE & QC GATES)", ["STEP", "ASSEMBLY ACTION (REAL B-REP PART NOS)", "LOCTITE / BARRIER", "TORQUE / QC"], gl_rows, row_h=17.5, fs=4.6)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 56.0, 202.0, 68.0)
        sh.save(GW1_DWG_DIR / "GW1_Sheet8_Leg_Frame_Assembly.png", GW1_DWG_DIR / "GW1_Sheet8_Leg_Frame_Assembly.svg", ASSETS_DIR / "gaitlite_leg_frame_assembly_drawing.png")

    # --- 11. GW1_Factory_Modular_Assembly ---
    if want("gw1_mod"):
        sh = JisSheet(
            "GAITLITE-W1 — PRODUCTION MODULAR ASSEMBLY (REAL 3D B-REP · ISO 13485)",
            "4 Real OpenCASCADE Exploded Modules (221 Solids) · Sensor Comm · Loctite 222/243/609 + Plastic Ban · DFA 3 Hex Keys",
            "GW1-ASM-STD-001", proj, "5.0", "ASM 1 / 1", "NTS",
        )
        mods = [
            ("MOD-1 · WAIST SPINE, 6S1P BMS & HUB", "Datum A → MOD-2 · XT30 / GH-4P / GH-6P", [
                ("1", pick_many(sg, "LW_101", "LW_102"), (0, 50, 0), "Pad+Spine"),
                ("2", pick_many(sg, "LW_103"), (0, 0, 0), "GaitLite-4L"),
                ("3", pick_many(sg, "LW_108"), (0, -55, 0), "6S1P 21700"),
                ("4", pick_many(sg, "LW_111_Waist_Width_Wing_R", "LW_112_Waist_Clamp_Block_R"), (70, 20, 0), "Wing R"),
            ], (0.95, -1.35, 0.62)),
            ("MOD-2 · BILATERAL HIP QDD (6:1 + RB3510)", "PCD Ø58/Ø35 + 2×Ø3 m6 · W2/W3/W4", [
                ("5", pick_many(lw_r_qdd, "LW_201"), (-45, 0, 0), "Housing"),
                ("6", pick_many(lw_r_qdd, "LW_202", "LW_203", "LW_204"), (0, 0, 0), "Stator+Rotor"),
                ("7", pick_many(lw_r_qdd, "LW_205", "LW_206", "LW_207", "LW_208"), (45, 0, 0), "6:1 Gear"),
                ("8", pick_many(lw_r_qdd, "LW_209", "LW_210"), (88, 0, 0), "RB3510+Cap"),
            ], (0.85, -1.35, 0.65)),
            ("MOD-3 · THIGH ARM & 360° CUFF (×2)", "LW-301 Ø6 Abd. Hinge (±12°) → Cuff", [
                ("9", pick_many(lw_r_leg, "LW_301"), (0, 0, 90), "Output Arm"),
                ("10", pick_many(lw_r_leg, "LW_302", "LW_303"), (0, 0, 25), "G10+CFRP"),
                ("11", pick_many(lw_r_leg, "LW_304", "LW_305", "LW_306"), (0, 0, -40), "Collar+Slider"),
                ("12", pick_many(lw_r_leg, "LW_307", "LW_308", "LW_309", "LW_310", "LW_311"), (45, 0, -90), "Paddle+Strap"),
            ], (1.05, -1.25, 0.45)),
            ("MOD-4 · PC/ABS SHELL, O-RING & EOL", "4× M3 Brass Heat-Set · NO LOCTITE!", [
                ("13", pick_many(sg, "LW_104_PCABS"), (0, -45, 0), "Clamshell"),
                ("14", pick_many(sg, "LW_104B"), (0, -5, 0), "EPDM O-Ring"),
                ("15", pick_many(sg, "LW_105", "LW_106", "LW_107"), (0, 40, 0), "RF/LED/Dial"),
                ("16", pick_many(sg, "LW_110"), (45, -35, 0), "USB-C PD"),
            ], (0.95, -1.35, 0.62)),
        ]
        cw, ch, gap = 399.0, 178.0, 6.0
        for idx, (mt, ms, grps, vd) in enumerate(mods):
            r, c = idx // 2, idx % 2
            bx_m, by_m = sh.ix + 6 + c * (cw + gap), sh.iy + 32 + r * (ch + gap)
            inner = sh.panel_box(bx_m, by_m, cw, ch, mt, ms)
            _draw_exploded_iso(sh, inner, grps, view_dir=vd, vis_lw=0.48, balloon_r=4.2)

        by = sh.iy + 402
        trows = [
            ["1–4", "MOD-1", "Waist Spine, 6S1P & Hub", "Datum A → LW-111 Ø54", "XT30 · GH-4P · GH-6P", "4×M2.5 · 0.45", "Loctite 222", "ICT TP · BLE 6.0"],
            ["5–8", "MOD-2", "Hip QDD Pod (6:1+RB3510)", "PCD Ø58/35 + 2×Ø3 m6", "MF-3P · GH-6P SPI", "6×M3 · 1.50", "243 + Brg 609", "Backdrive <0.25"],
            ["9–12", "MOD-3", "Thigh Arm & 360° Cuff", "Ø6 Abd. Hinge (±12°)", "W4 Dorsal P-Clip", "1×M4 · 3.00", "G10 + 243 Metal", "Pull ≥ 400 N"],
            ["13–16", "MOD-4", "PC/ABS Shell & EOL QC", "4× M3 Brass @ 230°C", "USB-C PD65W", "4×M3 · 0.80", "NO LOCTITE!", "≤ 2.0 kg · Hi-Pot"],
        ]
        sh.draw_table(sh.ix + 6, by, [30, 38, 102, 86, 86, 62, 74, 114], "SHOP-FLOOR MODULAR ROUTING, MATING, SENSOR COMM, LOCTITE & QC (DFA: 3 HEX KEYS)", ["BAL", "MOD", "SUB-ASSEMBLY", "MATING", "COMM", "TORQUE", "LOCTITE", "EOL QC"], trows, row_h=17.5, fs=4.6)
        sh.draw_title_block(sh.ix + sh.iw - 214.0, by + 26.0, 202.0, 68.0)
        sh.save(GW1_DWG_DIR / "GW1_Factory_Modular_Assembly.png", GW1_DWG_DIR / "GW1_Factory_Modular_Assembly.svg", ASSETS_DIR / "gaitlite_modular_assembly_diagrams.png")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Real OpenCASCADE B-Rep JIS B 0001 Fabrication & Assembly Drawing Generator")
    ap.add_argument("--preset", choices=["exo12dof", "gaitlite", "all"], default="all")
    ap.add_argument("--sheets", default="", help="Comma-separated filter (e.g. exo_legs,gw1_legs)")
    args = ap.parse_args(argv)
    if _MISSING_DEP is not None:
        print(f"ERROR: Optional CAD dependency missing ({_MISSING_DEP}). Run with: uv run --with build123d --with shapely --with matplotlib --with pillow python {pathlib.Path(__file__).name}", file=sys.stderr)
        return 2
    filt = {x.strip() for x in args.sheets.split(",") if x.strip()} or None
    t_start = time.time()
    if args.preset in ("exo12dof", "all"):
        build_all_exo(filt)
    if args.preset in ("gaitlite", "all"):
        build_all_gaitlite(filt)
    print(f"DONE in {time.time() - t_start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
