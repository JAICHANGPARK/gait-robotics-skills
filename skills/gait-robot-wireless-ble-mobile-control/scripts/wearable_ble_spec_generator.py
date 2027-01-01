#!/usr/bin/env python3
"""Wearable Gait-Robot BLE GATT Specification, UUID Registry & Multi-Platform Codegen.

Pure Python 3 standard library only — zero external dependencies.

Single source of truth for wearable exoskeleton BLE profiles across:
  - Nordic nRF54L15 / nRF5340 / nRF52840 (Zephyr RTOS / nRF Connect SDK)
  - Espressif ESP32-C5 / ESP32-C6 / ESP32-S3 (ESP-IDF v5.x + NimBLE)
  - Flutter (`flutter_blue_plus`), iOS (`CoreBluetooth`), Android (`BluetoothGatt`)

100% backward-compatible superset of Skill #16 (`gait-robot-wireless-ble-mobile-control`)
and Skill #20 (`gait-robot-esp32-nrf-firmware`) UUIDs (`7a40xxxx-5b1e-4c9a-9f10-000000000001`).

Exports 6 synchronized artifacts:
  1. wearable_ble_gatt_spec.md
  2. wearable_ble_gatt_spec.json
  3. gait_ble_uuids.h     (ISO C99 — Zephyr BT_UUID_128_ENCODE + NimBLE BLE_UUID128_DECLARE)
  4. gait_ble_uuids.dart  (Flutter flutter_blue_plus)
  5. GaitBleUuids.swift   (iOS CoreBluetooth CBUUID)
  6. GaitBleUuids.kt      (Android BLE UUID.fromString)
"""

from __future__ import annotations

import argparse
import json
import re
import uuid
from pathlib import Path
from typing import Any

SPEC_VERSION = "1.37.0"

# Preserved Skill #16 / #20 baseline UUIDs (must ALWAYS remain present)
BASELINE_UUIDS = {
    "0x180F", "0x2A19", "0x180A", "0x2A26",
    "7a400001-5b1e-4c9a-9f10-000000000001",
    "7a400002-5b1e-4c9a-9f10-000000000001",
    "7a400003-5b1e-4c9a-9f10-000000000001",
    "7a400004-5b1e-4c9a-9f10-000000000001",
    "7a400101-5b1e-4c9a-9f10-000000000001",
    "7a400102-5b1e-4c9a-9f10-000000000001",
    "7a400103-5b1e-4c9a-9f10-000000000001",
    "7a400201-5b1e-4c9a-9f10-000000000001",
    "7a400202-5b1e-4c9a-9f10-000000000001",
}

PROFILES: dict[str, dict[str, Any]] = {
    "complete_sci_12dof": {
        "label": "GaitExo-SCI12 (12-DOF Complete SCI AIS A/B)",
        "profile_code": 0x01,
        "disconnect_fallback": "SAFE_HOLD_STANCE",
        "device_prefix": "GaitExo-SCI12",
    },
    "incomplete_qdd_6dof": {
        "label": "GaitExo-QDD6 (6-DOF Incomplete SCI / Stroke)",
        "profile_code": 0x02,
        "disconnect_fallback": "COMPLIANT_RAMP_DOWN",
        "device_prefix": "GaitExo-QDD6",
    },
    "lightweight_hip_2dof": {
        "label": "GaitLite-H2 (2-DOF Daily Assist Hip Wearable)",
        "profile_code": 0x03,
        "disconnect_fallback": "COMPLIANT_RAMP_DOWN",
        "device_prefix": "GaitLite-H2",
    },
}

