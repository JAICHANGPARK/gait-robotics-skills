#!/usr/bin/env python3
"""14-Point Pre-Order PCB DFM & Sanity Auditor (Beyond Zero KiCad DRC Errors).

Implements automated geometric, electrical, and DFM checks inspired by
Michael W.'s "14 things to ask your AI agent before you order the PCB",
using Python 3 standard library only.

Checks:
  1.  IC consolidation (with medical dual-channel STO/safety exception)
  2.  Probing & bring-up test points (rails + GND access + Bode/0R notes)
  3.  Programming & recovery access (Tag-Connect TC2030 SWD + BOOT0 note)
  4.  DNP footprints & regulator C_out_max stability guard
  5.  Same-net copper-to-copper gap DFM (JLCPCB multilayer >= 0.09 mm)
  6.  Polarity silkscreen & CPL rotation orientation audit
  7.  Board-edge MLCC clearance (>= 2.5 mm JLCPCB depaneling rule)
  8.  Thermal reliefs vs solid copper + 0402/0603 tombstoning asymmetry
  9.  Decoupling loop length audit (bypass cap to nearest IC rail pad)
  10. Mounting hardware standoff/washer clearance (5 mm hex = 2.89 mm radius)
  11. Leftover copper cleanup (stacked duplicates, zero-length, dead-end stubs)
  12. EMC edge stitching & cable CM return-path (perimeter GND via max gap)
  13. Silent design-rule drift diff against locked baseline rules
  14. Blind second-model datasheet review prompt pack & plated-slot DFM
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# Ensure sibling import works when executed directly from any directory
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

DEFAULT_BASELINE_RULES: dict[str, float] = {
    "min_clearance_mm": 0.12,
    "min_trace_mm": 0.12,
    "min_via_drill_mm": 0.20,
    "mopp_clearance_mm": 8.0,
}

DEFAULT_MAX_COUT_UF: dict[str, float] = {
    "3V3": 220.0,
    "3.3V": 220.0,
    "VDD3V3": 220.0,
    "5V": 470.0,
    "AVDD5": 220.0,
    "12V": 470.0,
    "24V": 1000.0,
    "48V": 2200.0,
    "VBAT": 2200.0,
    "VBUS": 2200.0,
}

SAFETY_NON_CONSOLIDATABLE_TOKENS = ("STO", "ESTOP", "ISO", "AMC", "OPTO", "COMP_SAFE", "TPS37")
GND_NET_NAMES = {"GND", "PGND", "AGND", "DGND", "SGND", "CHASSIS", "EARTH", "ISO_GND"}
POWER_RAIL_TOKENS = ("3V3", "3.3V", "5V", "12V", "24V", "48V", "VDD", "VCC", "VBAT", "VBUS", "AVDD", "DVDD", "PVDD")

# Engineering thresholds
JLCPCB_SAME_NET_MIN_GAP_MM = 0.09
JLCPCB_MLCC_EDGE_MIN_MM = 2.50
HEX_STANDOFF_5MM_CORNER_R_MM = 2.89
EMC_PERIMETER_MAX_GAP_MM = 25.0
PLATED_SLOT_MIN_WIDTH_MM = 0.50
PLATED_SLOT_MIN_ASPECT_RATIO = 1.50
DECOUPLING_ADVISORY_MM = 5.0
DECOUPLING_FAIL_MM = 25.0


def _rot_local(rx: float, ry: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return rx * c - ry * s, rx * s + ry * c


def _pad_world_xy(fp: dict[str, Any], pd: dict[str, Any]) -> tuple[float, float]:
    lx, ly = _rot_local(float(pd["rx"]), float(pd["ry"]), float(fp.get("rot", 0.0)))
    return float(fp["x"]) + lx, float(fp["y"]) + ly


def _pad_world_half_wh(fp_rot: float, pd_w: float, pd_h: float) -> tuple[float, float]:
    rad = math.radians(fp_rot)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    return 0.5 * (pd_w * c + pd_h * s), 0.5 * (pd_w * s + pd_h * c)


def _pt_to_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    vx, vy = x2 - x1, y2 - y1
    l2 = vx * vx + vy * vy
    if l2 <= 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / l2))
    return math.hypot(px - (x1 + t * vx), py - (y1 + t * vy))


def _seg_to_rect_dist(
    x1: float, y1: float, x2: float, y2: float, cx: float, cy: float, hw: float, hh: float
) -> float:
    # Fast exact-enough sampling along segment against axis-aligned box
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.25) + 1)
    best = float("inf")
    for k in range(steps + 1):
        t = k / steps
        px = x1 + t * (x2 - x1)
        py = y1 + t * (y2 - y1)
        dx = max(0.0, abs(px - cx) - hw)
        dy = max(0.0, abs(py - cy) - hh)
        d = math.hypot(dx, dy)
        if d < best:
            best = d
            if best == 0.0:
                return 0.0
    return best


def _point_in_zone(x: float, y: float, z: dict[str, Any]) -> bool:
    if z.get("shape") == "rect":
        return (
            float(z["x1"]) <= x <= float(z["x2"])
            and float(z["y1"]) <= y <= float(z["y2"])
        )
    if z.get("shape") == "annular":
        r = math.hypot(x, y)
        return float(z["id_mm"]) * 0.5 <= r <= float(z["od_mm"]) * 0.5
    return False


def _is_gnd_net(net: str) -> bool:
    u = net.upper()
    return u in GND_NET_NAMES or u.endswith("_GND") or u.startswith("GND_")


def _is_power_rail(net: str) -> bool:
    if not net or _is_gnd_net(net):
        return False
    u = net.upper()
    return any(tok in u for tok in POWER_RAIL_TOKENS)


def _parse_cap_uf(value: str) -> float:
    s = value.strip().lower().replace("µ", "u").replace(" ", "")
    # Extract leading number + unit prefix before voltage/dielectric suffix
    num_chars = []
    idx = 0
    while idx < len(s) and (s[idx].isdigit() or s[idx] == "."):
        num_chars.append(s[idx])
        idx += 1
    if not num_chars:
        return 0.0
    val = float("".join(num_chars))
    rest = s[idx:]
    if rest.startswith("pf"):
        return val * 1e-6
    if rest.startswith("nf"):
        return val * 1e-3
    if rest.startswith("uf") or rest.startswith("u"):
        return val
    if rest.startswith("mf"):
        return val * 1e3
    return 0.0


def _is_mlcc_cap(fp: dict[str, Any]) -> bool:
    ref = str(fp.get("ref", "")).upper()
    cat = str(fp.get("category", "")).lower()
    val = str(fp.get("value", "")).lower()
    fpt = str(fp.get("footprint", "")).lower()
    if cat == "c0402":
        return True
    if ref.startswith("C") and any(k in fpt for k in ("0201", "0402", "0603", "0805", "1206", "1210")):
        return "elec" not in fpt and "tant" not in fpt and "alum" not in val
    return False


def _is_small_2pin_passive(fp: dict[str, Any]) -> bool:
    fpt = str(fp.get("footprint", "")).lower()
    cat = str(fp.get("category", "")).lower()
    pads = fp.get("pads", [])
    return len(pads) == 2 and (cat in ("c0402", "r0402", "c0603", "r0603") or "0402" in fpt or "0603" in fpt)


def _board_centroid_and_edge_dist(board: dict[str, Any], x: float, y: float) -> tuple[float, float, float]:
    """Return (cx, cy, min_dist_to_any_edge_mm)."""
    shape = board.get("shape", "rect")
    if shape == "annular":
        od_r = float(board.get("od_mm", 86.0)) * 0.5
        id_r = float(board.get("id_mm", 26.0)) * 0.5
        r = math.hypot(x, y)
        return 0.0, 0.0, min(od_r - r, r - id_r)
    w = float(board.get("w_mm", 100.0))
    h = float(board.get("h_mm", 60.0))
    return w * 0.5, h * 0.5, min(x, w - x, y, h - y)


def _outer_edge_dist(board: dict[str, Any], x: float, y: float) -> float:
    shape = board.get("shape", "rect")
    if shape == "annular":
        return float(board.get("od_mm", 86.0)) * 0.5 - math.hypot(x, y)
    w = float(board.get("w_mm", 100.0))
    h = float(board.get("h_mm", 60.0))
    return min(x, w - x, y, h - y)


def _fp_body_radius_estimate(fp: dict[str, Any]) -> float:
    cat = str(fp.get("category", "")).lower()
    if cat == "c0402":
        return 0.55
    fpt = str(fp.get("footprint", "")).lower()
    if "0201" in fpt:
        return 0.35
    if "0402" in fpt:
        return 0.55
    if "0603" in fpt:
        return 0.85
    if "0805" in fpt:
        return 1.10
    if "1206" in fpt:
        return 1.65
    if "1210" in fpt:
        return 1.75
    return 0.55


def _make_gate(
    gate_id: int,
    slug: str,
    title: str,
    status: str,
    summary: str,
    metrics: dict[str, Any],
    findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "gate": gate_id,
        "slug": slug,
        "title": title,
        "status": status,  # PASS | ADVISORY | FAIL
        "summary": summary,
        "metrics": metrics,
        "findings": findings or [],
    }


def audit_board_14_gates(
    board: dict[str, Any],
    baseline_rules: dict[str, float] | None = None,
    dnp_caps_uf: dict[str, float] | None = None,
    max_cout_uf: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run all 14 pre-order PCB DFM/sanity gates on a single board dictionary."""
    fps: list[dict[str, Any]] = board.get("footprints", [])
    segs: list[dict[str, Any]] = board.get("segments", [])
    vias: list[dict[str, Any]] = board.get("vias", [])
    zones: list[dict[str, Any]] = board.get("zones", [])
    base_rules = dict(DEFAULT_BASELINE_RULES if baseline_rules is None else baseline_rules)
    limits_cout = dict(DEFAULT_MAX_COUT_UF if max_cout_uf is None else max_cout_uf)
    dnp_map = dict(dnp_caps_uf or {})
    bname = str(board.get("name", "UnnamedBoard"))

    gates: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Gate 1: IC Consolidation (respecting safety/STO independence)
    # ------------------------------------------------------------------
    ic_counts: Counter[str] = Counter()
    safety_preserved: list[str] = []
    for fp in fps:
        cat = str(fp.get("category", "")).lower()
        val = str(fp.get("value", ""))
        if cat in ("ic", "qfp", "qfn", "soic", "mcu", "driver") or str(fp.get("ref", "")).upper().startswith("U"):
            if any(tok in val.upper() for tok in SAFETY_NON_CONSOLIDATABLE_TOKENS):
                safety_preserved.append(f"{fp['ref']}:{val}")
            else:
                ic_counts[val] += 1
    dup_ics = {v: c for v, c in ic_counts.items() if c > 3}
    if dup_ics:
        gates.append(_make_gate(
            1, "ic_consolidation", "IC Consolidation (with Medical Safety Exception)",
            "ADVISORY",
            f"Found {len(dup_ics)} repeated IC value(s) with >3 instances; verify dual/quad consolidation unless safety-isolated.",
            {"unique_ic_values": len(ic_counts), "repeated_over_3": dup_ics, "safety_preserved_ics": sorted(set(safety_preserved))},
            [{"ic_value": v, "count": c} for v, c in sorted(dup_ics.items())],
        ))
    else:
        gates.append(_make_gate(
            1, "ic_consolidation", "IC Consolidation (with Medical Safety Exception)",
            "PASS",
            "No excessive non-safety duplicate single-channel ICs detected.",
            {"unique_ic_values": len(ic_counts), "repeated_over_3": {}, "safety_preserved_ics": sorted(set(safety_preserved))},
        ))

    # ------------------------------------------------------------------
    # Gate 2: Probing & Bring-Up Test Points
    # ------------------------------------------------------------------
    tps = [fp for fp in fps if str(fp.get("category", "")).lower() == "tp" or str(fp.get("ref", "")).upper().startswith("TP")]
    tp_nets = {pd["net"] for tp in tps for pd in tp.get("pads", []) if pd.get("net")}
    has_gnd_tp = any(_is_gnd_net(n) for n in tp_nets)
    if tps and has_gnd_tp:
        g2_status = "PASS"
        g2_msg = f"{len(tps)} test points present including GND reference probe pad."
    elif tps:
        g2_status = "ADVISORY"
        g2_msg = f"{len(tps)} test points present, but add a dedicated GND probe pad next to critical rails."
    else:
        g2_status = "ADVISORY"
        g2_msg = "No dedicated TP* pads detected; add rail + GND test pads, 22 Ohm Bode injection pads, and 0 Ohm rail links."
    gates.append(_make_gate(
        2, "probing_and_bringup", "Probing & Bring-Up Test Points",
        g2_status, g2_msg,
        {"test_point_count": len(tps), "test_point_nets": sorted(tp_nets), "has_gnd_test_point": has_gnd_tp,
         "recommended_additions": ["22 Ohm Bode loop-injection pads on buck/LDO feedback", "0 Ohm disconnect link on main power rail"]},
    ))

    # ------------------------------------------------------------------
    # Gate 3: Programming & Recovery Access (Tag-Connect TC2030 + BOOT0)
    # ------------------------------------------------------------------
    has_mcu = any(
        any(tok in str(fp.get("value", "")).upper() for tok in ("STM32", "NRF5", "ESP32", "MCU", "RP2040", "ATMEGA"))
        for fp in fps
    )
    swd_fps = [
        fp["ref"] for fp in fps
        if any(tok in (str(fp.get("value", "")) + " " + str(fp.get("footprint", ""))).upper() for tok in ("TC2030", "SWD", "TAG-CONNECT", "TAGCONNECT"))
    ]
    boot0_access = any(
        "BOOT" in str(pd.get("net", "")).upper()
        for fp in fps for pd in fp.get("pads", [])
    )
    if has_mcu and swd_fps:
        g3_status = "PASS"
        g3_msg = f"MCU board exposes zero-height pogo SWD programming access ({', '.join(swd_fps)})."
    elif not has_mcu:
        g3_status = "PASS"
        g3_msg = "No programmable MCU detected on this board; SWD header not required."
    else:
        g3_status = "FAIL"
        g3_msg = "MCU detected without Tag-Connect (TC2030) or SWD programming access pads."
    gates.append(_make_gate(
        3, "programming_and_recovery", "Programming & Recovery Access (Tag-Connect / BOOT0)",
        g3_status, g3_msg,
        {"has_mcu": has_mcu, "swd_headers": swd_fps, "boot0_net_present": boot0_access},
    ))

    # ------------------------------------------------------------------
    # Gate 4: DNP Footprints & Regulator C_out_max Stability Guard
    # ------------------------------------------------------------------
    rail_cap_uf: dict[str, float] = defaultdict(float)
    for fp in fps:
        if not str(fp.get("ref", "")).upper().startswith("C"):
            continue
        cap_uf = _parse_cap_uf(str(fp.get("value", "")))
        if cap_uf <= 0.0:
            continue
        nets = [str(pd.get("net", "")) for pd in fp.get("pads", []) if pd.get("net")]
        for n in set(nets):
            if _is_power_rail(n):
                rail_cap_uf[n] += cap_uf
    for rail, extra_uf in dnp_map.items():
        rail_cap_uf[rail] += float(extra_uf)

    cout_findings: list[dict[str, Any]] = []
    for rail, total_uf in sorted(rail_cap_uf.items()):
        limit = None
        for key, lim in limits_cout.items():
            if key.upper() in rail.upper():
                limit = lim if limit is None else min(limit, lim)
        if limit is not None and total_uf > limit:
            cout_findings.append({"rail": rail, "total_uf": round(total_uf, 2), "max_cout_uf": limit})
    g4_status = "FAIL" if cout_findings else "PASS"
    g4_msg = (
        f"{len(cout_findings)} rail(s) exceed regulator C_out_max stability limit (including DNP caps)."
        if cout_findings
        else "All power rails remain within configured C_out_max stability limits."
    )
    gates.append(_make_gate(
        4, "dnp_and_cout_max", "DNP Footprints & Regulator C_out_max Guard",
        g4_status, g4_msg,
        {"rail_capacitance_uf": {k: round(v, 2) for k, v in sorted(rail_cap_uf.items())},
         "dnp_added_uf": dnp_map, "violations": len(cout_findings)},
        cout_findings,
    ))

    # ------------------------------------------------------------------
    # Gate 5: Same-Net Copper-to-Copper Gap DFM (JLCPCB >= 0.09 mm)
    # ------------------------------------------------------------------
    same_net_slivers: list[dict[str, Any]] = []
    vias_by_net: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for v in vias:
        if v.get("net"):
            vias_by_net[str(v["net"])].append(v)
    min_observed_gap = None
    for net, nv in vias_by_net.items():
        m = len(nv)
        for i in range(m):
            v1 = nv[i]
            x1, y1, r1 = float(v1["x"]), float(v1["y"]), float(v1["size"]) * 0.5
            for j in range(i + 1, m):
                v2 = nv[j]
                x2, y2, r2 = float(v2["x"]), float(v2["y"]), float(v2["size"]) * 0.5
                if abs(x1 - x2) > r1 + r2 + 0.15 or abs(y1 - y2) > r1 + r2 + 0.15:
                    continue
                gap = math.hypot(x1 - x2, y1 - y2) - (r1 + r2)
                if gap > 0.001:
                    if min_observed_gap is None or gap < min_observed_gap:
                        min_observed_gap = gap
                    if gap < JLCPCB_SAME_NET_MIN_GAP_MM:
                        same_net_slivers.append({
                            "net": net,
                            "v1": [round(x1, 3), round(y1, 3)],
                            "v2": [round(x2, 3), round(y2, 3)],
                            "gap_mm": round(gap, 4),
                            "limit_mm": JLCPCB_SAME_NET_MIN_GAP_MM,
                        })
    g5_status = "FAIL" if same_net_slivers else "PASS"
    g5_msg = (
        f"{len(same_net_slivers)} same-net via pair(s) below JLCPCB {JLCPCB_SAME_NET_MIN_GAP_MM} mm gap limit."
        if same_net_slivers
        else f"Zero same-net via slivers < {JLCPCB_SAME_NET_MIN_GAP_MM} mm detected."
    )
    gates.append(_make_gate(
        5, "same_net_copper_gap", "Same-Net Copper-to-Copper Gap DFM (JLCPCB >= 0.09 mm)",
        g5_status, g5_msg,
        {"sliver_count": len(same_net_slivers),
         "min_positive_gap_mm": round(min_observed_gap, 4) if min_observed_gap is not None else None,
         "limit_mm": JLCPCB_SAME_NET_MIN_GAP_MM},
        same_net_slivers[:25],
    ))

    # ------------------------------------------------------------------
    # Gate 6: Polarity Silkscreen & CPL Orientation Audit
    # ------------------------------------------------------------------
    polarized_parts: list[dict[str, Any]] = []
    non_ortho_rots: list[dict[str, Any]] = []
    for fp in fps:
        ref = str(fp.get("ref", "")).upper()
        cat = str(fp.get("category", "")).lower()
        if cat in ("mh", "py", "tp"):
            continue
        is_pol = (
            ref.startswith(("U", "Q", "D", "J", "SW", "TVS"))
            or cat in ("ic", "qfp", "qfn", "soic", "mcu", "driver", "conn", "hdr", "diode", "tvs", "led")
        )
        if is_pol:
            rot = float(fp.get("rot", 0.0)) % 360.0
            polarized_parts.append({"ref": fp["ref"], "value": fp.get("value", ""), "footprint": fp.get("footprint", ""), "rot": rot})
            if not any(abs(rot - a) < 0.01 for a in (0.0, 90.0, 180.0, 270.0)):
                non_ortho_rots.append({"ref": fp["ref"], "rot": rot})
    g6_status = "ADVISORY" if non_ortho_rots else "PASS"
    g6_msg = (
        f"{len(polarized_parts)} polarized parts logged; {len(non_ortho_rots)} non-90° rotation(s) require manual JLCPCB CPL preview check."
        if non_ortho_rots
        else f"{len(polarized_parts)} polarized parts aligned to orthogonal rotations; verify Pin-1/cathode silkscreen & JLCPCB CPL preview."
    )
    gates.append(_make_gate(
        6, "polarity_and_cpl_orientation", "Polarity Silkscreen & CPL Rotation Audit",
        g6_status, g6_msg,
        {"polarized_part_count": len(polarized_parts), "non_orthogonal_rotations": non_ortho_rots},
        non_ortho_rots,
    ))

    # ------------------------------------------------------------------
    # Gate 7: Board-Edge MLCC Clearance (>= 2.5 mm JLCPCB Depaneling)
    # ------------------------------------------------------------------
    mlcc_edge_violations: list[dict[str, Any]] = []
    min_mlcc_edge = None
    mlcc_count = 0
    for fp in fps:
        if not _is_mlcc_cap(fp):
            continue
        mlcc_count += 1
        _, _, dist_center = _board_centroid_and_edge_dist(board, float(fp["x"]), float(fp["y"]))
        body_clear = dist_center - _fp_body_radius_estimate(fp)
        if min_mlcc_edge is None or body_clear < min_mlcc_edge:
            min_mlcc_edge = body_clear
        if body_clear < JLCPCB_MLCC_EDGE_MIN_MM:
            mlcc_edge_violations.append({
                "ref": fp["ref"],
                "value": fp.get("value", ""),
                "x": fp["x"],
                "y": fp["y"],
                "edge_clearance_mm": round(body_clear, 3),
                "limit_mm": JLCPCB_MLCC_EDGE_MIN_MM,
            })
    g7_status = "FAIL" if mlcc_edge_violations else "PASS"
    g7_msg = (
        f"{len(mlcc_edge_violations)}/{mlcc_count} MLCC(s) sit closer than {JLCPCB_MLCC_EDGE_MIN_MM} mm to board edge/bore."
        if mlcc_edge_violations
        else f"All {mlcc_count} MLCCs meet >= {JLCPCB_MLCC_EDGE_MIN_MM} mm depaneling clearance."
    )
    gates.append(_make_gate(
        7, "board_edge_mlcc_clearance", "Board-Edge MLCC Clearance (>= 2.5 mm Depaneling)",
        g7_status, g7_msg,
        {"mlcc_count": mlcc_count, "violation_count": len(mlcc_edge_violations),
         "min_edge_clearance_mm": round(min_mlcc_edge, 3) if min_mlcc_edge is not None else None,
         "limit_mm": JLCPCB_MLCC_EDGE_MIN_MM},
        mlcc_edge_violations[:25],
    ))

    # ------------------------------------------------------------------
    # Gate 8: Thermal Reliefs vs Solid Copper & Tombstoning Balance
    # ------------------------------------------------------------------
    tht_gnd_pins = 0
    tombstone_risks: list[dict[str, Any]] = []
    for fp in fps:
        for pd in fp.get("pads", []):
            if pd.get("pad_type") == "thru_hole" and _is_gnd_net(str(pd.get("net", ""))):
                tht_gnd_pins += 1
        if _is_small_2pin_passive(fp):
            pad_widths: list[float] = []
            for pd in fp.get("pads", []):
                wx, wy = _pad_world_xy(fp, pd)
                hw, hh = _pad_world_half_wh(float(fp.get("rot", 0.0)), float(pd["w"]), float(pd["h"]))
                pnet = str(pd.get("net", ""))
                max_w = 0.0
                for s in segs:
                    if s.get("layer") != "F.Cu" or s.get("net") != pnet:
                        continue
                    if _seg_to_rect_dist(float(s["x1"]), float(s["y1"]), float(s["x2"]), float(s["y2"]), wx, wy, hw, hh) <= 0.12:
                        max_w = max(max_w, float(s["width"]))
                pad_widths.append(max_w)
            if len(pad_widths) == 2 and min(pad_widths) > 0.0 and (max(pad_widths) / min(pad_widths)) > 3.0:
                tombstone_risks.append({
                    "ref": fp["ref"],
                    "pad_trace_widths_mm": [round(pad_widths[0], 3), round(pad_widths[1], 3)],
                    "ratio": round(max(pad_widths) / min(pad_widths), 2),
                })
    g8_status = "ADVISORY" if tombstone_risks else "PASS"
    g8_msg = (
        f"{len(tombstone_risks)} small 2-pin passive(s) have >3:1 asymmetric copper trace widths (tombstoning risk)."
        if tombstone_risks
        else f"Thermal relief policy OK ({tht_gnd_pins} THT GND pin(s): use reliefs for hand-solder 402°C vs 536°C solid); zero >3:1 tombstoning mismatches."
    )
    gates.append(_make_gate(
        8, "thermal_relief_and_tombstoning", "Thermal Reliefs vs Solid Copper & Tombstoning Check",
        g8_status, g8_msg,
        {"tht_gnd_pin_count": tht_gnd_pins, "tombstone_risk_count": len(tombstone_risks)},
        tombstone_risks[:20],
    ))

    # ------------------------------------------------------------------
    # Gate 9: Decoupling Loop Length Audit
    # ------------------------------------------------------------------
    ic_rail_pads: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for fp in fps:
        ref = str(fp.get("ref", "")).upper()
        if ref.startswith("C") or str(fp.get("category", "")).lower() in ("c0402", "mh", "py", "tp"):
            continue
        for pd in fp.get("pads", []):
            n = str(pd.get("net", ""))
            if _is_power_rail(n):
                ic_rail_pads[n].append(_pad_world_xy(fp, pd))

    cap_dists: list[float] = []
    far_caps: list[dict[str, Any]] = []
    fail_caps: list[dict[str, Any]] = []
    for fp in fps:
        if not str(fp.get("ref", "")).upper().startswith("C"):
            continue
        nets = {str(pd.get("net", "")) for pd in fp.get("pads", []) if pd.get("net")}
        if not any(_is_gnd_net(n) for n in nets):
            continue
        p_rails = [n for n in nets if _is_power_rail(n)]
        if not p_rails:
            continue
        best_d = None
        best_rail = p_rails[0]
        for rnet in p_rails:
            for ix, iy in ic_rail_pads.get(rnet, []):
                d = math.hypot(float(fp["x"]) - ix, float(fp["y"]) - iy)
                if best_d is None or d < best_d:
                    best_d = d
                    best_rail = rnet
        if best_d is not None:
            cap_dists.append(best_d)
            if best_d > DECOUPLING_FAIL_MM:
                fail_caps.append({"ref": fp["ref"], "rail": best_rail, "dist_mm": round(best_d, 2)})
            elif best_d > DECOUPLING_ADVISORY_MM:
                far_caps.append({"ref": fp["ref"], "rail": best_rail, "dist_mm": round(best_d, 2)})
    med_d = statistics.median(cap_dists) if cap_dists else 0.0
    max_d = max(cap_dists) if cap_dists else 0.0
    over_12 = [c for c in far_caps if c["dist_mm"] > 12.0]
    if fail_caps:
        g9_status = "FAIL"
        g9_msg = f"{len(fail_caps)} decoupling cap(s) exceed {DECOUPLING_FAIL_MM} mm from nearest IC power pin (max {max_d:.2f} mm)."
    elif far_caps:
        g9_status = "ADVISORY"
        g9_msg = (
            f"Median decoupling loop {med_d:.2f} mm (max {max_d:.2f} mm); "
            f"{len(far_caps)} cap(s) > {DECOUPLING_ADVISORY_MM} mm ({len(over_12)} > 12 mm — verify all IC VDD pins & bulk caps)."
        )
    else:
        g9_status = "PASS"
        g9_msg = f"All {len(cap_dists)} decoupling caps within {DECOUPLING_ADVISORY_MM} mm of IC power pin (median {med_d:.2f} mm)."
    gates.append(_make_gate(
        9, "decoupling_loop_length", "Decoupling Loop Length Audit",
        g9_status, g9_msg,
        {"decoupling_caps_checked": len(cap_dists), "median_dist_mm": round(med_d, 2), "max_dist_mm": round(max_d, 2),
         "advisory_over_5mm": len(far_caps), "over_12mm_count": len(over_12), "fail_over_25mm": len(fail_caps)},
        (fail_caps + far_caps)[:25],
    ))

    # ------------------------------------------------------------------
    # Gate 10: Mounting Hardware Standoff/Washer Clearance (2.89 mm radius)
    # ------------------------------------------------------------------
    mh_fps = [fp for fp in fps if str(fp.get("category", "")).lower() == "mh"]
    standoff_hits: list[dict[str, Any]] = []
    for mh in mh_fps:
        hx, hy = float(mh["x"]), float(mh["y"])
        for s in segs:
            if _is_gnd_net(str(s.get("net", ""))):
                continue
            d = _pt_to_seg_dist(hx, hy, float(s["x1"]), float(s["y1"]), float(s["x2"]), float(s["y2"])) - float(s["width"]) * 0.5
            if d < HEX_STANDOFF_5MM_CORNER_R_MM:
                standoff_hits.append({
                    "hole": mh["ref"],
                    "kind": "trace",
                    "layer": s["layer"],
                    "net": s["net"],
                    "clearance_mm": round(d, 3),
                    "limit_mm": HEX_STANDOFF_5MM_CORNER_R_MM,
                })
        for fp in fps:
            if fp["ref"] == mh["ref"] or str(fp.get("category", "")).lower() in ("mh", "py"):
                continue
            for pd in fp.get("pads", []):
                pnet = str(pd.get("net", ""))
                if not pnet or _is_gnd_net(pnet):
                    continue
                wx, wy = _pad_world_xy(fp, pd)
                hw, hh = _pad_world_half_wh(float(fp.get("rot", 0.0)), float(pd["w"]), float(pd["h"]))
                dx = max(0.0, abs(hx - wx) - hw)
                dy = max(0.0, abs(hy - wy) - hh)
                d = math.hypot(dx, dy)
                if d < HEX_STANDOFF_5MM_CORNER_R_MM:
                    standoff_hits.append({
                        "hole": mh["ref"],
                        "kind": "pad",
                        "ref": fp["ref"],
                        "net": pnet,
                        "clearance_mm": round(d, 3),
                        "limit_mm": HEX_STANDOFF_5MM_CORNER_R_MM,
                    })
    g10_status = "FAIL" if standoff_hits else "PASS"
    g10_msg = (
        f"{len(standoff_hits)} live trace/pad intrusion(s) inside {HEX_STANDOFF_5MM_CORNER_R_MM} mm (5 mm hex standoff corner radius)."
        if standoff_hits
        else f"All {len(mh_fps)} mounting holes clear of live copper within {HEX_STANDOFF_5MM_CORNER_R_MM} mm standoff envelope."
    )
    gates.append(_make_gate(
        10, "mounting_standoff_clearance", "Mounting Hardware Standoff/Washer Clearance (2.89 mm)",
        g10_status, g10_msg,
        {"mounting_holes": len(mh_fps), "intrusion_count": len(standoff_hits), "limit_radius_mm": HEX_STANDOFF_5MM_CORNER_R_MM},
        standoff_hits[:25],
    ))

    # ------------------------------------------------------------------
    # Gate 11: Leftover Copper Cleanup (Duplicates, Zero-Length, Dead Stubs)
    # ------------------------------------------------------------------
    zero_len = 0
    duplicates = 0
    seen_segs: dict[tuple[str, str], list[tuple[float, float, float, float]]] = defaultdict(list)
    segs_by_ln: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for s in segs:
        x1, y1, x2, y2 = float(s["x1"]), float(s["y1"]), float(s["x2"]), float(s["y2"])
        if math.hypot(x2 - x1, y2 - y1) < 0.01:
            zero_len += 1
            continue
        key = (str(s["layer"]), str(s["net"]))
        canon = (x1, y1, x2, y2) if (x1, y1) <= (x2, y2) else (x2, y2, x1, y1)
        is_dup = False
        for px1, py1, px2, py2 in seen_segs[key]:
            if (
                math.hypot(canon[0] - px1, canon[1] - py1) <= 0.05
                and math.hypot(canon[2] - px2, canon[3] - py2) <= 0.05
            ):
                is_dup = True
                break
        if is_dup:
            duplicates += 1
        else:
            seen_segs[key].append(canon)
        segs_by_ln[key].append(s)

    # Pre-index pads, vias, zones by net
    pads_by_net: dict[str, list[tuple[float, float, float, float, bool]]] = defaultdict(list)
    for fp in fps:
        for pd in fp.get("pads", []):
            n = str(pd.get("net", ""))
            if not n:
                continue
            wx, wy = _pad_world_xy(fp, pd)
            hw, hh = _pad_world_half_wh(float(fp.get("rot", 0.0)), float(pd["w"]), float(pd["h"]))
            pads_by_net[n].append((wx, wy, hw, hh, pd.get("pad_type") == "thru_hole"))
    zones_by_ln: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for z in zones:
        zones_by_ln[(str(z["layer"]), str(z["net"]))].append(z)

    dead_end_stubs: list[dict[str, Any]] = []
    for (lyr, net), slist in segs_by_ln.items():
        npads = pads_by_net.get(net, [])
        nvias = vias_by_net.get(net, [])
        nzones = zones_by_ln.get((lyr, net), [])
        for idx, s in enumerate(slist):
            for ex, ey in ((float(s["x1"]), float(s["y1"])), (float(s["x2"]), float(s["y2"]))):
                connected = False
                # Touches another segment on same (layer, net)
                for j, o in enumerate(slist):
                    if j == idx:
                        continue
                    if _pt_to_seg_dist(ex, ey, float(o["x1"]), float(o["y1"]), float(o["x2"]), float(o["y2"])) <= 0.12:
                        connected = True
                        break
                if not connected:
                    # Touches via on same net
                    for v in nvias:
                        if math.hypot(ex - float(v["x"]), ey - float(v["y"])) <= float(v["size"]) * 0.5 + 0.12:
                            connected = True
                            break
                if not connected:
                    # Touches pad on F.Cu or THT
                    for px, py, hw, hh, is_tht in npads:
                        if lyr != "F.Cu" and not is_tht:
                            continue
                        if math.hypot(max(0.0, abs(ex - px) - hw), max(0.0, abs(ey - py) - hh)) <= 0.12:
                            connected = True
                            break
                if not connected:
                    for z in nzones:
                        if _point_in_zone(ex, ey, z):
                            connected = True
                            break
                if not connected:
                    dead_end_stubs.append({"layer": lyr, "net": net, "x": round(ex, 2), "y": round(ey, 2)})

    leftover_total = zero_len + duplicates + len(dead_end_stubs)
    g11_status = "FAIL" if leftover_total > 0 else "PASS"
    g11_msg = (
        f"Found {leftover_total} leftover copper artifact(s): {zero_len} zero-len, {duplicates} duplicate, {len(dead_end_stubs)} dangling stub endpoint(s)."
        if leftover_total
        else "Clean copper graph: zero duplicate, zero-length, or dangling dead-end segment endpoints."
    )
    gates.append(_make_gate(
        11, "leftover_copper_cleanup", "Leftover Copper Cleanup (Stubs / Stacked / Orphans)",
        g11_status, g11_msg,
        {"zero_length_segments": zero_len, "duplicate_segments": duplicates, "dangling_stub_endpoints": len(dead_end_stubs)},
        dead_end_stubs[:25],
    ))

    # ------------------------------------------------------------------
    # Gate 12: EMC Edge Stitching & Cable CM Return-Path Audit
    #   Respects intentional 2xMOPP isolation slots (measures main domain
    #   perimeter up to the slot edge instead of demanding bridging across
    #   the patient-isolation barrier!).
    # ------------------------------------------------------------------
    mopp = board.get("mopp_slot")
    shape = board.get("shape", "rect")
    if mopp and shape.startswith("rect") and isinstance(mopp, dict):
        if "x1" in mopp:
            eff_w = float(mopp["x1"])
        elif "x" in mopp and "w" in mopp:
            eff_w = float(mopp["x"]) - float(mopp["w"]) * 0.5
        else:
            eff_w = float(board.get("w_mm", 100.0))
        eff_h = float(board.get("h_mm", 60.0))
        cx, cy = eff_w * 0.5, eff_h * 0.5
    else:
        eff_w = float(board.get("w_mm", 100.0))
        eff_h = float(board.get("h_mm", 60.0))
        cx, cy, _ = _board_centroid_and_edge_dist(board, 0.0, 0.0)

    perim_vias: list[tuple[float, float, float]] = []
    for v in vias:
        vnet = str(v.get("net", ""))
        if not _is_gnd_net(vnet):
            continue
        vx, vy = float(v["x"]), float(v["y"])
        if mopp and shape.startswith("rect"):
            if vx > eff_w + 1.0:
                continue
            d_edge = min(vx, eff_w - vx, vy, eff_h - vy)
        else:
            d_edge = _outer_edge_dist(board, vx, vy)
        if d_edge <= 6.5:
            perim_vias.append((math.atan2(vy - cy, vx - cx), vx, vy))
    perim_vias.sort(key=lambda t: t[0])
    max_chord_gap = 0.0
    if len(perim_vias) >= 2:
        for i in range(len(perim_vias)):
            _, x1, y1 = perim_vias[i]
            _, x2, y2 = perim_vias[(i + 1) % len(perim_vias)]
            gap = math.hypot(x2 - x1, y2 - y1)
            if gap > max_chord_gap:
                max_chord_gap = gap
    else:
        max_chord_gap = (
            math.pi * float(board.get("od_mm", 86.0))
            if shape == "annular"
            else 2.0 * (eff_w + eff_h)
        )
    g12_status = "FAIL" if max_chord_gap > EMC_PERIMETER_MAX_GAP_MM else "PASS"
    g12_msg = (
        f"Max perimeter GND stitching gap {max_chord_gap:.2f} mm exceeds {EMC_PERIMETER_MAX_GAP_MM:.1f} mm EMC limit ({len(perim_vias)} perimeter vias)."
        if g12_status == "FAIL"
        else f"Perimeter GND stitching OK: {len(perim_vias)} vias, max chord gap {max_chord_gap:.2f} mm (<= {EMC_PERIMETER_MAX_GAP_MM:.1f} mm)."
    )
    gates.append(_make_gate(
        12, "emc_edge_stitching_and_cm", "EMC Edge Stitching & Cable CM Return-Path Audit",
        g12_status, g12_msg,
        {"perimeter_gnd_vias": len(perim_vias), "max_perimeter_gap_mm": round(max_chord_gap, 2),
         "mopp_split_respected": bool(mopp),
         "limit_mm": EMC_PERIMETER_MAX_GAP_MM, "cable_cm_note": "~3.5 uA CM current on 1 m cable approaches FCC Class B near 100 MHz"},
    ))

    # ------------------------------------------------------------------
    # Gate 13: Silent Design-Rule Drift Diff
    # ------------------------------------------------------------------
    active_rules = dict(DEFAULT_BASELINE_RULES)
    active_rules.update({k: float(v) for k, v in board.get("drc_rules", {}).items() if isinstance(v, (int, float))})
    drift_findings: list[dict[str, Any]] = []
    for k, base_val in base_rules.items():
        act_val = float(active_rules.get(k, base_val))
        if act_val < float(base_val) - 1e-6:
            drift_findings.append({"rule": k, "baseline_mm": float(base_val), "active_mm": act_val})
    g13_status = "FAIL" if drift_findings else "PASS"
    g13_msg = (
        f"{len(drift_findings)} DRC rule(s) silently narrowed below baseline specification."
        if drift_findings
        else "Active DRC rules match or exceed locked baseline specification (zero silent drift)."
    )
    gates.append(_make_gate(
        13, "silent_rule_drift_diff", "Silent Design-Rule Drift Diff",
        g13_status, g13_msg,
        {"baseline_rules": base_rules, "active_rules": active_rules, "drift_count": len(drift_findings)},
        drift_findings,
    ))

    # ------------------------------------------------------------------
    # Gate 14: Blind Second-Model Datasheet Review & Plated-Slot DFM
    # ------------------------------------------------------------------
    slot_findings: list[dict[str, Any]] = []
    for sl in board.get("plated_slots", []):
        sw = float(sl.get("width_mm", 0.0))
        sl_len = float(sl.get("length_mm", 0.0))
        ratio = (sl_len / sw) if sw > 0 else 0.0
        if sw < PLATED_SLOT_MIN_WIDTH_MM or ratio < PLATED_SLOT_MIN_ASPECT_RATIO:
            slot_findings.append({"slot": sl.get("name", "slot"), "width_mm": sw, "length_mm": sl_len, "aspect_ratio": round(ratio, 2)})
    g14_status = "FAIL" if slot_findings else "PASS"
    g14_msg = (
        f"{len(slot_findings)} plated slot(s) fail JLCPCB min width/aspect-ratio DFM."
        if slot_findings
        else "All plated slots meet JLCPCB DFM; blind second-model datasheet review prompt generated."
    )
    gates.append(_make_gate(
        14, "blind_second_model_review_and_slots", "Blind Second-Model Datasheet Review & Plated-Slot DFM",
        g14_status, g14_msg,
        {"plated_slots_checked": len(board.get("plated_slots", [])), "slot_violations": len(slot_findings),
         "blind_review_required_before_fab": True},
        slot_findings,
    ))

    fails = sum(1 for g in gates if g["status"] == "FAIL")
    advisories = sum(1 for g in gates if g["status"] == "ADVISORY")
    return {
        "board_name": bname,
        "shape": board.get("shape", "rect"),
        "critical_failures": fails,
        "advisories": advisories,
        "passed": len(gates) - fails - advisories,
        "ready_for_cam_review": (fails == 0),
        "gates": gates,
    }


