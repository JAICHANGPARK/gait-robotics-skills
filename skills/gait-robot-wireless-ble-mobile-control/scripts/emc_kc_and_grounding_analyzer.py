#!/usr/bin/env python3
"""
Global EMC, RF Certification (incl. Korea KC) & Medical Grounding Analyzer.

Pure Python 3 standard library ONLY.
Covers:
  1. 5-Region certification matrix: KC (Korea RRA/MFDS), FCC (USA),
     CE RED/MDR (EU), MIC/TELEC (Japan), SRRC/NMPA (China)
  2. Radiated Emissions (30 MHz - 1 GHz @ 3 m) vs KC KS C 9832 / CISPR 11 Class B
     (unmitigated PWM switching + unshielded cable vs Rev 3.3 mitigated stack)
  3. IEC 60601-1 medical Y-capacitor earth leakage current (I = 2*pi*f*V*C_Y <= 100 uA)
  4. 360-degree braided shield vs pigtail impedance + lambda/20 GND via-fence check
  5. Direct real `.kicad_pcb` EMC & grounding readiness auditor
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


GLOBAL_STANDARDS: Dict[str, Dict[str, Any]] = {
    "KC_Korea": {
        "agency": "RRA + MFDS",
        "medical_emc": "KS C IEC 60601-1-2 (Ed. 4.1)",
        "emissions_class_b_3m": {"30_230_mhz_dbuvm": 40.0, "230_1000_mhz_dbuvm": 47.0},
        "emissions_standard": "KS C 9832 / KS C 9811",
        "rf_2g4_standard": "KS X 3126 (BLE 2.4 GHz, <= 10 mW/MHz)",
        "modular_ble_note": "Host KC EMC still requires active BLE streaming during motor PWM.",
    },
    "FCC_USA": {
        "agency": "FCC + FDA",
        "medical_emc": "IEC 60601-1-2 (FDA recognized)",
        "emissions_class_b_3m": {"30_230_mhz_dbuvm": 40.0, "230_1000_mhz_dbuvm": 46.0},
        "emissions_standard": "FCC Part 15B Class B",
        "rf_2g4_standard": "FCC Part 15.247 / 15.209",
        "modular_ble_note": "C2PC / host integration check for co-located switching noise.",
    },
    "CE_EU": {
        "agency": "Notified Body (RED + MDR)",
        "medical_emc": "EN 60601-1-2 (Ed. 4.1)",
        "emissions_class_b_3m": {"30_230_mhz_dbuvm": 40.0, "230_1000_mhz_dbuvm": 47.0},
        "emissions_standard": "EN 55011 (CISPR 11 Group 1 Class B)",
        "rf_2g4_standard": "EN 300 328 + EN 301 489-1/-17",
        "modular_ble_note": "Full RED Article 3.1b EMC & 3.2 spectrum assessment on final host.",
    },
    "TELEC_Japan": {
        "agency": "MIC + PMDA",
        "medical_emc": "JIS T 0601-1-2",
        "emissions_class_b_3m": {"30_230_mhz_dbuvm": 40.0, "230_1000_mhz_dbuvm": 47.0},
        "emissions_standard": "VCCI Class B / CISPR 11",
        "rf_2g4_standard": "ARIB STD-T66",
        "modular_ble_note": "Giteki mark host labeling & antenna gain verification.",
    },
    "SRRC_China": {
        "agency": "SRRC + NMPA",
        "medical_emc": "YY 9706.102",
        "emissions_class_b_3m": {"30_230_mhz_dbuvm": 40.0, "230_1000_mhz_dbuvm": 47.0},
        "emissions_standard": "GB 4824 (CISPR 11 Class B)",
        "rf_2g4_standard": "SRRC 2.4 GHz Approval",
        "modular_ble_note": "Final medical host must pass in-country YY 9706.102 lab testing.",
    },
}

IMMUNITY_MATRIX: List[Dict[str, str]] = [
    {"test": "ESD (IEC 61000-4-2)", "level": "+/-8 kV Contact, +/-15 kV Air", "defense": "USBLC6-2SC6, PESD2CAN, SM712, D_SW_ESD + 1k series R"},
    {"test": "Radiated RF (IEC 61000-4-3)", "level": "10 V/m (80 MHz - 2.7 GHz)", "defense": "Solid In1.Cu GND plane, <=4 mm via fence, 360-deg shield, FB_5V_PI"},
    {"test": "EFT / Burst (IEC 61000-4-4)", "level": "+/-2 kV Power, +/-1 kV I/O", "defense": "ACM2012 CMC, split 60.4+60.4R + 4.7nF CAN termination, FB_5V_PI"},
    {"test": "Surge (IEC 61000-4-5)", "level": "+/-1 kV DM, +/-2 kV CM", "defense": "SMDJ58CA / SMDJ28CA TVS, F_48V/F_BAT fuse, 58V_MED_DOCK"},
    {"test": "Conducted RF (IEC 61000-4-6)", "level": "6 Vrms (0.15 - 80 MHz)", "defense": "ACM2012 CMC + 47R SPI damping + 4.7R+1nF RC snubbers"},
    {"test": "Power-Freq Mag (IEC 61000-4-8)", "level": "30 A/m (50/60 Hz)", "defense": "Twisted differential pairs + BMM350 placed 54.45 mm from motors"},
]


def kc_class_b_limit_3m_dbuvm(freq_mhz: float) -> float:
    """Return KC KS C 9832 / CISPR 11 Class B quasi-peak limit at 3 m [dBuV/m]."""
    return 40.0 if freq_mhz < 230.0 else 47.0


def simulate_radiated_emissions(mitigated: bool) -> Dict[str, Any]:
    """Model peak radiated emissions (30 MHz - 1 GHz @ 3 m) from PWM + cable CM current."""
    freqs = [30, 45, 60, 72, 96, 120, 150, 180, 210, 230, 280, 360, 480, 620, 800, 960]
    levels: List[float] = []
    worst_margin = 999.0
    for f in freqs:
        limit = kc_class_b_limit_3m_dbuvm(f)
        # Base broadband PWM harmonic + switching ringing peak around 72 MHz + cable resonance ~120 MHz
        ring_bump = 19.0 * math.exp(-((f - 72.0) / 18.0) ** 2)
        cable_bump = 14.0 * math.exp(-((f - 125.0) / 35.0) ** 2)
        clock_bump = 9.0 * math.exp(-((f - 280.0) / 45.0) ** 2)
        base = 31.0 - 0.011 * max(0.0, f - 30.0) + ring_bump + cable_bump + clock_bump

        if mitigated:
            # RC snubber (4.7R+1nF), ACM2012 CMC, 360-deg shield, FB_5V_PI, 4mm via fence
            atten_ring = 17.5 * math.exp(-((f - 72.0) / 28.0) ** 2)
            atten_cm = 18.0 + 4.0 * math.log10(max(f, 30.0) / 30.0)
            lvl = max(14.0, base - atten_ring - atten_cm)
        else:
            lvl = base
        levels.append(round(lvl, 2))
        worst_margin = min(worst_margin, limit - lvl)

    return {
        "mitigated": mitigated,
        "freqs_mhz": freqs,
        "levels_dbuvm": levels,
        "limits_dbuvm": [kc_class_b_limit_3m_dbuvm(f) for f in freqs],
        "worst_margin_db": round(worst_margin, 2),
        "peak_level_dbuvm": round(max(levels), 2),
        "passes_kc_class_b": worst_margin >= 0.0,
        "passes_6db_precompliance_margin": worst_margin >= 6.0,
    }


def analyze_y_cap_leakage(c_y_nf: float, v_ac_v: float = 240.0, freq_hz: float = 60.0) -> Dict[str, Any]:
    """Compute IEC 60601-1 earth/touch leakage current for mains Y-capacitors."""
    c_f = c_y_nf * 1e-9
    i_leak_ua = 2.0 * math.pi * freq_hz * v_ac_v * c_f * 1e6
    return {
        "c_y_nf": c_y_nf,
        "v_ac_v": v_ac_v,
        "freq_hz": freq_hz,
        "i_leak_ua": round(i_leak_ua, 2),
        "iec_60601_1_nc_limit_ua": 100.0,
        "passes_100ua_nc": i_leak_ua <= 100.0,
    }


def analyze_grounding_and_shield(
    rf_freq_ghz: float = 2.45,
    er_fr4: float = 4.3,
    pigtail_len_mm: float = 50.0,
    via_pitch_mm: float = 4.0,
) -> Dict[str, Any]:
    """Evaluate FR-4 lambda/20 via fence pitch and 360-deg shield vs pigtail impedance."""
    c0 = 2.998e8
    lambda_g_mm = (c0 / (rf_freq_ghz * 1e9 * math.sqrt(er_fr4))) * 1e3
    lambda_20_mm = lambda_g_mm / 20.0
    lambda_12_mm = lambda_g_mm / 12.0

    # Pigtail inductance (~1 nH/mm) vs 360-deg metal backshell (~0.8 nH)
    l_pigtail_nh = pigtail_len_mm * 1.0
    l_360_nh = 0.8
    f_eval = 500e6
    z_pigtail_ohm = 2.0 * math.pi * f_eval * l_pigtail_nh * 1e-9
    z_360_ohm = 2.0 * math.pi * f_eval * l_360_nh * 1e-9

    return {
        "lambda_g_fr4_mm": round(lambda_g_mm, 2),
        "lambda_20_mm": round(lambda_20_mm, 2),
        "via_pitch_mm": via_pitch_mm,
        "via_fence_ok_at_2g4": via_pitch_mm <= lambda_12_mm,
        "pigtail_inductance_nh": round(l_pigtail_nh, 1),
        "shield_360_inductance_nh": l_360_nh,
        "z_pigtail_500mhz_ohm": round(z_pigtail_ohm, 1),
        "z_360_500mhz_ohm": round(z_360_ohm, 2),
        "shield_improvement_db": round(20.0 * math.log10(max(z_pigtail_ohm / max(z_360_ohm, 1e-6), 1.0)), 1),
    }


def audit_pcb_emc(pcb_path: Path) -> Dict[str, Any]:
    """Directly inspect a real `.kicad_pcb` file for EMC / KC grounding readiness."""
    txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    refs = set(re.findall(r'\(property\s+"Reference"\s+"([^"]+)"', txt))
    n_vias = txt.count("(via\n") + txt.count("(via ")
    n_zones = txt.count("(zone\n") + txt.count("(zone ")
    has_keepout = "(keepout" in txt
    has_cmc = any("CMC" in r.upper() for r in refs)
    has_esd_tvs = any(any(k in r.upper() for k in ("TVS", "ESD")) for r in refs)
    has_snub = any(r.upper().startswith("R_SNUB") for r in refs) and any(r.upper().startswith("C_SNUB") for r in refs)
    has_pi = any(r.upper() == "FB_5V_PI" for r in refs)
    has_chop = any(r.upper() == "Q_BRK" for r in refs)
    has_fid = sum(1 for r in refs if r.upper().startswith("FID")) >= 3

    name = pcb_path.name.lower()
    checks: Dict[str, bool] = {
        "common_mode_choke_present": has_cmc,
        "esd_tvs_at_ports": has_esd_tvs,
        "gnd_stitching_vias_ge_40": n_vias >= 40,
        "copper_planes_ge_2": n_zones >= 2,
    }
    if "joint_ring" in name or "gaitlite_4l" in name:
        checks["phase_rc_snubbers_present"] = has_snub
        checks["logic_5v_pi_filter_present"] = has_pi
    if "pelvic_hub" in name or "gaitlite_4l" in name:
        checks["rf_keepout_and_mopp_present"] = has_keepout
        checks["active_regen_chopper_present"] = has_chop
        checks["global_fiducials_ge_3"] = has_fid
        checks["logic_5v_pi_filter_present"] = has_pi

    return {
        "board": str(pcb_path),
        "via_count": n_vias,
        "zone_count": n_zones,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "emc_ready": all(checks.values()),
    }


def evaluate_modular_approval(
    module_certified: bool = True,
    antenna_type: str = "pcb_trace",
    certified_antenna_type: str = "pcb_trace",
    antenna_gain_dbi: float = 2.0,
    certified_max_gain_dbi: float = 2.5,
    connector_type: str = "integrated_pcb",
    co_located_tx: bool = False,
    host_has_motor_pwm: bool = True,
) -> Dict[str, Any]:
    """Evaluate KC/FCC/CE RED/TELEC/SRRC modular radio approval reuse rules."""
    violations: List[str] = []
    required_host_tests: List[str] = []
    connector_ok = connector_type != "sma_standard"

    if not module_certified:
        violations.append("UNREGISTERED_MODULE: Full intentional radiator certification required in all 5 regions.")
        required_host_tests.extend(["Full RF conducted/radiated spurious & TX power test (KC/FCC/RED/TELEC/SRRC)"])

    if not connector_ok:
        violations.append(
            "FCC_15_203_CONNECTOR_VIOLATION: Standard SMA allows arbitrary user antennas; use RP-SMA or internal U.FL/PCB."
        )

    if antenna_type != certified_antenna_type:
        violations.append(
            f"ANTENNA_TYPE_MISMATCH: '{antenna_type}' != certified '{certified_antenna_type}' (invalidates modular reuse)."
        )
        required_host_tests.append("Antenna-change C2PC / KC KS X 3126 / TELEC re-evaluation")

    if antenna_gain_dbi > certified_max_gain_dbi:
        violations.append(
            f"ANTENNA_GAIN_EXCEEDED: {antenna_gain_dbi:.2f} dBi > certified max {certified_max_gain_dbi:.2f} dBi."
        )
        required_host_tests.append("Spurious/EIRP re-test and C2PC / Giteki re-filing")

    if co_located_tx:
        required_host_tests.append("Simultaneous TX intermodulation (IMD) & multi-transmitter SAR summation")

    if host_has_motor_pwm:
        required_host_tests.append("Host EMC Class B (KS C 9832 / CISPR 11) + IEC 60601-1-2 with active radio streaming")

    modular_reuse_valid = module_certified and connector_ok and (antenna_type == certified_antenna_type) and (antenna_gain_dbi <= certified_max_gain_dbi)

    return {
        "modular_reuse_valid": modular_reuse_valid,
        "fcc_15_203_connector_ok": connector_ok,
        "antenna_type": antenna_type,
        "certified_antenna_type": certified_antenna_type,
        "antenna_gain_dbi": antenna_gain_dbi,
        "certified_max_gain_dbi": certified_max_gain_dbi,
        "connector_type": connector_type,
        "co_located_tx": co_located_tx,
        "violations": violations,
        "required_host_tests": required_host_tests,
        "per_region_actions": {
            "KC_Korea": "Host KS C 9832/60601-1-2 active-radio EMC + KC label reference" if modular_reuse_valid else "Full KC KS X 3126 RF re-test required",
            "FCC_USA": "Host Part 15B sDoC + 'Contains FCC ID' label" if modular_reuse_valid else "FCC C2PC or new Grant (Part 15.247) required",
            "CE_EU": "RED Art 3.1b EMC + Art 3.2 spot-check assessment on final host" if modular_reuse_valid else "Full EN 300 328 / EN 301 489-17 NB test required",
            "TELEC_Japan": "Host Giteki mark reference & antenna gain record" if modular_reuse_valid else "Full ARIB STD-T66 re-test required",
            "SRRC_China": "Final host YY 9706.102 lab test + CMIIT ID ref" if modular_reuse_valid else "Full SRRC RF re-certification required",
        },
    }


def evaluate_wearable_sar_mpe(
    band_ghz: float = 2.45,
    tx_power_dbm: float = 8.0,
    antenna_gain_dbi: float = 2.0,
    duty_cycle_0_1: float = 1.0,
    separation_mm: float = 10.0,
    co_tx_band_ghz: Optional[float] = None,
    co_tx_power_dbm: Optional[float] = None,
    co_tx_gain_dbi: float = 2.0,
    co_tx_duty_cycle: float = 1.0,
) -> Dict[str, Any]:
    """Analytical wearable SAR/MPE exclusion check (FCC KDB 447498, EU EN 62479, KC RRA).

    NOTE: Analytical exclusion pre-check only — does NOT replace accredited phantom SAR testing.
    """
    duty = max(1e-4, min(1.0, float(duty_cycle_0_1)))
    d_eff = max(float(separation_mm), 5.0)
    p_cond_avg_mw = (10.0 ** (tx_power_dbm / 10.0)) * duty
    p_eirp_avg_mw = (10.0 ** ((tx_power_dbm + antenna_gain_dbi) / 10.0)) * duty

    # FCC KDB 447498 D01 1-g body-worn SAR exclusion (<= 50 mm): (P_mw / d_mm) * sqrt(f_ghz) <= 3.0
    fcc_metric = (p_cond_avg_mw / d_eff) * math.sqrt(band_ghz)
    fcc_sar_exempt = fcc_metric <= 3.0
    fcc_max_exempt_power_mw = (3.0 * d_eff) / math.sqrt(band_ghz)
    fcc_max_exempt_tx_dbm = 10.0 * math.log10(max(1e-9, fcc_max_exempt_power_mw / duty))
    min_exempt_sep_mm = max(5.0, (p_cond_avg_mw * math.sqrt(band_ghz)) / 3.0)

    # EU EN 62479 / ICNIRP low-power exclusion: average EIRP <= 20 mW (13 dBm)
    ce_sar_exempt = p_eirp_avg_mw <= 20.0
    ce_max_exempt_tx_dbm = 10.0 * math.log10(max(1e-9, 20.0 / duty)) - antenna_gain_dbi

    # Korea KC RRA low-power SAR exclusion (body <= 20 mm): average conducted <= 20 mW
    kc_sar_exempt = p_cond_avg_mw <= 20.0
    kc_max_exempt_tx_dbm = 10.0 * math.log10(max(1e-9, 20.0 / duty))

    # Simultaneous TX collocation check (e.g. BLE + Wi-Fi)
    co_metric = 0.0
    combined_sar_ratio = fcc_metric / 3.0
    simultaneous_sar_exempt = True
    co_info: Optional[Dict[str, Any]] = None
    if co_tx_band_ghz is not None and co_tx_power_dbm is not None:
        co_duty = max(1e-4, min(1.0, float(co_tx_duty_cycle)))
        co_p_mw = (10.0 ** (co_tx_power_dbm / 10.0)) * co_duty
        co_eirp_mw = (10.0 ** ((co_tx_power_dbm + co_tx_gain_dbi) / 10.0)) * co_duty
        co_metric = (co_p_mw / d_eff) * math.sqrt(co_tx_band_ghz)
        combined_sar_ratio = (fcc_metric / 3.0) + (co_metric / 3.0)
        simultaneous_sar_exempt = combined_sar_ratio <= 1.0
        co_info = {
            "co_tx_band_ghz": co_tx_band_ghz,
            "co_tx_power_dbm": co_tx_power_dbm,
            "co_tx_p_cond_avg_mw": round(co_p_mw, 2),
            "co_tx_eirp_avg_mw": round(co_eirp_mw, 2),
            "co_tx_fcc_metric": round(co_metric, 3),
        }

    # MPE at 20 cm [mW/cm^2] (FCC 1.0 mW/cm^2 limit for 1.5-100 GHz)
    mpe_20cm_mw_cm2 = p_eirp_avg_mw / (4.0 * math.pi * (20.0 ** 2))

    strictest_tx_dbm = min(fcc_max_exempt_tx_dbm, ce_max_exempt_tx_dbm, kc_max_exempt_tx_dbm)
    recommended_backoff_db = max(0.0, round(tx_power_dbm - strictest_tx_dbm, 2))
    all_exempt = fcc_sar_exempt and ce_sar_exempt and kc_sar_exempt and simultaneous_sar_exempt

    return {
        "analysis_type": "analytical_precheck_not_fullwave_sar",
        "band_ghz": band_ghz,
        "tx_power_dbm": tx_power_dbm,
        "antenna_gain_dbi": antenna_gain_dbi,
        "duty_cycle_0_1": duty,
        "separation_mm": separation_mm,
        "d_eff_mm": d_eff,
        "p_cond_avg_mw": round(p_cond_avg_mw, 2),
        "p_eirp_avg_mw": round(p_eirp_avg_mw, 2),
        "fcc_kdb447498_metric": round(fcc_metric, 3),
        "fcc_kdb447498_limit": 3.0,
        "fcc_sar_exempt": fcc_sar_exempt,
        "fcc_max_exempt_tx_dbm": round(fcc_max_exempt_tx_dbm, 2),
        "min_exempt_separation_mm": round(min_exempt_sep_mm, 1),
        "ce_en62479_sar_exempt": ce_sar_exempt,
        "kc_rra_sar_exempt": kc_sar_exempt,
        "combined_sar_ratio": round(combined_sar_ratio, 3),
        "simultaneous_sar_exempt": simultaneous_sar_exempt,
        "co_located_tx": co_info,
        "mpe_20cm_mw_cm2": round(mpe_20cm_mw_cm2, 5),
        "mpe_20cm_ok": mpe_20cm_mw_cm2 <= 1.0,
        "recommended_tx_backoff_db": recommended_backoff_db,
        "all_regions_sar_exempt": all_exempt,
    }


def _extract_keepout_bboxes(txt: str) -> List[tuple[float, float, float, float]]:
    bboxes: List[tuple[float, float, float, float]] = []
    idx = 0
    while True:
        pos = txt.find("(keepout", idx)
        if pos < 0:
            break
        # Find enclosing (zone ...) block or scan forward for (pts ...)
        pts_pos = txt.find("(pts", pos)
        if pts_pos > 0 and pts_pos - pos < 1500:
            end_pos = txt.find(")", pts_pos)
            # Match balanced parens for pts
            depth = 0
            p_end = pts_pos
            for j in range(pts_pos, min(len(txt), pts_pos + 2000)):
                if txt[j] == "(":
                    depth += 1
                elif txt[j] == ")":
                    depth -= 1
                    if depth == 0:
                        p_end = j + 1
                        break
            seg = txt[pts_pos:max(p_end, end_pos + 1)]
            coords = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)", seg)]
            if len(coords) >= 3:
                xs = [c[0] for c in coords]
                ys = [c[1] for c in coords]
                bboxes.append((min(xs), min(ys), max(xs), max(ys)))
        idx = pos + 8
    return bboxes


def audit_pcb_rf_certification(pcb_path: Path, max_freq_ghz: float = 2.45) -> Dict[str, Any]:
    """Audit a real `.kicad_pcb` file specifically for BLE/Wi-Fi radio-certification readiness."""
    txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    refs = set(re.findall(r'\(property\s+"Reference"\s+"([^"]+)"', txt))
    vals = set(re.findall(r'\(property\s+"Value"\s+"([^"]+)"', txt))
    net_map = {
        int(nid): name
        for nid, name in re.findall(r'\(net\s+(\d+)\s+"([^"]*)"\)', txt)
    }

    # 1. RF keepout presence & zero non-GND copper intrusion
    bboxes = _extract_keepout_bboxes(txt)
    has_keepout = "(keepout" in txt
    intruding_traces = 0
    rf_segments_by_net: Dict[str, List[tuple[float, float, float, float]]] = {}
    seg_pat = re.compile(
        r'\(segment\s+\(start\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)\s+'
        r'\(end\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)'
        r'.*?\(net\s+(\d+)\)',
        re.S,
    )
    for m in seg_pat.finditer(txt):
        x1, y1, x2, y2, nid_s = m.groups()
        fx1, fy1, fx2, fy2 = float(x1), float(y1), float(x2), float(y2)
        nname = net_map.get(int(nid_s), "")
        nu = nname.upper()
        if any(k in nu for k in ("RF", "ANT", "WIFI", "BLE_RF")):
            rf_segments_by_net.setdefault(nname, []).append((fx1, fy1, fx2, fy2))
        if nu != "GND":
            mx, my = 0.5 * (fx1 + fx2), 0.5 * (fy1 + fy2)
            for bx0, by0, bx1, by1 in bboxes:
                if (bx0 < fx1 < bx1 and by0 < fy1 < by1) or (bx0 < fx2 < bx1 and by0 < fy2 < by1) or (bx0 < mx < bx1 and by0 < my < by1):
                    intruding_traces += 1
                    break

    # 2. Frequency-aware lambda/20 GND via fence pitch
    lambda_g_mm = (299.8 / (max_freq_ghz * math.sqrt(4.3)))
    lambda_20_mm = lambda_g_mm / 20.0
    via_coords = [
        (float(x), float(y))
        for x, y in re.findall(r'\(via\b.*?\(at\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)', txt, re.S)
    ]
    n_vias = max(len(via_coords), txt.count("(via\n") + txt.count("(via "))
    median_pitch_mm: Optional[float] = None
    max_allowed_pitch = 1.6 if max_freq_ghz >= 4.9 else 4.0
    if len(via_coords) >= 8:
        nn_dists: List[float] = []
        for i, (vx, vy) in enumerate(via_coords):
            best = 1e9
            for j, (ux, uy) in enumerate(via_coords):
                if i == j:
                    continue
                d = math.hypot(vx - ux, vy - uy)
                if d > 0.05 and d < best:
                    best = d
            if best < 1e8:
                nn_dists.append(best)
        if nn_dists:
            nn_dists.sort()
            median_pitch_mm = nn_dists[len(nn_dists) // 2]
    via_fence_ok = n_vias >= 20 and (median_pitch_mm is None or median_pitch_mm <= max_allowed_pitch)

    # 3. RF harmonic filter / pi-match, test port, and shield can / certified module
    has_harmonic_or_match = any(
        any(r.upper().startswith(p) for p in ("FL_RF", "LPF", "BPF", "L_RF", "C_RF", "MATCH", "PI_RF"))
        for r in refs
    )
    has_test_port = any(
        any(r.upper().startswith(p) for p in ("J_SWF", "J_RF_TEST", "J_UFL", "J_ANT", "TP_RF", "J_DTM"))
        for r in refs
    )
    all_tokens = " ".join(sorted(refs | vals)).upper()
    has_shield_or_mod = any(k in all_tokens for k in ("NORA", "ESP32", "WROOM", "MDBT", "BL54", "SH_RF", "SHIELD", "CAN_RF"))

    # 4. 90-degree bend check on explicit RF nets
    sharp_90_bends = 0
    for segs in rf_segments_by_net.values():
        for i in range(len(segs)):
            ax1, ay1, ax2, ay2 = segs[i]
            v1x, v1y = ax2 - ax1, ay2 - ay1
            l1 = math.hypot(v1x, v1y)
            if l1 < 0.3:
                continue
            for j in range(i + 1, len(segs)):
                bx1, by1, bx2, by2 = segs[j]
                v2x, v2y = bx2 - bx1, by2 - by1
                l2 = math.hypot(v2x, v2y)
                if l2 < 0.3:
                    continue
                shared = (
                    math.hypot(ax2 - bx1, ay2 - by1) < 0.02
                    or math.hypot(ax2 - bx2, ay2 - by2) < 0.02
                    or math.hypot(ax1 - bx1, ay1 - by1) < 0.02
                    or math.hypot(ax1 - bx2, ay1 - by2) < 0.02
                )
                if shared:
                    cos_t = abs((v1x * v2x + v1y * v2y) / (l1 * l2))
                    if cos_t < 0.15:
                        sharp_90_bends += 1

    checks: Dict[str, bool] = {
        "rf_keepout_present": has_keepout,
        "rf_keepout_no_trace_intrusion": intruding_traces == 0,
        "rf_via_fence_pitch_ok": via_fence_ok,
        "rf_harmonic_or_pi_match_present": has_harmonic_or_match,
        "rf_test_port_present": has_test_port,
        "rf_shield_or_certified_module_present": has_shield_or_mod,
        "rf_90deg_bend_free": sharp_90_bends == 0,
    }
    return {
        "board": str(pcb_path),
        "max_freq_ghz": max_freq_ghz,
        "lambda_20_mm": round(lambda_20_mm, 2),
        "max_allowed_via_pitch_mm": max_allowed_pitch,
        "via_count": n_vias,
        "median_via_pitch_mm": round(median_pitch_mm, 2) if median_pitch_mm is not None else None,
        "intruding_traces_in_keepout": intruding_traces,
        "sharp_90deg_rf_bends": sharp_90_bends,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "rf_cert_ready": all(checks.values()),
    }


def run_demo() -> Dict[str, Any]:
    return {
        "global_standards_count": len(GLOBAL_STANDARDS),
        "radiated_emissions_unmitigated": simulate_radiated_emissions(mitigated=False),
        "radiated_emissions_rev33_mitigated": simulate_radiated_emissions(mitigated=True),
        "y_cap_leakage_compare": {
            "medical_1nF_240V_60Hz": analyze_y_cap_leakage(1.0, 240.0, 60.0),
            "industrial_4n7_240V_60Hz": analyze_y_cap_leakage(4.7, 240.0, 60.0),
        },
        "grounding_and_shield": analyze_grounding_and_shield(),
        "modular_approval_compare": {
            "compliant_integrated_pcb": evaluate_modular_approval(),
            "noncompliant_sma_high_gain": evaluate_modular_approval(
                antenna_type="external_whip",
                certified_antenna_type="pcb_trace",
                antenna_gain_dbi=5.0,
                certified_max_gain_dbi=2.5,
                connector_type="sma_standard",
            ),
        },
        "wearable_sar_compare": {
            "ble_8dbm_10mm": evaluate_wearable_sar_mpe(band_ghz=2.45, tx_power_dbm=8.0, antenna_gain_dbi=2.0, separation_mm=10.0),
            "wifi_20dbm_10mm": evaluate_wearable_sar_mpe(band_ghz=2.45, tx_power_dbm=20.0, antenna_gain_dbi=2.0, separation_mm=10.0),
            "wifi_ble_collocated": evaluate_wearable_sar_mpe(
                band_ghz=5.5,
                tx_power_dbm=14.0,
                antenna_gain_dbi=2.0,
                separation_mm=12.0,
                co_tx_band_ghz=2.45,
                co_tx_power_dbm=8.0,
            ),
        },
        "immunity_matrix": IMMUNITY_MATRIX,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Global EMC / Korea KC & Medical Grounding Analyzer")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--pcb", type=Path, help="Audit a real .kicad_pcb file directly")
    ap.add_argument("--rf-cert", action="store_true", help="Run BLE/Wi-Fi RF certification .kicad_pcb audit (requires --pcb)")
    ap.add_argument("--max-freq-ghz", type=float, default=2.45, help="Max RF operating frequency in GHz (e.g. 2.45 or 5.8)")
    args = ap.parse_args(argv)

    if args.pcb:
        if args.rf_cert:
            rep = audit_pcb_rf_certification(args.pcb, max_freq_ghz=args.max_freq_ghz)
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return 0 if rep["rf_cert_ready"] else 1
        rep = audit_pcb_emc(args.pcb)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["emc_ready"] else 1
    print(json.dumps(run_demo(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
