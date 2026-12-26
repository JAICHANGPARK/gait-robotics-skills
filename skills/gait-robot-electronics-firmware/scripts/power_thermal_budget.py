#!/usr/bin/env python3
"""System power tree, brake chopper sizing, and thermal network validator.

Zero-dependency (Python 3 stdlib only). Checks MOSFET junction temperature
(<= 125 C) and patient-contactable enclosure temperature (<= 41 C, IEC 60601-1/80601-2-78).
"""

from __future__ import annotations

import argparse
import json
from typing import Dict


def evaluate_power_and_thermal(
    num_joints: int,
    avg_mech_power_per_joint_w: float,
    copper_loss_per_joint_w: float,
    mosfet_loss_per_driver_w: float,
    electronics_overhead_w: float = 12.0,
    peak_regen_w: float = 250.0,
    v_clamp_v: float = 52.0,
    t_amb_c: float = 25.0,
    r_th_jc_c_w: float = 1.5,
    r_th_cs_c_w: float = 0.8,
    r_th_sa_c_w: float = 4.5,
    skin_insulation_factor: float = 0.25,
) -> Dict[str, float | bool]:
    """Compute total electrical power, brake chopper resistance, and thermal margins."""
    total_mech_w = num_joints * avg_mech_power_per_joint_w
    total_cu_loss_w = num_joints * copper_loss_per_joint_w
    total_drv_loss_w = num_joints * mosfet_loss_per_driver_w
    total_bus_power_w = total_mech_w + total_cu_loss_w + total_drv_loss_w + electronics_overhead_w

    max_chopper_r_ohm = (v_clamp_v * v_clamp_v) / max(peak_regen_w, 1e-6)

    # Single-driver MOSFET junction temperature
    t_junction_c = t_amb_c + mosfet_loss_per_driver_w * (r_th_jc_c_w + r_th_cs_c_w + r_th_sa_c_w)
    # Approximate skin-contact surface temperature via heatsink rise attenuated by insulation barrier
    t_heatsink_c = t_amb_c + mosfet_loss_per_driver_w * r_th_sa_c_w
    t_skin_c = t_amb_c + (t_heatsink_c - t_amb_c) * skin_insulation_factor

    junction_ok = t_junction_c <= 125.0
    skin_temp_ok = t_skin_c <= 41.0

    return {
        "num_joints": num_joints,
        "total_bus_power_w": round(total_bus_power_w, 2),
        "total_copper_loss_w": round(total_cu_loss_w, 2),
        "total_driver_loss_w": round(total_drv_loss_w, 2),
        "max_chopper_resistor_ohm": round(max_chopper_r_ohm, 2),
        "mosfet_t_junction_c": round(t_junction_c, 2),
        "surface_t_skin_c": round(t_skin_c, 2),
        "junction_ok": junction_ok,
        "skin_temp_ok": skin_temp_ok,
        "all_ok": junction_ok and skin_temp_ok,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Power tree & thermal network validator")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        out = {
            "lightweight_4dof_qdd": evaluate_power_and_thermal(
                num_joints=4,
                avg_mech_power_per_joint_w=14.0,
                copper_loss_per_joint_w=12.0,
                mosfet_loss_per_driver_w=3.5,
                electronics_overhead_w=8.0,
                peak_regen_w=180.0,
            ),
            "complete_sci_6dof": evaluate_power_and_thermal(
                num_joints=6,
                avg_mech_power_per_joint_w=28.0,
                copper_loss_per_joint_w=8.0,
                mosfet_loss_per_driver_w=5.0,
                electronics_overhead_w=22.0,
                peak_regen_w=350.0,
            ),
        }
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
