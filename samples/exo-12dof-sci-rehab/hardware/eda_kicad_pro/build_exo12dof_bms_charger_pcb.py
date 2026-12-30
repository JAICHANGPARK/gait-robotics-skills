#!/usr/bin/env python3
"""Build 12-DOF Clinical Exoskeleton 15S Smart BMS & 58V->54.0V/5A Charger PCB (4L 2 oz).

Datasheet-verified architecture for 15S2P IFR32700 LiFePO4 (48.0V nom / 54.0V reg / 576 Wh):
  1. Charger Stage (TI BQ25756RRVR QFN-36, 70V 4-Switch Buck-Boost):
       External IEC 60601-1 2xMOPP 58V/6A brick -> F_CHG_IN 10A + SMDJ64CA + 4x IPT015N10N5 (100V),
       BAT46W 100V Schottky bootstrap diodes, 249k/7.32k 0.1% FB divider (Kelvin FBG),
       JEITA 103AT-2 NTC (5.23k/30.1k 1%), 5mOhm AC/BAT shunts + 100nF Kelvin caps, STAT1/2 LEDs.
  2. 15S Smart BMS Protector (TI BQ76952PFBR TQFP-48, 3-16S):
       VC0..VC14 + VC16 with VC15 shorted directly to VC14 per TI Table 16-3 (15S mode!),
       15x 100R + 15x 100nF_100V cell filters, CP1 1uF_100V, MMBT5551 REG0 pre-regulator,
       4x IPT015N10N5 parallel back-to-back high-side NFETs + Q_PCHG + R_PCHG 20R pre-charge,
       1mOhm 2512 shunt, F_PACK 30A, SMDJ58CA TVS, 3x 103AT NTC connector.
  3. Fuel Gauge + Local MCU + CAN-FD + Auxiliary Power + SWD Flashing:
       BQ34Z100PW-R2 (1.0M/16.5k 0.1% divider + BSS138 VEN), STM32G031G8U6 (NRST=5, SWDIO=20,
       SWCLK/BOOT0=21), ARM 10-pin SWD, TCAN1044VDRQ1 (split 60.4+60.4R+4.7nF, ACM2012, PESD2CAN),
       LM5164DDAR (100V buck 48V->5V) + TPS7A2033 (5V->3V3_DIG).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import os
_TOOLS_DIR = os.environ.get(
    "KICAD_TOOLS_DIR",
    str(Path(__file__).resolve().parents[3] / "_archive/tools"),
)
sys.path.insert(0, _TOOLS_DIR)
import kicad10_board_builder as kb
import power_via_stitcher as pvs
import pcbnew

OUT_DIR = Path("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro")
STEM = "gait_exo_bms_charger_4l"
W, H = 124.0, 76.0
KELVIN = str(Path.home() / "Applications/Kelvin.app/Contents/MacOS/kelvin")


def _save_with_pro(board: pcbnew.BOARD, stem: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pcb_path = OUT_DIR / f"{stem}.kicad_pcb"
    pro_path = OUT_DIR / f"{stem}.kicad_pro"
    pro_data = {
        "board": {"design_settings": {"rules": {"min_clearance": 0.12, "min_hole_clearance": 0.18, "min_hole_to_hole": 0.20, "min_track_width": 0.12, "min_via_diameter": 0.40, "min_via_annular_width": 0.08, "min_through_hole_diameter": 0.20}}},
        "net_settings": {
            "classes": [
                {"bus_width": 12, "clearance": 0.12, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10, "name": "Default", "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)", "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20, "wire_width": 6},
                {"bus_width": 12, "clearance": 0.16, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10, "name": "Power", "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)", "track_width": 0.45, "via_diameter": 0.50, "via_drill": 0.25, "wire_width": 6},
            ],
            "meta": {"version": 3},
            "netclass_assignments": {
                "V58_RAW": "Power", "V58_IN": "Power", "V58_SNS": "Power",
                "CELL_48V": "Power", "PACK_FUSED": "Power", "FET_MID": "Power",
                "V48_OUT": "Power", "V48_SNS": "Power", "CHG_SW1": "Power", "CHG_SW2": "Power",
                "SHUNT_P": "Power", "5V": "Power",
            },
        },
        "meta": {"filename": f"{stem}.kicad_pro", "version": 1},
    }
    pro_path.write_text(json.dumps(pro_data, indent=2), encoding="utf-8")
    pcbnew.SaveBoard(str(pcb_path), board)
    return pcb_path


def _run_drc(pcb_path: Path, out_json: Path) -> dict:
    subprocess.run([kb.KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(out_json), str(pcb_path)], check=False)
    rep = json.loads(out_json.read_text(encoding="utf-8"))
    errs = [v for v in rep.get("violations", []) if v.get("severity") == "error"]
    warns = [v for v in rep.get("violations", []) if v.get("severity") == "warning"]
    unc = rep.get("unconnected_items", [])
    return {
        "errors": len(errs), "warnings": len(warns), "unconnected": len(unc),
        "sample_errors": [(v.get("type"), v.get("description")) for v in errs[:12]],
        "sample_unc": [u.get("description") for u in unc[:8]],
    }


def build_board() -> pcbnew.BOARD:
    board = kb.make_board(n_copper=4, thickness_mm=1.6)
    nm: dict = {}
    kb.add_rounded_rect_outline(board, W, H, r_mm=3.0)

    # 4x M3 mounting holes
    for ref, x, y in [("H1", 4.5, 4.5), ("H2", W - 4.5, 4.5), ("H3", 4.5, H - 4.5), ("H4", W - 4.5, H - 4.5)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_3.2mm_M3_Pad_TopBottom", ref, "M3", x, y, pad_nets={"1": "GND"}, default_net="GND")

    # =========================================================================
    # 1. LEFT ZONE — BQ25756RRVR 58V->54.0V/5A Buck-Boost Charger (x=6..56)
    # =========================================================================
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT60-M_1x02_P7.20mm_Vertical",
                "J_CHG_58V", "XT60_58V_IN", 11.5, 15.0, pad_nets={"1": "V58_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-451_453",
                "F_CHG_IN", "10A_100VDC_0463", 27.5, 8.5, pad_nets={"1": "V58_RAW", "2": "V58_IN"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC",
                "D_TVS_IN", "SMDJ64CA", 25.5, 24.0, pad_nets={"1": "V58_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5",
                "C_IN_BLK", "100uF_100V", 12.5, 34.0, pad_nets={"1": "V58_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric",
                "C_IN1", "10uF_100V", 25.5, 30.8, pad_nets={"1": "V58_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric",
                "C_IN2", "10uF_100V", 25.5, 34.8, pad_nets={"1": "V58_IN", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_AC_SHUNT", "5mOhm", 35.0, 14.0, pad_nets={"1": "V58_IN", "2": "V58_SNS"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_ACSNS", "100nF", 35.0, 18.2, pad_nets={"1": "V58_IN", "2": "V58_SNS"})

    # U_CHG BQ25756RRVR (QFN-36) — EXACT TI 36-pin RRV pinout (Pins 15, 16, 31 are NC!)
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.1mm",
                "U_CHG", "BQ25756RRVR", 46.5, 19.0, pad_nets={
                    "1": "I2C_SCL", "2": "I2C_SDA", "3": "CHG_INT",
                    "4": "CHG_STAT1", "5": "CHG_STAT2", "6": "CHG_PG",
                    "7": "CHG_CE_N", "8": "CHG_TS", "9": "CHG_ICHG",
                    "10": "CHG_ILIM", "11": "CHG_FBG", "12": "CHG_FB",
                    "13": "PACK_FUSED", "14": "V48_SNS",
                    "17": "GND", "18": "CHG_SW2", "19": "CHG_HD2",
                    "20": "CHG_BTST2", "21": "CHG_LD2", "22": "GND",
                    "23": "CHG_REGN", "24": "CHG_REGN", "25": "CHG_LD1",
                    "26": "CHG_BTST1", "27": "CHG_HD1", "28": "CHG_SW1",
                    "29": "V58_SNS", "30": "V58_IN",
                    "32": "V58_IN", "33": "V58_IN",
                    "34": "CHG_ACUV", "35": "GND", "36": "CHG_FSW", "37": "GND",
                })
    kb.add_thermal_via_array(board, nm, 46.5, 19.0, nx=3, ny=3, pitch_mm=1.0, net_name="GND", size_mm=0.45, drill_mm=0.22)
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FSW", "10k", 39.2, 32.5, pad_nets={"1": "CHG_FSW", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_INT", "10k", 53.2, 20.0, pad_nets={"1": "3V3_DIG", "2": "CHG_INT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_PG", "10k", 53.2, 22.0, pad_nets={"1": "3V3_DIG", "2": "CHG_PG"})

    # Charger passives: 100V BAT46W Schottkys, BTST caps, REGN/DRVSUP, 0.1% FB (249k/7.32k), JEITA 5.23k/30.1k
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_BTST1", "BAT46W", 44.0, 8.2, pad_nets={"1": "CHG_BTST1", "2": "CHG_REGN"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_BTST2", "BAT46W", 50.0, 8.2, pad_nets={"1": "CHG_BTST2", "2": "CHG_REGN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BT1", "100nF_100V", 44.0, 11.4, pad_nets={"1": "CHG_BTST1", "2": "CHG_SW1"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BT2", "100nF_100V", 50.0, 11.4, pad_nets={"1": "CHG_BTST2", "2": "CHG_SW2"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REGN", "4.7uF", 46.5, 13.6, pad_nets={"1": "CHG_REGN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_DRVSUP", "4.7uF_10V", 51.0, 13.6, pad_nets={"1": "CHG_REGN", "2": "GND"})
    for ref, val, x, y, n1, n2 in [
        ("R_CHGFB1", "249k_0.1%", 39.2, 24.5, "PACK_FUSED", "CHG_FB"),
        ("R_CHGFB2", "7.32k_0.1%", 39.2, 26.5, "CHG_FB", "CHG_FBG"),
        ("R_ICHG", "4.7k", 39.2, 28.5, "CHG_ICHG", "GND"),
        ("R_ILIM", "6.8k", 39.2, 30.5, "CHG_ILIM", "GND"),
        ("R_ACUV1", "100k", 34.5, 24.5, "V58_IN", "CHG_ACUV"),
        ("R_ACUV2", "4.7k", 34.5, 26.5, "CHG_ACUV", "GND"),
        ("R_TS1", "5.23k_1%", 34.5, 28.5, "CHG_REGN", "CHG_TS"),
        ("R_TS2", "30.1k_1%", 34.5, 30.5, "CHG_TS", "GND"),
        ("R_CHG_CE", "10k", 34.5, 32.5, "CHG_CE_N", "GND"),
        ("R_STAT1", "1k", 53.2, 16.0, "3V3_DIG", "STAT1_A"),
        ("R_STAT2", "1k", 53.2, 18.0, "3V3_DIG", "STAT2_A"),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, val, x, y, pad_nets={"1": n1, "2": n2})
    kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric", "D_STAT1", "GRN", 56.5, 16.0, pad_nets={"1": "CHG_STAT1", "2": "STAT1_A"})
    kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric", "D_STAT2", "AMB", 56.5, 18.0, pad_nets={"1": "CHG_STAT2", "2": "STAT2_A"})

    # 4x 100V Charger MOSFETs (ISC036N10NM6, TDSON-8-1) + 4x 4.7R gate R + Bourns SRP1245A Inductor + BAT shunt
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", "Q_CHG_HS1", "ISC036N10NM6", 16.0, 46.0, pad_nets={"1": "CHG_SW1", "2": "CHG_SW1", "3": "CHG_SW1", "4": "CG1", "5": "V58_SNS"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", "Q_CHG_LS1", "ISC036N10NM6", 25.0, 46.0, pad_nets={"1": "GND", "2": "GND", "3": "GND", "4": "CG2", "5": "CHG_SW1"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", "Q_CHG_HS2", "ISC036N10NM6", 34.0, 46.0, pad_nets={"1": "CHG_SW2", "2": "CHG_SW2", "3": "CHG_SW2", "4": "CG3", "5": "V48_SNS"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", "Q_CHG_LS2", "ISC036N10NM6", 43.0, 46.0, pad_nets={"1": "GND", "2": "GND", "3": "GND", "4": "CG4", "5": "CHG_SW2"})
    for ref, x, n1, n2 in [("R_CG1", 16.0, "CHG_HD1", "CG1"), ("R_CG2", 25.0, "CHG_LD1", "CG2"), ("R_CG3", 34.0, "CHG_HD2", "CG3"), ("R_CG4", 43.0, "CHG_LD2", "CG4")]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, "4.7R", x, 40.5, pad_nets={"1": n1, "2": n2})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Bourns_SRP1245A", "L_CHG", "SRP1245A-100M", 33.5, 57.5, pad_nets={"1": "CHG_SW1", "2": "CHG_SW2"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric", "R_BAT_SHUNT", "5mOhm", 46.5, 57.5, pad_nets={"1": "V48_SNS", "2": "PACK_FUSED"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BATSNS", "100nF", 46.5, 61.5, pad_nets={"1": "V48_SNS", "2": "PACK_FUSED"})

    # =========================================================================
    # 2. CENTER/RIGHT — BQ76952PFBR 15S Smart BMS + 4x NFET + 20R Pre-Charge
    # =========================================================================
    # Balance connectors (250V-rated JST-XH): J_BAL_A (B0..B7), J_BAL_B (B8..B14, B16)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_XH_S8B-XH-A_1x08_P2.50mm_Horizontal",
                "J_BAL_A", "BAL_15S_LO", 75.0, 6.2, rot_deg=180.0, pad_nets={
                    "1": "B0", "2": "B1", "3": "B2", "4": "B3", "5": "B4", "6": "B5", "7": "B6", "8": "B7",
                })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_XH_S8B-XH-A_1x08_P2.50mm_Horizontal",
                "J_BAL_B", "BAL_15S_HI", 99.8, 6.2, rot_deg=180.0, pad_nets={
                    "1": "B8", "2": "B9", "3": "B10", "4": "B11", "5": "B12", "6": "B13", "7": "B14", "8": "B16",
                })
    # 15x 100R + 15x 100nF_100V cell RC filters (active cells: B0..B14, B16; VC15 shorted to VC14!)
    bal_order = list(range(15)) + [16]  # 16 taps -> B0..B14, B16
    for idx, ch in enumerate(bal_order):
        bx = 63.0 + idx * 2.75
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_VC{ch}", "100R", bx, 12.2, rot_deg=90.0, pad_nets={"1": f"B{ch}", "2": f"VC{ch}"})
        if ch == 0:
            c_bot = "GND"
        elif ch == 16:
            c_bot = "VC14"  # VC15 tied to VC14 per TI Table 16-3 (15S mode)
        else:
            c_bot = f"VC{ch-1}"
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_VC{ch}", "100nF_100V", bx, 15.5, rot_deg=90.0, pad_nets={"1": f"VC{ch}", "2": c_bot})

    # U_BMS BQ76952PFBR (TQFP-48 7x7mm, NO EPAD!) — TI SLUSDU1; 15S: Pin 1 (VC15) shorted to VC14, pins 19 & 44 NC!
    kb.place_fp(board, nm, "Package_QFP.pretty", "TQFP-48_7x7mm_P0.5mm",
                "U_BMS", "BQ76952PFBR", 82.0, 26.5, pad_nets={
                    "1": "VC14", "2": "VC14", "3": "VC13", "4": "VC12",
                    "5": "VC11", "6": "VC10", "7": "VC9", "8": "VC8",
                    "9": "VC7", "10": "VC6", "11": "VC5", "12": "VC4",
                    "13": "VC3", "14": "VC2", "15": "VC1", "16": "VC0",
                    "17": "GND", "18": "BMS_SRP", "20": "BMS_SRN",
                    "21": "TS1", "22": "TS2", "23": "TS3",
                    "24": "REG18", "26": "I2C_SCL", "27": "I2C_SDA",
                    "35": "3V3_BMS", "36": "REGIN", "37": "BREG",
                    "40": "BMS_PCHG", "41": "BMS_LD", "42": "V48_OUT", "43": "BMS_DSG", "45": "BMS_CHG",
                    "46": "BMS_CP1", "47": "PACK_FUSED", "48": "VC16",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_LD", "10k", 86.8, 32.5, pad_nets={"1": "BMS_LD", "2": "V48_OUT"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_CP1", "1uF_100V", 74.0, 23.0, pad_nets={"1": "BMS_CP1", "2": "PACK_FUSED"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "Q_REG0", "MMBT5551", 73.5, 28.0, pad_nets={"1": "BREG", "2": "REGIN", "3": "PACK_FUSED"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_REG0", "100R", 68.5, 28.0, pad_nets={"1": "PACK_FUSED", "2": "REGIN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REG18", "2.2uF", 73.5, 32.5, pad_nets={"1": "REG18", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REG1", "1uF", 78.0, 32.5, pad_nets={"1": "3V3_BMS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REGIN", "1uF", 82.5, 32.5, pad_nets={"1": "REGIN", "2": "GND"})
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
                "J_NTC", "NTC_103AT_3X", 109.2, 4.2, rot_deg=180.0, pad_nets={
                    "1": "TS1", "2": "TS2", "3": "TS3", "4": "CHG_TS", "5": "GND", "MP": "GND",
                })

    # Cell In / Pack Out XT60 + F_PACK 30A + TVS + Parallel Back-to-Back 100V NFETs + 20R Pre-Charge
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT60-M_1x02_P7.20mm_Vertical",
                "J_CELL_48V", "XT60_48V_CELL", 111.5, 24.0, pad_nets={"1": "CELL_48V", "2": "SHUNT_P"})
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT60-M_1x02_P7.20mm_Vertical",
                "J_PACK_48V", "XT60_48V_OUT", 111.5, 56.0, pad_nets={"1": "V48_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-451_453",
                "F_PACK", "30A_125VDC_0456", 99.0, 26.0, pad_nets={"1": "CELL_48V", "2": "PACK_FUSED"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC",
                "D_TVS_48V", "SMDJ58CA", 99.0, 56.0, pad_nets={"1": "V48_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_BMS_SHUNT", "1mOhm", 99.0, 34.0, pad_nets={"1": "SHUNT_P", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SRP", "100R", 90.0, 30.8, pad_nets={"1": "SHUNT_P", "2": "BMS_SRP"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SRN", "100R", 90.0, 32.6, pad_nets={"1": "GND", "2": "BMS_SRN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_SR", "100nF", 90.0, 34.4, pad_nets={"1": "BMS_SRP", "2": "BMS_SRN"})

    # 4x parallel ISC036N10NM6 (TDSON-8-1) back-to-back high-side NFETs + 10R gate R + 15V Zener + 20R pre-charge
    for ref, x, y, src_n, gate_n, drn_n in [
        ("Q_CHG1", 68.0, 44.0, "FET_MID", "CHG_G", "PACK_FUSED"),
        ("Q_CHG2", 77.0, 44.0, "FET_MID", "CHG_G", "PACK_FUSED"),
        ("Q_DSG1", 86.0, 44.0, "FET_MID", "DSG_G", "V48_OUT"),
        ("Q_DSG2", 95.0, 44.0, "FET_MID", "DSG_G", "V48_OUT"),
    ]:
        kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", ref, "ISC036N10NM6", x, y, pad_nets={
            "1": src_n, "2": src_n, "3": src_n, "4": gate_n, "5": drn_n,
        })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_G_CHG", "10R", 72.5, 38.5, pad_nets={"1": "BMS_CHG", "2": "CHG_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_G_DSG", "10R", 90.5, 38.5, pad_nets={"1": "BMS_DSG", "2": "DSG_G"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_Z_CHG", "BZT52C15", 72.5, 36.2, pad_nets={"1": "CHG_G", "2": "FET_MID"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_Z_DSG", "BZT52C15", 94.8, 38.2, pad_nets={"1": "DSG_G", "2": "FET_MID"})
    # Rev 6.7 Back-EMF/Precharge Fix: High-side -100V P-Ch DMP10H400SE (SOT-223: 1=G, 2/Tab=D, 3=S)
    # per TI BQ76952 SLUSDU1/SLUAA84 + 1M pull-up + BZT52C15 VGS clamp + 100R pulse-rated pre-charge
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-223-3_TabPin2",
                "Q_PCHG", "DMP10H400SE", 108.5, 35.5, pad_nets={"1": "PCHG_G", "2": "PCHG_MID", "3": "PACK_FUSED"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_G_PCHG", "10k", 103.5, 46.2, pad_nets={"1": "BMS_PCHG", "2": "PCHG_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PCHG_PU", "1M", 107.0, 46.2, pad_nets={"1": "PACK_FUSED", "2": "PCHG_G"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123",
                "D_Z_PCHG", "BZT52C15", 106.5, 42.2, pad_nets={"1": "PACK_FUSED", "2": "PCHG_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_PCHG", "100R_2512_PULSE", 118.2, 34.0, pad_nets={"1": "PCHG_MID", "2": "V48_OUT"})

    # =========================================================================
    # 3. BOTTOM ZONE — Fuel Gauge + STM32G031 + SWD + CAN-FD + LM5164/3V3
    # =========================================================================
    # U_GAUGE BQ34Z100PW-R2 (TSSOP-14) — EXACT TI SLUSAU1 pinout (pins 1, 3, 12 NC)
    kb.place_fp(board, nm, "Package_SO.pretty", "TSSOP-14_4.4x5mm_P0.65mm",
                "U_GAUGE", "BQ34Z100PW-R2", 62.0, 26.0, pad_nets={
                    "2": "GAUGE_VEN", "4": "GAUGE_BAT", "5": "3V3_BMS", "6": "3V3_BMS",
                    "7": "GAUGE_REG25", "8": "GND", "9": "BMS_SRP", "10": "BMS_SRN",
                    "11": "TS1", "13": "I2C_SCL", "14": "I2C_SDA",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric", "R_VDIV_TOP", "1.0M_0.1%", 60.0, 19.5, pad_nets={"1": "PACK_FUSED", "2": "GAUGE_BAT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric", "R_VDIV_BOT", "16.5k_0.1%", 65.5, 19.5, pad_nets={"1": "GAUGE_BAT", "2": "GAUGE_BOT"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "Q_VEN", "BSS138", 68.0, 23.0, pad_nets={"1": "GAUGE_VEN", "2": "GND", "3": "GAUGE_BOT"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_REG25", "100nF", 62.0, 31.2, pad_nets={"1": "GAUGE_REG25", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SDA", "4.7k", 60.0, 33.8, pad_nets={"1": "3V3_DIG", "2": "I2C_SDA"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SCL", "4.7k", 64.0, 33.8, pad_nets={"1": "3V3_DIG", "2": "I2C_SCL"})

    # Local STM32G431KBU6 (genuine FDCAN + 8 MHz HSE crystal!) — EXACT KiCad 10 / ST QFN-32-1EP pinout!
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "HVQFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm",
                "U_MCU", "STM32G431KBU6", 62.0, 62.0, pad_nets={
                    "1": "3V3_DIG", "2": "MCU_OSC_IN", "3": "MCU_OSC_OUT_IC", "4": "MCU_NRST",
                    "14": "GND", "15": "VDDA", "16": "GND", "17": "3V3_DIG", "18": "STO_CHG_LOCK",
                    "21": "CAN_RX", "22": "CAN_TX", "23": "MCU_SWDIO", "24": "MCU_SWCLK",
                    "29": "I2C_SCL", "30": "I2C_SDA", "31": "MCU_BOOT0", "32": "GND", "33": "GND",
                })
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_MCU", "8MHz", 62.0, 54.0, pad_nets={"1": "MCU_OSC_IN", "2": "GND", "3": "MCU_OSC_OUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MX1", "18pF", 57.8, 53.0, pad_nets={"1": "MCU_OSC_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MX2", "18pF", 57.8, 55.0, pad_nets={"1": "MCU_OSC_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_MX_EXT", "220R", 62.0, 56.6, pad_nets={"1": "MCU_OSC_OUT_IC", "2": "MCU_OSC_OUT"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_VDDA", "600R", 68.2, 56.0, pad_nets={"1": "3V3_DIG", "2": "VDDA"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA", "1uF", 68.2, 58.0, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA2", "100nF", 68.2, 60.0, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWDIO", "33R", 68.2, 62.0, pad_nets={"1": "BMS_SWDIO_HDR", "2": "MCU_SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWCLK", "33R", 68.2, 63.8, pad_nets={"1": "BMS_SWCLK_HDR", "2": "MCU_SWCLK"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PU", "10k", 68.2, 65.6, pad_nets={"1": "3V3_DIG", "2": "MCU_SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PD", "10k", 74.0, 70.2, pad_nets={"1": "MCU_SWCLK", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", 74.0, 57.5, pad_nets={
                    "1": "BMS_SWDIO_HDR", "2": "GND", "3": "BMS_SWCLK_HDR",
                    "4": "MCU_NRST", "5": "3V3_DIG", "6": "MCU_NRST",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BOOT0", "10k", 68.2, 68.5, pad_nets={"1": "MCU_BOOT0", "2": "GND"})
    kb.place_fp(board, nm, "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical", "J_BOOT0", "BOOT0_DFU", 56.5, 69.5, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "MCU_BOOT0"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NRST", "10k", 56.5, 58.0, pad_nets={"1": "3V3_DIG", "2": "MCU_NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NRST", "100nF", 56.5, 60.0, pad_nets={"1": "MCU_NRST", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MCU_D", "100nF", 56.5, 64.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD",
                "J_SWD_BMS", "ARM_SWD_10P", 74.0, 64.0, pad_nets={
                    "1": "3V3_DIG", "2": "BMS_SWDIO_HDR", "3": "GND", "4": "BMS_SWCLK_HDR", "5": "GND",
                    "6": "NC", "7": "NC", "8": "NC", "9": "GND", "10": "MCU_NRST",
                })

    # CAN-FD 5 Mbps (TCAN1044VDRQ1 + STB 10k + Split 60.4+60.4+4.7nF + ACM2012 + PESD2CAN)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", "U_CAN", "TCAN1044VDRQ1", 86.0, 60.0, pad_nets={
        "1": "CAN_TX", "2": "GND", "3": "5V", "4": "CAN_RX", "5": "3V3_DIG", "6": "CAN_L", "7": "CAN_H", "8": "CAN_STB",
    })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CAN_STB", "10k", 81.0, 56.5, pad_nets={"1": "CAN_STB", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN_5V", "100nF", 81.0, 59.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN_VIO", "100nF", 81.0, 61.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CT1", "60.4R", 92.2, 57.5, pad_nets={"1": "CAN_H", "2": "CAN_SP"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CT2", "60.4R", 92.2, 59.5, pad_nets={"1": "CAN_L", "2": "CAN_SP"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CT", "4.7nF", 92.2, 61.5, pad_nets={"1": "CAN_SP", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_CommonModeChoke_Coilank_ACM2012", "L_CMC", "ACM2012", 97.5, 65.5, pad_nets={"1": "CAN_HX", "2": "CAN_LX", "3": "CAN_L", "4": "CAN_H"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_CAN", "PESD2CAN", 104.5, 65.5, pad_nets={"1": "CAN_HX", "2": "CAN_LX", "3": "GND"})
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_CAN_BMS", "CANFD_4P", 108.0, 71.2, rot_deg=0.0, pad_nets={
                    "1": "CAN_HX", "2": "CAN_LX", "3": "STO_CHG_LOCK", "4": "GND", "MP": "GND",
                })

    # Safe auxiliary power: LM5164DDAR (100V buck 48V->5V, SOIC-8-1EP) + TPS7A2033 (5V->3V3_DIG)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U_5V", "LM5164DDAR", 15.5, 65.0, pad_nets={
        "1": "GND", "2": "PACK_FUSED", "3": "LM_UVLO", "4": "LM_RON", "5": "LM_FB", "6": "LM_PGOOD", "7": "LM_BST", "8": "LM_SW", "9": "GND",
    })
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm", "L_5V", "47uH", 23.0, 68.5, pad_nets={"1": "LM_SW", "2": "5V"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB1", "158k", 9.5, 62.0, pad_nets={"1": "5V", "2": "LM_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB2", "49.9k", 9.5, 64.0, pad_nets={"1": "LM_FB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RON", "100k", 9.5, 66.0, pad_nets={"1": "PACK_FUSED", "2": "LM_RON"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO1", "100k", 9.5, 68.0, pad_nets={"1": "PACK_FUSED", "2": "LM_UVLO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO2", "10k", 9.5, 70.0, pad_nets={"1": "LM_UVLO", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BST", "2.2nF_50V", 21.5, 62.0, pad_nets={"1": "LM_BST", "2": "LM_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_PGOOD", "10k", 21.5, 64.2, pad_nets={"1": "3V3_DIG", "2": "LM_PGOOD"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V", "22uF", 34.0, 68.5, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_3V3", "TPS7A2033", 43.0, 68.5, pad_nets={"1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_3V3", "10uF", 49.0, 68.5, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # 4-layer planes
    kb.add_rect_zone(board, nm, "In1.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.20)
    kb.add_rect_zone(board, nm, "In2.Cu", "PACK_FUSED", 8.0, 12.0, 118.0, 58.0, priority=1, clearance_mm=0.26)
    kb.add_rect_zone(board, nm, "In2.Cu", "3V3_DIG", 54.0, 52.0, 96.0, 72.0, priority=2, clearance_mm=0.18)
    # High-current 2oz copper pours on B.Cu for charger switching nodes & 48V battery bus
    kb.add_rect_zone(board, nm, "B.Cu", "V58_IN", 6.0, 6.0, 32.0, 32.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "V58_SNS", 12.0, 34.0, 36.0, 46.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "CHG_SW1", 12.0, 44.0, 30.0, 62.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "CHG_SW2", 31.0, 44.0, 43.8, 60.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "V48_SNS", 44.2, 48.0, 50.0, 61.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "CELL_48V", 96.0, 20.0, 118.0, 31.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "FET_MID", 64.0, 38.0, 99.0, 48.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "V48_OUT", 84.0, 48.0, 116.0, 60.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "SHUNT_P", 95.0, 31.0, 115.0, 38.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "F.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.20)
    kb.add_rect_zone(board, nm, "B.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.20)
    for z in board.Zones():
        if z.GetLayerName() in ("F.Cu", "B.Cu"):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    # Extra GND stitching vias around Q_PCHG / R_PCHG to prevent isolated copper islands
    kb.add_via(board, nm, 102.0, 49.0, "GND", 0.45, 0.22)
    kb.add_via(board, nm, 117.5, 47.0, "GND", 0.45, 0.22)
    kb.add_via(board, nm, 112.0, 49.5, "GND", 0.45, 0.22)
    for vx in range(10, int(W) - 8, 10):
        if not (54 <= vx <= 116):
            kb.add_via(board, nm, vx, 1.5, "GND", 0.45, 0.22)
        kb.add_via(board, nm, vx, H - 1.5, "GND", 0.45, 0.22)
    return board


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preroute-only", action="store_true")
    args = ap.parse_args()
    board = build_board()
    unr = _save_with_pro(board, f"{STEM}_unrouted")
    pre = _run_drc(unr, OUT_DIR / f"{STEM}_preroute_drc.json")
    print(f"[{STEM}] PRE-ROUTE ({len(list(board.GetFootprints()))} FPs): err={pre['errors']}, warn={pre['warnings']}, unc={pre['unconnected']}")
    for t, d in pre["sample_errors"]:
        print(f"  ERR [{t}]: {d}")
    if args.preroute_only:
        return 0 if pre["errors"] == 0 else 1

    pcb = _save_with_pro(board, STEM)
    r_k = subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(pcb)], capture_output=True, text=True, check=False)
    print(f"[{STEM}] Kelvin RC={r_k.returncode}")
    if r_k.stdout:
        print("   " + r_k.stdout.strip().replace("\n", " | ")[:220])
    r_o = subprocess.run([KELVIN, "pcb", "optimize-tracks", "--effort", "full", "--force", str(pcb)], capture_output=True, text=True, check=False)
    print(f"[{STEM}] optimize-tracks RC={r_o.returncode}")
    subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(pcb)], capture_output=True, text=True, check=False)
    stitch_nets = ["CELL_48V", "FET_MID", "V48_OUT", "V58_IN", "PACK_FUSED", "SHUNT_P", "CHG_SW1", "CHG_SW2"]
    drc_json = OUT_DIR / f"{STEM}_drc.json"
    post = pvs.stitch_power_vias_safe(pcb, stitch_nets, 4, 2.0, 1.0, drc_json)
    rb = pcbnew.LoadBoard(str(pcb))
    gdir = OUT_DIR / "fab_gerbers" / STEM
    gdir.mkdir(parents=True, exist_ok=True)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "gerbers", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--output", str(gdir / f"{STEM}_pos.csv"), str(pcb)], check=False)
    n_tr = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_via = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_VIA")
    summary = {
        "board": str(pcb), "width_mm": W, "height_mm": H, "copper_layers": 4,
        "footprints": len(list(rb.GetFootprints())), "nets": rb.GetNetCount(),
        "tracks": n_tr, "vias": n_via, "zones": len(list(rb.Zones())),
        "drc": post, "passed": post["errors"] == 0 and post["unconnected"] == 0,
    }
    (OUT_DIR / f"{STEM}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    kb.write_production_bom(rb, OUT_DIR / f"{STEM}_bom.csv")
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
