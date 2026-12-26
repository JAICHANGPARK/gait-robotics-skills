#!/usr/bin/env python3
"""
Apple Logic-Board PCB Layout Hygiene Auditor & Stackup Patcher.

Pure Python 3 standard library ONLY.
Checks any KiCad 8/9/10 `.kicad_pcb` for production finish & DFM hygiene:
  - Matte Black solder mask (`F.Mask` / `B.Mask` `(color "Black")`)
  - ENIG immersion gold surface finish (`(copper_finish "ENIG")`)
  - >= 3 asymmetric global optical SMT fiducials (`FID*`)
  - ICT bed-of-nails factory test points (`TP_*`)
  - Clean silkscreen hygiene (passive R/C/D/Q references moved off `F.SilkS`/`B.SilkS`)
  - RF keepout zone presence when an RF module (`U_RF`) is mounted
  - Perimeter GND stitching via count

Also supports `--apply-finish` to patch Matte Black + ENIG stackup directly into a `.kicad_pcb`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


_REF_RE = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')
_PASSIVE_PREFIX_RE = re.compile(r"^(R|RT|C|D|Q|FB|L|Y|F)[0-9_A-Z]*$", re.IGNORECASE)


def _extract_footprints(text: str) -> List[str]:
    fps: List[str] = []
    n = len(text)
    depth = 0
    in_str = False
    i = 0
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                if depth == 1 and text.startswith("(footprint ", i):
                    start = i
                    fd = 1
                    j = i + 1
                    in_s2 = False
                    while j < n and fd > 0:
                        c2 = text[j]
                        if in_s2:
                            if c2 == "\\" and j + 1 < n:
                                j += 2
                                continue
                            if c2 == '"':
                                in_s2 = False
                        else:
                            if c2 == '"':
                                in_s2 = True
                            elif c2 == "(":
                                fd += 1
                            elif c2 == ")":
                                fd -= 1
                        j += 1
                    fps.append(text[start:j])
                    i = j
                    continue
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
        i += 1
    return fps


def apply_matte_black_enig_stackup(pcb_path: Path) -> bool:
    """Patch a `.kicad_pcb` stackup block to Matte Black solder mask + ENIG copper finish."""
    txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    orig = txt
    if "(stackup" not in txt:
        block = (
            '\t\t(stackup\n'
            '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))\n'
            '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))\n'
            '\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))\n'
            '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))\n'
            '\t\t\t(copper_finish "ENIG")\n'
            '\t\t\t(dielectric_constraints no)\n'
            '\t\t)\n'
        )
        m = re.search(r"(\(setup\s*\n)", txt)
        if m:
            txt = txt[: m.end()] + block + txt[m.end() :]
    else:
        if "(copper_finish " in txt:
            txt = re.sub(r'\(copper_finish\s+"[^"]*"\)', '(copper_finish "ENIG")', txt)
        else:
            txt = txt.replace("(stackup\n", '(stackup\n\t\t\t(copper_finish "ENIG")\n', 1)
        for mask_lyr in ("F.Mask", "B.Mask"):
            def _patch_mask(mo: re.Match[str]) -> str:
                s = mo.group(0)
                if "(color " in s:
                    return re.sub(r'\(color\s+"[^"]*"\)', '(color "Black")', s)
                return s[:-1] + ' (color "Black"))'
            txt = re.sub(rf'\(layer\s+"{mask_lyr}"[^\n]*\)', _patch_mask, txt)
    changed = txt != orig
    if changed:
        pcb_path.write_text(txt, encoding="utf-8")
    return changed


def audit_apple_hygiene(pcb_path: Path, require_fiducials: bool = True, require_ict: bool = True) -> Dict[str, Any]:
    txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    fps = _extract_footprints(txt)
    fids: List[str] = []
    tps: List[str] = []
    has_rf = False
    dirty_passive_silk: List[str] = []
    for fp in fps:
        rm = _REF_RE.search(fp)
        ref = rm.group(1).strip() if rm else ""
        if ref.upper().startswith("FID"):
            fids.append(ref)
        if ref.upper().startswith("TP_"):
            tps.append(ref)
        if ref.upper() == "U_RF":
            has_rf = True
        if _PASSIVE_PREFIX_RE.match(ref) and not ref.upper().startswith(("FID", "TP_", "U_", "J_", "SW_")):
            # Check if Reference property sits on SilkS AND is not hidden (`(hide yes)`)
            ref_block = re.search(r'\(property\s+"Reference".*?\n\t\t\)', fp, re.DOTALL)
            if ref_block:
                rb = ref_block.group(0)
                on_silk = ('"F.SilkS"' in rb) or ('"B.SilkS"' in rb)
                hidden = ("(hide yes)" in rb) or (" hide)" in rb)
                if on_silk and not hidden:
                    dirty_passive_silk.append(ref)

    f_mask_black = bool(re.search(r'\(layer\s+"F\.Mask"[^\n]*\(color\s+"Black"\)', txt))
    b_mask_black = bool(re.search(r'\(layer\s+"B\.Mask"[^\n]*\(color\s+"Black"\)', txt))
    enig_finish = bool(re.search(r'\(copper_finish\s+"ENIG"\)', txt))
    has_rf_keepout = (not has_rf) or ("(keepout" in txt)
    via_count = len(re.findall(r"\n\t\(via\s", txt))

    checks = {
        "matte_black_soldermask": f_mask_black and b_mask_black,
        "enig_surface_finish": enig_finish,
        "clean_passive_silkscreen": len(dirty_passive_silk) == 0,
        "rf_keepout_present": has_rf_keepout,
        "gnd_stitching_vias_ge_20": via_count >= 20,
    }
    if require_fiducials:
        checks["global_fiducials_ge_3"] = len(fids) >= 3
    if require_ict:
        checks["ict_test_points_ge_4"] = len(tps) >= 4

    return {
        "board": str(pcb_path),
        "all_checks_ok": all(checks.values()),
        "counts": {
            "footprints": len(fps),
            "fiducials": len(fids),
            "ict_test_points": len(tps),
            "vias": via_count,
            "dirty_passive_silkscreen": len(dirty_passive_silk),
        },
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "dirty_silk_sample": dirty_passive_silk[:12],
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Apple-grade PCB Matte-Black/ENIG & DFM Hygiene Tool")
    ap.add_argument("--pcb", type=Path, required=True)
    ap.add_argument("--apply-finish", action="store_true", help="Patch Matte Black + ENIG stackup into .kicad_pcb")
    ap.add_argument("--no-require-fiducials", action="store_true")
    ap.add_argument("--no-require-ict", action="store_true")
    ap.add_argument("--out-json", type=Path)
    args = ap.parse_args(argv)

    if args.apply_finish:
        changed = apply_matte_black_enig_stackup(args.pcb)
        print(f"STACKUP_PATCHED={changed} -> {args.pcb}")

    rep = audit_apple_hygiene(
        args.pcb,
        require_fiducials=not args.no_require_fiducials,
        require_ict=not args.no_require_ict,
    )
    txt = json.dumps(rep, indent=2, ensure_ascii=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if rep["all_checks_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
