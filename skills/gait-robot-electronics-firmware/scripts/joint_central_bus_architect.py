#!/usr/bin/env python3
"""2-Tier Joint-to-Central Sensor/Actuator Bus Architect & Physical Distance Linter.

Pure Python 3 standard library only — zero external dependencies.

Enforces first-class physical distance, bus capacitance (I2C <= 400 pF),
moving-joint EMI/differential signaling, termination, real-time utilization
(<= 50%), watchdog latency (<= 10 ms), and CAN-FD ID / EtherCAT slot checks.

Exports 5 synchronized files:
  1. joint_bus_architecture.json
  2. gait_joint_bus_protocol.h   (strict ISO C99, zero-heap, central aggregator)
  3. canfd_id_and_pdo_map.csv
  4. joint_bus_topology.mmd
  5. JOINT_SENSOR_BUS_SPEC.md
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import canfd_bus_budget as cbb  # noqa: E402

SKILL_VERSION = "1.38.0"

PROTOCOL_LIMITS: dict[str, dict[str, Any]] = {
    "i2c": {
        "label": "I2C (Open-Drain Single-Ended)",
        "safe_max_m": 0.10,
        "hard_max_m": 0.25,
        "max_bus_pf": 400.0,
        "cable_pf_per_m": 100.0,
        "node_pf": 10.0,
        "moving_joint_ok": False,
        "termination_ohm": None,
        "realtime_control_allowed": False,
        "typical_use": "Same-PCB only (BMM350 mag, EEPROM, board temp sensor)",
        "upgrade_to": "rs422_biss / can_fd / ethercat",
    },
    "spi": {
        "label": "SPI (3.3 V Push-Pull Single-Ended, 10–20 MHz)",
        "safe_max_m": 0.12,
        "hard_max_m": 0.20,
        "moving_joint_ok": False,
        "termination_ohm": None,
        "realtime_control_allowed": True,  # local PCB only
        "typical_use": "Same-PCB / inside actuator pod (AS5047P, ICM-42688-P DMA)",
        "upgrade_to": "rs422_biss / can_fd / ethercat",
    },
    "uart_ttl": {
        "label": "UART TTL (3.3 V Single-Ended)",
        "safe_max_m_hi_baud": 0.30,  # >= 1 Mbps
        "safe_max_m_lo_baud": 0.50,  # <= 115.2 kbps
        "moving_joint_ok": False,
        "termination_ohm": None,
        "realtime_control_allowed": False,
        "typical_use": "Same-enclosure board-to-board (PelvicHub <-> nRF54L15/ESP32-C5)",
        "upgrade_to": "rs422_biss / can_fd",
    },
    "analog_raw": {
        "label": "Analog Raw (mV Bridge / Sensor)",
        "safe_max_m": 0.15,
        "moving_joint_ok": False,
        "termination_ohm": None,
        "realtime_control_allowed": False,
        "typical_use": "Digitize locally on FootGRF / JointRing / Type-BF sEMG AFE",
        "upgrade_to": "can_fd / ethercat (after local INA + ADC)",
    },
    "rs422_biss": {
        "label": "RS-422 / BiSS-C (Differential 120 ohm Twisted Pair)",
        "safe_max_m": 10.0,
        "moving_joint_ok": True,
        "termination_ohm": 120,
        "realtime_control_allowed": True,
        "typical_use": "Off-board encoders (BiSS-C), FootGRF link, CrutchUI",
        "upgrade_to": "can_fd / ethercat",
    },
    "can_fd": {
        "label": "CAN-FD (1/5 Mbps Differential 120 ohm)",
        "safe_max_m": 10.0,
        "moving_joint_ok": True,
        "termination_ohm": 120,
        "realtime_control_allowed": True,
        "typical_use": "2–6 DOF joint-to-central backbone (dual L/R split for 4–6 DOF)",
        "upgrade_to": "ethercat",
    },
    "ethercat": {
        "label": "EtherCAT (100BASE-TX Transformer-Isolated 100 ohm)",
        "safe_max_m": 100.0,
        "moving_joint_ok": True,
        "termination_ohm": 100,
        "realtime_control_allowed": True,
        "typical_use": "6–12+ DOF synchronized backbone (< 1 us Distributed Clocks)",
        "upgrade_to": "N/A",
    },
    "ble_wifi": {
        "label": "BLE / Wi-Fi (2.4 / 5 GHz RF)",
        "safe_max_m": 10.0,
        "moving_joint_ok": True,
        "termination_ohm": None,
        "realtime_control_allowed": False,
        "typical_use": "Layer-2 mobile UX, telemetry & signed OTA ONLY",
        "upgrade_to": "can_fd / ethercat (never use RF in 1 kHz torque loop)",
    },
}


def build_joint_bus_architecture(profile: str = "incomplete_qdd_6dof") -> dict[str, Any]:
    if profile == "lightweight_hip_2dof":
        joints = [("L_HIP", 1, 0), ("R_HIP", 2, 0)]
        sensors = [("L_FOOT_IMU", 1, 0), ("R_FOOT_IMU", 2, 0)]
        backbone = "can_fd"
        num_buses = 1
        budget = cbb.compute_canfd_budget(num_actuators=2, num_sensor_nodes=2, sensor_bytes=20, num_buses=1)
        term_ohm = 120
        wdog_ms = 8.0
        sci_hold = False
        links = [
            {"id": "L1", "src": "AS5047P_ENC", "dst": "HIP_MCU", "protocol": "spi", "length_m": 0.04, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": True},
            {"id": "L2", "src": "BMM350_MAG", "dst": "HIP_MCU", "protocol": "i2c", "length_m": 0.03, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": False},
            {"id": "L3", "src": "HIP_DRIVERS", "dst": "WAIST_HUB", "protocol": "can_fd", "length_m": 0.35, "crosses_moving_joint": True, "nodes": 3, "tier": 2, "termination_ohm": 120, "realtime": True},
            {"id": "L4", "src": "FOOT_IMU_NODES", "dst": "WAIST_HUB", "protocol": "can_fd", "length_m": 0.95, "crosses_moving_joint": True, "nodes": 3, "tier": 2, "termination_ohm": 120, "realtime": True},
            {"id": "L5", "src": "WAIST_HUB", "dst": "NRF54L15_BLE", "protocol": "uart_ttl", "length_m": 0.08, "baud_bps": 1_000_000, "crosses_moving_joint": False, "nodes": 2, "tier": 3, "termination_ohm": None, "realtime": False},
        ]
    elif profile == "incomplete_qdd_6dof":
        joints = [
            ("L_HIP", 1, 0), ("L_KNEE", 2, 0), ("L_ANKLE", 3, 0),
            ("R_HIP", 4, 1), ("R_KNEE", 5, 1), ("R_ANKLE", 6, 1),
        ]
        sensors = [("L_FOOT_GRF", 7, 0), ("R_FOOT_GRF", 8, 1)]
        backbone = "ethercat"
        num_buses = 1
        budget = cbb.compute_ethercat_budget(num_actuators=6, num_sensor_nodes=2)
        term_ohm = 100
        wdog_ms = 8.0
        sci_hold = False
        links = [
            {"id": "L1", "src": "ICM42688_ENC", "dst": "JOINTRING_MCU", "protocol": "spi", "length_m": 0.05, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": True},
            {"id": "L2", "src": "BMM350_MAG", "dst": "JOINTRING_MCU", "protocol": "i2c", "length_m": 0.03, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": False},
            {"id": "L3", "src": "FOOT_LOADCELL", "dst": "FOOTGRF_MCU", "protocol": "analog_raw", "length_m": 0.06, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": False},
            {"id": "L4", "src": "FOOTGRF_MCU", "dst": "ANKLE_NODE", "protocol": "rs422_biss", "length_m": 0.42, "crosses_moving_joint": True, "nodes": 2, "tier": 2, "termination_ohm": 120, "realtime": True},
            {"id": "L5", "src": "LEFT_LEG_ECAT", "dst": "PELVIC_HUB", "protocol": "ethercat", "length_m": 1.15, "crosses_moving_joint": True, "nodes": 5, "tier": 2, "termination_ohm": 100, "realtime": True},
            {"id": "L6", "src": "RIGHT_LEG_ECAT", "dst": "PELVIC_HUB", "protocol": "ethercat", "length_m": 1.15, "crosses_moving_joint": True, "nodes": 5, "tier": 2, "termination_ohm": 100, "realtime": True},
            {"id": "L7", "src": "PELVIC_HUB", "dst": "NRF54L15_BLE", "protocol": "uart_ttl", "length_m": 0.10, "baud_bps": 1_000_000, "crosses_moving_joint": False, "nodes": 2, "tier": 3, "termination_ohm": None, "realtime": False},
        ]
    elif profile == "complete_sci_12dof":
        joints = [
            ("L_HIP_YAW", 1, 0), ("L_HIP_ROLL", 2, 0), ("L_HIP_PITCH", 3, 0),
            ("L_KNEE", 4, 0), ("L_ANKLE_PITCH", 5, 0), ("L_ANKLE_ROLL", 6, 0),
            ("R_HIP_YAW", 7, 1), ("R_HIP_ROLL", 8, 1), ("R_HIP_PITCH", 9, 1),
            ("R_KNEE", 10, 1), ("R_ANKLE_PITCH", 11, 1), ("R_ANKLE_ROLL", 12, 1),
        ]
        sensors = [("L_FOOT_GRF", 13, 0), ("R_FOOT_GRF", 14, 1), ("CRUTCH_UI", 15, 0)]
        backbone = "ethercat"
        num_buses = 1
        budget = cbb.compute_ethercat_budget(num_actuators=12, num_sensor_nodes=3)
        term_ohm = 100
        wdog_ms = 6.0
        sci_hold = True
        links = [
            {"id": "L1", "src": "ICM42688_ENC", "dst": "JOINTRING_MCU", "protocol": "spi", "length_m": 0.04, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": True},
            {"id": "L2", "src": "BMM350_MAG", "dst": "JOINTRING_MCU", "protocol": "i2c", "length_m": 0.03, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": False},
            {"id": "L3", "src": "FOOT_LOADCELL", "dst": "FOOTGRF_MCU", "protocol": "analog_raw", "length_m": 0.05, "crosses_moving_joint": False, "nodes": 2, "tier": 1, "termination_ohm": None, "realtime": False},
            {"id": "L4", "src": "ECAT_DAISY_CHAIN", "dst": "PELVIC_HUB", "protocol": "ethercat", "length_m": 2.40, "crosses_moving_joint": True, "nodes": 16, "tier": 2, "termination_ohm": 100, "realtime": True},
            {"id": "L5", "src": "PELVIC_HUB", "dst": "ESP32C5_BLE_WIFI", "protocol": "uart_ttl", "length_m": 0.10, "baud_bps": 1_000_000, "crosses_moving_joint": False, "nodes": 2, "tier": 3, "termination_ohm": None, "realtime": False},
            {"id": "L6", "src": "DUAL_NC_ESTOP", "dst": "ALL_GATE_STO", "protocol": "rs422_biss", "length_m": 1.60, "crosses_moving_joint": True, "nodes": 2, "tier": 0, "termination_ohm": 120, "realtime": True, "note": "Hardwired safety STO overlay"},
        ]
    else:
        raise ValueError(f"Unknown profile: {profile}")

    node_map: list[dict[str, Any]] = []
    if backbone == "can_fd":
        node_map.append({"bus": 0, "role": "SYNC_BROADCAST", "node": "HOST_SYNC", "id": "0x080", "bytes": 0, "dir": "Tx"})
        if num_buses > 1:
            node_map.append({"bus": 1, "role": "SYNC_BROADCAST", "node": "HOST_SYNC", "id": "0x080", "bytes": 0, "dir": "Tx"})
        for name, nid, bus in joints:
            node_map.append({"bus": bus, "role": "JOINT_CMD", "node": name, "id": f"0x{0x100 + nid:03X}", "bytes": 16, "dir": "Tx"})
            node_map.append({"bus": bus, "role": "JOINT_FB", "node": name, "id": f"0x{0x200 + nid:03X}", "bytes": 24, "dir": "Rx"})
        for name, nid, bus in sensors:
            node_map.append({"bus": bus, "role": "FOOT_GRF", "node": name, "id": f"0x{0x300 + nid:03X}", "bytes": 20, "dir": "Rx"})
    else:
        for name, nid, bus in joints:
            node_map.append({"bus": bus, "role": "ECAT_JOINT_PDO", "node": name, "id": f"SLAVE_{nid:02d}_Rx0x1600_Tx0x1A00", "bytes": 40, "dir": "Bi"})
        for name, nid, bus in sensors:
            node_map.append({"bus": bus, "role": "ECAT_SENSOR_PDO", "node": name, "id": f"SLAVE_{nid:02d}_Tx0x1A00", "bytes": 32, "dir": "Rx"})

    return {
        "skill_version": SKILL_VERSION,
        "profile": profile,
        "backbone": backbone,
        "num_buses": num_buses,
        "termination_ohm": term_ohm,
        "watchdog_timeout_ms": wdog_ms,
        "sci_safe_hold": sci_hold,
        "num_joints": len(joints),
        "num_sensors": len(sensors),
        "budget": budget,
        "links": links,
        "node_map": node_map,
    }


def audit_bus_topology(arch: dict[str, Any]) -> dict[str, Any]:
    """7-Rule physical cable distance, I2C capacitance, EMI, termination & bus linter."""
    violations: list[dict[str, str]] = []

    for lk in arch["links"]:
        proto = lk["protocol"]
        if proto not in PROTOCOL_LIMITS:
            violations.append({"rule": "UNKNOWN_PROTOCOL", "link": lk["id"], "msg": f"Unknown protocol '{proto}'"})
            continue
        lim = PROTOCOL_LIMITS[proto]
        length_m = float(lk["length_m"])
        nodes = int(lk.get("nodes", 2))

        # Rule 1: PROTOCOL_DISTANCE_EXCEEDED (+ I2C 400 pF capacitance)
        if proto == "uart_ttl":
            baud = int(lk.get("baud_bps", 1_000_000))
            max_m = lim["safe_max_m_hi_baud"] if baud >= 1_000_000 else lim["safe_max_m_lo_baud"]
            if length_m > max_m:
                violations.append({
                    "rule": "PROTOCOL_DISTANCE_EXCEEDED", "link": lk["id"],
                    "msg": f"UART TTL {length_m:.2f} m > {max_m:.2f} m safe limit @ {baud} bps; upgrade to RS-422/CAN-FD.",
                })
        else:
            if length_m > float(lim["safe_max_m"]):
                violations.append({
                    "rule": "PROTOCOL_DISTANCE_EXCEEDED", "link": lk["id"],
                    "msg": f"{proto} {length_m:.2f} m > {lim['safe_max_m']:.2f} m safe limit; upgrade to {lim['upgrade_to']}.",
                })
        if proto == "i2c":
            c_bus_pf = length_m * lim["cable_pf_per_m"] + nodes * lim["node_pf"]
            if c_bus_pf > lim["max_bus_pf"]:
                violations.append({
                    "rule": "PROTOCOL_DISTANCE_EXCEEDED", "link": lk["id"],
                    "msg": f"I2C estimated bus capacitance {c_bus_pf:.0f} pF > {lim['max_bus_pf']:.0f} pF limit.",
                })

        # Rule 2: SINGLE_ENDED_CROSSING_MOVING_JOINT
        if lk.get("crosses_moving_joint", False) and not lim["moving_joint_ok"]:
            violations.append({
                "rule": "SINGLE_ENDED_CROSSING_MOVING_JOINT", "link": lk["id"],
                "msg": f"Single-ended '{proto}' crosses a moving joint; use {lim['upgrade_to']}.",
            })

        # Rule 4: MISSING_TERMINATION
        req_term = lim["termination_ohm"]
        if req_term is not None and lk.get("termination_ohm") != req_term:
            violations.append({
                "rule": "MISSING_TERMINATION", "link": lk["id"],
                "msg": f"{proto} requires {req_term} ohm termination, got {lk.get('termination_ohm')}.",
            })

        # Rule 5: RF_IN_REALTIME_LOOP
        if lk.get("realtime", False) and not lim["realtime_control_allowed"]:
            violations.append({
                "rule": "RF_IN_REALTIME_LOOP", "link": lk["id"],
                "msg": f"Protocol '{proto}' is forbidden in 1 kHz real-time joint/sensor control.",
            })

    # Rule 3: BUS_UTILIZATION_OVER_50PCT
    util = float(arch["budget"]["utilization_pct"])
    if util > 50.0:
        violations.append({
            "rule": "BUS_UTILIZATION_OVER_50PCT", "link": "BACKBONE",
            "msg": f"Bus utilization {util:.2f}% > 50.0% ceiling; split into dual buses or upgrade to EtherCAT.",
        })

    # Rule 6: WATCHDOG_TOO_SLOW
    wdog_ms = float(arch["watchdog_timeout_ms"])
    if wdog_ms > 10.0:
        violations.append({
            "rule": "WATCHDOG_TOO_SLOW", "link": "ALL_JOINTS",
            "msg": f"Joint local watchdog {wdog_ms:.1f} ms > 10.0 ms limit (target 5–8 ms).",
        })

    # Rule 7: ID_COLLISION (unique per bus)
    seen_ids: set[tuple[int, str]] = set()
    for entry in arch["node_map"]:
        key = (int(entry["bus"]), str(entry["id"]).upper())
        if key in seen_ids:
            violations.append({
                "rule": "ID_COLLISION", "link": entry["node"],
                "msg": f"Duplicate ID {entry['id']} on bus {entry['bus']}.",
            })
        seen_ids.add(key)

    return {"ok": len(violations) == 0, "violation_count": len(violations), "violations": violations}


def _render_c99_bus_header(arch: dict[str, Any]) -> str:
    sci_flag = 1 if arch["sci_safe_hold"] else 0
    return f"""#ifndef GAIT_JOINT_BUS_PROTOCOL_H
