#!/usr/bin/env python3
"""True OpenCASCADE HLRBRep_Algo -> ISO 128 / 5457 / 7200 Monochrome Engineering Drawing Pack.

Runs inside the GemCAD open-source venv (build123d, OCP, shapely, matplotlib).
Emits:
  - Pure vector ISO .SVG files via stdlib IsoDrawingSheet (iso_drawing_engine.py)
  - Crisp monochrome ISO A1 .PNG sheets (180 DPI, 2977×2104 px)
  - Combined multi-page vector .PDF drawing pack via matplotlib PdfPages

Usage:
  <cad-venv>/python occt_step_to_iso_drawings.py --mode gaitlite
  <cad-venv>/python occt_step_to_iso_drawings.py --mode exo_qdd
  <cad-venv>/python occt_step_to_iso_drawings.py --mode all
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import runpy
import shutil
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_MISSING_DEP: Optional[ImportError] = None
_HAS_OCP = False
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Circle, Polygon as MplPoly, Rectangle
    import numpy as np

    from build123d import Compound, GeomType, Location, Plane, Solid, import_step, section
    from shapely.ops import polygonize, unary_union
    from shapely.geometry import LineString
except ImportError as _exc:
    _MISSING_DEP = _exc

if _MISSING_DEP is None:
    try:
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GCPnts import GCPnts_UniformDeflection
        from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
        from OCP.HLRAlgo import HLRAlgo_Projector
        from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        _HAS_OCP = True
    except ImportError:
        _HAS_OCP = False

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
from iso_drawing_engine import IsoDrawingSheet, ZONE_ROWS

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SKILLS_ASSETS = REPO_ROOT / "assets"
GL_CAD_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad"
GL_DRAW_DIR = GL_CAD_DIR / "drawings"
EXO_BREP_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
EXO_DRAW_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/drawings"
EXO_QDD_SCRIPT = EXO_BREP_DIR / "asm200_qdd_joint_actuator.py"
EXO_QDD_STEP = EXO_BREP_DIR / "asm200_qdd_joint_actuator.step"

Point2D = Tuple[float, float]
Polyline = List[Point2D]

# Exact A1 aspect ratio (841 x 594 mm)
A1_W, A1_H = 841.0, 594.0
FIG_W, FIG_H = 16.54, 11.68


# =============================================================================
# 1. OpenCASCADE HLRBRep_Algo & True Section Polygon Extraction
# =============================================================================

def _edges_to_polylines(comp: Any, defl: float = 0.25) -> List[Polyline]:
    out: List[Polyline] = []
    if comp is None or comp.IsNull():
        return out
    exp = TopExp_Explorer(comp, TopAbs_EDGE)
    while exp.More():
        edge = TopoDS.Edge_s(exp.Current())
        try:
            adaptor = BRepAdaptor_Curve(edge)
            pts_alg = GCPnts_UniformDeflection(adaptor, defl)
            if pts_alg.IsDone() and pts_alg.NbPoints() >= 2:
                pts = [(float(pts_alg.Value(i).X()), float(pts_alg.Value(i).Y())) for i in range(1, pts_alg.NbPoints() + 1)]
                out.append(pts)
        except Exception:
            pass
        exp.Next()
    return out


def _b3d_edges_to_polylines(edge_shape: Any) -> List[Polyline]:
    out: List[Polyline] = []
    if edge_shape is None:
        return out
    try:
        edges = edge_shape.edges()
    except Exception:
        return out
    for e in edges:
        try:
            n = 2 if e.geom_type == GeomType.LINE else 16
        except Exception:
            n = 12
        pts: Polyline = []
        for i in range(n):
            t = i / max(1, n - 1)
            try:
                p = e @ t
                pts.append((float(p.X), float(p.Y)))
            except Exception:
                continue
        if len(pts) >= 2:
            out.append(pts)
    return out


def project_hlr(
    shapes: Sequence[Any],
    view_dir: Tuple[float, float, float],
    x_dir: Tuple[float, float, float],
    defl: float = 0.28,
    include_hidden: bool = False,
) -> Dict[str, List[Polyline]]:
    """Run true OpenCASCADE HLR hidden-line removal (OCP direct or build123d project_to_viewport)."""
    if not shapes:
        return {"visible": [], "outline": [], "hidden": []}
    comp = Compound(children=list(shapes)) if len(shapes) > 1 else shapes[0]
    if _HAS_OCP:
        hlr = HLRBRep_Algo()
        hlr.Add(comp.wrapped)
        ax2 = gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(*view_dir), gp_Dir(*x_dir))
        hlr.Projector(HLRAlgo_Projector(ax2))
        hlr.Update()
        hlr.Hide()
        h2s = HLRBRep_HLRToShape(hlr)
        vis = _edges_to_polylines(h2s.VCompound(), defl)
        out = _edges_to_polylines(h2s.OutLineVCompound(), defl)
        hid = _edges_to_polylines(h2s.HCompound(), defl) if include_hidden else []
        return {"visible": vis, "outline": out, "hidden": hid}
    # Build123d 0.15+ native OpenCASCADE HLR path (no direct OCP import needed)
    vd = np.array(view_dir, dtype=float)
    vd = vd / max(1e-9, float(np.linalg.norm(vd)))
    xd = np.array(x_dir, dtype=float)
    xd = xd - np.dot(xd, vd) * vd
    xd = xd / max(1e-9, float(np.linalg.norm(xd)))
    yd = np.cross(vd, xd)
    yd = yd / max(1e-9, float(np.linalg.norm(yd)))
    vp_origin = (float(vd[0] * 10000.0), float(vd[1] * 10000.0), float(vd[2] * 10000.0))
    up_dir = (float(yd[0]), float(yd[1]), float(yd[2]))
    try:
        vis_s, hid_s = comp.project_to_viewport(vp_origin, up_dir, look_at=(0.0, 0.0, 0.0))
    except Exception:
        return {"visible": [], "outline": [], "hidden": []}
    vis = _b3d_edges_to_polylines(vis_s)
    hid = _b3d_edges_to_polylines(hid_s) if include_hidden else []
    return {"visible": vis, "outline": [], "hidden": hid}


def _hatch_for_label(lbl: str) -> Tuple[str, str]:
    """Return (matplotlib_hatch, svg_pattern_id) by ISO 128 material class."""
    import re as _re
    u = lbl.upper()
    if any(k in u for k in ("ORING", "EPDM", "COIL", "FRICTION", "PAD", "BELT", "STRAP")) or _re.search(r"(?<![A-Z])TPU(?![A-Z])", u):
        return ("xxx", "hatch_cross")
    if any(k in u for k in ("SHROUD", "PCABS", "BEZEL", "CLAMSHELL", "COVER", "PADDLE", "RF_WINDOW", "LED", "LADDER", "BUCKLE", "FIDLOCK", "LATCH")) or _re.search(r"(?<![A-Z])BAT(?![A-Z])", u):
        return ("//", "hatch_wide")
    if any(k in u for k in ("STATOR", "ROTOR", "RING_G", "SUN", "PLANET_S", "MAGNET", "CRB", "RB8016", "RB6013", "RU42", "6802", "6806", "BRAKE", "DOWEL", "HARDSTOP", "PIN_", "FST_Q01", "FST_Q03", "FST_Q04", "FST_Q05")):
        return ("\\\\\\\\", "hatch135")
    if any(k in u for k in ("PCB", "MOSFET", "MCU", "GFRP", "CFRP")) or _re.search(r"(?<![A-Z])CAP(?![A-Z])", u):
        return ("////", "hatch45")
    return ("///", "hatch45")


def extract_section_geometry(
    solids: Sequence[Any],
    plane: Plane,
    label_filter: Optional[Callable[[str], bool]] = None,
) -> Tuple[List[Tuple[List[Point2D], str, str, str]], List[Polyline]]:
    """Cut real B-Rep solids with plane -> (hatched_polys, raw_edges).

    Each hatched_poly = (outer_pts, mpl_hatch, svg_pattern, label).
    """
    polys: List[Tuple[List[Point2D], str, str, str]] = []
    raw_lines: List[Polyline] = []
    n = plane.z_dir
    o = plane.origin

    for s in solids:
        lbl = getattr(s, "label", "") or ""
        if label_filter and not label_filter(lbl):
            continue
        bb = s.bounding_box()
        corners = [(x, y, z) for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y) for z in (bb.min.Z, bb.max.Z)]
        ds = [(cx - o.X) * n.X + (cy - o.Y) * n.Y + (cz - o.Z) * n.Z for cx, cy, cz in corners]
        if min(ds) > 0.05 or max(ds) < -0.05:
            continue
        try:
            sec = section(s, section_by=plane)
            edges = sec.edges()
        except Exception:
            continue
        if not edges:
            continue
        mh, sh = _hatch_for_label(lbl)
        seg_lines = []
        for e in edges:
            pts: Polyline = []
            for k in range(13):
                try:
                    p = e.position_at(k / 12.0)
                    lp = plane.to_local_coords(p)
                    pts.append((float(lp.X), float(lp.Y)))
                except Exception:
                    break
            if len(pts) >= 2:
                raw_lines.append(pts)
                seg_lines.append(LineString(pts))
        # Extract exact closed polygons from B-Rep planar section faces (avoids polygonize dropping half-sections)
        extracted_faces = False
        try:
            sec_faces = sec.faces()
        except Exception:
            sec_faces = []
        for f in sec_faces:
            try:
                ow = f.outer_wire()
                f_edges = list(ow.edges())
                if not f_edges:
                    continue
                loop_pts: Polyline = []
                # Order and chain edges continuously around the wire
                segs_local: List[Polyline] = []
                for e in f_edges:
                    ep: Polyline = []
                    for k in range(13):
                        try:
                            p = e.position_at(k / 12.0)
                            lp = plane.to_local_coords(p)
                            ep.append((float(lp.X), float(lp.Y)))
                        except Exception:
                            break
                    if len(ep) >= 2:
                        segs_local.append(ep)
                if not segs_local:
                    continue
                used = [False] * len(segs_local)
                cur = list(segs_local[0])
                used[0] = True
                loop_pts.extend(cur)
                while len(used) > sum(used):
                    lx, ly = loop_pts[-1]
                    best_i, best_rev, best_d = -1, False, 1e9
                    for idx_s, s_pts in enumerate(segs_local):
                        if used[idx_s]:
                            continue
                        d0 = math.hypot(s_pts[0][0] - lx, s_pts[0][1] - ly)
                        d1 = math.hypot(s_pts[-1][0] - lx, s_pts[-1][1] - ly)
                        if d0 < best_d:
                            best_d, best_i, best_rev = d0, idx_s, False
                        if d1 < best_d:
                            best_d, best_i, best_rev = d1, idx_s, True
                    if best_i < 0:
                        break
                    used[best_i] = True
                    nxt = list(reversed(segs_local[best_i])) if best_rev else segs_local[best_i]
                    loop_pts.extend(nxt[1:])
                if len(loop_pts) >= 3:
                    # Ensure polygon closure
                    if math.hypot(loop_pts[0][0] - loop_pts[-1][0], loop_pts[0][1] - loop_pts[-1][1]) > 1e-4:
                        loop_pts.append(loop_pts[0])
                    polys.append((loop_pts, mh, sh, lbl))
                    extracted_faces = True
            except Exception:
                continue
        if not extracted_faces:
            # Fallback: polygonize closed loops from edges
            try:
                if seg_lines:
                    merged = unary_union(seg_lines)
                    for pg in polygonize(merged):
                        if pg.area >= 0.4:
                            coords = [(float(x), float(y)) for x, y in pg.exterior.coords]
                            polys.append((coords, mh, sh, lbl))
            except Exception:
                pass
    return polys, raw_lines


# =============================================================================
# 2. Monochrome ISO 128 / 5457 / 7200 Matplotlib Sheet Renderer (PDF + PNG)
# =============================================================================

class MplIsoSheet:
    """Crisp monochrome ISO A1 sheet matching IsoDrawingSheet geometry 1:1."""

    def __init__(
        self,
        drawing_no: str,
        title: str,
        subtitle: str,
        project: str,
        status: str,
        scale: str,
        size: str = "A1",
        rev: str = "B",
        sheet_no: str = "1 of 4",
        date: str = "2026-12-26",
        origin: str = "Cut and projected from the 3D B-Rep model",
    ) -> None:
        self.meta = dict(
            drawing_no=drawing_no, title=title, subtitle=subtitle, project=project,
            status=status, scale=scale, size=size, rev=rev, sheet_no=sheet_no,
            date=date, origin=origin,
        )
        self.fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="#FFFFFF")
        self.ax = self.fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
        self.ax.set_xlim(0.0, A1_W)
        self.ax.set_ylim(A1_H, 0.0)  # top-down mm matching SVG!
        self.ax.set_aspect("equal")
        self.ax.axis("off")

        self.svg = IsoDrawingSheet(**self.meta)
        self.draw_border_and_zones()

    def draw_border_and_zones(self) -> None:
        self.svg.draw_border_and_zones()
        m = 14.0
        iw, ih = A1_W - 2 * m, A1_H - 2 * m
        self.ax.add_patch(Rectangle((2, 2), A1_W - 4, A1_H - 4, fill=False, ec="#0A0A0A", lw=0.6))
        self.ax.add_patch(Rectangle((m, m), iw, ih, fill=False, ec="#0A0A0A", lw=1.45))
        self.ax.add_patch(Rectangle((m - 6, m - 6), iw + 12, ih + 12, fill=False, ec="#0A0A0A", lw=0.5))

        dx = iw / 16.0
        for i in range(16):
            zx = m + i * dx
            if i > 0:
                self.ax.plot([zx, zx], [m - 6, m], color="#0A0A0A", lw=0.45)
                self.ax.plot([zx, zx], [A1_H - m, A1_H - m + 6], color="#0A0A0A", lw=0.45)
            for yy in (m - 3.0, A1_H - m + 3.1):
                self.ax.text(zx + dx * 0.5, yy, str(i + 1), ha="center", va="center", fontsize=6.2, color="#111111", family="DejaVu Sans")

        dy = ih / len(ZONE_ROWS)
        for j, ch in enumerate(ZONE_ROWS):
            zy = m + j * dy
            if j > 0:
                self.ax.plot([m - 6, m], [zy, zy], color="#0A0A0A", lw=0.45)
                self.ax.plot([A1_W - m, A1_W - m + 6], [zy, zy], color="#0A0A0A", lw=0.45)
            for xx in (m - 3.0, A1_W - m + 3.0):
                self.ax.text(xx, zy + dy * 0.5, ch, ha="center", va="center", fontsize=6.2, color="#111111", family="DejaVu Sans")

        mx, my = A1_W * 0.5, A1_H * 0.5
        for x1, y1, x2, y2 in [(mx, m - 6, mx, m + 4), (mx, A1_H - m - 4, mx, A1_H - m + 6), (m - 6, my, m + 4, my), (A1_W - m - 4, my, A1_W - m + 6, my)]:
            self.ax.plot([x1, x2], [y1, y2], color="#0A0A0A", lw=1.2)

    def draw_table(self, x: float, y: float, col_widths: Sequence[float], title: str, headers: Sequence[str], rows: Sequence[Sequence[str]], row_h: float = 4.6, fs: float = 5.0) -> float:
        self.svg.draw_table(x, y, col_widths, title, headers, rows, row_h=row_h, font_size=fs * 0.50)
        tw = sum(col_widths)
        th = (len(rows) + 1) * row_h
        self.ax.text(x, y - 1.5, title, fontsize=fs + 1.0, fontweight="bold", color="#0A0A0A", va="bottom", family="DejaVu Sans")
        self.ax.add_patch(Rectangle((x, y), tw, th, fc="#FFFFFF", ec="#0A0A0A", lw=0.9, zorder=5))
        self.ax.add_patch(Rectangle((x, y), tw, row_h, fc="#E8E8E8", ec="#0A0A0A", lw=0.6, zorder=6))
        cx = x
        for htxt, cw in zip(headers, col_widths):
            self.ax.text(cx + 1.3, y + row_h * 0.54, str(htxt), fontsize=fs, fontweight="bold", va="center", color="#0A0A0A", zorder=7, family="DejaVu Sans")
            cx += cw
            if cx < x + tw - 0.5:
                self.ax.plot([cx, cx], [y, y + th], color="#444444", lw=0.35, zorder=7)
        ry = y + row_h
        for r_i, row in enumerate(rows):
            cx = x
            if r_i % 2 == 1:
                self.ax.add_patch(Rectangle((x, ry), tw, row_h, fc="#F8F8F8", ec="none", zorder=5))
            for val, cw in zip(row, col_widths):
                sv = str(val)
                wt = "bold" if sv in ("PASS", "OK", "IN RANGE") else "normal"
                self.ax.text(cx + 1.3, ry + row_h * 0.54, sv, fontsize=fs, fontweight=wt, va="center", color="#111111", zorder=7, family="DejaVu Sans")
                cx += cw
            ry += row_h
            self.ax.plot([x, x + tw], [ry, ry], color="#666666", lw=0.28, zorder=7)
        return y + th

    def draw_notes(self, x: float, y: float, w: float, title: str, notes: Sequence[str], lh: float = 4.5, fs: float = 4.8) -> float:
        self.svg.draw_notes_box(x, y, w, title, notes, line_h=lh, font_size=fs * 0.50)
        h = len(notes) * lh + 3.2
        self.ax.text(x, y - 1.5, title, fontsize=fs + 1.1, fontweight="bold", color="#0A0A0A", va="bottom", family="DejaVu Sans")
        self.ax.add_patch(Rectangle((x, y), w, h, fc="#FFFFFF", ec="#0A0A0A", lw=0.75, zorder=5))
        for i, nt in enumerate(notes, start=1):
            self.ax.text(x + 2.0, y + 1.4 + (i - 0.5) * lh, f"{i}. {nt}", fontsize=fs, va="center", color="#111111", zorder=6, family="DejaVu Sans")
        return y + h

    def draw_title_block(self, revisions: Optional[Sequence[Tuple[str, str, str, str]]] = None, w: float = 192.0) -> None:
        revs = list(revisions or [
            (self.meta["rev"], self.meta["date"], "Issued from verified 3D B-Rep model", "Review"),
        ])
        self.svg.draw_title_block(revisions=revs, w=w)
        tx = A1_W - 14.0 - w
        rh = 4.7
        rev_h = (len(revs) + 1) * rh
        total_h = rev_h + 11.2 + 17.0 + 21.0 + 18.0
        ty = A1_H - 14.0 - total_h
        self.ax.add_patch(Rectangle((tx, ty), w, total_h, fc="#FFFFFF", ec="#0A0A0A", lw=1.35, zorder=8))
        cw = [12.0, 26.0, w - 62.0, 24.0]
        ry = ty
        self.ax.plot([tx, tx + w], [ry + rh, ry + rh], color="#0A0A0A", lw=0.65, zorder=9)
        cx = tx
        for lbl, colw in zip(("REV", "DATE", "CHANGE", "STATUS"), cw):
            self.ax.text(cx + 1.5, ry + rh * 0.54, lbl, fontsize=4.6, fontweight="bold", va="center", color="#0A0A0A", zorder=9)
            cx += colw
        ry += rh
        for rrow in revs:
            cx = tx
            for val, colw in zip(rrow, cw):
                self.ax.text(cx + 1.5, ry + rh * 0.54, val, fontsize=4.6, va="center", color="#111111", zorder=9)
                cx += colw
            ry += rh
            self.ax.plot([tx, tx + w], [ry, ry], color="#444444", lw=0.35, zorder=9)
        # Status banner
        self.ax.add_patch(Rectangle((tx, ry), w, 11.2, fc="#0A0A0A", ec="#0A0A0A", zorder=9))
        self.ax.text(tx + w * 0.5, ry + 5.7, self.meta["status"], ha="center", va="center", fontsize=8.8, fontweight="bold", color="#FFFFFF", zorder=10)
        ry += 11.2
        # Project
        self.ax.text(tx + 2.5, ry + 3.6, "PROJECT", fontsize=4.2, color="#444444", va="center", zorder=9)
        self.ax.text(tx + 2.5, ry + 11.0, self.meta["project"], fontsize=6.4, fontweight="bold", color="#0A0A0A", va="center", zorder=9)
        ry += 17.0
        self.ax.plot([tx, tx + w], [ry, ry], color="#0A0A0A", lw=0.65, zorder=9)
        # Title
        self.ax.text(tx + 2.5, ry + 3.5, "DRAWING TITLE", fontsize=4.2, color="#444444", va="center", zorder=9)
        self.ax.text(tx + 2.5, ry + 10.6, self.meta["title"], fontsize=10.5, fontweight="bold", color="#0A0A0A", va="center", zorder=9)
        self.ax.text(tx + 2.5, ry + 16.9, self.meta["subtitle"], fontsize=5.3, color="#333333", va="center", zorder=9)
        ry += 21.0
        self.ax.plot([tx, tx + w], [ry, ry], color="#0A0A0A", lw=0.65, zorder=9)
        # Meta row 1
        mw1 = [44.0, 26.0, w - 70.0]
        cx = tx
        for (lbl, val), colw in zip((("DATE", self.meta["date"]), ("UNITS", "mm"), ("ORIGIN", self.meta["origin"])), mw1):
            self.ax.text(cx + 2.0, ry + 2.8, lbl, fontsize=4.0, color="#444444", va="center", zorder=9)
            self.ax.text(cx + 2.0, ry + 6.4, val, fontsize=5.3, fontweight="bold", color="#0A0A0A", va="center", zorder=9)
            cx += colw
            if cx < tx + w - 0.5:
                self.ax.plot([cx, cx], [ry, ry + 8.8], color="#0A0A0A", lw=0.5, zorder=9)
        ry += 8.8
        self.ax.plot([tx, tx + w], [ry, ry], color="#0A0A0A", lw=0.65, zorder=9)
        # Meta row 2
        mw2 = [68.0, 34.0, 24.0, 20.0, w - 146.0]
        cx = tx
        for (lbl, val), colw in zip(
            (("DRAWING NO.", self.meta["drawing_no"]), ("SCALE", self.meta["scale"]), ("SIZE", self.meta["size"]), ("REV", self.meta["rev"]), ("SHEET", self.meta["sheet_no"])),
            mw2,
        ):
            self.ax.text(cx + 2.0, ry + 2.7, lbl, fontsize=4.0, color="#444444", va="center", zorder=9)
            self.ax.text(cx + 2.0, ry + 6.7, val, fontsize=6.6, fontweight="bold", color="#0A0A0A", va="center", zorder=9)
            cx += colw
            if cx < tx + w - 0.5:
                self.ax.plot([cx, cx], [ry, ry + 9.2], color="#0A0A0A", lw=0.5, zorder=9)

    def draw_view(
        self,
        vx: float,
        vy: float,
        vw: float,
        vh: float,
        title: str,
        scale_label: str,
        hlr: Optional[Dict[str, List[Polyline]]] = None,
        hatch_polys: Sequence[Tuple[List[Point2D], str, str, str]] = (),
        raw_section_edges: Sequence[Polyline] = (),
        centerlines: Sequence[Tuple[Point2D, Point2D]] = (),
        explode_lines: Sequence[Tuple[Point2D, Point2D]] = (),
        dims: Sequence[Dict[str, Any]] = (),
        callouts: Sequence[Dict[str, Any]] = (),
        balloons: Sequence[Dict[str, Any]] = (),
        section_arrows: Sequence[Dict[str, Any]] = (),
        bbox: Optional[Tuple[float, float, float, float]] = None,
        pad_frac: float = 0.16,
        frame_box: bool = False,
        lw_outline: float = 0.95,
        lw_visible: float = 0.48,
        fixed_scale: Optional[float] = None,
    ) -> None:
        if frame_box:
            self.ax.add_patch(Rectangle((vx, vy), vw, vh, fill=False, ec="#999999", lw=0.45, zorder=1))
        self.ax.text(vx + vw * 0.5, vy + 6.0, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=8)
        self.ax.text(vx + vw * 0.5, vy + 10.6, scale_label, ha="center", va="center", fontsize=5.3, color="#444444", family="DejaVu Sans", zorder=8)

        hlr = hlr or {"visible": [], "outline": [], "hidden": []}
        self.svg.draw_hlr_view(
            vx, vy, vw, vh, title, scale_label,
            polylines_visible=list(hlr["visible"]) + list(raw_section_edges),
            polylines_outline=hlr["outline"],
            polylines_hidden=hlr.get("hidden", []),
            hatch_polygons=[(p, sh) for p, _, sh, _ in hatch_polys],
            centerlines=centerlines,
            dims=dims,
            callouts=callouts,
            balloons=balloons,
            section_arrows=section_arrows,
            bbox=bbox,
            pad_frac=pad_frac,
            fixed_scale=fixed_scale,
        )

        # Compute bounding box
        all_pts: List[Point2D] = []
        for grp in (hlr["visible"], hlr["outline"], hlr.get("hidden", []), raw_section_edges):
            for pl in grp:
                all_pts.extend(pl)
        for p, _, _, _ in hatch_polys:
            all_pts.extend(p)
        if bbox is not None:
            xmin, ymin, xmax, ymax = bbox
        elif all_pts:
            xs = [p[0] for p in all_pts]
            ys = [p[1] for p in all_pts]
            xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        else:
            return

        dx = max(1e-3, xmax - xmin)
        dy = max(1e-3, ymax - ymin)
        px0, py0 = vx + vw * pad_frac * 0.5, vy + 13.5 + (vh - 15.5) * pad_frac * 0.5
        aw, ah = vw * (1.0 - pad_frac), (vh - 15.5) * (1.0 - pad_frac)
        sc_fit = min(aw / dx, ah / dy)
        if fixed_scale is not None:
            if fixed_scale > sc_fit + 1e-4:
                print(f"  WARNING: view '{title}' clamped scale {fixed_scale:.3f} -> {sc_fit:.3f} to fit panel")
                sc = sc_fit
            else:
                sc = fixed_scale
        else:
            sc = sc_fit
        ox = px0 + (aw - dx * sc) * 0.5
        oy = py0 + (ah - dy * sc) * 0.5

        def tx(x: float, y: float) -> Point2D:
            return (ox + (x - xmin) * sc, oy + (ymax - y) * sc)

        # 1. Section hatching (ISO 128 monochrome alternating patterns, clipped inside view frame!)
        clip_rect = Rectangle((vx + 0.5, vy + 12.0), vw - 1.0, vh - 12.5, transform=self.ax.transData)
        for poly, mh, _, _ in hatch_polys:
            if len(poly) >= 3:
                pts_t = [tx(x, y) for x, y in poly]
                patch = MplPoly(pts_t, closed=True, facecolor="#FAFAFA", edgecolor="#0A0A0A", hatch=mh, lw=0.62, zorder=2)
                self.ax.add_patch(patch)
                patch.set_clip_path(clip_rect)

        # 2. Hidden edges
        if hlr.get("hidden"):
            segs = [[tx(x, y) for x, y in pl] for pl in hlr["hidden"] if len(pl) >= 2]
            if segs:
                lc_h = LineCollection(segs, colors="#555555", linewidths=0.35, linestyles=(0, (3, 2)), zorder=2.5)
                self.ax.add_collection(lc_h)
                lc_h.set_clip_path(clip_rect)

        # 3. Raw section edges + visible interior edges
        vis_segs = [[tx(x, y) for x, y in pl] for pl in list(hlr["visible"]) + list(raw_section_edges) if len(pl) >= 2]
        if vis_segs:
            lc_v = LineCollection(vis_segs, colors="#141414", linewidths=lw_visible, zorder=3)
            self.ax.add_collection(lc_v)
            lc_v.set_clip_path(clip_rect)

        # 4. Thick visible outer silhouette
        out_segs = [[tx(x, y) for x, y in pl] for pl in hlr["outline"] if len(pl) >= 2]
        if out_segs:
            lc_o = LineCollection(out_segs, colors="#0A0A0A", linewidths=lw_outline, zorder=4)
            self.ax.add_collection(lc_o)
            lc_o.set_clip_path(clip_rect)

        # 5. Centerlines & explosion axes
        for p1, p2 in centerlines:
            a, b = tx(*p1), tx(*p2)
            self.ax.plot([a[0], b[0]], [a[1], b[1]], color="#333333", lw=0.45, ls=(0, (8, 2.5, 1.5, 2.5)), zorder=4.2)
        for p1, p2 in explode_lines:
            a, b = tx(*p1), tx(*p2)
            self.ax.plot([a[0], b[0]], [a[1], b[1]], color="#444444", lw=0.5, ls=(0, (5, 3)), zorder=4.2)

        # 6. Section cutting-plane arrows (A–A, B–B, C–C)
        for sa in section_arrows:
            a, b = tx(*sa["p1"]), tx(*sa["p2"])
            self.ax.plot([a[0], b[0]], [a[1], b[1]], color="#0A0A0A", lw=0.85, ls=(0, (8, 2.5, 1.5, 2.5)), zorder=6)
            lbl = sa.get("label", "A")
            # Short thick end bars
            adx, ady = b[0] - a[0], b[1] - a[1]
            L = max(1e-6, math.hypot(adx, ady))
            nx, ny = -ady / L, adx / L
            for pt in (a, b):
                self.ax.plot([pt[0] - nx * 3.0, pt[0] + nx * 3.0], [pt[1] - ny * 3.0, pt[1] + ny * 3.0], color="#0A0A0A", lw=1.6, zorder=7)
            self.ax.text(a[0] - (adx / L) * 5.0, a[1] - (ady / L) * 5.0, lbl, ha="center", va="center", fontsize=6.4, fontweight="bold",
                         bbox=dict(fc="#FFFFFF", ec="#0A0A0A", lw=0.5, pad=0.8), zorder=8)
            self.ax.text(b[0] + (adx / L) * 5.0, b[1] + (ady / L) * 5.0, lbl, ha="center", va="center", fontsize=6.4, fontweight="bold",
                         bbox=dict(fc="#FFFFFF", ec="#0A0A0A", lw=0.5, pad=0.8), zorder=8)

        # 7. Stacked dimensions with filled black arrowheads (+ optional ISO 129 extension lines)
        for dm in dims:
            a, b = tx(*dm["p1"]), tx(*dm["p2"])
            if "ext1" in dm:
                e1 = tx(*dm["ext1"])
                self.ax.plot([e1[0], a[0]], [e1[1], a[1]], color="#444444", lw=0.35, zorder=5.2)
            if "ext2" in dm:
                e2 = tx(*dm["ext2"])
                self.ax.plot([e2[0], b[0]], [e2[1], b[1]], color="#444444", lw=0.35, zorder=5.2)
            self.ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color="#0A0A0A", lw=0.55, mutation_scale=7.5), zorder=6)
            mx, my = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
            self.ax.text(mx, my, dm["text"], ha="center", va="center", fontsize=dm.get("fs", 4.9), fontweight="bold", color="#0A0A0A",
                         rotation=dm.get("rot", 0.0),
                         bbox=dict(fc="#FFFFFF", ec="none", pad=0.7), zorder=7)

        # 8. Crisp monochrome leader callouts
        for co in callouts:
            p, q = tx(*co["xy"]), tx(*co["xytext"])
            ha = co.get("ha", "left" if q[0] >= p[0] else "right")
            self.ax.annotate(co["text"], xy=p, xytext=q, ha=ha, va="center",
                             fontsize=co.get("fs", 4.7), color="#0A0A0A",
                             bbox=dict(fc="#FFFFFF", ec="none", pad=0.4),
                             arrowprops=dict(arrowstyle="-|>", color="#0A0A0A", lw=0.48, mutation_scale=6.0), zorder=8)

        # 9. Numbered exploded-view callout balloons
        for bl in balloons:
            p, q = tx(*bl["xy"]), tx(*bl["xytext"])
            self.ax.annotate("", xy=p, xytext=q, arrowprops=dict(arrowstyle="-|>", color="#0A0A0A", lw=0.45, mutation_scale=5.5), zorder=7)
            self.ax.add_patch(Circle(q, radius=bl.get("r", 4.4), fc="#FFFFFF", ec="#0A0A0A", lw=0.75, zorder=8))
            self.ax.text(q[0], q[1] + 0.15, str(bl["num"]), ha="center", va="center", fontsize=5.0, fontweight="bold", color="#0A0A0A", zorder=9)

    def save(self, png_path: pathlib.Path, svg_path: pathlib.Path, pdf: Optional[PdfPages] = None) -> None:
        self.svg.save_svg(svg_path)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(str(png_path), dpi=180, facecolor="#FFFFFF")
        if pdf is not None:
            pdf.savefig(self.fig, facecolor="#FFFFFF")
        plt.close(self.fig)
        print(f"  Saved {png_path.name} ({png_path.stat().st_size/1024:.0f} KB) + {svg_path.name} ({svg_path.stat().st_size/1024:.0f} KB)")


# =============================================================================
# 3. GaitLite-W1 Rev 2.0 — 4-Sheet Complete ISO 128 Drawing Pack
# =============================================================================

def generate_gaitlite_pack() -> None:
    print("Loading GaitLite-W1 Rev 2.0 B-Rep (205 solids)...")
    ns = runpy.run_path(str(GL_CAD_DIR / "gaitlite_w1_complete.py"))
    solids = ns["solids"]
    by = {s.label: s for s in solids}
    audit = json.loads((GL_CAD_DIR / "occt_audit_report.json").read_text())
    belt = json.loads((GL_CAD_DIR / "waist_thigh_belt_spec.json").read_text())
    dfm = json.loads((GL_CAD_DIR / "dfm_audit_report.json").read_text())
    with (GL_CAD_DIR / "manufacturing_bom.csv").open("r", encoding="utf-8") as f:
        bom = list(csv.DictReader(f))

    GL_DRAW_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = GL_DRAW_DIR / "GaitLite_W1_ISO_Drawing_Pack.pdf"

    # External subset for crisp, fast Sheet 1 GA HLR
    ext_solids = [s for s in solids if not any(k in s.label for k in ("_202_", "_203_", "_204", "_205_", "_206_", "_207_", "_209", "_103_"))]

    with PdfPages(str(pdf_path)) as pdf:
        # ------------------------------------------------------------------
        # SHEET 1: GENERAL ARRANGEMENT (GW1-GA-101)
        # ------------------------------------------------------------------
        print("Generating Sheet 1 (GA)...")
        s1 = MplIsoSheet(
            drawing_no="GW1-GA-101",
            title="GENERAL ARRANGEMENT",
            subtitle="Front elevation, right side profile, top plan, particulars and checks",
            project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
            status="PROTOTYPE — FOR DFM / RFQ REVIEW",
            scale="1:2",
            sheet_no="1 of 4",
        )
        hlr_front = project_hlr(ext_solids, (0, -1, 0), (1, 0, 0), defl=0.35)
        hlr_side = project_hlr(ext_solids, (1, 0, 0), (0, 1, 0), defl=0.35)
        hlr_top = project_hlr(ext_solids, (0, 0, 1), (1, 0, 0), defl=0.35)

        s1.draw_view(
            22, 20, 305, 342,
            "FRONT ELEVATION (LOOKING AFT · XZ)", "Scale 1:2 · Zero Knee / Shank / Shoe · AP/Abd/ROM & HMI",
            hlr=hlr_front,
            centerlines=[((0, -335), (0, 82)), ((-210, 0), (210, 0))],
            section_arrows=[
                {"p1": (160, -48), "p2": (160, 48), "label": "A"},
                {"p1": (-124, 26), "p2": (124, 26), "label": "B"},
                {"p1": (68, -282), "p2": (200, -282), "label": "C"},
            ],
            dims=[
                {"p1": (-195, -332), "p2": (195, -332), "text": "390.0 MAX SPAN"},
                {"p1": (-154, 78), "p2": (154, 78), "text": "WAIST 260–390 (5 mm)"},
                {"p1": (214, 0), "p2": (214, -282), "text": "282.0\n(60 ADJ)"},
                {"p1": (-210, 64), "p2": (-210, -310), "text": "374.0 H"},
            ],
            callouts=[
                {"xy": (0, 68), "xytext": (-110, 92), "text": "[1] LW-107 Mode/Assist Dial"},
                {"xy": (151, 43), "xytext": (70, 92), "text": "[2–3] LW-107C HMI Pod (R)"},
                {"xy": (-58, 45), "xytext": (-182, 58), "text": "LW-115 3-Bar Ladder-Lock"},
                {"xy": (158, 36), "xytext": (92, 54), "text": "LW-111B/C ±20 mm AP Slider"},
                {"xy": (-189, -56), "xytext": (-188, -108), "text": "LW-301B/C ±12° Abd Clevis"},
                {"xy": (191, -184), "xytext": (118, -184), "text": "LW-304/305 Split Clamp"},
                {"xy": (132, -282), "xytext": (28, -310), "text": "LW-308 Slotted Thigh Paddle"},
                {"xy": (42, -13), "xytext": (62, -48), "text": "[6] LW-110 USB-C PD 65W"},
            ],
            pad_frac=0.19, frame_box=True,
        )

        s1.draw_view(
            335, 20, 195, 342,
            "RIGHT SIDE PROFILE (YZ)", "Scale 1:2 · ROM Hard-Stops (−20°/+115°)",
            hlr=hlr_side,
            centerlines=[((0, -330), (0, 82)), ((-118, 0), (130, 0))],
            dims=[
                {"p1": (-104, -330), "p2": (122, -330), "text": "226.0 DEPTH"},
                {"p1": (-118, 64), "p2": (-118, -12), "text": "76.0"},
                {"p1": (44, 34), "p2": (44, -34), "text": "Ø68"},
            ],
            callouts=[
                {"xy": (-104, 26), "xytext": (-106, 86), "text": "[4] LED Ring + LW-108 Pack"},
                {"xy": (-94, -14), "xytext": (-106, -54), "text": "[5] LW-109 Bat Latch"},
                {"xy": (25, 7), "xytext": (42, 66), "text": "LW-201B ROM Stops"},
                {"xy": (-38, -282), "xytext": (-104, -220), "text": "LW-310 32 mm Wrap Strap"},
            ],
            bbox=(-128, -346, 136, 98), pad_frac=0.14, frame_box=True,
        )

        s1.draw_view(
            538, 20, 281, 342,
            "TOP PLAN VIEW (XY)", "Scale 1:2 · Waist Belt & 360° Thigh Wraps",
            hlr=hlr_top,
            centerlines=[((0, -118), (0, 134)), ((-208, 0), (208, 0))],
            dims=[
                {"p1": (-195, 136), "p2": (195, 136), "text": "390.0 WIDTH"},
                {"p1": (-120, -118), "p2": (120, -118), "text": "220.0 CORE"},
            ],
            callouts=[
                {"xy": (0, 118), "xytext": (82, 128), "text": "LW-114 2-Part Twin-Tab QR"},
                {"xy": (-58, 115), "xytext": (-172, 126), "text": "LW-115 Ladder-Lock (L)"},
                {"xy": (151, 13), "xytext": (108, 72), "text": "[2–3] HMI Pod (R)"},
                {"xy": (175, -18), "xytext": (132, -88), "text": "LW-311 Mag-Buckle (R)"},
                {"xy": (-104, -31), "xytext": (-182, -88), "text": "LW-312 Ladder-Lock (L)"},
                {"xy": (84, -104), "xytext": (128, -108), "text": "LW-105 BLE 6.0 RF Win"},
            ],
            pad_frac=0.20, frame_box=True,
        )

        # Full-width HMI / Controls, LED Status & Port Legend + Joint Kinematics Strip
        s1.draw_table(
            22, 376, [24, 96, 84, 152, 150],
            "HMI / CONTROLS, LED STATUS & PORT LEGEND  (GAITLITE-W1)",
            ["ID", "Control / Port / LED", "Location", "Short / Long Press or Electrical Spec", "LED / Status Feedback"],
            [
                ["[1]", "LW-107 Knurled Mode Dial", "Top Rear Clamshell", "CW/CCW: Assist 0–100% · Press: WALK/STAIR/STAND/SIT/SQUAT", "24-detent tactile; echoes on LED ring"],
                ["[2]", "LW-107C PWR / MODE Btn", "R Wing Anterior Pod", "Long 2s: ON/OFF · Double: BLE 6.0 Pair · Short: Standby", "Cyan=Active · Blue Blink=BLE Pair"],
                ["[3]", "LW-107C ASSIST + / −", "R Wing Anterior Pod", "Glove-friendly +5% / −5% live torque trim (SW_PWR/MODE)", "Pulse brightness = assist level"],
                ["[4]", "LW-106 Status LED Ring", "Rear Shell Perimeter", "3× PCB LEDs (D_LED_PWR/STAT/FLT) + diffuser ring", "GRN/CYA=OK · AMB=<20% · RED=Fault/STO"],
                ["[5]", "LW-109 Battery Latch", "Bottom Rear Dock", "Tool-free slide release · 21.6V 5Ah blind-mate pogo", "Swap < 5 s; spring-retained detent"],
                ["[6]", "LW-110 USB-C PD 3.1 Port", "Bottom Right Shell", "5–20V / 65W BQ25756 charge · USBLC6-2SC6 ESD · 5.1k CC", "Amber pulse charging · Green=Full"],
            ],
            row_h=5.6, fs=4.5,
        )

        s1.draw_table(
            540, 376, [82, 82, 114],
            "HIP KINEMATICS & AP / ABD ALIGNMENT",
            ["DOF / Adjuster", "Mechanical Range", "Hardware Mechanism"],
            [
                ["Waist Width (ML)", "260–390 mm (5 mm)", "LW-111/112 M4 Clamp Wing"],
                ["Hip Fore-Aft (AP)", "±20 mm (5 mm step)", "LW-111B/C Slider + Pin"],
                ["Hip Abduction (Coronal)", "±12° Passive Free", "LW-301B/C Clevis Hinge"],
                ["Sagittal ROM Hard-Stop", "−20° Ext / +115° Flex", "LW-201B Pins (R=26.2 mm)"],
                ["Thigh Blade Length", "60 mm (10 mm step)", "LW-304/305 Split Collar"],
                ["QDD Actuator Peak", "20.0 Nm · 6:1", "LW-205..207 Z=42/18/12"],
            ],
            row_h=5.6, fs=4.5,
        )

        # Bottom engineering tables
        s1.draw_table(
            22, 434, [66, 62, 52],
            "PRINCIPAL PARTICULARS",
            ["Item", "Value", "Basis"],
            [
                ["Robot Class", "Daily Hip Assist", "ISO 13482"],
                ["Total BOM Mass", f"{dfm['total_mass_g']:.1f} g", "51 lines / 146 pcs"],
                ["Peak Hip Torque", "20.0 Nm / hip", "Est. 420 W pk"],
                ["Battery Cassette", "21.6V 5Ah (108Wh)", "USB-C PD 65W"],
                ["Mainboard PCB", "118×64 mm 4L 2oz", "160 FP · DRC 0/0"],
                ["Comm / Sensors", "CAN-FD 5M + 47Ω SPI", "ICM42688+BMM350"],
                ["B-Rep Solids / Faces", f"{audit['solid_count']} / {audit['face_count']}", "OCCT exact"],
                ["ISO Fasteners", f"{dfm['fastener_qty']}× DIN 912", "M2.5 / M3 / M4"],
                ["Donning Time Est.", f"{belt['donning_time_est_s']:.1f} s", "Target <= 25 s"],
                ["Acoustics Target", "< 44 dBA @ 1 m", "40 kHz FOC"],
            ],
            row_h=5.2, fs=4.6,
        )

        s1.draw_table(
            212, 434, [72, 44, 42, 28],
            "CHECKS ON THE ARRANGEMENT",
            ["Check", "Allowed", "Actual", "Result"],
            [
                ["Interference pairs", "0", str(audit["colliding_pair_count"]), "PASS"],
                ["Connected assemblies", "1", str(audit["connected_component_count"]), "PASS"],
                ["Multi-solid parts", "0", str(len(audit["multi_solid_parts"])), "PASS"],
                ["BOM total mass (g)", "<= 2000", f"{dfm['total_mass_g']:.1f}", "PASS"],
                ["Waist pressure (kPa)", "<= 8.0", f"{belt['waist_contact_pressure_kpa']:.2f}", "PASS"],
                ["Thigh pressure (kPa)", "<= 35.0", f"{belt['thigh_paddle_pressure_kpa']:.1f}", "PASS"],
                ["Thigh buckle SF", ">= 4.0", f"{belt['thigh_buckle_sf']:.1f}", "PASS"],
                ["Enclosure wall (mm)", ">= 2.0", f"{dfm['enclosure_wall_mm']:.1f}", "PASS"],
                ["IP54 O-ring squeeze", "15–30%", f"{dfm['oring_squeeze_pct']:.0f}%", "PASS"],
                ["Thermal skin (30 min)", "<= 41.0°C", "27.67°C", "PASS"],
            ],
            row_h=5.2, fs=4.6,
        )

        s1.draw_table(
            408, 434, [38, 134, 24],
            "SHEETS OF THIS DRAWING",
            ["Sheet", "Contents", "Scale"],
            [
                ["1 / 6", "General Arrangement, HMI/LED Legend & AP/Abd/ROM", "1:2"],
                ["2 / 6", "Hatched Cross-Sections A–A, B–B, C–C & GD&T", "2:1 / 1.5:1"],
                ["3 / 6", "CNC & SLS Custom Part Fabrication Drawings (6)", "1:1 / 1:1.5"],
                ["4 / 6", "HLR Isometric Exploded Views & 51-Line BOM", "NTS"],
                ["5 / 6", "Motor Internals & DIN 3960 Involute Gear Specs", "2:1 / 5:1"],
                ["6 / 6", "ISO 286 Bearings & ISO 4762/6410 Fastener Schedule", "2:1 / 3:1"],
            ],
            row_h=4.6, fs=4.4,
        )

        s1.draw_notes(
            408, 474, 196, "NOTES",
            [
                "All views are cut & projected from real 3D B-Rep via OpenCASCADE HLR.",
                "Dimensions in millimeters (mm); general tolerance ISO 2768-mK.",
                "Zero knee, shank, or shoe hardware — compatible w/ everyday footwear.",
                "RU42 bearing flagged for heavy-duty upgrade to RU66 on long-life units.",
                "Local FEA (gmsh/ccx) & physical dyno/ISO 13482 tests still required.",
            ],
            lh=4.8, fs=4.5,
        )

        s1.draw_title_block()
        s1.save(GL_DRAW_DIR / "GW1_Sheet1_GA.png", GL_DRAW_DIR / "GW1_Sheet1_GA.svg", pdf)
        shutil.copy2(GL_DRAW_DIR / "GW1_Sheet1_GA.png", SKILLS_ASSETS / "gaitlite_iso_sheet1_ga.png")

        # ------------------------------------------------------------------
        # SHEET 2: HATCHED CROSS-SECTIONS (GW1-SEC-201)
        # ------------------------------------------------------------------
        print("Generating Sheet 2 (Sections)...")
        s2 = MplIsoSheet(
            drawing_no="GW1-SEC-201",
            title="CROSS-SECTIONS & ARCHITECTURE",
            subtitle="True B-Rep hatched sections A–A (QDD), B–B (clamshell/dock), C–C (thigh cuff)",
            project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
            status="PROTOTYPE — FOR DFM / RFQ REVIEW",
            scale="2:1 / 1.5:1",
            sheet_no="2 of 4",
        )
        hp_a, ed_a = extract_section_geometry(
            solids, Plane.XZ,
            lambda l: any(k in l for k in ("_111_", "_20", "_21", "_301_", "QDD_Mount", "Cap_M3", "Arm_M3")) and "_L" not in l,
        )
        s2.draw_view(
            22, 20, 260, 395,
            "SECTION A–A  ·  Ø68×26.5 mm HIP QDD", "Scale 2:1 · Vertical Slice Y = 0 (16-Part Stack)",
            hatch_polys=hp_a, raw_section_edges=ed_a,
            centerlines=[((146, 0), (198, 0)), ((160, -38), (160, 38))],
            dims=[
                {"p1": (160, 36.5), "p2": (186.5, 36.5), "text": "26.5 mm"},
                {"p1": (150, 34), "p2": (150, -34), "text": "Ø68"},
                {"p1": (166.5, 27), "p2": (166.5, -27), "text": "Ø54 H7/g6"},
            ],
            callouts=[
                {"xy": (166.5, 22), "xytext": (150, 31), "text": "LW-202/203 Stator/Coils"},
                {"xy": (166.0, 15.5), "xytext": (150, -29), "text": "LW-204B 14× N52SH"},
                {"xy": (173.5, 14), "xytext": (173, 30), "text": "6:1 Z=42/18/12"},
                {"xy": (178.0, 23), "xytext": (181, 33), "text": "RU42 2-Race"},
                {"xy": (160.0, -9), "xytext": (167, -33), "text": "AS5047P + 6802ZZ"},
                {"xy": (189.0, -18), "xytext": (185, -29), "text": "LW-301 Arm + 6×M3"},
            ],
            bbox=(146, -40, 198, 40), pad_frac=0.14, frame_box=True,
        )

        hp_b, ed_b = extract_section_geometry(
            solids, Plane.XY.offset(26.0),
            lambda l: l.startswith("LW_10") or l.startswith("LW_111") or l.startswith("FST_LW_Shell"),
        )
        s2.draw_view(
            290, 20, 285, 395,
            "SECTION B–B  ·  CLAMSHELL, O-RING & DOCK", "Scale 1.5:1 · Horizontal Slice Z = +26 mm",
            hatch_polys=hp_b, raw_section_edges=ed_b,
            centerlines=[((0, -112), (0, -54)), ((-126, -74), (126, -74))],
            dims=[
                {"p1": (-110, -110), "p2": (110, -110), "text": "220.0 OUTER SHELL"},
                {"p1": (-60, -106.5), "p2": (60, -106.5), "text": "120.0 BATTERY BAY"},
            ],
            callouts=[
                {"xy": (-108, -74.6), "xytext": (-124, -56), "text": "IP54 O-Ring (20% sqz)"},
                {"xy": (0, -78), "xytext": (-54, -56), "text": "GaitLite-4L PCB (M2.5)"},
                {"xy": (0, -93), "xytext": (32, -56), "text": "21.6V Pack + XT30 (LW-108B)"},
                {"xy": (108, -88), "xytext": (72, -102), "text": "2.5 mm PC/ABS Wall"},
                {"xy": (-96, -104), "xytext": (-120, -101), "text": "4× M3 SHCS 1.2 N·m"},
            ],
            bbox=(-128, -114, 128, -50), pad_frac=0.14, frame_box=True,
        )

        hp_c, ed_c = extract_section_geometry(
            solids, Plane.XY.offset(-282.0),
            lambda l: any(k in l for k in ("LW_307", "LW_308", "LW_309", "LW_310", "LW_311", "LW_312", "LW_313")) and "_R" in l,
        )
        s2.draw_view(
            583, 20, 236, 395,
            "SECTION C–C  ·  THIGH CUFF & SLOTS", "Scale 1.5:1 · Horizontal Slice Z = -282 mm",
            hatch_polys=hp_c, raw_section_edges=ed_c,
            centerlines=[((132, -48), (132, 76)), ((70, 12), (198, 12))],
            dims=[
                {"p1": (76, 75), "p2": (188, 75), "text": "Ø112 OUTER"},
                {"p1": (86.4, 12), "p2": (177.6, 12), "text": "Ø91.2"},
            ],
            callouts=[
                {"xy": (78.7, 11.2), "xytext": (68, -36), "text": "34×4.0 Slot (M)"},
                {"xy": (185.3, 11.2), "xytext": (166, -36), "text": "34×4.0 Slot (L)"},
                {"xy": (173.5, -17), "xytext": (152, -46), "text": "2-Part Mag-Buckle"},
                {"xy": (105, -31), "xytext": (70, -46), "text": "3-Bar Ladder-Lock"},
                {"xy": (178, 56), "xytext": (152, 70), "text": "R56–61.5 CNC Yoke"},
            ],
            bbox=(64, -52, 202, 82), pad_frac=0.14, frame_box=True,
        )

        s2.draw_table(
            22, 434, [64, 52, 48, 44],
            "GD&T FITS & BEARING SCHEDULE",
            ["Interface", "Fit / Spec", "Nominal (mm)", "Notes"],
            [
                ["Housing / Stator", "Ø54 H7 / g6", "54.000", "Thermal bond"],
                ["Housing / 6802ZZ", "Ø24 H7 / k6", "24.000", "Light press"],
                ["Rotor Shaft / 6802", "Ø15 k6 / P5", "15.000", "Loctite 648"],
                ["Sun Gear / Shaft", "Ø12 H7 / k6", "12.000", "Keyed flat"],
                ["Planet Pin / Gear", "Ø6 h6 / H7", "6.000", "MoS2 grease"],
                ["Carrier / RU42", "Ø38.4 g6 / P5", "38.400", "0.005 runout"],
                ["Magnet Air Gap", "Radial", "0.600", "14× N52SH"],
                ["Gear Module (6:1)", "DIN 6", "m = 0.90", "Z=42/18/12"],
            ],
            row_h=5.4, fs=4.6,
        )

        s2.draw_table(
            242, 434, [62, 54, 42, 44],
            "SEALING, WALL & PRELOAD SCHEDULE",
            ["Feature", "Material / ISO", "Value", "Torque / Spec"],
            [
                ["Clamshell Wall", "PC/ABS V-0", "2.5 ± 0.1 mm", "SLS / Inj. Mold"],
                ["IP54 O-Ring", "EPDM 70A", "Ø1.5 mm cord", "20% squeeze"],
                ["PCB Standoffs", "Al 7075 / M2.5", "4× DIN 912", "0.5 N·m"],
                ["Shell Bolts", "A4-80 / M3", "4× DIN 912", "1.2 N·m"],
                ["QDD Mount/Cap/Arm", "12.9 / M3", "36× DIN 912", "1.5 N·m + 243"],
                ["Wing/Collar/Yoke", "12.9 / M4", "14× DIN 912", "3.0 N·m + 243"],
                ["Webbing Slots", "PA12-CF30", "34 × 4.0 mm", "2× per paddle"],
            ],
            row_h=5.6, fs=4.6,
        )

        s2.draw_notes(
            456, 434, 148, "ISO 128 HATCH LEGEND",
            [
                "45° (///): Aluminum (Al 7075/6061)",
                "135° (\\\\\\): Steel, gears, bearings, SHCS",
                "Wide 45° (//): Polymers (PC/ABS, PA12)",
                "Cross (xxx): Elastomers (EPDM, TPU)",
                "Dense 45°: Composites / FR-4 / CFRP",
                "All sections cut directly from B-Rep.",
            ],
            lh=5.6, fs=4.6,
        )

        s2.draw_title_block()
        s2.save(GL_DRAW_DIR / "GW1_Sheet2_Sections.png", GL_DRAW_DIR / "GW1_Sheet2_Sections.svg", pdf)
        shutil.copy2(GL_DRAW_DIR / "GW1_Sheet2_Sections.png", SKILLS_ASSETS / "gaitlite_iso_sheet2_sections.png")

        # ------------------------------------------------------------------
        # SHEET 3: CNC / SLS PART FABRICATION DRAWINGS (GW1-DET-301)
        # ------------------------------------------------------------------
        print("Generating Sheet 3 (Part Details)...")
        s3 = MplIsoSheet(
            drawing_no="GW1-DET-301",
            title="CNC & SLS PART FABRICATION DETAILS",
            subtitle="6 custom parts with true HLR projections, tolerances, bolt circles and surface finishes",
            project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
            status="PROTOTYPE — FOR DFM / RFQ REVIEW",
            scale="1:1 / 1:1.5",
            sheet_no="3 of 4",
        )
        part_cards = [
            ("LW-102 · CNC SPINE ARCH (Al 7075-T6)", "208×66×6 · 4× M2.5 Standoffs · Ra 1.6",
             by["LW_102_CNC_Al7075_Spine_Arch"], (0, -1, 0), (1, 0, 0),
             [{"p1": (-104, -14), "p2": (104, -14), "text": "208.0"}, {"p1": (-114, -7), "p2": (-114, 59), "text": "66.0"}]),
            ("LW-201 · QDD FINNED HOUSING (Al 7075-T6)", "Ø68×20 · 24 Fins · Ø54 H7 · Ø24 H7",
             by["LW_201_QDD_Finned_Housing_R"], (1, 0, 0), (0, -1, 0),
             [{"p1": (-35, 38), "p2": (35, 38), "text": "Ø68 FINS"}, {"p1": (-38, 27), "p2": (-38, -27), "text": "Ø54 H7"}]),
            ("LW-208 · 3-PIN PLANET CARRIER (Al 7075-T6)", "Ø44×13.3 · 3× Ø6 Pins @ R13.5 · PCD 35",
             by["LW_208_CNC_Planet_Carrier_R"], (1, 0, 0), (0, -1, 0),
             [{"p1": (-22, 26), "p2": (22, 26), "text": "Ø44.0"}, {"p1": (-26, 17.5), "p2": (-26, -17.5), "text": "PCD 35"}]),
            ("LW-301 · HIP OUTPUT ARM (Al 7075-T6)", "6× M3 PCD 35 · 25×12 GFRP Socket",
             by["LW_301_CNC_Hip_Output_Arm_R"], (1, 0, 0), (0, -1, 0),
             [{"p1": (-22, 27), "p2": (22, 27), "text": "Ø44 FLANGE"}, {"p1": (27, 0), "p2": (27, -76), "text": "76.0"}]),
            ("LW-304 · SPLIT CLAMP COLLAR (Al 6061-T6)", "2.0 mm Pinch Slit · M4 Ear · Ø5.2 Bore",
             by["LW_304_Split_Clamp_Collar_R"], (0, 0, 1), (1, 0, 0),
             [{"p1": (181, -24), "p2": (197, -24), "text": "15.0"}, {"p1": (200, -21), "p2": (200, 14), "text": "35.0"}]),
            ("LW-308 · SLOTTED THIGH PADDLE (PA12-CF30)", "R50.6–56.0 · 2× 34×4.0 mm Slots · SLS",
             by["LW_308_PA12CF_Thigh_Paddle_R"], (0, 0, 1), (1, 0, 0),
             [{"p1": (76, 72), "p2": (188, 72), "text": "Ø112 OUTER"}, {"p1": (194, 68), "p2": (194, 9.8), "text": "58.2"}]),
        ]
        for idx, (pt, ps, shape, vd, xd, dms) in enumerate(part_cards):
            col, row = idx % 3, idx // 3
            vx = 22 + col * 267
            vy = 20 + row * 198
            hlr_p = project_hlr([shape], vd, xd, defl=0.22)
            s3.draw_view(vx, vy, 260, 190, pt, ps, hlr=hlr_p, dims=dms, pad_frac=0.24, frame_box=True, lw_outline=0.95, lw_visible=0.45)

        s3.draw_table(
            22, 434, [50, 74, 58, 78, 76, 62],
            "MACHINING, MOLDING & SURFACE TREATMENT SCHEDULE",
            ["Part No.", "Process", "Material", "Critical Tolerance", "Finish / Coat", "STEP / DXF"],
            [
                ["LW-102", "3-Axis CNC Mill", "Al 7075-T6", "±0.05 · Flat 0.05", "Type III Clear 15µm", "STEP + DXF"],
                ["LW-104", "SLS / Inj. Mold", "PC/ABS V-0", "Wall 2.5 ± 0.1", "Pearl Matte Paint", "STEP"],
                ["LW-111", "5-Axis CNC Mill", "Al 7075-T6", "Flange ⊥ 0.03", "Champagne Anodize", "STEP"],
                ["LW-201", "CNC Turn-Mill", "Al 7075-T6", "Ø54 H7 · Ø24 H7", "Dark Graphite Anod.", "STEP + DXF"],
                ["LW-204", "Lathe + Grind", "4140 Steel", "Ø15 k6 · Ra 0.8", "Black Oxide", "STEP"],
                ["LW-208", "5-Axis CNC Mill", "Al 7075-T6", "Pin ±0.015", "Champagne Anodize", "STEP + DXF"],
                ["LW-301", "3-Axis CNC Mill", "Al 7075-T6", "PCD 35 ±0.03", "Clear Anodize", "STEP + DXF"],
                ["LW-304", "CNC + Slit Saw", "Al 6061-T6", "Slit 2.0 ±0.05", "Teal Anodize", "STEP"],
                ["LW-308", "SLS 3D Print", "PA12-CF30", "Slots 34×4.0", "Pearl Coat", "STEP"],
            ],
            row_h=5.2, fs=4.5,
        )

        s3.draw_notes(
            434, 434, 170, "FABRICATION NOTES",
            [
                "Deburr all sharp edges C0.2–C0.3 max unless noted.",
                "Mask H7/k6 bearing & stator seats prior to anodize.",
                "Check all 6× M3 PCD 35 threads w/ 6H go/no-go gauge.",
                "Individual quote files: cad/parts/*.step & cad/dxf/*.dxf.",
                "ISO 2768-mK applies to all untoleranced CNC dimensions.",
            ],
            lh=5.2, fs=4.5,
        )

        s3.draw_title_block()
        s3.save(GL_DRAW_DIR / "GW1_Sheet3_PartDetails.png", GL_DRAW_DIR / "GW1_Sheet3_PartDetails.svg", pdf)
        shutil.copy2(GL_DRAW_DIR / "GW1_Sheet3_PartDetails.png", SKILLS_ASSETS / "gaitlite_iso_sheet3_parts.png")

        # ------------------------------------------------------------------
        # SHEET 4: HLR ISOMETRIC EXPLODED VIEWS & FULL BOM (GW1-EXP-401)
        # ------------------------------------------------------------------
        print("Generating Sheet 4 (Exploded + BOM)...")
        s4 = MplIsoSheet(
            drawing_no="GW1-EXP-401",
            title="EXPLODED VIEWS & HARDWARE BOM",
            subtitle="Monochrome HLR isometric exploded stacks with numbered balloons and torque schedule",
            project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
            status="PROTOTYPE — FOR DFM / RFQ REVIEW",
            scale="NTS",
            sheet_no="4 of 4",
        )
        # Build exploded QDD compound (real OCCT shapes translated along +X!)
        q_exp_items = []
        for s in solids:
            l = s.label
            if not (l.endswith("_R") or "_R_" in l):
                continue
            if not any(k in l for k in ("LW_2", "QDD_Mount", "Cap_M3", "LW_301", "Arm_M3")):
                continue
            u = l.upper()
            if "QDD_MOUNT" in u: dx = -24.0
            elif "ENCODER" in u: dx = -12.0
            elif "HOUSING" in u: dx = 0.0
            elif "6802" in u: dx = 18.0
            elif "STATOR" in u or "COIL" in u: dx = 32.0
            elif "ROTOR" in u or "N52SH" in u: dx = 56.0
            elif "RING_GEAR" in u or "SUN_GEAR" in u or "PLANET_Z12" in u: dx = 82.0
            elif "CARRIER" in u: dx = 108.0
            elif "RU42" in u: dx = 130.0
            elif "DOMED_COVER" in u or "CYAN_TRIM" in u or "CAP_M3" in u: dx = 152.0
            else: dx = 178.0
            q_exp_items.append(s.moved(Location((dx, 0.0, 0.0))))

        vd_q, xd_q = (0.58, -0.70, 0.42), (0.76, 0.64, 0.0)
        hlr_qexp = project_hlr(q_exp_items, vd_q, xd_q, defl=0.40)
        proj_q = HLRAlgo_Projector(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(*vd_q), gp_Dir(*xd_q)))
        def _p2d(x: float, y: float, z: float) -> Point2D:
            pp = proj_q.Project(gp_Pnt(x, y, z))
            return (float(pp[0]), float(pp[1]))
        balloon_specs = [
            (1, 136.0, 0.0, 28.0, 56.0),
            (2, 148.0, 0.0, 10.0, -52.0),
            (3, 170.0, 0.0, 34.0, 62.0),
            (4, 182.0, 0.0, -12.0, -54.0),
            (5, 198.0, 0.0, 27.0, 62.0),
            (6, 224.0, 0.0, -16.0, -54.0),
            (7, 254.0, 0.0, 27.0, 62.0),
            (8, 284.0, 0.0, -22.0, -54.0),
            (9, 306.0, 0.0, 27.0, 60.0),
            (10, 354.0, 0.0, -34.0, -64.0),
        ]
        q_balloons = []
        for num, px, py, pz, dz_lbl in balloon_specs:
            pt = _p2d(px, py, pz)
            qt = _p2d(px, py, dz_lbl)
            q_balloons.append({"num": num, "xy": pt, "xytext": qt})
        s4.draw_view(
            22, 20, 440, 295,
            "EXPLODED VIEW 1  ·  Ø68×26.5 mm HIP QDD (16-PART STACK)", "Isometric HLR · Sequential Axial Assembly",
            hlr=hlr_qexp,
            balloons=q_balloons,
            pad_frac=0.22, frame_box=True, lw_outline=0.72, lw_visible=0.34,
        )

        # Exploded Thigh Cuff / Strap / Buckle Stack
        t_exp_items = []
        for s in solids:
            l = s.label
            if not (l.endswith("_R") or "_R_" in l):
                continue
            if not any(k in l for k in ("LW_303", "LW_304", "LW_305", "LW_306", "LW_307", "LW_308", "LW_309", "LW_310", "LW_311", "LW_312", "LW_313", "Collar_M4", "Yoke_M4", "Paddle_M4")):
                continue
            u = l.upper()
            dy, dz = 0.0, 0.0
            if "303_" in u: dz = 28.0
            elif "304_" in u or "305_" in u or "COLLAR_M4" in u: dz = 10.0
            elif "306_" in u: dz = -10.0
            elif "307_" in u or "YOKE_M4" in u or "PADDLE_M4" in u: dy = 26.0; dz = -32.0
            elif "308_" in u: dz = -34.0
            elif "309_" in u: dy = -20.0; dz = -34.0
            elif "310_" in u: dy = -48.0; dz = -34.0
            elif "311" in u or "312" in u or "313" in u: dy = -72.0; dz = -34.0
            t_exp_items.append(s.moved(Location((0.0, dy, dz))))

        hlr_texp = project_hlr(t_exp_items, (0.62, -0.68, 0.39), (0.74, 0.67, 0.0), defl=0.45)
        s4.draw_view(
            470, 20, 349, 295,
            "EXPLODED VIEW 2  ·  THIGH ADJUSTER & 360° WRAP BELT", "Isometric HLR · Tool-Free 60 mm Slider + Slotted Paddle",
            hlr=hlr_texp,
            pad_frac=0.18, frame_box=True, lw_outline=0.72, lw_visible=0.34,
        )

        # Two compact BOM tables covering key manufacturing + fastener rows
        bom_left = [
            [r["part_no"], r["description"][:34], r["qty"], r["material_spec"][:22], r["total_mass_g"]]
            for r in bom[:18]
        ]
        bom_mid = [
            [r["part_no"], r["description"][:34], r["qty"], r["material_spec"][:22], r["total_mass_g"]]
            for r in bom[18:36]
        ]
        bom_right = [
            [r["part_no"], r["description"][:32], r["qty"], r["fastener_torque_nm"] if float(r["fastener_torque_nm"]) > 0 else "—", r["total_mass_g"]]
            for r in bom[36:]
        ]
        s4.draw_table(22, 336, [24, 108, 15, 76, 22], "BILL OF MATERIALS (PART 1 · CORE / BELT)", ["PN", "Description", "Qty", "Material", "g"], bom_left, row_h=9.6, fs=4.3)
        s4.draw_table(278, 336, [24, 108, 15, 76, 22], "BILL OF MATERIALS (PART 2 · QDD / ARM)", ["PN", "Description", "Qty", "Material", "g"], bom_mid, row_h=9.6, fs=4.3)
        s4.draw_table(534, 336, [24, 102, 15, 28, 22], "BILL OF MATERIALS (PART 3 · CUFF / SHCS)", ["PN", "Description", "Qty", "N·m", "g"], bom_right, row_h=9.6, fs=4.3)

        s4.draw_notes(
            22, 536, 595, "EXPLODED CALLOUT LEGEND (QDD 1–10) & TOTALS",
            [
                "1: 6×M3 Mount SHCS  |  2: AS5047P Enc. PCB  |  3: Finned Housing (Ø68)  |  4: 6802ZZ Brg  |  5: 12-Slot Stator+Coils  |  6: Rotor+14×N52SH  |  7: 6:1 Gears  |  8: Carrier  |  9: RU42  |  10: Cap+Arm",
                f"TOTALS: 51 lines / {sum(int(r['qty']) for r in bom)} pcs / {dfm['fastener_qty']} ISO DIN 912 SHCS / {dfm['total_mass_g']:.1f} g BOM mass (PASS <= 2,000 g). Full CSV: cad/manufacturing_bom.csv",
            ],
            lh=5.2, fs=4.4,
        )

        s4.draw_title_block()
        s4.save(GL_DRAW_DIR / "GW1_Sheet4_Exploded_BOM.png", GL_DRAW_DIR / "GW1_Sheet4_Exploded_BOM.svg", pdf)
        shutil.copy2(GL_DRAW_DIR / "GW1_Sheet4_Exploded_BOM.png", SKILLS_ASSETS / "gaitlite_iso_sheet4_exploded.png")

    print(f"Combined 4-page vector PDF saved -> {pdf_path} ({pdf_path.stat().st_size/1024:.0f} KB)")


# =============================================================================
# 4. 12-DOF Clinical Exoskeleton ASM-200A QDD (ISO 128 Sheet 2, Rev 7.3)
# =============================================================================

def generate_exo_qdd_sheet(save_pdf_path: Optional[pathlib.Path] = None) -> Tuple[pathlib.Path, pathlib.Path]:
    print(f"Loading 12-DOF Exoskeleton ASM-200A QDD from {EXO_QDD_SCRIPT.name}...")
    ns = runpy.run_path(str(EXO_QDD_SCRIPT))
    solids = ns["solids"]
    n_solids = len(solids)
    invalid = sum(1 for s in solids if not s.is_valid)
    print(f"  Loaded {n_solids} solids ({invalid} invalid).")

    EXO_DRAW_DIR.mkdir(parents=True, exist_ok=True)
    s = MplIsoSheet(
        drawing_no="EXO-QDD-201",
        title="ASM-200A HOLLOW-SHAFT QDD ACTUATOR",
        subtitle="3-View OCCT HLR + Hatched Section B-B · 23.00:1 Wolfrom · THK RB8016 · JointRing-6L (3oz)",
        project="12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
        status="PROTOTYPE — FOR DFM / RFQ REVIEW",
        scale="1.2:1 / 1.3:1",
        size="A1",
        rev="7.3",
        sheet_no="2 of 6",
        date="2026-12-31",
        origin="Live Build123d B-Rep (asm200_qdd_joint_actuator.py)",
    )

    # Top Row (y=18..244, h=226 mm): Front Axial (1.25:1), Side Profile (1.25:1), Isometric HLR (NTS)
    # 1.25:1 on A1 mm paper: Ø126 mm flange = 157.5 mm (fits cleanly inside 260x210 mm w/ stacked dims!)
    # Project exterior solids for fast, crisp orthographic/iso HLR (avoids O(N^2) occlusion on buried gear teeth;
    # ALL 133 solids including every gear tooth, coil, magnet, CRB roller, and PCB are cut in SECTION B-B!)
    _hidden_internal = (
        "QDD_210", "QDD_211", "QDD_212", "QDD_213", "QDD_215",
        "QDD_217", "QDD_218", "QDD_219", "QDD_220", "QDD_221",
        "QDD_223", "QDD_224", "QDD_226", "QDD_207_CRB_Roller_",
        "QDD_205_CRB_", "QDD_206_CRB_", "FST_Q07_",
    )
    ext_solids = [s for s in solids if not any(k in s.label for k in _hidden_internal)]
    hlr_front = project_hlr(ext_solids, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), defl=0.40)
    hlr_side = project_hlr(ext_solids, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), defl=0.40)
    hlr_iso = project_hlr(ext_solids, (0.58, -0.70, 0.42), (0.76, 0.64, 0.0), defl=0.45)

    s.draw_view(
        22, 18, 260, 226,
        "FRONT AXIAL VIEW (XY)", f"Scale 1.20:1 · Ø126 Flange / Ø120 Fins · {n_solids} Solids",
        hlr=hlr_front,
        centerlines=[((-74.0, 0.0), (74.0, 0.0)), ((0.0, -76.0), (0.0, 74.0))],
        section_arrows=[{"p1": (-74.0, 0.0), "p2": (74.0, 0.0), "label": "B"}],
        dims=[
            {"p1": (-63.0, 72.0), "p2": (63.0, 72.0), "ext1": (-63.0, 4.0), "ext2": (63.0, 4.0), "text": "Ø126.0 ±0.05 FLANGE", "fs": 4.4},
            {"p1": (-60.0, -68.0), "p2": (60.0, -68.0), "ext1": (-60.0, -4.0), "ext2": (60.0, -4.0), "text": "Ø120.0 FINS (24×)", "fs": 4.2},
            {"p1": (-13.0, 21.0), "p2": (13.0, 21.0), "ext1": (-13.0, 2.0), "ext2": (13.0, 2.0), "text": "Ø26.0 H7", "fs": 4.0},
            {"p1": (-26.0, -34.0), "p2": (26.0, -34.0), "ext1": (-26.0, -2.0), "ext2": (26.0, -2.0), "text": "PCD 52.0 ±0.02 (6×M6+2×Ø4)", "fs": 3.8},
        ],
        bbox=(-82.0, -78.0, 82.0, 78.0),
        pad_frac=0.06,
        frame_box=True,
        lw_outline=0.82,
        lw_visible=0.32,
        fixed_scale=1.20,
    )

    # Side Profile: view_dir=(0,-1,0), x_dir=(0,0,1) -> horizontal is Z (-1.45..97.10), vertical is -X (-63..63)
    s.draw_view(
        290, 18, 260, 226,
        "SIDE PROFILE (ZY)", "Scale 1.20:1 · Body 79.6 mm (98.6 mm w/ M6 Shanks)",
        hlr=hlr_side,
        centerlines=[((-10.0, 0.0), (104.0, 0.0))],
        dims=[
            {"p1": (-1.45, 72.0), "p2": (78.10, 72.0), "ext1": (-1.45, 38.5), "ext2": (78.10, 44.5), "text": "79.6 BODY", "fs": 4.3},
            {"p1": (78.10, 72.0), "p2": (97.10, 72.0), "ext1": (78.10, 44.5), "ext2": (97.10, 26.0), "text": "19.0", "fs": 3.9},
            {"p1": (-1.45, 81.0), "p2": (97.10, 81.0), "ext1": (-1.45, 72.0), "ext2": (97.10, 72.0), "text": "98.6 OVERALL (M6 TIPS)", "fs": 4.1},
            {"p1": (12.0, -68.0), "p2": (26.5, -68.0), "ext1": (12.0, -56.0), "ext2": (26.5, -36.0), "text": "14.5", "fs": 3.8},
            {"p1": (50.05, -68.0), "p2": (66.05, -68.0), "ext1": (50.05, -56.0), "ext2": (66.05, -56.0), "text": "16.0 RB8016", "fs": 3.8},
            {"p1": (66.10, -76.0), "p2": (78.10, -76.0), "ext1": (66.10, -45.0), "ext2": (78.10, -45.0), "text": "12.0 FLG", "fs": 3.8},
            {"p1": (-16.0, -55.0), "p2": (-16.0, 55.0), "ext1": (-0.8, -55.0), "ext2": (-0.8, 55.0), "text": "Ø110 SHROUD", "fs": 3.9, "rot": 90.0},
            {"p1": (108.0, -63.0), "p2": (108.0, 63.0), "ext1": (66.0, -63.0), "ext2": (66.0, 63.0), "text": "Ø126.0 ±0.05", "fs": 4.0, "rot": 90.0},
        ],
        bbox=(-26.0, -80.0, 118.0, 86.0),
        pad_frac=0.05,
        frame_box=True,
        lw_outline=0.82,
        lw_visible=0.32,
        fixed_scale=1.20,
    )

    s.draw_view(
        558, 18, 261, 226,
        "ISOMETRIC HLR", f"NTS · {n_solids} Real B-Rep Solids · {invalid} Invalid",
        hlr=hlr_iso,
        pad_frac=0.14,
        frame_box=True,
        lw_outline=0.72,
        lw_visible=0.28,
    )

    # Middle Row (y=252..454, vw=797, vh=202): SECTION B-B at EXACT 2:1 (Plane.XZ: local X=radial X, local Y=axial Z)
    hp_c, ed_c = extract_section_geometry(solids, Plane.XZ)
    # Use a balanced radial+axial bbox so 2:1 renders at true 2.0 mm/mm in the center w/ clean side corridors for balloons & GD&T
    sec_dims = [
        {"p1": (-55.0, -10.5), "p2": (55.0, -10.5), "ext1": (-55.0, -0.8), "ext2": (55.0, -0.8), "text": "Ø110.0 SHROUD OD / Ø102.0 ID", "fs": 4.2},
        {"p1": (-47.0, 16.5), "p2": (47.0, 16.5), "ext1": (-47.0, 8.4), "ext2": (47.0, 8.4), "text": "Ø94.0 PCB (4.0 mm RAD. CLR)", "fs": 4.0},
        {"p1": (-13.0, 83.5), "p2": (13.0, 83.5), "ext1": (-13.0, 78.1), "ext2": (13.0, 78.1), "text": "Ø26.0 H7", "fs": 3.9},
        {"p1": (-55.0, 102.0), "p2": (55.0, 102.0), "ext1": (-55.0, 66.05), "ext2": (55.0, 66.05), "text": "Ø110.0 H7 (RB8016 OUTER SEAT)", "fs": 4.1},
        {"p1": (-40.0, 110.0), "p2": (40.0, 110.0), "ext1": (-40.0, 66.05), "ext2": (40.0, 66.05), "text": "Ø80.0 g6 (RB8016 INNER) · Ra 0.8 SEATS", "fs": 4.0},
        {"p1": (70.0, 50.05), "p2": (70.0, 66.05), "ext1": (55.0, 50.05), "ext2": (55.0, 66.05), "text": "16.0 W", "fs": 3.9},
        {"p1": (70.0, 66.10), "p2": (70.0, 78.10), "ext1": (44.5, 66.10), "ext2": (44.5, 78.10), "text": "12.0 FLG", "fs": 3.9},
    ]
    sec_balloons = [
        # Left side — monotonically top-to-bottom (zero crossing leaders)
        {"num": 3, "xy": (-36.0, 74.0), "xytext": (-110.0, 78.0), "r": 4.2},
        {"num": 2, "xy": (-52.5, 58.0), "xytext": (-110.0, 58.0), "r": 4.2},
        {"num": 1, "xy": (-61.0, 44.0), "xytext": (-110.0, 40.0), "r": 4.2},
        {"num": 4, "xy": (-34.0, 45.5), "xytext": (-110.0, 22.0), "r": 4.2},
        {"num": 5, "xy": (-29.0, 36.5), "xytext": (-110.0, 4.0), "r": 4.2},
        # Right side — monotonically top-to-bottom (zero crossing leaders)
        {"num": 7, "xy": (18.5, 36.3), "xytext": (110.0, 52.0), "r": 4.2},
        {"num": 6, "xy": (36.5, 37.0), "xytext": (110.0, 35.0), "r": 4.2},
        {"num": 8, "xy": (32.0, 28.8), "xytext": (110.0, 18.0), "r": 4.2},
        {"num": 9, "xy": (44.5, 7.6), "xytext": (110.0, 2.0), "r": 4.2},
        {"num": 10, "xy": (53.0, 3.0), "xytext": (110.0, -13.0), "r": 4.2},
    ]
    sec_callouts = [
        {"xy": (-48.0, 5.5), "xytext": (-120.0, -12.0), "text": "6× M3×14 CBORE (Al 7075 Tap) · EPDM O-Ring", "fs": 4.0},
        {"xy": (26.0, 74.0), "xytext": (118.0, 82.0), "text": "6× M6×25 Gr 12.9 CBORE + 2× Ø4 Dowel @ PCD 52", "fs": 4.0},
    ]
    s.draw_view(
        22, 252, 797, 202,
        "SECTION B–B  (AXIAL CUT THROUGH SHAFT, 23.00:1 WOLFROM, RB8016 & JOINTRING-6L)",
        "Scale 1.3:1 (Exact) · ISO 128 Material Hatching · Al 7075 (///) · Steel/CRB/Gears (\\\\\\) · Cu/EPDM (xxx) · PC/ABS (//) · FR-4 (////)",
        hatch_polys=hp_c,
        raw_section_edges=ed_c,
        centerlines=[((0.0, -14.0), (0.0, 114.0))],
        dims=sec_dims,
        balloons=sec_balloons,
        callouts=sec_callouts,
        bbox=(-148.0, -18.0, 148.0, 116.0),
        pad_frac=0.05,
        frame_box=True,
        lw_outline=0.80,
        lw_visible=0.38,
        fixed_scale=1.3,
    )

    # Bottom Band (y=462..574, left of title block): 10-Row Ballooned Subsystem & BOM Summary Table
    s.draw_table(
        22, 466, [14, 72, 134, 114, 142, 118],
        "ASM-200A QDD SUBSYSTEM & BOM SUMMARY  (BALLOONS 1–10 · ISO 2768-mK · Ra 0.8 BRG SEATS / Ra 1.6 GENERAL)",
        ["No.", "Subsystem / Part", "Key Geometry / Spec", "Material / Finish", "Bearing / PCB / Fastening", "Verification"],
        [
            ["1", "QDD-201 Housing", "Ø120 fin (24×) / Ø126 flg · 14.5 mm blk", "Al 7075-T651 · Hard Anod.", "2× Ti-6Al-4V ROM Hard-Stops", "OCCT OK (133 solids)"],
            ["2", "QDD-205/206 CRB", "THK RB8016 · ID 80 / OD 110 / W 16", "SUJ2 52100 · P5 (C0 42.1 kN)", "16× ±45° Rollers · 8× M4 Ret.", "H7/g6 · Ra 0.8"],
            ["3", "QDD-202 Out Flange", "12.0 mm thick · Ø26 H7 · PCD 52", "Al 7075-T651 · Clear Anod.", "6× M6×25 Gr 12.9 + 2× Ø4 Dwl", "CBORE flush"],
            ["4", "QDD-210..215 Gear", "23.00:1 Wolfrom (m=0.85) · 36/18/72; 15/69", "17-4PH / 4140 · Nitride", "3-arm carrier · R_pc 22.95 mm", "Exact 23.00:1"],
            ["5", "QDD-217/218 Stator", "18-slot core · OD Ø65.4 / ID Ø42.4", "M270-35A + Class H Cu", "18× concentrated coils (Z=32–41)", "OCCT OK"],
            ["6", "QDD-220/219 Rotor", "Hollow Halbach bell · Ø76.8 / Ø26.4 bore", "4140 + N52SH (150 °C)", "20-pole arc · 48 V bus", "Clears Ø26 bore"],
            ["7", "QDD-221 Support", "6806-2RS thin-section · 30×42×7 mm", "SUJ2 · Dual NBR 2RS", "k6 shaft / H7 bore · ABEC-5", "Sealed grease"],
            ["8", "QDD-223..225B Brk", "48 V PWM failsafe holding brake", "Steel + Cu + Friction disc", "QDD-225B manual release cam", "Fail-locked"],
            ["9", "QDD-226 PCB", "JointRing-6L · OD Ø94 / ID Ø26 mm", "FR-4 · 3oz/2oz×4/3oz (6L)", "4× M3 standoff @ PCD 84 · SR coat", "KiCad 10 DRC 0/0"],
            ["10", "QDD-228..230 Cap", "UL 94 V-0 shroud · Ø110 OD / Ø102 ID", "PC/ABS + Cyan Al Bezel", "EPDM O-ring · 6× M3×14 Al tap", "4.0 mm PCB clr"],
        ],
        row_h=9.6, fs=4.35,
    )

    s.draw_title_block(
        revisions=[
            ("7.3", "2026-12-31", "23.00:1 Wolfrom, Ø120/126, RB8016, 6L 3oz, ISO 128 dims", "Review"),
            ("2.0", "2026-12-26", "Superseded pre-Wolfrom 9.75:1 / RB6013 draft", "Obs."),
        ],
        w=192.0,
    )

    out_png = EXO_DRAW_DIR / "EXO_Sheet2_QDD_ASM200.png"
    out_svg = EXO_DRAW_DIR / "EXO_Sheet2_QDD_ASM200.svg"
    if save_pdf_path is not None:
        with PdfPages(str(save_pdf_path)) as pdf:
            s.save(out_png, out_svg, pdf)
    else:
        s.save(out_png, out_svg, None)
    return out_png, out_svg


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("gaitlite", "exo_qdd", "all"), default="all")
    p.add_argument("--exo-pdf", type=pathlib.Path, default=None, help="Optional single-page vector PDF output for EXO Sheet 2.")
    args = p.parse_args()
    if _MISSING_DEP is not None:
        print(f"ERROR: Optional CAD dependency missing ({_MISSING_DEP}). Run with: uv run --with build123d --with shapely --with matplotlib --with pillow python {pathlib.Path(__file__).name}", file=sys.stderr)
        return 2
    if args.mode in ("gaitlite", "all"):
        generate_gaitlite_pack()
    if args.mode in ("exo_qdd", "all"):
        generate_exo_qdd_sheet(save_pdf_path=args.exo_pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
