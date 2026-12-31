#!/usr/bin/env python3
"""Pure Python 3 stdlib ISO 128 / ISO 5457 / ISO 7200 Monochrome Technical Drawing SVG Engine.

Zero external dependencies. Produces crisp vector A1 landscape (.svg) engineering sheets with:
  - ISO 5457 border, filing margin, centering ticks, and 1..16 x A..M (skip I) zone grid
  - ISO 7200 bottom-right title block w/ revision table & inverted black status banner
  - ISO 128 line-weight hierarchy (outline/visible/hidden/thin/centerline/explode)
  - SVG <pattern> monochrome section hatching (45°, 135°, cross-hatch, wide, dense)
  - Stacked dimension lines with filled arrowheads, section cutting-plane arrows & leader callouts
  - Crisp monochrome engineering tables (PRINCIPAL PARTICULARS, CHECKS, BOM, NOTES)
"""

from __future__ import annotations

import argparse
import html
import json
import math
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

Point2D = Tuple[float, float]
Polyline = Sequence[Point2D]

ZONE_ROWS = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M"]


def _esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


class IsoDrawingSheet:
    """ISO A1 landscape vector SVG drawing composer (user units = mm, 841 x 594)."""

    def __init__(
        self,
        width: float = 841.0,
        height: float = 594.0,
        drawing_no: str = "GW1-GA-101",
        title: str = "GENERAL ARRANGEMENT",
        subtitle: str = "Full assembly elevations, plan, particulars and checks",
        project: str = "GAITLITE-W1 1.92 kg DAILY WALKING-ASSIST HIP EXOSKELETON",
        status: str = "PROTOTYPE — FOR DFM / RFQ REVIEW",
        scale: str = "1:2",
        size: str = "A1",
        rev: str = "B",
        sheet_no: str = "1 of 4",
        date: str = "2026-12-26",
        units: str = "mm",
        origin: str = "Cut and projected from 3D B-Rep model",
    ) -> None:
        self.w = width
        self.h = height
        self.margin = 14.0
        self.drawing_no = drawing_no
        self.title = title
        self.subtitle = subtitle
        self.project = project
        self.status = status
        self.scale = scale
        self.size = size
        self.rev = rev
        self.sheet_no = sheet_no
        self.date = date
        self.units = units
        self.origin = origin
        self._defs: List[str] = []
        self._body: List[str] = []
        self._init_defs()

    def _init_defs(self) -> None:
        self._defs.extend([
            '<pattern id="hatch45" width="3.2" height="3.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<line x1="0" y1="0" x2="0" y2="3.2" stroke="#181818" stroke-width="0.22"/></pattern>',
            '<pattern id="hatch135" width="3.0" height="3.0" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">'
            '<line x1="0" y1="0" x2="0" y2="3.0" stroke="#181818" stroke-width="0.22"/></pattern>',
            '<pattern id="hatch_wide" width="5.2" height="5.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<line x1="0" y1="0" x2="0" y2="5.2" stroke="#222222" stroke-width="0.22"/></pattern>',
            '<pattern id="hatch_cross" width="3.2" height="3.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<line x1="0" y1="0" x2="0" y2="3.2" stroke="#181818" stroke-width="0.20"/>'
            '<line x1="0" y1="0" x2="3.2" y2="0" stroke="#181818" stroke-width="0.20"/></pattern>',
            '<marker id="arrowEnd" viewBox="0 0 10 6" refX="10" refY="3" markerWidth="6" markerHeight="3.6" orient="auto">'
            '<polygon points="0,0 10,3 0,6" fill="#0A0A0A"/></marker>',
            '<marker id="arrowStart" viewBox="0 0 10 6" refX="0" refY="3" markerWidth="6" markerHeight="3.6" orient="auto">'
            '<polygon points="10,0 0,3 10,6" fill="#0A0A0A"/></marker>',
        ])

    def add_raw(self, svg_frag: str) -> None:
        self._body.append(svg_frag)

    def draw_border_and_zones(self) -> None:
        m = self.margin
        iw = self.w - 2 * m
        ih = self.h - 2 * m
        self._body.append(f'<rect x="0" y="0" width="{self.w}" height="{self.h}" fill="#FFFFFF"/>')
        # Outer trim frame + inner thick ISO 5457 border
        self._body.append(f'<rect x="2" y="2" width="{self.w-4}" height="{self.h-4}" fill="none" stroke="#0A0A0A" stroke-width="0.35"/>')
        self._body.append(f'<rect x="{m}" y="{m}" width="{iw}" height="{ih}" fill="none" stroke="#0A0A0A" stroke-width="0.85"/>')
        self._body.append(f'<rect x="{m-6}" y="{m-6}" width="{iw+12}" height="{ih+12}" fill="none" stroke="#0A0A0A" stroke-width="0.30"/>')

        # 1..16 horizontal zones
        dx = iw / 16.0
        for i in range(16):
            zx = m + i * dx
            cx = zx + dx * 0.5
            if i > 0:
                self._body.append(f'<line x1="{zx:.2f}" y1="{m-6}" x2="{zx:.2f}" y2="{m}" stroke="#0A0A0A" stroke-width="0.3"/>')
                self._body.append(f'<line x1="{zx:.2f}" y1="{self.h-m}" x2="{zx:.2f}" y2="{self.h-m+6}" stroke="#0A0A0A" stroke-width="0.3"/>')
            for yy in (m - 1.9, self.h - m + 4.3):
                self._body.append(f'<text x="{cx:.2f}" y="{yy:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.1" text-anchor="middle" fill="#111111">{i+1}</text>')

        # A..M (skip I) vertical zones
        dy = ih / len(ZONE_ROWS)
        for j, ch in enumerate(ZONE_ROWS):
            zy = m + j * dy
            cy = zy + dy * 0.5 + 1.0
            if j > 0:
                self._body.append(f'<line x1="{m-6}" y1="{zy:.2f}" x2="{m}" y2="{zy:.2f}" stroke="#0A0A0A" stroke-width="0.3"/>')
                self._body.append(f'<line x1="{self.w-m}" y1="{zy:.2f}" x2="{self.w-m+6}" y2="{zy:.2f}" stroke="#0A0A0A" stroke-width="0.3"/>')
            for xx in (m - 3.0, self.w - m + 3.0):
                self._body.append(f'<text x="{xx:.2f}" y="{cy:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.1" text-anchor="middle" fill="#111111">{ch}</text>')

        # Centering marks
        mx, my = self.w * 0.5, self.h * 0.5
        for x1, y1, x2, y2 in [
            (mx, m - 6, mx, m + 4),
            (mx, self.h - m - 4, mx, self.h - m + 6),
            (m - 6, my, m + 4, my),
            (self.w - m - 4, my, self.w - m + 6, my),
        ]:
            self._body.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#0A0A0A" stroke-width="0.75"/>')

    def draw_title_block(
        self,
        revisions: Optional[Sequence[Tuple[str, str, str, str]]] = None,
        x: Optional[float] = None,
        y: Optional[float] = None,
        w: float = 186.0,
    ) -> None:
        revs = list(revisions or [
            (self.rev, self.date, "Issued from verified 3D B-Rep model", "Review"),
        ])
        tx = self.w - self.margin - w if x is None else x
        rh = 4.6
        rev_h = (len(revs) + 1) * rh
        total_h = rev_h + 11.0 + 18.0 + 21.0 + 17.0
        ty = self.h - self.margin - total_h if y is None else y

        self._body.append(f'<rect x="{tx:.2f}" y="{ty:.2f}" width="{w:.2f}" height="{total_h:.2f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.8"/>')

        # Revision rows
        cw = [12.0, 24.0, w - 58.0, 22.0]
        ry = ty
        self._body.append(f'<line x1="{tx:.2f}" y1="{ry+rh:.2f}" x2="{tx+w:.2f}" y2="{ry+rh:.2f}" stroke="#0A0A0A" stroke-width="0.45"/>')
        cx = tx
        for label, colw in zip(("REV", "DATE", "CHANGE", "STATUS"), cw):
            self._body.append(f'<text x="{cx+1.5:.2f}" y="{ry+3.3:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.3" font-weight="bold" fill="#111">{label}</text>')
            cx += colw
        ry += rh
        for rrow in revs:
            cx = tx
            for val, colw in zip(rrow, cw):
                self._body.append(f'<text x="{cx+1.5:.2f}" y="{ry+3.3:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.4" fill="#111">{_esc(val)}</text>')
                cx += colw
            ry += rh
            self._body.append(f'<line x1="{tx:.2f}" y1="{ry:.2f}" x2="{tx+w:.2f}" y2="{ry:.2f}" stroke="#0A0A0A" stroke-width="0.3"/>')

        # Inverted black status banner
        self._body.append(f'<rect x="{tx:.2f}" y="{ry:.2f}" width="{w:.2f}" height="11.0" fill="#0A0A0A"/>')
        self._body.append(f'<text x="{tx+w*0.5:.2f}" y="{ry+7.3:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="5.6" font-weight="bold" text-anchor="middle" fill="#FFFFFF">{_esc(self.status)}</text>')
        ry += 11.0

        # Project block
        self._body.append(f'<text x="{tx+2.2:.2f}" y="{ry+3.6:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.2" fill="#444">PROJECT</text>')
        self._body.append(f'<text x="{tx+2.2:.2f}" y="{ry+11.5:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="4.2" font-weight="bold" fill="#0A0A0A">{_esc(self.project)}</text>')
        ry += 18.0
        self._body.append(f'<line x1="{tx:.2f}" y1="{ry:.2f}" x2="{tx+w:.2f}" y2="{ry:.2f}" stroke="#0A0A0A" stroke-width="0.45"/>')

        # Drawing Title
        self._body.append(f'<text x="{tx+2.2:.2f}" y="{ry+3.6:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.2" fill="#444">DRAWING TITLE</text>')
        self._body.append(f'<text x="{tx+2.2:.2f}" y="{ry+11.0:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="6.0" font-weight="bold" fill="#0A0A0A">{_esc(self.title)}</text>')
        self._body.append(f'<text x="{tx+2.2:.2f}" y="{ry+16.8:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.9" fill="#333">{_esc(self.subtitle)}</text>')
        ry += 21.0
        self._body.append(f'<line x1="{tx:.2f}" y1="{ry:.2f}" x2="{tx+w:.2f}" y2="{ry:.2f}" stroke="#0A0A0A" stroke-width="0.45"/>')

        # Metadata row 1: DATE | UNITS | ORIGIN
        mw1 = [44.0, 28.0, w - 72.0]
        cx = tx
        for (lbl, val), colw in zip((("DATE", self.date), ("UNITS", self.units), ("ORIGIN", self.origin)), mw1):
            self._body.append(f'<text x="{cx+2.0:.2f}" y="{ry+3.0:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.0" fill="#444">{lbl}</text>')
            self._body.append(f'<text x="{cx+2.0:.2f}" y="{ry+6.8:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.0" font-weight="bold" fill="#0A0A0A">{_esc(val)}</text>')
            cx += colw
            if cx < tx + w - 0.5:
                self._body.append(f'<line x1="{cx:.2f}" y1="{ry:.2f}" x2="{cx:.2f}" y2="{ry+8.2:.2f}" stroke="#0A0A0A" stroke-width="0.35"/>')
        ry += 8.2
        self._body.append(f'<line x1="{tx:.2f}" y1="{ry:.2f}" x2="{tx+w:.2f}" y2="{ry:.2f}" stroke="#0A0A0A" stroke-width="0.45"/>')

        # Metadata row 2: DRAWING NO. | SCALE | SIZE | REV | SHEET
        mw2 = [68.0, 34.0, 22.0, 18.0, w - 142.0]
        cx = tx
        for (lbl, val), colw in zip(
            (("DRAWING NO.", self.drawing_no), ("SCALE", self.scale), ("SIZE", self.size), ("REV", self.rev), ("SHEET", self.sheet_no)),
            mw2,
        ):
            self._body.append(f'<text x="{cx+2.0:.2f}" y="{ry+2.9:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.0" fill="#444">{lbl}</text>')
            self._body.append(f'<text x="{cx+2.0:.2f}" y="{ry+7.2:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="4.0" font-weight="bold" fill="#0A0A0A">{_esc(val)}</text>')
            cx += colw
            if cx < tx + w - 0.5:
                self._body.append(f'<line x1="{cx:.2f}" y1="{ry:.2f}" x2="{cx:.2f}" y2="{ry+8.8:.2f}" stroke="#0A0A0A" stroke-width="0.35"/>')

    def draw_table(
        self,
        x: float,
        y: float,
        col_widths: Sequence[float],
        title: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        row_h: float = 4.6,
        font_size: float = 2.55,
    ) -> float:
        tw = sum(col_widths)
        self._body.append(f'<text x="{x:.2f}" y="{y-1.6:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.1" font-weight="bold" fill="#0A0A0A">{_esc(title)}</text>')
        th = (len(rows) + 1) * row_h
        self._body.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{tw:.2f}" height="{th:.2f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.55"/>')
        self._body.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{tw:.2f}" height="{row_h:.2f}" fill="#EDEDED" stroke="#0A0A0A" stroke-width="0.4"/>')

        cx = x
        for htxt, cw in zip(headers, col_widths):
            self._body.append(f'<text x="{cx+1.4:.2f}" y="{y+row_h*0.70:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="{font_size:.2f}" font-weight="bold" fill="#0A0A0A">{_esc(htxt)}</text>')
            cx += cw
            if cx < x + tw - 0.5:
                self._body.append(f'<line x1="{cx:.2f}" y1="{y:.2f}" x2="{cx:.2f}" y2="{y+th:.2f}" stroke="#0A0A0A" stroke-width="0.22"/>')

        ry = y + row_h
        for row in rows:
            cx = x
            for val, cw in zip(row, col_widths):
                sval = str(val)
                weight = "bold" if sval in ("PASS", "OK", "IN RANGE") else "normal"
                self._body.append(f'<text x="{cx+1.4:.2f}" y="{ry+row_h*0.70:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="{font_size:.2f}" font-weight="{weight}" fill="#111111">{_esc(sval)}</text>')
                cx += cw
            ry += row_h
            self._body.append(f'<line x1="{x:.2f}" y1="{ry:.2f}" x2="{x+tw:.2f}" y2="{ry:.2f}" stroke="#555555" stroke-width="0.18"/>')
        return y + th

    def draw_notes_box(self, x: float, y: float, w: float, title: str, notes: Sequence[str], line_h: float = 4.3, font_size: float = 2.55) -> float:
        self._body.append(f'<text x="{x:.2f}" y="{y-1.6:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.1" font-weight="bold" fill="#0A0A0A">{_esc(title)}</text>')
        h = len(notes) * line_h + 3.0
        self._body.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.45"/>')
        for idx, note in enumerate(notes, start=1):
            ny = y + 1.2 + idx * line_h - 0.6
            self._body.append(f'<text x="{x+2.0:.2f}" y="{ny:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="{font_size:.2f}" fill="#111111">{idx}. {_esc(note)}</text>')
        return y + h

    def _poly_str(self, pts: Polyline, tx: Any) -> str:
        return " ".join(f"{tx(px, py)[0]:.2f},{tx(px, py)[1]:.2f}" for px, py in pts)

    def draw_hlr_view(
        self,
        vx: float,
        vy: float,
        vw: float,
        vh: float,
        title: str,
        scale_label: str,
        polylines_visible: Sequence[Polyline] = (),
        polylines_outline: Sequence[Polyline] = (),
        polylines_hidden: Sequence[Polyline] = (),
        hatch_polygons: Sequence[Tuple[Polyline, str]] = (),
        centerlines: Sequence[Tuple[Point2D, Point2D]] = (),
        dims: Sequence[Dict[str, Any]] = (),
        callouts: Sequence[Dict[str, Any]] = (),
        balloons: Sequence[Dict[str, Any]] = (),
        section_arrows: Sequence[Dict[str, Any]] = (),
        bbox: Optional[Tuple[float, float, float, float]] = None,
        pad_frac: float = 0.14,
        fixed_scale: Optional[float] = None,
    ) -> None:
        # Header title & scale
        self._body.append(f'<text x="{vx+vw*0.5:.2f}" y="{vy+5.5:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="5.0" font-weight="bold" text-anchor="middle" fill="#0A0A0A">{_esc(title)}</text>')
        self._body.append(f'<text x="{vx+vw*0.5:.2f}" y="{vy+10.0:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.8" text-anchor="middle" fill="#444444">{_esc(scale_label)}</text>')

        all_pts: List[Point2D] = []
        for grp in (polylines_visible, polylines_outline, polylines_hidden):
            for pl in grp:
                all_pts.extend(pl)
        for poly, _ in hatch_polygons:
            all_pts.extend(poly)
        if bbox is not None:
            xmin, ymin, xmax, ymax = bbox
        elif all_pts:
            xs = [p[0] for p in all_pts]
            ys = [p[1] for p in all_pts]
            xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        else:
            xmin, ymin, xmax, ymax = -10.0, -10.0, 10.0, 10.0

        dx = max(1e-3, xmax - xmin)
        dy = max(1e-3, ymax - ymin)
        px0, py0 = vx + vw * pad_frac * 0.5, vy + 13.0 + (vh - 15.0) * pad_frac * 0.5
        aw, ah = vw * (1.0 - pad_frac), (vh - 15.0) * (1.0 - pad_frac)
        sc_fit = min(aw / dx, ah / dy)
        sc = min(fixed_scale, sc_fit) if fixed_scale is not None else sc_fit
        ox = px0 + (aw - dx * sc) * 0.5
        oy = py0 + (ah - dy * sc) * 0.5

        def tx(x: float, y: float) -> Point2D:
            return (ox + (x - xmin) * sc, oy + (ymax - y) * sc)

        # 1. Section hatch fills
        for poly, pat in hatch_polygons:
            if len(poly) >= 3:
                pstr = self._poly_str(poly, tx)
                self._body.append(f'<polygon points="{pstr}" fill="url(#{pat})" stroke="#0A0A0A" stroke-width="0.45"/>')

        # 2. Hidden edges
        for pl in polylines_hidden:
            if len(pl) >= 2:
                self._body.append(f'<polyline points="{self._poly_str(pl, tx)}" fill="none" stroke="#555555" stroke-width="0.22" stroke-dasharray="2.2,1.3"/>')

        # 3. Visible interior edges
        for pl in polylines_visible:
            if len(pl) >= 2:
                self._body.append(f'<polyline points="{self._poly_str(pl, tx)}" fill="none" stroke="#181818" stroke-width="0.30" stroke-linecap="round" stroke-linejoin="round"/>')

        # 4. Thick visible silhouettes / outlines
        for pl in polylines_outline:
            if len(pl) >= 2:
                self._body.append(f'<polyline points="{self._poly_str(pl, tx)}" fill="none" stroke="#0A0A0A" stroke-width="0.62" stroke-linecap="round" stroke-linejoin="round"/>')

        # 5. Centerlines
        for p1, p2 in centerlines:
            a, b = tx(*p1), tx(*p2)
            self._body.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#333333" stroke-width="0.20" stroke-dasharray="5.0,1.4,0.8,1.4"/>')

        # 6. Section cutting-plane arrows
        for sa in section_arrows:
            a, b = tx(*sa["p1"]), tx(*sa["p2"])
            self._body.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#0A0A0A" stroke-width="0.35" stroke-dasharray="4.5,1.5,0.9,1.5"/>')
            lbl = _esc(sa.get("label", "A"))
            self._body.append(f'<text x="{a[0]-3.2:.2f}" y="{a[1]+1.2:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.4" font-weight="bold" fill="#0A0A0A">{lbl}</text>')
            self._body.append(f'<text x="{b[0]+1.8:.2f}" y="{b[1]+1.2:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.4" font-weight="bold" fill="#0A0A0A">{lbl}</text>')

        # 7. Stacked dimensions with filled arrowheads (+ optional ISO 129 extension lines)
        for dm in dims:
            a, b = tx(*dm["p1"]), tx(*dm["p2"])
            if "ext1" in dm:
                e1 = tx(*dm["ext1"])
                self._body.append(f'<line x1="{e1[0]:.2f}" y1="{e1[1]:.2f}" x2="{a[0]:.2f}" y2="{a[1]:.2f}" stroke="#444444" stroke-width="0.16"/>')
            if "ext2" in dm:
                e2 = tx(*dm["ext2"])
                self._body.append(f'<line x1="{e2[0]:.2f}" y1="{e2[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#444444" stroke-width="0.16"/>')
            txt = _esc(dm["text"])
            self._body.append(
                f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" '
                'stroke="#0A0A0A" stroke-width="0.22" marker-start="url(#arrowStart)" marker-end="url(#arrowEnd)"/>'
            )
            mx, my = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
            self._body.append(f'<rect x="{mx-len(txt)*0.95:.2f}" y="{my-2.3:.2f}" width="{len(txt)*1.9:.2f}" height="3.2" fill="#FFFFFF" stroke="none"/>')
            self._body.append(f'<text x="{mx:.2f}" y="{my+0.4:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.6" font-weight="bold" text-anchor="middle" fill="#0A0A0A">{txt}</text>')

        # 8. Leader callouts
        for co in callouts:
            p, q = tx(*co["xy"]), tx(*co["xytext"])
            anchor = "start" if q[0] >= p[0] else "end"
            self._body.append(f'<line x1="{p[0]:.2f}" y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}" stroke="#0A0A0A" stroke-width="0.20" marker-start="url(#arrowStart)"/>')
            self._body.append(f'<text x="{q[0]+(1.2 if anchor=="start" else -1.2):.2f}" y="{q[1]+0.9:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="2.55" text-anchor="{anchor}" fill="#0A0A0A">{_esc(co["text"])}</text>')

        # 9. Numbered callout balloons
        for bl in balloons:
            p, q = tx(*bl["xy"]), tx(*bl["xytext"])
            r_b = float(bl.get("r", 3.6))
            self._body.append(f'<line x1="{p[0]:.2f}" y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}" stroke="#0A0A0A" stroke-width="0.20" marker-start="url(#arrowStart)"/>')
            self._body.append(f'<circle cx="{q[0]:.2f}" cy="{q[1]:.2f}" r="{r_b:.2f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.45"/>')
            self._body.append(f'<text x="{q[0]:.2f}" y="{q[1]+1.05:.2f}" font-family="Helvetica, Arial, sans-serif" font-size="3.0" font-weight="bold" text-anchor="middle" fill="#0A0A0A">{_esc(bl["num"])}</text>')

    def to_svg(self) -> str:
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.1f}mm" height="{self.h:.1f}mm" '
            f'viewBox="0 0 {self.w:.1f} {self.h:.1f}">\n'
            f'<defs>\n' + "\n".join(self._defs) + "\n</defs>\n"
            + "\n".join(self._body) + "\n</svg>\n"
        )

    def save_svg(self, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(self.to_svg(), encoding="utf-8")
        return out_path


def _demo_sheet() -> IsoDrawingSheet:
    sh = IsoDrawingSheet(
        drawing_no="DEMO-GA-101",
        title="GENERAL ARRANGEMENT (DEMO)",
        subtitle="ISO 128 / 5457 / 7200 vector SVG engine verification sheet",
    )
    sh.draw_border_and_zones()
    box = [(-60, -25), (60, -25), (60, 25), (-60, 25), (-60, -25)]
    sh.draw_hlr_view(
        30, 30, 560, 380,
        "FRONT ELEVATION (DEMO HLR)", "Scale 1:1",
        polylines_outline=[box],
        hatch_polygons=([((-40, -15), (-10, -15), (-10, 15), (-40, 15)), "hatch45"],),
        centerlines=[((-70, 0), (70, 0))],
        dims=[{"p1": (-60, -35), "p2": (60, -35), "text": "120.0 mm"}],
        callouts=[{"xy": (-25, 15), "xytext": (-45, 36), "text": "Hatched Cut Region"}],
        section_arrows=[{"p1": (-70, 0), "p2": (70, 0), "label": "A"}],
    )
    sh.draw_table(
        26, 470, [68, 42, 34, 34],
        "CHECKS ON THE ARRANGEMENT",
        ["Check", "Allowed", "Actual", "Result"],
        [
            ["Interference pairs", "0", "0", "PASS"],
            ["Connected components", "1", "1", "PASS"],
            ["Total mass (g)", "<= 2000", "1922.2", "PASS"],
        ],
    )
    sh.draw_notes_box(225, 470, 165, "NOTES", [
        "All dimensions in millimeters unless otherwise noted.",
        "Projections extracted directly from 3D B-Rep via OpenCASCADE HLR.",
    ])
    sh.draw_title_block()
    return sh


def main() -> int:
    p = argparse.ArgumentParser(description="ISO 128/5457/7200 vector SVG drawing engine (stdlib only).")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--spec-json", type=Path, default=None)
    p.add_argument("--out-svg", type=Path, default=None)
    args = p.parse_args()

    if args.out_svg is None:
        if args.demo:
            args.out_svg = Path(tempfile.gettempdir()) / "iso_drawing_demo.svg"
        else:
            p.error("--out-svg is required unless --demo is specified")

    if args.spec_json is not None:
        spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
        sh = IsoDrawingSheet(**spec.get("meta", {}))
        sh.draw_border_and_zones()
        for v in spec.get("views", []):
            sh.draw_hlr_view(**v)
        for t in spec.get("tables", []):
            sh.draw_table(**t)
        for n in spec.get("notes", []):
            sh.draw_notes_box(**n)
        sh.draw_title_block(revisions=spec.get("revisions"))
    else:
        sh = _demo_sheet()
    sh.save_svg(args.out_svg)
    print(f"Saved ISO SVG drawing -> {args.out_svg} ({args.out_svg.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
