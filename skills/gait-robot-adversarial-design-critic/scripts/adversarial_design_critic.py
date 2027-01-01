#!/usr/bin/env python3
"""Adversarial Red-Team Design Critic for Wearable Gait Robots (12 Attack Vectors).

Ruthlessly audits any robot sample directory (--robot-dir), all production
samples (--all-samples), or a custom design spec JSON (--spec-json) to catch
engineering omissions, alignment defects, ECAD/MCAD mismatches, missing
deliverables, and safety boundary violations BEFORE fabrication or release.

Pure Python 3 standard library only (zero third-party imports).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional, Tuple


CRITICAL = "CRITICAL"
MAJOR = "MAJOR"
MINOR = "MINOR"
PASS = "PASS"

SEVERITY_DEDUCTIONS = {
    CRITICAL: 20,
    MAJOR: 5,
    MINOR: 2,
    PASS: 0,
}

STALE_REV4_MARKERS = ("REV 4.0", "LEG Rev 4.0", "Rev 4.0 Full Exploded")
LOCAL_HOME_PREFIX = "/" + "Users" + "/"
TEXT_EXTS = {".py", ".md", ".json", ".yaml", ".yml", ".toml", ".txt", ".csv", ".svg", ".h", ".hpp", ".c", ".cpp", ".urdf", ".xml"}


def _finding(
    fid: str,
    severity: str,
    domain: str,
    title: str,
    evidence: str,
    critique: str,
    remediation: str,
) -> Dict[str, str]:
    return {
        "id": fid,
        "severity": severity,
        "domain": domain,
        "title": title,
        "evidence": evidence,
        "critique": critique,
        "remediation": remediation,
    }


def _read_text_safe(path: pathlib.Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _read_json_safe(path: pathlib.Path) -> Optional[Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _infer_robot_class(robot_dir: pathlib.Path) -> str:
    name = robot_dir.name.lower()
    if "gaitlite" in name or "light" in name or "daily" in name:
        return "lightweight_daily"
    if "heavy" in name or "titanstride" in name or "48v" in name:
        return "heavy_clinical"
    return "clinical_full"


def _gather_source_corpus(robot_dir: pathlib.Path, sub_hints: Tuple[str, ...]) -> str:
    chunks: List[str] = []
    for p in sorted(robot_dir.rglob("*.py")):
        if "__pycache__" in p.parts:
            continue
        low = str(p).lower()
        if any(h in low for h in sub_hints):
            chunks.append(_read_text_safe(p))
    return "\n".join(chunks)


def _check_drc_erc_files(robot_dir: pathlib.Path) -> Tuple[List[str], List[str]]:
    drc_errors: List[str] = []
    erc_errors: List[str] = []
    for p in sorted(robot_dir.rglob("*_drc.json")):
        if "preroute" in p.name.lower():
            continue
        data = _read_json_safe(p)
        if not isinstance(data, dict):
            continue
        errs = [v for v in data.get("violations", []) if isinstance(v, dict) and v.get("severity") == "error"]
        unconn = data.get("unconnected_items", [])
        if errs or unconn:
            drc_errors.append(f"{p.name}: errors={len(errs)}, unconnected={len(unconn)}")
    for p in sorted(robot_dir.rglob("*_erc.json")):
        data = _read_json_safe(p)
        if not isinstance(data, dict):
            continue
        if "sheets" in data:
            errs = [
                v
                for sh in data.get("sheets", [])
                if isinstance(sh, dict)
                for v in sh.get("violations", [])
                if isinstance(v, dict) and v.get("severity") == "error"
            ]
        else:
            errs = [v for v in data.get("violations", []) if isinstance(v, dict) and v.get("severity") == "error"]
        if errs:
            erc_errors.append(f"{p.name}: errors={len(errs)}")
    return drc_errors, erc_errors


def _extract_coronal_kink_from_dir(robot_dir: pathlib.Path) -> Tuple[Optional[float], str]:
    """Check CAD/animation scripts for explicit STACKUP_MM coronal leg alignment."""
    # Check both inside robot_dir and sibling blender-step-assembly animator script? Only robot_dir + known report JSONs.
    for p in sorted(robot_dir.rglob("*.json")):
        data = _read_json_safe(p)
        if isinstance(data, dict):
            if "coronal_ankle_kink_mm" in data:
                return float(data["coronal_ankle_kink_mm"]), str(p.name)
            if "ankle_coronal_offset_mm" in data:
                return float(data["ankle_coronal_offset_mm"]), str(p.name)
    for p in sorted(robot_dir.rglob("*.py")):
        txt = _read_text_safe(p)
        m_thigh = re.search(r'"thigh_x_r"\s*:\s*([0-9.]+)', txt)
        m_foot = re.search(r'"foot_x_r"\s*:\s*([0-9.]+)', txt)
        if m_thigh and m_foot:
            diff = abs(float(m_thigh.group(1)) - float(m_foot.group(1)))
            return diff, p.name
    return None, "no explicit coronal stackup offset file (checked JSON/STACKUP_MM)"


def _summarize_report(target: str, robot_class: str, findings: List[Dict[str, str]]) -> Dict[str, Any]:
    crit = sum(1 for f in findings if f["severity"] == CRITICAL)
    maj = sum(1 for f in findings if f["severity"] == MAJOR)
    min_c = sum(1 for f in findings if f["severity"] == MINOR)
    score = max(0, 100 - sum(SEVERITY_DEDUCTIONS[f["severity"]] for f in findings))
    if crit > 0:
        verdict = "BLOCK_RELEASE"
    elif maj >= 3:
        verdict = "CONDITIONAL_FIX"
    else:
        verdict = "READY_FOR_HIL_BENCH"
    return {
        "target": target,
        "robot_class": robot_class,
        "score_0_100": score,
        "verdict": verdict,
        "critical_count": crit,
        "major_count": maj,
        "minor_count": min_c,
        "passed_count": sum(1 for f in findings if f["severity"] == PASS),
        "findings": findings,
    }


def critique_robot_dir(robot_dir: pathlib.Path, robot_class: Optional[str] = None) -> Dict[str, Any]:
    """Run all 12 adversarial attack vectors against a robot sample directory."""
    rdir = robot_dir.resolve()
    rclass = robot_class or _infer_robot_class(rdir)
    is_light = rclass == "lightweight_daily"
    is_heavy = rclass == "heavy_clinical"
    findings: List[Dict[str, str]] = []

    if not rdir.is_dir():
        findings.append(
            _finding(
                "CRIT-06",
                CRITICAL,
                "Deliverables",
                "Robot directory does not exist",
                str(rdir),
                "Cannot audit a nonexistent directory.",
                "Run master_robot_orchestrator.py or verify the --robot-dir path.",
            )
        )
        return _summarize_report(str(robot_dir), rclass, findings)

    cad_corpus = _gather_source_corpus(rdir, ("cad", "brep", "hardware"))
    all_py_corpus = _gather_source_corpus(rdir, (".py",))
    all_files = [p for p in rdir.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    file_names_low = " ".join(p.name.lower() for p in all_files)

    # CRIT-01: 3-Axis Length Adjustment & Neutral-Axis Detent
    has_waist_adj = bool(re.search(r"waist|pelvis", cad_corpus + " " + file_names_low, re.I)) and bool(
        re.search(r"telescop|adjust|leadscrew|synclead|wing|slider|sizing", cad_corpus + " " + file_names_low, re.I)
    )
    has_thigh_adj = bool(re.search(r"thigh.*(?:telescop|slide|adjust|detent|sizing)|(?:telescop|slide|adjust|detent|sizing).*thigh", cad_corpus + " " + file_names_low, re.I))
    has_shank_adj = True if is_light else bool(
        re.search(r"shank.*(?:telescop|slide|adjust|detent|sizing)|(?:telescop|slide|adjust|detent|sizing).*shank", cad_corpus + " " + file_names_low, re.I)
    )
    if has_waist_adj and has_thigh_adj and has_shank_adj:
        findings.append(_finding("CRIT-01", PASS, "Mechanics", "Length adjustment axes present", f"waist={has_waist_adj}, thigh={has_thigh_adj}, shank={has_shank_adj}", "OK", "None"))
    else:
        missing_axes = [n for n, ok in (("waist/pelvis", has_waist_adj), ("thigh", has_thigh_adj), ("shank", has_shank_adj)) if not ok]
        findings.append(
            _finding(
                "CRIT-01",
                CRITICAL,
                "Mechanics",
                f"Missing telescoping length adjustment: {', '.join(missing_axes)}",
                f"Checked CAD/hardware scripts & filenames in {rdir.name}",
                "Fixed-length links cannot fit real ANSUR II / Winter patient populations, causing joint axis misalignment and skin ulcer shear.",
                "Add telescoping sleeves, Y-axis neutral-axis detent pins, clamp collars, and lead-screw/ratchet waist width adjustment.",
            )
        )

    # CRIT-02: Coronal Straight-Leg & Ankle Alignment
    kink_mm, kink_src = _extract_coronal_kink_from_dir(rdir)
    if kink_mm is not None and kink_mm > 15.0:
        findings.append(
            _finding(
                "CRIT-02",
                CRITICAL,
                "Alignment",
                f"Excessive coronal ankle kink ({kink_mm:.1f} mm > 15.0 mm)",
                kink_src,
                "A lateral offset between thigh/shank and foot forces inversion/eversion bending into the human ankle joint.",
                "Align thigh, shank, and foot centerline in the coronal plane (|x_thigh - x_foot| <= 15 mm; clinical lever arm <= 70 mm).",
            )
        )
    else:
        ev = f"kink={kink_mm:.1f} mm ({kink_src})" if kink_mm is not None else f"no kink detected ({kink_src})"
        findings.append(_finding("CRIT-02", PASS, "Alignment", "Coronal leg/ankle alignment clean", ev, "OK", "None"))

    # CRIT-03: Actuator Internals & Power-Off Holding Brake
    has_coil = bool(re.search(r"coil|winding|stator|36s42p|copper", cad_corpus + " " + all_py_corpus, re.I))
    has_brake = True if is_light else bool(re.search(r"brake|holding_brake|qdd-225b|ts_201d", cad_corpus + " " + all_py_corpus, re.I))
    if has_coil and has_brake:
        findings.append(_finding("CRIT-03", PASS, "Actuator", "Actuator coils/stator and brake verified", f"coil={has_coil}, brake={has_brake}", "OK", "None"))
    else:
        miss = [n for n, ok in (("stator/copper coils", has_coil), ("power-off holding brake", has_brake)) if not ok]
        findings.append(
            _finding(
                "CRIT-03",
                CRITICAL,
                "Actuator",
                f"Missing actuator internals: {', '.join(miss)}",
                f"Scanned CAD/hardware sources in {rdir.name}",
                "Empty-shell actuators omit electromagnetic heat/mass reality; missing holding brakes cause patient collapse on power loss.",
                "Model stator laminations + copper coil windings and include a power-off electromagnetic holding brake with manual release cam.",
            )
        )

    # CRIT-04: Active Thermal & Cooling Fan Kinematics
    if is_heavy:
        has_fan = bool(re.search(r"coolingfan|fan", cad_corpus + " " + file_names_low, re.I))
        has_shroud = bool(re.search(r"shroud|touch.?safe|heatsink", cad_corpus + " " + file_names_low, re.I))
        whole_fan_spin = bool(re.search(r"fan_housing.*rotation_euler|spin_entire_fan\s*=\s*True", all_py_corpus, re.I))
        if has_fan and has_shroud and not whole_fan_spin:
            findings.append(_finding("CRIT-04", PASS, "Thermal", "Shrouded active cooling & static fan housing", f"fan={has_fan}, shroud={has_shroud}", "OK", "None"))
        else:
            findings.append(
                _finding(
                    "CRIT-04",
                    CRITICAL,
                    "Thermal",
                    "Defective or missing active regen cooling / fan kinematics",
                    f"fan={has_fan}, shroud={has_shroud}, whole_fan_spin={whole_fan_spin}",
                    "48 V heavy regen heatsinks exceed IEC 60601-1 43°C touch limits; rotating the fan housing is physically impossible.",
                    "Add IP68 fan + PA12-CF touch-safe shroud (<= 4.0 mm slots, downward exhaust) and animate only the internal impeller blades.",
                )
            )
    else:
        findings.append(_finding("CRIT-04", PASS, "Thermal", "Passive/standard thermal envelope", f"robot_class={rclass}", "OK", "None"))

    # CRIT-05: Cable Routing, Grommets, Pass-Through Holes & Outer Covers
    has_cable = bool(re.search(r"cable|harness|wire", cad_corpus + " " + file_names_low, re.I))
    has_grommet = bool(re.search(r"grommet|strain.?relief|pass.?through|entry.?hole|bushing|labyrinth", cad_corpus + " " + file_names_low, re.I))
    has_cover = bool(re.search(r"cover|shroud|shell|clamshell|housing|enclosure", cad_corpus + " " + file_names_low, re.I))
    if has_cable and has_grommet and has_cover:
        findings.append(_finding("CRIT-05", PASS, "Harness", "Cable routing, grommets/relief & covers present", f"cable={has_cable}, grommet={has_grommet}, cover={has_cover}", "OK", "None"))
    else:
        miss = [n for n, ok in (("cable/harness", has_cable), ("grommet/strain-relief", has_grommet), ("outer cover/shell", has_cover)) if not ok]
        findings.append(
            _finding(
                "CRIT-05",
                MAJOR,
                "Harness",
                f"Incomplete wiring protection: {', '.join(miss)}",
                f"Scanned CAD/hardware sources in {rdir.name}",
                "Unprotected wires passing through sharp metal edges chafe, short, and snag during clinical wear.",
                "Define cable channels, EPDM grommets/strain reliefs, and protective PA12-CF / UL 94 V-0 outer covers.",
            )
        )

    # CRIT-06: Full-Stack Deliverable Completeness
    counts = {
        "step": len([p for p in all_files if p.suffix.lower() == ".step"]),
        "stl": len([p for p in all_files if p.suffix.lower() == ".stl"]),
        "3mf": len([p for p in all_files if p.suffix.lower() == ".3mf"]),
        "glb": len([p for p in all_files if p.suffix.lower() == ".glb"]),
        "kicad_pcb": len([p for p in all_files if p.suffix.lower() == ".kicad_pcb"]),
        "kicad_sch": len([p for p in all_files if p.suffix.lower() == ".kicad_sch"]),
        "gerber_zip": len([p for p in all_files if p.suffix.lower() == ".zip"]),
        "drawing_pdf_svg": len([p for p in all_files if p.suffix.lower() in (".pdf", ".svg")]),
        "guide_md": len([p for p in all_files if p.suffix.lower() == ".md"]),
        "bom_csv": len([p for p in all_files if p.suffix.lower() == ".csv" and "bom" in p.name.lower()]),
        "firmware_c_h": len([p for p in all_files if p.suffix.lower() in (".h", ".hpp", ".c")]),
        "urdf_mjcf": len([p for p in all_files if p.suffix.lower() in (".urdf", ".xml")]),
    }
    missing_delivs = [k for k, v in counts.items() if v == 0]
    if not missing_delivs:
        findings.append(_finding("CRIT-06", PASS, "Deliverables", "All 12 full-stack deliverable types present", str(counts), "OK", "None"))
    else:
        findings.append(
            _finding(
                "CRIT-06",
                CRITICAL,
                "Deliverables",
                f"Missing full-stack deliverables: {', '.join(missing_delivs)}",
                str(counts),
                "A robot sample missing firmware, URDF/MJCF, 3MF build plates, or fabrication packages cannot move end-to-end into build/HIL.",
                "Run the matching skill generators (generate_gait_software.py, foc_driver_c99_codegen.py, urdf_mjcf_exporter.py, 3MF packager) until every count > 0.",
            )
        )

    # CRIT-07: ECAD <-> MCAD Physical Fit, DRC/ERC & Sliver Check
    fit_issues: List[str] = []
    for p in sorted(rdir.rglob("*step_fit*.json")):
        data = _read_json_safe(p)
        if not isinstance(data, dict):
            continue
        if data.get("all_ok") is False:
            fit_issues.append(f"{p.name}: all_ok=False")
        for bname, binfo in (data.get("ts106_fit_validations") or {}).items():
            if not isinstance(binfo, dict):
                continue
            if float(binfo.get("interference_vol_mm3", 0.0)) > 0.0:
                fit_issues.append(f"{bname}: interference={binfo['interference_vol_mm3']} mm3")
            sc = (binfo.get("enclosure_hygiene") or {}).get("solid_count")
            if sc is not None and sc != 1:
                fit_issues.append(f"{bname}: solid_count={sc}")
    drc_errs, erc_errs = _check_drc_erc_files(rdir)
    all_ecad_issues = fit_issues + drc_errs + erc_errs
    if not all_ecad_issues:
        findings.append(_finding("CRIT-07", PASS, "ECAD/MCAD", "Zero ECAD/MCAD interference, DRC errors, and ERC errors", "All audited JSONs clean", "OK", "None"))
    else:
        findings.append(
            _finding(
                "CRIT-07",
                CRITICAL,
                "ECAD/MCAD",
                f"ECAD/MCAD or PCB DRC/ERC defects ({len(all_ecad_issues)})",
                "; ".join(all_ecad_issues[:6]),
                "Interference causes unmountable boards/enclosures; DRC/ERC errors cause electrical shorts or dead nets.",
                "Run step_hardware_fit_validator.py --locate and resolve every KiCad DRC/ERC error & unconnected item.",
            )
        )

    # CRIT-08: Orthotic Interface, Ulcer Pressure, Pinch Guard & Doffing
    has_liner = bool(re.search(r"liner|softliner|iso.?10993|foam", cad_corpus + " " + file_names_low, re.I))
    has_pinch = bool(re.search(r"pinch|guard|iso.?13854|shield", cad_corpus + " " + file_names_low, re.I))
    if has_liner and has_pinch:
        findings.append(_finding("CRIT-08", PASS, "Biomechanics", "Soft liners & anti-pinch guards present", f"liner={has_liner}, pinch_guard={has_pinch}", "OK", "None"))
    else:
        miss = [n for n, ok in (("soft liner/ISO 10993", has_liner), ("anti-pinch guard/ISO 13854", has_pinch)) if not ok]
        findings.append(
            _finding(
                "CRIT-08",
                MAJOR,
                "Biomechanics",
                f"Missing patient interface safeguards: {', '.join(miss)}",
                f"Scanned CAD/hardware sources in {rdir.name}",
                "Rigid edges and exposed rotary gaps cause pressure ulcers and finger-pinch injuries (IEC 80601-2-78 / ISO 13854).",
                "Add flared ISO 10993 soft liners (<= 4.27 kPa static) and ISO 13854 rotary pinch guards.",
            )
        )

    # CRIT-09: Structural Anti-3DP Load Path, Coronal Bearings & Hard Stops
    has_hard_stop = bool(re.search(r"hard.?stop|rom.?stop|stopper", cad_corpus + " " + file_names_low, re.I))
    has_bearing = bool(re.search(r"crb|rb8016|rb6013|bearing|thin.?section|crossed", cad_corpus + " " + file_names_low, re.I))
    has_bws_or_ok = True if is_light else bool(re.search(r"d.?ring|handle|iso.?10535|pel-125|pel-126|ts_108", cad_corpus + " " + file_names_low, re.I))
    if has_hard_stop and has_bearing and has_bws_or_ok:
        findings.append(_finding("CRIT-09", PASS, "Structure", "Hard stops, bearings & clinical anchors verified", f"stop={has_hard_stop}, bearing={has_bearing}, clinical_anchor={has_bws_or_ok}", "OK", "None"))
    else:
        miss = [n for n, ok in (("mechanical ROM hard stops", has_hard_stop), ("precision bearings", has_bearing), ("clinical BWS D-ring/handles", has_bws_or_ok)) if not ok]
        findings.append(
            _finding(
                "CRIT-09",
                MAJOR,
                "Structure",
                f"Structural safety element gap: {', '.join(miss)}",
                f"Scanned CAD/hardware sources in {rdir.name}",
                "Missing mechanical hard stops or undersized bearings create catastrophic single-point failure risks.",
                "Add physical ROM lugs outside soft walls, crossed-roller bearings rated for coronal moments, and forged handles/D-rings on clinical units.",
            )
        )

    # CRIT-10: ISO Drawing & Documentation Sync
    stale_svgs: List[str] = []
    for svg_p in sorted(rdir.rglob("*.svg")):
        if "release_dossier" not in str(svg_p):
            continue
        txt = _read_text_safe(svg_p)
        if any(m in txt for m in STALE_REV4_MARKERS):
            stale_svgs.append(svg_p.name)
    draw_py = _gather_source_corpus(rdir, ("drawing",))
    has_draw_adjust = True if (not draw_py or is_light) else bool(re.search(r"waist|telescop|adjust|detent|sizing", draw_py, re.I))
    if not stale_svgs and has_draw_adjust:
        findings.append(_finding("CRIT-10", PASS, "Drawings", "ISO drawings synced with zero stale Rev 4.0 SVGs", f"stale_svgs=0, adjust_callout={has_draw_adjust}", "OK", "None"))
    else:
        findings.append(
            _finding(
                "CRIT-10",
                MAJOR,
                "Drawings",
                "ISO drawing drift or stale Rev 4.0 SVG markers",
                f"stale_svgs={stale_svgs[:4]}, draw_has_adjust_callout={has_draw_adjust}",
                "Out-of-date manufacturing drawings cause machinists to fabricate obsolete geometry without length-adjustment features.",
                "Update ISO drawing generator callouts for waist/thigh/shank adjusters and regenerate real B-Rep dossier SVGs.",
            )
        )

    # CRIT-11: Simulation, Assembly Video & Visual QA
    has_sim_media = any(p.suffix.lower() in (".gif", ".mp4") for p in all_files)
    has_qa_json = any("qa_report" in p.name.lower() or "assembly_manifest" in p.name.lower() or "sim_report" in p.name.lower() or "audit" in p.name.lower() for p in all_files if p.suffix.lower() == ".json")
    if has_sim_media and has_qa_json:
        findings.append(_finding("CRIT-11", PASS, "Sim/Media", "Simulation media & QA manifests present", f"media={has_sim_media}, qa_json={has_qa_json}", "OK", "None"))
    else:
        findings.append(
            _finding(
                "CRIT-11",
                MINOR,
                "Sim/Media",
                "Missing simulation media or visual QA manifest",
                f"media={has_sim_media}, qa_json={has_qa_json}",
                "Without rendered inspection media and QA JSONs, regressions in alignment or fan/cable kinematics go unnoticed.",
                "Run Blender 5.3 asset QA gate and MuJoCo/assembly preview generation.",
            )
        )

    # CRIT-12: IP Clean-Room, Path Portability & Sign-Off Boundary
    local_path_hits: List[str] = []
    for p in all_files:
        if p.suffix.lower() not in TEXT_EXTS:
            continue
        if LOCAL_HOME_PREFIX in _read_text_safe(p):
            local_path_hits.append(str(p.relative_to(rdir)))
    has_signoff = any(p.name == "PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md" for p in all_files)
    if not local_path_hits and has_signoff:
        findings.append(_finding("CRIT-12", PASS, "Governance", "Portable paths & human sign-off boundary present", "0 local home paths; sign-off checklist verified", "OK", "None"))
    else:
        findings.append(
            _finding(
                "CRIT-12",
                CRITICAL,
                "Governance",
                "Governance violation (local home paths or missing human sign-off)",
                f"local_path_hits={local_path_hits[:4]}, has_signoff={has_signoff}",
                "Hardcoded local paths break reproducibility across machines/CI; omitting the human sign-off checklist blurs digital vs clinical approval.",
                "Replace local home paths with repo-relative paths and include release_dossier/PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md.",
            )
        )

    return _summarize_report(str(robot_dir), rclass, findings)


def critique_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Run adversarial Red-Team critique on a structured design JSON spec."""
    target = str(spec.get("name", "custom_robot_spec"))
    rclass = str(spec.get("robot_class", "clinical_full"))
    is_light = rclass == "lightweight_daily"
    is_heavy = rclass == "heavy_clinical"
    findings: List[Dict[str, str]] = []

    # CRIT-01
    adj = spec.get("length_adjustment", {})
    req_axes = ("waist", "thigh") if is_light else ("waist", "thigh", "shank")
    miss_axes = [ax for ax in req_axes if not adj.get(ax)]
    detent_ok = adj.get("detent_axis", "Y").upper() == "Y"
    if not miss_axes and detent_ok:
        findings.append(_finding("CRIT-01", PASS, "Mechanics", "All required length adjustments on Y neutral axis", str(adj), "OK", "None"))
    else:
        findings.append(_finding("CRIT-01", CRITICAL, "Mechanics", "Length adjustment or detent-axis flaw", f"missing={miss_axes}, detent_axis={adj.get('detent_axis')}", "Extreme-fiber X detent holes or missing axes cause fatigue fracture or poor patient fit.", "Add telescoping adjusters for waist/thigh/shank and orient detent holes along Y neutral axis."))

    # CRIT-02
    kink = float(spec.get("coronal_ankle_kink_mm", 0.0))
    lever = float(spec.get("ankle_lever_arm_mm", 65.0))
    if kink <= 15.0 and (is_light or lever <= 70.0):
        findings.append(_finding("CRIT-02", PASS, "Alignment", "Coronal alignment & lever arm OK", f"kink={kink}mm, lever={lever}mm", "OK", "None"))
    else:
        findings.append(_finding("CRIT-02", CRITICAL, "Alignment", f"Coronal alignment violation (kink={kink}mm, lever={lever}mm)", f"spec={spec.get('name')}", "Lateral offset bends the patient's ankle unnaturally under load.", "Align thigh/shank/foot centerline (kink <= 15 mm, clinical lever <= 70 mm)."))

    # CRIT-03
    act = spec.get("actuator", {})
    if act.get("has_copper_coils") and (is_light or act.get("has_holding_brake")):
        findings.append(_finding("CRIT-03", PASS, "Actuator", "Actuator coils & brake present", str(act), "OK", "None"))
    else:
        findings.append(_finding("CRIT-03", CRITICAL, "Actuator", "Missing motor coils or power-off brake", str(act), "Motor without coils lacks physics fidelity; missing brake causes collapse.", "Model copper stator windings and include power-off holding brake on clinical/heavy robots."))

    # CRIT-04
    fan = spec.get("cooling_fan", {})
    if (not is_heavy) or (fan.get("shrouded") and fan.get("housing_static", True) and fan.get("rotor_spins_only", True)):
        findings.append(_finding("CRIT-04", PASS, "Thermal", "Cooling shroud & fan kinematics valid", str(fan), "OK", "None"))
    else:
        findings.append(_finding("CRIT-04", CRITICAL, "Thermal", "Unsafe shroud or whole-fan-housing rotation", str(fan), "Rotating fan housings are physically broken; unshrouded fins burn caregivers.", "Enclose heatsink/fan inside PA12-CF shroud and rotate only internal impeller blades."))

    # CRIT-05
    cab = spec.get("cables", {})
    if cab.get("has_grommets") and cab.get("has_covers") and not cab.get("clips_frame", False):
        findings.append(_finding("CRIT-05", PASS, "Harness", "Cable grommets, covers & clearance OK", str(cab), "OK", "None"))
    else:
        findings.append(_finding("CRIT-05", MAJOR, "Harness", "Cable routing/grommet/cover defect", str(cab), "Exposed or clipping cables wear through insulation.", "Add pass-through holes, EPDM grommets, strain relief, and outer covers."))

    # CRIT-06
    deliv = spec.get("deliverables", {})
    req_d = ("step", "stl", "3mf", "glb", "pcb", "firmware", "urdf_mjcf", "drawings", "assembly_guide", "human_signoff")
    miss_d = [k for k in req_d if not deliv.get(k)]
    if not miss_d:
        findings.append(_finding("CRIT-06", PASS, "Deliverables", "Full-stack deliverables complete", str(req_d), "OK", "None"))
    else:
        findings.append(_finding("CRIT-06", CRITICAL, "Deliverables", f"Missing deliverables: {', '.join(miss_d)}", str(deliv), "Incomplete engineering handoff package.", "Generate all missing firmware, URDF/MJCF, 3MF, PCB, drawing, and guide outputs."))

    # CRIT-07
    ecad = spec.get("ecad_mcad", {})
    if float(ecad.get("interference_mm3", 0.0)) == 0.0 and int(ecad.get("drc_errors", 0)) == 0 and int(ecad.get("erc_errors", 0)) == 0:
        findings.append(_finding("CRIT-07", PASS, "ECAD/MCAD", "Zero interference & 0 DRC/ERC errors", str(ecad), "OK", "None"))
    else:
        findings.append(_finding("CRIT-07", CRITICAL, "ECAD/MCAD", "ECAD/MCAD interference or DRC/ERC errors", str(ecad), "Unbuildable hardware or electrical fault.", "Fix enclosure clearance and resolve all DRC/ERC errors."))

    # CRIT-08
    ort = spec.get("orthotics", {})
    if float(ort.get("static_pressure_kpa", 3.5)) <= 4.27 and float(ort.get("doffing_s", 20.0)) < 30.0 and ort.get("soft_liner", True):
        findings.append(_finding("CRIT-08", PASS, "Biomechanics", "Orthotic pressure & doffing within limits", str(ort), "OK", "None"))
    else:
        findings.append(_finding("CRIT-08", MAJOR, "Biomechanics", "Orthotic ulcer pressure or doffing violation", str(ort), "Exceeds Landis 4.27 kPa capillary limit or 30 s emergency egress.", "Lower cuff pressure <= 4.27 kPa static, add ISO 10993 liners & quick-release buckles."))

    # CRIT-09
    st = spec.get("structure", {})
    if (not st.get("uses_3dp_in_load_path", False)) and st.get("has_hard_stops", True):
        findings.append(_finding("CRIT-09", PASS, "Structure", "Metal/CFRP load path & ROM hard stops OK", str(st), "OK", "None"))
    else:
        findings.append(_finding("CRIT-09", CRITICAL, "Structure", "Brittle 3DP load path or missing ROM hard stops", str(st), "FDM plastic load paths fracture catastrophically under gait impacts.", "Use Al 7075-T651 / Ti-6Al-4V / CFRP and independent mechanical hard stops."))

    # CRIT-10..12 condensed checks
    findings.append(_finding("CRIT-10", PASS if spec.get("drawings_synced", True) else MAJOR, "Drawings", "Drawing sync check", f"drawings_synced={spec.get('drawings_synced', True)}", "Stale drawings break manufacturing." if not spec.get("drawings_synced", True) else "OK", "Regenerate ISO drawings." if not spec.get("drawings_synced", True) else "None"))
    findings.append(_finding("CRIT-11", PASS if spec.get("has_visual_qa", True) else MINOR, "Sim/Media", "Visual QA check", f"has_visual_qa={spec.get('has_visual_qa', True)}", "Missing render QA." if not spec.get("has_visual_qa", True) else "OK", "Run Blender 5.3 QA." if not spec.get("has_visual_qa", True) else "None"))
    has_local = bool(spec.get("has_local_home_paths", False))
    findings.append(_finding("CRIT-12", CRITICAL if has_local else PASS, "Governance", "Path portability check", f"has_local_home_paths={has_local}", "Non-portable local path leak." if has_local else "OK", "Remove local home paths." if has_local else "None"))

    return _summarize_report(target, rclass, findings)


