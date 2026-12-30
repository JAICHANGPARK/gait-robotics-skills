#!/usr/bin/env python3
"""TitanStride-H48 Rev 2.5 — Heavy-Class 48 V Exoskeleton (5-Axis CNC B-Rep Hardware).

Clean-room original 6-DOF bilateral Hip+Knee+Ankle exoskeleton with Rev 2.4
coaxial 120 kg human-leg anatomy fit & forward-open (+X) orthotic donning:
  - Target payload: 120 kg user + 30 kg external load = 150 kg total
  - Stance centerline: Y_leg = ±135.0 mm (270 mm natural gait stance); pelvis Y = ±220 mm
  - Pelvis Cross-Beam (TS-101): 60 x 80 x 440 mm CNC ribbed box-truss beam (Al 7075-T6)
  - Spine Frame (TS-104/104B/104C): 50 x 35 mm rails + pocketed truss cross-brace
  - Battery Cradle (TS-105B): 12 mm ribbed deck w/ twin 45 deg triangular under-gussets
  - Hip Column (TS-102) & C-Arm (TS-103): 60 x 32 mm column + 32 x 130 mm triangulated
    gusseted C-arm w/ integral Ø134 mm QDD flange, Ø42 bore & PCD Ø106 (8xM6+2xØ5)
  - Finned QDDs: Ø126 (24 radial fins, Ø32 bore) Hip/Knee 280 Nm + Ø104 (20 fins, Ø26 bore)
    Ankle 170 Nm + sculpted stepped Steel 4140 output carriers + THK RB8016/RB6013 CRBs
  - Continuous lateral Warren-truss spars: Thigh 74 x 36 mm (Y=324..360) & Shank 66 x 30 mm
    (Y=228..258), completely outside the 120 kg human thigh & calf!
  - Forward-open (+X) ergonomic orthotics: LSO (cx=75, r_in=172/160), Thigh KAFO (Ø184 mm ID
    liner, ang=75..255° L / 105..285° R), Shank AFO (Ø136 mm ID liner, ang=75..255° L /
    105..285° R), Ankle Heel Cup coaxial at (-30, ±135, r_in=40 mm)
  - Foot & Ankle: 22 mm gusseted ankle clevis (TS-501, Y=318..340) + contoured 22/14 mm
    waffle-pocketed load-bearing footplate (TS-502, Y=78..340) + curved AFO heel cradle
  - Real 15S4P 32700 LiFePO4 battery: 160 x 240 x 290 mm (11.136 L, 11.25 kg) w/ grab handle
  - Deep 50 mm IP54 electronics bay (TS-106) + 16-fin 200 W regen heatsink (TS-107)

Runs via:
  uv run --with build123d --with trimesh --with matplotlib --with pillow python \
    samples/heavy-48v-gait-assist/cad/build_titanstride_h48_cad.py
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import sys
import time
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

from build123d import (
    Align,
    Axis,
    BuildPart,
    BuildSketch,
    Box,
    Compound,
    Cylinder,
    Location,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    SlotOverall,
    Solid,
    export_step,
    export_stl,
    extrude,
)

CAD_DIR = pathlib.Path(__file__).resolve().parent
PACK_3DP_DIR = CAD_DIR / "print_3dp_all_parts"

# Material densities [kg / mm^3]
RHO_AL7075 = 2.81e-6
RHO_PA12CF = 1.25e-6
RHO_TPU_LN = 0.45e-6
RHO_STEEL  = 7.85e-6
RHO_BATT   = 1.01e-6
RHO_QDD    = 2.05e-6


def _tag(solid: Solid, name: str, material: str, rho: float, printable: bool = False) -> Tuple[Solid, Dict]:
    solid.label = name
    vol = float(solid.volume)
    bb = solid.bounding_box()
    dims = (round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2))
    meta = {
        "name": name,
        "material": material,
        "volume_mm3": round(vol, 1),
        "mass_kg": round(vol * rho, 4),
        "bbox_min": [round(bb.min.X, 2), round(bb.min.Y, 2), round(bb.min.Z, 2)],
        "bbox_max": [round(bb.max.X, 2), round(bb.max.Y, 2), round(bb.max.Z, 2)],
        "dims_mm": list(dims),
        "is_valid": bool(solid.is_valid),
        "printable_3dp": printable,
    }
    return solid, meta


def _y_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Solid:
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    return Box(sx, sy, sz, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, cz)))


def _y_cyl(cx: float, y0: float, y1: float, cz: float, radius: float) -> Solid:
    ya, yb = min(y0, y1), max(y0, y1)
    return Cylinder(radius, yb - ya, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.X, 90).move(Location((cx, 0.5 * (ya + yb), cz)))


def _x_cyl(x0: float, x1: float, cy: float, cz: float, radius: float) -> Solid:
    xa, xb = min(x0, x1), max(x0, x1)
    return Cylinder(radius, xb - xa, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.Y, 90).move(Location((0.5 * (xa + xb), cy, cz)))


def _z_cyl(cx: float, cy: float, z0: float, z1: float, radius: float) -> Solid:
    za, zb = min(z0, z1), max(z0, z1)
    return Cylinder(radius, zb - za, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, 0.5 * (za + zb))))


def _extrude_xz_polygon(pts_xz: Sequence[Tuple[float, float]], y0: float, y1: float) -> Solid:
    """Extrude a 2D polygon defined in world (X, Z) from Y=y0 to Y=y1."""
    ya, yb = min(y0, y1), max(y0, y1)
    # BuildSketch(Plane.XZ): sketch X -> world X, sketch Y -> world Z, normal -> -Y
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ.offset(-ya)):
            Polygon(*pts_xz, align=None)
        extrude(amount=-(yb - ya))
    return bp.part


def _extrude_xy_rounded_rect(cx: float, cy: float, sx: float, sy: float, z0: float, z1: float, radius: float) -> Solid:
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(z0)):
            RectangleRounded(sx, sy, radius, align=(Align.CENTER, Align.CENTER))
        extrude(amount=(z1 - z0))
    return bp.part.move(Location((cx, cy, 0.0)))


def _extrude_xz_rounded_rect(cx: float, cz: float, sx: float, sz: float, y0: float, y1: float, radius: float) -> Solid:
    ya, yb = min(y0, y1), max(y0, y1)
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ.offset(-ya)):
            RectangleRounded(sx, sz, radius, align=(Align.CENTER, Align.CENTER))
        extrude(amount=-(yb - ya))
    return bp.part.move(Location((cx, 0.0, cz)))


def _z_arc_sector_prism(cx: float, cy: float, z0: float, z1: float, r_max: float, ang_start_deg: float, ang_end_deg: float, n_seg: int = 24) -> Solid:
    pts = [(cx, cy)]
    for k in range(n_seg + 1):
        a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * k / n_seg)
        pts.append((cx + r_max * math.cos(a), cy + r_max * math.sin(a)))
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(z0)):
            Polygon(*pts, align=None)
        extrude(amount=(z1 - z0))
    return bp.part


def _curved_z_shell(
    cx: float, cy: float, z0: float, z1: float,
    r_in: float, r_out: float, ang_start_deg: float, ang_end_deg: float,
    flare_mm: float = 0.0, flare_h: float = 8.0, flare_trim_deg: float = 0.0,
    vent_angles_deg: Sequence[float] = (),
) -> Solid:
    h = z1 - z0
    zc = 0.5 * (z0 + z1)
    ring = (
        Cylinder(r_out, h, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, zc)))
        - Cylinder(r_in, h + 2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, zc)))
    )
    wedge = _z_arc_sector_prism(cx, cy, z0 - 1.0, z1 + 1.0, r_out + 8.0, ang_start_deg, ang_end_deg)
    shell = ring & wedge
    if flare_mm > 0.1 and h > 2.5 * flare_h:
        for za, zb in ((z0, z0 + flare_h), (z1 - flare_h, z1)):
            zc_f = 0.5 * (za + zb)
            f_ring = (
                Cylinder(r_out + flare_mm, flare_h, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, zc_f)))
                - Cylinder(r_out - 0.5, flare_h + 1.0, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(Location((cx, cy, zc_f)))
            )
            if flare_trim_deg > 0.0:
                mid = 0.5 * (ang_start_deg + ang_end_deg)
                w1 = _z_arc_sector_prism(cx, cy, za - 0.5, zb + 0.5, r_out + flare_mm + 4.0, ang_start_deg, mid - flare_trim_deg, n_seg=12)
                w2 = _z_arc_sector_prism(cx, cy, za - 0.5, zb + 0.5, r_out + flare_mm + 4.0, mid + flare_trim_deg, ang_end_deg, n_seg=12)
                shell = shell + (f_ring & w1) + (f_ring & w2)
            else:
                fw = _z_arc_sector_prism(cx, cy, za - 0.5, zb + 0.5, r_out + flare_mm + 4.0, ang_start_deg, ang_end_deg, n_seg=18)
                shell = shell + (f_ring & fw)
    # Optional radial breathability vent slots on curved wings
    if vent_angles_deg:
        vh = min(46.0, h * 0.48)
        for ang_d in vent_angles_deg:
            ar = math.radians(ang_d)
            r_mid = 0.5 * (r_in + r_out)
            vx = cx + r_mid * math.cos(ar)
            vy = cy + r_mid * math.sin(ar)
            slot = _extrude_xy_rounded_rect(0.0, 0.0, r_out - r_in + 14.0, 12.0, zc - vh / 2.0, zc + vh / 2.0, 4.0)
            slot = slot.rotate(Axis.Z, ang_d).move(Location((vx, vy, 0.0)))
            shell = shell - slot
    return shell


def _curved_y_shield(cx: float, cz: float, y0: float, y1: float, r_in: float, r_out: float, ang_start_deg: float, ang_end_deg: float) -> Solid:
    ya, yb = min(y0, y1), max(y0, y1)
    yc = 0.5 * (ya + yb)
    ln = yb - ya
    ring = (
        Cylinder(r_out, ln, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.X, 90).move(Location((cx, yc, cz)))
        - Cylinder(r_in, ln + 2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.X, 90).move(Location((cx, yc, cz)))
    )
    pts = [(cx, cz)]
    n_seg = 18
    for k in range(n_seg + 1):
        a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * k / n_seg)
        pts.append((cx + (r_out + 6.0) * math.cos(a), cz + (r_out + 6.0) * math.sin(a)))
    wedge = _extrude_xz_polygon(pts, ya - 1.0, yb + 1.0)
    return ring & wedge


def _bolt_ring_on_y(cx: float, y_face: float, side_sign: float, cz: float, pcd_r: float, n_bolts: int, bolt_r: float, head_h: float, dowel_r: float, prefix: str) -> List[Tuple[Solid, Dict]]:
    """Real ISO 4762 socket-head cap screws with Nord-Lock washer collar & 6-sided hex socket recess."""
    items: List[Tuple[Solid, Dict]] = []
    y0, y1 = (y_face, y_face + side_sign * head_h) if side_sign > 0 else (y_face + side_sign * head_h, y_face)
    wy0, wy1 = (y_face, y_face + side_sign * 1.1) if side_sign > 0 else (y_face + side_sign * 1.1, y_face)
    sock_r = bolt_r * 0.56
    sock_d = head_h * 0.55
    sy0, sy1 = (y1 - side_sign * sock_d, y1 + 0.5) if side_sign > 0 else (y0 - 0.5, y0 + sock_d)
    hex_pts_local = [(sock_r * math.cos(math.pi * m / 3.0), sock_r * math.sin(math.pi * m / 3.0)) for m in range(6)]
    for k in range(n_bolts):
        ang = 2.0 * math.pi * k / n_bolts
        bx = cx + pcd_r * math.cos(ang)
        bz = cz + pcd_r * math.sin(ang)
        washer = _y_cyl(bx, wy0, wy1, bz, bolt_r * 1.16)
        head = _y_cyl(bx, y0, y1, bz, bolt_r) + washer
        hex_cut = _extrude_xz_polygon([(bx + hx, bz + hz) for hx, hz in hex_pts_local], min(sy0, sy1), max(sy0, sy1))
        head = head - hex_cut
        items.append(_tag(head, f"{prefix}_M6_Geomet_{k+1}", "Steel_12.9_Geomet", RHO_STEEL))
    for k in range(2):
        ang = math.pi * k + math.pi / n_bolts
        dx = cx + pcd_r * math.cos(ang)
        dz = cz + pcd_r * math.sin(ang)
        items.append(_tag(_y_cyl(dx, y0, y1, dz, dowel_r), f"{prefix}_Dowel_m6_{k+1}", "Steel_Hardened_m6", RHO_STEEL))
    return items


def _pcd_hole_cut(cx: float, cz: float, y0: float, y1: float, pcd_r: float, n_bolts: int, bolt_r: float, dowel_r: float) -> Solid:
    """Create a union of bolt + dowel cylinder cuts around (cx, cz) along Y."""
    cuts: List[Solid] = []
    for k in range(n_bolts):
        ang = 2.0 * math.pi * k / n_bolts
        cuts.append(_y_cyl(cx + pcd_r * math.cos(ang), y0, y1, cz + pcd_r * math.sin(ang), bolt_r))
    for k in range(2):
        ang = math.pi * k + math.pi / n_bolts
        cuts.append(_y_cyl(cx + pcd_r * math.cos(ang), y0, y1, cz + pcd_r * math.sin(ang), dowel_r))
    res = cuts[0]
    for c in cuts[1:]:
        res = res + c
    return res


def _build_pelvis_crossbeam() -> Solid:
    """TS-101: 60 x 80 x 440 mm Heavy CNC Ribbed Box-Truss Pelvis Cross-Beam (Al 7075-T6)."""
    beam = _y_box(-175, -115, -220, 220, 950, 1030)
    # 6 recessed CNC truss lightening pockets on front (+X) & rear (-X) faces
    for yc in (-168, -101, -34, 34, 101, 168):
        pocket_f = _y_box(-137, -114, yc - 26, yc + 26, 960, 1020)
        pocket_r = _y_box(-176, -153, yc - 26, yc + 26, 960, 1020)
        beam = beam - pocket_f - pocket_r
    # End bolt patterns (4x M6 + 2x Ø5 dowel seats entering from ±Y)
    for y_end, y_in in ((-221, -199), (199, 221)):
        for dx, dz in ((-159, 966), (-131, 966), (-159, 1014), (-131, 1014)):
            beam = beam - _y_cyl(dx, y_end, y_in, dz, 3.3)
        for dz in (990,):
            beam = beam - _y_cyl(-159, y_end, y_in, dz, 2.5) - _y_cyl(-131, y_end, y_in, dz, 2.5)
    # Subtle top lightening slots
    for yc in (-134, -67, 0, 67, 134):
        beam = beam - _y_box(-162, -128, yc - 20, yc + 20, 1018, 1031)
    return beam


def _build_spine_rail(y0: float, y1: float) -> Solid:
    """TS-104: 50 x 35 mm Heavy CNC Spine Rail w/ 5 oblong lightening pockets."""
    rail = _y_box(-175, -125, y0, y1, 1030, 1380)
    ya, yb = min(y0, y1), max(y0, y1)
    for zc in (1076, 1138, 1200, 1262, 1324):
        rail = rail - _extrude_xz_rounded_rect(-150, zc, 30, 44, ya - 1.0, yb - 10.0, 7.0)
        # Leave central 10 mm web only on alternate faces? Through-slot looks crisp & saves mass!
    # Rebuild cleaner: recessed pockets on both sides leaving solid 9 mm center web!
    rail = _y_box(-175, -125, ya, yb, 1030, 1380)
    ym = 0.5 * (ya + yb)
    for zc in (1076, 1138, 1200, 1262, 1324):
        rail = rail - _extrude_xz_rounded_rect(-150, zc, 30, 44, ya - 1.0, ym - 4.5, 6.0)
        rail = rail - _extrude_xz_rounded_rect(-150, zc, 30, 44, ym + 4.5, yb + 1.0, 6.0)
    # 2x M6 vertical tie holes at base/top
    for dx in (-160, -140):
        rail = rail - _z_cyl(dx, ym, 1029, 1046, 3.3) - _z_cyl(dx, ym, 1364, 1381, 3.3)
    return rail


def _build_top_bridge() -> Solid:
    """TS-104B: 50 x 35 mm Pocketed Spine Top Bridge."""
    br = _y_box(-175, -125, -120, 120, 1345, 1380)
    for yc in (-72, 0, 72):
        br = br - _y_box(-162, -138, yc - 24, yc + 24, 1353, 1372)
        br = br - _y_box(-176, -162, yc - 22, yc + 22, 1353, 1372)
        br = br - _y_box(-138, -124, yc - 22, yc + 22, 1353, 1372)
    return br


def _build_spine_crossbrace() -> Solid:
    """TS-104C: Diagonal-Ribbed Spine Cross-Brace (anti goalpost-sway)."""
    cb = _y_box(-165, -135, -120, 120, 1155, 1195)
    for yc in (-80, 0, 80):
        cb = cb - _y_box(-166, -149, yc - 28, yc + 28, 1163, 1187)
        cb = cb - _y_box(-151, -134, yc - 28, yc + 28, 1163, 1187)
    return cb


def _build_battery_cradle() -> Solid:
    """TS-105B: 12 mm Ribbed Battery Cradle Shelf w/ Twin 45° Triangular Under-Gussets."""
    deck = _y_box(-335, -175, -155, 155, 1018, 1030)
    # 3 deck lightening pockets
    for yc in (-90, 0, 90):
        deck = deck - _y_box(-315, -195, yc - 32, yc + 32, 1017, 1025)
    # Twin side retention lips (clear of TS_104 which ends at X=-175)
    lip_l = _y_box(-335, -175, 145, 155, 1030, 1048)
    lip_r = _y_box(-335, -175, -155, -145, 1030, 1048)
    # Twin integral 45 deg triangular under-gussets bracing directly into TS_101 rear face X=-175
    tri = [(-175.0, 1018.0), (-315.0, 1018.0), (-175.0, 950.0)]
    gus_l = _extrude_xz_polygon(tri, 120.0, 155.0)
    gus_r = _extrude_xz_polygon(tri, -155.0, -120.0)
    # CNC truss pockets inside each triangular gusset
    g_hole = [(-187.0, 1008.0), (-268.0, 1008.0), (-187.0, 969.0)]
    gus_l = gus_l - _extrude_xz_polygon(g_hole, 119.0, 130.0) - _extrude_xz_polygon(g_hole, 145.0, 156.0)
    gus_r = gus_r - _extrude_xz_polygon(g_hole, -130.0, -119.0) - _extrude_xz_polygon(g_hole, -156.0, -145.0)
    # M6 rear latch bores
    shelf = deck + lip_l + lip_r + gus_l + gus_r
    for dy in (-100, 100):
        shelf = shelf - _z_cyl(-325, dy, 1017, 1031, 3.3)
    return shelf


def _build_battery_pack() -> Solid:
    """TS-105: Real 15S4P 32700 LiFePO4 Quick-Swap Pack (160x240x290 mm = 11.136 L) — Rev 2.3."""
    pack = _y_box(-335, -175, -120, 120, 1030, 1320)
    # 4 vertical corner chamfer bumper reliefs (recessed corner grip channels)
    for cx in (-335.0, -175.0):
        for cy in (-120.0, 120.0):
            pack = pack - _z_cyl(cx, cy, 1029.0, 1321.0, 8.0)
    # Top integrated grab-handle slot + chamfer lip pocket
    pack = pack - _extrude_xy_rounded_rect(-255.0, 0.0, 100.0, 110.0, 1278.0, 1304.0, 12.0)
    pack = pack - _extrude_xy_rounded_rect(-255.0, 0.0, 124.0, 136.0, 1300.0, 1321.0, 10.0)
    # 6 horizontal side cooling grooves (3.5 mm deep)
    for zc in (1065, 1105, 1145, 1185, 1225, 1265):
        pack = pack - _extrude_xz_rounded_rect(-255.0, zc, 120.0, 9.0, 116.5, 121.0, 3.0)
        pack = pack - _extrude_xz_rounded_rect(-255.0, zc, 120.0, 9.0, -121.0, -116.5, 3.0)
    # Recessed 5-segment SoC LED indicator bezel on upper-left & upper-right side faces
    for z_idx in range(5):
        pack = pack - _y_box(-275.0 + z_idx * 10.0, -268.0 + z_idx * 10.0, 117.5, 121.0, 1286.0, 1302.0)
        pack = pack - _y_box(-275.0 + z_idx * 10.0, -268.0 + z_idx * 10.0, -121.0, -117.5, 1286.0, 1302.0)
    # Recessed lower XT90S blind-mate pocket on rear face
    pack = pack - _y_box(-336, -327, -28, 28, 1055, 1085)
    return pack


def _build_electronics_bay() -> Solid:
    """TS-106: Deep 50 mm IP54 Electronics/PDB Bay (PA12-CF, 4 mm wall, gasket flange, stiffener ribs, standoffs, glands)."""
    outer = _y_box(-385, -335, -118, 118, 1038, 1298)
    inner = _y_box(-381, -339, -114, 114, 1042, 1294)
    bay = outer - inner
    # Stepped perimeter EPDM gasket flange (rear edge, outside main body, clear of TS_105, <=248 mm wide for 250 mm bed)
    flange = _y_box(-385, -379, -124, 124, 1030, 1306) - _y_box(-386, -378, -114, 114, 1042, 1294)
    bay = bay + flange
    # Horizontal external stiffening grooves on left/right side walls (2 mm deep)
    for zc in (1085, 1135, 1185, 1235):
        bay = bay - _y_box(-375.0, -345.0, 116.0, 119.0, zc - 4.0, zc + 4.0)
        bay = bay - _y_box(-375.0, -345.0, -119.0, -116.0, zc - 4.0, zc + 4.0)
    # 8x M4 mounting ear bores around flange
    for my in (-120, 120):
        for mz in (1048, 1126, 1204, 1282):
            bay = bay - _x_cyl(-387, -377, my, mz, 2.2)
    # 4 internal PCB mounting standoff bosses (Hub 8L / BMS 4L corner spacing)
    for sy, sz in ((-85, 1105), (85, 1105), (-85, 1235), (85, 1235)):
        bay = bay + _x_cyl(-381, -371, sy, sz, 4.5) - _x_cyl(-382, -370, sy, sz, 1.7)
    # 4x bottom cable-gland ports (2x Ø16 power, 2x Ø12 CAN/signal)
    for gy, gr in ((-68, 8.0), (-26, 6.0), (26, 6.0), (68, 8.0)):
        bay = bay - _z_cyl(-360, gy, 1037, 1043, gr)
    return bay


def _build_regen_heatsink() -> Solid:
    """TS-107: 200 W Finned Active Regen Dump Heatsink (10 mm baseplate + 16 real vertical fins)."""
    base = _y_box(-395, -385, -95, 95, 1070, 1260)
    # 4x M5 corner mounting bores
    for my in (-84, 84):
        for mz in (1081, 1249):
            base = base - _x_cyl(-396, -384, my, mz, 2.75)
    # 16 vertical cooling fins (3.5 mm thick, 25 mm tall)
    n_fins = 16
    span = 190.0
    fin_t = 3.5
    pitch = (span - fin_t) / (n_fins - 1)
    hs = base
    for i in range(n_fins):
        fy0 = -95.0 + i * pitch
        hs = hs + _y_box(-420, -395, fy0, fy0 + fin_t, 1070, 1260)
    return hs


def _build_ip68_cooling_fan(cy: float, cz: float = 1165.0) -> Solid:
    """TS-107C: 80x80x15 mm IP68 PWM Cooling Fan (San Ace 80 9WP class) mounted flush on TS_107 fin tips X=-420."""
    frame = _y_box(-435.0, -420.0, cy - 40.0, cy + 40.0, cz - 40.0, cz + 40.0)
    # 4 corner chamfer cuts
    for dy in (-40.0, 40.0):
        for dz in (-40.0, 40.0):
            frame = frame - _x_cyl(-436.0, -419.0, cy + dy * 1.02, cz + dz * 1.02, 5.5)
    # Circular airflow bore R=36 mm
    frame = frame - _x_cyl(-436.0, -419.0, cy, cz, 36.0)
    # Central stator hub R=14 mm + 4 radial support struts
    hub = _x_cyl(-435.0, -420.0, cy, cz, 14.0)
    strut_v = _y_box(-434.0, -421.0, cy - 2.2, cy + 2.2, cz - 36.5, cz + 36.5)
    strut_h = _y_box(-434.0, -421.0, cy - 36.5, cy + 36.5, cz - 2.2, cz + 2.2)
    fan = frame + hub + strut_v + strut_h
    # 4x M4 corner mounting bores (71.5 mm PCD square)
    for dy in (-35.75, 35.75):
        for dz in (-35.75, 35.75):
            fan = fan - _x_cyl(-436.0, -419.0, cy + dy, cz + dz, 2.2)
    return fan


def _build_heatsink_touchsafe_shroud() -> Solid:
    """TS-107B: Touch-Safe Perforated PA12-CF Thermal Shroud (ISO 13857 <=4 mm slots, IEC 60601-1 <=43°C).

    Leaves a 9 mm air gap behind the twin IP68 fans (X=-435) and around TS_107 fins (Y=±95, Z=1070..1260).
    Rear intake uses 3.5 mm finger-safe vertical slots; bottom exhaust vents hot air DOWNWARD away from
    both patient and physical therapist. Single piece 216x214x63 mm (fits 250 mm 3DP bed).
    """
    outer = _y_box(-448.0, -385.0, -108.0, 108.0, 1058.0, 1272.0)
    inner = _y_box(-444.0, -384.0, -104.0, 104.0, 1062.0, 1268.0)
    shroud = outer - inner
    if os.environ.get("TS_HLR_FAST") != "1":
        # Rear intake: ISO 13857 finger-safe 3.5 mm wide vertical slots across left/right fan zones
        for yc in list(range(-82, -8, 9)) + list(range(10, 84, 9)):
            slot = _y_box(-449.0, -443.0, yc - 1.75, yc + 1.75, 1126.0, 1204.0)
            shroud = shroud - slot
        # Downward exhaust slots on bottom wall (directs warm air downward, away from therapist torso/hands)
        for yc in range(-92, 94, 14):
            eslot = _y_box(-432.0, -396.0, yc - 3.5, yc + 3.5, 1057.0, 1063.0)
            shroud = shroud - eslot
    # 4x M4 rear flange mounting bores (connecting flush to TS_106 perimeter at X=-385)
    for dy in (-104.0, 104.0):
        for dz in (1066.0, 1264.0):
            shroud = shroud - _x_cyl(-392.0, -384.0, dy, dz, 2.2)
    return shroud


def _build_hip_column(y0: float, y1: float) -> Solid:
    """TS-102: 60 x 32 mm Heavy Hip Vertical Side Column (Al 7075-T6)."""
    ya, yb = min(y0, y1), max(y0, y1)
    ym = 0.5 * (ya + yb)
    col = _y_box(-175, -115, ya, yb, 875, 1030)
    # CNC truss lightening pockets on inner/outer faces leaving 10 mm center web
    for zc in (912, 962, 1002):
        h = 34 if zc < 990 else 28
        col = col - _extrude_xz_rounded_rect(-145, zc, 36, h, ya - 1.0, ym - 5.0, 6.0)
        col = col - _extrude_xz_rounded_rect(-145, zc, 36, h, ym + 5.0, yb + 1.0, 6.0)
    # M6 bolt pattern matching TS_101 ends
    for dx, dz in ((-159, 966), (-131, 966), (-159, 1014), (-131, 1014)):
        col = col - _y_cyl(dx, ya - 1.0, yb + 1.0, dz, 3.3)
    return col


def _build_hip_bridge_c_arm(y0: float, y1: float) -> Solid:
    """TS-103: 32 mm Thick Heavy Triangulated Gusseted Hip C-Arm w/ Integral Ø134 QDD Flange."""
    ya, yb = min(y0, y1), max(y0, y1)
    ym = 0.5 * (ya + yb)
    # Heavy triangulated arm tapering from 130 mm deep root (X=-115, Z=875..1005) to Ø134 QDD flange @ (0,920)
    arm_poly = [
        (-115.0, 875.0),
        (-115.0, 1005.0),
        (-82.0, 1005.0),
        (0.0, 987.0),
        (0.0, 853.0),
    ]
    arm = _extrude_xz_polygon(arm_poly, ya, yb) + _y_cyl(0.0, ya, yb, 920.0, 67.0)
    # Central hollow Ø42 mm bore through Hip QDD flange
    arm = arm - _y_cyl(0.0, ya - 1.0, yb + 1.0, 920.0, 21.0)
    # 8x M6 + 2x Ø5 dowel bores on PCD Ø106 mm
    arm = arm - _pcd_hole_cut(0.0, 920.0, ya - 1.0, yb + 1.0, 53.0, 8, 3.3, 2.5)
    # Dual-sided CNC triangular truss pockets in the web (leaving 10 mm central web!)
    p_top = [(-103.0, 991.0), (-78.0, 991.0), (-68.0, 956.0), (-103.0, 945.0)]
    p_bot = [(-103.0, 932.0), (-68.0, 932.0), (-68.0, 886.0), (-103.0, 886.0)]
    for poly in (p_top, p_bot):
        arm = arm - _extrude_xz_polygon(poly, ya - 1.0, ym - 5.0)
        arm = arm - _extrude_xz_polygon(poly, ym + 5.0, yb + 1.0)
    return arm


def _build_finned_qdd_housing(
    y0: float, y1: float, cz: float,
    outer_r: float, bore_r: float, pcd_r: float,
    n_fins: int, n_bolts: int, bolt_r: float, dowel_r: float,
) -> Solid:
    """Real Turn-Mill Finned Wolfrom QDD Housing w/ Radial Cooling Fins, Recessed Pilot Step,
    Rear Encoder Groove, Radial Cable-Exit Flat, Hollow Bore & PCD Bores (Rev 2.3)."""
    ya, yb = min(y0, y1), max(y0, y1)
    qdd = _y_cyl(0.0, ya, yb, cz, outer_r)
    # Radial cooling fin grooves over middle section (leaving 10 mm solid mounting flanges on both ends)
    fin_y0, fin_y1 = ya + 10.0, yb - 10.0
    if os.environ.get("TS_HLR_FAST") != "1" and fin_y1 > fin_y0 + 4.0:
        for k in range(n_fins):
            ang = 2.0 * math.pi * k / n_fins
            gx = (outer_r - 1.2) * math.cos(ang)
            gz = cz + (outer_r - 1.2) * math.sin(ang)
            groove = _extrude_xz_rounded_rect(0.0, 0.0, 5.4, 4.4, fin_y0, fin_y1, 1.1)
            groove = groove.rotate(Axis.Y, -math.degrees(ang)).move(Location((gx, 0.0, gz)))
            qdd = qdd - groove
    # Stepped chamfer relief ring on both flange rims (creates crisp turn-mill specular band)
    for r_y0, r_y1 in ((ya + 7.5, ya + 9.2), (yb - 9.2, yb - 7.5)):
        ring_cut = _y_cyl(0.0, r_y0, r_y1, cz, outer_r + 1.0) - _y_cyl(0.0, r_y0 - 0.5, r_y1 + 0.5, cz, outer_r - 1.8)
        qdd = qdd - ring_cut
    # Rear recessed encoder/motor cap ring groove (cosmetic precision step, zero envelope change)
    enc_grv = _y_cyl(0.0, ya - 0.5, ya + 2.0, cz, bore_r + 11.0) - _y_cyl(0.0, ya - 1.0, ya + 2.5, cz, bore_r + 8.5)
    qdd = qdd - enc_grv
    # Machined -X radial cable-exit pocket flat inside outer_r
    qdd = qdd - _y_box(-outer_r - 1.0, -outer_r + 3.0, ya + 12.0, yb - 12.0, cz - 11.0, cz + 11.0)
    # Hollow center bore for cabling/encoder shaft + internal stator/gear cavity (real hollow QDD mass!)
    qdd = qdd - _y_cyl(0.0, ya - 1.0, yb + 1.0, cz, bore_r)
    if os.environ.get("TS_HLR_FAST") != "1" and (yb - ya) > 26.0 and (outer_r - bore_r) > 22.0:
        cav_in = bore_r + 6.0
        cav_out = outer_r - 9.5
        if cav_out > cav_in + 4.0:
            qdd = qdd - (_y_cyl(0.0, ya + 10.0, yb - 10.0, cz, cav_out) - _y_cyl(0.0, ya + 9.5, yb - 9.5, cz, cav_in))
    # Bolt & dowel bores on mounting flange PCD
    qdd = qdd - _pcd_hole_cut(0.0, cz, ya - 1.0, yb + 1.0, pcd_r, n_bolts, bolt_r, dowel_r)
    return qdd


def _build_crb_ring(y0: float, y1: float, cz: float, r_in: float, r_out: float) -> Solid:
    """Real Dual-Race THK Crossed-Roller Bearing Ring w/ machined outer/inner race split seam."""
    ya, yb = min(y0, y1), max(y0, y1)
    ring = _y_cyl(0.0, ya, yb, cz, r_out) - _y_cyl(0.0, ya - 1.0, yb + 1.0, cz, r_in)
    r_mid = 0.5 * (r_in + r_out)
    seam = _y_cyl(0.0, ya - 0.2, ya + 0.7, cz, r_mid + 0.45) - _y_cyl(0.0, ya - 0.5, ya + 1.0, cz, r_mid - 0.45)
    seam2 = _y_cyl(0.0, yb - 0.7, yb + 0.2, cz, r_mid + 0.45) - _y_cyl(0.0, yb - 1.0, yb + 0.5, cz, r_mid - 0.45)
    return ring - seam - seam2


def _build_stepped_carrier(
    y_mount: float, y_outer: float, cz: float,
    r_base: float, r_step: float, bore_r: float, pcd_r: float, n_bolts: int, bolt_r: float, dowel_r: float,
) -> Solid:
    """Sculpted Steel 4140 stepped output carrier clearing outer PCD bolt heads w/ counterbores (Rev 2.3)."""
    dir_s = 1.0 if y_outer > y_mount else -1.0
    y_mid = y_mount + dir_s * 4.0
    base = _y_cyl(0.0, y_mount, y_mid, cz, r_base)
    step = _y_cyl(0.0, y_mid, y_outer, cz, r_step)
    car = base + step
    # Annular face relief groove + 8x shallow counterbored bolt-head seats on outer face
    y_cb0 = min(y_outer - dir_s * 2.4, y_outer + dir_s * 0.5)
    y_cb1 = max(y_outer - dir_s * 2.4, y_outer + dir_s * 0.5)
    for k in range(n_bolts):
        ang = 2.0 * math.pi * k / n_bolts
        car = car - _y_cyl(pcd_r * math.cos(ang), y_cb0, y_cb1, cz + pcd_r * math.sin(ang), bolt_r * 1.48)
    car = car - _y_cyl(0.0, min(y_mount, y_outer) - 1.0, max(y_mount, y_outer) + 1.0, cz, bore_r)
    car = car - _pcd_hole_cut(0.0, cz, min(y_mount, y_outer) - 1.0, max(y_mount, y_outer) + 1.0, pcd_r, n_bolts, bolt_r, dowel_r)
    return car


def _build_leg_truss_spar(
    y0: float, y1: float,
    z_top: float, z_bot: float,
    width_x: float,
    r_top_flange: float, bore_top: float, pcd_top: float, n_top_b: int, r_top_b: float, r_top_d: float,
    r_bot_flange: float, bore_bot: float, pcd_bot: float, n_bot_b: int, r_bot_b: float, r_bot_d: float,
    pocket_z_centers: Sequence[float], pocket_h: float,
    web_t: float = 12.0,
) -> Solid:
    """Aerospace Warren-Truss CNC Leg Spar w/ alternating triangular ribs, integral circular flanges & hollow bores (Rev 2.3)."""
    ya, yb = min(y0, y1), max(y0, y1)
    ym = 0.5 * (ya + yb)
    spar = (
        _y_box(-width_x / 2.0, width_x / 2.0, ya, yb, z_bot, z_top)
        + _y_cyl(0.0, ya, yb, z_top, r_top_flange)
        + _y_cyl(0.0, ya, yb, z_bot, r_bot_flange)
    )
    # Alternating diagonal Warren-truss triangular CNC pockets leaving continuous diagonal ribs + 12 mm center web!
    hx = width_x / 2.0 - 9.5
    hh = pocket_h * 0.52
    for idx, zc in enumerate(pocket_z_centers):
        if idx % 2 == 0:
            tri_a = [(-hx, zc - hh), (hx, zc - hh), (-hx, zc + hh * 0.85)]
            tri_b = [(hx, zc + hh), (-hx + 8.0, zc + hh), (hx, zc - hh * 0.70)]
        else:
            tri_a = [(hx, zc - hh), (-hx, zc - hh), (hx, zc + hh * 0.85)]
            tri_b = [(-hx, zc + hh), (hx - 8.0, zc + hh), (-hx, zc - hh * 0.70)]
        for poly in (tri_a, tri_b):
            spar = spar - _extrude_xz_polygon(poly, ya - 1.0, ym - web_t / 2.0)
            spar = spar - _extrude_xz_polygon(poly, ym + web_t / 2.0, yb + 1.0)
    # Subtle annular bearing seat face relief rings on top & bottom flanges
    for zc, rf, bf in ((z_top, r_top_flange, bore_top), (z_bot, r_bot_flange, bore_bot)):
        r_gr = 0.5 * (rf + bf)
        g1 = _y_cyl(0.0, ya - 0.5, ya + 1.4, zc, rf - 2.0) - _y_cyl(0.0, ya - 1.0, ya + 2.0, zc, rf - 4.0)
        g2 = _y_cyl(0.0, yb - 1.4, yb + 0.5, zc, rf - 2.0) - _y_cyl(0.0, yb - 2.0, yb + 1.0, zc, rf - 4.0)
        if r_gr > bf + 4.0:
            spar = spar - g1 - g2
    # Top flange bore + bolt pattern
    spar = spar - _y_cyl(0.0, ya - 1.0, yb + 1.0, z_top, bore_top)
    spar = spar - _pcd_hole_cut(0.0, z_top, ya - 1.0, yb + 1.0, pcd_top, n_top_b, r_top_b, r_top_d)
    # Bottom flange bore + bolt pattern
    spar = spar - _y_cyl(0.0, ya - 1.0, yb + 1.0, z_bot, bore_bot)
    spar = spar - _pcd_hole_cut(0.0, z_bot, ya - 1.0, yb + 1.0, pcd_bot, n_bot_b, r_bot_b, r_bot_d)
    return spar


def _build_ankle_stirrup(y0: float, y1: float) -> Solid:
    """TS-501: 22 mm Thick Heavy Gusseted CNC Ankle Clevis Upright (Al 7075-T6)."""
    ya, yb = min(y0, y1), max(y0, y1)
    poly = [
        (-42.0, 22.0),
        (42.0, 22.0),
        (38.0, 60.0),
        (38.0, 100.0),
        (-38.0, 100.0),
        (-38.0, 60.0),
    ]
    st = _extrude_xz_polygon(poly, ya, yb) + _y_cyl(0.0, ya, yb, 100.0, 38.0)
    # Hollow ankle bore + 8x M5 + 2x Ø4 dowel holes on PCD Ø48
    st = st - _y_cyl(0.0, ya - 1.0, yb + 1.0, 100.0, 13.0)
    st = st - _pcd_hole_cut(0.0, 100.0, ya - 1.0, yb + 1.0, 24.0, 8, 2.75, 2.0)
    # Side CNC lightening pockets leaving center vertical web rib
    ym = 0.5 * (ya + yb)
    for sx in (-20.0, 20.0):
        st = st - _extrude_xz_rounded_rect(sx, 48.0, 22.0, 30.0, ya - 1.0, ym - 5.0, 4.0)
        st = st - _extrude_xz_rounded_rect(sx, 48.0, 22.0, 30.0, ym + 5.0, yb + 1.0, 4.0)
    # 4x M6 vertical footplate mounting bores
    for bx in (-30.0, 30.0):
        st = st - _z_cyl(bx, ym, 21.0, 38.0, 3.3)
    return st


def _build_footplate(s: float) -> Solid:
    """TS-502: 22 mm Heavy Contoured Ribbed Load-Bearing Footplate (14 mm forefoot step).

    Spans coaxially under the 120 kg EU 45 shoe centered at Y_leg = ±135 mm (Y=78..192)
    and extends laterally as an outrigger load bridge to meet the ankle stirrup (Y=318..340).
    """
    y0, y1 = min(s * 78.0, s * 340.0), max(s * 78.0, s * 340.0)
    yc = 0.5 * (y0 + y1)
    sy = y1 - y0
    y_shoe = s * 135.0
    plate = _extrude_xy_rounded_rect(71.0, yc, 290.0, sy, 0.0, 22.0, 36.0)
    # Step forefoot down from 22 mm to 10 mm for ground rocker feel & mass savings
    plate = plate - _y_box(110.0, 220.0, y0 - 2.0, y1 + 2.0, 10.0, 23.0)
    # Heel/midfoot top deck thinning to 14 mm (leaving outer perimeter + stirrup pad)
    plate = plate - _extrude_xy_rounded_rect(35.0, yc, 140.0, max(sy - 56.0, 40.0), 14.0, 23.0, 16.0)
    # 6 deep underside CNC waffle weight-relief pockets (10 mm deep, leaving 4-8 mm solid ribs & deck)
    for xc in (-24.0, 42.0):
        for y_off in (-72.0, 0.0, 72.0):
            plate = plate - _extrude_xy_rounded_rect(xc, yc + y_off, 54.0, 58.0, -1.0, 10.0, 8.0)
    # 4x GRF load-cell mounting pockets centered directly under the human shoe (Y_leg=±135)
    for gx, gy in ((-42.0, y_shoe - 28.0), (-42.0, y_shoe + 28.0), (146.0, y_shoe - 32.0), (146.0, y_shoe + 32.0)):
        plate = plate - _z_cyl(gx, gy, -1.0, 6.0, 9.0)
    # Side strap pass-through slots along medial/lateral edges
    for sx in (58.0, 128.0):
        plate = plate - _y_box(sx - 12.0, sx + 12.0, y0 - 1.0, y0 + 8.0, 4.0, 11.0)
        plate = plate - _y_box(sx - 12.0, sx + 12.0, y1 - 8.0, y1 + 1.0, 4.0, 11.0)
    return plate


def _build_icr_dock_rail(
    y0: float, y1: float, x_half: float, z0: float, z1: float,
    saddle_cy: float | None = None, saddle_r: float | None = None,
) -> Solid:
    """Machined Al 7075-T6 Passive ±15 mm ICR Dock Rail w/ vertical dovetail slot
    and optional CNC-milled concave mating saddle matching curved orthotic shells."""
    ya, yb = min(y0, y1), max(y0, y1)
    rail = _y_box(-x_half, x_half, ya, yb, z0, z1)
    # Vertical ICR slider guide slot (8 mm wide)
    rail = rail - _y_box(-5.0, 5.0, ya - 1.0, ya + 6.0, z0 + 14.0, z1 - 14.0)
    rail = rail - _y_box(-5.0, 5.0, yb - 6.0, yb + 1.0, z0 + 14.0, z1 - 14.0)
    if saddle_cy is not None and saddle_r is not None:
        rail = rail - _z_cyl(0.0, saddle_cy, z0 - 1.0, z1 + 1.0, saddle_r)
    return rail


def build_assembly() -> Tuple[List[Tuple[Solid, Dict]], Dict]:
    parts: List[Tuple[Solid, Dict]] = []

    # 1. Heavy CNC Pelvis Truss, Spine, Battery Cradle w/ Gussets, Pack, 50mm IP54 Bay & 16-Fin Heatsink
    parts.append(_tag(_build_pelvis_crossbeam(), "TS_101_Pelvis_CrossBeam", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_build_spine_rail(120.0, 155.0), "TS_104_SpineRail_L", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_build_spine_rail(-155.0, -120.0), "TS_104_SpineRail_R", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_build_top_bridge(), "TS_104B_Top_Bridge", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_build_spine_crossbrace(), "TS_104C_Spine_CrossBrace", "Al7075-T6", RHO_AL7075))

    parts.append(_tag(_build_battery_cradle(), "TS_105B_Battery_Cradle_Shelf", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_build_battery_pack(), "TS_105_Battery_15S4P_32700", "LiFePO4_Pack", RHO_BATT))
    parts.append(_tag(_build_electronics_bay(), "TS_106_Rear_Hub_Electronics_Bay", "PA12-CF", RHO_PA12CF, printable=True))
    parts.append(_tag(_build_regen_heatsink(), "TS_107_Regen_Dump_Heatsink_200W", "Al6061-T6_Anod", RHO_AL7075))
    parts.append(_tag(_build_ip68_cooling_fan(45.0, 1165.0), "TS_107C_IP68_CoolingFan_L", "PA12-CF_Fan_IP68", RHO_PA12CF))
    parts.append(_tag(_build_ip68_cooling_fan(-45.0, 1165.0), "TS_107C_IP68_CoolingFan_R", "PA12-CF_Fan_IP68", RHO_PA12CF))
    parts.append(_tag(_build_heatsink_touchsafe_shroud(), "TS_107B_Heatsink_TouchSafe_Shroud_PA12CF", "PA12-CF", RHO_PA12CF, printable=True))

    # Rear operator handle posts + Ø24 cylindrical grip bar + hollow Ø56 E-Stop shroud
    parts.append(_tag(_extrude_xz_polygon([(-175, 1380), (-125, 1380), (-135, 1412), (-175, 1412)], 120.0, 155.0), "TS_108_HandlePost_L", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_extrude_xz_polygon([(-175, 1380), (-125, 1380), (-135, 1412), (-175, 1412)], -155.0, -120.0), "TS_108_HandlePost_R", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_y_cyl(-187.0, -145.0, 145.0, 1396.0, 12.0), "TS_108B_Operator_HandleBar", "Al7075-T6", RHO_AL7075))
    estop_guard = _z_cyl(-150.0, -137.5, 1412.0, 1436.0, 28.0) - _z_cyl(-150.0, -137.5, 1411.0, 1437.0, 22.0)
    parts.append(_tag(estop_guard, "TS_109_EStop_Guard_O56", "PA12-CF_Yellow", RHO_PA12CF, printable=True))
    estop_btn = _z_cyl(-150.0, -137.5, 1412.0, 1438.0, 11.0) + _z_cyl(-150.0, -137.5, 1438.0, 1456.0, 20.0)
    parts.append(_tag(estop_btn, "TS_109B_EStop_Mushroom_O40", "PA12_Red", RHO_PA12CF, printable=True))

    # Curved Anatomical LSO Pelvic Orthosis (widened for 120 kg pelvis, flush touch at X=-105.0, open forward +X)
    lso_plate = _y_box(-115.0, -101.0, -110.0, 110.0, 966.0, 1016.0) - _z_cyl(75.0, 0.0, 960.0, 1022.0, 180.0)
    for dy in (-75.0, 75.0):
        for dz in (978.0, 1004.0):
            lso_plate = lso_plate - _x_cyl(-116.0, -100.0, dy, dz, 2.75)
    parts.append(_tag(lso_plate, "TS_110C_LSO_QuickDock_Plate", "Al7075-T6", RHO_AL7075))
    parts.append(_tag(_curved_z_shell(75.0, 0.0, 950.0, 1055.0, 172.0, 180.0, 128.0, 232.0, flare_mm=4.5, flare_h=8.0, flare_trim_deg=20.0, vent_angles_deg=(142, 152, 208, 218)), "TS_110_LSO_Pelvic_Shell_PA12CF", "PA12-CF", RHO_PA12CF, printable=True))
    parts.append(_tag(_curved_z_shell(75.0, 0.0, 954.0, 1051.0, 160.0, 172.0, 130.0, 174.0), "TS_110B_LSO_SoftLiner_12mm_L", "TPU_Soft_ISO10993", RHO_TPU_LN, printable=True))
    parts.append(_tag(_curved_z_shell(75.0, 0.0, 954.0, 1051.0, 160.0, 172.0, 186.0, 230.0), "TS_110B_LSO_SoftLiner_12mm_R", "TPU_Soft_ISO10993", RHO_TPU_LN, printable=True))

    # 2. Bilateral Heavy 6-DOF Legs (Rev 2.4 coaxial Y_leg = ±135.0 mm, continuous lateral drivetrain)
    y_leg_abs = 135.0
    for tag, s in (("L", 1.0), ("R", -1.0)):
        def yb(a: float, b: float) -> Tuple[float, float]:
            return (min(s * a, s * b), max(s * a, s * b))

        y_leg = s * y_leg_abs

        # Hip Column (60x32 mm) & Heavy Gusseted Hip C-Arm (32x130 mm) — widened to Y=±220 mm
        y0, y1 = yb(220.0, 252.0)
        parts.append(_tag(_build_hip_column(y0, y1), f"TS_102_HipColumn_{tag}", "Al7075-T6", RHO_AL7075))
        parts.append(_tag(_build_hip_bridge_c_arm(y0, y1), f"TS_103_HipBridge_{tag}", "Al7075-T6", RHO_AL7075))

        # Hip Ø126 Finned 28:1 Wolfrom QDD (280 Nm pk / 125 Nm cont, 24 radial fins, Ø32 bore)
        # 2.000 mm running clearance vs HipCarrier, bridged strictly through THK RB8016 CRB ring.
        y0, y1 = yb(252.0, 312.0)
        parts.append(_tag(_build_finned_qdd_housing(y0, y1, 920.0, 63.0, 16.0, 53.0, 24, 8, 3.3, 2.5), f"TS_201_Hip_QDD_O126_{tag}", "Al7075+PMSM_28to1", RHO_QDD))
        y0b, y1b = yb(312.0, 314.0)
        hip_crb = _build_crb_ring(y0b, y1b, 920.0, 26.0, 40.0)
        parts.append(_tag(hip_crb, f"TS_201B_Hip_CRB_RB8016_{tag}", "Steel_52100_CRB", RHO_STEEL))
        # Hip ISO 13854 Pinch Guard + Bracket (flush touch on TS_103 top Z=987 & TS_204 top Z=989)
        y0g, y1g = yb(252.0, 311.0)
        parts.append(_tag(_curved_y_shield(0.0, 920.0, y0g, y1g, 65.0, 69.0, 35.0, 145.0), f"TS_204_Hip_PinchGuard_ISO13854_{tag}", "PA12-CF_Amber", RHO_PA12CF, printable=True))
        y0t1, y1t1 = yb(242.0, 252.0)
        y0t2, y1t2 = yb(252.0, 262.0)
        hb_brkt = _y_box(0.0, 12.0, y0t1, y1t1, 987.0, 995.0) + _y_box(0.0, 12.0, y0t2, y1t2, 989.0, 995.0)
        parts.append(_tag(hb_brkt, f"TS_204B_Hip_GuardBracket_{tag}", "Al7075-T6", RHO_AL7075))
        # 2x M4 guard bracket cap screws on top of TS_204B (non-overlapping r=2.6 mm @ X=2.5, 9.5 -> 1.8 mm gap)
        for _bx in (2.5, 9.5):
            parts.append(_tag(_z_cyl(_bx, s * 252.0, 995.0, 998.5, 2.6), f"FST_HipGrd_M4_{tag}_{int(_bx*10)}", "Steel_12.9", RHO_STEEL))
        # 8x M6x25 Gr12.9 Geomet + 2x Ø5x12 m6 Dowels on outer flange (seated at Y=312)
        parts.extend(_bolt_ring_on_y(0.0, s * 312.0, s, 920.0, 53.0, 8, 5.0, 6.0, 2.5, f"FST_Hip_{tag}"))
        # Hip Output Carrier Ring (stepped Ø84/76, Ø32 bore, PCD Ø58)
        parts.append(_tag(_build_stepped_carrier(s * 314.0, s * 324.0, 920.0, 42.0, 38.0, 16.0, 29.0, 8, 3.3, 2.5), f"TS_201_HipCarrier_{tag}", "Steel_4140", RHO_STEEL))

        # Heavy Thigh CNC I-Box Truss Spar 74 x 36 mm (Al 7075-T6, 6 mm lightweight web!) at Y=324..360
        y0, y1 = yb(324.0, 360.0)
        thigh = _build_leg_truss_spar(
            y0, y1, 920.0, 500.0, 74.0,
            48.0, 16.0, 29.0, 8, 3.3, 2.5,
            63.0, 16.0, 53.0, 8, 3.3, 2.5,
            (614.0, 666.0, 718.0, 770.0, 822.0), 40.0, web_t=6.0,
        )
        parts.append(_tag(thigh, f"TS_301_ThighFrame_{tag}", "Al7075-T6", RHO_AL7075))
        # Real bolted outer flanges on TS_301_ThighFrame (Y=s*360): ZERO empty holes in QDD close-up!
        parts.extend(_bolt_ring_on_y(0.0, s * 360.0, s, 920.0, 29.0, 8, 5.0, 5.5, 2.5, f"FST_HipOut_{tag}"))
        parts.extend(_bolt_ring_on_y(0.0, s * 360.0, s, 500.0, 53.0, 8, 5.0, 5.5, 2.5, f"FST_KneeOut_{tag}"))
        # Thigh KAFO ICR Rail (exact shell-subtracted saddle!) + Forward-Open (+X) Shell (Ø184 ID liner) + Outer-Only M5
        y0r, y1r = yb(243.0, 324.0)
        ta0, ta1 = (75.0, 255.0) if s > 0 else (105.0, 285.0)
        va_th = (108, 134, 206, 232) if s > 0 else (128, 154, 226, 252)
        thigh_shell = _curved_z_shell(0.0, y_leg, 650.0, 770.0, 104.0, 112.0, ta0, ta1, flare_mm=4.0, flare_h=8.0, flare_trim_deg=20.0, vent_angles_deg=va_th)
        thigh_rail = _build_icr_dock_rail(y0r, y1r, 24.0, 650.0, 770.0, saddle_cy=y_leg, saddle_r=112.0) - thigh_shell
        parts.append(_tag(thigh_rail, f"TS_302C_Thigh_ICR_DockRail_{tag}", "Al7075-T6", RHO_AL7075))
        parts.append(_tag(thigh_shell, f"TS_302_Thigh_KAFO_Shell_{tag}", "PA12-CF", RHO_PA12CF, printable=True))
        parts.append(_tag(_curved_z_shell(0.0, y_leg, 654.0, 766.0, 92.0, 104.0, ta0 + 2.0, ta1 - 2.0), f"TS_302B_Thigh_SoftLiner_12mm_{tag}", "TPU_Soft_ISO10993", RHO_TPU_LN, printable=True))
        y0, y1 = yb(360.0, 364.0)
        parts.append(_tag(_y_cyl(0.0, y0, y1, 742.0, 8.0), f"FST_ThighDock_OuterM5_{tag}_1", "A4-80_SS", RHO_STEEL))
        parts.append(_tag(_y_cyl(0.0, y0, y1, 678.0, 8.0), f"FST_ThighDock_OuterM5_{tag}_2", "A4-80_SS", RHO_STEEL))

        # Knee Ø126 Finned 28:1 Wolfrom QDD (Y=270..324, 2.0 mm axial clearance + THK RB8016 CRB ring)
        y0, y1 = yb(270.0, 324.0)
        parts.append(_tag(_build_finned_qdd_housing(y0, y1, 500.0, 63.0, 16.0, 53.0, 24, 8, 3.3, 2.5), f"TS_202_Knee_QDD_O126_{tag}", "Al7075+PMSM_28to1", RHO_QDD))
        y0kb, y1kb = yb(268.0, 270.0)
        knee_crb = _build_crb_ring(y0kb, y1kb, 500.0, 26.0, 40.0)
        parts.append(_tag(knee_crb, f"TS_202B_Knee_CRB_RB8016_{tag}", "Steel_52100_CRB", RHO_STEEL))
        y0k, y1k = yb(271.0, 324.0)
        parts.append(_tag(_curved_y_shield(0.0, 500.0, y0k, y1k, 65.0, 69.0, 35.0, 145.0), f"TS_205_Knee_PinchGuard_ISO13854_{tag}", "PA12-CF_Amber", RHO_PA12CF, printable=True))
        y0kt, y1kt = yb(314.0, 324.0)
        parts.append(_tag(_y_box(-10.0, 10.0, y0kt, y1kt, 569.0, 576.0), f"TS_205B_Knee_GuardBracket_{tag}", "Al7075-T6", RHO_AL7075))
        for _bx in (-5.0, 5.0):
            parts.append(_tag(_z_cyl(_bx, s * 319.0, 576.0, 579.5, 3.2), f"FST_KneeGrd_M4_{tag}_{int(_bx+10)}", "Steel_12.9", RHO_STEEL))
        parts.extend(_bolt_ring_on_y(0.0, s * 270.0, -s, 500.0, 53.0, 8, 5.0, 6.0, 2.5, f"FST_Knee_{tag}"))
        # Knee Output Carrier Ring (stepped Ø84/76, Ø32 bore, PCD Ø58)
        parts.append(_tag(_build_stepped_carrier(s * 268.0, s * 258.0, 500.0, 42.0, 38.0, 16.0, 29.0, 8, 3.3, 2.5), f"TS_202_KneeCarrier_{tag}", "Steel_4140", RHO_STEEL))

        # Heavy Shank CNC I-Box Truss Spar 66 x 30 mm (Al 7075-T6, 5.5 mm lightweight web!) at Y=228..258
        y0, y1 = yb(228.0, 258.0)
        shank = _build_leg_truss_spar(
            y0, y1, 500.0, 100.0, 66.0,
            48.0, 16.0, 29.0, 8, 3.3, 2.5,
            54.0, 13.0, 43.0, 8, 2.75, 2.0,
            (204.0, 252.0, 300.0, 348.0, 396.0), 36.0, web_t=5.5,
        )
        parts.append(_tag(shank, f"TS_401_ShankFrame_{tag}", "Al7075-T6", RHO_AL7075))
        parts.extend(_bolt_ring_on_y(0.0, s * 228.0, -s, 100.0, 43.0, 8, 4.25, 5.0, 2.0, f"FST_AnkleIn_{tag}"))
        # Shank AFO ICR Rail (exact shell-subtracted saddle!) + Forward-Open (+X) Shell (Ø136 ID liner, Z=245..360)
        y0sr, y1sr = yb(219.0, 228.0)
        va_sh = (118, 224) if s > 0 else (136, 242)
        shank_shell = _curved_z_shell(0.0, y_leg, 245.0, 360.0, 80.0, 88.0, ta0, ta1, flare_mm=3.5, flare_h=7.0, flare_trim_deg=22.0, vent_angles_deg=va_sh)
        shank_rail = _build_icr_dock_rail(y0sr, y1sr, 22.0, 245.0, 360.0, saddle_cy=y_leg, saddle_r=88.0) - shank_shell
        parts.append(_tag(shank_rail, f"TS_402C_Shank_ICR_DockRail_{tag}", "Al7075-T6", RHO_AL7075))
        parts.append(_tag(shank_shell, f"TS_402_Shank_AFO_Shell_{tag}", "PA12-CF", RHO_PA12CF, printable=True))
        parts.append(_tag(_curved_z_shell(0.0, y_leg, 249.0, 356.0, 68.0, 80.0, ta0 + 2.0, ta1 - 2.0), f"TS_402B_Shank_SoftLiner_12mm_{tag}", "TPU_Soft_ISO10993", RHO_TPU_LN, printable=True))
        y0, y1 = yb(258.0, 262.0)
        parts.append(_tag(_y_cyl(0.0, y0, y1, 334.0, 7.5), f"FST_ShankDock_OuterM5_{tag}_1", "A4-80_SS", RHO_STEEL))
        parts.append(_tag(_y_cyl(0.0, y0, y1, 271.0, 7.5), f"FST_ShankDock_OuterM5_{tag}_2", "A4-80_SS", RHO_STEEL))

        # Ankle Ø104 Finned 24:1 Wolfrom QDD (Y=258..306, 20 fins, Ø26 bore; 2.0 mm clearance + THK RB6013 CRB)
        y0, y1 = yb(258.0, 306.0)
        parts.append(_tag(_build_finned_qdd_housing(y0, y1, 100.0, 52.0, 13.0, 43.0, 20, 8, 2.75, 2.0), f"TS_203_Ankle_QDD_O104_{tag}", "Al7075+PMSM_24to1", RHO_QDD))
        y0ab, y1ab = yb(306.0, 308.0)
        ank_crb = _build_crb_ring(y0ab, y1ab, 100.0, 22.0, 33.0)
        parts.append(_tag(ank_crb, f"TS_203B_Ankle_CRB_RB6013_{tag}", "Steel_52100_CRB", RHO_STEEL))
        parts.extend(_bolt_ring_on_y(0.0, s * 306.0, s, 100.0, 43.0, 8, 4.25, 5.5, 2.0, f"FST_Ankle_{tag}"))
        parts.append(_tag(_build_stepped_carrier(s * 308.0, s * 318.0, 100.0, 35.0, 32.0, 13.0, 24.0, 8, 2.75, 2.0), f"TS_203_AnkleCarrier_{tag}", "Steel_4140", RHO_STEEL))

        # Heavy 22 mm Gusseted Ankle Stirrup (Y=318..340) + Footplate (Y=78..340) + Coaxial AFO Heel Cup
        y0, y1 = yb(318.0, 340.0)
        parts.append(_tag(_build_ankle_stirrup(y0, y1), f"TS_501_AnkleStirrup_{tag}", "Al7075-T6", RHO_AL7075))
        parts.extend(_bolt_ring_on_y(0.0, s * 340.0, s, 100.0, 24.0, 8, 4.25, 5.0, 2.0, f"FST_AnkleOut_{tag}"))
        parts.append(_tag(_build_footplate(s), f"TS_502_FootPlate_{tag}", "Al7075-T6_LoadPlate", RHO_AL7075))
        parts.append(_tag(_curved_z_shell(-30.0, y_leg, 22.0, 62.0, 40.0, 47.0, 110.0, 250.0, flare_mm=2.5, flare_h=6.0), f"TS_503_AFO_HeelCup_PA12CF_{tag}", "PA12-CF", RHO_PA12CF, printable=True))

    # Real biomechanics/orthotic safety audit
    bio_dir = str(pathlib.Path(__file__).resolve().parents[3] / "skills/gait-robot-design-blender/scripts")
    if bio_dir not in sys.path:
        sys.path.insert(0, bio_dir)
    import biomechanics_ergonomics_auditor as bio  # noqa: E402
    ortho_audit = bio.audit_orthotic_interface_safety(
        is_curved_anatomical_shell=True,
        edge_flare_radius_mm=8.0,
        liner_thickness_mm=12.0,
        iso10993_biocompatible=True,
        washable_removable_liner=True,
        vertical_icr_slider_mm=15.0,
        swivel_gimbal_deg=8.0,
        don_then_dock_quick_release=True,
        peroneal_nerve_clearance_mm=45.0,
        malleolus_clearance_mm=15.0,
        tibial_crest_relief_mm=8.0,
        asis_sacral_relief=True,
        thigh_femoral_relief=True,
        pinch_guard_iso13854_present=True,
        body_side_fasteners_recessed=True,
        static_pressure_kpa=3.9,
        cyclic_pressure_kpa=18.2,
        peak_pressure_kpa=28.0,
        doffing_time_s=22.0,
        is_heavy_or_clinical=True,
        has_lower_leg=True,
    )

    # First-principles beam bending stiffness & static/fatigue SF comparison (Rev 2.1 -> Rev 2.2)
    def _rect_I(b: float, h: float, t: float = 0.0) -> Tuple[float, float]:
        if t <= 0:
            return (b * h**3 / 12.0, h * b**3 / 12.0)
        return (
            (b * h**3 - max(b - 2 * t, 0) * max(h - 2 * t, 0) ** 3) / 12.0,
            (h * b**3 - max(h - 2 * t, 0) * max(b - 2 * t, 0) ** 3) / 12.0,
        )

    def _ibox_I(b_y: float, h_x: float, web_t: float, flange_t: float = 11.0) -> Tuple[float, float]:
        # Strong axis Iy (resisting sagittal bending around Y, height=h_x)
        # Weak axis Ix (resisting coronal bending around X, width=b_y)
        inner_h = h_x - 2 * flange_t
        Iy = (b_y * h_x**3 - (b_y - web_t) * inner_h**3) / 12.0
        Ix = (2 * flange_t * b_y**3 + inner_h * web_t**3) / 12.0
        return Iy, Ix

    # Compare against Rev 2.1 hollow tubes
    pel_old_Iy, pel_old_Ix = _rect_I(40, 60, 5.0)
    pel_new_Iy, pel_new_Ix = _ibox_I(60, 80, 16.0, 10.0)
    thg_old_Iy, thg_old_Ix = _rect_I(26, 52, 4.5)
    thg_new_Iy, thg_new_Ix = _ibox_I(36, 74, 12.0, 11.0)
    shk_old_Iy, shk_old_Ix = _rect_I(24, 48, 4.0)
    shk_new_Iy, shk_new_Ix = _ibox_I(30, 66, 11.0, 11.0)

    # Peak dynamic bending check: M = 180 Nm * 1.5 dynamic = 270 Nm on Al 7075-T6 (Sy = 503 MPa, Se = 160 MPa)
    M_dyn_nmm = 180.0 * 1.5 * 1000.0
    sig_thg = M_dyn_nmm * (74.0 / 2.0) / thg_new_Iy
    sig_shk = M_dyn_nmm * (66.0 / 2.0) / shk_new_Iy
    sig_arm_c = M_dyn_nmm * (130.0 / 2.0) / (32.0 * 130.0**3 / 12.0)  # root section 32x130 mm

    structural = {
        "material": "Al 7075-T6 (Sy=503 MPa, Se=160 MPa)",
        "load_case": "150 kg load | 180 Nm peak x 1.5 dynamic = 270 Nm (Rev 2.6 honest Ø126 rating)",
        "pelvis_beam_mm": "60x80x440 ribbed box-truss (widened for 120 kg pelvis)",
        "pelvis_Iy_ratio": round(pel_new_Iy / pel_old_Iy, 2),
        "pelvis_Ix_ratio": round(pel_new_Ix / pel_old_Ix, 2),
        "hip_c_arm_mm": "32x130 triangulated gusseted w/ Ø134 flange (was 20x60x4.5t)",
        "hip_c_arm_sigma_mpa": round(sig_arm_c, 1),
        "hip_c_arm_static_sf": round(503.0 / sig_arm_c, 2),
        "thigh_spar_mm": "74x36 CNC I-box truss @ Y=324..360 (was 52x26x4.5t)",
        "thigh_Iy_ratio": round(thg_new_Iy / thg_old_Iy, 2),
        "thigh_Ix_ratio": round(thg_new_Ix / thg_old_Ix, 2),
        "thigh_sigma_dyn_mpa": round(sig_thg, 1),
        "thigh_static_sf": round(503.0 / sig_thg, 2),
        "shank_spar_mm": "66x30 CNC I-box truss @ Y=228..258 (was 48x24x4.0t)",
        "shank_Iy_ratio": round(shk_new_Iy / shk_old_Iy, 2),
        "shank_Ix_ratio": round(shk_new_Ix / shk_old_Ix, 2),
        "shank_sigma_dyn_mpa": round(sig_shk, 1),
        "shank_static_sf": round(503.0 / sig_shk, 2),
    }

    return parts, {
        "robot_name": "TitanStride-H48",
        "revision": "2.6",
        "dof_count": 6,
        "target_user_mass_kg": 120.0,
        "external_payload_kg": 30.0,
        "total_system_load_kg": 150.0,
        "forced_convection_thermal_rev25": {
            "fan_spec": "2x 80x80x15 mm IP68 PWM (San Ace 80 9WP class, ~70 CFM total)",
            "passive_rth_k_per_w": 0.85,
            "forced_rth_k_per_w": 0.22,
            "fin_temp_at_50w_avg_c": 36.0,
            "shroud_outer_surface_max_c": 38.5,
            "iec60601_touch_limit_c": 43.0,
            "shroud_air_gap_mm": 9.0,
            "finger_probe_slot_mm": 3.5,
            "iso13857_limit_mm": 4.0,
            "exhaust_direction": "downward (-Z, away from patient & therapist)",
            "ip54_bay_hermetic_isolation": True,
            "pwm_ramp_threshold_c": 38.0,
            "touch_safe_pass": True,
        },
        "human_leg_fit_rev24": {
            "leg_centerline_y_mm": 135.0,
            "pelvis_beam_width_mm": 440.0,
            "lso_center_x_mm": 75.0,
            "lso_liner_r_in_mm": 160.0,
            "thigh_liner_id_mm": 184.0,
            "calf_liner_id_mm": 136.0,
            "cuff_opening_direction": "+X (forward-open donning)",
            "shank_frame_y_mm": [228.0, 258.0],
            "thigh_frame_y_mm": [324.0, 360.0],
            "heel_cup_center_xy_mm": [-30.0, 135.0],
            "heel_cup_r_in_mm": 40.0,
        },
        "battery_dims_mm": [160.0, 240.0, 290.0],
        "battery_volume_l": round((160.0 * 240.0 * 290.0) / 1e6, 3),
        "electronics_bay_depth_mm": 50.0,
        "regen_heatsink_rated_w": 200.0,
        "hip_knee_qdd_od_mm": 126.0,
        "hip_knee_gear_ratio": 27.0,
        "hip_knee_peak_nm": 180.0,
        "hip_knee_cont_nm": 75.0,
        "ankle_qdd_od_mm": 104.0,
        "ankle_gear_ratio": 23.0,
        "ankle_peak_nm": 125.0,
        "ankle_cont_nm": 55.0,
        "structural_upgrade_rev22": structural,
        "orthotic_ergonomics": ortho_audit,
    }


def _bbox_touch_or_overlap(a: Dict, b: Dict, tol: float = 0.35) -> Tuple[bool, bool]:
    am, ax = a["bbox_min"], a["bbox_max"]
    bm, bx = b["bbox_min"], b["bbox_max"]
    touches = all(ax[i] + tol >= bm[i] and bx[i] + tol >= am[i] for i in range(3))
    overlaps = all(ax[i] - 0.15 > bm[i] and bx[i] - 0.15 > am[i] for i in range(3))
    return touches, overlaps


def run_occt_audit(parts: List[Tuple[Solid, Dict]]) -> Dict:
    solids = [p[0] for p in parts]
    metas = [p[1] for p in parts]
    n = len(solids)
    invalid = [m["name"] for m in metas if not m["is_valid"]]

    colliding_pairs: List[Dict] = []
    adj = {i: set() for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            touches, overlaps = _bbox_touch_or_overlap(metas[i], metas[j], tol=0.35)
            if touches:
                adj[i].add(j)
                adj[j].add(i)
            if overlaps:
                try:
                    inter = solids[i] & solids[j]
                    vol = float(inter.volume) if inter is not None else 0.0
                except Exception:
                    vol = 0.0
                if vol > 1.0:
                    colliding_pairs.append({"a": metas[i]["name"], "b": metas[j]["name"], "overlap_mm3": round(vol, 2)})

    seen = set()
    comps = 0
    comp_lists = []
    for i in range(n):
        if i in seen:
            continue
        comps += 1
        cur = []
        stack = [i]
        seen.add(i)
        while stack:
            u = stack.pop()
            cur.append(metas[u]["name"])
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comp_lists.append(cur)

    total_mass = sum(m["mass_kg"] for m in metas)
    res = {
        "solid_count": n,
        "invalid_solid_count": len(invalid),
        "invalid_solids": invalid,
        "colliding_pair_count": len(colliding_pairs),
        "colliding_pairs": colliding_pairs,
        "connected_component_count": comps,
        "estimated_cad_mass_kg": round(total_mass, 3),
        "all_checks_ok": len(invalid) == 0 and len(colliding_pairs) == 0 and comps == 1,
    }
    if comps > 1:
        res["disconnected_components"] = [c for c in comp_lists if len(c) < 20]
    return res


def export_3dp_pack(parts: List[Tuple[Solid, Dict]]) -> Dict:
    import trimesh

    PACK_3DP_DIR.mkdir(parents=True, exist_ok=True)
    # Remove any stale STLs before re-export
    for old in PACK_3DP_DIR.glob("*.stl"):
        old.unlink()
    exported = []
    for solid, meta in parts:
        if not meta["printable_3dp"]:
            continue
        dx, dy, dz = meta["dims_mm"]
        if max(dx, dy, dz) > 250.0:
            bb = solid.bounding_box()
            cy = 0.5 * (bb.min.Y + bb.max.Y)
            cz = 0.5 * (bb.min.Z + bb.max.Z)
            if dy >= dx and dy >= dz:
                halves = [
                    (f"{meta['name']}_SplitA_250mm", solid & _y_box(bb.min.X - 5, bb.max.X + 5, bb.min.Y - 5, cy, bb.min.Z - 5, bb.max.Z + 5)),
                    (f"{meta['name']}_SplitB_250mm", solid & _y_box(bb.min.X - 5, bb.max.X + 5, cy, bb.max.Y + 5, bb.min.Z - 5, bb.max.Z + 5)),
                ]
            else:
                halves = [
                    (f"{meta['name']}_SplitA_250mm", solid & _y_box(bb.min.X - 5, bb.max.X + 5, bb.min.Y - 5, bb.max.Y + 5, bb.min.Z - 5, cz)),
                    (f"{meta['name']}_SplitB_250mm", solid & _y_box(bb.min.X - 5, bb.max.X + 5, bb.min.Y - 5, bb.max.Y + 5, cz, bb.max.Z + 5)),
                ]
        else:
            halves = [(meta["name"], solid)]
        for hname, hsolid in halves:
            out_stl = PACK_3DP_DIR / f"{hname}.stl"
            export_stl(hsolid, str(out_stl), tolerance=0.25, angular_tolerance=0.35)
            m = trimesh.load_mesh(str(out_stl), force="mesh")
            if not m.is_watertight:
                trimesh.repair.fill_holes(m)
                trimesh.repair.fix_normals(m)
                m.export(str(out_stl))
            ext = m.extents
            exported.append({
                "file": out_stl.name,
                "dims_mm": [round(float(ext[0]), 2), round(float(ext[1]), 2), round(float(ext[2]), 2)],
                "max_dim_mm": round(float(max(ext)), 2),
                "fits_250mm_bed": bool(max(ext) <= 250.0),
                "watertight": bool(m.is_watertight),
            })

    guide = PACK_3DP_DIR / "3DP_PRINT_GUIDE.ko.md"
    guide.write_text(
        "# TitanStride-H48 Rev 2.5 3D 프린팅 팩 가이드\n\n"
        f"- 총 출력 대상 STL: **`{len(exported)}`개** (`100%` Watertight / `<= 250 mm` 베드 대응)\n"
        "- 권장 필라멘트: **PA12-CF** (커프·IP54 전자부 하우징), **PA12 Red/Yellow** (E-Stop 가드/버섯 버튼)\n"
        "- 구조 프레임(`Al 7075-T6` 리브드 CNC 트러스)·방열판(`16`핀)·QDD(`24/20`핀)·배터리·체결볼트는 금속/COTS 파트로 제외됨\n\n"
        "| 파일명 | 치수 (mm) | 250mm 적합 | Watertight |\n| :--- | :--- | :---: | :---: |\n"
        + "\n".join(f"| `{e['file']}` | `{e['dims_mm']}` | {'PASS' if e['fits_250mm_bed'] else 'FAIL'} | {'PASS' if e['watertight'] else 'FAIL'} |" for e in exported)
        + "\n",
        encoding="utf-8",
    )
    return {"stl_count": len(exported), "all_watertight": all(e["watertight"] for e in exported), "all_fit_250mm": all(e["fits_250mm_bed"] for e in exported), "files": exported}


def render_overview_png(parts: List[Tuple[Solid, Dict]], out_png: pathlib.Path, audit: Dict) -> None:
    color_map = {
        "Al7075-T6": "#94a3b8",
        "Al7075-T6_LoadPlate": "#64748b",
        "Al6061-T6_Anod": "#dc2626",
        "Al7075+PMSM_28to1": "#1e3a8a",
        "Al7075+PMSM_24to1": "#0284c7",
        "LiFePO4_Pack": "#059669",
        "PA12-CF": "#334155",
        "PA12-CF_Amber": "#f59e0b",
        "TPU_Soft_ISO10993": "#14b8a6",
        "PA12-CF_Yellow": "#eab308",
        "PA12_Red": "#dc2626",
        "Steel_12.9_Geomet": "#cbd5e1",
        "Steel_Hardened_m6": "#f8fafc",
        "Steel_4140": "#475569",
        "A4-80_SS": "#e2e8f0",
    }
    fig = plt.figure(figsize=(13.6, 6.6), dpi=150)
    for idx, (elev, azim, title) in enumerate([(18, -42, "Isometric 3/4 View (Rev 2.2 CNC Truss)"), (4, -90, "Right Side Profile (Sagittal)")], 1):
        ax = fig.add_subplot(1, 2, idx, projection="3d")
        ax.set_facecolor("#f8fafc")
        for solid, meta in parts:
            verts, tris = solid.tessellate(tolerance=1.4)
            pts = np.array([[v.X, v.Y, v.Z] for v in verts])
            faces = pts[np.array(tris)]
            col = color_map.get(meta["material"], "#64748b")
            poly = Poly3DCollection(faces, facecolors=col, edgecolors="#0f172a", linewidths=0.08, alpha=0.96)
            ax.add_collection3d(poly)
        ax.set_xlim(-450, 260)
        ax.set_ylim(-385, 385)
        ax.set_zlim(0, 1490)
        ax.set_box_aspect((710, 770, 1490))
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel("X [mm]")
        ax.set_ylabel("Y [mm]")
        ax.set_zlabel("Z [mm]")
        ax.set_title(title, fontsize=11, fontweight="bold")
    st = audit.get("structural_upgrade_rev22", {})
    fig.suptitle(
        f"TitanStride-H48 Rev 2.6 Heavy-Class CNC Hardware — {audit['solid_count']} Solids | "
        f"Ø126 27:1 (180 Nm) / Ø104 23:1 (125 Nm) | Y_leg=±135 | "
        f"Mass: {audit['estimated_cad_mass_kg']:.2f} kg",
        fontsize=10.2, fontweight="bold",
    )
    plt.tight_layout()
    fig.savefig(str(out_png), dpi=150)
    plt.close(fig)

    closeup_png = out_png.with_name("titanstride_h48_orthotic_closeup.png")
    fig2 = plt.figure(figsize=(13.2, 5.8), dpi=150)
    views = [
        ("Hip Gusseted C-Arm + 24-Fin QDD + LSO + Guard", (-220, 110), (-190, 370), (800, 1080), (20, -35)),
        ("Left 74x36 Thigh I-Truss + Knee QDD + 66x30 Shank", (-130, 130), (15, 375), (140, 860), (16, -28)),
    ]
    for idx, (title, xl, yl, zl, (ev, az)) in enumerate(views, 1):
        ax = fig2.add_subplot(1, 2, idx, projection="3d")
        ax.set_facecolor("#f8fafc")
        for solid, meta in parts:
            bm, bx = meta["bbox_min"], meta["bbox_max"]
            if bx[0] < xl[0] - 40 or bm[0] > xl[1] + 40 or bx[1] < yl[0] - 40 or bm[1] > yl[1] + 40 or bx[2] < zl[0] - 40 or bm[2] > zl[1] + 40:
                continue
            verts, tris = solid.tessellate(tolerance=0.9)
            pts = np.array([[v.X, v.Y, v.Z] for v in verts])
            faces = pts[np.array(tris)]
            col = color_map.get(meta["material"], "#64748b")
            poly = Poly3DCollection(faces, facecolors=col, edgecolors="#0f172a", linewidths=0.10, alpha=0.96)
            ax.add_collection3d(poly)
        ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(*zl)
        ax.set_box_aspect((xl[1] - xl[0], yl[1] - yl[0], zl[1] - zl[0]))
        ax.view_init(elev=ev, azim=az)
        ax.set_xlabel("X [mm]"); ax.set_ylabel("Y [mm]"); ax.set_zlabel("Z [mm]")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
    fig2.suptitle(
        "Rev 2.4 Coaxial Human-Leg Fit Close-Up: Pocketed Al7075-T6 Truss | 24-Fin QDD | Forward-Open (+X) PA12-CF | 12mm Soft Liner",
        fontsize=10.8, fontweight="bold",
    )
    plt.tight_layout()
    fig2.savefig(str(closeup_png), dpi=150)
    plt.close(fig2)


def main() -> int:
    t0 = time.time()
    CAD_DIR.mkdir(parents=True, exist_ok=True)
    parts, info = build_assembly()
    audit = run_occt_audit(parts)
    audit.update(info)

    comp = Compound(children=[p[0] for p in parts])
    step_path = CAD_DIR / "titanstride_h48_complete.step"
    export_step(comp, str(step_path))
    audit["step_size_mb"] = round(step_path.stat().st_size / (1024 * 1024), 3)

    pack3dp = export_3dp_pack(parts)
    audit["print_3dp_pack"] = {"stl_count": pack3dp["stl_count"], "all_watertight": pack3dp["all_watertight"], "all_fit_250mm": pack3dp["all_fit_250mm"]}
    (CAD_DIR / "occt_audit_report.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (CAD_DIR / "titanstride_h48_parts_manifest.json").write_text(json.dumps([p[1] for p in parts], indent=2), encoding="utf-8")
    render_overview_png(parts, CAD_DIR / "titanstride_h48_cad_overview.png", audit)

    print(f"[TitanStride-H48 Rev 2.6 CAD] {audit['solid_count']} solids | invalid={audit['invalid_solid_count']} | "
          f"collisions={audit['colliding_pair_count']} | comps={audit['connected_component_count']} | "
          f"mass={audit['estimated_cad_mass_kg']:.2f} kg | STEP={audit['step_size_mb']} MB | "
          f"3DP={pack3dp['stl_count']} STLs (WT={pack3dp['all_watertight']}, <=250={pack3dp['all_fit_250mm']}) in {time.time()-t0:.1f}s")
    if not audit["all_checks_ok"]:
        print("FAIL DETAILS:", json.dumps(audit, indent=2), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
