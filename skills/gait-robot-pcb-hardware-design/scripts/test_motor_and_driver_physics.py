#!/usr/bin/env python3
"""Unit tests for the First-Principles Motor & 3-Phase Driver Multi-Physics Analyzer."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_and_driver_physics_analyzer as mp


class TestMotorAndDriverPhysics(unittest.TestCase):
    def test_fscw_topology_and_hot_copper_loss_monotonicity(self) -> None:
        m1 = mp.analyze_motor_physics(slot_pole="12s14p", t_cu_c=25.0)
        m2 = mp.analyze_motor_physics(slot_pole="36s42p", t_cu_c=120.0)
        self.assertEqual(m1["cogging_lcm"], 84)
        self.assertEqual(m2["cogging_lcm"], 252)
        self.assertGreater(m2["p_cu_w"], m1["p_cu_w"])
        self.assertGreater(m2["sigma_tan_kpa"], 0.0)

    def test_bertotti_core_loss_monotonic_with_freq_and_flux(self) -> None:
        low = mp.analyze_motor_physics(speed_rpm=100.0, b_peak_t=0.7)
        hi_f = mp.analyze_motor_physics(speed_rpm=600.0, b_peak_t=0.7)
        hi_b = mp.analyze_motor_physics(speed_rpm=600.0, b_peak_t=1.4)
        self.assertGreater(hi_f["bertotti_p_fe_total_w"], low["bertotti_p_fe_total_w"])
        self.assertGreater(hi_b["bertotti_p_fe_total_w"], hi_f["bertotti_p_fe_total_w"])

    def test_ndfeb_demagnetization_n42sh_vs_n45uh(self) -> None:
        sh_hot = mp.analyze_motor_physics(magnet_grade="N42SH", t_mag_c=165.0, h_demag_ka_m=280.0)
        uh_hot = mp.analyze_motor_physics(magnet_grade="N45UH", t_mag_c=165.0, h_demag_ka_m=280.0)
        self.assertFalse(sh_hot["demag_ok"])
        self.assertTrue(uh_hot["demag_ok"])

    def test_kolar_round_dc_link_rms_current_ratio(self) -> None:
        d = mp.analyze_driver_physics(m_idx=0.60, cos_phi=1.0, i_ph_rms_a=20.0)
        self.assertGreaterEqual(d["kolar_ratio_to_iph"], 0.45)
        self.assertLessEqual(d["kolar_ratio_to_iph"], 0.70)

    def test_harnefors_nee_imc_and_phase_margin(self) -> None:
        ok = mp.analyze_driver_physics(f_sw_hz=40_000.0, f_bw_hz=1500.0)
        bad = mp.analyze_driver_physics(f_sw_hz=40_000.0, f_bw_hz=8000.0)
        self.assertGreaterEqual(ok["foc_phase_margin_deg"], 50.0)
        self.assertTrue(ok["foc_pm_ok"])
        self.assertLess(bad["foc_phase_margin_deg"], 45.0)
        self.assertFalse(bad["foc_pm_ok"])

    def test_si_vs_egan_qrr_and_deadtime_scaling(self) -> None:
        gan_300 = mp.analyze_driver_physics(device="egan_fet", deadtime_ns=300.0)
        gan_30 = mp.analyze_driver_physics(device="egan_fet", deadtime_ns=30.0)
        si_200 = mp.analyze_driver_physics(device="si_mosfet", deadtime_ns=200.0)
        self.assertEqual(gan_30["losses_w"]["p_qrr"], 0.0)
        self.assertGreater(si_200["losses_w"]["p_qrr"], 0.0)
        self.assertAlmostEqual(gan_300["losses_w"]["p_deadtime"] / gan_30["losses_w"]["p_deadtime"], 10.0, delta=0.2)

    def test_miller_dv_dt_immunity_gate(self) -> None:
        bad = mp.analyze_driver_physics(device="si_mosfet", r_g_off_ohm=10.0, dv_dt_v_ns=25.0)
        ok = mp.analyze_driver_physics(device="si_mosfet", r_g_off_ohm=1.5, dv_dt_v_ns=25.0)
        self.assertFalse(bad["miller_immune_ok"])
        self.assertTrue(ok["miller_immune_ok"])


if __name__ == "__main__":
    unittest.main()