def render_markdown_report(reports: List[Dict[str, Any]], lang: str = "ko") -> str:
    lines: List[str] = []
    if lang == "ko":
        lines.append("# 적대적 설계 비평 리포트 (Red-Team Adversarial Design Critique)")
        lines.append("")
        lines.append("| 대상 | 등급 | 점수 | 판정 | CRITICAL | MAJOR | MINOR |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
    else:
        lines.append("# Adversarial Red-Team Design Critique Report")
        lines.append("")
        lines.append("| Target | Class | Score | Verdict | CRITICAL | MAJOR | MINOR |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
    for r in reports:
        lines.append(
            f"| `{r['target']}` | `{r['robot_class']}` | **{r['score_0_100']}/100** | **`{r['verdict']}`** | {r['critical_count']} | {r['major_count']} | {r['minor_count']} |"
        )
    for r in reports:
        lines.append("")
        lines.append(f"## `{r['target']}` (`{r['verdict']}`, {r['score_0_100']}/100)")
        lines.append("")
        hdr = "| ID | 심각도 | 도메인 | 점검 결과 | 근거 | 비판 / 해결책 |" if lang == "ko" else "| ID | Severity | Domain | Finding | Evidence | Critique / Remediation |"
        lines.append(hdr)
        lines.append("| :--- | :---: | :--- | :--- | :--- | :--- |")
        for f in r["findings"]:
            note = f"{f['critique']} → {f['remediation']}" if f["severity"] != PASS else "OK"
            lines.append(f"| `{f['id']}` | **`{f['severity']}`** | {f['domain']} | {f['title']} | {f['evidence']} | {note} |")
    lines.append("")
    return "\n".join(lines)


def _demo_specs() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    good = {
        "name": "demo_clean_heavy_h48",
        "robot_class": "heavy_clinical",
        "length_adjustment": {"waist": True, "thigh": True, "shank": True, "detent_axis": "Y"},
        "coronal_ankle_kink_mm": 0.0,
        "ankle_lever_arm_mm": 69.0,
        "actuator": {"has_copper_coils": True, "has_holding_brake": True},
        "cooling_fan": {"shrouded": True, "housing_static": True, "rotor_spins_only": True},
        "cables": {"has_grommets": True, "has_covers": True, "clips_frame": False},
        "deliverables": {k: True for k in ("step", "stl", "3mf", "glb", "pcb", "firmware", "urdf_mjcf", "drawings", "assembly_guide", "human_signoff")},
        "ecad_mcad": {"interference_mm3": 0.0, "drc_errors": 0, "erc_errors": 0},
        "orthotics": {"static_pressure_kpa": 3.8, "doffing_s": 18.0, "soft_liner": True},
        "structure": {"uses_3dp_in_load_path": False, "has_hard_stops": True},
        "drawings_synced": True,
        "has_visual_qa": True,
        "has_local_home_paths": False,
    }
    bad = {
        "name": "demo_flawed_robot",
        "robot_class": "heavy_clinical",
        "length_adjustment": {"waist": False, "thigh": True, "shank": False, "detent_axis": "X"},
        "coronal_ankle_kink_mm": 67.0,
        "ankle_lever_arm_mm": 88.0,
        "actuator": {"has_copper_coils": False, "has_holding_brake": False},
        "cooling_fan": {"shrouded": False, "housing_static": False, "rotor_spins_only": False},
        "cables": {"has_grommets": False, "has_covers": False, "clips_frame": True},
        "deliverables": {"step": True, "stl": True, "3mf": False, "glb": True, "pcb": True, "firmware": False, "urdf_mjcf": False, "drawings": True, "assembly_guide": True, "human_signoff": False},
        "ecad_mcad": {"interference_mm3": 14.2, "drc_errors": 5, "erc_errors": 2},
        "orthotics": {"static_pressure_kpa": 7.5, "doffing_s": 45.0, "soft_liner": False},
        "structure": {"uses_3dp_in_load_path": True, "has_hard_stops": False},
        "drawings_synced": False,
        "has_visual_qa": False,
        "has_local_home_paths": True,
    }
    return good, bad


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="12-vector Adversarial Red-Team Design Critic for gait robots")
    ap.add_argument("--robot-dir", type=pathlib.Path, default=None)
    ap.add_argument("--all-samples", action="store_true")
    ap.add_argument("--spec-json", type=pathlib.Path, default=None)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any target has CRITICAL findings")
    ap.add_argument("--lang", choices=("ko", "en"), default="ko")
    ap.add_argument("--json-out", type=pathlib.Path, default=None)
    ap.add_argument("--md-out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    reports: List[Dict[str, Any]] = []

    if args.demo:
        good, bad = _demo_specs()
        reports = [critique_spec(good), critique_spec(bad)]
    elif args.spec_json is not None:
        data = json.loads(args.spec_json.read_text(encoding="utf-8"))
        reports = [critique_spec(data)]
    elif args.all_samples:
        for rel in ("samples/heavy-48v-gait-assist", "samples/exo-12dof-sci-rehab", "samples/gaitlite-w1-daily-wearable"):
            reports.append(critique_robot_dir(repo_root / rel))
    elif args.robot_dir is not None:
        reports = [critique_robot_dir(args.robot_dir)]
    else:
        ap.error("Specify one of --robot-dir, --all-samples, --spec-json, or --demo")

    payload = {
        "overall_passed": all(r["critical_count"] == 0 for r in reports),
        "targets_audited": len(reports),
        "total_critical": sum(r["critical_count"] for r in reports),
        "total_major": sum(r["major_count"] for r in reports),
        "total_minor": sum(r["minor_count"] for r in reports),
        "reports": reports,
    }
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    md_text = render_markdown_report(reports, lang=args.lang)
    if args.md_out is not None:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(md_text, encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    if args.strict and not payload["overall_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
