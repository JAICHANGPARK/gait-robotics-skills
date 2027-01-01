#!/usr/bin/env python3
"""Unit tests for gait-robot-electronics-firmware scripts (stdlib unittest)."""

from __future__ import annotations

import unittest

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from canfd_bus_budget import compute_canfd_budget, compute_ethercat_budget
from foc_current_loop_sim import simulate_foc_step, simulate_regen_bus
from power_thermal_budget import evaluate_power_and_thermal


class TestElectronicsFirmware(unittest.TestCase):
    def test_foc_step_convergence(self) -> None:
        res = simulate_foc_step(iq_ref_a=15.0, omega_mech_rad_s=30.0)
        self.assertLess(res["ss_error_pct"], 5.0)
        self.assertLess(res["overshoot_pct"], 15.0)
        self.assertGreater(res["rise_time_ms"], 0.0)

    def test_regen_chopper_clamps_bus_voltage(self) -> None:
        no_chop = simulate_regen_bus(use_chopper=False)
        with_chop = simulate_regen_bus(use_chopper=True)
        self.assertGreater(no_chop["v_bus_peak_v"], 60.0)
        self.assertFalse(no_chop["within_60v_rating"])
        self.assertTrue(with_chop["within_60v_rating"])
        self.assertLess(with_chop["v_bus_peak_v"], 55.0)

    def test_canfd_and_ethercat_bus_budgets(self) -> None:
        lw_single = compute_canfd_budget(num_actuators=4, num_sensor_nodes=2, num_buses=1)
        lw_dual = compute_canfd_budget(num_actuators=4, num_sensor_nodes=2, num_buses=2)
        heavy_can = compute_canfd_budget(num_actuators=12, num_sensor_nodes=4, num_buses=1)
        heavy_ecat = compute_ethercat_budget(num_actuators=12, num_sensor_nodes=4)
        self.assertFalse(lw_single["margin_ok_50pct"])  # demonstrates 1-bus arbitration bottleneck at 1 kHz
        self.assertTrue(lw_dual["margin_ok_50pct"])     # left/right dual CAN-FD split stays < 50%
        self.assertFalse(heavy_can["margin_ok_50pct"])
        self.assertTrue(heavy_ecat["margin_ok_50pct"])

    def test_power_thermal_pass_and_overheat_detection(self) -> None:
        ok = evaluate_power_and_thermal(
            num_joints=4,
            avg_mech_power_per_joint_w=14.0,
            copper_loss_per_joint_w=12.0,
            mosfet_loss_per_driver_w=3.5,
        )
        self.assertTrue(ok["all_ok"])

        hot = evaluate_power_and_thermal(
            num_joints=4,
            avg_mech_power_per_joint_w=14.0,
            copper_loss_per_joint_w=25.0,
            mosfet_loss_per_driver_w=18.0,
            skin_insulation_factor=0.6,
        )
        self.assertFalse(hot["junction_ok"])
        self.assertFalse(hot["skin_temp_ok"])
        self.assertFalse(hot["all_ok"])


if __name__ == "__main__":
    unittest.main()
