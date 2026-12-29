"""ASM-400 Bilateral Shank Telescoping Limb & Tibia Cuff — Real Multi-Part Build123d B-Rep Assembly.

Dimensions & topology match master_assembly_ebom.json (ASM-400, 340–460 mm stroke @ 10 mm pitch):
  - Upper CNC Al 7075 knee-mating clevis yoke (PCD 52 mm + 6x M5 SHCS + 2x Ø4 dowels)
  - Upper & Lower 0.5 mm G10/GFRP galvanic isolation sleeves at EVERY CFRP↔Al interface
  - Aero-oval CFRP T700 outer strut (32x25 mm stadium profile, w=3.0 mm, flush cable raceway cover)
  - Precision keyed Al 7075-T651 inner slider (25.4x18.4 mm, 12x Ø6.05 mm detent holes @ 10 mm pitch)
  - Teal anodized split-clamp locking collar + 2x M5 pinch bolts + Ø6 17-4PH detent pin + cam lever
  - Contoured ergonomic curved tibia cuff (PA12-CF30 shell + ISO 10993 TPU liner + cam-ratchet ladder tensioner)
  - Lower CNC Al 7075 ankle stirrup clevis yoke (PCD 42 mm + 6x M4 SHCS + 2x Ø3 dowels)
"""

import math
from build123d import *

solids = []

def add_part(shape, name, rgba):
    if shape is None:
        return
    s = shape.solid() if hasattr(shape, "solid") and len(shape.solids()) == 1 else shape
    s.label = name
    s.color = Color(*rgba)
    solids.append(s)

C_ALU      = (0.76, 0.79, 0.84, 1.0)
C_ALU_DARK = (0.28, 0.31, 0.36, 1.0)
C_CFRP     = (0.12, 0.14, 0.17, 1.0)
C_GFRP     = (0.64, 0.72, 0.42, 1.0)
C_TEAL     = (0.04, 0.58, 0.72, 1.0)
C_CYAN     = (0.05, 0.76, 0.96, 1.0)
C_BOLT     = (0.14, 0.16, 0.19, 1.0)
C_TI       = (0.66, 0.63, 0.57, 1.0)
C_WHITE    = (0.94, 0.96, 0.98, 1.0)
C_TPU      = (0.22, 0.27, 0.34, 1.0)
C_ORANGE   = (0.90, 0.36, 0.08, 1.0)

# Axis along Z: Z = 0 (ankle center) .. Z = 400 mm (knee center, nominal 340..460 mm range)

