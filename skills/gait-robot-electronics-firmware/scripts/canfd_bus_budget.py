#!/usr/bin/env python3
"""CAN-FD and EtherCAT real-time control bus utilization calculator.

Zero-dependency (Python 3 stdlib only). Computes deterministic frame airtime,
bus utilization %, and 1 kHz cycle margin for multi-DOF gait robots.
"""

from __future__ import annotations

import argparse
import json
from typing import Dict


def compute_canfd_budget(
    num_actuators: int,
    num_sensor_nodes: int = 2,
    loop_hz: float = 1000.0,
    arb_bps: float = 1_000_000.0,
    data_bps: float = 5_000_000.0,
    cmd_bytes: int = 16,
    fb_bytes: int = 24,
    sensor_bytes: int = 32,
    stuff_factor: float = 1.15,
    num_buses: int = 1,
) -> Dict[str, float | int | bool | str]:
    """Compute worst-case CAN-FD bus airtime and utilization per cycle (per bus).

    Setting num_buses=2 models the common left-leg / right-leg dual CAN-FD split.
    """
    if num_actuators < 0 or num_buses < 1 or loop_hz <= 0.0 or arb_bps <= 0.0 or data_bps <= 0.0:
        raise ValueError("Invalid CAN-FD parameters")

    def frame_time_us(payload_bytes: int) -> float:
        arb_bits = 36.0  # SOF+ID+control+ACK+EOF+IFS conservative
        crc_bits = 21.0 if payload_bytes > 16 else 17.0
        data_bits = (payload_bytes * 8.0 + crc_bits) * stuff_factor
        return (arb_bits / arb_bps + data_bits / data_bps) * 1e6

    act_per_bus = (num_actuators + num_buses - 1) // num_buses
    sens_per_bus = (num_sensor_nodes + num_buses - 1) // num_buses
    total_us = (
        act_per_bus * (frame_time_us(cmd_bytes) + frame_time_us(fb_bytes))
        + sens_per_bus * frame_time_us(sensor_bytes)
    )
    period_us = 1e6 / loop_hz
    util_pct = (total_us / period_us) * 100.0
    return {
        "bus": "CAN-FD",
        "num_buses": num_buses,
        "num_actuators": num_actuators,
        "num_sensor_nodes": num_sensor_nodes,
        "loop_hz": loop_hz,
        "period_us": round(period_us, 1),
        "cycle_airtime_us_per_bus": round(total_us, 2),
        "utilization_pct": round(util_pct, 2),
        "margin_ok_50pct": util_pct <= 50.0,
    }


def compute_ethercat_budget(
    num_actuators: int,
    num_sensor_nodes: int = 2,
    loop_hz: float = 1000.0,
    line_bps: float = 100_000_000.0,
    bytes_per_actuator: int = 40,
    bytes_per_sensor: int = 32,
    hop_delay_us: float = 1.2,
) -> Dict[str, float | bool | str]:
    """Compute single-frame EtherCAT cyclic latency and utilization per cycle."""
    total_nodes = num_actuators + num_sensor_nodes
    payload = max(46, num_actuators * bytes_per_actuator + num_sensor_nodes * bytes_per_sensor)
    # Ethernet overhead (preamble+header+FCS+IFG = 38 B) + EtherCAT header (2 B) + datagrams
    wire_bytes = payload + 40 + total_nodes * 12
    wire_time_us = (wire_bytes * 8.0 / line_bps) * 1e6
    total_us = wire_time_us + total_nodes * hop_delay_us * 2.0  # forward + return pass
    period_us = 1e6 / loop_hz
    util_pct = (total_us / period_us) * 100.0
    return {
        "bus": "EtherCAT",
        "num_actuators": num_actuators,
        "num_sensor_nodes": num_sensor_nodes,
        "loop_hz": loop_hz,
        "period_us": round(period_us, 1),
        "cycle_airtime_us": round(total_us, 2),
        "utilization_pct": round(util_pct, 2),
        "margin_ok_50pct": util_pct <= 50.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="CAN-FD & EtherCAT bus utilization calculator")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        out = {
            "lightweight_4dof_single_canfd": compute_canfd_budget(num_actuators=4, num_sensor_nodes=2, num_buses=1),
            "lightweight_4dof_dual_canfd": compute_canfd_budget(num_actuators=4, num_sensor_nodes=2, num_buses=2),
            "complete_sci_12dof_canfd": compute_canfd_budget(num_actuators=12, num_sensor_nodes=4, num_buses=1),
            "complete_sci_12dof_ethercat": compute_ethercat_budget(num_actuators=12, num_sensor_nodes=4),
        }
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
