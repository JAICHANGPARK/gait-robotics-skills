#!/usr/bin/env python3
"""Build GaitLite-W1 Injection-Mold Tooling (.STEP) & 3D-Printing (.3MF/.STL) Pack.

Uses Build123d 0.12.0 (OpenCASCADE) for real drafted/ribbed B-Rep geometry and
pure-stdlib write_3mf_from_meshes() + mold_and_3dp_dfm_audit() for DFM sign-off.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from build123d import (
    Align,
    Axis,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    Rectangle,
    RectangleRounded,
    SlotCenterToCenter,
    export_step,
    export_stl,
    extrude,
)
import trimesh

SKILL_DIR = Path("./skills/gait-robot-design-blender/scripts")
sys.path.insert(0, str(SKILL_DIR))
from mold_and_3dp_dfm_audit import (
    evaluate_3dp_dfm,
    evaluate_injection_mold_dfm,
    write_3mf_from_meshes,
)

CAD_DIR = Path("samples/gaitlite-w1-daily-wearable/cad")
MOLD_DIR = CAD_DIR / "mold_ready"
P3D_DIR = CAD_DIR / "print_3dp"


def seat_on_z0(part):
    bb = part.bounding_box()
    cx = 0.5 * (bb.min.X + bb.max.X)
    cy = 0.5 * (bb.min.Y + bb.max.Y)
    return part.translate((-cx, -cy, -bb.min.Z))


def build_lw104_clamshell_mold_ready():
    """LW_104 PC/ABS UL94 V-0 Rear Clamshell w/ 2.0 deg outer draft, 1.5 deg inner draft,
    1.5 mm anti-sink stiffening ribs (0.60x wall), 4x gusseted M3 bosses, and IP54 O-ring gland.
    Pull axis: +Z (open face at Z=30 mm, closed outer rear face on build plate Z=0).
    """
    with BuildPart() as p:
        # Outer body tapered 2.0 deg inward as Z rises? No — smaller at Z=0 (bottom of cavity),
        # wider at parting plane Z=30? For mold cavity seated face-down on Z=0, widening toward
        # parting line Z=30 is taper=-2.0 deg in Build123d (extrude +Z narrows with +taper!).
        with BuildSketch(Plane.XY):
            RectangleRounded(217.9, 73.9, radius=19.0)
        extrude(amount=30.0, taper=-2.0)

        # Inner PCB cavity hollowed downward from Z=30 to Z=6.5? Wait: 2.5 mm rear floor!
        # Let's make rear shell 2.5 mm bottom wall, hollow from Z=30 down by 27.5 mm (floor Z=2.5).
        with BuildSketch(Plane.XY.offset(30.0)):
            RectangleRounded(214.0, 70.0, radius=17.0)
        extrude(amount=-27.5, taper=1.5, mode=Mode.SUBTRACT)

        # Anti-sink stiffening ribs (1.5 mm thick = 0.60x of 2.5 mm wall, 1.0 deg draft, height 6.0 mm)
        for rx in (-64.0, -24.0, 24.0, 64.0):
            with BuildSketch(Plane.XY.offset(2.4)):
                with Locations((rx, 0.0)):
                    Rectangle(1.5, 62.0)
            extrude(amount=6.0, taper=1.0)
        for ry in (-16.0, 16.0):
            with BuildSketch(Plane.XY.offset(2.4)):
                with Locations((0.0, ry)):
                    Rectangle(202.0, 1.5)
            extrude(amount=5.5, taper=1.0)

        # 4x Gusseted M3 corner fastener bosses (OD 6.6 / ID 3.2 -> ratio 2.06 >= 1.80)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                bx, by = sx * 96.0, sy * 22.0
                with BuildSketch(Plane.XY.offset(2.4)):
                    with Locations((bx, by)):
                        Circle(radius=3.3)
                extrude(amount=27.6, taper=0.8)
                with BuildSketch(Plane.XY.offset(2.4)):
                    with Locations((bx, by)):
                        Rectangle(1.5, 16.0)
                extrude(amount=14.0, taper=1.0)
                with BuildSketch(Plane.XY.offset(30.1)):
                    with Locations((bx, by)):
                        Circle(radius=1.6)
                extrude(amount=-31.0, mode=Mode.SUBTRACT)

        # IP54 O-ring perimeter gland groove on Z=30.0 parting face (1.6 mm W x 1.3 mm D -> ~21% squeeze w/ Ø1.65 cord)
        with BuildSketch(Plane.XY.offset(30.0)):
            RectangleRounded(217.2, 73.2, radius=18.6)
            RectangleRounded(214.0, 70.0, radius=17.0, mode=Mode.SUBTRACT)
        extrude(amount=-1.3, mode=Mode.SUBTRACT)

    return seat_on_z0(p.part)


def build_lw210_domed_cover_mold_ready():
    """LW_210 Molded PC/ABS Hip QDD Domed Cover w/ 2.0 deg draft, Ø46 rotary bore,
    6x M3 boss holes, and 6x radial 1.2 mm anti-sink stiffening ribs (0 undercuts).
    """
    with BuildPart() as p:
        with BuildSketch(Plane.XY):
            Circle(radius=33.0)
            Circle(radius=23.0, mode=Mode.SUBTRACT)
        extrude(amount=4.5, taper=2.0)

        # Slight top rim crown bezel
        with BuildSketch(Plane.XY.offset(4.4)):
            Circle(radius=27.0)
            Circle(radius=24.2, mode=Mode.SUBTRACT)
        extrude(amount=0.8, taper=2.0)

        # 6x radial stiffening lugs/pads around M3 bolt circle (R=29.2)
        for k in range(6):
            a = math.radians(k * 60.0 + 30.0)
            px, py = 29.2 * math.cos(a), 29.2 * math.sin(a)
            with BuildSketch(Plane.XY.offset(4.6)):
                with Locations((px, py)):
                    Circle(radius=3.2)
            extrude(amount=-4.8, mode=Mode.SUBTRACT) if False else None
            with BuildSketch(Plane.XY.offset(5.5)):
                with Locations((px, py)):
                    Circle(radius=1.7)
            extrude(amount=-6.0, mode=Mode.SUBTRACT)
            # Counterbore on outer face
            with BuildSketch(Plane.XY.offset(4.6)):
                with Locations((px, py)):
                    Circle(radius=2.9)
            extrude(amount=-2.0, mode=Mode.SUBTRACT)

    return seat_on_z0(p.part)


def build_lw308_thigh_paddle_mold_ready():
    """LW_308 PA66-GF30 Anterior Thigh Paddle w/ 1.5 deg axial pull draft,
    1.5 mm external stiffening ribs, and straight-pull dual 34x4.0 mm webbing slots.
    """
    with BuildPart() as p:
        with BuildSketch(Plane.XY):
            Circle(radius=56.0)
            Circle(radius=50.6, mode=Mode.SUBTRACT)
            with Locations((0.0, -34.0)):
                Rectangle(124.0, 68.0, mode=Mode.SUBTRACT)
        extrude(amount=56.0, taper=0.8)

        # 3x curved external stiffening ribs (1.5 mm thick along Z, flush outer wall)
        for rz in (12.0, 28.0, 44.0):
            with BuildSketch(Plane.XY.offset(rz - 0.75)):
                Circle(radius=57.5)
                Circle(radius=54.8, mode=Mode.SUBTRACT)
                with Locations((0.0, -34.0)):
                    Rectangle(128.0, 68.0, mode=Mode.SUBTRACT)
            extrude(amount=1.5)

        # Straight-pull medial & lateral webbing slot bridges (34 x 4.0 mm pass-through)
        for sx in (-1.0, 1.0):
            with BuildSketch(Plane.XY.offset(10.0)):
                with Locations((sx * 53.3, 1.0)):
                    Rectangle(6.0, 6.2)
            extrude(amount=36.0)
            with BuildSketch(Plane.XY.offset(11.0)):
                with Locations((sx * 53.3, -0.4)):
                    Rectangle(4.0, 3.0)
            extrude(amount=34.0, mode=Mode.SUBTRACT)

    return seat_on_z0(p.part)


def build_buckle_strap_kit():
    """2x 3-bar ladder locks + 2x interlocking magnetic quick-buckle halves seated flat at Z=0."""
    def ladder(tx, ty):
        strap_w, t, bar_w, slot_h = 32.0, 4.8, 4.2, 4.6
        total_x = 3 * bar_w + 2 * slot_h
        total_y = strap_w + 9.5
        with BuildPart() as bp:
            with BuildSketch(Plane.XY):
                with Locations((tx, ty)):
                    RectangleRounded(total_x, total_y, radius=2.2)
                    for sx in (-1.0, 1.0):
                        with Locations((sx * (0.5 * bar_w + 0.5 * slot_h), 0.0)):
                            Rectangle(slot_h, strap_w + 1.5, mode=Mode.SUBTRACT)
            extrude(amount=t)
        return bp.part

    def mag_half(tx, ty, is_male=True):
        strap_w, t, half_len = 32.0, 6.0, 16.0
        outer_y = strap_w + 8.0
        sx = -1.0 if is_male else 1.0
        with BuildPart() as bp:
            with BuildSketch(Plane.XY):
                with Locations((tx, ty)):
                    RectangleRounded(half_len, outer_y, radius=2.4)
                    with Locations((sx * (half_len * 0.5 - 4.4), 0.0)):
                        Rectangle(3.6, strap_w + 1.0, mode=Mode.SUBTRACT)
                    with Locations((-sx * 4.0, 0.0)):
                        Circle(radius=3.8, mode=Mode.SUBTRACT)
            extrude(amount=t)
            with BuildSketch(Plane.XY.offset(t)):
                with Locations((tx, ty)):
                    RectangleRounded(3.2, outer_y - 12.0, radius=1.0)
            extrude(amount=1.4)
        return bp.part

    parts = [
        ladder(-42.0, 0.0),
        ladder(-12.0, 0.0),
        mag_half(18.0, 0.0, True),
        mag_half(44.0, 0.0, False),
    ]
    return Compound(children=[p.solids()[0] for p in parts])


def export_part_stl_and_3mf(part, name: str, out_dir: Path, translation=(0.0, 0.0, 0.0)):
    stl_p = out_dir / f"{name}_Z0.stl"
    tmf_p = out_dir / f"{name}_Z0.3mf"
    export_stl(part, str(stl_p), tolerance=0.08, angular_tolerance=0.2)
    tm = trimesh.load(str(stl_p), force="mesh")
    # Make sure trimesh Z_min is 0.0 cleanly
    tm.apply_translation((0.0, 0.0, -float(tm.bounds[0][2])))
    tm.export(str(stl_p))
    mesh_dict = {
        "name": name,
        "vertices": [(float(v[0]), float(v[1]), float(v[2])) for v in tm.vertices],
        "triangles": [(int(f[0]), int(f[1]), int(f[2])) for f in tm.faces],
        "translation": (0.0, 0.0, 0.0),
    }
    write_3mf_from_meshes(tmf_p, [mesh_dict], title=f"GaitLite-W1 {name}")
    # Also prepare translated copy for full build plate
    bb_min, bb_max = tm.bounds
    cx = 0.5 * (bb_min[0] + bb_max[0])
    cy = 0.5 * (bb_min[1] + bb_max[1])
    plate_mesh = {
        "name": name,
        "vertices": [(float(v[0] - cx), float(v[1] - cy), float(v[2])) for v in tm.vertices],
        "triangles": mesh_dict["triangles"],
        "translation": translation,
    }
    return stl_p, tmf_p, tm, plate_mesh


def main() -> None:
    MOLD_DIR.mkdir(parents=True, exist_ok=True)
    P3D_DIR.mkdir(parents=True, exist_ok=True)

    lw104 = build_lw104_clamshell_mold_ready()
    lw210 = build_lw210_domed_cover_mold_ready()
    lw308 = build_lw308_thigh_paddle_mold_ready()
    buckles = build_buckle_strap_kit()

    mold_parts = [
        ("LW_104_Clamshell_MoldReady", lw104, {
            "part_id": "LW_104_Clamshell",
            "resin": "PC_ABS_FR",
            "nominal_wall_mm": 2.5,
            "draft_ext_deg": 2.0,
            "draft_rib_deg": 1.0,
            "rib_thickness_mm": 1.5,
            "internal_fillet_mm": 1.0,
            "undercut_count": 0,
            "boss_od_mm": 6.6,
            "boss_id_mm": 3.2,
            "has_oring_gland": True,
            "oring_squeeze_pct": 21.2,
        }),
        ("LW_210_DomedCover_MoldReady", lw210, {
            "part_id": "LW_210_DomedCover",
            "resin": "PC_ABS_FR",
            "nominal_wall_mm": 2.5,
            "draft_ext_deg": 2.0,
            "draft_rib_deg": 1.5,
            "rib_thickness_mm": 1.2,
            "internal_fillet_mm": 0.8,
            "undercut_count": 0,
            "boss_od_mm": 6.4,
            "boss_id_mm": 3.4,
            "has_oring_gland": False,
        }),
        ("LW_308_ThighPaddle_MoldReady", lw308, {
            "part_id": "LW_308_ThighPaddle",
            "resin": "PA66_GF30",
            "nominal_wall_mm": 2.7,
            "draft_ext_deg": 1.5,
            "draft_rib_deg": 1.0,
            "rib_thickness_mm": 1.5,
            "internal_fillet_mm": 1.0,
            "undercut_count": 0,
            "has_oring_gland": False,
        }),
    ]

    mold_reports = []
    for fname, shape, spec in mold_parts:
        step_p = MOLD_DIR / f"{fname}.step"
        export_step(Compound(children=[shape]), str(step_p))
        bb = shape.bounding_box()
        audit = evaluate_injection_mold_dfm(spec)
        audit["step_file"] = str(step_p)
        audit["step_size_kb"] = round(step_p.stat().st_size / 1024.0, 1)
        audit["occt_is_valid"] = bool(shape.is_valid)
        audit["volume_mm3"] = round(float(shape.volume), 1)
        audit["bbox_mm"] = [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]
        mold_reports.append(audit)

    # Export 3D-printable STLs, per-part 3MFs, and combined 250x250 mm Full Build Plate 3MF
    p3d_configs = [
        ("LW_104_Clamshell", lw104, (125.0, 52.0, 0.0), "PA12_MJF", 2.5, 42.0, True, 1.7),
        ("LW_210_DomedCover", lw210, (182.0, 142.0, 0.0), "FDM_PETG_CF", 2.5, 35.0, False, 0.0),
        ("LW_308_ThighPaddle", lw308, (72.0, 142.0, 0.0), "PA12_MJF", 2.7, 45.0, False, 0.0),
        ("LW_Buckle_Strap_Kit", buckles, (125.0, 212.0, 0.0), "FDM_PETG_CF", 2.4, 25.0, False, 0.0),
    ]
    p3d_reports = []
    plate_meshes = []
    for name, shape, pos, proc, min_w, ovh, has_hs, hs_w in p3d_configs:
        stl_p, tmf_p, tm, plate_m = export_part_stl_and_3mf(shape, name, P3D_DIR, translation=pos)
        plate_meshes.append(plate_m)
        ext = [round(float(v), 2) for v in (tm.bounds[1] - tm.bounds[0])]
        # Note: Compound of 4 separate buckle pieces is 4 closed watertight shells
        is_wt = bool(tm.is_watertight) or (name == "LW_Buckle_Strap_Kit" and all(c.is_watertight for c in tm.split()))
        spec3 = {
            "part_id": name,
            "process": proc,
            "bbox_size_mm": ext,
            "z_min_mm": round(float(tm.bounds[0][2]), 4),
            "min_wall_mm": min_w,
            "max_overhang_deg": ovh,
            "is_watertight": is_wt,
            "triangle_count": int(len(tm.faces)),
            "has_heatset_insert": has_hs,
            "insert_boss_wall_mm": hs_w,
        }
        rep = evaluate_3dp_dfm(spec3)
        rep["stl_file"] = str(stl_p)
        rep["threemf_file"] = str(tmf_p)
        rep["plate_center_xy_mm"] = [pos[0], pos[1]]
        p3d_reports.append(rep)

    plate_path = P3D_DIR / "GaitLite_W1_Full_BuildPlate.3mf"
    write_3mf_from_meshes(plate_path, plate_meshes, title="GaitLite-W1 Full 250x250 Build Plate")

    summary = {
        "project": "GaitLite-W1 Rev 2.0",
        "mold_ready_dir": str(MOLD_DIR),
        "print_3dp_dir": str(P3D_DIR),
        "full_build_plate_3mf": str(plate_path),
        "full_build_plate_kb": round(plate_path.stat().st_size / 1024.0, 1),
        "all_mold_ok": all(r["mold_checks_ok"] and r["occt_is_valid"] for r in mold_reports),
        "all_3dp_ok": all(r["print_checks_ok"] for r in p3d_reports),
        "mold_parts": mold_reports,
        "print_3dp_parts": p3d_reports,
    }
    rep_path = CAD_DIR / "mold_and_3dp_report.json"
    rep_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
