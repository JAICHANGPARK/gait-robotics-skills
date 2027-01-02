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

    f_mask_black = bool(re.search(r'\(layer\s+"F\.Mask"(?:(?!\n\t\t\t\)).)*?\(color\s+"Black"\)', txt, re.DOTALL))
    b_mask_black = bool(re.search(r'\(layer\s+"B\.Mask"(?:(?!\n\t\t\t\)).)*?\(color\s+"Black"\)', txt, re.DOTALL))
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


def clip_silkscreen_to_board_outline(pcb_path: Path, inset_mm: float = 0.25) -> Dict[str, Any]:
    """Move overhanging silkscreen graphics to Fab and nudge overhanging silk texts inside Edge.Cuts.

    Requires KiCad's bundled Python (`pcbnew`) at runtime; imported lazily so this
    module stays pure Python 3 stdlib at top-level.
    Never modifies copper, pads, footprint placement, solder mask, or Edge.Cuts.
    """
    import pcbnew  # type: ignore[import-not-found]

    board = pcbnew.LoadBoard(str(pcb_path.resolve()))
    outline = pcbnew.SHAPE_POLY_SET()
    ok = board.GetBoardPolygonOutlines(outline, True)
    if not ok or outline.OutlineCount() == 0:
        raise RuntimeError(f"Could not extract closed Edge.Cuts outline from {pcb_path}")

    inset = pcbnew.SHAPE_POLY_SET(outline)
    inset_nm = pcbnew.FromMM(inset_mm)
    try:
        inset.Deflate(inset_nm, 32, pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS)
    except Exception:
        inset = pcbnew.SHAPE_POLY_SET(outline)
    if inset.OutlineCount() == 0:
        inset = pcbnew.SHAPE_POLY_SET(outline)

    bb = board.GetBoardEdgesBoundingBox()
    cx = (bb.GetLeft() + bb.GetRight()) // 2
    cy = (bb.GetTop() + bb.GetBottom()) // 2

    silk_to_fab = {
        pcbnew.F_SilkS: pcbnew.F_Fab,
        pcbnew.B_SilkS: pcbnew.B_Fab,
    }

    def _bbox_corners(box: Any) -> List[Any]:
        l, t, r, b = box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom()
        mx, my = (l + r) // 2, (t + b) // 2
        return [
            pcbnew.VECTOR2I(l, t),
            pcbnew.VECTOR2I(r, t),
            pcbnew.VECTOR2I(r, b),
            pcbnew.VECTOR2I(l, b),
            pcbnew.VECTOR2I(mx, t),
            pcbnew.VECTOR2I(mx, b),
            pcbnew.VECTOR2I(l, my),
            pcbnew.VECTOR2I(r, my),
        ]

    def _inside(box: Any) -> bool:
        return all(inset.Contains(pt, 0) for pt in _bbox_corners(box))

    def _try_nudge_inside(txt_item: Any) -> bool:
        orig_pos = txt_item.GetPosition()
        tbb = txt_item.GetBoundingBox()
        # 1) Try axis-aligned push inward from board edges bbox with 0.35 mm extra margin
        pad = pcbnew.FromMM(inset_mm + 0.35)
        dx = 0
        dy = 0
        if tbb.GetLeft() < bb.GetLeft() + pad:
            dx = (bb.GetLeft() + pad) - tbb.GetLeft()
        elif tbb.GetRight() > bb.GetRight() - pad:
            dx = (bb.GetRight() - pad) - tbb.GetRight()
        if tbb.GetTop() < bb.GetTop() + pad:
            dy = (bb.GetTop() + pad) - tbb.GetTop()
        elif tbb.GetBottom() > bb.GetBottom() - pad:
            dy = (bb.GetBottom() - pad) - tbb.GetBottom()
        if dx or dy:
            txt_item.SetPosition(pcbnew.VECTOR2I(orig_pos.x + dx, orig_pos.y + dy))
            if _inside(txt_item.GetBoundingBox()):
                return True
        # 2) For circular/annular outlines, pull radially toward board center in 0.25 mm steps
        vx = cx - orig_pos.x
        vy = cy - orig_pos.y
        norm = (vx * vx + vy * vy) ** 0.5
        if norm > 1.0:
            for step in range(1, 25):
                dist = pcbnew.FromMM(step * 0.25)
                nx = int(round(orig_pos.x + vx * dist / norm))
                ny = int(round(orig_pos.y + vy * dist / norm))
                txt_item.SetPosition(pcbnew.VECTOR2I(nx, ny))
                if _inside(txt_item.GetBoundingBox()):
                    return True
        txt_item.SetPosition(orig_pos)
        return False

    moved_shapes: List[str] = []
    nudged_texts: List[str] = []
    moved_texts: List[str] = []

    for d in list(board.GetDrawings()):
        lyr = d.GetLayer()
        if lyr not in silk_to_fab:
            continue
        if isinstance(d, pcbnew.PCB_TEXT):
            if d.IsVisible() and not _inside(d.GetBoundingBox()):
                lbl = f"BOARD:{d.GetText()}"
                if _try_nudge_inside(d):
                    nudged_texts.append(lbl)
                else:
                    d.SetLayer(silk_to_fab[lyr])
                    moved_texts.append(lbl)
        elif not _inside(d.GetBoundingBox()):
            d.SetLayer(silk_to_fab[lyr])
            moved_shapes.append(f"BOARD:{type(d).__name__}")

    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for t in (fp.Reference(), fp.Value()):
            lyr = t.GetLayer()
            if lyr in silk_to_fab and t.IsVisible() and not _inside(t.GetBoundingBox()):
                lbl = f"{ref}:{t.GetText()}"
                if _try_nudge_inside(t):
                    nudged_texts.append(lbl)
                else:
                    t.SetLayer(silk_to_fab[lyr])
                    moved_texts.append(lbl)
        for g in fp.GraphicalItems():
            lyr = g.GetLayer()
            if lyr in silk_to_fab and not _inside(g.GetBoundingBox()):
                g.SetLayer(silk_to_fab[lyr])
                moved_shapes.append(f"{ref}:{type(g).__name__}")

    changed = bool(moved_shapes or nudged_texts or moved_texts)
    if changed:
        pcbnew.SaveBoard(str(pcb_path.resolve()), board)

    return {
        "board": str(pcb_path),
        "inset_mm": inset_mm,
        "changed": changed,
        "moved_shapes_to_fab_count": len(moved_shapes),
        "nudged_texts_count": len(nudged_texts),
        "moved_texts_to_fab_count": len(moved_texts),
        "moved_shapes_to_fab": moved_shapes,
        "nudged_texts": nudged_texts,
        "moved_texts_to_fab": moved_texts,
    }


