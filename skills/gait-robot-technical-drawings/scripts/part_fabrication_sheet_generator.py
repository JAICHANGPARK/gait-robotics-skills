#!/usr/bin/env python3
"""
Shop-Ready Individual Part-by-Part Fabrication Drawing Generator (ISO 128 / 5457 / 7200).

Pure Python 3 standard library ONLY (zero third-party imports).
Generates crisp monochrome white-paper A1-aspect vector .SVG fabrication sheets
(1680 x 1188) for CNC milling/turning, CFRP bladder molding, PA12-CF30 SLS,
PC/ABS injection molding, and G10/GFRP galvanic isolation sleeves.

Presets:
  - exo12dof : 3 sheets x 6 parts = 18 custom fabrication parts
               (EXO-FAB-01, EXO-FAB-02, EXO-FAB-03)
  - gaitlite : 2 sheets x 6 parts = 12 custom fabrication parts
               (GW1-FAB-01, GW1-FAB-02)
  - all      : generates both sets (5 sheets, 30 individual part drawings)

Each part cell contains:
  - Header bar: PN | Part Name | Material | Process / Finish
  - Left orthographic view: true geometric profile, PCD bolt circles, dowels,
    centerlines, pockets, louvers, slots, and stacked dimension lines
  - Right view: side profile or hatched Section A-A (explicit SVG <line> hatching
    for 100% consistent rendering across QuickLook, browsers, Inkscape, and GitHub)
  - Footer spec strip: GD&T feature control frames, Ra roughness, threads, ISO 286 fits
"""
from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


W, H = 1680, 1188
MARGIN = 26


def _e(text: Any) -> str:
    return html.escape(str(text))


def _hatch_rect(
    x: float,
    y: float,
    w: float,
    h: float,
    step: float = 6.0,
    angle: int = 45,
    stroke: str = "#555555",
    sw: float = 0.55,
) -> List[str]:
    """Explicit diagonal hatch lines clipped mathematically to [x, x+w] x [y, y+h]."""
    out: List[str] = []
    if w <= 0 or h <= 0:
        return out
    if angle == 45:
        # Lines of the form (py - y) + (px - x) = c  -> bottom-left to top-right
        c = step
        while c < w + h:
            x1 = x + max(0.0, c - h)
            y1 = y + min(h, c)
            x2 = x + min(w, c)
            y2 = y + max(0.0, c - w)
            out.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{stroke}" stroke-width="{sw}"/>'
            )
            c += step
    else:
        # 135 deg: top-left to bottom-right: (px - x) - (py - y) = c
        c = -h + step
        while c < w:
            pts: List[Tuple[float, float]] = []
            # Intersection with top edge (py=y): px = x + c
            if 0 <= c <= w:
                pts.append((x + c, y))
            # Intersection with bottom edge (py=y+h): px = x + c + h
            if 0 <= c + h <= w:
                pts.append((x + c + h, y + h))
            # Intersection with left edge (px=x): py = y - c
            if 0 < -c < h:
                pts.append((x, y - c))
            # Intersection with right edge (px=x+w): py = y + w - c
            if 0 < w - c < h:
                pts.append((x + w, y + w - c))
            if len(pts) >= 2:
                out.append(
                    f'<line x1="{pts[0][0]:.1f}" y1="{pts[0][1]:.1f}" '
                    f'x2="{pts[1][0]:.1f}" y2="{pts[1][1]:.1f}" '
                    f'stroke="{stroke}" stroke-width="{sw}"/>'
                )
            c += step
    return out


def _dim_h(x1: float, x2: float, y: float, label: str, ref_y1: Optional[float] = None, ref_y2: Optional[float] = None) -> List[str]:
    out: List[str] = []
    if ref_y1 is not None:
        out.append(f'<line x1="{x1:.1f}" y1="{ref_y1:.1f}" x2="{x1:.1f}" y2="{y + (4 if y >= ref_y1 else -4):.1f}" stroke="#222222" stroke-width="0.55"/>')
    if ref_y2 is not None:
        out.append(f'<line x1="{x2:.1f}" y1="{ref_y2:.1f}" x2="{x2:.1f}" y2="{y + (4 if y >= ref_y2 else -4):.1f}" stroke="#222222" stroke-width="0.55"/>')
    out.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="#111111" stroke-width="0.7" marker-start="url(#arrL)" marker-end="url(#arrR)"/>')
    mx = (x1 + x2) / 2.0
    tw = max(26.0, len(label) * 5.2 + 6.0)
    out.append(f'<rect x="{mx - tw/2:.1f}" y="{y - 6.5:.1f}" width="{tw:.1f}" height="10.5" fill="#FFFFFF"/>')
    out.append(f'<text x="{mx:.1f}" y="{y + 1.8:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.2" font-weight="600" fill="#111111">{_e(label)}</text>')
    return out


def _dim_v(y1: float, y2: float, x: float, label: str, ref_x1: Optional[float] = None, ref_x2: Optional[float] = None) -> List[str]:
    out: List[str] = []
    if ref_x1 is not None:
        out.append(f'<line x1="{ref_x1:.1f}" y1="{y1:.1f}" x2="{x + (4 if x >= ref_x1 else -4):.1f}" y2="{y1:.1f}" stroke="#222222" stroke-width="0.55"/>')
    if ref_x2 is not None:
        out.append(f'<line x1="{ref_x2:.1f}" y1="{y2:.1f}" x2="{x + (4 if x >= ref_x2 else -4):.1f}" y2="{y2:.1f}" stroke="#222222" stroke-width="0.55"/>')
    out.append(f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="#111111" stroke-width="0.7" marker-start="url(#arrL)" marker-end="url(#arrR)"/>')
    my = (y1 + y2) / 2.0
    tw = max(26.0, len(label) * 5.0 + 6.0)
    out.append(f'<g transform="translate({x - 3.0:.1f},{my:.1f}) rotate(-90)">')
    out.append(f'<rect x="{-tw/2:.1f}" y="-6.0" width="{tw:.1f}" height="10.0" fill="#FFFFFF"/>')
    out.append(f'<text x="0" y="2.0" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="600" fill="#111111">{_e(label)}</text>')
    out.append("</g>")
    return out


def _gdt_box(x: float, y: float, sym: str, tol: str, datum: str = "A") -> str:
    w1, w2, w3 = 18.0, max(34.0, len(tol) * 5.6 + 8.0), 16.0 if datum else 0.0
    s = (
        f'<g font-family="sans-serif" font-size="8.0" fill="#111111">'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w1+w2+w3:.1f}" height="14" fill="#FFFFFF" stroke="#111111" stroke-width="0.8"/>'
        f'<line x1="{x+w1:.1f}" y1="{y:.1f}" x2="{x+w1:.1f}" y2="{y+14:.1f}" stroke="#111111" stroke-width="0.7"/>'
        f'<text x="{x+w1/2:.1f}" y="{y+10:.1f}" text-anchor="middle" font-weight="bold">{_e(sym)}</text>'
        f'<text x="{x+w1+w2/2:.1f}" y="{y+10:.1f}" text-anchor="middle">{_e(tol)}</text>'
    )
    if datum:
        s += (
            f'<line x1="{x+w1+w2:.1f}" y1="{y:.1f}" x2="{x+w1+w2:.1f}" y2="{y+14:.1f}" stroke="#111111" stroke-width="0.7"/>'
            f'<text x="{x+w1+w2+w3/2:.1f}" y="{y+10:.1f}" text-anchor="middle" font-weight="bold">{_e(datum)}</text>'
        )
    s += "</g>"
    return s


def _centerlines(cx: float, cy: float, rx: float, ry: float) -> List[str]:
    return [
        f'<line x1="{cx-rx:.1f}" y1="{cy:.1f}" x2="{cx+rx:.1f}" y2="{cy:.1f}" stroke="#444444" stroke-width="0.55" stroke-dasharray="10,3,2,3"/>',
        f'<line x1="{cx:.1f}" y1="{cy-ry:.1f}" x2="{cx:.1f}" y2="{cy+ry:.1f}" stroke="#444444" stroke-width="0.55" stroke-dasharray="10,3,2,3"/>',
    ]


