#!/usr/bin/env python3
"""
Surgically relocate all 16 overlapping F.Cu footprints across the 7 affected
active robot PCBs and re-terminate their connected copper trace endpoints.

Pure Python 3 stdlib only. Never alters stackup, Edge.Cuts, or unaffected footprints.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts"))
import pcb_zone_silkscreen_and_renderer as zr  # noqa: E402

# Verified non-overlapping target placements: {rel_pcb_path: {ref: (new_x, new_y, new_rot_deg)}}
MOVES: Dict[str, Dict[str, Tuple[float, float, float]]] = {
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb": {
        "C_EX1": (25.8, 44.8, 0.0),
        "C_EX2": (29.2, 44.8, 0.0),
        "Y_ECAT": (27.5, 48.2, 0.0),
    },
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb": {
        "C_EX1": (25.8, 44.8, 0.0),
        "C_EX2": (29.2, 44.8, 0.0),
        "Y_ECAT": (27.5, 48.2, 0.0),
    },
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb": {
        "R_G_DSG2": (87.2, 38.5, 0.0),
    },
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb": {
        "R_G_DSG2": (87.2, 38.5, 0.0),
    },
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb": {
        "D_TVS48": (36.4, 56.5, 0.0),
        "C_48_HF1": (28.0, 41.5, 90.0),
        "J_SWD_MCU": (12.1, 42.5, 0.0),
        "D_SWD_ESD": (12.6, 34.5, 0.0),
    },
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb": {
        "D_SWD_ESD": (29.9, 24.1, 0.0),
        "C_SNUB_B": (22.0, 63.5, 0.0),
    },
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb": {
        "R_BRK_DUMP2": (104.95, 41.8, 0.0),
        "R_BRK_DUMP3": (104.95, 46.2, 0.0),
        "R_BRK_DUMP4": (110.9, 29.4, 90.0),
        "L_3V3": (20.9, 27.7, 0.0),
        "R_3V3_FB1": (16.5, 34.4, 0.0),
        "R_3V3_FB2": (16.5, 36.0, 0.0),
    },
}


def _rot_pt(dx: float, dy: float, deg: float) -> Tuple[float, float]:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (dx * c + dy * s, -dx * s + dy * c)


def _iter_top_spans(txt: str, tag: str) -> List[Tuple[int, int, str]]:
    pat = re.compile(rf"^\t\({re.escape(tag)}(?:\s|$)", re.M)
    spans: List[Tuple[int, int, str]] = []
    n = len(txt)
    pos = 0
    while True:
        m = pat.search(txt, pos)
        if not m:
            break
        start = m.start() + 1
        depth = 0
        in_str = False
        i = start
        while i < n:
            c = txt[i]
            if c == '"' and (i == 0 or txt[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        spans.append((start, i + 1, txt[start : i + 1]))
                        pos = i + 1
                        break
            i += 1
        else:
            break
    return spans


def _extract_fp_pads_local(blk: str) -> List[Tuple[str, float, float, float, str]]:
    """Return list of (pad_num, local_x, local_y, pad_rot_opt, net_name)."""
    out = []
    for pblk in blk.split("\n\t\t(pad ")[1:]:
        mp = re.match(r'"([^"]*)"', pblk)
        pat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", pblk)
        mnet = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', pblk)
        if mp and pat:
            out.append((
                mp.group(1),
                float(pat.group(1)),
                float(pat.group(2)),
                float(pat.group(3)) if pat.group(3) else math.nan,
                mnet.group(1) if mnet else "",
            ))
    return out


def _update_fp_block(blk: str, new_x: float, new_y: float, new_rot: float, old_rot: float) -> str:
    rot_str = f" {new_rot:g}" if abs(new_rot) > 1e-6 else ""
    blk2, n = re.subn(
        r"(\n\t\t\(at\s+)[-\d.]+\s+[-\d.]+(?:\s+[-\d.]+)?(\))",
        rf"\g<1>{new_x:.3f} {new_y:.3f}{rot_str}\g<2>",
        blk,
        count=1,
    )
    if n != 1:
        raise RuntimeError(f"Failed to update footprint (at ...) in block: {blk[:120]}")
    # If rotation changed, also shift pad-level absolute angles by delta_rot
    delta = new_rot - old_rot
    if abs(delta) > 1e-6:
        parts = blk2.split("\n\t\t(pad ")
        for idx in range(1, len(parts)):
            p = parts[idx]
            def _shift_pad_at(m: re.Match) -> str:
                px, py = m.group(1), m.group(2)
                if m.group(3) is not None:
                    ang = float(m.group(3)) + delta
                    # normalize to (-180, 180]
                    while ang > 180.0:
                        ang -= 360.0
                    while ang <= -180.0:
                        ang += 360.0
                    return f"(at {px} {py} {ang:g})"
                return m.group(0)
            parts[idx] = re.sub(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", _shift_pad_at, p, count=1)
        blk2 = "\n\t\t(pad ".join(parts)
    return blk2


def apply_moves_to_pcb(pcb_path: Path, move_map: Dict[str, Tuple[float, float, float]]) -> Dict[str, object]:
    txt = pcb_path.read_text(encoding="utf-8", errors="replace")
    pad_relocs: List[Tuple[str, float, float, float, float]] = []  # (net, old_x, old_y, new_x, new_y)

    # 1. Update footprint blocks in reverse offset order
    replacements: List[Tuple[int, int, str]] = []
    moved_refs = []
    for s, e, blk in _iter_top_spans(txt, "footprint"):
        mref = re.search(r'\(property\s+"Reference"\s+"([^"]*)"', blk)
        ref = mref.group(1) if mref else ""
        if ref not in move_map:
            continue
        mat = re.search(r"\n\t\t\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        if not mat:
            raise RuntimeError(f"No (at) in {ref} of {pcb_path}")
        ox, oy = float(mat.group(1)), float(mat.group(2))
        orot = float(mat.group(3)) if mat.group(3) else 0.0
        nx, ny, nrot = move_map[ref]
        for _, lx, ly, _, net in _extract_fp_pads_local(blk):
            odx, ody = _rot_pt(lx, ly, orot)
            ndx, ndy = _rot_pt(lx, ly, nrot)
            if net:
                pad_relocs.append((net, ox + odx, oy + ody, nx + ndx, ny + ndy))
        replacements.append((s, e, _update_fp_block(blk, nx, ny, nrot, orot)))
        moved_refs.append(ref)

    missing = set(move_map.keys()) - set(moved_refs)
    if missing:
        raise RuntimeError(f"Missing footprints in {pcb_path}: {sorted(missing)}")

    # Apply footprint replacements
    for s, e, new_blk in sorted(replacements, key=lambda t: t[0], reverse=True):
        txt = txt[:s] + new_blk + txt[e:]

    # 2. Re-terminate any copper segment endpoints sitting on moved pads
    seg_updates = 0
    seg_repls: List[Tuple[int, int, str]] = []
    for s, e, blk in _iter_top_spans(txt, "segment"):
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', blk)
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", blk)
        if not (mn and ms and me):
            continue
        net = mn.group(1)
        x1, y1 = float(ms.group(1)), float(ms.group(2))
        x2, y2 = float(me.group(1)), float(me.group(2))
        nx1, ny1, nx2, ny2 = x1, y1, x2, y2
        changed = False
        best_s = 0.25
        for pnet, ox, oy, px, py in pad_relocs:
            if pnet == net:
                d = math.hypot(x1 - ox, y1 - oy)
                if d < best_s:
                    best_s = d
                    nx1, ny1 = px, py
                    changed = True
        best_e = 0.25
        for pnet, ox, oy, px, py in pad_relocs:
            if pnet == net:
                d = math.hypot(x2 - ox, y2 - oy)
                if d < best_e:
                    best_e = d
                    nx2, ny2 = px, py
                    changed = True
        if changed:
            nb = re.sub(r"\(start\s+[-\d.]+\s+[-\d.]+\)", f"(start {nx1:.3f} {ny1:.3f})", blk, count=1)
            nb = re.sub(r"\(end\s+[-\d.]+\s+[-\d.]+\)", f"(end {nx2:.3f} {ny2:.3f})", nb, count=1)
            seg_repls.append((s, e, nb))
            seg_updates += 1

    for s, e, new_blk in sorted(seg_repls, key=lambda t: t[0], reverse=True):
        txt = txt[:s] + new_blk + txt[e:]

    if txt.count("(") != txt.count(")"):
        raise RuntimeError(f"Unbalanced parentheses after relocating footprints in {pcb_path}")

    pcb_path.write_text(txt, encoding="utf-8")

    # Verify zero courtyard overlaps across all F.Cu footprints
    b = zr.parse_kicad_pcb(pcb_path)
    fps = [fp for fp in b.footprints if fp.layer.startswith("F") and not fp.ref.upper().startswith("FID")]
    overlaps = []
    for i in range(len(fps)):
        ax0, ay0, ax1, ay1 = fps[i].body_bbox
        for j in range(i + 1, len(fps)):
            cx0, cy0, cx1, cy1 = fps[j].body_bbox
            ox = min(ax1, cx1) - max(ax0, cx0)
            oy = min(ay1, cy1) - max(ay0, cy0)
            if ox > 0.30 and oy > 0.30:
                overlaps.append((fps[i].ref, fps[j].ref, round(ox, 2), round(oy, 2)))

    return {
        "board": str(pcb_path.relative_to(REPO_ROOT)),
        "moved_refs": sorted(moved_refs),
        "segments_updated": seg_updates,
        "remaining_overlaps": overlaps,
    }


def main() -> int:
    results = []
    for rel, mmap in MOVES.items():
        results.append(apply_moves_to_pcb(REPO_ROOT / rel, mmap))
    all_zero = all(len(r["remaining_overlaps"]) == 0 for r in results)
    print(json.dumps({"all_zero_overlaps": all_zero, "results": results}, indent=2))
    return 0 if all_zero else 1


if __name__ == "__main__":
    raise SystemExit(main())
