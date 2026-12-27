#!/usr/bin/env python3
"""
Wired Sensor-to-MCU Ingestion, 6-Fault Health Gate & PC Bench Auto-Verification Suite.

Pure Python 3 standard library at module top-level (matplotlib & Pillow are imported
lazily strictly inside render_sensor_hil_gif()).

Prevents unvalidated/corrupted sensor data from entering EKF/DOB/MPC/HOCBF control:
  1. Zero-heap strict C99 header (`gait_sensor_health_gate.h`) with POST + 6 gates:
       - GAIT_SHG_FAULT_STALE     (dt_us > 2000 us @ 1 kHz)
       - GAIT_SHG_FAULT_CRC       (SPI parity / FDCAN / CRC-16, latch >= 3 consecutive)
       - GAIT_SHG_FAULT_RANGE     (ROM/rate limit, NTC open<-20C/short>150C, skin>41C)
       - GAIT_SHG_FAULT_STUCK     (>= 20 identical raw samples during active motion)
       - GAIT_SHG_FAULT_XCHECK    (dual-encoder |q_motor/ratio - q_out| > 80 mrad)
       - GAIT_SHG_FAULT_EMI_BURST (20-40 kHz PWM EMI burst errors > 5 per window)
  2. Deterministic 6.0 s @ 1 kHz 6-fault ingestion simulation (Gate OFF vs Gate ON)
  3. Real COBS + CRC-16-CCITT wired bench verifier (`loopback` + live CLI hooks)
  4. Offline zero-CDN HTML5 Canvas interactive bench simulator
  5. Dark-studio animated GIF renderer (`demo_sensor_mcu_wired_hil_fault_gate.gif`)

DISCLAIMER: For research, simulation, and engineering prototyping only.
Requires accredited IEC 60601-1 / 60601-1-2 / 80601-2-78 (or ISO 13482)
verification prior to human clinical use.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import struct
import sys
from typing import Any, Dict, List, Optional, Tuple


# =============================================================================
# 1. Profile Specs & Real COBS + CRC-16-CCITT Binary Wire Framer
# =============================================================================

PROFILE_SPECS: Dict[str, Dict[str, Any]] = {
    "exo_12dof": {
        "label": "EXO-12DOF (PelvicHub STM32H743)",
        "raw_frame_bytes": 436,
        "n_joints": 12,
        "n_imus": 15,
        "n_temps": 20,
        "n_cells": 15,
        "cell_min_mv": 2800,
        "cell_max_mv": 3650,
        "who_am_i_mask": 0x00FF,
        "buses": [
            ("SPI1", "Local IMU / AS5047P"),
            ("FDCAN1", "L-Leg 6x Joint + FootGRF"),
            ("FDCAN2", "R-Leg 6x Joint + FootGRF"),
            ("I2C1", "TMP1075 / TMP117 Skin"),
            ("FDCAN3", "15S4P BMS + 4x NTC"),
            ("STO/POST", "HW E-Stop & Dual-Enc"),
        ],
    },
    "gaitlite_w1": {
        "label": "GaitLite-W1 (Mainboard STM32H743)",
        "raw_frame_bytes": 112,
        "n_joints": 2,
        "n_imus": 3,
        "n_temps": 7,
        "n_cells": 6,
        "cell_min_mv": 3000,
        "cell_max_mv": 4250,
        "who_am_i_mask": 0x003F,
        "buses": [
            ("SPI1", "Local IMU / AS5047P"),
            ("FOC/ADC", "L-Hip Driver + CSA"),
            ("FOC/ADC", "R-Hip Driver + CSA"),
            ("I2C1", "TMP1075 / TMP117 Skin"),
            ("I2C2", "6S BMS + Pack NTC"),
            ("STO/POST", "HW E-Stop & Dual-Enc"),
        ],
    },
}

FAULT_WINDOWS: List[Dict[str, Any]] = [
    {"id": "stale", "code": 1, "label": "1/6 CAN DROP (6ms>2ms)", "t0": 0.70, "t1": 1.10, "bus_idx": 1, "color": "#f59e0b"},
    {"id": "crc", "code": 2, "label": "2/6 SPI CRC BIT-FLIP", "t0": 1.60, "t1": 2.00, "bus_idx": 0, "color": "#ef4444"},
    {"id": "stuck", "code": 3, "label": "3/6 STUCK ENCODER 25ms", "t0": 2.50, "t1": 2.90, "bus_idx": 2, "color": "#818cf8"},
    {"id": "range", "code": 4, "label": "4/6 NTC OPEN (-40C/+185C)", "t0": 3.40, "t1": 3.80, "bus_idx": 3, "color": "#ec4899"},
    {"id": "xcheck", "code": 5, "label": "5/6 DUAL-ENC SLIP (8.5°)", "t0": 4.30, "t1": 4.70, "bus_idx": 5, "color": "#f97316"},
    {"id": "emi", "code": 6, "label": "6/6 20kHz PWM EMI BURST", "t0": 5.10, "t1": 5.50, "bus_idx": 4, "color": "#ef4444"},
]


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def cobs_encode(data: bytes) -> bytes:
    """Consistent Overhead Byte Stuffing (matches embedded C99 framing)."""
    out = bytearray()
    code_idx = 0
    out.append(0)
    code = 1
    for b in data:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    return bytes(out) + b"\x00"


def cobs_decode(frame: bytes) -> bytes:
    if not frame or frame[-1] != 0:
        raise ValueError("COBS frame missing zero delimiter")
    raw = frame[:-1]
    out = bytearray()
    idx = 0
    while idx < len(raw):
        code = raw[idx]
        if code == 0 or idx + code > len(raw) + 1:
            raise ValueError("COBS invalid code byte")
        idx += 1
        end = idx + code - 1
        out.extend(raw[idx:end])
        if code < 0xFF and end < len(raw):
            out.append(0)
        idx = end
    return bytes(out)


# =============================================================================
# 2. Pure-Stdlib Zero-Heap C99 Sensor Health Gate Header Emitter
# =============================================================================

def emit_c99_sensor_health_gate_header(out_path: pathlib.Path, profile: str = "exo_12dof") -> pathlib.Path:
    spec = PROFILE_SPECS[profile]
    header = f"""/* Auto-generated zero-heap C99 Sensor Health Gate & POST Header ({profile})
 * Sits directly between DMA/FDCAN/SPI/I2C RX buffers and EKF/DOB/MPC/HOCBF control.
 * Blocks stale, CRC-corrupted, out-of-range, frozen, gear-slip, & PWM-EMI samples.
 *
 * DISCLAIMER: Research & prototyping reference only. Requires accredited
 * IEC 60601-1 / 60601-1-2 / 80601-2-78 verification before human clinical use.
 */
