#!/usr/bin/env python3
"""
Unified Mission-Control Telemetry Architecture, Bandwidth/Latency Analyzer,
Zero-Heap C99 Hub Header Exporter & Offline Control-Room Dashboard Generator.

Pure Python 3 standard library ONLY.
Answers the critical real-time monitoring question cleanly:
  - BLE 6.0 (15-30 ms latency, 20-50 Hz) is great for mobile/therapist UI, NOT for 1 kHz control loops.
  - Classic MCU SWD Halt/Breakpoints MUST NEVER be used on a live powered robot (CPU freeze -> torque runaway!).
  - Instead use a 3-Tier Non-Blocking Telemetry Architecture:
      1) Bench FOC Oscilloscope : SEGGER RTT over SWD (<2 us CPU, ~0.05 ms, zero halt!)
      2) Clinical Control Room : EtherCAT / 100BASE-TX UDP (J_ETH1, 0.5 ms, 1 kHz) or USB-C CDC/Bulk (1.0 ms)
      3) Lossless Black-Box    : microSD DMA Ring-Buffer (500 Hz, 32-64 GB SLC/pSLC)
      4) Mobile / Therapist UI : BLE 6.0 nRF54L15 (20-50 Hz decimated, 15-30 ms)
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


TRANSPORTS: List[Dict[str, Any]] = [
    {
        "key": "swd_halt_debug",
        "name": "MCU SWD Halt / Breakpoint (디버그 정지)",
        "tier": "FORBIDDEN_LIVE",
        "typical_latency_ms": 999.0,
        "cpu_overhead_us": 1e6,
        "max_rate_hz": 0,
        "capacity_mbps": 0.0,
        "live_safe": False,
        "recommended_use": "절대 금지 — CPU 정지 시 PWM 홀드/제어 상실로 환자 안전사고 위험",
    },
    {
        "key": "segger_rtt_swd",
        "name": "SEGGER RTT (Zero-Halt SWD Ring Buffer)",
        "tier": "Tier-1 Bench FOC Scope",
        "typical_latency_ms": 0.05,
        "cpu_overhead_us": 1.8,
        "max_rate_hz": 5000,
        "capacity_mbps": 12.0,
        "live_safe": True,
        "recommended_use": "실험실 벤치에서 FOC 전류(Iq/Id)·위상·열폭주 무정지 오실로스코프",
    },
    {
        "key": "ethercat_udp_rj45",
        "name": "EtherCAT / 100BASE-TX UDP (J_ETH1 CAT6A)",
        "tier": "Tier-1 Clinical Control Room",
        "typical_latency_ms": 0.50,
        "cpu_overhead_us": 6.5,
        "max_rate_hz": 4000,
        "capacity_mbps": 100.0,
        "live_safe": True,
        "recommended_use": "병원 통합 관제실(Foxglove/PlotJuggler) 1 kHz 전 센서 실시간 스트리밍",
    },
    {
        "key": "canfd_tap",
        "name": "CAN-FD 5 Mbps Bus Tap (J_CAN_L/R)",
        "tier": "Tier-2 Subsystem Bus Monitor",
        "typical_latency_ms": 0.80,
        "cpu_overhead_us": 4.0,
        "max_rate_hz": 1000,
        "capacity_mbps": 5.0,
        "live_safe": True,
        "recommended_use": "관절 드라이버·FootGRF·BMS 프레임 직접 패시브 스니핑 (8B 열 텔레메트리 포함)",
    },
    {
        "key": "usbc_cdc_bulk",
        "name": "USB-C CDC/Bulk (J_USBC, COBS+CRC16)",
        "tier": "Tier-1 Wired Lab Monitor",
        "typical_latency_ms": 1.00,
        "cpu_overhead_us": 8.0,
        "max_rate_hz": 1000,
        "capacity_mbps": 12.0,
        "live_safe": True,
        "recommended_use": "유선 노트북 직결 1 kHz 관제 (GaitLite-W1 및 현장 점검용)",
    },
    {
        "key": "microsd_dma",
        "name": "microSD DMA Ring-Buffer (Hirose DM3AT)",
        "tier": "Tier-2 Lossless Black-Box",
        "typical_latency_ms": 2.00,
        "cpu_overhead_us": 3.5,
        "max_rate_hz": 500,
        "capacity_mbps": 10.0,
        "live_safe": True,
        "recommended_use": "야외 보행 전 센서 무손실 500 Hz 저장 (AES-256-GCM, 47µF 홀드업)",
    },
    {
        "key": "ble6_ui",
        "name": "BLE 6.0 (nRF54L15 Co-Processor)",
        "tier": "Tier-3 Mobile / Therapist UI",
        "typical_latency_ms": 22.00,
        "cpu_overhead_us": 1.0,
        "max_rate_hz": 50,
        "capacity_mbps": 1.4,
        "live_safe": True,
        "recommended_use": "스마트폰/태블릿 20–50 Hz 요약 상태·모드 전환·알람 (제어 루프 외부 격리)",
    },
]


ROBOT_FRAME_SPECS: Dict[str, Dict[str, Any]] = {
    "exo_12dof": {
        "n_joints": 12,
        "n_imus": 15,
        "n_grf_channels": 8,
        "n_temp_channels": 20,  # 12x stator/FET/brd + hub + 2x skin + 4x BMS + regen
        "n_bms_cells": 15,
        "header_bytes": 16,     # sync + seq + ts_us + mode + sto_flags + fault_mask
        "crc_bytes": 2,         # CRC-16-CCITT
        "default_rate_hz": 1000,
    },
    "gaitlite_w1": {
        "n_joints": 2,
        "n_imus": 3,
        "n_grf_channels": 0,
        "n_temp_channels": 7,   # 2x FET + 2x stator + brd + skin TMP117 + BMS
        "n_bms_cells": 6,
        "header_bytes": 16,
        "crc_bytes": 2,
        "default_rate_hz": 1000,
    },
}

TEMP_CHANNEL_NAMES: Dict[str, List[str]] = {
    "exo_12dof": [
        "GAIT_TEMP_BACKPACK_HUB_PCB",
        "GAIT_TEMP_BACKPACK_AMBIENT_INTAKE",
        "GAIT_TEMP_BACKPACK_SKIN_CONTACT",
        "GAIT_TEMP_REGEN_RESISTOR",
        "GAIT_TEMP_BMS_CELL_GRP1",
        "GAIT_TEMP_BMS_CELL_GRP2",
        "GAIT_TEMP_BMS_CELL_GRP3",
        "GAIT_TEMP_BMS_MOSFET",
        "GAIT_TEMP_L_HIP_STATOR",
        "GAIT_TEMP_L_KNEE_STATOR",
        "GAIT_TEMP_L_ANKLE_STATOR",
        "GAIT_TEMP_R_HIP_STATOR",
        "GAIT_TEMP_R_KNEE_STATOR",
        "GAIT_TEMP_R_ANKLE_STATOR",
        "GAIT_TEMP_L_HIP_MOSFET",
        "GAIT_TEMP_L_KNEE_MOSFET",
        "GAIT_TEMP_R_HIP_MOSFET",
        "GAIT_TEMP_R_KNEE_MOSFET",
        "GAIT_TEMP_L_ANKLE_FOOT_PCB",
        "GAIT_TEMP_R_ANKLE_FOOT_PCB",
    ],
    "gaitlite_w1": [
        "GAIT_TEMP_WAIST_MAIN_PCB",
        "GAIT_TEMP_WAIST_SKIN_TMP117",
        "GAIT_TEMP_BMS_PACK_NTC",
        "GAIT_TEMP_L_HIP_STATOR",
        "GAIT_TEMP_L_HIP_MOSFET",
        "GAIT_TEMP_R_HIP_STATOR",
        "GAIT_TEMP_R_HIP_MOSFET",
    ],
}


def get_sensor_aggregation_pipeline(profile: str = "exo_12dof") -> List[Dict[str, Any]]:
    """Return end-to-end inbound bus -> MCU DMA/ISR -> double-buffer -> outbound monitoring map."""
    if profile == "gaitlite_w1":
        return [
            {
                "source": "Waist Mainboard Local IMU",
                "connector_bus": "SPI1 (On-board, 10 MHz)",
                "sensors": "ICM-42688-P (ax/ay/az, gx/gy/gz)",
                "rate_hz": 1000,
                "mcu_ingest": "DMA1_Stream0 (Circular)",
                "nvic_prio": 2,
                "outbound_slot": "imus[0]",
            },
            {
                "source": "Waist Local Temp & Skin Probe",
                "connector_bus": "I2C1 (400 kHz + J_TEMP)",
                "sensors": "TMP1075 PCB + TMP117 Skin Contact (41C STO)",
                "rate_hz": 20,
                "mcu_ingest": "DMA1_Stream1 (Polled Timer)",
                "nvic_prio": 6,
                "outbound_slot": "temps_deci_c[0..1]",
            },
            {
                "source": "L/R Hip Joint Drivers (2-DOF)",
                "connector_bus": "On-board ADC + SPI/FOC",
                "sensors": "AS5047P q/dq, Iq/Vd/Vq, Stator/MOSFET NTC",
                "rate_hz": 1000,
                "mcu_ingest": "ADC1/2 DMA + FOC ISR (20 kHz decimated)",
                "nvic_prio": 1,
                "outbound_slot": "joints[0..1], imus[1..2], temps_deci_c[3..6]",
            },
            {
                "source": "GaitLite-BMS-6S Pack",
                "connector_bus": "I2C2 / SMBus (J_BMS)",
                "sensors": "6S cell_mv, pack_mv, pack_ma, SoC, BMS NTC",
                "rate_hz": 50,
                "mcu_ingest": "I2C2 DMA Snapshot",
                "nvic_prio": 7,
                "outbound_slot": "bms, cell_mv[0..5], temps_deci_c[2]",
            },
            {
                "source": "Waist Physical Buttons & E-Stop",
                "connector_bus": "J_HMI_PANEL (6P JST-GH) + HW STO",
                "sensors": "PWR/MODE/ARM/E-STOP switches (ESD+1k+100nF)",
                "rate_hz": 200,
                "mcu_ingest": "EXTI + 5 ms Debounce Timer (STO hardwired)",
                "nvic_prio": 0,
                "outbound_slot": "mode, sto_flags, fault_mask",
            },
        ]
    return [
        {
            "source": "Backpack PelvicHub Local IMU/Mag",
            "connector_bus": "SPI1 (10 MHz) + I2C1 (400 kHz)",
            "sensors": "ICM-42688-P (ax/ay/az, gx/gy/gz) + BMM350",
            "rate_hz": 1000,
            "mcu_ingest": "DMA1_Stream0 (Circular)",
            "nvic_prio": 2,
            "outbound_slot": "imus[0]",
        },
        {
            "source": "Backpack Local Temp / Skin / Intake",
            "connector_bus": "I2C1 (400 kHz) + ADC3",
            "sensors": "TMP1075 Hub PCB + Ambient Intake + TMP117 Skin + Regen NTC",
            "rate_hz": 20,
            "mcu_ingest": "I2C1 DMA + ADC3 Timer Trigger",
            "nvic_prio": 6,
            "outbound_slot": "temps_deci_c[0..3]",
        },
        {
            "source": "12x JointRing-6L Actuators (L/R Legs)",
            "connector_bus": "FDCAN1 (Left) / FDCAN2 (Right) 5 Mbps",
            "sensors": "12x AS5047P q/dq, FOC tau/Iq/Vd/Vq, 12x IMU, Stator/MOSFET Temp (muxed 20 Hz)",
            "rate_hz": 1000,
            "mcu_ingest": "FDCAN Rx FIFO0/1 HW Filter + DMA Copy",
            "nvic_prio": 1,
            "outbound_slot": "joints[0..11], imus[1..12], temps_deci_c[8..17]",
        },
        {
            "source": "2x FootGRF-4L Sole Boards (L/R)",
            "connector_bus": "FDCAN1 / FDCAN2 (J_BUS 4P, 5 Mbps)",
            "sensors": "8x Load-Cell GRF (Heel/Mid/Fore/Toe), 2x IMU, 2x Foot PCB Temp",
            "rate_hz": 1000,
            "mcu_ingest": "FDCAN Rx FIFO1 (ID 0x310/0x320)",
            "nvic_prio": 2,
            "outbound_slot": "grf_deci_n[0..7], imus[13..14], temps_deci_c[18..19]",
        },
        {
            "source": "Exo-BMS-Charger-4L (48 V 15S4P)",
            "connector_bus": "FDCAN3 (Isolated, 1 Mbps)",
            "sensors": "15x cell_mv, pack_mv, pack_ma, SoC, 3x cell-grp NTC + BMS MOSFET NTC",
            "rate_hz": 50,
            "mcu_ingest": "FDCAN3 Rx FIFO (ID 0x410..0x414)",
            "nvic_prio": 7,
            "outbound_slot": "bms, cell_mv[0..14], temps_deci_c[4..7]",
        },
        {
            "source": "Backpack F_PANEL & Ø40 E-Stop",
            "connector_bus": "J_HMI_PANEL (8P JST-GH) + HW STO",
            "sensors": "PWR/STAND/WALK/PAUSE/SIT + Dual-Channel STO (<2 ms)",
            "rate_hz": 200,
            "mcu_ingest": "GPIO EXTI + 5 ms Debounce (STO bypasses MCU)",
            "nvic_prio": 0,
            "outbound_slot": "mode, sto_flags, fault_mask",
        },
        {
            "source": "CrutchUI-2L Smart Pod (Optional)",
            "connector_bus": "J_CRUTCH (RS-485 1 Mbps, IP54 Cap OK)",
            "sensors": "GO/STEP, STOP, MODE buttons + 3x LED ACK",
            "rate_hz": 100,
            "mcu_ingest": "USART2 DMA + 470R Failsafe Bias",
            "nvic_prio": 5,
            "outbound_slot": "mode (Tier-3 priority)",
        },
    ]


def compute_frame_bytes(profile: str) -> Dict[str, int]:
    spec = ROBOT_FRAME_SPECS[profile]
    joint_b = spec["n_joints"] * 12   # q(i16), dq(i16), tau(i16), iq(i16), vd(i16), vq(i16)
    imu_b = spec["n_imus"] * 12       # ax,ay,az,gx,gy,gz (i16)
    grf_b = spec["n_grf_channels"] * 2
    temp_b = spec["n_temp_channels"] * 2  # 0.1 C int16
    bms_b = 8 + spec["n_bms_cells"] * 2
    total_raw = spec["header_bytes"] + joint_b + imu_b + grf_b + temp_b + bms_b + spec["crc_bytes"]
    # Worst-case COBS framing overhead: ~1 byte per 254 bytes + delimiter
    total_cobs = total_raw + (total_raw // 254) + 2
    return {
        "header": spec["header_bytes"],
        "joints": joint_b,
        "imus": imu_b,
        "grf": grf_b,
        "thermals": temp_b,
        "bms": bms_b,
        "crc16": spec["crc_bytes"],
        "total_raw_bytes": total_raw,
        "total_cobs_bytes": total_cobs,
    }


def analyze_telemetry_architecture(profile: str, rate_hz: int = 1000, allow_swd_halt: bool = False) -> Dict[str, Any]:
    fb = compute_frame_bytes(profile)
    rows: List[Dict[str, Any]] = []
    for tr in TRANSPORTS:
        eff_rate = min(rate_hz, tr["max_rate_hz"]) if tr["max_rate_hz"] > 0 else 0
        bps = fb["total_cobs_bytes"] * 8 * eff_rate
        mbps = bps / 1e6
        util_pct = (mbps / tr["capacity_mbps"] * 100.0) if tr["capacity_mbps"] > 0 else 999.0
        fits_full_rate = tr["live_safe"] and tr["max_rate_hz"] >= rate_hz and util_pct <= 70.0
        rows.append({
            **tr,
            "effective_rate_hz": eff_rate,
            "required_mbps": round(mbps, 3),
            "utilization_pct": round(util_pct, 2),
            "fits_full_rate_1khz": fits_full_rate,
        })

    # Safety invariants
    forbid_swd_halt_live = not allow_swd_halt
    # Verify latency ordering across safe transports: RTT < EtherCAT < CAN-FD < USB-C < microSD < BLE
    lat = {r["key"]: r["typical_latency_ms"] for r in rows}
    latency_monotonic = (
        lat["segger_rtt_swd"] < lat["ethercat_udp_rj45"] < lat["canfd_tap"]
        < lat["usbc_cdc_bulk"] < lat["microsd_dma"] < lat["ble6_ui"]
    )
    return {
        "profile": profile,
        "target_rate_hz": rate_hz,
        "frame_breakdown": fb,
        "forbid_swd_halt_live": forbid_swd_halt_live,
        "latency_monotonic_ok": latency_monotonic,
        "transports": rows,
        "all_safety_ok": forbid_swd_halt_live and latency_monotonic,
    }


def emit_c99_telemetry_header(out_path: Path, profile: str = "exo_12dof") -> Path:
    spec = ROBOT_FRAME_SPECS[profile]
    fb = compute_frame_bytes(profile)
    temp_names = TEMP_CHANNEL_NAMES[profile]
    if len(temp_names) != spec["n_temp_channels"]:
        raise ValueError(f"Temp channel count mismatch for {profile}")
    enum_lines = "\n".join(f"    {name} = {idx}," for idx, name in enumerate(temp_names))
    grf_field = "    int16_t grf_deci_n[GAIT_TLM_N_GRF];\n" if spec["n_grf_channels"] > 0 else ""
    code = f"""/* Auto-generated zero-heap C99 Unified Telemetry Hub Header ({profile})
 * End-to-end Backpack MCU sensor/temperature aggregation -> lock-free double-buffer
 * -> non-blocking multi-transport fan-out:
 *   Inbound Fast   : Local IMU (SPI1 DMA), JointRing-6L & FootGRF-4L (FDCAN 5 Mbps)
 *   Inbound Slow   : Temp/Skin TMP117/NTC (20 Hz muxed), BMS cells/NTC (50 Hz)
 *   Tier-1 Bench   : SEGGER RTT over SWD (<2 us CPU, ZERO HALT — NO breakpoints!)
 *   Tier-1 Control : EtherCAT / 100BASE-TX UDP (J_ETH1) or USB-C CDC (J_USBC)
 *   Tier-2 Storage : microSD DMA Ring-Buffer (500 Hz lossless)
 *   Tier-3 UI      : BLE 6.0 nRF54L15 (decimated 20-50 Hz, UI only)
 */
