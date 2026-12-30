#!/usr/bin/env python3
"""Generate Genuine Build123d 3D B-Rep Battery Pack CAD (.step) & 2-Sheet
JIS B 0001 / ISO 128 / ISO 5457 / ISO 7200 Monochrome A1 HLR Drawings (.png/.svg/.pdf)
for TitanStride-H48 Rev 2.2 (DIY 15S4P 32700 / 15S2P EVE 33140 vs COTS Drop-In).

STRICTLY REAL 3D B-REP HLR GEOMETRY — ZERO Matplotlib cartoon block diagrams!

Outputs under samples/heavy-48v-gait-assist/hardware/battery_pack/:
  - TS_105_DIY_15S4P_BatteryPack.step
  - TS_105_DIY_15S2P_EVE33140_Alt.step
  - TS_105_COTS_DropIn_Adapter.step
  - TitanStride_H48_Battery_Assembly_and_Wiring_Guide.png / .svg  (Sheet 1/2, TS-BAT-101)
  - TS_BAT02_COTS_DropIn_And_Cost_Matrix.png / .svg               (Sheet 2/2, TS-BAT-102)
  - TitanStride_H48_Battery_Drawing_Pack.pdf                      (2-page A1 pack)

Run via:
  uv run --with build123d --with shapely --with matplotlib --with pillow python \
    samples/heavy-48v-gait-assist/hardware/battery_pack/generate_battery_assembly_blueprint.py
"""
from __future__ import annotations

import math
import pathlib
import sys
import time
from typing import Dict, List, Sequence, Tuple

from PIL import Image
from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Location,
    Locations,
    Mode,
    Plane,
    Rectangle,
    RectangleRounded,
    Solid,
    export_step,
    extrude,
)

OUT_DIR = pathlib.Path(__file__).resolve().parent
SAMPLE_DIR = OUT_DIR.parents[1]
REPO_ROOT = SAMPLE_DIR.parents[1]
CAD_DIR = SAMPLE_DIR / "cad"
TECH_SCRIPTS = REPO_ROOT / "skills/gait-robot-technical-drawings/scripts"

