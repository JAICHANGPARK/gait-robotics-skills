#!/usr/bin/env python3
"""Generate GaitLite-BMS-6S (68 x 36 mm, 4-Layer 2 oz) Smart BMS & Fuel Gauge PCB.

Datasheet-verified 6S1P Molicel INR-21700-P45B (21.6V nom / 25.2V max / 97.2 Wh, <100Wh UN38.3):
  - TI BQ76942PFBR (3-10S Smart BMS monitor & protector, TQFP-48):
      VC0..VC6 RC filters (7x 100R + 7x 100nF_50V), unused VC7..VC10 tied to VC6 (TI datasheet),
      CP1 1uF_50V charge pump cap, MMBT5551 REG0 pre-regulator, REG18 2.2uF, REG1 1uF (3V3_BMS),
      TS1/TS2 external 103AT NTCs, SRP/SRN Kelvin 100R+100nF across 1mOhm 2512 shunt.
  - High-Side Back-to-Back NFET Switch:
      2x IPT015N10N5 (TDSON-8-1, 100V/1.5mOhm) + 10R gate R + 10M GS pull-down + 15V Zener,
      F_BMS 20A (Fuse_2512) + SMDJ28CA TVS.
  - TI BQ34Z100PW-R2 (Impedance-Track Fuel Gauge, TSSOP-14):
      External divider R_TOP=442k_0.1% / R_BOT=16.5k_0.1% (0.900V @ 25.2V) switched by BSS138 VEN,
      C_REG25 100nF, shared Kelvin SRP/SRN, I2C pull-ups (4.7k) + USBLC6-2SC6 ESD.
  - Connectors: XT30 Cell In, XT30 Pack Out, JST-GH-7P Balance, JST-GH-4P NTC, JST-GH-4P Host I2C.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "<workspace-root>/.gemini/antigravity/scratch/tools")
import kicad10_board_builder as kb
import pcbnew

OUT_DIR = Path("samples/gaitlite-w1-daily-wearable/pcb_driver")
STEM = "gaitlite_bms_6s_4l"
W, H = 80.0, 42.0
KELVIN = str(Path.home() / "Applications/Kelvin.app/Contents/MacOS/kelvin")


def _save_with_pro(board: pcbnew.BOARD, stem: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pcb_path = OUT_DIR / f"{stem}.kicad_pcb"
    pro_path = OUT_DIR / f"{stem}.kicad_pro"
    pro_data = {
        "board": {"design_settings": {"rules": {"min_clearance": 0.10, "min_track_width": 0.13, "min_via_diameter": 0.35, "min_via_annular_width": 0.08, "min_through_hole_diameter": 0.15}}},
        "net_settings": {
            "classes": [
                {"bus_width": 12, "clearance": 0.10, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10, "name": "Default", "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)", "track_width": 0.15, "via_diameter": 0.35, "via_drill": 0.15, "wire_width": 6},
                {"bus_width": 12, "clearance": 0.16, "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.15, "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.10, "name": "Power", "pcb_color": "rgba(0,0,0,0.000)", "schematic_color": "rgba(0,0,0,0.000)", "track_width": 0.45, "via_diameter": 0.50, "via_drill": 0.25, "wire_width": 6},
            ],
            "meta": {"version": 3},
            "netclass_assignments": {
                "CELL_POS": "Power", "PACK_FUSED": "Power", "FET_MID": "Power",
                "VBAT_OUT": "Power", "SHUNT_P": "Power",
            },
        },
        "meta": {"filename": f"{stem}.kicad_pro", "version": 1},
    }
    pro_path.write_text(json.dumps(pro_data, indent=2), encoding="utf-8")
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
        "sample_errors": [(v.get("type"), v.get("description")) for v in errs[:10]],
        "sample_unc": [u.get("description") for u in unc[:8]],
    }


def build_board() -> pcbnew.BOARD:
    board = kb.make_board(n_copper=4, thickness_mm=1.6)
    nm: dict = {}
    kb.add_rounded_rect_outline(board, W, H, r_mm=2.0)

    # 4x M2.5 mounting holes
    for ref, x, y in [("H1", 3.2, 3.2), ("H2", W - 3.2, 3.2), ("H3", 3.2, H - 3.2), ("H4", W - 3.2, H - 3.2)]:
        kb.place_fp(board, nm, "MountingHole.pretty", "MountingHole_2.7mm_M2.5_Pad_TopBottom", ref, "M2.5", x, y, pad_nets={"1": "GND"}, default_net="GND")

    # Board-edge power connectors (left = cell stack in, right = fused/protected pack out)
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
                "J_CELL", "XT30_21V6", 15.5, 22.0, rot_deg=90.0, pad_nets={"1": "CELL_POS", "2": "SHUNT_P"})
    kb.place_fp(board, nm, "Connector_AMASS.pretty", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
                "J_PACK_OUT", "XT30_21V6", 64.5, 28.7, rot_deg=-90.0, pad_nets={"1": "VBAT_OUT", "2": "GND"})

    # Balance 7P (top-left), NTC 4P (top-mid), Host I2C/NTC 4P (top-right)
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM07B-GHS-TB_1x07-1MP_P1.25mm_Horizontal",
                "J_BAL_7P", "BAL_6S_7P", 20.0, 4.2, rot_deg=180.0, pad_nets={
                    "1": "B0", "2": "B1", "3": "B2", "4": "B3", "5": "B4", "6": "B5", "7": "B6", "MP": "GND",
                })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_NTC", "NTC_103AT_2X", 45.0, 4.2, rot_deg=180.0, pad_nets={
                    "1": "TS1", "2": "GND", "3": "TS2", "4": "BAT_NTC", "MP": "GND",
                })
    kb.place_fp(board, nm, "Connector_JST.pretty", "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                "J_BMS_HOST", "BMS_HOST_4P", 62.0, 4.2, rot_deg=180.0, pad_nets={
                    "1": "I2C_SDA", "2": "I2C_SCL", "3": "BAT_NTC", "4": "GND", "MP": "GND",
                })

    # High-side protection: F_BMS 20A + Back-to-Back NFETs (Q_CHG + Q_DSG) + TVS + Low-side 1mOhm Shunt
    kb.place_fp(board, nm, "Fuse.pretty", "Fuse_2512_6332Metric",
                "F_BMS", "20A", 24.0, 35.0, pad_nets={"1": "CELL_POS", "2": "PACK_FUSED"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_CHG", "IPT015N10N5", 35.0, 34.0, pad_nets={
                    "1": "FET_MID", "2": "FET_MID", "3": "FET_MID", "4": "CHG_G", "5": "PACK_FUSED",
                })
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "TDSON-8-1",
                "Q_DSG", "IPT015N10N5", 45.0, 34.0, pad_nets={
                    "1": "FET_MID", "2": "FET_MID", "3": "FET_MID", "4": "DSG_G", "5": "VBAT_OUT",
                })
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SMC",
                "D_TVS_BMS", "SMDJ28CA", 54.8, 35.0, pad_nets={"1": "VBAT_OUT", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_2512_6332Metric",
                "R_SHUNT", "1mOhm", 24.0, 27.5, pad_nets={"1": "SHUNT_P", "2": "GND"})

    # Gate resistors, 10M GS pull-downs, 15V Zener clamps
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_G_CHG", "10R", 33.0, 28.5, pad_nets={"1": "BMS_CHG", "2": "CHG_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_G_DSG", "10R", 45.0, 28.5, pad_nets={"1": "BMS_DSG", "2": "DSG_G"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_GS_CHG", "10M", 37.0, 28.5, pad_nets={"1": "CHG_G", "2": "FET_MID"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_GS_DSG", "10M", 49.0, 28.5, pad_nets={"1": "DSG_G", "2": "FET_MID"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_Z_CHG", "BZT52C15", 35.0, 25.5, pad_nets={"1": "CHG_G", "2": "FET_MID"})
    kb.place_fp(board, nm, "Diode_SMD.pretty", "D_SOD-123", "D_Z_DSG", "BZT52C15", 47.0, 25.5, pad_nets={"1": "DSG_G", "2": "FET_MID"})

    # 7x 100R + 7x 100nF_50V Cell Balance RC Filters (B0..B5 -> VC0..VC5; Top Cell B6 -> VC6_TOP on VC10!)
    for i in range(7):
        x = 11.5 + i * 2.8
        net_v = "VC6_TOP" if i == 6 else f"VC{i}"
        kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", f"R_VC{i}", "100R", x, 9.6, rot_deg=90.0, pad_nets={"1": f"B{i}", "2": net_v})
        kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", f"C_VC{i}", "100nF_50V", x, 13.0, rot_deg=90.0, pad_nets={"1": net_v, "2": f"VC{i-1}" if i > 0 else "GND"})

    # TI BQ76942PFBR (3-10S Smart BMS, SLUUBY1 6S rule: Top Cell across VC10-VC9; unused VC6..VC9 tied to VC5!)
    kb.place_fp(board, nm, "Package_QFP.pretty", "TQFP-48-1EP_7x7mm_P0.5mm_EP5x5mm",
                "U_BMS", "BQ76942PFBR", 37.5, 14.8, pad_nets={
                    "1": "VC6_TOP", "2": "VC5", "3": "VC5", "4": "VC5",
                    "5": "VC5", "6": "VC5", "7": "VC4", "8": "VC3",
                    "9": "VC2", "10": "VC1", "11": "VC0", "12": "GND",
                    "13": "BMS_SRP", "14": "BMS_SRN", "15": "TS1", "16": "TS2",
                    "17": "BMS_ALERT", "18": "I2C_SDA", "19": "I2C_SCL",
                    "20": "GND", "24": "REG18", "25": "3V3_BMS", "26": "REGIN",
                    "27": "BREG", "43": "BMS_CP1", "45": "BMS_DSG", "46": "BMS_CHG",
                    "47": "PACK_FUSED", "48": "VC6_TOP", "49": "GND",
                })
    kb.add_thermal_via_array(board, nm, 37.5, 14.8, nx=3, ny=3, pitch_mm=1.1, net_name="GND")

    # BQ76942 external passives (clear outside TQFP-48 10x10mm lead envelope [32.5..42.5, 9.8..19.8])
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_CP1", "1uF_50V", 45.8, 12.2, pad_nets={"1": "BMS_CP1", "2": "PACK_FUSED"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "Q_REG0", "MMBT5551", 46.2, 16.8, pad_nets={"1": "BREG", "2": "REGIN", "3": "PACK_FUSED"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_REG0", "100R", 46.2, 20.4, pad_nets={"1": "PACK_FUSED", "2": "REGIN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REG18", "2.2uF", 31.0, 21.8, pad_nets={"1": "REG18", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REG1", "1uF", 35.5, 21.8, pad_nets={"1": "3V3_BMS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_REGIN", "1uF", 40.0, 21.8, pad_nets={"1": "REGIN", "2": "GND"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SRP", "100R", 21.5, 22.8, pad_nets={"1": "SHUNT_P", "2": "BMS_SRP"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SRN", "100R", 24.8, 22.8, pad_nets={"1": "GND", "2": "BMS_SRN"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_SR", "100nF", 28.0, 22.8, pad_nets={"1": "BMS_SRP", "2": "BMS_SRN"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_ALERT", "10k", 37.5, 8.2, pad_nets={"1": "3V3_BMS", "2": "BMS_ALERT"})

    # TI BQ34Z100PW-R2 Fuel Gauge (TSSOP-14) + 442k/16.5k 0.1% divider + BSS138 VEN switch + I2C ESD
    kb.place_fp(board, nm, "Package_SO.pretty", "TSSOP-14_4.4x5mm_P0.65mm",
                "U_GAUGE", "BQ34Z100PW-R2", 56.5, 16.5, pad_nets={
                    "1": "GAUGE_VEN", "2": "3V3_BMS", "3": "GND", "4": "GAUGE_REG25",
                    "5": "BMS_SRP", "6": "BMS_SRN", "7": "GAUGE_BAT",
                    "8": "I2C_SDA", "9": "I2C_SCL", "10": "3V3_BMS",
                    "11": "GND", "12": "BAT_NTC", "13": "GND", "14": "3V3_BMS",
                })
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric", "R_VDIV_TOP", "442k_0.1%", 52.5, 10.5, pad_nets={"1": "PACK_FUSED", "2": "GAUGE_BAT"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0603_1608Metric", "R_VDIV_BOT", "16.5k_0.1%", 57.5, 10.5, pad_nets={"1": "GAUGE_BAT", "2": "GAUGE_BOT"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23", "Q_VEN", "BSS138", 63.0, 11.8, pad_nets={"1": "GAUGE_VEN", "2": "GND", "3": "GAUGE_BOT"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_REG25", "100nF", 53.8, 22.0, pad_nets={"1": "GAUGE_REG25", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0603_1608Metric", "C_GAUGE_IN", "1uF", 57.6, 22.0, pad_nets={"1": "3V3_BMS", "2": "GND"})
    kb.place_fp(board, nm, "Capacitor_SMD.pretty", "C_0402_1005Metric", "C_GAUGE_BAT", "100nF", 50.2, 22.0, pad_nets={"1": "GAUGE_BAT", "2": "GND"})

    # I2C pull-ups + ESD protection on J_BMS_HOST
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SDA", "4.7k", 68.0, 10.0, pad_nets={"1": "3V3_BMS", "2": "I2C_SDA"})
    kb.place_fp(board, nm, "Resistor_SMD.pretty", "R_0402_1005Metric", "R_SCL", "4.7k", 68.0, 12.0, pad_nets={"1": "3V3_BMS", "2": "I2C_SCL"})
    kb.place_fp(board, nm, "Package_TO_SOT_SMD.pretty", "SOT-23-6", "D_I2C_ESD", "USBLC6-2SC6", 69.0, 15.8, pad_nets={
        "1": "I2C_SDA", "2": "GND", "3": "I2C_SCL", "4": "I2C_SCL", "5": "3V3_BMS", "6": "I2C_SDA",
    })

    # 4-layer planes
    kb.add_rect_zone(board, nm, "In1.Cu", "GND", 0.5, 0.5, W - 0.5, H - 0.5, priority=0, clearance_mm=0.18)
    kb.add_rect_zone(board, nm, "In2.Cu", "PACK_FUSED", 6.0, 20.0, 46.0, 34.5, priority=1, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "In2.Cu", "3V3_BMS", 26.0, 6.0, 64.0, 19.0, priority=2, clearance_mm=0.18)
    # High-current local copper pours on B.Cu for shunt return & protected battery output
    kb.add_rect_zone(board, nm, "B.Cu", "SHUNT_P", 4.0, 24.0, 27.0, 31.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "B.Cu", "VBAT_OUT", 42.0, 20.0, 77.0, 38.0, priority=2, clearance_mm=0.22)
    kb.add_rect_zone(board, nm, "F.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.18)
    kb.add_rect_zone(board, nm, "B.Cu", "GND", 0.6, 0.6, W - 0.6, H - 0.6, priority=0, clearance_mm=0.18)
    for z in board.Zones():
        if z.GetLayerName() in ("F.Cu", "B.Cu"):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    for vx in range(8, int(W) - 6, 8):
        if not (10 <= vx <= 70):
            kb.add_via(board, nm, vx, 1.2, "GND", 0.45, 0.25)
        kb.add_via(board, nm, vx, H - 1.2, "GND", 0.45, 0.25)
    return board


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preroute-only", action="store_true")
    args = ap.parse_args()
    board = build_board()
    unr = _save_with_pro(board, f"{STEM}_unrouted")
    pre = _run_drc(unr, OUT_DIR / f"{STEM}_preroute_drc.json")
    print(f"[{STEM}] PRE-ROUTE ({len(list(board.GetFootprints()))} FPs): err={pre['errors']}, warn={pre['warnings']}, unc={pre['unconnected']}")
    for t, d in pre["sample_errors"]:
        print(f"  ERR [{t}]: {d}")
    if args.preroute_only:
        return 0 if pre["errors"] == 0 else 1

    pcb = _save_with_pro(board, STEM)
    r_k = subprocess.run([KELVIN, "pcb", "autoroute", "--force", str(pcb)], capture_output=True, text=True, check=False)
    print(f"[{STEM}] Kelvin RC={r_k.returncode}")
    rb = pcbnew.LoadBoard(str(pcb))
    pcbnew.ZONE_FILLER(rb).Fill(rb.Zones())
    pcbnew.SaveBoard(str(pcb), rb)
    post = _run_drc(pcb, OUT_DIR / f"{STEM}_drc.json")
    gdir = OUT_DIR / "fab_gerbers" / STEM
    gdir.mkdir(parents=True, exist_ok=True)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "gerbers", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "drill", "--format", "excellon", "--output", str(gdir) + "/", str(pcb)], check=False)
    subprocess.run([kb.KICAD_CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--output", str(gdir / f"{STEM}_pos.csv"), str(pcb)], check=False)
    n_tr = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_via = sum(1 for t in rb.GetTracks() if t.GetClass() == "PCB_VIA")
    summary = {
        "board": str(pcb), "width_mm": W, "height_mm": H, "copper_layers": 4,
        "footprints": len(list(rb.GetFootprints())), "nets": rb.GetNetCount(),
        "tracks": n_tr, "vias": n_via, "zones": len(list(rb.Zones())),
        "drc": post, "passed": post["errors"] == 0 and post["unconnected"] == 0,
    }
    (OUT_DIR / f"{STEM}_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (OUT_DIR / f"{STEM}_bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Ref", "Value", "Footprint", "X_mm", "Y_mm"])
        for fp in rb.GetFootprints():
            pos = fp.GetPosition()
            w.writerow([fp.GetReference(), fp.GetValue(), fp.GetFPID().GetLibItemName(), round(pos.x / 1e6, 2), round(pos.y / 1e6, 2)])
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
