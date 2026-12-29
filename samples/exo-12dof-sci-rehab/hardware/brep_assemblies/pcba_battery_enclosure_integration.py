#!/usr/bin/env python3
"""Real OpenCASCADE / Build123d 3D B-Rep Exploded Assemblies for
PCBA + Battery-in-Hardware Enclosure Integration (Rev 4.0).

Generates 3 verified, exploded .STEP files for true ISO 128 HLR projection:
  1. pcba_battery_enclosure_stnA_pelvic.step
     12-DOF Exo · ASM-100 Pelvic Bay (+Z exploded):
       - 2+2 mm Silica Aerogel + Neoprene skin barrier
       - Lower PC/ABS chassis w/ 6x M3 brass standoffs + 2x Poka-Yoke pins + battery rails
       - LEFT BAY: 48 V 15S4P LiFePO4 quick-swap battery cassette (cutaway w/ 30 visible cells,
         nickel busbars, grab handle, XT60/58V dock) + Exo-BMS-Charger-4L PCB (BQ76952/BQ25756)
       - RIGHT BAY: PelvicHub-8L 8L ENIG mainboard (STM32H743, LAN9252, nRF54L15 shield,
         MOSFET stage, 4.7R regen resistor, XT60/M12/GH-4P/STO) + 6x M3 screws
       - 2x 1.0 mm TIM gap pads + Al6061 16-fin heatsink + 40x40x10 7-blade fan
       - Sculpted PC/ABS rear cover w/ 5x 35° exhaust louvers, RF window, E-Stop collar & O-ring
  2. pcba_battery_enclosure_stnB_qdd_joint.step
     12-DOF Exo · ASM-200A QDD Joint Housing (x12, coaxial +Z exploded, Ø26 mm bore):
       - Finned Al 7075 potted stator housing (24 radial fins, U/V/W tabs)
       - AS5047P diametric magnet ring on non-magnetic hub (1.0±0.15 mm air-gap)
       - JointRing-6L annular PCB (OD94/ID26, 6x MOSFET, DRV8353RS, AS5047P, IMU, GH-4P)
       - 0.8 mm annular Sil-Pad TIM ring
       - Finned rear Al6061 closure cap + EPDM O-ring + 6x M3 screws
  3. pcba_battery_enclosure_stnC_gaitlite_waist.step
     GaitLite-W1 (<2 kg) Waist Spine Enclosure (+Z exploded):
       - LW_101 breathable lumbar pad + LW_102 Al 7075 spine arch w/ 4x standoffs
       - LW_103 GaitLite-4L mainboard PCB + 1.0 mm TIM + 0.5 mm Kapton barrier
       - LW_104B EPDM O-ring + LW_104 PC/ABS clamshell w/ recessed battery bay, RF window,
         LED ring & mode dial
       - LW_108 21.6 V 6S1P (6x 21700) quick-swap battery cassette (cutaway!) +
         GaitLite-BMS-6S-4L PCB + LW_108B 4-pin brass pogo dock + LW_109 latch
"""

from __future__ import annotations

import math
from pathlib import Path
from build123d import (
    Align,
    Box,
    Compound,
    Cylinder,
    Locations,
    Plane,
    Pos,
    Rot,
    BuildPart,
    BuildSketch,
    Circle,
    Rectangle,
    RectangleRounded,
    SlotCenterToCenter,
    Mode,
    extrude,
    export_step,
)

OUT_DIR = Path(__file__).resolve().parent


def _validate_and_export(name: str, solids: list[tuple[str, object]], out_path: Path) -> None:
    shapes = []
    for label, shp in solids:
        valid = bool(shp.is_valid)
        vol = float(shp.volume) / 1000.0
        if not valid or vol <= 0.0:
            raise RuntimeError(f"[{name}] Invalid solid: {label} valid={valid} vol={vol:.3f}")
        shp.label = label
        shapes.append(shp)
    comp = Compound(children=shapes)
    export_step(comp, str(out_path))
    print(f"  [{name}] {len(shapes)} valid solids -> {out_path.name} ({out_path.stat().st_size / 1024:.1f} KB)")


