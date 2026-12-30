#!/usr/bin/env python3
"""Reinforce TitanStride-H48 Rev 2.1 Heavy-Class 3 oz PCBs with:
  1. F.Cu high-current solid 3 oz copper pours (ISLAND_REMOVAL_MODE_ALWAYS, priority=3)
  2. Dense collision-checked Ø0.35 mm drill / Ø0.70 mm pad stitching via arrays
     linking F.Cu MOSFET/shunt/fuse/lug pads straight into heavy B.Cu/In2.Cu/In3.Cu planes.
  3. Automatic official KiCad 10 DRC feedback loop (prunes any offending via & re-verifies 0/0).
  4. Preserves 3 oz outer (0.105 mm) / 2 oz inner (0.070 mm) stackup metadata.

Runs with KiCad 10 bundled Python:
  ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    samples/heavy-48v-gait-assist/pcb_eda/reinforce_heavy_current_copper.py
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import subprocess
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

import pcbnew

EDA_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = EDA_DIR.parents[2]
KICAD_CLI = str(pathlib.Path.home() / "Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")

VIA_SIZE_MM = 0.70
VIA_DRILL_MM = 0.35
VIA_R = VIA_SIZE_MM * 0.5


def mm(v: float) -> int:
    return pcbnew.FromMM(float(v))


def _patch_stackup_3oz(pcb_path: pathlib.Path, n_layers: int) -> None:
    txt = pcb_path.read_text(encoding="utf-8")
    txt = re.sub(
        r'(\(layer\s+"F\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))',
        r'\g<1>0.105\2',
        txt,
    )
    txt = re.sub(
        r'(\(layer\s+"B\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))',
        r'\g<1>0.105\2',
        txt,
    )
    for i in range(1, n_layers - 1):
        txt = re.sub(
            rf'(\(layer\s+"In{i}\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))',
            r'\g<1>0.070\2',
            txt,
        )
    pcb_path.write_text(txt, encoding="utf-8")


def _rect_pts(x0: float, y0: float, x1: float, y1: float) -> List[Tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _net_map(b: pcbnew.BOARD) -> Dict[str, pcbnew.NETINFO_ITEM]:
    m: Dict[str, pcbnew.NETINFO_ITEM] = {}
    for _code, ni in b.GetNetsByNetcode().items():
        nm = str(ni.GetNetname())
        if nm:
            m[nm] = ni
    return m


def _dist_pt_seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _ipc2152_via_ampacity_30c(n_vias: int, drill_mm: float = VIA_DRILL_MM, plating_um: float = 25.0) -> float:
    """Conservative single-via DC current @ dT=30C, 25 um plating (IPC-2152 approx ~2.1 A/via for Ø0.35)."""
    # Circumference * plating thickness => cross-sectional area [mm^2]
    area_mm2 = math.pi * drill_mm * (plating_um / 1000.0)
    # IPC-2152 internal-like k=0.024, b=0.44, c=0.725 converted to mm^2 (1 sq mil = 6.4516e-4 mm^2)
    area_sqmil = area_mm2 / 6.4516e-4
    i_one = 0.024 * (30.0 ** 0.44) * (area_sqmil ** 0.725)
    # Practical array derating factor (thermal crowding in dense cluster)
    derate = 0.85 if n_vias >= 20 else 0.90
    return round(n_vias * i_one * derate, 1)


def _add_fcu_zone(
    b: pcbnew.BOARD,
    nm: Dict[str, pcbnew.NETINFO_ITEM],
    net: str,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    priority: int = 3,
    clearance_mm: float = 0.25,
) -> None:
    if net not in nm:
        return
    z = pcbnew.ZONE(b)
    z.SetNet(nm[net])
    z.SetLayer(b.GetLayerID("F.Cu"))
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(clearance_mm))
    z.SetMinThickness(mm(0.20))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetMinIslandArea(mm(0.5))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in _rect_pts(x0, y0, x1, y1):
        ol.Append(mm(x), mm(y))
    b.Add(z)


class ObstacleMap:
    def __init__(self, b: pcbnew.BOARD, is_annular: bool, cx: float = 60.0, cy: float = 60.0, r_in: float = 19.0, r_out: float = 54.8, w_mm: float = 176.0, h_mm: float = 100.0):
        self.is_annular = is_annular
        self.cx, self.cy, self.r_in, self.r_out = cx, cy, r_in, r_out
        self.w_mm, self.h_mm = w_mm, h_mm
        self.pads: List[Tuple[str, float, float, float, float]] = []  # (net, x0, y0, x1, y1)
        self.segs: List[Tuple[str, float, float, float, float, float]] = []  # (net, x1, y1, x2, y2, half_w)
        self.vias: List[Tuple[str, float, float, float]] = []  # (net, x, y, r)

        for fp in b.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                self.pads.append((
                    pad.GetNetname(),
                    pcbnew.ToMM(bb.GetLeft()),
                    pcbnew.ToMM(bb.GetTop()),
                    pcbnew.ToMM(bb.GetRight()),
                    pcbnew.ToMM(bb.GetBottom()),
                ))
        for tr in b.GetTracks():
            nn = tr.GetNetname()
            if tr.Type() == pcbnew.PCB_VIA_T:
                p = tr.GetPosition()
                self.vias.append((nn, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(tr.GetWidth(b.GetLayerID("F.Cu"))) * 0.5))
            else:
                s, e = tr.GetStart(), tr.GetEnd()
                self.segs.append((
                    nn,
                    pcbnew.ToMM(s.x), pcbnew.ToMM(s.y),
                    pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                    pcbnew.ToMM(tr.GetWidth()) * 0.5,
                ))

    def can_place_via(self, net: str, x: float, y: float, other_clr: float = 0.34, pad_same_gap: float = 0.25, via_pitch: float = 1.05) -> bool:
        if self.is_annular:
            r = math.hypot(x - self.cx, y - self.cy)
            if r < self.r_in or r > self.r_out:
                return False
        else:
            if x < 2.2 or x > self.w_mm - 2.2 or y < 2.2 or y > self.h_mm - 2.2:
                return False

        # Avoid ALL pads: other-net needs full clearance; same-net avoids SMD center solder-wicking
        for pnet, x0, y0, x1, y1 in self.pads:
            gap = (VIA_R + other_clr + 0.12) if pnet != net else (VIA_R + pad_same_gap)
            if (x0 - gap) <= x <= (x1 + gap) and (y0 - gap) <= y <= (y1 + gap):
                return False

        # Avoid tracks of other nets
        for snet, x1, y1, x2, y2, hw in self.segs:
            if snet == net:
                continue
            if _dist_pt_seg(x, y, x1, y1, x2, y2) < (hw + VIA_R + other_clr):
                return False

        # Avoid existing vias
        for vnet, vx, vy, vr in self.vias:
            min_d = via_pitch if vnet == net else (vr + VIA_R + other_clr)
            if math.hypot(x - vx, y - vy) < min_d:
                return False

        return True

    def register_via(self, net: str, x: float, y: float) -> None:
        self.vias.append((net, x, y, VIA_R))


def _count_vias_by_net(b: pcbnew.BOARD) -> Dict[str, int]:
    c: Dict[str, int] = defaultdict(int)
    for tr in b.GetTracks():
        if tr.Type() == pcbnew.PCB_VIA_T:
            c[tr.GetNetname()] += 1
    return dict(c)


def _spray_vias_in_rect(
    b: pcbnew.BOARD,
    nm: Dict[str, pcbnew.NETINFO_ITEM],
    obs: ObstacleMap,
    net: str,
    rects: Sequence[Tuple[float, float, float, float]],
    target_total: int,
    step: float = 1.35,
    added_vias: Optional[List[Tuple[str, float, float, pcbnew.PCB_VIA]]] = None,
) -> int:
    if net not in nm:
        return 0
    have = _count_vias_by_net(b).get(net, 0)
    added = 0
    # Two-pass: coarser spacing first for broad thermal spreading, then tighter fill
    for cur_step in (step * 1.45, step, 1.08):
        if have + added >= target_total:
            break
        for (x0, y0, x1, y1) in rects:
            y = y0 + 0.6
            while y <= y1 - 0.6 and have + added < target_total:
                x = x0 + 0.6
                while x <= x1 - 0.6 and have + added < target_total:
                    if obs.can_place_via(net, x, y, via_pitch=max(1.05, cur_step * 0.88)):
                        v = pcbnew.PCB_VIA(b)
                        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                        v.SetWidth(mm(VIA_SIZE_MM))
                        v.SetDrill(mm(VIA_DRILL_MM))
                        v.SetLayerPair(b.GetLayerID("F.Cu"), b.GetLayerID("B.Cu"))
                        v.SetNet(nm[net])
                        b.Add(v)
                        obs.register_via(net, x, y)
                        if added_vias is not None:
                            added_vias.append((net, x, y, v))
                        added += 1
                    x += cur_step
                y += cur_step
    return added


# Board-specific heavy-current pour & stitching via plans
BOARD_PLANS: Dict[str, Dict] = {
    "titanstride_h48_bms_4l": {
        "layers": 4,
        "is_annular": False,
        "w_mm": 176.0,
        "h_mm": 100.0,
        "fcu_zones": [
            ("CELL_48V",   [(122.0, 2.0, 173.0, 31.5)], 3),
            ("SHUNT_P",    [(126.0, 34.0, 173.0, 49.0)], 3),
            ("V48_OUT",    [(104.0, 50.0, 173.0, 85.0)], 3),
            ("FET_MID",    [(42.0, 74.0, 96.0, 96.0)], 3),
            ("PACK_FUSED", [(40.0, 10.0, 154.0, 96.0)], 2),
            ("V58_IN",     [(6.0, 22.0, 30.0, 95.0)], 3),
        ],
        "via_targets": [
            ("CELL_48V",   [(124.0, 2.5, 172.0, 31.0)], 24),
            ("SHUNT_P",    [(126.5, 34.5, 172.0, 48.5)], 26),
            ("V48_OUT",    [(104.5, 50.5, 172.0, 84.5)], 36),
            ("FET_MID",    [(40.5, 40.5, 95.5, 93.5)], 36),
            ("PACK_FUSED", [(40.5, 10.5, 153.5, 93.5)], 40),
            ("V58_IN",     [(8.5, 22.5, 29.5, 93.5)], 18),
            ("GND",        [(3.0, 3.0, 173.0, 97.0)], 70),
        ],
    },
    "titanstride_h48_hub_8l": {
        "layers": 8,
        "is_annular": False,
        "w_mm": 176.0,
        "h_mm": 110.0,
        "fcu_zones": [
            ("V58_CHG_FUSED", [(108.0, 4.0, 134.0, 24.0)], 3),
            ("V58_CHG_DOCK",  [(125.0, 26.0, 174.0, 42.0)], 3),
            ("BRK_SW",        [(112.0, 4.0, 160.0, 74.0)], 2),
            ("V48_RAW",       [(108.0, 74.0, 170.0, 96.0)], 3),
            ("V48_BUS",       [(104.0, 4.0, 172.0, 104.0)], 1),
        ],
        "via_targets": [
            ("V58_CHG_FUSED", [(108.5, 4.5, 133.5, 23.5)], 14),
            ("V58_CHG_DOCK",  [(125.5, 26.5, 173.5, 41.5)], 14),
            ("V48_RAW",       [(108.5, 74.5, 169.5, 95.5)], 24),
            ("BRK_SW",        [(112.5, 4.5, 159.5, 73.5)], 24),
            ("V48_BUS",       [(104.5, 4.5, 171.5, 103.5)], 40),
            ("GND",           [(3.0, 3.0, 173.0, 107.0)], 90),
        ],
    },
    "titanstride_h48_joint_6l": {
        "layers": 6,
        "is_annular": True,
        "cx": 60.0,
        "cy": 60.0,
        "r_in": 19.0,
        "r_out": 54.6,
        "fcu_zones": [
            ("V48_RAW", [(6.0, 38.0, 28.0, 72.0)], 3),
            ("PH_A",    [(26.0, 82.0, 48.0, 113.0)], 3),
            ("PH_B",    [(49.0, 82.0, 71.0, 114.0)], 3),
            ("PH_C",    [(72.0, 82.0, 94.0, 113.0)], 3),
            ("V48_BUS", [(4.0, 4.0, 116.0, 116.0)], 1),
        ],
        "via_targets": [
            ("V48_RAW", [(6.5, 38.5, 27.5, 71.5)], 24),
            ("PH_A",    [(26.5, 82.5, 47.5, 112.5)], 24),
            ("PH_B",    [(49.5, 82.5, 70.5, 113.5)], 30),
            ("PH_C",    [(72.5, 82.5, 93.5, 112.5)], 24),
            ("V48_BUS", [(5.0, 5.0, 115.0, 115.0)], 44),
            ("GND",     [(4.0, 4.0, 116.0, 116.0)], 60),
        ],
    },
}


def reinforce_board(board_name: str, pcb_path: Optional[pathlib.Path] = None) -> Dict:
    plan = BOARD_PLANS[board_name]
    if pcb_path is None:
        pcb_path = EDA_DIR / f"{board_name}.kicad_pcb"
    drc_path = pcb_path.with_name(f"{board_name}_drc.json")

    b = pcbnew.LoadBoard(str(pcb_path))
    nm = _net_map(b)

    # Idempotency: remove any existing non-rule F.Cu zones, save & reload (KiCad 10 SWIG safe)
    to_drop = [
        z for z in b.Zones()
        if (not z.GetIsRuleArea()) and ("F.Cu" in [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()])
    ]
    if to_drop:
        for z in to_drop:
            b.Delete(z)
        pcbnew.SaveBoard(str(pcb_path), b)
        b = pcbnew.LoadBoard(str(pcb_path))
        nm = _net_map(b)

    before_vias = _count_vias_by_net(b)

    # Add F.Cu solid 3 oz high-current copper pours & fill immediately
    for net, rects, prio in plan["fcu_zones"]:
        for (x0, y0, x1, y1) in rects:
            _add_fcu_zone(b, nm, net, x0, y0, x1, y1, priority=prio)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

    # Add collision-checked Ø0.35 / Ø0.70 mm stitching via arrays
    obs = ObstacleMap(
        b,
        is_annular=plan["is_annular"],
        cx=plan.get("cx", 60.0),
        cy=plan.get("cy", 60.0),
        r_in=plan.get("r_in", 19.0),
        r_out=plan.get("r_out", 54.6),
        w_mm=plan.get("w_mm", 176.0),
        h_mm=plan.get("h_mm", 100.0),
    )
    added_vias: List[Tuple[str, float, float, pcbnew.PCB_VIA]] = []
    for net, rects, tgt in plan["via_targets"]:
        _spray_vias_in_rect(b, nm, obs, net, rects, tgt, step=1.35, added_vias=added_vias)

    # Refill, save & keep 3 oz / 2 oz stackup metadata
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(pcb_path), b)
    _patch_stackup_3oz(pcb_path, plan["layers"])

    # Official KiCad 10 DRC loop — auto-prune any offending Ø0.70 mm stitching via (error OR unconnected)
    pruned_total = 0
    for attempt in range(5):
        subprocess.run(
            [KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(drc_path), str(pcb_path)],
            check=False,
            capture_output=True,
        )
        drc = json.loads(drc_path.read_text(encoding="utf-8"))
        errs = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
        uncs = drc.get("unconnected_items", [])
        if len(errs) == 0 and len(uncs) == 0:
            break
        if attempt == 4:
            print(f"  [WARN] {board_name}: {len(errs)} DRC errors, {len(uncs)} unconnected remain after pruning!")
            break
        b2 = pcbnew.LoadBoard(str(pcb_path))
        fcu_l = b2.GetLayerID("F.Cu")
        err_pts = []
        for e in errs + uncs:
            for it in e.get("items", []):
                pos = it.get("pos")
                if pos:
                    err_pts.append((float(pos["x"]), float(pos["y"])))
        removed_this_pass = 0
        for tr in list(b2.GetTracks()):
            if tr.Type() != pcbnew.PCB_VIA_T:
                continue
            if abs(pcbnew.ToMM(tr.GetWidth(fcu_l)) - VIA_SIZE_MM) > 0.02:
                continue
            p = tr.GetPosition()
            vx, vy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            if any(math.hypot(vx - ex, vy - ey) < 0.75 for ex, ey in err_pts):
                b2.Remove(tr)
                removed_this_pass += 1
        pruned_total += removed_this_pass
        print(f"  [{board_name}] pass {attempt+1}: {len(errs)} errs, {len(uncs)} unc -> pruned {removed_this_pass} stitching vias")
        pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
        pcbnew.SaveBoard(str(pcb_path), b2)
        _patch_stackup_3oz(pcb_path, plan["layers"])
        if removed_this_pass == 0:
            break

    # Sanitize DRC JSON home paths (SL-7)
    home_tok = str(pathlib.Path.home())
    d_txt = drc_path.read_text(encoding="utf-8")
    if home_tok in d_txt:
        d_txt = d_txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~")
        drc_path.write_text(d_txt, encoding="utf-8")

    b_final = pcbnew.LoadBoard(str(pcb_path))
    after_vias = _count_vias_by_net(b_final)
    drc_final = json.loads(drc_path.read_text(encoding="utf-8"))
    drc_err = len([v for v in drc_final.get("violations", []) if v.get("severity") == "error"])
    drc_unc = len(drc_final.get("unconnected_items", []))

    fcu_areas = {}
    for z in b_final.Zones():
        if z.GetIsRuleArea():
            continue
        lays = [b_final.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
        if "F.Cu" in lays:
            fcu_areas[z.GetNetname()] = round(fcu_areas.get(z.GetNetname(), 0.0) + z.GetFilledArea() / 1e12, 1)

    report_rows = []
    for net, _rects, tgt in plan["via_targets"]:
        nb = before_vias.get(net, 0)
        na = after_vias.get(net, 0)
        report_rows.append({
            "net": net,
            "vias_before": nb,
            "vias_after": na,
            "target": tgt,
            "amp_before_30c_a": _ipc2152_via_ampacity_30c(nb),
            "amp_after_30c_a": _ipc2152_via_ampacity_30c(na),
            "fcu_area_mm2": fcu_areas.get(net, 0.0),
        })

    print(f"\n=== {board_name} (DRC={drc_err}/{drc_unc}, pruned={pruned_total}) ===")
    for r in report_rows:
        print(
            f"  {r['net']:14s}: vias {r['vias_before']:2d} -> {r['vias_after']:2d} (tgt {r['target']:2d}) | "
            f"via I_max(dT=30C) {r['amp_before_30c_a']:5.1f}A -> {r['amp_after_30c_a']:5.1f}A | "
            f"F.Cu pour {r['fcu_area_mm2']:6.1f} mm2"
        )
    return {
        "board": board_name,
        "drc_errors": drc_err,
        "drc_unconnected": drc_unc,
        "pruned_vias": pruned_total,
        "rows": report_rows,
    }


def main() -> int:
    results = [reinforce_board(nm) for nm in ("titanstride_h48_bms_4l", "titanstride_h48_joint_6l", "titanstride_h48_hub_8l")]
    out_rep = EDA_DIR / "titanstride_h48_copper_reinforcement_report.json"
    out_rep.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    all_ok = all(r["drc_errors"] == 0 and r["drc_unconnected"] == 0 for r in results)
    print(f"\n[DONE] all_drc_zero={all_ok} -> {out_rep.relative_to(REPO_ROOT)}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
