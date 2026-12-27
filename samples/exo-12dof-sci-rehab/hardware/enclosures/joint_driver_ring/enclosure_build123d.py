from build123d import *

outer_od = 90.0
outer_id = 22.0
inner_od = 85.0
inner_id = 27.0
total_z = 23.6
wall = 2.5

with BuildPart() as base:
    Cylinder(radius=outer_od / 2.0, height=total_z - wall)
    Cylinder(radius=outer_id / 2.0, height=total_z, mode=Mode.SUBTRACT)
    with Locations((0, 0, wall)):
        Cylinder(radius=inner_od / 2.0, height=total_z, mode=Mode.SUBTRACT)
        Cylinder(radius=inner_id / 2.0, height=total_z, mode=Mode.ADD)
        Cylinder(radius=outer_id / 2.0, height=total_z, mode=Mode.SUBTRACT)
export_step(base.part, "enclosure_base.step")
