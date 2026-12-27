#!/usr/bin/env python3
"""
Per-Board Temperature Sensor Architecture, NTC Diagnostics & Multi-Board Telemetry.

Pure Python 3 standard library ONLY.
Covers all 7 production PCBs + patient skin-contact cuffs for both flagship robots:
  - EXO-12DOF Clinical Rehab: JointRing-6L (x12), PelvicHub-8L, Exo-BMS-Charger-4L,
    FootGRF-4L (x2), CrutchUI-2L (x2)
  - GaitLite-W1 Daily Wearable: GaitLite-4L, GaitLite-BMS-6S

Provides:
  1. Exact NTC Beta conversion with open-circuit & short-to-GND fault diagnostics.
  2. TMP117 (16-bit, 0.0078125 C/LSB) & TMP1075 (12-bit left-aligned, 0.0625 C/LSB)
     I2C ALERT register encode/decode helpers.
  3. Multi-board linear thermal foldback, single-fault 0.25 cap, IEC 60601-1
     41.0 C skin hard STO trip, BMS 60.0 C trip, and 8-byte CAN-FD frame pack/unpack.
  4. Zero-heap C99 (.h) & C++20 (.hpp) firmware monitor codegen.

DISCLAIMER: For research, simulation, and engineering prototyping only.
Requires accredited IEC 60601-1 / IEC 80601-2-78 / IEC 62133-2 / IEC 62304
testing and regulatory clearance before human clinical use.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. Per-Board Temperature Sensor Architecture (7 Production PCBs + Skin)
# ---------------------------------------------------------------------------

BOARD_TEMP_ARCHITECTURE: Dict[str, Dict[str, Any]] = {
    "GaitExo-JointRing-6L": {
        "robot": "exo12dof",
        "qty": 12,
        "audit_profile": "joint_ring_6l",
        "interlock": "MCU ADC + TMP1075 ALERT -> Gate Driver Enable / STO",
        "sensors": [
            {
                "ref": "RT_FET",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "MOSFET drain copper pad (1-3 mm thermal via coupling)",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 85.0,
                "trip_c": 108.0,
                "critical_sto": True,
            },
            {
                "ref": "RT_STATOR",
                "type": "NTC 10k 103AT leaded",
                "target": "QDD stator winding end-turn (keyed 2-pin JST-GH)",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 90.0,
                "trip_c": 115.0,
                "critical_sto": True,
            },
            {
                "ref": "U_TEMP_BRD",
                "type": "TMP1075 (I2C 0x48)",
                "target": "PCB ambient / gate driver hotspot",
                "interface": "I2C 0x48 + ALERT",
                "warn_c": 75.0,
                "trip_c": 95.0,
                "critical_sto": False,
            },
        ],
    },
    "GaitExo-PelvicHub-8L": {
        "robot": "exo12dof",
        "qty": 1,
        "audit_profile": "pelvic_hub_8l",
        "interlock": "TMP1075 / TMP117 open-drain ALERT -> Hardware STO Latch",
        "sensors": [
            {
                "ref": "U_TEMP_HUB",
                "type": "TMP1075 (I2C 0x48)",
                "target": "Central PMIC / DC-DC hotspot",
                "interface": "I2C 0x48 + ALERT->STO",
                "warn_c": 70.0,
                "trip_c": 85.0,
                "critical_sto": False,
            },
            {
                "ref": "U_TEMP_SKIN_L",
                "type": "TMP117 (+/-0.1 C, I2C 0x49)",
                "target": "Left pelvic cuff skin-contact wall (IEC 60601-1)",
                "interface": "I2C 0x49 + ALERT->STO",
                "warn_c": 39.5,
                "trip_c": 41.0,
                "critical_sto": True,
                "is_skin": True,
            },
            {
                "ref": "U_TEMP_SKIN_R",
                "type": "TMP117 (+/-0.1 C, I2C 0x4A)",
                "target": "Right pelvic cuff skin-contact wall (IEC 60601-1)",
                "interface": "I2C 0x4A + ALERT->STO",
                "warn_c": 39.5,
                "trip_c": 41.0,
                "critical_sto": True,
                "is_skin": True,
            },
        ],
    },
    "Exo-BMS-Charger-4L": {
        "robot": "exo12dof",
        "qty": 1,
        "audit_profile": "exo_bms_charger_4l",
        "interlock": "TMP1075 ALERT + BQ76952 TS -> CHG_DIS / DSG_DIS",
        "sensors": [
            {
                "ref": "RT_CELL_1..4",
                "type": "4x NTC 10k 103AT",
                "target": "15S4P LiFePO4 pack surface (charge 0-45 C, disch <= 60 C)",
                "interface": "BQ76952 TS1..TS3 + MCU ADC",
                "warn_c": 52.0,
                "trip_c": 60.0,
                "critical_sto": True,
                "is_bms": True,
            },
            {
                "ref": "RT_REGEN",
                "type": "NTC 10k high-temp lead",
                "target": "Regenerative brake dump resistor body",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 110.0,
                "trip_c": 145.0,
                "critical_sto": False,
            },
            {
                "ref": "U_TEMP_BMS",
                "type": "TMP1075 (I2C 0x4B)",
                "target": "BQ25756 / FET bank PCB temperature",
                "interface": "I2C 0x4B + ALERT->CHG_DIS/DSG_DIS",
                "warn_c": 70.0,
                "trip_c": 85.0,
                "critical_sto": True,
                "is_bms": True,
            },
        ],
    },
    "GaitExo-FootGRF-4L": {
        "robot": "exo12dof",
        "qty": 2,
        "audit_profile": "foot_grf_4l",
        "interlock": "Telemetry drift compensation + warning flag over CAN-FD",
        "sensors": [
            {
                "ref": "RT_BRD",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "Near INA333 for load-cell thermal drift compensation",
                "interface": "MCU ADC",
                "warn_c": 60.0,
                "trip_c": 75.0,
                "critical_sto": False,
            },
        ],
    },
    "GaitExo-CrutchUI-2L": {
        "robot": "exo12dof",
        "qty": 2,
        "audit_profile": "crutch_ui_2l",
        "interlock": "Hand-contact IEC 60601-1 warning & UI LED indicator",
        "sensors": [
            {
                "ref": "RT_BRD",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "Handle grip electronics (IEC 60601-1 <= 41.0 C contact)",
                "interface": "MCU ADC",
                "warn_c": 39.5,
                "trip_c": 41.0,
                "critical_sto": True,
                "is_skin": True,
            },
        ],
    },
    "GaitLite-4L": {
        "robot": "gaitlite_w1",
        "qty": 1,
        "audit_profile": "gaitlite_4l",
        "interlock": "TMP117 ALERT -> Q_PWR_KILL / Hardware STO",
        "sensors": [
            {
                "ref": "RT_FET_L",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "Left DRV8316 / MOSFET stage",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 85.0,
                "trip_c": 108.0,
                "critical_sto": True,
            },
            {
                "ref": "RT_FET_R",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "Right DRV8316 / MOSFET stage",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 85.0,
                "trip_c": 108.0,
                "critical_sto": True,
            },
            {
                "ref": "RT_STATOR_L",
                "type": "NTC 10k 103AT leaded",
                "target": "Left hip QDD stator winding",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 90.0,
                "trip_c": 115.0,
                "critical_sto": True,
            },
            {
                "ref": "RT_STATOR_R",
                "type": "NTC 10k 103AT leaded",
                "target": "Right hip QDD stator winding",
                "interface": "MCU ADC + 100 nF RC",
                "warn_c": 90.0,
                "trip_c": 115.0,
                "critical_sto": True,
            },
            {
                "ref": "RT_BRD",
                "type": "NTC 10k 0402 (B=3950)",
                "target": "Mainboard PCB hotspot",
                "interface": "MCU ADC",
                "warn_c": 75.0,
                "trip_c": 95.0,
                "critical_sto": False,
            },
            {
                "ref": "U_TEMP_SKIN",
                "type": "TMP117 (+/-0.1 C, I2C 0x49)",
                "target": "Pelvic/thigh inner cuff contact wall (IEC 60601-1)",
                "interface": "I2C 0x49 + ALERT->Q_PWR_KILL/STO",
                "warn_c": 39.5,
                "trip_c": 41.0,
                "critical_sto": True,
                "is_skin": True,
            },
        ],
    },
    "GaitLite-BMS-6S": {
        "robot": "gaitlite_w1",
        "qty": 1,
        "audit_profile": "gaitlite_bms_6s",
        "interlock": "TMP1075 ALERT + BQ76942 TS -> CHG_DIS / DSG_DIS",
        "sensors": [
            {
                "ref": "RT_CELL_1",
                "type": "NTC 10k 103AT",
                "target": "6S Li-ion pack zone 1",
                "interface": "BQ76942 TS1",
                "warn_c": 52.0,
                "trip_c": 60.0,
                "critical_sto": True,
                "is_bms": True,
            },
            {
                "ref": "RT_CELL_2",
                "type": "NTC 10k 103AT",
                "target": "6S Li-ion pack zone 2",
                "interface": "BQ76942 TS2",
                "warn_c": 52.0,
                "trip_c": 60.0,
                "critical_sto": True,
                "is_bms": True,
            },
            {
                "ref": "U_TEMP_CHG",
                "type": "TMP1075 (I2C 0x4B)",
                "target": "BQ25756 4-switch charger FET hotspot",
                "interface": "I2C 0x4B + ALERT->CHG_DIS",
                "warn_c": 75.0,
                "trip_c": 90.0,
                "critical_sto": True,
                "is_bms": True,
            },
        ],
    },
}

PROFILE_BOARDS: Dict[str, List[str]] = {
    "exo12dof": [
        "GaitExo-JointRing-6L",
        "GaitExo-PelvicHub-8L",
        "Exo-BMS-Charger-4L",
        "GaitExo-FootGRF-4L",
        "GaitExo-CrutchUI-2L",
    ],
    "gaitlite_w1": [
        "GaitLite-4L",
        "GaitLite-BMS-6S",
    ],
}

# Fault bitmask flags (16-bit for CAN-FD telemetry payload)
FAULT_NONE = 0x0000
FAULT_WARN = 0x0001
FAULT_NTC_OPEN = 0x0002
FAULT_NTC_SHORT = 0x0004
FAULT_SKIN_OVERTEMP = 0x0008
FAULT_MOSFET_TRIP = 0x0010
FAULT_STATOR_TRIP = 0x0020
FAULT_BMS_TRIP = 0x0040
FAULT_MULTI_SENSOR = 0x0080
FAULT_STO_TRIP = 0x0100


# ---------------------------------------------------------------------------
# 2. NTC Beta Conversion & Open/Short Diagnostics
# ---------------------------------------------------------------------------

def ntc_voltage_to_celsius(
    v_adc: float,
    v_ref: float = 3.3,
    r_pullup_ohm: float = 10000.0,
    r25_ohm: float = 10000.0,
    beta_k: float = 3950.0,
    v_min_valid: float = 0.08,
    v_max_valid: float = 3.15,
) -> Dict[str, Any]:
    """Convert pull-up NTC divider voltage (Vref -> R_pullup -> ADC -> R_ntc -> GND) to C.

    Returns dict with keys: temp_c (float or None on fault), fault ("OK" | "NTC_SHORT_GND" | "NTC_OPEN_CIRCUIT"),
    r_ntc_ohm (float or None).
    """
    if v_adc < v_min_valid:
        return {"temp_c": None, "fault": "NTC_SHORT_GND", "r_ntc_ohm": None}
    if v_adc > v_max_valid or v_adc >= v_ref:
        return {"temp_c": None, "fault": "NTC_OPEN_CIRCUIT", "r_ntc_ohm": None}

    r_ntc = r_pullup_ohm * v_adc / (v_ref - v_adc)
    inv_t = (1.0 / 298.15) + math.log(r_ntc / r25_ohm) / beta_k
    temp_c = (1.0 / inv_t) - 273.15
    return {"temp_c": round(temp_c, 4), "fault": "OK", "r_ntc_ohm": round(r_ntc, 2)}


def celsius_to_ntc_voltage(
    temp_c: float,
    v_ref: float = 3.3,
    r_pullup_ohm: float = 10000.0,
    r25_ohm: float = 10000.0,
    beta_k: float = 3950.0,
) -> float:
    """Inverse Beta equation helper: Celsius -> ideal divider voltage."""
    t_k = temp_c + 273.15
    r_ntc = r25_ohm * math.exp(beta_k * (1.0 / t_k - 1.0 / 298.15))
    return v_ref * r_ntc / (r_pullup_ohm + r_ntc)


# ---------------------------------------------------------------------------
# 3. I2C Digital Sensor ALERT Register Encoding (TMP117 / TMP1075)
# ---------------------------------------------------------------------------

def _to_u16_twos(val: int) -> int:
    return val & 0xFFFF


def _from_u16_twos(val: int) -> int:
    val &= 0xFFFF
    return val - 0x10000 if val & 0x8000 else val


def encode_i2c_alert_registers(
    t_high_c: float,
    t_low_c: float,
    sensor: str = "TMP117",
) -> Dict[str, Any]:
    """Encode T_HIGH and T_LOW ALERT registers as 16-bit big-endian bytes.

    - TMP117: 16-bit signed, LSB = 0.0078125 C (1/128 C), range [-256, +255.992] C.
    - TMP1075: 12-bit signed left-aligned in bits [15:4], LSB = 0.0625 C (1/16 C),
      range [-128, +127.9375] C.
    """
    if t_low_c >= t_high_c:
        raise ValueError(f"t_low_c ({t_low_c}) must be strictly less than t_high_c ({t_high_c})")

    sensor_u = sensor.upper()
    if sensor_u == "TMP117":
        lsb = 0.0078125
        raw_hi = max(-32768, min(32767, int(round(t_high_c / lsb))))
        raw_lo = max(-32768, min(32767, int(round(t_low_c / lsb))))
        u16_hi, u16_lo = _to_u16_twos(raw_hi), _to_u16_twos(raw_lo)
        reg_hi_bytes = struct.pack(">H", u16_hi)
        reg_lo_bytes = struct.pack(">H", u16_lo)
        dec_hi = _from_u16_twos(struct.unpack(">H", reg_hi_bytes)[0]) * lsb
        dec_lo = _from_u16_twos(struct.unpack(">H", reg_lo_bytes)[0]) * lsb
        reg_addrs = {"t_high_reg": "0x02", "t_low_reg": "0x03"}
    elif sensor_u == "TMP1075":
        lsb = 0.0625
        raw_hi12 = max(-2048, min(2047, int(round(t_high_c / lsb))))
        raw_lo12 = max(-2048, min(2047, int(round(t_low_c / lsb))))
        u16_hi = _to_u16_twos(raw_hi12 << 4)
        u16_lo = _to_u16_twos(raw_lo12 << 4)
        reg_hi_bytes = struct.pack(">H", u16_hi)
        reg_lo_bytes = struct.pack(">H", u16_lo)
        dec_hi = (_from_u16_twos(struct.unpack(">H", reg_hi_bytes)[0]) >> 4) * lsb
        dec_lo = (_from_u16_twos(struct.unpack(">H", reg_lo_bytes)[0]) >> 4) * lsb
        reg_addrs = {"t_high_reg": "0x03", "t_low_reg": "0x02"}
    else:
        raise ValueError(f"Unsupported I2C sensor '{sensor}'. Choose 'TMP117' or 'TMP1075'.")

    return {
        "sensor": sensor_u,
        "lsb_c": lsb,
        "registers": reg_addrs,
        "t_high_u16": u16_hi,
        "t_low_u16": u16_lo,
        "t_high_bytes_be": reg_hi_bytes.hex(),
        "t_low_bytes_be": reg_lo_bytes.hex(),
        "decoded_t_high_c": round(dec_hi, 5),
        "decoded_t_low_c": round(dec_lo, 5),
    }


def decode_i2c_alert_register(raw_bytes_be: bytes, sensor: str = "TMP117") -> float:
    """Decode a 2-byte big-endian temperature register back into Celsius."""
    if len(raw_bytes_be) != 2:
        raise ValueError("Expected exactly 2 big-endian bytes")
    val = _from_u16_twos(struct.unpack(">H", raw_bytes_be)[0])
    sensor_u = sensor.upper()
    if sensor_u == "TMP117":
        return val * 0.0078125
    if sensor_u == "TMP1075":
        return (val >> 4) * 0.0625
    raise ValueError(f"Unsupported I2C sensor '{sensor}'")


# ---------------------------------------------------------------------------
# 4. Multi-Board Thermal Foldback, Fault Policy & 8-Byte CAN-FD Telemetry Frame
# ---------------------------------------------------------------------------

def _linear_foldback(temp_c: float, warn_c: float, trip_c: float) -> float:
    if temp_c <= warn_c:
        return 1.0
    if temp_c >= trip_c:
        return 0.0
    return (trip_c - temp_c) / (trip_c - warn_c)


def _clamp_u8_temp(temp_c: float) -> int:
    """Encode Celsius [-40, +215] with 1 C resolution into uint8 (offset +40)."""
    return max(0, min(255, int(round(temp_c + 40.0))))


def _decode_u8_temp(raw: int) -> float:
    return float(raw) - 40.0


def pack_canfd_thermal_frame(
    board_id: int,
    t_fet_c: float,
    t_stator_c: float,
    t_pcb_c: float,
    t_skin_c: float,
    derate_scale: float,
    fault_mask: int,
) -> bytes:
    """Pack deterministic 8-byte CAN-FD thermal telemetry frame (<BBBBBBH)."""
    derate_pct = max(0, min(100, int(round(derate_scale * 100.0))))
    return struct.pack(
        "<BBBBBBH",
        board_id & 0xFF,
        _clamp_u8_temp(t_fet_c),
        _clamp_u8_temp(t_stator_c),
        _clamp_u8_temp(t_pcb_c),
        _clamp_u8_temp(t_skin_c),
        derate_pct,
        fault_mask & 0xFFFF,
    )


def unpack_canfd_thermal_frame(frame: bytes) -> Dict[str, Any]:
    """Unpack 8-byte CAN-FD thermal telemetry frame (<BBBBBBH)."""
    if len(frame) != 8:
        raise ValueError(f"Expected 8-byte frame, got {len(frame)}")
    board_id, rfet, rstator, rpcb, rskin, derate_pct, fault_mask = struct.unpack("<BBBBBBH", frame)
    return {
        "board_id": board_id,
        "t_fet_c": _decode_u8_temp(rfet),
        "t_stator_c": _decode_u8_temp(rstator),
        "t_pcb_c": _decode_u8_temp(rpcb),
        "t_skin_c": _decode_u8_temp(rskin),
        "derate_scale": round(derate_pct / 100.0, 2),
        "fault_mask": fault_mask,
    }


def _find_sensor_spec(board_name: str, ref: str) -> Dict[str, Any]:
    board = BOARD_TEMP_ARCHITECTURE.get(board_name)
    if board:
        for s in board["sensors"]:
            if s["ref"] == ref:
                return s
            if s["ref"].startswith("RT_CELL_") and ref.startswith("RT_CELL"):
                return s
    # Fallback defaults if custom channel name provided
    if "SKIN" in ref.upper():
        return {"warn_c": 39.5, "trip_c": 41.0, "critical_sto": True, "is_skin": True}
    if "CELL" in ref.upper() or "BMS" in ref.upper():
        return {"warn_c": 52.0, "trip_c": 60.0, "critical_sto": True, "is_bms": True}
    if "STATOR" in ref.upper():
        return {"warn_c": 90.0, "trip_c": 115.0, "critical_sto": True}
    if "FET" in ref.upper():
        return {"warn_c": 85.0, "trip_c": 108.0, "critical_sto": True}
    return {"warn_c": 75.0, "trip_c": 95.0, "critical_sto": False}


def aggregate_robot_thermal_telemetry(
    readings: List[Dict[str, Any]],
    profile: str = "exo12dof",
) -> Dict[str, Any]:
    """Aggregate per-board temperature readings into a robot-wide safety decision.

    Each reading dict supports:
      - board: board name (e.g. "GaitExo-JointRing-6L")
      - board_id: int (optional, default index)
      - ref: sensor ref (e.g. "RT_FET", "RT_STATOR", "U_TEMP_SKIN_L")
      - temp_c: float | None
      - fault: "OK" | "NTC_OPEN_CIRCUIT" | "NTC_SHORT_GND" (optional, default "OK")
    """
    if profile not in PROFILE_BOARDS:
        raise ValueError(f"Unknown profile '{profile}'. Expected one of {list(PROFILE_BOARDS)}")

    derate_scale = 1.0
    fault_mask = FAULT_NONE
    sensor_fault_count = 0
    sto_trip = False
    max_fet_c = -40.0
    max_stator_c = -40.0
    max_pcb_c = -40.0
    max_skin_c = -40.0
    max_bms_c = -40.0
    channel_results: List[Dict[str, Any]] = []
    per_board_frames: List[str] = []

    for idx, r in enumerate(readings):
        board = str(r.get("board", "unknown"))
        ref = str(r.get("ref", f"CH_{idx}"))
        fault = str(r.get("fault", "OK"))
        temp_c = r.get("temp_c")
        spec = _find_sensor_spec(board, ref)

        if fault != "OK" or temp_c is None:
            sensor_fault_count += 1
            if fault == "NTC_OPEN_CIRCUIT":
                fault_mask |= FAULT_NTC_OPEN
            elif fault == "NTC_SHORT_GND":
                fault_mask |= FAULT_NTC_SHORT
            else:
                fault_mask |= FAULT_NTC_OPEN
            ch_scale = 0.25  # Single-fault fail-safe cap
            derate_scale = min(derate_scale, ch_scale)
            channel_results.append({
                "board": board, "ref": ref, "temp_c": None,
                "fault": fault if fault != "OK" else "NTC_OPEN_CIRCUIT",
                "foldback_scale": ch_scale,
            })
            continue

        temp_f = float(temp_c)
        warn_c = float(spec["warn_c"])
        trip_c = float(spec["trip_c"])
        ch_scale = _linear_foldback(temp_f, warn_c, trip_c)
        derate_scale = min(derate_scale, ch_scale)

        ref_u = ref.upper()
        if spec.get("is_skin") or "SKIN" in ref_u:
            max_skin_c = max(max_skin_c, temp_f)
            if temp_f > 41.0:
                fault_mask |= FAULT_SKIN_OVERTEMP
                sto_trip = True
                ch_scale = 0.0
        elif spec.get("is_bms") or "CELL" in ref_u or "BMS" in ref_u:
            max_bms_c = max(max_bms_c, temp_f)
            if temp_f >= trip_c:
                fault_mask |= FAULT_BMS_TRIP
                sto_trip = True
                ch_scale = 0.0
        elif "FET" in ref_u:
            max_fet_c = max(max_fet_c, temp_f)
            if temp_f >= trip_c:
                fault_mask |= FAULT_MOSFET_TRIP
                sto_trip = True
                ch_scale = 0.0
        elif "STATOR" in ref_u:
            max_stator_c = max(max_stator_c, temp_f)
            if temp_f >= trip_c:
                fault_mask |= FAULT_STATOR_TRIP
                sto_trip = True
                ch_scale = 0.0
        else:
            max_pcb_c = max(max_pcb_c, temp_f)
            if temp_f >= trip_c and spec.get("critical_sto"):
                sto_trip = True
                ch_scale = 0.0

        if temp_f > warn_c:
            fault_mask |= FAULT_WARN

        channel_results.append({
            "board": board, "ref": ref, "temp_c": round(temp_f, 2),
            "fault": "OK", "foldback_scale": round(ch_scale, 4),
        })

    if sensor_fault_count >= 2:
        fault_mask |= FAULT_MULTI_SENSOR
        sto_trip = True

    if sto_trip:
        derate_scale = 0.0
        fault_mask |= FAULT_STO_TRIP

    summary_frame = pack_canfd_thermal_frame(
        board_id=0,
        t_fet_c=max_fet_c if max_fet_c > -40.0 else 25.0,
        t_stator_c=max_stator_c if max_stator_c > -40.0 else 25.0,
        t_pcb_c=max_pcb_c if max_pcb_c > -40.0 else 25.0,
        t_skin_c=max_skin_c if max_skin_c > -40.0 else 25.0,
        derate_scale=derate_scale,
        fault_mask=fault_mask,
    )
    per_board_frames.append(summary_frame.hex())

    return {
        "profile": profile,
        "board_count": len(PROFILE_BOARDS[profile]),
        "channels_evaluated": len(readings),
        "sensor_fault_count": sensor_fault_count,
        "derate_scale": round(derate_scale, 4),
        "sto_trip": sto_trip,
        "fault_mask": fault_mask,
        "peaks_c": {
            "fet": round(max_fet_c, 2) if max_fet_c > -40.0 else None,
            "stator": round(max_stator_c, 2) if max_stator_c > -40.0 else None,
            "pcb": round(max_pcb_c, 2) if max_pcb_c > -40.0 else None,
            "skin": round(max_skin_c, 2) if max_skin_c > -40.0 else None,
            "bms": round(max_bms_c, 2) if max_bms_c > -40.0 else None,
        },
        "canfd_summary_frame_hex": summary_frame.hex(),
        "canfd_summary_decoded": unpack_canfd_thermal_frame(summary_frame),
        "channels": channel_results,
    }


# ---------------------------------------------------------------------------
# 5. Zero-Heap C99 (.h) & C++20 (.hpp) Header Codegen
# ---------------------------------------------------------------------------

def emit_c99_header(path: Path) -> None:
    """Emit zero-heap Embedded C99 board_temp_monitor.h header."""
    code = r"""#ifndef BOARD_TEMP_MONITOR_H
