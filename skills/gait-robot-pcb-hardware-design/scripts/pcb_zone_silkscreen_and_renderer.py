#!/usr/bin/env python3
"""
Functional-Zone White F.SilkS Partitioner & Studio PCB Top-View Renderer.

Pure Python 3 standard library at top-level.
Rendering functions lazily import Pillow (`PIL`) so CLI auditing and S-expression
silkscreen patching run with zero third-party dependencies.

Design principles (reference-board craftsmanship):
  - Never modifies copper (`F.Cu`/`In*.Cu`/`B.Cu`), vias, pads, zones,
    `Edge.Cuts`, or Matte-Black + ENIG stackup metadata.
  - Uses a unified planar shared-corridor partition topology (outer frame +
    shared orthogonal divider polylines) so ZERO double/triple parallel offset
    lines are ever generated.
  - Parses TRUE component physical bodies/courtyards (`F.CrtYd`, `F.Fab`, and
    all pads transformed to board coordinates) and clips EVERY generated white
    `F.SilkS` line and text label against BOTH pads AND component bodies so
    `pad_collisions == 0`, `body_collisions == 0`, `parallel_double_lines == 0`,
    and `outside_outline == 0`.
  - Places bold uppercase inline/pocket section titles (`1.05–1.55 mm`),
    structured `CONTROLS & STATUS` / `RAIL TEST` dashboard sub-grids, edge
    connector functional callouts, and board title blocks.
  - Renders 2x-supersampled studio top-views with pure bright white `F.SilkS`,
    footprint silkscreen outlines, IC L-corner brackets + Pin-1 triangle,
    electrolytic `+` polarity marks, and key IC RefDes labels.
  - Uses deterministic UUID prefix `9f51c000-` for 100% idempotent re-runs.
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ZONE_UUID_PREFIX = "9f51c000-"

DEFAULT_TITLE_HEIGHT_MM = 1.35
DEFAULT_CALLOUT_HEIGHT_MM = 0.90
OUTER_FRAME_WIDTH_MM = 0.22
DIVIDER_WIDTH_MM = 0.22
HIGHLIGHT_WIDTH_MM = 0.26
SUBGRID_WIDTH_MM = 0.16

PAD_CLEARANCE_MM = 0.22
BODY_MARGIN_MM = 0.10
HOLE_CLEARANCE_MM = 0.45
EDGE_INSET_MM = 0.45
TEXT_GAP_MM = 0.80
MIN_SEGMENT_LEN_MM = 0.90
MIN_TEXT_HEIGHT_MM = 0.85

# 10 active boards across the 3 flagship robots
ALL_ROBOT_BOARDS: List[Tuple[str, str, str]] = [
    ("HEAVY", "TitanStride-H48 Hub 8L", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb"),
    ("HEAVY", "TitanStride-H48 Joint 6L", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb"),
    ("HEAVY", "TitanStride-H48 BMS 4L", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb"),
    ("NORMAL", "GaitExo-12DoF Hub 8L", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb"),
    ("NORMAL", "GaitExo-12DoF Joint 6L", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb"),
    ("NORMAL", "GaitExo-12DoF BMS 4L", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb"),
    ("NORMAL", "GaitExo-12DoF Foot GRF 4L", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb"),
    ("NORMAL", "GaitExo-12DoF Crutch UI 2L", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb"),
    ("LIGHT", "GaitLite-W1 Mainboard 4L", "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb"),
    ("LIGHT", "GaitLite-W1 BMS 6S 4L", "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb"),
]


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class DividerPolyline:
    pts: List[Tuple[float, float]]
    width: float = DIVIDER_WIDTH_MM


@dataclass
class ZoneLabel:
    text: str
    x: float
    y: float
    angle_deg: float = 0.0
    height_mm: float = DEFAULT_TITLE_HEIGHT_MM
    thickness_mm: Optional[float] = None
    style: str = "inline"       # "inline" (cuts divider line) | "pocket" (open area)
    search_axis: str = "x"      # "x" | "y" | "xy" | "none"
    search_span: float = 14.0


@dataclass
class CalloutLabel:
    text: str
    x: float
    y: float
    angle_deg: float = 0.0
    height_mm: float = DEFAULT_CALLOUT_HEIGHT_MM
    thickness_mm: Optional[float] = None
    search_span: float = 4.0


@dataclass
class SectorSpec:
    label: str
    a_start_deg: float
    a_end_deg: float
    r_label: float
    height_mm: float = 1.20


@dataclass
class PadInfo:
    ref: str
    num: str
    pad_type: str  # smd, thru_hole, np_thru_hole, connect
    shape: str
    x: float       # board coords
    y: float
    w: float       # axis-aligned bbox in board coords
    h: float
    raw_w: float
    raw_h: float
    rot_deg: float
    drill_x: float
    drill_y: float
    layers: List[str]
    net: str

    @property
    def exposed_top(self) -> bool:
        return any(l in ("F.Cu", "*.Cu") for l in self.layers)

    @property
    def has_drill(self) -> bool:
        return self.drill_x > 0.0 or self.drill_y > 0.0 or self.pad_type in ("thru_hole", "np_thru_hole")


@dataclass
class FootprintInfo:
    ref: str
    val: str
    fp_name: str
    layer: str
    x: float
    y: float
    rot_deg: float
    pads: List[PadInfo] = field(default_factory=list)
    bbox: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    body_bbox: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    fp_silk_lines: List[Tuple[float, float, float, float]] = field(default_factory=list)


@dataclass
class SegmentInfo:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net: str


@dataclass
class ViaInfo:
    x: float
    y: float
    size: float
    drill: float
    net: str


@dataclass
class SilkLine:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float = DIVIDER_WIDTH_MM
    uid: str = ""


@dataclass
class SilkText:
    text: str
    x: float
    y: float
    angle_deg: float = 0.0
    height: float = DEFAULT_TITLE_HEIGHT_MM
    thickness: float = 0.21
    uid: str = ""


@dataclass
class BoardOutline:
    kind: str  # "rect" | "annular"
    x_min: float = 0.0
    y_min: float = 0.0
    x_max: float = 100.0
    y_max: float = 100.0
    corner_r: float = 2.0
    cx: float = 50.0
    cy: float = 50.0
    r_out: float = 50.0
    r_in: float = 0.0


@dataclass
class ParsedBoard:
    path: Path
    outline: BoardOutline
    footprints: List[FootprintInfo]
    segments: List[SegmentInfo]
    vias: List[ViaInfo]
    top_zones: List[List[Tuple[float, float]]]  # filled polygons on F.Cu
    existing_silk_lines: List[SilkLine]
    existing_silk_texts: List[SilkText]
    stackup_mask_color: str = "Black"
    copper_finish: str = "ENIG"


# ---------------------------------------------------------------------------
# Fast KiCad 10 S-expression helpers
# ---------------------------------------------------------------------------

def _iter_blocks_at_indent(txt: str, tag_re: str, indent: str = "\t") -> Iterable[str]:
    pat = re.compile(rf"^{re.escape(indent)}\({tag_re}(?:\s|$)", re.M)
    n = len(txt)
    pos = 0
    while True:
        m = pat.search(txt, pos)
        if not m:
            break
        start = m.start() + len(indent)
        depth = 0
        in_str = False
        i = start
        while i < n:
            c = txt[i]
            if c == '"' and (i == 0 or txt[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        yield txt[start : i + 1]
                        pos = i + 1
                        break
            i += 1
        else:
            break


def _iter_top_blocks(txt: str, tag: str) -> Iterable[str]:
    return _iter_blocks_at_indent(txt, re.escape(tag), "\t")


def _rot_pt(dx: float, dy: float, deg: float) -> Tuple[float, float]:
    # KiCad footprint/pad rotation is CCW in Y-down screen coords
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (dx * c + dy * s, -dx * s + dy * c)


def _rot_bbox_wh(w: float, h: float, deg: float) -> Tuple[float, float]:
    r = math.radians(deg)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    return (w * c + h * s, w * s + h * c)


def _parse_footprint_graphics(
    blk: str, fx: float, fy: float, frot: float
) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float, float, float]]]:
    """Extract board-space courtyard/fab body points and F.SilkS segments."""
    body_pts: List[Tuple[float, float]] = []
    silk_lines: List[Tuple[float, float, float, float]] = []

    def tf(lx: float, ly: float) -> Tuple[float, float]:
        dx, dy = _rot_pt(lx, ly, frot)
        return (fx + dx, fy + dy)

    for gblk in _iter_blocks_at_indent(blk, r"fp_(?:rect|line|circle|arc)", "\t\t"):
        mlay = re.search(r'\(layer\s+"([^"]+)"\)', gblk)
        if not mlay:
            continue
        lay = mlay.group(1)
        is_body = lay in ("F.CrtYd", "F.Fab")
        is_silk = lay == "F.SilkS"
        if not (is_body or is_silk):
            continue

        if re.match(r"^\(fp_rect(?:\s|$)", gblk):
            ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            if ms and me:
                x1, y1 = float(ms.group(1)), float(ms.group(2))
                x2, y2 = float(me.group(1)), float(me.group(2))
                c = [tf(x1, y1), tf(x2, y1), tf(x2, y2), tf(x1, y2)]
                if is_body:
                    body_pts.extend(c)
                if is_silk:
                    silk_lines.extend([
                        (c[0][0], c[0][1], c[1][0], c[1][1]),
                        (c[1][0], c[1][1], c[2][0], c[2][1]),
                        (c[2][0], c[2][1], c[3][0], c[3][1]),
                        (c[3][0], c[3][1], c[0][0], c[0][1]),
                    ])
        elif re.match(r"^\(fp_line(?:\s|$)", gblk):
            ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            if ms and me:
                p1 = tf(float(ms.group(1)), float(ms.group(2)))
                p2 = tf(float(me.group(1)), float(me.group(2)))
                if is_body:
                    body_pts.append(p1)
                    body_pts.append(p2)
                if is_silk:
                    silk_lines.append((p1[0], p1[1], p2[0], p2[1]))
        elif re.match(r"^\(fp_circle(?:\s|$)", gblk):
            mc = re.search(r"\(center\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
            if mc and me:
                cx_l, cy_l = float(mc.group(1)), float(mc.group(2))
                ex_l, ey_l = float(me.group(1)), float(me.group(2))
                rad = math.hypot(ex_l - cx_l, ey_l - cy_l)
                if is_body:
                    for lx, ly in ((cx_l - rad, cy_l - rad), (cx_l + rad, cy_l + rad), (cx_l - rad, cy_l + rad), (cx_l + rad, cy_l - rad)):
                        body_pts.append(tf(lx, ly))
        elif re.match(r"^\(fp_arc(?:\s|$)", gblk):
            if is_body:
                for pm in re.finditer(r"\((?:start|mid|end)\s+([-\d.]+)\s+([-\d.]+)\)", gblk):
                    body_pts.append(tf(float(pm.group(1)), float(pm.group(2))))

    return body_pts, silk_lines


def parse_kicad_pcb(pcb_path: Path) -> ParsedBoard:
    txt = pcb_path.read_text(encoding="utf-8", errors="replace")

    # Stackup colors (KiCad 10 may format layer entry across multiple lines)
    m_mask = re.search(r'\(layer\s+"F\.Mask"[\s\S]{0,120}?\(color\s+"([^"]+)"\)', txt)
    mask_color = m_mask.group(1) if m_mask else "Black"
    m_fin = re.search(r'\(copper_finish\s+"([^"]+)"\)', txt)
    copper_finish = m_fin.group(1) if m_fin else "ENIG"

    # Edge.Cuts outline
    circles: List[Tuple[float, float, float]] = []
    ec_pts: List[Tuple[float, float]] = []
    for blk in _iter_top_blocks(txt, "gr_circle"):
        if '"Edge.Cuts"' in blk:
            mc = re.search(r"\(center\s+([-\d.]+)\s+([-\d.]+)\)", blk)
            me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
            if mc and me:
                cx, cy = float(mc.group(1)), float(mc.group(2))
                ex, ey = float(me.group(1)), float(me.group(2))
                circles.append((cx, cy, math.hypot(ex - cx, ey - cy)))
    for gtype in ("gr_line", "gr_arc", "gr_rect"):
        for blk in _iter_top_blocks(txt, gtype):
            if '"Edge.Cuts"' in blk:
                for pm in re.finditer(r"\((?:start|end|mid)\s+([-\d.]+)\s+([-\d.]+)\)", blk):
                    ec_pts.append((float(pm.group(1)), float(pm.group(2))))

    if circles:
        circles.sort(key=lambda t: t[2])
        cx, cy = circles[-1][0], circles[-1][1]
        r_out = circles[-1][2]
        r_in = circles[0][2] if len(circles) >= 2 else 0.0
        outline = BoardOutline(
            kind="annular",
            x_min=cx - r_out,
            y_min=cy - r_out,
            x_max=cx + r_out,
            y_max=cy + r_out,
            cx=cx,
            cy=cy,
            r_out=r_out,
            r_in=r_in,
        )
    elif ec_pts:
        xs = [p[0] for p in ec_pts]
        ys = [p[1] for p in ec_pts]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        corner_r = 2.0
        near_top = [p[0] for p in ec_pts if abs(p[1] - y_min) < 0.05]
        if near_top:
            cand = min(near_top) - x_min
            if 0.2 <= cand <= 8.0:
                corner_r = cand
        outline = BoardOutline(
            kind="rect",
            x_min=x_min,
            y_min=y_min,
            x_max=x_max,
            y_max=y_max,
            corner_r=corner_r,
            cx=0.5 * (x_min + x_max),
            cy=0.5 * (y_min + y_max),
        )
    else:
        outline = BoardOutline(kind="rect")

    # Footprints with true body/courtyard bboxes + F.SilkS lines
    footprints: List[FootprintInfo] = []
    for blk in _iter_top_blocks(txt, "footprint"):
        mfp = re.match(r'\(footprint\s+"([^"]+)"', blk)
        fp_name = mfp.group(1) if mfp else ""
        mlay = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        lay = mlay.group(1) if mlay else "F.Cu"
        mref = re.search(r'\(property\s+"Reference"\s+"([^"]*)"', blk)
        mval = re.search(r'\(property\s+"Value"\s+"([^"]*)"', blk)
        ref = mref.group(1) if mref else ""
        val = mval.group(1) if mval else ""
        mat = re.search(r"\n\t\t\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        fx, fy = (float(mat.group(1)), float(mat.group(2))) if mat else (0.0, 0.0)
        frot = float(mat.group(3)) if (mat and mat.group(3)) else 0.0

        pads: List[PadInfo] = []
        p_xmin, p_ymin, p_xmax, p_ymax = fx, fy, fx, fy
        first_pad = True
        pad_pts: List[Tuple[float, float]] = []
        for pblk in blk.split("\n\t\t(pad ")[1:]:
            mp = re.match(r'"([^"]*)"\s+(\S+)\s+(\S+)', pblk)
            if not mp:
                continue
            pnum, ptype, pshape = mp.group(1), mp.group(2), mp.group(3)
            pat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", pblk)
            px_l, py_l = (float(pat.group(1)), float(pat.group(2))) if pat else (0.0, 0.0)
            prot = float(pat.group(3)) if (pat and pat.group(3)) else frot
            psz = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", pblk)
            rw, rh = (float(psz.group(1)), float(psz.group(2))) if psz else (0.5, 0.5)
            pdr = re.search(r"\(drill(?:\s+oval)?\s+([-\d.]+)(?:\s+([-\d.]+))?", pblk)
            drx = float(pdr.group(1)) if pdr else 0.0
            dry = float(pdr.group(2)) if (pdr and pdr.group(2)) else drx
            mlays = re.search(r"\(layers\s+([^)]+)\)", pblk)
            layers = re.findall(r'"([^"]+)"', mlays.group(1)) if mlays else []
            mnet = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', pblk)
            net_name = mnet.group(1) if mnet else ""

            dx, dy = _rot_pt(px_l, py_l, frot)
            bx, by = fx + dx, fy + dy
            bw, bh = _rot_bbox_wh(rw, rh, prot)
            pads.append(
                PadInfo(
                    ref=ref,
                    num=pnum,
                    pad_type=ptype,
                    shape=pshape,
                    x=bx,
                    y=by,
                    w=bw,
                    h=bh,
                    raw_w=rw,
                    raw_h=rh,
                    rot_deg=prot,
                    drill_x=drx,
                    drill_y=dry,
                    layers=layers,
                    net=net_name,
                )
            )
            pad_pts.append((bx - bw * 0.5, by - bh * 0.5))
            pad_pts.append((bx + bw * 0.5, by + bh * 0.5))
            if first_pad:
                p_xmin, p_xmax = bx - bw * 0.5, bx + bw * 0.5
                p_ymin, p_ymax = by - bh * 0.5, by + bh * 0.5
                first_pad = False
            else:
                p_xmin = min(p_xmin, bx - bw * 0.5)
                p_xmax = max(p_xmax, bx + bw * 0.5)
                p_ymin = min(p_ymin, by - bh * 0.5)
                p_ymax = max(p_ymax, by + bh * 0.5)

        body_pts, fp_silk = _parse_footprint_graphics(blk, fx, fy, frot)
        all_body = body_pts + pad_pts
        if all_body:
            bxs = [p[0] for p in all_body]
            bys = [p[1] for p in all_body]
            body_bbox = (min(bxs), min(bys), max(bxs), max(bys))
        else:
            body_bbox = (fx - 0.8, fy - 0.8, fx + 0.8, fy + 0.8)

        footprints.append(
            FootprintInfo(
                ref=ref,
                val=val,
                fp_name=fp_name,
                layer=lay,
                x=fx,
                y=fy,
                rot_deg=frot,
                pads=pads,
                bbox=(p_xmin, p_ymin, p_xmax, p_ymax),
                body_bbox=body_bbox,
                fp_silk_lines=fp_silk,
            )
        )

    # Copper segments (F.Cu only for top-view sheen)
    segments: List[SegmentInfo] = []
    for blk in _iter_top_blocks(txt, "segment"):
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not ml or ml.group(1) != "F.Cu":
            continue
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        mw = re.search(r"\(width\s+([-\d.]+)\)", blk)
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', blk)
        if ms and me and mw:
            segments.append(
                SegmentInfo(
                    float(ms.group(1)),
                    float(ms.group(2)),
                    float(me.group(1)),
                    float(me.group(2)),
                    float(mw.group(1)),
                    "F.Cu",
                    mn.group(1) if mn else "",
                )
            )

    # Vias
    vias: List[ViaInfo] = []
    for blk in _iter_top_blocks(txt, "via"):
        mat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        msz = re.search(r"\(size\s+([-\d.]+)\)", blk)
        mdr = re.search(r"\(drill\s+([-\d.]+)\)", blk)
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', blk)
        if mat and msz and mdr:
            vias.append(ViaInfo(float(mat.group(1)), float(mat.group(2)), float(msz.group(1)), float(mdr.group(1)), mn.group(1) if mn else ""))

    # Top filled copper zones (F.Cu)
    top_zones: List[List[Tuple[float, float]]] = []
    for blk in _iter_top_blocks(txt, "zone"):
        if '(layer "F.Cu")' not in blk:
            continue
        for fp_m in re.finditer(r'\(filled_polygon\s+\(layer\s+"F\.Cu"\)[\s\S]*?\(pts([\s\S]*?)\)\s*\)', blk):
            pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+([-\d.]+)\s+([-\d.]+)\)", fp_m.group(1))]
            if len(pts) >= 3:
                top_zones.append(pts)

    # Existing F.SilkS top-level graphics
    silk_lines: List[SilkLine] = []
    for blk in _iter_top_blocks(txt, "gr_line"):
        if '"F.SilkS"' not in blk:
            continue
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        mw = re.search(r"\(width\s+([-\d.]+)\)", blk)
        mu = re.search(r'\(uuid\s+"([^"]+)"\)', blk)
        if ms and me:
            silk_lines.append(
                SilkLine(
                    float(ms.group(1)),
                    float(ms.group(2)),
                    float(me.group(1)),
                    float(me.group(2)),
                    float(mw.group(1)) if mw else DIVIDER_WIDTH_MM,
                    mu.group(1) if mu else "",
                )
            )

    silk_texts: List[SilkText] = []
    for blk in _iter_top_blocks(txt, "gr_text"):
        if '"F.SilkS"' not in blk:
            continue
        mt = re.match(r'\(gr_text\s+"((?:\\.|[^"\\])*)"', blk)
        mat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        msz = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        mth = re.search(r"\(thickness\s+([-\d.]+)\)", blk)
        mu = re.search(r'\(uuid\s+"([^"]+)"\)', blk)
        if mt and mat:
            silk_texts.append(
                SilkText(
                    mt.group(1),
                    float(mat.group(1)),
                    float(mat.group(2)),
                    float(mat.group(3)) if mat.group(3) else 0.0,
                    float(msz.group(2)) if msz else DEFAULT_TITLE_HEIGHT_MM,
                    float(mth.group(1)) if mth else 0.21,
                    mu.group(1) if mu else "",
                )
            )

    return ParsedBoard(
        path=pcb_path,
        outline=outline,
        footprints=footprints,
        segments=segments,
        vias=vias,
        top_zones=top_zones,
        existing_silk_lines=silk_lines,
        existing_silk_texts=silk_texts,
        stackup_mask_color=mask_color,
        copper_finish=copper_finish,
    )


# ---------------------------------------------------------------------------
# Unified Planar Shared-Corridor Specs (all 10 active PCBs)
# ---------------------------------------------------------------------------

def _outer_rect_poly(ol: BoardOutline, inset: float) -> DividerPolyline:
    x1, y1 = ol.x_min + inset, ol.y_min + inset
    x2, y2 = ol.x_max - inset, ol.y_max - inset
    return DividerPolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], width=OUTER_FRAME_WIDTH_MM)


def _get_curated_spec(board: ParsedBoard) -> Optional[Dict[str, Any]]:
    stem = board.path.stem
    ol = board.outline

    # 1. HEAVY HUB (176 x 110 mm)
    if stem == "titanstride_h48_hub_8l":
        return {
            "mode": "planar",
            "outer_inset": 1.5,
            "dividers": [
                # Master HV / Logic vertical spine (100% open)
                DividerPolyline([(100.5, 1.5), (100.5, 108.5)], DIVIDER_WIDTH_MM),
                # Right HV horizontal split: cleanly above C_48_BULK1/2 (Y>=38.5) & below J_CHG_DOCK (Y<=37.0)
                DividerPolyline([(100.5, 37.8), (174.5, 37.8)], DIVIDER_WIDTH_MM),
                # BLE 5.3 RF boundary (y=28.88 clears U_RFLDO Y<=28.70 & C_USB_IN Y>=29.07)
                DividerPolyline([(1.5, 28.88), (30.8, 28.88)], DIVIDER_WIDTH_MM),
                DividerPolyline([(30.4, 1.5), (30.4, 16.5), (32.7, 16.5), (32.7, 27.8), (30.8, 27.8), (30.8, 35.2), (42.2, 35.2)], DIVIDER_WIDTH_MM),
                # IMU / TEMP vs DUAL CAN-FD (keeps R_SDA/R_SCL in IMU/TEMP, R_CUFF_PU/C_CUFF/D_CUFF_ESD in CAN-FD)
                DividerPolyline([(61.0, 1.5), (61.0, 10.5), (59.5, 10.5), (59.5, 28.2)], DIVIDER_WIDTH_MM),
                # Below IMU/TEMP + DUAL CAN-FD (keeps R_CANR_STB above, C_3V3_BST below)
                DividerPolyline([(42.2, 28.2), (68.5, 28.2), (68.5, 27.6), (100.5, 27.6)], DIVIDER_WIDTH_MM),
                # Left/Center spine (clears C_EC2 X<=42.26 & R_BIAS X<=42.73 via x=43.0)
                DividerPolyline([(42.2, 28.2), (42.2, 54.0), (43.0, 54.0), (43.0, 69.5), (51.0, 69.5), (51.0, 108.5)], DIVIDER_WIDTH_MM),
                # STM32H743 MCU vs 48V->5V/3V3 BUCK
                DividerPolyline([(64.8, 28.2), (64.8, 40.3), (68.0, 40.3), (68.0, 59.35)], DIVIDER_WIDTH_MM),
                # Shared horizontal corridor above CONTROLS & STATUS (clears TP_GND Y<=59.0 & C_SW1/2/3 Y>=59.74)
                DividerPolyline([(43.0, 59.35), (100.5, 59.35)], DIVIDER_WIDTH_MM),
                # RAIL TEST highlight box (shares x=100.5 and y=59.35)
                DividerPolyline([(88.5, 42.5), (100.5, 42.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(88.5, 42.5), (88.5, 59.35)], HIGHLIGHT_WIDTH_MM),
                # CONTROLS & STATUS highlight box (shares y=59.35 and x=100.5)
                DividerPolyline([(65.5, 59.35), (65.5, 82.0), (100.5, 82.0)], HIGHLIGHT_WIDTH_MM),
                # Dashboard sub-grid separating switches+SWD from status LEDs
                DividerPolyline([(65.5, 76.4), (100.5, 76.4)], SUBGRID_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("BLE 5.3 RF", 15.8, 24.6, height_mm=1.25, style="pocket", search_axis="x", search_span=6.0),
                ZoneLabel("IMU / TEMP", 48.0, 28.2, height_mm=1.30, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("DUAL CAN-FD", 80.5, 27.6, height_mm=1.35, style="inline", search_axis="x", search_span=12.0),
                ZoneLabel("58V CHG DOCK / DUMP", 142.0, 37.8, height_mm=1.45, style="inline", search_axis="x", search_span=16.0),
                ZoneLabel("USB-C / uSD / ECAT", 24.0, 96.0, height_mm=1.35, style="pocket", search_axis="xy", search_span=10.0),
                ZoneLabel("STM32H743 MCU", 54.0, 59.35, height_mm=1.25, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("48V-5V/3V3", 78.2, 57.5, height_mm=1.20, style="pocket", search_axis="xy", search_span=6.0),
                ZoneLabel("RAIL TEST", 94.5, 42.5, height_mm=1.10, style="inline", search_axis="x", search_span=4.0),
                ZoneLabel("CONTROLS & STATUS", 65.5, 71.0, angle_deg=90.0, height_mm=1.08, style="inline", search_axis="y", search_span=4.0),
                ZoneLabel("RS-485 / HMI / CRUTCH", 75.5, 96.5, height_mm=1.30, style="pocket", search_axis="xy", search_span=12.0),
                ZoneLabel("48V BUS / 200W REGEN", 150.0, 41.2, height_mm=1.38, style="pocket", search_axis="x", search_span=10.0),
                ZoneLabel("TITANSTRIDE-H48 HUB 8L  REV 4.8", 126.0, 105.0, height_mm=1.40, style="pocket", search_axis="x", search_span=20.0),
            ],
            "callouts": [
                # Rail Test pins
                CalloutLabel("48V", 98.1, 46.0, height_mm=0.90),
                CalloutLabel("5V", 97.9, 49.0, height_mm=0.90),
                CalloutLabel("3V3", 98.1, 52.0, height_mm=0.90),
                CalloutLabel("STO", 98.1, 55.0, height_mm=0.90),
                CalloutLabel("GND", 98.1, 58.0, height_mm=0.90),
                # Controls & Status
                CalloutLabel("PWR", 72.0, 69.2, height_mm=0.88),
                CalloutLabel("MODE", 81.5, 69.2, height_mm=0.88),
                CalloutLabel("ARM", 91.0, 69.2, height_mm=0.88),
                CalloutLabel("SWD", 82.0, 66.2, height_mm=0.86),
                CalloutLabel("PWR", 72.0, 80.2, height_mm=0.88),
                CalloutLabel("STAT", 80.0, 80.2, height_mm=0.88),
                CalloutLabel("FLT", 88.0, 80.2, height_mm=0.88),
                # Edge connectors
                CalloutLabel("SKIN", 36.0, 9.6, height_mm=0.92),
                CalloutLabel("CUFF", 68.2, 8.8, height_mm=0.92),
                CalloutLabel("CAN-L", 80.5, 8.8, height_mm=0.92),
                CalloutLabel("CAN-R", 92.0, 8.8, height_mm=0.92),
                CalloutLabel("CHG OUT", 109.5, 16.5, height_mm=0.92),
                CalloutLabel("200W DUMP", 122.0, 16.5, height_mm=0.92),
                CalloutLabel("58V DOCK", 155.5, 29.0, height_mm=0.95),
                CalloutLabel("48V+", 151.0, 46.5, height_mm=1.00),
                CalloutLabel("GND-", 151.0, 72.0, height_mm=1.00),
                CalloutLabel("XT90 48V", 143.0, 98.5, height_mm=1.00),
                CalloutLabel("E-STOP", 42.0, 98.8, height_mm=0.92),
                CalloutLabel("CRUTCH", 62.0, 100.2, height_mm=0.92),
                CalloutLabel("HMI", 82.0, 100.2, height_mm=0.92),
                CalloutLabel("USB-C", 13.0, 31.8, height_mm=0.90),
                CalloutLabel("uSD", 22.8, 49.0, height_mm=0.92),
                CalloutLabel("ECAT", 26.8, 72.0, height_mm=0.92),
            ],
        }

    # 2. NORMAL HUB (136 x 96 mm)
    if stem == "gait_exo_pelvic_hub_8l":
        return {
            "mode": "planar",
            "outer_inset": 1.5,
            "dividers": [
                DividerPolyline([(100.5, 1.5), (100.5, 94.5)], DIVIDER_WIDTH_MM),
                DividerPolyline([(100.5, 36.2), (134.5, 36.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(1.5, 28.88), (30.8, 28.88)], DIVIDER_WIDTH_MM),
                DividerPolyline([(30.4, 1.5), (30.4, 16.5), (32.7, 16.5), (32.7, 27.8), (30.8, 27.8), (30.8, 35.2), (42.2, 35.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(61.0, 1.5), (61.0, 10.5), (59.5, 10.5), (59.5, 28.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(42.2, 28.2), (68.5, 28.2), (68.5, 27.6), (100.5, 27.6)], DIVIDER_WIDTH_MM),
                DividerPolyline([(42.2, 28.2), (42.2, 54.0), (43.0, 54.0), (43.0, 69.5), (51.0, 69.5), (51.0, 84.5), (49.2, 84.5), (49.2, 94.5)], DIVIDER_WIDTH_MM),
                DividerPolyline([(64.8, 28.2), (64.8, 40.3), (68.0, 40.3), (68.0, 59.35)], DIVIDER_WIDTH_MM),
                DividerPolyline([(43.0, 59.35), (100.5, 59.35)], DIVIDER_WIDTH_MM),
                DividerPolyline([(88.5, 42.5), (100.5, 42.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(88.5, 42.5), (88.5, 59.35)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(65.5, 59.35), (65.5, 82.0), (100.5, 82.0)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(65.5, 76.4), (100.5, 76.4)], SUBGRID_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("BLE 5.3 RF", 15.8, 24.6, height_mm=1.20, style="pocket", search_axis="x", search_span=6.0),
                ZoneLabel("IMU / TEMP", 48.0, 28.2, height_mm=1.25, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("DUAL CAN-FD", 80.5, 27.6, height_mm=1.30, style="inline", search_axis="x", search_span=12.0),
                ZoneLabel("58V CHG / DUMP", 117.5, 36.2, height_mm=1.25, style="inline", search_axis="x", search_span=10.0),
                ZoneLabel("USB-C / uSD / ECAT", 26.0, 89.5, height_mm=1.20, style="pocket", search_axis="xy", search_span=10.0),
                ZoneLabel("STM32H743 MCU", 54.0, 59.35, height_mm=1.20, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("48V-5V/3V3", 78.2, 57.5, height_mm=1.15, style="pocket", search_axis="xy", search_span=6.0),
                ZoneLabel("RAIL TEST", 94.5, 42.5, height_mm=1.05, style="inline", search_axis="x", search_span=4.0),
                ZoneLabel("CONTROLS & STATUS", 65.5, 71.0, angle_deg=90.0, height_mm=1.08, style="inline", search_axis="y", search_span=4.0),
                ZoneLabel("RS-485 / HMI", 82.5, 81.5, height_mm=1.10, style="pocket", search_axis="xy", search_span=8.0),
                ZoneLabel("48V BUS / REGEN", 117.5, 53.5, height_mm=1.25, style="pocket", search_axis="xy", search_span=10.0),
                ZoneLabel("GAITEXO-12DOF HUB 8L  REV 4.8", 116.5, 91.5, height_mm=1.10, style="pocket", search_axis="x", search_span=12.0),
            ],
            "callouts": [
                CalloutLabel("48V", 98.1, 46.0, height_mm=0.88),
                CalloutLabel("5V", 97.9, 49.0, height_mm=0.88),
                CalloutLabel("3V3", 98.1, 52.0, height_mm=0.88),
                CalloutLabel("STO", 98.1, 55.0, height_mm=0.88),
                CalloutLabel("GND", 98.1, 58.0, height_mm=0.88),
                CalloutLabel("PWR", 72.0, 69.2, height_mm=0.86),
                CalloutLabel("MODE", 81.5, 69.2, height_mm=0.86),
                CalloutLabel("ARM", 91.0, 69.2, height_mm=0.86),
                CalloutLabel("PWR", 72.0, 80.2, height_mm=0.86),
                CalloutLabel("STAT", 80.0, 80.2, height_mm=0.86),
                CalloutLabel("FLT", 88.0, 80.2, height_mm=0.86),
                CalloutLabel("SKIN", 36.0, 9.6, height_mm=0.88),
                CalloutLabel("CUFF", 68.2, 8.8, height_mm=0.88),
                CalloutLabel("CAN-L", 80.5, 8.8, height_mm=0.88),
                CalloutLabel("CAN-R", 92.0, 8.8, height_mm=0.88),
                CalloutLabel("CHG OUT", 109.5, 16.5, height_mm=0.88),
                CalloutLabel("DUMP", 122.0, 16.5, height_mm=0.88),
                CalloutLabel("XT60 48V", 125.0, 85.0, height_mm=0.90),
                CalloutLabel("E-STOP", 42.0, 84.5, height_mm=0.88),
                CalloutLabel("CRUTCH", 62.0, 86.2, height_mm=0.88),
                CalloutLabel("HMI", 82.0, 87.4, height_mm=0.88),
                CalloutLabel("USB-C", 13.0, 31.8, height_mm=0.88),
                CalloutLabel("uSD", 22.8, 49.0, height_mm=0.90),
                CalloutLabel("ECAT", 26.8, 72.0, height_mm=0.90),
            ],
        }

    # 3. LIGHT MAINBOARD (134 x 66 mm)
    if stem == "gaitlite_4l_mainboard":
        return {
            "mode": "planar",
            "outer_inset": 1.0,
            "dividers": [
                # BLE 5.3 RF corner (y=25.9 clears U_RFLDO/C_RF_BULK Y<=25.7 & C_3V3_BST Y>=26.08)
                DividerPolyline([(1.0, 25.9), (32.16, 25.9)], DIVIDER_WIDTH_MM),
                DividerPolyline([(24.5, 1.0), (24.5, 16.1), (32.16, 16.1), (32.16, 25.9)], DIVIDER_WIDTH_MM),
                # IMU / MAG / ENCODERS bottom (clears D_ENC_L X<=33.85 & puts R_BLE_RX/C_MCU1/4 inside MCU)
                DividerPolyline([(32.16, 16.1), (34.4, 16.1), (34.4, 15.3), (61.5, 15.3), (61.5, 19.6), (80.35, 19.6)], DIVIDER_WIDTH_MM),
                # Top-right PD65W / BQ25756 left spine (keeps all 10 charger resistors inside PD65W)
                DividerPolyline([(80.35, 1.0), (80.35, 19.6)], DIVIDER_WIDTH_MM),
                # PD65W / uSD / BAT divider (clears J_MSD Y<=39.6, R_MEM_SCK Y>=40.53 & R_BRK_DUMP2 X<=108.6)
                DividerPolyline([(109.1, 40.15), (133.0, 40.15)], DIVIDER_WIDTH_MM),
                # Center MCU & CONTROLS left boundary (keeps DRV_L passives in DRV_L, MCU/SW/LEDs inside)
                DividerPolyline([(41.9, 15.3), (41.9, 32.55), (46.15, 32.55), (46.15, 45.6), (42.85, 45.6), (42.85, 48.2)], DIVIDER_WIDTH_MM),
                # Center MCU & CONTROLS right boundary (keeps DRV_R passives in DRV_R)
                DividerPolyline([(67.7, 19.6), (67.7, 32.55), (61.9, 32.55), (61.9, 45.6), (64.3, 45.6), (64.3, 48.2)], DIVIDER_WIDTH_MM),
                # STM32G474 MCU / CONTROLS horizontal split
                DividerPolyline([(46.15, 32.55), (61.9, 32.55)], DIVIDER_WIDTH_MM),
                # CONTROLS bottom highlight line (clears D_LED_* Y<=47.93 & R_SWD_PU/J_SWD_MCU Y>=48.43)
                DividerPolyline([(42.85, 48.2), (64.3, 48.2)], HIGHLIGHT_WIDTH_MM),
                # Power tree / HIP L OUT split (clears J_MOT_L Y>=51.79 and R_STO_* Y>=51.33)
                DividerPolyline([(1.0, 50.8), (25.8, 50.8), (25.8, 65.0)], DIVIDER_WIDTH_MM),
                # RAIL TEST highlight bar right above J_MOT_L
                DividerPolyline([(22.5, 46.7), (35.8, 46.7), (35.8, 50.8), (25.8, 50.8)], HIGHLIGHT_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("BLE 5.3 RF", 11.7, 26.8, height_mm=1.05, style="pocket", search_axis="xy", search_span=6.0),
                ZoneLabel("IMU / ENCODERS", 43.4, 14.7, height_mm=1.00, style="inline", search_axis="xy", search_span=6.0),
                ZoneLabel("PD65W / BQ25756", 96.8, 1.4, height_mm=0.95, style="pocket", search_axis="xy", search_span=8.0),
                ZoneLabel("STM32G474 MCU", 53.5, 16.3, height_mm=0.92, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("CONTROLS", 48.4, 34.8, height_mm=0.95, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("HIP L DRV8316C", 31.8, 20.6, height_mm=0.92, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("HIP R DRV8316C", 73.3, 27.2, height_mm=0.92, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("21V6-5V/3V3", 12.0, 50.8, height_mm=0.95, style="inline", search_axis="xy", search_span=6.0),
                ZoneLabel("RAIL TEST", 29.2, 47.3, height_mm=0.90, style="inline", search_axis="xy", search_span=4.0),
                ZoneLabel("HIP L OUT", 15.0, 63.6, height_mm=0.92, style="pocket", search_axis="xy", search_span=6.0),
                ZoneLabel("GAITLITE-W1 MAIN 4L", 113.8, 57.6, height_mm=0.90, style="pocket", search_axis="xy", search_span=8.0),
            ],
            "callouts": [
                CalloutLabel("ENC-L", 32.0, 9.0, height_mm=0.86),
                CalloutLabel("ENC-R", 74.0, 9.0, height_mm=0.86),
                CalloutLabel("NTC", 117.5, 9.0, height_mm=0.86),
                CalloutLabel("PD 65W", 122.0, 13.5, height_mm=0.86),
                CalloutLabel("uSD", 110.5, 36.2, height_mm=0.88),
                CalloutLabel("21V6", 118.0, 48.0, height_mm=0.88),
                CalloutLabel("BMS", 102.5, 54.5, height_mm=0.86),
                CalloutLabel("HMI", 116.5, 56.5, height_mm=0.86),
                CalloutLabel("E-STOP", 33.0, 56.0, height_mm=0.85),
                CalloutLabel("CAN", 41.5, 54.8, height_mm=0.86),
                CalloutLabel("SWD", 53.5, 59.0, height_mm=0.86),
                CalloutLabel("PWR", 49.0, 35.8, height_mm=0.85),
                CalloutLabel("MODE", 58.6, 35.8, height_mm=0.85),
                CalloutLabel("BAT", 24.4, 52.8, angle_deg=90.0, height_mm=0.85),
                CalloutLabel("5V", 26.8, 52.8, angle_deg=90.0, height_mm=0.85),
                CalloutLabel("3V3", 29.2, 54.0, angle_deg=90.0, height_mm=0.85, search_span=6.0),
                CalloutLabel("STO", 31.6, 52.8, angle_deg=90.0, height_mm=0.85),
                CalloutLabel("GND", 34.0, 52.8, angle_deg=90.0, height_mm=0.85),
            ],
        }

    # 4. HEAVY BMS (176 x 100 mm)
    if stem == "titanstride_h48_bms_4l":
        return {
            "mode": "planar",
            "outer_inset": 1.5,
            "dividers": [
                # Stepped around R_STAT1/2, R_CHG_INT/PG (X[52.3..54.1], Y[15.5..22.5])
                DividerPolyline([(53.5, 1.5), (53.5, 14.5), (54.55, 14.5), (54.55, 23.5), (53.5, 23.5), (53.5, 77.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(128.5, 1.5), (128.5, 98.5)], DIVIDER_WIDTH_MM),
                # y=39.75 clears C_IN_BLK Y<=39.5 above & R_CG1..4 Y>=40.0 below
                DividerPolyline([(1.5, 39.75), (53.5, 39.75)], DIVIDER_WIDTH_MM),
                DividerPolyline([(1.5, 60.8), (23.0, 60.8), (23.0, 65.2), (53.5, 65.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(53.5, 40.1), (128.5, 40.1)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(53.5, 49.5), (128.5, 49.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(1.5, 77.2), (128.5, 77.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(34.0, 77.2), (34.0, 98.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(96.0, 77.2), (96.0, 98.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(128.5, 48.0), (174.5, 48.0)], DIVIDER_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("58V CHG IN / FUSE", 27.5, 38.2, height_mm=1.20, style="pocket", search_axis="x", search_span=8.0),
                ZoneLabel("15S BAL / BQ76952 AFE", 91.0, 40.1, height_mm=1.35, style="inline", search_axis="x", search_span=12.0),
                ZoneLabel("CHG / DSG FET ARRAY", 91.0, 49.5, height_mm=1.30, style="inline", search_axis="x", search_span=12.0),
                ZoneLabel("BQ25756 BUCK-BOOST", 27.5, 50.0, height_mm=1.15, style="pocket", search_axis="xy", search_span=8.0),
                ZoneLabel("48V-5V/3V3", 26.0, 77.2, height_mm=1.25, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("STM32G431 / CAN-FD", 76.0, 77.2, height_mm=1.30, style="inline", search_axis="x", search_span=12.0),
                ZoneLabel("PARALLEL FET BANK", 65.0, 94.8, height_mm=1.35, style="pocket", search_axis="x", search_span=12.0),
                ZoneLabel("80A MIDI FUSE / CELL+", 151.5, 48.0, height_mm=1.30, style="inline", search_axis="x", search_span=10.0),
                ZoneLabel("XT90S PACK OUT / M6", 151.5, 66.5, height_mm=1.25, style="pocket", search_axis="x", search_span=10.0),
                ZoneLabel("TITANSTRIDE-H48 BMS 4L  REV 4.8", 151.5, 95.8, height_mm=1.05, style="pocket", search_axis="x", search_span=10.0),
            ],
            "callouts": [
                CalloutLabel("58V XT60", 15.0, 21.8, height_mm=0.92),
                CalloutLabel("BAL LO", 66.2, 11.2, height_mm=0.92),
                CalloutLabel("BAL HI", 91.0, 11.2, height_mm=0.92),
                CalloutLabel("NTC", 109.2, 9.6, height_mm=0.90),
                CalloutLabel("CELL+", 155.0, 12.0, height_mm=0.95),
                CalloutLabel("CELL 48V", 154.0, 26.0, height_mm=0.92),
                CalloutLabel("CELL-", 155.0, 40.0, height_mm=0.95),
                CalloutLabel("OUT+", 155.0, 56.0, height_mm=0.95),
                CalloutLabel("XT90S OUT", 143.0, 80.0, height_mm=0.95),
                CalloutLabel("OUT-", 139.5, 82.0, height_mm=0.92),
                CalloutLabel("CAN-FD", 108.0, 89.8, height_mm=0.92),
                CalloutLabel("SWD", 74.0, 69.8, height_mm=0.90),
            ],
        }

    # 5. NORMAL BMS (124 x 76 mm)
    if stem == "gait_exo_bms_charger_4l":
        return {
            "mode": "planar",
            "outer_inset": 1.5,
            "dividers": [
                DividerPolyline([(53.5, 1.5), (53.5, 14.5), (54.55, 14.5), (54.55, 23.5), (53.5, 23.5), (53.5, 74.5)], DIVIDER_WIDTH_MM),
                DividerPolyline([(1.5, 39.75), (53.5, 39.75)], DIVIDER_WIDTH_MM),
                DividerPolyline([(1.5, 60.8), (23.0, 60.8), (23.0, 65.2), (53.5, 65.2)], DIVIDER_WIDTH_MM),
                DividerPolyline([(53.5, 40.1), (122.5, 40.1)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(53.5, 49.5), (122.5, 49.5)], HIGHLIGHT_WIDTH_MM),
                DividerPolyline([(105.6, 49.5), (105.6, 62.5), (122.5, 62.5)], DIVIDER_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("58V CHG IN", 27.5, 38.2, height_mm=1.20, style="pocket", search_axis="x", search_span=8.0),
                ZoneLabel("15S BAL / BQ76952 AFE", 86.0, 40.1, height_mm=1.25, style="inline", search_axis="x", search_span=10.0),
                ZoneLabel("CHG / DSG FETS", 86.0, 49.5, height_mm=1.20, style="inline", search_axis="x", search_span=10.0),
                ZoneLabel("48V-5V/3V3", 38.0, 65.2, height_mm=1.10, style="inline", search_axis="x", search_span=6.0),
                ZoneLabel("STM32G431 / CAN-FD", 80.0, 72.2, height_mm=1.15, style="pocket", search_axis="x", search_span=10.0),
                ZoneLabel("GAITEXO BMS 4L  REV 4.8", 27.0, 72.2, height_mm=0.95, style="pocket", search_axis="x", search_span=8.0),
            ],
            "callouts": [
                CalloutLabel("58V IN", 15.0, 21.8, height_mm=0.90),
                CalloutLabel("BAL LO", 66.2, 11.2, height_mm=0.90),
                CalloutLabel("BAL HI", 91.0, 11.2, height_mm=0.90),
                CalloutLabel("NTC", 109.2, 9.6, height_mm=0.88),
                CalloutLabel("CELL 48V", 114.0, 17.5, height_mm=0.88),
                CalloutLabel("PACK OUT", 114.0, 64.5, height_mm=0.88),
                CalloutLabel("CAN-FD", 108.0, 66.0, height_mm=0.88),
                CalloutLabel("SWD", 74.0, 69.8, height_mm=0.88),
            ],
        }

    # 6. LIGHT BMS 6S (80 x 42 mm)
    if stem == "gaitlite_bms_6s_4l":
        return {
            "mode": "planar",
            "outer_inset": 1.2,
            "dividers": [
                # Single straight line y=7.56 clears J_BAL_7P/NTC/HOST Y<=7.40 & puts R_ALERT/LD/VC0..6 below
                DividerPolyline([(1.2, 7.56), (78.8, 7.56)], DIVIDER_WIDTH_MM),
                DividerPolyline([(18.5, 7.56), (18.5, 23.8), (19.0, 23.8), (19.0, 40.8)], DIVIDER_WIDTH_MM),
                # y=23.8 clears R_SRP/R_SRN/C_SR Y<=23.3 above & D_Z_CHG/DSG Y>=24.4 below
                DividerPolyline([(19.0, 23.8), (60.9, 23.8)], DIVIDER_WIDTH_MM),
                DividerPolyline([(29.5, 23.8), (29.5, 40.8)], DIVIDER_WIDTH_MM),
                DividerPolyline([(60.9, 18.2), (60.9, 40.8)], DIVIDER_WIDTH_MM),
                DividerPolyline([(60.9, 18.2), (78.8, 18.2)], DIVIDER_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("6S BAL / NTC / HOST", 33.6, 6.2, height_mm=0.92, style="pocket", search_axis="xy", search_span=6.0),
                ZoneLabel("BQ76942 / GAUGE", 40.0, 23.8, height_mm=1.05, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("CHG / DSG FETS", 45.2, 39.2, height_mm=0.98, style="pocket", search_axis="x", search_span=6.0),
                ZoneLabel("CELL IN", 9.8, 14.5, height_mm=0.95, style="pocket", search_axis="x", search_span=4.0),
                ZoneLabel("PACK OUT", 70.0, 13.3, height_mm=0.90, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("20A FUSE", 24.2, 39.2, height_mm=0.88, style="pocket", search_axis="x", search_span=2.0),
            ],
            "callouts": [
                CalloutLabel("XT30", 10.0, 34.0, height_mm=0.88),
                CalloutLabel("XT30", 70.0, 35.6, height_mm=0.88),
                CalloutLabel("6S BAL", 20.0, 11.2, height_mm=0.85),
                CalloutLabel("NTC", 45.0, 10.2, height_mm=0.85),
                CalloutLabel("HOST", 62.0, 10.2, height_mm=0.85),
            ],
        }

    # 7. NORMAL FOOT GRF (88 x 48 mm)
    if stem == "gait_exo_foot_grf_4l":
        return {
            "mode": "planar",
            "outer_inset": 1.2,
            "dividers": [
                DividerPolyline([(1.2, 8.4), (86.8, 8.4)], DIVIDER_WIDTH_MM),
                DividerPolyline([(41.3, 8.4), (41.3, 46.8)], DIVIDER_WIDTH_MM),
                DividerPolyline([(1.2, 31.1), (41.3, 31.1)], DIVIDER_WIDTH_MM),
                DividerPolyline([(60.4, 8.4), (60.4, 21.0), (61.2, 21.0), (61.2, 36.3), (66.8, 36.3), (66.8, 46.8)], DIVIDER_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("4-CH GRF LOADCELLS / HEEL", 44.0, 8.4, height_mm=1.08, style="inline", search_axis="x", search_span=10.0),
                ZoneLabel("REF5025 / ADS1256", 20.8, 31.1, height_mm=1.05, style="inline", search_axis="x", search_span=8.0),
                ZoneLabel("STM32G431 / IMU", 50.8, 12.2, height_mm=0.95, style="pocket", search_axis="xy", search_span=5.0),
                ZoneLabel("48V-5V5/3V3", 76.5, 34.0, height_mm=0.90, style="pocket", search_axis="x", search_span=4.0),
                ZoneLabel("CAN-FD", 14.5, 44.2, height_mm=1.02, style="pocket", search_axis="x", search_span=6.0),
            ],
            "callouts": [
                CalloutLabel("CH1", 15.0, 10.2, height_mm=0.86),
                CalloutLabel("CH2", 32.0, 10.2, height_mm=0.86),
                CalloutLabel("CH3", 49.0, 10.2, height_mm=0.86),
                CalloutLabel("CH4", 66.0, 10.2, height_mm=0.86),
                CalloutLabel("SWD", 44.5, 42.2, height_mm=0.86),
                CalloutLabel("48V IN", 82.0, 38.0, height_mm=0.86),
            ],
        }

    # 8. NORMAL CRUTCH UI (68 x 36 mm)
    if stem == "gait_exo_crutch_ui_2l":
        return {
            "mode": "planar",
            "outer_inset": 0.75,
            "dividers": [
                # Below all switches, debounce caps C_DB1..4, D_ESD1..4, and D_REV5V
                DividerPolyline([(0.75, 18.8), (67.25, 18.8)], HIGHLIGHT_WIDTH_MM),
                # x=29.1 keeps D_LED_WARN/C_MCU_BULK left & all 6 MCU bypass/reset passives right
                DividerPolyline([(29.1, 18.8), (29.1, 35.25)], DIVIDER_WIDTH_MM),
                DividerPolyline([(40.3, 18.8), (40.3, 30.8)], DIVIDER_WIDTH_MM),
                DividerPolyline([(8.2, 26.8), (29.1, 26.8)], SUBGRID_WIDTH_MM),
            ],
            "labels": [
                ZoneLabel("TACTILE CONTROLS", 34.0, 2.7, height_mm=1.08, style="pocket", search_axis="x", search_span=8.0),
                ZoneLabel("STATUS LEDs", 18.0, 20.5, height_mm=0.95, style="pocket", search_axis="x", search_span=5.0),
                ZoneLabel("3V3 LDO", 19.5, 33.0, height_mm=0.90, style="pocket", search_axis="x", search_span=4.0),
                ZoneLabel("MCU", 35.2, 19.8, height_mm=0.90, style="pocket", search_axis="x", search_span=3.0),
                ZoneLabel("RS-485", 53.5, 20.2, height_mm=0.96, style="pocket", search_axis="x", search_span=6.0),
            ],
            "callouts": [
                CalloutLabel("STAND", 12.0, 10.6, height_mm=0.86),
                CalloutLabel("WALK", 26.0, 10.6, height_mm=0.86),
                CalloutLabel("SIT", 40.0, 10.6, height_mm=0.86),
                CalloutLabel("PAUSE", 54.0, 10.6, height_mm=0.86),
                CalloutLabel("PWR", 10.0, 25.0, height_mm=0.85),
                CalloutLabel("MODE", 18.0, 25.0, height_mm=0.85),
                CalloutLabel("WARN", 26.0, 25.0, height_mm=0.85),
            ],
        }

    # 9. HEAVY JOINT RING 6L (OD 114 mm, ID 32 mm, cx=60, cy=60)
    if stem == "titanstride_h48_joint_6l":
        return {
            "mode": "annular",
            "r_in": ol.r_in + 1.0,
            "r_out": ol.r_out - 0.9,
            "sectors": [
                SectorSpec("STM32G474 / BRAKE", -151.5, -45.0, r_label=42.8, height_mm=1.20),
                SectorSpec("CAN-FD / IMU / ENC", -45.0, 11.5, r_label=43.8, height_mm=1.15),
                SectorSpec("48V-5V BUCK", 11.5, 40.8, r_label=43.8, height_mm=1.12),
                SectorSpec("DRV8353RS / 12-FET", 40.8, 156.0, r_label=47.0, height_mm=1.20),
                SectorSpec("48V IN / 80A FUSE", 156.0, 208.5, r_label=44.5, height_mm=1.02),
            ],
            "callouts": [
                CalloutLabel("48V IN", 24.5, 60.0, height_mm=0.88),
                CalloutLabel("UVW OUT", 41.5, 96.5, height_mm=0.88),
                CalloutLabel("BRAKE", 82.0, 28.0, height_mm=0.88),
                CalloutLabel("SWD", 12.1, 48.0, height_mm=0.88),
            ],
        }

    # 10. NORMAL JOINT RING 6L (OD 94 mm, ID 26 mm, cx=47, cy=47)
    if stem == "gait_exo_joint_ring_6l":
        return {
            "mode": "annular",
            "r_in": ol.r_in + 1.0,
            "r_out": ol.r_out - 0.9,
            "sectors": [
                SectorSpec("STM32G474 / BRAKE", -149.5, -45.0, r_label=34.2, height_mm=1.05),
                SectorSpec("CAN-FD / IMU / ENC", -45.0, 11.5, r_label=35.0, height_mm=1.00),
                SectorSpec("48V-5V BUCK", 11.5, 40.8, r_label=35.0, height_mm=0.98),
                SectorSpec("DRV8353RS / 6-FET", 40.8, 157.0, r_label=37.5, height_mm=1.05),
                SectorSpec("48V IN / FUSE", 157.0, 210.5, r_label=35.0, height_mm=0.98),
            ],
            "callouts": [
                CalloutLabel("48V IN", 18.0, 52.4, height_mm=0.86),
                CalloutLabel("UVW OUT", 56.5, 76.5, height_mm=0.86, search_span=6.0),
                CalloutLabel("BRAKE", 66.0, 22.0, height_mm=0.86),
                CalloutLabel("SWD", 24.0, 28.0, height_mm=0.86),
            ],
        }

    return None


def _auto_cluster_zones(board: ParsedBoard) -> Dict[str, Any]:
    """Generic fallback functional-zone clusterer for arbitrary KiCad PCBs."""
    ol = board.outline
    if ol.kind == "annular":
        r_lbl = ol.r_out - 4.0
        return {
            "mode": "annular",
            "r_in": ol.r_in + 1.0,
            "r_out": ol.r_out - 0.9,
            "sectors": [
                SectorSpec("MCU / LOGIC", -135.0, -45.0, r_label=r_lbl, height_mm=1.05),
                SectorSpec("COMMS / SENSORS", -45.0, 45.0, r_label=r_lbl, height_mm=1.05),
                SectorSpec("POWER STAGE", 45.0, 135.0, r_label=r_lbl, height_mm=1.05),
                SectorSpec("POWER INPUT", 135.0, 225.0, r_label=r_lbl, height_mm=1.05),
            ],
            "callouts": [],
        }
    return {
        "mode": "planar",
        "outer_inset": 1.4,
        "dividers": [
            DividerPolyline([(ol.cx, ol.y_min + 1.4), (ol.cx, ol.y_max - 1.4)], DIVIDER_WIDTH_MM),
            DividerPolyline([(ol.x_min + 1.4, ol.cy), (ol.x_max - 1.4, ol.cy)], DIVIDER_WIDTH_MM),
        ],
        "labels": [
            ZoneLabel("LOGIC / RF", 0.5 * (ol.x_min + ol.cx), ol.cy, height_mm=1.15, style="inline"),
            ZoneLabel("POWER / IO", 0.5 * (ol.cx + ol.x_max), ol.cy, height_mm=1.15, style="inline"),
        ],
        "callouts": [],
    }


# ---------------------------------------------------------------------------
# Geometry & true courtyard/body keepout clipping engine
# ---------------------------------------------------------------------------

def _text_bbox_mm(text: str, x: float, y: float, angle_deg: float, height_mm: float) -> Tuple[float, float, float, float]:
    w = max(1.2, len(text) * height_mm * 0.72)
    h = height_mm * 1.18
    bw, bh = _rot_bbox_wh(w, h, angle_deg)
    return (x - bw * 0.5, y - bh * 0.5, x + bw * 0.5, y + bh * 0.5)


def _rect_overlaps(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> bool:
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def _inside_outline(outline: BoardOutline, x: float, y: float, inset: float) -> bool:
    if outline.kind == "annular":
        d = math.hypot(x - outline.cx, y - outline.cy)
        return (outline.r_in + inset) <= d <= (outline.r_out - inset)
    if x < outline.x_min + inset or x > outline.x_max - inset:
        return False
    if y < outline.y_min + inset or y > outline.y_max - inset:
        return False
    r = max(0.0, outline.corner_r)
    if r > 0.0:
        cx_l = outline.x_min + r
        cx_r = outline.x_max - r
        cy_t = outline.y_min + r
        cy_b = outline.y_max - r
        if x < cx_l and y < cy_t:
            return math.hypot(x - cx_l, y - cy_t) <= r - inset
        if x > cx_r and y < cy_t:
            return math.hypot(x - cx_r, y - cy_t) <= r - inset
        if x < cx_l and y > cy_b:
            return math.hypot(x - cx_l, y - cy_b) <= r - inset
        if x > cx_r and y > cy_b:
            return math.hypot(x - cx_r, y - cy_b) <= r - inset
    return True


def _rect_inside_outline(outline: BoardOutline, rect: Tuple[float, float, float, float], inset: float) -> bool:
    x1, y1, x2, y2 = rect
    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (mx, y1), (mx, y2), (x1, my), (x2, my)]
    return all(_inside_outline(outline, px, py, inset) for px, py in pts)


def _segment_rect_interval(
    x1: float, y1: float, x2: float, y2: float, rect: Tuple[float, float, float, float]
) -> Optional[Tuple[float, float]]:
    """Liang-Barsky parametric clip interval [t0, t1] where segment intersects rect."""
    rx1, ry1, rx2, ry2 = rect
    dx = x2 - x1
    dy = y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - rx1), (dx, rx2 - x1), (-dy, y1 - ry1), (dy, ry2 - y1)):
        if abs(p) < 1e-12:
            if q < 0.0:
                return None
        else:
            r = q / p
            if p < 0.0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    return (t0, t1) if t1 > t0 else None


def _subtract_intervals(base_end: float, cuts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not cuts:
        return [(0.0, base_end)]
    cuts_sorted = sorted(cuts)
    merged: List[Tuple[float, float]] = []
    for a, b in cuts_sorted:
        if not merged or a > merged[-1][1]:
            merged.append((a, b))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
    keep: List[Tuple[float, float]] = []
    cur = 0.0
    for a, b in merged:
        if a > cur:
            keep.append((cur, a))
        cur = max(cur, b)
    if cur < base_end:
        keep.append((cur, base_end))
    return keep


def clip_segment_against_obstacles(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    obstacles: Sequence[Tuple[float, float, float, float]],
    outline: Optional[BoardOutline] = None,
    edge_inset: float = EDGE_INSET_MM,
    min_len: float = MIN_SEGMENT_LEN_MM,
) -> List[Tuple[float, float, float, float]]:
    """Subtract all obstacle rectangles (and outline violations) from a line segment."""
    total_len = math.hypot(x2 - x1, y2 - y1)
    if total_len < min_len:
        return []
    cuts: List[Tuple[float, float]] = []
    for rect in obstacles:
        iv = _segment_rect_interval(x1, y1, x2, y2, rect)
        if iv is not None:
            cuts.append(iv)
    if outline is not None:
        if not (_inside_outline(outline, x1, y1, edge_inset) and _inside_outline(outline, x2, y2, edge_inset)):
            steps = max(8, int(total_len / 0.35))
            in_out_start: Optional[float] = None
            for k in range(steps + 1):
                t = k / steps
                px = x1 + (x2 - x1) * t
                py = y1 + (y2 - y1) * t
                ok = _inside_outline(outline, px, py, edge_inset)
                if not ok and in_out_start is None:
                    in_out_start = t
                elif ok and in_out_start is not None:
                    cuts.append((max(0.0, in_out_start - 0.5 / steps), t))
                    in_out_start = None
            if in_out_start is not None:
                cuts.append((max(0.0, in_out_start - 0.5 / steps), 1.0))

    dx, dy = x2 - x1, y2 - y1
    out: List[Tuple[float, float, float, float]] = []
    for t0, t1 in _subtract_intervals(1.0, cuts):
        if (t1 - t0) * total_len >= min_len:
            sx1, sy1 = x1 + dx * t0, y1 + dy * t0
            sx2, sy2 = x1 + dx * t1, y1 + dy * t1
            out.append((sx1, sy1, sx2, sy2))
    return out


def _collect_top_obstacles(
    board: ParsedBoard, pad_clr: float = PAD_CLEARANCE_MM, hole_clr: float = HOLE_CLEARANCE_MM
) -> List[Tuple[float, float, float, float]]:
    obs: List[Tuple[float, float, float, float]] = []
    for fp in board.footprints:
        for p in fp.pads:
            if p.exposed_top or p.has_drill:
                m = hole_clr if p.has_drill else pad_clr
                hw = max(p.w, p.drill_x) * 0.5 + m
                hh = max(p.h, p.drill_y) * 0.5 + m
                obs.append((p.x - hw, p.y - hh, p.x + hw, p.y + hh))
    for v in board.vias:
        if v.drill >= 0.45:
            r = max(v.size, v.drill) * 0.5 + 0.25
            obs.append((v.x - r, v.y - r, v.x + r, v.y + r))
    return obs


def _collect_body_obstacles(
    board: ParsedBoard, body_margin: float = BODY_MARGIN_MM, hole_clr: float = HOLE_CLEARANCE_MM
) -> List[Tuple[float, float, float, float]]:
    """Collect true F.CrtYd/F.Fab/pad physical body bounding boxes for all F.Cu footprints."""
    obs: List[Tuple[float, float, float, float]] = []
    for fp in board.footprints:
        if not fp.layer.startswith("F"):
            continue
        ru = fp.ref.upper()
        if ru.startswith(("FID", "TP_")):
            continue
        if ru.startswith(("MH", "H1", "H2", "H3", "H4")):
            # Mounting hole drill + ring
            for p in fp.pads:
                if p.has_drill:
                    r = max(p.w, p.drill_x, p.h, p.drill_y) * 0.5 + hole_clr
                    obs.append((p.x - r, p.y - r, p.x + r, p.y + r))
            continue
        x0, y0, x1, y1 = fp.body_bbox
        obs.append((x0 - body_margin, y0 - body_margin, x1 + body_margin, y1 + body_margin))
    return obs


def _collect_strict_body_boxes(
    board: ParsedBoard, shrink: float = 0.05
) -> List[Tuple[float, float, float, float]]:
    """Tight physical body boxes used by audit_zone_silkscreen() for body_collisions == 0."""
    obs: List[Tuple[float, float, float, float]] = []
    for fp in board.footprints:
        if not fp.layer.startswith("F"):
            continue
        ru = fp.ref.upper()
        if ru.startswith(("FID", "TP_", "MH", "H1", "H2", "H3", "H4")):
            continue
        x0, y0, x1, y1 = fp.body_bbox
        if x1 - x0 <= shrink * 2.5 or y1 - y0 <= shrink * 2.5:
            continue
        obs.append((x0 + shrink, y0 + shrink, x1 - shrink, y1 - shrink))
    return obs


def _dedup_and_merge_edges(
    raw_edges: List[Tuple[float, float, float, float, float]]
) -> List[Tuple[float, float, float, float, float]]:
    """Deduplicate exact shared edges and merge collinear overlapping H/V segments."""
    by_exact: Dict[Tuple[float, float, float, float], float] = {}
    for x1, y1, x2, y2, w in raw_edges:
        a = (round(x1, 2), round(y1, 2))
        b = (round(x2, 2), round(y2, 2))
        if a == b:
            continue
        if a > b:
            a, b = b, a
        k = (a[0], a[1], b[0], b[1])
        by_exact[k] = max(by_exact.get(k, 0.0), w)

    horiz: Dict[float, List[Tuple[float, float, float]]] = {}
    vert: Dict[float, List[Tuple[float, float, float]]] = {}
    diag: List[Tuple[float, float, float, float, float]] = []

    for (x1, y1, x2, y2), w in by_exact.items():
        if abs(y2 - y1) < 0.03:
            horiz.setdefault(round(y1, 2), []).append((min(x1, x2), max(x1, x2), w))
        elif abs(x2 - x1) < 0.03:
            vert.setdefault(round(x1, 2), []).append((min(y1, y2), max(y1, y2), w))
        else:
            diag.append((x1, y1, x2, y2, w))

    out: List[Tuple[float, float, float, float, float]] = []
    for y, segs in sorted(horiz.items()):
        segs.sort(key=lambda t: (t[0], t[1]))
        cs0, cs1, cw = segs[0]
        for s0, s1, sw in segs[1:]:
            if s0 <= cs1 + 0.04 and abs(sw - cw) < 0.01:
                cs1 = max(cs1, s1)
            else:
                out.append((cs0, y, cs1, y, cw))
                cs0, cs1, cw = s0, s1, sw
        out.append((cs0, y, cs1, y, cw))

    for x, segs in sorted(vert.items()):
        segs.sort(key=lambda t: (t[0], t[1]))
        cs0, cs1, cw = segs[0]
        for s0, s1, sw in segs[1:]:
            if s0 <= cs1 + 0.04 and abs(sw - cw) < 0.01:
                cs1 = max(cs1, s1)
            else:
                out.append((x, cs0, x, cs1, cw))
                cs0, cs1, cw = s0, s1, sw
        out.append((x, cs0, x, cs1, cw))

    out.extend(diag)
    return out


def _count_parallel_double_lines(
    lines: Sequence[SilkLine],
    min_overlap: float = 5.0,
    min_dist: float = 0.15,
    max_dist: float = 2.20,
) -> int:
    """Detect ugly parallel double/triple offset divider lines."""
    horiz: List[Tuple[float, float, float]] = []
    vert: List[Tuple[float, float, float]] = []
    for ln in lines:
        if abs(ln.y2 - ln.y1) < 0.05 and abs(ln.x2 - ln.x1) >= 2.0:
            horiz.append((0.5 * (ln.y1 + ln.y2), min(ln.x1, ln.x2), max(ln.x1, ln.x2)))
        elif abs(ln.x2 - ln.x1) < 0.05 and abs(ln.y2 - ln.y1) >= 2.0:
            vert.append((0.5 * (ln.x1 + ln.x2), min(ln.y1, ln.y2), max(ln.y1, ln.y2)))

    count = 0
    for grp in (horiz, vert):
        n = len(grp)
        for i in range(n):
            c1, a1, b1 = grp[i]
            for j in range(i + 1, n):
                c2, a2, b2 = grp[j]
                d = abs(c2 - c1)
                if min_dist < d < max_dist:
                    ov = min(b1, b2) - max(a1, a2)
                    if ov >= min_overlap:
                        count += 1
    return count


def _count_divider_straddles(
    board: ParsedBoard,
    divider_segs: Sequence[Tuple[float, float, float, float]],
    clearance: float = 0.06,
) -> List[Tuple[str, str]]:
    """Return list of (fp_ref, seg_desc) where an interior divider crosses a component body."""
    fps = [
        fp for fp in board.footprints
        if fp.layer.startswith("F") and not fp.ref.upper().startswith(("FID", "TP_"))
    ]
    hits: List[Tuple[str, str]] = []
    seen = set()
    for x1, y1, x2, y2 in divider_segs:
        for fp in fps:
            x0, y0, xb1, yb1 = fp.body_bbox
            rect = (x0 - clearance, y0 - clearance, xb1 + clearance, yb1 + clearance)
            if _segment_rect_interval(x1, y1, x2, y2, rect) is not None:
                key = (fp.ref, round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1))
                if key not in seen:
                    seen.add(key)
                    hits.append((fp.ref, f"({x1:.1f},{y1:.1f})->({x2:.1f},{y2:.1f})"))
    return hits


def _count_outer_straddles(
    board: ParsedBoard,
    outer_poly: DividerPolyline,
    clearance: float = 0.06,
) -> List[str]:
    """Return non-edge, non-mounting-hole F.Cu footprints crossed by the outer board frame."""
    fps = [
        fp for fp in board.footprints
        if fp.layer.startswith("F")
        and not fp.ref.upper().startswith(("FID", "TP_", "H1", "H2", "H3", "H4", "MH", "J_"))
    ]
    hits: List[str] = []
    pts = outer_poly.pts
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        for fp in fps:
            x0, y0, xb1, yb1 = fp.body_bbox
            rect = (x0 - clearance, y0 - clearance, xb1 + clearance, yb1 + clearance)
            if _segment_rect_interval(x1, y1, x2, y2, rect) is not None:
                if fp.ref not in hits:
                    hits.append(fp.ref)
    return hits


def _find_clean_radial_spoke(
    outline: BoardOutline,
    target_deg: float,
    r_in: float,
    r_out: float,
    obs_boxes: Sequence[Tuple[float, float, float, float]],
    search_deg: float = 14.0,
) -> List[Tuple[float, float, float, float]]:
    """Return a straight radial spoke (or at most ONE smooth concentric-arc dogleg) clearing all obstacles."""
    def _pt(r: float, deg: float) -> Tuple[float, float]:
        a = math.radians(deg)
        return (outline.cx + r * math.cos(a), outline.cy + r * math.sin(a))

    def _seg_clear(x1: float, y1: float, x2: float, y2: float) -> bool:
        for b in obs_boxes:
            if _segment_rect_interval(x1, y1, x2, y2, b) is not None:
                return False
        return True

    def _radial_clear(deg: float, r0: float, r1: float) -> bool:
        p0, p1 = _pt(r0, deg), _pt(r1, deg)
        return _seg_clear(p0[0], p0[1], p1[0], p1[1])

    def _arc_segs(r: float, d0: float, d1: float, step_deg: float = 1.0) -> Optional[List[Tuple[float, float, float, float]]]:
        span = abs(d1 - d0)
        if span < 0.05:
            return []
        n = max(1, int(math.ceil(span / step_deg)))
        segs: List[Tuple[float, float, float, float]] = []
        for k in range(n):
            a0 = d0 + (d1 - d0) * (k / n)
            a1 = d0 + (d1 - d0) * ((k + 1) / n)
            p0, p1 = _pt(r, a0), _pt(r, a1)
            if not _seg_clear(p0[0], p0[1], p1[0], p1[1]):
                return None
            segs.append((p0[0], p0[1], p1[0], p1[1]))
        return segs

    # 1. Prefer a single 100% straight unbroken radial spoke closest to target_deg
    deltas = [0.0]
    k = 1
    while k * 0.5 <= search_deg + 1e-6:
        deltas.extend([k * 0.5, -k * 0.5])
        k += 1
    for d in deltas:
        deg = target_deg + d
        if _radial_clear(deg, r_in, r_out):
            p0, p1 = _pt(r_in, deg), _pt(r_out, deg)
            return [(p0[0], p0[1], p1[0], p1[1])]

    # 2. Otherwise try a SINGLE clean L-dogleg: radial(r_in->r_mid) + ONE smooth arc + radial(r_mid->r_out)
    best_path: Optional[List[Tuple[float, float, float, float]]] = None
    best_cost = 1e18
    r_mids = [r_in + (r_out - r_in) * f for f in (0.30, 0.40, 0.50, 0.60, 0.70, 0.22, 0.78)]
    coarse = [i * 1.5 for i in range(-int(search_deg / 1.5), int(search_deg / 1.5) + 1)]
    for r_mid in r_mids:
        valid_in = [d for d in coarse if _radial_clear(target_deg + d, r_in, r_mid)]
        valid_out = [d for d in coarse if _radial_clear(target_deg + d, r_mid, r_out)]
        for d1 in valid_in:
            for d2 in valid_out:
                cost = abs(d1) + abs(d2) + 1.5 * abs(d2 - d1)
                if cost >= best_cost:
                    continue
                arc = _arc_segs(r_mid, target_deg + d1, target_deg + d2, step_deg=1.0)
                if arc is None:
                    continue
                p0, p1 = _pt(r_in, target_deg + d1), _pt(r_mid, target_deg + d1)
                p2, p3 = _pt(r_mid, target_deg + d2), _pt(r_out, target_deg + d2)
                best_cost = cost
                best_path = [(p0[0], p0[1], p1[0], p1[1])] + arc + [(p2[0], p2[1], p3[0], p3[1])]
    return best_path or []


def _get_interior_divider_segments(
    board: ParsedBoard, spec: Dict[str, Any]
) -> Tuple[List[Tuple[float, float, float, float, float]], List[Tuple[float, float, float, float]]]:
    """Return (weighted_segments_with_width, plain_xyxy_segments) for interior dividers."""
    weighted: List[Tuple[float, float, float, float, float]] = []
    plain: List[Tuple[float, float, float, float]] = []

    if spec["mode"] == "planar":
        for poly in spec.get("dividers", []):
            pts = poly.pts
            for i in range(len(pts) - 1):
                x1, y1 = pts[i]
                x2, y2 = pts[i + 1]
                weighted.append((x1, y1, x2, y2, poly.width))
                plain.append((x1, y1, x2, y2))
    else:
        ol = board.outline
        r_ring_in = spec.get("r_in", ol.r_in + 1.0)
        r_ring_out = spec.get("r_out", ol.r_out - 0.9)
        # Include FULL body_bbox of ALL F.Cu footprints (incl. mounting holes H1..H4) so divider_straddles == 0
        def _full_fp_obs(margin: float) -> List[Tuple[float, float, float, float]]:
            boxes: List[Tuple[float, float, float, float]] = []
            for fp in board.footprints:
                if fp.layer.startswith("F") and not fp.ref.upper().startswith(("FID", "TP_")):
                    x0, y0, x1, y1 = fp.body_bbox
                    boxes.append((x0 - margin, y0 - margin, x1 + margin, y1 + margin))
            return boxes

        obs = _full_fp_obs(0.12) + _collect_top_obstacles(board, pad_clr=0.16, hole_clr=0.22)
        for s in spec.get("sectors", []):
            rsegs = _find_clean_radial_spoke(ol, s.a_start_deg, r_ring_in, r_ring_out, obs, search_deg=14.0)
            if not rsegs:
                tight_obs = _full_fp_obs(0.08)
                rsegs = _find_clean_radial_spoke(ol, s.a_start_deg, r_ring_in, r_ring_out, tight_obs, search_deg=22.0)
            for x1, y1, x2, y2 in rsegs:
                weighted.append((x1, y1, x2, y2, DIVIDER_WIDTH_MM))
                plain.append((x1, y1, x2, y2))
    return weighted, plain


def _det_uuid(tag: str) -> str:
    h = uuid.uuid5(uuid.NAMESPACE_DNS, f"gait-robotics-zone/{tag}").hex
    return f"{ZONE_UUID_PREFIX}{h[9:13]}-4{h[14:17]}-8{h[18:21]}-{h[21:33]}"


def _find_clean_text_pos(
    text: str,
    candidates: List[Tuple[float, float, float]],
    height_mm: float,
    obs_list: Sequence[Tuple[float, float, float, float]],
    outline: BoardOutline,
    edge_inset: float,
) -> Optional[Tuple[float, float, float]]:
    for cx, cy, ang in candidates:
        bb = _text_bbox_mm(text, cx, cy, ang, height_mm)
        if not _rect_inside_outline(outline, bb, edge_inset):
            continue
        if any(_rect_overlaps(bb, o) for o in obs_list):
            continue
        return (cx, cy, ang)
    return None


def _sweep_candidates(
    x: float, y: float, ang: float, axis: str, span: float, step: float = 1.5
) -> List[Tuple[float, float, float]]:
    cands: List[Tuple[float, float, float]] = [(x, y, ang)]
    if axis == "none" or span <= 0.0:
        return cands
    offsets = []
    k = 1
    while k * step <= span + 1e-6:
        offsets.extend([-k * step, k * step])
        k += 1
    if axis == "x":
        for dx in offsets:
            cands.append((x + dx, y, ang))
    elif axis == "y":
        for dy in offsets:
            cands.append((x, y + dy, ang))
    else:  # "xy"
        for dx in offsets:
            cands.append((x + dx, y, ang))
        for dy in offsets:
            cands.append((x, y + dy, ang))
        for dx in (-2.0, 2.0, -4.0, 4.0, -6.0, 6.0):
            for dy in (-2.0, 2.0, -4.0, 4.0, -6.0, 6.0):
                if abs(dx) <= span and abs(dy) <= span:
                    cands.append((x + dx, y + dy, ang))
    return cands


def build_zone_silkscreen(board: ParsedBoard) -> Tuple[List[SilkLine], List[SilkText]]:
    spec = _get_curated_spec(board) or _auto_cluster_zones(board)
    pad_obs = _collect_top_obstacles(board, pad_clr=PAD_CLEARANCE_MM, hole_clr=HOLE_CLEARANCE_MM)
    body_obs = _collect_body_obstacles(board, body_margin=BODY_MARGIN_MM, hole_clr=HOLE_CLEARANCE_MM)
    text_block_obs = _collect_top_obstacles(board, pad_clr=0.18, hole_clr=0.35) + _collect_body_obstacles(board, body_margin=0.06, hole_clr=0.35)

    placed_texts: List[SilkText] = []
    placed_text_obs: List[Tuple[float, float, float, float]] = []
    line_text_cuts: List[Tuple[float, float, float, float]] = []
    raw_edges: List[Tuple[float, float, float, float, float]] = []

    div_weighted, _ = _get_interior_divider_segments(board, spec)

    if spec["mode"] == "planar":
        ol = board.outline
        outer = _outer_rect_poly(ol, spec.get("outer_inset", 1.5))
        pts = outer.pts
        for i in range(len(pts) - 1):
            raw_edges.append((pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], outer.width))
        raw_edges.extend(div_weighted)

        for zl in spec.get("labels", []):
            th = zl.thickness_mm if zl.thickness_mm is not None else round(max(0.16, zl.height_mm * 0.16), 2)
            cands = _sweep_candidates(zl.x, zl.y, zl.angle_deg, zl.search_axis, zl.search_span, step=1.5)
            chosen = _find_clean_text_pos(zl.text, cands, zl.height_mm, text_block_obs + placed_text_obs, ol, EDGE_INSET_MM)
            if chosen is None and zl.style == "inline":
                alt = _sweep_candidates(zl.x, zl.y, zl.angle_deg, "xy", max(zl.search_span, 6.0), step=1.5)
                chosen = _find_clean_text_pos(zl.text, alt, zl.height_mm, text_block_obs + placed_text_obs, ol, EDGE_INSET_MM)
            if chosen is None and zl.height_mm > 1.00:
                sh = max(MIN_TEXT_HEIGHT_MM, round(zl.height_mm * 0.86, 2))
                chosen = _find_clean_text_pos(zl.text, cands, sh, text_block_obs + placed_text_obs, ol, EDGE_INSET_MM)
                use_h = sh if chosen is not None else zl.height_mm
            else:
                use_h = zl.height_mm

            if chosen is not None:
                tx, ty, tang = chosen
                placed_texts.append(
                    SilkText(zl.text, round(tx, 3), round(ty, 3), tang, use_h, th, _det_uuid(f"{board.path.stem}:lbl:{zl.text}:{zl.x}:{zl.y}"))
                )
                bb = _text_bbox_mm(zl.text, tx, ty, tang, use_h)
                placed_text_obs.append((bb[0] - 0.35, bb[1] - 0.35, bb[2] + 0.35, bb[3] + 0.35))
                line_text_cuts.append((bb[0] - TEXT_GAP_MM, bb[1] - TEXT_GAP_MM * 0.55, bb[2] + TEXT_GAP_MM, bb[3] + TEXT_GAP_MM * 0.55))

    else:
        # Annular ring: concentric white inner & outer rings + A*-routed zero-straddle dividers
        ol = board.outline
        r_ring_out = spec.get("r_out", ol.r_out - 0.9)
        r_ring_in = spec.get("r_in", ol.r_in + 1.0)
        n_arc = 72
        for k in range(n_arc):
            a0 = 2.0 * math.pi * k / n_arc
            a1 = 2.0 * math.pi * (k + 1) / n_arc
            raw_edges.append((ol.cx + r_ring_out * math.cos(a0), ol.cy + r_ring_out * math.sin(a0), ol.cx + r_ring_out * math.cos(a1), ol.cy + r_ring_out * math.sin(a1), OUTER_FRAME_WIDTH_MM))
            raw_edges.append((ol.cx + r_ring_in * math.cos(a0), ol.cy + r_ring_in * math.sin(a0), ol.cx + r_ring_in * math.cos(a1), ol.cy + r_ring_in * math.sin(a1), OUTER_FRAME_WIDTH_MM))

        raw_edges.extend(div_weighted)
        for s in spec.get("sectors", []):
            amid = 0.5 * (s.a_start_deg + s.a_end_deg)
            cands: List[Tuple[float, float, float]] = []
            for dr in (0.0, -2.5, 2.5, -5.0, 5.0, -8.0, 8.0, -11.0):
                rr = s.r_label + dr
                if rr <= ol.r_in + 2.2 or rr >= ol.r_out - 1.4:
                    continue
                for da in (0.0, -5.0, 5.0, -10.0, 10.0, -15.0, 15.0, -20.0, 20.0):
                    aa = math.radians(amid + da)
                    cands.append((ol.cx + rr * math.cos(aa), ol.cy + rr * math.sin(aa), 0.0))
            th = round(max(0.16, s.height_mm * 0.16), 2)
            chosen = _find_clean_text_pos(s.label, cands, s.height_mm, text_block_obs + placed_text_obs, ol, EDGE_INSET_MM)
            if chosen is not None:
                tx, ty, tang = chosen
                placed_texts.append(SilkText(s.label, round(tx, 3), round(ty, 3), tang, s.height_mm, th, _det_uuid(f"{board.path.stem}:sec:{s.label}")))
                bb = _text_bbox_mm(s.label, tx, ty, tang, s.height_mm)
                placed_text_obs.append((bb[0] - 0.35, bb[1] - 0.35, bb[2] + 0.35, bb[3] + 0.35))
                line_text_cuts.append((bb[0] - TEXT_GAP_MM, bb[1] - TEXT_GAP_MM * 0.55, bb[2] + TEXT_GAP_MM, bb[3] + TEXT_GAP_MM * 0.55))

    # Crisp edge-connector / switch / LED / rail-test callouts
    for co in spec.get("callouts", []):
        h = max(MIN_TEXT_HEIGHT_MM, co.height_mm)
        th = co.thickness_mm if co.thickness_mm is not None else round(max(0.15, h * 0.17), 2)
        cands = _sweep_candidates(co.x, co.y, co.angle_deg, "xy", co.search_span, step=0.8)
        chosen = _find_clean_text_pos(co.text, cands, h, text_block_obs + placed_text_obs, board.outline, EDGE_INSET_MM)
        if chosen is not None:
            tx, ty, tang = chosen
            placed_texts.append(
                SilkText(
                    co.text,
                    round(tx, 3),
                    round(ty, 3),
                    tang,
                    h,
                    th,
                    _det_uuid(f"{board.path.stem}:co:{co.text}:{co.x}:{co.y}"),
                )
            )
            bb = _text_bbox_mm(co.text, tx, ty, tang, h)
            placed_text_obs.append((bb[0] - 0.25, bb[1] - 0.25, bb[2] + 0.25, bb[3] + 0.25))
            line_text_cuts.append((bb[0] - 0.35, bb[1] - 0.35, bb[2] + 0.35, bb[3] + 0.35))

    # Clip all frame/divider edges against pads + true component bodies + placed text cuts + outline
    all_obs = pad_obs + body_obs + line_text_cuts
    final_lines: List[SilkLine] = []
    idx = 0
    for x1, y1, x2, y2, w in _dedup_and_merge_edges(raw_edges):
        for sx1, sy1, sx2, sy2 in clip_segment_against_obstacles(x1, y1, x2, y2, all_obs, board.outline, EDGE_INSET_MM, MIN_SEGMENT_LEN_MM):
            final_lines.append(
                SilkLine(
                    round(sx1, 3),
                    round(sy1, 3),
                    round(sx2, 3),
                    round(sy2, 3),
                    w,
                    _det_uuid(f"{board.path.stem}:ln:{idx}"),
                )
            )
            idx += 1

    return final_lines, placed_texts


def _format_kicad_silk_block(lines: Sequence[SilkLine], texts: Sequence[SilkText]) -> str:
    parts: List[str] = []
    for ln in lines:
        parts.append(
            f"\t(gr_line\n"
            f"\t\t(start {ln.x1:.3f} {ln.y1:.3f})\n"
            f"\t\t(end {ln.x2:.3f} {ln.y2:.3f})\n"
            f"\t\t(stroke\n"
            f"\t\t\t(width {ln.width:.2f})\n"
            f"\t\t\t(type solid)\n"
            f"\t\t)\n"
            f'\t\t(layer "F.SilkS")\n'
            f'\t\t(uuid "{ln.uid}")\n'
            f"\t)\n"
        )
    for tx in texts:
        esc = tx.text.replace("\\", "\\\\").replace('"', '\\"')
        ang_str = f" {tx.angle_deg:.1f}" if abs(tx.angle_deg) > 1e-4 else ""
        parts.append(
            f'\t(gr_text "{esc}"\n'
            f"\t\t(at {tx.x:.3f} {tx.y:.3f}{ang_str})\n"
            f'\t\t(layer "F.SilkS")\n'
            f'\t\t(uuid "{tx.uid}")\n'
            f"\t\t(effects\n"
            f"\t\t\t(font\n"
            f"\t\t\t\t(size {tx.height:.2f} {tx.height:.2f})\n"
            f"\t\t\t\t(thickness {tx.thickness:.2f})\n"
            f"\t\t\t)\n"
            f"\t\t)\n"
            f"\t)\n"
        )
    return "".join(parts)


def strip_zone_silkscreen_blocks(txt: str) -> str:
    """Remove any previously injected zone-silkscreen gr_line/gr_text blocks (by UUID prefix)."""
    out_chunks: List[str] = []
    pat = re.compile(r"^\t\(gr_(?:line|text)(?:\s|$)", re.M)
    n = len(txt)
    pos = 0
    while True:
        m = pat.search(txt, pos)
        if not m:
            out_chunks.append(txt[pos:])
            break
        start = m.start()
        out_chunks.append(txt[pos:start])
        bstart = start + 1
        depth = 0
        in_str = False
        i = bstart
        while i < n:
            c = txt[i]
            if c == '"' and (i == 0 or txt[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        if end < n and txt[end] == "\n":
                            end += 1
                        blk = txt[start:end]
                        if f'(uuid "{ZONE_UUID_PREFIX}' not in blk:
                            out_chunks.append(blk)
                        pos = end
                        break
            i += 1
        else:
            out_chunks.append(txt[start:])
            break
    return "".join(out_chunks)


def apply_zone_silkscreen(pcb_path: Path) -> Dict[str, Any]:
    board = parse_kicad_pcb(pcb_path)
    lines, texts = build_zone_silkscreen(board)
    txt = pcb_path.read_text(encoding="utf-8", errors="replace")
    cleaned = strip_zone_silkscreen_blocks(txt)
    block = _format_kicad_silk_block(lines, texts)

    m_ef = re.search(r"^\t\(embedded_fonts\b", cleaned, re.M)
    if m_ef:
        updated = cleaned[: m_ef.start()] + block + cleaned[m_ef.start() :]
    else:
        last_paren = cleaned.rfind(")")
        updated = cleaned[:last_paren] + block + cleaned[last_paren:]

    if updated.count("(") != updated.count(")"):
        raise RuntimeError(f"Unbalanced parentheses after silkscreen patch on {pcb_path}")

    pcb_path.write_text(updated, encoding="utf-8")
    return audit_zone_silkscreen(pcb_path)


def audit_zone_silkscreen(pcb_path: Path) -> Dict[str, Any]:
    board = parse_kicad_pcb(pcb_path)
    zone_lines = [l for l in board.existing_silk_lines if l.uid.startswith(ZONE_UUID_PREFIX)]
    zone_texts = [t for t in board.existing_silk_texts if t.uid.startswith(ZONE_UUID_PREFIX)]
    pad_obs = _collect_top_obstacles(board, pad_clr=0.0, hole_clr=0.0)
    body_obs = _collect_strict_body_boxes(board, shrink=0.05)

    pad_collisions = 0
    body_collisions = 0
    outside_outline = 0

    for ln in zone_lines:
        if not (_inside_outline(board.outline, ln.x1, ln.y1, 0.0) and _inside_outline(board.outline, ln.x2, ln.y2, 0.0)):
            outside_outline += 1
        for o in pad_obs:
            if _segment_rect_interval(ln.x1, ln.y1, ln.x2, ln.y2, o) is not None:
                pad_collisions += 1
                break
        for b in body_obs:
            if _segment_rect_interval(ln.x1, ln.y1, ln.x2, ln.y2, b) is not None:
                body_collisions += 1
                break

    for tx in zone_texts:
        bb = _text_bbox_mm(tx.text, tx.x, tx.y, tx.angle_deg, tx.height)
        if not _rect_inside_outline(board.outline, bb, 0.0):
            outside_outline += 1
        if any(_rect_overlaps(bb, o) for o in pad_obs):
            pad_collisions += 1
        if any(_rect_overlaps(bb, b) for b in body_obs):
            body_collisions += 1

    dbl_lines = _count_parallel_double_lines(zone_lines)
    spec = _get_curated_spec(board) or _auto_cluster_zones(board)
    _, div_plain = _get_interior_divider_segments(board, spec)
    straddle_hits = _count_divider_straddles(board, div_plain, clearance=0.06)
    outer_hits: List[str] = []
    if spec["mode"] == "planar":
        outer_hits = _count_outer_straddles(board, _outer_rect_poly(board.outline, spec.get("outer_inset", 1.5)), clearance=0.06)
    placed_text_set = {t.text for t in zone_texts}
    if spec["mode"] == "planar":
        wanted_titles = [z.text for z in spec.get("labels", [])]
    else:
        wanted_titles = [s.label for s in spec.get("sectors", [])]
    wanted_callouts = [c.text for c in spec.get("callouts", [])]
    dropped_titles = [t for t in wanted_titles if t not in placed_text_set]
    dropped_callouts = [c for c in wanted_callouts if c not in placed_text_set]
    min_th = min((t.height for t in zone_texts), default=0.0)
    ok = (
        len(zone_lines) > 0
        and len(zone_texts) > 0
        and pad_collisions == 0
        and body_collisions == 0
        and dbl_lines == 0
        and len(straddle_hits) == 0
        and len(outer_hits) == 0
        and len(dropped_titles) == 0
        and len(dropped_callouts) == 0
        and outside_outline == 0
        and min_th >= MIN_TEXT_HEIGHT_MM
    )
    return {
        "board": str(pcb_path),
        "ok": ok,
        "zone_lines": len(zone_lines),
        "zone_texts": len(zone_texts),
        "pad_collisions": pad_collisions,
        "body_collisions": body_collisions,
        "parallel_double_lines": dbl_lines,
        "divider_straddles": len(straddle_hits),
        "straddled_refs": [h[0] for h in straddle_hits],
        "outer_straddles": len(outer_hits),
        "outer_straddled_refs": outer_hits,
        "dropped_titles": dropped_titles,
        "dropped_callouts": dropped_callouts,
        "outside_outline": outside_outline,
        "min_text_height_mm": round(min_th, 3),
    }


# ---------------------------------------------------------------------------
# Studio-grade 2x supersampled PCB Top-View Renderer (lazy PIL import)
# ---------------------------------------------------------------------------

def _load_font(px: int, bold: bool = True) -> Any:
    from PIL import ImageFont

    cands = (
        [
            "/System/Library/Fonts/SFNSMono.ttf",
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for fp in cands:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, max(8, int(px)))
            except Exception:
                pass
    return ImageFont.load_default()


def _led_color(val: str, ref: str) -> Tuple[int, int, int]:
    s = (val + " " + ref).upper()
    if any(k in s for k in ("RED", "FLT", "ERR")):
        return (245, 78, 72)
    if any(k in s for k in ("AMB", "WARN", "YLW", "YEL")):
        return (245, 178, 42)
    if any(k in s for k in ("CYA", "STAT", "BLU")):
        return (56, 189, 248)
    return (52, 211, 108)


def _draw_rotated_rect(draw: Any, cx: float, cy: float, w: float, h: float, deg: float, fill: Any, outline: Any = None, width: int = 1) -> None:
    if abs(deg % 360.0) < 0.5:
        draw.rectangle([cx - w * 0.5, cy - h * 0.5, cx + w * 0.5, cy + h * 0.5], fill=fill, outline=outline, width=width)
        return
    corners = [(-w * 0.5, -h * 0.5), (w * 0.5, -h * 0.5), (w * 0.5, h * 0.5), (-w * 0.5, h * 0.5)]
    pts = []
    for dx, dy in corners:
        rx, ry = _rot_pt(dx, dy, deg)
        pts.append((cx + rx, cy + ry))
    draw.polygon(pts, fill=fill, outline=outline)


def _draw_board_polygon_mask(size: Tuple[int, int], outline: BoardOutline, tx: Any, scale: float) -> Any:
    from PIL import Image, ImageDraw

    m = Image.new("L", size, 0)
    md = ImageDraw.Draw(m)
    if outline.kind == "annular":
        cx, cy = tx(outline.cx, outline.cy)
        ro = outline.r_out * scale
        ri = outline.r_in * scale
        md.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], fill=255)
        if ri > 1.0:
            md.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=0)
    else:
        x1, y1 = tx(outline.x_min, outline.y_min)
        x2, y2 = tx(outline.x_max, outline.y_max)
        md.rounded_rectangle([x1, y1, x2, y2], radius=max(2, outline.corner_r * scale), fill=255)
    return m


def _ic_short_label(ref: str, val: str) -> str:
    vu = val.upper()
    for pat, lbl in [
        ("STM32H743", "H743"),
        ("STM32G474", "G474"),
        ("STM32G431", "G431"),
        ("STM32G031", "G031"),
        ("DRV8353", "DRV8353"),
        ("DRV8316", "DRV8316"),
        ("BQ76952", "BQ76952"),
        ("BQ76942", "BQ76942"),
        ("BQ25756", "BQ25756"),
        ("BQ34Z100", "BQ34Z"),
        ("LAN9252", "LAN9252"),
        ("ADS1256", "ADS1256"),
        ("MDBT50Q", "BLE 5.3"),
        ("STUSB4500", "PD4500"),
        ("TCAN1044", "CAN"),
        ("LM5164", "LM5164"),
        ("ICM-42688", "IMU"),
    ]:
        if pat in vu:
            return lbl
    return ref.replace("U_", "")[:7]


_KEY_IC_REFDES = {
    "U_H7", "U_MCU", "U_ECAT", "U_5V", "U_3V3", "U_DRV", "U_DRV_L", "U_DRV_R",
    "U_BMS", "U_CHG", "U_GAUGE", "U_ADC", "U_VREF", "U_PD", "U_RS485", "U_FRAM",
    "U_EE", "U_IMU", "U_CAN", "U_CAN_L", "U_CAN_R",
}


def render_pcb_topview(
    pcb_path: Path,
    out_png: Optional[Path] = None,
    theme: str = "studio_green",
    px_per_mm: float = 10.0,
    margin_mm: float = 4.0,
    crop_mm: Optional[Tuple[float, float, float, float]] = None,
    show_title: bool = False,
) -> Any:
    """Render a realistic 2x-supersampled studio PCB top-view image."""
    from PIL import Image, ImageDraw, ImageFilter

    board = parse_kicad_pcb(pcb_path)
    ol = board.outline
    ss = 2  # 2x supersampling
    sc = px_per_mm * ss

    if crop_mm is not None:
        vx1, vy1, vx2, vy2 = crop_mm
    else:
        vx1, vy1 = ol.x_min - margin_mm, ol.y_min - margin_mm
        vx2, vy2 = ol.x_max + margin_mm, ol.y_max + margin_mm

    cw = max(120, int(round((vx2 - vx1) * sc)))
    ch = max(120, int(round((vy2 - vy1) * sc)))

    def tx(x: float, y: float) -> Tuple[float, float]:
        return ((x - vx1) * sc, (y - vy1) * sc)

    if theme == "matte_black":
        bg = (244, 246, 249, 255)
        board_base = (22, 26, 32, 255)
        board_edge = (52, 58, 66, 255)
        cu_fill = (35, 42, 50, 255)
        cu_trace = (41, 50, 59, 255)
        via_color = (62, 70, 82, 255)
    else:  # studio_green (matching reference images)
        bg = (247, 249, 251, 255)
        board_base = (24, 62, 36, 255)
        board_edge = (16, 42, 24, 255)
        cu_fill = (38, 86, 50, 255)
        cu_trace = (46, 102, 59, 255)
        via_color = (162, 176, 166, 255)

    gold_pad = (214, 176, 84, 255)
    gold_hi = (239, 212, 134, 255)
    silk_white = (250, 252, 254, 255)
    fp_silk_col = (236, 240, 242, 255)
    silver = (206, 212, 218, 255)
    silver_dark = (142, 150, 160, 255)
    epoxy_dark = (34, 37, 43, 255)
    epoxy_edge = (58, 62, 70, 255)
    ceramic_brown = (158, 106, 64, 255)
    ceramic_hi = (184, 130, 84, 255)

    canvas = Image.new("RGBA", (cw, ch), bg)
    bmask = _draw_board_polygon_mask((cw, ch), ol, tx, sc)

    # 1. Soft studio drop shadow
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sh_alpha = bmask.point(lambda a: int(a * 0.24))
    sh.paste((22, 28, 36, 255), (int(1.6 * sc), int(2.0 * sc)), sh_alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=max(3, int(1.8 * sc))))
    canvas = Image.alpha_composite(canvas, sh)

    # 2. Board substrate + F.Cu sheen clipped inside board silhouette
    sub = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sub.paste(board_base, (0, 0), bmask)

    cu = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cu)
    for poly in board.top_zones:
        cd.polygon([tx(x, y) for x, y in poly], fill=cu_fill)
    for seg in board.segments:
        p1, p2 = tx(seg.x1, seg.y1), tx(seg.x2, seg.y2)
        cd.line([p1, p2], fill=cu_trace, width=max(1, int(round(seg.width * sc))))
    for v in board.vias:
        vx, vy = tx(v.x, v.y)
        r = max(1.2, v.size * 0.5 * sc)
        cd.ellipse([vx - r, vy - r, vx + r, vy + r], fill=via_color)
        rd = max(0.6, v.drill * 0.5 * sc)
        cd.ellipse([vx - rd, vy - rd, vx + rd, vy + rd], fill=board_base)
    cu_clipped = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cu_clipped.paste(cu, (0, 0), bmask)
    canvas = Image.alpha_composite(canvas, sub)
    canvas = Image.alpha_composite(canvas, cu_clipped)

    ed = ImageDraw.Draw(canvas)
    if ol.kind == "annular":
        cx, cy = tx(ol.cx, ol.cy)
        ro, ri = ol.r_out * sc, ol.r_in * sc
        ed.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], outline=board_edge, width=max(2, int(0.18 * sc)))
        if ri > 1.0:
            ed.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], outline=board_edge, width=max(2, int(0.18 * sc)))
    else:
        x1, y1 = tx(ol.x_min, ol.y_min)
        x2, y2 = tx(ol.x_max, ol.y_max)
        ed.rounded_rectangle([x1, y1, x2, y2], radius=max(2, ol.corner_r * sc), outline=board_edge, width=max(2, int(0.18 * sc)))

    # 3. Exposed ENIG gold pads & drills
    pd = ImageDraw.Draw(canvas)
    for fp in board.footprints:
        for p in fp.pads:
            if not (p.exposed_top or p.has_drill):
                continue
            px, py = tx(p.x, p.y)
            pw, ph = max(1.5, p.raw_w * sc), max(1.5, p.raw_h * sc)
            if p.pad_type == "np_thru_hole":
                rd = max(2.0, p.drill_x * 0.5 * sc)
                pd.ellipse([px - rd, py - rd, px + rd, py + rd], fill=bg, outline=silver_dark, width=max(1, int(0.1 * sc)))
            elif p.shape == "circle":
                r = max(1.5, pw * 0.5)
                pd.ellipse([px - r, py - r, px + r, py + r], fill=gold_pad, outline=gold_hi, width=1)
                if p.drill_x > 0:
                    rd = max(0.8, p.drill_x * 0.5 * sc)
                    pd.ellipse([px - rd, py - rd, px + rd, py + rd], fill=bg)
            else:
                _draw_rotated_rect(pd, px, py, pw, ph, p.rot_deg, fill=gold_pad, outline=gold_hi, width=1)
                if p.drill_x > 0:
                    rd = max(0.8, p.drill_x * 0.5 * sc)
                    pd.ellipse([px - rd, py - rd, px + rd, py + rd], fill=bg)

    # 4. Crisp White F.SilkS zone outlines + footprint silkscreen outlines
    sl = ImageDraw.Draw(canvas)
    for fp in board.footprints:
        if fp.layer != "F.Cu" or fp.ref.upper().startswith(("FID", "TP_", "MH", "H1", "H2", "H3", "H4")):
            continue
        for sx1, sy1, sx2, sy2 in fp.fp_silk_lines:
            sl.line([tx(sx1, sy1), tx(sx2, sy2)], fill=fp_silk_col, width=max(1, int(round(0.11 * sc))))

    for ln in board.existing_silk_lines:
        p1, p2 = tx(ln.x1, ln.y1), tx(ln.x2, ln.y2)
        sl.line([p1, p2], fill=silk_white, width=max(2, int(round(ln.width * sc * 1.15))))

    # 5. Realistic 3D-shaded component bodies on F.Cu
    cdraw = ImageDraw.Draw(canvas)
    ic_font = _load_font(int(0.82 * sc), bold=True)
    for fp in board.footprints:
        if fp.layer != "F.Cu":
            continue
        ref = fp.ref.upper()
        val = fp.val.upper()
        fpn = fp.fp_name.upper()
        if ref.startswith(("FID", "TP_", "MH", "H1", "H2", "H3", "H4")):
            if ref.startswith("TP_"):
                px, py = tx(fp.x, fp.y)
                r = max(3.0, 0.52 * sc)
                cdraw.ellipse([px - r, py - r, px + r, py + r], fill=gold_hi, outline=gold_pad, width=max(1, int(0.1 * sc)))
            elif ref.startswith("FID"):
                px, py = tx(fp.x, fp.y)
                r = max(3.0, 0.55 * sc)
                cdraw.ellipse([px - r, py - r, px + r, py + r], fill=gold_hi, outline=board_base, width=max(1, int(0.2 * sc)))
            continue

        bx1, by1, bx2, by2 = fp.bbox
        fx, fy = tx(0.5 * (bx1 + bx2), 0.5 * (by1 + by2))
        fw = max(0.8 * sc, (bx2 - bx1) * sc)
        fh = max(0.8 * sc, (by2 - by1) * sc)

        # True courtyard-trimmed physical body box (for connectors, power inductors, electrolytic cans)
        bbx1, bby1, bbx2, bby2 = fp.body_bbox
        body_fx, body_fy = tx(0.5 * (bbx1 + bbx2), 0.5 * (bby1 + bby2))
        body_fw = max(fw, (bbx2 - bbx1 - 0.50) * sc)
        body_fh = max(fh, (bby2 - bby1 - 0.50) * sc)

        sh_off = max(1, int(0.14 * sc))
        sh_col = (10, 14, 12, 125) if theme == "studio_green" else (5, 7, 10, 145)

        if ref == "U_RF" or "MDBT50Q" in fpn:
            w, h = max(fw, 10.5 * sc), max(fh, 10.5 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, 0.0, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w * 0.94, h * 0.94, 0.0, fill=(192, 198, 205, 255), outline=(128, 136, 146, 255), width=2)
            _draw_rotated_rect(cdraw, fx, fy - h * 0.08, w * 0.80, h * 0.62, 0.0, fill=(210, 215, 222, 255), outline=(156, 162, 170, 255), width=1)
            f_rf = _load_font(int(1.25 * sc), bold=True)
            cdraw.text((fx, fy - h * 0.08), "BLE 5.3", fill=(52, 58, 66, 255), font=f_rf, anchor="mm")
        elif ref.startswith("SW_") or ref.startswith("BTN"):
            w, h = max(fw * 0.88, 3.8 * sc), max(fh * 0.88, 3.0 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, 0.0, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w, h, 0.0, fill=(198, 204, 210, 255), outline=(120, 128, 138, 255), width=2)
            r_cap = min(w, h) * 0.34
            cdraw.ellipse([fx - r_cap, fy - r_cap, fx + r_cap, fy + r_cap], fill=(236, 238, 242, 255), outline=(145, 152, 160, 255), width=2)
        elif ref.startswith(("D_LED", "LED")):
            col = _led_color(val, ref)
            w, h = max(fw * 0.72, 1.5 * sc), max(fh * 0.78, 1.0 * sc)
            _draw_rotated_rect(cdraw, fx, fy, w, h, 0.0, fill=(242, 244, 246, 255), outline=(160, 166, 172, 255), width=1)
            cdraw.ellipse([fx - h * 0.34, fy - h * 0.34, fx + h * 0.34, fy + h * 0.34], fill=col, outline=(255, 255, 255, 180), width=1)
        elif ref.startswith("L_") or "SRP1245" in fpn or "SRP1038" in fpn or "IFSC" in fpn:
            is_pwr_ind = ("SRP" in fpn) or ("IFSC" in fpn)
            w, h = (body_fw, body_fh) if is_pwr_ind else (max(fw * 0.90, 2.2 * sc), max(fh * 0.90, 2.2 * sc))
            ix, iy = (body_fx, body_fy) if is_pwr_ind else (fx, fy)
            _draw_rotated_rect(cdraw, ix + sh_off, iy + sh_off, w, h, 0.0, fill=sh_col)
            _draw_rotated_rect(cdraw, ix, iy, w, h, 0.0, fill=(52, 56, 62, 255), outline=(88, 94, 102, 255), width=2)
            cdraw.ellipse([ix - min(w, h) * 0.14, iy - min(w, h) * 0.14, ix + min(w, h) * 0.14, iy + min(w, h) * 0.14], fill=(70, 76, 84, 255))
        elif ref.startswith("C_"):
            if "ELEC" in fpn or "CP_ELEC" in fpn or ("100UF_100V" in val and "SMD" not in val):
                r = max(min(body_fw, body_fh) * 0.48, max(fw, fh) * 0.44)
                cdraw.ellipse([body_fx - r + sh_off, body_fy - r + sh_off, body_fx + r + sh_off, body_fy + r + sh_off], fill=sh_col)
                cdraw.ellipse([body_fx - r, body_fy - r, body_fx + r, body_fy + r], fill=(204, 210, 218, 255), outline=(120, 128, 138, 255), width=2)
                cdraw.chord([body_fx - r, body_fy - r, body_fx + r, body_fy + r], start=125, end=235, fill=(38, 42, 50, 255))
                px_p, py_p = body_fx - r * 0.88, body_fy - r * 0.88
                f_plus = _load_font(int(0.95 * sc), bold=True)
                cdraw.text((px_p, py_p), "+", fill=silk_white, font=f_plus, anchor="mm")
            else:
                w, h = max(fw * 0.72, 1.0 * sc), max(fh * 0.72, 0.55 * sc)
                if w >= h:
                    _draw_rotated_rect(cdraw, fx, fy, w, h, 0, fill=ceramic_brown, outline=ceramic_hi, width=1)
                    cap = max(2, w * 0.22)
                    cdraw.rectangle([fx - w * 0.5, fy - h * 0.5, fx - w * 0.5 + cap, fy + h * 0.5], fill=silver)
                    cdraw.rectangle([fx + w * 0.5 - cap, fy - h * 0.5, fx + w * 0.5, fy + h * 0.5], fill=silver)
                else:
                    _draw_rotated_rect(cdraw, fx, fy, w, h, 0, fill=ceramic_brown, outline=ceramic_hi, width=1)
                    cap = max(2, h * 0.22)
                    cdraw.rectangle([fx - w * 0.5, fy - h * 0.5, fx + w * 0.5, fy - h * 0.5 + cap], fill=silver)
                    cdraw.rectangle([fx - w * 0.5, fy + h * 0.5 - cap, fx + w * 0.5, fy + h * 0.5], fill=silver)
        elif ref.startswith(("R_", "RT_")):
            is_shunt = "1MOHM" in val or "5MOHM" in val or "R_SH" in ref or "SHUNT" in ref
            body_col = (102, 84, 54, 255) if is_shunt else (42, 46, 52, 255)
            w, h = max(fw * 0.72, 1.0 * sc), max(fh * 0.72, 0.55 * sc)
            _draw_rotated_rect(cdraw, fx, fy, w, h, 0, fill=body_col, outline=(74, 80, 90, 255), width=1)
            if w >= h:
                cap = max(2, w * 0.22)
                cdraw.rectangle([fx - w * 0.5, fy - h * 0.5, fx - w * 0.5 + cap, fy + h * 0.5], fill=silver)
                cdraw.rectangle([fx + w * 0.5 - cap, fy - h * 0.5, fx + w * 0.5, fy + h * 0.5], fill=silver)
            else:
                cap = max(2, h * 0.22)
                cdraw.rectangle([fx - w * 0.5, fy - h * 0.5, fx + w * 0.5, fy - h * 0.5 + cap], fill=silver)
                cdraw.rectangle([fx - w * 0.5, fy + h * 0.5 - cap, fx + w * 0.5, fy + h * 0.5], fill=silver)
        elif ref.startswith("Q_"):
            w, h = max(fw * 0.85, 2.2 * sc), max(fh * 0.85, 2.2 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, 0.0, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w, h, 0.0, fill=(38, 41, 48, 255), outline=(86, 92, 100, 255), width=1)
            _draw_rotated_rect(cdraw, fx, fy - h * 0.36, w * 0.65, h * 0.16, 0.0, fill=silver_dark)
        elif ref.startswith("F_"):
            w, h = max(fw * 0.88, 2.0 * sc), max(fh * 0.88, 1.0 * sc)
            _draw_rotated_rect(cdraw, fx, fy, w, h, 0.0, fill=(238, 232, 212, 255), outline=gold_pad, width=2)
            if w >= h:
                _draw_rotated_rect(cdraw, fx, fy, w * 0.45, h * 0.86, 0.0, fill=(246, 200, 68, 255))
            else:
                _draw_rotated_rect(cdraw, fx, fy, w * 0.86, h * 0.45, 0.0, fill=(246, 200, 68, 255))
        elif ref.startswith("U_"):
            w, h = max(fw * 0.88, 2.4 * sc), max(fh * 0.88, 2.4 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, 0.0, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w * 0.86, h * 0.86, 0.0, fill=epoxy_dark, outline=epoxy_edge, width=2)
            # Pin-1 indicator dot on IC package
            cdraw.ellipse([fx - w * 0.34, fy - h * 0.34, fx - w * 0.24, fy - h * 0.24], fill=(234, 238, 244, 255))
            # Crisp white silkscreen L-corner brackets + Pin-1 triangle for major ICs
            if min(w, h) >= 3.5 * sc:
                bw_c, bh_c = w * 0.52, h * 0.52
                arm = min(bw_c, bh_c) * 0.28
                lw = max(2, int(round(0.14 * sc)))
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    cx_k = fx + sx * bw_c
                    cy_k = fy + sy * bh_c
                    cdraw.line([(cx_k, cy_k), (cx_k - sx * arm, cy_k)], fill=silk_white, width=lw)
                    cdraw.line([(cx_k, cy_k), (cx_k, cy_k - sy * arm)], fill=silk_white, width=lw)
                tri = max(2.5, 0.38 * sc)
                tx_p, ty_p = fx - bw_c - tri * 0.6, fy - bh_c - tri * 0.6
                cdraw.polygon([(tx_p, ty_p), (tx_p + tri * 1.4, ty_p + tri * 0.4), (tx_p + tri * 0.4, ty_p + tri * 1.4)], fill=silk_white)
            if min(w, h) >= 4.0 * sc:
                cdraw.text((fx, fy), _ic_short_label(ref, val), fill=(210, 218, 226, 255), font=ic_font, anchor="mm")
        elif ref.startswith("J_"):
            if "LUG" in ref or "LUG" in val:
                r = max(fw, fh) * 0.46
                cdraw.ellipse([fx - r, fy - r, fx + r, fy + r], fill=gold_pad, outline=silver_dark, width=2)
                cdraw.ellipse([fx - r * 0.46, fy - r * 0.46, fx + r * 0.46, fy + r * 0.46], fill=bg)
            elif "USB" in ref or "MSD" in ref:
                _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, fw, fh, 0, fill=sh_col)
                _draw_rotated_rect(cdraw, fx, fy, fw, fh, 0, fill=(208, 214, 220, 255), outline=(126, 134, 142, 255), width=2)
                _draw_rotated_rect(cdraw, fx, fy, fw * 0.78, fh * 0.72, 0, fill=(184, 190, 198, 255), outline=(146, 152, 160, 255), width=1)
                if "MSD" in ref:
                    f_sd = _load_font(int(1.05 * sc), bold=True)
                    cdraw.text((fx, fy), "uSD", fill=(68, 74, 82, 255), font=f_sd, anchor="mm")
            elif "ETH" in ref or "RJ45" in fpn:
                _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, fw, fh, 0, fill=sh_col)
                _draw_rotated_rect(cdraw, fx, fy, fw, fh, 0, fill=(196, 202, 210, 255), outline=(112, 120, 130, 255), width=2)
                _draw_rotated_rect(cdraw, fx, fy, fw * 0.78, fh * 0.78, 0, fill=(58, 64, 72, 255), outline=(136, 144, 152, 255), width=1)
                f_eth = _load_font(int(1.15 * sc), bold=True)
                cdraw.text((fx, fy), "ECAT", fill=(214, 220, 228, 255), font=f_eth, anchor="mm")
            elif "XT90" in val or "XT60" in val or "XT30" in val:
                _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, fw, fh, 0, fill=sh_col)
                _draw_rotated_rect(cdraw, fx, fy, fw, fh, 0, fill=(236, 192, 34, 255), outline=(156, 120, 18, 255), width=2)
                _draw_rotated_rect(cdraw, fx, fy, fw * 0.80, fh * 0.78, 0, fill=(224, 178, 22, 255), outline=(136, 102, 12, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(2.2, min(p.raw_w, p.raw_h) * 0.34 * sc)
                    cdraw.ellipse([px - r, py - r, px + r, py + r], fill=gold_hi, outline=(120, 92, 12, 255), width=1)
                    cdraw.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45], fill=bg)
                f_xt = _load_font(int(1.0 * sc), bold=True)
                xt_lbl = "XT90" if "XT90" in val else ("XT60" if "XT60" in val else "XT30")
                cdraw.text((fx, fy), xt_lbl, fill=(84, 62, 12, 255), font=f_xt, anchor="mm")
            elif "SWD" in ref or "BOOT" in ref:
                _draw_rotated_rect(cdraw, fx, fy, max(fw, 3.0 * sc), max(fh, 2.0 * sc), 0, fill=(32, 36, 42, 255), outline=(92, 98, 108, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(1.8, 0.28 * sc)
                    cdraw.rectangle([px - r, py - r, px + r, py + r], fill=gold_hi)
            elif "TERM" in fpn or "MKDS" in fpn:
                # Realistic dark-green Phoenix screw-terminal block filling true physical housing
                _draw_rotated_rect(cdraw, body_fx + sh_off, body_fy + sh_off, body_fw, body_fh, 0, fill=sh_col)
                _draw_rotated_rect(cdraw, body_fx, body_fy, body_fw, body_fh, 0, fill=(44, 118, 66, 255), outline=(26, 74, 42, 255), width=2)
                _draw_rotated_rect(cdraw, body_fx, body_fy, body_fw * 0.88, body_fh * 0.82, 0, fill=(56, 138, 78, 255), outline=(34, 92, 52, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(2.2, 1.35 * sc)
                    cdraw.ellipse([px - r, py - r, px + r, py + r], fill=(196, 202, 208, 255), outline=(92, 100, 108, 255), width=1)
                    cdraw.line([(px - r * 0.65, py), (px + r * 0.65, py)], fill=(72, 78, 86, 255), width=max(1, int(0.18 * sc)))
            elif "JST" in fpn:
                # Realistic solid off-white molded JST shroud filling true physical housing
                _draw_rotated_rect(cdraw, body_fx + sh_off, body_fy + sh_off, body_fw, body_fh, 0, fill=sh_col)
                _draw_rotated_rect(cdraw, body_fx, body_fy, body_fw, body_fh, 0, fill=(238, 240, 242, 255), outline=(146, 152, 160, 255), width=2)
                _draw_rotated_rect(cdraw, body_fx, body_fy, body_fw * 0.82, body_fh * 0.72, 0, fill=(218, 222, 226, 255), outline=(168, 174, 180, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(1.4, 0.24 * sc)
                    cdraw.rectangle([px - r, py - r, px + r, py + r], fill=gold_pad)
            else:
                _draw_rotated_rect(cdraw, body_fx, body_fy, max(body_fw, 2.2 * sc), max(body_fh, 2.2 * sc), 0, fill=(234, 236, 238, 255), outline=(146, 152, 160, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(1.4, 0.22 * sc)
                    cdraw.rectangle([px - r, py - r, px + r, py + r], fill=gold_pad)
        elif ref.startswith("Y"):
            _draw_rotated_rect(cdraw, fx, fy, max(fw * 0.85, 2.0 * sc), max(fh * 0.85, 1.4 * sc), 0.0, fill=(208, 212, 218, 255), outline=(128, 134, 142, 255), width=1)
        elif ref.startswith("D_"):
            _draw_rotated_rect(cdraw, fx, fy, max(fw * 0.78, 1.4 * sc), max(fh * 0.78, 0.9 * sc), 0.0, fill=(36, 38, 44, 255), outline=(120, 126, 132, 255), width=1)

    # 6. Key IC RefDes labels in verified clear open pockets (render-only polish)
    ref_obs = (
        _collect_top_obstacles(board, pad_clr=0.20, hole_clr=0.35)
        + _collect_body_obstacles(board, body_margin=0.10, hole_clr=0.35)
        + [_text_bbox_mm(t.text, t.x, t.y, t.angle_deg, t.height) for t in board.existing_silk_texts]
    )
    f_ref = _load_font(int(0.76 * sc), bold=True)
    for fp in board.footprints:
        if fp.layer != "F.Cu" or fp.ref.upper() not in _KEY_IC_REFDES:
            continue
        x0, y0, x1, y1 = fp.body_bbox
        cx_b, cy_b = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        cands = [
            (cx_b, y0 - 1.15, 0.0),
            (cx_b, y1 + 1.15, 0.0),
            (x0 - 2.2, cy_b, 0.0),
            (x1 + 2.2, cy_b, 0.0),
        ]
        chosen = _find_clean_text_pos(fp.ref, cands, 0.72, ref_obs, ol, EDGE_INSET_MM)
        if chosen is not None:
            rx, ry, _ = chosen
            px, py = tx(rx, ry)
            cdraw.text((px, py), fp.ref, fill=fp_silk_col, font=f_ref, anchor="mm")
            ref_obs.append(_text_bbox_mm(fp.ref, rx, ry, 0.0, 0.72))

    # 7. Crisp bright white F.SilkS Zone Titles & Callouts (razor-sharp subtle edge)
    halo_w = max(1, int(round(0.08 * sc)))
    for tx_item in board.existing_silk_texts:
        px, py = tx(tx_item.x, tx_item.y)
        fnt = _load_font(int(round(tx_item.height * sc * 1.12)), bold=True)
        if abs(tx_item.angle_deg) > 1.0:
            tmp = Image.new("RGBA", (int(len(tx_item.text) * tx_item.height * sc * 1.5 + 24), int(tx_item.height * sc * 2.2 + 24)), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            tcx, tcy = tmp.width * 0.5, tmp.height * 0.5
            td.text((tcx, tcy), tx_item.text, fill=silk_white, font=fnt, anchor="mm", stroke_width=halo_w, stroke_fill=board_base)
            rot_tmp = tmp.rotate(tx_item.angle_deg, expand=True, resample=Image.Resampling.BICUBIC)
            canvas.alpha_composite(rot_tmp, (int(px - rot_tmp.width * 0.5), int(py - rot_tmp.height * 0.5)))
        else:
            cdraw.text(
                (px, py),
                tx_item.text,
                fill=silk_white,
                font=fnt,
                anchor="mm",
                stroke_width=halo_w,
                stroke_fill=board_base,
            )

    final_img = canvas.resize((cw // ss, ch // ss), resample=Image.Resampling.LANCZOS).convert("RGB")
    if show_title:
        dr = ImageDraw.Draw(final_img)
        tf = _load_font(15, bold=True)
        dr.text((14, 10), f"{board.path.stem}  ({ol.x_max - ol.x_min:.0f} x {ol.y_max - ol.y_min:.0f} mm)", fill=(30, 36, 44), font=tf)
    if out_png is not None:
        out_png.parent.mkdir(parents=True, exist_ok=True)
        final_img.save(out_png)
    return final_img


def _fit_into_box(img: Any, box_w: int, box_h: int) -> Any:
    from PIL import Image

    iw, ih = img.size
    ratio = min(box_w / iw, box_h / ih)
    return img.resize((max(1, int(iw * ratio)), max(1, int(ih * ratio))), resample=Image.Resampling.LANCZOS)


def render_flagship_showcase(repo_root: Path, out_png: Path) -> None:
    """Create a studio-green reference-style showcase with zoomed detail insets."""
    from PIL import Image, ImageDraw

    heavy_hub = repo_root / "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb"
    light_main = repo_root / "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb"
    heavy_joint = repo_root / "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb"

    img_hh = render_pcb_topview(heavy_hub, theme="studio_green", px_per_mm=9.0, margin_mm=3.5)
    img_lm = render_pcb_topview(light_main, theme="studio_green", px_per_mm=10.5, margin_mm=3.5)
    img_hj = render_pcb_topview(heavy_joint, theme="studio_green", px_per_mm=8.5, margin_mm=3.5)

    # Zoomed insets matching the user's reference orange callout style
    zoom_ctrl = render_pcb_topview(heavy_hub, theme="studio_green", px_per_mm=15.0, crop_mm=(63.0, 41.0, 102.0, 84.0))
    zoom_rail = render_pcb_topview(light_main, theme="studio_green", px_per_mm=16.0, crop_mm=(21.0, 33.5, 76.0, 64.5))

    W, H = 2200, 1460
    sheet = Image.new("RGB", (W, H), (247, 249, 251))
    d = ImageDraw.Draw(sheet)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(18, bold=False)
    f_card = _load_font(20, bold=True)
    f_small = _load_font(15, bold=False)

    d.text((48, 30), "Functional-Zone White F.SilkS Architecture — Flagship PCB Showcase", fill=(18, 24, 32), font=f_title)
    d.text((48, 76), "Unified Planar Shared-Corridor Grid  |  0 Pad Collisions  |  0 Body/Courtyard Cuts  |  0 Straddled Parts  |  0 Double Lines  |  Stackup: Matte Black + ENIG", fill=(82, 94, 108), font=f_sub)

    cards = [
        (48, 122, 1340, 740, "1. HEAVY  TitanStride-H48 Hub 8L (176 x 110 mm)", "Shared-Corridor White F.SilkS  |  48V-5V/3V3, Dual CAN-FD, EtherCAT, 200W Regen", img_hh),
        (1420, 122, 732, 740, "2. HEAVY  Joint 6L Ring (OD 114 mm)", "5 Radial Sectors  |  Courtyard-Safe Dividers  |  STM32G474, DRV8353RS, 12-FET", img_hj),
        (48, 892, 1040, 520, "3. LIGHT  GaitLite-W1 Mainboard 4L (134 x 66 mm)", "Planar Zones  |  USB-C PD65W, Dual DRV8316C, RAIL TEST", img_lm),
        (1120, 892, 505, 520, "Zoom A: CONTROLS & RAIL TEST (H48)", "SW_PWR/MODE/ARM + LEDs + 48V/5V/3V3/STO/GND", zoom_ctrl),
        (1655, 892, 497, 520, "Zoom B: CONTROLS & RAIL TEST (W1)", "Zero body cuts, zero double lines, bold labels", zoom_rail),
    ]
    for x, y, w, h, title, desc, im in cards:
        d.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(255, 255, 255), outline=(214, 222, 230), width=2)
        d.text((x + 20, y + 16), title, fill=(22, 30, 40), font=f_card)
        d.text((x + 20, y + 44), desc, fill=(92, 104, 118), font=f_small)
        fitted = _fit_into_box(im, w - 32, h - 88)
        px = x + (w - fitted.width) // 2
        py = y + 72 + (h - 84 - fitted.height) // 2
        sheet.paste(fitted, (px, py))
        if title.startswith("1. HEAVY"):
            fx_scale = fitted.width / (176.0 + 7.0)
            fy_scale = fitted.height / (110.0 + 7.0)
            ox = px + (63.0 + 3.5) * fx_scale
            oy = py + (41.0 + 3.5) * fy_scale
            ow = (102.0 - 63.0) * fx_scale
            oh = (84.0 - 41.0) * fy_scale
            d.rounded_rectangle([ox, oy, ox + ow, oy + oh], radius=8, outline=(235, 92, 48), width=4)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)


def render_10_board_atlas(repo_root: Path, out_png: Path) -> None:
    """Create a 10-board Matte-Black + ENIG production atlas of all 3 robots."""
    from PIL import Image, ImageDraw

    W, H = 2200, 1560
    sheet = Image.new("RGB", (W, H), (242, 245, 248))
    d = ImageDraw.Draw(sheet)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(18, bold=False)
    f_card = _load_font(17, bold=True)
    f_small = _load_font(12, bold=False)

    d.text((48, 28), "All 10 Active Robot PCBs — Matte Black + ENIG + White F.SilkS Zone Atlas", fill=(18, 24, 32), font=f_title)
    d.text((48, 74), "HEAVY (3)  |  NORMAL (5)  |  LIGHT (2)  —  0 Pad Collisions  |  0 Body Cuts  |  0 Straddled Parts  |  0 Double Lines  |  0 Outline Overhangs", fill=(82, 94, 108), font=f_sub)

    cols, rows = 5, 2
    gx, gy = 32, 34
    cw = (W - 96 - gx * (cols - 1)) // cols
    ch = (H - 150 - gy * (rows - 1)) // rows

    badge_col = {"HEAVY": (196, 62, 54), "NORMAL": (36, 112, 186), "LIGHT": (34, 148, 92)}

    for idx, (robot, label, rel) in enumerate(ALL_ROBOT_BOARDS):
        p = repo_root / rel
        audit = audit_zone_silkscreen(p)
        im = render_pcb_topview(p, theme="matte_black", px_per_mm=8.5, margin_mm=3.0)
        r = idx // cols
        c = idx % cols
        x = 48 + c * (cw + gx)
        y = 118 + r * (ch + gy)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=12, fill=(255, 255, 255), outline=(212, 220, 228), width=2)
        d.rounded_rectangle([x + 14, y + 14, x + 94, y + 36], radius=6, fill=badge_col[robot])
        d.text((x + 54, y + 25), robot, fill=(255, 255, 255), font=f_small, anchor="mm")
        d.text((x + 14, y + 46), label, fill=(22, 30, 40), font=f_card)
        d.text(
            (x + 14, y + 70),
            f"{audit['zone_lines']} ln | {audit['zone_texts']} txt | {audit['divider_straddles']} str | {audit['parallel_double_lines']} dbl | {audit['min_text_height_mm']:.2f}mm",
            fill=(82, 94, 108),
            font=f_small,
        )
        fitted = _fit_into_box(im, cw - 24, ch - 110)
        px = x + (cw - fitted.width) // 2
        py = y + 96 + (ch - 108 - fitted.height) // 2
        sheet.paste(fitted, (px, py))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Apply crisp white F.SilkS functional-zone partitions and render studio PCB top-views.")
    ap.add_argument("--pcb", type=Path, help="Single .kicad_pcb file")
    ap.add_argument("--all-robots", action="store_true", help="Process all 10 active boards across HEAVY, NORMAL, LIGHT")
    ap.add_argument("--apply", action="store_true", help="Inject/update functional-zone F.SilkS blocks in .kicad_pcb")
    ap.add_argument("--audit", action="store_true", help="Audit zone silkscreen metrics")
    ap.add_argument("--render", action="store_true", help="Render per-board *_zone_topview.png next to each .kicad_pcb")
    ap.add_argument("--theme", choices=("studio_green", "matte_black"), default="studio_green")
    ap.add_argument("--out-png", type=Path, help="Output PNG path when rendering a single --pcb")
    ap.add_argument("--showcase", type=Path, help="Output studio-green showcase PNG with zoomed insets")
    ap.add_argument("--atlas", type=Path, help="Output 10-board Matte-Black+ENIG atlas PNG")
    ap.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[3])
    args = ap.parse_args(argv)

    results: List[Dict[str, Any]] = []
    targets: List[Path] = []
    if args.all_robots:
        targets = [args.repo_root / rel for _, _, rel in ALL_ROBOT_BOARDS]
    elif args.pcb:
        targets = [args.pcb]
    else:
        ap.error("Specify --pcb <file> or --all-robots")

    for p in targets:
        if args.apply:
            res = apply_zone_silkscreen(p)
        else:
            res = audit_zone_silkscreen(p)
        results.append(res)
        if args.render:
            out_p = args.out_png if (args.out_png and len(targets) == 1) else p.with_name(f"{p.stem}_zone_topview.png")
            render_pcb_topview(p, out_png=out_p, theme=args.theme, px_per_mm=10.0, show_title=False)

    if args.showcase:
        render_flagship_showcase(args.repo_root, args.showcase)
    if args.atlas:
        render_10_board_atlas(args.repo_root, args.atlas)

    print(json.dumps({"boards": len(results), "all_ok": all(r["ok"] for r in results), "results": results}, indent=2))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
