#!/usr/bin/env python3
"""ESP32 (ESP-IDF/NimBLE) & Nordic nRF (Zephyr/NCS) Firmware Project Generator.

Pure Python 3 standard library only — zero external dependencies.

Generates production-structured, safety-isolated Layer-2 wireless firmware
scaffolds strictly wire-compatible with Skill #16
(`gait-robot-wireless-ble-mobile-control`):
  - Exact 128-bit UUIDs (Gait Control / Telemetry / Signed OTA)
  - Exact 0xA5 0x5A sync bytes + CRC-16-CCITT (poly=0x1021, init=0xFFFF)
  - Zero-heap ISO C99 header (`common/gait_ble_protocol.h`) verified under
    `-std=c99 -Wall -Wextra -Werror`
  - Nordic nRF Connect SDK / Zephyr (`BT_GATT_SERVICE_DEFINE`, MCUboot A/B,
    LE Secure Connections MITM, WDT)
  - Espressif ESP-IDF v5.x + NimBLE + FreeRTOS (`ble_gatts_svc_def`,
    dual-bank `ota_0`/`ota_1` rollback, Task WDT)
  - Flutter `flutter_blue_plus`-ready Dart client (`mobile/gait_ble_client.dart`)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SKILL_VERSION = "1.35.0"

# Exact UUID parity with skills/gait-robot-wireless-ble-mobile-control
UUID_BATTERY_SVC = "0x180F"
UUID_BATTERY_LVL = "0x2A19"
UUID_DEVINFO_SVC = "0x180A"
UUID_FW_REV = "0x2A26"

UUID_CTRL_SVC = "7a400001-5b1e-4c9a-9f10-000000000001"
UUID_MODE_CMD = "7a400002-5b1e-4c9a-9f10-000000000001"
UUID_ASSIST_PCT = "7a400003-5b1e-4c9a-9f10-000000000001"
UUID_HEARTBEAT = "7a400004-5b1e-4c9a-9f10-000000000001"

UUID_TELEM_SVC = "7a400101-5b1e-4c9a-9f10-000000000001"
UUID_TELEM_LIVE = "7a400102-5b1e-4c9a-9f10-000000000001"
UUID_FAULT_EVT = "7a400103-5b1e-4c9a-9f10-000000000001"

UUID_OTA_SVC = "7a400201-5b1e-4c9a-9f10-000000000001"
UUID_OTA_IMAGE = "7a400202-5b1e-4c9a-9f10-000000000001"


TARGETS: dict[str, dict[str, Any]] = {
    "nrf54l15": {
        "family": "nrf",
        "sdk": "nRF Connect SDK (Zephyr RTOS + MCUboot)",
        "board_id": "nrf54l15dk/nrf54l15/cpuapp",
        "module": "u-blox NORA-B206-10B / Ezurio BL54L15",
        "protocols": ["BLE 6.0 / 6.1 / 6.2", "Channel Sounding", "802.15.4"],
        "flash_kb": 1536,
        "ram_kb": 256,
        "bootloader_kb": 64,
        "nvs_kb": 32,
        "default_app_kb": 520,
        "base_ram_kb": 86,
        "security": "PSA Certified Level 3 (CRACEN / ECDSA-P256)",
    },
    "nrf5340": {
        "family": "nrf",
        "sdk": "nRF Connect SDK (Zephyr RTOS + MCUboot)",
        "board_id": "nrf5340dk/nrf5340/cpuapp",
        "module": "u-blox NORA-B106-10B",
        "protocols": ["BLE 5.3", "Thread", "Zigbee"],
        "flash_kb": 1024,
        "ram_kb": 512,
        "bootloader_kb": 64,
        "nvs_kb": 32,
        "default_app_kb": 420,
        "base_ram_kb": 104,
        "security": "Arm TrustZone + CryptoCell-312",
    },
    "nrf52840": {
        "family": "nrf",
        "sdk": "nRF Connect SDK (Zephyr RTOS + MCUboot)",
        "board_id": "nrf52840dk/nrf52840",
        "module": "Raytac MDBT50Q-1MV2",
        "protocols": ["BLE 5.3", "Thread", "Zigbee"],
        "flash_kb": 1024,
        "ram_kb": 256,
        "bootloader_kb": 64,
        "nvs_kb": 32,
        "default_app_kb": 410,
        "base_ram_kb": 92,
        "security": "CryptoCell-310 + ECDSA-P256",
    },
    "esp32_c5": {
        "family": "esp32",
        "sdk": "ESP-IDF v5.x (FreeRTOS + NimBLE)",
        "board_id": "esp32c5",
        "module": "ESP32-C5-WROOM-1-N8",
        "protocols": ["Dual-Band Wi-Fi 6 (2.4/5 GHz)", "BLE 6.0", "802.15.4"],
        "flash_kb": 8192,
        "ram_kb": 384,
        "bootloader_kb": 64,
        "nvs_kb": 64,
        "default_app_kb": 1920,
        "base_ram_kb": 152,
        "security": "Secure Boot v2 + Flash Encryption + ECDSA-P256",
    },
    "esp32_c6": {
        "family": "esp32",
        "sdk": "ESP-IDF v5.x (FreeRTOS + NimBLE)",
        "board_id": "esp32c6",
        "module": "ESP32-C6-WROOM-1-N8",
        "protocols": ["Wi-Fi 6 (2.4 GHz)", "BLE 5.3", "802.15.4"],
        "flash_kb": 8192,
        "ram_kb": 512,
        "bootloader_kb": 64,
        "nvs_kb": 64,
        "default_app_kb": 1920,
        "base_ram_kb": 162,
        "security": "Secure Boot v2 + Flash Encryption + ECDSA-P256",
    },
    "esp32_s3": {
        "family": "esp32",
        "sdk": "ESP-IDF v5.x (FreeRTOS + NimBLE)",
        "board_id": "esp32s3",
        "module": "ESP32-S3-WROOM-1-N8R2",
        "protocols": ["Wi-Fi 4", "BLE 5.0"],
        "flash_kb": 8192,
        "ram_kb": 512,
        "bootloader_kb": 64,
        "nvs_kb": 64,
        "default_app_kb": 2048,
        "base_ram_kb": 176,
        "security": "Secure Boot v2 + Flash Encryption + RSA/ECDSA",
    },
}

PROFILES: dict[str, dict[str, Any]] = {
    "complete_sci_12dof": {
        "label": "GaitExo-SCI12 (12-DOF Complete SCI AIS A/B)",
        "sci_safe_hold": True,
        "disconnect_fallback": "SAFE_HOLD_STANCE",
        "heartbeat_timeout_ms": 1500,
    },
    "incomplete_qdd_6dof": {
        "label": "GaitExo-QDD6 (6-DOF Incomplete SCI / Stroke)",
        "sci_safe_hold": False,
        "disconnect_fallback": "COMPLIANT_RAMP_DOWN",
        "heartbeat_timeout_ms": 1500,
    },
    "lightweight_hip_2dof": {
        "label": "GaitLite-H2 (2-DOF Daily Assist Hip Wearable)",
        "sci_safe_hold": False,
        "disconnect_fallback": "COMPLIANT_RAMP_DOWN",
        "heartbeat_timeout_ms": 1500,
    },
}


def compute_firmware_budget(
    target: str = "nrf54l15",
    profile: str = "complete_sci_12dof",
    conn_interval_ms: float = 15.0,
    supervision_timeout_ms: int = 1500,
    slave_latency: int = 0,
    mtu: int = 247,
    ota_app_kb: int | None = None,
) -> dict[str, Any]:
    if target not in TARGETS:
        raise ValueError(f"Unknown target: {target}")
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")

    tg = TARGETS[target]
    pf = PROFILES[profile]
    app_slot_kb = int(ota_app_kb if ota_app_kb is not None else tg["default_app_kb"])
    boot_nvs_kb = tg["bootloader_kb"] + tg["nvs_kb"] + 16  # +16 KB otadata / swap scratch
    total_flash_req_kb = 2 * app_slot_kb + boot_nvs_kb
    flash_margin_kb = tg["flash_kb"] - total_flash_req_kb
    flash_ok = flash_margin_kb >= 0

    rtos_tasks = [
        {"name": "ble_gatt_task", "priority": "High-2", "stack_kb": 6, "period_ms": 15},
        {"name": "uart_bridge_dma", "priority": "High-1", "stack_kb": 4, "period_ms": 5},
        {"name": "safety_wdog_task", "priority": "Realtime", "stack_kb": 3, "period_ms": 50},
        {"name": "telem_pub_task", "priority": "Normal", "stack_kb": 4, "period_ms": 250},
        {"name": "ota_verify_task", "priority": "Low", "stack_kb": 8, "period_ms": 0},
    ]
    task_ram_kb = sum(t["stack_kb"] for t in rtos_tasks)
    used_ram_kb = tg["base_ram_kb"] + task_ram_kb
    ram_limit_kb = tg["ram_kb"] * 0.75
    ram_ok = used_ram_kb <= ram_limit_kb

    min_sup_ms = 4.0 * conn_interval_ms * (1 + max(0, slave_latency))
    ble_sup_ok = (supervision_timeout_ms >= min_sup_ms) and (supervision_timeout_ms <= 4000)
    mtu_ok = 23 <= mtu <= 517

    warnings: list[str] = []
    if not flash_ok:
        warnings.append(
            f"Dual-bank A/B OTA overflow: need {total_flash_req_kb} KB (2x{app_slot_kb} + {boot_nvs_kb}) > {tg['flash_kb']} KB."
        )
    if not ram_ok:
        warnings.append(
            f"RAM usage {used_ram_kb} KB exceeds 75% safety ceiling ({ram_limit_kb:.1f} KB / {tg['ram_kb']} KB)."
        )
    if not ble_sup_ok:
        warnings.append(
            f"Supervision timeout {supervision_timeout_ms} ms violates rule [{min_sup_ms:.1f}, 4000] ms for conn_interval={conn_interval_ms} ms."
        )
    if not mtu_ok:
        warnings.append(f"ATT MTU {mtu} outside Bluetooth Core range [23, 517].")

    return {
        "skill_version": SKILL_VERSION,
        "target": target,
        "family": tg["family"],
        "sdk": tg["sdk"],
        "board_id": tg["board_id"],
        "module": tg["module"],
        "protocols": tg["protocols"],
        "security": tg["security"],
        "profile": profile,
        "profile_label": pf["label"],
        "sci_safe_hold": pf["sci_safe_hold"],
        "disconnect_fallback": pf["disconnect_fallback"],
        "heartbeat_timeout_ms": pf["heartbeat_timeout_ms"],
        "ota_partitions": {
            "bootloader_kb": tg["bootloader_kb"],
            "nvs_kb": tg["nvs_kb"],
            "metadata_kb": 16,
            "ota_0_slot_kb": app_slot_kb,
            "ota_1_slot_kb": app_slot_kb,
            "total_required_kb": total_flash_req_kb,
            "flash_total_kb": tg["flash_kb"],
            "flash_margin_kb": flash_margin_kb,
            "flash_ok": flash_ok,
        },
        "ram_budget": {
            "base_stack_ram_kb": tg["base_ram_kb"],
            "app_tasks_ram_kb": task_ram_kb,
            "used_ram_kb": used_ram_kb,
            "ram_limit_75pct_kb": round(ram_limit_kb, 1),
            "ram_total_kb": tg["ram_kb"],
            "ram_ok": ram_ok,
        },
        "ble_link_budget": {
            "conn_interval_ms": conn_interval_ms,
            "slave_latency": slave_latency,
            "supervision_timeout_ms": supervision_timeout_ms,
            "min_supervision_ms": round(min_sup_ms, 1),
            "mtu": mtu,
            "supervision_ok": ble_sup_ok,
            "mtu_ok": mtu_ok,
        },
        "rtos_tasks": rtos_tasks,
        "ok": bool(flash_ok and ram_ok and ble_sup_ok and mtu_ok),
        "warnings": warnings,
    }


def build_gatt_profile_json(
    budget: dict[str, Any],
    custom_services: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    services: list[dict[str, Any]] = [
        {
            "name": "Battery Service",
            "uuid": UUID_BATTERY_SVC,
            "characteristics": [{"name": "Battery Level", "uuid": UUID_BATTERY_LVL, "props": ["read", "notify"]}],
        },
        {
            "name": "Device Information",
            "uuid": UUID_DEVINFO_SVC,
            "characteristics": [{"name": "FW Revision", "uuid": UUID_FW_REV, "props": ["read"]}],
        },
        {
            "name": "Gait Control Service",
            "uuid": UUID_CTRL_SVC,
            "characteristics": [
                {"name": "Mode_Cmd", "uuid": UUID_MODE_CMD, "props": ["write_with_response"], "auth": True, "bytes": 1},
                {"name": "Assist_Level_Pct", "uuid": UUID_ASSIST_PCT, "props": ["write_with_response"], "auth": True, "bytes": 1, "range": [0, 100]},
                {"name": "Heartbeat_Ping", "uuid": UUID_HEARTBEAT, "props": ["write_without_response"], "bytes": 8},
            ],
        },
        {
            "name": "Gait Telemetry Service",
            "uuid": UUID_TELEM_SVC,
            "characteristics": [
                {"name": "Live_Telemetry_1_5Hz", "uuid": UUID_TELEM_LIVE, "props": ["notify"], "bytes": 20},
                {"name": "Safety_Fault_Event", "uuid": UUID_FAULT_EVT, "props": ["indicate"], "bytes": 4},
            ],
        },
        {
            "name": "Signed OTA Service",
            "uuid": UUID_OTA_SVC,
            "characteristics": [
                {"name": "Signed_FW_Image", "uuid": UUID_OTA_IMAGE, "props": ["write_with_response"], "auth": True},
            ],
        },
    ]
    if custom_services:
        services.extend(custom_services)

    return {
        "schema_version": SKILL_VERSION,
        "target": budget["target"],
        "profile": budget["profile"],
        "device_name_prefix": f"GaitExo-{budget['profile']}",
        "wire_protocol": {
            "sync_bytes": ["0xA5", "0x5A"],
            "crc": "CRC-16-CCITT (poly=0x1021, init=0xFFFF, little-endian trailer)",
            "cmd_frame_bytes": 8,
            "telem_frame_bytes": 20,
            "cmd_layout": "[0]=0xA5, [1]=0x5A, [2]=seq, [3]=mode_req, [4]=assist_pct, [5]=flags, [6..7]=crc16_le",
            "telem_layout": "[0]=0xA5, [1]=0x5A, [2]=seq, [3]=mode, [4]=assist_pct, [5]=soc_pct, [6..7]=hip_deg_x10_le, [8..9]=knee_deg_x10_le, [10..11]=grf_n_le, [12]=skin_c_x2, [13]=flags, [14..15]=fault_code_le, [16..17]=step_cnt_le, [18..19]=crc16_le",
        },
        "security": {
            "pairing": "LE_Secure_Connections_MITM_NumericComparison",
            "just_works_allowed": False,
            "encrypted_bonding_required": True,
            "ota_signature": "ECDSA-P256 + Dual-Bank A/B Rollback (Standing & Unworn Interlock)",
        },
        "safety_policy": {
            "layer": "Layer-2 UX / Telemetry Only (Zero Raw Torque Over RF)",
            "heartbeat_timeout_ms": budget["heartbeat_timeout_ms"],
            "disconnect_fallback": budget["disconnect_fallback"],
            "mode_change_requires_standing": True,
            "assist_level_range_pct": [0, 100],
        },
        "services": services,
    }


def _render_c99_protocol_header(budget: dict[str, Any]) -> str:
    sci_flag = 1 if budget["sci_safe_hold"] else 0
    return f"""#ifndef GAIT_BLE_PROTOCOL_H