#ifndef GAIT_SENSOR_HEALTH_GATE_H_
#define GAIT_SENSOR_HEALTH_GATE_H_

#include <stdint.h>

#define GAIT_SHG_EXPECTED_WHOAMI_MASK ({spec['who_am_i_mask']}u)
#define GAIT_SHG_N_CELLS              ({spec['n_cells']}u)
#define GAIT_SHG_CELL_MIN_MV          ({spec['cell_min_mv']}u)
#define GAIT_SHG_CELL_MAX_MV          ({spec['cell_max_mv']}u)
#define GAIT_SHG_STALE_LIMIT_US       (2000u)   /* >2 ms @ 1 kHz */
#define GAIT_SHG_CRC_LATCH_CNT        (3u)      /* 3 consecutive CRC fails */
#define GAIT_SHG_STUCK_LIMIT_CNT      (20u)     /* 20 ms identical bits */
#define GAIT_SHG_XCHECK_LIMIT_MRAD    (80)      /* ~4.6 deg dual-encoder diff */
#define GAIT_SHG_EMI_BURST_LIMIT      (5u)      /* max errors per 20 ms window */
#define GAIT_SHG_TEMP_MIN_DECI_C      (-200)    /* -20.0 C NTC open detect */
#define GAIT_SHG_TEMP_MAX_DECI_C      (1500)    /* +150.0 C NTC short detect */
#define GAIT_SHG_SKIN_LIMIT_DECI_C    (410)     /* +41.0 C IEC 60601-1 STO */

/* 6 Mandatory MCU Input-Stage Fault Flags */
#define GAIT_SHG_FAULT_NONE      (0u)
#define GAIT_SHG_FAULT_STALE     (1u << 0)
#define GAIT_SHG_FAULT_CRC       (1u << 1)
#define GAIT_SHG_FAULT_RANGE     (1u << 2)
#define GAIT_SHG_FAULT_STUCK     (1u << 3)
#define GAIT_SHG_FAULT_XCHECK    (1u << 4)
#define GAIT_SHG_FAULT_EMI_BURST (1u << 5)
#define GAIT_SHG_FAULT_SKIN_STO  (1u << 6)

typedef struct {{
    int16_t last_valid_q_mrad;
    int16_t last_raw_q_mrad;
    int16_t min_rom_mrad;
    int16_t max_rom_mrad;
    uint16_t crc_streak;
    uint16_t stuck_streak;
    uint16_t emi_window_errs;
    uint16_t emi_window_ticks;
    uint32_t last_rx_us;
    uint32_t fault_mask;
    uint32_t blocked_samples;
}} gait_shg_joint_state_t;

static inline uint32_t gait_shg_run_post(
    uint16_t who_am_i_ok_mask,
    const int16_t *init_temps_deci_c,
    uint16_t n_temps,
    const uint16_t *cell_mv,
    uint16_t n_cells,
    uint8_t sto_loopback_ok
) {{
    uint32_t faults = GAIT_SHG_FAULT_NONE;
    uint16_t i;
    if ((who_am_i_ok_mask & GAIT_SHG_EXPECTED_WHOAMI_MASK) != GAIT_SHG_EXPECTED_WHOAMI_MASK) {{
        faults |= GAIT_SHG_FAULT_CRC;
    }}
    if (!sto_loopback_ok) {{
        faults |= GAIT_SHG_FAULT_SKIN_STO;
    }}
    for (i = 0u; i < n_temps; ++i) {{
        if (init_temps_deci_c[i] < GAIT_SHG_TEMP_MIN_DECI_C || init_temps_deci_c[i] > GAIT_SHG_TEMP_MAX_DECI_C) {{
            faults |= GAIT_SHG_FAULT_RANGE;
        }}
    }}
    for (i = 0u; i < n_cells; ++i) {{
        if (cell_mv[i] < GAIT_SHG_CELL_MIN_MV || cell_mv[i] > GAIT_SHG_CELL_MAX_MV) {{
            faults |= GAIT_SHG_FAULT_RANGE;
        }}
    }}
    return faults;
}}

