#!/usr/bin/env python3
"""Unit tests for the Design-Time Agentic Closed-Loop Debug Harness & 3-Stage Gate."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import agentic_closed_loop_debug_harness as ah  # noqa: E402


class TestAgenticClosedLoopDebugHarness(unittest.TestCase):
    def test_edge_case_synthesizer_korean_and_english(self) -> None:
        ko = ah.synthesize_edge_case_scenario("높이 4 cm 현관 문턱 넘기 (85 kg 환자)")
        self.assertEqual(ko["archetype"], "door_threshold")
        self.assertAlmostEqual(ko["params"]["obstacle_h_m"], 0.04, delta=0.001)
        self.assertAlmostEqual(ko["patient_mass_kg"], 85.0, delta=0.1)
        self.assertTrue(ko["mjcf_xml"].startswith("<mujoco model="))

        en = ah.synthesize_edge_case_scenario("Wet hospital tile slip mu=0.18 with 72 kg patient")
        self.assertEqual(en["archetype"], "wet_tile_slip")
        self.assertAlmostEqual(en["params"]["friction_mu"], 0.18, delta=0.001)
        self.assertAlmostEqual(en["patient_mass_kg"], 72.0, delta=0.1)

    def test_closed_loop_heals_failing_baseline_to_pass(self) -> None:
        sc = ah.synthesize_edge_case_scenario("높이 4 cm 현관 문턱 넘기 (80 kg)")
        rep = ah.run_closed_loop_sim_debug(sc, max_iters=8)
        self.assertGreaterEqual(rep["iterations_used"], 2)
        self.assertFalse(rep["iteration_history"][0]["metrics"]["all_invariants_pass"])
        self.assertTrue(rep["converged"])
        self.assertTrue(rep["all_invariants_pass"])

    def test_closed_loop_respects_iec80601_hard_ceilings(self) -> None:
        sc = ah.synthesize_edge_case_scenario("Low chair 36 cm sit-to-stand 100 kg")
        rep = ah.run_closed_loop_sim_debug(sc, max_iters=10)
        self.assertTrue(rep["converged"])
        self.assertLessEqual(rep["final_metrics"]["skin_temp_c"], 41.0)
        self.assertLessEqual(rep["final_metrics"]["svpwm_duty_pct"], 92.0)
        self.assertLessEqual(rep["final_params"]["torque_limit_nm"], sc["invariants"]["max_torque_nm"])

    def test_three_stage_gate_blocks_bypass(self) -> None:
        sc = ah.synthesize_edge_case_scenario("Wet tile slip mu=0.20")
        rep = ah.run_closed_loop_sim_debug(sc, max_iters=8)
        freeze = ah.freeze_controller_bundle(sc, rep)

        # Failed sim blocks everything
        bad_sim = dict(rep, converged=False, all_invariants_pass=False, asme_vv40_corners=0)
        g_blk = ah.evaluate_sim_to_bench_to_human_gate(
            bad_sim,
            bench_report={"torque_cap_scale": 0.25, "estop_sto_ms": 2.0, "torque_rmse_pct": 2.0, "zero_uncommanded_motion": True},
            freeze_manifest=freeze,
            clinician_signoff=True,
        )
        self.assertEqual(g_blk["allowed_stage"], "BLOCKED")
        self.assertEqual(g_blk["max_torque_scale"], 0.0)

        # Good sim without bench -> SIM_ONLY
        g_sim = ah.evaluate_sim_to_bench_to_human_gate(rep)
        self.assertEqual(g_sim["allowed_stage"], "SIM_ONLY")
        self.assertEqual(g_sim["max_torque_scale"], 0.0)

        # Bench > 25% cap rejected
        g_bad_bench = ah.evaluate_sim_to_bench_to_human_gate(
            rep,
            bench_report={"torque_cap_scale": 0.50, "estop_sto_ms": 2.0, "torque_rmse_pct": 2.0, "zero_uncommanded_motion": True},
            freeze_manifest=freeze,
            clinician_signoff=True,
        )
        self.assertEqual(g_bad_bench["allowed_stage"], "SIM_ONLY")

        # Good bench without clinician signoff -> BENCH_25PCT
        g_bench = ah.evaluate_sim_to_bench_to_human_gate(
            rep,
            bench_report={"torque_cap_scale": 0.25, "estop_sto_ms": 2.5, "torque_rmse_pct": 3.0, "zero_uncommanded_motion": True},
            freeze_manifest=freeze,
            clinician_signoff=False,
        )
        self.assertEqual(g_bench["allowed_stage"], "BENCH_25PCT")
        self.assertEqual(g_bench["max_torque_scale"], 0.25)

        # Full pass -> HUMAN_VERIFIED
        g_hum = ah.evaluate_sim_to_bench_to_human_gate(
            rep,
            bench_report={"torque_cap_scale": 0.25, "estop_sto_ms": 2.5, "torque_rmse_pct": 3.0, "zero_uncommanded_motion": True},
            freeze_manifest=freeze,
            clinician_signoff=True,
        )
        self.assertEqual(g_hum["allowed_stage"], "HUMAN_VERIFIED")
        self.assertEqual(g_hum["max_torque_scale"], 1.0)

    def test_runtime_freeze_sha256_integrity(self) -> None:
        sc = ah.synthesize_edge_case_scenario("Elevator gap 35 mm")
        rep = ah.run_closed_loop_sim_debug(sc, max_iters=8)
        freeze = ah.freeze_controller_bundle(sc, rep)
        self.assertTrue(ah.verify_freeze_bundle(freeze))
        self.assertFalse(freeze["online_llm_mutation_allowed"])

        tampered = json.loads(json.dumps(freeze))
        tampered["frozen_params"]["torque_limit_nm"] += 1.0
        self.assertFalse(ah.verify_freeze_bundle(tampered))

    def test_all_6_edge_case_archetypes_converge(self) -> None:
        prompts = [
            "높이 4 cm 현관 문턱 넘기",
            "젖은 병원 타일 미끄러짐 mu=0.20",
            "좁은 계단 회전 18 cm",
            "엘리베이터 문틈 35 mm",
            "낮은 의자 기립 36 cm",
            "측방 밀침 160 N 및 경직",
        ]
        seen = set()
        for p in prompts:
            sc = ah.synthesize_edge_case_scenario(p, patient_mass_kg=85.0)
            seen.add(sc["archetype"])
            rep = ah.run_closed_loop_sim_debug(sc, max_iters=10)
            self.assertTrue(rep["converged"], f"Failed to converge for {sc['archetype']}: {rep['final_metrics']}")
        self.assertEqual(len(seen), 6)

    def test_cli_demo_and_artifact_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            rc = ah.main(["--demo", "--prompt", "높이 4 cm 현관 문턱", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            self.assertTrue((out_dir / "edge_case_scene.xml").is_file())
            self.assertTrue((out_dir / "agentic_debug_report.json").is_file())
            self.assertTrue((out_dir / "agentic_frozen_gate.h").is_file())
            self.assertTrue((out_dir / "agentic_frozen_gate.hpp").is_file())

    def test_c99_and_cpp20_live_compile_and_gate_parity(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        cxx = shutil.which("clang++") or shutil.which("g++")
        if not cc or not cxx:
            self.skipTest("No C/C++ compiler available")

        sc = ah.synthesize_edge_case_scenario("높이 4 cm 현관 문턱 넘기")
        rep = ah.run_closed_loop_sim_debug(sc, max_iters=8)
        freeze = ah.freeze_controller_bundle(sc, rep)

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            ah.emit_c99_header(tdir / "agentic_frozen_gate.h", rep["final_params"], freeze["runtime_weights_frozen_sha256"])
            ah.emit_cpp20_header(tdir / "agentic_frozen_gate.hpp", rep["final_params"], freeze["runtime_weights_frozen_sha256"])

            c_src = tdir / "check.c"
            c_src.write_text(
                r"""#include <assert.h>