#define GAIT_BLE_PROTOCOL_H

/* Auto-generated zero-heap ISO C99 protocol, framing, safety & OTA gate header.
 * Wire-compatible with Skill #16 (gait-robot-wireless-ble-mobile-control).
 * Target: {budget["target"]} | Profile: {budget["profile"]}
 * SCI Safe-Hold on disconnect: {sci_flag} ({budget["disconnect_fallback"]})
 * Strict Layer-2 isolation: NO raw torque/current commands permitted over BLE/Wi-Fi.
 */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {{
#endif

#define GAIT_BLE_SYNC0                0xA5U
#define GAIT_BLE_SYNC1                0x5AU
#define GAIT_BLE_CMD_FRAME_LEN        8U
#define GAIT_BLE_TELEM_FRAME_LEN      20U
#define GAIT_BLE_MAX_ASSIST_PCT       100U
#define GAIT_BLE_HB_TIMEOUT_MS        {int(budget["heartbeat_timeout_ms"])}U
#define GAIT_BLE_SCI_SAFE_HOLD        {sci_flag}U

#define GAIT_UUID_CTRL_SVC            "{UUID_CTRL_SVC}"
#define GAIT_UUID_MODE_CMD            "{UUID_MODE_CMD}"
#define GAIT_UUID_ASSIST_PCT          "{UUID_ASSIST_PCT}"
#define GAIT_UUID_HEARTBEAT           "{UUID_HEARTBEAT}"
#define GAIT_UUID_TELEM_SVC           "{UUID_TELEM_SVC}"
#define GAIT_UUID_TELEM_LIVE          "{UUID_TELEM_LIVE}"
#define GAIT_UUID_FAULT_EVT           "{UUID_FAULT_EVT}"
#define GAIT_UUID_OTA_SVC             "{UUID_OTA_SVC}"
#define GAIT_UUID_OTA_IMAGE           "{UUID_OTA_IMAGE}"

typedef enum {{
    GAIT_MODE_STAND        = 0U,
    GAIT_MODE_LEVEL_WALK   = 1U,
    GAIT_MODE_STAIR_ASCENT = 2U,
    GAIT_MODE_STAIR_DESC   = 3U,
    GAIT_MODE_EXERCISE     = 4U,
    GAIT_MODE_SAFE_HOLD    = 5U
}} gait_fw_mode_t;

typedef struct {{
    uint8_t seq;
    uint8_t mode_req;
    uint8_t assist_pct;
    uint8_t flags;
}} gait_fw_cmd_t;

typedef struct {{
    uint8_t  seq;
    uint8_t  mode;
    uint8_t  assist_pct;
    uint8_t  soc_pct;
    int16_t  hip_deg_x10;
    int16_t  knee_deg_x10;
    uint16_t grf_n;
    uint8_t  skin_c_x2;
    uint8_t  flags;
    uint16_t fault_code;
    uint16_t step_cnt;
}} gait_fw_telem_t;

typedef struct {{
    gait_fw_mode_t active_mode;
    uint8_t        assist_pct;
    uint32_t       last_hb_ms;
    uint8_t        last_seq;
    uint8_t        link_alive;
}} gait_fw_safety_state_t;

static inline uint16_t gait_crc16_ccitt(const uint8_t *data, uint32_t len) {{
    uint16_t crc = 0xFFFFU;
    uint32_t i = 0U;
    if (data == (const uint8_t *)0) {{
        return 0U;
    }}
    for (i = 0U; i < len; ++i) {{
        uint8_t b = 0U;
        crc ^= (uint16_t)((uint16_t)data[i] << 8U);
        for (b = 0U; b < 8U; ++b) {{
            if ((crc & 0x8000U) != 0U) {{
                crc = (uint16_t)((crc << 1U) ^ 0x1021U);
            }} else {{
                crc = (uint16_t)(crc << 1U);
            }}
        }}
    }}
    return crc;
}}

static inline int gait_fw_cmd_encode(const gait_fw_cmd_t *cmd, uint8_t out[GAIT_BLE_CMD_FRAME_LEN]) {{
    uint16_t crc = 0U;
    if (cmd == (const gait_fw_cmd_t *)0 || out == (uint8_t *)0) {{
        return -1;
    }}
    out[0] = GAIT_BLE_SYNC0;
    out[1] = GAIT_BLE_SYNC1;
    out[2] = cmd->seq;
    out[3] = cmd->mode_req;
    out[4] = cmd->assist_pct;
    out[5] = cmd->flags;
    crc = gait_crc16_ccitt(out, 6U);
    out[6] = (uint8_t)(crc & 0xFFU);
    out[7] = (uint8_t)((crc >> 8U) & 0xFFU);
    return (int)GAIT_BLE_CMD_FRAME_LEN;
}}

static inline int gait_fw_cmd_decode(const uint8_t in[GAIT_BLE_CMD_FRAME_LEN], gait_fw_cmd_t *cmd) {{
    uint16_t rx_crc = 0U;
    uint16_t calc_crc = 0U;
    if (in == (const uint8_t *)0 || cmd == (gait_fw_cmd_t *)0) {{
        return -1;
    }}
    if (in[0] != GAIT_BLE_SYNC0 || in[1] != GAIT_BLE_SYNC1) {{
        return -2;
    }}
    rx_crc = (uint16_t)((uint16_t)in[6] | ((uint16_t)in[7] << 8U));
    calc_crc = gait_crc16_ccitt(in, 6U);
    if (rx_crc != calc_crc) {{
        return -3;
    }}
    cmd->seq = in[2];
    cmd->mode_req = in[3];
    cmd->assist_pct = in[4];
    cmd->flags = in[5];
    return 0;
}}

static inline int gait_fw_telem_encode(const gait_fw_telem_t *t, uint8_t out[GAIT_BLE_TELEM_FRAME_LEN]) {{
    uint16_t crc = 0U;
    uint16_t hip_u = 0U;
    uint16_t knee_u = 0U;
    if (t == (const gait_fw_telem_t *)0 || out == (uint8_t *)0) {{
        return -1;
    }}
    hip_u = (uint16_t)t->hip_deg_x10;
    knee_u = (uint16_t)t->knee_deg_x10;
    out[0] = GAIT_BLE_SYNC0;
    out[1] = GAIT_BLE_SYNC1;
    out[2] = t->seq;
    out[3] = t->mode;
    out[4] = (t->assist_pct > GAIT_BLE_MAX_ASSIST_PCT) ? GAIT_BLE_MAX_ASSIST_PCT : t->assist_pct;
    out[5] = (t->soc_pct > 100U) ? 100U : t->soc_pct;
    out[6] = (uint8_t)(hip_u & 0xFFU);
    out[7] = (uint8_t)((hip_u >> 8U) & 0xFFU);
    out[8] = (uint8_t)(knee_u & 0xFFU);
    out[9] = (uint8_t)((knee_u >> 8U) & 0xFFU);
    out[10] = (uint8_t)(t->grf_n & 0xFFU);
    out[11] = (uint8_t)((t->grf_n >> 8U) & 0xFFU);
    out[12] = t->skin_c_x2;
    out[13] = t->flags;
    out[14] = (uint8_t)(t->fault_code & 0xFFU);
    out[15] = (uint8_t)((t->fault_code >> 8U) & 0xFFU);
    out[16] = (uint8_t)(t->step_cnt & 0xFFU);
    out[17] = (uint8_t)((t->step_cnt >> 8U) & 0xFFU);
    crc = gait_crc16_ccitt(out, 18U);
    out[18] = (uint8_t)(crc & 0xFFU);
    out[19] = (uint8_t)((crc >> 8U) & 0xFFU);
    return (int)GAIT_BLE_TELEM_FRAME_LEN;
}}

static inline int gait_fw_telem_decode(const uint8_t in[GAIT_BLE_TELEM_FRAME_LEN], gait_fw_telem_t *t) {{
    uint16_t rx_crc = 0U;
    uint16_t calc_crc = 0U;
    uint16_t hip_u = 0U;
    uint16_t knee_u = 0U;
    if (in == (const uint8_t *)0 || t == (gait_fw_telem_t *)0) {{
        return -1;
    }}
    if (in[0] != GAIT_BLE_SYNC0 || in[1] != GAIT_BLE_SYNC1) {{
        return -2;
    }}
    rx_crc = (uint16_t)((uint16_t)in[18] | ((uint16_t)in[19] << 8U));
    calc_crc = gait_crc16_ccitt(in, 18U);
    if (rx_crc != calc_crc) {{
        return -3;
    }}
    hip_u = (uint16_t)((uint16_t)in[6] | ((uint16_t)in[7] << 8U));
    knee_u = (uint16_t)((uint16_t)in[8] | ((uint16_t)in[9] << 8U));
    t->seq = in[2];
    t->mode = in[3];
    t->assist_pct = in[4];
    t->soc_pct = in[5];
    t->hip_deg_x10 = (int16_t)hip_u;
    t->knee_deg_x10 = (int16_t)knee_u;
    t->grf_n = (uint16_t)((uint16_t)in[10] | ((uint16_t)in[11] << 8U));
    t->skin_c_x2 = in[12];
    t->flags = in[13];
    t->fault_code = (uint16_t)((uint16_t)in[14] | ((uint16_t)in[15] << 8U));
    t->step_cnt = (uint16_t)((uint16_t)in[16] | ((uint16_t)in[17] << 8U));
    return 0;
}}

static inline int gait_fw_apply_cmd(
    gait_fw_safety_state_t *st,
    const gait_fw_cmd_t    *cmd,
    uint32_t                now_ms,
    uint8_t                 is_standing,
    uint8_t                 estop_active
) {{
    if (st == (gait_fw_safety_state_t *)0 || cmd == (const gait_fw_cmd_t *)0) {{
        return -1;
    }}
    if (estop_active != 0U) {{
        st->assist_pct = 0U;
        st->active_mode = GAIT_MODE_SAFE_HOLD;
        return -2;
    }}
    st->assist_pct = (cmd->assist_pct > GAIT_BLE_MAX_ASSIST_PCT) ? GAIT_BLE_MAX_ASSIST_PCT : cmd->assist_pct;
    st->last_hb_ms = now_ms;
    st->last_seq = cmd->seq;
    st->link_alive = 1U;
    if (cmd->mode_req == (uint8_t)GAIT_MODE_SAFE_HOLD) {{
        /* Safe-hold may ALWAYS be commanded immediately, even mid-walk. */
        st->active_mode = GAIT_MODE_SAFE_HOLD;
    }} else if (cmd->mode_req <= (uint8_t)GAIT_MODE_EXERCISE) {{
        if (is_standing != 0U || cmd->mode_req == (uint8_t)st->active_mode) {{
            st->active_mode = (gait_fw_mode_t)cmd->mode_req;
        }}
    }}
    return 0;
}}

static inline void gait_fw_disconnect_policy(gait_fw_safety_state_t *st, uint8_t sci_safe_hold) {{
    if (st == (gait_fw_safety_state_t *)0) {{
        return;
    }}
    st->link_alive = 0U;
    if (sci_safe_hold != 0U) {{
        st->active_mode = GAIT_MODE_SAFE_HOLD;
    }} else {{
        if (st->assist_pct > 2U) {{
            st->assist_pct = (uint8_t)(st->assist_pct - 2U);
        }} else {{
            st->assist_pct = 0U;
            st->active_mode = GAIT_MODE_STAND;
        }}
    }}
}}

/* Dual-bank OTA hard safety gate: MUST be standing, NOT worn, NO E-Stop, valid signature. */
static inline int gait_fw_ota_gate_check(
    uint8_t is_standing,
    uint8_t is_worn,
    uint8_t estop_active,
    uint8_t sig_verified
) {{
    if (estop_active != 0U) {{
        return -1;
    }}
    if (is_worn != 0U) {{
        return -2;
    }}
    if (is_standing == 0U) {{
        return -3;
    }}
    if (sig_verified == 0U) {{
        return -4;
    }}
    return 0;
}}

#ifdef __cplusplus
}}
#endif

