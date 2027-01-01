#!/usr/bin/env python3
"""Bearing Life (ISO 281/THK), Custom Motor Blueprint & COTS Motor/Driver Compatibility Engine.

Pure Python 3 standard library only — zero external dependencies.

Exports 4 artifacts with --out-dir:
  1. bearing_motor_compat_report.json
  2. motor_exploded_assembly.svg
  3. MOTOR_FABRICATION_AND_ASSEMBLY_SOP.md
  4. cots_motor_driver_compatibility.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

BEARING_CATALOG: dict[str, dict[str, Any]] = {
    "THK_RU42": {"type": "crossed_roller", "id_mm": 20.0, "od_mm": 70.0, "dp_mm": 42.5, "c_n": 7350.0, "c0_n": 8350.0, "p": 10.0 / 3.0, "x": 1.0, "y": 0.45},
    "THK_RU66": {"type": "crossed_roller", "id_mm": 35.0, "od_mm": 95.0, "dp_mm": 66.0, "c_n": 17500.0, "c0_n": 22300.0, "p": 10.0 / 3.0, "x": 1.0, "y": 0.45},
    "THK_RB7013": {"type": "crossed_roller", "id_mm": 70.0, "od_mm": 100.0, "dp_mm": 85.0, "c_n": 23100.0, "c0_n": 34300.0, "p": 10.0 / 3.0, "x": 1.0, "y": 0.45},
    "BALL_6806_2RS": {"type": "deep_groove_ball", "id_mm": 30.0, "od_mm": 42.0, "dp_mm": 36.0, "c_n": 4500.0, "c0_n": 3600.0, "p": 3.0, "x": 0.56, "y": 1.4},
}

COTS_MOTORS: dict[str, dict[str, Any]] = {
    "tmotor_ak80_9": {
        "name": "T-Motor / CubeMars AK80-9", "type": "integrated_qdd", "hollow_shaft": False,
        "has_integrated_driver": True, "gear_ratio": 9.0, "mass_g": 485.0, "od_mm": 98.0,
        "cont_torque_nm": 9.0, "peak_torque_nm": 18.0, "v_nom_v": 48.0, "i_peak_a": 24.0,
        "l_ph_uh": 120.0, "pole_pairs": 21, "max_rpm": 500.0, "default_encoder": "SPI",
    },
    "cubemars_ri70": {
        "name": "CubeMars RI70 KV95", "type": "frameless_kit", "hollow_shaft": True,
        "has_integrated_driver": False, "gear_ratio": 1.0, "mass_g": 270.0, "od_mm": 76.0,
        "cont_torque_nm": 0.94, "peak_torque_nm": 2.68, "v_nom_v": 48.0, "i_peak_a": 25.0,
        "l_ph_uh": 65.0, "pole_pairs": 14, "max_rpm": 4000.0, "default_encoder": "BiSS-C",
    },
    "cubemars_ri80": {
        "name": "CubeMars RI80 V2.0 KV75", "type": "frameless_kit", "hollow_shaft": True,
        "has_integrated_driver": False, "gear_ratio": 1.0, "mass_g": 411.0, "od_mm": 85.0,
        "cont_torque_nm": 1.50, "peak_torque_nm": 4.10, "v_nom_v": 48.0, "i_peak_a": 32.0,
        "l_ph_uh": 55.0, "pole_pairs": 14, "max_rpm": 3500.0, "default_encoder": "BiSS-C",
    },
    "maxon_ec90_flat_260w": {
        "name": "Maxon EC 90 flat (260W)", "type": "pancake_outrunner", "hollow_shaft": False,
        "has_integrated_driver": False, "gear_ratio": 1.0, "mass_g": 648.0, "od_mm": 90.0,
        "cont_torque_nm": 1.00, "peak_torque_nm": 3.20, "v_nom_v": 48.0, "i_peak_a": 22.0,
        "l_ph_uh": 180.0, "pole_pairs": 11, "max_rpm": 3200.0, "default_encoder": "SSI",
    },
    "tq_ilm_70x18": {
        "name": "TQ-RoboDrive ILM 70x18", "type": "frameless_kit", "hollow_shaft": True,
        "has_integrated_driver": False, "gear_ratio": 1.0, "mass_g": 290.0, "od_mm": 70.0,
        "cont_torque_nm": 1.30, "peak_torque_nm": 3.90, "v_nom_v": 48.0, "i_peak_a": 35.0,
        "l_ph_uh": 45.0, "pole_pairs": 10, "max_rpm": 5000.0, "default_encoder": "BiSS-C",
    },
    "kollmorgen_tbm2g_085": {
        "name": "Kollmorgen TBM2G-085", "type": "frameless_kit", "hollow_shaft": True,
        "has_integrated_driver": False, "gear_ratio": 1.0, "mass_g": 520.0, "od_mm": 85.0,
        "cont_torque_nm": 2.20, "peak_torque_nm": 6.20, "v_nom_v": 48.0, "i_peak_a": 38.0,
        "l_ph_uh": 120.0, "pole_pairs": 10, "max_rpm": 4000.0, "default_encoder": "BiSS-C",
    },
}

COTS_DRIVERS: dict[str, dict[str, Any]] = {
    "elmo_gold_twitter": {
        "name": "Elmo Gold Twitter", "v_max_v": 80.0, "i_peak_a": 60.0, "f_sw_max_khz": 60.0,
        "max_erpm": 250000.0, "encoders": ["BiSS-C", "SSI", "EnDat", "Incremental"],
        "buses": ["EtherCAT", "CANopen"], "hw_sto": True, "sto_sil3": True, "holding_brake": True,
    },
    "maxon_epos4": {
        "name": "Maxon EPOS4", "v_max_v": 70.0, "i_peak_a": 50.0, "f_sw_max_khz": 50.0,
        "max_erpm": 180000.0, "encoders": ["BiSS-C", "SSI", "EnDat", "Hall"],
        "buses": ["EtherCAT", "CANopen"], "hw_sto": True, "sto_sil3": True, "holding_brake": True,
    },
    "odrive_pro": {
        "name": "ODrive Pro", "v_max_v": 60.0, "i_peak_a": 80.0, "f_sw_max_khz": 48.0,
        "max_erpm": 120000.0, "encoders": ["BiSS-C", "SPI", "SSI", "Incremental"],
        "buses": ["CAN-FD", "USB"], "hw_sto": True, "sto_sil3": False, "holding_brake": False,
    },
    "mjbots_moteus": {
        "name": "mjbots moteus", "v_max_v": 54.0, "i_peak_a": 100.0, "f_sw_max_khz": 40.0,
        "max_erpm": 100000.0, "encoders": ["BiSS-C", "SPI"],
        "buses": ["CAN-FD"], "hw_sto": False, "sto_sil3": False, "holding_brake": False,
    },
    "vesc_6": {
        "name": "VESC 6", "v_max_v": 60.0, "i_peak_a": 100.0, "f_sw_max_khz": 40.0,
        "max_erpm": 150000.0, "encoders": ["SPI", "SSI", "Hall"],
        "buses": ["CAN-FD", "CAN"], "hw_sto": False, "sto_sil3": False, "holding_brake": False,
    },
    "custom_stm32g474_drv8353": {
        "name": "Custom STM32G474 + DRV8353RS", "v_max_v": 85.0, "i_peak_a": 60.0, "f_sw_max_khz": 80.0,
        "max_erpm": 200000.0, "encoders": ["BiSS-C", "SPI", "SSI"],
        "buses": ["EtherCAT", "CAN-FD"], "hw_sto": True, "sto_sil3": False, "holding_brake": True,
    },
}


def analyze_bearing_life(
    bearing_key: str,
    f_radial_n: float = 1000.0,
    f_axial_n: float = 400.0,
    moment_nm: float = 120.0,
    osc_deg: float = 60.0,
    cycles_per_min: float = 55.0,
    fw_shock: float = 1.5,
) -> dict[str, Any]:
    if bearing_key not in BEARING_CATALOG:
        raise ValueError(f"Unknown bearing: {bearing_key}")
    b = BEARING_CATALOG[bearing_key]
    dp_m = b["dp_mm"] * 1e-3
    fr_eq_moment = (2.0 * moment_nm) / dp_m
    pc_n = fw_shock * (b["x"] * (f_radial_n + fr_eq_moment) + b["y"] * f_axial_n)
    p0_n = f_radial_n + fr_eq_moment + 0.44 * f_axial_n
    l10_mrev = (b["c_n"] / max(pc_n, 1e-6)) ** b["p"]
    eq_rpm = cycles_per_min * (2.0 * osc_deg / 360.0)
    l10_hours = (l10_mrev * 1e6) / max(60.0 * eq_rpm, 1e-6)
    s0 = b["c0_n"] / max(p0_n, 1e-6)

    moment_unsupported = (b["type"] == "deep_groove_ball" and moment_nm > 15.0)
    ok = (s0 >= 2.5 and l10_hours >= 5000.0 and not moment_unsupported)
    return {
        "bearing": bearing_key,
        "type": b["type"],
        "dp_mm": b["dp_mm"],
        "fr_eq_from_moment_n": round(fr_eq_moment, 1),
        "pc_n": round(pc_n, 1),
        "p0_n": round(p0_n, 1),
        "l10_mrev": round(l10_mrev, 2),
        "l10_hours": round(l10_hours, 1),
        "static_s0": round(s0, 2),
        "single_bearing_moment_warning": moment_unsupported,
        "ok": ok,
    }


def recommend_cots_motors(
    required_joint_torque_nm: float = 35.0,
    gear_ratio: float = 10.0,
    require_hollow_shaft: bool = True,
    max_motor_mass_g: float = 600.0,
) -> list[dict[str, Any]]:
    picks: list[dict[str, Any]] = []
    for key, m in COTS_MOTORS.items():
        if require_hollow_shaft and not m["hollow_shaft"]:
            continue
        if m["mass_g"] > max_motor_mass_g:
            continue
        eff_ratio = m["gear_ratio"] if m["has_integrated_driver"] else gear_ratio
        joint_pk = m["peak_torque_nm"] * eff_ratio * 0.88
        if joint_pk >= required_joint_torque_nm:
            picks.append({"key": key, "name": m["name"], "mass_g": m["mass_g"],
                          "est_joint_peak_nm": round(joint_pk, 1), "hollow_shaft": m["hollow_shaft"],
                          "has_integrated_driver": m["has_integrated_driver"]})
    return sorted(picks, key=lambda x: x["mass_g"])


def check_motor_driver_compatibility(
    motor_key: str,
    driver_key: str,
    v_bus_v: float = 48.0,
    f_sw_khz: float = 40.0,
    clinical_sci: bool = True,
    required_bus: str = "EtherCAT",
    required_encoder: str = "BiSS-C",
) -> dict[str, Any]:
    if motor_key not in COTS_MOTORS:
        raise ValueError(f"Unknown motor: {motor_key}")
    if driver_key not in COTS_DRIVERS:
        raise ValueError(f"Unknown driver: {driver_key}")
    m = COTS_MOTORS[motor_key]
    d = COTS_DRIVERS[driver_key]

    reasons: list[str] = []
    # Gate 1: Integrated driver conflict
    g_no_double_drv = not m["has_integrated_driver"]
    if not g_no_double_drv:
        reasons.append("INTEGRATED_DRIVER_CONFLICT: Do not connect an external FOC driver to an integrated actuator.")
    # Gate 2: Voltage margin
    g_volt = d["v_max_v"] >= 1.25 * v_bus_v
    if not g_volt:
        reasons.append(f"VOLTAGE_MARGIN: driver v_max={d['v_max_v']}V < 1.25*{v_bus_v}V.")
    # Gate 3: Current margin
    g_curr = d["i_peak_a"] >= m["i_peak_a"]
    if not g_curr:
        reasons.append(f"CURRENT_LIMIT: driver i_peak={d['i_peak_a']}A < motor i_peak={m['i_peak_a']}A.")
    # Gate 4: PWM current ripple <= 25% of peak current
    f_eff_khz = min(f_sw_khz, d["f_sw_max_khz"])
    delta_i_pp = v_bus_v / max(4.0 * (m["l_ph_uh"] * 1e-6) * (f_eff_khz * 1e3), 1e-9)
    ripple_pct = (delta_i_pp / max(m["i_peak_a"], 1e-6)) * 100.0
    g_ripple = ripple_pct <= 25.0
    if not g_ripple:
        reasons.append(f"PWM_RIPPLE: {ripple_pct:.1f}% > 25% at {f_eff_khz:.0f} kHz (L={m['l_ph_uh']}uH).")
    # Gate 5: eRPM headroom
    erpm = m["pole_pairs"] * m["max_rpm"]
    g_erpm = d["max_erpm"] >= erpm
    if not g_erpm:
        reasons.append(f"ERPM_LIMIT: {erpm:.0f} > {d['max_erpm']:.0f}.")
    # Gate 6: Encoder protocol
    g_enc = required_encoder in d["encoders"]
    if not g_enc:
        reasons.append(f"ENCODER_MISMATCH: {required_encoder} not supported by {d['name']}.")
    # Gate 7: Fieldbus protocol
    g_bus = required_bus in d["buses"]
    if not g_bus:
        reasons.append(f"BUS_MISMATCH: {required_bus} not supported by {d['name']}.")
    # Gate 8: Clinical SCI hardware STO
    g_sto = (d["hw_sto"] if clinical_sci else True)
    if not g_sto:
        reasons.append("CLINICAL_STO_MISSING: clinical/complete_sci requires hardware STO.")

    compatible = all([g_no_double_drv, g_volt, g_curr, g_ripple, g_erpm, g_enc, g_bus, g_sto])
    return {
        "motor": motor_key,
        "driver": driver_key,
        "f_sw_effective_khz": f_eff_khz,
        "pwm_ripple_pct": round(ripple_pct, 1),
        "erpm": round(erpm, 0),
        "gates": {
            "no_double_driver": g_no_double_drv,
            "voltage_margin": g_volt,
            "current_margin": g_curr,
            "pwm_ripple_ok": g_ripple,
            "erpm_ok": g_erpm,
            "encoder_ok": g_enc,
            "bus_ok": g_bus,
            "clinical_sto_ok": g_sto,
        },
        "compatible": compatible,
        "reasons": reasons,
    }


def _exploded_motor_svg() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 340" width="920" height="340">
  <rect width="920" height="340" fill="#ffffff" />
  <text x="460" y="28" text-anchor="middle" font-family="sans-serif" font-size="16" font-weight="bold" fill="#0f172a">
    Hollow-Shaft QDD BLDC Motor — Exploded Assembly &amp; Non-Magnetic Shim Blueprint
  </text>
  <line x1="60" y1="175" x2="860" y2="175" stroke="#64748b" stroke-dasharray="6,4" stroke-width="1.5" />
  <rect x="90" y="105" width="70" height="140" rx="6" fill="#cbd5e1" stroke="#334155" stroke-width="2" />
  <text x="125" y="275" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">1. Housing Endcap</text>
  <rect x="195" y="95" width="44" height="160" rx="4" fill="#93c5fd" stroke="#1e3a8a" stroke-width="2" />
  <text x="217" y="275" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">2. THK RU Bearing</text>
  <rect x="275" y="85" width="110" height="180" rx="4" fill="#fdba74" stroke="#9a3412" stroke-width="2" />
  <text x="330" y="282" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">3. Stator + FSCW</text>
  <text x="330" y="297" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#64748b">(Nomex + VPI + NTC)</text>
  <rect x="415" y="98" width="14" height="154" fill="#facc15" stroke="#854d0e" stroke-width="1.5" />
  <text x="422" y="78" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="bold" fill="#854d0e">Non-Mag Shim</text>
  <text x="422" y="91" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#854d0e">(0.5-0.8 mm)</text>
  <rect x="460" y="102" width="96" height="146" rx="4" fill="#fca5a5" stroke="#7f1d1d" stroke-width="2" />
  <text x="508" y="275" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">4. Rotor + N45UH</text>
  <rect x="595" y="140" width="90" height="70" rx="4" fill="#e2e8f0" stroke="#334155" stroke-width="2" />
  <text x="640" y="232" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">5. Hollow Shaft</text>
  <rect x="720" y="110" width="42" height="130" rx="4" fill="#86efac" stroke="#14532d" stroke-width="2" />
  <text x="741" y="262" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">6. Encoder</text>
  <rect x="790" y="105" width="54" height="140" rx="4" fill="#c4b5fd" stroke="#4c1d95" stroke-width="2" />
  <text x="817" y="265" text-anchor="middle" font-family="sans-serif" font-size="11" fill="#0f172a">7. 24V Brake</text>
</svg>
"""


