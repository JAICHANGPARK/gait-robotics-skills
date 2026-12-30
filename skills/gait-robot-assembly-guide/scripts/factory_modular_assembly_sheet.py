#!/usr/bin/env python3
"""
Factory-Grade ISO 128 / ISO 13485 Modular Assembly Sheet SVG Generator (Rev 4.0).

Pure Python 3 standard library ONLY.
Produces clean WHITE-PAPER industrial manufacturing floor assembly sheets
(strictly NO dark flowcharts!) with:
  - Detailed mechanical exploded vector sub-drawings inside every station panel
  - Explicit MOD-i <-> MOD-j motor/frame coupling interfaces (PCD / Dowel / Spigot)
  - Circular numbered ISO callout balloons & dashed explosion axes
  - Exact color-coded Loctite grades (222 / 243 / 263 / 609 / SF 7649 + NO LOCTITE ON PLASTICS)
  - Per-module sensor communication cables & connectors + EOL / FAT QC gates
  - Fastener Consolidation (DFA) KPI summary footer
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


_PRESETS: Dict[str, Dict[str, Any]] = {
    "gaitlite": {
        "drawing_no": "GW1-ASM-STD-001",
        "title": "GAITLITE-W1 PRODUCTION MODULAR ASSEMBLY SHEET (ISO 13485 · REV 4.0)",
        "dfa_summary": "Fastener DFA: 62 screws consolidated into 3 metric hex keys (M2.5=4 · M3=44 · M4=14) · Dowels carry shear · Tool-free slider & twin-tab QR straps",
        "modules": [
            {"id": "MOD-1", "bal": "1–4", "kind": "pelvis", "name": "Waist Spine, 6S1P BMS & GaitLite-4L", "mate": "Datum A -> MOD-2 (LW-111 Ø54 H7)", "comm": "XT30 · GH-4P (BMS/STO/CAN) · GH-6P", "torque": "4×M2.5 · 0.45 Nm", "lock": "Loctite 222 (Purple) + Star-GND", "qc": "5V/3.3V ICT TP · BLE 6.0 OK"},
            {"id": "MOD-2", "bal": "5–8", "kind": "qdd", "name": "Bilateral Hip QDD Pod (6:1 + RB3510)", "mate": "PCD Ø58/Ø35 + 2×Ø3 m6 Dowels", "comm": "W2/W3 MF-3P · W4 GH-6P (AS5047P)", "torque": "6×M3 · 1.50 Nm", "lock": "Loctite 243 (Blue) · Brg 609", "qc": "Backdrive < 0.25 Nm"},
            {"id": "MOD-3", "bal": "9–12", "kind": "leg", "name": "Telescoping Thigh Arm & 360° Cuff", "mate": "LW-301 Ø6 Abd. Hinge (±12°) -> Cuff", "comm": "W4 Shd SPI Dorsal P-Clip", "torque": "M4×14 · 3.00 Nm", "lock": "G10 0.5mm + 243 Metal Only", "qc": "Detent Pull ≥ 400 N"},
            {"id": "MOD-4", "bal": "13–16", "kind": "cover", "name": "PC-ABS Clamshell, O-Ring & EOL QC", "mate": "4× M3 Brass Heat-Set @ 230°C", "comm": "USB-C PD65W + CAN-FD Cap", "torque": "4×M3×8 · 0.80 Nm", "lock": "NO LOCTITE ON PC/ABS!", "qc": "Mass ≤ 2.0 kg · Hi-Pot"},
        ],
    },
    "exo12dof": {
        "drawing_no": "EXO-ASM-STD-001",
        "title": "12-DOF EXO PRODUCTION MODULAR ASSEMBLY SHEET (ISO 13485 · REV 4.0)",
        "dfa_summary": "Fastener DFA: 1,004 screws consolidated into 4 hex keys (M2.5/M3/M4/M5) · 2× ISO 2338 dowels/joint halve bolt count · Cam/detent fit < 90 s",
        "modules": [
            {"id": "MOD-1", "bal": "1–2", "kind": "pelvis", "name": "ASM-100 Pelvis & PelvicHub-8L", "mate": "PEL-103 Ø74 H7 -> MOD-2 (PCD Ø68)", "comm": "XT60 · 58V Dock · M12 CAN · STO", "torque": "6×M5 · 9.8 Nm", "lock": "NL-X5 + Loctite 243 (Blue)", "qc": "Hi-Pot 4 kVAC · 20R PreChg"},
            {"id": "MOD-2", "bal": "3–4", "kind": "qdd", "name": "ASM-200A QDD Actuator (×12)", "mate": "PCD Ø68/Ø52 + 2×Ø4 m6 Dowels", "comm": "JointRing J_BUS_IN/OUT (GH-4P)", "torque": "6×M6×25 Geomet · 9.8 Nm", "lock": "243 (Blue) · 263 ROM · 609 Brg", "qc": "48V Pull-in / 24V-eq PWM Brake ≥ 120 Nm"},
            {"id": "MOD-3", "bal": "5–6", "kind": "leg", "name": "ASM-300 Thigh Telescoping (×2)", "mate": "THG-301/302 · ±15 mm ICR Rail", "comm": "W2/W4/W6 Raceway (140 mm Loop)", "torque": "M5 9.8 / M4 4.9", "lock": "0.5mm G10 + 243 (Y-Detent)", "qc": "1,000 N Axial Proof Pull"},
            {"id": "MOD-4", "bal": "7–8", "kind": "shank", "name": "ASM-400 Shank Telescoping (×2)", "mate": "SHK-401 PCD Ø52 -> SHK-402 PCD Ø42", "comm": "W6/W7 CAN-FD (140 mm Loop)", "torque": "6×M5 · 9.8 Nm", "lock": "0.5mm G10 + NL-X5 + 243", "qc": "0 Pinch @ Full ROM"},
            {"id": "MOD-5", "bal": "9–10", "kind": "afo", "name": "ASM-500 AFO & 4-Ch GRF Pod (×2)", "mate": "FT-502B Ti-6Al-4V (PCD Ø42)", "comm": "4× GRF GH-4P + 120Ω Term", "torque": "6×M4 · 4.9 Nm", "lock": "SF 7649 + 243 + NL-X4", "qc": "24-bit Zero ≤ ±0.5 N"},
            {"id": "MOD-6", "bal": "11–12", "kind": "cover", "name": "EXO-ID Covers & CrutchUI-2L", "mate": "Brass Heat-Set · Spine Tie-Bar", "comm": "W11 RS-485 + Sealed Bulkheads", "torque": "M3 0.8 / M4 1.6", "lock": "NO LOCTITE ON PC/ABS!", "qc": "SWD Flash + Asym FAT"},
        ],
    },
}


def _draw_module_icon(p: List[str], x: float, y: float, w: float, h: float, kind: str) -> None:
    """Clean mechanical exploded ISO line-art schematic inside each station panel."""
    cx, cy = x + w * 0.50, y + h * 0.44
    # Center explosion axis
    p.append(f'<line x1="{x+14:.1f}" y1="{cy:.1f}" x2="{x+w-14:.1f}" y2="{cy:.1f}" stroke="#666666" stroke-width="0.65" stroke-dasharray="8,3,2,3"/>')
    if kind == "pelvis":
        # Spine plate + two flanking wings + hub PCB + battery
        p.append(f'<rect x="{cx-52:.1f}" y="{cy-26:.1f}" width="104" height="52" rx="6" fill="#ECEFF1" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<rect x="{cx-34:.1f}" y="{cy-16:.1f}" width="68" height="32" rx="2" fill="#C8E6C9" stroke="#1B5E20" stroke-width="1.0"/>')
        p.append(f'<circle cx="{cx-76:.1f}" cy="{cy:.1f}" r="18" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<circle cx="{cx+76:.1f}" cy="{cy:.1f}" r="18" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<text x="{cx:.1f}" y="{cy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.8" font-weight="bold">HUB/BMS</text>')
    elif kind == "qdd":
        # Exploded coaxial stack: stator -> gears -> CRB -> output flange
        for ox, rx, ry, col in ((-74, 14, 24, "#CFD8DC"), (-30, 12, 22, "#FFE0B2"), (16, 12, 22, "#C8E6C9"), (62, 13, 23, "#FFF8E1")):
            p.append(f'<ellipse cx="{cx+ox:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" fill="{col}" stroke="#0A0A0A" stroke-width="1.15"/>')
            p.append(f'<ellipse cx="{cx+ox:.1f}" cy="{cy:.1f}" rx="{rx*0.35:.1f}" ry="{ry*0.35:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<text x="{cx-74:.1f}" y="{cy+36:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.2">FLG</text>')
        p.append(f'<text x="{cx-30:.1f}" y="{cy+36:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.2">STAT</text>')
        p.append(f'<text x="{cx+16:.1f}" y="{cy+36:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.2">GEAR</text>')
        p.append(f'<text x="{cx+62:.1f}" y="{cy+36:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.2">CRB</text>')
    elif kind in ("leg", "shank"):
        # Telescoping clevis -> G10 -> CFRP -> Collar -> Slider -> Cuff
        p.append(f'<rect x="{cx-92:.1f}" y="{cy-16:.1f}" width="26" height="32" rx="3" fill="#CFD8DC" stroke="#0A0A0A" stroke-width="1.1"/>')
        p.append(f'<rect x="{cx-58:.1f}" y="{cy-13:.1f}" width="12" height="26" fill="#C5E1A5" stroke="#33691E" stroke-width="1.0"/>')
        p.append(f'<rect x="{cx-40:.1f}" y="{cy-12:.1f}" width="54" height="24" rx="4" fill="#455A64" stroke="#0A0A0A" stroke-width="1.1"/>')
        p.append(f'<rect x="{cx+20:.1f}" y="{cy-18:.1f}" width="14" height="36" rx="2" fill="#80DEEA" stroke="#0A0A0A" stroke-width="1.1"/>')
        p.append(f'<rect x="{cx+40:.1f}" y="{cy-8:.1f}" width="50" height="16" rx="3" fill="#ECEFF1" stroke="#0A0A0A" stroke-width="1.1"/>')
        for hi in range(4):
            p.append(f'<circle cx="{cx+50+hi*10:.1f}" cy="{cy:.1f}" r="2.1" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.7"/>')
    elif kind == "afo":
        # L-yoke + leaf-spring footplate + 4x GRF pods
        p.append(f'<path d="M {cx-64:.1f},{cy-24:.1f} L {cx-46:.1f},{cy-24:.1f} L {cx-46:.1f},{cy+8:.1f} L {cx+44:.1f},{cy+8:.1f} Q {cx+62:.1f},{cy+8:.1f} {cx+74:.1f},{cy-8:.1f} L {cx+70:.1f},{cy-14:.1f} Q {cx+56:.1f},{cy+1:.1f} {cx+44:.1f},{cy+1:.1f} L {cx-64:.1f},{cy+1:.1f} Z" fill="#CFD8DC" stroke="#0A0A0A" stroke-width="1.2"/>')
        for gx in (cx - 32, cx - 2, cx + 26, cx + 52):
            p.append(f'<rect x="{gx-6:.1f}" y="{cy+8:.1f}" width="12" height="8" fill="#FFE082" stroke="#0A0A0A" stroke-width="0.8"/>')
    else:
        # Molded shell + O-ring + brass insert boss
        p.append(f'<rect x="{cx-68:.1f}" y="{cy-22:.1f}" width="136" height="44" rx="14" fill="#F5F5F5" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<rect x="{cx-60:.1f}" y="{cy-14:.1f}" width="120" height="28" rx="9" fill="none" stroke="#37474F" stroke-width="1.0" stroke-dasharray="5,2"/>')
        for bx in (cx - 46, cx + 46):
            p.append(f'<circle cx="{bx:.1f}" cy="{cy:.1f}" r="4.2" fill="#FFD54F" stroke="#0A0A0A" stroke-width="0.8"/>')


def generate_factory_assembly_svg(spec: Dict[str, Any], out_svg: Path) -> Dict[str, Any]:
    W, H = 1600, 1020
    mods = spec["modules"]
    n = max(1, len(mods))
    cols_g = 2 if n <= 4 else 3
    rows_g = (n + cols_g - 1) // cols_g
    cw = (W - 84 - (cols_g - 1) * 14) // cols_g
    ch = 248 if rows_g == 2 else 198

    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<text x="42" y="52" font-family="sans-serif" font-size="21" font-weight="bold">{html.escape(spec["title"])}</text>',
        f'<text x="42" y="73" font-family="sans-serif" font-size="11.0" fill="#444444">DWG NO: {html.escape(spec["drawing_no"])} · White-Paper ISO 128 Shop-Floor Format · Exploded Modules + Motor↔Frame Coupling + Loctite 222/243/263/609</text>',
        f'<line x1="34" y1="88" x2="{W-34}" y2="88" stroke="#0A0A0A" stroke-width="1"/>',
    ]

    for i, m in enumerate(mods):
        r, c = i // cols_g, i % cols_g
        x = 42 + c * (cw + 14)
        y = 104 + r * (ch + 14)
        p.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<rect x="{x}" y="{y}" width="{cw}" height="28" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<text x="{x+10}" y="{y+18}" font-family="sans-serif" font-size="11.5" font-weight="bold">{html.escape(m["id"])} · {html.escape(m["name"])}</text>')
        # Circular ISO callout balloon
        bx, by = x + cw - 28, y + 54
        p.append(f'<circle cx="{bx}" cy="{by}" r="16" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.3"/>')
        p.append(f'<text x="{bx}" y="{by+4}" text-anchor="middle" font-family="sans-serif" font-size="9.0" font-weight="bold">{html.escape(m["bal"])}</text>')
        # Exploded mechanical sub-drawing
        _draw_module_icon(p, x + 12, y + 32, cw - 66, ch - 114, m.get("kind", "qdd"))
        # Interface + Sensor/Comm + Torque + Loctite footer inside panel
        fy = y + ch - 76
        p.append(f'<line x1="{x}" y1="{fy}" x2="{x+cw}" y2="{fy}" stroke="#BDBDBD" stroke-width="0.8"/>')
        mate_txt = m.get("mate", "PCD + ISO 2338 Dowel Coupling")
        p.append(f'<text x="{x+12}" y="{fy+16}" font-family="sans-serif" font-size="9.6" font-weight="bold" fill="#0D47A1">Mate: {html.escape(mate_txt)}</text>')
        p.append(f'<text x="{x+12}" y="{fy+32}" font-family="sans-serif" font-size="9.4" fill="#111111">Sensor/Comm: {html.escape(m["comm"])}</text>')
        p.append(f'<text x="{x+12}" y="{fy+48}" font-family="sans-serif" font-size="9.4" font-weight="bold">Torque: {html.escape(m["torque"])} · {html.escape(m["lock"])}</text>')
        p.append(f'<text x="{x+12}" y="{fy+64}" font-family="sans-serif" font-size="9.0" fill="#222222">QC Gate: {html.escape(m["qc"])}</text>')

    # Bottom Shop-Floor Routing, Loctite & Torque Table
    ty = 636
    cols = [("BAL#", 62), ("MOD", 72), ("SUB-ASSEMBLY", 268), ("MOTOR↔FRAME MATING", 232), ("SENSOR COMM / CONNECTOR", 270), ("TORQUE", 136), ("LOCTITE / SEAL", 230), ("EOL / FAT QC", 246)]
    tw = sum(c[1] for c in cols)
    p.append(f'<rect x="42" y="{ty}" width="{tw}" height="26" fill="#0A0A0A"/>')
    p.append(f'<text x="52" y="{ty+17}" font-family="sans-serif" font-size="10.0" font-weight="bold" fill="#FFFFFF">SHOP-FLOOR MODULAR ASSEMBLY ROUTING, MATING INTERFACE, LOCTITE &amp; EOL QC SCHEDULE</text>')
    hy = ty + 26
    p.append(f'<rect x="42" y="{hy}" width="{tw}" height="26" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="1.0"/>')
    xc = 42
    for lbl, colw in cols:
        p.append(f'<text x="{xc+6}" y="{hy+17}" font-family="sans-serif" font-size="9.0" font-weight="bold">{html.escape(lbl)}</text>')
        xc += colw
    for ri, m in enumerate(mods):
        ry = hy + 26 + ri * 28
        fill = "#F8F8F8" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="42" y="{ry}" width="{tw}" height="28" fill="{fill}" stroke="#777777" stroke-width="0.6"/>')
        vals = [m["bal"], m["id"], m["name"], m.get("mate", "PCD + Dowel"), m["comm"], m["torque"], m["lock"], m["qc"]]
        xc = 42
        for v, (_, colw) in zip(vals, cols):
            p.append(f'<text x="{xc+6}" y="{ry+18}" font-family="sans-serif" font-size="8.6">{html.escape(v)}</text>')
            xc += colw

    # DFA Consolidation & Loctite Safety Footer
    fy_bot = hy + 26 + len(mods) * 28 + 20
    dfa_txt = spec.get("dfa_summary", "Consolidate to 3–4 standard ISO 4762 metric hex keys; use ISO 2338 dowels for shear load paths.")
    p.append(f'<rect x="42" y="{fy_bot}" width="{tw}" height="82" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<text x="56" y="{fy_bot+22}" font-family="sans-serif" font-size="10.2" font-weight="bold">FASTENER MINIMIZATION (DFA) &amp; LOCTITE SAFETY RULES</text>')
    p.append(f'<text x="56" y="{fy_bot+42}" font-family="sans-serif" font-size="9.5">{html.escape(dfa_txt)}</text>')
    p.append(f'<text x="56" y="{fy_bot+62}" font-family="sans-serif" font-size="9.2" fill="#C62828" font-weight="bold">LOCTITE KEY: 222 (Purple)=M2.5 · 243 (Blue)=M3–M5 Metal · 263 (Red)=ROM Stop · 609 (Green)=Bearings · SF 7649=Ti/SS · ZERO ANAEROBIC ON PC/ABS &amp; PA12-CF!</text>')

    p.append("</svg>")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(p), encoding="utf-8")
    return {"drawing_no": spec["drawing_no"], "module_count": len(mods), "svg_path": str(out_svg)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ISO 128 Factory Shop-Floor Modular Assembly Sheet Generator")
    ap.add_argument("--preset", choices=["gaitlite", "exo12dof"], default="gaitlite")
    ap.add_argument("--config-json", type=Path)
    ap.add_argument("--out-svg", type=Path, required=True)
    args = ap.parse_args(argv)

    spec = json.loads(args.config_json.read_text(encoding="utf-8")) if args.config_json else _PRESETS[args.preset]
    rep = generate_factory_assembly_svg(spec, args.out_svg)
    print(json.dumps({"ok": True, **rep}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
