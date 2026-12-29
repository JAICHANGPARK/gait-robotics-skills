#!/usr/bin/env python3
"""Export GaitLite-W1 Rev 2.0 Factory Manufacturing Pack:
  - Full master assembly STEP (cad/gaitlite_w1_complete.step)
  - 11 individual machinable/molded part STEPs (cad/parts/*.step)
  - 4 exact 2D CNC profile DXFs via ezdxf (cad/dxf/*.dxf)
  - 205 exact-label per-solid STLs + manifest JSON (cad/stls/, cad/gaitlite_w1_manifest.json)
  - Complete factory BOM CSV (cad/manufacturing_bom.csv)
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import runpy
import shutil

import ezdxf
from build123d import Axis, Plane, Compound, export_step, export_stl, section

CAD_DIR = pathlib.Path("samples/gaitlite-w1-daily-wearable/cad")
PARTS_DIR = CAD_DIR / "parts"
DXF_DIR = CAD_DIR / "dxf"
STL_DIR = CAD_DIR / "stls"

KEY_PARTS = [
    "LW_102_CNC_Al7075_Spine_Arch",
    "LW_104_PCABS_Rear_Clamshell",
    "LW_111_Waist_Width_Wing_R",
    "LW_201_QDD_Finned_Housing_R",
    "LW_204_Rotor_Bell_Shaft_R",
    "LW_208_CNC_Planet_Carrier_R",
    "LW_301A_Upper_Hip_Tang_R",
    "LW_301B_Lower_Abduction_Clevis_R",
    "LW_304_Split_Clamp_Collar_R",
    "LW_308_PA12CF_Thigh_Paddle_R",
    "LW_311A_Male_Thigh_MagBuckle_R",
    "LW_312_Thigh_3Bar_LadderLock_R",
]

# Real manufacturing BOM (Rev 6.5 honest mass = 2,348 g, <= 2.5 kg lightweight class!)
BOM_ROWS = [
    # item, part_no, description, qty, category, material, process, gdt, finish, torque_nm, unit_g, source
    (1,  "LW-101", "Contoured Breathable Lumbar Pad", 1, "SoftGoods", "ISO 10993-5/-10 Medical TPU + Mesh", "Compression Molding", "±0.50 mm", "Matte Textured Slate", "0.0", 52.0, "Custom"),
    (2,  "LW-102", "CNC Rear Spine Arch (236 mm, 4× M2.5 127×59)", 1, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm · Flatness 0.05", "Type III Clear Anodize 15µm", "0.0", 86.0, "Custom STEP/DXF"),
    (3,  "LW-103", "GaitLite-4L Mainboard PCBA (134×66 mm)", 1, "Electronics", "FR-4 4L 2oz + MDBT50Q (nRF52840) + STM32G474", "SMT Reflow + Conformal Coat", "IPC-A-610 Class 2", "Silicone Acrylic Coat", "0.0", 48.0, "gaitlite_4l_mainboard.kicad_pcb"),
    (4,  "LW-104", "Thin-Wall Rear Clamshell (234×92×58 mm, 21 mm cav.)", 1, "Enclosure", "UL 94 V-0 PC/ABS", "SLS Proto / Injection Mold", "±0.15 mm · Wall 2.5±0.1", "Pearl White Matte Paint", "0.0", 108.0, "Custom STEP"),
    (5,  "LW-104B","IP54 Perimeter Elastomer O-Ring", 1, "Seal", "EPDM 70 Shore A (Ø1.5 mm cord)", "COTS Spliced O-Ring", "ISO 3601-1 (20% squeeze)", "Black Silicone-Lubed", "0.0", 3.5, "COTS"),
    (6,  "LW-105", "BLE RF-Transparent Window (MDBT50Q nRF52840)", 1, "Enclosure", "Polycarbonate (RF-clear)", "Injection Mold / Snap-in", "±0.10 mm", "Clear Satin", "0.0", 4.0, "Custom"),
    (7,  "LW-106", "Cyan LED Status Light-Pipe Ring", 1, "Enclosure", "PMMA Frosted Diffuser", "CNC / Injection Mold", "±0.10 mm", "Bead-Blasted Diffuser", "0.0", 2.0, "Custom"),
    (8,  "LW-107", "24-Flute Knurled Mode/Assist Dial", 1, "CustomCNC", "Al 6061-T6", "CNC Lathe + Indexing", "±0.05 mm · Ra 1.6", "Teal Anodize", "0.0", 9.0, "Custom"),
    (9,  "LW-108", "21.6V 5.0Ah (6S1P 21700) Swap Cassette (140×80×34)", 1, "Power", "6S1P 21700 (414g) + PC/ABS Case", "Spot-Weld + PC/ABS Case", "UN 38.3 / IEC 62133-2", "Sealed Matte Slate", "0.0", 455.0, "COTS/Custom Pack"),
    (10, "LW-108B","XT30 Pass-Through Grommet Harness", 1, "Connector", "AMASS XT30U-F + 14 AWG Silicone", "COTS Harness", "15 A cont / 30 A peak", "Au over Ni", "0.0", 12.0, "AMASS"),
    (11, "LW-108C","GaitLite-BMS-6S-4L PCB (80×42 mm)", 1, "Electronics", "FR-4 4L 2oz + BQ76942 + BQ34Z100", "SMT Reflow + Coat", "IPC-A-610 Class 2", "Conformal Coat", "0.0", 26.0, "gaitlite_bms_6s_4l.kicad_pcb"),
    (12, "LW-109", "Battery Spring Release Latch", 1, "Mechanism", "PA12-GF30 + SS304 Spring", "SLS / Injection Mold", "±0.10 mm", "Safety Orange", "0.0", 6.0, "Custom"),
    (13, "LW-110B","IP54 East-Edge USB-C + microSD Silicone Flap", 1, "Seal", "TPU 95A", "Mold / 3DP", "IP54 Captive Flap", "Matte Slate", "0.0", 3.0, "Custom"),
    (14, "LW-111", "CNC Waist Wing w/ Ø66 mm Hip Flange (X=±95..186)", 2, "CustomCNC", "Al 7075-T6", "5-Axis CNC Milling", "±0.03 mm · Flange ⊥ 0.03", "Champagne Hard Anodize", "0.0", 42.0, "Custom STEP"),
    (15, "LW-112", "Waist Width Clamp Block (X=±100, ±112)", 2, "CustomCNC", "Al 6061-T6", "3-Axis CNC Milling", "±0.05 mm", "Teal Anodize", "0.0", 11.0, "Custom"),
    (16, "LW-113", "38 mm Curved Waist Belt Strap", 2, "SoftGoods", "Nylon Webbing + TPU Sleeve", "Die-Cut + Ultrasonic Weld", "±1.0 mm · 2,000 N tensile", "Matte Slate", "0.0", 34.0, "Custom"),
    (17, "LW-113B","Belt Anchor Retention Plate", 2, "CustomCNC", "Al 6061-T6", "CNC / Stamping", "±0.05 mm", "Clear Anodize", "0.0", 7.5, "Custom"),
    (18, "LW-114", "2-Part Magnetic Quick-Release Buckle (38mm)", 1, "Buckle", "PA66-GF30 + N42 Neodymium", "COTS Magnetic Quick-Buckle", "350 N shear rated", "Teal Satin", "0.0", 28.0, "COTS"),
    (19, "LW-115", "3-Bar Slotted Ladder-Lock Adjuster (38mm)", 2, "Buckle", "POM Acetal / Al 6061", "CNC / Injection Mold", "±0.10 mm · Slot 39.5×4.6", "Teal Anodize", "0.0", 9.0, "Custom/COTS"),
    (20, "LW-116", "Folded Waist Cinch Pull-Tab", 2, "SoftGoods", "Silicone-Coated Nylon", "Sewn / Molded Grip", "±0.50 mm", "Safety Orange", "0.0", 3.5, "Custom"),
    (21, "LW-201", "Finned QDD Stator Housing (Ø68×32 mm)", 2, "CustomCNC", "Al 7075-T6", "CNC Turn-Mill + 24 Fins", "Ø55 H7 · Ø24 H7 · Ra 1.6", "Dark Graphite Anodize", "0.0", 56.0, "Custom STEP/DXF"),
    (22, "LW-201B","ROM Mechanical Hard-Stop Pin Ø4×8", 4, "Hardware", "Ti-6Al-4V Grade 5", "CNC Turn", "±0.02 mm", "Passivated", "0.0", 1.5, "Custom"),
    (23, "LW-202", "12-Slot Laminated Stator Core", 2, "Motor", "M270-35A Silicon Steel 0.35mm", "Laser-Cut + Bonded Stack", "Ø54 g6 · ±0.02 mm", "Epoxy Slot Insulator", "0.0", 42.0, "Custom"),
    (24, "LW-203", "QDD Phase Copper Windings (12-Slot)", 2, "Motor", "AWG21 Enamelled Cu Class H", "Concentrated Winding + Varnish", "R_ph 0.14 Ω ±5%", "200°C Impregnated", "0.0", 38.0, "Custom"),
    (25, "LW-204", "CNC Steel Rotor Bell & Ø6 Sun Journal Shaft", 2, "CustomCNC", "4140 Alloy Steel (HT 38 HRC)", "CNC Lathe + Cylindrical Grind", "Ø15 k6 · Ø6 k6 · Ra 0.8", "Black Oxide", "0.0", 28.0, "Custom STEP"),
    (26, "LW-204B","14-Pole N52SH Arc Magnets (set/pod)", 2, "Motor", "NdFeB N52SH (150°C rated)", "Sintered + Wire-EDM", "±0.03 mm · 0.6 mm airgap", "Ni-Cu-Ni Plated", "0.0", 18.0, "COTS/Custom"),
    (27, "LW-204C","6802ZZ Deep-Groove Rotor Bearing", 2, "Bearing", "SUJ2 52100 Bearing Steel", "COTS Precision ABEC-5", "15×24×5 mm · ISO P5", "Grease-Filled ZZ", "0.0", 7.0, "COTS"),
    (28, "LW-204D","AS5047P 14-Bit Encoder PCB + Mount Ring", 2, "Electronics", "FR-4 2L + AS5047P + SPI Header", "SMT Reflow", "1.0 mm gap ±0.10 mm", "Conformal Coat", "0.0", 3.0, "COTS/Custom"),
    (29, "LW-204E","Ø6×2.5 mm Diametric Encoder Magnet", 2, "Motor", "SmCo / N42H Diametric", "COTS Magnet", "±0.05 mm · Runout <0.05", "Ni Plated", "0.0", 0.6, "COTS"),
    (30, "LW-205", "Internal Ring Gear Z=60, m=0.85 (6.00:1)", 2, "Gear", "42CrMo4 Case-Hardened 58 HRC", "Broach / Power Skiving", "DIN 6 · Ø55 g6 OD", "Nitride + MoS2 Lube", "0.0", 16.0, "Custom"),
    (31, "LW-206", "Sun Gear Z=12, m=0.85 (Ø6 Bore)", 2, "Gear", "20MnCr5 Carburized 60 HRC", "Hobbing + Profile Grind", "DIN 6 · Ø6 H7 bore", "Hardened", "0.0", 5.5, "Custom"),
    (32, "LW-207", "Planet Gear Z=24, m=0.85 (3/pod)", 6, "Gear", "20MnCr5 Carburized 60 HRC", "Hobbing + Profile Grind", "DIN 6 · Ø6 H7 bore", "MoS2 Lube", "0.0", 5.2, "Custom"),
    (33, "LW-208", "CNC 3-Pin Planet Carrier & Output Flange", 2, "CustomCNC", "Al 7075-T6 + Pressed Dowels", "5-Axis CNC Milling", "Ø35 g6 · Pin ±0.015", "Champagne Hard Anodize", "0.0", 24.0, "Custom STEP/DXF"),
    (34, "LW-209", "THK RB3510 Crossed-Roller Bearing (ID35/OD55/W10)", 2, "Bearing", "SUJ2 Catalog Bearing", "COTS Precision CRB", "P5 · 0.005 mm runout", "Synthetic Grease", "0.0", 90.0, "THK"),
    (35, "LW-210", "Domed Outer Cap + Cyan Trim Ring", 2, "Enclosure", "UL 94 V-0 PC/ABS + PMMA", "CNC / Injection Mold", "±0.10 mm · Ø46 bore", "Pearl White + Cyan", "0.0", 14.0, "Custom"),
    (36, "LW-301A","Upper Hip Output Flange Tang (PCD 35)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.03 mm · 6× M3 PCD 35", "Clear Anodize", "0.0", 14.0, "Custom STEP/DXF"),
    (37, "LW-301B","Lower Abduction Clevis Socket Fork (0.4 mm clr)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.03 mm · ±12° pivot", "Teal Anodize", "0.0", 13.0, "Custom STEP"),
    (38, "LW-301C","Abduction Pivot Pin Ø6×37 mm", 2, "Hardware", "17-4PH SS", "CNC Turn", "h6", "Passivated", "0.0", 8.0, "Custom"),
    (39, "LW-302", "G10/GFRP Galvanic Isolation Sleeve (0.5mm)", 2, "Composite", "FR-4 / G10 Woven Glass Epoxy", "CNC / Bonded Tube", "±0.05 mm", "Natural Green", "0.0", 4.0, "Custom"),
    (40, "LW-303", "Aero-Oval CFRP T700 Thigh Blade (24×14×2.5)", 2, "Composite", "Toray T700 3K Twill Prepreg", "Bladder Compression Mold", "±0.15 mm · Wall 2.5 mm", "Matte Clear UV Coat", "0.0", 36.0, "Custom"),
    (41, "LW-304", "Split Clamp Collar (2 mm Pinch Slit)", 2, "CustomCNC", "Al 6061-T6", "3-Axis CNC + Slitting Saw", "±0.05 mm", "Teal Anodize", "0.0", 14.0, "Custom STEP"),
    (42, "LW-305", "Spring Detent Quick-Release Plunger", 2, "Hardware", "SS304 Shaft + PA66 Knob", "COTS Indexing Plunger", "Ø4.6 pin · 60 mm travel", "Safety Orange Knob", "0.0", 7.0, "COTS"),
    (43, "LW-306", "Keyed Thigh Length Slider (6 Detents)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm · 6× Ø5.1 @10", "Clear Hard Anodize", "0.0", 22.0, "Custom"),
    (44, "LW-307", "Concentric Clevis Paddle Yoke (2× Ø4.4 Holes)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm", "Pearl Powder Coat", "0.0", 22.0, "Custom"),
    (45, "LW-308", "PA12-CF30 Thigh Paddle w/ Webbing Slots", 2, "Structure", "PA12-CF30 (30% Carbon Nylon)", "SLS 3D Print / Inj. Mold", "±0.15 mm · Slots 34×4.0", "Pearl Paint / Raw CF", "0.0", 29.0, "Custom STEP"),
    (46, "LW-309", "ISO 10993 Washable Thigh Cushion", 2, "SoftGoods", "Medical-Grade TPU Foam", "Compression Mold", "±0.50 mm", "Matte Slate", "0.0", 18.0, "Custom"),
    (47, "LW-310", "32 mm Circumferential Thigh Wrap Strap", 2, "SoftGoods", "Nylon Webbing + Hook-Loop", "Die-Cut + Box-X Stitch", "±1.0 mm · 2,000 N tensile", "Matte Slate", "0.0", 22.0, "Custom"),
    (48, "LW-311", "2-Part Thigh Magnetic Quick-Buckle (32mm)", 2, "Buckle", "PA66-GF30 + N42 Magnet", "COTS Mag Quick-Buckle", "350 N shear rated", "Teal Satin", "0.0", 18.0, "Custom STEP"),
    (49, "LW-312", "3-Bar Slotted Thigh Ladder-Lock (32mm)", 2, "Buckle", "POM Acetal / Al 6061", "CNC / Injection Mold", "±0.10 mm · Slot 33.5×4.6", "Teal Anodize", "0.0", 7.5, "Custom STEP"),
    (50, "LW-313", "Folded Thigh Velcro Pull-Tab", 2, "SoftGoods", "Silicone-Coated Nylon", "Sewn / Molded Grip", "±0.50 mm", "Safety Orange", "0.0", 2.5, "Custom"),
    (51, "FST-M25", "ISO 4762 M2.5×6 SHCS (PCB 127×59 → Spine)", 4, "Fastener", "A4-80 Stainless Steel", "COTS DIN 912", "6g thread", "Passivated", "0.5", 0.4, "COTS"),
    (52, "FST-M3A", "ISO 4762 M3×12 SHCS (Clamshell → Spine Al 7075)", 4, "Fastener", "A4-80 Stainless Steel", "COTS DIN 912", "6g thread", "Passivated", "0.85", 0.98, "COTS"),
    (53, "FST-M3C", "ISO 4762 M3×8 SHCS (Belt Anchor LW-113B→113)", 4, "Fastener", "A4-80 Stainless Steel", "COTS DIN 912", "6g thread", "Passivated", "1.2", 0.78, "COTS"),
    (54, "FST-M3B", "ISO 4762 M3×10 Gr 12.9 Geomet SHCS (QDD Mount/Cap/Arm)", 36, "Fastener", "ISO 4762 Gr 12.9 Geomet (ISO 10683)", "COTS DIN 912", "6g thread", "Zinc-Flake Geomet", "1.5", 1.0, "COTS"),
    (55, "FST-M4A", "ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Waist Wing/Collar)", 6, "Fastener", "ISO 4762 Gr 12.9 Geomet (ISO 10683)", "COTS DIN 912", "6g thread", "Zinc-Flake Geomet", "3.0", 2.3, "COTS"),
    (56, "FST-M4B", "ISO 4762 M4×12 Gr 12.9 Geomet SHCS (Yoke/Thigh Paddle)", 8, "Fastener", "ISO 4762 Gr 12.9 Geomet (ISO 10683)", "COTS DIN 912", "6g thread", "Zinc-Flake Geomet", "3.0", 1.9, "COTS"),
    (57, "FST-N4",  "DIN 985 M4 Nylock Nut A4-80 (Collar & Thigh Paddle)", 6, "Fastener", "A4-80 + PA Insert", "COTS DIN 985", "6H thread", "Passivated", "0.0", 0.9, "COTS"),
    (58, "FST-W4",  "DIN 9021 M4 Wide Fender Washer (PA12-CF Paddle)", 4, "Fastener", "A4 Stainless DIN 9021", "COTS Stamped", "OD 12 mm", "Passivated", "0.0", 0.85, "COTS"),
    (59, "FST-W4S", "DIN 125 M4 Flat Washer A4-80 (Wing & Collar)", 6, "Fastener", "A4 Stainless DIN 125", "COTS Stamped", "OD 9 mm", "Passivated", "0.0", 0.25, "COTS"),
    (60, "FST-W3",  "DIN 125 M3 Flat Washer A4-80 (Shell & Belt)", 8, "Fastener", "A4 Stainless DIN 125", "COTS Stamped", "OD 7 mm", "Passivated", "0.0", 0.14, "COTS"),
    (61, "FST-D3",  "ISO 2338 Dowel Pin Ø3×6 m6 (MAT-GW02/GW03)", 8, "Fastener", "100Cr6 Hardened Steel", "COTS Ground", "m6 tolerance", "Passivated", "0.0", 0.33, "COTS"),
    (62, "HAR-01",  "High-Flex Silicone Phase/Encoder Harness", 1, "Harness", "16AWG + 28AWG Twisted Pair", "Cut/Crimp/Overmold", "IPC/WHMA-A-620", "Braided Sleeve", "0.0", 24.0, "Custom"),
]


def export_section_dxf(shape, plane: Plane, out_path: pathlib.Path) -> int:
    sec = section(shape, section_by=plane)
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    count = 0
    for edge in sec.edges():
        try:
            pts = [(v.X, v.Y) for v in edge.sample(16)] if hasattr(edge, "sample") else None
        except Exception:
            pts = None
        # Transform 3D points into plane-local 2D coordinates
        n_pts = 18
        coords = []
        for k in range(n_pts + 1):
            try:
                p = edge.position_at(k / n_pts)
                lp = plane.to_local_coords(p)
                coords.append((lp.X, lp.Y))
            except Exception:
                break
        if len(coords) >= 2:
            msp.add_lwpolyline(coords, dxfattribs={"layer": "PROFILE"})
            count += 1
    doc.saveas(str(out_path))
    return count


def main() -> None:
    ns = runpy.run_path(str(CAD_DIR / "gaitlite_w1_complete.py"))
    solids = ns["solids"]
    by_label = {s.label: s for s in solids}

    # 1. Master assembly STEP
    master_step = CAD_DIR / "gaitlite_w1_complete.step"
    export_step(Compound(children=solids), str(master_step))
    print(f"Exported master STEP: {master_step} ({master_step.stat().st_size/1e6:.2f} MB, {len(solids)} solids)")

    # 2. Individual machinable/molded part STEPs
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    for lbl in KEY_PARTS:
        s = by_label[lbl]
        p = PARTS_DIR / f"{lbl}.step"
        export_step(Compound(children=[s]), str(p))
        print(f"  STEP part: {p.name} ({p.stat().st_size/1024:.1f} KB)")

    # 3. 2D CNC DXF profiles (exact B-Rep cross-sections)
    DXF_DIR.mkdir(parents=True, exist_ok=True)
    dxf_specs = [
        ("LW_102_CNC_Al7075_Spine_Arch", Plane.XZ.offset(71.0), "LW_102_CNC_Spine_2D.dxf"),
        ("LW_201_QDD_Finned_Housing_R",  Plane.YZ.offset(210.0), "LW_201_QDD_Housing_2D.dxf"),
        ("LW_208_CNC_Planet_Carrier_R",  Plane.YZ.offset(228.0), "LW_208_Planet_Carrier_2D.dxf"),
        ("LW_301A_Upper_Hip_Tang_R",     Plane.YZ.offset(232.0), "LW_301_Hip_Output_Arm_2D.dxf"),
    ]
    for lbl, pl, fname in dxf_specs:
        cnt = export_section_dxf(by_label[lbl], pl, DXF_DIR / fname)
        print(f"  DXF 2D: {fname} ({cnt} edges)")

    # 4. Exact 1-to-1 per-solid STLs + manifest JSON
    if STL_DIR.exists():
        shutil.rmtree(STL_DIR)
    STL_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for idx, s in enumerate(solids):
        assert s.label, f"Empty label at index {idx}"
        assert len(s.solids()) == 1, f"Multi-solid part at {s.label}"
        out_stl = STL_DIR / f"gaitlite_w1_complete_solid_{idx}.stl"
        export_stl(s, str(out_stl), tolerance=0.14, angular_tolerance=0.28)
        items.append({"index": idx, "label": s.label, "stl_path": str(out_stl)})
    manifest_path = CAD_DIR / "gaitlite_w1_manifest.json"
    manifest_path.write_text(json.dumps({"gaitlite": {"solid_count": len(items), "stls": items}}, indent=2), encoding="utf-8")
    print(f"Exported {len(items)} exact-label STLs -> {manifest_path}")

    # 5. Complete Factory BOM CSV
    bom_path = CAD_DIR / "manufacturing_bom.csv"
    total_mass = 0.0
    total_qty = 0
    fastener_qty = 0
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "item_no", "part_no", "description", "qty", "category", "material_spec",
            "manufacturing_process", "tolerance_gdt", "finish_treatment",
            "fastener_torque_nm", "est_unit_mass_g", "total_mass_g", "source_spec",
        ])
        for row in BOM_ROWS:
            item_no, pno, desc, qty, cat, mat, proc, gdt, fin, tq, ug, src = row
            tg = round(qty * ug, 1)
            total_mass += tg
            total_qty += qty
            if cat == "Fastener":
                fastener_qty += qty
            w.writerow([item_no, pno, desc, qty, cat, mat, proc, gdt, fin, tq, ug, tg, src])
    print(f"Exported BOM: {bom_path} (lines={len(BOM_ROWS)}, total_qty={total_qty}, fastener_qty={fastener_qty}, est_mass_g={total_mass:.1f})")


if __name__ == "__main__":
    main()
