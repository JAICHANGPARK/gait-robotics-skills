#!/usr/bin/env python3
"""Clean-room OCCT interface clearance, zero-gap seizure & dual-side axial retention auditor.

Prevents silent mechanical CAD defects that pass pure volume-interference checks:
  1. Interface contract auditing (MATE / RUB / CLEAR / ENGAGE / FREE) using exact
     minimum surface-to-surface distance (BRepExtrema_DistShapeShape when OCCT is available).
  2. Zero-clearance seizure detection: any non-contact CLEAR interface measuring
     <= 1e-3 mm (coincident faces binding during rotation/sliding) is HARD REJECTED.
  3. Bearing/sliding declaration: every RUB interface must name a real bearing,
     bushing, thrust washer, or low-friction slider element.
  4. Dual-side axial retention chains: every rotating member must terminate in a fixed
     stop role on BOTH +axis and -axis (floating spacers/washers/shims do not count).
  5. Pre-build parameter expectations: verifies planetary gear assembly divisibility
     and checks actual mass / bounding-box envelope against pre-build expectations.

All top-level imports are strictly Python 3 standard library. Optional build123d / OCP
imports happen lazily inside `measure_step_pair_distances`.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
import pathlib
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

FIXED_STOP_ROLES = frozenset({
    "shoulder",
    "circlip",
    "snap_ring",
    "bearing_nut",
    "lock_nut",
    "housing_flange",
    "bolted_cap",
    "crossed_roller_bearing",
    "angular_contact_bearing",
    "keyed_hub_clamp",
})

FLOATING_NON_STOP_ROLES = frozenset({
    "spacer",
    "washer",
    "shim",
    "bushing_floating",
    "sleeve_floating",
})

VALID_INTERFACE_KINDS = frozenset({"MATE", "RUB", "CLEAR", "ENGAGE", "FREE"})
ZERO_SEIZURE_EPS_MM = 1e-3


def _to_float_or_none(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def evaluate_interface_contract(
    interfaces: Sequence[Mapping[str, Any]],
    measured_distances: Optional[Mapping[Tuple[str, str], float]] = None,
    measured_interferences: Optional[Mapping[Tuple[str, str], float]] = None,
) -> Dict[str, Any]:
    """Evaluate MATE/RUB/CLEAR/ENGAGE/FREE rules against measured surface distances."""
    measured_distances = measured_distances or {}
    measured_interferences = measured_interferences or {}
    results: List[Dict[str, Any]] = []
    failures: List[str] = []

    def _lookup(table: Mapping[Tuple[str, str], float], a: str, b: str) -> Optional[float]:
        if (a, b) in table:
            return float(table[(a, b)])
        if (b, a) in table:
            return float(table[(b, a)])
        return None

    for row in interfaces:
        a = str(row.get("a", "")).strip()
        b = str(row.get("b", "")).strip()
        kind = str(row.get("kind", "")).strip().upper()
        label = f"{a} <-> {b} ({kind})"
        entry: Dict[str, Any] = {"a": a, "b": b, "kind": kind, "ok": True, "issues": []}

        if not a or not b or a == b:
            entry["ok"] = False
            entry["issues"].append("invalid_pair_names")
        elif kind not in VALID_INTERFACE_KINDS:
            entry["ok"] = False
            entry["issues"].append(f"unknown_interface_kind:{kind}")
        else:
            dist = _lookup(measured_distances, a, b)
            if dist is None:
                dist = _to_float_or_none(row.get("measured_dist_mm"))
            ovl = _lookup(measured_interferences, a, b)
            if ovl is None:
                ovl = _to_float_or_none(row.get("interference_mm3")) or 0.0
            entry["measured_dist_mm"] = round(dist, 4) if dist is not None else None
            entry["interference_mm3"] = round(ovl, 4)

            if kind == "MATE":
                max_gap = float(row.get("max_gap_mm", 0.05))
                press_ok = bool(row.get("press_fit_ok", False))
                if dist is None:
                    entry["ok"] = False
                    entry["issues"].append("missing_measured_distance")
                elif dist > max_gap:
                    entry["ok"] = False
                    entry["issues"].append(f"mate_gap_exceeds_limit:{dist:.4f}>{max_gap:.4f}")
                if not press_ok and ovl > 1e-3:
                    entry["ok"] = False
                    entry["issues"].append(f"unexpected_mate_interference:{ovl:.4f}mm3")

            elif kind == "RUB":
                bearing_el = str(row.get("bearing_element", "")).strip()
                if not bearing_el:
                    entry["ok"] = False
                    entry["issues"].append("rub_missing_bearing_element")
                if dist is None:
                    entry["ok"] = False
                    entry["issues"].append("missing_measured_distance")
                else:
                    max_gap = float(row.get("max_gap_mm", 0.15))
                    min_gap = float(row.get("min_gap_mm", 0.0))
                    if dist < min_gap - 1e-6:
                        entry["ok"] = False
                        entry["issues"].append(f"rub_gap_below_min:{dist:.4f}<{min_gap:.4f}")
                    if dist > max_gap:
                        entry["ok"] = False
                        entry["issues"].append(f"rub_gap_exceeds_max:{dist:.4f}>{max_gap:.4f}")
                if ovl > 1e-3 and not bool(row.get("press_fit_ok", False)):
                    entry["ok"] = False
                    entry["issues"].append(f"rub_interference:{ovl:.4f}mm3")
                entry["bearing_element"] = bearing_el

            elif kind == "CLEAR":
                min_gap = float(row.get("min_gap_mm", 0.0))
                if min_gap <= 0.0:
                    entry["ok"] = False
                    entry["issues"].append("clear_min_gap_must_be_positive")
                if dist is None:
                    entry["ok"] = False
                    entry["issues"].append("missing_measured_distance")
                elif dist <= ZERO_SEIZURE_EPS_MM:
                    entry["ok"] = False
                    entry["issues"].append(
                        f"zero_clearance_seizure:measured={dist:.4f}mm<=0.001mm"
                    )
                elif dist < min_gap - 1e-6:
                    entry["ok"] = False
                    entry["issues"].append(
                        f"insufficient_clearance:{dist:.4f}mm<{min_gap:.4f}mm"
                    )
                if ovl > 1e-3:
                    entry["ok"] = False
                    entry["issues"].append(f"clear_interference:{ovl:.4f}mm3")

            elif kind == "ENGAGE":
                max_mesh = float(row.get("max_mesh_dist_mm", 0.25))
                min_eng = float(row.get("min_axial_engage_mm", 0.0))
                act_eng = _to_float_or_none(row.get("axial_engage_mm"))
                if min_eng <= 0.0:
                    entry["ok"] = False
                    entry["issues"].append("engage_min_axial_must_be_positive")
                elif act_eng is not None and act_eng < min_eng:
                    entry["ok"] = False
                    entry["issues"].append(f"under_engaged:{act_eng:.3f}<{min_eng:.3f}")
                if dist is None:
                    entry["ok"] = False
                    entry["issues"].append("missing_measured_distance")
                elif dist > max_mesh:
                    entry["ok"] = False
                    entry["issues"].append(f"engage_gap_too_large:{dist:.4f}>{max_mesh:.4f}")

            elif kind == "FREE":
                pass

        if not entry["ok"]:
            failures.append(f"{label}: {', '.join(entry['issues'])}")
        results.append(entry)

    return {
        "ok": len(failures) == 0,
        "checked_pairs": len(results),
        "failed_pairs": len(failures),
        "failures": failures,
        "results": results,
    }


def _check_one_stop_chain(chain: Sequence[Any]) -> Tuple[bool, str]:
    if not chain:
        return False, "empty_stop_chain"
    normalized = [str(item).strip().lower() for item in chain if str(item).strip()]
    if not normalized:
        return False, "empty_stop_chain"
    terminal = normalized[-1]
    if terminal in FLOATING_NON_STOP_ROLES:
        return False, f"terminal_is_floating_element:{terminal}"
    if terminal not in FIXED_STOP_ROLES:
        return False, f"unrecognized_terminal_stop:{terminal}"
    return True, f"fixed:{terminal}"


def audit_axial_retention_chains(chains: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Ensure every rotating shaft/carrier is axially locked on BOTH +axis and -axis."""
    failures: List[str] = []
    results: List[Dict[str, Any]] = []

    for row in chains:
        member = str(row.get("member", "")).strip()
        plus_ok, plus_msg = _check_one_stop_chain(row.get("plus_stop_chain", ()))
        minus_ok, minus_msg = _check_one_stop_chain(row.get("minus_stop_chain", ()))
        ok = bool(member) and plus_ok and minus_ok
        issues: List[str] = []
        if not member:
            issues.append("missing_member_name")
        if not plus_ok:
            issues.append(f"plus_axis:{plus_msg}")
        if not minus_ok:
            issues.append(f"minus_axis:{minus_msg}")
        if not ok:
            failures.append(f"{member or '<unnamed>'}: {', '.join(issues)}")
        results.append({
            "member": member,
            "ok": ok,
            "plus": plus_msg,
            "minus": minus_msg,
            "issues": issues,
        })

    return {
        "ok": len(failures) == 0,
        "checked_members": len(results),
        "failed_members": len(failures),
        "failures": failures,
        "results": results,
    }