def _pcd_circle(
    cx: float,
    cy: float,
    r_outer: float,
    r_bore: float,
    r_pcd: float,
    n_bolts: int,
    r_bolt: float = 4.0,
    dowels: Tuple[float, ...] = (90.0, 270.0),
    r_dowel: float = 2.8,
    r_dowel_pcd: Optional[float] = None,
    fins: int = 0,
    pockets: bool = False,
) -> List[str]:
    out: List[str] = []
    if fins > 0:
        for i in range(fins):
            a = math.radians(i * (360.0 / fins))
            x1 = cx + (r_outer - 3.0) * math.cos(a)
            y1 = cy + (r_outer - 3.0) * math.sin(a)
            x2 = cx + (r_outer + 5.0) * math.cos(a)
            y2 = cy + (r_outer + 5.0) * math.sin(a)
            out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#111111" stroke-width="2.1"/>')
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_outer:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    if pockets:
        for i in range(n_bolts):
            ang = math.radians(i * (360.0 / n_bolts) + 30.0)
            pr = (r_outer + r_bore) * 0.50
            px, py = cx + pr * math.cos(ang), cy + pr * math.sin(ang)
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{max(5.0, (r_outer-r_bore)*0.19):.1f}" fill="#F4F4F4" stroke="#333333" stroke-width="0.75"/>')
    if r_bore > 0:
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_bore:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.3"/>')
    out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_pcd:.1f}" fill="none" stroke="#444444" stroke-width="0.6" stroke-dasharray="8,3,2,3"/>')
    out.extend(_centerlines(cx, cy, r_outer + (11 if fins else 8), r_outer + (11 if fins else 8)))
    for i in range(n_bolts):
        ang = math.radians(i * (360.0 / n_bolts))
        bx, by = cx + r_pcd * math.cos(ang), cy + r_pcd * math.sin(ang)
        out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r_bolt:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
        out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r_bolt+1.6:.1f}" fill="none" stroke="#333333" stroke-width="0.45" stroke-dasharray="3,2"/>')
    rdp = r_dowel_pcd if r_dowel_pcd is not None else r_pcd
    for deg in dowels:
        ang = math.radians(deg)
        dx, dy = cx + rdp * math.cos(ang), cy + rdp * math.sin(ang)
        out.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{r_dowel:.1f}" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="1.1"/>')
        out.append(f'<line x1="{dx-r_dowel-2:.1f}" y1="{dy:.1f}" x2="{dx+r_dowel+2:.1f}" y2="{dy:.1f}" stroke="#222222" stroke-width="0.45"/>')
        out.append(f'<line x1="{dx:.1f}" y1="{dy-r_dowel-2:.1f}" x2="{dx:.1f}" y2="{dy+r_dowel+2:.1f}" stroke="#222222" stroke-width="0.45"/>')
    return out


# ---------------------------------------------------------------------------
# Individual Part Sub-View Renderers (bounded inside cell drawing box x,y,w,h)
# ---------------------------------------------------------------------------