def _sop_markdown(bearing_rep: dict[str, Any], compat_rep: dict[str, Any]) -> str:
    return f"""# Custom Hollow-Shaft BLDC/QDD Motor Fabrication & Assembly SOP

> **Safety Notice:** Strong NdFeB N45UH magnets and Hi-Pot tests pose pinch and high-voltage hazards. Use PPE, non-magnetic tooling, and insulated benches.

## Selected Reference Configuration
- **Joint Bearing:** `{bearing_rep['bearing']}` (`L10h = {bearing_rep['l10_hours']} h`, `S0 = {bearing_rep['static_s0']}`)
- **Motor / Driver Pair:** `{compat_rep['motor']}` + `{compat_rep['driver']}` (`compatible = {compat_rep['compatible']}`, `PWM ripple = {compat_rep['pwm_ripple_pct']}%`)

## Step-by-Step Assembly Sequence
1. **Stator Lamination & Slot Insulation:** Stack `NO20/M270-35A` sheets; line slots with `Nomex 410`.
2. **FSCW Winding & Thermistor:** Wind Class H copper coils; embed `NTC 10k/PT1000` into end-turns.
3. **VPI Varnish & Cure:** Vacuum-pressure impregnate stator and oven-cure per varnish datasheet.
4. **Rotor Magnet Bonding:** Clean `4140` back-iron; bond alternating `N-S-N-S` `N45UH` magnets with `DP460/EA 9460` using a non-magnetic jig.
5. **Dynamic Balance:** Balance rotor assembly to `ISO 1940 G2.5`.
6. **Bearing Press-Fit:** Press ONLY on the fitted ring (never through balls/rollers). Check smooth rotation.
7. **Non-Magnetic Airgap Shim Insertion:** Place `0.5-0.8 mm` brass/Mylar **non-magnetic feeler shims** around circumference before lowering rotor into stator; withdraw shims only after endcap bolts seat.
8. **Encoder & Holding Brake:** Mount hollow-shaft absolute encoder (`<= 0.05 mm` runout) and `24 V` spring-applied holding brake.
9. **EOL QC Gate:**
   - Phase resistance/inductance balance `<= +/-3%`
   - Back-EMF constant `K_e` and unpowered backdrive torque check
   - **Hi-Pot dielectric test:** `500-1500 VAC`, 1 min, leakage `< 1 mA` (winding to housing)
"""


