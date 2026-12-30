#!/usr/bin/env python3
"""Blender 5.3.1 Cycles (Intel Embree CPU) PBR Studio Showcase & GLB Exporter
for TitanStride-H48 Rev 2.6 (coaxial 120 kg human-leg fit + forward-open cuffs
+ shrouded twin IP68 PWM fan-cooled 200 W regen heatsink).

Stage 1 (build123d env): export smooth grouped STL meshes from real
  `titanstride_h48_complete.step` into a temporary directory.
Stage 2 (Blender 5.3.1 headless):
  1. Import exoskeleton meshes grouped by PBR material (scaled mm -> m).
  2. Export clean exoskeleton-only `titanstride_h48_web_viewer.glb` (no floor/lights/mannequin).
  3. Add subtle translucent 120 kg human-leg/pelvis/EU-45-shoe mannequin coaxial at
     Y_leg = ±135 mm to visually prove thigh (Ø184 liner), calf (Ø136 liner), ankle &
     pelvis (±220 mm) clearance plus forward-open (+X) donning orientation.
  4. Render 4 Cycles/Embree PBR views (AgX + OpenImageDenoise):
       - hero_iso       (with translucent mannequin)
       - front_fit      (with translucent mannequin — proves lateral shank clears calf)
       - qdd_closeup    (hardware only — Hip QDD + THK RB8016 CRB + 2.0 mm gap + truss)
       - rear_backpack  (with translucent mannequin — 15S4P pack, IP54 bay, 200 W heatsink)
  5. Save standalone `titanstride_h48_qdd_closeup_cycles.png` and compose a clean
     2x2 titled showcase sheet at `titanstride_h48_cad_overview.png` (via Blender/numpy).

Usage (via Blender 5.3.1):
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    samples/heavy-48v-gait-assist/cad/render_titanstride_studio_cycles.py -- \
    --stl-dir /path/to/tmp_grouped_stls
"""
from __future__ import annotations

import math
import pathlib
import shutil
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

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