#include <math.h>
#include "agentic_frozen_gate.h"
int main(void) {
    afg_decision_t sim = afg_apply_gate(100.0f, 38.0f, 1U, 0U, 1U, 1U);
    assert(sim.active_stage == AFG_STAGE_SIM_ONLY && sim.allowed_torque_nm == 0.0f);
    afg_decision_t bench = afg_apply_gate(100.0f, 38.0f, 1U, 1U, 0U, 0U);
    assert(bench.active_stage == AFG_STAGE_BENCH_25PCT && fabsf(bench.torque_scale - 0.25f) < 0.001f);
    afg_decision_t hum = afg_apply_gate(100.0f, 38.0f, 1U, 1U, 1U, 1U);
    assert(hum.active_stage == AFG_STAGE_HUMAN_VERIFIED && fabsf(hum.allowed_torque_nm - 100.0f) < 0.01f);
    afg_decision_t hot = afg_apply_gate(100.0f, 41.5f, 1U, 1U, 1U, 1U);
    assert(hot.sto_trip == 1U && hot.allowed_torque_nm == 0.0f);
    return 0;
}
""",
                encoding="utf-8",
            )
            subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_src), "-o", str(tdir / "check_c")], check=True)
            subprocess.run([str(tdir / "check_c")], check=True)

            cpp_src = tdir / "check.cpp"
            cpp_src.write_text(
                r"""#include <cassert>
#include <cmath>
#include "agentic_frozen_gate.hpp"
int main() {
    auto bench = gait_agentic::apply_gate(100.0f, 38.0f, true, true, false, false);
    assert(bench.active_stage == gait_agentic::GateStage::Bench25Pct && std::fabs(bench.torque_scale - 0.25f) < 0.001f);
    auto hum = gait_agentic::apply_gate(100.0f, 38.0f, true, true, true, true);
    assert(hum.active_stage == gait_agentic::GateStage::HumanVerified && std::fabs(hum.allowed_torque_nm - 100.0f) < 0.01f);
    auto nan_d = gait_agentic::apply_gate(NAN, 38.0f, true, true, true, true);
    assert(nan_d.sto_trip && nan_d.allowed_torque_nm == 0.0f);
    return 0;
}
""",
                encoding="utf-8",
            )
            subprocess.run([cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_src), "-o", str(tdir / "check_cpp")], check=True)
            subprocess.run([str(tdir / "check_cpp")], check=True)


if __name__ == "__main__":
    unittest.main()