#define BOARD_TEMP_MONITOR_H

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BTM_FAULT_NONE          (0x0000U)
#define BTM_FAULT_WARN          (0x0001U)
#define BTM_FAULT_NTC_OPEN      (0x0002U)
#define BTM_FAULT_NTC_SHORT     (0x0004U)
#define BTM_FAULT_SKIN_OVERTEMP (0x0008U)
#define BTM_FAULT_MOSFET_TRIP   (0x0010U)
#define BTM_FAULT_STATOR_TRIP   (0x0020U)
#define BTM_FAULT_BMS_TRIP      (0x0040U)
#define BTM_FAULT_MULTI_SENSOR  (0x0080U)
#define BTM_FAULT_STO_TRIP      (0x0100U)

#define BTM_SKIN_TRIP_C         (41.0f)
#define BTM_SINGLE_FAULT_CAP    (0.25f)

typedef enum {
    BTM_CH_FET = 0,
    BTM_CH_STATOR = 1,
    BTM_CH_PCB = 2,
    BTM_CH_SKIN = 3,
    BTM_CH_BMS = 4
} btm_channel_kind_t;

typedef struct {
    float temp_c;
    uint16_t fault;
} btm_ntc_sample_t;

typedef struct {
    btm_channel_kind_t kind;
    float warn_c;
    float trip_c;
    float temp_c;
    uint16_t fault;
} btm_channel_state_t;

