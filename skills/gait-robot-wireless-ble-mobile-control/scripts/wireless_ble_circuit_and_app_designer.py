#!/usr/bin/env python3
"""Datasheet-backed BLE/Wi-Fi Wireless Hardware, RF Layout & Safe Mobile Control Designer.

Pure Python 3 standard library only — zero external dependencies.

Covers:
  - Nordic (nRF5340 NORA-B10, nRF52840 MDBT50Q) vs Espressif (ESP32-S3-WROOM-1, ESP32-C6-WROOM-1)
  - 2.44 GHz EM physics: guided wavelength, lambda_g/20 RF via-fence pitch, Hammerstad/Wheeler 50-ohm microstrip
  - Crystal load capacitor sizing: C1 = C2 = 2 * (CL - Cstray)
  - TX burst brownout droop & regulator current headroom (>= 2.0x I_peak)
  - Friis link budget (3.0 m therapist range, 15 dB body shadowing, 28 dB metal/CFRP shield penalty)
  - Exports 5 artifacts to --out-dir:
      1. wireless_circuit_spec.json
      2. wireless_ble_module.kicad_sch (balanced KiCad 9 S-expression schematic)
      3. wireless_bom.csv
      4. ble_gatt_profile.json
      5. wireless_safety_bridge.h (zero-heap C99 header with CRC-16, clamping, E-Stop & SCI safe-hold)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

C_LIGHT = 2.99792458e8  # m/s
F_RF_HZ = 2.44e9        # 2.44 GHz mid-band BLE/Wi-Fi

_UID_NS = uuid.UUID("c7f192ab-3d44-4a7e-9c12-6b5f8d0e4110")


def _det_uuid(tag: str) -> str:
    return str(uuid.uuid5(_UID_NS, tag))


SOC_CATALOG: dict[str, dict[str, Any]] = {
    "nrf54l15": {
        "key": "nrf54l15",
        "module_mpn": "u-blox NORA-B206-10B (nRF54L15)",
        "vendor": "Nordic / u-blox (alt: Ezurio BL54L15)",
        "protocols": ["BLE 6.0 / 6.1 / 6.2", "Channel Sounding", "802.15.4 / Thread"],
        "has_wifi": False,
        "cpu": "128 MHz Cortex-M33 + 128 MHz RISC-V (PSA L3)",
        "flash_kb": 1536,
        "ram_kb": 256,
        "v_op_min_v": 1.7,
        "v_op_max_v": 3.6,
        "v_nom_v": 3.0,
        "i_tx_0dbm_ma": 5.0,
        "i_tx_peak_ma": 10.0,
        "tx_max_dbm": 8.0,
        "rx_sens_dbm": -98.0,
        "i_rx_ma": 3.3,
        "tx_burst_ms": 1.0,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TPS7A2033 (0.3A) / TPS62825A (2.0A)",
        "regulator_min_ma": 150.0,
        "default_reg_ma": 300.0,
        "c_bulk_uf": 22.0,
        "bulk_esr_ohm": 0.020,
        "has_onchip_balun": True,
        "cl_hse_pf": 8.0,
        "cl_lse_pf": 9.0,
        "c_stray_pf": 2.5,
        "strapping_notes": "Expose SWDIO/SWDCLK/nRESET; PSA Certified Level 3 root-of-trust; BLE 6.2 supports 375 us intervals.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
    "esp32_c5": {
        "key": "esp32_c5",
        "module_mpn": "ESP32-C5-WROOM-1-N8",
        "vendor": "Espressif",
        "protocols": ["Dual-Band Wi-Fi 6 (2.4/5 GHz)", "BLE 6.0", "802.15.4"],
        "has_wifi": True,
        "cpu": "RISC-V 32-bit (240 MHz)",
        "flash_kb": 8192,
        "ram_kb": 384,
        "v_op_min_v": 3.0,
        "v_op_max_v": 3.6,
        "v_nom_v": 3.3,
        "i_tx_0dbm_ma": 140.0,
        "i_tx_peak_ma": 331.0,
        "i_wifi_burst_ma": 403.0,
        "tx_max_dbm": 20.0,
        "rx_sens_dbm": -97.0,
        "i_rx_ma": 78.0,
        "tx_burst_ms": 2.5,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TI TPS563201 (3.0A Buck)",
        "regulator_min_ma": 1000.0,
        "default_reg_ma": 3000.0,
        "c_bulk_uf": 100.0,
        "bulk_esr_ohm": 0.015,
        "has_onchip_balun": False,
        "cl_hse_pf": 12.0,
        "cl_lse_pf": 12.5,
        "c_stray_pf": 3.0,
        "strapping_notes": "Guard boot strapping pins from heavy C or motor EN loads; 5 GHz Wi-Fi 6 peaks at ~403 mA.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
    "nrf5340": {
        "key": "nrf5340",
        "module_mpn": "u-blox NORA-B106-10B (nRF5340)",
        "vendor": "Nordic / u-blox",
        "protocols": ["BLE 5.3", "Thread", "Zigbee"],
        "has_wifi": False,
        "cpu": "Dual Cortex-M33 (128/64 MHz)",
        "flash_kb": 1024,
        "ram_kb": 512,
        "v_op_min_v": 1.7,
        "v_op_max_v": 5.5,
        "v_nom_v": 3.3,
        "i_tx_0dbm_ma": 3.2,
        "i_tx_peak_ma": 4.7,
        "tx_max_dbm": 3.0,
        "rx_sens_dbm": -98.0,
        "i_rx_ma": 2.7,
        "tx_burst_ms": 1.2,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TPS62825A (2.0A) / AP2112K (0.6A)",
        "regulator_min_ma": 150.0,
        "default_reg_ma": 600.0,
        "c_bulk_uf": 22.0,
        "bulk_esr_ohm": 0.020,
        "has_onchip_balun": True,
        "cl_hse_pf": 8.0,
        "cl_lse_pf": 9.0,
        "c_stray_pf": 2.5,
        "strapping_notes": "Expose SWDIO/SWDCLK/nRESET; keep DEC* caps <= 2 mm from pins.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
    "nrf52840": {
        "key": "nrf52840",
        "module_mpn": "Raytac MDBT50Q-1MV2 (nRF52840)",
        "vendor": "Nordic / Raytac",
        "protocols": ["BLE 5.3", "Thread", "Zigbee"],
        "has_wifi": False,
        "cpu": "Cortex-M4F (64 MHz)",
        "flash_kb": 1024,
        "ram_kb": 256,
        "v_op_min_v": 1.7,
        "v_op_max_v": 5.5,
        "v_nom_v": 3.3,
        "i_tx_0dbm_ma": 4.8,
        "i_tx_peak_ma": 14.8,
        "tx_max_dbm": 8.0,
        "rx_sens_dbm": -95.0,
        "i_rx_ma": 4.6,
        "tx_burst_ms": 1.2,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TPS62825A (2.0A) / AP2112K (0.6A)",
        "regulator_min_ma": 150.0,
        "default_reg_ma": 600.0,
        "c_bulk_uf": 22.0,
        "bulk_esr_ohm": 0.020,
        "has_onchip_balun": True,
        "cl_hse_pf": 8.0,
        "cl_lse_pf": 12.5,
        "c_stray_pf": 2.5,
        "strapping_notes": "Expose SWDIO/SWDCLK/nRESET; use C0G/NP0 5% caps for 32 MHz crystal.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
    "esp32_c6": {
        "key": "esp32_c6",
        "module_mpn": "ESP32-C6-WROOM-1-N8",
        "vendor": "Espressif",
        "protocols": ["Wi-Fi 6 (802.11ax)", "BLE 5.3", "802.15.4"],
        "has_wifi": True,
        "cpu": "RISC-V 32-bit (160 MHz)",
        "flash_kb": 8192,
        "ram_kb": 512,
        "v_op_min_v": 3.0,
        "v_op_max_v": 3.6,
        "v_nom_v": 3.3,
        "i_tx_0dbm_ma": 130.0,
        "i_tx_peak_ma": 309.0,
        "tx_max_dbm": 19.0,
        "rx_sens_dbm": -97.0,
        "i_rx_ma": 72.0,
        "tx_burst_ms": 2.5,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TI TPS563201 (3.0A Buck)",
        "regulator_min_ma": 1000.0,
        "default_reg_ma": 3000.0,
        "c_bulk_uf": 100.0,
        "bulk_esr_ohm": 0.015,
        "has_onchip_balun": False,
        "cl_hse_pf": 12.0,
        "cl_lse_pf": 12.5,
        "c_stray_pf": 3.0,
        "strapping_notes": "Guard strapping pins GPIO8/GPIO9 (boot) from external high-C or motor EN loads.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
    "esp32_s3": {
        "key": "esp32_s3",
        "module_mpn": "ESP32-S3-WROOM-1-N16R8",
        "vendor": "Espressif",
        "protocols": ["Wi-Fi 4 (802.11b/g/n)", "BLE 5.0"],
        "has_wifi": True,
        "cpu": "Dual Xtensa LX7 (240 MHz)",
        "flash_kb": 16384,
        "ram_kb": 8704,
        "v_op_min_v": 3.0,
        "v_op_max_v": 3.6,
        "v_nom_v": 3.3,
        "i_tx_0dbm_ma": 187.0,
        "i_tx_peak_ma": 344.0,
        "i_wifi_burst_ma": 500.0,
        "tx_max_dbm": 20.0,
        "rx_sens_dbm": -97.0,
        "i_rx_ma": 90.0,
        "tx_burst_ms": 2.5,
        "reg_resp_us": 10.0,
        "regulator_rec_mpn": "TI TPS563201 (3.0A Buck)",
        "regulator_min_ma": 1000.0,
        "default_reg_ma": 3000.0,
        "c_bulk_uf": 100.0,
        "bulk_esr_ohm": 0.015,
        "has_onchip_balun": False,
        "cl_hse_pf": 12.0,
        "cl_lse_pf": 12.5,
        "c_stray_pf": 3.0,
        "strapping_notes": "Keep GPIO0 (boot), GPIO45 (VDD_SPI), GPIO46 (ROM log) free of motor EN/heavy loads.",
        "certs": ["FCC", "IC", "CE RED", "KC", "TELEC"],
    },
}

ROBOT_PROFILES: dict[str, dict[str, Any]] = {
    "lightweight_hip_qdd": {
        "sci_safe_hold": False,
        "default_enclosure": "pc_abs",
        "default_soc": "nrf54l15",
        "wifi_default_soc": "esp32_c5",
        "range_m": 3.0,
    },
    "stroke_afo_ankle": {
        "sci_safe_hold": False,
        "default_enclosure": "pc_abs",
        "default_soc": "nrf54l15",
        "wifi_default_soc": "esp32_c5",
        "range_m": 3.0,
    },
    "clinical_6dof_incomplete": {
        "sci_safe_hold": False,
        "default_enclosure": "aluminum",
        "default_soc": "nrf54l15",
        "wifi_default_soc": "esp32_c5",
        "range_m": 4.0,
    },
    "complete_sci_12dof": {
        "sci_safe_hold": True,
        "default_enclosure": "aluminum",
        "default_soc": "nrf54l15",
        "wifi_default_soc": "esp32_c5",
        "range_m": 4.0,
    },
}


def microstrip_width_50ohm_mm(er: float = 4.2, h_mm: float = 0.21, z0_target: float = 50.0) -> float:
    """Hammerstad/Wheeler microstrip width solver for target impedance Z0 (mm)."""
    a = (z0_target / 60.0) * math.sqrt((er + 1.0) / 2.0) + ((er - 1.0) / (er + 1.0)) * (0.23 + 0.11 / er)
    wh_narrow = (8.0 * math.exp(a)) / (math.exp(2.0 * a) - 2.0)
    if wh_narrow <= 2.0:
        return wh_narrow * h_mm
    b = (377.0 * math.pi) / (2.0 * z0_target * math.sqrt(er))
    wh_wide = (2.0 / math.pi) * (
        b - 1.0 - math.log(2.0 * b - 1.0) + ((er - 1.0) / (2.0 * er)) * (math.log(b - 1.0) + 0.39 - 0.61 / er)
    )
    return wh_wide * h_mm


def crystal_load_cap_pf(cl_pf: float, c_stray_pf: float) -> float:
    """Compute balanced crystal load capacitor C1 = C2 = 2 * (CL - Cstray)."""
    return max(2.0 * (cl_pf - c_stray_pf), 0.0)


@dataclass
class WirelessDesignSpec:
    profile: str
    soc_key: str
    module_mpn: str
    wifi_enabled: bool
    enclosure: str
    antenna_mode: str
    sci_safe_hold: bool
    regulator_mpn: str
    regulator_rated_ma: float
    burst_peak_ma: float
    regulator_headroom_x: float
    regulator_ok: bool
    c_bulk_uf: float
    brownout_droop_mv: float
    brownout_ok: bool
    crystal_32m_c1_c2_pf: float
    crystal_32k_c1_c2_pf: float
    rf_lambda0_mm: float
    rf_lambda_g_mm: float
    rf_via_fence_max_mm: float
    rf_via_fence_enforced_mm: float
    rf_microstrip_50ohm_w_mm: float
    rf_fr4_h_mm: float
    rf_keepout_mm: float
    fspl_db: float
    body_loss_db: float
    enclosure_loss_db: float
    link_margin_db: float
    link_ok: bool
    all_checks_ok: bool
    warnings: list[str]
    max_rf_freq_ghz: float = 2.45
    rf_harmonic_2nd_ghz: float = 4.9
    rf_harmonic_3rd_ghz: float = 7.35
    harmonic_filter_mpn: str = "Johanson 2450LP14A100 (2.4GHz LPF, >30dB 2nd/3rd harm)"
    rf_via_fence_max_band_mm: float = 2.5
    crystal_ppm_max: float = 10.0
    rf_connector_type: str = "integrated_pcb"
    modular_approval_ok: bool = True
    sar_body_separation_mm: float = 15.0
    sar_fcc_exclusion_metric: float = 0.0
    sar_exempt_all_regions: bool = True
    sar_recommended_tx_backoff_db: float = 0.0
    rf_test_port_included: bool = True
    dtm_test_header_included: bool = True


def compute_wireless_design(
    profile: str = "complete_sci_12dof",
    soc: str = "auto",
    wifi: bool = False,
    enclosure: str | None = None,
    antenna: str = "auto",
    regulator_ma: float | None = None,
    er: float = 4.2,
    h_mm: float = 0.21,
    body_separation_mm: float = 15.0,
    antenna_gain_dbi: float | None = None,
    connector_type: str = "auto",
    tx_power_override_dbm: float | None = None,
) -> WirelessDesignSpec:
    if profile not in ROBOT_PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    prof = ROBOT_PROFILES[profile]
    enc = enclosure or prof["default_enclosure"]
    if enc not in ("pc_abs", "aluminum", "cfrp"):
        raise ValueError(f"Unknown enclosure: {enc}")

    if soc == "auto":
        soc_key = prof["wifi_default_soc"] if wifi else prof["default_soc"]
    else:
        if soc not in SOC_CATALOG:
            raise ValueError(f"Unknown soc: {soc}")
        soc_key = soc
    chip = SOC_CATALOG[soc_key]
    wifi_eff = bool(wifi or (chip["has_wifi"] and soc != "auto"))

    if antenna == "auto":
        ant_mode = "ufl_external" if enc in ("aluminum", "cfrp") else "pcb_module"
    elif antenna in ("pcb_module", "ufl_external"):
        ant_mode = antenna
    else:
        raise ValueError(f"Unknown antenna mode: {antenna}")

    # Power burst & brownout droop check
    burst_ma = chip.get("i_wifi_burst_ma", chip["i_tx_peak_ma"]) if wifi_eff else chip["i_tx_peak_ma"]
    reg_ma = float(regulator_ma) if regulator_ma is not None else float(chip["default_reg_ma"])
    headroom = reg_ma / max(burst_ma, 1e-6)
    reg_ok = (reg_ma >= chip["regulator_min_ma"]) and (headroom >= 2.0)

    c_bulk_f = chip["c_bulk_uf"] * 1e-6
    t_resp_s = chip["reg_resp_us"] * 1e-6  # buck/LDO load-step transient window before loop recovers
    i_burst_a = burst_ma * 1e-3
    droop_mv = ((i_burst_a * t_resp_s) / c_bulk_f + i_burst_a * chip["bulk_esr_ohm"]) * 1e3
    brownout_ok = droop_mv < 100.0

    # Crystal load caps
    c_32m = crystal_load_cap_pf(chip["cl_hse_pf"], chip["c_stray_pf"])
    c_32k = crystal_load_cap_pf(chip["cl_lse_pf"], chip["c_stray_pf"])

    # 2.44 GHz EM physics
    lambda0_mm = (C_LIGHT / F_RF_HZ) * 1e3
    w50_mm = microstrip_width_50ohm_mm(er=er, h_mm=h_mm, z0_target=50.0)
    # Effective permittivity (Hammerstad)
    er_eff = (er + 1.0) / 2.0 + ((er - 1.0) / 2.0) * (1.0 / math.sqrt(1.0 + 12.0 * (h_mm / w50_mm)))
    lambda_g_mm = lambda0_mm / math.sqrt(er_eff)
    pitch_max_mm = lambda_g_mm / 20.0
    pitch_enforced_mm = min(2.5, round(pitch_max_mm - 0.1, 2))

    # Friis link budget (therapist smartphone at range_m)
    range_m = prof["range_m"]
    fspl_db = 20.0 * math.log10(range_m) + 20.0 * math.log10(F_RF_HZ) - 147.55
    body_loss_db = 15.0
    if ant_mode == "ufl_external":
        enc_loss_db = 2.0  # coax + SMA/U.FL bulkhead loss
        g_tx_dbi = 2.0
    elif enc in ("aluminum", "cfrp"):
        enc_loss_db = 28.0  # severe Faraday cage attenuation!
        g_tx_dbi = 0.0
    else:
        enc_loss_db = 1.5  # PC/ABS radome loss
        g_tx_dbi = 1.0

    g_rx_dbi = 0.0  # typical smartphone antenna
    if antenna_gain_dbi is not None:
        g_tx_dbi = float(antenna_gain_dbi)
    pt_dbm = (
        float(tx_power_override_dbm)
        if tx_power_override_dbm is not None
        else min(chip["tx_max_dbm"], 3.0 if not wifi_eff else 10.0)
    )
    pr_dbm = pt_dbm + g_tx_dbi + g_rx_dbi - fspl_db - body_loss_db - enc_loss_db
    link_margin_db = pr_dbm - chip["rx_sens_dbm"]
    link_ok = link_margin_db >= 15.0

    # Radio-certification fields (v1.43.0)
    max_rf_freq_ghz = 5.8 if (soc_key == "esp32_c5" and wifi_eff) else 2.45
    harm_2nd = round(max_rf_freq_ghz * 2.0, 2)
    harm_3rd = round(max_rf_freq_ghz * 3.0, 2)
    harmonic_filter_mpn = (
        "TDK DEA165950LT-5040A1 (2.4/5GHz Dual-Band LPF)"
        if max_rf_freq_ghz > 3.0
        else "Johanson 2450LP14A100 (2.4GHz LPF, >30dB 2nd/3rd harm)"
    )
    rf_via_fence_max_band_mm = 1.25 if max_rf_freq_ghz > 3.0 else pitch_enforced_mm
    rf_conn = (
        ("rp_sma" if ant_mode == "ufl_external" else "integrated_pcb")
        if connector_type == "auto"
        else connector_type
    )
    modular_ok = (rf_conn != "sma_standard") and (g_tx_dbi <= 2.5)

    # Analytical body-worn SAR exclusion pre-check (FCC KDB 447498, EU EN 62479, KC RRA)
    d_eff = max(float(body_separation_mm), 5.0)
    p_cond_mw = 10.0 ** (pt_dbm / 10.0)
    p_eirp_mw = 10.0 ** ((pt_dbm + g_tx_dbi) / 10.0)
    fcc_metric = (p_cond_mw / d_eff) * math.sqrt(max_rf_freq_ghz)
    fcc_max_dbm = 10.0 * math.log10(max(1e-9, (3.0 * d_eff) / math.sqrt(max_rf_freq_ghz)))
    ce_max_dbm = 10.0 * math.log10(20.0) - g_tx_dbi
    kc_max_dbm = 10.0 * math.log10(20.0)
    sar_exempt = (fcc_metric <= 3.0) and (p_eirp_mw <= 20.0) and (p_cond_mw <= 20.0)
    sar_backoff_db = max(0.0, round(pt_dbm - min(fcc_max_dbm, ce_max_dbm, kc_max_dbm), 2))

    warnings: list[str] = []
    if not reg_ok:
        warnings.append(
            f"Undersized 3.3V regulator ({reg_ma:.0f} mA) for {soc_key} burst ({burst_ma:.0f} mA); "
            f"require >= {max(chip['regulator_min_ma'], 2.0 * burst_ma):.0f} mA."
        )
    if not brownout_ok:
        warnings.append(
            f"TX burst brownout droop {droop_mv:.1f} mV >= 100 mV; increase bulk C above {chip['c_bulk_uf']:.0f} uF."
        )
    if not link_ok:
        warnings.append(
            f"RF link margin {link_margin_db:.1f} dB < 15 dB inside '{enc}' with '{ant_mode}'; "
            "switch to ufl_external antenna or add a PC/ABS RF radome."
        )
    if rf_conn == "sma_standard":
        warnings.append(
            "FCC 15.203 violation: standard SMA connector invalidates modular approval; use RP-SMA or internal U.FL/PCB."
        )
    if g_tx_dbi > 2.5:
        warnings.append(
            f"Antenna gain {g_tx_dbi:.1f} dBi exceeds 2.5 dBi modular grant limit; C2PC / KC KS X 3126 re-test required."
        )
    if not sar_exempt:
        warnings.append(
            f"Body-worn SAR exclusion exceeded (metric={fcc_metric:.2f}, EIRP={p_eirp_mw:.1f} mW @ {d_eff:.0f} mm); "
            f"back off TX power by {sar_backoff_db:.2f} dB or perform accredited SAR phantom testing."
        )

    return WirelessDesignSpec(
        profile=profile,
        soc_key=soc_key,
        module_mpn=chip["module_mpn"],
        wifi_enabled=wifi_eff,
        enclosure=enc,
        antenna_mode=ant_mode,
        sci_safe_hold=bool(prof["sci_safe_hold"]),
        regulator_mpn=chip["regulator_rec_mpn"],
        regulator_rated_ma=round(reg_ma, 1),
        burst_peak_ma=round(burst_ma, 1),
        regulator_headroom_x=round(headroom, 2),
        regulator_ok=reg_ok,
        c_bulk_uf=chip["c_bulk_uf"],
        brownout_droop_mv=round(droop_mv, 1),
        brownout_ok=brownout_ok,
        crystal_32m_c1_c2_pf=round(c_32m, 1),
        crystal_32k_c1_c2_pf=round(c_32k, 1),
        rf_lambda0_mm=round(lambda0_mm, 1),
        rf_lambda_g_mm=round(lambda_g_mm, 1),
        rf_via_fence_max_mm=round(pitch_max_mm, 2),
        rf_via_fence_enforced_mm=pitch_enforced_mm,
        rf_microstrip_50ohm_w_mm=round(w50_mm, 3),
        rf_fr4_h_mm=h_mm,
        rf_keepout_mm=15.0 if "esp32" in soc_key else 6.0,
        fspl_db=round(fspl_db, 1),
        body_loss_db=body_loss_db,
        enclosure_loss_db=enc_loss_db,
        link_margin_db=round(link_margin_db, 1),
        link_ok=link_ok,
        all_checks_ok=(reg_ok and brownout_ok and link_ok and modular_ok and sar_exempt),
        warnings=warnings,
        max_rf_freq_ghz=max_rf_freq_ghz,
        rf_harmonic_2nd_ghz=harm_2nd,
        rf_harmonic_3rd_ghz=harm_3rd,
        harmonic_filter_mpn=harmonic_filter_mpn,
        rf_via_fence_max_band_mm=rf_via_fence_max_band_mm,
        crystal_ppm_max=10.0,
        rf_connector_type=rf_conn,
        modular_approval_ok=modular_ok,
        sar_body_separation_mm=d_eff,
        sar_fcc_exclusion_metric=round(fcc_metric, 3),
        sar_exempt_all_regions=sar_exempt,
        sar_recommended_tx_backoff_db=sar_backoff_db,
        rf_test_port_included=True,
        dtm_test_header_included=True,
    )


def _generate_kicad_sch(spec: WirelessDesignSpec) -> str:
    """Emit a genuine, ERC-clean KiCad 10 S-expression schematic with real lib_symbols, pins & wires."""
    chip = SOC_CATALOG[spec.soc_key]
    rf_uid = _det_uuid(spec.profile + spec.soc_key)
    lib_syms = [
        '    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)'
        ' (property "Reference" "#FLG" (at 0 1.9 0) (effects (font (size 0.9 0.9)) (hide yes)))'
        ' (property "Value" "PWR_FLAG" (at 0 3.6 0) (effects (font (size 0.8 0.8))))'
        ' (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0.15) (type default)) (fill (type none))))'
        ' (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 0.6 0.6)))) (number "1" (effects (font (size 0.6 0.6)))))))',
        '    (symbol "rf:RF_MOD" (pin_names (offset 0.8)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
        ' (property "Reference" "U" (at 0 14.5 0) (effects (font (size 1.2 1.2))))'
        ' (property "Value" "RF_MOD" (at 0 -14.5 0) (effects (font (size 1.0 1.0))))'
        ' (symbol "RF_MOD_0_1" (rectangle (start -12.7 12.7) (end 12.7 -12.7) (stroke (width 0.254) (type default)) (fill (type background))))'
        ' (symbol "RF_MOD_1_1"'
        ' (pin power_in line (at -15.24 10.16 0) (length 2.54) (name "VDD" (effects (font (size 0.8 0.8)))) (number "1" (effects (font (size 0.8 0.8)))))'
        ' (pin power_in line (at -15.24 7.62 0) (length 2.54) (name "GND" (effects (font (size 0.8 0.8)))) (number "2" (effects (font (size 0.8 0.8)))))'
        ' (pin input line (at -15.24 2.54 0) (length 2.54) (name "XIN" (effects (font (size 0.8 0.8)))) (number "3" (effects (font (size 0.8 0.8)))))'
        ' (pin output line (at -15.24 0.0 0) (length 2.54) (name "XOUT" (effects (font (size 0.8 0.8)))) (number "4" (effects (font (size 0.8 0.8)))))'
        ' (pin input line (at -15.24 -5.08 0) (length 2.54) (name "nRST" (effects (font (size 0.8 0.8)))) (number "5" (effects (font (size 0.8 0.8)))))'
        ' (pin bidirectional line (at 15.24 10.16 180) (length 2.54) (name "UART_TX" (effects (font (size 0.8 0.8)))) (number "6" (effects (font (size 0.8 0.8)))))'
        ' (pin bidirectional line (at 15.24 7.62 180) (length 2.54) (name "UART_RX" (effects (font (size 0.8 0.8)))) (number "7" (effects (font (size 0.8 0.8)))))'
        ' (pin bidirectional line (at 15.24 2.54 180) (length 2.54) (name "SWDIO" (effects (font (size 0.8 0.8)))) (number "8" (effects (font (size 0.8 0.8)))))'
        ' (pin input line (at 15.24 0.0 180) (length 2.54) (name "SWCLK" (effects (font (size 0.8 0.8)))) (number "9" (effects (font (size 0.8 0.8)))))'
        ' (pin bidirectional line (at 15.24 -5.08 180) (length 2.54) (name "RF_ANT" (effects (font (size 0.8 0.8)))) (number "10" (effects (font (size 0.8 0.8)))))))',
        '    (symbol "rf:REG_3V3" (pin_names (offset 0.8)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
        ' (property "Reference" "U" (at 0 6.5 0) (effects (font (size 1.0 1.0))))'
        ' (property "Value" "REG" (at 0 -6.5 0) (effects (font (size 0.9 0.9))))'
        ' (symbol "REG_3V3_0_1" (rectangle (start -7.62 5.08) (end 7.62 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))'
        ' (symbol "REG_3V3_1_1"'
        ' (pin power_in line (at -10.16 2.54 0) (length 2.54) (name "VIN" (effects (font (size 0.8 0.8)))) (number "1" (effects (font (size 0.8 0.8)))))'
        ' (pin input line (at -10.16 0.0 0) (length 2.54) (name "EN" (effects (font (size 0.8 0.8)))) (number "3" (effects (font (size 0.8 0.8)))))'
        ' (pin power_in line (at -10.16 -2.54 0) (length 2.54) (name "GND" (effects (font (size 0.8 0.8)))) (number "2" (effects (font (size 0.8 0.8)))))'
        ' (pin power_out line (at 10.16 2.54 180) (length 2.54) (name "VOUT" (effects (font (size 0.8 0.8)))) (number "5" (effects (font (size 0.8 0.8)))))))',
        '    (symbol "rf:PASSIVE_2P" (pin_names hide) (exclude_from_sim no) (in_bom yes) (on_board yes)'
        ' (property "Reference" "R" (at 0 3.0 0) (effects (font (size 0.9 0.9))))'
        ' (property "Value" "VAL" (at 0 -3.0 0) (effects (font (size 0.8 0.8))))'
        ' (symbol "PASSIVE_2P_0_1" (rectangle (start -2.54 1.27) (end 2.54 -1.27) (stroke (width 0.254) (type default)) (fill (type background))))'
        ' (symbol "PASSIVE_2P_1_1"'
        ' (pin passive line (at -5.08 0 0) (length 2.54) (name "1" (effects (font (size 0.6 0.6)))) (number "1" (effects (font (size 0.6 0.6)))))'
        ' (pin passive line (at 5.08 0 180) (length 2.54) (name "2" (effects (font (size 0.6 0.6)))) (number "2" (effects (font (size 0.6 0.6)))))))',
        '    (symbol "rf:HDR_6P" (pin_names (offset 0.8)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
        ' (property "Reference" "J" (at 0 10.5 0) (effects (font (size 1.0 1.0))))'
        ' (property "Value" "HDR" (at 0 -10.5 0) (effects (font (size 0.9 0.9))))'
        ' (symbol "HDR_6P_0_1" (rectangle (start -6.35 8.89) (end 6.35 -8.89) (stroke (width 0.254) (type default)) (fill (type background))))'
        ' (symbol "HDR_6P_1_1"'
        ' (pin passive line (at -8.89 5.08 0) (length 2.54) (name "VCC" (effects (font (size 0.8 0.8)))) (number "1" (effects (font (size 0.8 0.8)))))'
        ' (pin passive line (at -8.89 2.54 0) (length 2.54) (name "SWDIO" (effects (font (size 0.8 0.8)))) (number "2" (effects (font (size 0.8 0.8)))))'
        ' (pin passive line (at -8.89 0.0 0) (length 2.54) (name "nRST" (effects (font (size 0.8 0.8)))) (number "3" (effects (font (size 0.8 0.8)))))'
        ' (pin passive line (at -8.89 -2.54 0) (length 2.54) (name "SWCLK" (effects (font (size 0.8 0.8)))) (number "4" (effects (font (size 0.8 0.8)))))'
        ' (pin passive line (at -8.89 -5.08 0) (length 2.54) (name "GND" (effects (font (size 0.8 0.8)))) (number "5" (effects (font (size 0.8 0.8)))))))',
    ]

    def sym_inst(lib_id: str, ref: str, val: str, fp: str, x: float, y: float, tag: str) -> str:
        return (
            f'  (symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} 0) (unit 1)'
            f' (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
            f' (uuid "{_det_uuid(tag + spec.soc_key)}")'
            f' (property "Reference" "{ref}" (at {x:.2f} {y - 3.2:.2f} 0) (effects (font (size 1.0 1.0) bold)))'
            f' (property "Value" "{val}" (at {x:.2f} {y + 3.2:.2f} 0) (effects (font (size 0.9 0.9))))'
            f' (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 0.8 0.8)) (hide yes)))'
            f' (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 0.8 0.8)) (hide yes)))'
            f' (instances (project "wireless_ble_module" (path "/{rf_uid}" (reference "{ref}") (unit 1))))'
            f' )'
        )

    def glabel(name: str, x: float, y: float, ang: int, shape: str, tag: str) -> str:
        just = "left" if ang == 0 else "right"
        return (
            f'  (global_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {ang})'
            f' (effects (font (size 0.8 0.8)) (justify {just})) (uuid "{_det_uuid(tag + spec.soc_key)}"))'
        )

    def llabel(name: str, x: float, y: float, ang: int, tag: str) -> str:
        just = "left" if ang == 0 else "right"
        return (
            f'  (label "{name}" (at {x:.2f} {y:.2f} {ang})'
            f' (effects (font (size 0.8 0.8)) (justify {just} bottom)) (uuid "{_det_uuid(tag + spec.soc_key)}"))'
        )

    def wire(x1: float, y1: float, x2: float, y2: float, tag: str) -> str:
        return (
            f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))'
            f' (stroke (width 0.18) (type default)) (uuid "{_det_uuid(tag + spec.soc_key)}"))'
        )

    body = [
        # Functional block frames
        f'  (rectangle (start 25.4 25.4) (end 127.0 96.52) (stroke (width 0.25) (type dash)) (fill (type none)) (uuid "{_det_uuid("b1" + spec.soc_key)}"))',
        f'  (text "01. 3.3V RF REGULATOR & BULK DECOUPLING" (at 27.94 30.48 0) (effects (font (size 1.8 1.8) bold) (justify left)) (uuid "{_det_uuid("t1" + spec.soc_key)}"))',
        f'  (rectangle (start 139.7 25.4) (end 266.7 127.0) (stroke (width 0.25) (type dash)) (fill (type none)) (uuid "{_det_uuid("b2" + spec.soc_key)}"))',
        f'  (text "02. RF SoC MODULE, 32MHz XTAL & PI-MATCH" (at 142.24 30.48 0) (effects (font (size 1.8 1.8) bold) (justify left)) (uuid "{_det_uuid("t2" + spec.soc_key)}"))',
        f'  (rectangle (start 279.4 25.4) (end 393.7 127.0) (stroke (width 0.25) (type dash)) (fill (type none)) (uuid "{_det_uuid("b3" + spec.soc_key)}"))',
        f'  (text "03. SWD DEBUG, UART SAFETY BRIDGE & RF TEST" (at 281.94 30.48 0) (effects (font (size 1.8 1.8) bold) (justify left)) (uuid "{_det_uuid("t3" + spec.soc_key)}"))',

        # Power flags so 5V_IN and GND pass strict ERC power-driven checks
        sym_inst("power:PWR_FLAG", "#FLG01", "PWR_FLAG", "", 35.56, 40.64, "flg5v"),
        glabel("5V_IN", 35.56, 40.64, 180, "input", "f5vg"),
        sym_inst("power:PWR_FLAG", "#FLG02", "PWR_FLAG", "", 35.56, 50.80, "flggnd"),
        glabel("GND", 35.56, 50.80, 180, "input", "fgndg"),

        # U2: 3.3V RF Regulator (at 76.2, 55.88)
        sym_inst("rf:REG_3V3", "U2", spec.regulator_mpn.replace(" ", "_"), "Package_TO_SOT_SMD:SOT-23-5", 76.20, 55.88, "u2"),
        wire(66.04, 53.34, 58.42, 53.34, "u2w1"), glabel("5V_IN", 58.42, 53.34, 180, "input", "u2g1"),
        wire(66.04, 55.88, 58.42, 55.88, "u2w2"), glabel("5V_IN", 58.42, 55.88, 180, "input", "u2g2"),
        wire(66.04, 58.42, 58.42, 58.42, "u2w3"), glabel("GND", 58.42, 58.42, 180, "input", "u2g3"),
        wire(86.36, 53.34, 93.98, 53.34, "u2w4"), glabel("3V3_RF", 93.98, 53.34, 0, "bidirectional", "u2g4"),

        # Bulk & Bypass capacitors
        sym_inst("rf:PASSIVE_2P", "C_IN", "10uF_16V", "Capacitor_SMD:C_0805_2012Metric", 76.20, 71.12, "cin"),
        wire(71.12, 71.12, 63.50, 71.12, "cinw1"), glabel("5V_IN", 63.50, 71.12, 180, "input", "cing1"),
        wire(81.28, 71.12, 88.90, 71.12, "cinw2"), glabel("GND", 88.90, 71.12, 0, "input", "cing2"),

        sym_inst("rf:PASSIVE_2P", "C_BULK", f"{spec.c_bulk_uf:.0f}uF_10V", "Capacitor_SMD:C_0805_2012Metric", 76.20, 81.28, "cblk"),
        wire(71.12, 81.28, 63.50, 81.28, "cblkw1"), glabel("3V3_RF", 63.50, 81.28, 180, "bidirectional", "cblkg1"),
        wire(81.28, 81.28, 88.90, 81.28, "cblkw2"), glabel("GND", 88.90, 81.28, 0, "input", "cblkg2"),

        # U1: RF Module (at 203.2, 63.5)
        sym_inst("rf:RF_MOD", "U1", spec.module_mpn.replace(" ", "_"), "RF_Module:Raytac_MDBT50Q", 203.20, 63.50, "u1"),
        wire(187.96, 53.34, 177.80, 53.34, "u1w1"), glabel("3V3_RF", 177.80, 53.34, 180, "bidirectional", "u1g1"),
        wire(187.96, 55.88, 177.80, 55.88, "u1w2"), glabel("GND", 177.80, 55.88, 180, "input", "u1g2"),
        wire(187.96, 60.96, 177.80, 60.96, "u1w3"), llabel("XTAL_IN", 177.80, 60.96, 180, "u1l3"),
        wire(187.96, 63.50, 177.80, 63.50, "u1w4"), llabel("XTAL_OUT", 177.80, 63.50, 180, "u1l4"),
        wire(187.96, 68.58, 177.80, 68.58, "u1w5"), llabel("RF_NRST", 177.80, 68.58, 180, "u1l5"),
        wire(218.44, 53.34, 228.60, 53.34, "u1w6"), llabel("UART_TX_R", 228.60, 53.34, 0, "u1l6"),
        wire(218.44, 55.88, 228.60, 55.88, "u1w7"), llabel("UART_RX_R", 228.60, 55.88, 0, "u1l7"),
        wire(218.44, 60.96, 228.60, 60.96, "u1w8"), llabel("SWDIO", 228.60, 60.96, 0, "u1l8"),
        wire(218.44, 63.50, 228.60, 63.50, "u1w9"), llabel("SWCLK", 228.60, 63.50, 0, "u1l9"),
        wire(218.44, 68.58, 228.60, 68.58, "u1w10"), llabel("RF_ANT_50", 228.60, 68.58, 0, "u1l10"),

        # Crystal Y1 & load caps + Reset pull-up + Pi-match
        sym_inst("rf:PASSIVE_2P", "Y1", "32MHz_10ppm", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", 177.80, 91.44, "y1"),
        wire(172.72, 91.44, 165.10, 91.44, "y1w1"), llabel("XTAL_IN", 165.10, 91.44, 180, "y1l1"),
        wire(182.88, 91.44, 190.50, 91.44, "y1w2"), llabel("XTAL_OUT", 190.50, 91.44, 0, "y1l2"),
        sym_inst("rf:PASSIVE_2P", "C_X1", f"{spec.crystal_32m_c1_c2_pf:.1f}pF_C0G", "Capacitor_SMD:C_0402_1005Metric", 177.80, 101.60, "cx1"),
        wire(172.72, 101.60, 165.10, 101.60, "cx1w1"), llabel("XTAL_IN", 165.10, 101.60, 180, "cx1l1"),
        wire(182.88, 101.60, 190.50, 101.60, "cx1w2"), glabel("GND", 190.50, 101.60, 0, "input", "cx1g2"),
        sym_inst("rf:PASSIVE_2P", "C_X2", f"{spec.crystal_32m_c1_c2_pf:.1f}pF_C0G", "Capacitor_SMD:C_0402_1005Metric", 177.80, 111.76, "cx2"),
        wire(172.72, 111.76, 165.10, 111.76, "cx2w1"), llabel("XTAL_OUT", 165.10, 111.76, 180, "cx2l1"),
        wire(182.88, 111.76, 190.50, 111.76, "cx2w2"), glabel("GND", 190.50, 111.76, 0, "input", "cx2g2"),

        sym_inst("rf:PASSIVE_2P", "R_RST", "10k", "Resistor_SMD:R_0402_1005Metric", 228.60, 91.44, "rrst"),
        wire(223.52, 91.44, 215.90, 91.44, "rrstw1"), glabel("3V3_RF", 215.90, 91.44, 180, "bidirectional", "rrstg1"),
        wire(233.68, 91.44, 241.30, 91.44, "rrstw2"), llabel("RF_NRST", 241.30, 91.44, 0, "rrstl2"),
        sym_inst("rf:PASSIVE_2P", "FL_RF", "2.4GHz_LPF", "Filter:Filter_Murata_LFL18", 228.60, 101.60, "flrf"),
        wire(223.52, 101.60, 215.90, 101.60, "flrfw1"), llabel("RF_ANT_50", 215.90, 101.60, 180, "flrfl1"),
        wire(233.68, 101.60, 241.30, 101.60, "flrfw2"), llabel("RF_FILT", 241.30, 101.60, 0, "flrfl2"),
        sym_inst("rf:PASSIVE_2P", "R_RF_JMP", "0R_50ohm_Jmp", "Resistor_SMD:R_0402_1005Metric", 228.60, 111.76, "rrf0"),
        wire(223.52, 111.76, 215.90, 111.76, "rrf0w1"), llabel("RF_FILT", 215.90, 111.76, 180, "rrf0l1"),
        wire(233.68, 111.76, 241.30, 111.76, "rrf0w2"), llabel("RF_PORT", 241.30, 111.76, 0, "rrf0l2"),
        sym_inst("rf:PASSIVE_2P", "J_SWF", "MM8130_SWF", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", 228.60, 121.92, "jswf"),
        wire(223.52, 121.92, 215.90, 121.92, "jswfw1"), llabel("RF_PORT", 215.90, 121.92, 180, "jswfl1"),
        wire(233.68, 121.92, 241.30, 121.92, "jswfw2"), glabel("GND", 241.30, 121.92, 0, "input", "jswfg2"),
        sym_inst("rf:PASSIVE_2P", "SH_RF", "RF_EMI_SHIELD", "RF_Shielding:Laird_BMI-S-201", 330.20, 114.30, "shrf"),
        wire(325.12, 114.30, 317.50, 114.30, "shrfw1"), glabel("GND", 317.50, 114.30, 180, "input", "shrfg1"),
        wire(335.28, 114.30, 342.90, 114.30, "shrfw2"), glabel("GND", 342.90, 114.30, 0, "input", "shrfg2"),
        sym_inst("rf:HDR_6P", "J_DTM", "DTM_UART_HDR", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", 365.76, 58.42, "jdtm"),
        wire(356.87, 53.34, 349.25, 53.34, "jdtmw1"), glabel("3V3_RF", 349.25, 53.34, 180, "bidirectional", "jdtmg1"),
        wire(356.87, 55.88, 349.25, 55.88, "jdtmw2"), llabel("UART_TX_R", 349.25, 55.88, 180, "jdtml2"),
        wire(356.87, 58.42, 349.25, 58.42, "jdtmw3"), llabel("UART_RX_R", 349.25, 58.42, 180, "jdtml3"),
        wire(356.87, 60.96, 349.25, 60.96, "jdtmw4"), llabel("RF_NRST", 349.25, 60.96, 180, "jdtml4"),
        wire(356.87, 63.50, 349.25, 63.50, "jdtmw5"), glabel("GND", 349.25, 63.50, 180, "input", "jdtmg5"),

        # J_SWD Tag-Connect & UART safety bridge series damping resistors
        sym_inst("rf:HDR_6P", "J_SWD", "TC2030_SWD", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", 330.20, 58.42, "jswd"),
        wire(321.31, 53.34, 312.42, 53.34, "jswdw1"), glabel("3V3_RF", 312.42, 53.34, 180, "bidirectional", "jswdg1"),
        wire(321.31, 55.88, 312.42, 55.88, "jswdw2"), llabel("SWDIO", 312.42, 55.88, 180, "jswdl2"),
        wire(321.31, 58.42, 312.42, 58.42, "jswdw3"), llabel("RF_NRST", 312.42, 58.42, 180, "jswdl3"),
        wire(321.31, 60.96, 312.42, 60.96, "jswdw4"), llabel("SWCLK", 312.42, 60.96, 180, "jswdl4"),
        wire(321.31, 63.50, 312.42, 63.50, "jswdw5"), glabel("GND", 312.42, 63.50, 180, "input", "jswdg5"),

        sym_inst("rf:PASSIVE_2P", "R_TX", "33R", "Resistor_SMD:R_0402_1005Metric", 330.20, 86.36, "rtx"),
        wire(325.12, 86.36, 317.50, 86.36, "rtxw1"), llabel("UART_TX_R", 317.50, 86.36, 180, "rtxl1"),
        wire(335.28, 86.36, 342.90, 86.36, "rtxw2"), glabel("HOST_UART_RX", 342.90, 86.36, 0, "bidirectional", "rtxg2"),
        sym_inst("rf:PASSIVE_2P", "R_RX", "33R", "Resistor_SMD:R_0402_1005Metric", 330.20, 96.52, "rrx"),
        wire(325.12, 96.52, 317.50, 96.52, "rrxw1"), llabel("UART_RX_R", 317.50, 96.52, 180, "rrxl1"),
        wire(335.28, 96.52, 342.90, 96.52, "rrxw2"), glabel("HOST_UART_TX", 342.90, 96.52, 0, "bidirectional", "rrxg2"),

        # Note block for RF physics
        f'  (text "RF 50-ohm CPWG: W={spec.rf_microstrip_50ohm_w_mm:.3f}mm | Keepout={spec.rf_keepout_mm:.0f}mm | LinkMargin={spec.link_margin_db:.1f}dB | Droop={spec.brownout_droop_mv:.1f}mV" (at 30.48 142.24 0) (effects (font (size 1.6 1.6)) (justify left)) (uuid "{_det_uuid("note" + spec.soc_key)}"))',
    ]

    lines = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "gait-robotics-skills/wireless_ble_circuit_and_app_designer.py")',
        '  (generator_version "10.0")',
        f'  (uuid "{rf_uid}")',
        '  (paper "A3")',
        "  (title_block",
        f'    (title "GaitExo Wireless BLE/Wi-Fi Module ({spec.soc_key.upper()})")',
        '    (date "2026-12-27")',
        '    (rev "Rev 2.0 (Real Symbols + Orthogonal Wiring)")',
        f'    (comment 1 "Profile={spec.profile} | Enc={spec.enclosure} | Ant={spec.antenna_mode}")',
        f'    (comment 2 "LinkMargin={spec.link_margin_db:.1f}dB | Droop={spec.brownout_droop_mv:.1f}mV | Keepout={spec.rf_keepout_mm:.0f}mm")',
        f'    (comment 3 "NOTE: {chip["strapping_notes"]}")',
        "  )",
        "  (lib_symbols",
        "\n".join(lib_syms),
        "  )",
        "\n".join(body),
        '  (sheet_instances (path "/" (page "1")))',
        ")",
    ]
    return "\n".join(lines) + "\n"


def _generate_gatt_profile(spec: WirelessDesignSpec) -> dict[str, Any]:
    return {
        "device_name_prefix": f"GaitExo-{spec.profile}",
        "bluetooth_spec": "Bluetooth 6.0 / 6.2 (LE Secure Connections + Channel Sounding, v6.2 375us intervals)",
        "security": {
            "pairing": "LE_Secure_Connections_MITM_NumericComparison",
            "just_works_allowed": False,
            "encrypted_bonding_required": True,
            "rpa_privacy": "Bluetooth 6.1 Randomized RPA Timing",
            "ota_signature": "ECDSA-P256 + Dual-Bank A/B Rollback (Standing-Only Interlock)",
        },
        "safety_policy": {
            "layer": "Layer-2 UX Only (Zero Raw Torque Over RF)",
            "heartbeat_timeout_ms": 1500,
            "disconnect_fallback": "SAFE_HOLD_STANCE" if spec.sci_safe_hold else "COMPLIANT_RAMP_DOWN",
            "mode_change_requires_standing": True,
            "assist_level_range_pct": [0, 100],
        },
        "services": [
            {"name": "Battery Service", "uuid": "0x180F", "characteristics": [{"name": "Battery Level", "uuid": "0x2A19", "props": ["read", "notify"]}]},
            {"name": "Device Information", "uuid": "0x180A", "characteristics": [{"name": "FW Revision", "uuid": "0x2A26", "props": ["read"]}]},
            {
                "name": "Gait Control Service",
                "uuid": "7a400001-5b1e-4c9a-9f10-000000000001",
                "characteristics": [
                    {"name": "Mode_Cmd", "uuid": "7a400002-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "auth": True},
                    {"name": "Assist_Level_Pct", "uuid": "7a400003-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "auth": True},
                    {"name": "Heartbeat_Ping", "uuid": "7a400004-5b1e-4c9a-9f10-000000000001", "props": ["write_without_response"]},
                ],
            },
            {
                "name": "Gait Telemetry Service",
                "uuid": "7a400101-5b1e-4c9a-9f10-000000000001",
                "characteristics": [
                    {"name": "Live_Telemetry_1_5Hz", "uuid": "7a400102-5b1e-4c9a-9f10-000000000001", "props": ["notify"]},
                    {"name": "Safety_Fault_Event", "uuid": "7a400103-5b1e-4c9a-9f10-000000000001", "props": ["indicate"]},
                ],
            },
            {
                "name": "Signed OTA Service",
                "uuid": "7a400201-5b1e-4c9a-9f10-000000000001",
                "characteristics": [
                    {"name": "Signed_FW_Image", "uuid": "7a400202-5b1e-4c9a-9f10-000000000001", "props": ["write_with_response"], "auth": True},
                ],
            },
        ],
    }


def _generate_c99_bridge_header(spec: WirelessDesignSpec) -> str:
    sci_flag = 1 if spec.sci_safe_hold else 0
    return f"""#ifndef GAIT_WIRELESS_SAFETY_BRIDGE_H
