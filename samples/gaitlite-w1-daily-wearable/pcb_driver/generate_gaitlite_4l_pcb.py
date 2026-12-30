#!/usr/bin/env python3
"""Generate GaitLite-4L (118 x 58 mm, 4-Layer 2 oz) Production Fire-Safe KiCad 10 PCB.

Upgraded Revision (Full Datasheet Passives & Protection):
  - F_BAT (20A Fuse_2512) + F_VBUS (5A Fuse_1206) + USBLC6-2SC6 USB ESD + SMDJ28CA TVS
  - 2x 220uF/50V Electrolytic Bulk Caps + VBAT ADC Divider + Board NTC Divider
  - Complete TPS54331DR 21.6V->5V Buck (FB divider, COMP RC, SS cap, EN/UVLO, IN/OUT MLCCs)
  - Complete BQ25756RRVR 6S Buck-Boost Charger (4x 40V TDSON-8 MOSFETs, 4x 4.7R gate R,
    AC/BAT 5mOhm shunts, CHG_FB divider, ICHG/ILIM/TS/REGN)
  - Dual DRV8316CR with nFAULT pull-ups, DRVOFF pull-downs, BK caps, CS RC filters
  - STM32G474 with VDDA ferrite bead + caps, BOOT0, NRST, SWD/BLE 33R series damping
  - True 9-axis IMU (ICM-42688-P LGA-14 + BMM350 WLCSP-9 + TPS7A2018 1.8V LDO, >=40 mm keepout)
  - Onboard HMI: SW_PWR, SW_MODE + pull-ups + debounce caps, 3 status LEDs + 330R limiters

Run with KiCad 10 bundled Python:
  ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    generate_gaitlite_4l_pcb.py --preroute-only   (or without flag to route via Kelvin v0.2.6)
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
    str(Path(__file__).resolve().parents[2] / "_archive/tools"),
)
sys.path.insert(0, _TOOLS_DIR)
import kicad10_board_builder as kb
import power_via_stitcher as pvs
import pcbnew

OUT_DIR = Path("samples/gaitlite-w1-daily-wearable/pcb_driver")
STEM = "gaitlite_4l_mainboard"
W, H = 134.0, 66.0
KELVIN = str(Path.home() / "Applications/Kelvin.app/Contents/MacOS/kelvin")


def _write_pro_and_save(board: pcbnew.BOARD, out_dir: Path, stem: str, net_classes: dict, net_assign: dict) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    pcb_path = out_dir / f"{stem}.kicad_pcb"
    pro_path = out_dir / f"{stem}.kicad_pro"

    classes = [
        {
            "bus_width": 12,
            "clearance": 0.12,
            "diff_pair_gap": 0.15,
            "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.15,
            "line_style": 0,
            "microvia_diameter": 0.25,
            "microvia_drill": 0.10,
            "name": "Default",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.15,
            "via_diameter": 0.40,
            "via_drill": 0.20,
            "wire_width": 6,
        }
    ]
    for cname, cfg in net_classes.items():
        classes.append(
            {
                "bus_width": 12,
                "clearance": cfg["clearance"],
                "diff_pair_gap": 0.15,
                "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.15,
                "line_style": 0,
                "microvia_diameter": 0.25,
                "microvia_drill": 0.10,
                "name": cname,
                "pcb_color": "rgba(0, 0, 0, 0.000)",
                "schematic_color": "rgba(0, 0, 0, 0.000)",
                "track_width": cfg["track_width"],
                "via_diameter": cfg["via_diameter"],
                "via_drill": cfg["via_drill"],
                "wire_width": 6,
            }
        )
    pro_data = {
        "board": {"design_settings": {"rules": {"min_clearance": 0.12, "min_hole_clearance": 0.18, "min_hole_to_hole": 0.20, "min_track_width": 0.12, "min_via_diameter": 0.40, "min_via_annular_width": 0.08, "min_through_hole_diameter": 0.20}}},
        "net_settings": {
            "classes": classes,
            "meta": {"version": 3},
            "netclass_assignments": net_assign,
        },
        "meta": {"filename": f"{stem}.kicad_pro", "version": 1},
    }
    pro_path.write_text(json.dumps(pro_data, indent=2), encoding="utf-8")
    pcbnew.SaveBoard(str(pcb_path), board)
    return pcb_path


def build_board_object() -> tuple[pcbnew.BOARD, dict, dict]:
    board = kb.make_board(n_copper=4, thickness_mm=1.6)
    nm: dict = {}

    kb.add_rounded_rect_outline(board, W, H, r_mm=2.0)

    # 4-layer RF antenna keepout at NW edge directly under U_RF antenna end
    kb.add_keepout_rect(
        board, ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"],
        8.5, 0.2, 21.0, 5.2,
        no_copper=True, no_tracks=True, no_vias=True, no_pads=False,
    )

    # 4x M2.5 plated mounting holes (GND)
    for ref, x, y in [("H1", 3.5, 3.5), ("H2", W - 3.5, 3.5), ("H3", 3.5, H - 3.5), ("H4", W - 3.5, H - 3.5)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_2.7mm_M2.5_Pad_TopBottom",
                    ref, "M2.5", x, y, pad_nets={"1": "GND"}, default_net="GND")

    # =========================================================================
    # 1. BOARD-EDGE PLUGGABLE CONNECTORS
    # =========================================================================
    # Visible 3D USB-C PD 3.0 65W Receptacle (GCT USB4105 w/ KiCad 10 STEP 3D model, opening flush with East X=134)
    kb.place_fp(board, nm, "Connector_USB.pretty", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
                "J_USBC", "USB_C_PD65W", 130.0, 13.5, rot_deg=90.0, pad_nets={
                    "A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "SH": "GND",
                    "A4": "VBUS_RAW", "B4": "VBUS_RAW", "A9": "VBUS_RAW", "B9": "VBUS_RAW",
                    "A5": "USB_CC1", "B5": "USB_CC2",
                    "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
                    "A8": "NC", "B8": "NC",
                })
    # Cost-Optimized Storage: Populated Primary microSD + DNP Optional WSON-8/SOIC-8 Pads ($0 base BOM!)
    # Removable microSD Push-Push Slot (Hirose DM3AT w/ KiCad 10 STEP 3D model, opening faces East X=134)
    kb.place_fp(board, nm, "Connector_Card.pretty", "microSD_HC_Hirose_DM3AT-SF-PEJM5",
                "J_MSD", "MICROSD_PRIMARY", 122.4, 31.8, rot_deg=90.0, pad_nets={
                    "1": "NC", "2": "SD_CS_N", "3": "MEM_MOSI", "4": "3V3_DIG",
                    "5": "MEM_SCK_R", "6": "GND", "7": "MEM_MISO", "8": "NC",
                    "9": "SD_CD_N", "10": "GND", "SH": "GND",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SD_ESD", "USBLC6-4SC6", 118.2, 19.5, pad_nets={
                    "1": "MEM_SCK_R", "2": "GND", "3": "MEM_MOSI",
                    "4": "MEM_MISO", "5": "3V3_DIG", "6": "SD_CS_N",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SD_CS", "10k", 113.0, 22.0, pad_nets={"1": "3V3_DIG", "2": "SD_CS_N"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SD_CD", "10k", 117.0, 22.0, pad_nets={"1": "3V3_DIG", "2": "SD_CD_N"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_SD_1", "100nF", 121.0, 22.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_SD_HOLD", "47uF_HOLD", 126.0, 21.8, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # Visible 3D 21.6V Battery Input Terminal (Phoenix MKDS-3 24A rated, wired to XT30 pack pigtail)
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal",
                "J_BAT", "BAT_21V6_24A", 127.6, 50.0, rot_deg=90.0, pad_nets={
                    "1": "VBAT_RAW", "2": "GND",
                })

    # Optional Unpopulated (DNP) Pads for future SLC NAND Flash / SPI FRAM ($0 base BOM!)
    kb.place_fp(board, nm, "Package_SON.pretty", "WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm",
                "U_NAND", "DNP_OPT_W25N01GV", 115.6, 44.5, pad_nets={
                    "1": "NAND_CS_N", "2": "MEM_MISO", "3": "3V3_DIG", "4": "GND",
                    "5": "MEM_MOSI", "6": "MEM_SCK_R", "7": "3V3_DIG", "8": "3V3_DIG", "9": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_MEM_SCK", "33R", 110.2, 41.0, pad_nets={"1": "MEM_SCK", "2": "MEM_SCK_R"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NAND_CS", "10k", 110.2, 43.0, pad_nets={"1": "3V3_DIG", "2": "NAND_CS_N"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NAND", "100nF", 110.2, 45.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_FRAM", "DNP_OPT_FRAM", 115.6, 53.0, pad_nets={
                    "1": "FRAM_CS_N", "2": "MEM_MISO", "3": "3V3_DIG", "4": "GND",
                    "5": "MEM_MOSI", "6": "MEM_SCK_R", "7": "3V3_DIG", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FRAM_CS", "10k", 110.2, 54.5, pad_nets={"1": "3V3_DIG", "2": "FRAM_CS_N"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_FRAM", "100nF", 110.2, 56.5, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # Full docs/23 Thermal Monitoring: MOSFET L/R NTC + Motor Stator L/R 103AT NTC Header + Skin TMP117!
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_STATOR_NTC", "STATOR_NTC_LR", 117.5, 4.2, rot_deg=180.0, pad_nets={
                    "1": "STATOR_L_NTC", "2": "GND", "3": "STATOR_R_NTC", "4": "GND", "MP": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STNL_PU", "10k", 114.2, 8.8, pad_nets={"1": "3V3_DIG", "2": "STATOR_L_NTC"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_STNL", "100nF", 114.2, 10.6, pad_nets={"1": "STATOR_L_NTC", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STNR_PU", "10k", 118.2, 8.8, pad_nets={"1": "3V3_DIG", "2": "STATOR_R_NTC"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_STNR", "100nF", 118.2, 10.6, pad_nets={"1": "STATOR_R_NTC", "2": "GND"})

    for side, net_n, tx, ty in [("L", "FET_L_NTC", 33.4, 24.4), ("R", "FET_R_NTC", 64.0, 27.6)]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"RT_FET_{side}", "10k_NTC", tx, ty, pad_nets={"1": net_n, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_FET{side}_PU", "10k", tx, ty + 1.8, pad_nets={"1": "3V3_DIG", "2": net_n})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_FET{side}", "100nF", tx, ty + 3.6, pad_nets={"1": net_n, "2": "GND"})

    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "U_TEMP_SKIN", "TMP117_0x49", 64.5, 9.2, pad_nets={
                    "1": "I2C_MAG_SCL", "2": "GND", "3": "TEMP_ALERT_N",
                    "4": "GND", "5": "3V3_DIG", "6": "I2C_MAG_SDA",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_TSKIN", "100nF", 64.5, 13.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_TALRT", "10k", 64.5, 5.2, pad_nets={"1": "3V3_DIG", "2": "TEMP_ALERT_N"})
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
                "J_MOT_L", "HIP_L_UVW", 11.84, 57.5, rot_deg=0.0, pad_nets={
                    "1": "ML_U", "2": "ML_V", "3": "ML_W",
                })
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
                "J_MOT_R", "HIP_R_UVW", 73.84, 57.5, rot_deg=0.0, pad_nets={
                    "1": "MR_U", "2": "MR_V", "3": "MR_W",
                })
    # Rev 5.0 FAIL-SAFE Hardware NC E-Stop (ACTIVE-HIGH DRVOFF!):
    #   NC CLOSED -> STO_RAW = GND -> DRVOFF_SAFE = LOW (motors enabled when MCU DRVOFF_MCU=LOW)
    #   NC OPEN / CABLE CUT -> R_STO_PU pulls STO_RAW HIGH -> D_STO_OR forces DRVOFF_SAFE = HIGH (motors Hi-Z!)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_ESTOP", "ESTOP_NC_4P", 31.8, 59.8, rot_deg=0.0, pad_nets={
                    "1": "GND", "2": "STO_RAW", "3": "GND", "4": "GND", "MP": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_STO_PU", "10k", 28.6, 51.8, pad_nets={"1": "3V3_DIG", "2": "STO_RAW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_STO_SER", "1k", 31.8, 51.8, pad_nets={"1": "STO_RAW", "2": "STO_KILL"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_STO_PD", "100k", 35.0, 51.8, pad_nets={"1": "DRVOFF_SAFE", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_STO", "100nF", 35.0, 54.6, pad_nets={"1": "STO_KILL", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23",
                "D_STO_OR", "BAT54C", 28.6, 54.6, pad_nets={"1": "STO_KILL", "2": "DRVOFF_MCU", "3": "DRVOFF_SAFE"})
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
                "J_ENC_L", "ENC_L_6P", 32.0, 4.2, rot_deg=180.0, pad_nets={
                    "1": "3V3_ENCL_F", "2": "GND", "3": "ENC_L_SCK_P", "4": "ENC_L_MISO_P",
                    "5": "ENC_L_MOSI_P", "6": "ENC_L_CS_P", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_ENCL", "200mA_PTC", 40.5, 10.0, pad_nets={"1": "3V3_DIG", "2": "3V3_ENCL_F"})
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
                "J_ENC_R", "ENC_R_6P", 74.0, 4.2, rot_deg=180.0, pad_nets={
                    "1": "3V3_ENCR_F", "2": "GND", "3": "ENC_R_SCK_P", "4": "ENC_R_MISO_P",
                    "5": "ENC_R_MOSI_P", "6": "ENC_R_CS_P", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_ENCR", "200mA_PTC", 69.0, 13.0, pad_nets={"1": "3V3_DIG", "2": "3V3_ENCR_F"})
    # 47R source-series damping + ESD protection on both short (<=0.32m) hip encoder SPI cables
    # Rev 3.2: Share DRV_SPI_SCK/MISO/MOSI with encoders (dedicated ENC_L_CS/ENC_R_CS) to free MCU pins 2/3/4
    for side, x0, sck_m, miso_m, mosi_m, cs_m in [
        ("L", 28.0, "DRV_SPI_SCK", "DRV_SPI_MISO", "DRV_SPI_MOSI", "ENC_L_CS"),
        ("R", 70.0, "DRV_SPI_SCK", "DRV_SPI_MISO", "DRV_SPI_MOSI", "ENC_R_CS"),
    ]:
        for idx, (n1, n2) in enumerate([
            (f"ENC_{side}_SCK_P", sck_m),
            (f"ENC_{side}_MISO_P", miso_m),
            (f"ENC_{side}_MOSI_P", mosi_m),
            (f"ENC_{side}_CS_P", cs_m),
        ], 1):
            kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                        f"R_E{side}{idx}", "47R", x0 + (idx - 1) * 2.5, 9.8, pad_nets={"1": n1, "2": n2})
        kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                    f"D_ENC_{side}", "USBLC6-4SC6", x0 + 3.8, 14.0, pad_nets={
                        "1": f"ENC_{side}_SCK_P", "2": "GND", "3": f"ENC_{side}_MISO_P",
                        "4": f"ENC_{side}_MOSI_P", "5": "3V3_DIG", "6": f"ENC_{side}_CS_P",
                    })
    # =========================================================================
    # 2. BLE 5.3 MODULE (MDBT50Q-1MV2 / nRF52840 w/ integrated PCB antenna — matches Raytac_MDBT50Q!)
    # =========================================================================
    kb.place_fp(board, nm, "RF_Module.pretty", "Raytac_MDBT50Q",
                "U_RF", "MDBT50Q-1MV2", 15.0, 12.6, pad_nets={
                    "1": "GND", "2": "GND", "15": "GND", "33": "GND", "55": "GND",
                    "3": "MEM_SCK", "4": "MEM_MOSI", "5": "MEM_MISO",
                    "6": "NAND_CS_N", "7": "FRAM_CS_N", "8": "SD_CS_N", "9": "SD_CD_N",
                    "10": "FET_L_NTC", "11": "FET_R_NTC", "12": "STATOR_L_NTC", "13": "STATOR_R_NTC", "14": "TEMP_ALERT_N",
                    "28": "3V3_RF", "30": "3V3_RF",
                    "17": "BLE_TX_RF", "18": "BLE_RX_RF",
                    "40": "RF_NRST", "51": "RF_SWDIO", "53": "RF_SWCLK",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5",
                "U_RFLDO", "TPS7A2033", 12.5, 24.0, pad_nets={
                    "1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_RF",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_RF_IN", "1uF", 8.8, 24.0, rot_deg=90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_RF_OUT", "1uF", 16.0, 24.0, rot_deg=90.0, pad_nets={"1": "3V3_RF", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_RF_BULK", "10uF", 19.2, 24.0, rot_deg=90.0, pad_nets={"1": "3V3_RF", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_RF_RST", "10k", 22.8, 17.5, pad_nets={"1": "3V3_RF", "2": "RF_NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_RF_RST", "100nF", 22.8, 19.3, pad_nets={"1": "RF_NRST", "2": "GND"})
    kb.place_fp(board, nm, "Connector.pretty", "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical",
                "J_SWD_RF", "TC2030_NRF52", 25.0, 23.5, pad_nets={
                    "1": "3V3_RF", "2": "RF_SWDIO_HDR", "3": "RF_NRST", "4": "RF_SWCLK_HDR", "5": "GND", "6": "NC",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_RF_SWDIO", "33R", 29.8, 22.0, pad_nets={"1": "RF_SWDIO_HDR", "2": "RF_SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_RF_SWCLK", "33R", 29.8, 23.8, pad_nets={"1": "RF_SWCLK_HDR", "2": "RF_SWCLK"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_RF_SWD_ESD", "USBLC6-4SC6", 29.8, 18.2, pad_nets={
                    "1": "RF_SWDIO_HDR", "2": "GND", "3": "RF_SWCLK_HDR",
                    "4": "RF_NRST", "5": "3V3_RF", "6": "RF_NRST",
                })

    # =========================================================================
    # 3. 100V LM5164DDAR 21.6V->5V SYNC BUCK (exact TI SNVSAN0 pinout & 1.2V Vref -> 5.00V) + 3V3 LDO
    # =========================================================================
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
                "U_5V", "LM5164DDAR", 10.5, 34.0, pad_nets={
                    "1": "GND", "2": "VBAT_21V6", "3": "BUCK_EN", "4": "LM_RON",
                    "5": "BUCK_FB", "6": "LM_PGOOD", "7": "BUCK_BOOT", "8": "BUCK_SW", "9": "GND",
                })
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm",
                "L_5V", "22uH", 10.2, 42.5, pad_nets={"1": "BUCK_SW", "2": "5V_RAW"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_BUCK_BT", "2.2nF_50V", 10.5, 29.5, pad_nets={"1": "BUCK_BOOT", "2": "BUCK_SW"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_5V_IN1", "10uF_50V", 4.6, 29.5, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_5V_IN2", "100nF_50V", 7.2, 29.5, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_5V_OUT", "22uF_16V", 4.6, 43.2, rot_deg=90.0, pad_nets={"1": "5V_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_5V_OUT2", "22uF_16V", 4.6, 49.0, rot_deg=90.0, pad_nets={"1": "5V_RAW", "2": "GND"})
    # Rev 3.3: 5 V Logic-Rail LC/Ferrite Pi-Filter (5V_RAW -> FB_5V_PI -> clean 5V)
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0805_2012Metric",
                "FB_5V_PI", "600R@100M_2A", 26.8, 45.2, pad_nets={"1": "5V_RAW", "2": "5V"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_5V_PI1", "10uF_16V", 31.4, 45.2, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_5V_PI2", "100nF", 35.4, 45.2, pad_nets={"1": "5V", "2": "GND"})
    # LM5164 Feedback (1.20*(1+158/49.9)=5.00V), RON, PGOOD pull-up & EN/UVLO!
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_FB1", "158k", 15.2, 37.5, pad_nets={"1": "5V_RAW", "2": "BUCK_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_FB2", "49.9k", 15.2, 39.3, pad_nets={"1": "BUCK_FB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_RON", "100k", 15.2, 41.1, pad_nets={"1": "VBAT_21V6", "2": "LM_RON"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PGOOD", "10k", 15.2, 42.9, pad_nets={"1": "3V3_DIG", "2": "LM_PGOOD"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_EN1", "100k", 15.2, 48.3, pad_nets={"1": "VBAT_21V6", "2": "BUCK_EN"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_EN2", "15k", 10.2, 48.3, pad_nets={"1": "BUCK_EN", "2": "GND"})
    # Rev 3.2: MCU software shutdown latch on LM5164 EN (zero-backfeed open-drain BSS138)
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23",
                "Q_PWR_KILL", "BSS138", 19.6, 46.2, pad_nets={"1": "PWR_KILL", "2": "GND", "3": "BUCK_EN"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PWR_KPD", "10k", 19.6, 49.4, pad_nets={"1": "PWR_KILL", "2": "GND"})

    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5",
                "U_3V3", "TPS7A2033_DIG", 16.5, 29.0, pad_nets={
                    "1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_3V3_OUT", "4.7uF", 16.5, 32.5, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # =========================================================================
    # 4. PROTECTION, FUSES, USB ESD & COMPLETE BQ25756RRVR 6S CHARGER STAGE
    # =========================================================================
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_1206_3216Metric",
                "F_VBUS", "5A", 104.5, 19.5, pad_nets={"1": "VBUS_RAW", "2": "VBUS_USBC"})
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "Q_VBUS_SW", "SI4435DDY", 112.0, 14.5, pad_nets={
                    "1": "VBUS_USBC", "2": "VBUS_USBC", "3": "VBUS_USBC",
                    "4": "PD_EN_SNK",
                    "5": "VBUS_SW_OUT", "6": "VBUS_SW_OUT", "7": "VBUS_SW_OUT", "8": "VBUS_SW_OUT",
                })
    # USBLC6-2SC6 Pin 5 VBUS ABSOLUTE MAX is 5.25V -> MUST tie to 5V, NEVER 20V VBUS_USBC!
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_USB_ESD", "USBLC6-2SC6", 104.5, 12.0, pad_nets={
                    "1": "USB_DP", "2": "GND", "3": "USB_DM",
                    "4": "USB_DM", "5": "5V", "6": "USB_DP",
                })
    # Replace passive 5.1k CC resistors with real USB-C PD 3.0 sink controller STUSB4500QTR!
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-24-1EP_4x4mm_P0.5mm_EP2.65x2.65mm",
                "U_PD", "STUSB4500QTR", 104.2, 7.4, pad_nets={
                    "1": "USB_CC1", "2": "USB_CC1", "4": "USB_CC2", "5": "USB_CC2",
                    "6": "PD_RST", "7": "I2C_MAG_SCL", "8": "I2C_MAG_SDA",
                    "9": "PD_DISCH", "10": "GND", "12": "GND", "13": "GND",
                    "16": "PD_EN_SNK", "18": "PD_VSENSE", "21": "PD_1V2",
                    "22": "3V3_DIG", "23": "PD_2V7", "24": "VBUS_USBC", "25": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PD_RST", "10k", 108.8, 4.2, pad_nets={"1": "PD_RST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PD_EN", "10k", 100.8, 15.2, pad_nets={"1": "3V3_DIG", "2": "PD_EN_SNK"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PD_VS", "1k", 100.8, 17.0, pad_nets={"1": "VBUS_USBC", "2": "PD_VSENSE"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_PD_1V2", "1uF", 108.8, 6.2, pad_nets={"1": "PD_1V2", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_PD_2V7", "1uF", 108.6, 2.0, pad_nets={"1": "PD_2V7", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_PD_VDD", "4.7uF_35V", 104.2, 2.5, pad_nets={"1": "VBUS_USBC", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_PD_DS", "100R", 100.8, 19.0, pad_nets={"1": "PD_DISCH", "2": "VBUS_USBC"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_VBUS", "10uF_35V", 102.5, 24.0, pad_nets={"1": "VBUS_USBC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                "C_VBUS2", "10uF_35V", 108.0, 24.0, pad_nets={"1": "VBUS_USBC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_VBUS_HF", "100nF_50V", 112.5, 24.0, pad_nets={"1": "VBUS_USBC", "2": "GND"})

    # Battery Fuse + TVS + Bat Shunt (zero overlap with XT30 [101.6..117.5, 34.3..48.7])
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_2512_6332Metric",
                "F_BAT", "20A", 96.8, 43.0, pad_nets={"1": "VBAT_RAW", "2": "VBAT_21V6"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC",
                "D_TVS", "SMDJ28CA", 96.0, 51.0, pad_nets={"1": "VBAT_21V6", "2": "GND"})

    # BQ25756RRVR (1-14S / 6S buck-boost charger) — EXACT TI 36-pin RRV pinout (Pins 15,16,31 are NC!)
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.1mm",
                "U_CHG", "BQ25756RRVR", 88.0, 14.5, pad_nets={
                    "1": "I2C_MAG_SCL", "2": "I2C_MAG_SDA", "3": "CHG_INT",
                    "4": "CHG_STAT1", "5": "CHG_STAT2", "6": "CHG_PG",
                    "7": "PD_EN_SNK", "8": "CHG_TS", "9": "CHG_ICHG",
                    "10": "CHG_ILIM", "11": "CHG_FBG", "12": "CHG_FB",
                    "13": "VBAT_21V6", "14": "VBAT_SNS",
                    "17": "GND", "18": "CHG_SW2", "19": "CHG_HD2",
                    "20": "CHG_BTST2", "21": "CHG_LD2", "22": "GND",
                    "23": "CHG_REGN", "24": "CHG_REGN", "25": "CHG_LD1",
                    "26": "CHG_BTST1", "27": "CHG_HD1", "28": "CHG_SW1",
                    "29": "VBUS_SNS", "30": "VBUS_SW_OUT",
                    "32": "VBUS_SW_OUT", "33": "VBUS_SW_OUT",
                    "34": "CHG_ACUV", "35": "GND", "36": "CHG_FSW", "37": "GND",
                })
    kb.add_thermal_via_array(board, nm, 88.0, 14.5, nx=3, ny=3, pitch_mm=1.0, net_name="GND", size_mm=0.45, drill_mm=0.22)
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FSW", "10k", 81.8, 7.2, pad_nets={"1": "CHG_FSW", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_INT", "10k", 94.5, 5.4, pad_nets={"1": "3V3_DIG", "2": "CHG_INT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_PG", "10k", 98.0, 5.4, pad_nets={"1": "3V3_DIG", "2": "CHG_PG"})

    # 4 external 60V Infineon MOSFETs (genuine PG-TDSON-8-1 BSC016N06NS — replaces placeholder '40V_NMOS'!)
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_CHG_HS1", "BSC016N06NS", 82.0, 25.0, pad_nets={
                    "1": "CHG_SW1", "2": "CHG_SW1", "3": "CHG_SW1", "4": "CG1", "5": "VBUS_SNS",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_CHG_LS1", "BSC016N06NS", 89.5, 25.0, pad_nets={
                    "1": "GND", "2": "GND", "3": "GND", "4": "CG2", "5": "CHG_SW1",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_CHG_HS2", "BSC016N06NS", 97.0, 25.0, pad_nets={
                    "1": "CHG_SW2", "2": "CHG_SW2", "3": "CHG_SW2", "4": "CG3", "5": "VBAT_SNS",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_CHG_LS2", "BSC016N06NS", 105.0, 29.0, pad_nets={
                    "1": "GND", "2": "GND", "3": "GND", "4": "CG4", "5": "CHG_SW2",
                })
    # Real 15A Isat Bourns SRP1038C power inductor (replaces saturating 4x4mm IFSC-1515AH!)
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Bourns_SRP1038C_10.0x10.0mm",
                "L_CHG", "SRP1038C-4R7M", 94.0, 34.8, pad_nets={"1": "CHG_SW1", "2": "CHG_SW2"})

    # 4x 4.7R gate resistors + AC/BAT shunts + BQ25756 FB/ICHG/ILIM/TS/REGN/BTST
    for ref, x, y, n1, n2 in [
        ("R_CG1", 82.0, 19.8, "CHG_HD1", "CG1"),
        ("R_CG2", 86.0, 19.8, "CHG_LD1", "CG2"),
        ("R_CG3", 90.0, 19.8, "CHG_HD2", "CG3"),
        ("R_CG4", 94.0, 19.8, "CHG_LD2", "CG4"),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, "4.7R", x, y, pad_nets={"1": n1, "2": n2})

    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_AC_SHUNT", "5mOhm", 97.5, 11.5, rot_deg=90.0, pad_nets={"1": "VBUS_SW_OUT", "2": "VBUS_SNS"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_BAT_SHUNT", "5mOhm", 107.2, 51.0, rot_deg=0.0, pad_nets={"1": "VBAT_SNS", "2": "VBAT_21V6"})
    # Charger feedback (0.1% Kelvin FBG return), ICHG/ILIM, JEITA 103AT-2 NTC (5.23k / 30.1k)
    for ref, val, x, y, n1, n2 in [
        ("R_CHGFB1", "249k_0.1%", 81.8, 9.2, "VBAT_21V6", "CHG_FB"),
        ("R_CHGFB2", "16.2k_0.1%", 81.8, 11.0, "CHG_FB", "CHG_FBG"),
        ("R_ICHG", "10k", 81.8, 12.8, "CHG_ICHG", "GND"),
        ("R_ILIM", "12k", 81.8, 14.6, "CHG_ILIM", "GND"),
        ("R_TS1", "5.23k_1%", 81.8, 16.4, "CHG_REGN", "CHG_TS"),
        ("R_TS2", "30.1k_1%", 81.8, 18.2, "CHG_TS", "GND"),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, val, x, y, pad_nets={"1": n1, "2": n2})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_REGN", "4.7uF", 88.0, 8.8, pad_nets={"1": "CHG_REGN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                "C_DRVSUP", "4.7uF_10V", 88.0, 6.2, pad_nets={"1": "CHG_REGN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BT1", "47nF", 93.0, 8.0, pad_nets={"1": "CHG_BTST1", "2": "CHG_SW1"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BT2", "47nF", 93.0, 9.8, pad_nets={"1": "CHG_BTST2", "2": "CHG_SW2"})
    # BQ25756 datasheet: 100V Schottky bootstrap diodes (BAT46W SOD-123), ACUV divider, STAT1/2 LEDs, Kelvin sense caps
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123",
                "D_BTST1", "BAT46W", 92.6, 3.6, pad_nets={"1": "CHG_BTST1", "2": "CHG_REGN"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123",
                "D_BTST2", "BAT46W", 97.6, 3.6, pad_nets={"1": "CHG_BTST2", "2": "CHG_REGN"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_ACUV1", "100k", 81.8, 3.6, pad_nets={"1": "VBUS_USBC", "2": "CHG_ACUV"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_ACUV2", "10k", 81.8, 5.4, pad_nets={"1": "CHG_ACUV", "2": "GND"})
    kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric",
                "D_STAT1", "GRN", 84.4, 2.8, pad_nets={"1": "CHG_STAT1", "2": "STAT1_A"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_STAT1", "1k", 84.4, 4.4, pad_nets={"1": "3V3_DIG", "2": "STAT1_A"})
    kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric",
                "D_STAT2", "AMB", 87.8, 2.8, pad_nets={"1": "CHG_STAT2", "2": "STAT2_A"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_STAT2", "1k", 87.8, 4.4, pad_nets={"1": "3V3_DIG", "2": "STAT2_A"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_ACSNS", "100nF", 97.5, 16.4, pad_nets={"1": "VBUS_SW_OUT", "2": "VBUS_SNS"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BATSNS", "100nF", 107.2, 54.6, pad_nets={"1": "VBAT_SNS", "2": "VBAT_21V6"})
    # Dedicated 4-pin BMS host connector (I2C + external pack 103AT NTC + GND)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_BMS", "BMS_HOST_4P", 102.5, 59.5, rot_deg=0.0, pad_nets={
                    "1": "I2C_MAG_SDA", "2": "I2C_MAG_SCL", "3": "CHG_TS", "4": "GND", "MP": "GND",
                })
    # Rev 4.2: External Waist-Pack HMI Panel Button Breakout (J_HMI_PANEL, 6P JST-GH, BOT +Y outward)
    # Wired parallel to onboard SW_PWR/MODE/UP/DN protection channels (D_SW_ESD + 10k PU + 100nF + 1k SR -> U_MCU 59/9/58/28)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
                "J_HMI_PANEL", "WAIST_HMI_6P", 116.5, 61.5, rot_deg=0.0, pad_nets={
                    "1": "3V3_HMI_F", "2": "GND", "3": "SW_PWR_R",
                    "4": "SW_MODE_R", "5": "SW_UP_R", "6": "SW_DN_R", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_HMI", "500mA_PTC", 124.5, 55.0, pad_nets={"1": "3V3_DIG", "2": "3V3_HMI_F"})

    # =========================================================================
    # 5. DUAL TI DRV8316CR + 220uF ELECTROLYTICS + SAFE-BOOT & SENSE RC
    # =========================================================================
    def place_drv(side: str, cx: float, cy: float, ex: float, mot_pref: str, pwm_pref: str, cs_net: str):
        # EXACT TI DRV8316CR (40-pin RGF / VQFN-40-1EP) pinout!
        drv_nets = {
            "1": f"DRV_CS_{side}", "2": "GND", "3": f"BK_{side}", "4": "GND", "5": f"BK_SW_{side}",
            "6": f"CPL_{side}", "7": f"CPH_{side}", "8": f"VCP_{side}",
            "9": "VBAT_21V6", "10": "VBAT_21V6", "11": "VBAT_21V6", "12": "GND",
            "13": f"{mot_pref}_U", "14": f"{mot_pref}_U", "15": "GND",
            "16": f"{mot_pref}_V", "17": f"{mot_pref}_V", "18": "GND",
            "19": f"{mot_pref}_W", "20": f"{mot_pref}_W",
            "21": "DRVOFF_SAFE", "22": "DRV_FAULT_N", "23": "3V3_DIG",
            "24": f"AVDD_{side}", "25": "GND",
            "26": f"{pwm_pref}_HA", "27": f"{pwm_pref}_LA",
            "28": f"{pwm_pref}_HB", "29": f"{pwm_pref}_LB",
            "30": f"{pwm_pref}_HC", "31": f"{pwm_pref}_LC",
            "32": "DRV_SPI_MISO", "33": "DRV_SPI_MOSI", "34": "DRV_SPI_SCK", "35": cs_net,
            "36": f"AVDD_{side}", "38": f"DRV_CS_{side}B", "41": "GND",
        }
        kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm",
                    f"U_DRV_{side}", f"DRV8316CR_{side}", cx, cy, pad_nets=drv_nets)
        kb.add_thermal_via_array(board, nm, cx, cy, nx=3, ny=3, pitch_mm=1.0, net_name="GND", size_mm=0.45, drill_mm=0.22)

        sx = -1.0 if side == "L" else 1.0
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_8x10.5",
                    f"C_ELEC_{side}", "220uF_50V", ex, cy + (4.5 if side == "R" else 0.0), rot_deg=90.0,
                    pad_nets={"1": "VBAT_21V6", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric",
                    f"C_VM1_{side}", "10uF_50V", cx + sx * 5.8, cy - 3.0, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric",
                    f"C_VM2_{side}", "10uF_50V", cx + sx * 5.8, cy + 3.0, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                    f"C_VMF_{side}", "100nF_50V", cx + sx * 3.0, cy - 6.8, pad_nets={"1": "VBAT_21V6", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_CP_{side}", "47nF_25V", cx - sx * 1.4, cy - 4.8, pad_nets={"1": f"CPH_{side}", "2": f"CPL_{side}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                    f"C_VCP_{side}", "1uF_16V", cx + sx * 1.8, cy - 4.8, pad_nets={"1": f"VCP_{side}", "2": "VBAT_21V6"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_AVDD_{side}", "1uF", cx - sx * 4.4, cy - 2.2, rot_deg=90.0, pad_nets={"1": f"AVDD_{side}", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_BK_{side}", "22uF_10V", cx - sx * 4.4, cy + 1.8, rot_deg=90.0, pad_nets={"1": f"BK_{side}", "2": "GND"})
        # TI SLVSF97 DRV8316CR mandatory resistor-mode buck series resistor (22R)
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric",
                    f"R_BK_{side}", "22R", cx - sx * 6.8, cy + 5.8, pad_nets={"1": f"BK_SW_{side}", "2": f"BK_{side}"})
        # Wired-OR open-drain nFAULT pull-up (single R_NFLT_L), DRVOFF pull-down, CS RC filter
        if side == "L":
            kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                        f"R_NFLT_{side}", "10k", cx - sx * 6.8, cy - 2.2, pad_nets={"1": "3V3_DIG", "2": "DRV_FAULT_N"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    f"R_DRVOFF_{side}", "10k", cx - sx * 6.8, cy - 0.2, pad_nets={"1": "DRVOFF_MCU", "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    f"R_CS_{side}", "100R", cx - sx * 6.8, cy + 1.8, pad_nets={"1": f"DRV_CS_{side}", "2": f"ADC_CS_{side}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_CS_{side}", "1nF", cx - sx * 6.8, cy + 3.8, pad_nets={"1": f"ADC_CS_{side}", "2": "GND"})
        # Rev 4.4: 2nd FOC current-sense channel (SOB) + VREF decoupling
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    f"R_CS_{side}B", "100R", cx - sx * 3.0, cy + 6.8, pad_nets={"1": f"DRV_CS_{side}B", "2": f"ADC_CS_{side}B"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_CS_{side}B", "1nF", cx - sx * 3.0, cy + 5.0, pad_nets={"1": f"ADC_CS_{side}B", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    f"C_VREF_{side}", "100nF", cx, cy + 4.8, pad_nets={"1": "3V3_DIG", "2": "GND"})

    place_drv("L", 37.5, 36.0, 24.5, "ML", "PWM_L", "DRV_L_CS")
    place_drv("R", 71.0, 36.0, 82.8, "MR", "PWM_R", "DRV_R_CS")

    # =========================================================================
    # 6. CENTRAL STM32G474RET6 MCU (LQFP-64) + VDDA + VBAT/NTC + CAN-FD + HMI + SWD
    # =========================================================================
    # EXACT KiCad 10 STM32G474RETx (LQFP-64) pinout — ZERO power/GND collisions!
    kb.place_fp(board, nm, "Package_QFP.pretty", "LQFP-64_10x10mm_P0.5mm",
                "U_MCU", "STM32G474RET6", 53.5, 25.5, pad_nets={
                    "1": "3V3_DIG", "16": "3V3_DIG", "32": "3V3_DIG", "48": "3V3_DIG", "64": "3V3_DIG",
                    "28": "VDDA", "29": "VDDA",
                    "15": "GND", "27": "GND", "31": "GND", "47": "GND", "63": "GND",
                    "5": "OSC_IN", "6": "OSC_OUT_MCU", "7": "NRST", "61": "BOOT0",
                    "49": "SWDIO_M", "50": "SWCLK_M", "56": "SWO",
                    "45": "CAN_RX", "46": "CAN_TX",
                    "59": "I2C_MAG_SCL", "60": "I2C_MAG_SDA",
                    "43": "BLE_TX_MCU", "44": "BLE_RX_MCU",
                    "2": "MCU_LED_STAT", "3": "MCU_LED_FLT", "4": "PWR_KILL",
                    "8": "ENC_L_CS", "9": "SW_MODE_N", "10": "DRVOFF_MCU", "11": "IMU_INT1",
                    "12": "ADC_CS_L", "13": "ADC_CS_LB", "14": "ADC_CS_R", "17": "ADC_CS_RB",
                    "18": "VBAT_ADC", "19": "TEMP_ADC",
                    "20": "PWM_L_HA", "21": "PWM_L_LA", "22": "PWM_L_HB", "23": "PWM_L_LB", "24": "PWM_L_HC", "25": "PWM_L_LC",
                    "26": "DRV_FAULT_N", "30": "ENC_R_CS",
                    "33": "PWM_R_HA", "34": "PWM_R_LA", "35": "PWM_R_HB", "36": "PWM_R_LB", "37": "PWM_R_HC", "38": "PWM_R_LC",
                    "39": "DRV_SPI_SCK", "40": "DRV_SPI_MISO", "41": "DRV_SPI_MOSI", "42": "DRV_L_CS", "51": "DRV_R_CS",
                    "52": "IMU_SCK", "53": "IMU_MISO", "54": "IMU_MOSI", "55": "IMU_CS_N",
                    "57": "SW_DN_N", "58": "SW_UP_N", "62": "SW_PWR_N",
                })

    # 4x VDD decoupling + VDDA ferrite + caps + Crystal + NRST + BOOT0 + Series damping
    for ref, x, y, rot, net in [
        ("C_MCU1", 49.5, 17.5, 0.0, "3V3_DIG"),
        ("C_MCU2", 61.8, 22.8, 90.0, "3V3_DIG"),
        ("C_MCU3", 51.0, 33.4, 0.0, "3V3_DIG"),
        ("C_MCU4", 56.0, 17.5, 0.0, "3V3_DIG"),
    ]:
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", ref, "100nF", x, y, rot_deg=rot, pad_nets={"1": net, "2": "GND"})

    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric",
                "FB_VDDA", "600R@100M", 65.2, 22.0, pad_nets={"1": "3V3_DIG", "2": "VDDA"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_VDDA1", "1uF", 65.2, 24.2, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_VDDA2", "100nF", 65.2, 26.0, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm",
                "Y1", "8MHz", 44.5, 21.5, pad_nets={"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_X1", "18pF", 40.5, 20.5, pad_nets={"1": "OSC_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_X2", "18pF", 40.5, 22.5, pad_nets={"1": "OSC_OUT", "2": "GND"})
    # ST AN2867 HSE drive-limiting damping resistor (all 64 pins used -> RTC uses HSE/32 prescaler from Y1 8 MHz ±20 ppm)
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_OSC_EXT", "220R", 44.5, 24.2, pad_nets={"1": "OSC_OUT_MCU", "2": "OSC_OUT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_NRST", "10k", 44.6, 28.0, pad_nets={"1": "3V3_DIG", "2": "NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_NRST", "100nF", 44.6, 29.8, pad_nets={"1": "NRST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BOOT0", "10k", 61.8, 29.8, pad_nets={"1": "BOOT0", "2": "GND"})

    # SWD & BLE series damping resistors (33R into ARM 10-pin header!)
    for ref, x, y, n1, n2 in [
        ("R_SWDIO", 56.2, 33.4, "SWDIO_M", "SWDIO_HDR"),
        ("R_SWCLK", 59.2, 33.4, "SWCLK_M", "SWCLK_HDR"),
        ("R_BLE_TX", 44.6, 18.2, "BLE_TX_MCU", "BLE_TX_RF"),
        ("R_BLE_RX", 44.6, 16.4, "BLE_RX_MCU", "BLE_RX_RF"),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, "33R", x, y, pad_nets={"1": n1, "2": n2})

    # VBAT ADC divider + Board NTC thermal sense
    for ref, val, x, y, n1, n2 in [
        ("R_VBAT1", "100k", 69.8, 22.0, "VBAT_21V6", "VBAT_ADC"),
        ("R_VBAT2", "10k", 69.8, 23.8, "VBAT_ADC", "GND"),
        ("R_NTC_PU", "10k", 74.2, 22.0, "3V3_DIG", "TEMP_ADC"),
        ("RT_BRD", "10k_NTC", 74.2, 23.8, "TEMP_ADC", "GND"),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref, val, x, y, pad_nets={"1": n1, "2": n2})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_VBAT", "100nF", 69.8, 25.6, pad_nets={"1": "VBAT_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_NTC", "100nF", 74.2, 25.6, pad_nets={"1": "TEMP_ADC", "2": "GND"})

    # Standard ARM Cortex-M 10-Pin 1.27mm SWD Header (Rev 4.5: 10k PU/PD + USBLC6-4SC6 ESD) + BOOT0 DFU Jumper (DS12288: PB8/Pin61)
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD",
                "J_SWD_MCU", "ARM_SWD_10P", 53.5, 52.8, rot_deg=90.0, pad_nets={
                    "1": "3V3_DIG", "2": "SWDIO_HDR", "3": "GND", "4": "SWCLK_HDR", "5": "GND",
                    "6": "SWO", "7": "NC", "8": "NC", "9": "GND", "10": "NRST",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_SWD_PU", "10k", 47.2, 48.9, pad_nets={"1": "3V3_DIG", "2": "SWDIO_M"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_SWD_PD", "10k", 58.5, 50.6, pad_nets={"1": "SWCLK_M", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", 46.8, 51.6, pad_nets={
                    "1": "SWDIO_HDR", "2": "GND", "3": "SWCLK_HDR",
                    "4": "SWO", "5": "3V3_DIG", "6": "NRST",
                })
    kb.place_fp(board, nm, "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical",
                "J_BOOT0", "BOOT0_DFU", 64.5, 16.8, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "BOOT0"})

    # CAN-FD 5 Mbps External Trunk (TCAN1044V + ACM2012 CMC + PESD2CAN + Split 60.4+60.4R + 4.7nF + JST-GH 4P)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_CAN", "TCAN1044VDRQ1", 62.5, 55.2, pad_nets={
                    "1": "CAN_TX", "2": "GND", "3": "5V", "4": "CAN_RX",
                    "5": "3V3_DIG", "6": "CANL", "7": "CANH", "8": "CAN_STB",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_CAN_STB", "10k", 66.8, 58.2, pad_nets={"1": "CAN_STB", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_CAN", "100nF", 62.5, 60.2, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_CAN_VIO", "100nF", 66.2, 60.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_CT1", "60.4R", 54.0, 57.6, pad_nets={"1": "CANH", "2": "CAN_SPLIT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_CT2", "60.4R", 54.0, 59.4, pad_nets={"1": "CANL", "2": "CAN_SPLIT"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_CT", "4.7nF", 54.0, 61.2, pad_nets={"1": "CAN_SPLIT", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_CommonModeChoke_Coilank_ACM2012",
                "L_CAN_CMC", "ACM2012", 48.0, 55.0, pad_nets={
                    "1": "CANH_EXT", "2": "CANL_EXT", "3": "CANL", "4": "CANH",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23",
                "D_CAN_ESD", "PESD2CAN", 41.5, 54.6, pad_nets={
                    "1": "CANH_EXT", "2": "CANL_EXT", "3": "GND",
                })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_CAN", "CANFD_4P", 41.5, 59.8, rot_deg=0.0, pad_nets={
                    "1": "CANH_EXT", "2": "CANL_EXT", "3": "5V", "4": "GND", "MP": "GND",
                })

    # Rev 3.2 Onboard HMI: 4 tactile buttons (2x2 center array) + 10k PU + 100nF + 1k series R + USBLC6 ESD
    hmi_btns = [
        ("SW_PWR", "PWR", "SW_PWR_R", "SW_PWR_N", "R_SW1", "C_SW1", "R_SWS1", 49.0, 38.2, 53.8, 35.6),
        ("SW_MODE", "MODE", "SW_MODE_R", "SW_MODE_N", "R_SW2", "C_SW2", "R_SWS2", 58.6, 38.2, 53.8, 38.6),
        ("SW_UP", "ASSIST+", "SW_UP_R", "SW_UP_N", "R_SW3", "C_SW3", "R_SWS3", 49.0, 42.4, 53.8, 41.6),
        ("SW_DN", "ASSIST-", "SW_DN_R", "SW_DN_N", "R_SW4", "C_SW4", "R_SWS4", 58.6, 42.4, 53.8, 44.0),
    ]
    for sref, sval, raw_n, mcu_n, r_pu, c_db, r_sr, bx, by, px, py in hmi_btns:
        kb.place_fp(board, nm, "Button_Switch_SMD.pretty", "SW_SPST_B3U-1000P",
                    sref, sval, bx, by, pad_nets={"1": raw_n, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    r_pu, "10k", px - 1.3, py, pad_nets={"1": "3V3_DIG", "2": raw_n})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                    c_db, "100nF", px + 1.3, py, pad_nets={"1": raw_n, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    r_sr, "1k", px, py + 1.45, pad_nets={"1": raw_n, "2": mcu_n})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SW_ESD", "USBLC6-4SC6", 67.4, 46.8, pad_nets={
                    "1": "SW_PWR_R", "2": "GND", "3": "SW_MODE_R",
                    "4": "SW_UP_R", "5": "3V3_DIG", "6": "SW_DN_R",
                })

    # Rev 3.2 LEDs: PWR = HW 3.3V indicator; STAT & FLT = Active-Low MCU-driven w/ series 330R
    for lref, col, rref, a_net, k_net, lx in [
        ("D_LED_PWR", "GRN", "R_LED1", "LED_PWR_A", "GND", 44.5),
        ("D_LED_STAT", "CYA", "R_LED2", "LED_STAT_A", "MCU_LED_STAT", 51.8),
        ("D_LED_FLT", "RED", "R_LED3", "LED_FLT_A", "MCU_LED_FLT", 59.1),
    ]:
        kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric",
                    lref, col, lx, 47.2, pad_nets={"1": k_net, "2": a_net})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                    rref, "330R", lx + 3.2, 47.2, pad_nets={"1": "3V3_DIG", "2": a_net})

    # =========================================================================
    # 7. TRUE 9-AXIS IMU ZONE (Motor-Farthest North-Center, >= 40 mm from Motors)
    # =========================================================================
    kb.place_fp(board, nm, "Package_LGA.pretty", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
                "U_IMU", "ICM-42688-P", 53.5, 13.0, pad_nets={
                    "1": "IMU_MISO", "2": "NC", "3": "NC", "4": "IMU_INT1",
                    "5": "3V3_DIG", "6": "GND", "7": "GND", "8": "3V3_DIG",
                    "9": "NC", "10": "NC", "11": "NC", "12": "IMU_CS_N",
                    "13": "IMU_SCK", "14": "IMU_MOSI",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_IMU_V1", "2.2uF", 49.5, 12.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_IMU_V2", "100nF", 49.5, 14.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_IMU_IO", "10nF", 57.5, 13.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    kb.place_fp(board, nm, "Package_CSP.pretty", "WLCSP-9_1.21x1.22mm_Layout3x3_P0.4mm",
                "U_MAG", "BMM350", 53.5, 5.8, pad_nets={
                    "A1": "NC", "A2": "I2C_MAG_SDA", "A3": "I2C_MAG_SCL",
                    "B1": "GND", "B2": "GND", "B3": "3V3_DIG",
                    "C1": "1V8_MAG", "C2": "MAG_CRST", "C3": "GND",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5",
                "U_1V8", "TPS7A2018", 46.2, 5.8, pad_nets={
                    "1": "3V3_DIG", "2": "GND", "3": "3V3_DIG", "4": "NC", "5": "1V8_MAG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_1V8_I", "1uF", 43.0, 5.8, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_1V8_O", "1uF", 48.8, 5.8, rot_deg=90.0, pad_nets={"1": "1V8_MAG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BMM_V", "100nF", 50.6, 5.8, rot_deg=90.0, pad_nets={"1": "1V8_MAG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_CRST", "2.2uF", 56.0, 5.8, rot_deg=90.0, pad_nets={"1": "MAG_CRST", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BMM_IO", "100nF", 53.5, 8.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_SDA", "4.7k", 59.0, 5.0, pad_nets={"1": "I2C_MAG_SDA", "2": "3V3_DIG"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_SCL", "4.7k", 59.0, 6.8, pad_nets={"1": "I2C_MAG_SCL", "2": "3V3_DIG"})

    # =========================================================================
    # 8. APPLE-GRADE FIDUCIALS, ICT TEST-POINT COLUMN, COPPER PLANES & EMI VIA FENCE
    # =========================================================================
    # Rev 5.1: Hardware-Autonomous 21.6 V Active Regen Brake Chopper (26.91 V ON / 25.89 V OFF > 25.2 V 6S full charge)
    # Rev 6.7 Back-EMF Fix: Logic-level 60V Infineon BSC030N06LS5 (Rds(on) @ 4.5V!) + 6.8R pulse dump + D_SMB SS56 (5A/60V)
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_BRK", "BSC030N06LS5", 104.5, 36.2, pad_nets={"1": "GND", "2": "GND", "3": "GND", "4": "BRK_G", "5": "BRK_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_BRK_DUMP", "6.8R_2512_PULSE", 90.0, 58.8, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMB",
                "D_BRK_FW", "SS56", 94.8, 58.8, rot_deg=90.0, pad_nets={"1": "VBAT_21V6", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_G", "10R", 102.5, 32.8, pad_nets={"1": "BRK_DRV", "2": "BRK_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_GS", "10k", 106.5, 32.8, pad_nets={"1": "BRK_G", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5",
                "U_BRK_CMP", "TLV3201", 71.8, 48.6, pad_nets={"1": "BRK_DRV", "2": "GND", "3": "BRK_SNS", "4": "BRK_REF", "5": "5V"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23",
                "U_BRK_REF", "TLV431DBZ", 71.8, 44.0, pad_nets={"1": "BRK_REF", "2": "BRK_REF", "3": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_REF", "4.7k", 76.6, 44.6, pad_nets={"1": "5V", "2": "BRK_REF"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_OV1", "205k", 76.6, 46.4, pad_nets={"1": "VBAT_21V6", "2": "BRK_SNS"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_OV2", "10k", 76.6, 48.2, pad_nets={"1": "BRK_SNS", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric",
                "R_BRK_HYST", "1.0M", 76.6, 50.0, pad_nets={"1": "BRK_DRV", "2": "BRK_SNS"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BRK_CMP", "100nF", 76.6, 42.8, pad_nets={"1": "5V", "2": "GND"})

    # Rev 3.3: 6x Motor-Phase Switching-Node RC Snubbers (4.7R + 1nF_50V, damps ~76 MHz ringing)
    for ph, x, y in [("LU", 37.8, 44.2), ("LV", 37.8, 47.6), ("LW", 37.8, 51.0)]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric",
                    f"R_SNUB_{ph}", "4.7R", x, y, pad_nets={"1": f"M{ph[0]}_{ph[1]}", "2": f"SNUB_{ph}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                    f"C_SNUB_{ph}", "1nF_50V", x + 3.4, y, pad_nets={"1": f"SNUB_{ph}", "2": "GND"})
    for ph, x, y in [("RU", 82.0, 48.2), ("RV", 85.6, 48.2), ("RW", 89.2, 48.2)]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric",
                    f"R_SNUB_{ph}", "4.7R", x, y, pad_nets={"1": f"M{ph[0]}_{ph[1]}", "2": f"SNUB_{ph}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric",
                    f"C_SNUB_{ph}", "1nF_50V", x, y + 2.0, pad_nets={"1": f"SNUB_{ph}", "2": "GND"})

    # 3 Asymmetric Global Optical SMT Fiducials (1.0mm ENIG Cu / 2.0mm mask opening)
    for fref, fx, fy in [("FID1", 6.2, 8.2), ("FID2", W - 7.4, H - 7.4), ("FID3", 6.2, 55.4)]:
        kb.place_fp(board, nm, "Fiducial.pretty", "Fiducial_1mm_Mask2mm",
                    fref, "FID_1MM", fx, fy, pad_nets={})

    # Aligned ENIG ICT Bed-of-Nails Factory Test-Point Row (2.4 mm pitch, clear between J_MOT_L and U_DRV_L)
    for tref, tnet, tx in [
        ("TP_VBAT", "VBAT_21V6", 24.4),
        ("TP_5V", "5V", 26.8),
        ("TP_3V3", "3V3_DIG", 29.2),
        ("TP_STO", "STO_KILL", 31.6),
        ("TP_GND", "GND", 34.0),
    ]:
        kb.place_fp(board, nm, "TestPoint.pretty", "TestPoint_Pad_D1.0mm",
                    tref, "TP_1MM", tx, 49.0, pad_nets={"1": tnet})

    kb.add_rect_zone(board, nm, "In1.Cu", "GND", 0.5, 0.5, W - 0.5, H - 0.5, priority=0, clearance_mm=0.20)
    kb.add_rect_zone(board, nm, "In2.Cu", "VBAT_21V6", 8.0, 24.0, 108.0, 48.0, priority=1, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "In2.Cu", "3V3_DIG", 24.0, 2.0, 72.0, 23.0, priority=2, clearance_mm=0.20)
    # High-current local copper pours on B.Cu for battery input, charger switching, motor 3-phase & regen dump
    kb.add_rect_zone(board, nm, "B.Cu", "VBAT_RAW", 92.0, 39.0, 102.0, 47.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "CHG_SW1", 84.0, 27.0, 92.0, 38.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "CHG_SW2", 93.0, 27.0, 102.0, 38.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "BRK_SW", 86.0, 54.0, 115.0, 62.0, priority=2, clearance_mm=0.22)
    # 8A/phase Left & Right Motor Copper Pours (eliminates 0.13-0.22mm fuse-wire phase traces!)
    kb.add_rect_zone(board, nm, "B.Cu", "ML_U", 6.0, 48.0, 11.5, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "ML_V", 12.0, 48.0, 17.0, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "ML_W", 17.5, 48.0, 22.5, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "MR_U", 68.0, 48.0, 73.5, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "MR_V", 74.0, 48.0, 79.0, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "MR_W", 79.5, 48.0, 84.5, 62.0, priority=3, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "VBUS_USBC", 98.0, 10.0, 115.0, 22.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "F.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.20)
    kb.add_rect_zone(board, nm, "B.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.20)
    for z in board.Zones():
        if z.GetLayerName() in ("F.Cu", "B.Cu"):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)

    # Tight perimeter Faraday GND stitching via fence (~4.0 mm pitch, skipping RF keepout & edge connectors)
    for vx in range(8, int(W) - 6, 4):
        if not (6.0 <= vx <= 22.0) and not (27.5 <= vx <= 36.5) and not (69.5 <= vx <= 78.5):
            kb.add_via(board, nm, vx, 1.1, "GND", 0.42, 0.22)
        if not (10.0 <= vx <= 45.5) and not (68.0 <= vx <= 88.0):
            kb.add_via(board, nm, vx, H - 1.1, "GND", 0.42, 0.22)
    for vy in range(8, int(H) - 6, 4):
        kb.add_via(board, nm, 1.1, vy, "GND", 0.42, 0.22)
        if not (8.5 <= vy <= 20.5) and not (23.5 <= vy <= 40.5) and not (44.0 <= vy <= 58.0):
            kb.add_via(board, nm, W - 1.1, vy, "GND", 0.42, 0.22)

    kb.apply_apple_finish_and_hygiene(board)

    net_classes = {
        "Power": {"clearance": 0.14, "track_width": 0.45, "via_diameter": 0.50, "via_drill": 0.25},
        "Phase": {"clearance": 0.14, "track_width": 0.35, "via_diameter": 0.50, "via_drill": 0.25},
        "DiffPair": {"clearance": 0.15, "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20},
    }
    net_assign = {
        "VBAT_21V6": "Power", "VBAT_RAW": "Power", "VBAT_SNS": "Power",
        "VBUS_USBC": "Power", "VBUS_RAW": "Power", "VBUS_SW_OUT": "Power", "VBUS_SNS": "Power", "5V": "Power", "5V_RAW": "Power",
        "BRK_SW": "Power",
        "CHG_SW1": "Power", "CHG_SW2": "Power",
        "ML_U": "Phase", "ML_V": "Phase", "ML_W": "Phase",
        "MR_U": "Phase", "MR_V": "Phase", "MR_W": "Phase",
        "USB_DP": "DiffPair", "USB_DM": "DiffPair",
        "CANH": "DiffPair", "CANL": "DiffPair", "CANH_EXT": "DiffPair", "CANL_EXT": "DiffPair",
    }
    return board, net_classes, net_assign


def run_drc(pcb_path: Path, out_json: Path) -> dict:
    subprocess.run([
        kb.KICAD_CLI, "pcb", "drc",
        "--severity-all", "--refill-zones", "--format", "json",
        "--output", str(out_json), str(pcb_path),
    ], check=False)
    rep = json.loads(out_json.read_text(encoding="utf-8"))
    errs = [v for v in rep.get("violations", []) if v.get("severity") == "error"]
    warns = [v for v in rep.get("violations", []) if v.get("severity") == "warning"]
    unc = rep.get("unconnected_items", [])
    return {
        "errors": len(errs),
        "warnings": len(warns),
        "unconnected": len(unc),
        "sample_errors": [(v.get("type"), v.get("description")) for v in errs[:12]],
        "sample_unconnected": [u.get("description") for u in unc[:8]],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preroute-only", action="store_true")
    args = ap.parse_args()

    board, ncls, nassign = build_board_object()
    unrouted_stem = f"{STEM}_unrouted"
    unrouted_pcb = _write_pro_and_save(board, OUT_DIR, unrouted_stem, ncls, nassign)
    pre = run_drc(unrouted_pcb, OUT_DIR / "preroute_drc.json")
    print(f"PRE-ROUTE DRC ({len(list(board.GetFootprints()))} FPs): errors={pre['errors']}, warnings={pre['warnings']}, unconnected={pre['unconnected']}")
    for t, d in pre["sample_errors"]:
        print(f"  ERR [{t}]: {d}")
    if args.preroute_only:
        return 0 if pre["errors"] == 0 else 1

    # Route using Kelvin v0.2.6 native Rust autorouter (clear pre-fill so Kelvin writes cleanly!)
    for z in board.Zones():
        if z.GetLayerName() in ("F.Cu", "B.Cu"):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    routed_pcb = _write_pro_and_save(board, OUT_DIR, STEM, ncls, nassign)
    res = subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(routed_pcb)], capture_output=True, text=True, check=False)
    print("KELVIN AUTOROUTE RC:", res.returncode)
    if res.stdout:
        print(res.stdout[-600:])
    if res.stderr:
        print(res.stderr[-400:])
    r_opt = subprocess.run([KELVIN, "pcb", "optimize-tracks", "--effort", "full", "--force", str(routed_pcb)], capture_output=True, text=True, check=False)
    print("KELVIN OPTIMIZE-TRACKS RC:", r_opt.returncode)
    subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(routed_pcb)], capture_output=True, text=True, check=False)

    stitch_nets = ["ML_U", "ML_V", "ML_W", "MR_U", "MR_V", "MR_W", "VBAT_RAW", "VBAT_21V6", "VBUS_USBC", "BRK_SW", "CHG_SW1", "CHG_SW2"]
    drc_json = OUT_DIR / f"{STEM}_drc.json"
    post = pvs.stitch_power_vias_safe(routed_pcb, stitch_nets, 4, 2.0, 1.0, drc_json)
    rb = pcbnew.LoadBoard(str(routed_pcb))
    print(f"POST-ROUTE DRC: errors={post['errors']}, warnings={post['warnings']}, unconnected={post['unconnected']}, dangling={post['via_dangling']}")
    for t, d in post["sample_errors"]:
        print(f"  ERR [{t}]: {d}")
    for u in post["sample_unconnected"]:
        print(f"  UNC: {u}")

    # Export Gerbers / Drill / POS
    fab_dir = OUT_DIR / "fab_gerbers"
    fab_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "gerbers", "--output", str(fab_dir), str(routed_pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "drill", "--output", str(fab_dir), str(routed_pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "pos", "--output", str(fab_dir / f"{STEM}_pos.csv"), "--format", "csv", str(routed_pcb)], check=False)

    # Save summary & BOM CSV
    n_tracks = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_vias = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_VIA")
    dist_l = math.hypot(53.5 - 24.5, 5.8 - 52.2)
    dist_r = math.hypot(53.5 - 82.0, 5.8 - 52.2)
    summary = {
        "board": str(routed_pcb),
        "width_mm": W,
        "height_mm": H,
        "copper_layers": 4,
        "footprints": len(list(rb.GetFootprints())),
        "nets": rb.GetNetCount(),
        "tracks": n_tracks,
        "vias": n_vias,
        "zones": len(list(rb.Zones())),
        "drc": post,
        "mag_motor_dist_mm": round(min(dist_l, dist_r), 2),
        "charger_ic": "TI BQ25756RRVR (1-14S / 6S 4-switch buck-boost USB-C PD)",
        "imu_9axis": "TDK ICM-42688-P (LGA-14) + Bosch BMM350 (WLCSP-9) + TPS7A2018 1.8V LDO",
    }
    (OUT_DIR / f"{STEM}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    kb.write_production_bom(rb, OUT_DIR / "gaitlite_4l_bom.csv")
    print(json.dumps(summary, indent=2))
    return 0 if (post["errors"] == 0 and post["unconnected"] == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
