#!/usr/bin/env python3
"""Upgrade DC-Link Hybrid Polymer bulk capacitors, per-phase 1210 100V MLCCs,
backside B.Mask DNP 1210 escape-hatch windows, and unidirectional SMDJ58A TVS
reverse-polarity protection on:
  1. samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb
  2. samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb

Runs with KiCad 10 bundled Python:
  ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    samples/heavy-48v-gait-assist/pcb_eda/upgrade_joint_dclink_and_tvs.py
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import subprocess
from typing import Dict, List, Optional, Sequence, Tuple

import pcbnew

EDA_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = EDA_DIR.parents[2]
KICAD_APP = pathlib.Path.home() / "Applications/KiCad/KiCad.app"
KICAD_CLI = str(KICAD_APP / "Contents/MacOS/kicad-cli")
FP_CAP_DIR = str(KICAD_APP / "Contents/SharedSupport/footprints/Capacitor_SMD.pretty")
SCH_GEN = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py")
AUDITOR = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py")
PACKAGER = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/pcba_manufacturing_release_packager.py")

VIA_SIZE_MM = 0.70
VIA_DRILL_MM = 0.35


def mm(v: float) -> int:
    return pcbnew.FromMM(float(v))


def _net_map(b: pcbnew.BOARD) -> Dict[str, pcbnew.NETINFO_ITEM]:
    return {str(ni.GetNetname()): ni for _c, ni in b.GetNetsByNetcode().items() if ni.GetNetname()}


def _patch_stackup_3oz(pcb_path: pathlib.Path, n_layers: int = 6) -> None:
    txt = pcb_path.read_text(encoding="utf-8")
    txt = re.sub(r'(\(layer\s+"F\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))', r'\g<1>0.105\2', txt)
    txt = re.sub(r'(\(layer\s+"B\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))', r'\g<1>0.105\2', txt)
    for i in range(1, n_layers - 1):
        txt = re.sub(rf'(\(layer\s+"In{i}\.Cu"\s+\(type\s+"copper"\)\s+\(thickness\s+)[0-9.]+(\))', r'\g<1>0.070\2', txt)
    pcb_path.write_text(txt, encoding="utf-8")


def _dist_pt_seg(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _dist_pt_box(px: float, py: float, x0: float, y0: float, x1: float, y1: float) -> float:
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def _seg_intersects_box(x1: float, y1: float, x2: float, y2: float, bx0: float, by0: float, bx1: float, by1: float) -> bool:
    """Exact check whether segment (x1,y1)-(x2,y2) intersects closed AABB [bx0,bx1]x[by0,by1]."""
    # Liang-Barsky clipping
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - bx0), (dx, bx1 - x1), (-dy, y1 - by0), (dy, by1 - y1)):
        if abs(p) < 1e-12:
            if q < 0.0:
                return False
        else:
            r = q / p
            if p < 0.0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 <= t1


def _collect_obstacles(b: pcbnew.BOARD):
    bcu = b.GetLayerID("B.Cu")
    fcu = b.GetLayerID("F.Cu")
    b_boxes = []
    bcu_segs = []
    bcu_pads = []
    via_pads = []
    via_segs = []
    via_pts = []
    for fp in b.GetFootprints():
        fl = fp.GetLayer()
        is_b = (fl == bcu)
        if is_b:
            bb = fp.GetBoundingBox()
            b_boxes.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
        for pd in fp.Pads():
            pbb = pd.GetBoundingBox()
            px0, py0, px1, py1 = pcbnew.ToMM(pbb.GetLeft()), pcbnew.ToMM(pbb.GetTop()), pcbnew.ToMM(pbb.GetRight()), pcbnew.ToMM(pbb.GetBottom())
            is_pth = (pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)
            if is_pth and not is_b:
                b_boxes.append((px0, py0, px1, py1))
            nn = pd.GetNetname()
            if is_b or is_pth or pd.IsOnLayer(bcu):
                bcu_pads.append((nn, px0, py0, px1, py1))
            via_pads.append((nn, px0, py0, px1, py1))
    for tr in b.GetTracks():
        nn = tr.GetNetname()
        if tr.Type() == pcbnew.PCB_VIA_T:
            p = tr.GetPosition()
            via_pts.append((nn, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(tr.GetWidth(fcu)) * 0.5))
        else:
            s, e = tr.GetStart(), tr.GetEnd()
            seg = (nn, pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y), pcbnew.ToMM(tr.GetWidth()) * 0.5)
            via_segs.append(seg)
            if tr.GetLayer() == bcu:
                bcu_segs.append(seg)
    return b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts


def _can_place_box_bcu(
    x: float, y: float, half_w: float, half_h: float,
    cx: float, cy: float, r_in: float, r_out: float,
    b_boxes: List, bcu_segs: List, via_pts: List,
    clr: float = 0.8,
) -> bool:
    for dx in (-half_w, 0.0, half_w):
        for dy in (-half_h, 0.0, half_h):
            r = math.hypot((x + dx) - cx, (y + dy) - cy)
            if r < r_in + 0.8 or r > r_out - 0.8:
                return False
    bx0, by0, bx1, by1 = x - half_w - clr, y - half_h - clr, x + half_w + clr, y + half_h + clr
    for ox0, oy0, ox1, oy1 in b_boxes:
        if bx0 < ox1 and bx1 > ox0 and by0 < oy1 and by1 > oy0:
            return False
    sx0, sy0, sx1, sy1 = x - half_w - 0.55, y - half_h - 0.55, x + half_w + 0.55, y + half_h + 0.55
    for _sn, x1, y1, x2, y2, hw in bcu_segs:
        if _seg_intersects_box(x1, y1, x2, y2, sx0 - hw, sy0 - hw, sx1 + hw, sy1 + hw):
            return False
    for _vn, ovx, ovy, vr in via_pts:
        pad_r = vr + 0.45
        if (x - half_w - pad_r) <= ovx <= (x + half_w + pad_r) and (y - half_h - pad_r) <= ovy <= (y + half_h + pad_r):
            return False
    return True


def _stub_clear_bcu(
    net: str, px: float, py: float, vx: float, vy: float,
    bcu_segs: List, bcu_pads: List, via_pts: List,
    stub_hw: float = 0.325, clr: float = 0.55,
) -> bool:
    dist = math.hypot(vx - px, vy - py)
    steps = max(2, int(math.ceil(dist / 0.3)))
    for i in range(steps + 1):
        t = i / steps
        qx = px + (vx - px) * t
        qy = py + (vy - py) * t
        for snet, x1, y1, x2, y2, hw in bcu_segs:
            if snet == net:
                continue
            if _dist_pt_seg(qx, qy, x1, y1, x2, y2) < (hw + stub_hw + clr):
                return False
        for pnet, x0, y0, x1, y1 in bcu_pads:
            if pnet == net:
                continue
            if _dist_pt_box(qx, qy, x0, y0, x1, y1) < (stub_hw + clr):
                return False
        for vnet, ovx, ovy, vr in via_pts:
            if vnet == net:
                continue
            if math.hypot(qx - ovx, qy - ovy) < (vr + stub_hw + clr):
                return False
    return True


def _find_fanout_via(
    net: str, px: float, py: float, dir_x: float, dir_y: float,
    bcu_segs: List, bcu_pads: List, via_pads: List, via_segs: List, via_pts: List,
    cx: float, cy: float, r_in: float, r_out: float,
    extra_via_pts: Optional[Sequence[Tuple[str, float, float, float]]] = None,
) -> Optional[Tuple[float, float]]:
    """Read-only search for a clean Ø0.35 mm via slot from SMD pad straight to inner solid plane."""
    all_via_pts = list(via_pts) + (list(extra_via_pts) if extra_via_pts else [])
    for dist in (0.0, 1.2, 1.8, 2.4, 3.0, 3.8, 4.6):
        candidates = [(px + dir_x * dist, py + dir_y * dist)]
        if dist > 0:
            candidates += [
                (px - dir_x * dist, py - dir_y * dist),
                (px + dir_y * dist, py + dir_x * dist),
                (px - dir_y * dist, py - dir_x * dist),
                (px + dir_x * dist * 0.7 + dir_y * dist * 0.7, py + dir_y * dist * 0.7 - dir_x * dist * 0.7),
                (px + dir_x * dist * 0.7 - dir_y * dist * 0.7, py + dir_y * dist * 0.7 + dir_x * dist * 0.7),
            ]
        for vx, vy in candidates:
            r = math.hypot(vx - cx, vy - cy)
            if r < r_in + 0.8 or r > r_out - 0.8:
                continue
            ok = True
            for pnet, x0, y0, x1, y1 in via_pads:
                if pnet == net:
                    continue
                if _dist_pt_box(vx, vy, x0, y0, x1, y1) < 0.95:
                    ok = False
                    break
            if not ok:
                continue
            for snet, x1, y1, x2, y2, hw in via_segs:
                if snet == net:
                    continue
                if _dist_pt_seg(vx, vy, x1, y1, x2, y2) < hw + 0.90:
                    ok = False
                    break
            if not ok:
                continue
            for vnet, ovx, ovy, vr in all_via_pts:
                min_d = max(1.05, vr + 0.95)
                if math.hypot(vx - ovx, vy - ovy) < min_d:
                    ok = False
                    break
            if not ok:
                continue
            if dist > 0.05 and not _stub_clear_bcu(net, px, py, vx, vy, bcu_segs, bcu_pads, all_via_pts):
                continue
            return (vx, vy)
    return None


def _commit_fanout_via(
    b: pcbnew.BOARD, nm: Dict, net: str, px: float, py: float, vx: float, vy: float,
    bcu_segs: List, via_segs: List, via_pts: List,
) -> None:
    if math.hypot(vx - px, vy - py) > 0.05:
        tr = pcbnew.PCB_TRACK(b)
        tr.SetStart(pcbnew.VECTOR2I(mm(px), mm(py)))
        tr.SetEnd(pcbnew.VECTOR2I(mm(vx), mm(vy)))
        tr.SetWidth(mm(0.65))
        tr.SetLayer(b.GetLayerID("B.Cu"))
        tr.SetNet(nm[net])
        b.Add(tr)
        seg = (net, px, py, vx, vy, 0.325)
        bcu_segs.append(seg)
        via_segs.append(seg)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy)))
    v.SetWidth(mm(VIA_SIZE_MM))
    v.SetDrill(mm(VIA_DRILL_MM))
    v.SetLayerPair(b.GetLayerID("F.Cu"), b.GetLayerID("B.Cu"))
    v.SetNet(nm[net])
    b.Add(v)
    via_pts.append((net, vx, vy, VIA_SIZE_MM * 0.5))


def _cap_pad_offsets_bcu(b: pcbnew.BOARD, fp_name: str, rot_deg: float):
    """Measure flipped B.Cu footprint half-size and pad bounding boxes relative to (0, 0)."""
    fp = pcbnew.FootprintLoad(FP_CAP_DIR, fp_name)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    b.Add(fp)
    fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot_deg)
    bb = fp.GetBoundingBox()
    bhw = max(abs(pcbnew.ToMM(bb.GetLeft())), abs(pcbnew.ToMM(bb.GetRight())))
    bhh = max(abs(pcbnew.ToMM(bb.GetTop())), abs(pcbnew.ToMM(bb.GetBottom())))
    pads_rel = []
    for pd in fp.Pads():
        pb = pd.GetBoundingBox()
        pads_rel.append((
            str(pd.GetNumber()),
            pcbnew.ToMM(pb.GetLeft()), pcbnew.ToMM(pb.GetTop()),
            pcbnew.ToMM(pb.GetRight()), pcbnew.ToMM(pb.GetBottom()),
        ))
    b.Delete(fp)
    return bhw, bhh, pads_rel


def _can_place_cap_bcu_pads_only(
    x: float, y: float, bhw: float, bhh: float, pads_rel: List,
    pad1_net: str, pad2_net: str,
    cx: float, cy: float, r_in: float, r_out: float,
    b_boxes: List, bcu_segs: List, bcu_pads: List, via_pts: List,
    body_clr: float = 0.4, pad_clr: float = 0.45,
) -> bool:
    """Allow solder-masked B.Cu tracks & tented IPC-4761 Type VII vias under an insulated cap base,
    while strictly forbidding body overlap with B.Cu footprints/PTH pads and forbidding any pad
    overlap with wrong-net tracks, pads, or vias."""
    for dx in (-bhw, 0.0, bhw):
        for dy in (-bhh, 0.0, bhh):
            r = math.hypot((x + dx) - cx, (y + dy) - cy)
            if r < r_in + 0.5 or r > r_out - 0.5:
                return False
    bx0, by0, bx1, by1 = x - bhw - body_clr, y - bhh - body_clr, x + bhw + body_clr, y + bhh + body_clr
    for ox0, oy0, ox1, oy1 in b_boxes:
        if bx0 < ox1 and bx1 > ox0 and by0 < oy1 and by1 > oy0:
            return False
    for pnum, rx0, ry0, rx1, ry1 in pads_rel:
        pnet = pad1_net if pnum == "1" else pad2_net
        x0, y0, x1, y1 = x + rx0, y + ry0, x + rx1, y + ry1
        for snet, sx1, sy1, sx2, sy2, hw in bcu_segs:
            if snet != pnet and _seg_intersects_box(sx1, sy1, sx2, sy2, x0 - hw - pad_clr, y0 - hw - pad_clr, x1 + hw + pad_clr, y1 + hw + pad_clr):
                return False
        for opnet, ox0, oy0, ox1, oy1 in bcu_pads:
            if opnet != pnet and (x0 - pad_clr) < ox1 and (x1 + pad_clr) > ox0 and (y0 - pad_clr) < oy1 and (y1 + pad_clr) > oy0:
                return False
        for vnet, ovx, ovy, vr in via_pts:
            if vnet != pnet and _dist_pt_box(ovx, ovy, x0, y0, x1, y1) < vr + pad_clr:
                return False
    return True


def _try_place_bcu_cap(
    b: pcbnew.BOARD, nm: Dict, fp_name: str, ref: str, val: str,
    x: float, y: float, rot_deg: float, pad1_net: str, pad2_net: str,
    b_boxes: List, bcu_segs: List, bcu_pads: List, via_pads: List, via_segs: List, via_pts: List,
    cx: float, cy: float, r_in: float, r_out: float,
) -> bool:
    fp = pcbnew.FootprintLoad(FP_CAP_DIR, fp_name)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    b.Add(fp)
    # KiCad 10 SWIG safety: add to board BEFORE Flip()
    fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot_deg)
    # Hide passive value/ref on silkscreen for clean Apple-grade look
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    p1_xy = p2_xy = None
    fp_pad_boxes = []
    for pd in fp.Pads():
        num = str(pd.GetNumber())
        if num == "1":
            pd.SetNet(nm[pad1_net])
            p1_xy = (pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y))
        elif num == "2":
            pd.SetNet(nm[pad2_net])
            p2_xy = (pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y))
        pbb = pd.GetBoundingBox()
        fp_pad_boxes.append((pd.GetNetname(), pcbnew.ToMM(pbb.GetLeft()), pcbnew.ToMM(pbb.GetTop()), pcbnew.ToMM(pbb.GetRight()), pcbnew.ToMM(pbb.GetBottom())))
    if not (p1_xy and p2_xy):
        b.Delete(fp)
        return False
    # Verify actual flipped pad boxes do not overlap wrong-net B.Cu tracks/pads/vias
    for pnet, x0, y0, x1, y1 in fp_pad_boxes:
        for snet, sx1, sy1, sx2, sy2, hw in bcu_segs:
            if snet != pnet and _seg_intersects_box(sx1, sy1, sx2, sy2, x0 - hw - 0.35, y0 - hw - 0.35, x1 + hw + 0.35, y1 + hw + 0.35):
                b.Delete(fp)
                return False
        for opnet, ox0, oy0, ox1, oy1 in bcu_pads:
            if opnet != pnet and (x0 - 0.35) < ox1 and (x1 + 0.35) > ox0 and (y0 - 0.35) < oy1 and (y1 + 0.35) > oy0:
                b.Delete(fp)
                return False
        for vnet, ovx, ovy, vr in via_pts:
            if vnet != pnet and _dist_pt_box(ovx, ovy, x0, y0, x1, y1) < vr + 0.35:
                b.Delete(fp)
                return False

    vx1, vy1 = p1_xy[0] - x, p1_xy[1] - y
    ln1 = max(math.hypot(vx1, vy1), 1e-6)
    v1 = _find_fanout_via(pad1_net, p1_xy[0], p1_xy[1], vx1 / ln1, vy1 / ln1, bcu_segs, bcu_pads, via_pads, via_segs, via_pts, cx, cy, r_in, r_out)
    if v1 is None:
        b.Delete(fp)
        return False
    vx2, vy2 = p2_xy[0] - x, p2_xy[1] - y
    ln2 = max(math.hypot(vx2, vy2), 1e-6)
    extra = [(pad1_net, v1[0], v1[1], VIA_SIZE_MM * 0.5)]
    v2 = _find_fanout_via(pad2_net, p2_xy[0], p2_xy[1], vx2 / ln2, vy2 / ln2, bcu_segs, bcu_pads, via_pads, via_segs, via_pts, cx, cy, r_in, r_out, extra_via_pts=extra)
    if v2 is None:
        b.Delete(fp)
        return False

    _commit_fanout_via(b, nm, pad1_net, p1_xy[0], p1_xy[1], v1[0], v1[1], bcu_segs, via_segs, via_pts)
    _commit_fanout_via(b, nm, pad2_net, p2_xy[0], p2_xy[1], v2[0], v2[1], bcu_segs, via_segs, via_pts)
    bb = fp.GetBoundingBox()
    b_boxes.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    for pentry in fp_pad_boxes:
        bcu_pads.append(pentry)
        via_pads.append(pentry)
    return True


def _run_drc_prune(pcb_path: pathlib.Path, drc_path: pathlib.Path, is_3oz: bool) -> Tuple[int, int]:
    for attempt in range(4):
        subprocess.run(
            [KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(drc_path), str(pcb_path)],
            check=False, capture_output=True,
        )
        drc = json.loads(drc_path.read_text(encoding="utf-8"))
        errs = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
        uncs = drc.get("unconnected_items", [])
        if len(errs) == 0 and len(uncs) == 0:
            return 0, 0
        if attempt == 3:
            for e in errs[:8]:
                print("  DRC ERR:", e.get("type"), e.get("description"), [it.get("pos") for it in e.get("items", [])])
            for u in uncs[:8]:
                print("  DRC UNC:", u.get("description"), [it.get("pos") for it in u.get("items", [])])
            return len(errs), len(uncs)
        # Auto-prune any newly conflicting Ø0.70 mm via near errors
        b2 = pcbnew.LoadBoard(str(pcb_path))
        fcu_l = b2.GetLayerID("F.Cu")
        err_pts = [(float(it["pos"]["x"]), float(it["pos"]["y"])) for e in errs + uncs for it in e.get("items", []) if it.get("pos")]
        rm = 0
        for tr in list(b2.GetTracks()):
            if tr.Type() == pcbnew.PCB_VIA_T and abs(pcbnew.ToMM(tr.GetWidth(fcu_l)) - VIA_SIZE_MM) < 0.02:
                p = tr.GetPosition()
                if any(math.hypot(pcbnew.ToMM(p.x) - ex, pcbnew.ToMM(p.y) - ey) < 0.85 for ex, ey in err_pts):
                    b2.Delete(tr)
                    rm += 1
        pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
        pcbnew.SaveBoard(str(pcb_path), b2)
        if is_3oz:
            _patch_stackup_3oz(pcb_path, 6)
        if rm == 0:
            return len(errs), len(uncs)
    return 0, 0


def upgrade_titanstride_joint_6l() -> Dict:
    pcb_path = EDA_DIR / "titanstride_h48_joint_6l.kicad_pcb"
    drc_path = EDA_DIR / "titanstride_h48_joint_6l_drc.json"
    sch_path = EDA_DIR / "titanstride_h48_joint_6l.kicad_sch"
    erc_path = EDA_DIR / "titanstride_h48_joint_6l_erc.json"

    b = pcbnew.LoadBoard(str(pcb_path))
    cx, cy, r_in, r_out = 60.0, 60.0, 19.2, 54.0

    # Idempotency cleanup
    for rref in ("C_48_BULK1", "C_48_BULK2", "C_48_BULK5", "C_48_BULK6", "C_48_MLCC_A", "C_48_MLCC_B", "C_48_MLCC_C"):
        fp = b.FindFootprintByReference(rref)
        if fp:
            b.Delete(fp)
    bmask_l = b.GetLayerID("B.Mask")
    for dr in [d for d in b.GetDrawings() if d.GetLayer() == bmask_l]:
        b.Delete(dr)

    # Upgrade D_TVS48 to unidirectional SMDJ58A (reverse-polarity crowbar-to-fuse + 58 V surge!)
    tvs = b.FindFootprintByReference("D_TVS48")
    if tvs:
        tvs.SetValue("SMDJ58A")

    pcbnew.SaveBoard(str(pcb_path), b)
    b = pcbnew.LoadBoard(str(pcb_path))
    nm = _net_map(b)
    b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts = _collect_obstacles(b)

    # Precompute flipped footprint geometries for all 4 orientations
    geom_10 = {rot: _cap_pad_offsets_bcu(b, "CP_Elec_10x10.5", rot) for rot in (0.0, 90.0, 180.0, 270.0)}
    geom_1210 = {rot: _cap_pad_offsets_bcu(b, "C_1210_3225Metric", rot) for rot in (0.0, 90.0, 180.0, 270.0)}

    # 1. Place 4x CP_Elec_10x10.5 (C_48_BULK1, BULK2, BULK5, BULK6) on B.Cu!
    # Existing C_48_BULK3/4 already on B.Cu at (18,44) and (20,76) -> total 6x 100uF/100V Hybrid Polymer = 600uF!
    bulk_targets = [
        ("C_48_BULK1", 44.0, 20.0),
        ("C_48_BULK2", 34.0, 36.0),
        ("C_48_BULK5", 96.0, 36.0),
        ("C_48_BULK6", 98.0, 70.0),
    ]
    placed_bulks = []
    for ref, tx, ty in bulk_targets:
        cands = []
        for gy in range(int(cy - r_out + 4), int(cy + r_out - 3), 2):
            for gx in range(int(cx - r_out + 4), int(cx + r_out - 3), 2):
                r = math.hypot(gx - cx, gy - cy)
                if r_in + 3.0 <= r <= r_out - 3.0:
                    cands.append((math.hypot(gx - tx, gy - ty), float(gx), float(gy)))
        cands.sort(key=lambda t: t[0])
        placed_slot = None
        for _d, cx_t, cy_t in cands:
            for rot in (0.0, 90.0, 180.0, 270.0):
                bhw, bhh, pads_rel = geom_10[rot]
                if not _can_place_cap_bcu_pads_only(
                    cx_t, cy_t, bhw, bhh, pads_rel, "V48_BUS", "GND",
                    cx, cy, r_in, r_out, b_boxes, bcu_segs, bcu_pads, via_pts,
                    body_clr=0.4, pad_clr=0.45,
                ):
                    continue
                if _try_place_bcu_cap(
                    b, nm, "CP_Elec_10x10.5", ref, "100uF_100V", cx_t, cy_t, rot, "V48_BUS", "GND",
                    b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts, cx, cy, r_in, r_out,
                ):
                    placed_slot = (cx_t, cy_t, rot)
                    break
            if placed_slot:
                break
        if not placed_slot:
            raise RuntimeError(f"Could not find open B.Cu slot with clean fanout vias for {ref}")
        placed_bulks.append((ref, placed_slot))

    # 2. Place 3x C_1210_3225Metric (4.7uF_100V X7S phase MLCCs) on B.Cu close to Q_HA/Q_HB/Q_HC
    mlcc_targets = [
        ("C_48_MLCC_A", 38.0, 74.0),
        ("C_48_MLCC_B", 60.0, 88.0),
        ("C_48_MLCC_C", 82.0, 74.0),
    ]
    placed_mlccs = []
    for ref, tx, ty in mlcc_targets:
        cands = []
        for gy in range(int(cy - r_out + 3), int(cy + r_out - 2), 2):
            for gx in range(int(cx - r_out + 3), int(cx + r_out - 2), 2):
                r = math.hypot(gx - cx, gy - cy)
                if r_in + 2.0 <= r <= r_out - 2.0:
                    cands.append((math.hypot(gx - tx, gy - ty), float(gx), float(gy)))
        cands.sort(key=lambda t: t[0])
        placed_slot = None
        for _d, cx_t, cy_t in cands:
            for rot in (0.0, 90.0, 180.0, 270.0):
                bhw, bhh, pads_rel = geom_1210[rot]
                if not _can_place_cap_bcu_pads_only(
                    cx_t, cy_t, bhw, bhh, pads_rel, "V48_BUS", "GND",
                    cx, cy, r_in, r_out, b_boxes, bcu_segs, bcu_pads, via_pts,
                    body_clr=0.4, pad_clr=0.45,
                ):
                    continue
                if _try_place_bcu_cap(
                    b, nm, "C_1210_3225Metric", ref, "4.7uF_100V", cx_t, cy_t, rot, "V48_BUS", "GND",
                    b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts, cx, cy, r_in, r_out,
                ):
                    placed_slot = (cx_t, cy_t, rot)
                    break
            if placed_slot:
                break
        if not placed_slot:
            raise RuntimeError(f"Could not find open B.Cu slot with clean fanout vias for {ref}")
        placed_mlccs.append((ref, placed_slot))

    # 3. Add 3x Backside B.Mask DNP 1210 escape-hatch windows (no-respin EMI tuning pads!)
    dnp_wins = []
    for tag, (tx, ty) in zip(("A", "B", "C"), ((44.0, 96.0), (60.0, 98.0), (76.0, 96.0))):
        cands = []
        for gy in range(int(cy - r_out + 3), int(cy + r_out - 2), 2):
            for gx in range(int(cx - r_out + 3), int(cx + r_out - 2), 2):
                r = math.hypot(gx - cx, gy - cy)
                if r_in + 2.0 <= r <= r_out - 3.0:
                    cands.append((math.hypot(gx - tx, gy - ty), float(gx), float(gy)))
        cands.sort(key=lambda t: t[0])
        found = None
        for _d, wx, wy in cands:
            if _can_place_box_bcu(wx, wy, 2.2, 1.8, cx, cy, r_in + 1.0, r_out - 2.0, b_boxes, bcu_segs, via_pts, clr=0.6):
                found = (wx, wy)
                break
        if found:
            wx, wy = found
            rect = pcbnew.PCB_SHAPE(b)
            rect.SetShape(pcbnew.SHAPE_T_RECT)
            rect.SetLayer(bmask_l)
            rect.SetStart(pcbnew.VECTOR2I(mm(wx - 1.7), mm(wy - 1.3)))
            rect.SetEnd(pcbnew.VECTOR2I(mm(wx + 1.7), mm(wy + 1.3)))
            rect.SetWidth(mm(0.0))
            rect.SetFilled(True)
            b.Add(rect)
            b_boxes.append((wx - 2.0, wy - 1.6, wx + 2.0, wy + 1.6))
            dnp_wins.append((tag, found))

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(pcb_path), b)
    _patch_stackup_3oz(pcb_path, 6)

    drc_err, drc_unc = _run_drc_prune(pcb_path, drc_path, is_3oz=True)

    # Regenerate synchronized schematic + ERC + passive audit
    py_bin = str(pathlib.Path.home() / ".venvs/myosuite/bin/python")
    subprocess.run([py_bin, SCH_GEN, "--pcb", str(pcb_path), "--out-sch", str(sch_path)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([KICAD_CLI, "sch", "erc", "--severity-error", "--format", "json", "--output", str(erc_path), str(sch_path)], check=False, capture_output=True)
    erc_d = json.loads(erc_path.read_text(encoding="utf-8"))
    erc_err = sum(len([v for v in s.get("violations", []) if v.get("severity") == "error"]) for s in erc_d.get("sheets", []))

    aud_path = EDA_DIR / "titanstride_h48_joint_6l_passive_audit.json"
    aud_res = subprocess.run([py_bin, AUDITOR, "--pcb", str(pcb_path), "--profile", "joint_ring_6l", "--strict-rev67", "--heavy-role", "heavy_joint", "--out-json", str(aud_path)], check=False)

    home_tok = str(pathlib.Path.home())
    for jp in (drc_path, erc_path, aud_path):
        if jp.exists():
            txt = jp.read_text(encoding="utf-8")
            if home_tok in txt:
                jp.write_text(txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~"), encoding="utf-8")

    print(f"\n[TS_JOINT_6L] DRC={drc_err}/{drc_unc} | ERC={erc_err} | audit_rc={aud_res.returncode}")
    print("  bulks:", placed_bulks)
    print("  mlccs:", placed_mlccs)
    print("  dnp_wins:", dnp_wins)
    return {"board": "titanstride_h48_joint_6l", "drc_errors": drc_err, "drc_unconnected": drc_unc, "erc_errors": erc_err, "audit_ok": aud_res.returncode == 0}


def upgrade_exo_joint_ring_6l() -> Dict:
    eda_exo = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"
    fab_exo = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/fab_release/gait_exo_joint_ring_6l"
    pcb_path = eda_exo / "gait_exo_joint_ring_6l.kicad_pcb"
    drc_path = eda_exo / "gait_exo_joint_ring_6l_drc.json"
    sch_path = eda_exo / "gait_exo_joint_ring_6l.kicad_sch"
    erc_path = eda_exo / "gait_exo_joint_ring_6l_erc.json"

    b = pcbnew.LoadBoard(str(pcb_path))
    cx, cy, r_in, r_out = 50.0, 50.0, 15.0, 44.0

    for rref in ("C_48_BULK1", "C_48_BULK2"):
        fp = b.FindFootprintByReference(rref)
        if fp:
            b.Delete(fp)

    pcbnew.SaveBoard(str(pcb_path), b)
    b = pcbnew.LoadBoard(str(pcb_path))
    nm = _net_map(b)
    b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts = _collect_obstacles(b)

    geom_8 = {rot: _cap_pad_offsets_bcu(b, "CP_Elec_8x10.5", rot) for rot in (0.0, 90.0, 180.0, 270.0)}

    placed = []
    for ref, tx, ty in (("C_48_BULK1", 40.0, 22.0), ("C_48_BULK2", 60.0, 22.0)):
        cands = []
        for gy in range(int(cy - r_out + 4), int(cy + r_out - 3), 2):
            for gx in range(int(cx - r_out + 4), int(cx + r_out - 3), 2):
                r = math.hypot(gx - cx, gy - cy)
                if r_in + 3.0 <= r <= r_out - 3.0:
                    cands.append((math.hypot(gx - tx, gy - ty), float(gx), float(gy)))
        cands.sort(key=lambda t: t[0])
        placed_slot = None
        for _d, cx_t, cy_t in cands:
            for rot in (0.0, 90.0, 180.0, 270.0):
                bhw, bhh, pads_rel = geom_8[rot]
                if not _can_place_cap_bcu_pads_only(
                    cx_t, cy_t, bhw, bhh, pads_rel, "V48_BUS", "GND",
                    cx, cy, r_in, r_out, b_boxes, bcu_segs, bcu_pads, via_pts,
                    body_clr=0.4, pad_clr=0.45,
                ):
                    continue
                if _try_place_bcu_cap(
                    b, nm, "CP_Elec_8x10.5", ref, "47uF_100V", cx_t, cy_t, rot, "V48_BUS", "GND",
                    b_boxes, bcu_segs, bcu_pads, via_pads, via_segs, via_pts, cx, cy, r_in, r_out,
                ):
                    placed_slot = (cx_t, cy_t, rot)
                    break
            if placed_slot:
                break
        if not placed_slot:
            raise RuntimeError(f"Could not find open B.Cu slot with clean fanout vias for EXO {ref}")
        placed.append((ref, placed_slot))

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(pcb_path), b)
    drc_err, drc_unc = _run_drc_prune(pcb_path, drc_path, is_3oz=False)

    py_bin = str(pathlib.Path.home() / ".venvs/myosuite/bin/python")
    subprocess.run([py_bin, SCH_GEN, "--pcb", str(pcb_path), "--out-sch", str(sch_path)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([KICAD_CLI, "sch", "erc", "--severity-error", "--format", "json", "--output", str(erc_path), str(sch_path)], check=False, capture_output=True)
    erc_d = json.loads(erc_path.read_text(encoding="utf-8"))
    erc_err = sum(len([v for v in s.get("violations", []) if v.get("severity") == "error"]) for s in erc_d.get("sheets", []))

    aud_path = fab_exo / "gait_exo_joint_ring_6l_passive_audit.json"
    aud_res = subprocess.run([py_bin, AUDITOR, "--pcb", str(pcb_path), "--profile", "joint_ring_6l", "--strict-rev67", "--out-json", str(aud_path)], check=False)

    # Re-export EXO Joint Gerbers/Drill/POS and repackage ZIP so UUD50V is 100% gone!
    gdir = eda_exo / "fab_gerbers/gait_exo_joint_ring_6l"
    gdir.mkdir(parents=True, exist_ok=True)
    subprocess.run([KICAD_CLI, "pcb", "export", "gerbers", "--layers", "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts", "--subtract-soldermask", "-o", str(gdir) + "/", str(pcb_path)], check=True, capture_output=True)
    subprocess.run([KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "-o", str(gdir) + "/", str(pcb_path)], check=True, capture_output=True)
    pos_csv = gdir / "gait_exo_joint_ring_6l-all-pos.csv"
    subprocess.run([KICAD_CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", str(pos_csv), str(pcb_path)], check=True, capture_output=True)

    # Call packager directly via python
    rel_cfg = {
        "robot": "EXO-12DOF JointRing-6L",
        "boards": [{
            "name": "gait_exo_joint_ring_6l",
            "pcb": "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb",
            "gerbers": "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/fab_gerbers/gait_exo_joint_ring_6l",
            "pos_csv": "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/fab_gerbers/gait_exo_joint_ring_6l/gait_exo_joint_ring_6l-all-pos.csv",
            "drc_json": "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l_drc.json",
            "erc_json": "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l_erc.json",
            "audit_json": "samples/exo-12dof-sci-rehab/hardware/fab_release/gait_exo_joint_ring_6l/gait_exo_joint_ring_6l_passive_audit.json",
            "out_dir": "samples/exo-12dof-sci-rehab/hardware/fab_release/gait_exo_joint_ring_6l",
            "layers": 6,
            "copper_oz": "2 oz outer / 1 oz inner",
            "thickness_mm": 1.6,
            "impedance_notes": "IPC-6012 Class 3 6L (2 oz/1 oz); 120 ohm CAN-FD; Kelvin 4-wire shunts; Hybrid Polymer 100V DC-Link",
        }],
    }
    tmp_cfg = fab_exo / "_repack_cfg.json"
    tmp_man = fab_exo / "_repack_manifest.json"
    try:
        tmp_cfg.write_text(json.dumps(rel_cfg, indent=2), encoding="utf-8")
        subprocess.run([py_bin, PACKAGER, "--config-json", str(tmp_cfg.relative_to(REPO_ROOT)), "--manifest-out", str(tmp_man.relative_to(REPO_ROOT))], cwd=str(REPO_ROOT), check=True, stdout=subprocess.DEVNULL)
    finally:
        tmp_cfg.unlink(missing_ok=True)
        tmp_man.unlink(missing_ok=True)

    # Also copy updated stats into EXO top-level PCBA_ORDERING_MANIFEST.json if present
    home_tok = str(pathlib.Path.home())
    for jp in (drc_path, erc_path, aud_path):
        if jp.exists():
            txt = jp.read_text(encoding="utf-8")
            if home_tok in txt:
                jp.write_text(txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~"), encoding="utf-8")

    print(f"\n[EXO_JOINT_6L] DRC={drc_err}/{drc_unc} | ERC={erc_err} | audit_rc={aud_res.returncode} | placed={placed}")
    return {"board": "gait_exo_joint_ring_6l", "drc_errors": drc_err, "drc_unconnected": drc_unc, "erc_errors": erc_err, "audit_ok": aud_res.returncode == 0}


def main() -> int:
    r1 = upgrade_titanstride_joint_6l()
    r2 = upgrade_exo_joint_ring_6l()
    print("\nSUMMARY:", json.dumps([r1, r2], indent=2))
    ok = all(r["drc_errors"] == 0 and r["drc_unconnected"] == 0 and r["erc_errors"] == 0 and r["audit_ok"] for r in (r1, r2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
