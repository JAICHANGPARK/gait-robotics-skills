from build123d import *

outer_l = 147.0
outer_w = 112.0
inner_l = 141.0
inner_w = 106.0
total_z = 33.5
wall = 3.0

with BuildPart() as base:
    Box(outer_l, outer_w, total_z - wall)
    with Locations((0, 0, wall)):
        Box(inner_l, inner_w, total_z, mode=Mode.SUBTRACT)
export_step(base.part, "enclosure_base.step")