#define GAIT_WIRELESS_SAFETY_BRIDGE_H

/* Auto-generated zero-heap C99 safety bridge between wireless SoC ({spec.soc_key.upper()})
 * and real-time gait controller MCU (STM32G474 / C2000).
 * Profile: {spec.profile} | SCI safe-hold on BLE disconnect: {sci_flag}
 * Pure Layer-2 boundary: NO raw torque commands allowed over BLE/Wi-Fi.
 */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {{
#endif

#define GAIT_BLE_SYNC0            0xA5U
#define GAIT_BLE_SYNC1            0x5AU
#define GAIT_BLE_MAX_ASSIST_PCT   100U
#define GAIT_BLE_HB_TIMEOUT_MS    1500U
#define GAIT_BLE_SCI_SAFE_HOLD    {sci_flag}U

typedef enum {{
    GAIT_MODE_STAND        = 0U,
    GAIT_MODE_LEVEL_WALK   = 1U,
    GAIT_MODE_STAIR_ASCENT = 2U,
    GAIT_MODE_STAIR_DESC   = 3U,
    GAIT_MODE_EXERCISE     = 4U,
    GAIT_MODE_SAFE_HOLD    = 5U
}} gait_ble_mode_t;

typedef struct {{
    uint8_t  sync0;
    uint8_t  sync1;
    uint8_t  seq;
    uint8_t  mode_req;
    uint8_t  assist_pct;
    uint8_t  reserved;
    uint16_t crc16_ccitt;
}} gait_ble_frame_t;

typedef struct {{
    gait_ble_mode_t active_mode;
    uint8_t         assist_pct;
    uint32_t        last_hb_ms;
    uint8_t         last_seq;
    uint8_t         link_alive;
}} gait_ble_bridge_state_t;

static inline uint16_t gait_ble_crc16_ccitt(const uint8_t *data, uint32_t len) {{
    uint16_t crc = 0xFFFFU;
    uint32_t i = 0U;
    for (i = 0U; i < len; ++i) {{
        uint8_t b = 0U;
        crc ^= (uint16_t)((uint16_t)data[i] << 8U);
        for (b = 0U; b < 8U; ++b) {{
            if ((crc & 0x8000U) != 0U) {{
                crc = (uint16_t)((crc << 1U) ^ 0x1021U);
            }} else {{
                crc = (uint16_t)(crc << 1U);
            }}
        }}
    }}
    return crc;
}}

static inline int gait_ble_apply_frame(
    gait_ble_bridge_state_t *st,
    const gait_ble_frame_t  *fr,
    uint32_t                 now_ms,
    uint8_t                  is_standing,
    uint8_t                  estop_active
) {{
    uint8_t payload[6];
    uint16_t calc_crc = 0U;
    uint8_t clamped_assist = 0U;

    if (st == (gait_ble_bridge_state_t *)0 || fr == (const gait_ble_frame_t *)0) {{
        return -1;
    }}
    if (estop_active != 0U) {{
        /* Hardware E-Stop overrides every wireless command immediately. */
        st->assist_pct = 0U;
        st->active_mode = GAIT_MODE_SAFE_HOLD;
        return -2;
    }}
    if (fr->sync0 != GAIT_BLE_SYNC0 || fr->sync1 != GAIT_BLE_SYNC1) {{
        return -3;
    }}
    payload[0] = fr->sync0;
    payload[1] = fr->sync1;
    payload[2] = fr->seq;
    payload[3] = fr->mode_req;
    payload[4] = fr->assist_pct;
    payload[5] = fr->reserved;
    calc_crc = gait_ble_crc16_ccitt(payload, 6U);
    if (calc_crc != fr->crc16_ccitt) {{
        return -4;
    }}

    clamped_assist = (fr->assist_pct > GAIT_BLE_MAX_ASSIST_PCT) ? GAIT_BLE_MAX_ASSIST_PCT : fr->assist_pct;
    st->assist_pct = clamped_assist;
    st->last_hb_ms = now_ms;
    st->last_seq = fr->seq;
    st->link_alive = 1U;

    /* Standing-only interlock before transitioning between gait modes. */
    if (fr->mode_req == (uint8_t)GAIT_MODE_SAFE_HOLD) {{
        /* Safe-hold may ALWAYS be commanded immediately, even mid-walk. */
        st->active_mode = GAIT_MODE_SAFE_HOLD;
    }} else if (fr->mode_req <= (uint8_t)GAIT_MODE_EXERCISE) {{
        if (is_standing != 0U || fr->mode_req == (uint8_t)st->active_mode) {{
            st->active_mode = (gait_ble_mode_t)fr->mode_req;
        }}
    }}
    return 0;
}}

static inline void gait_ble_watchdog_tick(gait_ble_bridge_state_t *st, uint32_t now_ms) {{
    if (st == (gait_ble_bridge_state_t *)0) {{
        return;
    }}
    if ((uint32_t)(now_ms - st->last_hb_ms) > GAIT_BLE_HB_TIMEOUT_MS) {{
        st->link_alive = 0U;
#if GAIT_BLE_SCI_SAFE_HOLD
        /* Complete-SCI: NEVER drop to zero torque mid-stance; hold safe stance! */
        st->active_mode = GAIT_MODE_SAFE_HOLD;
#else
        /* Incomplete / daily wearable: soft ramp-down toward compliant standby. */
        if (st->assist_pct > 2U) {{
            st->assist_pct = (uint8_t)(st->assist_pct - 2U);
        }} else {{
            st->assist_pct = 0U;
            st->active_mode = GAIT_MODE_STAND;
        }}
#endif
    }}
}}

#ifdef __cplusplus
}}
#endif