for p in (str(CAD_DIR), str(TECH_SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_titanstride_h48_cad as robot_cad  # noqa: E402
import occt_jis_assembly_and_fab_drawings as jis  # noqa: E402

PROJECT = "TITANSTRIDE-H48 48V HEAVY-CLASS EXOSKELETON (150 kg LOAD)"


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Solid:
    return Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(
        Location((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))
    )


def _x_cyl(x0: float, x1: float, cy: float, cz: float, r: float) -> Solid:
    xa, xb = min(x0, x1), max(x0, x1)
    return Cylinder(r, xb - xa, align=(Align.CENTER, Align.CENTER, Align.CENTER)).rotate(Axis.Y, 90).move(
        Location((0.5 * (xa + xb), cy, cz))
    )


def _z_cyl(cx: float, cy: float, z0: float, z1: float, r: float) -> Solid:
    za, zb = min(z0, z1), max(z0, z1)
    return Cylinder(r, zb - za, align=(Align.CENTER, Align.CENTER, Align.CENTER)).move(
        Location((cx, cy, 0.5 * (za + zb)))
    )


def _honeycomb_holder_plate(
    x0: float, x1: float, width_y: float, z_bot: float, z_top: float,
    ys: Sequence[float], zs: Sequence[float], hole_r: float, corner_r: float = 6.0,
) -> Solid:
    """Single-sketch bored ABS interlocking cell holder plate (fast, clean B-Rep)."""
    xa, xb = min(x0, x1), max(x0, x1)
    cz = 0.5 * (z_bot + z_top)
    hz = z_top - z_bot
    pts = [(y, z - cz) for y in ys for z in zs]
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ.offset(xa)):
            RectangleRounded(width_y, hz, corner_r, align=(Align.CENTER, Align.CENTER))
            with Locations(*pts):
                Circle(hole_r, mode=Mode.SUBTRACT)
        extrude(amount=(xb - xa))
    return bp.part.move(Location((0.0, 0.0, cz)))


def _build_diy_15s4p_32700() -> Dict[str, List[Solid]]:
    """Build real 60-cell 15S4P 32700 LiFePO4 battery pack inside 160x240x290 mm TS-105."""
    ys = [-86.25 + k * 34.5 for k in range(6)]
    zs = [24.0 + r * 34.5 for r in range(5)]
    cell_r = 16.1
    cap_r = 6.0

    cells_rear: List[Solid] = []
    cells_front: List[Solid] = []
    for r_idx, zc in enumerate(zs):
        for c_idx, yc in enumerate(ys):
            g_raw = c_idx // 2  # 0..2
            g = g_raw if (r_idx % 2 == 0) else (2 - g_raw)
            s_idx = r_idx * 3 + g + 1  # 1..15 serpentine
            pos_front = (s_idx % 2 == 1)

            c_r = _x_cyl(-71.5, -1.0, yc, zc, cell_r)
            c_f = _x_cyl(1.0, 71.5, yc, zc, cell_r)
            if pos_front:
                c_f = c_f + _x_cyl(71.5, 73.2, yc, zc, cap_r)
            else:
                c_r = c_r + _x_cyl(-73.2, -71.5, yc, zc, cap_r)
            cells_rear.append(c_r)
            cells_front.append(c_f)

    # 3 interlocking ABS holder plates (rear, mid, front)
    h_rear = _honeycomb_holder_plate(-70.0, -61.0, 214.0, 4.0, 182.5, ys, zs, 16.25)
    h_mid = _honeycomb_holder_plate(-4.5, 4.5, 214.0, 4.0, 182.5, ys, zs, 16.25)
    h_front = _honeycomb_holder_plate(61.0, 70.0, 214.0, 4.0, 182.5, ys, zs, 16.25)

    # Stamped 0.2 mm Cu + 0.15 mm Ni sandwich busbars (drawn 1.8 mm thick for crisp HLR/section!)
    busbars_front: List[Solid] = []
    # Series bridges across adjacent 4P groups on +X face (X=73.3..75.1)
    def _s_pos(s_idx: int) -> Tuple[int, int]:
        r_idx = (s_idx - 1) // 3
        g_raw = (s_idx - 1) % 3
        g = g_raw if (r_idx % 2 == 0) else (2 - g_raw)
        return r_idx, g

    for s_idx in range(1, 16):
        r_idx, g = _s_pos(s_idx)
        yc_l, yc_r = ys[g * 2], ys[g * 2 + 1]
        zc = zs[r_idx]
        # Horizontal 2P strap across pair
        busbars_front.append(_box(73.3, 74.9, yc_l - 8.0, yc_r + 8.0, zc - 9.0, zc + 9.0))
        if s_idx < 15:
            r2, g2 = _s_pos(s_idx + 1)
            if r_idx == r2:
                ym0 = min(ys[g * 2 + 1], ys[g2 * 2 + 1])
                ym1 = max(ys[g * 2], ys[g2 * 2])
                busbars_front.append(_box(73.3, 75.3, ym0 - 4.0, ym1 + 4.0, zc - 10.0, zc + 10.0))
            else:
                z1, z2 = min(zs[r_idx], zs[r2]), max(zs[r_idx], zs[r2])
                y_edge = ys[g * 2 + 1] if g == 2 else ys[g * 2]
                busbars_front.append(_box(73.3, 75.3, y_edge - 9.0, y_edge + 9.0, z1 - 6.0, z2 + 6.0))

    # Rear face busbars (-X face) tying each 4P group pair
    busbars_rear: List[Solid] = []
    for r_idx, zc in enumerate(zs):
        for g in range(3):
            yc_l, yc_r = ys[g * 2], ys[g * 2 + 1]
            busbars_rear.append(_box(-74.9, -73.3, yc_l - 8.0, yc_r + 8.0, zc - 9.0, zc + 9.0))

    # Insulation: 0.5 mm Formex GK-17 bottom sheet (drawn 2.0 mm) + 1.0 mm FR4/G10 top deck (drawn 3.0 mm)
    formex_bot = _box(-76.5, 76.5, -114.0, 114.0, 1.5, 3.8)
    fr4_top = _box(-76.5, 76.5, -114.0, 114.0, 185.0, 188.0)

    # Top titanstride_h48_bms_4l PCB (176 x 100 x 2.0 mm) + standoffs + 80A MIDI + XT90S + headers
    bms_parts: List[Solid] = []
    pcb = _box(-50.0, 50.0, -88.0, 88.0, 198.0, 200.0)
    bms_parts.append(pcb)
    for sx in (-44.0, 44.0):
        for sy in (-82.0, 82.0):
            bms_parts.append(_z_cyl(sx, sy, 188.0, 198.0, 3.5))
    # 80 A MIDI 498 fuse block + studs
    midi = _box(-42.0, -4.0, 46.0, 74.0, 200.0, 214.0) + _z_cyl(-34.0, 60.0, 214.0, 222.0, 4.0) + _z_cyl(-12.0, 60.0, 214.0, 222.0, 4.0)
    bms_parts.append(midi)
    # XT90S connector housing
    xt90 = _box(12.0, 40.0, 52.0, 76.0, 200.0, 218.0)
    bms_parts.append(xt90)
    # J_BAL_LO / J_BAL_HI headers
    bms_parts.append(_box(-44.0, -30.0, -78.0, -44.0, 200.0, 210.0))
    bms_parts.append(_box(-44.0, -30.0, -38.0, -4.0, 200.0, 210.0))
    # 4P+4P MOSFET array
    for mx in (-14.0, 2.0, 18.0, 34.0):
        bms_parts.append(_box(mx - 4.0, mx + 4.0, -18.0, -6.0, 200.0, 204.0))
        bms_parts.append(_box(mx - 4.0, mx + 4.0, 6.0, 18.0, 200.0, 204.0))
    # 2x 1mOhm shunts
    bms_parts.append(_box(-2.0, 16.0, 28.0, 38.0, 200.0, 203.0))

    # Outer TS-105 Cassette Shell (160 x 240 x 290 mm) split into main U-body + front cover!
    shell_body = _box(-80.0, 74.0, -120.0, 120.0, 0.0, 290.0) - _box(-76.8, 76.0, -116.5, 116.5, 3.8, 256.0)
    # Grab-handle cutout at top
    shell_body = shell_body - _box(-48.0, 48.0, -56.0, 56.0, 260.0, 284.0)
    # 4 side cooling grooves
    for zc in (65.0, 105.0, 145.0, 185.0):
        shell_body = shell_body - _box(-60.0, 60.0, 117.5, 121.0, zc - 3.0, zc + 3.0)
        shell_body = shell_body - _box(-60.0, 60.0, -121.0, -117.5, zc - 3.0, zc + 3.0)
    front_lid = _box(74.0, 80.0, -120.0, 120.0, 0.0, 256.0)
    # Small XT90S exit port window on lid
    front_lid = front_lid - _box(73.0, 81.0, 50.0, 78.0, 198.0, 220.0)

    return {
        "shell_body": [shell_body],
        "front_lid": [front_lid],
        "cells_rear": cells_rear,
        "cells_front": cells_front,
        "holders": [h_rear, h_mid, h_front],
        "busbars_front": busbars_front,
        "busbars_rear": busbars_rear,
        "insulation": [formex_bot, fr4_top],
        "bms": bms_parts,
    }


def _build_diy_15s2p_eve33140() -> List[Solid]:
    """Build alternative 30-cell 15S2P EVE C33/IFR33140 (Ø33.3 x 140.8 mm) pack."""
    ys = [-88.75 + k * 35.5 for k in range(6)]
    zs = [24.0 + r * 35.5 for r in range(5)]
    solids: List[Solid] = []
    for r_idx, zc in enumerate(zs):
        for c_idx, yc in enumerate(ys):
            g_raw = c_idx // 2
            g = g_raw if (r_idx % 2 == 0) else (2 - g_raw)
            s_idx = r_idx * 3 + g + 1
            c = _x_cyl(-70.4, 70.4, yc, zc, 16.65)
            if s_idx % 2 == 1:
                c = c + _x_cyl(70.4, 72.2, yc, zc, 6.5)
            solids.append(c)
    solids.append(_honeycomb_holder_plate(-68.0, -59.0, 218.0, 4.0, 187.5, ys, zs, 16.85))
    solids.append(_honeycomb_holder_plate(59.0, 68.0, 218.0, 4.0, 187.5, ys, zs, 16.85))
    # Minimal stamped front busbars showing 1/2 weld count
    for r_idx, zc in enumerate(zs):
        for g in range(3):
            solids.append(_box(72.3, 74.1, ys[g * 2] - 8.0, ys[g * 2 + 1] + 8.0, zc - 9.0, zc + 9.0))
    return solids


def _build_cots_dropin() -> Dict[str, List[Solid]]:
    """Build COTS 48 V Drop-In Pack mounted on real Rev 2.2 TS-105B gusseted cradle."""
    cradle = robot_cad._build_battery_cradle()
    # Center cradle around X=-255, Y=0, Z=1030
    formex = _box(-332.0, -178.0, -142.0, 142.0, 1030.0, 1033.0)
    shim_l = _box(-322.0, -188.0, 74.0, 142.0, 1033.0, 1175.0) - _box(-314.0, -196.0, 82.0, 134.0, 1032.0, 1176.0)
    shim_r = _box(-322.0, -188.0, -142.0, -74.0, 1033.0, 1175.0) - _box(-314.0, -196.0, -134.0, -82.0, 1032.0, 1176.0)
    # COTS pack body (262 x 145 x 145 mm Bioenno/Amorge envelope, X=-328..-183, Y=-131..131, Z=1033..1178)
    pack = _box(-328.0, -183.0, -131.0, 131.0, 1033.0, 1178.0)
    pack = pack - _box(-280.0, -230.0, -52.0, 52.0, 1152.0, 1168.0)  # recessed carry handle
    # SB50 connector recess
    sb50 = _box(-342.0, -328.0, -32.0, -4.0, 1105.0, 1135.0)
    # Dual retention straps around pack
    strap1 = _box(-331.0, -180.0, -90.0, -74.0, 1033.0, 1181.0) - _box(-328.0, -183.0, -91.0, -73.0, 1032.0, 1178.0)
    strap2 = _box(-331.0, -180.0, 74.0, 90.0, 1033.0, 1181.0) - _box(-328.0, -183.0, 73.0, 91.0, 1032.0, 1178.0)
    # External 80A MIDI + XT90S adapter bracket (bms_4l BYPASSED!)
    adp_brkt = _box(-356.0, -328.0, 18.0, 92.0, 1085.0, 1155.0)
    adp_fuse = _box(-364.0, -356.0, 26.0, 62.0, 1102.0, 1138.0)
    adp_xt90 = _box(-366.0, -356.0, 68.0, 88.0, 1104.0, 1134.0)
    return {
        "cradle": [cradle],
        "formex": [formex],
        "shims": [shim_l, shim_r],
        "pack": [pack, sb50],
        "straps": [strap1, strap2],
        "adapter": [adp_brkt, adp_fuse, adp_xt90],
    }


def _ext_dim_h(sh: jis.JisSheet, x1: float, x2: float, y_obj: float, y_dim: float, label: str, fs: float = 4.4) -> None:
    sh.ax.plot([x1, x1], [y_obj, y_dim - 1.5], color="#333333", lw=0.3, zorder=6)
    sh.ax.plot([x2, x2], [y_obj, y_dim - 1.5], color="#333333", lw=0.3, zorder=6)
    sh.dim_h(x1, x2, y_dim, label, fs=fs)


def _ext_dim_v(sh: jis.JisSheet, y1: float, y2: float, x_obj: float, x_dim: float, label: str, fs: float = 4.4) -> None:
    sh.ax.plot([x_obj, x_dim + (1.5 if x_dim > x_obj else -1.5)], [y1, y1], color="#333333", lw=0.3, zorder=6)
    sh.ax.plot([x_obj, x_dim + (1.5 if x_dim > x_obj else -1.5)], [y2, y2], color="#333333", lw=0.3, zorder=6)
    sh.dim_v(y1, y2, x_dim, label, fs=fs)


def _build_sheet1_diy(diy: Dict[str, List[Solid]], out_png: pathlib.Path, out_svg: pathlib.Path) -> None:
    t0 = time.time()
    sh = jis.JisSheet(
        "TITANSTRIDE-H48 — DIY 15S4P 32700 BATTERY PACK ASSEMBLY & SECTION (JIS B 0001)",
        "Real Build123d B-Rep HLR · 60x 32700 (6 Ah) · ABS Honeycomb Holders · 0.2t Cu + 0.15t Ni Busbars · BMS 4L + 80 A MIDI + XT90S",
        "TS-BAT-101", PROJECT, rev="2.2", sheet_idx="1 / 2", scale="1:2 / 1:1",
    )

    import matplotlib
    matplotlib.rcParams["text.parse_math"] = False
    # Panel 1 (Left): Exploded Isometric 3D HLR along X-axis
    s_shell = jis.move_shapes(diy["shell_body"], dx=-125.0)
    s_brear = jis.move_shapes(diy["busbars_rear"], dx=-62.0)
    s_core = diy["cells_rear"] + diy["cells_front"] + diy["holders"] + diy["insulation"]
    s_bfront = jis.move_shapes(diy["busbars_front"], dx=72.0)
    s_bms = jis.move_shapes(diy["bms"], dz=66.0)
    s_lid = jis.move_shapes(diy["front_lid"], dx=165.0)
    exp_all = s_shell + s_brear + s_core + s_bfront + s_bms + s_lid
    bb_e = Compound(children=exp_all).bounding_box()
    orig_e = (float(bb_e.center().X), float(bb_e.center().Y), float(bb_e.center().Z))

    b_ex = sh.panel_box(sh.ix + 6, sh.iy + 32, 434, 342,
                        "EXPLODED ISOMETRIC 3D HLR — TS-105 DIY 15S4P 32700 PACK (60 CELLS)",
                        "X/Z Explosion · Real 32700 Cells, Honeycomb Holders, Cu-Ni Busbars, BMS 4L & 80 A MIDI")
    vdir = (1.18, -1.25, 0.62)
    iv, _ = jis.hlr_project(exp_all, vdir, (0.0, 0.0, 1.0), include_hidden=False, origin_shift=orig_e)
    tx_e = sh.draw_hlr_in_box(b_ex, iv, pad_frac=0.14, vis_lw=0.48)

    # Dashed explosion axis
    p1 = tx_e(jis.proj3((-195 - orig_e[0], 0 - orig_e[1], 100 - orig_e[2]), vdir, (0, 0, 1)))
    p2 = tx_e(jis.proj3((215 - orig_e[0], 0 - orig_e[1], 100 - orig_e[2]), vdir, (0, 0, 1)))
    sh.ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#444444", lw=0.4, ls="-.", zorder=2)

    def _bl(pt3, ox, oy, txt):
        tp = tx_e(jis.proj3((pt3[0] - orig_e[0], pt3[1] - orig_e[1], pt3[2] - orig_e[2]), vdir, (0, 0, 1)))
        sh.balloon(tp[0] + ox, tp[1] + oy, tp[0], tp[1], str(txt), r=4.6, fs=4.4)

    _bl((-185, 0, 260), -26, -18, 1)    # TS-105 Shell
    _bl((-136, 0, 140), -34, 16, 2)     # Rear 4P Busbar
    _bl((0, -86, 172), -18, -32, 3)     # 60x 32700 Cells
    _bl((65, 95, 130), 18, -42, 4)      # ABS Holders
    _bl((146, 0, 110), 22, -16, 5)      # Cu-Ni Serpentine Busbar
    _bl((0, 0, 270), 30, -24, 6)        # BMS 4L + 80A MIDI + XT90S
    _bl((244, 0, 130), 22, 26, 7)       # Front Lid

    # Panel 2 (Right-Top): Orthographic Front Busbar Face View (+X)
    b_fr = sh.panel_box(sh.ix + 446, sh.iy + 32, 359, 176,
                        "VIEW A — +X SERPENTINE BUSBAR & BALANCE TAP FACE (HLR)",
                        "Real 6×5 32700 Matrix · Core 207.0×172.5 mm · B0(−) → B15(+) · 3× NTC 103AT")
    front_solids = diy["cells_front"] + [diy["holders"][2]] + diy["busbars_front"]
    fv, _ = jis.hlr_project(front_solids, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), include_hidden=False, origin_shift=(74.0, 0.0, 93.0))
    tx_f = sh.draw_hlr_in_box(b_fr, fv, pad_frac=0.22, vis_lw=0.52)
    fxmin, fymin, fxmax, fymax = jis._poly_bbox(fv)
    _ext_dim_h(sh, tx_f((fxmin, fymax))[0], tx_f((fxmax, fymax))[0], tx_f((fxmin, fymax))[1] - 2, tx_f((fxmin, fymax))[1] - 10, "214.0 HOLDER W (207.0 CORE)")
    _ext_dim_v(sh, tx_f((fxmax, fymax))[1], tx_f((fxmax, fymin))[1], tx_f((fxmax, fymax))[0] + 2, tx_f((fxmax, fymax))[0] + 13, "178.5 H")
    # Crisp B0 / B15 & S1/S15 callouts on orthographic face
    sh.ax.text(tx_f((-86, 24 - 93))[0], tx_f((-86, 24 - 93))[1], "S1/B0", fontsize=3.8, fontweight="bold", ha="center", va="center",
               bbox=dict(boxstyle="square,pad=0.06", fc="#FFFFFF", ec="#000000", lw=0.4))
    sh.ax.text(tx_f((86, 162 - 93))[0], tx_f((86, 162 - 93))[1], "S15/B15", fontsize=3.6, fontweight="bold", ha="center", va="center",
               bbox=dict(boxstyle="square,pad=0.06", fc="#FFFFFF", ec="#000000", lw=0.4))

    # Panel 3 (Right-Mid): Real OCCT Hatched Cross-Section A-A (XZ plane @ Y=17.25, z_dir=(0,-1,0) => y_dir=+Z upright!)
    b_sec = sh.panel_box(sh.ix + 446, sh.iy + 214, 359, 160,
                         "SECTION A-A — 2-LAYER CELL STACK, BMS 4L & INSULATION (Y = +17.25)",
                         "True OpenCASCADE Planar section() Cut · Formex GK-17 · FR4/G10 · 80 A MIDI · XT90S")
    sec_solids = diy["shell_body"] + diy["front_lid"] + diy["cells_rear"] + diy["cells_front"] + diy["holders"] + diy["insulation"] + diy["bms"]
    pl_xz = Plane(origin=(0.0, 17.25, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, -1.0, 0.0))
    fa = jis.slice_section_faces(sec_solids, pl_xz)
    tx_s = sh.draw_section_in_box(b_sec, fa, pad_frac=0.22, lw=0.52)
    _ext_dim_h(sh, tx_s((-80, 290))[0], tx_s((80, 290))[0], tx_s((-80, 290))[1] - 2, tx_s((-80, 290))[1] - 8, "160.0 D")
    _ext_dim_v(sh, tx_s((80, 290))[1], tx_s((80, 0))[1], tx_s((80, 290))[0] + 2, tx_s((80, 290))[0] + 13, "290.0 H")

    # Bottom Band: Balloon Key & DIY Cost Table + Mandatory QC Notes + Title Block
    by_t = sh.iy + 382
    sh.draw_table(
        sh.ix + 6, by_t, [18, 92, 62, 164, 52, 74], "TS-105 DIY 15S4P 32700 BOM & UNIT COST (REF FX: 1,400 KRW/USD)",
        ["Bal", "Item / Subsystem", "Qty", "Specification", "USD", "KRW Est."],
        [
            ["1", "TS-105 Cassette Shell", "1", "160×240×290 mm · Grab Slot · Grooves", "3D / OEM", "Included"],
            ["2", "Rear 4P Busbars", "15", "0.2t Cu + 0.15t Pure Ni Sandwich", "$18–$30*", "25k–42k*"],
            ["3", "32700 6 Ah LiFePO4", "60", "3.2 V · 145 g · ≤8–15 mΩ · 18 A (3C)", "$210–$330", "294k–462k"],
            ["4", "ABS Honeycomb Holders", "3 set", "120 pcs Interlocking · 2 mm Gap", "$6–$12", "8k–17k"],
            ["5", "Front Serpentine Busbars", "1 set", "0.2t Cu + 0.15t Ni · B0..B15 Taps", "*incl. #2", "*incl. #2"],
            ["6", "BMS 4L + 80A MIDI + XT90S", "1 set", "BQ76952 / Daly / JK 100A + 0498080.M", "$73–$156", "102k–218k"],
            ["7", "FR4/G10 + Fish Paper + Lid", "1 set", "1.0t FR4 + 0.5t Formex GK-17 + NTC", "$20–$39", "28k–55k"],
            ["—", "TOTAL PACK (excl. Chg)", "1", "48 V / 24 Ah / 1,152 Wh (54.75 V Chg)", "$327–$567", "460k–790k"],
        ],
        row_h=6.8, fs=3.95,
    )
    sh.draw_table(
        sh.ix + 6, by_t + 68, [462], "MANDATORY DIY BUILD, WELDING & QC NOTES (JIS B 0001 / IEC 62133-2)",
        ["Safety / Quality Rule"],
        [
            ["1. OCV / IR MATCH: ΔV ≤ 10 mV, ΔIR ≤ 1.5 mΩ across all 60 cells before grouping 4P blocks (verify genuine 6,000 mAh / 145 g cells)."],
            ["2. BUSBAR RULE (≥ 50 A): NEVER use single 0.15 mm nickel-plated steel! Use 0.2 mm Copper + 0.15 mm Pure Ni sandwich; ΔT ≤ 25°C @ 60 A."],
            ["3. INSULATION: Adhesive fish paper rings on ALL 60 (+) caps + 1.0 mm FR4/G10 + 50 mm Kapton + 0.5 mm UL 94 V-0 Formex GK-17 sheet."],
            ["4. TAP CHECK: Wire B0→B15 sequentially & verify +3.2 V ± 0.05 V steps via multimeter BEFORE plugging into J_BAL_LO / J_BAL_HI."],
            ["5. FUSE & THERMAL: Install Littelfuse MIDI 498 (80 A / 70 VDC) directly at B15 (+); epoxy 3× 103AT NTC (center / edge / busbar)."],
        ],
        row_h=7.4, fs=3.9,
    )
    sh.draw_table(
        sh.ix + 474, by_t, [331], "CHARGER & ALTERNATIVE EVE 33140 NOTE",
        ["Option & Key Spec"],
        [
            ["• Charger (54.75 V 10 A 15S LFP): $50–$85 std / $90–$130 IP67"],
            ["• Total DIY w/ Charger: $377–$652 (530k–910k KRW)"],
            ["• Drop-In Alt (Sheet 2): 30× EVE 33140 (15 Ah, ≤3 mΩ AC)"],
            ["  → 15S2P = 30 Ah / 1,440 Wh · $250–$495 · 1/2 welds!"],
        ],
        row_h=7.4, fs=4.0,
    )
    sh.draw_title_block(sh.ix + 474, by_t + 44, 331, 70, status="PROTOTYPE — REAL B-REP / JIS B 0001")
    sh.save(out_png, out_svg)
    print(f"  Sheet 1 DIY Battery built in {time.time()-t0:.1f}s")


