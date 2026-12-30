"""ASM-100 Pelvis Dual-Rail Adjuster & Sculpted IP54 Chassis — Real Multi-Part Build123d B-Rep Assembly.

Original clean-room sculpted medical industrial design (NOT a plain box!):
  - Chamfered/sculpted UL 94 V-0 PC/ABS rear backpack shell w/ cooling louvers, cyan LED status bar,
    and top RF-transparent BLE 6.0 window for nRF54L15 U.FL patch antenna
  - Continuous EPDM O-ring seated cleanly in perimeter groove
  - 8x M3 tapered brass heat-set inserts + 8x M3 A4-80 SHCS perimeter fasteners
  - Contoured lumbar inner chassis shell + ISO 10993 breathable lumbar pad
  - CNC Al 7075-T651 pelvic spine frame w/ machined triangular weight-relief pockets
  - Dual MGN12H linear guide rails + 4x flanged carriage blocks + 16x M3 rail bolts
  - Bilateral telescoping pelvic width arms (310–430 mm) + teal split collars + PCD 68 hip flanges
  - Quick-swap 48 V 15S4P LiFePO4 battery cassette w/ grab handle + PelvicHub-8L PCB + E-Stop + 2x M12 + 2x XT60E-M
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

C_WHITE    = (0.94, 0.96, 0.98, 1.0)
C_CHARCOAL = (0.16, 0.19, 0.24, 1.0)
C_ALU      = (0.76, 0.79, 0.84, 1.0)
C_ALU_DARK = (0.28, 0.31, 0.36, 1.0)
C_STEEL    = (0.60, 0.64, 0.70, 1.0)
C_TEAL     = (0.04, 0.58, 0.72, 1.0)
C_CYAN     = (0.05, 0.76, 0.96, 1.0)
C_BOLT     = (0.14, 0.16, 0.19, 1.0)
C_BRASS    = (0.85, 0.68, 0.26, 1.0)
C_EPDM     = (0.88, 0.34, 0.08, 1.0)
C_PCB      = (0.08, 0.34, 0.20, 1.0)
C_BAT      = (0.18, 0.24, 0.32, 1.0)
C_RED      = (0.88, 0.14, 0.14, 1.0)
C_YELLOW   = (0.95, 0.74, 0.06, 1.0)
C_TPU      = (0.22, 0.27, 0.34, 1.0)
C_RFWIN    = (0.72, 0.84, 0.90, 0.85)

# Coordinate frame: X = left/right (-185..+185 mm hip span), Y = front(+)/back(-), Z = up(+)/down(-)

# 1. Internal CNC Al 7075-T651 Pelvic Spine Frame (X=-138..138, Y=-11.9..-0.5, Z=-76..76)
with BuildPart() as spine:
    with BuildSketch(Plane.XZ.offset(11.9)):
        RectangleRounded(276.0, 152.0, radius=16.0)
        # Weight-relief truss pockets
        for ox in (-78.0, 0.0, 78.0):
            with Locations((ox, 0.0)):
                RectangleRounded(52.0, 56.0, radius=8.0, mode=Mode.SUBTRACT)
        for ox in (-105.0, 105.0):
            for oz in (-48.0, 48.0):
                with Locations((ox, oz)):
                    Circle(radius=10.0, mode=Mode.SUBTRACT)
    extrude(amount=-11.4)
add_part(spine.part, "PEL_101_CNC_Al7075_Pelvic_Spine", C_ALU_DARK)

# 2. Dual HIWIN HGR15R Heavy-Duty Linear Guide Rails (15x15 mm, C0=25.3 kN, Y=-12..-27, Z=±48 mm, L=272 mm -> ±136 mm!)
for idx, rz in enumerate((-48.0, 48.0)):
    with BuildPart() as rail:
        with BuildSketch(Plane.XZ.offset(27.0)):
            with Locations((0.0, rz)):
                Rectangle(272.0, 15.0)
        extrude(amount=-15.0)
        # Drill 9x M4 counterbore clearance holes (recesses head so HGW15CC carriages glide over!)
        for k in range(9):
            bx = -120.0 + k * 30.0
            with BuildSketch(Plane.XZ.offset(27.1)):
                with Locations((bx, rz)):
                    Circle(radius=3.8)
            extrude(amount=-4.5, mode=Mode.SUBTRACT)
            with BuildSketch(Plane.XZ.offset(22.7)):
                with Locations((bx, rz)):
                    Circle(radius=2.25)
            extrude(amount=-11.0, mode=Mode.SUBTRACT)
    add_part(rail.part, f"PEL_104_HGR15R_Rail_{idx+1}", C_STEEL)
    # 9x M4 Gr 12.9 bolts recessed cleanly INSIDE HGR15R rail counterbores
    for k in range(9):
        bx = -120.0 + k * 30.0
        with BuildPart() as rb:
            with Locations((bx, -26.6, rz)):
                Cylinder(3.4, 3.8, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((bx, -22.8, rz)):
                Cylinder(1.95, 10.6, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(rb.part, f"FST_P04_Rail{idx+1}_M4_{k+1}", C_BOLT)

# 5 mm laser-indexed width-adjuster detent rack bar (top rail between Z=+57..+62)
with BuildPart() as rack:
    with BuildSketch(Plane.XZ.offset(26.6)):
        with Locations((0.0, 60.0)):
            Rectangle(212.0, 5.2)
        for k in range(21):
            with Locations((-100.0 + k * 10.0, 60.0)):
                Circle(radius=1.45)
    extrude(amount=-4.0)
add_part(rack.part, "PEL_107_Detent_Scale_Rack_5mm", C_BRASS)

# Synchronized LH/RH TR10x2 Lead-Screw + Center Miter Gearbox + Vertical Drive Shaft + External Top Dial Knob
with BuildPart() as leadscrew:
    with Locations((0.0, -28.0, 0.0)):
        Cylinder(5.0, 252.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
    # Visible machined thread crests along both LH (-X) and RH (+X) active lead-screw zones
    for x_t in list(range(-122, -16, 6)) + list(range(18, 124, 6)):
        with Locations((float(x_t), -28.0, 0.0)):
            Cylinder(5.8, 1.8, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(leadscrew.part, "PEL_107A_Sync_LeadScrew_LHRH", C_STEEL)

with BuildPart() as cbox:
    with Locations((0.0, -27.5, 0.0)):
        Box(36.0, 19.0, 26.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    with Locations((0.0, -32.0, 13.0)):
        Cylinder(7.5, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(cbox.part, "PEL_107B_Center_Bevel_Gearbox", C_ALU_DARK)

with BuildPart() as vshaft:
    with Locations((0.0, -32.0, 0.0)):
        Cylinder(3.5, 116.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(vshaft.part, "PEL_107C_Vertical_Drive_Shaft", C_STEEL)

with BuildPart() as wdial:
    with Locations((0.0, -32.0, 115.2)):
        Cylinder(13.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0.0, -32.0, 120.2)):
        Cylinder(16.5, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # Knurled grip scallops + index lobe for unmistakable external rotation
    for k in range(12):
        ang = math.radians(k * 30.0)
        with Locations((16.2 * math.cos(ang), -32.0 + 16.2 * math.sin(ang), 120.0)):
            Cylinder(1.6, 10.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0.0, -32.0, 130.2)):
        Cylinder(6.5, 1.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(wdial.part, "PEL_107C_External_Waist_Dial_Knob", C_EPDM)

for sx in (-1, 1):
    side = "L" if sx < 0 else "R"
    for rz in (-48.0, 48.0):
        cx = sx * 84.0
        with BuildPart() as blk:
            with BuildSketch(Plane.XZ.offset(36.5)):
                with Locations((cx, rz)):
                    RectangleRounded(38.0, 28.0, radius=3.0)
            extrude(amount=-9.4)
        add_part(blk.part, f"PEL_105_HGW15CC_Carriage_{sx}_{int(rz)}", C_TEAL)
    # Bronze/brass split lead-screw nut rigidly linking TR10x2 screw -> PEL_102 width arm (Y=-36.6)
    with BuildPart() as lnut:
        with Locations((sx * 84.0, -28.5, 0.0)):
            Box(22.0, 16.0, 18.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(lnut.part, f"PEL_107D_Brass_LeadNut_{side}", C_BRASS)

# 3. L/R Reinforced Telescoping Pelvic Width Arms (16 mm thick Al7075, X=±64..±184 -> 33 mm/side stroke on ±136 rail!)
for sx in (-1, 1):
    side = "L" if sx < 0 else "R"
    # Horizontal telescoping arm spanning carriage (sx*84) outward to hip (sx*184), Y=-36.6..-52.6
    with BuildPart() as arm:
        with BuildSketch(Plane.XZ.offset(36.6)):
            Polygon(
                (sx * 64.0, -58.0), (sx * 168.0, -36.0),
                (sx * 184.0, -28.0), (sx * 184.0, 28.0),
                (sx * 168.0, 36.0), (sx * 64.0, 58.0),
                align=None
            )
            with Locations((sx * 124.0, 0.0)):
                RectangleRounded(40.0, 26.0, radius=6.0, mode=Mode.SUBTRACT)
        extrude(amount=16.0)
    add_part(arm.part, f"PEL_102_Width_Arm_{side}", C_ALU)
    # Compact teal anodized guide collar wrapping cleanly around 16mm arm (Z=-58..+58 -> 14 mm clear of Z=±72 tie-bars!)
    with BuildPart() as col:
        with BuildSketch(Plane.XZ.offset(36.4)):
            with Locations((sx * 118.0, 0.0)):
                Rectangle(18.0, 116.0)
                Rectangle(18.4, 98.0, mode=Mode.SUBTRACT)
        extrude(amount=16.4)
    add_part(col.part, f"PEL_106_Split_Collar_{side}", C_TEAL)
    # Pleated silicone IP54 accordion slide bellows bridging shell wall (X=±150.2) -> C-Arch (X=±167.8)
    with BuildPart() as bel:
        for ri in range(4):
            bx_r = sx * (152.2 + ri * 4.4)
            with BuildSketch(Plane.YZ.offset(bx_r)):
                with Locations((-44.6, 0.0)):
                    RectangleRounded(23.5 if ri % 2 == 0 else 19.5, 112.0 if ri % 2 == 0 else 104.0, radius=3.5)
                    RectangleRounded(16.8, 76.0, radius=2.5, mode=Mode.SUBTRACT)
            extrude(amount=sx * 2.3)
    add_part(bel.part, f"PEL_106B_IP54_Slide_Bellows_{side}", C_CHARCOAL)
    # PEL_102B Forward Wrap-Around Pelvic C-Arch (Al 7075-T651, 56x16 mm iliac beam)
    # Bridges rear width arm (Y=-36.5 mm) anteriorly +95 mm past lumbar pad (Y=+21.6 mm)
    # directly to the patient Greater Trochanter hip axis (Y_HIP=+116.6 mm, Z=0.0 mm).
    # Clear of PEL_108 shell (|X|<=150 mm) by 18.0 mm; inner clear breadth = 336 mm (ANSUR II).
    y_hip = 116.6
    with BuildPart() as carch:
        with BuildSketch(Plane.YZ.offset(sx * 168.0)):
            # Rear elbow + anterior iliac beam wrapping forward to hip boss center
            Polygon(
                (-36.5, -34.0),
                (-10.0, -28.0),
                (y_hip, -28.0),
                (y_hip,  28.0),
                (-10.0,  28.0),
                (-36.5,  34.0),
                align=None,
            )
            with Locations((y_hip, 0.0)):
                Circle(radius=43.0)
            with Locations((y_hip, 0.0)):
                Circle(radius=16.0, mode=Mode.SUBTRACT)
            for oy_slot in (12.0, 50.0):
                with Locations((oy_slot, 0.0)):
                    RectangleRounded(26.0, 20.0, radius=6.0, mode=Mode.SUBTRACT)
        extrude(amount=sx * 16.0)
        # 6x M6 clearance holes on PCD 68 mm matching PEL_103 flange (MAT-01 unified!)
        for k in range(6):
            a = k * 60.0
            with BuildSketch(Plane.YZ.offset(sx * 167.8)):
                with Locations((y_hip + 34.0 * math.cos(math.radians(a)), 34.0 * math.sin(math.radians(a)))):
                    Circle(radius=3.3)
            extrude(amount=sx * 16.6, mode=Mode.SUBTRACT)
    add_part(carch.part, f"PEL_102B_Forward_Hip_CArch_{side}", C_ALU)

    # 2x M6×25 Gr 12.9 Geomet Elbow Coupling Bolts tying PEL_102 rear face -> PEL_102B C-Arch
    for bi, bz_e in enumerate((-18.0, 18.0), 1):
        with BuildPart() as eb:
            with Locations((sx * 176.0, -52.8, bz_e)):
                Cylinder(5.0, 6.0, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((sx * 176.0, -52.8, bz_e)):
                Cylinder(2.95, 25.0, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(eb.part, f"FST_P16_CArch_Elbow_M6_{side}_{bi}", C_BOLT)

    # Hip Actuator Mounting Flange coaxial with Greater Trochanter (Y=+116.6 mm, X=sx*184.1 mm)
    with BuildPart() as hfl:
        with BuildSketch(Plane.YZ.offset(sx * 184.1)):
            with Locations((y_hip, 0.0)):
                Circle(radius=43.0)
                Circle(radius=16.0, mode=Mode.SUBTRACT)
        extrude(amount=sx * 10.0)
        # 6x M6 clearance holes PCD 68 mm (MAT-01 unified!) + 2x Ø4 dowel holes
        for k in range(6):
            a = k * 60.0
            with BuildSketch(Plane.YZ.offset(sx * 183.9)):
                with Locations((y_hip + 34.0 * math.cos(math.radians(a)), 34.0 * math.sin(math.radians(a)))):
                    Circle(radius=3.3)
            extrude(amount=sx * 10.6, mode=Mode.SUBTRACT)
        for a in (90.0, 270.0):
            with BuildSketch(Plane.YZ.offset(sx * 183.9)):
                with Locations((y_hip + 26.0 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a)))):
                    Circle(radius=2.05)
            extrude(amount=sx * 10.6, mode=Mode.SUBTRACT)
    add_part(hfl.part, f"PEL_103_Hip_Flange_PCD68_{side}", C_ALU_DARK)

    # PEL_103B Fore-Aft (AP, Y-axis ±20 mm) Slotted Hip Alignment Slider Block (clear above R=43 boss)
    with BuildPart() as ap_sl:
        with BuildSketch(Plane.XY.offset(44.0)):
            with Locations((sx * 176.0, y_hip)):
                RectangleRounded(14.5, 28.0, radius=2.5)
            for oy in (-10.0, -5.0, 0.0, 5.0, 10.0):
                with Locations((sx * 176.0, y_hip + oy)):
                    Circle(radius=2.0, mode=Mode.SUBTRACT)
        extrude(amount=6.0)
    add_part(ap_sl.part, f"PEL_103B_AP_Slider_{side}", C_TEAL)

    # PEL_103C Hip Abduction/Adduction Clevis Bracket (±15° coronal yoke ears above/below PEL_103 Ø86 flange)
    for zi, sz_e in enumerate((1.0, -1.0), 1):
        with BuildPart() as abd:
            with Locations((sx * 189.0, y_hip, sz_e * 47.1)):
                Box(8.8, 16.0, 7.8, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        add_part(abd.part, f"PEL_103C_Abd_Clevis_{side}_{zi}", C_TEAL)
    for k in range(6):
        a = k * 60.0
        by = y_hip + 34.0 * math.cos(math.radians(a))
        bz = 34.0 * math.sin(math.radians(a))
        with BuildPart() as hb:
            with Locations((sx * 194.2, by, bz)):
                Cylinder(5.0, 5.8, rotation=(0, sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((sx * 194.2, by, bz)):
                Cylinder(2.95, 25.0, rotation=(0, -sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(hb.part, f"FST_P01_Hip_M6_{side}_{k+1}", C_BOLT)

# 4. Internal Electronics:
#    - Enlarged Quick-Swap 48V 15S4P Cassette (138×214×94 mm) + Exo-BMS-Charger-4L (124×76 mm)
#    - PelvicHub-8L PCB (136×96 mm) on 4× M3 standoffs (126×86 mm exact KiCad pitch!) BEHIND arm sweep (Y=-58..-60.2)
#    - 48V Busbar Power Distribution Block (dual 30A Midi fuses)
with BuildPart() as bat:
    with BuildSketch(Plane.XZ.offset(56.0)):
        with Locations((-66.0, 0.0)):
            RectangleRounded(128.0, 196.0, radius=10.0)
    extrude(amount=62.0)  # X=-130..-2, Y=-56..-118, Z=-98..+98 (clears TieBars, BMS, Baffle & Shell!)
add_part(bat.part, "PEL_115_Battery_48V_15S4P_Cassette", C_BAT)

# PEL_114B Exo-BMS-Charger-4L PCB (124×76×1.6 mm real KiCad 10 envelope) mounted cleanly behind cassette (Y=-120..-121.6)!
with BuildPart() as bms15:
    with BuildSketch(Plane.XZ.offset(120.0)):
        with Locations((-66.0, 48.0)):
            Rectangle(124.0, 76.0)
    extrude(amount=1.6)
add_part(bms15.part, "PEL_114B_Exo_BMS_Charger_4L_PCB", C_PCB)

# PEL_114C 48V Busbar Power Distribution Block (clears battery X<=-2, PCB Z>=-48, shell floor Z>=-111)
with BuildPart() as pdb48:
    with Locations((32.0, -82.0, -72.0)):
        Box(42.0, 18.0, 26.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(pdb48.part, "PEL_114C_48V_Busbar_PDB", C_BRASS)

# Ergonomic top grab handle on battery cassette (Z=98.5..105.5, clears shell ceiling Z=111!)
with BuildPart() as handle:
    with BuildSketch(Plane.XY.offset(98.5)):
        with Locations((-66.0, -88.0)):
            RectangleRounded(64.0, 14.0, radius=4.0)
            RectangleRounded(48.0, 7.0, radius=2.0, mode=Mode.SUBTRACT)
    extrude(amount=7.0)
add_part(handle.part, "PEL_115_Battery_Grab_Handle", C_TEAL)

# PEL_114 PelvicHub-8L PCB (136×96 mm) centered at X=+72, Y=-58..-60.2 (CLEAR of PEL_102 width-arm sweep Y=-36.6..-52.6!)
with BuildPart() as pcb:
    with BuildSketch(Plane.XZ.offset(58.0)):
        with Locations((72.0, 0.0)):
            Rectangle(136.0, 96.0)
    extrude(amount=2.2)
add_part(pcb.part, "PEL_114_PelvicHub_8L_PCB", C_PCB)

# Major IC / USB-C / microSD / TMP1075 / MDBT50Q (nRF52840) blocks — USB-C & microSD aligned at Y=-61.7, Z=0 (+X edge X=+138)!
for nm, ox, oz, sx_b, sz_b, col in [
    ("STM32H743", 56.0, 16.0, 22.0, 22.0, C_BOLT),
    ("MDBT50Q_nRF52840", 96.0, 26.0, 15.5, 10.5, C_STEEL),
    ("PMIC_Buck", 48.0, -24.0, 26.0, 20.0, C_BOLT),
    ("EtherCAT_LAN", 90.0, -22.0, 18.0, 18.0, C_BOLT),
    ("USB_C_USB4105", 135.5, 12.0, 9.0, 9.0, C_STEEL),
    ("microSD_DM3AT", 132.5, -6.0, 15.0, 16.0, C_STEEL),
    ("TMP1075_Hub", 72.0, 24.0, 5.0, 5.0, C_CHARCOAL),
]:
    with BuildPart() as chip:
        with Locations((ox, -60.3 - 1.5, oz)):
            Box(sx_b, 3.0, sz_b, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(chip.part, f"PEL_114_{nm}", col)

# 4× M3 Brass Standoffs at EXACT KiCad PelvicHub-8L hole pitch (126×86 mm: X=9, 135; Z=±43 mm)
# Cleanly behind PEL_102 width-arm sweep (Y=-36.6..-52.6)!
for ox in (9.0, 135.0):
    for oz in (-43.0, 43.0):
        with BuildPart() as so:
            with Locations((ox, -55.4, oz)):
                Cylinder(2.5, 4.9, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
        add_part(so.part, f"FST_P10_Standoff_M3_{int(ox)}_{int(oz)}", C_BRASS)

# 5. Contoured Lumbar Inner Shell + ISO 10993 Pad + Dual TMP117 Skin-Temp Probes (IEC 60601-1 39.5/41.0°C!)
with BuildPart() as lumbar:
    with BuildSketch(Plane.XZ.offset(-0.5)):
        RectangleRounded(268.0, 148.0, radius=22.0)
    extrude(amount=-9.0)
    for sx in (-1.0, 1.0):
        with BuildSketch(Plane.XZ.offset(-9.5)):
            with Locations((sx * 68.0, 0.0)):
                Circle(radius=7.0)
        extrude(amount=6.0, mode=Mode.SUBTRACT)
add_part(lumbar.part, "PEL_109_Lumbar_Inner_Shell", C_CHARCOAL)

with BuildPart() as pad:
    with BuildSketch(Plane.XZ.offset(-9.6)):
        RectangleRounded(228.0, 116.0, radius=24.0)
        for ox in (-54.0, 0.0, 54.0):
            with Locations((ox, 0.0)):
                SlotCenterToCenter(46.0, 10.0, rotation=90.0, mode=Mode.SUBTRACT)
        for sx in (-1.0, 1.0):
            with Locations((sx * 68.0, 0.0)):
                Circle(radius=7.5, mode=Mode.SUBTRACT)
    extrude(amount=-12.0)
add_part(pad.part, "PEL_113_ISO10993_Lumbar_Pad", C_TPU)

for side, sx in (("L", -1.0), ("R", 1.0)):
    with BuildPart() as sp:
        with Locations((sx * 68.0, 15.6, 0.0)):
            Cylinder(6.6, 10.0, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(sp.part, f"PEL_121_TMP117_Skin_Probe_{side}", C_CYAN)

# 6. Sculpted Medical-White UL 94 V-0 PC/ABS Rear Backpack Shell (Y = -24 .. -142 mm, encloses HGR15R + 16mm arm + 15S4P pack)
with BuildPart() as rear_shell:
    with BuildSketch(Plane.XZ.offset(24.0)):
        RectangleRounded(300.0, 230.0, radius=28.0)
        RectangleRounded(292.0, 222.0, radius=24.0, mode=Mode.SUBTRACT)
    extrude(amount=110.0)
    # Side pass-through slots for L/R reinforced 16mm telescoping width arms & cam-lock levers!
    for sx in (-1, 1):
        with BuildSketch(Plane.YZ.offset(sx * 144.0)):
            with Locations((-44.6, 0.0)):
                RectangleRounded(24.0, 136.0, radius=4.0)
        extrude(amount=sx * 8.0, mode=Mode.SUBTRACT)
    # Tool-free Quick-Access Side Service Bay for USB-C + microSD (+X side, ALIGNED at Y=-66.0, Z=2, clear of PEL_102!)
    with BuildSketch(Plane.YZ.offset(144.0)):
        with Locations((-66.0, 2.0)):
            RectangleRounded(26.0, 46.0, radius=4.0)
    extrude(amount=9.0, mode=Mode.SUBTRACT)
    # Real Quick-Swap Battery Bay Hatch opening on rear wall (-X bay)
    with BuildSketch(Plane.XZ.offset(139.0)):
        with Locations((-68.0, 0.0)):
            RectangleRounded(112.0, 168.0, radius=10.0)
    extrude(amount=6.0, mode=Mode.SUBTRACT)
    # Dual-zone chimney intake/exhaust cooling louvers over PelvicHub-8L (X=+56) & Battery/Regen (X=-56)
    with BuildSketch(Plane.XZ.offset(134.0)):
        RectangleRounded(300.0, 230.0, radius=28.0)
        for k in range(5):
            with Locations((-56.0, -34.0 + k * 14.0)):
                SlotCenterToCenter(64.0, 4.2, mode=Mode.SUBTRACT)
        for k in range(4):
            with Locations((56.0, -56.0 + k * 12.0)):
                SlotCenterToCenter(52.0, 3.8, mode=Mode.SUBTRACT)
        with Locations((84.0, 38.0)):
            RectangleRounded(48.0, 30.0, radius=6.0, mode=Mode.SUBTRACT)
    extrude(amount=5.0)
    with BuildSketch(Plane.XZ.offset(139.0)):
        RectangleRounded(288.0, 218.0, radius=24.0)
        for k in range(5):
            with Locations((-56.0, -34.0 + k * 14.0)):
                SlotCenterToCenter(62.0, 4.2, mode=Mode.SUBTRACT)
        for k in range(4):
            with Locations((56.0, -56.0 + k * 12.0)):
                SlotCenterToCenter(50.0, 3.8, mode=Mode.SUBTRACT)
        with Locations((84.0, 38.0)):
            RectangleRounded(48.0, 30.0, radius=6.0, mode=Mode.SUBTRACT)
    extrude(amount=3.0)
    # Opposite-side recessed 58.4V 2xMOPP charge dock cutout (-X side, Y=-94, Z=2)
    with BuildSketch(Plane.YZ.offset(-144.0)):
        with Locations((-94.0, 2.0)):
            RectangleRounded(24.0, 32.0, radius=4.0)
    extrude(amount=-9.0, mode=Mode.SUBTRACT)
    # Top roof Ø10.4 mm bore for synchronized waist-width vertical drive shaft (0, -32.0, 115.0)
    with BuildSketch(Plane.XY.offset(110.0)):
        with Locations((0.0, -32.0)):
            Circle(radius=5.2)
    extrude(amount=8.0, mode=Mode.SUBTRACT)
    for bx, bz in [(-132, -96), (-44, -96), (44, -96), (132, -96), (-132, 96), (-44, 96), (44, 96), (132, 96)]:
        with BuildSketch(Plane.XZ.offset(133.8)):
            with Locations((bx, bz)):
                Circle(radius=2.38)
        extrude(amount=5.5, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XZ.offset(139.0)):
            with Locations((bx, bz)):
                Circle(radius=1.7)
        extrude(amount=3.5, mode=Mode.SUBTRACT)
add_part(rear_shell.part, "PEL_108_PCABS_White_Backpack_Shell", C_WHITE)

# PEL_108B Tool-Free Quick-Swap Battery Bay Hatch Door (closes rear bay opening cleanly!)
with BuildPart() as bat_hatch:
    with BuildSketch(Plane.XZ.offset(142.2)):
        with Locations((-68.0, 0.0)):
            RectangleRounded(116.0, 172.0, radius=11.0)
    extrude(amount=3.2)
add_part(bat_hatch.part, "PEL_108B_Battery_QuickSwap_Hatch", C_WHITE)

# PEL_119 TPU 95A Captive IP54 Quick-Access Door (external to X=150 shell wall, aligned at Y=-66.0, Z=2!)
with BuildPart() as io_door:
    with BuildSketch(Plane.YZ.offset(150.2)):
        with Locations((-66.0, 2.0)):
            RectangleRounded(24.0, 44.0, radius=5.0)
    extrude(amount=3.2)
add_part(io_door.part, "PEL_119_IP54_USBC_microSD_Door", C_TPU)

# PEL_120 Recessed 58.4V 2xMOPP Charge Dock Bezel & Dust Cap (-X side, external to X=-150 shell wall!)
with BuildPart() as chg_bz:
    with BuildSketch(Plane.YZ.offset(-150.2)):
        with Locations((-94.0, 2.0)):
            RectangleRounded(27.0, 35.0, radius=5.0)
    extrude(amount=-3.2)
add_part(chg_bz.part, "PEL_120_Charge_Dock_58V_Port", C_YELLOW)

# BLE 6.0 RF-Transparent Top Window + Cyan LED Status Light Bar
with BuildPart() as rf_win:
    with BuildSketch(Plane.XZ.offset(134.5)):
        with Locations((84.0, 38.0)):
            RectangleRounded(47.2, 29.2, radius=5.6)
    extrude(amount=7.2)
add_part(rf_win.part, "PEL_110_BLE6_RF_Window", C_RFWIN)

with BuildPart() as led_bar:
    with BuildSketch(Plane.XZ.offset(142.1)):
        with Locations((56.0, 56.0)):
            SlotCenterToCenter(60.0, 7.0)
    extrude(amount=1.8)
add_part(led_bar.part, "PEL_111_Cyan_LED_Status_Bar", C_CYAN)

# Continuous Perimeter EPDM O-Ring Cord (Y = -22.5 .. -23.7 mm, 0.3 mm clear of rear shell!)
with BuildPart() as p_oring:
    with BuildSketch(Plane.XZ.offset(22.5)):
        RectangleRounded(296.0, 226.0, radius=26.0)
        RectangleRounded(292.4, 222.4, radius=23.8, mode=Mode.SUBTRACT)
    extrude(amount=1.2)
add_part(p_oring.part, "PEL_112_Perimeter_EPDM_ORing", C_EPDM)

# 8x M3×12 A4-80 SHCS Shell Perimeter Fasteners + 8x Brass Heat-Set Inserts (exact 1:1 w/ eBOM!)
bolt_coords = [(-132, -96), (-44, -96), (44, -96), (132, -96), (-132, 96), (-44, 96), (44, 96), (132, 96)]
for idx, (bx, bz) in enumerate(bolt_coords):
    with BuildPart() as sh:
        with Locations((bx, -142.15, bz)):
            Cylinder(2.75, 2.6, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((bx, -142.15, bz)):
            Cylinder(1.45, 12.0, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(sh.part, f"FST_P08_M3_Shell_{idx+1}", C_BOLT)
    with BuildPart() as hi:
        with BuildSketch(Plane.XZ.offset(134.1)):
            with Locations((bx, bz)):
                Circle(radius=2.3)
                Circle(radius=1.55, mode=Mode.SUBTRACT)
        extrude(amount=4.8)
    add_part(hi.part, f"FST_P07_Brass_Insert_{idx+1}", C_BRASS)

# 7. Top IP67 E-Stop Mushroom Button + 2x M12 Bulkheads + 2x XT60E-M (seated on Z=+115.0 top wall)
with BuildPart() as estop_base:
    with Locations((0.0, -68.0, 115.2)):
        Cylinder(15.0, 9.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(estop_base.part, "PEL_116_EStop_Yellow_Collar", C_YELLOW)

with BuildPart() as estop_cap:
    with Locations((0.0, -68.0, 124.3)):
        Cylinder(20.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(estop_cap.part, "PEL_116_EStop_Mushroom_Button", C_RED)

for nm_b, bx_b, col_b in [
    ("PEL_116B_Power_Button", -34.0, (0.12, 0.72, 0.28, 1.0)),
    ("PEL_116C_Mode_BLE_Button", 34.0, C_CYAN),
]:
    with BuildPart() as bguard:
        with Locations((bx_b, -68.0, 115.2)):
            Cylinder(11.0, 5.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(bguard.part, f"{nm_b}_Guard", C_CHARCOAL)
    with BuildPart() as bcap:
        with Locations((bx_b, -68.0, 120.5)):
            Cylinder(8.2, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(bcap.part, nm_b, col_b)

for idx, bx in enumerate((-96.0, 96.0)):
    with BuildPart() as m12:
        with Locations((bx, -68.0, 115.2)):
            Cylinder(8.0, 14.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(m12.part, f"PEL_117_M12_Bulkhead_{idx+1}", C_STEEL)

for idx, bx in enumerate((-68.0, 68.0)):
    with BuildPart() as xt:
        with Locations((bx, -68.0, 115.2)):
            Box(29.0, 18.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((bx, -68.0, 118.2)):
            Box(16.0, 11.0, 9.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(xt.part, f"PEL_118_XT60E_M_{idx+1}", C_YELLOW)

# 8. Therapist Spotter Grab Handles (PEL-125, L/R) + Internal Ti-6Al-4V Load Tie-Bars (PEL-125B)
#    Load path transfers DIRECTLY into CNC pelvic spine PEL-101 (ZERO shear/pull on PC/ABS plastic cover!).
#    44 mm gloved-hand knuckle clearance per ISO 13854 (Y = -142.3 .. -176.0 -> grip Ø22 mm).
for sx in (-1, 1):
    side = "L" if sx < 0 else "R"
    hx = sx * 134.0
    # Upper & lower horizontal Ti-6Al-4V standoff arms relocated to Z=±72.0 mm (14 mm clear of PEL_102/106 sweep!)
    for zi, sz_e in enumerate((-72.0, 72.0), 1):
        with BuildPart() as hbrk:
            with Locations((hx, -152.8, sz_e)):
                Box(12.0, 21.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        add_part(hbrk.part, f"PEL_125_Grab_Bracket_{side}_{zi}", C_ALU)
        # Internal Ti-6Al-4V tie-bar COAXIAL at Z=±72.0 directly linking bracket -> PEL_101 spine!
        with BuildPart() as htie:
            with Locations((sx * 136.5, -73.0, sz_e)):
                Box(9.0, 121.6, 8.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        add_part(htie.part, f"PEL_125B_Internal_TieBar_{side}_{zi}", C_STEEL)
    # Ergonomic vertical TPU-overmolded Ti-6Al-4V grip bar (Ø22 mm, Z=-78..+78 mm)
    with BuildPart() as hgrip:
        with Locations((hx, -176.0, 0.0)):
            Cylinder(11.0, 156.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        for ez in (-78.0, 78.0):
            with Locations((hx, -176.0, ez)):
                Cylinder(12.5, 4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(hgrip.part, f"PEL_125_Therapist_Grab_Handle_{side}", C_TPU)

# 9. Forged Ti-6Al-4V Overhead Ceiling BWS Harness Attachment D-Rings (PEL-126, L/R, ISO 10535 >= 2,500 N)
#    Placed at X = ±116.0 mm, Y = -36.0 mm (clear of M12 at X=±96,Y=-68, XT60 at X=±68, E-Stop at X=0).
for sx in (-1, 1):
    side = "L" if sx < 0 else "R"
    dx = sx * 116.0
    # Top mounting pad seated cleanly on Z=+115.2 mm top wall
    with BuildPart() as dpad:
        with Locations((dx, -36.0, 117.2)):
            Box(24.0, 16.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(dpad.part, f"PEL_126_BWS_Pad_{side}", C_ALU_DARK)
    # Forged vertical eye-lug D-ring (OD 30 mm / ID 16 mm, centered Z=134.4 mm, safety-orange anodized)
    with BuildPart() as dring:
        with BuildSketch(Plane.XZ.offset(36.0)):
            with Locations((dx, 134.4)):
                Circle(radius=15.0)
                Circle(radius=8.0, mode=Mode.SUBTRACT)
        extrude(amount=5.0, both=True)
    add_part(dring.part, f"PEL_126_BWS_Harness_DRing_{side}", C_EPDM)
    # Internal vertical gusset post tying top pad -> PEL_101 spine top edge (Z=76.2..110.8, Y=-23.5..-12.1)
    with BuildPart() as dpost:
        with Locations((dx, -17.8, 93.5)):
            Box(12.0, 11.4, 34.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(dpost.part, f"PEL_126B_Internal_Gusset_{side}", C_STEEL)

# 10. Rev 6.3 IP54 Splash-Labyrinth Baffles + Hydrophobic ePTFE Vent Membranes (PEL-127, L/R)
#     Mounted cleanly on interior face of louver wall (Y=-131.5..-133.5, clear of battery/PCB).
for side, cx_v, w_v, zc_v, h_v in [
    ("L", -56.0, 74.0, -6.0, 68.0),
    ("R", 56.0, 62.0, -38.0, 50.0),
]:
    with BuildPart() as baf:
        with Locations((cx_v, -132.4, zc_v)):
            Box(w_v, 1.8, h_v, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    add_part(baf.part, f"PEL_127_IP54_Baffle_ePTFE_Vent_{side}", C_ALU_DARK)

# 11. Rev 6.3 Battery-to-Lumbar Ceramic-Mica Thermal Barrier (PEL-128, IEC 62133-2)
#     Positioned cleanly between PEL_106 collar (Y=-52.8) and PEL_115 battery front face (Y=-54.0).
with BuildPart() as thbar:
    with Locations((-68.0, -53.4, 0.0)):
        Box(122.0, 1.0, 190.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(thbar.part, "PEL_128_Battery_Lumbar_Thermal_Barrier", C_YELLOW)

# 12. Rev 6.3 Directed Rear-Bottom Battery Pressure-Relief Vent Cap (PEL-129, away from patient back!)
with BuildPart() as rvent:
    with Locations((-68.0, -142.2, -96.0)):
        Cylinder(9.5, 3.2, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(rvent.part, "PEL_129_Battery_Rear_Relief_Vent", C_RED)

result = Compound(children=solids)
print(f"ASM-100 Pelvis chassis total real B-Rep solids: {len(solids)}")
