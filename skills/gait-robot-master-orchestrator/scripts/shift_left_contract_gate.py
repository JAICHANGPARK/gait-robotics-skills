#!/usr/bin/env python3
"""Shift-Left Cross-Domain Contract Gate (`SL-1` .. `SL-14`).

Pure Python 3 standard library only (zero third-party imports).
Designed to run in < 3 s at Design-Time, Git pre-commit, and CI fail-fast stage.

Gates:
  SL-1  CAD <-> eBOM <-> 3DP SSOT Parity (exact 23.00:1 Wolfrom, 6x M6, Rev 6.3 safety solids)
  SL-2  Firmware <-> PCB Physical Port & 7/7 Post-Route DRC Gate (err=0, unc=0)
  SL-3  PCB Keepout (2xMOPP / RF) Pad Clearance Gate across all 7 production .kicad_pcb files
  SL-4  Clinical Safety Constants SSOT (C99 header <-> MuJoCo simulator cuff limits <= 4.27 kPa)
  SL-5  Zero-Heap C99 Firmware Headers Compile Gate (`cc -std=c99 -Wall -Wextra -Werror`)
  SL-6  Clean-Room Originality & IP Hygiene Gate (0 competitor / trademark violations)
  SL-7  Portable Paths Gate (0 hardcoded local home or temp-folder paths in tracked files)
  SL-8  Markdown Documentation Link Integrity Gate (0 broken relative links)
  SL-9  Skill Python AST Bug Hygiene Gate (SyntaxWarning, dup def/dict key, mutable default, bare except, undef name)
  SL-10 Biomechanical Gait Motion Quality Gate (6/6 profiles: slip, ROM, pop, C1 loop, counter-rot, VOR head, arm lag)
  SL-11 Part -> Module -> Full-Assembly Parity (ECAD<->MCAD sizes/pitch, MAT-01..09, 0 OCCT collisions, real KiCad harnesses)
  SL-12 Fastener Stack-Up, Geomet Anti-Corrosion, Plastic Cuff & 1:1 Nut/Dowel Hardware Parity
  SL-13 Back-EMF, Power-Stage Voltage Derating, HV DC Fuse Breaking Rating, PTC Protection & TitanStride-H48 Parity
  SL-14 10/10 Gerber/ZIP IPC-D-356A, 0.000 mm2 Outside Silkscreen, 100% Mapped Ordering BOMs & ECAD<->MCAD STEP Fit

Usage:
  uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py
  uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py --json-out out.json
"""
from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import importlib.util
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import time
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

PRODUCTION_PCBS: Tuple[str, ...] = (
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb",
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb",
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb",
)

MANDATORY_REV63_SOLIDS: Tuple[Tuple[str, str, str], ...] = (
    ("QDD_225B_Manual_Brake_Release_Cam", "asm200_qdd_joint_actuator.py", "QDD_225B_Manual_Brake_Release_Cam"),
    ("PEL_127_IP54_Baffle_ePTFE_Vent_L", "asm100_pelvis_chassis_shell.py", "PEL_127_IP54_Baffle_ePTFE_Vent_{side}"),
    ("PEL_127_IP54_Baffle_ePTFE_Vent_R", "asm100_pelvis_chassis_shell.py", "PEL_127_IP54_Baffle_ePTFE_Vent_{side}"),
    ("PEL_128_Battery_Lumbar_Thermal_Barrier", "asm100_pelvis_chassis_shell.py", "PEL_128_Battery_Lumbar_Thermal_Barrier"),
    ("PEL_129_Battery_Rear_Relief_Vent", "asm100_pelvis_chassis_shell.py", "PEL_129_Battery_Rear_Relief_Vent"),
    ("THG_313_Cuff_FSR_Buckle_Sensor", "asm300_thigh_telescoping_module.py", "THG_313_Cuff_FSR_Buckle_Sensor"),
    ("SHK_411_Cuff_FSR_Buckle_Sensor", "asm400_shank_telescoping_module.py", "SHK_411_Cuff_FSR_Buckle_Sensor"),
    ("FT_512_HeelCup_Seated_FSR", "asm500_afo_shoe_adjuster_module.py", "FT_512_HeelCup_Seated_FSR"),
    ("FT_504B_Overload_Stop_HEEL", "asm500_afo_shoe_adjuster_module.py", "FT_504B_Overload_Stop_{nm}"),
    ("FT_504B_Overload_Stop_MET1", "asm500_afo_shoe_adjuster_module.py", "FT_504B_Overload_Stop_{nm}"),
    ("FT_504B_Overload_Stop_MET5", "asm500_afo_shoe_adjuster_module.py", "FT_504B_Overload_Stop_{nm}"),
    ("FT_504B_Overload_Stop_TOE", "asm500_afo_shoe_adjuster_module.py", "FT_504B_Overload_Stop_{nm}"),
)

LANDIS_CAPILLARY_LIMIT_KPA = 4.27  # 32 mmHg
COPPER_LAYER_NAMES = {"F.Cu", "B.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu"}
BINARY_EXTS = {
    ".png", ".gif", ".jpg", ".jpeg", ".webp", ".pdf", ".stl", ".step", ".bin", ".zip", ".3mf", ".glb", ".mp4", ".wav",
}


def _extract_balanced_blocks(text: str, prefix: str) -> List[str]:
    """Extract top-level balanced S-expression blocks starting with `prefix`."""
    blocks: List[str] = []
    idx = 0
    n = len(text)
    while True:
        pos = text.find(prefix, idx)
        if pos == -1:
            break
        # Ensure prefix starts at token boundary (preceded by whitespace or '(')
        if pos > 0 and text[pos - 1] not in (" ", "\t", "\n", "\r", "("):
            idx = pos + len(prefix)
            continue
        depth = 0
        in_str = False
        j = pos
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
                        blocks.append(text[pos : j + 1])
                        idx = j + 1
                        break
            j += 1
        else:
            break
    return blocks


def _expand_copper_layers(raw_tokens: Sequence[str], board_copper_layers: Sequence[str]) -> set[str]:
    out: set[str] = set()
    for tok in raw_tokens:
        t = tok.strip('"')
        if t == "*.Cu":
            out.update(board_copper_layers)
        elif t == "F&B.Cu":
            out.update({"F.Cu", "B.Cu"})
        elif t in COPPER_LAYER_NAMES:
            out.add(t)
    return out