FAULT_BITMASK: list[dict[str, Any]] = [
    {"bit": 0, "name": "ESTOP_STO", "hex": "0x0001", "severity": "CRITICAL", "desc": "Hardware E-Stop / STO loop open"},
    {"bit": 1, "name": "DC_BUS_OVP", "hex": "0x0002", "severity": "CRITICAL", "desc": "DC bus over-voltage (regen clamp limit)"},
    {"bit": 2, "name": "DC_BUS_UVP", "hex": "0x0004", "severity": "ERROR", "desc": "DC bus under-voltage brownout"},
    {"bit": 3, "name": "PHASE_OCP", "hex": "0x0008", "severity": "CRITICAL", "desc": "Motor phase over-current trip"},
    {"bit": 4, "name": "SKIN_TEMP_GT_41C", "hex": "0x0010", "severity": "CRITICAL", "desc": "IEC 60601-1 touch surface > 41.0 C"},
    {"bit": 5, "name": "MOSFET_TJ_GT_115C", "hex": "0x0020", "severity": "ERROR", "desc": "Inverter MOSFET junction > 115 C"},
    {"bit": 6, "name": "IMU_DROPOUT", "hex": "0x0040", "severity": "WARNING", "desc": "IMU SPI frame timeout / CRC error"},
    {"bit": 7, "name": "GRF_DROPOUT", "hex": "0x0080", "severity": "WARNING", "desc": "Foot GRF load-cell dropout"},
    {"bit": 8, "name": "ROM_LIMIT_TRIP", "hex": "0x0100", "severity": "ERROR", "desc": "Joint virtual ROM / HOCBF boundary hit"},
    {"bit": 9, "name": "BLE_HB_TIMEOUT", "hex": "0x0200", "severity": "WARNING", "desc": "Mobile app heartbeat > 1500 ms"},
    {"bit": 10, "name": "BATT_LOW_SOC", "hex": "0x0400", "severity": "WARNING", "desc": "Battery state-of-charge <= 15%"},
    {"bit": 11, "name": "MCU_WDT_RESET", "hex": "0x0800", "severity": "ERROR", "desc": "Recent hardware watchdog recovery"},
]