def export_motor_and_bearing_package(
    out_dir: str | Path,
    bearing_key: str = "THK_RU66",
    motor_key: str = "tq_ilm_70x18",
    driver_key: str = "custom_stm32g474_drv8353",
    clinical_sci: bool = True,
) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    b_rep = analyze_bearing_life(bearing_key)
    c_rep = check_motor_driver_compatibility(
        motor_key, driver_key, f_sw_khz=80.0 if driver_key == "custom_stm32g474_drv8353" else 40.0,
        clinical_sci=clinical_sci,
    )
    matrix = [
        check_motor_driver_compatibility(mk, dk, f_sw_khz=80.0 if dk == "custom_stm32g474_drv8353" else 40.0, clinical_sci=clinical_sci)
        for mk in COTS_MOTORS for dk in COTS_DRIVERS
    ]

    p_json = out / "bearing_motor_compat_report.json"
    p_json.write_text(json.dumps({"bearing": b_rep, "selected_pair": c_rep}, indent=2), encoding="utf-8")

    p_svg = out / "motor_exploded_assembly.svg"
    p_svg.write_text(_exploded_motor_svg(), encoding="utf-8")

    p_sop = out / "MOTOR_FABRICATION_AND_ASSEMBLY_SOP.md"
    p_sop.write_text(_sop_markdown(b_rep, c_rep), encoding="utf-8")

    p_csv = out / "cots_motor_driver_compatibility.csv"
    with p_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["motor", "driver", "f_sw_effective_khz", "pwm_ripple_pct", "compatible", "reasons"])
        w.writeheader()
        for row in matrix:
            w.writerow({
                "motor": row["motor"], "driver": row["driver"],
                "f_sw_effective_khz": row["f_sw_effective_khz"],
                "pwm_ripple_pct": row["pwm_ripple_pct"],
                "compatible": row["compatible"],
                "reasons": "; ".join(row["reasons"]),
            })
    return [p_json, p_svg, p_sop, p_csv]