def _build_sheet2_cots(diy: Dict[str, List[Solid]], eve: List[Solid], cots: Dict[str, List[Solid]],
                       out_png: pathlib.Path, out_svg: pathlib.Path) -> None:
    t0 = time.time()
    sh = jis.JisSheet(
        "TITANSTRIDE-H48 — COTS DROP-IN ADAPTER, 15S2P EVE 33140 ALT & PRICING (JIS B 0001)",
        "Real Build123d B-Rep HLR · TS-105B Gusseted Cradle · Dual-BMS Bypass · 15S vs 16S Regen Chopper Calibration",
        "TS-BAT-102", PROJECT, rev="2.2", sheet_idx="2 / 2", scale="1:3 / 1:2",
    )

    # Panel 1 (Left): Exploded Isometric 3D HLR of COTS Drop-In Pack on Real TS-105B Cradle
    c_cradle = cots["cradle"]
    c_formex = jis.move_shapes(cots["formex"], dz=26.0)
    c_shims = jis.move_shapes(cots["shims"], dz=56.0)
    c_pack = jis.move_shapes(cots["pack"], dz=82.0)
    c_straps = jis.move_shapes(cots["straps"], dz=116.0)
    c_adp = jis.move_shapes(cots["adapter"], dx=-48.0, dz=82.0)
    exp_c = c_cradle + c_formex + c_shims + c_pack + c_straps + c_adp
    bb_c = Compound(children=exp_c).bounding_box()
    orig_c = (float(bb_c.center().X), float(bb_c.center().Y), float(bb_c.center().Z))

    b_c = sh.panel_box(sh.ix + 6, sh.iy + 32, 434, 336,
                       "EXPLODED 3D HLR — COTS DROP-IN ON TS-105B GUSSETED CRADLE",
                       "Real Rev 2.2 TS-105B + Formex GK-17 + EPDM Shims + External 80 A MIDI + Dual-BMS Bypass")
    vdir = (1.15, -1.25, 0.60)
    vc, _ = jis.hlr_project(exp_c, vdir, (0.0, 0.0, 1.0), include_hidden=False, origin_shift=orig_c)
    tx_c = sh.draw_hlr_in_box(b_c, vc, pad_frac=0.16, vis_lw=0.52)

    def _blc(pt3, ox, oy, txt):
        tp = tx_c(jis.proj3((pt3[0] - orig_c[0], pt3[1] - orig_c[1], pt3[2] - orig_c[2]), vdir, (0, 0, 1)))
        sh.balloon(tp[0] + ox, tp[1] + oy, tp[0], tp[1], str(txt), r=4.6, fs=4.4)

    _blc((-255, 0, 1020), -28, 30, 1)      # TS-105B Cradle
    _blc((-255, -110, 1058), 32, 22, 2)    # Formex GK-17
    _blc((-255, 110, 1150), 34, -18, 3)    # PA12-CF / EPDM Shims
    _blc((-255, 0, 1210), -22, -26, 4)     # COTS 48V Pack
    _blc((-255, -82, 1296), 24, -22, 5)    # Dual Retention Straps
    _blc((-395, 55, 1200), -30, 0, 6)      # Ext 80A MIDI + XT90S Adapter

    # Panel 2 (Right-Top): Side-by-side 3D HLR of 15S4P 32700 vs 15S2P EVE 33140 Core
    b_cmp = sh.panel_box(sh.ix + 446, sh.iy + 32, 359, 336,
                         "REAL 3D HLR CORE COMPARISON — 15S4P 32700  vs  15S2P EVE 33140",
                         "Both Cores Fit Exact TS-105 160×240×290 mm Envelope · EVE 33140 Uses 1/2 Welds!")
    core_32700 = diy["cells_rear"] + diy["cells_front"] + diy["holders"] + diy["busbars_front"]
    s_32 = jis.move_shapes(core_32700, dy=-135.0)
    s_eve = jis.move_shapes(eve, dy=135.0)
    both = s_32 + s_eve
    bb_b = Compound(children=both).bounding_box()
    orig_b = (float(bb_b.center().X), float(bb_b.center().Y), float(bb_b.center().Z))
    vb, _ = jis.hlr_project(both, (1.20, -1.05, 0.52), (0.0, 0.0, 1.0), include_hidden=False, origin_shift=orig_b)
    tx_b = sh.draw_hlr_in_box(b_cmp, vb, pad_frac=0.16, vis_lw=0.48)
    # Clean crisp subtitles under each core
    p_l = tx_b(jis.proj3((0 - orig_b[0], -135 - orig_b[1], -12 - orig_b[2]), (1.20, -1.05, 0.52), (0, 0, 1)))
    p_r = tx_b(jis.proj3((0 - orig_b[0], 135 - orig_b[1], -12 - orig_b[2]), (1.20, -1.05, 0.52), (0, 0, 1)))
    sh.ax.text(p_l[0], b_cmp[1] + 22, "32700 · 15S4P (60 Cells)\n24 Ah / 1,152 Wh · 72 A Cont",
               fontsize=4.2, fontweight="bold", ha="center", va="center",
               bbox=dict(boxstyle="square,pad=0.2", fc="#FFFFFF", ec="#000000", lw=0.4))
    sh.ax.text(p_r[0], b_cmp[1] + 22, "EVE 33140 · 15S2P (30 Cells)\n30 Ah / 1,440 Wh · <=3 mΩ AC",
               fontsize=4.2, fontweight="bold", ha="center", va="center",
               bbox=dict(boxstyle="square,pad=0.2", fc="#FFFFFF", ec="#000000", lw=0.4))

    # Bottom Band: Full Spec & Price Matrix + 15S/16S Chopper Rules + Title Block
    by_t = sh.iy + 376
    sh.draw_table(
        sh.ix + 6, by_t, [104, 68, 48, 52, 42, 76, 72], "CELL & COTS PACK SPEC / MARKET PRICE MATRIX (FX: 1,400 KRW/USD)",
        ["Option / Model", "Config / Chem", "Energy", "Cont / Pk A", "Mass", "USD / KRW Est.", "Fit / Verdict"],
        [
            ["DIY 15S4P 32700 (OEM)", "60× 6 Ah LFP", "1,152 Wh", "72 / 120 A", "10.9 kg", "$327–567 / 460–790k", "PRIMARY FIT"],
            ["DIY 15S2P EVE 33140", "30× 15 Ah LFP", "1,440 Wh", "30 / 90 A*", "9.8 kg", "$250–495 / 350–690k", "BEST ALT (1/2W)"],
            ["COTS Amorge 48V 24Ah", "15S/16S LFP", "1,152 Wh", "60–80 A", "10–12 kg", "$300–650 / 420–910k", "BEST COTS 80A"],
            ["COTS Bioenno BLF-4820A", "16S LFP Ready", "960 Wh", "20 / 40 A", "9.5 kg", "$446–470 / 624–658k", "BENCH ONLY!"],
            ["COTS BatterySpace 20Ah", "LFP + Charger", "960 Wh", "30–50 A", "11.0 kg", "$800–950 / 1.12–1.33M", "IND. TURNKEY"],
            ["COTS UPP 48V 24Ah", "13S 21700 NMC", "1,152 Wh", "60–80 A", "5.8 kg", "$380–520 / 532–728k", "PROTO (THERM)"],
        ],
        row_h=6.8, fs=3.85,
    )
    sh.draw_table(
        sh.ix + 6, by_t + 54, [462], "CRITICAL COTS INTEGRATION: DUAL-BMS BYPASS & 15S vs 16S CHOPPER CALIBRATION",
        ["Mandatory Integration Rule"],
        [
            ["1. DUAL-BMS BYPASS: When using a COTS pack w/ internal Smart BMS, BYPASS titanstride_h48_bms_4l; wire SB50/XT90S -> Ext. 80 A MIDI -> Hub 8L."],
            ["2. 15S LiFePO4 (48.0 V nom / 54.75 V max): Keep Hub 8L active regen chopper TLV431 threshold at 56.4 V ON / 54.9 V OFF (default)."],
            ["3. 16S LiFePO4 (51.2 V nom / 58.40 V max): RAISE Hub 8L regen chopper TLV431 divider to 59.5 V ON / 58.0 V OFF (else constant dump heat!)."],
            ["4. CURRENT RATING: Consumer 20 A packs (e.g. Bioenno BLF-4820A) trip OCP on 150 kg peak gait — bench / unloaded test only."],
            ["5. MECHANICAL KEY: [1] TS-105B Cradle [2] Formex GK-17 [3] EPDM/PA12 Shims [4] COTS Pack [5] Straps [6] Ext. 80A MIDI+XT90S."],
            ["6. *EVE 33140: 15 A (1C) std cont / 45 A (3C, ≤10 s) per cell -> 2P = 30 A std cont / 90 A peak. Verify UN38.3 / IEC 62133-2 for shipping."],
        ],
        row_h=7.6, fs=3.85,
    )
    sh.draw_table(
        sh.ix + 474, by_t, [331], "HIGH-RATE REFERENCE CELLS (RETAIL USD)",
        ["Cell / Chemistry / Cont. Current / Price"],
        [
            ["• A123 ANR26650M1B: LFP 2.5 Ah · 50 A cont · $5.50–$7.00"],
            ["• Molicel P45B (21700): NMC 4.5 Ah · 45 A cont · $5.50–$8.00"],
            ["• 32700 6 Ah (Bulk): LFP · 18 A (3C) · $3.50–$5.50 / cell"],
            ["• EVE 33140 15 Ah (Retail): LFP · ≤3 mΩ · $5.00–$9.00 / cell"],
        ],
        row_h=7.4, fs=3.95,
    )
    sh.draw_title_block(sh.ix + 474, by_t + 44, 331, 70, status="PROTOTYPE — REAL B-REP / JIS B 0001")
    sh.save(out_png, out_svg)
    print(f"  Sheet 2 COTS/EVE built in {time.time()-t0:.1f}s")


