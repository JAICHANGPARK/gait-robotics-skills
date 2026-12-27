#!/usr/bin/env python3
"""ISO 14971 FMEA risk scorer and HIL dynamometer bench launch-gate validator.

Zero-dependency (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List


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


def evaluate_iso5363_walking_raca_gate(
    joint_pos_error_deg: float,
    actuated_durability_cycles: int,
    support_durability_cycles: int,
    max_pos_error_deg: float = 2.0,
    min_cycles: int = 1_000_000,
) -> Dict:
    """Validate ISO 5363:2024 exoskeleton walking RACA test-method gates."""
    checks = {
        "joint_pos_error_ok": float(joint_pos_error_deg) <= float(max_pos_error_deg),
        "actuated_durability_ok": int(actuated_durability_cycles) >= int(min_cycles),
        "support_durability_ok": int(support_durability_cycles) >= int(min_cycles),
    }
    return {
        "standard": "ISO 5363:2024",
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "gate_passed": all(checks.values()),
    }


def evaluate_human_interface_biomech_gate(
    sustained_cuff_pressure_kpa: float,
    peak_cuff_pressure_kpa: float,
    min_exposed_gap_mm: float,
    rotating_joints_guarded: bool,
    acoustic_noise_dba: float,
    insensate_user: bool = True,
) -> Dict:
    """Validate cuff interface pressure, ISO 13854 pinch gaps & acoustic noise limits."""
    sus_lim_kpa = 4.27 if insensate_user else 10.0
    peak_lim_kpa = 25.0 if insensate_user else 40.0
    gap = float(min_exposed_gap_mm)
    checks = {
        "sustained_cuff_pressure_ok": float(sustained_cuff_pressure_kpa) <= sus_lim_kpa,
        "peak_cuff_pressure_ok": float(peak_cuff_pressure_kpa) <= peak_lim_kpa,
        "iso13854_pinch_gap_ok": (gap < 4.0 or gap >= 25.0),
        "rotating_joints_guarded_ok": bool(rotating_joints_guarded),
        "acoustic_noise_ok": float(acoustic_noise_dba) <= 65.0,
    }
    return {
        "standards": "IEC 80601-2-78 / ISO 13854 / IEC 60601-1 Cl. 9.6.2",
        "limits": {
            "sustained_cuff_pressure_kpa_max": sus_lim_kpa,
            "peak_cuff_pressure_kpa_max": peak_lim_kpa,
            "acoustic_noise_dba_max": 65.0,
        },
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "gate_passed": all(checks.values()),
    }


def evaluate_spec_dict(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate any subset of FMEA, HIL, structural, ISO 5363, and biomech gates from JSON."""
    out: Dict[str, Any] = {}
    if isinstance(spec.get("fmea_items"), list):
        items = [FMEAItem(**it) for it in spec["fmea_items"]]
        out["fmea"] = evaluate_fmea(items, max_acceptable_rpn=int(spec.get("max_acceptable_rpn", 6)))
    if isinstance(spec.get("hil_gate"), dict):
        out["hil_gate"] = evaluate_hil_gate(**spec["hil_gate"])
    if isinstance(spec.get("structural_gate"), dict):
        out["structural_gate"] = evaluate_structural_prehuman_gate(**spec["structural_gate"])
    if isinstance(spec.get("iso5363_gate"), dict):
        out["iso5363_gate"] = evaluate_iso5363_walking_raca_gate(**spec["iso5363_gate"])
    if isinstance(spec.get("biomech_interface_gate"), dict):
        out["biomech_interface_gate"] = evaluate_human_interface_biomech_gate(**spec["biomech_interface_gate"])
    return out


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
        "iso5363_gate": evaluate_iso5363_walking_raca_gate(
            joint_pos_error_deg=1.2,
            actuated_durability_cycles=1_000_000,
            support_durability_cycles=1_000_000,
        ),
        "biomech_interface_gate": evaluate_human_interface_biomech_gate(
            sustained_cuff_pressure_kpa=3.4,
            peak_cuff_pressure_kpa=21.0,
            min_exposed_gap_mm=2.0,
            rotating_joints_guarded=True,
            acoustic_noise_dba=58.0,
            insensate_user=True,
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ISO 14971 FMEA, HIL, ISO 5363, and biomech gate validator")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--spec-json", default="", help="Path to custom designer gate JSON spec")
    parser.add_argument("--out", default="", help="Optional output JSON report path")
    args = parser.parse_args()
    if args.demo:
        result = _demo()
    elif args.spec_json:
        loaded = json.loads(Path(args.spec_json).read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise SystemExit(f"Expected JSON object in {args.spec_json}")
        result = evaluate_spec_dict(loaded)
    else:
        parser.print_help()
        return

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote validation gate report to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
