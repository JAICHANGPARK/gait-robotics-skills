#!/usr/bin/env python3
"""
Genuine OpenCASCADE (build123d) 3D B-Rep CAD (.STEP/.STL) + JIS B 0001 / ISO 128
Engineering Drawings for Physical Buttons, E-Stop, Handheld Remote & Smart Crutch Pod.

Runs via:
  uv run --with build123d --with shapely --with matplotlib --with pillow python \
    skills/gait-robot-technical-drawings/scripts/occt_hmi_remote_button_drawings.py --preset all

Outputs:
  EXO-12DOF (EXO-HMI-701, Rev 5.1):
    - HMI-701A: Tier 1 Backpack Physical Control Panel (128x58x26 mm, 5 keys + Ø40 E-Stop w/ Ø56 guard + 3 LEDs + J_HMI_PANEL/J_ESTOP)
    - HMI-701B: Tier 2A Handheld Therapist/Patient Remote (114x44x19 mm, 6 keys + side LOCK + USB-C + lanyard)
    - HMI-701C: Tier 2B Snap-On Smart Crutch Pod CrutchUI-2L (76x44x34 mm, Ø22 hinged split-clamp + 4 thumb keys + 3 LEDs + J_UI)
  GaitLite-W1 (GW1-HMI-701, Rev 5.1):
    - GW1-HMI-701A: Tier 1 Front-Right Waist Wing HMI Pod LW_107B (74x34x18 mm, 4 keys + STOP + 3 LEDs + J_HMI_PANEL)
    - GW1-HMI-701B: Tier 2 Pocket/Lanyard BLE 6.0 Remote Fob (86x38x15 mm, 4 keys + side LOCK + USB-C + lanyard)
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import warnings
from typing import Dict, List, Sequence, Tuple

warnings.filterwarnings("ignore", category=DeprecationWarning)

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

_MISSING_DEP: ImportError | None = None
try:
    import build123d as b3d
    from build123d import (
        Align,
        Box,
        Compound,
        Cylinder,
        Location,
        Plane,
        Solid,
        export_step,
        export_stl,
        fillet,
    )

    import occt_jis_assembly_and_fab_drawings as jis
except ImportError as _exc:
    _MISSING_DEP = _exc

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ASSETS_DIR = REPO_ROOT / "assets"

EXO_HMI_CAD = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/hmi_remote"
EXO_DWG_DIR = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/drawings"
GW1_HMI_CAD = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad/hmi_remote"
GW1_DWG_DIR = REPO_ROOT / "samples/gaitlite-w1-daily-wearable/cad/drawings"


def _label(solid: Solid, name: str) -> Solid:
    solid.label = name
    return solid


def _rounded_box(w: float, d: float, h: float, r: float = 3.0) -> Solid:
    bx = Box(w, d, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    v_edges = bx.edges().filter_by(b3d.Axis.Z)
    return fillet(v_edges, radius=min(r, w * 0.25, d * 0.25))


def _hollow_enclosure(w: float, d: float, h: float, wall: float = 2.4, r: float = 4.0) -> Solid:
    outer = _rounded_box(w, d, h, r=r)
    inner = Location((0, 0, wall)) * _rounded_box(w - 2 * wall, d - 2 * wall, h - 2 * wall, r=max(1.2, r - wall))
    shell = outer - inner
    # IP54 perimeter O-ring groove on rear parting face
    og_out = Location((0, 0, 0.0)) * _rounded_box(w - 1.2, d - 1.2, 1.0, r=max(1.0, r - 0.6))
    og_in = Location((0, 0, -0.1)) * _rounded_box(w - 3.6, d - 3.6, 1.2, r=max(0.8, r - 1.8))
    return shell - (og_out - og_in)


def _silicone_key(r: float = 4.6, h: float = 3.2) -> Solid:
    base = Cylinder(r + 1.1, 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    dome = Location((0, 0, 1.0)) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    top = dome.edges().sort_by(b3d.Axis.Z)[-1:]
    try:
        dome = fillet(top, radius=min(1.1, r * 0.25))
    except Exception:
        pass
    return base + dome


def _pcb_slab(w: float, d: float, z: float, t: float = 1.6) -> Solid:
    return Location((0, 0, z)) * Box(w, d, t, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _m25_bosses(xs: Sequence[float], ys: Sequence[float], z: float = 2.4, h: float = 7.0) -> List[Solid]:
    out: List[Solid] = []
    for x in xs:
        for y in ys:
            boss = Location((x, y, z)) * (
                Cylinder(3.1, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
                - Cylinder(1.6, h + 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
            out.append(boss)
    return out


# =============================================================================
# 1. EXO-12DOF Physical HMI Assemblies (Rev 5.1)
# =============================================================================

def build_exo_backpack_panel() -> List[Solid]:
    """HMI-701A: Tier 1 Backpack Physical Control Panel (128x58x26 mm)."""
    W, D, H = 128.0, 58.0, 18.0
    shell = _hollow_enclosure(W, D, H, wall=2.4, r=5.0)
    # 4x M2.5 mounting ears
    for sx in (-1, 1):
        for sy in (-1, 1):
            ear = Location((sx * (W * 0.5 + 3.0), sy * (D * 0.34), 0.0)) * (
                Cylinder(5.5, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
                - Cylinder(1.45, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
            )
            shell = shell + ear

    # Recessed keypad bezel on left half
    bezel = Location((-22.0, -3.0, H - 0.1)) * _rounded_box(70.0, 34.0, 2.2, r=3.5)
    pocket = Location((-22.0, -3.0, H - 0.8)) * _rounded_box(64.0, 28.0, 3.2, r=2.5)
    shell = (shell + bezel) - pocket

    # E-Stop Ø56 mm guard collar on right side (+X = 36)
    estop_x = 34.0
    collar_out = Location((estop_x, 0.0, H - 0.2)) * Cylinder(28.0, 13.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    collar_in = Location((estop_x, 0.0, H - 1.0)) * Cylinder(24.2, 15.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    shell = shell + (collar_out - collar_in)

    # Rear connector gland cutouts (J_HMI_PANEL 8P + J_ESTOP 2P NC)
    gland_hmi = Location((-38.0, -D * 0.5 - 3.5, 7.5)) * b3d.Rotation(90, 0, 0) * (
        Cylinder(5.2, 7.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(3.1, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )
    gland_es = Location((34.0, -D * 0.5 - 3.5, 7.5)) * b3d.Rotation(90, 0, 0) * (
        Cylinder(5.6, 7.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(3.5, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )

    parts: List[Solid] = [_label(shell, "EXO_HMI701A_Shell_PCABS_UL94V0")]
    parts.append(_label(gland_hmi, "EXO_HMI701A_Gland_J_HMI_PANEL_8P"))
    parts.append(_label(gland_es, "EXO_HMI701A_Gland_J_ESTOP_2P_NC"))

    # E-Stop Ø40 mm mushroom button
    stem = Location((estop_x, 0.0, H - 1.0)) * Cylinder(9.5, 9.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cap = Location((estop_x, 0.0, H + 7.2)) * Cylinder(20.0, 7.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    try:
        cap = fillet(cap.edges().sort_by(b3d.Axis.Z)[-1:], radius=2.2)
    except Exception:
        pass
    parts.append(_label(stem + cap, "EXO_HMI701A_EStop_Mushroom_40mm"))

    # 5x silicone keys: PWR, STAND, WALK, SIT, PAUSE
    for name, kx, ky in [
        ("PWR", -46.0, 4.0),
        ("STAND", -34.0, 4.0),
        ("WALK", -22.0, 4.0),
        ("SIT", -10.0, 4.0),
        ("PAUSE", 2.0, 4.0),
    ]:
        parts.append(_label(Location((kx, ky, H - 0.6)) * _silicone_key(4.6, 3.2), f"EXO_HMI701A_Key_{name}"))

    # 3x LED light-pipes (PWR / STAT / FLT)
    for name, lx in [("PWR", -34.0), ("STAT", -22.0), ("FLT", -10.0)]:
        lp = Location((lx, -10.5, H - 0.8)) * Cylinder(2.2, 2.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
        parts.append(_label(lp, f"EXO_HMI701A_LED_{name}"))

    # Internal keypad PCB (96x42x1.6 mm) + brass standoffs
    parts.append(_label(_pcb_slab(96.0, 42.0, z=9.4, t=1.6), "EXO_HMI701A_PCB_Keypad_FR4"))
    for idx, bs in enumerate(_m25_bosses((-43.0, 43.0), (-16.0, 16.0), z=2.4, h=7.0), 1):
        parts.append(_label(bs, f"EXO_HMI701A_Boss_M25_{idx}"))
    return parts


def build_exo_handheld_remote() -> List[Solid]:
    """HMI-701B: Tier 2A Handheld Therapist/Patient Remote (114x44x19 mm)."""
    W, D, H = 44.0, 114.0, 19.0
    shell = _hollow_enclosure(W, D, H, wall=2.2, r=8.0)
    # Lanyard loop at bottom (-Y)
    loop = Location((0.0, -D * 0.5 - 3.5, 9.5)) * (
        Cylinder(7.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(3.6, 6.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )
    shell = shell + loop
    # USB-C port cutout at bottom edge
    usbc = Location((0.0, -D * 0.5 + 1.0, 5.0)) * Box(9.4, 5.0, 3.6, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    shell = shell - usbc

    parts: List[Solid] = [_label(shell, "EXO_HMI701B_Shell_HandRemote")]
    # 6 recessed buttons (STAND, WALK, SIT, PAUSE, ASSIST+, ASSIST-)
    for name, bx, by in [
        ("STAND", -9.5, 32.0), ("WALK", 9.5, 32.0),
        ("SIT", -9.5, 10.0), ("PAUSE", 9.5, 10.0),
        ("ASSIST_UP", -9.5, -14.0), ("ASSIST_DN", 9.5, -14.0),
    ]:
        parts.append(_label(Location((bx, by, H - 0.5)) * _silicone_key(5.0, 2.8), f"EXO_HMI701B_Key_{name}"))

    # Side slide LOCK switch on +X edge
    lock_sw = Location((W * 0.5 + 0.8, 22.0, 9.5)) * _rounded_box(3.8, 13.0, 6.2, r=1.2)
    parts.append(_label(lock_sw, "EXO_HMI701B_SlideLock_SW"))

    # Status LEDs
    for name, lx in [("BLE", -7.0), ("LOCK", 0.0), ("BAT", 7.0)]:
        parts.append(_label(Location((lx, 46.0, H - 0.6)) * Cylinder(1.8, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)), f"EXO_HMI701B_LED_{name}"))

    # Internal LiPo 1200 mAh + nRF54L15 Remote PCB
    parts.append(_label(_pcb_slab(34.0, 94.0, z=10.5, t=1.6), "EXO_HMI701B_PCB_nRF54L15"))
    parts.append(_label(Location((0.0, -4.0, 3.0)) * Box(30.0, 56.0, 6.5, align=(Align.CENTER, Align.CENTER, Align.MIN)), "EXO_HMI701B_LiPo_1200mAh"))
    return parts


def build_exo_crutch_pod() -> List[Solid]:
    """HMI-701C: Tier 2B Snap-On Smart Crutch Pod CrutchUI-2L (76x44x34 mm, Ø22 clamp)."""
    W, D, H = 76.0, 44.0, 18.0
    shell = _hollow_enclosure(W, D, H, wall=2.2, r=5.0)
    # Hinged Ø22 mm crutch-tube split clamp underneath (-Z)
    clamp_outer = Location((0.0, 0.0, -11.0)) * b3d.Rotation(0, 90, 0) * Cylinder(15.5, 42.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    clamp_bore = Location((0.0, 0.0, -11.0)) * b3d.Rotation(0, 90, 0) * Cylinder(11.1, 46.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    clamp_slit = Location((0.0, 0.0, -24.5)) * Box(46.0, 2.6, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    clamp_ears = Location((0.0, 0.0, -21.5)) * Box(42.0, 15.0, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    clamp = (clamp_outer + clamp_ears) - clamp_bore - clamp_slit
    # M3 clamp bolt bores
    for bx in (-13.0, 13.0):
        clamp = clamp - (Location((bx, 0.0, -21.5)) * b3d.Rotation(90, 0, 0) * Cylinder(1.7, 20.0, align=(Align.CENTER, Align.CENTER, Align.CENTER)))
    # J_UI 4P cable boot on -X end
    boot = Location((-W * 0.5 - 4.0, 0.0, 8.5)) * b3d.Rotation(0, 90, 0) * (
        Cylinder(4.8, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(2.8, 9.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )

    parts: List[Solid] = [
        _label(shell, "EXO_HMI701C_Shell_CrutchUI2L"),
        _label(clamp, "EXO_HMI701C_Clamp_D22_Split"),
        _label(boot, "EXO_HMI701C_Boot_J_UI_RS485"),
    ]
    # 4 thumb keys (STAND, WALK, SIT, PAUSE)
    for name, kx in [("STAND", -21.0), ("WALK", -7.0), ("SIT", 7.0), ("PAUSE", 21.0)]:
        parts.append(_label(Location((kx, 4.0, H - 0.5)) * _silicone_key(4.6, 3.0), f"EXO_HMI701C_Key_{name}"))
    # 3 LEDs
    for name, lx in [("PWR", -14.0), ("MODE", 0.0), ("WARN", 14.0)]:
        parts.append(_label(Location((lx, -10.5, H - 0.6)) * Cylinder(1.9, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)), f"EXO_HMI701C_LED_{name}"))
    # Internal CrutchUI-2L PCB (68x36x1.6 mm)
    parts.append(_label(_pcb_slab(68.0, 36.0, z=9.2, t=1.6), "EXO_HMI701C_PCB_CrutchUI_2L"))
    return parts


# =============================================================================
# 2. GaitLite-W1 Physical HMI Assemblies (Rev 5.1)
# =============================================================================

def build_gw1_waist_pod() -> List[Solid]:
    """GW1-HMI-701A: Tier 1 Front-Right Waist Wing Physical HMI Pod (LW_107B, 74x34x18 mm)."""
    W, D, H = 74.0, 34.0, 18.0
    shell = _hollow_enclosure(W, D, H, wall=2.0, r=5.0)
    # Recessed red STOP key guard wall on right
    guard = Location((24.5, 0.0, H - 0.1)) * (
        Cylinder(10.5, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        - Cylinder(7.8, 5.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    )
    boot = Location((-W * 0.5 - 3.2, 0.0, 7.5)) * b3d.Rotation(0, 90, 0) * (
        Cylinder(4.4, 6.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(2.5, 7.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )
    parts: List[Solid] = [
        _label(shell + guard, "GW1_HMI701A_Shell_LW107B_Pod"),
        _label(boot, "GW1_HMI701A_Boot_J_HMI_PANEL_6P"),
    ]
    for name, kx in [("PWR", -24.0), ("MODE", -11.0), ("UP", 2.0), ("DN", 13.0)]:
        parts.append(_label(Location((kx, 3.0, H - 0.5)) * _silicone_key(3.9, 2.6), f"GW1_HMI701A_Key_{name}"))
    # Recessed red STOP button
    parts.append(_label(Location((24.5, 0.0, H - 0.4)) * _silicone_key(6.2, 3.6), "GW1_HMI701A_Key_STOP_Red"))
    for name, lx in [("PWR", -18.0), ("STAT", -5.0), ("FLT", 8.0)]:
        parts.append(_label(Location((lx, -8.5, H - 0.6)) * Cylinder(1.7, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)), f"GW1_HMI701A_LED_{name}"))
    parts.append(_label(_pcb_slab(66.0, 26.0, z=9.0, t=1.6), "GW1_HMI701A_PCB_WaistHMI"))
    return parts


def build_gw1_remote_fob() -> List[Solid]:
    """GW1-HMI-701B: Tier 2 Pocket/Lanyard BLE 6.0 Remote Fob (86x38x15 mm, 42 g)."""
    W, D, H = 38.0, 86.0, 15.0
    shell = _hollow_enclosure(W, D, H, wall=1.9, r=9.0)
    loop = Location((0.0, -D * 0.5 - 3.0, 7.5)) * (
        Cylinder(6.0, 4.2, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(3.2, 5.2, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    )
    usbc = Location((0.0, -D * 0.5 + 1.0, 4.2)) * Box(9.4, 4.8, 3.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    shell = (shell + loop) - usbc
    parts: List[Solid] = [_label(shell, "GW1_HMI701B_Shell_RemoteFob")]
    for name, bx, by in [("MODE", -8.0, 20.0), ("PAUSE", 8.0, 20.0), ("ASSIST_UP", -8.0, -2.0), ("ASSIST_DN", 8.0, -2.0)]:
        parts.append(_label(Location((bx, by, H - 0.4)) * _silicone_key(4.6, 2.4), f"GW1_HMI701B_Key_{name}"))
    parts.append(_label(Location((W * 0.5 + 0.7, 14.0, 7.5)) * _rounded_box(3.4, 11.0, 5.2, r=1.0), "GW1_HMI701B_SlideLock_SW"))
    parts.append(_label(Location((0.0, 34.0, H - 0.5)) * Cylinder(1.7, 1.8, align=(Align.CENTER, Align.CENTER, Align.MIN)), "GW1_HMI701B_LED_BLE"))
    parts.append(_label(_pcb_slab(28.0, 68.0, z=8.0, t=1.6), "GW1_HMI701B_PCB_BLE60"))
    parts.append(_label(Location((0.0, -6.0, 2.4)) * Box(24.0, 40.0, 4.8, align=(Align.CENTER, Align.CENTER, Align.MIN)), "GW1_HMI701B_LiPo_500mAh"))
    return parts


# =============================================================================
# 3. Export STEP / STL & Render Monochrome A1 JIS B 0001 Sheets
# =============================================================================

def _export_pack(parts: Sequence[Solid], out_dir: pathlib.Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    comp = Compound(children=list(parts))
    export_step(comp, str(out_dir / f"{stem}.step"))
    export_stl(comp, str(out_dir / f"{stem}.stl"))


def _draw_unit_column(
    sh: jis.JisSheet,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    parts: Sequence[Solid],
    sec_plane: Plane,
    sec_label: str,
    balloons: Sequence[Tuple[float, float, float, float, str]],
) -> None:
    inner = sh.panel_box(x, y, w, h, title, subtitle)
    ix, iy, iw, ih = inner
    # Upper row: Iso HLR (left 58%) + Front/Side stacked (right 42%)
    top_h = ih * 0.56
    sec_h = ih - top_h - 3.0
    iso_box = (ix, iy, iw * 0.57, top_h)
    fr_box = (ix + iw * 0.59, iy, iw * 0.41, top_h * 0.50)
    sd_box = (ix + iw * 0.59, iy + top_h * 0.52, iw * 0.41, top_h * 0.48)
    sec_box = (ix, iy + top_h + 3.0, iw, sec_h)

    dx, dy, dz = jis.bbox_dims(parts)
    vis_iso, hid_iso = jis.hlr_project(parts, (1.0, -1.15, 0.92), (0.0, 0.0, 1.0), include_hidden=False)
    sh.draw_hlr_in_box(iso_box, vis_iso, hid_iso, pad_frac=0.14, vis_lw=0.68)
    sh.ax.text(iso_box[0] + 2.5, iso_box[1] + 3.5, f"ISO (ENV: {dx:.1f} × {dy:.1f} × {dz:.1f} mm)", fontsize=4.3, fontweight="bold", family="DejaVu Sans", zorder=8)

    # Balloons anchored inside iso box
    bx0, by0, bw0, bh0 = iso_box
    for bx_f, by_f, tx_f, ty_f, num in balloons:
        sh.balloon(bx0 + bw0 * bx_f, by0 + bh0 * by_f, bx0 + bw0 * tx_f, by0 + bh0 * ty_f, num, r=4.2, fs=4.4)

    vis_fr, _ = jis.hlr_project(parts, (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), include_hidden=False)
    sh.draw_hlr_in_box(fr_box, vis_fr, (), pad_frac=0.18, vis_lw=0.58)
    sh.ax.text(fr_box[0] + 2.0, fr_box[1] + 3.2, f"TOP ({dx:.1f} × {dy:.1f})", fontsize=4.0, fontweight="bold", family="DejaVu Sans", zorder=8)

    vis_sd, _ = jis.hlr_project(parts, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), include_hidden=False)
    sh.draw_hlr_in_box(sd_box, vis_sd, (), pad_frac=0.18, vis_lw=0.58)
    sh.ax.text(sd_box[0] + 2.0, sd_box[1] + 3.2, f"SIDE (H={dz:.1f} mm)", fontsize=4.0, fontweight="bold", family="DejaVu Sans", zorder=8)

    # Real build123d.section() hatched cut
    sh.ax.add_patch(jis.Rectangle((sec_box[0], sec_box[1]), sec_box[2], sec_box[3], fill=False, ec="#888888", lw=0.45, ls="--", zorder=2))
    faces = jis.slice_section_faces(parts, sec_plane)
    if faces:
        sh.draw_section_in_box(sec_box, faces, pad_frac=0.18, lw=0.58)
    else:
        sh.draw_hlr_in_box(sec_box, vis_sd, (), pad_frac=0.18, vis_lw=0.55)
    sh.ax.text(sec_box[0] + 2.5, sec_box[1] + 3.5, sec_label, fontsize=4.3, fontweight="bold", family="DejaVu Sans", zorder=8)


def build_exo_hmi_sheet() -> None:
    print("[EXO-HMI-701] Building real 3D B-Rep HMI / Remote / CrutchUI-2L assemblies...")
    p_bp = build_exo_backpack_panel()
    p_rm = build_exo_handheld_remote()
    p_cr = build_exo_crutch_pod()
    _export_pack(p_bp, EXO_HMI_CAD, "EXO_HMI701A_Backpack_Control_Panel")
    _export_pack(p_rm, EXO_HMI_CAD, "EXO_HMI701B_Handheld_Remote")
    _export_pack(p_cr, EXO_HMI_CAD, "EXO_HMI701C_CrutchUI2L_Pod")

    sh = jis.JisSheet(
        title="12-DOF SCI EXO — PHYSICAL HMI BUTTONS, E-STOP, REMOTE & CRUTCHUI-2L (EXO-HMI-701)",
        subtitle="Rev 5.1 Real OpenCASCADE 3D B-Rep HLR & Hatched Sections · Tier-1 J_HMI_PANEL (8P) · Tier-2A BLE Handheld Remote · Tier-2B Ø22 CrutchUI-2L (5V RS-485)",
        dwg_no="EXO-HMI-701",
        project="12-DOF COMPLETE-SCI CLINICAL EXOSKELETON",
        rev="5.1",
        sheet_idx="HMI 1/1",
        scale="NTS",
    )
    _draw_unit_column(
        sh, 22, 48, 266, 392,
        "1. TIER-1 BACKPACK CONTROL PANEL (HMI-701A)",
        "J_HMI_PANEL 8P + J_ESTOP 2P NC · Ø40 E-Stop w/ Ø56 Guard · 5 Silicone Keys",
        p_bp,
        Plane(origin=(0.0, 4.0, 0.0), z_dir=(0.0, -1.0, 0.0)),
        "SECTION A–A (REAL XZ @ Y=4): 2.4 mm Shell · Ø56 Guard · Keys · PCB",
        [(0.18, 0.24, 0.36, 0.42, "1"), (0.78, 0.16, 0.65, 0.34, "2"), (0.14, 0.72, 0.30, 0.64, "3")],
    )
    _draw_unit_column(
        sh, 294, 48, 260, 392,
        "2. TIER-2A HANDHELD REMOTE (HMI-701B)",
        "BLE 6.0 UI Only (Zero-Control-Loop) · 6 Keys · Side LOCK · USB-C · 1200mAh",
        p_rm,
        Plane(origin=(9.5, 0.0, 0.0), z_dir=(1.0, 0.0, 0.0)),
        "SECTION B–B (REAL YZ @ X=9.5): LiPo 1200mAh · nRF54L15 PCB · Keys",
        [(0.20, 0.28, 0.36, 0.40, "4"), (0.82, 0.36, 0.66, 0.44, "5"), (0.22, 0.80, 0.40, 0.72, "6")],
    )
    _draw_unit_column(
        sh, 560, 48, 259, 392,
        "3. TIER-2B SMART CRUTCH POD (HMI-701C)",
        "CrutchUI-2L (59 FPs, 68×36 mm) · Ø22 Split-Clamp · 5V RS-485 J_UI",
        p_cr,
        Plane(origin=(0.0, 4.0, 0.0), z_dir=(0.0, -1.0, 0.0)),
        "SECTION C–C (REAL XZ @ Y=4): Ø22 Hinged Clamp · CrutchUI-2L PCB · Keys",
        [(0.18, 0.26, 0.34, 0.38, "7"), (0.80, 0.28, 0.64, 0.40, "8"), (0.24, 0.78, 0.42, 0.68, "9")],
    )

    bom_rows = [
        ["1", "HMI-701A", "Backpack Panel Shell + Ears", "PC/ABS UL94 V-0", "IP54 O-Ring", "J_HMI_PANEL (8P) + 4×M2.5"],
        ["2", "HMI-701A", "Ø40 E-Stop + Ø56 Guard Collar", "Red PA6 + SS Spring", "IEC 60947-5-5", "J_ESTOP 2P NC (< 2 ms HW STO)"],
        ["3", "HMI-701A", "5-Key Pad + 3 LED Pipes", "Silicone 50A + PMMA", "PWR/STAND/WALK/SIT/PAUSE", "F_PANEL GPIO (0.1 ms, Tier-1)"],
        ["4", "HMI-701B", "Handheld Remote Enclosure", "PC/ABS + TPU Overmold", "IP54 · 114×44×19 mm", "USB-C 5V Charge + Lanyard"],
        ["5", "HMI-701B", "Side Slide LOCK + 6 Keys", "POM / Silicone", "Anti-Pocket-Press", "BLE 6.0 UI Only (18 ms, Tier-2A)"],
        ["6", "HMI-701B", "1200 mAh LiPo + nRF54L15", "IEC 62133-2 Cell", "14 h Active / 30d Stby", "No 1 kHz Loop Dependency"],
        ["7", "HMI-701C", "CrutchUI-2L Snap-On Shell", "PA12-CF30 / SLS", "IP54 · 76×44×34 mm", "4 Thumb Keys + 3 LEDs"],
        ["8", "HMI-701C", "Ø22 mm Hinged Split-Clamp", "Al 6061-T6 / TPU Liner", "2×M3 + Captive Nut", "Removable (Plain Crutch OK)"],
        ["9", "HMI-701C", "CrutchUI-2L PCB + J_UI Boot", "FR4 2L (59 FPs, 0/0)", "5V_IN / RS-485 A/B", "1.2 ms Wired (Tier-2B Optional)"],
    ]
    sh.draw_table(22, 446, [14, 28, 72, 46, 52, 74], "HMI-701 PHYSICAL CONTROL PARTS & INTERFACE SCHEDULE", ["NO", "UNIT", "PART / MODULE", "MATERIAL", "RATING / SPEC", "CONNECTOR / BUS"], bom_rows, row_h=10.5, fs=4.3)
    sh.draw_table(316, 446, [34, 62, 62, 66], "TIER PRIORITY & SAFETY INTERLOCK MATRIX", ["TIER", "DEVICE", "BUS / LATENCY", "FAILOVER / INTERLOCK"], [
        ["TIER 1", "Backpack F_PANEL + E-Stop", "Direct GPIO (0.1 ms)", "Primary default · E-Stop hardwired"],
        ["TIER 2A", "Handheld Remote Fob", "BLE 6.0 UI (18 ms)", "Side LOCK switch · timeout safe"],
        ["TIER 2B", "CrutchUI-2L Pod (Opt.)", "5V RS-485 (1.2 ms)", "Unplug = Plain Crutch + Tier 1/2A"],
        ["ZERO-BLE", "1 kHz Control Telemetry", "EtherCAT / USB-C DMA", "BLE forbidden for closed-loop!"],
        ["LOCTITE", "M2.5 / M3 Brass Inserts", "NO ANAEROBIC on PC/ABS", "Loctite 222 on steel-to-brass only"],
    ], row_h=10.5, fs=4.3)
    sh.draw_title_block(548, 492, 271, 80, status="PROTOTYPE — REAL B-REP / JIS B 0001")
    sh.save(
        EXO_DWG_DIR / "EXO_HMI_Remote_Buttons_Sheet.png",
        EXO_DWG_DIR / "EXO_HMI_Remote_Buttons_Sheet.svg",
        ASSETS_DIR / "exo_hmi_remote_buttons_sheet.png",
    )


def build_gw1_hmi_sheet() -> None:
    print("[GW1-HMI-701] Building real 3D B-Rep Waist HMI Pod & BLE Remote Fob...")
    p_pod = build_gw1_waist_pod()
    p_fob = build_gw1_remote_fob()
    _export_pack(p_pod, GW1_HMI_CAD, "GW1_HMI701A_Waist_Wing_HMI_Pod")
    _export_pack(p_fob, GW1_HMI_CAD, "GW1_HMI701B_BLE_Remote_Fob")

    sh = jis.JisSheet(
        title="GAITLITE-W1 — FRONT WAIST HMI POD (LW_107B) & POCKET BLE REMOTE FOB (GW1-HMI-701)",
        subtitle="Rev 5.1 Real OpenCASCADE 3D B-Rep HLR & Hatched Sections · Tier-1 J_HMI_PANEL (6P) · Tier-2 Compact 42 g BLE 6.0 Remote w/ Side LOCK & USB-C",
        dwg_no="GW1-HMI-701",
        project="GAITLITE-W1 DAILY WEARABLE HIP ROBOT",
        rev="5.1",
        sheet_idx="HMI 1/1",
        scale="NTS",
    )
    _draw_unit_column(
        sh, 22, 48, 392, 392,
        "1. TIER-1 FRONT-RIGHT WAIST WING HMI POD (LW_107B / GW1-HMI-701A)",
        "J_HMI_PANEL 6P JST-GH · 4 Keys (PWR/MODE/UP/DN) + Recessed Red STOP · 3 LEDs",
        p_pod,
        Plane(origin=(0.0, 3.0, 0.0), z_dir=(0.0, -1.0, 0.0)),
        "SECTION A–A (REAL XZ @ Y=3): 2.0 mm Shell · STOP Guard · Domes · PCB",
        [(0.18, 0.28, 0.36, 0.42, "1"), (0.78, 0.20, 0.65, 0.38, "2"), (0.18, 0.72, 0.35, 0.60, "3")],
    )
    _draw_unit_column(
        sh, 424, 48, 395, 392,
        "2. TIER-2 POCKET / LANYARD BLE 6.0 REMOTE FOB (GW1-HMI-701B)",
        "42 g Target · 86×38×15 mm · 4 Keys + Side LOCK · USB-C · 500 mAh LiPo",
        p_fob,
        Plane(origin=(8.0, 0.0, 0.0), z_dir=(1.0, 0.0, 0.0)),
        "SECTION B–B (REAL YZ @ X=8): LiPo 500mAh · BLE 6.0 PCB · Keys · USB-C",
        [(0.20, 0.26, 0.38, 0.40, "4"), (0.82, 0.38, 0.66, 0.46, "5"), (0.24, 0.76, 0.44, 0.66, "6")],
    )

    bom_rows = [
        ["1", "GW1-HMI-701A", "LW_107B Waist Pod Shell", "PC/ABS UL94 V-0", "IP54 · 74×34×18 mm", "Snap + 2×M2.5 Brass Insert"],
        ["2", "GW1-HMI-701A", "Recessed Red STOP Guard", "PA6 / Silicone", "Anti-Bump Rim", "Dedicated Hardware Pull-Low"],
        ["3", "GW1-HMI-701A", "4-Key Pad + 3 LEDs + Boot", "Silicone 50A + PMMA", "PWR/MODE/ASSIST±", "J_HMI_PANEL 6P (0.1 ms)"],
        ["4", "GW1-HMI-701B", "Pocket Remote Shell + Loop", "PC/ABS + TPU Grip", "IP54 · 86×38×15 mm", "Lanyard Eyelet + USB-C 5V"],
        ["5", "GW1-HMI-701B", "Side Slide LOCK + 4 Keys", "POM / Silicone", "Pocket-Safe Interlock", "BLE 6.0 UI Only (18 ms)"],
        ["6", "GW1-HMI-701B", "500 mAh LiPo + BLE 6.0 PCB", "IEC 62133-2 Cell", "42 g Total Mass", "Optional — Works w/o Remote"],
    ]
    sh.draw_table(22, 446, [16, 36, 78, 52, 56, 76], "GW1-HMI-701 PARTS & CONNECTOR SCHEDULE", ["NO", "UNIT", "PART / MODULE", "MATERIAL", "RATING / SPEC", "CONNECTOR / NOTE"], bom_rows, row_h=12.0, fs=4.4)
    sh.draw_table(348, 446, [36, 62, 92], "SAFETY & USABILITY NOTES", ["ITEM", "STANDARD", "VERIFICATION NOTE"], [
        ["Primary HMI", "LW_107B F_PANEL", "Always usable with gloves / without phone app"],
        ["STOP Key", "Recessed Guard", "Prevents false stops during stair/chair contact"],
        ["BLE Remote", "UI-Only (Zero Loop)", "Loss of BLE keeps current safe GaitLite assist"],
        ["Egress", "ISO 13482", "Dual-click quick release < 10 s on waist belt"],
        ["Plastic Rule", "No Anaerobic", "NEVER apply Loctite 243/263 to PC/ABS housing"],
    ], row_h=12.0, fs=4.4)
    sh.draw_title_block(548, 492, 271, 80, status="PROTOTYPE — REAL B-REP / JIS B 0001")
    sh.save(
        GW1_DWG_DIR / "GW1_HMI_Remote_Buttons_Sheet.png",
        GW1_DWG_DIR / "GW1_HMI_Remote_Buttons_Sheet.svg",
        ASSETS_DIR / "gw1_hmi_remote_buttons_sheet.png",
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate real 3D B-Rep HMI / Remote / Button CAD & JIS B 0001 sheets")
    ap.add_argument("--preset", choices=["exo", "gaitlite", "all"], default="all")
    args = ap.parse_args()
    if _MISSING_DEP is not None:
        print(f"ERROR: Optional CAD dependency missing ({_MISSING_DEP}). Run with: uv run --with build123d --with shapely --with matplotlib --with pillow python {pathlib.Path(__file__).name}", file=sys.stderr)
        return 2
    if args.preset in ("exo", "all"):
        build_exo_hmi_sheet()
    if args.preset in ("gaitlite", "all"):
        build_gw1_hmi_sheet()
    print("DONE: HMI-701 CAD (.STEP/.STL) & JIS B 0001 sheets generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
