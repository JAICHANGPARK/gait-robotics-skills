#!/usr/bin/env python3
"""Unit tests for motor_emf_regen_and_emi_analyzer.py."""

import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import motor_emf_regen_and_emi_analyzer as em


class TestMotorEmfRegenAndEmi(unittest.TestCase):
    def test_gaitlite_chopper_prevents_drv8316_overvoltage(self):
        rep = em.analyze_profile("gaitlite_w1_21v6")
        chop = rep["active_brake_chopper"]
        self.assertFalse(chop["without_chopper"]["within_abs_max"])
        self.assertTrue(chop["with_chopper"]["within_abs_max"])
        self.assertLess(chop["with_chopper"]["v_peak_v"], 30.0)
        self.assertGreater(chop["with_chopper"]["energy_dumped_j"], 5.0)

    def test_exo_48v_chopper_prevents_capacitor_and_mosfet_destruction(self):
        rep = em.analyze_profile("exo12dof_48v")
        chop = rep["active_brake_chopper"]
        self.assertGreater(rep["faraday_back_emf_and_regen"]["v_unclamped_analytic_v"], 100.0)
        self.assertFalse(chop["without_chopper"]["within_abs_max"])
        self.assertTrue(chop["with_chopper"]["within_abs_max"])
        self.assertLess(chop["with_chopper"]["v_peak_v"], 60.0)
        self.assertGreater(chop["with_chopper"]["energy_dumped_j"], 50.0)

    def test_snubber_loss_safe_for_0603(self):
        for key in ("gaitlite_w1_21v6", "exo12dof_48v"):
            snub = em.analyze_profile(key)["phase_rc_snubber"]
            self.assertTrue(snub["safe_for_0603"])
            self.assertLess(snub["power_loss_per_phase_w"], 0.10)
            self.assertAlmostEqual(snub["recommended_rs_ohm"], 4.7, places=1)

    def test_emi_shielding_ground_plane_and_pi_filter_attenuation(self):
        rep = em.analyze_profile("exo12dof_48v")
        emi = rep["emi_and_signal_ripple"]
        self.assertGreater(emi["cm_reduction_db"], 30.0)
        self.assertLess(emi["v_ground_bounce_plane_v"], 0.1 * emi["v_ground_bounce_shared_v"])
        self.assertGreater(emi["pi_filter_att_1mhz_db"], 25.0)
        self.assertLess(emi["ripple_5v_filtered_mvpp"], 25.0)

    def test_include_traces_returns_waveforms(self):
        rep = em.analyze_profile("exo12dof_48v", include_traces=True)
        tr = rep["active_brake_chopper"]["with_chopper"]
        self.assertEqual(len(tr["t_s"]), len(tr["v_bus_v"]))
        self.assertGreater(len(tr["t_s"]), 20)

    def test_energy_balance_matches_regen_energy(self):
        for key in ("gaitlite_w1_21v6", "exo12dof_48v", "heavy_48v_titanstride"):
            rep = em.analyze_profile(key)
            e_regen = rep["faraday_back_emf_and_regen"]["e_regen_total_j"]
            e_dump = rep["active_brake_chopper"]["with_chopper"]["energy_dumped_j"]
            self.assertLessEqual(abs(e_dump - e_regen), 2.0, f"{key}: dump={e_dump} vs regen={e_regen}")

    def test_titanstride_48v_heavy_chopper_clamps_under_100v(self):
        rep = em.analyze_profile("heavy_48v_titanstride")
        chop = rep["active_brake_chopper"]
        self.assertGreater(rep["faraday_back_emf_and_regen"]["v_unclamped_analytic_v"], 180.0)
        self.assertFalse(chop["without_chopper"]["within_abs_max"])
        self.assertTrue(chop["with_chopper"]["within_abs_max"])
        self.assertLess(chop["with_chopper"]["v_peak_v"], 58.0)


if __name__ == "__main__":
    unittest.main()
