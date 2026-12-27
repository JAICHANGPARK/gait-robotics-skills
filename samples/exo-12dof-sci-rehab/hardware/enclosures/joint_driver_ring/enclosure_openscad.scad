// Annular Hollow-Shaft Joint BLDC Driver Enclosure (OpenSCAD parametric preview)
$fn = 72;
outer_od = 90.0;
outer_id = 22.0;
inner_od = 85.0;
inner_id = 27.0;
wall = 2.5;
inner_z = 18.6;

module enclosure_base() {
  difference() {
    cylinder(h = inner_z + wall, d = outer_od);
    translate([0, 0, -1]) cylinder(h = inner_z + wall + 2, d = outer_id);
    translate([0, 0, wall]) difference() {
      cylinder(h = inner_z + 1, d = inner_od);
      cylinder(h = inner_z + 1, d = inner_id);
    }
  }
}
enclosure_base();
