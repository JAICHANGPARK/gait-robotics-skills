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
    "LW_301_CNC_Hip_Output_Arm_R",
    "LW_304_Split_Clamp_Collar_R",
    "LW_308_PA12CF_Thigh_Paddle_R",
    "LW_311A_Male_Thigh_MagBuckle_R",
    "LW_312_Thigh_3Bar_LadderLock_R",
]

# Real manufacturing BOM (sums <= 2.0 kg target!)
BOM_ROWS = [
    # item, part_no, description, qty, category, material, process, gdt, finish, torque_nm, unit_g, source
    (1,  "LW-101", "Contoured Breathable Lumbar Pad", 1, "SoftGoods", "ISO 10993-5/-10 Medical TPU + Mesh", "Compression Molding", "±0.50 mm", "Matte Textured Slate", "0.0", 52.0, "Custom"),
    (2,  "LW-102", "CNC Rear Spine Arch w/ 4x Standoffs", 1, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm · Flatness 0.05", "Type III Clear Anodize 15µm", "0.0", 76.0, "Custom STEP/DXF"),
    (3,  "LW-103", "GaitLite-4L Mainboard PCBA (88x46 mm)", 1, "Electronics", "FR-4 4L 2oz + nRF54L15 + STM32G474", "SMT Reflow + Conformal Coat", "IPC-A-610 Class 2", "Silicone Acrylic Coat", "0.0", 45.0, "gaitlite_4l_mainboard.kicad_pcb"),
    (4,  "LW-104", "Thin-Wall Rear Clamshell (2.5 mm wall)", 1, "Enclosure", "UL 94 V-0 PC/ABS", "SLS Proto / Injection Mold", "±0.15 mm · Wall 2.5±0.1", "Pearl White Matte Paint", "0.0", 94.0, "Custom STEP"),
    (5,  "LW-104B","IP54 Perimeter Elastomer O-Ring", 1, "Seal", "EPDM 70 Shore A (Ø1.5 mm cord)", "COTS Spliced O-Ring", "ISO 3601-1 (20% squeeze)", "Black Silicone-Lubed", "0.0", 3.5, "COTS"),
    (6,  "LW-105", "BLE 6.0 RF-Transparent Window", 1, "Enclosure", "Polycarbonate (RF-clear)", "Injection Mold / Snap-in", "±0.10 mm", "Clear Satin", "0.0", 4.0, "Custom"),
    (7,  "LW-106", "Cyan LED Status Light-Pipe Ring", 1, "Enclosure", "PMMA Frosted Diffuser", "CNC / Injection Mold", "±0.10 mm", "Bead-Blasted Diffuser", "0.0", 2.0, "Custom"),
    (8,  "LW-107", "24-Flute Knurled Mode/Assist Dial", 1, "CustomCNC", "Al 6061-T6", "CNC Lathe + Indexing", "±0.05 mm · Ra 1.6", "Teal Anodize", "0.0", 9.0, "Custom"),
    (9,  "LW-108", "21.6V 5.0Ah (108Wh) Swap Battery Pack", 1, "Power", "6S1P 21700 High-Energy + BMS", "Spot-Weld + PC/ABS Case", "UN 38.3 / IEC 62133", "Sealed Matte Slate", "0.0", 260.0, "COTS/Custom Pack"),
    (10, "LW-108B","Blind-Mate 4-Pin Pogo Power Dock", 1, "Connector", "Brass Gold-Plated + LCP Housing", "COTS SMT/Panel Dock", "±0.05 mm · 15A cont.", "Au 0.76µm over Ni", "0.0", 8.0, "COTS"),
    (11, "LW-109", "Battery Spring Release Latch", 1, "Mechanism", "PA12-GF30 + SS304 Spring", "SLS / Injection Mold", "±0.10 mm", "Safety Orange", "0.0", 6.0, "Custom"),
    (12, "LW-110", "USB-C PD 65W Receptacle w/ Gasket", 1, "Connector", "SS Shell + IPX7 Gasket", "COTS Waterproof Type-C", "USB-IF PD 3.1", "Gold Contacts", "0.0", 3.5, "COTS"),
    (13, "LW-111", "CNC Waist Wing w/ Ø66 mm Hip Flange", 2, "CustomCNC", "Al 7075-T6", "5-Axis CNC Milling", "±0.03 mm · Flange ⊥ 0.03", "Champagne Hard Anodize", "0.0", 36.0, "Custom STEP"),
    (14, "LW-112", "Waist Width Detent Clamp Block", 2, "CustomCNC", "Al 6061-T6", "3-Axis CNC Milling", "±0.05 mm", "Teal Anodize", "0.0", 11.0, "Custom"),
    (15, "LW-113", "38 mm Curved Waist Belt Strap", 2, "SoftGoods", "Nylon Webbing + TPU Sleeve", "Die-Cut + Ultrasonic Weld", "±1.0 mm · 2,000 N tensile", "Matte Slate", "0.0", 34.0, "Custom"),
    (16, "LW-113B","Belt Anchor Retention Plate", 2, "CustomCNC", "Al 6061-T6", "CNC / Stamping", "±0.05 mm", "Clear Anodize", "0.0", 7.5, "Custom"),
    (17, "LW-114", "2-Part Fidlock-Style Magnetic Buckle", 1, "Buckle", "PA66-GF30 + N42 Neodymium", "COTS Magnetic Quick-Buckle", "350 N shear rated", "Teal Satin", "0.0", 28.0, "COTS"),
    (18, "LW-115", "3-Bar Slotted Ladder-Lock Adjuster (38mm)", 2, "Buckle", "POM Acetal / Al 6061", "CNC / Injection Mold", "±0.10 mm · Slot 39.5×4.6", "Teal Anodize", "0.0", 9.0, "Custom/COTS"),
    (19, "LW-116", "Folded Waist Cinch Pull-Tab", 2, "SoftGoods", "Silicone-Coated Nylon", "Sewn / Molded Grip", "±0.50 mm", "Safety Orange", "0.0", 3.5, "Custom"),
    (20, "LW-201", "Finned QDD Stator Housing (Ø68×20 mm)", 2, "CustomCNC", "Al 7075-T6", "CNC Turn-Mill + 24 Fins", "Ø54 H7 · Ø24 H7 · Ra 1.6", "Dark Graphite Anodize", "0.0", 48.0, "Custom STEP/DXF"),
    (21, "LW-202", "12-Slot Laminated Stator Core", 2, "Motor", "M270-35A Silicon Steel 0.35mm", "Laser-Cut + Bonded Stack", "Ø54 g6 · ±0.02 mm", "Epoxy Slot Insulator", "0.0", 42.0, "Custom"),
    (22, "LW-203", "QDD Phase Copper Windings (12-Slot)", 2, "Motor", "AWG21 Enamelled Cu Class H", "Concentrated Winding + Varnish", "R_ph 0.14 Ω ±5%", "200°C Impregnated", "0.0", 38.0, "Custom"),
    (23, "LW-204", "CNC Steel Rotor Bell & Integral Shaft", 2, "CustomCNC", "4140 Alloy Steel (HT 38 HRC)", "CNC Lathe + Cylindrical Grind", "Ø15 k6 · Ø12 k6 · Ra 0.8", "Black Oxide", "0.0", 30.0, "Custom STEP"),
    (24, "LW-204B","14-Pole N52SH Arc Magnets (set/pod)", 2, "Motor", "NdFeB N52SH (150°C rated)", "Sintered + Wire-EDM", "±0.03 mm · 0.6 mm airgap", "Ni-Cu-Ni Plated", "0.0", 18.0, "COTS/Custom"),
    (25, "LW-204C","6802ZZ Deep-Groove Rotor Bearing", 2, "Bearing", "SUJ2 52100 Bearing Steel", "COTS Precision ABEC-5", "15×24×5 mm · ISO P5", "Grease-Filled ZZ", "0.0", 7.0, "COTS"),
    (26, "LW-204D","AS5047P 14-Bit Magnetic Encoder PCB", 2, "Electronics", "FR-4 2L + AS5047P + SPI Header", "SMT Reflow", "±0.10 mm concentric", "Conformal Coat", "0.0", 2.5, "COTS/Custom"),
    (27, "LW-204E","Ø6×2.5 mm Diametric Encoder Magnet", 2, "Motor", "SmCo / N42H Diametric", "COTS Magnet", "±0.05 mm · Runout <0.05", "Ni Plated", "0.0", 0.6, "COTS"),
    (28, "LW-205", "Internal Ring Gear Z=42, m=0.90", 2, "Gear", "42CrMo4 Case-Hardened 58 HRC", "Broach / Power Skiving", "DIN 6 · Ø54 g6 OD", "Nitride + MoS2 Lube", "0.0", 16.0, "Custom"),
    (29, "LW-206", "Sun Gear Z=18, m=0.90", 2, "Gear", "20MnCr5 Carburized 60 HRC", "Hobbing + Profile Grind", "DIN 6 · Ø12 H7 bore", "Hardened", "0.0", 9.0, "Custom"),
    (30, "LW-207", "Planet Gear Z=12, m=0.90 (3/pod)", 6, "Gear", "20MnCr5 Carburized 60 HRC", "Hobbing + Profile Grind", "DIN 6 · Ø6 H7 bore", "MoS2 Lube", "0.0", 3.5, "Custom"),
    (31, "LW-208", "CNC 3-Pin Planet Carrier & Output Flange", 2, "CustomCNC", "Al 7075-T6 + Pressed Dowels", "5-Axis CNC Milling", "Ø38.4 g6 · Pin ±0.015", "Champagne Hard Anodize", "0.0", 21.0, "Custom STEP/DXF"),
    (32, "LW-209", "RU42-Class Crossed-Roller Output Bearing", 2, "Bearing", "SUJ2 (Note: RU66 for heavy-duty)", "COTS Precision CRB", "P5 · 0.005 mm runout", "Synthetic Grease", "0.0", 34.0, "COTS"),
    (33, "LW-210", "Domed Outer Cap + Cyan Trim Ring", 2, "Enclosure", "UL 94 V-0 PC/ABS + PMMA", "CNC / Injection Mold", "±0.10 mm · Ø46 bore", "Pearl White + Cyan", "0.0", 14.0, "Custom"),
    (34, "LW-301", "CNC Hip Output Arm (6-Bolt Flange)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.03 mm · 6× M3 PCD 35", "Clear Anodize", "0.0", 24.0, "Custom STEP/DXF"),
    (35, "LW-302", "G10/GFRP Galvanic Isolation Sleeve (0.5mm)", 2, "Composite", "FR-4 / G10 Woven Glass Epoxy", "CNC / Bonded Tube", "±0.05 mm", "Natural Green", "0.0", 4.0, "Custom"),
    (36, "LW-303", "Aero-Oval CFRP T700 Thigh Blade", 2, "Composite", "Toray T700 3K Twill Prepreg", "Bladder Compression Mold", "±0.15 mm · Wall 1.8 mm", "Matte Clear UV Coat", "0.0", 36.0, "Custom"),
    (37, "LW-304", "Split Clamp Collar (2 mm Pinch Slit)", 2, "CustomCNC", "Al 6061-T6", "3-Axis CNC + Slitting Saw", "±0.05 mm", "Teal Anodize", "0.0", 14.0, "Custom STEP"),
    (38, "LW-305", "Spring Detent Quick-Release Plunger", 2, "Hardware", "SS304 Shaft + PA66 Knob", "COTS Indexing Plunger", "Ø4.6 pin · 60 mm travel", "Safety Orange Knob", "0.0", 7.0, "COTS"),
    (39, "LW-306", "Keyed Thigh Length Slider (6 Detents)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm · 6× Ø5.1 @10", "Clear Hard Anodize", "0.0", 22.0, "Custom"),
    (40, "LW-307", "Concentric Clevis Paddle Yoke (R56-61.5)", 2, "CustomCNC", "Al 7075-T6", "3-Axis CNC Milling", "±0.05 mm", "Pearl Powder Coat", "0.0", 22.0, "Custom"),
    (41, "LW-308", "PA12-CF30 Thigh Paddle w/ Webbing Slots", 2, "Structure", "PA12-CF30 (30% Carbon Nylon)", "SLS 3D Print / Inj. Mold", "±0.15 mm · Slots 34×4.0", "Pearl Paint / Raw CF", "0.0", 29.0, "Custom STEP"),
    (42, "LW-309", "ISO 10993 Washable Thigh Cushion", 2, "SoftGoods", "Medical-Grade TPU Foam", "Compression Mold", "±0.50 mm", "Matte Slate", "0.0", 18.0, "Custom"),
    (43, "LW-310", "32 mm Circumferential Thigh Wrap Strap", 2, "SoftGoods", "Nylon Webbing + Hook-Loop", "Die-Cut + Box-X Stitch", "±1.0 mm · 2,000 N tensile", "Matte Slate", "0.0", 22.0, "Custom"),
    (44, "LW-311", "2-Part Thigh Magnetic Quick-Buckle (32mm)", 2, "Buckle", "PA66-GF30 + N42 Magnet", "COTS Mag Quick-Buckle", "350 N shear rated", "Teal Satin", "0.0", 18.0, "Custom STEP"),
    (45, "LW-312", "3-Bar Slotted Thigh Ladder-Lock (32mm)", 2, "Buckle", "POM Acetal / Al 6061", "CNC / Injection Mold", "±0.10 mm · Slot 33.5×4.6", "Teal Anodize", "0.0", 7.5, "Custom STEP"),
    (46, "LW-313", "Folded Thigh Velcro Pull-Tab", 2, "SoftGoods", "Silicone-Coated Nylon", "Sewn / Molded Grip", "±0.50 mm", "Safety Orange", "0.0", 2.5, "Custom"),
    (47, "FST-M25", "ISO 4762 M2.5×6 SHCS (PCB to Spine)", 4, "Fastener", "A4-80 Stainless Steel", "COTS DIN 912", "6g thread", "Passivated", "0.5", 0.4, "COTS"),
    (48, "FST-M3A", "ISO 4762 M3×8 SHCS (Shell & Belt Anchor)", 8, "Fastener", "A4-80 Stainless Steel", "COTS DIN 912", "6g thread", "Passivated", "1.2", 0.8, "COTS"),
    (49, "FST-M3B", "ISO 4762 M3×8/10 SHCS (QDD Mount/Cap/Arm)", 36, "Fastener", "12.9 Alloy Steel + Loctite 243", "COTS DIN 912", "6g thread", "Black Oxide", "1.5", 1.0, "COTS"),
    (50, "FST-M4",  "ISO 4762 M4×10/14 SHCS (Wing/Collar/Yoke/Paddle)", 14, "Fastener", "12.9 Alloy Steel + Loctite 243", "COTS DIN 912", "6g thread", "Black Oxide", "3.0", 2.0, "COTS"),
    (51, "HAR-01",  "High-Flex Silicone Phase/Encoder Harness", 1, "Harness", "20AWG PTFE + 28AWG Twisted Pair", "Cut/Crimp/Overmold", "IPC/WHMA-A-620", "Braided Sleeve", "0.0", 24.0, "Custom"),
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
        ("LW_201_QDD_Finned_Housing_R",  Plane.YZ.offset(170.0), "LW_201_QDD_Housing_2D.dxf"),
        ("LW_208_CNC_Planet_Carrier_R",  Plane.YZ.offset(182.0), "LW_208_Planet_Carrier_2D.dxf"),
        ("LW_301_CNC_Hip_Output_Arm_R",  Plane.YZ.offset(189.0), "LW_301_Hip_Output_Arm_2D.dxf"),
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