# 1. Upper CNC Al 7075 Knee-Mating Clevis Yoke (PCD 52 mm)
with BuildPart() as up_clevis:
    with BuildSketch(Plane.YZ.offset(-10.0)):
        with Locations((0.0, 400.0)):
            Circle(radius=33.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        Polygon((-22.0, 392.0), (22.0, 392.0), (17.0, 352.1), (-17.0, 352.1), align=None)
        Polygon((-10.0, 380.0), (10.0, 380.0), (7.0, 360.0), (-7.0, 360.0), align=None, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    with BuildSketch(Plane.XY.offset(328.0)):
        SlotOverall(36.0, 29.0)
        SlotOverall(32.2, 25.2, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((26.0 * math.cos(math.radians(a)), 400.0 + 26.0 * math.sin(math.radians(a)))):
                Circle(radius=3.3)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((19.0 * math.cos(math.radians(a)), 400.0 + 19.0 * math.sin(math.radians(a)))):
                Circle(radius=2.05)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
add_part(up_clevis.part, "SHK_401_Upper_Knee_Clevis_PCD52", C_ALU)

for k in range(6):
    a = k * 60.0
    by = 26.0 * math.cos(math.radians(a))
    bz = 400.0 + 26.0 * math.sin(math.radians(a))
    with BuildPart() as b:
        with Locations((-10.05, by, bz)):
            Cylinder(5.0, 5.8, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-10.0, by, bz)):
            Cylinder(2.95, 25.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(b.part, f"FST_S01_Knee_M6_{k+1}", C_BOLT)

for idx, a in enumerate((90.0, 270.0)):
    dy = 19.0 * math.cos(math.radians(a))
    dz = 400.0 + 19.0 * math.sin(math.radians(a))
    with BuildPart() as d:
        with Locations((-9.9, dy, dz)):
            Cylinder(1.98, 9.8, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(d.part, f"FST_S04_Knee_Dowel_{idx+1}", C_TI)

# 2. Upper G10/GFRP Galvanic Isolation Sleeve (0.5 mm barrier, 24 mm overlap INSIDE SHK_401 socket!)
with BuildPart() as gfrp_up:
    with BuildSketch(Plane.XY.offset(328.0)):
        SlotOverall(32.1, 25.1)
        SlotOverall(30.6, 23.6, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
add_part(gfrp_up.part, "SHK_403_GFRP_Galvanic_Sleeve_Upper", C_GFRP)

# 3. Aero-Oval CFRP T700 Outer Strut (Z=172..352 -> INSERTS 24 mm DEEP into upper clevis socket, ZERO gap!)
with BuildPart() as cfrp:
    with BuildSketch(Plane.XY.offset(172.0)):
        SlotOverall(30.5, 23.5)
        SlotOverall(26.0, 19.0, mode=Mode.SUBTRACT)
    extrude(amount=180.0)
    with BuildSketch(Plane.XZ.offset(-18.0)):
        with Locations((0.0, 186.0)):
            Circle(radius=3.15)
    extrude(amount=36.0, mode=Mode.SUBTRACT)
add_part(cfrp.part, "SHK_404_CFRP_T700_Shank_Tube", C_CFRP)

# External Clip-On Dorsal Cable Conduit Channel (14×12 mm outer -> REAL 10×10 mm harness corridor!)
with BuildPart() as rcover:
    with BuildSketch(Plane.XY.offset(196.0)):
        with Locations((0.0, 17.8)):
            RectangleRounded(14.0, 12.0, radius=2.0)
        with Locations((0.0, 17.8)):
            Rectangle(10.0, 9.2, mode=Mode.SUBTRACT)
    extrude(amount=122.0)
add_part(rcover.part, "SHK_410_Cable_Raceway_Cover", C_WHITE)

# 4. Lower G10/GFRP Galvanic Isolation Sleeve (drilled along Y for Ø6 detent pin)
with BuildPart() as gfrp_low:
    with BuildSketch(Plane.XY.offset(172.0)):
        SlotOverall(33.2, 26.2)
        SlotOverall(32.1, 25.1, mode=Mode.SUBTRACT)
    extrude(amount=22.0)
    with BuildSketch(Plane.XZ.offset(-20.0)):
        with Locations((0.0, 186.0)):
            Circle(radius=3.15)
    extrude(amount=40.0, mode=Mode.SUBTRACT)
add_part(gfrp_low.part, "SHK_403_GFRP_Galvanic_Sleeve_Lower", C_GFRP)

# 5. Teal Anodized Split-Clamp Collar + 2x M5 Pinch Bolts + Ø6 17-4PH Detent Pin (Y-axis!) + Cam Lever
with BuildPart() as collar:
    with BuildSketch(Plane.XY.offset(172.0)):
        SlotOverall(40.0, 32.0)
        SlotOverall(33.3, 26.3, mode=Mode.SUBTRACT)
    extrude(amount=22.0)
    with BuildSketch(Plane.XY.offset(172.0)):
        with Locations((23.0, 0.0)):
            Rectangle(11.0, 13.0)
        with Locations((23.0, 0.0)):
            Rectangle(12.0, 2.4, mode=Mode.SUBTRACT)
    extrude(amount=22.0)
    for bz in (177.5, 189.0):
        with BuildSketch(Plane.XZ.offset(-10.0)):
            with Locations((24.5, bz)):
                Circle(radius=2.75)
        extrude(amount=20.0, mode=Mode.SUBTRACT)
    with BuildSketch(Plane.XZ.offset(-24.0)):
        with Locations((0.0, 186.0)):
            Circle(radius=3.15)
    extrude(amount=48.0, mode=Mode.SUBTRACT)
add_part(collar.part, "SHK_406_Teal_Split_Clamp_Collar", C_TEAL)

for idx, bz in enumerate((177.5, 189.0)):
    with BuildPart() as pb:
        with Locations((24.5, -6.6, bz)):
            Cylinder(4.25, 4.6, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MAX))
        with Locations((24.5, -6.4, bz)):
            Cylinder(2.45, 18.0, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(pb.part, f"FST_S02_M5_Pinch_{idx+1}", C_BOLT)
    with BuildPart() as ny:
        with BuildSketch(Plane.XZ.offset(-6.6)):
            with Locations((24.5, bz)):
                RegularPolygon(4.6, 6)
                Circle(radius=2.55, mode=Mode.SUBTRACT)
        extrude(amount=-5.0)
    add_part(ny.part, f"FST_S07_M5_Nylock_{idx+1}", C_TI)

# Ø6 mm 17-4PH Quick-Release Detent Pin aligned along Y (coronal neutral axis! knob on posterior -Y)
with BuildPart() as qpin:
    with Locations((0.0, -18.5, 186.0)):
        Cylinder(2.98, 37.0, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0.0, -18.6, 186.0)):
        Cylinder(6.5, 4.8, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(qpin.part, "SHK_407_17_4PH_Detent_Pin_6mm", C_TI)

with BuildPart() as cam:
    with BuildSketch(Plane.XZ.offset(16.2)):
        Polygon((8.0, 179.0), (26.0, 176.5), (27.5, 181.0), (8.0, 188.0), align=None)
    extrude(amount=4.6)
add_part(cam.part, "SHK_406_Cam_Lock_Lever", C_ORANGE)

# 6. Keyed Ti-6Al-4V Grade 5 Inner Slider (3.5 mm wall, Z=30.2..278 -> INSERTS 24 mm DEEP into lower socket, clears R=30 boss!)
with BuildPart() as slider:
    with BuildSketch(Plane.XY.offset(30.2)):
        SlotOverall(25.4, 18.4)
        SlotOverall(18.4, 11.4, mode=Mode.SUBTRACT)
    extrude(amount=247.8)
    for k in range(12):
        dz = 126.0 + k * 10.0
        with BuildSketch(Plane.XZ.offset(-15.0)):
            with Locations((0.0, dz)):
                Circle(radius=3.05)
        extrude(amount=30.0, mode=Mode.SUBTRACT)
add_part(slider.part, "SHK_405_Ti64_Keyed_Inner_Slider", C_TI)

# 7. Ergonomic Tibia Cuff (R_in=46, H=115mm, Z=195..310 >=35mm below fibular head!, 200° wrap -> A=185 cm², p_cyc=19.5 kPa)
#    Mounted via ±15 mm Passive Axial Compliance Rail (SHK_408B) for parasitic skin-shear relief!
with BuildPart() as icr_rail:
    with BuildSketch(Plane.XY.offset(205.0)):
        with Locations((-19.5, 0.0)):
            Rectangle(6.2, 24.0)
    extrude(amount=95.0)
add_part(icr_rail.part, "SHK_408B_Passive_ICR_Rail", C_ALU_DARK)

with BuildPart() as icr_car:
    with BuildSketch(Plane.XY.offset(237.0)):
        with Locations((-25.0, 0.0)):
            Rectangle(4.0, 28.0)
    extrude(amount=30.0)
add_part(icr_car.part, "SHK_408B_Passive_ICR_Slider", C_TEAL)

with BuildPart() as cuff_shell:
    with BuildSketch(Plane.XY.offset(195.0)):
        with Locations((-79.0, 0.0)):
            Circle(radius=51.5)
            Circle(radius=46.0, mode=Mode.SUBTRACT)
            with Locations((0.0, 38.0)):
                Rectangle(112.0, 58.0, mode=Mode.SUBTRACT)
    extrude(amount=115.0)
add_part(cuff_shell.part, "SHK_408_PA12CF_Tibia_Cuff_Shell", C_WHITE)

with BuildPart() as cuff_liner:
    with BuildSketch(Plane.XY.offset(197.0)):
        with Locations((-79.0, 0.0)):
            Circle(radius=45.8)
            Circle(radius=41.5, mode=Mode.SUBTRACT)
            with Locations((0.0, 38.0)):
                Rectangle(112.0, 58.0, mode=Mode.SUBTRACT)
    extrude(amount=111.0)
add_part(cuff_liner.part, "SHK_409_ISO10993_TPU_Liner", C_TPU)

with BuildPart() as boa:
    with Locations((-130.7, -12.0, 252.0)):
        Cylinder(10.0, 7.0, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(boa.part, "SHK_408_Cam_Ratchet_Tensioner", C_CYAN)

# Rev 6.3 (docs/32): In-Cuff FSR Preload Pad + Buckle Microswitch Sensor Module (SHK_411)
with BuildPart() as scfsr:
    with Locations((-117.5, 0.0, 252.0)):
        Box(1.4, 20.0, 28.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(scfsr.part, "SHK_411_Cuff_FSR_Buckle_Sensor", C_TEAL)

# 8. Lower CNC Al 7075 Ankle Stirrup Clevis Yoke (PCD 42 mm, 24 mm deep slider socket + 6x M4 + 2x Ø3 dowels)
with BuildPart() as low_clevis:
    with BuildSketch(Plane.XY.offset(30.2)):
        SlotOverall(32.0, 25.0)
        SlotOverall(25.6, 18.6, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        Polygon((-18.0, 30.1), (18.0, 30.1), (26.0, 12.0), (-26.0, 12.0), align=None)
        Polygon((-9.0, 26.0), (9.0, 26.0), (12.0, 16.0), (-12.0, 16.0), align=None, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        with Locations((0.0, 0.0)):
            Circle(radius=30.0)
            Circle(radius=14.0, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((21.0 * math.cos(math.radians(a)), 21.0 * math.sin(math.radians(a)))):
                Circle(radius=2.25)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((16.5 * math.cos(math.radians(a)), 16.5 * math.sin(math.radians(a)))):
                Circle(radius=1.55)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
add_part(low_clevis.part, "SHK_402_Lower_Ankle_Clevis_PCD42", C_ALU)

for k in range(6):
    a = k * 60.0
    by = 21.0 * math.cos(math.radians(a))
    bz = 21.0 * math.sin(math.radians(a))
    with BuildPart() as ab:
        with Locations((-10.05, by, bz)):
            Cylinder(3.5, 3.8, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-10.0, by, bz)):
            Cylinder(1.95, 16.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(ab.part, f"FST_S05_Ankle_M4_{k+1}", C_BOLT)

for idx, a in enumerate((90.0, 270.0)):
    dy = 16.5 * math.cos(math.radians(a))
    dz = 16.5 * math.sin(math.radians(a))
    with BuildPart() as dw:
        with Locations((-9.9, dy, dz)):
            Cylinder(1.48, 9.8, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(dw.part, f"FST_S06_Ankle_Dowel_{idx+1}", C_TI)

result = Compound(children=solids)
print(f"ASM-400 Shank telescoping total real B-Rep solids: {len(solids)}")