#ifndef GAIT_TELEMETRY_HUB_H_
#define GAIT_TELEMETRY_HUB_H_

#include <stdint.h>
#include <stddef.h>

#define GAIT_TLM_N_JOINTS       ({spec['n_joints']}u)
#define GAIT_TLM_N_IMUS         ({spec['n_imus']}u)
#define GAIT_TLM_N_GRF          ({spec['n_grf_channels']}u)
#define GAIT_TLM_N_TEMPS        ({spec['n_temp_channels']}u)
#define GAIT_TLM_N_CELLS        ({spec['n_bms_cells']}u)
#define GAIT_TLM_RAW_BYTES      ({fb['total_raw_bytes']}u)
#define GAIT_TLM_COBS_MAX_BYTES ({fb['total_cobs_bytes']}u)

/* Safety: NEVER halt live motor-control MCU with SWD breakpoints. */
#define GAIT_TLM_FORBID_SWD_HALT_LIVE (1u)

typedef enum {{
{enum_lines}
    GAIT_TEMP_COUNT = {spec['n_temp_channels']}
}} gait_tlm_temp_ch_t;

typedef struct __attribute__((packed)) {{
    int16_t q_mrad;
    int16_t dq_mrad_s;
    int16_t tau_cnm;
    int16_t iq_ma_x10;
    int16_t vd_mv_x10;
    int16_t vq_mv_x10;
}} gait_tlm_joint_t;

