#!/usr/bin/env python3
"""Unit tests for the 17-PCB (8L/6L/4L/2L) Gait-Exoskeleton EDA, A* Router & True 7-Rule DRC Suite."""

from __future__ import annotations

import re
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

    def test_generates_real_17pcb_kicad_dsn_svg_suite(self) -> None:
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
                "gait_exo_pelvic_hub_8l.dsn",
                "gait_exo_joint_ring_6l.dsn",
                "gait_exo_foot_grf_4l.dsn",
                "gait_exo_crutch_ui_2l.dsn",
                "gait_exo_pelvic_hub_8l.svg",
                "gait_exo_joint_ring_6l.svg",
                "gait_exo_foot_grf_4l.svg",
                "gait_exo_crutch_ui_2l.svg",
                "pcb_layer_by_layer_breakdown.svg",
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

            # Honest 7-rule DRC + Union-Find connectivity gates
            self.assertTrue(report["all_checks_ok"], f"Checks failed: {report}")
            self.assertEqual(report["keepout_violations"], 0)
            self.assertEqual(report["trace_shorts"], 0)
            self.assertEqual(report["pad_trace_shorts"], 0)
            self.assertEqual(report["via_shorts"], 0)
            self.assertEqual(report["footprint_overlaps"], 0)
            self.assertEqual(report["orphan_seg_nets"], 0)
            self.assertEqual(report["single_net_dummy_ics"], 0)
            self.assertEqual(report["drc_errors"], 0, f"DRC errors: {report['per_board_routing_drc']}")
            self.assertEqual(report["unrouted_airwires"], 0, f"Unrouted: {report['per_board_routing_drc']}")

            self.assertEqual(report["total_pcb_instances"], 17)
            self.assertEqual(report["stackup_layers"], [8, 6, 4, 2])
            self.assertEqual(report["total_imu_count"], 15)
            self.assertEqual(report["total_pogo_swd_ports"], 16)
            self.assertTrue(report["pogo_swd_flashing_all_mcus_ok"])
            self.assertGreaterEqual(report["total_routed_segments"], 400)
            self.assertGreaterEqual(report["total_vias"], 200)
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

            # Verify REAL KiCad 9 .kicad_pcb contents (never hardcoded (net 1) or padless shells!)
            for pcb_name in expected[3:7]:
                txt = (root / pcb_name).read_text(encoding="utf-8")
                self.assertEqual(txt.count("("), txt.count(")"), f"Unbalanced parens in {pcb_name}")
                self.assertIn('(net 1 "', txt, f"Missing net declarations in {pcb_name}")
                self.assertIn('(pad "', txt, f"Missing pads inside footprints in {pcb_name}")
                self.assertIn('(fp_rect ', txt, f"Missing silkscreen/courtyard rects in {pcb_name}")
                seg_nets = set(re.findall(r'\(segment\b.*?\(net (\d+)\)', txt))
                self.assertGreater(len(seg_nets), 3, f"Expected multiple routed net IDs in {pcb_name}, got {seg_nets}")

            # Verify populated KiCad 9 .kicad_sch (real lib_symbols + instance properties)
            for sch_name in expected[:3]:
                txt = (root / sch_name).read_text(encoding="utf-8")
                self.assertEqual(txt.count("("), txt.count(")"), f"Unbalanced parens in {sch_name}")
                self.assertIn('(lib_symbols\n    (symbol ', txt, f"Empty lib_symbols in {sch_name}")
                self.assertIn('(property "Reference"', txt, f"Missing Reference property in {sch_name}")

            # Verify valid Specctra .dsn exports
            for dsn_name in expected[7:11]:
                txt = (root / dsn_name).read_text(encoding="utf-8")
                self.assertEqual(txt.count("("), txt.count(")"), f"Unbalanced parens in {dsn_name}")
                self.assertIn("(pcb ", txt)
                self.assertIn("(network", txt)
                self.assertIn('(net "', txt)

            # Verify valid SVG renders
            for svg_name in expected[11:16]:
                txt = (root / svg_name).read_text(encoding="utf-8")
                self.assertIn("<svg", txt)
                self.assertIn("</svg>", txt)

    def test_exact_connector_and_wheatstone_pin_counts_and_real_nets(self) -> None:
        m = eda.build_full_model(hub_layers=8, wireless_ic="nrf54l15")
        for key in ("pelvic_hub", "joint_ring", "foot_grf", "crutch_ui"):
            b = m[key]
            for fp in b["footprints"]:
                val_u = fp["value"].upper()
                fpt_u = fp["footprint"].upper()
                if "4P" in fpt_u or "4P" in val_u or fp["ref"] == "J14":
                    self.assertEqual(len(fp["pads"]), 4, f"{fp['ref']} should have 4 pads")
                if "6P" in fpt_u or "6P" in val_u:
                    self.assertEqual(len(fp["pads"]), 6, f"{fp['ref']} should have 6 pads")
                if fp["ref"].startswith("S_"):
                    self.assertEqual(len(fp["pads"]), 4, f"Wheatstone {fp['ref']} should have 4 pads")

        hub = m["pelvic_hub"]
        ring = m["joint_ring"]
        for lyr in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"):
            self.assertTrue(any(s["layer"] == lyr for s in hub["segments"]) or any(z["layer"] == lyr for z in hub["zones"]))
        for lyr in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"):
            self.assertTrue(any(s["layer"] == lyr for s in ring["segments"]) or any(z["layer"] == lyr for z in ring["zones"]))
        self.assertTrue(any(s["net"].startswith("H7_LAN_HBI_") for s in hub["segments"]))
        self.assertTrue(any(s["net"].startswith("G4_DRV_PWM_") for s in ring["segments"]))
        self.assertTrue(any(s["net"].startswith("G4_ECAT_SPI_") for s in ring["segments"]))
        rep = eda.verify_suite(m)
        self.assertTrue(rep["inline_phase_sensing_ok"])
        self.assertTrue(rep["regen_tvs_present"])
        self.assertTrue(rep["ntc_thermal_foldback_present"])
        self.assertTrue(rep["rs422_dual_encoder_ok"])

    def test_4layer_esp32c5_stackup_faithful(self) -> None:
        m_esp = eda.build_full_model(hub_layers=4, wireless_ic="esp32c5")
        r_esp = eda.verify_suite(m_esp)
        hub = m_esp["pelvic_hub"]
        self.assertEqual(hub["layer_count"], 4)
        valid = {l[0] for l in hub["stackup"]}
        for s in hub["segments"]:
            self.assertIn(s["layer"], valid, f"Segment on non-existent layer {s['layer']}")
        for z in hub["zones"]:
            self.assertIn(z["layer"], valid, f"Zone on non-existent layer {z['layer']}")
        self.assertTrue(r_esp["all_checks_ok"], f"ESP32-C5 4L checks failed: {r_esp}")


if __name__ == "__main__":
    unittest.main()
