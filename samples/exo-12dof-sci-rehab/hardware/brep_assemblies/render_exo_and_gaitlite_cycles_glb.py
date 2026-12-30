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

import bmesh
import bpy
from mathutils import Matrix, Vector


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
        "Al7075-T6":           ((0.50, 0.53, 0.58, 1.0), 0.90, 0.25, 0.05),
        "Al7075-T6_LoadPlate": ((0.36, 0.39, 0.44, 1.0), 0.88, 0.28, 0.00),
        "Al7075+PMSM_QDD":     ((0.06, 0.14, 0.28, 1.0), 0.86, 0.25, 0.25),
        "Ti-6Al-4V_Cardan":    ((0.66, 0.62, 0.56, 1.0), 0.94, 0.22, 0.08),
        "Steel_4140":          ((0.76, 0.78, 0.81, 1.0), 0.98, 0.16, 0.00),
        "Steel_52100_CRB":     ((0.88, 0.90, 0.93, 1.0), 0.99, 0.10, 0.00),
        "Steel_17_4PH":        ((0.72, 0.74, 0.78, 1.0), 0.96, 0.20, 0.05),
        "Steel_12.9_Geomet":   ((0.08, 0.09, 0.11, 1.0), 0.88, 0.30, 0.00),
        "EPDM_65A_Rubber":     ((0.04, 0.04, 0.05, 1.0), 0.00, 0.86, 0.00),
        "PA12-CF":             ((0.07, 0.08, 0.11, 1.0), 0.08, 0.50, 0.05),
        "PA12-CF_Amber":       ((0.85, 0.42, 0.02, 1.0), 0.03, 0.30, 0.30),
        "PA12-CF_Yellow":      ((0.90, 0.68, 0.03, 1.0), 0.03, 0.32, 0.20),
        "PA12_Red":            ((0.72, 0.05, 0.04, 1.0), 0.03, 0.26, 0.40),
        "TPU_Soft_ISO10993":   ((0.12, 0.38, 0.42, 1.0), 0.00, 0.78, 0.00),
        "LiFePO4_Pack":        ((0.04, 0.26, 0.19, 1.0), 0.20, 0.38, 0.20),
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


def _make_smooth_limb(name: str, cx: float, cy: float, z0: float, z1: float, r0: float, r1: float, mat, segs: int = 36):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=z1 - z0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _make_uv_sphere(name: str, center, scale_xyz, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale_xyz
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _add_exo_100kg_mannequin(offset_x: float, offset_y: float, offset_z: float) -> list:
    """Translucent 100 kg / 1.80 m human mannequin coaxial at X_leg = ±130 mm, Y = 0.0 (shifted by scene recenter)."""
    m_skin = bpy.data.materials.new("Mat_ExoMannequin")
    m_skin.use_nodes = True
    bsdf = m_skin.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.72, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.32
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.25

    m_shoe = bpy.data.materials.new("Mat_ExoShoe")
    m_shoe.use_nodes = True
    sb = m_shoe.node_tree.nodes.get("Principled BSDF")
    sb.inputs["Base Color"].default_value = (0.20, 0.42, 0.62, 1.0)
    sb.inputs["Roughness"].default_value = 0.55
    if "Alpha" in sb.inputs:
        sb.inputs["Alpha"].default_value = 0.42

    def pt(x, y, z):
        return (x - offset_x, y - offset_y, z + offset_z)

    objs = []
    objs.append(_make_uv_sphere("Mannequin_Pelvis", pt(0.0, 0.015, 0.960), (0.172, 0.105, 0.120), m_skin))
    objs.append(_make_smooth_limb("Mannequin_Torso", -offset_x, 0.010 - offset_y, 0.990 + offset_z, 1.290 + offset_z, 0.148, 0.160, m_skin))
    for tag, s in (("L", -1.0), ("R", 1.0)):
        xl = s * 0.130
        objs.append(_make_uv_sphere(f"Mannequin_Hip_{tag}", pt(xl, 0.0, 0.920), (0.082, 0.082, 0.082), m_skin))
        objs.append(_make_smooth_limb(f"Mannequin_Thigh_{tag}", xl - offset_x, -offset_y, 0.500 + offset_z, 0.920 + offset_z, 0.061, 0.082, m_skin))
        objs.append(_make_uv_sphere(f"Mannequin_Knee_{tag}", pt(xl, 0.0, 0.500), (0.060, 0.060, 0.060), m_skin))
        objs.append(_make_smooth_limb(f"Mannequin_CalfU_{tag}", xl - offset_x, -offset_y, 0.295 + offset_z, 0.500 + offset_z, 0.060, 0.056, m_skin))
        objs.append(_make_smooth_limb(f"Mannequin_CalfL_{tag}", xl - offset_x, -offset_y, 0.090 + offset_z, 0.295 + offset_z, 0.039, 0.060, m_skin))
        objs.append(_make_uv_sphere(f"Mannequin_Ankle_{tag}", pt(xl, 0.0, 0.090), (0.039, 0.039, 0.039), m_skin))
        objs.append(_make_uv_sphere(f"Mannequin_Shoe_{tag}", pt(xl, 0.062, 0.050), (0.044, 0.125, 0.032), m_shoe))
    return objs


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
        mat_key = stl_path.stem.replace("__PLUS__", "+")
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

    mannequin_objs = _add_exo_100kg_mannequin(cx, cy, dz) if preset == "exo12dof" else []
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.transmission_bounces = 6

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
        # Convert original world coords to recentered scene coords
        def pt(x, y, z):
            return Vector((x - cx, y - cy, z + dz))
        views = [
            ("hero_iso",      pt(1.55, 1.85, 1.25), pt(0.00, -0.05, 0.64), 42.0, True),
            ("front",         pt(0.00, 2.50, 0.68), pt(0.00, 0.00, 0.64),  42.0, True),
            ("hip_closeup",   pt(0.68, 0.56, 0.94), pt(0.24, -0.04, 0.85), 54.0, False),
            ("ankle_closeup", pt(0.58, -0.46, 0.25), pt(0.14, 0.01, 0.06), 46.0, False),
        ]
    else:
        views = [
            ("hero_iso",  (1.55 * d, 1.55 * d, 1.05 * d), center, 42.0, False),
            ("front",     (0.00,     2.15 * d, center.z), center, 42.0, False),
            ("detail",    (0.85 * d, 0.55 * d, center.z + 0.12 * size.z), Vector((0.26 * size.x, 0.0, center.z + 0.14 * size.z)), 50.0, False),
            ("rear_iso",  (-1.40 * d, -1.50 * d, 1.05 * d), center, 42.0, False),
        ]

    for key, loc, tgt, lens, show_m in views:
        for mo in mannequin_objs:
            mo.hide_render = not show_m
        cam_obj.location = Vector(loc)
        cam_data.lens = lens
        _look_at(cam_obj, Vector(tgt))
        out_p = stl_dir / f"view_{key}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED {preset}/{key} (mannequin={show_m}) -> {out_p}")


if __name__ == "__main__":
    main()