typedef struct __attribute__((packed)) {{
    int16_t ax_mg;
    int16_t ay_mg;
    int16_t az_mg;
    int16_t gx_dps_x10;
    int16_t gy_dps_x10;
    int16_t gz_dps_x10;
}} gait_tlm_imu_t;

typedef struct __attribute__((packed)) {{
    uint16_t pack_mv;
    int16_t pack_ma_x10;
    uint16_t soc_deci_pct;
    uint16_t bms_flags;
}} gait_tlm_bms_summary_t;

typedef struct __attribute__((packed)) {{
    uint16_t sync;        /* 0xA55A */
    uint32_t seq;
    uint32_t ts_us;
    uint16_t mode;
    uint16_t sto_flags;
    uint16_t fault_mask;
    gait_tlm_joint_t joints[GAIT_TLM_N_JOINTS];
    gait_tlm_imu_t imus[GAIT_TLM_N_IMUS];
{grf_field}    int16_t temps_deci_c[GAIT_TLM_N_TEMPS];
    gait_tlm_bms_summary_t bms;
    uint16_t cell_mv[GAIT_TLM_N_CELLS];
    uint16_t crc16_ccitt;
}} gait_tlm_frame_t;

/* Compile-time wire-format byte-size parity check (portable C99 / C11 / C++20). */
typedef char gait_tlm_size_assert_[
    (sizeof(gait_tlm_frame_t) == GAIT_TLM_RAW_BYTES) ? 1 : -1
];