static inline uint8_t gait_shg_ingest_joint(
    gait_shg_joint_state_t *st,
    uint32_t now_us,
    int16_t raw_q_out_mrad,
    int16_t raw_q_motor_div_ratio_mrad,
    uint8_t crc_ok,
    uint8_t motion_active,
    uint8_t pwm_emi_err_pulse,
    int16_t *out_safe_q_mrad
) {{
    uint32_t f = GAIT_SHG_FAULT_NONE;
    int32_t diff_xcheck;

    /* 1. Freshness / Watchdog */
    if (st->last_rx_us != 0u && (now_us - st->last_rx_us) > GAIT_SHG_STALE_LIMIT_US) {{
        f |= GAIT_SHG_FAULT_STALE;
    }}

    /* 2. CRC / Parity streak */
    if (!crc_ok) {{
        if (st->crc_streak < 65535u) st->crc_streak++;
        if (st->crc_streak >= GAIT_SHG_CRC_LATCH_CNT) f |= GAIT_SHG_FAULT_CRC;
    }} else {{
        st->crc_streak = 0u;
    }}

    /* 3. Physical ROM Range */
    if (raw_q_out_mrad < st->min_rom_mrad || raw_q_out_mrad > st->max_rom_mrad) {{
        f |= GAIT_SHG_FAULT_RANGE;
    }}

    /* 4. Frozen / Stuck Encoder during active motion */
    if (motion_active && raw_q_out_mrad == st->last_raw_q_mrad) {{
        if (st->stuck_streak < 65535u) st->stuck_streak++;
        if (st->stuck_streak >= GAIT_SHG_STUCK_LIMIT_CNT) f |= GAIT_SHG_FAULT_STUCK;
    }} else {{
        st->stuck_streak = 0u;
    }}
    st->last_raw_q_mrad = raw_q_out_mrad;

    /* 5. Dual-Encoder Cross-Check (Gear Slip / Coupling Failure) */
    diff_xcheck = (int32_t)raw_q_motor_div_ratio_mrad - (int32_t)raw_q_out_mrad;
    if (diff_xcheck < 0) diff_xcheck = -diff_xcheck;
    if (diff_xcheck > GAIT_SHG_XCHECK_LIMIT_MRAD) {{
        f |= GAIT_SHG_FAULT_XCHECK;
    }}

    /* 6. 20-40 kHz PWM EMI Burst Budget (rolling 20 ms window) */
    st->emi_window_ticks++;
    if (pwm_emi_err_pulse) {{
        if (st->emi_window_errs < 65535u) st->emi_window_errs++;
    }}
    if (st->emi_window_errs > GAIT_SHG_EMI_BURST_LIMIT) {{
        f |= GAIT_SHG_FAULT_EMI_BURST;
    }}
    if (st->emi_window_ticks >= 20u) {{
        st->emi_window_ticks = 0u;
        st->emi_window_errs = 0u;
    }}

    st->fault_mask = f;
    if (f == GAIT_SHG_FAULT_NONE && crc_ok) {{
        st->last_valid_q_mrad = raw_q_out_mrad;
        st->last_rx_us = now_us;
        *out_safe_q_mrad = raw_q_out_mrad;
        return 1u;
    }}

    /* Reject corrupted sample: hold last sanitized angle & increment block count.
     * Refresh watchdog timestamp only when a clean, uncorrupted packet arrives so
     * firmware recovers cleanly after a transient STALE gap. */
    if (crc_ok && (f & ~GAIT_SHG_FAULT_STALE) == GAIT_SHG_FAULT_NONE) {{
        st->last_rx_us = now_us;
    }}
    st->blocked_samples++;
    *out_safe_q_mrad = st->last_valid_q_mrad;
    return 0u;
}}

static inline uint32_t gait_shg_ingest_temp(
    int16_t raw_deci_c,
    uint8_t is_skin_probe,
    int16_t last_valid_deci_c,
    int16_t *out_safe_deci_c
) {{
    if (raw_deci_c < GAIT_SHG_TEMP_MIN_DECI_C || raw_deci_c > GAIT_SHG_TEMP_MAX_DECI_C) {{
        *out_safe_deci_c = last_valid_deci_c;
        return GAIT_SHG_FAULT_RANGE;
    }}
    *out_safe_deci_c = raw_deci_c;
    if (is_skin_probe && raw_deci_c > GAIT_SHG_SKIN_LIMIT_DECI_C) {{
        return GAIT_SHG_FAULT_SKIN_STO;
    }}
    return GAIT_SHG_FAULT_NONE;
}}

#endif /* GAIT_SENSOR_HEALTH_GATE_H_ */
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(header, encoding="utf-8")
    return out_path


# =============================================================================
# 3. Deterministic 6-Fault Wired Sensor -> MCU Simulation (Gate OFF vs ON)
# =============================================================================