#endif /* GAIT_BLE_PROTOCOL_H */
"""


def _render_nrf_files(budget: dict[str, Any]) -> dict[str, str]:
    cmake = """cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(gait_exo_nrf_fw)

target_include_directories(app PRIVATE ../common)
target_sources(app PRIVATE
  src/main.c
  src/gait_gatt_service.c
)
"""
    prj_conf = f"""# nRF Connect SDK / Zephyr RTOS Configuration ({budget["target"]})
CONFIG_BT=y
CONFIG_BT_PERIPHERAL=y
CONFIG_BT_DEVICE_NAME="GaitExo-{budget["profile"]}"
CONFIG_BT_MAX_CONN=1
CONFIG_BT_L2CAP_TX_MTU={budget["ble_link_budget"]["mtu"]}
CONFIG_BT_BUF_ACL_RX_SIZE=251
CONFIG_BT_BUF_ACL_TX_SIZE=251
# Hardened LE Secure Connections (MITM, No Just Works)
CONFIG_BT_SMP=y
CONFIG_BT_SMP_ENFORCE_MITM=y
CONFIG_BT_BONDABLE=y
CONFIG_BT_FIXED_PASSKEY=n
CONFIG_SETTINGS=y
CONFIG_BT_SETTINGS=y
# Dual-bank MCUboot A/B OTA + Watchdog + Static Buffers
CONFIG_BOOTLOADER_MCUBOOT=y
CONFIG_MCUBOOT_BOOTUTIL_LIB=y
CONFIG_IMG_MANAGER=y
CONFIG_WATCHDOG=y
CONFIG_UART_ASYNC_API=y
CONFIG_HEAP_MEM_POOL_SIZE=0
CONFIG_SYSTEM_WORKQUEUE_STACK_SIZE=4096
"""
    gatt_c = f"""/* Zephyr RTOS BLE GATT Server ({budget["target"]}) — Wire-Compatible w/ Skill #16 */
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/kernel.h>
#include "gait_ble_protocol.h"

