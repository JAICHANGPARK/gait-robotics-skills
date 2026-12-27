#!/usr/bin/env python3
"""Parametric Wearable Exoskeleton Adjustable Sizing & Molded IP54 Shell CAD Generator.

Pure Python 3 standard library only — zero external dependencies.

Models & mechanically verifies:
  1. Pelvis Width Adjuster (310–430 mm, ±60 mm dual-rail telescoping slider, 10 mm detents)
     + Sculpted UL 94 V-0 PC/ABS IP54 Backpack Shell (PelvicHub-8L + quick-swap 48 V battery)
  2. Thigh Length Adjuster (360–480 mm, 120 mm stroke, CFRP T700 outer oval tube + Al 7075-T651
     keyed inner slider, Ø6 mm 17-4PH stainless detent pin, quick-release split clamp collar)
  3. Shank Length Adjuster (340–460 mm, 120 mm stroke, 10 mm detents, tibia cuff + AFO footplate)
  4. Molded Medical-White PC/ABS Outer Clamshells with IP54 silicone gaskets & LED light-pipe rings

Exports:
  - sizing_enclosure_spec.json
  - wearable_adjustable_exoskeleton.scad (parametric OpenSCAD assembly)
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class MechanismCheck:
    name: str
    range_mm: tuple[float, float]
    stroke_mm: float
    detent_pitch_mm: float
    min_overlap_mm: float
    pin_shear_sf: float
    euler_buckling_sf: float
    cable_slack_mm: float
    fit_class: str
    mass_g: float
    ok: bool


def _verify_telescope(
    name: str,
    l_min_mm: float,
    l_max_mm: float,
    od_mm: float,
    wall_mm: float,
    load_axial_n: float = 1200.0,
    pin_d_mm: float = 6.0,
    detent_pitch_mm: float = 10.0,
    min_overlap_mm: float = 85.0,
    cable_slack_mm: float = 140.0,
    mass_g: float = 420.0,
) -> MechanismCheck:
    # 17-4PH H900 stainless detent pin double shear strength (tau_y ≈ 690 MPa)
    tau_y_pa = 690.0e6
    a_pin_m2 = 2.0 * math.pi * ((pin_d_mm * 1e-3 / 2.0) ** 2)
    f_shear_max_n = tau_y_pa * a_pin_m2
    pin_sf = f_shear_max_n / max(load_axial_n, 1.0)

    # Al 7075-T651 inner slider Euler buckling (E = 71.7 GPa, K = 1.0 pinned)
    r_o = (od_mm * 1e-3) / 2.0
    r_i = max(r_o - wall_mm * 1e-3, 1e-3)
    i_m4 = (math.pi / 4.0) * (r_o ** 4 - r_i ** 4)
    l_m = l_max_mm * 1e-3
    p_cr = (math.pi ** 2) * 71.7e9 * i_m4 / (l_m ** 2)
    buck_sf = p_cr / max(load_axial_n, 1.0)

    stroke = l_max_mm - l_min_mm
    cable_ok = (cable_slack_mm == 0.0) or (cable_slack_mm >= stroke + 15.0)
    ok = (pin_sf >= 3.0 and buck_sf >= 3.0 and min_overlap_mm >= 40.0 and cable_ok)
    return MechanismCheck(
        name=name,
        range_mm=(l_min_mm, l_max_mm),
        stroke_mm=stroke,
        detent_pitch_mm=detent_pitch_mm,
        min_overlap_mm=min_overlap_mm,
        pin_shear_sf=round(pin_sf, 2),
        euler_buckling_sf=round(buck_sf, 2),
        cable_slack_mm=cable_slack_mm,
        fit_class="ISO 286 H7/g6 (0.025–0.055 mm)",
        mass_g=mass_g,
        ok=ok,
    )


def compute_wearable_sizing_spec(height_cm: float = 175.0, body_mass_kg: float = 85.0) -> dict[str, Any]:
    """Compute patient-fitted dimensions, telescoping safety factors, IP54 shells & mass budget."""
    h_scale = height_cm / 175.0
    load_n = body_mass_kg * 9.81 * 1.45  # 1.45x dynamic gait / stair peak factor

    pelvis = _verify_telescope("Pelvis_Width_DualRail", 310.0, 430.0, 28.0, 3.0, load_n * 0.7, 6.0, 5.0, 75.0, 140.0, 680.0)
    thigh = _verify_telescope("Thigh_CFRP_Al7075_Slider", 360.0, 480.0, 36.0, 3.2, load_n, 6.0, 10.0, 95.0, 140.0, 510.0)
    shank = _verify_telescope("Shank_CFRP_Al7075_Slider", 340.0, 460.0, 32.0, 3.0, load_n, 6.0, 10.0, 90.0, 140.0, 430.0)
    shoe_len = _verify_telescope("Shoe_Length_Telescopic_Sole", 220.0, 300.0, 22.0, 3.0, load_n * 0.65, 4.0, 5.0, 65.0, 100.0, 290.0)
    ankle_h = _verify_telescope("Ankle_Malleolus_Height_Stirrup", 65.0, 95.0, 24.0, 4.0, load_n, 5.0, 5.0, 42.0, 50.0, 115.0)
    shoe_w = _verify_telescope("Shoe_Forefoot_Width_Wings", 85.0, 112.0, 18.0, 3.0, load_n * 0.25, 4.0, 4.5, 40.0, 0.0, 95.0)

    # Molded medical-white PC/ABS UL 94 V-0 IP54 outer shell specs
    gasket_groove_mm = 1.60
    gasket_cord_mm = 2.15
    squeeze_pct = ((gasket_cord_mm - gasket_groove_mm) / gasket_cord_mm) * 100.0
    ip54_ok = (20.0 <= squeeze_pct <= 32.0)

    target_pelvis = max(310.0, min(430.0, round(355.0 * h_scale, 1)))
    target_thigh = max(360.0, min(480.0, round(420.0 * h_scale, 1)))
    target_shank = max(340.0, min(460.0, round(400.0 * h_scale, 1)))
    target_shoe_len = max(220.0, min(300.0, round(262.0 * h_scale, 1)))
    target_ankle_h = max(65.0, min(95.0, round(80.0 * h_scale, 1)))
    target_shoe_w = max(85.0, min(112.0, round(98.0 * h_scale, 1)))

    shell_specs = [
        {"part": "Pelvic_Backpack_IP54_Shell", "material": "UL 94 V-0 PC/ABS + 2.2mm wall", "size_mm": "295×190×78", "mass_g": 465.0, "houses": "PelvicHub-8L + Quick-Swap 48V 24Ah Pack"},
        {"part": "Hip_Knee_Ankle_Pod_Shells (×6)", "material": "Medical-White PC/ABS + Silicone Ring", "size_mm": "Ø106×44", "mass_g": 540.0, "houses": "QDD BLDC + 10:1 Gear + JointRing-6L"},
        {"part": "Ergonomic_Thigh_Shank_Cuffs (×4)", "material": "CF-Nylon Shell + TPU Breathable Liner", "size_mm": "165×110×65", "mass_g": 520.0, "houses": "Cam-Ratchet / Hook-and-Loop Straps + Soft Tissue Compliance"},
        {"part": "AFO_Footplate_Shell (×2)", "material": "CFRP T700 Leaf Spring + Rubber Sole", "size_mm": "220-300×85-112×23", "mass_g": 340.0, "houses": "FootGRF-4L 4-Pt Load-Cell + IMU"},
    ]

    adjusters = [pelvis, thigh, shank, shoe_len, ankle_h, shoe_w]
    all_ok = (all(a.ok for a in adjusters) and ip54_ok)
    return {
        "schema": "wearable_sizing_enclosure_v2",
        "patient_fit_range_cm": [155.0, 195.0],
        "shoe_eu_range": [35, 46],
        "requested_height_cm": height_cm,
        "requested_mass_kg": body_mass_kg,
        "target_dimensions_mm": {
            "pelvis_width": target_pelvis,
            "thigh_len": target_thigh,
            "shank_len": target_shank,
            "shoe_len": target_shoe_len,
            "ankle_height": target_ankle_h,
            "shoe_width": target_shoe_w,
        },
        "adjusters": [asdict(a) for a in adjusters],
        "enclosure_ip54": {
            "shell_material": "UL 94 V-0 Medical-White PC/ABS (2.2 mm nominal wall)",
            "gasket_type": "Shore 50A EPDM/Silicone O-Ring",
            "groove_depth_mm": gasket_groove_mm,
            "cord_dia_mm": gasket_cord_mm,
            "squeeze_pct": round(squeeze_pct, 1),
            "ip_rating": "IP54 (Splash & Dust Protected)",
            "ip54_ok": ip54_ok,
        },
        "shells": shell_specs,
        "total_structure_and_shell_mass_kg": round((pelvis.mass_g + 2 * (thigh.mass_g + shank.mass_g + shoe_len.mass_g + ankle_h.mass_g + shoe_w.mass_g) + sum(s["mass_g"] for s in shell_specs)) / 1000.0, 2),
        "all_checks_ok": all_ok,
    }


def export_openscad(spec: dict[str, Any], path: Path) -> None:
    d = spec["target_dimensions_mm"]
    scad = f"""// Auto-generated Parametric Wearable Exoskeleton Sizing & IP54 Shell Model
