#!/usr/bin/env python3
"""
Generate ISO 128 / 5457 / 7200 Sheets 5 & 6 (Motor Internals, Involute Gears,
Precision Bearings & ISO 4762 Fasteners) for BOTH GaitLite-W1 and 12-DOF Clinical Exoskeleton.

Runs inside the GemCAD open-source venv (build123d, OCP, shapely, matplotlib).
Uses:
  - True OpenCASCADE HLRBRep_Algo & B-Rep sectioning on real motor/brake/CRB solids
  - Pure-stdlib exact involute gears (DIN 3960), bearings (ISO 286) & screws (ISO 6410)
  - Merges Sheets 5 & 6 into 6-page combined vector PDFs via macOS built-in join tool
"""
from __future__ import annotations

import math
import pathlib
import runpy
import shutil
import subprocess
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

THIS_DIR = pathlib.Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import mechanical_detail_primitives as mdp

# Optional CAD/plotting dependencies loaded lazily so bare stdlib imports succeed.
PdfPages: Any = None
LineCollection: Any = None
Circle: Any = None
MplPoly: Any = None
Rectangle: Any = None
Plane: Any = None
A1_H: float = 594.0
A1_W: float = 841.0
MplIsoSheet: Any = None
Point2D = Tuple[float, float]
Polyline = List[Point2D]
extract_section_geometry: Any = None
project_hlr: Any = None
_DEPS_LOADED = False


def _load_cad_mpl_deps() -> None:
    global _DEPS_LOADED, PdfPages, LineCollection, Circle, MplPoly, Rectangle, Plane
    global A1_H, A1_W, MplIsoSheet, extract_section_geometry, project_hlr
    if _DEPS_LOADED:
        return
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.backends.backend_pdf import PdfPages as _PdfPages
    from matplotlib.collections import LineCollection as _LineCollection
    from matplotlib.patches import Circle as _Circle, Polygon as _MplPoly, Rectangle as _Rectangle
    from build123d import Plane as _Plane
    from occt_step_to_iso_drawings import (
        A1_H as _A1_H,
        A1_W as _A1_W,
        MplIsoSheet as _MplIsoSheet,
        extract_section_geometry as _extract_section_geometry,
        project_hlr as _project_hlr,
    )
    PdfPages = _PdfPages
    LineCollection = _LineCollection
    Circle = _Circle
    MplPoly = _MplPoly
    Rectangle = _Rectangle
    Plane = _Plane
    A1_H = _A1_H
    A1_W = _A1_W
    MplIsoSheet = _MplIsoSheet
    extract_section_geometry = _extract_section_geometry
    project_hlr = _project_hlr
    _DEPS_LOADED = True

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
REPO_ASSETS = REPO_ROOT / "assets"
GL_SCRIPT = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.py"
GL_DRAW_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad/drawings"
EXO_SCRIPT = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm200_qdd_joint_actuator.py"
EXO_DRAW_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/drawings"
MAC_PDF_JOIN = pathlib.Path("/System/Library/Automator/Combine PDF Pages.action/Contents/MacOS/join")


# =============================================================================
# Panel drawing helper (crisp monochrome ISO 128 on MplIsoSheet)
# =============================================================================

class Panel:
    """Uniform-scale 2D drafting viewport inside an A1 MplIsoSheet."""

    def __init__(
        self,
        sheet: MplIsoSheet,
        vx: float,
        vy: float,
        vw: float,
        vh: float,
        title: str,
        subtitle: str,
        bbox: Tuple[float, float, float, float],
        pad_frac: float = 0.14,
        border: bool = True,
    ) -> None:
        self.sheet = sheet
        self.ax = sheet.ax
        self.vx, self.vy, self.vw, self.vh = vx, vy, vw, vh
        if border:
            self.ax.add_patch(Rectangle((vx, vy), vw, vh, fill=False, ec="#CCCCCC", lw=0.45, zorder=1))
        self.ax.text(vx + vw * 0.5, vy + 5.2, title, ha="center", va="center", fontsize=7.6, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=9)
        self.ax.text(vx + vw * 0.5, vy + 9.4, subtitle, ha="center", va="center", fontsize=5.0, color="#444444", family="DejaVu Sans", zorder=9)

        self.xmin, self.ymin, self.xmax, self.ymax = bbox
        dx = max(1e-4, self.xmax - self.xmin)
        dy = max(1e-4, self.ymax - self.ymin)
        top_pad = 12.8
        px0 = vx + vw * pad_frac * 0.5
        py0 = vy + top_pad + (vh - top_pad - 2.0) * pad_frac * 0.5
        aw = vw * (1.0 - pad_frac)
        ah = (vh - top_pad - 2.0) * (1.0 - pad_frac)
        self.sc = min(aw / dx, ah / dy)
        self.ox = px0 + (aw - dx * self.sc) * 0.5
        self.oy = py0 + (ah - dy * self.sc) * 0.5
        self._svg_vis: List[Polyline] = []
        self._svg_out: List[Polyline] = []
        self._svg_ctr: List[Tuple[Point2D, Point2D]] = []

    def tx(self, x: float, y: float) -> Point2D:
        # model +Y is UP, A1 sheet +Y is DOWN
        return (self.ox + (x - self.xmin) * self.sc, self.oy + (self.ymax - y) * self.sc)

    def line(self, p1: Point2D, p2: Point2D, lw: float = 0.55, color: str = "#0A0A0A", ls: Any = "-", zorder: int = 4) -> None:
        a, b = self.tx(*p1), self.tx(*p2)
        self.ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=lw, linestyle=ls, zorder=zorder, solid_capstyle="round")
        if ls == "-":
            self._svg_vis.append([p1, p2])

    def poly(self, pts: Sequence[Point2D], lw: float = 0.72, color: str = "#0A0A0A", ls: Any = "-", fc: str = "none", hatch: Optional[str] = None, zorder: int = 4) -> None:
        if len(pts) < 2:
            return
        tpts = [self.tx(x, y) for x, y in pts]
        if fc != "none" or hatch is not None:
            patch = MplPoly(tpts, closed=True, facecolor=fc, edgecolor=color, linewidth=lw, hatch=hatch, zorder=zorder)
            self.ax.add_patch(patch)
        else:
            xs = [p[0] for p in tpts]
            ys = [p[1] for p in tpts]
            self.ax.plot(xs, ys, color=color, lw=lw, linestyle=ls, zorder=zorder, solid_joinstyle="round")
        if lw >= 0.75:
            self._svg_out.append(list(pts))
        elif ls == "-":
            self._svg_vis.append(list(pts))

    def circle(self, cx: float, cy: float, r: float, lw: float = 0.5, color: str = "#0A0A0A", ls: Any = "-", fc: str = "none", hatch: Optional[str] = None, zorder: int = 4) -> None:
        tcx, tcy = self.tx(cx, cy)
        tr = r * self.sc
        self.ax.add_patch(Circle((tcx, tcy), tr, facecolor=fc, edgecolor=color, linewidth=lw, linestyle=ls, hatch=hatch, zorder=zorder))

    def centerline_cross(self, cx: float, cy: float, rx: float, ry: Optional[float] = None) -> None:
        if ry is None:
            ry = rx
        ls = (0, (6.0, 2.0, 1.2, 2.0))
        self.line((cx - rx, cy), (cx + rx, cy), lw=0.35, color="#555555", ls=ls, zorder=2)
        self.line((cx, cy - ry), (cx, cy + ry), lw=0.35, color="#555555", ls=ls, zorder=2)
        self._svg_ctr.append(((cx - rx, cy), (cx + rx, cy)))
        self._svg_ctr.append(((cx, cy - ry), (cx, cy + ry)))

    def dim_h(self, x1: float, x2: float, y_ref: float, y_dim: float, text: str, fs: float = 4.6) -> None:
        a1, b1 = self.tx(x1, y_ref), self.tx(x1, y_dim)
        a2, b2 = self.tx(x2, y_ref), self.tx(x2, y_dim)
        ext = 1.4 if b1[1] >= a1[1] else -1.4
        self.ax.plot([a1[0], b1[0]], [a1[1], b1[1] + ext], color="#222222", lw=0.3, zorder=6)
        self.ax.plot([a2[0], b2[0]], [a2[1], b2[1] + ext], color="#222222", lw=0.3, zorder=6)
        self.ax.annotate("", xy=b2, xytext=b1, arrowprops=dict(arrowstyle="<|-|>", color="#111111", lw=0.38, mutation_scale=5.2), zorder=7)
        self.ax.text(0.5 * (b1[0] + b2[0]), b1[1] - 0.9, text, ha="center", va="bottom", fontsize=fs, fontweight="bold", color="#0A0A0A",
                     bbox=dict(fc="#FFFFFF", ec="none", pad=0.35), zorder=8, family="DejaVu Sans")

    def dim_v(self, y1: float, y2: float, x_ref: float, x_dim: float, text: str, fs: float = 4.6) -> None:
        a1, b1 = self.tx(x_ref, y1), self.tx(x_dim, y1)
        a2, b2 = self.tx(x_ref, y2), self.tx(x_dim, y2)
        ext = 1.4 if b1[0] >= a1[0] else -1.4
        self.ax.plot([a1[0], b1[0] + ext], [a1[1], b1[1]], color="#222222", lw=0.3, zorder=6)
        self.ax.plot([a2[0], b2[0] + ext], [a2[1], b2[1]], color="#222222", lw=0.3, zorder=6)
        self.ax.annotate("", xy=b2, xytext=b1, arrowprops=dict(arrowstyle="<|-|>", color="#111111", lw=0.38, mutation_scale=5.2), zorder=7)
        self.ax.text(b1[0] + (1.2 if ext > 0 else -1.2), 0.5 * (b1[1] + b2[1]), text, ha="left" if ext > 0 else "right", va="center",
                     fontsize=fs, fontweight="bold", color="#0A0A0A", bbox=dict(fc="#FFFFFF", ec="none", pad=0.35), zorder=8, family="DejaVu Sans")

    def callout(self, pt: Point2D, text_pt: Point2D, text: str, fs: float = 4.5, ha: str = "left") -> None:
        p = self.tx(*pt)
        t = self.tx(*text_pt)
        self.ax.annotate(text, xy=p, xytext=t, ha=ha, va="center", fontsize=fs, color="#0A0A0A", family="DejaVu Sans",
                         bbox=dict(fc="#FFFFFF", ec="none", pad=0.35, alpha=0.92),
                         arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.35, mutation_scale=4.8, shrinkA=1, shrinkB=0),
                         zorder=8)

    def rect_hatch(self, x0: float, y0: float, x1: float, y1: float, hatch: str = "////", lw: float = 0.65, fc: str = "#FFFFFF") -> None:
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], lw=lw, fc=fc, hatch=hatch, zorder=4)

    def draw_hlr(self, hlr: Dict[str, List[Polyline]], offset: Point2D = (0.0, 0.0), lw_vis: float = 0.36, lw_out: float = 0.72) -> None:
        ox, oy = offset
        vis_segs = [[self.tx(x + ox, y + oy) for x, y in pl] for pl in hlr.get("visible", []) if len(pl) >= 2]
        out_segs = [[self.tx(x + ox, y + oy) for x, y in pl] for pl in hlr.get("outline", []) if len(pl) >= 2]
        if vis_segs:
            self.ax.add_collection(LineCollection(vis_segs, colors="#222222", linewidths=lw_vis, zorder=4))
        if out_segs:
            self.ax.add_collection(LineCollection(out_segs, colors="#0A0A0A", linewidths=lw_out, zorder=5))
        self._svg_vis.extend([[(x + ox, y + oy) for x, y in pl] for pl in hlr.get("visible", []) if len(pl) >= 2])
        self._svg_out.extend([[(x + ox, y + oy) for x, y in pl] for pl in hlr.get("outline", []) if len(pl) >= 2])

    def draw_section_polys(self, hatch_polys: Sequence[Tuple[List[Point2D], str, str, str]], offset: Point2D = (0.0, 0.0), lw: float = 0.6) -> None:
        ox, oy = offset
        for pts, mh, _, _ in hatch_polys:
            shifted = [(x + ox, y + oy) for x, y in pts]
            self.poly(shifted, lw=lw, color="#0A0A0A", fc="#FFFFFF", hatch=mh, zorder=4)

    def flush_svg(self) -> None:
        if self._svg_vis or self._svg_out:
            self.sheet.svg.draw_hlr_view(
                self.vx, self.vy, self.vw, self.vh, "", "",
                polylines_visible=self._svg_vis,
                polylines_outline=self._svg_out,
                centerlines=self._svg_ctr,
                bbox=(self.xmin, self.ymin, self.xmax, self.ymax),
                pad_frac=0.14,
            )


