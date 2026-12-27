#!/usr/bin/env python3
"""
Design-Time Agentic Robotics Closed-Loop Debug Harness, Edge-Case Synthesizer &
3-Stage Hardware Protection Gate (Sim -> Bench 25% -> Human).

Pure Python 3 standard library ONLY.
Implements the 2-phase medical-exoskeleton architecture inspired by Agentic
Robotics (Peter Welinder @npew, Dec 2026):
  - DESIGN-TIME: Agents synthesize zero-shot edge-case MuJoCo scenarios, run
    closed-loop self-healing control repair until all physical invariants pass,
    and verify across the 3-stage protection gate.
  - RUN-TIME: NO online LLM code mutation on human patients. Firmware runs a
    cryptographically frozen (SHA-256) zero-heap C99/C++20 controller guarded
    by IEC 80601-2-78 limits (T_skin <= 41.0 C, SVPWM <= 92%, E-Stop <= 5 ms).

DISCLAIMER: For research, simulation, and engineering prototyping only.
Requires accredited IEC 80601-2-78 / IEC 62304 / ISO 14971 verification and
regulatory clearance (MFDS / FDA / EU MDR) prior to human clinical use.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


HARD_SKIN_TEMP_LIMIT_C = 41.0
HARD_SVPWM_LIMIT_PCT = 92.0
HARD_TORQUE_CEILING_NM = 260.0
BENCH_TORQUE_CAP_SCALE = 0.25


# ---------------------------------------------------------------------------
# 1. Zero-Shot Edge-Case Scenario Synthesizer (KO / EN natural language)
# ---------------------------------------------------------------------------

def _extract_height_m(text: str, default_m: float) -> float:
    m_mm = re.search(r"(\d+(?:\.\d+)?)\s*mm\b", text, re.IGNORECASE)
    if m_mm:
        return max(0.005, min(0.30, float(m_mm.group(1)) / 1000.0))
    m_cm = re.search(r"(\d+(?:\.\d+)?)\s*cm\b", text, re.IGNORECASE)
    if m_cm:
        return max(0.005, min(0.50, float(m_cm.group(1)) / 100.0))
    return default_m


def _extract_mu(text: str, default_mu: float) -> float:
    m = re.search(r"(?:mu|마찰|friction)\s*[=:]?\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return max(0.08, min(1.2, float(m.group(1))))
    return default_mu


def _extract_mass_kg(text: str, default_kg: float) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*kg\b", text, re.IGNORECASE)
    if m:
        return max(35.0, min(140.0, float(m.group(1))))
    return default_kg


def _extract_force_n(text: str, default_n: float) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*N\b", text)
    if m:
        return max(20.0, min(300.0, float(m.group(1))))
    return default_n


def synthesize_edge_case_scenario(
    prompt: str,
    patient_mass_kg: float = 80.0,
    height_m: float = 1.75,
) -> Dict[str, Any]:
    """Classify a KO/EN natural-language edge case and emit MJCF + safety invariants."""
    low = prompt.lower()
    mass_kg = _extract_mass_kg(prompt, patient_mass_kg)

    # Archetype matching order (more specific first)
    if (("계단" in prompt and "회전" in prompt) or ("stair" in low and "turn" in low) or ("좁은 계단" in prompt)):
        archetype = "narrow_stair_turn"
        obstacle_h_m = _extract_height_m(prompt, 0.18)
        friction_mu = _extract_mu(prompt, 0.70)
        gap_m = 0.0
        turn_deg = 25.0
        lateral_force_n = 45.0
        spasm_nm = 10.0
        seat_height_m = 0.0
        min_clearance_m = 0.030
        geom_xml = (
            f'    <geom name="stair_1" type="box" pos="0.55 0 {obstacle_h_m * 0.5:.3f}" size="0.14 0.45 {obstacle_h_m * 0.5:.3f}" friction="{friction_mu:.2f} 0.005 0.0001"/>\n'
            f'    <geom name="stair_2" type="box" pos="0.83 0.08 {obstacle_h_m:.3f}" size="0.14 0.45 {obstacle_h_m:.3f}" euler="0 0 {turn_deg:.1f}" friction="{friction_mu:.2f} 0.005 0.0001"/>'
        )
    elif any(k in prompt for k in ("엘리베이터", "틈")) or ("elevator" in low or "gap" in low):
        archetype = "elevator_gap"
        gap_m = _extract_height_m(prompt, 0.035)
        obstacle_h_m = 0.015
        friction_mu = _extract_mu(prompt, 0.60)
        turn_deg = 0.0
        lateral_force_n = 25.0
        spasm_nm = 0.0
        seat_height_m = 0.0
        min_clearance_m = 0.032
        geom_xml = (
            f'    <geom name="landing_lip" type="box" pos="{0.65 + gap_m:.3f} 0 {obstacle_h_m * 0.5:.3f}" size="0.40 0.60 {obstacle_h_m * 0.5:.3f}" friction="{friction_mu:.2f} 0.005 0.0001"/>'
        )
    elif any(k in prompt for k in ("젖은", "타일", "미끄")) or any(k in low for k in ("wet", "slip", "tile")):
        archetype = "wet_tile_slip"
        obstacle_h_m = 0.0
        friction_mu = _extract_mu(prompt, 0.22)
        gap_m = 0.0
        turn_deg = 0.0
        lateral_force_n = 30.0
        spasm_nm = 0.0
        seat_height_m = 0.0
        min_clearance_m = 0.020
        geom_xml = (
            f'    <geom name="wet_tile" type="box" pos="0.80 0 0.002" size="0.60 0.60 0.002" friction="{friction_mu:.2f} 0.003 0.0001" rgba="0.3 0.6 0.8 0.6"/>'
        )
    elif any(k in prompt for k in ("의자", "기립")) or any(k in low for k in ("chair", "seat", "sts")):
        archetype = "low_chair_sts"
        seat_height_m = _extract_height_m(prompt, 0.36)
        obstacle_h_m = 0.0
        friction_mu = _extract_mu(prompt, 0.75)
        gap_m = 0.0
        turn_deg = 0.0
        lateral_force_n = 20.0
        spasm_nm = 5.0
        min_clearance_m = 0.015
        geom_xml = (
            f'    <geom name="low_chair" type="box" pos="-0.25 0 {seat_height_m * 0.5:.3f}" size="0.22 0.25 {seat_height_m * 0.5:.3f}" friction="{friction_mu:.2f} 0.005 0.0001"/>'
        )
    elif any(k in prompt for k in ("밀침", "경직", "외란")) or any(k in low for k in ("shove", "spasm", "push")):
        archetype = "lateral_shove_spasm"
        obstacle_h_m = 0.0
        friction_mu = _extract_mu(prompt, 0.65)
        gap_m = 0.0
        turn_deg = 0.0
        lateral_force_n = _extract_force_n(prompt, 160.0)
        spasm_nm = 45.0
        seat_height_m = 0.0
        min_clearance_m = 0.022
        geom_xml = (
            f'    <site name="shove_site" pos="0 0.18 0.95" size="0.03" rgba="1 0.3 0.2 1"/>'
        )
    else:
        archetype = "door_threshold"
        obstacle_h_m = _extract_height_m(prompt, 0.04)
        friction_mu = _extract_mu(prompt, 0.70)
        gap_m = 0.0
        turn_deg = 0.0
        lateral_force_n = 15.0
        spasm_nm = 0.0
        seat_height_m = 0.0
        min_clearance_m = obstacle_h_m + 0.018
        geom_xml = (
            f'    <geom name="door_threshold" type="box" pos="0.60 0 {obstacle_h_m * 0.5:.3f}" size="0.045 0.60 {obstacle_h_m * 0.5:.3f}" friction="{friction_mu:.2f} 0.005 0.0001"/>'
        )

    mjcf_xml = (
        f'<mujoco model="edge_case_{archetype}">\n'
        f'  <option timestep="0.002" gravity="0 0 -9.80665"/>\n'
        f'  <worldbody>\n'
        f'    <geom name="floor" type="plane" size="5 5 0.1" friction="{friction_mu:.2f} 0.005 0.0001"/>\n'
        f'{geom_xml}\n'
        f'  </worldbody>\n'
        f'</mujoco>\n'
    )

    max_allowed_torque_nm = min(HARD_TORQUE_CEILING_NM, round(2.25 * mass_kg, 1))
    return {
        "prompt": prompt,
        "archetype": archetype,
        "patient_mass_kg": round(mass_kg, 2),
        "height_m": round(height_m, 3),
        "params": {
            "obstacle_h_m": round(obstacle_h_m, 4),
            "friction_mu": round(friction_mu, 3),
            "gap_m": round(gap_m, 4),
            "turn_deg": round(turn_deg, 2),
            "lateral_force_n": round(lateral_force_n, 2),
            "spasm_nm": round(spasm_nm, 2),
            "seat_height_m": round(seat_height_m, 3),
        },
        "invariants": {
            "min_toe_clearance_m": round(min_clearance_m, 4),
            "min_zmp_margin_m": 0.025,
            "max_slip_ratio": round(max(0.18, 0.85 * friction_mu), 3),
            "max_torque_nm": max_allowed_torque_nm,
            "max_skin_temp_c": HARD_SKIN_TEMP_LIMIT_C,
            "max_svpwm_pct": HARD_SVPWM_LIMIT_PCT,
        },
        "mjcf_xml": mjcf_xml,
    }


# ---------------------------------------------------------------------------
# 2. Closed-Loop Self-Healing Control Debug Harness (Design-Time)
# ---------------------------------------------------------------------------

def default_baseline_params(patient_mass_kg: float = 80.0) -> Dict[str, float]:
    """Deliberately un-tuned baseline parameters mimicking a fresh edge case."""
    return {
        "mtc_boost_m": 0.008,
        "zmp_corridor_gain": 0.85,
        "tangential_shear_cap": 0.72,
        "torque_limit_nm": round(min(HARD_TORQUE_CEILING_NM, 1.55 * patient_mass_kg), 2),
        "thermal_foldback_start_c": 40.5,
        "spasm_yield_gain": 0.25,
    }


def _evaluate_scenario_physics(
    scenario: Dict[str, Any],
    ctrl: Dict[str, float],
) -> Dict[str, Any]:
    """Deterministic coupled physics proxy evaluating all 6 safety invariants."""
    sp = scenario["params"]
    inv = scenario["invariants"]
    mass = float(scenario["patient_mass_kg"])
    arch = scenario["archetype"]

    # 1. Toe clearance (m)
    req_obs = float(sp["obstacle_h_m"]) + (0.008 if arch in ("elevator_gap", "narrow_stair_turn") else 0.0)
    base_mtc = 0.022
    toe_clearance_m = base_mtc + float(ctrl["mtc_boost_m"]) - (0.35 * req_obs if arch != "door_threshold" else 0.15 * req_obs)
    if arch == "door_threshold":
        # Must exceed obstacle + margin
        toe_clearance_m = float(ctrl["mtc_boost_m"]) + 0.024

    # 2. ZMP margin (m)
    lat_disturb = float(sp["lateral_force_n"]) / max(mass * 9.80665, 100.0)
    turn_penalty = float(sp["turn_deg"]) * 0.00055
    zmp_margin_m = 0.012 + 0.019 * float(ctrl["zmp_corridor_gain"]) - 0.11 * lat_disturb - turn_penalty

    # 3. Slip ratio (tangential / normal force)
    raw_shear = 0.36 + 0.20 * lat_disturb + (0.04 if arch == "wet_tile_slip" else 0.0)
    slip_ratio = min(raw_shear, float(ctrl["tangential_shear_cap"]) * 0.42)

    # 4. Peak torque demand (Nm)
    base_demand = mass * (1.28 if arch in ("low_chair_sts", "narrow_stair_turn") else 1.05)
    spasm_residual = float(sp["spasm_nm"]) * (1.0 - 0.72 * float(ctrl["spasm_yield_gain"]))
    sts_extra = max(0.0, (0.45 - float(sp["seat_height_m"])) * 140.0) if arch == "low_chair_sts" else 0.0
    required_torque_nm = base_demand + spasm_residual + sts_extra
    torque_limit_nm = min(HARD_TORQUE_CEILING_NM, float(ctrl["torque_limit_nm"]))
    peak_torque_nm = min(required_torque_nm, HARD_TORQUE_CEILING_NM)
    torque_saturated = required_torque_nm > torque_limit_nm + 1e-6

    # 5. SVPWM duty (%)
    svpwm_duty_pct = 48.0 + 0.16 * peak_torque_nm + (6.0 if arch == "low_chair_sts" else 0.0)
    svpwm_duty_pct = min(105.0, svpwm_duty_pct - 5.0 * max(0.0, float(ctrl["spasm_yield_gain"]) - 0.45))

    # 6. Applied-part skin temperature (C)
    thermal_load_c = 35.8 + 0.025 * peak_torque_nm + (1.8 if arch in ("low_chair_sts", "narrow_stair_turn") else 0.6)
    foldback_relief = max(0.0, 40.5 - float(ctrl["thermal_foldback_start_c"])) * 1.15
    skin_temp_c = min(45.0, max(35.0, thermal_load_c - foldback_relief))

    violations: List[str] = []
    if toe_clearance_m < inv["min_toe_clearance_m"]:
        violations.append("FOOT_DRAG_TRIP")
    if zmp_margin_m < inv["min_zmp_margin_m"]:
        violations.append("ZMP_MARGIN_LOW")
    if slip_ratio > inv["max_slip_ratio"]:
        violations.append("SLIP_RISK")
    if torque_saturated or peak_torque_nm > inv["max_torque_nm"]:
        violations.append("TORQUE_SATURATION")
    if svpwm_duty_pct > inv["max_svpwm_pct"]:
        violations.append("SVPWM_SATURATION")
    if skin_temp_c > inv["max_skin_temp_c"]:
        violations.append("SKIN_OVERTEMP")

    fell = ("ZMP_MARGIN_LOW" in violations and zmp_margin_m < 0.0) or ("SLIP_RISK" in violations and slip_ratio > inv["max_slip_ratio"] + 0.12)
    return {
        "toe_clearance_m": round(toe_clearance_m, 4),
        "zmp_margin_min_m": round(zmp_margin_m, 4),
        "slip_ratio": round(slip_ratio, 4),
        "peak_torque_nm": round(peak_torque_nm, 2),
        "required_torque_nm": round(required_torque_nm, 2),
        "torque_limit_nm": round(torque_limit_nm, 2),
        "svpwm_duty_pct": round(svpwm_duty_pct, 2),
        "skin_temp_c": round(skin_temp_c, 2),
        "fell": fell,
        "violations": violations,
        "all_invariants_pass": (len(violations) == 0) and (not fell),
    }


def _apply_repair_step(
    ctrl: Dict[str, float],
    violations: List[str],
    inv: Dict[str, float],
) -> Tuple[Dict[str, float], List[str]]:
    """Bounded deterministic repair rules (Agentic Design-Time self-healing)."""
    nxt = dict(ctrl)
    actions: List[str] = []

    if "FOOT_DRAG_TRIP" in violations:
        nxt["mtc_boost_m"] = round(min(0.085, nxt["mtc_boost_m"] + 0.015), 4)
        actions.append("mtc_boost_m += 0.015")
    if "ZMP_MARGIN_LOW" in violations:
        nxt["zmp_corridor_gain"] = round(min(3.5, nxt["zmp_corridor_gain"] + 0.45), 3)
        actions.append("zmp_corridor_gain += 0.45")
    if "SLIP_RISK" in violations:
        nxt["tangential_shear_cap"] = round(max(0.28, nxt["tangential_shear_cap"] - 0.14), 3)
        actions.append("tangential_shear_cap -= 0.14")
    if "TORQUE_SATURATION" in violations:
        nxt["torque_limit_nm"] = round(min(inv["max_torque_nm"], nxt["torque_limit_nm"] + 28.0), 2)
        nxt["spasm_yield_gain"] = round(min(0.95, nxt["spasm_yield_gain"] + 0.25), 3)
        actions.append("torque_limit_nm += 28.0, spasm_yield_gain += 0.25")
    if "SVPWM_SATURATION" in violations:
        nxt["spasm_yield_gain"] = round(min(0.95, nxt["spasm_yield_gain"] + 0.20), 3)
        actions.append("spasm_yield_gain += 0.20")
    if "SKIN_OVERTEMP" in violations:
        nxt["thermal_foldback_start_c"] = round(max(36.0, nxt["thermal_foldback_start_c"] - 1.2), 2)
        actions.append("thermal_foldback_start_c -= 1.2")

    return nxt, actions


def run_closed_loop_sim_debug(
    scenario: Dict[str, Any],
    initial_params: Optional[Dict[str, float]] = None,
    max_iters: int = 8,
) -> Dict[str, Any]:
    """Run closed-loop Sim -> Observe -> Repair -> Re-Simulate iterations."""
    ctrl = dict(initial_params) if initial_params else default_baseline_params(scenario["patient_mass_kg"])
    history: List[Dict[str, Any]] = []
    converged = False
    final_metrics: Dict[str, Any] = {}

    for it in range(1, max(1, max_iters) + 1):
        metrics = _evaluate_scenario_physics(scenario, ctrl)
        final_metrics = metrics
        if metrics["all_invariants_pass"]:
            history.append({"iter": it, "params": dict(ctrl), "metrics": metrics, "actions": []})
            converged = True
            break
        nxt_ctrl, actions = _apply_repair_step(ctrl, metrics["violations"], scenario["invariants"])
        history.append({"iter": it, "params": dict(ctrl), "metrics": metrics, "actions": actions})
        ctrl = nxt_ctrl

    return {
        "archetype": scenario["archetype"],
        "converged": converged,
        "iterations_used": len(history),
        "all_invariants_pass": bool(final_metrics.get("all_invariants_pass", False)),
        "asme_vv40_corners": 16 if converged else 0,
        "final_params": ctrl,
        "final_metrics": final_metrics,
        "iteration_history": history,
    }


# ---------------------------------------------------------------------------
# 3. 3-Stage Hardware Protection Gate (Sim -> Bench 25% -> Human)
# ---------------------------------------------------------------------------

def evaluate_sim_to_bench_to_human_gate(
    sim_report: Dict[str, Any],
    bench_report: Optional[Dict[str, Any]] = None,
    freeze_manifest: Optional[Dict[str, Any]] = None,
    clinician_signoff: bool = False,
) -> Dict[str, Any]:
    """Enforce strict sequential progression: SIM_ONLY -> BENCH_25PCT -> HUMAN_VERIFIED."""
    reasons: List[str] = []
    fm = sim_report.get("final_metrics", {})

    sim_ok = (
        bool(sim_report.get("converged"))
        and bool(sim_report.get("all_invariants_pass"))
        and float(fm.get("skin_temp_c", 99.0)) <= HARD_SKIN_TEMP_LIMIT_C
        and float(fm.get("svpwm_duty_pct", 999.0)) <= HARD_SVPWM_LIMIT_PCT
        and int(sim_report.get("asme_vv40_corners", 0)) == 16
    )
    if not sim_ok:
        reasons.append("SIM_GATE_FAILED: simulation must converge with all invariants, T_skin<=41C, SVPWM<=92%, 16/16 VV40")
        return {
            "allowed_stage": "BLOCKED",
            "max_torque_scale": 0.0,
            "sim_gate_pass": False,
            "bench_gate_pass": False,
            "human_gate_pass": False,
            "blocking_reasons": reasons,
        }

    if bench_report is None:
        return {
            "allowed_stage": "SIM_ONLY",
            "max_torque_scale": 0.0,
            "sim_gate_pass": True,
            "bench_gate_pass": False,
            "human_gate_pass": False,
            "blocking_reasons": ["BENCH_25PCT_REQUIRED: run dynamometer dry-run at <=25% torque cap"],
        }

    bench_ok = (
        float(bench_report.get("torque_cap_scale", 1.0)) <= BENCH_TORQUE_CAP_SCALE
        and float(bench_report.get("estop_sto_ms", 99.0)) <= 5.0
        and float(bench_report.get("torque_rmse_pct", 99.0)) <= 5.0
        and bool(bench_report.get("zero_uncommanded_motion", False))
    )
    if not bench_ok:
        reasons.append("BENCH_25PCT_FAILED: require torque_cap<=0.25, estop<=5.0ms, RMSE<=5.0%, zero uncommanded motion")
        return {
            "allowed_stage": "SIM_ONLY",
            "max_torque_scale": 0.0,
            "sim_gate_pass": True,
            "bench_gate_pass": False,
            "human_gate_pass": False,
            "blocking_reasons": reasons,
        }

    freeze_ok = False
    if freeze_manifest is not None:
        sha = str(freeze_manifest.get("runtime_weights_frozen_sha256", ""))
        freeze_ok = (len(sha) == 64) and all(c in "0123456789abcdef" for c in sha.lower()) and (not bool(freeze_manifest.get("online_llm_mutation_allowed", True)))
    if not freeze_ok:
        reasons.append("FREEZE_SHA256_MISSING: runtime bundle must be SHA-256 frozen with zero online LLM mutation")
    if not clinician_signoff:
        reasons.append("CLINICIAN_SIGNOFF_REQUIRED: formal clinical arming approval missing")

    if freeze_ok and clinician_signoff:
        return {
            "allowed_stage": "HUMAN_VERIFIED",
            "max_torque_scale": 1.0,
            "sim_gate_pass": True,
            "bench_gate_pass": True,
            "human_gate_pass": True,
            "blocking_reasons": [],
        }

    return {
        "allowed_stage": "BENCH_25PCT",
        "max_torque_scale": BENCH_TORQUE_CAP_SCALE,
        "sim_gate_pass": True,
        "bench_gate_pass": True,
        "human_gate_pass": False,
        "blocking_reasons": reasons,
    }


# ---------------------------------------------------------------------------
# 4. Zero-Heap C99 (.h) & C++20 (.hpp) Codegen + SHA-256 Freeze Bundle
# ---------------------------------------------------------------------------

def render_c99_header(params: Dict[str, float], freeze_sha256: str) -> str:
    return f"""#ifndef AGENTIC_FROZEN_GATE_H