#define GAIT_JOINT_BUS_PROTOCOL_H

/* Auto-generated zero-heap ISO C99 2-tier joint-to-central bus codec & aggregator.
 * Profile: {arch["profile"]} | Backbone: {arch["backbone"]} | WDog: {int(arch["watchdog_timeout_ms"])} ms
 */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {{
#endif

#define GAIT_BUS_MAX_JOINTS           12U
#define GAIT_BUS_MAX_FEET             2U
#define GAIT_BUS_CMD_LEN              16U
#define GAIT_BUS_FB_LEN               24U
#define GAIT_BUS_FOOT_LEN             20U
#define GAIT_BUS_WDG_TIMEOUT_MS       {int(arch["watchdog_timeout_ms"])}U
#define GAIT_BUS_SCI_SAFE_HOLD        {sci_flag}U

typedef enum {{
    GAIT_JMODE_IDLE             = 0U,
    GAIT_JMODE_IMPEDANCE        = 1U,
    GAIT_JMODE_TORQUE           = 2U,
    GAIT_JMODE_SAFE_HOLD        = 3U,
    GAIT_JMODE_COMPLIANT_REL    = 4U
}} gait_joint_mode_t;

typedef struct {{
    uint8_t  mode;
    uint8_t  seq;
    uint16_t kp_q8_8;
    uint16_t kd_q8_8;
    int32_t  q_ref_mrad;
    int32_t  tau_ff_mnm;
}} gait_joint_cmd_t;

typedef struct {{
    uint16_t status_flags;
    uint8_t  seq_echo;
    int8_t   temp_c;
    int32_t  q_mrad;
    int32_t  qd_mrad_s;
    int32_t  tau_mnm;
    uint16_t v_bus_mv;
    int16_t  imu_pitch_ddeg;
    uint16_t reserved;
}} gait_joint_fb_t;

typedef struct {{
    uint8_t  foot_id;
    uint8_t  seq;
    uint8_t  contact_flags;
    uint8_t  temp_c;
    uint16_t heel_n;
    uint16_t midfoot_n;
    uint16_t forefoot_n;
    int16_t  cop_x_mm;
    int16_t  cop_y_mm;
    int16_t  imu_pitch_ddeg;
    uint16_t reserved;
}} gait_foot_grf_t;

typedef struct {{
    gait_joint_fb_t joints[GAIT_BUS_MAX_JOINTS];
    uint32_t        joint_last_ms[GAIT_BUS_MAX_JOINTS];
    uint8_t         joint_last_seq[GAIT_BUS_MAX_JOINTS];
    uint8_t         joint_seen[GAIT_BUS_MAX_JOINTS];
    gait_foot_grf_t feet[GAIT_BUS_MAX_FEET];
    uint32_t        foot_last_ms[GAIT_BUS_MAX_FEET];
    uint8_t         foot_seen[GAIT_BUS_MAX_FEET];
    uint32_t        seq_gap_count;
}} gait_central_aggregator_t;

static inline uint16_t gait_bus_crc16_ccitt(const uint8_t *data, uint32_t len) {{
    uint16_t crc = 0xFFFFU;
    uint32_t i = 0U;
    if (data == (const uint8_t *)0) {{ return 0U; }}
    for (i = 0U; i < len; ++i) {{
        uint8_t b = 0U;
        crc ^= (uint16_t)((uint16_t)data[i] << 8U);
        for (b = 0U; b < 8U; ++b) {{
            crc = ((crc & 0x8000U) != 0U) ? (uint16_t)((crc << 1U) ^ 0x1021U) : (uint16_t)(crc << 1U);
        }}
    }}
    return crc;
}}

static inline void _gait_put_u16(uint8_t *p, uint16_t v) {{ p[0] = (uint8_t)(v & 0xFFU); p[1] = (uint8_t)((v >> 8U) & 0xFFU); }}
static inline uint16_t _gait_get_u16(const uint8_t *p) {{ return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8U)); }}
static inline void _gait_put_u32(uint8_t *p, uint32_t v) {{
    p[0] = (uint8_t)(v & 0xFFU); p[1] = (uint8_t)((v >> 8U) & 0xFFU);
    p[2] = (uint8_t)((v >> 16U) & 0xFFU); p[3] = (uint8_t)((v >> 24U) & 0xFFU);
}}
static inline uint32_t _gait_get_u32(const uint8_t *p) {{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8U) | ((uint32_t)p[2] << 16U) | ((uint32_t)p[3] << 24U);
}}

