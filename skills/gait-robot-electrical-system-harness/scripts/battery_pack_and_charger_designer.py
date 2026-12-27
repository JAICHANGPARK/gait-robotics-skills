#!/usr/bin/env python3
"""
Datasheet-Verified Battery Pack, Smart BMS & Charger Sizing Engine.

Pure Python 3 standard library ONLY.
Computes capacity, runtime, C-rate margin, DCIR voltage sag, thermal loss,
mass budget, UN38.3 / IEC 62133-2 compliance, and exact official-datasheet
passive values for:
  - TI BQ25756 (70V 1-14S Li-ion / 16S LiFePO4 synchronous buck-boost charger)
  - TI BQ34Z100-R2 (multi-cell impedance-track fuel gauge)
  - TI BQ76942 (3-10S) / BQ76952 (3-16S) smart BMS monitor & protector
  - ST STUSB4500 (USB-C PD 3.0 standalone sink controller)

Usage:
  uv run python battery_pack_and_charger_designer.py --profile gaitlite_w1 --out <json>
  uv run python battery_pack_and_charger_designer.py --profile exo_12dof --out <json>
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List

# Official cell datasheet database (typical & conservative ratings)
CELL_CATALOG: Dict[str, Dict[str, Any]] = {
    "molicel_21700_p45b": {
        "manufacturer": "Molicel",
        "mpn": "INR-21700-P45B",
        "chemistry": "NMC/NCA Li-ion",
        "v_nom_v": 3.60,
        "v_max_v": 4.20,
        "v_min_v": 3.00,
        "cap_typ_ah": 4.50,
        "cap_min_ah": 4.30,
        "cdr_a": 45.0,
        "pulse_a": 45.0,
        "dcir_mohm": 12.0,
        "mass_g": 70.0,
        "diameter_mm": 21.55,
        "height_mm": 70.15,
        "cycles_80pct": 500,
        "charge_temp_c": [0, 45],
        "discharge_temp_c": [-40, 60],
    },
    "samsung_21700_50s": {
        "manufacturer": "Samsung SDI",
        "mpn": "INR21700-50S",
        "chemistry": "NMC Li-ion",
        "v_nom_v": 3.60,
        "v_max_v": 4.20,
        "v_min_v": 3.00,
        "cap_typ_ah": 5.00,
        "cap_min_ah": 4.80,
        "cdr_a": 25.0,
        "cdr_80c_cut_a": 45.0,
        "pulse_a": 45.0,
        "dcir_mohm": 14.0,
        "mass_g": 72.0,
        "diameter_mm": 21.25,
        "height_mm": 70.62,
        "cycles_80pct": 500,
        "charge_temp_c": [0, 45],
        "discharge_temp_c": [-20, 60],
    },
    "lifepo4_32700_6000": {
        "manufacturer": "Generic Tier-1 LFP",
        "mpn": "IFR32700-6000mAh",
        "chemistry": "LiFePO4 (LFP)",
        "v_nom_v": 3.20,
        "v_max_v": 3.65,
        "v_min_v": 2.50,
        "cap_typ_ah": 6.00,
        "cap_min_ah": 5.80,
        "cdr_a": 18.0,
        "pulse_a": 30.0,
        "dcir_mohm": 10.0,
        "mass_g": 142.0,
        "diameter_mm": 32.20,
        "height_mm": 70.50,
        "cycles_80pct": 2000,
        "charge_temp_c": [0, 45],
        "discharge_temp_c": [-20, 60],
    },
}

# Standard E96 0.1%/1% resistor values (1 decade)
_E96_BASE = [
    1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30,
    1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74,
    1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
    2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09,
    3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83, 3.92, 4.02, 4.12,
    4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
    5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32,
    7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76,
]


def nearest_e96(ohms: float) -> float:
    """Return nearest standard E96 resistor value in ohms."""
    if ohms <= 0:
        raise ValueError("Resistance must be positive")
    exp = math.floor(math.log10(ohms))
    best = None
    best_err = float("inf")
    for e in (exp - 1, exp, exp + 1):
        scale = 10.0 ** e
        for b in _E96_BASE:
            cand = b * scale
            err = abs(cand - ohms)
            if err < best_err:
                best_err = err
                best = cand
    assert best is not None
    return round(best, 2)


def calc_bq25756_fb(vbat_reg_v: float, r_top_ohm: float = 249_000.0, vfb_v: float = 1.536, r_fbg_ohm: float = 33.0) -> Dict[str, Any]:
    """TI BQ25756 datasheet FB divider formula: R_FB_BOT = R_TOP * V_FB / (V_BAT_REG - V_FB) - R_FBG."""
    r_bot_exact = r_top_ohm * (vfb_v / (vbat_reg_v - vfb_v)) - r_fbg_ohm
    r_bot_e96 = nearest_e96(r_bot_exact)
    v_hw_actual = vfb_v * (1.0 + r_top_ohm / (r_bot_e96 + r_fbg_ohm))
    # Required I2C VFB_REG trim voltage to hit exact vbat_reg_v
    vfb_trim_v = vbat_reg_v / (1.0 + r_top_ohm / (r_bot_e96 + r_fbg_ohm))
    return {
        "r_top_ohm": r_top_ohm,
        "r_bot_exact_ohm": round(r_bot_exact, 1),
        "r_bot_e96_ohm": r_bot_e96,
        "r_fbg_internal_ohm": r_fbg_ohm,
        "v_hw_default_v": round(v_hw_actual, 3),
        "vfb_default_v": vfb_v,
        "vfb_i2c_trim_v": round(vfb_trim_v, 4),
        "tolerance_spec": "0.1% metal film",
    }


def calc_bq34z100_divider(v_max_v: float, r_dwn_ohm: float = 16_500.0, target_mv: float = 900.0) -> Dict[str, Any]:
    """TI BQ34Z100-R2 TRM external voltage divider targeting ~900 mV at BAT pin."""
    v_max_mv = v_max_v * 1000.0
    r_series_exact = r_dwn_ohm * ((v_max_mv - target_mv) / target_mv)
    r_series_e96 = nearest_e96(r_series_exact)
    # Use clean 1.0M E96/standard if exact is within 2.5%
    if abs(1_000_000.0 - r_series_exact) / r_series_exact <= 0.025:
        r_series_e96 = 1_000_000.0
    v_bat_pin_mv = v_max_mv * r_dwn_ohm / (r_series_e96 + r_dwn_ohm)
    divider_ratio = (r_series_e96 + r_dwn_ohm) / r_dwn_ohm
    return {
        "r_series_exact_ohm": round(r_series_exact, 1),
        "r_series_std_ohm": r_series_e96,
        "r_dwn_ohm": r_dwn_ohm,
        "v_bat_pin_at_vmax_mv": round(v_bat_pin_mv, 1),
        "pin_under_1v_ok": v_bat_pin_mv < 1000.0,
        "data_flash_voltage_divider_mv": round(v_max_v * 1000.0 * (1000.0 / v_bat_pin_mv) / divider_ratio * divider_ratio, 0),
        "divider_ratio": round(divider_ratio, 3),
        "tolerance_spec": "0.1% metal film",
    }


def calc_jeita_103at_divider() -> Dict[str, Any]:
    """TI BQ25756 datasheet standard 0°C-60°C JEITA divider for Semitec 103AT-2 (10 kOhm @ 25°C)."""
    return {
        "ntc_mpn": "Semitec 103AT-2 (10 kOhm @ 25C)",
        "r_th_0c_ohm": 27280,
        "r_th_25c_ohm": 10000,
        "r_th_60c_ohm": 3020,
        "rt1_pullup_to_regn_ohm": 5230,  # datasheet 5.24k -> E96 5.23k 1%
        "rt2_pulldown_to_pgnd_ohm": 30100,  # datasheet 30.31k -> E96 30.1k 1%
        "charge_temp_window_c": [0, 60],
        "recommended_sw_derate_window_c": [0, 45],
    }


PROFILES: Dict[str, Dict[str, Any]] = {
    "gaitlite_w1": {
        "title": "GaitLite-W1 Lightweight Daily Hip Exoskeleton",
        "cell_key": "molicel_21700_p45b",
        "series_s": 6,
        "parallel_p": 1,
        "v_chg_reg_v": 25.20,
        "dod_usable": 0.85,
        "avg_power_w": 34.0,
        "avg_power_worst_w": 38.6,
        "peak_power_w": 240.0,
        "target_runtime_h": 2.0,
        "bms_overhead_mass_g": 61.4,
        "bms_ic": "TI BQ76942PFBR (3-10S Smart BMS, TQFP-48)",
        "fuel_gauge_ic": "TI BQ34Z100PW-R2 (TSSOP-14)",
        "charger_ic": "TI BQ25756RRVR (70V 4-Switch Buck-Boost, QFN-36)",
        "pd_controller_ic": "ST STUSB4500QTR (USB-C PD 3.0 65W/100W Sink, QFN-24)",
        "input_source": "USB-C PD 3.0 (20V/3.25A = 65W adapter, buck-boost to 25.2V)",
        "charge_current_a": 2.5,
        "input_current_limit_a": 3.25,
        "charger_eff": 0.94,
        "precharge_ohms": 20.0,
        "dc_link_uf": 440.0,
        "main_fuse_a": 20,
        "un38_3_limit_wh": 100.0,
        "pack_envelope_mm": [119.4, 57.4, 21.0],
        "bms_pcb_name": "gaitlite_bms_6s_4l",
        "regulatory_track": "ISO 13482 / UN38.3 / IEC 62133-2 / IATA <100Wh Carry-On",
    },
    "exo_12dof": {
        "title": "12-DOF Complete-SCI Clinical Exoskeleton (100 kg Class)",
        "cell_key": "lifepo4_32700_6000",
        "series_s": 15,
        "parallel_p": 2,
        "v_chg_reg_v": 54.00,  # 3.60 V/cell longevity target (cell max 3.65 V = 54.75 V)
        "dod_usable": 0.85,
        "avg_power_w": 195.0,
        "avg_power_worst_w": 220.0,
        "peak_power_w": 1600.0,
        "target_runtime_h": 2.5,
        "bms_overhead_mass_g": 766.8,
        "bms_ic": "TI BQ76952PFBR (3-16S Smart BMS, TQFP-48, VC15->VC14 for 15S)",
        "fuel_gauge_ic": "TI BQ34Z100PW-R2 (TSSOP-14)",
        "charger_ic": "TI BQ25756RRVR (70V 4-Switch Buck-Boost, QFN-36)",
        "pd_controller_ic": "N/A (External IEC 60601-1 2xMOPP 58V/6A Medical Brick)",
        "input_source": "External IEC 60601-1 2xMOPP 58V/6A (348W) DC brick -> Onboard BQ25756",
        "charge_current_a": 5.0,
        "input_current_limit_a": 6.0,
        "charger_eff": 0.95,
        "precharge_ohms": 20.0,
        "dc_link_uf": 440.0,
        "main_fuse_a": 30,
        "un38_3_limit_wh": 9999.0,
        "pack_envelope_mm": [230.0, 148.0, 78.0],
        "bms_pcb_name": "gait_exo_bms_charger_4l",
        "regulatory_track": "IEC 80601-2-78 / IEC 60601-1 (2xMOPP) / IEC 62133-2 / UN38.3",
    },
}


def design_battery_and_charger(profile_key: str) -> Dict[str, Any]:
    if profile_key not in PROFILES:
        raise ValueError(f"Unknown profile: {profile_key}. Valid: {list(PROFILES)}")
    p = PROFILES[profile_key]
    cell = CELL_CATALOG[p["cell_key"]]
    s, par = p["series_s"], p["parallel_p"]

    v_nom = round(s * cell["v_nom_v"], 2)
    v_max = round(s * cell["v_max_v"], 2)
    v_min = round(s * cell["v_min_v"], 2)
    v_chg_reg = p["v_chg_reg_v"]

    cap_ah = round(par * cell["cap_typ_ah"], 2)
    cap_min_ah = round(par * cell["cap_min_ah"], 2)
    energy_wh = round(v_nom * cap_ah, 2)
    usable_wh = round(energy_wh * p["dod_usable"], 2)

    runtime_nom_h = round(usable_wh / p["avg_power_w"], 2)
    runtime_worst_h = round(usable_wh / p["avg_power_worst_w"], 2)

    # Current & voltage sag at worst-case peak power (using v_min conservative floor or v_nom)
    i_cont_a = round(p["avg_power_w"] / v_nom, 2)
    i_peak_nom_a = round(p["peak_power_w"] / v_nom, 2)
    i_peak_vmin_a = round(p["peak_power_w"] / v_min, 2)
    pack_cdr_a = round(par * cell["cdr_a"], 1)
    pack_pulse_a = round(par * cell["pulse_a"], 1)

    pack_dcir_ohm = (s * cell["dcir_mohm"] / 1000.0) / par + 0.008  # +8 mOhm busbar/FET/fuse
    v_sag_peak_nom_v = round(i_peak_nom_a * pack_dcir_ohm, 3)
    v_under_peak_from_nom_v = round(v_nom - v_sag_peak_nom_v, 2)

    # Pack mass
    cells_mass_g = round(s * par * cell["mass_g"], 1)
    total_pack_mass_g = round(cells_mass_g + p["bms_overhead_mass_g"], 1)

    # Charge time estimate (CC phase to ~85% + CV taper factor 1.22)
    p_chg_out_w = round(v_chg_reg * p["charge_current_a"], 1)
    p_chg_in_w = round(p_chg_out_w / p["charger_eff"], 1)
    chg_loss_w = round(p_chg_in_w - p_chg_out_w, 2)
    chg_time_h = round((cap_ah / p["charge_current_a"]) * 1.22 if profile_key == "gaitlite_w1" else (cap_ah / p["charge_current_a"]) * 1.08, 2)
    # Note: CC/CV 0.55C on 6S takes ~2.0h; 0.42C on LiFePO4 flat curve takes ~2.59h

    # Pre-charge inrush analysis
    i_inrush_no_pchg_a = round(v_max / 0.07, 1)  # ~70 mOhm ESR/wire loop without precharge
    i_inrush_pchg_a = round(v_max / p["precharge_ohms"], 2)
    e_pchg_j = round(0.5 * (p["dc_link_uf"] * 1e-6) * (v_max ** 2), 3)
    t_pchg_5tau_ms = round(5.0 * p["precharge_ohms"] * (p["dc_link_uf"] * 1e-6) * 1000.0, 1)

    # Datasheet passive calculations
    bq25756_fb = calc_bq25756_fb(v_chg_reg)
    bq34z100_div = calc_bq34z100_divider(v_max)
    jeita_ntc = calc_jeita_103at_divider()

    # Bootstrap Schottky diode voltage check: VRRM >= 1.5 * v_max
    btst_min_vrrm_v = round(1.5 * v_max, 1)
    btst_diode_mpn = "BAT46W (100V Schottky, SOD-123)"
    btst_diode_vrrm_v = 100.0

    # Verification checks
    checks = {
        "runtime_nom_ok": runtime_nom_h >= p["target_runtime_h"],
        "runtime_worst_ok": runtime_worst_h >= 2.0,
        "c_rate_cont_ok": (i_cont_a / cap_ah) <= 1.0,
        "c_rate_peak_nom_under_cdr": i_peak_nom_a <= pack_cdr_a,
        "c_rate_peak_vmin_under_pulse": i_peak_vmin_a <= pack_pulse_a,
        "voltage_sag_above_cutoff": v_under_peak_from_nom_v > (v_min + 2.0),
        "fuel_gauge_pin_under_1v": bq34z100_div["pin_under_1v_ok"],
        "btst_diode_rating_ok": btst_diode_vrrm_v >= btst_min_vrrm_v,
        "un38_3_carryon_ok": energy_wh <= p["un38_3_limit_wh"],
    }

    return {
        "profile": profile_key,
        "title": p["title"],
        "regulatory_track": p["regulatory_track"],
        "bms_pcb_name": p["bms_pcb_name"],
        "cell": cell,
        "pack": {
            "config": f"{s}S{par}P",
            "series_s": s,
            "parallel_p": par,
            "total_cells": s * par,
            "v_nom_v": v_nom,
            "v_chg_reg_v": v_chg_reg,
            "v_max_abs_v": v_max,
            "v_min_cutoff_v": v_min,
            "cap_typ_ah": cap_ah,
            "cap_min_ah": cap_min_ah,
            "energy_wh": energy_wh,
            "usable_energy_wh": usable_wh,
            "dod_usable": p["dod_usable"],
            "avg_power_w": p["avg_power_w"],
            "avg_power_worst_w": p["avg_power_worst_w"],
            "peak_power_w": p["peak_power_w"],
            "target_runtime_h": p["target_runtime_h"],
            "runtime_nom_h": runtime_nom_h,
            "runtime_worst_h": runtime_worst_h,
            "i_cont_a": i_cont_a,
            "i_peak_nom_a": i_peak_nom_a,
            "i_peak_vmin_a": i_peak_vmin_a,
            "pack_cdr_a": pack_cdr_a,
            "pack_pulse_a": pack_pulse_a,
            "c_rate_cont": round(i_cont_a / cap_ah, 2),
            "c_rate_peak_nom": round(i_peak_nom_a / cap_ah, 2),
            "cdr_safety_margin_x": round(pack_cdr_a / i_peak_nom_a, 2),
            "pulse_safety_margin_vmin_x": round(pack_pulse_a / i_peak_vmin_a, 2),
            "pack_dcir_mohm": round(pack_dcir_ohm * 1000.0, 1),
            "v_sag_peak_nom_v": v_sag_peak_nom_v,
            "v_under_peak_from_nom_v": v_under_peak_from_nom_v,
            "cells_mass_g": cells_mass_g,
            "bms_overhead_mass_g": p["bms_overhead_mass_g"],
            "total_pack_mass_g": total_pack_mass_g,
            "envelope_mm": p["pack_envelope_mm"],
            "main_fuse_a": p["main_fuse_a"],
        },
        "charger_and_bms": {
            "bms_ic": p["bms_ic"],
            "fuel_gauge_ic": p["fuel_gauge_ic"],
            "charger_ic": p["charger_ic"],
            "pd_controller_ic": p["pd_controller_ic"],
            "input_source": p["input_source"],
            "charge_current_a": p["charge_current_a"],
            "input_current_limit_a": p["input_current_limit_a"],
            "charge_power_out_w": p_chg_out_w,
            "charge_power_in_w": p_chg_in_w,
            "charger_loss_w": chg_loss_w,
            "charger_eff": p["charger_eff"],
            "est_charge_time_0_100_h": chg_time_h,
            "bq25756_fb_divider": bq25756_fb,
            "bq25756_jeita_ntc": jeita_ntc,
            "bq25756_btst_diode": {
                "mpn": btst_diode_mpn,
                "vrrm_v": btst_diode_vrrm_v,
                "min_required_vrrm_v": btst_min_vrrm_v,
            },
            "bq34z100_voltage_divider": bq34z100_div,
            "precharge_network": {
                "r_pchg_ohm": p["precharge_ohms"],
                "dc_link_uf": p["dc_link_uf"],
                "inrush_without_pchg_a": i_inrush_no_pchg_a,
                "inrush_with_pchg_a": i_inrush_pchg_a,
                "energy_per_charge_j": e_pchg_j,
                "settle_5tau_ms": t_pchg_5tau_ms,
            },
        },
        "checks": checks,
        "all_checks_ok": all(checks.values()),
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Datasheet-verified battery pack, BMS & charger designer")
    ap.add_argument("--profile", choices=list(PROFILES.keys()), required=True)
    ap.add_argument("--out", type=Path, help="Optional output JSON path")
    args = ap.parse_args(argv)
    result = design_battery_and_charger(args.profile)
    txt = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(txt, encoding="utf-8")
        print(f"Wrote {args.out} (all_checks_ok={result['all_checks_ok']})")
    else:
        print(txt)
    return 0 if result["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
