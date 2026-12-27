#!/usr/bin/env python3
"""Dual-mode parametric lower-limb exoskeleton generator for Blender (bpy) & dry-run validation.

Usage:
  1) Pure Python 3 dry-run (no Blender required):
       uv run python blender_exoskeleton_generator.py --dry-run --height 1.75 --mass 70 --mode incomplete_qdd

  2) Blender headless CLI:
       blender --background --python blender_exoskeleton_generator.py -- \
         --height 1.75 --mass 70 --mode incomplete_qdd \
         --export-dir ./out/meshes --render ./out/preview.png --save-blend ./out/exo.blend

  3) Official Blender Lab MCP:
       Import build_exoskeleton_spec() and generate_in_blender() safely.
       This script removes existing objects directly without resetting factory settings.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from typing import Any, Dict, List


# Rancho Los Amigos 8-phase sagittal angles in degrees (ISB flexion/dorsiflexion positive)
RANCHO_KEYFRAMES_DEG: List[Dict[str, float]] = [
    {"phase_pct": 0.0, "hip": 25.0, "knee": 5.0, "ankle": 0.0},      # IC
    {"phase_pct": 10.0, "hip": 22.0, "knee": 15.0, "ankle": -8.0},   # LR
    {"phase_pct": 25.0, "hip": 5.0, "knee": 5.0, "ankle": 5.0},      # MSt
    {"phase_pct": 42.0, "hip": -10.0, "knee": 5.0, "ankle": 10.0},   # TSt
    {"phase_pct": 55.0, "hip": -5.0, "knee": 35.0, "ankle": -15.0},  # PSw
    {"phase_pct": 68.0, "hip": 15.0, "knee": 60.0, "ankle": -5.0},   # ISw
    {"phase_pct": 80.0, "hip": 28.0, "knee": 50.0, "ankle": 2.0},    # MSw
    {"phase_pct": 95.0, "hip": 27.0, "knee": 8.0, "ankle": 0.0},     # TSw
]


def _interp_angle_deg(phase_0_1: float, key: str) -> float:
    pct = (phase_0_1 % 1.0) * 100.0
    pts = RANCHO_KEYFRAMES_DEG + [{"phase_pct": 100.0, **{k: v for k, v in RANCHO_KEYFRAMES_DEG[0].items() if k != "phase_pct"}}]
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        if p0["phase_pct"] <= pct <= p1["phase_pct"]:
            span = max(p1["phase_pct"] - p0["phase_pct"], 1e-6)
            t = (pct - p0["phase_pct"]) / span
            return p0[key] + t * (p1[key] - p0[key])
    return pts[0][key]


def build_exoskeleton_spec(
    height_m: float = 1.75,
    mass_kg: float = 70.0,
    mode: str = "incomplete_qdd",
    num_frames: int = 60,
    pelvis_width_m: float | None = None,
    thigh_len_m: float | None = None,
    shank_len_m: float | None = None,
    ankle_height_m: float | None = None,
    foot_len_m: float | None = None,
    foot_width_m: float | None = None,
) -> Dict[str, Any]:
    """Build pure-Python parametric geometry, joint pivots, and gait keyframes."""
    if height_m <= 0.5 or mass_kg <= 10.0:
        raise ValueError("Invalid height_m or mass_kg")
    if mode not in ("incomplete_qdd", "complete_sci"):
        raise ValueError("mode must be 'incomplete_qdd' or 'complete_sci'")

    pelvis_width = pelvis_width_m if pelvis_width_m is not None else 0.191 * height_m
    thigh_len = thigh_len_m if thigh_len_m is not None else 0.245 * height_m
    shank_len = shank_len_m if shank_len_m is not None else 0.246 * height_m
    foot_len = foot_len_m if foot_len_m is not None else 0.152 * height_m
    foot_width = foot_width_m if foot_width_m is not None else 0.055 * height_m
    ankle_height = ankle_height_m if ankle_height_m is not None else 0.039 * height_m
    hip_z = thigh_len + shank_len + ankle_height

    if mode == "complete_sci":
        actuator_radius = 0.052
        actuator_width = 0.058
        tube_radius = 0.022
        hard_stop_outer_r = 0.060
    else:
        actuator_radius = 0.046
        actuator_width = 0.038
        tube_radius = 0.017
        hard_stop_outer_r = 0.052

    hip_y_offset = pelvis_width * 0.5 + 0.05

    keyframes: List[Dict[str, Any]] = []
    for frame in range(1, num_frames + 1):
        phi_l = (frame - 1) / float(num_frames)
        phi_r = (phi_l + 0.5) % 1.0
        # REP-103 right-hand rule: hip/ankle flexion maps to -Y rotation; knee flexion to +Y
        keyframes.append({
            "frame": frame,
            "left_rot_y_rad": {
                "hip": round(-math.radians(_interp_angle_deg(phi_l, "hip")), 5),
                "knee": round(math.radians(_interp_angle_deg(phi_l, "knee")), 5),
                "ankle": round(-math.radians(_interp_angle_deg(phi_l, "ankle")), 5),
            },
            "right_rot_y_rad": {
                "hip": round(-math.radians(_interp_angle_deg(phi_r, "hip")), 5),
                "knee": round(math.radians(_interp_angle_deg(phi_r, "knee")), 5),
                "ankle": round(-math.radians(_interp_angle_deg(phi_r, "ankle")), 5),
            },
        })

    return {
        "coordinate_system": "REP-103 (+X forward, +Y left, +Z up, meters)",
        "mode": mode,
        "height_m": round(height_m, 4),
        "mass_kg": round(mass_kg, 2),
        "dimensions_m": {
            "pelvis_width": round(pelvis_width, 4),
            "hip_y_offset": round(hip_y_offset, 4),
            "hip_z": round(hip_z, 4),
            "thigh_len": round(thigh_len, 4),
            "knee_z": round(shank_len + ankle_height, 4),
            "shank_len": round(shank_len, 4),
            "ankle_z": round(ankle_height, 4),
            "foot_len": round(foot_len, 4),
            "foot_width": round(foot_width, 4),
            "actuator_radius": actuator_radius,
            "actuator_width": actuator_width,
            "tube_radius": tube_radius,
            "hard_stop_outer_r": hard_stop_outer_r,
        },
        "links": [
            "pelvis",
            "left_thigh",
            "left_shank",
            "left_foot",
            "right_thigh",
            "right_shank",
            "right_foot",
        ],
        "joints": [
            "left_hip_pitch",
            "left_knee_pitch",
            "left_ankle_pitch",
            "right_hip_pitch",
            "right_knee_pitch",
            "right_ankle_pitch",
        ],
        "keyframes_count": len(keyframes),
        "keyframes": keyframes,
    }


def _get_or_create_collection(bpy: Any, name: str) -> Any:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def _link_exclusively(obj: Any, col: Any) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _make_material(bpy: Any, name: str, rgba: tuple[float, float, float, float], metallic: float = 0.2, roughness: float = 0.35) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def generate_in_blender(
    spec: Dict[str, Any],
    export_dir: str | None = None,
    render_path: str | None = None,
    save_blend: str | None = None,
) -> None:
    """Build articulated exoskeleton assembly, materials, and gait animation inside Blender."""
    import bpy  # noqa: PLC0415

    # Safely clear existing scene objects without resetting MCP add-on state
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.frame_start = 1
    scene.frame_end = spec["keyframes_count"]

    d = spec["dimensions_m"]
    col_frame = _get_or_create_collection(bpy, "Exo_Frame")
    col_act = _get_or_create_collection(bpy, "Exo_Actuators")
    col_cuff = _get_or_create_collection(bpy, "Exo_Cuffs_HardStops")
    col_rig = _get_or_create_collection(bpy, "Exo_Rig")

    mat_frame = _make_material(bpy, "Exo_Carbon", (0.12, 0.14, 0.17, 1.0), metallic=0.3, roughness=0.35)
    mat_act = _make_material(bpy, "Exo_Aluminum", (0.72, 0.75, 0.79, 1.0), metallic=0.85, roughness=0.25)
    mat_accent = _make_material(bpy, "Exo_Accent", (0.08, 0.56, 0.78, 1.0), metallic=0.4, roughness=0.3)

    # Pelvis root frame
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, d["hip_z"]))
    pelvis = bpy.context.active_object
    pelvis.name = "pelvis"
    pelvis.scale = (0.13, d["hip_y_offset"] * 2.1, 0.10)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pelvis.data.materials.append(mat_frame)
    _link_exclusively(pelvis, col_frame)

    joint_empties: Dict[str, Any] = {}
    link_meshes: List[Any] = [pelvis]

    for side, sign in (("left", 1.0), ("right", -1.0)):
        y_side = sign * d["hip_y_offset"]

        # Hip pivot empty
        hip_piv = bpy.data.objects.new(f"{side}_hip_pivot", None)
        hip_piv.location = (0.0, y_side, 0.0)
        hip_piv.parent = pelvis
        _link_exclusively(hip_piv, col_rig)
        joint_empties[f"{side}_hip"] = hip_piv

        # Hip actuator drum
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32, radius=d["actuator_radius"], depth=d["actuator_width"],
            rotation=(math.pi * 0.5, 0.0, 0.0), location=(0.0, sign * d["actuator_width"] * 0.5, 0.0),
        )
        hip_drum = bpy.context.active_object
        hip_drum.name = f"{side}_hip_actuator"
        hip_drum.parent = hip_piv
        hip_drum.data.materials.append(mat_act)
        _link_exclusively(hip_drum, col_act)

        # Thigh tube
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=d["tube_radius"], depth=d["thigh_len"],
            location=(0.0, 0.0, -0.5 * d["thigh_len"]),
        )
        thigh = bpy.context.active_object
        thigh.name = f"{side}_thigh"
        thigh.parent = hip_piv
        thigh.data.materials.append(mat_frame)
        _link_exclusively(thigh, col_frame)
        link_meshes.append(thigh)

        # Thigh cuff + mechanical hard-stop indicator
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.055, minor_radius=0.012,
            location=(0.0, -sign * 0.05, -0.5 * d["thigh_len"]),
        )
        t_cuff = bpy.context.active_object
        t_cuff.name = f"{side}_thigh_cuff"
        t_cuff.parent = hip_piv
        t_cuff.data.materials.append(mat_accent)
        _link_exclusively(t_cuff, col_cuff)

        # Knee pivot
        knee_piv = bpy.data.objects.new(f"{side}_knee_pivot", None)
        knee_piv.location = (0.0, 0.0, -d["thigh_len"])
        knee_piv.parent = hip_piv
        _link_exclusively(knee_piv, col_rig)
        joint_empties[f"{side}_knee"] = knee_piv

        bpy.ops.mesh.primitive_cylinder_add(
            vertices=32, radius=d["actuator_radius"] * 0.9, depth=d["actuator_width"],
            rotation=(math.pi * 0.5, 0.0, 0.0), location=(0.0, sign * d["actuator_width"] * 0.45, 0.0),
        )
        knee_drum = bpy.context.active_object
        knee_drum.name = f"{side}_knee_actuator"
        knee_drum.parent = knee_piv
        knee_drum.data.materials.append(mat_act)
        _link_exclusively(knee_drum, col_act)

        # Shank tube
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=d["tube_radius"] * 0.85, depth=d["shank_len"],
            location=(0.0, 0.0, -0.5 * d["shank_len"]),
        )
        shank = bpy.context.active_object
        shank.name = f"{side}_shank"
        shank.parent = knee_piv
        shank.data.materials.append(mat_frame)
        _link_exclusively(shank, col_frame)
        link_meshes.append(shank)

        # Ankle pivot
        ankle_piv = bpy.data.objects.new(f"{side}_ankle_pivot", None)
        ankle_piv.location = (0.0, 0.0, -d["shank_len"])
        ankle_piv.parent = knee_piv
        _link_exclusively(ankle_piv, col_rig)
        joint_empties[f"{side}_ankle"] = ankle_piv

        # Footplate
        bpy.ops.mesh.primitive_cube_add(
            size=1.0, location=(0.35 * d["foot_len"], -sign * 0.03, -0.5 * d["ankle_z"]),
        )
        foot = bpy.context.active_object
        foot.name = f"{side}_foot"
        foot.scale = (d["foot_len"], 0.09, d["ankle_z"] * 0.65)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        foot.parent = ankle_piv
        foot.data.materials.append(mat_accent)
        _link_exclusively(foot, col_frame)
        link_meshes.append(foot)

    # Apply gait keyframes
    for kf in spec["keyframes"]:
        f = kf["frame"]
        for side in ("left", "right"):
            rots = kf[f"{side}_rot_y_rad"]
            for joint in ("hip", "knee", "ankle"):
                piv = joint_empties[f"{side}_{joint}"]
                piv.rotation_euler = (0.0, rots[joint], 0.0)
                piv.keyframe_insert(data_path="rotation_euler", frame=f)

    # Ground plane, camera, and lighting
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "ground_plane"
    _link_exclusively(ground, col_rig)

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.8, 2.4))
    key_light = bpy.context.active_object
    key_light.data.energy = 250.0
    _link_exclusively(key_light, col_rig)

    bpy.ops.object.camera_add(location=(1.8, -2.2, 1.15), rotation=(math.radians(72), 0.0, math.radians(38)))
    cam = bpy.context.active_object
    scene.camera = cam
    _link_exclusively(cam, col_rig)

    if export_dir:
        out_path = pathlib.Path(export_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        for obj in link_meshes:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            stl_path = str(out_path / f"{obj.name}.stl")
            if hasattr(bpy.ops.wm, "stl_export"):
                bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True)
            else:
                bpy.ops.export_mesh.stl(filepath=stl_path, use_selection=True)

    if save_blend:
        blend_path = pathlib.Path(save_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    if render_path:
        r_path = pathlib.Path(render_path)
        r_path.parent.mkdir(parents=True, exist_ok=True)
        scene.frame_set(1)
        scene.render.filepath = str(r_path)
        scene.render.resolution_x = 960
        scene.render.resolution_y = 720
        bpy.ops.render.render(write_still=True)


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = argv[1:]
    parser = argparse.ArgumentParser(description="Parametric Blender exoskeleton generator")
    parser.add_argument("--height", type=float, default=1.75)
    parser.add_argument("--mass", type=float, default=70.0)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--thigh-len", type=float, default=None)
    parser.add_argument("--shank-len", type=float, default=None)
    parser.add_argument("--ankle-height", type=float, default=None)
    parser.add_argument("--foot-len", type=float, default=None)
    parser.add_argument("--foot-width", type=float, default=None)
    parser.add_argument("--mode", choices=["incomplete_qdd", "complete_sci"], default="incomplete_qdd")
    parser.add_argument("--dry-run", action="store_true", help="Print validated JSON spec without Blender")
    parser.add_argument("--export-dir", type=str, default=None)
    parser.add_argument("--render", type=str, default=None)
    parser.add_argument("--save-blend", type=str, default=None)
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    spec = build_exoskeleton_spec(
        args.height,
        args.mass,
        args.mode,
        pelvis_width_m=args.pelvis_width,
        thigh_len_m=args.thigh_len,
        shank_len_m=args.shank_len,
        ankle_height_m=args.ankle_height,
        foot_len_m=args.foot_len,
        foot_width_m=args.foot_width,
    )
    if args.dry_run:
        summary = {k: v for k, v in spec.items() if k != "keyframes"}
        summary["sample_keyframes"] = spec["keyframes"][:2]
        print(json.dumps(summary, indent=2))
        return
    generate_in_blender(
        spec,
        export_dir=args.export_dir,
        render_path=args.render,
        save_blend=args.save_blend,
    )


if __name__ == "__main__":
    main()
