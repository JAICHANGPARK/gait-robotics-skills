"""ASM-200A Hollow-Shaft QDD Joint Actuator — Real Multi-Part Build123d B-Rep Assembly.

Dimensions & topology match master_assembly_ebom.json (ASM-200A):
  - Finned CNC Al 7075-T651 housing (Ø120 mm fin class, 24 cooling fins, bore Ø26 mm)
  - 2x Ti-6Al-4V IEC 80601-2-78 mechanical ROM hard-stop pins
  - 2-Stage Compound Planetary (Wolfrom) 23.00:1 exact (m=0.85: S1 Z_s=36, 3x Z_p1=18, Z_r1=72; S2 3x Z_p2=15, Z_r2=69)
  - Hardened carrier pins, machined 3-arm carrier plate, sculpted output flange (PCD 52 mm)
  - 6x M6 ISO 4762 SHCS output bolts + 2x Ø4 ISO 2338 dowel pins
  - RB8016 Crossed Roller Bearing (outer/inner rings + 16 alternating ±45° rollers + retainer + 8x M4)
  - 18-slot laminated stator core + copper coils + hollow Halbach rotor bell + 6806-2RS bearing
  - 48V holding brake stator + slotted friction disc + manual release cam (QDD-225B)
  - Annular JointRing-6L PCB (Ø94/Ø26) + SMD IC/MOSFET/cap blocks + 4x M3 standoffs
  - Slim sculpted UL 94 V-0 PC/ABS medical-white shroud + cyan anodized bezel + EPDM O-ring + 6x M3 CSK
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

# Color palette (XCAF RGBA)
C_ALU_DARK = (0.28, 0.31, 0.36, 1.0)
C_ALU      = (0.76, 0.79, 0.84, 1.0)
C_STEEL    = (0.56, 0.60, 0.66, 1.0)
C_BOLT     = (0.14, 0.16, 0.19, 1.0)
C_TI       = (0.64, 0.62, 0.58, 1.0)
C_COPPER   = (0.86, 0.43, 0.17, 1.0)
C_MAG      = (0.36, 0.39, 0.44, 1.0)
C_BRAKE    = (0.76, 0.58, 0.22, 1.0)
C_PCB      = (0.08, 0.34, 0.20, 1.0)
C_GOLD     = (0.88, 0.72, 0.24, 1.0)
C_IC       = (0.09, 0.10, 0.12, 1.0)
C_WHITE    = (0.94, 0.96, 0.98, 1.0)
C_CYAN     = (0.05, 0.62, 0.78, 1.0)
C_EPDM     = (0.88, 0.34, 0.08, 1.0)
C_BRASS    = (0.85, 0.68, 0.26, 1.0)

def gear_polygon_pts(z, m, internal=False, backlash_frac=0.04):
    """Fractional tooth-angle gear polygon — strictly positive tooth width for ANY tooth count Z."""
    rp = 0.5 * m * z
    add = 0.68 * m
    ded = 1.08 * m
    if internal:
        r_tip = rp - add
        r_root = rp + ded
    else:
        r_tip = rp + add
        r_root = rp - ded
    pts = []
    pitch_a = 2.0 * math.pi / z
    # Always strictly positive: 0 < t_half < b_half < pitch_a / 2
    t_half = pitch_a * ((0.19 if not internal else 0.22) - backlash_frac * 0.5)
    b_half = pitch_a * (0.31 if not internal else 0.34)
    for k in range(z):
        ac = k * pitch_a
        pts.append((r_root * math.cos(ac - b_half), r_root * math.sin(ac - b_half)))
        pts.append((r_tip * math.cos(ac - t_half), r_tip * math.sin(ac - t_half)))
        pts.append((r_tip * math.cos(ac + t_half), r_tip * math.sin(ac + t_half)))
        pts.append((r_root * math.cos(ac + b_half), r_root * math.sin(ac + b_half)))
    return pts

def make_ext_gear(z, m, r_bore, height, z0, rot_deg=0.0):
    pts = gear_polygon_pts(z, m, internal=False, backlash_frac=0.04)
    with BuildPart() as p:
        with BuildSketch(Plane.XY.offset(z0)):
            Polygon(*pts, align=None)
            Circle(radius=r_bore, mode=Mode.SUBTRACT)
        extrude(amount=height)
    return p.part.rotate(Axis.Z, rot_deg)

def make_int_ring_gear(z, m, r_od, height, z0):
    pts = gear_polygon_pts(z, m, internal=True, backlash_frac=0.0)
    with BuildPart() as p:
        with BuildSketch(Plane.XY.offset(z0)):
            Circle(radius=r_od)
            Polygon(*pts, align=None, mode=Mode.SUBTRACT)
        extrude(amount=height)
    return p.part

def make_shcs(r_head, h_head, r_shank, h_shank, z_seat, x, y, direction=1):
    # direction = +1 means head extends +Z from z_seat, shank extends -Z
    with BuildPart() as p:
        if direction > 0:
            with Locations((x, y, z_seat)):
                Cylinder(r_head, h_head, align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((x, y, z_seat - h_shank)):
                Cylinder(r_shank, h_shank, align=(Align.CENTER, Align.CENTER, Align.MIN))
            # Hex recess
            with BuildSketch(Plane.XY.offset(z_seat + h_head - h_head * 0.55)):
                with Locations((x, y)):
                    RegularPolygon(radius=r_head * 0.52, side_count=6)
            extrude(amount=h_head * 0.6, mode=Mode.SUBTRACT)
        else:
            with Locations((x, y, z_seat - h_head)):
                Cylinder(r_head, h_head, align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((x, y, z_seat)):
                Cylinder(r_shank, h_shank, align=(Align.CENTER, Align.CENTER, Align.MIN))
            with BuildSketch(Plane.XY.offset(z_seat - h_head - 0.05)):
                with Locations((x, y)):
                    RegularPolygon(radius=r_head * 0.52, side_count=6)
            extrude(amount=h_head * 0.58, mode=Mode.SUBTRACT)
    return p.part

# ============================================================================
# Z Stack-Up (mm): Total slim lateral profile ~ 47.0 mm (Z = 0.0 .. 47.0 mm)
#   0.0..4.5   : Sculpted PC/ABS Rear Shroud + Cyan Bezel + 6x M3 CSK
#   4.5..6.1   : JointRing-6L PCB (Ø84/Ø28) + SMDs + 4x M2.5 Standoffs (4.5->8.5? rear->front)
#   Let's build bottom=rear electronics (Z=0) -> top=output flange (Z=47)
#   0.0..5.2   : Rear PC/ABS Shroud Shell (dome lip to Z=13.5, O-ring @ Z=12.5)
#   6.5..10.5  : M2.5 Standoffs (Z=6.5..10.5)
#   10.5..12.1 : JointRing-6L Annular PCB (Ø94/Ø26)
#   12.1..14.5 : Stator Back Mount Plate / Thermal Bridge (Al 7075)
#   14.0..50.0 : Finned Main Al 7075 Stator Housing (Ø120 mm fin class, 24 fins)
#     26.5..32.3 : 48V Holding Brake Stator + Slotted Friction Disc + Manual Release Cam
#     32.5..41.5 : 18-Slot Stator Core + Coils + 20-Pole Rotor Bell + 6806-2RS
#     42.0..50.0 : 2-Stage Wolfrom 23.00:1 (m=0.85, S1: 36/18/72, S2: 15/69)
#   50.0..66.0 : RB8016 Crossed Roller Bearing (outer/inner + 16 rollers) + Retainer + Output Flange
# ============================================================================

# 1. Finned Main CNC Al 7075 Stator Housing (Ø120 mm fin class! Z=12.0..66.0, 14.5 mm rear bulkhead + RB8016 seat)
with BuildPart() as housing:
    with BuildSketch(Plane.XY.offset(14.0)):
        Circle(radius=59.0)
        Circle(radius=39.2, mode=Mode.SUBTRACT)
    extrude(amount=36.0)  # Z = 14.0 .. 50.0
    # 24 axial cooling fins around outer barrel (terminate cleanly at rear of front mounting flange Z=52.5!)
    for k in range(24):
        ang = k * 15.0
        with BuildSketch(Plane.XY.offset(15.5)):
            with Locations((60.0 * math.cos(math.radians(ang)), 60.0 * math.sin(math.radians(ang)))):
                Rectangle(2.8, 2.2, rotation=ang)
        extrude(amount=37.0)
    # THICK 14.5 mm Rear Mounting Bulkhead (Z=12.0..26.5, accommodates 13.0 mm M6×25 blind tap!)
    with BuildSketch(Plane.XY.offset(12.0)):
        Circle(radius=59.0)
        Circle(radius=13.0, mode=Mode.SUBTRACT)
    extrude(amount=14.5)
    # 6× tapped M6 holes on PCD 68 (R=34.0, 13.0 mm deep) + 2× Ø4 dowel holes (10.5 mm deep)
    for k in range(6):
        a = k * 60.0
        with BuildSketch(Plane.XY.offset(11.9)):
            with Locations((34.0 * math.cos(math.radians(a)), 34.0 * math.sin(math.radians(a)))):
                Circle(radius=2.5)
        extrude(amount=13.0, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.XY.offset(11.9)):
            with Locations((26.0 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a)))):
                Circle(radius=2.0)
        extrude(amount=10.5, mode=Mode.SUBTRACT)
    # 6× M3 blind tapped holes at R=52.5 for direct Al-tapped PC/ABS outer shroud (replaces plastic inserts!)
    for k in range(6):
        a = k * 60.0 + 30.0
        with BuildSketch(Plane.XY.offset(11.9)):
            with Locations((52.5 * math.cos(math.radians(a)), 52.5 * math.sin(math.radians(a)))):
                Circle(radius=1.25)
        extrude(amount=6.0, mode=Mode.SUBTRACT)
    # Outer housing bore seat for THK RB8016 (ID 80 / OD 110 / W 16 -> inner barrel Z=50..52.5 + solid R=63.0 front flange Z=52..66!)
    with BuildSketch(Plane.XY.offset(50.0)):
        Circle(radius=59.0)
        Circle(radius=55.05, mode=Mode.SUBTRACT)
    extrude(amount=2.5)
    with BuildSketch(Plane.XY.offset(52.0)):
        Circle(radius=63.0)
        Circle(radius=55.05, mode=Mode.SUBTRACT)
    extrude(amount=14.0)
    # 3× Ø3.25 axial dowel keyway holes at R=39.0 (housing side of S1 ring anti-rotation pin)
    for a_deg in (0.0, 120.0, 240.0):
        kx, ky = 39.0 * math.cos(math.radians(a_deg)), 39.0 * math.sin(math.radians(a_deg))
        with BuildSketch(Plane.XY.offset(41.9)):
            with Locations((kx, ky)):
                Circle(radius=1.65)
        extrude(amount=3.5, mode=Mode.SUBTRACT)
    # 8× M4 tapped bolt holes for CRB retainer at R=59.0 mm (4.0 mm solid edge distance inside 55.05..63.0 flange!)
    for k in range(8):
        a = k * 45.0 + 22.5
        with BuildSketch(Plane.XY.offset(53.5)):
            with Locations((59.0 * math.cos(math.radians(a)), 59.0 * math.sin(math.radians(a)))):
                Circle(radius=1.7)
        extrude(amount=13.0, mode=Mode.SUBTRACT)
add_part(housing.part, "QDD_201_Finned_Al7075_Housing", C_ALU_DARK)

# 2. Ti-6Al-4V IEC 80601-2-78 ROM Hard-Stop Pins (×2, clear between QDD_202 R<=44.5 & QDD_203 R>=51.5!)
for idx, a_deg in enumerate([0.0, 180.0]):
    px = 47.5 * math.cos(math.radians(a_deg))
    py = 47.5 * math.sin(math.radians(a_deg))
    with BuildPart() as pin:
        with Locations((px, py, 66.15)):
            Cylinder(2.6, 3.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(pin.part, f"QDD_204_Ti64_ROM_HardStop_{idx+1}", C_TI)

# 3. 48V Nominal / 24V-eq PWM Holding Brake Stator + Coil + Disc (Z=26.5..32.3, CLEAR of 12 mm bulkhead!)
with BuildPart() as brk_stator:
    with BuildSketch(Plane.XY.offset(26.55)):
        Circle(radius=37.5)
        Circle(radius=16.5, mode=Mode.SUBTRACT)
    extrude(amount=3.2)
add_part(brk_stator.part, "QDD_223_Brake_48V_PWM_Stator", C_STEEL)

with BuildPart() as brk_coil:
    with BuildSketch(Plane.XY.offset(29.75)):
        Circle(radius=34.0)
        Circle(radius=21.0, mode=Mode.SUBTRACT)
    extrude(amount=1.2)
add_part(brk_coil.part, "QDD_223_Brake_Copper_Coil", C_COPPER)

with BuildPart() as brk_disc:
    with BuildSketch(Plane.XY.offset(30.95)):
        Circle(radius=36.0)
        Circle(radius=14.8, mode=Mode.SUBTRACT)
        for k in range(12):
            a = k * 30.0
            with Locations((25.5 * math.cos(math.radians(a)), 25.5 * math.sin(math.radians(a)))):
                SlotCenterToCenter(5.0, 1.8, rotation=a)
    extrude(amount=1.35)
add_part(brk_disc.part, "QDD_224_Brake_Friction_Disc", C_BRAKE)

# 3B. Manual Power-Off Emergency Brake-Release Cam Lever (QDD_225B, Red Anod., < 3 s tool-free release!)
#     Mounted outboard of R=59.0/61.4 finned housing (Y=-64.6..-70.8) with zero interference!
with BuildPart() as brk_cam:
    with Locations((0.0, -64.6, 28.2)):
        Box(12.0, 6.2, 3.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0.0, -68.6, 28.2)):
        Cylinder(3.2, 3.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
add_part(brk_cam.part, "QDD_225B_Manual_Brake_Release_Cam", C_RED if "C_RED" in globals() else (0.86, 0.16, 0.14, 1.0))

# 4. TRUE 18N20P Frameless BLDC Outrunner Motor (Z=32.4..41.96, 0.7 mm real electromagnetic airgap!)
#    4a) 18-Tooth T-shaped Laminated Silicon-Steel Stator Core (inner yoke + 18 shanks + 18 pole shoes)
with BuildPart() as stator_core:
    with BuildSketch(Plane.XY.offset(32.8)):
        Circle(radius=24.4)
        Circle(radius=21.2, mode=Mode.SUBTRACT)
        for k in range(18):
            a = k * 20.0
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            # Radial tooth shank (R = 24.0 .. 31.4 mm, tangential width = 3.2 mm)
            with Locations((27.7 * ca, 27.7 * sa)):
                Rectangle(7.4, 3.2, rotation=a)
            # Widened pole-shoe tip facing rotor magnets across 0.7 mm airgap (R = 31.2 .. 32.7 mm, width = 7.8 mm)
            with Locations((31.95 * ca, 31.95 * sa)):
                Rectangle(1.5, 7.8, rotation=a)
    extrude(amount=8.0)  # Z = 32.8 .. 40.8 mm
add_part(stator_core.part, "QDD_217_Stator_Core_18Slot", C_STEEL)

#    4b) 18 Hollow Concentrated Winding Bobbins wrapped AROUND each tooth shank (protruding end-turns!)
for k in range(18):
    a = k * 20.0
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    with BuildPart() as coil:
        with BuildSketch(Plane.XY.offset(32.45)):
            with Locations((27.8 * ca, 27.8 * sa)):
                Rectangle(6.4, 7.2, rotation=a)
                Rectangle(6.4, 3.5, rotation=a, mode=Mode.SUBTRACT)
        extrude(amount=8.65)  # Z = 32.45 .. 41.10 mm (end-turns protrude clearly past iron stack!)
    add_part(coil.part, f"QDD_218_Stator_Coil_{k+1:02d}", C_COPPER)

#    4c) Outer Rotor Back-Iron Flux Bell (R = 36.2 .. 38.4 mm) + Drive Web
with BuildPart() as rotor_bell:
    with BuildSketch(Plane.XY.offset(32.4)):
        Circle(radius=38.4)
        Circle(radius=36.2, mode=Mode.SUBTRACT)
    extrude(amount=9.55)
    with BuildSketch(Plane.XY.offset(41.28)):
        Circle(radius=36.25)
        Circle(radius=13.2, mode=Mode.SUBTRACT)
    extrude(amount=0.68)
add_part(rotor_bell.part, "QDD_220_Hollow_Rotor_Bell", C_MAG)

#    4d) 20 Curved Alternating N/S NdFeB Arc Magnets (R = 33.4 .. 36.15 mm -> 0.7 mm airgap to R = 32.7 stator!)
C_MAG_N = (0.78, 0.20, 0.20, 1.0)
C_MAG_S = (0.18, 0.42, 0.80, 1.0)
_r_mi, _r_mo = 33.4, 36.15
for k in range(20):
    a_c = k * 18.0
    a0, a1 = a_c - 7.5, a_c + 7.5  # 15 deg arc inside 18 deg pole pitch
    pts_arc = []
    for s in range(5):
        ar = math.radians(a0 + (a1 - a0) * (s / 4.0))
        pts_arc.append((_r_mo * math.cos(ar), _r_mo * math.sin(ar)))
    for s in range(5):
        ar = math.radians(a1 - (a1 - a0) * (s / 4.0))
        pts_arc.append((_r_mi * math.cos(ar), _r_mi * math.sin(ar)))
    with BuildPart() as mag:
        with BuildSketch(Plane.XY.offset(32.5)):
            Polygon(*pts_arc, align=None)
        extrude(amount=8.65)  # Z = 32.5 .. 41.15 mm
    is_n = (k % 2 == 0)
    idx_p = (k // 2) + 1
    add_part(mag.part, f"QDD_219_Rotor_Magnet_{'N' if is_n else 'S'}_{idx_p:02d}", C_MAG_N if is_n else C_MAG_S)

with BuildPart() as brg_6806:
    with BuildSketch(Plane.XY.offset(32.8)):
        Circle(radius=21.0)
        Circle(radius=15.0, mode=Mode.SUBTRACT)
    extrude(amount=7.0)
add_part(brg_6806.part, "QDD_221_Bearing_6806_2RS", C_ALU)

# 5. TRUE 2-STAGE COMPOUND PLANETARY (WOLFROM) GEARBOX (23.00:1 exact! Z=42.0..49.98)
M_S1 = 0.85
Z_S1, Z_P1, Z_R1 = 36, 18, 72
R_P1 = 0.5 * M_S1 * (Z_S1 + Z_P1)  # 22.95 mm
ring_g1 = make_int_ring_gear(Z_R1, M_S1, 38.8, 3.2, 42.0)
for _ad in (0.0, 120.0, 240.0):
    _kx, _ky = 39.0 * math.cos(math.radians(_ad)), 39.0 * math.sin(math.radians(_ad))
    ring_g1 = ring_g1.cut(Cylinder(1.65, 3.6, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((_kx, _ky, 41.9))))
add_part(ring_g1, "QDD_210A_Ring_Gear_S1_Z72", C_STEEL)
sun_g1 = make_ext_gear(Z_S1, M_S1, 13.2, 3.2, 42.0, rot_deg=0.0)
add_part(sun_g1, "QDD_211A_Sun_Gear_S1_Z36", C_ALU)
for k in range(3):
    ang_deg = k * 120.0
    cx = R_P1 * math.cos(math.radians(ang_deg))
    cy = R_P1 * math.sin(math.radians(ang_deg))
    pg1 = make_ext_gear(Z_P1, M_S1, 2.8, 3.0, 42.1, rot_deg=ang_deg + 10.0)
    add_part(pg1.moved(Location((cx, cy, 0.0))), f"QDD_212A_Planet_S1_{k+1}", C_STEEL)

M_G = 0.85
Z_P, Z_R = 15, 69  # stepped planet + floating output ring -> 23.00:1 exact @ R_P = 22.95 mm
R_P_CTR = 0.5 * M_G * (Z_R - Z_P)  # 22.95 mm exact!
ring_gear = make_int_ring_gear(Z_R, M_G, 38.8, 3.4, 45.4)
add_part(ring_gear, "QDD_210B_Ring_Gear_S2_Z69_Out", C_STEEL)
with BuildPart() as step_hub:
    with BuildSketch(Plane.XY.offset(45.4)):
        Circle(radius=14.6)
        Circle(radius=13.2, mode=Mode.SUBTRACT)
    extrude(amount=3.3)
add_part(step_hub.part, "QDD_211B_Hollow_Spacer_Sleeve", C_ALU)

for k in range(3):
    ang_deg = k * 120.0
    cx = R_P_CTR * math.cos(math.radians(ang_deg))
    cy = R_P_CTR * math.sin(math.radians(ang_deg))
    pg = make_ext_gear(Z_P, M_G, 2.8, 3.2, 45.5, rot_deg=ang_deg + 12.0)
    add_part(pg.moved(Location((cx, cy, 0.0))), f"QDD_212B_Planet_S2_{k+1}", C_STEEL)
    with BuildPart() as cpin:
        with Locations((cx, cy, 42.0)):
            Cylinder(2.7, 7.98, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(cpin.part, f"QDD_213_Planet_Pin_{k+1}", C_TI)

with BuildPart() as carrier:
    with BuildSketch(Plane.XY.offset(48.9)):
        Circle(radius=28.5)
        Circle(radius=13.2, mode=Mode.SUBTRACT)
        for k in range(3):
            a = k * 120.0 + 60.0
            with Locations((20.8 * math.cos(math.radians(a)), 20.8 * math.sin(math.radians(a)))):
                Circle(radius=4.8, mode=Mode.SUBTRACT)
        for k in range(3):
            a = k * 120.0
            with Locations((R_P_CTR * math.cos(math.radians(a)), R_P_CTR * math.sin(math.radians(a)))):
                Circle(radius=3.05, mode=Mode.SUBTRACT)
    extrude(amount=1.08)
add_part(carrier.part, "QDD_215_Planet_Carrier_Plate", C_ALU)

# 5B. REAL Wolfrom Torque Load Path: Key S1 fixed ring & Output Coupling Ring tying S2 ring -> Output Flange!
for idx_k, a_deg in enumerate((0.0, 120.0, 240.0), 1):
    kx, ky = 39.0 * math.cos(math.radians(a_deg)), 39.0 * math.sin(math.radians(a_deg))
    with BuildPart() as keyp:
        with Locations((kx, ky, 42.2)):
            Cylinder(1.6, 2.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(keyp.part, f"QDD_210K_S1_Ring_DowelKey_{idx_k}", C_TI)

with BuildPart() as out_cpl:
    with BuildSketch(Plane.XY.offset(48.85)):
        Circle(radius=38.8)
        Circle(radius=32.5, mode=Mode.SUBTRACT)
    extrude(amount=17.2)  # bridges Z=48.85 S2 ring directly up to Z=66.05 Output Flange!
add_part(out_cpl.part, "QDD_210C_Wolfrom_Output_Coupling_Ring", C_ALU)

# 6. THK RB8016 Catalog Crossed Roller Bearing (ID 80 / OD 110 / W 16 mm, raceway midpoint R=47.5 mm!)
with BuildPart() as crb_out:
    with BuildSketch(Plane.XY.offset(50.05)):
        Circle(radius=55.0)
        Circle(radius=50.5, mode=Mode.SUBTRACT)
    extrude(amount=16.0)
add_part(crb_out.part, "QDD_205_CRB_RB8016_Outer_Race", C_STEEL)

with BuildPart() as crb_in:
    with BuildSketch(Plane.XY.offset(50.05)):
        Circle(radius=44.5)
        Circle(radius=40.0, mode=Mode.SUBTRACT)
    extrude(amount=16.0)
add_part(crb_in.part, "QDD_206_CRB_RB8016_Inner_Race", C_STEEL)

# 16 alternating ±45° orthogonal cylindrical rollers seated at EXACT raceway midpoint R=47.5 mm (ZERO collision!)
for k in range(16):
    a_deg = k * 22.5
    rx = 47.5 * math.cos(math.radians(a_deg))
    ry = 47.5 * math.sin(math.radians(a_deg))
    tilt = 45.0 if (k % 2 == 0) else -45.0
    with BuildPart() as rlr:
        Cylinder(2.25, 4.5, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    r_solid = rlr.part.rotate(Axis.X, tilt).rotate(Axis.Z, a_deg).moved(Location((rx, ry, 58.05)))
    add_part(r_solid, f"QDD_207_CRB_Roller_{k+1:02d}", C_ALU)

# CRB Outer Bearing Retainer Ring + 8x M4 SHCS (OD 63.0 flush with QDD_201 flange, Z=66.1..69.6, counterbored!)
with BuildPart() as ret_ring:
    with BuildSketch(Plane.XY.offset(66.1)):
        Circle(radius=63.0)
        Circle(radius=51.5, mode=Mode.SUBTRACT)
    extrude(amount=3.5)
    for k in range(8):
        a = k * 45.0 + 22.5
        rx, ry = 59.0 * math.cos(math.radians(a)), 59.0 * math.sin(math.radians(a))
        with BuildSketch(Plane.XY.offset(65.9)):
            with Locations((rx, ry)):
                Circle(radius=2.15)
        extrude(amount=3.9, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(68.1)):
            with Locations((rx, ry)):
                Circle(radius=3.7)
        extrude(amount=1.6, mode=Mode.SUBTRACT)
add_part(ret_ring.part, "QDD_203_CRB_Retainer_Ring", C_ALU_DARK)

for k in range(8):
    a = k * 45.0 + 22.5
    bx = 59.0 * math.cos(math.radians(a))
    by = 59.0 * math.sin(math.radians(a))
    add_part(make_shcs(3.1, 3.0, 1.9, 14.0, 68.2, bx, by, direction=1), f"FST_Q04_M4_Retainer_{k+1}", C_BOLT)

# 7. Thickened 12.0 mm Output Flange (PCD 52 mm, 6× M6×25 Gr 12.9 Geomet + 2× Ø4 Dowels, Z=66.10..78.10!)
with BuildPart() as flange:
    with BuildSketch(Plane.XY.offset(66.10)):
        Circle(radius=44.5)
        Circle(radius=13.0, mode=Mode.SUBTRACT)
        for k in range(6):
            a = k * 60.0 + 30.0
            with Locations((23.5 * math.cos(math.radians(a)), 23.5 * math.sin(math.radians(a)))):
                SlotCenterToCenter(7.0, 4.4, rotation=a + 90.0)
    extrude(amount=12.0)
    for k in range(6):
        a = k * 60.0
        bx, by = 26.0 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a))
        with BuildSketch(Plane.XY.offset(65.9)):
            with Locations((bx, by)):
                Circle(radius=3.3)
        extrude(amount=12.4, mode=Mode.SUBTRACT)
    for a in (90.0, 270.0):
        with BuildSketch(Plane.XY.offset(65.9)):
            with Locations((19.0 * math.cos(math.radians(a)), 19.0 * math.sin(math.radians(a)))):
                Circle(radius=2.05)
        extrude(amount=12.4, mode=Mode.SUBTRACT)
add_part(flange.part, "QDD_202_Output_Flange_PCD52", C_ALU)

for k in range(6):
    a = k * 60.0
    bx, by = 26.0 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a))
    # M6×25 shank stays cleanly inside Z=67.3..92.3 (zero backside protrusion past Z=66.1!)
    add_part(make_shcs(5.0, 4.8, 2.95, 25.0, 92.3, bx, by, direction=1), f"FST_Q01_M6_Output_{k+1}", C_BOLT)

for idx, a in enumerate((90.0, 270.0)):
    dx, dy = 19.0 * math.cos(math.radians(a)), 19.0 * math.sin(math.radians(a))
    with BuildPart() as dwl:
        with Locations((dx, dy, 66.15)):
            Cylinder(1.98, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(dwl.part, f"FST_Q03_Dowel_4mm_{idx+1}", C_TI)

# 8. REAL-SIZE Annular JointRing-6L PCB (Ø94.0 mm OD / Ø26.0 mm ID, 4× M3 @ PCD 84.0 mm, shifted -2.0 mm for 14.5 mm bulkhead!)
with BuildPart() as pcb:
    with BuildSketch(Plane.XY.offset(6.8)):
        Circle(radius=47.0)  # EXACT Ø94.0 mm real KiCad 10 gait_exo_joint_ring_6l.kicad_pcb!
        Circle(radius=13.0, mode=Mode.SUBTRACT)
    extrude(amount=1.6)
add_part(pcb.part, "QDD_226_JointRing_6L_PCB", C_PCB)

for k in range(6):
    a = k * 60.0
    sx, sy = 31.0 * math.cos(math.radians(a)), 31.0 * math.sin(math.radians(a))
    with BuildPart() as fet:
        with Locations((0.0, 0.0, 5.2)):
            Box(5.5, 6.2, 1.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(fet.part.rotate(Axis.Z, a).moved(Location((sx, sy, 0.0))), f"QDD_226_MOSFET_{k+1}", C_IC)
for k in range(3):
    a = k * 120.0 + 30.0
    cx, cy = 36.0 * math.cos(math.radians(a)), 36.0 * math.sin(math.radians(a))
    with BuildPart() as cap:
        with Locations((cx, cy, 2.2)):
            Cylinder(4.0, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(cap.part, f"QDD_226_DCLink_Cap_{k+1}", C_ALU)
for idx, a in enumerate((150.0, 210.0)):
    ix, iy = 24.0 * math.cos(math.radians(a)), 24.0 * math.sin(math.radians(a))
    with BuildPart() as ic:
        with Locations((ix, iy, 5.3)):
            Box(7.2, 7.2, 1.3, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(ic.part, f"QDD_226_MCU_DRV_{idx+1}", C_IC)

# 4× M3 brass standoffs at EXACT KiCad PCD 84.0 mm (R=42.0 mm) tying PCB -> housing bulkhead Z=12.0!
for k in range(4):
    a = k * 90.0 + 45.0
    sx, sy = 42.0 * math.cos(math.radians(a)), 42.0 * math.sin(math.radians(a))
    with BuildPart() as so2:
        with BuildSketch(Plane.XY.offset(8.4)):
            with Locations((sx, sy)):
                RegularPolygon(2.6, 6)
        extrude(amount=3.58)
    add_part(so2.part, f"FST_Q07_M3_Standoff_{k+1}", C_BRASS)

# 9. Sculpted Outer Shroud (R_in=51.0 / R_out=55.0, shifted -2.0 mm -> Z=-0.8..11.35, direct Al 7075 M3×14 tap!)
with BuildPart() as shroud:
    with BuildSketch(Plane.XY.offset(-0.8)):
        Circle(radius=55.0)
        Circle(radius=14.2, mode=Mode.SUBTRACT)
    extrude(amount=2.6)
    with BuildSketch(Plane.XY.offset(1.8)):
        Circle(radius=55.0)
        Circle(radius=51.0, mode=Mode.SUBTRACT)
    extrude(amount=9.55)  # ends at Z=11.35 for clean EPDM O-ring seal seat!
    for k in range(6):
        a = k * 60.0 + 30.0
        with BuildSketch(Plane.XY.offset(1.8)):
            with Locations((52.5 * math.cos(math.radians(a)), 52.5 * math.sin(math.radians(a)))):
                Circle(radius=4.0)
        extrude(amount=9.5)
    for k in range(6):
        a = k * 60.0 + 30.0
        # Counterbored boss pocket (seat at Z=2.8 so M3×14 threads 4.8 mm straight into QDD_201 Al 7075!)
        with BuildSketch(Plane.XY.offset(-0.9)):
            with Locations((52.5 * math.cos(math.radians(a)), 52.5 * math.sin(math.radians(a)))):
                Circle(radius=3.1)
        extrude(amount=3.7, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(2.7)):
            with Locations((52.5 * math.cos(math.radians(a)), 52.5 * math.sin(math.radians(a)))):
                Circle(radius=1.7)
        extrude(amount=9.5, mode=Mode.SUBTRACT)
add_part(shroud.part, "QDD_228_PCABS_White_Shroud", C_WHITE)

with BuildPart() as bezel:
    with BuildSketch(Plane.XY.offset(-1.45)):
        Circle(radius=38.5)
        Circle(radius=33.8, mode=Mode.SUBTRACT)
    extrude(amount=0.65)
add_part(bezel.part, "QDD_229_Cyan_Anod_Bezel", C_CYAN)

with BuildPart() as oring:
    with Locations((0, 0, 11.68)):
        Torus(53.0, 0.30)
add_part(oring.part, "QDD_230_EPDM_ORing", C_EPDM)

# 6× M3×14 A4-80 SHCS + DIN 125 M3 washer threading 4.8 mm directly into QDD_201 Al 7075 (NO plastic inserts!)
for k in range(6):
    a = k * 60.0 + 30.0
    bx, by = 52.5 * math.cos(math.radians(a)), 52.5 * math.sin(math.radians(a))
    add_part(make_shcs(2.75, 2.2, 1.45, 14.0, 2.8, bx, by, direction=-1), f"FST_Q05_M3_Shroud_{k+1}", C_BOLT)
    with BuildPart() as fw:
        with BuildSketch(Plane.XY.offset(2.8)):
            with Locations((bx, by)):
                Circle(radius=3.0)
                Circle(radius=1.6, mode=Mode.SUBTRACT)
        extrude(amount=0.5)
    add_part(fw.part, f"FST_Q06W_M3_Washer_{k+1}", C_ALU)

result = Compound(children=solids)
print(f"ASM-200A QDD total real B-Rep solids: {len(solids)}")
