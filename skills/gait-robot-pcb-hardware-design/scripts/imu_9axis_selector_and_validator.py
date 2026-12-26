#!/usr/bin/env python3
"""Pure-stdlib 9-axis IMU + Magnetometer datasheet catalog, selector, and circuit validator.

Verifies exact datasheet pin counts, core voltage limits (e.g., BMM350 VDD 1.72-1.98 V ONLY),
mandatory external capacitors (e.g., BMM350 CRST 2.2 uF, ICM-42688-P VDD 2.2 uF + 0.1 uF,
LIS3MDL C1 100-220 nF), I2C pull-ups, and magnetic keepout rules.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

IMU_9AXIS_CATALOG: Dict[str, Dict[str, Any]] = {
    "icm42688p_bmm350": {
        "name": "TDK ICM-42688-P + Bosch BMM350",
        "imu_mpn": "ICM-42688-P",
        "imu_pkg": "LGA-14",
        "imu_pins": 14,
        "imu_vdd_range_v": [1.71, 3.60],
        "imu_required_caps_uf": {"VDD_BULK": 2.2, "VDD_BYP": 0.1, "VDDIO": 0.01},
        "mag_mpn": "BMM350",
        "mag_pkg": "WLCSP-9",
        "mag_pins": 9,
        "mag_vdd_range_v": [1.72, 1.98],  # STRICT 1.8 V core! 3.3 V destroys it!
        "mag_vddio_range_v": [1.72, 3.60],
        "mag_required_caps_uf": {"CRST": 2.2, "VDD": 0.1, "VDDIO": 0.1},
        "mag_requires_ldo_1v8": True,
        "mag_requires_bypass_gnd": True,
        "mag_field_shock_recovery": True,
        "mag_odr_max_hz": 400,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 18.0,
        "needs_wlcsp_assembly": True,
        "vibration_grade": "high",
        "power_ua": 1080,
        "edge_mlc": False,
        "onboard_fusion": False,
        "deprecated": False,
        "best_for": ["lightweight_hip", "wearable", "custom_ekf"],
    },
    "icm45686_bmm350": {
        "name": "TDK ICM-45686 + Bosch BMM350",
        "imu_mpn": "ICM-45686",
        "imu_pkg": "LGA-14",
        "imu_pins": 14,
        "imu_vdd_range_v": [1.71, 3.60],
        "imu_required_caps_uf": {"VDD_BULK": 2.2, "VDD_BYP": 0.1, "VDDIO": 0.01},
        "mag_mpn": "BMM350",
        "mag_pkg": "WLCSP-9",
        "mag_pins": 9,
        "mag_vdd_range_v": [1.72, 1.98],
        "mag_vddio_range_v": [1.72, 3.60],
        "mag_required_caps_uf": {"CRST": 2.2, "VDD": 0.1, "VDDIO": 0.1},
        "mag_requires_ldo_1v8": True,
        "mag_requires_bypass_gnd": True,
        "mag_field_shock_recovery": True,
        "mag_odr_max_hz": 400,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 18.0,
        "needs_wlcsp_assembly": True,
        "vibration_grade": "ultra_high",
        "power_ua": 1050,
        "edge_mlc": False,
        "onboard_fusion": False,
        "deprecated": False,
        "best_for": ["high_vibration", "running_exo", "qdd_impact"],
    },
    "icm42688p_mmc5983ma": {
        "name": "TDK ICM-42688-P + MEMSIC MMC5983MA",
        "imu_mpn": "ICM-42688-P",
        "imu_pkg": "LGA-14",
        "imu_pins": 14,
        "imu_vdd_range_v": [1.71, 3.60],
        "imu_required_caps_uf": {"VDD_BULK": 2.2, "VDD_BYP": 0.1, "VDDIO": 0.01},
        "mag_mpn": "MMC5983MA",
        "mag_pkg": "LGA-16",
        "mag_pins": 16,
        "mag_vdd_range_v": [2.80, 3.60],
        "mag_vddio_range_v": [1.62, 3.60],
        "mag_required_caps_uf": {"VDD": 0.1},
        "mag_requires_ldo_1v8": False,
        "mag_requires_bypass_gnd": False,
        "mag_field_shock_recovery": True,
        "mag_odr_max_hz": 1000,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 18.0,
        "needs_wlcsp_assembly": False,
        "vibration_grade": "high",
        "power_ua": 1600,
        "edge_mlc": False,
        "onboard_fusion": False,
        "deprecated": False,
        "best_for": ["single_3v3_rail", "easy_assembly", "prototype"],
    },
    "lsm6dsv16x_lis3mdl": {
        "name": "ST LSM6DSV16X + ST LIS3MDL",
        "imu_mpn": "LSM6DSV16X",
        "imu_pkg": "LGA-14",
        "imu_pins": 14,
        "imu_vdd_range_v": [1.71, 3.60],
        "imu_required_caps_uf": {"VDD_BULK": 0.1, "VDDIO": 0.1},
        "mag_mpn": "LIS3MDL",
        "mag_pkg": "LGA-12",
        "mag_pins": 12,
        "mag_vdd_range_v": [1.90, 3.60],
        "mag_vddio_range_v": [1.71, 3.60],
        "mag_required_caps_uf": {"C1": 0.1, "VDD_BYP": 0.1, "VDD_BULK": 1.0},
        "mag_requires_ldo_1v8": False,
        "mag_requires_bypass_gnd": False,
        "mag_field_shock_recovery": False,
        "mag_odr_max_hz": 1000,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 20.0,
        "needs_wlcsp_assembly": False,
        "vibration_grade": "high",
        "power_ua": 950,
        "edge_mlc": True,
        "onboard_fusion": False,
        "deprecated": False,
        "best_for": ["edge_mlc", "gait_phase_offload", "single_3v3_rail"],
    },
    "bmi323_bmm350": {
        "name": "Bosch BMI323 + Bosch BMM350",
        "imu_mpn": "BMI323",
        "imu_pkg": "LGA-14",
        "imu_pins": 14,
        "imu_vdd_range_v": [1.62, 3.60],
        "imu_required_caps_uf": {"VDD_BYP": 0.1, "VDDIO": 0.1},
        "mag_mpn": "BMM350",
        "mag_pkg": "WLCSP-9",
        "mag_pins": 9,
        "mag_vdd_range_v": [1.72, 1.98],
        "mag_vddio_range_v": [1.72, 3.60],
        "mag_required_caps_uf": {"CRST": 2.2, "VDD": 0.1, "VDDIO": 0.1},
        "mag_requires_ldo_1v8": True,
        "mag_requires_bypass_gnd": True,
        "mag_field_shock_recovery": True,
        "mag_odr_max_hz": 400,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 18.0,
        "needs_wlcsp_assembly": True,
        "vibration_grade": "medium",
        "power_ua": 790,
        "edge_mlc": False,
        "onboard_fusion": False,
        "deprecated": False,
        "best_for": ["ultra_low_power", "soft_exosuit", "all_day_battery"],
    },
    "bno085_sip": {
        "name": "CEVA/Bosch BNO085 SiP",
        "imu_mpn": "BNO085",
        "imu_pkg": "LGA-28",
        "imu_pins": 28,
        "imu_vdd_range_v": [2.40, 3.60],
        "imu_required_caps_uf": {"VDD": 0.1, "VDDIO": 0.1},
        "mag_mpn": "BNO085_INT_MAG",
        "mag_pkg": "LGA-28",
        "mag_pins": 28,
        "mag_vdd_range_v": [2.40, 3.60],
        "mag_vddio_range_v": [1.65, 3.60],
        "mag_required_caps_uf": {"CAP": 0.1},
        "mag_requires_ldo_1v8": False,
        "mag_requires_bypass_gnd": False,
        "mag_field_shock_recovery": False,
        "mag_odr_max_hz": 100,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 22.0,
        "needs_wlcsp_assembly": False,
        "vibration_grade": "medium",
        "power_ua": 3000,
        "edge_mlc": False,
        "onboard_fusion": True,
        "deprecated": False,
        "best_for": ["rapid_prototype", "black_box_fusion"],
    },
    "xsens_mti3": {
        "name": "Movella/Xsens MTi-3 Industrial AHRS",
        "imu_mpn": "MTi-3",
        "imu_pkg": "MODULE-28",
        "imu_pins": 28,
        "imu_vdd_range_v": [2.80, 3.60],
        "imu_required_caps_uf": {"VDD": 1.0, "VDD_BYP": 0.1},
        "mag_mpn": "MTi-3_INT_MAG",
        "mag_pkg": "MODULE-28",
        "mag_pins": 28,
        "mag_vdd_range_v": [2.80, 3.60],
        "mag_vddio_range_v": [1.80, 3.60],
        "mag_required_caps_uf": {"VDD": 0.1},
        "mag_requires_ldo_1v8": False,
        "mag_requires_bypass_gnd": False,
        "mag_field_shock_recovery": False,
        "mag_odr_max_hz": 100,
        "mag_i2c_pullup_kohm": [2.2, 10.0],
        "min_motor_keepout_mm": 25.0,
        "needs_wlcsp_assembly": False,
        "vibration_grade": "high",
        "power_ua": 15000,
        "edge_mlc": False,
        "onboard_fusion": True,
        "deprecated": False,
        "best_for": ["clinical_reference", "true_north", "outdoor_benchmark"],
    },
}

DEPRECATED_PARTS = {
    "ICM-20948": "Legacy 9-axis chip with higher gyro noise and power than ICM-42688-P/ICM-45686.",
    "BMX160": "End-of-Life (EOL). Migrate to BMI323 + BMM350 or ICM-42688-P + BMM350.",
}


def validate_imu_circuit(profile_key: str, design: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a 9-axis IMU/magnetometer schematic configuration against datasheet rules."""
    if profile_key not in IMU_9AXIS_CATALOG:
        raise ValueError(f"Unknown 9-axis IMU profile: {profile_key}")
    spec = IMU_9AXIS_CATALOG[profile_key]
    issues: List[str] = []
    warnings: List[str] = []

    if spec["imu_mpn"] in DEPRECATED_PARTS:
        warnings.append(f"Deprecated IMU {spec['imu_mpn']}: {DEPRECATED_PARTS[spec['imu_mpn']]}")

    # Pin count checks
    if design.get("imu_pins") != spec["imu_pins"]:
        issues.append(f"IMU pin count mismatch for {spec['imu_mpn']}: got {design.get('imu_pins')}, expected {spec['imu_pins']} ({spec['imu_pkg']}).")
    if design.get("mag_pins") != spec["mag_pins"]:
        issues.append(f"MAG pin count mismatch for {spec['mag_mpn']}: got {design.get('mag_pins')}, expected {spec['mag_pins']} ({spec['mag_pkg']}).")

    # Supply voltage checks
    iv_min, iv_max = spec["imu_vdd_range_v"]
    iv = float(design.get("imu_vdd_v", -1.0))
    if not (iv_min <= iv <= iv_max):
        issues.append(f"IMU VDD out of range for {spec['imu_mpn']}: {iv} V not in [{iv_min}, {iv_max}] V.")

    mv_min, mv_max = spec["mag_vdd_range_v"]
    mv = float(design.get("mag_vdd_v", -1.0))
    if not (mv_min <= mv <= mv_max):
        issues.append(
            f"MAG VDD OUT OF RANGE (DAMAGE RISK!) for {spec['mag_mpn']}: "
            f"{mv} V not in [{mv_min}, {mv_max}] V."
        )

    mvio_min, mvio_max = spec["mag_vddio_range_v"]
    mvio = float(design.get("mag_vddio_v", mv))
    if not (mvio_min <= mvio <= mvio_max):
        issues.append(f"MAG VDDIO out of range for {spec['mag_mpn']}: {mvio} V not in [{mvio_min}, {mvio_max}] V.")

    if spec["mag_requires_ldo_1v8"] and not design.get("has_dedicated_1v8_ldo", False):
        issues.append(f"{spec['mag_mpn']} requires a dedicated 1.8 V LDO (e.g., TPS7A2018PDBVR) for VDD.")

    if spec["mag_requires_bypass_gnd"] and not design.get("bypass_tied_to_gnd", False):
        issues.append(f"{spec['mag_mpn']} BYPASS pin (C3) must be tied directly to GND.")

    # Required capacitors
    imu_caps = design.get("imu_caps_uf", {})
    for cname, req_uf in spec["imu_required_caps_uf"].items():
        actual = float(imu_caps.get(cname, 0.0))
        if actual + 1e-9 < req_uf * 0.8:
            issues.append(f"Missing/undersized IMU cap '{cname}' for {spec['imu_mpn']}: got {actual} uF, need >= {req_uf} uF.")

    mag_caps = design.get("mag_caps_uf", {})
    for cname, req_uf in spec["mag_required_caps_uf"].items():
        actual = float(mag_caps.get(cname, 0.0))
        if actual + 1e-9 < req_uf * 0.8:
            issues.append(f"Missing/undersized MAG cap '{cname}' for {spec['mag_mpn']}: got {actual} uF, need >= {req_uf} uF.")

    # I2C pull-ups
    pu_min, pu_max = spec["mag_i2c_pullup_kohm"]
    pu = float(design.get("i2c_pullup_kohm", 0.0))
    if not (pu_min <= pu <= pu_max):
        warnings.append(f"I2C pull-up {pu} kOhm outside recommended [{pu_min}, {pu_max}] kOhm.")

    # Motor distance keepout
    dist_mm = float(design.get("motor_connector_dist_mm", 0.0))
    if dist_mm < spec["min_motor_keepout_mm"]:
        warnings.append(
            f"Magnetometer {spec['mag_mpn']} is {dist_mm:.1f} mm from motor connector "
            f"(recommended >= {spec['min_motor_keepout_mm']:.1f} mm to reduce hard-iron bias)."
        )

    return {
        "profile": profile_key,
        "name": spec["name"],
        "is_true_9axis": True,
        "all_checks_ok": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "warnings": warnings,
        "spec_summary": {
            "imu": f"{spec['imu_mpn']} ({spec['imu_pkg']}, {spec['imu_pins']} pins)",
            "mag": f"{spec['mag_mpn']} ({spec['mag_pkg']}, {spec['mag_pins']} pins)",
            "mag_vdd_range_v": spec["mag_vdd_range_v"],
            "mag_field_shock_recovery": spec["mag_field_shock_recovery"],
            "motor_keepout_mm": spec["min_motor_keepout_mm"],
        },
    }


