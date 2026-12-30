#!/usr/bin/env python3
"""
System-Wide Voltage & Power Tree Flow Diagram Generator (ISO 128 / IEC 60601-1 / IEC 62133-2).

Pure Python 3 standard library ONLY (zero third-party imports).
Produces crisp white-paper A1-aspect vector .SVG schematics (1680 x 1188) and
machine-readable power_tree_budget.json files showing the complete voltage cascade:
  Column 1: Energy Sources & Medical / USB-C PD Chargers
  Column 2: BMS, Main Fuse (I^2t), Pre-Charge, TVS, Regen Clamp & Dual-NC STO Split
            (_UNSW always-on logic bus vs _MOTOR_SW safety-gated actuator bus)
  Column 3: Voltage Regulators (Buck / Isolated DC-DC / Ultra-Low-Noise LDO)
  Column 4: Downstream Loads (Motors, Brakes, Fans, Bus/UI, MCU, BLE/Wi-Fi, Sensors)
  Bottom-Left:  Power-Up & E-Stop Safe Shutdown Sequencing Timeline (t0..t5)
  Bottom-Right: Rail-by-Rail Voltage, Current, Power, Ripple & Protection Budget Table
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


W, H = 1680, 1188
MARGIN = 26


def _e(v: Any) -> str:
    return html.escape(str(v))


def _presets(preset: str) -> Dict[str, Any]:
    data: Dict[str, Dict[str, Any]] = {
        "exo12dof": {
            "svg_name": "EXO_System_Power_Tree_Voltage_Flow.svg",
            "json_name": "exo12dof_power_tree_budget.json",
            "drawing_no": "EXO-PWR-TREE-001",
            "title": "12-DOF EXO — SYSTEM-WIDE VOLTAGE & POWER TREE FLOW DIAGRAM",
            "subtitle": "100–240 VAC 2×MOPP + 48 V 15S4P LiFePO4 (614.4 Wh) → _UNSW / _MOTOR_SW (Dual-NC STO) → 8 Regulated Rails → Power-Up / E-Stop Sequence",
            "project": "12-DOF COMPLETE-SCI CLINICAL EXOSKELETON (100 kg)",
            "pack_energy_wh": 614.4,
            "usable_dod": 0.85,
            "bus_nom_v": 48.0,
            "bus_min_v": 37.5,
            "bus_max_v": 54.75,
            "bus_sag_v": 44.50,
            "pack_esr_ohm": 0.068,
            "peak_bus_i_a": 63.0,
            "avg_bus_power_w": 278.0,
            "sources": [
                {"title": "AC WALL MAINS & CHARGER", "color": "#ECEFF1", "stroke": "#263238", "lines": ["100–240 VAC, 50/60 Hz", "IEC 60601-1 2×MOPP (4 kVAC)", "58.4 V / 8.0 A CC-CV Output", "STO_CHG_LOCK Dock Interlock"]},
                {"title": "48 V 15S4P LiFePO4 PACK", "color": "#FFEBEE", "stroke": "#B71C1C", "lines": ["Nom 48.0 V (37.5–54.75 V)", "12.8 Ah · 614.4 Wh (60 Cells)", "XT60E-M Quick-Swap Cassette", "IEC 62133-2 / UN 38.3"]},
            ],
            "bms": {
                "title": "BMS, FUSE & STO SPLIT",
                "subtitle": "Exo-BMS-Charger-4L (BQ76952)",
                "lines": [
                    "Main Fuse: 40 A (I²t Co-ord.)",
                    "Pre-Charge: 20 Ω / 150 ms",
                    "TVS: SMDJ58A (Reverse-Pol OK)",
                    "Regen: 54 V Clamp + 4.7 Ω/50 W",
                    "Faraday Snubber: 65 V < 85 V",
                    "OV / UV / OC / OT Hardware Cut",
                ],
                "unsw_lbl": "+48V_UNSW (Always-On)",
                "sw_lbl": "+48V_MOTOR_SW (Dual-NC STO)",
            },
            "rails": [
                {"id": "R1", "name": "+48V_MOTOR_SW", "src": "SW", "v_nom": 48.0, "v_range": "37.5–54.8 V", "ic": "Bus-Direct (STO FETs)", "eff": 0.99, "i_avg_a": 5.1, "i_max_a": 53.9, "ripple": "≤ 400 mVpp", "color": "#C62828", "bg": "#FFEBEE", "load": "12× JointRing-6L (DRV8353RS FOC)", "load_sub": "QDD Stator · 40 kHz SVPWM · 260 Nm pk"},
                {"id": "R2", "name": "+24V_BRAKE", "src": "SW", "v_nom": 24.0, "v_range": "24.0 V ±2%", "ic": "Buck LM5164 (STO-Gated)", "eff": 0.91, "i_avg_a": 1.1, "i_max_a": 4.0, "ripple": "≤ 150 mVpp", "color": "#D84315", "bg": "#FBE9E7", "load": "12× 24 V Failsafe Holding Brakes", "load_sub": "0 V on E-Stop → Lock < 50 ms (≥120 Nm)"},
                {"id": "R3", "name": "+12V_FAN_AUX", "src": "UNSW", "v_nom": 12.0, "v_range": "12.0 V ±3%", "ic": "Buck LM5164 (PelvicHub)", "eff": 0.90, "i_avg_a": 0.45, "i_max_a": 2.0, "ripple": "≤ 120 mVpp", "color": "#EF6C00", "bg": "#FFF3E0", "load": "40 mm Radial Blower + Status LEDs", "load_sub": "PWM Tach · 3.58 CFM · < 35 dBA"},
                {"id": "R4", "name": "+5V_SYS", "src": "UNSW", "v_nom": 5.0, "v_range": "5.0 V ±2%", "ic": "Sync Buck TPS54360B", "eff": 0.91, "i_avg_a": 0.90, "i_max_a": 3.0, "ripple": "≤ 50 mVpp", "color": "#2E7D32", "bg": "#E8F5E9", "load": "Bus Transceivers · USB · CrutchUI-2L", "load_sub": "Point-of-Load Input for 3.3 V & 1.8 V"},
                {"id": "R5", "name": "+5V_ISO", "src": "UNSW", "v_nom": 5.0, "v_range": "5.0 V ±3%", "ic": "Iso DC-DC SN6505B + LDO", "eff": 0.80, "i_avg_a": 0.16, "i_max_a": 0.5, "ripple": "≤ 30 mVpp", "color": "#00695C", "bg": "#E0F2F1", "load": "ISO1042 CAN-FD · ADM2587E RS-485", "load_sub": "2.5 kVrms Reinforced Isolation Barrier"},
                {"id": "R6", "name": "+3.3V_MCU", "src": "UNSW", "v_nom": 3.3, "v_range": "3.3 V ±1.5%", "ic": "Sync Buck TPS62825", "eff": 0.93, "i_avg_a": 0.55, "i_max_a": 1.5, "ripple": "≤ 30 mVpp", "color": "#1565C0", "bg": "#E3F2FD", "load": "STM32H743 · 12× STM32G474 · BLE", "load_sub": "nRF54L15 (BLE 6.0) / ESP32-C5 · SWD"},
                {"id": "R7", "name": "+3.3V_ANA", "src": "UNSW", "v_nom": 3.3, "v_range": "3.3 V ±1%", "ic": "ULN LDO TPS7A2033 + FB", "eff": 0.66, "i_avg_a": 0.12, "i_max_a": 0.30, "ripple": "≤ 10 mVpp", "color": "#6A1B9A", "bg": "#F3E5F5", "load": "15× ICM-42688-P · BMM350 · GRF", "load_sub": "PSRR 90 dB · 12× AS5047P · ADS1256"},
                {"id": "R8", "name": "+1.8V_VDDIO", "src": "UNSW", "v_nom": 1.8, "v_range": "1.8 V ±1%", "ic": "ULN LDO TPS7A2018", "eff": 0.55, "i_avg_a": 0.05, "i_max_a": 0.20, "ripple": "≤ 10 mVpp", "color": "#4527A0", "bg": "#EDE7F6", "load": "IMU Digital I/O (10 nF Bypass)", "load_sub": "SPI/I2C Level-Matched Logic Domain"},
            ],
            "sequence": [
                ("t0 · 0 ms", ("VBAT Plugged /", "Power Btn"), "#B71C1C"),
                ("t1 · 0–150 ms", ("20 Ω Pre-Charge", "(Cap Soft-Start)"), "#EF6C00"),
                ("t2 · 150–250 ms", ("5V→3.3V→1.8V", "Boot + MCU OK"), "#1565C0"),
                ("t3 · 250–350 ms", ("STO Dual-NC &", "Charger Check"), "#00695C"),
                ("t4 · 350–450 ms", ("+48V_MOTOR_SW", "ON · FOC Ready"), "#2E7D32"),
                ("E-STOP", ("STO <15 ms · Brake", "<50 ms (MCU ON)"), "#C62828"),
            ],
        },
        "gaitlite": {
            "svg_name": "GW1_System_Power_Tree_Voltage_Flow.svg",
            "json_name": "gaitlite_power_tree_budget.json",
            "drawing_no": "GW1-PWR-TREE-001",
            "title": "GAITLITE-W1 — SYSTEM-WIDE VOLTAGE & POWER TREE FLOW DIAGRAM",
            "subtitle": "USB-C PD 65 W (BQ25756) + 21.6 V 6S1P 21700 (108 Wh) → _UNSW / _MOTOR_SW (HW E-Stop) → 6 Regulated Rails → Power-Up / E-Stop Sequence",
            "project": "GAITLITE-W1 DAILY WALKING-ASSIST HIP EXOSKELETON (2.364 kg ≤ 2.50 kg)",
            "pack_energy_wh": 108.0,
            "usable_dod": 0.85,
            "bus_nom_v": 21.6,
            "bus_min_v": 18.0,
            "bus_max_v": 25.2,
            "bus_sag_v": 20.07,
            "pack_esr_ohm": 0.085,
            "peak_bus_i_a": 18.0,
            "avg_bus_power_w": 36.0,
            "sources": [
                {"title": "USB-C PD 3.1 CHARGER", "color": "#ECEFF1", "stroke": "#263238", "lines": ["5–20 V / 65 W (TPS25751)", "BQ25756 Buck-Boost Charger", "25.2 V / 2.5 A CC-CV + JEITA", "IPX7 Gasketed Port (LW-110)"]},
                {"title": "21.6 V 6S1P 21700 PACK", "color": "#FFEBEE", "stroke": "#B71C1C", "lines": ["Nom 21.6 V (18.0–25.2 V)", "5.0 Ah · 108 Wh (Molicel P50B)", "XT30 Pass-Through (LW-108B)", "IEC 62133-2 / UN 38.3"]},
            ],
            "bms": {
                "title": "BMS, FUSE & E-STOP SPLIT",
                "subtitle": "GaitLite-BMS-6S-4L (BQ76942)",
                "lines": [
                    "Fuel Gauge: BQ34Z100-R2",
                    "Main Fuse: 30 A (I²t Co-ord.)",
                    "TVS: SMBJ28A + Reverse FET",
                    "Pre-Charge: Soft-Start FET",
                    "Regen: 26.0 V Active Clamp",
                    "Cell Balance + NTC JEITA",
                ],
                "unsw_lbl": "+21.6V_UNSW (Always-On)",
                "sw_lbl": "+21.6V_MOTOR_SW (HW E-Stop)",
            },
            "rails": [
                {"id": "R1", "name": "+21.6V_MOTOR_SW", "src": "SW", "v_nom": 21.6, "v_range": "18.0–25.2 V", "ic": "Back-to-Back Load FETs", "eff": 0.99, "i_avg_a": 1.45, "i_max_a": 18.0, "ripple": "≤ 250 mVpp", "color": "#C62828", "bg": "#FFEBEE", "load": "2× Hip QDD (GaitLite-4L)", "load_sub": "6:1 Planetary · DRV8353 / FOC 40 kHz"},
                {"id": "R2", "name": "+5V_SYS", "src": "UNSW", "v_nom": 5.0, "v_range": "5.0 V ±2%", "ic": "Sync Buck LM61440", "eff": 0.93, "i_avg_a": 0.35, "i_max_a": 1.5, "ripple": "≤ 40 mVpp", "color": "#2E7D32", "bg": "#E8F5E9", "load": "CAN-FD · Cyan LED Ring · USB", "load_sub": "Light-Pipe LW-106 · Mode Dial"},
                {"id": "R3", "name": "+3.3V_MCU", "src": "UNSW", "v_nom": 3.3, "v_range": "3.3 V ±1.5%", "ic": "Sync Buck TPS62825", "eff": 0.94, "i_avg_a": 0.25, "i_max_a": 0.8, "ripple": "≤ 25 mVpp", "color": "#1565C0", "bg": "#E3F2FD", "load": "STM32G474RE FOC Controller", "load_sub": "170 MHz · TC2030 SWD Debug"},
                {"id": "R4", "name": "+3.3V_RF", "src": "UNSW", "v_nom": 3.3, "v_range": "3.3 V ±1.5%", "ic": "Ferrite π-Filter (from 3V3)", "eff": 0.98, "i_avg_a": 0.08, "i_max_a": 0.25, "ripple": "≤ 15 mVpp", "color": "#0277BD", "bg": "#E1F5FE", "load": "nRF54L15 BLE 6.0 SoC", "load_sub": "PC RF Window (LW-105) · App Link"},
                {"id": "R5", "name": "+3.3V_ANA", "src": "UNSW", "v_nom": 3.3, "v_range": "3.3 V ±1%", "ic": "ULN LDO TPS7A2033 + FB", "eff": 0.66, "i_avg_a": 0.06, "i_max_a": 0.15, "ripple": "≤ 10 mVpp", "color": "#6A1B9A", "bg": "#F3E5F5", "load": "ICM-42688-P + BMM350 + AS5047P", "load_sub": "9-Axis IMU · 2× 14-Bit Encoder · Shunts"},
                {"id": "R6", "name": "+1.8V_VDDIO", "src": "UNSW", "v_nom": 1.8, "v_range": "1.8 V ±1%", "ic": "ULN LDO TPS7A2018", "eff": 0.55, "i_avg_a": 0.03, "i_max_a": 0.10, "ripple": "≤ 10 mVpp", "color": "#4527A0", "bg": "#EDE7F6", "load": "IMU Digital I/O (10 nF Bypass)", "load_sub": "Low-Noise SPI/I2C Sensor Bus"},
            ],
            "sequence": [
                ("t0 · 0 ms", ("6S1P Docked /", "Dial Press"), "#B71C1C"),
                ("t1 · 0–60 ms", ("Soft-Start FET", "Pre-Charge"), "#EF6C00"),
                ("t2 · 60–140 ms", ("5V→3.3V/RF→1.8V", "Boot OK"), "#1565C0"),
                ("t3 · 140–220 ms", ("JEITA + IMU /", "Encoder Check"), "#00695C"),
                ("t4 · 220–300 ms", ("+21.6V_MOTOR_SW", "ON · Assist"), "#2E7D32"),
                ("E-STOP", ("FET Cut <10 ms", "Free-Wheel Safe"), "#C62828"),
            ],
        },
    }
    return data[preset]


def compute_power_budget(spec: Dict[str, Any]) -> Dict[str, Any]:
    rail_rows: List[Dict[str, Any]] = []
    total_avg_load_w = 0.0
    total_avg_in_w = 0.0
    total_peak_load_w = 0.0
    for r in spec["rails"]:
        p_avg = r["v_nom"] * r["i_avg_a"]
        p_in = p_avg / r["eff"]
        p_pk = r["v_nom"] * r["i_max_a"]
        total_avg_load_w += p_avg
        total_avg_in_w += p_in
        total_peak_load_w += p_pk
        rail_rows.append(
            {
                "id": r["id"],
                "rail": r["name"],
                "source_bus": r["src"],
                "v_nom_v": r["v_nom"],
                "i_avg_a": r["i_avg_a"],
                "i_max_a": r["i_max_a"],
                "eff": r["eff"],
                "p_avg_load_w": round(p_avg, 2),
                "p_avg_in_w": round(p_in, 2),
                "p_peak_w": round(p_pk, 2),
                "ripple_limit": r["ripple"],
                "regulator": r["ic"],
            }
        )
    usable_wh = spec["pack_energy_wh"] * spec["usable_dod"]
    est_runtime_h = usable_wh / max(1.0, total_avg_in_w)
    v_sag_calc = spec["bus_nom_v"] - spec["peak_bus_i_a"] * spec["pack_esr_ohm"]
    return {
        "drawing_no": spec["drawing_no"],
        "project": spec["project"],
        "pack_energy_wh": spec["pack_energy_wh"],
        "usable_energy_wh": round(usable_wh, 1),
        "bus_nom_v": spec["bus_nom_v"],
        "bus_min_cutoff_v": spec["bus_min_v"],
        "bus_max_v": spec["bus_max_v"],
        "bus_sag_verified_v": spec["bus_sag_v"],
        "bus_sag_ohmic_v": round(v_sag_calc, 2),
        "total_avg_load_w": round(total_avg_load_w, 2),
        "total_avg_input_w": round(total_avg_in_w, 2),
        "total_peak_load_w": round(total_peak_load_w, 2),
        "est_runtime_h": round(est_runtime_h, 2),
        "brownout_margin_ok": spec["bus_sag_v"] > spec["bus_min_v"],
        "rail_count": len(rail_rows),
        "rails": rail_rows,
    }


def render_power_tree_svg(spec: Dict[str, Any], budget: Dict[str, Any]) -> str:
    ix, iy, iw, ih = MARGIN + 14, MARGIN + 14, W - 2 * MARGIN - 28, H - 2 * MARGIN - 28
    p: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        '  <marker id="arrBlk" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0.8 L6.2,3.5 L0,6.2 Z" fill="#111111"/></marker>',
        '  <marker id="arrRed" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0.8 L6.2,3.5 L0,6.2 Z" fill="#C62828"/></marker>',
        '  <marker id="arrBlu" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0.8 L6.2,3.5 L0,6.2 Z" fill="#1565C0"/></marker>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        f'<rect x="{MARGIN}" y="{MARGIN}" width="{W-2*MARGIN}" height="{H-2*MARGIN}" fill="none" stroke="#0A0A0A" stroke-width="2.2"/>',
        f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="none" stroke="#0A0A0A" stroke-width="1.0"/>',
    ]
    # ISO 5457 zone indices
    for i in range(16):
        zx = ix + (i + 0.5) * (iw / 16.0)
        p.append(f'<text x="{zx:.1f}" y="{MARGIN+10.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
        p.append(f'<text x="{zx:.1f}" y="{H-MARGIN-3.5}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{i+1}</text>')
    for j, ch in enumerate("ABCDEFGHIJKLM"):
        zy = iy + (j + 0.5) * (ih / 13.0)
        p.append(f'<text x="{MARGIN+7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')
        p.append(f'<text x="{W-MARGIN-7}" y="{zy+3:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold">{ch}</text>')

    # Header
    p.append(f'<text x="{ix+16}" y="{iy+27}" font-family="sans-serif" font-size="19" font-weight="bold" fill="#0A0A0A">{_e(spec["title"])}</text>')
    p.append(f'<text x="{ix+16}" y="{iy+44}" font-family="sans-serif" font-size="10.0" fill="#444444">{_e(spec["subtitle"])}</text>')
    p.append(f'<line x1="{ix}" y1="{iy+54}" x2="{ix+iw}" y2="{iy+54}" stroke="#0A0A0A" stroke-width="1.1"/>')

    # Column Header Labels
    col_defs = [
        (ix + 16, 250, "1. ENERGY SOURCES &amp; CHARGER"),
        (ix + 306, 266, "2. BMS, FUSE &amp; STO SPLIT"),
        (ix + 640, 404, "3. VOLTAGE REGULATORS (BUCK / ISO / LDO)"),
        (ix + 1110, 474, "4. DOWNSTREAM LOADS &amp; SUBSYSTEMS"),
    ]
    hy_col = iy + 64
    for cx, cw, lbl in col_defs:
        p.append(f'<rect x="{cx:.1f}" y="{hy_col:.1f}" width="{cw:.1f}" height="22" fill="#0A0A0A"/>')
        p.append(f'<text x="{cx+cw/2:.1f}" y="{hy_col+14.5:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.6" font-weight="bold" fill="#FFFFFF">{lbl}</text>')

    tree_top = hy_col + 34
    tree_h = 602.0

    # Column 1: Sources
    sx, sw = col_defs[0][0], col_defs[0][1]
    for si, src in enumerate(spec["sources"]):
        sy = tree_top + 48 + si * 246
        sh = 162.0
        p.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="6" fill="{src["color"]}" stroke="{src["stroke"]}" stroke-width="1.6"/>')
        p.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="28" rx="4" fill="{src["stroke"]}"/>')
        p.append(f'<text x="{sx+sw/2:.1f}" y="{sy+18:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">{_e(src["title"])}</text>')
        for li, ln in enumerate(src["lines"]):
            p.append(f'<text x="{sx+14:.1f}" y="{sy+54+li*24:.1f}" font-family="sans-serif" font-size="9.2" fill="#111111">• {_e(ln)}</text>')
        # Arrow to BMS column
        p.append(f'<line x1="{sx+sw:.1f}" y1="{sy+sh/2:.1f}" x2="{col_defs[1][0]-4:.1f}" y2="{sy+sh/2:.1f}" stroke="{src["stroke"]}" stroke-width="2.2" marker-end="url(#arrBlk)"/>')

    # Column 2: BMS, Fuse, Pre-Charge, Regen & STO Split
    bx, bw = col_defs[1][0], col_defs[1][1]
    bms_y, bms_h = tree_top + 38, 300.0
    bms = spec["bms"]
    p.append(f'<rect x="{bx:.1f}" y="{bms_y:.1f}" width="{bw:.1f}" height="{bms_h:.1f}" rx="6" fill="#FFFDE7" stroke="#F57F17" stroke-width="1.7"/>')
    p.append(f'<rect x="{bx:.1f}" y="{bms_y:.1f}" width="{bw:.1f}" height="42" rx="4" fill="#F57F17"/>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{bms_y+17:.1f}" text-anchor="middle" font-family="sans-serif" font-size="10.0" font-weight="bold" fill="#FFFFFF">{_e(bms["title"])}</text>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{bms_y+33:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" fill="#FFF8E1">{_e(bms["subtitle"])}</text>')
    for li, ln in enumerate(bms["lines"]):
        p.append(f'<text x="{bx+14:.1f}" y="{bms_y+68+li*28:.1f}" font-family="sans-serif" font-size="9.0" font-weight="600" fill="#212121">• {_e(ln)}</text>')

    # Split Bus Summary Cards below BMS
    # 1) _MOTOR_SW (Red)
    sw_box_y = bms_y + bms_h + 24
    p.append(f'<rect x="{bx:.1f}" y="{sw_box_y:.1f}" width="{bw:.1f}" height="68" rx="5" fill="#FFEBEE" stroke="#C62828" stroke-width="1.6"/>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{sw_box_y+22:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.2" font-weight="bold" fill="#B71C1C">{_e(bms["sw_lbl"])}</text>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{sw_box_y+40:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" fill="#333333">Opens &lt; 15 ms on E-Stop / Dock Interlock</text>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{sw_box_y+55:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" font-weight="bold" fill="#B71C1C">Peak Sag Verified: {spec["bus_sag_v"]:.2f} V (&gt; {spec["bus_min_v"]:.1f} V)</text>')
    p.append(f'<line x1="{bx+bw/2:.1f}" y1="{bms_y+bms_h:.1f}" x2="{bx+bw/2:.1f}" y2="{sw_box_y-3:.1f}" stroke="#C62828" stroke-width="2.0" marker-end="url(#arrRed)"/>')

    # 2) _UNSW (Blue)
    un_box_y = sw_box_y + 90
    p.append(f'<rect x="{bx:.1f}" y="{un_box_y:.1f}" width="{bw:.1f}" height="62" rx="5" fill="#E3F2FD" stroke="#1565C0" stroke-width="1.6"/>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{un_box_y+22:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.2" font-weight="bold" fill="#0D47A1">{_e(bms["unsw_lbl"])}</text>')
    p.append(f'<text x="{bx+bw/2:.1f}" y="{un_box_y+40:.1f}" text-anchor="middle" font-family="sans-serif" font-size="8.0" fill="#333333">Stays Alive on E-Stop for Telemetry &amp; Fault Log</text>')
    p.append(f'<path d="M {bx+bw:.1f},{bms_y+190:.1f} L {bx+bw+18:.1f},{bms_y+190:.1f} L {bx+bw+18:.1f},{un_box_y+31:.1f} L {bx+bw+3:.1f},{un_box_y+31:.1f}" fill="none" stroke="#1565C0" stroke-width="1.8" marker-end="url(#arrBlu)"/>')

    # Vertical distribution trunk lines between Col 2 and Col 3
    trunk_sw_x = col_defs[2][0] - 42.0
    trunk_un_x = col_defs[2][0] - 20.0
    rails = spec["rails"]
    n_r = len(rails)
    row_gap = 12.0
    rh = (tree_h - (n_r - 1) * row_gap) / n_r

    # Route _MOTOR_SW trunk and _UNSW trunk cleanly
    sw_ys = [tree_top + i * (rh + row_gap) + rh / 2.0 for i, r in enumerate(rails) if r["src"] == "SW"]
    un_ys = [tree_top + i * (rh + row_gap) + rh / 2.0 for i, r in enumerate(rails) if r["src"] == "UNSW"]
    if sw_ys:
        p.append(f'<path d="M {bx+bw:.1f},{sw_box_y+34:.1f} L {trunk_sw_x:.1f},{sw_box_y+34:.1f} L {trunk_sw_x:.1f},{min(sw_ys):.1f}" fill="none" stroke="#C62828" stroke-width="2.6"/>')
    if un_ys:
        p.append(f'<path d="M {bx+bw:.1f},{un_box_y+31:.1f} L {trunk_un_x:.1f},{un_box_y+31:.1f} L {trunk_un_x:.1f},{min(un_ys):.1f}" fill="none" stroke="#1565C0" stroke-width="2.2"/>')

    # Column 3 & Column 4: Regulated Rails -> Downstream Loads
    rx, rw = col_defs[2][0], col_defs[2][1]
    lx, lw = col_defs[3][0], col_defs[3][1]
    for i, r in enumerate(rails):
        ry = tree_top + i * (rh + row_gap)
        cy_r = ry + rh / 2.0
        # Branch from appropriate vertical trunk
        tx_start = trunk_sw_x if r["src"] == "SW" else trunk_un_x
        t_col = "#C62828" if r["src"] == "SW" else "#1565C0"
        m_id = "arrRed" if r["src"] == "SW" else "arrBlu"
        p.append(f'<circle cx="{tx_start:.1f}" cy="{cy_r:.1f}" r="3.4" fill="{t_col}"/>')
        p.append(f'<line x1="{tx_start:.1f}" y1="{cy_r:.1f}" x2="{rx-3:.1f}" y2="{cy_r:.1f}" stroke="{t_col}" stroke-width="1.9" marker-end="url(#{m_id})"/>')

        # Regulator Card (Col 3)
        p.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="5" fill="{r["bg"]}" stroke="{r["color"]}" stroke-width="1.4"/>')
        p.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="8" height="{rh:.1f}" rx="2" fill="{r["color"]}"/>')
        p.append(f'<text x="{rx+18:.1f}" y="{ry+rh*0.36:.1f}" font-family="sans-serif" font-size="10.2" font-weight="bold" fill="{r["color"]}">{_e(r["id"])} · {_e(r["name"])}  ({ _e(r["v_range"]) })</text>')
        imax_s = f"{r['i_max_a']:.2f}" if r["i_max_a"] < 1.0 else f"{r['i_max_a']:.1f}"
        p.append(f'<text x="{rx+18:.1f}" y="{ry+rh*0.64:.1f}" font-family="sans-serif" font-size="8.4" fill="#111111">{_e(r["ic"])}  |  η={int(r["eff"]*100)}%  |  {r["i_avg_a"]:.2f} A avg / {imax_s} A max</text>')
        if rh >= 62:
            p.append(f'<text x="{rx+18:.1f}" y="{ry+rh*0.86:.1f}" font-family="sans-serif" font-size="7.6" fill="#444444">Ripple: {_e(r["ripple"])}  ·  Source: {_e(r["src"])}</text>')

        # Arrow Col 3 -> Col 4 with avg power label
        p_avg_w = r["v_nom"] * r["i_avg_a"]
        p.append(f'<line x1="{rx+rw:.1f}" y1="{cy_r:.1f}" x2="{lx-3:.1f}" y2="{cy_r:.1f}" stroke="{r["color"]}" stroke-width="2.0" marker-end="url(#arrBlk)"/>')
        p.append(f'<rect x="{rx+rw+8:.1f}" y="{cy_r-15:.1f}" width="50" height="13" rx="2" fill="#FFFFFF" stroke="#CCCCCC" stroke-width="0.6"/>')
        p.append(f'<text x="{rx+rw+33:.1f}" y="{cy_r-5.8:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.2" font-weight="bold" fill="#222222">{p_avg_w:.1f} W</text>')

        # Load Card (Col 4)
        p.append(f'<rect x="{lx:.1f}" y="{ry:.1f}" width="{lw:.1f}" height="{rh:.1f}" rx="5" fill="#FFFFFF" stroke="{r["color"]}" stroke-width="1.3"/>')
        p.append(f'<text x="{lx+14:.1f}" y="{ry+rh*0.42:.1f}" font-family="sans-serif" font-size="9.8" font-weight="bold" fill="#0A0A0A">{_e(r["load"])}</text>')
        p.append(f'<text x="{lx+14:.1f}" y="{ry+rh*0.72:.1f}" font-family="sans-serif" font-size="8.2" fill="#444444">{_e(r["load_sub"])}</text>')

    # --- Bottom-Left Band: Power-Up & E-Stop Safe Shutdown Sequencing Timeline ---
    by = tree_top + tree_h + 24
    bh = (iy + ih) - by - 12
    seq_w = 720.0
    p.append(f'<rect x="{ix+16:.1f}" y="{by:.1f}" width="{seq_w:.1f}" height="{bh:.1f}" fill="#FAFAFA" stroke="#0A0A0A" stroke-width="1.1"/>')
    p.append(f'<rect x="{ix+16:.1f}" y="{by:.1f}" width="{seq_w:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{ix+26:.1f}" y="{by+16:.1f}" font-family="sans-serif" font-size="9.2" font-weight="bold" fill="#FFFFFF">POWER-UP &amp; E-STOP SAFE SHUTDOWN SEQUENCING TIMELINE (t0 → E-STOP)</text>')

    seq = spec["sequence"]
    step_w = (seq_w - 44) / len(seq)
    for si, (t_lbl, desc, scol) in enumerate(seq):
        tx = ix + 34 + si * step_w
        ty = by + 56
        p.append(f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{step_w-10:.1f}" height="48" rx="4" fill="{scol}"/>')
        p.append(f'<text x="{tx+(step_w-10)/2:.1f}" y="{ty+20:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.8" font-weight="bold" fill="#FFFFFF">{_e(t_lbl)}</text>')
        p.append(f'<text x="{tx+(step_w-10)/2:.1f}" y="{ty+36:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.4" fill="#FFFFFF">{"SEQ " + str(si+1) if si < 5 else "SAFETY"}</text>')
        if si < len(seq) - 1:
            p.append(f'<line x1="{tx+step_w-10:.1f}" y1="{ty+24:.1f}" x2="{tx+step_w:.1f}" y2="{ty+24:.1f}" stroke="#111111" stroke-width="1.4" marker-end="url(#arrBlk)"/>')
        # Description below box (explicit clean 2-line wrap)
        d1, d2 = desc if isinstance(desc, tuple) else (desc, "")
        p.append(f'<text x="{tx+(step_w-10)/2:.1f}" y="{ty+70:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.9" fill="#111111">{_e(d1)}</text>')
        if d2:
            p.append(f'<text x="{tx+(step_w-10)/2:.1f}" y="{ty+82:.1f}" text-anchor="middle" font-family="sans-serif" font-size="6.9" fill="#111111">{_e(d2)}</text>')

    # KPI Summary Pills inside bottom of Sequencing Panel
    kpi_y = by + bh - 122
    kpis = [
        ("PACK ENERGY", f"{budget['pack_energy_wh']:.1f} Wh ({budget['usable_energy_wh']:.1f} usable)"),
        ("AVG TOTAL INPUT", f"{budget['total_avg_input_w']:.1f} W"),
        ("EST. RUNTIME", f"{budget['est_runtime_h']:.2f} h (85% DoD)"),
        ("MIN BUS (PEAK SAG)", f"{budget['bus_sag_verified_v']:.2f} V (> {budget['bus_min_cutoff_v']:.1f} V)"),
    ]
    kw = (seq_w - 50) / len(kpis)
    for ki, (kl, kv) in enumerate(kpis):
        kx = ix + 30 + ki * (kw + 6)
        p.append(f'<rect x="{kx:.1f}" y="{kpi_y:.1f}" width="{kw:.1f}" height="46" rx="4" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="0.9"/>')
        p.append(f'<text x="{kx+kw/2:.1f}" y="{kpi_y+16:.1f}" text-anchor="middle" font-family="sans-serif" font-size="7.0" fill="#555555">{kl}</text>')
        p.append(f'<text x="{kx+kw/2:.1f}" y="{kpi_y+34:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.0" font-weight="bold" fill="#0A0A0A">{kv}</text>')
    p.append(f'<text x="{ix+30:.1f}" y="{by+bh-52:.1f}" font-family="sans-serif" font-size="7.8" fill="#B71C1C" font-weight="bold">SAFETY RULE: Dual-NC E-Stop &amp; AC Charger Interlock cut _MOTOR_SW independent of MCU/ROS 2 software.</text>')
    p.append(f'<text x="{ix+30:.1f}" y="{by+bh-32:.1f}" font-family="sans-serif" font-size="7.8" fill="#111111">STAR-GND &amp; EMI: Separate AGND/DGND/PGND; join at single Star-GND stud near main bulk capacitor; keep &gt; 20 mm Zone A/B/C separation.</text>')

    # --- Bottom-Middle: Compact Rail Budget Table ---
    tb_x = ix + 16 + seq_w + 14
    tbl_w = 482.0
    p.append(f'<rect x="{tb_x:.1f}" y="{by:.1f}" width="{tbl_w:.1f}" height="24" fill="#0A0A0A"/>')
    p.append(f'<text x="{tb_x+10:.1f}" y="{by+16:.1f}" font-family="sans-serif" font-size="8.8" font-weight="bold" fill="#FFFFFF">RAIL VOLTAGE, CURRENT, POWER &amp; RIPPLE BUDGET</text>')
    t_cols = [("ID", 32), ("RAIL", 118), ("AVG/MAX I", 88), ("P_AVG", 56), ("P_PK", 58), ("RIPPLE", tbl_w - 352)]
    thy = by + 24
    xc = tb_x
    p.append(f'<rect x="{tb_x:.1f}" y="{thy:.1f}" width="{tbl_w:.1f}" height="20" fill="#E6E6E6" stroke="#0A0A0A" stroke-width="0.8"/>')
    for lbl, cw_ in t_cols:
        p.append(f'<text x="{xc+5:.1f}" y="{thy+13.5:.1f}" font-family="sans-serif" font-size="7.2" font-weight="bold">{_e(lbl)}</text>')
        xc += cw_
    trh = min(30.0, (bh - 50) / len(budget["rails"]))
    for ri, rr in enumerate(budget["rails"]):
        ry_ = thy + 20 + ri * trh
        bg = "#F8F9FA" if ri % 2 else "#FFFFFF"
        p.append(f'<rect x="{tb_x:.1f}" y="{ry_:.1f}" width="{tbl_w:.1f}" height="{trh:.1f}" fill="{bg}" stroke="#777777" stroke-width="0.6"/>')
        imax_t = f"{rr['i_max_a']:.2f}" if rr["i_max_a"] < 1.0 else f"{rr['i_max_a']:.1f}"
        vals = [rr["id"], rr["rail"], f"{rr['i_avg_a']:.2f}/{imax_t}A", f"{rr['p_avg_load_w']:.1f}W", f"{rr['p_peak_w']:.0f}W", rr["ripple_limit"]]
        xc = tb_x
        for v, (_, cw_) in zip(vals, t_cols):
            p.append(f'<text x="{xc+5:.1f}" y="{ry_+trh*0.64:.1f}" font-family="sans-serif" font-size="7.3" font-weight="{"bold" if v == rr["id"] else "normal"}">{_e(v)}</text>')
            xc += cw_

    # --- Bottom-Right: ISO 7200 Title Block ---
    tix = tb_x + tbl_w + 14
    tiw = (ix + iw) - tix - 14
    p.append(f'<rect x="{tix:.1f}" y="{by:.1f}" width="{tiw:.1f}" height="{bh:.1f}" fill="#FFFFFF" stroke="#0A0A0A" stroke-width="1.6"/>')
    p.append(f'<rect x="{tix:.1f}" y="{by:.1f}" width="{tiw:.1f}" height="28" fill="#0A0A0A"/>')
    p.append(f'<text x="{tix+tiw/2:.1f}" y="{by+18:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="bold" fill="#FFFFFF">IEC 60601-1 / IEC 62133-2 POWER TREE</text>')
    p.append(f'<text x="{tix+12:.1f}" y="{by+52:.1f}" font-family="sans-serif" font-size="7.2" fill="#555555">PROJECT</text>')
    p.append(f'<text x="{tix+12:.1f}" y="{by+70:.1f}" font-family="sans-serif" font-size="8.8" font-weight="bold">{_e(spec["project"])}</text>')
    p.append(f'<line x1="{tix:.1f}" y1="{by+88:.1f}" x2="{tix+tiw:.1f}" y2="{by+88:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    p.append(f'<text x="{tix+12:.1f}" y="{by+108:.1f}" font-family="sans-serif" font-size="7.2" fill="#555555">DRAWING TITLE</text>')
    p.append(f'<text x="{tix+12:.1f}" y="{by+128:.1f}" font-family="sans-serif" font-size="9.5" font-weight="bold">SYSTEM VOLTAGE &amp; POWER TREE</text>')
    p.append(f'<text x="{tix+12:.1f}" y="{by+146:.1f}" font-family="sans-serif" font-size="8.0" fill="#444444">{budget["rail_count"]} Regulated Rails · Dual Bus Split · Seq</text>')
    p.append(f'<line x1="{tix:.1f}" y1="{by+168:.1f}" x2="{tix+tiw:.1f}" y2="{by+168:.1f}" stroke="#0A0A0A" stroke-width="0.9"/>')
    meta = [("DWG NO", spec["drawing_no"], 128), ("SIZE", "A1", 46), ("REV", "4.0", 48), ("STATUS", "PROTOTYPE", tiw - 222)]
    xc = tix
    for lbl, val, cw_ in meta:
        p.append(f'<line x1="{xc:.1f}" y1="{by+168:.1f}" x2="{xc:.1f}" y2="{by+bh:.1f}" stroke="#0A0A0A" stroke-width="0.7"/>')
        p.append(f'<text x="{xc+8:.1f}" y="{by+188:.1f}" font-family="sans-serif" font-size="6.8" fill="#555555">{lbl}</text>')
        p.append(f'<text x="{xc+8:.1f}" y="{by+216:.1f}" font-family="sans-serif" font-size="8.2" font-weight="bold">{_e(val)}</text>')
        xc += cw_
    p.append("</svg>")
    return "\n".join(p)


def generate_power_tree(preset: str, out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = ["exo12dof", "gaitlite"] if preset == "all" else [preset]
    outputs: List[Dict[str, Any]] = []
    for pr in targets:
        spec = _presets(pr)
        budget = compute_power_budget(spec)
        svg_path = out_dir / spec["svg_name"]
        json_path = out_dir / spec["json_name"]
        svg_path.write_text(render_power_tree_svg(spec, budget), encoding="utf-8")
        json_path.write_text(json.dumps(budget, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        outputs.append(
            {
                "preset": pr,
                "drawing_no": spec["drawing_no"],
                "svg_path": str(svg_path),
                "json_path": str(json_path),
                "rail_count": budget["rail_count"],
                "est_runtime_h": budget["est_runtime_h"],
                "brownout_margin_ok": budget["brownout_margin_ok"],
            }
        )
    return {"ok": True, "count": len(outputs), "outputs": outputs}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="System-Wide Voltage & Power Tree Flow Diagram Generator")
    ap.add_argument("--preset", choices=["exo12dof", "gaitlite", "all"], default="all")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args(argv)
    print(json.dumps(generate_power_tree(args.preset, args.out_dir), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