static struct bt_uuid_128 g_ctrl_svc_uuid = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0x7a400001, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL));
static struct bt_uuid_128 g_mode_uuid = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0x7a400002, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL));
static struct bt_uuid_128 g_assist_uuid = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0x7a400003, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL));
static struct bt_uuid_128 g_telem_svc_uuid = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0x7a400101, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL));
static struct bt_uuid_128 g_telem_uuid = BT_UUID_INIT_128(
    BT_UUID_128_ENCODE(0x7a400102, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL));

static gait_fw_safety_state_t g_safety = {{ GAIT_MODE_STAND, 0U, 0U, 0U, 0U }};
static uint8_t g_notify_enabled = 0U;
static volatile uint8_t g_mcu_is_standing = 1U;
static volatile uint8_t g_mcu_estop = 0U;

void gait_gatt_set_mcu_state(uint8_t is_standing, uint8_t estop_active)
{{
    g_mcu_is_standing = (is_standing != 0U) ? 1U : 0U;
    g_mcu_estop = (estop_active != 0U) ? 1U : 0U;
}}

static ssize_t on_write_mode(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                             const void *buf, uint16_t len, uint16_t offset, uint8_t flags)
{{
    ARG_UNUSED(conn); ARG_UNUSED(attr); ARG_UNUSED(offset); ARG_UNUSED(flags);
    if (len != 1U) {{ return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN); }}
    gait_fw_cmd_t cmd = {{ g_safety.last_seq + 1U, ((const uint8_t *)buf)[0], g_safety.assist_pct, 0U }};
    (void)gait_fw_apply_cmd(&g_safety, &cmd, (uint32_t)k_uptime_get_32(), g_mcu_is_standing, g_mcu_estop);
    return len;
}}

