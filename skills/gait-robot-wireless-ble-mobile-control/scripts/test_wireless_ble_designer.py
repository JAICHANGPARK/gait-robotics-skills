#!/usr/bin/env python3
"""Unit tests for BLE/Wi-Fi wireless hardware, RF layout & safe mobile-control designer."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wireless_ble_circuit_and_app_designer as wb


class TestWirelessBleDesigner(unittest.TestCase):
    def test_auto_soc_selection_ble_vs_wifi(self) -> None:
        sp_ble = wb.compute_wireless_design("lightweight_hip_qdd", soc="auto", wifi=False)
        self.assertEqual(sp_ble.soc_key, "nrf54l15")
        self.assertLessEqual(sp_ble.burst_peak_ma, 15.0)
        self.assertTrue(sp_ble.all_checks_ok)

        sp_wifi = wb.compute_wireless_design("complete_sci_12dof", soc="auto", wifi=True)
        self.assertEqual(sp_wifi.soc_key, "esp32_c5")
        self.assertTrue(sp_wifi.wifi_enabled)
        self.assertTrue(sp_wifi.all_checks_ok)

        # Legacy profiles remain selectable
        self.assertTrue(wb.compute_wireless_design("lightweight_hip_qdd", soc="nrf52840").all_checks_ok)
        self.assertTrue(wb.compute_wireless_design("complete_sci_12dof", soc="nrf5340").all_checks_ok)
        self.assertTrue(wb.compute_wireless_design("lightweight_hip_qdd", soc="esp32_c6", wifi=True).all_checks_ok)
        self.assertTrue(wb.compute_wireless_design("complete_sci_12dof", soc="esp32_s3", wifi=True).all_checks_ok)

    def test_esp32_burst_regulator_and_brownout_gate(self) -> None:
        ok_sp = wb.compute_wireless_design("complete_sci_12dof", soc="esp32_s3", wifi=True)
        self.assertGreaterEqual(ok_sp.regulator_rated_ma, 1000.0)
        self.assertLess(ok_sp.brownout_droop_mv, 100.0)
        self.assertTrue(ok_sp.regulator_ok)
        self.assertTrue(ok_sp.brownout_ok)

        bad_sp = wb.compute_wireless_design("complete_sci_12dof", soc="esp32_s3", wifi=True, regulator_ma=300.0)
        self.assertFalse(bad_sp.regulator_ok)
        self.assertFalse(bad_sp.all_checks_ok)
        self.assertTrue(any("Undersized 3.3V regulator" in w for w in bad_sp.warnings))

    def test_metal_and_cfrp_enclosure_rf_shielding_gate(self) -> None:
        auto_al = wb.compute_wireless_design("complete_sci_12dof", enclosure="aluminum", antenna="auto")
        self.assertEqual(auto_al.antenna_mode, "ufl_external")
        self.assertGreaterEqual(auto_al.link_margin_db, 15.0)
        self.assertTrue(auto_al.link_ok)

        auto_cfrp = wb.compute_wireless_design("complete_sci_12dof", enclosure="cfrp", antenna="auto")
        self.assertEqual(auto_cfrp.antenna_mode, "ufl_external")
        self.assertTrue(auto_cfrp.link_ok)

        bad_al = wb.compute_wireless_design("complete_sci_12dof", enclosure="aluminum", antenna="pcb_module")
        self.assertFalse(bad_al.link_ok)
        self.assertFalse(bad_al.all_checks_ok)

    def test_rf_em_physics_and_crystal_math(self) -> None:
        sp = wb.compute_wireless_design("lightweight_hip_qdd", soc="nrf52840")
        self.assertGreater(sp.rf_microstrip_50ohm_w_mm, 0.25)
        self.assertLess(sp.rf_microstrip_50ohm_w_mm, 0.60)
        self.assertLessEqual(sp.rf_via_fence_enforced_mm, sp.rf_via_fence_max_mm)
        self.assertLessEqual(sp.rf_via_fence_enforced_mm, 3.5)
        # C1 = C2 = 2 * (CL - Cstray) = 2 * (8.0 - 2.5) = 11.0 pF
        self.assertAlmostEqual(wb.crystal_load_cap_pf(8.0, 2.5), 11.0, places=4)
        self.assertAlmostEqual(sp.crystal_32m_c1_c2_pf, 11.0, places=1)

    def test_exports_all_5_synchronized_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = wb.compute_wireless_design("complete_sci_12dof", soc="auto", wifi=True)
            paths = wb.export_wireless_package(sp, tmp)
            self.assertEqual(len(paths), 5)
            root = Path(tmp)

            # Balanced KiCad 9 schematic S-expression
            sch = (root / "wireless_ble_module.kicad_sch").read_text(encoding="utf-8")
            self.assertEqual(sch.count("("), sch.count(")"))
            self.assertIn("ESP32-C5-WROOM-1", sch)

            # Valid JSON spec and GATT profile
            spec_json = json.loads((root / "wireless_circuit_spec.json").read_text(encoding="utf-8"))
            self.assertTrue(spec_json["all_checks_ok"])
            gatt = json.loads((root / "ble_gatt_profile.json").read_text(encoding="utf-8"))
            self.assertIn("Bluetooth 6.0 / 6.2", gatt["bluetooth_spec"])
            self.assertFalse(gatt["security"]["just_works_allowed"])
            self.assertEqual(gatt["safety_policy"]["disconnect_fallback"], "SAFE_HOLD_STANCE")

            # Valid BOM CSV
            with (root / "wireless_bom.csv").open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertGreaterEqual(len(rows), 7)

    def test_c99_safety_bridge_invariants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = wb.compute_wireless_design("complete_sci_12dof", soc="nrf5340")
            wb.export_wireless_package(sp, tmp)
            hdr = (Path(tmp) / "wireless_safety_bridge.h").read_text(encoding="utf-8")
            self.assertNotIn("malloc(", hdr)
            self.assertNotIn("free(", hdr)
            self.assertIn("gait_ble_crc16_ccitt", hdr)
            self.assertIn("estop_active", hdr)
            self.assertIn("is_standing", hdr)
            self.assertIn("GAIT_MODE_SAFE_HOLD", hdr)
            self.assertIn("#define GAIT_BLE_SCI_SAFE_HOLD    1U", hdr)

    def test_rf_cert_modular_connector_and_sar_backoff_gates(self) -> None:
        bad_sma = wb.compute_wireless_design("complete_sci_12dof", soc="nrf54l15", connector_type="sma_standard")
        self.assertFalse(bad_sma.modular_approval_ok)
        self.assertFalse(bad_sma.all_checks_ok)
        self.assertTrue(any("15.203" in w for w in bad_sma.warnings))

        bad_gain = wb.compute_wireless_design("complete_sci_12dof", soc="nrf54l15", antenna_gain_dbi=6.0)
        self.assertFalse(bad_gain.modular_approval_ok)
        self.assertFalse(bad_gain.all_checks_ok)

        wifi_high = wb.compute_wireless_design(
            "complete_sci_12dof", soc="esp32_c5", wifi=True, body_separation_mm=10.0, tx_power_override_dbm=20.0
        )
        self.assertFalse(wifi_high.sar_exempt_all_regions)
        self.assertGreater(wifi_high.sar_recommended_tx_backoff_db, 6.0)
        self.assertEqual(wifi_high.max_rf_freq_ghz, 5.8)
        self.assertLessEqual(wifi_high.rf_via_fence_max_band_mm, 1.3)

    def test_exported_schematic_and_bom_include_harmonic_filter_swf_and_dtm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = wb.compute_wireless_design("complete_sci_12dof", soc="esp32_c5", wifi=True)
            wb.export_wireless_package(sp, tmp)
            root = Path(tmp)
            sch = (root / "wireless_ble_module.kicad_sch").read_text(encoding="utf-8")
            self.assertEqual(sch.count("("), sch.count(")"))
            self.assertIn("FL_RF", sch)
            self.assertIn("J_SWF", sch)
            self.assertIn("J_DTM", sch)
            self.assertIn("SH_RF", sch)
            with (root / "wireless_bom.csv").open(encoding="utf-8") as fh:
                refs = {r["Ref"] for r in csv.DictReader(fh)}
            for req in ("FL_RF", "J_SWF", "R_RF_JMP", "J_DTM", "SH_RF"):
                self.assertIn(req, refs)


if __name__ == "__main__":
    unittest.main()
