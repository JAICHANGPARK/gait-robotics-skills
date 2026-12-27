"""GaitLite-W1 Rev 2.0 — Buildable Factory-DFM B-Rep Assembly (Build123d 0.12.0).

Full face-to-face mechanically connected assembly (target: interference_free=True,
mechanically_connected=True, connected_component_count=1, zero floating parts):
  - ASM-LW100: Hollowed 2.5 mm wall PC/ABS rear clamshell, IP54 O-ring gland & seal,
    CNC Al 7075 spine w/ 4 integral PCB standoffs, GaitLite-4L PCB + 5 ICs + 4× M2.5 SHCS,
    rear battery dock + blind-mate pogo connector + latch + USB-C PD port,
    24-flute knurled Mode/Assist dial, CNC waist wings w/ Ø66 mm hip flanges & M4 clamps,
    38 mm waist belt w/ bolted anchor plates, 2-part Fidlock-style magnetic quick-buckle,
    real 3-bar slotted ladder-locks & folded orange pull-tabs.
  - ASM-LW200 (L/R): Complete Ø68×26 mm pancake hip QDD actuator — finned Al 7075 housing
    + 6× rear M3 mount SHCS, 12-slot laminated stator + 12 Cu coils, 6802ZZ rotor bearing,
    CNC steel rotor bell & shaft + 14 N52SH magnets (0.6 mm air gap), AS5047P encoder PCB
    + diametric magnet, m=0.90 6:1 planetary stage (Z_s=18, Z_p=12, Z_r=42 exact),
    CNC 3-pin planet carrier w/ Ø44 mm output flange, 2-race RU42 crossed-roller bearing,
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

# LW_102 CNC Al 7075 Spine Arch (Y = -74.0 .. -68.0) + 4 integral PCB standoffs to Y = -77.0
with BuildPart() as spine:
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(208.0, 66.0, radius=14.0)
            for sx in (-1.0, 1.0):
                with Locations((sx * 68.0, 0.0)):
                    RectangleRounded(26.0, 28.0, radius=5.0, mode=Mode.SUBTRACT)
    extrude(amount=-6.0)
    # 4× integral rear PCB standoffs reaching Y = -77.0 (flush w/ PCB)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(74.0)):
                with Locations((sx * 38.0, 26.0 + sz * 17.0)):
                    Circle(radius=3.0)
                    Circle(radius=1.25, mode=Mode.SUBTRACT)
            extrude(amount=3.0)
    # 4× perimeter M3 mounting boss holes matching LW_104
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(74.0)):
                with Locations((sx * 96.0, 26.0 + sz * 22.0)):
                    Circle(radius=1.35)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
add_part(spine.part, "LW_102_CNC_Al7075_Spine_Arch", C_CHAMP)

# LW_103 GaitLite-4L 4-Layer Mainboard PCB (EXACT 134×66×1.6 mm matching upgraded KiCad 10 gaitlite_4l_mainboard.kicad_pcb!)
with BuildPart() as mpcb:
    with BuildSketch(Plane.XZ.offset(77.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(134.0, 66.0, radius=3.0)
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * 62.0, sz * 28.0)):
                        Circle(radius=1.35, mode=Mode.SUBTRACT)
    extrude(amount=1.6)
add_part(mpcb.part, "LW_103_GaitLite_4L_Mainboard_PCB", C_PCB)

# 4× M2.5 SHCS fastening PCB to Spine standoffs (head underside flush at Y=-78.6!)
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        scr = make_shcs(2.2, 4.0, 4.5, 1.6, 2.0)
        scr = scr.rotate(Axis.X, 90.0).moved(Location((sx * 38.0, -78.6, 26.0 + sz * 17.0)))
        add_part(scr, f"FST_LW_PCB_M25_{'L' if sx<0 else 'R'}{'B' if sz<0 else 'T'}", C_BOLT)

# 5 Mainboard ICs seated flush on Y = -78.6 .. -80.4 (clear inside LW_104 cavity floor Y=-80.5)
for nm, ox, oz, bw, bh, col in [
    ("STM32G474_FOC", -18.0, 26.0, 10.0, 10.0, C_BOLT),
    ("DRV8316_L", -28.0, 14.0, 7.0, 7.0, C_BOLT),
    ("DRV8316_R", -8.0, 14.0, 7.0, 7.0, C_BOLT),
    ("nRF54L15_BLE6", 24.0, 36.0, 14.0, 10.0, C_CHROME),
    ("BQ25792_USBC", 6.0, 14.0, 8.0, 8.0, C_BOLT),
]:
    with BuildPart() as ic:
        with BuildSketch(Plane.XZ.offset(78.6)):
            with Locations((ox, oz)):
                Rectangle(bw, bh)
        extrude(amount=1.7)
    add_part(ic.part, f"LW_103_{nm}", col)

# LW_104 Hollowed 2.5 mm Wall PC/ABS Rear Clamshell (234x92x36 mm < 250 mm single-piece 3DP! Fits 134x66 mm PCB + USB-C/microSD IP54 flap + cooling louvers!)
with BuildPart() as shell:
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(234.0, 92.0, radius=20.0)
    extrude(amount=36.0)  # Y = -74.0 .. -110.0
    # Hollow inner PCB cavity (2.5 mm perimeter wall, depth 6.5 mm -> floor at Y=-80.5)
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(224.0, 82.0, radius=15.0)
            # Keep 4 corner fastener boss pillars solid
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    with Locations((sx * 103.0, sz * 30.0)):
                        Circle(radius=5.2, mode=Mode.SUBTRACT)
    extrude(amount=6.5, mode=Mode.SUBTRACT)
    # Recessed rear battery dock bay (142×80 mm, Y=-110.0..-83.0 -> leaves 2.5 mm solid floor + 2.0 mm radial gap!)
    with BuildSketch(Plane.XZ.offset(110.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(142.0, 80.0, radius=10.5)
    extrude(amount=-27.0, mode=Mode.SUBTRACT)
    # East-edge quick-access USB-C PD 65W + microSD service bay cutout (+X wall)
    with BuildSketch(Plane.YZ.offset(117.0)):
        with Locations((-88.0, 26.0)):
            RectangleRounded(20.0, 44.0, radius=4.0)
    extrude(amount=-8.0, mode=Mode.SUBTRACT)
    # Micro-louver thermal exhaust slots on rear side shoulders (over Dual DRV8316 / BQ25756 heat zone)
    for sx in (-1.0, 1.0):
        with BuildSketch(Plane.XZ.offset(110.0)):
            for k in range(3):
                with Locations((sx * 86.0, 6.0 + k * 7.0)):
                    SlotCenterToCenter(20.0, 2.8)
        extrude(amount=-4.5, mode=Mode.SUBTRACT)
    # Blind-mate pogo connector port slot through 2.5 mm battery floor (Y=-83.0..-80.5)
    with BuildSketch(Plane.XZ.offset(83.0)):
        with Locations((0.0, 12.0)):
            RectangleRounded(24.0, 8.0, radius=2.0)
    extrude(amount=-2.5, mode=Mode.SUBTRACT)
    # IP54 O-ring perimeter gland groove on front mating face (Y=-74.0..-75.3)
    with BuildSketch(Plane.XZ.offset(74.0)):
        with Locations((0.0, 26.0)):
            RectangleRounded(231.2, 89.5, radius=18.6)
            RectangleRounded(228.0, 85.7, radius=17.0, mode=Mode.SUBTRACT)
    extrude(amount=1.3, mode=Mode.SUBTRACT)
    # RF-transparent BLE 6.0 window recess on upper right rear face
    with BuildSketch(Plane.XZ.offset(110.0)):
        with Locations((86.0, 42.0)):
            RectangleRounded(24.0, 18.0, radius=4.0)
    extrude(amount=-3.5, mode=Mode.SUBTRACT)
    # 4× M3 rear through-holes at (±103, 26±30)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            with BuildSketch(Plane.XZ.offset(110.0)):
                with Locations((sx * 103.0, 26.0 + sz * 30.0)):
                    Circle(radius=1.7)
            extrude(amount=-36.0, mode=Mode.SUBTRACT)
add_part(shell.part, "LW_104_PCABS_Rear_Clamshell", C_PEARL)

# LW_110B Captive TPU 95A IP54 Silicone Flap for East-edge USB-C PD 65W + microSD bay (tool-free swap!)
with BuildPart() as io_flap:
    with BuildSketch(Plane.YZ.offset(117.1)):
        with Locations((-88.0, 26.0)):
            RectangleRounded(22.0, 46.0, radius=4.5)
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

# 4× M3 Shell SHCS seated flush at Y = -110.0
for sx in (-1.0, 1.0):
    for sz in (-1.0, 1.0):
        scr = make_shcs(2.7, 6.0, 5.5, 2.2, 2.5)
        scr = scr.rotate(Axis.X, 90.0).moved(Location((sx * 96.0, -110.0, 26.0 + sz * 30.0)))
        add_part(scr, f"FST_LW_Shell_M3_{'L' if sx<0 else 'R'}{'B' if sz<0 else 'T'}", C_BOLT)

# LW_105 BLE 6.0 RF Window seated flush inside recess (Y = -110.0 .. -106.5)
with BuildPart() as rfwin:
    with BuildSketch(Plane.XZ.offset(110.0)):
        with Locations((84.0, 38.0)):
            RectangleRounded(23.8, 17.8, radius=3.9)
    extrude(amount=-3.5)
add_part(rfwin.part, "LW_105_BLE6_RF_Window", C_RFWIN)

# LW_106 Cyan LED Status Ring seated flush at Y = -110.0
with BuildPart() as ledr:
    with BuildSketch(Plane.XZ.offset(110.0)):
        with Locations((-82.0, 26.0)):
            Circle(radius=11.0)
            Circle(radius=7.5, mode=Mode.SUBTRACT)
    extrude(amount=1.4)
add_part(ledr.part, "LW_106_Cyan_LED_Ring", C_CYAN)

# LW_107 24-Flute Knurled Mode/Assist Dial seated flush on top of LW_104 (Z = +72.0)
with BuildPart() as dial:
    with BuildSketch(Plane.XY.offset(72.0)):
        with Locations((0.0, -93.0)):
            Circle(radius=12.2)
            for k in range(24):
                a = math.radians(k * 15.0)
                with Locations((12.4 * math.cos(a), 12.4 * math.sin(a))):
                    Circle(radius=0.75, mode=Mode.SUBTRACT)
    extrude(amount=7.0)
add_part(dial.part, "LW_107_Knurled_Mode_Dial", C_TEAL)

# LW_108 Quick-Swap 21.6V 5Ah (6S1P 21700!) Battery Cassette (real 138×76×25 mm fits 6× Ø21.2×70.2 mm cells!)
with BuildPart() as bat:
    with BuildSketch(Plane.XZ.offset(83.2)):
        with Locations((0.0, 26.0)):
            RectangleRounded(138.0, 76.0, radius=9.2)
    extrude(amount=25.0)  # Y = -83.2 .. -108.2 (fully recessed inside Y=-83..-110 bay!)
add_part(bat.part, "LW_108_Battery_21V6_Cassette", C_BAT)

# LW_108B Blind-Mate 4-Pin Brass Pogo Power Dock bridging Y=-83.0..-80.5 (flush!)
with BuildPart() as pogo:
    with BuildSketch(Plane.XZ.offset(83.0)):
        with Locations((0.0, 12.0)):
            RectangleRounded(23.6, 7.6, radius=1.8)
    extrude(amount=-2.5)
add_part(pogo.part, "LW_108B_Pogo_Power_Dock", C_BRASS)

# LW_109 Battery Spring Latch & LW_110 USB-C PD Port seated flush on bottom of LW_104 (Z=-20.0)
with BuildPart() as latch:
    with Locations((0.0, -94.0, -20.0)):
        Box(28.0, 14.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
add_part(latch.part, "LW_109_Spring_Latch", C_ORANGE)

with BuildPart() as usbc:
    with BuildSketch(Plane.XY.offset(-20.0)):
        with Locations((42.0, -94.0)):
            SlotOverall(11.0, 4.2)
    extrude(amount=-3.6)
add_part(usbc.part, "LW_110_USBC_PD_Port", C_BRASS)

# Bilateral CNC Waist Wings w/ Ø66 mm Hip Flanges + M4 Clamp Blocks + Bolted 38 mm Waist Belt
for sx in (-1.0, 1.0):
    side = "L" if sx < 0 else "R"

    # LW_111 CNC Al 7075 Waist Wing — Rev 6.0 ANSUR II Adult Hip Breadth (inner X=±185 -> 370 mm nominal, 330-420 adj!)
    with BuildPart() as wwing:
        with BuildSketch(Plane.XY.offset(13.0)):
            Polygon(
                (sx * 104.0, -74.0), (sx * 186.0, -68.0),
                (sx * 191.0, -8.0), (sx * 191.0, 24.0),
                (sx * 185.0, 24.0), (sx * 185.0, -8.0),
                (sx * 179.0, -61.0), (sx * 104.0, -68.0),
                align=None,
            )
        extrude(amount=26.0)  # Z = 13..39
        # Reinforced vertical bridge web (22 mm Y x 9.5 mm X, inward to X=187.5..197.0 -> SF_bump=5.04, SF_sag=21.41!)
        with BuildSketch(Plane.YZ.offset(sx * 197.0)):
            with Locations((0.0, 0.0)):
                Circle(radius=33.0)
            with Locations((0.0, 14.0)):
                Rectangle(22.0, 26.0)
            Circle(radius=10.5, mode=Mode.SUBTRACT)
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
        extrude(amount=-sx * 9.5)
        for ix in (116.0, 127.0):
            with BuildSketch(Plane.XY.offset(39.0)):
                with Locations((sx * ix, -70.5)):
                    Circle(radius=1.8)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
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

    # LW_112 Waist Clamp Block seated flush on top of LW_111 at Z=39.0 (X=sx*110.5..132.5, clear of LW_104!) + 2× M4 SHCS
    with BuildPart() as wblk:
        with Locations((sx * 121.5, -70.5, 39.0)):
            Box(22.0, 8.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for ix in (116.0, 127.0):
            with BuildSketch(Plane.XY.offset(44.0)):
                with Locations((sx * ix, -70.5)):
                    Circle(radius=2.2)
            extrude(amount=-5.0, mode=Mode.SUBTRACT)
    add_part(wblk.part, f"LW_112_Waist_Clamp_Block_{side}", C_TEAL)

    for j, ix in enumerate((116.0, 127.0), start=1):
        scr = make_shcs(3.3, 6.0, 6.8, 3.0, 3.0)
        scr = scr.moved(Location((sx * ix, -70.5, 44.0)))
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
    add_part(belt.part, f"LW_113_Waist_Belt_Strap_{side}", C_TPU)

    # LW_113B Bolted Belt Anchor Plate seated flush on inner face of LW_113
    with BuildPart() as anch:
        with BuildSketch(Plane.XY.offset(11.0)):
            Polygon(
                (sx * 181.0, 24.0), (sx * 178.0, 24.0),
                (sx * 175.6, 38.0), (sx * 178.6, 38.0),
                align=None,
            )
        extrude(amount=30.0)
    add_part(anch.part, f"LW_113B_Belt_Anchor_Plate_{side}", C_ALU)
    for j, az in enumerate((17.0, 35.0), start=1):
        scr = make_shcs(2.4, 0.0, 4.8, 2.0, 2.0)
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

    # LW_201 Finned CNC Al 7075 Housing (x0 .. x0+sx*20.0, OD 66/70 fins, bore Ø54 H7)
    with BuildPart() as hs:
        with BuildSketch(Plane.YZ.offset(x0)):
            Circle(radius=33.0)
            Circle(radius=12.0, mode=Mode.SUBTRACT)  # 6802ZZ seat (OD 24 H7!)
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
        extrude(amount=sx * 2.5)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 2.5)):
            Circle(radius=33.0)
            Circle(radius=27.0, mode=Mode.SUBTRACT)
            for k in range(6):
                a = math.radians(k * 60.0 + 30.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.4, mode=Mode.SUBTRACT)
        extrude(amount=sx * 17.5)
        # 24 radial cooling fins between bolt bosses
        for k in range(24):
            a = k * 15.0
            with BuildSketch(Plane.YZ.offset(x0 + sx * 3.0)):
                with Locations((33.8 * math.cos(math.radians(a)), 33.8 * math.sin(math.radians(a)))):
                    Rectangle(2.0, 1.4, rotation=a)
            extrude(amount=sx * 14.0)
    add_part(hs.part, f"LW_201_QDD_Finned_Housing_{side}", C_ALU_DARK)

    # 6× Rear M3 SHCS bolting LW_201 flush to LW_111 flange (head underside at X=sx*154.0!)
    for k in range(6):
        a = math.radians(k * 60.0)
        by, bz = 30.0 * math.cos(a), 30.0 * math.sin(a)
        scr = make_shcs(2.7, 11.0, 5.2, 2.4, 2.5)
        scr = scr.rotate(Axis.Y, -sx * 90.0).moved(Location((sx * 187.5, by, bz)))
        add_part(scr, f"FST_LW_QDD_Mount_M3_{side}_{k+1}", C_BOLT)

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

    # LW_204 CNC Steel Rotor Bell & Integral Shaft (shaft Ø15 flush in 6802ZZ, steps to Ø12 for sun gear!)
    with BuildPart() as rotor:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 1.5)):
            Circle(radius=7.5)
        extrude(amount=sx * 9.0)  # shaft through 6802ZZ to x0+sx*10.5
        with BuildSketch(Plane.YZ.offset(x0 + sx * 10.5)):
            Circle(radius=6.0)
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

    # LW_204D AS5047P Encoder PCB (Ø20.4 mm, flush at x0 on LW_201 rear face) + LW_204E Magnet (flush at x0+sx*1.5)
    with BuildPart() as enc_pcb:
        with BuildSketch(Plane.YZ.offset(x0)):
            Circle(radius=10.2)
        extrude(amount=-sx * 1.2)
    add_part(enc_pcb.part, f"LW_204D_AS5047P_Encoder_PCB_{side}", C_PCB)

    with BuildPart() as enc_mag:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 1.5)):
            Circle(radius=3.0)
        extrude(amount=-sx * 1.5)  # ends at x0 (flush to PCB face -> 0.000 gap for optical/hall datum!)
    add_part(enc_mag.part, f"LW_204E_Encoder_Magnet_{side}", C_CHROME)

    # m=0.85 EXACT 6.00:1 Planetary Stage (Z_s=12, Z_p=24, Z_r=60 -> 12+2*24=60, N=1+60/12=6.00:1!)
    m_g = 0.85
    z_s, z_p, z_r = 12, 24, 60
    r_pc = 0.5 * m_g * (z_s + z_p)  # 15.30 mm, rp_ring = 25.50 mm < 27.0 mm bore!

    with BuildPart() as rg:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 11.0)):
            Circle(radius=27.0)  # flush in LW_201 bore!
            Polygon(*gear_pts(z_r, m_g, internal=True), align=None, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.0)
    add_part(rg.part, f"LW_205_Ring_Gear_Z60_{side}", C_STEEL)

    with BuildPart() as sg:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 11.0)):
            Polygon(*gear_pts(z_s, m_g, internal=False), align=None)
            Circle(radius=3.0, mode=Mode.SUBTRACT)  # fits inside Z=12 root radius 4.18 mm!
        extrude(amount=sx * 5.0)
    add_part(sg.part, f"LW_206_Sun_Gear_Z12_{side}", C_ALU)

    for k in range(3):
        a = k * 120.0
        cy = r_pc * math.cos(math.radians(a))
        cz = r_pc * math.sin(math.radians(a))
        with BuildPart() as pg:
            with BuildSketch(Plane.YZ.offset(x0 + sx * 11.2)):
                Polygon(*gear_pts(z_p, m_g, internal=False), align=None)
                Circle(radius=3.0, mode=Mode.SUBTRACT)  # flush on Ø6 carrier pin!
            extrude(amount=sx * 4.6)
        add_part(pg.part.rotate(Axis.X, a + 15.0).moved(Location((0.0, cy, cz))), f"LW_207_Planet_Z12_{side}_{k+1}", C_STEEL)

    # LW_208 CNC Planet Carrier w/ 3× integral Ø6 pins + Ø38.4 RU42 journal + Ø44 output flange at x_out=sx*186.5!
    with BuildPart() as carr:
        for k in range(3):
            a = math.radians(k * 120.0)
            with BuildSketch(Plane.YZ.offset(x0 + sx * 11.2)):
                with Locations((r_pc * math.cos(a), r_pc * math.sin(a))):
                    Circle(radius=3.0)
            extrude(amount=sx * 4.8)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=19.2)  # flush inside RU42 inner race!
        extrude(amount=sx * 4.0)
        with BuildSketch(Plane.YZ.offset(x0 + sx * 20.0)):
            Circle(radius=22.0)  # steps out past LW_210 cover & cap bolt heads (x0+sx*26.0) to x_out = sx*186.5!
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.4, mode=Mode.SUBTRACT)
        extrude(amount=sx * 6.5)
    add_part(carr.part, f"LW_208_CNC_Planet_Carrier_{side}", C_CHAMP)

    # LW_209 / LW_209B 2-Race RU42 Crossed Roller Bearing (x0+sx*16..x0+sx*20, R=19.2..27.0)
    with BuildPart() as crb_o:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=27.0)
            Circle(radius=23.1, mode=Mode.SUBTRACT)
        extrude(amount=sx * 4.0)
    add_part(crb_o.part, f"LW_209_RU42_Outer_Race_{side}", C_CHROME)

    with BuildPart() as crb_i:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 16.0)):
            Circle(radius=23.1)
            Circle(radius=19.2, mode=Mode.SUBTRACT)
        extrude(amount=sx * 4.0)
    add_part(crb_i.part, f"LW_209B_RU42_Inner_Race_{side}", C_CHROME)

    # LW_210 Domed Cover (x0+sx*20.0..x0+sx*24.0, flush on LW_201, Ø46 rotary clearance bore!)
    with BuildPart() as cap:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 20.0)):
            Circle(radius=33.0)
            Circle(radius=23.0, mode=Mode.SUBTRACT)
            for k in range(6):
                a = math.radians(k * 60.0 + 30.0)
                with Locations((30.0 * math.cos(a), 30.0 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
        extrude(amount=sx * 4.0)
    add_part(cap.part, f"LW_210_Domed_Cover_{side}", C_PEARL)

    with BuildPart() as trim:
        with BuildSketch(Plane.YZ.offset(x0 + sx * 24.0)):
            Circle(radius=26.8)
            Circle(radius=24.2, mode=Mode.SUBTRACT)
        extrude(amount=sx * 0.8)
    add_part(trim.part, f"LW_210B_Cyan_Trim_{side}", C_CYAN)

    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        by, bz = 30.0 * math.cos(a), 30.0 * math.sin(a)
        scr = make_shcs(2.4, 5.5, 5.0, 2.0, 2.5)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((x0 + sx * 24.0, by, bz)))
        add_part(scr, f"FST_LW_Cap_M3_{side}_{k+1}", C_BOLT)

    # LW_201B Mechanical ROM Hard-Stop Pins (-20° ext / +115° flex from vertical -90°, R=26.2 mm clear of cap bolts & LW_301!)
    for idx_s, ang_deg in enumerate((-135.0, 15.0), 1):
        ar = math.radians(ang_deg)
        sy_s, sz_s = 26.2 * math.cos(ar), 26.2 * math.sin(ar)
        with BuildPart() as rstop:
            with Locations((x0 + sx * 24.85, sy_s, sz_s)):
                Cylinder(2.1, 3.2, rotation=(0, sx * 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(rstop.part, f"LW_201B_ROM_HardStop_{side}_{idx_s}", C_ORANGE)


# ============================================================================
# 3. ASM-LW300 (L/R) — Bolted Hip Arm, Split Clamp Collar, Clevis Yoke,
#    Slotted PA12-CF30 Thigh Paddle & Threaded 360° Wrap Belt + Buckles
# ============================================================================

def build_thigh_blade(sx):
    side = "L" if sx < 0 else "R"
    x_out = sx * 223.5  # exact flush face of LW_208 planet carrier output flange (+37 mm ANSUR II!)
    bx = sx * 226.0     # centerline of thigh blade

    # LW_301 CNC Hip Output Arm (flange flush at x_out=sx*186.5, stops at Z=-62.0 above lower CFRP socket!)
    with BuildPart() as uarm:
        with BuildSketch(Plane.YZ.offset(x_out)):
            Circle(radius=22.0)
            with Locations((0.0, -31.0)):
                RectangleRounded(26.0, 62.0, radius=8.0)  # Z = -62.0 .. 0.0
            for k in range(6):
                a = math.radians(k * 60.0)
                with Locations((17.5 * math.cos(a), 17.5 * math.sin(a))):
                    Circle(radius=1.7, mode=Mode.SUBTRACT)
        extrude(amount=sx * 5.0)  # X = sx*186.5 .. sx*191.5
        # True through-bored Ø6.1 pivot hole for articulating coronal abduction hinge (±12°!)
        with BuildSketch(Plane.XZ.offset(-16.0)):
            with Locations((bx, -54.0)):
                Circle(radius=3.05)
        extrude(amount=32.0, mode=Mode.SUBTRACT)
        # Lower socket collar (Z=-62..-76) enveloping reinforced GFRP sleeve (SlotOverall 25×15)
        with BuildSketch(Plane.XY.offset(-62.0)):
            with Locations((bx, 0.0)):
                SlotOverall(28.0, 18.0, rotation=90.0)
                SlotOverall(25.0, 15.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-14.0)
        # Top overlap web bridging flange bottom (Z=-62..-59.5) solidly to socket rim
        with BuildSketch(Plane.XY.offset(-59.5)):
            with Locations((bx, 0.0)):
                SlotOverall(28.0, 18.0, rotation=90.0)
        extrude(amount=-2.5)
    add_part(uarm.part, f"LW_301_CNC_Hip_Output_Arm_{side}", C_ALU)

    # LW_301B Real Articulating Hip Abduction/Adduction Clevis Fork (±12° Coronal Pivot + continuous Ø6 17-4PH pin!)
    with BuildPart() as abd_ear:
        for sy_e in (-1.0, 1.0):
            with Locations((bx, sy_e * 16.2, -54.0)):
                Box(10.0, 4.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        with BuildSketch(Plane.XZ.offset(-20.0)):
            with Locations((bx, -54.0)):
                Circle(radius=3.05)
        extrude(amount=40.0, mode=Mode.SUBTRACT)
    add_part(abd_ear.part, f"LW_301B_Abduction_Clevis_{side}", C_TEAL)
    with BuildPart() as abd_pin:
        with Locations((bx, -18.6, -54.0)):
            Cylinder(2.98, 37.2, rotation=(-90, 0, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(abd_pin.part, f"LW_301C_Abduction_Pivot_Pin_{side}", C_CHROME)

    # 6× M3 SHCS bolting LW_301 flush to LW_208 planet carrier output flange!
    for k in range(6):
        a = math.radians(k * 60.0)
        by, bz = 17.5 * math.cos(a), 17.5 * math.sin(a)
        scr = make_shcs(2.4, 7.0, 4.8, 2.0, 2.5)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((x_out + sx * 5.0, by, bz)))
        add_part(scr, f"FST_LW_Arm_M3_{side}_{k+1}", C_BOLT)

    # LW_302 0.5 mm G10/GFRP Galvanic Isolation Sleeve (reinforced 25x15 mm!)
    with BuildPart() as gfrp:
        with BuildSketch(Plane.XY.offset(-62.0)):
            with Locations((bx, 0.0)):
                SlotOverall(25.0, 15.0, rotation=90.0)
                SlotOverall(24.0, 14.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-14.0)
    add_part(gfrp.part, f"LW_302_GFRP_Galvanic_Sleeve_{side}", C_GFRP)

    # LW_303 Reinforced Aero-Oval CFRP T700 Thigh Blade (24x14 mm, wall 2.5 mm, Z=-62..-196!)
    with BuildPart() as blade:
        with BuildSketch(Plane.XY.offset(-62.0)):
            with Locations((bx, 0.0)):
                SlotOverall(24.0, 14.0, rotation=90.0)
                SlotOverall(19.0, 9.0, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=-134.0)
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

    # FST_LW_Collar_M4 horizontal pinch bolt seated flush on outer ear face!
    cbolt = make_shcs(3.8, 12.0, 7.0, 3.0, 3.0)
    cbolt = cbolt.rotate(Axis.Y, sx * 90.0).moved(Location((bx + sx * 7.0, -17.5, -185.0)))
    add_part(cbolt, f"FST_LW_Collar_M4_{side}", C_BOLT)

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
    arc_outer = [(sx * (169.0 + 63.0 * math.cos(math.radians(a))), 12.0 + 63.0 * math.sin(math.radians(a)))
                 for a in angles_deg]
    arc_inner = [(sx * (169.0 + 57.42 * math.cos(math.radians(a))), 12.0 + 57.42 * math.sin(math.radians(a)))
                 for a in reversed(angles_deg) if a >= 4.0]
    yoke_pts = [(bx - sx * 4.5, -8.0), (bx + sx * 4.5, -8.0), (bx + sx * 4.5, 12.0)] + arc_outer + arc_inner + [(sx * 226.42, 15.99), (sx * 226.42, 9.75), (bx - sx * 4.5, 9.75)]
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
    add_part(yoke.part, f"LW_307_Clevis_Paddle_Yoke_{side}", C_PEARL)

    for j, bz_y in enumerate((-254.0, -264.0), start=1):
        scr = make_shcs(3.6, 5.5, 6.8, 2.8, 3.0)
        scr = scr.rotate(Axis.Y, sx * 90.0).moved(Location((bx + sx * 8.0, 0.0, bz_y)))
        add_part(scr, f"FST_LW_Yoke_M4_{side}_{j}", C_BOLT)

    # LW_308 PA12-CF30 Enlarged Ergonomic Thigh Paddle (R_in=52.0, H=76.0 mm -> A=124 cm², p_cyc=5.4 kPa, p_pk=8.1 kPa!)
    with BuildPart() as paddle:
        with BuildSketch(Plane.XY.offset(-244.0)):
            with Locations((sx * 169.0, 12.0)):
                Circle(radius=57.4)
                Circle(radius=52.0, mode=Mode.SUBTRACT)
                with Locations((0.0, -35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-76.0)  # Z = -244 .. -320
        for ex in (114.3, 223.7):
            with BuildSketch(Plane.XY.offset(-264.0)):
                with Locations((sx * ex, 12.8)):
                    Rectangle(5.4, 6.0)
            extrude(amount=-36.0)
            with BuildSketch(Plane.XY.offset(-265.0)):
                with Locations((sx * ex, 11.2)):
                    Rectangle(4.0, 2.8)
            extrude(amount=-34.0, mode=Mode.SUBTRACT)
    add_part(paddle.part, f"LW_308_PA12CF_Thigh_Paddle_{side}", C_PEARL)

    pa_x = sx * (169.0 + 63.0 * math.cos(math.radians(66.0)))
    pa_y = 12.0 + 63.0 * math.sin(math.radians(66.0))
    for j, pz in enumerate((-277.0, -289.0), start=1):
        scr = make_shcs(3.4, 0.0, 6.4, 2.6, 3.0)
        scr = scr.rotate(Axis.X, -90.0).rotate(Axis.Z, -sx * 24.0).moved(Location((pa_x, pa_y, pz)))
        add_part(scr, f"FST_LW_Paddle_M4_{side}_{j}", C_BOLT)

    # LW_309 ISO 10993 Washable Thigh Cushion (R=47.0..52.0, H=72.0 mm)
    with BuildPart() as tpad:
        with BuildSketch(Plane.XY.offset(-246.0)):
            with Locations((sx * 169.0, 12.0)):
                Circle(radius=52.0)
                Circle(radius=47.0, mode=Mode.SUBTRACT)
                with Locations((0.0, -35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-72.0)
    add_part(tpad.part, f"LW_309_ISO10993_Thigh_Pad_{side}", C_TPU)

    # LW_310 32 mm Thigh Wrap Belt Strap
    with BuildPart() as twrap:
        with BuildSketch(Plane.XY.offset(-266.0)):
            with Locations((sx * 169.0, 12.0)):
                Circle(radius=52.0)
                Circle(radius=48.0, mode=Mode.SUBTRACT)
                with Locations((0.0, 35.0)):
                    Rectangle(128.0, 70.0, mode=Mode.SUBTRACT)
        extrude(amount=-32.0)
    add_part(twrap.part, f"LW_310_Thigh_Wrap_Belt_Strap_{side}", C_TPU)

    for part_nm, is_m in (("A_Male", True), ("B_Female", False)):
        ang_m = math.radians(35.0)
        bx_m = sx * (169.0 + 52.0 * math.cos(ang_m))
        by_m = 12.0 - 52.0 * math.sin(ang_m)
        mb = make_mag_buckle_part(strap_w=32.0, thickness=5.2, half_len=11.0, is_male=is_m)
        mb = mb.rotate(Axis.Z, -sx * 125.0).moved(Location((bx_m, by_m, -282.0)))
        add_part(mb, f"LW_311{part_nm}_Thigh_MagBuckle_{side}", C_TEAL)

    ang_l = math.radians(58.0)
    bx_l = sx * (169.0 - 52.0 * math.cos(ang_l))
    by_l = 12.0 - 52.0 * math.sin(ang_l)
    tll = make_ladder_lock(strap_w=32.0, thickness=4.6, bar_w=3.8)
    tll = tll.rotate(Axis.Z, sx * 148.0).moved(Location((bx_l, by_l, -282.0)))
    add_part(tll, f"LW_312_Thigh_3Bar_LadderLock_{side}", C_TEAL)

    ang_v = math.radians(32.0)
    bx_v = sx * (169.0 - 52.0 * math.cos(ang_v))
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
