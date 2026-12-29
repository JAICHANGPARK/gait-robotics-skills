#!/usr/bin/env python3
"""ASM-200B Compact Ankle / Hip-Yaw QDD Actuator — Rev 6.5 Real Multi-Part Build123d B-Rep Assembly.

True catalog dimensions matching master_assembly_ebom.json (ASM-200B):
  - Finned CNC Al 7075-T651 housing (Ø96 mm OD, 8.5 mm rear tapped bulkhead PCD 42: 6× M4 + 2× Ø3 dowels)
  - THK RB6013 Crossed Roller Bearing (ID 60 / OD 90 / W 13 mm, 16 rollers at midpoint R=37.5 mm)
  - Compact 2-stage 8:1 planetary sub-kit
  - PCD 42 output flange (6× M4×14 Gr 12.9 + 2× Ø3 dowels)
  - Stepped Ø100 mm rear electronics cap housing real Ø94.0 mm JointRing-6L PCB on 4× M3 @ PCD 84 mm
  - 2× Ti-6Al-4V ROM hard-stop pins (QDC_258)
"""
from __future__ import annotations

import math
from pathlib import Path
from build123d import (
    Align, Axis, BuildPart, BuildSketch, Circle, Color, Compound, Cylinder,
    Locations, Location, Mode, Plane, Rectangle, RegularPolygon, Torus,
    export_step, export_stl, extrude,
)

C_ALU_DARK = (0.28, 0.31, 0.36, 1.0)
C_ALU      = (0.76, 0.79, 0.84, 1.0)
C_STEEL    = (0.56, 0.60, 0.66, 1.0)
C_BOLT     = (0.14, 0.16, 0.19, 1.0)
C_TI       = (0.64, 0.62, 0.58, 1.0)
C_PCB      = (0.08, 0.34, 0.20, 1.0)
C_WHITE    = (0.94, 0.96, 0.98, 1.0)
C_EPDM     = (0.88, 0.34, 0.08, 1.0)
C_BRASS    = (0.85, 0.68, 0.26, 1.0)
C_COPPER   = (0.86, 0.43, 0.17, 1.0)

solids = []


def add_part(shape, name, rgba):
    s = shape.solid() if hasattr(shape, "solid") and len(shape.solids()) == 1 else shape
    s.label = name
    s.color = Color(*rgba)
    solids.append(s)


# 1. Compact Finned Housing (Ø96 mm OD, 8.5 mm rear bulkhead Z=12.0..20.5, barrel to Z=44.0)
with BuildPart() as housing:
    with BuildSketch(Plane.XY.offset(12.0)):
        Circle(radius=48.0)
        Circle(radius=11.0, mode=Mode.SUBTRACT)
    extrude(amount=8.5)
    with BuildSketch(Plane.XY.offset(20.5)):
        Circle(radius=48.0)
        Circle(radius=45.0, mode=Mode.SUBTRACT)
    extrude(amount=23.5)
    for k in range(20):
        a = k * 18.0
        with BuildSketch(Plane.XY.offset(14.0)):
            with Locations((48.6 * math.cos(math.radians(a)), 48.6 * math.sin(math.radians(a)))):
                Rectangle(2.4, 1.8, rotation=a)
        extrude(amount=28.0)
    # 6× tapped M4 holes on PCD 42 + 2× Ø3 dowels on rear bulkhead
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.XY.offset(11.9)):
            with Locations((21.0 * math.cos(math.radians(a)), 21.0 * math.sin(math.radians(a)))):
                Circle(radius=1.7)
        extrude(amount=7.5, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.XY.offset(11.9)):
            with Locations((16.5 * math.cos(math.radians(a)), 16.5 * math.sin(math.radians(a)))):
                Circle(radius=1.5)
        extrude(amount=7.0, mode=Mode.SUBTRACT)
add_part(housing.part, "QDC_251_Compact_Finned_Housing", C_ALU_DARK)

# 2. Frameless Outrunner Stator + Rotor (Z=20.6..29.6)
with BuildPart() as motor:
    with BuildSketch(Plane.XY.offset(20.6)):
        Circle(radius=40.0)
        Circle(radius=22.0, mode=Mode.SUBTRACT)
    extrude(amount=9.0)
add_part(motor.part, "QDC_255_Frameless_Stator_Rotor", C_COPPER)

# 3. Compact 2-Stage 8:1 Planetary Sub-Kit (Z=29.8..36.8)
with BuildPart() as gear:
    with BuildSketch(Plane.XY.offset(29.8)):
        Circle(radius=41.0)
        Circle(radius=11.2, mode=Mode.SUBTRACT)
    extrude(amount=7.0)
add_part(gear.part, "QDC_254_Compact_8to1_Planetary", C_STEEL)

# 4. THK RB6013 Crossed Roller Bearing (ID 60 / OD 90 / W 13 mm, raceway midpoint R=37.5 mm)
with BuildPart() as crb_o:
    with BuildSketch(Plane.XY.offset(37.0)):
        Circle(radius=45.0)
        Circle(radius=40.5, mode=Mode.SUBTRACT)
    extrude(amount=13.0)