def _draw_flange_pair(
    x: float, y: float, w: float, h: float,
    od_lbl: str, bore_lbl: str, pcd_lbl: str, thick_lbl: str,
    n_bolts: int, bolt_lbl: str, dowel_lbl: str, spigot_lbl: str,
    fins: int = 0, pockets: bool = False, sec_label: str = "SECTION A–A",
) -> List[str]:
    out: List[str] = []
    cx = x + w * 0.30
    cy = y + h * 0.50
    ro = min(w * 0.21, h * 0.33)
    rb = ro * 0.33 if "Ø0" not in bore_lbl else 0.0
    rp = ro * 0.72
    out.extend(_pcd_circle(cx, cy, ro, rb, rp, n_bolts, r_bolt=max(3.2, ro*0.08), r_dowel=max(2.6, ro*0.06), r_dowel_pcd=rp*0.78 if n_bolts == 6 else rp, fins=fins, pockets=pockets))
    # Section cut line A-A across vertical center
    out.append(f'<line x1="{cx:.1f}" y1="{cy-ro-16:.1f}" x2="{cx:.1f}" y2="{cy+ro+16:.1f}" stroke="#0A0A0A" stroke-width="0.9" stroke-dasharray="10,3,2,3"/>')
    out.append(f'<text x="{cx+6:.1f}" y="{cy-ro-10:.1f}" font-family="sans-serif" font-size="8.0" font-weight="bold">A</text>')
    out.append(f'<text x="{cx+6:.1f}" y="{cy+ro+18:.1f}" font-family="sans-serif" font-size="8.0" font-weight="bold">A</text>')
    out.extend(_dim_h(cx - ro, cx + ro, cy + ro + 24, od_lbl, cy, cy))
    out.append(f'<text x="{cx:.1f}" y="{y + 12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#222222">FRONT / PCD VIEW</text>')
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.6" fill="#222222">{_e(pcd_lbl)} · {_e(bolt_lbl)} · {_e(dowel_lbl)}</text>')

    # Right hatched Section A-A
    sx = x + w * 0.72
    sw = max(32.0, w * 0.12)
    sh = ro * 2.0
    sy = cy - ro
    bh = rb * 2.0
    out.append(f'<text x="{sx:.1f}" y="{y + 12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#222222">{_e(sec_label)}</text>')
    wall_h = (sh - bh) / 2.0
    # Upper hatched solid
    out.append(f'<rect x="{sx-sw/2:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{wall_h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.3"/>')
    out.extend(_hatch_rect(sx - sw/2, sy, sw, wall_h, step=6.0, angle=45))
    # Lower hatched solid
    out.append(f'<rect x="{sx-sw/2:.1f}" y="{sy+wall_h+bh:.1f}" width="{sw:.1f}" height="{wall_h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.3"/>')
    out.extend(_hatch_rect(sx - sw/2, sy + wall_h + bh, sw, wall_h, step=6.0, angle=45))
    # Spigot lip step on left face
    lip = 8.0
    out.append(f'<rect x="{sx-sw/2-lip:.1f}" y="{sy+6:.1f}" width="{lip:.1f}" height="8" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
    out.extend(_hatch_rect(sx - sw/2 - lip, sy + 6, lip, 8, step=4.0, angle=45))
    out.append(f'<rect x="{sx-sw/2-lip:.1f}" y="{sy+sh-14:.1f}" width="{lip:.1f}" height="8" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
    out.extend(_hatch_rect(sx - sw/2 - lip, sy + sh - 14, lip, 8, step=4.0, angle=45))
    # Centerline & bore
    out.append(f'<line x1="{sx-sw/2-18:.1f}" y1="{cy:.1f}" x2="{sx+sw/2+18:.1f}" y2="{cy:.1f}" stroke="#444444" stroke-width="0.6" stroke-dasharray="10,3,2,3"/>')
    # Dimension thickness & bore
    out.extend(_dim_h(sx - sw/2, sx + sw/2, sy + sh + 24, thick_lbl, sy + sh, sy + sh))
    out.extend(_dim_v(sy + wall_h, sy + wall_h + bh, sx + sw/2 + 22, bore_lbl, sx + sw/2, sx + sw/2))
    out.append(f'<text x="{sx-sw/2-lip:.1f}" y="{sy-5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.4" fill="#111111">{_e(spigot_lbl)}</text>')
    return out


def _draw_beam_or_rail(
    x: float, y: float, w: float, h: float,
    l_lbl: str, h_lbl: str, t_lbl: str,
    features: str,
    holes: int = 10,
    slots: bool = False,
    truss: bool = False,
    keyed: bool = False,
    datum_a: bool = True,
) -> List[str]:
    out: List[str] = []
    # Front/plan view on left
    bx, by = x + 28, y + h * 0.31
    bw = w * 0.60
    bh = h * 0.38
    out.append(f'<text x="{bx+bw/2:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#222222">PLAN / ELEVATION VIEW</text>')
    out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="{8 if keyed else 3}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    if truss:
        # Weight-relief triangular truss pockets
        pw = (bw - 42) / 4.0
        for i in range(4):
            px = bx + 16 + i * (pw + 4)
            if i % 2 == 0:
                pts = f"{px:.1f},{by+bh-10:.1f} {px+pw:.1f},{by+bh-10:.1f} {px+pw/2:.1f},{by+10:.1f}"
            else:
                pts = f"{px:.1f},{by+10:.1f} {px+pw:.1f},{by+10:.1f} {px+pw/2:.1f},{by+bh-10:.1f}"
            out.append(f'<polygon points="{pts}" fill="#F6F6F6" stroke="#222222" stroke-width="0.9"/>')
        # MGN12H rail seat bands
        out.append(f'<line x1="{bx+4:.1f}" y1="{by+5:.1f}" x2="{bx+bw-4:.1f}" y2="{by+5:.1f}" stroke="#0A0A0A" stroke-width="0.7" stroke-dasharray="6,2"/>')
        out.append(f'<line x1="{bx+4:.1f}" y1="{by+bh-5:.1f}" x2="{bx+bw-4:.1f}" y2="{by+bh-5:.1f}" stroke="#0A0A0A" stroke-width="0.7" stroke-dasharray="6,2"/>')
    if holes > 0:
        span = bw - 38
        step = span / max(1, holes - 1)
        for i in range(holes):
            hx = bx + 19 + i * step
            out.append(f'<circle cx="{hx:.1f}" cy="{by+bh/2:.1f}" r="4.0" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.05"/>')
            out.append(f'<line x1="{hx-6:.1f}" y1="{by+bh/2:.1f}" x2="{hx+6:.1f}" y2="{by+bh/2:.1f}" stroke="#444444" stroke-width="0.4"/>')
            out.append(f'<line x1="{hx:.1f}" y1="{by+bh/2-6:.1f}" x2="{hx:.1f}" y2="{by+bh/2+6:.1f}" stroke="#444444" stroke-width="0.4"/>')
    if slots:
        for i in range(3):
            sx_ = bx + 18 + i * (bw / 3.2)
            out.append(f'<rect x="{sx_:.1f}" y="{by+10:.1f}" width="{bw/4.4:.1f}" height="8" rx="4" fill="#F2F2F2" stroke="#111111" stroke-width="0.9"/>')
            out.append(f'<rect x="{sx_:.1f}" y="{by+bh-18:.1f}" width="{bw/4.4:.1f}" height="8" rx="4" fill="#F2F2F2" stroke="#111111" stroke-width="0.9"/>')
    out.append(f'<line x1="{bx-8:.1f}" y1="{by+bh/2:.1f}" x2="{bx+bw+8:.1f}" y2="{by+bh/2:.1f}" stroke="#444444" stroke-width="0.55" stroke-dasharray="10,3,2,3"/>')
    out.extend(_dim_h(bx, bx + bw, by + bh + 22, l_lbl, by + bh, by + bh))
    out.extend(_dim_v(by, by + bh, bx - 14, h_lbl, bx, bx))
    if datum_a:
        out.append(f'<line x1="{bx+bw*0.25:.1f}" y1="{by:.1f}" x2="{bx+bw*0.25:.1f}" y2="{by-10:.1f}" stroke="#0A0A0A" stroke-width="0.8"/>')
        out.append(f'<polygon points="{bx+bw*0.25-4:.1f},{by:.1f} {bx+bw*0.25+4:.1f},{by:.1f} {bx+bw*0.25:.1f},{by-4:.1f}" fill="#0A0A0A"/>')
        out.append(f'<rect x="{bx+bw*0.25-7:.1f}" y="{by-22:.1f}" width="14" height="12" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.8"/>')
        out.append(f'<text x="{bx+bw*0.25:.1f}" y="{by-13:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">A</text>')

    # Right end section A-A
    sx = x + w * 0.80
    sy = by + bh / 2
    out.append(f'<text x="{sx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#222222">SECTION A–A</text>')
    sw, sh = 46.0, bh * 0.92
    if keyed:
        # Hollow stadium/keyed cross-section
        out.append(f'<rect x="{sx-sw/2:.1f}" y="{sy-sh/2:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="14" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.5"/>')
        out.append(f'<rect x="{sx-sw/2+7:.1f}" y="{sy-sh/2+7:.1f}" width="{sw-14:.1f}" height="{sh-14:.1f}" rx="8" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
        # Raceway groove at top
        out.append(f'<rect x="{sx-7:.1f}" y="{sy-sh/2:.1f}" width="14" height="4.5" fill="#EEEEEE" stroke="#0A0A0A" stroke-width="0.8"/>')
        # Hatch side walls
        out.extend(_hatch_rect(sx - sw/2 + 2, sy - sh/2 + 12, 5, sh - 24, step=4.0))
        out.extend(_hatch_rect(sx + sw/2 - 7, sy - sh/2 + 12, 5, sh - 24, step=4.0))
    else:
        tw = 18.0
        out.append(f'<rect x="{sx-tw/2:.1f}" y="{sy-sh/2:.1f}" width="{tw:.1f}" height="{sh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
        out.extend(_hatch_rect(sx - tw/2, sy - sh/2, tw, sh, step=5.5))
    out.extend(_dim_h(sx - (sw/2 if keyed else 9.0), sx + (sw/2 if keyed else 9.0), sy + sh/2 + 22, t_lbl, sy + sh/2, sy + sh/2))
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.6" fill="#222222">{_e(features)}</text>')
    return out


def _draw_clevis_yoke(
    x: float, y: float, w: float, h: float,
    boss_lbl: str, socket_lbl: str, height_lbl: str, pcd_lbl: str, n_bolts: int,
    extra_note: str,
) -> List[str]:
    out: List[str] = []
    cx = x + w * 0.30
    cy = y + h * 0.38
    ro = min(w * 0.16, h * 0.24)
    out.append(f'<text x="{cx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">FRONT (BOSS + SOCKET)</text>')
    # Trapezoid neck + socket
    out.append(f'<polygon points="{cx-ro*0.72:.1f},{cy+ro*0.3:.1f} {cx+ro*0.72:.1f},{cy+ro*0.3:.1f} {cx+ro*0.58:.1f},{cy+ro+34:.1f} {cx-ro*0.58:.1f},{cy+ro+34:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
    out.append(f'<polygon points="{cx-ro*0.38:.1f},{cy+ro*0.75:.1f} {cx+ro*0.38:.1f},{cy+ro*0.75:.1f} {cx+ro*0.26:.1f},{cy+ro+20:.1f} {cx-ro*0.26:.1f},{cy+ro+20:.1f}" fill="#F6F6F6" stroke="#222222" stroke-width="0.8"/>')
    out.append(f'<rect x="{cx-ro*0.64:.1f}" y="{cy+ro+30:.1f}" width="{ro*1.28:.1f}" height="20" rx="3" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.5"/>')
    out.extend(_pcd_circle(cx, cy, ro, ro*0.34, ro*0.72, n_bolts, r_bolt=3.0, r_dowel=2.4, r_dowel_pcd=ro*0.56))
    out.extend(_dim_v(cy - ro, cy + ro + 50, cx - ro - 18, height_lbl, cx - ro, cx - ro * 0.64))
    out.extend(_dim_h(cx - ro*0.64, cx + ro*0.64, cy + ro + 63, socket_lbl, cy + ro + 50, cy + ro + 50))

    # Right side/section view
    sx = x + w * 0.74
    out.append(f'<text x="{sx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">SIDE SECTION A–A</text>')
    # Boss flange
    out.append(f'<rect x="{sx-14:.1f}" y="{cy-ro:.1f}" width="18" height="{ro*2:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
    out.extend(_hatch_rect(sx - 14, cy - ro, 18, ro * 0.65, step=5.0))
    out.extend(_hatch_rect(sx - 14, cy + ro * 0.35, 18, ro * 0.65, step=5.0))
    # Neck & socket wall
    out.append(f'<rect x="{sx-14:.1f}" y="{cy+ro:.1f}" width="14" height="30" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    out.extend(_hatch_rect(sx - 14, cy + ro, 14, 30, step=5.0))
    out.append(f'<rect x="{sx-22:.1f}" y="{cy+ro+30:.1f}" width="32" height="20" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
    out.append(f'<rect x="{sx-16:.1f}" y="{cy+ro+33:.1f}" width="20" height="17" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
    out.extend(_hatch_rect(sx - 22, cy + ro + 30, 6, 20, step=4.0))
    out.extend(_hatch_rect(sx + 4, cy + ro + 30, 6, 20, step=4.0))
    out.extend(_dim_h(sx - 14, sx + 4, cy - ro - 10, boss_lbl, cy - ro, cy - ro))
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.5" fill="#222222">{_e(pcd_lbl)} · {_e(extra_note)}</text>')
    return out


def _draw_split_collar(x: float, y: float, w: float, h: float, od_lbl: str, bore_lbl: str, slit_lbl: str, w_lbl: str, bolt_lbl: str) -> List[str]:
    out: List[str] = []
    cx = x + w * 0.30
    cy = y + h * 0.49
    out.append(f'<text x="{cx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">CLAMP END VIEW</text>')
    rx, ry = min(w * 0.16, 48.0), min(h * 0.25, 36.0)
    # Outer stadium + clamp ears on top
    out.append(f'<rect x="{cx-rx:.1f}" y="{cy-ry:.1f}" width="{rx*2:.1f}" height="{ry*2:.1f}" rx="{ry:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    out.append(f'<rect x="{cx-16:.1f}" y="{cy-ry-18:.1f}" width="32" height="22" rx="3" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
    # 2 mm pinch slit
    out.append(f'<rect x="{cx-2.2:.1f}" y="{cy-ry-19:.1f}" width="4.4" height="32" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
    # Inner stadium bore
    out.append(f'<rect x="{cx-rx+11:.1f}" y="{cy-ry+11:.1f}" width="{(rx-11)*2:.1f}" height="{(ry-11)*2:.1f}" rx="{ry-11:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    # Horizontal clamp bolt line
    out.append(f'<line x1="{cx-24:.1f}" y1="{cy-ry-9:.1f}" x2="{cx+24:.1f}" y2="{cy-ry-9:.1f}" stroke="#222222" stroke-width="0.8" stroke-dasharray="6,2"/>')
    out.extend(_centerlines(cx, cy, rx + 10, ry + 10))
    out.extend(_dim_h(cx - rx, cx + rx, cy + ry + 20, od_lbl, cy, cy))
    out.append(f'<text x="{cx+26:.1f}" y="{cy-ry-6:.1f}" font-family="sans-serif" font-size="7.3">{_e(slit_lbl)}</text>')

    # Right side view showing width & detent pin boss
    sx = x + w * 0.74
    out.append(f'<text x="{sx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">SIDE / SECTION A–A</text>')
    bw, bh = 52.0, ry * 2.0
    out.append(f'<rect x="{sx-bw/2:.1f}" y="{cy-bh/2:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.5"/>')
    out.extend(_hatch_rect(sx - bw/2, cy - bh/2, bw, 11, step=5.0))
    out.extend(_hatch_rect(sx - bw/2, cy + bh/2 - 11, bw, 11, step=5.0))
    out.append(f'<rect x="{sx-bw/2:.1f}" y="{cy-bh/2-18:.1f}" width="{bw:.1f}" height="18" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    out.append(f'<circle cx="{sx-12:.1f}" cy="{cy-bh/2-9:.1f}" r="4.0" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
    out.append(f'<circle cx="{sx+12:.1f}" cy="{cy-bh/2-9:.1f}" r="4.0" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
    # Detent plunger boss
    out.append(f'<rect x="{sx-9:.1f}" y="{cy+bh/2:.1f}" width="18" height="14" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
    out.extend(_dim_h(sx - bw/2, sx + bw/2, cy + bh/2 + 24, w_lbl, cy + bh/2, cy + bh/2))
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.5" fill="#222222">{_e(bore_lbl)} · {_e(bolt_lbl)} · Detent Boss Ø6 H7</text>')
    return out


def _draw_curved_shell_or_cuff(
    x: float, y: float, w: float, h: float,
    span_lbl: str, height_lbl: str, wall_lbl: str, notes: str,
    louvers: bool = False, slots: bool = True,
) -> List[str]:
    out: List[str] = []
    cx = x + w * 0.30
    cy = y + h * 0.50
    out.append(f'<text x="{cx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">CONTOUR / SHELL VIEW</text>')
    if louvers:
        # Rounded clamshell front view with exhaust louvers + brass boss circles
        bw, bh = min(w * 0.38, 128.0), min(h * 0.56, 86.0)
        out.append(f'<rect x="{cx-bw/2:.1f}" y="{cy-bh/2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="18" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
        out.append(f'<rect x="{cx-bw/2+7:.1f}" y="{cy-bh/2+7:.1f}" width="{bw-14:.1f}" height="{bh-14:.1f}" rx="13" fill="none" stroke="#444444" stroke-width="0.7" stroke-dasharray="5,2"/>')
        for i in range(6):
            ly = cy - 22 + i * 8
            out.append(f'<line x1="{cx-28:.1f}" y1="{ly:.1f}" x2="{cx+28:.1f}" y2="{ly:.1f}" stroke="#111111" stroke-width="1.3"/>')
        for bx_ in (cx - bw/2 + 16, cx + bw/2 - 16):
            for by_ in (cy - bh/2 + 16, cy + bh/2 - 16):
                out.append(f'<circle cx="{bx_:.1f}" cy="{by_:.1f}" r="4.0" fill="#EEEEEE" stroke="#0A0A0A" stroke-width="0.9"/>')
        out.extend(_dim_h(cx - bw/2, cx + bw/2, cy + bh/2 + 19, span_lbl, cy + bh/2, cy + bh/2))
        out.extend(_dim_v(cy - bh/2, cy + bh/2, cx - bw/2 - 14, height_lbl, cx - bw/2, cx - bw/2))
    else:
        # U-shaped ergonomic cuff arc
        r_out = min(w * 0.16, h * 0.30)
        r_in = r_out - 9.0
        out.append(f'<path d="M {cx-r_out:.1f},{cy+18:.1f} A {r_out:.1f},{r_out:.1f} 0 1,1 {cx+r_out:.1f},{cy+18:.1f} L {cx+r_in:.1f},{cy+18:.1f} A {r_in:.1f},{r_in:.1f} 0 1,0 {cx-r_in:.1f},{cy+18:.1f} Z" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
        if slots:
            out.append(f'<rect x="{cx-r_out+1:.1f}" y="{cy+4:.1f}" width="7" height="12" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
            out.append(f'<rect x="{cx+r_out-8:.1f}" y="{cy+4:.1f}" width="7" height="12" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
        out.extend(_centerlines(cx, cy + 4, r_out + 8, r_out + 4))
        out.extend(_dim_h(cx - r_out, cx + r_out, cy + 36, span_lbl, cy + 18, cy + 18))

    # Right cross-section showing wall thickness & mold draft / brass insert boss
    sx = x + w * 0.74
    out.append(f'<text x="{sx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">SECTION A–A (WALL/BOSS)</text>')
    # Drafted U-shell cross section
    pts = f"{sx-42:.1f},{cy-24:.1f} {sx+42:.1f},{cy-24:.1f} {sx+45:.1f},{cy+22:.1f} {sx+36:.1f},{cy+22:.1f} {sx+33:.1f},{cy-15:.1f} {sx-33:.1f},{cy-15:.1f} {sx-36:.1f},{cy+22:.1f} {sx-45:.1f},{cy+22:.1f}"
    out.append(f'<polygon points="{pts}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
    out.extend(_hatch_rect(sx - 33, cy - 24, 66, 9, step=5.0))
    # Brass insert boss in center
    out.append(f'<rect x="{sx-7:.1f}" y="{cy-15:.1f}" width="14" height="22" fill="#F2F2F2" stroke="#0A0A0A" stroke-width="1.1"/>')
    out.append(f'<rect x="{sx-3:.1f}" y="{cy-15:.1f}" width="6" height="17" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
    out.extend(_dim_h(sx - 45, sx + 45, cy + 36, wall_lbl, cy + 22, cy + 22))
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.4" fill="#222222">{_e(notes)}</text>')
    return out


def _draw_l_yoke_or_foot(
    x: float, y: float, w: float, h: float,
    l_lbl: str, h_lbl: str, t_lbl: str, notes: str,
    rocker: bool = False,
) -> List[str]:
    out: List[str] = []
    cx = x + w * 0.32
    cy = y + h * 0.50
    out.append(f'<text x="{cx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{"SIDE ROCKER PROFILE" if rocker else "L-YOKE SIDE VIEW"}</text>')
    if rocker:
        # Leaf-spring curved footplate with 15 deg toe-off rocker
        d = f"M {cx-78:.1f},{cy+18:.1f} L {cx+32:.1f},{cy+18:.1f} Q {cx+56:.1f},{cy+18:.1f} {cx+78:.1f},{cy-4:.1f} L {cx+73:.1f},{cy-11:.1f} Q {cx+52:.1f},{cy+9:.1f} {cx+32:.1f},{cy+9:.1f} L {cx-78:.1f},{cy+9:.1f} Z"
        out.append(f'<path d="{d}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
        for gx in (cx - 58, cx - 22, cx + 16, cx + 48):
            out.append(f'<rect x="{gx-7:.1f}" y="{cy+4:.1f}" width="14" height="5" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.8"/>')
        out.append(f'<text x="{cx+60:.1f}" y="{cy-16:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.6" font-weight="bold">15° ROCKER</text>')
        out.extend(_dim_h(cx - 78, cx + 78, cy + 34, l_lbl, cy + 18, cy - 4))
    else:
        # Monolithic L-Yoke with R4 fillet & PCD42 top boss
        d = f"M {cx-44:.1f},{cy-38:.1f} L {cx-24:.1f},{cy-38:.1f} L {cx-24:.1f},{cy+8:.1f} Q {cx-24:.1f},{cy+14:.1f} {cx-18:.1f},{cy+14:.1f} L {cx+46:.1f},{cy+14:.1f} L {cx+46:.1f},{cy+30:.1f} L {cx-44:.1f},{cy+30:.1f} Z"
        out.append(f'<path d="{d}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
        # Height lock serrations
        for i in range(6):
            sy_ = cy - 28 + i * 6
            out.append(f'<circle cx="{cx-34:.1f}" cy="{sy_:.1f}" r="2.2" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
        out.extend(_dim_v(cy - 38, cy + 30, cx - 58, h_lbl, cx - 44, cx - 44))
        out.extend(_dim_h(cx - 44, cx + 46, cy + 42, l_lbl, cy + 30, cy + 30))

    sx = x + w * 0.76
    out.append(f'<text x="{sx:.1f}" y="{y+12:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{"TOP GRF LAYOUT" if rocker else "TOP PCD42 FLANGE"}</text>')
    if rocker:
        out.append(f'<rect x="{sx-56:.1f}" y="{cy-26:.1f}" width="112" height="52" rx="22" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
        for px, py in ((sx-32, cy-11), (sx-32, cy+11), (sx+24, cy-12), (sx+24, cy+12)):
            out.append(f'<rect x="{px-6:.1f}" y="{py-5:.1f}" width="12" height="10" fill="#EEEEEE" stroke="#0A0A0A" stroke-width="0.9"/>')
        out.extend(_dim_v(cy - 26, cy + 26, sx + 66, t_lbl, sx + 52, sx + 52))
    else:
        out.extend(_pcd_circle(sx, cy, 34, 11, 24, 6, r_bolt=2.8, r_dowel=2.2, r_dowel_pcd=18))
        out.extend(_dim_h(sx - 34, sx + 34, cy + 46, t_lbl, cy, cy))
    out.append(f'<text x="{x+10:.1f}" y="{y+h-6:.1f}" font-family="sans-serif" font-size="7.4" fill="#222222">{_e(notes)}</text>')
    return out


# ---------------------------------------------------------------------------
# Sheet Definitions (18 EXO Parts + 12 GaitLite Parts)
# ---------------------------------------------------------------------------

def _build_sheets(preset: str) -> List[Dict[str, Any]]:
    exo_sheets = [
        {
            "filename": "EXO_FAB01_Pelvis_QDD_Parts.svg",
            "drawing_no": "EXO-FAB-01",
            "title": "12-DOF EXO — PART FABRICATION SHEET 1: PELVIS & QDD ACTUATOR (CNC)",
            "subtitle": "Individual Shop-Ready Orthographic / Hatched Section Drawings · ISO 286 Fits · GD&T · Hard Anodize Masking",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "sheet_idx": "1 of 3 (FAB)",
            "parts": [
                {
                    "pn": "PEL-101", "name": "Pelvic Spine Main Frame", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Type III Hard Anod.",
                    "gdt": ("□", "0.03", "A"), "ra": "Ra 1.6 / Rail Seat Ra 0.8", "spec": "2× MGN12H rail datum [A] · 4× M5 tie-bar bores (PEL-125/126 direct)",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "320.0 ±0.05", "110.0", "18.0 mm", "8× M3 rail tapped · 4× M5×0.8-6H ↧14 direct spine load path", holes=4, truss=True, datum_a=True),
                },
                {
                    "pn": "PEL-102", "name": "Telescoping Pelvis Width Arm (×2)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Hard Anod.",
                    "gdt": ("∥", "0.02", "A"), "ra": "Ra 1.6 / Bore Ra 0.8", "spec": "310–430 mm width range · 12× Ø6.05 H7 detent holes @ 10 mm pitch",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "190.0 ±0.05", "42.0 h7", "22.0 mm", "Keyed rail H7/g6 · Laser index marks @ 10 mm", holes=10, keyed=True, datum_a=True),
                },
                {
                    "pn": "PEL-103", "name": "Hip Actuator Mount Flange (×2)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Mask H7 Fits",
                    "gdt": ("⊥", "0.03", "A"), "ra": "Ra 0.8 datum / Ra 1.6", "spec": "6× M5×0.8-6H ↧12 (Heli-Coil opt) · 2× Ø4 H7 dowels · Ø74 H7 spigot",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø98.0 h7", "Ø26.0", "PCD Ø68.00", "14.0", 6, "6×M5-6H", "2×Ø4 H7", "Ø74 H7 ↧4.0"),
                },
                {
                    "pn": "PEL-125/126", "name": "Spotter Handle & BWS D-Ring Tie-Bar", "mat": "Ti-6Al-4V / Al 7075", "proc": "CNC + Forged D-Ring",
                    "gdt": ("⊕", "Ø0.10", "A"), "ra": "Ra 1.6 · Edges R1.5", "spec": "ISO 10535 ≥ 2,500 N static · Bolts DIRECT to PEL-101 spine (NO shell load!)",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "240.0 ±0.10", "32.0", "14.0 mm", "4× Ø5.5 thru + Ø4 H7 shear pins · Loctite 243 + Nord-Lock X5", holes=4, slots=True, datum_a=True),
                },
                {
                    "pn": "QDD-201", "name": "Finned QDD Stator Housing (×6)", "mat": "Al 7075-T651", "proc": "Turn-Mill · 24 Fins · Blk Anod.",
                    "gdt": ("◎", "0.015", "A"), "ra": "Ra 0.8 stator/CRB bore", "spec": "Ø80 H7 stator · Ø78 H7 RB8016/6013 · Ø26 bore · 6× M5 PCD68 + 6× M3 cap",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø94.0 (fins)", "Ø26.0", "PCD Ø68.00", "42.0", 6, "6×M5-6H", "2×Ø4 H7", "Ø80 H7 bore", fins=24),
                },
                {
                    "pn": "QDD-202", "name": "Sculpted Output Flange (×6)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Hard Anod.",
                    "gdt": ("◎", "0.010", "A"), "ra": "Ra 0.8 pilot/face", "spec": "6× M5×0.8-6H ↧11 on Ø52.00 PCD · 2× Ø4 H7 shear dowels · 6 pockets",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø76.0 h7", "Ø26.0", "PCD Ø52.00", "14.0", 6, "6×M5-6H", "2×Ø4 H7", "Ø42 g6 pilot", pockets=True),
                },
            ],
            "notes": [
                "1. ISO 2768-mK applies to all untoleranced dimensions. Break all sharp edges C0.2–C0.3 max unless noted.",
                "2. MASK ALL H7/g6/k6 bearing, spigot & dowel bores before Type III Hard Anodizing (25–40 µm).",
                "3. Install Heli-Coil / Keensert stainless inserts on M5 aluminum flanges requiring > 5 disassembly cycles.",
                "4. PEL-125/126 MUST bolt directly into PEL-101 aluminum spine; zero structural load on PC/ABS shells.",
                "5. CMM 100% check on Ø68/Ø52 PCD true position, flatness Datum [A], and H7 bore roundness before shipping.",
            ],
        },
        {
            "filename": "EXO_FAB02_Leg_Frame_Parts.svg",
            "drawing_no": "EXO-FAB-02",
            "title": "12-DOF EXO — PART FABRICATION SHEET 2: LEG FRAME & TELESCOPING PARTS",
            "subtitle": "Thigh (ASM-300) & Shank (ASM-400) Individual CNC / CFRP Fabrication Details · Coronal Neutral-Axis Drilling",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "sheet_idx": "2 of 3 (FAB)",
            "parts": [
                {
                    "pn": "THG-301", "name": "Upper Hip Clevis Yoke (×2)", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Hard Anod.",
                    "gdt": ("⊥", "0.025", "A"), "ra": "Ra 1.6 / Bore Ra 0.8", "spec": "6× Ø5.5 thru PCD Ø52 · 2× Ø4 H7 dowels · 36.2×28.2 socket ↧16 mm",
                    "draw": lambda x, y, w, h: _draw_clevis_yoke(x, y, w, h, "10.0 mm", "40×32 sock", "86.0 mm", "PCD Ø52 (6×M5)", 6, "2×Ø4 H7 dowel · G10 bond seat"),
                },
                {
                    "pn": "THG-302", "name": "Lower Knee Clevis + ICR Rail Seat", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Hard Anod.",
                    "gdt": ("□", "0.020", "A"), "ra": "Ra 0.8 ICR pocket", "spec": "6× M4-6H ↧10 PCD Ø68 · MGN12H ±15 mm ICR rail pocket · 2× Ø3 H7 dowels",
                    "draw": lambda x, y, w, h: _draw_clevis_yoke(x, y, w, h, "12.0 mm", "±15 ICR", "92.0 mm", "PCD Ø68 (6×M4)", 6, "MGN12H seat · reduces cuff shear −36%"),
                },
                {
                    "pn": "THG-304", "name": "Aero-Oval CFRP T700 Thigh Strut", "mat": "Toray T700 3K", "proc": "Bladder Mold · 3.2 mm wall",
                    "gdt": ("∥", "0.10", "A"), "ra": "Matte UV Clear", "spec": "36×28×3.2 mm wall · 8×1.4 mm cable raceway · Y-axis neutral detent bore!",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "166.0 ±0.2", "36×28", "3.2 wall", "Coronal neutral-axis Y-bored Ø6.05 detent · Wrap 0.5 mm G10 sleeve!", holes=1, keyed=True, datum_a=False),
                },
                {
                    "pn": "THG-305", "name": "Keyed Inner Thigh Slider (×2)", "mat": "Al 7075-T651", "proc": "CNC Mill · Hard Anod. + Laser",
                    "gdt": ("∥", "0.025", "A"), "ra": "Ra 0.8 sliding OD", "spec": "28.6×20.6 oval H7/g6 · 10× Ø6.05 H7 @10 mm pitch · 360–480 mm scale",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "240.0 ±0.05", "28.6 g6", "20.6 mm", "10× Ø6.05 H7 @10.0 ±0.03 · Laser depth marks · Key flat anti-rot.", holes=10, keyed=True, datum_a=True),
                },
                {
                    "pn": "THG-307", "name": "Split-Clamp Locking Collar (×2)", "mat": "Al 6061-T6", "proc": "CNC + Slit Saw · Teal Anod.",
                    "gdt": ("⊥", "0.03", "A"), "ra": "Ra 1.6 / Bore Ra 0.8", "spec": "2.0 mm pinch slit · 2× M5 ears · Ø6 H7 17-4PH detent pin + cam pivot",
                    "draw": lambda x, y, w, h: _draw_split_collar(x, y, w, h, "44.0 mm", "36.2×28.2 H7", "2.0 slit", "28.0 mm", "2×M5 Gr12.9 + Loctite 243"),
                },
                {
                    "pn": "SHK-401/402", "name": "Shank Upper & Ankle Clevis Yokes", "mat": "Al 7075-T651", "proc": "5-Axis CNC · Clear Hard Anod.",
                    "gdt": ("⊥", "0.025", "A"), "ra": "Ra 1.6 / Bore Ra 0.8", "spec": "Upper PCD Ø52 (6×M5) / Lower Ankle PCD Ø42 (6×M4) · 2× dowel pins ea.",
                    "draw": lambda x, y, w, h: _draw_clevis_yoke(x, y, w, h, "10.0 mm", "340–460", "82.0 mm", "PCD Ø52 / Ø42", 6, "0.5 mm G10 barrier + 140 mm cable loop"),
                },
            ],
            "notes": [
                "1. DRILLING CRITICAL: Bore detent cross-holes STRICTLY ALONG Y-AXIS (coronal neutral axis) — zero sagittal notch penalty.",
                "2. MANDATORY GALVANIC BARRIER: Bond 0.5 mm G10/GFRP sleeve (THG-303) to EVERY CFRP↔Al clamp interface before bolting.",
                "3. Verify anti-rotation keyway clearance (0.04–0.09 mm, ISO 286 H7/g6) over full 120 mm telescoping stroke.",
                "4. All leg clevis dowel pins (ISO 2338 Ø4 / Ø3 m6) press into H7 bores with chamfer lead-in; NO force across CFRP walls.",
                "5. Deburr CFRP edges using diamond wet stone; seal cut carbon ends with thin epoxy to stop delamination.",
            ],
        },
        {
            "filename": "EXO_FAB03_Foot_Cuff_Mold_Parts.svg",
            "drawing_no": "EXO-FAB-03",
            "title": "12-DOF EXO — PART FABRICATION SHEET 3: FOOT, CUFFS, SHELLS & ISOLATORS",
            "subtitle": "Ti-6Al-4V Ankle Yoke, CFRP Footplate, GRF Sub-Deck, PA12-CF30 Cuff, PC/ABS Molded Shell & G10 Sleeve",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "sheet_idx": "3 of 3 (FAB)",
            "parts": [
                {
                    "pn": "FT-502B", "name": "Monolithic Ankle L-Yoke (×2)", "mat": "Ti-6Al-4V Gr 5", "proc": "5-Axis CNC · Shot Peen + Passiv.",
                    "gdt": ("⊥", "0.020", "A"), "ra": "Ra 0.8 fillet R4.0", "spec": "PCD Ø42 (6×M4) + 2× Ø3 H7 dowels · 65–95 mm ankle height @ 5 mm pitch",
                    "draw": lambda x, y, w, h: _draw_l_yoke_or_foot(x, y, w, h, "90.0 mm", "68.0 mm", "Ø56 / PCD42", "SF 7649 activator REQUIRED before Loctite 243/263 on Ti-6Al-4V!", rocker=False),
                },
                {
                    "pn": "FT-501", "name": "CFRP Leaf-Spring Footplate (×2)", "mat": "Toray T700 3K", "proc": "Autoclave / Comp. Mold",
                    "gdt": ("⌓", "0.30", "A"), "ra": "Matte Clear UV", "spec": "260×92×4.5 mm · 15° toe-off rocker · 4× GRF pockets · 85–112 mm slots",
                    "draw": lambda x, y, w, h: _draw_l_yoke_or_foot(x, y, w, h, "260.0 ±0.3", "15° toe-off", "92.0 mm", "4× FC22 GRF seats · Shore 55A rubber outsole pad", rocker=True),
                },
                {
                    "pn": "FT-504", "name": "GRF Sub-Deck & Shoe Adjuster", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Hard Anod.",
                    "gdt": ("□", "0.030", "A"), "ra": "Ra 1.6 / Rail Ra 0.8", "spec": "220–300 mm (EU 35–46) · 5 mm pitch · Ø4 side quick-pin + 4× M4 clamp",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "220–300 mm", "72.0", "10.0 mm", "Flush rail + side Ø4 quick-pin · 4× GH-4P GRF routing grooves", holes=8, slots=True, datum_a=True),
                },
                {
                    "pn": "THG-309", "name": "Ergonomic Thigh/Shank Cuff (×4)", "mat": "PA12-CF30", "proc": "SLS / Inj. Mold · 3.2 wall",
                    "gdt": ("⌓", "0.25", "A"), "ra": "Bead-Blast Matte", "spec": "R68×88 mm · 4× M4 steel backing plate · cam-ratchet boss · NO LOCTITE!",
                    "draw": lambda x, y, w, h: _draw_curved_shell_or_cuff(x, y, w, h, "136.0 mm", "88.0", "3.2 wall", "CRITICAL: NO anaerobic Loctite on PA12-CF! Use Nyloc / steel plate", louvers=False, slots=True),
                },
                {
                    "pn": "PEL-108", "name": "Rear Backpack Clamshell (Mold)", "mat": "PC/ABS UL94 V-0", "proc": "Inj. Mold · 2.0° Draft",
                    "gdt": ("⌓", "0.20", "A"), "ra": "SPI C-2 / Matte", "spec": "2.5±0.1 mm wall · 35° louvers · 6× M3 brass inserts · Ø2.15 EPDM groove",
                    "draw": lambda x, y, w, h: _draw_curved_shell_or_cuff(x, y, w, h, "264.0 mm", "198.0", "2.5 ±0.1", "NO Loctite on PC/ABS! Heat-set brass insert @ 230°C · 20% EPDM sqz", louvers=True, slots=False),
                },
                {
                    "pn": "THG-303", "name": "G10/GFRP Galvanic Sleeve (×4)", "mat": "FR-4 / G10", "proc": "CNC Tube · 0.5 mm wall",
                    "gdt": ("○", "0.05", "A"), "ra": "Ra 1.6 · C0.3 lead-in", "spec": "36.05×28.05×0.5 mm · >10 MΩ barrier · Blocks CFRP↔Al pitting corrosion",
                    "draw": lambda x, y, w, h: _draw_split_collar(x, y, w, h, "36.05 mm", "35.05 ID", "0.5 wall", "14.0 mm", "Epoxy film bonded · Zero bare carbon"),
                },
            ],
            "notes": [
                "1. PLASTIC CRAZING BAN: NEVER apply anaerobic Loctite (222/243/263) to PC/ABS or PA12-CF30; causes stress cracking!",
                "2. PASSIVE METAL ACTIVATOR: Apply Loctite SF 7649 primer on Ti-6Al-4V (FT-502B) & SS304/A4-80 before threadlocker.",
                "3. Molding: Uniform 2.5±0.1 mm nominal wall, 2.0° external draft, max rib thickness 0.6× wall (1.5 mm) to avoid sink.",
                "4. Brass heat-set inserts: Press vertically at 220–240°C (PC/ABS) / 260–280°C (PA12-CF); cool 60 s undisturbed.",
                "5. All skin-contact TPU pads comply with ISO 10993-5/-10 cytotoxicity & sensitization requirements.",
            ],
        },
    ]

    gl_sheets = [
        {
            "filename": "GW1_FAB01_Spine_Wings_QDD_Parts.svg",
            "drawing_no": "GW1-FAB-01",
            "title": "GAITLITE-W1 — PART FABRICATION SHEET 1: SPINE, WINGS & QDD MOTOR PARTS",
            "subtitle": "Lightweight (2.364 kg ≤ 2.50 kg) Individual CNC Fabrication Details · Exact ISO 286 Fits · 6.00:1 Planetary Pod",
            "project": "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)",
            "sheet_idx": "1 of 2 (FAB)",
            "parts": [
                {
                    "pn": "LW-102", "name": "CNC Rear Spine Arch", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Type III Clear",
                    "gdt": ("□", "0.05", "A"), "ra": "Ra 1.6 datum seat", "spec": "208×66×6 mm · 4× M2.5-6H PCB standoffs · 2× Ø2.5 H7 Poka-Yoke pins",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "208.0 ±0.05", "66.0", "6.0 mm", "4× M2.5-6H standoffs (0.45 Nm) · 2× Ø2.5 Poka-Yoke · Star-GND @ MH1", holes=4, truss=True, datum_a=True),
                },
                {
                    "pn": "LW-111", "name": "CNC Waist Wing (×2)", "mat": "Al 7075-T6", "proc": "5-Axis CNC · Champagne Anod.",
                    "gdt": ("⊥", "0.03", "A"), "ra": "Ra 0.8 flange", "spec": "Ø66 hip boss · Ø54 H7 pilot ↧3 · 6× M3-6H ↧8 PCD Ø58 · 2× Ø3 H7 dowels",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø66.0 boss", "Ø18.0", "PCD Ø58.00", "9.5", 6, "6×M3-6H", "2×Ø3 H7", "Ø54 H7 ↧3.0"),
                },
                {
                    "pn": "LW-112", "name": "Waist Width Detent Clamp (×2)", "mat": "Al 6061-T6", "proc": "3-Axis CNC · Teal Anod.",
                    "gdt": ("∥", "0.03", "A"), "ra": "Ra 1.6", "spec": "330–420 mm ANSUR II range · 2× M4-6H · Ø5.0 H7 detent bore",
                    "draw": lambda x, y, w, h: _draw_split_collar(x, y, w, h, "38.0 mm", "22.2×9.7 H7", "1.5 slit", "22.0 mm", "2×M4×12 · 3.0 Nm + 243"),
                },
                {
                    "pn": "LW-201", "name": "Finned QDD Stator Housing (×2)", "mat": "Al 7075-T6", "proc": "Turn-Mill · 24 Fins · Blk Anod.",
                    "gdt": ("◎", "0.015", "A"), "ra": "Ra 0.8 bearing seats", "spec": "Ø68×20 mm · Ø54 H7 stator · Ø24 H7 6802ZZ · Ø55 H7 RB3510 · 6× M3",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø68.0 (fins)", "Ø24.0 H7", "PCD Ø58.00", "20.0", 6, "6×M3-6H", "2×Ø3 H7", "Ø54 H7 bore", fins=24),
                },
                {
                    "pn": "LW-204", "name": "4140 Rotor Bell & Sun Shaft (×2)", "mat": "4140 HT 38 HRC", "proc": "CNC Lathe + Cyl. Grind",
                    "gdt": ("◎", "0.008", "A"), "ra": "Ra 0.8 journals", "spec": "Ø52×14 mm · Ø15 k6 (6802ZZ) · Ø12 k6 sun gear · 14× N52SH pocket",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø52.0 OD", "Ø12.0 k6", "N52SH 14-pole", "14.0", 6, "Loctite 609", "Ø15 k6", "0.6 airgap"),
                },
                {
                    "pn": "LW-208", "name": "3-Pin Planet Carrier / Output (×2)", "mat": "Al 7075-T6", "proc": "5-Axis CNC · Hard Anod.",
                    "gdt": ("◎", "0.010", "A"), "ra": "Ra 0.8 pin bores", "spec": "Ø44×13.5 mm · Ø38.4 g6 · 3× Ø6 H7 @ R13.5 ±0.015 · 6× M3-6H PCD Ø35",
                    "draw": lambda x, y, w, h: _draw_flange_pair(x, y, w, h, "Ø44.0", "Ø12.0", "PCD Ø35.00", "13.5", 6, "6×M3-6H", "3×Ø6 H7", "Ø38.4 g6", pockets=True),
                },
            ],
            "notes": [
                "1. ISO 2768-mK for untoleranced dimensions. Mask Ø54 H7 / Ø24 H7 / Ø55 H7 / Ø38.4 g6 before anodizing.",
                "2. Gear train match: Ring Z=60 / Planet Z=24 (×3) / Sun Z=12, m=0.85, DIN 6 (exact 12 + 2×24 = 60, 6.00:1).",
                "3. Press 6802ZZ & THK RB3510 bearings ONLY on mated race with Loctite 609 (thin film, zero raceway contamination).",
                "4. Fastener consolidation: Single M3 hex key covers LW-111, LW-201, LW-208, LW-301 & cover bosses.",
            ],
        },
        {
            "filename": "GW1_FAB02_Leg_Arm_Mold_Parts.svg",
            "drawing_no": "GW1-FAB-02",
            "title": "GAITLITE-W1 — PART FABRICATION SHEET 2: LEG ARM, SLIDER & MOLDED SHELLS",
            "subtitle": "Hip Output Arm + Passive Abd. Hinge, CFRP Blade, G10 Sleeve, Clamp Collar, Slider, Paddle & Clamshell",
            "project": "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)",
            "sheet_idx": "2 of 2 (FAB)",
            "parts": [
                {
                    "pn": "LW-301", "name": "Hip Output Arm + Abd. Hinge", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Clear Anod.",
                    "gdt": ("⊥", "0.025", "A"), "ra": "Ra 1.6 / Bore Ra 0.8", "spec": "PCD Ø35 (6×Ø3.4) · 2× Ø3 H7 dowels · Ø6 H7 ±12° abd. hinge · 25×12 sock.",
                    "draw": lambda x, y, w, h: _draw_clevis_yoke(x, y, w, h, "8.0 mm", "25×12 sock", "74.0 mm", "PCD Ø35 (6×M3)", 6, "Ø6 H7 passive abd. hinge (±12° stop)"),
                },
                {
                    "pn": "LW-303/302", "name": "CFRP Thigh Blade + G10 Sleeve", "mat": "T700 + G10", "proc": "Bladder Mold + 0.5 mm G10",
                    "gdt": ("∥", "0.10", "A"), "ra": "Matte UV Clear", "spec": "24×14×2.5 mm aero-oval · L=185 mm · 0.5 mm G10 galvanic sleeve required",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "185.0 ±0.2", "24×14", "2.5 wall", "Epoxy-bonded LW-302 G10 0.5 mm sleeve at clamp seat · >10 MΩ", holes=0, keyed=True, datum_a=False),
                },
                {
                    "pn": "LW-304", "name": "Split Clamp Collar (×2)", "mat": "Al 6061-T6", "proc": "CNC + Slit Saw · Teal Anod.",
                    "gdt": ("⊥", "0.03", "A"), "ra": "Ra 1.6", "spec": "35×24×15 mm · 2.0 mm pinch slit · M4 ear · Ø5.2 plunger boss",
                    "draw": lambda x, y, w, h: _draw_split_collar(x, y, w, h, "35.0 mm", "24.2×14.2 H7", "2.0 slit", "15.0 mm", "1×M4×14 · 3.0 Nm + 243"),
                },
                {
                    "pn": "LW-306", "name": "Keyed Thigh Length Slider (×2)", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Clear Hard Anod.",
                    "gdt": ("∥", "0.025", "A"), "ra": "Ra 0.8 sliding OD", "spec": "19×9.0 mm keyed · 6× Ø5.1 H7 @10 mm pitch · 60 mm tool-free stroke",
                    "draw": lambda x, y, w, h: _draw_beam_or_rail(x, y, w, h, "140.0 ±0.05", "19.0 g6", "9.0 mm", "6× Ø5.1 H7 @10.0 mm · Anti-rotation flat · Detent pull ≥ 400 N", holes=6, keyed=True, datum_a=True),
                },
                {
                    "pn": "LW-307", "name": "Concentric Clevis Paddle Yoke", "mat": "Al 7075-T6", "proc": "3-Axis CNC · Pearl Coat",
                    "gdt": ("⊥", "0.03", "A"), "ra": "Ra 1.6", "spec": "R56–61.5 mm yoke · ±8° self-align pivot · 2× M4 steel-insert mounts",
                    "draw": lambda x, y, w, h: _draw_clevis_yoke(x, y, w, h, "6.0 mm", "R56–61.5", "58.0 mm", "2×M4 Pivot", 4, "Matches thigh contour · Zero hotspot"),
                },
                {
                    "pn": "LW-308/104", "name": "PA12-CF Paddle & PC/ABS Shell", "mat": "PA12-CF / PC-ABS", "proc": "SLS / Inj. Mold · 2.0° Draft",
                    "gdt": ("⌓", "0.20", "A"), "ra": "Matte / SPI C-2", "spec": "Paddle R52×76 (124 cm²) · Shell 2.5 wall · 4× M3 brass insert · NO LOCTITE!",
                    "draw": lambda x, y, w, h: _draw_curved_shell_or_cuff(x, y, w, h, "112.0 mm", "76.0", "2.5 wall", "NO anaerobic Loctite on PC/ABS & PA12-CF! Brass insert @ 230°C", louvers=False, slots=True),
                },
            ],
            "notes": [
                "1. Molded/SLS parts (LW-104, LW-308): NEVER apply Loctite 222/243/263 directly on polymer; use brass inserts or Nyloc.",
                "2. Lightweight DFA: Total 62 machine screws consolidated into M2.5 (4), M3 (44), M4 (14) — 3 hex keys total!",
                "3. Always fit LW-302 G10/GFRP 0.5 mm sleeve on LW-303 CFRP blade before tightening LW-304 Al 6061 split collar.",
                "4. All skin-contact cushions (LW-101, LW-309) certified to ISO 10993-5/-10; 32/38 mm twin-tab QR straps ≥ 350 N shear.",
            ],
        },
    ]

    if preset == "exo12dof":
        return exo_sheets
    if preset == "gaitlite":
        return gl_sheets
    if preset == "all":
        return exo_sheets + gl_sheets
    raise ValueError(f"Unknown preset: {preset}")


def _render_sheet_svg(sheet: Dict[str, Any]) -> str:
    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        '  <marker id="arrR" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0.8 L5.5,3 L0,5.2 Z" fill="#111111"/></marker>',
        '  <marker id="arrL" markerWidth="6" markerHeight="6" refX="1" refY="3" orient="auto"><path d="M5.5,0.8 L0,3 L5.5,5.2 Z" fill="#111111"/></marker>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        # Outer ISO 5457 trim & inner drawing frame
        f'<rect x="{MARGIN}" y="{MARGIN}" width="{W-2*MARGIN}" height="{H-2*MARGIN}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<rect x="{MARGIN+14}" y="{MARGIN+14}" width="{W-2*MARGIN-28}" height="{H-2*MARGIN-28}" fill="none" stroke="#0A0A0A" stroke-width="1.0"/>',
    ]

    # ISO 5457 zone indices: 1..16 across X, A..M across Y
    inner_x, inner_y = MARGIN + 14, MARGIN + 14
    inner_w, inner_h = W - 2 * MARGIN - 28, H - 2 * MARGIN - 28
    for i in range(16):
        zx = inner_x + (i + 0.5) * (inner_w / 16.0)
        p.append(f'<text x="{zx:.1f}" y="{MARGIN+10.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
        p.append(f'<text x="{zx:.1f}" y="{H-MARGIN-3.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
        if i > 0:
            lx = inner_x + i * (inner_w / 16.0)
            p.append(f'<line x1="{lx:.1f}" y1="{MARGIN}" x2="{lx:.1f}" y2="{inner_y}" stroke="#0A0A0A" stroke-width="0.6"/>')
            p.append(f'<line x1="{lx:.1f}" y1="{inner_y+inner_h}" x2="{lx:.1f}" y2="{H-MARGIN}" stroke="#0A0A0A" stroke-width="0.6"/>')
    for j, ch in enumerate("ABCDEFGHIJKLM"):
        zy = inner_y + (j + 0.5) * (inner_h / 13.0)
        p.append(f'<text x="{MARGIN+7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')
        p.append(f'<text x="{W-MARGIN-7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')
        if j > 0:
            ly = inner_y + j * (inner_h / 13.0)
            p.append(f'<line x1="{MARGIN}" y1="{ly:.1f}" x2="{inner_x}" y2="{ly:.1f}" stroke="#0A0A0A" stroke-width="0.6"/>')
            p.append(f'<line x1="{inner_x+inner_w}" y1="{ly:.1f}" x2="{W-MARGIN}" y2="{ly:.1f}" stroke="#0A0A0A" stroke-width="0.6"/>')

    # Header band
    p.append(f'<text x="{inner_x+16}" y="{inner_y+26}" font-family="sans-serif" font-size="18" font-weight="bold" fill="#0A0A0A">{_e(sheet["title"])}</text>')
    p.append(f'<text x="{inner_x+16}" y="{inner_y+42}" font-family="sans-serif" font-size="10.0" fill="#444444">{_e(sheet["subtitle"])}</text>')
    p.append(f'<line x1="{inner_x}" y1="{inner_y+52}" x2="{inner_x+inner_w}" y2="{inner_y+52}" stroke="#0A0A0A" stroke-width="1.1"/>')

    # 3 x 2 Grid of Individual Part Fabrication Cells
    gap = 12
    cols, rows = 3, 2
    grid_x = inner_x + 12
    grid_y = inner_y + 62
    cell_w = (inner_w - 24 - (cols - 1) * gap) / cols
    cell_h = 376.0
    for idx, part in enumerate(sheet["parts"]):
        r, c = idx // cols, idx % cols
        cx = grid_x + c * (cell_w + gap)
        cy = grid_y + r * (cell_h + gap)
        p.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_w:.1f}" height="{cell_h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
        # Header strip
        p.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_w:.1f}" height="32" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<text x="{cx+8:.1f}" y="{cy+14:.1f}" font-family="sans-serif" font-size="10.5" font-weight="bold" fill="#0A0A0A">{_e(part["pn"])} · {_e(part["name"])}</text>')
        p.append(f'<text x="{cx+8:.1f}" y="{cy+27:.1f}" font-family="sans-serif" font-size="8.0" fill="#333333">{_e(part["mat"])}  |  {_e(part["proc"])}</text>')
        # Drawing canvas inside cell
        p.extend(part["draw"](cx + 4, cy + 36, cell_w - 8, cell_h - 86))
        # Footer strip with GD&T box + Ra + spec
        fy = cy + cell_h - 46
        p.append(f'<rect x="{cx:.1f}" y="{fy:.1f}" width="{cell_w:.1f}" height="46" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="0.8"/>')
        gsym, gtol, gdat = part["gdt"]
        p.append(_gdt_box(cx + 8, fy + 6, gsym, gtol, gdat))
        p.append(f'<text x="{cx+96:.1f}" y="{fy+16:.1f}" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#111111">{_e(part["ra"])}</text>')
        p.append(f'<text x="{cx+8:.1f}" y="{fy+36:.1f}" font-family="sans-serif" font-size="7.8" fill="#222222">{_e(part["spec"])}</text>')

    # Bottom Band: Fabrication Schedule Table + General Notes + ISO 7200 Title Block
    by = grid_y + rows * (cell_h + gap) + 8
    bh = (inner_y + inner_h) - by - 8

    # Left: Machining/Molding Schedule Table
    tw = 610.0
    col_ws = [82, 178, 108, 140, 102]
    headers = ["PART NO", "NAME", "MATERIAL", "PROCESS / FINISH", "GD&T / Ra"]
    p.append(f'<rect x="{grid_x:.1f}" y="{by:.1f}" width="{tw:.1f}" height="20" fill="#0A0A0A"/>')
    p.append(f'<text x="{grid_x+8:.1f}" y="{by+13.5:.1f}" font-family="sans-serif" font-size="8.5" font-weight="bold" fill="#FFFFFF">FABRICATION, SURFACE FINISH &amp; CMM INSPECTION SCHEDULE</text>')
    hy = by + 20
    p.append(f'<rect x="{grid_x:.1f}" y="{hy:.1f}" width="{tw:.1f}" height="18" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.8"/>')
    xc = grid_x
    for lbl, cw_ in zip(headers, col_ws):
        p.append(f'<text x="{xc+5:.1f}" y="{hy+12.5:.1f}" font-family="sans-serif" font-size="7.6" font-weight="bold">{_e(lbl)}</text>')
        xc += cw_
    row_h = min(22.0, (bh - 42) / max(1, len(sheet["parts"])))
    for ri, part in enumerate(sheet["parts"]):
        ry = hy + 18 + ri * row_h
        fill = "#F8F8F8" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="{grid_x:.1f}" y="{ry:.1f}" width="{tw:.1f}" height="{row_h:.1f}" fill="{fill}" stroke="#777777" stroke-width="0.6"/>')
        gsym, gtol, gdat = part["gdt"]
        vals = [part["pn"], part["name"], part["mat"], part["proc"], f"{gsym} {gtol} [{gdat}]"]
        xc = grid_x
        for v, cw_ in zip(vals, col_ws):
            p.append(f'<text x="{xc+5:.1f}" y="{ry+row_h*0.65:.1f}" font-family="sans-serif" font-size="7.4">{_e(v)}</text>')
            xc += cw_

    # Middle: General Fabrication Notes
    nx = grid_x + tw + 12
    nw = 532.0
    p.append(f'<rect x="{nx:.1f}" y="{by:.1f}" width="{nw:.1f}" height="{bh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<rect x="{nx:.1f}" y="{by:.1f}" width="{nw:.1f}" height="20" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.8"/>')
    p.append(f'<text x="{nx+8:.1f}" y="{by+13.5:.1f}" font-family="sans-serif" font-size="8.5" font-weight="bold">GENERAL FABRICATION, TOLERANCE &amp; SAFETY NOTES (ISO 2768-mK)</text>')
    for ni, note in enumerate(sheet["notes"]):
        p.append(f'<text x="{nx+8:.1f}" y="{by+38+ni*22:.1f}" font-family="sans-serif" font-size="8.0" fill="#111111">{_e(note)}</text>')

    # Right: ISO 7200 Title Block
    tb_x = inner_x + inner_w - 418
    tb_w = 410.0
    p.append(f'<rect x="{tb_x:.1f}" y="{by:.1f}" width="{tb_w:.1f}" height="{bh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.append(f'<rect x="{tb_x:.1f}" y="{by:.1f}" width="{tb_w:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{tb_x+tb_w/2:.1f}" y="{by+16:.1f}" text-anchor="middle" font-family="sans-serif" font-size="10.0" font-weight="bold" fill="#FFFFFF">PROTOTYPE — FOR CNC / MOLD RFQ</text>')
    p.append(f'<text x="{tb_x+10:.1f}" y="{by+42:.1f}" font-family="sans-serif" font-size="7.2" fill="#555555">PROJECT</text>')
    p.append(f'<text x="{tb_x+10:.1f}" y="{by+56:.1f}" font-family="sans-serif" font-size="9.5" font-weight="bold">{_e(sheet["project"])}</text>')
    p.append(f'<line x1="{tb_x:.1f}" y1="{by+66:.1f}" x2="{tb_x+tb_w:.1f}" y2="{by+66:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{tb_x+10:.1f}" y="{by+80:.1f}" font-family="sans-serif" font-size="7.2" fill="#555555">DRAWING TITLE</text>')
    p.append(f'<text x="{tb_x+10:.1f}" y="{by+96:.1f}" font-family="sans-serif" font-size="9.0" font-weight="bold">{_e(sheet["drawing_no"])} · 6 INDIVIDUAL FABRICATION PARTS</text>')
    p.append(f'<line x1="{tb_x:.1f}" y1="{by+108:.1f}" x2="{tb_x+tb_w:.1f}" y2="{by+108:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    # Bottom metadata row
    meta = [("DWG NO", sheet["drawing_no"], 108), ("UNITS", "mm", 52), ("SIZE", "A1", 44), ("REV", "4.0", 48), ("SHEET", sheet["sheet_idx"], 158)]
    xc = tb_x
    for lbl, val, mw in meta:
        p.append(f'<line x1="{xc:.1f}" y1="{by+108:.1f}" x2="{xc:.1f}" y2="{by+bh:.1f}" stroke="#0A0A0A" stroke-width="0.7"/>')
        p.append(f'<text x="{xc+6:.1f}" y="{by+122:.1f}" font-family="sans-serif" font-size="6.8" fill="#555555">{lbl}</text>')
        p.append(f'<text x="{xc+6:.1f}" y="{by+142:.1f}" font-family="sans-serif" font-size="9.2" font-weight="bold">{_e(val)}</text>')
        xc += mw

    p.append("</svg>")
    return "\n".join(p)


def generate_part_fabrication_sheets(preset: str, out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sheets = _build_sheets(preset)
    written: List[str] = []
    part_numbers: List[str] = []
    for sh in sheets:
        svg_path = out_dir / sh["filename"]
        svg_path.write_text(_render_sheet_svg(sh), encoding="utf-8")
        written.append(str(svg_path))
        part_numbers.extend(pt["pn"] for pt in sh["parts"])
    return {
        "ok": True,
        "preset": preset,
        "sheet_count": len(sheets),
        "part_count": len(part_numbers),
        "parts": part_numbers,
        "svg_paths": written,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ISO 128 Individual Part-by-Part Fabrication Sheet Generator")
    ap.add_argument("--preset", choices=["exo12dof", "gaitlite", "all"], default="all")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args(argv)
    rep = generate_part_fabrication_sheets(args.preset, args.out_dir)
    print(json.dumps(rep, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
