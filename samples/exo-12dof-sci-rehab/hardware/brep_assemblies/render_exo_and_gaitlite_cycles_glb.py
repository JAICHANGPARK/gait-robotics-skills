#!/usr/bin/env python3
"""Blender 5.3.1 Cycles (Intel Embree CPU) PBR Studio Showcase & GLB 2.0 Exporter
for EXO-12DOF (12-DOF clinical SCI rehab) and GaitLite-W1 (daily wearable hip exo).

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    samples/exo-12dof-sci-rehab/hardware/brep_assemblies/render_exo_and_gaitlite_cycles_glb.py -- \
    --preset exo12dof --stl-dir /path/to/tmp_exo_stls --out-dir /path/to/out_dir
"""
from __future__ import annotations

import pathlib
import sys

import bpy
from mathutils import Vector


def _parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    preset = None
    stl_dir = None
    out_dir = None
    i = 0
    while i < len(argv):
        if argv[i] == "--preset" and i + 1 < len(argv):
            preset = argv[i + 1]
            i += 2
        elif argv[i] == "--stl-dir" and i + 1 < len(argv):
            stl_dir = pathlib.Path(argv[i + 1])
            i += 2
        elif argv[i] == "--out-dir" and i + 1 < len(argv):
            out_dir = pathlib.Path(argv[i + 1])
            i += 2
        else:
            i += 1
    if not preset or stl_dir is None or out_dir is None:
        raise RuntimeError("Pass -- --preset <exo12dof|gaitlite> --stl-dir <dir> --out-dir <dir>")
    return preset, stl_dir, out_dir


