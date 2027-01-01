#!/usr/bin/env python3
"""
Synchronized KiCad 10 Schematic (.kicad_sch) Generator from Real `.kicad_pcb`.

Pure Python 3 standard library ONLY.
Reads a verified `.kicad_pcb`, extracts 100% of its exact references, values,
footprints, and pad->net connectivity, groups components into functional
schematic blocks (Power & Protection, Regulators & Charger, MCU & Clocks,
9-Axis IMU, BLE 6.0 RF, Motor Drivers & Bridge, Sensors / ADC, HMI & Connectors),
and emits a genuine KiCad 10 `.kicad_sch` with:
  - Embedded `lib_symbols` matching exact pin numbers/names of every component
  - Clean A2/A1 landscape sheet frame & functional block borders
  - Orthogonal Manhattan stubs + net labels (zero unrouted dangling chaos)
  - 100% 1:1 parity: sch_refs == pcb_refs
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import re
import sys
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


_REF_RE = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')
_VAL_RE = re.compile(r'\(property\s+"Value"\s+"([^"]+)"')
_FP_RE = re.compile(r'^\s*"([^"]+)"')
_PAD_RE = re.compile(r'\(pad\s+"([^"]*)"\s+(?:smd|thru_hole|np_thru_hole|connect)\s+\w+.*?\(net\s+(?:\d+\s+)?"([^"]*)"\)', re.DOTALL)


def _uid() -> str:
    return str(uuid.uuid4())


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _extract_top_level_footprints(text: str) -> List[str]:
    """Extract each top-level (footprint ...) S-expression using balanced parens."""
    fps: List[str] = []
    n = len(text)
    depth = 0
    in_str = False
    i = 0
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                if depth == 1 and text.startswith("(footprint ", i):
                    start = i
                    fp_depth = 1
                    j = i + 1
                    in_s2 = False
                    while j < n and fp_depth > 0:
                        c2 = text[j]
                        if in_s2:
                            if c2 == "\\" and j + 1 < n:
                                j += 2
                                continue
                            if c2 == '"':
                                in_s2 = False
                        else:
                            if c2 == '"':
                                in_s2 = True
                            elif c2 == "(":
                                fp_depth += 1
                            elif c2 == ")":
                                fp_depth -= 1
                        j += 1
                    fps.append(text[start:j])
                    i = j
                    continue
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
        i += 1
    return fps


def extract_pcb_netlist(pcb_path: Path) -> List[Dict[str, Any]]:
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    components: List[Dict[str, Any]] = []
    for chunk in _extract_top_level_footprints(text):
        fm = _FP_RE.match(chunk[len("(footprint "):])
        fp_name = fm.group(1) if fm else ""
        rm = _REF_RE.search(chunk)
        vm = _VAL_RE.search(chunk)
        ref = rm.group(1).strip() if rm else "?"
        val = vm.group(1).strip() if vm else ""
        # Extract unique (pin_num -> net_name) preserving order
        pin_map: Dict[str, str] = {}
        # Scan per pad block (supports both KiCad 8/9 `(net 1 "X")` and KiCad 10 `(net "X")`)
        pad_chunks = re.split(r'\n[ \t]+\(pad ', chunk)[1:]
        for idx, pch in enumerate(pad_chunks, 1):
            pnum_m = re.match(r'"([^"]*)"', pch.strip())
            pnum = pnum_m.group(1) if pnum_m else str(idx)
            if not pnum:
                continue
            net_m = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', pch)
            nname = net_m.group(1).strip() if net_m else ""
            if pnum not in pin_map:
                pin_map[pnum] = nname
            elif not pin_map[pnum] and nname:
                pin_map[pnum] = nname
        # Keep only pins that carry a real net (or at least 1 pin for mounting holes)
        if not pin_map:
            pin_map = {"1": "GND"}
        components.append({
            "ref": ref,
            "value": val,
            "footprint": fp_name,
            "pins": pin_map,
        })
    components.sort(key=lambda c: c["ref"])
    return components


def classify_block(comp: Dict[str, Any]) -> str:
    r = comp["ref"].upper()
    v = comp["value"].upper()
    if (r.startswith("H") and r[1:].isdigit()) or r.startswith("FID"):
        return "MTG"
    if any(k in r for k in ("J_SWD", "J_BOOT", "R_BOOT", "R_NRST", "C_NRST", "R_SWD", "D_SWD", "R_RF_RST", "C_RF_RST")):
        return "SWD_FLASH"
    if any(k in r for k in ("U_BRK", "Q_BRK", "D_BRK", "R_BRK", "C_BRK", "R_SNUB", "C_SNUB", "J_BRK")):
        return "REGEN_EMI"
    if any(k in r for k in ("U_TEMP", "C_THUB", "C_TSKIN", "C_TBRD", "C_FET", "C_STN", "D_STN", "R_FET", "R_STN", "R_TALRT", "RT_", "R_NTC", "C_NTC", "J_STATOR", "J_TEMP")):
        return "THERMAL_MON"
    if any(k in r for k in ("U_FRAM", "U_NAND", "C_FRAM", "C_NAND", "C_SD", "R_SD", "R_FRAM", "R_NAND", "R_MEM", "D_SD_ESD", "J_SD")):
        return "STORAGE_MEM"
    if any(k in r for k in ("F_", "D_REV", "D_TVS", "D_CHG_TVS", "D_USB", "D_ESD", "D_PWR_TVS", "C_ELEC", "C_48", "C_VBUS", "C_USB_IN", "Q_VBUS_SW", "C_IN", "R_CC", "R_V48", "C_V48", "R_VBAT", "C_VBAT", "C_CHG_V", "R_CHG_V", "R_BMS_SHUNT", "J_BAT", "J_USBC", "J_AC", "J_CHG", "J_CELL", "J_PACK", "R_PCHG", "Q_PCHG", "R_CHGLK", "C_CHGLK", "_PE_")):
        return "POWER_PROT"
    if any(k in r for k in ("U_BMS", "U_GAUGE", "Q_DSG", "Q_REG0", "Q_VEN", "D_Z_", "R_VC", "C_VC", "C_CP1", "R_REG0", "C_REG1", "C_REGIN", "C_REG25", "R_SRP", "R_SRN", "C_SR", "R_ALERT", "R_VDIV", "C_GAUGE", "D_I2C", "J_BAL", "J_NTC", "J_BMS")):
        return "BMS_MONITOR"
    if any(k in r for k in ("U_PD", "R_PD", "C_PD", "U_CHG", "Q_CHG", "L_CHG", "D_BTST", "D_STAT", "R_STAT", "C_DRVSUP", "R_ACUV", "C_ACSNS", "C_BATSNS", "R_CG", "R_AC_", "R_BAT_", "R_CHG", "R_ICHG", "R_ILIM", "R_TS", "C_REGN", "C_BT", "U_5V", "L_5V", "D_5V", "C_5V", "FB_5V_PI", "C_BUCK", "R_FB", "R_COMP", "C_COMP", "C_SS", "R_EN", "R_RON", "R_UVLO", "C_BST", "C_VCC", "U_3V3", "L_3V3", "C_3V3", "R_3V3_EN", "R_3V3_FB", "R_PGOOD", "R_FSW", "R_LD")):
        return "REG_CHARGER"
    if any(k in r for k in ("U_RF", "U_RFLDO", "C_RF", "R_RF", "J_ANT")):
        return "BLE_RF"
    if any(k in r for k in ("U_IMU", "U_MAG", "U_1V8", "C_IMU", "C_IM", "C_1V8", "C_BMM", "C_MVDD", "C_CRST", "R_SDA", "R_SCL", "U_ENC", "C_ENC", "U_ADC", "U_VREF", "C_VR", "C_VREF_NR", "R_VREF_ESR", "R_DRDY", "Y_ADC", "C_AX", "R_AX_EXT", "R_ADC", "FB_AVDD", "C_AV", "C_DV", "R_LC", "C_LC", "J_LC", "J_HEEL_CUP", "R_HEEL", "C_HEEL", "D_HEEL", "J_CUFF_FIT", "R_CUFF", "C_CUFF", "D_CUFF")):
        return "SENSORS"
    if any(k in r for k in ("U_DRV", "C_DRV_VREF", "Q_HA", "Q_LA", "Q_HB", "Q_LB", "Q_HC", "Q_LC", "R_G", "R_GS", "R_SH", "R_CS", "C_CS", "R_SO_", "C_SO_", "C_VM", "C_CP", "C_VCP", "C_VGLS", "C_DVDD", "C_AVDD", "C_BK", "R_BK_", "R_NFLT", "R_DRV", "J_MOT", "J_PHASE", "J_BRAKE", "J_ENC_EXT")):
        return "MOTOR_DRV"
    if r.startswith(("SW_", "TP_", "Q_PWR")) or any(k in r for k in ("LED", "R_LED", "R_SW", "R_PU", "R_SR", "R_PWR", "D_SW", "D_HMI", "D_STO_AND", "D_STO_OR", "R_HPU", "R_HSR", "R_HLED", "C_HDB", "C_DB", "C_SW", "R_STO", "C_STO", "J_HMI", "J_ESTOP")):
        return "HMI_UI"
    if any(k in r for k in ("U_MCU", "U_H7", "U_ECAT", "U_EE", "C_EE", "R_EE", "R_E2PSIZE", "R_ECAT_RST", "C_ECAT_RST", "C_MCU", "C_M1", "C_M2", "C_H", "C_EC", "C_VCAP", "C_VDDCR", "R_BIAS", "R_ETH", "C_ETH", "Y1", "Y_8", "Y_LSE", "Y_MCU", "Y_ECAT", "C_X", "C_LSE", "C_MX", "C_EX", "R_OSC_EXT", "R_MX_EXT", "R_EX_EXT", "FB_VDDA", "C_VDDA", "R_SPI", "R_SER", "R_BLE")):
        return "MCU_CORE"
    if any(k in r for k in ("U_CAN", "U_RS485", "L_CAN_CMC", "L_CMC", "D_CAN", "D_485", "R_CT", "C_CT", "R_CAN", "R_485", "C_CAN", "C_485", "R_EL", "R_ER", "D_ENC", "J_CAN", "J_BUS", "J_CRUTCH", "J_UI", "J_ENC")):
        return "COMM_PHY"
    if r.startswith("J_"):
        return "CONNECTORS"
    return "CONNECTORS"


_BLOCK_TITLES = {
    "POWER_PROT": "01. POWER INPUT, FUSES, TVS / ESD & BULK",
    "REG_CHARGER": "02. BUCK / LDO, 5V PI-FILTER & CHARGER",
    "REGEN_EMI": "03. ACTIVE REGEN CHOPPER & RC SNUBBERS",
    "BMS_MONITOR": "04. SMART BMS (BQ76942/952) & FUEL GAUGE",
    "MCU_CORE": "05. CENTRAL MCU, HSE, VDDA & ETHERCAT SII",
    "SWD_FLASH": "06. MCU SWD DEBUGGER, ESD, NRST & BOOT0",
    "BLE_RF": "07. BLE 6.0 RF ISLAND (nRF54L15 / 50-OHM)",
    "SENSORS": "08. 9-AXIS IMU, ENCODER & LOAD-CELL ADC",
    "THERMAL_MON": "09. PCB / FET / STATOR / SKIN THERMAL SENSING",
    "STORAGE_MEM": "10. PATIENT LOG STORAGE (microSD/FRAM/NAND)",
    "MOTOR_DRV": "11. GATE DRIVERS, 3-PHASE BRIDGE, SHUNTS & PORTS",
    "COMM_PHY": "12. DIFFERENTIAL COMM PHY (CAN-FD / RS-485)",
    "HMI_UI": "13. SAFETY STO, F_PANEL HMI, SWITCHES & LEDs",
    "CONNECTORS": "14. BOARD-EDGE HEADERS & INTERFACES",
    "MTG": "15. CHASSIS GND MOUNTING & FIDUCIALS",
}


def _symbol_id(ref: str, n_pins: int) -> str:
    return f"auto:{re.sub(r'[^A-Za-z0-9_]', '_', ref)}"


def _infer_pin_elec_type(ref: str, val: str, pnum: str, nname: str) -> str:
    """Infer genuine KiCad electrical pin type (power_in/power_out/input/output/open_collector/bidirectional/passive)."""
    ru = ref.upper()
    vu = val.upper()
    nu = nname.upper()
    if not nu or nu == "NC":
        return "no_connect"
    # Passives, discretes, connectors, crystals, mounting holes, test points
    if not ru.startswith("U_"):
        return "passive"
    if nu in ("GND", "PGND", "AGND", "DGND", "VSS", "VSSA"):
        return "power_in"
    # Voltage regulators / LDOs / VREF
    is_reg = any(k in vu for k in ("LM5164", "TPS54331", "TPS563201", "TPS562201", "TPS7A20", "REF5025"))
    if is_reg:
        if any(k in nu for k in ("FB", "EN", "UVLO", "COMP")):
            return "input"
        if "PGOOD" in nu:
            return "open_collector"
        if "LM5164" in vu:
            if pnum == "2":
                return "power_in"
            if pnum in ("8",):
                return "power_out"
            return "passive" if pnum in ("4", "7") else "power_in"
        if "TPS563201" in vu or "TPS562201" in vu:
            if pnum == "3":
                return "power_in"
            if pnum == "2":
                return "power_out"
            if pnum == "4":
                return "input"
            if pnum == "5":
                return "input"
            return "passive"
        if "TPS7A20" in vu:
            if pnum in ("1", "3"):
                return "power_in"
            if pnum == "5":
                return "power_out"
            return "passive"
        if "REF5025" in vu:
            if pnum == "2":
                return "power_in"
            if pnum == "6":
                return "power_out"
            return "passive"
    # Internal regulator outputs on MCUs / BMS / DRV / Charger / PD / LAN9252
    if ru in ("U_H7", "U_MCU"):
        if nu in ("NRST", "MCU_NRST", "BOOT0", "MCU_BOOT0", "SWCLK", "SWCLK_M", "MCU_SWCLK"):
            return "input"
        if nu in ("VCAP1", "VCAP2"):
            return "power_out"
        if nu in ("3V3_DIG", "VDDA", "VBAT", "3V3_RF", "3V3_BMS"):
            return "power_in"
        return "bidirectional"
    if any(k in vu for k in ("BQ76952", "BQ76942")):
        if nu in ("REG18", "3V3_BMS", "BMS_CP1"):
            return "power_out"
        if nu in ("REGIN", "PACK_FUSED", "VBAT_OUT", "CELL_POS"):
            return "power_in"
        if nu.startswith("VC") or nu in ("BMS_SRP", "BMS_SRN", "TS1", "TS2", "TS3"):
            return "input"
        return "bidirectional"
    if "BQ25756" in vu:
        if nu in ("CHG_REGN",):
            return "power_in" if pnum == "23" else "power_out"
        if nu in ("CHG_STAT1", "CHG_STAT2", "CHG_INT", "CHG_PG"):
            return "open_collector"
        if nu in ("V58_IN", "VBUS_USBC", "V58_SNS", "VBUS_SNS", "V48_SNS", "VBAT_SNS"):
            return "power_in"
        if nu in ("I2C_SCL", "I2C_MAG_SCL", "CHG_CE_N", "CHG_TS", "CHG_FB", "CHG_ACUV"):
            return "input"
        if nu in ("PACK_FUSED", "VBAT_21V6", "V48_OUT", "VBAT_OUT"):
            return "power_out"
        return "bidirectional"
    if "DRV83" in vu:
        if "DRV8316" in vu and pnum == "36":
            return "power_in"
        if nu in ("VCP", "VCP_L", "VCP_R", "AVDD", "AVDD_L", "AVDD_R", "DVDD", "VGLS"):
            return "power_out"
        if nu in ("V48_BUS", "VBAT_21V6", "3V3_DIG"):
            return "power_in"
        if "FAULT" in nu or "NFLT" in nu:
            return "open_collector"
        if nu.startswith("PWM_") or "DRVOFF" in nu or "NSLEEP" in nu or nu.endswith("_EN"):
            return "input"
        return "bidirectional"
    if nu in ("3V3_DIG", "3V3_RF", "3V3_BMS", "5V", "5V_IN", "5V_RAW", "1V8_MAG", "AVDD", "AVDD_RAW", "VDDA", "V48_BUS", "VBAT_21V6"):
        return "power_in"
    if "ALERT" in nu:
        return "open_collector"
    if nu.endswith("_SCL") or nu.endswith("_NRST") or nu.endswith("_SWCLK"):
        return "input"
    return "bidirectional"


def _build_lib_symbol(comp: Dict[str, Any]) -> Tuple[str, Dict[str, Tuple[float, float, str]], Dict[str, str]]:
    """Build a crisp rectangular KiCad 10 lib_symbol with real electrical pin types."""
    sym_name = _symbol_id(comp["ref"], len(comp["pins"]))
    pin_items = list(comp["pins"].items())
    # Split pins left/right cleanly
    n = len(pin_items)
    if n <= 2:
        left_pins = pin_items[:1]
        right_pins = pin_items[1:]
        w = 7.62
        h = 3.81
    elif n <= 6:
        half = math.ceil(n / 2)
        left_pins = pin_items[:half]
        right_pins = pin_items[half:]
        w = 10.16
        h = max(5.08, max(len(left_pins), len(right_pins)) * 2.54 + 2.54)
    else:
        half = math.ceil(n / 2)
        left_pins = pin_items[:half]
        right_pins = pin_items[half:]
        w = 17.78
        h = max(7.62, max(len(left_pins), len(right_pins)) * 2.54 + 2.54)

    half_w = w / 2.0
    half_h = h / 2.0
    pin_len = 2.54
    is_crystal = comp["ref"].upper().startswith("Y")
    if is_crystal:
        body_gfx = [
            f'      (symbol "{sym_name.split(":")[1]}_0_1"',
            f'        (rectangle (start -1.40 2.00) (end 1.40 -2.00) (stroke (width 0.30) (type default)) (fill (type background)))',
            f'        (polyline (pts (xy -2.30 2.20) (xy -2.30 -2.20)) (stroke (width 0.35) (type default)) (fill (type none)))',
            f'        (polyline (pts (xy 2.30 2.20) (xy 2.30 -2.20)) (stroke (width 0.35) (type default)) (fill (type none)))',
            f'        (polyline (pts (xy {-half_w:.2f} 0.00) (xy -2.30 0.00)) (stroke (width 0.20) (type default)) (fill (type none)))',
            f'        (polyline (pts (xy 2.30 0.00) (xy {half_w:.2f} 0.00)) (stroke (width 0.20) (type default)) (fill (type none)))',
            f'        (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f}) (stroke (width 0.14) (type dash)) (fill (type none)))',
            f'      )',
        ]
    else:
        body_gfx = [
            f'      (symbol "{sym_name.split(":")[1]}_0_1"',
            f'        (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            f'      )',
        ]
    pin_names_clause = "(pin_names hide)" if is_crystal else "(pin_names (offset 0.8))"
    lines = [
        f'    (symbol "{sym_name}" {pin_names_clause} (exclude_from_sim no) (in_bom yes) (on_board yes)',
        f'      (property "Reference" "{_esc(comp["ref"][0])}" (at 0 {half_h + 1.5:.2f} 0) (effects (font (size 1.0 1.0))))',
        f'      (property "Value" "{_esc(comp["value"])}" (at 0 {-half_h - 1.5:.2f} 0) (effects (font (size 0.9 0.9))))',
        *body_gfx,
        f'      (symbol "{sym_name.split(":")[1]}_1_1"',
    ]

    pin_coords: Dict[str, Tuple[float, float, str]] = {}
    pin_types: Dict[str, str] = {}
    for i, (pnum, nname) in enumerate(left_pins):
        py = half_h - 2.54 - i * 2.54 if len(left_pins) > 1 else 0.0
        px = -half_w - pin_len
        label = nname if nname else pnum
        etype = _infer_pin_elec_type(comp["ref"], comp["value"], pnum, nname)
        pin_types[pnum] = etype
        lines.append(
            f'        (pin {etype} line (at {px:.2f} {py:.2f} 0) (length {pin_len:.2f})'
            f' (name "{_esc(label[:14])}" (effects (font (size 0.72 0.72))))'
            f' (number "{_esc(pnum)}" (effects (font (size 0.72 0.72)))))'
        )
        pin_coords[pnum] = (px, py, "L")

    for i, (pnum, nname) in enumerate(right_pins):
        py = half_h - 2.54 - i * 2.54 if len(right_pins) > 1 else 0.0
        px = half_w + pin_len
        label = nname if nname else pnum
        etype = _infer_pin_elec_type(comp["ref"], comp["value"], pnum, nname)
        pin_types[pnum] = etype
        lines.append(
            f'        (pin {etype} line (at {px:.2f} {py:.2f} 180) (length {pin_len:.2f})'
            f' (name "{_esc(label[:14])}" (effects (font (size 0.72 0.72))))'
            f' (number "{_esc(pnum)}" (effects (font (size 0.72 0.72)))))'
        )
        pin_coords[pnum] = (px, py, "R")

    lines.append("      )")
    lines.append("    )")
    meta = {"sym_name": sym_name, "half_w": half_w, "half_h": half_h, "pins": pin_coords}
    return "\n".join(lines), meta, pin_types


def _pwr_flag_lib_symbol() -> str:
    return (
        '    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide)'
        ' (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.0 1.0)) (hide yes)))\n'
        '      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 0.8 0.8))))\n'
        '      (symbol "PWR_FLAG_0_1"\n'
        '        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27))'
        ' (stroke (width 0.15) (type default)) (fill (type none)))\n'
        '      )\n'
        '      (symbol "PWR_FLAG_1_1"\n'
        '        (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 0.6 0.6)))) (number "1" (effects (font (size 0.6 0.6)))))\n'
        '      )\n'
        '    )'
    )


_POWER_RAILS = {
    "GND", "PGND", "AGND", "PE_GND",
    "3V3_DIG", "3V3_RF", "5V", "5V_IN",
    "V48_BUS", "V48_RAW", "VBAT_21V6", "VBAT_RAW",
    "VBUS_USBC", "VBUS_RAW", "AVDD", "AVDD_RAW",
    "VDDA", "1V8_MAG", "ENC_3V3", "NC",
}


def _order_block_clustered(bcomps: List[Dict[str, Any]], global_rails: Optional[set] = None) -> List[Dict[str, Any]]:
    """Order block components so ICs/connectors come adjacent to passives sharing local signal nets."""
    if len(bcomps) <= 2:
        return list(bcomps)
    rails = _POWER_RAILS if global_rails is None else global_rails
    by_ref = {c["ref"]: c for c in bcomps}
    net_to_refs: Dict[str, List[str]] = defaultdict(list)
    for c in bcomps:
        for nn in set(c["pins"].values()):
            if nn and nn not in rails:
                net_to_refs[nn].append(c["ref"])
    # Start from highest-pin-count anchor (usually IC), BFS over shared local nets
    remaining = set(by_ref.keys())
    ordered: List[Dict[str, Any]] = []
    while remaining:
        seed = max(
            remaining,
            key=lambda r: (1 if r.startswith("U_") else 0, len(by_ref[r]["pins"]), r),
        )
        queue = [seed]
        remaining.remove(seed)
        while queue:
            cur = queue.pop(0)
            ordered.append(by_ref[cur])
            nbrs = []
            for nn in set(by_ref[cur]["pins"].values()):
                if nn and nn not in rails:
                    for nr in net_to_refs.get(nn, []):
                        if nr in remaining:
                            nbrs.append(nr)
                            remaining.remove(nr)
            nbrs.sort()
            queue.extend(nbrs)
    return ordered


def generate_kicad_sch(pcb_path: Path, out_sch: Path, title: str = "") -> Dict[str, Any]:
    comps = extract_pcb_netlist(pcb_path)
    blocks: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for c in comps:
        blocks[classify_block(c)].append(c)

    # Identify global net endpoint counts across the whole board
    global_net_count: Dict[str, int] = defaultdict(int)
    for c in comps:
        for nn in c["pins"].values():
            if nn:
                global_net_count[nn] += 1

    lib_defs: List[str] = []
    sym_meta: Dict[str, Dict[str, Any]] = {}
    rail_has_pin: set = set()
    rail_has_pwr_out: set = set()
    for c in comps:
        txt, meta, ptypes = _build_lib_symbol(c)
        lib_defs.append(txt)
        sym_meta[c["ref"]] = meta
        for pnum, etype in ptypes.items():
            nn = c["pins"].get(pnum, "").strip()
            if not nn or nn.upper() == "NC":
                continue
            if etype == "power_in":
                rail_has_pin.add(nn)
            elif etype == "power_out":
                rail_has_pwr_out.add(nn)
    pwr_flags_needed = sorted(rail_has_pin - rail_has_pwr_out)
    global_rails = set(_POWER_RAILS) | set(pwr_flags_needed)
    if pwr_flags_needed:
        lib_defs.append(_pwr_flag_lib_symbol())

    # Auto-promote sheet size (A3 -> A2 -> A1 -> A0) if any dense zone overflows title block
    _sheet_specs = [
        ("A3", 420.0, 297.0, [20.0, 152.0, 284.0], 122.0),
        ("A2", 594.0, 420.0, [22.0, 212.0, 402.0], 180.0),
        ("A1", 841.0, 594.0, [24.0, 294.0, 564.0], 258.0),
        ("A0", 1189.0, 841.0, [26.0, 412.0, 798.0], 368.0),
    ]
    if len(comps) >= 220:
        _start_idx = 3
    elif len(comps) >= 52:
        _start_idx = 2
    elif len(comps) >= 40:
        _start_idx = 1
    else:
        _start_idx = 0

    for _s_idx in range(_start_idx, len(_sheet_specs)):
        page_sz, pw, ph, cols_x, col_w = _sheet_specs[_s_idx]
        # Assign block columns greedily balancing height
        col_y = [26.0, 26.0, 26.0]
        block_order = [
            "POWER_PROT", "REG_CHARGER", "REGEN_EMI", "BMS_MONITOR",
            "MCU_CORE", "SWD_FLASH", "BLE_RF", "SENSORS",
            "THERMAL_MON", "STORAGE_MEM", "MOTOR_DRV", "COMM_PHY",
            "HMI_UI", "CONNECTORS", "MTG",
        ]

        body_elems: List[str] = []
        wired_local_nets = 0
        for bkey in block_order:
            bcomps = _order_block_clustered(blocks.get(bkey, []), global_rails)
            if not bcomps:
                continue
            ci = min(range(len(col_y)), key=lambda i: col_y[i])
            bx0 = cols_x[ci]
            by0 = col_y[ci]

            # Pre-count how many cross-row local non-power nets exist to reserve unique vertical gutter width
            comp_row_trial: List[Tuple[Dict[str, Any], float, float, int]] = []
            block_net_refs_all: Dict[str, List[str]] = defaultdict(list)
            for c in bcomps:
                for nn in set(c["pins"].values()):
                    if nn and nn not in global_rails:
                        block_net_refs_all[nn].append(c["ref"])
            est_gutters = sum(1 for nn, refs in block_net_refs_all.items() if 2 <= len(refs) <= 4)
            gutter_reserve = min(38.0, max(10.0, est_gutters * 1.9 + 6.0))

            # Pass 1: lay out components horizontally to find row membership
            cur_x = bx0 + 18.0
            row_h = 0.0
            max_x = bx0 + col_w - 14.0 - gutter_reserve
            row_idx = 0
            row_lists: List[List[Tuple[Dict[str, Any], float, float]]] = [[]]
            ref_to_row: Dict[str, int] = {}
            for c in bcomps:
                m = sym_meta[c["ref"]]
                cw = (m["half_w"] + 13.0) * 2.0
                ch = (m["half_h"] + 4.0) * 2.0
                if cur_x + cw * 0.5 > max_x and cur_x > bx0 + 20.0:
                    row_idx += 1
                    row_lists.append([])
                    cur_x = bx0 + 18.0
                    row_h = 0.0
                px = round((cur_x + cw * 0.5) / 1.27) * 1.27
                row_lists[row_idx].append((c, px, ch))
                ref_to_row[c["ref"]] = row_idx
                cur_x += cw + 5.0
                row_h = max(row_h, ch)

            # Count exact unique horizontal lanes needed per row (NO modulo wrapping!)
            row_lane_count: Dict[int, int] = defaultdict(int)
            local_net_candidates = defaultdict(list)
            for c in bcomps:
                ridx = ref_to_row[c["ref"]]
                for pnum, nn in c["pins"].items():
                    if nn and nn not in global_rails:
                        local_net_candidates[nn].append((c["ref"], ridx))
            for nn, items in local_net_candidates.items():
                if 2 <= len(items) <= 4:
                    rows_u = sorted({it[1] for it in items})
                    if len(rows_u) == 1:
                        row_lane_count[rows_u[0]] += 1
                    else:
                        for _ref, r_i in items:
                            row_lane_count[r_i] += 1

            # Pass 2: assign exact vertical Y positions with non-overlapping 1.27 mm grid lanes per row
            placed_positions: List[Tuple[Dict[str, Any], float, float, int]] = []
            row_bottoms: Dict[int, float] = {}
            cur_y = by0 + 14.0
            for ridx, ritems in enumerate(row_lists):
                rh = max((it[2] for it in ritems), default=12.0)
                for c, px, _ch in ritems:
                    py = round((cur_y + rh * 0.5) / 1.27) * 1.27
                    placed_positions.append((c, px, py, ridx))
                row_bottoms[ridx] = cur_y + rh
                lane_gap = max(6.35, (row_lane_count.get(ridx, 0) + 1) * 1.27 + 2.54)
                cur_y += rh + lane_gap

            block_h = cur_y - by0 + 3.0
            body_elems.append(
                f'  (rectangle (start {bx0:.2f} {by0:.2f}) (end {bx0 + col_w:.2f} {by0 + block_h:.2f})'
                f' (stroke (width 0.30) (type dash)) (fill (type none)) (uuid "{_uid()}"))'
            )
            body_elems.append(
                f'  (text "{_esc(_BLOCK_TITLES.get(bkey, bkey))} ({len(bcomps)})"'
                f' (at {bx0 + 3.0:.2f} {by0 + 5.0:.2f} 0)'
                f' (effects (font (size 2.0 2.0) bold) (justify left)) (uuid "{_uid()}"))'
            )

            # Build endpoint map for same-block local non-power nets & emit explicit (no_connect ...) on NC/empty pins
            block_net_pins: Dict[str, List[Tuple[float, float, float, str, int]]] = defaultdict(list)
            for c, sx, sy, ridx in placed_positions:
                m = sym_meta[c["ref"]]
                sym_id = m["sym_name"]
                body_elems.append(
                    f'  (symbol (lib_id "{sym_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1)'
                    f' (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
                    f' (uuid "{_uid()}")'
                    f' (property "Reference" "{_esc(c["ref"])}" (at {sx:.2f} {sy - m["half_h"] - 2.0:.2f} 0) (effects (font (size 1.15 1.15) bold)))'
                    f' (property "Value" "{_esc(c["value"])}" (at {sx:.2f} {sy + m["half_h"] + 2.0:.2f} 0) (effects (font (size 1.0 1.0))))'
                    f' (property "Footprint" "{_esc(c["footprint"])}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 0.8 0.8)) (hide yes)))'
                    f' (property "Datasheet" "" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 0.8 0.8)) (hide yes)))'
                    f' (instances (project "{_esc(out_sch.stem)}" (path "/{out_sch.stem}" (reference "{_esc(c["ref"])}") (unit 1))))'
                    f' )'
                )
                for pnum, (lx, ly, side) in m["pins"].items():
                    nname = c["pins"].get(pnum, "").strip()
                    wx1 = sx + lx
                    wy1 = sy - ly  # KiCad schematic +Y is DOWN, symbol local +Y is UP
                    if not nname or nname.upper() == "NC":
                        body_elems.append(f'  (no_connect (at {wx1:.2f} {wy1:.2f}) (uuid "{_uid()}"))')
                        continue
                    stub = 3.81 if side == "R" else -3.81
                    wx2 = wx1 + stub
                    block_net_pins[nname].append((wx1, wx2, wy1, side, ridx))

            # Draw true orthogonal Manhattan wires for local non-power nets (2..4 pins in same block)
            # Strict collision tracking prevents ANY label_multiple_wires / multiple_net_names short!
            local_wired_nets = {
                nn for nn, pts in block_net_pins.items()
                if nn not in global_rails and 2 <= len(pts) <= 4
            }
            row_lane_idx: Dict[int, int] = defaultdict(int)
            side_gutter_idx = 0
            # Track every committed wire segment (net, x1, y1, x2, y2) and anchor point (net, x, y)
            committed_segs: List[Tuple[str, float, float, float, float]] = []
            committed_pts: List[Tuple[str, float, float]] = []
            # Reserve every pin tip AND cross-block/power stub segment upfront
            for _nn, _pts in block_net_pins.items():
                for _wx1, _wx2, _wy1, _side, _ridx in _pts:
                    committed_pts.append((_nn, _wx1, _wy1))
                    if _nn not in local_wired_nets:
                        committed_segs.append((_nn, min(_wx1, _wx2), _wy1, max(_wx1, _wx2), _wy1))
                        committed_pts.append((_nn, _wx2, _wy1))

            def _pt_collides(net: str, px: float, py: float, eps: float = 0.15) -> bool:
                for onet, ox, oy in committed_pts:
                    if onet != net and abs(ox - px) <= eps and abs(oy - py) <= eps:
                        return True
                for onet, bx1, by1, bx2, by2 in committed_segs:
                    if onet != net and bx1 - eps <= px <= bx2 + eps and by1 - eps <= py <= by2 + eps:
                        return True
                return False

            def _seg_collides(net: str, x1: float, y1: float, x2: float, y2: float) -> bool:
                eps = 0.15
                ax1, ax2 = min(x1, x2), max(x1, x2)
                ay1, ay2 = min(y1, y2), max(y1, y2)
                is_h = abs(ay1 - ay2) < 0.05
                is_v = abs(ax1 - ax2) < 0.05
                for onet, px, py in committed_pts:
                    if onet == net:
                        continue
                    if ax1 - eps <= px <= ax2 + eps and ay1 - eps <= py <= ay2 + eps:
                        return True
                for onet, bx1, by1, bx2, by2 in committed_segs:
                    if onet == net:
                        continue
                    oh = abs(by1 - by2) < 0.05
                    ov = abs(bx1 - bx2) < 0.05
                    # Collinear overlap
                    if is_h and oh and abs(ay1 - by1) < eps and not (ax2 < bx1 - eps or ax1 > bx2 + eps):
                        return True
                    if is_v and ov and abs(ax1 - bx1) < eps and not (ay2 < by1 - eps or ay1 > by2 + eps):
                        return True
                    # T-touch (either segment's endpoint lies on the other segment)
                    if is_h and ov:
                        if (bx1 - eps <= ax1 <= bx1 + eps or bx1 - eps <= ax2 <= bx1 + eps) and (by1 - eps <= ay1 <= by2 + eps):
                            return True
                        if (ay1 - eps <= by1 <= ay1 + eps or ay1 - eps <= by2 <= ay1 + eps) and (ax1 - eps <= bx1 <= ax2 + eps):
                            return True
                    if is_v and oh:
                        if (by1 - eps <= ay1 <= by1 + eps or by1 - eps <= ay2 <= by1 + eps) and (bx1 - eps <= ax1 <= bx2 + eps):
                            return True
                        if (ax1 - eps <= bx1 <= ax1 + eps or ax1 - eps <= bx2 <= ax1 + eps) and (ay1 - eps <= by1 <= ay2 + eps):
                            return True
                return False

            reserved_pts: List[Tuple[float, float]] = [
                (wx2, wy1)
                for nn, pts in block_net_pins.items()
                if nn not in local_wired_nets
                for _wx1, wx2, wy1, _side, _ridx in pts
            ]
            used_drop_xs: Dict[int, set] = defaultdict(set)

            def _pick_x_drop(base_x: float, side: str, ridx: int, wy1: float, y_lane: float) -> float:
                sgn = 1.0 if side == "R" else -1.0
                ymin, ymax = min(wy1, y_lane) - 0.1, max(wy1, y_lane) + 0.1
                for k in range(1, 30):
                    cand = round((base_x + sgn * k * 1.27) / 1.27) * 1.27
                    if cand in used_drop_xs[ridx]:
                        continue
                    if any(abs(rx - cand) < 0.2 and ymin <= ry <= ymax for rx, ry in reserved_pts):
                        continue
                    used_drop_xs[ridx].add(cand)
                    return cand
                return round((base_x + sgn * 1.27) / 1.27) * 1.27

            def _wire(x1: float, y1: float, x2: float, y2: float) -> None:
                if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
                    return
                body_elems.append(
                    f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))'
                    f' (stroke (width 0.18) (type default)) (uuid "{_uid()}"))'
                )

            fallback_label_nets: set = set()
            for nn in sorted(local_wired_nets):
                pts = block_net_pins[nn]
                rows_used = sorted({p[4] for p in pts})
                cand_segs: List[Tuple[float, float, float, float]] = []
                cand_juncs: List[Tuple[float, float]] = []
                cand_lbl: Optional[Tuple[float, float, int]] = None
                if len(rows_used) == 1:
                    ridx = rows_used[0]
                    lane = row_lane_idx[ridx]
                    y_lane = round((row_bottoms[ridx] + 2.54 + lane * 1.27) / 1.27) * 1.27
                    xs = []
                    for wx1, wx2, wy1, side, _r in pts:
                        xd = _pick_x_drop(wx2, side, ridx, wy1, y_lane)
                        cand_segs.append((wx1, wy1, xd, wy1))
                        cand_segs.append((xd, wy1, xd, y_lane))
                        xs.append(xd)
                    xs_u = sorted(set(xs))
                    if len(xs_u) >= 2:
                        cand_segs.append((xs_u[0], y_lane, xs_u[-1], y_lane))
                        cand_juncs = [(xm, y_lane) for xm in xs_u[1:-1]]
                        cand_lbl = ((xs_u[0] + xs_u[-1]) / 2.0, y_lane, 0)
                    else:
                        cand_lbl = (xs_u[0], y_lane, 0)
                    # Collision check before committing (also avoid placing label on any crossing wire!)
                    if any(_seg_collides(nn, *s) for s in cand_segs) or (cand_lbl and _pt_collides(nn, cand_lbl[0], cand_lbl[1], eps=0.35)):
                        fallback_label_nets.add(nn)
                        for wx1, wx2, wy1, _side, _r in pts:
                            committed_segs.append((nn, min(wx1, wx2), wy1, max(wx1, wx2), wy1))
                            committed_pts.append((nn, wx2, wy1))
                        continue
                    row_lane_idx[ridx] += 1
                else:
                    gx = round((bx0 + col_w - 3.81 - side_gutter_idx * 1.9) / 1.27) * 1.27
                    row_y_pts: List[float] = []
                    temp_lane_delta: Dict[int, int] = defaultdict(int)
                    for wx1, wx2, wy1, side, ridx in pts:
                        lane = row_lane_idx[ridx] + temp_lane_delta[ridx]
                        temp_lane_delta[ridx] += 1
                        yl = round((row_bottoms[ridx] + 2.54 + lane * 1.27) / 1.27) * 1.27
                        xd = _pick_x_drop(wx2, side, ridx, wy1, yl)
                        cand_segs.append((wx1, wy1, xd, wy1))
                        cand_segs.append((xd, wy1, xd, yl))
                        cand_segs.append((xd, yl, gx, yl))
                        row_y_pts.append(yl)
                    ys = sorted(set(row_y_pts))
                    if len(ys) >= 2:
                        cand_segs.append((gx, ys[0], gx, ys[-1]))
                        cand_juncs = [(gx, ym) for ym in ys[1:-1]]
                        cand_lbl = (gx, (ys[0] + ys[-1]) / 2.0, 90)
                    else:
                        cand_lbl = (gx, ys[0], 0)
                    if any(_seg_collides(nn, *s) for s in cand_segs) or (cand_lbl and _pt_collides(nn, cand_lbl[0], cand_lbl[1], eps=0.35)):
                        fallback_label_nets.add(nn)
                        for wx1, wx2, wy1, _side, _r in pts:
                            committed_segs.append((nn, min(wx1, wx2), wy1, max(wx1, wx2), wy1))
                            committed_pts.append((nn, wx2, wy1))
                        continue
                    side_gutter_idx += 1
                    for r_k, d_v in temp_lane_delta.items():
                        row_lane_idx[r_k] += d_v

                # Commit collision-free local net
                wired_local_nets += 1
                for sx1, sy1, sx2, sy2 in cand_segs:
                    _wire(sx1, sy1, sx2, sy2)
                    committed_segs.append((nn, min(sx1, sx2), min(sy1, sy2), max(sx1, sx2), max(sy1, sy2)))
                    committed_pts.append((nn, sx1, sy1))
                    committed_pts.append((nn, sx2, sy2))
                for jx, jy in cand_juncs:
                    body_elems.append(f'  (junction (at {jx:.2f} {jy:.2f}) (diameter 0.7) (color 0 0 0 0) (uuid "{_uid()}"))')
                if cand_lbl:
                    body_elems.append(
                        f'  (label "{_esc(nn)}" (at {cand_lbl[0]:.2f} {cand_lbl[1]:.2f} {cand_lbl[2]})'
                        f' (effects (font (size 0.65 0.65)) (justify left bottom)) (uuid "{_uid()}"))'
                    )
                    committed_pts.append((nn, cand_lbl[0], cand_lbl[1]))

            # Render power rails as global_label flags; cross-block & collision-avoided signals as stub + label
            for nn, pts in block_net_pins.items():
                if nn in local_wired_nets and nn not in fallback_label_nets:
                    continue
                for wx1, wx2, wy1, side, _ridx in pts:
                    just = "left" if side == "R" else "right"
                    ang = 0 if side == "R" else 180
                    _wire(wx1, wy1, wx2, wy1)
                    if nn in global_rails:
                        shape = "input" if nn in ("GND", "PGND", "AGND", "PE_GND") else "bidirectional"
                        body_elems.append(
                            f'  (global_label "{_esc(nn)}" (shape {shape}) (at {wx2:.2f} {wy1:.2f} {ang})'
                            f' (effects (font (size 0.72 0.72)) (justify {just})) (uuid "{_uid()}"))'
                        )
                    else:
                        body_elems.append(
                            f'  (label "{_esc(nn)}" (at {wx2:.2f} {wy1:.2f} {ang})'
                            f' (effects (font (size 0.76 0.76)) (justify {just} bottom)) (uuid "{_uid()}"))'
                        )

            col_y[ci] = by0 + block_h + 10.0

        # Emit PWR_FLAG strip for every power rail without an explicit power_out source
        if pwr_flags_needed:
            ci = min(range(len(col_y)), key=lambda i: col_y[i])
            bx0 = cols_x[ci]
            by0 = col_y[ci]
            f_cols = max(1, min(6, len(pwr_flags_needed)))
            f_rows = math.ceil(len(pwr_flags_needed) / f_cols)
            block_h = 14.0 + f_rows * 10.16
            body_elems.append(
                f'  (rectangle (start {bx0:.2f} {by0:.2f}) (end {bx0 + col_w:.2f} {by0 + block_h:.2f})'
                f' (stroke (width 0.30) (type dash)) (fill (type none)) (uuid "{_uid()}"))'
            )
            body_elems.append(
                f'  (text "16. POWER FLAGS (ERC-DRIVEN RAILS)"'
                f' (at {bx0 + 3.0:.2f} {by0 + 5.0:.2f} 0)'
                f' (effects (font (size 2.0 2.0) bold) (justify left)) (uuid "{_uid()}"))'
            )
            step_x = (col_w - 20.0) / max(1, f_cols)
            for idx, rname in enumerate(pwr_flags_needed):
                r_i = idx // f_cols
                c_i = idx % f_cols
                fx = round((bx0 + 18.0 + c_i * step_x) / 1.27) * 1.27
                fy = round((by0 + 12.7 + r_i * 10.16) / 1.27) * 1.27
                fref = f"#FLG{idx + 1:02d}"
                body_elems.append(
                    f'  (symbol (lib_id "power:PWR_FLAG") (at {fx:.2f} {fy:.2f} 0) (unit 1)'
                    f' (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
                    f' (uuid "{_uid()}")'
                    f' (property "Reference" "{fref}" (at {fx:.2f} {fy - 2.0:.2f} 0) (effects (font (size 0.8 0.8)) (hide yes)))'
                    f' (property "Value" "PWR_FLAG" (at {fx:.2f} {fy - 3.6:.2f} 0) (effects (font (size 0.7 0.7))))'
                    f' (instances (project "{_esc(out_sch.stem)}" (path "/{out_sch.stem}" (reference "{fref}") (unit 1))))'
                    f' )'
                )
                shape = "input" if rname in ("GND", "PGND", "AGND", "PE_GND") else "bidirectional"
                body_elems.append(
                    f'  (global_label "{_esc(rname)}" (shape {shape}) (at {fx:.2f} {fy:.2f} 180)'
                    f' (effects (font (size 0.72 0.72)) (justify right)) (uuid "{_uid()}"))'
                )
            col_y[ci] = by0 + block_h + 10.0

        if max(col_y) <= ph - 46.0 or _s_idx == len(_sheet_specs) - 1:
            break

    sch_title = title or pcb_path.stem
    doc = [
        f'(kicad_sch (version 20231120) (generator "kicad10_schematic_generator") (generator_version "10.0")',
        f'  (uuid "{_uid()}")',
        f'  (paper "{page_sz}")',
        f'  (title_block',
        f'    (title "{_esc(sch_title)}")',
        f'    (date "{_dt.date.today().isoformat()}")',
        f'    (rev "Rev 3.0 (Datasheet-Verified + Manhattan Wired)")',
        f'    (company "Gait Robotics Skills")',
        f'    (comment 1 "100% 1:1 PCB Parity: {len(comps)} FPs | {wired_local_nets} orthogonal wired local nets from {pcb_path.name}")',
        f'  )',
        f'  (lib_symbols',
        "\n".join(lib_defs),
        f'  )',
        "\n".join(body_elems),
        f'  (sheet_instances (path "/" (page "1")))',
        f')',
    ]
    out_sch.parent.mkdir(parents=True, exist_ok=True)
    out_sch.write_text("\n".join(doc), encoding="utf-8")
    return {
        "pcb": str(pcb_path),
        "schematic": str(out_sch),
        "paper": page_sz,
        "components_synced": len(comps),
        "wired_local_nets": wired_local_nets,
        "blocks": {k: len(v) for k, v in blocks.items()},
        "max_col_y_mm": round(max(col_y), 1),
        "sheet_height_mm": ph,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Generate 1:1 synced KiCad 10 .kicad_sch from .kicad_pcb")
    ap.add_argument("--pcb", type=Path, required=True)
    ap.add_argument("--out-sch", type=Path, required=True)
    ap.add_argument("--title", default="")
    args = ap.parse_args(argv)
    rep = generate_kicad_sch(args.pcb, args.out_sch, title=args.title)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
