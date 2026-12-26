#!/usr/bin/env python3
"""First-Principles Electric Motor & 3-Phase Driver Multi-Physics Analyzer.

Pure Python 3 standard library only — zero external dependencies.

Grounded in verified peer-reviewed literature & vendor app notes:
  - Seok et al. (2015, IEEE/ASME TMECH) & Wensing et al. (2017, IEEE T-RO)
  - Yu et al. (2020, IEEE/ASME TMECH): 36s42p pancake QDD (17.5 Nm, r_g=35-40 mm)
  - Zhu & Howe FSCW slot-pole winding factor & cogging LCM
  - Bertotti (1988, IEEE Trans. Magn.): 3-term core iron loss separation
  - NdFeB thermal demagnetization (N42SH / N45UH / N42EH)
  - Kolar & Round (2006, IEE Proc. EPA): DC-link capacitor RMS ripple current
  - Harnefors & Nee (1998, IEEE TIA): IMC FOC PI tuning & 1.5*Ts phase margin
  - TI / Infineon App Notes: 6-term Si vs eGaN losses, dead-time distortion, Miller dv/dt
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

MU_0 = 4.0e-7 * math.pi  # H/m
ALPHA_CU = 0.00393       # 1/degC

FSCW_TOPOLOGIES: dict[str, dict[str, Any]] = {
    "12s14p": {"slots": 12, "poles": 14, "pole_pairs": 7, "kw": 0.933, "cogging_lcm": math.lcm(12, 14)},
    "18s20p": {"slots": 18, "poles": 20, "pole_pairs": 10, "kw": 0.945, "cogging_lcm": math.lcm(18, 20)},
    "24s28p": {"slots": 24, "poles": 28, "pole_pairs": 14, "kw": 0.933, "cogging_lcm": math.lcm(24, 28)},
    "36s42p": {"slots": 36, "poles": 42, "pole_pairs": 21, "kw": 0.933, "cogging_lcm": math.lcm(36, 42)},
}

MAGNET_GRADES: dict[str, dict[str, float]] = {
    "N42SH": {"t_max_c": 150.0, "br_20c_t": 1.30, "hcj_20c_ka_m": 1592.0, "alpha_br": -0.0011, "alpha_hcj": -0.0055},
    "N45UH": {"t_max_c": 180.0, "br_20c_t": 1.34, "hcj_20c_ka_m": 1990.0, "alpha_br": -0.0011, "alpha_hcj": -0.0055},
    "N42EH": {"t_max_c": 200.0, "br_20c_t": 1.29, "hcj_20c_ka_m": 2387.0, "alpha_br": -0.0011, "alpha_hcj": -0.0055},
}

# Typical 100 V power-switch presets (reference datasheet ballparks)
SWITCH_PRESETS: dict[str, dict[str, float]] = {
    "si_mosfet": {
        "rds_on_25c_ohm": 0.0023,
        "alpha_rds": 0.0055,
        "t_r_s": 25e-9,
        "t_f_s": 22e-9,
        "q_rr_c": 45e-9,
        "e_oss_j": 1.8e-6,
        "q_g_c": 52e-9,
        "v_gate_v": 10.0,
        "v_sd_v": 0.85,
        "c_gd_f": 28e-12,
        "v_gs_th_hot_v": 2.1,
    },
    "egan_fet": {
        "rds_on_25c_ohm": 0.0018,
        "alpha_rds": 0.0045,
        "t_r_s": 5e-9,
        "t_f_s": 5e-9,
        "q_rr_c": 0.0,      # Zero reverse-recovery charge for GaN HEMT!
        "e_oss_j": 0.45e-6,
        "q_g_c": 13e-9,
        "v_gate_v": 5.0,
        "v_sd_v": 2.20,     # Higher 3rd-quadrant drop -> requires short dead-time!
        "c_gd_f": 8e-12,
        "v_gs_th_hot_v": 1.3,
    },
}


def analyze_motor_physics(
    slot_pole: str = "36s42p",
    magnet_grade: str = "N45UH",
    r_gap_mm: float = 38.0,
    stack_len_mm: float = 20.0,
    torque_nm: float = 6.0,
    r_ph_20c_ohm: float = 0.22,
    kt_nm_a: float = 0.28,
    t_cu_c: float = 95.0,
    t_mag_c: float = 110.0,
    steel_mass_kg: float = 0.38,
    speed_rpm: float = 400.0,
    b_peak_t: float = 1.15,
    h_demag_ka_m: float = 420.0,
    v_dc_v: float = 48.0,
    l_ph_h: float = 85e-6,
) -> dict[str, Any]:
    if slot_pole not in FSCW_TOPOLOGIES:
        raise ValueError(f"Unknown FSCW slot_pole: {slot_pole}")
    if magnet_grade not in MAGNET_GRADES:
        raise ValueError(f"Unknown magnet_grade: {magnet_grade}")

    topo = FSCW_TOPOLOGIES[slot_pole]
    mag = MAGNET_GRADES[magnet_grade]

    # 1. Maxwell shear stress
    rg_m = r_gap_mm * 1e-3
    l_m = stack_len_mm * 1e-3
    sigma_tan_kpa = (torque_nm / max(2.0 * math.pi * (rg_m ** 2) * l_m, 1e-9)) * 1e-3

    # 2. Hot motor constant Km & copper loss
    r_ph_hot = r_ph_20c_ohm * (1.0 + ALPHA_CU * (t_cu_c - 20.0))
    km_hot = kt_nm_a / math.sqrt(r_ph_hot)
    p_cu_w = (torque_nm / max(km_hot, 1e-9)) ** 2

    # 3. Bertotti 3-term core loss (typical M270-35A / NO20 coefficients, W/kg)
    f_e_hz = topo["pole_pairs"] * (speed_rpm / 60.0)
    k_h, k_c, k_e = 0.014, 2.8e-5, 4.5e-4
    p_h_w = steel_mass_kg * k_h * f_e_hz * (b_peak_t ** 1.8)
    p_c_w = steel_mass_kg * k_c * (f_e_hz ** 2) * (b_peak_t ** 2)
    p_e_w = steel_mass_kg * k_e * (f_e_hz ** 1.5) * (b_peak_t ** 1.5)
    p_fe_w = p_h_w + p_c_w + p_e_w

    # 4. NdFeB thermal demagnetization check
    br_hot = mag["br_20c_t"] * max(1.0 + mag["alpha_br"] * (t_mag_c - 20.0), 0.1)
    hcj_hot = mag["hcj_20c_ka_m"] * max(1.0 + mag["alpha_hcj"] * (t_mag_c - 20.0), 0.05)
    demag_ok = (t_mag_c <= mag["t_max_c"]) and (h_demag_ka_m <= 0.75 * hcj_hot)

    # 5. DQ-axis SVPWM voltage ellipse check (id = 0 MTPA approximation for SPM)
    i_q_a = torque_nm / max(kt_nm_a, 1e-9)
    omega_e = 2.0 * math.pi * f_e_hz
    lambda_m = kt_nm_a / (1.5 * topo["pole_pairs"])
    v_d = -omega_e * l_ph_h * i_q_a
    v_q = r_ph_hot * i_q_a + omega_e * lambda_m
    v_dq_mag = math.hypot(v_d, v_q)
    v_svpwm_max = v_dc_v / math.sqrt(3.0)
    voltage_ok = v_dq_mag <= v_svpwm_max

    return {
        "slot_pole": slot_pole,
        "pole_pairs": topo["pole_pairs"],
        "winding_factor_kw": topo["kw"],
        "cogging_lcm": topo["cogging_lcm"],
        "magnet_grade": magnet_grade,
        "sigma_tan_kpa": round(sigma_tan_kpa, 2),
        "r_ph_hot_ohm": round(r_ph_hot, 4),
        "km_hot_nm_sqrtw": round(km_hot, 3),
        "p_cu_w": round(p_cu_w, 2),
        "f_elec_hz": round(f_e_hz, 2),
        "bertotti_p_h_w": round(p_h_w, 3),
        "bertotti_p_c_w": round(p_c_w, 3),
        "bertotti_p_e_w": round(p_e_w, 3),
        "bertotti_p_fe_total_w": round(p_fe_w, 3),
        "br_hot_t": round(br_hot, 3),
        "hcj_hot_ka_m": round(hcj_hot, 1),
        "t_mag_max_c": mag["t_max_c"],
        "demag_ok": demag_ok,
        "v_dq_mag_v": round(v_dq_mag, 2),
        "v_svpwm_max_v": round(v_svpwm_max, 2),
        "voltage_ellipse_ok": voltage_ok,
    }


def analyze_driver_physics(
    device: str = "si_mosfet",
    v_dc_v: float = 48.0,
    i_ph_rms_a: float = 18.0,
    f_sw_hz: float = 40_000.0,
    deadtime_ns: float = 200.0,
    m_idx: float = 0.60,
    cos_phi: float = 0.95,
    r_ph_ohm: float = 0.22,
    l_ph_h: float = 85e-6,
    f_bw_hz: float = 1500.0,
    t_j_c: float = 85.0,
    r_g_off_ohm: float = 3.3,
    dv_dt_v_ns: float = 20.0,
) -> dict[str, Any]:
    if device not in SWITCH_PRESETS:
        raise ValueError(f"Unknown switch device: {device}")
    sw = SWITCH_PRESETS[device]

    # 1. Kolar & Round (2006) DC-link capacitor RMS current
    term = 2.0 * m_idx * ((math.sqrt(3.0) / (4.0 * math.pi)) + (cos_phi ** 2) * (math.sqrt(3.0) / math.pi - (9.0 / 16.0) * m_idx))
    i_cap_rms_a = i_ph_rms_a * math.sqrt(max(term, 0.0))

    # 2. Harnefors & Nee (1998) IMC FOC PI tuning + 1.5*Ts delay phase margin
    omega_bw = 2.0 * math.pi * f_bw_hz
    t_s = 1.0 / f_sw_hz
    kp_v_a = omega_bw * l_ph_h
    ki_v_as = omega_bw * r_ph_ohm
    pm_deg = 90.0 - math.degrees(omega_bw * 1.5 * t_s)
    foc_pm_ok = pm_deg >= 45.0

    # 3. 6-component 3-phase inverter losses (6 switches total)
    rds_hot = sw["rds_on_25c_ohm"] * (1.0 + sw["alpha_rds"] * (t_j_c - 25.0))
    i_pk = i_ph_rms_a * math.sqrt(2.0)
    i_avg_half = i_pk / math.pi
    t_dt_s = deadtime_ns * 1e-9

    p_cond = 3.0 * (i_ph_rms_a ** 2) * rds_hot  # 3 phase legs conducting continuously
    p_sw = 6.0 * 0.5 * v_dc_v * i_avg_half * (sw["t_r_s"] + sw["t_f_s"]) * f_sw_hz
    p_qrr = 6.0 * v_dc_v * sw["q_rr_c"] * f_sw_hz
    p_eoss = 6.0 * sw["e_oss_j"] * f_sw_hz
    p_gate = 6.0 * sw["q_g_c"] * sw["v_gate_v"] * f_sw_hz
    p_dt = 3.0 * (2.0 * sw["v_sd_v"] * i_avg_half * t_dt_s * f_sw_hz)
    p_total = p_cond + p_sw + p_qrr + p_eoss + p_gate + p_dt

    p_out_est = max(1.5 * (0.5 * m_idx * v_dc_v) * i_pk * cos_phi, 1.0)
    eff_pct = (p_out_est / (p_out_est + p_total)) * 100.0

    # 4. Dead-time voltage distortion (V)
    dv_dt_err_v = (t_dt_s / t_s) * v_dc_v

    # 5. Miller Cgd * dv/dt false turn-on spike
    v_miller_spike_v = r_g_off_ohm * sw["c_gd_f"] * (dv_dt_v_ns * 1e9)
    miller_ok = v_miller_spike_v < sw["v_gs_th_hot_v"]

    return {
        "device": device,
        "f_sw_hz": f_sw_hz,
        "deadtime_ns": deadtime_ns,
        "kolar_i_cap_rms_a": round(i_cap_rms_a, 2),
        "kolar_ratio_to_iph": round(i_cap_rms_a / max(i_ph_rms_a, 1e-6), 3),
        "imc_kp_v_a": round(kp_v_a, 4),
        "imc_ki_v_as": round(ki_v_as, 2),
        "foc_phase_margin_deg": round(pm_deg, 1),
        "foc_pm_ok": foc_pm_ok,
        "losses_w": {
            "p_cond": round(p_cond, 3),
            "p_sw": round(p_sw, 3),
            "p_qrr": round(p_qrr, 3),
            "p_eoss": round(p_eoss, 3),
            "p_gate": round(p_gate, 3),
            "p_deadtime": round(p_dt, 3),
            "p_total": round(p_total, 3),
        },
        "est_efficiency_pct": round(eff_pct, 2),
        "deadtime_voltage_distortion_v": round(dv_dt_err_v, 3),
        "miller_spike_v": round(v_miller_spike_v, 3),
        "v_gs_th_hot_v": sw["v_gs_th_hot_v"],
        "miller_immune_ok": miller_ok,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="First-principles motor & 3-phase motor-driver physics analyzer")
    ap.add_argument("--demo", action="store_true", help="Run motor + Si vs eGaN driver physics demo")
    ap.add_argument("--compare-si-vs-gan", action="store_true", help="Compare Si MOSFET (200 ns) vs eGaN (30 ns)")
    ap.add_argument("--slot-pole", choices=sorted(FSCW_TOPOLOGIES.keys()), default="36s42p")
    ap.add_argument("--magnet", choices=sorted(MAGNET_GRADES.keys()), default="N45UH")
    ap.add_argument("--t-mag-c", type=float, default=110.0)
    ap.add_argument("--device", choices=sorted(SWITCH_PRESETS.keys()), default="si_mosfet")
    ap.add_argument("--deadtime-ns", type=float, default=200.0)
    ap.add_argument("--out-json", type=str, default=None)
    args = ap.parse_args()

    mot = analyze_motor_physics(slot_pole=args.slot_pole, magnet_grade=args.magnet, t_mag_c=args.t_mag_c)
    if args.demo or args.compare_si_vs_gan:
        drv_si = analyze_driver_physics(device="si_mosfet", deadtime_ns=200.0, dv_dt_v_ns=20.0)
        drv_gan = analyze_driver_physics(device="egan_fet", deadtime_ns=30.0, dv_dt_v_ns=35.0)
        res = {"motor": mot, "driver_si_200ns": drv_si, "driver_egan_30ns": drv_gan}
    else:
        drv = analyze_driver_physics(device=args.device, deadtime_ns=args.deadtime_ns)
        res = {"motor": mot, "driver": drv}

    txt = json.dumps(res, indent=2)
    print(txt)
    if args.out_json:
        Path(args.out_json).write_text(txt + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
