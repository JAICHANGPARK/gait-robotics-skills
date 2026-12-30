#!/usr/bin/env python3
"""Build Upgraded 12-DOF Clinical Exoskeleton 4-Board Production Fire-Safe KiCad 10 Suite.

Full datasheet passives & protection on ALL 4 board families:
  1. gait_exo_pelvic_hub_8l  (136 x 96 mm, 8L, F_48V, 2x 100uF/63V bulk, LM5164 FB/RON/UVLO,
                              STM32H7 VCAP1/2 + VDDA ferrite + STO RC, LAN9252 R_BIAS + 4x49.9R,
                              USB-C ESD + CC, HMI SW_PWR/SW_MODE + 3 LEDs)
  2. gait_exo_joint_ring_6l  (OD 94 / ID 26 mm annular, 6L 2oz outer/power + 1oz inner hybrid, FULL 6-MOSFET 3-phase bridge
                              w/ 6x 10R gate + 6x 10k GS pull-downs, F_48V + SMDJ58CA + 4x10uF/100V,
                              3x1mOhm shunts + Kelvin RC, DRV8353RS C_CP/VCP/VGLS, G474 + Y_8MHz + NTC)
  3. gait_exo_foot_grf_4l    (82 x 44 mm, 4L, REF5025 VREF, 7.68MHz crystal, AVDD ferrite,
                              4-ch load-cell differential RC filters + 4x ESD, 4x 33R SPI damping)
  4. gait_exo_crutch_ui_2l   (56 x 28 mm, 2L, 4-button array STAND/WALK/SIT/PAUSE w/ pull-ups,
                              series R, RC debounce caps, 4x ESD TVS, 3 status LEDs + 330R)

Run with KiCad 10 bundled Python:
  ~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    build_exo12dof_kicad_suite.py [--preroute-only]
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import os
_TOOLS_DIR = os.environ.get("KICAD_TOOLS_DIR", str(Path(__file__).resolve().parents[3] / "_archive/tools"))
sys.path.insert(0, _TOOLS_DIR)
import kicad10_board_builder as kb
import power_via_stitcher as pvs
import pcbnew

OUT_DIR = Path("samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro")
KELVIN = str(Path.home() / "Applications/Kelvin.app/Contents/MacOS/kelvin")


def _save_with_pro(board: pcbnew.BOARD, stem: str, net_classes: dict, net_assign: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pcb_path = OUT_DIR / f"{stem}.kicad_pcb"
    pro_path = OUT_DIR / f"{stem}.kicad_pro"
    classes = [{
        "bus_width": 12, "clearance": 0.12, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25,
        "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10,
        "name": "Default", "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)",
        "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20, "wire_width": 6,
    }]
    for cname, cfg in net_classes.items():
        classes.append({
            "bus_width": 12, "clearance": cfg["clearance"], "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10,
            "name": cname, "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)",
            "track_width": cfg["track_width"], "via_diameter": cfg["via_diameter"], "via_drill": cfg["via_drill"], "wire_width": 6,
        })
    pro_path.write_text(json.dumps({
        "board": {"design_settings": {"rules": {"min_clearance": 0.12, "min_hole_clearance": 0.18, "min_hole_to_hole": 0.20, "min_track_width": 0.12, "min_via_diameter": 0.40, "min_via_annular_width": 0.08, "min_through_hole_diameter": 0.20}}},
        "net_settings": {"classes": classes, "meta": {"version": 3}, "netclass_assignments": net_assign},
        "meta": {"filename": f"{stem}.kicad_pro", "version": 1},
    }, indent=2), encoding="utf-8")
    pcbnew.SaveBoard(str(pcb_path), board)
    return pcb_path


def _run_drc(pcb_path: Path, out_json: Path) -> dict:
    subprocess.run([kb.KICAD_CLI, "pcb", "drc", "--severity-all", "--refill-zones", "--format", "json", "--output", str(out_json), str(pcb_path)], check=False)
    rep = json.loads(out_json.read_text(encoding="utf-8"))
    errs = [v for v in rep.get("violations", []) if v.get("severity") == "error"]
    warns = [v for v in rep.get("violations", []) if v.get("severity") == "warning"]
    unc = rep.get("unconnected_items", [])
    return {
        "errors": len(errs), "warnings": len(warns), "unconnected": len(unc),
        "sample_errors": [(v.get("type"), [i.get("description") for i in v.get("items", [])]) for v in errs[:10]],
        "sample_unc": [u.get("description") for u in unc[:8]],
    }


def _assert_no_pads_in_keepouts(board: pcbnew.BOARD, stem: str) -> list[str]:
    """Shift-left pre-route guard: fail fast if any copper pad sits inside a track-prohibited keepout."""
    violations: list[str] = []
    keepouts = []
    for z in board.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            bb = z.GetBoundingBox()
            keepouts.append((
                bb.GetLeft() / 1e6, bb.GetTop() / 1e6,
                bb.GetRight() / 1e6, bb.GetBottom() / 1e6,
                set(z.GetLayerSet().Seq()),
            ))
    if not keepouts:
        return violations
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            pp = pad.GetPosition()
            px, py = pp.x / 1e6, pp.y / 1e6
            pad_layers = set(pad.GetLayerSet().Seq())
            for x0, y0, x1, y1, k_layers in keepouts:
                if not (pad_layers & k_layers):
                    continue
                if x0 < px < x1 and y0 < py < y1:
                    msg = (
                        f"[{stem}] SHIFT-LEFT KEEPOUT VIOLATION: {ref}.{pad.GetNumber()} "
                        f"({px:.2f},{py:.2f}) inside keepout ({x0:.1f},{y0:.1f})-({x1:.1f},{y1:.1f})"
                    )
                    print(msg)
                    violations.append(msg)
    if violations:
        raise RuntimeError(f"[{stem}] {len(violations)} pad(s) inside track-prohibited keepout; aborting before Kelvin autoroute.")
    return violations


def _kelvin_route_and_polish(
    pcb: Path,
    stem: str,
    n_layers: int,
    cu_outer: float,
    cu_inner: float,
    priority_nets: list[str],
    stitch_nets: list[str],
    drc_json: Path,
) -> dict:
    """Global shove+retry route (DiffPair netclass respected) -> optimize-tracks -> Option A safe power via stitch."""
    r_k = subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(pcb)], capture_output=True, text=True, check=False)
    print(f"[{stem}] Kelvin autoroute RC={r_k.returncode}")
    if r_k.stdout:
        print("   " + r_k.stdout.strip().replace("\n", " | ")[:220])
    r_o = subprocess.run([KELVIN, "pcb", "optimize-tracks", "--effort", "full", "--force", str(pcb)], capture_output=True, text=True, check=False)
    print(f"[{stem}] Kelvin optimize-tracks RC={r_o.returncode}")
    if r_o.stdout:
        print("   " + r_o.stdout.strip().replace("\n", " | ")[:220])
    r_fix = subprocess.run([KELVIN, "pcb", "autoroute", "--shove", "--retry", "--force", str(pcb)], capture_output=True, text=True, check=False)
    if r_fix.returncode != 0:
        print(f"[{stem}] Kelvin post-opt top-up RC={r_fix.returncode}")
    max_v = 8 if stem == "gait_exo_joint_ring_6l" else 10
    post = pvs.stitch_power_vias_safe(pcb, stitch_nets, n_layers, cu_outer, cu_inner, drc_json, max_vias_per_net=max_v)
    print(f"[{stem}] After stitch-safe: err={post['errors']} warn={post['warnings']} unc={post['unconnected']} dangling={post['via_dangling']}")
    return post


def _finalize(board: pcbnew.BOARD, stem: str, layers: list[str], ncls: dict, nassign: dict, preroute_only: bool, priority_nets: list[str] | None = None, stitch_nets: list[str] | None = None) -> dict:
    _assert_no_pads_in_keepouts(board, stem)
    unr = _save_with_pro(board, f"{stem}_unrouted", ncls, nassign)
    pre = _run_drc(unr, OUT_DIR / f"{stem}_preroute_drc.json")
    non_th = [e for e in pre["sample_errors"] if e[0] != "starved_thermal"]
    print(f"[{stem}] PRE-ROUTE ({len(list(board.GetFootprints()))} FPs): err={pre['errors']} (non-th sample={len(non_th)}), warn={pre['warnings']}, unc={pre['unconnected']}")
    for t, items in non_th:
        print(f"   {t}: {items}")
    if preroute_only:
        return {"board": stem, "footprints": len(list(board.GetFootprints())), "preroute": pre}

    pcb = _save_with_pro(board, stem, ncls, nassign)
    rb_pre = pcbnew.LoadBoard(str(pcb))
    for z in rb_pre.Zones():
        layer_set = z.GetLayerSet()
        if layer_set.Contains(pcbnew.F_Cu) or layer_set.Contains(pcbnew.B_Cu):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.SaveBoard(str(pcb), rb_pre)
    drc_json = OUT_DIR / f"{stem}_drc.json"
    post = _kelvin_route_and_polish(
        pcb, stem, len(layers), 2.0, 1.0,
        priority_nets or [], stitch_nets or [], drc_json,
    )
    rb = pcbnew.LoadBoard(str(pcb))
    kb.write_production_bom(rb, OUT_DIR / f"{stem}_bom.csv")

    gdir = OUT_DIR / "fab_gerbers" / stem
    gdir.mkdir(parents=True, exist_ok=True)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "gerbers", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--output", str(gdir / f"{stem}_pos.csv"), str(pcb)], check=False)

    n_tr = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_via = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_VIA")
    res = {
        "board": stem, "layers": len(layers), "pcb_out": str(pcb),
        "footprints": len(list(rb.GetFootprints())), "nets": rb.GetNetCount(),
        "tracks": n_tr, "vias": n_via, "zones": len(list(rb.Zones())),
        "error_count": post["errors"], "warning_count": post["warnings"], "unconnected_count": post["unconnected"],
        "passed": post["errors"] == 0 and post["unconnected"] == 0,
        "sample_errors": post["sample_errors"],
        "gerber_files": len(list(gdir.iterdir())),
    }
    print(f"[{stem}] POST-ROUTE: FPs={res['footprints']} nets={res['nets']} tr={n_tr} via={n_via} err={post['errors']} warn={post['warnings']} unc={post['unconnected']}")
    return res


def build_pelvic_hub_8l():
    W, H = 136.0, 96.0
    board = kb.make_board(n_copper=8, thickness_mm=1.6)
    nm: dict = {}
    kb.add_rounded_rect_outline(board, W, H, r_mm=3.0)
    layers = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"]
    kb.add_keepout_rect(board, layers, 7.0, 0.2, 20.0, 6.0)
    kb.add_keepout_rect(board, layers, 98.0, 6.0, 101.5, H - 6.0)  # 2xMOPP slot

    for ref, x, y in [("H1", 5.0, 5.0), ("H2", W - 5.0, 5.0), ("H3", 5.0, H - 5.0), ("H4", W - 5.0, H - 5.0)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_3.2mm_M3_Pad_TopBottom", ref, "M3", x, y, pad_nets={"1": "GND"}, default_net="GND")

    # Board-edge connectors
    # Chassis 48V PDB (XT90 60A MIDI fuse) feeds W2/W3 AWG12 35A leg trunks directly;
    # this XT60 branch supplies ONLY the 15A PelvicHub-8L logic/chopper/aux rail.
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT60-M_1x02_P7.20mm_Vertical",
                "J_BAT", "XT60_48V_HUB_15A", 122.0, 78.0, pad_nets={"1": "V48_RAW", "2": "GND"})
    # External IEC 60601-1 2xMOPP 58V DC charging dock (no bare 220V AC mains inside wearable backpack!)
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
                "J_CHG_DOCK", "58V_MED_DOCK", 129.0, 30.2, rot_deg=90.0, pad_nets={"1": "V58_CHG_DOCK", "2": "STO_CHG_LOCK", "3": "GND"})
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-451_453",
                "F_CHG", "15A_72VDC_0463", 116.5, 22.0, pad_nets={"1": "V58_CHG_DOCK", "2": "V58_CHG_FUSED"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC",
                "D_CHG_TVS", "SMDJ60A", 116.5, 31.0, pad_nets={"1": "V58_CHG_FUSED", "2": "GND"})
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
                "J_CHG_OUT", "58V_TO_BMS", 112.0, 8.8, rot_deg=180.0, pad_nets={"1": "V58_CHG_FUSED", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_V1", "200k", 108.0, 26.0, pad_nets={"1": "V58_CHG_FUSED", "2": "V58_DOCK_ADC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHG_V2", "10k", 108.0, 27.8, pad_nets={"1": "V58_DOCK_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CHG_V", "100nF", 108.0, 29.6, pad_nets={"1": "V58_DOCK_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CHGLK", "10k", 108.0, 20.0, pad_nets={"1": "3V3_DIG", "2": "STO_CHG_LOCK"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CHGLK", "100nF", 108.0, 22.0, pad_nets={"1": "STO_CHG_LOCK", "2": "GND"})
    kb.place_fp(board, nm, "Connector_RJ.pretty", "RJ45_Abracon_ARJP11A-MA_Horizontal",
                "J_ETH1", "ECAT_IN", 21.2, 65.5, rot_deg=-90.0, pad_nets={
                    "1": "ETH_TXP", "2": "ETH_TXN", "3": "ETH_RXP", "6": "ETH_RXN",
                    "4": "3V3_DIG", "5": "3V3_DIG", "7": "GND", "8": "GND", "SH": "GND",
                }, default_net="GND")
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
                "J_ESTOP", "DUAL_NC_STO", 42.0, 90.0, rot_deg=0.0, pad_nets={
                    "1": "3V3_DIG", "2": "STO_A_RAW", "3": "3V3_DIG", "4": "STO_B_RAW", "5": "GND", "6": "GND", "MP": "GND",
                })
    # Dual-mode CrutchUI-2L RS-485 port (5V/GND/A/B): compatible with BOTH clip-on Smart Crutch pod
    # AND handheld pendant OR unplugged w/ IP54 cap + plain passive crutches (470R fail-safe bias holds idle-high).
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_CRUTCH", "CRUTCH_RS485_5V", 62.0, 91.5, rot_deg=0.0, pad_nets={
                    "1": "5V_CRUTCH_F", "2": "GND", "3": "RS485_A", "4": "RS485_B", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_CRUTCH", "500mA_PTC", 55.5, 81.5, pad_nets={"1": "5V", "2": "5V_CRUTCH_F"})
    # RS-485 Transceiver (THVD1450DR) + ESD + 120R end term + TI-verified 470R (3.3V) fail-safe bias + DE pulldown
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_RS485", "THVD1450DR", 58.0, 76.5, pad_nets={
                    "1": "CRUTCH_RX", "2": "CRUTCH_DE", "3": "CRUTCH_DE", "4": "CRUTCH_TX",
                    "5": "GND", "6": "RS485_A", "7": "RS485_B", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_485", "100nF", 53.0, 76.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_DE", "10k", 53.0, 78.3, pad_nets={"1": "CRUTCH_DE", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_485_ESD", "SM712", 62.0, 84.5, pad_nets={"1": "RS485_A", "2": "RS485_B", "3": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_T", "120R", 63.5, 76.5, pad_nets={"1": "RS485_A", "2": "RS485_B"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_PU", "470R", 63.5, 78.3, pad_nets={"1": "3V3_DIG", "2": "RS485_A"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_PD", "470R", 63.5, 80.1, pad_nets={"1": "RS485_B", "2": "GND"})

    # Dual CAN-FD 5 Mbps Leg Trunks (L/R) — Connector on TOP edge facing outward (-Y) -> PESD2CAN -> ACM2012 CMC -> Split 60.4+60.4R+4.7nF -> TCAN1044V
    for side, cy_can, j_x, tx_n, rx_n in [("L", 12.2, 80.5, "CANL_TX", "CANL_RX"), ("R", 24.2, 92.0, "CANR_TX", "CANR_RX")]:
        kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", f"U_CAN_{side}", "TCAN1044VDRQ1", 72.0, cy_can, pad_nets={
            "1": tx_n, "2": "GND", "3": "5V", "4": rx_n, "5": "3V3_DIG", "6": f"CAN{side}_L", "7": f"CAN{side}_H", "8": f"CAN{side}_STB",
        })
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_CAN{side}_STB", "10k", 66.5, cy_can + 3.4, pad_nets={"1": f"CAN{side}_STB", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_CAN_{side}1", "100nF", 66.5, cy_can - 1.5, pad_nets={"1": "5V", "2": "GND"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_CAN_{side}2", "100nF", 66.5, cy_can + 1.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_CT_{side}1", "60.4R", 78.2, cy_can - 1.8, pad_nets={"1": f"CAN{side}_H", "2": f"CAN{side}_SP"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_CT_{side}2", "60.4R", 78.2, cy_can, pad_nets={"1": f"CAN{side}_L", "2": f"CAN{side}_SP"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_CT_{side}", "4.7nF", 78.2, cy_can + 1.8, pad_nets={"1": f"CAN{side}_SP", "2": "GND"})
        kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_CommonModeChoke_Coilank_ACM2012", f"L_CMC_{side}", "ACM2012", 83.2, cy_can, pad_nets={
            "1": f"CAN{side}_HX", "2": f"CAN{side}_LX", "3": f"CAN{side}_L", "4": f"CAN{side}_H",
        })
        kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", f"D_CAN_{side}", "PESD2CAN", 87.8, cy_can, pad_nets={
            "1": f"CAN{side}_HX", "2": f"CAN{side}_LX", "3": "GND",
        })
        kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", f"J_CAN_{side}", f"CANFD_{side}", j_x, 4.2, rot_deg=180.0, pad_nets={
            "1": f"CAN{side}_HX", "2": f"CAN{side}_LX", "3": "STO_A_IN", "4": "GND", "MP": "GND",
        })
    # Visible 3D USB-C Receptacle (GCT USB4105 w/ KiCad 10 STEP 3D model, opening flush with West X=0)
    kb.place_fp(board, nm, "Connector_USB.pretty", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
                "J_USBC", "USB_C_DIAG", 3.8, 35.2, rot_deg=-90.0, pad_nets={
                    "A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "SH": "GND",
                    "A4": "VBUS_USB_IN", "B4": "VBUS_USB_IN", "A9": "VBUS_USB_IN", "B9": "VBUS_USB_IN",
                    "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
                    "A8": "NC", "B8": "NC",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_USB_ESD", "USBLC6-2SC6", 13.5, 35.8, pad_nets={"1": "USB_DP", "2": "GND", "3": "USB_DM", "4": "USB_DM", "5": "VBUS_USB_IN", "6": "USB_DP"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA",
                "D_USB_OR", "SS34", 18.8, 34.8, rot_deg=90.0, pad_nets={"1": "5V", "2": "VBUS_USB_IN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_USB_IN", "1uF", 18.8, 29.8, pad_nets={"1": "VBUS_USB_IN", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CC1", "5.1k", 13.5, 31.4, pad_nets={"1": "USB_CC1", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CC2", "5.1k", 13.5, 33.2, pad_nets={"1": "USB_CC2", "2": "GND"})

    # Cost-Optimized Storage: Populated Primary microSD + DNP Optional SOIC-8 Pad ($0 base BOM!)
    # Removable microSD Push-Push Slot (Hirose DM3AT w/ KiCad 10 STEP 3D model, opening faces West X=0)
    kb.place_fp(board, nm, "Connector_Card.pretty", "microSD_HC_Hirose_DM3AT-SF-PEJM5",
                "J_MSD", "MICROSD_PRIMARY", 10.4, 49.0, rot_deg=-90.0, pad_nets={
                    "1": "SD_D2", "2": "SD_D3", "3": "SD_CMD", "4": "3V3_DIG",
                    "5": "SD_CLK_R", "6": "GND", "7": "SD_D0", "8": "SD_D1",
                    "9": "SD_CD_N", "10": "GND", "SH": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SD_CLK", "33R", 22.8, 52.0, pad_nets={"1": "SD_CLK", "2": "SD_CLK_R"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SD_CMD", "10k", 22.8, 53.8, pad_nets={"1": "3V3_DIG", "2": "SD_CMD"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SD_CD", "10k", 22.8, 55.6, pad_nets={"1": "3V3_DIG", "2": "SD_CD_N"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SD_ESD", "USBLC6-4SC6", 23.6, 39.2, pad_nets={
                    "1": "SD_D0", "2": "GND", "3": "SD_D1", "4": "SD_D2", "5": "3V3_DIG", "6": "SD_D3",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_SD_1", "100nF", 22.8, 43.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_SD_HOLD", "47uF_HOLD", 28.0, 79.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # Per-Board & Lumbar Skin Temperature Monitoring (docs/23: TMP1075 Hub + TMP117 Skin + External L/R Probe Header)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_TEMP_HUB", "TMP1075_0x48", 36.0, 31.5, pad_nets={
                    "1": "I2C_MAG_SDA", "2": "I2C_MAG_SCL", "3": "TEMP_ALERT_N", "4": "GND",
                    "5": "GND", "6": "GND", "7": "GND", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_THUB", "100nF", 41.2, 30.6, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_TALRT", "10k", 41.2, 32.4, pad_nets={"1": "3V3_DIG", "2": "TEMP_ALERT_N"})

    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "U_TEMP_SKIN", "TMP117_0x49", 36.0, 24.5, pad_nets={
                    "1": "I2C_MAG_SCL", "2": "GND", "3": "TEMP_ALERT_N",
                    "4": "GND", "5": "3V3_DIG", "6": "I2C_MAG_SDA",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_TSKIN", "100nF", 40.5, 24.5, pad_nets={"1": "3V3_DIG", "2": "GND"})

    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_TEMP_SKIN", "TMP117_SKIN_LR", 36.0, 5.2, rot_deg=180.0, pad_nets={
                    "1": "3V3_TSKIN_F", "2": "GND", "3": "I2C_MAG_SCL", "4": "I2C_MAG_SDA", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_TSKIN", "200mA_PTC", 35.0, 11.0, pad_nets={"1": "3V3_DIG", "2": "3V3_TSKIN_F"})

    # Optional Unpopulated (DNP) SOIC-8 Pad for future SPI FRAM / Flash ($0 base BOM!)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_FRAM", "DNP_OPT_FRAM", 50.5, 65.5, pad_nets={
                    "1": "FRAM_CS_N", "2": "FRAM_MISO", "3": "3V3_DIG", "4": "GND",
                    "5": "FRAM_MOSI", "6": "FRAM_SCK", "7": "3V3_DIG", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FRAM_CS", "10k", 45.2, 65.5, pad_nets={"1": "3V3_DIG", "2": "FRAM_CS_N"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_FRAM", "100nF", 55.8, 65.5, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # NW BLE 5.3 module (Raytac MDBT50Q-1MV2 w/ integrated PCB antenna — matches Raytac_MDBT50Q!) + ISOLATED J_SWD_RF + LDO
    kb.place_fp(board, nm, "RF_Module.pretty", "Raytac_MDBT50Q",
                "U_RF", "MDBT50Q-1MV2", 15.8, 14.5, pad_nets={
                    "1": "GND", "2": "GND", "15": "GND", "33": "GND", "55": "GND",
                    "28": "3V3_RF", "30": "3V3_RF", "17": "BLE_WAKE", "18": "BLE_TX_R", "19": "BLE_RX_R", "20": "BLE_RTS", "21": "BLE_CTS",
                    "40": "RF_NRST", "51": "RF_SWDIO", "53": "RF_SWCLK",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RF_RST", "10k", 24.5, 24.5, pad_nets={"1": "3V3_RF", "2": "RF_NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_RF_RST", "100nF", 24.5, 26.3, pad_nets={"1": "RF_NRST", "2": "GND"})
    kb.place_fp(board, nm, "Connector.pretty", "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "J_SWD_RF", "TC2030_NRF52", 26.0, 14.5, pad_nets={"1": "3V3_RF", "2": "RF_SWDIO_HDR", "3": "RF_NRST", "4": "RF_SWCLK_HDR", "5": "GND", "6": "NC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RF_SWDIO", "33R", 26.0, 19.5, pad_nets={"1": "RF_SWDIO_HDR", "2": "RF_SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RF_SWCLK", "33R", 26.0, 21.3, pad_nets={"1": "RF_SWCLK_HDR", "2": "RF_SWCLK"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6", "D_RF_SWD_ESD", "USBLC6-4SC6", 30.5, 19.5, pad_nets={
        "1": "RF_SWDIO_HDR", "2": "GND", "3": "RF_SWCLK_HDR",
        "4": "RF_NRST", "5": "3V3_RF", "6": "RF_NRST",
    })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_RFLDO", "TPS7A2033", 14.0, 27.0, pad_nets={"1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_RF"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_RF1", "1uF", 9.6, 27.0, rot_deg=90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_RF2", "1uF", 18.4, 27.0, rot_deg=90.0, pad_nets={"1": "3V3_RF", "2": "GND"})

    # STM32H743 (EXACT DS12110 LQFP-100: VBAT=6, VSS=10/19/26/49/74/99, VDD=11/27/50/75/100, VREF+=20, VDDA=21, VCAP=48/73, USB=70/71)
    kb.place_fp(board, nm, "Package_QFP.pretty", "LQFP-100_14x14mm_P0.5mm",
                "U_H7", "STM32H743VIT6", 54.0, 44.0, pad_nets={
                    "6": "3V3_DIG", "11": "3V3_DIG", "27": "3V3_DIG", "50": "3V3_DIG", "75": "3V3_DIG", "100": "3V3_DIG",
                    "20": "VDDA", "21": "VDDA",
                    "10": "GND", "19": "GND", "26": "GND", "49": "GND", "74": "GND", "99": "GND",
                    "8": "OSC32_IN", "9": "OSC32_OUT",
                    "48": "VCAP1", "73": "VCAP2", "94": "BOOT0",
                    "12": "OSC_IN", "13": "OSC_OUT_MCU", "14": "NRST", "17": "V58_DOCK_ADC", "72": "SWDIO", "76": "SWCLK", "89": "SWO",
                    "22": "BLE_TX", "25": "BLE_RX", "23": "BLE_CTS", "16": "BLE_RTS", "24": "BLE_WAKE",
                    "30": "CRUTCH_TX", "31": "CRUTCH_RX", "32": "CRUTCH_DE",
                    "81": "CANL_TX", "82": "CANL_RX", "83": "CANR_TX", "84": "CANR_RX",
                    "40": "IMU_SCK", "41": "IMU_MISO", "42": "IMU_MOSI", "43": "IMU_CS_N", "44": "IMU_INT1",
                    "46": "I2C_MAG_SCL", "47": "I2C_MAG_SDA", "45": "MAG_INT",
                    "55": "ECAT_SCK", "56": "ECAT_MISO", "57": "ECAT_MOSI", "58": "ECAT_CS",
                    "60": "STO_A_IN", "61": "STO_B_IN", "62": "STO_CHG_LOCK", "70": "USB_DM", "71": "USB_DP",
                    "68": "V48_ADC", "69": "SW_PWR_N", "64": "SW_MODE_N", "65": "PWR_KILL",
                    "77": "MCU_LED_STAT", "78": "MCU_LED_FLT", "79": "SW_ARM_N", "80": "BRK_STAT",
                    "85": "TEMP_ALERT_N",
                    "86": "BTN_STAND_N", "87": "BTN_WALK_N", "88": "BTN_SIT_N",
                    "90": "BTN_PAUSE_N", "91": "MCU_HMI_LED", "92": "CUFF_BUCKLE_SW",
                    "33": "SD_CLK", "34": "SD_CMD", "35": "SD_D0", "36": "SD_D1",
                    "37": "SD_D2", "38": "SD_D3", "39": "SD_CD_N",
                    "51": "FRAM_SCK", "52": "FRAM_MISO", "53": "FRAM_MOSI", "54": "FRAM_CS_N",
                })
    for ref, dx, dy in [("C_H1", -9.8, -5.0), ("C_H2", 9.8, -5.0), ("C_H3", -9.8, 5.0), ("C_H4", 9.8, 5.0)]:
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", ref, "100nF", 54.0 + dx, 44.0 + dy, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VCAP1", "2.2uF", 50.0, 54.0, pad_nets={"1": "VCAP1", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VCAP2", "2.2uF", 58.0, 54.0, pad_nets={"1": "VCAP2", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_VDDA", "600R", 65.5, 42.0, pad_nets={"1": "3V3_DIG", "2": "VDDA"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA1", "1uF", 65.5, 44.2, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA2", "100nF", 65.5, 46.0, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y1", "25MHz", 55.5, 33.0, pad_nets={"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_X1", "18pF", 54.5, 29.8, pad_nets={"1": "OSC_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_X2", "18pF", 57.8, 29.8, pad_nets={"1": "OSC_OUT", "2": "GND"})
    # ST AN2867 HSE drive-limiting damping resistor (OSC_OUT) + 32.768 kHz LSE RTC crystal (DS12110 Pins 8/9)
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_OSC_EXT", "220R", 59.5, 33.0, pad_nets={"1": "OSC_OUT_MCU", "2": "OSC_OUT"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3215-2Pin_3.2x1.5mm", "Y_LSE", "32.768kHz", 49.5, 32.8, pad_nets={"1": "OSC32_IN", "2": "OSC32_OUT"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_LSE1", "12pF", 48.0, 29.8, pad_nets={"1": "OSC32_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_LSE2", "12pF", 51.2, 29.8, pad_nets={"1": "OSC32_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NRST", "10k", 44.0, 34.5, pad_nets={"1": "3V3_DIG", "2": "NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NRST", "100nF", 44.0, 36.3, pad_nets={"1": "NRST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BOOT0", "10k", 63.5, 34.5, pad_nets={"1": "BOOT0", "2": "GND"})
    # Dual-NC Fail-Safe STO RC filters + pull-downs (NC open / cable cut -> LOW!)
    for ref_r, ref_c, ref_pd, x, raw, clean in [("R_STO_A", "C_STO_A", "R_STO_A_PD", 42.0, "STO_A_RAW", "STO_A_IN"), ("R_STO_B", "C_STO_B", "R_STO_B_PD", 48.0, "STO_B_RAW", "STO_B_IN")]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref_r, "10k", x, 80.5, pad_nets={"1": raw, "2": clean})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", ref_c, "100nF", x, 82.5, pad_nets={"1": clean, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", ref_pd, "10k", x, 84.3, pad_nets={"1": clean, "2": "GND"})

    # LAN9252 (EXACT Microchip DS00001909 TQFP-64-1EP: EPAD=65, VDDCR=6/24/38, SO=13, SI=17, SCK=19, SCS#=21, RBIAS=57)
    kb.place_fp(board, nm, "Package_QFP.pretty", "TQFP-64-1EP_10x10mm_P0.5mm_EP5.305x5.305mm",
                "U_ECAT", "LAN9252", 34.0, 58.0, pad_nets={
                    "1": "EXI", "2": "EXO_IC",
                    "6": "ECAT_VDDCR", "24": "ECAT_VDDCR", "38": "ECAT_VDDCR",
                    "10": "3V3_DIG", "34": "3V3_DIG", "46": "3V3_DIG", "61": "3V3_DIG",
                    "57": "ECAT_BIAS", "65": "GND",
                    "11": "ECAT_RST_N",
                    "13": "ECAT_MISO_R", "17": "ECAT_MOSI_R", "19": "ECAT_SCK_R", "21": "ECAT_CS_R",
                    "42": "ECAT_EESDA", "43": "ECAT_EESCL", "45": "ECAT_E2PSIZE",
                    "52": "ETH_TXN", "53": "ETH_TXP", "54": "ETH_RXN", "55": "ETH_RXP",
                })
    kb.add_thermal_via_array(board, nm, 34.0, 58.0, nx=3, ny=3, pitch_mm=1.2, net_name="GND", size_mm=0.45, drill_mm=0.22)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_EE", "24AA16T-I/SN", 16.5, 86.2, pad_nets={
                    "1": "GND", "2": "GND", "3": "GND", "4": "GND",
                    "5": "ECAT_EESDA", "6": "ECAT_EESCL", "7": "GND", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_EE", "100nF", 11.0, 86.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_EESDA", "4.7k", 22.5, 84.8, pad_nets={"1": "3V3_DIG", "2": "ECAT_EESDA"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_EESCL", "4.7k", 22.5, 86.6, pad_nets={"1": "3V3_DIG", "2": "ECAT_EESCL"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_ECAT_RST", "10k", 27.5, 84.8, pad_nets={"1": "3V3_DIG", "2": "ECAT_RST_N"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_ECAT_RST", "100nF", 27.5, 86.6, pad_nets={"1": "ECAT_RST_N", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_E2PSIZE", "4.7k", 27.5, 88.4, pad_nets={"1": "ECAT_E2PSIZE", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_EC1", "100nF", 26.2, 56.0, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_EC2", "100nF", 41.8, 56.0, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VDDCR", "100nF", 26.2, 60.5, rot_deg=90.0, pad_nets={"1": "ECAT_VDDCR", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_VDDCR2", "10uF", 26.2, 66.2, pad_nets={"1": "ECAT_VDDCR", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BIAS", "12.1k_1%", 41.8, 60.5, pad_nets={"1": "ECAT_BIAS", "2": "GND"})
    for idx, (net_e, x) in enumerate([("ETH_TXP", 27.0), ("ETH_TXN", 30.0), ("ETH_RXP", 33.0), ("ETH_RXN", 36.0)], 1):
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_ETH{idx}", "49.9R", x, 69.5, pad_nets={"1": net_e, "2": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_ETH1", "100nF", 27.5, 72.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_ETH2", "100nF", 32.0, 72.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_ETH_CT", "100nF", 36.2, 72.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_ECAT", "25MHz", 27.5, 50.5, pad_nets={"1": "EXI", "2": "GND", "3": "EXO", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_EX1", "18pF", 25.8, 47.6, pad_nets={"1": "EXI", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_EX2", "18pF", 29.2, 47.6, pad_nets={"1": "EXO", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_EX_EXT", "220R", 31.8, 50.5, pad_nets={"1": "EXO_IC", "2": "EXO"})

    # SWD & ECAT/BLE series damping resistors (signal integrity + clear of C_H1/C_H3/U_ECAT)
    for idx, (n1, n2, x, y) in enumerate([
        ("ECAT_SCK", "ECAT_SCK_R", 36.0, 41.0),
        ("ECAT_MISO", "ECAT_MISO_R", 36.0, 42.8),
        ("ECAT_MOSI", "ECAT_MOSI_R", 36.0, 44.6),
        ("ECAT_CS", "ECAT_CS_R", 36.0, 46.4),
        ("BLE_TX", "BLE_TX_R", 34.0, 20.5),
        ("BLE_RX", "BLE_RX_R", 34.0, 22.3),
    ], 1):
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_SER{idx}", "33R", x, y, pad_nets={"1": n1, "2": n2})

    # ARM Cortex-M 10-Pin 1.27mm SWD Header (Rev 4.5: 33R damping, 10k PU/PD, USBLC6-4SC6 ESD) + BOOT0 Jumper + Onboard HMI
    # + External Backpack Panel Control Breakout (J_HMI_PANEL, 8P JST-GH, 5 dedicated STM32H743 GPIOs: PD5/PD6/PD7/PB4/PB5)
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", 82.0, 72.2, pad_nets={
        "1": "3V3_DIG", "2": "SWDIO_HDR", "3": "GND", "4": "SWCLK_HDR", "5": "GND",
        "6": "SWO", "7": "NC", "8": "NC", "9": "GND", "10": "NRST",
    })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWDIO", "33R", 75.5, 69.5, pad_nets={"1": "SWDIO_HDR", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWCLK", "33R", 75.5, 71.3, pad_nets={"1": "SWCLK_HDR", "2": "SWCLK"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PU", "10k", 75.5, 73.1, pad_nets={"1": "3V3_DIG", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PD", "10k", 75.5, 74.9, pad_nets={"1": "SWCLK", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", 70.5, 72.2, pad_nets={
                    "1": "SWDIO_HDR", "2": "GND", "3": "SWCLK_HDR",
                    "4": "SWO", "5": "3V3_DIG", "6": "NRST",
                })
    kb.place_fp(board, nm, "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical", "J_BOOT0", "BOOT0_DFU", 68.5, 34.5, pad_nets={"1": "3V3_DIG", "2": "BOOT0"})
    # Rev 3.2 Onboard HMI: SW_PWR, SW_MODE, SW_ARM + 10k PU + 100nF + 1k series R + USBLC6 ESD
    for sref, sval, raw_n, mcu_n, r_pu, c_db, r_sr, bx in [
        ("SW_PWR", "PWR", "SW_PWR_R", "SW_PWR_N", "R_SW1", "C_SW1", "R_SWS1", 72.0),
        ("SW_MODE", "MODE", "SW_MODE_R", "SW_MODE_N", "R_SW2", "C_SW2", "R_SWS2", 81.5),
        ("SW_ARM", "ARM", "SW_ARM_R", "SW_ARM_N", "R_SW3", "C_SW3", "R_SWS3", 91.0),
    ]:
        kb.place_fp(board, nm, "Button_Switch_SMD.pretty", "SW_SPST_B3U-1000P", sref, sval, bx, 66.0, pad_nets={"1": raw_n, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", r_pu, "10k", bx, 62.0, pad_nets={"1": "3V3_DIG", "2": raw_n})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", c_db, "100nF", bx, 60.2, pad_nets={"1": raw_n, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", r_sr, "1k", bx, 63.8, pad_nets={"1": raw_n, "2": mcu_n})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SW_ESD", "USBLC6-4SC6", 91.5, 74.0, pad_nets={
                    "1": "SW_PWR_R", "2": "GND", "3": "SW_MODE_R",
                    "4": "SW_ARM_R", "5": "3V3_DIG", "6": "STO_CHG_LOCK",
                })
    # Rev 3.2 LEDs: PWR = HW 3.3V indicator; STAT & FLT = Active-Low MCU-driven w/ series 330R
    for lr, col, rr, a_net, k_net, lx in [
        ("D_LED_PWR", "GRN", "R_LED1", "LED_PWR_A", "GND", 72.0),
        ("D_LED_STAT", "CYA", "R_LED2", "LED_STAT_A", "MCU_LED_STAT", 80.0),
        ("D_LED_FLT", "RED", "R_LED3", "LED_FLT_A", "MCU_LED_FLT", 88.0),
    ]:
        kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric", lr, col, lx, 77.8, pad_nets={"1": k_net, "2": a_net})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", rr, "330R", lx, 80.2, pad_nets={"1": "3V3_DIG", "2": a_net})

    # Rev 4.2: External Backpack Panel Button Breakout (J_HMI_PANEL, 8P JST-GH, BOT +Y outward)
    # Dedicated GPIOs on STM32H743: PD5(86)=STAND, PD6(87)=WALK, PD7(88)=SIT, PB4(90)=PAUSE, PB5(91)=HMI_LED
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal",
                "J_HMI_PANEL", "BACKPACK_HMI_8P", 82.0, 91.5, rot_deg=0.0, pad_nets={
                    "1": "3V3_HMI_F", "2": "GND", "3": "SW_PWR_R",
                    "4": "BTN_STAND_R", "5": "BTN_WALK_R", "6": "BTN_SIT_R", "7": "BTN_PAUSE_R",
                    "8": "HMI_LED_EXT", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_HMI", "500mA_PTC", 92.0, 89.5, pad_nets={"1": "3V3_DIG", "2": "3V3_HMI_F"})
    # Rev 6.3 (docs/32): Outward 5-Pin Cuff-Fit FSR (I2C) + Buckle Switch (PB6 pin 92) Port w/ ESD + Pull-up + Debounce
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
                "J_CUFF_FIT", "CUFF_FIT_5P", 68.2, 4.2, rot_deg=180.0, pad_nets={
                    "1": "3V3_CUFF_F", "2": "GND", "3": "I2C_MAG_SCL", "4": "I2C_MAG_SDA", "5": "CUFF_BUCKLE_SW", "MP": "GND",
                })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_CUFF", "500mA_PTC", 56.5, 13.5, pad_nets={"1": "3V3_DIG", "2": "3V3_CUFF_F"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CUFF_PU", "10k", 62.5, 9.2, rot_deg=0.0, pad_nets={"1": "3V3_DIG", "2": "CUFF_BUCKLE_SW"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CUFF", "100nF", 62.5, 11.2, rot_deg=0.0, pad_nets={"1": "CUFF_BUCKLE_SW", "2": "GND"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-323", "D_CUFF_ESD", "TVS_5V", 62.2, 13.8, rot_deg=0.0, pad_nets={"1": "CUFF_BUCKLE_SW", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_HMI_ESD", "USBLC6-4SC6", 70.5, 85.0, pad_nets={
                    "1": "BTN_STAND_R", "2": "GND", "3": "BTN_WALK_R",
                    "4": "BTN_SIT_R", "5": "3V3_DIG", "6": "BTN_PAUSE_R",
                })
    for idx_h, (raw_h, mcu_h, hx) in enumerate([
        ("BTN_STAND_R", "BTN_STAND_N", 76.2),
        ("BTN_WALK_R", "BTN_WALK_N", 80.0),
        ("BTN_SIT_R", "BTN_SIT_N", 83.8),
        ("BTN_PAUSE_R", "BTN_PAUSE_N", 87.6),
    ], 1):
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_HPU{idx_h}", "10k", hx, 82.8, pad_nets={"1": "3V3_DIG", "2": raw_h})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_HDB{idx_h}", "100nF", hx, 84.5, pad_nets={"1": raw_h, "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_HSR{idx_h}", "1k", hx, 86.2, pad_nets={"1": raw_h, "2": mcu_h})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_HLED", "330R", 92.2, 84.2, pad_nets={"1": "MCU_HMI_LED", "2": "HMI_LED_EXT"})

    # True 9-axis IMU zone
    kb.place_fp(board, nm, "Package_LGA.pretty", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "U_IMU", "ICM-42688-P", 54.0, 18.0, pad_nets={"1": "IMU_MISO", "4": "IMU_INT1", "5": "3V3_DIG", "6": "GND", "7": "GND", "8": "3V3_DIG", "12": "IMU_CS_N", "13": "IMU_SCK", "14": "IMU_MOSI"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM1", "2.2uF", 50.2, 17.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM2", "100nF", 50.2, 19.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM3", "10nF", 57.8, 18.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Package_CSP.pretty", "WLCSP-9_1.21x1.22mm_Layout3x3_P0.4mm", "U_MAG", "BMM350", 54.0, 8.5, pad_nets={"A1": "MAG_INT", "A2": "I2C_MAG_SDA", "A3": "I2C_MAG_SCL", "B1": "GND", "B2": "GND", "B3": "3V3_DIG", "C1": "1V8_MAG", "C2": "MAG_CRST", "C3": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_1V8", "TPS7A2018", 47.0, 8.5, pad_nets={"1": "3V3_DIG", "2": "GND", "3": "3V3_DIG", "4": "NC", "5": "1V8_MAG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CRST", "2.2uF", 56.6, 8.5, rot_deg=90.0, pad_nets={"1": "MAG_CRST", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MVDD", "100nF", 51.4, 8.5, rot_deg=90.0, pad_nets={"1": "1V8_MAG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SDA", "4.7k", 59.5, 7.5, pad_nets={"1": "I2C_MAG_SDA", "2": "3V3_DIG"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SCL", "4.7k", 59.5, 9.5, pad_nets={"1": "I2C_MAG_SCL", "2": "3V3_DIG"})

    # 48V Fuse (15A 72VDC NANO2) + TVS + 2x 100uF/100V bulk electrolytics (coordinated w/ SMDJ58CA)
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-451_453", "F_48V", "15A_72VDC_0463", 110.0, 74.0, pad_nets={"1": "V48_RAW", "2": "V48_BUS"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC", "D_TVS48", "SMDJ58CA", 110.0, 62.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK1", "100uF_100V", 110.0, 44.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_10x10.5", "C_48_BULK2", "100uF_100V", 124.0, 44.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric", "C_48_1", "10uF_100V", 124.0, 58.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric", "C_48_2", "10uF_100V", 124.0, 62.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_V48_1", "100k", 84.0, 36.2, pad_nets={"1": "V48_BUS", "2": "V48_ADC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_V48_2", "4.7k", 84.0, 38.0, pad_nets={"1": "V48_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_V48", "100nF", 84.0, 39.8, pad_nets={"1": "V48_ADC", "2": "GND"})

    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U_5V", "LM5164DDAR", 78.0, 42.0, pad_nets={"1": "GND", "2": "V48_BUS", "3": "LM_UVLO", "4": "LM_RON", "5": "LM_FB", "6": "LM_PGOOD", "7": "LM_BST", "8": "LM_SW", "9": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm", "L_5V", "22uH", 78.0, 50.0, pad_nets={"1": "LM_SW", "2": "5V_RAW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB1", "158k", 85.0, 42.0, pad_nets={"1": "5V_RAW", "2": "LM_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB2", "49.9k", 85.0, 43.8, pad_nets={"1": "LM_FB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RON", "100k", 85.0, 45.6, pad_nets={"1": "V48_BUS", "2": "LM_RON"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO1", "100k", 85.0, 47.4, pad_nets={"1": "V48_BUS", "2": "LM_UVLO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO2", "10k", 85.0, 49.2, pad_nets={"1": "LM_UVLO", "2": "GND"})
    # Rev 3.2: MCU software shutdown latch on LM5164 UVLO (zero-backfeed open-drain BSS138)
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "Q_PWR_KILL", "BSS138", 91.5, 47.0, pad_nets={"1": "PWR_KILL", "2": "GND", "3": "LM_UVLO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_PWR_KPD", "10k", 91.5, 50.4, pad_nets={"1": "PWR_KILL", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BST", "2.2nF_50V", 85.0, 51.0, pad_nets={"1": "LM_BST", "2": "LM_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_PGOOD", "10k", 85.0, 53.0, pad_nets={"1": "3V3_DIG", "2": "LM_PGOOD"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V", "22uF", 72.0, 50.0, rot_deg=90.0, pad_nets={"1": "5V_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V_2", "22uF", 72.0, 44.0, rot_deg=90.0, pad_nets={"1": "5V_RAW", "2": "GND"})
    # Rev 3.3: 5 V Logic-Rail LC/Ferrite Pi-Filter (5V_RAW -> FB_5V_PI -> clean 5V)
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0805_2012Metric", "FB_5V_PI", "600R@100M_2A", 78.0, 55.2, pad_nets={"1": "5V_RAW", "2": "5V"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V_PI1", "10uF_16V", 72.0, 55.2, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_5V_PI2", "100nF", 83.0, 55.2, pad_nets={"1": "5V", "2": "GND"})
    # Rev 3.4: Central 48 V Active Regen Brake Chopper (56.41 V ON / 54.94 V OFF > 54.75 V 15S full charge, external 4.7R 100W chassis resistor)
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
                "J_BRK_DUMP", "BRK_DUMP_4R7_100W", 124.5, 8.8, rot_deg=180.0, pad_nets={"1": "V48_BUS", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_BRK", "BSC070N10LS5", 124.2, 68.4, pad_nets={"1": "GND", "2": "GND", "3": "GND", "4": "BRK_G", "5": "BRK_SW"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMB",
                "D_BRK_FW", "SS510", 114.6, 68.4, rot_deg=0.0, pad_nets={"1": "V48_BUS", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_G", "10R", 130.2, 67.2, pad_nets={"1": "BRK_DRV", "2": "BRK_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_GS", "10k", 130.2, 69.2, pad_nets={"1": "BRK_G", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_BRK_CMP", "TLV3201", 106.5, 86.0, pad_nets={"1": "BRK_DRV", "2": "GND", "3": "BRK_SNS", "4": "BRK_REF", "5": "5V"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "U_BRK_REF", "TLV431DBZ", 113.5, 86.0, pad_nets={"1": "BRK_REF", "2": "BRK_REF", "3": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_REF", "4.7k", 118.0, 86.0, pad_nets={"1": "5V", "2": "BRK_REF"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_OV1", "442k", 106.0, 90.0, pad_nets={"1": "V48_BUS", "2": "BRK_SNS"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_OV2", "10k", 110.0, 90.0, pad_nets={"1": "BRK_SNS", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_HYST", "1.5M", 114.0, 90.0, pad_nets={"1": "BRK_DRV", "2": "BRK_SNS"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BRK_CMP", "100nF", 118.0, 90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_STAT", "10k", 122.0, 90.0, pad_nets={"1": "BRK_DRV", "2": "BRK_STAT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_STAT_PD", "18k", 126.0, 90.0, pad_nets={"1": "BRK_STAT", "2": "GND"})
    # 3A Synchronous Buck 5V -> 3.3V (TPS563201DDCR SOT-23-6: 1=GND, 2=SW, 3=VIN, 4=VFB, 5=EN, 6=VBST)
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6", "U_3V3", "TPS563201DDCR", 72.8, 31.8, pad_nets={"1": "GND", "2": "V3V3_SW", "3": "5V", "4": "V3V3_FB", "5": "V3V3_EN", "6": "V3V3_BST"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm", "L_3V3", "2.2uH", 78.0, 32.0, pad_nets={"1": "V3V3_SW", "2": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_3V3_BST", "100nF", 72.8, 28.8, pad_nets={"1": "V3V3_BST", "2": "V3V3_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_3V3_FB1", "33.2k", 76.2, 36.2, pad_nets={"1": "3V3_DIG", "2": "V3V3_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_3V3_FB2", "10k", 76.2, 38.0, pad_nets={"1": "V3V3_FB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_3V3_EN", "10k", 72.8, 36.2, pad_nets={"1": "5V", "2": "V3V3_EN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_3V3_IN", "10uF_16V", 67.8, 30.6, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_3V3", "22uF_10V", 83.2, 32.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    for pl in ("In1.Cu", "In4.Cu", "In6.Cu"):
        kb.add_rect_zone(board, nm, pl, "GND", 0.8, 0.8, 97.0, H - 0.8, priority=0)
    kb.add_rect_zone(board, nm, "In3.Cu", "V48_BUS", 70.0, 20.0, 132.0, 90.0, priority=1, clearance_mm=0.28)
    kb.add_rect_zone(board, nm, "In2.Cu", "BRK_SW", 110.0, 6.0, 131.0, 74.0, priority=2, clearance_mm=0.26)
    kb.add_rect_zone(board, nm, "B.Cu", "V48_RAW", 108.0, 71.0, 130.0, 82.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "V58_CHG_DOCK", 114.0, 19.0, 133.0, 34.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "B.Cu", "V58_CHG_FUSED", 108.0, 6.0, 120.0, 24.0, priority=2, clearance_mm=0.24)
    kb.add_rect_zone(board, nm, "In5.Cu", "3V3_DIG", 20.0, 4.0, 92.0, 78.0, priority=1)
    # Dedicated unbroken GND planes on In1/In4/In6/B.Cu (no fragmented F.Cu GND pour!)
    kb.add_rect_zone(board, nm, "B.Cu", "GND", 0.8, 0.8, 97.0, H - 0.8, priority=0)
    for z in board.Zones():
        ls = z.GetLayerSet()
        if ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    # Apple-grade asymmetric global fiducials + ICT test-point column on PelvicHub-8L
    for fref, fx, fy in [("FID1", 5.5, 11.5), ("FID2", 130.5, 86.0), ("FID3", 5.5, 84.5)]:
        kb.place_fp(board, nm, "Fiducial.pretty", "Fiducial_1mm_Mask2mm", fref, "FID_1MM", fx, fy, pad_nets={})
    for tref, tnet, ty in [("TP_V48", "V48_BUS", 46.0), ("TP_5V", "5V", 49.0), ("TP_3V3", "3V3_DIG", 52.0), ("TP_STO_A", "STO_A_IN", 55.0), ("TP_GND", "GND", 58.0)]:
        kb.place_fp(board, nm, "TestPoint.pretty", "TestPoint_Pad_D1.0mm", tref, "TP_1MM", 95.0, ty, pad_nets={"1": tnet})

    for vx in range(24, 96, 4):
        kb.add_via(board, nm, vx, 1.5, "GND", 0.42, 0.22)
        if not (57.0 <= vx <= 67.0) and not (37.0 <= vx <= 47.0) and not (73.0 <= vx <= 92.0):
            kb.add_via(board, nm, vx, H - 1.5, "GND", 0.42, 0.22)
    for vy in range(10, int(H) - 10, 6):
        kb.add_via(board, nm, 97.0, vy, "GND", 0.42, 0.22)
    kb.apply_apple_finish_and_hygiene(board)
    pelvic_ncls = {
        "Power": {"clearance": 0.18, "track_width": 0.55, "via_diameter": 0.55, "via_drill": 0.28},
        "DiffPair": {"clearance": 0.15, "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20},
    }
    pelvic_nassign = {
        "V48_BUS": "Power", "V48_RAW": "Power", "V58_CHG_DOCK": "Power",
        "V58_CHG_FUSED": "Power", "BRK_SW": "Power", "5V": "Power", "5V_RAW": "Power",
        "VBUS_USB_IN": "Power",
        "ETH_TXP": "DiffPair", "ETH_TXN": "DiffPair", "ETH_RXP": "DiffPair", "ETH_RXN": "DiffPair",
        "USB_DP": "DiffPair", "USB_DM": "DiffPair",
        "CANL_H": "DiffPair", "CANL_L": "DiffPair", "CANL_HX": "DiffPair", "CANL_LX": "DiffPair",
        "CANR_H": "DiffPair", "CANR_L": "DiffPair", "CANR_HX": "DiffPair", "CANR_LX": "DiffPair",
        "RS485_A": "DiffPair", "RS485_B": "DiffPair",
    }
    return board, "gait_exo_pelvic_hub_8l", layers, pelvic_ncls, pelvic_nassign


def build_joint_ring_6l():
    CX, CY, OD, ID = 47.0, 47.0, 94.0, 26.0
    board = kb.make_board(n_copper=6, thickness_mm=1.6)
    nm: dict = {}
    kb.add_annular_outline(board, CX, CY, OD, ID)
    layers = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]

    for idx, ang in enumerate((45, 135, 225, 315), 1):
        ar = math.radians(ang)
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_3.2mm_M3_Pad_TopBottom", f"H{idx}", "M3", CX + 42.0 * math.cos(ar), CY + 42.0 * math.sin(ar), pad_nets={"1": "GND"}, default_net="GND")

    # North: STM32G474CEU6 (EXACT DS12288 QFN-48-1EP: VDD=23/35/48, VDDA/VREF+=20/21, CAN=33/34, SWD=36/37, BOOT0=46, EPAD=49)
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-48-1EP_7x7mm_P0.5mm_EP3.5x3.5mm",
                "U_MCU", "STM32G474CEU6", CX, CY - 27.0, pad_nets={
                    "1": "3V3_DIG", "2": "SOA_ADC", "3": "SOB_ADC", "4": "SOC_ADC",
                    "5": "OSC_IN", "6": "OSC_OUT_MCU", "7": "NRST",
                    "8": "TEMP_SCL", "9": "TEMP_SDA",
                    "10": "PWM_HA", "11": "PWM_LA", "12": "PWM_HB", "13": "PWM_LB", "14": "PWM_HC", "15": "PWM_LC",
                    "16": "DRV_SCK", "17": "DRV_MISO", "18": "DRV_MOSI", "19": "DRV_CS",
                    "20": "VDDA", "21": "VDDA", "22": "BRK_EN", "23": "3V3_DIG", "24": "DRV_NFLT",
                    "25": "ENC_CS", "26": "ENC_CLK", "27": "ENC_MISO", "28": "ENC_MOSI",
                    "29": "MCU_DRV_EN", "30": "TEMP_ALERT_N", "31": "ENC_EXT_CS", "32": "V48_ADC",
                    "33": "CAN_RX", "34": "CAN_TX", "35": "3V3_DIG", "36": "SWDIO", "37": "SWCLK",
                    "38": "IMU_SCK", "39": "IMU_MISO", "40": "IMU_MOSI", "41": "IMU_CS",
                    "42": "TEMP_ADC", "43": "STATOR_NTC_ADC", "46": "BOOT0", "48": "3V3_DIG", "49": "GND",
                })
    kb.add_thermal_via_array(board, nm, CX, CY - 27.0, nx=3, ny=3, pitch_mm=1.0, net_name="GND", size_mm=0.45, drill_mm=0.22)
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_M1", "100nF", CX - 3.8, CY - 32.2, rot_deg=0.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_M2", "100nF", CX + 5.4, CY - 27.0, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_8MHz", "8MHz", CX - 7.5, CY - 27.0, pad_nets={"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_X1", "18pF", CX - 11.5, CY - 28.0, pad_nets={"1": "OSC_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_X2", "18pF", CX - 11.5, CY - 26.0, pad_nets={"1": "OSC_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_OSC_EXT", "220R", CX - 7.5, CY - 24.0, pad_nets={"1": "OSC_OUT_MCU", "2": "OSC_OUT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NRST", "10k", CX - 10.5, CY - 31.6, pad_nets={"1": "3V3_DIG", "2": "NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NRST", "100nF", CX - 10.5, CY - 33.4, pad_nets={"1": "NRST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BOOT0", "10k", CX + 10.5, CY - 32.0, pad_nets={"1": "BOOT0", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_VDDA", "600R", CX + 11.5, CY - 27.0, pad_nets={"1": "3V3_DIG", "2": "VDDA"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA1", "1uF", CX + 11.5, CY - 24.5, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA2", "100nF", CX + 11.5, CY - 22.7, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_V48_1", "100k", CX - 11.5, CY - 21.0, pad_nets={"1": "V48_BUS", "2": "V48_ADC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_V48_2", "4.7k", CX - 11.5, CY - 19.2, pad_nets={"1": "V48_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_V48", "100nF", CX - 11.5, CY - 17.4, pad_nets={"1": "V48_ADC", "2": "GND"})
    # Rev 4.3/6.7: 48V Fail-Safe Holding Brake Output + 5V SN74AHCT1G125 level-shifted gate drive for DMN10H220L + SS310 Flyback
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal",
                "J_BRAKE", "BRAKE_48V_2P", CX + 19.2, CY - 31.8, rot_deg=180.0, pad_nets={"1": "V48_BUS", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23",
                "Q_BRK", "DMN10H220L_100V", CX + 14.5, CY - 21.8, pad_nets={"1": "BRK_G", "2": "GND", "3": "BRK_SW"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5",
                "U_BRK_DRV", "SN74AHCT1G125DBVR", 54.0, 24.5, pad_nets={"1": "GND", "2": "BRK_EN", "3": "GND", "4": "BRK_EN_5V", "5": "5V"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric",
                "C_BRK_DRV", "100nF", 55.5, 19.5, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA",
                "D_BRK_FW", "SS310", CX + 19.8, CY - 25.4, rot_deg=0.0, pad_nets={"1": "V48_BUS", "2": "BRK_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_G", "100R", CX + 11.2, CY - 19.2, pad_nets={"1": "BRK_EN_5V", "2": "BRK_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BRK_PD", "10k", CX + 11.2, CY - 17.4, pad_nets={"1": "BRK_G", "2": "GND"})
    # Full docs/23 Thermal Monitoring: MOSFET NTC (RT_FET) + Motor Stator 103AT NTC (J_STATOR_NTC) + Digital PCB TMP1075 (U_TEMP_BRD)
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NTC_PU", "10k", CX - 18.0, CY - 20.0, pad_nets={"1": "3V3_DIG", "2": "TEMP_ADC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "RT_FET", "10k_NTC", CX - 18.0, CY - 18.2, pad_nets={"1": "TEMP_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_FET_NTC", "100nF", CX - 18.0, CY - 16.4, pad_nets={"1": "TEMP_ADC", "2": "GND"})

    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
                "J_STATOR_NTC", "RT_STATOR_103AT", CX - 18.5, CY - 34.0, rot_deg=180.0, pad_nets={
                    "1": "STATOR_NTC_ADC", "2": "GND", "MP": "GND",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STN_PU", "10k", CX - 18.5, CY - 29.0, pad_nets={"1": "3V3_DIG", "2": "STATOR_NTC_ADC"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_STN_NTC", "100nF", CX - 18.5, CY - 27.2, pad_nets={"1": "STATOR_NTC_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-323", "D_STN_ESD", "TVS_5V", CX - 22.8, CY - 29.0, rot_deg=90.0, pad_nets={"1": "STATOR_NTC_ADC", "2": "GND"})

    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm",
                "U_TEMP_BRD", "TMP1075_0x48", CX + 1.0, CY - 36.2, pad_nets={
                    "1": "TEMP_SDA", "2": "TEMP_SCL", "3": "TEMP_ALERT_N", "4": "GND",
                    "5": "GND", "6": "GND", "7": "GND", "8": "3V3_DIG",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_TBRD", "100nF", CX + 6.8, CY - 36.2, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_TSCL", "4.7k", CX - 4.8, CY - 38.0, pad_nets={"1": "3V3_DIG", "2": "TEMP_SCL"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_TSDA", "4.7k", CX - 4.8, CY - 36.2, pad_nets={"1": "3V3_DIG", "2": "TEMP_SDA"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_TALRT", "10k", CX - 4.8, CY - 34.4, pad_nets={"1": "3V3_DIG", "2": "TEMP_ALERT_N"})

    # South: DRV8353RS (TI SLVSES1 RGZ-48 VQFN) + FULL 6-MOSFET 3-Phase Bridge + 6x Gate 10R + 6x GS 10k + 3x Shunts + Kelvin RC!
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "Texas_RGZ0048A_VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm",
                "U_DRV", "DRV8353RS", CX, CY + 23.0, pad_nets={
                    "1": "GND", "2": "VGLS", "3": "CPL", "4": "CPH",
                    "5": "V48_BUS", "6": "V48_BUS", "7": "VCP",
                    "8": "GHA_D", "9": "PH_A", "10": "GLA_D", "11": "SP_A", "12": "SN_A",
                    "13": "SN_B", "14": "SP_B", "15": "GLB_D", "16": "PH_B", "17": "GHB_D",
                    "18": "GHC_D", "19": "PH_C", "20": "GLC_D", "21": "SP_C", "22": "SN_C",
                    "23": "SOC_R", "24": "SOB_R", "25": "SOA_R", "26": "3V3_DIG", "27": "GND",
                    "28": "DRV_NFLT", "29": "DRV_MISO", "30": "DRV_MOSI", "31": "DRV_SCK", "32": "DRV_CS",
                    "33": "DRV_EN",
                    "34": "PWM_HA", "35": "PWM_LA", "36": "PWM_HB", "37": "PWM_LB", "38": "PWM_HC", "39": "PWM_LC",
                    "40": "DVDD", "41": "GND",
                    "49": "GND",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_DRV_VREF", "100nF", CX + 8.4, CY + 18.8, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    for ph_s, rx_, ry_, cx_, cy_ in [
        ("A", CX - 8.8, CY + 23.0, CX - 8.8, CY + 26.2),
        ("B", CX + 8.8, CY + 23.0, CX + 8.8, CY + 26.2),
        ("C", CX - 11.2, CY + 12.6, CX - 14.6, CY + 12.6),
    ]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_SO_{ph_s}", "100R", rx_, ry_, rot_deg=(0.0 if ph_s == "C" else 90.0), pad_nets={"1": f"SO{ph_s}_R", "2": f"SO{ph_s}_ADC"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_SO_{ph_s}", "1nF", cx_, cy_, rot_deg=(0.0 if ph_s == "C" else 90.0), pad_nets={"1": f"SO{ph_s}_ADC", "2": "GND"})
    kb.add_thermal_via_array(board, nm, CX, CY + 23.0, nx=3, ny=3, pitch_mm=1.2, net_name="GND", size_mm=0.45, drill_mm=0.22)
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_CP", "47nF_100V", CX - 5.2, CY + 16.5, pad_nets={"1": "CPH", "2": "CPL"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VCP", "1uF_16V", CX, CY + 16.5, pad_nets={"1": "VCP", "2": "V48_BUS"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VGLS", "1uF_16V", CX + 5.2, CY + 16.5, pad_nets={"1": "VGLS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_DVDD", "1uF", CX - 5.2, CY + 18.8, pad_nets={"1": "DVDD", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VM_DRV", "100nF_100V", CX - 8.2, CY + 18.8, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NFLT", "10k", CX + 5.2, CY + 18.8, pad_nets={"1": "3V3_DIG", "2": "DRV_NFLT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_EN", "100k", CX + 5.2, CY + 20.6, pad_nets={"1": "DRV_EN", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STO_PD", "10k", CX + 5.2, CY + 24.2, pad_nets={"1": "STO_BUS_IN", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STO_SER", "2.2k", CX + 5.2, CY + 26.0, pad_nets={"1": "STO_BUS_IN", "2": "DRV_EN"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_STO_AND", "BAT54A", CX + 8.0, CY + 13.2, pad_nets={"1": "MCU_DRV_EN", "2": "STO_BUS_IN", "3": "DRV_EN"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_DRV_SDO", "10k", CX + 5.2, CY + 22.4, pad_nets={"1": "3V3_DIG", "2": "DRV_MISO"})

    # 6 MOSFETs symmetrically flanking DRV8353RS along lower ring annulus (all strictly inside R=[14.5, 41.5])
    mos_6 = [
        ("HA", "PH_A", "V48_BUS", "PH_A", CX - 14.0, CY + 18.0, 0),
        ("LA", "SH_A", "PH_A", "SH_A", CX - 14.0, CY + 27.5, 0),
        ("HB", "PH_B", "V48_BUS", "PH_B", CX - 22.0, CY + 20.5, 0),
        ("LB", "SH_B", "PH_B", "SH_B", CX + 14.0, CY + 18.0, 0),
        ("HC", "PH_C", "V48_BUS", "PH_C", CX + 14.0, CY + 27.5, 0),
        ("LC", "SH_C", "PH_C", "SH_C", CX + 22.0, CY + 20.5, 0),
    ]
    for tag, _, d_net, s_net, mx, my, rot in mos_6:
        g_net = f"G_{tag}"
        kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1", f"Q_{tag}", "ISC036N10NM6", mx, my, rot_deg=rot, pad_nets={"1": s_net, "2": s_net, "3": s_net, "4": g_net, "5": d_net})
    # 6x 10R gate resistors + 6x 10k GS pull-downs neatly between U_DRV and J_PHASE_UVW
    # CRITICAL FIX (EXO-1): High-side R_GSHA/B/C return to their own phase node PH_A/B/C (NOT GND!)
    #   to prevent 0.342 W 0402 burnout & 17.55 mA continuous DRV8353RS VCP charge-pump drain;
    #   low-side R_GSLA/B/C return to their source/shunt node SH_A/B/C.
    gs_ret = {"HA": "PH_A", "LA": "SH_A", "HB": "PH_B", "LB": "SH_B", "HC": "PH_C", "LC": "SH_C"}
    for idx, tag in enumerate(("HA", "LA", "HB", "LB", "HC", "LC")):
        rx = CX - 8.5 + idx * 3.4
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_G{tag}", "10R", rx, CY + 28.4, rot_deg=0.0, pad_nets={"1": f"G{tag}_D", "2": f"G_{tag}"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_GS{tag}", "10k", rx, CY + 30.2, rot_deg=0.0, pad_nets={"1": f"G_{tag}", "2": gs_ret[tag]})

    # Honest Phoenix Contact MKDS 3/3-5.08 rating: 24 A continuous / 35 A peak (400 V)
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-3-3-5.08_1x03_P5.08mm_Horizontal",
                "J_PHASE_UVW", "MOTOR_UVW_24A", CX - 5.08, CY + 39.0, rot_deg=0.0, pad_nets={"1": "PH_A", "2": "PH_B", "3": "PH_C"})

    # 3x 1mOhm shunts + 6x 100R + 3x 1nF Kelvin filters (clear of J_PHASE_UVW, J_ENC_EXT & H1/H2!)
    for idx, (ph, sx, sy) in enumerate([("A", CX - 33.0, CY + 11.5), ("B", CX - 20.5, CY + 33.2), ("C", CX + 20.5, CY + 33.2)]):
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric", f"R_SH_{ph}", "1mOhm", sx, sy, rot_deg=(90 if ph == "A" else 0), pad_nets={"1": f"SH_{ph}", "2": "GND"})
        if ph == "B":
            fx, fy = CX - 13.8, CY + 35.8
        elif ph == "A":
            fx, fy = CX - 22.0, CY + 26.8
        else:
            fx, fy = CX + 13.8, CY + 35.8
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_CS_{ph}P", "100R", fx, fy, pad_nets={"1": f"SH_{ph}", "2": f"SP_{ph}"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_CS_{ph}N", "100R", fx, fy + 1.8, pad_nets={"1": "GND", "2": f"SN_{ph}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_CS_{ph}", "1nF", fx, fy + 3.6, pad_nets={"1": f"SP_{ph}", "2": f"SN_{ph}"})

    # East: Encoder (AS5047P w/ dedicated VDD3V3 1uF cap) + IMU + caps
    kb.place_fp(board, nm, "Package_SO.pretty", "TSSOP-14_4.4x5mm_P0.65mm", "U_ENC", "AS5047P", CX + 27.5, CY - 3.0, rot_deg=90.0, pad_nets={"1": "ENC_CS", "2": "ENC_CLK", "3": "ENC_MISO", "4": "ENC_MOSI", "11": "3V3_DIG", "12": "ENC_3V3", "13": "GND", "14": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_ENC", "100nF", CX + 23.0, CY - 3.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_ENC_3V3", "1uF", CX + 23.0, CY - 0.6, pad_nets={"1": "ENC_3V3", "2": "GND"})
    kb.place_fp(board, nm, "Package_LGA.pretty", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "U_IMU", "ICM-42688-P", CX + 25.0, CY - 10.5, pad_nets={"1": "IMU_MISO", "5": "3V3_DIG", "6": "GND", "7": "GND", "8": "3V3_DIG", "12": "IMU_CS", "13": "IMU_SCK", "14": "IMU_MOSI"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IMU1", "2.2uF", CX + 20.6, CY - 11.4, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IMU2", "100nF", CX + 20.6, CY - 9.6, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IMU3", "10nF", CX + 25.0, CY - 7.4, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # East-South: CAN-FD 5 Mbps Daisy-Chain Transceiver (TCAN1044V VCC=5V, VIO=3V3 + STB pulldown + ACM2012 + PESD2CAN)
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", "U_CAN", "TCAN1044VDRQ1", CX + 25.8, CY - 17.8, pad_nets={
        "1": "CAN_TX", "2": "GND", "3": "5V", "4": "CAN_RX", "5": "3V3_DIG", "6": "CANL", "7": "CANH", "8": "CAN_STB",
    })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN", "100nF", CX + 20.6, CY - 18.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN_VIO", "100nF", CX + 20.6, CY - 16.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CAN_STB", "10k", CX + 25.8, CY - 21.4, pad_nets={"1": "CAN_STB", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_CommonModeChoke_Coilank_ACM2012", "L_CAN_CMC", "ACM2012", CX + 32.8, CY - 17.8, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "CANL", "4": "CANH",
    })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_CAN_ESD", "PESD2CAN", CX + 31.2, CY - 13.4, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "GND",
    })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "J_BUS_IN", "CANFD_IN", CX + 37.5, CY - 11.8, rot_deg=90.0, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "STO_BUS_IN", "4": "GND", "MP": "GND",
    })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "J_BUS_OUT", "CANFD_OUT", CX + 37.5, CY - 1.5, rot_deg=90.0, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "STO_BUS_IN", "4": "GND", "MP": "GND",
    })
    # Rev 4.3/6.7: External Output-Shaft Absolute Encoder SPI Port (6P JST-GH, East +X outward) + PTC + ESD + CS Pull-up
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", "J_ENC_EXT", "ENC_OUT_6P", CX + 37.5, CY + 10.5, rot_deg=90.0, pad_nets={
        "1": "3V3_ENC_EXT", "2": "GND", "3": "ENC_CLK", "4": "ENC_MISO", "5": "ENC_MOSI", "6": "ENC_EXT_CS", "MP": "GND",
    })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric",
                "F_PTC_ENC", "200mA_PTC", 74.0, 62.5, pad_nets={"1": "3V3_DIG", "2": "3V3_ENC_EXT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_ENC_ECS", "10k", CX + 31.5, CY + 7.2, pad_nets={"1": "3V3_DIG", "2": "ENC_EXT_CS"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6", "D_ENC_ESD", "USBLC6-4SC6", CX + 32.0, CY + 12.2, pad_nets={
        "1": "ENC_CLK", "2": "GND", "3": "ENC_MISO", "4": "ENC_MOSI", "5": "3V3_DIG", "6": "ENC_EXT_CS",
    })

    # West: Outward 48V input terminal (Phoenix MKDS 3/2-5.08: 24 A cont / 35 A pk) + F_48V (40A 72VDC Littelfuse 0456040.DR) + TVS + 4x 100uF/100V double-sided bulk + 4x 10uF/100V + 2x 100nF/100V
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal",
                "J_PWR_48V", "48V_IN_24A", CX - 40.0, CY - 0.5, rot_deg=-90.0, pad_nets={"1": "V48_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_Littelfuse-NANO2-451_453", "F_48V", "40A_72VDC_0456", CX - 30.5, CY - 11.5, rot_deg=90.0, pad_nets={"1": "V48_RAW", "2": "V48_BUS"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC", "D_TVS48", "SMDJ58CA", CX - 29.2, CY - 0.5, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    # Rev 7.2: 4x 100uF/100V low-ESR hybrid polymer bulk caps (2x F.Cu + 2x B.Cu = 400 uF + 40 uF MLCC = 440 uF total!)
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_8x10.5", "C_48_BULK1", "100uF_100V", 10.0, 32.0, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_8x10.5", "C_48_BULK2", "100uF_100V", 13.0, 67.0, rot_deg=0.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    for _bref, _bx, _by, _brot in (("C_48_BULK3", 10.0, 32.0, 90.0), ("C_48_BULK4", 13.0, 67.0, 0.0)):
        _bfp = kb.place_fp(board, nm, "Capacitor_SMD.pretty", "CP_Elec_8x10.5", _bref, "100uF_100V", _bx, _by, rot_deg=_brot, pad_nets={"1": "V48_BUS", "2": "GND"})
        _bfp.Flip(_bfp.GetPosition(), False)
    for idx, (cx_, cy_) in enumerate([(CX - 23.0, CY - 10.0), (CX - 23.0, CY - 4.0), (CX - 23.0, CY + 2.0), (CX - 23.0, CY + 8.0)], 1):
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric", f"C_48_{idx}", "10uF_100V", cx_, cy_, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_48_HF1", "100nF_100V", CX - 26.8, CY - 12.2, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_48_HF2", "100nF_100V", CX - 26.8, CY + 7.5, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    # CRITICAL OVERVOLTAGE FIX: LM5164DDAR (100V Buck: V48_BUS -> 5V) feeds TPS7A2033 (6.5V Abs Max) & TCAN1044V VCC!
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U_5V", "LM5164DDAR", CX + 22.8, CY + 7.5, pad_nets={
        "1": "GND", "2": "V48_BUS", "3": "LM_UVLO", "4": "LM_RON", "5": "LM_FB", "6": "LM_PGOOD", "7": "LM_BST", "8": "LM_SW", "9": "GND",
    })
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm", "L_5V", "47uH", CX + 15.8, CY + 7.5, pad_nets={"1": "LM_SW", "2": "5V_RAW"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_5V_IN", "1uF_100V", CX + 22.8, CY + 12.2, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V_O", "22uF_16V", CX + 16.0, CY + 12.2, pad_nets={"1": "5V_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BST", "2.2nF_50V", CX + 28.8, CY + 5.8, pad_nets={"1": "LM_BST", "2": "LM_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_PGOOD", "10k", CX + 28.8, CY + 7.8, pad_nets={"1": "3V3_DIG", "2": "LM_PGOOD"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RON", "100k", CX + 28.8, CY + 9.8, pad_nets={"1": "V48_BUS", "2": "LM_RON"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB1", "158k", CX + 28.8, CY + 11.6, pad_nets={"1": "5V_RAW", "2": "LM_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB2", "49.9k", CX + 28.8, CY + 13.4, pad_nets={"1": "LM_FB", "2": "GND"})
    # Rev 3.3: 5 V Logic-Rail LC/Ferrite Pi-Filter (5V_RAW -> FB_5V_PI -> clean 5V)
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_5V_PI", "600R@100M", CX + 17.5, CY + 2.8, pad_nets={"1": "5V_RAW", "2": "5V"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_5V_PI", "10uF_16V", CX + 17.5, CY + 0.2, pad_nets={"1": "5V", "2": "GND"})
    # Rev 3.3: 3x 48 V Phase Switching-Node RC Snubbers (4.7R + 1nF_100V, damps ~72 MHz ringing)
    for ph, sx, sy in [("A", CX - 19.2, CY + 13.5), ("B", CX - 26.8, CY + 14.5), ("C", CX + 28.5, CY + 20.5)]:
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric", f"R_SNUB_{ph}", "4.7R", sx, sy, pad_nets={"1": f"PH_{ph}", "2": f"SNUB_{ph}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", f"C_SNUB_{ph}", "1nF_100V", sx, sy + 2.0, pad_nets={"1": f"SNUB_{ph}", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO1", "100k", CX + 21.8, CY + 2.8, pad_nets={"1": "V48_BUS", "2": "LM_UVLO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO2", "10k", CX + 25.8, CY + 2.8, pad_nets={"1": "LM_UVLO", "2": "GND"})
    # Safe 5V -> 3.3V LDO (TPS7A2033 within 1.6..6.0V recommended Vin!) in NE open pocket
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_3V3", "TPS7A2033", CX + 14.5, CY - 12.2, pad_nets={"1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_3V3_I", "1uF", CX + 10.6, CY - 12.2, rot_deg=90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_3V3_O", "4.7uF", CX + 18.2, CY - 12.2, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", CX - 25.8, CY - 20.8, pad_nets={
        "1": "3V3_DIG", "2": "SWDIO_HDR", "3": "GND", "4": "SWCLK_HDR", "5": "GND",
        "6": "NC", "7": "NC", "8": "NC", "9": "GND", "10": "NRST",
    })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWDIO", "33R", CX - 20.2, CY - 24.8, rot_deg=90.0, pad_nets={"1": "SWDIO_HDR", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWCLK", "33R", CX - 20.2, CY - 22.2, rot_deg=90.0, pad_nets={"1": "SWCLK_HDR", "2": "SWCLK"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PU", "10k", CX - 20.2, CY - 19.6, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PD", "10k", CX - 20.2, CY - 17.0, rot_deg=90.0, pad_nets={"1": "SWCLK", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", CX - 33.0, CY - 21.8, pad_nets={
                    "1": "SWDIO_HDR", "2": "GND", "3": "SWCLK_HDR",
                    "4": "NRST", "5": "3V3_DIG", "6": "NRST",
                })
    kb.place_fp(board, nm, "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical", "J_BOOT0", "BOOT0_DFU", CX - 11.8, CY - 38.8, rot_deg=90.0, pad_nets={"1": "3V3_DIG", "2": "BOOT0"})

    ring_pts = [(CX + 45.5 * math.cos(2 * math.pi * k / 36), CY + 45.5 * math.sin(2 * math.pi * k / 36)) for k in range(36)]
    # Dedicated unbroken GND planes on In1/In4/B.Cu (no fragmented F.Cu GND pour!)
    for pl in ("In1.Cu", "In4.Cu", "B.Cu"):
        kb.add_zone_poly(board, nm, pl, "GND", ring_pts, priority=0)
    for z in board.Zones():
        ls = z.GetLayerSet()
        if ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    kb.add_zone_poly(board, nm, "In2.Cu", "V48_BUS", ring_pts, priority=0, clearance_mm=0.22)
    kb.add_zone_poly(board, nm, "In3.Cu", "3V3_DIG", ring_pts, priority=0, clearance_mm=0.18)
    # High-current local copper pours on B.Cu directly backing 3-phase half-bridges & shunts
    kb.add_rect_zone(board, nm, "B.Cu", "PH_A", CX - 19.0, CY + 15.0, CX - 10.0, CY + 31.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "PH_B", CX - 27.0, CY + 17.0, CX - 19.5, CY + 24.5, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "PH_C", CX + 10.0, CY + 15.0, CX + 27.0, CY + 31.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "SH_A", CX - 36.0, CY + 8.0, CX - 29.5, CY + 15.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "SH_B", CX - 24.5, CY + 30.5, CX - 16.5, CY + 36.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "SH_C", CX + 16.5, CY + 30.5, CX + 24.5, CY + 36.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "V48_RAW", CX - 42.0, CY - 12.0, CX - 30.0, CY + 4.0, priority=2, clearance_mm=0.22)
    # High-current phase & 48V stitching vias are placed automatically post-route by Kelvin (--along area)
    for k in range(16):
        ar = 2 * math.pi * k / 16
        kb.add_via(board, nm, CX + 44.5 * math.cos(ar), CY + 44.5 * math.sin(ar), "GND", 0.45, 0.22)
    joint_ncls = {
        "Power": {"clearance": 0.16, "track_width": 0.55, "via_diameter": 0.55, "via_drill": 0.28},
        "DiffPair": {"clearance": 0.15, "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20},
    }
    joint_nassign = {
        "V48_BUS": "Power", "V48_RAW": "Power", "BRK_SW": "Power", "5V": "Power", "5V_RAW": "Power",
        "PH_A": "Power", "PH_B": "Power", "PH_C": "Power",
        "CANH": "DiffPair", "CANL": "DiffPair", "CANH_EXT": "DiffPair", "CANL_EXT": "DiffPair",
    }
    return board, "gait_exo_joint_ring_6l", layers, joint_ncls, joint_nassign


def build_foot_grf_4l():
    W, H = 88.0, 48.0
    board = kb.make_board(n_copper=4, thickness_mm=1.6)
    nm: dict = {}
    kb.add_rounded_rect_outline(board, W, H, r_mm=2.0)
    layers = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]

    for ref, x, y in [("H1", 3.5, 3.5), ("H2", W - 3.5, 3.5), ("H3", 3.5, H - 3.5), ("H4", W - 3.5, H - 3.5)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_2.7mm_M2.5_Pad_TopBottom", ref, "M2.5", x, y, pad_nets={"1": "GND"}, default_net="GND")

    # 4x Load-cell JST connectors + differential RC anti-aliasing filters + ESD TVS
    for i, x in enumerate((15.0, 32.0, 49.0, 66.0), 1):
        kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", f"J_LC{i}", f"GRF_CH{i}", x, 4.2, rot_deg=180.0, pad_nets={"1": "AVDD", "2": "GND", "3": f"LC{i}_PR", "4": f"LC{i}_NR", "MP": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_LC{i}P", "100R", x - 2.0, 10.2, pad_nets={"1": f"LC{i}_PR", "2": f"LC{i}_P"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_LC{i}N", "100R", x + 2.0, 10.2, pad_nets={"1": f"LC{i}_NR", "2": f"LC{i}_N"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_LC{i}", "10nF", x, 12.2, pad_nets={"1": f"LC{i}_P", "2": f"LC{i}_N"})
        kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-323", f"D_ESD{i}", "TVS_5V", x + 6.0, 10.8, rot_deg=90.0, pad_nets={"1": f"LC{i}_PR", "2": "GND"})
    # Rev 6.3/6.7: In-Shoe Heel-Cup Seated Pressure Sensor Port w/ PTC + 10k PD + 100nF + ESD
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal", "J_HEEL_CUP", "HEEL_CUP_2P", 77.5, 4.2, rot_deg=180.0, pad_nets={
        "1": "3V3_HEEL_F", "2": "HEEL_CUP_ADC", "MP": "GND",
    })
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_0805_2012Metric", "F_PTC_HEEL", "200mA_PTC", 77.0, 12.5, pad_nets={"1": "3V3_DIG", "2": "3V3_HEEL_F"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_HEEL_PD", "10k", 76.2, 9.8, pad_nets={"1": "HEEL_CUP_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_HEEL", "100nF", 79.4, 9.8, pad_nets={"1": "HEEL_CUP_ADC", "2": "GND"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-323", "D_HEEL_ESD", "TVS_5V", 82.8, 10.8, rot_deg=90.0, pad_nets={"1": "HEEL_CUP_ADC", "2": "GND"})

    # ADS1256 (EXACT TI SBAS288 SSOP-28 5.3x10.2mm, NO EPAD! SYNC=14, RST=15, DVDD=16, DGND=17, XTAL2=18, XTAL1=19, CS=20, DRDY=21, DOUT=22, DIN=23, SCLK=24)
    kb.place_fp(board, nm, "Package_SO.pretty", "SSOP-28_5.3x10.2mm_P0.65mm",
                "U_ADC", "ADS1256IDBR", 34.0, 24.5, pad_nets={
                    "1": "AVDD", "2": "GND", "3": "GND", "4": "VREF_2V5", "5": "GND",
                    "6": "LC1_P", "7": "LC1_N", "8": "LC2_P", "9": "LC2_N",
                    "10": "LC3_P", "11": "LC3_N", "12": "LC4_P", "13": "LC4_N",
                    "14": "ADC_SYNC", "15": "ADC_RST", "16": "3V3_DIG", "17": "GND",
                    "18": "ADC_XOUT_IC", "19": "ADC_XIN", "20": "ADC_CS",
                    "21": "ADC_DRDY_A", "22": "SPI_MISO_A", "23": "SPI_MOSI_A", "24": "SPI_SCK_A",
                })
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", "U_VREF", "REF5025", 16.0, 24.5, pad_nets={"1": "NC", "2": "AVDD", "3": "NC", "4": "GND", "5": "VREF_NR", "6": "VREF_RAW", "7": "NC", "8": "NC"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_VREF_NR", "1uF", 10.0, 24.4, pad_nets={"1": "VREF_NR", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_VREF_ESR", "1R", 21.8, 26.8, pad_nets={"1": "VREF_RAW", "2": "VREF_2V5"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_VR_I", "10uF", 10.0, 21.5, pad_nets={"1": "AVDD", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VR_O", "100nF", 10.0, 27.2, pad_nets={"1": "VREF_2V5", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_VR_B", "10uF", 22.5, 29.0, pad_nets={"1": "VREF_2V5", "2": "GND"})
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_ADC", "7.68MHz", 24.5, 20.5, pad_nets={"1": "ADC_XIN", "2": "GND", "3": "ADC_XOUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_AX1", "18pF", 20.5, 19.2, pad_nets={"1": "ADC_XIN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_AX2", "18pF", 20.5, 21.2, pad_nets={"1": "ADC_XOUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_AX_EXT", "100R", 24.5, 23.0, pad_nets={"1": "ADC_XOUT_IC", "2": "ADC_XOUT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_ADC_RST", "10k", 24.5, 25.0, pad_nets={"1": "3V3_DIG", "2": "ADC_RST"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_ADC_SYNC", "10k", 24.5, 26.8, pad_nets={"1": "3V3_DIG", "2": "ADC_SYNC"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_DRDY", "47R", 48.5, 24.6, pad_nets={"1": "ADC_DRDY_A", "2": "ADC_DRDY"})
    # Dedicated 5.0V ultra-low-noise analog LDO (TPS7A2050) for ADS1256 AVDD=4.75..5.25V
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_5VA", "TPS7A2050", 7.8, 17.8, pad_nets={"1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "AVDD_RAW"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_5V_IN", "1uF", 4.0, 17.8, rot_deg=90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_AVDD", "600R", 16.0, 17.8, pad_nets={"1": "AVDD_RAW", "2": "AVDD"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_AV1", "10uF", 12.0, 17.8, pad_nets={"1": "AVDD", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_AV2", "100nF", 20.0, 17.0, pad_nets={"1": "AVDD", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_DV1", "1uF", 42.5, 22.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_DV2", "100nF", 42.5, 24.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    # IMU + caps + 4x 33R SPI damping
    kb.place_fp(board, nm, "Package_LGA.pretty", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "U_IMU", "ICM-42688-P", 58.0, 24.0, pad_nets={"1": "SPI_MISO_A", "5": "3V3_DIG", "6": "GND", "7": "GND", "8": "3V3_DIG", "12": "IMU_CS", "13": "SPI_SCK_A", "14": "SPI_MOSI_A"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM1", "2.2uF", 63.0, 22.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM2", "100nF", 63.0, 24.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_IM3", "10nF", 63.0, 26.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    for idx, (n1, n2, x) in enumerate([("SPI_SCK_A", "SPI_SCK", 26.0), ("SPI_MISO_A", "SPI_MISO", 30.0), ("SPI_MOSI_A", "SPI_MOSI", 34.0), ("ADC_CS", "ADC_CS_B", 38.0)], 1):
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_SPI{idx}", "33R", x, 33.5, pad_nets={"1": n1, "2": n2})

    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "HVQFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm",
                "U_MCU", "STM32G431KBU6", 48.5, 31.5, pad_nets={
                    "1": "3V3_DIG", "2": "MCU_OSC_IN", "3": "MCU_OSC_OUT_IC", "4": "NRST", "5": "ADC_DRDY",
                    "6": "SPI_SCK", "7": "SPI_MISO", "8": "SPI_MOSI", "9": "ADC_CS_B", "10": "IMU_CS",
                    "11": "ADC_RST", "12": "ADC_SYNC", "13": "STO_MON", "14": "GND", "15": "VDDA",
                    "16": "GND", "17": "3V3_DIG", "18": "HEEL_CUP_ADC", "21": "CAN_RX", "22": "CAN_TX",
                    "23": "SWDIO", "24": "SWCLK", "31": "BOOT0", "32": "GND", "33": "GND",
                })
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_0603_1608Metric", "FB_VDDA", "600R", 54.0, 34.0, pad_nets={"1": "3V3_DIG", "2": "VDDA"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA", "1uF", 54.0, 36.2, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA2", "100nF", 57.8, 38.0, pad_nets={"1": "VDDA", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MCU1", "100nF", 43.2, 31.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MCU2", "100nF", 53.8, 31.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NRST", "10k", 43.2, 28.8, pad_nets={"1": "3V3_DIG", "2": "NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NRST", "100nF", 43.2, 27.0, pad_nets={"1": "NRST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BOOT0", "10k", 53.8, 28.8, pad_nets={"1": "BOOT0", "2": "GND"})
    # Mandatory HSE 8 MHz +/-20 ppm crystal for ISO 11898-1 CAN-FD 5 Mbps timing (clear of left-edge SPI/NRST escape)
    kb.place_fp(board, nm, "Crystal.pretty", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_MCU", "8MHz", 44.2, 38.0, pad_nets={"1": "MCU_OSC_IN", "2": "GND", "3": "MCU_OSC_OUT", "4": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MX1", "18pF", 40.0, 37.2, pad_nets={"1": "MCU_OSC_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MX2", "18pF", 40.0, 39.0, pad_nets={"1": "MCU_OSC_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_MX_EXT", "220R", 44.2, 40.8, pad_nets={"1": "MCU_OSC_OUT_IC", "2": "MCU_OSC_OUT"})

    # CAN-FD 5 Mbps Transceiver + Split 60.4+60.4R + 4.7nF (End of Leg Trunk) + ACM2012 + PESD2CAN + STB pulldown
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", "U_CAN", "TCAN1044VDRQ1", 16.0, 35.0, pad_nets={
        "1": "CAN_TX", "2": "GND", "3": "5V", "4": "CAN_RX", "5": "3V3_DIG", "6": "CANL", "7": "CANH", "8": "CAN_STB",
    })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN", "100nF", 10.5, 34.2, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CAN_VIO", "100nF", 10.5, 36.2, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CAN_STB", "10k", 10.5, 38.2, pad_nets={"1": "CAN_STB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CT1", "60.4R", 21.8, 34.0, pad_nets={"1": "CANH", "2": "CAN_SP"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_CT2", "60.4R", 21.8, 35.8, pad_nets={"1": "CANL", "2": "CAN_SP"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_CT", "4.7nF", 21.8, 37.6, pad_nets={"1": "CAN_SP", "2": "GND"})
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_CommonModeChoke_Coilank_ACM2012", "L_CAN_CMC", "ACM2012", 26.8, 38.5, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "CANL", "4": "CANH",
    })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_CAN_ESD", "PESD2CAN", 32.0, 38.5, pad_nets={
        "1": "CANH_EXT", "2": "CANL_EXT", "3": "GND",
    })

    # Matched CAN-FD pinout w/ JointRing-6L J_BUS_OUT (no 1.85m 5V cable IR drop!)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "J_BUS", "CANFD_4P", 32.0, 44.0, rot_deg=0.0, pad_nets={"1": "CANH_EXT", "2": "CANL_EXT", "3": "STO_MON", "4": "GND", "MP": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_STO_MON", "10k", 38.2, 41.0, pad_nets={"1": "STO_MON", "2": "GND"})
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", 53.5, 42.2, pad_nets={
        "1": "3V3_DIG", "2": "SWDIO_HDR", "3": "GND", "4": "SWCLK_HDR", "5": "GND",
        "6": "NC", "7": "NC", "8": "NC", "9": "GND", "10": "NRST",
    })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWDIO", "33R", 48.2, 38.0, pad_nets={"1": "SWDIO_HDR", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWCLK", "33R", 48.2, 39.8, pad_nets={"1": "SWCLK_HDR", "2": "SWCLK"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PU", "10k", 48.2, 41.6, pad_nets={"1": "3V3_DIG", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PD", "10k", 48.2, 43.4, pad_nets={"1": "SWCLK", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", 60.2, 43.0, pad_nets={
                    "1": "SWDIO_HDR", "2": "GND", "3": "SWCLK_HDR",
                    "4": "NRST", "5": "3V3_DIG", "6": "NRST",
                })
    kb.place_fp(board, nm, "Connector_PinHeader_2.54mm.pretty", "PinHeader_1x02_P2.54mm_Vertical", "J_BOOT0", "BOOT0_DFU", 59.0, 31.5, pad_nets={"1": "3V3_DIG", "2": "BOOT0"})

    # Local 48V Tap -> F_48V -> TVS -> LM5164 (5.48V, R_FB1=178k / R_FB2=49.9k) -> U_5VA (TPS7A2050) + U_3V3 (TPS7A2033)
    kb.place_fp(board, nm, "TerminalBlock_Phoenix.pretty", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
                "J_PWR_48V", "48V_TAP", 71.5, 41.8, rot_deg=0.0, pad_nets={"1": "V48_RAW", "2": "GND"})
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_1206_3216Metric", "F_48V", "1A_125VDC_0466", 72.0, 16.5, pad_nets={"1": "V48_RAW", "2": "V48_FUSED"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA", "D_REV48", "SS210", 64.5, 15.5, pad_nets={"1": "V48_BUS", "2": "V48_FUSED"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_1206_3216Metric", "C_5V5_BLK", "10uF_100V", 64.0, 19.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA", "D_TVS48", "SMAJ58CA", 80.5, 16.5, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm", "U_5V5", "LM5164DDAR", 74.5, 24.5, pad_nets={
        "1": "GND", "2": "V48_BUS", "3": "LM_UVLO", "4": "LM_RON", "5": "LM_FB", "6": "LM_PGOOD", "7": "LM_BST", "8": "LM_SW", "9": "GND",
    })
    kb.place_fp(board, nm, "Inductor_SMD.pretty", "L_Vishay_IFSC-1515AH_4x4x1.8mm", "L_5V5", "47uH", 82.0, 24.5, pad_nets={"1": "LM_SW", "2": "5V"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_5V5_IN", "1uF_100V", 69.0, 24.5, rot_deg=90.0, pad_nets={"1": "V48_BUS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_5V5_O", "22uF_16V", 82.0, 30.2, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_BST", "2.2nF_50V", 70.0, 29.0, pad_nets={"1": "LM_BST", "2": "LM_SW"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_PGOOD", "10k", 70.0, 31.0, pad_nets={"1": "3V3_DIG", "2": "LM_PGOOD"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_RON", "100k", 75.5, 29.0, pad_nets={"1": "V48_BUS", "2": "LM_RON"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB1", "178k", 75.5, 30.8, pad_nets={"1": "5V", "2": "LM_FB"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_FB2", "49.9k", 75.5, 32.6, pad_nets={"1": "LM_FB", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO1", "100k", 70.0, 33.0, pad_nets={"1": "V48_BUS", "2": "LM_UVLO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_UVLO2", "10k", 70.0, 34.8, pad_nets={"1": "LM_UVLO", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_3V3", "TPS7A2033", 64.0, 34.2, pad_nets={"1": "5V", "2": "GND", "3": "5V", "4": "NC", "5": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_3V3_I", "1uF", 60.2, 38.0, rot_deg=90.0, pad_nets={"1": "5V", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_3V3_O", "4.7uF", 64.0, 38.0, pad_nets={"1": "3V3_DIG", "2": "GND"})

    for pl in ("F.Cu", "In1.Cu", "B.Cu"):
        kb.add_rect_zone(board, nm, pl, "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0)
    kb.add_rect_zone(board, nm, "In2.Cu", "3V3_DIG", 1.5, 1.5, W - 1.5, H - 1.5, priority=0)
    for z in board.Zones():
        ls = z.GetLayerSet()
        if ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    foot_ncls = {
        "Power": {"clearance": 0.16, "track_width": 0.45, "via_diameter": 0.50, "via_drill": 0.25},
        "DiffPair": {"clearance": 0.15, "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20},
    }
    foot_nassign = {
        "V48_BUS": "Power", "V48_RAW": "Power", "5V": "Power",
        "CANH": "DiffPair", "CANL": "DiffPair", "CANH_EXT": "DiffPair", "CANL_EXT": "DiffPair",
        "LC1_P": "DiffPair", "LC1_N": "DiffPair", "LC1_PR": "DiffPair", "LC1_NR": "DiffPair",
        "LC2_P": "DiffPair", "LC2_N": "DiffPair", "LC2_PR": "DiffPair", "LC2_NR": "DiffPair",
        "LC3_P": "DiffPair", "LC3_N": "DiffPair", "LC3_PR": "DiffPair", "LC3_NR": "DiffPair",
        "LC4_P": "DiffPair", "LC4_N": "DiffPair", "LC4_PR": "DiffPair", "LC4_NR": "DiffPair",
    }
    return board, "gait_exo_foot_grf_4l", layers, foot_ncls, foot_nassign


def build_crutch_ui_2l():
    W, H = 68.0, 36.0
    board = kb.make_board(n_copper=2, thickness_mm=1.6)
    nm: dict = {}
    kb.add_rounded_rect_outline(board, W, H, r_mm=2.0)
    layers = ["F.Cu", "B.Cu"]

    for ref, x, y in [("H1", 3.0, 3.0), ("H2", W - 3.0, 3.0), ("H3", 3.0, H - 3.0), ("H4", W - 3.0, H - 3.0)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_2.7mm_M2.5_Pad_TopBottom", ref, "M2.5", x, y, pad_nets={"1": "GND"}, default_net="GND")

    btns = [("STAND", 12.0), ("WALK", 26.0), ("SIT", 40.0), ("PAUSE", 54.0)]
    for i, (name, x) in enumerate(btns, 1):
        kb.place_fp(board, nm, "Button_Switch_SMD.pretty", "SW_SPST_B3U-1000P", f"SW_{name}", name, x, 6.8, pad_nets={"1": f"BTN_{name}_R", "2": "GND"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_PU{i}", "10k", x - 2.0, 11.4, pad_nets={"1": "3V3_DIG", "2": f"BTN_{name}_R"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_SR{i}", "1k", x + 2.0, 11.4, pad_nets={"1": f"BTN_{name}_R", "2": f"BTN_{name}"})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_DB{i}", "100nF", x - 2.0, 13.2, pad_nets={"1": f"BTN_{name}_R", "2": "GND"})
        kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-323", f"D_ESD{i}", "TVS_5V", x + 2.0, 15.8, rot_deg=90.0, pad_nets={"1": f"BTN_{name}_R", "2": "GND"})

    for i, (lr, col, rr, x) in enumerate([("D_LED_PWR", "GRN", "R_LED1", 10.0), ("D_LED_MODE", "CYA", "R_LED2", 18.0), ("D_LED_WARN", "AMB", "R_LED3", 26.0)], 1):
        # Rev 3.2 Fix: Series 330R current-limiting resistor between 3V3_DIG and LED anode (prevents MCU GPIO short!)
        kb.place_fp(board, nm, "LED_SMD.pretty", "LED_0603_1608Metric", lr, col, x, 22.8, pad_nets={"1": f"LK_{i}", "2": f"LED_A_{i}"})
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", rr, "330R", x, 25.0, pad_nets={"1": "3V3_DIG", "2": f"LED_A_{i}"})

    # Local STM32G031G8U6 MCU (EXACT DS12992 QFN-28: VDD=3, VSS=4, NRST=5, SWDIO=20, SWCLK/BOOT0=21, EPAD=29; pins 1/2=PC14/PC15!)
    kb.place_fp(board, nm, "Package_DFN_QFN.pretty", "QFN-28-1EP_4x4mm_P0.45mm_EP2.4x2.4mm",
                "U_MCU", "STM32G031G8U6", 36.0, 23.0, pad_nets={
                    "3": "3V3_DIG", "4": "GND", "5": "NRST", "29": "GND",
                    "6": "BTN_STAND", "7": "BTN_WALK", "8": "BTN_SIT", "9": "BTN_PAUSE",
                    "10": "TX_485", "11": "RX_485", "12": "DE_485",
                    "15": "LK_1", "16": "LK_2", "17": "LK_3",
                    "20": "SWDIO", "21": "SWCLK_BOOT0",
                })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_MCU1", "100nF", 31.2, 22.0, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_NRST", "10k", 31.2, 24.0, pad_nets={"1": "3V3_DIG", "2": "NRST"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_NRST", "100nF", 31.2, 25.8, pad_nets={"1": "NRST", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_BOOT0", "10k", 31.2, 27.6, pad_nets={"1": "SWCLK_BOOT0", "2": "GND"})
    kb.place_fp(board, nm, "Connector_PinHeader_1.27mm.pretty", "PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", 36.0, 31.4, rot_deg=90.0, pad_nets={
        "1": "3V3_DIG", "2": "SWDIO_HDR", "3": "GND", "4": "SWCLK_HDR", "5": "GND",
        "6": "NC", "7": "NC", "8": "NC", "9": "GND", "10": "NRST",
    })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWDIO", "33R", 42.0, 27.2, pad_nets={"1": "SWDIO_HDR", "2": "SWDIO"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWCLK", "33R", 42.0, 29.0, pad_nets={"1": "SWCLK_HDR", "2": "SWCLK_BOOT0"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SWD_PU", "10k", 42.0, 30.8, pad_nets={"1": "3V3_DIG", "2": "SWDIO"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6",
                "D_SWD_ESD", "USBLC6-4SC6", 42.0, 33.4, pad_nets={
                    "1": "SWDIO_HDR", "2": "GND", "3": "SWCLK_HDR",
                    "4": "NRST", "5": "3V3_DIG", "6": "NRST",
                })

    kb.place_fp(board, nm, "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", "U_RS485", "THVD1450DR", 49.0, 23.5, pad_nets={
        "1": "RX_485", "2": "DE_485", "3": "DE_485", "4": "TX_485",
        "5": "GND", "6": "RS485_A", "7": "RS485_B", "8": "3V3_DIG",
    })
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_485", "100nF", 43.2, 22.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_DE", "10k", 43.2, 24.5, pad_nets={"1": "DE_485", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_T", "120R", 55.2, 21.0, pad_nets={"1": "RS485_A", "2": "RS485_B"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_PU", "470R", 55.2, 22.8, pad_nets={"1": "3V3_DIG", "2": "RS485_A"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_485_PD", "470R", 55.2, 24.6, pad_nets={"1": "RS485_B", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "D_485_ESD", "SM712", 59.8, 28.5, pad_nets={"1": "RS485_A", "2": "RS485_B", "3": "GND"})

    # 5V Harness Power Input -> Reverse-Polarity Schottky (SS34) + TVS Surge + Local 3.3V LDO
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA", "D_REV5V", "SS34", 7.0, 16.5, pad_nets={"1": "5V_IN", "2": "5V_RAW"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMA", "D_PWR_TVS", "SMAJ5.0A", 5.8, 25.0, rot_deg=90.0, pad_nets={"1": "5V_IN", "2": "GND"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U_3V3", "TPS7A2033", 16.5, 29.5, pad_nets={"1": "5V_IN", "2": "GND", "3": "5V_IN", "4": "NC", "5": "3V3_DIG"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_5V_IN", "1uF", 12.2, 29.5, rot_deg=90.0, pad_nets={"1": "5V_IN", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C_3V3_1", "10uF", 21.5, 29.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_3V3_2", "100nF", 26.2, 29.5, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_MCU_BULK", "4.7uF", 26.2, 31.8, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA", "100nF", 31.2, 29.6, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_VDDA2", "1uF", 31.2, 31.4, pad_nets={"1": "3V3_DIG", "2": "GND"})
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "J_UI", "CRUTCH_RS485", 49.0, 32.0, rot_deg=0.0, pad_nets={"1": "5V_RAW", "2": "GND", "3": "RS485_A", "4": "RS485_B", "MP": "GND"})

    for fref, fx, fy in [("FID1", 7.2, 3.2), ("FID2", W - 7.2, H - 3.2), ("FID3", 7.2, H - 3.2)]:
        kb.place_fp(board, nm, "Fiducial.pretty", "Fiducial_1mm_Mask2mm", fref, "FID_1MM", fx, fy, pad_nets={})
    for pl in ("F.Cu", "B.Cu"):
        kb.add_rect_zone(board, nm, pl, "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0)
    for z in board.Zones():
        ls = z.GetLayerSet()
        if ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    kb.apply_apple_finish_and_hygiene(board)
    crutch_ncls = {"DiffPair": {"clearance": 0.15, "track_width": 0.15, "via_diameter": 0.40, "via_drill": 0.20}}
    crutch_nassign = {"RS485_A": "DiffPair", "RS485_B": "DiffPair"}
    return board, "gait_exo_crutch_ui_2l", layers, crutch_ncls, crutch_nassign


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preroute-only", action="store_true")
    ap.add_argument("--only", choices=["crutch", "foot", "joint", "pelvic"], help="Rebuild only one board")
    args = ap.parse_args()
    results = []
    priority_map = {
        "crutch": ["RS485_A", "RS485_B"],
        "foot": [
            "MCU_OSC_IN", "MCU_OSC_OUT", "MCU_OSC_OUT_IC",
            "CANH", "CANL", "CANH_EXT", "CANL_EXT",
            "LC1_P", "LC1_N", "LC1_PR", "LC1_NR",
            "LC2_P", "LC2_N", "LC2_PR", "LC2_NR",
            "LC3_P", "LC3_N", "LC3_PR", "LC3_NR",
            "LC4_P", "LC4_N", "LC4_PR", "LC4_NR",
        ],
        "joint": ["OSC_IN", "OSC_OUT", "OSC_OUT_MCU", "CANH", "CANL", "CANH_EXT", "CANL_EXT"],
        "pelvic": [
            "OSC_IN", "OSC_OUT", "OSC_OUT_MCU", "OSC32_IN", "OSC32_OUT",
            "EXI", "EXO", "EXO_IC",
            "ETH_TXP", "ETH_TXN", "ETH_RXP", "ETH_RXN",
            "USB_DP", "USB_DM",
            "CANL_H", "CANL_L", "CANL_HX", "CANL_LX",
            "CANR_H", "CANR_L", "CANR_HX", "CANR_LX",
            "RS485_A", "RS485_B",
        ],
    }
    stitch_map = {
        "crutch": [],
        "foot": [],
        "joint": ["PH_A", "PH_B", "PH_C", "SH_A", "SH_B", "SH_C", "V48_RAW", "V48_BUS"],
        "pelvic": ["V48_RAW", "V48_BUS", "V58_CHG_DOCK", "V58_CHG_FUSED", "BRK_SW"],
    }
    targets = [
        ("crutch", build_crutch_ui_2l),
        ("foot", build_foot_grf_4l),
        ("joint", build_joint_ring_6l),
        ("pelvic", build_pelvic_hub_8l),
    ]
    for key, fn in targets:
        if args.only and key != args.only:
            continue
        b, stem, layers, ncls, nassign = fn()
        results.append(_finalize(b, stem, layers, ncls, nassign, args.preroute_only, priority_map[key], stitch_map[key]))
    if not args.preroute_only and not args.only:
        (OUT_DIR / "exo12dof_kicad_suite_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
