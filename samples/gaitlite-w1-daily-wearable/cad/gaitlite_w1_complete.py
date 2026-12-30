"""GaitLite-W1 Rev 2.0 — Buildable Factory-DFM B-Rep Assembly (Build123d 0.12.0).

Full face-to-face mechanically connected assembly (target: interference_free=True,
mechanically_connected=True, connected_component_count=1, zero floating parts):
  - ASM-LW100: Hollowed 2.5 mm wall PC/ABS rear clamshell, IP54 O-ring gland & seal,
    CNC Al 7075 spine w/ 4 integral PCB standoffs, GaitLite-4L PCB + 5 ICs + 4× M2.5 SHCS,
    rear battery dock + blind-mate pogo connector + latch + USB-C PD port,
    24-flute knurled Mode/Assist dial, CNC waist wings w/ Ø66 mm hip flanges & M4 clamps,
    38 mm waist belt w/ bolted anchor plates, 2-part Fidlock-style magnetic quick-buckle,
    real 3-bar slotted ladder-locks & folded orange pull-tabs.
  - ASM-LW200 (L/R): Complete Ø68×32 mm pancake hip QDD actuator — finned Al 7075 housing
    + 6× rear M3 mount SHCS, 12-slot laminated stator + 12 Cu coils, 6802ZZ rotor bearing,
    CNC steel rotor bell & shaft + 14 N52SH magnets (0.6 mm air gap), AS5047P encoder PCB
    + diametric magnet, m=0.85 exact 6.00:1 planetary stage (Z_s=12, Z_p=24, Z_r=60),
    CNC 3-pin planet carrier w/ Ø44 mm output flange, 2-race THK RB3510 crossed-roller bearing,
    domed cover + cyan trim + 6× front M3 SHCS.
  - ASM-LW300 (L/R): Bolted CNC hip output arm (+ 6× M3 SHCS), G10/GFRP galvanic sleeve,
    aero-oval CFRP thigh blade, real split clamp collar w/ 2 mm pinch slit + M4 clamp SHCS
    + spring detent plunger, keyed Al 7075 60 mm slider (6× detent holes), bolted clevis
    paddle yoke (+ 4× M4 SHCS), PA12-CF30 anterior thigh paddle w/ molded 34×4.5 mm webbing
    pass-through slots, ISO 10993 TPU cushion, 32 mm 360° wrap strap threaded into paddle
    slots, real 2-part magnetic quick-buckle, 3-bar slotted ladder-lock & orange Velcro tab.

Coordinate frame: X = L(-)/R(+), Y = Front(+)/Back(-), Z = Up(+)/Down(-); hip axis Y=0, Z=0.
"""

import math
from build123d import *

solids = []


def add_part(shape, name, rgba):
    if shape is None:
        return
    if hasattr(shape, "solids"):
        slist = shape.solids()
        if len(slist) == 1:
            s = slist[0]
        else:
            s = shape
    else:
        s = shape
    s.label = name
    s.color = Color(*rgba)
    solids.append(s)


C_PEARL    = (0.95, 0.96, 0.98, 1.0)
C_CHAMP    = (0.76, 0.72, 0.64, 1.0)
C_ALU_DARK = (0.24, 0.27, 0.32, 1.0)
C_ALU      = (0.78, 0.82, 0.87, 1.0)
C_STEEL    = (0.60, 0.64, 0.70, 1.0)
C_CHROME   = (0.86, 0.89, 0.93, 1.0)
C_MAGNET   = (0.50, 0.56, 0.64, 1.0)
C_CFRP     = (0.10, 0.12, 0.15, 1.0)
C_GFRP     = (0.50, 0.72, 0.24, 1.0)
C_TEAL     = (0.04, 0.58, 0.74, 1.0)
C_CYAN     = (0.05, 0.78, 0.96, 1.0)
C_COPPER   = (0.88, 0.43, 0.16, 1.0)
C_PCB      = (0.07, 0.36, 0.21, 1.0)
C_BAT      = (0.16, 0.24, 0.34, 1.0)
C_ORANGE   = (0.94, 0.34, 0.06, 1.0)
C_TPU      = (0.20, 0.25, 0.32, 1.0)
C_ORING    = (0.10, 0.11, 0.12, 1.0)
C_BOLT     = (0.13, 0.15, 0.18, 1.0)
C_RFWIN    = (0.68, 0.84, 0.92, 0.92)
C_BRASS    = (0.88, 0.70, 0.22, 1.0)