def _draw_enlarged_tooth_inset(
    p: Panel,
    cx: float,
    cy: float,
    z: int,
    m: float,
    scale: float,
    label: str,
) -> None:
    """Draw a 3-tooth enlarged involute profile inset inside panel coordinates."""
    info = mdp.enlarged_tooth_profile(z, m, n_teeth=3, samples_per_flank=10)
    sp = info["spec"]
    r_p = 0.5 * sp["d_pitch"]
    r_b = 0.5 * sp["d_base"]
    r_a = 0.5 * sp["d_tip"]
    r_f = 0.5 * sp["d_root"]

    def mp(pt: Point2D) -> Point2D:
        return (cx + pt[0] * scale, cy + (pt[1] - r_p) * scale)

    # Frame subtle box (note: model +Y is UP!)
    bw = 3.2 * math.pi * m * scale
    bh = (r_a - r_f + 1.5 * m) * scale
    p.poly([(cx - 0.62 * bw, cy - 0.78 * bh), (cx + 0.62 * bw, cy - 0.78 * bh), (cx + 0.62 * bw, cy + 0.78 * bh), (cx - 0.62 * bw, cy + 0.78 * bh), (cx - 0.62 * bw, cy - 0.78 * bh)],
           lw=0.45, color="#555555", fc="#FFFFFF", zorder=6)

    # Reference arcs
    p.poly([mp(q) for q in info["pitch_arc"]], lw=0.4, color="#222222", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=7)
    p.poly([mp(q) for q in info["base_arc"]], lw=0.32, color="#666666", ls=":", zorder=7)
    p.poly([mp(q) for q in info["tip_arc"]], lw=0.3, color="#888888", ls="--", zorder=7)
    p.poly([mp(q) for q in info["root_arc"]], lw=0.3, color="#888888", ls="--", zorder=7)
    # Tooth profile
    p.poly([mp(q) for q in info["tooth_poly"]], lw=0.88, color="#0A0A0A", zorder=8)
    tc = p.tx(cx, cy + 0.64 * bh)
    p.ax.text(tc[0], tc[1], label, ha="center", va="center", fontsize=4.1, fontweight="bold", color="#0A0A0A",
              bbox=dict(fc="#FFFFFF", ec="none", pad=0.25), zorder=9, family="DejaVu Sans")
    tx_bot = p.tx(cx, cy - 0.60 * bh)
    p.ax.text(tx_bot[0], tx_bot[1], f"α=20°  m={m:.2f}  p={math.pi*m:.2f}  da={sp['d_tip']:.2f}  df={sp['d_root']:.2f}",
              ha="center", va="center", fontsize=3.6, color="#333333",
              bbox=dict(fc="#FFFFFF", ec="none", pad=0.25), zorder=9, family="DejaVu Sans")


def _draw_iso4762_block(p: Panel, x0: float, y0: float, size: str, length: float, qty_note: str) -> None:
    """Draw ISO 6410 elevation (half-sectioned head), head end-view, and 3/4 thread end-view."""
    v = mdp.iso4762_shcs_views(size, length)
    sp = v["spec"]
    def off(pts: Sequence[Point2D], dx: float = x0, dy: float = y0) -> List[Point2D]:
        return [(x + dx, y + dy) for x, y in pts]

    # Centerline
    p.line((x0 - sp["k"] - 2.0, y0), (x0 + length + 2.2, y0), lw=0.32, color="#555555", ls=(0, (6, 2, 1, 2)), zorder=2)
    # Head outline + half-section hex socket
    p.poly(off(v["head_outline"]), lw=0.78, fc="#FFFFFF", zorder=4)
    p.poly(off(v["socket_profile"]), lw=0.52, color="#0A0A0A", fc="#E8E8E8", hatch="///", zorder=5)
    # Shank outline + ISO 6410 thin minor-diameter lines
    p.poly(off(v["shank_outline"]), lw=0.78, fc="#FFFFFF", zorder=4)
    for ml in v["thread_minor_lines"]:
        p.line((ml[0][0] + x0, ml[0][1] + y0), (ml[1][0] + x0, ml[1][1] + y0), lw=0.34, color="#222222", zorder=5)
    p.line((v["thread_end_line"][0][0] + x0, v["thread_end_line"][0][1] + y0), (v["thread_end_line"][1][0] + x0, v["thread_end_line"][1][1] + y0), lw=0.38, zorder=5)
    p.line((v["runout_line"][0][0] + x0, v["runout_line"][0][1] + y0), (v["runout_line"][1][0] + x0, v["runout_line"][1][1] + y0), lw=0.34, zorder=5)

    # Head end-view (left of head)
    hx = x0 - sp["k"] - sp["dk"] * 0.95 - 3.0
    p.centerline_cross(hx, y0, sp["dk"] * 0.72)
    p.circle(hx, y0, v["head_end_radius"], lw=0.75, fc="#FFFFFF", zorder=4)
    p.poly(off(v["hex_poly"], hx, y0), lw=0.58, fc="#F0F0F0", zorder=5)

    # Thread end-view with ISO 6410 3/4 thin circle (right of shank)
    ex = x0 + length + sp["d"] * 0.95 + 3.5
    p.centerline_cross(ex, y0, sp["d"] * 0.85)
    p.circle(ex, y0, v["thread_end_outer_r"], lw=0.75, fc="#FFFFFF", zorder=4)
    p.poly(off(v["thread_end_3q_arc"], ex, y0), lw=0.34, color="#222222", zorder=5)

    # Dimension & label (place cleanly BELOW screw since +Y is UP)
    lbl_pos = p.tx(x0 + 0.5 * length, y0 - sp["dk"] * 0.64 - 2.3)
    p.ax.text(lbl_pos[0], lbl_pos[1], f"ISO 4762 {size}×{int(length)} ({qty_note})  |  dk={sp['dk']:.1f}  k={sp['k']:.1f}  s={sp['s']:.1f}  t={sp['t']:.1f}  d3={sp['d3']:.2f}  P={sp['P']:.2f}",
              ha="center", va="center", fontsize=4.15, fontweight="bold", color="#0A0A0A",
              bbox=dict(fc="#FFFFFF", ec="none", pad=0.3), family="DejaVu Sans", zorder=9)