/* Lock-free single-producer (1 kHz control ISR) / multi-consumer (DMA TX) double buffer. */
typedef struct {{
    gait_tlm_frame_t buf[2];
    volatile uint8_t active_idx;
}} gait_tlm_dblbuf_t;

static inline uint16_t gait_tlm_crc16_ccitt(const uint8_t *buf, size_t len) {{
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {{
        crc ^= (uint16_t)buf[i] << 8;
        for (int b = 0; b < 8; ++b) {{
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
        }}
    }}
    return crc;
}}

/* Transport decimation helper (returns 1 when frame should be pushed on ring). */
static inline uint8_t gait_tlm_should_send(uint32_t seq, uint16_t target_hz, uint16_t base_hz) {{
    if (target_hz == 0u || target_hz >= base_hz) return 1u;
    uint32_t div = (uint32_t)(base_hz / target_hz);
    return (div == 0u) ? 1u : (uint8_t)((seq % div) == 0u);
}}

#endif /* GAIT_TELEMETRY_HUB_H_ */
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(code, encoding="utf-8")
    return out_path


def emit_control_room_html(out_html: Path, profile: str = "exo_12dof") -> Path:
    """Standalone offline unified mission-control sensor monitor dashboard (HTML5 Canvas + JS)."""
    analysis = analyze_telemetry_architecture(profile)
    tr_json = json.dumps(analysis["transports"], ensure_ascii=False)
    fb = analysis["frame_breakdown"]
    n_j = ROBOT_FRAME_SPECS[profile]["n_joints"]
    doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Unified Gait-Robot Mission Control — {html.escape(profile)}</title>
