#!/usr/bin/env python3
"""Unit tests for thermal_and_stress_simulator.py."""

import tempfile
import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import thermal_and_stress_simulator as ts


class TestThermalAndStressSimulator(unittest.TestCase):
    def test_unprotected_stall_overheats_but_protected_passes(self):
        unp = ts.simulate_thermal_scenario("exo12dof_48v", "locked_rotor_stall_15s", enable_protection=False)
        pro = ts.simulate_thermal_scenario("exo12dof_48v", "locked_rotor_stall_15s", enable_protection=True)
        self.assertGreater(unp["peak_temps_c"]["t_winding"], pro["peak_temps_c"]["t_winding"] + 15.0)
        self.assertTrue(pro["stall_watchdog_tripped"])
        self.assertTrue(pro["all_thermal_gates_ok"])

    def test_all_six_extreme_scenarios_pass_both_robots(self):
        for pkey in ("exo12dof_48v", "gaitlite_w1_21v6"):
            for skey in ts.SCENARIOS:
                res = ts.simulate_thermal_scenario(pkey, skey, enable_protection=True)
                self.assertTrue(
                    res["all_thermal_gates_ok"],
                    f"Failed {pkey}/{skey}: {res['peak_temps_c']}",
                )

    def test_heatsink_stack_reduces_skin_temp_monotonically(self):
        opts = ts.design_heatsink_options("exo12dof_48v")
        bare = opts[0]["peak_t_skin_c"]
        finned = opts[1]["peak_t_skin_c"]
        aerogel = opts[2]["peak_t_skin_c"]
        blower = opts[3]["peak_t_skin_c"]
        self.assertGreater(bare, finned)
        self.assertGreater(finned, aerogel)
        self.assertGreaterEqual(aerogel, blower)
        self.assertGreater(opts[1]["fin_efficiency"], 0.90)

    def test_regen_dump_resistor_safe_in_5x_sts(self):
        for pkey in ("exo12dof_48v", "gaitlite_w1_21v6"):
            res = ts.simulate_thermal_scenario(pkey, "repeated_sts_5x_with_regen", enable_protection=True)
            self.assertTrue(res["regen_resistor_ok"])
            self.assertLess(res["peak_temps_c"]["t_regen_resistor"], 150.0)

    def test_trace_export_has_matching_lengths(self):
        res = ts.simulate_thermal_scenario("exo12dof_48v", "locked_rotor_stall_15s", enable_protection=True, include_trace=True)
        tr = res["trace"]
        self.assertEqual(len(tr["t_s"]), len(tr["t_winding_c"]))
        self.assertGreater(len(tr["t_s"]), 20)

    def test_codegen_export(self):
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "thermal_derating_guard.h"
            cpp = Path(td) / "thermal_derating_guard.hpp"
            ts.main(["--emit-c", str(cp), "--emit-cpp", str(cpp)])
            self.assertIn("tdg_step", cp.read_text(encoding="utf-8"))
            self.assertIn("ThermalDeratingGuardNode", cpp.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
