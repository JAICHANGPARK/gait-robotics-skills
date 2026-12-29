#!/usr/bin/env python3
"""Parametric Build123d 3D B-Rep Mated Male/Female Connector Catalog & Envelope CAD.

Exports 10 verified STEP assemblies (Board-Side Header + Mated Cable-Side Plug +
Cable Exit / Bend Clearance Envelope) for exoskeleton manufacturing & assembly lines:
  CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step
  CONN_02_JST_XH_2P_8P_mated.step
  CONN_03_Phoenix_MKDS_2P_3P_mated.step
  CONN_04_AMASS_XT60_M_XT60H_F_mated.step
  CONN_05_AMASS_XT30PW_M_XT30_F_mated.step
  CONN_06_USBC_USB4105_Plug_mated.step
  CONN_07_RJ45_ARJP11A_CAT6A_mated.step
  CONN_08_SWD_FTSH105_Shrouded_IDC10P_mated.step
  CONN_09_SWD_TC2030_IDC_NL_Pogo_mated.step
  CONN_10_Master_Connector_Mating_Catalog.step
"""
from __future__ import annotations

from pathlib import Path
from build123d import (
    Align,
    Axis,
    Box,
    Color,
    Compound,
    Cylinder,
    Location,
    export_step,
)

OUT_DIR = Path(__file__).resolve().parent


def _colored(shape, rgba, label: str):
    shape.color = Color(*rgba)
    shape.label = label
    return shape