def _make_pbr(name: str, rgba, metallic: float, roughness: float, coat: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


PALETTES = {
    "exo12dof": {
        "pelvis_chassis":  ((0.46, 0.50, 0.56, 1.0), 0.90, 0.28, 0.05),
        "qdd_200a_high":   ((0.06, 0.14, 0.28, 1.0), 0.86, 0.25, 0.25),
        "qdd_200b_comp":   ((0.08, 0.22, 0.36, 1.0), 0.86, 0.24, 0.25),
        "gimbal_al_cyan":  ((0.05, 0.48, 0.62, 1.0), 0.88, 0.24, 0.18),
        "gimbal_ti_ankle": ((0.64, 0.60, 0.54, 1.0), 0.94, 0.22, 0.05),
        "thigh_module":    ((0.52, 0.55, 0.60, 1.0), 0.88, 0.28, 0.05),
        "shank_module":    ((0.44, 0.47, 0.52, 1.0), 0.88, 0.28, 0.05),
        "foot_afo_module": ((0.09, 0.11, 0.14, 1.0), 0.18, 0.48, 0.10),
    },
    "gaitlite": {
        "al7075_frame":    ((0.58, 0.61, 0.66, 1.0), 0.92, 0.24, 0.05),
        "qdd_housing":     ((0.06, 0.15, 0.30, 1.0), 0.86, 0.25, 0.25),
        "steel_rotor":     ((0.80, 0.82, 0.85, 1.0), 0.98, 0.14, 0.00),
        "pcabs_shell":     ((0.86, 0.88, 0.91, 1.0), 0.04, 0.34, 0.25),
        "pa12cf_paddle":   ((0.06, 0.07, 0.09, 1.0), 0.06, 0.54, 0.00),
        "tpu_liner":       ((0.10, 0.40, 0.44, 1.0), 0.00, 0.80, 0.00),
        "pcb_electronics": ((0.04, 0.24, 0.13, 1.0), 0.18, 0.42, 0.20),
        "rf_accent":       ((0.82, 0.44, 0.04, 1.0), 0.04, 0.30, 0.25),
        "fasteners":       ((0.76, 0.78, 0.82, 1.0), 0.96, 0.18, 0.00),
    },
}


def _look_at(cam_obj, target: Vector) -> None:
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()


def _add_area_light(name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    _look_at(lo, Vector(target))


def _scene_bbox(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def main() -> None:
    preset, stl_dir, out_dir = _parse_args()
    out_dir.mkdir(parents=True, exist_ok=True)
    pal = PALETTES[preset]

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -1.0

    imported = []
    mats = {}
    for stl_path in sorted(stl_dir.glob("*.stl")):
        mat_key = stl_path.stem
        bpy.ops.wm.stl_import(filepath=str(stl_path), global_scale=0.001)
        obj = bpy.context.selected_objects[0]
        obj.name = f"{preset}_{mat_key}"
        if mat_key not in mats:
            rgba, met, rough, coat = pal.get(mat_key, ((0.62, 0.65, 0.70, 1.0), 0.75, 0.32, 0.0))
            mats[mat_key] = _make_pbr(f"Mat_{mat_key}", rgba, met, rough, coat)
        obj.data.materials.clear()
        obj.data.materials.append(mats[mat_key])
        for p in obj.data.polygons:
            p.use_smooth = False
        imported.append(obj)

    # Shift robot so lowest Z rests cleanly at floor Z = 0.0 and X/Y centered
    mins, maxs = _scene_bbox(imported)
    cx = 0.5 * (mins.x + maxs.x)
    cy = 0.5 * (mins.y + maxs.y)
    dz = -mins.z
    for o in imported:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z += dz
    bpy.context.view_layer.update()
    mins, maxs = _scene_bbox(imported)
    size = maxs - mins
    center = 0.5 * (mins + maxs)

    # Export clean robot-only GLB 2.0 web viewer
    glb_name = "exo12dof_web_viewer.glb" if preset == "exo12dof" else "gaitlite_w1_web_viewer.glb"
    glb_out = out_dir / glb_name
    bpy.ops.export_scene.gltf(
        filepath=str(glb_out),
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    print(f"EXPORTED GLB -> {glb_out} ({glb_out.stat().st_size / (1024*1024):.3f} MB)")

    # Studio floor + world + 3-point lighting scaled to robot bounding box
    floor_sz = max(size.x, size.y, size.z) * 10.0
    bpy.ops.mesh.primitive_plane_add(size=floor_sz, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(_make_pbr("Mat_StudioFloor", (0.58, 0.62, 0.67, 1.0), 0.0, 0.52, 0.0))

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.56, 0.61, 0.69, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    d = max(size.x, size.y, size.z)
    l_energy = 110.0 * max(d, 0.5) ** 2
    _add_area_light("KeyLight",  (1.6 * d, 1.6 * d, 1.9 * d), center, energy=l_energy * 1.4, size=1.2 * d, color=(1.0, 0.97, 0.92))
    _add_area_light("FillLight", (-1.5 * d, 1.7 * d, 1.1 * d), center, energy=l_energy * 0.55, size=1.8 * d, color=(0.84, 0.91, 1.0))
    _add_area_light("RimLight",  (-1.5 * d, -1.5 * d, 1.7 * d), center, energy=l_energy * 1.2, size=1.2 * d, color=(0.94, 0.97, 1.0))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.clip_start = 0.005
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    if preset == "exo12dof":
        views = [
            ("hero_iso",  (1.45 * d, 1.55 * d, 0.88 * d), center, 42.0),
            ("front",     (0.00,     2.05 * d, center.z), center, 42.0),
            ("detail",    (0.55 * d, 0.65 * d, center.z + 0.34 * size.z), Vector((0.18 * size.x, 0.0, center.z + 0.33 * size.z)), 52.0),
            ("rear_iso",  (-1.35 * d, -1.45 * d, 0.92 * d), center, 42.0),
        ]
    else:
        views = [
            ("hero_iso",  (1.55 * d, 1.55 * d, 1.05 * d), center, 42.0),
            ("front",     (0.00,     2.15 * d, center.z), center, 42.0),
            ("detail",    (0.85 * d, 0.55 * d, center.z + 0.12 * size.z), Vector((0.26 * size.x, 0.0, center.z + 0.14 * size.z)), 50.0),
            ("rear_iso",  (-1.40 * d, -1.50 * d, 1.05 * d), center, 42.0),
        ]

    for key, loc, tgt, lens in views:
        cam_obj.location = Vector(loc)
        cam_data.lens = lens
        _look_at(cam_obj, Vector(tgt))
        out_p = stl_dir / f"view_{key}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {preset}/{key} -> {out_p}")


if __name__ == "__main__":
    main()
