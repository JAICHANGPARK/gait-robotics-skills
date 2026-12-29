#!/usr/bin/env python3
"""Generate assembly-floor Male/Female Connector Mating Spec & Envelope SVG Sheet."""
from __future__ import annotations

import html
from pathlib import Path

OUT_SVG = Path(__file__).resolve().parent / "CONNECTOR_MATING_SPEC_AND_ENVELOPE_SHEET.svg"

# (code, title, board_gender, board_mpn, cable_gender, cable_mpn, crimp_note, mated_len, bend_clr, awg_rating, color)
FAMILIES = [
    ("CONN-01", "JST-GH 1.25mm (2/4/5/6/8P)", "Male R/A SMD", "SM0xB-GHS-TB", "Female Crimp", "GHR-0xV-S", "SSHL-002T-P0.2 (+15%)", 7.8, 12.0, "26-28 AWG · 50V/1A", "#3B82F6"),
    ("CONN-02", "JST-XH 2.50mm (2/8P)", "Male Shrouded", "S2B/S8B-XH-A", "Female Crimp", "XHP-2 / XHP-8", "SXH-001T-P0.6 (+15%)", 12.5, 16.0, "22-24 AWG · 250V/3A", "#0EA5E9"),
    ("CONN-03", "Phoenix MKDS 5.08mm (2/3P)", "Screw Block (F)", "MKDS 1.5 / 3", "Ferrule Pin (M)", "AI 1,5-8 / AI 2,5-8", "0.5-0.6 Nm torque", 16.0, 26.0, "12-16 AWG · 320-400V/17-24A", "#16A34A"),
    ("CONN-04", "AMASS XT60 (Vertical)", "Male Plug", "XT60-M", "Female Socket", "XT60H-F", "Solder + 4.5mm HS", 29.5, 32.0, "10-12 AWG · 500V/30A(60Ap)", "#EAB308"),
    ("CONN-05", "AMASS XT30PW-M (Horiz)", "Male Plug (-Y!)", "XT30PW-M", "Female Socket", "XT30U-F", "Solder + 3.2mm HS", 24.0, 24.0, "14-16 AWG · 500V/15A(30Ap)", "#F59E0B"),
    ("CONN-06", "USB Type-C 16P", "Female Receptacle", "GCT USB4105", "Male PD Plug", "USB-C 5A E-Marker", "Overmolded cable", 26.5, 28.0, "PD 20V/5A · 5V diag", "#64748B"),
    ("CONN-07", "RJ45 MagJack (EtherCAT)", "Female Jack", "ARJP11A-MA", "Male Shielded Plug", "CAT6A S/FTP T568B", "Factory STP patch", 38.0, 36.0, "100BASE-TX · 1.5kV iso", "#0F766E"),
    ("CONN-08", "SWD 2x5 1.27mm Keyed", "Male Shrouded", "FTSH-105-01-F-DV-K", "Female IDC 10P", "FFSD-05-D-06.00", "Pin-1 red stripe · ST-LINK", 11.8, 18.0, "28 AWG ribbon · 3.3V SWD", "#DC2626"),
    ("CONN-09", "Tag-Connect TC2030-NL", "PCB Gold Pads (DNP)", "TC2030-IDC-NL", "Male 6P Pogo Plug", "TC2030-CTX-NL", "+ TC2030-CLIP (Pin 40 RST)", 12.0, 22.0, "nRF52840 · 3.3V SWD", "#9333EA"),
]