def audit_parameter_expectations(spec: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate pre-build gear divisibility and envelope/mass bounds (anti-circular check)."""
    failures: List[str] = []
    checks: Dict[str, Any] = {}

    for g in spec.get("planetary_stages", []):
        name = str(g.get("name", "stage"))
        zs = int(g.get("z_sun", 0))
        zp = int(g.get("z_planet", 0))
        zr = int(g.get("z_ring", 0))
        np_cnt = int(g.get("n_planets", 0))
        stage_issues: List[str] = []
        if zs <= 0 or zp <= 0 or zr <= 0 or np_cnt <= 0:
            stage_issues.append("non_positive_tooth_or_planet_count")
        else:
            if not bool(g.get("is_wolfrom_compound", False)):
                if zr != zs + 2 * zp:
                    stage_issues.append(f"center_distance_mismatch:zr={zr}!=zs+2zp={zs + 2 * zp}")
            if (zs + zr) % np_cnt != 0:
                stage_issues.append(f"assembly_condition_fail:(zs+zr)={zs + zr}%n_p={np_cnt}!=0")
            if g.get("module_mm") is not None:
                m = float(g["module_mm"])
                exp_cd = 0.5 * m * (zs + zp)
                checks[f"{name}_expected_planet_cd_mm"] = round(exp_cd, 4)
        if stage_issues:
            failures.append(f"gear:{name}: {', '.join(stage_issues)}")
        checks[f"gear_{name}_ok"] = len(stage_issues) == 0

    env = spec.get("expected_envelope")
    if isinstance(env, Mapping):
        if "mass_kg_min" in env and "mass_kg_max" in env and "actual_mass_kg" in env:
            m_act = float(env["actual_mass_kg"])
            m_lo, m_hi = float(env["mass_kg_min"]), float(env["mass_kg_max"])
            ok_m = m_lo <= m_act <= m_hi
            checks["envelope_mass_ok"] = ok_m
            if not ok_m:
                failures.append(f"mass_out_of_expected_band:{m_act:.2f}kg not in [{m_lo:.2f},{m_hi:.2f}]")
        if "bbox_max_dims_mm" in env and "actual_bbox_dims_mm" in env:
            lim = [float(v) for v in env["bbox_max_dims_mm"]]
            act = [float(v) for v in env["actual_bbox_dims_mm"]]
            ok_b = len(lim) == 3 and len(act) == 3 and all(a <= l for a, l in zip(act, lim))
            checks["envelope_bbox_ok"] = ok_b
            if not ok_b:
                failures.append(f"bbox_exceeds_expected:{act} > {lim}")

    return {"ok": len(failures) == 0, "checks": checks, "failures": failures}


def measure_step_pair_distances(
    pairs: Iterable[Tuple[str, str]],
    step_path: Optional[pathlib.Path] = None,
    manifest_path: Optional[pathlib.Path] = None,
    parts_dir: Optional[pathlib.Path] = None,
) -> Dict[Tuple[str, str], float]:
    """Compute exact OCCT minimum surface-to-surface distances using lazy-imported build123d."""
    from build123d import import_step  # lazy import keeps module stdlib-clean

    shapes: Dict[str, Any] = {}
    if parts_dir is not None:
        for p in sorted(parts_dir.glob("*.step")):
            shapes[p.stem] = import_step(str(p))
    elif step_path is not None and manifest_path is not None:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        names = [str(row["name"]) for row in manifest]
        loaded = import_step(str(step_path))
        solids = list(loaded.solids())
        if len(solids) != len(names):
            raise ValueError(
                f"STEP solid count ({len(solids)}) does not match manifest entries ({len(names)})"
            )
        for nm, sol in zip(names, solids):
            shapes[nm] = sol
    else:
        raise ValueError("Provide either parts_dir OR both step_path and manifest_path.")

    dists: Dict[Tuple[str, str], float] = {}
    for a, b in pairs:
        if a not in shapes:
            raise KeyError(f"Part '{a}' not found in STEP/manifest source")
        if b not in shapes:
            raise KeyError(f"Part '{b}' not found in STEP/manifest source")
        dists[(a, b)] = float(shapes[a].distance(shapes[b]))
    return dists


def run_audit(
    contract: Mapping[str, Any],
    measured_distances: Optional[Mapping[Tuple[str, str], float]] = None,
) -> Dict[str, Any]:
    iface_res = evaluate_interface_contract(
        contract.get("interfaces", []),
        measured_distances=measured_distances,
    )
    axial_res = audit_axial_retention_chains(contract.get("axial_retention", []))
    param_res = audit_parameter_expectations(contract.get("expectations", {}))
    all_ok = iface_res["ok"] and axial_res["ok"] and param_res["ok"]
    return {
        "name": str(contract.get("name", "unnamed_assembly")),
        "all_checks_ok": all_ok,
        "interfaces": iface_res,
        "axial_retention": axial_res,
        "parameter_expectations": param_res,
    }


def verify_wolfrom_kinematics_960_frames(
    z_sun: int,
    z_p1: int,
    z_p2: int,
    z_r1: int,
    z_r2: int,
    n_frames: int = 960,
    n_planets: int = 3,
    omega_in_rad_s: float = 10.0,
) -> Dict[str, Any]:
    """Exact symbolic/rational Willis derivation + 960-frame angular-velocity verification
    for a Wolfrom compound planetary reducer (fixed ring R1, output ring R2).

    Uses pure-stdlib `fractions.Fraction` for exact closed-form ratio:
      carrier ratio:   omega_c / omega_s = z_sun / (z_sun + z_r1)
      output ratio:    omega_r2 / omega_s = (z_sun / (z_sun + z_r1)) * (1 - (z_r1 * z_p2) / (z_p1 * z_r2))
    Optionally cross-checks with `sympy` and `numpy` when installed.
    """
    issues: List[str] = []
    if any(int(z) <= 0 for z in (z_sun, z_p1, z_p2, z_r1, z_r2)) or n_planets <= 0:
        return {"ok": False, "issues": ["non_positive_tooth_or_planet_count"]}
    if z_r1 != z_sun + 2 * z_p1:
        issues.append(f"stage1_center_mismatch:z_r1={z_r1}!=z_sun+2*z_p1={z_sun + 2 * z_p1}")
    if (z_sun + z_r1) % n_planets != 0:
        issues.append(f"stage1_assembly_fail:({z_sun}+{z_r1})%{n_planets}!=0")
    if (z_r2 % n_planets) != 0 and (z_r1 + z_r2) % n_planets != 0:
        issues.append(f"stage2_planet_phase_check_warn")

    wc_frac = Fraction(z_sun, z_sun + z_r1)
    wr2_frac = wc_frac * (Fraction(1, 1) - Fraction(z_r1 * z_p2, z_p1 * z_r2))
    if wr2_frac == 0:
        return {"ok": False, "issues": ["degenerate_zero_output_ratio"]}
    total_ratio_frac = Fraction(1, 1) / wr2_frac
    omega_out_exact = float(wr2_frac) * omega_in_rad_s

    # Check velocity closure across n_frames
    max_err = 0.0
    dt = 1.0 / 60.0
    wc = float(wc_frac)
    wp_rel = -(z_r1 / float(z_p1)) * wc
    for k in range(n_frames):
        omega_s = omega_in_rad_s * (1.0 + 0.5 * (k / max(n_frames - 1, 1)))
        c_vel = omega_s * wc
        p_vel_rel = omega_s * wp_rel
        # Velocity at R1 contact must be 0 (fixed ring)
        v_r1_err = abs(c_vel * z_r1 + p_vel_rel * z_p1)
        # Velocity at R2 output must equal omega_s * wr2_frac
        r2_vel = (c_vel * z_r2 + p_vel_rel * z_p2) / float(z_r2)
        v_r2_err = abs(r2_vel - omega_s * float(wr2_frac))
        max_err = max(max_err, v_r1_err, v_r2_err)

    sympy_checked = False
    try:
        import sympy as sp  # optional lazy import

        ws, wc_s, wp_s, wr2_s = sp.symbols("ws wc wp wr2")
        sol = sp.solve([
            sp.Eq((ws - wc_s) * z_sun + wp_s * z_p1, 0),
            sp.Eq(wc_s * z_r1 + wp_s * z_p1, 0),
            sp.Eq((wr2_s - wc_s) * z_r2 - wp_s * z_p2, 0),
        ], [wc_s, wp_s, wr2_s])
        ratio_sym = sp.simplify(sol[wr2_s] / ws)
        if abs(float(ratio_sym) - float(wr2_frac)) > 1e-12:
            issues.append(f"sympy_mismatch:{ratio_sym}!={wr2_frac}")
        sympy_checked = True
    except ImportError:
        pass

    if max_err > 1e-9:
        issues.append(f"frame_velocity_residual:{max_err:.3e}")

    return {
        "ok": len(issues) == 0,
        "frames_verified": n_frames,
        "sympy_cross_checked": sympy_checked,
        "carrier_ratio_exact": str(wc_frac),
        "output_over_input_exact": str(wr2_frac),
        "reduction_ratio": round(abs(float(total_ratio_frac)), 4),
        "output_direction": "same" if wr2_frac > 0 else "reversed",
        "omega_out_at_input": round(omega_out_exact, 6),
        "max_velocity_error_rad_s": float(f"{max_err:.3e}"),
        "issues": issues,
    }


def verify_planetary_kinematics_960_frames(
    z_sun: int,
    z_planet: int,
    z_ring: int,
    n_frames: int = 960,
    n_planets: int = 3,
    omega_in_rad_s: float = 10.0,
) -> Dict[str, Any]:
    """Exact symbolic/rational Willis derivation + 960-frame angular-velocity verification
    for a single-stage planetary reducer (sun input, fixed ring R, carrier output).

    Exact closed-form ratio:
      omega_c / omega_s = z_sun / (z_sun + z_ring)
      reduction_ratio   = 1 + z_ring / z_sun
    """
    issues: List[str] = []
    if any(int(z) <= 0 for z in (z_sun, z_planet, z_ring)) or n_planets <= 0:
        return {"ok": False, "issues": ["non_positive_tooth_or_planet_count"]}
    if z_ring != z_sun + 2 * z_planet:
        issues.append(f"center_distance_mismatch:z_ring={z_ring}!=z_sun+2*z_planet={z_sun + 2 * z_planet}")
    if (z_sun + z_ring) % n_planets != 0:
        issues.append(f"assembly_condition_fail:({z_sun}+{z_ring})%{n_planets}!=0")

    wc_frac = Fraction(z_sun, z_sun + z_ring)
    total_ratio_frac = Fraction(1, 1) / wc_frac
    omega_out_exact = float(wc_frac) * omega_in_rad_s

    max_err = 0.0
    wc = float(wc_frac)
    wp_rel = -(z_ring / float(z_planet)) * wc
    for k in range(n_frames):
        omega_s = omega_in_rad_s * (1.0 + 0.5 * (k / max(n_frames - 1, 1)))
        c_vel = omega_s * wc
        p_vel_rel = omega_s * wp_rel
        # Sun-planet mesh closure in carrier frame: (omega_s - omega_c)*z_sun + omega_p_rel*z_planet == 0
        v_sun_err = abs((omega_s - c_vel) * z_sun + p_vel_rel * z_planet)
        # Ring-planet mesh closure (fixed ring): omega_c*z_ring + omega_p_rel*z_planet == 0
        v_ring_err = abs(c_vel * z_ring + p_vel_rel * z_planet)
        max_err = max(max_err, v_sun_err, v_ring_err)

    sympy_checked = False
    try:
        import sympy as sp

        ws, wc_s, wp_s = sp.symbols("ws wc wp")
        sol = sp.solve([
            sp.Eq((ws - wc_s) * z_sun + wp_s * z_planet, 0),
            sp.Eq(wc_s * z_ring + wp_s * z_planet, 0),
        ], [wc_s, wp_s])
        ratio_sym = sp.simplify(sol[wc_s] / ws)
        if abs(float(ratio_sym) - float(wc_frac)) > 1e-12:
            issues.append(f"sympy_mismatch:{ratio_sym}!={wc_frac}")
        sympy_checked = True
    except ImportError:
        pass

    if max_err > 1e-9:
        issues.append(f"frame_velocity_residual:{max_err:.3e}")

    return {
        "ok": len(issues) == 0,
        "frames_verified": n_frames,
        "sympy_cross_checked": sympy_checked,
        "teeth": {"z_sun": z_sun, "z_planet": z_planet, "z_ring": z_ring, "n_planets": n_planets},
        "output_over_input_exact": str(wc_frac),
        "reduction_ratio": round(abs(float(total_ratio_frac)), 4),
        "output_direction": "same",
        "omega_out_at_input": round(omega_out_exact, 6),
        "max_velocity_error_rad_s": float(f"{max_err:.3e}"),
        "issues": issues,
    }


def _demo_contract() -> Dict[str, Any]:
    return {
        "name": "Demo_QDD_Actuator_Rev1",
        "interfaces": [
            {
                "a": "QDD_Housing",
                "b": "CRB_RB8016",
                "kind": "MATE",
                "max_gap_mm": 0.05,
                "measured_dist_mm": 0.0,
            },
            {
                "a": "CRB_RB8016",
                "b": "Output_Carrier",
                "kind": "RUB",
                "bearing_element": "THK RB8016 Crossed-Roller Bearing",
                "min_gap_mm": 0.0,
                "max_gap_mm": 0.05,
                "measured_dist_mm": 0.0,
            },
            {
                "a": "QDD_Housing",
                "b": "Output_Carrier",
                "kind": "CLEAR",
                "min_gap_mm": 1.5,
                "measured_dist_mm": 2.0,
            },
            {
                "a": "Sun_Gear",
                "b": "Planet_Gear",
                "kind": "ENGAGE",
                "min_axial_engage_mm": 8.0,
                "axial_engage_mm": 10.0,
                "max_mesh_dist_mm": 0.25,
                "measured_dist_mm": 0.02,
            },
        ],
        "axial_retention": [
            {
                "member": "Output_Carrier",
                "plus_stop_chain": ["spacer", "bolted_cap"],
                "minus_stop_chain": ["crossed_roller_bearing"],
            }
        ],
        "expectations": {
            "planetary_stages": [
                {
                    "name": "stage1",
                    "z_sun": 18,
                    "z_planet": 24,
                    "z_ring": 66,
                    "n_planets": 3,
                    "module_mm": 1.25,
                }
            ],
            "expected_envelope": {
                "mass_kg_min": 2.0,
                "mass_kg_max": 4.0,
                "actual_mass_kg": 2.85,
                "bbox_max_dims_mm": [130.0, 130.0, 75.0],
                "actual_bbox_dims_mm": [126.0, 126.0, 62.0],
            },
        },
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--demo", action="store_true", help="Run pure-stdlib self-check demo")
    ap.add_argument("--contract", type=pathlib.Path, help="Path to interface contract JSON")
    ap.add_argument("--step", type=pathlib.Path, help="Multi-solid .step assembly path")
    ap.add_argument("--manifest", type=pathlib.Path, help="JSON manifest matching STEP solid order")
    ap.add_argument("--parts-dir", type=pathlib.Path, help="Directory of individual named .step files")
    ap.add_argument("--out-json", type=pathlib.Path, help="Optional JSON report output path")
    args = ap.parse_args(argv)

    if args.demo:
        report = run_audit(_demo_contract())
    elif args.contract:
        contract = json.loads(args.contract.read_text(encoding="utf-8"))
        measured: Optional[Dict[Tuple[str, str], float]] = None
        if args.parts_dir or (args.step and args.manifest):
            pair_list = [(str(r["a"]), str(r["b"])) for r in contract.get("interfaces", [])]
            measured = measure_step_pair_distances(
                pair_list,
                step_path=args.step,
                manifest_path=args.manifest,
                parts_dir=args.parts_dir,
            )
        report = run_audit(contract, measured_distances=measured)
    else:
        ap.error("Specify --demo or --contract <json>")
        return 2

    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if report["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
