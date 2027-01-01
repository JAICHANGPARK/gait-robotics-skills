#!/usr/bin/env python3
"""Unit tests for emc_kc_and_grounding_analyzer.py."""

import tempfile
import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import emc_kc_and_grounding_analyzer as emc


class TestEmcKcAndGrounding(unittest.TestCase):
    def test_five_global_regions_present(self):
        for k in ("KC_Korea", "FCC_USA", "CE_EU", "TELEC_Japan", "SRRC_China"):
            self.assertIn(k, emc.GLOBAL_STANDARDS)

    def test_kc_class_b_emissions_fail_before_pass_after_with_6db_margin(self):
        raw = emc.simulate_radiated_emissions(mitigated=False)
        mit = emc.simulate_radiated_emissions(mitigated=True)
        self.assertFalse(raw["passes_kc_class_b"])
        self.assertTrue(mit["passes_kc_class_b"])
        self.assertTrue(mit["passes_6db_precompliance_margin"])

    def test_medical_y_cap_leakage_1nf_ok_4n7_fail(self):
        ok = emc.analyze_y_cap_leakage(1.0, 240.0, 60.0)
        bad = emc.analyze_y_cap_leakage(4.7, 240.0, 60.0)
        self.assertTrue(ok["passes_100ua_nc"])
        self.assertLess(ok["i_leak_ua"], 100.0)
        self.assertFalse(bad["passes_100ua_nc"])
        self.assertGreater(bad["i_leak_ua"], 400.0)

    def test_grounding_360_shield_and_via_fence(self):
        g = emc.analyze_grounding_and_shield(rf_freq_ghz=2.45, via_pitch_mm=4.0)
        self.assertTrue(g["via_fence_ok_at_2g4"])
        self.assertGreater(g["shield_improvement_db"], 30.0)

    def test_audit_pcb_emc_detects_missing_parts(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gaitlite_4l_sparse.kicad_pcb"
            p.write_text('(kicad_pcb (property "Reference" "R1"))', encoding="utf-8")
            rep = emc.audit_pcb_emc(p)
            self.assertFalse(rep["emc_ready"])
            self.assertIn("common_mode_choke_present", rep["failed_checks"])

    def test_audit_pcb_emc_passes_real_rev33_boards(self):
        scratch = Path.home() / ".gemini" / "antigravity" / "scratch"
        real_boards = [
            scratch / "lightweight-daily-hip-robot/pcb_driver/gaitlite_4l_mainboard.kicad_pcb",
            scratch / "heavy-sci-100kg-robot/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb",
            scratch / "heavy-sci-100kg-robot/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb",
        ]
        for bp in real_boards:
            if bp.exists():
                rep = emc.audit_pcb_emc(bp)
                self.assertTrue(rep["emc_ready"], f"Failed EMC audit on {bp.name}: {rep['failed_checks']}")

    def test_modular_approval_pass_and_sma_or_gain_violation(self):
        ok = emc.evaluate_modular_approval(
            module_certified=True,
            antenna_type="pcb_trace",
            certified_antenna_type="pcb_trace",
            antenna_gain_dbi=2.0,
            certified_max_gain_dbi=2.5,
            connector_type="integrated_pcb",
        )
        self.assertTrue(ok["modular_reuse_valid"])
        self.assertTrue(ok["fcc_15_203_connector_ok"])
        self.assertEqual(len(ok["violations"]), 0)

        bad = emc.evaluate_modular_approval(
            module_certified=True,
            antenna_type="external_whip",
            certified_antenna_type="pcb_trace",
            antenna_gain_dbi=5.0,
            certified_max_gain_dbi=2.5,
            connector_type="sma_standard",
            co_located_tx=True,
        )
        self.assertFalse(bad["modular_reuse_valid"])
        self.assertFalse(bad["fcc_15_203_connector_ok"])
        self.assertGreaterEqual(len(bad["violations"]), 3)
        self.assertTrue(any("SAR summation" in t for t in bad["required_host_tests"]))

    def test_wearable_sar_ble_exempt_vs_wifi_20dbm_requires_backoff(self):
        ble = emc.evaluate_wearable_sar_mpe(band_ghz=2.45, tx_power_dbm=8.0, antenna_gain_dbi=2.0, separation_mm=10.0)
        self.assertTrue(ble["fcc_sar_exempt"])
        self.assertTrue(ble["ce_en62479_sar_exempt"])
        self.assertTrue(ble["kc_rra_sar_exempt"])
        self.assertTrue(ble["all_regions_sar_exempt"])
        self.assertEqual(ble["recommended_tx_backoff_db"], 0.0)

        wifi = emc.evaluate_wearable_sar_mpe(band_ghz=2.45, tx_power_dbm=20.0, antenna_gain_dbi=2.0, separation_mm=10.0)
        self.assertFalse(wifi["fcc_sar_exempt"])
        self.assertFalse(wifi["ce_en62479_sar_exempt"])
        self.assertFalse(wifi["kc_rra_sar_exempt"])
        self.assertFalse(wifi["all_regions_sar_exempt"])
        self.assertGreater(wifi["recommended_tx_backoff_db"], 6.0)

    def test_simultaneous_ble_wifi_collocation_sar_summation(self):
        col = emc.evaluate_wearable_sar_mpe(
            band_ghz=5.5,
            tx_power_dbm=12.0,
            antenna_gain_dbi=2.0,
            separation_mm=10.0,
            co_tx_band_ghz=2.45,
            co_tx_power_dbm=8.0,
        )
        self.assertIsNotNone(col["co_located_tx"])
        self.assertGreater(col["combined_sar_ratio"], 1.0)
        self.assertFalse(col["simultaneous_sar_exempt"])
        self.assertFalse(col["all_regions_sar_exempt"])

    def test_audit_pcb_rf_certification_catches_keepout_intrusion_and_90deg_rf_bend(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_rf.kicad_pcb"
            p.write_text(
                '(kicad_pcb\n'
                '  (net 1 "GND")\n'
                '  (net 2 "RF_ANT_2G4")\n'
                '  (zone (net 0) (keepout (tracks not_allowed) (copperpour not_allowed))\n'
                '    (polygon (pts (xy 10 10) (xy 25 10) (xy 25 20) (xy 10 20))))\n'
                '  (segment (start 5 15) (end 15 15) (width 0.35) (layer "F.Cu") (net 2))\n'
                '  (segment (start 15 15) (end 15 19) (width 0.35) (layer "F.Cu") (net 2))\n'
                ')',
                encoding="utf-8",
            )
            rep = emc.audit_pcb_rf_certification(p, max_freq_ghz=2.45)
            self.assertFalse(rep["rf_cert_ready"])
            self.assertIn("rf_keepout_no_trace_intrusion", rep["failed_checks"])
            self.assertIn("rf_90deg_bend_free", rep["failed_checks"])
            self.assertIn("rf_harmonic_or_pi_match_present", rep["failed_checks"])
            self.assertIn("rf_test_port_present", rep["failed_checks"])

    def test_audit_pcb_rf_certification_passes_complete_rf_board_and_checks_5ghz_via_pitch(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "good_rf.kicad_pcb"
            vias = "\n".join(f'  (via (at {i * 2.5:.2f} 5.0) (size 0.45) (drill 0.2) (net 1))' for i in range(22))
            p.write_text(
                '(kicad_pcb\n'
                '  (net 1 "GND")\n'
                '  (net 2 "RF_ANT_2G4")\n'
                '  (footprint "M" (property "Reference" "U1") (property "Value" "NORA-B206-10B"))\n'
                '  (footprint "F" (property "Reference" "FL_RF1") (property "Value" "2450LP14A100"))\n'
                '  (footprint "J" (property "Reference" "J_SWF1") (property "Value" "MM8130-2600"))\n'
                '  (zone (net 0) (keepout (tracks not_allowed) (copperpour not_allowed))\n'
                '    (polygon (pts (xy 40 30) (xy 55 30) (xy 55 40) (xy 40 40))))\n'
                '  (segment (start 10 10) (end 20 10) (width 0.35) (layer "F.Cu") (net 2))\n'
                '  (segment (start 20 10) (end 25 15) (width 0.35) (layer "F.Cu") (net 2))\n'
                f'{vias}\n'
                ')',
                encoding="utf-8",
            )
            rep_2g4 = emc.audit_pcb_rf_certification(p, max_freq_ghz=2.45)
            self.assertTrue(rep_2g4["rf_cert_ready"], f"Unexpected failures: {rep_2g4['failed_checks']}")
            rep_5g = emc.audit_pcb_rf_certification(p, max_freq_ghz=5.8)
            self.assertFalse(rep_5g["checks"]["rf_via_fence_pitch_ok"])
            self.assertLess(rep_5g["lambda_20_mm"], 1.5)


if __name__ == "__main__":
    unittest.main()
