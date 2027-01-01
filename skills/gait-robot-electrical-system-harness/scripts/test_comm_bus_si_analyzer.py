#!/usr/bin/env python3
"""Unit tests for comm_bus_si_analyzer.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comm_bus_si_analyzer as csi


class TestCommBusSIAnalyzer(unittest.TestCase):
    def test_01_i2c_400khz_at_2m_fails(self):
        r = csi.analyze_link("i2c", 2.0, 400_000, r_pullup_ohm=4700.0)
        self.assertEqual(r["status"], "FAIL")
        self.assertGreater(r["t_rise_ns"], 300.0)

    def test_02_uart_3v3_at_2m_emi_fails(self):
        r = csi.analyze_link("uart", 2.0, 1_000_000, motor_emi_amp_a=20.0)
        self.assertEqual(r["status"], "FAIL")
        self.assertLess(r["noise_margin_v"], 0.30)

    def test_03_spi_2mhz_at_035m_damped_shielded_passes(self):
        r = csi.analyze_link("spi", 0.35, 2_000_000, cable_pf_per_m=95.0, r_series_ohm=47.0, shielded=True)
        self.assertEqual(r["status"], "PASS")
        self.assertGreaterEqual(r["eye_opening_pct"], 75.0)

    def test_04_canfd_5mbps_at_2m_split_term_passes(self):
        r = csi.analyze_link("canfd", 2.0, 5_000_000, r_term_ohm=120.0, split_term_cap_nf=4.7, stub_length_m=0.06, shielded=True, cm_choke=True)
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["reflection_gamma"], 0.0)
        self.assertGreaterEqual(r["eye_opening_pct"], 90.0)

    def test_05_canfd_unterminated_fails(self):
        r = csi.analyze_link("canfd", 2.0, 5_000_000, r_term_ohm=0.0, shielded=True)
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reflection_gamma"], 1.0)

    def test_06_canfd_long_stub_fails(self):
        r = csi.analyze_link("canfd", 2.0, 5_000_000, r_term_ohm=120.0, stub_length_m=0.25, shielded=True, cm_choke=True)
        self.assertEqual(r["status"], "FAIL")

    def test_07_rs485_1mbps_at_2_2m_passes(self):
        r = csi.analyze_link("rs485", 2.2, 1_000_000, r_term_ohm=120.0, shielded=True, cm_choke=True)
        self.assertEqual(r["status"], "PASS")
        self.assertGreaterEqual(r["eye_opening_pct"], 85.0)

    def test_08_both_robot_presets_pass_100pct(self):
        for name in ("gaitlite_w1", "exo_12dof"):
            p = csi.robot_harness_preset(name)
            self.assertTrue(p["all_pass"], f"Preset {name} failed: {p}")


if __name__ == "__main__":
    unittest.main()