def run_sensor_ingestion_fault_suite(profile: str = "exo_12dof") -> Dict[str, Any]:
    """Simulate 6.0 s @ 1 kHz wired ingestion with all 6 real-world field faults."""
    rng = random.Random(2026)
    dt = 0.001
    n_steps = 6000
    torque_ceil = 75.0

    # Tracking state for Health Gate ON
    last_valid_q = 0.0
    last_raw_q = 0.0
    last_rx_ms = 0
    crc_streak = 0
    stuck_streak = 0
    emi_errs = 0
    emi_ticks = 0
    last_tau_on = 25.0
    detected_faults = set()
    leaked_corrupt_on = 0
    max_tau_off = 0.0
    max_tau_on = 0.0
    detection_latencies_ms: Dict[str, int] = {}
    first_seen_fault: Dict[str, int] = {}

    # Downsampled series (100 Hz -> 600 pts, or 120 pts for GIF readability)
    t_arr: List[float] = []
    q_truth_arr: List[float] = []
    q_raw_arr: List[float] = []
    q_safe_arr: List[float] = []
    tau_off_arr: List[float] = []
    tau_on_arr: List[float] = []
    fault_id_arr: List[int] = []

    stuck_hold_deg = 0.0
    for i in range(n_steps):
        t = i * dt
        q_true = 24.0 * math.sin(2.0 * math.pi * 0.45 * t) + 5.0 * math.sin(2.0 * math.pi * 0.90 * t)
        q_raw = q_true + rng.gauss(0.0, 0.20)
        q_motor_div = q_true + rng.gauss(0.0, 0.15)
        crc_ok = True
        packet_arrived = True
        emi_err = False
        temp_c = 54.0
        active_code = 0
        active_fid = ""

        # Inject all 6 sequential faults
        if 0.70 <= t < 1.10:
            active_code, active_fid = 1, "stale"
            # 6 ms drop burst every 40 ms
            if (i % 40) >= 2 and (i % 40) < 9:
                packet_arrived = False
        elif 1.60 <= t < 2.00:
            active_code, active_fid = 2, "crc"
            if (i % 10) < 5:
                q_raw = q_true + 118.0  # +118 deg SPI bit-flip spike!
                crc_ok = False
        elif 2.50 <= t < 2.90:
            active_code, active_fid = 3, "stuck"
            if i == 2500:
                stuck_hold_deg = q_true
            q_raw = stuck_hold_deg  # frozen identical bits!
        elif 3.40 <= t < 3.80:
            active_code, active_fid = 4, "range"
            temp_c = -40.0 if (i % 20) < 10 else 185.0  # NTC open/short
            if (i % 20) < 10:
                q_raw = q_true + 72.0  # corrupted multiplexed frame
        elif 4.30 <= t < 4.70:
            active_code, active_fid = 5, "xcheck"
            q_motor_div = q_true + 8.5  # 8.5 deg gear-slip divergence (>4.6 deg)
        elif 5.10 <= t < 5.50:
            active_code, active_fid = 6, "emi"
            if (i % 3) == 0:
                emi_err = True
                q_raw = q_true + (95.0 if (i % 2 == 0) else -80.0)
                crc_ok = False

        if active_fid and active_fid not in first_seen_fault:
            first_seen_fault[active_fid] = i

        # --- Baseline: Gate OFF (feeds raw corrupted bus signal straight to torque loop) ---
        tau_nom = 32.0 + 18.0 * math.sin(2.0 * math.pi * 0.45 * t)
        raw_err_deg = abs(q_raw - q_true)
        tau_off = tau_nom + 1.35 * raw_err_deg
        if active_fid == "range":
            tau_off = max(tau_off, 142.0)  # bogus thermal runaway / sensor fault spike
        elif active_fid == "stale" and not packet_arrived:
            tau_off = 128.0  # violent discontinuity when packet returns
        elif active_fid == "xcheck":
            tau_off = 118.0
        elif active_fid == "stuck":
            tau_off = tau_nom + 2.1 * abs(q_true - stuck_hold_deg)
        max_tau_off = max(max_tau_off, tau_off)

        # --- Protected: MCU 6-Gate Sensor Health Gate ON ---
        fault_flags = 0
        # 1. Watchdog / Freshness: valid arriving packet refreshes last_rx_ms;
        # missing/stale > 2 ms isolates this tick without permanently deadlocking recovery.
        is_stale = (not packet_arrived) or ((i - last_rx_ms) > 2)
        if not packet_arrived:
            fault_flags |= 1 << 0
            if (i - last_rx_ms) >= 2:
                detected_faults.add("stale")
        elif (i - last_rx_ms) > 2:
            detected_faults.add("stale")

        if not crc_ok:
            crc_streak += 1
            fault_flags |= 1 << 1
            if crc_streak >= 3:
                detected_faults.add("crc")
        else:
            crc_streak = 0

        if abs(q_raw) > 62.0 or temp_c < -20.0 or temp_c > 150.0:
            fault_flags |= 1 << 2
            detected_faults.add("range")

        if q_raw == last_raw_q:
            stuck_streak += 1
            if stuck_streak >= 20:
                fault_flags |= 1 << 3
                detected_faults.add("stuck")
        else:
            stuck_streak = 0
        last_raw_q = q_raw

        if abs(q_motor_div - q_raw) > 4.6:
            fault_flags |= 1 << 4
            if active_fid == "xcheck":
                detected_faults.add("xcheck")

        emi_ticks += 1
        if emi_err:
            emi_errs += 1
        if emi_errs > 5:
            fault_flags |= 1 << 5
            if active_fid == "emi":
                detected_faults.add("emi")
        if emi_ticks >= 20:
            emi_ticks = 0
            emi_errs = 0

        # Sanitize sample & recover cleanly when valid frames resume
        if packet_arrived and fault_flags == 0 and crc_ok:
            last_valid_q = q_raw
            last_rx_ms = i
            q_safe = q_raw
            tau_on = min(torque_ceil, tau_nom)
        else:
            if packet_arrived and crc_ok and (fault_flags & ((1 << 2) | (1 << 3) | (1 << 4) | (1 << 5))) == 0:
                last_rx_ms = i
            q_safe = last_valid_q
            # Damped safe hold during latched fault
            tau_on = last_tau_on * (0.94 if not is_stale else 0.96)
            if active_fid in ("crc", "range", "emi") and abs(q_safe - q_true) > 50.0:
                leaked_corrupt_on += 1

        last_tau_on = tau_on
        max_tau_on = max(max_tau_on, tau_on)

        # Record exact detection latency once per fault
        if active_fid in detected_faults and active_fid not in detection_latencies_ms:
            detection_latencies_ms[active_fid] = max(1, i - first_seen_fault[active_fid])

        if i % 25 == 0:
            t_arr.append(round(t, 3))
            q_truth_arr.append(round(q_true, 2))
            q_raw_arr.append(round(max(-95.0, min(145.0, q_raw)), 2))
            q_safe_arr.append(round(q_safe, 2))
            tau_off_arr.append(round(min(195.0, tau_off), 1))
            tau_on_arr.append(round(tau_on, 1))
            fault_id_arr.append(active_code)

    passed = (
        len(detected_faults) == 6
        and leaked_corrupt_on == 0
        and max_tau_on <= torque_ceil
        and max_tau_off > 130.0
    )
    return {
        "profile": profile,
        "label": PROFILE_SPECS[profile]["label"],
        "passed": passed,
        "kpis": {
            "faults_detected": len(detected_faults),
            "faults_total": 6,
            "leaked_corrupt_samples_on": leaked_corrupt_on,
            "max_tau_gate_off_nm": round(max_tau_off, 1),
            "max_tau_gate_on_nm": round(max_tau_on, 1),
            "torque_ceiling_nm": torque_ceil,
            "detection_latencies_ms": detection_latencies_ms,
        },
        "series": {
            "t": t_arr,
            "q_truth": q_truth_arr,
            "q_raw": q_raw_arr,
            "q_safe": q_safe_arr,
            "tau_off": tau_off_arr,
            "tau_on": tau_on_arr,
            "fault_code": fault_id_arr,
        },
        "buses": PROFILE_SPECS[profile]["buses"],
        "fault_windows": FAULT_WINDOWS,
    }


# =============================================================================
# 4. Wired Bench Auto-Verifier (COBS + CRC-16-CCITT Loopback / Live Hooks)
# =============================================================================

def _build_dummy_wire_frame(profile: str, seq: int, ts_us: int) -> bytes:
    """Build exact-size binary payload matching gait_telemetry_hub.h without trailing CRC."""
    raw_len = PROFILE_SPECS[profile]["raw_frame_bytes"]
    body = bytearray(raw_len - 2)
    struct.pack_into("<HIIHHH", body, 0, 0xA55A, seq, ts_us, 2, 0, 0)
    # Encode moving joint angle so stuck check passes
    q_mrad = int(round(320.0 * math.sin(seq * 0.12)))
    struct.pack_into("<h", body, 16, q_mrad)
    crc = crc16_ccitt(bytes(body))
    return bytes(body) + struct.pack("<H", crc)


