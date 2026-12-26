#!/usr/bin/env python3
"""Motor-to-driver compatibility matcher & 7-block 3-phase BLDC schematic exporter.

Python 3 standard library only.
Exports:
  - motor_driver_match_report.json
  - motor_driver_7block_schematic.mmd   (Mermaid flowchart LR)
  - motor_driver_netlist_pinmap.csv     (7-block IC pin/net connections)
  - motor_driver_3phase_starter.kicad_sch (valid KiCad S-expression starter)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

MOTOR_PRESETS: dict[str, dict[str, Any]] = {
    "complete_sci_frameless_48v": {
        "name": "Complete-SCI 12-DOF Hollow-Shaft Frameless (80:1 Harmonic)",
        "v_bus_v": 48.0,
        "kt_nm_a": 0.14,
        "r_ph_ohm": 0.18,
        "l_ph_uh": 180.0,
        "i_cont_a": 12.0,
        "i_peak_a": 38.0,
        "rpm_max": 1800.0,
        "pole_pairs": 14,
        "bus": "ethercat",
        "has_holding_brake": True,
        "requires_hw_sto": True,
    },
    "low_inductance_qdd_48v": {
        "name": "Low-Inductance QDD Frameless BLDC (45 uH — needs high f_sw!)",
        "v_bus_v": 48.0,
        "kt_nm_a": 0.10,
        "r_ph_ohm": 0.12,
        "l_ph_uh": 45.0,
        "i_cont_a": 16.0,
        "i_peak_a": 45.0,
        "rpm_max": 2200.0,
        "pole_pairs": 14,
        "bus": "can_fd",
        "has_holding_brake": False,
        "requires_hw_sto": True,
    },
    "lightweight_hip_24v": {
        "name": "Lightweight Daily Hip QDD (<3 kg, 24 V)",
        "v_bus_v": 24.0,
        "kt_nm_a": 0.08,
        "r_ph_ohm": 0.16,
        "l_ph_uh": 120.0,
        "i_cont_a": 8.0,
        "i_peak_a": 22.0,
        "rpm_max": 1500.0,
        "pole_pairs": 10,
        "bus": "can_fd",
        "has_holding_brake": False,
        "requires_hw_sto": True,
    },
}

COTS_DRIVERS: dict[str, dict[str, Any]] = {
    "synapticon_somanet_circulo_9": {
        "name": "Synapticon SOMANET Circulo 9",
        "v_max_v": 60.0,
        "i_cont_a": 18.0,
        "i_peak_a": 50.0,
        "buses": ["ethercat"],
        "has_hw_sto": True,
        "has_brake_driver": True,
        "form_factor": "Hollow-shaft annular ring",
    },
    "elmo_platinum_twitter_50a": {
        "name": "Elmo Platinum Twitter 50A/80V",
        "v_max_v": 80.0,
        "i_cont_a": 25.0,
        "i_peak_a": 50.0,
        "buses": ["ethercat", "canopen"],
        "has_hw_sto": True,
        "has_brake_driver": True,
        "form_factor": "Ultra-compact brick",
    },
    "odrive_pro": {
        "name": "ODrive Pro",
        "v_max_v": 58.0,
        "i_cont_a": 30.0,
        "i_peak_a": 60.0,
        "buses": ["can_fd"],
        "has_hw_sto": False,
        "has_brake_driver": False,
        "form_factor": "Open PCB (R&D/bench)",
    },
    "moteus_r4_11": {
        "name": "moteus r4.11",
        "v_max_v": 44.0,
        "i_cont_a": 20.0,
        "i_peak_a": 50.0,
        "buses": ["can_fd"],
        "has_hw_sto": False,
        "has_brake_driver": False,
        "form_factor": "Compact QDD PCB",
    },
}


def analyze_motor_driver_match(
    motor: dict[str, Any],
    f_sw_khz: float = 40.0,
    v_clamp_v: float | None = None,
) -> dict[str, Any]:
    """Compute voltage/Back-EMF, PWM ripple, FET recommendation & COTS compatibility."""
    v_bus = float(motor["v_bus_v"])
    kt = float(motor["kt_nm_a"])
    r_ph = float(motor["r_ph_ohm"])
    l_ph_h = float(motor["l_ph_uh"]) * 1e-6
    i_cont = float(motor["i_cont_a"])
    i_peak = float(motor["i_peak_a"])
    rpm_max = float(motor["rpm_max"])
    clamp = float(v_clamp_v) if v_clamp_v is not None else round(v_bus * 1.167, 1)

    omega_max = rpm_max * (2.0 * math.pi / 60.0)
    # Line-to-line peak back-EMF + resistive voltage drop at max speed/peak load (approx Ke ~ Kt/sqrt(3) -> sqrt(3)*Ke*w)
    v_bemf_ll_v = kt * omega_max
    v_ir_ll_v = math.sqrt(3.0) * i_peak * r_ph
    v_req_margin_v = 1.25 * (v_bemf_ll_v + v_ir_ll_v)
    voltage_ok = v_bus >= v_req_margin_v

    f_hz = f_sw_khz * 1e3
    delta_i_pp_a = v_bus / max(4.0 * l_ph_h * f_hz, 1e-9)
    ripple_pct = (delta_i_pp_a / max(i_cont, 1e-6)) * 100.0
    ripple_ok = ripple_pct <= 25.0
    min_f_sw_khz_20pct = (v_bus / max(4.0 * l_ph_h * (0.20 * i_cont), 1e-9)) * 1e-3

    v_ds_min_req = 1.5 * clamp
    use_gan = (min_f_sw_khz_20pct > 35.0) or (float(motor["l_ph_uh"]) < 80.0)
    custom_topology = (
        "eGaN (EPC2302 + LMG1210 gate driver + STM32G474 + INA240)"
        if use_gan
        else "Si MOSFET (Infineon OptiMOS 6 100 V + DRV8353RS + STM32G474 + INA240)"
    )

    cots_results: list[dict[str, Any]] = []
    for key, drv in COTS_DRIVERS.items():
        v_ok = drv["v_max_v"] >= clamp
        i_ok = (drv["i_cont_a"] >= 1.25 * i_cont) and (drv["i_peak_a"] >= i_peak)
        b_ok = str(motor["bus"]) in drv["buses"]
        s_ok = (not motor.get("requires_hw_sto", True)) or drv["has_hw_sto"]
        br_ok = (not motor.get("has_holding_brake", False)) or drv["has_brake_driver"]
        cots_results.append({
            "driver_key": key,
            "name": drv["name"],
            "compatible": (v_ok and i_ok and b_ok and s_ok and br_ok),
            "checks": {"voltage_ok": v_ok, "current_ok": i_ok, "bus_ok": b_ok, "sto_ok": s_ok, "brake_ok": br_ok},
            "form_factor": drv["form_factor"],
        })

    return {
        "schema": "motor_driver_match_report_v1",
        "motor": motor,
        "analysis": {
            "f_sw_khz": f_sw_khz,
            "v_clamp_v": clamp,
            "v_ds_min_required_v": round(v_ds_min_req, 1),
            "v_bemf_ll_v": round(v_bemf_ll_v, 2),
            "v_ir_drop_ll_v": round(v_ir_ll_v, 2),
            "v_req_with_25pct_margin_v": round(v_req_margin_v, 2),
            "voltage_margin_ok": voltage_ok,
            "delta_i_pp_a": round(delta_i_pp_a, 2),
            "ripple_pct_of_cont": round(ripple_pct, 1),
            "ripple_ok": ripple_ok,
            "recommended_min_f_sw_khz_for_20pct": round(min_f_sw_khz_20pct, 1),
            "recommended_custom_topology": custom_topology,
            "recommend_gan": use_gan,
        },
        "cots_driver_matches": cots_results,
        "compatible_cots_keys": [d["driver_key"] for d in cots_results if d["compatible"]],
    }


def export_7block_schematic_package(out_dir: str | Path, match_report: dict[str, Any]) -> list[str]:
    """Export JSON match report, Mermaid 7-block schematic, netlist CSV & KiCad starter .kicad_sch."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    motor = match_report["motor"]
    an = match_report["analysis"]
    is_gan = bool(an["recommend_gan"])
    drv_ic = "LMG1210_x3" if is_gan else "DRV8353RS"
    fet_name = "EPC2302_eGaN" if is_gan else "OptiMOS6_100V"
    bus_ic = "LAN9252_EtherCAT" if motor["bus"] == "ethercat" else "ISO1042_CANFD"

    # 1. JSON report
    json_path = out / "motor_driver_match_report.json"
    json_path.write_text(json.dumps(match_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Mermaid 7-block schematic
    mmd = f"""flowchart LR
  B1["1. Input/Pre-Charge/Chopper\\n{motor['v_bus_v']}V -> Clamp {an['v_clamp_v']}V + TVS"]
  B2["2. Gate Driver + 6-FET\\n{drv_ic} + 6x {fet_name}"]
  B3["3. Hardware STO\\nDual-NC E-Stop (MCU-Independent)"]
  B4["4. 3-Phase Kelvin Sense\\n1-3 mOhm + 3x INA240"]
  B5["5. FOC MCU\\nSTM32G474 (HRTIM/CORDIC)"]
  B6["6. Dual Encoders + Bus\\nSPI/BiSS-C + {bus_ic}"]
  B7["7. 24V Holding Brake\\nPWM Peak-and-Hold + TVS"]
  M["Motor: {motor['name']}"]

  B1 -->|"DC_BUS_HV / PGND"| B2
  B3 -->|"EN_GATE_HW"| B2
  B2 -->|"PHASE_U/V/W"| B4
  B4 -->|"MOTOR_U/V/W"| M
  B4 -->|"ISENSE_U/V/W (ADC)"| B5
  B5 -->|"6x PWM + DT"| B2
  B5 -->|"CHOPPER_PWM"| B1
  B5 -->|"BRK_PWM"| B7
  B7 -->|"BRK_24V"| M
  B6 -->|"THETA_E / CMD"| B5
  M -->|"ENC_ROTOR/OUT"| B6
"""
    mmd_path = out / "motor_driver_7block_schematic.mmd"
    mmd_path.write_text(mmd, encoding="utf-8")

    # 3. Netlist / Pinmap CSV
    rows = [
        ("Block1_Power", "VBUS_RAW", "F1_MAIN_FUSE", "J1.1", "R_PRE_20OHM", "P1"),
        ("Block1_Power", "DC_BUS_HV", "R_PRE_BYPASS", "D2", "CHOPPER_FET", "D"),
        ("Block1_Power", "CHOPPER_PWM", "STM32G474", "PB12", "CHOPPER_GATE", "G"),
        ("Block2_Inverter", "PWM_UH/UL", "STM32G474", "PA8/PB13", drv_ic, "INHA/INLA"),
        ("Block2_Inverter", "PWM_VH/VL", "STM32G474", "PA9/PB14", drv_ic, "INHB/INLB"),
        ("Block2_Inverter", "PWM_WH/WL", "STM32G474", "PA10/PB15", drv_ic, "INHC/INLC"),
        ("Block2_Inverter", "PHASE_U/V/W", fet_name, "SW_U/V/W", "J2_MOTOR", "1/2/3"),
        ("Block3_STO", "STO_CH1/CH2", "J3_ESTOP_NC", "1/2/3/4", drv_ic, "EN_GATE_HW"),
        ("Block4_Sense", "ISENSE_U/V/W", "INA240_x3", "OUT", "STM32G474", "PA0/PA1/PA2"),
        ("Block5_MCU", "OCP_BKIN", "INA240_COMP", "OUT", "STM32G474", "PB12_BKIN"),
        ("Block6_EncBus", "ENC_SPI_CLK/MISO", "STM32G474", "PC10/PC11", "J4_DUAL_ENC", "3/4"),
        ("Block6_EncBus", "BUS_TX/RX", "STM32G474", "PB9/PB8", bus_ic, "TXD/RXD"),
        ("Block7_Brake", "BRK_PWM", "STM32G474", "PA6", "BRK_MOSFET", "G"),
        ("Block7_Brake", "BRK_24V_OUT", "BRK_MOSFET", "D", "J5_BRAKE", "1/2"),
    ]
    csv_path = out / "motor_driver_netlist_pinmap.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["block", "net_name", "from_part", "from_pin", "to_part", "to_pin"])
        w.writerows(rows)

    # 4. Valid KiCad S-expression schematic with populated lib_symbols, wired blocks & properties
    kicad_sch = f"""(kicad_sch (version 20231120) (generator "gait_robotics_skills")
  (paper "A3")
  (title_block
    (title "3-Phase BLDC Motor Driver - 7-Block Schematic ({fet_name})")
    (company "gait-robotics-skills")
    (comment 1 "Motor: {motor['name']}")
    (comment 2 "Bus: {motor['v_bus_v']}V | f_sw: {an['f_sw_khz']} kHz | Clamp: {an['v_clamp_v']}V | HW STO + Brake")
  )
  (lib_symbols
    (symbol "GaitDrv:BLOCK" (in_bom yes) (on_board yes)
      (symbol "BLOCK_0_1"
        (rectangle (start -24 10) (end 24 -10) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "BLOCK_1_1"
        (pin passive line (at -26.54 0 0) (length 2.54) (name "IN" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 26.54 0 180) (length 2.54) (name "OUT" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 60 55 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK1" (at 60 42 0) (effects (font (size 1.27 1.27))))
    (property "Value" "48V_PreCharge_Chopper_{an['v_clamp_v']}V" (at 60 68 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 155 55 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK2" (at 155 42 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{drv_ic}_6x_{fet_name}" (at 155 68 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 60 110 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK3" (at 60 97 0) (effects (font (size 1.27 1.27))))
    (property "Value" "Dual_NC_HW_STO_EN_GATE" (at 60 123 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 250 55 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK4" (at 250 42 0) (effects (font (size 1.27 1.27))))
    (property "Value" "3x_Kelvin_1-3mOhm_INA240" (at 250 68 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 155 120 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK5" (at 155 107 0) (effects (font (size 1.27 1.27))))
    (property "Value" "STM32G474_HRTIM_FOC_CORDIC" (at 155 133 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 60 170 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK6" (at 60 157 0) (effects (font (size 1.27 1.27))))
    (property "Value" "Dual_Enc_BiSSC_{bus_ic}" (at 60 183 0) (effects (font (size 1.0 1.0))))
  )
  (symbol (lib_id "GaitDrv:BLOCK") (at 250 120 0) (unit 1) (in_bom yes) (on_board yes)
    (property "Reference" "BLK7" (at 250 107 0) (effects (font (size 1.27 1.27))))
    (property "Value" "24V_NC_Holding_Brake_TVS" (at 250 133 0) (effects (font (size 1.0 1.0))))
  )
  (wire (pts (xy 86.54 55) (xy 128.46 55)))
  (wire (pts (xy 181.54 55) (xy 223.46 55)))
  (wire (pts (xy 86.54 110) (xy 128.46 110)))
  (wire (pts (xy 128.46 110) (xy 128.46 65)))
  (wire (pts (xy 155 107) (xy 155 68)))
  (wire (pts (xy 181.54 120) (xy 223.46 120)))
  (wire (pts (xy 86.54 170) (xy 155 170)))
  (wire (pts (xy 155 170) (xy 155 133)))
  (global_label "DC_BUS_HV" (shape input) (at 108 55 0))
  (global_label "EN_GATE_HW" (shape input) (at 108 110 0))
  (global_label "ISENSE_U" (shape output) (at 276.54 55 0))
  (global_label "PHASE_U" (shape output) (at 202 55 0))
  (global_label "PHASE_V" (shape output) (at 202 60 0))
  (global_label "PHASE_W" (shape output) (at 202 65 0))
  (global_label "BRK_24V_OUT" (shape output) (at 276.54 120 0))
)
"""
    sch_path = out / "motor_driver_3phase_starter.kicad_sch"
    sch_path.write_text(kicad_sch, encoding="utf-8")

    return [str(json_path), str(mmd_path), str(csv_path), str(sch_path)]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Match BLDC motors to drivers and export 7-block schematic starter.")
    p.add_argument("--preset", choices=sorted(MOTOR_PRESETS), default="complete_sci_frameless_48v")
    p.add_argument("--f-sw-khz", type=float, default=40.0)
    p.add_argument("--out-dir", default="")
    p.add_argument("--demo", action="store_true")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        res = {
            k: analyze_motor_driver_match(v, f_sw_khz=60.0 if k == "low_inductance_qdd_48v" else 40.0)
            for k, v in MOTOR_PRESETS.items()
        }
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    match = analyze_motor_driver_match(MOTOR_PRESETS[args.preset], f_sw_khz=args.f_sw_khz)
    if args.out_dir:
        files = export_7block_schematic_package(args.out_dir, match)
        print(json.dumps({"match": match["analysis"], "compatible_cots": match["compatible_cots_keys"], "exported_files": files}, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(match, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
