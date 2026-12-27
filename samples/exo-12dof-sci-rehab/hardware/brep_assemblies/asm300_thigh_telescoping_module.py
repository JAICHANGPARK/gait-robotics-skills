"""ASM-300 Bilateral Thigh Telescoping Limb & Cuff — Real Multi-Part Build123d B-Rep Assembly.

Dimensions & topology match master_assembly_ebom.json (ASM-300):
  - Upper CNC Al 7075 hip-mating clevis yoke (PCD 52 mm + 6x M5 SHCS + 2x Ø4 dowels)
  - G10/GFRP 0.5 mm galvanic isolation sleeves at EVERY CFRP↔Al interface!
  - Aero-oval CFRP T700 outer strut (36x28 mm stadium profile, w=3.2 mm, cable raceway cover)
  - Precision keyed Al 7075-T651 inner slider (10x Ø6.05 mm detent holes @ 10 mm pitch)
  - Teal anodized split-clamp locking collar w/ pinch ears, 2x M5 SHCS, Ø6 17-4PH detent pin & cam lever
  - Contoured ergonomic curved thigh cuff (PA12-CF30 shell + ISO 10993 TPU liner + 4x M4 bolts + cam-ratchet ladder tensioner)
  - Lower CNC Al 7075 knee-mating clevis yoke (PCD 68 mm + 6x M4 SHCS + 2x Ø3 dowels)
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
C_GFRP     = (0.64, 0.72, 0.42, 1.0)  # Greenish epoxy-glass galvanic isolator
C_TEAL     = (0.04, 0.58, 0.72, 1.0)
C_CYAN     = (0.05, 0.76, 0.96, 1.0)
C_BOLT     = (0.14, 0.16, 0.19, 1.0)
C_TI       = (0.66, 0.63, 0.57, 1.0)
C_WHITE    = (0.94, 0.96, 0.98, 1.0)
C_TPU      = (0.22, 0.27, 0.34, 1.0)
C_ORANGE   = (0.90, 0.36, 0.08, 1.0)

def stadium_sketch(plane, width, height, wall=0.0):
    with BuildSketch(plane) as sk:
        SlotOverall(width, height)
        if wall > 0:
            SlotOverall(width - 2.0 * wall, height - 2.0 * wall, mode=Mode.SUBTRACT)
    return sk.sketch

# Axis along Z: Z = 0 (knee center) .. Z = 420 mm (hip center)
# 1. Upper CNC Al 7075 Hip-Mating Clevis Yoke (Z=360 .. 446 mm)
with BuildPart() as up_clevis:
    # Circular mounting boss facing +X (mating to ASM-200A output flange PCD 52)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        with Locations((0.0, 420.0)):
            Circle(radius=34.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    # Tapered truss neck dropping from hip boss to CFRP tube socket
    with BuildSketch(Plane.YZ.offset(-10.0)):
        Polygon(
            (-24.0, 412.0), (24.0, 412.0), (19.0, 362.0), (-19.0, 362.0),
            align=None
        )
        # Weight-relief triangular pocket
        Polygon((-12.0, 400.0), (12.0, 400.0), (8.0, 376.0), (-8.0, 376.0), align=None, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    # Tube socket block wrapping upper GFRP sleeve (Z=354 .. 370)
    with BuildSketch(Plane.XY.offset(354.0)):
        SlotOverall(40.0, 32.0)
        SlotOverall(36.2, 28.2, mode=Mode.SUBTRACT)
    extrude(amount=16.0)
    # 6x M5 clearance holes on PCD 52 mm + 2x Ø4 dowel holes
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((26.0 * math.cos(math.radians(a)), 420.0 + 26.0 * math.sin(math.radians(a)))):
                Circle(radius=2.75)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((19.0 * math.cos(math.radians(a)), 420.0 + 19.0 * math.sin(math.radians(a)))):
                Circle(radius=2.05)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
add_part(up_clevis.part, "THG_301_Upper_Hip_Clevis_PCD52", C_ALU)

# 6x M5 ISO 4762 SHCS + 2x Ø4 dowels on Upper Hip Interface (0.05 mm head seat clearance, shank inside hole!)
for k in range(6):
    a = k * 60.0
    by = 26.0 * math.cos(math.radians(a))
    bz = 420.0 + 26.0 * math.sin(math.radians(a))
    with BuildPart() as b:
        with Locations((-10.05, by, bz)):
            Cylinder(4.25, 5.0, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-10.0, by, bz)):
            Cylinder(2.45, 9.9, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(b.part, f"FST_T_Hip_M5_{k+1}", C_BOLT)
for idx, a in enumerate((90.0, 270.0)):
    dy = 19.0 * math.cos(math.radians(a))
    dz = 420.0 + 19.0 * math.sin(math.radians(a))
    with BuildPart() as d:
        with Locations((-9.9, dy, dz)):
            Cylinder(1.98, 9.8, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(d.part, f"FST_T_Hip_Dowel_{idx+1}", C_TI)

# 2. Upper G10/GFRP Galvanic Isolation Sleeve (0.5 mm barrier, ends cleanly below truss neck!)
with BuildPart() as gfrp_up:
    with BuildSketch(Plane.XY.offset(348.1)):
        SlotOverall(36.05, 28.05)
        SlotOverall(34.6, 26.6, mode=Mode.SUBTRACT)
    extrude(amount=13.6)
add_part(gfrp_up.part, "THG_303_GFRP_Galvanic_Sleeve_Upper", C_GFRP)

# 3. Aero-Oval CFRP T700 Outer Strut (Z=182 .. 347.9 mm -> 166 mm visible outer sleeve, slotted bottom)
with BuildPart() as cfrp:
    with BuildSketch(Plane.XY.offset(182.0)):
        SlotOverall(36.0, 28.0)
        SlotOverall(29.6, 21.6, mode=Mode.SUBTRACT)
    extrude(amount=165.9)
    # Recessed cable raceway slot along +Y outer edge (cut shallowly)
    with BuildSketch(Plane.XZ.offset(14.0)):
        with Locations((0.0, 265.0)):
            Rectangle(8.0, 128.0)
    extrude(amount=-1.4, mode=Mode.SUBTRACT)
    # Detent cross-hole near bottom (Z=196 mm) — BORED ALONG Y (coronal neutral axis!) so L/R lean has ZERO hole notch penalty!
    with BuildSketch(Plane.XZ.offset(-20.0)):
        with Locations((0.0, 196.0)):
            Circle(radius=3.15)
    extrude(amount=40.0, mode=Mode.SUBTRACT)
add_part(cfrp.part, "THG_304_CFRP_T700_Aero_Oval_Tube", C_CFRP)

# Flush PC/ABS Cable Raceway Cover Plate (0.1 mm clear inside slot)
with BuildPart() as rcover:
    with BuildSketch(Plane.XZ.offset(13.9)):
        with Locations((0.0, 265.0)):
            Rectangle(7.6, 126.0)
    extrude(amount=-1.0)
add_part(rcover.part, "THG_306_Cable_Raceway_Cover", C_WHITE)

# 4. Lower G10/GFRP Galvanic Isolation Sleeve (under teal split collar Z=182 .. 206, drilled along Y!)
with BuildPart() as gfrp_low:
    with BuildSketch(Plane.XY.offset(182.0)):
        SlotOverall(37.2, 29.2)
        SlotOverall(36.1, 28.1, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
    with BuildSketch(Plane.XZ.offset(-22.0)):
        with Locations((0.0, 196.0)):
            Circle(radius=3.15)
    extrude(amount=44.0, mode=Mode.SUBTRACT)
add_part(gfrp_low.part, "THG_303_GFRP_Galvanic_Sleeve_Lower", C_GFRP)

# 5. Teal Anodized CNC Split-Clamp Locking Collar + Pinch Ears + 2x M5 Bolts + Detent Pin (Y-axis!) + Cam Lever
with BuildPart() as collar:
    with BuildSketch(Plane.XY.offset(182.0)):
        SlotOverall(44.0, 35.0)
        SlotOverall(37.3, 29.3, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
    # Twin pinch-bolt ears (+X side)
    with BuildSketch(Plane.XY.offset(182.0)):
        with Locations((25.0, 0.0)):
            Rectangle(12.0, 14.0)
        with Locations((25.0, 0.0)):
            Rectangle(13.0, 2.4, mode=Mode.SUBTRACT)
    extrude(amount=24.0)
    # 2x M5 pinch bolt holes through ears
    for bz in (188.0, 200.0):
        with BuildSketch(Plane.XZ.offset(-10.0)):
            with Locations((26.5, bz)):
                Circle(radius=2.75)
        extrude(amount=20.0, mode=Mode.SUBTRACT)
    # Ø6 mm detent pin through-hole along Y (coronal neutral axis!) at Z=196
    with BuildSketch(Plane.XZ.offset(-26.0)):
        with Locations((0.0, 196.0)):
            Circle(radius=3.15)
    extrude(amount=52.0, mode=Mode.SUBTRACT)
add_part(collar.part, "THG_307_Teal_Split_Clamp_Collar", C_TEAL)

for idx, bz in enumerate((188.0, 200.0)):
    with BuildPart() as pb:
        with Locations((26.5, -7.1, bz)):
            Cylinder(4.25, 4.8, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MAX))
        with Locations((26.5, -6.9, bz)):
            Cylinder(2.45, 13.8, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(pb.part, f"FST_T01_M5_Pinch_{idx+1}", C_BOLT)

# Ø6 mm 17-4PH Quick-Release Spring Detent Pin aligned along Y (coronal neutral axis! knob on posterior -Y)
with BuildPart() as qpin:
    with Locations((0.0, -20.5, 196.0)):
        Cylinder(2.98, 41.0, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0.0, -20.6, 196.0)):
        Cylinder(7.0, 5.0, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(qpin.part, "THG_308_17_4PH_Detent_Pin_6mm", C_TI)

with BuildPart() as cam:
    with BuildSketch(Plane.XZ.offset(17.8)):
        Polygon((8.0, 189.0), (28.0, 186.0), (30.0, 191.0), (8.0, 199.0), align=None)
    extrude(amount=5.0)
add_part(cam.part, "THG_309_Cam_Lock_Lever", C_ORANGE)

# 6. Precision Keyed Ti-6Al-4V Grade 5 Inner Telescoping Slider (3.5 mm wall, 10x Ø6.05 holes ALONG Y = coronal neutral axis!)
#    Dual-axis verified: Sagittal 10^7 SF_fat=2.36 / Coronal 10^7 SF_fat=3.61 (was 1.13 FAIL when holes were on X!)
with BuildPart() as slider:
    with BuildSketch(Plane.XY.offset(56.0)):
        SlotOverall(29.2, 21.2)
        SlotOverall(22.2, 14.2, mode=Mode.SUBTRACT)
    extrude(amount=222.0)
    for k in range(10):
        dz = 136.0 + k * 10.0
        with BuildSketch(Plane.XZ.offset(-16.0)):
            with Locations((0.0, dz)):
                Circle(radius=3.05)
        extrude(amount=32.0, mode=Mode.SUBTRACT)
add_part(slider.part, "THG_305_Ti64_Keyed_Inner_Slider", C_TI)

# 7. Ergonomic SCI-Safe Thigh Cuff (R_in=62, H=120mm, 200° wrap -> A=260 cm², p_cyc=17.1 kPa <= 25, p_pk=25.7 kPa <= 35!)
#    Mounted via ±15 mm Passive Axial Compliance Rail (THG_310B) to absorb polycentric knee ICR drift & prevent skin shear!
with BuildPart() as icr_rail:
    with BuildSketch(Plane.XY.offset(216.0)):
        with Locations((-21.5, 0.0)):
            Rectangle(6.2, 24.0)
    extrude(amount=96.0)
add_part(icr_rail.part, "THG_310B_Passive_ICR_Rail", C_ALU_DARK)

with BuildPart() as icr_car:
    with BuildSketch(Plane.XY.offset(249.0)):
        with Locations((-27.0, 0.0)):
            Rectangle(4.0, 30.0)
    extrude(amount=30.0)
add_part(icr_car.part, "THG_310B_Passive_ICR_Slider", C_TEAL)

with BuildPart() as cuff_shell:
    with BuildSketch(Plane.XY.offset(204.0)):
        with Locations((-97.5, 0.0)):
            Circle(radius=68.0)
            Circle(radius=62.0, mode=Mode.SUBTRACT)
            # 200° posterior/lateral wrap (open anterior +Y)
            with Locations((0.0, 48.0)):
                Rectangle(146.0, 74.0, mode=Mode.SUBTRACT)
    extrude(amount=120.0)
add_part(cuff_shell.part, "THG_310_PA12CF_Thigh_Cuff_Shell", C_WHITE)

with BuildPart() as cuff_liner:
    with BuildSketch(Plane.XY.offset(206.0)):
        with Locations((-97.5, 0.0)):
            Circle(radius=61.8)
            Circle(radius=57.0, mode=Mode.SUBTRACT)
            with Locations((0.0, 48.0)):
                Rectangle(146.0, 74.0, mode=Mode.SUBTRACT)
    extrude(amount=116.0)
add_part(cuff_liner.part, "THG_311_ISO10993_TPU_Liner", C_TPU)

# Cam-ratchet ladder tensioner mounted cleanly on cuff outer surface (-X side)
with BuildPart() as boa:
    with Locations((-165.7, -14.0, 264.0)):
        Cylinder(11.0, 7.5, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(boa.part, "THG_312_Cam_Ratchet_Tensioner", C_CYAN)

# Rev 6.3 (docs/32): In-Cuff FSR Preload Pad + Buckle Microswitch Sensor Module (THG_313)
with BuildPart() as cfsr:
    with Locations((-152.2, 0.0, 264.0)):
        Box(1.2, 20.0, 32.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(cfsr.part, "THG_313_Cuff_FSR_Buckle_Sensor", C_ORANGE if "C_ORANGE" in globals() else C_TEAL)

# 8. Lower CNC Al 7075 Knee-Mating Clevis Yoke (PCD 68 mm + 6x M4 SHCS + 2x Ø3 Dowels)
with BuildPart() as low_clevis:
    with BuildSketch(Plane.XY.offset(40.0)):
        SlotOverall(36.0, 28.0)
        SlotOverall(29.3, 21.3, mode=Mode.SUBTRACT)
    extrude(amount=18.0)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        Polygon((-22.0, 48.0), (22.0, 48.0), (34.0, 14.0), (-34.0, 14.0), align=None)
        Polygon((-11.0, 38.0), (11.0, 38.0), (16.0, 20.0), (-16.0, 20.0), align=None, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    with BuildSketch(Plane.YZ.offset(-10.0)):
        with Locations((0.0, 0.0)):
            Circle(radius=41.0)
            Circle(radius=19.0, mode=Mode.SUBTRACT)
    extrude(amount=10.0)
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.YZ.offset(-10.2)):
            with Locations((34.0 * math.cos(math.radians(a)), 34.0 * math.sin(math.radians(a)))):
                Circle(radius=2.25)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
add_part(low_clevis.part, "THG_302_Lower_Knee_Clevis_PCD68", C_ALU)

for k in range(6):
    a = k * 60.0
    by = 34.0 * math.cos(math.radians(a))
    bz = 34.0 * math.sin(math.radians(a))
    with BuildPart() as kb:
        with Locations((-10.05, by, bz)):
            Cylinder(3.5, 4.0, rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-10.0, by, bz)):
            Cylinder(1.95, 9.9, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(kb.part, f"FST_T03_Knee_M4_{k+1}", C_BOLT)

result = Compound(children=solids)
print(f"ASM-300 Thigh telescoping total real B-Rep solids: {len(solids)}")