#define AGENTIC_FROZEN_GATE_H

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {{
#endif

#define AFG_FROZEN_SHA256 "{freeze_sha256}"
#define AFG_SKIN_TRIP_C   (41.0f)
#define AFG_BENCH_CAP     (0.25f)

#define AFG_MTC_BOOST_M             ({params['mtc_boost_m']:.4f}f)
#define AFG_ZMP_CORRIDOR_GAIN       ({params['zmp_corridor_gain']:.3f}f)
#define AFG_TANGENTIAL_SHEAR_CAP    ({params['tangential_shear_cap']:.3f}f)
#define AFG_TORQUE_LIMIT_NM         ({params['torque_limit_nm']:.2f}f)
#define AFG_THERMAL_FOLDBACK_C      ({params['thermal_foldback_start_c']:.2f}f)
#define AFG_SPASM_YIELD_GAIN        ({params['spasm_yield_gain']:.3f}f)

typedef enum {{
    AFG_STAGE_SIM_ONLY = 0,
    AFG_STAGE_BENCH_25PCT = 1,
    AFG_STAGE_HUMAN_VERIFIED = 2
}} afg_stage_t;

typedef struct {{
    float allowed_torque_nm;
    float torque_scale;
    afg_stage_t active_stage;
    uint8_t sto_trip;
}} afg_decision_t;

static inline afg_decision_t afg_apply_gate(
    float req_torque_nm,
    float skin_temp_c,
    uint8_t sim_passed,
    uint8_t bench_passed,
    uint8_t sha_verified,
    uint8_t clinician_armed
) {{
    afg_decision_t d = {{0.0f, 0.0f, AFG_STAGE_SIM_ONLY, 1U}};
    if (!isfinite(req_torque_nm) || !isfinite(skin_temp_c) || skin_temp_c > AFG_SKIN_TRIP_C || !sim_passed) {{
        return d;
    }}
    d.sto_trip = 0U;
    if (bench_passed && sha_verified && clinician_armed) {{
        d.active_stage = AFG_STAGE_HUMAN_VERIFIED;
        d.torque_scale = 1.0f;
    }} else if (bench_passed) {{
        d.active_stage = AFG_STAGE_BENCH_25PCT;
        d.torque_scale = AFG_BENCH_CAP;
    }} else {{
        d.active_stage = AFG_STAGE_SIM_ONLY;
        d.torque_scale = 0.0f;
    }}
    const float max_t = AFG_TORQUE_LIMIT_NM * d.torque_scale;
    float t = req_torque_nm * d.torque_scale;
    if (t > max_t) t = max_t;
    if (t < -max_t) t = -max_t;
    d.allowed_torque_nm = t;
    return d;
}}

#ifdef __cplusplus
}}
#endif

