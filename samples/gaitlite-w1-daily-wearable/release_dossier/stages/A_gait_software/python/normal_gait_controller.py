#!/usr/bin/env python3
"""Standalone Multi-Terrain Normal-Gait Correction Controller & Simulator.

Disorder: Daily-Life Mobility Weakness / Aging Assist (노인/일상 보행보조 초경량형 (<2.5 kg))
Target Joint: hip
Control Law: Minimal-Sensor 5-Mode Classifier + Phase-Lead Hip Assist + DOB + HOCBF
Terrains: level_walk, ramp_ascent, ramp_descent, stair_ascent, stair_descent
Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict

TERRAINS = {'level_walk': {'label_ko': '평지 걷기', 'label_en': 'Level Walking', 'torque_scale': 1.0, 'kp_scale': 1.0, 'kd_scale': 1.0, 'stride_freq_hz': 0.85, 'regenerative_braking': False, 'power_mode': 'balanced', 'rom_override_rad': {'hip': (-0.45, 1.2), 'knee': (-0.05, 1.65), 'ankle': (-0.5, 0.4)}, 'norm_deg': {'hip': [(0.0, 25.0), (0.1, 22.0), (0.25, 5.0), (0.42, -10.0), (0.55, -5.0), (0.68, 15.0), (0.8, 28.0), (0.95, 27.0), (1.0, 25.0)], 'knee': [(0.0, 5.0), (0.1, 15.0), (0.25, 5.0), (0.42, 5.0), (0.55, 35.0), (0.68, 60.0), (0.8, 50.0), (0.95, 8.0), (1.0, 5.0)], 'ankle': [(0.0, 0.0), (0.1, -8.0), (0.25, 5.0), (0.42, 10.0), (0.55, -15.0), (0.68, -5.0), (0.8, 2.0), (0.95, 0.0), (1.0, 0.0)]}}, 'ramp_ascent': {'label_ko': '경사 오르기', 'label_en': 'Ramp Ascent (+8°)', 'torque_scale': 1.28, 'kp_scale': 1.15, 'kd_scale': 1.05, 'stride_freq_hz': 0.78, 'regenerative_braking': False, 'power_mode': 'concentric_lift', 'rom_override_rad': {'hip': (-0.45, 1.32), 'knee': (-0.05, 1.72), 'ankle': (-0.45, 0.5)}, 'norm_deg': {'hip': [(0.0, 36.0), (0.1, 32.0), (0.25, 16.0), (0.42, -4.0), (0.55, 4.0), (0.68, 24.0), (0.8, 40.0), (0.95, 38.0), (1.0, 36.0)], 'knee': [(0.0, 18.0), (0.1, 26.0), (0.25, 12.0), (0.42, 8.0), (0.55, 34.0), (0.68, 62.0), (0.8, 52.0), (0.95, 22.0), (1.0, 18.0)], 'ankle': [(0.0, 8.0), (0.1, 2.0), (0.25, 12.0), (0.42, 16.0), (0.55, -12.0), (0.68, 2.0), (0.8, 10.0), (0.95, 9.0), (1.0, 8.0)]}}, 'ramp_descent': {'label_ko': '경사 내려가기', 'label_en': 'Ramp Descent (-8°)', 'torque_scale': 1.22, 'kp_scale': 1.1, 'kd_scale': 1.35, 'stride_freq_hz': 0.8, 'regenerative_braking': True, 'power_mode': 'eccentric_regen', 'rom_override_rad': {'hip': (-0.45, 1.2), 'knee': (-0.05, 1.75), 'ankle': (-0.52, 0.45)}, 'norm_deg': {'hip': [(0.0, 20.0), (0.1, 16.0), (0.25, 2.0), (0.42, -10.0), (0.55, -2.0), (0.68, 12.0), (0.8, 25.0), (0.95, 22.0), (1.0, 20.0)], 'knee': [(0.0, 12.0), (0.1, 24.0), (0.25, 22.0), (0.42, 28.0), (0.55, 48.0), (0.68, 66.0), (0.8, 50.0), (0.95, 18.0), (1.0, 12.0)], 'ankle': [(0.0, -4.0), (0.1, -10.0), (0.25, 6.0), (0.42, 14.0), (0.55, -16.0), (0.68, -6.0), (0.8, 0.0), (0.95, -2.0), (1.0, -4.0)]}}, 'stair_ascent': {'label_ko': '계단 오르기', 'label_en': 'Stair Ascent', 'torque_scale': 1.65, 'kp_scale': 1.35, 'kd_scale': 1.15, 'stride_freq_hz': 0.62, 'regenerative_braking': False, 'power_mode': 'high_concentric_lift', 'rom_override_rad': {'hip': (-0.3, 1.42), 'knee': (-0.05, 1.9), 'ankle': (-0.45, 0.52)}, 'norm_deg': {'hip': [(0.0, 58.0), (0.1, 48.0), (0.25, 28.0), (0.42, 12.0), (0.55, 14.0), (0.68, 42.0), (0.8, 66.0), (0.95, 62.0), (1.0, 58.0)], 'knee': [(0.0, 56.0), (0.1, 42.0), (0.25, 22.0), (0.42, 10.0), (0.55, 26.0), (0.68, 80.0), (0.8, 94.0), (0.95, 68.0), (1.0, 56.0)], 'ankle': [(0.0, 10.0), (0.1, 8.0), (0.25, 12.0), (0.42, 16.0), (0.55, -14.0), (0.68, 0.0), (0.8, 14.0), (0.95, 12.0), (1.0, 10.0)]}}, 'stair_descent': {'label_ko': '계단 내려가기', 'label_en': 'Stair Descent', 'torque_scale': 1.45, 'kp_scale': 1.2, 'kd_scale': 1.55, 'stride_freq_hz': 0.65, 'regenerative_braking': True, 'power_mode': 'high_eccentric_regen', 'rom_override_rad': {'hip': (-0.35, 1.25), 'knee': (-0.05, 1.92), 'ankle': (-0.55, 0.5)}, 'norm_deg': {'hip': [(0.0, 18.0), (0.1, 14.0), (0.25, 10.0), (0.42, 14.0), (0.55, 26.0), (0.68, 38.0), (0.8, 32.0), (0.95, 22.0), (1.0, 18.0)], 'knee': [(0.0, 12.0), (0.1, 26.0), (0.25, 44.0), (0.42, 68.0), (0.55, 88.0), (0.68, 94.0), (0.8, 62.0), (0.95, 24.0), (1.0, 12.0)], 'ankle': [(0.0, -18.0), (0.1, -4.0), (0.25, 8.0), (0.42, 16.0), (0.55, 14.0), (0.68, -10.0), (0.8, -16.0), (0.95, -18.0), (1.0, -18.0)]}}}

JOINT = "hip"
J_NOM = 0.08
B_NOM = 0.15
M_L_G = 3.0
OMEGA_Q = 2.0 * math.pi * 18.0
KP_BASE = 22.0
KD_BASE = 3.4
MAX_TORQUE_BASE = 18.0
MAX_RATE_BASE = 160.0
VOL_GAIN = 0.48
DEFICIT_BIAS_NM = -2.0
FREEZE_WINDOW = False
DEFAULT_TERRAIN = "level_walk"


def normal_ref_rad(terrain: str, phase_0_1: float) -> float:
    p = phase_0_1 % 1.0
    pts = TERRAINS[terrain]["norm_deg"][JOINT]
    for i in range(len(pts) - 1):
        p0, v0 = pts[i]
        p1, v1 = pts[i + 1]
        if p0 <= p <= p1:
            u = (p - p0) / max(p1 - p0, 1e-6)
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            return math.radians(v0 + w * (v1 - v0))
    return math.radians(pts[0][1])


def simulate(terrain: str, assisted: bool, duration_s: float = 2.4, dt: float = 0.002) -> Dict[str, float]:
    tp = TERRAINS[terrain]
    stride_freq_hz = tp["stride_freq_hz"]
    rom_min, rom_max = tp["rom_override_rad"][JOINT]
    max_torque = MAX_TORQUE_BASE * tp["torque_scale"]
    max_rate = MAX_RATE_BASE * tp["torque_scale"]
    kp = KP_BASE * tp["kp_scale"]
    kd = KD_BASE * tp["kd_scale"]

    steps = int(round(duration_s / dt))
    q = normal_ref_rad(terrain, 0.0)
    qd = 0.0
    dob_z = 0.0
    prev_tau = 0.0
    sq_err = 0.0
    eval_n = 0
    peak_tau = 0.0
    rom_violations = 0
    cbf_hits = 0

    for k in range(steps):
        t = k * dt
        phi = (stride_freq_hz * t) % 1.0
        q_ref = normal_ref_rad(terrain, phi)
        qd_ref = (normal_ref_rad(terrain, phi + 0.005) - normal_ref_rad(terrain, phi - 0.005)) / (0.01 / stride_freq_hz)

        freeze_mult = 0.05 if (FREEZE_WINDOW and 0.6 <= t <= 1.2) else 1.0
        tau_vol = VOL_GAIN * freeze_mult * (12.0 * (q_ref - q) + 2.0 * (qd_ref - qd))
        tau_path = DEFICIT_BIAS_NM

        if assisted:
            dz = -OMEGA_Q * dob_z + OMEGA_Q * (prev_tau + OMEGA_Q * J_NOM * qd - B_NOM * qd)
            dob_z += dz * dt
            d_hat = OMEGA_Q * J_NOM * qd - dob_z

            g_ff = M_L_G * math.sin(q)
            f_ff = B_NOM * qd
            u = kp * (q_ref - q) + kd * (qd_ref - qd) + g_ff + f_ff - 0.4 * d_hat

            a1, a2 = 12.0, 8.0
            u_max_cbf = J_NOM * (a1 * a2 * (rom_max - q) - (a1 + a2) * qd)
            u_min_cbf = J_NOM * (-(a1 + a2) * qd - a1 * a2 * (q - rom_min))
            u_cbf = max(u_min_cbf, min(u_max_cbf, u))
            if abs(u_cbf - u) > 1e-9:
                cbf_hits += 1

            max_step = max_rate * dt
            delta = u_cbf - prev_tau
            if abs(delta) > max_step:
                u_cbf = prev_tau + math.copysign(max_step, delta)
            tau_assist = max(-max_torque, min(max_torque, u_cbf))
            prev_tau = tau_assist
        else:
            tau_assist = 0.0

        peak_tau = max(peak_tau, abs(tau_assist))
        qdd = (tau_assist + tau_vol + tau_path - M_L_G * math.sin(q) - B_NOM * qd) / J_NOM
        qd += qdd * dt
        q += qd * dt

        if q > rom_max + 1e-4 or q < rom_min - 1e-4:
            if assisted:
                rom_violations += 1
            q = max(rom_min, min(rom_max, q))
            qd = 0.0

        if t >= 0.4:
            sq_err += (q_ref - q) ** 2
            eval_n += 1

    rmse_deg = math.degrees(math.sqrt(sq_err / max(eval_n, 1)))
    return {
        "rmse_deg": round(rmse_deg, 3),
        "peak_assist_torque_nm": round(peak_tau, 3),
        "max_torque_nm": round(max_torque, 3),
        "rom_violations": rom_violations,
        "cbf_interventions": cbf_hits,
    }


def run_comparison(terrain: str | None = None) -> Dict:
    t_key = terrain or DEFAULT_TERRAIN
    if t_key == "all":
        per_t = {k: run_comparison(k) for k in TERRAINS}
        return {
            "disorder": "geriatric_frailty",
            "target_joint": JOINT,
            "all_terrains_ok": all(v["converged_toward_normal_gait"] for v in per_t.values()),
            "all_terrains": per_t,
        }
    unassisted = simulate(t_key, assisted=False)
    assisted = simulate(t_key, assisted=True)
    improv = (unassisted["rmse_deg"] - assisted["rmse_deg"]) / max(unassisted["rmse_deg"], 1e-6) * 100.0
    tp = TERRAINS[t_key]
    return {
        "disorder": "geriatric_frailty",
        "terrain": t_key,
        "target_joint": JOINT,
        "regenerative_braking": tp["regenerative_braking"],
        "unassisted_rmse_deg": unassisted["rmse_deg"],
        "assisted_rmse_deg": assisted["rmse_deg"],
        "tracking_improvement_pct": round(improv, 2),
        "peak_assist_torque_nm": assisted["peak_assist_torque_nm"],
        "max_torque_nm": assisted["max_torque_nm"],
        "rom_violations": assisted["rom_violations"],
        "cbf_interventions": assisted["cbf_interventions"],
        "converged_toward_normal_gait": assisted["rmse_deg"] < unassisted["rmse_deg"] and assisted["rom_violations"] == 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--terrain", choices=[*TERRAINS.keys(), "all"], default=None)
    args = parser.parse_args()
    if args.simulate:
        print(json.dumps(run_comparison(args.terrain), indent=2))
    else:
        parser.print_help()