// Fit Range: 155-195 cm | Pelvis 310-430 | Thigh 360-480 | Shank 340-460 mm
$fn = 48;

pelvis_w = {d['pelvis_width']};
thigh_l  = {d['thigh_len']};
shank_l  = {d['shank_len']};

module telescoping_limb(len_mm, od_outer, od_inner, n_detents=7) {{
  // CFRP Outer Tube
  color([0.14, 0.16, 0.19])
    difference() {{
      cylinder(h = len_mm * 0.56, d = od_outer);
      translate([0, 0, -1]) cylinder(h = len_mm * 0.58, d = od_outer - 6.4);
    }}
  // Anodized Quick-Release Clamp Collar
  color([0.05, 0.55, 0.68])
    translate([0, 0, len_mm * 0.53])
      cylinder(h = 24, d = od_outer + 8);
  // Al 7075-T651 Inner Slider w/ Detent Holes
  color([0.78, 0.81, 0.85])
    translate([0, 0, len_mm * 0.42])
      difference() {{
        cylinder(h = len_mm * 0.58, d = od_inner);
        for (k = [0:n_detents-1])
          translate([0, 0, 14 + k * 10]) rotate([0, 90, 0]) cylinder(h = od_inner + 4, d = 6.2, center = true);
      }}
}}