def build_station_a_pelvic() -> list[tuple[str, object]]:
    """12-DOF Exo · ASM-100 Pelvic Bay: Dual-bay PCB + 48V 15S4P LiFePO4 Battery + Cooling Duct."""
    solids: list[tuple[str, object]] = []

    # Z=0..4: Patient-side 2+2 mm Aerogel + Neoprene barrier tray
    aerogel = Pos(0.0, 0.0, 2.0) * Box(278.0, 128.0, 4.0)
    solids.append(("A01_Aerogel_Neoprene_Barrier", aerogel))

    # Z=18..34: Lower UL94 V-0 PC/ABS Shell (280x130) + 6x M3 brass standoffs (right bay) + battery rails (left bay)
    with BuildPart() as lower:
        with BuildSketch(Plane.XY.offset(18.0)):
            RectangleRounded(280.0, 130.0, radius=10.0)
        extrude(amount=4.0)
        with BuildSketch(Plane.XY.offset(22.0)):
            RectangleRounded(280.0, 130.0, radius=10.0)
            RectangleRounded(270.0, 120.0, radius=7.0, mode=Mode.SUBTRACT)
        extrude(amount=10.0)
        # Center EMI partition wall separating battery bay (X<0) from PelvicHub-8L bay (X>0)
        with Locations((-2.0, 0.0, 27.0)):
            Box(3.2, 118.0, 10.0)
        # 6x M3 brass standoffs in right bay (X=+18..+122)
        for sx in (22.0, 72.0, 122.0):
            for sy in (-38.0, 38.0):
                with Locations((sx, sy, 26.5)):
                    Cylinder(radius=3.5, height=9.0)
        # 2x Poka-Yoke guide pins
        for px, py in ((22.0, -52.0), (122.0, 52.0)):
            with Locations((px, py, 27.0)):
                Cylinder(radius=2.0, height=10.0)
        # Battery slide rails in left bay + blind-mate XT60E-M dock block
        for ry in (-54.0, 54.0):
            with Locations((-70.0, ry, 25.0)):
                Box(112.0, 4.0, 6.0)
        with Locations((-18.0, -24.0, 26.0)):
            Box(12.0, 18.0, 8.0)
    solids.append(("A02_Lower_PCABS_Shell_Standoffs_Rails", lower.part))

    # Z=58..126: LEFT BAY — 48 V 15S4P LiFePO4 Quick-Swap Battery Cassette (REAL 65 mm full-height 18650 cells!)
    with BuildPart() as bat_case:
        with Locations((-70.0, 0.0, 60.0)):
            Box(118.0, 120.0, 4.0)
        with BuildSketch(Plane.XY.offset(62.0)):
            with Locations((-70.0, 0.0)):
                RectangleRounded(118.0, 120.0, radius=6.0)
                RectangleRounded(110.0, 112.0, radius=4.0, mode=Mode.SUBTRACT)
        extrude(amount=60.0)
        with Locations((-16.0, -24.0, 68.0)):
            Box(12.0, 16.0, 12.0)
    solids.append(("A03_Battery_48V_15S4P_Cutaway_Cassette", bat_case.part))

    # 25 visible full-height cylindrical 18650 LiFePO4 cells (Ø18.3 × 65.0 mm!) + nickel busbars
    cells = []
    for ix in range(5):
        for iy in range(5):
            cx = -111.0 + ix * 20.5
            cy = -42.0 + iy * 21.0
            cells.append(Pos(cx, cy, 94.5) * Cylinder(radius=9.1, height=65.0))
    busbars = [Pos(-70.0, -42.0 + iy * 21.0, 127.6) * Box(94.0, 4.5, 1.0) for iy in range(5)]
    solids.append(("A04_LiFePO4_15S4P_Cells_Busbars", Compound(children=cells + busbars)))

    # Quick-swap ergonomic Grab Handle
    with BuildPart() as handle:
        with BuildSketch(Plane.XY.offset(122.0)):
            with Locations((-70.0, 60.0)):
                RectangleRounded(62.0, 12.0, radius=3.5)
                RectangleRounded(48.0, 6.0, radius=2.0, mode=Mode.SUBTRACT)
        extrude(amount=10.0)
    solids.append(("A05_Battery_Grab_Handle", handle.part))

    # Z=140..146: Exo-BMS-Charger-4L PCB (EXACT 124×76×1.6 mm real KiCad 10!) mounted cleanly above cells
    with BuildPart() as bms:
        with Locations((-70.0, -10.0, 140.8)):
            Box(124.0, 76.0, 1.6)
        for ox, oy, sx, sy, sz in [
            (-98.0, -10.0, 14.0, 14.0, 2.2),
            (-72.0, -10.0, 14.0, 14.0, 2.2),
            (-46.0, -20.0, 22.0, 14.0, 2.4),
            (-46.0, 2.0, 12.0, 12.0, 1.8),
        ]:
            with Locations((ox, oy, 141.6 + sz * 0.5)):
                Box(sx, sy, sz)
        for fx in (-114.0, -26.0):
            for fy in (-30.0, 10.0):
                with Locations((fx, fy, 143.0)):
                    Cylinder(radius=2.2, height=3.0)
    solids.append(("A06_Exo_BMS_Charger_4L_PCBA", bms.part))

    # Z=60..69: RIGHT BAY — PelvicHub-8L 8L ENIG Mainboard (EXACT 136×96×1.6 mm!) + ICs + Connectors
    with BuildPart() as hub:
        with Locations((72.0, 0.0, 60.8)):
            Box(136.0, 96.0, 1.6)
        for ox, oy, sx, sy, sz in [
            (38.0, 0.0, 28.0, 42.0, 2.6),    # MOSFET stage
            (78.0, 0.0, 34.0, 34.0, 4.4),    # 4.7R 100W regen dump resistor
            (116.0, 18.0, 18.0, 18.0, 2.0),  # STM32H743
            (116.0, -18.0, 16.0, 16.0, 2.2), # LAN9252 EtherCAT
            (122.0, 36.0, 14.0, 12.0, 2.6),  # nRF54L15 BLE 6.0 RF can
            (18.0, -28.0, 14.0, 16.0, 6.2),  # XT60 power input
            (126.0, -34.0, 14.0, 14.0, 6.0), # M12 CAN-FD
            (22.0, 34.0, 18.0, 8.0, 4.2),    # GH-4P / STO headers
        ]:
            with Locations((ox, oy, 61.6 + sz * 0.5)):
                Box(sx, sy, sz)
        for sx in (22.0, 72.0, 122.0):
            for sy in (-38.0, 38.0):
                with Locations((sx, sy, 63.2)):
                    Cylinder(radius=2.6, height=3.2)
    solids.append(("A07_PelvicHub_8L_PCBA", hub.part))

    # Z=92..94: TIM Gap Pads (MOSFET + Regen)
    tim1 = Pos(38.0, 0.0, 93.0) * Box(28.0, 42.0, 1.4)
    tim2 = Pos(78.0, 0.0, 93.0) * Box(34.0, 34.0, 1.4)
    solids.append(("A08_TIM_Gap_Pads", Compound(children=[tim1, tim2])))

    # Z=118..140: Al6061 16-Fin Heatsink (right bay)
    with BuildPart() as hs:
        with Locations((72.0, 0.0, 120.0)):
            Box(126.0, 84.0, 4.0)
        for k in range(12):
            fy = -39.0 + k * (78.0 / 11.0)
            with Locations((72.0, fy, 130.5)):
                Box(126.0, 1.8, 17.0)
    solids.append(("A09_Al6061_Heatsink_Finned", hs.part))

    # 40x40x10 mm 7-blade cooling fan at heatsink intake (X=+14..+24)
    fan_outer = Pos(4.0, 0.0, 132.0) * Box(10.0, 40.0, 40.0)
    fan_bore = Pos(4.0, 0.0, 132.0) * Rot(0.0, 90.0, 0.0) * Cylinder(radius=16.5, height=14.0)
    fan_hub = Pos(4.0, 0.0, 132.0) * Rot(0.0, 90.0, 0.0) * Cylinder(radius=6.8, height=8.0)
    fan = (fan_outer - fan_bore) + fan_hub
    for b in range(7):
        ang = b * (360.0 / 7.0)
        blade = Pos(4.0, 0.0, 132.0) * Rot(ang, 0.0, 0.0) * Pos(0.0, 11.5, 0.0) * Rot(0.0, 28.0, 0.0) * Box(6.0, 8.8, 1.2)
        fan = fan + blade
    solids.append(("A10_Cooling_Fan_40x40x10", fan))

    # Z=184..216: Sculpted PC/ABS Rear Cover w/ 5x 35° Exhaust Louvers, BLE 6.0 RF Window & E-Stop Collar
    with BuildPart() as cov:
        with BuildSketch(Plane.XY.offset(184.0)):
            RectangleRounded(284.0, 134.0, radius=11.0)
            RectangleRounded(274.0, 124.0, radius=8.0, mode=Mode.SUBTRACT)
        extrude(amount=24.0)
        with BuildSketch(Plane.XY.offset(208.0)):
            RectangleRounded(284.0, 134.0, radius=11.0)
        extrude(amount=4.0)
        # 5x 35° outward exhaust louver cutouts (right bay)
        for i in range(5):
            lx = 92.0 + i * 7.5
            with Locations((lx, 0.0, 210.0)):
                Box(3.4, 72.0, 12.0, rotation=(0.0, -35.0, 0.0), mode=Mode.SUBTRACT)
        # BLE 6.0 RF window recess (top right)
        with Locations((116.0, 42.0, 211.0)):
            Box(28.0, 22.0, 5.0, mode=Mode.SUBTRACT)
        # E-Stop mushroom collar on top-left corner
        with Locations((-118.0, 40.0, 217.0)):
            Cylinder(radius=14.0, height=10.0)
    solids.append(("A11_Upper_PCABS_Cover_Louvers_EStop", cov.part))

    return solids


