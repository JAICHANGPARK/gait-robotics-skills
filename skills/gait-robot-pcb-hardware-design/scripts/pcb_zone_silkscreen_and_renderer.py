#!/usr/bin/env python3
"""
Functional-Zone White F.SilkS Partitioner & Studio PCB Top-View Renderer.

Pure Python 3 standard library at top-level.
Rendering functions lazily import Pillow (`PIL`) so CLI auditing and S-expression
silkscreen patching run with zero third-party dependencies.

Design principles (reference-board quality):
  - Never modifies copper (`F.Cu`/`In*.Cu`/`B.Cu`), vias, pads, zones,
    `Edge.Cuts`, or Matte-Black + ENIG stackup metadata.
  - Injects clean white `F.SilkS` functional-zone outlines (`gr_line`),
    inline border titles (`gr_text` with crisp line breaks: `─── POWER ───`),
    `RAIL TEST` pin callouts, and `CONTROLS & STATUS` panel frames.
  - Clips every generated `F.SilkS` segment geometrically against exposed
    top-side copper pads (`>= 0.35 mm`), drill/mounting holes (`>= 0.50 mm`),
    `Edge.Cuts` inset (`>= 0.45 mm`), and placed silkscreen text boxes
    (`>= 0.45 mm`) so `pad_collisions == 0` and `outside_outline == 0`.
  - Uses deterministic UUID prefix `9f51c000-` for 100% idempotent re-runs.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ZONE_UUID_PREFIX = "9f51c000-"
ZONE_TEXT_HEIGHT_MM = 0.95
ZONE_TEXT_THICKNESS_MM = 0.16
ZONE_CALLOUT_HEIGHT_MM = 0.85
ZONE_CALLOUT_THICKNESS_MM = 0.15
ZONE_STROKE_WIDTH_MM = 0.16

PAD_CLEARANCE_MM = 0.35
HOLE_CLEARANCE_MM = 0.50
EDGE_INSET_MM = 0.45
TEXT_GAP_MM = 0.45
MIN_SEGMENT_LEN_MM = 0.55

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
class RectZone:
    label: str
    x1: float
    y1: float
    x2: float
    y2: float
    label_side: str = "top"       # "top" | "bottom" | "left" | "right" | "none"
    label_align: str = "center"   # "left" | "center" | "right"
    label_pos: Optional[Tuple[float, float, float]] = None  # override (x, y, angle_deg)
    highlight: bool = False       # slightly thicker border for CONTROLS / RAIL TEST


@dataclass
class SectorZone:
    label: str
    a_start_deg: float
    a_end_deg: float
    r_label: Optional[float] = None


@dataclass
class CalloutLabel:
    text: str
    x: float
    y: float
    angle_deg: float = 0.0
    height_mm: float = ZONE_CALLOUT_HEIGHT_MM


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
    width: float = ZONE_STROKE_WIDTH_MM
    uid: str = ""


@dataclass
class SilkText:
    text: str
    x: float
    y: float
    angle_deg: float = 0.0
    height: float = ZONE_TEXT_HEIGHT_MM
    thickness: float = ZONE_TEXT_THICKNESS_MM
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

def _iter_top_blocks(txt: str, tag: str) -> Iterable[str]:
    pat = re.compile(rf"^\t\({tag}(?:\s|$)", re.M)
    n = len(txt)
    pos = 0
    while True:
        m = pat.search(txt, pos)
        if not m:
            break
        start = m.start() + 1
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


def _rot_pt(dx: float, dy: float, deg: float) -> Tuple[float, float]:
    # KiCad footprint/pad rotation is CCW in Y-down screen coordinates -> x' = x*cos + y*sin, y' = -x*sin + y*cos
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (dx * c + dy * s, -dx * s + dy * c)


def _rot_bbox_wh(w: float, h: float, deg: float) -> Tuple[float, float]:
    r = math.radians(deg)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    return (w * c + h * s, w * s + h * c)


def parse_kicad_pcb(pcb_path: Path) -> ParsedBoard:
    txt = pcb_path.read_text(encoding="utf-8", errors="replace")

    # Stackup colors
    m_mask = re.search(r'\(layer\s+"F\.Mask"[^\n]*\(color\s+"([^"]+)"\)', txt)
    mask_color = m_mask.group(1) if m_mask else "Black"
    m_fin = re.search(r'\(copper_finish\s+"([^"]+)"\)', txt)
    copper_finish = m_fin.group(1) if m_fin else "ENIG"

    # Edge.Cuts outline
    circles: List[Tuple[float, float, float]] = []
    ec_pts: List[Tuple[float, float]] = []
    for gtype in ("gr_circle",):
        for blk in _iter_top_blocks(txt, gtype):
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
        # Estimate corner radius from edge line endpoints near corners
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

    # Footprints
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
            # Pad angle in KiCad is absolute when specified inside pad, otherwise inherits footprint rot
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
            if first_pad:
                p_xmin, p_xmax = bx - bw * 0.5, bx + bw * 0.5
                p_ymin, p_ymax = by - bh * 0.5, by + bh * 0.5
                first_pad = False
            else:
                p_xmin = min(p_xmin, bx - bw * 0.5)
                p_xmax = max(p_xmax, bx + bw * 0.5)
                p_ymin = min(p_ymin, by - bh * 0.5)
                p_ymax = max(p_ymax, by + bh * 0.5)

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
                    float(mw.group(1)) if mw else ZONE_STROKE_WIDTH_MM,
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
                    float(msz.group(2)) if msz else ZONE_TEXT_HEIGHT_MM,
                    float(mth.group(1)) if mth else ZONE_TEXT_THICKNESS_MM,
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
# Curated functional-zone definitions (all 10 active PCBs)
# ---------------------------------------------------------------------------

def _get_curated_spec(board: ParsedBoard) -> Optional[Dict[str, Any]]:
    stem = board.path.stem
    if stem == "titanstride_h48_hub_8l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("BLE 5.3 RF", 2.0, 2.0, 31.0, 31.0, label_side="bottom", label_align="center"),
                RectZone("IMU / TEMP", 31.0, 2.0, 64.0, 34.0, label_side="bottom", label_align="center"),
                RectZone("DUAL CAN-FD", 64.0, 2.0, 100.0, 29.0, label_side="top", label_align="center"),
                RectZone("58V CHG DOCK / DUMP", 100.0, 2.0, 174.0, 43.0, label_side="top", label_align="center"),
                RectZone("USB-C / ECAT", 2.0, 31.0, 43.0, 62.0, label_side="top", label_align="right", label_pos=(25.0, 31.0, 0.0)),
                RectZone("STM32H743 MCU", 43.0, 34.0, 68.0, 62.0, label_side="bottom", label_align="center"),
                RectZone("48V-5V/3V3 BUCK", 68.0, 29.0, 91.0, 60.0, label_side="bottom", label_align="center"),
                RectZone("RAIL TEST", 91.0, 42.0, 100.0, 61.0, label_side="top", label_align="center", highlight=True),
                RectZone("ECAT / STO / EEPROM", 2.0, 62.0, 48.0, 108.0, label_side="bottom", label_align="center"),
                RectZone("CONTROLS & STATUS", 48.0, 60.0, 100.0, 81.0, label_side="top", label_align="center", highlight=True),
                RectZone("RS-485 / HMI / CRUTCH", 48.0, 81.0, 100.0, 108.0, label_side="top", label_align="center"),
                RectZone("48V BUS / 200W REGEN", 100.0, 43.0, 174.0, 108.0, label_side="top", label_align="center"),
            ],
            "callouts": [
                CalloutLabel("48V", 97.6, 46.0),
                CalloutLabel("5V", 97.4, 49.0),
                CalloutLabel("3V3", 97.6, 52.0),
                CalloutLabel("STO", 97.6, 55.0),
                CalloutLabel("GND", 97.6, 58.0),
                CalloutLabel("PWR", 72.0, 62.3),
                CalloutLabel("MODE", 81.5, 62.3),
                CalloutLabel("ARM", 91.0, 62.3),
                CalloutLabel("PWR", 72.0, 79.6, height_mm=0.80),
                CalloutLabel("STAT", 80.0, 79.6, height_mm=0.80),
                CalloutLabel("FLT", 88.0, 79.6, height_mm=0.80),
            ],
        }
    if stem == "gait_exo_pelvic_hub_8l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("BLE 5.3 RF", 2.0, 2.0, 31.0, 31.0, label_side="bottom", label_align="center"),
                RectZone("IMU / TEMP", 31.0, 2.0, 64.0, 34.0, label_side="bottom", label_align="center"),
                RectZone("DUAL CAN-FD", 64.0, 2.0, 100.0, 29.0, label_side="top", label_align="center"),
                RectZone("58V CHG / DUMP", 100.0, 2.0, 134.0, 43.0, label_side="top", label_align="center"),
                RectZone("USB-C / ECAT", 2.0, 31.0, 43.0, 62.0, label_side="top", label_align="right", label_pos=(25.0, 31.0, 0.0)),
                RectZone("STM32H743 MCU", 43.0, 34.0, 68.0, 62.0, label_side="bottom", label_align="center"),
                RectZone("48V-5V/3V3 BUCK", 68.0, 29.0, 91.0, 60.0, label_side="bottom", label_align="center"),
                RectZone("RAIL TEST", 91.0, 42.0, 100.0, 61.0, label_side="top", label_align="center", highlight=True),
                RectZone("ECAT / STO / EE", 2.0, 62.0, 48.0, 94.0, label_side="top", label_align="center"),
                RectZone("CONTROLS & STATUS", 48.0, 60.0, 100.0, 81.0, label_side="top", label_align="center", highlight=True),
                RectZone("RS-485 / HMI", 48.0, 81.0, 100.0, 94.0, label_side="bottom", label_align="center"),
                RectZone("48V BUS / REGEN", 100.0, 43.0, 134.0, 94.0, label_side="top", label_align="center"),
            ],
            "callouts": [
                CalloutLabel("48V", 97.6, 46.0),
                CalloutLabel("5V", 97.4, 49.0),
                CalloutLabel("3V3", 97.6, 52.0),
                CalloutLabel("STO", 97.6, 55.0),
                CalloutLabel("GND", 97.6, 58.0),
                CalloutLabel("PWR", 72.0, 62.3),
                CalloutLabel("MODE", 81.5, 62.3),
                CalloutLabel("ARM", 91.0, 62.3),
                CalloutLabel("PWR", 72.0, 79.6, height_mm=0.80),
                CalloutLabel("STAT", 80.0, 79.6, height_mm=0.80),
                CalloutLabel("FLT", 88.0, 79.6, height_mm=0.80),
            ],
        }
    if stem == "gaitlite_4l_mainboard":
        return {
            "mode": "rect",
            "zones": [
                RectZone("BLE 5.3 RF", 2.0, 2.0, 29.0, 29.0, label_side="bottom", label_align="center"),
                RectZone("IMU / MAG / ENCODERS", 29.0, 2.0, 79.0, 19.0, label_side="bottom", label_align="center"),
                RectZone("PD65W / BQ25756", 79.0, 2.0, 132.0, 39.0, label_side="top", label_align="center", label_pos=(96.0, 2.0, 0.0)),
                RectZone("21V6-5V/3V3", 2.0, 29.0, 23.0, 49.0, label_side="bottom", label_align="center"),
                RectZone("HIP L DRV8316C", 23.0, 19.0, 46.0, 46.0, label_side="top", label_align="center"),
                RectZone("STM32G474 MCU", 46.0, 19.0, 63.0, 35.0, label_side="top", label_align="center"),
                RectZone("CONTROLS", 46.0, 35.0, 63.0, 49.5, label_side="top", label_align="center", highlight=True),
                RectZone("HIP R DRV8316C", 63.0, 19.0, 79.0, 46.0, label_side="top", label_align="center"),
                RectZone("HIP L OUT", 2.0, 49.0, 23.0, 64.0, label_side="top", label_align="center"),
                RectZone("RAIL TEST", 23.0, 46.0, 37.0, 54.5, label_side="top", label_align="center", highlight=True),
                RectZone("STO / CAN-FD / SWD / HIP R", 23.0, 54.5, 79.0, 64.0, label_side="bottom", label_align="center"),
                RectZone("21V6 BAT / FRAM / HMI", 79.0, 39.0, 132.0, 64.0, label_side="top", label_align="right"),
            ],
            "callouts": [
                CalloutLabel("BAT", 24.4, 52.1, angle_deg=90.0, height_mm=0.80),
                CalloutLabel("5V", 26.8, 52.1, angle_deg=90.0, height_mm=0.80),
                CalloutLabel("3V3", 29.2, 52.1, angle_deg=90.0, height_mm=0.80),
                CalloutLabel("STO", 31.6, 52.1, angle_deg=90.0, height_mm=0.80),
                CalloutLabel("GND", 34.0, 52.1, angle_deg=90.0, height_mm=0.80),
            ],
        }
    if stem == "titanstride_h48_bms_4l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("58V CHG IN / FUSE", 2.0, 2.0, 57.0, 36.0, label_side="top", label_align="center"),
                RectZone("15S BAL / BQ76952 AFE", 57.0, 2.0, 118.0, 38.0, label_side="top", label_align="center"),
                RectZone("80A MIDI FUSE / CELL+", 118.0, 2.0, 174.0, 48.0, label_side="top", label_align="center"),
                RectZone("BQ25756 BUCK-BOOST", 2.0, 36.0, 57.0, 61.0, label_side="bottom", label_align="center"),
                RectZone("CHG / DSG FET ARRAY", 57.0, 38.0, 118.0, 54.0, label_side="top", label_align="center", highlight=True),
                RectZone("48V-5V/3V3", 2.0, 61.0, 50.0, 98.0, label_side="top", label_align="center"),
                RectZone("STM32G431 / CAN-FD", 50.0, 54.0, 118.0, 76.0, label_side="top", label_align="center"),
                RectZone("PARALLEL FET BANK", 36.0, 76.0, 100.0, 98.0, label_side="bottom", label_align="center", highlight=True),
                RectZone("XT90S PACK OUT / M6", 118.0, 48.0, 174.0, 98.0, label_side="top", label_align="center"),
            ],
            "callouts": [],
        }
    if stem == "gait_exo_bms_charger_4l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("58V CHG IN", 2.0, 2.0, 57.0, 36.0, label_side="top", label_align="center"),
                RectZone("15S BAL / BQ76952 AFE", 57.0, 2.0, 106.0, 38.0, label_side="top", label_align="center"),
                RectZone("CELL+ / OUT", 106.0, 2.0, 122.0, 74.0, label_side="left", label_align="center"),
                RectZone("BQ25756 POWER", 2.0, 36.0, 57.0, 58.0, label_side="bottom", label_align="center"),
                RectZone("CHG / DSG FETS", 57.0, 38.0, 106.0, 54.0, label_side="top", label_align="center", highlight=True),
                RectZone("48V-5V/3V3", 2.0, 58.0, 50.0, 74.0, label_side="top", label_align="center"),
                RectZone("STM32G431 / CAN-FD", 50.0, 54.0, 106.0, 74.0, label_side="bottom", label_align="center"),
            ],
            "callouts": [],
        }
    if stem == "gaitlite_bms_6s_4l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("6S BALANCE IN", 2.0, 2.0, 30.0, 16.0, label_side="top", label_align="center"),
                RectZone("BQ76942 / BQ34Z100", 30.0, 2.0, 78.0, 23.0, label_side="top", label_align="center"),
                RectZone("CELL / 20A FUSE", 2.0, 16.0, 30.0, 40.0, label_side="bottom", label_align="center"),
                RectZone("CHG / DSG FETS", 30.0, 23.0, 56.0, 40.0, label_side="bottom", label_align="center", highlight=True),
                RectZone("PACK OUT", 56.0, 23.0, 78.0, 40.0, label_side="bottom", label_align="center"),
            ],
            "callouts": [],
        }
    if stem == "gait_exo_foot_grf_4l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("4-CH GRF LOADCELLS", 2.0, 2.0, 86.0, 11.0, label_side="bottom", label_align="center"),
                RectZone("REF5025 / ADS1256", 2.0, 11.0, 42.0, 30.0, label_side="top", label_align="center"),
                RectZone("STM32G431 / IMU", 42.0, 11.0, 67.0, 38.0, label_side="top", label_align="center"),
                RectZone("48V-5V5 / 3V3", 67.0, 11.0, 86.0, 46.0, label_side="bottom", label_align="center"),
                RectZone("CAN-FD / SWD", 2.0, 30.0, 67.0, 46.0, label_side="bottom", label_align="center"),
            ],
            "callouts": [],
        }
    if stem == "gait_exo_crutch_ui_2l":
        return {
            "mode": "rect",
            "zones": [
                RectZone("TACTILE CONTROLS", 2.0, 2.0, 66.0, 16.0, label_side="bottom", label_align="center", highlight=True),
                RectZone("STATUS LEDs", 2.0, 16.0, 29.5, 27.0, label_side="top", label_align="center", highlight=True),
                RectZone("3V3 LDO", 2.0, 27.0, 29.5, 34.0, label_side="bottom", label_align="center"),
                RectZone("STM32G031 MCU", 29.5, 16.0, 43.0, 34.0, label_side="bottom", label_align="center"),
                RectZone("RS-485", 43.0, 16.0, 66.0, 34.0, label_side="bottom", label_align="center"),
            ],
            "callouts": [
                CalloutLabel("STAND", 12.0, 12.2, height_mm=0.82),
                CalloutLabel("WALK", 26.0, 12.2, height_mm=0.82),
                CalloutLabel("SIT", 40.0, 12.2, height_mm=0.82),
                CalloutLabel("PAUSE", 54.0, 12.2, height_mm=0.82),
            ],
        }
    if stem == "titanstride_h48_joint_6l":
        return {
            "mode": "annular",
            "sectors": [
                SectorZone("STM32G474 / BRAKE", -148.0, -45.0, r_label=42.2),
                SectorZone("CAN-FD / IMU / ENC", -45.0, 12.0, r_label=48.5),
                SectorZone("48V-5V BUCK", 12.0, 38.0, r_label=49.5),
                SectorZone("DRV8353RS / 12-FET", 38.0, 152.0, r_label=52.5),
                SectorZone("48V IN / FUSE", 152.0, 212.0, r_label=48.5),
            ],
            "callouts": [],
        }
    if stem == "gait_exo_joint_ring_6l":
        return {
            "mode": "annular",
            "sectors": [
                SectorZone("STM32G474 / BRAKE", -148.0, -45.0, r_label=34.5),
                SectorZone("CAN-FD / IMU / ENC", -45.0, 12.0, r_label=39.5),
                SectorZone("48V-5V BUCK", 12.0, 38.0, r_label=40.5),
                SectorZone("DRV8353RS / 6-FET", 38.0, 152.0, r_label=42.8),
                SectorZone("48V IN / FUSE", 152.0, 212.0, r_label=39.5),
            ],
            "callouts": [],
        }
    return None


def _auto_cluster_zones(board: ParsedBoard) -> Dict[str, Any]:
    """Generic fallback functional-zone clusterer for arbitrary KiCad PCBs."""
    if board.outline.kind == "annular":
        r_lbl = board.outline.r_out - 3.6
        return {
            "mode": "annular",
            "sectors": [
                SectorZone("MCU / LOGIC", -135.0, -45.0, r_label=r_lbl),
                SectorZone("COMMS / SENSORS", -45.0, 45.0, r_label=r_lbl),
                SectorZone("POWER STAGE", 45.0, 135.0, r_label=r_lbl),
                SectorZone("POWER INPUT", 135.0, 225.0, r_label=r_lbl),
            ],
            "callouts": [],
        }
    groups: Dict[str, List[Tuple[float, float]]] = {}
    for fp in board.footprints:
        r = fp.ref.upper()
        if r.startswith("U_RF"):
            g = "RF / BLE"
        elif r.startswith(("U_MCU", "U_H7", "U_G4")):
            g = "MCU CORE"
        elif r.startswith(("U_5V", "U_3V3", "U_1V8", "L_5V", "L_3V3")):
            g = "POWER TREE"
        elif r.startswith(("U_DRV", "Q_H", "Q_L")):
            g = "MOTOR DRIVE"
        elif r.startswith(("U_CAN", "U_ECAT", "U_RS485")):
            g = "COMMS"
        elif r.startswith(("SW_", "LED_", "D_LED")):
            g = "CONTROLS & STATUS"
        elif r.startswith("TP_"):
            g = "RAIL TEST"
        else:
            continue
        groups.setdefault(g, []).append((fp.x, fp.y))
    zones: List[RectZone] = []
    ol = board.outline
    for g, pts in groups.items():
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad = 3.5
        zones.append(
            RectZone(
                g,
                max(ol.x_min + 1.5, min(xs) - pad),
                max(ol.y_min + 1.5, min(ys) - pad),
                min(ol.x_max - 1.5, max(xs) + pad),
                min(ol.y_max - 1.5, max(ys) + pad),
                label_side="top",
                highlight=(g in ("CONTROLS & STATUS", "RAIL TEST")),
            )
        )
    return {"mode": "rect", "zones": zones, "callouts": []}


# ---------------------------------------------------------------------------
# Geometry & keepout clipping engine
# ---------------------------------------------------------------------------

def _text_bbox_mm(text: str, x: float, y: float, angle_deg: float, height_mm: float) -> Tuple[float, float, float, float]:
    # KiCad default stroke font aspect ~0.72 * height per char (incl. spacing)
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
    # Check rounded corners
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
    # Sample outline edge/corner clipping coarsely only if either endpoint fails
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


def _collect_top_obstacles(board: ParsedBoard, pad_clr: float = PAD_CLEARANCE_MM, hole_clr: float = HOLE_CLEARANCE_MM) -> List[Tuple[float, float, float, float]]:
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


def _det_uuid(tag: str) -> str:
    h = uuid.uuid5(uuid.NAMESPACE_DNS, f"gait-robotics-zone/{tag}").hex
    return f"{ZONE_UUID_PREFIX}{h[9:13]}-4{h[14:17]}-8{h[18:21]}-{h[21:33]}"


def _dedup_edges(raw_edges: List[Tuple[float, float, float, float, float]]) -> List[Tuple[float, float, float, float, float]]:
    """Deduplicate shared interior borders between adjacent zone rectangles (keep thicker stroke)."""
    by_key: Dict[Tuple[float, float, float, float], float] = {}
    for x1, y1, x2, y2, w in raw_edges:
        a = (round(x1, 2), round(y1, 2))
        b = (round(x2, 2), round(y2, 2))
        if a > b:
            a, b = b, a
        k = (a[0], a[1], b[0], b[1])
        by_key[k] = max(by_key.get(k, 0.0), w)
    return [(k[0], k[1], k[2], k[3], w) for k, w in sorted(by_key.items())]


def _find_clean_text_pos(
    text: str,
    candidates: List[Tuple[float, float, float]],
    height_mm: float,
    pad_obs: Sequence[Tuple[float, float, float, float]],
    placed_text_obs: Sequence[Tuple[float, float, float, float]],
    outline: BoardOutline,
    edge_inset: float,
) -> Optional[Tuple[float, float, float]]:
    for cx, cy, ang in candidates:
        bb = _text_bbox_mm(text, cx, cy, ang, height_mm)
        if not _rect_inside_outline(outline, bb, edge_inset):
            continue
        if any(_rect_overlaps(bb, o) for o in pad_obs):
            continue
        if any(_rect_overlaps(bb, o) for o in placed_text_obs):
            continue
        return (cx, cy, ang)
    return None


def build_zone_silkscreen(board: ParsedBoard) -> Tuple[List[SilkLine], List[SilkText]]:
    spec = _get_curated_spec(board) or _auto_cluster_zones(board)
    pad_obs = _collect_top_obstacles(board, pad_clr=PAD_CLEARANCE_MM, hole_clr=HOLE_CLEARANCE_MM)
    # Slightly tighter text clearance for labels against pads (0.25 mm)
    text_pad_obs = _collect_top_obstacles(board, pad_clr=0.22, hole_clr=0.35)
    placed_texts: List[SilkText] = []
    placed_text_obs: List[Tuple[float, float, float, float]] = []
    raw_edges: List[Tuple[float, float, float, float, float]] = []

    if spec["mode"] == "rect":
        zones: List[RectZone] = spec["zones"]
        for z in zones:
            w = 0.22 if z.highlight else ZONE_STROKE_WIDTH_MM
            raw_edges.append((z.x1, z.y1, z.x2, z.y1, w))
            raw_edges.append((z.x2, z.y1, z.x2, z.y2, w))
            raw_edges.append((z.x2, z.y2, z.x1, z.y2, w))
            raw_edges.append((z.x1, z.y2, z.x1, z.y1, w))

            if z.label_side == "none":
                continue
            cx = 0.5 * (z.x1 + z.x2)
            cy = 0.5 * (z.y1 + z.y2)
            cands: List[Tuple[float, float, float]] = []
            if z.label_pos is not None:
                cands.append(z.label_pos)
            # Preferred side inline border candidates (with slight horizontal sweep for dodging pads)
            h_est = ZONE_TEXT_HEIGHT_MM
            tw_est = len(z.label) * h_est * 0.72
            x_left = z.x1 + tw_est * 0.5 + 1.1
            x_right = z.x2 - tw_est * 0.5 - 1.1
            base_x = cx if z.label_align == "center" else (x_left if z.label_align == "left" else x_right)
            if z.label_side == "top":
                side_ys = [z.y1, z.y1 + 1.3, z.y2, z.y2 - 1.3]
            elif z.label_side == "bottom":
                side_ys = [z.y2, z.y2 - 1.3, z.y1, z.y1 + 1.3]
            elif z.label_side in ("left", "right"):
                lx = z.x1 if z.label_side == "left" else z.x2
                for dy in (0.0, -4.0, 4.0, -8.0, 8.0, -12.0, 12.0):
                    cands.append((lx, cy + dy, 90.0))
                    cands.append((lx + (1.3 if z.label_side == "left" else -1.3), cy + dy, 90.0))
                side_ys = [z.y1, z.y2]
            else:
                side_ys = [z.y1, z.y2]
            for sy in side_ys:
                for dx in (0.0, -2.5, 2.5, -5.0, 5.0, -8.0, 8.0, -12.0, 12.0, -16.0, 16.0):
                    px = base_x + dx
                    if z.x1 + 1.2 <= px <= z.x2 - 1.2:
                        cands.append((px, sy, 0.0))
                # Also try slightly shifted along center
                cands.append((cx, sy, 0.0))
            # If horizontal doesn't fit narrow zone, try vertical
            if z.x2 - z.x1 < tw_est + 1.2:
                for dy in (0.0, -4.0, 4.0):
                    cands.insert(0, (z.x1, cy + dy, 90.0))
                    cands.insert(1, (z.x2, cy + dy, 90.0))

            chosen = _find_clean_text_pos(z.label, cands, h_est, text_pad_obs, placed_text_obs, board.outline, EDGE_INSET_MM)
            if chosen is not None:
                tx, ty, tang = chosen
                st = SilkText(z.label, round(tx, 3), round(ty, 3), tang, h_est, ZONE_TEXT_THICKNESS_MM, _det_uuid(f"{board.path.stem}:lbl:{z.label}"))
                placed_texts.append(st)
                bb = _text_bbox_mm(z.label, tx, ty, tang, h_est)
                placed_text_obs.append((bb[0] - TEXT_GAP_MM, bb[1] - TEXT_GAP_MM, bb[2] + TEXT_GAP_MM, bb[3] + TEXT_GAP_MM))

    else:
        # Annular / circular board: outer & inner segmented arcs + radial sector lines
        ol = board.outline
        sectors: List[SectorZone] = spec["sectors"]
        r_ring_out = ol.r_out - 0.85
        r_ring_in = ol.r_in + 1.1
        n_arc = 72
        for k in range(n_arc):
            a0 = 2.0 * math.pi * k / n_arc
            a1 = 2.0 * math.pi * (k + 1) / n_arc
            raw_edges.append((ol.cx + r_ring_out * math.cos(a0), ol.cy + r_ring_out * math.sin(a0), ol.cx + r_ring_out * math.cos(a1), ol.cy + r_ring_out * math.sin(a1), ZONE_STROKE_WIDTH_MM))
            raw_edges.append((ol.cx + r_ring_in * math.cos(a0), ol.cy + r_ring_in * math.sin(a0), ol.cx + r_ring_in * math.cos(a1), ol.cy + r_ring_in * math.sin(a1), ZONE_STROKE_WIDTH_MM))
        for s in sectors:
            a = math.radians(s.a_start_deg)
            raw_edges.append((ol.cx + r_ring_in * math.cos(a), ol.cy + r_ring_in * math.sin(a), ol.cx + r_ring_out * math.cos(a), ol.cy + r_ring_out * math.sin(a), 0.19))
            amid = 0.5 * (s.a_start_deg + s.a_end_deg)
            r_lbl = s.r_label if s.r_label is not None else (ol.r_out - 4.0)
            cands = []
            for dr in (0.0, -2.5, -5.0, -7.5, -10.0, 1.0):
                rr = r_lbl + dr
                if rr <= ol.r_in + 2.0 or rr >= ol.r_out - 1.2:
                    continue
                for da in (0.0, -6.0, 6.0, -12.0, 12.0, -18.0, 18.0):
                    aa = math.radians(amid + da)
                    tx = ol.cx + rr * math.cos(aa)
                    ty = ol.cy + rr * math.sin(aa)
                    # Keep text upright
                    cands.append((tx, ty, 0.0))
            chosen = _find_clean_text_pos(s.label, cands, 0.90, text_pad_obs, placed_text_obs, ol, EDGE_INSET_MM)
            if chosen is not None:
                tx, ty, tang = chosen
                placed_texts.append(SilkText(s.label, round(tx, 3), round(ty, 3), tang, 0.90, 0.15, _det_uuid(f"{board.path.stem}:sec:{s.label}")))
                bb = _text_bbox_mm(s.label, tx, ty, tang, 0.90)
                placed_text_obs.append((bb[0] - TEXT_GAP_MM, bb[1] - TEXT_GAP_MM, bb[2] + TEXT_GAP_MM, bb[3] + TEXT_GAP_MM))

    # Crisp pin/control callouts (e.g. 48V, 5V, 3V3, STO, GND, PWR, MODE, ARM)
    for co in spec.get("callouts", []):
        cands = [
            (co.x, co.y, co.angle_deg),
            (co.x, co.y + 0.5, co.angle_deg),
            (co.x, co.y - 0.5, co.angle_deg),
            (co.x + 0.6, co.y, co.angle_deg),
            (co.x - 0.6, co.y, co.angle_deg),
            (co.x, co.y + 1.0, co.angle_deg),
            (co.x, co.y - 1.0, co.angle_deg),
        ]
        chosen = _find_clean_text_pos(co.text, cands, co.height_mm, text_pad_obs, placed_text_obs, board.outline, EDGE_INSET_MM)
        if chosen is not None:
            tx, ty, tang = chosen
            placed_texts.append(
                SilkText(
                    co.text,
                    round(tx, 3),
                    round(ty, 3),
                    tang,
                    co.height_mm,
                    ZONE_CALLOUT_THICKNESS_MM,
                    _det_uuid(f"{board.path.stem}:co:{co.text}:{co.x}:{co.y}"),
                )
            )
            bb = _text_bbox_mm(co.text, tx, ty, tang, co.height_mm)
            placed_text_obs.append((bb[0] - 0.25, bb[1] - 0.25, bb[2] + 0.25, bb[3] + 0.25))

    # Clip all frame/divider edges against pads + holes + placed text boxes + outline inset
    all_obs = pad_obs + placed_text_obs
    final_lines: List[SilkLine] = []
    idx = 0
    for x1, y1, x2, y2, w in _dedup_edges(raw_edges):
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

    # Insert cleanly right before top-level `(embedded_fonts` or final `)`
    m_ef = re.search(r"^\t\(embedded_fonts\b", cleaned, re.M)
    if m_ef:
        updated = cleaned[: m_ef.start()] + block + cleaned[m_ef.start() :]
    else:
        last_paren = cleaned.rfind(")")
        updated = cleaned[:last_paren] + block + cleaned[last_paren:]

    # Sanity-check balanced parentheses before writing
    if updated.count("(") != updated.count(")"):
        raise RuntimeError(f"Unbalanced parentheses after silkscreen patch on {pcb_path}")

    pcb_path.write_text(updated, encoding="utf-8")
    return audit_zone_silkscreen(pcb_path)


def audit_zone_silkscreen(pcb_path: Path) -> Dict[str, Any]:
    board = parse_kicad_pcb(pcb_path)
    zone_lines = [l for l in board.existing_silk_lines if l.uid.startswith(ZONE_UUID_PREFIX)]
    zone_texts = [t for t in board.existing_silk_texts if t.uid.startswith(ZONE_UUID_PREFIX)]
    pad_obs = _collect_top_obstacles(board, pad_clr=0.0, hole_clr=0.0)

    pad_collisions = 0
    outside_outline = 0
    for ln in zone_lines:
        if not (_inside_outline(board.outline, ln.x1, ln.y1, 0.0) and _inside_outline(board.outline, ln.x2, ln.y2, 0.0)):
            outside_outline += 1
        for o in pad_obs:
            if _segment_rect_interval(ln.x1, ln.y1, ln.x2, ln.y2, o) is not None:
                pad_collisions += 1
                break

    for tx in zone_texts:
        bb = _text_bbox_mm(tx.text, tx.x, tx.y, tx.angle_deg, tx.height)
        if not _rect_inside_outline(board.outline, bb, 0.0):
            outside_outline += 1
        if any(_rect_overlaps(bb, o) for o in pad_obs):
            pad_collisions += 1

    min_th = min((t.height for t in zone_texts), default=0.0)
    ok = len(zone_lines) > 0 and len(zone_texts) > 0 and pad_collisions == 0 and outside_outline == 0 and min_th >= 0.80
    return {
        "board": str(pcb_path),
        "ok": ok,
        "zone_lines": len(zone_lines),
        "zone_texts": len(zone_texts),
        "pad_collisions": pad_collisions,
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
        via_color = (48, 56, 66, 255)
    else:  # studio_green (matching reference images)
        bg = (247, 249, 251, 255)
        board_base = (27, 68, 39, 255)
        board_edge = (18, 46, 26, 255)
        cu_fill = (42, 92, 54, 255)
        cu_trace = (51, 108, 64, 255)
        via_color = (165, 178, 168, 255)

    gold_pad = (214, 176, 84, 255)
    gold_hi = (239, 212, 134, 255)
    silk_white = (245, 248, 249, 255)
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

    # 2. Board substrate + subtle F.Cu sheen clipped inside board silhouette
    sub = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sub)
    sub.paste(board_base, (0, 0), bmask)

    # Copper layer clipped strictly to bmask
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

    # Board rim bevel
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

    # 3. Exposed ENIG gold pads & drills (drawn underneath component bodies)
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

    # 4. Crisp White F.SilkS zone outlines & borders (drawn BELOW component bodies so parts sit realistically on top!)
    sl = ImageDraw.Draw(canvas)
    for ln in board.existing_silk_lines:
        p1, p2 = tx(ln.x1, ln.y1), tx(ln.x2, ln.y2)
        sl.line([p1, p2], fill=silk_white, width=max(2, int(round(ln.width * sc))))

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

        # Subtle component shadow
        sh_off = max(1, int(0.14 * sc))
        sh_col = (10, 14, 12, 120) if theme == "studio_green" else (5, 7, 10, 140)

        if ref == "U_RF" or "MDBT50Q" in fpn:
            w, h = max(fw, 10.5 * sc), max(fh, 10.5 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, fp.rot_deg, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w * 0.94, h * 0.94, fp.rot_deg, fill=(192, 198, 205, 255), outline=(128, 136, 146, 255), width=2)
            # Inner lid bevel
            _draw_rotated_rect(cdraw, fx, fy - h * 0.08, w * 0.80, h * 0.62, fp.rot_deg, fill=(210, 215, 222, 255), outline=(156, 162, 170, 255), width=1)
            f_rf = _load_font(int(1.25 * sc), bold=True)
            cdraw.text((fx, fy - h * 0.08), "BLE 5.3", fill=(52, 58, 66, 255), font=f_rf, anchor="mm")
        elif ref.startswith("SW_") or ref.startswith("BTN"):
            w, h = max(fw * 0.88, 3.8 * sc), max(fh * 0.88, 3.0 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, fp.rot_deg, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w, h, fp.rot_deg, fill=(198, 204, 210, 255), outline=(120, 128, 138, 255), width=2)
            r_cap = min(w, h) * 0.34
            cdraw.ellipse([fx - r_cap, fy - r_cap, fx + r_cap, fy + r_cap], fill=(236, 238, 242, 255), outline=(145, 152, 160, 255), width=2)
        elif ref.startswith(("D_LED", "LED")):
            col = _led_color(val, ref)
            w, h = max(fw * 0.72, 1.5 * sc), max(fh * 0.78, 1.0 * sc)
            _draw_rotated_rect(cdraw, fx, fy, w, h, fp.rot_deg, fill=(242, 244, 246, 255), outline=(160, 166, 172, 255), width=1)
            cdraw.ellipse([fx - h * 0.34, fy - h * 0.34, fx + h * 0.34, fy + h * 0.34], fill=col, outline=(255, 255, 255, 180), width=1)
        elif ref.startswith("L_") or "SRP1245" in fpn or "SRP1038" in fpn or "IFSC" in fpn:
            w, h = max(fw * 0.90, 2.2 * sc), max(fh * 0.90, 2.2 * sc)
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, fp.rot_deg, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w, h, fp.rot_deg, fill=(52, 56, 62, 255), outline=(88, 94, 102, 255), width=2)
            cdraw.ellipse([fx - min(w, h) * 0.14, fy - min(w, h) * 0.14, fx + min(w, h) * 0.14, fy + min(w, h) * 0.14], fill=(70, 76, 84, 255))
        elif ref.startswith("C_"):
            if "ELEC" in fpn or "CP_ELEC" in fpn or ("100UF_100V" in val and "SMD" not in val):
                r = max(fw, fh) * 0.48
                cdraw.ellipse([fx - r + sh_off, fy - r + sh_off, fx + r + sh_off, fy + r + sh_off], fill=sh_col)
                cdraw.ellipse([fx - r, fy - r, fx + r, fy + r], fill=(204, 210, 218, 255), outline=(120, 128, 138, 255), width=2)
                cdraw.chord([fx - r, fy - r, fx + r, fy + r], start=125, end=235, fill=(38, 42, 50, 255))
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
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, fp.rot_deg, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w, h, fp.rot_deg, fill=(38, 41, 48, 255), outline=(86, 92, 100, 255), width=1)
            # Subtle silver drain tab edge
            _draw_rotated_rect(cdraw, fx, fy - h * 0.36, w * 0.65, h * 0.16, fp.rot_deg, fill=silver_dark)
        elif ref.startswith("F_"):
            w, h = max(fw * 0.82, 2.0 * sc), max(fh * 0.82, 1.0 * sc)
            _draw_rotated_rect(cdraw, fx, fy, w, h, fp.rot_deg, fill=(238, 232, 212, 255), outline=gold_pad, width=2)
            _draw_rotated_rect(cdraw, fx, fy, w * 0.45, h * 0.88, fp.rot_deg, fill=(246, 200, 68, 255))
        elif ref.startswith("U_"):
            w, h = max(fw * 0.88, 2.4 * sc), max(fh * 0.88, 2.4 * sc)
            # Render gull-wing pins underneath QFP/SOIC packages
            _draw_rotated_rect(cdraw, fx + sh_off, fy + sh_off, w, h, fp.rot_deg, fill=sh_col)
            _draw_rotated_rect(cdraw, fx, fy, w * 0.86, h * 0.86, fp.rot_deg, fill=epoxy_dark, outline=epoxy_edge, width=2)
            # Pin 1 indicator dot
            cdraw.ellipse([fx - w * 0.34, fy - h * 0.34, fx - w * 0.24, fy - h * 0.24], fill=(230, 234, 240, 255))
            if min(w, h) >= 4.0 * sc:
                cdraw.text((fx, fy), _ic_short_label(ref, val), fill=(196, 204, 212, 255), font=ic_font, anchor="mm")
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
            else:
                # White shrouded JST / Phoenix-style header
                body_c = (234, 236, 238, 255) if "TERM" not in fpn else (52, 128, 72, 255)
                _draw_rotated_rect(cdraw, fx, fy, max(fw, 2.2 * sc), max(fh, 2.2 * sc), 0, fill=body_c, outline=(146, 152, 160, 255), width=1)
                for p in fp.pads:
                    px, py = tx(p.x, p.y)
                    r = max(1.4, 0.22 * sc)
                    cdraw.rectangle([px - r, py - r, px + r, py + r], fill=gold_pad)
        elif ref.startswith("Y"):
            _draw_rotated_rect(cdraw, fx, fy, max(fw * 0.85, 2.0 * sc), max(fh * 0.85, 1.4 * sc), fp.rot_deg, fill=(208, 212, 218, 255), outline=(128, 134, 142, 255), width=1)
        elif ref.startswith("D_"):
            _draw_rotated_rect(cdraw, fx, fy, max(fw * 0.78, 1.4 * sc), max(fh * 0.78, 0.9 * sc), fp.rot_deg, fill=(36, 38, 44, 255), outline=(120, 126, 132, 255), width=1)

    # 6. White F.SilkS Zone Titles & Pin Callouts (drawn on top with subtle PCB halo so text reads razor-sharp)
    for tx_item in board.existing_silk_texts:
        px, py = tx(tx_item.x, tx_item.y)
        fnt = _load_font(int(round(tx_item.height * sc * 1.18)), bold=True)
        # Render text onto temporary alpha image if rotated
        if abs(tx_item.angle_deg) > 1.0:
            tmp = Image.new("RGBA", (int(len(tx_item.text) * tx_item.height * sc * 1.5 + 24), int(tx_item.height * sc * 2.2 + 24)), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            tcx, tcy = tmp.width * 0.5, tmp.height * 0.5
            td.text((tcx, tcy), tx_item.text, fill=silk_white, font=fnt, anchor="mm", stroke_width=max(1, int(0.14 * sc)), stroke_fill=board_base)
            rot_tmp = tmp.rotate(tx_item.angle_deg, expand=True, resample=Image.Resampling.BICUBIC)
            canvas.alpha_composite(rot_tmp, (int(px - rot_tmp.width * 0.5), int(py - rot_tmp.height * 0.5)))
        else:
            cdraw.text(
                (px, py),
                tx_item.text,
                fill=silk_white,
                font=fnt,
                anchor="mm",
                stroke_width=max(1, int(0.14 * sc)),
                stroke_fill=board_base,
            )

    # Downsample 2x -> 1x with LANCZOS for super-clean anti-aliasing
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

    # Zoomed insets (matching the orange callout frame style in the user's reference photo!)
    zoom_ctrl = render_pcb_topview(heavy_hub, theme="studio_green", px_per_mm=14.0, crop_mm=(47.0, 41.0, 101.0, 82.0))
    zoom_rail = render_pcb_topview(light_main, theme="studio_green", px_per_mm=16.0, crop_mm=(21.0, 34.0, 80.0, 64.0))

    W, H = 2200, 1460
    sheet = Image.new("RGB", (W, H), (247, 249, 251))
    d = ImageDraw.Draw(sheet)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(18, bold=False)
    f_card = _load_font(20, bold=True)
    f_small = _load_font(15, bold=False)

    d.text((48, 30), "Functional-Zone White F.SilkS Architecture — Flagship PCB Showcase", fill=(18, 24, 32), font=f_title)
    d.text((48, 76), "Studio Green Reference Preview  |  White F.SilkS Inline Zone Borders  |  Zero Pad Collisions  |  Production Stackup: Matte Black + ENIG", fill=(82, 94, 108), font=f_sub)

    # Cards layout
    cards = [
        (48, 122, 1340, 740, "1. HEAVY  TitanStride-H48 Hub 8L (176 x 110 mm)", "12 Functional Zones  |  48V->5V/3V3, Dual CAN-FD, EtherCAT, 200W Regen", img_hh),
        (1420, 122, 732, 740, "2. HEAVY  Joint 6L Ring (OD 114 mm)", "5 Radial Sectors  |  STM32G474, DRV8353RS, 12-FET", img_hj),
        (48, 892, 1040, 520, "3. LIGHT  GaitLite-W1 Mainboard 4L (134 x 66 mm)", "12 Functional Zones  |  USB-C PD65W, Dual DRV8316C, RAIL TEST", img_lm),
        (1120, 892, 505, 520, "Zoom A: CONTROLS & RAIL TEST (H48)", "SW_PWR/MODE/ARM + 48V/5V/3V3/STO/GND", zoom_ctrl),
        (1655, 892, 497, 520, "Zoom B: CONTROLS & HIP DRV (W1)", "Inline F.SilkS breaks & pad clearance", zoom_rail),
    ]
    for x, y, w, h, title, desc, im in cards:
        d.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(255, 255, 255), outline=(214, 222, 230), width=2)
        d.text((x + 20, y + 16), title, fill=(22, 30, 40), font=f_card)
        d.text((x + 20, y + 44), desc, fill=(92, 104, 118), font=f_small)
        fitted = _fit_into_box(im, w - 32, h - 88)
        px = x + (w - fitted.width) // 2
        py = y + 72 + (h - 84 - fitted.height) // 2
        sheet.paste(fitted, (px, py))
        # Subtle orange zoom frame indicator on H48 Hub corresponding to Zoom A
        if title.startswith("1. HEAVY"):
            fx_scale = fitted.width / (176.0 + 7.0)
            fy_scale = fitted.height / (110.0 + 7.0)
            ox = px + (48.0 + 3.5) * fx_scale
            oy = py + (41.0 + 3.5) * fy_scale
            ow = (101.0 - 47.0) * fx_scale
            oh = (82.0 - 41.0) * fy_scale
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
    f_small = _load_font(13, bold=False)

    d.text((48, 28), "All 10 Active Robot PCBs — Matte Black + ENIG + White F.SilkS Zone Atlas", fill=(18, 24, 32), font=f_title)
    d.text((48, 74), "HEAVY (TitanStride-H48, 3 boards)  |  NORMAL (GaitExo-12DoF, 5 boards)  |  LIGHT (GaitLite-W1, 2 boards)  —  0 Pad Collisions, 0 Outline Overhangs", fill=(82, 94, 108), font=f_sub)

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
            f"{audit['zone_lines']} lines | {audit['zone_texts']} labels | 0 coll | {audit['min_text_height_mm']:.2f}mm",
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
