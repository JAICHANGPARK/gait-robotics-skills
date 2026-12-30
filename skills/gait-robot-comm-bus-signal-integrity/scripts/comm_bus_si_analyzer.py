#!/usr/bin/env python3
"""
Gait Robot Communication Bus & Oscilloscope Signal-Integrity Analyzer.

Pure Python 3 standard library ONLY.
Evaluates inter-board sensor/actuator communication links (I2C, UART, SPI,
RS-485, CAN-FD, EtherCAT) against closed-form RC, transmission-line, reflection,
ground-bounce EMI, and eye-opening limits. Also exports complete per-link cable
and protocol harness specifications for GaitLite-W1 and 12-DOF Clinical Exo.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

C0 = 299_792_458.0  # m/s
VP_FACTOR = 0.66    # typical PUR twisted-pair / PTFE velocity factor
V_PROP = C0 * VP_FACTOR  # ~1.98e8 m/s


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def analyze_link(
    protocol: str,
    length_m: float,
    bitrate_bps: float,
    *,
    cable_pf_per_m: float = 110.0,
    num_nodes: int = 2,
    pin_pf: float = 10.0,
    r_pullup_ohm: float = 4700.0,
    r_term_ohm: Optional[float] = None,
    r_series_ohm: float = 0.0,
    split_term_cap_nf: float = 0.0,
    stub_length_m: float = 0.05,
    z0_ohm: Optional[float] = None,
    motor_emi_amp_a: float = 18.0,
    shielded: bool = False,
    cm_choke: bool = False,
    name: str = "",
) -> Dict[str, Any]:
    proto = protocol.lower().strip()
    if length_m < 0 or bitrate_bps <= 0:
        raise ValueError("length_m must be >= 0 and bitrate_bps must be > 0")

    t_bit_ns = 1e9 / bitrate_bps
    c_tot_pf = cable_pf_per_m * length_m + num_nodes * pin_pf + 12.0  # 12 pF connectors/PCB
    t_prop_ns = (length_m / V_PROP) * 1e9
    issues: List[str] = []
    notes: List[str] = []

    if proto == "i2c":
        z0 = z0_ohm or 100.0
        # UM10204 limits
        max_c_pf = 400.0
        if bitrate_bps <= 100_000:
            tr_lim_ns = 1000.0
        elif bitrate_bps <= 400_000:
            tr_lim_ns = 300.0
        else:
            tr_lim_ns = 120.0
        t_rise_ns = 0.8473 * r_pullup_ohm * (c_tot_pf * 1e-12) * 1e9
        v_swing = 3.3
        # Ground shift & PWM capacitive pickup on single-ended line
        dv_gnd_v = (0.045 * motor_emi_amp_a * length_m) * (0.35 if shielded else 1.0)
        noise_margin_v = 0.30 * v_swing - dv_gnd_v  # V_IL=0.3*VDD
        gamma = 0.0  # RC-dominated open drain
        l_crit_m = (t_rise_ns * 1e-9 / 6.0) * V_PROP
        # Eye opening degrades from slow RC rise + ground shift
        rc_ratio = t_rise_ns / max(t_bit_ns * 0.45, 1.0)
        eye_pct = _clamp(100.0 * (1.0 - 0.55 * rc_ratio) * (noise_margin_v / (0.30 * v_swing)), 0.0, 100.0)
        if c_tot_pf > max_c_pf:
            issues.append(f"C_tot={c_tot_pf:.0f} pF exceeds NXP UM10204 400 pF limit")
        if t_rise_ns > tr_lim_ns:
            issues.append(f"RC rise time {t_rise_ns:.0f} ns exceeds {tr_lim_ns:.0f} ns limit (shark-fin edge)")
        if noise_margin_v < 0.25:
            issues.append(f"Single-ended noise margin collapsed ({noise_margin_v:.2f} V) due to ΔV_GND={dv_gnd_v:.2f} V")
        if length_m > 0.35:
            issues.append(f"Off-board I2C length {length_m:.2f} m > 0.35 m robot EMI limit")
        rec = "Keep I2C board-local (<0.15 m); use CAN-FD (TCAN1044V) or RS-485 (THVD1450) with a local MCU"

    elif proto == "uart":
        z0 = z0_ohm or 90.0
        r_out = 30.0
        r_src = r_out + r_series_ohm
        t_rise_ns = max(5.0, 2.2 * r_src * min(c_tot_pf, 300.0) * 1e-12 * 1e9)
        l_crit_m = (t_rise_ns * 1e-9 / 6.0) * V_PROP
        if length_m > l_crit_m:
            gamma_l = 1.0  # high-Z CMOS receiver
            gamma_s = abs((r_src - z0) / (r_src + z0))
            gamma = min(1.0, 0.5 * (gamma_l + gamma_s))
        else:
            gamma = 0.05
        v_swing = 3.3
        dv_gnd_v = (0.048 * motor_emi_amp_a * length_m) * (0.35 if shielded else 1.0)
        noise_margin_v = 0.30 * v_swing - dv_gnd_v
        ring_pen = 32.0 * gamma if length_m > l_crit_m else 0.0
        eye_pct = _clamp(100.0 * (noise_margin_v / (0.30 * v_swing)) - ring_pen - 12.0 * max(0.0, length_m - 0.5), 0.0, 100.0)
        if length_m > 0.50:
            issues.append(f"Single-ended 3.3V UART length {length_m:.2f} m > 0.50 m safe robot limit")
        if noise_margin_v < 0.30:
            issues.append(f"Ground shift ΔV_GND={dv_gnd_v:.2f} V causes false start bits (margin={noise_margin_v:.2f} V)")
        if length_m > l_crit_m and r_series_ohm < 22.0:
            issues.append(f"Line {length_m:.2f} m > L_crit={l_crit_m:.2f} m without source-series damping (|Γ|={gamma:.2f})")
        rec = "Convert UART to differential RS-485 (THVD1450DR, 120 Ω STP + 560 Ω fail-safe bias)"

    elif proto == "spi":
        z0 = z0_ohm or 75.0
        r_out = 28.0
        r_src = r_out + r_series_ohm
        t_rise_ns = max(4.0, 2.2 * r_src * min(c_tot_pf, 220.0) * 1e-12 * 1e9)
        l_crit_m = (t_rise_ns * 1e-9 / 6.0) * V_PROP
        gamma_s = abs((r_src - z0) / (r_src + z0))
        gamma = gamma_s if length_m > l_crit_m else 0.08
        # Round-trip flight time must be well under half clock period
        rt_ratio = (2.0 * t_prop_ns) / max(t_bit_ns * 0.5, 1.0)
        dv_gnd_v = (0.042 * motor_emi_amp_a * length_m) * (0.28 if shielded else 1.0)
        noise_margin_v = 0.30 * 3.3 - dv_gnd_v
        eye_pct = _clamp(
            100.0 * (noise_margin_v / (0.30 * 3.3)) - 28.0 * gamma - 35.0 * max(0.0, rt_ratio - 0.15),
            0.0, 100.0,
        )
        if length_m > 0.50:
            issues.append(f"SPI length {length_m:.2f} m > 0.50 m max shielded limit")
        if length_m > l_crit_m and r_series_ohm < 22.0:
            issues.append(f"SPI needs 33-47 Ω source-series damping (L={length_m:.2f} m > L_crit={l_crit_m:.2f} m)")
        if not shielded and length_m > 0.15:
            issues.append("Off-board SPI > 0.15 m requires shielded cable with interleaved GND returns")
        if rt_ratio > 0.35:
            issues.append(f"Round-trip propagation ({2*t_prop_ns:.1f} ns) eats >35% of half clock period")
        rec = "Keep SPI <= 0.35 m with 47 Ω damping + shield, or bridge via CAN-FD (TCAN1044V)"

    elif proto == "canfd":
        z0 = z0_ohm or 120.0
        r_t = r_term_ohm if r_term_ohm is not None else 0.0
        # Effective parallel termination of both ends (user supplies single-end R_term or 0 for none)
        gamma = abs((r_t - z0) / (r_t + z0)) if r_t > 0 else 1.0
        t_rise_ns = 35.0 if bitrate_bps >= 2_000_000 else 55.0
        l_crit_m = (t_rise_ns * 1e-9 / 6.0) * V_PROP
        cm_atten = (0.22 if shielded else 0.55) * (0.45 if cm_choke else 1.0)
        dv_gnd_v = 0.045 * motor_emi_amp_a * length_m * cm_atten
        cm_limit_v = 12.0  # ISO 11898-2 / TCAN1044V common-mode range
        noise_margin_v = cm_limit_v - dv_gnd_v
        stub_lim_m = 0.10 if bitrate_bps >= 5_000_000 else 0.30
        stub_pen = 55.0 * max(0.0, stub_length_m - stub_lim_m) if bitrate_bps >= 2_000_000 else 0.0
        term_pen = 55.0 * gamma
        split_bonus = 4.0 if split_term_cap_nf >= 2.2 else 0.0
        eye_pct = _clamp(96.0 + split_bonus - term_pen - stub_pen - 2.0 * max(0.0, length_m - 10.0), 0.0, 100.0)
        if r_t <= 0 or gamma > 0.25:
            issues.append(f"Bad/missing CAN-FD termination (R_term={r_t:.1f} Ω vs Z0={z0:.0f} Ω, |Γ|={gamma:.2f})")
        if bitrate_bps >= 2_000_000 and stub_length_m > stub_lim_m:
            issues.append(f"Drop stub {stub_length_m:.2f} m exceeds {stub_lim_m:.2f} m CAN-FD limit (TI TCAN1044V @ {bitrate_bps/1e6:.0f} Mbps)")
        if bitrate_bps >= 5_000_000 and length_m > 15.0:
            issues.append(f"5 Mbps CAN-FD trunk {length_m:.1f} m > 15 m practical propagation budget")
        if noise_margin_v < 2.0:
            issues.append(f"Common-mode voltage approaching ±12 V limit (margin={noise_margin_v:.1f} V)")
        if split_term_cap_nf < 2.2:
            notes.append("Consider split termination (60.4 Ω + 60.4 Ω + 4.7 nF) for lower EMI")
        rec = "CAN-FD 120 Ω PUR STP + ACM2012 CMC + PESD2CAN ESD + split 60.4+60.4 Ω + 4.7 nF"

    elif proto == "rs485":
        z0 = z0_ohm or 120.0
        r_t = r_term_ohm if r_term_ohm is not None else 0.0
        gamma = abs((r_t - z0) / (r_t + z0)) if r_t > 0 else 1.0
        t_rise_ns = 30.0 if bitrate_bps >= 1_000_000 else 120.0
        l_crit_m = (t_rise_ns * 1e-9 / 6.0) * V_PROP
        cm_atten = (0.25 if shielded else 0.60) * (0.50 if cm_choke else 1.0)
        dv_gnd_v = 0.045 * motor_emi_amp_a * length_m * cm_atten
        noise_margin_v = 7.0 - dv_gnd_v  # RS-485 -7..+12 V CM
        eye_pct = _clamp(95.0 - 52.0 * gamma - 1.5 * max(0.0, length_m - 20.0), 0.0, 100.0)
        if r_t <= 0 or gamma > 0.25:
            issues.append(f"Bad/missing RS-485 termination (R_term={r_t:.1f} Ω vs Z0={z0:.0f} Ω, |Γ|={gamma:.2f})")
        if noise_margin_v < 1.5:
            issues.append(f"RS-485 common-mode margin low ({noise_margin_v:.1f} V)")
        rec = "RS-485 120 Ω PUR STP + 120 Ω end term + 470 Ω (3.3V) fail-safe bias + 3rd GND wire + SM712 TVS"

    elif proto == "ethercat":
        z0 = z0_ohm or 100.0
        r_t = r_term_ohm if r_term_ohm is not None else 100.0
        gamma = abs((r_t - z0) / (r_t + z0))
        t_rise_ns = 4.0
        l_crit_m = 0.13
        dv_gnd_v = 0.05  # 1.5 kVrms galvanic isolation via magnetics
        noise_margin_v = 1500.0
        eye_pct = _clamp(97.0 - 45.0 * gamma - 0.15 * max(0.0, length_m - 10.0), 0.0, 100.0)
        if gamma > 0.15:
            issues.append(f"EtherCAT impedance mismatch (|Γ|={gamma:.2f})")
        if length_m > 100.0:
            issues.append(f"100BASE-TX hop {length_m:.1f} m > 100 m IEEE 802.3u limit")
        rec = "Cat6A Flex 100 Ω PUR STP + RJ45/M12-X magnetics (1.5 kVrms isolated)"

    else:
        raise ValueError(f"Unsupported protocol: {protocol}")

    if issues:
        status = "FAIL"
    elif eye_pct < 75.0 or (gamma > 0.15 and proto in ("canfd", "rs485", "ethercat")):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "name": name or f"{proto.upper()} @ {length_m:.2f} m",
        "protocol": proto,
        "length_m": round(length_m, 3),
        "bitrate_bps": int(bitrate_bps),
        "c_total_pf": round(c_tot_pf, 1),
        "t_rise_ns": round(t_rise_ns, 1),
        "t_prop_ns": round(t_prop_ns, 2),
        "l_crit_m": round(l_crit_m, 3),
        "reflection_gamma": round(gamma, 3),
        "dv_gnd_v": round(dv_gnd_v, 3),
        "noise_margin_v": round(noise_margin_v, 3),
        "eye_opening_pct": round(eye_pct, 1),
        "status": status,
        "issues": issues,
        "notes": notes,
        "recommendation": rec,
    }


def robot_harness_preset(robot: str) -> Dict[str, Any]:
    if robot == "gaitlite_w1":
        links = [
            {
                "id": "GL-BUS-01",
                "route": "GaitLite-4L (J_ENC_L) ↔ Hip L AS5047P Encoder",
                "cable": "Silicone 6-Core Braided Shielded 26 AWG (Flex ≥10M, R≥6×OD)",
                "connector": "JST-GH 6P Keyed (3V3, GND, SCK, MISO, MOSI, CS_N)",
                "termination": "4× 47 Ω source-series damping + USBLC6-2SC6 ESD + shield @ hub GND",
                "frame": "16-bit Angle + CRC-4 @ 4 kHz (2.0 MHz SPI)",
                "utilization_pct": 12.8,
                "si": analyze_link("spi", 0.32, 2_000_000, cable_pf_per_m=95.0, r_series_ohm=47.0, shielded=True, name="Hip-L Encoder SPI"),
            },
            {
                "id": "GL-BUS-02",
                "route": "GaitLite-4L (J_ENC_R) ↔ Hip R AS5047P Encoder",
                "cable": "Silicone 6-Core Braided Shielded 26 AWG (Flex ≥10M, R≥6×OD)",
                "connector": "JST-GH 6P Keyed (3V3, GND, SCK, MISO, MOSI, CS_N)",
                "termination": "4× 47 Ω source-series damping + USBLC6-2SC6 ESD + shield @ hub GND",
                "frame": "16-bit Angle + CRC-4 @ 4 kHz (2.0 MHz SPI)",
                "utilization_pct": 12.8,
                "si": analyze_link("spi", 0.32, 2_000_000, cable_pf_per_m=95.0, r_series_ohm=47.0, shielded=True, name="Hip-R Encoder SPI"),
            },
            {
                "id": "GL-BUS-03",
                "route": "GaitLite-4L (J_CAN) ↔ External Dock / Smart BMS / Debug Trunk",
                "cable": "PUR STP 120 Ω (2×24 AWG CAN + 2×20 AWG 5V/GND, R≥8×OD)",
                "connector": "JST-GH 4P Keyed (CANH, CANL, 5V, GND)",
                "termination": "TCAN1044V + ACM2012 CMC + PESD2CAN ESD + Split 60.4+60.4 Ω + 4.7 nF",
                "frame": "CAN-FD 64B Telemetry/BMS @ 1 kHz (1/5 Mbps)",
                "utilization_pct": 14.5,
                "si": analyze_link("canfd", 1.50, 5_000_000, r_term_ohm=120.0, split_term_cap_nf=4.7, stub_length_m=0.08, shielded=True, cm_choke=True, name="Aux CAN-FD Trunk"),
            },
            {
                "id": "GL-BUS-04",
                "route": "GaitLite-4L On-Board (U_MCU ↔ ICM-42688-P + BMM350)",
                "cable": "4L PCB Microstrip (< 40 mm, L2 solid GND reference)",
                "connector": "Soldered LGA-14 + WLCSP-9 (dedicated 1.8 V TPS7A2018 LDO)",
                "termination": "4.7 kΩ I2C pull-ups (BMM350 < 25 mm) · ≥ 40 mm motor keepout",
                "frame": "1 kHz 9-Axis IMU Fusion (SPI + 400 kHz local I2C)",
                "utilization_pct": 6.4,
                "si": analyze_link("i2c", 0.03, 400_000, cable_pf_per_m=100.0, r_pullup_ohm=4700.0, num_nodes=2, motor_emi_amp_a=2.0, shielded=True, name="On-Board BMM350 I2C"),
            },
        ]
        return {"robot": "gaitlite_w1", "title": "GaitLite-W1 (2.364 kg ≤ 2.50 kg Hip Exo)", "links": links, "all_pass": all(l["si"]["status"] == "PASS" for l in links)}

    if robot == "exo_12dof":
        links = [
            {
                "id": "EXO-BUS-01",
                "route": "PelvicHub-8L (J_CAN_L) → Hip/Knee/Ankle JointRing-6L (L) → FootGRF-4L (L)",
                "cable": "PUR STP 120 Ω Continuous-Flex (2×24 AWG CAN + 2×22 AWG STO/GND, R≥8×OD)",
                "connector": "JST-GH 4P / M12 Keyed (CANH, CANL, STO_A, GND)",
                "termination": "TCAN1044V + ACM2012 CMC + PESD2CAN + Split 60.4+60.4 Ω + 4.7 nF @ Hub & Foot",
                "frame": "CAN-FD 64B (6× Joint State/Torque + 4-ch 24b GRF + IMU) @ 1 kHz (5 Mbps)",
                "utilization_pct": 38.2,
                "si": analyze_link("canfd", 1.85, 5_000_000, num_nodes=8, r_term_ohm=120.0, split_term_cap_nf=4.7, stub_length_m=0.06, shielded=True, cm_choke=True, motor_emi_amp_a=35.0, name="Left Leg CAN-FD Trunk"),
            },
            {
                "id": "EXO-BUS-02",
                "route": "PelvicHub-8L (J_CAN_R) → Hip/Knee/Ankle JointRing-6L (R) → FootGRF-4L (R)",
                "cable": "PUR STP 120 Ω Continuous-Flex (2×24 AWG CAN + 2×22 AWG STO/GND, R≥8×OD)",
                "connector": "JST-GH 4P / M12 Keyed (CANH, CANL, STO_A, GND)",
                "termination": "TCAN1044V + ACM2012 CMC + PESD2CAN + Split 60.4+60.4 Ω + 4.7 nF @ Hub & Foot",
                "frame": "CAN-FD 64B (6× Joint State/Torque + 4-ch 24b GRF + IMU) @ 1 kHz (5 Mbps)",
                "utilization_pct": 38.2,
                "si": analyze_link("canfd", 1.85, 5_000_000, num_nodes=8, r_term_ohm=120.0, split_term_cap_nf=4.7, stub_length_m=0.06, shielded=True, cm_choke=True, motor_emi_amp_a=35.0, name="Right Leg CAN-FD Trunk"),
            },
            {
                "id": "EXO-BUS-03",
                "route": "PelvicHub-8L (J_CRUTCH) ↔ CrutchUI-2L (4-Btn HMI + 3 LEDs)",
                "cable": "PUR STP 120 Ω Tether (2×26 AWG A/B + 2×24 AWG 3V3/GND, coiled flex)",
                "connector": "JST-GH 4P / M8 Keyed (3V3, GND, RS485_A, RS485_B)",
                "termination": "THVD1450DR + SM712/SOT-23 ESD + 120 Ω end term + 470 Ω (3.3V) fail-safe bias + 3rd GND",
                "frame": "RS-485 16B Packet + CRC-16 @ 200 Hz (1 Mbps)",
                "utilization_pct": 3.8,
                "si": analyze_link("rs485", 2.20, 1_000_000, r_term_ohm=120.0, shielded=True, cm_choke=True, motor_emi_amp_a=25.0, name="CrutchUI-2L RS-485 Tether"),
            },
            {
                "id": "EXO-BUS-04",
                "route": "PelvicHub-8L (J_ETH1 / M12) ↔ External Clinical PC / RT-PREEMPT Host",
                "cable": "Cat6A Flex 100 Ω PUR STP (M12 X-Code / RJ45)",
                "connector": "RJ45 Magnetics (ARJP11A) / M12 IP67",
                "termination": "LAN9252 4× 49.9 Ω + 1.5 kVrms Transformer Isolation",
                "frame": "EtherCAT 100BASE-TX PDO Sync @ 2 kHz (100 Mbps)",
                "utilization_pct": 11.4,
                "si": analyze_link("ethercat", 5.00, 100_000_000, r_term_ohm=100.0, shielded=True, cm_choke=True, name="Host EtherCAT Link"),
            },
        ]
        return {"robot": "exo_12dof", "title": "12-DOF Clinical Complete-SCI Exoskeleton (100 kg)", "links": links, "all_pass": all(l["si"]["status"] == "PASS" for l in links)}

    raise ValueError(f"Unknown robot preset: {robot}")


def render_korean_spec_md(gl: Dict[str, Any], exo: Dict[str, Any], cmp2m: List[Dict[str, Any]]) -> str:
    lines = [
        "# 보행보조 로봇 관절↔중앙보드 통신 버스·케이블·신호무결성(SI) 규격서",
        "",
        "> **생성 도구:** `skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py` (Pure Python 3 stdlib)",
        ">",
        "> **핵심 원칙:** 단일 종단(Single-Ended) `I2C`·`3.3 V UART`는 **2 m 로봇 하네스에서 RC 상승시간 초과·반사파 링잉·모터 PWM GND 바운스로 반드시 실패**하므로 **보드 내부(`< 0.15 m`)에만 제한**하고, 관절·발·목발 구간은 **`CAN-FD 5 Mbps` / `RS-485 1 Mbps` / `EtherCAT 100 Mbps` 차동 STP 케이블**로 전면 설계합니다.",
        "",
        "## 1. `L = 2.0 m` 로봇 환경(모터 PWM `18 A` 인접) 프로토콜별 파형 비교",
        "",
        "| 프로토콜 | 길이 | 속도 | 총 용량 `C_tot` | 상승시간 `t_r` | 반사계수 `\\|Γ\\|` | `ΔV_GND` | Eye Opening | 판정 | 주요 Failure / 비고 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in cmp2m:
        msg = "; ".join(r["issues"]) if r["issues"] else "규격 충족 (Clean Eye)"
        lines.append(
            f"| **{r['protocol'].upper()}** | {r['length_m']:.2f} m | {r['bitrate_bps']/1e6:.2f} Mbps | "
            f"{r['c_total_pf']:.0f} pF | {r['t_rise_ns']:.0f} ns | {r['reflection_gamma']:.2f} | "
            f"{r['dv_gnd_v']:.2f} V | {r['eye_opening_pct']:.0f}% | **{r['status']}** | {msg} |"
        )
    for preset in (gl, exo):
        lines += [
            "",
            f"## 2. {preset['title']} — 링크별 통신 케이블 & 커넥터 정의",
            "",
            "| Link ID | 경로 | 케이블 규격 | 커넥터 / 핀맵 | 종단·보호 회로 | 프레임·점유율 | SI 판정 (Eye) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :---: |",
        ]
        for l in preset["links"]:
            si = l["si"]
            lines.append(
                f"| `{l['id']}` | {l['route']} | {l['cable']} | {l['connector']} | {l['termination']} | "
                f"{l['frame']} (`{l['utilization_pct']:.1f}%`) | **{si['status']}** (`{si['eye_opening_pct']:.0f}%`) |"
            )
    lines += [
        "",
        "## 3. 오실로스코프 벤치 검증 체크리스트",
        "",
        "1. **프로브 접지:** 15 cm 악어클립 금지 → 수신단 핀 바로 옆 **짧은 스프링 그라운드 팁** 사용.",
        "2. **차동 측정:** `CAN-FD`·`RS-485`는 `CH1=CANH/A`, `CH2=CANL/B` 연결 후 **`MATH = CH1 − CH2`** 로 아이 다이어그램 확인.",
        "3. **종단 저항 DC 점검:** 전원 OFF 상태에서 `CANH–CANL` / `A–B` 저항 **`60 Ω ±2 Ω`** (양 끝단 `120 Ω × 2` 병렬) 확인.",
        "4. **부하 시험:** 모터 OFF 기준 파형과 **50–100% PWM 부하 인가 시 파형**을 모두 저장 (`오버슈트 < 20%`, `Eye ≥ 60%`).",
        "",
    ]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Gait Robot Comm-Bus & Oscilloscope SI Analyzer")
    ap.add_argument("--protocol", choices=["i2c", "uart", "spi", "rs485", "canfd", "ethercat"])
    ap.add_argument("--length-m", type=float, default=2.0)
    ap.add_argument("--bitrate-bps", type=float, default=400_000)
    ap.add_argument("--cable-pf-per-m", type=float, default=110.0)
    ap.add_argument("--r-pullup", type=float, default=4700.0)
    ap.add_argument("--r-term", type=float, default=None)
    ap.add_argument("--r-series", type=float, default=0.0)
    ap.add_argument("--split-cap-nf", type=float, default=0.0)
    ap.add_argument("--stub-m", type=float, default=0.05)
    ap.add_argument("--motor-emi-amp", type=float, default=18.0)
    ap.add_argument("--shielded", action="store_true")
    ap.add_argument("--cm-choke", action="store_true")
    ap.add_argument("--compare-2m", action="store_true")
    ap.add_argument("--robot", choices=["gaitlite_w1", "exo_12dof", "all"])
    ap.add_argument("--out-json", type=Path)
    ap.add_argument("--out-spec-md", type=Path)
    args = ap.parse_args(argv)

    cmp2m = [
        analyze_link("i2c", 2.0, 400_000, r_pullup_ohm=4700.0, name="I2C 400k @ 2m"),
        analyze_link("uart", 2.0, 1_000_000, r_series_ohm=0.0, name="UART 3.3V 1M @ 2m"),
        analyze_link("spi", 2.0, 2_000_000, r_series_ohm=0.0, name="SPI 2M @ 2m"),
        analyze_link("rs485", 2.0, 1_000_000, r_term_ohm=120.0, shielded=True, cm_choke=True, name="RS-485 1M @ 2m"),
        analyze_link("canfd", 2.0, 5_000_000, r_term_ohm=120.0, split_term_cap_nf=4.7, shielded=True, cm_choke=True, name="CAN-FD 5M @ 2m"),
        analyze_link("ethercat", 2.0, 100_000_000, r_term_ohm=100.0, shielded=True, cm_choke=True, name="EtherCAT 100M @ 2m"),
    ]

    if args.protocol:
        res = analyze_link(
            args.protocol, args.length_m, args.bitrate_bps,
            cable_pf_per_m=args.cable_pf_per_m, r_pullup_ohm=args.r_pullup,
            r_term_ohm=args.r_term, r_series_ohm=args.r_series,
            split_term_cap_nf=args.split_cap_nf, stub_length_m=args.stub_m,
            motor_emi_amp_a=args.motor_emi_amp, shielded=args.shielded, cm_choke=args.cm_choke,
        )
        txt = json.dumps(res, indent=2, ensure_ascii=False)
        if args.out_json:
            args.out_json.parent.mkdir(parents=True, exist_ok=True)
            args.out_json.write_text(txt, encoding="utf-8")
        print(txt)
        return 0 if res["status"] != "FAIL" else 1

    if args.robot:
        gl = robot_harness_preset("gaitlite_w1")
        exo = robot_harness_preset("exo_12dof")
        payload = gl if args.robot == "gaitlite_w1" else (exo if args.robot == "exo_12dof" else {"gaitlite_w1": gl, "exo_12dof": exo, "compare_2m": cmp2m})
        txt = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.out_json:
            args.out_json.parent.mkdir(parents=True, exist_ok=True)
            args.out_json.write_text(txt, encoding="utf-8")
        if args.out_spec_md:
            args.out_spec_md.parent.mkdir(parents=True, exist_ok=True)
            args.out_spec_md.write_text(render_korean_spec_md(gl, exo, cmp2m), encoding="utf-8")
        print(txt)
        return 0

    print(json.dumps(cmp2m, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