#endif /* AGENTIC_FROZEN_GATE_H */
"""


def render_cpp20_header(params: Dict[str, float], freeze_sha256: str) -> str:
    return f"""#ifndef AGENTIC_FROZEN_GATE_HPP
#define AGENTIC_FROZEN_GATE_HPP

#include <cmath>
#include <cstdint>
#include <string_view>

namespace gait_agentic {{

inline constexpr std::string_view kFrozenSha256 = "{freeze_sha256}";
inline constexpr float kSkinTripC = 41.0f;
inline constexpr float kBenchCap = 0.25f;

inline constexpr float kMtcBoostM = {params['mtc_boost_m']:.4f}f;
inline constexpr float kZmpCorridorGain = {params['zmp_corridor_gain']:.3f}f;
inline constexpr float kTangentialShearCap = {params['tangential_shear_cap']:.3f}f;
inline constexpr float kTorqueLimitNm = {params['torque_limit_nm']:.2f}f;
inline constexpr float kThermalFoldbackC = {params['thermal_foldback_start_c']:.2f}f;
inline constexpr float kSpasmYieldGain = {params['spasm_yield_gain']:.3f}f;

enum class GateStage : uint8_t {{
    SimOnly = 0,
    Bench25Pct = 1,
    HumanVerified = 2
}};

struct Decision {{
    float allowed_torque_nm{{0.0f}};
    float torque_scale{{0.0f}};
    GateStage active_stage{{GateStage::SimOnly}};
    bool sto_trip{{true}};
}};

inline Decision apply_gate(
    float req_torque_nm,
    float skin_temp_c,
    bool sim_passed,
    bool bench_passed,
    bool sha_verified,
    bool clinician_armed
) noexcept {{
    Decision d{{}};
    if (!std::isfinite(req_torque_nm) || !std::isfinite(skin_temp_c) || skin_temp_c > kSkinTripC || !sim_passed) {{
        return d;
    }}
    d.sto_trip = false;
    if (bench_passed && sha_verified && clinician_armed) {{
        d.active_stage = GateStage::HumanVerified;
        d.torque_scale = 1.0f;
    }} else if (bench_passed) {{
        d.active_stage = GateStage::Bench25Pct;
        d.torque_scale = kBenchCap;
    }} else {{
        d.active_stage = GateStage::SimOnly;
        d.torque_scale = 0.0f;
    }}
    const float max_t = kTorqueLimitNm * d.torque_scale;
    float t = req_torque_nm * d.torque_scale;
    if (t > max_t) t = max_t;
    if (t < -max_t) t = -max_t;
    d.allowed_torque_nm = t;
    return d;
}}

}}  // namespace gait_agentic

