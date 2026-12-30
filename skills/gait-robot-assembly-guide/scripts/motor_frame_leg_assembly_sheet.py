#!/usr/bin/env python3
"""
Motor-to-Frame Coupling & Loctite Engineering Sheet + Detailed Leg Frame Assembly Sheet Generator.

Pure Python 3 standard library ONLY (zero third-party imports).
Produces white-paper ISO 128 / 5457 / 7200 A1-aspect vector .SVG drawings (1680 x 1188):
  - Sheet A (EXO-CPL-202 / GW1-CPL-202):
      2:1 Hatched Axial Cross-Section showing Proximal Frame <-> Spigot Pilot <->
      ISO 2338 Shear Dowels <-> 6x Star-Pattern SHCS <-> Finned Stator Housing <->
      Crossed-Roller Bearing (Loctite 609) <-> Planet Carrier <-> Output Dowels &
      SHCS <-> Distal Leg Frame + Hollow-Shaft Cable Tunnel + AS5047P 1.0 mm Airgap
      + Star-Pattern 1-4-2-5-3-6 Tightening & Shear-Dowel Load-Path Diagram
      + Complete Color-Coded Loctite & Retaining Compound Matrix (222/243/263/609/SF7649 + Plastic Ban)
  - Sheet B (EXO-ASM340-301 Rev 4.0 / GW1-LEG-301 Rev 4.0):
      Full Exploded Leg Frame Assembly (16-18 ISO balloons, dashed axes),
      Section A-A (CFRP + 0.5 mm G10 + Keyed Al7075 + Coronal-Neutral Y-Bored Detent),
      Section B-B (Split Clamp Collar + Cam Lever + ICR Slider / Passive Abd. Hinge),
      Step-by-Step Leg Assembly Sequence (L1..L6) & Fastener/Torque/Loctite Schedule.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


W, H = 1680, 1188
MARGIN = 26


def _e(v: Any) -> str:
    return html.escape(str(v))


def _hatch(x: float, y: float, w: float, h: float, step: float = 6.0, angle: int = 45, stroke: str = "#555555") -> List[str]:
    out: List[str] = []
    if w <= 0 or h <= 0:
        return out
    if angle == 45:
        c = step
        while c < w + h:
            x1 = x + max(0.0, c - h)
            y1 = y + min(h, c)
            x2 = x + min(w, c)
            y2 = y + max(0.0, c - w)
            out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="0.55"/>')
            c += step
    else:
        c = -h + step
        while c < w:
            pts: List[Tuple[float, float]] = []
            if 0 <= c <= w:
                pts.append((x + c, y))
            if 0 <= c + h <= w:
                pts.append((x + c + h, y + h))
            if 0 < -c < h:
                pts.append((x, y - c))
            if 0 < w - c < h:
                pts.append((x + w, y + w - c))
            if len(pts) >= 2:
                out.append(f'<line x1="{pts[0][0]:.1f}" y1="{pts[0][1]:.1f}" x2="{pts[1][0]:.1f}" y2="{pts[1][1]:.1f}" stroke="{stroke}" stroke-width="0.55"/>')
            c += step
    return out


def _balloon(x: float, y: float, tx: float, ty: float, num: str, r: float = 10.5) -> List[str]:
    return [
        f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="#111111" stroke-width="0.75"/>',
        f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="2.2" fill="#111111"/>',
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>',
        f'<text x="{x:.1f}" y="{y+3.3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.2" font-weight="bold">{_e(num)}</text>',
    ]


def _frame_svg_start(title: str, subtitle: str) -> List[str]:
    ix, iy, iw, ih = MARGIN + 14, MARGIN + 14, W - 2 * MARGIN - 28, H - 2 * MARGIN - 28
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        '  <marker id="arrR" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0.8 L5.5,3 L0,5.2 Z" fill="#111111"/></marker>',
        '  <marker id="arrL" markerWidth="6" markerHeight="6" refX="1" refY="3" orient="auto"><path d="M5.5,0.8 L0,3 L5.5,5.2 Z" fill="#111111"/></marker>',
        '  <marker id="arrRed" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0.8 L5.5,3 L0,5.2 Z" fill="#C62828"/></marker>',
        '  <marker id="arrBlu" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0.8 L5.5,3 L0,5.2 Z" fill="#1565C0"/></marker>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="{MARGIN}" y="{MARGIN}" width="{W-2*MARGIN}" height="{H-2*MARGIN}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="none" stroke="#0A0A0A" stroke-width="1.0"/>',
    ]
    for i in range(16):
        zx = ix + (i + 0.5) * (iw / 16.0)
        p.append(f'<text x="{zx:.1f}" y="{MARGIN+10.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
        p.append(f'<text x="{zx:.1f}" y="{H-MARGIN-3.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
    for j, ch in enumerate("ABCDEFGHIJKLM"):
        zy = iy + (j + 0.5) * (ih / 13.0)
        p.append(f'<text x="{MARGIN+7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')
        p.append(f'<text x="{W-MARGIN-7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')
    p.append(f'<text x="{ix+16}" y="{iy+27}" font-family="sans-serif" font-size="18.5" font-weight="bold" fill="#0A0A0A">{_e(title)}</text>')
    p.append(f'<text x="{ix+16}" y="{iy+44}" font-family="sans-serif" font-size="10.0" fill="#444444">{_e(subtitle)}</text>')
    p.append(f'<line x1="{ix}" y1="{iy+54}" x2="{ix+iw}" y2="{iy+54}" stroke="#0A0A0A" stroke-width="1.1"/>')
    return p


def _title_block(p: List[str], x: float, y: float, w: float, h: float, project: str, dwg_no: str, dwg_title: str, sheet_idx: str) -> None:
    p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{x+w/2:.1f}" y="{y+16:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">MANUFACTURING ASSEMBLY STANDARD — ISO 13485</text>')
    p.append(f'<text x="{x+10:.1f}" y="{y+40:.1f}" font-family="sans-serif" font-size="7.0" fill="#555555">PROJECT</text>')
    p.append(f'<text x="{x+10:.1f}" y="{y+55:.1f}" font-family="sans-serif" font-size="9.2" font-weight="bold">{_e(project)}</text>')
    p.append(f'<line x1="{x:.1f}" y1="{y+64:.1f}" x2="{x+w:.1f}" y2="{y+64:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{x+10:.1f}" y="{y+78:.1f}" font-family="sans-serif" font-size="7.0" fill="#555555">DRAWING TITLE</text>')
    p.append(f'<text x="{x+10:.1f}" y="{y+93:.1f}" font-family="sans-serif" font-size="9.0" font-weight="bold">{_e(dwg_title)}</text>')
    p.append(f'<line x1="{x:.1f}" y1="{y+104:.1f}" x2="{x+w:.1f}" y2="{y+104:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    cols = [("DWG NO", dwg_no, 118), ("SCALE", "2:1 / NTS", 72), ("SIZE", "A1", 44), ("REV", "4.0", 44), ("SHEET", sheet_idx, w - 278)]
    xc = x
    for lbl, val, cw in cols:
        p.append(f'<line x1="{xc:.1f}" y1="{y+104:.1f}" x2="{xc:.1f}" y2="{y+h:.1f}" stroke="#0A0A0A" stroke-width="0.7"/>')
        p.append(f'<text x="{xc+6:.1f}" y="{y+118:.1f}" font-family="sans-serif" font-size="6.8" fill="#555555">{lbl}</text>')
        p.append(f'<text x="{xc+6:.1f}" y="{y+136:.1f}" font-family="sans-serif" font-size="9.0" font-weight="bold">{_e(val)}</text>')
        xc += cw


# ---------------------------------------------------------------------------
# Sheet A: Motor-to-Frame Coupling Cross-Section & Loctite Engineering Chart
# ---------------------------------------------------------------------------

def _coupling_spec(preset: str) -> Dict[str, Any]:
    if preset == "exo12dof":
        return {
            "filename": "EXO_Motor_Frame_Coupling_Loctite.svg",
            "drawing_no": "EXO-CPL-202",
            "title": "12-DOF EXO — MOTOR-TO-FRAME COUPLING, DOWEL LOAD PATH & LOCTITE STANDARD",
            "subtitle": "2:1 Hatched Axial Stack: PEL-103 Flange ↔ ASM-200A QDD (THK RB8016/6013) ↔ THG-301 Yoke · Star-Pattern Torque & Loctite 222/243/263/609",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "prox": "PEL-103 / THG-302",
            "prox_sub": "Al 7075-T651 · Ø74 H7 Spigot",
            "stator": "QDD-201 Housing",
            "stator_sub": "24 Fins · Ø80 H7 · Ø26 Bore",
            "crb": "THK RB8016 / RB6013",
            "out_flange": "QDD-202 Carrier",
            "out_sub": "PCD Ø52 · 2×Ø4 Dowel",
            "dist": "THG-301 / SHK-401",
            "dist_sub": "Al 7075 Clevis Yoke",
            "in_bolt": "6× M5×16 Gr 12.9 + NL-X5 · 9.8 Nm",
            "out_bolt": "6× M5×14 Gr 12.9 + NL-X5 · 9.8 Nm",
            "bore_lbl": "Ø26 mm Hollow Bore (W2/W4/W6 Harness)",
            "pcd_lbl": "PCD Ø68 / Ø52 (6×M5 + 2×Ø4 m6)",
            "interfaces": [
                ("MAT-01", "PEL-103 ↔ QDD-201 (Hip)", "Ø68 / Ø74 H7/g6", "2× Ø4×12 m6", "6×M5 Gr12.9 · 2.0D", "9.8 Nm + NL-X5", "Loctite 243 (Blue)", "DTI < 0.01 mm"),
                ("MAT-02", "QDD-202 ↔ THG-301 (Thigh)", "Ø52 / Ø42 H7/g6", "2× Ø4×10 m6", "6×M5 Gr12.9 · 2.0D", "9.8 Nm + NL-X5", "Loctite 243 (Blue)", "Witness Stripe"),
                ("MAT-03", "THG-302 ↔ QDD-201 (Knee)", "Ø68 / Ø74 H7/g6", "2× Ø3×10 m6", "6×M6×25 Gr12.9 Geomet", "9.8 Nm + DIN 125", "Loctite 243 (Blue)", "48V/24V-eq PWM Brake ≥120 Nm"),
                ("MAT-04", "QDD-202 ↔ SHK-401 (Shank)", "Ø52 / Ø42 H7/g6", "2× Ø4×10 m6", "6×M5 Gr12.9 · 2.0D", "9.8 Nm + NL-X5", "Loctite 243 (Blue)", "1,000 N Pull"),
                ("MAT-05", "SHK-402 ↔ QDD-200B (Ankle)", "Ø42 / Ø34 H7/g6", "2× Ø3×8 m6", "6×M4 Gr12.9 · 1.9D", "4.9 Nm + NL-X4", "Loctite 243 (Blue)", "0 Pinch Full ROM"),
                ("MAT-06", "QDD-200B ↔ FT-502B (Ti-6Al-4V)", "Ø42 / Ø34 H7/g6", "2× Ø3×8 m6", "6×M4 Gr12.9 · 2.0D", "4.9 Nm + NL-X4", "SF7649 + Loctite 243", "Passive Metal OK"),
            ],
            "dfa_note": "DFA Consolidation: 1,004 structural fasteners use 4 metric hex keys (M2.5/M3/M4/M5 ISO 4762). Dowels absorb shear so bolts stay compact (6× vs 12×).",
        }
    return {
        "filename": "GW1_Motor_Frame_Coupling_Loctite.svg",
        "drawing_no": "GW1-CPL-202",
        "title": "GAITLITE-W1 — MOTOR-TO-FRAME COUPLING, DOWEL LOAD PATH & LOCTITE STANDARD",
        "subtitle": "2:1 Hatched Axial Stack: LW-111 Waist Wing ↔ LW-201 Hip QDD (THK RB3510) ↔ LW-301 Output Arm · Star-Pattern Torque & Loctite 222/243/263/609",
        "project": "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)",
        "prox": "LW-111 Waist Wing",
        "prox_sub": "Al 7075-T6 · Ø54 H7 Pilot",
        "stator": "LW-201 QDD Pod",
        "stator_sub": "24 Fins · Ø68×20 · 6:1",
        "crb": "THK RB3510 CRB",
        "out_flange": "LW-208 Carrier",
        "out_sub": "PCD Ø35 · 2×Ø3 Dowel",
        "dist": "LW-301 Output Arm",
        "dist_sub": "Al 7075 + Ø6 Abd. Hinge",
        "in_bolt": "6× M3×10 Gr 12.9 · 1.5 Nm + 243",
        "out_bolt": "6× M3×8 Gr 12.9 · 1.5 Nm + 243",
        "bore_lbl": "Ø12 mm Sun Shaft + AS5047P Encoder Rear",
        "pcd_lbl": "PCD Ø58 / Ø35 (6×M3 + 2×Ø3 m6)",
        "interfaces": [
            ("GW-01", "LW-102 Spine ↔ LW-103 PCBA", "4× M2.5 Standoff", "2× Ø2.5 Poka", "4×M2.5 A4-80 · 2.0D", "0.45 Nm Dry/222", "Loctite 222 (Purple)", "Star-GND @ MH1"),
            ("GW-02", "LW-111 Wing ↔ LW-201 Stator", "Ø58 / Ø54 H7/g6", "2× Ø3×8 m6", "6×M3 Gr12.9 · 2.0D", "1.50 Nm + 243", "Loctite 243 (Blue)", "Runout < 0.015"),
            ("GW-03", "LW-208 Carrier ↔ LW-301 Arm", "Ø35 / Ø38.4 g6", "2× Ø3×8 m6", "6×M3 Gr12.9 · 2.0D", "1.50 Nm + 243", "Loctite 243 (Blue)", "Backdrive <0.25 Nm"),
            ("GW-04", "LW-304 Collar ↔ LW-302/303", "24.2×14.2 H7/g6", "Ø4.6 Detent", "1×M4 Gr12.9 · 2.0D", "3.00 Nm + 243", "G10 + 243 Metal Only", "Pull ≥ 400 N"),
            ("GW-05", "LW-201/204 Bearing Seats", "Ø24/Ø55 H7", "—", "Press Fit + Film", "Arbor Press", "Loctite 609 (Green)", "Zero Race Leak"),
            ("GW-06", "LW-104/308 PC/ABS & Al 7075", "Al 7075 Direct Tap", "Key Rib", "4×M3×12 + DIN 125", "0.70–0.80 Nm", "NO LOCTITE on Plastic!", "No Stress Crack"),
        ],
        "dfa_note": "DFA Consolidation: Total 62 machine screws consolidated to 3 metric hex keys (M2.5=4, M3=44, M4=14). Zero loose nuts on daily-wearable outer frame.",
    }


def _render_coupling_svg(preset: str) -> str:
    s = _coupling_spec(preset)
    ix, iy, iw, ih = MARGIN + 14, MARGIN + 14, W - 2 * MARGIN - 28, H - 2 * MARGIN - 28
    p = _frame_svg_start(s["title"], s["subtitle"])

    # --- Top-Left Panel: 2:1 Hatched Axial Cross-Section of Motor-to-Frame Stack ---
    lx, ly, lw, lh = ix + 14, iy + 68, 980.0, 490.0
    p.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{lh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="24" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{lx+10:.1f}" y="{ly+16:.1f}" font-family="sans-serif" font-size="10.0" font-weight="bold">VIEW A — 2:1 AXIAL COUPLING CROSS-SECTION (PROXIMAL FRAME ↔ QDD MOTOR ↔ CRB ↔ DISTAL LEG FRAME)</text>')

    cy = ly + 250.0
    # Centerline axis
    p.append(f'<line x1="{lx+45:.1f}" y1="{cy:.1f}" x2="{lx+lw-45:.1f}" y2="{cy:.1f}" stroke="#222222" stroke-width="0.7" stroke-dasharray="14,4,2,4"/>')

    # Layer X boundaries (symmetric upper & lower cross-section around hollow bore!)
    bore_hh = 44.0
    # 1. Proximal Frame Flange (x=150..215)
    fx = lx + 125.0
    fw = 68.0
    p.append(f'<rect x="{fx:.1f}" y="{cy-142:.1f}" width="{fw:.1f}" height="{142-bore_hh:.1f}" fill="#F3F4F6" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.extend(_hatch(fx, cy - 142, fw, 142 - bore_hh, step=7.0, angle=45, stroke="#666666"))
    p.append(f'<rect x="{fx:.1f}" y="{cy+bore_hh:.1f}" width="{fw:.1f}" height="{142-bore_hh:.1f}" fill="#F3F4F6" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.extend(_hatch(fx, cy + bore_hh, fw, 142 - bore_hh, step=7.0, angle=45, stroke="#666666"))
    # Spigot pilot recess (female H7) mating QDD male g6
    p.append(f'<rect x="{fx+fw-14:.1f}" y="{cy-116:.1f}" width="14" height="16" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<rect x="{fx+fw-14:.1f}" y="{cy+100:.1f}" width="14" height="16" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.1"/>')

    # 2. Finned QDD Stator Housing (x=fx+fw..+230)
    qx = fx + fw
    qw = 230.0
    p.append(f'<rect x="{qx:.1f}" y="{cy-150:.1f}" width="{qw:.1f}" height="46" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.extend(_hatch(qx, cy - 150, qw, 46, step=8.0, angle=135, stroke="#3B6EA5"))
    p.append(f'<rect x="{qx:.1f}" y="{cy+104:.1f}" width="{qw:.1f}" height="46" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.extend(_hatch(qx, cy + 104, qw, 46, step=8.0, angle=135, stroke="#3B6EA5"))
    # Spigot male pilot protruding left into Proximal Frame
    p.append(f'<rect x="{qx-14:.1f}" y="{cy-116:.1f}" width="14" height="16" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{qx-14:.1f}" y="{cy+100:.1f}" width="14" height="16" fill="#E3F2FD" stroke="#0A0A0A" stroke-width="1.2"/>')
    # Cooling fins along outer OD
    for fi in range(11):
        fin_x = qx + 16 + fi * 19
        p.append(f'<rect x="{fin_x:.1f}" y="{cy-164:.1f}" width="7" height="14" fill="#CFD8DC" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<rect x="{fin_x:.1f}" y="{cy+150:.1f}" width="7" height="14" fill="#CFD8DC" stroke="#0A0A0A" stroke-width="0.9"/>')

    # 3. Internal Stator Coil + Rotor + Planetary Stage (visual cutaway inside housing)
    p.append(f'<rect x="{qx+18:.1f}" y="{cy-104:.1f}" width="84" height="36" fill="#FFE0B2" stroke="#8D4B00" stroke-width="1.1"/>')
    p.append(f'<rect x="{qx+18:.1f}" y="{cy+68:.1f}" width="84" height="36" fill="#FFE0B2" stroke="#8D4B00" stroke-width="1.1"/>')
    p.append(f'<text x="{qx+60:.1f}" y="{cy-83:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.5" font-weight="bold">STATOR/COIL</text>')
    # Planetary Gear block
    p.append(f'<rect x="{qx+116:.1f}" y="{cy-104:.1f}" width="92" height="44" fill="#ECEFF1" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<rect x="{qx+116:.1f}" y="{cy+60:.1f}" width="92" height="44" fill="#ECEFF1" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<text x="{qx+162:.1f}" y="{cy-79:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.5" font-weight="bold">PLANETARY</text>')
    # Green Loctite 609 marker strip on bearing seat
    p.append(f'<rect x="{qx+214:.1f}" y="{cy-104:.1f}" width="16" height="44" fill="#C8E6C9" stroke="#1B5E20" stroke-width="1.3"/>')
    p.append(f'<rect x="{qx+214:.1f}" y="{cy+60:.1f}" width="16" height="44" fill="#C8E6C9" stroke="#1B5E20" stroke-width="1.3"/>')
    p.append(f'<line x1="{qx+214:.1f}" y1="{cy-104:.1f}" x2="{qx+230:.1f}" y2="{cy-60:.1f}" stroke="#1B5E20" stroke-width="0.9"/>')
    p.append(f'<line x1="{qx+230:.1f}" y1="{cy-104:.1f}" x2="{qx+214:.1f}" y2="{cy-60:.1f}" stroke="#1B5E20" stroke-width="0.9"/>')

    # 4. Crossed-Roller Bearing (THK RB8016/RB3510) + Output Planet Carrier Flange
    ox = qx + qw + 14.0
    ow = 66.0
    p.append(f'<rect x="{ox:.1f}" y="{cy-132:.1f}" width="{ow:.1f}" height="{132-bore_hh:.1f}" fill="#FFF8E1" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.extend(_hatch(ox, cy - 132, ow, 132 - bore_hh, step=7.0, angle=45, stroke="#8D6E63"))
    p.append(f'<rect x="{ox:.1f}" y="{cy+bore_hh:.1f}" width="{ow:.1f}" height="{132-bore_hh:.1f}" fill="#FFF8E1" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.extend(_hatch(ox, cy + bore_hh, ow, 132 - bore_hh, step=7.0, angle=45, stroke="#8D6E63"))
    # Output CRB outer seal lip
    p.append(f'<rect x="{qx+qw:.1f}" y="{cy-132:.1f}" width="14" height="32" fill="#E0E0E0" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{qx+qw:.1f}" y="{cy+100:.1f}" width="14" height="32" fill="#E0E0E0" stroke="#0A0A0A" stroke-width="1.2"/>')

    # 5. Distal Leg Frame Clevis Flange (x=ox+ow..+70)
    dx = ox + ow
    dw = 72.0
    p.append(f'<rect x="{dx:.1f}" y="{cy-142:.1f}" width="{dw:.1f}" height="{142-bore_hh:.1f}" fill="#F3F4F6" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.extend(_hatch(dx, cy - 142, dw, 142 - bore_hh, step=7.0, angle=135, stroke="#555555"))
    p.append(f'<rect x="{dx:.1f}" y="{cy+bore_hh:.1f}" width="{dw:.1f}" height="{142-bore_hh:.1f}" fill="#F3F4F6" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.extend(_hatch(dx, cy + bore_hh, dw, 142 - bore_hh, step=7.0, angle=135, stroke="#555555"))

    # 6. FASTENERS & SHEAR DOWELS (color-coded Loctite 243 Blue!)
    # Input bolt (top) + Nord-Lock X5 washer + Loctite 243 thread band
    p.append(f'<rect x="{fx-18:.1f}" y="{cy-134:.1f}" width="18" height="22" fill="#212121" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<rect x="{fx-2:.1f}" y="{cy-135:.1f}" width="5" height="24" fill="#FFD54F" stroke="#0A0A0A" stroke-width="0.7"/>')
    p.append(f'<rect x="{fx+3:.1f}" y="{cy-129:.1f}" width="108" height="12" fill="#424242" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<rect x="{qx+14:.1f}" y="{cy-129:.1f}" width="26" height="12" fill="#1565C0" stroke="#0D47A1" stroke-width="0.8"/>')  # Blue Loctite 243!
    # Input shear dowel (bottom)
    p.append(f'<rect x="{fx+fw-22:.1f}" y="{cy+118:.1f}" width="44" height="12" rx="2" fill="#90A4AE" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<text x="{fx+fw:.1f}" y="{cy+127:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.4" font-weight="bold">DOWEL</text>')

    # Output bolt (top) + Loctite 243 blue band
    p.append(f'<rect x="{dx+dw:.1f}" y="{cy-126:.1f}" width="16" height="22" fill="#212121" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<rect x="{dx+dw-4:.1f}" y="{cy-127:.1f}" width="4" height="24" fill="#FFD54F" stroke="#0A0A0A" stroke-width="0.7"/>')
    p.append(f'<rect x="{ox+22:.1f}" y="{cy-121:.1f}" width="114" height="12" fill="#424242" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<rect x="{ox+24:.1f}" y="{cy-121:.1f}" width="24" height="12" fill="#1565C0" stroke="#0D47A1" stroke-width="0.8"/>')
    # Output shear dowel (bottom)
    p.append(f'<rect x="{ox+ow-20:.1f}" y="{cy+110:.1f}" width="40" height="12" rx="2" fill="#90A4AE" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<text x="{ox+ow:.1f}" y="{cy+119:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.4" font-weight="bold">DOWEL</text>')

    # Ti-6Al-4V ROM hard-stop pin (Red Loctite 263!)
    p.append(f'<rect x="{qx+qw-4:.1f}" y="{cy-164:.1f}" width="14" height="24" fill="#C62828" stroke="#7F0000" stroke-width="1.0"/>')
    # Hollow-shaft cable bundle through bore
    p.append(f'<path d="M {lx+60:.1f},{cy-10:.1f} L {dx+dw+90:.1f},{cy-10:.1f}" fill="none" stroke="#37474F" stroke-width="6.5" stroke-dasharray="12,3"/>')
    p.append(f'<path d="M {lx+60:.1f},{cy+8:.1f} L {dx+dw+90:.1f},{cy+8:.1f}" fill="none" stroke="#E65100" stroke-width="4.5"/>')
    p.append(f'<rect x="{qx-2:.1f}" y="{cy-8:.1f}" width="234" height="15" rx="3" fill="#FFFFFF" stroke="#555555" stroke-width="0.6"/>')
    p.append(f'<text x="{qx+115:.1f}" y="{cy+2.8:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.9" font-weight="bold" fill="#0A0A0A">{_e(s["bore_lbl"])}</text>')

    # AS5047P encoder airgap callout box on right side
    enc_x = dx + dw + 40
    p.append(f'<rect x="{enc_x:.1f}" y="{cy-82:.1f}" width="190" height="60" rx="4" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<text x="{enc_x+10:.1f}" y="{cy-64:.1f}" font-family="sans-serif" font-size="8.2" font-weight="bold">AS5047P ENCODER &amp; ROM</text>')
    p.append(f'<text x="{enc_x+10:.1f}" y="{cy-50:.1f}" font-family="sans-serif" font-size="7.6">Airgap: 1.0 ± 0.15 mm</text>')
    p.append(f'<text x="{enc_x+10:.1f}" y="{cy-37:.1f}" font-family="sans-serif" font-size="7.6">Check 14-bit zero @ 0°</text>')
    p.append(f'<text x="{enc_x+10:.1f}" y="{cy-26:.1f}" font-family="sans-serif" font-size="7.3" fill="#C62828">ROM Pin: Loctite 263 (Red)</text>')

    # ISO Callout Balloons
    p.extend(_balloon(fx - 26, cy - 180, fx - 10, cy - 134, "1"))
    p.extend(_balloon(fx + 34, cy - 196, fx + 34, cy - 142, "2"))
    p.extend(_balloon(qx + 40, cy - 200, qx + 27, cy - 129, "3"))
    p.extend(_balloon(qx + 150, cy - 200, qx + 150, cy - 164, "4"))
    p.extend(_balloon(qx + 225, cy - 200, qx + 225, cy - 164, "5"))
    p.extend(_balloon(ox + 34, cy - 196, ox + 34, cy - 132, "6"))
    p.extend(_balloon(dx + 36, cy - 196, dx + 36, cy - 142, "7"))
    p.extend(_balloon(dx + dw + 10, cy - 178, dx + dw + 8, cy - 126, "8"))
    p.extend(_balloon(fx + fw, cy + 188, fx + fw, cy + 130, "9"))
    p.extend(_balloon(ox + ow, cy + 188, ox + ow, cy + 122, "10"))
    p.extend(_balloon(qx + 222, cy + 188, qx + 222, cy + 104, "11"))

    # Compact Legend strip inside bottom of View A
    leg_y = ly + lh - 58
    p.append(f'<rect x="{lx+12:.1f}" y="{leg_y:.1f}" width="{lw-24:.1f}" height="48" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="0.8"/>')
    p.append(f'<text x="{lx+20:.1f}" y="{leg_y+16:.1f}" font-family="sans-serif" font-size="7.8"><tspan font-weight="bold">1</tspan> Input SHCS+NL ({_e(s["in_bolt"])})   <tspan font-weight="bold">2</tspan> {_e(s["prox"])} ({_e(s["prox_sub"])})   <tspan font-weight="bold">3</tspan> Blue Loctite 243 (2.0D engage)   <tspan font-weight="bold">4</tspan> {_e(s["stator"])}</text>')
    p.append(f'<text x="{lx+20:.1f}" y="{leg_y+30:.1f}" font-family="sans-serif" font-size="7.8"><tspan font-weight="bold">5</tspan> Red Loctite 263 ROM Hard-Stop (Ti-6Al-4V)   <tspan font-weight="bold">6</tspan> {_e(s["out_flange"])}   <tspan font-weight="bold">7</tspan> {_e(s["dist"])}   <tspan font-weight="bold">8</tspan> Output SHCS+NL ({_e(s["out_bolt"])})</text>')
    p.append(f'<text x="{lx+20:.1f}" y="{leg_y+43:.1f}" font-family="sans-serif" font-size="7.8"><tspan font-weight="bold">9–10</tspan> 2× ISO 2338 m6 Shear Dowel Pins (carry radial torque shear!)   <tspan font-weight="bold">11</tspan> Green Loctite 609 Bearing Retain ({_e(s["crb"])})</text>')

    # --- Top-Right Panel: Star-Pattern Bolt Tightening & Shear-Dowel Load-Path ---
    rx, ry, rw, rh = lx + lw + 16, ly, (ix + iw) - (lx + lw + 16) - 14, lh
    p.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="24" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{rx+10:.1f}" y="{ry+16:.1f}" font-family="sans-serif" font-size="9.6" font-weight="bold">VIEW B — STAR-PATTERN TORQUE &amp; SHEAR-DOWEL DFA</text>')

    bcx, bcy, br = rx + rw * 0.50, ry + 158.0, 92.0
    p.append(f'<circle cx="{bcx:.1f}" cy="{bcy:.1f}" r="{br+26:.1f}" fill="#F8F9FA" stroke="#0A0A0A" stroke-width="1.5"/>')
    p.append(f'<circle cx="{bcx:.1f}" cy="{bcy:.1f}" r="{br:.1f}" fill="none" stroke="#444444" stroke-width="0.7" stroke-dasharray="8,3,2,3"/>')
    p.append(f'<circle cx="{bcx:.1f}" cy="{bcy:.1f}" r="36" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.3"/>')
    p.append(f'<text x="{bcx:.1f}" y="{bcy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{_e(s["pcd_lbl"].split(" ")[0])} {_e(s["pcd_lbl"].split(" ")[1])}</text>')

    # 6 bolt sequence 1 -> 4 -> 2 -> 5 -> 3 -> 6
    order_angles = [(-90, "1"), (90, "2"), (-30, "3"), (150, "4"), (30, "5"), (-150, "6")]
    seq_pts: Dict[str, Tuple[float, float]] = {}
    for deg, lbl in order_angles:
        bx = bcx + br * math.cos(math.radians(deg))
        by = bcy + br * math.sin(math.radians(deg))
        seq_pts[lbl] = (bx, by)
    # Dashed star-pattern lines: 1->2->3->4->5->6
    for a, b in (("1", "2"), ("2", "3"), ("3", "4"), ("4", "5"), ("5", "6")):
        p.append(f'<line x1="{seq_pts[a][0]:.1f}" y1="{seq_pts[a][1]:.1f}" x2="{seq_pts[b][0]:.1f}" y2="{seq_pts[b][1]:.1f}" stroke="#1565C0" stroke-width="1.2" stroke-dasharray="5,3" marker-end="url(#arrBlu)"/>')
    for lbl, (bx, by) in seq_pts.items():
        p.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="14" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.4"/>')
        p.append(f'<text x="{bx:.1f}" y="{by+4:.1f}" text-anchor="middle" font-family="sans-serif" font-size="10.0" font-weight="bold">{lbl}</text>')
    # White pill over center bore so dashed star arrow never crosses PCD text
    p.append(f'<rect x="{bcx-32:.1f}" y="{bcy-9:.1f}" width="64" height="18" rx="4" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.6"/>')
    p.append(f'<text x="{bcx:.1f}" y="{bcy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{_e(s["pcd_lbl"].split(" ")[0])} {_e(s["pcd_lbl"].split(" ")[1])}</text>')
    # 2x ISO 2338 Dowel Pins at 0° / 180° (inside circle)
    for deg in (0, 180):
        dxp = bcx + (br - 32) * math.cos(math.radians(deg))
        dyp = bcy + (br - 32) * math.sin(math.radians(deg))
        p.append(f'<circle cx="{dxp:.1f}" cy="{dyp:.1f}" r="7.5" fill="#90A4AE" stroke="#0A0A0A" stroke-width="1.2"/>')
        p.append(f'<text x="{dxp:.1f}" y="{dyp+2.6:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.0" font-weight="bold">PIN</text>')

    # 3-Stage Torque & DFA explanation box
    ty = ry + 306.0
    p.append(f'<rect x="{rx+16:.1f}" y="{ty:.1f}" width="{rw-32:.1f}" height="166" rx="4" fill="#F8F9FA" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{rx+28:.1f}" y="{ty+20:.1f}" font-family="sans-serif" font-size="9.0" font-weight="bold">3-STAGE TORQUE &amp; FASTENER MINIMIZATION RULE</text>')
    lines = [
        "1. Finger-start ALL 6 bolts; confirm spigot H7/g6 sits flat (0.00 gap).",
        "2. Stage 1: 30% torque in star order (1 → 2 → 3 → 4 → 5 → 6).",
        "3. Stage 2: 70% torque, check dowel pins & zero flange tilt.",
        "4. Stage 3: 100% final torque + Dykem Cross-Check witness stripe.",
        "5. WHY DOWELS MATTER (DFA): 2× ISO 2338 m6 pins carry",
        "   radial torque shear → bolts carry pure axial preload only!",
        "   Result: 6 bolts match strength of 10–12 bolts with zero slip.",
        "6. SERVICE LIFE: Use Heli-Coil on Al flanges (> 5 teardown cycles).",
    ]
    for i, ln in enumerate(lines):
        p.append(f'<text x="{rx+28:.1f}" y="{ty+40+i*15.5:.1f}" font-family="sans-serif" font-size="8.0" fill="#111111">{_e(ln)}</text>')

    # --- Bottom-Left Table: COMPLETE COLOR-CODED LOCTITE MATRIX ---
    by = ly + lh + 16
    bt_w = 980.0
    bt_h = 330.0
    p.append(f'<rect x="{lx:.1f}" y="{by:.1f}" width="{bt_w:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{lx+10:.1f}" y="{by+16:.1f}" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">COMPLETE LOCTITE / RETAINING COMPOUND / ACTIVATOR SELECTION MATRIX (METAL vs PLASTIC SAFETY)</text>')
    l_cols = [("COLOR", 64), ("GRADE", 118), ("STRENGTH / TYPE", 135), ("TARGET JOINTS IN THIS ROBOT", 275), ("CURE (22°C)", 108), ("MANDATORY NOTE / BAN", 280)]
    l_rows = [
        ("#7B1FA2", "PURPLE", "Loctite 222", "Low (Removable)", "M2–M2.5 PCB standoffs, encoder bezel, small setscrews", "10 min / 24 h", "Easy disassembly w/ small hex key; no strip."),
        ("#1565C0", "BLUE", "Loctite 243", "Medium (Oil-Tolerant)", "ALL M3/M4/M5 motor↔frame, flange, rail, collar bolts", "10 min / 24 h", "PRIMARY STANDARD! Removable w/ hand tools."),
        ("#C62828", "RED", "Loctite 263", "High (Permanent)", "Ti-6Al-4V ROM hard-stop pins, permanent studs", "10 min / 24 h", "Requires 250°C heat to remove; never service bolt!"),
        ("#2E7D32", "GREEN", "Loctite 609 / 638", "Retaining (Cylindrical)", "6802ZZ / RB8016 / RB3510 bearing races, dowel hubs", "10 min / 24 h", "Thin film only! Keep away from rolling elements."),
        ("#00838F", "PRIMER", "Loctite SF 7649", "Activator / Primer", "Ti-6Al-4V (FT-502B), SS304/A4-80, Hard Anod. Al", "Flash 3–5 min", "REQUIRED on passive metals before 222/243/263!"),
        ("#D84315", "BANNED", "NO ANAEROBIC", "Plastic Crazing Hazard", "PC/ABS clamshell, PA12-CF30 cuffs/paddles, POM", "N/A — DO NOT USE", "USE brass heat-set inserts, Nyloc, or Loctite 425!"),
        ("#F9A825", "INSPECT", "Dykem Cross-Check", "Torque Witness Paint", "EVERY torqued structural fastener head + housing", "Touch dry 5 min", "Apply stripe immediately after final torque click."),
    ]
    hy = by + 24
    xc = lx
    p.append(f'<rect x="{lx:.1f}" y="{hy:.1f}" width="{bt_w:.1f}" height="22" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.9"/>')
    for lbl, cw_ in l_cols:
        p.append(f'<text x="{xc+6:.1f}" y="{hy+14.5:.1f}" font-family="sans-serif" font-size="7.8" font-weight="bold">{lbl}</text>')
        xc += cw_
    rh_row = 39.0
    for ri, (col, cname, grade, stype, target, cure, note) in enumerate(l_rows):
        ry_ = hy + 22 + ri * rh_row
        bg = "#FFF3E0" if cname == "BANNED" else ("#F8F9FA" if ri % 2 else "#FFFFFF")
        p.append(f'<rect x="{lx:.1f}" y="{ry_:.1f}" width="{bt_w:.1f}" height="{rh_row:.1f}" fill="{bg}" stroke="#777777" stroke-width="0.6"/>')
        xc = lx
        # Color chip
        p.append(f'<rect x="{xc+6:.1f}" y="{ry_+9:.1f}" width="52" height="20" rx="3" fill="{col}" stroke="#0A0A0A" stroke-width="0.7"/>')
        p.append(f'<text x="{xc+32:.1f}" y="{ry_+22.5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.8" font-weight="bold" fill="#FFFFFF">{cname}</text>')
        xc += l_cols[0][1]
        for val, (_, cw_) in zip((grade, stype, target, cure, note), l_cols[1:]):
            p.append(f'<text x="{xc+6:.1f}" y="{ry_+23:.1f}" font-family="sans-serif" font-size="7.8" font-weight="{"bold" if val == grade or cname == "BANNED" else "normal"}">{_e(val)}</text>')
            xc += cw_

    # --- Bottom-Right Table: Mating Interface Schedule ---
    p.append(f'<rect x="{rx:.1f}" y="{by:.1f}" width="{rw:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{rx+10:.1f}" y="{by+16:.1f}" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">MATING INTERFACE SCHEDULE (MOTOR ↔ FRAME)</text>')
    m_cols = [("ID", 52), ("INTERFACE", 150), ("PCD / FIT", 98), ("TORQUE / LOCK", 112), ("LOCTITE / QC", rw - 412)]
    xc = rx
    p.append(f'<rect x="{rx:.1f}" y="{hy:.1f}" width="{rw:.1f}" height="22" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.9"/>')
    for lbl, cw_ in m_cols:
        p.append(f'<text x="{xc+5:.1f}" y="{hy+14.5:.1f}" font-family="sans-serif" font-size="7.4" font-weight="bold">{_e(lbl)}</text>')
        xc += cw_
    mrh = 44.0
    for ri, row in enumerate(s["interfaces"]):
        ry_ = hy + 22 + ri * mrh
        bg = "#F8F9FA" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="{rx:.1f}" y="{ry_:.1f}" width="{rw:.1f}" height="{mrh:.1f}" fill="{bg}" stroke="#777777" stroke-width="0.6"/>')
        vals = [row[0], row[1], row[2], f"{row[5]}", f"{row[6]}"]
        xc = rx
        for v, (_, cw_) in zip(vals, m_cols):
            p.append(f'<text x="{xc+5:.1f}" y="{ry_+20:.1f}" font-family="sans-serif" font-size="7.5" font-weight="{"bold" if v == row[0] else "normal"}">{_e(v)}</text>')
            xc += cw_
        p.append(f'<text x="{rx+57:.1f}" y="{ry_+34:.1f}" font-family="sans-serif" font-size="6.9" fill="#555555">{_e(row[3])} · {_e(row[4])} · QC: {_e(row[7])}</text>')

    # --- Footer Band: DFA Note + Title Block ---
    fy = by + bt_h + 18
    fh = (iy + ih) - fy - 8
    nw = iw - 452
    p.append(f'<rect x="{lx:.1f}" y="{fy:.1f}" width="{nw:.1f}" height="{fh:.1f}" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<text x="{lx+14:.1f}" y="{fy+26:.1f}" font-family="sans-serif" font-size="10.0" font-weight="bold">FASTENER MINIMIZATION &amp; SHOP-FLOOR PRE-POWER-ON CHECK</text>')
    p.append(f'<text x="{lx+14:.1f}" y="{fy+50:.1f}" font-family="sans-serif" font-size="8.6">{_e(s["dfa_note"])}</text>')
    p.append(f'<text x="{lx+14:.1f}" y="{fy+72:.1f}" font-family="sans-serif" font-size="8.4">1. Degrease EVERY tapped hole &amp; bolt with 99% IPA before Loctite; verify thread engagement ≥ 1.8D–2.0D in Al 7075-T6.</text>')
    p.append(f'<text x="{lx+14:.1f}" y="{fy+92:.1f}" font-family="sans-serif" font-size="8.4">2. Wait 10 min fixture / 24 h full cure at 22°C BEFORE dynamic torque load testing or patient trials.</text>')
    p.append(f'<text x="{lx+14:.1f}" y="{fy+112:.1f}" font-family="sans-serif" font-size="8.4">3. NEVER place structural bolts inside polymer bosses without steel backing plate or ultrasonic/heat-set brass insert.</text>')

    _title_block(p, ix + iw - 426, fy, 412, fh, s["project"], s["drawing_no"], "MOTOR-FRAME COUPLING & LOCTITE", "CPL 1 of 1")
    p.append("</svg>")
    return "\n".join(p)


# ---------------------------------------------------------------------------
# Sheet B: Detailed Leg Frame Design & Exploded Assembly Sheet
# ---------------------------------------------------------------------------

def _leg_spec(preset: str) -> Dict[str, Any]:
    if preset == "exo12dof":
        return {
            "filename": "EXO_Sheet3_Legs_ASM300_400.svg",
            "drawing_no": "EXO-ASM340-301",
            "title": "12-DOF EXO — LEG FRAME DESIGN & EXPLODED ASSEMBLY (ASM-300 THIGH / ASM-400 SHANK)",
            "subtitle": "Rev 4.0 Full Exploded Stack (16 Balloons) · 0.5 mm G10 Galvanic Sleeve · Coronal-Neutral Y-Detent · ±15 mm Knee ICR Slider · L1–L6 Assembly",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "balloons": [
                ("1", "QDD-202 Hip Output Flange (PCD Ø52, 6×M5)"),
                ("2", "2× ISO 2338 Ø4×10 m6 Shear Dowel Pins"),
                ("3", "THG-301 Upper Hip Clevis Yoke (Al 7075)"),
                ("4", "THG-303 G10/GFRP 0.5 mm Upper Sleeve (>10 MΩ)"),
                ("5", "THG-304 CFRP T700 Strut (36×28×3.2, 8 mm Raceway)"),
                ("6", "THG-307 Teal Split-Clamp Collar + 2×M5 + Cam"),
                ("7", "THG-308 Ø6 17-4PH Detent Pin (Y-Neutral Axis!)"),
                ("8", "THG-305 Keyed Al 7075 Slider (360–480 mm, 10 Holes)"),
                ("9", "THG-309 PA12-CF30 Cuff + ISO 10993 TPU + Cam-Ratchet"),
                ("10", "THG-302 Lower Knee Clevis + MGN12H ±15 mm ICR"),
                ("11", "W2/W4/W6 Cable Loop (140 mm Service Slack)"),
                ("12", "QDD-200A Knee Actuator ↔ SHK-401 Upper Clevis"),
                ("13", "SHK-403/404 Shank G10 + CFRP Strut (340–460 mm)"),
                ("14", "SHK-405 Keyed Shank Slider + Lower Calf Cuff"),
                ("15", "SHK-402 Lower Ankle Clevis (PCD Ø42, 6×M4)"),
                ("16", "FT-502B Ti-6Al-4V L-Yoke (SF7649 + Loctite 243)"),
            ],
            "sec_b_title": "SECTION B–B — KNEE MGN12H ±15 mm ICR SLIDER & COLLAR",
            "sec_b_lines": [
                "Polycentric Knee Compensation: ±15 mm MGN12H linear",
                "rail cuts cuff shear force −36% (38.3 → 24.5 kPa PASS!).",
                "Collar: 2.0 mm pinch slit + 2× M5 Gr 12.9 + Loctite 243.",
                "Cam Lever: Tool-free 0 mm play lock + audible detent.",
            ],
            "steps": [
                ("L1", "Clean CFRP ends w/ IPA; epoxy-bond 0.5 mm G10 sleeves (THG-303/SHK-403) at BOTH joints.", "Epoxy Film", "> 10 MΩ DMM"),
                ("L2", "Press 2× ISO 2338 dowels into THG-301 / SHK-401; mate to QDD-202 PCD Ø52 spigot.", "Loctite 243 (Blue)", "6×M5 · 9.8 Nm NL-X5"),
                ("L3", "Slide keyed Al 7075 slider (THG-305) into G10+CFRP strut; install collar (THG-307) & Y-axis pin.", "Dry Slide / 243 ears", "1,000 N Pull Test"),
                ("L4", "Mount MGN12H ±15 mm ICR rail to THG-302 pocket (Ra 0.8); torque 8× M3×10 in star order.", "Loctite 243 + NL-X3", "Smooth ±15 mm travel"),
                ("L5", "Bolt PA12-CF30 cuffs (THG-309) via steel backing plates (NO Loctite on plastic!) & attach cam-ratchet strap.", "Nyloc / Dry Steel", "Zero pinch @ ROM"),
                ("L6", "Route W2/W4/W6 harness through dorsal 8 mm raceway w/ 140 mm slack loop to Shank & AFO.", "P-Clip + Braid", "0 N tension @ MAX"),
            ],
        }
    return {
        "filename": "GW1_Sheet8_Leg_Frame_Assembly.svg",
        "drawing_no": "GW1-LEG-301",
        "title": "GAITLITE-W1 — THIGH ARM, ABDUCTION HINGE & CUFF EXPLODED ASSEMBLY",
        "subtitle": "Rev 4.0 Full Exploded Stack (12 Balloons) · Ø6 Passive Abduction Hinge (±12°) · 0.5 mm G10 Sleeve · Tool-Free 60 mm Slider · L1–L6",
        "project": "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)",
        "balloons": [
            ("1", "LW-208 Planet Carrier Output Flange (PCD Ø35)"),
            ("2", "2× ISO 2338 Ø3×8 m6 Shear Dowel Pins"),
            ("3", "LW-301 CNC Hip Output Arm (6× M3 Gr 12.9)"),
            ("4", "Ø6 H7 Passive Abduction Hinge Pin (±12° Stop)"),
            ("5", "LW-302 G10/GFRP 0.5 mm Galvanic Sleeve (>10 MΩ)"),
            ("6", "LW-303 Aero-Oval CFRP T700 Thigh Blade (24×14)"),
            ("7", "LW-304 Teal Split-Clamp Collar (2.0 mm Slit, M4)"),
            ("8", "LW-305 Spring Detent Quick-Release Plunger (Ø4.6)"),
            ("9", "LW-306 Keyed Thigh Length Slider (19×9, 60 mm)"),
            ("10", "LW-307 Concentric Clevis Paddle Yoke (±8° Pivot)"),
            ("11", "LW-308 PA12-CF30 Paddle (124 cm², NO Loctite!)"),
            ("12", "LW-309..313 TPU Pad + 32 mm Twin-Tab QR Strap"),
        ],
        "sec_b_title": "SECTION B–B — Ø6 PASSIVE ABDUCTION HINGE (±12°)",
        "sec_b_lines": [
            "Allows natural hip abduction/adduction during daily walking",
            "and sit-to-stand without binding thigh blade against leg.",
            "Split Collar LW-304: 1× M4×14 Gr 12.9 (3.0 Nm + 243).",
            "Daily Fit: Pull LW-305 orange knob → 6×10 mm detents.",
        ],
        "steps": [
            ("L1", "Clean LW-303 CFRP blade end w/ IPA; bond LW-302 0.5 mm G10 sleeve inside socket.", "Epoxy Film", "> 10 MΩ DMM"),
            ("L2", "Seat 2× Ø3 dowels + mate LW-301 to LW-208 PCD Ø35 flange; star-torque 6× M3×8.", "Loctite 243 (Blue)", "1.50 Nm + Stripe"),
            ("L3", "Install Ø6 H7 passive abduction hinge pin w/ polymer thrust washers (±12° stop).", "Light PTFE Lube", "0 lateral play"),
            ("L4", "Slide keyed LW-306 slider into LW-303; tighten LW-304 collar (M4×14, 3.0 Nm).", "243 Metal Ear Only", "≥ 400 N Detent Pull"),
            ("L5", "Attach LW-307 yoke & LW-308 PA12-CF30 paddle (Nyloc/backing plate — NO Loctite!).", "Dry / Steel Plate", "±8° self-align OK"),
            ("L6", "Snap LW-309 TPU cushion, thread 32 mm twin-tab QR strap & clip W4 SPI cable dorsally.", "P-Clip + Slack", "0 pinch @ 60 mm"),
        ],
    }


def _render_leg_svg(preset: str) -> str:
    s = _leg_spec(preset)
    ix, iy, iw, ih = MARGIN + 14, MARGIN + 14, W - 2 * MARGIN - 28, H - 2 * MARGIN - 28
    p = _frame_svg_start(s["title"], s["subtitle"])

    # --- Left Panel: Exploded Leg Frame Assembly Stack ---
    lx, ly, lw, lh = ix + 14, iy + 68, 910.0, 620.0
    p.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{lh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="24" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{lx+10:.1f}" y="{ly+16:.1f}" font-family="sans-serif" font-size="9.8" font-weight="bold">EXPLODED LEG FRAME STACK (PROXIMAL HIP → DISTAL CUFF / ANKLE · DASHED ASSEMBLY AXIS)</text>')

    # Vertical dashed explosion centerline
    ax = lx + 230.0
    p.append(f'<line x1="{ax:.1f}" y1="{ly+46:.1f}" x2="{ax:.1f}" y2="{ly+lh-28:.1f}" stroke="#444444" stroke-width="0.8" stroke-dasharray="10,4,2,4"/>')

    # Draw distinct exploded mechanical shapes along vertical axis
    elems = [
        ("flange", 64, 18, "#E3F2FD", "1", "QDD Output Flange (PCD)"),
        ("dowels", 54, 12, "#90A4AE", "2", "2× ISO 2338 Dowel Pins"),
        ("clevis", 68, 42, "#CFD8DC", "3", "Upper Clevis Yoke (Al 7075)"),
        ("g10", 54, 16, "#DCEDC8", "4", "0.5 mm G10 Galvanic Sleeve"),
        ("cfrp", 46, 110, "#455A64", "5", "Aero-Oval CFRP T700 Strut"),
        ("collar", 66, 26, "#80DEEA", "6", "Split-Clamp Collar + Cam"),
        ("slider", 32, 108, "#ECEFF1", "8", "Keyed Al 7075 Slider (10H)"),
        ("lower", 72, 40, "#CFD8DC", "10", "Knee ICR / Paddle Yoke"),
        ("cuff", 118, 42, "#F5F5F5", "9", "PA12-CF30 Cuff + TPU + Strap"),
    ]
    curr_y = ly + 56.0
    for kind, ew, eh, col, bnum, note in elems:
        if kind == "dowels":
            p.append(f'<rect x="{ax-22:.1f}" y="{curr_y:.1f}" width="8" height="{eh}" fill="{col}" stroke="#0A0A0A" stroke-width="1.0"/>')
            p.append(f'<rect x="{ax+14:.1f}" y="{curr_y:.1f}" width="8" height="{eh}" fill="{col}" stroke="#0A0A0A" stroke-width="1.0"/>')
        elif kind == "cuff":
            p.append(f'<path d="M {ax-56:.1f},{curr_y+eh:.1f} Q {ax-56:.1f},{curr_y:.1f} {ax:.1f},{curr_y:.1f} Q {ax+56:.1f},{curr_y:.1f} {ax+56:.1f},{curr_y+eh:.1f} L {ax+42:.1f},{curr_y+eh:.1f} Q {ax+42:.1f},{curr_y+12:.1f} {ax:.1f},{curr_y+12:.1f} Q {ax-42:.1f},{curr_y+12:.1f} {ax-42:.1f},{curr_y+eh:.1f} Z" fill="{col}" stroke="#0A0A0A" stroke-width="1.3"/>')
        elif kind == "slider":
            p.append(f'<rect x="{ax-ew/2:.1f}" y="{curr_y:.1f}" width="{ew}" height="{eh}" rx="4" fill="{col}" stroke="#0A0A0A" stroke-width="1.3"/>')
            for hi in range(6):
                p.append(f'<circle cx="{ax:.1f}" cy="{curr_y+14+hi*16:.1f}" r="3.5" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
            # Detent pin arrow coming in from left
            p.append(f'<rect x="{ax-74:.1f}" y="{curr_y+10:.1f}" width="32" height="10" rx="2" fill="#FF7043" stroke="#0A0A0A" stroke-width="1.0"/>')
            p.append(f'<line x1="{ax-42:.1f}" y1="{curr_y+15:.1f}" x2="{ax-18:.1f}" y2="{curr_y+15:.1f}" stroke="#111111" stroke-width="0.8" marker-end="url(#arrR)"/>')
            p.extend(_balloon(ax - 102, curr_y + 15, ax - 74, curr_y + 15, "7"))
        elif kind == "cfrp":
            p.append(f'<rect x="{ax-ew/2:.1f}" y="{curr_y:.1f}" width="{ew}" height="{eh}" rx="6" fill="{col}" stroke="#0A0A0A" stroke-width="1.4"/>')
            # Raceway strip + cable loop on right side
            p.append(f'<rect x="{ax+ew/2-6:.1f}" y="{curr_y+8:.1f}" width="6" height="{eh-16}" fill="#263238"/>')
            p.append(f'<path d="M {ax+ew/2:.1f},{curr_y+14:.1f} C {ax+ew/2+48:.1f},{curr_y+30:.1f} {ax+ew/2+48:.1f},{curr_y+eh-24:.1f} {ax+ew/2:.1f},{curr_y+eh-10:.1f}" fill="none" stroke="#E65100" stroke-width="3.0" stroke-dasharray="6,2"/>')
            p.extend(_balloon(ax + 78, curr_y + eh * 0.52, ax + ew/2 + 34, curr_y + eh * 0.52, "11" if preset == "exo12dof" else "6"))
        else:
            p.append(f'<rect x="{ax-ew/2:.1f}" y="{curr_y:.1f}" width="{ew}" height="{eh}" rx="3" fill="{col}" stroke="#0A0A0A" stroke-width="1.3"/>')
        p.extend(_balloon(ax - 118 if kind != "slider" else ax + 78, curr_y + eh / 2, ax - ew/2 if kind != "slider" else ax + ew/2, curr_y + eh / 2, bnum))
        curr_y += eh + 18.0

    # Right column inside Left panel: Full Balloon BOM Key
    bx_list = lx + 430.0
    p.append(f'<rect x="{bx_list:.1f}" y="{ly+40:.1f}" width="464" height="{lh-56:.1f}" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<rect x="{bx_list:.1f}" y="{ly+40:.1f}" width="464" height="22" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.8"/>')
    p.append(f'<text x="{bx_list+10:.1f}" y="{ly+55:.1f}" font-family="sans-serif" font-size="8.6" font-weight="bold">EXPLODED PARTS BALLOON LIST (1–{len(s["balloons"])})</text>')
    row_step = min(32.0, (lh - 96) / len(s["balloons"]))
    for i, (bn, desc) in enumerate(s["balloons"]):
        ry_ = ly + 74 + i * row_step
        p.append(f'<circle cx="{bx_list+20:.1f}" cy="{ry_+4:.1f}" r="9.5" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
        p.append(f'<text x="{bx_list+20:.1f}" y="{ry_+7:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.6" font-weight="bold">{_e(bn)}</text>')
        p.append(f'<text x="{bx_list+38:.1f}" y="{ry_+7.5:.1f}" font-family="sans-serif" font-size="8.2" fill="#111111">{_e(desc)}</text>')

    # --- Right Top: Section A-A (Telescoping Tube + G10 + Neutral Y-Detent) ---
    rx, rw = lx + lw + 16, (ix + iw) - (lx + lw + 16) - 14
    s1y, s1h = ly, 302.0
    p.append(f'<rect x="{rx:.1f}" y="{s1y:.1f}" width="{rw:.1f}" height="{s1h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{rx:.1f}" y="{s1y:.1f}" width="{rw:.1f}" height="24" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{rx+10:.1f}" y="{s1y+16:.1f}" font-family="sans-serif" font-size="9.4" font-weight="bold">SECTION A–A (2:1) — CFRP + 0.5 mm G10 + Y-DETENT PIN</text>')
    scx, scy = rx + rw * 0.45, s1y + 150.0
    # Nested cross section: CFRP outer -> G10 green barrier -> Al 7075 keyed slider
    p.append(f'<rect x="{scx-110:.1f}" y="{scy-66:.1f}" width="220" height="132" rx="46" fill="#455A64" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.append(f'<rect x="{scx-92:.1f}" y="{scy-48:.1f}" width="184" height="96" rx="34" fill="#C5E1A5" stroke="#33691E" stroke-width="1.3"/>')
    p.append(f'<rect x="{scx-80:.1f}" y="{scy-38:.1f}" width="160" height="76" rx="26" fill="#ECEFF1" stroke="#0A0A0A" stroke-width="1.4"/>')
    # Y-axis horizontal detent pin through coronal neutral axis
    p.append(f'<rect x="{scx-140:.1f}" y="{scy-10:.1f}" width="280" height="20" rx="3" fill="#FFAB91" stroke="#BF360C" stroke-width="1.2"/>')
    p.append(f'<text x="{scx:.1f}" y="{scy+3.5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">Ø6.05 17-4PH PIN (Y-AXIS NEUTRAL!)</text>')
    # Raceway slot at top
    p.append(f'<rect x="{scx-24:.1f}" y="{scy-66:.1f}" width="48" height="14" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.0"/>')
    p.append(f'<text x="{scx:.1f}" y="{scy-76:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.8" font-weight="bold">8 mm CABLE RACEWAY (W2/W4/W6)</text>')
    p.append(f'<text x="{scx:.1f}" y="{s1y+s1h-20:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" fill="#1B5E20" font-weight="bold">GREEN = 0.5 mm G10/GFRP ISOLATION (&gt; 10 MΩ · ZERO GALVANIC PITTING)</text>')

    # --- Right Middle: Section B-B (ICR Slider or Passive Abduction Hinge) ---
    s2y, s2h = s1y + s1h + 16, 302.0
    p.append(f'<rect x="{rx:.1f}" y="{s2y:.1f}" width="{rw:.1f}" height="{s2h:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.2"/>')
    p.append(f'<rect x="{rx:.1f}" y="{s2y:.1f}" width="{rw:.1f}" height="24" fill="#EFEFEF" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{rx+10:.1f}" y="{s2y+16:.1f}" font-family="sans-serif" font-size="9.4" font-weight="bold">{_e(s["sec_b_title"])}</text>')
    # Simple schematic of linear slide rail / hinge
    bcx, bcy = rx + rw * 0.50, s2y + 114.0
    p.append(f'<rect x="{bcx-150:.1f}" y="{bcy-24:.1f}" width="300" height="48" rx="6" fill="#F5F5F5" stroke="#0A0A0A" stroke-width="1.3"/>')
    p.append(f'<rect x="{bcx-55:.1f}" y="{bcy-34:.1f}" width="110" height="68" rx="4" fill="#B2EBF2" stroke="#006064" stroke-width="1.4"/>')
    p.append(f'<text x="{bcx:.1f}" y="{bcy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.4" font-weight="bold">{"MGN12H ±15 mm" if preset == "exo12dof" else "Ø6 H7 ±12°"}</text>')
    p.append(f'<line x1="{bcx-120:.1f}" y1="{bcy:.1f}" x2="{bcx-60:.1f}" y2="{bcy:.1f}" stroke="#0A0A0A" stroke-width="1.1" marker-start="url(#arrL)"/>')
    p.append(f'<line x1="{bcx+60:.1f}" y1="{bcy:.1f}" x2="{bcx+120:.1f}" y2="{bcy:.1f}" stroke="#0A0A0A" stroke-width="1.1" marker-end="url(#arrR)"/>')
    for i, ln in enumerate(s["sec_b_lines"]):
        p.append(f'<text x="{rx+20:.1f}" y="{s2y+194+i*22:.1f}" font-family="sans-serif" font-size="8.4" fill="#111111">• {_e(ln)}</text>')

    # --- Bottom Band: Step-by-Step Leg Assembly Table + Title Block ---
    by = ly + lh + 16
    bh = (iy + ih) - by - 8
    tw = iw - 446
    p.append(f'<rect x="{lx:.1f}" y="{by:.1f}" width="{tw:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{lx+10:.1f}" y="{by+16:.1f}" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">STEP-BY-STEP LEG FRAME ASSEMBLY SEQUENCE (L1–L6 · LOCTITE &amp; QC GATES)</text>')
    cols = [("STEP", 52), ("ASSEMBLY ACTION (MOTOR ↔ LEG FRAME ↔ CUFF)", 620), ("LOCTITE / BARRIER", 180), ("TORQUE / QC GATE", tw - 852)]
    xc = lx
    hy = by + 24
    p.append(f'<rect x="{lx:.1f}" y="{hy:.1f}" width="{tw:.1f}" height="22" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.9"/>')
    for lbl, cw_ in cols:
        p.append(f'<text x="{xc+7:.1f}" y="{hy+14.5:.1f}" font-family="sans-serif" font-size="7.8" font-weight="bold">{_e(lbl)}</text>')
        xc += cw_
    srh = (bh - 50) / len(s["steps"])
    for ri, (st, act, loc, qc) in enumerate(s["steps"]):
        ry_ = hy + 22 + ri * srh
        bg = "#F8F9FA" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="{lx:.1f}" y="{ry_:.1f}" width="{tw:.1f}" height="{srh:.1f}" fill="{bg}" stroke="#777777" stroke-width="0.6"/>')
        xc = lx
        for val, (_, cw_) in zip((st, act, loc, qc), cols):
            p.append(f'<text x="{xc+7:.1f}" y="{ry_+srh*0.60:.1f}" font-family="sans-serif" font-size="8.0" font-weight="{"bold" if val == st else "normal"}">{_e(val)}</text>')
            xc += cw_

    _title_block(p, ix + iw - 420, by, 406, bh, s["project"], s["drawing_no"], "LEG FRAME DESIGN & ASSEMBLY", "LEG Rev 4.0")
    p.append("</svg>")
    return "\n".join(p)


def generate_motor_frame_and_leg_sheets(preset: str, out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    presets = ["exo12dof", "gaitlite"] if preset == "all" else [preset]
    written: List[str] = []
    for pr in presets:
        c_spec = _coupling_spec(pr)
        c_path = out_dir / c_spec["filename"]
        c_path.write_text(_render_coupling_svg(pr), encoding="utf-8")
        written.append(str(c_path))

        l_spec = _leg_spec(pr)
        l_path = out_dir / l_spec["filename"]
        l_path.write_text(_render_leg_svg(pr), encoding="utf-8")
        written.append(str(l_path))

    return {
        "ok": True,
        "preset": preset,
        "sheet_count": len(written),
        "svg_paths": written,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Motor-to-Frame Coupling, Loctite & Detailed Leg Frame Assembly Generator")
    ap.add_argument("--preset", choices=["exo12dof", "gaitlite", "all"], default="all")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args(argv)
    rep = generate_motor_frame_and_leg_sheets(args.preset, args.out_dir)
    print(json.dumps(rep, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