static inline int gait_joint_cmd_encode(const gait_joint_cmd_t *c, uint8_t out[GAIT_BUS_CMD_LEN]) {{
    if (c == (const gait_joint_cmd_t *)0 || out == (uint8_t *)0) {{ return -1; }}
    out[0] = c->mode; out[1] = c->seq;
    _gait_put_u16(&out[2], c->kp_q8_8);
    _gait_put_u16(&out[4], c->kd_q8_8);
    _gait_put_u32(&out[6], (uint32_t)c->q_ref_mrad);
    _gait_put_u32(&out[10], (uint32_t)c->tau_ff_mnm);
    _gait_put_u16(&out[14], gait_bus_crc16_ccitt(out, 14U));
    return (int)GAIT_BUS_CMD_LEN;
}}

static inline int gait_joint_cmd_decode(const uint8_t in[GAIT_BUS_CMD_LEN], gait_joint_cmd_t *c) {{
    if (in == (const uint8_t *)0 || c == (gait_joint_cmd_t *)0) {{ return -1; }}
    if (_gait_get_u16(&in[14]) != gait_bus_crc16_ccitt(in, 14U)) {{ return -2; }}
    c->mode = in[0]; c->seq = in[1];
    c->kp_q8_8 = _gait_get_u16(&in[2]);
    c->kd_q8_8 = _gait_get_u16(&in[4]);
    c->q_ref_mrad = (int32_t)_gait_get_u32(&in[6]);
    c->tau_ff_mnm = (int32_t)_gait_get_u32(&in[10]);
    return 0;
}}

