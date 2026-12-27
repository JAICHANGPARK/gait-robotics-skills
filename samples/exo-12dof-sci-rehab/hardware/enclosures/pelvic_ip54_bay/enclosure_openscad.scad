// Pelvic Central Backplane & 15S4P Battery IP54 Enclosure (OpenSCAD parametric preview)
outer_l = 147.0;
outer_w = 112.0;
inner_l = 141.0;
inner_w = 106.0;
wall = 3.0;
inner_z = 27.5;

module enclosure_base() {
  difference() {
    cube([outer_l, outer_w, inner_z + wall], center=false);
    translate([wall, wall, wall])
      cube([inner_l, inner_w, inner_z + 1], center=false);
  }
}
enclosure_base();
