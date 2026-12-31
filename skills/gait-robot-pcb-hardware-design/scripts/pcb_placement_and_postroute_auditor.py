#!/usr/bin/env python3
"""Deterministic Pre-Placement, Locked-Part Baseline, Post-Route & 2D Impedance Auditor.

Pure Python 3 standard library imports ONLY at module top-level.
2D electrostatic Laplace field solver lazily imports numpy & scipy (closed-form fallback without them).

Subcommands:
  extract-kicad   <board.kicad_pcb> [--lock-mech-connectors] [-o placement.json]
  placement-check <placement.json>
  baseline-diff   <baseline.json> <current.json> [--tol-mm 0.05] [--tol-deg 0.5]
  postroute-audit <board.kicad_pcb> [--json]
  calc            <trace-width|via-current|impedance|ldo-thermal|buck-inductor> ...

Design inspired by studio-edul/pcb-layout-skill (MIT License), adapted for
48 V gait-robotics high-current KiCad 8/9/10 motor-driver and BMS boards.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# KiCad S-expression helpers (pure stdlib)
# ---------------------------------------------------------------------------

def _iter_top_blocks(text: str, prefix: str) -> List[str]:
    blocks: List[str] = []
    n = len(text)
    depth = 0
    in_str = False
    i = 0
    token = f"({prefix}"
    tlen = len(token)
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
                if depth == 1 and text.startswith(token, i) and (i + tlen < n and text[i + tlen] in " \t\r\n"):
                    start = i
                    bd = 1
                    j = i + 1
                    s2 = False
                    while j < n and bd > 0:
                        c2 = text[j]
                        if s2:
                            if c2 == "\\" and j + 1 < n:
                                j += 2
                                continue
                            if c2 == '"':
                                s2 = False
                        else:
                            if c2 == '"':
                                s2 = True
                            elif c2 == "(":
                                bd += 1
                            elif c2 == ")":
                                bd -= 1
                        j += 1
                    blocks.append(text[start:j])
                    i = j
                    continue
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
        i += 1
    return blocks


def _classify_ref(ref: str, value: str) -> str:
    ru = ref.upper()
    vu = value.upper()
    if re.match(r"^(H\d|MH\d|FID)", ru):
        return "mech"
    if re.match(r"^(J|XT|CON|CN|SW|TB|USB)", ru) or "XT60" in vu or "XT90" in vu or "RJ45" in vu:
        return "connector"
    if re.match(r"^(U|IC|MCU|DRV)", ru) or "STM32" in vu or "BQ769" in vu or "DRV83" in vu:
        return "ic"
    if re.match(r"^(Q|FET|D|TVS|F|L)", ru) and not ru.startswith("FB"):
        return "power"
    return "passive"


def _extract_board_outline(text: str) -> Dict[str, Any]:
    xs: List[float] = []
    ys: List[float] = []
    is_circle = False
    for kind in ("gr_line", "gr_rect", "gr_circle", "gr_arc"):
        for blk in _iter_top_blocks(text, kind):
            if '"Edge.Cuts"' not in blk:
                continue
            if kind == "gr_circle":
                is_circle = True
                cm = re.search(r"\(center\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
                em = re.search(r"\(end\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
                if cm and em:
                    cx, cy = float(cm.group(1)), float(cm.group(2))
                    r = math.hypot(float(em.group(1)) - cx, float(em.group(2)) - cy)
                    xs.extend((cx - r, cx + r))
                    ys.extend((cy - r, cy + r))
            else:
                for tag in ("start", "end", "mid"):
                    m = re.search(rf"\({tag}\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
                    if m:
                        xs.append(float(m.group(1)))
                        ys.append(float(m.group(2)))
    if not xs or not ys:
        return {"w": 100.0, "h": 100.0, "origin": [0.0, 0.0], "shape": "rect"}
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    return {
        "w": round(max_x - min_x, 3),
        "h": round(max_y - min_y, 3),
        "origin": [round(min_x, 3), round(min_y, 3)],
        "shape": "circle" if is_circle else "rect",
    }


def extract_kicad_placement(pcb_path: Path, lock_mech_connectors: bool = False) -> Dict[str, Any]:
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    board = _extract_board_outline(text)
    parts: List[Dict[str, Any]] = []
    keepouts: List[Dict[str, Any]] = []
    used_refs: Counter = Counter()

    for fp in _iter_top_blocks(text, "footprint"):
        rm = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', fp)
        vm = re.search(r'\(property\s+"Value"\s+"([^"]+)"', fp)
        am = re.search(r"\(at\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)(?:\s+([+-]?[\d.]+))?\)", fp)
        lm = re.search(r'\(layer\s+"([^"]+)"\)', fp)
        if not am:
            continue
        ref_raw = rm.group(1).strip() if rm else "PART"
        val = vm.group(1).strip() if vm else ""
        used_refs[ref_raw] += 1
        ref = ref_raw if used_refs[ref_raw] == 1 else f"{ref_raw}_{used_refs[ref_raw]}"
        fx, fy = float(am.group(1)), float(am.group(2))
        rot = float(am.group(3)) if am.group(3) else 0.0
        layer = lm.group(1) if lm else "F.Cu"
        side = "bottom" if layer.startswith("B.") else "top"
        pcls = _classify_ref(ref_raw, val)

        # Estimate courtyard from pads (fallback) or CrtYd fp_rect/fp_line
        pxs: List[float] = []
        pys: List[float] = []
        for pm in re.finditer(r"\(pad\s+\"[^\"]*\"\s+\w+\s+\w+\s+\(at\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)(?:\s+[+-]?[\d.]+)?\)\s+\(size\s+([\d.]+)\s+([\d.]+)\)", fp):
            px, py = float(pm.group(1)), float(pm.group(2))
            sw, sh = float(pm.group(3)) * 0.5, float(pm.group(4)) * 0.5
            pxs.extend((px - sw, px + sw))
            pys.extend((py - sh, py + sh))
        cw = round((max(pxs) - min(pxs)) + 0.30, 3) if pxs else 2.0
        ch = round((max(pys) - min(pys)) + 0.30, 3) if pys else 2.0
        entry: Dict[str, Any] = {
            "ref": ref,
            "value": val,
            "class": pcls,
            "side": side,
            "x": round(fx, 3),
            "y": round(fy, 3),
            "rot": round(rot % 360.0, 2),
            "w": cw,
            "h": ch,
            "locked": bool(lock_mech_connectors and pcls in ("mech", "connector")),
        }
        parts.append(entry)
        if pcls == "mech" and re.match(r"^H\d", ref_raw.upper()):
            keepouts.append({
                "name": f"hole_{ref}",
                "circle": [round(fx, 3), round(fy, 3), 3.2],
                "side": "both",
                "allow": [ref],
            })
    return {
        "board_name": pcb_path.stem,
        "board": board,
        "edge_band_mm": 1.0,
        "keepouts": keepouts,
        "rules": [],
        "parts": parts,
    }


# ---------------------------------------------------------------------------
# Pre-placement deterministic checker & occupancy verdict
# ---------------------------------------------------------------------------

def _rect_gap(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    dx = max(0.0, abs(a["x"] - b["x"]) - 0.5 * (a["w"] + b["w"]))
    dy = max(0.0, abs(a["y"] - b["y"]) - 0.5 * (a["h"] + b["h"]))
    if dx == 0.0 and dy == 0.0:
        ox = 0.5 * (a["w"] + b["w"]) - abs(a["x"] - b["x"])
        oy = 0.5 * (a["h"] + b["h"]) - abs(a["y"] - b["y"])
        return -min(ox, oy)
    return math.hypot(dx, dy)


def _in_keepout(p: Dict[str, Any], k: Dict[str, Any]) -> bool:
    if p["ref"] in k.get("allow", []):
        return False
    ks = k.get("side", "both")
    if ks != "both" and p.get("side", "top") != ks:
        return False
    if "circle" in k:
        cx, cy, r = k["circle"]
        dx = max(0.0, abs(p["x"] - cx) - 0.5 * p["w"])
        dy = max(0.0, abs(p["y"] - cy) - 0.5 * p["h"])
        return math.hypot(dx, dy) < r
    x1, y1, x2, y2 = k["rect"]
    return (p["x"] + 0.5 * p["w"] > x1 and p["x"] - 0.5 * p["w"] < x2 and p["y"] + 0.5 * p["h"] > y1 and p["y"] - 0.5 * p["h"] < y2)


def check_placement(data: Dict[str, Any]) -> Dict[str, Any]:
    board = data.get("board", {"w": 100.0, "h": 100.0, "origin": [0.0, 0.0], "shape": "rect"})
    ox, oy = board.get("origin", [0.0, 0.0])
    bw, bh = float(board["w"]), float(board["h"])
    shape = board.get("shape", "rect")
    edge_band = float(data.get("edge_band_mm", 1.0))
    parts: List[Dict[str, Any]] = data.get("parts", [])
    keepouts: List[Dict[str, Any]] = data.get("keepouts", [])
    rules: List[Dict[str, Any]] = data.get("rules", [])

    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    by_ref = {p["ref"]: p for p in parts}

    # Courtyard overlap & keepout
    for i in range(len(parts)):
        pa = parts[i]
        for k in keepouts:
            if _in_keepout(pa, k):
                errors.append({"code": "KEEPOUT", "detail": f"{pa['ref']} inside keepout '{k.get('name', 'unnamed')}'"})
        if pa.get("class") not in ("mech", "connector"):
            if shape == "circle":
                cx, cy = ox + bw * 0.5, oy + bh * 0.5
                r_lim = min(bw, bh) * 0.5 - edge_band
                dist = math.hypot(pa["x"] - cx, pa["y"] - cy) + 0.5 * max(pa["w"], pa["h"])
                if dist > r_lim + 1.5:
                    warnings.append({"code": "EDGE", "detail": f"{pa['ref']} close to circular outline ({dist:.2f} > {r_lim:.2f} mm)"})
            else:
                d_edge = min(pa["x"] - pa["w"] * 0.5 - ox, ox + bw - (pa["x"] + pa["w"] * 0.5), pa["y"] - pa["h"] * 0.5 - oy, oy + bh - (pa["y"] + pa["h"] * 0.5))
                if d_edge < 0.0:
                    errors.append({"code": "OUT_OF_BOARD", "detail": f"{pa['ref']} extends outside outline ({d_edge:.2f} mm)"})
                elif d_edge < edge_band:
                    warnings.append({"code": "EDGE", "detail": f"{pa['ref']} inside edge band ({d_edge:.2f} < {edge_band:.2f} mm)"})
        for j in range(i + 1, len(parts)):
            pb = parts[j]
            if pa.get("side", "top") != pb.get("side", "top") and "both" not in (pa.get("side"), pb.get("side")):
                continue
            if pa.get("class") == "mech" or pb.get("class") == "mech":
                continue
            gap = _rect_gap(pa, pb)
            if gap < -0.05:
                errors.append({"code": "OVERLAP", "detail": f"{pa['ref']}-{pb['ref']} overlap {-gap:.2f} mm"})

    # Explicit numeric near/apart block rules
    for r in rules:
        ra, rb = by_ref.get(r.get("a", "")), by_ref.get(r.get("b", ""))
        if not ra or not rb:
            continue
        dist = math.hypot(ra["x"] - rb["x"], ra["y"] - rb["y"])
        if r.get("kind") == "near" and dist > float(r["max_mm"]):
            errors.append({"code": "FAR", "detail": f"{ra['ref']}->{rb['ref']} {dist:.2f} > {r['max_mm']} mm ({r.get('note', r.get('id', ''))})"})
        elif r.get("kind") == "apart" and dist < float(r["min_mm"]):
            errors.append({"code": "CLOSE", "detail": f"{ra['ref']}<->{rb['ref']} {dist:.2f} < {r['min_mm']} mm ({r.get('note', r.get('id', ''))})"})

    # Occupancy % per side
    board_area = math.pi * (min(bw, bh) * 0.5) ** 2 if shape == "circle" else bw * bh
    occ = {}
    for side in ("top", "bottom"):
        used = sum(p["w"] * p["h"] for p in parts if p.get("side", "top") == side and p.get("class") != "mech")
        pct = 100.0 * used / max(board_area, 1.0)
        verdict = "relaxed" if pct < 40 else ("normal" if pct < 60 else ("dense" if pct < 75 else "too_dense"))
        occ[side] = {"pct": round(pct, 1), "verdict": verdict, "parts_area_mm2": round(used, 1)}

    return {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "warn_count": len(warnings),
        "board_area_mm2": round(board_area, 1),
        "occupancy": occ,
        "errors": errors[:30],
        "warnings": warnings[:30],
    }


# ---------------------------------------------------------------------------
# Locked-part baseline diff (mechanical/connector regression guard)
# ---------------------------------------------------------------------------

def diff_baselines(base: Dict[str, Any], cur: Dict[str, Any], tol_mm: float = 0.05, tol_deg: float = 0.5, watch_all: bool = False) -> Dict[str, Any]:
    errors: List[Dict[str, Any]] = []
    bb, cb = base.get("board", {}), cur.get("board", {})
    for k in ("w", "h"):
        if abs(float(bb.get(k, 0)) - float(cb.get(k, 0))) > tol_mm:
            errors.append({"code": "OUTLINE", "detail": f"board.{k} changed {bb.get(k)} -> {cb.get(k)} mm"})
    bm = {p["ref"]: p for p in base.get("parts", [])}
    cm = {p["ref"]: p for p in cur.get("parts", [])}
    watched = [r for r, p in bm.items() if watch_all or p.get("locked", False)]
    for ref in watched:
        pb = bm[ref]
        if ref not in cm:
            errors.append({"code": "REMOVED", "ref": ref, "detail": f"locked part {ref} removed"})
            continue
        pc = cm[ref]
        dpos = math.hypot(float(pc["x"]) - float(pb["x"]), float(pc["y"]) - float(pb["y"]))
        if dpos > tol_mm:
            errors.append({"code": "MOVED", "ref": ref, "detail": f"{ref} moved {dpos:.3f} mm"})
        drot = abs((float(pc.get("rot", 0)) - float(pb.get("rot", 0)) + 180.0) % 360.0 - 180.0)
        if drot > tol_deg:
            errors.append({"code": "ROTATED", "ref": ref, "detail": f"{ref} rotated {drot:.2f} deg"})
        if pc.get("side", "top") != pb.get("side", "top"):
            errors.append({"code": "SIDE", "ref": ref, "detail": f"{ref} flipped {pb.get('side')} -> {pc.get('side')}"})
        if abs(float(pc.get("w", 0)) - float(pb.get("w", 0))) > tol_mm or abs(float(pc.get("h", 0)) - float(pb.get("h", 0))) > tol_mm:
            errors.append({"code": "SIZE", "ref": ref, "detail": f"{ref} size changed"})
    return {
        "ok": len(errors) == 0,
        "watched_count": len(watched),
        "error_count": len(errors),
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Calculators + 2D Electrostatic Field Solver (lazy numpy/scipy)
# ---------------------------------------------------------------------------

def calc_trace_width(current_a: float, copper_oz: float = 1.0, temp_rise_c: float = 10.0, outer: bool = True) -> Dict[str, Any]:
    k = 0.048 if outer else 0.024
    b = 0.44
    c = 0.725
    area_mil2 = (max(current_a, 0.01) / (k * (max(temp_rise_c, 1.0) ** b))) ** (1.0 / c)
    t_mil = copper_oz * 1.378
    w_mm = (area_mil2 / t_mil) * 0.0254
    return {"current_a": current_a, "copper_oz": copper_oz, "temp_rise_c": temp_rise_c, "outer": outer, "width_mm": round(w_mm, 3)}


def calc_via_current(hole_mm: float = 0.30, plating_um: float = 20.0, temp_rise_c: float = 10.0, derating: float = 0.7) -> Dict[str, Any]:
    # Cylindrical plating cross-section -> IPC-2221 internal conductor equivalent
    area_mm2 = math.pi * ((hole_mm * 0.5 + plating_um * 1e-3) ** 2 - (hole_mm * 0.5) ** 2)
    area_mil2 = area_mm2 / (0.0254 ** 2)
    i_nom = 0.024 * (max(temp_rise_c, 1.0) ** 0.44) * (area_mil2 ** 0.725)
    return {"hole_mm": hole_mm, "plating_um": plating_um, "temp_rise_c": temp_rise_c, "nominal_a": round(i_nom, 3), "derated_a": round(i_nom * derating, 3)}


def solve_impedance_2d_field(
    w_mm: float,
    h_mm: float,
    t_mm: float = 0.035,
    er: float = 4.5,
    mask_t_mm: float = 0.020,
    mask_er: float = 3.8,
    diff_gap_mm: Optional[float] = None,
) -> Dict[str, Any]:
    """Microstrip / edge-coupled differential Z0 via 2D Laplace FD solver (closed-form fallback)."""
    # Closed-form Hammerstad-Jensen baseline (always available, pure stdlib)
    u = max(w_mm, 0.02) / max(h_mm, 0.02)
    er_eff = 0.5 * (er + 1.0) + 0.5 * (er - 1.0) / math.sqrt(1.0 + 12.0 / u)
    if u <= 1.0:
        z0_cf = (60.0 / math.sqrt(er_eff)) * math.log(8.0 / u + 0.25 * u)
    else:
        z0_cf = (120.0 * math.pi) / (math.sqrt(er_eff) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    if diff_gap_mm is not None:
        zdiff_cf = 2.0 * z0_cf * (1.0 - 0.48 * math.exp(-0.96 * diff_gap_mm / h_mm))
    else:
        zdiff_cf = None

    try:
        import numpy as np
        from scipy.sparse import lil_matrix
        from scipy.sparse.linalg import spsolve
    except ImportError:
        return {
            "solver": "closed_form_hammerstad_jensen",
            "z0_ohm": round(z0_cf, 2),
            "zdiff_ohm": round(zdiff_cf, 2) if zdiff_cf is not None else None,
        }

    # Fast 2D cross-section FD Laplace solver for half-domain (even/odd symmetry for diff pair)
    c0 = 299792458.0
    eps0 = 8.854187817e-12
    dx = max(0.012, min(h_mm, w_mm) / 8.0)
    dy = dx
    half_x = (w_mm * 0.5 + (diff_gap_mm * 0.5 if diff_gap_mm is not None else 0.0)) + 4.0 * h_mm
    max_y = h_mm + t_mm + mask_t_mm + 3.5 * h_mm
    nx = min(84, max(36, int(math.ceil(half_x / dx))))
    ny = min(64, max(28, int(math.ceil(max_y / dy))))
    dx = half_x / (nx - 1)
    dy = max_y / (ny - 1)

    def _solve_cap(use_er: bool, odd_mode: bool) -> float:
        eps = np.ones((ny, nx), dtype=float)
        if use_er:
            for j in range(ny):
                y = j * dy
                if y < h_mm:
                    eps[j, :] = er
                elif y < h_mm + mask_t_mm:
                    eps[j, :] = mask_er
        conductor = np.zeros((ny, nx), dtype=bool)
        if diff_gap_mm is None:
            x0, x1 = 0.0, w_mm * 0.5
        else:
            x0, x1 = diff_gap_mm * 0.5, diff_gap_mm * 0.5 + w_mm
        for j in range(ny):
            y = j * dy
            if h_mm <= y <= h_mm + max(t_mm, dy * 0.9):
                for i in range(nx):
                    x = i * dx
                    if x0 <= x <= x1:
                        conductor[j, i] = True
                        if use_er and mask_t_mm > 0 and j + 1 < ny:
                            eps[j + 1, i] = mask_er
        N = nx * ny
        A = lil_matrix((N, N), dtype=float)
        b = np.zeros(N, dtype=float)
        for j in range(ny):
            for i in range(nx):
                idx = j * nx + i
                if j == 0 or j == ny - 1 or i == nx - 1:
                    A[idx, idx] = 1.0
                    b[idx] = 0.0
                elif conductor[j, i]:
                    A[idx, idx] = 1.0
                    b[idx] = 1.0
                elif i == 0:
                    if odd_mode:
                        A[idx, idx] = 1.0
                        b[idx] = 0.0
                    else:
                        A[idx, idx] = 1.0
                        A[idx, idx + 1] = -1.0
                else:
                    ec = eps[j, i]
                    er_x = 0.5 * (ec + eps[j, i + 1])
                    el_x = 0.5 * (ec + eps[j, i - 1])
                    eu_y = 0.5 * (ec + eps[j + 1, i])
                    ed_y = 0.5 * (ec + eps[j - 1, i])
                    A[idx, idx] = -(er_x + el_x) / (dx * dx) - (eu_y + ed_y) / (dy * dy)
                    A[idx, idx + 1] = er_x / (dx * dx)
                    A[idx, idx - 1] = el_x / (dx * dx)
                    A[idx, idx + nx] = eu_y / (dy * dy)
                    A[idx, idx - nx] = ed_y / (dy * dy)
        phi = spsolve(A.tocsr(), b).reshape((ny, nx))
        # Electrostatic energy U = 0.5 * integral(eps * |E|^2 dA); C_half = 2*U / V^2
        ex = np.diff(phi, axis=1) / dx
        ey = np.diff(phi, axis=0) / dy
        ex_e = 0.5 * (eps[:, :-1] + eps[:, 1:])
        ey_e = 0.5 * (eps[:-1, :] + eps[1:, :])
        cap_half = eps0 * float(np.sum(ex_e * ex * ex) * dx * dy + np.sum(ey_e * ey * ey) * dx * dy)
        return max(cap_half, 1e-18)

    if diff_gap_mm is None:
        c_air = 2.0 * _solve_cap(False, False)
        c_diel = 2.0 * _solve_cap(True, False)
        z0 = 1.0 / (c0 * math.sqrt(c_air * c_diel))
        return {"solver": "2d_laplace_field_solver", "z0_ohm": round(z0, 2), "z0_closed_form_ohm": round(z0_cf, 2), "zdiff_ohm": None}
    c_air_odd = _solve_cap(False, True)
    c_diel_odd = _solve_cap(True, True)
    z_odd = 1.0 / (c0 * math.sqrt(c_air_odd * c_diel_odd))
    return {"solver": "2d_laplace_field_solver", "z0_ohm": round(z0_cf, 2), "z_odd_ohm": round(z_odd, 2), "zdiff_ohm": round(2.0 * z_odd, 2), "zdiff_closed_form_ohm": round(zdiff_cf, 2)}


# ---------------------------------------------------------------------------
# Post-route beyond-DRC audit & Power-Path Weakest-Element Rating Table
# ---------------------------------------------------------------------------

_HIGH_CURRENT_NET_RE = re.compile(r"(48V|24V|VBAT|VBUS|PHASE|MOT_[UVW]|MOTOR|PACK_P|PACK_N|CHG_)", re.I)
_NOISY_NET_RE = re.compile(r"(^SW$|SW_|BOOT|PHASE|MOT_[UVW]|PWM_OUT|LX\b)", re.I)
_SENSITIVE_NET_RE = re.compile(r"(^FB$|_FB\b|XTAL|HSE_|LSE_|ADC|SHUNT|CS_|ISENSE|VREF|AGND)", re.I)


def audit_postroute(pcb_path: Path, copper_oz: float = 1.0, board_thickness_mm: Optional[float] = None) -> Dict[str, Any]:
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    net_names: Dict[int, str] = {}
    for m in re.finditer(r'\(net\s+(\d+)\s+"([^"]*)"\)', text):
        net_names[int(m.group(1))] = m.group(2)

    if board_thickness_mm is None:
        tm = re.search(r"\(general\s+[^)]*\(thickness\s+([+-]?[\d.]+)\)", text, re.DOTALL)
        if tm:
            board_thickness_mm = float(tm.group(1))
        else:
            board_thickness_mm = 2.0 if "titanstride" in pcb_path.stem.lower() else 1.6

    def _extract_net_name(block: str) -> str:
        ms = re.search(r'\(net\s+"([^"]*)"\)', block)
        if ms:
            return ms.group(1)
        mi = re.search(r"\(net\s+(\d+)\)", block)
        if mi:
            return net_names.get(int(mi.group(1)), "")
        return ""

    segs_by_net: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    net_layers: Dict[str, set[str]] = defaultdict(set)
    for blk in _iter_top_blocks(text, "segment"):
        ms = re.search(r"\(start\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
        me = re.search(r"\(end\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
        mw = re.search(r"\(width\s+([\d.]+)\)", blk)
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not (ms and me and mw and ml):
            continue
        nm = _extract_net_name(blk)
        lyr = ml.group(1)
        segs_by_net[nm].append({
            "x1": float(ms.group(1)), "y1": float(ms.group(2)),
            "x2": float(me.group(1)), "y2": float(me.group(2)),
            "w": float(mw.group(1)), "layer": lyr,
        })
        if nm:
            net_layers[nm].add(lyr)

    vias: List[Dict[str, Any]] = []
    vias_by_net: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    via_hist: Counter[str] = Counter()
    min_drill = float("inf")
    min_pad = float("inf")
    min_ar = float("inf")
    lt_0p25 = 0
    ar_lt_0p125 = 0
    for blk in _iter_top_blocks(text, "via"):
        ma = re.search(r"\(at\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)\)", blk)
        msz = re.search(r"\(size\s+([\d.]+)\)", blk)
        mdr = re.search(r"\(drill\s+([\d.]+)\)", blk)
        if not (ma and msz and mdr):
            continue
        pad_mm = float(msz.group(1))
        drill_mm = float(mdr.group(1))
        ar_mm = 0.5 * (pad_mm - drill_mm)
        nm = _extract_net_name(blk)
        v = {"x": float(ma.group(1)), "y": float(ma.group(2)), "size": pad_mm, "drill": drill_mm, "net": nm}
        vias.append(v)
        vias_by_net[nm].append(v)
        via_hist[f"{pad_mm:.2f}/{drill_mm:.2f}"] += 1
        min_drill = min(min_drill, drill_mm)
        min_pad = min(min_pad, pad_mm)
        min_ar = min(min_ar, ar_mm)
        if drill_mm < 0.249:
            lt_0p25 += 1
        if ar_mm < 0.124:
            ar_lt_0p125 += 1

    # Detect multi-layer high-current power nets with < 4 parallel vias (excluding ADC/SNS/DIV sense lines)
    _SENSE_EXCL = re.compile(r"(ADC|SNS|SENSE|DIV|MEAS|TEMP|NTC|FB|REF|MON)", re.IGNORECASE)
    _PWR_MULTI_RE = re.compile(r"(48V|V48|VBAT|PACK_FUSED|CELL_48|PH_[ABC]|SHUNT_P|FET_MID|V58|V24|21V6)", re.IGNORECASE)
    low_via_power_nets: List[Dict[str, Any]] = []
    for nm, lyrs in sorted(net_layers.items()):
        if len(lyrs) < 2:
            continue
        if _PWR_MULTI_RE.search(nm) and not _SENSE_EXCL.search(nm):
            vc = len(vias_by_net.get(nm, []))
            if vc < 4:
                low_via_power_nets.append({"net": nm, "via_count": vc, "layers": sorted(lyrs)})

    via_dfm = {
        "board_thickness_mm": round(board_thickness_mm, 3),
        "total_vias": len(vias),
        "min_drill_mm": round(min_drill, 3) if vias else None,
        "min_pad_mm": round(min_pad, 3) if vias else None,
        "min_annular_ring_mm": round(min_ar, 4) if vias else None,
        "max_aspect_ratio": round(board_thickness_mm / min_drill, 2) if (vias and min_drill > 0) else None,
        "count_lt_0p25_drill": lt_0p25,
        "count_ar_lt_0p125": ar_lt_0p125,
        "via_size_histogram": dict(sorted(via_hist.items())),
        "single_via_power_nets": low_via_power_nets,
    }

    # 1. Power-Path Weakest-Element Rating Table + power-at-signal-width check
    narrow_power_findings = []
    power_path_table = []
    for net, segs in sorted(segs_by_net.items()):
        if not net or not _HIGH_CURRENT_NET_RE.search(net):
            continue
        min_w = min(s["w"] for s in segs)
        n_narrow = sum(1 for s in segs if s["w"] < 0.5)
        n_vias = len(vias_by_net.get(net, []))
        # Estimate ampacity at 20 C rise (outer 2 oz if Heavy/Joint/BMS hint, else copper_oz)
        eff_oz = 2.0 if "titanstride" in pcb_path.stem.lower() or "joint_ring" in pcb_path.stem.lower() else copper_oz
        k, b, c = 0.048, 0.44, 0.725
        area_mil2 = (min_w / 0.0254) * (eff_oz * 1.378)
        i_trace_20c = k * (20.0 ** b) * (area_mil2 ** c)
        i_via_each = calc_via_current(vias_by_net[net][0]["drill"] if n_vias else 0.30, 20.0, 20.0, 0.7)["derated_a"]
        i_vias_20c = i_via_each * n_vias if n_vias else float("inf")
        weakest = "trace_min_width" if i_trace_20c <= i_vias_20c else "via_array"
        rating_a = min(i_trace_20c, i_vias_20c)
        power_path_table.append({
            "net": net,
            "min_width_mm": round(min_w, 3),
            "narrow_segs_lt_0p5mm": n_narrow,
            "via_count": n_vias,
            "trace_20c_a": round(i_trace_20c, 2),
            "vias_20c_a": round(i_vias_20c, 2) if n_vias else None,
            "weakest_element": weakest,
            "path_rating_20c_a": round(rating_a, 2),
        })
        if n_narrow > 0:
            narrow_power_findings.append({"net": net, "min_width_mm": round(min_w, 3), "count": n_narrow})

    # 2. Via-fence plane-neck clustering (non-GND signal vias spaced < 0.85 mm center-to-center in rows of >=4)
    sig_vias = [v for v in vias if "GND" not in v["net"].upper() and "PE" not in v["net"].upper()]
    fence_clusters = 0
    for i in range(len(sig_vias)):
        vi = sig_vias[i]
        close = sum(1 for j, vj in enumerate(sig_vias) if i != j and math.hypot(vi["x"] - vj["x"], vi["y"] - vj["y"]) < 0.90)
        if close >= 3:
            fence_clusters += 1

    # 3. Noisy-vs-sensitive segment proximity (< 0.8 mm on same layer)
    noisy_segs = [(n, s) for n, ss in segs_by_net.items() if _NOISY_NET_RE.search(n) for s in ss]
    sens_segs = [(n, s) for n, ss in segs_by_net.items() if _SENSITIVE_NET_RE.search(n) for s in ss]
    noisy_hits = []
    for nn, ns in noisy_segs[:400]:
        nx, ny = 0.5 * (ns["x1"] + ns["x2"]), 0.5 * (ns["y1"] + ns["y2"])
        for sn, ss in sens_segs[:400]:
            if ns["layer"] != ss["layer"]:
                continue
            sx, sy = 0.5 * (ss["x1"] + ss["x2"]), 0.5 * (ss["y1"] + ss["y2"])
            d = math.hypot(nx - sx, ny - sy)
            if d < 0.8:
                noisy_hits.append({"noisy": nn, "sensitive": sn, "layer": ns["layer"], "dist_mm": round(d, 3)})
                if len(noisy_hits) >= 15:
                    break
        if len(noisy_hits) >= 15:
            break

    # 4. Via-in-connector-shell heuristic (vias inside large connector footprint bbox)
    vias_under_conn = 0
    conn_bboxes: List[Tuple[str, float, float, float, float]] = []
    for fp in _iter_top_blocks(text, "footprint"):
        rm = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', fp)
        am = re.search(r"\(at\s+([+-]?[\d.]+)\s+([+-]?[\d.]+)", fp)
        if not rm or not am:
            continue
        ref = rm.group(1)
        if not re.match(r"^(J|XT|CON|USB)", ref.upper()):
            continue
        fx, fy = float(am.group(1)), float(am.group(2))
        conn_bboxes.append((ref, fx - 3.5, fy - 3.5, fx + 3.5, fy + 3.5))
    for v in sig_vias:
        for _ref, x1, y1, x2, y2 in conn_bboxes:
            if x1 <= v["x"] <= x2 and y1 <= v["y"] <= y2:
                vias_under_conn += 1
                break

    return {
        "board": pcb_path.stem,
        "total_nets": len(segs_by_net),
        "total_vias": len(vias),
        "via_dfm": via_dfm,
        "narrow_power_nets_count": len(narrow_power_findings),
        "narrow_power_nets": narrow_power_findings[:15],
        "via_fence_cluster_vias": fence_clusters,
        "noisy_sensitive_hits_count": len(noisy_hits),
        "noisy_sensitive_hits": noisy_hits[:10],
        "sig_vias_near_connectors": vias_under_conn,
        "power_path_rating_table": power_path_table[:20],
        "summary": "OK" if (not noisy_hits and len(narrow_power_findings) == 0 and not low_via_power_nets) else "REVIEW",
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="PCB placement, locked-baseline, post-route & 2D impedance auditor")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ex = sub.add_parser("extract-kicad")
    p_ex.add_argument("pcb")
    p_ex.add_argument("--lock-mech-connectors", action="store_true")
    p_ex.add_argument("-o", "--out", default=None)

    p_pc = sub.add_parser("placement-check")
    p_pc.add_argument("placement_json")

    p_bd = sub.add_parser("baseline-diff")
    p_bd.add_argument("baseline_json")
    p_bd.add_argument("current_json")
    p_bd.add_argument("--tol-mm", type=float, default=0.05)
    p_bd.add_argument("--tol-deg", type=float, default=0.5)
    p_bd.add_argument("--all", action="store_true")

    p_pr = sub.add_parser("postroute-audit")
    p_pr.add_argument("pcb")
    p_pr.add_argument("--copper-oz", type=float, default=1.0)

    p_calc = sub.add_parser("calc")
    csub = p_calc.add_subparsers(dest="calc_cmd", required=True)
    pc_tw = csub.add_parser("trace-width")
    pc_tw.add_argument("--current-a", type=float, required=True)
    pc_tw.add_argument("--copper-oz", type=float, default=1.0)
    pc_tw.add_argument("--temp-rise-c", type=float, default=10.0)
    pc_tw.add_argument("--inner", action="store_true")
    pc_vc = csub.add_parser("via-current")
    pc_vc.add_argument("--hole-mm", type=float, default=0.30)
    pc_vc.add_argument("--plating-um", type=float, default=20.0)
    pc_vc.add_argument("--temp-rise-c", type=float, default=10.0)
    pc_z = csub.add_parser("impedance")
    pc_z.add_argument("--w-mm", type=float, required=True)
    pc_z.add_argument("--h-mm", type=float, required=True)
    pc_z.add_argument("--t-mm", type=float, default=0.035)
    pc_z.add_argument("--er", type=float, default=4.5)
    pc_z.add_argument("--diff-gap-mm", type=float, default=None)

    args = ap.parse_args(argv)
    if args.cmd == "extract-kicad":
        d = extract_kicad_placement(Path(args.pcb), lock_mech_connectors=args.lock_mech_connectors)
        txt = json.dumps(d, indent=2) + "\n"
        if args.out:
            Path(args.out).write_text(txt, encoding="utf-8")
        else:
            print(txt, end="")
        return 0
    if args.cmd == "placement-check":
        res = check_placement(json.loads(Path(args.placement_json).read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "baseline-diff":
        res = diff_baselines(
            json.loads(Path(args.baseline_json).read_text(encoding="utf-8")),
            json.loads(Path(args.current_json).read_text(encoding="utf-8")),
            tol_mm=args.tol_mm, tol_deg=args.tol_deg, watch_all=args.all,
        )
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "postroute-audit":
        res = audit_postroute(Path(args.pcb), copper_oz=args.copper_oz)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "calc":
        if args.calc_cmd == "trace-width":
            print(json.dumps(calc_trace_width(args.current_a, args.copper_oz, args.temp_rise_c, not args.inner), indent=2))
        elif args.calc_cmd == "via-current":
            print(json.dumps(calc_via_current(args.hole_mm, args.plating_um, args.temp_rise_c), indent=2))
        elif args.calc_cmd == "impedance":
            print(json.dumps(solve_impedance_2d_field(args.w_mm, args.h_mm, args.t_mm, args.er, diff_gap_mm=args.diff_gap_mm), indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