def _jst_gh_pair(n_pins: int, pitch: float = 1.25):
    w = (n_pins - 1) * pitch + 3.25
    h = 4.05
    d_hdr = 4.25
    hdr = Box(w, d_hdr, h, align=(Align.CENTER, Align.MIN, Align.MIN))
    plug_w = (n_pins - 1) * pitch + 2.85
    plug = Box(plug_w, 4.9, 3.6, align=(Align.CENTER, Align.MIN, Align.MIN)).located(
        Location((0, d_hdr - 1.35, 0.25))
    )
    latch = Box(2.0, 2.6, 0.9, align=(Align.CENTER, Align.MIN, Align.MIN)).located(
        Location((0, d_hdr + 0.2, 3.65))
    )
    plug = plug + latch
    wires = []
    for k in range(n_pins):
        wx = (k - (n_pins - 1) / 2.0) * pitch
        wires.append(
            Cylinder(0.32, 12.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
            .rotate(Axis.X, -90)
            .located(Location((wx, d_hdr + 3.55, 2.0)))
        )
    env = wires[0]
    for w_cyl in wires[1:]:
        env = env + w_cyl
    return Compound(children=[
        _colored(hdr, (0.93, 0.91, 0.85, 1.0), f"JST_GH_{n_pins}P_Header_Male"),
        _colored(plug, (0.96, 0.96, 0.94, 1.0), f"JST_GH_{n_pins}P_GHR_Plug_Female"),
        _colored(env, (0.20, 0.55, 0.85, 0.55), f"JST_GH_{n_pins}P_Cable_Exit_12mm"),
    ])


def _jst_xh_pair(n_pins: int, pitch: float = 2.50):
    w = (n_pins - 1) * pitch + 4.9
    d_hdr = 5.75
    h_hdr = 7.0
    hdr = Box(w, d_hdr, h_hdr, align=(Align.CENTER, Align.MIN, Align.MIN))
    plug_w = (n_pins - 1) * pitch + 4.3
    plug = Box(plug_w, 7.6, 5.2, align=(Align.CENTER, Align.MIN, Align.MIN)).located(
        Location((0, d_hdr * 0.5 - 2.6, h_hdr - 1.2))
    )
    wire_env = Box(plug_w - 0.6, 5.4, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(
        Location((0, d_hdr * 0.5, h_hdr + 6.4))
    )
    return Compound(children=[
        _colored(hdr, (0.94, 0.92, 0.86, 1.0), f"JST_XH_{n_pins}P_S{n_pins}B_Header_Male"),
        _colored(plug, (0.97, 0.97, 0.95, 1.0), f"JST_XH_{n_pins}P_XHP_Plug_Female"),
        _colored(wire_env, (0.18, 0.62, 0.82, 0.55), f"JST_XH_{n_pins}P_Bend_Envelope"),
    ])


def _phoenix_mkds_pair(n_pins: int, pitch: float = 5.08, body_d: float = 9.8, body_h: float = 13.8):
    w = n_pins * pitch + 1.0
    body = Box(w, body_d, body_h, align=(Align.CENTER, Align.MIN, Align.MIN))
    ferrules = None
    wires = None
    for k in range(n_pins):
        wx = (k - (n_pins - 1) / 2.0) * pitch
        fer = Cylinder(1.15, 8.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(
            Location((wx, body_d - 2.0, 4.2))
        )
        wr = Cylinder(1.65, 16.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(
            Location((wx, body_d + 6.0, 4.2))
        )
        ferrules = fer if ferrules is None else (ferrules + fer)
        wires = wr if wires is None else (wires + wr)
    return Compound(children=[
        _colored(body, (0.08, 0.52, 0.24, 1.0), f"Phoenix_MKDS_{n_pins}P_Block"),
        _colored(ferrules, (0.82, 0.84, 0.86, 1.0), f"Phoenix_MKDS_{n_pins}P_Ferrules_AI"),
        _colored(wires, (0.90, 0.22, 0.20, 0.65), f"Phoenix_MKDS_{n_pins}P_Silicone_Leads"),
    ])


def _xt_pair(label: str, w: float, d_h: float, h_m: float, h_f: float, cable_r: float, cable_len: float):
    male = Box(w, d_h, h_m, align=(Align.CENTER, Align.CENTER, Align.MIN))
    female = Box(w - 0.2, d_h - 0.2, h_f, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(
        Location((0, 0, h_m - 3.5))
    )
    leads = (
        Cylinder(cable_r, cable_len, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((-w * 0.23, 0, h_m - 3.5 + h_f)))
        + Cylinder(cable_r, cable_len, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((w * 0.23, 0, h_m - 3.5 + h_f)))
    )
    return Compound(children=[
        _colored(male, (0.96, 0.78, 0.08, 1.0), f"{label}_Male_Board"),
        _colored(female, (0.94, 0.65, 0.04, 1.0), f"{label}_Female_Plug"),
        _colored(leads, (0.18, 0.18, 0.20, 0.75), f"{label}_Silicone_Leads"),
    ])


def _xt30_horiz_pair():
    male = Box(10.2, 13.8, 5.2, align=(Align.CENTER, Align.MIN, Align.MIN))
    female = Box(10.0, 12.6, 5.0, align=(Align.CENTER, Align.MIN, Align.MIN)).located(Location((0, 9.8, 0.1)))
    leads = (
        Cylinder(1.6, 18.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(Location((-2.5, 22.4, 2.6)))
        + Cylinder(1.6, 18.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(Location((2.5, 22.4, 2.6)))
    )
    return Compound(children=[
        _colored(male, (0.96, 0.78, 0.08, 1.0), "AMASS_XT30PW_M_Male_Board"),
        _colored(female, (0.94, 0.65, 0.04, 1.0), "AMASS_XT30U_F_Female_Plug"),
        _colored(leads, (0.18, 0.18, 0.20, 0.75), "XT30_14AWG_Leads"),
    ])


def _usbc_pair():
    rec = Box(8.94, 7.35, 3.16, align=(Align.CENTER, Align.MIN, Align.MIN))
    plug = Box(12.2, 18.5, 6.4, align=(Align.CENTER, Align.MIN, Align.MIN)).located(Location((0, 6.5, -1.6)))
    strain = Cylinder(2.2, 18.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(Location((0, 25.0, 1.6)))
    return Compound(children=[
        _colored(rec, (0.76, 0.78, 0.80, 1.0), "GCT_USB4105_Receptacle_Female"),
        _colored(plug, (0.18, 0.19, 0.22, 1.0), "USBC_PD_Plug_Male"),
        _colored(strain, (0.28, 0.30, 0.34, 0.70), "USBC_Cable_Bend_Env"),
    ])


def _rj45_pair():
    jack = Box(16.2, 21.5, 13.6, align=(Align.CENTER, Align.MIN, Align.MIN))
    plug = Box(11.7, 22.0, 11.0, align=(Align.CENTER, Align.MIN, Align.MIN)).located(Location((0, 16.0, 1.2)))
    cable = Cylinder(3.3, 24.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(Axis.X, -90).located(Location((0, 38.0, 6.7)))
    return Compound(children=[
        _colored(jack, (0.72, 0.75, 0.78, 1.0), "Abracon_ARJP11A_MagJack_Female"),
        _colored(plug, (0.95, 0.55, 0.12, 0.90), "RJ45_CAT6A_Plug_Male"),
        _colored(cable, (0.15, 0.35, 0.75, 0.65), "CAT6A_SFTP_Bend_Env"),
    ])


def _swd_ftsh105_pair():
    hdr = Box(7.62, 5.72, 4.95, align=(Align.CENTER, Align.CENTER, Align.MIN))
    idc = Box(7.62, 4.80, 6.85, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((0, 0, 4.5)))
    ribbon = Box(6.4, 1.2, 16.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((0, 0, 11.35)))
    return Compound(children=[
        _colored(hdr, (0.15, 0.15, 0.16, 1.0), "Samtec_FTSH105_Shrouded_Male"),
        _colored(idc, (0.28, 0.28, 0.32, 1.0), "Samtec_FFSD_10P_IDC_Female"),
        _colored(ribbon, (0.85, 0.25, 0.25, 0.65), "SWD_10P_Ribbon_Exit"),
    ])


def _tc2030_pair():
    pad_arr = Box(7.2, 3.6, 0.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    pogo = Box(8.4, 4.6, 12.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((0, 0, 0.2)))
    cable = Box(5.5, 1.6, 16.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).located(Location((0, 0, 12.2)))
    return Compound(children=[
        _colored(pad_arr, (0.86, 0.72, 0.22, 1.0), "TC2030_IDC_NL_PCB_Gold_Pads"),
        _colored(pogo, (0.18, 0.22, 0.28, 1.0), "TC2030_CTX_NL_Pogo_Male"),
        _colored(cable, (0.32, 0.35, 0.42, 0.65), "TC2030_Cable_Clearance"),
    ])


def build_all() -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        ("CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step", Compound(children=[
            _jst_gh_pair(2).located(Location((-28, 0, 0))),
            _jst_gh_pair(4).located(Location((-16, 0, 0))),
            _jst_gh_pair(5).located(Location((-2, 0, 0))),
            _jst_gh_pair(6).located(Location((13, 0, 0))),
            _jst_gh_pair(8).located(Location((30, 0, 0))),
        ])),
        ("CONN_02_JST_XH_2P_8P_mated.step", Compound(children=[
            _jst_xh_pair(2).located(Location((-16, 0, 0))),
            _jst_xh_pair(8).located(Location((12, 0, 0))),
        ])),
        ("CONN_03_Phoenix_MKDS_2P_3P_mated.step", Compound(children=[
            _phoenix_mkds_pair(2, 5.08, 9.8, 13.8).located(Location((-22, 0, 0))),
            _phoenix_mkds_pair(3, 5.08, 9.8, 13.8).located(Location((0, 0, 0))),
            _phoenix_mkds_pair(3, 5.08, 11.2, 18.0).located(Location((24, 0, 0))),
        ])),
        ("CONN_04_AMASS_XT60_M_XT60H_F_mated.step", _xt_pair("AMASS_XT60", 15.8, 8.2, 16.0, 17.0, 2.3, 18.0)),
        ("CONN_05_AMASS_XT30PW_M_XT30_F_mated.step", _xt30_horiz_pair()),
        ("CONN_06_USBC_USB4105_Plug_mated.step", _usbc_pair()),
        ("CONN_07_RJ45_ARJP11A_CAT6A_mated.step", _rj45_pair()),
        ("CONN_08_SWD_FTSH105_Shrouded_IDC10P_mated.step", _swd_ftsh105_pair()),
        ("CONN_09_SWD_TC2030_IDC_NL_Pogo_mated.step", _tc2030_pair()),
    ]
    master_children = []
    exported = []
    for idx, (fname, comp) in enumerate(items):
        p = OUT_DIR / fname
        export_step(comp, str(p))
        exported.append({"file": fname, "kb": round(p.stat().st_size / 1024.0, 1)})
        col = idx % 3
        row = idx // 3
        master_children.append(comp.located(Location((col * 90.0, row * 72.0, 0.0))))
    master_p = OUT_DIR / "CONN_10_Master_Connector_Mating_Catalog.step"
    master = Compound(children=master_children)
    export_step(master, str(master_p))
    exported.append({"file": master_p.name, "kb": round(master_p.stat().st_size / 1024.0, 1)})
    result = master
    print("EXPORTED:", exported)
    return master


result = build_all()
