#!/usr/bin/env python3
"""White-paper ISO 128 / ISO 13485 PCBA-in-Hardware Enclosure Integration
Assembly Drawing Generator (.svg).

Pure Python 3 standard library ONLY.
Explicitly shows how each PCB mounts inside its mechanical enclosure:
  - Brass heat-set inserts & machined standoffs
  - M2.5 / M3 fasteners, Torx drive, torque & Loctite 243 specs
  - TIM gap pads / Sil-Pads & compression percentage
  - Poka-Yoke alignment pins & Star-GND / EMI shielding gaskets
  - RF keepout window alignment (BLE 6.0) & encoder magnet air-gap (1.0 mm)
  - Cooling heatsink + 40 mm fan duct stack & internal mated harness connectors
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


_STATIONS: Dict[str, Dict[str, Any]] = {
    "pelvic_hub": {
        "code": "STN-A",
        "robot": "exo12dof",
        "title": "12-DOF EXO · ASM-100 PELVIC BAY (PelvicHub-8L + 48V 15S4P LiFePO4 + BMS-4L + Duct)",
        "subtitle": "Exploded +Z Stack · Quick-Swap 15S4P Cassette · 40 mm Blower Duct · 35° Outward Louvers",
        "layers": [
            {"bal": "1", "label": "Vented PC/ABS Upper Cover (35° Louvers + E-Stop + EPDM O-Ring)", "kind": "shroud", "color": "#ECEFF1", "stroke": "#263238", "note": "4× M3×8 · 0.80 Nm"},
            {"bal": "2", "label": "40×40×10 mm Radial Blower + Al6061 16-Fin Heatsink Duct", "kind": "heatsink", "color": "#CFD8DC", "stroke": "#37474F", "note": "IP54 Intake Mesh · 35° Out"},
            {"bal": "3", "label": "1.0 mm TIM Gap Pads (k=6 W/mK · 25% Squeeze)", "kind": "tim", "color": "#B3E5FC", "stroke": "#0277BD", "note": "MOSFET + 4.7Ω Regen"},
            {"bal": "4", "label": "PelvicHub-8L (8L ENIG) Mainboard PCBA", "kind": "pcb", "color": "#C8E6C9", "stroke": "#1B5E20", "note": "6× M3×6 Torx · 0.60 Nm · Star-GND"},
            {"bal": "5", "label": "48V 15S4P LiFePO4 Quick-Swap Battery Cassette (60 Cells) + Exo-BMS-Charger-4L", "kind": "battery_pack", "color": "#E3F2FD", "stroke": "#0D47A1", "note": "Grab Handle · XT60E-M · 58V Dock"},
            {"bal": "6", "label": "Lower PC/ABS Shell (6× M3 Brass Inserts · 2× Poka-Yoke · EMI Wall)", "kind": "shell", "color": "#F5F5F5", "stroke": "#424242", "note": "XT60/M12/GH-4P/STO/J_BRK"},
            {"bal": "7", "label": "2.0 mm Silica Aerogel + 2.0 mm Neoprene Patient Barrier", "kind": "barrier", "color": "#FFE0B2", "stroke": "#E65100", "note": "IEC 60601-1 ≤ 41°C Skin"},
        ],
        "schedule": [
            {"bal": "1–2", "station": "STN-A", "part": "Upper IP54 Cover + Al6061 16-Fin Duct + 40mm Fan", "mount": "4× M3 Brass Insert", "torque": "4× M3×8 · 0.80 Nm", "thermal_emi": "35° Outward Louvers · IP54 Mesh", "conn_qc": "Fan PWM Tach OK · <35 dBA"},
            {"bal": "3", "station": "STN-A", "part": "TIM Gap Pads (MOSFET + 4.7Ω Regen)", "mount": "Die-Cut Locating Pocket", "torque": "25% Compression", "thermal_emi": "k=6.0 W/mK · Dielectric", "conn_qc": "Zero Air-Gap / Squeeze Check"},
            {"bal": "4", "station": "STN-A", "part": "PelvicHub-8L (8L ENIG, 171 FPs)", "mount": "6× Ø7×6 mm Boss + 2× Ø2.5 Pin", "torque": "6× M3×6 · 0.60 Nm + 243", "thermal_emi": "Star-GND Washer @ MH1 · ESD", "conn_qc": "XT60·58V·M12·GH-4P·STO·J_BRK"},
            {"bal": "5", "station": "STN-A", "part": "48V 15S4P LiFePO4 Pack + Exo-BMS-Charger-4L", "mount": "Slide Rails + Latch", "torque": "4× M2.5 · 0.45 Nm + 243", "thermal_emi": "15S Balance · 20Ω PreCharge", "conn_qc": "XT60E-M · 58V 2×MOPP Dock"},
            {"bal": "6–7", "station": "STN-A", "part": "Lower Shell + Aerogel Skin Barrier", "mount": "PSA 3M 9495LE + EPDM Seal", "torque": "Hand Press + Roller", "thermal_emi": "2 mm Aerogel (k=0.022 W/mK)", "conn_qc": "Hi-Pot 4 kVAC · T_skin ≤ 41°C"},
        ],
    },
    "joint_ring": {
        "code": "STN-B",
        "robot": "exo12dof",
        "title": "12-DOF EXO · ASM-200A QDD JOINT (JointRing-6L OD94/ID26 Annular PCB)",
        "subtitle": "Coaxial +Z Stack (×12 Joints) · Hollow Bore Ø26 mm · AS5047P 1.0 ± 0.15 mm Air-Gap",
        "layers": [
            {"bal": "7", "label": "Finned Rear Al6061 Cap + EMI Spring Fingers + EPDM O-Ring", "kind": "heatsink", "color": "#CFD8DC", "stroke": "#37474F", "note": "6× M3×8 · 1.20 Nm · 243"},
            {"bal": "8", "label": "0.8 mm Sil-Pad TIM Ring (MOSFET Bottom Transfer)", "kind": "tim", "color": "#B3E5FC", "stroke": "#0277BD", "note": "k=3.5 W/mK · 20% Squeeze"},
            {"bal": "9", "label": "JointRing-6L Annular 6L ENIG PCB (OD 94 / ID 26 mm)", "kind": "annular_pcb", "color": "#C8E6C9", "stroke": "#1B5E20", "note": "4× M2.5×6 · 0.45 Nm · 243"},
            {"bal": "10", "label": "AS5047P Diametric Magnet Ring (1.0 ± 0.15 mm Air-Gap)", "kind": "magnet", "color": "#E1BEE7", "stroke": "#6A1B9A", "note": "Non-Mag SS Shaft Sleeve"},
            {"bal": "11", "label": "CNC Al 7075-T651 Stator Housing (Vacuum-Potted Coils)", "kind": "shell", "color": "#E0E0E0", "stroke": "#424242", "note": "U/V/W Busbars · J_BUS_IN/OUT"},
        ],
        "schedule": [
            {"bal": "7", "station": "STN-B", "part": "Finned Rear Al6061 Cap + O-Ring", "mount": "6× M3 Tapped Ring", "torque": "6× M3×8 · 1.20 Nm + 243", "thermal_emi": "360° EMI Fingers + EPDM 20% sqz", "conn_qc": "IP54 Seal · Zero Backlash"},
            {"bal": "8–9", "station": "STN-B", "part": "JointRing-6L (OD94/ID26) + Sil-Pad", "mount": "4× M2.5×6 Boss + Index Pin", "torque": "4× M2.5×6 · 0.45 Nm + 243", "thermal_emi": "0.8 mm Sil-Pad · ICM-42688-P ↑", "conn_qc": "U/V/W Solder · GH-4P J_BUS"},
            {"bal": "10–11", "station": "STN-B", "part": "AS5047P Magnet + Al 7075 Potted Stator", "mount": "Loctite 648 Hub Press", "torque": "Feeler Gauge 1.0 ± 0.15 mm", "thermal_emi": "Epoxy Potting (k=2.0 W/mK)", "conn_qc": "SPI 14-bit Index · Phase Check"},
        ],
    },
    "gaitlite_waist": {
        "code": "STN-C",
        "robot": "gaitlite",
        "title": "GAITLITE-W1 · WAIST SPINE (GaitLite-4L + 21.6V 6S1P 21700 + BMS-6S-4L)",
        "subtitle": "Exploded +Z Stack · 2.364 kg ≤ 2.50 kg Daily Hip Exo · Quick-Swap 6S1P XT30 Pass-Through (LW-108B) · BLE RF Window",
        "layers": [
            {"bal": "12", "label": "21.6V 6S1P (6× 21700) Quick-Swap Battery + GaitLite-BMS-6S-4L + XT30 Pass-Through", "kind": "battery_pack", "color": "#E3F2FD", "stroke": "#0D47A1", "note": "LW_108B · XT30 Pass-Through"},
            {"bal": "13", "label": "PC/ABS Top Clamshell (Battery Bay + BLE 6.0 RF Window + USB-C Gasket)", "kind": "shroud", "color": "#ECEFF1", "stroke": "#263238", "note": "4× M3×8 · 0.80 Nm"},
            {"bal": "14", "label": "1.0 mm TIM Pad + 0.5 mm Kapton Barrier", "kind": "tim", "color": "#B3E5FC", "stroke": "#0277BD", "note": "Thermal Spread to Spine"},
            {"bal": "15", "label": "GaitLite-4L (4L ENIG) Mainboard PCBA", "kind": "pcb", "color": "#C8E6C9", "stroke": "#1B5E20", "note": "4× M2.5×5 · 0.45 Nm · MH1 Star-GND"},
            {"bal": "16", "label": "CNC Al 7075 Waist Spine (LW_102) + 4× M2.5 Standoffs", "kind": "shell", "color": "#E0E0E0", "stroke": "#424242", "note": "XT30 · GH-6P · JST-XH/MKDS"},
        ],
        "schedule": [
            {"bal": "12", "station": "STN-C", "part": "21.6V 6S1P (6× 21700) Pack + GaitLite-BMS-6S-4L", "mount": "Recessed Bay + XT30 Pass-Through", "torque": "4× M2.5 · 0.40 Nm + Latch", "thermal_emi": "BQ76942 + BQ34Z100 JEITA", "conn_qc": "XT30 (LW-108B) · IEC 62133"},
            {"bal": "13", "station": "STN-C", "part": "PC/ABS Top Clamshell + EPDM Seal", "mount": "4× M3 Brass Insert", "torque": "4× M3×8 · 0.80 Nm", "thermal_emi": "BLE 6.0 RF Window (No Metal)", "conn_qc": "Mass ≤ 2.0 kg · USB-C PD65W"},
            {"bal": "14–15", "station": "STN-C", "part": "GaitLite-4L + TIM/Kapton Barrier", "mount": "4× M2.5 Standoff + Key Pin", "torque": "4× M2.5×5 · 0.45 Nm + 243", "thermal_emi": "1.0 mm TIM + 0.5 mm Kapton · ESD", "conn_qc": "XT30·GH-6P·MF-3P·TC2030 SWD"},
            {"bal": "16", "station": "STN-C", "part": "Al 7075 Waist Spine (LW_102)", "mount": "Datum A Machined Seat", "torque": "Deburr + IPA Wipe", "thermal_emi": "Direct Spine Conduction Path", "conn_qc": "Hi-Pot 500V · BLE RSSI OK"},
        ],
    },
}


def _select_stations(preset: str) -> List[Dict[str, Any]]:
    if preset == "all":
        return [_STATIONS["pelvic_hub"], _STATIONS["joint_ring"], _STATIONS["gaitlite_waist"]]
    if preset == "exo12dof":
        return [_STATIONS["pelvic_hub"], _STATIONS["joint_ring"]]
    if preset == "gaitlite":
        return [_STATIONS["gaitlite_waist"]]
    raise ValueError(f"Unknown preset: {preset}")


def _draw_layer_iso(p: List[str], cx: float, cy: float, w: float, h: float, layer: Dict[str, Any]) -> None:
    kind = layer["kind"]
    fill = layer["color"]
    stroke = layer["stroke"]
    # Clean orthographic-exploded chamfered slab with depth thickness
    hw, hh = w / 2.0, h / 2.0
    dx, dy = 14.0, -7.0
    if kind == "annular_pcb":
        # Elliptical ring representing OD94 / ID26 annular PCB in exploded iso view
        p.append(f'<ellipse cx="{cx:.1f}" cy="{cy+6:.1f}" rx="{hw:.1f}" ry="{hh+6:.1f}" fill="#A5D6A7" stroke="{stroke}" stroke-width="1.3"/>')
        p.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{hw:.1f}" ry="{hh+6:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        p.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{hw*0.30:.1f}" ry="{(hh+6)*0.30:.1f}" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.3"/>')
        # Gold ENIG mounting pads around perimeter
        for ox, oy in ((-hw*0.72, -5), (hw*0.72, -5), (-hw*0.72, 5), (hw*0.72, 5)):
            p.append(f'<circle cx="{cx+ox:.1f}" cy="{cy+oy:.1f}" r="3.4" fill="#FFD54F" stroke="#795548" stroke-width="0.9"/>')
    elif kind == "magnet":
        p.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{hw*0.42:.1f}" ry="{hh*0.75:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        p.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{hw*0.20:.1f}" ry="{hh*0.36:.1f}" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.0"/>')
    else:
        pts_top = f"{cx-hw:.1f},{cy-hh:.1f} {cx+hw:.1f},{cy-hh:.1f} {cx+hw+dx:.1f},{cy-hh+dy:.1f} {cx-hw+dx:.1f},{cy-hh+dy:.1f}"
        pts_side = f"{cx+hw:.1f},{cy-hh:.1f} {cx+hw+dx:.1f},{cy-hh+dy:.1f} {cx+hw+dx:.1f},{cy+hh+dy:.1f} {cx+hw:.1f},{cy+hh:.1f}"
        p.append(f'<polygon points="{pts_top}" fill="{fill}" stroke="{stroke}" stroke-width="1.1"/>')
        p.append(f'<polygon points="{pts_side}" fill="#CFD8DC" stroke="{stroke}" stroke-width="1.0"/>')
        p.append(f'<rect x="{cx-hw:.1f}" y="{cy-hh:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        if kind == "heatsink":
            # Vertical cooling fin striations
            for k in range(1, 14):
                fx = (cx - hw) + (w * k / 14.0)
                p.append(f'<line x1="{fx:.1f}" y1="{cy-hh+2:.1f}" x2="{fx:.1f}" y2="{cy+hh-2:.1f}" stroke="#455A64" stroke-width="1.0"/>')
        elif kind == "battery_pack":
            # Cylindrical Li-ion / LiFePO4 cell array + nickel busbar + green BMS header strip
            n_cells = 6
            cw_cell = (w - 16.0) / n_cells
            for k in range(n_cells):
                bx = (cx - hw + 8.0) + k * cw_cell + cw_cell * 0.5
                p.append(f'<rect x="{bx-cw_cell*0.38:.1f}" y="{cy-hh+4:.1f}" width="{cw_cell*0.76:.1f}" height="{h-8:.1f}" rx="3" fill="#1565C0" stroke="#0D47A1" stroke-width="0.9"/>')
            # Nickel busbar across cells
            p.append(f'<rect x="{cx-hw+6:.1f}" y="{cy-3:.1f}" width="{w-12:.1f}" height="4" fill="#ECEFF1" stroke="#455A64" stroke-width="0.7"/>')
            # Side BMS strip indicator
            p.append(f'<rect x="{cx+hw-24:.1f}" y="{cy-hh+2:.1f}" width="20" height="{h-4:.1f}" fill="#2E7D32" stroke="#1B5E20" stroke-width="0.9"/>')
        elif kind == "pcb":
            # Gold ENIG mounting pads + dark IC packages + connector blocks
            for px in (cx - hw + 10, cx, cx + hw - 10):
                p.append(f'<circle cx="{px:.1f}" cy="{cy-hh+6:.1f}" r="3.0" fill="#FFD54F" stroke="#795548" stroke-width="0.8"/>')
            p.append(f'<rect x="{cx-36:.1f}" y="{cy-6:.1f}" width="22" height="12" fill="#263238" rx="1"/>')
            p.append(f'<rect x="{cx-4:.1f}" y="{cy-6:.1f}" width="26" height="12" fill="#37474F" rx="1"/>')
            p.append(f'<rect x="{cx+30:.1f}" y="{cy-5:.1f}" width="18" height="10" fill="#FFCA28" stroke="#5D4037" stroke-width="0.8"/>')


def generate_pcb_enclosure_assembly_svg(preset: str, out_svg: Path) -> Dict[str, Any]:
    stations = _select_stations(preset)
    n = len(stations)
    W, H = 1600, 960
    cw = (W - 76 - (n - 1) * 18) / n
    panel_y, panel_h = 98, 520

    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#111111" stroke-width="2.2"/>',
        '<text x="38" y="50" font-family="sans-serif" font-size="22" font-weight="bold" fill="#0D1B2A">PCBA-IN-HARDWARE ENCLOSURE INTEGRATION ASSEMBLY DRAWING (ISO 128 / ISO 13485)</text>',
        f'<text x="38" y="72" font-family="sans-serif" font-size="11.5" fill="#455A64">DWG NO: ALL-PCBA-ASM-001 (Rev 3.4) · Preset: {html.escape(preset)} · Brass Standoffs · Torque/Loctite · TIM Squeeze · Poka-Yoke · Star-GND · Cooling Fan Duct · Connectors</text>',
        f'<line x1="28" y1="86" x2="{W-28}" y2="86" stroke="#111111" stroke-width="1.2"/>',
    ]

    all_rows: List[Dict[str, str]] = []
    for idx, st in enumerate(stations):
        x0 = 38 + idx * (cw + 18)
        p.append(f'<rect x="{x0:.1f}" y="{panel_y}" width="{cw:.1f}" height="{panel_h}" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>')
        p.append(f'<rect x="{x0:.1f}" y="{panel_y}" width="{cw:.1f}" height="42" fill="#EEF2F5" stroke="#111111" stroke-width="1.0"/>')
        p.append(f'<text x="{x0+10:.1f}" y="{panel_y+18}" font-family="sans-serif" font-size="11.5" font-weight="bold" fill="#0D1B2A">{html.escape(st["code"])} · {html.escape(st["title"])}</text>')
        p.append(f'<text x="{x0+10:.1f}" y="{panel_y+34}" font-family="sans-serif" font-size="9.5" fill="#455A64">{html.escape(st["subtitle"])}</text>')

        cx = x0 + (cw * 0.36)
        layers = st["layers"]
        top_y = panel_y + 92
        step_y = (panel_h - 135) / max(len(layers) - 1, 1)

        # Dashed +Z assembly centerline
        p.append(f'<line x1="{cx:.1f}" y1="{top_y-28:.1f}" x2="{cx:.1f}" y2="{top_y + step_y*(len(layers)-1) + 26:.1f}" stroke="#607D8B" stroke-width="1.1" stroke-dasharray="7,4,2,4"/>')
        p.append(f'<text x="{cx+6:.1f}" y="{top_y-22:.1f}" font-family="sans-serif" font-size="8.5" fill="#455A64">+Z ASM AXIS</text>')

        for li, layer in enumerate(layers):
            ly = top_y + li * step_y
            lw = min(180.0, cw * 0.42)
            _draw_layer_iso(p, cx, ly, lw, 24.0, layer)
            # Leader line to circular ISO balloon + spec label
            bx = x0 + cw * 0.62
            p.append(f'<line x1="{cx + lw*0.5 + 14:.1f}" y1="{ly:.1f}" x2="{bx - 13:.1f}" y2="{ly:.1f}" stroke="#111111" stroke-width="0.9"/>')
            p.append(f'<circle cx="{bx:.1f}" cy="{ly:.1f}" r="11.5" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>')
            p.append(f'<text x="{bx:.1f}" y="{ly+3.5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="bold">{html.escape(layer["bal"])}</text>')
            p.append(f'<text x="{bx+16:.1f}" y="{ly-2:.1f}" font-family="sans-serif" font-size="8.8" font-weight="bold" fill="#0D1B2A">{html.escape(layer["label"])}</text>')
            p.append(f'<text x="{bx+16:.1f}" y="{ly+10:.1f}" font-family="sans-serif" font-size="8.1" fill="#455A64">{html.escape(layer["note"])}</text>')

        all_rows.extend(st["schedule"])

    # Bottom Industrial Mounting Schedule Table
    ty = panel_y + panel_h + 18
    cols = [
        ("BAL", 60),
        ("STN", 65),
        ("PCBA / HARDWARE SUB-PART", 295),
        ("STANDOFF / INSERT", 215),
        ("FASTENER & TORQUE", 205),
        ("TIM / EMI / THERMAL", 275),
        ("CONNECTORS & QC GATE", 409),
    ]
    p.append(f'<rect x="38" y="{ty}" width="{sum(c[1] for c in cols)}" height="24" fill="#E3E8EE" stroke="#111111" stroke-width="1.1"/>')
    xc = 38
    for lbl, colw in cols:
        p.append(f'<text x="{xc+6}" y="{ty+15.5}" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#0D1B2A">{lbl}</text>')
        xc += colw

    for ri, row in enumerate(all_rows):
        ry = ty + 24 + ri * 24
        bg = "#F8FAFC" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="38" y="{ry}" width="{sum(c[1] for c in cols)}" height="24" fill="{bg}" stroke="#78909C" stroke-width="0.6"/>')
        vals = [row["bal"], row["station"], row["part"], row["mount"], row["torque"], row["thermal_emi"], row["conn_qc"]]
        xc = 38
        for v, (_, colw) in zip(vals, cols):
            p.append(f'<text x="{xc+6}" y="{ry+15.5}" font-family="sans-serif" font-size="8.8" fill="#1A202C">{html.escape(v)}</text>')
            xc += colw

    # Footer workmanship notes
    fy = ty + 24 + len(all_rows) * 24 + 22
    p.append(f'<text x="38" y="{fy}" font-family="sans-serif" font-size="9.5" fill="#37474F">MANDATORY ESD &amp; INTEGRATION RULES: ANSI/ESD S20.20 wrist strap on all PCBA steps · Verify Poka-Yoke pins before torque · Do NOT apply Loctite 243 to PC/ABS bosses · Battery connected LAST after Hi-Pot &amp; continuity pass.</text>')
    p.append("</svg>")

    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(p), encoding="utf-8")
    return {"preset": preset, "station_count": len(stations), "row_count": len(all_rows), "svg_path": str(out_svg)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ISO 128 PCBA-in-Hardware Enclosure Assembly Sheet SVG Generator")
    ap.add_argument("--preset", choices=["all", "exo12dof", "gaitlite"], default="all")
    ap.add_argument("--out-svg", type=Path, required=True)
    args = ap.parse_args(argv)
    rep = generate_pcb_enclosure_assembly_svg(args.preset, args.out_svg)
    print(json.dumps({"ok": True, **rep}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