_UUID16_RE = re.compile(r"^0x[0-9A-Fa-f]{4}$")
_UUID128_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def _services_catalog() -> list[dict[str, Any]]:
    return [
        # ---- Standard Bluetooth SIG Services (16-bit) ----
        {
            "id": "GAP_SVC", "name": "Generic Access (GAP)", "uuid": "0x1800", "standard": True,
            "characteristics": [
                {"id": "GAP_DEV_NAME", "name": "Device Name", "uuid": "0x2A00", "props": ["read"], "bytes": 20, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "GAP_APPEARANCE", "name": "Appearance (0x0540 Generic Sensor / Wearable)", "uuid": "0x2A01", "props": ["read"], "bytes": 2, "auth": False, "enc": False, "rate": "on_read", "format": "uint16_le"},
                {"id": "GAP_PPCP", "name": "Peripheral Preferred Conn Params", "uuid": "0x2A04", "props": ["read"], "bytes": 8, "auth": False, "enc": False, "rate": "on_read", "format": "4× uint16_le"},
            ],
        },
        {
            "id": "GATT_SVC", "name": "Generic Attribute (GATT)", "uuid": "0x1801", "standard": True,
            "characteristics": [
                {"id": "GATT_SVC_CHANGED", "name": "Service Changed", "uuid": "0x2A05", "props": ["indicate"], "bytes": 4, "auth": False, "enc": True, "rate": "on_ota", "format": "2× uint16_le"},
                {"id": "GATT_CLIENT_SUP_FEAT", "name": "Client Supported Features (Robust Caching)", "uuid": "0x2B29", "props": ["read", "write"], "bytes": 1, "auth": False, "enc": True, "rate": "on_connect", "format": "bitfield (BT 5.1+)"},
                {"id": "GATT_DB_HASH", "name": "Database Hash (Robust Caching)", "uuid": "0x2B2A", "props": ["read"], "bytes": 16, "auth": False, "enc": False, "rate": "on_connect", "format": "AES-CMAC 128-bit"},
            ],
        },
        {
            "id": "DIS_SVC", "name": "Device Information Service (DIS)", "uuid": "0x180A", "standard": True,
            "characteristics": [
                {"id": "DIS_MFG_NAME", "name": "Manufacturer Name", "uuid": "0x2A29", "props": ["read"], "bytes": 24, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_MODEL_NUM", "name": "Model Number", "uuid": "0x2A24", "props": ["read"], "bytes": 20, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_SERIAL_NUM", "name": "Serial Number", "uuid": "0x2A25", "props": ["read"], "bytes": 20, "auth": False, "enc": True, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_HW_REV", "name": "Hardware Revision", "uuid": "0x2A27", "props": ["read"], "bytes": 12, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_FW_REV", "name": "Firmware Revision", "uuid": "0x2A26", "props": ["read"], "bytes": 16, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_SW_REV", "name": "Software Revision", "uuid": "0x2A28", "props": ["read"], "bytes": 16, "auth": False, "enc": False, "rate": "on_read", "format": "UTF-8"},
                {"id": "DIS_REG_CERT", "name": "IEEE 11073-20601 Regulatory Cert List", "uuid": "0x2A2A", "props": ["read"], "bytes": 24, "auth": False, "enc": False, "rate": "on_read", "format": "bytes"},
                {"id": "DIS_PNP_ID", "name": "PnP ID", "uuid": "0x2A50", "props": ["read"], "bytes": 7, "auth": False, "enc": False, "rate": "on_read", "format": "uint8+3×uint16"},
            ],
        },
        {
            "id": "BAS_SVC", "name": "Battery Service (BAS)", "uuid": "0x180F", "standard": True,
            "characteristics": [
                {"id": "BAS_LEVEL", "name": "Battery Level (%)", "uuid": "0x2A19", "props": ["read", "notify"], "bytes": 1, "auth": False, "enc": False, "rate": "0.2–1 Hz", "format": "uint8 (0..100)"},
                {"id": "BAS_POWER_STATE", "name": "Battery Power State", "uuid": "0x2A1A", "props": ["read", "notify"], "bytes": 1, "auth": False, "enc": False, "rate": "on_change", "format": "bitfield"},
                {"id": "BAS_LEVEL_STATUS", "name": "Battery Level Status", "uuid": "0x2BED", "props": ["read", "notify"], "bytes": 4, "auth": False, "enc": False, "rate": "on_change", "format": "SIG BAS 1.1 bitfield"},
            ],
        },
        {
            "id": "CTS_SVC", "name": "Current Time Service (CTS — Log Timestamp Sync)", "uuid": "0x1805", "standard": True,
            "characteristics": [
                {"id": "CTS_CURRENT_TIME", "name": "Current Time", "uuid": "0x2A2B", "props": ["read", "write", "notify"], "bytes": 10, "auth": False, "enc": True, "rate": "on_connect", "format": "SIG Exact Time 256"},
            ],
        },
        {
            "id": "UDS_SVC", "name": "User Data Service (UDS — Standard Biometrics)", "uuid": "0x181C", "standard": True,
            "characteristics": [
                {"id": "UDS_HEIGHT", "name": "Height", "uuid": "0x2A8E", "props": ["read", "write"], "bytes": 2, "auth": True, "enc": True, "rate": "setup", "format": "uint16 cm"},
                {"id": "UDS_WEIGHT", "name": "Weight", "uuid": "0x2A98", "props": ["read", "write"], "bytes": 2, "auth": True, "enc": True, "rate": "setup", "format": "uint16 0.005 kg"},
            ],
        },
        {
            "id": "PAMS_SVC", "name": "Physical Activity Monitor Service (PAMS)", "uuid": "0x183E", "standard": True,
            "characteristics": [
                {"id": "PAMS_SESSION_DATA", "name": "General Activity Session Data", "uuid": "0x2B40", "props": ["notify"], "bytes": 20, "auth": False, "enc": True, "rate": "1 Hz", "format": "SIG PAMS"},
            ],
        },
        # ---- De-Facto Industry Standard 128-bit Services (Zephyr / MCUboot / Bench UART) ----
        {
            "id": "MCUMGR_SMP_SVC", "name": "MCUmgr SMP OTA Service (Industry Standard)", "uuid": "8d53dc1d-1db7-4cd3-868b-8a527460aa84", "standard": False,
            "characteristics": [
                {"id": "MCUMGR_SMP_CHR", "name": "SMP Characteristic (CBOR DFU/Stats)", "uuid": "da2e7828-fbce-4e01-ae9e-261174997c48", "props": ["write_without_response", "notify"], "bytes": 244, "auth": True, "enc": True, "rate": "ota_stream", "format": "MCUmgr CBOR (Zephyr/MCUboot)"},
            ],
        },
        {
            "id": "NUS_SVC", "name": "Nordic UART Service (NUS — Optional Bench Debug)", "uuid": "6e400001-b5a3-f393-e0a9-e50e24dcca9e", "standard": False,
            "characteristics": [
                {"id": "NUS_RX", "name": "NUS RX (Write to Robot Debug)", "uuid": "6e400002-b5a3-f393-e0a9-e50e24dcca9e", "props": ["write", "write_without_response"], "bytes": 244, "auth": True, "enc": True, "rate": "debug_only", "format": "Disable in clinical release"},
                {"id": "NUS_TX", "name": "NUS TX (Notify from Robot Debug)", "uuid": "6e400003-b5a3-f393-e0a9-e50e24dcca9e", "props": ["notify"], "bytes": 244, "auth": False, "enc": True, "rate": "debug_only", "format": "Disable in clinical release"},
            ],
        },
        {
            "id": "RSC_SVC", "name": "Running Speed & Cadence (RSC — Optional Interop)", "uuid": "0x1814", "standard": True,
            "characteristics": [
                {"id": "RSC_MEAS", "name": "RSC Measurement", "uuid": "0x2A53", "props": ["notify"], "bytes": 10, "auth": False, "enc": False, "rate": "1–2 Hz", "format": "SIG RSC"},
                {"id": "RSC_FEAT", "name": "RSC Feature", "uuid": "0x2A54", "props": ["read"], "bytes": 2, "auth": False, "enc": False, "rate": "on_read", "format": "uint16_le"},
            ],
        },
        # ---- Custom Vendor Base 7a40xxxx-5b1e-4c9a-9f10-000000000001 (5 Services, 15 Characteristics) ----
        {
            "id": "GAIT_CTRL_SVC", "name": "Gait Control Service", "uuid": "7a400001-5b1e-4c9a-9f10-000000000001", "standard": False,
            "characteristics": [
                {"id": "CTRL_MODE_CMD", "name": "Mode_Cmd", "uuid": "7a400002-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "bytes": 1, "auth": True, "enc": True, "rate": "event", "format": "uint8 enum (0..5, standing-only)"},
                {"id": "CTRL_ASSIST_PCT", "name": "Assist_Level_Pct", "uuid": "7a400003-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "bytes": 1, "auth": True, "enc": True, "rate": "event", "format": "uint8 clamped [0..100]"},
                {"id": "CTRL_HEARTBEAT", "name": "Heartbeat_Ping", "uuid": "7a400004-5b1e-4c9a-9f10-000000000001", "props": ["write_without_response"], "bytes": 8, "auth": True, "enc": True, "rate": "2 Hz", "format": "8B CRC-16 cmd frame"},
                {"id": "CTRL_SESSION", "name": "Session_Control", "uuid": "7a400005-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "bytes": 4, "auth": True, "enc": True, "rate": "event", "format": "start/pause/stop + flags"},
            ],
        },
        {
            "id": "GAIT_TELEM_SVC", "name": "Gait Telemetry & Kinematics Service", "uuid": "7a400101-5b1e-4c9a-9f10-000000000001", "standard": False,
            "characteristics": [
                {"id": "TELEM_LIVE", "name": "Live_Telemetry_1_5Hz", "uuid": "7a400102-5b1e-4c9a-9f10-000000000001", "props": ["notify"], "bytes": 20, "auth": False, "enc": True, "rate": "1–5 Hz", "format": "20B CRC-16 frame"},
                {"id": "TELEM_FAULT", "name": "Safety_Fault_Event", "uuid": "7a400103-5b1e-4c9a-9f10-000000000001", "props": ["indicate"], "bytes": 8, "auth": False, "enc": True, "rate": "event", "format": "uint32 fault_bits + uint32 ts_ms"},
                {"id": "TELEM_KINEMATICS_20HZ", "name": "Bilateral_Kinematics_20Hz", "uuid": "7a400104-5b1e-4c9a-9f10-000000000001", "props": ["notify"], "bytes": 32, "auth": False, "enc": True, "rate": "20 Hz", "format": "L/R hip/knee/ankle deg×10 + τ×10 + GRF"},
                {"id": "TELEM_THERMAL_POWER", "name": "Thermal_Power_Status", "uuid": "7a400105-5b1e-4c9a-9f10-000000000001", "props": ["notify"], "bytes": 16, "auth": False, "enc": True, "rate": "1 Hz", "format": "V_bus, I_bus, P_W, T_skin, T_mos, T_batt"},
            ],
        },
        {
            "id": "GAIT_OTA_SVC", "name": "Signed Dual-Bank OTA Service", "uuid": "7a400201-5b1e-4c9a-9f10-000000000001", "standard": False,
            "characteristics": [
                {"id": "OTA_IMAGE", "name": "Signed_FW_Image", "uuid": "7a400202-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "bytes": 244, "auth": True, "enc": True, "rate": "stream", "format": "ECDSA-P256 chunk (unworn+standing)"},
                {"id": "OTA_CTRL_STATUS", "name": "OTA_Control_Status", "uuid": "7a400203-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response", "indicate"], "bytes": 8, "auth": True, "enc": True, "rate": "event", "format": "state, pct, slot, err_code"},
            ],
        },
        {
            "id": "GAIT_CFG_SVC", "name": "Anthropometry, Calibration & Patient Profile", "uuid": "7a400301-5b1e-4c9a-9f10-000000000001", "standard": False,
            "characteristics": [
                {"id": "CFG_ANTHRO", "name": "Patient_Anthropometry", "uuid": "7a400302-5b1e-4c9a-9f10-000000000001", "props": ["read", "write_with_response"], "bytes": 16, "auth": True, "enc": True, "rate": "setup", "format": "H, m, pelvis, thigh, shank, foot, ankle (mm/100g)"},
                {"id": "CFG_CALIB_CMD", "name": "Sensor_Calibration_Cmd", "uuid": "7a400303-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response", "indicate"], "bytes": 6, "auth": True, "enc": True, "rate": "setup", "format": "IMU/encoder/GRF zero-tare command"},
                {"id": "CFG_ROM_LIMITS", "name": "ROM_Safety_Limits", "uuid": "7a400304-5b1e-4c9a-9f10-000000000001", "props": ["read", "write_with_response"], "bytes": 16, "auth": True, "enc": True, "rate": "setup", "format": "Clinician-locked min/max deg (cannot exceed HW stop)"},
            ],
        },
        {
            "id": "GAIT_LOG_SVC", "name": "Clinical Session Log Service", "uuid": "7a400401-5b1e-4c9a-9f10-000000000001", "standard": False,
            "characteristics": [
                {"id": "LOG_SESSION_SUMMARY", "name": "Session_Summary", "uuid": "7a400402-5b1e-4c9a-9f10-000000000001", "props": ["read", "notify"], "bytes": 24, "auth": True, "enc": True, "rate": "end_session", "format": "steps, dist_m, dur_s, sym_pct, faults"},
                {"id": "LOG_RECORD_PULL", "name": "Log_Record_Pull", "uuid": "7a400403-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response", "notify"], "bytes": 64, "auth": True, "enc": True, "rate": "on_pull", "format": "paged binary audit record"},
            ],
        },
    ]


def build_wearable_ble_spec(profile: str = "complete_sci_12dof") -> dict[str, Any]:
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    pf = PROFILES[profile]
    name_bytes = pf["device_prefix"].encode("utf-8")

    adv_structures = [
        {"type": "0x01 Flags", "bytes": 3, "content": "LE General Discoverable + BR/EDR Not Supported (0x06)"},
        {"type": "0x07 Complete List 128-bit UUID", "bytes": 18, "content": "7a400001-5b1e-4c9a-9f10-000000000001 (Gait Control)"},
        {"type": "0xFF Manufacturer Specific Data", "bytes": 10, "content": f"AD hdr(2B) + 8B payload: CompanyID(2B, 0xFFFF test-only) + ProtoVer(1B) + Profile(0x{pf['profile_code']:02X}) + Mode(1B) + SoC%(1B) + Faults(2B)"},
    ]
    adv_total = sum(a["bytes"] for a in adv_structures)

    scan_rsp_structures = [
        {"type": "0x09 Complete Local Name", "bytes": 2 + len(name_bytes), "content": pf["device_prefix"]},
        {"type": "0x19 Appearance", "bytes": 4, "content": "0x0540 (Wearable / Generic Sensor)"},
        {"type": "0x0A TX Power Level", "bytes": 3, "content": "+3 dBm (nRF) / +8 dBm (ESP32)"},
    ]
    scan_total = sum(a["bytes"] for a in scan_rsp_structures)

    return {
        "spec_version": SPEC_VERSION,
        "profile": profile,
        "profile_label": pf["label"],
        "vendor_base_uuid": "7a40xxxx-5b1e-4c9a-9f10-000000000001",
        "bluetooth_baseline": "Bluetooth 5.3 / 6.0 / 6.1 / 6.2",
        "advertising": {
            "legacy_max_bytes": 31,
            "adv_payload_bytes": adv_total,
            "adv_structures": adv_structures,
            "scan_rsp_bytes": scan_total,
            "scan_rsp_structures": scan_rsp_structures,
            "fast_adv_interval_ms": [20, 40],
            "slow_adv_interval_ms": [500, 1000],
            "company_id_warning": "0xFFFF is Bluetooth SIG internal testing ONLY — assign a registered 16-bit Company ID before shipping.",
        },
        "link_and_phy": {
            "att_mtu": 247,
            "data_length_extension_bytes": 251,
            "conn_interval_active_ms": [15, 30],
            "conn_interval_idle_ms": [60, 100],
            "bt62_low_latency_interval_us": 375,
            "slave_latency": 0,
            "supervision_timeout_ms": 1500,
            "preferred_phy": "LE 2M PHY (fallback LE 1M / LE Coded S=2)",
            "bt60_channel_sounding": "Optional cm-level therapist proximity check before mode change",
        },
        "security_and_safety": {
            "pairing": "LE Secure Connections (Numeric Comparison MITM)",
            "just_works_allowed": False,
            "rpa_privacy": "Bluetooth 6.1 Randomized RPA Timing",
            "disconnect_fallback": pf["disconnect_fallback"],
            "raw_torque_over_rf_allowed": False,
            "ota_interlock": "standing == 1 && worn == 0 && estop == 0 && ecdsa_p256_valid == 1",
        },
        "fault_bitmask": FAULT_BITMASK,
        "services": _services_catalog(),
    }


def validate_ble_spec(spec: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    seen: dict[str, str] = {}
    mtu_payload_max = int(spec["link_and_phy"]["att_mtu"]) - 3

    for svc in spec["services"]:
        u = str(svc["uuid"])
        if not (_UUID16_RE.match(u) or _UUID128_RE.match(u)):
            errors.append(f"Invalid service UUID format: {u} ({svc['id']})")
        if u.lower() in seen:
            errors.append(f"Duplicate UUID {u}: {seen[u.lower()]} and {svc['id']}")
        seen[u.lower()] = svc["id"]

        for ch in svc["characteristics"]:
            cu = str(ch["uuid"])
            if not (_UUID16_RE.match(cu) or _UUID128_RE.match(cu)):
                errors.append(f"Invalid char UUID format: {cu} ({ch['id']})")
            if cu.lower() in seen:
                errors.append(f"Duplicate UUID {cu}: {seen[cu.lower()]} and {ch['id']}")
            seen[cu.lower()] = ch["id"]

            if any(p.startswith("write") for p in ch["props"]) and not svc.get("standard", False):
                if not (ch.get("auth") and ch.get("enc")):
                    errors.append(f"Writeable custom characteristic {ch['id']} must enforce auth=True & enc=True")
            if int(ch.get("bytes", 0)) > mtu_payload_max:
                errors.append(f"Characteristic {ch['id']} size {ch['bytes']} > ATT MTU-3 ({mtu_payload_max})")

    missing_base = sorted(u for u in BASELINE_UUIDS if u.lower() not in seen)
    if missing_base:
        errors.append(f"Missing Skill #16/#20 baseline UUIDs: {missing_base}")

    adv_bytes = int(spec["advertising"]["adv_payload_bytes"])
    if adv_bytes > 31:
        errors.append(f"Legacy advertising payload {adv_bytes} B exceeds 31 B limit")
    scan_bytes = int(spec["advertising"]["scan_rsp_bytes"])
    if scan_bytes > 31:
        errors.append(f"Scan response payload {scan_bytes} B exceeds 31 B limit")

    return {"ok": len(errors) == 0, "uuid_count": len(seen), "adv_bytes": adv_bytes, "scan_rsp_bytes": scan_bytes, "errors": errors}


def _zephyr_encode_args(u_str: str) -> str:
    u = uuid.UUID(u_str)
    hx = u.hex
    return f"0x{hx[0:8]}, 0x{hx[8:12]}, 0x{hx[12:16]}, 0x{hx[16:20]}, 0x{hx[20:32]}ULL"


def _nimble_le_bytes(u_str: str) -> str:
    rev = uuid.UUID(u_str).bytes[::-1]
    return ", ".join(f"0x{b:02x}" for b in rev)


def _render_c99_uuids_header(spec: dict[str, Any]) -> str:
    lines = [
        "#ifndef GAIT_BLE_UUIDS_H",
        "#define GAIT_BLE_UUIDS_H",
        "",
        f"/* Auto-generated Wearable Gait-Robot BLE UUID Registry & Fault Bitmask (v{spec['spec_version']}) */",
        f"/* Profile: {spec['profile']} | Disconnect fallback: {spec['security_and_safety']['disconnect_fallback']} */",
        "",
        "#include <stdint.h>",
        "",
        "#ifdef __cplusplus",
        'extern "C" {',
        "#endif",
        "",
        "/* ---- Standard Bluetooth SIG 16-bit UUIDs ---- */",
    ]
    for svc in spec["services"]:
        if svc["standard"]:
            lines.append(f'#define GAIT_UUID16_{svc["id"]:<24} {svc["uuid"]}U')
            for ch in svc["characteristics"]:
                lines.append(f'#define GAIT_UUID16_{ch["id"]:<24} {ch["uuid"]}U')
    lines.append("")
    lines.append("/* ---- Custom 128-bit Vendor UUIDs (Zephyr + NimBLE + String) ---- */")
    for svc in spec["services"]:
        if not svc["standard"]:
            lines.append(f'#define GAIT_UUID_STR_{svc["id"]:<22} "{svc["uuid"]}"')
            lines.append(f"#define GAIT_ZEPHYR_{svc['id']:<24} {_zephyr_encode_args(svc['uuid'])}")
            lines.append(f"#define GAIT_NIMBLE_{svc['id']:<24} {_nimble_le_bytes(svc['uuid'])}")
            for ch in svc["characteristics"]:
                lines.append(f'#define GAIT_UUID_STR_{ch["id"]:<22} "{ch["uuid"]}"')
                lines.append(f"#define GAIT_ZEPHYR_{ch['id']:<24} {_zephyr_encode_args(ch['uuid'])}")
                lines.append(f"#define GAIT_NIMBLE_{ch['id']:<24} {_nimble_le_bytes(ch['uuid'])}")
    lines.append("")
    lines.append("/* ---- Structured 32-bit Safety Fault Bitmask ---- */")
    for fb in spec["fault_bitmask"]:
        lines.append(f"#define GAIT_FAULT_{fb['name']:<24} (1UL << {fb['bit']}U)  /* {fb['hex']}: {fb['desc']} */")
    lines += [
        "",
        "#ifdef __cplusplus",
        "}",
        "#endif",
        "",
        "#endif /* GAIT_BLE_UUIDS_H */",
        "",
    ]
    return "\n".join(lines)


def _camel(name: str) -> str:
    parts = name.lower().split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def _render_dart(spec: dict[str, Any]) -> str:
    lines = [
        f"// Auto-generated Flutter (flutter_blue_plus) UUIDs — v{spec['spec_version']} ({spec['profile']})",
        "class GaitWearableBleUuids {",
    ]
    for svc in spec["services"]:
        u = svc["uuid"].replace("0x", "").lower() if svc["standard"] else svc["uuid"]
        lines.append(f"  static const String {_camel(svc['id'])} = '{u}';")
        for ch in svc["characteristics"]:
            cu = ch["uuid"].replace("0x", "").lower() if svc["standard"] else ch["uuid"]
            lines.append(f"  static const String {_camel(ch['id'])} = '{cu}';")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def _render_swift(spec: dict[str, Any]) -> str:
    lines = [
        f"// Auto-generated iOS CoreBluetooth UUID Registry — v{spec['spec_version']} ({spec['profile']})",
        "import CoreBluetooth",
        "",
        "public enum GaitBleUuids {",
    ]
    for svc in spec["services"]:
        u = svc["uuid"].replace("0x", "") if svc["standard"] else svc["uuid"].upper()
        lines.append(f'    public static let {_camel(svc["id"])} = CBUUID(string: "{u}")')
        for ch in svc["characteristics"]:
            cu = ch["uuid"].replace("0x", "") if svc["standard"] else ch["uuid"].upper()
            lines.append(f'    public static let {_camel(ch["id"])} = CBUUID(string: "{cu}")')
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def _render_kotlin(spec: dict[str, Any]) -> str:
    lines = [
        f"// Auto-generated Android BLE UUID Registry — v{spec['spec_version']} ({spec['profile']})",
        "package com.gaitrobotics.ble",
        "",
        "import java.util.UUID",
        "",
        "object GaitBleUuids {",
    ]
    for svc in spec["services"]:
        u = f"0000{svc['uuid'][2:].lower()}-0000-1000-8000-00805f9b34fb" if svc["standard"] else svc["uuid"]
        lines.append(f'    val {svc["id"]}: UUID = UUID.fromString("{u}")')
        for ch in svc["characteristics"]:
            cu = f"0000{ch['uuid'][2:].lower()}-0000-1000-8000-00805f9b34fb" if svc["standard"] else ch["uuid"]
            lines.append(f'    val {ch["id"]}: UUID = UUID.fromString("{cu}")')
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def _render_markdown(spec: dict[str, Any], audit: dict[str, Any]) -> str:
    lines = [
        f"# Wearable Gait-Robot BLE GATT Specification (`v{spec['spec_version']}`)",
        "",
        f"> **Profile:** `{spec['profile']}` ({spec['profile_label']}) · **Base UUID:** `{spec['vendor_base_uuid']}` · **Total UUIDs:** `{audit['uuid_count']}` · **Linter:** `OK={audit['ok']}`",
        "",
        "## 1. Legacy Advertising (`<= 31 B`) & Scan Response",
        "",
        f"- **Advertising Packet:** `{spec['advertising']['adv_payload_bytes']} / 31 bytes`",
        f"- **Scan Response:** `{spec['advertising']['scan_rsp_bytes']} / 31 bytes`",
        "",
        "| AD Type | Bytes | Content |",
        "| :--- | :---: | :--- |",
    ]
    for a in spec["advertising"]["adv_structures"]:
        lines.append(f"| {a['type']} | `{a['bytes']}` | {a['content']} |")
    lines += [
        "",
        "## 2. Standard & Custom GATT UUID Registry",
        "",
        "| Service | Characteristic | UUID | Props | Bytes | Auth/Enc | Rate | Format |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |",
    ]
    for svc in spec["services"]:
        lines.append(f"| **{svc['name']}** | *(Service)* | `{svc['uuid']}` | Primary | — | — | — | {'SIG' if svc['standard'] else 'Vendor'} |")
        for ch in svc["characteristics"]:
            sec = f"{'A' if ch['auth'] else '-'}/{'E' if ch['enc'] else '-'}"
            lines.append(f"| | `{ch['name']}` | `{ch['uuid']}` | `{', '.join(ch['props'])}` | `{ch['bytes']}` | `{sec}` | {ch['rate']} | {ch['format']} |")
    lines += [
        "",
        "## 3. 32-bit Safety Fault Bitmask",
        "",
        "| Bit | Hex | Flag | Severity | Description |",
        "| :---: | :---: | :--- | :---: | :--- |",
    ]
    for fb in spec["fault_bitmask"]:
        lines.append(f"| `{fb['bit']}` | `{fb['hex']}` | `{fb['name']}` | `{fb['severity']}` | {fb['desc']} |")
    lines.append("")
    return "\n".join(lines)


def export_wearable_ble_spec(out_dir: str | Path, profile: str = "complete_sci_12dof") -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    spec = build_wearable_ble_spec(profile=profile)
    audit = validate_ble_spec(spec)
    files = {
        "wearable_ble_gatt_spec.md": _render_markdown(spec, audit),
        "wearable_ble_gatt_spec.json": json.dumps({"spec": spec, "audit": audit}, indent=2),
        "gait_ble_uuids.h": _render_c99_uuids_header(spec),
        "gait_ble_uuids.dart": _render_dart(spec),
        "GaitBleUuids.swift": _render_swift(spec),
        "GaitBleUuids.kt": _render_kotlin(spec),
    }
    paths = []
    for name, content in files.items():
        fp = out / name
        fp.write_text(content, encoding="utf-8")
        paths.append(str(fp))
    return {"profile": profile, "audit": audit, "file_count": len(paths), "files": paths}


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate Wearable Gait-Robot BLE GATT spec & multi-platform UUID registries.")
    ap.add_argument("--profile", choices=list(PROFILES), default="complete_sci_12dof")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(export_wearable_ble_spec(args.out_dir, profile=args.profile), indent=2))


if __name__ == "__main__":
    main()