def build_svg() -> str:
    W, H = 1480, 940
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="#0F172A"/>',
        '<rect x="20" y="20" width="1440" height="900" rx="12" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>',
        # Header banner
        '<rect x="20" y="20" width="1440" height="84" rx="12" fill="#0F172A"/>',
        '<rect x="20" y="84" width="1440" height="20" fill="#0F172A"/>',
        '<text x="48" y="60" font-family="Helvetica,Arial,sans-serif" font-size="23" font-weight="700" fill="#F8FAFC">ASSEMBLY-LINE CONNECTOR MATING SPEC &amp; 3D ENVELOPE SHEET (Rev 6.4)</text>',
        '<text x="48" y="86" font-family="Helvetica,Arial,sans-serif" font-size="13.5" fill="#94A3B8">Board-Side (Male/Header) &#8596; Cable-Side (Female/Plug) &#183; Mated Depth &amp; Bend Clearance &#183; Real Build123d STEP Catalog (CONN_01 .. CONN_10)</text>',
        # Column legend strip
        '<rect x="40" y="120" width="1400" height="32" rx="6" fill="#F1F5F9" stroke="#CBD5E1"/>',
        '<rect x="58" y="130" width="12" height="12" rx="2" fill="#E2E8F0" stroke="#334155" stroke-width="1.2"/>',
        '<text x="76" y="141" font-family="Helvetica,Arial,sans-serif" font-size="12" font-weight="700" fill="#334155">Board-Side (PCB Mounted)</text>',
        '<rect x="260" y="130" width="12" height="12" rx="2" fill="#3B82F6" stroke="#0F172A" stroke-width="1"/>',
        '<text x="278" y="141" font-family="Helvetica,Arial,sans-serif" font-size="12" font-weight="700" fill="#334155">Cable-Side Mating Plug</text>',
        '<rect x="448" y="130" width="12" height="12" rx="2" fill="#3B82F6" fill-opacity="0.22" stroke="#3B82F6" stroke-dasharray="3,2" stroke-width="1.2"/>',
        '<text x="466" y="141" font-family="Helvetica,Arial,sans-serif" font-size="12" font-weight="700" fill="#334155">Wire Exit / Bend Clearance Envelope (Do Not Block w/ Enclosure Wall!)</text>',
    ]

    # 3x3 card grid showing crisp side-profile orthographic mating diagram + exact dimensions
    card_w, card_h = 454, 186
    gap_x, gap_y = 19, 16
    x0, y0 = 40, 166
    for idx, (code, title, bg, bmpn, cg, cmpn, cnote, mlen, bclr, rating, col) in enumerate(FAMILIES):
        cx = x0 + (idx % 3) * (card_w + gap_x)
        cy = y0 + (idx // 3) * (card_h + gap_y)
        parts.append(f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>')
        parts.append(f'<rect x="{cx}" y="{cy}" width="8" height="{card_h}" rx="2" fill="{col}"/>')
        parts.append(f'<text x="{cx+20}" y="{cy+24}" font-family="Helvetica,Arial,sans-serif" font-size="14" font-weight="700" fill="#0F172A">{html.escape(code)} &#183; {html.escape(title)}</text>')

        # Orthographic side profile schematic (PCB line + Board conn + Plug + Bend env)
        dy = cy + 36
        # PCB base
        parts.append(f'<rect x="{cx+22}" y="{dy+42}" width="82" height="8" fill="#1E293B"/>')
        parts.append(f'<text x="{cx+24}" y="{dy+63}" font-family="Helvetica,Arial,sans-serif" font-size="9.5" fill="#475569">PCB Edge</text>')
        # Board-side connector box
        b_px = 48
        p_px = int(max(34, min(70, mlen * 1.9)))
        e_px = int(max(36, min(72, bclr * 1.8)))
        parts.append(f'<rect x="{cx+64}" y="{dy+14}" width="{b_px}" height="28" rx="3" fill="#E2E8F0" stroke="#334155" stroke-width="1.4"/>')
        parts.append(f'<text x="{cx+64+b_px/2:.0f}" y="{dy+32}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="9" font-weight="700" fill="#0F172A">BOARD</text>')
        # Cable-side mating plug
        parts.append(f'<rect x="{cx+64+b_px-8}" y="{dy+11}" width="{p_px}" height="34" rx="4" fill="{col}" fill-opacity="0.88" stroke="#0F172A" stroke-width="1.2"/>')
        parts.append(f'<text x="{cx+64+b_px-8+p_px/2:.0f}" y="{dy+32}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="9" font-weight="700" fill="#FFFFFF">PLUG</text>')
        # Bend clearance envelope
        ex = cx + 64 + b_px - 8 + p_px
        parts.append(f'<rect x="{ex}" y="{dy+15}" width="{e_px}" height="26" rx="4" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-dasharray="4,3" stroke-width="1.3"/>')
        parts.append(f'<text x="{ex+e_px/2:.0f}" y="{dy+31}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="8.5" font-weight="700" fill="#1E293B">BEND</text>')
        # Dimension arrows
        parts.append(f'<line x1="{cx+64}" y1="{dy+4}" x2="{ex}" y2="{dy+4}" stroke="#0F172A" stroke-width="1"/>')
        parts.append(f'<text x="{(cx+64+ex)/2:.0f}" y="{dy+2}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="8.5" font-weight="700" fill="#0F172A">Mated {mlen:.1f} mm</text>')
        parts.append(f'<line x1="{ex}" y1="{dy+4}" x2="{ex+e_px}" y2="{dy+4}" stroke="{col}" stroke-width="1"/>')
        parts.append(f'<text x="{ex+e_px/2:.0f}" y="{dy+2}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="8.5" font-weight="700" fill="{col}">+{bclr:.0f} mm</text>')

        # Text specs
        ty = cy + 114
        parts.append(f'<text x="{cx+20}" y="{ty}" font-family="Helvetica,Arial,sans-serif" font-size="11" fill="#0F172A"><tspan font-weight="700">Board:</tspan> {html.escape(bg)} &#183; <tspan fill="#334155">{html.escape(bmpn)}</tspan></text>')
        parts.append(f'<text x="{cx+20}" y="{ty+18}" font-family="Helvetica,Arial,sans-serif" font-size="11" fill="#0F172A"><tspan font-weight="700">Cable:</tspan> {html.escape(cg)} &#183; <tspan fill="{col}" font-weight="700">{html.escape(cmpn)}</tspan></text>')
        parts.append(f'<text x="{cx+20}" y="{ty+36}" font-family="Helvetica,Arial,sans-serif" font-size="10.8" fill="#334155"><tspan font-weight="700">Term/Tool:</tspan> {html.escape(cnote)}</text>')
        parts.append(f'<text x="{cx+20}" y="{ty+54}" font-family="Helvetica,Arial,sans-serif" font-size="10.8" fill="#334155"><tspan font-weight="700">Rating:</tspan> {html.escape(rating)}</text>')

    # Footer factory warnings & jig summary
    parts.append('<rect x="40" y="772" width="1400" height="128" rx="8" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.5"/>')
    parts.append('<text x="60" y="798" font-family="Helvetica,Arial,sans-serif" font-size="14" font-weight="700" fill="#991B1B">CRITICAL ASSEMBLY &amp; PROGRAMMING VERIFICATION GATES (DO NOT SKIP BEFORE ORDERING / FLASHING)</text>')
    notes = [
        "1. nRF52840 (MDBT50Q-1MV2) Reset Fix: Verified RF_NRST = Pin 40 (P0.18/nRESET), NOT old nRF52832 Pin 43 (P0.21). J_SWD_RF now includes USBLC6-4SC6 ESD + 33R damping.",
        "2. XT30PW-M Reverse Vector Trap: KiCad 10 XT30PW-M rot=0 faces -Y (opposite of JST/Phoenix/USB-C/RJ45 which face +Y). Always run pcb_passive_protection_auditor.py --check-connectors-only.",
        "3. Factory Programming Jigs: STM32 -> ST-LINK/V3SET + FFSD-05-D-06.00 (10P 1.27mm IDC, Pin-1 red stripe) | nRF52 -> TC2030-CTX-NL + TC2030-CLIP | GaitLite BMS -> TI EV2400 + JST GHR-04V-S.",
        "4. Full Assembly BOMs: EXO12DOF_CONNECTOR_MATING_PAIR_BOM.csv (JointRing x12, FootGRF x2 + 15% crimp spares) & GAITLITE_W1_CONNECTOR_MATING_PAIR_BOM.csv.",
    ]
    for i, line in enumerate(notes):
        parts.append(f'<text x="60" y="{822 + i * 20}" font-family="Helvetica,Arial,sans-serif" font-size="10.6" fill="#7F1D1D">{html.escape(line)}</text>')

    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> int:
    svg = build_svg()
    OUT_SVG.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_SVG} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