#endif /* GAIT_WIRELESS_SAFETY_BRIDGE_H */
"""


def _generate_bom_rows(spec: WirelessDesignSpec) -> list[dict[str, str]]:
    rows = [
        {"Ref": "U1", "Qty": "1", "Part": spec.module_mpn, "Role": "Wireless SoC Module (Pre-certified)"},
        {"Ref": "U2", "Qty": "1", "Part": spec.regulator_mpn, "Role": f"3.3V Rail ({spec.regulator_rated_ma:.0f} mA)"},
        {"Ref": "C_BULK", "Qty": "1", "Part": f"{spec.c_bulk_uf:.0f}uF 10V X5R/Polymer (low ESR)", "Role": "TX Burst Brownout Decoupling"},
        {"Ref": "C1,C2", "Qty": "2", "Part": f"{spec.crystal_32m_c1_c2_pf:.1f}pF C0G 5%", "Role": "32 MHz Crystal Load Caps (if bare SoC)"},
        {"Ref": "C3,C4", "Qty": "2", "Part": f"{spec.crystal_32k_c1_c2_pf:.1f}pF C0G 5%", "Role": "32.768 kHz RTC Load Caps"},
        {"Ref": "MATCH", "Qty": "3", "Part": "C-L-C 0402 RF Pi-Match (DNP/Tune)", "Role": "50 ohm Antenna Tuning"},
        {"Ref": "D_ESD", "Qty": "2", "Part": "USBLC6-2SC6 / PESD5V0", "Role": "USB/SWD/Button ESD Protection"},
        {"Ref": "FL_RF", "Qty": "1", "Part": spec.harmonic_filter_mpn, "Role": f"Suppress {spec.rf_harmonic_2nd_ghz:.1f}/{spec.rf_harmonic_3rd_ghz:.1f} GHz Harmonics"},
        {"Ref": "J_SWF", "Qty": "1", "Part": "Murata MM8130-2600 (SWF)", "Role": "Conducted RF Lab Test Port (KC/FCC/RED)"},
        {"Ref": "R_RF_JMP", "Qty": "1", "Part": "0 ohm 0402 Jumper", "Role": "Select Antenna vs J_SWF Conducted Test"},
        {"Ref": "J_DTM", "Qty": "1", "Part": "4-pin 1.27mm UART Header", "Role": "Bluetooth DTM / ESP32 RF Test Mode"},
        {"Ref": "SH_RF", "Qty": "1", "Part": "Grounded Tin-Nickel RF Shield Can", "Role": "EMI Containment Around RF Front-End"},
    ]
    if spec.antenna_mode == "ufl_external":
        rows.append({"Ref": "J_ANT", "Qty": "1", "Part": "U.FL/IPEX + RP-SMA (FCC 15.203, 2 dBi)", "Role": "Metal/CFRP Enclosure Bypass"})
    return rows


def export_wireless_package(spec: WirelessDesignSpec, out_dir: str | Path) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    spec_p = out / "wireless_circuit_spec.json"
    spec_p.write_text(json.dumps(asdict(spec), indent=2), encoding="utf-8")
    written.append(spec_p)

    sch_p = out / "wireless_ble_module.kicad_sch"
    sch_p.write_text(_generate_kicad_sch(spec), encoding="utf-8")
    written.append(sch_p)

    bom_p = out / "wireless_bom.csv"
    with bom_p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["Ref", "Qty", "Part", "Role"])
        w.writeheader()
        w.writerows(_generate_bom_rows(spec))
    written.append(bom_p)

    gatt_p = out / "ble_gatt_profile.json"
    gatt_p.write_text(json.dumps(_generate_gatt_profile(spec), indent=2), encoding="utf-8")
    written.append(gatt_p)

    hdr_p = out / "wireless_safety_bridge.h"
    hdr_p.write_text(_generate_c99_bridge_header(spec), encoding="utf-8")
    written.append(hdr_p)

    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="BLE/Wi-Fi wireless hardware, RF layout & mobile-control safety designer")
    ap.add_argument("--demo", action="store_true", help="Print comparison of BLE-only nRF vs Wi-Fi ESP32 configurations")
    ap.add_argument("--profile", choices=sorted(ROBOT_PROFILES.keys()), default="complete_sci_12dof")
    ap.add_argument("--soc", choices=["auto", *sorted(SOC_CATALOG.keys())], default="auto")
    ap.add_argument("--wifi", action="store_true", help="Require Wi-Fi connectivity (selects ESP32-S3/C6 when soc=auto)")
    ap.add_argument("--enclosure", choices=["pc_abs", "aluminum", "cfrp"], default=None)
    ap.add_argument("--antenna", choices=["auto", "pcb_module", "ufl_external"], default="auto")
    ap.add_argument("--regulator-ma", type=float, default=None, help="Override 3.3V regulator rated current (mA)")
    ap.add_argument("--body-sep-mm", type=float, default=15.0, help="Antenna-to-skin separation in mm for SAR check")
    ap.add_argument("--antenna-gain-dbi", type=float, default=None, help="Override antenna gain in dBi")
    ap.add_argument("--connector-type", choices=["auto", "integrated_pcb", "ufl_internal", "rp_sma", "sma_standard"], default="auto")
    ap.add_argument("--tx-dbm", type=float, default=None, help="Override TX power in dBm for SAR check")
    ap.add_argument("--out-dir", type=str, default=None, help="Export 5 artifacts to directory")
    args = ap.parse_args()

    if args.demo:
        demos = [
            ("Lightweight Daily BLE", compute_wireless_design("lightweight_hip_qdd", soc="auto", wifi=False)),
            ("Clinical 12-DOF SCI BLE (Al)", compute_wireless_design("complete_sci_12dof", soc="auto", wifi=False)),
            ("Clinical 12-DOF SCI Wi-Fi+BLE (Al)", compute_wireless_design("complete_sci_12dof", soc="auto", wifi=True)),
        ]
        for title, sp in demos:
            print(
                f"[{title}] {sp.module_mpn} | burst={sp.burst_peak_ma:.0f}mA reg={sp.regulator_rated_ma:.0f}mA "
                f"droop={sp.brownout_droop_mv:.1f}mV | ant={sp.antenna_mode} margin={sp.link_margin_db:.1f}dB "
                f"| W50={sp.rf_microstrip_50ohm_w_mm:.3f}mm fence<={sp.rf_via_fence_enforced_mm}mm | ok={sp.all_checks_ok}"
            )
        return

    spec = compute_wireless_design(
        profile=args.profile,
        soc=args.soc,
        wifi=args.wifi,
        enclosure=args.enclosure,
        antenna=args.antenna,
        regulator_ma=args.regulator_ma,
        body_separation_mm=args.body_sep_mm,
        antenna_gain_dbi=args.antenna_gain_dbi,
        connector_type=args.connector_type,
        tx_power_override_dbm=args.tx_dbm,
    )
    print(json.dumps(asdict(spec), indent=2))
    if args.out_dir:
        paths = export_wireless_package(spec, args.out_dir)
        print(f"Exported {len(paths)} files to {args.out_dir}")


if __name__ == "__main__":
    main()
