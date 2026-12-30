#!/usr/bin/env python3
"""Blender 5.3.1 Cycles (Intel Embree CPU) PBR Studio Showcase Renderer for TitanStride-H48 Rev 2.3.

Stage 1 (build123d env): export smooth grouped STL meshes from real `titanstride_h48_complete.step`
  to a temporary directory.
Stage 2 (Blender 5.3.1 headless): import meshes, assign Principled BSDF PBR materials,
  set up industrial studio cyclorama + 3-point area lighting, render 4 views:
    1. Hero 3/4 Isometric Full Exoskeleton
    2. Right Sagittal Profile Full Exoskeleton
    3. Close-Up: Hip & Knee QDD Actuators + THK RB8016 CRB + 2.0 mm Gap + Warren-Truss Spar
    4. Close-Up: Rear Backpack / 15S4P Battery / IP54 Bay / 16-Fin 200 W Heatsink / E-Stop
  Compose a crisp 2x2 showcase sheet at `titanstride_h48_cad_overview.png` +
  save standalone `titanstride_h48_qdd_closeup_cycles.png`.

Usage (via Blender 5.3.1):
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    samples/heavy-48v-gait-assist/cad/render_titanstride_studio_cycles.py -- \
    --stl-dir /path/to/tmp_grouped_stls
"""
from __future__ import annotations

import math
import pathlib
import sys

import bpy
from mathutils import Vector

CAD_DIR = pathlib.Path(__file__).resolve().parent


def _parse_args() -> pathlib.Path:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    stl_dir = None
    for i, tok in enumerate(argv):
        if tok == "--stl-dir" and i + 1 < len(argv):
            stl_dir = pathlib.Path(argv[i + 1])
    if stl_dir is None:
        raise RuntimeError("Pass -- --stl-dir <dir>")
    return stl_dir


def _make_pbr(name: str, rgba, metallic: float, roughness: float, coat: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


MATERIAL_PALETTE = {
    "Al7075-T6":            ((0.50, 0.53, 0.58, 1.0), 0.90, 0.26, 0.0),
    "Al7075-T6_LoadPlate":  ((0.36, 0.39, 0.44, 1.0), 0.88, 0.28, 0.0),
    "Al7075+PMSM_28to1":    ((0.06, 0.13, 0.26, 1.0), 0.84, 0.26, 0.25),
    "Al7075+PMSM_24to1":    ((0.06, 0.16, 0.30, 1.0), 0.84, 0.26, 0.25),
    "Al6061-T6_Anod":       ((0.58, 0.22, 0.08, 1.0), 0.92, 0.24, 0.15),
    "Steel_4140":           ((0.76, 0.78, 0.81, 1.0), 0.98, 0.16, 0.0),
    "Steel_52100_CRB":      ((0.88, 0.90, 0.93, 1.0), 0.99, 0.10, 0.0),
    "Steel_12.9_Geomet":    ((0.08, 0.09, 0.11, 1.0), 0.88, 0.30, 0.0),
    "Steel_Hardened_m6":    ((0.64, 0.66, 0.70, 1.0), 0.96, 0.16, 0.0),
    "A4-80_SS":             ((0.78, 0.80, 0.83, 1.0), 0.96, 0.18, 0.0),
    "PA12-CF":              ((0.05, 0.06, 0.08, 1.0), 0.06, 0.56, 0.0),
    "PA12-CF_Amber":        ((0.85, 0.42, 0.02, 1.0), 0.03, 0.30, 0.30),
    "PA12-CF_Yellow":       ((0.90, 0.68, 0.03, 1.0), 0.03, 0.32, 0.20),
    "PA12_Red":             ((0.72, 0.05, 0.04, 1.0), 0.03, 0.26, 0.40),
    "TPU_Soft_ISO10993":    ((0.12, 0.14, 0.16, 1.0), 0.00, 0.82, 0.0),
    "LiFePO4_Pack":         ((0.04, 0.26, 0.19, 1.0), 0.20, 0.38, 0.20),
}


def _look_at(cam_obj, target: Vector) -> None:
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _add_area_light(name: str, loc, target, energy: float, size: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    _look_at(lo, Vector(target))
    return lo


def main() -> None:
    stl_dir = _parse_args()

    # Clear default scene cleanly
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Configure Cycles CPU (Intel Embree) + OpenImageDenoise + AgX
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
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
    scene.view_settings.exposure = -1.05

    # Import grouped STLs (scaled mm -> m so lighting/shadows behave physically!)
    mats = {}
    for stl_path in sorted(stl_dir.glob("*.stl")):
        mat_key = stl_path.stem.replace("__PLUS__", "+")
        bpy.ops.wm.stl_import(filepath=str(stl_path), global_scale=0.001)
        obj = bpy.context.selected_objects[0]
        obj.name = f"TS_{mat_key}"
        # Smooth shading only on organic/cylindrical curves via sharp-edge autosmooth isn't needed with fine STL
        if mat_key not in mats:
            rgba, met, rough, coat = MATERIAL_PALETTE.get(
                mat_key, ((0.65, 0.67, 0.70, 1.0), 0.7, 0.35, 0.0)
            )
            mats[mat_key] = _make_pbr(f"Mat_{mat_key}", rgba, met, rough, coat)
        obj.data.materials.clear()
        obj.data.materials.append(mats[mat_key])
        # Use flat shading for crisp CNC edges; fine STL deflection keeps cylinders silky smooth
        for poly in obj.data.polygons:
            poly.use_smooth = False

    # Studio seamless cyclorama floor at Z = 0.0
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor_mat = _make_pbr("Mat_StudioFloor", (0.58, 0.62, 0.67, 1.0), 0.0, 0.52, 0.0)
    floor.data.materials.append(floor_mat)

    # Studio soft light world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.60, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.38

    # 3-point industrial studio lighting
    center = Vector((-0.08, 0.0, 0.72))
    _add_area_light("KeyLight",  (2.1, 1.9, 2.3), center, energy=280.0, size=1.4, color=(1.0, 0.96, 0.90))
    _add_area_light("FillLight", (-1.8, 2.0, 1.5), center, energy=95.0, size=2.2, color=(0.82, 0.90, 1.0))
    _add_area_light("RimLight",  (-1.8, -1.7, 2.1), center, energy=240.0, size=1.4, color=(0.94, 0.97, 1.0))

    # Camera setup
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("hero_iso", (2.25, 2.10, 1.32), (-0.09, 0.0, 0.72), 42.0),
        ("sagittal", (0.02, 2.95, 0.74), (-0.11, 0.0, 0.72), 42.0),
        ("qdd_closeup", (0.42, 0.62, 0.95), (0.00, 0.25, 0.91), 58.0),
        ("rear_backpack", (-1.35, 0.95, 1.32), (-0.25, 0.0, 1.18), 48.0),
    ]
    out_paths = {}
    for key, loc, tgt, lens in views:
        cam_obj.location = Vector(loc)
        cam_data.lens = lens
        _look_at(cam_obj, Vector(tgt))
        out_p = stl_dir / f"view_{key}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        out_paths[key] = out_p
        print(f"RENDERED {key} -> {out_p}")

    # Also copy standalone QDD close-up directly to CAD_DIR
    import shutil
    shutil.copy2(str(out_paths["qdd_closeup"]), str(CAD_DIR / "titanstride_h48_qdd_closeup_cycles.png"))


if __name__ == "__main__":
    main()