def _draw_deep_groove_panel(
    p: Panel,
    id_mm: float,
    od_mm: float,
    w_mm: float,
    shield: str,
    title_spec: str,
    shaft_fit: str,
    housing_fit: str,
) -> None:
    sec = mdp.deep_groove_bearing_section(id_mm, od_mm, w_mm, shield_type=shield)
    ro = 0.5 * od_mm
    ri = 0.5 * id_mm
    # Left: Front elevation (centered at x = -ro*1.35)
    fx = -ro * 1.15
    p.centerline_cross(fx, 0.0, ro * 1.22)
    p.circle(fx, 0.0, ro, lw=0.85, fc="#FFFFFF", zorder=4)
    p.circle(fx, 0.0, ro - (ro - ri) * 0.24, lw=0.5, zorder=5)
    p.circle(fx, 0.0, ri + (ro - ri) * 0.24, lw=0.5, zorder=5)
    p.circle(fx, 0.0, ri, lw=0.85, fc="#FFFFFF", zorder=6)
    p.circle(fx, 0.0, sec["r_pitch"], lw=0.35, color="#555555", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    # Show ball count around pitch circle
    n_balls = 9 if id_mm < 20 else 12
    for k in range(n_balls):
        a = 2.0 * math.pi * k / n_balls
        p.circle(fx + sec["r_pitch"] * math.cos(a), sec["r_pitch"] * math.sin(a), 0.5 * sec["ball_d"] * 0.88, lw=0.42, fc="#F5F5F5", zorder=5)
    p.dim_h(fx - ro, fx + ro, ro, ro + ro * 0.28, f"OD Ø{od_mm:.0f} {housing_fit}")
    p.dim_h(fx - ri, fx + ri, -ri, -ro - ro * 0.24, f"ID Ø{id_mm:.0f} {shaft_fit}")

    # Right: Enlarged Hatched Cross-Section (scale 2.2x around sx)
    sc_s = 2.15 if od_mm < 30 else 1.55
    sx = ro * 1.25
    p.line((sx - w_mm * sc_s * 0.9, 0.0), (sx + w_mm * sc_s * 0.9, 0.0), lw=0.35, color="#555555", ls=(0, (6, 2, 1, 2)), zorder=2)

    def m_sec(pt: Point2D) -> Point2D:
        return (sx + pt[0] * sc_s, pt[1] * sc_s)

    for half_key, hatch_o, hatch_i in [("upper", "////", "\\\\\\\\"), ("lower", "////", "\\\\\\\\")]:
        h = sec[half_key]
        p.poly([m_sec(q) for q in h["outer_race"]], lw=0.72, fc="#FFFFFF", hatch=hatch_o, zorder=4)
        p.poly([m_sec(q) for q in h["inner_race"]], lw=0.72, fc="#FFFFFF", hatch=hatch_i, zorder=4)
        bc = m_sec(h["ball_center"])
        p.circle(bc[0], bc[1], h["ball_radius"] * sc_s, lw=0.75, fc="#FFFFFF", zorder=6)
        for sh_poly in h["shields"]:
            fc_sh = "#333333" if shield == "2RS" else "#CCCCCC"
            p.poly([m_sec(q) for q in sh_poly], lw=0.45, color="#0A0A0A", fc=fc_sh, zorder=5)

    p.dim_h(sx - 0.5 * w_mm * sc_s, sx + 0.5 * w_mm * sc_s, -ro * sc_s, -ro * sc_s - 4.2, f"B={w_mm:.1f} mm")
    p.callout(m_sec((0.0, sec["r_pitch"] + 0.5 * sec["ball_d"])), (sx + w_mm * sc_s * 0.95, ro * sc_s * 0.72), f"SUJ2 Ball\nØ{sec['ball_d']:.2f}", fs=4.2)
    p.callout(m_sec((0.5 * w_mm - 0.4, sec["r_pitch"])), (sx + w_mm * sc_s * 0.95, -ro * sc_s * 0.25), f"Dual {shield}\n{'NBR Seal' if shield == '2RS' else 'Steel Shield'}", fs=4.2)
    lbl_pos = p.tx(sx, ro * sc_s + 5.8)
    p.ax.text(lbl_pos[0], lbl_pos[1], f"{title_spec} — ENLARGED SECTION ({sc_s:.1f}:1)", ha="center", va="center", fontsize=4.3, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=9)
    p.flush_svg()


def _draw_crb_panel(
    p: Panel,
    id_mm: float,
    od_mm: float,
    w_mm: float,
    n_rollers: int,
    title_spec: str,
    pcd_mount_mm: Optional[float] = None,
    hlr_front: Optional[Dict[str, List[Polyline]]] = None,
) -> None:
    cb = mdp.crossed_roller_bearing_section(id_mm, od_mm, w_mm, n_rollers=n_rollers, pcd_mount_mm=pcd_mount_mm)
    ro = 0.5 * od_mm
    ri = 0.5 * id_mm
    fx = -ro * 1.15
    if hlr_front:
        p.draw_hlr(hlr_front, offset=(fx, 0.0), lw_vis=0.32, lw_out=0.72)
        p.centerline_cross(fx, 0.0, ro * 1.16)
    else:
        p.centerline_cross(fx, 0.0, ro * 1.16)
        p.circle(fx, 0.0, ro, lw=0.85, fc="#FFFFFF", zorder=4)
        p.circle(fx, 0.0, ri, lw=0.85, fc="#FFFFFF", zorder=6)
        p.circle(fx, 0.0, cb["r_pitch"], lw=0.35, color="#555555", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
        for r_item in cb["front_rollers"]:
            shifted = [(x + fx, y) for x, y in r_item["poly"]]
            fc = "#E8E8E8" if r_item["orientation"] == "radial_45" else "#FFFFFF"
            p.poly(shifted, lw=0.45, fc=fc, zorder=5)
    p.dim_h(fx - ro, fx + ro, ro, ro + ro * 0.22, f"OD Ø{od_mm:.1f}")
    p.dim_h(fx - ri, fx + ri, -ri, -ro - ro * 0.20, f"ID Ø{id_mm:.1f}")

    # Right: Enlarged V-Groove Cross-Section (upper +45°, lower -45°)
    sc_s = 1.65 if od_mm > 60 else 2.25
    sx = ro * 1.10
    p.line((sx - w_mm * sc_s * 1.35, 0.0), (sx + w_mm * sc_s * 1.35, 0.0), lw=0.35, color="#555555", ls=(0, (6, 2, 1, 2)), zorder=2)

    def m_sec(pt: Point2D) -> Point2D:
        return (sx + pt[0] * sc_s, pt[1] * sc_s)

    for half_key in ("upper", "lower"):
        h = cb[half_key]
        p.poly([m_sec(q) for q in h["outer_left"]], lw=0.72, fc="#FFFFFF", hatch="////", zorder=4)
        p.poly([m_sec(q) for q in h["outer_right"]], lw=0.72, fc="#FFFFFF", hatch="////", zorder=4)
        p.poly([m_sec(q) for q in h["inner_race"]], lw=0.72, fc="#FFFFFF", hatch="\\\\\\\\", zorder=4)
        p.poly([m_sec(q) for q in h["roller"]], lw=0.82, fc="#E4E4E4", zorder=6)

    p.dim_h(sx - 0.5 * w_mm * sc_s, sx + 0.5 * w_mm * sc_s, -ro * sc_s, -ro * sc_s - ro * 0.22, f"B={w_mm:.1f}")
    p.callout(m_sec((0.0, cb["r_pitch"])), (sx + w_mm * sc_s * 1.45, cb["r_pitch"] * sc_s * 0.92), "+45° Crossed\nRoller", fs=4.1)
    p.callout(m_sec((0.0, -cb["r_pitch"])), (sx + w_mm * sc_s * 1.45, -cb["r_pitch"] * sc_s * 0.92), "-45° V-Groove\n90° Race", fs=4.1)
    p.callout(m_sec((0.25 * w_mm, ro - 0.5)), (sx - w_mm * sc_s * 1.45, ro * sc_s * 0.95), "Split Outer\nRing (P5)", fs=4.1, ha="right")
    lbl_pos = p.tx(sx, ro * sc_s + ro * 0.30)
    p.ax.text(lbl_pos[0], lbl_pos[1], f"{title_spec} — V-GROOVE SECTION ({sc_s:.1f}:1)", ha="center", va="center", fontsize=4.2, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=9)
    p.flush_svg()


# =============================================================================
# 1. Load Real Labeled B-Rep Solids (Zero Side-Effects)
# =============================================================================

def load_gaitlite_solids() -> List[Any]:
    print("Loading GaitLite-W1 B-Rep solids via runpy...")
    ns = runpy.run_path(str(GL_SCRIPT))
    return list(ns["solids"])


def load_exo_qdd_solids() -> List[Any]:
    print("Loading 12-DOF ASM-200A QDD B-Rep solids via runpy...")
    ns = runpy.run_path(str(EXO_SCRIPT))
    return list(ns["solids"])


# =============================================================================
# 2. GaitLite-W1 Sheets 5 & 6
# =============================================================================

def build_gaitlite_sheet5(gl_solids: List[Any], pdf: PdfPages) -> None:
    print("Generating GW1-MOT-501 (Motor Internals & Involute Gears)...")
    sheet = MplIsoSheet(
        project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
        title="MOTOR INTERNALS & INVOLUTE GEARS",
        subtitle="12-slot stator · 14-pole N52SH rotor · DIN 3960 m=0.90 planetary stage (Z=18/12/42)",
        drawing_no="GW1-MOT-501",
        scale="2:1 / 5:1",
        sheet_no="5 of 6",
        rev="B",
        status="PROTOTYPE — FOR DFM / RFQ REVIEW",
        origin="OCCT HLR + Exact DIN 3960 Involute Math",
    )

    stator_s = [s for s in gl_solids if any(k in s.label for k in ("LW_202_Stator_Laminations_R", "LW_203_Copper_Coil_R_"))]
    rotor_s = [s for s in gl_solids if any(k in s.label for k in ("LW_204_Rotor_Bell_Shaft_R", "LW_204B_N52SH_Magnet_R_", "LW_204D_AS5047P_Encoder_PCB_R", "LW_204E_Encoder_Magnet_R"))]

    # Panel 1: Stator + Copper Coils (OCCT HLR axial YZ + section)
    p1 = Panel(sheet, 22, 22, 256, 200, "LW-202 + LW-203 · 12-SLOT STATOR & COILS", "M270-35A 0.35 mm Lamination · AWG21 R_ph=0.14 Ω · True OCCT HLR", (-36, -34, 78, 36))
    hlr_st = project_hlr(stator_s, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), defl=0.35)
    p1.draw_hlr(hlr_st, offset=(0.0, 0.0), lw_vis=0.35, lw_out=0.78)
    p1.centerline_cross(0.0, 0.0, 32.0)
    p1.dim_h(-27.0, 27.0, 27.0, 31.8, "Ø54.0 g6")
    p1.dim_h(-17.0, 17.0, -17.0, -30.5, "ID Ø34.0")
    # Axial stack schematic section (right side x=42..50)
    p1.line((36.0, 0.0), (62.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p1.rect_hatch(44.0, 17.0, 52.0, 27.0, hatch="////", lw=0.7)
    p1.rect_hatch(44.0, -27.0, 52.0, -17.0, hatch="////", lw=0.7)
    p1.rect_hatch(43.2, 19.0, 52.8, 25.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p1.rect_hatch(43.2, -25.0, 52.8, -19.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p1.dim_h(44.0, 52.0, 27.0, 31.8, "8.0 Stack")
    p1.callout((52.8, 22.0), (60.0, 25.5), "12× Cu Coils\n(Class H)", fs=4.0)
    p1.flush_svg()

    # Panel 2: Rotor Bell + 14× N52SH Magnets + AS5047P Encoder (OCCT HLR)
    p2 = Panel(sheet, 290, 22, 256, 200, "LW-204 / 204B / 204D / 204E · ROTOR & ENCODER", "4140 HT 38 HRC · 14-Pole N52SH · 0.60 mm Airgap · AS5047P", (-24, -24, 62, 24))
    hlr_rt = project_hlr(rotor_s, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), defl=0.35)
    p2.draw_hlr(hlr_rt, offset=(0.0, 0.0), lw_vis=0.35, lw_out=0.78)
    p2.centerline_cross(0.0, 0.0, 19.5)
    p2.dim_h(-16.4, 16.4, 16.4, 20.6, "Ø32.8 Mag OD")
    p2.dim_h(-7.5, 7.5, -7.5, -20.0, "Ø15 k6 Shaft")
    # Axial stepped shaft + bell + magnets + encoder schematic (x=28..56)
    p2.line((25.0, 0.0), (58.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p2.rect_hatch(30.0, -10.2, 31.2, 10.2, hatch="...", lw=0.55)  # PCB
    p2.rect_hatch(31.2, -3.0, 32.7, 3.0, hatch="////", lw=0.55, fc="#E8E8E8")  # enc magnet
    p2.rect_hatch(32.7, -7.5, 42.7, 7.5, hatch="\\\\\\\\", lw=0.7)  # Ø15 journal
    p2.rect_hatch(42.7, -6.0, 48.2, 6.0, hatch="\\\\\\\\", lw=0.7)  # Ø12 sun journal
    p2.rect_hatch(41.2, 7.5, 42.7, 14.6, hatch="\\\\\\\\", lw=0.6)
    p2.rect_hatch(41.2, -14.6, 42.7, -7.5, hatch="\\\\\\\\", lw=0.6)
    p2.rect_hatch(34.5, 12.5, 41.2, 14.6, hatch="\\\\\\\\", lw=0.6)
    p2.rect_hatch(34.5, -14.6, 41.2, -12.5, hatch="\\\\\\\\", lw=0.6)
    p2.rect_hatch(34.7, 14.6, 40.7, 16.4, hatch="xxxx", lw=0.55, fc="#DCDCDC")
    p2.rect_hatch(34.7, -16.4, 40.7, -14.6, hatch="xxxx", lw=0.55, fc="#DCDCDC")
    p2.callout((30.6, 10.2), (28.5, 18.0), "AS5047P\nPCB", fs=3.8, ha="center")
    p2.callout((37.7, 16.4), (44.0, 19.2), "14× N52SH\n(0.6 gap)", fs=3.8)
    p2.dim_h(32.7, 48.2, -16.4, -20.2, "L=15.5")
    p2.flush_svg()

    # Panel 3: Meshed Planetary Stage + 5:1 Tooth Profile Inset
    p3 = Panel(sheet, 558, 22, 260, 200, "MESHED PLANETARY STAGE (3.33:1)", "m=0.90 · Z_s=18 / Z_p=12 / Z_r=42 · R_pc=13.50 mm + 5:1 Tooth Detail", (-32, -32, 66, 32))
    m_g, zs, zp, zr = 0.90, 18, 12, 42
    r_pc = 0.5 * m_g * (zs + zp)
    # Ring gear outer & internal teeth
    p3.circle(0.0, 0.0, 27.0, lw=0.85, fc="#FFFFFF", zorder=3)
    p3.poly(mdp.involute_gear_profile(zr, m_g, internal=True, samples_per_flank=5), lw=0.68, fc="#FFFFFF", zorder=4)
    p3.circle(0.0, 0.0, 0.5 * m_g * zr, lw=0.35, color="#555555", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    # Sun gear
    p3.poly(mdp.involute_gear_profile(zs, m_g, internal=False, samples_per_flank=5), lw=0.68, fc="#F3F3F3", zorder=5)
    p3.circle(0.0, 0.0, 6.0, lw=0.65, fc="#FFFFFF", zorder=6)
    p3.circle(0.0, 0.0, 0.5 * m_g * zs, lw=0.35, color="#555555", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=6)
    # 3 Planet gears
    for k in range(3):
        ang = math.radians(k * 120.0)
        cx, cy = r_pc * math.cos(ang), r_pc * math.sin(ang)
        pl_pts = mdp.involute_gear_profile(zp, m_g, internal=False, samples_per_flank=5, rot_deg=k * 120.0 + 15.0)
        p3.poly([(x + cx, y + cy) for x, y in pl_pts], lw=0.65, fc="#EAEAEA", zorder=5)
        p3.circle(cx, cy, 3.0, lw=0.55, fc="#FFFFFF", zorder=6)
        p3.circle(cx, cy, 0.5 * m_g * zp, lw=0.3, color="#555555", ls=(0, (4, 1.5, 0.8, 1.5)), zorder=6)
    p3.circle(0.0, 0.0, r_pc, lw=0.38, color="#333333", ls=(0, (6, 2, 1, 2)), zorder=6)
    p3.centerline_cross(0.0, 0.0, 29.0)
    p3.dim_h(-r_pc, r_pc, -27.0, -30.0, "PCD 27.00")
    _draw_enlarged_tooth_inset(p3, 47.0, 1.0, zs, m_g, scale=3.1, label="SUN Z=18 · 5:1 TOOTH DETAIL")
    p3.flush_svg()

    # Panel 4: LW-206 Sun Gear (Z=18)
    p4 = Panel(sheet, 22, 232, 256, 200, "LW-206 · SUN GEAR (Z=18, m=0.90)", "20MnCr5 Carburized 60 HRC · DIN 6 · Ø12 H7 Bore · 5.0 mm Face", (-14, -14, 30, 14))
    sp_s = mdp.gear_geometry_spec(zs, m_g)
    p4.poly(mdp.involute_gear_profile(zs, m_g, samples_per_flank=7), lw=0.82, fc="#FFFFFF", zorder=4)
    p4.circle(0.0, 0.0, 0.5 * sp_s["d_pitch"], lw=0.38, color="#444444", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    p4.circle(0.0, 0.0, 6.0, lw=0.78, fc="#FFFFFF", zorder=6)
    p4.centerline_cross(0.0, 0.0, 11.2)
    p4.dim_h(-0.5 * sp_s["d_tip"], 0.5 * sp_s["d_tip"], 9.0, 11.8, f"da Ø{sp_s['d_tip']:.2f}")
    p4.dim_h(-6.0, 6.0, -6.0, -11.5, "Ø12 H7")
    # Axial section
    p4.line((13.0, 0.0), (26.5, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p4.rect_hatch(17.0, 6.0, 22.0, 0.5 * sp_s["d_root"], hatch="\\\\\\\\", lw=0.7)
    p4.rect_hatch(17.0, -0.5 * sp_s["d_root"], 22.0, -6.0, hatch="\\\\\\\\", lw=0.7)
    p4.rect_hatch(17.0, 0.5 * sp_s["d_root"], 22.0, 0.5 * sp_s["d_tip"], hatch="", lw=0.65, fc="#FFFFFF")
    p4.rect_hatch(17.0, -0.5 * sp_s["d_tip"], 22.0, -0.5 * sp_s["d_root"], hatch="", lw=0.65, fc="#FFFFFF")
    p4.dim_h(17.0, 22.0, 0.5 * sp_s["d_tip"], 11.8, "b=5.0")
    p4.flush_svg()

    # Panel 5: LW-207 Planet Gear (Z=12)
    p5 = Panel(sheet, 290, 232, 256, 200, "LW-207 · PLANET GEAR (Z=12, m=0.90, ×3/pod)", "20MnCr5 Carburized 60 HRC · DIN 6 · Ø6 H7 Bore · 4.6 mm Face", (-11, -11, 23, 11))
    sp_p = mdp.gear_geometry_spec(zp, m_g)
    p5.poly(mdp.involute_gear_profile(zp, m_g, samples_per_flank=7), lw=0.82, fc="#FFFFFF", zorder=4)
    p5.circle(0.0, 0.0, 0.5 * sp_p["d_pitch"], lw=0.38, color="#444444", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    p5.circle(0.0, 0.0, 3.0, lw=0.78, fc="#FFFFFF", zorder=6)
    p5.centerline_cross(0.0, 0.0, 8.2)
    p5.dim_h(-0.5 * sp_p["d_tip"], 0.5 * sp_p["d_tip"], 6.3, 8.8, f"da Ø{sp_p['d_tip']:.2f}")
    p5.dim_h(-3.0, 3.0, -3.0, -8.5, "Ø6 H7")
    p5.line((10.0, 0.0), (20.5, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p5.rect_hatch(12.8, 3.0, 17.4, 0.5 * sp_p["d_root"], hatch="\\\\\\\\", lw=0.7)
    p5.rect_hatch(12.8, -0.5 * sp_p["d_root"], 17.4, -3.0, hatch="\\\\\\\\", lw=0.7)
    p5.rect_hatch(12.8, 0.5 * sp_p["d_root"], 17.4, 0.5 * sp_p["d_tip"], hatch="", lw=0.65, fc="#FFFFFF")
    p5.rect_hatch(12.8, -0.5 * sp_p["d_tip"], 17.4, -0.5 * sp_p["d_root"], hatch="", lw=0.65, fc="#FFFFFF")
    p5.dim_h(12.8, 17.4, 0.5 * sp_p["d_tip"], 8.8, "b=4.6")
    p5.flush_svg()

    # Panel 6: LW-205 Internal Ring Gear (Z=42)
    p6 = Panel(sheet, 558, 232, 260, 200, "LW-205 · INTERNAL RING GEAR (Z=42, m=0.90)", "42CrMo4 Nitride 58 HRC · DIN 6 · Ø54 g6 OD · 5.0 mm Face", (-32, -32, 58, 32))
    sp_r = mdp.gear_geometry_spec(zr, m_g, internal=True)
    p6.circle(0.0, 0.0, 27.0, lw=0.88, fc="#FFFFFF", zorder=3)
    p6.poly(mdp.involute_gear_profile(zr, m_g, internal=True, samples_per_flank=6), lw=0.72, fc="#FFFFFF", zorder=4)
    p6.circle(0.0, 0.0, 0.5 * sp_r["d_pitch"], lw=0.38, color="#444444", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    p6.centerline_cross(0.0, 0.0, 30.0)
    p6.dim_h(-27.0, 27.0, 27.0, 30.2, "OD Ø54.0 g6")
    p6.dim_h(-0.5 * sp_r["d_tip"], 0.5 * sp_r["d_tip"], -18.0, -30.0, f"da Ø{sp_r['d_tip']:.2f}")
    p6.line((32.0, 0.0), (54.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p6.rect_hatch(39.0, 0.5 * sp_r["d_root"], 44.0, 27.0, hatch="\\\\\\\\", lw=0.7)
    p6.rect_hatch(39.0, -27.0, 44.0, -0.5 * sp_r["d_root"], hatch="\\\\\\\\", lw=0.7)
    p6.rect_hatch(39.0, 0.5 * sp_r["d_tip"], 44.0, 0.5 * sp_r["d_root"], hatch="", lw=0.65, fc="#FFFFFF")
    p6.rect_hatch(39.0, -0.5 * sp_r["d_root"], 44.0, -0.5 * sp_r["d_tip"], hatch="", lw=0.65, fc="#FFFFFF")
    p6.dim_h(39.0, 44.0, 27.0, 30.2, "b=5.0")
    p6.flush_svg()

    # Tables (bottom-left)
    sheet.draw_table(
        22, 448,
        [34, 24, 24, 28, 30, 30, 30, 38, 60],
        "DIN 3960 / ISO 1328 PLANETARY GEAR DATA (m=0.90, α=20°, Zs+2Zp=Zr → 18+24=42)",
        ["Part", "Z", "m", "d (mm)", "da (mm)", "df (mm)", "b (mm)", "Bore / OD", "Material & Heat Treat"],
        [
            ["LW-206 Sun", "18", "0.90", f"{sp_s['d_pitch']:.2f}", f"{sp_s['d_tip']:.2f}", f"{sp_s['d_root']:.2f}", "5.0", "Ø12 H7", "20MnCr5 Carburized 60 HRC"],
            ["LW-207 Planet ×3", "12", "0.90", f"{sp_p['d_pitch']:.2f}", f"{sp_p['d_tip']:.2f}", f"{sp_p['d_root']:.2f}", "4.6", "Ø6 H7", "20MnCr5 Carburized 60 HRC"],
            ["LW-205 Ring", "42", "0.90", f"{sp_r['d_pitch']:.2f}", f"{sp_r['d_tip']:.2f}", f"{sp_r['d_root']:.2f}", "5.0", "Ø54 g6 OD", "42CrMo4 Nitride 58 HRC"],
        ],
        row_h=6.2, fs=4.7,
    )
    sheet.draw_notes(
        336, 448, 282,
        "MOTOR ELECTROMAGNETIC & GEAR MANUFACTURING NOTES",
        [
            "Stator LW-202: M270-35A silicon steel 0.35 mm, epoxy slot liner, laser-cut bonded stack.",
            "Windings LW-203: AWG21 Class H 200 °C varnish, 12-slot concentrated, R_ph = 0.14 Ω ±5%.",
            "Magnets LW-204B: 14× N52SH sintered NdFeB (150 °C rated), alternating N-S, 0.60 mm airgap.",
            "Planetary ratio i = 1 + Z_r/Z_s = 1 + 42/18 = 3.33:1 (carrier PCD 27.00 mm, MoS2 grease 0.3 g).",
            "AS5047P encoder magnet LW-204E diametric Ø6×2.5, concentricity ≤ 0.10 mm, runout < 0.05 mm.",
        ],
        lh=5.3, fs=4.6,
    )
    sheet.draw_title_block(revisions=[
        ("B", "2026-12-26", "Add Sheet 5: OCCT HLR motor internals & DIN 3960 involute gears", "Review"),
    ], w=192.0)

    png_out = GL_DRAW_DIR / "GW1_Sheet5_Motor_Gears.png"
    svg_out = GL_DRAW_DIR / "GW1_Sheet5_Motor_Gears.svg"
    sheet.save(png_out, svg_out, pdf=pdf)
    shutil.copy2(png_out, REPO_ASSETS / "gaitlite_iso_sheet5_motor_gears.png")


def build_gaitlite_sheet6(pdf: PdfPages) -> None:
    print("Generating GW1-BRG-601 (Bearings & ISO 4762 Fasteners)...")
    sheet = MplIsoSheet(
        project="GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
        title="BEARINGS & ISO 4762 FASTENERS",
        subtitle="6802ZZ ball · RU42 crossed-roller V-groove · ISO 6410 M2.5–M4 SHCS · joint stack-up",
        drawing_no="GW1-BRG-601",
        scale="3:1 / 4:1",
        sheet_no="6 of 6",
        rev="B",
        status="PROTOTYPE — FOR DFM / RFQ REVIEW",
        origin="ISO 286 / ISO 4762 / ISO 6410 Detail Engine",
    )

    p1 = Panel(sheet, 22, 22, 392, 200, "LW-204C · 6802ZZ DEEP-GROOVE BALL BEARING", "15×24×5 mm · ABEC-5 (ISO P5) · SUJ2 52100 · Dual Metal Shields", (-32, -32, 36, 32))
    _draw_deep_groove_panel(p1, 15.0, 24.0, 5.0, "ZZ", "6802ZZ", "k6", "H7")

    p2 = Panel(sheet, 426, 22, 392, 200, "LW-209 · RU42-CLASS CROSSED-ROLLER BEARING", "38.4×54×4 mm · P5 · ±45° V-Groove · Runout < 0.005 mm", (-68, -68, 76, 68))
    _draw_crb_panel(p2, 38.4, 54.0, 4.0, 16, "RU42-CLASS", pcd_mount_mm=46.0)

    # Panel 3: ISO 4762 Fasteners (M2.5, M3, M4)
    p3 = Panel(sheet, 22, 232, 392, 200, "ISO 4762 / DIN 912 SOCKET HEAD CAP SCREWS (ISO 6410)", "Half-section hex socket (dk, k, s, t) · thin minor line d3 · 3/4 thread circle", (-16, -24, 30, 24))
    _draw_iso4762_block(p3, -1.0, 13.5, "M2.5", 6.0, "FST-M25 ×4 · 0.5 N·m")
    _draw_iso4762_block(p3, -1.0, 0.0, "M3", 10.0, "FST-M3A/B ×44 · 1.2–1.5 N·m")
    _draw_iso4762_block(p3, -1.0, -14.5, "M4", 14.0, "FST-M4 ×14 · 3.0 N·m")
    p3.flush_svg()

    # Panel 4: Bolted Joint & Galvanic / Brass Insert Stack-Up (2:1)
    p4 = Panel(sheet, 426, 232, 392, 200, "BOLTED JOINT, GALVANIC & BRASS INSERT STACK-UP", "2:1 Section · ≥2.0D Al 7075 engagement · G10/GFRP barrier · Heat-set boss", (-20, -16, 46, 16))
    # Left half: M3 12.9 in Al 7075 + G10 sleeve + CFRP
    p4.rect_hatch(-15, -4, 8, 4, hatch="////", lw=0.7)          # Al 7075 clamp
    p4.rect_hatch(-15, 4, 8, 5.2, hatch="...", lw=0.55, fc="#E8E8E8")  # G10 0.5mm scaled visual
    p4.rect_hatch(-15, 5.2, 8, 10.0, hatch="xxxx", lw=0.65)     # CFRP wall
    p4.rect_hatch(-6.5, -9.0, -0.5, -4.0, hatch="", lw=0.78, fc="#FFFFFF")  # M3 head
    p4.rect_hatch(-5.0, -4.0, -2.0, 9.0, hatch="", lw=0.75, fc="#F0F0F0")   # M3 shank
    p4.line((-4.4, -4.0), (-4.4, 9.0), lw=0.32, zorder=6)
    p4.line((-2.6, -4.0), (-2.6, 9.0), lw=0.32, zorder=6)
    p4.callout((-10, 4.6), (-19, 12.8), "G10/GFRP 0.5 mm\nGalvanic Barrier", fs=4.0, ha="left")
    p4.callout((-2.0, 0.5), (10.0, -11.5), "M3 12.9 + Loctite 243\n≥2.0D in Al 7075", fs=4.0, ha="center")
    # Right half: M3 brass heat-set insert in PC/ABS clamshell
    p4.rect_hatch(20, -2.0, 40, 10.0, hatch="//", lw=0.65)      # PC/ABS boss
    p4.rect_hatch(27.0, -2.0, 33.0, 4.5, hatch="\\\\\\\\", lw=0.65, fc="#DCDCDC")  # Brass insert
    p4.rect_hatch(27.2, -5.0, 32.8, -2.0, hatch="", lw=0.78, fc="#FFFFFF")  # M3 head
    p4.rect_hatch(28.5, -2.0, 31.5, 4.2, hatch="", lw=0.72, fc="#F5F5F5")   # M3 shank
    p4.callout((33.0, 1.5), (44.0, 8.5), "Brass Heat-Set\n230 °C (60s cool)", fs=4.0, ha="right")
    p4.callout((28.0, -3.5), (32.0, -11.5), "M3 A4-80 · 0.7–1.2 N·m\nUL 94 V-0 PC/ABS", fs=4.0, ha="center")
    p4.flush_svg()

    sheet.draw_table(
        22, 448,
        [32, 34, 24, 34, 34, 34, 48],
        "BEARING FITS & LUBRICATION SCHEDULE",
        ["Part No", "Bearing", "Qty", "Dimensions", "Shaft / Bore", "Precision", "Seal / Lube"],
        [
            ["LW-204C", "6802ZZ", "2", "15×24×5", "k6 / H7", "ABEC-5 (P5)", "ZZ Metal / Grease"],
            ["LW-209", "RU42-Class", "2", "38.4×54×4", "g6 / H7", "P5 (0.005 RO)", "Synthetic Grease"],
        ],
        row_h=6.2, fs=4.7,
    )
    sheet.draw_table(
        282, 448,
        [30, 32, 18, 28, 30, 30, 30, 30, 32, 76],
        "ISO 4762 FASTENER DIMENSION & TORQUE TABLE (62 SCREWS TOTAL)",
        ["Part No", "Thread", "Qty", "dk (mm)", "k (mm)", "s (mm)", "t (mm)", "d3 (mm)", "Torque", "Grade / Retention"],
        [
            ["FST-M25", "M2.5×6", "4", "4.5", "2.5", "2.0", "1.1", "1.95", "0.5 N·m", "A4-80 Passivated"],
            ["FST-M3A", "M3×8", "8", "5.5", "3.0", "2.5", "1.3", "2.39", "1.2 N·m", "A4-80 Shell/Belt"],
            ["FST-M3B", "M3×8/10", "36", "5.5", "3.0", "2.5", "1.3", "2.39", "1.5 N·m", "12.9 + Loctite 243"],
            ["FST-M4", "M4×10/14", "14", "7.0", "4.0", "3.0", "2.0", "3.14", "3.0 N·m", "12.9 + Loctite 243"],
        ],
        row_h=6.2, fs=4.7,
    )
    sheet.draw_title_block(revisions=[
        ("B", "2026-12-26", "Add Sheet 6: 6802ZZ/RU42 bearings & ISO 4762/6410 fasteners", "Review"),
    ], w=192.0)

    png_out = GL_DRAW_DIR / "GW1_Sheet6_Bearings_Fasteners.png"
    svg_out = GL_DRAW_DIR / "GW1_Sheet6_Bearings_Fasteners.svg"
    sheet.save(png_out, svg_out, pdf=pdf)
    shutil.copy2(png_out, REPO_ASSETS / "gaitlite_iso_sheet6_bearings_fasteners.png")


# =============================================================================
# 3. 12-DOF Clinical Exoskeleton Sheets 5 & 6 (Rev 7.3 — 23.00:1 Wolfrom / RB8016)
# =============================================================================

def build_exo_sheet5(exo_solids: List[Any], pdf: PdfPages) -> None:
    print("Generating EXO-MOT-501 (12-DOF Motor Internals, 48V Brake & 23.00:1 Wolfrom Gears)...")
    sheet = MplIsoSheet(
        project="12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
        title="ASM-200A MOTOR & WOLFROM GEARS",
        subtitle="18-slot stator · Halbach rotor · 48 V brake + QDD-225B cam · 23.00:1 Wolfrom (m=0.85)",
        drawing_no="EXO-MOT-501",
        scale="1:1 / 5:1",
        sheet_no="5 of 6",
        rev="7.3",
        date="2026-12-31",
        status="PROTOTYPE — FOR DFM / RFQ REVIEW",
        origin="Live Build123d HLR (ASM-200A) + DIN 3960 Involute",
    )

    stator_s = [s for s in exo_solids if any(k in s.label for k in ("QDD_217_Stator_Core_18Slot", "QDD_218_Stator_Coil_"))]
    rotor_s = [s for s in exo_solids if "QDD_220_Hollow_Rotor_Bell" in s.label]
    brake_s = [s for s in exo_solids if any(k in s.label for k in ("QDD_223_Brake_", "QDD_224_Brake_Friction_Disc", "QDD_225B_"))]

    # Panel 1: 18-Slot Stator & Coils
    p1 = Panel(sheet, 22, 22, 256, 200, "QDD-217 + QDD-218 · 18-SLOT STATOR & COILS", "OD Ø65.4 · ID Ø42.4 · 8.0 mm Core Stack · True OCCT HLR", (-38, -38, 78, 38))
    hlr_st = project_hlr(stator_s, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), defl=0.35)
    p1.draw_hlr(hlr_st, lw_vis=0.34, lw_out=0.78)
    p1.centerline_cross(0.0, 0.0, 35.5)
    p1.dim_h(-32.7, 32.7, 32.7, 36.2, "OD Ø65.4")
    p1.dim_h(-21.2, 21.2, -21.2, -35.5, "ID Ø42.4")
    p1.line((40.0, 0.0), (66.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p1.rect_hatch(48.0, 21.2, 56.0, 32.7, hatch="////", lw=0.7)
    p1.rect_hatch(48.0, -32.7, 56.0, -21.2, hatch="////", lw=0.7)
    p1.rect_hatch(48.4, 24.0, 55.6, 31.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p1.rect_hatch(48.4, -31.0, 55.6, -24.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p1.dim_h(48.0, 56.0, 32.7, 36.2, "8.0 Stack")
    p1.callout((55.6, 27.5), (61.5, 31.0), "18× Bobbin\nCu Coils", fs=4.0)
    p1.flush_svg()

    # Panel 2: Hollow Halbach Rotor Bell
    p2 = Panel(sheet, 290, 22, 256, 200, "QDD-220 + QDD-219 · HOLLOW HALBACH ROTOR", "OD Ø76.8 · Hollow Bore Ø26.4 mm · 20-Pole N52SH Halbach", (-44, -44, 86, 44))
    hlr_rt = project_hlr(rotor_s, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), defl=0.35)
    p2.draw_hlr(hlr_rt, lw_vis=0.36, lw_out=0.80)
    p2.centerline_cross(0.0, 0.0, 41.5)
    p2.dim_h(-38.4, 38.4, 38.4, 42.5, "OD Ø76.8")
    p2.dim_h(-13.2, 13.2, -13.2, -41.5, "Bore Ø26.4")
    p2.line((45.0, 0.0), (74.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p2.rect_hatch(52.0, 34.2, 61.6, 38.4, hatch="\\\\\\\\", lw=0.7)
    p2.rect_hatch(52.0, -38.4, 61.6, -34.2, hatch="\\\\\\\\", lw=0.7)
    p2.rect_hatch(60.8, 13.2, 61.6, 34.2, hatch="\\\\\\\\", lw=0.6)
    p2.rect_hatch(60.8, -34.2, 61.6, -13.2, hatch="\\\\\\\\", lw=0.6)
    p2.dim_h(52.0, 61.6, 38.4, 42.5, "9.6 Stack")
    p2.callout((56.8, -36.0), (65.0, -31.0), "Halbach\nN52SH Arcs", fs=3.9)
    p2.flush_svg()

    # Panel 3: 48 V PWM Failsafe Holding Brake + QDD-225B Manual Release Cam
    p3 = Panel(sheet, 558, 22, 260, 200, "QDD-223..225B · 48 V PWM HOLDING BRAKE", "Stator + Cu Coil + Friction Disc + Manual Release Cam", (-44, -76, 86, 44))
    hlr_bk = project_hlr(brake_s, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), defl=0.35)
    p3.draw_hlr(hlr_bk, lw_vis=0.35, lw_out=0.78)
    p3.centerline_cross(0.0, 0.0, 40.5)
    p3.dim_h(-37.5, 37.5, 37.5, 42.0, "Stator Ø75.0")
    p3.dim_h(-14.8, 14.8, -14.8, -43.5, "Disc ID Ø29.6")
    p3.callout((0.0, -67.0), (24.0, -68.0), "QDD-225B\nRelease Cam", fs=3.8)
    p3.line((45.0, 0.0), (74.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p3.rect_hatch(52.0, 16.5, 55.2, 37.5, hatch="////", lw=0.65)
    p3.rect_hatch(52.0, -37.5, 55.2, -16.5, hatch="////", lw=0.65)
    p3.rect_hatch(55.2, 21.0, 56.4, 34.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p3.rect_hatch(55.2, -34.0, 56.4, -21.0, hatch="xxxx", lw=0.45, fc="#EFEFEF")
    p3.rect_hatch(56.4, 14.8, 57.8, 36.0, hatch="\\\\\\\\", lw=0.6)
    p3.rect_hatch(56.4, -36.0, 57.8, -14.8, hatch="\\\\\\\\", lw=0.6)
    p3.callout((57.8, 25.0), (65.0, 29.0), "Friction Disc\n48 V PWM", fs=3.9)
    p3.dim_h(52.0, 57.8, 37.5, 42.0, "5.8 Thick")
    p3.flush_svg()

    # Exact 23.00:1 Compound Wolfrom (m=0.85): S1 Zs1=36, Zp1=18, Zr1=72; S2 Zp2=15, Zr2=69
    m_g, zs1, zp1, zr1, zp2, zr2 = 0.85, 36, 18, 72, 15, 69
    sp_s1 = mdp.gear_geometry_spec(zs1, m_g)
    sp_p1 = mdp.gear_geometry_spec(zp1, m_g)
    sp_r1 = mdp.gear_geometry_spec(zr1, m_g, internal=True)
    sp_p2 = mdp.gear_geometry_spec(zp2, m_g)
    sp_r2 = mdp.gear_geometry_spec(zr2, m_g, internal=True)
    r_pc = 0.5 * m_g * (zs1 + zp1)  # 22.95 mm (matches 0.5 * 0.85 * (69 - 15) = 22.95 mm!)

    # Panel 4: Stage 1 Sun (Z=36) & Stepped Planets (Z=18 / Z=15)
    p4 = Panel(sheet, 22, 232, 256, 200, "S1 SUN (Z=36) & STEPPED PLANETS (Z=18 / 15)", "m=0.85 · Sun Bore Ø26.4 · Planet Pin Ø5.6 · R_pc 22.95 mm", (-22, -23, 60, 23))
    p4.poly(mdp.involute_gear_profile(zs1, m_g, samples_per_flank=5), lw=0.72, fc="#FFFFFF", zorder=4)
    p4.circle(0.0, 0.0, 0.5 * sp_s1["d_pitch"], lw=0.35, color="#444444", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    p4.circle(0.0, 0.0, 13.2, lw=0.76, fc="#FFFFFF", zorder=6)
    p4.centerline_cross(0.0, 0.0, 19.0)
    p4.dim_h(-0.5 * sp_s1["d_tip"], 0.5 * sp_s1["d_tip"], 16.5, 20.0, f"Sun da Ø{sp_s1['d_tip']:.2f}")
    p4.dim_h(-13.2, 13.2, -13.2, -20.0, "Ø26.4 Bore")
    px1 = 33.5
    p4.poly([(x + px1, y + 8.5) for x, y in mdp.involute_gear_profile(zp1, m_g, samples_per_flank=5)], lw=0.68, fc="#EFEFEF", zorder=4)
    p4.circle(px1, 8.5, 2.8, lw=0.65, fc="#FFFFFF", zorder=6)
    p4.callout((px1 + 8.2, 8.5), (44.0, 15.5), f"S1 Zp=18\nØ{sp_p1['d_tip']:.1f}", fs=3.8)
    px2 = 33.5
    p4.poly([(x + px2, y - 10.5) for x, y in mdp.involute_gear_profile(zp2, m_g, samples_per_flank=5)], lw=0.68, fc="#E2E2E2", zorder=4)
    p4.circle(px2, -10.5, 2.8, lw=0.65, fc="#FFFFFF", zorder=6)
    p4.callout((px2 + 7.2, -10.5), (44.0, -15.5), f"S2 Zp=15\nØ{sp_p2['d_tip']:.1f}", fs=3.8)
    p4.flush_svg()

    # Panel 5: Ring Gears (S1 Fixed Z=72 & S2 Output Z=69)
    p5 = Panel(sheet, 290, 232, 256, 200, "QDD-210A/B · INTERNAL RINGS (Z=72 / Z=69)", "m=0.85 · OD Ø77.6 · Fixed S1 (b=3.2) · Output S2 (b=3.4)", (-44, -44, 80, 44))
    p5.circle(0.0, 0.0, 38.8, lw=0.86, fc="#FFFFFF", zorder=3)
    p5.poly(mdp.involute_gear_profile(zr1, m_g, internal=True, samples_per_flank=4), lw=0.62, fc="#FFFFFF", zorder=4)
    p5.circle(0.0, 0.0, 0.5 * sp_r1["d_pitch"], lw=0.36, color="#444444", ls=(0, (5, 1.8, 1.0, 1.8)), zorder=5)
    p5.centerline_cross(0.0, 0.0, 41.5)
    p5.dim_h(-38.8, 38.8, 38.8, 42.5, "OD Ø77.6")
    p5.dim_h(-0.5 * sp_r1["d_tip"], 0.5 * sp_r1["d_tip"], -29.0, -41.5, f"S1 da Ø{sp_r1['d_tip']:.2f}")
    p5.line((44.0, 0.0), (74.0, 0.0), lw=0.32, color="#555555", ls=(0, (5, 2, 1, 2)), zorder=2)
    p5.rect_hatch(50.0, 0.5 * sp_r1["d_root"], 53.2, 38.8, hatch="\\\\\\\\", lw=0.65)
    p5.rect_hatch(50.0, -38.8, 53.2, -0.5 * sp_r1["d_root"], hatch="\\\\\\\\", lw=0.65)
    p5.rect_hatch(55.4, 0.5 * sp_r2["d_root"], 58.8, 38.8, hatch="////", lw=0.65)
    p5.rect_hatch(55.4, -38.8, 58.8, -0.5 * sp_r2["d_root"], hatch="////", lw=0.65)
    p5.dim_h(50.0, 58.8, 38.8, 42.5, "3.2+3.4")
    p5.callout((51.6, 34.5), (61.0, 32.0), "S1 Z=72\nFixed", fs=3.6)
    p5.callout((57.1, -34.5), (61.0, -30.0), "S2 Z=69\nOutput", fs=3.6)
    p5.flush_svg()

    # Panel 6: Meshed Wolfrom Stage 1 + 5:1 Tooth Detail
    p6 = Panel(sheet, 558, 232, 260, 200, "MESHED WOLFROM STAGE + 5:1 TOOTH DETAIL", "36/18/72 + 15/69 · R_pc=22.95 mm · Exact i = 23.00:1", (-44, -44, 92, 44))
    p6.circle(0.0, 0.0, 38.8, lw=0.86, fc="#FFFFFF", zorder=3)
    p6.poly(mdp.involute_gear_profile(zr1, m_g, internal=True, samples_per_flank=3), lw=0.58, fc="#FFFFFF", zorder=4)
    p6.poly(mdp.involute_gear_profile(zs1, m_g, internal=False, samples_per_flank=3), lw=0.62, fc="#F3F3F3", zorder=5)
    p6.circle(0.0, 0.0, 13.2, lw=0.75, fc="#FFFFFF", zorder=6)
    for k in range(3):
        ang = math.radians(k * 120.0)
        cx, cy = r_pc * math.cos(ang), r_pc * math.sin(ang)
        pl_pts = mdp.involute_gear_profile(zp1, m_g, internal=False, samples_per_flank=3, rot_deg=k * 120.0 + 10.0)
        p6.poly([(x + cx, y + cy) for x, y in pl_pts], lw=0.58, fc="#EAEAEA", zorder=5)
        p6.circle(cx, cy, 2.8, lw=0.52, fc="#FFFFFF", zorder=6)
    p6.circle(0.0, 0.0, r_pc, lw=0.38, color="#333333", ls=(0, (6, 2, 1, 2)), zorder=6)
    p6.centerline_cross(0.0, 0.0, 41.0)
    p6.dim_h(-r_pc, r_pc, -38.8, -42.0, "PCD 45.90")
    _draw_enlarged_tooth_inset(p6, 66.0, 1.0, zs1, m_g, scale=3.4, label="SUN Z=36 · 5:1 TOOTH DETAIL")
    p6.flush_svg()

    sheet.draw_table(
        22, 446,
        [38, 20, 20, 26, 28, 28, 24, 38, 76],
        "ASM-200A 23.00:1 COMPOUND WOLFROM DATA (m=0.85, α=20°, R_pc=22.95 mm EXACT)",
        ["Part", "Z", "m", "d (mm)", "da (mm)", "df (mm)", "b (mm)", "Bore / OD", "Spec / Material"],
        [
            ["S1 Sun (211A)", "36", "0.85", f"{sp_s1['d_pitch']:.2f}", f"{sp_s1['d_tip']:.2f}", f"{sp_s1['d_root']:.2f}", "3.2", "Ø26.4 Bore", "17-4PH / 4140 hollow sun"],
            ["S1 Planet (212A)", "18", "0.85", f"{sp_p1['d_pitch']:.2f}", f"{sp_p1['d_tip']:.2f}", f"{sp_p1['d_root']:.2f}", "3.0", "Ø5.6 Pin", "×3 stepped planet (fixed)"],
            ["S1 Ring (210A)", "72", "0.85", f"{sp_r1['d_pitch']:.2f}", f"{sp_r1['d_tip']:.2f}", f"{sp_r1['d_root']:.2f}", "3.2", "Ø77.6 OD", "Internal fixed ring (keyed)"],
            ["S2 Planet (212B)", "15", "0.85", f"{sp_p2['d_pitch']:.2f}", f"{sp_p2['d_tip']:.2f}", f"{sp_p2['d_root']:.2f}", "3.2", "Ø5.6 Pin", "×3 output stepped planet"],
            ["S2 Ring (210B)", "69", "0.85", f"{sp_r2['d_pitch']:.2f}", f"{sp_r2['d_tip']:.2f}", f"{sp_r2['d_root']:.2f}", "3.4", "Ø77.6 OD", "Output ring → CRB inner"],
            ["Brake (223-225B)", "—", "—", "Ø75.0", "Ø72.0", "Ø29.6", "5.8", "48 V PWM", "Failsafe + manual release cam"],
        ],
        row_h=5.6, fs=4.4,
    )
    sheet.draw_notes(
        336, 446, 282,
        "ASM-200A WOLFROM & ELECTROMAGNETIC NOTES",
        [
            "Exact Wolfrom ratio: i = (1 + 72/36) / (1 - (72×15)/(18×69)) = 3 / (3/23) = 23.00:1.",
            "Common center distance: R_pc = 0.5×0.85×(36+18) = 0.5×0.85×(69-15) = 22.95 mm exact.",
            "Stator QDD-217/218: 18-slot laminated M270-35A + 18× Class H Cu coils (Z=32.4..41.1).",
            "Rotor QDD-220: Hollow Halbach bell clearing Ø26.4 mm EtherCAT / 48 V through-bore.",
            "Holding brake QDD-223..225B: 48 V PWM failsafe lock + QDD-225B manual release cam.",
            "All HLR projections generated directly from live asm200_qdd_joint_actuator.py (133 solids).",
        ],
        lh=5.1, fs=4.45,
    )
    sheet.draw_title_block(revisions=[
        ("7.3", "2026-12-31", "Update to 23.00:1 Wolfrom (m=0.85) & 48V brake + cam", "Review"),
        ("2.0", "2026-12-26", "Superseded pre-Wolfrom Z=30/12/54 draft", "Obs."),
    ], w=192.0)

    png_out = EXO_DRAW_DIR / "EXO_Sheet5_Motor_Gears.png"
    svg_out = EXO_DRAW_DIR / "EXO_Sheet5_Motor_Gears.svg"
    sheet.save(png_out, svg_out, pdf=pdf)


def build_exo_sheet6(exo_solids: List[Any], pdf: PdfPages) -> None:
    print("Generating EXO-BRG-601 (THK RB8016 / 6806-2RS & ISO 4762 M6/M4/M3)...")
    sheet = MplIsoSheet(
        project="12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
        title="BEARINGS, NORD-LOCK & SHCS",
        subtitle="THK RB8016 crossed-roller · 6806-2RS support · ISO 4762 M3–M6 Gr 12.9 · Nord-Lock X6 & Ø4 dowels",
        drawing_no="EXO-BRG-601",
        scale="2:1 / 3:1",
        sheet_no="6 of 6",
        rev="7.3",
        date="2026-12-31",
        status="PROTOTYPE — FOR DFM / RFQ REVIEW",
        origin="Live Build123d HLR (RB8016) + ISO 286/4762/6410",
    )

    crb_s = [s for s in exo_solids if any(k in s.label for k in ("QDD_205_CRB_RB8016_Outer_Race", "QDD_206_CRB_RB8016_Inner_Race", "QDD_207_CRB_Roller_"))]
    hlr_crb = project_hlr(crb_s, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), defl=0.35)

    p1 = Panel(sheet, 22, 22, 392, 200, "QDD-205..207 · THK RB8016 CROSSED-ROLLER BEARING", "ID Ø80 / OD Ø110 / W 16 mm · 16× ±45° Rollers · C0 42.1 kN · Real OCCT HLR", (-130, -110, 140, 110))
    _draw_crb_panel(p1, 80.0, 110.0, 16.0, 16, "THK RB8016", pcd_mount_mm=95.0, hlr_front=hlr_crb)

    p2 = Panel(sheet, 426, 22, 392, 200, "QDD-221 · 6806-2RS THIN-SECTION BALL BEARING", "30×42×7 mm · Dual NBR 2RS Contact Seals · Ø30 k6 / Ø42 H7", (-54, -46, 62, 46))
    _draw_deep_groove_panel(p2, 30.0, 42.0, 7.0, "2RS", "6806-2RS", "k6", "H7")

    # Panel 3: ISO 4762 M3/M4/M6 + Nord-Lock X6 + ISO 2338 Dowel
    p3 = Panel(sheet, 22, 232, 392, 200, "ISO 4762 SHCS, NORD-LOCK X6 & ISO 2338 DOWELS", "Class 12.9 Geomet & A4-80 · ISO 6410 3/4 thread circle · Wedge cam α > β", (-20, -30, 42, 28))
    _draw_iso4762_block(p3, -1.5, 19.0, "M3", 14.0, "FST-Q05 ×6 · 0.9–1.2 N·m")
    _draw_iso4762_block(p3, -1.5, 6.0, "M4", 12.0, "FST-Q04 Retainer ×8 · 4.9 N·m")
    _draw_iso4762_block(p3, -1.5, -8.5, "M6", 25.0, "FST-Q01 Out ×6 · 13.5 N·m")
    nd = mdp.nordlock_and_dowel_views("M6", dowel_d_mm=4.0, dowel_l_mm=10.0)
    wx, wy = -4.5, -22.5
    p3.rect_hatch(wx, wy - 1.25, wx + nd["washer_d_out"], wy + 1.25, hatch="////", lw=0.65)
    p3.poly([(x + wx, y - 1.25 + wy) for x, y in nd["washer_cam_line"]], lw=0.58, color="#0A0A0A", zorder=6)
    p3.callout((wx + 0.5 * nd["washer_d_out"], wy + 1.25), (wx + nd["washer_d_out"] + 2.0, wy + 0.8), "Nord-Lock X6\nα > β Wedge", fs=3.8)
    dx_p, dy_p = 20.0, -22.5
    p3.poly([(x + dx_p, y + dy_p) for x, y in nd["dowel_outline"]], lw=0.75, fc="#EFEFEF", zorder=5)
    p3.line((dx_p - 1.5, dy_p), (dx_p + 11.5, dy_p), lw=0.3, ls=(0, (5, 2, 1, 2)), color="#555555", zorder=2)
    lbl = p3.tx(dx_p + 5.0, dy_p - 4.0)
    p3.ax.text(lbl[0], lbl[1], "ISO 2338 Ø4×10 h6 Dowel", ha="center", va="center", fontsize=3.9, fontweight="bold", color="#0A0A0A", family="DejaVu Sans", zorder=9)
    p3.flush_svg()

    # Panel 4: High-Load J-QDD-OUT Joint Cutaway (M6×25 12.9 + Nord-Lock X6 + Ø4×10 Dowel)
    p4 = Panel(sheet, 426, 232, 392, 200, "HIGH-LOAD JOINT CUTAWAY · J-QDD-OUT (12.0 mm FLANGE)", "2:1 · M6×25 Gr 12.9 Geomet + Nord-Lock X6 + 2× Ø4 Dowel @ PCD 52", (-18, -14, 34, 15))
    p4.rect_hatch(-12, -5.0, 26, 0.0, hatch="////", lw=0.7)          # Flange Al 7075
    p4.rect_hatch(-12, 0.0, 26, 12.0, hatch="\\\\\\\\", lw=0.7)      # QDD-202 Output Flange 12.0 mm
    p4.rect_hatch(-3.3, -6.2, 7.3, -5.0, hatch="xxxx", lw=0.55, fc="#E0E0E0")
    p4.rect_hatch(-3.0, -12.2, 7.0, -6.2, hatch="", lw=0.80, fc="#FFFFFF")  # M6 head
    p4.rect_hatch(-1.0, -5.0, 5.0, 11.5, hatch="", lw=0.75, fc="#F5F5F5")   # M6 shank
    p4.line((-0.4, -5.0), (-0.4, 11.5), lw=0.34, zorder=6)
    p4.line((4.4, -5.0), (4.4, 11.5), lw=0.34, zorder=6)
    p4.rect_hatch(14.0, -4.5, 18.0, 5.5, hatch="...", lw=0.75, fc="#DCDCDC")
    p4.callout((7.3, -5.6), (17.0, -10.5), "Nord-Lock X6\nM6×25 12.9 · 13.5 N·m", fs=3.9, ha="center")
    p4.callout((18.0, 1.5), (27.5, 4.5), "ISO 2338\nØ4×10 H7/p6", fs=3.9)
    p4.dim_v(0.0, 12.0, -12.0, -15.5, "12.0 mm\n(2.0D)", fs=4.0)
    p4.flush_svg()

    sheet.draw_table(
        22, 448,
        [32, 32, 18, 36, 32, 34, 56],
        "12-DOF BEARING & SEAL SCHEDULE (HIP / KNEE RB8016; ANKLE RB6013)",
        ["Part No", "Bearing", "Qty", "Dimensions", "Shaft / Bore", "Precision", "Seal / Load"],
        [
            ["QDD-205..207", "THK RB8016", "4", "Ø80/Ø110×16", "g6 / H7", "P5 Crossed", "C0 42.1 kN · 400 Nm"],
            ["ANKLE-CRB", "THK RB6013", "2", "Ø60/Ø90×13", "g6 / H7", "P5 Crossed", "Ankle compact joint"],
            ["QDD-221", "6806-2RS", "12", "30×42×7", "k6 / H7", "ABEC-5 (P5)", "Dual NBR 2RS Seal"],
        ],
        row_h=6.2, fs=4.5,
    )
    sheet.draw_table(
        282, 448,
        [32, 28, 16, 28, 24, 30, 26, 34, 32, 86],
        "ISO 4762 / NORD-LOCK / DOWEL HARDWARE SUMMARY (ASM-200A)",
        ["Joint ID", "Thread", "Qty", "Grade", "dk", "k / s", "Eng.", "Preload", "Torque", "Retention / Dowel"],
        [
            ["J-QDD-OUT", "M6×25", "6/jnt", "12.9", "10.0", "6.0 / 5.0", "2.0D", "13.5 kN", "13.5 N·m*", "Nord-Lock X6 + 2× Ø4×10"],
            ["J-PEL-HIP", "M6×25", "12", "12.9", "10.0", "6.0 / 5.0", "2.1D", "13.5 kN", "13.5 N·m*", "Nord-Lock X6 + Loctite 243"],
            ["J-QDD-CRB", "M4×12", "8/jnt", "12.9", "7.0", "4.0 / 3.0", "2.0D", "6,125 N", "4.9 N·m", "CBORE + Loctite 243 (star)"],
            ["J-QDD-PCB", "M3", "4/jnt", "Brass", "—", "Hex 5.2", "—", "—", "0.5 N·m", "PCD 84 · JointRing-6L 3oz"],
            ["J-QDD-CAP", "M3×14", "6/jnt", "A4-80", "5.5", "3.0 / 2.5", "1.6D", "1,400 N", "0.9–1.2 N·m", "Direct Al 7075 tap + EPDM"],
        ],
        row_h=5.7, fs=4.35,
    )
    sheet.draw_title_block(revisions=[
        ("7.3", "2026-12-31", "Update to THK RB8016, M6×25 Geomet, Nord-Lock X6, Al tap", "Review"),
        ("2.0", "2026-12-26", "Superseded RB9016/M5 draft", "Obs."),
    ], w=192.0)

    png_out = EXO_DRAW_DIR / "EXO_Sheet6_Bearings_Fasteners.png"
    svg_out = EXO_DRAW_DIR / "EXO_Sheet6_Bearings_Fasteners.svg"
    sheet.save(png_out, svg_out, pdf=pdf)


def merge_pdfs_cross_platform(existing_pdf: pathlib.Path, extra_pdf: pathlib.Path, out_pdf: pathlib.Path) -> None:
    tmp_out = out_pdf.with_suffix(".merged.pdf")
    if tmp_out.exists():
        tmp_out.unlink()
    try:
        from pypdf import PdfWriter  # type: ignore[import-not-found]
        writer = PdfWriter()
        writer.append(str(existing_pdf))
        writer.append(str(extra_pdf))
        with open(tmp_out, "wb") as fh:
            writer.write(fh)
        shutil.move(str(tmp_out), str(out_pdf))
        extra_pdf.unlink(missing_ok=True)
        print(f"Merged PDF via pypdf: {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KB)")
        return
    except ImportError:
        pass
    try:
        import fitz  # type: ignore[import-not-found]
        doc = fitz.open(str(existing_pdf))
        doc2 = fitz.open(str(extra_pdf))
        doc.insert_pdf(doc2)
        doc.save(str(tmp_out))
        doc2.close()
        doc.close()
        shutil.move(str(tmp_out), str(out_pdf))
        extra_pdf.unlink(missing_ok=True)
        print(f"Merged PDF via PyMuPDF: {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KB)")
        return
    except ImportError:
        pass
    if MAC_PDF_JOIN.exists():
        cmd = [str(MAC_PDF_JOIN), "-o", str(tmp_out), str(existing_pdf), str(extra_pdf)]
        subprocess.run(cmd, check=True)
        shutil.move(str(tmp_out), str(out_pdf))
        extra_pdf.unlink(missing_ok=True)
        print(f"Merged PDF via macOS join: {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KB)")
        return
    print(
        f"WARNING: No PDF merger available (install pypdf or PyMuPDF); kept extra pages at {extra_pdf}",
        file=sys.stderr,
    )


def merge_pdfs_macos(existing_pdf: pathlib.Path, extra_pdf: pathlib.Path, out_pdf: pathlib.Path) -> None:
    """Backward-compatible wrapper delegating to cross-platform PDF merger."""
    merge_pdfs_cross_platform(existing_pdf, extra_pdf, out_pdf)


def main() -> None:
    import argparse
    p = argparse.ArgumentParser(description="Generate ISO 128 Sheets 5 & 6 for GaitLite-W1 and/or EXO-12DOF.")
    p.add_argument("--mode", choices=("exo", "gaitlite", "all"), default="all")
    p.add_argument("--exo-pdf", type=pathlib.Path, default=None, help="Optional 2-page PDF output for EXO Sheets 5 & 6 (skips PDF merge).")
    args = p.parse_args()

    _load_cad_mpl_deps()

    if args.mode in ("gaitlite", "all"):
        gl_solids = load_gaitlite_solids()
        gl_extra = GL_DRAW_DIR / "_GW1_Sheets5_6_tmp.pdf"
        with PdfPages(str(gl_extra)) as pdf:
            build_gaitlite_sheet5(gl_solids, pdf)
            build_gaitlite_sheet6(pdf)
        merge_pdfs_cross_platform(GL_DRAW_DIR / "GaitLite_W1_ISO_Drawing_Pack.pdf", gl_extra, GL_DRAW_DIR / "GaitLite_W1_ISO_Drawing_Pack.pdf")

    if args.mode in ("exo", "all"):
        exo_solids = load_exo_qdd_solids()
        exo_extra = args.exo_pdf if args.exo_pdf is not None else (EXO_DRAW_DIR / "_EXO_Sheets5_6_tmp.pdf")
        with PdfPages(str(exo_extra)) as pdf:
            build_exo_sheet5(exo_solids, pdf)
            build_exo_sheet6(exo_solids, pdf)
        if args.exo_pdf is None:
            merge_pdfs_cross_platform(EXO_DRAW_DIR / "Exo12DOF_ISO_Drawing_Pack.pdf", exo_extra, EXO_DRAW_DIR / "Exo12DOF_ISO_Drawing_Pack.pdf")
        else:
            print(f"Saved EXO Sheets 5 & 6 vector PDF -> {exo_extra} ({exo_extra.stat().st_size / 1024:.1f} KB)")
    print("DONE: Requested ISO 128 Sheets 5 & 6 generated.")


if __name__ == "__main__":
    main()
