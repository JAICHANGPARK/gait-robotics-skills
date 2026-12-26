#!/usr/bin/env python3
"""ECAD-MCAD PCB enclosure CAD & factory DFM/DFA generator.

Python 3 standard library only.
Exports per enclosure:
  - enclosure_dfm_dfa_spec.json   (tolerances, stack-up, O-ring, Poka-Yoke, DFM/DFA checks)
  - enclosure_build123d.py        (B-Rep .STEP generator for cad plugin / Build123d)
  - enclosure_openscad.scad       (parametric OpenSCAD preview / .STL export)
  - enclosure_blender_bpy.py      (safe Blender bpy preview, no read_factory_settings)
  - FACTORY_ASSEMBLY_SOP.md       (workstation SOP, torque specs, EOL QC)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

SCREW_SPECS: dict[str, dict[str, float]] = {
    "M2.5": {"d_mm": 2.5, "head_d_mm": 4.5, "boss_od_mm": 5.4, "torque_nm": 0.45, "driver_bit": 0.0},
    "M3": {"d_mm": 3.0, "head_d_mm": 5.5, "boss_od_mm": 6.5, "torque_nm": 0.70, "driver_bit": 0.0},
}

ENCLOSURE_PRESETS: dict[str, dict[str, Any]] = {
    "annular_joint_driver_case": {
        "name": "Annular Hollow-Shaft Joint BLDC Driver Enclosure",
        "shape": "annular",
        "pcb_od_mm": 84.0,
        "pcb_id_mm": 28.0,
        "pcb_thickness_mm": 1.6,
        "top_comp_z_mm": 11.0,
        "bottom_comp_z_mm": 2.5,
        "standoff_mm": 4.0,
        "top_headroom_mm": 2.0,
        "wall_mm": 2.5,
        "xy_clearance_mm": 0.5,
        "material": "Al 7075-T651 base (heatsink) + UL 94 V-0 PC/ABS outer cap",
        "density_kg_m3": 1850.0,  # Effective hybrid average
        "process": "cnc_and_molded_cap",
        "draft_angle_deg": 2.0,
        "internal_fillet_mm": 2.0,
        "ip_rating": "IP54",
        "screw_size": "M3",
        "screw_count": 6,
        "driver_radial_clearance_mm": 13.0,
        "single_fastener_family": True,
        "unidirectional_z_assembly": True,
        "o_ring_cord_mm": 1.5,
        "o_ring_groove_depth_mm": 1.18,
        "thermal_gap_pad_mm": 2.0,
        "thermal_pad_compressed_mm": 1.5,
        "cutouts": ["HOLLOW_BORE_24MM", "BUS_ETHERCAT_IN_OUT", "ENC_SPI_LOCKING"],
    },
    "pelvic_ip54_backplane_battery_case": {
        "name": "Pelvic Central Backplane & 15S4P Battery IP54 Enclosure",
        "shape": "box",
        "pcb_len_mm": 140.0,
        "pcb_wid_mm": 105.0,
        "pcb_thickness_mm": 2.0,
        "top_comp_z_mm": 18.0,
        "bottom_comp_z_mm": 3.0,
        "standoff_mm": 5.0,
        "top_headroom_mm": 2.5,
        "wall_mm": 3.0,
        "xy_clearance_mm": 0.5,
        "material": "UL 94 V-0 PC/ABS (Injection Molded)",
        "density_kg_m3": 1180.0,
        "process": "injection_molding",
        "draft_angle_deg": 2.0,
        "internal_fillet_mm": 2.5,
        "ip_rating": "IP54",
        "screw_size": "M3",
        "screw_count": 6,
        "driver_radial_clearance_mm": 13.5,
        "single_fastener_family": True,
        "unidirectional_z_assembly": True,
        "o_ring_cord_mm": 2.0,
        "o_ring_groove_depth_mm": 1.55,
        "thermal_gap_pad_mm": 2.0,
        "thermal_pad_compressed_mm": 1.5,
        "cutouts": ["XT90_BAT", "ETHERCAT_M12", "ESTOP_DUAL_NC", "CHARGER_2XMOPP_INTERLOCK", "SWD_SEALED_CAP"],
    },
    "lightweight_waist_qdd_case": {
        "name": "Lightweight Daily Hip QDD Waist PCB Enclosure (<3 kg)",
        "shape": "box",
        "pcb_len_mm": 92.0,
        "pcb_wid_mm": 56.0,
        "pcb_thickness_mm": 1.6,
        "top_comp_z_mm": 9.5,
        "bottom_comp_z_mm": 2.0,
        "standoff_mm": 4.0,
        "top_headroom_mm": 2.0,
        "wall_mm": 2.2,
        "xy_clearance_mm": 0.5,
        "material": "UL 94 V-0 PC/ABS (Injection Molded)",
        "density_kg_m3": 1180.0,
        "process": "injection_molding",
        "draft_angle_deg": 2.0,
        "internal_fillet_mm": 2.0,
        "ip_rating": "IP42",
        "screw_size": "M2.5",
        "screw_count": 4,
        "driver_radial_clearance_mm": 11.0,
        "single_fastener_family": True,
        "unidirectional_z_assembly": True,
        "o_ring_cord_mm": 1.5,
        "o_ring_groove_depth_mm": 1.20,
        "thermal_gap_pad_mm": 1.5,
        "thermal_pad_compressed_mm": 1.15,
        "cutouts": ["XT30_BAT", "CANFD_JST_GH", "USB_C_SEALED", "POWER_BTN"],
    },
}


def evaluate_enclosure_dfm_dfa(cfg: dict[str, Any]) -> dict[str, Any]:
    """Evaluate ECAD-MCAD tolerances, DFM molding/CNC checks, IP54 O-ring & factory DFA gates."""
    screw = SCREW_SPECS[cfg["screw_size"]]
    wall = float(cfg["wall_mm"])
    clr = float(cfg["xy_clearance_mm"])
    standoff = float(cfg["standoff_mm"])
    bottom_comp = float(cfg["bottom_comp_z_mm"])
    pcb_t = float(cfg["pcb_thickness_mm"])
    top_comp = float(cfg["top_comp_z_mm"])
    headroom = float(cfg["top_headroom_mm"])

    inner_z = standoff + pcb_t + top_comp + headroom
    outer_z = inner_z + 2.0 * wall

    if cfg["shape"] == "annular":
        inner_od = float(cfg["pcb_od_mm"]) + 2.0 * clr
        inner_id = max(4.0, float(cfg["pcb_id_mm"]) - 2.0 * clr)
        outer_od = inner_od + 2.0 * wall
        outer_id = max(2.0, inner_id - 2.0 * wall)
        outer_dims = {"outer_od_mm": round(outer_od, 2), "outer_id_mm": round(outer_id, 2), "outer_z_mm": round(outer_z, 2)}
        inner_dims = {"inner_od_mm": round(inner_od, 2), "inner_id_mm": round(inner_id, 2), "inner_z_mm": round(inner_z, 2)}
        # Shell volume approximation (top + bottom annuli + outer/inner cylinders)
        vol_mm3 = (
            2.0 * wall * (math.pi / 4.0) * (outer_od**2 - outer_id**2)
            + inner_z * math.pi * (outer_od + inner_od) * 0.5 * wall
            + inner_z * math.pi * (outer_id + inner_id) * 0.5 * wall
        )
        r_pin = 0.5 * (0.5 * (cfg["pcb_od_mm"] + cfg["pcb_id_mm"]))
        poka_yoke_pins = [
            {"id": "PY1", "x_mm": round(r_pin, 2), "y_mm": 0.0, "d_mm": 3.0},
            {"id": "PY2", "x_mm": round(-r_pin * math.cos(math.radians(22.0)), 2), "y_mm": round(r_pin * math.sin(math.radians(22.0)), 2), "d_mm": 3.0},
        ]
    else:
        inner_l = float(cfg["pcb_len_mm"]) + 2.0 * clr
        inner_w = float(cfg["pcb_wid_mm"]) + 2.0 * clr
        outer_l = inner_l + 2.0 * wall
        outer_w = inner_w + 2.0 * wall
        outer_dims = {"outer_len_mm": round(outer_l, 2), "outer_wid_mm": round(outer_w, 2), "outer_z_mm": round(outer_z, 2)}
        inner_dims = {"inner_len_mm": round(inner_l, 2), "inner_wid_mm": round(inner_w, 2), "inner_z_mm": round(inner_z, 2)}
        vol_mm3 = (
            outer_l * outer_w * outer_z
            - inner_l * inner_w * inner_z
        )
        hx = float(cfg["pcb_len_mm"]) * 0.5 - 5.0
        hy = float(cfg["pcb_wid_mm"]) * 0.5 - 5.0
        # Intentionally asymmetric in Y so 180-deg reversed PCB fails to seat!
        poka_yoke_pins = [
            {"id": "PY1", "x_mm": round(-hx, 2), "y_mm": round(-hy, 2), "d_mm": 3.0},
            {"id": "PY2", "x_mm": round(hx, 2), "y_mm": round(hy - 8.0, 2), "d_mm": 3.0},
        ]

    shell_mass_g = (vol_mm3 * 1e-9) * float(cfg["density_kg_m3"]) * 1e3
    o_cord = float(cfg["o_ring_cord_mm"])
    o_depth = float(cfg["o_ring_groove_depth_mm"])
    o_squeeze_pct = ((o_cord - o_depth) / max(o_cord, 1e-6)) * 100.0
    o_groove_width_mm = round(o_cord * 1.30, 2)

    pad_free = float(cfg["thermal_gap_pad_mm"])
    pad_comp = float(cfg["thermal_pad_compressed_mm"])
    pad_squeeze_pct = ((pad_free - pad_comp) / max(pad_free, 1e-6)) * 100.0

    is_molded = "mold" in str(cfg["process"]).lower()
    checks = {
        "pcb_xy_clearance_ok": clr >= 0.3,
        "bottom_standoff_ok": standoff >= (bottom_comp + 1.0),
        "top_headroom_ok": headroom >= 1.5,
        "wall_thickness_ok": 2.0 <= wall <= 4.0,
        "draft_angle_ok": (not is_molded) or float(cfg["draft_angle_deg"]) >= 1.5,
        "internal_fillet_ok": float(cfg["internal_fillet_mm"]) >= 1.5,
        "o_ring_squeeze_15_25_pct_ok": 15.0 <= o_squeeze_pct <= 25.0,
        "thermal_pad_squeeze_15_35_pct_ok": 15.0 <= pad_squeeze_pct <= 35.0,
        "driver_tool_clearance_ok": float(cfg["driver_radial_clearance_mm"]) >= 2.2 * screw["head_d_mm"],
        "single_fastener_family_ok": bool(cfg["single_fastener_family"]),
        "unidirectional_z_dfa_ok": bool(cfg["unidirectional_z_assembly"]),
    }

    # Estimate factory assembly cycle time (s/unit)
    est_assembly_s = 25.0 + 6.0 * int(cfg["screw_count"]) + 4.0 * len(cfg["cutouts"])

    return {
        "schema": "pcb_enclosure_dfm_dfa_spec_v1",
        "name": cfg["name"],
        "shape": cfg["shape"],
        "material": cfg["material"],
        "process": cfg["process"],
        "ip_rating": cfg["ip_rating"],
        "inner_dims": inner_dims,
        "outer_dims": outer_dims,
        "z_stack_mm": {
            "bottom_wall": wall,
            "standoff": standoff,
            "pcb_thickness": pcb_t,
            "top_components": top_comp,
            "top_headroom": headroom,
            "top_wall": wall,
            "total_outer_z": round(outer_z, 2),
        },
        "sealing_and_thermal": {
            "o_ring_cord_mm": o_cord,
            "o_ring_groove_depth_mm": o_depth,
            "o_ring_groove_width_mm": o_groove_width_mm,
            "o_ring_squeeze_pct": round(o_squeeze_pct, 1),
            "thermal_gap_pad_free_mm": pad_free,
            "thermal_gap_pad_compressed_mm": pad_comp,
            "thermal_pad_squeeze_pct": round(pad_squeeze_pct, 1),
        },
        "factory_dfa": {
            "screw_size": cfg["screw_size"],
            "screw_count": cfg["screw_count"],
            "torque_spec_nm": screw["torque_nm"],
            "boss_od_mm": screw["boss_od_mm"],
            "poka_yoke_pins": poka_yoke_pins,
            "cutouts": cfg["cutouts"],
            "est_shell_mass_g": round(shell_mass_g, 1),
            "est_factory_assembly_time_s": round(est_assembly_s, 1),
        },
        "checks": checks,
        "all_dfm_dfa_ok": all(checks.values()),
    }


def export_enclosure_cad_package(out_dir: str | Path, spec: dict[str, Any]) -> list[str]:
    """Export JSON spec, Build123d .py (.STEP), OpenSCAD .scad, Blender bpy & Factory SOP."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1. JSON
    jp = out / "enclosure_dfm_dfa_spec.json"
    jp.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    od = spec["outer_dims"]
    ind = spec["inner_dims"]
    z = spec["z_stack_mm"]
    st = spec["sealing_and_thermal"]
    dfa = spec["factory_dfa"]

    if spec["shape"] == "annular":
        b123_body = f"""from build123d import *

outer_od = {od['outer_od_mm']}
outer_id = {od['outer_id_mm']}
inner_od = {ind['inner_od_mm']}
inner_id = {ind['inner_id_mm']}
total_z = {z['total_outer_z']}
wall = {z['bottom_wall']}

with BuildPart() as base:
    Cylinder(radius=outer_od / 2.0, height=total_z - wall)
    Cylinder(radius=outer_id / 2.0, height=total_z, mode=Mode.SUBTRACT)
    with Locations((0, 0, wall)):
        Cylinder(radius=inner_od / 2.0, height=total_z, mode=Mode.SUBTRACT)
        Cylinder(radius=inner_id / 2.0, height=total_z, mode=Mode.ADD)
        Cylinder(radius=outer_id / 2.0, height=total_z, mode=Mode.SUBTRACT)
export_step(base.part, "enclosure_base.step")
"""
        scad_body = f"""// {spec['name']} (OpenSCAD parametric preview)
$fn = 72;
outer_od = {od['outer_od_mm']};
outer_id = {od['outer_id_mm']};
inner_od = {ind['inner_od_mm']};
inner_id = {ind['inner_id_mm']};
wall = {z['bottom_wall']};
inner_z = {ind['inner_z_mm']};

module enclosure_base() {{
  difference() {{
    cylinder(h = inner_z + wall, d = outer_od);
    translate([0, 0, -1]) cylinder(h = inner_z + wall + 2, d = outer_id);
    translate([0, 0, wall]) difference() {{
      cylinder(h = inner_z + 1, d = inner_od);
      cylinder(h = inner_z + 1, d = inner_id);
    }}
  }}
}}
enclosure_base();
"""
        bpy_body = f"""# Safe Blender Lab MCP / bpy preview script (non-destructive to active scene add-ons)
import bpy
import math

outer_r = {od['outer_od_mm'] / 2000.0:.6f}
inner_r = {od['outer_id_mm'] / 2000.0:.6f}
h_m = {z['total_outer_z'] / 1000.0:.6f}

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=outer_r, depth=h_m, location=(0.0, 0.0, h_m / 2.0))
shell = bpy.context.active_object
shell.name = "PCB_Enclosure_Annular"
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=inner_r, depth=h_m * 1.4, location=(0.0, 0.0, h_m / 2.0))
bore = bpy.context.active_object
mod = shell.modifiers.new(name="HollowBore", type="BOOLEAN")
mod.operation = "DIFFERENCE"
mod.object = bore
bpy.context.view_layer.objects.active = shell
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(bore, do_unlink=True)
"""
    else:
        b123_body = f"""from build123d import *

outer_l = {od['outer_len_mm']}
outer_w = {od['outer_wid_mm']}
inner_l = {ind['inner_len_mm']}
inner_w = {ind['inner_wid_mm']}
total_z = {z['total_outer_z']}
wall = {z['bottom_wall']}

with BuildPart() as base:
    Box(outer_l, outer_w, total_z - wall)
    with Locations((0, 0, wall)):
        Box(inner_l, inner_w, total_z, mode=Mode.SUBTRACT)
export_step(base.part, "enclosure_base.step")
"""
        scad_body = f"""// {spec['name']} (OpenSCAD parametric preview)
outer_l = {od['outer_len_mm']};
outer_w = {od['outer_wid_mm']};
inner_l = {ind['inner_len_mm']};
inner_w = {ind['inner_wid_mm']};
wall = {z['bottom_wall']};
inner_z = {ind['inner_z_mm']};

module enclosure_base() {{
  difference() {{
    cube([outer_l, outer_w, inner_z + wall], center=false);
    translate([wall, wall, wall])
      cube([inner_l, inner_w, inner_z + 1], center=false);
  }}
}}
enclosure_base();
"""
        bpy_body = f"""# Safe Blender Lab MCP / bpy preview script (non-destructive to active scene add-ons)
import bpy

outer_l = {od['outer_len_mm'] / 1000.0:.6f}
outer_w = {od['outer_wid_mm'] / 1000.0:.6f}
total_z = {z['total_outer_z'] / 1000.0:.6f}

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, total_z / 2.0))
shell = bpy.context.active_object
shell.name = "PCB_Enclosure_Box"
shell.scale = (outer_l, outer_w, total_z)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
"""

    b123_path = out / "enclosure_build123d.py"
    b123_path.write_text(b123_body, encoding="utf-8")

    scad_path = out / "enclosure_openscad.scad"
    scad_path.write_text(scad_body, encoding="utf-8")

    bpy_path = out / "enclosure_blender_bpy.py"
    bpy_path.write_text(bpy_body, encoding="utf-8")

    pins_md = "\n".join(f"  - `{p['id']}`: `(x={p['x_mm']} mm, y={p['y_mm']} mm, Ø{p['d_mm']} mm)`" for p in dfa["poka_yoke_pins"])
    sop = f"""# Factory Assembly SOP — {spec['name']}

- **Material / Process:** `{spec['material']}` (`{spec['process']}`)
- **Ingress / Mass / Cycle Time:** **`{spec['ip_rating']}`** · `{dfa['est_shell_mass_g']} g` est. · **`{dfa['est_factory_assembly_time_s']} s/unit`**
- **Fastener Standard:** Single family — `{dfa['screw_count']}× {dfa['screw_size']}` Torx @ **`{dfa['torque_spec_nm']} N·m`** (boss `OD {dfa['boss_od_mm']} mm`)

## Unidirectional `+Z` Assembly Sequence
1. Inspect base enclosure, molded/CNC cutouts (`{", ".join(dfa['cutouts'])}`), and brass inserts.
2. Seat silicone O-ring (`Ø{st['o_ring_cord_mm']} mm`) into groove (`{st['o_ring_groove_depth_mm']} mm D × {st['o_ring_groove_width_mm']} mm W` → **`{st['o_ring_squeeze_pct']}%` squeeze**).
3. Place thermal gap pad (`{st['thermal_gap_pad_free_mm']} mm` → `{st['thermal_gap_pad_compressed_mm']} mm`, **`{st['thermal_pad_squeeze_pct']}%` compression**) on MOSFET thermal boss.
4. Drop PCB vertically onto **asymmetric Poka-Yoke datum pins** (prevents `180°` reverse error):
{pins_md}
5. Lower top lid vertically (no side screws), drive `{dfa['screw_count']}× {dfa['screw_size']}` in cross-pattern to **`{dfa['torque_spec_nm']} N·m`**, apply torque-stripe paint.
6. **EOL QC Gate:** Continuity/short check, `2×MOPP` hi-pot (if charger port present), SWD/SPI self-test, hardware E-Stop/STO trip, and barcode/UDI log.
"""
    sop_path = out / "FACTORY_ASSEMBLY_SOP.md"
    sop_path.write_text(sop, encoding="utf-8")

    return [str(jp), str(b123_path), str(scad_path), str(bpy_path), str(sop_path)]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate PCB-matched enclosure CAD scripts & factory DFM/DFA SOP.")
    p.add_argument("--preset", choices=sorted(ENCLOSURE_PRESETS), default="pelvic_ip54_backplane_battery_case")
    p.add_argument("--out-dir", default="")
    p.add_argument("--demo", action="store_true")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        out = {k: evaluate_enclosure_dfm_dfa(v) for k, v in ENCLOSURE_PRESETS.items()}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return
    spec = evaluate_enclosure_dfm_dfa(ENCLOSURE_PRESETS[args.preset])
    if args.out_dir:
        files = export_enclosure_cad_package(args.out_dir, spec)
        print(json.dumps({"preset": args.preset, "all_dfm_dfa_ok": spec["all_dfm_dfa_ok"], "exported_files": files}, indent=2))
    else:
        print(json.dumps(spec, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