def main() -> None:
    ap = argparse.ArgumentParser(description="Bearing life (ISO 281/THK), motor blueprint & COTS compatibility engine")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--bearing", choices=sorted(BEARING_CATALOG.keys()), default="THK_RU66")
    ap.add_argument("--motor", choices=sorted(COTS_MOTORS.keys()), default="tq_ilm_70x18")
    ap.add_argument("--driver", choices=sorted(COTS_DRIVERS.keys()), default="custom_stm32g474_drv8353")
    ap.add_argument("--clinical-sci", action="store_true")
    ap.add_argument("--out-dir", type=str, default=None)
    args = ap.parse_args()

    if args.demo:
        print("[THK_RU66]", analyze_bearing_life("THK_RU66"))
        print("[BALL_6806_2RS]", analyze_bearing_life("BALL_6806_2RS"))
        print("[COTS Hollow Picks]", recommend_cots_motors(30.0, gear_ratio=10.0, require_hollow_shaft=True))
        print("[TQ ILM 70x18 @ 80kHz]", check_motor_driver_compatibility("tq_ilm_70x18", "custom_stm32g474_drv8353", f_sw_khz=80.0))
        print("[AK80-9 + ODrive Conflict]", check_motor_driver_compatibility("tmotor_ak80_9", "odrive_pro"))
        return

    b_rep = analyze_bearing_life(args.bearing)
    c_rep = check_motor_driver_compatibility(
        args.motor, args.driver,
        f_sw_khz=80.0 if args.driver == "custom_stm32g474_drv8353" else 40.0,
        clinical_sci=args.clinical_sci,
    )
    print(json.dumps({"bearing": b_rep, "selected_pair": c_rep}, indent=2))
    if args.out_dir:
        paths = export_motor_and_bearing_package(args.out_dir, args.bearing, args.motor, args.driver, args.clinical_sci)
        print(f"Exported {len(paths)} files to {args.out_dir}")


if __name__ == "__main__":
    main()
