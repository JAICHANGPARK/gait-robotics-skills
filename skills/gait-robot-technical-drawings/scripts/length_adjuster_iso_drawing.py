#!/usr/bin/env python3
"""
ISO 128 Length-Adjustment Mechanism Detail Drawing SVG Generator.

Pure Python 3 standard library ONLY.
Generates white-paper ISO 128 engineering detail sheets explaining exactly how
wearable robot length/width/height adjusters work:
  - MIN vs MAX telescoping stroke cutaway
  - 0.5 mm G10/GFRP galvanic isolation barrier (CFRP <-> Al 7075)
  - Dual-lock principle (positive shear detent pin + split clamp collar/cam lever)
  - Anti-rotation stadium cross-section (SECTION B-B)
  - Internal cable slack service loop (0 N tension at MAX stroke)
  - 4-step tool-free operation sequence & ISO 286 H7/g6 tolerance schedule table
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
        "drawing_no": "GW1-ADJ-701",
        "title": "GAITLITE-W1 LENGTH, WIDTH & STRAP ADJUSTERS (ISO 128)",
        "axes": [
            {"axis": "Waist Width (LW_111/112)", "range": "260–390 mm", "stroke": "130 mm", "pitch": "5 mm", "overlap": "54 mm", "lock": "Slotted Wing + Teal Clamp", "fit": "H8/g7", "sf": "≥ 8×", "slack": "45 mm"},
            {"axis": "Hip Fore-Aft AP (LW_111B)", "range": "±20 mm", "stroke": "40 mm", "pitch": "5 mm", "overlap": "28 mm", "lock": "AP Slider + Orange Pin", "fit": "H7/g6", "sf": "≥ 10×", "slack": "30 mm"},
            {"axis": "Thigh Length (LW_303–306)", "range": "380–440 mm", "stroke": "60 mm", "pitch": "10 mm", "overlap": "48 mm", "lock": "LW_305 Plunger + Split Collar", "fit": "H7/g6", "sf": "≥ 12×", "slack": "45 mm"},
            {"axis": "Waist Belt (LW_113–116)", "range": "68–118 cm", "stroke": "50 cm", "pitch": "Cont.", "overlap": "110 mm tail", "lock": "Twin-Tab QR + 3-Bar Ladder-Lock", "fit": "Webbing", "sf": "SF 122/21", "slack": "N/A"},
            {"axis": "Thigh Wrap (LW_310–313)", "range": "38–66 cm", "stroke": "28 cm", "pitch": "Cont.", "overlap": "80 mm tail", "lock": "Twin-Tab QR + 3-Bar + Hook-and-Loop", "fit": "Webbing", "sf": "SF 56/9.8", "slack": "N/A"},
        ],
        "steps": [
            ("1. LOOSEN M4", "Quarter-turn split collar"),
            ("2. PULL KNOB", "Retract Ø4.6 detent pin"),
            ("3. SLIDE 0–60", "Align 10 mm scale mark"),
            ("4. SNAP & LOCK", "Engage pin + M4 2.8 Nm"),
        ],
        "min_label": "MIN (380 mm)", "max_label": "MAX (440 mm)", "n_holes": 6, "slack_mm": 45, "min_overlap": 48,
    },
    "exo12dof": {
        "drawing_no": "EXO-ADJ-801",
        "title": "12-DOF EXO 6-AXIS LENGTH / WIDTH / HEIGHT ADJUSTERS (ISO 128)",
        "axes": [
            {"axis": "Pelvis Width (ASM-100)", "range": "310–430 mm", "stroke": "120 mm", "pitch": "5 mm", "overlap": "75 mm", "lock": "MGN12H Rail + Brass Rack + Cam", "fit": "H7/g6", "sf": "≥ 15×", "slack": "140 mm"},
            {"axis": "Thigh Length (ASM-300)", "range": "360–480 mm", "stroke": "120 mm", "pitch": "10 mm", "overlap": "95 mm", "lock": "Ø6 17-4PH Pin + Teal Collar + Cam", "fit": "H7/g6", "sf": "≥ 15×", "slack": "140 mm"},
            {"axis": "Shank Length (ASM-400)", "range": "340–460 mm", "stroke": "120 mm", "pitch": "10 mm", "overlap": "90 mm", "lock": "Ø6 17-4PH Pin + Teal Collar + Cam", "fit": "H7/g6", "sf": "≥ 15×", "slack": "140 mm"},
            {"axis": "Shoe Length (ASM-500)", "range": "220–300 mm", "stroke": "80 mm", "pitch": "5 mm", "overlap": "65 mm", "lock": "Dual Al7075 Rail + 2×Ø4 + 4×M4", "fit": "H7/g6", "sf": "≥ 10×", "slack": "100 mm"},
            {"axis": "Ankle Height (ASM-500)", "range": "65–95 mm", "stroke": "30 mm", "pitch": "5 mm", "overlap": "42 mm", "lock": "Ti-6Al-4V Serrated + 2×M5", "fit": "H7/g6", "sf": "≥ 10×", "slack": "50 mm"},
            {"axis": "Forefoot Width (ASM-500)", "range": "85–112 mm", "stroke": "27 mm", "pitch": "4.5 mm", "overlap": "40 mm", "lock": "Slotted Wings + Cam-Ratchet Strap", "fit": "H8/f7", "sf": "≥ 10×", "slack": "N/A"},
        ],
        "steps": [
            ("1. RELEASE CAM", "Open split collar clamp"),
            ("2. PULL Ø6 PIN", "Withdraw 17-4PH detent"),
            ("3. SLIDE TUBE", "Match 10 mm laser scale"),
            ("4. LOCK & CHECK", "Click pin + cam (0 play)"),
        ],
        "min_label": "MIN (360 mm)", "max_label": "MAX (480 mm)", "n_holes": 10, "slack_mm": 140, "min_overlap": 95,
    },
}


def generate_adjuster_svg(spec: Dict[str, Any], out_svg: Path) -> Dict[str, Any]:
    W, H = 1400, 880
    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#0A0A0A" stroke-width="1"/></pattern></defs>',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<text x="42" y="52" font-family="sans-serif" font-size="21" font-weight="bold">{html.escape(spec["title"])}</text>',
        f'<text x="42" y="73" font-family="sans-serif" font-size="11.5" fill="#444444">DWG NO: {html.escape(spec["drawing_no"])} · Dual-Lock (Detent Pin + Split Collar) · G10/GFRP Galvanic Barrier · 0 N Cable Tension</text>',
        f'<line x1="34" y1="88" x2="{W-34}" y2="88" stroke="#0A0A0A" stroke-width="1"/>',
    ]

    # MIN vs MAX cutaway schematics
    for yy, lbl, ext in [(185, spec["min_label"], 0), (345, spec["max_label"], 110)]:
        x0 = 130
        p.append(f'<text x="{x0-16}" y="{yy+5}" text-anchor="end" font-family="sans-serif" font-size="12" font-weight="bold">{html.escape(lbl)}</text>')
        # CFRP outer walls
        p.append(f'<rect x="{x0}" y="{yy-36}" width="320" height="12" fill="url(#hatch)" stroke="#0A0A0A" stroke-width="1.3"/>')
        p.append(f'<rect x="{x0}" y="{yy+24}" width="320" height="12" fill="url(#hatch)" stroke="#0A0A0A" stroke-width="1.3"/>')
        # G10 galvanic sleeve
        p.append(f'<rect x="{x0+220}" y="{yy-24}" width="100" height="5" fill="#BDBDBD" stroke="#0A0A0A" stroke-width="0.8"/>')
        p.append(f'<rect x="{x0+220}" y="{yy+19}" width="100" height="5" fill="#BDBDBD" stroke="#0A0A0A" stroke-width="0.8"/>')
        # Inner keyed Al7075 slider
        sx = x0 + 60 + ext
        p.append(f'<rect x="{sx}" y="{yy-18}" width="320" height="36" fill="#F8F8F8" stroke="#0A0A0A" stroke-width="1.4"/>')
        for hi in range(spec["n_holes"]):
            hx = sx + 30 + hi * (220 // max(1, spec["n_holes"] - 1))
            p.append(f'<circle cx="{hx}" cy="{yy}" r="6" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1"/>')
        # Detent pin + collar
        px = x0 + 275
        p.append(f'<rect x="{px-14}" y="{yy-42}" width="28" height="84" fill="none" stroke="#0A0A0A" stroke-width="2"/>')
        p.append(f'<rect x="{px-5}" y="{yy-56}" width="10" height="62" fill="#222222"/>')
        p.append(f'<rect x="{px-16}" y="{yy-64}" width="32" height="10" fill="#0A0A0A"/>')
        # Cable S-loop below raceway
        cy = yy + 48
        if ext == 0:
            p.append(f'<polyline points="{x0},{cy} {x0+140},{cy} {x0+175},{cy+24} {x0+210},{cy} {x0+245},{cy+24} {x0+280},{cy} {sx+320},{cy}" fill="none" stroke="#0A0A0A" stroke-width="2.4"/>')
            p.append(f'<text x="{x0+210}" y="{cy+40}" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="bold">Internal Cable Slack Loop ({spec["slack_mm"]} mm)</text>')
        else:
            p.append(f'<polyline points="{x0},{cy} {x0+210},{cy} {x0+255},{cy+12} {x0+300},{cy} {sx+320},{cy}" fill="none" stroke="#0A0A0A" stroke-width="2.4"/>')
            p.append(f'<text x="{x0+255}" y="{cy+30}" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="bold">20 mm Reserve (0 N Connector Pull!)</text>')
        p.append(f'<text x="{x0+135}" y="{yy-44}" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="bold">Min Overlap ≥ {spec["min_overlap"]} mm</text>')

    # SECTION B-B Anti-Rotation Stadium Inset
    bx, by = 1090, 250
    p.append(f'<rect x="{bx-140}" y="{by-120}" width="280" height="240" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.3"/>')
    p.append(f'<text x="{bx}" y="{by-95}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="bold">SECTION B–B (ANTI-ROTATION)</text>')
    p.append(f'<rect x="{bx-70}" y="{by-50}" width="140" height="90" rx="18" fill="url(#hatch)" stroke="#0A0A0A" stroke-width="1.8"/>')
    p.append(f'<rect x="{bx-54}" y="{by-34}" width="108" height="58" rx="12" fill="#BDBDBD" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<rect x="{bx-45}" y="{by-25}" width="90" height="40" rx="8" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.append(f'<rect x="{bx-36}" y="{by+40}" width="72" height="26" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<circle cx="{bx-14}" cy="{by+53}" r="7" fill="#333333"/>')
    p.append(f'<circle cx="{bx+14}" cy="{by+53}" r="5" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.append(f'<text x="{bx}" y="{by+85}" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="bold">Recessed Cable Raceway + G10 Sleeve</text>')
    p.append(f'<text x="{bx}" y="{by+103}" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#333333">ISO 286 H7/g6 Anti-Twist Flat Key</text>')

    # 4-Step operation boxes
    sy = 458
    sw = (W - 84 - 3 * 18) // 4
    for i, (h_txt, b_txt) in enumerate(spec["steps"]):
        sx = 42 + i * (sw + 18)
        p.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="68" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<text x="{sx+sw/2}" y="{sy+26}" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="bold">{html.escape(h_txt)}</text>')
        p.append(f'<text x="{sx+sw/2}" y="{sy+48}" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#333333">{html.escape(b_txt)}</text>')

    # Tolerance & safety schedule table
    ty = 562
    cols = [("AXIS", 230), ("RANGE", 125), ("STROKE", 95), ("PITCH", 85), ("OVERLAP", 100), ("DUAL-LOCK", 275), ("FIT", 90), ("SF", 110), ("SLACK", 100)]
    tw = sum(c[1] for c in cols)
    p.append(f'<rect x="42" y="{ty}" width="{tw}" height="28" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="1.1"/>')
    xc = 42
    for lbl, cw in cols:
        p.append(f'<text x="{xc+7}" y="{ty+18}" font-family="sans-serif" font-size="10.5" font-weight="bold">{lbl}</text>')
        xc += cw
    for ri, ax_row in enumerate(spec["axes"]):
        ry = ty + 28 + ri * 28
        fill = "#F8F8F8" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="42" y="{ry}" width="{tw}" height="28" fill="{fill}" stroke="#777777" stroke-width="0.6"/>')
        vals = [ax_row["axis"], ax_row["range"], ax_row["stroke"], ax_row["pitch"], ax_row["overlap"], ax_row["lock"], ax_row["fit"], ax_row["sf"], ax_row["slack"]]
        xc = 42
        for v, (_, cw) in zip(vals, cols):
            p.append(f'<text x="{xc+7}" y="{ry+18}" font-family="sans-serif" font-size="10">{html.escape(v)}</text>')
            xc += cw

    p.append("</svg>")
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text("\n".join(p), encoding="utf-8")
    return {"drawing_no": spec["drawing_no"], "axes_count": len(spec["axes"]), "svg_path": str(out_svg)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="ISO 128 Length-Adjuster Detail Drawing SVG Generator")
    ap.add_argument("--preset", choices=["gaitlite", "exo12dof"], default="exo12dof")
    ap.add_argument("--config-json", type=Path)
    ap.add_argument("--out-svg", type=Path, required=True)
    args = ap.parse_args(argv)

    spec = json.loads(args.config_json.read_text(encoding="utf-8")) if args.config_json else _PRESETS[args.preset]
    rep = generate_adjuster_svg(spec, args.out_svg)
    print(json.dumps({"ok": True, **rep}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
