#!/usr/bin/env python3
"""Repo-Wide 28-Skill Reliability Certification Gate (Wired into CI).

Pure Python 3 standard library only (zero third-party imports).
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import pathlib
import py_compile
import re
import sys
import tempfile
import tomllib
from typing import Any, Dict, List

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import master_robot_orchestrator as orch  # noqa: E402
import reliability_and_hil_trust_auditor as rel_aud  # noqa: E402
import shift_left_contract_gate as sl_gate  # noqa: E402


EXPECTED_SKILLS_COUNT = 19
PRODUCTION_SAMPLE_PCBS = (
    ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb", "pelvic_hub_8l"),
    ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb", "joint_ring_6l"),
    ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb", "foot_grf_4l"),
    ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb", "crutch_ui_2l"),
    ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb", "exo_bms_charger_4l"),
    ("samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb", "gaitlite_4l"),
    ("samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb", "gaitlite_bms_6s"),
)
EXPECTED_DOSSIER_B_SVGS = (
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_modular_assembly_sheet/exo12dof_modular_asm.svg",
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_motor_frame_leg_drawings/EXO_Motor_Frame_Coupling_Loctite.svg",
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_motor_frame_leg_drawings/EXO_Sheet3_Legs_ASM300_400.svg",
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_part_fab_drawings/EXO_FAB01_Pelvis_QDD_Parts.svg",
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_part_fab_drawings/EXO_FAB02_Leg_Frame_Parts.svg",
    "samples/exo-12dof-sci-rehab/release_dossier/stages/B_part_fab_drawings/EXO_FAB03_Foot_Cuff_Mold_Parts.svg",
    "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_modular_assembly_sheet/gaitlite_modular_asm.svg",
    "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_motor_frame_leg_drawings/GW1_Motor_Frame_Coupling_Loctite.svg",
    "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_motor_frame_leg_drawings/GW1_Sheet8_Leg_Frame_Assembly.svg",
    "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_part_fab_drawings/GW1_FAB01_Spine_Wings_QDD_Parts.svg",
    "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_part_fab_drawings/GW1_FAB02_Leg_Arm_Mold_Parts.svg",
)
STALE_REV4_MARKERS = ("REV 4.0", "LEG Rev 4.0", "Rev 4.0 Full Exploded")


def _load_pcb_script(repo_root: pathlib.Path, mod_name: str, filename: str) -> Any:
    script_path = repo_root / "skills/gait-robot-pcb-hardware-design/scripts" / filename
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Failed to load {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _extract_sch_refs(sch_path: pathlib.Path) -> set[str]:
    text = sch_path.read_text(encoding="utf-8", errors="ignore")
    ls_idx = text.find("(lib_symbols")
    if ls_idx != -1:
        depth = 0
        in_str = False
        j = ls_idx
        n = len(text)
        while j < n:
            ch = text[j]
            if in_str:
                if ch == "\\" and j + 1 < n:
                    j += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        text = text[:ls_idx] + text[j + 1:]
                        break
            j += 1
    refs: set[str] = set()
    for m in re.finditer(r'\(symbol\s+\(lib_id\s+"[^"]+"\)(?:[\s\S]*?)\(property\s+"Reference"\s+"([^"]+)"', text):
        ref = m.group(1).strip()
        if ref and not ref.startswith("#"):
            refs.add(ref)
    return refs
OPTIONAL_CAD_SCRIPTS = {
    "generate_motor_gear_bearing_fastener_drawings.py",
    "occt_step_to_iso_drawings.py",
    "occt_jis_assembly_and_fab_drawings.py",
    "occt_hmi_remote_button_drawings.py",
    "occt_robot_power_cable_overlay.py",
    "export_all_parts_3dp_pack.py",
}


def run_repo_reliability_audit(repo_root: pathlib.Path, run_live_orchestration: bool = True) -> Dict[str, Any]:
    errors: List[str] = []
    checks: Dict[str, bool] = {}

    # 1. All 28 skills have valid SKILL.md frontmatter & scripts/ directory
    skill_dirs = sorted(p for p in (repo_root / "skills").iterdir() if p.is_dir())
    fm_ok = len(skill_dirs) == EXPECTED_SKILLS_COUNT
    if not fm_ok:
        errors.append(f"Expected {EXPECTED_SKILLS_COUNT} skill dirs, found {len(skill_dirs)}")
    for sd in skill_dirs:
        sm = sd / "SKILL.md"
        sc = sd / "scripts"
        if not sm.exists() or not sc.is_dir():
            fm_ok = False
            errors.append(f"Missing SKILL.md or scripts/ in {sd.name}")
            continue
        txt = sm.read_text(encoding="utf-8")
        if not txt.startswith("---\n"):
            fm_ok = False
            errors.append(f"Missing YAML frontmatter in {sd.name}/SKILL.md")
            continue
        fm = txt.split("---", 2)[1]
        m_name = re.search(r"^name:\s*(.+)$", fm, re.M)
        m_desc = re.search(r"^description:\s*(.+)$", fm, re.M)
        if not m_name or m_name.group(1).strip().strip("\"'") != sd.name or not m_desc:
            fm_ok = False
            errors.append(f"Invalid frontmatter name/description in {sd.name}/SKILL.md")
    checks["skills_19_frontmatter_ok"] = fm_ok

    # 2. Byte-compile all .py files across skills/
    py_files = sorted(
        p for p in (repo_root / "skills").rglob("*.py")
        if "__pycache__" not in p.parts and ".venv" not in p.parts
    )
    compile_ok = True
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except py_compile.PyCompileError as exc:
            compile_ok = False
            errors.append(f"py_compile failed: {pf.relative_to(repo_root)}: {exc}")
    checks["py_compile_all_ok"] = compile_ok

    # 3. Pure-stdlib module-level import check (skip only documented optional CAD scripts)
    stdlib = set(sys.stdlib_module_names)
    stdlib_ok = True
    for pf in py_files:
        if pf.name in OPTIONAL_CAD_SCRIPTS:
            continue
        tree = ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
        for node in tree.body:
            mods: List[str] = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module.split(".")[0]]
            for mod in mods:
                local_py = pf.parent / f"{mod}.py"
                local_pkg = pf.parent / mod
                if mod not in stdlib and not local_py.exists() and not local_pkg.is_dir():
                    # Allow explicit sibling script imports across skills via sys.path
                    any_skill_script = any((repo_root / "skills").glob(f"*/scripts/{mod}.py"))
                    if not any_skill_script:
                        stdlib_ok = False
                        errors.append(f"Non-stdlib top-level import '{mod}' in {pf.relative_to(repo_root)}:{node.lineno}")
    checks["pure_stdlib_isolation_ok"] = stdlib_ok

    # 4. Manifest version parity across all 5 files
    versions = {
        "plugin.json": json.loads((repo_root / "plugin.json").read_text(encoding="utf-8")).get("version"),
        ".claude-plugin/plugin.json": json.loads((repo_root / ".claude-plugin/plugin.json").read_text(encoding="utf-8")).get("version"),
        ".codex-plugin/plugin.json": json.loads((repo_root / ".codex-plugin/plugin.json").read_text(encoding="utf-8")).get("version"),
        ".claude-plugin/marketplace.json": json.loads((repo_root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")).get("metadata", {}).get("version"),
        "pyproject.toml": tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8")).get("project", {}).get("version"),
    }
    ver_ok = len(set(versions.values())) == 1
    if not ver_ok:
        errors.append(f"Manifest version mismatch: {versions}")
    checks["manifest_version_parity_ok"] = ver_ok

    # 5. Live triple-flagship end-to-end orchestration + ASME V&V 40 16-corner sweeps (NORMAL, LIGHT, HEAVY)
    flagship_summary: Dict[str, Any] = {}
    if run_live_orchestration:
        orch_ok = True
        with tempfile.TemporaryDirectory() as td:
            for prof, h_cm, m_kg, eu in (
                ("complete_sci_12dof", 175.0, 95.0, 42.0),
                ("lightweight_daily_hip", 170.0, 70.0, 40.0),
                ("heavy_48v_gait_assist", 180.0, 120.0, 44.0),
            ):
                ssot = orch.build_robot_ssot(prof, h_cm, m_kg, eu)
                res = orch.run_full_orchestration(ssot, pathlib.Path(td) / prof, repo_root)
                flagship_summary[prof] = {
                    "overall_passed": res["overall_passed"],
                    "stages": f"{sum(1 for r in res['stages'] if r['passed'])}/{len(res['stages'])}",
                    "gates": f"{res['consistency']['gates_passed']}/{res['consistency']['gates_total']}",
                    "vv40": f"{res['asme_vv40']['corners_passed']}/{res['asme_vv40']['corners_total']}",
                    "artifacts": res["consistency"]["artifact_count"],
                }
                if not res["overall_passed"]:
                    orch_ok = False
                    errors.append(f"Flagship orchestration FAILED for {prof}: {res['consistency']['failed_gates']} / vv40={res['asme_vv40']['failed_corners']}")
        checks["triple_flagship_orchestration_ok"] = orch_ok
    else:
        checks["triple_flagship_orchestration_ok"] = True

    # 6. HIL residual comparator self-test + Rules 1-18 + root AGENTS.md/CLAUDE.md + zero hardcoded local home paths
    good_sim = [{"torque_nm": 100.0, "iq_a": 20.0, "vbus_v": 47.0}, {"torque_nm": 200.0, "iq_a": 40.0, "vbus_v": 46.0}]
    good_hil = [{"torque_nm": 102.0, "iq_a": 20.4, "vbus_v": 46.7}, {"torque_nm": 197.0, "iq_a": 39.2, "vbus_v": 45.7}]
    bad_hil = [{"torque_nm": 125.0, "iq_a": 28.0, "vbus_v": 42.0}, {"torque_nm": 160.0, "iq_a": 50.0, "vbus_v": 40.0}]
    hil_good = rel_aud.audit_sim_vs_hil_residuals(good_sim, good_hil, 2.5, 38.5, 48.0)
    hil_bad = rel_aud.audit_sim_vs_hil_residuals(good_sim, bad_hil, 8.2, 44.0, 48.0)
    rules_txt = (repo_root / "rules/AGENTS.md").read_text(encoding="utf-8")
    rules_ok = all(f"{i}. **" in rules_txt for i in range(1, 19))
    root_routing_ok = (repo_root / "AGENTS.md").exists() and (repo_root / "CLAUDE.md").exists()
    if not root_routing_ok:
        errors.append("Missing repo-root AGENTS.md or CLAUDE.md routing constitution")

    no_users_ok = True
    forbidden_local_prefix = "/" + "Users" + "/"
    binary_exts = {".png", ".gif", ".jpg", ".jpeg", ".webp", ".pdf", ".stl", ".step", ".bin", ".zip"}
    for fp in (repo_root / "skills").rglob("*"):
        if not fp.is_file() or "__pycache__" in fp.parts or fp.suffix.lower() in binary_exts:
            continue
        try:
            if forbidden_local_prefix in fp.read_text(encoding="utf-8"):
                no_users_ok = False
                errors.append(f"Hardcoded local path in {fp.relative_to(repo_root)}")
        except UnicodeDecodeError:
            continue

    checks["hil_selftest_and_rules15_ok"] = bool(hil_good["passed"] and (not hil_bad["passed"]) and rules_ok and root_routing_ok and no_users_ok)
    if not rules_ok:
        errors.append("rules/AGENTS.md missing one or more numbered rules 1-18")

    # 7. Production samples: 7/7 PCB datasheet/connector/SWD audit + inter-board parity + 7/7 PCB<->SCH + 15-zone zoning + 11/11 B-Rep dossier SVGs
    pcb_aud = _load_pcb_script(repo_root, "pcb_passive_protection_auditor", "pcb_passive_protection_auditor.py")
    sch_gen = _load_pcb_script(repo_root, "kicad10_schematic_generator", "kicad10_schematic_generator.py")
    pcb_passed = 0
    pcb_sch_passed = 0
    zoning_clean = 0
    samples_ok = True
    for rel_pcb, prof in PRODUCTION_SAMPLE_PCBS:
        pcb_p = repo_root / rel_pcb
        if not pcb_p.exists():
            samples_ok = False
            errors.append(f"Missing production PCB: {rel_pcb}")
            continue
        rep = pcb_aud.audit_board(pcb_p, prof)
        if rep["all_checks_ok"]:
            pcb_passed += 1
        else:
            samples_ok = False
            errors.append(f"Production PCB audit FAILED ({rel_pcb} / {prof}): {rep['failed_checks']}")
        misplaced = [
            c["ref"] for c in sch_gen.extract_pcb_netlist(pcb_p)
            if sch_gen.classify_block(c) == "CONNECTORS" and not c["ref"].startswith("J_")
        ]
        if not misplaced:
            zoning_clean += 1
        else:
            samples_ok = False
            errors.append(f"Schematic modular zoning misclassified non-J in CONNECTORS ({rel_pcb}): {misplaced[:8]}")
        sch_p = pcb_p.with_suffix(".kicad_sch")
        if not sch_p.exists():
            samples_ok = False
            errors.append(f"Missing sibling schematic: {sch_p.relative_to(repo_root)}")
        else:
            pcb_refs = {f["ref"] for f in pcb_aud.parse_kicad_pcb(pcb_p)["footprints"]}
            sch_refs = _extract_sch_refs(sch_p)
            if pcb_refs == sch_refs:
                pcb_sch_passed += 1
            else:
                samples_ok = False
                errors.append(
                    f"PCB<->SCH ref mismatch ({rel_pcb}): only_pcb={sorted(pcb_refs - sch_refs)[:8]} "
                    f"only_sch={sorted(sch_refs - pcb_refs)[:8]}"
                )

    exo_parity = pcb_aud.audit_exo_interboard_power_parity(
        repo_root / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"
    )
    if not exo_parity["all_parity_ok"]:
        samples_ok = False
        errors.append(f"EXO inter-board power parity FAILED: {exo_parity['failed_checks']}")

    dossier_svgs_ok_count = 0
    for rel_svg in EXPECTED_DOSSIER_B_SVGS:
        svg_p = repo_root / rel_svg
        if not svg_p.exists():
            samples_ok = False
            errors.append(f"Missing B-stage dossier SVG: {rel_svg}")
            continue
        svg_txt = svg_p.read_text(encoding="utf-8", errors="ignore")
        stale_hits = [m for m in STALE_REV4_MARKERS if m in svg_txt]
        if stale_hits:
            samples_ok = False
            errors.append(f"Stale Rev 4.0 box-SVG marker in {rel_svg}: {stale_hits}")
        else:
            dossier_svgs_ok_count += 1

    checks["production_samples_pcb_datasheet_and_brep_parity_ok"] = samples_ok

    # 8. Shift-Left 14-Gate Cross-Domain Contract Checker (SL-1..SL-14)
    sl_report = sl_gate.run_shift_left_gate(repo_root)
    checks["shift_left_contract_gate_ok"] = bool(sl_report["passed"])
    if not sl_report["passed"]:
        errors.append(f"Shift-left contract gate FAILED: {sl_report['failed_gates']}")

    production_samples_audit = {
        "pcb_boards_passed": f"{pcb_passed}/{len(PRODUCTION_SAMPLE_PCBS)}",
        "exo_interboard_parity_ok": exo_parity["all_parity_ok"],
        "pcb_sch_parity": f"{pcb_sch_passed}/{len(PRODUCTION_SAMPLE_PCBS)}",
        "schematic_zoning_clean": f"{zoning_clean}/{len(PRODUCTION_SAMPLE_PCBS)}",
        "dossier_brep_svgs": f"{dossier_svgs_ok_count}/{len(EXPECTED_DOSSIER_B_SVGS)}",
    }

    return {
        "passed": len(errors) == 0,
        "skills_count": len(skill_dirs),
        "py_files_compiled": len(py_files),
        "versions": versions,
        "checks": checks,
        "shift_left_gate": {
            "passed": sl_report["passed"],
            "gates_passed": sl_report["gates_passed"],
            "gates_total": sl_report["gates_total"],
            "elapsed_ms": sl_report["elapsed_ms"],
            "failed_gates": sl_report["failed_gates"],
        },
        "production_samples_audit": production_samples_audit,
        "flagships": flagship_summary,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Repo-wide 19-skill reliability certification gate")
    parser.add_argument("--skip-live-orchestration", action="store_true")
    parser.add_argument("--json-out", type=str, default=None)
    args = parser.parse_args()

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    report = run_repo_reliability_audit(repo_root, run_live_orchestration=not args.skip_live_orchestration)
    out = json.dumps(report, indent=2)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(out, encoding="utf-8")
    print(out)
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
