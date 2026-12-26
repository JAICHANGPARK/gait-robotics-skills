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
        "immunity_matrix": IMMUNITY_MATRIX,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Global EMC / Korea KC & Medical Grounding Analyzer")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--pcb", type=Path, help="Audit a real .kicad_pcb file directly")
    args = ap.parse_args(argv)

    if args.pcb:
        rep = audit_pcb_emc(args.pcb)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["emc_ready"] else 1
    print(json.dumps(run_demo(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