def _point_in_polygon(px: float, py: float, poly: Sequence[Tuple[float, float]]) -> bool:
    """Standard ray-casting point-in-polygon check (handles circular/ring keepouts accurately)."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def find_keepout_pad_violations(pcb_text: str, pcb_label: str = "<pcb>") -> List[str]:
    """Pure-Python KiCad `.kicad_pcb` checker for copper pads inside track-prohibited keepouts."""
    # Board copper layers present
    board_copper = sorted(set(re.findall(r'"((?:F|B|In\d+)\.Cu)"', pcb_text)) & COPPER_LAYER_NAMES)
    if not board_copper:
        board_copper = ["F.Cu", "B.Cu"]

    # Extract keepout zones where tracks are not_allowed
    keepouts: List[Tuple[float, float, float, float, List[Tuple[float, float]], set[str]]] = []
    for zb in _extract_balanced_blocks(pcb_text, "(zone"):
        ko_match = re.search(r"\(keepout\b[\s\S]*?\(tracks\s+not_allowed\)", zb)
        if not ko_match:
            continue
        lay_m = re.search(r"\(layers?\s+([^)]+)\)", zb)
        k_layers = _expand_copper_layers(lay_m.group(1).split() if lay_m else ["*.Cu"], board_copper)
        poly_blocks = _extract_balanced_blocks(zb, "(polygon")
        if not poly_blocks:
            continue
        pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\)", poly_blocks[0])]
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        keepouts.append((min(xs), min(ys), max(xs), max(ys), pts, k_layers))

    if not keepouts:
        return []

    violations: List[str] = []
    for fb in _extract_balanced_blocks(pcb_text, "(footprint "):
        # Reference
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', fb)
        if not ref_m:
            ref_m = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', fb)
        ref = ref_m.group(1) if ref_m else "?"

        # Footprint top-level (at fx fy [frot]) before first (pad
        head = fb.split("(pad ", 1)[0]
        at_m = re.search(r"\n\s*\(at\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)(?:\s+(-?\d+(?:\.\d+)?))?\)", head)
        if not at_m:
            at_m = re.search(r"\(at\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)(?:\s+(-?\d+(?:\.\d+)?))?\)", head)
        if not at_m:
            continue
        fx = float(at_m.group(1))
        fy = float(at_m.group(2))
        frot_deg = float(at_m.group(3)) if at_m.group(3) else 0.0
        rad = math.radians(frot_deg)
        c, s = math.cos(rad), math.sin(rad)

        for pb in _extract_balanced_blocks(fb, "(pad "):
            pm = re.match(r'\(pad\s+"?([^"\s)]+)"?\s+(smd|thru_hole|np_thru_hole|connect)\s+', pb)
            if not pm or pm.group(2) == "np_thru_hole":
                continue
            pad_num = pm.group(1)
            pat_m = re.search(r"\(at\s+(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)", pb)
            if not pat_m:
                continue
            px, py = float(pat_m.group(1)), float(pat_m.group(2))
            # KiCad board coords are Y-down; positive footprint angle rotates CCW in screen coords
            wx = fx + px * c + py * s
            wy = fy - px * s + py * c

            play_m = re.search(r"\(layers\s+([^)]+)\)", pb)
            if not play_m:
                continue
            p_layers = _expand_copper_layers(play_m.group(1).split(), board_copper)
            if not p_layers:
                continue

            for x0, y0, x1, y1, pts, k_layers in keepouts:
                if not (p_layers & k_layers):
                    continue
                if x0 < wx < x1 and y0 < wy < y1 and _point_in_polygon(wx, wy, pts):
                    violations.append(
                        f"{pcb_label}: {ref}.{pad_num} ({wx:.2f},{wy:.2f}) inside keepout ({x0:.1f},{y0:.1f})-({x1:.1f},{y1:.1f})"
                    )
    return violations


def _check_sl1_cad_ebom_3dp(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    asm_dir = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
    asm200_p = asm_dir / "asm200_qdd_joint_actuator.py"
    bom_p = repo_root / "skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py"
    manifest_p = repo_root / "samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts/PRINT_3DP_MANIFEST.json"

    if not asm200_p.exists() or not bom_p.exists() or not manifest_p.exists():
        return {"passed": False, "errors": ["Missing asm200, mechanical_assembly_bom_cad.py, or PRINT_3DP_MANIFEST.json"]}

    asm200_txt = asm200_p.read_text(encoding="utf-8")
    m1 = re.search(r"Z_S1,\s*Z_P1,\s*Z_R1\s*=\s*(\d+),\s*(\d+),\s*(\d+)", asm200_txt)
    m2 = re.search(r"Z_P,\s*Z_R\s*=\s*(\d+),\s*(\d+)", asm200_txt)
    ratio = None
    if not (m1 and m2):
        errors.append("Could not parse Wolfrom gear tooth constants in asm200_qdd_joint_actuator.py")
    else:
        zs1, zp1, zr1 = (int(m1.group(i)) for i in (1, 2, 3))
        zp2, zr2 = (int(m2.group(i)) for i in (1, 2))
        denom = 1.0 - (zr1 * zp2) / (zr2 * zp1)
        if abs(denom) < 1e-9:
            errors.append("Wolfrom denominator is zero")
        else:
            ratio = (1.0 + zr1 / zs1) / denom
            if abs(ratio - 23.0) >= 1e-6:
                errors.append(f"Wolfrom gear ratio drift: expected 23.00:1, got {ratio:.6f}:1")

    if "FST_Q01_M6_Output_" not in asm200_txt:
        errors.append("asm200 missing FST_Q01_M6_Output_ bolts")

    bom_txt = bom_p.read_text(encoding="utf-8")
    for token in ("23.0:1", "QDD-225B", "PEL-127", "PEL-128", "PEL-129", "M6×25 Gr 12.9"):
        if token not in bom_txt:
            errors.append(f"mechanical_assembly_bom_cad.py missing SSOT token: {token}")

    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    exported = int(manifest.get("exported_stl_files", 0))
    watertight = int(manifest.get("watertight_count", 0))
    fits = int(manifest.get("fits_250mm_count", 0))
    if not (exported > 0 and watertight == exported and fits == exported):
        errors.append(f"3DP manifest integrity mismatch: exported={exported}, watertight={watertight}, fits_250mm={fits}")

    manifest_part_names = {
        str(p.get("part_name", "")) if isinstance(p, dict) else str(p)
        for p in manifest.get("parts", [])
    }
    manifest_raw = manifest_p.read_text(encoding="utf-8")
    for solid_name, asm_file, asm_pat in MANDATORY_REV63_SOLIDS:
        asm_p = asm_dir / asm_file
        asm_txt = asm_p.read_text(encoding="utf-8") if asm_p.exists() else ""
        if not asm_p.exists() or (solid_name not in asm_txt and asm_pat not in asm_txt):
            errors.append(f"Missing solid '{solid_name}' (or '{asm_pat}') in {asm_file}")
        if solid_name not in manifest_part_names and solid_name not in manifest_raw:
            errors.append(f"Missing solid '{solid_name}' in PRINT_3DP_MANIFEST.json")

    return {
        "passed": not errors,
        "wolfrom_ratio": round(ratio, 4) if ratio is not None else None,
        "exported_stls": exported,
        "mandatory_solids_checked": len(MANDATORY_REV63_SOLIDS),
        "errors": errors,
    }


def _check_sl2_firmware_pcb_drc(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    fw_pcb_pairs = (
        (
            "samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h",
            "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb",
            "J_CUFF_FIT",
        ),
        (
            "samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h",
            "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb",
            "J_HEEL_CUP",
        ),
    )
    for fw_rel, pcb_rel, port_ref in fw_pcb_pairs:
        fw_p = repo_root / fw_rel
        pcb_p = repo_root / pcb_rel
        if not fw_p.exists():
            errors.append(f"Missing firmware header: {fw_rel}")
            continue
        if not pcb_p.exists():
            errors.append(f"Missing PCB file: {pcb_rel}")
            continue
        if f'"{port_ref}"' not in pcb_p.read_text(encoding="utf-8", errors="ignore"):
            errors.append(f"Firmware {fw_rel} requires physical port {port_ref}, missing in {pcb_rel}")

    manifest_p = repo_root / "samples/pcb_kicad_drc_manifest.json"
    manifest_by_pcb: Dict[str, Dict[str, Any]] = {}
    if not manifest_p.exists():
        errors.append("Missing DRC freshness manifest: samples/pcb_kicad_drc_manifest.json")
    else:
        manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
        for entry in manifest.get("boards", []):
            if entry.get("pcb_rel"):
                manifest_by_pcb[str(entry["pcb_rel"])] = entry

    def _sha256(p: pathlib.Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    drc_checked = 0
    for pcb_rel in PRODUCTION_PCBS:
        pcb_p = repo_root / pcb_rel
        drc_p = repo_root / pcb_rel.replace(".kicad_pcb", "_drc.json")
        if not drc_p.exists():
            errors.append(f"Missing DRC report: {drc_p.relative_to(repo_root)}")
            continue
        drc = json.loads(drc_p.read_text(encoding="utf-8"))
        errs = sum(1 for v in drc.get("violations", []) if v.get("severity") == "error")
        unc = len(drc.get("unconnected_items", []))
        drc_checked += 1
        if errs != 0 or unc != 0:
            errors.append(f"DRC gate failed ({drc_p.name}): err={errs}, unc={unc}")
        entry = manifest_by_pcb.get(pcb_rel)
        if not entry:
            errors.append(f"Missing DRC manifest entry for {pcb_rel}")
            continue
        if pcb_p.exists() and entry.get("pcb_sha256") != _sha256(pcb_p):
            errors.append(f"Stale DRC report for {pcb_rel} — re-run kicad-cli pcb drc")
        pro_p = pcb_p.with_suffix(".kicad_pro")
        if pro_p.exists() and entry.get("pro_sha256") != _sha256(pro_p):
            errors.append(f"Stale DRC report (.kicad_pro changed) for {pcb_rel} — re-run kicad-cli pcb drc")
        dru_p = pcb_p.with_suffix(".kicad_dru")
        if dru_p.exists() and entry.get("dru_sha256") != _sha256(dru_p):
            errors.append(f"Stale DRC report (.kicad_dru changed) for {pcb_rel} — re-run kicad-cli pcb drc")
        if entry.get("drc_sha256") != _sha256(drc_p):
            errors.append(f"Stale DRC report hash mismatch for {drc_p.name} — re-run kicad-cli pcb drc")

    return {"passed": not errors, "drc_reports_checked": drc_checked, "errors": errors}


def _check_sl3_keepout_clearance(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    for pcb_rel in PRODUCTION_PCBS:
        pcb_p = repo_root / pcb_rel
        if not pcb_p.exists():
            errors.append(f"Missing PCB file: {pcb_rel}")
            continue
        v = find_keepout_pad_violations(pcb_p.read_text(encoding="utf-8", errors="ignore"), pcb_p.name)
        errors.extend(v)
    return {"passed": not errors, "pcbs_checked": len(PRODUCTION_PCBS), "errors": errors}


def _check_sl4_safety_constants_ssot(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    c_p = repo_root / "samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h"
    py_p = repo_root / "skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_slip_interlock.py"
    if not c_p.exists() or not py_p.exists():
        return {"passed": False, "errors": ["Missing cuff interlock C99 header or MuJoCo render script"]}

    c_txt = c_p.read_text(encoding="utf-8")
    py_txt = py_p.read_text(encoding="utf-8")

    expected = {
        "CUFF_FSR_MIN_KPA": 2.5,
        "CUFF_FSR_STATIC_MAX_KPA": 4.2,
        "CUFF_FSR_MAX_KPA": 25.0,
        "CUFF_STATIC_RELIEF_S": 1800.0,
    }
    parsed: Dict[str, float] = {}
    for name, exp_val in expected.items():
        mc = re.search(rf"#define\s+{name}\s+(\d+(?:\.\d+)?)f?", c_txt)
        mp = re.search(rf"^{name}\s*=\s*(\d+(?:\.\d+)?)", py_txt, re.M)
        if not mc:
            errors.append(f"C99 header missing #define {name}")
            continue
        if not mp:
            errors.append(f"Python simulator missing {name}")
            continue
        cv, pv = float(mc.group(1)), float(mp.group(1))
        parsed[name] = cv
        if abs(cv - exp_val) > 1e-6:
            errors.append(f"C99 {name}={cv} != expected {exp_val}")
        if abs(cv - pv) > 1e-6:
            errors.append(f"Mismatch {name}: C99={cv} vs Python={pv}")

    static_max = parsed.get("CUFF_FSR_STATIC_MAX_KPA", 999.0)
    if static_max > LANDIS_CAPILLARY_LIMIT_KPA:
        errors.append(f"CUFF_FSR_STATIC_MAX_KPA ({static_max} kPa) exceeds Landis 32 mmHg ({LANDIS_CAPILLARY_LIMIT_KPA} kPa)")

    return {"passed": not errors, "constants": parsed, "errors": errors}


def _check_sl5_c99_headers(repo_root: pathlib.Path) -> Dict[str, Any]:
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    headers = sorted(repo_root.glob("samples/*/software/*.h"))
    if not cc:
        return {"passed": True, "skipped": True, "compiler": None, "headers_checked": 0, "errors": []}
    if len(headers) < 4:
        return {"passed": False, "compiler": cc, "headers_checked": len(headers), "errors": [f"Expected >=4 C99 headers, found {len(headers)}"]}

    errors: List[str] = []
    for hp in headers:
        src = f'#include "{hp.as_posix()}"\nint main(void) {{ return 0; }}\n'
        proc = subprocess.run(
            [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-x", "c", "-fsyntax-only", "-"],
            input=src,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            errors.append(f"C99 compile failed ({hp.relative_to(repo_root)}): {proc.stderr.strip()[:240]}")
    return {"passed": not errors, "compiler": pathlib.Path(cc).name, "headers_checked": len(headers), "errors": errors}


def _check_sl6_ip_cleanroom(repo_root: pathlib.Path) -> Dict[str, Any]:
    mod_p = repo_root / "skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py"
    if not mod_p.exists():
        return {"passed": False, "errors": ["Missing ip_cleanroom_auditor.py"]}
    spec = importlib.util.spec_from_file_location("ip_cleanroom_auditor", mod_p)
    if spec is None or spec.loader is None:
        return {"passed": False, "errors": ["Failed to load ip_cleanroom_auditor.py"]}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    findings, scanned = mod.scan_repo(repo_root)
    policy_issues = mod.check_cleanroom_policies(repo_root)
    all_issues = list(findings) + list(policy_issues)
    errs = [f"{i.get('category')}: {i.get('path')}:{i.get('line')} ({i.get('term')})" for i in all_issues[:12]]
    return {"passed": len(all_issues) == 0, "files_scanned": scanned, "violations": len(all_issues), "errors": errs}


def _list_repo_files(repo_root: pathlib.Path) -> List[pathlib.Path]:
    if (repo_root / ".git").exists() and shutil.which("git"):
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return [repo_root / line for line in proc.stdout.splitlines() if line.strip()]
    return sorted(
        p for p in repo_root.rglob("*")
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts and ".venv" not in p.parts
    )


def _check_sl7_portable_paths(repo_root: pathlib.Path) -> Dict[str, Any]:
    forbidden_home = "/" + "Users" + "/"
    forbidden_tmp = "/" + "var" + "/" + "folders" + "/"
    errors: List[str] = []
    scanned = 0
    for fp in _list_repo_files(repo_root):
        if not fp.is_file():
            continue
        rel = fp.relative_to(repo_root).as_posix()
        if rel == ".github/workflows/ci.yml" or rel.startswith("samples/_archive/"):
            continue
        if fp.suffix.lower() in BINARY_EXTS:
            continue
        try:
            content = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanned += 1
        if forbidden_home in content:
            errors.append(f"Hardcoded local home path in {rel}")
        if forbidden_tmp in content:
            errors.append(f"Hardcoded local temp path in {rel}")
    return {"passed": not errors, "files_scanned": scanned, "errors": errors[:20]}


def _check_sl8_markdown_links(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    checked = 0
    for fp in _list_repo_files(repo_root):
        if not fp.is_file() or fp.suffix.lower() != ".md":
            continue
        rel = fp.relative_to(repo_root).as_posix()
        if rel.startswith("samples/_archive/"):
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", txt):
            href = m.group(1).strip()
            if href.startswith(("http://", "https://", "#", "mailto:", "file://")):
                continue
            part = href.split("#")[0]
            if not part:
                continue
            checked += 1
            if not (fp.parent / part).resolve().exists():
                errors.append(f"Broken link: {rel} -> {href}")
    return {"passed": not errors, "links_checked": checked, "errors": errors[:20]}


def _collect_assigned_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, ast.arg):
            names.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.Import):
            for a in n.names:
                names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                if a.name != "*":
                    names.add(a.asname or a.name)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            names.add(n.name)
    return names


def scan_python_ast_hygiene(src: str, rel_label: str = "<string>") -> List[str]:
    """Static AST bug detector across skill Python modules (pure stdlib)."""
    issues: List[str] = []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", SyntaxWarning)
            compile(src, rel_label, "exec")
    except (SyntaxWarning, SyntaxError) as exc:
        issues.append(f"SYNTAX {rel_label}: {exc}")
        return issues

    tree = ast.parse(src, filename=rel_label)
    seen_defs: Dict[str, int] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name in seen_defs:
                issues.append(f"DUPLICATE_DEF {rel_label}:{node.lineno} '{node.name}' (first at L{seen_defs[node.name]})")
            seen_defs[node.name] = node.lineno

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x is not None]:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    issues.append(f"MUTABLE_DEFAULT {rel_label}:{node.lineno} in {node.name}()")
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(f"BARE_EXCEPT {rel_label}:{node.lineno}")
        elif isinstance(node, ast.Dict):
            seen_keys = set()
            for k in node.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, (str, int, float)):
                    if k.value in seen_keys:
                        issues.append(f"DUP_DICT_KEY {rel_label}:{k.lineno} key={k.value!r}")
                    seen_keys.add(k.value)

    has_star_import = any(
        isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names)
        for n in ast.walk(tree)
    )
    if not has_star_import:
        builtin_names = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__package__", "__spec__", "__annotations__"}
        all_defined = _collect_assigned_names(tree) | builtin_names
        for n in ast.walk(tree):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in all_defined:
                issues.append(f"UNDEF_NAME {rel_label}:{n.lineno} '{n.id}'")
    return issues


def _check_sl9_skill_ast_hygiene(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    scanned = 0
    for pf in sorted((repo_root / "skills").rglob("*.py")):
        if "__pycache__" in pf.parts or ".venv" in pf.parts:
            continue
        scanned += 1
        rel = pf.relative_to(repo_root).as_posix()
        errors.extend(scan_python_ast_hygiene(pf.read_text(encoding="utf-8"), rel))
    return {"passed": not errors, "files_scanned": scanned, "errors": errors[:25]}


def _check_sl10_biomechanical_gait(repo_root: pathlib.Path) -> Dict[str, Any]:
    mod_p = repo_root / "skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py"
    if not mod_p.exists():
        return {"passed": False, "errors": ["Missing biomechanical_gait_motion_engine.py"]}
    spec = importlib.util.spec_from_file_location("biomechanical_gait_motion_engine", mod_p)
    if spec is None or spec.loader is None:
        return {"passed": False, "errors": ["Failed to load biomechanical_gait_motion_engine.py"]}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    errors: List[str] = []
    passed_cnt = 0
    profiles = sorted(mod.GAIT_BIOMECHANICAL_PROFILES)
    for pname in profiles:
        rep = mod.audit_gait_motion_quality(mod.synthesize_hybrid_ik_fk_gait_cycle(pname, n_frames=120))
        if rep["passed"]:
            passed_cnt += 1
        else:
            errors.append(f"{pname}: failed {rep['failed_checks']} ({rep['metrics']})")
    return {"passed": not errors, "profiles_passed": f"{passed_cnt}/{len(profiles)}", "errors": errors}


def _check_sl11_part_module_full_assembly_parity(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    # 1. ECAD <-> MCAD board envelope & mounting-hole pitch markers
    cad_markers = (
        ("samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.py", ("134", "66", "63.5", "29.5", "LW_108C_GaitLite_BMS_6S_4L_PCB")),
        ("samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm100_pelvis_chassis_shell.py", ("136.0", "96.0", "PEL_114B_Exo_BMS_Charger_4L_PCB")),
        ("samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm200_qdd_joint_actuator.py", ("47.0", "42.0")),
        ("samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm500_afo_shoe_adjuster_module.py", ("88.0", "48.0")),
    )
    for rel, tokens in cad_markers:
        p = repo_root / rel
        if not p.exists():
            errors.append(f"Missing CAD source: {rel}")
            continue
        txt = p.read_text(encoding="utf-8")
        for tok in tokens:
            if tok not in txt:
                errors.append(f"ECAD<->MCAD marker '{tok}' missing in {rel}")

    # 2. EXO-12DOF eBOM MAT-01..09 parity & zero M5 regression on MAT-01..04
    exo_ebom_p = repo_root / "samples/exo-12dof-sci-rehab/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"
    if not exo_ebom_p.exists():
        errors.append("Missing EXO master_assembly_ebom.json")
    else:
        exo_ebom = json.loads(exo_ebom_p.read_text(encoding="utf-8"))
        if not exo_ebom.get("all_checks_ok"):
            errors.append("EXO master_assembly_ebom.json all_checks_ok is false")
        ifaces = exo_ebom.get("mating_interfaces", [])
        if_map = {str(x.get("interface_id", "")): x for x in ifaces if isinstance(x, dict)}
        for idx in range(1, 10):
            mid = f"MAT-0{idx}"
            if mid not in if_map:
                errors.append(f"EXO eBOM missing mating interface {mid}")
            elif idx <= 4:
                spec_txt = json.dumps(if_map[mid], ensure_ascii=False)
                if re.search(r"\bM5\b", spec_txt):
                    errors.append(f"EXO eBOM {mid} regressed to M5 fastener spec")

    # 3. GaitLite-W1 eBOM zero EXO cross-contamination & zero DEMO stub PNs in assembly plans
    gw_ebom_p = repo_root / "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"
    if not gw_ebom_p.exists():
        errors.append("Missing GaitLite master_assembly_ebom.json")
    else:
        gw_ebom = json.loads(gw_ebom_p.read_text(encoding="utf-8"))
        if not gw_ebom.get("all_checks_ok"):
            errors.append("GaitLite master_assembly_ebom.json all_checks_ok is false")
        if gw_ebom.get("profile") != "gaitlite_w1":
            errors.append(f"GaitLite eBOM wrong profile: {gw_ebom.get('profile')!r}")
        for item in gw_ebom.get("ebom", gw_ebom.get("parts", [])):
            pn = str(item.get("pn", item.get("part_number", ""))) if isinstance(item, dict) else ""
            if any(pn.startswith(pref) for pref in ("PEL-", "QDD-", "THG-", "SHK-", "FT-")):
                errors.append(f"GaitLite eBOM EXO cross-contamination PN: {pn}")

    for plan_rel in (
        "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_assembly_guide/assembly_plan.json",
        "samples/gaitlite-w1-daily-wearable/cad/assembly_guide/assembly_plan.json",
    ):
        plan_p = repo_root / plan_rel
        if not plan_p.exists():
            errors.append(f"Missing GaitLite assembly plan: {plan_rel}")
            continue
        if re.search(r'"DEMO[-_"]', plan_p.read_text(encoding="utf-8")):
            errors.append(f"DEMO stub PN found in {plan_rel}")

    # 4. Full-assembly STEPs & live OCCT collision/connectivity audits
    gw_step = repo_root / "samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.step"
    gw_audit_p = repo_root / "samples/gaitlite-w1-daily-wearable/cad/occt_audit_report.json"
    if not gw_step.exists():
        errors.append("Missing gaitlite_w1_complete.step")
    if not gw_audit_p.exists():
        errors.append("Missing GaitLite occt_audit_report.json")
    else:
        gwa = json.loads(gw_audit_p.read_text(encoding="utf-8"))
        if int(gwa.get("colliding_pair_count", -1)) != 0:
            errors.append(f"GaitLite OCCT colliding_pair_count={gwa.get('colliding_pair_count')}")
        if gwa.get("invalid_parts"):
            errors.append(f"GaitLite OCCT invalid_parts={gwa.get('invalid_parts')}")
        if gwa.get("multi_solid_parts"):
            errors.append(f"GaitLite OCCT multi_solid_parts={gwa.get('multi_solid_parts')}")
        if int(gwa.get("connected_component_count", -1)) != 1:
            errors.append(f"GaitLite OCCT connected_component_count={gwa.get('connected_component_count')}")

    exo_qdc_step = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm200b_compact_qdd_actuator.step"
    exo_full_step = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_full_assembly.step"
    exo_audit_p = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_full_assembly_audit.json"
    if not exo_qdc_step.exists():
        errors.append("Missing asm200b_compact_qdd_actuator.step")
    if not exo_full_step.exists():
        errors.append("Missing exo12dof_full_assembly.step")
    if not exo_audit_p.exists():
        errors.append("Missing exo12dof_full_assembly_audit.json")
    else:
        exa = json.loads(exo_audit_p.read_text(encoding="utf-8"))
        if int(exa.get("colliding_pair_count", -1)) != 0:
            errors.append(f"EXO full assembly colliding_pair_count={exa.get('colliding_pair_count')}")
        if not exa.get("all_12_dofs_present"):
            errors.append("EXO full assembly missing actuated DOFs (all_12_dofs_present != true)")

    # 5. Wire harness cut-lists contain zero phantom connectors
    phantom_tokens = ("XT90", "MegaFit", "MicroFit", "M8-4P-STO")
    for cut_rel in (
        "samples/exo-12dof-sci-rehab/release_dossier/stages/C_electrical_harness/wire_harness_cutlist.csv",
        "samples/gaitlite-w1-daily-wearable/release_dossier/stages/C_electrical_harness/wire_harness_cutlist.csv",
    ):
        cut_p = repo_root / cut_rel
        if not cut_p.exists():
            errors.append(f"Missing wire harness cutlist: {cut_rel}")
            continue
        cut_txt = cut_p.read_text(encoding="utf-8")
        for tok in phantom_tokens:
            if tok in cut_txt:
                errors.append(f"Phantom connector '{tok}' found in {cut_rel}")

    return {"passed": not errors, "errors": errors}


def _check_sl12_fastener_stackup_and_hardware_parity(repo_root: pathlib.Path) -> Dict[str, Any]:
    errors: List[str] = []
    size_d = {"M2": 2.0, "M2.5": 2.5, "M3": 3.0, "M4": 4.0, "M5": 5.0, "M6": 6.0}

    ebom_paths = (
        ("EXO", "samples/exo-12dof-sci-rehab/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"),
        ("GW1", "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"),
    )
    loaded: Dict[str, Dict[str, Any]] = {}
    for tag, rel in ebom_paths:
        p = repo_root / rel
        if not p.exists():
            errors.append(f"Missing {tag} eBOM: {rel}")
            continue
        eb = json.loads(p.read_text(encoding="utf-8"))
        loaded[tag] = eb
        for fc in eb.get("fastener_audit", []):
            jid = str(fc.get("joint_id", "?"))
            sz = str(fc.get("size", "M4"))
            d = size_d.get(sz, 4.0)
            blen = float(fc.get("bolt_length_mm", 0.0))
            cstack = float(fc.get("clamp_stack_mm", 0.0))
            wt = float(fc.get("washer_thickness_mm", 0.0))
            eff = float(fc.get("effective_engagement_mm", 0.0))
            sub = str(fc.get("substrate", ""))
            ret = str(fc.get("retention", ""))
            if not fc.get("ok"):
                errors.append(f"{tag} {jid}: fastener_audit ok is false")
            min_ratio = 2.0 if "Brass" in sub else (1.5 if "Al " in sub else 1.0)
            if eff < min_ratio * d - 0.05:
                errors.append(f"{tag} {jid}: short engagement {eff:.2f} mm < {min_ratio:.1f}D ({min_ratio * d:.2f} mm)")
            if blen < cstack + wt + eff - 0.1:
                errors.append(f"{tag} {jid}: bolt_length_mm={blen} < stack {cstack}+{wt}+{eff}")
            if "PA12-CF" in sub and "Nord-Lock" in ret and "NO Nord-Lock" not in ret:
                errors.append(f"{tag} {jid}: Nord-Lock forbidden on plastic cuff ({ret})")
            if "PA12-CF" in sub and "DIN 9021" not in ret:
                errors.append(f"{tag} {jid}: PA12-CF cuff missing DIN 9021 wide fender washer")

        for item in eb.get("parts", []):
            txt = f"{item.get('name', '')} {item.get('material_or_std', '')}"
            if "12.9" in txt and "Black Ox" in txt:
                errors.append(f"{tag} {item.get('part_no')}: Gr 12.9 Black Ox forbidden (use Geomet Zinc-Flake)")

    # EXO 1:1 hardware presence
    if "EXO" in loaded:
        pmap = {str(x.get("part_no", "")): x for x in loaded["EXO"].get("parts", [])}
        for req_pn in ("FST-P06N", "FST-Q04W", "FST-S08", "FST-F01", "FST-F02", "FST-F03", "FST-G01", "QDC-259"):
            if req_pn not in pmap:
                errors.append(f"EXO eBOM missing required fastener/hardware PN: {req_pn}")
        qdc259 = pmap.get("QDC-259", {})
        if qdc259 and "M3×5" not in str(qdc259.get("name", "")):
            errors.append(f"EXO QDC-259 must be M3×5 (not M2.5): {qdc259.get('name')!r}")
        p08_qty = int(pmap.get("FST-P08", {}).get("total_qty", 0))
        if p08_qty != 8:
            errors.append(f"EXO FST-P08 total_qty={p08_qty}, expected 8 (1:1 w/ asm100 CAD)")

    # GaitLite-W1 1:1 hardware presence
    if "GW1" in loaded:
        pmap = {str(x.get("part_no", "")): x for x in loaded["GW1"].get("parts", [])}
        if int(pmap.get("FST-N4", {}).get("total_qty", 0)) < 6:
            errors.append("GW1 eBOM FST-N4 (M4 Nylock) qty < 6")
        if int(pmap.get("FST-W4", {}).get("total_qty", 0)) < 4:
            errors.append("GW1 eBOM FST-W4 (DIN 9021 M4) qty < 4")
        if int(pmap.get("FST-D3", {}).get("total_qty", 0)) != 8:
            errors.append("GW1 eBOM FST-D3 (Ø3×6 Dowel) qty != 8")

    # CAD fastener hygiene checks
    gw_cad = repo_root / "samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.py"
    if gw_cad.exists():
        gw_txt = gw_cad.read_text(encoding="utf-8")
        if re.search(r"make_shcs\([^,]+,\s*0\.0\s*,", gw_txt):
            errors.append("gaitlite_w1_complete.py contains zero-length make_shcs(..., 0.0, ...)")
        if "FST_LW_QDD_Dowel_" not in gw_txt or "FST_LW_Arm_Dowel_" not in gw_txt:
            errors.append("gaitlite_w1_complete.py missing Ø3×6 dowel solids")

    asm100 = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm100_pelvis_chassis_shell.py"
    if asm100.exists():
        a1_txt = asm100.read_text(encoding="utf-8")
        if "PEL_102B_Forward_Hip_CArch" in a1_txt and "Circle(radius=2.75)" in a1_txt.split("PEL_102B_Forward_Hip_CArch", 1)[0].split("y_hip = 116.6", 1)[-1]:
            errors.append("asm100 PEL_102B still uses M5 hole radius=2.75 instead of M6 radius=3.3")

    asm200 = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm200_qdd_joint_actuator.py"
    if asm200.exists():
        a2_txt = asm200.read_text(encoding="utf-8")
        m_fl = re.search(r"Plane\.XY\.offset\(66\.10\)[\s\S]{0,360}?extrude\(amount=(\d+(?:\.\d+)?)\)", a2_txt)
        if not m_fl or float(m_fl.group(1)) < 10.0:
            errors.append("asm200 QDD_202 output flange thickness < 10.0 mm")
        if "FST_Q06_Brass_Insert_" in a2_txt:
            errors.append("asm200 still contains invalid plastic shroud brass insert FST_Q06_Brass_Insert_")

    asm500 = repo_root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm500_afo_shoe_adjuster_module.py"
    if asm500.exists():
        a5_txt = asm500.read_text(encoding="utf-8")
        m_rl = re.search(r"Cylinder\(1\.95,\s*(\d+(?:\.\d+)?),[\s\S]{0,120}?FST_F_Rail_M4", a5_txt)
        if not m_rl or float(m_rl.group(1)) < 8.0:
            errors.append("asm500 FST_F_Rail_M4 shank length < 8.0 mm")

    return {"passed": not errors, "errors": errors}


def _check_sl13_back_emf_power_and_titanstride(repo_root: pathlib.Path) -> Dict[str, Any]:
    """SL-13: Back-EMF, HV DC fuse rating, 100V bulk cap, P-Ch precharge, PTC protection (10 PCBs) & TitanStride-H48 parity."""
    errors: List[str] = []
    pcb_aud_dir = str(repo_root / "skills/gait-robot-pcb-hardware-design/scripts")
    if pcb_aud_dir not in sys.path:
        sys.path.insert(0, pcb_aud_dir)
    import pcb_passive_protection_auditor as ppa  # noqa: E402

    boards = [
        ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb", "pelvic_hub_8l"),
        ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb", "joint_ring_6l"),
        ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb", "foot_grf_4l"),
        ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb", "crutch_ui_2l"),
        ("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb", "exo_bms_charger_4l"),
        ("samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb", "gaitlite_4l"),
        ("samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb", "gaitlite_bms_6s"),
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb", "pelvic_hub_8l"),
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb", "joint_ring_6l"),
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb", "exo_bms_charger_4l"),
    ]
    checked = 0
    for rel, prof in boards:
        p = repo_root / rel
        if not p.exists():
            errors.append(f"SL-13 missing board: {rel}")
            continue
        r = ppa.audit_rev67_back_emf_power_safety(p, prof)
        checked += 1
        if not r["all_rev67_ok"]:
            errors.append(f"SL-13 Rev6.7 fail {rel}: {r['failed_checks']}")

    ts_cad = repo_root / "samples/heavy-48v-gait-assist/cad/occt_audit_report.json"
    if not ts_cad.exists():
        errors.append("SL-13 missing TitanStride-H48 CAD audit report")
    else:
        cd = json.loads(ts_cad.read_text(encoding="utf-8"))
        if not cd.get("all_checks_ok") or cd.get("colliding_pair_count") != 0 or cd.get("connected_component_count") != 1:
            errors.append(f"SL-13 TitanStride-H48 CAD failed: {cd}")
        if float(cd.get("battery_volume_l", 0.0)) < 10.0:
            errors.append(f"SL-13 TitanStride-H48 battery_volume_l < 10.0 L: {cd.get('battery_volume_l')}")
        if float(cd.get("electronics_bay_depth_mm", 0.0)) < 45.0:
            errors.append(f"SL-13 TitanStride-H48 electronics_bay_depth_mm < 45.0 mm: {cd.get('electronics_bay_depth_mm')}")
        if float(cd.get("hip_knee_qdd_od_mm", 0.0)) < 124.0:
            errors.append(f"SL-13 TitanStride-H48 hip_knee_qdd_od_mm < 124.0 mm: {cd.get('hip_knee_qdd_od_mm')}")
        if not cd.get("orthotic_ergonomics", {}).get("passed", False):
            errors.append(f"SL-13 TitanStride-H48 orthotic_ergonomics failed: {cd.get('orthotic_ergonomics')}")

    bio_dir = str(repo_root / "skills/gait-robot-design-blender/scripts")
    if bio_dir not in sys.path:
        sys.path.insert(0, bio_dir)
    import biomechanics_ergonomics_auditor as bio  # noqa: E402
    for ortho_rel in (
        "samples/heavy-48v-gait-assist/hardware/orthotic_interface_spec.json",
        "samples/exo-12dof-sci-rehab/hardware/orthotic_interface_spec.json",
        "samples/gaitlite-w1-daily-wearable/hardware/orthotic_interface_spec.json",
    ):
        op = repo_root / ortho_rel
        if not op.exists():
            errors.append(f"SL-13 missing orthotic spec: {ortho_rel}")
        else:
            ores = bio.audit_orthotic_spec_file(op)
            if not ores["all_passed"]:
                errors.append(f"SL-13 orthotic spec fail {ortho_rel}: {ores['failed_checks']}")

    heavy_boards = [
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb", "heavy_hub"),
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb", "heavy_joint"),
        ("samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb", "heavy_bms"),
    ]
    for rel, role in heavy_boards:
        hp = repo_root / rel
        if hp.exists():
            hr = ppa.audit_heavy_48v_class_scaling(hp, role)
            if not hr["all_heavy_ok"]:
                errors.append(f"SL-13 Heavy scaling fail {rel}: {hr['failed_checks']}")

    ts_vv40 = repo_root / "samples/heavy-48v-gait-assist/release_dossier/asme_vv40_16corner_report.json"
    if not ts_vv40.exists():
        errors.append("SL-13 missing TitanStride-H48 ASME V&V 40 report")
    else:
        vd = json.loads(ts_vv40.read_text(encoding="utf-8"))
        if vd.get("corners_passed") != 16 or vd.get("corners_total") != 16:
            errors.append(f"SL-13 TitanStride-H48 ASME V&V 40 != 16/16: {vd.get('corners_passed')}/{vd.get('corners_total')}")

    ts_sim = repo_root / "samples/heavy-48v-gait-assist/sim/titanstride_h48_sim_report.json"
    if not ts_sim.exists():
        errors.append("SL-13 missing TitanStride-H48 MuJoCo sim report")
    else:
        sd = json.loads(ts_sim.read_text(encoding="utf-8"))
        if not sd.get("all_checks_ok"):
            errors.append(f"SL-13 TitanStride-H48 MuJoCo failed: {sd}")

    return {"passed": not errors, "boards_checked": checked, "errors": errors}


def _check_sl14_fab_gerber_zip_and_ecad_mcad_step_fit(repo_root: pathlib.Path) -> Dict[str, Any]:
    """Verify 10/10 Gerber+ZIP IPC-D-356A, 0.000 mm2 outside silkscreen, 100% mapped BOMs & ECAD<->MCAD STEP fit."""
    errors: List[str] = []

    audit_path = repo_root / "samples/PCB_GERBER_IPC356_AND_POSTROUTE_AUDIT.json"
    entries: List[Dict[str, Any]] = []
    if not audit_path.exists():
        errors.append("SL-14 missing samples/PCB_GERBER_IPC356_AND_POSTROUTE_AUDIT.json")
    else:
        entries = json.loads(audit_path.read_text(encoding="utf-8"))
        if len(entries) < 10:
            errors.append(f"SL-14 expected >= 10 audited boards, got {len(entries)}")
        for e in entries:
            b = e.get("board", "<unknown>")
            nc = e.get("gerber_netcheck", {})
            if not nc.get("ok"):
                errors.append(f"SL-14 {b} gerber_netcheck.ok != True")
            for k in ("shorts_count", "opens_count", "undrilled_count", "no_copper_count"):
                if nc.get(k, -1) != 0:
                    errors.append(f"SL-14 {b} gerber_netcheck.{k}={nc.get(k)}")
            if not e.get("zip_netcheck_ok"):
                errors.append(f"SL-14 {b} zip_netcheck_ok != True")
            sa = e.get("silk_audit", {})
            for side in ("top", "bottom"):
                ov = float(sa.get(side, {}).get("silk_outside_outline_mm2", -1.0))
                if ov != 0.0:
                    errors.append(f"SL-14 {b} silk_outside_outline_mm2[{side}]={ov} != 0.0")
            pr = e.get("postroute", {})
            if int(pr.get("total_vias", 0)) <= 0:
                errors.append(f"SL-14 {b} postroute.total_vias={pr.get('total_vias', 0)} <= 0 (KiCad 10 parser regression?)")
            single_pwr = pr.get("via_dfm", {}).get("single_via_power_nets", [])
            if single_pwr:
                errors.append(f"SL-14 {b} single_via_power_nets={single_pwr}")

    manifest_rels = (
        "samples/exo-12dof-sci-rehab/hardware/fab_release/PCBA_ORDERING_MANIFEST.json",
        "samples/gaitlite-w1-daily-wearable/fab_release/PCBA_ORDERING_MANIFEST.json",
        "samples/heavy-48v-gait-assist/fab_release/PCBA_ORDERING_MANIFEST.json",
    )
    manifests_checked = 0
    for rel in manifest_rels:
        mp = repo_root / rel
        if not mp.exists():
            errors.append(f"SL-14 missing ordering manifest: {rel}")
            continue
        manifests_checked += 1
        md = json.loads(mp.read_text(encoding="utf-8"))
        if not md.get("all_boards_ready_to_order"):
            errors.append(f"SL-14 {rel} all_boards_ready_to_order != True")
        for b in md.get("boards", []):
            bn = b.get("board", "<unknown>")
            if not b.get("ready_to_order"):
                errors.append(f"SL-14 {bn} ready_to_order != True")
            if b.get("unmapped_parts"):
                errors.append(f"SL-14 {bn} unmapped_parts={b.get('unmapped_parts')}")
            for k in ("drc_errors", "drc_unconnected", "erc_errors"):
                if b.get(k, -1) != 0:
                    errors.append(f"SL-14 {bn} {k}={b.get(k)}")
            zp = b.get("ordering_zip", "")
            if not zp or not (repo_root / zp).exists():
                errors.append(f"SL-14 {bn} missing ordering_zip: {zp}")

    fit_path = repo_root / "samples/heavy-48v-gait-assist/cad/ecad_mcad_step_fit_audit.json"
    ecad_mcad_checked = 0
    if not fit_path.exists():
        errors.append("SL-14 missing samples/heavy-48v-gait-assist/cad/ecad_mcad_step_fit_audit.json")
    else:
        fd = json.loads(fit_path.read_text(encoding="utf-8"))
        if not fd.get("all_ok"):
            errors.append("SL-14 ecad_mcad_step_fit_audit.json all_ok != True")
        vals = fd.get("ts106_fit_validations", {})
        for bn in ("titanstride_h48_hub_8l", "titanstride_h48_bms_4l"):
            vr = vals.get(bn)
            if not vr:
                errors.append(f"SL-14 missing ts106_fit_validations[{bn}]")
                continue
            ecad_mcad_checked += 1
            if not vr.get("ok"):
                errors.append(f"SL-14 ECAD/MCAD {bn} ok != True")
            if float(vr.get("interference_vol_mm3", -1.0)) != 0.0:
                errors.append(f"SL-14 ECAD/MCAD {bn} interference_vol_mm3={vr.get('interference_vol_mm3')}")
            hyg = vr.get("enclosure_hygiene", {})
            if hyg.get("solid_count") != 1:
                errors.append(f"SL-14 ECAD/MCAD {bn} solid_count={hyg.get('solid_count')} != 1")
            if hyg.get("invalid_solids", -1) != 0:
                errors.append(f"SL-14 ECAD/MCAD {bn} invalid_solids={hyg.get('invalid_solids')}")
        z_gap = float(fd.get("coplanar_dual_board_layout", {}).get("board_to_board_z_gap_mm", 0.0))
        if z_gap <= 0.0:
            errors.append(f"SL-14 ECAD/MCAD board_to_board_z_gap_mm={z_gap} <= 0")
        qdd_vals = fd.get("qdd_fit_validations", {})
        jvr = qdd_vals.get("titanstride_h48_joint_6l")
        if not jvr:
            errors.append("SL-14 missing qdd_fit_validations[titanstride_h48_joint_6l]")
        else:
            ecad_mcad_checked += 1
            if not jvr.get("ok"):
                errors.append("SL-14 ECAD/MCAD titanstride_h48_joint_6l ok != True")
            if float(jvr.get("interference_vol_mm3", -1.0)) != 0.0:
                errors.append(f"SL-14 ECAD/MCAD joint_6l interference_vol_mm3={jvr.get('interference_vol_mm3')}")
            jhyg = jvr.get("enclosure_hygiene", {})
            if jhyg.get("solid_count") != 1 or jhyg.get("invalid_solids", -1) != 0:
                errors.append(f"SL-14 ECAD/MCAD joint_6l hygiene={jhyg}")

    return {
        "passed": not errors,
        "boards_audited": len(entries),
        "manifests_checked": manifests_checked,
        "ecad_mcad_boards_checked": ecad_mcad_checked,
        "errors": errors,
    }


def _check_sl15_new_robot_completeness_and_adversarial_critic(repo_root: pathlib.Path) -> Dict[str, Any]:
    """SL-15: Run 12-vector Adversarial Red-Team Design Critic across all production sample robots."""
    critic_path = repo_root / "skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py"
    if not critic_path.exists():
        return {"passed": False, "robots_checked": 0, "errors": [f"Missing critic script: {critic_path}"]}
    spec = importlib.util.spec_from_file_location("adversarial_design_critic_sl15", critic_path)
    if spec is None or spec.loader is None:
        return {"passed": False, "robots_checked": 0, "errors": ["Failed to load adversarial_design_critic.py"]}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    robots = ("samples/heavy-48v-gait-assist", "samples/exo-12dof-sci-rehab", "samples/gaitlite-w1-daily-wearable")
    errors: List[str] = []
    checked = 0
    scores: Dict[str, int] = {}
    for rel in robots:
        rdir = repo_root / rel
        if not rdir.is_dir():
            continue
        checked += 1
        rep = mod.critique_robot_dir(rdir)
        scores[rdir.name] = int(rep["score_0_100"])
        for f in rep["findings"]:
            if f["severity"] == "CRITICAL":
                errors.append(f"{rdir.name} [{f['id']}] {f['title']} ({f['evidence']})")
    if checked == 0:
        errors.append("No production robot sample directories found for SL-15")
    return {
        "passed": not errors,
        "robots_checked": checked,
        "scores": scores,
        "errors": errors,
    }


def run_shift_left_gate(repo_root: pathlib.Path, fast: bool = False) -> Dict[str, Any]:
    """Execute all 15 Shift-Left cross-domain contract gates."""
    t0 = time.perf_counter()
    gates: Dict[str, Dict[str, Any]] = {
        "sl1_cad_ebom_3dp_ssot_parity": _check_sl1_cad_ebom_3dp(repo_root),
        "sl2_firmware_pcb_port_and_drc_parity": _check_sl2_firmware_pcb_drc(repo_root),
        "sl3_pcb_keepout_pad_clearance": _check_sl3_keepout_clearance(repo_root),
        "sl4_clinical_safety_constants_ssot": _check_sl4_safety_constants_ssot(repo_root),
        "sl5_c99_headers_werror_compile": _check_sl5_c99_headers(repo_root),
        "sl6_ip_cleanroom_zero_violations": _check_sl6_ip_cleanroom(repo_root),
        "sl7_portable_paths_zero_local_home": _check_sl7_portable_paths(repo_root),
        "sl8_markdown_links_zero_broken": {"passed": True, "skipped": True, "links_checked": 0, "errors": []}
        if fast
        else _check_sl8_markdown_links(repo_root),
        "sl9_skill_ast_bug_hygiene": _check_sl9_skill_ast_hygiene(repo_root),
        "sl10_biomechanical_gait_motion_quality": _check_sl10_biomechanical_gait(repo_root),
        "sl11_part_module_full_assembly_parity": _check_sl11_part_module_full_assembly_parity(repo_root),
        "sl12_fastener_stackup_and_hardware_parity": _check_sl12_fastener_stackup_and_hardware_parity(repo_root),
        "sl13_back_emf_power_stage_and_ptc_protection": _check_sl13_back_emf_power_and_titanstride(repo_root),
        "sl14_fab_gerber_zip_and_ecad_mcad_step_fit": _check_sl14_fab_gerber_zip_and_ecad_mcad_step_fit(repo_root),
        "sl15_new_robot_completeness_and_adversarial_critic": _check_sl15_new_robot_completeness_and_adversarial_critic(repo_root),
    }
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    failed = [k for k, v in gates.items() if not v.get("passed")]
    return {
        "passed": len(failed) == 0,
        "gates_passed": len(gates) - len(failed),
        "gates_total": len(gates),
        "failed_gates": failed,
        "elapsed_ms": elapsed_ms,
        "gates": gates,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Shift-Left 15-Gate Cross-Domain Contract Checker")
    parser.add_argument("--fast", action="store_true", help="Skip full Markdown link scan for ultra-fast checks")
    parser.add_argument("--json-out", type=str, default=None, help="Optional JSON report path")
    args = parser.parse_args(argv)

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    report = run_shift_left_gate(repo_root, fast=args.fast)
    out = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
