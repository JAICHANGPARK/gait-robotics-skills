#!/usr/bin/env python3
"""
Factory-Grade ISO 128 / ISO 13485 Modular Assembly Sheet SVG Generator.

Pure Python 3 standard library ONLY.
Produces clean WHITE-PAPER industrial manufacturing floor assembly sheets
(strictly NO dark flowcharts!) with:
  - Station frames & circular numbered ISO callout balloons
  - Mating interface specs (PCD / ISO 2338 dowels / torque / Nord-Lock / Loctite 243)
  - Explicit per-module sensor communication cables & connectors
  - EOL / FAT quality-control gates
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
        "title": "GAITLITE-W1 PRODUCTION MODULAR ASSEMBLY SHEET (ISO 13485)",
        "modules": [
            {"id": "MOD-1", "bal": "1–4", "name": "Waist Spine, 6S1P BMS & GaitLite-4L", "comm": "XT30 · GH-4P (BMS/STO/CAN) · GH-6P", "torque": "4×M2.5 · 0.45 Nm", "lock": "Star-GND + Loctite 243", "qc": "5V/3.3V ICT TP · BLE 6.0 OK"},
            {"id": "MOD-2", "bal": "5–8", "name": "Bilateral Hip QDD Pod (6:1 + RU42)", "comm": "W2/W3 MF-3P · W4 GH-6P (AS5047P)", "torque": "M4×12 · 2.8 Nm", "lock": "Loctite 243 + Witness", "qc": "Backdrive < 0.25 Nm"},
            {"id": "MOD-3", "bal": "9–12", "name": "Telescoping Thigh Arm & 360° Cuff", "comm": "W4 Shd SPI Dorsal P-Clip", "torque": "M5×14 · 5.2 Nm", "lock": "G10 0.5mm + Witness", "qc": "Detent Pull ≥ 400 N"},
            {"id": "MOD-4", "bal": "13–16", "name": "PC-ABS Clamshell, O-Ring & EOL QC", "comm": "USB-C PD65W + CAN-FD Cap", "torque": "M3×8 · 0.8 Nm", "lock": "Brass Ins ≤ 0.7 Nm", "qc": "Mass ≤ 2.0 kg · Hi-Pot"},
        ],
    },
    "exo12dof": {
        "drawing_no": "EXO-ASM-STD-001",
        "title": "12-DOF EXO PRODUCTION MODULAR ASSEMBLY SHEET (ISO 13485)",
        "modules": [
            {"id": "MOD-1", "bal": "1–2", "name": "ASM-100 Pelvis & PelvicHub-8L", "comm": "XT60 · 58V Dock · M12 CAN · RS-485 · STO", "torque": "MAT-01 M5 · 9.8 Nm", "lock": "Nord-Lock X5 + 243", "qc": "Hi-Pot 4 kVAC · 20R PreChg"},
            {"id": "MOD-2", "bal": "3–4", "name": "ASM-200A QDD Actuator (×12)", "comm": "JointRing J_BUS_IN/OUT (GH-4P)", "torque": "MAT-02 M5 · 9.8 Nm", "lock": "Nord-Lock X5 + 243", "qc": "24V Brake Hold ≥ 120 Nm"},
            {"id": "MOD-3", "bal": "5–6", "name": "ASM-300 Thigh Telescoping (×2)", "comm": "W2/W4/W6 Raceway (140 mm Loop)", "torque": "MAT-03 M4 · 4.9 Nm", "lock": "0.5mm G10 + X4", "qc": "1,000 N Axial Proof Pull"},
            {"id": "MOD-4", "bal": "7–8", "name": "ASM-400 Shank Telescoping (×2)", "comm": "W6/W7 CAN-FD (140 mm Loop)", "torque": "MAT-04 M5 · 9.8 Nm", "lock": "0.5mm G10 + X5", "qc": "0 Pinch @ Full ROM"},
            {"id": "MOD-5", "bal": "9–10", "name": "ASM-500 AFO & 4-Ch GRF Pod (×2)", "comm": "4× GRF GH-4P + 120Ω Term", "torque": "MAT-06 M4 · 4.9 Nm", "lock": "Nord-Lock X4 + EPDM", "qc": "24-bit Zero ≤ ±0.5 N"},
            {"id": "MOD-6", "bal": "11–12", "name": "EXO-ID Covers & CrutchUI-2L", "comm": "W11 RS-485 + Sealed Bulkheads", "torque": "M4=1.6 / M3=0.8 Nm", "lock": "Brass Ins ≤ 0.7 Nm", "qc": "SWD Flash + Asym FAT"},
        ],
    },
}


def generate_factory_assembly_svg(spec: Dict[str, Any], out_svg: Path) -> Dict[str, Any]:
    W, H = 1400, 880
    mods = spec["modules"]
    n = max(1, len(mods))
    cols_g = 2 if n <= 4 else 3
    rows_g = (n + cols_g - 1) // cols_g
    cw = (W - 84 - (cols_g - 1) * 16) // cols_g
    ch = 200 if rows_g == 2 else 160

    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<text x="42" y="52" font-family="sans-serif" font-size="21" font-weight="bold">{html.escape(spec["title"])}</text>',
        f'<text x="42" y="73" font-family="sans-serif" font-size="11.5" fill="#444444">DWG NO: {html.escape(spec["drawing_no"])} · White-Paper ISO 128 Shop-Floor Format · Mandatory Sensor Comm &amp; Torque Gates</text>',
        f'<line x1="34" y1="88" x2="{W-34}" y2="88" stroke="#0A0A0A" stroke-width="1"/>',
    ]

    for i, m in enumerate(mods):
        r, c = i // cols_g, i % cols_g
        x = 42 + c * (cw + 16)
        y = 108 + r * (ch + 16)
        p.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<rect x="{x}" y="{y}" width="{cw}" height="28" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<text x="{x+10}" y="{y+18}" font-family="sans-serif" font-size="12" font-weight="bold">{html.escape(m["id"])} · {html.escape(m["name"])}</text>')
        # Circular ISO callout balloon + dashed assembly axis
        bx, by = x + cw - 30, y + 58
        p.append(f'<line x1="{x+20}" y1="{y+98}" x2="{x+cw-24}" y2="{y+98}" stroke="#555555" stroke-width="1" stroke-dasharray="8,4,2,4"/>')
        p.append(f'<circle cx="{bx}" cy="{by}" r="16" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
        p.append(f'<text x="{bx}" y="{by+4}" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="bold">{html.escape(m["bal"])}</text>')
        p.append(f'<text x="{x+14}" y="{y+64}" font-family="sans-serif" font-size="10.5" fill="#111111">Sensor/Comm: {html.escape(m["comm"])}</text>')
        p.append(f'<text x="{x+14}" y="{y+130}" font-family="sans-serif" font-size="10.5" font-weight="bold">Torque: {html.escape(m["torque"])} · {html.escape(m["lock"])}</text>')
        p.append(f'<text x="{x+14}" y="{y+156}" font-family="sans-serif" font-size="10" fill="#222222">QC Gate: {html.escape(m["qc"])}</text>')

    # Bottom Shop-Floor Routing & Torque Table
    ty = 570
    cols = [("BAL#", 70), ("MOD", 85), ("SUB-ASSEMBLY", 270), ("SENSOR COMM / CONNECTOR", 290), ("TORQUE", 155), ("LOCK / SEAL", 170), ("EOL / FAT QC", 220)]
    tw = sum(c[1] for c in cols)
    p.append(f'<rect x="42" y="{ty}" width="{tw}" height="28" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="1.1"/>')
    xc = 42
    for lbl, colw in cols:
        p.append(f'<text x="{xc+7}" y="{ty+18}" font-family="sans-serif" font-size="10" font-weight="bold">{lbl}</text>')
        xc += colw
    for ri, m in enumerate(mods):
        ry = ty + 28 + ri * 28
        fill = "#F8F8F8" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="42" y="{ry}" width="{tw}" height="28" fill="{fill}" stroke="#777777" stroke-width="0.6"/>')
        vals = [m["bal"], m["id"], m["name"], m["comm"], m["torque"], m["lock"], m["qc"]]
        xc = 42
        for v, (_, colw) in zip(vals, cols):
            p.append(f'<text x="{xc+7}" y="{ry+18}" font-family="sans-serif" font-size="9.5">{html.escape(v)}</text>')
            xc += colw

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