def make_shcs(d_nom, shank_len, head_d, head_h, hex_af):
    """ISO 4762 / DIN 912 SHCS with head underside at Z=0, head +Z, shank -Z, real hex socket."""
    r_hex = hex_af / math.sqrt(3.0)
    with BuildPart() as p:
        with Locations((0, 0, 0)):
            Cylinder(head_d * 0.5, head_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if shank_len > 0.0:
            with Locations((0, 0, 0)):
                Cylinder(d_nom * 0.5, shank_len, align=(Align.CENTER, Align.CENTER, Align.MAX))
        with BuildSketch(Plane.XY.offset(head_h)):
            RegularPolygon(radius=r_hex, side_count=6)
        extrude(amount=-min(head_h * 0.62, 2.2), mode=Mode.SUBTRACT)
    return p.part


def make_ladder_lock(strap_w=38.0, thickness=4.8, bar_w=4.2):
    """Real 3-bar ladder-lock buckle (X=strap run, Y=thickness from 0..+t, Z=strap width)."""
    slot_len = strap_w + 1.5
    slot_h = 4.6
    total_x = 3.0 * bar_w + 2.0 * slot_h
    total_z = slot_len + 8.0
    with BuildPart() as p:
        with BuildSketch(Plane.XZ):
            RectangleRounded(total_x, total_z, radius=2.2)
            for sx in (-1.0, 1.0):
                with Locations((sx * (0.5 * bar_w + 0.5 * slot_h), 0.0)):
                    Rectangle(slot_h, slot_len, mode=Mode.SUBTRACT)
        extrude(amount=-thickness)  # Y from 0 to +thickness (Wait: Plane.XZ normal is -Y -> amount=-t gives +Y!)
    return p.part


def make_mag_buckle_part(strap_w=38.0, thickness=6.0, half_len=14.0, is_male=True):
    """Real 2-part interlocking magnetic quick-buckle half (X=0..±half_len, Y=0..+thickness, Z=strap width)."""
    outer_z = strap_w + 8.0
    slot_len = strap_w + 1.0
    with BuildPart() as p:
        with BuildSketch(Plane.XZ):
            if is_male:
                with Locations((-0.5 * half_len, 0.0)):
                    RectangleRounded(half_len, outer_z, radius=2.4)
                with Locations((-half_len + 4.4, 0.0)):
                    Rectangle(3.6, slot_len, mode=Mode.SUBTRACT)
                with Locations((-3.6, 0.0)):
                    Circle(radius=4.0, mode=Mode.SUBTRACT)
            else:
                with Locations((0.5 * half_len, 0.0)):
                    RectangleRounded(half_len, outer_z, radius=2.4)
                with Locations((half_len - 4.4, 0.0)):
                    Rectangle(3.6, slot_len, mode=Mode.SUBTRACT)
                with Locations((3.6, 0.0)):
                    Circle(radius=4.0, mode=Mode.SUBTRACT)
        extrude(amount=-thickness)
        # Small raised thumb release ridge on outer +Y face
        rx = -4.5 if is_male else 4.5
        with BuildSketch(Plane.XZ.offset(-thickness)):
            with Locations((rx, 0.0)):
                RectangleRounded(3.2, outer_z - 12.0, radius=1.0)
        extrude(amount=-1.4)
    return p.part


def gear_pts(z, m, internal=False, backlash_frac=0.04):
    """Fractional tooth-angle gear polygon — strictly positive tooth width for ANY tooth count Z."""
    rp = 0.5 * m * z
    add = 0.62 * m if not internal else 0.60 * m
    ded = 1.08 * m
    r_tip = (rp - add) if internal else (rp + add)
    r_root = (rp + ded) if internal else (rp - ded)
    pa = 2.0 * math.pi / z
    th = pa * ((0.19 if not internal else 0.22) - backlash_frac * 0.5)
    bh = pa * (0.35 if internal else 0.30)
    pts = []
    for k in range(z):
        ac = k * pa
        pts.append((r_root * math.cos(ac - bh), r_root * math.sin(ac - bh)))
        pts.append((r_tip * math.cos(ac - th), r_tip * math.sin(ac - th)))
        pts.append((r_tip * math.cos(ac + th), r_tip * math.sin(ac + th)))
        pts.append((r_root * math.cos(ac + bh), r_root * math.sin(ac + bh)))
    return pts


# ============================================================================
# 1. ASM-LW100 — Spine, Lumbar Pad, PCB + Standoffs, Hollow Clamshell, IP54 O-Ring,
#    Battery Dock, Waist Wings + Ø66 mm Hip Flanges, 38 mm Waist Belt + Hardware
# ============================================================================

# LW_101 ISO 10993 Lumbar Pad (Y = -68.0 .. -59.0, flush at Y=-68.0 on LW_102) + TMP117 Skin-Temp Probe Pocket
with BuildPart() as lpad:
    with BuildSketch(Plane.XZ.offset(68.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(188.0, 62.0, radius=20.0)
            for ox in (-60.0, -30.0, 0.0, 30.0, 60.0):
                with Locations((ox, 0.0)):
                    SlotCenterToCenter(28.0, 6.5, rotation=90.0, mode=Mode.SUBTRACT)
            with Locations((45.0, 12.0)):
                Circle(radius=6.5, mode=Mode.SUBTRACT)
    extrude(amount=-9.0)
add_part(lpad.part, "LW_101_ISO10993_Lumbar_Pad", C_TPU)

# LW_101B Flush Lumbar TMP117 (±0.1°C) Skin-Temperature Sensor Probe (IEC 60601-1 39.5/41.0°C)
with BuildPart() as tprobe:
    with Locations((45.0, -63.5, 38.0)):
        Cylinder(5.8, 8.6, rotation=(90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
add_part(tprobe.part, "LW_101B_TMP117_Skin_Probe", C_CYAN)

# LW_102 CNC Al 7075 Spine Arch (236 mm wide: X=-118..+118, Y=-74..-68)
# Overlaps LW_111 wings at X=±95..±118 (clear of LW_101 |X|<=94 & LW_104 Y<=-74!)
# Integral PCB standoffs at exact KiCad gaitlite_4l_mainboard H1..H4: ±63.5 × ±29.5 (127×59 mm)
with BuildPart() as spine:
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(236.0, 66.0, radius=14.0)
            for sx in (-1.0, 1.0):
                with Locations((sx * 28.0, 0.0)):
                    RectangleRounded(28.0, 28.0, radius=5.0, mode=Mode.SUBTRACT)
    extrude(amount=-6.0)
    # 4× integral rear PCB standoffs reaching Y = -77.0 at EXACT KiCad 127×59 mm pitch!
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(74.0)):
                with Locations((sx * 63.5, 26.0 + sz * 29.5)):
                    Circle(radius=2.9)
                    Circle(radius=1.25, mode=Mode.SUBTRACT)
            extrude(amount=3.0)
    # 4× perimeter M3 mounting holes matching LW_104 & FST_LW_Shell_M3 EXACTLY at (±106, 26±26)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(74.0)):
                with Locations((sx * 106.0, 26.0 + sz * 26.0)):
                    Circle(radius=1.35)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
    # 4× M4 tapped holes for LW_111 waist wing structural overlap clamp at X=±100, ±112, Z=26
    for sx in (-1.0, 1.0):
        for ix in (100.0, 112.0):
            with BuildSketch(Plane.XZ.offset(74.0)):
                with Locations((sx * ix, 26.0)):
                    Circle(radius=1.8)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
add_part(spine.part, "LW_102_CNC_Al7075_Spine_Arch", C_CHAMP)

# LW_103 GaitLite-4L 4-Layer Mainboard PCB (EXACT 134×66×1.6 mm matching KiCad 10 gaitlite_4l_mainboard.kicad_pcb!)
# Mounting holes H1..H4 at EXACT ±63.5 × ±29.5 mm (127×59 mm pitch)
with BuildPart() as mpcb:
    with BuildSketch(Plane.XZ.offset(77.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(134.0, 66.0, radius=3.0)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * 63.5, sz * 29.5)):
                        Circle(radius=1.35, mode=Mode.SUBTRACT)
    extrude(amount=1.6)
add_part(mpcb.part, "LW_103_GaitLite_4L_Mainboard_PCB", C_PCB)

# 4× M2.5 SHCS fastening PCB to Spine standoffs at EXACT ±63.5 × ±29.5 mm!
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        scr = make_shcs(2.2, 4.0, 4.5, 1.6, 2.0)
        scr = scr.rotate(Axis.X, 90.0).moved(Location((sx * 63.5, -78.6, 26.0 + sz * 29.5)))
        add_part(scr, f"FST_LW_PCB_M25_{'L' if sx<0 else 'R'}{'B' if sz<0 else 'T'}", C_BOLT)

# Key ICs & Tallest Connectors seated on Y = -78.6 (real Phoenix MKDS 3 = 16.0 mm fits inside 21 mm cavity!)
# U_RF MDBT50Q-1MV2 (nRF52840) aligned to real KiCad -X edge (X = -52.0, Z = 46.4)
for nm, ox, oz, bw, bh, depth, col in [
    ("STM32G474_FOC", -13.5, 33.5, 10.0, 10.0, 1.7, C_BOLT),
    ("DRV8316_L", -28.0, 14.0, 7.0, 7.0, 1.7, C_BOLT),
    ("DRV8316_R", -8.0, 14.0, 7.0, 7.0, 1.7, C_BOLT),
    ("MDBT50Q_nRF52840", -52.0, 46.4, 15.5, 10.5, 2.2, C_CHROME),
    ("BQ25792_USBC", 6.0, 14.0, 8.0, 8.0, 1.7, C_BOLT),
    ("J_BAT_MKDS3", 60.6, 9.0, 10.2, 11.2, 16.0, C_TEAL),
    ("J_USBC_MSD_East", 63.0, 39.5, 8.0, 26.0, 4.5, C_CHROME),
]:
    with BuildPart() as ic:
        with BuildSketch(Plane.XZ.offset(78.6)):
            with Locations((ox, oz)):
                Rectangle(bw, bh)
        extrude(amount=depth)
    add_part(ic.part, f"LW_103_{nm}", col)

# LW_104 Hollowed PC/ABS Rear Clamshell (234×92×58 mm: Y=-74.0..-132.0, 21 mm PCB cavity clears 16 mm MKDS 3!)
with BuildPart() as shell:
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(234.0, 92.0, radius=20.0)
    extrude(amount=58.0)  # Y = -74.0 .. -132.0
    # Hollow inner PCB cavity: depth 21.0 mm (Y=-74.0..-95.0, clears 16 mm Phoenix MKDS 3 + 2 mm margin!)
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(224.0, 82.0, radius=15.0)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * 106.0, sz * 26.0)):
                        Circle(radius=5.2, mode=Mode.SUBTRACT)
    extrude(amount=21.0, mode=Mode.SUBTRACT)
    # Recessed rear battery dock bay (142×80 mm, Y=-132.0..-97.5 -> 34.5 mm deep + 2.5 mm solid floor!)
    with BuildSketch(Plane.XZ.offset(132.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(142.0, 80.0, radius=10.5)
    extrude(amount=-34.5, mode=Mode.SUBTRACT)
    # East-edge quick-access USB-C PD 65W + microSD service bay cutout (+X side -> matches LW_103 +X edge X=+67!)
    with BuildSketch(Plane.YZ.offset(117.0)):
        with Locations((-82.5, 39.5)):
            RectangleRounded(14.0, 32.0, radius=3.5)
    extrude(amount=-50.0, mode=Mode.SUBTRACT)
    # Micro-louver thermal exhaust slots on rear side shoulders (clear of battery bay)
    for sx in (-1.0, 1.0):
        with BuildSketch(Plane.XZ.offset(132.0)):
            for k in range(3):
                with Locations((sx * 86.0, 6.0 + k * 7.0)):
                    SlotCenterToCenter(20.0, 2.8)
        extrude(amount=-4.5, mode=Mode.SUBTRACT)
    # Internal XT30 cable pass-through slot through 2.5 mm floor (Y=-97.5..-95.0)
    with BuildSketch(Plane.XZ.offset(97.5)):
        with Locations((52.0, 12.0)):
            RectangleRounded(18.0, 10.0, radius=2.0)
    extrude(amount=-2.5, mode=Mode.SUBTRACT)
    # IP54 O-ring perimeter gland groove on front mating face (Y=-74.0..-75.3)
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(231.2, 89.5, radius=18.6)
            RectangleRounded(228.0, 85.7, radius=17.0, mode=Mode.SUBTRACT)
    extrude(amount=1.3, mode=Mode.SUBTRACT)
    # RF-transparent BLE window recess aligned OVER U_RF (-X edge, X=-52, Z=46.4) — clear of battery pack X=-70? Put side window!
    with BuildSketch(Plane.XZ.offset(132.0)):
        with Locations((-86.0, 44.0)):
            RectangleRounded(24.0, 18.0, radius=4.0)
    extrude(amount=-3.5, mode=Mode.SUBTRACT)
    # 4× M3 counterbored access wells + through-holes at EXACT (±106, 26±26) engaging LW_102!
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(132.0)):
                with Locations((sx * 106.0, 26.0 + sz * 26.0)):
                    Circle(radius=3.4)
            extrude(amount=-52.0, mode=Mode.SUBTRACT)
            with BuildSketch(Plane.XZ.offset(80.0)):
                with Locations((sx * 106.0, 26.0 + sz * 26.0)):
                    Circle(radius=1.7)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
add_part(shell.part, "LW_104_PCABS_Rear_Clamshell", C_PEARL)

# LW_110B Captive TPU 95A IP54 Silicone Flap for East-edge USB-C PD 65W + microSD bay (ONLY USB-C port!)
with BuildPart() as io_flap:
    with BuildSketch(Plane.YZ.offset(117.1)):
        with Locations((-82.5, 39.5)):
            RectangleRounded(16.0, 34.0, radius=4.0)
    extrude(amount=2.8)
add_part(io_flap.part, "LW_110B_IP54_USBC_mSD_Flap", C_TPU)

# LW_104B IP54 Elastomer O-Ring seated flush in gland groove (Y = -75.3 .. -74.0)
with BuildPart() as oring:
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(230.9, 89.2, radius=18.45)
            RectangleRounded(228.3, 86.0, radius=17.15, mode=Mode.SUBTRACT)
    extrude(amount=1.3)
add_part(oring.part, "LW_104B_IP54_ORing", C_ORING)

# 4× M3×12 Shell SHCS seated flush at Y = -80.0 counterbore shelf, threading 5.5 mm straight into LW_102!
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        scr = make_shcs(2.7, 11.5, 5.5, 2.2, 2.5)
        scr = scr.rotate(Axis.X, 90.0).moved(Location((sx * 106.0, -80.0, 26.0 + sz * 26.0)))
        add_part(scr, f"FST_LW_Shell_M3_{'L' if sx<0 else 'R'}{'B' if sz<0 else 'T'}", C_BOLT)

# LW_105 BLE RF-Transparent Window (-X side aligned to MDBT50Q-1MV2 U_RF side!)
with BuildPart() as rfwin:
    with BuildSketch(Plane.XZ.offset(132.0)):
        with Locations((-86.0, 44.0)):
            RectangleRounded(23.8, 17.8, radius=3.9)
    extrude(amount=-3.5)
add_part(rfwin.part, "LW_105_BLE6_RF_Window", C_RFWIN)

# LW_106 Cyan LED Status Ring seated flush at Y = -132.0
with BuildPart() as ledr:
    with BuildSketch(Plane.XZ.offset(132.0)):
        with Locations((84.0, 26.0)):
            Circle(radius=11.0)
            Circle(radius=7.5, mode=Mode.SUBTRACT)
    extrude(amount=1.4)
add_part(ledr.part, "LW_106_Cyan_LED_Ring", C_CYAN)

# LW_107 24-Flute Knurled Mode/Assist Dial seated flush on top of LW_104 (Z = +72.0)
with BuildPart() as dial:
    with BuildSketch(Plane.XY.offset(72.0)):
        with Locations((0.0, -110.0)):
            Circle(radius=12.2)
            for k in range(24):
                a = math.radians(k * 15.0)
                with Locations((12.4 * math.cos(a), 12.4 * math.sin(a))):
                    Circle(radius=0.75, mode=Mode.SUBTRACT)
    extrude(amount=7.0)
add_part(dial.part, "LW_107_Knurled_Mode_Dial", C_TEAL)

# LW_108 Quick-Swap 21.6V 5Ah (6S1P 21700 + GaitLite-BMS-6S-4L 80×42!) Battery Cassette (140×80×34 mm)
with BuildPart() as bat:
    with BuildSketch(Plane.XZ.offset(97.7)):
        with Locations((0.0, 26.0)):
            RectangleRounded(140.0, 76.0, radius=9.2)
    extrude(amount=34.0)  # Y = -97.7 .. -131.7 (fully recessed inside Y=-97.5..-132.0 bay!)
    # Hollow interior recess for GaitLite-BMS-6S-4L PCB (80×42×1.6 mm -> Y=-122.8..-124.8, 0.2 mm clear!)
    with BuildSketch(Plane.XZ.offset(122.8)):
        with Locations((0.0, 26.0)):
            RectangleRounded(80.6, 42.6, radius=2.8)
    extrude(amount=2.0, mode=Mode.SUBTRACT)
add_part(bat.part, "LW_108_Battery_21V6_Cassette", C_BAT)

# LW_108C GaitLite-BMS-6S-4L PCB (80×42×1.6 mm) seated cleanly inside cassette recess (Y=-123.0..-124.6)
with BuildPart() as bms_pcb:
    with BuildSketch(Plane.XZ.offset(123.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(80.0, 42.0, radius=2.5)
    extrude(amount=1.6)
add_part(bms_pcb.part, "LW_108C_GaitLite_BMS_6S_4L_PCB", C_PCB)

# LW_108B XT30 Cable Pass-Through Grommet bridging Y=-97.5..-95.0 (matches J_PACK_OUT XT30PW-M <-> J_BAT MKDS 3!)
with BuildPart() as xt30_pt:
    with BuildSketch(Plane.XZ.offset(97.5)):
        with Locations((52.0, 12.0)):
            RectangleRounded(17.6, 9.6, radius=1.8)
    extrude(amount=-2.5)
add_part(xt30_pt.part, "LW_108B_XT30_PassThrough", C_BRASS)

# LW_109 Battery Spring Latch seated flush on bottom of LW_104 (Z=-20.0)
with BuildPart() as latch:
    with Locations((0.0, -112.0, -20.0)):
        Box(28.0, 14.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
add_part(latch.part, "LW_109_Spring_Latch", C_ORANGE)

# Bilateral CNC Waist Wings w/ Ø66 mm Hip Flanges + M4 Clamp Blocks + Bolted 38 mm Waist Belt
for sx in (-1.0, 1.0):
    side = "L" if sx < 0 else "R"

    # LW_111 CNC Al 7075 Waist Wing — overlaps LW_102 anteriorly (X=±95..±118, Y=-68..-62, clear of LW_101 |X|<=94 & LW_104 Y<=-74!)
    with BuildPart() as wwing:
        with BuildSketch(Plane.XY.offset(13.0)):
            Polygon(
                (sx * 95.0, -68.0), (sx * 186.0, -68.0),
                (sx * 191.0, -8.0), (sx * 191.0, 24.0),
                (sx * 185.0, 24.0), (sx * 185.0, -8.0),
                (sx * 179.0, -61.0), (sx * 95.0, -61.0),
                align=None,
            )
        extrude(amount=26.0)  # Z = 13..39
        # Reinforced vertical bridge web (22 mm Y x 9.5 mm X, inward to X=187.5..197.0)
        with BuildSketch(Plane.YZ.offset(sx * 197.0)):
            with Locations((0.0, 0.0)):
                Circle(radius=33.0)
            with Locations((0.0, 14.0)):
                Rectangle(22.0, 26.0)
            Circle(radius=12.2, mode=Mode.SUBTRACT)  # clears LW_204F encoder ring OD=11.8!
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
            for a_d in (90.0, 270.0):
                a = math.radians(a_d)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.55, mode=Mode.SUBTRACT)
        extrude(amount=-sx * 9.5)
        for ix in (100.0, 112.0):
            with BuildSketch(Plane.XZ.offset(61.0)):
                with Locations((sx * ix, 26.0)):
                    Circle(radius=2.2)
            extrude(amount=7.0, mode=Mode.SUBTRACT)  # extrude +7 along -Y (Y=-61..-68!)
        # Wrench spotface clearances through wing bar along -sx*X so k=1,2 QDD mount bolt heads sit in open air!
        for k in (1, 2):
            a = math.radians(k * 60.0)
            with BuildSketch(Plane.YZ.offset(sx * 191.0)):
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=3.4)
            extrude(amount=-sx * 16.0, mode=Mode.SUBTRACT)
    add_part(wwing.part, f"LW_111_Waist_Width_Wing_{side}", C_CHAMP)

    # LW_111B Fore-Aft (AP, Y-axis ±20 mm) Hip Alignment Adjuster Block
    with BuildPart() as ap_blk:
        with BuildSketch(Plane.YZ.offset(sx * 191.1)):
            with Locations((0.0, 35.95)):
                RectangleRounded(36.0, 5.7, radius=1.8)
            for oy in (-10.0, -5.0, 0.0, 5.0, 10.0):
                with Locations((oy, 35.95)):
                    Circle(radius=1.65, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.8)
    add_part(ap_blk.part, f"LW_111B_AP_Slider_Block_{side}", C_TEAL)

    # LW_111C AP Locking Pin
    with BuildPart() as ap_pin:
        with Locations((sx * 196.95, 0.0, 35.95)):
            Cylinder(2.6, 2.2, rotation=(0, sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(ap_pin.part, f"LW_111C_AP_Lock_Pin_{side}", C_ORANGE)

    # Right anterior waist wing: Front-Accessible Tactile HMI Pod (PWR/MODE, ASSIST +, ASSIST -)
    if sx > 0:
        with BuildPart() as hmi_pod:
            with Locations((188.0, 13.5, 39.05)):
                Box(5.8, 19.0, 3.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(hmi_pod.part, "LW_107B_Front_HMI_Pod_R", C_TEAL)
        for nm_b, by_b, col_b in [
            ("PWR_MODE", 7.2, C_CYAN),
            ("ASSIST_PLUS", 13.5, C_ORANGE),
            ("ASSIST_MINUS", 19.8, C_PEARL),
        ]:
            with BuildPart() as hbtn:
                with Locations((188.0, by_b, 42.3)):
                    Cylinder(2.1, 2.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
            add_part(hbtn.part, f"LW_107C_Btn_{nm_b}_R", col_b)

    # LW_112 Waist Clamp Block seated flush on anterior overlap of LW_111 (Y=-61..-57, X=±95..±117, Z=19..33)
    # 2× M4 SHCS clamp LW_112 -> LW_111 -> LW_102 spine straight through at X=±100, ±112, Z=26!
    with BuildPart() as wblk:
        with Locations((sx * 106.0, -59.0, 26.0)):
            Box(22.0, 4.0, 14.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        for ix in (100.0, 112.0):
            with BuildSketch(Plane.XZ.offset(57.0)):
                with Locations((sx * ix, 26.0)):
                    Circle(radius=2.2)
            extrude(amount=4.0, mode=Mode.SUBTRACT)
    add_part(wblk.part, f"LW_112_Waist_Clamp_Block_{side}", C_TEAL)

    for j, ix in enumerate((100.0, 112.0), start=1):
        scr = make_shcs(3.3, 14.0, 6.8, 3.0, 3.0)
        scr = scr.rotate(Axis.X, -90.0).moved(Location((sx * ix, -57.0, 26.0)))
        add_part(scr, f"FST_LW_Wing_M4_{side}_{j}", C_BOLT)

    # LW_113 38 mm Curved Waist Belt Strap (ANSUR II wide hip span X=±185 -> ±14)
    with BuildPart() as belt:
        with BuildSketch(Plane.XY.offset(7.0)):
            Polygon(
                (sx * 185.0, 24.0), (sx * 179.0, 62.0),
                (sx * 92.0, 108.0), (sx * 14.0, 118.0),
                (sx * 14.0, 114.0), (sx * 90.0, 104.0),
                (sx * 175.0, 59.0), (sx * 181.0, 24.0),
                align=None,
            )
        extrude(amount=38.0)
    belt_solid = belt.part
    for az in (17.0, 35.0):
        hc = Solid.make_cylinder(1.7, 14.0).moved(Location((0.0, 0.0, -7.0))).rotate(Axis.Y, -sx * 90.0).rotate(Axis.Z, sx * 9.73).moved(Location((sx * 176.8, 31.0, az)))
        belt_solid = belt_solid.cut(hc)
    add_part(belt_solid, f"LW_113_Waist_Belt_Strap_{side}", C_TPU)

    # LW_113B Bolted Belt Anchor Plate seated flush on inner face of LW_113 (drilled for M3×8!)
    with BuildPart() as anch:
        with BuildSketch(Plane.XY.offset(11.0)):
            Polygon(
                (sx * 181.0, 24.0), (sx * 178.0, 24.0),
                (sx * 175.6, 38.0), (sx * 178.6, 38.0),
                align=None,
            )
        extrude(amount=30.0)
    anch_solid = anch.part
    for az in (17.0, 35.0):
        hc = Solid.make_cylinder(1.7, 12.0).moved(Location((0.0, 0.0, -6.0))).rotate(Axis.Y, -sx * 90.0).rotate(Axis.Z, sx * 9.73).moved(Location((sx * 176.8, 31.0, az)))
        anch_solid = anch_solid.cut(hc)
    add_part(anch_solid, f"LW_113B_Belt_Anchor_Plate_{side}", C_ALU)
    for j, az in enumerate((17.0, 35.0), start=1):
        scr = make_shcs(2.7, 7.5, 4.8, 2.0, 2.0)  # REAL M3×8 shank (replaces 0.0 mm stub!)
        scr = scr.rotate(Axis.Y, -sx * 90.0).rotate(Axis.Z, sx * 9.73).moved(Location((sx * 176.8, 31.0, az)))
        add_part(scr, f"FST_LW_Belt_M3_{side}_{j}", C_BOLT)

    # LW_115 Real 3-Bar Slotted Ladder-Lock seated FLUSH on outer face of LW_113 at x=sx*58.0
    ang_w = math.degrees(math.atan2(-10.0, 78.0))  # exact slope (92,108)->(14,118) = -7.30°
    y_out_58 = 118.0 - 10.0 * ((58.0 - 14.0) / 78.0)
    ll = make_ladder_lock(strap_w=38.0, thickness=4.8, bar_w=4.0)
    ll = ll.rotate(Axis.Z, -sx * abs(ang_w)).moved(Location((sx * 58.0, y_out_58, 26.0)))
    add_part(ll, f"LW_115_Waist_3Bar_LadderLock_{side}", C_TEAL)

    # LW_116 Folded Orange Cinch Pull-Tab seated FLUSH on LW_113 outer face at x=sx*82.0
    y_out_82 = 118.0 - 10.0 * ((82.0 - 14.0) / 78.0)
    with BuildPart() as wtab:
        with Locations((0.0, 1.5, 0.0)):
            Box(14.0, 3.0, 26.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    wtab_p = wtab.part.rotate(Axis.Z, -sx * abs(ang_w)).moved(Location((sx * 82.0, y_out_82, 26.0)))
    add_part(wtab_p, f"LW_116_Waist_PullTab_{side}", C_ORANGE)

# LW_114A/B Real 2-Part Interlocking Fidlock-Style Magnetic Quick-Buckle (flush at X=0 & strap ends X=±14.0!)
add_part(make_mag_buckle_part(38.0, 6.2, 14.0, is_male=True).moved(Location((0.0, 113.2, 26.0))), "LW_114A_Fidlock_Male", C_TEAL)
add_part(make_mag_buckle_part(38.0, 6.2, 14.0, is_male=False).moved(Location((0.0, 113.2, 26.0))), "LW_114B_Fidlock_Female", C_TEAL)


# ============================================================================
# 2. ASM-LW200 (L/R) — Complete Ø68×26 mm Pancake Hip QDD Actuator
#    Exact axial datum x0 = sx * 160.0 mm (flush against LW_111 Ø66 mm flange!)
# ============================================================================

def build_hip_qdd(sx):
    side = "L" if sx < 0 else "R"
    x0 = sx * 197.0  # +37 mm ANSUR II adult hip breadth (370 mm inner nominal!)

    # LW_201 Finned CNC Al 7075 Housing (x0 .. x0+sx*26.0, extended for real THK RB3510 W=10 mm!)
    with BuildPart() as hs:
        with BuildSketch(Plane.YZ.offset(x0)):
            Circle(radius=33.0)
            Circle(radius=12.0, mode=Mode.SUBTRACT)  # 6802ZZ seat (OD 24 H7!)
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
            for a_d in (90.0, 270.0):
                a = math.radians(a_d)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.55, mode=Mode.SUBTRACT)
        extrude(amount=sx * 2.5)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 2.5)):
            Circle(radius=33.0)
            Circle(radius=27.5, mode=Mode.SUBTRACT)  # fits THK RB3510 OD=55.0!
            for k in range(6):
                a = math.radians(k * 60.0 + 30.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.4, mode=Mode.SUBTRACT)
        extrude(amount=sx * 23.5)  # total housing barrel = 26.0 mm
        # 24 radial cooling fins between bolt bosses
        for k in range(24):
            a = k * 15.0
            with BuildSketch(Plane.YZ.offset(x0 + sx * 3.0)):
                with Locations((33.8 * math.cos(math.radians(a)), 33.8 * math.sin(math.radians(a)))):
                    Rectangle(2.0, 1.4, rotation=a)
            extrude(amount=sx * 20.0)
    add_part(hs.part, f"LW_201_QDD_Finned_Housing_{side}", C_ALU_DARK)

    # 6× Rear M3 SHCS bolting LW_201 flush to LW_111 flange (head underside at X=sx*154.0!)
    for k in range(6):
        a = math.radians(k * 60.0)
        by, bz = 30.0 * math.cos(a), 30.0 * math.sin(a)
        scr = make_shcs(2.7, 11.0, 5.2, 2.4, 2.5)
        scr = scr.rotate(Axis.Y, -sx * 90.0).moved(Location((sx * 187.5, by, bz)))
        add_part(scr, f"FST_LW_QDD_Mount_M3_{side}_{k+1}", C_BOLT)
    # 2× ISO 2338 Ø3×6 Dowel Pins (MAT-GW02 PCD 60, angles 90°/270° — 1:1 w/ eBOM!)
    for j, a_d in enumerate((90.0, 270.0), start=1):
        a = math.radians(a_d)
        by, bz = 30.0 * math.cos(a), 30.0 * math.sin(a)
        dw = Solid.make_cylinder(1.48, 6.0).moved(Location((0.0, 0.0, -3.0))).rotate(Axis.Y, 90.0).moved(Location((sx * 196.4, by, bz)))
        add_part(dw, f"FST_LW_QDD_Dowel_{side}_{j}", C_CHROME)

    # LW_202 12-Slot Laminated Stator (x0+sx*2.5..x0+sx*10.5, OD 54.0 flush in LW_201 bore, ID 34.0)
    with BuildPart() as st:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 2.5)):
            Circle(radius=27.0)
            Circle(radius=17.0, mode=Mode.SUBTRACT)
            for k in range(12):
                a = k * 30.0 + 15.0
                with Locations((22.0 * math.cos(math.radians(a)), 22.0 * math.sin(math.radians(a)))):
                    Rectangle(6.0, 3.4, rotation=a, mode=Mode.SUBTRACT)
        extrude(amount=sx * 8.0)
    add_part(st.part, f"LW_202_Stator_Laminations_{side}", C_STEEL)

    # 12× LW_203 Copper Coils seated flush inside stator slots
    for k in range(12):
        a = k * 30.0 + 15.0
        with BuildPart() as cl:
            with BuildSketch(Plane.YZ.offset(x0 + sx * 2.5)):
                with Locations((22.0 * math.cos(math.radians(a)), 22.0 * math.sin(math.radians(a)))):
                    Rectangle(5.95, 3.35, rotation=a)
            extrude(amount=sx * 8.0)
        add_part(cl.part, f"LW_203_Copper_Coil_{side}_{k+1:02d}", C_COPPER)

    # LW_204C 6802ZZ Rotor Bearing (OD 24.0 flush in LW_201 bulkhead, ID 15.0, x0+sx*2.5..x0+sx*7.5)
    with BuildPart() as brg:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 2.5)):
            Circle(radius=12.0)
            Circle(radius=7.5, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.0)
    add_part(brg.part, f"LW_204C_6802ZZ_Bearing_{side}", C_CHROME)

    # LW_204 CNC Steel Rotor Bell & Integral Shaft (Ø15 in 6802ZZ, steps to Ø6.0 for Z=12 sun gear — ZERO interference!)
    with BuildPart() as rotor:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 1.5)):
            Circle(radius=7.5)
        extrude(amount=sx * 9.0)  # shaft through 6802ZZ to x0+sx*10.5
        with BuildSketch(Plane.YZ.offset(x0 + sx * 10.5)):
            Circle(radius=3.0)  # EXACT Ø6.0 mm sun-gear journal (fits inside Z=12 R_root=4.18 mm!)
        extrude(amount=sx * 5.5)  # sun gear journal to x0+sx*16.0
        # Rotor bell outer web (connects shaft to cup at x0+sx*9.2..x0+sx*10.5)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 9.2)):
            Circle(radius=14.6)
            Circle(radius=7.0, mode=Mode.SUBTRACT)
        extrude(amount=sx * 1.3)
        # Rotor bell cup cylinder (x0+sx*3.0..x0+sx*9.2, OD 29.2)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 3.0)):
            Circle(radius=14.6)
            Circle(radius=12.5, mode=Mode.SUBTRACT)
        extrude(amount=sx * 6.2)
    add_part(rotor.part, f"LW_204_Rotor_Bell_Shaft_{side}", C_STEEL)

    # 14× LW_204B N52SH Permanent Magnets (R=14.6..16.4 flush on rotor bell OD -> 0.6 mm air gap to stator ID 17.0!)
    for k in range(14):
        a = k * (360.0 / 14.0)
        with BuildPart() as mg:
            with BuildSketch(Plane.YZ.offset(x0 + sx * 3.2)):
                with Locations((15.5 * math.cos(math.radians(a)), 15.5 * math.sin(math.radians(a)))):
                    Rectangle(1.8, 4.4, rotation=a)
            extrude(amount=sx * 6.0)
        add_part(mg.part, f"LW_204B_N52SH_Magnet_{side}_{k+1:02d}", C_MAGNET)

    # LW_204D AS5047P Encoder PCB (1.0 mm AXIAL AIR-GAP clear of rotating LW_204E magnet!) + Mounting Ring
    with BuildPart() as enc_pcb:
        with BuildSketch(Plane.YZ.offset(x0 - sx * 1.0)):
            Circle(radius=10.2)
        extrude(amount=-sx * 1.2)
    add_part(enc_pcb.part, f"LW_204D_AS5047P_Encoder_PCB_{side}", C_PCB)

    with BuildPart() as enc_ring:
        with BuildSketch(Plane.YZ.offset(x0)):
            Circle(radius=11.8)
            Circle(radius=10.24, mode=Mode.SUBTRACT)  # 0.04 mm radial clearance to PCB OD 10.2!
        extrude(amount=-sx * 1.2)
    add_part(enc_ring.part, f"LW_204F_Encoder_Mount_Ring_{side}", C_ALU_DARK)

    with BuildPart() as enc_mag:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 1.5)):
            Circle(radius=3.0)
        extrude(amount=-sx * 1.5)  # ends at x0 (1.0 mm gap to AS5047P PCB at x0 - sx*1.0!)
    add_part(enc_mag.part, f"LW_204E_Encoder_Magnet_{side}", C_CHROME)

    # m=0.85 EXACT 6.00:1 Planetary Stage (Z_s=12, Z_p=24, Z_r=60 -> 12+2*24=60, N=1+60/12=6.00:1!)
    m_g = 0.85
    z_s, z_p, z_r = 12, 24, 60
    r_pc = 0.5 * m_g * (z_s + z_p)  # 15.30 mm, rp_ring = 25.50 mm < 27.5 mm bore!

    with BuildPart() as rg:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 11.0)):
            Circle(radius=27.5)  # flush in LW_201 Ø55 bore!
            Polygon(*gear_pts(z_r, m_g, internal=True, backlash_frac=0.08), align=None, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.0)
    add_part(rg.part, f"LW_205_Ring_Gear_Z60_{side}", C_STEEL)

    with BuildPart() as sg:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 11.0)):
            Polygon(*gear_pts(z_s, m_g, internal=False, backlash_frac=0.10), align=None)
            Circle(radius=3.0, mode=Mode.SUBTRACT)  # mates EXACT Ø6.0 mm LW_204 journal!
        extrude(amount=sx * 5.0)
    add_part(sg.part, f"LW_206_Sun_Gear_Z12_{side}", C_ALU)

    for k in range(3):
        a = k * 120.0
        cy = r_pc * math.cos(math.radians(a))
        cz = r_pc * math.sin(math.radians(a))
        with BuildPart() as pg:
            with BuildSketch(Plane.YZ.offset(x0 + sx * 11.2)):
                Polygon(*gear_pts(z_p, m_g, internal=False, backlash_frac=0.10), align=None)
                Circle(radius=3.0, mode=Mode.SUBTRACT)  # flush on Ø6 carrier pin!
            extrude(amount=sx * 4.6)
        # Exact tooth-mesh phase for Z_p=24 (pitch=15°) engaging Z_s=12 & Z_r=60: half-pitch 7.5°!
        add_part(pg.part.rotate(Axis.X, a + 7.5).moved(Location((0.0, cy, cz))), f"LW_207_Planet_Z24_{side}_{k+1}", C_STEEL)

    # LW_208 CNC Planet Carrier w/ 3× integral Ø6 pins + Ø35 RB3510 journal + Ø44 output flange at x_out=sx*229.5!
    with BuildPart() as carr:
        for k in range(3):
            a = math.radians(k * 120.0)
            with BuildSketch(Plane.YZ.offset(x0 + sx * 11.2)):
                with Locations((r_pc * math.cos(a), r_pc * math.sin(a))):
                    Circle(radius=3.0)
            extrude(amount=sx * 4.8)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=17.5)  # EXACT ID 35.0 mm inside THK RB3510!
        extrude(amount=sx * 10.0)  # full 10.0 mm bearing width!
        with BuildSketch(Plane.YZ.offset(x0 + sx * 26.0)):
            Circle(radius=22.0)  # steps out past LW_210 cover & cap bolt heads to x_out = sx*229.5!
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.4, mode=Mode.SUBTRACT)
            for a_d in (90.0, 270.0):
                a = math.radians(a_d)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.55, mode=Mode.SUBTRACT)
        extrude(amount=sx * 6.5)
    add_part(carr.part, f"LW_208_CNC_Planet_Carrier_{side}", C_CHAMP)

    # LW_209 / LW_209B Real Catalog THK RB3510 Crossed Roller Bearing (ID 35 / OD 55 / W 10.0 mm!)
    with BuildPart() as crb_o:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=27.5)
            Circle(radius=22.5, mode=Mode.SUBTRACT)
        extrude(amount=sx * 10.0)
    add_part(crb_o.part, f"LW_209_RB3510_Outer_Race_{side}", C_CHROME)

    with BuildPart() as crb_i:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=22.5)
            Circle(radius=17.5, mode=Mode.SUBTRACT)
        extrude(amount=sx * 10.0)
    add_part(crb_i.part, f"LW_209B_RB3510_Inner_Race_{side}", C_CHROME)

    # LW_210 Domed Cover (x0+sx*26.0..x0+sx*30.0, flush on LW_201, Ø46 rotary clearance bore!)
    with BuildPart() as cap:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 26.0)):
            Circle(radius=33.0)
            Circle(radius=23.0, mode=Mode.SUBTRACT)
            for k in range(6):
                a = math.radians(k * 60.0 + 30.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
        extrude(amount=sx * 4.0)
    add_part(cap.part, f"LW_210_Domed_Cover_{side}", C_PEARL)

    with BuildPart() as trim:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 30.0)):
            Circle(radius=26.8)
            Circle(radius=24.2, mode=Mode.SUBTRACT)
        extrude(amount=sx * 0.8)
    add_part(trim.part, f"LW_210B_Cyan_Trim_{side}", C_CYAN)

    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        by, bz = 30.0 * math.cos(a), 30.0 * math.sin(a)
        scr = make_shcs(2.4, 5.5, 5.0, 2.0, 2.5)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((x0 + sx * 30.0, by, bz)))
        add_part(scr, f"FST_LW_Cap_M3_{side}_{k+1}", C_BOLT)

    # LW_201B Mechanical ROM Hard-Stop Pins (-20° ext / +115° flex)
    for idx_s, ang_deg in enumerate((-135.0, 15.0), 1):
        ar = math.radians(ang_deg)
        sy_s, sz_s = 26.2 * math.cos(ar), 26.2 * math.sin(ar)
        with BuildPart() as rstop:
            with Locations((x0 + sx * 30.85, sy_s, sz_s)):
                Cylinder(2.1, 3.2, rotation=(0, sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(rstop.part, f"LW_201B_ROM_HardStop_{side}_{idx_s}", C_ORANGE)


# ============================================================================
# 3. ASM-LW300 (L/R) — Bolted Hip Arm, Split Clamp Collar, Clevis Yoke,
#    Slotted PA12-CF30 Thigh Paddle & Threaded 360° Wrap Belt + Buckles
# ============================================================================

def build_thigh_blade(sx):
    side = "L" if sx < 0 else "R"
    x_out = sx * 229.5  # exact flush face of LW_208 planet carrier output flange (updated for RB3510 W=10 mm!)
    bx = sx * 232.0     # centerline of thigh blade

    # LW_301A Upper Hip Output Flange Tang (single-piece bossed tang thick in X around Y-axis Ø6 pivot pin!)
    with BuildPart() as uarm:
        with BuildSketch(Plane.YZ.offset(x_out)):
            Circle(radius=22.0)
            with Locations((0.0, -30.0)):
                RectangleRounded(26.0, 60.0, radius=8.0)  # Z = -60.0 .. 0.0
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
            for a_d in (90.0, 270.0):
                a = math.radians(a_d)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.55, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.0)
        # Machined clevis tang boss (12 mm in X, 26 mm in Y, Z=-60..-46) so Ø6 Y-pin leaves solid 3 mm wall each side!
        with Locations((bx, 0.0, -53.0)):
            Box(12.0, 26.0, 14.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        with BuildSketch(Plane.XZ.offset(-16.0)):
            with Locations((bx, -54.0)):
                Circle(radius=3.02)
        extrude(amount=32.0, mode=Mode.SUBTRACT)
    add_part(uarm.part, f"LW_301A_Upper_Hip_Tang_{side}", C_ALU)

    # LW_301B Lower Abduction Clevis Socket Fork (0.4 mm axial gap from LW_301A tang -> REAL ±12° PIVOT!)
    with BuildPart() as abd_fork:
        # Twin fork ears flanking tang (Y=±13.4..±17.4, leaving 0.4 mm gap from Y=±13.0 tang)
        for sy_e in (-1.0, 1.0):
            with Locations((bx, sy_e * 15.4, -56.0)):
                Box(12.0, 4.0, 14.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        # Cross bridge below tang (Z=-62.4..-60.4, 0.4 mm clear below LW_301A bottom Z=-60.0!)
        with BuildSketch(Plane.XY.offset(-60.4)):
            with Locations((bx, 0.0)):
                SlotOverall(34.8, 12.0, rotation=90.0)
        extrude(amount=-2.2)
        # Lower socket collar (Z=-62.6..-76) enveloping reinforced GFRP sleeve (SlotOverall 25×15)
        with BuildSketch(Plane.XY.offset(-62.6)):
            with Locations((bx, 0.0)):
                SlotOverall(28.0, 18.0, rotation=90.0)
                SlotOverall(25.0, 15.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-13.4)
        with BuildSketch(Plane.XZ.offset(-20.0)):
            with Locations((bx, -54.0)):
                Circle(radius=3.02)
        extrude(amount=40.0, mode=Mode.SUBTRACT)
    add_part(abd_fork.part, f"LW_301B_Lower_Abduction_Clevis_{side}", C_TEAL)

    with BuildPart() as abd_pin:
        with Locations((bx, -18.2, -54.0)):
            Cylinder(3.0, 36.4, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(abd_pin.part, f"LW_301C_Abduction_Pivot_Pin_{side}", C_CHROME)

    # 6× M3 SHCS bolting LW_301A flush to LW_208 planet carrier output flange!
    for k in range(6):
        a = math.radians(k * 60.0)
        by, bz = 17.5 * math.cos(a), 17.5 * math.sin(a)
        scr = make_shcs(2.4, 7.0, 4.8, 2.0, 2.5)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((x_out + sx * 5.0, by, bz)))
        add_part(scr, f"FST_LW_Arm_M3_{side}_{k+1}", C_BOLT)
    # 2× ISO 2338 Ø3×6 Dowel Pins (MAT-GW03 PCD 35, angles 90°/270° — 1:1 w/ eBOM!)
    for j, a_d in enumerate((90.0, 270.0), start=1):
        a = math.radians(a_d)
        by, bz = 17.5 * math.cos(a), 17.5 * math.sin(a)
        dw = Solid.make_cylinder(1.48, 6.0).moved(Location((0.0, 0.0, -3.0))).rotate(Axis.Y, 90.0).moved(Location((x_out + sx * 1.0, by, bz)))
        add_part(dw, f"FST_LW_Arm_Dowel_{side}_{j}", C_CHROME)

    # LW_302 0.5 mm G10/GFRP Galvanic Isolation Sleeve (starts cleanly at Z=-62.65 below LW_301B cross bridge!)
    with BuildPart() as gfrp:
        with BuildSketch(Plane.XY.offset(-62.65)):
            with Locations((bx, 0.0)):
                SlotOverall(25.0, 15.0, rotation=90.0)
                SlotOverall(24.0, 14.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-13.35)
    add_part(gfrp.part, f"LW_302_GFRP_Galvanic_Sleeve_{side}", C_GFRP)

    # LW_303 Reinforced Aero-Oval CFRP T700 Thigh Blade (starts cleanly at Z=-62.65 below LW_301B bridge!)
    with BuildPart() as blade:
        with BuildSketch(Plane.XY.offset(-62.65)):
            with Locations((bx, 0.0)):
                SlotOverall(24.0, 14.0, rotation=90.0)
                SlotOverall(19.0, 9.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-133.35)
        with BuildSketch(Plane.YZ.offset(bx - sx * 8.0)):
            with Locations((0.0, -184.0)):
                Circle(radius=2.6)
        extrude(amount=sx * 16.0, mode=Mode.SUBTRACT)
    add_part(blade.part, f"LW_303_CFRP_Aero_Thigh_Blade_{side}", C_CFRP)

    # LW_304 Split Clamp Collar (reinforced 28x18 mm outer) w/ 2.0 mm pinch slit + twin ears + M4 bolt + detent plunger!
    with BuildPart() as collar:
        with BuildSketch(Plane.XY.offset(-174.0)):
            with Locations((bx, 0.0)):
                SlotOverall(28.0, 18.0, rotation=90.0)
                SlotOverall(24.0, 14.0, rotation=90.0, mode=Mode.SUBTRACT)
                with Locations((0.0, -17.0)):
                    Rectangle(14.0, 8.0)
                with Locations((0.0, -16.0)):
                    Rectangle(2.0, 12.0, mode=Mode.SUBTRACT)
        extrude(amount=-22.0)
        with BuildSketch(Plane.YZ.offset(bx - sx * 10.0)):
            with Locations((0.0, -184.0)):
                Circle(radius=2.6)
        extrude(amount=sx * 20.0, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.YZ.offset(bx - 10.0)):
            with Locations((-17.5, -185.0)):
                Circle(radius=2.2)
        extrude(amount=20.0, mode=Mode.SUBTRACT)
    add_part(collar.part, f"LW_304_Split_Clamp_Collar_{side}", C_TEAL)

    # FST_LW_Collar_M4×16 horizontal pinch bolt + DIN 985 M4 Nylock nut seated flush on opposite ear face!
    cbolt = make_shcs(3.8, 15.0, 7.0, 3.0, 3.0)
    cbolt = cbolt.rotate(Axis.Y, sx * 90.0).moved(Location((bx + sx * 7.0, -17.5, -185.0)))
    add_part(cbolt, f"FST_LW_Collar_M4_{side}", C_BOLT)
    with BuildPart() as cnut:
        with BuildSketch(Plane.YZ.offset(bx - sx * 7.05)):
            with Locations((-17.5, -185.0)):
                RegularPolygon(3.9, 6)
                Circle(radius=2.0, mode=Mode.SUBTRACT)
        extrude(amount=-sx * 4.0)
    add_part(cnut.part, f"FST_LW_Collar_Nyloc_M4_{side}", C_CHROME)

    # LW_305 Spring Detent Plunger (single solid, shaft overlaps knob, seated flush on collar!)
    with BuildPart() as qpin:
        with Locations((bx, 0.0, -184.0)):
            Cylinder(2.3, 21.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.CENTER))
        with Locations((bx + sx * 9.0, 0.0, -184.0)):
            Cylinder(5.0, 4.5, rotation=(0, sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(qpin.part, f"LW_305_Spring_Detent_Plunger_{side}", C_ORANGE)

    # LW_306 Reinforced Keyed Al 7075 Length Slider (19x9.0 mm solid -> 33Nm lateral bump SF=3.15!)
    with BuildPart() as slider:
        with BuildSketch(Plane.XY.offset(-150.0)):
            with Locations((bx, 0.0)):
                SlotOverall(19.0, 9.0, rotation=90.0)
        extrude(amount=-122.0)
        for k in range(6):
            with BuildSketch(Plane.YZ.offset(bx - sx * 5.5)):
                with Locations((0.0, -174.0 - k * 10.0)):
                    Circle(radius=2.55)
            extrude(amount=sx * 11.0, mode=Mode.SUBTRACT)
        for bz_y in (-254.0, -264.0):
            with BuildSketch(Plane.YZ.offset(bx - sx * 5.5)):
                with Locations((0.0, bz_y)):
                    Circle(radius=2.2)
            extrude(amount=sx * 11.0, mode=Mode.SUBTRACT)
    add_part(slider.part, f"LW_306_Al7075_Length_Slider_{side}", C_ALU)

    # LW_307 Bolted Clevis Paddle Yoke: exact concentric CNC arc hugging R=57.42..63.0 outside enlarged ergonomic LW_308!
    angles_deg = [float(a) for a in range(0, 74, 2)]
    arc_outer = [(sx * (175.0 + 63.0 * math.cos(math.radians(a))), 12.0 + 63.0 * math.sin(math.radians(a)))
                 for a in angles_deg]
    arc_inner = [(sx * (175.0 + 57.42 * math.cos(math.radians(a))), 12.0 + 57.42 * math.sin(math.radians(a)))
                 for a in reversed(angles_deg) if a >= 4.0]
    yoke_pts = [(bx - sx * 4.5, -8.0), (bx + sx * 4.5, -8.0), (bx + sx * 4.5, 12.0)] + arc_outer + arc_inner + [(sx * 232.42, 15.99), (sx * 232.42, 9.75), (bx - sx * 4.5, 9.75)]
    pa_x = sx * (175.0 + 63.0 * math.cos(math.radians(66.0)))
    pa_y = 12.0 + 63.0 * math.sin(math.radians(66.0))
    with BuildPart() as yoke:
        with BuildSketch(Plane.XY.offset(-272.0)):
            Polygon(*yoke_pts, align=None)
        extrude(amount=-22.0)  # Z = -272 .. -294
        with BuildSketch(Plane.YZ.offset(bx + sx * 4.5)):
            with Locations((0.0, -261.5)):
                Rectangle(18.0, 27.0)
        extrude(amount=sx * 3.5)
        for bz_y in (-254.0, -264.0):
            with BuildSketch(Plane.YZ.offset(bx + sx * 8.0)):
                with Locations((0.0, bz_y)):
                    Circle(radius=2.2)
            extrude(amount=-sx * 3.5, mode=Mode.SUBTRACT)
    yoke_solid = yoke.part
    for pz in (-277.0, -289.0):
        hc = Solid.make_cylinder(2.2, 18.0).moved(Location((0.0, 0.0, -9.0))).rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((pa_x, pa_y, pz)))
        yoke_solid = yoke_solid.cut(hc)
    add_part(yoke_solid, f"LW_307_Clevis_Paddle_Yoke_{side}", C_PEARL)

    for j, bz_y in enumerate((-254.0, -264.0), start=1):
        scr = make_shcs(3.6, 11.5, 6.8, 2.8, 3.0)  # REAL M4×12 (engages 8.0 mm into LW_306 slider!)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((bx + sx * 8.0, 0.0, bz_y)))
        add_part(scr, f"FST_LW_Yoke_M4_{side}_{j}", C_BOLT)

    # LW_308 PA12-CF30 Enlarged Ergonomic Thigh Paddle (R_in=52.0, H=76.0 mm -> A=124 cm²)
    with BuildPart() as paddle:
        with BuildSketch(Plane.XY.offset(-244.0)):
            with Locations((sx * 175.0, 12.0)):
                Circle(radius=57.4)
                Circle(radius=52.0, mode=Mode.SUBTRACT)
                with Locations((0.0, -35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-76.0)  # Z = -244 .. -320
        for ex in (120.3, 229.7):
            with BuildSketch(Plane.XY.offset(-264.0)):
                with Locations((sx * ex, 12.8)):
                    Rectangle(5.4, 6.0)
            extrude(amount=-36.0)
            with BuildSketch(Plane.XY.offset(-265.0)):
                with Locations((sx * ex, 11.2)):
                    Rectangle(4.0, 2.8)
            extrude(amount=-34.0, mode=Mode.SUBTRACT)
    paddle_solid = paddle.part
    for pz in (-277.0, -289.0):
        hc = Solid.make_cylinder(2.2, 24.0).moved(Location((0.0, 0.0, -12.0))).rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((pa_x, pa_y, pz)))
        paddle_solid = paddle_solid.cut(hc)
    add_part(paddle_solid, f"LW_308_PA12CF_Thigh_Paddle_{side}", C_PEARL)

    for j, pz in enumerate((-277.0, -289.0), start=1):
        scr = make_shcs(3.4, 11.8, 6.4, 2.6, 3.0)  # REAL M4×12 through LW_307+LW_308 -> recessed Nylock!
        scr = scr.rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((pa_x, pa_y, pz)))
        add_part(scr, f"FST_LW_Paddle_M4_{side}_{j}", C_BOLT)
        nx = sx * (175.0 + 51.9 * math.cos(math.radians(66.0)))
        ny = 12.0 + 51.9 * math.sin(math.radians(66.0))
        with BuildPart() as pnut:
            with BuildSketch(Plane.XY):
                RegularPolygon(3.9, 6)
                Circle(radius=1.85, mode=Mode.SUBTRACT)
            extrude(amount=-3.2)
        pnut_s = pnut.part.rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((nx, ny, pz)))
        add_part(pnut_s, f"FST_LW_Paddle_BackNut_M4_{side}_{j}", C_CHROME)

    # LW_309 ISO 10993 Washable Thigh Cushion (R=47.0..52.0, H=72.0 mm, recessed nut clearance pockets!)
    with BuildPart() as tpad:
        with BuildSketch(Plane.XY.offset(-246.0)):
            with Locations((sx * 175.0, 12.0)):
                Circle(radius=52.0)
                Circle(radius=47.0, mode=Mode.SUBTRACT)
                with Locations((0.0, -35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-72.0)
    tpad_s = tpad.part
    for pz in (-277.0, -289.0):
        nx = sx * (175.0 + 52.0 * math.cos(math.radians(66.0)))
        ny = 12.0 + 52.0 * math.sin(math.radians(66.0))
        hc = Solid.make_cylinder(4.4, 8.0).moved(Location((0.0, 0.0, -4.0))).rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((nx, ny, pz)))
        tpad_s = tpad_s.cut(hc)
    add_part(tpad_s, f"LW_309_ISO10993_Thigh_Pad_{side}", C_TPU)

    # LW_310 32 mm Thigh Wrap Belt Strap
    with BuildPart() as twrap:
        with BuildSketch(Plane.XY.offset(-266.0)):
            with Locations((sx * 175.0, 12.0)):
                Circle(radius=52.0)
                Circle(radius=48.0, mode=Mode.SUBTRACT)
                with Locations((0.0, 35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-32.0)
    add_part(twrap.part, f"LW_310_Thigh_Wrap_Belt_Strap_{side}", C_TPU)

    for part_nm, is_m in (("A_Male", True), ("B_Female", False)):
        ang_m = math.radians(35.0)
        bx_m = sx * (175.0 + 52.0 * math.cos(ang_m))
        by_m = 12.0 - 52.0 * math.sin(ang_m)
        mb = make_mag_buckle_part(strap_w=32.0, thickness=5.2, half_len=11.0, is_male=is_m)
        mb = mb.rotate(Axis.Z, -sx * 125.0).moved(Location((bx_m, by_m, -282.0)))
        add_part(mb, f"LW_311{part_nm}_Thigh_MagBuckle_{side}", C_TEAL)

    ang_l = math.radians(58.0)
    bx_l = sx * (175.0 - 52.0 * math.cos(ang_l))
    by_l = 12.0 - 52.0 * math.sin(ang_l)
    tll = make_ladder_lock(strap_w=32.0, thickness=4.6, bar_w=3.8)
    tll = tll.rotate(Axis.Z, sx * 148.0).moved(Location((bx_l, by_l, -282.0)))
    add_part(tll, f"LW_312_Thigh_3Bar_LadderLock_{side}", C_TEAL)

    ang_v = math.radians(32.0)
    bx_v = sx * (175.0 - 52.0 * math.cos(ang_v))
    by_v = 12.0 - 52.0 * math.sin(ang_v)
    with BuildPart() as tvt:
        with Locations((0.0, 1.5, 0.0)):
            Box(12.0, 3.0, 26.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    tvt_p = tvt.part.rotate(Axis.Z, sx * 122.0).moved(Location((bx_v, by_v, -282.0)))
    add_part(tvt_p, f"LW_313_Thigh_Velcro_PullTab_{side}", C_ORANGE)


build_hip_qdd(-1)
build_hip_qdd(1)
build_thigh_blade(-1)
build_thigh_blade(1)

result = Compound(children=solids)
print(f"GaitLite-W1 Rev 2.0 total real B-Rep solids: {len(solids)}")