def recommend_9axis_imu(
    *,
    require_single_3v3: bool = False,
    require_edge_mlc: bool = False,
    require_onboard_fusion: bool = False,
    require_ultra_low_power: bool = False,
    high_vibration: bool = False,
) -> Dict[str, Any]:
    """Recommend the best datasheet-verified 9-axis IMU architecture."""
    if require_onboard_fusion:
        key = "bno085_sip"
        reason = "Embedded Cortex-M0+ SH-2 9-axis fusion with continuous hard/soft-iron calibration."
    elif require_edge_mlc:
        key = "lsm6dsv16x_lis3mdl"
        reason = "Edge MLC/FSM at 960 Hz offloads gait-phase classification directly into the IMU."
    elif require_single_3v3:
        key = "icm42688p_mmc5983ma"
        reason = "High-performance LGA-14 + LGA-16 combo running directly from 3.3 V with no 1.8 V LDO."
    elif require_ultra_low_power:
        key = "bmi323_bmm350"
        reason = "Lowest combined current (~790 uA) with <1 ms group delay and TMR shock recovery."
    elif high_vibration:
        key = "icm45686_bmm350"
        reason = "BalancedGyro vibration rejection paired with BMM350 Field Shock Recovery."
    else:
        key = "icm42688p_bmm350"
        reason = "Default ultra-compact gait-robot flagship: LGA-14 ICM-42688-P + TMR BMM350 w/ Field Shock Recovery."
    return {"recommended_profile": key, "spec": IMU_9AXIS_CATALOG[key], "reason": reason}