module joint_pod_shell(r_pod=52, w_pod=44) {{
  color([0.95, 0.96, 0.98])
    rotate([0, 90, 0]) cylinder(h = w_pod, r = r_pod, center = true);
  color([0.06, 0.72, 0.92])
    rotate([0, 90, 0]) cylinder(h = w_pod + 2, r = r_pod * 0.62, center = true);
}}

// Pelvis Dual-Rail Adjuster + Molded IP54 Backpack Shell
color([0.95, 0.96, 0.98]) translate([0, -70, 0]) cube([pelvis_w * 0.76, 78, 190], center = true);
color([0.76, 0.80, 0.84]) for (dz = [-55, 55]) translate([0, -12, dz]) rotate([0, 90, 0]) cylinder(h = pelvis_w, d = 24, center = true);

for (sx = [-1, 1]) {{
  translate([sx * pelvis_w / 2, 0, 0]) {{
    joint_pod_shell(52, 46);
    translate([0, 0, -thigh_l]) telescoping_limb(thigh_l, 36, 29.6);
    translate([0, 0, -thigh_l]) joint_pod_shell(48, 42);
    translate([0, 0, -thigh_l - shank_l]) telescoping_limb(shank_l, 32, 26.0);
    translate([0, 0, -thigh_l - shank_l]) joint_pod_shell(38, 36);
    // Carbon AFO Footplate
    color([0.12, 0.14, 0.16]) translate([0, 90, -thigh_l - shank_l - 42]) cube([96, 260, 8], center = true);
  }}
}}
"""
    path.write_text(scad, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Parametric Wearable Exoskeleton Sizing & Molded IP54 Shell CAD Generator.")
    ap.add_argument("--height-cm", type=float, default=175.0)
    ap.add_argument("--mass-kg", type=float, default=85.0)
    ap.add_argument("--out-dir", type=str, default=None)
    args = ap.parse_args()
    spec = compute_wearable_sizing_spec(height_cm=args.height_cm, body_mass_kg=args.mass_kg)
    if args.out_dir:
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "sizing_enclosure_spec.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
        export_openscad(spec, out / "wearable_adjustable_exoskeleton.scad")
    print(json.dumps(spec, indent=2))


if __name__ == "__main__":
    main()
