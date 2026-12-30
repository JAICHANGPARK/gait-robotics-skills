#!/usr/bin/env python3
"""
Motor Back-EMF Regenerative Braking, Reverse-Current & Switching EMI Ripple Analyzer.

Pure Python 3 standard library ONLY.
Models electromagnetic & circuit-theory phenomena during real gait-robot walking,
eccentric sit-down, and stair descent:
  1. Faraday Back-EMF (e = Ke * omega_m) & eccentric regenerative reverse current
  2. Worst-case BMS CHG-FET open (100% SoC / cold cell) DC-bus voltage surge
     V_peak = sqrt(V0^2 + 2 * E_regen / C_bus) vs active hysteresis brake chopper
  3. Active Brake Chopper sizing (R_brk, I_peak, P_peak, E_pulse, clamp window)
  4. 3-Phase MOSFET switching-node RC snubber sizing (f0, Rs, Cs, P_snub)
  5. Capacitive CM coupling (I_cm = Cm * dV/dt), inductive crosstalk (M * dI/dt),
     ground bounce (L_gnd * dI/dt), and 5 V logic-rail LC/ferrite Pi-filter attenuation
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class RobotEMProfile:
    name: str
    v_bus_nom_v: float
    v_bat_max_v: float
    v_component_abs_max_v: float
    c_bus_uf: float
    gear_ratio: float
    ke_v_per_rad_s: float        # motor line-line Back-EMF constant [V / (rad/s)]
    omega_joint_peak_rad_s: float
    tau_eccentric_nm: float
    eccentric_duration_s: float
    eta_gear: float
    eta_inv: float
    v_chop_on_v: float
    v_chop_off_v: float
    r_brk_ohm: float
    r_brk_rated_w: float
    f_sw_hz: float
    dv_dt_v_per_ns: float
    di_dt_a_per_ns: float
    l_parasitic_nh: float
    c_parasitic_pf: float
    c_couple_unshielded_pf: float
    c_couple_shielded_pf: float
    m_mutual_nh: float
    l_gnd_shared_nh: float
    l_gnd_plane_nh: float
    fb_impedance_100m_ohm: float
    fb_inductance_uh: float
    c_pi_uf: float
    c_pi_esr_ohm: float


PROFILES: Dict[str, RobotEMProfile] = {
    "gaitlite_w1_21v6": RobotEMProfile(
        name="GaitLite-W1 (6S 21.6 V, Dual DRV8316CR)",
        v_bus_nom_v=21.6,
        v_bat_max_v=25.2,
        v_component_abs_max_v=40.0,   # DRV8316CR Abs Max
        c_bus_uf=480.0,               # 2x 220uF + MLCCs
        gear_ratio=9.0,
        ke_v_per_rad_s=0.145,
        omega_joint_peak_rad_s=4.5,
        tau_eccentric_nm=18.0,
        eccentric_duration_s=0.50,
        eta_gear=0.92,
        eta_inv=0.95,
        v_chop_on_v=26.9,
        v_chop_off_v=25.9,
        r_brk_ohm=6.8,
        r_brk_rated_w=5.0,            # 2512 pulse-rated resistor (I_pk=3.96A, safe w/ SS56 + BSC030N06LS5)
        f_sw_hz=30000.0,
        dv_dt_v_per_ns=2.1,
        di_dt_a_per_ns=0.45,
        l_parasitic_nh=14.0,
        c_parasitic_pf=310.0,
        c_couple_unshielded_pf=10.0,
        c_couple_shielded_pf=0.18,
        m_mutual_nh=6.5,
        l_gnd_shared_nh=12.0,
        l_gnd_plane_nh=0.6,
        fb_impedance_100m_ohm=600.0,
        fb_inductance_uh=1.8,
        c_pi_uf=10.0,
        c_pi_esr_ohm=0.015,
    ),
    "exo12dof_48v": RobotEMProfile(
        name="12-DOF Clinical Exo (15S 48 V, DRV8353RS + PelvicHub-8L)",
        v_bus_nom_v=48.0,
        v_bat_max_v=54.75,
        v_component_abs_max_v=100.0,  # 100 V polymer bulk + 100 V MOSFET/DRV8353RS (Rev 6.7)
        c_bus_uf=2000.0,              # 2x 100uF/100V hub + 12x joint rings (2x 47uF/100V) + MLCCs
        gear_ratio=9.0,
        ke_v_per_rad_s=0.31,
        omega_joint_peak_rad_s=3.2,
        tau_eccentric_nm=75.0,        # 100 kg eccentric sit-down / stair descent (shared across knees)
        eccentric_duration_s=1.00,
        eta_gear=0.90,
        eta_inv=0.95,
        v_chop_on_v=56.4,
        v_chop_off_v=54.9,
        r_brk_ohm=4.7,
        r_brk_rated_w=100.0,          # External aluminum-housed chassis dump resistor (w/ SS510)
        f_sw_hz=25000.0,
        dv_dt_v_per_ns=3.2,
        di_dt_a_per_ns=0.85,
        l_parasitic_nh=15.0,
        c_parasitic_pf=330.0,
        c_couple_unshielded_pf=12.0,
        c_couple_shielded_pf=0.20,
        m_mutual_nh=8.0,
        l_gnd_shared_nh=14.0,
        l_gnd_plane_nh=0.55,
        fb_impedance_100m_ohm=600.0,
        fb_inductance_uh=2.2,
        c_pi_uf=10.0,
        c_pi_esr_ohm=0.015,
    ),
    "heavy_48v_titanstride": RobotEMProfile(
        name="TitanStride-H48 Rev 2.0 Heavy Gait-Assist (15S4P 32700 48 V, 150 kg load, 280 Nm 28:1 Wolfrom)",
        v_bus_nom_v=48.0,
        v_bat_max_v=54.75,
        v_component_abs_max_v=100.0,  # 100 V polymer bulk + 100 V MOSFET/DRV8353RS
        c_bus_uf=4200.0,              # 4x 100uF/100V hub + 6x joint rings (4x 100uF/100V) + MLCCs
        gear_ratio=28.0,
        ke_v_per_rad_s=0.135,
        omega_joint_peak_rad_s=2.6,
        tau_eccentric_nm=185.0,       # 185 kg total (150 kg load + 35 kg exo) heavy eccentric stair-descent
        eccentric_duration_s=1.00,
        eta_gear=0.89,
        eta_inv=0.95,
        v_chop_on_v=56.4,
        v_chop_off_v=54.9,
        r_brk_ohm=2.2,
        r_brk_rated_w=200.0,          # 2x parallel BSC070N10LS5 + 2x SS510 -> 2.2R/200W finned heatsink
        f_sw_hz=25000.0,
        dv_dt_v_per_ns=3.5,
        di_dt_a_per_ns=0.95,
        l_parasitic_nh=15.0,
        c_parasitic_pf=360.0,
        c_couple_unshielded_pf=12.0,
        c_couple_shielded_pf=0.20,
        m_mutual_nh=8.0,
        l_gnd_shared_nh=14.0,
        l_gnd_plane_nh=0.55,
        fb_impedance_100m_ohm=600.0,
        fb_inductance_uh=2.2,
        c_pi_uf=10.0,
        c_pi_esr_ohm=0.015,
    ),
}


def simulate_bus_waveform(p: RobotEMProfile, use_chopper: bool, dt_s: float = 5e-6) -> Dict[str, Any]:
    """Time-domain DC-bus voltage simulation under worst-case BMS CHG-FET open."""
    c_f = p.c_bus_uf * 1e-6
    v_bus = p.v_bat_max_v
    v_peak = v_bus
    chop_on = False
    energy_dumped_j = 0.0
    p_regen_w = p.tau_eccentric_nm * p.omega_joint_peak_rad_s * p.eta_gear * p.eta_inv
    # Use realistic half-sine eccentric braking power profile over duration
    n_steps = max(1, int(round(p.eccentric_duration_s / dt_s)))
    stride = max(1, n_steps // 120)
    t_trace: List[float] = []
    v_trace: List[float] = []

    for i in range(n_steps):
        t = i * dt_s
        p_inst = p_regen_w * math.sin(math.pi * (i + 0.5) / n_steps)
        i_regen = p_inst / max(v_bus, 1.0)
        i_chop = 0.0
        if use_chopper:
            if not chop_on and v_bus >= p.v_chop_on_v:
                chop_on = True
            elif chop_on and v_bus <= p.v_chop_off_v:
                chop_on = False
            if chop_on:
                i_chop = v_bus / p.r_brk_ohm
                energy_dumped_j += (i_chop * i_chop * p.r_brk_ohm) * dt_s
        dv = ((i_regen - i_chop) / c_f) * dt_s
        v_bus = max(0.0, v_bus + dv)
        if not use_chopper and v_bus < p.v_bat_max_v:
            v_bus = p.v_bat_max_v
        v_peak = max(v_peak, v_bus)
        if i % stride == 0 or i == n_steps - 1:
            t_trace.append(round(t, 4))
            v_trace.append(round(v_bus, 2))

    return {
        "use_chopper": use_chopper,
        "v_start_v": p.v_bat_max_v,
        "v_peak_v": round(v_peak, 2),
        "energy_dumped_j": round(energy_dumped_j, 2),
        "within_abs_max": v_peak < p.v_component_abs_max_v,
        "t_s": t_trace,
        "v_bus_v": v_trace,
    }


def _pi_filter_attenuation_db(p: RobotEMProfile, freq_hz: float) -> float:
    """Estimate attenuation |Vout/Vin| in dB for ferrite/LC Pi-filter at freq_hz."""
    w = 2.0 * math.pi * freq_hz
    # Ferrite bead behaves inductive at MHz and resistive around 100 MHz
    xl = w * (p.fb_inductance_uh * 1e-6)
    r_fb = p.fb_impedance_100m_ohm * min(1.0, (freq_hz / 100e6) ** 0.7)
    z_series = math.hypot(r_fb, xl)
    xc = 1.0 / max(w * (p.c_pi_uf * 1e-6), 1e-12)
    z_shunt = math.hypot(p.c_pi_esr_ohm, xc)
    ratio = z_shunt / max(z_series + z_shunt, 1e-12)
    return round(-20.0 * math.log10(max(ratio, 1e-6)), 2)


def analyze_profile(profile_key: str, include_traces: bool = False) -> Dict[str, Any]:
    p = PROFILES[profile_key]

    # 1. Faraday Back-EMF & Reverse Current
    omega_m = p.gear_ratio * p.omega_joint_peak_rad_s
    e_back_emf_v = p.ke_v_per_rad_s * omega_m
    p_regen_peak_w = p.tau_eccentric_nm * p.omega_joint_peak_rad_s * p.eta_gear * p.eta_inv
    # Average over half-sine eccentric event -> total regen energy
    e_regen_total_j = p_regen_peak_w * p.eccentric_duration_s * (2.0 / math.pi)
    i_regen_peak_a = p_regen_peak_w / p.v_bat_max_v

    # Closed-form unclamped capacitor bus surge (BMS CHG FET open)
    c_f = p.c_bus_uf * 1e-6
    v_unclamped_analytic_v = math.sqrt(p.v_bat_max_v ** 2 + (2.0 * e_regen_total_j) / c_f)

    # 2. Active Brake Chopper Sizing
    i_chop_pk_a = p.v_chop_on_v / p.r_brk_ohm
    p_chop_pk_w = (p.v_chop_on_v ** 2) / p.r_brk_ohm

    sim_no = simulate_bus_waveform(p, use_chopper=False)
    sim_yes = simulate_bus_waveform(p, use_chopper=True)

    # 3. 3-Phase RC Snubber Sizing (from parasitic loop L_p, C_p)
    l_p = p.l_parasitic_nh * 1e-9
    c_p = p.c_parasitic_pf * 1e-12
    f0_mhz = 1.0 / (2.0 * math.pi * math.sqrt(l_p * c_p)) / 1e6
    z0_ohm = math.sqrt(l_p / c_p)
    c_snub_nf = round(3.0 * p.c_parasitic_pf / 1000.0, 2)  # ~1.0 nF
    p_snub_w = (c_snub_nf * 1e-9) * (p.v_bus_nom_v ** 2) * p.f_sw_hz

    # 4. EMI Coupling, Ground Bounce & LC Pi-Filter Ripple Attenuation
    dv_dt_v_s = p.dv_dt_v_per_ns * 1e9
    di_dt_a_s = p.di_dt_a_per_ns * 1e9
    i_cm_unshielded_ma = (p.c_couple_unshielded_pf * 1e-12) * dv_dt_v_s * 1e3
    i_cm_shielded_ma = (p.c_couple_shielded_pf * 1e-12) * dv_dt_v_s * 1e3
    v_ind_xtalk_v = (p.m_mutual_nh * 1e-9) * di_dt_a_s
    v_gb_shared_v = (p.l_gnd_shared_nh * 1e-9) * di_dt_a_s
    v_gb_plane_v = (p.l_gnd_plane_nh * 1e-9) * di_dt_a_s

    att_fsw_db = _pi_filter_attenuation_db(p, p.f_sw_hz)
    att_1m_db = _pi_filter_attenuation_db(p, 1e6)
    att_50m_db = _pi_filter_attenuation_db(p, 50e6)

    # Logic 5 V rail ripple estimate (walking switching burst)
    ripple_5v_unfiltered_mvpp = 480.0 if p.v_bus_nom_v > 30.0 else 290.0
    ripple_5v_filtered_mvpp = ripple_5v_unfiltered_mvpp * (10.0 ** (-att_1m_db / 20.0))

    # Build result (omit traces unless requested to keep CLI JSON compact)
    no_res = {k: v for k, v in sim_no.items() if include_traces or k not in ("t_s", "v_bus_v")}
    yes_res = {k: v for k, v in sim_yes.items() if include_traces or k not in ("t_s", "v_bus_v")}

    return {
        "profile": profile_key,
        "name": p.name,
        "faraday_back_emf_and_regen": {
            "omega_motor_rad_s": round(omega_m, 2),
            "back_emf_v": round(e_back_emf_v, 2),
            "p_regen_peak_w": round(p_regen_peak_w, 1),
            "i_regen_peak_a": round(i_regen_peak_a, 2),
            "e_regen_total_j": round(e_regen_total_j, 2),
            "v_unclamped_analytic_v": round(v_unclamped_analytic_v, 2),
            "component_abs_max_v": p.v_component_abs_max_v,
            "tvs_alone_safe": False,
        },
        "active_brake_chopper": {
            "v_on_v": p.v_chop_on_v,
            "v_off_v": p.v_chop_off_v,
            "r_brk_ohm": p.r_brk_ohm,
            "r_brk_rated_w": p.r_brk_rated_w,
            "i_chop_peak_a": round(i_chop_pk_a, 2),
            "p_chop_peak_w": round(p_chop_pk_w, 1),
            "without_chopper": no_res,
            "with_chopper": yes_res,
        },
        "phase_rc_snubber": {
            "ringing_f0_mhz": round(f0_mhz, 2),
            "z0_ohm": round(z0_ohm, 2),
            "recommended_rs_ohm": 4.7,
            "recommended_cs_nf": max(1.0, c_snub_nf),
            "power_loss_per_phase_w": round(p_snub_w, 4),
            "safe_for_0603": p_snub_w < 0.10,
        },
        "emi_and_signal_ripple": {
            "i_cm_unshielded_ma": round(i_cm_unshielded_ma, 2),
            "i_cm_shielded_ma": round(i_cm_shielded_ma, 2),
            "cm_reduction_db": round(20.0 * math.log10(max(i_cm_unshielded_ma / max(i_cm_shielded_ma, 1e-6), 1.0)), 1),
            "v_inductive_crosstalk_v": round(v_ind_xtalk_v, 2),
            "v_ground_bounce_shared_v": round(v_gb_shared_v, 2),
            "v_ground_bounce_plane_v": round(v_gb_plane_v, 2),
            "pi_filter_att_fsw_db": att_fsw_db,
            "pi_filter_att_1mhz_db": att_1m_db,
            "pi_filter_att_50mhz_db": att_50m_db,
            "ripple_5v_unfiltered_mvpp": ripple_5v_unfiltered_mvpp,
            "ripple_5v_filtered_mvpp": round(ripple_5v_filtered_mvpp, 2),
        },
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Motor Back-EMF Regen & EMI Signal-Ripple Physics Analyzer")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--profile", choices=list(PROFILES.keys()))
    ap.add_argument("--include-traces", action="store_true")
    args = ap.parse_args(argv)

    if args.profile:
        out = analyze_profile(args.profile, include_traces=args.include_traces)
    else:
        out = {k: analyze_profile(k, include_traces=args.include_traces) for k in PROFILES}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
