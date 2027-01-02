#!/usr/bin/env python3
"""
PCB Passive & Protection Completeness Auditor for Wearable Gait-Robot PCBs.

Pure Python 3 standard library ONLY.
Parses real `.kicad_pcb` files directly to block sparse/unsafe boards that would
blow up or catch fire (missing fuses, missing buck/charger feedback dividers,
missing compensation/soft-start/VCAP caps, missing lower-side MOSFETs or gate
resistors, missing debounce/ESD/LED limiters).

Profiles:
  - gaitlite_4l
  - pelvic_hub_8l
  - joint_ring_6l
  - foot_grf_4l
  - crutch_ui_2l
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


_REF_RE = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')
_VAL_RE = re.compile(r'\(property\s+"Value"\s+"([^"]+)"')
_FP_RE = re.compile(r'^\s*"([^"]+)"')
_AT_RE = re.compile(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)')
_NET_RE = re.compile(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)')
_PAD_RE = re.compile(r'\(pad\s+"[^"]*"[^)]*(?:\([^()]*\)(?:[^()]*|\([^()]*\))*)*\)')
_EDGE_GR_CIRCLE_RE = re.compile(
    r'\(gr_circle\s+\(center\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)[^)]*(?:\([^()]*\)[^)]*)*\(layer\s+"Edge\.Cuts"\)',
    re.S,
)
_EDGE_GR_BLOCK_RE = re.compile(r'\(gr_(?:line|rect|arc|circle)\b[\s\S]*?\(layer\s+"Edge\.Cuts"\)[\s\S]*?\)')
_XY_TAG_RE = re.compile(r'\((?:start|end|mid|center)\s+([-\d.]+)\s+([-\d.]+)\)')

_CTRL_NET_PATTERNS = ("FB", "COMP", "SS", "RON", "UVLO", "VCAP", "BIAS")


def _extract_top_level_footprints(text: str) -> List[str]:
    """Extract each top-level (footprint ...) S-expression using balanced parens."""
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
                    fp_depth = 1
                    j = i + 1
                    in_s2 = False
                    while j < n and fp_depth > 0:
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
                                fp_depth += 1
                            elif c2 == ")":
                                fp_depth -= 1
                        j += 1
                    fps.append(text[start:j])
                    i = j
                    continue
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
        i += 1
    return fps


def parse_kicad_pcb(pcb_path: Path) -> Dict[str, Any]:
    """Extract footprints, references, values, and pad->net connectivity from a .kicad_pcb."""
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    footprints: List[Dict[str, Any]] = []
    net_pads: Dict[str, int] = defaultdict(int)
    for fp_body in _extract_top_level_footprints(text):
        fm = _FP_RE.match(fp_body[len("(footprint "):])
        fp_name = fm.group(1) if fm else ""
        rm = _REF_RE.search(fp_body)
        vm = _VAL_RE.search(fp_body)
        # First (at ...) directly inside footprint header (before any property/pad)
        header_end = fp_body.find("(property ")
        if header_end == -1:
            header_end = fp_body.find("(pad ")
        header_slice = fp_body[:header_end] if header_end != -1 else fp_body[:200]
        am = _AT_RE.search(header_slice)
        x = float(am.group(1)) if am else 0.0
        y = float(am.group(2)) if am else 0.0
        rot = float(am.group(3)) if (am and am.group(3) is not None) else 0.0
        ref = rm.group(1).strip() if rm else "?"
        val = vm.group(1).strip() if vm else ""
        pads_nets = []
        for nm in _NET_RE.finditer(fp_body):
            nname = nm.group(1).strip()
            if nname:
                pads_nets.append(nname)
                net_pads[nname] += 1
        footprints.append(
            {
                "ref": ref,
                "value": val,
                "footprint": fp_name,
                "x": x,
                "y": y,
                "rot_deg": rot,
                "nets": pads_nets,
            }
        )
    return {
        "path": str(pcb_path),
        "footprint_count": len(footprints),
        "footprints": footprints,
        "net_pad_counts": dict(net_pads),
    }


def _matches_sexpr_head(text: str, pos: int, head: str) -> bool:
    """Match '(head' followed by whitespace or ')' at pos."""
    token = "(" + head
    if not text.startswith(token, pos):
        return False
    end = pos + len(token)
    return end < len(text) and text[end] in (" ", "\t", "\n", "\r", ")")


def _extract_top_level_gr_edge_cuts(text: str) -> List[str]:
    """Extract top-level (gr_* ...) blocks lying on Edge.Cuts."""
    blocks: List[str] = []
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
                if depth == 1 and any(
                    _matches_sexpr_head(text, i, h)
                    for h in ("gr_line", "gr_rect", "gr_arc", "gr_circle")
                ):
                    start = i
                    bdepth = 1
                    j = i + 1
                    in_s2 = False
                    while j < n and bdepth > 0:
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
                                bdepth += 1
                            elif c2 == ")":
                                bdepth -= 1
                        j += 1
                    blk = text[start:j]
                    if '(layer "Edge.Cuts")' in blk:
                        blocks.append(blk)
                    i = j
                    continue
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)
        i += 1
    return blocks


def _connector_local_entry_spec(fp_name: str) -> Optional[Tuple[float, float, float]]:
    """
    Verified KiCad 10 rot=0 deg local cable-entry / mating opening vector (ex, ey)
    and approximate reach_mm from footprint origin to the mating face in KiCad
    Y-down board coordinates. Returns None for vertical/non-edge parts.
    """
    u = fp_name.upper()
    if "VERTICAL" in u or "U.FL" in u or "TAG-CONNECT" in u or "PINHEADER" in u:
        return None
    if "JST_GH_SM" in u and "HORIZONTAL" in u:
        return (0.0, 1.0, 3.9)
    if "JST_XH_S" in u and "HORIZONTAL" in u:
        return (0.0, 1.0, 10.4)
    if "TERMINALBLOCK_PHOENIX_MKDS" in u and "HORIZONTAL" in u:
        return (0.0, 1.0, 5.7)
    if "USB_C_RECEPTACLE_GCT_USB4105" in u and "HORIZONTAL" in u:
        return (0.0, 1.0, 5.0)
    if "MICROSD_HC_HIROSE_DM3AT" in u:
        return (0.0, 1.0, 13.7)
    if "RJ45_ABRACON_ARJP11A" in u and "HORIZONTAL" in u:
        return (0.0, 1.0, 21.2)
    if "AMASS_XT30PW-M" in u and "HORIZONTAL" in u:
        return (0.0, -1.0, 14.5)
    if "AMASS_XT90PW-M" in u and "HORIZONTAL" in u:
        return (0.0, -1.0, 19.5)
    return None


def _rotate_kicad_vec(ex: float, ey: float, rot_deg: float) -> Tuple[float, float]:
    """KiCad Y-down CCW rotation by rot_deg."""
    rad = math.radians(rot_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    return (ex * c + ey * s, -ex * s + ey * c)


def _recommended_rot_deg(ex: float, ey: float, ox: float, oy: float) -> float:
    """Nearest 90-degree multiple maximizing alignment with outward normal (ox, oy)."""
    best_deg = 0.0
    best_dot = -2.0
    for deg in (0.0, 90.0, 180.0, -90.0):
        wx, wy = _rotate_kicad_vec(ex, ey, deg)
        d = wx * ox + wy * oy
        if d > best_dot:
            best_dot = d
            best_deg = deg
    return best_deg


def audit_kicad_connector_orientations(pcb_path: Path, min_dot: float = 0.5) -> Dict[str, Any]:
    """
    Pure-stdlib automated connector-orientation auditor for KiCad .kicad_pcb files.

    Detects horizontal edge-entry connectors (JST GH, Phoenix MKDS, USB-C USB4105,
    Hirose DM3AT microSD, Abracon RJ45, AMASS XT30PW-M) whose mating opening points
    inward toward the board interior instead of outward toward the nearest Edge.Cuts
    boundary (rectangular or circular).
    """
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    parsed = parse_kicad_pcb(pcb_path)
    edge_blocks = _extract_top_level_gr_edge_cuts(text)

    # Detect outer circular Edge.Cuts (e.g., annular JointRing-6L) vs rectangular bbox
    circles: List[Tuple[float, float, float]] = []
    xs: List[float] = []
    ys: List[float] = []
    for blk in edge_blocks:
        if _matches_sexpr_head(blk, 0, "gr_circle"):
            pts = [(float(m.group(1)), float(m.group(2))) for m in _XY_TAG_RE.finditer(blk)]
            if len(pts) >= 2:
                cx, cy = pts[0]
                ex, ey = pts[1]
                r = math.hypot(ex - cx, ey - cy)
                circles.append((cx, cy, r))
        else:
            for m in _XY_TAG_RE.finditer(blk):
                xs.append(float(m.group(1)))
                ys.append(float(m.group(2)))

    board_shape = "unknown"
    circle_outer: Optional[Tuple[float, float, float]] = None
    bbox: Optional[Tuple[float, float, float, float]] = None
    if circles and not xs:
        circle_outer = max(circles, key=lambda c: c[2])
        board_shape = "circle"
    elif xs and ys:
        bbox = (min(xs), min(ys), max(xs), max(ys))
        board_shape = "rect"

    checked: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []

    for fp in parsed["footprints"]:
        spec = _connector_local_entry_spec(fp["footprint"])
        if spec is None:
            continue
        local_vec = (spec[0], spec[1])
        reach_mm = spec[2]
        x, y, rot = fp["x"], fp["y"], fp["rot_deg"]
        wx, wy = _rotate_kicad_vec(local_vec[0], local_vec[1], rot)
        # Physical mating-opening tip (handles deep bodies like XT30PW-M / RJ45 / microSD)
        ox_pt = x + wx * reach_mm
        oy_pt = y + wy * reach_mm

        if board_shape == "circle" and circle_outer is not None:
            cx, cy, r_out = circle_outer
            dx, dy = x - cx, y - cy
            dist_c = math.hypot(dx, dy)
            if dist_c < 1e-6:
                ox, oy = 1.0, 0.0
            else:
                ox, oy = dx / dist_c, dy / dist_c
            edge_name = "OUTER_RIM"
            edge_dist = round(abs(r_out - math.hypot(ox_pt - cx, oy_pt - cy)), 2)
        elif board_shape == "rect" and bbox is not None:
            min_x, min_y, max_x, max_y = bbox
            dists = [
                ("LEFT(-X)", abs(ox_pt - min_x), (-1.0, 0.0)),
                ("RIGHT(+X)", abs(max_x - ox_pt), (1.0, 0.0)),
                ("TOP(-Y)", abs(oy_pt - min_y), (0.0, -1.0)),
                ("BOT(+Y)", abs(max_y - oy_pt), (0.0, 1.0)),
            ]
            edge_name, raw_d, (ox, oy) = min(dists, key=lambda t: t[1])
            edge_dist = round(raw_d, 2)
        else:
            continue

        dot = wx * ox + wy * oy
        ok = dot >= min_dot
        rec_rot = _recommended_rot_deg(local_vec[0], local_vec[1], ox, oy)
        entry = {
            "ref": fp["ref"],
            "value": fp["value"],
            "footprint": fp["footprint"],
            "xy": [round(x, 2), round(y, 2)],
            "rot_deg": round(rot, 1),
            "nearest_edge": edge_name,
            "edge_dist_mm": edge_dist,
            "entry_vec": [round(wx, 3), round(wy, 3)],
            "outward_vec": [round(ox, 3), round(oy, 3)],
            "dot": round(dot, 3),
            "ok": ok,
            "recommended_rot_deg": round(rec_rot, 1),
        }
        checked.append(entry)
        if not ok:
            failures.append(entry)

    return {
        "board": str(pcb_path),
        "board_shape": board_shape,
        "checked_count": len(checked),
        "failed_count": len(failures),
        "all_outward_ok": len(failures) == 0,
        "connectors": checked,
        "failures": failures,
    }


def _has_ref(refs: set, prefix_or_exact: str) -> bool:
    u = prefix_or_exact.upper()
    return any(r.upper() == u or r.upper().startswith(u) for r in refs)


def _parse_resistor_ohm(val: str) -> Optional[float]:
    """Parse SMD resistor value strings such as '205k', '1.0M', '4.7R', '442k_1%'."""
    s = val.strip().split("_")[0].replace("Ω", "").replace("OHM", "").replace("ohm", "").strip()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*([kKmMrR]?)$", s)
    if not m:
        return None
    num = float(m.group(1))
    suf = m.group(2).upper()
    if suf == "K":
        return num * 1e3
    if suf == "M":
        return num * 1e6
    return num


def _chopper_thresholds_v(fps: List[Dict[str, Any]], v_ref: float = 1.24, v_drv_hi: float = 5.0) -> Optional[tuple]:
    by_ref = {f["ref"]: f["value"] for f in fps}
    if not all(k in by_ref for k in ("R_BRK_OV1", "R_BRK_OV2", "R_BRK_HYST")):
        return None
    r1 = _parse_resistor_ohm(by_ref["R_BRK_OV1"])
    r2 = _parse_resistor_ohm(by_ref["R_BRK_OV2"])
    rh = _parse_resistor_ohm(by_ref["R_BRK_HYST"])
    if not r1 or not r2 or not rh or r2 <= 0 or rh <= 0:
        return None
    base = v_ref * (1.0 + r1 / r2 + r1 / rh)
    return base, base - v_drv_hi * (r1 / rh)


def _count_refs(refs: List[str], regex: str) -> int:
    pat = re.compile(regex, re.IGNORECASE)
    return sum(1 for r in refs if pat.match(r))


def _check_floating_ctrl_nets(net_pad_counts: Dict[str, int]) -> Tuple[bool, List[str]]:
    floating: List[str] = []
    for nname, cnt in sorted(net_pad_counts.items()):
        nu = nname.upper()
        # Ignore harmless single-char or GND/unconnected names; check token match
        tokens = re.split(r'[^A-Z0-9]+', nu)
        if any(tok in _CTRL_NET_PATTERNS for tok in tokens) and cnt < 2:
            floating.append(f"{nname} (pads={cnt})")
    return (len(floating) == 0), floating


_IGNORED_SINGLE_PAD_NETS = {"NC", "GND", "PE_GND", "AC_L", "AC_N", "V48_RAW", "VBAT_RAW", "VBUS_RAW", "V58_CHG_DOCK"}


def _check_no_single_pad_signal_nets(net_pad_counts: Dict[str, int]) -> Tuple[bool, List[str]]:
    singles: List[str] = []
    for nname, cnt in sorted(net_pad_counts.items()):
        nu = nname.upper().strip()
        if not nu or nu in _IGNORED_SINGLE_PAD_NETS or nu.startswith("UNCONNECTED"):
            continue
        if cnt < 2:
            singles.append(f"{nname} (pads={cnt})")
    return (len(singles) == 0), singles


def audit_board(pcb_path: Path, profile: str) -> Dict[str, Any]:
    parsed = parse_kicad_pcb(pcb_path)
    fps = parsed["footprints"]
    refs = [f["ref"] for f in fps]
    ref_set = set(refs)
    net_counts = parsed["net_pad_counts"]

    # Prefix statistics
    n_r = _count_refs(refs, r"^(R|RT)[A-Z0-9_]*$")
    n_c = _count_refs(refs, r"^C[A-Z0-9_]*$")
    n_q = _count_refs(refs, r"^Q[A-Z0-9_]*$")
    n_f = _count_refs(refs, r"^F[0-9_A-Z]*$") - _count_refs(refs, r"^FB[A-Z0-9_]*$")
    n_fb = _count_refs(refs, r"^FB[A-Z0-9_]*$")
    n_d_tvs = sum(
        1 for f in fps
        if f["ref"].upper().startswith("D") and any(k in (f["ref"] + " " + f["value"]).upper() for k in ("TVS", "SMDJ", "SMBJ", "ESD", "USBLC6"))
    )
    n_bulk = sum(
        1 for f in fps
        if f["ref"].upper().startswith("C") and any(k in (f["ref"] + " " + f["footprint"] + " " + f["value"]).upper() for k in ("ELEC", "BULK", "220UF", "100UF", "CP_ELEC"))
    )
    n_sw = _count_refs(refs, r"^SW[A-Z0-9_]*$")
    n_led = sum(
        1 for f in fps
        if f["ref"].upper().startswith("D_LED") or f["ref"].upper().startswith("LED") or "LED_" in f["footprint"].upper()
    )

    checks: Dict[str, bool] = {}
    details: Dict[str, Any] = {}

    # Universal gate: no floating regulator/core control nets
    ctrl_ok, floating = _check_floating_ctrl_nets(net_counts)
    checks["no_floating_ctrl_nets"] = ctrl_ok
    if not ctrl_ok:
        details["floating_ctrl_nets"] = floating

    # Universal gate: horizontal edge-entry connectors face outward toward Edge.Cuts
    conn_audit = audit_kicad_connector_orientations(pcb_path)
    if conn_audit["checked_count"] > 0:
        checks["connectors_face_outward"] = conn_audit["all_outward_ok"]
        if not conn_audit["all_outward_ok"]:
            details["inward_facing_connectors"] = [
                f"{c['ref']} @({c['xy'][0]},{c['xy'][1]}) rot={c['rot_deg']}° "
                f"edge={c['nearest_edge']} dot={c['dot']} -> use rot={c['recommended_rot_deg']}°"
                for c in conn_audit["failures"]
            ]

    # Universal gate: no 1-pad disconnected signal nets
    sp_ok, singles = _check_no_single_pad_signal_nets(net_counts)
    checks["no_single_pad_signal_nets"] = sp_ok
    if not sp_ok:
        details["single_pad_signal_nets"] = singles

    # Universal gate: no USBLC6-2SC6 4-channel misuse or >5.5V VBUS on USBLC6-2SC6
    pmap_all = _parse_fp_pin_nets(pcb_path)
    esd_violations: List[str] = []
    tlv_violations: List[str] = []
    pkg_violations: List[str] = []
    for f in fps:
        ref = f["ref"]
        val_u = f["value"].upper()
        fp_u = f["footprint"].upper()
        pins = pmap_all.get(ref, {})
        if "USBLC6-2" in val_u:
            p1, p3, p4, p5, p6 = pins.get("1", ""), pins.get("3", ""), pins.get("4", ""), pins.get("5", ""), pins.get("6", "")
            if (p1 and p6 and p1 != p6) or (p3 and p4 and p3 != p4):
                esd_violations.append(f"{ref}: USBLC6-2SC6 shorts {p1}<->{p6} / {p3}<->{p4} (use USBLC6-4SC6)")
            if p5 and any(hv in p5.upper() for hv in ("VBUS_USBC", "V48", "V58", "VBAT")):
                esd_violations.append(f"{ref}: USBLC6-2SC6 pin 5 VBUS (5.25V max) on HV rail {p5}")
        if "TLV431" in val_u:
            # TI TLV431DBZ SOT-23-3: 1=REF, 2=CATHODE, 3=ANODE
            if pins.get("2", "").upper() == "GND":
                tlv_violations.append(f"{ref}: TLV431DBZ pin 2 (CATHODE) shorted to GND (pin 3 is ANODE)")
        if "IPT015N10N5" in val_u and "TDSON-8" in fp_u:
            pkg_violations.append(f"{ref}: IPT015N10N5 is TOLL (PG-HSOF-8), NOT TDSON-8 (use ISC036N10NM6)")
        if "NORA-B206" in val_u and "MDBT50Q" in fp_u:
            pkg_violations.append(f"{ref}: NORA-B206-10B incompatible with Raytac_MDBT50Q footprint")
        if "ADS1256" in val_u and "HTSSOP-28" in fp_u:
            pkg_violations.append(f"{ref}: ADS1256IDBR is SSOP-28 5.3mm, NOT HTSSOP-28 4.4mm")
        if "LM5164DDAR" in val_u and "SOIC-8_" in fp_u and "1EP" not in fp_u:
            pkg_violations.append(f"{ref}: LM5164DDAR requires SOIC-8-1EP thermal pad footprint")
        if val_u == "40V_NMOS":
            pkg_violations.append(f"{ref}: Generic placeholder value '40V_NMOS' — specify real MPN (e.g. BSC016N06NS)")
        if val_u == "SS34" and "SOD-123" in fp_u:
            pkg_violations.append(f"{ref}: SS34 (3A) requires D_SMA/D_SMB, NOT SOD-123")
        if ref == "L_CHG" and "IFSC-1515" in fp_u:
            pkg_violations.append(f"{ref}: 4x4mm IFSC-1515AH saturates on charger inductor (use SRP1038C/SRP1245A)")
    if esd_violations or any("USBLC6" in f["value"].upper() for f in fps):
        checks["no_usblc6_2sc6_misuse_or_hv_vbus"] = len(esd_violations) == 0
        if esd_violations:
            details["esd_violations"] = esd_violations
    if tlv_violations or any("TLV431" in f["value"].upper() for f in fps):
        checks["no_tlv431_cathode_to_gnd"] = len(tlv_violations) == 0
        if tlv_violations:
            details["tlv431_violations"] = tlv_violations
    checks["no_package_mismatch_or_generic_mpn"] = len(pkg_violations) == 0
    if pkg_violations:
        details["pkg_violations"] = pkg_violations

    # Universal DFM gate (enforced on real KiCad PCBs containing (via or (setup blocks)
    raw_pcb_txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    if "(via " in raw_pcb_txt or "(setup" in raw_pcb_txt:
        drills = [float(d) for d in re.findall(r'\(via\b[^)]*?\(drill\s+([0-9.]+)\)', raw_pcb_txt)]
        if drills:
            min_dr = min(drills)
            checks["dfm_via_drill_ge_020mm"] = min_dr >= 0.199
            if min_dr < 0.199:
                details["min_via_drill_mm"] = min_dr
        if "(setup" in raw_pcb_txt:
            has_cu_stackup = bool(re.search(r'\(stackup\b[\s\S]*?\(type\s+"copper"\)', raw_pcb_txt))
            checks["pcb_stackup_defined"] = has_cu_stackup
            if not has_cu_stackup:
                details["stackup_error"] = "Missing copper/dielectric layers inside (stackup ...)"

    # Universal gate: no physically impossible undersized HV bulk electrolytic (e.g. 47/100uF 80-100V in 6.3x9.9!)
    undersized_hv_caps: List[str] = []
    for f in fps:
        fu = f["footprint"].upper()
        vu = f["value"].upper()
        if "CP_ELEC_6.3" in fu or "CP_ELEC_5" in fu or "CP_ELEC_4" in fu:
            is_hv = ("80V" in vu or "100V" in vu)
            is_big_cap = ("47UF" in vu or "100UF" in vu or "220UF" in vu)
            if is_hv and is_big_cap:
                undersized_hv_caps.append(f"{f['ref']}({f['value']} in {f['footprint'].split(':')[-1]})")
    checks["no_undersized_hv_electrolytic_fp"] = len(undersized_hv_caps) == 0
    if undersized_hv_caps:
        details["undersized_hv_caps"] = undersized_hv_caps

    # Universal gate: no low-voltage LDO (e.g. TPS7A20xx, 6.5V abs max) directly on high-voltage bus (48V / 21.6V)
    hv_ldo_violations: List[str] = []
    for f in fps:
        vu = f["value"].upper()
        if any(tok in vu for tok in ("TPS7A20", "AP2112", "AMS1117", "MIC5205")):
            if any(n in ("V48_BUS", "V48_RAW", "VBAT_21V6", "VBAT_RAW") for n in f["nets"]):
                hv_ldo_violations.append(f"{f['ref']} ({f['value']})")
    checks["no_overvoltage_ldo_on_48v"] = len(hv_ldo_violations) == 0
    if hv_ldo_violations:
        details["overvoltage_ldo_violations"] = hv_ldo_violations

    # Universal gate: dedicated SWD firmware flashing header + NRST filter + BOOT0 pull-down (on boards with an MCU)
    has_mcu = any(f["ref"].upper() in ("U_MCU", "U_H7") or "STM32" in f["value"].upper() for f in fps)
    # Universal gate: CAN-FD boards must use an FDCAN-capable MCU (NOT STM32G031!) + external HSE crystal (ISO 11898-1)
    has_can_phy = any(f["ref"].upper().startswith("U_CAN") for f in fps)
    if has_can_phy and has_mcu:
        mcu_vals = [f["value"].upper() for f in fps if f["ref"].upper() in ("U_MCU", "U_H7") or "STM32" in f["value"].upper()]
        no_g031_on_can = not any("STM32G031" in v for v in mcu_vals)
        has_hse_xtal = any(f["ref"].upper().startswith("Y") and "ADC" not in f["ref"].upper() and "ECAT" not in f["ref"].upper() for f in fps)
        checks["canfd_board_has_hse_crystal_and_fdcan_mcu"] = no_g031_on_can and has_hse_xtal
        if not no_g031_on_can:
            details["canfd_mcu_error"] = "STM32G031 has NO FDCAN peripheral — upgrade to STM32G431/G474/G0B1/H7"
        if not has_hse_xtal:
            details["canfd_clock_error"] = "Missing external HSE crystal (±20–50 ppm) for ISO 11898-1 CAN-FD 5 Mbps"
    if has_mcu:
        swd_ok = (
            (_has_ref(ref_set, "J_SWD_MCU") or _has_ref(ref_set, "J_SWD_BMS"))
            and _has_ref(ref_set, "R_NRST")
            and _has_ref(ref_set, "C_NRST")
            and (_has_ref(ref_set, "R_BOOT0") or any("STM32G031" in f["value"].upper() for f in fps))
        )
        if _has_ref(ref_set, "U_RF"):
            swd_ok = swd_ok and _has_ref(ref_set, "J_SWD_RF") and ("RF_SWDIO" in net_counts) and ("RF_SWCLK" in net_counts)
            # Raytac MDBT50Q-1MV2 (nRF52840) official pinout: P0.18/nRESET = Pin 40 (NOT Pin 43 / P0.21!)
            rf_pins = _parse_fp_pin_nets(pcb_path).get("U_RF", {})
            checks["nrf52840_mdbt50q_pin40_reset_and_swd_esd"] = (
                "RST" in rf_pins.get("40", "").upper()
                and "RST" not in rf_pins.get("43", "").upper()
                and "SWDIO" in rf_pins.get("51", "").upper()
                and "SWCLK" in rf_pins.get("53", "").upper()
                and _has_ref(ref_set, "D_RF_SWD_ESD")
                and _has_ref(ref_set, "R_RF_SWDIO")
                and _has_ref(ref_set, "R_RF_SWCLK")
                and _has_ref(ref_set, "R_RF_RST")
                and _has_ref(ref_set, "C_RF_RST")
            )
    else:
        swd_ok = True
    checks["has_dedicated_swd_and_boot0"] = swd_ok

    # Universal MCU gate: SWD debugger ESD + 33R damping + 10k PU/PD conditioning
    if has_mcu:
        is_g031_boot0_shared = any("STM32G031" in f["value"].upper() for f in fps) and _has_ref(ref_set, "R_BOOT0")
        checks["swd_debugger_protection_and_conditioning"] = (
            _has_ref(ref_set, "D_SWD_ESD")
            and _has_ref(ref_set, "R_SWDIO")
            and _has_ref(ref_set, "R_SWCLK")
            and _has_ref(ref_set, "R_SWD_PU")
            and (_has_ref(ref_set, "R_SWD_PD") or is_g031_boot0_shared)
        )
        checks["vdda_dual_cap_decoupling"] = _count_refs(refs, r"^C_VDDA\d*$") >= 2

    # Universal gate: LED series current-limiting check (no LED directly between power rail and MCU GPIO!)
    power_rails = {"3V3", "3V3_DIG", "3V3_RF", "5V", "5VA", "5V_IN", "V48_BUS", "VBAT_21V6", "VBUS_USBC"}
    mcu_nets: set = set()
    for f in fps:
        if f["ref"].upper() in ("U_MCU", "U_H7") or "STM32" in f["value"].upper():
            for nn in f["nets"]:
                if nn and nn not in power_rails and nn not in ("GND", "NC"):
                    mcu_nets.add(nn)
    led_short_violations: List[str] = []
    dumb_status_leds: List[str] = []
    for f in fps:
        if f["ref"].upper().startswith("D_LED") or ("LED_" in f["footprint"].upper()):
            ns = [n for n in f["nets"] if n]
            has_pwr = any(n in power_rails for n in ns)
            has_mcu = any(n in mcu_nets for n in ns)
            if has_pwr and has_mcu:
                led_short_violations.append(f"{f['ref']} ({','.join(ns)})")
            if f["ref"].upper() in ("D_LED_STAT", "D_LED_FLT") and mcu_nets and not has_mcu:
                dumb_status_leds.append(f"{f['ref']} ({','.join(ns)})")
    checks["led_series_current_limit_no_mcu_short"] = len(led_short_violations) == 0
    if led_short_violations:
        details["led_short_violations"] = led_short_violations
    if any(f["ref"].upper() in ("D_LED_STAT", "D_LED_FLT") for f in fps):
        checks["status_fault_leds_mcu_driven"] = len(dumb_status_leds) == 0
        if dumb_status_leds:
            details["dumb_status_leds"] = dumb_status_leds

    # Universal gate: SW_* tactile buttons have ESD diode + 1k series protection resistors
    if n_sw > 0:
        has_sw_esd = _has_ref(ref_set, "D_SW_ESD") or _count_refs(refs, r"^D_ESD\d*$") >= n_sw
        has_sw_sr = _count_refs(refs, r"^R_SR\d*$") >= n_sw or _count_refs(refs, r"^R_SWS\d*$") >= n_sw
        checks["buttons_have_series_r_and_esd"] = has_sw_esd and has_sw_sr

    if profile == "gaitlite_4l":
        checks["has_fuses_bat_and_vbus"] = _has_ref(ref_set, "F_BAT") and _has_ref(ref_set, "F_VBUS")
        checks["has_tvs_and_usb_esd"] = _has_ref(ref_set, "D_TVS") and _has_ref(ref_set, "D_USB_ESD")
        checks["has_bulk_electrolytics_ge_2"] = _count_refs(refs, r"^C_ELEC_") >= 2
        checks["resistor_count_ge_30"] = n_r >= 30
        checks["capacitor_count_ge_50"] = n_c >= 50
        u5v_is_lm5164 = any(f["ref"] == "U_5V" and "LM5164" in f["value"].upper() for f in fps)
        if u5v_is_lm5164:
            checks["tps54331_fb_comp_ss"] = all(
                _has_ref(ref_set, k) for k in ("R_FB1", "R_FB2", "R_RON", "R_EN1", "R_EN2", "C_BUCK_BT")
            )
        else:
            checks["tps54331_fb_comp_ss"] = all(
                _has_ref(ref_set, k) for k in ("R_FB1", "R_FB2", "R_COMP", "C_COMP1", "C_COMP2", "C_SS")
            )
        checks["bq25756_4sw_and_shunts"] = (
            _count_refs(refs, r"^Q_CHG_") >= 4
            and _has_ref(ref_set, "R_AC_SHUNT")
            and _has_ref(ref_set, "R_BAT_SHUNT")
            and _has_ref(ref_set, "R_CHGFB1")
            and _has_ref(ref_set, "R_CHGFB2")
            and _has_ref(ref_set, "D_BTST1")
            and _has_ref(ref_set, "D_BTST2")
            and _has_ref(ref_set, "C_DRVSUP")
            and _has_ref(ref_set, "R_ACUV1")
            and _has_ref(ref_set, "R_ACUV2")
            and _has_ref(ref_set, "C_ACSNS")
            and _has_ref(ref_set, "C_BATSNS")
            and _has_ref(ref_set, "D_STAT1")
            and _has_ref(ref_set, "D_STAT2")
            and _has_ref(ref_set, "J_BMS")
            and any(f["ref"] == "D_BTST1" and "BAT46W" in f["value"].upper() for f in fps)
            and any(f["ref"] == "U_PD" and "STUSB4500" in f["value"].upper() for f in fps)
            and any(f["ref"] == "R_TS1" and "5.23" in f["value"] for f in fps)
            and any(f["ref"] == "R_TS2" and "30.1" in f["value"] for f in fps)
        )
        checks["drv8316_buck_resistors"] = _has_ref(ref_set, "R_BK_L") and _has_ref(ref_set, "R_BK_R")
        checks["vdda_ferrite_and_boot"] = _has_ref(ref_set, "FB_VDDA") and _has_ref(ref_set, "R_NRST") and _has_ref(ref_set, "R_BOOT0")
        checks["vbat_adc_and_ntc"] = _has_ref(ref_set, "R_VBAT1") and _has_ref(ref_set, "R_VBAT2") and _has_ref(ref_set, "RT_BRD")
        checks["onboard_hmi_sw_and_leds"] = n_sw >= 4 and n_led >= 3
        checks["has_dual_3phase_motor_output_ports"] = (
            any(f["ref"] == "J_MOT_L" and {"ML_U", "ML_V", "ML_W"}.issubset(set(f["nets"])) for f in fps)
            and any(f["ref"] == "J_MOT_R" and {"MR_U", "MR_V", "MR_W"}.issubset(set(f["nets"])) for f in fps)
        )
        checks["has_external_hmi_panel_breakout"] = _has_ref(ref_set, "J_HMI_PANEL")
        checks["gaitlite_has_estop_and_pwr_kill"] = (
            _has_ref(ref_set, "J_ESTOP") and _has_ref(ref_set, "R_STO_PD") and _has_ref(ref_set, "Q_PWR_KILL")
        )
        # Fail-Safe E-Stop Polarity: DRV8316 DRVOFF is Active-HIGH, so NC E-Stop must ground DRVOFF when closed
        estop_pins = _parse_fp_pin_nets(pcb_path).get("J_ESTOP", {})
        if estop_pins:
            drv_l_pins = _parse_fp_pin_nets(pcb_path).get("U_DRV_L", {})
            if drv_l_pins.get("21") in ("STO_KILL", "DRVOFF_SAFE", "DRVOFF_ALL"):
                checks["gaitlite_estop_failsafe_polarity"] = (
                    estop_pins.get("1") == "GND" and _has_ref(ref_set, "R_STO_PU")
                )
        d_sto_fps = [f for f in fps if f["ref"] == "D_STO_OR"]
        if d_sto_fps:
            checks["gaitlite_estop_or_diode_bat54c"] = all(
                "BAT54C" in f["value"].upper() and "BAT54A" not in f["value"].upper()
                for f in d_sto_fps
            )
        gw_chop = _chopper_thresholds_v(fps)
        if gw_chop is not None:
            v_on_gw, v_off_gw = gw_chop
            checks["gaitlite_chopper_voff_above_vbat_max"] = (v_off_gw > 25.2) and (v_on_gw < 28.0)
        checks["diff_canfd_phy_and_damped_spi"] = (
            _has_ref(ref_set, "U_CAN") and _has_ref(ref_set, "L_CAN_CMC") and _has_ref(ref_set, "D_CAN_ESD")
            and _has_ref(ref_set, "R_CT1") and _has_ref(ref_set, "R_CT2") and _has_ref(ref_set, "C_CT")
            and _has_ref(ref_set, "R_CAN_STB")
            and _has_ref(ref_set, "R_EL1") and _has_ref(ref_set, "R_ER1")
        )
        checks["active_regen_chopper_and_emi_filters"] = (
            _has_ref(ref_set, "Q_BRK") and _has_ref(ref_set, "R_BRK_DUMP") and _has_ref(ref_set, "D_BRK_FW")
            and _has_ref(ref_set, "U_BRK_CMP") and _has_ref(ref_set, "U_BRK_REF") and _has_ref(ref_set, "FB_5V_PI")
            and _count_refs(refs, r"^R_SNUB_[LR][UVW]$") >= 6
            and _count_refs(refs, r"^C_SNUB_[LR][UVW]$") >= 6
        )
        checks["drv8316_has_2ch_foc_csa_vref_and_bkfb"] = (
            _count_refs(refs, r"^R_CS_[LR]B$") >= 2
            and _count_refs(refs, r"^C_CS_[LR]B$") >= 2
            and _count_refs(refs, r"^C_VREF_[LR]$") >= 2
            and any(f["ref"] == "U_DRV_L" and "BK_L" in f["nets"] and "DRV_CS_LB" in f["nets"] for f in fps)
            and any(f["ref"] == "U_DRV_R" and "BK_R" in f["nets"] and "DRV_CS_RB" in f["nets"] for f in fps)
        )

    elif profile == "pelvic_hub_8l":
        checks["has_fuse_48v"] = _has_ref(ref_set, "F_48V")
        checks["has_tvs_and_bulk_ge_2"] = n_d_tvs >= 1 and _count_refs(refs, r"^C_48_BULK") >= 2
        checks["resistor_count_ge_30"] = n_r >= 30
        checks["capacitor_count_ge_32"] = n_c >= 32
        checks["lm5164_ctrl_passives"] = all(
            _has_ref(ref_set, k) for k in ("R_FB1", "R_FB2", "R_RON", "R_UVLO1", "R_UVLO2", "C_BST")
        )
        checks["stm32h7_vcap_and_boot"] = (
            _has_ref(ref_set, "C_VCAP1") and _has_ref(ref_set, "C_VCAP2") and _has_ref(ref_set, "R_NRST") and _has_ref(ref_set, "R_BOOT0")
        )
        checks["lan9252_bias_and_term"] = (
            _has_ref(ref_set, "R_BIAS") and _count_refs(refs, r"^R_ETH[1-4]$") >= 4
            and _has_ref(ref_set, "C_VDDCR2") and _has_ref(ref_set, "C_ETH_CT")
        )
        checks["lan9252_has_sii_eeprom_and_rst"] = (
            _has_ref(ref_set, "U_EE") and _has_ref(ref_set, "R_EESDA") and _has_ref(ref_set, "R_EESCL")
            and _has_ref(ref_set, "R_ECAT_RST") and _has_ref(ref_set, "C_ECAT_RST") and _has_ref(ref_set, "R_E2PSIZE")
            and _has_ref(ref_set, "J_CHG_OUT") and _has_ref(ref_set, "F_CHG")
        )
        pin_nets_map = _parse_fp_pin_nets(pcb_path)
        h7_pins = pin_nets_map.get("U_H7", {})
        rbias_ok = any(f["ref"] == "R_BIAS" and "12.1K" in f["value"].upper() for f in fps)
        vcap1_ok = any(f["ref"] == "C_VCAP1" and "2.2UF" in f["value"].upper() for f in fps)
        vcap2_ok = any(f["ref"] == "C_VCAP2" and "2.2UF" in f["value"].upper() for f in fps)
        h7_pwr_ok = (
            h7_pins.get("6") == "3V3_DIG"
            and h7_pins.get("10") == "GND"
            and h7_pins.get("11") == "3V3_DIG"
            and h7_pins.get("19") == "GND"
            and h7_pins.get("20") == "VDDA"
            and h7_pins.get("21") == "VDDA"
            and h7_pins.get("48") == "VCAP1"
            and h7_pins.get("73") == "VCAP2"
        )
        checks["stm32h7_vcap_vref_vbat_and_lan9252_rbias_12k1"] = rbias_ok and vcap1_ok and vcap2_ok and h7_pwr_ok
        ec_pins = pin_nets_map.get("U_ECAT", {})
        checks["h7_hse_lse_and_lan9252_official_clock_pins"] = (
            h7_pins.get("8") == "OSC32_IN"
            and h7_pins.get("9") == "OSC32_OUT"
            and h7_pins.get("12") == "OSC_IN"
            and h7_pins.get("13", "").startswith("OSC_OUT")
            and _has_ref(ref_set, "Y_LSE")
            and _has_ref(ref_set, "C_LSE1")
            and _has_ref(ref_set, "C_LSE2")
            and _has_ref(ref_set, "R_OSC_EXT")
            and ec_pins.get("1") == "EXI"
            and ec_pins.get("2", "").startswith("EXO")
            and _has_ref(ref_set, "R_EX_EXT")
        )
        # Microchip DS00001909 TQFP-64 official PHY & RBIAS pins
        checks["lan9252_official_phy_and_rbias_pins"] = (
            ec_pins.get("1") == "EXI"
            and ec_pins.get("2", "").startswith("EXO")
            and "RST" in ec_pins.get("11", "").upper()
            and "TXN" in ec_pins.get("52", "").upper()
            and "TXP" in ec_pins.get("53", "").upper()
            and "RXN" in ec_pins.get("54", "").upper()
            and "RXP" in ec_pins.get("55", "").upper()
            and "BIAS" in ec_pins.get("57", "").upper()
        )
        checks["onboard_hmi_sw_and_leds"] = _has_ref(ref_set, "SW_PWR") and _has_ref(ref_set, "SW_MODE") and _has_ref(ref_set, "SW_ARM") and n_led >= 3
        checks["has_external_hmi_panel_breakout"] = (
            _has_ref(ref_set, "J_HMI_PANEL")
            and _has_ref(ref_set, "D_HMI_ESD")
            and _count_refs(refs, r"^R_HPU\d+$") >= 4
            and _count_refs(refs, r"^R_HSR\d+$") >= 4
            and _count_refs(refs, r"^C_HDB\d+$") >= 4
        )
        checks["dual_canfd_and_rs485_phys"] = (
            _has_ref(ref_set, "U_CAN_L") and _has_ref(ref_set, "U_CAN_R")
            and _has_ref(ref_set, "R_CANL_STB") and _has_ref(ref_set, "R_CANR_STB")
            and _has_ref(ref_set, "U_RS485") and _has_ref(ref_set, "R_485_T")
            and _has_ref(ref_set, "R_485_PU") and _has_ref(ref_set, "R_485_PD")
            and _has_ref(ref_set, "R_485_DE")
        )
        checks["active_regen_chopper_and_5v_pi_filter"] = (
            _has_ref(ref_set, "Q_BRK") and _has_ref(ref_set, "J_BRK_DUMP") and _has_ref(ref_set, "D_BRK_FW")
            and _has_ref(ref_set, "U_BRK_CMP") and _has_ref(ref_set, "U_BRK_REF") and _has_ref(ref_set, "FB_5V_PI")
        )
        ph_chop = _chopper_thresholds_v(fps)
        if ph_chop is not None:
            v_on_ph, v_off_ph = ph_chop
            checks["pelvic_chopper_voff_above_vbat_max"] = (v_off_ph > 54.75) and (v_on_ph < 58.0)

    elif profile == "joint_ring_6l":
        checks["has_fuse_48v_and_tvs"] = _has_ref(ref_set, "F_48V") and _has_ref(ref_set, "D_TVS48")
        checks["has_48v_power_input_connector"] = any(
            f["ref"] == "J_PWR_48V" and "V48_RAW" in f["nets"] and "GND" in f["nets"] for f in fps
        )
        checks["has_3phase_motor_output_port"] = any(
            f["ref"] == "J_PHASE_UVW" and {"PH_A", "PH_B", "PH_C"}.issubset(set(f["nets"])) for f in fps
        )
        checks["has_failsafe_brake_driver_and_port"] = (
            any(f["ref"] == "J_BRAKE" and {"V48_BUS", "BRK_SW"}.issubset(set(f["nets"])) for f in fps)
            and _has_ref(ref_set, "Q_BRK")
            and _has_ref(ref_set, "D_BRK_FW")
        )
        checks["has_external_output_encoder_port"] = any(
            f["ref"] == "J_ENC_EXT" and {"ENC_CLK", "ENC_MISO", "ENC_MOSI", "ENC_EXT_CS"}.issubset(set(f["nets"])) for f in fps
        )
        checks["six_mosfets_3phase"] = n_q >= 6
        checks["six_gate_resistors"] = _count_refs(refs, r"^R_G[HL][ABC]$") >= 6
        checks["six_gs_pulldowns"] = _count_refs(refs, r"^R_GS[HL][ABC]$") >= 6
        checks["three_shunts_and_kelvin"] = _count_refs(refs, r"^R_SH_[ABC]$") >= 3 and _count_refs(refs, r"^R_CS_") >= 6
        checks["drv8353_has_phase_feedback_vref_and_3ch_csa"] = (
            any(
                f["ref"] == "U_DRV"
                and {"PH_A", "PH_B", "PH_C", "SP_A", "SN_A", "SP_B", "SN_B", "SP_C", "SN_C", "SOA_R", "SOB_R", "SOC_R"}.issubset(set(f["nets"]))
                for f in fps
            )
            and _count_refs(refs, r"^R_SO_[ABC]$") >= 3
            and _count_refs(refs, r"^C_SO_[ABC]$") >= 3
            and _has_ref(ref_set, "C_DRV_VREF")
        )
        # TI SLVSES1 RGZ-48 official pinout & mandatory open-drain SDO pull-up
        drv_pins = _parse_fp_pin_nets(pcb_path).get("U_DRV", {})
        drv_miso_net = drv_pins.get("29", "").upper()
        has_sdo_pullup = any(
            f["ref"].upper().startswith("R")
            and any("MISO" in n.upper() or "SDO" in n.upper() for n in f["nets"])
            and any("3V3" in n.upper() for n in f["nets"])
            for f in fps
        )
        checks["drv8353_official_rgz48_pins_and_sdo_pullup"] = (
            drv_pins.get("2") == "VGLS"
            and drv_pins.get("3") == "CPL"
            and drv_pins.get("4") == "CPH"
            and drv_pins.get("5") in ("V48_BUS", "V48", "VM")
            and drv_pins.get("7") == "VCP"
            and "GHA" in drv_pins.get("8", "").upper()
            and "GHB" in drv_pins.get("17", "").upper()
            and "GHC" in drv_pins.get("18", "").upper()
            and "SOA" in drv_pins.get("25", "").upper()
            and "3V3" in drv_pins.get("26", "").upper()
            and "NFLT" in drv_pins.get("28", "").upper()
            and ("MISO" in drv_miso_net or "SDO" in drv_miso_net)
            and ("MOSI" in drv_pins.get("30", "").upper() or "SDI" in drv_pins.get("30", "").upper())
            and "SCK" in drv_pins.get("31", "").upper()
            and "CS" in drv_pins.get("32", "").upper()
            and "EN" in drv_pins.get("33", "").upper()
            and drv_pins.get("40") == "DVDD"
            and has_sdo_pullup
        )
        checks["drv_cp_vcp_vgls_caps"] = _has_ref(ref_set, "C_CP") and _has_ref(ref_set, "C_VCP") and _has_ref(ref_set, "C_VGLS") and _has_ref(ref_set, "C_VM_DRV")
        checks["hv_buck_5v_and_enc_3v3"] = _has_ref(ref_set, "U_5V") and _has_ref(ref_set, "L_5V") and _has_ref(ref_set, "C_ENC_3V3")
        checks["resistor_count_ge_18"] = n_r >= 18
        checks["bulk_bus_caps_ge_4"] = _count_refs(refs, r"^C_48") >= 4
        checks["bulk_caps_ge_2"] = _count_refs(refs, r"^C_48_BULK") >= 2
        jr_pin_nets = _parse_fp_pin_nets(pcb_path)
        hs_expected = {"R_GSHA": "PH_A", "R_GSHB": "PH_B", "R_GSHC": "PH_C"}
        if any(k in jr_pin_nets for k in hs_expected):
            checks["highside_rgs_tied_to_phase_not_gnd"] = all(
                jr_pin_nets.get(k, {}).get("2") == ph and "GND" not in set(jr_pin_nets.get(k, {}).values())
                for k, ph in hs_expected.items()
            )
        checks["diff_canfd_phy_daisy_chain"] = (
            _has_ref(ref_set, "U_CAN") and _has_ref(ref_set, "L_CAN_CMC")
            and _has_ref(ref_set, "C_CAN_VIO") and _has_ref(ref_set, "R_CAN_STB")
            and _has_ref(ref_set, "J_BUS_IN") and _has_ref(ref_set, "J_BUS_OUT")
        )
        checks["phase_rc_snubbers_and_5v_pi_filter"] = (
            _count_refs(refs, r"^R_SNUB_[ABC]$") >= 3
            and _count_refs(refs, r"^C_SNUB_[ABC]$") >= 3
            and _has_ref(ref_set, "FB_5V_PI")
        )

    elif profile == "foot_grf_4l":
        checks["has_vref_ref5025"] = _has_ref(ref_set, "U_VREF") and _has_ref(ref_set, "C_VREF_NR") and _has_ref(ref_set, "R_VREF_ESR")
        checks["has_5va_analog_ldo"] = _has_ref(ref_set, "U_5VA") and _has_ref(ref_set, "R_DRDY")
        checks["has_local_48v_to_5v5_buck_and_3v3_ldo"] = (
            any(f["ref"] == "J_PWR_48V" and "V48_RAW" in f["nets"] and "GND" in f["nets"] for f in fps)
            and _has_ref(ref_set, "F_48V")
            and _has_ref(ref_set, "U_5V5")
            and _has_ref(ref_set, "L_5V5")
            and _has_ref(ref_set, "U_3V3")
        )
        checks["has_adc_crystal_and_load"] = (
            _has_ref(ref_set, "Y_ADC")
            and _has_ref(ref_set, "C_AX1")
            and _has_ref(ref_set, "C_AX2")
            and _has_ref(ref_set, "R_AX_EXT")
            and _has_ref(ref_set, "R_MX_EXT")
        )
        # TI SBAS288 SSOP-28 official pins: XTAL2=18, XTAL1/CLKIN=19, CS=20, DRDY=21, DOUT=22, DIN=23, SCLK=24
        adc_pins = _parse_fp_pin_nets(pcb_path).get("U_ADC", {})
        checks["ads1256_xtal_official_pins_18_19"] = (
            adc_pins.get("18", "").startswith("ADC_XOUT")
            and adc_pins.get("19") == "ADC_XIN"
            and "CS" in adc_pins.get("20", "").upper()
            and "DRDY" in adc_pins.get("21", "").upper()
            and "MISO" in adc_pins.get("22", "").upper()
            and "MOSI" in adc_pins.get("23", "").upper()
            and "SCK" in adc_pins.get("24", "").upper()
        )
        checks["load_cell_rc_filters"] = _count_refs(refs, r"^R_LC") >= 8 and _count_refs(refs, r"^C_LC") >= 4
        checks["has_esd_diodes_ge_4"] = n_d_tvs >= 4
        checks["resistor_count_ge_12"] = n_r >= 12
        checks["capacitor_count_ge_14"] = n_c >= 14
        checks["local_mcu_and_canfd_phy"] = (
            _has_ref(ref_set, "U_MCU") and _has_ref(ref_set, "U_CAN") and _has_ref(ref_set, "L_CAN_CMC")
            and _has_ref(ref_set, "R_CT1") and _has_ref(ref_set, "C_CT")
            and _has_ref(ref_set, "C_CAN_VIO") and _has_ref(ref_set, "R_CAN_STB")
        )

    elif profile == "crutch_ui_2l":
        checks["switches_ge_4"] = n_sw >= 4
        checks["debounce_caps_ge_4"] = _count_refs(refs, r"^C_DB") >= 4 or n_c >= 6
        checks["resistors_ge_8"] = n_r >= 8
        checks["leds_ge_3"] = n_led >= 3
        checks["esd_tvs_ge_4"] = n_d_tvs >= 4
        checks["local_3v3_ldo_and_tvs"] = _has_ref(ref_set, "U_3V3") and _has_ref(ref_set, "D_PWR_TVS")
        checks["local_mcu_and_rs485_phy"] = (
            _has_ref(ref_set, "U_MCU") and _has_ref(ref_set, "U_RS485")
            and _has_ref(ref_set, "R_485_T") and _has_ref(ref_set, "R_485_PU") and _has_ref(ref_set, "R_485_PD")
            and _has_ref(ref_set, "R_485_DE")
        )

    elif profile == "gaitlite_bms_6s":
        checks["bq76942_and_cell_filters"] = (
            any(f["ref"] == "U_BMS" and "BQ76942" in f["value"].upper() for f in fps)
            and _count_refs(refs, r"^R_VC\d+$") >= 7
            and _count_refs(refs, r"^C_VC\d+$") >= 7
            and _has_ref(ref_set, "C_CP1") and _has_ref(ref_set, "Q_REG0")
            and _has_ref(ref_set, "C_REG18") and _has_ref(ref_set, "C_REG1")
        )
        checks["bq76942_6s_top_cell_on_vc10"] = (
            "VC6_TOP" in net_counts
            and any(f["ref"] == "U_BMS" and "VC6_TOP" in f["nets"] and "VC5" in f["nets"] for f in fps)
        )
        checks["back_to_back_nfets_and_fuse"] = (
            _has_ref(ref_set, "F_BMS") and _has_ref(ref_set, "Q_CHG") and _has_ref(ref_set, "Q_DSG")
            and _has_ref(ref_set, "R_G_CHG") and _has_ref(ref_set, "R_G_DSG")
            and _has_ref(ref_set, "D_Z_CHG") and _has_ref(ref_set, "D_Z_DSG")
            and _has_ref(ref_set, "D_TVS_BMS") and _has_ref(ref_set, "R_SHUNT")
        )
        # TI SLUSBZ1 BQ76942PFB 48-TQFP official pinout (VC0=16, VSS=17, SRP=18, SRN=20, REG18=24, SCL=26, SDA=27, REG1=35, REGIN=36, BREG=37, DSG=43, CHG=45, CP1=46, BAT=47, VC10=48)
        bms6_pins = _parse_fp_pin_nets(pcb_path).get("U_BMS", {})
        if len(bms6_pins) >= 20:
            checks["bq76942_official_tqfp48_pins"] = (
                bms6_pins.get("16") == "VC0"
                and bms6_pins.get("17") == "GND"
                and "SRP" in bms6_pins.get("18", "").upper()
                and "SRN" in bms6_pins.get("20", "").upper()
                and bms6_pins.get("24") == "REG18"
                and "SCL" in bms6_pins.get("26", "").upper()
                and "SDA" in bms6_pins.get("27", "").upper()
                and ("3V3" in bms6_pins.get("35", "").upper() or "REG1" in bms6_pins.get("35", "").upper())
                and bms6_pins.get("36") == "REGIN"
                and bms6_pins.get("37") == "BREG"
                and "DSG" in bms6_pins.get("43", "").upper()
                and "CHG" in bms6_pins.get("45", "").upper()
                and "CP1" in bms6_pins.get("46", "").upper()
                and bms6_pins.get("48") == "VC6_TOP"
            )
        gauge_pins = _parse_fp_pin_nets(pcb_path).get("U_GAUGE", {})
        if len(gauge_pins) >= 10:
            checks["bq34z100_official_tssop14_pins"] = (
                gauge_pins.get("8") == "GND"
                and "SRP" in gauge_pins.get("9", "").upper()
                and "SRN" in gauge_pins.get("10", "").upper()
                and "SCL" in gauge_pins.get("13", "").upper()
                and "SDA" in gauge_pins.get("14", "").upper()
            )
        checks["bq34z100_fuel_gauge_and_divider"] = (
            any(f["ref"] == "U_GAUGE" and "BQ34Z100" in f["value"].upper() for f in fps)
            and _has_ref(ref_set, "R_VDIV_TOP") and _has_ref(ref_set, "R_VDIV_BOT")
            and _has_ref(ref_set, "Q_VEN") and _has_ref(ref_set, "C_REG25")
            and _has_ref(ref_set, "D_I2C_ESD") and _has_ref(ref_set, "J_BMS_HOST")
        )

    elif profile == "exo_bms_charger_4l":
        checks["bq25756_15s_charger_stage"] = (
            any(f["ref"] == "U_CHG" and "BQ25756" in f["value"].upper() for f in fps)
            and _has_ref(ref_set, "F_CHG_IN") and _has_ref(ref_set, "D_TVS_IN")
            and _count_refs(refs, r"^Q_CHG_") >= 4
            and any(f["ref"] == "D_BTST1" and "BAT46W" in f["value"].upper() for f in fps)
            and any(f["ref"] == "R_CHGFB2" and "7.32" in f["value"] for f in fps)
            and any(f["ref"] == "R_TS1" and "5.23" in f["value"] for f in fps)
            and any(f["ref"] == "R_TS2" and "30.1" in f["value"] for f in fps)
            and _has_ref(ref_set, "R_AC_SHUNT") and _has_ref(ref_set, "R_BAT_SHUNT")
        )
        checks["bq76952_15s_bms_and_precharge"] = (
            any(f["ref"] == "U_BMS" and "BQ76952" in f["value"].upper() for f in fps)
            and _count_refs(refs, r"^R_VC\d+$") >= 15
            and _count_refs(refs, r"^C_VC\d+$") >= 15
            and _count_refs(refs, r"^Q_CHG\d+$") >= 2
            and _count_refs(refs, r"^Q_DSG\d+$") >= 2
            and _has_ref(ref_set, "Q_PCHG") and _has_ref(ref_set, "R_PCHG")
            and _has_ref(ref_set, "F_PACK") and _has_ref(ref_set, "D_TVS_48V")
        )
        # TI SLUSDU1 / KiCad 10 official BQ76952PFB 48-TQFP pinout (19 & 44 are NC)
        bms_pins = _parse_fp_pin_nets(pcb_path).get("U_BMS", {})
        checks["bq76952_official_tqfp48_pins"] = (
            "SRP" in bms_pins.get("18", "").upper()
            and "19" not in bms_pins
            and "SRN" in bms_pins.get("20", "").upper()
            and bms_pins.get("24") == "REG18"
            and "SCL" in bms_pins.get("26", "").upper()
            and "SDA" in bms_pins.get("27", "").upper()
            and ("3V3" in bms_pins.get("35", "").upper() or "REG1" in bms_pins.get("35", "").upper())
            and bms_pins.get("36") == "REGIN"
            and bms_pins.get("37") == "BREG"
            and "PCHG" in bms_pins.get("40", "").upper()
            and "DSG" in bms_pins.get("43", "").upper()
            and "44" not in bms_pins
            and "CHG" in bms_pins.get("45", "").upper()
            and "CP1" in bms_pins.get("46", "").upper()
            and ("PACK" in bms_pins.get("47", "").upper() or "BAT" in bms_pins.get("47", "").upper())
        )
        chg_pins = _parse_fp_pin_nets(pcb_path).get("U_CHG", {})
        if len(chg_pins) >= 20:
            checks["bq25756_official_qfn36_pins"] = (
                "SCL" in chg_pins.get("1", "").upper()
                and "SDA" in chg_pins.get("2", "").upper()
                and "STAT1" in chg_pins.get("4", "").upper()
                and "STAT2" in chg_pins.get("5", "").upper()
                and "TS" in chg_pins.get("8", "").upper()
                and "SW2" in chg_pins.get("18", "").upper()
                and "REGN" in chg_pins.get("24", "").upper()
                and "SW1" in chg_pins.get("28", "").upper()
            )
        gauge_exo_pins = _parse_fp_pin_nets(pcb_path).get("U_GAUGE", {})
        if len(gauge_exo_pins) >= 10:
            checks["bq34z100_official_tssop14_pins"] = (
                gauge_exo_pins.get("8") == "GND"
                and "SRP" in gauge_exo_pins.get("9", "").upper()
                and "SRN" in gauge_exo_pins.get("10", "").upper()
                and "SCL" in gauge_exo_pins.get("13", "").upper()
                and "SDA" in gauge_exo_pins.get("14", "").upper()
            )
        checks["fuel_gauge_mcu_can_and_hv_buck"] = (
            any(f["ref"] == "U_GAUGE" and "BQ34Z100" in f["value"].upper() for f in fps)
            and _has_ref(ref_set, "R_VDIV_TOP") and _has_ref(ref_set, "R_VDIV_BOT")
            and _has_ref(ref_set, "U_MCU") and _has_ref(ref_set, "J_SWD_BMS")
            and _has_ref(ref_set, "U_CAN") and _has_ref(ref_set, "R_CAN_STB")
            and _has_ref(ref_set, "U_5V") and _has_ref(ref_set, "U_3V3")
        )

    else:
        raise ValueError(f"Unknown audit profile: {profile}")

    # Informational per-board temperature sensor coverage (non-breaking; docs/23)
    recommended_thermal_map = {
        "joint_ring_6l": ["RT_FET", "RT_STATOR", "U_TEMP_BRD (TMP1075)"],
        "pelvic_hub_8l": ["U_TEMP_HUB (TMP1075)", "U_TEMP_SKIN_L (TMP117)", "U_TEMP_SKIN_R (TMP117)"],
        "exo_bms_charger_4l": ["RT_CELL_1..4", "RT_REGEN", "U_TEMP_BMS (TMP1075)"],
        "foot_grf_4l": ["RT_BRD"],
        "crutch_ui_2l": ["RT_BRD (<=41C hand contact)"],
        "gaitlite_4l": ["RT_FET_L", "RT_FET_R", "RT_STATOR_L", "RT_STATOR_R", "RT_BRD", "U_TEMP_SKIN (TMP117)"],
        "gaitlite_bms_6s": ["RT_CELL_1", "RT_CELL_2", "U_TEMP_CHG (TMP1075)"],
    }
    present_thermal_refs = sorted(
        f["ref"]
        for f in fps
        if any(tok in f["ref"].upper() for tok in ("RT_FET", "RT_STATOR", "RT_BRD", "RT_CELL", "RT_REGEN", "U_TEMP"))
        or any(tok in f["value"].upper() for tok in ("TMP117", "TMP1075"))
    )
    thermal_sensor_coverage = {
        "present_refs": present_thermal_refs,
        "recommended_sensors": recommended_thermal_map.get(profile, []),
        "has_any_thermal_sensor": len(present_thermal_refs) > 0,
        "has_digital_alert_sensor": any(
            "U_TEMP" in f["ref"].upper() or "TMP117" in f["value"].upper() or "TMP1075" in f["value"].upper()
            for f in fps
        ),
    }

    all_ok = all(checks.values())
    return {
        "board": str(pcb_path),
        "profile": profile,
        "all_checks_ok": all_ok,
        "counts": {
            "total_footprints": parsed["footprint_count"],
            "resistors": n_r,
            "capacitors": n_c,
            "mosfets": n_q,
            "fuses": n_f,
            "ferrites": n_fb,
            "tvs_esd": n_d_tvs,
            "bulk_caps": n_bulk,
            "switches": n_sw,
            "leds": n_led,
        },
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "thermal_sensor_coverage": thermal_sensor_coverage,
        "connector_orientation_audit": conn_audit,
        "details": details,
    }


def _extract_child_sexprs(body: str, prefix: str) -> List[str]:
    """Extract balanced-paren S-expressions starting with prefix inside body."""
    items: List[str] = []
    n = len(body)
    in_str = False
    i = 0
    while i < n:
        ch = body[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(" and body.startswith(prefix, i):
                start = i
                depth = 1
                j = i + 1
                in_s2 = False
                while j < n and depth > 0:
                    c2 = body[j]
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
                            depth += 1
                        elif c2 == ")":
                            depth -= 1
                    j += 1
                items.append(body[start:j])
                i = j
                continue
        i += 1
    return items


def _parse_fp_pin_nets(pcb_path: Path) -> Dict[str, Dict[str, str]]:
    """Return {ref: {pad_number: net_name}} for all footprints in a .kicad_pcb."""
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    out: Dict[str, Dict[str, str]] = {}
    pnum_re = re.compile(r'^\(pad\s+"([^"]*)"')
    pnet_re = re.compile(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)')
    for fp_body in _extract_top_level_footprints(text):
        rm = _REF_RE.search(fp_body)
        if not rm:
            continue
        ref = rm.group(1).strip()
        pmap: Dict[str, str] = {}
        for pad_blk in _extract_child_sexprs(fp_body, "(pad "):
            pm_num = pnum_re.match(pad_blk)
            if not pm_num:
                continue
            pm_net = pnet_re.search(pad_blk)
            if not pm_net:
                continue
            nname = pm_net.group(1).strip()
            if nname:
                pmap[pm_num.group(1)] = nname
        out[ref] = pmap
    return out


def audit_rev67_back_emf_power_safety(pcb_path: Path, profile: str) -> Dict[str, Any]:
    """Rev 6.7 datasheet-level Back-EMF, HV DC fuse, 100V bulk cap, P-Ch precharge & PTC checks."""
    parsed = parse_kicad_pcb(pcb_path)
    fps = parsed["footprints"]
    by_ref = {f["ref"]: f for f in fps}
    pin_nets = _parse_fp_pin_nets(pcb_path)
    checks: Dict[str, bool] = {}

    is_48v = profile in ("pelvic_hub_8l", "joint_ring_6l", "exo_bms_charger_4l", "foot_grf_4l")
    # 1. No 24-32V Fuse_2512 on >=48V rails
    if is_48v:
        bad_fuses = [
            f["ref"] for f in fps
            if f["ref"].startswith("F_")
            and "PTC" not in f["ref"].upper()
            and "FUSE_2512" in f["footprint"].upper()
        ]
        checks["hv48_no_32v_fuse_2512"] = len(bad_fuses) == 0

    # 2. All 48V/58.4V bulk electrolytics rated 100V (coordinated w/ SMDJ58CA/64CA)
    if profile in ("pelvic_hub_8l", "joint_ring_6l", "exo_bms_charger_4l"):
        bulk_caps = [
            f for f in fps
            if f["ref"].startswith("C_")
            and ("BULK" in f["ref"].upper() or f["ref"].upper() == "C_IN_BLK")
            and "CP_ELEC" in f["footprint"].upper()
        ]
        checks["hv48_bulk_caps_100v_rated"] = bool(bulk_caps) and all("100V" in f["value"].upper() for f in bulk_caps)

    # 3. BQ76952 P-Ch -100V precharge FET + pull-up + Zener + >=50R pulse resistor
    if profile == "exo_bms_charger_4l":
        qp = by_ref.get("Q_PCHG", {})
        rp = by_ref.get("R_PCHG", {})
        r_val_m = re.search(r"(\d+(?:\.\d+)?)R", rp.get("value", "").upper())
        r_ohm = float(r_val_m.group(1)) if r_val_m else 0.0
        checks["bq76952_pch_precharge_safe"] = (
            "DMP10H400" in qp.get("value", "").upper()
            and "BSS123" not in qp.get("value", "").upper()
            and "SOT-223" in qp.get("footprint", "").upper()
            and "R_PCHG_PU" in by_ref
            and "R_G_PCHG" in by_ref
            and "D_Z_PCHG" in by_ref
            and r_ohm >= 50.0
        )

    # 4. PelvicHub regen freewheel diode >= 5A / 100V (D_SMB SS510) + external PTCs
    if profile == "pelvic_hub_8l":
        dfw = by_ref.get("D_BRK_FW", {})
        checks["pelvic_regen_diode_ss510"] = "SS510" in dfw.get("value", "").upper() and "D_SMB" in dfw.get("footprint", "").upper()
        checks["external_port_ptc_polyfuses"] = all(r in by_ref for r in ("F_PTC_CRUTCH", "F_PTC_HMI", "F_PTC_CUFF", "F_PTC_TSKIN"))

    # 5. JointRing 5V level-shifter for DMN10H220L holding brake + encoder PTC
    if profile == "joint_ring_6l":
        rg_nets = pin_nets.get("R_BRK_G", {})
        checks["joint_brake_5v_level_shift"] = (
            "U_BRK_DRV" in by_ref
            and "AHCT1G125" in by_ref["U_BRK_DRV"]["value"].upper()
            and "5V" in rg_nets.get("1", "").upper()
        )
        checks["external_port_ptc_polyfuses"] = "F_PTC_ENC" in by_ref

    # 6. FootGRF reverse-polarity Schottky + 100V input cap + heel-cup PTC
    if profile == "foot_grf_4l":
        checks["foot_rev_polarity_and_ptc"] = (
            "D_REV48" in by_ref
            and "SS210" in by_ref["D_REV48"]["value"].upper()
            and "C_5V5_BLK" in by_ref
            and "100V" in by_ref["C_5V5_BLK"]["value"].upper()
            and "F_PTC_HEEL" in by_ref
        )

    # 7. CrutchUI reverse-polarity Schottky on 5V cable input
    if profile == "crutch_ui_2l":
        checks["crutch_rev_polarity_5v"] = "D_REV5V" in by_ref and "SS34" in by_ref["D_REV5V"]["value"].upper()

    # 8. GaitLite-4L logic-level 60V Q_BRK + >=5R dump + D_SMB SS56 + external PTCs
    if profile == "gaitlite_4l":
        qb = by_ref.get("Q_BRK", {})
        rb = by_ref.get("R_BRK_DUMP", {})
        dfw = by_ref.get("D_BRK_FW", {})
        rm = re.search(r"(\d+(?:\.\d+)?)R", rb.get("value", "").upper())
        r_ohm = float(rm.group(1)) if rm else 0.0
        checks["gaitlite_regen_logic_level_and_soa"] = (
            "LS" in qb.get("value", "").upper()
            and "BSC016N06NS" not in qb.get("value", "").upper()
            and r_ohm >= 5.0
            and "SS56" in dfw.get("value", "").upper()
            and "D_SMB" in dfw.get("footprint", "").upper()
        )
        checks["external_port_ptc_polyfuses"] = all(r in by_ref for r in ("F_PTC_ENCL", "F_PTC_ENCR", "F_PTC_HMI"))

    # 9. GaitLite BMS 6S fuse rating explicitly labeled >=25.2V (32VDC)
    if profile == "gaitlite_bms_6s":
        fb = by_ref.get("F_BMS", {})
        checks["bms_6s_fuse_voltage_labeled"] = "32VDC" in fb.get("value", "").upper()

    return {
        "board": str(pcb_path),
        "profile": profile,
        "all_rev67_ok": all(checks.values()),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
    }


def _parse_edge_cuts_geometry(pcb_path: Path) -> Dict[str, Any]:
    """Return rectangular width/height or circular outer diameter from Edge.Cuts."""
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    edge_blocks = _extract_top_level_gr_edge_cuts(text)
    circles: List[float] = []
    xs: List[float] = []
    ys: List[float] = []
    for blk in edge_blocks:
        if _matches_sexpr_head(blk, 0, "gr_circle"):
            pts = [(float(m.group(1)), float(m.group(2))) for m in _XY_TAG_RE.finditer(blk)]
            if len(pts) >= 2:
                circles.append(math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) * 2.0)
        else:
            for m in _XY_TAG_RE.finditer(blk):
                xs.append(float(m.group(1)))
                ys.append(float(m.group(2)))
    if circles:
        od = max(circles)
        return {"shape": "annular", "outer_diam_mm": round(od, 2), "width_mm": round(od, 2), "height_mm": round(od, 2)}
    if xs and ys:
        return {
            "shape": "rect",
            "outer_diam_mm": 0.0,
            "width_mm": round(max(xs) - min(xs), 2),
            "height_mm": round(max(ys) - min(ys), 2),
        }
    return {"shape": "unknown", "outer_diam_mm": 0.0, "width_mm": 0.0, "height_mm": 0.0}


def _has_3oz_outer_copper(pcb_path: Path) -> bool:
    """Verify F.Cu & B.Cu stackup thickness is >= 0.105 mm (3 oz copper)."""
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    m_f = re.search(r'\(layer\s+"F\.Cu"[\s\S]{0,180}?\(thickness\s+([0-9.]+)\)', text)
    m_b = re.search(r'\(layer\s+"B\.Cu"[\s\S]{0,180}?\(thickness\s+([0-9.]+)\)', text)
    return bool(m_f and float(m_f.group(1)) >= 0.100 and m_b and float(m_b.group(1)) >= 0.100)


def _parse_via_and_zone_counts(pcb_path: Path) -> Dict[str, Any]:
    """Pure-stdlib parser supporting both KiCad 10 string nets and legacy numeric net IDs."""
    text = pcb_path.read_text(encoding="utf-8", errors="ignore")
    net_map: Dict[str, str] = {}
    for m in re.finditer(r'\(net\s+(\d+)\s+"([^"]*)"\)', text):
        if m.group(2):
            net_map[m.group(1)] = m.group(2)

    via_counts: Dict[str, int] = {}
    for m in re.finditer(r'\(via\b[\s\S]{0,420}?\(net\s+(?:"([^"]+)"|(\d+))\)', text):
        nname = m.group(1) if m.group(1) else net_map.get(m.group(2), "")
        if nname:
            via_counts[nname] = via_counts.get(nname, 0) + 1

    fcu_zones: set = set()
    for m in re.finditer(r'\n\t\(zone\b[\s\S]{0,520}?\(fill\b', text):
        blk = m.group(0)
        if "(keepout" in blk:
            continue
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if not ml or ml.group(1) != "F.Cu":
            continue
        mn = re.search(r'\(net_name\s+"([^"]+)"\)', blk)
        if not mn:
            mn = re.search(r'\(net\s+"([^"]+)"\)', blk)
        if mn and mn.group(1):
            fcu_zones.add(mn.group(1))
    return {"via_counts": via_counts, "fcu_zone_nets": sorted(fcu_zones)}


def audit_heavy_48v_class_scaling(pcb_path: Path, role: str) -> Dict[str, Any]:
    """Enforce real Heavy-Class 48 V (>=60A peak / >=250Nm) PCB size, 3 oz Cu, parallel FETs, lugs & IPC-2152 vias.

    Blocks cloning smaller 2 oz EXO-12DOF boards or under-via'd autorouter links into Heavy-Class robots.
    """
    parsed = parse_kicad_pcb(pcb_path)
    fps = parsed["footprints"]
    by_ref = {f["ref"]: f for f in fps}
    refs = list(by_ref.keys())
    geom = _parse_edge_cuts_geometry(pcb_path)
    cu_3oz = _has_3oz_outer_copper(pcb_path)
    vz = _parse_via_and_zone_counts(pcb_path)
    vc = vz["via_counts"]
    fcu_nets = set(vz["fcu_zone_nets"])
    checks: Dict[str, bool] = {"outer_copper_3oz": cu_3oz}

    hc_via_req: Dict[str, int] = {}
    if role == "heavy_hub":
        checks["envelope_ge_155x105mm"] = (
            max(geom["width_mm"], geom["height_mm"]) >= 155.0
            and min(geom["width_mm"], geom["height_mm"]) >= 105.0
        )
        checks["xt90_or_m6_bus_input"] = (
            any("XT90" in f["footprint"].upper() or "XT90" in f["value"].upper() for f in fps)
            and any("M6" in f["footprint"].upper() for f in fps if f["ref"].startswith("J_"))
        )
        checks["dual_parallel_regen_chopper"] = (
            "Q_BRK" in by_ref and "Q_BRK2" in by_ref and "D_BRK_FW" in by_ref and "D_BRK_FW2" in by_ref
        )
        checks["bulk_100v_ge_4"] = len([
            f for f in fps if f["ref"].startswith("C_48_BULK") and "100V" in f["value"].upper()
        ]) >= 4
        checks["regen_dump_200w_port"] = "200W" in by_ref.get("J_BRK_DUMP", {}).get("value", "").upper()
        hc_via_req = {"V48_RAW": 16, "V48_BUS": 28, "BRK_SW": 16, "V58_CHG_DOCK": 10, "V58_CHG_FUSED": 10, "GND": 60}
        hc_fcu_min = 4

    elif role == "heavy_joint":
        checks["outer_diam_ge_110mm"] = geom["outer_diam_mm"] >= 110.0
        n_q_inv = len([r for r in refs if re.match(r"^Q_[HL][ABC]2?$", r)])
        n_rg = len([r for r in refs if re.match(r"^R_G[HL][ABC]2?$", r)])
        checks["parallel_12x_inverter_fets_and_gates"] = n_q_inv >= 12 and n_rg >= 12
        n_bulk_100v_big = len([
            f for f in fps
            if f["ref"].startswith("C_48_BULK")
            and "100V" in f["value"].upper()
            and ("CP_ELEC_10" in f["footprint"].upper() or "CP_ELEC_12" in f["footprint"].upper())
        ])
        n_mlcc_1210_100v = len([
            f for f in fps
            if f["ref"].startswith("C_48_MLCC")
            and "100V" in f["value"].upper()
            and "1210" in f["footprint"].upper()
        ])
        checks["bulk_100v_ge_6_and_1210_mlcc"] = n_bulk_100v_big >= 6 and n_mlcc_1210_100v >= 3
        tvs48_val = by_ref.get("D_TVS48", {}).get("value", "").upper()
        checks["reverse_polarity_unidir_tvs_ok"] = (
            ("SMDJ58A" in tvs48_val and "CA" not in tvs48_val)
            or any("LM74700" in f["value"].upper() for f in fps)
        )
        checks["m5_bolt_down_power_and_phase_lugs"] = all(
            r in by_ref for r in ("J_LUG_48V_P", "J_LUG_48V_N", "J_LUG_PH_A", "J_LUG_PH_B", "J_LUG_PH_C")
        )
        checks["hv_fuse_ge_80a"] = (
            ("F_48V" in by_ref and "F_48V_2" in by_ref)
            or ("80A" in by_ref.get("F_48V", {}).get("value", "").upper())
        )
        hc_via_req = {"V48_RAW": 20, "V48_BUS": 30, "PH_A": 20, "PH_B": 20, "PH_C": 20, "GND": 40}
        hc_fcu_min = 4

    elif role == "heavy_bms":
        checks["envelope_ge_155x95mm"] = (
            max(geom["width_mm"], geom["height_mm"]) >= 155.0
            and min(geom["width_mm"], geom["height_mm"]) >= 95.0
        )
        n_chg = len([r for r in refs if re.match(r"^Q_CHG\d+$", r)])
        n_dsg = len([r for r in refs if re.match(r"^Q_DSG\d+$", r)])
        checks["parallel_4p_chg_4p_dsg_fets"] = n_chg >= 4 and n_dsg >= 4
        checks["parallel_dual_shunts"] = len([r for r in refs if re.match(r"^R_(?:BMS_)?SHUNT\d*$", r)]) >= 2
        fpk_val = by_ref.get("F_PACK", {}).get("value", "").upper()
        checks["pack_fuse_80a_midi"] = "80A" in fpk_val and "MIDI" in fpk_val
        checks["xt90_and_m6_pack_lugs"] = (
            any("XT90" in f["footprint"].upper() or "XT90" in f["value"].upper() for f in fps)
            and any("M6" in f["footprint"].upper() for f in fps if f["ref"].startswith("J_"))
        )
        checks["chg_bulk_100v_ge_2"] = len([
            f for f in fps if f["ref"].startswith("C_IN_BLK") and "100V" in f["value"].upper()
        ]) >= 2
        checks["chg_fuse_15a_100v"] = "15A" in by_ref.get("F_CHG_IN", {}).get("value", "").upper() and "100V" in by_ref.get("F_CHG_IN", {}).get("value", "").upper()
        hc_via_req = {"PACK_FUSED": 24, "FET_MID": 24, "V48_OUT": 24, "SHUNT_P": 20, "CELL_48V": 16, "V58_IN": 12, "GND": 40}
        hc_fcu_min = 4
    else:
        raise ValueError(f"Unknown heavy role: {role}")

    checks["hc_via_ampacity_ok"] = all(vc.get(n, 0) >= req for n, req in hc_via_req.items())
    checks["hc_fcu_copper_pours_ok"] = len(fcu_nets) >= hc_fcu_min

    # IEC 61000-4-2 Chassis Grounding & ESD Bleed Network (CHASSIS_PE -> R 1M || C 1nF 2kV || TVS -> GND)
    raw_txt = pcb_path.read_text(encoding="utf-8", errors="ignore")
    checks["chassis_pe_esd_bleed_network_ok"] = (
        ("R_PE_BLEED" in by_ref and "1M" in by_ref["R_PE_BLEED"]["value"].upper())
        and ("C_PE_YCAP" in by_ref and "1NF" in by_ref["C_PE_YCAP"]["value"].upper() and "2KV" in by_ref["C_PE_YCAP"]["value"].upper())
        and ("D_PE_TVS" in by_ref and "SMBJ" in by_ref["D_PE_TVS"]["value"].upper())
        and ('"CHASSIS_PE"' in raw_txt)
    )
    bmask_rects = len(re.findall(r'\(gr_rect\b[\s\S]{0,220}?\(layer\s+"B\.Mask"\)', raw_txt))
    if role == "heavy_bms":
        checks["busbar_solder_mask_windows_ok"] = bmask_rects >= 4
    elif role == "heavy_joint":
        checks["joint_bmask_dnp_mlcc_windows_ok"] = bmask_rects >= 3

    return {
        "board": str(pcb_path),
        "role": role,
        "geometry": geom,
        "all_heavy_ok": all(checks.values()),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "high_current_via_counts": {n: vc.get(n, 0) for n in hc_via_req},
        "high_current_via_targets": hc_via_req,
        "high_current_fcu_zones": sorted(fcu_nets),
        "bmask_busbar_windows": bmask_rects,
    }


def audit_exo_interboard_power_parity(eda_dir: Path) -> Dict[str, Any]:
    """Verify inter-board power & connector pinout parity across the 4 EXO-12DOF PCBs."""
    pelvic_p = eda_dir / "gait_exo_pelvic_hub_8l.kicad_pcb"
    joint_p = eda_dir / "gait_exo_joint_ring_6l.kicad_pcb"
    foot_p = eda_dir / "gait_exo_foot_grf_4l.kicad_pcb"
    crutch_p = eda_dir / "gait_exo_crutch_ui_2l.kicad_pcb"

    pelvic = _parse_fp_pin_nets(pelvic_p)
    joint = _parse_fp_pin_nets(joint_p)
    foot = _parse_fp_pin_nets(foot_p)
    crutch = _parse_fp_pin_nets(crutch_p)

    checks = {
        "pelvic_crutch_5v_matches_crutch_ui_5v_in": (
            pelvic.get("J_CRUTCH", {}).get("1") in ("5V", "5V_CRUTCH_F")
            and crutch.get("J_UI", {}).get("1") in ("5V_IN", "5V_RAW")
            and pelvic.get("J_CRUTCH", {}).get("2") == "GND"
            and crutch.get("J_UI", {}).get("2") == "GND"
        ),
        "joint_ring_has_48v_input_connector": (
            joint.get("J_PWR_48V", {}).get("1") == "V48_RAW"
            and joint.get("J_PWR_48V", {}).get("2") == "GND"
        ),
        "foot_grf_has_local_48v_buck_and_matched_can_bus": (
            foot.get("J_PWR_48V", {}).get("1") == "V48_RAW"
            and foot.get("J_PWR_48V", {}).get("2") == "GND"
            and "U_5V5" in foot
            and "U_3V3" in foot
            and foot.get("J_BUS", {}).get("1") == joint.get("J_BUS_OUT", {}).get("1") == "CANH_EXT"
            and foot.get("J_BUS", {}).get("2") == joint.get("J_BUS_OUT", {}).get("2") == "CANL_EXT"
            and foot.get("J_BUS", {}).get("4") == joint.get("J_BUS_OUT", {}).get("4") == "GND"
        ),
        "pelvic_can_lr_matches_joint_bus_in": (
            pelvic.get("J_CAN_L", {}).get("1") == "CANL_HX"
            and pelvic.get("J_CAN_L", {}).get("2") == "CANL_LX"
            and pelvic.get("J_CAN_L", {}).get("4") == "GND"
            and pelvic.get("J_CAN_R", {}).get("1") == "CANR_HX"
            and pelvic.get("J_CAN_R", {}).get("2") == "CANR_LX"
            and pelvic.get("J_CAN_R", {}).get("4") == "GND"
            and joint.get("J_BUS_IN", {}).get("1") == "CANH_EXT"
            and joint.get("J_BUS_IN", {}).get("2") == "CANL_EXT"
            and joint.get("J_BUS_IN", {}).get("4") == "GND"
        ),
    }
    return {
        "eda_dir": str(eda_dir),
        "all_parity_ok": all(checks.values()),
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "pin_summary": {
            "pelvic_J_CRUTCH": pelvic.get("J_CRUTCH", {}),
            "crutch_J_UI": crutch.get("J_UI", {}),
            "joint_J_PWR_48V": joint.get("J_PWR_48V", {}),
            "joint_J_BUS_IN": joint.get("J_BUS_IN", {}),
            "joint_J_BUS_OUT": joint.get("J_BUS_OUT", {}),
            "foot_J_PWR_48V": foot.get("J_PWR_48V", {}),
            "foot_J_BUS": foot.get("J_BUS", {}),
        },
    }


def _rev48_iter_top_blocks(text: str, tag: str) -> List[str]:
    pat = re.compile(rf"^\t\({tag}(?:\s|$)", re.M)
    n = len(text)
    pos = 0
    out: List[str] = []
    while True:
        m = pat.search(text, pos)
        if not m:
            break
        start = m.start() + 1
        depth = 0
        in_str = False
        i = start
        while i < n:
            c = text[i]
            if c == '"' and (i == 0 or text[i - 1] != "\\"):
                in_str = not in_str
            elif not in_str:
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        out.append(text[start : i + 1])
                        pos = i + 1
                        break
            i += 1
        else:
            break
    return out


def _rev48_point_in_poly(x: float, y: float, poly: List[Tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _rev48_pt_to_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def audit_rev48_silicon_dfm_integrity(pcb_path: Path, pro_path: Optional[Path] = None) -> Dict[str, Any]:
    """Rev 4.8 permanent regression gates blocking P0/P1/P2 silicon, BMS, fuse, drill & pour defects."""
    txt = pcb_path.read_text(encoding="utf-8", errors="replace")
    if pro_path is None:
        cand = pcb_path.with_suffix(".kicad_pro")
        pro_path = cand if cand.exists() else None

    fp_blocks = _rev48_iter_top_blocks(txt, "footprint")
    parts: Dict[str, Dict[str, Any]] = {}
    drills: List[Tuple[float, float, float, str]] = []
    pad_rects_by_net: Dict[str, List[Tuple[float, float, float, float, List[str]]]] = {}

    for blk in fp_blocks:
        mfp = re.match(r'\(footprint\s+"([^"]+)"', blk)
        fp_name = mfp.group(1) if mfp else ""
        mlay = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        fp_layer = mlay.group(1) if mlay else "F.Cu"
        mref = re.search(r'\(property\s+"Reference"\s+"([^"]*)"', blk)
        mval = re.search(r'\(property\s+"Value"\s+"([^"]*)"', blk)
        mat = re.search(r"\n\t\t\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", blk)
        ref = mref.group(1) if mref else ""
        val = mval.group(1) if mval else ""
        fx, fy = (float(mat.group(1)), float(mat.group(2))) if mat else (0.0, 0.0)
        frot = float(mat.group(3)) if (mat and mat.group(3)) else 0.0
        pads: Dict[str, str] = {}
        pad_pts: List[Tuple[float, float]] = []
        body_pts: List[Tuple[float, float]] = []
        # Extract F.CrtYd/F.Fab primitive extents (newline-safe for KiCad 10 formatting)
        for gm in re.finditer(r"^\t\t\((fp_(?:rect|line|circle|arc))(?:\s|$)", blk, re.M):
            gstart = gm.start() + 2
            depth = 0
            in_s = False
            gi = gstart
            while gi < len(blk):
                ch = blk[gi]
                if ch == '"' and blk[gi - 1] != "\\":
                    in_s = not in_s
                elif not in_s:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            gblk = blk[gstart : gi + 1]
                            break
                gi += 1
            else:
                continue
            gml = re.search(r'\(layer\s+"([^"]+)"\)', gblk)
            if not gml or gml.group(1) not in ("F.CrtYd", "F.Fab"):
                continue
            gtag = gm.group(1)
            if gtag == "fp_rect":
                ms_g = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                me_g = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                if ms_g and me_g:
                    gx1, gy1 = float(ms_g.group(1)), float(ms_g.group(2))
                    gx2, gy2 = float(me_g.group(1)), float(me_g.group(2))
                    for lx, ly in ((gx1, gy1), (gx2, gy1), (gx2, gy2), (gx1, gy2)):
                        dx, dy = _rotate_kicad_vec(lx, ly, frot)
                        body_pts.append((fx + dx, fy + dy))
            elif gtag == "fp_line":
                ms_g = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                me_g = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                if ms_g and me_g:
                    for lx, ly in ((float(ms_g.group(1)), float(ms_g.group(2))), (float(me_g.group(1)), float(me_g.group(2)))):
                        dx, dy = _rotate_kicad_vec(lx, ly, frot)
                        body_pts.append((fx + dx, fy + dy))
            elif gtag == "fp_circle":
                mc_g = re.search(r"\(center\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                me_g = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", gblk)
                if mc_g and me_g:
                    cx_l, cy_l = float(mc_g.group(1)), float(mc_g.group(2))
                    rad = math.hypot(float(me_g.group(1)) - cx_l, float(me_g.group(2)) - cy_l)
                    for lx, ly in ((cx_l - rad, cy_l - rad), (cx_l + rad, cy_l + rad), (cx_l - rad, cy_l + rad), (cx_l + rad, cy_l - rad)):
                        dx, dy = _rotate_kicad_vec(lx, ly, frot)
                        body_pts.append((fx + dx, fy + dy))
            elif gtag == "fp_arc":
                for pm_g in re.finditer(r"\((?:start|mid|end)\s+([-\d.]+)\s+([-\d.]+)\)", gblk):
                    dx, dy = _rotate_kicad_vec(float(pm_g.group(1)), float(pm_g.group(2)), frot)
                    body_pts.append((fx + dx, fy + dy))

        for pblk in blk.split("\n\t\t(pad ")[1:]:
            mp = re.match(r'"([^"]*)"', pblk)
            if not mp:
                continue
            pnum = mp.group(1)
            pat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)", pblk)
            psz = re.search(r"\(size\s+([-\d.]+)\s+([-\d.]+)\)", pblk)
            pdr = re.search(r"\(drill(?:\s+oval)?\s+([-\d.]+)", pblk)
            ml = re.search(r"\(layers\s+([^)]+)\)", pblk)
            mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', pblk)
            netn = mn.group(1) if mn else ""
            if pnum:
                pads[pnum] = netn
            if pat:
                dx, dy = _rotate_kicad_vec(float(pat.group(1)), float(pat.group(2)), frot)
                px, py = fx + dx, fy + dy
                if pnum:
                    pad_pts.append((px, py))
                if pdr:
                    drills.append((px, py, float(pdr.group(1)), ref))
                if psz:
                    prot = float(pat.group(3)) if pat.group(3) else frot
                    c = abs(math.cos(math.radians(prot)))
                    s = abs(math.sin(math.radians(prot)))
                    rw, rh = float(psz.group(1)), float(psz.group(2))
                    bw, bh = rw * c + rh * s, rw * s + rh * c
                    body_pts.append((px - bw * 0.5, py - bh * 0.5))
                    body_pts.append((px + bw * 0.5, py + bh * 0.5))
                    if netn:
                        lays = re.findall(r'"([^"]+)"', ml.group(1)) if ml else []
                        pad_rects_by_net.setdefault(netn, []).append((px - bw * 0.5, py - bh * 0.5, px + bw * 0.5, py + bh * 0.5, lays))
        span = 0.0
        if len(pad_pts) >= 2:
            span = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in pad_pts for b in pad_pts)
        body_bbox = (
            min(p[0] for p in body_pts), min(p[1] for p in body_pts),
            max(p[0] for p in body_pts), max(p[1] for p in body_pts),
        ) if body_pts else (fx - 0.5, fy - 0.5, fx + 0.5, fy + 0.5)
        parts[ref] = {"val": val, "fp": fp_name, "layer": fp_layer, "pads": pads, "span": span, "body_bbox": body_bbox}

    errors: Dict[str, List[str]] = {}

    # 1. DRV8316CR TI SLVSG19 40-pin RGF pinout check
    drv_errs: List[str] = []
    for ref, info in parts.items():
        if "DRV8316CR" in info["val"].upper():
            pd = info["pads"]
            if pd.get("1", "") != "":
                drv_errs.append(f"{ref}: pin 1 must be NC, got '{pd.get('1')}'")
            if pd.get("25", "").upper() == "GND" or "AVDD" not in pd.get("25", "").upper():
                drv_errs.append(f"{ref}: pin 25 (AVDD) invalid net '{pd.get('25')}'")
            if pd.get("26", "").upper() != "GND":
                drv_errs.append(f"{ref}: pin 26 (AGND) must be GND, got '{pd.get('26')}'")
            for p_i in ("27", "28", "29", "30", "31", "32"):
                if "PWM" not in pd.get(p_i, "").upper():
                    drv_errs.append(f"{ref}: pin {p_i} expected PWM_*, got '{pd.get(p_i)}'")
            for p_i, key in (("33", "MISO"), ("34", "MOSI"), ("35", "SCK"), ("36", "CS")):
                if key not in pd.get(p_i, "").upper():
                    drv_errs.append(f"{ref}: pin {p_i} expected SPI {key}, got '{pd.get(p_i)}'")
            if not any(k in pd.get("37", "").upper() for k in ("AVDD", "3V3", "VREF")):
                drv_errs.append(f"{ref}: pin 37 (VREF/ILIM) invalid net '{pd.get('37')}'")
            if not any(k in pd.get("40", "").upper() for k in ("SOA", "DRV_CS")):
                drv_errs.append(f"{ref}: pin 40 (SOA) invalid net '{pd.get('40')}'")
    errors["drv8316cr_ti_pinout_valid"] = drv_errs

    # 2. BMS back-to-back Common-Source MOSFET body diode & individual gate resistor check
    bms_errs: List[str] = []
    q_chgs = {r: inf for r, inf in parts.items() if re.match(r"^Q_CHG\d*$", r)}
    q_dsgs = {r: inf for r, inf in parts.items() if re.match(r"^Q_DSG\d*$", r)}
    if q_chgs and q_dsgs:
        is_cs = any(inf["pads"].get("1") == "FET_MID" for inf in list(q_chgs.values()) + list(q_dsgs.values()))
        if is_cs:
            for r, inf in q_dsgs.items():
                d = inf["pads"].get("5", "")
                if d not in ("PACK_FUSED", "CELL_POS"):
                    bms_errs.append(f"{r}: Common-Source DSG drain(5) must tie to BAT+/PACK_FUSED, got '{d}'")
            for r, inf in q_chgs.items():
                d = inf["pads"].get("5", "")
                if d not in ("V48_OUT", "VBAT_OUT", "PACK_OUT"):
                    bms_errs.append(f"{r}: Common-Source CHG drain(5) must tie to PACK+/V48_OUT/VBAT_OUT, got '{d}'")
        chg_gates = [inf["pads"].get("4", "") for inf in q_chgs.values()]
        dsg_gates = [inf["pads"].get("4", "") for inf in q_dsgs.values()]
        if len(chg_gates) > 1 and len(set(chg_gates)) < len(chg_gates):
            bms_errs.append(f"Parallel Q_CHG FETs share undamped gate net(s): {chg_gates}")
        if len(dsg_gates) > 1 and len(set(dsg_gates)) < len(dsg_gates):
            bms_errs.append(f"Parallel Q_DSG FETs share undamped gate net(s): {dsg_gates}")
    errors["bms_fet_body_diode_and_gate_resistors_valid"] = bms_errs

    # 3. Fuse footprint physical rating & missing custom library check
    fuse_errs: List[str] = []
    for ref, info in parts.items():
        if "Fuse_Heavy:" in info["fp"]:
            fuse_errs.append(f"{ref}: unresolved library prefix in '{info['fp']}'")
        if ref.startswith("F_") and "PTC" not in info["val"].upper():
            val_u = info["val"].upper()
            if any(k in val_u for k in ("0456", "0463")) and info["span"] < 7.5:
                fuse_errs.append(f"{ref} ({info['val']}): pad span {info['span']:.2f} mm < 7.5 mm (undersized footprint '{info['fp']}')")
            if any(k in val_u for k in ("MIDI", "SINGLE_BOLT", "80A")) and info["span"] < 14.0:
                fuse_errs.append(f"{ref} ({info['val']}): pad span {info['span']:.2f} mm < 14.0 mm (undersized footprint '{info['fp']}')")
    errors["fuse_footprint_matches_rating"] = fuse_errs

    # 4. Zero drill collisions & dangling vias/tracks
    drill_errs: List[str] = []
    zones_by_net: Dict[str, List[Tuple[str, List[Tuple[float, float]]]]] = {}
    for zblk in _rev48_iter_top_blocks(txt, "zone"):
        mn = re.search(r'\(net_name\s+"([^"]*)"\)', zblk) or re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', zblk)
        znet = mn.group(1) if mn else ""
        if not znet:
            continue
        for fm in re.finditer(r'\(filled_polygon\s+\(layer\s+"([^"]+)"\)[\s\S]*?\(pts([\s\S]*?)\)\s*\)', zblk):
            pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy\s+([-\d.]+)\s+([-\d.]+)\)", fm.group(2))]
            if len(pts) >= 3:
                zones_by_net.setdefault(znet, []).append((fm.group(1), pts))

    segs_by_net: Dict[str, List[Tuple[float, float, float, float, float, str]]] = {}
    for sblk in _rev48_iter_top_blocks(txt, "segment"):
        ms = re.search(r"\(start\s+([-\d.]+)\s+([-\d.]+)\)", sblk)
        me = re.search(r"\(end\s+([-\d.]+)\s+([-\d.]+)\)", sblk)
        mw = re.search(r"\(width\s+([-\d.]+)\)", sblk)
        ml = re.search(r'\(layer\s+"([^"]+)"\)', sblk)
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', sblk)
        if ms and me and ml and mn:
            segs_by_net.setdefault(mn.group(1), []).append(
                (float(ms.group(1)), float(ms.group(2)), float(me.group(1)), float(me.group(2)), float(mw.group(1)) if mw else 0.15, ml.group(1))
            )

    via_collisions = 0
    via_dangling = 0
    for vblk in _rev48_iter_top_blocks(txt, "via"):
        mat = re.search(r"\(at\s+([-\d.]+)\s+([-\d.]+)\)", vblk)
        msz = re.search(r"\(size\s+([-\d.]+)\)", vblk)
        mdr = re.search(r"\(drill\s+([-\d.]+)\)", vblk)
        mn = re.search(r'\(net\s+(?:\d+\s+)?"([^"]*)"\)', vblk)
        if not (mat and msz and mdr and mn):
            continue
        vx, vy, vsz, vdr, vnet = float(mat.group(1)), float(mat.group(2)), float(msz.group(1)), float(mdr.group(1)), mn.group(1)
        if any(math.hypot(vx - px, vy - py) < 0.5 * (vdr + pdr) + 0.18 for px, py, pdr, _ in drills):
            via_collisions += 1
        layers_hit = set()
        for r1, r2, r3, r4, lays in pad_rects_by_net.get(vnet, ()):
            if (r1 - vsz * 0.5) <= vx <= (r3 + vsz * 0.5) and (r2 - vsz * 0.5) <= vy <= (r4 + vsz * 0.5):
                if "*.Cu" in lays:
                    layers_hit.update(("F.Cu", "B.Cu"))
                else:
                    layers_hit.update(l for l in lays if l.endswith(".Cu"))
        for x1, y1, x2, y2, w, lay in segs_by_net.get(vnet, ()):
            if _rev48_pt_to_seg_dist(vx, vy, x1, y1, x2, y2) <= 0.5 * (vsz + w) + 0.08:
                layers_hit.add(lay)
        for zlay, poly in zones_by_net.get(vnet, ()):
            if _rev48_point_in_poly(vx, vy, poly):
                layers_hit.add(zlay)
        if len(layers_hit) <= 1:
            via_dangling += 1
    if via_collisions:
        drill_errs.append(f"{via_collisions} via-to-PTH drill collision(s) (<0.18 mm clearance)")
    if via_dangling:
        drill_errs.append(f"{via_dangling} single-layer dangling via(s)")
    errors["zero_drill_collisions_and_dangling"] = drill_errs

    # 5. HV clearance (.kicad_pro) & Regen dump terminal / parallel bank sizing
    pwr_errs: List[str] = []
    is_48v = any("48V" in n or "58V" in n for n in segs_by_net) or any("48V" in n for n in pad_rects_by_net)
    if is_48v and pro_path and pro_path.exists():
        pro = json.loads(pro_path.read_text(encoding="utf-8"))
        ns = pro.get("net_settings", {})
        class_clr = {
            c.get("name"): float(c.get("clearance", 0.0))
            for c in ns.get("classes", [])
            if c.get("name")
        }
        if "HV_48V" in class_clr:
            if class_clr["HV_48V"] < 0.40:
                pwr_errs.append(f".kicad_pro HV_48V clearance {class_clr['HV_48V']} mm < 0.40 mm (IPC-2221B 51-100V)")
            assigns = ns.get("netclass_assignments") or {}
            hv_prefixes = ("V48_", "V58_", "PH_", "CHG_SW")
            hv_exact = {"PACK_FUSED", "FET_MID", "CELL_48V", "BRK_SW"}
            present_nets = set(segs_by_net) | set(pad_rects_by_net)
            for net_name in sorted(present_nets):
                if net_name in hv_exact or net_name.startswith(hv_prefixes):
                    assigned = assigns.get(net_name) or []
                    if not assigned or max((class_clr.get(cn, 0.0) for cn in assigned), default=0.0) < 0.40:
                        pwr_errs.append(
                            f".kicad_pro HV net {net_name} assigned to {assigned or ['Default']} (< 0.40 mm clearance)"
                        )
        elif "Power" in class_clr and class_clr["Power"] < 0.40:
            pwr_errs.append(f".kicad_pro Power clearance {class_clr['Power']} mm < 0.40 mm (IPC-2221B 51-100V)")
    if "J_BRK_DUMP" in parts:
        jd = parts["J_BRK_DUMP"]
        if any(k in jd["val"].upper() for k in ("2R2", "200W")) and "MKDS-1,5" in jd["fp"]:
            pwr_errs.append(f"J_BRK_DUMP ({jd['val']}) uses undersized MKDS-1,5 terminal (13.5-17.5A vs 25.6A pk)")
    if "R_BRK_DUMP" in parts and "J_BRK_DUMP" not in parts:
        dump_res = [r for r in parts if r.startswith("R_BRK_DUMP")]
        if len(dump_res) < 4:
            pwr_errs.append(f"Internal regen dump has only {len(dump_res)} resistor(s); require >= 4 parallel 2512 pulse resistors")
    errors["hv_clearance_and_regen_power_valid"] = pwr_errs

    # 6. BQ25756 charger switching nodes must have filled copper pour zones
    sw_errs: List[str] = []
    if any("BQ25756" in inf["val"].upper() for inf in parts.values()):
        for swn in ("CHG_SW1", "CHG_SW2"):
            if not zones_by_net.get(swn):
                sw_errs.append(f"BQ25756 switching node {swn} missing filled copper pour zone")
    errors["charger_sw_nodes_have_copper_pours"] = sw_errs

    # 7. Zero physical component/courtyard overlaps across all F.Cu footprints
    ov_errs: List[str] = []
    f_items = [
        (r, inf["body_bbox"])
        for r, inf in parts.items()
        if inf.get("layer", "F.Cu").startswith("F") and not r.upper().startswith("FID")
    ]
    for i in range(len(f_items)):
        r1, (ax0, ay0, ax1, ay1) = f_items[i]
        for j in range(i + 1, len(f_items)):
            r2, (cx0, cy0, cx1, cy1) = f_items[j]
            ox = min(ax1, cx1) - max(ax0, cx0)
            oy = min(ay1, cy1) - max(ay0, cy0)
            if ox > 0.30 and oy > 0.30:
                ov_errs.append(f"{r1} <-> {r2} overlap {ox:.2f}x{oy:.2f} mm")
    errors["zero_component_courtyard_overlaps"] = ov_errs

    checks = {k: len(v) == 0 for k, v in errors.items()}
    return {
        "board": str(pcb_path),
        "all_rev48_ok": all(checks.values()),
        "checks": checks,
        "errors": {k: v for k, v in errors.items() if v},
    }


_REV48_ALL_BOARDS = (
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_foot_grf_4l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_crutch_ui_2l.kicad_pcb",
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb",
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb",
)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="PCB Passive & Protection Completeness Auditor")
    parser.add_argument("--pcb", type=Path, required=False)
    parser.add_argument(
        "--profile",
        choices=["gaitlite_4l", "gaitlite_bms_6s", "pelvic_hub_8l", "joint_ring_6l", "foot_grf_4l", "crutch_ui_2l", "exo_bms_charger_4l"],
        required=False,
    )
    parser.add_argument("--check-connectors-only", action="store_true")
    parser.add_argument("--strict-rev67", action="store_true", help="Enforce Rev 6.7 Back-EMF, HV DC fuse, 100V bulk cap, P-Ch precharge & PTC checks")
    parser.add_argument("--rev48-all", action="store_true", help="Run Rev 4.8 P0/P1/P2 silicon/BMS/fuse/drill/pour regression gates across all 10 active robot PCBs")
    parser.add_argument("--heavy-role", choices=["heavy_hub", "heavy_joint", "heavy_bms"], required=False, help="Enforce Heavy-Class 48V (>=60A / >=250Nm) PCB size, 3oz Cu, parallel FETs & lugs")
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args(argv)

    if args.rev48_all:
        repo_root = Path(__file__).resolve().parents[3]
        results = []
        for rel in _REV48_ALL_BOARDS:
            r = audit_rev48_silicon_dfm_integrity(repo_root / rel)
            r["board"] = rel
            results.append(r)
        ok = all(r["all_rev48_ok"] for r in results)
        rep = {
            "auditor_version": "rev_4.8",
            "boards_checked": len(results),
            "all_rev48_ok": ok,
            "boards": results,
        }
    elif args.check_connectors_only:
        if not args.pcb:
            parser.error("--pcb is required")
        rep = audit_kicad_connector_orientations(args.pcb)
        ok = rep["all_outward_ok"]
    else:
        if not args.pcb:
            parser.error("--pcb is required unless --rev48-all is set")
        if not args.profile:
            parser.error("--profile is required unless --check-connectors-only is set")
        rep = audit_board(args.pcb, args.profile)
        rev67 = audit_rev67_back_emf_power_safety(args.pcb, args.profile)
        rep["rev67_power_safety"] = rev67
        ok = rep["all_checks_ok"] and (rev67["all_rev67_ok"] if args.strict_rev67 else True)
        if args.heavy_role:
            heavy = audit_heavy_48v_class_scaling(args.pcb, args.heavy_role)
            rep["heavy_48v_scaling"] = heavy
            ok = ok and heavy["all_heavy_ok"]
    txt = json.dumps(rep, indent=2, ensure_ascii=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
