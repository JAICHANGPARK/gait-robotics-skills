#!/usr/bin/env python3
"""Discrete d-q PMSM FOC current-loop and DC-bus regen brake chopper simulator.

Zero-dependency (Python 3 stdlib only). Demonstrates:
  - Pole-zero-cancelled PI current control with back-EMF decoupling
  - SVPWM voltage-circle saturation (V_bus / sqrt(3)) and anti-windup
  - Regenerative braking DC-bus overvoltage rise with vs without active chopper
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict


@dataclass
class PMSMParams:
    r_ohm: float = 0.22
    l_h: float = 0.00035
    kt_nm_a: float = 0.14
    pole_pairs: int = 14
    v_bus_nom_v: float = 48.0
    c_bus_f: float = 0.0010  # 1000 uF DC link

    @property
    def psi_f(self) -> float:
        return self.kt_nm_a / (1.5 * self.pole_pairs)


def simulate_foc_step(
    iq_ref_a: float = 15.0,
    omega_mech_rad_s: float = 30.0,
    bw_hz: float = 500.0,
    dt: float = 5e-5,
    duration_s: float = 0.02,
    params: PMSMParams | None = None,
) -> Dict[str, float]:
    """Simulate 20 kHz d-q current step response under SVPWM voltage saturation."""
    p = params or PMSMParams()
    wc = 2.0 * math.pi * bw_hz
    kp = p.l_h * wc
    ki = p.r_ohm * wc
    omega_e = p.pole_pairs * omega_mech_rad_s
    v_max = p.v_bus_nom_v / math.sqrt(3.0)

    i_d = 0.0
    i_q = 0.0
    int_d = 0.0
    int_q = 0.0
    iq_peak = 0.0
    rise_time_ms = -1.0
    steps = int(round(duration_s / dt))

    for k in range(steps):
        e_d = 0.0 - i_d
        e_q = iq_ref_a - i_q

        # Candidate voltage with back-EMF decoupling
        vd_cmd = kp * e_d + ki * int_d - omega_e * p.l_h * i_q
        vq_cmd = kp * e_q + ki * int_q + omega_e * (p.l_h * i_d + p.psi_f)

        mag = math.hypot(vd_cmd, vq_cmd)
        saturated = mag > v_max
        if saturated:
            scale = v_max / mag
            vd = vd_cmd * scale
            vq = vq_cmd * scale
        else:
            vd, vq = vd_cmd, vq_cmd
            int_d += e_d * dt
            int_q += e_q * dt

        di_d = (vd - p.r_ohm * i_d + omega_e * p.l_h * i_q) / p.l_h
        di_q = (vq - p.r_ohm * i_q - omega_e * (p.l_h * i_d + p.psi_f)) / p.l_h
        i_d += di_d * dt
        i_q += di_q * dt

        if abs(i_q) > abs(iq_peak):
            iq_peak = i_q
        if rise_time_ms < 0.0 and iq_ref_a > 0.0 and i_q >= 0.9 * iq_ref_a:
            rise_time_ms = (k + 1) * dt * 1000.0

    ss_err_pct = abs(iq_ref_a - i_q) / max(abs(iq_ref_a), 1e-6) * 100.0
    overshoot_pct = max(0.0, (iq_peak - iq_ref_a) / max(abs(iq_ref_a), 1e-6) * 100.0) if iq_ref_a > 0 else 0.0

    return {
        "iq_ref_a": iq_ref_a,
        "iq_final_a": round(i_q, 3),
        "ss_error_pct": round(ss_err_pct, 3),
        "overshoot_pct": round(overshoot_pct, 2),
        "rise_time_ms": round(rise_time_ms, 3),
        "kp_v_a": round(kp, 4),
        "ki_v_as": round(ki, 2),
    }


def simulate_regen_bus(
    regen_power_w: float = 250.0,
    duration_s: float = 0.08,
    use_chopper: bool = True,
    v_clamp_v: float = 52.0,
    r_chopper_ohm: float = 4.0,
    dt: float = 5e-5,
    params: PMSMParams | None = None,
) -> Dict[str, float]:
    """Simulate DC-bus voltage rise during eccentric/braking regeneration."""
    p = params or PMSMParams()
    v_bus = p.v_bus_nom_v
    v_peak = v_bus
    chopper_energy_j = 0.0
    steps = int(round(duration_s / dt))

    for _ in range(steps):
        i_regen = regen_power_w / max(v_bus, 1.0)
        i_chop = 0.0
        if use_chopper and v_bus > v_clamp_v:
            # Active PWM chopper sinks current through resistor to hold bus near clamp
            i_chop = min(i_regen + 2.0, v_bus / r_chopper_ohm)
            chopper_energy_j += (i_chop * i_chop * r_chopper_ohm) * dt
        dv = ((i_regen - i_chop) / p.c_bus_f) * dt
        v_bus = max(p.v_bus_nom_v, v_bus + dv)
        v_peak = max(v_peak, v_bus)

    return {
        "use_chopper": use_chopper,
        "v_bus_nom_v": p.v_bus_nom_v,
        "v_clamp_v": v_clamp_v,
        "v_bus_peak_v": round(v_peak, 2),
        "chopper_energy_j": round(chopper_energy_j, 2),
        "within_60v_rating": v_peak <= 60.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="FOC current loop & regen chopper simulator")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        out = {
            "foc_step_15a": simulate_foc_step(iq_ref_a=15.0),
            "regen_without_chopper": simulate_regen_bus(use_chopper=False),
            "regen_with_chopper": simulate_regen_bus(use_chopper=True),
        }
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
