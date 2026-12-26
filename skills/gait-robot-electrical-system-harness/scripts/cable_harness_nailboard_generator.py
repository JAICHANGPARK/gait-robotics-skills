#!/usr/bin/env python3
"""
Industrial ISO 128 Cable Harness Nailboard / Formboard SVG Generator.

Pure Python 3 standard library ONLY.
Reads any `wire_harness_cutlist.csv` (or built-in `--preset gaitlite|exo12dof`)
and produces:
  1. Factory-ready white-paper ISO 128 Nailboard / Formboard `.svg` with flat trunk
     & breakout branches, segment cut lengths, R_bend >= 8x OD, EMI zones A/B/C,
     per-module sensor comm pinout boxes, 360° shield drains & IPC/WHMA-A-620 cut table.
  2. Structured `harness_qa_manifest.json` for automated manufacturing checks.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


_PRESET_PINOUTS: Dict[str, List[Dict[str, Any]]] = {
    "gaitlite": [
        {"title": "J_ENC_L/R (JST-GH-6P)", "lines": ["P1: 3V3_DIG (Red)", "P2: GND (Blk)", "P3: DRV_SCK", "P4: DRV_MISO", "P5: MOSI / P6: CS"]},
        {"title": "J_BMS (JST-GH-4P)", "lines": ["P1: I2C_SDA (Blu)", "P2: I2C_SCL (Wht)", "P3: CHG_TS (Org)", "P4: GND (Blk)"]},
        {"title": "J_ESTOP (JST-GH-4P)", "lines": ["P1: 3V3_DIG (Red)", "P2: STO_RAW (Org)", "P3/4: GND (Blk)", "NC + 10k PD"]},
        {"title": "J_CAN (JST-GH-4P)", "lines": ["P1: CANH_EXT (Yel)", "P2: CANL_EXT (Grn)", "P3: 5V / P4: GND", "120R Split"]},
    ],
    "exo12dof": [
        {"title": "M12-D-4P / J_CAN_L/R", "lines": ["P1: CANH (120R)", "P2: CANL (120R)", "P3: STO_A_IN", "P4: GND + 360° Shd"]},
        {"title": "J_CRUTCH (RS-485 4P)", "lines": ["P1: 5V_OUT (Red)", "P2: GND (Blk)", "P3: RS485_A (Yel)", "P4: RS485_B (Grn)"]},
        {"title": "J_ESTOP (M8 / GH-6P)", "lines": ["P1/2: STO_A / GND", "P3/4: STO_B / GND", "P5/6: 3V3 / GND", "Dual-NC Cat.3"]},
        {"title": "GRF_CH1..4 (GH-4P)", "lines": ["P1: EXC+ 5VA", "P2: EXC- GND", "P3: SIG+", "P4: SIG-"]},
    ],
}

_PRESET_WIRES: Dict[str, List[Dict[str, str]]] = {
    "gaitlite": [
        {"Wire_ID": "W1", "From": "6S1P_PACK", "To": "J_BAT", "Class": "power", "Conductors": "2", "AWG": "16", "Cut_mm": "210", "Min_Bend_mm": "17.8", "Shielded": "False", "Connector_A": "XT30-F", "Connector_B": "XT30-M"},
        {"Wire_ID": "W2_L", "From": "J_MOT_L", "To": "L_HIP_QDD", "Class": "motor_phase", "Conductors": "3", "AWG": "16", "Cut_mm": "250", "Min_Bend_mm": "43.6", "Shielded": "False", "Connector_A": "MicroFit-3P", "Connector_B": "Solder-Pad"},
        {"Wire_ID": "W3_R", "From": "J_MOT_R", "To": "R_HIP_QDD", "Class": "motor_phase", "Conductors": "3", "AWG": "16", "Cut_mm": "250", "Min_Bend_mm": "43.6", "Shielded": "False", "Connector_A": "MicroFit-3P", "Connector_B": "Solder-Pad"},
        {"Wire_ID": "W4_L", "From": "J_ENC_L", "To": "L_AS5047P", "Class": "digital_bus", "Conductors": "6", "AWG": "26", "Cut_mm": "340", "Min_Bend_mm": "29.3", "Shielded": "True", "Connector_A": "JST-GH-6P", "Connector_B": "JST-GH-6P"},
        {"Wire_ID": "W4_R", "From": "J_ENC_R", "To": "R_AS5047P", "Class": "digital_bus", "Conductors": "6", "AWG": "26", "Cut_mm": "340", "Min_Bend_mm": "29.3", "Shielded": "True", "Connector_A": "JST-GH-6P", "Connector_B": "JST-GH-6P"},
        {"Wire_ID": "W5", "From": "J_ESTOP", "To": "NC_ESTOP", "Class": "safety_sto", "Conductors": "4", "AWG": "24", "Cut_mm": "320", "Min_Bend_mm": "12.6", "Shielded": "False", "Connector_A": "JST-GH-4P", "Connector_B": "JST-GH-4P"},
        {"Wire_ID": "W6_BMS", "From": "J_BMS", "To": "BMS_6S_4L", "Class": "digital_bus", "Conductors": "4", "AWG": "26", "Cut_mm": "160", "Min_Bend_mm": "14.0", "Shielded": "False", "Connector_A": "JST-GH-4P", "Connector_B": "JST-GH-4P"},
        {"Wire_ID": "W7_CAN", "From": "J_CAN", "To": "EXT_CANFD", "Class": "digital_bus", "Conductors": "4", "AWG": "24", "Cut_mm": "280", "Min_Bend_mm": "24.0", "Shielded": "True", "Connector_A": "JST-GH-4P", "Connector_B": "JST-GH-4P"},
    ],
    "exo12dof": [
        {"Wire_ID": "W1", "From": "15S2P_PACK", "To": "PELVIC_XT90", "Class": "power", "Conductors": "2", "AWG": "10", "Cut_mm": "320", "Min_Bend_mm": "32.7", "Shielded": "False", "Connector_A": "XT90-F", "Connector_B": "XT90-M"},
        {"Wire_ID": "W2/W3", "From": "PELVIC_HUB", "To": "L/R_6DOF_TRUNK", "Class": "power", "Conductors": "2", "AWG": "12", "Cut_mm": "1440", "Min_Bend_mm": "53.5", "Shielded": "False", "Connector_A": "MegaFit-2P", "Connector_B": "MegaFit-2P"},
        {"Wire_ID": "W4/W5", "From": "PELVIC_HUB", "To": "L/R_BRAKES", "Class": "brake", "Conductors": "2", "AWG": "16", "Cut_mm": "1380", "Min_Bend_mm": "35.6", "Shielded": "False", "Connector_A": "MicroFit-2P", "Connector_B": "MicroFit-2P"},
        {"Wire_ID": "W6/W7", "From": "J_CAN_L/R", "To": "HIP_KNEE_ANK_GRF", "Class": "digital_bus", "Conductors": "4", "AWG": "24", "Cut_mm": "1550", "Min_Bend_mm": "27.6", "Shielded": "True", "Connector_A": "M12-D-4P", "Connector_B": "JST-GH-4P"},
        {"Wire_ID": "W8/W9", "From": "FOOTGRF_4L", "To": "4X_LOADCELL", "Class": "analog_sensor", "Conductors": "6", "AWG": "26", "Cut_mm": "370", "Min_Bend_mm": "29.3", "Shielded": "True", "Connector_A": "JST-GH-6P", "Connector_B": "JST-GH-4P"},
        {"Wire_ID": "W10", "From": "J_ESTOP", "To": "DUAL_NC_PENDANT", "Class": "safety_sto", "Conductors": "4", "AWG": "22", "Cut_mm": "1840", "Min_Bend_mm": "15.6", "Shielded": "True", "Connector_A": "JST-GH-6P", "Connector_B": "M8-4P-STO"},
        {"Wire_ID": "W11", "From": "J_CRUTCH", "To": "CRUTCH_UI_2L", "Class": "digital_bus", "Conductors": "4", "AWG": "24", "Cut_mm": "1200", "Min_Bend_mm": "24.0", "Shielded": "True", "Connector_A": "JST-GH-4P", "Connector_B": "JST-GH-4P"},
        {"Wire_ID": "W12", "From": "58V_MED_DOCK", "To": "BMS_CHARGER_4L", "Class": "power", "Conductors": "3", "AWG": "14", "Cut_mm": "450", "Min_Bend_mm": "28.0", "Shielded": "False", "Connector_A": "MKDS-3P", "Connector_B": "MKDS-3P"},
    ],
}


def _emi_zone(cls: str) -> str:
    c = cls.lower()
    if c in ("power", "motor_phase"):
        return "Zone-A (High dV/dt)"
    if c in ("brake", "safety_sto"):
        return "Zone-B (Safety/Act)"
    return "Zone-C (Shielded Comm)"


def load_cutlist(csv_path: Path) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for r in csv.DictReader(fh):
            cut_m = r.get("Cut_Length_with_Slack_m") or r.get("Length_m") or "0.2"
            try:
                cut_mm = str(round(float(cut_m) * 1000.0))
            except ValueError:
                cut_mm = r.get("Cut_mm", "200")
            rows.append({
                "Wire_ID": (r.get("Wire_ID") or "").strip(),
                "From": (r.get("From") or "").strip(),
                "To": (r.get("To") or "").strip(),
                "Class": (r.get("Class") or "digital_bus").strip(),
                "Conductors": (r.get("Conductors") or "2").strip(),
                "AWG": (r.get("AWG") or "24").strip(),
                "Cut_mm": cut_mm,
                "Min_Bend_mm": (r.get("Min_Bend_Radius_mm") or "20.0").strip(),
                "Shielded": (r.get("Shielded") or "False").strip(),
                "Connector_A": (r.get("Connector_A") or "JST-GH").strip(),
                "Connector_B": (r.get("Connector_B") or "JST-GH").strip(),
            })
    return rows


def generate_nailboard_svg(
    wires: List[Dict[str, str]],
    title: str,
    pinouts: List[Dict[str, Any]],
    out_svg: Path,
    out_json: Optional[Path] = None,
) -> Dict[str, Any]:
    W, H = 1400, 920
    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<text x="44" y="54" font-family="sans-serif" font-size="22" font-weight="bold" fill="#0A0A0A">{html.escape(title)}</text>',
        '<text x="44" y="76" font-family="sans-serif" font-size="12" fill="#444444">ISO 128 Flat Formboard / Nailboard · IPC/WHMA-A-620 Class 2/3 · 3-Zone EMI Segregation · 360° Shield Drain</text>',
        f'<line x1="36" y1="90" x2="{W-36}" y2="90" stroke="#0A0A0A" stroke-width="1"/>',
    ]

    # Central Hub node + fanned harness branches
    cx, cy = 700, 290
    parts.append(f'<rect x="{cx-130}" y="{cy-38}" width="260" height="76" fill="#F2F2F2" stroke="#0A0A0A" stroke-width="1.8"/>')
    parts.append(f'<text x="{cx}" y="{cy-6}" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="bold">CENTRAL CONTROLLER / HUB</text>')
    parts.append(f'<text x="{cx}" y="{cy+16}" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#333333">360° EMC Shield Ground Terminated Here</text>')

    n = max(1, len(wires))
    for i, w in enumerate(wires):
        left = (i % 2 == 0)
        row = i // 2
        tx = 200 if left else 1200
        ty = 150 + row * 82
        sx = cx - 130 if left else cx + 130
        sy = cy - 20 + (row % 3) * 20
        shd = w.get("Shielded", "").lower() == "true"
        sw = 3.0 if w.get("Class") in ("power", "motor_phase") else 1.8
        parts.append(f'<polyline points="{sx},{sy} {cx + (-260 if left else 260)},{ty} {tx},{ty}" fill="none" stroke="#0A0A0A" stroke-width="{sw}"/>')
        if shd:
            parts.append(f'<polyline points="{sx},{sy-5} {cx + (-260 if left else 260)},{ty-5} {tx},{ty-5}" fill="none" stroke="#555555" stroke-width="1" stroke-dasharray="6,4"/>')
        bx = tx - 140 if left else tx
        parts.append(f'<rect x="{bx}" y="{ty-20}" width="140" height="40" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.2"/>')
        parts.append(f'<text x="{bx+70}" y="{ty-3}" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="bold">{html.escape(w["Wire_ID"])}: {html.escape(w["To"][:16])}</text>')
        parts.append(f'<text x="{bx+70}" y="{ty+12}" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#333333">{html.escape(w["Connector_B"])} · {html.escape(w["Cut_mm"])}mm</text>')
        mx = (sx + tx) // 2 + (-30 if left else 30)
        parts.append(f'<text x="{mx}" y="{ty-9}" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="bold" fill="#111111">{w["Conductors"]}×AWG{w["AWG"]} · R≥{w["Min_Bend_mm"]}</text>')

    # Pinout legend boxes
    if pinouts:
        pw = (W - 88 - (len(pinouts) - 1) * 14) // len(pinouts)
        py = 500
        for i, po in enumerate(pinouts):
            px = 44 + i * (pw + 14)
            parts.append(f'<rect x="{px}" y="{py}" width="{pw}" height="106" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.1"/>')
            parts.append(f'<rect x="{px}" y="{py}" width="{pw}" height="24" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.9"/>')
            parts.append(f'<text x="{px+pw/2}" y="{py+16}" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="bold">{html.escape(po["title"])}</text>')
            for li, ln in enumerate(po["lines"][:5]):
                parts.append(f'<text x="{px+10}" y="{py+40+li*15}" font-family="monospace" font-size="10">{html.escape(ln)}</text>')

    # Cut-list QA table
    ty = 630
    cols = [("WIRE", 90), ("FROM", 170), ("TO", 180), ("AWG", 100), ("CUT (mm)", 95), ("MIN R", 85), ("SHIELD / EMI", 210), ("CONN A ↔ B", 250)]
    x_cur = 44
    parts.append(f'<rect x="44" y="{ty}" width="{sum(c[1] for c in cols)}" height="24" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="1"/>')
    for lbl, cw in cols:
        parts.append(f'<text x="{x_cur+6}" y="{ty+16}" font-family="sans-serif" font-size="10.5" font-weight="bold">{lbl}</text>')
        x_cur += cw
    for ri, w in enumerate(wires[:10]):
        ry = ty + 24 + ri * 23
        fill = "#F8F8F8" if ri % 2 else "#FFFFFF"
        parts.append(f'<rect x="44" y="{ry}" width="{sum(c[1] for c in cols)}" height="23" fill="{fill}" stroke="#777777" stroke-width="0.5"/>')
        vals = [w["Wire_ID"], w["From"], w["To"], f'{w["Conductors"]}×AWG{w["AWG"]}', w["Cut_mm"], w["Min_Bend_mm"],
                ("360° Shd · " if w["Shielded"].lower() == "true" else "Unshd · ") + _emi_zone(w["Class"]),
                f'{w["Connector_A"]} ↔ {w["Connector_B"]}']
        x_cur = 44
        for val, (_, cw) in zip(vals, cols):
            parts.append(f'<text x="{x_cur+6}" y="{ry+15}" font-family="sans-serif" font-size="9.5">{html.escape(val)}</text>')
            x_cur += cw

    parts.append("</svg>")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(parts), encoding="utf-8")

    manifest = {
        "title": title,
        "wire_count": len(wires),
        "shielded_count": sum(1 for w in wires if w["Shielded"].lower() == "true"),
        "total_cut_length_mm": sum(float(w["Cut_mm"]) for w in wires if w["Cut_mm"].replace(".", "").isdigit()),
        "svg_path": str(out_svg),
        "wires": [{**w, "emi_zone": _emi_zone(w["Class"])} for w in wires],
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ISO 128 Cable Harness Nailboard SVG Generator")
    ap.add_argument("--preset", choices=["gaitlite", "exo12dof"], default="gaitlite")
    ap.add_argument("--cutlist-csv", type=Path, help="Optional wire_harness_cutlist.csv override")
    ap.add_argument("--out-svg", type=Path, required=True)
    ap.add_argument("--out-json", type=Path)
    args = ap.parse_args(argv)

    wires = load_cutlist(args.cutlist_csv) if args.cutlist_csv else _PRESET_WIRES[args.preset]
    pinouts = _PRESET_PINOUTS[args.preset]
    title = "GAITLITE-W1 CABLE HARNESS NAILBOARD (W1–W7)" if args.preset == "gaitlite" else "12-DOF EXO 3-ZONE EMI HARNESS NAILBOARD (W1–W12)"
    rep = generate_nailboard_svg(wires, title, pinouts, args.out_svg, args.out_json)
    print(json.dumps({"ok": True, "wire_count": rep["wire_count"], "svg": str(args.out_svg)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
