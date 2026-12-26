#!/usr/bin/env python3
"""Unit tests for gait-robot-validation-regulatory scripts (stdlib unittest)."""

from __future__ import annotations

import unittest

from clinical_outcome_analyzer import (
    analyze_session_pair,
    classify_perera_mcid,
    patterson_swing_ratio,
    robinson_si_pct,
)
from vv_fmea_checker import FMEAItem, evaluate_fmea, evaluate_hil_gate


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


if __name__ == "__main__":
    unittest.main()
