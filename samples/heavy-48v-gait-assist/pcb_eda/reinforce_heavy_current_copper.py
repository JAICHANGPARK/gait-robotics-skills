#!/usr/bin/env python3
"""Reinforce TitanStride-H48 Rev 2.1 Heavy-Class 3 oz PCBs with:
  1. F.Cu high-current solid 3 oz copper pours (ISLAND_REMOVAL_MODE_ALWAYS)
  2. Dense collision-checked Ø0.35 / Ø0.70 mm stitching via arrays
  3. Safe B.Mask ENIG copper busbar solder-mask open windows (bms_4l: 5 windows, hub_8l: 2 windows)
  4. IEC 61000-4-2 Chassis Grounding & ESD Bleed Network on ALL 3 boards:
       - Isolate mounting hole H4 onto net CHASSIS_PE (breaks motor ground loops through frame)
       - Place R_PE_BLEED (1M_1206_HV) || C_PE_YCAP (1nF_2kV_1206) || D_PE_TVS (SMBJ58CA)
         connecting H4 (CHASSIS_PE) -> GND (In1.Cu solid plane)
  5. Automatic official KiCad 10 DRC (0/0), schematic sync, and ERC (0 errors)
  6. Preserves 3 oz outer (0.105 mm) / 2 oz inner (0.070 mm) stackup metadata.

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
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

import pcbnew

EDA_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = EDA_DIR.parents[2]
KICAD_APP = pathlib.Path.home() / "Applications/KiCad/KiCad.app"
KICAD_CLI = str(KICAD_APP / "Contents/MacOS/kicad-cli")
FP_ROOT = KICAD_APP / "Contents/SharedSupport/footprints"
SCH_GEN = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py")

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


def _get_or_create_net(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], name: str) -> pcbnew.NETINFO_ITEM:
    if name in nm:
        return nm[name]
    ni = pcbnew.NETINFO_ITEM(b, name)
    b.Add(ni)
    nm[name] = ni
    return ni


def _dist_pt_seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _ipc2152_via_ampacity_30c(n_vias: int, drill_mm: float = VIA_DRILL_MM, plating_um: float = 25.0) -> float:
    area_mm2 = math.pi * drill_mm * (plating_um / 1000.0)
    area_sqmil = area_mm2 / 6.4516e-4
    i_one = 0.024 * (30.0 ** 0.44) * (area_sqmil ** 0.725)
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
    def __init__(self, b: pcbnew.BOARD, is_annular: bool, cx: float = 60.0, cy: float = 60.0, r_in: float = 19.0, r_out: float = 54.6, w_mm: float = 176.0, h_mm: float = 100.0):
        self.is_annular = is_annular
        self.cx, self.cy, self.r_in, self.r_out = cx, cy, r_in, r_out
        self.w_mm, self.h_mm = w_mm, h_mm
        fcu_l = b.GetLayerID("F.Cu")
        self.pads: List[Tuple[str, float, float, float, float, int]] = []  # (net, x0, y0, x1, y1, layer)
        self.segs: List[Tuple[str, float, float, float, float, float, int]] = []
        self.vias: List[Tuple[str, float, float, float]] = []

        for fp in b.GetFootprints():
            fl = fp.GetLayer()
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                pl = -1 if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else fl
                self.pads.append((
                    pad.GetNetname(),
                    pcbnew.ToMM(bb.GetLeft()),
                    pcbnew.ToMM(bb.GetTop()),
                    pcbnew.ToMM(bb.GetRight()),
                    pcbnew.ToMM(bb.GetBottom()),
                    pl,
                ))
        for tr in b.GetTracks():
            nn = tr.GetNetname()
            if tr.Type() == pcbnew.PCB_VIA_T:
                p = tr.GetPosition()
                self.vias.append((nn, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(tr.GetWidth(fcu_l)) * 0.5))
            else:
                s, e = tr.GetStart(), tr.GetEnd()
                self.segs.append((
                    nn,
                    pcbnew.ToMM(s.x), pcbnew.ToMM(s.y),
                    pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                    pcbnew.ToMM(tr.GetWidth()) * 0.5,
                    tr.GetLayer(),
                ))

    def can_place_via(self, net: str, x: float, y: float, other_clr: float = 0.34, pad_same_gap: float = 0.25, via_pitch: float = 1.05) -> bool:
        if self.is_annular:
            r = math.hypot(x - self.cx, y - self.cy)
            if r < self.r_in or r > self.r_out:
                return False
        else:
            if x < 2.2 or x > self.w_mm - 2.2 or y < 2.2 or y > self.h_mm - 2.2:
                return False

        for pnet, x0, y0, x1, y1, _pl in self.pads:
            gap = (VIA_R + other_clr + 0.12) if pnet != net else (VIA_R + pad_same_gap)
            if (x0 - gap) <= x <= (x1 + gap) and (y0 - gap) <= y <= (y1 + gap):
                return False

        for snet, x1, y1, x2, y2, hw, _sl in self.segs:
            if snet == net:
                continue
            if _dist_pt_seg(x, y, x1, y1, x2, y2) < (hw + VIA_R + other_clr):
                return False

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
) -> int:
    if net not in nm:
        return 0
    have = _count_vias_by_net(b).get(net, 0)
    added = 0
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
                        added += 1
                    x += cur_step
                y += cur_step
    return added


def _add_track(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], net: str, layer_name: str, x1: float, y1: float, x2: float, y2: float, w_mm: float = 0.40) -> None:
    if math.hypot(x2 - x1, y2 - y1) < 0.05:
        return
    tr = pcbnew.PCB_TRACK(b)
    tr.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    tr.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    tr.SetWidth(mm(w_mm))
    tr.SetLayer(b.GetLayerID(layer_name))
    tr.SetNet(nm[net])
    b.Add(tr)


def _add_single_via(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], net: str, x: float, y: float) -> None:
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(VIA_SIZE_MM))
    v.SetDrill(mm(VIA_DRILL_MM))
    v.SetLayerPair(b.GetLayerID("F.Cu"), b.GetLayerID("B.Cu"))
    v.SetNet(nm[net])
    b.Add(v)


def _place_esd_fp(
    b: pcbnew.BOARD,
    nm: Dict[str, pcbnew.NETINFO_ITEM],
    pretty_dir: str,
    fp_name: str,
    ref: str,
    val: str,
    x_mm: float,
    y_mm: float,
    pad1_net: str,
    pad2_net: str,
    back_side: bool = False,
) -> pcbnew.FOOTPRINT:
    fp = pcbnew.FootprintLoad(str(FP_ROOT / pretty_dir), fp_name)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.Value().SetVisible(False)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    fp.Reference().SetTextThickness(mm(0.14))
    fp.SetPosition(pcbnew.VECTOR2I(mm(x_mm), mm(y_mm)))
    b.Add(fp)
    if back_side:
        # KiCad 10 SWIG safety: add to board BEFORE Flip()
        fp.Flip(fp.GetPosition(), False)
    for pad in fp.Pads():
        pnum = str(pad.GetNumber())
        if pnum == "1":
            pad.SetNet(_get_or_create_net(b, nm, pad1_net))
        elif pnum == "2":
            pad.SetNet(_get_or_create_net(b, nm, pad2_net))
    return fp


def _install_chassis_pe_esd_network(
    b: pcbnew.BOARD,
    nm: Dict[str, pcbnew.NETINFO_ITEM],
    plan: Dict,
) -> Dict:
    """Isolate H4 -> CHASSIS_PE and place/route R_PE_BLEED || C_PE_YCAP || D_PE_TVS -> GND."""
    pe_net = _get_or_create_net(b, nm, "CHASSIS_PE")
    gnd_net = _get_or_create_net(b, nm, "GND")
    h4 = b.FindFootprintByReference("H4")
    hx = pcbnew.ToMM(h4.GetPosition().x)
    hy = pcbnew.ToMM(h4.GetPosition().y)
    for pad in h4.Pads():
        pad.SetNet(pe_net)

    side = plan["esd_side"]  # "F.Cu" or "B.Cu"
    back_side = (side == "B.Cu")
    lid = b.GetLayerID(side)

    # Check ALL footprints on target side + ALL PTH pads + ALL vias + target-side tracks
    fp_bbs = []
    for fp in b.GetFootprints():
        is_side = (fp.GetLayer() == lid or fp.GetReference().startswith("H"))
        if is_side:
            bb = fp.GetBoundingBox(False, False)
            fp_bbs.append((
                pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()),
            ))
        for pd in fp.Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                bb = pd.GetBoundingBox()
                fp_bbs.append((
                    pcbnew.ToMM(bb.GetLeft()) - 0.6, pcbnew.ToMM(bb.GetTop()) - 0.6,
                    pcbnew.ToMM(bb.GetRight()) + 0.6, pcbnew.ToMM(bb.GetBottom()) + 0.6,
                ))
    fcu_l = b.GetLayerID("F.Cu")
    for tr in b.GetTracks():
        if tr.Type() == pcbnew.PCB_VIA_T:
            # Skip our own Ø0.70 mm stitching vias — we can clear any inside the chosen cluster box
            if abs(pcbnew.ToMM(tr.GetWidth(fcu_l)) - VIA_SIZE_MM) < 0.02:
                continue
            p = tr.GetPosition()
            vx, vy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            vr = pcbnew.ToMM(tr.GetWidth(fcu_l)) * 0.5 + 0.65
            fp_bbs.append((vx - vr, vy - vr, vx + vr, vy + vr))
    side_segs = []
    for tr in b.GetTracks():
        if tr.Type() == pcbnew.PCB_VIA_T or tr.GetLayer() != lid:
            continue
        s, e = tr.GetStart(), tr.GetEnd()
        side_segs.append((pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y), pcbnew.ToMM(tr.GetWidth()) * 0.5))

    best = None
    for dy in range(-38, 39, 2):
        for dx in range(-38, 39, 2):
            cx, cy = hx + dx, hy + dy
            # Vertical stack bounding box + GND via stub margin
            x0, y0, x1, y1 = cx - 4.8, cy - 5.4, cx + 4.8, cy + 5.4
            if plan["is_annular"]:
                if not all(19.5 <= math.hypot(xx - plan["cx"], yy - plan["cy"]) <= 53.5 for xx in (x0, x1) for yy in (y0, y1)):
                    continue
            else:
                if x0 < 2.8 or x1 > plan["w_mm"] - 2.8 or y0 < 2.8 or y1 > plan["h_mm"] - 2.8:
                    continue
            if any(not (x1 + 0.8 < lx or x0 - 0.8 > rx or y1 + 0.8 < ty or y0 - 0.8 > by) for lx, ty, rx, by in fp_bbs):
                continue
            # Also require no existing foreign tracks crossing the cluster
            hit_tr = False
            for sx1, sy1, sx2, sy2, hw in side_segs:
                if any(_dist_pt_seg(px, py, sx1, sy1, sx2, sy2) < hw + 0.6 for px in (cx - 3.5, cx, cx + 3.5) for py in (cy - 4.5, cy, cy + 4.5)):
                    hit_tr = True
                    break
            if hit_tr:
                continue
            # Score: closest to H4 while keeping a clean corridor
            d = math.hypot(dx, dy)
            if best is None or d < best[0]:
                best = (d, cx, cy)
    if best is None:
        raise RuntimeError(f"Could not find open {side} cluster near H4=({hx},{hy}) for CHASSIS_PE ESD bleed!")
    _dist, cx, cy = best
    # Clear any pre-existing Ø0.70 mm stitching vias inside the chosen ESD cluster box
    for tr in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]:
        if abs(pcbnew.ToMM(tr.GetWidth(fcu_l)) - VIA_SIZE_MM) < 0.02:
            p = tr.GetPosition()
            vx, vy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            if (cx - 5.5) <= vx <= (cx + 5.5) and (cy - 6.0) <= vy <= (cy + 6.0):
                b.Delete(tr)

    # Place vertical parallel stack: R_PE_BLEED (top), C_PE_YCAP (mid), D_PE_TVS (bot)
    fp_r = _place_esd_fp(b, nm, "Resistor_SMD.pretty", "R_1206_3216Metric", "R_PE_BLEED", "1M_1206_HV", cx, cy - 3.5, "CHASSIS_PE", "GND", back_side=back_side)
    fp_c = _place_esd_fp(b, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric", "C_PE_YCAP", "1nF_2kV_1206", cx, cy - 0.8, "CHASSIS_PE", "GND", back_side=back_side)
    fp_d = _place_esd_fp(b, nm, "Diode_SMD.pretty", "D_SMB", "D_PE_TVS", "SMBJ58CA", cx, cy + 3.0, "CHASSIS_PE", "GND", back_side=back_side)

    def _pad_xy(fp: pcbnew.FOOTPRINT, num: str) -> Tuple[float, float]:
        for pd in fp.Pads():
            if str(pd.GetNumber()) == num:
                pos = pd.GetPosition()
                return (pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y))
        raise KeyError(num)

    # Connect CHASSIS_PE rail (pad 1 of R, C, D) in a clean vertical bus + Manhattan leg to H4
    r1x, r1y = _pad_xy(fp_r, "1")
    c1x, c1y = _pad_xy(fp_c, "1")
    d1x, d1y = _pad_xy(fp_d, "1")
    r2x, r2y = _pad_xy(fp_r, "2")
    c2x, c2y = _pad_xy(fp_c, "2")
    d2x, d2y = _pad_xy(fp_d, "2")

    sgn_pe = -1.0 if r1x < r2x else 1.0
    bus_pe_x = r1x + sgn_pe * 1.4 if abs(r1x - d1x) > 0.2 else r1x
    if abs(bus_pe_x - d1x) > 0.05:
        _add_track(b, nm, "CHASSIS_PE", side, r1x, r1y, bus_pe_x, r1y, 0.45)
        _add_track(b, nm, "CHASSIS_PE", side, c1x, c1y, bus_pe_x, c1y, 0.45)
        _add_track(b, nm, "CHASSIS_PE", side, d1x, d1y, bus_pe_x, d1y, 0.45)
        _add_track(b, nm, "CHASSIS_PE", side, bus_pe_x, r1y, bus_pe_x, d1y, 0.45)
    else:
        _add_track(b, nm, "CHASSIS_PE", side, r1x, r1y, d1x, d1y, 0.45)
    # Connect GND rail (pad 2 of R, C, D) + 3 stitching vias straight into solid In1.Cu GND plane
    sgn_g = -sgn_pe
    bus_g_x = r2x + sgn_g * 1.4 if abs(r2x - d2x) > 0.2 else r2x
    _add_track(b, nm, "GND", side, r2x, r2y, bus_g_x, r2y, 0.45)
    _add_track(b, nm, "GND", side, c2x, c2y, bus_g_x, c2y, 0.45)
    _add_track(b, nm, "GND", side, d2x, d2y, bus_g_x, d2y, 0.45)
    _add_track(b, nm, "GND", side, bus_g_x, r2y, bus_g_x, d2y, 0.45)
    gnd_segs_added = [
        (r2x, r2y, bus_g_x, r2y, 0.225),
        (c2x, c2y, bus_g_x, c2y, 0.225),
        (d2x, d2y, bus_g_x, d2y, 0.225),
        (bus_g_x, r2y, bus_g_x, d2y, 0.225),
    ]
    for vy in (r2y, c2y, d2y):
        vx = bus_g_x + sgn_g * 1.25
        _add_track(b, nm, "GND", side, bus_g_x, vy, vx, vy, 0.45)
        gnd_segs_added.append((bus_g_x, vy, vx, vy, 0.225))
        _add_single_via(b, nm, "GND", vx, vy)

    # Connect CHASSIS_PE bus to H4 pad — try direct L-route, fallback to 1.0mm A* BFS avoiding ALL foreign + own GND
    side_segs_all = side_segs + gnd_segs_added

    def _seg_clear(ax: float, ay: float, bx: float, by: float) -> bool:
        for sx1, sy1, sx2, sy2, hw in side_segs_all:
            steps = max(2, int(math.hypot(bx - ax, by - ay) / 0.5))
            for k in range(steps + 1):
                t = k / steps
                px, py = ax + t * (bx - ax), ay + t * (by - ay)
                if _dist_pt_seg(px, py, sx1, sy1, sx2, sy2) < (hw + 0.50):
                    return False
        return True

    if _seg_clear(bus_pe_x, c1y, hx, c1y) and _seg_clear(hx, c1y, hx, hy):
        _add_track(b, nm, "CHASSIS_PE", side, bus_pe_x, c1y, hx, c1y, 0.50)
        _add_track(b, nm, "CHASSIS_PE", side, hx, c1y, hx, hy, 0.50)
    else:
        import heapq
        obs_pads = []
        for fp in b.GetFootprints():
            ref_u = fp.GetReference()
            if ref_u == "H4":
                continue
            for pd in fp.Pads():
                if ref_u in ("R_PE_BLEED", "C_PE_YCAP", "D_PE_TVS") and str(pd.GetNumber()) == "1":
                    continue
                if pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or fp.GetLayer() == lid:
                    bb = pd.GetBoundingBox()
                    obs_pads.append((pcbnew.ToMM(bb.GetLeft()) - 0.55, pcbnew.ToMM(bb.GetTop()) - 0.55, pcbnew.ToMM(bb.GetRight()) + 0.55, pcbnew.ToMM(bb.GetBottom()) + 0.55))
        obs_vias = []
        for tr in b.GetTracks():
            if tr.Type() == pcbnew.PCB_VIA_T:
                p = tr.GetPosition()
                vr = pcbnew.ToMM(tr.GetWidth(fcu_l)) * 0.5 + 0.55
                obs_vias.append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), vr))
        grid = 1.0
        sx, sy = round(bus_pe_x / grid), round(c1y / grid)
        gx, gy = round(hx / grid), round(hy / grid)

        def _ok_cell(ix: int, iy: int) -> bool:
            if (ix, iy) in ((sx, sy), (gx, gy)):
                return True
            px, py = ix * grid, iy * grid
            if plan["is_annular"]:
                r = math.hypot(px - plan["cx"], py - plan["cy"])
                if r < 19.2 or r > 54.0:
                    return False
            elif px < 2.0 or px > plan["w_mm"] - 2.0 or py < 2.0 or py > plan["h_mm"] - 2.0:
                return False
            if any(lx <= px <= rx and ty <= py <= by for lx, ty, rx, by in obs_pads):
                return False
            if any(math.hypot(px - vx, py - vy) < vr for vx, vy, vr in obs_vias):
                return False
            if any(_dist_pt_seg(px, py, s1x, s1y, s2x, s2y) < hw + 0.55 for s1x, s1y, s2x, s2y, hw in side_segs_all):
                return False
            return True

        pq = [(abs(gx - sx) + abs(gy - sy), 0, sx, sy)]
        prev = {(sx, sy): None}
        found = False
        while pq:
            _f, g, ix, iy = heapq.heappop(pq)
            if (ix, iy) == (gx, gy):
                found = True
                break
            if g > 120:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = ix + dx, iy + dy
                if (nx, ny) not in prev and _ok_cell(nx, ny):
                    prev[(nx, ny)] = (ix, iy)
                    heapq.heappush(pq, (g + 1 + abs(gx - nx) + abs(gy - ny), g + 1, nx, ny))
        if not found:
            raise RuntimeError(f"A* could not route CHASSIS_PE from ({bus_pe_x:.1f},{c1y:.1f}) to H4=({hx:.1f},{hy:.1f})")
        pts = []
        cur = (gx, gy)
        while cur is not None:
            pts.append(cur)
            cur = prev[cur]
        pts.reverse()
        real_pts = [(bus_pe_x, c1y)] + [(ix * grid, iy * grid) for ix, iy in pts[1:-1]] + [(hx, hy)]
        for p1, p2 in zip(real_pts, real_pts[1:]):
            _add_track(b, nm, "CHASSIS_PE", side, p1[0], p1[1], p2[0], p2[1], 0.38)

    return {"h4_xy": [round(hx, 2), round(hy, 2)], "cluster_xy": [round(cx, 2), round(cy, 2)], "side": side}


def _find_safe_bmask_window(
    b: pcbnew.BOARD,
    target_net: str,
    zone_bbox: Tuple[float, float, float, float],
    foreign_segs: List[Tuple[float, float, float, float, float]],
    foreign_pads: List[Tuple[float, float, float, float]],
    foreign_vias: List[Tuple[float, float, float]],
    h4_xy: Tuple[float, float],
    min_w: float = 12.0,
    min_h: float = 4.5,
    clr: float = 0.95,
) -> Optional[Tuple[float, float, float, float]]:
    """Find largest clean obstacle-free horizontal or vertical rectangle strictly inside B.Cu zone."""
    x0, y0, x1, y1 = zone_bbox
    x0 += 1.5; y0 += 1.5; x1 -= 1.5; y1 -= 1.5
    if x1 - x0 < 5.0 or y1 - y0 < 5.0:
        return None
    step = 1.0
    nx = int((x1 - x0) / step)
    ny = int((y1 - y0) / step)
    # Build occupancy grid (True = free)
    free = [[True] * nx for _ in range(ny)]
    for iy in range(ny):
        py = y0 + (iy + 0.5) * step
        for ix in range(nx):
            px = x0 + (ix + 0.5) * step
            # Stay clear of H4 CHASSIS_PE mounting hole
            if math.hypot(px - h4_xy[0], py - h4_xy[1]) < 4.5:
                free[iy][ix] = False
                continue
            ok = True
            for lx, ty, rx, by in foreign_pads:
                if (lx - clr) <= px <= (rx + clr) and (ty - clr) <= py <= (by + clr):
                    ok = False; break
            if ok:
                for vx, vy, vr in foreign_vias:
                    if math.hypot(px - vx, py - vy) < (vr + clr):
                        ok = False; break
            if ok:
                for sx1, sy1, sx2, sy2, hw in foreign_segs:
                    if _dist_pt_seg(px, py, sx1, sy1, sx2, sy2) < (hw + clr):
                        ok = False; break
            free[iy][ix] = ok

    # Largest rectangle in binary matrix (histogram stack)
    best_area = 0.0
    best_rect = None
    heights = [0] * nx
    for iy in range(ny):
        for ix in range(nx):
            heights[ix] = heights[ix] + 1 if free[iy][ix] else 0
        # Evaluate target strip heights (cap strip width/height nicely for clean copper busbar appearance)
        stack: List[Tuple[int, int]] = []
        for ix in range(nx + 1):
            cur_h = heights[ix] if ix < nx else 0
            start = ix
            while stack and stack[-1][1] > cur_h:
                s_idx, s_h = stack.pop()
                rw = (ix - s_idx) * step
                rh = s_h * step
                if (rw >= min_w and rh >= min_h) or (rh >= min_w and rw >= min_h):
                    # Cap thickness nicely to look like a real busbar pad strip (max 8 mm wide, 38 mm long)
                    rx0 = x0 + s_idx * step
                    ry0 = y0 + (iy + 1 - s_h) * step
                    rx1 = rx0 + rw
                    ry1 = ry0 + rh
                    area = rw * rh
                    if area > best_area:
                        best_area = area
                        if rw >= rh:
                            strip_h = min(rh, 7.0)
                            cy_m = 0.5 * (ry0 + ry1)
                            strip_w = min(rw, 40.0)
                            cx_m = 0.5 * (rx0 + rx1)
                            best_rect = (round(cx_m - strip_w / 2, 1), round(cy_m - strip_h / 2, 1), round(cx_m + strip_w / 2, 1), round(cy_m + strip_h / 2, 1))
                        else:
                            strip_w = min(rw, 7.0)
                            cx_m = 0.5 * (rx0 + rx1)
                            strip_h = min(rh, 36.0)
                            cy_m = 0.5 * (ry0 + ry1)
                            best_rect = (round(cx_m - strip_w / 2, 1), round(cy_m - strip_h / 2, 1), round(cx_m + strip_w / 2, 1), round(cy_m + strip_h / 2, 1))
                start = s_idx
            stack.append((start, cur_h))
    return best_rect


def _add_bmask_busbar_windows(b: pcbnew.BOARD, window_nets: Sequence[str], h4_xy: Tuple[float, float]) -> List[Dict]:
    if not window_nets:
        return []
    bcu = b.GetLayerID("B.Cu")
    fcu = b.GetLayerID("F.Cu")
    bmask = b.GetLayerID("B.Mask")

    # Collect zones on B.Cu
    bzones: Dict[str, Tuple[float, float, float, float]] = {}
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        lays = [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
        if "B.Cu" in lays:
            nn = z.GetNetname()
            bb = z.Outline().BBox()
            rect = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
            if nn not in bzones or ((rect[2] - rect[0]) * (rect[3] - rect[1]) > (bzones[nn][2] - bzones[nn][0]) * (bzones[nn][3] - bzones[nn][1])):
                bzones[nn] = rect

    added = []
    for nn in window_nets:
        if nn not in bzones:
            continue
        # For GND, search bottom-left/mid region clear of other high-current priority=2 zones
        f_segs = []
        for tr in b.GetTracks():
            if tr.Type() == pcbnew.PCB_VIA_T:
                continue
            if tr.GetLayer() == bcu and tr.GetNetname() != nn:
                s, e = tr.GetStart(), tr.GetEnd()
                f_segs.append((pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y), pcbnew.ToMM(tr.GetWidth()) * 0.5))
        f_pads = []
        for fp in b.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetname() == nn:
                    continue
                if pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or fp.GetLayer() == bcu:
                    bb = pd.GetBoundingBox()
                    f_pads.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
        f_vias = []
        for tr in b.GetTracks():
            if tr.Type() == pcbnew.PCB_VIA_T and tr.GetNetname() != nn:
                p = tr.GetPosition()
                f_vias.append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(tr.GetWidth(fcu)) * 0.5))

        search_box = bzones[nn]
        if nn == "GND":
            # Restrict GND window outside all priority=2 B.Cu zones
            for z2 in b.Zones():
                if z2.GetIsRuleArea():
                    continue
                lays = [b.GetLayerName(l) for l in z2.GetLayerSet().CuStack()]
                if "B.Cu" in lays and z2.GetNetname() != "GND":
                    bb = z2.Outline().BBox()
                    f_pads.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))

        win = _find_safe_bmask_window(b, nn, search_box, f_segs, f_pads, f_vias, h4_xy)
        if win:
            wx0, wy0, wx1, wy1 = win
            rect = pcbnew.PCB_SHAPE(b)
            rect.SetShape(pcbnew.SHAPE_T_RECT)
            rect.SetLayer(bmask)
            rect.SetStart(pcbnew.VECTOR2I(mm(wx0), mm(wy0)))
            rect.SetEnd(pcbnew.VECTOR2I(mm(wx1), mm(wy1)))
            rect.SetWidth(mm(0.0))
            rect.SetFilled(True)
            b.Add(rect)
            added.append({"net": nn, "rect_mm": [wx0, wy0, wx1, wy1], "size_mm": [round(wx1 - wx0, 1), round(wy1 - wy0, 1)]})
    return added


BOARD_PLANS: Dict[str, Dict] = {
    "titanstride_h48_bms_4l": {
        "layers": 4,
        "is_annular": False,
        "w_mm": 176.0,
        "h_mm": 100.0,
        "esd_side": "F.Cu",
        "bmask_busbar_nets": ["CELL_48V", "SHUNT_P", "V48_OUT", "FET_MID", "GND"],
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
        "esd_side": "F.Cu",
        "bmask_busbar_nets": ["V48_RAW", "GND"],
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
        "esd_side": "B.Cu",
        "bmask_busbar_nets": [],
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
    sch_path = pcb_path.with_name(f"{board_name}.kicad_sch")
    erc_path = pcb_path.with_name(f"{board_name}_erc.json")

    b = pcbnew.LoadBoard(str(pcb_path))

    # Idempotency cleanup: remove previously added F.Cu zones, B.Mask shapes, ESD footprints, CHASSIS_PE tracks
    bmask_l = b.GetLayerID("B.Mask")
    dirty = False
    for z in [z for z in b.Zones() if (not z.GetIsRuleArea()) and ("F.Cu" in [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()])]:
        b.Delete(z)
        dirty = True
    for dr in [d for d in b.GetDrawings() if d.GetLayer() == bmask_l]:
        b.Delete(dr)
        dirty = True
    for rref in ("R_PE_BLEED", "C_PE_YCAP", "D_PE_TVS"):
        fp = b.FindFootprintByReference(rref)
        if fp:
            b.Delete(fp)
            dirty = True
    for tr in [t for t in b.GetTracks() if t.GetNetname() == "CHASSIS_PE"]:
        b.Delete(tr)
        dirty = True
    if dirty:
        pcbnew.SaveBoard(str(pcb_path), b)
        b = pcbnew.LoadBoard(str(pcb_path))

    nm = _net_map(b)
    before_vias = _count_vias_by_net(b)

    # 1. Install CHASSIS_PE isolation on H4 + R_PE_BLEED || C_PE_YCAP || D_PE_TVS -> GND
    esd_info = _install_chassis_pe_esd_network(b, nm, plan)
    h4_xy = tuple(esd_info["h4_xy"])

    # 2. Add F.Cu solid 3 oz high-current copper pours & fill
    for net, rects, prio in plan["fcu_zones"]:
        for (x0, y0, x1, y1) in rects:
            _add_fcu_zone(b, nm, net, x0, y0, x1, y1, priority=prio)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

    # 3. Add collision-checked Ø0.35 / Ø0.70 mm stitching via arrays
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
    for net, rects, tgt in plan["via_targets"]:
        _spray_vias_in_rect(b, nm, obs, net, rects, tgt, step=1.35)

    # 4. Add safe B.Mask ENIG copper busbar solder-mask open windows
    busbar_wins = _add_bmask_busbar_windows(b, plan["bmask_busbar_nets"], h4_xy)

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(pcb_path), b)
    _patch_stackup_3oz(pcb_path, plan["layers"])

    # 5. Official KiCad 10 DRC loop — auto-prune any offending Ø0.70 mm stitching via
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
            print(f"  [WARN] {board_name}: {len(errs)} DRC errors, {len(uncs)} unconnected!")
            for e in errs[:6]:
                print("    ERR:", e.get("type"), e.get("description"), [it.get("pos") for it in e.get("items", [])])
            for u in uncs[:6]:
                print("    UNC:", u.get("description"), [it.get("pos") for it in u.get("items", [])])
            break
        b2 = pcbnew.LoadBoard(str(pcb_path))
        fcu_l = b2.GetLayerID("F.Cu")
        err_pts = []
        for e in errs + uncs:
            for it in e.get("items", []):
                pos = it.get("pos")
                if pos:
                    err_pts.append((float(pos["x"]), float(pos["y"])))
        removed = 0
        for tr in list(b2.GetTracks()):
            if tr.Type() != pcbnew.PCB_VIA_T:
                continue
            if abs(pcbnew.ToMM(tr.GetWidth(fcu_l)) - VIA_SIZE_MM) > 0.02:
                continue
            p = tr.GetPosition()
            vx, vy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            if any(math.hypot(vx - ex, vy - ey) < 0.75 for ex, ey in err_pts):
                b2.Delete(tr)
                removed += 1
        pruned_total += removed
        pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
        pcbnew.SaveBoard(str(pcb_path), b2)
        _patch_stackup_3oz(pcb_path, plan["layers"])
        if removed == 0:
            break

    # 6. Regenerate synchronized 15-zone schematic + official KiCad 10 ERC
    py_bin = str(pathlib.Path.home() / ".venvs/myosuite/bin/python")
    if not pathlib.Path(py_bin).exists():
        py_bin = "python3"
    subprocess.run([py_bin, SCH_GEN, "--pcb", str(pcb_path), "--out-sch", str(sch_path)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([KICAD_CLI, "sch", "erc", "--severity-error", "--format", "json", "--output", str(erc_path), str(sch_path)], check=False, capture_output=True)

    # Sanitize home paths (SL-7)
    home_tok = str(pathlib.Path.home())
    for jp in (drc_path, erc_path):
        txt = jp.read_text(encoding="utf-8")
        if home_tok in txt:
            jp.write_text(txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~"), encoding="utf-8")

    b_final = pcbnew.LoadBoard(str(pcb_path))
    after_vias = _count_vias_by_net(b_final)
    drc_f = json.loads(drc_path.read_text(encoding="utf-8"))
    erc_f = json.loads(erc_path.read_text(encoding="utf-8"))
    drc_err = len([v for v in drc_f.get("violations", []) if v.get("severity") == "error"])
    drc_unc = len(drc_f.get("unconnected_items", []))
    erc_err = sum(len([v for v in s.get("violations", []) if v.get("severity") == "error"]) for s in erc_f.get("sheets", []))

    fcu_areas = {}
    for z in b_final.Zones():
        if z.GetIsRuleArea():
            continue
        lays = [b_final.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
        if "F.Cu" in lays:
            fcu_areas[z.GetNetname()] = round(fcu_areas.get(z.GetNetname(), 0.0) + z.GetFilledArea() / 1e12, 1)

    rows = []
    for net, _rects, tgt in plan["via_targets"]:
        nb, na = before_vias.get(net, 0), after_vias.get(net, 0)
        rows.append({
            "net": net, "vias_before": nb, "vias_after": na, "target": tgt,
            "amp_before_30c_a": _ipc2152_via_ampacity_30c(nb),
            "amp_after_30c_a": _ipc2152_via_ampacity_30c(na),
            "fcu_area_mm2": fcu_areas.get(net, 0.0),
        })

    print(f"\n=== {board_name} (DRC={drc_err}/{drc_unc}, ERC={erc_err}, pruned={pruned_total}) ===")
    print(f"  CHASSIS_PE ESD cluster ({esd_info['side']}): H4={esd_info['h4_xy']} -> {esd_info['cluster_xy']}")
    print(f"  B.Mask busbar windows ({len(busbar_wins)}): {[(w['net'], w['size_mm']) for w in busbar_wins]}")
    for r in rows:
        print(f"  {r['net']:14s}: vias {r['vias_before']:2d} -> {r['vias_after']:2d} | {r['amp_after_30c_a']:5.1f}A | F.Cu={r['fcu_area_mm2']:6.1f} mm2")
    return {
        "board": board_name,
        "drc_errors": drc_err,
        "drc_unconnected": drc_unc,
        "erc_errors": erc_err,
        "pruned_vias": pruned_total,
        "chassis_pe_esd": esd_info,
        "bmask_busbar_windows": busbar_wins,
        "rows": rows,
    }


def main() -> int:
    results = [reinforce_board(nm) for nm in ("titanstride_h48_bms_4l", "titanstride_h48_joint_6l", "titanstride_h48_hub_8l")]
    out_rep = EDA_DIR / "titanstride_h48_copper_reinforcement_report.json"
    out_rep.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok = all(r["drc_errors"] == 0 and r["drc_unconnected"] == 0 and r["erc_errors"] == 0 for r in results)
    print(f"\n[DONE] all_ok={ok} -> {out_rep.relative_to(REPO_ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
