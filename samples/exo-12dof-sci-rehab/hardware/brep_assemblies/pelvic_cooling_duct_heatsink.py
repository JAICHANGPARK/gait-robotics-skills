#!/usr/bin/env python3
"""Parametric Build123d B-Rep assembly: ASM-100 Pelvic Cooling Duct,
16-fin Al6061 heatsink, 40x40x10 mm cooling fan, mounted PelvicHub-8L PCB,
TIM pads, lower PC/ABS shell with standoffs, and patient-side aerogel barrier.

Exports: pelvic_cooling_duct_heatsink.step
"""

from __future__ import annotations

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
    export_step,
)

OUT_STEP = Path(__file__).resolve().parent / "pelvic_cooling_duct_heatsink.step"


def build_assembly() -> list[tuple[str, object]]:
    # Coordinate convention:
    #   X: 0..160 mm (airflow intake at X=0 -> outward exhaust louvers at X=132..160)
    #   Y: -48..+48 mm (96 mm width)
    #   Z: 0 = patient skin contact face, rising +Z outward away from patient body

    solids: list[tuple[str, object]] = []

    # 1. Patient-side 2 mm Silica Aerogel + 2 mm Neoprene thermal barrier tray (Z = 0..4 mm)
    barrier = Pos(80.0, 0.0, 2.0) * Box(160.0, 96.0, 4.0)
    solids.append(("01_Aerogel_Neoprene_Skin_Barrier", barrier))

    # 2. Lower UL 94 V-0 PC/ABS Chassis Base + 6x M3 machined mounting standoffs (Z = 4..12 mm)
    base_plate = Pos(80.0, 0.0, 5.5) * Box(160.0, 96.0, 3.0)
    standoff_coords = [
        (22.0, -34.0), (80.0, -34.0), (138.0, -34.0),
        (22.0, +34.0), (80.0, +34.0), (138.0, +34.0),
    ]
    lower_chassis = base_plate
    # Perimeter side lip
    wall_l = Pos(80.0, -46.5, 9.5) * Box(160.0, 3.0, 5.0)
    wall_r = Pos(80.0, +46.5, 9.5) * Box(160.0, 3.0, 5.0)
    lower_chassis = lower_chassis + wall_l + wall_r
    for sx, sy in standoff_coords:
        boss = Pos(sx, sy, 9.5) * Cylinder(radius=3.5, height=5.0)
        hole = Pos(sx, sy, 9.5) * Cylinder(radius=1.6, height=6.0)
        lower_chassis = lower_chassis + boss - hole
    solids.append(("02_Lower_PCABS_Chassis_Standoffs", lower_chassis))

    # 3. PelvicHub-8L Mounted PCB (138 x 84 x 1.6 mm, Z = 12..13.6 mm) + key 3D component blocks
    pcb = Pos(80.0, 0.0, 12.8) * Box(138.0, 84.0, 1.6)
    for sx, sy in standoff_coords:
        pcb = pcb - (Pos(sx, sy, 12.8) * Cylinder(radius=1.6, height=3.0))
    # Component envelopes (MOSFET power stage, 4.7R regen dump resistor, STM32H7 MCU, XT60/M12/GH headers)
    mosfet_stage = Pos(45.0, 0.0, 14.8) * Box(30.0, 44.0, 2.4)
    regen_resistor = Pos(97.0, 0.0, 15.8) * Box(38.0, 36.0, 4.4)
    mcu_stage = Pos(134.0, 0.0, 14.3) * Box(16.0, 22.0, 1.4)
    xt60_conn = Pos(22.0, -24.0, 16.6) * Box(14.0, 16.0, 6.0)
    m12_conn = Pos(140.0, 26.0, 16.8) * Box(14.0, 14.0, 6.4)
    gh_headers = Pos(132.0, -26.0, 15.6) * Box(18.0, 8.0, 4.0)
    pcb_assy = pcb + mosfet_stage + regen_resistor + mcu_stage + xt60_conn + m12_conn + gh_headers
    solids.append(("03_PelvicHub_8L_Mounted_PCBA", pcb_assy))

    # 4. TIM Gap Pads (1.0 mm silicone thermal pads over MOSFET & Regen resistor)
    tim_mosfet = Pos(45.0, 0.0, 16.5) * Box(30.0, 44.0, 1.0)
    tim_regen = Pos(97.0, 0.0, 18.5) * Box(38.0, 36.0, 1.0)
    solids.append(("04_TIM_Gap_Pads", Compound([tim_mosfet, tim_regen])))

    # 5. Al6061-T6 16-Fin Extruded Heatsink (base Z = 19.0..23.0 mm, 16 fins Z = 23.0..41.0 mm)
    hs_base = Pos(84.0, 0.0, 21.0) * Box(132.0, 86.0, 4.0)
    heatsink = hs_base
    fin_count = 16
    fin_t = 1.5
    fin_h = 18.0
    fin_l = 132.0
    pitch = (86.0 - fin_t) / (fin_count - 1)
    y0 = -43.0 + 0.5 * fin_t
    for k in range(fin_count):
        fy = y0 + k * pitch
        heatsink = heatsink + (Pos(84.0, fy, 23.0 + 0.5 * fin_h) * Box(fin_l, fin_t, fin_h))
    # 4x M3 mounting counterbores at corners of baseplate
    for hx, hy in ((22.0, -34.0), (144.0, -34.0), (22.0, 34.0), (144.0, 34.0)):
        heatsink = heatsink - (Pos(hx, hy, 21.0) * Cylinder(radius=1.7, height=6.0))
    solids.append(("05_Al6061_16Fin_Heatsink", heatsink))

    # 6. 40x40x10 mm Cooling Fan Shroud + Impeller Hub + 7 Blades at intake (X = 0..10 mm)
    fan_outer = Pos(5.0, 0.0, 32.0) * Box(10.0, 40.0, 40.0)
    fan_bore = Pos(5.0, 0.0, 32.0) * Rot(0.0, 90.0, 0.0) * Cylinder(radius=17.5, height=12.0)
    fan_hub = Pos(5.0, 0.0, 32.0) * Rot(0.0, 90.0, 0.0) * Cylinder(radius=7.5, height=8.0)
    fan = (fan_outer - fan_bore) + fan_hub
    for b in range(7):
        ang = b * (360.0 / 7.0)
        blade = Pos(5.0, 0.0, 32.0) * Rot(ang, 0.0, 0.0) * Pos(0.0, 12.0, 0.0) * Rot(0.0, 28.0, 0.0) * Box(6.0, 9.5, 1.2)
        fan = fan + blade
    solids.append(("06_Cooling_Fan_40x40x10", fan))

    # 7. Vented Outer Duct Shroud with Intake Cutout & 5x 35-deg Outward Exhaust Louvers
    outer_box = Pos(80.0, 0.0, 34.0) * Box(160.0, 96.0, 44.0)
    inner_cav = Pos(80.0, 0.0, 32.5) * Box(154.0, 90.0, 41.0)
    shroud = outer_box - inner_cav
    # Left fan intake opening (X = 0)
    intake_cut = Pos(1.5, 0.0, 32.0) * Box(8.0, 38.0, 38.0)
    shroud = shroud - intake_cut
    # 5x 35-deg outward exhaust louver slots on top-right roof (X = 128..154 mm, Z = 54 mm)
    for i in range(5):
        lx_pos = 128.0 + i * 6.0
        slot = Pos(lx_pos, 0.0, 54.0) * Rot(0.0, -35.0, 0.0) * Box(3.2, 74.0, 14.0)
        shroud = shroud - slot
    # Right side exhaust opening (X = 160 mm)
    right_cut = Pos(158.5, 0.0, 38.0) * Box(8.0, 74.0, 24.0)
    shroud = shroud - right_cut
    solids.append(("07_Vented_Duct_Shroud_35deg_Louvers", shroud))

    return solids


def main() -> int:
    solids = build_assembly()
    shapes = []
    print("=== Build123d Pelvic Cooling Duct + Mounted PCB Stack ===")
    for name, shp in solids:
        valid = bool(shp.is_valid)
        vol_cm3 = float(shp.volume) / 1000.0
        print(f"  {name:<36} valid={valid}  vol={vol_cm3:7.2f} cm3")
        if not valid or vol_cm3 <= 0.0:
            raise RuntimeError(f"Invalid solid: {name} valid={valid} vol={vol_cm3}")
        shapes.append(shp)

    assy = Compound(children=shapes)
    OUT_STEP.parent.mkdir(parents=True, exist_ok=True)
    export_step(assy, str(OUT_STEP))
    size_kb = OUT_STEP.stat().st_size / 1024.0
    print(f"Exported STEP: {OUT_STEP} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