def main() -> int:
    t0 = time.time()
    import matplotlib
    matplotlib.rcParams["text.parse_math"] = False
    print("Building real Build123d B-Rep battery assemblies...", flush=True)
    diy = _build_diy_15s4p_32700()
    eve = _build_diy_15s2p_eve33140()
    cots = _build_cots_dropin()

    # Export real .step CAD assemblies
    diy_all = [s for grp in diy.values() for s in grp]
    cots_all = [s for grp in cots.values() for s in grp]
    step_diy = OUT_DIR / "TS_105_DIY_15S4P_BatteryPack.step"
    step_eve = OUT_DIR / "TS_105_DIY_15S2P_EVE33140_Alt.step"
    step_cots = OUT_DIR / "TS_105_COTS_DropIn_Adapter.step"
    export_step(Compound(children=diy_all), str(step_diy))
    export_step(Compound(children=eve), str(step_eve))
    export_step(Compound(children=cots_all), str(step_cots))
    print(f"  Exported STEPs: DIY={step_diy.stat().st_size/1024:.1f} KB | "
          f"EVE={step_eve.stat().st_size/1024:.1f} KB | COTS={step_cots.stat().st_size/1024:.1f} KB", flush=True)

    # Render genuine JIS B 0001 / ISO 128 monochrome A1 sheets
    s1 = OUT_DIR / "TitanStride_H48_Battery_Assembly_and_Wiring_Guide.png"
    s2 = OUT_DIR / "TS_BAT02_COTS_DropIn_And_Cost_Matrix.png"
    _build_sheet1_diy(diy, s1, s1.with_suffix(".svg"))
    _build_sheet2_cots(diy, eve, cots, s2, s2.with_suffix(".svg"))

    # Compile 2-page PDF
    out_pdf = OUT_DIR / "TitanStride_H48_Battery_Drawing_Pack.pdf"
    imgs = [Image.open(p).convert("RGB") for p in (s1, s2)]
    imgs[0].save(out_pdf, save_all=True, append_images=imgs[1:], resolution=150, optimize=True)
    print(f"DONE in {time.time()-t0:.1f}s! Compiled PDF: {out_pdf.name} ({out_pdf.stat().st_size/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
