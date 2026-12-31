#!/usr/bin/env python3
"""Clean-Room Build123d ECAD<->MCAD STEP Fit & Enclosure Clearance Validator.

Pure Python 3 standard library imports ONLY at module top-level.
OCCT/Build123d geometry calls lazily import `build123d` inside functions.

Subcommands:
  fdm-defaults
  probe    <board.step> [--json-out <path>]
  validate <enclosure.step> --board <board.step>
           [--translate x,y,z] [--rotate rx,ry,rz]
           [--expected-solids 1] [--locate] [--max-chunks 15]
           [--port-box name:x0,y0,z0,x1,y1,z1 ...]
           [--clearance-tol-mm3 0.01] [--check-port-clear]
           [--json-out <path>]

Clean-room original implementation for gait-robot mechanical/electrical integration.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


FDM_ENCLOSURE_DEFAULTS: Dict[str, Any] = {
    "slip_fit_clearance_mm": 0.35,
    "snap_bead_interference_mm": 0.35,
    "lead_in_chamfer_mm": 0.9,
    "pcb_radial_clearance_mm": 0.7,
    "pcb_radial_clearance_range_mm": [0.6, 0.8],
    "min_structural_wall_mm": 1.8,
    "min_ip54_gasket_wall_mm": 2.5,
    "pocket_rules": {
        "rectangular_cells_and_pcbs": (
            "Use rounded-rectangle pockets (corner_radius <= 0.25 * min(W, H)), "
            "never full-width stadium slots, so corners seat without crushing cells."
        ),
        "internal_tall_components": (
            "Relieve interior capacitors, inductors, and tall connectors with internal "
            "blind pockets rather than through-holes; reserve through-wall cutouts "
            "strictly for Z-specific external mating ports to preserve IP54 sealing."
        ),
    },
}


def _round_bbox(bb: Any, digits: int = 3) -> Dict[str, Any]:
    x0, y0, z0 = float(bb.min.X), float(bb.min.Y), float(bb.min.Z)
    x1, y1, z1 = float(bb.max.X), float(bb.max.Y), float(bb.max.Z)
    return {
        "x0": round(x0, digits),
        "y0": round(y0, digits),
        "z0": round(z0, digits),
        "x1": round(x1, digits),
        "y1": round(y1, digits),
        "z1": round(z1, digits),
        "dx": round(x1 - x0, digits),
        "dy": round(y1 - y0, digits),
        "dz": round(z1 - z0, digits),
        "cx": round(0.5 * (x0 + x1), digits),
        "cy": round(0.5 * (y0 + y1), digits),
        "cz": round(0.5 * (z0 + z1), digits),
    }


def _aabb_overlaps(a: Any, b: Any, tol: float = 1e-4) -> bool:
    return (
        a.max.X > b.min.X + tol
        and a.min.X < b.max.X - tol
        and a.max.Y > b.min.Y + tol
        and a.min.Y < b.max.Y - tol
        and a.max.Z > b.min.Z + tol
        and a.min.Z < b.max.Z - tol
    )


def _safe_volume(shape: Any) -> float:
    try:
        solids = shape.solids() if hasattr(shape, "solids") else []
        if solids:
            return float(sum(max(0.0, float(s.volume)) for s in solids))
        return float(max(0.0, float(shape.volume)))
    except Exception:
        return 0.0


def _safe_valid(solid: Any) -> bool:
    try:
        v = solid.is_valid
        return bool(v() if callable(v) else v)
    except Exception:
        return False


def _parse_vec3(raw: Optional[str]) -> Tuple[float, float, float]:
    if not raw:
        return (0.0, 0.0, 0.0)
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 3:
        raise ValueError(f"Expected 'x,y,z' triple, got {raw!r}")
    return (float(parts[0]), float(parts[1]), float(parts[2]))


def _parse_port_box(raw: str) -> Dict[str, Any]:
    if ":" not in raw:
        raise ValueError(f"Port box must be 'name:x0,y0,z0,x1,y1,z1', got {raw!r}")
    name, coords_raw = raw.split(":", 1)
    vals = [float(p.strip()) for p in coords_raw.split(",")]
    if len(vals) != 6:
        raise ValueError(f"Port box coordinates must have 6 floats, got {raw!r}")
    x0, y0, z0, x1, y1, z1 = vals
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        raise ValueError(f"Port box must have positive extents (x1>x0, y1>y0, z1>z0): {raw!r}")
    return {
        "name": name.strip(),
        "x0": x0,
        "y0": y0,
        "z0": z0,
        "x1": x1,
        "y1": y1,
        "z1": z1,
    }


def _transform_solids(
    solids: Sequence[Any],
    translate: Tuple[float, float, float],
    rotate: Tuple[float, float, float],
) -> List[Any]:
    import build123d as bd  # noqa: PLC0415

    rx, ry, rz = rotate
    tx, ty, tz = translate
    loc = bd.Location((tx, ty, tz), (rx, ry, rz))
    if (tx, ty, tz) == (0.0, 0.0, 0.0) and (rx, ry, rz) == (0.0, 0.0, 0.0):
        return list(solids)
    out: List[Any] = []
    for s in solids:
        out.append(s.moved(loc))
    return out


def probe_board_step(board_step: Path, edge_margin_mm: float = 2.0, top_n: int = 10) -> Dict[str, Any]:
    """Measure real PCB STEP geometry: overall bbox, substrate slab, tall parts, edge connectors."""
    import build123d as bd  # noqa: PLC0415

    if not board_step.exists():
        raise FileNotFoundError(f"STEP file not found: {board_step}")

    shape = bd.import_step(str(board_step))
    solids = list(shape.solids())
    if not solids:
        raise RuntimeError(f"No solids found in STEP file: {board_step}")

    overall = _round_bbox(shape.bounding_box())
    valid_count = 0
    invalid_indices: List[int] = []
    entries: List[Dict[str, Any]] = []

    for idx, s in enumerate(solids):
        ok = _safe_valid(s)
        if ok:
            valid_count += 1
        else:
            invalid_indices.append(idx)
        bb = s.bounding_box()
        info = _round_bbox(bb)
        vol = round(_safe_volume(s), 3)
        entries.append({"idx": idx, "valid": ok, "vol_mm3": vol, "bbox": info})

    # Detect substrate slab: largest XY footprint among thin planar solids (thickness 0.6..3.2 mm)
    slab_candidates = []
    for e in entries:
        b = e["bbox"]
        area_xy = b["dx"] * b["dy"]
        if 0.6 <= b["dz"] <= 3.2 and area_xy > 100.0:
            slab_candidates.append((area_xy, e))
    if not slab_candidates:
        # Fallback: pick largest overall XY footprint solid
        slab_candidates = [(e["bbox"]["dx"] * e["bbox"]["dy"], e) for e in entries]
    slab_candidates.sort(key=lambda pair: pair[0], reverse=True)
    slab = slab_candidates[0][1]
    sb = slab["bbox"]

    pcb_z0, pcb_z1 = sb["z0"], sb["z1"]
    pcb_x0, pcb_x1 = sb["x0"], sb["x1"]
    pcb_y0, pcb_y1 = sb["y0"], sb["y1"]

    top_parts: List[Dict[str, Any]] = []
    bottom_parts: List[Dict[str, Any]] = []
    edge_connectors: List[Dict[str, Any]] = []
    switch_candidates: List[Dict[str, Any]] = []

    for e in entries:
        if e["idx"] == slab["idx"]:
            continue
        b = e["bbox"]
        h_top = round(b["z1"] - pcb_z1, 3)
        d_bot = round(pcb_z0 - b["z0"], 3)
        if h_top > 0.2:
            top_parts.append({
                "solid_idx": e["idx"],
                "height_above_pcb_mm": h_top,
                "vol_mm3": e["vol_mm3"],
                "bbox": b,
            })
        if d_bot > 0.2:
            bottom_parts.append({
                "solid_idx": e["idx"],
                "depth_below_pcb_mm": d_bot,
                "vol_mm3": e["vol_mm3"],
                "bbox": b,
            })

        edges: List[str] = []
        overhangs: Dict[str, float] = {}
        for label, dist_out in (
            ("X-", pcb_x0 - b["x0"]),
            ("X+", b["x1"] - pcb_x1),
            ("Y-", pcb_y0 - b["y0"]),
            ("Y+", b["y1"] - pcb_y1),
        ):
            if dist_out >= -edge_margin_mm:
                # Ignore tiny flat pads/solder joints right on the edge with negligible height
                if max(h_top, d_bot) >= 2.0 or dist_out > 0.2:
                    edges.append(label)
                    overhangs[label] = round(dist_out, 3)
        if edges:
            edge_connectors.append({
                "solid_idx": e["idx"],
                "edges": edges,
                "overhang_mm": overhangs,
                "height_above_pcb_mm": max(0.0, h_top),
                "depth_below_pcb_mm": max(0.0, d_bot),
                "vol_mm3": e["vol_mm3"],
                "bbox": b,
            })
            # Small-to-medium perimeter body with noticeable protrusion -> potential tact/slide switch
            max_span = max(b["dx"], b["dy"])
            if 2.0 <= max_span <= 14.0 and 1.5 <= max(h_top, d_bot) <= 10.0 and e["vol_mm3"] <= 900.0:
                switch_candidates.append({
                    "solid_idx": e["idx"],
                    "edges": edges,
                    "height_above_pcb_mm": max(0.0, h_top),
                    "vol_mm3": e["vol_mm3"],
                    "bbox": b,
                })

    top_parts.sort(key=lambda r: r["height_above_pcb_mm"], reverse=True)
    bottom_parts.sort(key=lambda r: r["depth_below_pcb_mm"], reverse=True)
    edge_connectors.sort(
        key=lambda r: (max(r["overhang_mm"].values()), r["vol_mm3"]),
        reverse=True,
    )

    return {
        "file": str(board_step),
        "solid_count": len(solids),
        "valid_solids": valid_count,
        "invalid_solids": len(invalid_indices),
        "invalid_indices": invalid_indices,
        "overall_bbox_mm": overall,
        "detected_pcb_slab": {
            "solid_idx": slab["idx"],
            "thickness_mm": sb["dz"],
            "footprint_mm": [sb["dx"], sb["dy"]],
            "bbox": sb,
        },
        "max_top_height_mm": top_parts[0]["height_above_pcb_mm"] if top_parts else 0.0,
        "max_bottom_depth_mm": bottom_parts[0]["depth_below_pcb_mm"] if bottom_parts else 0.0,
        "top_tallest_components": top_parts[:top_n],
        "bottom_deepest_components": bottom_parts[:top_n],
        "edge_connectors_count": len(edge_connectors),
        "edge_connectors": edge_connectors[:20],
        "switch_candidates": switch_candidates[:12],
    }


def validate_enclosure_vs_board(
    enclosure_step: Path,
    board_step: Path,
    translate: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotate: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    expected_solids: int = 1,
    locate: bool = True,
    max_chunks: int = 15,
    port_boxes: Optional[Sequence[Dict[str, Any]]] = None,
    clearance_tol_mm3: float = 0.01,
    check_port_clear: bool = False,
) -> Dict[str, Any]:
    """Validate enclosure B-Rep hygiene, exact board interference (+ chunk bbox), and port cutouts."""
    import build123d as bd  # noqa: PLC0415

    if not enclosure_step.exists():
        raise FileNotFoundError(f"Enclosure STEP not found: {enclosure_step}")
    if not board_step.exists():
        raise FileNotFoundError(f"Board STEP not found: {board_step}")

    enc_shape = bd.import_step(str(enclosure_step))
    enc_solids = list(enc_shape.solids())
    enc_solid_reports: List[Dict[str, Any]] = []
    enc_invalid = 0
    for i, s in enumerate(enc_solids):
        ok = _safe_valid(s)
        if not ok:
            enc_invalid += 1
        enc_solid_reports.append({
            "idx": i,
            "valid": ok,
            "vol_mm3": round(_safe_volume(s), 4),
            "bbox": _round_bbox(s.bounding_box()),
        })

    solid_count_ok = len(enc_solids) == expected_solids

    brd_shape = bd.import_step(str(board_step))
    raw_brd_solids = list(brd_shape.solids())
    brd_solids = _transform_solids(raw_brd_solids, translate=translate, rotate=rotate)
    brd_bbs = [s.bounding_box() for s in brd_solids]
    enc_bbs = [s.bounding_box() for s in enc_solids]

    total_interference = 0.0
    chunks: List[Dict[str, Any]] = []
    aabb_pair_hits = 0

    for ei, es in enumerate(enc_solids):
        ebb = enc_bbs[ei]
        for bi, bs in enumerate(brd_solids):
            if not _aabb_overlaps(ebb, brd_bbs[bi]):
                continue
            aabb_pair_hits += 1
            try:
                inter = es & bs
            except Exception as exc:
                chunks.append({
                    "enclosure_solid_idx": ei,
                    "board_solid_idx": bi,
                    "vol_mm3": -1.0,
                    "error": f"OCCT intersect failed: {exc}",
                    "bbox": _round_bbox(brd_bbs[bi]),
                })
                continue
            iv = _safe_volume(inter)
            if iv > 1e-5:
                total_interference += iv
                if locate or iv > clearance_tol_mm3:
                    ibb = inter.bounding_box()
                    chunks.append({
                        "enclosure_solid_idx": ei,
                        "board_solid_idx": bi,
                        "vol_mm3": round(iv, 4),
                        "bbox": _round_bbox(ibb),
                    })

    chunks.sort(key=lambda c: (1 if c["vol_mm3"] < 0 else 0, c["vol_mm3"]), reverse=True)
    interference_ok = (total_interference <= clearance_tol_mm3) and all(c["vol_mm3"] >= 0 for c in chunks)

    port_results: List[Dict[str, Any]] = []
    ports_ok = True
    for pb in (port_boxes or []):
        dx = pb["x1"] - pb["x0"]
        dy = pb["y1"] - pb["y0"]
        dz = pb["z1"] - pb["z0"]
        cx = 0.5 * (pb["x0"] + pb["x1"])
        cy = 0.5 * (pb["y0"] + pb["y1"])
        cz = 0.5 * (pb["z0"] + pb["z1"])
        probe_solid = bd.Solid.make_box(dx, dy, dz).moved(bd.Location((pb["x0"], pb["y0"], pb["z0"])))
        pbb = probe_solid.bounding_box()

        brd_ov = 0.0
        hit_board_solids: List[int] = []
        for bi, bs in enumerate(brd_solids):
            if not _aabb_overlaps(pbb, brd_bbs[bi]):
                continue
            ov = _safe_volume(probe_solid & bs)
            if ov > 1e-5:
                brd_ov += ov
                hit_board_solids.append(bi)

        enc_ov = 0.0
        for ei, es in enumerate(enc_solids):
            if not _aabb_overlaps(pbb, enc_bbs[ei]):
                continue
            enc_ov += _safe_volume(probe_solid & es)

        aligned = brd_ov > 1e-3
        clear_wall = (not check_port_clear) or (enc_ov <= clearance_tol_mm3)
        status = "ALIGNED" if (aligned and clear_wall) else ("BLOCKED_BY_WALL" if aligned and not clear_wall else "MISS")
        if status != "ALIGNED":
            ports_ok = False

        port_results.append({
            "name": pb["name"],
            "status": status,
            "probe_bbox": {
                "x0": pb["x0"], "y0": pb["y0"], "z0": pb["z0"],
                "x1": pb["x1"], "y1": pb["y1"], "z1": pb["z1"],
                "cx": round(cx, 3), "cy": round(cy, 3), "cz": round(cz, 3),
            },
            "board_overlap_mm3": round(brd_ov, 4),
            "hit_board_solid_indices": hit_board_solids,
            "enclosure_blocked_mm3": round(enc_ov, 4),
        })

    ok = (enc_invalid == 0) and solid_count_ok and interference_ok and ports_ok
    return {
        "ok": ok,
        "enclosure_file": str(enclosure_step),
        "board_file": str(board_step),
        "board_transform": {
            "translate_mm": list(translate),
            "rotate_deg": list(rotate),
        },
        "enclosure_hygiene": {
            "solid_count": len(enc_solids),
            "expected_solids": expected_solids,
            "solid_count_ok": solid_count_ok,
            "invalid_solids": enc_invalid,
            "solids": enc_solid_reports,
        },
        "board_solid_count": len(brd_solids),
        "aabb_candidate_pairs": aabb_pair_hits,
        "interference_vol_mm3": round(total_interference, 4),
        "clearance_tol_mm3": clearance_tol_mm3,
        "interference_ok": interference_ok,
        "collision_chunks_count": len(chunks),
        "collision_chunks": chunks[:max_chunks],
        "port_checks_ok": ports_ok,
        "port_checks": port_results,
    }


def _write_json(data: Dict[str, Any], out_path: Optional[Path]) -> None:
    txt = json.dumps(data, indent=2, ensure_ascii=False)
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(txt, encoding="utf-8")
    print(txt)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Clean-room Build123d ECAD<->MCAD STEP probe & enclosure fit validator"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("fdm-defaults", help="Print verified FDM 3DP enclosure clearance defaults")

    p_probe = sub.add_parser("probe", help="Measure real PCB STEP bbox, slab Z, tall parts, edge connectors")
    p_probe.add_argument("board_step", type=Path)
    p_probe.add_argument("--edge-margin-mm", type=float, default=2.0)
    p_probe.add_argument("--top-n", type=int, default=10)
    p_probe.add_argument("--json-out", type=Path)

    p_val = sub.add_parser("validate", help="Validate enclosure solids, board interference (+ --locate), and ports")
    p_val.add_argument("enclosure_step", type=Path)
    p_val.add_argument("--board", type=Path, required=True)
    p_val.add_argument("--translate", type=str, default=None, help="Board translation 'x,y,z' in mm")
    p_val.add_argument("--rotate", type=str, default=None, help="Board XYZ Euler rotation 'rx,ry,rz' in deg")
    p_val.add_argument("--expected-solids", type=int, default=1, help="Expected solid count for enclosure")
    p_val.add_argument("--locate", action="store_true", help="Report exact bbox & volume of collision chunks")
    p_val.add_argument("--max-chunks", type=int, default=15)
    p_val.add_argument("--port-box", action="append", default=[], help="name:x0,y0,z0,x1,y1,z1")
    p_val.add_argument("--clearance-tol-mm3", type=float, default=0.01)
    p_val.add_argument("--check-port-clear", action="store_true", help="Fail if enclosure wall overlaps port box")
    p_val.add_argument("--json-out", type=Path)

    args = ap.parse_args(argv)

    if args.cmd == "fdm-defaults":
        _write_json(FDM_ENCLOSURE_DEFAULTS, None)
        return 0

    if args.cmd == "probe":
        rep = probe_board_step(args.board_step, edge_margin_mm=args.edge_margin_mm, top_n=args.top_n)
        _write_json(rep, args.json_out)
        return 0

    if args.cmd == "validate":
        port_boxes = [_parse_port_box(p) for p in args.port_box]
        rep = validate_enclosure_vs_board(
            enclosure_step=args.enclosure_step,
            board_step=args.board,
            translate=_parse_vec3(args.translate),
            rotate=_parse_vec3(args.rotate),
            expected_solids=args.expected_solids,
            locate=args.locate,
            max_chunks=args.max_chunks,
            port_boxes=port_boxes,
            clearance_tol_mm3=args.clearance_tol_mm3,
            check_port_clear=args.check_port_clear,
        )
        _write_json(rep, args.json_out)
        return 0 if rep["ok"] else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