static inline int gait_joint_fb_encode(const gait_joint_fb_t *f, uint8_t out[GAIT_BUS_FB_LEN]) {{
    if (f == (const gait_joint_fb_t *)0 || out == (uint8_t *)0) {{ return -1; }}
    _gait_put_u16(&out[0], f->status_flags);
    out[2] = f->seq_echo; out[3] = (uint8_t)f->temp_c;
    _gait_put_u32(&out[4], (uint32_t)f->q_mrad);
    _gait_put_u32(&out[8], (uint32_t)f->qd_mrad_s);
    _gait_put_u32(&out[12], (uint32_t)f->tau_mnm);
    _gait_put_u16(&out[16], f->v_bus_mv);
    _gait_put_u16(&out[18], (uint16_t)f->imu_pitch_ddeg);
    _gait_put_u16(&out[20], f->reserved);
    _gait_put_u16(&out[22], gait_bus_crc16_ccitt(out, 22U));
    return (int)GAIT_BUS_FB_LEN;
}}

static inline int gait_joint_fb_decode(const uint8_t in[GAIT_BUS_FB_LEN], gait_joint_fb_t *f) {{
    if (in == (const uint8_t *)0 || f == (gait_joint_fb_t *)0) {{ return -1; }}
    if (_gait_get_u16(&in[22]) != gait_bus_crc16_ccitt(in, 22U)) {{ return -2; }}
    f->status_flags = _gait_get_u16(&in[0]);
    f->seq_echo = in[2]; f->temp_c = (int8_t)in[3];
    f->q_mrad = (int32_t)_gait_get_u32(&in[4]);
    f->qd_mrad_s = (int32_t)_gait_get_u32(&in[8]);
    f->tau_mnm = (int32_t)_gait_get_u32(&in[12]);
    f->v_bus_mv = _gait_get_u16(&in[16]);
    f->imu_pitch_ddeg = (int16_t)_gait_get_u16(&in[18]);
    f->reserved = _gait_get_u16(&in[20]);
    return 0;
}}

