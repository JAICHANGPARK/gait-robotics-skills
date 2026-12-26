#!/usr/bin/env python3
"""Unit tests for cable_fire_and_protection_validator.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cable_fire_and_protection_validator as cfv


class TestCableFireAndProtection(unittest.TestCase):
    def test_safe_100kg_trunk_awg10_passes(self) -> None:
        r = cfv.validate_cable_segment(10, "ul3135_silicone_200c", 25.0, 50.0, 40.0, crosses_moving_joint=False)
        self.assertTrue(r["ok"])
        self.assertTrue(r["ampacity_ok"])
        self.assertTrue(r["fuse_coord_ok"])
        self.assertTrue(r["i2t_ok"])
        self.assertGreater(r["i2t_margin_ratio"], 10.0)

    def test_unprotected_branch_wire_behind_50a_fuse_fails(self) -> None:
        r = cfv.validate_cable_segment(18, "ul3135_silicone_200c", 5.0, 12.0, 50.0, crosses_moving_joint=True)
        self.assertFalse(r["ok"])
        self.assertFalse(r["fuse_coord_ok"])
        self.assertTrue(any("BRANCH_UNPROTECTED_FIRE_RISK" in f for f in r["flags"]))

    def test_pvc_moving_joint_fails(self) -> None:
        r = cfv.validate_cable_segment(14, "pvc_80c_standard", 12.0, 24.0, 20.0, crosses_moving_joint=True)
        self.assertFalse(r["ok"])
        self.assertTrue(any("PVC_FIRE_FATIGUE_FAIL" in f for f in r["flags"]))
        self.assertTrue(any("NON_FLEX_JOINT_WIRE_FAIL" in f for f in r["flags"]))

    def test_precharge_missing_vs_20ohm(self) -> None:
        bad = cfv.validate_precharge_circuit(48.0, 2200.0, 0.0)
        self.assertFalse(bad["ok"])
        self.assertGreater(bad["i_inrush_without_precharge_a"], 500.0)

        good = cfv.validate_precharge_circuit(48.0, 2200.0, 20.0)
        self.assertTrue(good["ok"])
        self.assertAlmostEqual(good["i_inrush_with_precharge_a"], 2.4, places=2)
        self.assertAlmostEqual(good["charge_time_5tau_ms"], 220.0, places=1)
        self.assertAlmostEqual(good["pulse_energy_j"], 2.53, places=2)

    def test_bad_crimp_vs_good_xt90(self) -> None:
        bad = cfv.validate_connector_crimp("XT60_bad", 30.0, 25.0, 40.0, 20.0)
        self.assertFalse(bad["ok"])
        self.assertAlmostEqual(bad["p_peak_loss_w"], 32.0, places=1)
        self.assertTrue(any("CONNECTOR_MELT_FIRE_RISK" in f for f in bad["flags"]))

        good = cfv.validate_connector_crimp("XT90_good", 45.0, 25.0, 40.0, 0.8)
        self.assertTrue(good["ok"])
        self.assertAlmostEqual(good["p_peak_loss_w"], 1.28, places=2)

    def test_audit_harness_json_flags_thin_branch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "electrical_system_spec.json"
            sp.write_text(
                json.dumps({
                    "battery_pack": {"v_nom_v": 48.0, "recommended_main_fuse_a": 40},
                    "harness_runs": [
                        {"id": "TRUNK", "signal_class": "power", "selected_awg": 10, "i_cont_a": 22.0, "i_peak_a": 45.0, "crosses_moving_joint": False},
                        {"id": "BRAKE_BR", "signal_class": "brake", "selected_awg": 20, "i_cont_a": 2.0, "i_peak_a": 4.0, "crosses_moving_joint": True},
                    ],
                }),
                encoding="utf-8",
            )
            audit = cfv.audit_harness_json(sp)
            self.assertEqual(audit["segments_checked"], 2)
            self.assertIn("BRAKE_BR", audit["branch_segments_needing_local_fuse_or_efuse"])
            self.assertNotIn("TRUNK", audit["branch_segments_needing_local_fuse_or_efuse"])

    def test_audit_harness_nested_sizing_awg_and_local_efuse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "electrical_system_spec.json"
            sp.write_text(
                json.dumps({
                    "battery_pack": {"v_nom_v": 48.0, "recommended_main_fuse_a": 15},
                    "precharge_circuit": {"total_dclink_uf": 2200.0, "r_precharge_ohm": 20.0},
                    "harness_runs": [
                        {"id": "W1", "signal_class": "power", "i_cont_a": 16.0, "i_peak_a": 42.0, "crosses_moving_joint": False, "sizing": {"awg": 10}},
                        {"id": "W4", "signal_class": "brake", "i_cont_a": 2.0, "i_peak_a": 4.0, "crosses_moving_joint": True, "sizing": {"awg": 18}},
                    ],
                }),
                encoding="utf-8",
            )
            before = cfv.audit_harness_json(sp)
            self.assertFalse(before["all_segments_ok_under_main_fuse_only"])
            self.assertEqual(before["segments"][0]["awg"], 10)
            self.assertTrue(before["segments"][0]["ok"])
            self.assertIn("W4", before["branch_segments_needing_local_fuse_or_efuse"])

            data = json.loads(sp.read_text(encoding="utf-8"))
            data["harness_runs"][1]["local_fuse_a"] = 5
            data["harness_runs"][1]["cable_spec"] = "ul3135_silicone_200c"
            sp.write_text(json.dumps(data), encoding="utf-8")
            after = cfv.audit_harness_json(sp)
            self.assertTrue(after["all_segments_ok_under_main_fuse_only"])
            self.assertEqual(after["branch_segments_needing_local_fuse_or_efuse"], [])


if __name__ == "__main__":
    unittest.main()