def default_gaitlite_design() -> Dict[str, Any]:
    return {
        "imu_pins": 14,
        "imu_vdd_v": 3.3,
        "imu_caps_uf": {"VDD_BULK": 2.2, "VDD_BYP": 0.1, "VDDIO": 0.01},
        "mag_pins": 9,
        "mag_vdd_v": 1.8,
        "mag_vddio_v": 3.3,
        "mag_caps_uf": {"CRST": 2.2, "VDD": 0.1, "VDDIO": 0.1},
        "has_dedicated_1v8_ldo": True,
        "bypass_tied_to_gnd": True,
        "i2c_pullup_kohm": 4.7,
        "motor_connector_dist_mm": 32.0,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="9-axis IMU + Magnetometer selector & datasheet validator")
    parser.add_argument("--demo", action="store_true", help="Print catalog & validate GaitLite-W1 default 9-axis setup")
    parser.add_argument("--profile", type=str, default="icm42688p_bmm350", choices=sorted(IMU_9AXIS_CATALOG.keys()))
    parser.add_argument("--recommend", action="store_true", help="Run recommendation query")
    parser.add_argument("--single-3v3", action="store_true")
    parser.add_argument("--edge-mlc", action="store_true")
    parser.add_argument("--onboard-fusion", action="store_true")
    parser.add_argument("--ultra-low-power", action="store_true")
    parser.add_argument("--high-vibration", action="store_true")
    parser.add_argument("--motor-dist-mm", type=float, default=32.0)
    parser.add_argument("--out-json", type=str, default="", help="Optional path to save validation report JSON")
    args = parser.parse_args(argv)

    if args.recommend:
        result = recommend_9axis_imu(
            require_single_3v3=args.single_3v3,
            require_edge_mlc=args.edge_mlc,
            require_onboard_fusion=args.onboard_fusion,
            require_ultra_low_power=args.ultra_low_power,
            high_vibration=args.high_vibration,
        )
    else:
        design = default_gaitlite_design()
        design["motor_connector_dist_mm"] = args.motor_dist_mm
        result = validate_imu_circuit(args.profile, design)
        if args.demo:
            result["catalog_profiles"] = list(IMU_9AXIS_CATALOG.keys())
            result["deprecated_warnings"] = DEPRECATED_PARTS

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out_json:
        out_p = Path(args.out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