static inline int gait_foot_grf_encode(const gait_foot_grf_t *g, uint8_t out[GAIT_BUS_FOOT_LEN]) {{
    if (g == (const gait_foot_grf_t *)0 || out == (uint8_t *)0) {{ return -1; }}
    out[0] = g->foot_id; out[1] = g->seq; out[2] = g->contact_flags; out[3] = g->temp_c;
    _gait_put_u16(&out[4], g->heel_n);
    _gait_put_u16(&out[6], g->midfoot_n);
    _gait_put_u16(&out[8], g->forefoot_n);
    _gait_put_u16(&out[10], (uint16_t)g->cop_x_mm);
    _gait_put_u16(&out[12], (uint16_t)g->cop_y_mm);
    _gait_put_u16(&out[14], (uint16_t)g->imu_pitch_ddeg);
    _gait_put_u16(&out[16], g->reserved);
    _gait_put_u16(&out[18], gait_bus_crc16_ccitt(out, 18U));
    return (int)GAIT_BUS_FOOT_LEN;
}}

static inline int gait_foot_grf_decode(const uint8_t in[GAIT_BUS_FOOT_LEN], gait_foot_grf_t *g) {{
    if (in == (const uint8_t *)0 || g == (gait_foot_grf_t *)0) {{ return -1; }}
    if (_gait_get_u16(&in[18]) != gait_bus_crc16_ccitt(in, 18U)) {{ return -2; }}
    g->foot_id = in[0]; g->seq = in[1]; g->contact_flags = in[2]; g->temp_c = in[3];
    g->heel_n = _gait_get_u16(&in[4]);
    g->midfoot_n = _gait_get_u16(&in[6]);
    g->forefoot_n = _gait_get_u16(&in[8]);
    g->cop_x_mm = (int16_t)_gait_get_u16(&in[10]);
    g->cop_y_mm = (int16_t)_gait_get_u16(&in[12]);
    g->imu_pitch_ddeg = (int16_t)_gait_get_u16(&in[14]);
    g->reserved = _gait_get_u16(&in[16]);
    return 0;
}}

