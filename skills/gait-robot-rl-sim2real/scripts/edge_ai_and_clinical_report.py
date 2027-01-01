#!/usr/bin/env python3
"""Edge AI compute/latency budgeter & grounded clinical gait report generator.

Zero external dependencies (Python 3 standard library only).
  - Budgets Edge AI latency/RAM/power across stm32n6_npu, jetson_orin_nano, rpi5_cpu
  - Computes verified Perera (2006) MCID, Robinson SI, MTC fall-risk & skin temp
    flags BEFORE generating a grounded LLM SOAP-report prompt payload.
"""

from __future__ import annotations

import argparse
import json
from typing import Any, Dict, List

EDGE_HW_PROFILES: Dict[str, Dict[str, float]] = {
    "stm32n6_npu": {"ram_budget_mb": 4.0, "power_w": 1.5, "supports_vision": 0.0},
    "jetson_orin_nano": {"ram_budget_mb": 4096.0, "power_w": 12.0, "supports_vision": 1.0},
    "rpi5_cpu": {"ram_budget_mb": 2048.0, "power_w": 7.0, "supports_vision": 1.0},
}


def evaluate_edge_ai_budget(
    target_hw: str,
    intent_ms: float,
    vision_ms: float = 0.0,
    rl_ms: float = 0.0,
    ram_used_mb: float = 128.0,
    control_period_ms: float = 10.0,
) -> Dict[str, Any]:
    """Check whether Edge AI inference fits within 70% of the Layer-1 cycle budget."""
    if target_hw not in EDGE_HW_PROFILES:
        raise ValueError(f"Unknown target_hw '{target_hw}'. Choose from: {list(EDGE_HW_PROFILES.keys())}")
    hw = EDGE_HW_PROFILES[target_hw]
    total_ms = intent_ms + vision_ms + rl_ms
    max_allowed_ms = 0.70 * control_period_ms
    latency_ok = total_ms <= max_allowed_ms
    ram_ok = ram_used_mb <= hw["ram_budget_mb"]
    vision_ok = (vision_ms == 0.0) or bool(hw["supports_vision"])
    return {
        "target_hw": target_hw,
        "total_inference_ms": round(total_ms, 2),
        "max_allowed_ms": round(max_allowed_ms, 2),
        "utilization_pct": round((total_ms / max(control_period_ms, 1e-6)) * 100.0, 1),
        "ram_used_mb": ram_used_mb,
        "ram_budget_mb": hw["ram_budget_mb"],
        "est_power_w": hw["power_w"],
        "latency_ok": latency_ok,
        "ram_ok": ram_ok,
        "vision_supported_ok": vision_ok,
        "all_ok": bool(latency_ok and ram_ok and vision_ok),
    }


def generate_clinical_session_report(telemetry: Dict[str, Any]) -> Dict[str, Any]:
    """Compute verified metrics deterministically & emit a grounded LLM SOAP prompt."""
    pre_speed = float(telemetry["pre_10mwt_m_s"])
    post_speed = float(telemetry["post_10mwt_m_s"])
    delta_speed = post_speed - pre_speed
    if delta_speed >= 0.10:
        mcid = "substantial_meaningful_change"
    elif delta_speed >= 0.05:
        mcid = "small_meaningful_change"
    else:
        mcid = "below_mcid"

    left_st = float(telemetry.get("left_stance_pct", 50.0))
    right_st = float(telemetry.get("right_stance_pct", 50.0))
    robinson_si = abs(left_st - right_st) / max(0.5 * (left_st + right_st), 1e-6) * 100.0

    mtc_low_pct = float(telemetry.get("mtc_below_15mm_pct", 0.0))
    fog_count = int(telemetry.get("fog_events", 0))
    sat_pct = float(telemetry.get("torque_saturation_pct", 0.0))
    skin_temp_c = float(telemetry.get("max_skin_temp_c", 36.0))

    safety_flags: List[str] = []
    if skin_temp_c > 41.0:
        safety_flags.append("SKIN_TEMP_EXCEEDS_41C")
    if mtc_low_pct >= 15.0:
        safety_flags.append("HIGH_TRIP_RISK_LOW_MTC")
    if sat_pct >= 10.0:
        safety_flags.append("FREQUENT_TORQUE_SATURATION")

    recs: List[str] = []
    if "HIGH_TRIP_RISK_LOW_MTC" in safety_flags:
        recs.append("Increase swing knee/ankle clearance target within HOCBF envelope.")
    if "SKIN_TEMP_EXCEEDS_41C" in safety_flags:
        recs.append("Apply thermal derating and inspect cuff insulation barrier before next session.")
    if mcid == "below_mcid" and not safety_flags:
        recs.append("Consider bounded HiLO assist-timing tuning (+/-5%) in next session.")
    if not recs:
        recs.append("Maintain current parameters and continue progressive gait training.")

    verified_metrics = {
        "patient_profile": telemetry.get("patient_profile", "unspecified"),
        "pre_10mwt_m_s": round(pre_speed, 3),
        "post_10mwt_m_s": round(post_speed, 3),
        "delta_10mwt_m_s": round(delta_speed, 3),
        "perera_2006_mcid": mcid,
        "robinson_symmetry_index_pct": round(robinson_si, 2),
        "mtc_below_15mm_pct": round(mtc_low_pct, 1),
        "fog_events": fog_count,
        "torque_saturation_pct": round(sat_pct, 1),
        "max_skin_temp_c": round(skin_temp_c, 1),
        "safety_flags": safety_flags,
        "bounded_next_session_recommendations": recs,
    }

    grounded_prompt = {
        "system": (
            "You are a clinical gait-rehabilitation reporting assistant. "
            "Use ONLY the exact numerical values in `verified_metrics`. "
            "Never invent clinical scores, diagnoses, or raw motor torques. "
            "Output a concise SOAP summary (Subjective placeholder, Objective, Assessment, Plan)."
        ),
        "verified_metrics": verified_metrics,
    }

    return {
        "verified_metrics": verified_metrics,
        "grounded_llm_prompt": grounded_prompt,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Edge AI budgeter & grounded clinical report builder")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        out = {
            "edge_ai_budgets": {
                "jetson_orin_nano": evaluate_edge_ai_budget("jetson_orin_nano", intent_ms=1.1, vision_ms=3.4, rl_ms=0.8, ram_used_mb=620.0, control_period_ms=10.0),
                "stm32n6_npu": evaluate_edge_ai_budget("stm32n6_npu", intent_ms=1.8, vision_ms=0.0, rl_ms=0.0, ram_used_mb=1.4, control_period_ms=10.0),
            },
            "clinical_report_demo": generate_clinical_session_report({
                "patient_profile": "stroke_hemiparesis",
                "pre_10mwt_m_s": 0.48,
                "post_10mwt_m_s": 0.61,
                "left_stance_pct": 54.0,
                "right_stance_pct": 46.0,
                "mtc_below_15mm_pct": 8.0,
                "fog_events": 0,
                "torque_saturation_pct": 2.5,
                "max_skin_temp_c": 37.8,
            }),
        }
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
