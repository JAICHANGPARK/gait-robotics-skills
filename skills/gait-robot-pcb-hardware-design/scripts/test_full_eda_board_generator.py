#!/usr/bin/env python3
"""Unit tests for the 17-PCB (8L/6L/4L/2L) Gait-Exoskeleton EDA, IMU, BLE/RF & PDN Suite."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_eda_board_generator as eda


class TestGaitExo17PcbEdaSuite(unittest.TestCase):
    def test_physics_em_rf_and_pdn(self) -> None:
        ph = eda.compute_physics_and_em_signoff(wireless_ic="nrf54l15")
        self.assertGreater(ph["skin_depth_40khz_um"], 105.0)
        self.assertLess(ph["skin_depth_20mhz_um"], 20.0)
        self.assertTrue(ph["si_impedance_length_match_ok"], f"Bad Zdiff: {ph}")
        self.assertTrue(ph["rf_impedance_and_link_ok"], f"Bad RF CPWG/Link: {ph}")
        self.assertGreaterEqual(ph["rf_link_margin_db"], 20.0)
        self.assertTrue(ph["pdn_decoupling_ok"], f"Bad PDN: {ph}")
        self.assertLess(ph["pdn_z_1mhz_mohm"], ph["pdn_z_target_3v3_mohm"])
        self.assertLess(ph["pdn_z_20mhz_mohm"], ph["pdn_z_target_3v3_mohm"])
        self.assertTrue(ph["v_ds_derating_ok"], f"Bad Vds: {ph}")
        self.assertTrue(ph["lc_emi_ok"])
        self.assertTrue(ph["via_fence_ok"])
        self.assertGreater(ph["grf_snr_db"], 90.0)
        self.assertTrue(ph["connector_derating_all_pass"], f"Connector failed: {ph['connector_derating_table']}")
        self.assertLess(ph["leg_vdrop_pct"], 1.0)

    def test_power_tree_and_wireless_profiles(self) -> None:
        for wic, min_rf_a in [("nrf54l15", 0.30), ("esp32c5", 1.00), ("nrf52840", 0.30), ("esp32s3", 1.00)]:
            pwr = eda.compute_power_tree_budget("hybrid", wireless_ic=wic)
            self.assertTrue(pwr["all_regulators_ok"], f"Regulator failed ({wic}): {pwr['regulators']}")
            r33 = next(r for r in pwr["regulators"] if r["rail"] == "3V3_DIG")
            rrf = next(r for r in pwr["regulators"] if r["rail"] == "3V3_RF")
            self.assertGreater(r33["i_load_a"], 1.5)
            self.assertGreaterEqual(r33["i_rated_a"], 3.0)
            self.assertGreaterEqual(rrf["i_rated_a"], min_rf_a)
            self.assertGreaterEqual(rrf["i_rated_a"], rrf["i_peak_a"] * 1.25)
            self.assertGreater(pwr["battery_pack_spec"]["est_runtime_h"], 3.5)
            self.assertGreater(pwr["ac_mains_spec"]["i_110vac_avg_a"], pwr["ac_mains_spec"]["i_220vac_avg_a"])

    def test_generates_17pcb_imu_ble_pdn_suite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = eda.generate_full_eda_package(tmp, hub_layers=8, wireless_ic="nrf54l15")
            root = Path(tmp)
            expected = [
                "01_PelvicHub_8L_Power_STO_EMC.kicad_sch",
                "02_JointRing_6L_FOC_Snubber_Brake.kicad_sch",
                "03_FootGRF_4L_Crutch_2L_Analog.kicad_sch",
                "gait_exo_pelvic_hub_8l.kicad_pcb",
                "gait_exo_joint_ring_6l.kicad_pcb",
                "gait_exo_foot_grf_4l.kicad_pcb",
                "gait_exo_crutch_ui_2l.kicad_pcb",
                "board_model.json",
                "physics_em_signoff.json",
                "power_tree_budget.json",
                "erc_drc_verification_report.json",
                "bom_jlcpcb.csv",
                "cpl_pick_and_place.csv",
            ]
            for name in expected:
                p = root / name
                self.assertTrue(p.exists(), f"Missing {name}")
                self.assertGreater(p.stat().st_size, 150, f"Too small: {name}")

            self.assertTrue(report["all_checks_ok"], f"Checks failed: {report}")
            self.assertEqual(report["total_pcb_instances"], 17)
            self.assertEqual(report["stackup_layers"], [8, 6, 4, 2])
            self.assertEqual(report["total_imu_count"], 15)
            self.assertEqual(report["total_pogo_swd_ports"], 16)
            self.assertTrue(report["pogo_swd_flashing_all_mcus_ok"])
            self.assertGreaterEqual(report["total_routed_segments"], 500)
            self.assertGreaterEqual(report["total_vias"], 350)
            self.assertEqual(report["drc_errors"], 0, f"DRC errors: {report['per_board_routing_drc']}")
            self.assertEqual(report["unrouted_airwires"], 0, f"Unrouted: {report['per_board_routing_drc']}")
            self.assertTrue(report["imu_15x_distributed_ok"])
            self.assertTrue(report["wireless_ble_rf_present"])
            self.assertTrue(report["rf_keepout_clear_of_mopp"])
            self.assertTrue(report["rf_impedance_and_link_ok"])
            self.assertTrue(report["pdn_decoupling_ok"])
            self.assertGreaterEqual(report["unique_capacitor_count"], 140)
            self.assertGreaterEqual(report["total_robot_capacitor_count"], 700)
            self.assertTrue(report["hollow_bore_26mm_ok"])
            self.assertTrue(report["mopp_slot_verified"])
            self.assertTrue(report["dual_sto_relays_present"])
            self.assertTrue(report["holding_brake_present"])
            self.assertTrue(report["foot_grf_4ch_present"])
            self.assertTrue(report["star_tie_and_emc_present"])
            self.assertTrue(report["zero_hobby_parts"])
            self.assertTrue(report["connector_derating_all_pass"])

            for kf in expected[:7]:
                txt = (root / kf).read_text(encoding="utf-8")
                self.assertEqual(txt.count("("), txt.count(")"), f"Unbalanced parens in {kf}")

        # Verify esp32c5 (Wi-Fi 6 + BLE 6.0) + configurable --layers 4 pass all checks too
        m_esp = eda.build_full_model(hub_layers=4, wireless_ic="esp32c5")
        r_esp = eda.verify_suite(m_esp)
        self.assertEqual(m_esp["pelvic_hub"]["layer_count"], 4)
        self.assertTrue(r_esp["all_checks_ok"], f"ESP32-C5 checks failed: {r_esp}")


    def test_all_copper_layers_populated_and_chip_to_chip_routed(self) -> None:
        m = eda.build_full_model(hub_layers=8, wireless_ic="nrf54l15")
        hub = m["pelvic_hub"]
        ring = m["joint_ring"]
        for lyr in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"):
            has_segs = any(s["layer"] == lyr for s in hub["segments"])
            has_zone = any(z["layer"] == lyr for z in hub["zones"])
            self.assertTrue(has_segs or has_zone, f"PelvicHub-8L layer {lyr} is empty!")
        for lyr in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
            has_segs = any(s["layer"] == lyr for s in ring["segments"])
            has_zone = any(z["layer"] == lyr for z in ring["zones"])
            self.assertTrue(has_segs or has_zone, f"JointRing-6L layer {lyr} is empty!")
        self.assertTrue(any(s["net"].startswith("H7_LAN_HBI_") for s in hub["segments"]))
        self.assertTrue(any(s["net"].startswith("G4_DRV_PWM_") for s in ring["segments"]))
        self.assertTrue(any(s["net"].startswith("G4_ECAT_SPI_") for s in ring["segments"]))
        self.assertFalse(any(s["net"] == "B_BUS" for s in hub["segments"]))


if __name__ == "__main__":
    unittest.main()