static inline gait_joint_mode_t gait_joint_local_watchdog_step(
    uint32_t last_host_ms, uint32_t now_ms, gait_joint_mode_t active_mode, uint8_t sci_safe_hold
) {{
    if ((uint32_t)(now_ms - last_host_ms) > GAIT_BUS_WDG_TIMEOUT_MS) {{
        return (sci_safe_hold != 0U) ? GAIT_JMODE_SAFE_HOLD : GAIT_JMODE_COMPLIANT_REL;
    }}
    return active_mode;
}}

static inline int gait_central_ingest_joint_fb(
    gait_central_aggregator_t *agg, uint8_t joint_idx, const uint8_t frame[GAIT_BUS_FB_LEN], uint32_t now_ms
) {{
    gait_joint_fb_t fb;
    if (agg == (gait_central_aggregator_t *)0 || joint_idx >= GAIT_BUS_MAX_JOINTS) {{ return -1; }}
    if (gait_joint_fb_decode(frame, &fb) != 0) {{ return -2; }}
    if (agg->joint_seen[joint_idx] != 0U) {{
        uint8_t exp_seq = (uint8_t)(agg->joint_last_seq[joint_idx] + 1U);
        if (fb.seq_echo != exp_seq) {{ agg->seq_gap_count += 1U; }}
    }}
    agg->joints[joint_idx] = fb;
    agg->joint_last_ms[joint_idx] = now_ms;
    agg->joint_last_seq[joint_idx] = fb.seq_echo;
    agg->joint_seen[joint_idx] = 1U;
    return 0;
}}