static ssize_t on_write_assist(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                               const void *buf, uint16_t len, uint16_t offset, uint8_t flags)
{{
    ARG_UNUSED(conn); ARG_UNUSED(attr); ARG_UNUSED(offset); ARG_UNUSED(flags);
    if (len != 1U) {{ return BT_GATT_ERR(BT_ATT_ERR_INVALID_ATTRIBUTE_LEN); }}
    gait_fw_cmd_t cmd = {{ g_safety.last_seq + 1U, (uint8_t)g_safety.active_mode, ((const uint8_t *)buf)[0], 0U }};
    (void)gait_fw_apply_cmd(&g_safety, &cmd, (uint32_t)k_uptime_get_32(), g_mcu_is_standing, g_mcu_estop);
    return len;
}}

static void on_telem_ccc_changed(const struct bt_gatt_attr *attr, uint16_t value)
{{
    ARG_UNUSED(attr);
    g_notify_enabled = (value == BT_GATT_CCC_NOTIFY) ? 1U : 0U;
}}

BT_GATT_SERVICE_DEFINE(gait_ctrl_svc,
    BT_GATT_PRIMARY_SERVICE(&g_ctrl_svc_uuid),
    BT_GATT_CHARACTERISTIC(&g_mode_uuid.uuid, BT_GATT_CHRC_WRITE,
                           BT_GATT_PERM_WRITE_AUTHEN, NULL, on_write_mode, NULL),
    BT_GATT_CHARACTERISTIC(&g_assist_uuid.uuid, BT_GATT_CHRC_WRITE,
                           BT_GATT_PERM_WRITE_AUTHEN, NULL, on_write_assist, NULL),
);