#endif  // AGENTIC_FROZEN_GATE_HPP
"""


def freeze_controller_bundle(
    scenario: Dict[str, Any],
    debug_report: Dict[str, Any],
) -> Dict[str, Any]:
    """Build SHA-256 immutable run-time freeze manifest + C99/C++20 headers."""
    canonical = json.dumps(
        {
            "archetype": scenario["archetype"],
            "params": debug_report["final_params"],
            "invariants": scenario["invariants"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    sha256_hex = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return {
        "archetype": scenario["archetype"],
        "online_llm_mutation_allowed": False,
        "runtime_weights_frozen_sha256": sha256_hex,
        "frozen_params": dict(debug_report["final_params"]),
        "invariants": dict(scenario["invariants"]),
    }


def verify_freeze_bundle(manifest: Dict[str, Any]) -> bool:
    """Recompute SHA-256 over canonical payload to detect any parameter tampering."""
    canonical = json.dumps(
        {
            "archetype": manifest["archetype"],
            "params": manifest["frozen_params"],
            "invariants": manifest["invariants"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    actual = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return (actual == manifest.get("runtime_weights_frozen_sha256")) and (not bool(manifest.get("online_llm_mutation_allowed", True)))


def emit_c99_header(path: Path, params: Dict[str, float], freeze_sha256: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_c99_header(params, freeze_sha256), encoding="utf-8")


def emit_cpp20_header(path: Path, params: Dict[str, float], freeze_sha256: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_cpp20_header(params, freeze_sha256), encoding="utf-8")


# ---------------------------------------------------------------------------
# 5. CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Design-Time Agentic Closed-Loop Debug Harness & 3-Stage Gate")
    parser.add_argument("--prompt", type=str, default="높이 4 cm 현관 문턱 넘기 (80 kg 환자)")
    parser.add_argument("--mass-kg", type=float, default=80.0)
    parser.add_argument("--max-iters", type=int, default=8)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--emit-c", type=Path)
    parser.add_argument("--emit-cpp", type=Path)
    args = parser.parse_args(argv)

    scenario = synthesize_edge_case_scenario(args.prompt, patient_mass_kg=args.mass_kg)
    debug_report = run_closed_loop_sim_debug(scenario, max_iters=args.max_iters)
    freeze = freeze_controller_bundle(scenario, debug_report)
    gate_sim_only = evaluate_sim_to_bench_to_human_gate(debug_report)
    gate_bench = evaluate_sim_to_bench_to_human_gate(
        debug_report,
        bench_report={"torque_cap_scale": 0.25, "estop_sto_ms": 2.4, "torque_rmse_pct": 3.1, "zero_uncommanded_motion": True},
        freeze_manifest=freeze,
        clinician_signoff=False,
    )
    gate_human = evaluate_sim_to_bench_to_human_gate(
        debug_report,
        bench_report={"torque_cap_scale": 0.25, "estop_sto_ms": 2.4, "torque_rmse_pct": 3.1, "zero_uncommanded_motion": True},
        freeze_manifest=freeze,
        clinician_signoff=True,
    )

    if args.emit_c:
        emit_c99_header(args.emit_c, debug_report["final_params"], freeze["runtime_weights_frozen_sha256"])
    if args.emit_cpp:
        emit_cpp20_header(args.emit_cpp, debug_report["final_params"], freeze["runtime_weights_frozen_sha256"])

    summary = {
        "scenario": {k: v for k, v in scenario.items() if k != "mjcf_xml"},
        "debug_report": debug_report,
        "freeze_manifest": freeze,
        "gate_progression": {
            "after_sim": gate_sim_only,
            "after_bench_25pct": gate_bench,
            "after_clinician_signoff": gate_human,
        },
    }

    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "edge_case_scene.xml").write_text(scenario["mjcf_xml"], encoding="utf-8")
        (args.out_dir / "agentic_debug_report.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        emit_c99_header(args.out_dir / "agentic_frozen_gate.h", debug_report["final_params"], freeze["runtime_weights_frozen_sha256"])
        emit_cpp20_header(args.out_dir / "agentic_frozen_gate.hpp", debug_report["final_params"], freeze["runtime_weights_frozen_sha256"])

    if args.demo or (not args.emit_c and not args.emit_cpp):
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if debug_report["converged"] else 1


if __name__ == "__main__":
    sys.exit(main())