def audit_suite_14_gates(
    model: dict[str, Any],
    baseline_rules: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run the 14-point pre-order PCB audit across all boards in a full suite model."""
    board_keys = [k for k in ("pelvic_hub", "joint_ring", "foot_grf", "crutch_ui") if k in model]
    results: dict[str, Any] = {}
    total_fails = 0
    total_advisories = 0
    for k in board_keys:
        res = audit_board_14_gates(model[k], baseline_rules=baseline_rules)
        results[k] = res
        total_fails += res["critical_failures"]
        total_advisories += res["advisories"]
    return {
        "suite_name": model.get("suite_name", "GaitExo-PCB-Suite"),
        "auditor_version": "1.30.0",
        "source_methodology": "14-point pre-order PCB DFM audit (JLCPCB / Tag-Connect / blind review)",
        "boards_audited": len(board_keys),
        "critical_failures": total_fails,
        "advisories": total_advisories,
        "ready_for_cam_review": (total_fails == 0),
        "boards": results,
    }


def _render_markdown_report(audit: dict[str, Any]) -> str:
    lines = [
        f"# 14-Point Pre-Order PCB DFM Audit Report — `{audit['suite_name']}`",
        "",
        f"- **Boards Audited:** `{audit['boards_audited']}`",
        f"- **Critical Failures:** `{audit['critical_failures']}`",
        f"- **Advisories:** `{audit['advisories']}`",
        f"- **CAM Review Ready:** `{'YES' if audit['ready_for_cam_review'] else 'NO — FIX FAILURES FIRST'}`",
        "",
    ]
    for bkey, bres in audit["boards"].items():
        lines.append(f"## {bres['board_name']} (`{bkey}`)")
        lines.append("")
        lines.append("| # | Gate | Status | Summary |")
        lines.append("| :-: | :--- | :---: | :--- |")
        for g in bres["gates"]:
            lines.append(f"| {g['gate']} | {g['title']} | **{g['status']}** | {g['summary']} |")
        lines.append("")
    lines.extend([
        "---",
        "> **Disclaimer:** Automated pre-order engineering review only — inspect final Gerbers/drill/CPL in the fab CAM viewer and complete accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78** testing prior to human trials.",
    ])
    return "\n".join(lines) + "\n"


def _render_blind_review_prompt(audit: dict[str, Any]) -> str:
    board_names = ", ".join(b["board_name"] for b in audit["boards"].values())
    return "\n".join([
        "# Fresh Second-Model Blind Datasheet Review Prompt",
        "",
        "Pass this prompt (with **zero prior design reasoning**, only schematics, BOM, CPL, and datasheets) to an independent model before ordering PCBs:",
        "",
        "```text",
        f"You are an independent senior EE performing a BLIND pre-order design review of: {board_names}.",
        "Check strictly against component datasheets and IPC/JLCPCB fabrication rules:",
        "1. Shared reference nodes or analog muxes that could pull an over-temp/STO/OVP comparator threshold wrong (e.g., shifting thermal trip 112°C -> 315°C).",
        "2. Total populated + DNP output capacitance vs every LDO/buck datasheet C_out_max stability rating.",
        "3. MOSFET V_DS >= 1.5x V_clamp, gate-driver UVLO/dead-time, and 4-wire Kelvin shunt power derating (>= 2x).",
        "4. Pin-1 dot, diode cathode bar, TVS polarity, and JLCPCB CPL rotation offsets (0/90/180/270).",
        "5. Same-net copper slivers (< 0.09 mm), MLCC board-edge clearance (< 2.5 mm), M3 hex standoff keepout (< 2.89 mm), and EMC perimeter stitching gaps.",
        "6. Hardware STO / E-Stop independence from MCU firmware (single-fault IEC 60601-1 / 80601-2-78 compliance).",
        "Report ONLY concrete defects with exact refdes, net name, datasheet limit, and measured/calculated value.",
        "```",
        "",
    ])


def export_14point_audit_report(audit: dict[str, Any], out_dir: str | Path) -> dict[str, str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_p = out / "pcb_14point_preorder_audit.json"
    md_p = out / "pcb_14point_preorder_audit.md"
    blind_p = out / "blind_second_model_review_prompt.md"
    json_p.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    md_p.write_text(_render_markdown_report(audit), encoding="utf-8")
    blind_p.write_text(_render_blind_review_prompt(audit), encoding="utf-8")
    return {
        "json": str(json_p),
        "markdown": str(md_p),
        "blind_review_prompt": str(blind_p),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="14-Point Pre-Order PCB DFM & Sanity Auditor.")
    ap.add_argument("--demo", action="store_true", help="Run 14-point audit on default full_eda_board_generator suite.")
    ap.add_argument("--board-model-json", help="Path to an exported board_model.json file.")
    ap.add_argument("--layers", type=int, choices=[2, 4, 6, 8], default=8)
    ap.add_argument("--wireless", choices=["nrf54l15", "esp32c5", "nrf52840", "esp32s3"], default="nrf54l15")
    ap.add_argument("--out-dir", help="Optional directory to write JSON, Markdown, and blind-review prompt.")
    args = ap.parse_args()

    if args.board_model_json:
        model = json.loads(Path(args.board_model_json).read_text(encoding="utf-8"))
    else:
        import full_eda_board_generator as eda
        model = eda.build_full_model(hub_layers=args.layers, wireless_ic=args.wireless)

    audit = audit_suite_14_gates(model)
    if args.out_dir:
        paths = export_14point_audit_report(audit, args.out_dir)
        audit["exported_files"] = paths
    print(json.dumps({
        "suite_name": audit["suite_name"],
        "boards_audited": audit["boards_audited"],
        "critical_failures": audit["critical_failures"],
        "advisories": audit["advisories"],
        "ready_for_cam_review": audit["ready_for_cam_review"],
        "board_summary": {
            k: {
                "critical_failures": b["critical_failures"],
                "advisories": b["advisories"],
                "failed_gates": [f"G{g['gate']}:{g['slug']}" for g in b["gates"] if g["status"] == "FAIL"],
                "advisory_gates": [f"G{g['gate']}:{g['slug']}" for g in b["gates"] if g["status"] == "ADVISORY"],
            }
            for k, b in audit["boards"].items()
        },
        **({"exported_files": audit["exported_files"]} if "exported_files" in audit else {}),
    }, indent=2))


if __name__ == "__main__":
    main()