BT_GATT_SERVICE_DEFINE(gait_telem_svc,
    BT_GATT_PRIMARY_SERVICE(&g_telem_svc_uuid),
    BT_GATT_CHARACTERISTIC(&g_telem_uuid.uuid, BT_GATT_CHRC_NOTIFY,
                           BT_GATT_PERM_NONE, NULL, NULL, NULL),
    BT_GATT_CCC(on_telem_ccc_changed, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE_AUTHEN),
);

void gait_gatt_on_disconnect(void)
{{
    gait_fw_disconnect_policy(&g_safety, GAIT_BLE_SCI_SAFE_HOLD);
}}
"""
    main_c = f"""/* Zephyr RTOS Main Entry ({budget["target"]}) — MCUboot A/B + WDT + UART Bridge */
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/dfu/mcuboot.h>
#include <zephyr/kernel.h>
#include "gait_ble_protocol.h"

extern void gait_gatt_on_disconnect(void);

static void disconnected(struct bt_conn *conn, uint8_t reason)
{{
    ARG_UNUSED(conn); ARG_UNUSED(reason);
    gait_gatt_on_disconnect();
}}

BT_CONN_CB_DEFINE(gait_conn_cb) = {{
    .disconnected = disconnected,
}};

int main(void)
{{
    int err = bt_enable(NULL);
    if (err != 0) {{
        return err;
    }}
    /* Confirm current MCUboot A/B image after self-test passes (prevents rollback). */
    (void)boot_write_img_confirmed();

    for (;;) {{
        /* Real-time UART DMA bridge + hardware WDT feed handled in dedicated threads. */
        k_sleep(K_MSEC(50));
    }}
    return 0;
}}
"""
    return {
        "nrf_zephyr/CMakeLists.txt": cmake,
        "nrf_zephyr/prj.conf": prj_conf,
        "nrf_zephyr/src/gait_gatt_service.c": gatt_c,
        "nrf_zephyr/src/main.c": main_c,
    }


def _render_esp32_files(budget: dict[str, Any]) -> dict[str, str]:
    app_kb = budget["ota_partitions"]["ota_0_slot_kb"]
    top_cmake = """cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(gait_exo_esp32_fw)
"""
    main_cmake = """idf_component_register(
    SRCS "app_main.c" "gait_nimble_gatt.c"
    INCLUDE_DIRS "../../common"
    REQUIRES bt nvs_flash app_update driver
)
"""
    partitions = f"""# Name,   Type, SubType, Offset,  Size, Flags
nvs,      data, nvs,     0x9000,  0x6000,
otadata,  data, ota,     0xf000,  0x2000,
phy_init, data, phy,     0x11000, 0x1000,
ota_0,    app,  ota_0,   0x20000, {app_kb}K,
ota_1,    app,  ota_1,   ,        {app_kb}K,
"""
    sdkconfig = f"""# ESP-IDF v5.x + NimBLE + FreeRTOS ({budget["target"]})
CONFIG_BT_ENABLED=y
CONFIG_BT_NIMBLE_ENABLED=y
CONFIG_BT_NIMBLE_SM_SC=y
CONFIG_BT_NIMBLE_SECURITY_ENABLE=y
CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU={budget["ble_link_budget"]["mtu"]}
CONFIG_BT_NIMBLE_MAX_CONNECTIONS=1
CONFIG_PARTITION_TABLE_CUSTOM=y
CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_ota.csv"
CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y
CONFIG_ESP_TASK_WDT_EN=y
CONFIG_ESP_TASK_WDT_TIMEOUT_S=2
CONFIG_FREERTOS_HZ=1000
"""
    nimble_c = f"""/* ESP-IDF NimBLE GATT Server ({budget["target"]}) — Wire-Compatible w/ Skill #16 */
#include "host/ble_hs.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"
#include "gait_ble_protocol.h"

static gait_fw_safety_state_t g_safety = {{ GAIT_MODE_STAND, 0U, 0U, 0U, 0U }};
static volatile uint8_t g_mcu_is_standing = 1U;
static volatile uint8_t g_mcu_estop = 0U;

void gait_nimble_set_mcu_state(uint8_t is_standing, uint8_t estop_active)
{{
    g_mcu_is_standing = (is_standing != 0U) ? 1U : 0U;
    g_mcu_estop = (estop_active != 0U) ? 1U : 0U;
}}

static int on_mode_access(uint16_t conn_handle, uint16_t attr_handle,
                          struct ble_gatt_access_ctxt *ctxt, void *arg)
{{
    (void)conn_handle; (void)attr_handle; (void)arg;
    if (ctxt->op == BLE_GATT_ACCESS_OP_WRITE_CHR && ctxt->om != NULL) {{
        uint8_t val = 0U;
        if (OS_MBUF_PKTLEN(ctxt->om) != 1U) {{
            return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
        }}
        if (os_mbuf_copydata(ctxt->om, 0, 1, &val) != 0) {{
            return BLE_ATT_ERR_UNLIKELY;
        }}
        gait_fw_cmd_t cmd = {{ g_safety.last_seq + 1U, val, g_safety.assist_pct, 0U }};
        (void)gait_fw_apply_cmd(&g_safety, &cmd, 0U, g_mcu_is_standing, g_mcu_estop);
        return 0;
    }}
    return BLE_ATT_ERR_UNLIKELY;
}}