typedef struct {
    float derate_scale;
    uint16_t fault_mask;
    uint8_t sensor_fault_count;
    uint8_t sto_trip;
} btm_aggregate_t;

static inline btm_ntc_sample_t btm_ntc_v_to_c(
    float v_adc,
    float v_ref,
    float r_pullup_ohm,
    float r25_ohm,
    float beta_k,
    float v_min_valid,
    float v_max_valid
) {
    btm_ntc_sample_t out;
    if (v_adc < v_min_valid) {
        out.temp_c = 0.0f;
        out.fault = BTM_FAULT_NTC_SHORT;
        return out;
    }
    if (v_adc > v_max_valid || v_adc >= v_ref) {
        out.temp_c = 0.0f;
        out.fault = BTM_FAULT_NTC_OPEN;
        return out;
    }
    const float r_ntc = r_pullup_ohm * v_adc / (v_ref - v_adc);
    const float inv_t = (1.0f / 298.15f) + (logf(r_ntc / r25_ohm) / beta_k);
    out.temp_c = (1.0f / inv_t) - 273.15f;
    out.fault = BTM_FAULT_NONE;
    return out;
}

static inline float btm_linear_foldback(float temp_c, float warn_c, float trip_c) {
    if (temp_c <= warn_c) {
        return 1.0f;
    }
    if (temp_c >= trip_c) {
        return 0.0f;
    }
    return (trip_c - temp_c) / (trip_c - warn_c);
}

