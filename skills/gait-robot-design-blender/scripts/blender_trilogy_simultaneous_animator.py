#!/usr/bin/env python3
"""3-Robot Simultaneous Family Assembly Showcase Animator for Blender 5.3.1.

Assembles all three flagship gait-robotics sample platforms side-by-side on one
seamless studio stage in 9 synchronized stages (1,080 frames = 45.0 s @ 24 fps):
  * Left   (X = -1.18 m, Z = +0.920 m, rotZ =   0°): GaitLite-W1 (2.1 kg Daily Hip Assist)
  * Center (X =  0.00 m, Z = +0.900 m, rotZ =   0°): EXO-12DOF   (18 kg Clinical 12-DOF SCI)
  * Right  (X = +1.28 m, Z =  0.000 m, rotZ = +90°): TitanStride-H48 Rev 2.8 (110 kg Heavy 48V)

Reuses existing real Build123d B-Rep cache exporters and KiCad 10 PCB parser.
Pure Python 3 stdlib at module top level. Never calls ``read_factory_settings()``.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_FPS = 24
TOTAL_FRAMES = 1080

TRILOGY_STAGES: List[Dict[str, Any]] = [
    {"stage": 1, "name": "HEAVY · NORMAL · LIGHT — Core Chassis, Pelvis Beams & Spines", "start": 1, "end": 120},
    {"stage": 2, "name": "Batteries & All 8 Real KiCad 10 PCBs (1,498 3D Footprints)", "start": 121, "end": 240},
    {"stage": 3, "name": "Rear Shells, Aero Cowl, 200W Heatsink & Stationary IP68 Fans", "start": 241, "end": 350},
    {"stage": 4, "name": "Simultaneous Hip BLDC / QDD Drives, Magnets & Joint-6L PCBs", "start": 351, "end": 470},
    {"stage": 5, "name": "Waist Wings, Telescoping Thigh Spars, Fairings & KAFO Shells", "start": 471, "end": 590},
    {"stage": 6, "name": "Knee/Ankle QDDs, Shanks, Footplates & Plugged 48V/CAN Harnesses", "start": 591, "end": 710},
    {"stage": 7, "name": "SYNC DEMO 1: HEAVY · NORMAL · LIGHT — Simultaneous Waist Width", "start": 711, "end": 830},
    {"stage": 8, "name": "SYNC DEMO 2: HEAVY · NORMAL · LIGHT — Simultaneous Leg Extension", "start": 831, "end": 950},
    {"stage": 9, "name": "HEAVY (TitanStride-H48) | NORMAL (EXO-12DOF) | LIGHT (GaitLite-W1)", "start": 951, "end": 1080},
]

TRILOGY_HUD_EVENTS: List[Dict[str, Any]] = [
    {"start": 1, "end": 120, "text": "01 / 09  HEAVY · NORMAL · LIGHT — Core Chassis, Pelvis Beams & Spines"},
    {"start": 121, "end": 240, "text": "02 / 09  Batteries & All 8 Real KiCad 10 PCBs (1,498 3D Footprints)"},
    {"start": 241, "end": 350, "text": "03 / 09  Rear Shells, Aero Cowl, 200W Heatsink & Stationary IP68 Fans"},
    {"start": 351, "end": 470, "text": "04 / 09  Simultaneous Hip BLDC / QDD Drives, Magnets & Joint-6L PCBs"},
    {"start": 471, "end": 590, "text": "05 / 09  Waist Wings, Telescoping Thigh Spars, Fairings & KAFO Shells"},
    {"start": 591, "end": 710, "text": "06 / 09  Knee/Ankle QDDs, Shanks, Footplates & Plugged 48V/CAN Harnesses"},
    {"start": 711, "end": 830, "text": "SYNC DEMO 1  HEAVY · NORMAL · LIGHT — Simultaneous Waist Width"},
    {"start": 831, "end": 950, "text": "SYNC DEMO 2  HEAVY · NORMAL · LIGHT — Simultaneous Leg Extension"},
    {"start": 951, "end": 1080, "text": "HEAVY (TitanStride-H48)  |  NORMAL (EXO-12DOF)  |  LIGHT (GaitLite-W1)"},
]

ROBOT_STAGE_LAYOUT: Dict[str, Dict[str, Any]] = {
    "gaitlite_w1": {
        "tier": "light",
        "display_name": "LIGHT (GaitLite-W1) — 2.1 kg Daily",
        "plaque": "LIGHT  (GaitLite-W1)",
        "origin_m": [-1.18, 0.0, 0.920],
        "rot_z_deg": 0.0,
        "cache_file": "gaitlite_w1_cache.json",
    },
    "exo_12dof": {
        "tier": "normal",
        "display_name": "NORMAL (EXO-12DOF) — 18 kg Clinical",
        "plaque": "NORMAL  (EXO-12DOF)",
        "origin_m": [0.00, 0.0, 0.900],
        "rot_z_deg": 0.0,
        "cache_file": "exo_12dof_cache.json",
    },
    "titanstride_h48": {
        "tier": "heavy",
        "display_name": "HEAVY (TitanStride-H48) — 110 kg Heavy",
        "plaque": "HEAVY  (TitanStride-H48)",
        "origin_m": [1.28, 0.0, 0.000],
        "rot_z_deg": 90.0,
        "cache_file": "titanstride_h48_cache.json",
    },
}

OUTPUT_NAMES = {
    "mp4": "gait_robot_trilogy_simultaneous_assembly.mp4",
    "gif": "gait_robot_trilogy_simultaneous_assembly.gif",
    "sheet": "gait_robot_trilogy_contact_sheet.png",
    "manifest": "gait_robot_trilogy_manifest.json",
}

DEFAULT_OUT_REL = "samples/blender-step-assembly"
SHEET_FRAMES = [108, 224, 336, 456, 576, 696, 780, 896, 1030]


def _repo_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[3]


def _import_sibling_modules():
    script_dir = str(pathlib.Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import blender_multi_robot_commercial_animator as mr  # type: ignore
    import blender_step_by_step_assembly_animator as base_anim  # type: ignore

    return base_anim, mr


def export_trilogy_caches(cache_dir: pathlib.Path) -> Dict[str, Any]:
    """Export real Build123d B-Rep caches for all 3 flagship robots."""
    base_anim, mr = _import_sibling_modules()
    cache_dir.mkdir(parents=True, exist_ok=True)
    root = _repo_root()
    exo_brep_dir = root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"

    res_gl = mr.export_robot_brep_cache("gaitlite_w1", cache_dir / ROBOT_STAGE_LAYOUT["gaitlite_w1"]["cache_file"])
    res_exo = base_anim.export_real_exo_brep_cache(
        exo_brep_dir, cache_dir / ROBOT_STAGE_LAYOUT["exo_12dof"]["cache_file"], tolerance_mm=0.85
    )
    res_ts = mr.export_robot_brep_cache("titanstride_h48", cache_dir / ROBOT_STAGE_LAYOUT["titanstride_h48"]["cache_file"])
    return {
        "cache_dir": str(cache_dir),
        "gaitlite_w1": res_gl,
        "exo_12dof": res_exo,
        "titanstride_h48": res_ts,
        "total_solids": int(res_gl["solid_count"]) + int(res_exo["solid_count"]) + int(res_ts["solid_count"]),
    }


def build_trilogy_manifest(fps: int = DEFAULT_FPS) -> Dict[str, Any]:
    """Build pure-stdlib manifest summarizing all 3 robots and all 8 real KiCad 10 PCBs."""
    base_anim, mr = _import_sibling_modules()
    root = _repo_root()
    gl_m = mr.build_robot_manifest("gaitlite_w1", fps=fps)
    exo_m = base_anim.build_step_assembly_manifest(fps=fps, mode="commercial")
    ts_m = mr.build_robot_manifest("titanstride_h48", fps=fps)

    # Combine all 8 real KiCad 10 PCBs
    all_pcbs: Dict[str, Any] = {}
    total_fps = total_traces = total_vias = 0
    for prefix, sub in (("gl", gl_m), ("exo", exo_m), ("ts", ts_m)):
        for k, v in sub.get("real_kicad_pcbs", {}).items():
            all_pcbs[f"{prefix}_{k}"] = v
            total_fps += int(v["footprints"])
            total_traces += int(v["traces_fcu"])
            total_vias += int(v["vias"])

    return {
        "schema": "gait_robot_trilogy_simultaneous_assembly_v1",
        "fps": int(fps),
        "total_frames": TOTAL_FRAMES,
        "duration_s": round(TOTAL_FRAMES / float(fps), 2),
        "stages": TRILOGY_STAGES,
        "hud_events": TRILOGY_HUD_EVENTS,
        "layout": ROBOT_STAGE_LAYOUT,
        "robots": {
            "gaitlite_w1": {
                "tier": ROBOT_STAGE_LAYOUT["gaitlite_w1"]["tier"],
                "display_name": ROBOT_STAGE_LAYOUT["gaitlite_w1"]["display_name"],
                "real_pcb_count": len(gl_m.get("real_kicad_pcbs", {})),
                "real_pcb_footprints": gl_m["totals"]["real_pcb_footprints"],
            },
            "exo_12dof": {
                "tier": ROBOT_STAGE_LAYOUT["exo_12dof"]["tier"],
                "display_name": ROBOT_STAGE_LAYOUT["exo_12dof"]["display_name"],
                "real_pcb_count": len(exo_m.get("real_kicad_pcbs", {})),
                "real_pcb_footprints": exo_m["totals"]["real_pcb_footprints"],
            },
            "titanstride_h48": {
                "tier": ROBOT_STAGE_LAYOUT["titanstride_h48"]["tier"],
                "display_name": ROBOT_STAGE_LAYOUT["titanstride_h48"]["display_name"],
                "real_pcb_count": len(ts_m.get("real_kicad_pcbs", {})),
                "real_pcb_footprints": ts_m["totals"]["real_pcb_footprints"],
            },
        },
        "real_kicad_pcbs": all_pcbs,
        "totals": {
            "robot_count": 3,
            "real_pcb_count": len(all_pcbs),
            "real_pcb_footprints": total_fps,
            "real_pcb_traces_fcu": total_traces,
            "real_pcb_vias": total_vias,
        },
        "repo_has_samples": (root / "samples").exists(),
    }


def _map_gl_stage(native_st: int, label: str) -> int:
    if native_st == 3:
        return 2 if ("LW_108" in label or "REAL_PCB" in label) else 1
    if native_st == 4:
        return 3
    if native_st in (1, 2):
        return 4
    return 5


def _map_exo_stage(native_st: int, label: str) -> int:
    if native_st in (4, 5):
        return 1
    if native_st in (6, 7):
        return 2
    if native_st == 8:
        return 3
    if native_st in (1, 2, 3):
        return 4
    if native_st == 9:
        return 5
    if native_st in (10, 11):
        return 6
    if native_st == 12:
        if "HipFlex" in label:
            return 4
        if "Thigh" in label:
            return 5
        return 6
    if native_st == 13:
        if "Pelvis_Aero_Cowl" in label or "IO_Flap" in label:
            return 3
        if "QDD_Shroud_Hip" in label:
            return 4
        if "Thigh_Fairing" in label:
            return 5
        return 6
    return 1


def _map_ts_stage(native_st: int) -> int:
    return {
        3: 1,
        4: 2,
        5: 3,
        2: 4,
        6: 4,
        7: 5,
        8: 6,
        9: 6,
    }.get(native_st, 1)


def generate_trilogy_in_blender(
    cache_dir: pathlib.Path,
    out_dir: pathlib.Path,
    fps: int = DEFAULT_FPS,
    render_keyframes: bool = True,
    render_video: bool = True,
    res_x: int = 960,
    res_y: int = 540,
    samples: int = 8,
    qa_frames: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Assemble and render all 3 robots simultaneously on one studio stage."""
    import bmesh
    import bpy
    from mathutils import Euler, Quaternion, Vector

    base_anim, mr = _import_sibling_modules()
    parse_kicad_pcb = base_anim.parse_kicad_pcb
    root = _repo_root()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Safe scene clear (NEVER call read_factory_settings)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block_col in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for b in list(block_col):
            if b.users == 0:
                block_col.remove(b)
    root_col = bpy.context.scene.collection
    for col in list(root_col.children):
        root_col.children.unlink(col)
        bpy.data.collections.remove(col)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = int(fps)
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.resolution_x = int(res_x)
    scene.render.resolution_y = int(res_y)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = int(samples)
    scene.view_settings.view_transform = (
        "AgX" if "AgX" in [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    )
    if scene.world is None:
        scene.world = bpy.data.worlds.new("TrilogyWorld")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.024, 0.032, 0.048, 1.0)
        bg.inputs["Strength"].default_value = 0.72

    mat_cache: Dict[str, Any] = {}

    def get_mat(
        name: str,
        rgba: Tuple[float, float, float, float],
        metallic: float = 0.72,
        rough: float = 0.30,
        alpha: Optional[float] = None,
        emission: Optional[Tuple[float, float, float, float]] = None,
        em_strength: float = 2.5,
    ):
        a = alpha if alpha is not None else float(rgba[3])
        key = f"{name}_{round(rgba[0],2)}_{round(rgba[1],2)}_{round(rgba[2],2)}_{round(a,2)}_{1 if emission else 0}"
        if key in mat_cache:
            return mat_cache[key]
        mat = bpy.data.materials.new(name=f"MAT_{key}")
        if mat.node_tree is None:
            mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = rough
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = a
            if a < 0.99 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.45
            if emission is not None and "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = emission
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = em_strength
        if a < 0.99 and hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat_cache[key] = mat
        return mat

    pcb_mats = {
        "fr4_green": get_mat("fr4_green", (0.02, 0.28, 0.12, 1.0), metallic=0.05, rough=0.34),
        "fr4_teal": get_mat("fr4_teal", (0.02, 0.22, 0.24, 1.0), metallic=0.06, rough=0.33),
        "cu_trace": get_mat("cu_trace", (0.09, 0.48, 0.20, 1.0), metallic=0.45, rough=0.28),
        "gold": get_mat("gold", (0.96, 0.78, 0.20, 1.0), metallic=1.0, rough=0.16),
        "ic_dark": get_mat("ic_dark", (0.07, 0.08, 0.10, 1.0), metallic=0.06, rough=0.50),
        "stainless": get_mat("stainless", (0.86, 0.88, 0.92, 1.0), metallic=0.98, rough=0.18),
        "geomet": get_mat("geomet_bolt", (0.20, 0.23, 0.28, 1.0), metallic=0.94, rough=0.24),
        "xt60_yellow": get_mat("xt60_yellow", (0.96, 0.75, 0.04, 1.0), metallic=0.0, rough=0.36),
        "phoenix_green": get_mat("phoenix_green", (0.08, 0.56, 0.24, 1.0), metallic=0.0, rough=0.42),
        "jst_white": get_mat("jst_white", (0.92, 0.91, 0.88, 1.0), metallic=0.0, rough=0.38),
        "al_cap": get_mat("al_cap", (0.16, 0.19, 0.24, 1.0), metallic=0.82, rough=0.26),
        "ferrite": get_mat("ferrite", (0.20, 0.21, 0.23, 1.0), metallic=0.25, rough=0.58),
        "fuse_body": get_mat("fuse_body", (0.86, 0.82, 0.72, 1.0), metallic=0.0, rough=0.50),
        "mlcc_tan": get_mat("mlcc_tan", (0.68, 0.52, 0.30, 1.0), metallic=0.05, rough=0.42),
        "led_green": get_mat("led_green", (0.10, 1.0, 0.35, 1.0), metallic=0.0, rough=0.2, emission=(0.12, 1.0, 0.4, 1.0)),
        "led_cyan": get_mat("led_cyan", (0.10, 0.88, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.10, 0.88, 1.0, 1.0)),
        "wire_red": get_mat("wire_red", (0.86, 0.10, 0.08, 1.0), metallic=0.05, rough=0.36),
        "wire_black": get_mat("wire_black", (0.06, 0.07, 0.09, 1.0), metallic=0.05, rough=0.42),
        "wire_teal": get_mat("wire_teal", (0.04, 0.68, 0.78, 1.0), metallic=0.10, rough=0.32),
        "wire_orange": get_mat("wire_orange", (0.95, 0.42, 0.06, 1.0), metallic=0.05, rough=0.36),
        "copper": get_mat("enameled_copper", (0.95, 0.36, 0.08, 1.0), metallic=0.96, rough=0.18),
        "impeller_blade": get_mat("impeller_blade", (0.26, 0.35, 0.46, 1.0), metallic=0.42, rough=0.32),
        "impeller_strip": get_mat("impeller_strip", (0.10, 0.90, 1.0, 1.0), metallic=0.10, rough=0.22, emission=(0.10, 0.90, 1.0, 1.0), em_strength=2.2),
        "plinth": get_mat("plinth_dark", (0.055, 0.068, 0.088, 1.0), metallic=0.18, rough=0.48),
        "plinth_steel": get_mat("plinth_steel", (0.58, 0.62, 0.68, 1.0), metallic=0.94, rough=0.24),
    }

    st_by_num = {int(s["stage"]): s for s in TRILOGY_STAGES}
    stage_cols = {st["stage"]: bpy.data.collections.new(f"Stage_{st['stage']:02d}") for st in TRILOGY_STAGES}
    for c in stage_cols.values():
        root_col.children.link(c)
    studio_col = bpy.data.collections.new("Studio")
    root_col.children.link(studio_col)
    rig_col = bpy.data.collections.new("Rigs")
    root_col.children.link(rig_col)

    def _fcurves(anim_data):
        if not anim_data or not anim_data.action:
            return []
        act = anim_data.action
        fcs = []
        if hasattr(act, "layers") and act.layers:
            for ly in act.layers:
                for stp in getattr(ly, "strips", []):
                    for cb in getattr(stp, "channelbags", []):
                        fcs.extend(getattr(cb, "fcurves", []))
        elif hasattr(act, "fcurves"):
            fcs.extend(act.fcurves)
        return fcs

    def _set_interp(obj, interp: str, path_filter: Optional[str] = None, easing: Optional[str] = None):
        for fc in _fcurves(obj.animation_data):
            if path_filter and path_filter not in fc.data_path:
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if easing and hasattr(kp, "easing"):
                    kp.easing = easing

    def _key_vis(obj, hidden: bool, frame: int):
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=frame)
        obj.keyframe_insert(data_path="hide_render", frame=frame)
        for ch in obj.children:
            if ch.name.startswith(("TRILOGY_", "GL_", "EXO_", "TS_")) and ch.type == "EMPTY":
                continue
            _key_vis(ch, hidden, frame)

    def _animate_slide(obj, start_f: int, end_f: int, offset_vec: Vector):
        end_loc = obj.location.copy()
        if start_f > 1:
            _key_vis(obj, True, 1)
            _key_vis(obj, True, start_f - 1)
        _key_vis(obj, False, start_f)
        obj.location = end_loc + offset_vec
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.location = end_loc
        obj.keyframe_insert(data_path="location", frame=end_f)
        _set_interp(obj, "EXPO", "location", easing="EASE_OUT")
        _set_interp(obj, "CONSTANT", "hide_")
        for ch in obj.children:
            if ch.type != "EMPTY":
                _set_interp(ch, "CONSTANT", "hide_")

    def _animate_bolt(obj, start_f: int, end_f: int, axis_dir: Vector, approach_m: float = 0.044, turns: float = 3.5):
        ax_n = axis_dir.normalized()
        end_loc = obj.location.copy()
        q_end = obj.rotation_euler.to_quaternion() if obj.rotation_mode != "QUATERNION" else obj.rotation_quaternion.copy()
        obj.rotation_mode = "QUATERNION"
        mid_f = max(start_f + 2, start_f + int(round((end_f - start_f) * 0.45)))
        if mid_f >= end_f:
            mid_f = end_f - 1
        if start_f > 1:
            _key_vis(obj, True, 1)
            _key_vis(obj, True, start_f - 1)
        _key_vis(obj, False, start_f)
        obj.location = end_loc + ax_n * approach_m
        obj.rotation_quaternion = q_end
        obj.keyframe_insert(data_path="location", frame=start_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=start_f)
        obj.location = end_loc + ax_n * 0.005
        obj.keyframe_insert(data_path="location", frame=mid_f)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=mid_f)
        for k in range(1, 9):
            t = k / 8.0
            fk = mid_f + t * (end_f - mid_f)
            obj.location = end_loc + ax_n * (0.005 * (1.0 - t))
            obj.rotation_quaternion = Quaternion(ax_n, -turns * 2.0 * math.pi * (1.0 - t)) @ q_end
            obj.keyframe_insert(data_path="location", frame=fk)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=fk)
        _set_interp(obj, "LINEAR", "location")
        _set_interp(obj, "LINEAR", "rotation_quaternion")
        _set_interp(obj, "CONSTANT", "hide_")

    def _add_box(bm, sx: float, sy: float, sz: float, center=(0.0, 0.0, 0.0)):
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            v.co.x = v.co.x * sx + center[0]
            v.co.y = v.co.y * sy + center[1]
            v.co.z = v.co.z * sz + center[2]

    def _add_cyl(bm, r: float, h: float, segs: int = 16, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        for v in bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            if axis == "X":
                v.co.x, v.co.y, v.co.z = z + center[0], y + center[1], -x + center[2]
            elif axis == "Y":
                v.co.x, v.co.y, v.co.z = x + center[0], z + center[1], -y + center[2]
            else:
                v.co.x, v.co.y, v.co.z = x + center[0], y + center[1], z + center[2]

    def _add_ring(bm, r_out: float, r_in: float, t: float, segs: int = 36, center=(0.0, 0.0, 0.0), axis: str = "Z"):
        hz = t * 0.5

        def _pt3(u: float, v: float, w: float):
            if axis == "X":
                return (center[0] + w, center[1] + v, center[2] - u)
            if axis == "Y":
                return (center[0] + u, center[1] + w, center[2] - v)
            return (center[0] + u, center[1] + v, center[2] + w)

        ob = [bm.verts.new(_pt3(r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        ot = [bm.verts.new(_pt3(r_out * math.cos(2 * math.pi * k / segs), r_out * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        ib = [bm.verts.new(_pt3(r_in * math.cos(2 * math.pi * k / segs), r_in * math.sin(2 * math.pi * k / segs), -hz)) for k in range(segs)]
        it = [bm.verts.new(_pt3(r_in * math.cos(2 * math.pi * k / segs), r_in * math.sin(2 * math.pi * k / segs), hz)) for k in range(segs)]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((ob[k], ob[kn], ot[kn], ot[k]))
            bm.faces.new((ib[kn], ib[k], it[k], it[kn]))
            bm.faces.new((ot[k], ot[kn], it[kn], it[k]))
            bm.faces.new((ob[kn], ob[k], ib[k], ib[kn]))

    def _finish_bm(bm, name: str, mat, smooth: bool = False):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        if smooth:
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat)
        return obj

    def _make_shcs_bolt(name: str, d_m: float, length_m: float, mat):
        hd, hh = d_m * 1.65, d_m * 1.0
        bm = bmesh.new()
        _add_cyl(bm, hd * 0.5, hh, segs=12, center=(0.0, 0.0, hh * 0.5))
        _add_cyl(bm, d_m * 0.48, max(length_m, d_m * 1.5), segs=10, center=(0.0, 0.0, -max(length_m, d_m * 1.5) * 0.5))
        return _finish_bm(bm, name, mat, smooth=False)

    def _align_z_to(vec: Vector) -> Quaternion:
        return Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())

    def _dir_vec(hint: Optional[str]) -> Vector:
        return {
            "X_POS": Vector((1.0, 0.0, 0.0)), "X_NEG": Vector((-1.0, 0.0, 0.0)),
            "Y_POS": Vector((0.0, 1.0, 0.0)), "Y_NEG": Vector((0.0, -1.0, 0.0)),
            "Z_POS": Vector((0.0, 0.0, 1.0)), "Z_NEG": Vector((0.0, 0.0, -1.0)),
        }.get(hint or "Y_NEG", Vector((0.0, -1.0, 0.0)))

    def _make_empty(name: str, parent=None, loc=(0.0, 0.0, 0.0), rot_z_deg: float = 0.0):
        e = bpy.data.objects.new(name, None)
        e.location = Vector(loc)
        e.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
        rig_col.objects.link(e)
        if parent is not None:
            e.parent = parent
        return e

    # Create 3 independent hierarchical robot roots on the shared studio floor!
    gl_root = _make_empty("TRILOGY_GL_Root", loc=ROBOT_STAGE_LAYOUT["gaitlite_w1"]["origin_m"], rot_z_deg=ROBOT_STAGE_LAYOUT["gaitlite_w1"]["rot_z_deg"])
    exo_root = _make_empty("TRILOGY_EXO_Root", loc=ROBOT_STAGE_LAYOUT["exo_12dof"]["origin_m"], rot_z_deg=ROBOT_STAGE_LAYOUT["exo_12dof"]["rot_z_deg"])
    ts_root = _make_empty("TRILOGY_TS_Root", loc=ROBOT_STAGE_LAYOUT["titanstride_h48"]["origin_m"], rot_z_deg=ROBOT_STAGE_LAYOUT["titanstride_h48"]["rot_z_deg"])

    gl_rigs = {"root": gl_root}
    gl_rigs["waist_L"] = _make_empty("GL_Waist_L", gl_root)
    gl_rigs["waist_R"] = _make_empty("GL_Waist_R", gl_root)
    gl_rigs["thigh_L"] = _make_empty("GL_Thigh_L", gl_rigs["waist_L"])
    gl_rigs["thigh_R"] = _make_empty("GL_Thigh_R", gl_rigs["waist_R"])

    exo_rigs = {"root": exo_root}
    exo_rigs["pelvis_L"] = _make_empty("EXO_Pelvis_L", exo_root)
    exo_rigs["pelvis_R"] = _make_empty("EXO_Pelvis_R", exo_root)
    exo_rigs["thigh_ext_L"] = _make_empty("EXO_ThighExt_L", exo_rigs["pelvis_L"])
    exo_rigs["thigh_ext_R"] = _make_empty("EXO_ThighExt_R", exo_rigs["pelvis_R"])
    exo_rigs["shank_ext_L"] = _make_empty("EXO_ShankExt_L", exo_rigs["thigh_ext_L"])
    exo_rigs["shank_ext_R"] = _make_empty("EXO_ShankExt_R", exo_rigs["thigh_ext_R"])

    ts_rigs = {"root": ts_root}
    ts_rigs["waist_L"] = _make_empty("TS_Waist_L", ts_root)
    ts_rigs["waist_R"] = _make_empty("TS_Waist_R", ts_root)
    ts_rigs["thigh_ext_L"] = _make_empty("TS_ThighExt_L", ts_rigs["waist_L"])
    ts_rigs["thigh_ext_R"] = _make_empty("TS_ThighExt_R", ts_rigs["waist_R"])
    ts_rigs["shank_ext_L"] = _make_empty("TS_ShankExt_L", ts_rigs["thigh_ext_L"])
    ts_rigs["shank_ext_R"] = _make_empty("TS_ShankExt_R", ts_rigs["thigh_ext_R"])
    ts_rigs["hero_qdd"] = ts_rigs["waist_L"]

    def _spawn_brep_robot(
        tag: str,
        cache_path: pathlib.Path,
        rigs_map: Dict[str, Any],
        stage_fn,
        slide_len: float,
        skip_labels: Tuple[str, ...] = (),
        glass_labels: Tuple[str, ...] = (),
        spin_labels: Optional[Dict[str, Tuple[str, Optional[Vector]]]] = None,
    ) -> Tuple[int, Dict[str, Any], Dict[str, Any], Optional[Any]]:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        spin_map: Dict[str, Any] = {}
        pin_map: Dict[str, Any] = {}
        shroud_mat = None
        count = 0

        for sd in data["solids"]:
            lb = sd["label"]
            if lb in skip_labels:
                continue
            u_stage = int(stage_fn(int(sd["stage"]), lb))
            st = st_by_num[u_stage]
            st_s, st_e = int(st["start"]), int(st["end"])
            span = max(8, st_e - st_s)
            sub_ord = int(sd.get("sub_order", 0))
            bs = st_s + min(span - 10, int(round(sub_ord * span / 52.0)))
            be = min(st_e, bs + 20)
            col = stage_cols[u_stage]
            rig_obj = rigs_map.get(sd.get("rig_group", "root"), rigs_map["root"])
            rgba = tuple(sd["rgba"])
            if "Battery_21V6" in lb or "Battery_48V" in lb:
                rgba = (0.09, 0.12, 0.16, 1.0)

            is_ts_shroud = tag == "TS" and lb == "TS_107B_Heatsink_TouchSafe_Shroud_PA12CF"
            is_glass = lb in glass_labels
            is_em = (tag == "GL" and "LW_106_Cyan_LED_Ring" in lb) or ("LED_Status_Bar" in lb)
            is_cover = sd.get("role") == "cover"
            is_plastic = is_cover or any(k in lb for k in ("Shell", "Clamshell", "Pad", "Liner", "Cover", "Guard", "Shroud", "Battery", "Belt", "Handle", "Dial", "Flap", "HeelCup", "Strap", "CoolingFan", "EStop"))
            alpha_ov = 0.22 if is_glass else None

            if is_ts_shroud:
                mat = get_mat("ts_shroud_trilogy", rgba, metallic=0.05, rough=0.48, alpha=1.0).copy()
                mat.name = "MAT_TS_Shroud_Trilogy"
                if hasattr(mat, "surface_render_method"):
                    mat.surface_render_method = "BLENDED"
                shroud_mat = mat
            else:
                mat = get_mat(
                    f"{tag}_{lb[:12]}", rgba,
                    metallic=(0.04 if (is_glass or is_plastic or is_em) else 0.86),
                    rough=(0.30 if is_glass else (0.48 if is_plastic else 0.26)),
                    alpha=alpha_ov,
                    emission=((0.06, 0.88, 1.0, 1.0) if is_em else None),
                )

            bmin, bmax = Vector(sd["bbox_min_m"]), Vector(sd["bbox_max_m"])
            ctr = (bmin + bmax) * 0.5
            size = bmax - bmin
            ax_v = _dir_vec(sd.get("axis_hint"))

            if tag == "TS" and sd["role"] == "bolt":
                d_m = 0.006 if "M6" in lb else (0.004 if "M4" in lb else 0.005)
                bmat = pcb_mats["geomet"] if "Geomet" in lb else pcb_mats["stainless"]
                len_m = 0.018 if d_m >= 0.006 else (0.012 if d_m <= 0.004 else 0.016)
                span_ax = abs(size.x * ax_v.x) + abs(size.y * ax_v.y) + abs(size.z * ax_v.z)
                obj = _make_shcs_bolt(f"{tag}_{lb}", d_m, len_m, bmat)
                obj.location = ctr - ax_v * (max(span_ax, d_m) * 0.45)
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = _align_z_to(ax_v)
                col.objects.link(obj)
                obj.parent = rig_obj
                _animate_bolt(obj, bs, min(st_e, bs + 18), ax_v, approach_m=0.045, turns=3.5)
                count += 1
                continue

            verts = sd["verts"]
            if "scale_xyz" in sd:
                sx_k, sy_k, sz_k = sd["scale_xyz"]
                verts = [[ctr.x + (v[0] - ctr.x) * sx_k, ctr.y + (v[1] - ctr.y) * sy_k, ctr.z + (v[2] - ctr.z) * sz_k] for v in verts]

            mesh = bpy.data.meshes.new(f"{tag}_{lb}")
            mesh.from_pydata(verts, [], sd["tris"])
            mesh.update()
            mesh.polygons.foreach_set("use_smooth", [is_cover or is_glass or is_ts_shroud or any(k in lb for k in ("Shell", "Clamshell", "Liner"))] * len(mesh.polygons))
            obj = bpy.data.objects.new(f"{tag}_{lb}", mesh)
            obj.data.materials.append(mat)
            col.objects.link(obj)
            obj.parent = rig_obj

            if spin_labels and lb in spin_labels:
                piv_override = spin_labels[lb][1]
                piv = piv_override if piv_override is not None else ctr
                me = obj.data
                for vt in me.vertices:
                    vt.co -= piv
                me.update()
                obj.location = piv.copy()
                obj.rotation_mode = "XYZ"
                spin_map[lb] = obj

            if sd.get("role") == "pin":
                pin_map[lb] = obj

            if sd.get("role") == "bolt":
                obj.rotation_mode = "QUATERNION"
                _animate_bolt(obj, bs, min(st_e, bs + 16), ax_v, approach_m=0.036, turns=3.0)
            else:
                _animate_slide(obj, bs, be, ax_v * slide_len)
            count += 1

        return count, spin_map, pin_map, shroud_mat

    def _spawn_real_pcb(tag: str, key: str, pcb_path: pathlib.Path, center_m, euler_deg, screw_dir, thickness_mm: float, u_stage: int, rig_obj):
        parsed = parse_kicad_pcb(pcb_path)
        outline = parsed["outline"]
        t_m = float(thickness_mm) * 0.001
        st = st_by_num[u_stage]
        col = stage_cols[u_stage]

        bm_sub = bmesh.new()
        if outline["shape"] == "annulus":
            _add_ring(bm_sub, outline["r_outer_mm"] * 0.001, outline["r_inner_mm"] * 0.001, t_m, segs=36)
            sub_mat = pcb_mats["fr4_teal"]
        else:
            w, h, cr = outline["width_mm"] * 0.001, outline["height_mm"] * 0.001, 0.003
            pts2d = [
                (cx_s + cr * math.cos(math.radians(a0 + s_i * 30.0)), cy_s + cr * math.sin(math.radians(a0 + s_i * 30.0)))
                for cx_s, cy_s, a0 in ((w * 0.5 - cr, h * 0.5 - cr, 0.0), (-w * 0.5 + cr, h * 0.5 - cr, 90.0), (-w * 0.5 + cr, -h * 0.5 + cr, 180.0), (w * 0.5 - cr, -h * 0.5 + cr, 270.0))
                for s_i in range(4)
            ]
            bot = [bm_sub.verts.new((x, y, -t_m * 0.5)) for x, y in pts2d]
            top = [bm_sub.verts.new((x, y, t_m * 0.5)) for x, y in pts2d]
            bm_sub.faces.new(list(reversed(bot)))
            bm_sub.faces.new(top)
            for k in range(len(pts2d)):
                kn = (k + 1) % len(pts2d)
                bm_sub.faces.new((bot[k], bot[kn], top[kn], top[k]))
            sub_mat = pcb_mats["fr4_green"]

        parent_obj = _finish_bm(bm_sub, f"{tag}_REAL_PCB_{key}", sub_mat)
        parent_obj.location = Vector(center_m)
        parent_obj.rotation_euler = Euler([math.radians(a) for a in euler_deg], "XYZ")
        col.objects.link(parent_obj)
        parent_obj.parent = rig_obj

        batches: Dict[str, Any] = {}

        def _gbm(mk: str):
            if mk not in batches:
                batches[mk] = bmesh.new()
            return batches[mk]

        z_top = t_m * 0.5
        bm_cu = _gbm("cu_trace")
        for x1, y1, x2, y2, w in parsed["traces_fcu"][:900]:
            dx, dy = x2 - x1, y2 - y1
            sl = math.hypot(dx, dy)
            if sl < 1e-4:
                continue
            hw = max(w, 0.24) * 0.0005
            nx, ny = -dy / sl * hw, dx / sl * hw
            zt = z_top + 0.00010
            bm_cu.faces.new((
                bm_cu.verts.new((x1 * 0.001 + nx, y1 * 0.001 + ny, zt)),
                bm_cu.verts.new((x1 * 0.001 - nx, y1 * 0.001 - ny, zt)),
                bm_cu.verts.new((x2 * 0.001 - nx, y2 * 0.001 - ny, zt)),
                bm_cu.verts.new((x2 * 0.001 + nx, y2 * 0.001 + ny, zt)),
            ))

        for fp in parsed["footprints"]:
            pkg = fp["pkg"]
            kind = pkg["kind"]
            if kind in ("mounting_hole", "fiducial"):
                continue
            fx, fy = fp["x_mm"] * 0.001, fp["y_mm"] * 0.001
            ang = math.radians(fp["rot_deg"])
            ca, sa = math.cos(ang), math.sin(ang)
            mk = pkg.get("mat", "ic_dark")
            if kind == "ecap":
                hm = pkg["h_mm"] * 0.001
                _add_cyl(_gbm(mk), pkg["diam_mm"] * 0.0005, hm, segs=10, center=(fx, fy, z_top + hm * 0.5))
            else:
                sx, sy, hm = pkg.get("sx_mm", 2.0) * 0.001, pkg.get("sy_mm", 1.5) * 0.001, pkg.get("h_mm", 0.8) * 0.001
                bm_t = _gbm(mk)
                for v in bmesh.ops.create_cube(bm_t, size=1.0)["verts"]:
                    lx, ly, lz = v.co.x * sx, v.co.y * sy, v.co.z * hm
                    v.co.x, v.co.y, v.co.z = lx * ca - ly * sa + fx, lx * sa + ly * ca + fy, lz + z_top + hm * 0.5

        for mk, bm_t in batches.items():
            if len(bm_t.verts) == 0:
                bm_t.free()
                continue
            ch = _finish_bm(bm_t, f"{tag}_PCB_{key}_{mk}", pcb_mats[mk], smooth=(mk == "ecap"))
            ch.parent = parent_obj
            col.objects.link(ch)

        sdir = Vector(screw_dir).normalized()
        _animate_slide(parent_obj, int(st["start"]) + 20, min(int(st["end"]) - 10, int(st["start"]) + 48), sdir * 0.075)
        return parsed["footprint_count"]

    # ---- Spawn All 3 Robots from REAL B-Rep Caches ----
    gl_cnt, gl_spin, _, _ = _spawn_brep_robot(
        "GL", cache_dir / ROBOT_STAGE_LAYOUT["gaitlite_w1"]["cache_file"], gl_rigs, _map_gl_stage,
        slide_len=0.052,
        glass_labels=(),
        spin_labels={"LW_204_Rotor_Bell_Shaft_R": ("X", None)},
    )
    exo_cnt, exo_spin, _, _ = _spawn_brep_robot(
        "EXO", cache_dir / ROBOT_STAGE_LAYOUT["exo_12dof"]["cache_file"], exo_rigs, _map_exo_stage,
        slide_len=0.068,
        glass_labels=("PEL_108_PCABS_White_Backpack_Shell", "PEL_108B_Battery_QuickSwap_Hatch"),
        spin_labels={"PEL_107C_External_Waist_Dial_Knob": ("Z", Vector((0.0, -0.032, 0.123)))},
    )
    ts_cnt, ts_spin, ts_pins, ts_shroud_mat = _spawn_brep_robot(
        "TS", cache_dir / ROBOT_STAGE_LAYOUT["titanstride_h48"]["cache_file"], ts_rigs, lambda st, lb: _map_ts_stage(st),
        slide_len=0.088,
        glass_labels=("TS_106_Rear_Hub_Electronics_Bay",),
        spin_labels={
            "TS_101F_Waist_External_DialKnob": ("Z", Vector((-0.145, 0.0, 1.055))),
            "TS_101C_Waist_SyncLeadScrew_TR12": ("Y", Vector((-0.145, 0.0, 0.990))),
        },
    )

    # ---- Spawn ALL 8 REAL KiCad 10 PCBs ----
    total_pcb_fps = 0
    # GaitLite-W1 (2 PCBs)
    gl_pdir = root / "samples/gaitlite-w1-daily-wearable/pcb_driver"
    total_pcb_fps += _spawn_real_pcb("GL", "mainboard_4l", gl_pdir / "gaitlite_4l_mainboard.kicad_pcb", [0.0, -0.0778, 0.026], [90, 0, 0], [0, -1, 0], 1.6, 2, gl_root)
    total_pcb_fps += _spawn_real_pcb("GL", "bms_6s_4l", gl_pdir / "gaitlite_bms_6s_4l.kicad_pcb", [0.0, -0.1195, 0.026], [90, 0, 0], [0, -1, 0], 1.6, 2, gl_root)
    # EXO-12DOF (3 PCBs)
    exo_pdir = root / "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro"
    total_pcb_fps += _spawn_real_pcb("EXO", "pelvic_hub_8l", exo_pdir / "gait_exo_pelvic_hub_8l.kicad_pcb", [0.072, -0.0591, 0.0], [90, 0, 0], [0, -1, 0], 2.0, 2, exo_root)
    total_pcb_fps += _spawn_real_pcb("EXO", "bms_4l", exo_pdir / "gait_exo_bms_charger_4l.kicad_pcb", [-0.066, -0.1208, 0.048], [90, 0, 0], [0, -1, 0], 1.6, 2, exo_root)
    total_pcb_fps += _spawn_real_pcb("EXO", "joint_6l", exo_pdir / "gait_exo_joint_ring_6l.kicad_pcb", [0.2025, 0.1166, 0.0], [0, -90, 0], [-1, 0, 0], 1.6, 4, exo_rigs["pelvis_R"])
    # TitanStride-H48 (3 PCBs)
    ts_pdir = root / "samples/heavy-48v-gait-assist/pcb_eda"
    total_pcb_fps += _spawn_real_pcb("TS", "hub_8l", ts_pdir / "titanstride_h48_hub_8l.kicad_pcb", [-0.356, 0.0, 1.228], [90, 0, -90], [-1, 0, 0], 2.2, 2, ts_root)
    total_pcb_fps += _spawn_real_pcb("TS", "bms_4l", ts_pdir / "titanstride_h48_bms_4l.kicad_pcb", [-0.356, -0.0003, 1.1045], [90, 0, -90], [-1, 0, 0], 1.6, 2, ts_root)
    total_pcb_fps += _spawn_real_pcb("TS", "joint_6l", ts_pdir / "titanstride_h48_joint_6l.kicad_pcb", [0.0, 0.2508, 0.920], [90, 0, 0], [0, -1, 0], 1.6, 4, ts_rigs["waist_L"])

    # ---- TitanStride-H48 Separate Spinning 7-Blade Circular Impellers (Frames stay 100% stationary!) ----
    def _build_7blade_impeller(name: str, center_xyz: Tuple[float, float, float], spin_sign: float):
        bm = bmesh.new()
        _add_cyl(bm, 0.0138, 0.0092, segs=24, center=(0.0, 0.0, 0.0), axis="X")
        r_vals = (0.0130, 0.0200, 0.0275, 0.0344)
        chord_vals = (0.0082, 0.0110, 0.0128, 0.0116)
        pitch_rad = math.radians(32.0) * spin_sign
        thick = 0.0014
        for bk in range(7):
            theta0 = 2.0 * math.pi * bk / 7.0
            sec_rings = []
            for ri, r_c in enumerate(r_vals):
                ang = theta0 + spin_sign * math.radians(ri * 6.0)
                ch = chord_vals[ri] * 0.5
                c_p, s_p = math.cos(pitch_rad), math.sin(pitch_rad)
                ring = []
                for u_c, v_c in ((-ch, -thick * 0.5), (ch, -thick * 0.5), (ch, thick * 0.5), (-ch, thick * 0.5)):
                    lx = u_c * s_p + v_c * c_p
                    lt = u_c * c_p - v_c * s_p
                    ang_pt = ang + lt / max(r_c, 0.010)
                    ring.append(bm.verts.new((lx, r_c * math.cos(ang_pt), r_c * math.sin(ang_pt))))
                sec_rings.append(ring)
            for ri in range(len(sec_rings) - 1):
                r0, r1 = sec_rings[ri], sec_rings[ri + 1]
                for si in range(4):
                    sn = (si + 1) % 4
                    bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
            bm.faces.new(list(reversed(sec_rings[0])))
            bm.faces.new(sec_rings[-1])
        imp = _finish_bm(bm, name, pcb_mats["impeller_blade"], smooth=True)
        bm_cap = bmesh.new()
        _add_cyl(bm_cap, 0.0066, 0.0012, segs=20, center=(-0.0049, 0.0, 0.0), axis="X")
        cap = _finish_bm(bm_cap, f"{name}_Cap", pcb_mats["stainless"], smooth=True)
        cap.parent = imp
        bm_idx = bmesh.new()
        _add_box(bm_idx, 0.0010, 0.0020, 0.0082, center=(-0.0054, 0.0, 0.0052))
        idx_obj = _finish_bm(bm_idx, f"{name}_Index", pcb_mats["impeller_strip"], smooth=False)
        idx_obj.parent = imp
        imp.location = Vector(center_xyz)
        imp.rotation_mode = "XYZ"
        stage_cols[3].objects.link(imp)
        stage_cols[3].objects.link(cap)
        stage_cols[3].objects.link(idx_obj)
        imp.parent = ts_root
        return imp

    imp_l = _build_7blade_impeller("TS_107C_Impeller_L", (-0.4295, 0.045, 1.165), 1.0)
    imp_r = _build_7blade_impeller("TS_107C_Impeller_R", (-0.4295, -0.045, 1.165), -1.0)
    _animate_slide(imp_l, 274, 294, Vector((-0.055, 0.0, 0.0)))
    _animate_slide(imp_r, 278, 298, Vector((-0.055, 0.0, 0.0)))
    for imp_obj, sgn in ((imp_l, 1.0), (imp_r, -1.0)):
        for f, ang in ((1, 0.0), (310, 0.0), (TOTAL_FRAMES, sgn * 18.0 * 2.0 * math.pi)):
            imp_obj.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
            imp_obj.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(imp_obj, "LINEAR", "rotation_euler")

    # Subtle ghost-fade on TS_107B shroud during rear Stage 03 pass (280..350)
    if ts_shroud_mat is not None and ts_shroud_mat.node_tree is not None:
        bsdf = ts_shroud_mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None and "Alpha" in bsdf.inputs:
            a_inp = bsdf.inputs["Alpha"]
            for fr, val in ((1, 1.0), (282, 1.0), (296, 0.14), (344, 0.14), (362, 1.0), (TOTAL_FRAMES, 1.0)):
                a_inp.default_value = val
                a_inp.keyframe_insert(data_path="default_value", frame=fr)

    # GaitLite-W1 rotor bell spin during Stage 04
    if "LW_204_Rotor_Bell_Shaft_R" in gl_spin:
        rb = gl_spin["LW_204_Rotor_Bell_Shaft_R"]
        for f, ang in ((1, 0.0), (390, 0.0), (455, 2.0 * math.pi), (TOTAL_FRAMES, 2.0 * math.pi)):
            rb.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
            rb.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(rb, "LINEAR", "rotation_euler")

    # ---- SYNC DEMO 1 (711..830): Simultaneous Waist Width Adjustment (All 3 Robots!) ----
    def _key_loc(ro, keys):
        for f, xyz in keys:
            ro.location = Vector(xyz)
            ro.keyframe_insert(data_path="location", frame=f)
        _set_interp(ro, "BEZIER", "location")

    # GaitLite-W1 (±18 mm)
    _key_loc(gl_rigs["waist_L"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (-0.018, 0, 0)), (788, (-0.018, 0, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(gl_rigs["waist_R"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (0.018, 0, 0)), (788, (0.018, 0, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    # EXO-12DOF (±22 mm + external dial 6 turns)
    _key_loc(exo_rigs["pelvis_L"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (-0.022, 0, 0)), (788, (-0.022, 0, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(exo_rigs["pelvis_R"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (0.022, 0, 0)), (788, (0.022, 0, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    if "PEL_107C_External_Waist_Dial_Knob" in exo_spin:
        ed = exo_spin["PEL_107C_External_Waist_Dial_Knob"]
        for f, ang in ((1, 0.0), (730, 0.0), (772, 12.0 * math.pi), (788, 12.0 * math.pi), (822, 0.0), (TOTAL_FRAMES, 0.0)):
            ed.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
            ed.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(ed, "BEZIER", "rotation_euler")
    # TitanStride-H48 (±30 mm + external dial & TR12 lead-screw 6 turns)
    _key_loc(ts_rigs["waist_L"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (0, 0.030, 0)), (788, (0, 0.030, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(ts_rigs["waist_R"], [(1, (0, 0, 0)), (730, (0, 0, 0)), (772, (0, -0.030, 0)), (788, (0, -0.030, 0)), (822, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    if "TS_101F_Waist_External_DialKnob" in ts_spin:
        td = ts_spin["TS_101F_Waist_External_DialKnob"]
        for f, ang in ((1, 0.0), (730, 0.0), (772, 12.0 * math.pi), (788, 12.0 * math.pi), (822, 0.0), (TOTAL_FRAMES, 0.0)):
            td.rotation_euler = Euler((0.0, 0.0, ang), "XYZ")
            td.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(td, "BEZIER", "rotation_euler")
    if "TS_101C_Waist_SyncLeadScrew_TR12" in ts_spin:
        ts_sc = ts_spin["TS_101C_Waist_SyncLeadScrew_TR12"]
        for f, ang in ((1, 0.0), (730, 0.0), (772, 12.0 * math.pi), (788, 12.0 * math.pi), (822, 0.0), (TOTAL_FRAMES, 0.0)):
            ts_sc.rotation_euler = Euler((0.0, ang, 0.0), "XYZ")
            ts_sc.keyframe_insert(data_path="rotation_euler", frame=f)
        _set_interp(ts_sc, "BEZIER", "rotation_euler")

    # ---- SYNC DEMO 2 (831..950): Simultaneous Leg Length Extension (Feet stay on Z=0.000 m!) ----
    # GaitLite-W1 (-35 mm)
    _key_loc(gl_rigs["thigh_L"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(gl_rigs["thigh_R"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    # EXO-12DOF (+55 mm total -> root lifts +0.055 m)
    _key_loc(exo_rigs["thigh_ext_L"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.028)), (904, (0, 0, -0.028)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(exo_rigs["thigh_ext_R"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.028)), (904, (0, 0, -0.028)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(exo_rigs["shank_ext_L"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.027)), (904, (0, 0, -0.027)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(exo_rigs["shank_ext_R"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.027)), (904, (0, 0, -0.027)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(exo_root, [(1, (0.0, 0.0, 0.900)), (848, (0.0, 0.0, 0.900)), (888, (0.0, 0.0, 0.955)), (904, (0.0, 0.0, 0.955)), (942, (0.0, 0.0, 0.900)), (TOTAL_FRAMES, (0.0, 0.0, 0.900))])
    # TitanStride-H48 (+70 mm total -> root lifts +0.070 m, red 17-4PH pins release & lock!)
    _key_loc(ts_rigs["thigh_ext_L"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(ts_rigs["thigh_ext_R"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(ts_rigs["shank_ext_L"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(ts_rigs["shank_ext_R"], [(1, (0, 0, 0)), (848, (0, 0, 0)), (888, (0, 0, -0.035)), (904, (0, 0, -0.035)), (942, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])
    _key_loc(ts_root, [(1, (1.28, 0.0, 0.000)), (848, (1.28, 0.0, 0.000)), (888, (1.28, 0.0, 0.070)), (904, (1.28, 0.0, 0.070)), (942, (1.28, 0.0, 0.000)), (TOTAL_FRAMES, (1.28, 0.0, 0.000))])
    for p_name, p_obj in ts_pins.items():
        sgn_y = 1.0 if p_name.endswith("_L") else -1.0
        pull = sgn_y * 0.020
        _key_loc(p_obj, [(838, (0, 0, 0)), (848, (0, pull, 0)), (888, (0, pull, 0)), (896, (0, 0, 0)), (900, (0, 0, 0)), (906, (0, pull, 0)), (942, (0, pull, 0)), (948, (0, 0, 0)), (TOTAL_FRAMES, (0, 0, 0))])

    # ---- Segmented 48V / CAN-FD Harnesses on TitanStride-H48 (Stage 06) ----
    def _add_cable(name: str, pts, r_m: float, mat_key: str, sf: int, ef: int, parent_obj):
        cd = bpy.data.curves.new(name=f"CRV_{name}", type="CURVE")
        cd.dimensions = "3D"
        cd.resolution_u = 6
        cd.bevel_depth = r_m
        cd.bevel_resolution = 3
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, pxyz in enumerate(pts):
            sp.points[i].co = (pxyz[0], pxyz[1], pxyz[2], 1.0)
        obj = bpy.data.objects.new(name, cd)
        obj.data.materials.append(pcb_mats[mat_key])
        stage_cols[6].objects.link(obj)
        obj.parent = parent_obj
        _key_vis(obj, True, 1)
        _key_vis(obj, True, sf - 1)
        _key_vis(obj, False, sf)
        cd.bevel_factor_start = 0.0
        cd.bevel_factor_end = 0.02
        cd.keyframe_insert(data_path="bevel_factor_end", frame=sf)
        cd.bevel_factor_end = 1.0
        cd.keyframe_insert(data_path="bevel_factor_end", frame=ef)
        _set_interp(obj, "CONSTANT", "hide_")

    for side, s in (("L", 1.0), ("R", -1.0)):
        _add_cable(f"TS_CBL_Hip_{side}", [(-0.34, s * 0.10, 1.058), (-0.31, s * 0.165, 1.038), (-0.18, s * 0.232, 1.015), (-0.04, s * 0.27, 0.96)], 0.0045, "wire_red", 650, 672, ts_root)
        _add_cable(f"TS_CBL_Thg_{side}", [(-0.042, s * 0.34, 0.88), (-0.048, s * 0.345, 0.72), (-0.042, s * 0.33, 0.56)], 0.0042, "wire_red", 658, 680, ts_rigs[f"waist_{side}"])
        _add_cable(f"TS_CBL_Shk_{side}", [(-0.042, s * 0.258, 0.46), (-0.046, s * 0.255, 0.29), (-0.040, s * 0.262, 0.12)], 0.0042, "wire_red", 666, 690, ts_rigs[f"thigh_ext_{side}"])
        _add_cable(f"TS_CAN_Shk_{side}", [(-0.032, s * 0.258, 0.46), (-0.036, s * 0.255, 0.29), (-0.030, s * 0.262, 0.12)], 0.0028, "wire_teal", 672, 696, ts_rigs[f"thigh_ext_{side}"])

    # ---- GaitLite-W1 6x 21700 Li-Ion Cells (Stage 02) & Visible Waist-Wing Harnesses (Stage 06) ----
    mat_gl_cell = get_mat("gl_trilogy_21700", (0.06, 0.38, 0.78, 1.0), metallic=0.35, rough=0.28)
    for ci, cx_c in enumerate((-0.05375, -0.03225, -0.01075, 0.01075, 0.03225, 0.05375)):
        bm_glc = bmesh.new()
        _add_cyl(bm_glc, 0.0102, 0.0685, segs=18, center=(cx_c, -0.1078, 0.0260), axis="Z")
        co = _finish_bm(bm_glc, f"GL_21700_Cell_{ci+1}", mat_gl_cell, smooth=True)
        stage_cols[2].objects.link(co)
        co.parent = gl_root
        _animate_slide(co, 132 + ci * 4, 152 + ci * 4, Vector((0.0, -0.075, 0.0)))
    for side, sx in (("L", -1.0), ("R", 1.0)):
        _add_cable(f"GL_CBL_MotU_{side}", [(sx * 0.055, -0.082, 0.004), (sx * 0.120, -0.078, 0.016), (sx * 0.193, -0.076, 0.018), (sx * 0.200, -0.038, 0.012), (sx * 0.196, -0.008, 0.006)], 0.0026, "wire_red", 648, 672, gl_root)
        _add_cable(f"GL_CBL_MotV_{side}", [(sx * 0.050, -0.082, 0.001), (sx * 0.120, -0.078, 0.012), (sx * 0.194, -0.076, 0.014), (sx * 0.201, -0.038, 0.008), (sx * 0.196, -0.008, 0.002)], 0.0024, "wire_orange", 652, 676, gl_root)
        _add_cable(f"GL_CBL_Enc_{side}", [(sx * 0.035, -0.082, 0.048), (sx * 0.118, -0.078, 0.034), (sx * 0.193, -0.076, 0.032), (sx * 0.200, -0.036, 0.022), (sx * 0.196, -0.006, 0.014)], 0.0020, "wire_teal", 656, 680, gl_root)

    # ---- GaitLite-W1 Sleek Museum Display Plinth (Z = 0.000..0.913 m behind hanging paddles!) ----
    bm_pl = bmesh.new()
    _add_cyl(bm_pl, 0.28, 0.042, segs=40, center=(-1.18, -0.05, 0.021))
    studio_col.objects.link(_finish_bm(bm_pl, "GL_Display_Plinth_Base", pcb_mats["plinth"], smooth=True))
    bm_st = bmesh.new()
    _add_cyl(bm_st, 0.026, 0.870, segs=24, center=(-1.18, -0.072, 0.478))
    _add_box(bm_st, 0.10, 0.032, 0.024, center=(-1.18, -0.072, 0.905))
    studio_col.objects.link(_finish_bm(bm_st, "GL_Display_Plinth_Post", pcb_mats["plinth_steel"], smooth=True))

    # ---- Seamless Studio Floor + 3 Glowing Cyan Rings + 3 Floor Plaques ----
    bm_fl = bmesh.new()
    _add_box(bm_fl, 28.0, 28.0, 0.012, center=(0.0, 0.0, -0.006))
    studio_col.objects.link(_finish_bm(bm_fl, "STUDIO_Floor", get_mat("floor_trilogy", (0.035, 0.044, 0.066, 1.0), metallic=0.08, rough=0.68)))

    ring_mat = get_mat("floor_ring_trilogy", (0.06, 0.68, 0.86, 1.0), metallic=0.15, rough=0.35, emission=(0.06, 0.64, 0.84, 1.0), em_strength=1.55)
    bm_rg = bmesh.new()
    for cx, r1, r2 in ((-1.18, 0.46, 0.32), (0.00, 0.56, 0.38), (1.28, 0.64, 0.44)):
        _add_ring(bm_rg, r1, r1 - 0.012, 0.002, segs=64, center=(cx, 0.0, 0.001))
        _add_ring(bm_rg, r2, r2 - 0.008, 0.002, segs=64, center=(cx, 0.0, 0.001))
    studio_col.objects.link(_finish_bm(bm_rg, "STUDIO_Floor_Rings", ring_mat))

    # 3 crisp glowing flat floor plaques facing +Y camera (rotZ = 180°)
    plaque_mat = get_mat("plaque_text", (0.86, 0.96, 1.0, 1.0), metallic=0.0, rough=0.25, emission=(0.45, 0.86, 1.0, 1.0), em_strength=1.4)
    for rk, spec in ROBOT_STAGE_LAYOUT.items():
        ft = bpy.data.curves.new(name=f"PLAQUE_{rk}", type="FONT")
        ft.body = spec["plaque"]
        ft.size = 0.085
        ft.align_x = "CENTER"
        ft.align_y = "CENTER"
        po = bpy.data.objects.new(f"PLAQUE_{rk}", ft)
        po.data.materials.append(plaque_mat)
        po.location = Vector((spec["origin_m"][0], 0.68, 0.003))
        po.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
        studio_col.objects.link(po)

    # ---- Studio 3-Point + Rear Soft Fill Lighting ----
    def _add_light(name: str, loc, rot_deg, energy: float, size: float, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = [math.radians(a) for a in rot_deg]
        studio_col.objects.link(lo)

    _add_light("KEY_Light", (2.4, 3.8, 2.9), (58.0, 0.0, 148.0), 210.0, 4.2, (1.0, 0.96, 0.91))
    _add_light("FILL_Light", (-2.8, 3.4, 2.1), (66.0, 0.0, -142.0), 120.0, 4.5, (0.78, 0.88, 1.0))
    _add_light("REAR_Light", (0.2, -3.9, 2.4), (62.0, 0.0, 0.0), 145.0, 4.8, (0.86, 0.93, 1.0))

    cam_target = bpy.data.objects.new("CAM_Target", None)
    studio_col.objects.link(cam_target)
    cam_data = bpy.data.cameras.new("HERO_Camera")
    cam_data.lens, cam_data.clip_start, cam_data.clip_end = 34.0, 0.01, 55.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new("HERO_Camera", cam_data)
    studio_col.objects.link(cam_obj)
    trk = cam_obj.constraints.new(type="TRACK_TO")
    trk.target, trk.track_axis, trk.up_axis = cam_target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = cam_obj

    target_keys = [
        (1, 0.05, 0.0, 0.88),
        (120, 0.05, 0.0, 0.88),
        (160, 0.05, -0.06, 1.04),
        (240, 0.05, -0.06, 1.04),
        (350, 0.05, -0.06, 1.04),
        (400, 0.05, 0.0, 0.86),
        (590, 0.05, 0.0, 0.72),
        (710, 0.05, 0.0, 0.70),
        (740, 0.05, 0.0, 0.80),
        (830, 0.05, 0.0, 0.80),
        (860, 0.05, 0.0, 0.72),
        (950, 0.05, 0.0, 0.72),
        (1080, 0.05, 0.0, 0.72),
    ]
    orbit_keys = [
        # Stage 01: Front 3/4 establishing shot
        (1, 0.45, 4.05, 1.42),
        (120, -0.45, 3.85, 1.38),
        # Swing cleanly around left side to REAR -Y for Stages 02-03 (8 PCBs, Clamshells & Fans!)
        (155, -3.25, -1.15, 1.34),
        (215, -0.45, -3.10, 1.30),
        (240, 0.05, -3.05, 1.28),
        (320, 0.65, -2.95, 1.28),
        (350, 1.35, -2.95, 1.28),
        # Swing around right side back to FRONT +Y for Stages 04-06 (QDDs, Thighs, Ankles, Feet!)
        (388, 3.65, 1.15, 1.24),
        (456, 0.35, 3.95, 1.22),
        (576, -0.25, 4.08, 1.06),
        (710, 0.05, 4.24, 0.96),
        # SYNC DEMO 1: Waist Width (wide elevated front-center showing full robots & plaques!)
        (735, 0.05, 4.30, 1.48),
        (780, 0.05, 4.30, 1.46),
        (830, 0.05, 4.30, 1.48),
        # SYNC DEMO 2: Leg Length Extension (full-height front)
        (855, 0.05, 4.22, 0.98),
        (896, 0.05, 4.22, 0.98),
        (950, 0.05, 4.30, 1.04),
    ]
    for k in range(1, 13):
        fk = 950 + int(round(k * (TOTAL_FRAMES - 950) / 12.0))
        ang = math.radians(90.0 + k * 30.0)
        z_a = 1.16 + 0.36 * math.sin(math.pi * (k / 12.0))
        orbit_keys.append((fk, round(0.05 + 4.35 * math.cos(ang), 3), round(4.35 * math.sin(ang), 3), round(z_a, 3)))

    for f, tx, ty, tz in target_keys:
        cam_target.location = (tx, ty, tz)
        cam_target.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_target, "BEZIER", "location")
    for f, cx, cy, cz in orbit_keys:
        cam_obj.location = (cx, cy, cz)
        cam_obj.keyframe_insert(data_path="location", frame=f)
    _set_interp(cam_obj, "BEZIER", "location")

    # ---- Opaque Dark-Slate Camera-Parented HUD Banner ----
    hud_s = 0.125
    bm_hud = bmesh.new()
    _add_box(bm_hud, 0.34 * hud_s, 0.0150 * hud_s, 0.0008 * hud_s)
    hud_bar = _finish_bm(bm_hud, "HUD_Banner_Bar", get_mat("hud_bg_trilogy", (0.015, 0.022, 0.042, 1.0), metallic=0.0, rough=0.95, alpha=1.0))
    hud_bar.parent = cam_obj
    hud_bar.location = (0.0, -0.090 * hud_s, -0.36 * hud_s)
    studio_col.objects.link(hud_bar)

    hud_txt_mat = get_mat("hud_txt_trilogy", (0.94, 0.97, 1.0, 1.0), metallic=0.0, rough=0.2, emission=(0.94, 0.97, 1.0, 1.0), em_strength=1.6)
    for ev_i, ev in enumerate(TRILOGY_HUD_EVENTS):
        ft = bpy.data.curves.new(name=f"HUD_TXT_{ev_i+1:02d}", type="FONT")
        ft.body = ev["text"]
        ft.size = 0.0058 * hud_s
        ft.align_x = "CENTER"
        ft.align_y = "CENTER"
        tobj = bpy.data.objects.new(f"HUD_TXT_{ev_i+1:02d}", ft)
        tobj.data.materials.append(hud_txt_mat)
        tobj.parent = cam_obj
        tobj.location = (0.0, -0.090 * hud_s, -0.356 * hud_s)
        studio_col.objects.link(tobj)
        if ev["start"] > 1:
            _key_vis(tobj, True, 1)
            _key_vis(tobj, True, ev["start"] - 1)
        _key_vis(tobj, False, ev["start"])
        if ev["end"] < TOTAL_FRAMES:
            _key_vis(tobj, True, ev["end"] + 1)
        _set_interp(tobj, "CONSTANT", "hide_")

    # Save manifest
    manifest = build_trilogy_manifest(fps=fps)
    manifest["spawned_solids"] = {"gaitlite_w1": gl_cnt, "exo_12dof": exo_cnt, "titanstride_h48": ts_cnt, "total": gl_cnt + exo_cnt + ts_cnt}
    manifest["spawned_pcb_footprints"] = total_pcb_fps
    manifest_path = out_dir / OUTPUT_NAMES["manifest"]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    result: Dict[str, Any] = {
        "out_dir": str(out_dir),
        "manifest_path": str(manifest_path),
        "spawned_solids": manifest["spawned_solids"],
        "real_pcb_count": manifest["totals"]["real_pcb_count"],
        "spawned_pcb_footprints": total_pcb_fps,
        "total_frames": TOTAL_FRAMES,
    }

    if qa_frames:
        qa_paths = []
        for fr in qa_frames:
            fr_i = max(1, min(TOTAL_FRAMES, int(fr)))
            scene.frame_set(fr_i)
            qp = out_dir / f"trilogy_qa_frame_{fr_i:04d}.png"
            scene.render.filepath = str(qp)
            bpy.ops.render.render(write_still=True)
            qa_paths.append(str(qp))
        result["qa_frames"] = qa_paths

    ffmpeg_bin = shutil.which("ffmpeg")
    if render_keyframes:
        kf_dir = out_dir / "kf_tmp_trilogy"
        kf_dir.mkdir(parents=True, exist_ok=True)
        kp_list = []
        for idx, fr in enumerate(SHEET_FRAMES):
            scene.frame_set(fr)
            kp = kf_dir / f"st_{idx+1:02d}.png"
            scene.render.filepath = str(kp)
            bpy.ops.render.render(write_still=True)
            kp_list.append(kp)
        if ffmpeg_bin and len(kp_list) == 9:
            sheet_png = out_dir / OUTPUT_NAMES["sheet"]
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-pattern_type", "glob", "-i", str(kf_dir / "st_*.png"),
                "-filter_complex", "scale=480:270,tile=3x3:margin=6:padding=6:color=0x0b0f18",
                str(sheet_png),
            ], check=True)
            result["contact_sheet_png"] = str(sheet_png)
        shutil.rmtree(kf_dir, ignore_errors=True)

    if render_video:
        frames_dir = out_dir / "frames_tmp_trilogy"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.resolution_x = min(int(res_x), 960)
        scene.render.resolution_y = min(int(res_y), 540)
        for f in range(1, TOTAL_FRAMES + 1):
            scene.frame_set(f)
            scene.render.filepath = str(frames_dir / f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        if ffmpeg_bin:
            mp4_path = out_dir / OUTPUT_NAMES["mp4"]
            gif_path = out_dir / OUTPUT_NAMES["gif"]
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)), "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(mp4_path),
            ], check=True)
            subprocess.run([
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-framerate", str(int(fps)), "-i", str(frames_dir / "frame_%04d.png"),
                "-vf", "fps=8,scale=480:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96[p];[s1][p]paletteuse=dither=bayer",
                str(gif_path),
            ], check=True)
            result["mp4_path"] = str(mp4_path)
            result["gif_path"] = str(gif_path)
        shutil.rmtree(frames_dir, ignore_errors=True)

    return result


def _parse_args(argv: List[str]) -> argparse.Namespace:
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description="3-Robot simultaneous family assembly showcase animator.")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--out", default="")
    p.add_argument("--export-caches", default="")
    p.add_argument("--cache-dir", default="")
    p.add_argument("--out-dir", default="")
    p.add_argument("--render-keyframes", action="store_true")
    p.add_argument("--render-video", action="store_true")
    p.add_argument("--qa-frames", default="")
    p.add_argument("--fps", type=int, default=DEFAULT_FPS)
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    p.add_argument("--samples", type=int, default=8)
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args(sys.argv[1:])
    if args.export_caches:
        print(json.dumps(export_trilogy_caches(pathlib.Path(args.export_caches)), indent=2))
        return
    if args.dry_run:
        m = build_trilogy_manifest(fps=args.fps)
        if args.out:
            op = pathlib.Path(args.out)
            op.parent.mkdir(parents=True, exist_ok=True)
            op.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Wrote trilogy manifest to {op}")
        else:
            print(json.dumps(m["totals"], indent=2))
        return
    if not args.cache_dir:
        raise SystemExit("Provide --cache-dir <dir> (generated with --export-caches).")
    qa_list = [int(x.strip()) for x in args.qa_frames.split(",") if x.strip()] if args.qa_frames else None
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else (_repo_root() / DEFAULT_OUT_REL)
    res = generate_trilogy_in_blender(
        cache_dir=pathlib.Path(args.cache_dir),
        out_dir=out_dir,
        fps=args.fps,
        render_keyframes=args.render_keyframes,
        render_video=args.render_video,
        res_x=args.res_x,
        res_y=args.res_y,
        samples=args.samples,
        qa_frames=qa_list,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