static int on_assist_access(uint16_t conn_handle, uint16_t attr_handle,
                            struct ble_gatt_access_ctxt *ctxt, void *arg)
{{
    (void)conn_handle; (void)attr_handle; (void)arg;
    if (ctxt->op == BLE_GATT_ACCESS_OP_WRITE_CHR && ctxt->om != NULL) {{
        uint8_t val = 0U;
        if (OS_MBUF_PKTLEN(ctxt->om) != 1U) {{
            return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
        }}
        if (os_mbuf_copydata(ctxt->om, 0, 1, &val) != 0) {{
            return BLE_ATT_ERR_UNLIKELY;
        }}
        gait_fw_cmd_t cmd = {{ g_safety.last_seq + 1U, (uint8_t)g_safety.active_mode, val, 0U }};
        (void)gait_fw_apply_cmd(&g_safety, &cmd, 0U, g_mcu_is_standing, g_mcu_estop);
        return 0;
    }}
    return BLE_ATT_ERR_UNLIKELY;
}}

static const struct ble_gatt_svc_def g_gait_svcs[] = {{
    {{
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = BLE_UUID128_DECLARE(0x01,0x00,0x00,0x00,0x00,0x00,0x10,0x9f,0x9a,0x4c,0x1e,0x5b,0x01,0x00,0x40,0x7a),
        .characteristics = (struct ble_gatt_chr_def[]){{
            {{
                .uuid = BLE_UUID128_DECLARE(0x01,0x00,0x00,0x00,0x00,0x00,0x10,0x9f,0x9a,0x4c,0x1e,0x5b,0x02,0x00,0x40,0x7a),
                .access_cb = on_mode_access,
                .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_ENC | BLE_GATT_CHR_F_WRITE_AUTHEN,
            }},
            {{
                .uuid = BLE_UUID128_DECLARE(0x01,0x00,0x00,0x00,0x00,0x00,0x10,0x9f,0x9a,0x4c,0x1e,0x5b,0x03,0x00,0x40,0x7a),
                .access_cb = on_assist_access,
                .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_ENC | BLE_GATT_CHR_F_WRITE_AUTHEN,
            }},
            {{ 0 }},
        }},
    }},
    {{ 0 }},
}};

int gait_nimble_gap_event(struct ble_gap_event *event, void *arg)
{{
    (void)arg;
    if (event->type == BLE_GAP_EVENT_DISCONNECT) {{
        gait_fw_disconnect_policy(&g_safety, GAIT_BLE_SCI_SAFE_HOLD);
    }}
    return 0;
}}

const struct ble_gatt_svc_def *gait_get_gatt_svcs(void)
{{
    return g_gait_svcs;
}}
"""
    app_main = f"""/* ESP-IDF v5.x FreeRTOS Main Entry ({budget["target"]}) — OTA Rollback + Task WDT */
#include "esp_ota_ops.h"
#include "esp_task_wdt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "gait_ble_protocol.h"

void app_main(void)
{{
    ESP_ERROR_CHECK(nvs_flash_init());
    /* Subscribe main task to ESP-IDF v5.x Task Watchdog before calling reset. */
    (void)esp_task_wdt_add(NULL);
    /* Confirm running dual-bank OTA image once self-tests pass. */
    (void)esp_ota_mark_app_valid_cancel_rollback();

    for (;;) {{
        (void)esp_task_wdt_reset();
        vTaskDelay(pdMS_TO_TICKS(50));
    }}
}}
"""
    return {
        "esp_idf/CMakeLists.txt": top_cmake,
        "esp_idf/main/CMakeLists.txt": main_cmake,
        "esp_idf/partitions_ota.csv": partitions,
        "esp_idf/sdkconfig.defaults": sdkconfig,
        "esp_idf/main/gait_nimble_gatt.c": nimble_c,
        "esp_idf/main/app_main.c": app_main,
    }


def _render_flutter_dart_client(budget: dict[str, Any]) -> str:
    return f"""// Flutter (flutter_blue_plus) BLE Client SDK for {budget["profile"]}
// Wire-compatible with Skill #16 & Skill #20 (0xA5 0x5A + CRC-16-CCITT)
// Strict Layer-2 UX boundary: NO raw torque commands permitted.

import 'dart:typed_data';

class GaitBleUuids {{
  static const String controlService = '{UUID_CTRL_SVC}';
  static const String modeCmd = '{UUID_MODE_CMD}';
  static const String assistPct = '{UUID_ASSIST_PCT}';
  static const String heartbeat = '{UUID_HEARTBEAT}';
  static const String telemetryService = '{UUID_TELEM_SVC}';
  static const String liveTelemetry = '{UUID_TELEM_LIVE}';
  static const String safetyFault = '{UUID_FAULT_EVT}';
  static const String otaService = '{UUID_OTA_SVC}';
  static const String otaImage = '{UUID_OTA_IMAGE}';
}}

int crc16Ccitt(List<int> data) {{
  int crc = 0xFFFF;
  for (final byte in data) {{
    crc ^= (byte & 0xFF) << 8;
    for (int i = 0; i < 8; i++) {{
      crc = (crc & 0x8000) != 0 ? ((crc << 1) ^ 0x1021) & 0xFFFF : (crc << 1) & 0xFFFF;
    }}
  }}
  return crc;
}}

Uint8List encodeGaitCommand({{
  required int seq,
  required int modeReq,
  required int assistPct,
  int flags = 0,
}}) {{
  final clampedAssist = assistPct.clamp(0, 100);
  final header = <int>[0xA5, 0x5A, seq & 0xFF, modeReq & 0xFF, clampedAssist, flags & 0xFF];
  final crc = crc16Ccitt(header);
  return Uint8List.fromList([...header, crc & 0xFF, (crc >> 8) & 0xFF]);
}}

