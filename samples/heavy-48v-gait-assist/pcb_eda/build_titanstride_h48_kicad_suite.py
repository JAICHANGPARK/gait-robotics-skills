#!/usr/bin/env python3
"""Build TitanStride-H48 Rev 2.0 — 3 Brand-New Heavy-Class 3 oz KiCad 10 PCBs.

NO cloning of 2 oz EXO-12DOF board outlines! Expands geometry, upgrades copper
stackup to 3 oz outer (0.105 mm) / 2 oz inner (0.070 mm), deletes all old routing
& zones, places genuine Heavy-Class power hardware, rebuilds clean internal GND
planes (NO fragmented F.Cu GND flood on 6L/8L!), autoroutes from scratch with
Kelvin v0.2.6, runs official KiCad 10 DRC + 15-zone schematic + ERC + strict
Rev 6.7 Back-EMF + Heavy-Class scaling audit + Connector Mating BOM.

Boards:
  1. titanstride_h48_hub_8l   (160 x 110 mm, 8L 3 oz/2 oz, XT90PW-M + M6 lugs + 4x100uF_100V + dual 200W regen chopper)
  2. titanstride_h48_joint_6l (Ø114 / Ø32 mm, 6L 3 oz/2 oz, 12x 2P ISC036N10NM6 + 12x 10R + dual 40A fuse + 4x100uF_100V + 5x M5 lugs)
  3. titanstride_h48_bms_4l   (160 x 100 mm, 4L 3 oz/2 oz, XT90PW-M + 4x M6 lugs + 4P CHG + 4P DSG + 2x 1mR shunts + 80A MIDI fuse)

Run with KiCad 10 bundled Python:
  ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    samples/heavy-48v-gait-assist/pcb_eda/build_titanstride_h48_kicad_suite.py
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import time
from typing import Dict, List, Sequence, Tuple

import pcbnew

EDA_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = EDA_DIR.parents[2]
EXO_EDA = REPO_ROOT / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"
TOOLS_DIR = REPO_ROOT / "samples/_archive/tools"
sys.path.insert(0, str(TOOLS_DIR))
import kicad10_board_builder as kb  # noqa: E402

KICAD_APP = pathlib.Path.home() / "Applications/KiCad/KiCad.app"
KICAD_CLI = str(KICAD_APP / "Contents/MacOS/kicad-cli")
KELVIN_CLI = str(pathlib.Path.home() / "Applications/Kelvin.app/Contents/MacOS/kelvin")
FP_ROOT = KICAD_APP / "Contents/SharedSupport/footprints"
SCH_GEN = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py")
AUDITOR = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py")
CONN_BOM = str(REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/connector_mating_bom_generator.py")


def mm(v: float) -> int:
    return pcbnew.FromMM(float(v))


def _strip_sexpr_routing_zones_edges(src_pcb: pathlib.Path, tmp_pcb: pathlib.Path) -> None:
    """Pure-Python balanced-paren stripper: removes tracks/vias/zones/Edge.Cuts safely with zero SWIG bugs."""
    text = src_pcb.read_text(encoding="utf-8")
    out: List[str] = []
    n = len(text)
    i = 0
    depth = 0
    in_str = False
    drop_heads = ("(segment", "(arc", "(via", "(zone")
    edge_heads = ("(gr_line", "(gr_rect", "(gr_arc", "(gr_circle")
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "(":
            if depth == 1 and (
                any(text.startswith(h + " ", i) or text.startswith(h + "\n", i) or text.startswith(h + "\t", i) for h in drop_heads)
                or any(text.startswith(h + " ", i) or text.startswith(h + "\n", i) or text.startswith(h + "\t", i) for h in edge_heads)
            ):
                start = i
                d2 = 1
                j = i + 1
                s2 = False
                while j < n and d2 > 0:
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
                            d2 += 1
                        elif c2 == ")":
                            d2 -= 1
                    j += 1
                blk = text[start:j]
                is_drop = any(blk.startswith(h) for h in drop_heads) or '(layer "Edge.Cuts")' in blk
                if not is_drop:
                    out.append(blk)
                i = j
                continue
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        out.append(ch)
        i += 1
    tmp_pcb.write_text("".join(out), encoding="utf-8")


def _load_clean_base(src_pcb: pathlib.Path, dst_pcb: pathlib.Path) -> pcbnew.BOARD:
    _strip_sexpr_routing_zones_edges(src_pcb, dst_pcb)
    return pcbnew.LoadBoard(str(dst_pcb))


def _net_map(b: pcbnew.BOARD) -> Dict[str, pcbnew.NETINFO_ITEM]:
    m: Dict[str, pcbnew.NETINFO_ITEM] = {}
    for code, ni in b.GetNetsByNetcode().items():
        nm = str(ni.GetNetname())
        if nm:
            m[nm] = ni
    return m


def _patch_stackup_3oz(pcb_path: pathlib.Path, n_layers: int) -> None:
    """Set F.Cu & B.Cu to 3 oz (0.105 mm) and internal copper layers to 2 oz (0.070 mm)."""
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


def _annular_poly(cx: float, cy: float, r_out: float, n: int = 48) -> List[Tuple[float, float]]:
    return [(cx + r_out * math.cos(2.0 * math.pi * k / n), cy + r_out * math.sin(2.0 * math.pi * k / n)) for k in range(n)]


def _add_inner_hole_keepout(b: pcbnew.BOARD, cx: float, cy: float, r_hole: float) -> None:
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowFootprints(True)
    lset = pcbnew.LSET()
    for i in range(b.GetCopperLayerCount()):
        lid = b.GetLayerID(b.GetLayerName(i)) if i not in (0,) else b.GetLayerID("F.Cu")
    for lname in ("F.Cu", "B.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu"):
        lid = b.GetLayerID(lname)
        if lid >= 0:
            lset.AddLayer(lid)
    z.SetLayerSet(lset)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in _annular_poly(cx, cy, r_hole, 36):
        ol.Append(mm(x), mm(y))
    b.Add(z)


def _add_zone_rect(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], layer: str, net: str, x0: float, y0: float, x1: float, y1: float, priority: int = 0, clr: float = 0.25) -> None:
    kb.add_zone_poly(b, nm, layer, net, _rect_pts(x0, y0, x1, y1), priority=priority, clearance_mm=clr, min_thickness_mm=0.18, thermal_gap_mm=0.25, thermal_spoke_mm=0.35)


def _add_zone_annular_all(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], layer: str, net: str, cx: float, cy: float, r_out: float, priority: int = 0, clr: float = 0.25) -> None:
    kb.add_zone_poly(b, nm, layer, net, _annular_poly(cx, cy, r_out, 48), priority=priority, clearance_mm=clr, min_thickness_mm=0.18, thermal_gap_mm=0.25, thermal_spoke_mm=0.35)


def _make_midi_fuse_fp(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], ref: str, val: str, x_mm: float, y_mm: float, net1: str, net2: str, rot_deg: float = 0.0) -> pcbnew.FOOTPRINT:
    """Create a real 2-pad M5 30.0 mm-pitch Littelfuse MIDI 498 (80 A / 70 V DC) bolt-down footprint."""
    fp = pcbnew.FOOTPRINT(b)
    fp.SetFPID(pcbnew.LIB_ID("Fuse_Heavy", "Fuse_Littelfuse_MIDI_498_80A_70VDC"))
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.Value().SetVisible(False)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.9), mm(0.9)))
    fp.Reference().SetTextThickness(mm(0.15))

    for pnum, dx, nname in (("1", -15.0, net1), ("2", 15.0, net2)):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(pnum)
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetSize(pcbnew.VECTOR2I(mm(10.0), mm(10.0)))
        pad.SetDrillSize(pcbnew.VECTOR2I(mm(5.3), mm(5.3)))
        pad.SetPosition(pcbnew.VECTOR2I(mm(dx), 0))
        pad.SetLayerSet(pad.PTHMask())
        pad.SetNet(kb.get_or_create_net(b, nm, nname))
        fp.Add(pad)

    # Silkscreen body outline (41.0 x 12.0 mm MIDI 498)
    silk = b.GetLayerID("F.SilkS")
    for (x0, y0, x1, y1) in [(-20.5, -6.0, 20.5, -6.0), (20.5, -6.0, 20.5, 6.0), (20.5, 6.0, -20.5, 6.0), (-20.5, 6.0, -20.5, -6.0)]:
        s = pcbnew.PCB_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(silk)
        s.SetWidth(mm(0.15))
        s.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        fp.Add(s)
    b.Add(fp)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x_mm), mm(y_mm)))
    fp.SetOrientationDegrees(rot_deg)
    return fp


def _run_kelvin_and_checks(dst_pcb: pathlib.Path, dst_pro: pathlib.Path, dst_sch: pathlib.Path, profile: str, heavy_role: str, not_hv: Sequence[str], max_sec: int = 90) -> Dict:
    dst_drc = dst_pcb.with_name(f"{dst_pcb.stem}_drc.json")
    dst_erc = dst_pcb.with_name(f"{dst_pcb.stem}_erc.json")
    dst_aud = dst_pcb.with_name(f"{dst_pcb.stem}_passive_audit.json")

    cmd_k = [KELVIN_CLI, "pcb", "autoroute", str(dst_pcb), "--shove", "--retry", "--max-seconds", str(max_sec), "--force"]
    for nn in not_hv:
        cmd_k += ["--not-hv", nn]
    t0 = time.time()
    rk = subprocess.run(cmd_k, capture_output=True, text=True)
    dt = round(time.time() - t0, 1)
    print(f"  [Kelvin] {dst_pcb.stem} rc={rk.returncode} in {dt}s")
    if rk.returncode != 0:
        print("  [Kelvin tail]", (rk.stdout + rk.stderr)[-600:])

    # Refill zones & save via KiCad Python to guarantee clean 3 oz stackup metadata
    b = pcbnew.LoadBoard(str(dst_pcb))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(dst_pcb), b)
    _patch_stackup_3oz(dst_pcb, b.GetCopperLayerCount())

    # Post-route F.Cu high-current solid 3 oz copper pours + IPC-2152 stitching via arrays
    import reinforce_heavy_current_copper as rhc  # noqa: E402
    rhc.reinforce_board(dst_pcb.stem, dst_pcb)
    b = pcbnew.LoadBoard(str(dst_pcb))

    # Official KiCad 10 DRC
    subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(dst_drc), str(dst_pcb)], check=False, capture_output=True)
    drc_d = json.loads(dst_drc.read_text(encoding="utf-8"))
    drc_err = len([v for v in drc_d.get("violations", []) if v.get("severity") == "error"])
    drc_unc = len(drc_d.get("unconnected_items", []))

    # Synchronized 15-zone modular schematic + ERC
    subprocess.run(["python3", SCH_GEN, "--pcb", str(dst_pcb), "--out-sch", str(dst_sch)], check=True, capture_output=True)
    subprocess.run([KICAD_CLI, "sch", "erc", "--severity-error", "--format", "json", "--output", str(dst_erc), str(dst_sch)], check=False, capture_output=True)
    erc_d = json.loads(dst_erc.read_text(encoding="utf-8"))
    erc_err = sum(len([v for v in s.get("violations", []) if v.get("severity") == "error"]) for s in erc_d.get("sheets", []))

    # Strict Rev 6.7 Back-EMF + Heavy-Class scaling audit
    rc_aud = subprocess.run(["python3", AUDITOR, "--pcb", str(dst_pcb), "--profile", profile, "--strict-rev67", "--heavy-role", heavy_role, "--out-json", str(dst_aud)], check=False, capture_output=True).returncode
    aud_d = json.loads(dst_aud.read_text(encoding="utf-8"))

    # Outward connector orientation check
    rc_conn = subprocess.run(["python3", AUDITOR, "--pcb", str(dst_pcb), "--check-connectors-only"], check=False, capture_output=True, text=True)
    conn_d = json.loads(rc_conn.stdout)

    entry = {
        "board": dst_pcb.stem,
        "profile": profile,
        "heavy_role": heavy_role,
        "copper_layers": b.GetCopperLayerCount(),
        "outer_cu_oz": 3,
        "inner_cu_oz": 2,
        "footprints": len(list(b.GetFootprints())),
        "drc_errors": drc_err,
        "drc_unconnected": drc_unc,
        "erc_errors": erc_err,
        "passive_ok": bool(aud_d.get("all_checks_ok")),
        "rev67_ok": bool(aud_d.get("rev67_power_safety", {}).get("all_rev67_ok")),
        "heavy_scaling_ok": bool(aud_d.get("heavy_48v_scaling", {}).get("all_heavy_ok")),
        "heavy_failed": aud_d.get("heavy_48v_scaling", {}).get("failed_checks", []),
        "passive_failed": aud_d.get("failed_checks", []),
        "connectors_outward_ok": bool(conn_d.get("all_outward_ok")),
        "kelvin_time_s": dt,
        "geometry": aud_d.get("heavy_48v_scaling", {}).get("geometry", {}),
    }
    print(
        f"[{dst_pcb.stem}] {entry['geometry']} FPs={entry['footprints']} "
        f"DRC={drc_err}/{drc_unc} ERC={erc_err} "
        f"Passive={entry['passive_ok']} Rev6.7={entry['rev67_ok']} "
        f"Heavy={entry['heavy_scaling_ok']} ConnOut={entry['connectors_outward_ok']}"
    )
    if entry["passive_failed"] or entry["heavy_failed"] or not entry["connectors_outward_ok"]:
        print("  FAILS:", entry["passive_failed"], entry["heavy_failed"], conn_d.get("inward_connectors", []))
    return entry


def build_heavy_hub_8l() -> Dict:
    """titanstride_h48_hub_8l: 176 x 110 mm, 8L 3 oz/2 oz, XT90PW-M + M6 lugs + dual 200 W regen chopper + 4x 100uF_100V."""
    src_pcb = EXO_EDA / "gait_exo_pelvic_hub_8l.kicad_pcb"
    src_pro = EXO_EDA / "gait_exo_pelvic_hub_8l.kicad_pro"
    dst_pcb = EDA_DIR / "titanstride_h48_hub_8l.kicad_pcb"
    dst_pro = EDA_DIR / "titanstride_h48_hub_8l.kicad_pro"
    dst_sch = EDA_DIR / "titanstride_h48_hub_8l.kicad_sch"
    shutil.copy2(src_pro, dst_pro)

    b = _load_clean_base(src_pcb, dst_pcb)
    kb.add_rounded_rect_outline(b, 176.0, 110.0, 3.0)
    nm = _net_map(b)

    # Keep original 0..136 layout intact (ZERO internal collisions!), only push bottom/right edge connectors flush
    by_ref = {str(fp.GetReference()): fp for fp in b.GetFootprints()}
    for ref, fp in by_ref.items():
        pos = fp.GetPosition()
        x, y = pos.x / 1e6, pos.y / 1e6
        if ref == "J_BAT":
            continue  # replaced by XT90PW-M in open right wing
        elif ref == "J_CHG_DOCK":
            fp.SetPosition(pcbnew.VECTOR2I(mm(168.8), mm(34.0)))
        elif ref in ("J_ESTOP", "J_CRUTCH", "J_HMI_PANEL"):
            fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y + 14.0)))
        elif ref in ("R_BRK_OV1", "R_BRK_OV2", "R_BRK_HYST", "R_BRK_STAT", "R_BRK_STAT_PD", "R_BRK_REF"):
            fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y + 10.0)))

    # Update J_BRK_DUMP to 2.2R / 200 W
    by_ref["J_BRK_DUMP"].SetValue("BRK_DUMP_2R2_200W")

    # ALL NEW Heavy-Class power hardware placed cleanly in open right wing (x = 144..172 mm, ZERO overlap!)
    b.Remove(by_ref["J_BAT"])
    kb.place_fp(
        b, nm, "Connector_AMASS.pretty", "AMASS_XT90PW-M_1x02_P10.90mm_Horizontal",
        "J_BAT", "XT90S_48V_HUB_90A", 156.5, 86.0, rot_deg=-90.0,
        pad_nets={"1": "V48_RAW", "2": "GND", "MP": "GND"},
    )
    kb.place_fp(b, nm, "MountingHole.pretty", "MountingHole_6.4mm_M6_Pad_TopBottom", "J_BUS_POS", "M6_LUG_V48_BUS", 165.0, 52.0, pad_nets={"1": "V48_BUS"})
    kb.place_fp(b, nm, "MountingHole.pretty", "MountingHole_6.4mm_M6_Pad_TopBottom", "J_BUS_NEG", "M6_LUG_GND", 165.0, 68.0, pad_nets={"1": "GND"})

    kb.place_fp(
        b, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
        "Q_BRK2", "BSC070N10LS5", 148.0, 54.0, rot_deg=0.0,
        pad_nets={"1": "GND", "2": "GND", "3": "GND", "4": "BRK_G2", "5": "BRK_SW"},
    )
    kb.place_fp(b, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_G2", "10R", 141.0, 52.0, pad_nets={"1": "BRK_DRV", "2": "BRK_G2"})
    kb.place_fp(b, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_GS2", "10k", 141.0, 55.0, pad_nets={"1": "BRK_G2", "2": "GND"})
    kb.place_fp(b, nm, "Diode_SMD.pretty", "D_SMB", "D_BRK_FW2", "SS510", 148.0, 66.0, pad_nets={"1": "V48_BUS", "2": "BRK_SW"})

    kb.place_fp(b, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK3", "100uF_100V", 148.0, 14.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(b, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK4", "100uF_100V", 163.0, 14.0, pad_nets={"1": "V48_BUS", "2": "GND"})

    # Clean internal solid planes (NO fragmented F.Cu GND flood!)
    _add_zone_rect(b, nm, "In1.Cu", "GND", 0.5, 0.5, 175.5, 109.5, priority=0)
    _add_zone_rect(b, nm, "In4.Cu", "GND", 0.5, 0.5, 175.5, 109.5, priority=0)
    _add_zone_rect(b, nm, "In6.Cu", "GND", 0.5, 0.5, 175.5, 109.5, priority=0)
    _add_zone_rect(b, nm, "B.Cu",   "GND", 0.5, 0.5, 175.5, 109.5, priority=0)
    _add_zone_rect(b, nm, "In3.Cu", "V48_BUS", 104.0, 4.0, 172.0, 104.0, priority=1)
    _add_zone_rect(b, nm, "In2.Cu", "BRK_SW", 112.0, 4.0, 160.0, 74.0, priority=2)
    _add_zone_rect(b, nm, "In5.Cu", "3V3_DIG", 4.0, 4.0, 102.0, 105.0, priority=1)
    # Non-overlapping B.Cu HV input islands
    _add_zone_rect(b, nm, "B.Cu", "V48_RAW", 108.0, 74.0, 170.0, 96.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "V58_CHG_DOCK", 125.0, 26.0, 174.0, 42.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "V58_CHG_FUSED", 108.0, 4.0, 134.0, 24.0, priority=2)

    for vx in (142.0, 155.0, 168.0):
        for vy in (44.0, 74.0, 102.0):
            kb.add_via(b, nm, vx, vy, "GND", size_mm=0.6, drill_mm=0.3)

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(dst_pcb), b)
    _patch_stackup_3oz(dst_pcb, 8)
    return _run_kelvin_and_checks(dst_pcb, dst_pro, dst_sch, "pelvic_hub_8l", "heavy_hub", ["V48_RAW", "V48_BUS", "V58_CHG_DOCK", "V58_CHG_FUSED", "BRK_SW"], max_sec=110)


def _place_fp_back(b: pcbnew.BOARD, nm: Dict[str, pcbnew.NETINFO_ITEM], lib: str, fp_name: str, ref: str, val: str, x_mm: float, y_mm: float, rot_deg: float = 0.0, pad_nets: Dict[str, str] | None = None) -> pcbnew.FOOTPRINT:
    """KiCad 10 safe back-side placement: b.Add(fp) first, THEN fp.Flip() (prevents null-board SIGSEGV)."""
    fp = kb.place_fp(b, nm, lib, fp_name, ref, val, x_mm, y_mm, rot_deg=rot_deg, pad_nets=pad_nets, back_side=False)
    fp.Flip(fp.GetPosition(), False)
    return fp


def build_heavy_joint_6l() -> Dict:
    """titanstride_h48_joint_6l: Ø114 / Ø32 mm annular, 6L 3 oz/2 oz, 12x 2P FETs, dual 40A fuse, 4x100uF_100V, 5x M5 lugs."""
    src_pcb = EXO_EDA / "gait_exo_joint_ring_6l.kicad_pcb"
    src_pro = EXO_EDA / "gait_exo_joint_ring_6l.kicad_pro"
    dst_pcb = EDA_DIR / "titanstride_h48_joint_6l.kicad_pcb"
    dst_pro = EDA_DIR / "titanstride_h48_joint_6l.kicad_pro"
    dst_sch = EDA_DIR / "titanstride_h48_joint_6l.kicad_sch"
    shutil.copy2(src_pro, dst_pro)

    b = _load_clean_base(src_pcb, dst_pcb)
    cx_new, cy_new = 60.0, 60.0
    kb.add_annular_outline(b, cx_new, cy_new, 114.0, 32.0)
    _add_inner_hole_keepout(b, cx_new, cy_new, 16.2)
    nm = _net_map(b)

    # Radially expand original (47, 47) annular layout into new (60, 60) Ø114/Ø32 ring
    cx_old, cy_old = 47.0, 47.0
    by_ref = {str(fp.GetReference()): fp for fp in b.GetFootprints()}
    for ref, fp in by_ref.items():
        pos = fp.GetPosition()
        dx = pos.x / 1e6 - cx_old
        dy = pos.y / 1e6 - cy_old
        r_old = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        if r_old < 0.1:
            r_new = r_old
        elif ref.startswith("J_") and ref not in ("J_SWD_MCU",):
            # Keep edge connectors flush along Ø114 outer perimeter (+10 mm outward)
            r_new = r_old + 10.0
        elif r_old <= 22.0:
            r_new = r_old + 4.5
        else:
            r_new = r_old + 8.5
        nx = cx_new + r_new * math.cos(ang)
        ny = cy_new + r_new * math.sin(ang)
        fp.SetPosition(pcbnew.VECTOR2I(mm(nx), mm(ny)))

    # Upgrade bulk caps to 100uF_100V and add 2 more on B.Cu (double-sided heavy thermal/low-ESL symmetry!)
    by_ref["C_48_BULK1"].SetValue("100uF_100V")
    by_ref["C_48_BULK2"].SetValue("100uF_100V")
    by_ref["J_PWR_48V"].SetValue("48V_IN_80A_M5_BUS")
    by_ref["J_PHASE_UVW"].SetValue("MOTOR_UVW_80A_M5_BUS")
    by_ref["C_TBRD"].SetPosition(pcbnew.VECTOR2I(mm(66.6), mm(17.8)))
    # Put 6 parallel MOSFETs + 6 gate resistors + 2 bulk caps + 2nd 40A fuse on EMPTY B.Cu directly under siblings!
    _place_fp_back(b, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK3", "100uF_100V", 18.0, 44.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    _place_fp_back(b, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK4", "100uF_100V", 20.0, 76.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    _place_fp_back(b, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-0456_0463_10.1x3.12mm", "F_48V_2", "40A_72VDC_0456", 24.0, 60.0, rot_deg=90.0, pad_nets={"1": "V48_RAW", "2": "V48_BUS"})

    par_specs = [
        ("Q_HA2", "R_GHA2", "PH_A", "V48_BUS", "G_HA2", "GHA_D", 40.8, 84.7),
        ("Q_LA2", "R_GLA2", "SH_A", "PH_A",    "G_LA2", "GLA_D", 42.1, 95.1),
        ("Q_HB2", "R_GHB2", "PH_B", "V48_BUS", "G_HB2", "GHB_D", 31.8, 86.3),
        ("Q_LB2", "R_GLB2", "SH_B", "PH_B",    "G_LB2", "GLB_D", 79.2, 84.7),
        ("Q_HC2", "R_GHC2", "PH_C", "V48_BUS", "G_HC2", "GHC_D", 77.9, 95.1),
        ("Q_LC2", "R_GLC2", "SH_C", "PH_C",    "G_LC2", "GLC_D", 88.2, 86.3),
    ]
    for qref, rgref, src_net, drn_net, gnet, drv_net, qx, qy in par_specs:
        _place_fp_back(
            b, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
            qref, "ISC036N10NM6", qx, qy, rot_deg=0.0,
            pad_nets={"1": src_net, "2": src_net, "3": src_net, "4": gnet, "5": drn_net},
        )
        _place_fp_back(
            b, nm, "Resistor_SMD.pretty", "R_0603_1608Metric",
            rgref, "10R", qx, qy - 4.8, rot_deg=0.0,
            pad_nets={"1": drv_net, "2": gnet},
        )

    # 5 heavy bolt-down M5 lugs placed at EXACT verified zero-overlap sites on Ø114/Ø32 (mind >= 5.5 mm to every pad!)
    for lref, lval, lx, ly, lnet in [
        ("J_LUG_48V_P", "M5_LUG_48V_P",  41.0, 47.2, "V48_RAW"),
        ("J_LUG_48V_N", "M5_LUG_GND",    38.0, 66.0, "GND"),
        ("J_LUG_PH_A",  "M5_LUG_PH_A",   60.0, 38.0, "PH_A"),
        ("J_LUG_PH_B",  "M5_LUG_PH_B",   73.1, 11.0, "PH_B"),
        ("J_LUG_PH_C",  "M5_LUG_PH_C",  104.0, 86.0, "PH_C"),
    ]:
        kb.place_fp(b, nm, "MountingHole.pretty", "MountingHole_5.3mm_M5_Pad_TopBottom", lref, lval, lx, ly, pad_nets={"1": lnet})

    # Clean internal solid planes (NO fragmented F.Cu GND flood!)
    _add_zone_annular_all(b, nm, "In1.Cu", "GND", cx_new, cy_new, 56.5, priority=0)
    _add_zone_annular_all(b, nm, "In4.Cu", "GND", cx_new, cy_new, 56.5, priority=0)
    _add_zone_annular_all(b, nm, "B.Cu",   "GND", cx_new, cy_new, 56.5, priority=0)
    _add_zone_annular_all(b, nm, "In2.Cu", "V48_BUS", cx_new, cy_new, 56.0, priority=0)
    _add_zone_annular_all(b, nm, "In3.Cu", "3V3_DIG", cx_new, cy_new, 55.5, priority=0)
    # Non-overlapping B.Cu high-current phase/input islands
    _add_zone_rect(b, nm, "B.Cu", "V48_RAW", 6.0, 38.0, 28.0, 72.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "PH_A",   26.0, 82.0, 48.0, 113.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "PH_B",   49.0, 82.0, 71.0, 114.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "PH_C",   72.0, 82.0, 94.0, 113.0, priority=2)

    for ang_deg in range(0, 360, 45):
        rad = math.radians(ang_deg)
        kb.add_via(b, nm, cx_new + 24.0 * math.cos(rad), cy_new + 24.0 * math.sin(rad), "GND", size_mm=0.6, drill_mm=0.3)

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(dst_pcb), b)
    _patch_stackup_3oz(dst_pcb, 6)
    return _run_kelvin_and_checks(dst_pcb, dst_pro, dst_sch, "joint_ring_6l", "heavy_joint", ["V48_RAW", "V48_BUS", "PH_A", "PH_B", "PH_C", "SH_A", "SH_B", "SH_C"], max_sec=120)


def build_heavy_bms_4l() -> Dict:
    """titanstride_h48_bms_4l: 176 x 100 mm, 4L 3 oz/2 oz, XT90PW-M + 4x M6 lugs + 4P CHG/DSG + 2x 1mR shunt + 80A MIDI fuse."""
    src_pcb = EXO_EDA / "gait_exo_bms_charger_4l.kicad_pcb"
    src_pro = EXO_EDA / "gait_exo_bms_charger_4l.kicad_pro"
    dst_pcb = EDA_DIR / "titanstride_h48_bms_4l.kicad_pcb"
    dst_pro = EDA_DIR / "titanstride_h48_bms_4l.kicad_pro"
    dst_sch = EDA_DIR / "titanstride_h48_bms_4l.kicad_sch"
    shutil.copy2(src_pro, dst_pro)

    b = _load_clean_base(src_pcb, dst_pcb)
    kb.add_rounded_rect_outline(b, 176.0, 100.0, 3.0)
    nm = _net_map(b)

    by_ref = {str(fp.GetReference()): fp for fp in b.GetFootprints()}
    # Keep original 0..124 layout intact (ZERO internal collisions!), push only J_CAN_BMS flush bottom
    by_ref["J_CAN_BMS"].SetPosition(pcbnew.VECTOR2I(mm(108.0), mm(95.2)))
    by_ref["J_CELL_48V"].SetPosition(pcbnew.VECTOR2I(mm(165.0), mm(26.0)))
    by_ref["F_CHG_IN"].SetValue("15A_100VDC_0463")

    # Replace F_PACK with genuine 80 A / 70 V DC MIDI 498 bolt-down fuse (vertical rot=90 deg, 30 mm M5 pitch!)
    f_nets = {pd.GetNumber(): str(pd.GetNetname()) for pd in by_ref["F_PACK"].Pads()}
    b.Remove(by_ref["F_PACK"])
    _make_midi_fuse_fp(b, nm, "F_PACK", "80A_70VDC_MIDI_498", 142.0, 26.0, f_nets.get("1", "CELL_48V"), f_nets.get("2", "PACK_FUSED"), rot_deg=-90.0)

    # Replace J_PACK_48V with AMASS XT90PW-M facing RIGHT (+X) outward
    b.Remove(by_ref["J_PACK_48V"])
    kb.place_fp(
        b, nm, "Connector_AMASS.pretty", "AMASS_XT90PW-M_1x02_P10.90mm_Horizontal",
        "J_PACK_48V", "XT90S_PACK_OUT_90A", 156.5, 76.0, rot_deg=-90.0,
        pad_nets={"1": "V48_OUT", "2": "GND", "MP": "GND"},
    )
    # 2nd 100uF_100V input bulk cap in open bottom-left bay
    kb.place_fp(b, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_IN_BLK2", "100uF_100V", 18.0, 86.0, pad_nets={"1": "V58_IN", "2": "GND"})

    # 4 heavy M6 bolt-down pack/cell lugs in open far-right bay
    for lref, lval, lx, ly, lnet in [
        ("J_CELL_POS", "M6_LUG_CELL_P", 165.0, 12.0, "CELL_48V"),
        ("J_CELL_NEG", "M6_LUG_CELL_N", 165.0, 40.0, "SHUNT_P"),
        ("J_OUT_POS",  "M6_LUG_OUT_P",  165.0, 56.0, "V48_OUT"),
        ("J_OUT_NEG",  "M6_LUG_OUT_N",  140.0, 91.0, "GND"),
    ]:
        kb.place_fp(b, nm, "MountingHole.pretty", "MountingHole_6.4mm_M6_Pad_TopBottom", lref, lval, lx, ly, pad_nets={"1": lnet})

    # Double BMS FETs: 4P CHG (Q_CHG1..4) + 4P DSG (Q_DSG1..4) in open bottom bay y=84
    for qref, qx, qy, dnet, gnet_src in [
        ("Q_DSG3", 46.0, 86.0, "PACK_FUSED", "BMS_DSG"),
        ("Q_DSG4", 58.0, 86.0, "PACK_FUSED", "BMS_DSG"),
        ("Q_CHG3", 70.0, 86.0, "V48_OUT",    "BMS_CHG"),
        ("Q_CHG4", 82.0, 86.0, "V48_OUT",    "BMS_CHG"),
    ]:
        g_loc = f"{qref}_G"
        kb.place_fp(
            b, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
            qref, "ISC036N10NM6", qx, qy, rot_deg=0.0,
            pad_nets={"1": "FET_MID", "2": "FET_MID", "3": "FET_MID", "4": g_loc, "5": dnet},
        )
        kb.place_fp(b, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_G_{qref[2:]}", "10R", qx, qy + 5.6, pad_nets={"1": gnet_src, "2": g_loc})

    # 2nd parallel 1 mΩ shunt (0.5 mΩ effective!) cleanly clear of F_PACK pad2 (142,41) & J_CELL_NEG (165,40)
    kb.place_fp(b, nm, "Resistor_SMD.pretty", "R_2512_6332Metric", "R_BMS_SHUNT2", "1mOhm_5W", 152.5, 43.0, pad_nets={"1": "SHUNT_P", "2": "GND"})

    # Clean non-overlapping 4L planes
    _add_zone_rect(b, nm, "In1.Cu", "GND", 0.5, 0.5, 175.5, 99.5, priority=0)
    _add_zone_rect(b, nm, "B.Cu",   "GND", 0.5, 0.5, 175.5, 99.5, priority=0)
    _add_zone_rect(b, nm, "In2.Cu", "PACK_FUSED", 40.0, 10.0, 154.0, 94.0, priority=1)
    _add_zone_rect(b, nm, "In2.Cu", "3V3_DIG",    4.0,  6.0,  38.0,  94.0, priority=2)
    # Non-overlapping B.Cu high-current islands
    _add_zone_rect(b, nm, "B.Cu", "V58_IN",   8.0,  22.0, 30.0, 94.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "FET_MID",  40.0, 40.0, 96.0, 94.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "CELL_48V", 104.0, 1.5, 172.0, 32.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "SHUNT_P",  126.0, 34.0, 172.0, 49.0, priority=2)
    _add_zone_rect(b, nm, "B.Cu", "V48_OUT",  102.0, 50.0, 172.0, 84.0, priority=2)

    for vx in (34.0, 98.0, 128.0, 144.0):
        for vy in (86.0, 94.0):
            kb.add_via(b, nm, vx, vy, "GND", size_mm=0.6, drill_mm=0.3)

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(str(dst_pcb), b)
    _patch_stackup_3oz(dst_pcb, 4)
    return _run_kelvin_and_checks(dst_pcb, dst_pro, dst_sch, "exo_bms_charger_4l", "heavy_bms", ["V58_RAW", "V58_IN", "V58_SNS", "V48_SNS", "CELL_48V", "PACK_FUSED", "FET_MID", "V48_OUT", "SHUNT_P", "CHG_SW1", "CHG_SW2"], max_sec=110)


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", choices=["all", "hub", "joint", "bms"], default="all")
    args = ap.parse_args()

    EDA_DIR.mkdir(parents=True, exist_ok=True)
    builders = {"hub": build_heavy_hub_8l, "joint": build_heavy_joint_6l, "bms": build_heavy_bms_4l}
    sum_path = EDA_DIR / "titanstride_h48_kicad_summary.json"
    existing = {}
    if sum_path.exists():
        for e in json.loads(sum_path.read_text(encoding="utf-8")):
            existing[e["board"]] = e
    targets = list(builders.keys()) if args.board == "all" else [args.board]
    for k in targets:
        res = builders[k]()
        existing[res["board"]] = res
    order = ["titanstride_h48_hub_8l", "titanstride_h48_joint_6l", "titanstride_h48_bms_4l"]
    summary = [existing[nm] for nm in order if nm in existing]
    sum_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Regenerate connector mating BOM using updated connector_mating_bom_generator.py
    if args.board in ("all", "bms"):
        subprocess.run([
            "python3", CONN_BOM,
            "--robot", "titanstride_h48",
            "--out-dir", str(EDA_DIR),
            "--repo-root", str(REPO_ROOT),
        ], check=False)
        gen_csv = EDA_DIR / "TITANSTRIDE_H48_CONNECTOR_MATING_PAIR_BOM.csv"
        if gen_csv.exists():
            shutil.copy2(gen_csv, EDA_DIR / "titanstride_h48_connector_mating_bom.csv")

    all_ok = len(summary) == 3 and all(
        s["drc_errors"] == 0 and s["drc_unconnected"] == 0 and s["erc_errors"] == 0
        and s["passive_ok"] and s["rev67_ok"] and s["heavy_scaling_ok"] and s["connectors_outward_ok"]
        for s in summary
    )
    print(f"\n[SUMMARY] boards={len(summary)}/3 all_ok={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