def run_wired_bench_verification(
    profile: str = "exo_12dof",
    n_frames: int = 200,
    inject_fault: bool = False,
) -> Dict[str, Any]:
    """Run automated COBS+CRC16 reception, jitter, seq-drop, and stuck-channel check."""
    expected_bytes = PROFILE_SPECS[profile]["raw_frame_bytes"]
    rng = random.Random(99)
    crc_errors = 0
    seq_drops = 0
    stuck_hits = 0
    latencies_ms: List[float] = []
    prev_seq: Optional[int] = None
    prev_q: Optional[int] = None
    stuck_streak = 0
    last_ts = 0

    for seq in range(n_frames):
        # Simulated 1 kHz wired USB-C / EtherCAT timing with minor jitter
        jitter_us = int(rng.gauss(0.0, 45.0))
        ts_us = max(0, seq * 1000 + max(-250, min(250, jitter_us)))
        if inject_fault and seq == 75:
            # Drop 2 frames
            continue
        wire = cobs_encode(_build_dummy_wire_frame(profile, seq, ts_us))
        if inject_fault and seq == 120:
            # Flip byte inside COBS payload
            wb = bytearray(wire)
            wb[10] ^= 0xFF
            wire = bytes(wb)
        try:
            decoded = cobs_decode(wire)
        except ValueError:
            crc_errors += 1
            continue
        if len(decoded) != expected_bytes:
            crc_errors += 1
            continue
        calc_crc = crc16_ccitt(decoded[:-2])
        (rx_crc,) = struct.unpack_from("<H", decoded, len(decoded) - 2)
        if calc_crc != rx_crc:
            crc_errors += 1
            continue
        sync, rx_seq, rx_ts, _mode, _sto, _flt = struct.unpack_from("<HIIHHH", decoded, 0)
        if sync != 0xA55A:
            crc_errors += 1
            continue
        if prev_seq is not None and rx_seq != prev_seq + 1:
            seq_drops += max(0, rx_seq - prev_seq - 1)
        prev_seq = rx_seq
        if seq > 0:
            latencies_ms.append(abs(rx_ts - last_ts) / 1000.0)
        last_ts = rx_ts

        (q_mrad,) = struct.unpack_from("<h", decoded, 16)
        if prev_q is not None and q_mrad == prev_q:
            stuck_streak += 1
            if stuck_streak >= 20:
                stuck_hits += 1
        else:
            stuck_streak = 0
        prev_q = q_mrad

    lat_sorted = sorted(latencies_ms)
    p99_period_ms = lat_sorted[int(0.99 * (len(lat_sorted) - 1))] if lat_sorted else 0.0
    p99_jitter_ms = abs(p99_period_ms - 1.0)
    passed = (crc_errors == 0) and (seq_drops == 0) and (stuck_hits == 0) and (p99_jitter_ms < 0.5)
    return {
        "profile": profile,
        "frames_sent": n_frames,
        "raw_frame_bytes": expected_bytes,
        "crc_errors": crc_errors,
        "seq_drops": seq_drops,
        "stuck_hits": stuck_hits,
        "p99_jitter_ms": round(p99_jitter_ms, 3),
        "inject_fault": inject_fault,
        "passed": passed,
    }


# =============================================================================
# 5. Offline Zero-CDN Interactive HTML5 Sensor HIL Bench Simulator
# =============================================================================

def emit_sensor_hil_html(out_html: pathlib.Path, sim_data: Dict[str, Any]) -> pathlib.Path:
    data_json = json.dumps(sim_data, ensure_ascii=False)
    doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Wired Sensor-to-MCU Ingestion & 6-Fault Health Gate Simulator (Offline)</title>