static inline int gait_central_ingest_foot_grf(
    gait_central_aggregator_t *agg, const uint8_t frame[GAIT_BUS_FOOT_LEN], uint32_t now_ms
) {{
    gait_foot_grf_t grf;
    if (agg == (gait_central_aggregator_t *)0) {{ return -1; }}
    if (gait_foot_grf_decode(frame, &grf) != 0) {{ return -2; }}
    if (grf.foot_id >= GAIT_BUS_MAX_FEET) {{ return -3; }}
    agg->feet[grf.foot_id] = grf;
    agg->foot_last_ms[grf.foot_id] = now_ms;
    agg->foot_seen[grf.foot_id] = 1U;
    return 0;
}}

static inline int gait_central_all_nodes_fresh(
    const gait_central_aggregator_t *agg, uint8_t n_joints, uint8_t n_feet, uint32_t now_ms
) {{
    uint8_t i = 0U;
    if (agg == (const gait_central_aggregator_t *)0) {{ return 0; }}
    for (i = 0U; i < n_joints && i < GAIT_BUS_MAX_JOINTS; ++i) {{
        if (agg->joint_seen[i] == 0U || (uint32_t)(now_ms - agg->joint_last_ms[i]) > GAIT_BUS_WDG_TIMEOUT_MS) {{
            return 0;
        }}
    }}
    for (i = 0U; i < n_feet && i < GAIT_BUS_MAX_FEET; ++i) {{
        if (agg->foot_seen[i] == 0U || (uint32_t)(now_ms - agg->foot_last_ms[i]) > GAIT_BUS_WDG_TIMEOUT_MS) {{
            return 0;
        }}
    }}
    return 1;
}}

