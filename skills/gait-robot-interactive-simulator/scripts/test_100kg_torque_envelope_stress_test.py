#!/usr/bin/env python3
"""Pure-stdlib unit tests for render_100kg_torque_envelope_stress_test.py."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_100kg_torque_envelope_stress_test as te  # noqa: E402


class Test100kgTorqueEnvelope(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_bolt_slip_m5_vs_m6_upgrade(self) -> None:
        t_m5 = te.compute_flange_bolt_slip_capacity(0.005, 6, 9.8, 52.0)
        t_m6 = te.compute_flange_bolt_slip_capacity(0.006, 6, 16.8, 58.0)
        self.assertAlmostEqual(t_m5, 254.8, delta=0.5)
        self.assertGreater(t_m6, 400.0)
        # M6 gives SF >= 2.0 at 200 Nm peak hip load!
        self.assertGreaterEqual(t_m6 / 200.0, 2.0)

    def test_mjcf_mass_sum_135p3kg(self) -> None:
        for task in ("level_walk_100kg", "sit_to_stand_45cm", "ramp_8deg_ascent", "stair_16cm_stepup"):
            xml = te._build_135kg_mjcf(task, "CURRENT_165")
            self.assertIn('mass="83.10"', xml)
            self.assertIn('mass="14.80"', xml)
            self.assertIn('mass="8.05"', xml)
            self.assertIn('mass="3.25"', xml)


if __name__ == "__main__":
    unittest.main()
