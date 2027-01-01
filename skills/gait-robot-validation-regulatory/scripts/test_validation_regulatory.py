#!/usr/bin/env python3
"""Unit tests for gait-robot-validation-regulatory scripts (stdlib unittest)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from clinical_outcome_analyzer import (
    analyze_session_pair,
    classify_perera_mcid,
    patterson_swing_ratio,
    robinson_si_pct,
)
from vv_fmea_checker import (
    FMEAItem,
    evaluate_fmea,
    evaluate_hil_gate,
    evaluate_human_interface_biomech_gate,
    evaluate_iso5363_walking_raca_gate,
    evaluate_structural_prehuman_gate,
)


class TestValidationRegulatory(unittest.TestCase):
    def test_fmea_pass_and_unacceptable_detection(self) -> None:
        ok_items = [FMEAItem("H-1", "Over-torque", 5, 3, 5, 1, "STO + clamp")]
        self.assertTrue(evaluate_fmea(ok_items)["all_acceptable"])

        bad_items = [FMEAItem("H-2", "Unmitigated burn", 4, 4, 4, 3, "None")]
        res = evaluate_fmea(bad_items)
        self.assertFalse(res["all_acceptable"])
        self.assertIn("H-2", res["unacceptable_ids"])

    def test_hil_gate_pass_and_failure_flags(self) -> None:
        ok = evaluate_hil_gate(0.18, 2.9, 0.32, 38.4, 22.0, is_qdd=True)
        self.assertTrue(ok["gate_passed"])

        bad = evaluate_hil_gate(0.75, 6.2, 0.85, 44.5, 65.0, is_qdd=True)
        self.assertFalse(bad["gate_passed"])
        self.assertIn("skin_temp_ok", bad["failed_checks"])
        self.assertIn("estop_latency_ok", bad["failed_checks"])

    def test_clinical_outcomes_and_mcid(self) -> None:
        self.assertEqual(classify_perera_mcid(0.02), "BELOW_MCID")
        self.assertEqual(classify_perera_mcid(0.05), "SMALL_MCID")
        self.assertEqual(classify_perera_mcid(0.12), "SUBSTANTIAL_MCID")
        self.assertAlmostEqual(robinson_si_pct(0.4, 0.4), 0.0, places=6)
        self.assertAlmostEqual(patterson_swing_ratio(0.5, 0.4), 1.25, places=6)

        pair = analyze_session_pair(
            pre_speed_m_s=0.62,
            post_speed_m_s=0.75,
            pre_swing_l_r_s=(0.48, 0.36),
            post_swing_l_r_s=(0.44, 0.41),
            pre_mtc_cm=[0.9, 1.1, 1.6],
            post_mtc_cm=[1.7, 1.9, 2.0],
        )
        self.assertEqual(pair["speed_10mwt"]["mcid_class"], "SUBSTANTIAL_MCID")
        self.assertTrue(pair["robinson_si_pct"]["improved"])
        self.assertTrue(pair["patterson_swing_ratio"]["improved"])
        self.assertEqual(pair["mtc"]["post"]["risk_rate_pct"], 0.0)


    def test_structural_prehuman_gate(self) -> None:
        ok = evaluate_structural_prehuman_gate(
            min_static_sf=3.15,
            min_fatigue_1e7_sf=2.02,
            fea_completed=True,
            dummy_static_2p5bw_passed=True,
            dummy_fatigue_1m_passed=True,
            uses_3dp_thermoplastic_load_bearing=False,
        )
        self.assertTrue(ok["gate_passed"])

        bad_3dp = evaluate_structural_prehuman_gate(
            min_static_sf=3.5,
            min_fatigue_1e7_sf=2.0,
            fea_completed=True,
            dummy_static_2p5bw_passed=True,
            dummy_fatigue_1m_passed=True,
            uses_3dp_thermoplastic_load_bearing=True,
        )
        self.assertFalse(bad_3dp["gate_passed"])
        self.assertIn("no_3dp_load_bearing_ok", bad_3dp["failed_checks"])

        bad_pending = evaluate_structural_prehuman_gate(
            min_static_sf=2.1,
            min_fatigue_1e7_sf=1.2,
            fea_completed=False,
            dummy_static_2p5bw_passed=False,
            dummy_fatigue_1m_passed=False,
        )
        self.assertFalse(bad_pending["gate_passed"])
        self.assertIn("static_sf_ok", bad_pending["failed_checks"])
        self.assertIn("fatigue_1e7_sf_ok", bad_pending["failed_checks"])
        self.assertIn("fea_3d_completed_ok", bad_pending["failed_checks"])
        self.assertIn("dummy_static_2p5bw_ok", bad_pending["failed_checks"])
        self.assertIn("dummy_fatigue_1m_ok", bad_pending["failed_checks"])

    def test_iso5363_and_human_interface_biomech_gates(self) -> None:
        iso_ok = evaluate_iso5363_walking_raca_gate(1.2, 1_000_000, 1_000_000)
        self.assertTrue(iso_ok["gate_passed"])
        iso_bad = evaluate_iso5363_walking_raca_gate(2.5, 500_000, 800_000)
        self.assertFalse(iso_bad["gate_passed"])
        self.assertEqual(len(iso_bad["failed_checks"]), 3)

        bio_ok = evaluate_human_interface_biomech_gate(3.5, 22.0, 2.0, True, 59.0, insensate_user=True)
        self.assertTrue(bio_ok["gate_passed"])
        bio_bad = evaluate_human_interface_biomech_gate(5.5, 30.0, 12.0, False, 72.0, insensate_user=True)
        self.assertFalse(bio_bad["gate_passed"])
        self.assertEqual(len(bio_bad["failed_checks"]), 5)

    def test_spec_json_cli(self) -> None:
        script = str(Path(__file__).resolve().parent / "vv_fmea_checker.py")
        payload = {
            "iso5363_gate": {
                "joint_pos_error_deg": 1.1,
                "actuated_durability_cycles": 1_200_000,
                "support_durability_cycles": 1_200_000,
            },
            "biomech_interface_gate": {
                "sustained_cuff_pressure_kpa": 3.2,
                "peak_cuff_pressure_kpa": 18.0,
                "min_exposed_gap_mm": 2.0,
                "rotating_joints_guarded": True,
                "acoustic_noise_dba": 56.0,
                "insensate_user": True,
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "spec.json"
            out = Path(tmp) / "out.json"
            sp.write_text(json.dumps(payload), encoding="utf-8")
            subprocess.run([sys.executable, script, "--spec-json", str(sp), "--out", str(out)], check=True)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(data["iso5363_gate"]["gate_passed"])
            self.assertTrue(data["biomech_interface_gate"]["gate_passed"])


if __name__ == "__main__":
    unittest.main()