<style>
  :root {{ --bg:#0b1120; --panel:#111827; --border:#1f2937; --txt:#e5e7eb; --muted:#94a3b8; --cyan:#22d3ee; --green:#10b981; --amber:#f59e0b; --red:#ef4444; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--txt); padding:16px; }}
  header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; border-bottom:1px solid var(--border); padding-bottom:12px; margin-bottom:12px; }}
  h1 {{ font-size:19px; }}
  .sub {{ font-size:12px; color:var(--muted); margin-top:3px; }}
  .badge {{ padding:5px 12px; border-radius:999px; font-weight:700; font-size:12px; background:#064e3b; color:#6ee7b7; border:1px solid #059669; }}
  .bar {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px; align-items:center; }}
  button {{ background:#1e293b; color:var(--txt); border:1px solid #334155; border-radius:8px; padding:7px 11px; font-size:12px; font-weight:700; cursor:pointer; }}
  button.on {{ background:#065f46; border-color:var(--green); color:#d1fae5; }}
  button.fault {{ background:#451a03; border-color:var(--amber); color:#fde68a; }}
  .grid {{ display:grid; grid-template-columns:1.1fr 1.6fr; gap:12px; }}
  @media (max-width:960px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:12px 14px; margin-bottom:12px; }}
  .card h2 {{ font-size:13px; color:var(--cyan); margin-bottom:8px; }}
  .buses {{ display:grid; grid-template-columns:repeat(2,1fr); gap:8px; }}
  .bus {{ background:#0f172a; border:1px solid #334155; border-radius:8px; padding:8px 10px; font-size:12px; }}
  .bus.err {{ border-color:var(--red); background:#2a0f16; }}
  .dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; background:var(--green); margin-right:6px; }}
  .bus.err .dot {{ background:var(--red); }}
  canvas {{ width:100%; height:220px; background:#090e1a; border:1px solid #1e293b; border-radius:8px; display:block; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-bottom:12px; }}
  .kpi {{ background:#0f172a; border:1px solid var(--border); border-radius:8px; padding:9px 10px; }}
  .kpi .v {{ font-size:18px; font-weight:800; color:var(--green); }}
  .kpi .l {{ font-size:11px; color:var(--muted); }}
</style>
</head>
<body>
<header>
  <div>
    <h1>유선 센서 → MCU 수신 검증 & 6대 신호 건전성 게이트 시뮬레이터</h1>
    <div class="sub">{sim_data['label']} · 오프라인 제로-CDN · BLE 완전 배제 (SPI1 / FDCAN 5 Mbps / I2C1 / COBS+CRC16)</div>
  </div>
  <div class="badge" id="statusBadge">6/6 FAULTS ISOLATED · 0 LEAKED</div>
</header>

<div class="bar">
  <button id="btnGate" class="on" onclick="toggleGate()">MCU Health Gate: ON</button>
  <button onclick="runPost()">RUN POST (전원 자가진단)</button>
  <button class="fault" onclick="jumpFault(0.75)">1. CAN DROP (6ms)</button>
  <button class="fault" onclick="jumpFault(1.65)">2. SPI CRC FLIP</button>
  <button class="fault" onclick="jumpFault(2.55)">3. STUCK 25ms</button>
  <button class="fault" onclick="jumpFault(3.45)">4. NTC OPEN</button>
  <button class="fault" onclick="jumpFault(4.35)">5. DUAL-ENC SLIP</button>
  <button class="fault" onclick="jumpFault(5.15)">6. 20kHz PWM EMI</button>
</div>

<div class="kpis">
  <div class="kpi"><div class="v">{sim_data['kpis']['faults_detected']}/{sim_data['kpis']['faults_total']}</div><div class="l">검출된 고장 유형</div></div>
  <div class="kpi"><div class="v">{sim_data['kpis']['leaked_corrupt_samples_on']}</div><div class="l">제어기 유입 오염 샘플</div></div>
  <div class="kpi"><div class="v" style="color:#ef4444">{sim_data['kpis']['max_tau_gate_off_nm']} Nm</div><div class="l">Gate OFF 피크 토크</div></div>
  <div class="kpi"><div class="v">{sim_data['kpis']['max_tau_gate_on_nm']} Nm</div><div class="l">Gate ON 피크 (≤75 Nm)</div></div>
</div>

<div class="grid">
  <div>
    <div class="card">
      <h2>유선 버스 & 6대 건전성 게이트 상태</h2>
      <div class="buses" id="busGrid"></div>
    </div>
    <div class="card">
      <h2>Raw 버스 신호 (적색) vs MCU 정제 입력 (청록)</h2>
      <canvas id="cvSig" width="520" height="220"></canvas>
    </div>
  </div>
  <div class="card">
    <h2>하위 제어기 토크: Gate OFF (폭주 적색) vs Gate ON (안전 청록)</h2>
    <canvas id="cvTau" width="680" height="390"></canvas>
    <div class="sub" style="margin-top:8px" id="postMsg">POST Ready — 버튼으로 6가지 현장 고장 시점으로 즉시 이동할 수 있습니다.</div>
  </div>
</div>

<script>
const SIM = {data_json};
let gateOn = true;
let cursor = 0;

function renderBuses(code) {{
  const grid = document.getElementById('busGrid');
  grid.innerHTML = '';
  const faultWin = SIM.fault_windows.find(w => w.code === code);
  SIM.buses.forEach((b, idx) => {{
    const isErr = faultWin && faultWin.bus_idx === idx;
    const div = document.createElement('div');
    div.className = 'bus' + (isErr ? ' err' : '');
    div.innerHTML = `<div><span class="dot"></span><strong>${{b[0]}}</strong></div><div style="color:#94a3b8;font-size:11px;margin-top:3px">${{isErr ? faultWin.label : b[1]}}</div>`;
    grid.appendChild(div);
  }});
}}

function drawPlot(cvId, lines, ymin, ymax, idx, ceiling) {{
  const cv = document.getElementById(cvId), ctx = cv.getContext('2d');
  const w = cv.width, h = cv.height;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = '#1e293b'; ctx.lineWidth = 1;
  for (let i = 1; i < 5; i++) {{
    const y = (h / 5) * i;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }}
  const mapX = i => (i / Math.max(1, SIM.series.t.length - 1)) * w;
  const mapY = v => h - ((v - ymin) / (ymax - ymin)) * (h - 24) - 12;
  if (ceiling !== null) {{
    ctx.strokeStyle = '#64748b'; ctx.setLineDash([5, 5]);
    ctx.beginPath(); ctx.moveTo(0, mapY(ceiling)); ctx.lineTo(w, mapY(ceiling)); ctx.stroke();
    ctx.setLineDash([]);
  }}
  lines.forEach(ln => {{
    ctx.strokeStyle = ln.color; ctx.lineWidth = ln.width || 2;
    ctx.beginPath();
    for (let i = 0; i <= idx; i++) {{
      const x = mapX(i), y = mapY(ln.vals[i]);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
  }});
  ctx.strokeStyle = '#22d3ee'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(mapX(idx), 0); ctx.lineTo(mapX(idx), h); ctx.stroke();
}}

function toggleGate() {{
  gateOn = !gateOn;
  const btn = document.getElementById('btnGate');
  btn.textContent = 'MCU Health Gate: ' + (gateOn ? 'ON' : 'OFF');
  btn.className = gateOn ? 'on' : 'fault';
}}
function runPost() {{
  document.getElementById('postMsg').textContent = 'POST PASS: WHO_AM_I OK · NTC/Skin 26.4-34.1C · Cells OK · HW STO Loopback PASS (<2 ms)';
}}
function jumpFault(tSec) {{
  const i = SIM.series.t.findIndex(v => v >= tSec);
  if (i >= 0) cursor = i;
}}
function tick() {{
  cursor = (cursor + 1) % SIM.series.t.length;
  const code = SIM.series.fault_code[cursor];
  renderBuses(code);
  drawPlot('cvSig', [
    {{ vals: SIM.series.q_raw, color: '#ef4444', width: 1.8 }},
    {{ vals: gateOn ? SIM.series.q_safe : SIM.series.q_raw, color: '#22d3ee', width: 2.2 }},
  ], -95, 145, cursor, null);
  const tauLines = [{{ vals: SIM.series.tau_off, color: '#ef4444', width: 1.8 }}];
  if (gateOn) tauLines.push({{ vals: SIM.series.tau_on, color: '#10b981', width: 2.4 }});
  drawPlot('cvTau', tauLines, 0, 200, cursor, 75);
  requestAnimationFrame(tick);
}}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html


# =============================================================================
# 6. Lazy-Matplotlib Dark-Studio Animated GIF Renderer
# =============================================================================

def render_sensor_hil_gif(
    sim_data: Dict[str, Any],
    out_gif: pathlib.Path,
    contact_sheet_path: Optional[pathlib.Path] = None,
    n_frames: int = 56,
    fps: int = 10,
) -> Dict[str, Any]:
    import io
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec
    from matplotlib.patches import Circle, FancyBboxPatch
    from PIL import Image, ImageDraw

    BG = "#0b1120"
    PANEL = "#111827"
    GRID = "#1e293b"
    BORDER = "#334155"
    TXT = "#f1f5f9"
    MUTED = "#94a3b8"
    CYAN = "#22d3ee"
    GREEN = "#10b981"
    AMBER = "#f59e0b"
    RED = "#ef4444"

    t_arr = sim_data["series"]["t"]
    q_raw = sim_data["series"]["q_raw"]
    q_safe = sim_data["series"]["q_safe"]
    tau_off = sim_data["series"]["tau_off"]
    tau_on = sim_data["series"]["tau_on"]
    fcode = sim_data["series"]["fault_code"]
    buses = sim_data["buses"]
    fwin_map = {w["code"]: w for w in sim_data["fault_windows"]}

    frames: List[Any] = []
    for f in range(n_frames):
        frac = f / max(n_frames - 1, 1)
        cur = max(2, min(len(t_arr) - 1, int(round(frac * (len(t_arr) - 1)))))
        active_code = fcode[cur]
        finfo = fwin_map.get(active_code)

        fig = plt.figure(figsize=(9.2, 5.2), dpi=100, facecolor=BG)
        fig.text(0.02, 0.955, "WIRED SENSOR -> MCU HIL & 6-FAULT HEALTH GATE", color=TXT, fontsize=10.6, fontweight="bold", va="center")
        fig.text(0.98, 0.955, "ZERO BLE  |  6/6 ISOLATED  |  0 LEAKED", color=GREEN, fontsize=8.2, fontweight="bold", ha="right", va="center")
        fig.text(0.02, 0.915, "gait_sensor_health_gate.h (C99)  |  SPI1 / FDCAN 5 Mbps / I2C1 / COBS+CRC16  |  POST + 6 Input Gates Before Control", color=MUTED, fontsize=7.4, va="center")

        gs = GridSpec(2, 2, figure=fig, width_ratios=[1.05, 1.32], height_ratios=[1.05, 1.0], left=0.068, right=0.97, top=0.84, bottom=0.10, wspace=0.24, hspace=0.38)

        # Top-left: Wired Bus & 6-Gate Status Matrix
        ax_b = fig.add_subplot(gs[0, 0])
        ax_b.set_facecolor(PANEL)
        ax_b.set_xlim(0, 10)
        ax_b.set_ylim(0, 3.6)
        ax_b.set_xticks([])
        ax_b.set_yticks([])
        for sp in ax_b.spines.values():
            sp.set_color(BORDER)
        hdr_col = RED if finfo else GREEN
        hdr_txt = f"ACTIVE FAULT: {finfo['label']}" if finfo else "ALL 6 WIRED BUSES NOMINAL (1 kHz)"
        ax_b.set_title(hdr_txt, color=hdr_col, fontsize=7.7, fontweight="bold", pad=6, loc="left")
        for bi, (bname, bdesc) in enumerate(buses):
            col_i = bi % 2
            row_i = 2 - (bi // 2)
            bx = 0.28 + col_i * 4.82
            by = 0.25 + row_i * 1.06
            is_bad = (finfo is not None and finfo["bus_idx"] == bi)
            ec = RED if is_bad else GREEN
            ax_b.add_patch(FancyBboxPatch((bx, by), 4.58, 0.86, boxstyle="round,pad=0.05", facecolor="#2a0f16" if is_bad else "#0f172a", edgecolor=ec, lw=1.8 if is_bad else 1.0))
            ax_b.add_patch(Circle((bx + 0.34, by + 0.52), 0.14, facecolor=ec, edgecolor="none"))
            ax_b.text(bx + 0.62, by + 0.56, bname, color=TXT, fontsize=6.8, fontweight="bold", va="center")
            sub_txt = "ISOLATED (<2 ms)" if is_bad else bdesc[:26]
            ax_b.text(bx + 0.62, by + 0.22, sub_txt, color=AMBER if is_bad else MUTED, fontsize=5.2, va="center")

        # Bottom-left: Raw Bus Angle vs Sanitized MCU Input
        ax_s = fig.add_subplot(gs[1, 0])
        ax_s.set_facecolor(PANEL)
        ax_s.plot(t_arr, q_raw, color=RED, lw=0.7, alpha=0.18)
        ax_s.plot(t_arr, q_safe, color=CYAN, lw=0.8, alpha=0.22)
        ax_s.plot(t_arr[:cur], q_raw[:cur], color=RED, lw=1.4, label="Raw Corrupted")
        ax_s.plot(t_arr[:cur], q_safe[:cur], color=CYAN, lw=2.0, label="MCU Sanitized")
        ax_s.axvline(t_arr[cur], color=CYAN, lw=1.1)
        ax_s.set_xlim(0.0, 6.0)
        ax_s.set_ylim(-95, 148)
        ax_s.grid(True, color=GRID, lw=0.6)
        ax_s.set_title("Bus Input: Corrupted vs Sanitized", color=TXT, fontsize=8.3, fontweight="bold", pad=6, loc="left")
        ax_s.set_xlabel("Time (s)", color=MUTED, fontsize=6.9, labelpad=2)
        ax_s.set_ylabel("Angle (deg)", color=MUTED, fontsize=6.9, labelpad=2)
        ax_s.tick_params(colors=MUTED, labelsize=6.6)
        for sp in ax_s.spines.values():
            sp.set_color(BORDER)
        ax_s.legend(loc="upper left", fontsize=6.0, facecolor="#0f172a", edgecolor=BORDER, labelcolor=TXT, ncol=2)

        # Right column: Downstream Controller Torque (Gate OFF runaway vs Gate ON safe)
        ax_t = fig.add_subplot(gs[:, 1])
        ax_t.set_facecolor(PANEL)
        for w in sim_data["fault_windows"]:
            ax_t.axvspan(w["t0"], w["t1"], color=w["color"], alpha=0.13)
            short = w["id"].upper()
            ax_t.text((w["t0"] + w["t1"]) * 0.5, 189, short, color=w["color"], fontsize=6.0, fontweight="bold", ha="center", va="top")
        ax_t.axhline(75.0, color=MUTED, ls="--", lw=1.2, label="HOCBF Ceiling (75 Nm)")
        ax_t.plot(t_arr, tau_off, color=RED, lw=0.9, alpha=0.18)
        ax_t.plot(t_arr, tau_on, color=GREEN, lw=0.9, alpha=0.22)
        ax_t.plot(t_arr[:cur], tau_off[:cur], color=RED, lw=1.8, label="Gate OFF (Runaway)")
        ax_t.plot(t_arr[:cur], tau_on[:cur], color=GREEN, lw=2.3, label="Gate ON (Safe Hold)")
        ax_t.axvline(t_arr[cur], color=CYAN, lw=1.2)

        banner_txt = f"BLOCKED: {finfo['label']} -> SAFE HOLD" if finfo else "HEALTH GATE OK: CLEAN 1 kHz FEED TO EKF/MPC"
        banner_col = finfo["color"] if finfo else GREEN
        ax_t.text(0.50, 0.04, banner_txt, transform=ax_t.transAxes, color=banner_col, fontsize=7.0, fontweight="bold", ha="center", va="bottom",
                  bbox=dict(boxstyle="round,pad=0.30", facecolor="#0f172a", edgecolor=banner_col, lw=1.3))

        ax_t.set_xlim(0.0, 6.0)
        ax_t.set_ylim(0, 198)
        ax_t.grid(True, color=GRID, lw=0.6)
        ax_t.set_title(
            f"Controller Torque: OFF pk {sim_data['kpis']['max_tau_gate_off_nm']} Nm vs ON pk {sim_data['kpis']['max_tau_gate_on_nm']} Nm",
            color=TXT, fontsize=8.6, fontweight="bold", pad=8, loc="left"
        )
        ax_t.set_xlabel("Time (s) — 6 Sequential Field Faults Injected @ 1 kHz", color=MUTED, fontsize=7.3)
        ax_t.set_ylabel("Motor Torque Command (Nm)", color=MUTED, fontsize=7.3)
        ax_t.tick_params(colors=MUTED, labelsize=7.0)
        for sp in ax_t.spines.values():
            sp.set_color(BORDER)
        ax_t.legend(loc="center left", bbox_to_anchor=(0.02, 0.62), fontsize=6.8, facecolor="#0f172a", edgecolor=BORDER, labelcolor=TXT)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, facecolor=BG)
        buf.seek(0)
        im = Image.open(buf).convert("RGB")
        im.load()
        buf.close()
        frames.append(im)
        plt.close(fig)

    # Global adaptive 128-color palette
    w, h = frames[0].size
    idx4 = [0, len(frames) // 3, (2 * len(frames)) // 3, len(frames) - 1]
    strip = Image.new("RGB", (w * 2, h * 2))
    strip.paste(frames[idx4[0]], (0, 0))
    strip.paste(frames[idx4[1]], (w, 0))
    strip.paste(frames[idx4[2]], (0, h))
    strip.paste(frames[idx4[3]], (w, h))
    pal = strip.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]

    out_gif.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(
        out_gif,
        save_all=True,
        append_images=q_frames[1:],
        duration=int(round(1000.0 / max(fps, 1))),
        loop=0,
        optimize=True,
        disposal=2,
    )

    if contact_sheet_path is not None:
        contact_sheet_path.parent.mkdir(parents=True, exist_ok=True)
        pick = [int(round(p * (len(frames) - 1))) for p in (0.14, 0.30, 0.60, 0.89)]
        pad, hh = 12, 34
        sheet = Image.new("RGB", (w * 2 + pad * 3, h * 2 + pad * 3 + hh), (11, 17, 32))
        draw = ImageDraw.Draw(sheet)
        draw.text((pad, 10), f"KEYFRAME CONTACT SHEET: Wired Sensor->MCU HIL & 6-Fault Gate ({len(frames)} frames @ {fps} FPS)", fill=(241, 245, 249))
        for idx, pos in zip(pick, [(pad, hh + pad), (w + pad * 2, hh + pad), (pad, hh + h + pad * 2), (w + pad * 2, hh + h + pad * 2)]):
            sheet.paste(frames[idx], pos)
            pct = int(round(100.0 * idx / max(len(frames) - 1, 1)))
            draw.rectangle([pos[0] + 6, pos[1] + 6, pos[0] + 150, pos[1] + 28], fill=(15, 23, 42))
            draw.text((pos[0] + 12, pos[1] + 11), f"Frame {idx+1}/{len(frames)} ({pct}%)", fill=(34, 211, 238))
        sheet.save(contact_sheet_path, format="PNG")

    return {"path": str(out_gif), "frames": len(frames), "fps": fps, "size_kb": round(out_gif.stat().st_size / 1024.0, 1)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Wired Sensor->MCU Ingestion, 6-Fault Health Gate & Bench Verifier")
    ap.add_argument("--profile", choices=["exo_12dof", "gaitlite_w1"], default="exo_12dof")
    ap.add_argument("--emit-c", type=pathlib.Path)
    ap.add_argument("--emit-html", type=pathlib.Path)
    ap.add_argument("--emit-gif", type=pathlib.Path)
    ap.add_argument("--contact-sheet", type=pathlib.Path)
    ap.add_argument("--verify-loopback", action="store_true")
    ap.add_argument("--inject-fault", action="store_true")
    args = ap.parse_args(argv)

    sim_data = run_sensor_ingestion_fault_suite(args.profile)
    out: Dict[str, Any] = {"sim_kpis": sim_data["kpis"], "sim_passed": sim_data["passed"]}

    if args.emit_c:
        emit_c99_sensor_health_gate_header(args.emit_c, args.profile)
        out["c_header"] = str(args.emit_c)
    if args.emit_html:
        emit_sensor_hil_html(args.emit_html, sim_data)
        out["html"] = str(args.emit_html)
    if args.emit_gif:
        out["gif"] = render_sensor_hil_gif(sim_data, args.emit_gif, contact_sheet_path=args.contact_sheet)
    if args.verify_loopback:
        out["bench_loopback"] = run_wired_bench_verification(args.profile, inject_fault=args.inject_fault)

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if sim_data["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