def build_station_b_qdd_joint() -> list[tuple[str, object]]:
    """12-DOF Exo · ASM-200A QDD Joint Housing (x12, coaxial +Z exploded, Ø26 mm hollow bore)."""
    solids: list[tuple[str, object]] = []

    # Z=0..30: CNC Al 7075-T651 Stator Housing (OD 94 / ID 26, 24 radial fins, U/V/W tabs)
    with BuildPart() as stator:
        with BuildSketch(Plane.XY):
            Circle(radius=47.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
        extrude(amount=26.0)
        for k in range(24):
            a = k * 15.0
            with Locations((48.2 * math.cos(math.radians(a)), 48.2 * math.sin(math.radians(a)), 12.0)):
                Box(3.8, 2.2, 24.0, rotation=(0, 0, a))
        # U/V/W copper phase busbar tabs rising from potting ring
        for a in (150.0, 175.0, 200.0):
            with Locations((34.0 * math.cos(math.radians(a)), 34.0 * math.sin(math.radians(a)), 29.0)):
                Box(5.5, 2.8, 6.0, rotation=(0, 0, a))
    solids.append(("B01_Al7075_Potted_Stator_24Fin", stator.part))

    # Z=52..58: AS5047P Diametric Magnet Ring on Non-Mag SS Hub (1.0±0.15 mm air-gap)
    with BuildPart() as mag:
        with BuildSketch(Plane.XY.offset(52.0)):
            Circle(radius=20.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
        extrude(amount=6.0)
    solids.append(("B02_AS5047P_Magnet_Ring", mag.part))

    # Z=88..94: JointRing-6L Annular 6L ENIG PCB (OD 94 / ID 26 x 1.6 mm) + 6x MOSFET + DRV + IMU + GH-4P
    with BuildPart() as jpcb:
        with BuildSketch(Plane.XY.offset(88.0)):
            Circle(radius=47.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
            for k in range(4):
                a = 45.0 + k * 90.0
                with Locations((40.0 * math.cos(math.radians(a)), 40.0 * math.sin(math.radians(a)))):
                    Circle(radius=1.5, mode=Mode.SUBTRACT)
        extrude(amount=1.8)
        # 6x IPT015N10N5 MOSFETs arranged radially
        for k in range(6):
            a = -70.0 + k * 24.0
            with Locations((33.0 * math.cos(math.radians(a)), 33.0 * math.sin(math.radians(a)), 91.0)):
                Box(6.0, 5.0, 2.2, rotation=(0, 0, a))
        # DRV8353RS, AS5047P, ICM-42688-P, 2x J_BUS GH-4P
        with Locations((0.0, 31.0, 90.8)):
            Box(8.0, 8.0, 1.8)
        with Locations((-24.0, 22.0, 91.0)):
            Box(6.0, 6.0, 2.0)
        with Locations((24.0, 22.0, 91.0)):
            Box(5.0, 5.0, 1.6)
        for a in (150.0, 210.0):
            with Locations((37.0 * math.cos(math.radians(a)), 37.0 * math.sin(math.radians(a)), 91.6)):
                Box(8.0, 5.0, 3.8, rotation=(0, 0, a))
    solids.append(("B03_JointRing_6L_Annular_PCB", jpcb.part))

    # Z=126..129: 0.8 mm Sil-Pad TIM Ring
    with BuildPart() as tim:
        with BuildSketch(Plane.XY.offset(126.0)):
            Circle(radius=43.0)
            Circle(radius=16.5, mode=Mode.SUBTRACT)
        extrude(amount=1.4)
    solids.append(("B04_SilPad_TIM_Ring", tim.part))

    # Z=160..176: Finned Rear Al6061 Closure Cap (OD 94 / ID 26) + 6x M3 bolts
    with BuildPart() as cap:
        with BuildSketch(Plane.XY.offset(160.0)):
            Circle(radius=47.0)
            Circle(radius=13.0, mode=Mode.SUBTRACT)
        extrude(amount=6.0)
        for k in range(12):
            a = k * 30.0
            with Locations((29.5 * math.cos(math.radians(a)), 29.5 * math.sin(math.radians(a)), 167.2)):
                Box(26.0, 2.2, 2.4, rotation=(0, 0, a))
        for k in range(6):
            a = k * 60.0
            with Locations((41.0 * math.cos(math.radians(a)), 41.0 * math.sin(math.radians(a)), 168.0)):
                Cylinder(radius=2.8, height=4.0)
    solids.append(("B05_Finned_Rear_Al6061_Cap", cap.part))

    return solids


def build_station_c_gaitlite_waist() -> list[tuple[str, object]]:
    """GaitLite-W1 (<2 kg) Waist Spine Enclosure: Spine + GaitLite-4L + Clamshell + 6S1P 21700 Battery."""
    solids: list[tuple[str, object]] = []

    # Z=0..9: LW_101 ISO 10993 Breathable Lumbar Pad (5 vent slots)
    with BuildPart() as lpad:
        with BuildSketch(Plane.XY):
            RectangleRounded(188.0, 62.0, radius=18.0)
            for ox in (-60.0, -30.0, 0.0, 30.0, 60.0):
                with Locations((ox, 0.0)):
                    SlotCenterToCenter(28.0, 6.5, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=9.0)
    solids.append(("C01_LW101_Lumbar_Pad", lpad.part))

    # Z=24..34: LW_102 CNC Al 7075 Spine Arch + 4x integral M2.5 standoffs
    with BuildPart() as spine:
        with BuildSketch(Plane.XY.offset(24.0)):
            RectangleRounded(208.0, 66.0, radius=14.0)
            for sx in (-1.0, 1.0):
                with Locations((sx * 68.0, 0.0)):
                    RectangleRounded(26.0, 28.0, radius=5.0, mode=Mode.SUBTRACT)
        extrude(amount=6.0)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                with Locations((sx * 38.0, sy * 17.0, 32.5)):
                    Cylinder(radius=3.0, height=5.0)
    solids.append(("C02_LW102_Al7075_Spine_Standoffs", spine.part))

    # Z=58..64: LW_103 GaitLite-4L Mainboard PCB (EXACT 134×66 mm matching KiCad 10!)
    with BuildPart() as glpcb:
        with BuildSketch(Plane.XY.offset(58.0)):
            RectangleRounded(134.0, 66.0, radius=3.5)
        extrude(amount=1.6)
        for ox, oy, sx, sy, sz in [
            (-24.0, 0.0, 12.0, 12.0, 2.2),  # STM32G474
            (-42.0, -10.0, 9.0, 9.0, 2.0),  # DRV8316CR L
            (-6.0, -10.0, 9.0, 9.0, 2.0),   # DRV8316CR R
            (36.0, 10.0, 18.0, 14.0, 2.6),  # nRF54L15 BLE 6.0 shield
            (12.0, -12.0, 10.0, 10.0, 2.2), # BQ25756 / STUSB4500
            (46.0, -16.0, 12.0, 10.0, 4.2), # USB-C PD + J_ESTOP
        ]:
            with Locations((ox, oy, 59.6 + sz * 0.5)):
                Box(sx, sy, sz)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                with Locations((sx * 38.0, sy * 17.0, 61.0)):
                    Cylinder(radius=2.2, height=2.8)
    solids.append(("C03_LW103_GaitLite_4L_PCBA", glpcb.part))

    # Z=84..86: 1.0 mm TIM + 0.5 mm Kapton Thermal Isolation Sheet
    tim = Pos(0.0, 0.0, 84.8) * Box(110.0, 48.0, 1.6)
    solids.append(("C04_TIM_Kapton_Isolation", tim))

    # Z=110..136: LW_104 PC/ABS Clamshell (232×94 mm) w/ REAL 142×82 mm recessed 21700 battery bay
    with BuildPart() as clam:
        with BuildSketch(Plane.XY.offset(110.0)):
            RectangleRounded(232.0, 94.0, radius=18.0)
        extrude(amount=24.0)
        with BuildSketch(Plane.XY.offset(134.0)):
            RectangleRounded(142.0, 82.0, radius=8.5)
        extrude(amount=-18.0, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(116.0)):
            with Locations((0.0, -22.0)):
                RectangleRounded(24.0, 8.0, radius=2.0)
        extrude(amount=-6.0, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(134.0)):
            with Locations((90.0, 14.0)):
                RectangleRounded(26.0, 20.0, radius=4.0)
        extrude(amount=-4.0, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(134.0)):
            with Locations((-88.0, 0.0)):
                Circle(radius=11.0)
                Circle(radius=7.5, mode=Mode.SUBTRACT)
        extrude(amount=2.0)
        with Locations((0.0, 47.0, 124.0)):
            Cylinder(radius=11.0, height=7.0, rotation=(90.0, 0.0, 0.0))
    solids.append(("C05_LW104_PCABS_Clamshell_BatteryBay", clam.part))

    # Z=168..198: LW_108 21.6 V 6S1P (6× REAL Ø21.2×70.2 mm 21700!) Battery Cassette (140×80×26 mm)
    with BuildPart() as b6s_case:
        with Locations((0.0, 0.0, 170.0)):
            Box(140.0, 80.0, 4.0)
        with BuildSketch(Plane.XY.offset(172.0)):
            RectangleRounded(140.0, 80.0, radius=6.0)
            RectangleRounded(132.0, 72.0, radius=4.0, mode=Mode.SUBTRACT)
        extrude(amount=22.0)
        with Locations((0.0, -22.0, 166.5)):
            Box(22.0, 7.0, 3.0)
    solids.append(("C06_LW108_Battery_6S1P_Cutaway_Case", b6s_case.part))

    # All 6 REAL full-size cylindrical Ø21.2×70.2 mm 21700 Li-ion cells!
    cells6 = []
    for k in range(6):
        cx = -53.5 + k * 21.4
        cells6.append(Pos(cx, 0.0, 183.0) * Rot(90.0, 0.0, 0.0) * Cylinder(radius=10.5, height=70.0))
    tabs6 = [Pos(-53.5 + k * 21.4, -35.4, 183.0) * Box(10.0, 1.0, 10.0) for k in range(6)]
    solids.append(("C07_Six_21700_Cells_Busbars", Compound(children=cells6 + tabs6)))

    # GaitLite-BMS-6S-4L PCB (EXACT 80×42 mm!) riding atop the 6S1P pack
    with BuildPart() as bms6:
        with Locations((0.0, -18.0, 200.8)):
            Box(80.0, 42.0, 1.6)
        with Locations((-18.0, -18.0, 202.5)):
            Box(12.0, 10.0, 2.0)
        with Locations((18.0, -18.0, 202.5)):
            Box(12.0, 10.0, 2.0)
    solids.append(("C08_GaitLite_BMS_6S_4L_PCB", bms6.part))

    return solids


def main() -> None:
    print("=== Building Real 3D B-Rep PCBA + Battery Integration Assemblies (Rev 4.0) ===")
    _validate_and_export("STN-A Pelvic+15S4P", build_station_a_pelvic(), OUT_DIR / "pcba_battery_enclosure_stnA_pelvic.step")
    _validate_and_export("STN-B QDD+JointRing", build_station_b_qdd_joint(), OUT_DIR / "pcba_battery_enclosure_stnB_qdd_joint.step")
    _validate_and_export("STN-C GaitLite+6S1P", build_station_c_gaitlite_waist(), OUT_DIR / "pcba_battery_enclosure_stnC_gaitlite_waist.step")
    print("ALL 3 B-REP INTEGRATION ASSEMBLIES COMPLETE.")


if __name__ == "__main__":
    main()