#ifdef __cplusplus
}}
#endif

#endif /* GAIT_JOINT_BUS_PROTOCOL_H */
"""


def _render_mermaid(arch: dict[str, Any]) -> str:
    lines = ["flowchart LR"]
    for lk in arch["links"]:
        dist = f"{lk['length_m']:.2f} m"
        jtag = " [MOVING JOINT]" if lk.get("crosses_moving_joint") else ""
        lines.append(f'  {lk["src"]} -- "{lk["protocol"].upper()} · {dist}{jtag}" --> {lk["dst"]}')
    return "\n".join(lines) + "\n"


def _render_spec_md(arch: dict[str, Any], audit: dict[str, Any]) -> str:
    lines = [
        f"# Joint-to-Central Sensor Bus Specification (`{arch['profile']}`)",
        "",
        f"- **Backbone:** `{arch['backbone']}` (`num_buses={arch['num_buses']}`, term `{arch['termination_ohm']} Ω`, util `{arch['budget']['utilization_pct']}%`)",
        f"- **Joint Local Watchdog:** `{arch['watchdog_timeout_ms']} ms` (`SCI safe-hold: {arch['sci_safe_hold']}`)",
        f"- **7-Rule Linter:** `ok={audit['ok']}` (`violations={audit['violation_count']}`)",
        "",
        "## Links & Physical Distance Verification",
        "",
        "| ID | Src | Dst | Protocol | Length (m) | Moving Joint | Term (Ω) | Tier |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for lk in arch["links"]:
        lines.append(
            f"| `{lk['id']}` | `{lk['src']}` | `{lk['dst']}` | `{lk['protocol']}` | `{lk['length_m']:.2f}` | `{lk.get('crosses_moving_joint', False)}` | `{lk.get('termination_ohm')}` | `{lk['tier']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def export_joint_bus_architecture(out_dir: str | Path, profile: str = "incomplete_qdd_6dof") -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    arch = build_joint_bus_architecture(profile=profile)
    audit = audit_bus_topology(arch)

    (out / "joint_bus_architecture.json").write_text(json.dumps({"arch": arch, "audit": audit}, indent=2), encoding="utf-8")
    (out / "gait_joint_bus_protocol.h").write_text(_render_c99_bus_header(arch), encoding="utf-8")
    (out / "joint_bus_topology.mmd").write_text(_render_mermaid(arch), encoding="utf-8")
    (out / "JOINT_SENSOR_BUS_SPEC.md").write_text(_render_spec_md(arch, audit), encoding="utf-8")

    with (out / "canfd_id_and_pdo_map.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Bus", "Role", "Node", "ID_or_PDO", "Bytes", "Dir"])
        for row in arch["node_map"]:
            w.writerow([row["bus"], row["role"], row["node"], row["id"], row["bytes"], row["dir"]])

    return {
        "profile": profile,
        "backbone": arch["backbone"],
        "utilization_pct": arch["budget"]["utilization_pct"],
        "audit_ok": audit["ok"],
        "file_count": 5,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="2-tier joint-to-central sensor bus architect & distance linter.")
    ap.add_argument("--profile", choices=["lightweight_hip_2dof", "incomplete_qdd_6dof", "complete_sci_12dof"], default="incomplete_qdd_6dof")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(export_joint_bus_architecture(args.out_dir, profile=args.profile), indent=2))


if __name__ == "__main__":
    main()
