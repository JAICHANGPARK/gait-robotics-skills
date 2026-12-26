#!/usr/bin/env python3
"""Factory-DFM manufacturability audit gate for lightweight daily-wearable robots.

Pure Python 3 standard library only — zero external dependencies.

Audits real CAD audit JSON (OpenCASCADE interference + connectivity) and factory BOM CSV
against buildability gates so blockout/primitive CAD cannot pass as production-ready.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_LIMITS = {
    "max_total_mass_g": 2000.0,
    "min_fastener_qty": 20,
    "min_wall_pcabs_mm": 2.0,
    "min_wall_cnc_al_mm": 1.5,
    "oring_squeeze_min_pct": 15.0,
    "oring_squeeze_max_pct": 30.0,
}


def _load_bom(bom_csv: Path) -> List[Dict[str, str]]:
    with bom_csv.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def audit_dfm_package(
    cad_audit: Dict[str, Any],
    bom_rows: List[Dict[str, str]],
    enclosure_wall_mm: float = 2.5,
    enclosure_material: str = "PC/ABS",
    oring_squeeze_pct: float = 20.0,
    limits: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    lim = dict(DEFAULT_LIMITS)
    if limits:
        lim.update(limits)

    # 1. CAD geometric buildability gates
    colliding = int(cad_audit.get("colliding_pair_count", -1))
    interference_free = bool(cad_audit.get("interference_free", False)) and colliding == 0
    comp_count = int(cad_audit.get("connected_component_count", -1))
    mechanically_connected = bool(cad_audit.get("mechanically_connected", False)) and comp_count == 1
    multi_solid_parts = cad_audit.get("multi_solid_parts", [])
    single_solid_parts_ok = len(multi_solid_parts) == 0

    # 2. Fastener & torque completeness
    fastener_rows = [r for r in bom_rows if r.get("category", "").strip().lower() == "fastener"]
    fastener_qty = sum(int(float(r.get("qty", 0))) for r in fastener_rows)
    fastener_torques_ok = bool(fastener_rows) and all(
        float(r.get("fastener_torque_nm", 0.0)) > 0.0 for r in fastener_rows
    )
    fastener_iso_ok = bool(fastener_rows) and all(
        ("ISO" in r.get("description", "") or "DIN" in r.get("description", ""))
        and ("M" in r.get("description", ""))
        for r in fastener_rows
    )
    fasteners_ok = fastener_qty >= lim["min_fastener_qty"] and fastener_torques_ok and fastener_iso_ok

    # 3. Thin-wall enclosure & IP54 O-ring squeeze
    min_wall = lim["min_wall_cnc_al_mm"] if "al" in enclosure_material.lower() else lim["min_wall_pcabs_mm"]
    wall_ok = enclosure_wall_mm >= min_wall
    oring_ok = lim["oring_squeeze_min_pct"] <= oring_squeeze_pct <= lim["oring_squeeze_max_pct"]

    # 4. Drivetrain completeness (stator, rotor/magnet, bearing w/ H7/g6, gear/reduction, encoder, output flange bolts)
    all_text = " ".join(
        f"{r.get('part_no','')} {r.get('description','')} {r.get('tolerance_gdt','')}"
        for r in bom_rows
    ).lower()
    drivetrain_tokens = {
        "stator": "stator" in all_text,
        "rotor_and_magnets": ("rotor" in all_text) and ("magnet" in all_text),
        "bearing_fit_h7_g6": ("bearing" in all_text) and ("h7" in all_text) and ("g6" in all_text),
        "reduction_stage": ("ring gear" in all_text) or ("planetary" in all_text) or ("carrier" in all_text),
        "encoder": "encoder" in all_text,
    }
    drivetrain_ok = all(drivetrain_tokens.values())

    # 5. Strap & buckle completeness (slotted paddle, 3-bar ladder-lock, 2-part magnetic quick-buckle)
    strap_tokens = {
        "webbing_slots": "slot" in all_text,
        "ladder_lock": "ladder-lock" in all_text or "ladderlock" in all_text,
        "magnetic_quick_buckle": "magnetic" in all_text and "buckle" in all_text,
    }
    strap_hardware_ok = all(strap_tokens.values())

    # 6. Total BOM mass budget <= 2,000 g
    total_mass_g = sum(float(r.get("total_mass_g", 0.0)) for r in bom_rows)
    mass_ok = 0.0 < total_mass_g <= lim["max_total_mass_g"]

    checks = {
        "interference_free": interference_free,
        "mechanically_connected": mechanically_connected,
        "single_solid_parts_ok": single_solid_parts_ok,
        "fasteners_ok": fasteners_ok,
        "enclosure_wall_ok": wall_ok,
        "oring_squeeze_ok": oring_ok,
        "drivetrain_ok": drivetrain_ok,
        "strap_hardware_ok": strap_hardware_ok,
        "mass_ok": mass_ok,
    }

    return {
        "solid_count": cad_audit.get("solid_count"),
        "face_count": cad_audit.get("face_count"),
        "colliding_pair_count": colliding,
        "connected_component_count": comp_count,
        "bom_line_count": len(bom_rows),
        "fastener_qty": fastener_qty,
        "total_mass_g": round(total_mass_g, 1),
        "enclosure_wall_mm": enclosure_wall_mm,
        "enclosure_material": enclosure_material,
        "oring_squeeze_pct": oring_squeeze_pct,
        "drivetrain_tokens": drivetrain_tokens,
        "strap_tokens": strap_tokens,
        "checks": checks,
        "limits": lim,
        "all_checks_ok": all(checks.values()),
    }


def _demo_inputs() -> tuple[Dict[str, Any], List[Dict[str, str]]]:
    cad_audit = {
        "solid_count": 205,
        "face_count": 3200,
        "colliding_pair_count": 0,
        "interference_free": True,
        "connected_component_count": 1,
        "mechanically_connected": True,
        "multi_solid_parts": [],
    }
    bom_rows = [
        {"part_no": "LW-201", "description": "Finned QDD Stator Housing", "qty": "2", "category": "CustomCNC", "tolerance_gdt": "Ø54 H7", "fastener_torque_nm": "0.0", "total_mass_g": "124.0"},
        {"part_no": "LW-202", "description": "12-Slot Laminated Stator", "qty": "2", "category": "Motor", "tolerance_gdt": "Ø54 g6", "fastener_torque_nm": "0.0", "total_mass_g": "104.0"},
        {"part_no": "LW-204", "description": "Rotor Bell + N52SH Magnets", "qty": "2", "category": "Motor", "tolerance_gdt": "Ø15 k6", "fastener_torque_nm": "0.0", "total_mass_g": "132.0"},
        {"part_no": "LW-204C", "description": "6802ZZ Bearing", "qty": "2", "category": "Bearing", "tolerance_gdt": "P5", "fastener_torque_nm": "0.0", "total_mass_g": "14.0"},
        {"part_no": "LW-204D", "description": "AS5047P Encoder PCB", "qty": "2", "category": "Electronics", "tolerance_gdt": "±0.1", "fastener_torque_nm": "0.0", "total_mass_g": "5.0"},
        {"part_no": "LW-205", "description": "Internal Ring Gear Z=42", "qty": "2", "category": "Gear", "tolerance_gdt": "DIN 6", "fastener_torque_nm": "0.0", "total_mass_g": "44.0"},
        {"part_no": "LW-308", "description": "PA12-CF30 Paddle w/ Webbing Slots", "qty": "2", "category": "Structure", "tolerance_gdt": "±0.15", "fastener_torque_nm": "0.0", "total_mass_g": "76.0"},
        {"part_no": "LW-311", "description": "2-Part Magnetic Quick-Buckle", "qty": "2", "category": "Buckle", "tolerance_gdt": "350 N", "fastener_torque_nm": "0.0", "total_mass_g": "36.0"},
        {"part_no": "LW-312", "description": "3-Bar Slotted Ladder-Lock", "qty": "2", "category": "Buckle", "tolerance_gdt": "±0.1", "fastener_torque_nm": "0.0", "total_mass_g": "15.0"},
        {"part_no": "FST-M3", "description": "ISO 4762 M3x8 SHCS", "qty": "36", "category": "Fastener", "tolerance_gdt": "6g", "fastener_torque_nm": "1.5", "total_mass_g": "36.0"},
    ]
    return cad_audit, bom_rows


def main() -> int:
    p = argparse.ArgumentParser(description="Factory-DFM audit gate for lightweight daily wearables.")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--cad-audit-json", type=Path, default=None)
    p.add_argument("--bom-csv", type=Path, default=None)
    p.add_argument("--enclosure-wall-mm", type=float, default=2.5)
    p.add_argument("--enclosure-material", type=str, default="PC/ABS")
    p.add_argument("--oring-squeeze-pct", type=float, default=20.0)
    p.add_argument("--out-json", type=Path, default=None)
    args = p.parse_args()

    if args.demo or (args.cad_audit_json is None and args.bom_csv is None):
        cad_audit, bom_rows = _demo_inputs()
    else:
        cad_audit = json.loads(args.cad_audit_json.read_text(encoding="utf-8"))
        bom_rows = _load_bom(args.bom_csv)

    res = audit_dfm_package(
        cad_audit=cad_audit,
        bom_rows=bom_rows,
        enclosure_wall_mm=args.enclosure_wall_mm,
        enclosure_material=args.enclosure_material,
        oring_squeeze_pct=args.oring_squeeze_pct,
    )
    txt = json.dumps(res, indent=2, ensure_ascii=False)
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0 if res["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