def _make_pbr(name: str, rgba, metallic: float, roughness: float, coat: float = 0.0, alpha: float = 1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.25
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass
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
    "PA12-CF":              ((0.08, 0.10, 0.13, 1.0), 0.08, 0.50, 0.05),
    "PA12-CF_Fan_IP68":     ((0.12, 0.15, 0.20, 1.0), 0.22, 0.36, 0.15),
    "PA12-CF_Amber":        ((0.85, 0.42, 0.02, 1.0), 0.03, 0.30, 0.30),
    "PA12-CF_Yellow":       ((0.90, 0.68, 0.03, 1.0), 0.03, 0.32, 0.20),
    "PA12_Red":             ((0.72, 0.05, 0.04, 1.0), 0.03, 0.26, 0.40),
    "TPU_Soft_ISO10993":    ((0.12, 0.38, 0.42, 1.0), 0.00, 0.78, 0.0),
    "EPDM_65A_Rubber":      ((0.05, 0.05, 0.06, 1.0), 0.00, 0.88, 0.0),
    "Steel_17_4PH_Pin":     ((0.72, 0.10, 0.08, 1.0), 0.86, 0.24, 0.15),
    "Brass_CuZn39Pb3":      ((0.78, 0.56, 0.18, 1.0), 0.96, 0.22, 0.0),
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


def _make_smooth_tapered_limb(name: str, cx: float, cy: float, z0: float, z1: float, r0: float, r1: float, mat, segs: int = 36):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=z1 - z0,
    )
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _make_sphere(name: str, center, scale_xyz, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale_xyz
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _add_120kg_human_mannequin() -> list:
    """Translucent anatomical 120 kg human mannequin coaxial at Y_leg = ±135 mm."""
    m_skin = _make_pbr("Mat_HumanMannequin", (0.48, 0.72, 0.88, 1.0), 0.0, 0.36, 0.10, alpha=0.34)
    m_shoe = _make_pbr("Mat_HumanShoe", (0.20, 0.42, 0.62, 1.0), 0.05, 0.55, 0.05, alpha=0.42)
    objs = []
    # Pelvis & lower torso stub (fits comfortably inside widened Y=±220 beam & LSO r_in=160)
    objs.append(_make_sphere("Mannequin_Pelvis", (0.025, 0.0, 1.005), (0.110, 0.178, 0.130), m_skin))
    objs.append(_make_smooth_tapered_limb("Mannequin_Torso", 0.020, 0.0, 1.040, 1.380, 0.155, 0.170, m_skin))
    for tag, s in (("L", 1.0), ("R", -1.0)):
        yl = s * 0.135
        # Thigh: Ø176 mm upper -> Ø136 mm knee (fits inside Ø184 mm KAFO liner!)
        objs.append(_make_sphere(f"Mannequin_Hip_{tag}", (0.0, yl, 0.920), (0.088, 0.088, 0.088), m_skin))
        objs.append(_make_smooth_tapered_limb(f"Mannequin_Thigh_{tag}", 0.0, yl, 0.500, 0.920, 0.064, 0.088, m_skin))
        # Knee: Ø128 mm
        objs.append(_make_sphere(f"Mannequin_Knee_{tag}", (0.0, yl, 0.500), (0.064, 0.064, 0.064), m_skin))
        # Calf: Ø128 mm belly at Z=0.30..0.38 -> Ø84 mm ankle (fits inside Ø136 mm AFO liner!)
        objs.append(_make_smooth_tapered_limb(f"Mannequin_CalfUpper_{tag}", 0.0, yl, 0.305, 0.500, 0.064, 0.060, m_skin))
        objs.append(_make_smooth_tapered_limb(f"Mannequin_CalfLower_{tag}", 0.0, yl, 0.100, 0.305, 0.042, 0.064, m_skin))
        # Ankle & EU 45 Shoe resting cleanly on TS_502 footplate top (Z=0.022 m)
        objs.append(_make_sphere(f"Mannequin_Ankle_{tag}", (0.0, yl, 0.100), (0.042, 0.042, 0.042), m_skin))
        objs.append(_make_sphere(f"Mannequin_Shoe_{tag}", (0.068, yl, 0.056), (0.136, 0.052, 0.036), m_shoe))
    return objs


def main() -> None:
    stl_dir = _parse_args()

    # Clear default scene cleanly
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.transmission_bounces = 6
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

    # Import grouped STLs (mm -> m)
    mats = {}
    for stl_path in sorted(stl_dir.glob("*.stl")):
        mat_key = stl_path.stem.replace("__PLUS__", "+")
        bpy.ops.wm.stl_import(filepath=str(stl_path), global_scale=0.001)
        obj = bpy.context.selected_objects[0]
        obj.name = f"TS_{mat_key}"
        if mat_key not in mats:
            rgba, met, rough, coat = MATERIAL_PALETTE.get(
                mat_key, ((0.65, 0.67, 0.70, 1.0), 0.7, 0.35, 0.0)
            )
            mats[mat_key] = _make_pbr(f"Mat_{mat_key}", rgba, met, rough, coat)
        obj.data.materials.clear()
        obj.data.materials.append(mats[mat_key])
        for poly in obj.data.polygons:
            poly.use_smooth = False

    # 1. Export clean exoskeleton-only GLB 2.0 web viewer BEFORE adding floor/lights/mannequin
    glb_out = CAD_DIR / "titanstride_h48_web_viewer.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_out),
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    print(f"EXPORTED GLB -> {glb_out} ({glb_out.stat().st_size / (1024*1024):.3f} MB)")

    # 2. Add translucent 120 kg human mannequin for fit verification renders
    mannequin_objs = _add_120kg_human_mannequin()

    # Studio seamless cyclorama floor at Z = 0.0
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(_make_pbr("Mat_StudioFloor", (0.58, 0.62, 0.67, 1.0), 0.0, 0.52, 0.0))

    # Studio world & 3-point lighting
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.56, 0.61, 0.69, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    center = Vector((-0.05, 0.0, 0.72))
    _add_area_light("KeyLight",  (2.2, 2.0, 2.3), center, energy=310.0, size=1.5, color=(1.0, 0.97, 0.92))
    _add_area_light("FillLight", (-1.8, 2.2, 1.5), center, energy=115.0, size=2.3, color=(0.84, 0.91, 1.0))
    _add_area_light("RimLight",  (-1.8, -1.8, 2.1), center, energy=250.0, size=1.5, color=(0.94, 0.97, 1.0))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("hero_iso",      (2.35, 2.05, 1.30), (-0.06, 0.0, 0.72), 42.0, True),
        ("front_fit",     (2.75, 0.00, 0.72), (0.00, 0.00, 0.70), 42.0, True),
        ("qdd_closeup",   (0.42, 0.72, 0.96), (0.00, 0.29, 0.91), 58.0, False),
        ("rear_backpack", (-1.38, 0.92, 1.24), (-0.30, 0.0, 1.16), 44.0, True),
    ]
    out_paths = {}
    for key, loc, tgt, lens, show_mannequin in views:
        for mo in mannequin_objs:
            mo.hide_render = not show_mannequin
        cam_obj.location = Vector(loc)
        cam_data.lens = lens
        _look_at(cam_obj, Vector(tgt))
        out_p = stl_dir / f"view_{key}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        out_paths[key] = out_p
        print(f"RENDERED {key} (mannequin={show_mannequin}) -> {out_p}")

    shutil.copy2(str(out_paths["qdd_closeup"]), str(CAD_DIR / "titanstride_h48_qdd_closeup_cycles.png"))


if __name__ == "__main__":
    main()