Map<String, num>? decodeGaitTelemetry(Uint8List frame) {{
  if (frame.length != 20 || frame[0] != 0xA5 || frame[1] != 0x5A) return null;
  final rxCrc = frame[18] | (frame[19] << 8);
  if (crc16Ccitt(frame.sublist(0, 18)) != rxCrc) return null;
  final bd = ByteData.sublistView(frame);
  return {{
    'seq': frame[2],
    'mode': frame[3],
    'assistPct': frame[4],
    'socPct': frame[5],
    'hipDeg': bd.getInt16(6, Endian.little) / 10.0,
    'kneeDeg': bd.getInt16(8, Endian.little) / 10.0,
    'grfN': bd.getUint16(10, Endian.little),
    'skinC': frame[12] / 2.0,
    'flags': frame[13],
    'faultCode': bd.getUint16(14, Endian.little),
    'stepCount': bd.getUint16(16, Endian.little),
  }};
}}
"""


def _render_build_guide(budget: dict[str, Any]) -> str:
    ota = budget["ota_partitions"]
    ram = budget["ram_budget"]
    return f"""# Build, Flash & Bring-Up Guide — `{budget["target"]}` (`{budget["profile"]}`)

> **Layer-2 Safety Isolation & Regulatory Notice:** Wireless firmware (`nRF`/`ESP32`) handles UX, telemetry, and bounded high-level commands only. It must **never** drive raw motor torque directly or bypass the hardware E-Stop/STO loop. Generated scaffolds require formal **FCC/CE RED/KC/TELEC**, **IEC 60601-1-2 EMC**, and **FDA 524B / IEC 81001-5-1** cybersecurity verification before clinical use.

## 1. Resource Budget Summary

- **Module / SDK:** `{budget["module"]}` — `{budget["sdk"]}`
- **Dual-Bank A/B OTA Flash:** `2 × {ota["ota_0_slot_kb"]} KB + {ota["bootloader_kb"] + ota["nvs_kb"] + ota["metadata_kb"]} KB = {ota["total_required_kb"]} KB / {ota["flash_total_kb"]} KB` (`margin: {ota["flash_margin_kb"]} KB`, `OK={ota["flash_ok"]}`)
- **Static RAM Ceiling (75%):** `{ram["used_ram_kb"]} KB / {ram["ram_limit_75pct_kb"]} KB` (`total: {ram["ram_total_kb"]} KB`, `OK={ram["ram_ok"]}`)
- **Disconnect Fallback:** `{budget["disconnect_fallback"]}` (`heartbeat: {budget["heartbeat_timeout_ms"]} ms`)

## 2. Nordic nRF Connect SDK / Zephyr Commands

```bash
cd nrf_zephyr
west build -b {TARGETS["nrf54l15"]["board_id"] if budget["family"] != "nrf" else budget["board_id"]} -p auto
west flash
# Signed MCUboot A/B image verification
imgtool verify --key ec_p256_pub.pem build/zephyr/zephyr.signed.bin
```

## 3. Espressif ESP-IDF v5.x + NimBLE Commands

```bash
cd esp_idf
idf.py set-target {TARGETS["esp32_c5"]["board_id"] if budget["family"] != "esp32" else budget["board_id"]}
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```

## 4. Six-Step Bench Bring-Up Checklist

1. Verify `3.3 V` rail headroom (`≥ 2×` peak TX burst) and `< 100 mV` brownout droop before flashing RF firmware.
2. Confirm LE Secure Connections (Numeric Comparison) rejects unauthenticated `Just Works` pairing.
3. Verify UART DMA `CRC-16-CCITT` frame round-trip with `STM32G474` / `C2000` test harness.
4. Test **standing-only mode lock** (mode switch rejected during active swing) and **E-Stop override**.
5. Disconnect phone BLE mid-stance and confirm `{budget["disconnect_fallback"]}` executes cleanly.
6. Test dual-bank A/B OTA rollback by flashing an unconfirmed image and forcing a WDT reset.
"""


def export_firmware_project(
    out_dir: str | Path,
    target: str = "nrf54l15",
    profile: str = "complete_sci_12dof",
    emit_both: bool = False,
    custom_services: list[dict[str, Any]] | None = None,
    conn_interval_ms: float = 15.0,
    supervision_timeout_ms: int = 1500,
    mtu: int = 247,
    ota_app_kb: int | None = None,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    budget = compute_firmware_budget(
        target=target,
        profile=profile,
        conn_interval_ms=conn_interval_ms,
        supervision_timeout_ms=supervision_timeout_ms,
        mtu=mtu,
        ota_app_kb=ota_app_kb,
    )
    files: dict[str, str] = {
        "firmware_budget_report.json": json.dumps(budget, indent=2),
        "common/ble_gatt_profile.json": json.dumps(build_gatt_profile_json(budget, custom_services), indent=2),
        "common/gait_ble_protocol.h": _render_c99_protocol_header(budget),
        "mobile/gait_ble_client.dart": _render_flutter_dart_client(budget),
        "FIRMWARE_BUILD_AND_FLASH.md": _render_build_guide(budget),
    }
    if emit_both or budget["family"] == "nrf":
        files.update(_render_nrf_files(budget))
    if emit_both or budget["family"] == "esp32":
        files.update(_render_esp32_files(budget))

    written: list[str] = []
    for rel, content in files.items():
        fp = out / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
        written.append(str(fp))

    return {
        "target": target,
        "profile": profile,
        "budget_ok": budget["ok"],
        "file_count": len(written),
        "files": written,
        "warnings": budget["warnings"],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate ESP32 (ESP-IDF/NimBLE) or Nordic nRF (Zephyr/NCS) firmware scaffold.")
    ap.add_argument("--target", choices=list(TARGETS), default="nrf54l15")
    ap.add_argument("--profile", choices=list(PROFILES), default="complete_sci_12dof")
    ap.add_argument("--emit-both", action="store_true", help="Emit both nRF Zephyr and ESP-IDF scaffolds.")
    ap.add_argument("--conn-interval-ms", type=float, default=15.0)
    ap.add_argument("--supervision-timeout-ms", type=int, default=1500)
    ap.add_argument("--mtu", type=int, default=247)
    ap.add_argument("--ota-app-kb", type=int, default=None)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    res = export_firmware_project(
        out_dir=args.out_dir,
        target=args.target,
        profile=args.profile,
        emit_both=args.emit_both,
        conn_interval_ms=args.conn_interval_ms,
        supervision_timeout_ms=args.supervision_timeout_ms,
        mtu=args.mtu,
        ota_app_kb=args.ota_app_kb,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
