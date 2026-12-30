#!/usr/bin/env python3
"""
ISO 13485-style Part-by-Part Assembly Guide & Work Instruction Generator.

Pure Python 3 standard library only.
Supports two profiles:
  - gaitlite_w1   : Lightweight Daily Hip-Assist Robot (ingests manufacturing_bom.csv, 51 rows / 146 pcs)
  - exo_12dof_sci : 12-DOF Clinical SCI Exoskeleton (ingests master_assembly_ebom.json, 7 modules / 157 PNs / 1,981 pcs)

Exports:
  - ASSEMBLY_GUIDE.ko.md (or .en.md)
  - assembly_plan.json
  - assembly_checklist.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ISO_TORQUE_LIMITS_NM: Dict[str, float] = {
    "M2": 0.4,
    "M2.5": 0.8,
    "M3": 2.2,
    "M4": 5.0,
    "M5": 9.8,
    "M6": 17.0,
}


# ---------------------------------------------------------------------------
# BOM / eBOM Ingestion
# ---------------------------------------------------------------------------

def load_gaitlite_bom_csv(csv_path: Path) -> List[Dict[str, Any]]:
    parts: List[Dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pn = (row.get("part_no") or "").strip()
            if not pn:
                continue
            qty = int(float(row.get("qty") or 0))
            unit_mass = float(row.get("est_unit_mass_g") or 0.0)
            total_mass = float(row.get("total_mass_g") or (unit_mass * qty))
            torque = float(row.get("fastener_torque_nm") or 0.0)
            parts.append(
                {
                    "part_no": pn,
                    "name": (row.get("description") or "").strip(),
                    "qty": qty,
                    "category": (row.get("category") or "").strip(),
                    "material": (row.get("material_spec") or "").strip(),
                    "process": (row.get("manufacturing_process") or "").strip(),
                    "tolerance": (row.get("tolerance_gdt") or "").strip(),
                    "finish": (row.get("finish_treatment") or "").strip(),
                    "torque_nm": torque,
                    "unit_mass_g": unit_mass,
                    "total_mass_g": total_mass,
                    "module_id": _gaitlite_module_of(pn),
                    "source_spec": (row.get("source_spec") or "").strip(),
                }
            )
    return parts


def _gaitlite_module_of(part_no: str) -> str:
    if part_no.startswith("LW-1"):
        return "SPINE-BELT"
    if part_no.startswith("LW-2"):
        return "QDD-HIP"
    if part_no.startswith("LW-3"):
        return "THIGH-CUFF"
    if part_no.startswith("FST-"):
        return "FASTENERS"
    if part_no.startswith("HAR-"):
        return "HARNESS"
    return "MISC"


def load_exo12dof_ebom_json(json_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    parts: List[Dict[str, Any]] = []
    for pt in data.get("parts", []):
        qty = int(pt.get("qty_per_module", 1)) * int(pt.get("module_qty", 1))
        unit_mass = float(pt.get("unit_mass_g", 0.0))
        parts.append(
            {
                "part_no": str(pt["part_no"]).strip(),
                "name": str(pt.get("name", "")).strip(),
                "qty": qty,
                "category": str(pt.get("category", "")).strip(),
                "material": str(pt.get("material_or_std", "")).strip(),
                "process": str(pt.get("process", "")).strip(),
                "tolerance": str(pt.get("fit_or_tol", "")).strip(),
                "finish": "",
                "torque_nm": float(pt.get("torque_nm", 0.0) or 0.0),
                "unit_mass_g": unit_mass,
                "total_mass_g": round(unit_mass * qty, 2),
                "module_id": str(pt.get("module_id", "")).strip(),
                "sub_assembly": str(pt.get("sub_assembly", "")).strip(),
                "source_spec": "master_assembly_ebom.json",
            }
        )
    meta = {
        "schema": data.get("schema"),
        "patient_fit_cm": data.get("patient_fit_cm"),
        "reference_height_cm": data.get("reference_height_cm"),
        "reference_body_mass_kg": data.get("reference_body_mass_kg"),
        "summary": data.get("summary", {}),
        "module_totals": data.get("module_totals", {}),
        "fastener_audit": data.get("fastener_audit", []),
        "mating_interfaces": data.get("mating_interfaces", []),
    }
    return parts, meta


def _demo_gaitlite_bom() -> List[Dict[str, Any]]:
    rows = [
        ("LW-101", "Contoured Breathable Lumbar Pad", 1, "SoftGoods", 52.0),
        ("LW-102", "CNC Rear Spine Arch", 1, "CustomCNC", 76.0),
        ("LW-103", "GaitLite-4L Mainboard PCBA", 1, "Electronics", 45.0),
        ("LW-104", "Thin-Wall Rear Clamshell", 1, "Enclosure", 94.0),
        ("LW-104B", "IP54 Perimeter EPDM O-Ring", 1, "Seal", 3.5),
        ("LW-108", "21.6V 5.0Ah Swap Battery Pack", 1, "Power", 260.0),
        ("LW-201", "Finned QDD Stator Housing", 2, "CustomCNC", 96.0),
        ("LW-204B", "14-Pole N52SH Arc Magnets", 2, "Motor", 36.0),
        ("LW-204C", "6802ZZ Rotor Bearing", 2, "Bearing", 14.0),
        ("LW-204D", "AS5047P Encoder PCB", 2, "Electronics", 5.0),
        ("LW-209", "RU42 Crossed-Roller Bearing", 2, "Bearing", 68.0),
        ("LW-302", "G10/GFRP Galvanic Isolation Sleeve", 2, "Composite", 8.0),
        ("LW-303", "Aero-Oval CFRP T700 Thigh Blade", 2, "Composite", 72.0),
        ("FST-M25", "ISO 4762 M2.5x6 SHCS", 4, "Fastener", 1.6),
        ("FST-M3B", "ISO 4762 M3x8/10 SHCS", 36, "Fastener", 36.0),
        ("HAR-01", "Silicone Phase/Encoder Harness", 1, "Harness", 24.0),
    ]
    return [
        {
            "part_no": pn,
            "name": name,
            "qty": qty,
            "category": cat,
            "material": "DEMO",
            "process": "DEMO",
            "tolerance": "ISO 2768-m",
            "finish": "",
            "torque_nm": 0.0,
            "unit_mass_g": round(mass / qty, 2),
            "total_mass_g": mass,
            "module_id": _gaitlite_module_of(pn),
            "source_spec": "demo",
        }
        for pn, name, qty, cat, mass in rows
    ]


# ---------------------------------------------------------------------------
# Validation Engine (DAG + 100% BOM + ISO Safety Invariants)
# ---------------------------------------------------------------------------

def validate_assembly_plan(
    plan: Dict[str, Any],
    bom_parts: List[Dict[str, Any]],
) -> Dict[str, Any]:
    steps: List[Dict[str, Any]] = plan.get("steps", [])
    step_ids = [s["step_id"] for s in steps]
    step_map = {s["step_id"]: s for s in steps}

    # 1. Kahn's topological sort (acyclicity + valid depends_on)
    missing_deps: List[Dict[str, str]] = []
    indeg: Dict[str, int] = {sid: 0 for sid in step_ids}
    adj: Dict[str, List[str]] = {sid: [] for sid in step_ids}
    for s in steps:
        sid = s["step_id"]
        for dep in s.get("depends_on", []):
            if dep not in step_map:
                missing_deps.append({"step_id": sid, "missing_dep": dep})
            else:
                adj[dep].append(sid)
                indeg[sid] += 1

    q = deque(sorted([sid for sid, d in indeg.items() if d == 0]))
    topo_order: List[str] = []
    while q:
        u = q.popleft()
        topo_order.append(u)
        for v in sorted(adj[u]):
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    dag_acyclic = (len(topo_order) == len(step_ids)) and (len(missing_deps) == 0)
    topo_rank = {sid: i for i, sid in enumerate(topo_order)}

    # 2. 100% BOM reconciliation
    bom_qty: Dict[str, int] = {}
    for p in bom_parts:
        bom_qty[p["part_no"]] = bom_qty.get(p["part_no"], 0) + int(p["qty"])

    plan_qty: Dict[str, int] = {}
    for s in steps:
        for item in s.get("parts", []):
            pn = item["part_no"]
            plan_qty[pn] = plan_qty.get(pn, 0) + int(item["qty"])

    missing_parts = sorted(set(bom_qty.keys()) - set(plan_qty.keys()))
    unknown_parts = sorted(set(plan_qty.keys()) - set(bom_qty.keys()))
    qty_mismatches = [
        {"part_no": pn, "bom_qty": bom_qty[pn], "plan_qty": plan_qty[pn]}
        for pn in sorted(set(bom_qty.keys()) & set(plan_qty.keys()))
        if bom_qty[pn] != plan_qty[pn]
    ]
    covered = len(set(bom_qty.keys()) & set(plan_qty.keys()))
    total_bom_pns = len(bom_qty)
    bom_coverage_pct = round(100.0 * covered / total_bom_pns, 2) if total_bom_pns else 100.0
    bom_reconciled = (
        not missing_parts and not unknown_parts and not qty_mismatches and bom_coverage_pct == 100.0
    )

    # 3. Safety invariants
    # 3a. galvanic_before_cfrp_bolt
    galvanic_part_nos = {"LW-302", "THG-303", "SHK-403", "FT-503"}
    cfrp_part_nos = {"LW-303", "THG-304", "SHK-404", "FT-501"}
    galvanic_steps = [
        s["step_id"]
        for s in steps
        if s.get("is_galvanic_step") or any(i["part_no"] in galvanic_part_nos for i in s.get("parts", []))
    ]
    cfrp_steps = [
        s["step_id"]
        for s in steps
        if s.get("requires_galvanic_check") or any(i["part_no"] in cfrp_part_nos for i in s.get("parts", []))
    ]
    galvanic_violations: List[str] = []
    if cfrp_steps:
        if not galvanic_steps:
            galvanic_violations.append("No galvanic isolation step defined before CFRP bolting.")
        elif dag_acyclic:
            earliest_galv = min(topo_rank[g] for g in galvanic_steps)
            for csid in cfrp_steps:
                # Must have at least one galvanic step at or before this step
                # (same step allowed only if galvanic flag is explicit on that step)
                if topo_rank[csid] < earliest_galv:
                    galvanic_violations.append(
                        f"CFRP step {csid} precedes galvanic isolation step(s) {galvanic_steps}."
                    )
                elif topo_rank[csid] == earliest_galv and csid not in galvanic_steps:
                    galvanic_violations.append(
                        f"CFRP step {csid} has no prior galvanic isolation dependency."
                    )
    galvanic_ok = len(galvanic_violations) == 0

    # 3b. battery_last
    battery_part_nos = {"LW-108", "PEL-115"}
    pcba_steps = [s["step_id"] for s in steps if s.get("is_pcba_step")]
    battery_steps = [
        s["step_id"]
        for s in steps
        if s.get("is_battery_step") or any(i["part_no"] in battery_part_nos for i in s.get("parts", []))
    ]
    battery_violations: List[str] = []
    if battery_steps and pcba_steps and dag_acyclic:
        latest_pcba = max(topo_rank[p] for p in pcba_steps)
        for bsid in battery_steps:
            if topo_rank[bsid] <= latest_pcba:
                battery_violations.append(
                    f"Battery step {bsid} (rank {topo_rank[bsid]}) must occur strictly after all PCBA steps (max rank {latest_pcba})."
                )
    battery_last_ok = len(battery_violations) == 0

    # 3c. esd_on_pcba
    esd_violations: List[str] = []
    for s in steps:
        if s.get("is_pcba_step"):
            has_flag = bool(s.get("esd_required"))
            text_blob = " ".join(
                s.get("safety_warnings", []) + s.get("tools", []) + [s.get("title", "")]
            ).upper()
            has_esd_text = "ESD" in text_blob
            if not (has_flag and has_esd_text):
                esd_violations.append(
                    f"PCBA step {s['step_id']} missing esd_required=True or ESD strap/mat control."
                )
    esd_ok = len(esd_violations) == 0

    # 3d. torque_within_iso
    torque_violations: List[str] = []
    for s in steps:
        for t in s.get("torques", []):
            thread = str(t.get("thread", "")).strip().upper()
            val = float(t.get("torque_nm", 0.0))
            limit = ISO_TORQUE_LIMITS_NM.get(thread)
            if limit is not None and val > limit + 1e-9:
                torque_violations.append(
                    f"Step {s['step_id']} fastener {thread} torque {val} N·m exceeds ISO limit {limit} N·m."
                )
    torque_ok = len(torque_violations) == 0

    safety_checks = {
        "dag_acyclic": dag_acyclic,
        "bom_reconciled": bom_reconciled,
        "galvanic_before_cfrp_bolt": galvanic_ok,
        "battery_last": battery_last_ok,
        "esd_on_pcba": esd_ok,
        "torque_within_iso": torque_ok,
    }
    all_checks_ok = all(safety_checks.values())

    return {
        "all_checks_ok": all_checks_ok,
        "dag_acyclic": dag_acyclic,
        "missing_deps": missing_deps,
        "topological_order": topo_order,
        "bom_unique_pns": total_bom_pns,
        "bom_total_instances": sum(bom_qty.values()),
        "plan_total_instances": sum(plan_qty.values()),
        "bom_coverage_pct": bom_coverage_pct,
        "missing_parts": missing_parts,
        "unknown_parts": unknown_parts,
        "qty_mismatches": qty_mismatches,
        "safety_checks": safety_checks,
        "violations": {
            "galvanic_before_cfrp_bolt": galvanic_violations,
            "battery_last": battery_violations,
            "esd_on_pcba": esd_violations,
            "torque_within_iso": torque_violations,
        },
    }


# ---------------------------------------------------------------------------
# Plan Builders
# ---------------------------------------------------------------------------

def _split_part_items(
    qty_map: Dict[str, int],
    assignments: List[Tuple[str, Optional[int]]],
) -> List[Dict[str, Any]]:
    """Convert [(part_no, qty_or_None)] into explicit part dicts using BOM qty when None."""
    out: List[Dict[str, Any]] = []
    for pn, q in assignments:
        if pn in qty_map:
            out.append({"part_no": pn, "qty": qty_map[pn] if q is None else q})
    return out


def build_gaitlite_plan(bom_parts: List[Dict[str, Any]], lang: str = "ko") -> Dict[str, Any]:
    qty_map = {p["part_no"]: int(p["qty"]) for p in bom_parts}
    ko = lang == "ko"
    t = lambda k, e: k if ko else e

    def pick(pns: List[str]) -> List[Dict[str, Any]]:
        return [{"part_no": pn, "qty": qty_map[pn]} for pn in pns if pn in qty_map]

    steps: List[Dict[str, Any]] = [
        {
            "step_id": "GL-01",
            "module": "SPINE-BELT",
            "title": t("작업대 준비, BOM 키팅 및 3D프린트/사출 황동 인서트 압입", "Bench Prep, BOM Kitting & Brass Heat-Set Inserts"),
            "depends_on": [],
            "duration_min": 12,
            "parts": pick(["LW-104", "LW-105", "LW-106", "LW-107", "LW-109", "LW-110"]),
            "tools": [
                t("ESD 접지 매트 & 손목 스트랩 (1 MΩ)", "ESD Mat & Wrist Strap (1 MΩ)"),
                t("디지털 캘리퍼스 (0.01 mm)", "Digital Calipers (0.01 mm)"),
                t("인서트 압입기 (230 °C PC/ABS용)", "Heat-Set Insert Press (230 °C PC/ABS)"),
                t("99% IPA 무진 와이퍼", "99% IPA Lint-Free Wipes"),
            ],
            "torques": [],
            "poka_yoke": t(
                "BLE 6.0 RF 투명창(LW-105)과 라이트파이프(LW-106)는 비대칭 키홈 방향을 확인하고 클릭음이 날 때까지 수직 장착.",
                "Align asymmetric keyways on RF window (LW-105) and light pipe (LW-106); press until audible snap.",
            ),
            "safety_warnings": [
                t("열압입 팁 화상 주의(230–240 °C). PC/ABS 보스 균열 방지를 위해 압입 후 60초 자연 냉각.", "Hot tip hazard (230–240 °C). Allow 60 s undisturbed cooling to avoid PC/ABS boss cracking."),
            ],
            "qc_check": t("황동 인서트 단면 -0.1 mm 이하 매립, USB-C 개스킷(LW-110) 밀착 확인.", "Inserts seated -0.1 mm below boss face; USB-C gasket (LW-110) flush."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-02",
            "module": "SPINE-BELT",
            "title": t("CNC 등뼈 아치·허리 윙 조립 및 허리 벨트 고정", "CNC Spine Arch, Waist Wings & Belt Mounting"),
            "depends_on": ["GL-01"],
            "duration_min": 15,
            "parts": pick(["LW-101", "LW-102", "LW-111", "LW-112", "LW-113", "LW-113B", "LW-114", "LW-115", "LW-116"])
            + ([{"part_no": "FST-M4A", "qty": 4}] if "FST-M4A" in qty_map else [])
            + ([{"part_no": "FST-M3C", "qty": 4}] if "FST-M3C" in qty_map else [])
            + ([{"part_no": "FST-W4S", "qty": 4}] if "FST-W4S" in qty_map else [])
            + ([{"part_no": "FST-W3", "qty": 4}] if "FST-W3" in qty_map else []),
            "tools": [
                t("토크 드라이버 M3 (1.2 N·m) / M4 (3.0 N·m)", "Torque Driver M3 (1.2 N·m) / M4 (3.0 N·m)"),
                t("Loctite 243 (중강도 블루)", "Loctite 243 (Medium Blue)"),
                t("토크 마킹 펜 (노란색)", "Torque Seal Witness Paint"),
            ],
            "torques": [
                {"joint": "Waist Wing → Spine Arch (M4×16 Geomet)", "thread": "M4", "qty": 4, "torque_nm": 3.0, "retention": "Loctite 243 + DIN 125 M4"},
                {"joint": "Belt Anchor Plate (LW-113B, M3×8)", "thread": "M3", "qty": 4, "torque_nm": 1.2, "retention": "A4-80 + DIN 125 M3"},
            ],
            "poka_yoke": t(
                "좌/우 CNC 허리 윙(LW-111)의 Ø66 mm 고관절 플랜지가 앞쪽으로 향하도록 L/R 각인 확인 후 체결.",
                "Verify L/R laser marks so Ø66 mm hip flanges on waist wings (LW-111) face outward symmetrically.",
            ),
            "safety_warnings": [
                t("M4 나사는 대각선 순서(30%→70%→100%)로 체결해 아치 뒤틀림을 방지.", "Torque M4 bolts diagonally (30%→70%→100%) to prevent spine twist."),
            ],
            "qc_check": t("트윈탭 퀵릴리즈 버클(LW-114) 350 N 전단 걸림·원터치 해제 확인, 요추 패드(LW-101) 중앙 정렬.", "Verify twin-tab QR buckle (LW-114) snap latch & clean release; lumbar pad (LW-101) centered."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-03",
            "module": "SPINE-BELT",
            "title": t("GaitLite-4L 메인보드 PCBA(134×66 mm) 장착 (ESD 필수)", "GaitLite-4L Mainboard PCBA (134×66 mm) Install (ESD)"),
            "depends_on": ["GL-02"],
            "duration_min": 14,
            "parts": pick(["LW-103", "LW-108B", "LW-108C", "LW-110B", "FST-M25"]),
            "tools": [
                t("ESD 접지 손목 스트랩 (매일 저항 테스트 0.75–35 MΩ)", "ESD Wrist Strap (tested 0.75–35 MΩ)"),
                t("이오나이저 송풍기", "Ionized Bench Blower"),
                t("프리시전 토크 드라이버 M2.5 (0.5 N·m)", "Precision Torque Driver M2.5 (0.5 N·m)"),
                t("디지털 멀티미터(DMM)", "Digital Multimeter (DMM)"),
            ],
            "torques": [
                {"joint": "Mainboard PCBA → Spine Standoffs (127×59)", "thread": "M2.5", "qty": 4, "torque_nm": 0.5, "retention": "A4-80 / Dry or Loctite 222"},
            ],
            "poka_yoke": t(
                "MDBT50Q-1MV2 (nRF52840) 안테나 킵아웃이 -X측 RF 투명창(LW-105) 바로 아래에 위치하도록 방향 확인.",
                "Orient MDBT50Q-1MV2 (nRF52840) RF keepout directly beneath -X RF-clear window (LW-105).",
            ),
            "safety_warnings": [
                t("ANSI/ESD S20.20 필수: ESD 매트 접지 + 손목 스트랩 착용, 기판 모서리만 파지.", "ANSI/ESD S20.20 mandatory: grounded ESD mat + wrist strap; handle PCBA strictly by edges."),
                t("ICM-42688-P + BMM350 9축 IMU가 모터 커넥터에서 40.66 mm 이상 이격된 위치 유지 확인.", "Confirm 9-axis ICM-42688-P + BMM350 sits >= 40 mm clear of motor connectors."),
            ],
            "qc_check": t("배터리 미연결 상태에서 DMM으로 VBAT+ ↔ GND 단락 없음(> 10 kΩ) 확인.", "DMM continuity check before power: zero VBAT+ to GND short (> 10 kΩ)."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-04",
            "module": "QDD-HIP",
            "title": t("QDD 좌/우 스테이터 하우징·권선·6802ZZ 베어링·자석 로터 조립", "QDD L/R Stator Housing, Winding, 6802ZZ Bearing & Rotor"),
            "depends_on": [],
            "duration_min": 28,
            "parts": pick(["LW-201", "LW-202", "LW-203", "LW-204", "LW-204B", "LW-204C", "LW-204E"]),
            "tools": [
                t("베어링 압입 지그 (내륜/외륜 전용 슬리브)", "Bearing Press Sleeves (inner/outer race)"),
                t("비자성 황동/POM 자석 정렬 지그", "Non-Magnetic Brass/POM Magnet Jig"),
                t("케블라/니트릴 내절단 장갑 & 보안경", "Cut-Resistant Nitrile Gloves & Safety Glasses"),
                t("LCR 미터 (상저항 0.14 Ω ±5% 확인)", "LCR Meter (verify R_ph 0.14 Ω ±5%)"),
            ],
            "torques": [],
            "poka_yoke": t(
                "N52SH 아크 자석 14극은 N-S 교대 극성 표시 펜으로 검수 후 1개씩 황동 스페이서 지그로 접착(에어갭 0.6 mm).",
                "Verify alternating N-S polarity on all 14 N52SH arc magnets before bonding one-by-one (0.6 mm airgap).",
            ),
            "safety_warnings": [
                t("N52SH 네오디뮴 자석 협착(Pinch) 위험! 강자성 공구 30 cm 밖 이격, 내절단 장갑 및 보안경 필수.", "N52SH magnet pinch hazard! Keep ferrous tools > 30 cm away; gloves & eye protection required."),
                t("6802ZZ 베어링 압입 시 절대 볼을 통해 하중 전달 금지(내/외륜 면만 가압).", "Press 6802ZZ strictly on inner or outer race—never transmit force through balls."),
            ],
            "qc_check": t("상저항 U-V / V-W / W-U 모두 0.14 Ω ±5% 대칭, 엔코더 자석(LW-204E) 런아웃 < 0.05 mm.", "Phase resistance symmetric (0.14 Ω ±5%); encoder magnet runout < 0.05 mm."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-05",
            "module": "QDD-HIP",
            "title": t("유성감속기(Z=60/24/12, 6.00:1)·THK RB3510 베어링·AS5047P 엔코더 조립", "6.00:1 Planetary (Z=60/24/12), THK RB3510 & AS5047P Encoder"),
            "depends_on": ["GL-04"],
            "duration_min": 25,
            "parts": pick(["LW-201B", "LW-204D", "LW-205", "LW-206", "LW-207", "LW-208", "LW-209", "LW-210"])
            + ([{"part_no": "FST-M3B", "qty": 24}] if "FST-M3B" in qty_map else [])
            + ([{"part_no": "FST-D3", "qty": 4}] if "FST-D3" in qty_map else []),
            "tools": [
                t("ESD 접지 손목 스트랩 (AS5047P 취급)", "ESD Wrist Strap (AS5047P handling)"),
                t("MoS2 합성 구리스 (치면 도포 0.3 g/조)", "MoS2 Synthetic Grease (0.3 g/mesh)"),
                t("토크 드라이버 M3 (1.5 N·m) + Loctite 243", "Torque Driver M3 (1.5 N·m) + Loctite 243"),
                t("다이얼 게이지 (런아웃 < 0.005 mm)", "Dial Test Indicator (< 0.005 mm runout)"),
            ],
            "torques": [
                {"joint": "QDD Stator Mount / Cap / CRB Retainer", "thread": "M3", "qty": 24, "torque_nm": 1.5, "retention": "Loctite 243 (12.9)"},
            ],
            "poka_yoke": t(
                "AS5047P 14비트 엔코더 PCB(LW-204D)는 Ø6×2.5 mm 자석(LW-204E)과 축방향 에어갭 1.0 mm, 동심도 ±0.10 mm 이내로 정렬.",
                "Center AS5047P 14-bit encoder PCB (LW-204D) with 1.0 mm axial airgap & ±0.10 mm concentricity to magnet (LW-204E).",
            ),
            "safety_warnings": [
                t("ANSI/ESD S20.20 필수: AS5047P 엔코더 PCB 장착 시 ESD 스트랩 착용.", "ANSI/ESD S20.20 required while handling AS5047P encoder PCB."),
                t("구리스 과도포 금지(엔코더 PCB 오염 및 브레이크 슬립 방지).", "Do not over-grease gears to prevent encoder contamination."),
            ],
            "qc_check": t("출력 플랜지를 손으로 3회전 이상 돌렸을 때 걸림·이음 없이 부드럽고, THK RB3510 (ID35/OD55/W10) 런아웃 < 0.005 mm.", "Rotate output 3 full turns smoothly with zero binding; THK RB3510 runout < 0.005 mm."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-06",
            "module": "THIGH-CUFF",
            "title": t("G10/GFRP 갈바닉 절연 슬리브 장착 (CFRP 체결 전 필수)", "G10/GFRP Galvanic Isolation Sleeve Install (Pre-CFRP)"),
            "depends_on": [],
            "duration_min": 8,
            "parts": pick(["LW-302"]),
            "tools": [
                t("99% IPA 무진 와이퍼", "99% IPA Wipes"),
                t("디지털 멀티미터 (절연저항 확인)", "DMM (insulation continuity check)"),
            ],
            "torques": [],
            "poka_yoke": t(
                "CFRP 허벅지 블레이드(LW-303)와 Al 7075 암/클램프 사이에 0.5 mm G10/GFRP 녹색 슬리브가 완전히 개재되도록 삽입.",
                "Seat 0.5 mm natural-green G10/GFRP sleeve fully over CFRP mating zone before any Al clamp contact.",
            ),
            "safety_warnings": [
                t("카본(CFRP)↔알루미늄 직접 접촉 금지(땀/습기 환경 갈바닉 부식 방지).", "Never allow bare CFRP-to-Aluminum contact (prevents sweat-accelerated galvanic pitting)."),
            ],
            "qc_check": t("DMM으로 절연 구간 전도 없음(> 1 MΩ) 및 슬리브 균열·들뜸 없음 확인.", "Verify > 1 MΩ isolation and zero sleeve delamination."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": True,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-07",
            "module": "THIGH-CUFF",
            "title": t("CFRP 허벅지 블레이드·길이조절 슬라이더·요크·패들/스트랩 조립", "CFRP Thigh Blade, Length Slider, Yoke & Cuff Strap Assembly"),
            "depends_on": ["GL-05", "GL-06"],
            "duration_min": 20,
            "parts": pick(["LW-301", "LW-301A", "LW-301B", "LW-301C", "LW-303", "LW-304", "LW-305", "LW-306", "LW-307", "LW-308", "LW-309", "LW-310", "LW-311", "LW-312", "LW-313"])
            + ([{"part_no": "FST-M3B", "qty": 12}] if "FST-M3B" in qty_map else [])
            + ([{"part_no": "FST-D3", "qty": 4}] if "FST-D3" in qty_map else [])
            + ([{"part_no": "FST-M4A", "qty": 2}] if "FST-M4A" in qty_map else [])
            + ([{"part_no": "FST-M4B", "qty": 8}] if "FST-M4B" in qty_map else [])
            + ([{"part_no": "FST-N4", "qty": 6}] if "FST-N4" in qty_map else [])
            + ([{"part_no": "FST-W4", "qty": 4}] if "FST-W4" in qty_map else [])
            + ([{"part_no": "FST-W4S", "qty": 2}] if "FST-W4S" in qty_map else []),
            "tools": [
                t("토크 드라이버 M3 (1.5 N·m) / M4 (1.8·3.0 N·m)", "Torque Driver M3 (1.5 N·m) / M4 (1.8·3.0 N·m)"),
                t("Loctite 243 (금속만) + 토크 마킹 펜", "Loctite 243 (metal only) + Torque Seal Paint"),
            ],
            "torques": [
                {"joint": "Hip Output Arm (M3×10 Geomet, PCD 35)", "thread": "M3", "qty": 12, "torque_nm": 1.5, "retention": "Loctite 243 + 2× Ø3 Dowel"},
                {"joint": "Split Collar / Yoke (M4×16/12 Geomet)", "thread": "M4", "qty": 6, "torque_nm": 3.0, "retention": "DIN 985 Nylock (collar) / Loctite 243 (yoke)"},
                {"joint": "PA12-CF Thigh Paddle (M4×12, Dry)", "thread": "M4", "qty": 4, "torque_nm": 1.8, "retention": "DIN 9021 Wide Fender + DIN 985 Nylock (NO Loctite/Nord-Lock)"},
            ],
            "poka_yoke": t(
                "키형 길이조절 슬라이더(LW-306) 6단 Ø5.1 디텐트 홀이 스프링 플런저(LW-305)와 정직선 정렬되는지 딸깍음으로 검수.",
                "Cycle spring plunger (LW-305) through all 6 × Ø5.1 detent holes on slider (LW-306) for crisp lock clicks.",
            ),
            "safety_warnings": [
                t("GL-06의 G10/GFRP 갈바닉 절연 슬리브 장착 확인 후 스플릿 클램프(LW-304) 체결.", "Confirm G10/GFRP isolation sleeve (GL-06) is seated before torquing split clamp (LW-304)."),
            ],
            "qc_check": t("6개 볼트 PCD 35 대각선 체결 + 페인트 마킹 완료, 허벅지 쿠션(LW-309) 피부 접촉면 이물 없음.", "6-bolt PCD 35 star-torqued & marked; skin-contact cushion (LW-309) clean."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": True,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-08",
            "module": "HARNESS",
            "title": t("고굴곡 실리콘 상/엔코더 하네스 배선 및 IP54 O-링 클램셸 밀봉", "High-Flex Harness Routing & IP54 O-Ring Clamshell Seal"),
            "depends_on": ["GL-03", "GL-07"],
            "duration_min": 16,
            "parts": pick(["HAR-01", "LW-104B"])
            + ([{"part_no": "FST-M3A", "qty": 4}] if "FST-M3A" in qty_map else [])
            + ([{"part_no": "FST-W3", "qty": 4}] if "FST-W3" in qty_map else []),
            "tools": [
                t("Dow Corning 111 실리콘 구리스 (극박막)", "Dow Corning 111 Silicone O-Ring Lube"),
                t("ESD 손목 스트랩 (하네스 커넥터 삽입)", "ESD Wrist Strap"),
                t("토크 드라이버 M3 (0.85 N·m)", "Torque Driver M3 (0.85 N·m)"),
                t("디지털 멀티미터 (DMM)", "DMM"),
            ],
            "torques": [
                {"joint": "IP54 Rear Clamshell Perimeter (M3×12 → Al 7075)", "thread": "M3", "qty": 4, "torque_nm": 0.85, "retention": "A4-80 + DIN 125 M3 + EPDM O-ring"},
            ],
            "poka_yoke": t(
                "EPDM O-링(LW-104B)에 Dow Corning 111을 광택 수준으로 얇게 도포하고 꼬임 없이 홈에 안착(20% 압축).",
                "Coat EPDM O-ring (LW-104B) with whisper-thin Dow Corning 111; seat twist-free in groove (20% squeeze).",
            ),
            "safety_warnings": [
                t("ANSI/ESD S20.20 필수: 상선(U/V/W) 및 엔코더 SPI 하네스(HAR-01) 커넥터 삽입 시 클릭음 확인.", "ESD wrist strap on; verify audible lock click on all HAR-01 phase/SPI headers."),
                t("힌지/벨트 회전 반경에 배선 끼임·장력이 없는지 전체 ROM 확인.", "Check zero wire pinch or tension across full hip ROM."),
            ],
            "qc_check": t("DMM으로 섀시↔상선 절연(> 1 MΩ) 및 VBAT↔GND 무단락 확인.", "DMM confirms chassis isolation (> 1 MΩ) and zero VBAT-GND short."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "GL-09",
            "module": "SPINE-BELT",
            "title": t("배터리 팩 최종 도킹(Battery-Last)·펌웨어 플래싱 및 EOL 출하 QC", "Final Battery-Last Docking, Firmware Flash & EOL QC"),
            "depends_on": ["GL-08"],
            "duration_min": 18,
            "parts": pick(["LW-108"]),
            "tools": [
                t("SWD / 포고핀 플래셔 (STM32G474 + MDBT50Q-1MV2 nRF52840)", "SWD / Pogo-Pin Flasher (STM32G474 + nRF52840)"),
                t("BLE 모바일 앱 (nRF52840)", "BLE Test Mobile App"),
                t("정밀 전자저울 (0.1 g, ≤ 2.5 kg 검증)", "Digital Scale (verify ≤ 2.5 kg)"),
                t("적외선 열화상/온도계", "IR Thermometer (< 45 °C check)"),
            ],
            "torques": [],
            "poka_yoke": t(
                "21.6 V 5.0 Ah 배터리(LW-108, 내장 GaitLite-BMS-6S-4L 80×42 mm)를 XT30 관통 하네스(LW-108B)로 연결 후 주황색 래치(LW-109) 이중 잠금 확인.",
                "Connect 21.6 V 5.0 Ah pack (LW-108 incl. GaitLite-BMS-6S-4L) via XT30 pass-through (LW-108B) until orange latch (LW-109) locks.",
            ),
            "safety_warnings": [
                t("BATTERY-LAST 원칙: GL-08 무단락 DMM 판정 서명 전 절대 배터리 장착 금지.", "BATTERY-LAST RULE: Never dock pack before GL-08 DMM no-short sign-off."),
                t("30분 열부하 시 피부 접촉면 온도 < 45 °C 초과 시 즉시 차단.", "Abort immediately if patient-facing shell exceeds 45 °C during 30-min soak."),
            ],
            "qc_check": t("펌웨어 부팅, 9축 IMU 자체진단 PASS, BLE RSSI > -65 dBm, AS5047P 영점 < 0.10°, 총질량 ≤ 2,500 g.", "Boot OK, 9-axis IMU PASS, BLE RSSI > -65 dBm, encoder zero < 0.10°, total mass ≤ 2,500 g."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": True,
        },
    ]

    return {
        "schema": "gait_robot_assembly_plan_v1",
        "profile": "gaitlite_w1",
        "robot_name": t("GaitLite-W1 Rev 2.0 경량 일상 보행보조 로봇", "GaitLite-W1 Rev 2.0 Lightweight Daily Hip-Assist Robot"),
        "doc_id": "WI-GLW1-ASM-001",
        "revision": "Rev 2.0",
        "lang": lang,
        "generated_date": _dt.date.today().isoformat(),
        "standard": "ISO 13485:2016 Work Instruction / IEC 80601-2-78 / ANSI/ESD S20.20",
        "target_mass_spec": "2,348 g (1.89 kg dry + 0.46 kg pack, <= 2.5 kg)",
        "steps": steps,
    }


def build_exo12dof_plan(
    bom_parts: List[Dict[str, Any]],
    ebom_meta: Optional[Dict[str, Any]] = None,
    lang: str = "ko",
) -> Dict[str, Any]:
    ko = lang == "ko"
    t = lambda k, e: k if ko else e
    qty_map = {p["part_no"]: int(p["qty"]) for p in bom_parts}
    meta_by_pn = {p["part_no"]: p for p in bom_parts}

    assigned: set = set()

    def take_pns(pred) -> List[Dict[str, Any]]:
        out = []
        for p in bom_parts:
            pn = p["part_no"]
            if pn in assigned:
                continue
            if pred(p):
                out.append({"part_no": pn, "qty": qty_map[pn]})
                assigned.add(pn)
        return out

    # Step 1: ASM-100 Pelvis Chassis & MGN12H Width Adjuster + Pelvis structural fasteners
    s1_parts = take_pns(
        lambda p: p["module_id"] == "ASM-100"
        and p["sub_assembly"] in ("Chassis Frame", "Width Adjuster")
    )
    # Step 2: ASM-100 IP54 Shell & Lumbar Pad
    s2_parts = take_pns(
        lambda p: p["module_id"] == "ASM-100" and p["sub_assembly"] == "IP54 Shell"
    )
    # Step 3: ASM-100 Power & Electronics (EXCLUDE PEL-115 battery for battery-last!)
    s3_parts = take_pns(
        lambda p: p["module_id"] == "ASM-100"
        and p["sub_assembly"] in ("Power & Electronics", "Cable Mgmt")
        and p["part_no"] != "PEL-115"
    )
    # Step 4: ASM-100 Fasteners
    s4_parts = take_pns(lambda p: p["module_id"] == "ASM-100" and p["part_no"] != "PEL-115")

    # Step 5: ASM-200A Housing, Safety Hard-Stops, Crossed-Roller Bearing & Seals
    s5_parts = take_pns(
        lambda p: p["module_id"] == "ASM-200A"
        and p["sub_assembly"] in ("Housing", "Safety", "Crossed Roller Bearing", "Shims & Seals")
    )
    # Step 6: ASM-200A Wolfrom 23.0:1 + EM Motor & Halbach Rotor + Holding Brake
    s6_parts = take_pns(
        lambda p: p["module_id"] == "ASM-200A"
        and p["sub_assembly"] in ("Compound Planetary 23.0:1", "Planetary 10:1", "EM Motor & Rotor", "Holding Brake")
    )
    # Step 7: ASM-200A JointRing-6L FOC Driver PCBA, Encoders, Shroud & Fasteners
    s7_parts = take_pns(lambda p: p["module_id"] == "ASM-200A")

    # Step 8: ASM-200B/ASM-200C Compact QDD (Hip Yaw, Ankle DF & Subtalar Inv/Ev) Mechanical + Motor + 12-DOF Gimbals
    s8_parts = take_pns(
        lambda p: p["module_id"] in ("ASM-200B", "ASM-200C")
        and p["sub_assembly"] in ("Housing", "Bearing", "Gear Train", "EM Motor", "Safety", "Shims & Seals", "12-DOF Gimbal")
    )
    # Step 9: ASM-200B/ASM-200C JointRing-6L Compact FOC Driver PCBA, Shroud & Fasteners
    s9_parts = take_pns(lambda p: p["module_id"] in ("ASM-200B", "ASM-200C"))

    # Step 10: ASM-300 / ASM-400 / ASM-500 Galvanic Isolation Barriers (G10/GFRP)
    s10_parts = take_pns(
        lambda p: p["part_no"] in ("THG-303", "SHK-403", "FT-503")
    )
    # Step 11: ASM-300 Thigh Telescope Struts, Clevises, Clamps, Cam-Ratchet Cuff & Fasteners
    s11_parts = take_pns(lambda p: p["module_id"] == "ASM-300")
    # Step 12: ASM-400 Shank Telescope Struts, Clevises, Clamps, Tibia Cuff & Fasteners
    s12_parts = take_pns(lambda p: p["module_id"] == "ASM-400")
    # Step 13: ASM-500 AFO Foot Stirrup, CFRP Leaf Sole, GRF Load Cells & FootGRF-4L PCBA
    s13_parts = take_pns(lambda p: p["module_id"] == "ASM-500")

    # Step 14: ASM-600 Smart Crutch + CrutchUI-2L PCBA & Internal EtherCAT/48V Trunk Harness
    s14_parts = take_pns(lambda p: p["module_id"] == "ASM-600")

    # Step 15: Final Battery-Last Docking (PEL-115) & EOL Commissioning
    s15_parts = take_pns(lambda p: p["part_no"] == "PEL-115")

    # Safety net: if any unexpected extra part remains in custom eBOM, put into s4 (pelvis) or s14 (integration)
    leftover = take_pns(lambda p: True)
    if leftover:
        s14_parts.extend(leftover)

    steps: List[Dict[str, Any]] = [
        {
            "step_id": "EX-01",
            "module": "ASM-100",
            "title": t("골반 척추 메인 프레임 및 HGR15R 폭조절 리니어 레일 조립", "Pelvic Spine Main Frame & HGR15R Width Adjuster Rails"),
            "depends_on": [],
            "duration_min": 35,
            "parts": s1_parts,
            "tools": [
                t("토크 렌치 M4 (4.90 N·m) / M6 (16.60 N·m)", "Torque Wrench M4 (4.90 N·m) / M6 (16.60 N·m)"),
                t("Nord-Lock X4/X6 와셔 & Loctite 243", "Nord-Lock X4/X6 & Loctite 243"),
                t("다이얼 게이지 (평행도 0.03 mm)", "Dial Indicator (0.03 mm parallelism)"),
            ],
            "torques": [
                {"joint": "J-PEL-RAIL (HGR15R Rails, M4×12 Geomet)", "thread": "M4", "qty": 16, "torque_nm": 4.90, "retention": "Dry Nord-Lock X4"},
                {"joint": "J-PEL-HIP (Width Arm Flange PCD 68, M6×25 Geomet)", "thread": "M6", "qty": 12, "torque_nm": 16.60, "retention": "Dry Nord-Lock X6 (no wet Loctite over-torque)"},
            ],
            "poka_yoke": t("좌/우 HGR15R 레일(PEL-104)의 기준면 마킹을 척추 프레임(PEL-101) 홈에 밀착 후 4개 HGW15CC 블록 슬라이드 유격 확인.", "Seat HGR15R rail datum edges into truss pockets; verify bind-free travel of 4 HGW15CC carriage blocks."),
            "safety_warnings": [t("M6 12.9 볼트 체결 시 30%→70%→100% 대각선 체결 및 토크 페인트 마킹 필수.", "Star-torque M6 12.9 bolts (30→70→100%) and apply witness paint.")],
            "qc_check": t("폭조절 스프링 플런저(PEL-107) 전 구간 걸림·해제 및 155–190 cm 호환 스트로크 확인.", "Detent plunger (PEL-107) clicks cleanly across full patient-fit range."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-02",
            "module": "ASM-100",
            "title": t("골반 IP54 쉘 황동 인서트·EPDM O-링·BLE 6.0 RF 창 장착", "Pelvis IP54 Shell Heat-Set Inserts, O-Ring & RF Window"),
            "depends_on": ["EX-01"],
            "duration_min": 20,
            "parts": s2_parts,
            "tools": [
                t("황동 인서트 프레스 (230 °C)", "Heat-Set Insert Press (230 °C)"),
                t("Dow Corning 111 실리콘 구리스", "Dow Corning 111 O-Ring Grease"),
            ],
            "torques": [],
            "poka_yoke": t("BLE 6.0 RF 투명창 베젤(PEL-110)이 상단 U.FL 안테나 위치와 일치하도록 장착.", "Verify BLE 6.0 RF window bezel (PEL-110) aligns directly over top U.FL antenna bay."),
            "safety_warnings": [t("EPDM O-링(PEL-112) 과도 윤활·꼬임 금지.", "Apply whisper-thin silicone film; zero twist in groove.")],
            "qc_check": t("ISO 10993 요추 패드(PEL-113) 부착력 및 라이트파이프(PEL-111) 균일 안착 확인.", "Lumbar pad (PEL-113) seated cleanly; light-pipe flush."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-03",
            "module": "ASM-100",
            "title": t("PelvicHub-8L 메인보드 PCBA·E-Stop·M12/XT60E 커넥터 장착 (ESD 필수)", "PelvicHub-8L Mainboard PCBA, E-Stop & Bulkhead Connectors (ESD)"),
            "depends_on": ["EX-02"],
            "duration_min": 28,
            "parts": s3_parts,
            "tools": [
                t("ESD 접지 매트 & 손목 스트랩 (0.75–35 MΩ)", "ESD Mat & Wrist Strap"),
                t("이오나이저 & DMM", "Ionized Blower & DMM"),
                t("토크 드라이버 M3 (0.7 N·m)", "Torque Driver M3 (0.7 N·m)"),
            ],
            "torques": [
                {"joint": "PelvicHub-8L & Connectors", "thread": "M3", "qty": 12, "torque_nm": 0.7, "retention": "Brass insert + EPDM preload"},
            ],
            "poka_yoke": t("2.0 mm 써멀 갭패드(PEL-119) 이형지 양면 제거 후 알루미늄 방열면에 기포 없이 밀착.", "Remove both release liners from 2.0 mm thermal pads (PEL-119) with zero air pockets."),
            "safety_warnings": [
                t("ANSI/ESD S20.20 필수: PelvicHub-8L(8층, STM32H7+LAN9252) 취급 시 스트랩 착용 및 모서리 파지.", "ANSI/ESD S20.20 mandatory while handling 8-layer PelvicHub-8L PCBA."),
                t("배터리 카세트(PEL-115)는 EX-15 이전 절대 삽입 금지!", "Do NOT insert battery cassette (PEL-115) until final step EX-15!"),
            ],
            "qc_check": t("IP67 듀얼-NC E-Stop(PEL-116) 눌림/회전 복귀 접촉저항 확인(< 0.1 Ω).", "Dual-NC E-Stop (PEL-116) continuity switches cleanly (< 0.1 Ω)."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-04",
            "module": "ASM-100",
            "title": t("골반 모듈 ISO 체결구 및 쉘 마감 토크 검수", "Pelvis Module ISO Fastener & Shell Closure Torque"),
            "depends_on": ["EX-03"],
            "duration_min": 20,
            "parts": s4_parts,
            "tools": [
                t("토크 드라이버 M3 (0.7 / 1.5 N·m)", "Torque Driver M3 (0.7 / 1.5 N·m)"),
                t("토크 페인트 마킹 펜", "Torque Seal Paint"),
            ],
            "torques": [
                {"joint": "J-PEL-SHL (IP54 Shell, M3×12)", "thread": "M3", "qty": 8, "torque_nm": 0.7, "retention": "Brass insert (front flange) + DIN 125 M3"},
            ],
            "poka_yoke": t("17종 골반 체결구 키트 전량 수량 대조 및 여분 0개 원칙 확인.", "Reconcile all 17 pelvis fastener line items against kitting tray (zero leftovers)."),
            "safety_warnings": [t("브라스 인서트 파손 방지를 위해 0.7 N·m 초과 체결 금지.", "Do not exceed 0.7 N·m in brass heat-set inserts.")],
            "qc_check": t("골반 어셈블리 IP54 심(seam) 균일 밀착 및 증표 마킹 완료.", "Uniform IP54 perimeter gap & witness marks intact."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-05",
            "module": "ASM-200A",
            "title": t("고관절/슬관절 QDD (6축) 하우징·ROM 하드스톱·교차롤러 베어링 조립", "Hip/Knee QDD (×6) Housing, ROM Hard-Stops & Crossed-Roller Bearing"),
            "depends_on": [],
            "duration_min": 45,
            "parts": s5_parts,
            "tools": [
                t("베어링 프레스 & DTI 다이얼 게이지", "Bearing Press & DTI Gauge"),
                t("토크 렌치 M4 (4.9 N·m)", "Torque Wrench M4 (4.9 N·m)"),
                t("99% IPA & MoS2 / 합성 구리스", "99% IPA & Synthetic Grease"),
            ],
            "torques": [
                {"joint": "J-QDD-CRB (CRB Retainer ×6, M4×12 Geomet)", "thread": "M4", "qty": 48, "torque_nm": 4.9, "retention": "Dry Nord-Lock X4 (star pattern)"},
            ],
            "poka_yoke": t("IEC 80601 ROM 기계식 하드스톱 핀(QDD-204, Ø6×14) 12개 모두 전량 장착 확인.", "Verify all 12 IEC 80601 ROM hard-stop pins (QDD-204, Ø6×14) are seated."),
            "safety_warnings": [t("립씰(QDD-209, Ø78×Ø90×5) 장착 시 샤프트 엣지에 립이 뒤집히지 않도록 가이드 콘 사용.", "Use guide cone so NBR lip seal (QDD-209) never rolls during installation.")],
            "qc_check": t("CRB 런아웃 < 0.005 mm 및 하드스톱 대칭 각도 실측 확인.", "CRB runout < 0.005 mm; symmetric mechanical hard-stop engagement."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-06",
            "module": "ASM-200A",
            "title": t("QDD Wolfrom 23.0:1 복합 유성감속기·18슬롯 스테이터·Halbach 로터·48V/PWM 브레이크", "QDD Wolfrom 23.0:1 Planetary, 18-Slot Stator, Halbach Rotor & 48V/PWM Brake"),
            "depends_on": ["EX-05"],
            "duration_min": 60,
            "parts": s6_parts,
            "tools": [
                t("비자성 Halbach 자석 조립 지그", "Non-Magnetic Halbach Magnet Jig"),
                t("내절단 장갑 & 보안경", "Cut-Resistant Gloves & Eye Protection"),
                t("LCR 미터 & 48 V / 24V-eq PWM 브레이크 시험기", "LCR Meter & 48 V / 24V-eq PWM Brake Tester"),
            ],
            "torques": [],
            "poka_yoke": t("Halbach 자석(QDD-219, 120개) 극성 화살표 검수 및 48V 풀인 / 50% PWM 24V-eq 홀딩 브레이크(QDD-223) 코일 에어갭 검수.", "Check Halbach magnet orientation arrows & 48V/24V-eq PWM brake stator airgap."),
            "safety_warnings": [t("N52SH 고자력 협착 위험! 강자성 공구 30 cm 이격 및 보호장구 착용 필수.", "High-strength N52SH pinch hazard! Keep ferrous tools > 30 cm away.")],
            "qc_check": t("3상 저항 균형(±5%), 무전원 시 전자 브레이크 즉시 잠김 및 48V 80ms 풀인 후 PWM 홀딩 해제.", "3-phase R balanced ±5%; failsafe brake locks unpowered & releases cleanly on 48V/PWM."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-07",
            "module": "ASM-200A",
            "title": t("JointRing-6L 링형 FOC 드라이버 PCBA·듀얼 엔코더·슈라우드 (ESD 필수)", "JointRing-6L Annular FOC PCBA, Dual Encoders & Shroud (ESD)"),
            "depends_on": ["EX-06"],
            "duration_min": 40,
            "parts": s7_parts,
            "tools": [
                t("ESD 접지 매트 & 손목 스트랩", "ESD Mat & Wrist Strap"),
                t("토크 드라이버 M3 (0.7 N·m) / M6 (16.60 N·m)", "Torque Driver M3 (0.7 N·m) / M6 (16.60 N·m)"),
                t("DMM (MOSFET/전원 단락 체크)", "DMM"),
            ],
            "torques": [
                {"joint": "J-QDD-COV (Outer Shroud ×6, M3×14 → Al 7075)", "thread": "M3", "qty": 36, "torque_nm": 0.85, "retention": "DIN 125 M3 + EPDM preload (direct Al tap)"},
                {"joint": "J-QDD-OUT (Output Flange ×6, M6×25 Geomet)", "thread": "M6", "qty": 36, "torque_nm": 16.60, "retention": "Dry Nord-Lock X6 + 2× Ø4 Dowel"},
            ],
            "poka_yoke": t("관통 중공 실리콘 그로밋(QDD-236, Ø26)을 먼저 끼우고 Ø94 JointRing-6L PCB를 M3 스탠드오프(PCD 84)에 정렬.", "Seat Ø26 grommet (QDD-236) first; mount Ø94 JointRing-6L on 4× M3 standoffs (PCD 84)."),
            "safety_warnings": [t("ANSI/ESD S20.20 필수: 6층 JointRing-6L FOC 보드(QDD-226) 장착 시 ESD 제어 필수.", "ANSI/ESD S20.20 mandatory for 6-layer JointRing-6L FOC PCBA.")],
            "qc_check": t("듀얼 오프축 엔코더(QDD-227) 동심도 확인 및 DMM 48V↔GND 단락 없음.", "Dual off-axis encoder gap checked; DMM zero 48V-to-GND short."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-08",
            "module": "ASM-200B / ASM-200C",
            "title": t("발목/보조 QDC (6축) 하우징·베어링·감속기·모터 기계 조립", "Ankle/Compact QDC (×6) Housing, Bearing, Gear & Motor"),
            "depends_on": [],
            "duration_min": 35,
            "parts": s8_parts,
            "tools": [
                t("베어링 프레스 & 내절단 장갑", "Bearing Press & Gloves"),
                t("MoS2 구리스 & LCR 미터", "MoS2 Grease & LCR Meter"),
            ],
            "torques": [],
            "poka_yoke": t("소형 ROM 하드스톱 핀(QDC-258, Ø5×10) 12개 누락 여부 육안 검수.", "Confirm all 12 compact ROM hard-stop pins (QDC-258, Ø5×10) installed."),
            "safety_warnings": [t("프레임리스 스테이터/로터(QDC-255) 합체 시 손가락 끼임 주의.", "Pinch hazard when mating frameless stator/rotor pair (QDC-255).")],
            "qc_check": t("무부하 3회전 원활 작동 및 중공 그로밋(QDC-262) 밀착 확인.", "Smooth 3-rev rotation; Ø22 silicone grommet (QDC-262) seated."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-09",
            "module": "ASM-200B / ASM-200C",
            "title": t("JointRing-6L 소형 FOC PCBA·슈라우드·체결구 조립 (ESD 필수)", "Compact JointRing-6L FOC PCBA, Shroud & Fasteners (ESD)"),
            "depends_on": ["EX-08"],
            "duration_min": 28,
            "parts": s9_parts,
            "tools": [
                t("ESD 접지 손목 스트랩 & 매트", "ESD Wrist Strap & Mat"),
                t("토크 드라이버 M3 (0.7 N·m) / M4 (4.9 N·m)", "Torque Driver M3 (0.7 N·m) / M4 (4.9 N·m)"),
            ],
            "torques": [
                {"joint": "Compact QDC Shroud (M3×10, Hex 2.5)", "thread": "M3", "qty": 36, "torque_nm": 0.7, "retention": "EPDM O-ring preload"},
                {"joint": "Compact QDC Flange (M4×16 Geomet)", "thread": "M4", "qty": 12, "torque_nm": 4.9, "retention": "Dry Nord-Lock X4 + 2× Ø3 Dowel"},
            ],
            "poka_yoke": t("Ø22 관통 배선 경로가 엔코더/MOSFET 엣지에 간섭되지 않도록 실리콘 그로밋으로 중심 유지.", "Route Ø22 through-bore harness clear of MOSFET heatsinks."),
            "safety_warnings": [t("ANSI/ESD S20.20 필수: JointRing-6L 소형 FOC 보드(QDC-256) ESD 보호.", "ANSI/ESD S20.20 mandatory for compact JointRing-6L PCBA.")],
            "qc_check": t("DMM 전원선 단락 없음 및 6축 외관 마킹 완료.", "Zero short on DMM; all 6 compact pods witness-marked."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-10",
            "module": "ASM-300/400/500",
            "title": t("G10/GFRP 갈바닉 절연 슬리브/심 전량 선행 장착 (CFRP 체결 전 필수)", "G10/GFRP Galvanic Isolation Barriers Install (Pre-CFRP)"),
            "depends_on": [],
            "duration_min": 12,
            "parts": s10_parts,
            "tools": [
                t("99% IPA 무진 와이퍼", "99% IPA Wipes"),
                t("DMM (절연저항 > 1 MΩ)", "DMM (> 1 MΩ check)"),
            ],
            "torques": [],
            "poka_yoke": t("허벅지(THG-303)·종아리(SHK-403) 0.5 mm 슬리브 8개와 발목 AFO 심(FT-503) 4개 전량 분리 배치 확인.", "Stage 4 thigh + 4 shank sleeves (0.5 mm) and 4 AFO shim plates prior to CFRP mating."),
            "safety_warnings": [t("카본(CFRP)↔알루미늄/티타늄 직결 금지(갈바닉 부식 차단 필수).", "Strict barrier rule: zero bare CFRP-to-Al/Ti contact permitted.")],
            "qc_check": t("DMM 전도 없음(> 1 MΩ) 및 슬리브/심 손상 없음 확인.", "Verified > 1 MΩ electrical isolation across every barrier."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": True,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-11",
            "module": "ASM-300",
            "title": t("허벅지 텔레스코프 CFRP 스트럿·스플릿 클램프·캠-래칫 커프 조립", "Thigh Telescope CFRP Struts, Split Clamps & Cam-Ratchet Cuffs"),
            "depends_on": ["EX-07", "EX-10"],
            "duration_min": 25,
            "parts": s11_parts,
            "tools": [
                t("토크 렌치 M5 (9.5 N·m)", "Torque Wrench M5 (9.5 N·m)"),
                t("DIN 985 Nylock & 토크 마킹 펜", "DIN 985 Nylock & Paint Marker"),
            ],
            "torques": [
                {"joint": "J-THG-COL (Split Clamp Pinch)", "thread": "M5", "qty": 4, "torque_nm": 9.5, "retention": "Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m)"},
            ],
            "poka_yoke": t("EX-10 G10/GFRP 절연 슬리브 위에 에어로 오벌 CFRP 튜브(THG-304) 삽입 후 Ø6 퀵릴리즈 핀 작동 검증.", "Confirm G10 sleeve inside split collar before torquing; cycle Ø6 quick-release detent."),
            "safety_warnings": [t("절연 슬리브 누락 시 즉시 분해 후 EX-10 재실시.", "STOP & rework EX-10 immediately if any G10 sleeve is missing.")],
            "qc_check": t("캠-래칫 스트랩(THG-312) 장력 체결/해제 원활, 케이블 레이스웨이 커버(THG-306) 단차 없음.", "Cam-ratchet strap cycles smoothly; side raceway cover (THG-306) flush."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": True,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-12",
            "module": "ASM-400",
            "title": t("종아리(하퇴) 텔레스코프 CFRP 스트럿·정강이 커프·케이블 클립 조립", "Shank Telescope CFRP Struts, Tibia Cuffs & Cable Clips"),
            "depends_on": ["EX-09", "EX-10", "EX-11"],
            "duration_min": 22,
            "parts": s12_parts,
            "tools": [
                t("토크 렌치 M5 (9.5 N·m)", "Torque Wrench M5 (9.5 N·m)"),
                t("DIN 985 Nylock & 토크 마킹 펜", "DIN 985 Nylock & Paint Marker"),
            ],
            "torques": [
                {"joint": "J-SHK-COL (Split Clamp Pinch)", "thread": "M5", "qty": 4, "torque_nm": 9.5, "retention": "Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m)"},
            ],
            "poka_yoke": t("EX-10 절연 슬리브(SHK-403) 개재 후 스플릿 클램프 체결; 내부 PA66 케이블 클립(SHK-410) 8개 스냅 안착.", "Verify SHK-403 sleeve seated; snap in all 8 PA66 internal cable clips."),
            "safety_warnings": [t("CFRP 튜브 압궤 방지를 위해 과토크 엄금.", "Do not over-torque split collar to avoid CFRP crushing.")],
            "qc_check": t("상/하 클레비스 동축 정렬 및 피부 접촉 패드(SHK-409) 청결 확인.", "Upper/lower clevis concentric; skin pad (SHK-409) clean."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": True,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-13",
            "module": "ASM-500",
            "title": t("CFRP 리프스프링 발판·4채널 GRF 로드셀·FootGRF-4L PCBA 조립 (ESD)", "CFRP AFO Footplate, 4-Ch GRF Load Cells & FootGRF-4L PCBA (ESD)"),
            "depends_on": ["EX-10", "EX-12"],
            "duration_min": 24,
            "parts": s13_parts,
            "tools": [
                t("ESD 접지 손목 스트랩 (FootGRF-4L)", "ESD Wrist Strap"),
                t("토크 렌치 M4 (4.9 N·m) + Nord-Lock X4", "Torque Wrench M4 (4.9 N·m) + Nord-Lock X4"),
            ],
            "torques": [
                {"joint": "J-FT-ANK (Ti-6Al-4V Stirrup ↔ Ankle QDC)", "thread": "M4", "qty": 12, "torque_nm": 4.9, "retention": "Nord-Lock X4 + 2× Ø3 Dowel"},
            ],
            "poka_yoke": t("EX-10 G10 심(FT-503)을 Ti-6Al-4V 요크(FT-502)와 CFRP 밑창(FT-501) 사이에 배치 후 체결.", "Sandwich G10 shim (FT-503) between Ti stirrup (FT-502) and CFRP sole (FT-501)."),
            "safety_warnings": [t("ANSI/ESD S20.20 필수: 밀봉 FootGRF-4L PCBA(FT-505) 및 리지드플렉스 스트립(FT-506) 취급 시 스트랩 착용.", "ANSI/ESD S20.20 mandatory for FootGRF-4L PCBA & rigid-flex sensor strip.")],
            "qc_check": t("4개 로드셀(FT-504) 5 kg 분동 시험 선형성 확인 및 미끄럼 방지 러버 솔(FT-507) 들뜸 없음.", "Check 4 load cells (FT-504) response; outsole tread (FT-507) fully bonded."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": True,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-14",
            "module": "ASM-600",
            "title": t("스마트 목발 CrutchUI-2L PCBA·48V/EtherCAT 통합 하네스 배선 (ESD)", "Smart Crutch CrutchUI-2L PCBA & 48V/EtherCAT Trunk Harness (ESD)"),
            "depends_on": ["EX-04", "EX-13"],
            "duration_min": 30,
            "parts": s14_parts,
            "tools": [
                t("ESD 접지 손목 스트랩", "ESD Wrist Strap"),
                t("페룰 압착기 & 히트건 (IP67 글랜드)", "Ferrule Crimper & Heat Gun"),
                t("DMM (연속성/절연저항 시험기)", "DMM (continuity / insulation)"),
            ],
            "torques": [],
            "poka_yoke": t("모든 IP67 PG7/M12 글랜드(HRN-605) 및 실드 페룰(HRN-606)에 열수축 부트 장착, 좌/우 트렁크 라벨 색상 일치 확인.", "Match L/R EtherCAT trunk color tags; seal all IP67 PG7/M12 glands."),
            "safety_warnings": [
                t("ANSI/ESD S20.20 필수: CrutchUI-2L PCBA(CRU-602) 장착 및 하네스 연결 시 ESD 보호.", "ANSI/ESD S20.20 mandatory for CrutchUI-2L PCBA handling."),
                t("배터리(PEL-115) 장착 전 전체 48V/GND/섀시 절연저항 > 1 MΩ 필수 확인.", "Confirm 48V/GND/chassis insulation > 1 MΩ before EX-15 battery insertion."),
            ],
            "qc_check": t("전 관절 12축 풀 ROM 굴곡 시 배선 당김/마찰 없음, 스마트 목발 팁(CRU-603) 유격 없음.", "Zero harness tension across full 12-DOF ROM; crutch tips tight."),
            "esd_required": True,
            "is_pcba_step": True,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": False,
        },
        {
            "step_id": "EX-15",
            "module": "ASM-100",
            "title": t("48 V LiFePO4 배터리 최종 도킹(Battery-Last) 및 12축 EOL 출하 QC", "Final 48 V Battery-Last Insertion & 12-DOF EOL QC"),
            "depends_on": ["EX-14"],
            "duration_min": 30,
            "parts": s15_parts,
            "tools": [
                t("EtherCAT 마스터 PC & SWD 플래셔", "EtherCAT Master PC & SWD Flasher"),
                t("E-Stop 스톱워치 (< 50 ms 브레이크 잠금)", "E-Stop Response Timer (< 50 ms)"),
                t("열화상 카메라 (< 45 °C 확인)", "Thermal Camera (< 45 °C check)"),
            ],
            "torques": [],
            "poka_yoke": t("48 V 15S4P LiFePO4 카세트(PEL-115)를 가이드 레일 끝까지 밀어 잠금 클릭 확인.", "Slide 48 V 15S4P LiFePO4 cassette (PEL-115) home until double-latch click."),
            "safety_warnings": [t("BATTERY-LAST 원칙: EX-14 절연/무단락 DMM 성적서 서명 전 절대 배터리 장착 금지.", "BATTERY-LAST RULE: Never install PEL-115 prior to EX-14 insulation sign-off.")],
            "qc_check": t("EtherCAT 1 kHz 12축 동기, E-Stop 차단 < 50 ms, 30분 연속 부하 피부 접촉면 < 45 °C, 총질량 ≤ 27 kg.", "EtherCAT 1 kHz sync, E-Stop < 50 ms, soak < 45 °C, total mass ≤ 27 kg."),
            "esd_required": False,
            "is_pcba_step": False,
            "is_galvanic_step": False,
            "requires_galvanic_check": False,
            "is_battery_step": True,
        },
    ]

    return {
        "schema": "gait_robot_assembly_plan_v1",
        "profile": "exo_12dof_sci",
        "robot_name": t("12-DOF Clinical SCI Exoskeleton (100 kg급 임상 외골격)", "12-DOF Clinical SCI Exoskeleton (100 kg Class)"),
        "doc_id": "WI-EXO12-ASM-001",
        "revision": "Rev 2.0",
        "lang": lang,
        "generated_date": _dt.date.today().isoformat(),
        "standard": "ISO 13485:2016 Work Instruction / IEC 80601-2-78 / ANSI/ESD S20.20",
        "target_mass_spec": f"{(ebom_meta or {}).get('summary', {}).get('total_assembly_mass_kg', 26.41)} kg (7 modules)",
        "ebom_summary": (ebom_meta or {}).get("summary", {}),
        "mating_interfaces": (ebom_meta or {}).get("mating_interfaces", []),
        "steps": steps,
    }


# ---------------------------------------------------------------------------
# Exporters (.md, .json, .csv)
# ---------------------------------------------------------------------------

def render_mermaid_dag(steps: List[Dict[str, Any]]) -> str:
    lines = ["```mermaid", "flowchart TD"]
    for s in steps:
        sid = s["step_id"]
        label = s["title"].replace('"', "'")
        if len(label) > 36:
            label = label[:35] + "…"
        tag = ""
        if s.get("is_battery_step"):
            tag = " [BATTERY-LAST]"
        elif s.get("is_galvanic_step"):
            tag = " [G10-ISO]"
        elif s.get("is_pcba_step"):
            tag = " [ESD]"
        lines.append(f'    {sid.replace("-", "_")}["{sid}: {label}{tag}"]')
    for s in steps:
        dst = s["step_id"].replace("-", "_")
        for dep in s.get("depends_on", []):
            src = dep.replace("-", "_")
            lines.append(f"    {src} --> {dst}")
    lines.append("```")
    return "\n".join(lines)


def render_markdown_guide(
    plan: Dict[str, Any],
    bom_parts: List[Dict[str, Any]],
    validation: Dict[str, Any],
) -> str:
    ko = plan.get("lang", "ko") == "ko"
    t = lambda k, e: k if ko else e
    part_lookup = {p["part_no"]: p for p in bom_parts}
    steps = plan["steps"]
    total_min = sum(int(s.get("duration_min", 0)) for s in steps)

    lines: List[str] = []
    lines.append(f"# {plan['robot_name']} — " + t("부품별 조립 가이드 (Work Instructions)", "Part-by-Part Assembly Guide (Work Instructions)"))
    lines.append("")
    lines.append(f"> **문서번호:** `{plan['doc_id']}` | **개정:** `{plan['revision']}` | **발행일:** `{plan['generated_date']}`  ")
    lines.append(f"> **적용 규격:** {plan['standard']}  ")
    lines.append(f"> **목표 총질량:** `{plan['target_mass_spec']}` | **예상 조립 공수:** `{total_min} min` (`{round(total_min/60.0, 2)} h`, {len(steps)} 단계)")
    lines.append("")

    # KPI Summary
    sc = validation["safety_checks"]
    status_badge = "PASS ✅" if validation["all_checks_ok"] else "FAIL ❌"
    lines.append("## " + t("1. 검증 요약 및 KPI", "1. Verification Summary & KPIs"))
    lines.append("")
    lines.append(t("| 항목 | 수치 / 판정 |", "| Metric | Value / Status |"))
    lines.append("| :--- | :--- |")
    lines.append(f"| **Overall Validation** | **{status_badge}** |")
    lines.append(f"| **BOM Unique PNs / Total Instances** | `{validation['bom_unique_pns']}` PNs / `{validation['bom_total_instances']:,}` pcs |")
    lines.append(f"| **BOM Reconciliation Coverage** | **`{validation['bom_coverage_pct']:.1f}%`** (`missing: {len(validation['missing_parts'])}`, `unknown: {len(validation['unknown_parts'])}`, `qty_mismatch: {len(validation['qty_mismatches'])}`) |")
    lines.append(f"| **Sub-Assembly DAG Acyclic** | `{'PASS' if sc['dag_acyclic'] else 'FAIL'}` |")
    lines.append(f"| **Galvanic Barrier Before CFRP** | `{'PASS' if sc['galvanic_before_cfrp_bolt'] else 'FAIL'}` |")
    lines.append(f"| **Battery-Last Ordering** | `{'PASS' if sc['battery_last'] else 'FAIL'}` |")
    lines.append(f"| **ESD Controls on PCBA Steps** | `{'PASS' if sc['esd_on_pcba'] else 'FAIL'}` |")
    lines.append(f"| **Torque Within ISO Limits** | `{'PASS' if sc['torque_within_iso'] else 'FAIL'}` |")
    lines.append("")

    # Tools, Consumables & PPE
    lines.append("## " + t("2. 필수 공구·소모품·PPE 및 작업대 준비", "2. Required Tools, Consumables, PPE & Bench Setup"))
    lines.append("")
    lines.append(t("- **ESD 보호구:** ANSI/ESD S20.20 접지 매트(`1 MΩ`), 일일 점검 손목 스트랩(`0.75–35 MΩ`), 이오나이저 송풍기", "- **ESD Protection:** Grounded mat (`1 MΩ`), tested wrist strap (`0.75–35 MΩ`), ionized blower"))
    lines.append(t("- **기계·토크 공구:** 교정 완료 토크 드라이버/렌치 (`M2.5 / M3 / M4 / M5`), 디지털 캘리퍼스, DTI 다이얼 게이지, 베어링 압입 슬리브", "- **Mechanical Tools:** Calibrated torque drivers (`M2.5 / M3 / M4 / M5`), digital calipers, DTI gauge, bearing press sleeves"))
    lines.append(t("- **소모품:** `Loctite 222`(저강도 보라), `Loctite 243`(중강도 블루), `Loctite 263`(고강도 레드), `Loctite 609`(베어링 리테이닝 그린), `Loctite SF 7649`(부동태 금속 프라이머), `Nord-Lock` 쐐기 와셔, `MoS2` 기어 구리스, `Dow Corning 111` 실리콘 O-링 구리스, `99% IPA`, `Dykem Cross-Check` 토크 증표 페인트", "- **Consumables:** `Loctite 222` (Purple), `Loctite 243` (Blue), `Loctite 263` (Red), `Loctite 609` (Green), `Loctite SF 7649` (Primer), `Nord-Lock` wedge washers, `MoS2` grease, `Dow Corning 111`, `99% IPA`, `Dykem Cross-Check` witness paint"))
    lines.append(t("- **안전 보호구(PPE):** 보안경, 내절단 니트릴 장갑(`N52SH` 자석 협착 방지), 열압입 화상 주의 장갑", "- **PPE:** Safety glasses, cut-resistant nitrile gloves (`N52SH` magnet pinch), heat-safe grip"))
    lines.append("")

    # Mermaid DAG
    lines.append("## " + t("3. 서브어셈블리 의존관계 DAG (공정 흐름도)", "3. Sub-Assembly Dependency DAG"))
    lines.append("")
    lines.append(render_mermaid_dag(steps))
    lines.append("")

    # 100% BOM Kitting Table
    lines.append("## " + t("4. 100% BOM 키팅 검증표", "4. 100% BOM Kitting Verification Table"))
    lines.append("")
    lines.append("| # | Part No | Qty | Module | Description | Material / Std | Process | Check |")
    lines.append("| :-: | :--- | :-: | :--- | :--- | :--- | :--- | :-: |")
    for idx, p in enumerate(bom_parts, 1):
        desc = p["name"].replace("|", "/")
        mat = p["material"].replace("|", "/")
        proc = p["process"].replace("|", "/")
        lines.append(f"| {idx} | `{p['part_no']}` | {p['qty']} | `{p['module_id']}` | {desc} | {mat} | {proc} | ☐ |")
    lines.append("")

    # Step-by-Step Cards
    lines.append("## " + t("5. 단계별 조립 작업지시서 (Step-by-Step Work Instructions)", "5. Step-by-Step Work Instructions"))
    lines.append("")
    torque_rows: List[Tuple[str, str, str, int, float, str]] = []
    for s in steps:
        deps = ", ".join(f"`{d}`" for d in s.get("depends_on", [])) or t("없음 (시작)", "None (Start)")
        flags = []
        if s.get("esd_required"):
            flags.append("`ESD`")
        if s.get("is_galvanic_step"):
            flags.append("`G10-ISOLATION`")
        if s.get("requires_galvanic_check"):
            flags.append("`CFRP-CHECK`")
        if s.get("is_battery_step"):
            flags.append("`BATTERY-LAST`")
        flag_str = " ".join(flags)
        lines.append(f"### {s['step_id']} — {s['title']} {flag_str}")
        lines.append(f"- **모듈:** `{s['module']}` | **선행 단계:** {deps} | **예상 시간:** `{s['duration_min']} min`")
        lines.append(f"- **사용 부품 ({len(s['parts'])} PNs, {sum(i['qty'] for i in s['parts'])} pcs):**")
        for it in s["parts"]:
            meta = part_lookup.get(it["part_no"], {})
            lines.append(f"  - `{it['part_no']}` × **{it['qty']}** — {meta.get('name', '')}")
        lines.append(f"- **공구/치구:** " + "; ".join(s.get("tools", [])))
        if s.get("torques"):
            lines.append("- **토크 / 풀림방지:**")
            for tq in s["torques"]:
                lines.append(
                    f"  - {tq['joint']}: `{tq['thread']}` × {tq['qty']} → **`{tq['torque_nm']:.2f} N·m`** ({tq['retention']})"
                )
                torque_rows.append(
                    (s["step_id"], tq["joint"], tq["thread"], int(tq["qty"]), float(tq["torque_nm"]), tq["retention"])
                )
        lines.append(f"- **Poka-Yoke (오조립 방지):** {s['poka_yoke']}")
        for w in s.get("safety_warnings", []):
            lines.append(f"- **⚠ 안전 주의:** {w}")
        lines.append(f"- **QC 합격 기준:** {s['qc_check']}")
        lines.append(t("- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`", "- **Operator / QC Sign-off:** `________` / `________` | **Date:** `____-__-__`"))
        lines.append("")

    # Consolidated Torque Schedule
    lines.append("## " + t("6. 통합 토크 및 Loctite / 체결 사양표", "6. Consolidated Torque & Loctite Schedule"))
    lines.append("")
    lines.append("| Step | Joint | Thread | Qty | Torque (N·m) | ISO Limit (N·m) | Retention |")
    lines.append("| :--- | :--- | :-: | :-: | :-: | :-: | :--- |")
    for sid, joint, thr, q, nm, ret in torque_rows:
        lim = ISO_TORQUE_LIMITS_NM.get(thr.upper(), 0.0)
        lines.append(f"| `{sid}` | {joint} | `{thr}` | {q} | **{nm:.2f}** | `{lim:.1f}` | {ret} |")
    lines.append("")

    # Section 6.1: Complete Loctite & Retaining Compound Matrix
    lines.append("### " + t("6.1 록타이트(Loctite)·체결 유지제 적용 기준표 (금속 vs 플라스틱 주의)", "6.1 Loctite, Retaining Compound & Activator Selection Matrix"))
    lines.append("")
    lines.append(t("| 색상 | 등급 | 강도/유형 | 적용 부위 | 경화 (22°C) | 필수 수칙 / 금지 사항 |", "| Color | Grade | Strength / Type | Target Joints | Cure (22°C) | Mandatory Rule / Ban |"))
    lines.append("| :-: | :--- | :--- | :--- | :--- | :--- |")
    lines.append(t("| **보라** | `Loctite 222` | 저강도 (분해용) | `M2–M2.5` PCB 스탠드오프, 엔코더 베젤, 소형 세트스크류 | `10 min / 24 h` | 육각홈 뭉개짐 없이 정비 가능 |", "| **Purple** | `Loctite 222` | Low (Removable) | `M2–M2.5` PCB standoffs, encoder bezel, small setscrews | `10 min / 24 h` | Easy service without stripping hex sockets |"))
    lines.append(t("| **파랑** | `Loctite 243` | 중강도 (유분 내성) | **기본 표준**: `M3/M4/M5` 모터↔프레임, 플랜지, 레일, 클램프 | `10 min / 24 h` | 수공구 분해 가능 + `Dykem` 마킹 필수 |", "| **Blue** | `Loctite 243` | Medium (Oil-Tolerant) | **Primary std:** `M3/M4/M5` motor↔frame, flange, rail, collar | `10 min / 24 h` | Hand-tool removable + `Dykem` witness stripe |"))
    lines.append(t("| **빨강** | `Loctite 263` | 고강도 (영구 고정) | `Ti-6Al-4V` ROM 하드스톱 핀, 영구 스터드 | `10 min / 24 h` | 분해 시 `~250°C` 가열 필요(정비 볼트 금지) |", "| **Red** | `Loctite 263` | High (Permanent) | `Ti-6Al-4V` ROM hard-stop pins, permanent studs | `10 min / 24 h` | Requires `~250°C` heat (never service bolts) |"))
    lines.append(t("| **초록** | `Loctite 609` | 리테이닝 (원통) | `6802ZZ` / `RB8016` / `RB3510` 베어링 시트, 다웰 허브 | `10 min / 24 h` | 극박막 도포(전동체/씰 유입 금지) |", "| **Green** | `Loctite 609` | Retaining (Cyl.) | `6802ZZ` / `RB8016` / `RB3510` bearing races, dowel hubs | `10 min / 24 h` | Thin film only (keep off rollers/seals) |"))
    lines.append(t("| **프라이머** | `Loctite SF 7649` | 활성제 | `Ti-6Al-4V`, `SS304/A4-80`, 경질 아노다이징 Al 등 부동태 금속 | `3–5 min` 건조 | 부동태 금속에 222/243/263 **도포 전 필수** |", "| **Primer** | `Loctite SF 7649` | Activator | Passive metals (`Ti-6Al-4V`, `SS304/A4-80`, Hard-Anod. Al) | Flash `3–5 min` | **Required** before 222/243/263 on passive metals |"))
    lines.append(t("| **금지** | **혐기성/쐐기 금지** | 플라스틱 크래킹/파임 | `PC/ABS` 커버, `PA12-CF30` 커프/패들, `POM` 버클 | **사용 금지** | `DIN 9021` 대형 평와셔 + `DIN 985 Nylock`(건식), 황동 인서트 사용 (`Nord-Lock`/`Loctite 243` 금지) |", "| **BANNED** | **NO ANAEROBIC / NORD-LOCK** | Plastic Crazing/Dig-in | `PC/ABS` shells, `PA12-CF30` cuffs/paddles, `POM` buckles | **DO NOT USE** | Use dry `DIN 9021` wide fender washer + `DIN 985 Nylock` or brass inserts |"))
    lines.append(t("| **건식 원칙** | **Geomet + Dry Nord-Lock** | 땀/IPA 부식·과토크 방지 | `M4×16`/`M6×25` Gr 12.9 구조 플랜지 (Hex 2.5/3/4/5 mm 4종 통일) | 건식 조립 | `Nord-Lock` 쐐기와 `Loctite 243` 동시 도포 시 축력 +15–20% 과상승 주의 |", "| **DRY RULE** | **Geomet + Dry Nord-Lock** | Sweat/IPA & Over-Torque | `M4×16`/`M6×25` Gr 12.9 structural flanges (4-hex-key set: 2.5/3/4/5 mm) | Dry torque | Never combine wet `Loctite 243` under `Nord-Lock` (+15–20% preload spike) |"))
    lines.append(t("| **점검** | `Dykem Cross-Check` | 토크 증표 페인트 | 최종 토크 완료된 전 구조 볼트 헤드 + 하우징 | 지촉건조 `5 min` | 풀림·미체결 육안 즉시 판별 |", "| **Inspect** | `Dykem Cross-Check` | Witness Paint | Every final-torqued structural bolt head + housing | Touch dry `5 min` | Instant tamper / loosening visual check |"))
    lines.append("")

    # Section 6.2: Dynamic Fastener Minimization (DFA) Audit
    thread_counts: Dict[str, int] = {}
    fst_pns = 0
    fst_pcs = 0
    for bp in bom_parts:
        pn_u = bp["part_no"].upper()
        nm_u = bp["name"].upper()
        cat_u = bp.get("category", "").upper()
        if "FASTENER" in cat_u or pn_u.startswith("FST-") or "SHCS" in nm_u or "BUTTON HEAD" in nm_u:
            fst_pns += 1
            fst_pcs += int(bp["qty"])
            for sz in ("M2.5", "M2", "M3", "M4", "M5", "M6"):
                if sz in nm_u or sz in pn_u:
                    thread_counts[sz] = thread_counts.get(sz, 0) + int(bp["qty"])
                    break
    unique_keys = sorted(thread_counts.keys())
    lines.append("### " + t("6.2 나사 최소화(DFA) 및 체결 공구 통합 분석", "6.2 Fastener Minimization (DFA) & Tool Consolidation Audit"))
    lines.append("")
    lines.append(t(
        f"- **체결 부품 집계:** 고유 PN `{fst_pns}`종 / 총 `{fst_pcs:,}` pcs (규격별: {', '.join(f'`{k}={v}`' for k, v in sorted(thread_counts.items())) or '`N/A`'})",
        f"- **Fastener Tally:** `{fst_pns}` unique PNs / `{fst_pcs:,}` pcs (by size: {', '.join(f'`{k}={v}`' for k, v in sorted(thread_counts.items())) or '`N/A`'})",
    ))
    lines.append(t(
        f"- **필요 육각렌치(공구) 수:** **`{len(unique_keys)}`종** (`{', '.join(unique_keys) or 'ISO 4762'}`) — 목표 `≤ 4`종 {'PASS ✅' if len(unique_keys) <= 4 else 'REVIEW ⚠️'}",
        f"- **Required Hex Keys:** **`{len(unique_keys)}` sizes** (`{', '.join(unique_keys) or 'ISO 4762'}`) — target `≤ 4` {'PASS ✅' if len(unique_keys) <= 4 else 'REVIEW ⚠️'}",
    ))
    lines.append(t(
        "- **최소화 원칙:** ① 모터↔프레임 결합부에 `2× ISO 2338` 다웰핀 + `H7/g6` 스파이곳을 적용해 전단력을 핀이 부담하도록 하여 볼트 수 절감(단, 인체 하중 조인트는 단일고장점 방지를 위해 대칭 `6×` 이상 유지) · ② 환자 길이 조절부는 나사 대신 디텐트 핀/캠 레버/트윈탭 버클/캠-래칫 적용 · ③ 커버류는 텅앤그루브 리브+EPDM O-링으로 나사 수 최소화.",
        "- **Minimization Rules:** (1) Offload radial shear to `2× ISO 2338` dowel pins + `H7/g6` spigot pilots so bolts carry axial preload only (keep `≥ 6×` symmetric bolts on primary human-load joints for zero single-point failure); (2) use tool-free detents/cam levers/twin-tab buckles/cam-ratchet straps on patient adjustment axes; (3) use interlocking lips + EPDM O-rings to minimize cover screws.",
    ))
    lines.append("")

    # Pre-Power-On & EOL Sign-Off
    lines.append("## " + t("7. 전원 인가 전 점검 및 EOL 출하 성적서", "7. Pre-Power-On & EOL QC Sign-Off"))
    lines.append("")
    lines.append("| Gate | Check Item | Pass Criterion | Measured / Result | Sign |")
    lines.append("| :-: | :--- | :--- | :--- | :-: |")
    lines.append(t("| `QC-01` | 외관 & 토크 마킹 | 전 체결부 Witness Paint 정상, 배선 끼임 0건 | Pass / Fail | ☐ |", "| `QC-01` | Visual & Witness Marks | All fasteners marked, zero pinched wires | Pass / Fail | ☐ |"))
    lines.append(t("| `QC-02` | ROM & 하드스톱 | 대칭 각도 기계적 스톱 접촉, 걸림 0건 | Pass / Fail | ☐ |", "| `QC-02` | ROM & Hard-Stops | Symmetric hard-stop contact, zero binding | Pass / Fail | ☐ |"))
    lines.append(t("| `QC-03` | 절연 / 무단락(DMM) | `VBAT↔GND > 10 kΩ`, `G10 > 1 MΩ`, 상저항 ±5% | `______ Ω` | ☐ |", "| `QC-03` | Insulation / Continuity | `VBAT-GND > 10 kΩ`, `G10 > 1 MΩ`, `R_ph ±5%` | `______ Ω` | ☐ |"))
    lines.append(t("| `QC-04` | 펌웨어 / IMU / 무선 | 부팅 PASS, 9축 IMU OK, BLE 6.0 `> -65 dBm` | Pass / Fail | ☐ |", "| `QC-04` | FW / IMU / Wireless | Boot OK, 9-axis IMU PASS, BLE 6.0 `> -65 dBm` | Pass / Fail | ☐ |"))
    lines.append(t("| `QC-05` | 엔코더 영점 & FOC | 오차 `< 0.10°`, 코깅/이음 이상 없음 | `______ deg` | ☐ |", "| `QC-05` | Encoder Zero & FOC | Error `< 0.10°`, smooth FOC loop | `______ deg` | ☐ |"))
    lines.append(t("| `QC-06` | E-Stop / 전자브레이크 | 차단 `< 50 ms`, 복귀 시 안전 림프 모드 | `______ ms` | ☐ |", "| `QC-06` | E-Stop / Holding Brake | Cutout `< 50 ms`, safe limp recovery | `______ ms` | ☐ |"))
    lines.append(t("| `QC-07` | 30분 열부하 시험 | 환자 접촉 하우징 표면 `< 45 °C` | `______ °C` | ☐ |", "| `QC-07` | 30-min Thermal Soak | Patient-facing shell `< 45 °C` | `______ °C` | ☐ |"))
    lines.append(t(f"| `QC-08` | 최종 질량 & 위생 | 목표 `{plan['target_mass_spec']}`, ISO 10993 패드 | `______ g/kg` | ☐ |", f"| `QC-08` | Final Mass & Hygiene | Target `{plan['target_mass_spec']}`, ISO 10993 pads | `______ g/kg` | ☐ |"))
    lines.append("")
    lines.append(t("## 8. 참고 문헌", "## 8. References"))
    lines.append("- ISO 13485:2016 — Medical devices Quality Management Systems (Work Instructions & DHR)")
    lines.append("- IEC 80601-2-78:2019 — Rehabilitation / Robotic Assistive Devices Safety")
    lines.append("- ISO 4762 / DIN 912 & Nord-Lock Torque Guidelines")
    lines.append("- ANSI/ESD S20.20-2021 — Electrostatic Discharge Control Program")
    lines.append("")
    return "\n".join(lines)


def write_exports(
    plan: Dict[str, Any],
    bom_parts: List[Dict[str, Any]],
    validation: Dict[str, Any],
    out_dir: Path,
) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    lang = plan.get("lang", "ko")
    md_name = f"ASSEMBLY_GUIDE.{lang}.md"
    md_path = out_dir / md_name
    json_path = out_dir / "assembly_plan.json"
    csv_path = out_dir / "assembly_checklist.csv"

    md_text = render_markdown_guide(plan, bom_parts, validation)
    md_path.write_text(md_text, encoding="utf-8")

    payload = {
        "plan": plan,
        "validation": validation,
        "all_checks_ok": validation["all_checks_ok"],
        "bom_coverage_pct": validation["bom_coverage_pct"],
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "step_id",
                "module",
                "title",
                "depends_on",
                "duration_min",
                "part_lines",
                "part_instances",
                "esd_required",
                "galvanic_step",
                "battery_step",
                "qc_check",
                "operator_initials",
                "qc_initials",
                "pass_fail",
                "date",
            ]
        )
        for s in plan["steps"]:
            writer.writerow(
                [
                    s["step_id"],
                    s["module"],
                    s["title"],
                    ";".join(s.get("depends_on", [])),
                    s["duration_min"],
                    len(s.get("parts", [])),
                    sum(int(i["qty"]) for i in s.get("parts", [])),
                    s.get("esd_required", False),
                    s.get("is_galvanic_step", False),
                    s.get("is_battery_step", False),
                    s.get("qc_check", ""),
                    "",
                    "",
                    "",
                    "",
                ]
            )

    return {
        "markdown": str(md_path),
        "json": str(json_path),
        "csv": str(csv_path),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="ISO 13485 Gait Robot Assembly Guide Generator")
    parser.add_argument("--profile", choices=["gaitlite_w1", "exo_12dof_sci"], default=None)
    parser.add_argument("--bom-csv", type=Path, help="Path to manufacturing_bom.csv (for gaitlite_w1)")
    parser.add_argument("--ebom-json", type=Path, help="Path to master_assembly_ebom.json (for exo_12dof_sci)")
    parser.add_argument("--lang", choices=["ko", "en"], default="ko")
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--demo", action="store_true", help="Run with compact built-in demo BOM")
    args = parser.parse_args(argv)

    if args.demo:
        if args.profile is None:
            args.profile = "gaitlite_w1"
        if args.out_dir is None:
            args.out_dir = Path(tempfile.gettempdir()) / "assembly_guide_demo"
    if args.profile is None or args.out_dir is None:
        parser.error("--profile and --out-dir are required unless --demo is specified")

    if args.profile == "gaitlite_w1":
        if args.demo or not args.bom_csv:
            bom_parts = _demo_gaitlite_bom()
        else:
            bom_parts = load_gaitlite_bom_csv(args.bom_csv)
        plan = build_gaitlite_plan(bom_parts, lang=args.lang)
    else:
        if not args.ebom_json:
            raise SystemExit("--ebom-json is required for profile exo_12dof_sci")
        bom_parts, ebom_meta = load_exo12dof_ebom_json(args.ebom_json)
        plan = build_exo12dof_plan(bom_parts, ebom_meta=ebom_meta, lang=args.lang)

    validation = validate_assembly_plan(plan, bom_parts)
    paths = write_exports(plan, bom_parts, validation, args.out_dir)

    print(json.dumps({"profile": args.profile, "all_checks_ok": validation["all_checks_ok"], "bom_coverage_pct": validation["bom_coverage_pct"], "bom_unique_pns": validation["bom_unique_pns"], "bom_total_instances": validation["bom_total_instances"], "safety_checks": validation["safety_checks"], "exports": paths}, ensure_ascii=False, indent=2))
    return 0 if validation["all_checks_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