add_part(crb_o.part, "QDC_253_RB6013_Outer_Race", C_STEEL)

with BuildPart() as crb_i:
    with BuildSketch(Plane.XY.offset(37.0)):
        Circle(radius=34.5)
        Circle(radius=30.0, mode=Mode.SUBTRACT)
    extrude(amount=13.0)
add_part(crb_i.part, "QDC_253_RB6013_Inner_Race", C_STEEL)

for k in range(16):
    a_deg = k * 22.5
    rx, ry = 37.5 * math.cos(math.radians(a_deg)), 37.5 * math.sin(math.radians(a_deg))
    tilt = 45.0 if k % 2 == 0 else -45.0
    with BuildPart() as rlr:
        Cylinder(2.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(rlr.part.rotate(Axis.X, tilt).rotate(Axis.Z, a_deg).moved(Location((rx, ry, 43.5))),
             f"QDC_253_RB6013_Roller_{k+1:02d}", C_ALU)

# 5. Compact Output Flange (PCD 42, 6× M4 + 2× Ø3 dowels)
with BuildPart() as flg:
    with BuildSketch(Plane.XY.offset(50.0)):
        Circle(radius=34.5)
        Circle(radius=11.0, mode=Mode.SUBTRACT)
    extrude(amount=4.5)
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.XY.offset(49.9)):
            with Locations((21.0 * math.cos(math.radians(a)), 21.0 * math.sin(math.radians(a)))):
                Circle(radius=2.25)
        extrude(amount=4.8, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.XY.offset(49.9)):
            with Locations((16.5 * math.cos(math.radians(a)), 16.5 * math.sin(math.radians(a)))):
                Circle(radius=1.55)
        extrude(amount=4.8, mode=Mode.SUBTRACT)
add_part(flg.part, "QDC_252_Compact_Output_Flange_PCD42", C_ALU)

for k in range(6):
    a = k * 60.0
    bx, by = 21.0 * math.cos(math.radians(a)), 21.0 * math.sin(math.radians(a))
    with BuildPart() as b:
        with Locations((bx, by, 54.55)):
            Cylinder(3.5, 4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((bx, by, 40.55)):
            Cylinder(1.95, 14.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(b.part, f"FST_C01_M4_Output_{k+1}", C_BOLT)

# 6. ROM Hard-Stop Pins (×2, Ti-6Al-4V)
for idx, a_deg in enumerate((0.0, 180.0), 1):
    with BuildPart() as stop:
        with Locations((39.0 * math.cos(math.radians(a_deg)), 39.0 * math.sin(math.radians(a_deg)), 50.1)):
            Cylinder(2.5, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(stop.part, f"QDC_258_ROM_HardStop_{idx}", C_TI)

# 7. Real Ø94.0 mm JointRing-6L PCB on 4× M3 @ PCD 84 mm inside stepped Ø100 mm cap!
with BuildPart() as pcb:
    with BuildSketch(Plane.XY.offset(6.8)):
        Circle(radius=47.0)
        Circle(radius=13.0, mode=Mode.SUBTRACT)
    extrude(amount=1.6)
add_part(pcb.part, "QDC_256_JointRing_6L_Compact_PCB", C_PCB)

for k in range(4):
    a = k * 90.0 + 45.0
    sx, sy = 42.0 * math.cos(math.radians(a)), 42.0 * math.sin(math.radians(a))
    with BuildPart() as so:
        with BuildSketch(Plane.XY.offset(8.4)):
            with Locations((sx, sy)):
                RegularPolygon(2.5, 6)
        extrude(amount=3.58)
    add_part(so.part, f"QDC_259_M3_Standoff_{k+1}", C_BRASS)

with BuildPart() as cap:
    with BuildSketch(Plane.XY.offset(1.2)):
        Circle(radius=54.0)
        Circle(radius=12.0, mode=Mode.SUBTRACT)
    extrude(amount=2.6)
    with BuildSketch(Plane.XY.offset(3.8)):
        Circle(radius=54.0)
        Circle(radius=50.0, mode=Mode.SUBTRACT)
    extrude(amount=7.55)
add_part(cap.part, "QDC_257_Stepped_PCABS_Shroud", C_WHITE)

with BuildPart() as oring:
    with Locations((0, 0, 11.68)):
        Torus(52.0, 0.30)
add_part(oring.part, "QDC_257_EPDM_ORing", C_EPDM)

result = Compound(children=solids)
print(f"ASM-200B Compact QDD total real B-Rep solids: {len(solids)}")

if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent
    export_step(result, str(out_dir / "asm200b_compact_qdd_actuator.step"))
    export_stl(result, str(out_dir / "asm200b_compact_qdd_actuator.stl"))
    print(f"Exported STEP & STL to {out_dir}")
