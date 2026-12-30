#!/usr/bin/env python3
"""Assembly-Line Male/Female Connector Pair BOM Generator (Pure Python 3 stdlib ONLY).

Parses real KiCad 10 `.kicad_pcb` files to extract every `J_*` connector reference,
multiplies counts by per-robot board quantity (`JointRing x12`, `FootGRF x2`, etc.),
and outputs a complete assembly-floor pairing BOM covering:
  - Board-side connector (Male / Receptacle / Header, MPN & LCSC)
  - Cable-side mating plug / housing (Female / Plug, exact MPN)
  - Crimp contact / ferrule / pre-crimped lead option (+15% spare factor)
  - Wire gauge (AWG), voltage/current rating, mated length, bend clearance
  - Pinout map & factory programming/calibration jig cables (ST-Link, TC2030, EV2400)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcb_passive_protection_auditor as aud  # noqa: E402


# Exact verified connector family mating specs (Board-side -> Cable-side + mechanical envelope)
_MATING_SPECS: Dict[str, Dict[str, Any]] = {
    "JST_GH_2P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM02B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189622",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-02V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH28K305 (28 AWG, 305 mm)",
        "pins_per_conn": 2,
        "wire_awg": "26-28 AWG",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_GH_4P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM04B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189624",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-04V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH26K305 / AGHGH28K305 (305 mm)",
        "pins_per_conn": 4,
        "wire_awg": "26-28 AWG shielded twisted pair",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_GH_5P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM05B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189625",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-05V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH28K305 (28 AWG, 305 mm)",
        "pins_per_conn": 5,
        "wire_awg": "28 AWG shielded 5-core",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_GH_6P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM06B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189626",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-06V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH26K305 / AGHGH28K305 (305 mm)",
        "pins_per_conn": 6,
        "wire_awg": "26-28 AWG shielded 6-core",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_GH_7P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM07B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189627",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-07V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH26K305 (26 AWG, 305 mm)",
        "pins_per_conn": 7,
        "wire_awg": "26 AWG 7-core silicone",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_GH_8P": {
        "family": "JST-GH 1.25mm",
        "board_gender": "Male Header (Right-Angle SMD)",
        "board_mpn": "JST SM08B-GHS-TB(LF)(SN)",
        "board_lcsc": "C189628",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST GHR-08V-S",
        "crimp_or_ferrule": "JST SSHL-002T-P0.2 (26-30 AWG)",
        "precrimp_lead": "JST AGHGH26K305 / AGHGH28K305 (305 mm)",
        "pins_per_conn": 8,
        "wire_awg": "26-28 AWG 8-core harness",
        "rating": "50 V AC/DC · 1.0 A",
        "mated_length_mm": 7.8,
        "bend_clearance_mm": 12.0,
        "cad_step": "CONN_01_JST_GH_2P_4P_5P_6P_8P_mated.step",
    },
    "JST_XH_2P": {
        "family": "JST-XH 2.50mm",
        "board_gender": "Male Shrouded Header (THT)",
        "board_mpn": "JST S2B-XH-A(LF)(SN)",
        "board_lcsc": "C158012",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST XHP-2",
        "crimp_or_ferrule": "JST SXH-001T-P0.6 (22-28 AWG)",
        "precrimp_lead": "JST ASXHSXH22K305 (22 AWG, 305 mm)",
        "pins_per_conn": 2,
        "wire_awg": "22 AWG silicone",
        "rating": "250 V AC/DC · 3.0 A",
        "mated_length_mm": 12.5,
        "bend_clearance_mm": 16.0,
        "cad_step": "CONN_02_JST_XH_2P_8P_mated.step",
    },
    "JST_XH_8P": {
        "family": "JST-XH 2.50mm",
        "board_gender": "Male Shrouded Header (THT)",
        "board_mpn": "JST S8B-XH-A(LF)(SN)",
        "board_lcsc": "C158017",
        "cable_gender": "Female Housing (Crimp Plug)",
        "cable_mpn": "JST XHP-8",
        "crimp_or_ferrule": "JST SXH-001T-P0.6 (22-28 AWG)",
        "precrimp_lead": "JST ASXHSXH22K305 (22 AWG, 305 mm)",
        "pins_per_conn": 8,
        "wire_awg": "22-24 AWG 8-core silicone",
        "rating": "250 V AC/DC · 3.0 A",
        "mated_length_mm": 12.5,
        "bend_clearance_mm": 16.0,
        "cad_step": "CONN_02_JST_XH_2P_8P_mated.step",
    },
    "PHOENIX_MKDS_15_2P": {
        "family": "Phoenix MKDS 1.5 / 5.08mm",
        "board_gender": "Screw Terminal Block (Female Cage)",
        "board_mpn": "Phoenix 1715022 (MKDS 1.5/2-5.08)",
        "board_lcsc": "C237944",
        "cable_gender": "Bare Wire + Bootlace Ferrule (Male Pin)",
        "cable_mpn": "Phoenix AI 1,5-8 BK (ferrule x2)",
        "crimp_or_ferrule": "AI 1,5-8 BK (0.5-0.6 Nm torque)",
        "precrimp_lead": "Custom stripped silicone lead + ferrule",
        "pins_per_conn": 2,
        "wire_awg": "14-16 AWG silicone (200C)",
        "rating": "320 V · 17.5 A",
        "mated_length_mm": 14.5,
        "bend_clearance_mm": 22.0,
        "cad_step": "CONN_03_Phoenix_MKDS_2P_3P_mated.step",
    },
    "PHOENIX_MKDS_15_3P": {
        "family": "Phoenix MKDS 1.5 / 5.08mm",
        "board_gender": "Screw Terminal Block (Female Cage)",
        "board_mpn": "Phoenix 1715035 (MKDS 1.5/3-5.08)",
        "board_lcsc": "C237945",
        "cable_gender": "Bare Wire + Bootlace Ferrule (Male Pin)",
        "cable_mpn": "Phoenix AI 1,5-8 BK (ferrule x3)",
        "crimp_or_ferrule": "AI 1,5-8 BK (0.5-0.6 Nm torque)",
        "precrimp_lead": "Custom stripped silicone lead + ferrule",
        "pins_per_conn": 3,
        "wire_awg": "14-16 AWG silicone (200C)",
        "rating": "320 V · 17.5 A",
        "mated_length_mm": 14.5,
        "bend_clearance_mm": 22.0,
        "cad_step": "CONN_03_Phoenix_MKDS_2P_3P_mated.step",
    },
    "PHOENIX_MKDS_3_2P": {
        "family": "Phoenix MKDS 3 / 5.08mm",
        "board_gender": "Screw Terminal Block (Female Cage)",
        "board_mpn": "Phoenix 1711026 (MKDS 3/2-5.08)",
        "board_lcsc": "C395909",
        "cable_gender": "Bare Wire + Bootlace Ferrule (Male Pin)",
        "cable_mpn": "Phoenix AI 2,5-8 BU (ferrule x2)",
        "crimp_or_ferrule": "AI 2,5-8 BU (0.5-0.6 Nm torque)",
        "precrimp_lead": "Custom stripped silicone lead + ferrule",
        "pins_per_conn": 2,
        "wire_awg": "12-14 AWG silicone",
        "rating": "400 V · 24.0 A (45 A busbar upgrade)",
        "mated_length_mm": 16.0,
        "bend_clearance_mm": 26.0,
        "cad_step": "CONN_03_Phoenix_MKDS_2P_3P_mated.step",
    },
    "PHOENIX_MKDS_3_3P": {
        "family": "Phoenix MKDS 3 / 5.08mm",
        "board_gender": "Screw Terminal Block (Female Cage)",
        "board_mpn": "Phoenix 1711039 (MKDS 3/3-5.08)",
        "board_lcsc": "C395910",
        "cable_gender": "Bare Wire + Bootlace Ferrule (Male Pin)",
        "cable_mpn": "Phoenix AI 2,5-8 BU (ferrule x3)",
        "crimp_or_ferrule": "AI 2,5-8 BU (0.5-0.6 Nm torque)",
        "precrimp_lead": "Custom stripped silicone lead + ferrule",
        "pins_per_conn": 3,
        "wire_awg": "12-14 AWG 3-phase silicone",
        "rating": "400 V · 24.0 A (45 A busbar upgrade)",
        "mated_length_mm": 16.0,
        "bend_clearance_mm": 26.0,
        "cad_step": "CONN_03_Phoenix_MKDS_2P_3P_mated.step",
    },
    "AMASS_XT90": {
        "family": "AMASS XT90S Anti-Spark (Gold Bullet)",
        "board_gender": "Male Shrouded Plug (Horizontal THT)",
        "board_mpn": "AMASS XT90PW-M",
        "board_lcsc": "C5142848",
        "cable_gender": "Female Anti-Spark Socket",
        "cable_mpn": "AMASS XT90S-F",
        "crimp_or_ferrule": "Solder cup + 6.0 mm adhesive heat-shrink",
        "precrimp_lead": "Pre-soldered 8-10 AWG silicone XT90S-F pigtail",
        "pins_per_conn": 0,
        "wire_awg": "8-10 AWG silicone (200C)",
        "rating": "500 V DC · 90 A cont / 120 A peak",
        "mated_length_mm": 38.0,
        "bend_clearance_mm": 42.0,
        "cad_step": "N/A (Heavy-Class XT90S)",
    },
    "BOLT_LUG_M6": {
        "family": "Heavy M6 Bolt-Down Busbar Ring Lug",
        "board_gender": "Plated M6 Pad (Top+Bottom 3 oz)",
        "board_mpn": "M6x12 Flange Bolt + DIN 127 + Locknut",
        "board_lcsc": "STD-M6-LUG",
        "cable_gender": "Crimp Ring Lug (M6, 8 AWG)",
        "cable_mpn": "TE/Panduit LCD8-14A / R8-6 (M6 Ring)",
        "crimp_or_ferrule": "Hydraulic hex crimp + heat-shrink (5.5 Nm)",
        "precrimp_lead": "8 AWG UL 3135 silicone + M6 copper lug",
        "pins_per_conn": 0,
        "wire_awg": "6-8 AWG silicone (200C)",
        "rating": "600 V · 120 A cont",
        "mated_length_mm": 18.0,
        "bend_clearance_mm": 28.0,
        "cad_step": "N/A (M6 Busbar Lug)",
    },
    "BOLT_LUG_M5": {
        "family": "Heavy M5 Bolt-Down Phase/Power Ring Lug",
        "board_gender": "Plated M5 Pad (Top+Bottom 3 oz)",
        "board_mpn": "M5x10 Flange Bolt + Nord-Lock NL5",
        "board_lcsc": "STD-M5-LUG",
        "cable_gender": "Crimp Ring Lug (M5, 10 AWG)",
        "cable_mpn": "JST/Panduit R5.5-5 / LCD10-10A (M5 Ring)",
        "crimp_or_ferrule": "Ratchet hex crimp + heat-shrink (3.2 Nm)",
        "precrimp_lead": "10 AWG UL 3135 silicone + M5 copper lug",
        "pins_per_conn": 0,
        "wire_awg": "10 AWG silicone (200C)",
        "rating": "600 V · 80 A cont",
        "mated_length_mm": 15.0,
        "bend_clearance_mm": 24.0,
        "cad_step": "N/A (M5 Phase Lug)",
    },
    "AMASS_XT60": {
        "family": "AMASS XT60 (Gold Bullet)",
        "board_gender": "Male Shrouded Plug (Vertical THT)",
        "board_mpn": "AMASS XT60-M",
        "board_lcsc": "C496226",
        "cable_gender": "Female Socket w/ Housing",
        "cable_mpn": "AMASS XT60H-F",
        "crimp_or_ferrule": "Solder cup + 4.5 mm heat-shrink",
        "precrimp_lead": "Pre-soldered 12 AWG silicone XT60H-F pigtail",
        "pins_per_conn": 0,
        "wire_awg": "10-12 AWG silicone (red/black)",
        "rating": "500 V DC · 30 A cont / 60 A peak",
        "mated_length_mm": 29.5,
        "bend_clearance_mm": 32.0,
        "cad_step": "CONN_04_AMASS_XT60_M_XT60H_F_mated.step",
    },
    "AMASS_XT30": {
        "family": "AMASS XT30 (Gold Bullet)",
        "board_gender": "Male Shrouded Plug (Horizontal THT)",
        "board_mpn": "AMASS XT30PW-M",
        "board_lcsc": "C496223",
        "cable_gender": "Female Socket w/ Housing",
        "cable_mpn": "AMASS XT30U-F",
        "crimp_or_ferrule": "Solder cup + 3.2 mm heat-shrink",
        "precrimp_lead": "Pre-soldered 14-16 AWG silicone XT30U-F pigtail",
        "pins_per_conn": 0,
        "wire_awg": "14-16 AWG silicone (red/black)",
        "rating": "500 V DC · 15 A cont / 30 A peak",
        "mated_length_mm": 24.0,
        "bend_clearance_mm": 24.0,
        "cad_step": "CONN_05_AMASS_XT30PW_M_XT30_F_mated.step",
    },
    "USB_C": {
        "family": "USB Type-C 16P",
        "board_gender": "Female Receptacle (Mid-Mount/Top-Mount SMD)",
        "board_mpn": "GCT USB4105-GF-A",
        "board_lcsc": "C165948",
        "cable_gender": "Male Plug (Overmolded USB-C)",
        "cable_mpn": "USB-C 2.0/PD 5A Certified Male Plug",
        "crimp_or_ferrule": "Factory overmolded cable",
        "precrimp_lead": "Commercial USB-C PD 100W E-Marker data cable",
        "pins_per_conn": 0,
        "wire_awg": "22/28 AWG USB-C PD",
        "rating": "20 V / 5 A (PD 3.0 65-100W) or 5 V diag",
        "mated_length_mm": 26.5,
        "bend_clearance_mm": 28.0,
        "cad_step": "CONN_06_USBC_USB4105_Plug_mated.step",
    },
    "RJ45_ETH": {
        "family": "RJ45 8P8C MagJack (EtherCAT)",
        "board_gender": "Female Jack (Horizontal THT)",
        "board_mpn": "Abracon ARJP11A-MA-B-A-EMU2",
        "board_lcsc": "C91145",
        "cable_gender": "Male Plug (Shielded 8P8C)",
        "cable_mpn": "Standard Shielded RJ45 T568B (CAT6A)",
        "crimp_or_ferrule": "Factory terminated STP patch cable",
        "precrimp_lead": "CAT6A S/FTP shielded patch cable (1-10 m)",
        "pins_per_conn": 0,
        "wire_awg": "24-26 AWG S/FTP (100 Ohm)",
        "rating": "100BASE-TX EtherCAT · 1.5 kV isolation",
        "mated_length_mm": 38.0,
        "bend_clearance_mm": 36.0,
        "cad_step": "CONN_07_RJ45_ARJP11A_CAT6A_mated.step",
    },
    "MICROSD": {
        "family": "microSD Push-Push Slot",
        "board_gender": "Female Card Socket (SMD)",
        "board_mpn": "Hirose DM3AT-SF-PEJM5",
        "board_lcsc": "C111196",
        "cable_gender": "Male Card (Removable Flash Media)",
        "cable_mpn": "Industrial 32-64 GB SLC/pSLC microSDHC/XC",
        "crimp_or_ferrule": "Direct push-push insertion (behind IP54 flap)",
        "precrimp_lead": "Industrial temp (-40..+85C) pSLC microSD",
        "pins_per_conn": 0,
        "wire_awg": "N/A (media slot)",
        "rating": "3.3 V SDIO/SPI · >=10k insertions",
        "mated_length_mm": 15.0,
        "bend_clearance_mm": 14.0,
        "cad_step": "N/A (media card slot)",
    },
    "UFL_RF": {
        "family": "Hirose U.FL Coax",
        "board_gender": "Male Receptacle (SMD)",
        "board_mpn": "Hirose U.FL-R-SMT-1(10)",
        "board_lcsc": "C88374",
        "cable_gender": "Female Snap-On Coax Plug",
        "cable_mpn": "Hirose U.FL-LP-068 (to RP-SMA pigtail)",
        "crimp_or_ferrule": "Factory crimped 1.13 mm coax jumper",
        "precrimp_lead": "U.FL(F) to RP-SMA(F) 150 mm 50 Ohm pigtail",
        "pins_per_conn": 0,
        "wire_awg": "1.13 mm / RG178 50 Ohm coax",
        "rating": "2.4 GHz BLE · 50 Ohm",
        "mated_length_mm": 6.5,
        "bend_clearance_mm": 12.0,
        "cad_step": "N/A (coax snap)",
    },
    "ARM_SWD_10P": {
        "family": "ARM Cortex-M SWD 2x5 1.27mm",
        "board_gender": "Male Shrouded Header (Keyed SMD)",
        "board_mpn": "Samtec FTSH-105-01-F-DV-K",
        "board_lcsc": "C2897103",
        "cable_gender": "Female 10P 1.27mm IDC Socket",
        "cable_mpn": "Samtec FFSD-05-D-06.00-01-N",
        "crimp_or_ferrule": "IDC ribbon (factory jig; pin-1 red stripe)",
        "precrimp_lead": "ST-LINK/V3SET 10P 1.27mm ribbon (150 mm)",
        "pins_per_conn": 0,
        "wire_awg": "28 AWG 10-way flat ribbon",
        "rating": "3.3 V SWD/SWO · 1.0 A (factory jig)",
        "mated_length_mm": 11.8,
        "bend_clearance_mm": 18.0,
        "cad_step": "CONN_08_SWD_FTSH105_Shrouded_IDC10P_mated.step",
    },
    "TC2030_6P": {
        "family": "Tag-Connect TC2030-IDC-NL (nRF52840)",
        "board_gender": "PCB Gold Pad Array (No-Legs DNP)",
        "board_mpn": "Tag-Connect TC2030-IDC-NL (PCB Pad)",
        "board_lcsc": "DNP-PCB-PAD",
        "cable_gender": "Male 6-Pin Spring Pogo Plug",
        "cable_mpn": "Tag-Connect TC2030-CTX-NL (+ TC2030-CLIP)",
        "crimp_or_ferrule": "Solderless pogo jig (0 board BOM cost)",
        "precrimp_lead": "TC2030-CTX-NL to 10P ARM J-Link/ST-LINK",
        "pins_per_conn": 0,
        "wire_awg": "Dedicated spring-pin ribbon",
        "rating": "3.3 V nRF52840 SWD (factory jig)",
        "mated_length_mm": 12.0,
        "bend_clearance_mm": 22.0,
        "cad_step": "CONN_09_SWD_TC2030_IDC_NL_Pogo_mated.step",
    },
    "BOOT0_2P": {
        "family": "2.54mm 1x2 Boot Jumper",
        "board_gender": "Male Pin Header (Vertical THT)",
        "board_mpn": "Wurth 61300211121 (1x02 2.54mm)",
        "board_lcsc": "C124375",
        "cable_gender": "Female 2-Pin Shunt Cap",
        "cable_mpn": "Wurth 60900213421 (2.54mm jumper shunt)",
        "crimp_or_ferrule": "Remove during normal boot; install for DFU",
        "precrimp_lead": "Standard 2.54mm black shunt cap",
        "pins_per_conn": 0,
        "wire_awg": "N/A (jumper shunt)",
        "rating": "3.3 V · 3.0 A",
        "mated_length_mm": 11.5,
        "bend_clearance_mm": 12.0,
        "cad_step": "N/A (jumper)",
    },
}


def classify_connector(ref: str, value: str, footprint: str) -> str:
    fu = footprint.upper()
    vu = value.upper()
    if "SM02B-GHS" in fu:
        return "JST_GH_2P"
    if "SM04B-GHS" in fu:
        return "JST_GH_4P"
    if "SM05B-GHS" in fu:
        return "JST_GH_5P"
    if "SM06B-GHS" in fu:
        return "JST_GH_6P"
    if "SM07B-GHS" in fu:
        return "JST_GH_7P"
    if "SM08B-GHS" in fu:
        return "JST_GH_8P"
    if "S2B-XH" in fu:
        return "JST_XH_2P"
    if "S8B-XH" in fu:
        return "JST_XH_8P"
    if "MKDS-1,5-2" in fu:
        return "PHOENIX_MKDS_15_2P"
    if "MKDS-1,5-3" in fu:
        return "PHOENIX_MKDS_15_3P"
    if "MKDS-3-2" in fu:
        return "PHOENIX_MKDS_3_2P"
    if "MKDS-3-3" in fu:
        return "PHOENIX_MKDS_3_3P"
    if "XT90" in fu or "XT90" in vu:
        return "AMASS_XT90"
    if "MOUNTINGHOLE_6.4MM_M6" in fu or ("M6" in vu and "LUG" in ref.upper()):
        return "BOLT_LUG_M6"
    if "MOUNTINGHOLE_5.3MM_M5" in fu or ("M5" in vu and "LUG" in ref.upper()):
        return "BOLT_LUG_M5"
    if "XT60" in fu or "XT60" in vu:
        return "AMASS_XT60"
    if "XT30" in fu or "XT30" in vu:
        return "AMASS_XT30"
    if "USB_C" in fu or "USB4105" in fu:
        return "USB_C"
    if "RJ45" in fu or "ARJP11A" in fu:
        return "RJ45_ETH"
    if "MICROSD" in fu or "DM3AT" in fu:
        return "MICROSD"
    if "U.FL" in fu:
        return "UFL_RF"
    if "PINHEADER_2X05_P1.27" in fu or "SWD" in ref.upper() and "RF" not in ref.upper():
        return "ARM_SWD_10P"
    if "TC2030" in fu:
        return "TC2030_6P"
    if "PINHEADER_1X02_P2.54" in fu or "BOOT0" in ref.upper():
        return "BOOT0_2P"
    return "UNKNOWN"


_ROBOT_CONFIGS: Dict[str, Dict[str, Any]] = {
    "exo_12dof": {
        "label": "12-DOF Clinical Exoskeleton (100 kg SCI Rehab)",
        "boards": [
            ("gait_exo_pelvic_hub_8l", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb", 1),
            ("gait_exo_bms_charger_4l", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb", 1),
            ("gait_exo_joint_ring_6l", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb", 12),
            ("gait_exo_foot_grf_4l", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb", 2),
            ("gait_exo_crutch_ui_2l", "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb", 1),
        ],
        "jigs": [
            ("JIG_STM32_SWD", "Factory STM32 SWD Programmer", "ST-LINK/V3SET + Samtec FFSD-05-D-06.00-01-N (10P 1.27mm IDC Female)", 1, "Programs H743, G474, G431, G031 via J_SWD_MCU/J_SWD_BMS"),
            ("JIG_NRF52_POGO", "Factory nRF52840 Pogo Programmer", "Tag-Connect TC2030-CTX-NL + TC2030-CLIP (6P Male Pogo)", 1, "Programs MDBT50Q-1MV2 (Pin 40 nRESET) via J_SWD_RF"),
            ("JIG_USBC_DIAG", "Diagnostic USB-C Data Cable", "USB-C Male to USB-A/C Data Cable (5V/3A)", 1, "Connects to J_USBC telemetry console"),
            ("JIG_ETH_CAT6A", "EtherCAT Host Patch Cable", "CAT6A S/FTP Shielded RJ45 Male-Male (2 m)", 1, "Connects to J_ETH1 100BASE-TX EtherCAT"),
        ],
    },
    "titanstride_h48": {
        "label": "TitanStride-H48 Rev 2.0 Heavy-Duty 48 V Exoskeleton (150 kg load, 280/280/170 Nm)",
        "boards": [
            ("titanstride_h48_hub_8l", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb", 1),
            ("titanstride_h48_bms_4l", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb", 1),
            ("titanstride_h48_joint_6l", "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb", 6),
        ],
        "jigs": [
            ("JIG_STM32_SWD", "Factory STM32 SWD Programmer", "ST-LINK/V3SET + Samtec FFSD-05-D-06.00-01-N (10P 1.27mm IDC Female)", 1, "Programs H743, G474, G431 via J_SWD_MCU/J_SWD_BMS"),
            ("JIG_NRF52_POGO", "Factory nRF52840 Pogo Programmer", "Tag-Connect TC2030-CTX-NL + TC2030-CLIP (6P Male Pogo)", 1, "Programs MDBT50Q-1MV2 via J_SWD_RF"),
            ("JIG_MIDI_TORQUE", "MIDI 80A & M5/M6 Lug Torque Driver", "Calibrated 3.2 Nm (M5) / 5.5 Nm (M6) torque wrench", 1, "Torques F_PACK 80A MIDI & J_LUG_* ring lugs"),
        ],
    },
    "gaitlite_w1": {
        "label": "GaitLite-W1 Daily Wearable Hip Exoskeleton",
        "boards": [
            ("gaitlite_4l_mainboard", "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb", 1),
            ("gaitlite_bms_6s_4l", "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb", 1),
        ],
        "jigs": [
            ("JIG_STM32_SWD", "Factory STM32 SWD Programmer", "ST-LINK/V3SET + Samtec FFSD-05-D-06.00-01-N (10P 1.27mm IDC Female)", 1, "Programs STM32G474RET6 via J_SWD_MCU"),
            ("JIG_NRF52_POGO", "Factory nRF52840 Pogo Programmer", "Tag-Connect TC2030-CTX-NL + TC2030-CLIP (6P Male Pogo)", 1, "Programs MDBT50Q-1MV2 (Pin 40 nRESET) via J_SWD_RF"),
            ("JIG_TI_EV2400", "Smart BMS I2C Calibration Jig", "TI EV2400 + Custom JST GHR-04V-S (Female) adapter cable", 1, "Configures BQ76942 + BQ34Z100 via J_BMS_HOST"),
            ("JIG_USBC_PD100", "USB-C PD 65W/100W Charge/Data Cable", "USB-C Male-Male E-Marker 5A PD Cable (1.5 m)", 1, "Connects to J_USBC STUSB4500 PD sink"),
        ],
    },
}


def generate_mating_bom(robot: str, out_dir: Path, repo_root: Path) -> Dict[str, Any]:
    cfg = _ROBOT_CONFIGS[robot]
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict[str, Any]] = []
    family_totals: Dict[str, Dict[str, Any]] = {}
    unknown_connectors: List[str] = []

    for board_name, rel_pcb, board_qty in cfg["boards"]:
        pcb_path = repo_root / rel_pcb
        parsed = aud.parse_kicad_pcb(pcb_path)
        pin_map = aud._parse_fp_pin_nets(pcb_path)
        for fp in sorted(parsed["footprints"], key=lambda x: x["ref"]):
            ref = fp["ref"]
            if not ref.startswith("J_"):
                continue
            val = fp["value"]
            fp_name = fp["footprint"]
            key = classify_connector(ref, val, fp_name)
            if key == "UNKNOWN":
                unknown_connectors.append(f"{board_name}:{ref}({fp_name})")
                continue
            spec = _MATING_SPECS[key]
            pns = pin_map.get(ref, {})
            pinout_str = "; ".join(
                f"{pk}:{pv}"
                for pk, pv in sorted(pns.items(), key=lambda x: (int(x[0]) if x[0].isdigit() else 999, x[0]))
            )
            crimp_qty = spec["pins_per_conn"] * board_qty
            crimp_spare = math.ceil(crimp_qty * 1.15) if crimp_qty > 0 else 0
            row = {
                "Board": board_name,
                "Board_Qty_Per_Robot": board_qty,
                "Ref": ref,
                "Value": val,
                "Connector_Family": spec["family"],
                "Board_Side_Gender": spec["board_gender"],
                "Board_Side_MPN": spec["board_mpn"],
                "Board_Side_LCSC": spec["board_lcsc"],
                "Cable_Side_Gender": spec["cable_gender"],
                "Cable_Side_Mating_MPN": spec["cable_mpn"],
                "Crimp_Or_Ferrule": spec["crimp_or_ferrule"],
                "Precrimp_Lead_Option": spec["precrimp_lead"],
                "Pairs_Per_Robot": board_qty,
                "Crimp_Contacts_Base": crimp_qty,
                "Crimp_Contacts_Plus15pct": crimp_spare,
                "Wire_AWG": spec["wire_awg"],
                "Rating": spec["rating"],
                "Mated_Length_mm": spec["mated_length_mm"],
                "Bend_Clearance_mm": spec["bend_clearance_mm"],
                "CAD_STEP_File": spec["cad_step"],
                "Pinout": pinout_str,
            }
            rows.append(row)
            ft = family_totals.setdefault(key, {
                "family": spec["family"],
                "board_mpn": spec["board_mpn"],
                "cable_mpn": spec["cable_mpn"],
                "total_pairs": 0,
                "total_crimp_plus15": 0,
            })
            ft["total_pairs"] += board_qty
            ft["total_crimp_plus15"] += crimp_spare

    prefix = (
        "EXO12DOF" if robot == "exo_12dof"
        else "TITANSTRIDE_H48" if robot == "titanstride_h48"
        else "GAITLITE_W1"
    )
    csv_path = out_dir / f"{prefix}_CONNECTOR_MATING_PAIR_BOM.csv"
    fieldnames = list(rows[0].keys()) if rows else []
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)
        for jref, jrole, jmpn, jqty, jnote in cfg["jigs"]:
            w.writerow({
                "Board": "FACTORY_JIG",
                "Board_Qty_Per_Robot": 1,
                "Ref": jref,
                "Value": jrole,
                "Connector_Family": "Programming / Test Jig",
                "Board_Side_Gender": "Matches PCB Header",
                "Board_Side_MPN": "See target J_SWD*/J_USBC/J_ETH1",
                "Board_Side_LCSC": "N/A",
                "Cable_Side_Gender": "Female/Pogo Jig Cable",
                "Cable_Side_Mating_MPN": jmpn,
                "Crimp_Or_Ferrule": "Factory assembled jig",
                "Precrimp_Lead_Option": jmpn,
                "Pairs_Per_Robot": jqty,
                "Crimp_Contacts_Base": 0,
                "Crimp_Contacts_Plus15pct": 0,
                "Wire_AWG": "Jig standard",
                "Rating": "Lab/Factory programming",
                "Mated_Length_mm": 0,
                "Bend_Clearance_mm": 0,
                "CAD_STEP_File": "N/A",
                "Pinout": jnote,
            })

    summary = {
        "robot": robot,
        "label": cfg["label"],
        "total_connector_lines": len(rows),
        "total_mated_pairs_per_robot": sum(r["Pairs_Per_Robot"] for r in rows),
        "total_crimp_contacts_plus15pct": sum(r["Crimp_Contacts_Plus15pct"] for r in rows),
        "unknown_connectors": unknown_connectors,
        "family_summary": family_totals,
        "programming_jigs": [j[0] for j in cfg["jigs"]],
        "csv_out": str(csv_path.relative_to(repo_root)) if csv_path.is_relative_to(repo_root) else str(csv_path),
    }
    json_path = out_dir / f"{prefix}_CONNECTOR_MATING_PAIR_BOM.json"
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Generate assembly-line male/female connector pair BOM CSVs")
    ap.add_argument("--robot", choices=sorted(_ROBOT_CONFIGS.keys()))
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)

    if args.demo or not args.robot:
        robot = "exo_12dof"
        out_dir = args.out_dir or (Path(tempfile.gettempdir()) / "connector_mating_bom_demo")
    else:
        robot = args.robot
        out_dir = args.out_dir or (Path(tempfile.gettempdir()) / f"connector_mating_bom_{robot}")

    res = generate_mating_bom(robot, out_dir, args.repo_root.resolve())
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if not res["unknown_connectors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