static inline btm_aggregate_t btm_reduce_boards(const btm_channel_state_t* channels, uint32_t count) {
    btm_aggregate_t agg;
    agg.derate_scale = 1.0f;
    agg.fault_mask = BTM_FAULT_NONE;
    agg.sensor_fault_count = 0U;
    agg.sto_trip = 0U;

    for (uint32_t i = 0U; i < count; ++i) {
        const btm_channel_state_t ch = channels[i];
        if ((ch.fault & (BTM_FAULT_NTC_OPEN | BTM_FAULT_NTC_SHORT)) != 0U) {
            agg.sensor_fault_count++;
            agg.fault_mask |= (uint16_t)(ch.fault & (BTM_FAULT_NTC_OPEN | BTM_FAULT_NTC_SHORT));
            if (BTM_SINGLE_FAULT_CAP < agg.derate_scale) {
                agg.derate_scale = BTM_SINGLE_FAULT_CAP;
            }
            continue;
        }
        const float scale = btm_linear_foldback(ch.temp_c, ch.warn_c, ch.trip_c);
        if (scale < agg.derate_scale) {
            agg.derate_scale = scale;
        }
        if (ch.temp_c > ch.warn_c) {
            agg.fault_mask |= BTM_FAULT_WARN;
        }
        if (ch.kind == BTM_CH_SKIN && ch.temp_c > BTM_SKIN_TRIP_C) {
            agg.fault_mask |= BTM_FAULT_SKIN_OVERTEMP;
            agg.sto_trip = 1U;
        } else if (ch.kind == BTM_CH_BMS && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= BTM_FAULT_BMS_TRIP;
            agg.sto_trip = 1U;
        } else if (ch.kind == BTM_CH_FET && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= BTM_FAULT_MOSFET_TRIP;
            agg.sto_trip = 1U;
        } else if (ch.kind == BTM_CH_STATOR && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= BTM_FAULT_STATOR_TRIP;
            agg.sto_trip = 1U;
        }
    }

    if (agg.sensor_fault_count >= 2U) {
        agg.fault_mask |= BTM_FAULT_MULTI_SENSOR;
        agg.sto_trip = 1U;
    }
    if (agg.sto_trip != 0U) {
        agg.derate_scale = 0.0f;
        agg.fault_mask |= BTM_FAULT_STO_TRIP;
    }
    return agg;
}