<style>
  :root {{ --bg:#0b1120; --panel:#131c31; --line:#263450; --txt:#e2e8f0; --muted:#94a3b8; --ok:#10b981; --warn:#f59e0b; --bad:#ef4444; --cyan:#38bdf8; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif; background:var(--bg); color:var(--txt); padding:16px; }}
  header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; border-bottom:1px solid var(--line); padding-bottom:12px; margin-bottom:14px; }}
  h1 {{ font-size:19px; font-weight:800; }}
  .sub {{ font-size:12px; color:var(--muted); margin-top:3px; }}
  .controls {{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; }}
  select, button {{ background:#1e293b; color:var(--txt); border:1px solid #334155; padding:7px 12px; border-radius:8px; font-size:12.5px; cursor:pointer; font-weight:600; }}
  button.estop {{ background:#991b1b; border-color:#ef4444; }}
  .grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; }}
  @media (max-width:1100px) {{ .grid {{ grid-template-columns:repeat(2,1fr); }} }}
  .card {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }}
  .card h2 {{ font-size:12px; text-transform:uppercase; color:var(--cyan); letter-spacing:0.5px; margin-bottom:8px; }}
  .kpi {{ font-size:24px; font-weight:800; }}
  .kpi-s {{ font-size:11.5px; color:var(--muted); }}
  .span2 {{ grid-column:span 2; }}
  .span4 {{ grid-column:span 4; }}
  canvas {{ width:100%; height:190px; background:#090e1a; border-radius:8px; border:1px solid #1e293b; display:block; }}
  .bar-row {{ display:flex; align-items:center; gap:8px; margin:5px 0; font-size:11.5px; }}
  .bar-row .lbl {{ width:115px; color:#cbd5e1; }}
  .bar-bg {{ flex:1; height:10px; background:#0f172a; border-radius:99px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:99px; transition:width 0.12s; }}
  .val {{ width:58px; text-align:right; font-variant-numeric:tabular-nums; font-weight:700; }}
  table {{ width:100%; border-collapse:collapse; font-size:11.5px; }}
  th, td {{ padding:6px 8px; border-bottom:1px solid var(--line); text-align:left; }}
  th {{ color:#94a3b8; font-weight:600; }}
  .pill {{ padding:2px 8px; border-radius:99px; font-size:10.5px; font-weight:700; }}
  .ok {{ background:rgba(16,185,129,0.2); color:#34d399; }}
  .bad {{ background:rgba(239,68,68,0.2); color:#f87171; }}
  .warn {{ background:rgba(245,158,11,0.2); color:#fbbf24; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>통합 보행로봇 실시간 관제 모니터 — {html.escape(profile.upper())} ({n_j}-DOF)</h1>
    <div class="sub">Simulated Demo Stream (오프라인) · 프레임 {fb['total_raw_bytes']} B raw / {fb['total_cobs_bytes']} B COBS · SWD Halt 금지 · 실제 연결은 <code>gait_telemetry_hub.h</code> (RTT / EtherCAT UDP / USB-C)</div>
  </div>
  <div class="controls">
    <label style="font-size:12px;color:#94a3b8">전송 채널:</label>
    <select id="trSel" onchange="switchTr()">
      <option value="segger_rtt_swd">SEGGER RTT (0.05 ms · 5 kHz 무정지 SWD)</option>
      <option value="ethercat_udp_rj45" selected>EtherCAT / UDP (0.50 ms · 1 kHz 관제실)</option>
      <option value="usbc_cdc_bulk">USB-C CDC/Bulk (1.00 ms · 1 kHz 유선)</option>
      <option value="canfd_tap">CAN-FD 5 Mbps Tap (0.80 ms)</option>
      <option value="ble6_ui">BLE 6.0 (22 ms · 25 Hz 모바일 UI — 지연 체감!)</option>
    </select>
    <button class="estop" onclick="toggleEstop()" id="estopBtn">E-STOP OFF</button>
  </div>
</header>

<div class="grid">
  <div class="card"><h2>전송 지연 (Latency)</h2><div class="kpi" id="kLat">0.50 ms</div><div class="kpi-s" id="kTier">Tier-1 Clinical Control Room</div></div>
  <div class="card"><h2>실효 갱신율</h2><div class="kpi" id="kHz">1000 Hz</div><div class="kpi-s" id="kUtil">Bus util: 4.9%</div></div>
  <div class="card"><h2>최고 모터 권선 온도</h2><div class="kpi" id="kTw">62.4 °C</div><div class="kpi-s">Class F Limit: 155 °C / Derate: 105 °C</div></div>
  <div class="card"><h2>피부 접촉 온도 (TMP117)</h2><div class="kpi" id="kTs">37.2 °C</div><div class="kpi-s">IEC 60601-1 Limit: 41.0 °C (ALERT→STO)</div></div>

  <div class="card span2"><h2>관절 각도 · 토크 · FOC 전류 파형 (채널별 지연 시뮬레이션)</h2><canvas id="scope" width="600" height="190"></canvas></div>
  <div class="card span2"><h2>보드 · 모터 · 피부 온도 실시간 게이지 (docs/23 + Cauer RC)</h2><div id="thermalBars"></div></div>

  <div class="card span2"><h2>족저 GRF & IMU 자세 (15-IMU / 8-GRF)</h2><div id="grfBars"></div></div>
  <div class="card span2"><h2>전송 방식 비교 & SWD 디버그 안전 정책</h2>
    <table>
      <thead><tr><th>채널</th><th>지연</th><th>최대 주기</th><th>실시간 관제</th></tr></thead>
      <tbody id="trTable"></tbody>
    </table>
  </div>
</div>

<script>
const TRANSPORTS = {tr_json};
let curKey = 'ethercat_udp_rj45', estop = false, t = 0, lastDraw = 0;
const hist = {{ q: [], tau: [], iq: [] }};

const tb = document.getElementById('trTable');
TRANSPORTS.forEach(tr => {{
  const trEl = document.createElement('tr');
  const pill = !tr.live_safe ? '<span class="pill bad">금지 (위험)</span>' : (tr.typical_latency_ms <= 1.0 ? '<span class="pill ok">권장</span>' : '<span class="pill warn">UI 전용</span>');
  trEl.innerHTML = `<td>${{tr.name}}</td><td>${{tr.live_safe ? tr.typical_latency_ms+' ms' : 'HALT'}}</td><td>${{tr.max_rate_hz}} Hz</td><td>${{pill}}</td>`;
  tb.appendChild(trEl);
}});

function switchTr() {{
  curKey = document.getElementById('trSel').value;
  const info = TRANSPORTS.find(x => x.key === curKey);
  document.getElementById('kLat').textContent = info.typical_latency_ms.toFixed(2) + ' ms';
  document.getElementById('kTier').textContent = info.tier;
  const hz = Math.min(1000, info.max_rate_hz);
  document.getElementById('kHz').textContent = hz + ' Hz';
  document.getElementById('kUtil').textContent = `CPU 오버헤드 ${{info.cpu_overhead_us}} µs · 대역폭 ${{info.utilization_pct}}%`;
}}
function toggleEstop() {{
  estop = !estop;
  document.getElementById('estopBtn').textContent = estop ? 'E-STOP ACTIVE (STO CUT)' : 'E-STOP OFF';
}}

const tNames = [
  ['모터 권선 (103AT)', 130, '#f97316'],
  ['MOSFET 접합부 (RT_FET)', 125, '#fb923c'],
  ['PelvicHub PCB (TMP1075)', 90, '#eab308'],
  ['BMS 셀 팩 (15S)', 60, '#38bdf8'],
  ['요추 피부 접촉 (TMP117)', 41, '#ec4899'],
];
const gNames = ['L Heel', 'L Mid', 'L Fore', 'L Toe', 'R Heel', 'R Mid', 'R Fore', 'R Toe'];

function makeBars(id, items) {{
  const el = document.getElementById(id);
  el.innerHTML = '';
  items.forEach((it, i) => {{
    const d = document.createElement('div');
    d.className = 'bar-row';
    d.innerHTML = `<span class="lbl">${{it[0]}}</span><div class="bar-bg"><div class="bar-fill" id="${{id}}_${{i}}" style="background:${{it[2]}};width:30%"></div></div><span class="val" id="${{id}}_v_${{i}}">--</span>`;
    el.appendChild(d);
  }});
}}
makeBars('thermalBars', tNames);
makeBars('grfBars', gNames.map(n => [n, 500, '#10b981']));

const cv = document.getElementById('scope'), ctx = cv.getContext('2d');
function loop(now) {{
  const info = TRANSPORTS.find(x => x.key === curKey);
  const drawInterval = curKey === 'ble6_ui' ? 180 : 32; // viscerally shows BLE lag vs 1kHz RTT/EtherCAT
  t += 0.03;
  if (now - lastDraw >= drawInterval) {{
    lastDraw = now;
    const q = estop ? 0 : 0.48 * Math.sin(t * 2.1);
    const tau = estop ? 0 : 0.65 * Math.sin(t * 2.1 + 0.5) + 0.15 * Math.sin(t * 6.3);
    const iq = estop ? 0 : tau * 0.85;
    hist.q.push(q); hist.tau.push(tau); hist.iq.push(iq);
    if (hist.q.length > 140) {{ hist.q.shift(); hist.tau.shift(); hist.iq.shift(); }}

    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.strokeStyle = '#1e293b'; ctx.lineWidth = 1;
    for (let y = 38; y < 190; y += 38) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(600, y); ctx.stroke(); }}
    const drawCh = (arr, col) => {{
      ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath();
      arr.forEach((v, i) => {{
        const x = (i / 140) * cv.width, y = 95 - v * 75;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.stroke();
    }};
    drawCh(hist.q, '#38bdf8'); drawCh(hist.tau, '#f97316'); drawCh(hist.iq, '#10b981');

    const tw = estop ? 44.0 : 62.4 + 8.5 * Math.sin(t * 0.2);
    const tj = tw - 12.0;
    const tp = 46.5 + 3.2 * Math.sin(t * 0.18);
    const tbms = 34.8 + 1.1 * Math.sin(t * 0.12);
    const ts = 36.8 + 1.4 * Math.sin(t * 0.15);
    document.getElementById('kTw').textContent = tw.toFixed(1) + ' °C';
    document.getElementById('kTs').textContent = ts.toFixed(1) + ' °C';
    const tv = [tw, tj, tp, tbms, ts];
    tv.forEach((v, i) => {{
      const pct = Math.min(100, (v / tNames[i][1]) * 100);
      document.getElementById(`thermalBars_${{i}}`).style.width = pct + '%';
      document.getElementById(`thermalBars_v_${{i}}`).textContent = v.toFixed(1) + '°C';
    }});
    gNames.forEach((_, i) => {{
      const side = i < 4 ? Math.max(0, Math.sin(t * 2.1)) : Math.max(0, -Math.sin(t * 2.1));
      const n = estop ? 0 : side * (120 + 280 * Math.abs(Math.sin(t * 2.1 + i * 0.35)));
      document.getElementById(`grfBars_${{i}}`).style.width = Math.min(100, n / 4.2) + '%';
      document.getElementById(`grfBars_v_${{i}}`).textContent = Math.round(n) + ' N';
    }});
  }}
  requestAnimationFrame(loop);
}}
switchTr();
requestAnimationFrame(loop);
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Unified Mission-Control Telemetry Analyzer & Codegen")
    ap.add_argument("--profile", choices=["exo_12dof", "gaitlite_w1"], default="exo_12dof")
    ap.add_argument("--rate-hz", type=int, default=1000)
    ap.add_argument("--emit-c", type=Path)
    ap.add_argument("--emit-html", type=Path)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)

    rep = analyze_telemetry_architecture(args.profile, rate_hz=args.rate_hz)
    if args.emit_c:
        emit_c99_telemetry_header(args.emit_c, profile=args.profile)
    if args.emit_html:
        emit_control_room_html(args.emit_html, profile=args.profile)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if rep["all_safety_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
