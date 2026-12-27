// Auto-generated Parametric Wearable Exoskeleton Sizing & IP54 Shell Model
// Fit Range: 155-195 cm | Pelvis 310-430 | Thigh 360-480 | Shank 340-460 mm
$fn = 48;

pelvis_w = 355.0;
thigh_l  = 420.0;
shank_l  = 400.0;

module telescoping_limb(len_mm, od_outer, od_inner, n_detents=7) {
  // CFRP Outer Tube
  color([0.14, 0.16, 0.19])
    difference() {
      cylinder(h = len_mm * 0.56, d = od_outer);
      translate([0, 0, -1]) cylinder(h = len_mm * 0.58, d = od_outer - 6.4);
    }
  // Anodized Quick-Release Clamp Collar
  color([0.05, 0.55, 0.68])
    translate([0, 0, len_mm * 0.53])
      cylinder(h = 24, d = od_outer + 8);
  // Al 7075-T651 Inner Slider w/ Detent Holes
  color([0.78, 0.81, 0.85])
    translate([0, 0, len_mm * 0.42])
      difference() {
        cylinder(h = len_mm * 0.58, d = od_inner);
        for (k = [0:n_detents-1])
          translate([0, 0, 14 + k * 10]) rotate([0, 90, 0]) cylinder(h = od_inner + 4, d = 6.2, center = true);
      }
}

module joint_pod_shell(r_pod=52, w_pod=44) {
  color([0.95, 0.96, 0.98])
    rotate([0, 90, 0]) cylinder(h = w_pod, r = r_pod, center = true);
  color([0.06, 0.72, 0.92])
    rotate([0, 90, 0]) cylinder(h = w_pod + 2, r = r_pod * 0.62, center = true);
}

// Pelvis Dual-Rail Adjuster + Molded IP54 Backpack Shell
color([0.95, 0.96, 0.98]) translate([0, -70, 0]) cube([pelvis_w * 0.76, 78, 190], center = true);
color([0.76, 0.80, 0.84]) for (dz = [-55, 55]) translate([0, -12, dz]) rotate([0, 90, 0]) cylinder(h = pelvis_w, d = 24, center = true);

for (sx = [-1, 1]) {
  translate([sx * pelvis_w / 2, 0, 0]) {
    joint_pod_shell(52, 46);
    translate([0, 0, -thigh_l]) telescoping_limb(thigh_l, 36, 29.6);
    translate([0, 0, -thigh_l]) joint_pod_shell(48, 42);
    translate([0, 0, -thigh_l - shank_l]) telescoping_limb(shank_l, 32, 26.0);
    translate([0, 0, -thigh_l - shank_l]) joint_pod_shell(38, 36);
    // Carbon AFO Footplate
    color([0.12, 0.14, 0.16]) translate([0, 90, -thigh_l - shank_l - 42]) cube([96, 260, 8], center = true);
  }
}
