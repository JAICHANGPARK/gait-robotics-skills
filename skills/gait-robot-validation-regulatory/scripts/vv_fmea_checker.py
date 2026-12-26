#!/usr/bin/env python3
"""ISO 14971 FMEA risk scorer and HIL dynamometer bench launch-gate validator.

Zero-dependency (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class FMEAItem:
    hazard_id: str
    description: str
    severity_pre: int      # 1..5
    probability_pre: int   # 1..5
    severity_post: int     # 1..5
    probability_post: int  # 1..5
    mitigation: str


def evaluate_fmea(items: List[FMEAItem], max_acceptable_rpn: int = 6) -> Dict:
    """Evaluate pre/post risk scores and flag unacceptable residual hazards."""
    rows = []
    unacceptable = []
    for it in items:
        pre = it.severity_pre * it.probability_pre
        post = it.severity_post * it.probability_post
        ok = post <= max_acceptable_rpn
        if not ok:
            unacceptable.append(it.hazard_id)
        rows.append({
            "hazard_id": it.hazard_id,
            "pre_score": pre,
            "post_score": post,
            "acceptable": ok,
        })
    return {
        "max_acceptable_score": max_acceptable_rpn,
        "total_hazards": len(items),
        "unacceptable_ids": unacceptable,
        "all_acceptable": len(unacceptable) == 0,
        "items": rows,
    }


def evaluate_hil_gate(
    jitter_p999_ms: float,
    torque_rmse_pct: float,
    backdrive_torque_nm: float,
    skin_temp_c: float,
    estop_latency_ms: float,
    is_qdd: bool = True,
) -> Dict:
    """Validate pre-human-trial HIL dynamometer bench measurements."""
    checks = {
        "jitter_p999_ok": jitter_p999_ms < 0.5,
        "torque_rmse_ok": torque_rmse_pct < 5.0,
        "backdrive_ok": (backdrive_torque_nm < 0.5) if is_qdd else True,
        "skin_temp_ok": skin_temp_c <= 41.0,
        "estop_latency_ok": estop_latency_ms < 50.0,
    }
    return {
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "gate_passed": all(checks.values()),
    }


def evaluate_structural_prehuman_gate(
    min_static_sf: float,
    min_fatigue_1e7_sf: float,
    fea_completed: bool,
    dummy_static_2p5bw_passed: bool,
    dummy_fatigue_1m_passed: bool,
    uses_3dp_thermoplastic_load_bearing: bool = False,
) -> Dict:
    """Block human wear unless structural static/fatigue SF, 3D FEA & dummy bench tests pass."""
    checks = {
        "no_3dp_load_bearing_ok": not bool(uses_3dp_thermoplastic_load_bearing),
        "static_sf_ok": min_static_sf >= 2.5,
        "fatigue_1e7_sf_ok": min_fatigue_1e7_sf >= 1.5,
        "fea_3d_completed_ok": bool(fea_completed),
        "dummy_static_2p5bw_ok": bool(dummy_static_2p5bw_passed),
        "dummy_fatigue_1m_ok": bool(dummy_fatigue_1m_passed),
    }
    return {
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "gate_passed": all(checks.values()),
    }


def _demo() -> Dict:
    items = [
        FMEAItem("H-01", "Runaway motor torque", 5, 3, 5, 1, "SafetySupervisor clamp + hardware STO"),
        FMEAItem("H-02", "ROM hyperextension", 4, 3, 4, 1, "Soft virtual wall + mechanical hard stops"),
        FMEAItem("H-03", "Skin contact burn", 3, 4, 3, 1, "Dual NTC + derating + insulated housing"),
        FMEAItem("H-04", "Complete-SCI power-loss collapse", 5, 3, 5, 1, "NC holding brake + damped fallback"),
        FMEAItem("H-05", "Cantilever AFO L-yoke / bolt fracture", 5, 3, 5, 1, "8.5/12/10.5 mm Ti-6Al-4V + 2x M6 @ 28 mm (SF>=3.5)"),
        FMEAItem("H-06", "Notched telescoping slider fatigue crack", 5, 3, 5, 1, "Ti-6Al-4V 3.5 mm wall (10^7 cyc SF>=2.0)"),
        FMEAItem("H-07", "3D-printed thermoplastic frame delamination", 5, 4, 5, 1, "Hard gate banning PLA/PETG/ABS/FDM in load paths"),
    ]
    return {
        "fmea": evaluate_fmea(items),
        "hil_gate": evaluate_hil_gate(
            jitter_p999_ms=0.18,
            torque_rmse_pct=2.9,
            backdrive_torque_nm=0.32,
            skin_temp_c=38.4,
            estop_latency_ms=22.0,
            is_qdd=True,
        ),
        "structural_gate": evaluate_structural_prehuman_gate(
            min_static_sf=3.15,
            min_fatigue_1e7_sf=2.02,
            fea_completed=False,
            dummy_static_2p5bw_passed=False,
            dummy_fatigue_1m_passed=False,
            uses_3dp_thermoplastic_load_bearing=False,
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ISO 14971 FMEA and HIL gate validator")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
