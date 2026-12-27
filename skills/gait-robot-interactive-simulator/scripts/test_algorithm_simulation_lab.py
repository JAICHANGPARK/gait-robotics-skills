#!/usr/bin/env python3
"""Unit tests for the 8-suite software algorithm simulation lab (pure Python 3 stdlib)."""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import algorithm_simulation_lab as lab  # noqa: E402
import render_software_algorithm_gifs as gif_r  # noqa: E402


class TestAlgorithmSimulationLab(unittest.TestCase):
    def test_all_8_algorithm_simulations_pass(self) -> None:
        res = lab.run_all_algorithm_simulations("complete_sci_12dof")
        self.assertEqual(res["suites_total"], 8)
        self.assertTrue(res["all_8_algorithms_passed"], res)
        by_id = {s["id"]: s for s in res["suites"]}
        self.assertLess(by_id["ekf_multi_imu"]["kpis"]["ekf_rmse_deg"], 1.0)
        self.assertGreaterEqual(by_id["dob_eso_ctc"]["kpis"]["rejection_pct"], 60.0)
        self.assertLess(by_id["lipm_mpc_asym"]["kpis"]["mpc_zmp_ratio"], 0.85)
        self.assertLess(by_id["hzd_bezier_aan"]["kpis"]["effort_fade_ratio"], 0.45)
        self.assertEqual(by_id["rl_hocbf_shield"]["kpis"]["nan_blocked_count"], 2)
        self.assertEqual(by_id["rl_hocbf_shield"]["kpis"]["rom_violations"], 0)
        self.assertGreaterEqual(by_id["hilo_gpbo_rma"]["kpis"]["cost_reduction_pct"], 20.0)
        self.assertEqual(by_id["vision_terrain_fallback"]["kpis"]["spurious_stair_glare"], 0)
        self.assertEqual(by_id["llm_guardrail_fsm"]["kpis"]["unsafe_or_inj_blocked"], 2)

    def test_algorithm_lab_html_offline_zero_cdn(self) -> None:
        res = lab.run_all_algorithm_simulations("lightweight_daily_hip")
        html = lab.build_algorithm_lab_html(res)
        self.assertIn("<!DOCTYPE html>", html)
        for s in res["suites"]:
            self.assertIn(s["id"], html)
        self.assertIn("chkAlgoOn", html)
        self.assertIn("btnInject", html)
        self.assertIsNone(re.search(r"https?://", html))

    def test_gif_renderer_pure_stdlib_specs_and_trajectories(self) -> None:
        self.assertEqual(len(gif_r.GIF_SPECS), 4)
        ids = {s["id"] for s in gif_r.GIF_SPECS}
        self.assertEqual(
            ids,
            {
                "estimation_and_active_control",
                "rl_hocbf_and_hilo_rma",
                "vision_llm_and_agentic_gate",
                "hmi_3tier_6state_control",
            },
        )
        data = gif_r.build_all_trajectories()
        self.assertTrue(data["lab_data"]["all_8_algorithms_passed"])
        self.assertEqual(len(data["suites_by_id"]), 8)
        self.assertTrue(data["agentic"]["sim_debug"]["converged"])
        self.assertEqual(data["agentic"]["gate_human"]["allowed_stage"], "HUMAN_VERIFIED")
        self.assertEqual(len(data["hmi_timeline"]), 72)
        states = {row["state"] for row in data["hmi_timeline"]}
        self.assertEqual(states, {"OFF", "STAND", "WALK", "PAUSE", "SIT", "E-STOP"})


if __name__ == "__main__":
    unittest.main()
