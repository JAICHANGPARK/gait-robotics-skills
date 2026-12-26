#!/usr/bin/env python3
"""Cable spec, adiabatic I^2*t fusing, pre-charge inrush & crimp-heating validator.

Python 3 standard library only.
Prevents melted wire insulation, unprotected branch-wire fires, contact welding,
and connector overheating in high-power lower-limb gait robots.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

# Standard high-flex copper wire data (aligned with electrical_system_harness_designer.py + AWG 8)
AWG_DATA: dict[int, dict[str, float]] = {
    8: {"area_mm2": 8.37, "ampacity_chassis_a": 55.0},
    10: {"area_mm2": 5.26, "ampacity_chassis_a": 40.0},
    12: {"area_mm2": 3.31, "ampacity_chassis_a": 30.0},
    14: {"area_mm2": 2.08, "ampacity_chassis_a": 20.0},
    16: {"area_mm2": 1.31, "ampacity_chassis_a": 15.0},
    18: {"area_mm2": 0.82, "ampacity_chassis_a": 10.0},
    20: {"area_mm2": 0.52, "ampacity_chassis_a": 7.0},
    22: {"area_mm2": 0.33, "ampacity_chassis_a": 5.0},
    24: {"area_mm2": 0.20, "ampacity_chassis_a": 3.5},
    26: {"area_mm2": 0.13, "ampacity_chassis_a": 2.2},
}

CABLE_SPECS: dict[str, dict[str, Any]] = {
    "ul3135_silicone_200c": {
        "name": "UL 3135 / 3239 Ultra-Flex Silicone (200 C)",
        "temp_rating_c": 200,
        "onderdonk_k": 165.0,
        "flex_rated": True,
        "needs_abrasion_sleeve": True,
        "flame_retardant": True,
    },
    "ul1332_ptfe_200c": {
        "name": "UL 1332 PTFE / Teflon (200 C)",
        "temp_rating_c": 200,
        "onderdonk_k": 165.0,
        "flex_rated": False,
        "needs_abrasion_sleeve": False,
        "flame_retardant": True,
    },
    "xlpe_flry_125c": {
        "name": "XLPE / Automotive FLRY (125 C)",
        "temp_rating_c": 125,
        "onderdonk_k": 143.0,
        "flex_rated": False,
        "needs_abrasion_sleeve": False,
        "flame_retardant": True,
    },
    "pur_chainflex_shielded": {
        "name": "PUR Drag-Chain Shielded TP (VW-1)",
        "temp_rating_c": 85,
        "onderdonk_k": 143.0,
        "flex_rated": True,
        "needs_abrasion_sleeve": False,
        "flame_retardant": True,
    },
    "pvc_80c_standard": {
        "name": "Standard 80 C PVC Hookup Wire (Anti-pattern)",
        "temp_rating_c": 80,
        "onderdonk_k": 115.0,
        "flex_rated": False,
        "needs_abrasion_sleeve": False,
        "flame_retardant": False,
    },
}


def validate_cable_segment(
    awg: int,
    cable_spec: str,
    i_cont_a: float,
    i_peak_a: float,
    upstream_fuse_a: float,
    fuse_i2t_a2s: float | None = None,
    crosses_moving_joint: bool = False,
    has_abrasion_sleeve: bool = True,
    bundle_derating: float = 0.82,
    segment_id: str = "SEG",
) -> dict[str, Any]:
    """Validate cable ampacity, insulation suitability, branch-fuse protection & I^2*t margin."""
    if awg not in AWG_DATA:
        raise ValueError(f"Unsupported AWG '{awg}'. Supported: {sorted(AWG_DATA)}")
    if cable_spec not in CABLE_SPECS:
        raise ValueError(f"Unknown cable_spec '{cable_spec}'. Supported: {sorted(CABLE_SPECS)}")

    spec = CABLE_SPECS[cable_spec]
    wire = AWG_DATA[awg]
    area_mm2 = wire["area_mm2"]
    i_derated_a = wire["ampacity_chassis_a"] * bundle_derating
    # Adiabatic insulation damage limit: I^2 * t = (k * A_mm2)^2
    wire_i2t_max = (spec["onderdonk_k"] * area_mm2) ** 2
    est_fuse_i2t = float(fuse_i2t_a2s) if fuse_i2t_a2s is not None else 1.8 * (upstream_fuse_a**2)

    flags: list[str] = []
    warnings: list[str] = []

    ampacity_ok = i_cont_a <= i_derated_a
    if not ampacity_ok:
        flags.append(f"OVERCURRENT_AMPACITY_FAIL ({i_cont_a:.1f} A > {i_derated_a:.1f} A derated)")

    fuse_coord_ok = upstream_fuse_a <= 1.25 * i_derated_a
    if not fuse_coord_ok:
        flags.append(
            f"BRANCH_UNPROTECTED_FIRE_RISK (upstream fuse {upstream_fuse_a:.0f} A > "
            f"1.25x{i_derated_a:.1f} A={1.25*i_derated_a:.1f} A — add local fuse/eFuse!)"
        )

    i2t_ok = est_fuse_i2t < wire_i2t_max
    if not i2t_ok:
        flags.append(f"I2T_INSULATION_MELT_FAIL (fuse {est_fuse_i2t:.0f} A^2s >= wire {wire_i2t_max:.0f} A^2s)")

    if cable_spec == "pvc_80c_standard" and (crosses_moving_joint or i_cont_a >= 10.0):
        flags.append("PVC_FIRE_FATIGUE_FAIL (80 C PVC prohibited on moving or >= 10 A high-power runs)")

    if crosses_moving_joint and not spec["flex_rated"]:
        flags.append(f"NON_FLEX_JOINT_WIRE_FAIL ({cable_spec} not rated for cyclic joint flexing)")

    if crosses_moving_joint and spec["needs_abrasion_sleeve"] and not has_abrasion_sleeve:
        warnings.append("Add UL 94 V-0 PET braided abrasion sleeve over silicone cable at moving joint.")

    if i_peak_a > 3.5 * i_derated_a:
        warnings.append(f"High peak-to-derated ratio ({i_peak_a:.1f} A peak); verify transient duty cycle.")

    return {
        "segment_id": segment_id,
        "awg": awg,
        "area_mm2": area_mm2,
        "cable_spec": cable_spec,
        "i_cont_a": round(i_cont_a, 2),
        "i_peak_a": round(i_peak_a, 2),
        "i_derated_a": round(i_derated_a, 2),
        "upstream_fuse_a": round(upstream_fuse_a, 1),
        "est_fuse_i2t_a2s": round(est_fuse_i2t, 1),
        "wire_i2t_max_a2s": round(wire_i2t_max, 1),
        "i2t_margin_ratio": round(wire_i2t_max / est_fuse_i2t, 2) if est_fuse_i2t > 0 else float("inf"),
        "ampacity_ok": ampacity_ok,
        "fuse_coord_ok": fuse_coord_ok,
        "i2t_ok": i2t_ok,
        "ok": len(flags) == 0,
        "flags": flags,
        "warnings": warnings,
    }


def validate_precharge_circuit(
    v_bus_v: float = 48.0,
    total_dclink_uf: float = 2200.0,
    r_precharge_ohm: float = 20.0,
    r_path_no_pre_ohm: float = 0.06,
) -> dict[str, Any]:
    """Check DC-Link capacitor inrush current, settle time (5*tau) & pulse energy."""
    c_f = total_dclink_uf * 1e-6
    i_no_pre = v_bus_v / max(r_path_no_pre_ohm, 1e-4)
    pulse_energy_j = 0.5 * c_f * (v_bus_v**2)

    if r_precharge_ohm <= 0.0:
        return {
            "v_bus_v": v_bus_v,
            "total_dclink_uf": total_dclink_uf,
            "r_precharge_ohm": r_precharge_ohm,
            "i_inrush_without_precharge_a": round(i_no_pre, 1),
            "i_inrush_with_precharge_a": round(i_no_pre, 1),
            "charge_time_5tau_ms": 0.0,
            "pulse_energy_j": round(pulse_energy_j, 2),
            "ok": False,
            "flags": ["MISSING_PRECHARGE_INRUSH_WELD_RISK (hundreds of amps weld contacts & blow BMS MOSFETs!)"],
        }

    i_with_pre = v_bus_v / r_precharge_ohm
    tau_s = r_precharge_ohm * c_f
    t_5tau_ms = 5.0 * tau_s * 1e3
    avg_pulse_power_w = pulse_energy_j / max(t_5tau_ms * 1e-3, 1e-4)

    flags: list[str] = []
    if i_with_pre > 10.0:
        flags.append(f"PRECHARGE_INRUSH_TOO_HIGH ({i_with_pre:.1f} A > 10.0 A; increase R_pre)")
    if t_5tau_ms > 500.0:
        flags.append(f"PRECHARGE_TOO_SLOW ({t_5tau_ms:.1f} ms > 500 ms; decrease R_pre)")

    return {
        "v_bus_v": v_bus_v,
        "total_dclink_uf": total_dclink_uf,
        "r_precharge_ohm": r_precharge_ohm,
        "i_inrush_without_precharge_a": round(i_no_pre, 1),
        "i_inrush_with_precharge_a": round(i_with_pre, 2),
        "charge_time_5tau_ms": round(t_5tau_ms, 1),
        "pulse_energy_j": round(pulse_energy_j, 2),
        "avg_pulse_power_w": round(avg_pulse_power_w, 2),
        "ok": len(flags) == 0,
        "flags": flags,
    }


def validate_connector_crimp(
    connector_name: str,
    rated_cont_a: float,
    i_cont_a: float,
    i_peak_a: float,
    contact_resistance_mohm: float = 1.0,
) -> dict[str, Any]:
    """Detect connector overload or bad-crimp contact-resistance melting/fire hazards."""
    r_ohm = contact_resistance_mohm * 1e-3
    p_cont_w = (i_cont_a**2) * r_ohm
    p_peak_w = (i_peak_a**2) * r_ohm
    flags: list[str] = []
    if rated_cont_a < 1.25 * i_cont_a:
        flags.append(
            f"CONNECTOR_UNDERRATED ({rated_cont_a:.1f} A < 1.25x{i_cont_a:.1f} A={1.25*i_cont_a:.1f} A)"
        )
    if p_cont_w > 2.5 or p_peak_w > 15.0:
        flags.append(
            f"CONNECTOR_MELT_FIRE_RISK (R_c={contact_resistance_mohm:.1f} mOhm -> "
            f"{p_cont_w:.2f} W cont / {p_peak_w:.2f} W peak localized heating!)"
        )
    return {
        "connector_name": connector_name,
        "rated_cont_a": rated_cont_a,
        "i_cont_a": i_cont_a,
        "i_peak_a": i_peak_a,
        "contact_resistance_mohm": contact_resistance_mohm,
        "p_cont_loss_w": round(p_cont_w, 3),
        "p_peak_loss_w": round(p_peak_w, 3),
        "ok": len(flags) == 0,
        "flags": flags,
    }


def audit_harness_json(spec_path: str | Path, default_power_spec: str = "ul3135_silicone_200c") -> dict[str, Any]:
    """Audit an exported electrical_system_spec.json for branch-fuse & cable fire hazards."""
    data = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    bat = data.get("battery_pack") or {}
    main_fuse_a = float(bat.get("recommended_main_fuse_a", 30.0))
    v_nom_v = float(bat.get("v_nom_v", 48.0))

    seg_results: list[dict[str, Any]] = []
    for run in data.get("harness_runs") or []:
        sig = str(run.get("signal_class", ""))
        if sig not in ("power", "motor_phase", "brake"):
            continue
        sizing = run.get("sizing") if isinstance(run.get("sizing"), dict) else {}
        awg = int(sizing.get("awg") or run.get("selected_awg") or run.get("awg") or 16)
        upstream_fuse = float(run.get("local_fuse_a") or main_fuse_a)
        crosses_joint = bool(run.get("crosses_moving_joint", False))
        spec_key = str(
            run.get("cable_spec")
            or (default_power_spec if (crosses_joint or sig in ("power", "motor_phase")) else "ul1332_ptfe_200c")
        )
        has_sleeve = bool(run.get("has_abrasion_sleeve", True))
        seg_results.append(
            validate_cable_segment(
                awg=awg,
                cable_spec=spec_key,
                i_cont_a=float(run.get("i_cont_a", 0.0)),
                i_peak_a=float(run.get("i_peak_a", 0.0)),
                upstream_fuse_a=upstream_fuse,
                crosses_moving_joint=crosses_joint,
                has_abrasion_sleeve=has_sleeve,
                segment_id=str(run.get("id", "RUN")),
            )
        )

    pre_cfg = data.get("precharge_circuit") if isinstance(data.get("precharge_circuit"), dict) else {}
    precharge_result = validate_precharge_circuit(
        v_bus_v=v_nom_v,
        total_dclink_uf=float(pre_cfg.get("total_dclink_uf", 2200.0)),
        r_precharge_ohm=float(pre_cfg.get("r_precharge_ohm", 20.0)),
    )

    all_ok = all(s["ok"] for s in seg_results) and precharge_result["ok"]
    branch_risks = [s["segment_id"] for s in seg_results if not s["fuse_coord_ok"]]
    return {
        "schema": "gait_robot_cable_fire_audit_v1",
        "source_spec": Path(spec_path).name,
        "v_nom_v": v_nom_v,
        "main_fuse_a": main_fuse_a,
        "segments_checked": len(seg_results),
        "branch_segments_needing_local_fuse_or_efuse": branch_risks,
        "precharge_reference": precharge_result,
        "segments": seg_results,
        "all_segments_ok_under_main_fuse_only": all_ok,
        "disclaimer": (
            "Engineering screening tool only. Confirm final wire specs, fusing curves, "
            "short-circuit tests, and IR thermal soak under IEC 60601-1 / IEC 80601-2-78."
        ),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate exoskeleton cable specs, I^2*t fusing, pre-charge & crimps.")
    p.add_argument("--harness-json", default="", help="Path to electrical_system_spec.json")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--out", default="")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.harness_json:
        result = audit_harness_json(args.harness_json)
    else:
        result = {
            "safe_100kg_trunk_awg10": validate_cable_segment(10, "ul3135_silicone_200c", 25.0, 50.0, 40.0, crosses_moving_joint=False, segment_id="TRUNK"),
            "branch_fire_trap_awg18_behind_50a": validate_cable_segment(18, "ul3135_silicone_200c", 5.0, 12.0, 50.0, crosses_moving_joint=True, segment_id="TRAP_BR"),
            "pvc_moving_joint_antipattern": validate_cable_segment(14, "pvc_80c_standard", 12.0, 24.0, 20.0, crosses_moving_joint=True, segment_id="PVC_BAD"),
            "precharge_missing": validate_precharge_circuit(48.0, 2200.0, 0.0),
            "precharge_20ohm_safe": validate_precharge_circuit(48.0, 2200.0, 20.0),
            "crimp_bad_20mohm_40a": validate_connector_crimp("XT60_bad_crimp", 30.0, 25.0, 40.0, 20.0),
            "crimp_good_xt90_0_8mohm": validate_connector_crimp("XT90_good_crimp", 45.0, 25.0, 40.0, 0.8),
        }
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote cable fire & protection report to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