#ifdef __cplusplus
}
#endif

#endif /* BOARD_TEMP_MONITOR_H */
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")


def emit_cpp20_header(path: Path) -> None:
    """Emit zero-heap Modern C++20 board_temp_monitor.hpp header."""
    code = r"""#ifndef BOARD_TEMP_MONITOR_HPP
#define BOARD_TEMP_MONITOR_HPP

#include <cmath>
#include <cstdint>
#include <span>

namespace gait_thermal {

inline constexpr uint16_t kFaultNone         = 0x0000U;
inline constexpr uint16_t kFaultWarn         = 0x0001U;
inline constexpr uint16_t kFaultNtcOpen      = 0x0002U;
inline constexpr uint16_t kFaultNtcShort     = 0x0004U;
inline constexpr uint16_t kFaultSkinOvertemp = 0x0008U;
inline constexpr uint16_t kFaultMosfetTrip   = 0x0010U;
inline constexpr uint16_t kFaultStatorTrip   = 0x0020U;
inline constexpr uint16_t kFaultBmsTrip      = 0x0040U;
inline constexpr uint16_t kFaultMultiSensor  = 0x0080U;
inline constexpr uint16_t kFaultStoTrip      = 0x0100U;

inline constexpr float kSkinTripC        = 41.0f;
inline constexpr float kSingleFaultCap   = 0.25f;

enum class ChannelKind : uint8_t {
    Fet = 0,
    Stator = 1,
    Pcb = 2,
    Skin = 3,
    Bms = 4
};

struct NtcSample {
    float temp_c{0.0f};
    uint16_t fault{kFaultNone};
};

struct ChannelState {
    ChannelKind kind{ChannelKind::Pcb};
    float warn_c{75.0f};
    float trip_c{95.0f};
    float temp_c{25.0f};
    uint16_t fault{kFaultNone};
};

struct AggregateDecision {
    float derate_scale{1.0f};
    uint16_t fault_mask{kFaultNone};
    uint8_t sensor_fault_count{0U};
    bool sto_trip{false};
};

inline NtcSample ntc_voltage_to_celsius(
    float v_adc,
    float v_ref = 3.3f,
    float r_pullup_ohm = 10000.0f,
    float r25_ohm = 10000.0f,
    float beta_k = 3950.0f,
    float v_min_valid = 0.08f,
    float v_max_valid = 3.15f
) noexcept {
    if (v_adc < v_min_valid) {
        return {0.0f, kFaultNtcShort};
    }
    if (v_adc > v_max_valid || v_adc >= v_ref) {
        return {0.0f, kFaultNtcOpen};
    }
    const float r_ntc = r_pullup_ohm * v_adc / (v_ref - v_adc);
    const float inv_t = (1.0f / 298.15f) + (std::log(r_ntc / r25_ohm) / beta_k);
    return {(1.0f / inv_t) - 273.15f, kFaultNone};
}

constexpr float linear_foldback(float temp_c, float warn_c, float trip_c) noexcept {
    if (temp_c <= warn_c) return 1.0f;
    if (temp_c >= trip_c) return 0.0f;
    return (trip_c - temp_c) / (trip_c - warn_c);
}

inline AggregateDecision reduce_boards(std::span<const ChannelState> channels) noexcept {
    AggregateDecision agg{};
    for (const auto& ch : channels) {
        if ((ch.fault & (kFaultNtcOpen | kFaultNtcShort)) != 0U) {
            ++agg.sensor_fault_count;
            agg.fault_mask |= static_cast<uint16_t>(ch.fault & (kFaultNtcOpen | kFaultNtcShort));
            if (kSingleFaultCap < agg.derate_scale) agg.derate_scale = kSingleFaultCap;
            continue;
        }
        const float scale = linear_foldback(ch.temp_c, ch.warn_c, ch.trip_c);
        if (scale < agg.derate_scale) agg.derate_scale = scale;
        if (ch.temp_c > ch.warn_c) agg.fault_mask |= kFaultWarn;

        if (ch.kind == ChannelKind::Skin && ch.temp_c > kSkinTripC) {
            agg.fault_mask |= kFaultSkinOvertemp;
            agg.sto_trip = true;
        } else if (ch.kind == ChannelKind::Bms && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= kFaultBmsTrip;
            agg.sto_trip = true;
        } else if (ch.kind == ChannelKind::Fet && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= kFaultMosfetTrip;
            agg.sto_trip = true;
        } else if (ch.kind == ChannelKind::Stator && ch.temp_c >= ch.trip_c) {
            agg.fault_mask |= kFaultStatorTrip;
            agg.sto_trip = true;
        }
    }
    if (agg.sensor_fault_count >= 2U) {
        agg.fault_mask |= kFaultMultiSensor;
        agg.sto_trip = true;
    }
    if (agg.sto_trip) {
        agg.derate_scale = 0.0f;
        agg.fault_mask |= kFaultStoTrip;
    }
    return agg;
}

}  // namespace gait_thermal

#endif  // BOARD_TEMP_MONITOR_HPP
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")


# ---------------------------------------------------------------------------
# 6. Demo & CLI
# ---------------------------------------------------------------------------

def build_demo_readings(profile: str) -> List[Dict[str, Any]]:
    if profile == "gaitlite_w1":
        return [
            {"board": "GaitLite-4L", "ref": "RT_FET_L", "temp_c": 78.5, "fault": "OK"},
            {"board": "GaitLite-4L", "ref": "RT_FET_R", "temp_c": 91.2, "fault": "OK"},
            {"board": "GaitLite-4L", "ref": "RT_STATOR_L", "temp_c": 82.0, "fault": "OK"},
            {"board": "GaitLite-4L", "ref": "RT_STATOR_R", "temp_c": 88.4, "fault": "OK"},
            {"board": "GaitLite-4L", "ref": "RT_BRD", "temp_c": 54.0, "fault": "OK"},
            {"board": "GaitLite-4L", "ref": "U_TEMP_SKIN", "temp_c": 38.6, "fault": "OK"},
            {"board": "GaitLite-BMS-6S", "ref": "RT_CELL_1", "temp_c": 41.2, "fault": "OK"},
            {"board": "GaitLite-BMS-6S", "ref": "RT_CELL_2", "temp_c": 42.0, "fault": "OK"},
            {"board": "GaitLite-BMS-6S", "ref": "U_TEMP_CHG", "temp_c": 58.3, "fault": "OK"},
        ]
    return [
        {"board": "GaitExo-JointRing-6L", "ref": "RT_FET", "temp_c": 92.0, "fault": "OK"},
        {"board": "GaitExo-JointRing-6L", "ref": "RT_STATOR", "temp_c": 96.5, "fault": "OK"},
        {"board": "GaitExo-JointRing-6L", "ref": "U_TEMP_BRD", "temp_c": 61.2, "fault": "OK"},
        {"board": "GaitExo-PelvicHub-8L", "ref": "U_TEMP_HUB", "temp_c": 58.0, "fault": "OK"},
        {"board": "GaitExo-PelvicHub-8L", "ref": "U_TEMP_SKIN_L", "temp_c": 38.4, "fault": "OK"},
        {"board": "GaitExo-PelvicHub-8L", "ref": "U_TEMP_SKIN_R", "temp_c": 39.2, "fault": "OK"},
        {"board": "Exo-BMS-Charger-4L", "ref": "RT_CELL_1", "temp_c": 39.8, "fault": "OK"},
        {"board": "Exo-BMS-Charger-4L", "ref": "RT_REGEN", "temp_c": 94.0, "fault": "OK"},
        {"board": "Exo-BMS-Charger-4L", "ref": "U_TEMP_BMS", "temp_c": 52.5, "fault": "OK"},
        {"board": "GaitExo-FootGRF-4L", "ref": "RT_BRD", "temp_c": 36.2, "fault": "OK"},
        {"board": "GaitExo-CrutchUI-2L", "ref": "RT_BRD", "temp_c": 33.4, "fault": "OK"},
    ]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Per-Board Temperature Sensing & Telemetry Suite")
    parser.add_argument("--demo", action="store_true", help="Run demo thermal aggregation report")
    parser.add_argument("--profile", choices=["exo12dof", "gaitlite_w1"], default="exo12dof")
    parser.add_argument("--out-dir", type=Path, help="Output directory for JSON report and C/C++ headers")
    parser.add_argument("--emit-c", type=Path, help="Write zero-heap C99 board_temp_monitor.h")
    parser.add_argument("--emit-cpp", type=Path, help="Write zero-heap C++20 board_temp_monitor.hpp")
    args = parser.parse_args(argv)

    if args.emit_c:
        emit_c99_header(args.emit_c)
    if args.emit_cpp:
        emit_cpp20_header(args.emit_cpp)

    report = {
        "boards_covered": len(BOARD_TEMP_ARCHITECTURE),
        "profile": args.profile,
        "tmp117_skin_alert": encode_i2c_alert_registers(41.0, 39.5, sensor="TMP117"),
        "tmp1075_hub_alert": encode_i2c_alert_registers(85.0, 70.0, sensor="TMP1075"),
        "telemetry_demo": aggregate_robot_thermal_telemetry(
            build_demo_readings(args.profile), profile=args.profile
        ),
        "architecture": {k: BOARD_TEMP_ARCHITECTURE[k] for k in PROFILE_BOARDS[args.profile]},
    }

    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "board_temp_telemetry_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        emit_c99_header(args.out_dir / "board_temp_monitor.h")
        emit_cpp20_header(args.out_dir / "board_temp_monitor.hpp")

    if args.demo or (not args.emit_c and not args.emit_cpp):
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