def upgrade_vias_drc_safe(
    pcb_path: Path,
    kicad_cli: Path,
    target_pad_mm: float = 0.50,
    target_drill_mm: float = 0.25,
    mid_pad_mm: float = 0.45,
    mid_drill_mm: float = 0.225,
) -> Dict[str, Any]:
    """Upgrade undersized vias DRC-safely with zone refill & step-down fallback on tight QFN/LQFP fanout.

    Requires KiCad bundled Python (`pcbnew`) at runtime; imported lazily so this
    module remains pure Python 3 stdlib at top-level.
    """
    import subprocess  # noqa: PLC0415
    import tempfile  # noqa: PLC0415
    import pcbnew  # type: ignore[import-not-found]  # noqa: PLC0415

    pcb_abs = pcb_path.resolve()

    def _run_drc_errors(td: Path) -> List[Dict[str, Any]]:
        dp = td / "drc.json"
        subprocess.run(
            [str(kicad_cli), "pcb", "drc", "--severity-all", "--format", "json", "-o", str(dp), str(pcb_abs)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        drc = json.loads(dp.read_text(encoding="utf-8"))
        return [v for v in drc.get("violations", []) if v.get("severity") == "error"], len(drc.get("unconnected_items", []))

    def _error_positions(errs: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        pts: List[Tuple[float, float]] = []
        for e in errs:
            for it in e.get("items", []):
                pos = it.get("pos", {})
                if "x" in pos and "y" in pos:
                    pts.append((float(pos["x"]), float(pos["y"])))
        return pts

    def _near_error(px_mm: float, py_mm: float, bad_pts: List[Tuple[float, float]], rad: float = 0.90) -> bool:
        return any(abs(px_mm - bx) <= rad and abs(py_mm - by) <= rad for bx, by in bad_pts)

    board = pcbnew.LoadBoard(str(pcb_abs))
    orig: Dict[Tuple[int, int], Tuple[float, float]] = {}
    state: Dict[Tuple[int, int], str] = {}
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            d_mm = pcbnew.ToMM(t.GetDrillValue())
            w_mm = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))
            t.SetTentingMode(pcbnew.VIATENTING_BOTH) if hasattr(t, "SetTentingMode") and hasattr(pcbnew, "VIATENTING_BOTH") else None
            if d_mm < target_drill_mm - 1e-3:
                key = (t.GetPosition().x, t.GetPosition().y)
                orig[key] = (w_mm, d_mm)
                t.SetWidth(pcbnew.FromMM(target_pad_mm))
                t.SetDrill(pcbnew.FromMM(target_drill_mm))
                state[key] = "target"
    if not orig:
        return {
            "board": str(pcb_path),
            "total_candidates": 0,
            "upgraded_target": 0,
            "upgraded_mid": 0,
            "kept_original": 0,
            "drc_errors": 0,
            "drc_unconnected": 0,
        }

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb_abs), board)

    with tempfile.TemporaryDirectory() as td_s:
        td = Path(td_s)
        errs, unc = _run_drc_errors(td)
        # Pass 1: step down conflicting target vias -> mid
        for _ in range(3):
            if not errs and unc == 0:
                break
            bad_pts = _error_positions(errs)
            b = pcbnew.LoadBoard(str(pcb_abs))
            changed = 0
            for t in b.GetTracks():
                if not isinstance(t, pcbnew.PCB_VIA):
                    continue
                key = (t.GetPosition().x, t.GetPosition().y)
                if key not in orig:
                    continue
                px, py = pcbnew.ToMM(key[0]), pcbnew.ToMM(key[1])
                if not _near_error(px, py, bad_pts, rad=0.90):
                    continue
                if state[key] == "target":
                    t.SetWidth(pcbnew.FromMM(mid_pad_mm))
                    t.SetDrill(pcbnew.FromMM(mid_drill_mm))
                    state[key] = "mid"
                    changed += 1
                elif state[key] == "mid":
                    ow, od = orig[key]
                    t.SetWidth(pcbnew.FromMM(ow))
                    t.SetDrill(pcbnew.FromMM(od))
                    state[key] = "orig"
                    changed += 1
            if not changed:
                # Expand radius slightly for remaining conflicts
                for t in b.GetTracks():
                    if not isinstance(t, pcbnew.PCB_VIA):
                        continue
                    key = (t.GetPosition().x, t.GetPosition().y)
                    if key in orig and state[key] != "orig":
                        px, py = pcbnew.ToMM(key[0]), pcbnew.ToMM(key[1])
                        if _near_error(px, py, bad_pts, rad=1.80):
                            ow, od = orig[key]
                            t.SetWidth(pcbnew.FromMM(ow))
                            t.SetDrill(pcbnew.FromMM(od))
                            state[key] = "orig"
                            changed += 1
            if not changed:
                break
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            pcbnew.SaveBoard(str(pcb_abs), b)
            errs, unc = _run_drc_errors(td)

        # Final safety pass: if any DRC error/unconnected remains, revert conflicting vias to orig
        if errs or unc:
            b = pcbnew.LoadBoard(str(pcb_abs))
            bad_pts = _error_positions(errs)
            for t in b.GetTracks():
                if not isinstance(t, pcbnew.PCB_VIA):
                    continue
                key = (t.GetPosition().x, t.GetPosition().y)
                if key in orig and state[key] != "orig":
                    px, py = pcbnew.ToMM(key[0]), pcbnew.ToMM(key[1])
                    if _near_error(px, py, bad_pts, rad=2.50) or unc > 0:
                        ow, od = orig[key]
                        t.SetWidth(pcbnew.FromMM(ow))
                        t.SetDrill(pcbnew.FromMM(od))
                        state[key] = "orig"
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            pcbnew.SaveBoard(str(pcb_abs), b)
            errs, unc = _run_drc_errors(td)

    return {
        "board": str(pcb_path),
        "total_candidates": len(orig),
        "upgraded_target": sum(1 for v in state.values() if v == "target"),
        "upgraded_mid": sum(1 for v in state.values() if v == "mid"),
        "kept_original": sum(1 for v in state.values() if v == "orig"),
        "drc_errors": len(errs),
        "drc_unconnected": unc,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Apple-grade PCB Matte-Black/ENIG & DFM Hygiene Tool")
    ap.add_argument("--pcb", type=Path, required=True)
    ap.add_argument("--apply-finish", action="store_true", help="Patch Matte Black + ENIG stackup into .kicad_pcb")
    ap.add_argument("--clip-silk-to-outline", action="store_true", help="Move overhanging silkscreen to Fab / nudge texts inward (requires KiCad pcbnew Python)")
    ap.add_argument("--silk-inset-mm", type=float, default=0.25)
    ap.add_argument("--no-require-fiducials", action="store_true")
    ap.add_argument("--no-require-ict", action="store_true")
    ap.add_argument("--out-json", type=Path)
    args = ap.parse_args(argv)

    clip_rep: Optional[Dict[str, Any]] = None
    if args.clip_silk_to_outline:
        clip_rep = clip_silkscreen_to_board_outline(args.pcb, inset_mm=args.silk_inset_mm)
        print(json.dumps(clip_rep, indent=2, ensure_ascii=False))

    if args.apply_finish:
        changed = apply_matte_black_enig_stackup(args.pcb)
        print(f"STACKUP_PATCHED={changed} -> {args.pcb}")

    rep = audit_apple_hygiene(
        args.pcb,
        require_fiducials=not args.no_require_fiducials,
        require_ict=not args.no_require_ict,
    )
    if clip_rep is not None:
        rep["silk_clip"] = clip_rep
    txt = json.dumps(rep, indent=2, ensure_ascii=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if rep["all_checks_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
