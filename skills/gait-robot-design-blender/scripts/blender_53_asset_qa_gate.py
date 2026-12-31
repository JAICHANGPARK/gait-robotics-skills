#!/usr/bin/env python3
"""Blender 5.3 Headless Asset QA, Round-Trip GLB & Camera-Framing Gate.

Pure Python 3 standard library imports ONLY at module top-level.
Blender `bpy` / `bmesh` operations execute strictly inside an isolated headless
subprocess (`--background --factory-startup --python <self> -- --_internal-*`),
NEVER inside an active Blender Lab MCP session.

Design patterns adapted with attribution from EL4CTEO/blender-skills (MIT License):
  - Profile-driven QA (`web_viewer`, `render`, `print`)
  - Structured exit codes: 0=ok/pass, 1=runtime error, 2=Blender missing, 3=--require-pass failed
  - Re-open export round-trip verification (`.glb`/`.gltf`/`.stl`/`.blend`)
  - Normalized safe-area camera framing (`safe=[L,B,R,T]`, `min_fill`, `tightest_margins`)

Subcommands:
  --which
  qa           <asset> [--profile web_viewer|render|print] [--max-tris N] [--max-mb F]
                       [--ground-tol-m F] [--require-pass] [--json-out <path>]
  frame-check  [--demo | --config-json <path>] [--require-pass]
  review-shots <asset> --out-sheet <png> [--res 640] [--json-out <path>]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# Exit codes (EL4CTEO/blender-skills convention, MIT)
# ---------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_UNAVAILABLE = 2
EXIT_QA_FAILED = 3


def find_blender_executable() -> Optional[Path]:
    env = os.environ.get("BLENDER_EXE", "").strip()
    candidates: List[Path] = []
    if env:
        candidates.append(Path(env))
    candidates.append(Path("/Applications/Blender.app/Contents/MacOS/Blender"))
    which = shutil.which("blender")
    if which:
        candidates.append(Path(which))
    for c in candidates:
        if c.exists() and os.access(c, os.X_OK):
            return c
    return None


def probe_blender() -> Dict[str, Any]:
    exe = find_blender_executable()
    if not exe:
        return {"found": False, "executable": None, "version": None}
    ver = None
    try:
        out = subprocess.check_output([str(exe), "--version"], text=True, stderr=subprocess.STDOUT, timeout=15)
        ver = out.splitlines()[0].strip() if out.splitlines() else None
    except Exception:
        ver = None
    return {"found": True, "executable": str(exe), "version": ver}


# ---------------------------------------------------------------------------
# Pure stdlib profile QA rule evaluator (testable without Blender)
# ---------------------------------------------------------------------------

def evaluate_qa_metrics(
    metrics: Dict[str, Any],
    profile: str = "web_viewer",
    max_tris: int = 350000,
    max_mb: float = 15.0,
    ground_tol_m: float = 0.02,
) -> Tuple[bool, List[str], List[str]]:
    if profile not in ("web_viewer", "render", "print"):
        raise ValueError(f"Unsupported QA profile: {profile}")

    errors: List[str] = []
    warnings: List[str] = []

    mesh_objs = int(metrics.get("mesh_objects", 0))
    total_tris = int(metrics.get("total_triangles", 0))
    file_mb = float(metrics.get("file_mb", 0.0))
    neg_scale = int(metrics.get("negative_scale_objects", 0))
    unapplied_scale = int(metrics.get("unapplied_scale_objects", 0))
    empty_mats = int(metrics.get("empty_material_slots", 0))
    unassigned_mats = int(metrics.get("unassigned_material_objects", 0))
    non_manifold = int(metrics.get("non_manifold_edges", 0))
    boundary = int(metrics.get("boundary_edges", 0))
    wire_edges = int(metrics.get("wire_edges", 0))
    zero_area = int(metrics.get("zero_area_faces", 0))
    inverted_shells = int(metrics.get("inverted_closed_shells", 0))
    ground_z = float(metrics.get("ground_z_m", 0.0))

    # Universal hard gates
    if mesh_objs == 0:
        errors.append("no_mesh_objects")
    if total_tris == 0:
        errors.append("zero_triangles")
    if neg_scale > 0:
        errors.append(f"negative_scale_objects:{neg_scale}")
    if max_tris > 0 and total_tris > max_tris:
        errors.append(f"triangles_exceed_limit:{total_tris}>{max_tris}")
    if max_mb > 0 and file_mb > max_mb:
        errors.append(f"file_exceeds_max_mb:{file_mb:.3f}>{max_mb:.3f}")

    if profile in ("web_viewer", "render"):
        if empty_mats > 0:
            errors.append(f"empty_material_slots:{empty_mats}")
        if unassigned_mats > 0:
            errors.append(f"unassigned_material_objects:{unassigned_mats}")
        if unapplied_scale > 0:
            warnings.append(f"unapplied_scale_objects:{unapplied_scale}")
        if non_manifold > 0:
            warnings.append(f"non_manifold_edges:{non_manifold}")
        if inverted_shells > 0:
            warnings.append(f"inverted_closed_shells:{inverted_shells}")
        if abs(ground_z) > ground_tol_m:
            warnings.append(f"ground_z_offset_m:{ground_z:.4f}")
    elif profile == "print":
        if non_manifold > 0:
            errors.append(f"non_manifold_edges:{non_manifold}")
        if boundary > 0:
            errors.append(f"boundary_edges:{boundary}")
        if wire_edges > 0:
            errors.append(f"wire_edges:{wire_edges}")
        if zero_area > 0:
            errors.append(f"zero_area_faces:{zero_area}")
        if inverted_shells > 0:
            errors.append(f"inverted_closed_shells:{inverted_shells}")

    return (len(errors) == 0), errors, warnings


# ---------------------------------------------------------------------------
# Pure stdlib camera safe-area framing evaluator
# ---------------------------------------------------------------------------

def _vsub(a: Sequence[float], b: Sequence[float]) -> Tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vdot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vcross(a: Sequence[float], b: Sequence[float]) -> Tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vnorm(a: Sequence[float]) -> Tuple[float, float, float]:
    mag = math.sqrt(_vdot(a, a))
    if mag < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / mag, a[1] / mag, a[2] / mag)


def _bbox_corners(bbox: Dict[str, Any]) -> List[Tuple[float, float, float]]:
    mn = bbox["min"]
    mx = bbox["max"]
    return [
        (float(x), float(y), float(z))
        for x in (mn[0], mx[0])
        for y in (mn[1], mx[1])
        for z in (mn[2], mx[2])
    ]


def evaluate_camera_framing(
    camera: Dict[str, Any],
    subject_bboxes: Sequence[Dict[str, Any]],
    safe: Tuple[float, float, float, float] = (0.05, 0.05, 0.95, 0.95),
    min_fill: float = 0.35,
) -> Dict[str, Any]:
    """Evaluate perspective camera framing against normalized safe area [L, B, R, T]."""
    loc = camera["location"]
    tgt = camera["target"]
    up_hint = camera.get("up", (0.0, 0.0, 1.0))
    lens_mm = float(camera.get("lens_mm", 42.0))
    sensor_w = float(camera.get("sensor_width_mm", 36.0))
    res_x = float(camera.get("res_x", 1280))
    res_y = float(camera.get("res_y", 960))
    clip_start = float(camera.get("clip_start", 0.01))
    clip_end = float(camera.get("clip_end", 50.0))

    aspect = res_x / max(res_y, 1.0)
    sensor_h = sensor_w / max(aspect, 1e-6)
    half_tan_x = (0.5 * sensor_w) / max(lens_mm, 1e-6)
    half_tan_y = (0.5 * sensor_h) / max(lens_mm, 1e-6)

    fwd = _vnorm(_vsub(tgt, loc))
    right = _vnorm(_vcross(fwd, up_hint))
    if _vdot(right, right) < 1e-8:
        right = (1.0, 0.0, 0.0)
    up = _vnorm(_vcross(right, fwd))

    pts: List[Tuple[float, float, float]] = []
    for bb in subject_bboxes:
        pts.extend(_bbox_corners(bb))
    if not pts:
        return {"ok": False, "pass": False, "errors": ["no_subject_points"], "bounds": None}

    us: List[float] = []
    vs: List[float] = []
    errors: List[str] = []
    behind_cnt = 0
    near_cnt = 0
    far_cnt = 0

    for p in pts:
        d = _vsub(p, loc)
        zc = _vdot(d, fwd)
        xc = _vdot(d, right)
        yc = _vdot(d, up)
        if zc <= 0.0:
            behind_cnt += 1
            continue
        if zc < clip_start:
            near_cnt += 1
        if zc > clip_end:
            far_cnt += 1
        u = 0.5 + 0.5 * (xc / (zc * half_tan_x))
        v = 0.5 + 0.5 * (yc / (zc * half_tan_y))
        us.append(u)
        vs.append(v)

    if behind_cnt > 0:
        errors.append(f"behind_camera:{behind_cnt}")
    if near_cnt > 0:
        errors.append(f"near_clip:{near_cnt}")
    if far_cnt > 0:
        errors.append(f"far_clip:{far_cnt}")
    if not us:
        return {
            "ok": True,
            "pass": False,
            "errors": errors or ["no_projectable_points"],
            "bounds": None,
            "fill": 0.0,
            "underfilled": True,
        }

    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    sl, sb, sr, st = safe

    if u0 < sl:
        errors.append(f"clip_left:{u0:.3f}<{sl:.3f}")
    if u1 > sr:
        errors.append(f"clip_right:{u1:.3f}>{sr:.3f}")
    if v0 < sb:
        errors.append(f"clip_bottom:{v0:.3f}<{sb:.3f}")
    if v1 > st:
        errors.append(f"clip_top:{v1:.3f}>{st:.3f}")

    fill_w = (u1 - u0) / max(sr - sl, 1e-6)
    fill_h = (v1 - v0) / max(st - sb, 1e-6)
    fill = max(fill_w, fill_h)
    underfilled = fill < min_fill
    if underfilled:
        errors.append(f"underfilled:{fill:.3f}<{min_fill:.3f}")

    return {
        "ok": True,
        "pass": len(errors) == 0,
        "safe": list(safe),
        "bounds": [round(u0, 4), round(v0, 4), round(u1, 4), round(v1, 4)],
        "fill": round(fill, 4),
        "underfilled": underfilled,
        "tightest_margins": {
            "left": round(u0 - sl, 4),
            "right": round(sr - u1, 4),
            "bottom": round(v0 - sb, 4),
            "top": round(st - v1, 4),
        },
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Headless Blender 5.3 worker functions (invoked only inside Blender)
# ---------------------------------------------------------------------------

def _blender_import_asset(asset_path: Path) -> None:
    import bpy  # type: ignore[import-not-found]  # noqa: PLC0415

    ext = asset_path.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(asset_path))
        return
    # Clear startup scene inside isolated headless --factory-startup worker
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(asset_path))
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=str(asset_path), global_scale=0.001)
    else:
        raise RuntimeError(f"Unsupported asset format: {ext}")


def _internal_blender_qa(args: argparse.Namespace) -> int:
    import bmesh  # type: ignore[import-not-found]  # noqa: PLC0415
    import bpy  # type: ignore[import-not-found]  # noqa: PLC0415
    from mathutils import Vector  # type: ignore[import-not-found]  # noqa: PLC0415

    asset_path = Path(args.asset).resolve()
    _blender_import_asset(asset_path)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]

    total_verts = 0
    total_tris = 0
    non_manifold = 0
    boundary = 0
    wire_edges = 0
    loose_verts = 0
    zero_area = 0
    neg_scale = 0
    unapplied_scale = 0
    empty_mat_slots = 0
    unassigned_mat_objs = 0
    inverted_shells = 0
    mat_names = set()

    bb_min = [float("inf"), float("inf"), float("inf")]
    bb_max = [float("-inf"), float("-inf"), float("-inf")]
    obj_summaries: List[Dict[str, Any]] = []

    for obj in mesh_objs:
        mw = obj.matrix_world
        if mw.determinant() < 0.0:
            neg_scale += 1
        sc = obj.scale
        if max(abs(sc.x - 1.0), abs(sc.y - 1.0), abs(sc.z - 1.0)) > 1e-3:
            unapplied_scale += 1

        if len(obj.material_slots) == 0:
            unassigned_mat_objs += 1
        else:
            for slot in obj.material_slots:
                if slot.material is None:
                    empty_mat_slots += 1
                else:
                    mat_names.add(slot.material.name)

        obj_eval = obj.evaluated_get(depsgraph)
        me = obj_eval.to_mesh()
        bm = bmesh.new()
        try:
            bm.from_mesh(me)
            bm.transform(mw)
            bm.normal_update()
            n_v = len(bm.verts)
            n_tri = sum(max(0, len(f.verts) - 2) for f in bm.faces)
            n_nm = sum(1 for e in bm.edges if not e.is_manifold)
            n_bnd = sum(1 for e in bm.edges if e.is_boundary)
            n_wire = sum(1 for e in bm.edges if e.is_wire)
            n_lv = sum(1 for v in bm.verts if not v.link_edges)
            n_za = sum(1 for f in bm.faces if f.calc_area() <= 1e-12)
            is_closed = (n_nm == 0 and n_bnd == 0 and len(bm.faces) >= 4)
            vol = float(bm.calc_volume(signed=True)) if is_closed else 0.0
            if is_closed and vol < -1e-9:
                inverted_shells += 1

            for v in bm.verts:
                co = v.co
                for ax in range(3):
                    if co[ax] < bb_min[ax]:
                        bb_min[ax] = float(co[ax])
                    if co[ax] > bb_max[ax]:
                        bb_max[ax] = float(co[ax])

            total_verts += n_v
            total_tris += n_tri
            non_manifold += n_nm
            boundary += n_bnd
            wire_edges += n_wire
            loose_verts += n_lv
            zero_area += n_za

            obj_summaries.append({
                "name": obj.name,
                "verts": n_v,
                "tris": n_tri,
                "non_manifold": n_nm,
                "boundary": n_bnd,
                "materials": [s.material.name for s in obj.material_slots if s.material],
            })
        finally:
            bm.free()
            obj_eval.to_mesh_clear()

    if math.isinf(bb_min[0]):
        bbox_m = None
        ground_z = 0.0
    else:
        bbox_m = {
            "x0": round(bb_min[0], 4), "y0": round(bb_min[1], 4), "z0": round(bb_min[2], 4),
            "x1": round(bb_max[0], 4), "y1": round(bb_max[1], 4), "z1": round(bb_max[2], 4),
            "dx": round(bb_max[0] - bb_min[0], 4),
            "dy": round(bb_max[1] - bb_min[1], 4),
            "dz": round(bb_max[2] - bb_min[2], 4),
        }
        ground_z = bb_min[2]

    file_mb = asset_path.stat().st_size / (1024.0 * 1024.0)
    metrics = {
        "file_mb": round(file_mb, 3),
        "mesh_objects": len(mesh_objs),
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "materials_count": len(mat_names),
        "empty_material_slots": empty_mat_slots,
        "unassigned_material_objects": unassigned_mat_objs,
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
        "wire_edges": wire_edges,
        "loose_verts": loose_verts,
        "zero_area_faces": zero_area,
        "negative_scale_objects": neg_scale,
        "unapplied_scale_objects": unapplied_scale,
        "inverted_closed_shells": inverted_shells,
        "ground_z_m": round(ground_z, 4),
        "world_bbox_m": bbox_m,
    }
    passed, errors, warnings = evaluate_qa_metrics(
        metrics,
        profile=args.profile,
        max_tris=args.max_tris,
        max_mb=args.max_mb,
        ground_tol_m=args.ground_tol_m,
    )
    report = {
        "ok": True,
        "pass": passed,
        "blender_version": bpy.app.version_string,
        "profile": args.profile,
        "file": str(asset_path),
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
        "objects": obj_summaries,
    }
    Path(args.internal_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return EXIT_OK


def _internal_blender_review_shots(args: argparse.Namespace) -> int:
    import bpy  # type: ignore[import-not-found]  # noqa: PLC0415
    from mathutils import Vector  # type: ignore[import-not-found]  # noqa: PLC0415

    asset_path = Path(args.asset).resolve()
    out_dir = Path(args.internal_out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    _blender_import_asset(asset_path)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No mesh objects found for review-shots")

    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = 0.5 * (mn + mx)
    radius = max(0.05, 0.5 * (mx - mn).length)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = args.res
    scene.render.resolution_y = args.res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    cam_d = bpy.data.cameras.new("ReviewCam")
    cam_d.lens = 50.0
    cam_d.clip_start = 0.005
    cam_d.clip_end = max(50.0, radius * 20.0)
    cam_o = bpy.data.objects.new("ReviewCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    dist = radius * 3.1
    views = {
        "front": center + Vector((dist, 0.0, 0.0)),
        "right": center + Vector((0.0, dist, 0.0)),
        "rear": center + Vector((-dist, 0.0, 0.0)),
        "three_quarter": center + Vector((dist * 0.72, dist * 0.65, dist * 0.42)),
    }
    saved = {}
    for name, loc in views.items():
        cam_o.location = loc
        direction = center - loc
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        vp = out_dir / f"review_{name}.png"
        scene.render.filepath = str(vp)
        bpy.ops.render.render(write_still=True)
        saved[name] = str(vp)
    (out_dir / "views.json").write_text(json.dumps(saved, indent=2), encoding="utf-8")
    return EXIT_OK


# ---------------------------------------------------------------------------
# Subprocess wrappers (pure stdlib)
# ---------------------------------------------------------------------------

def _run_blender_qa(args: argparse.Namespace) -> int:
    exe = find_blender_executable()
    if not exe:
        print(json.dumps({"ok": False, "error": "Blender executable not found (set BLENDER_EXE)"}))
        return EXIT_UNAVAILABLE
    asset = Path(args.asset)
    if not asset.exists():
        print(json.dumps({"ok": False, "error": f"Asset not found: {asset}"}))
        return EXIT_ERROR

    with tempfile.TemporaryDirectory() as td:
        out_json = Path(td) / "qa.json"
        cmd = [
            str(exe), "--background", "--factory-startup",
            "--python", str(Path(__file__).resolve()),
            "--", "_internal-qa",
            "--asset", str(asset.resolve()),
            "--profile", args.profile,
            "--max-tris", str(args.max_tris),
            "--max-mb", str(args.max_mb),
            "--ground-tol-m", str(args.ground_tol_m),
            "--internal-out", str(out_json),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if proc.returncode != 0 or not out_json.exists():
            print(json.dumps({
                "ok": False,
                "error": "Blender QA subprocess failed",
                "returncode": proc.returncode,
                "stderr_tail": proc.stderr[-1200:],
            }, indent=2))
            return EXIT_ERROR
        report = json.loads(out_json.read_text(encoding="utf-8"))

    txt = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    if args.require_pass and not report.get("pass"):
        return EXIT_QA_FAILED
    return EXIT_OK


def _run_review_shots(args: argparse.Namespace) -> int:
    exe = find_blender_executable()
    if not exe:
        print(json.dumps({"ok": False, "error": "Blender executable not found (set BLENDER_EXE)"}))
        return EXIT_UNAVAILABLE
    asset = Path(args.asset)
    if not asset.exists():
        print(json.dumps({"ok": False, "error": f"Asset not found: {asset}"}))
        return EXIT_ERROR

    with tempfile.TemporaryDirectory() as td:
        out_dir = Path(td) / "shots"
        cmd = [
            str(exe), "--background", "--factory-startup",
            "--python", str(Path(__file__).resolve()),
            "--", "_internal-review",
            "--asset", str(asset.resolve()),
            "--res", str(args.res),
            "--internal-out-dir", str(out_dir),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if proc.returncode != 0 or not (out_dir / "views.json").exists():
            print(json.dumps({"ok": False, "error": "Blender review-shots failed", "stderr_tail": proc.stderr[-1200:]}))
            return EXIT_ERROR
        views = json.loads((out_dir / "views.json").read_text(encoding="utf-8"))
        out_sheet = Path(args.out_sheet)
        out_sheet.parent.mkdir(parents=True, exist_ok=True)
        composed = False
        try:
            from PIL import Image  # type: ignore[import-not-found]  # noqa: PLC0415
            order = ["front", "right", "rear", "three_quarter"]
            imgs = [Image.open(views[k]).convert("RGB") for k in order]
            w, h = imgs[0].size
            sheet = Image.new("RGB", (w * 2, h * 2), (240, 244, 248))
            for idx, im in enumerate(imgs):
                sheet.paste(im, ((idx % 2) * w, (idx // 2) * h))
            sheet.save(out_sheet)
            composed = True
        except Exception:
            shutil.copy2(views["three_quarter"], out_sheet)
        res = {"ok": True, "sheet": str(out_sheet), "composed_2x2": composed, "views": list(views.keys())}
        if args.json_out:
            Path(args.json_out).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(res, indent=2))
        return EXIT_OK


def _parse_argv() -> List[str]:
    argv = sys.argv[1:]
    if "--" in argv and "_internal-" in " ".join(argv[argv.index("--") + 1:]):
        return argv[argv.index("--") + 1:]
    return argv


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(argv) if argv is not None else _parse_argv()
    ap = argparse.ArgumentParser(description="Blender 5.3 Headless Asset QA, Round-Trip GLB & Camera-Framing Gate")
    ap.add_argument("--which", action="store_true", help="Print discovered Blender executable and version JSON")
    sub = ap.add_subparsers(dest="cmd")

    p_qa = sub.add_parser("qa", help="Round-trip headless Blender 5.3 mesh/material/transform QA")
    p_qa.add_argument("asset")
    p_qa.add_argument("--profile", choices=("web_viewer", "render", "print"), default="web_viewer")
    p_qa.add_argument("--max-tris", type=int, default=350000)
    p_qa.add_argument("--max-mb", type=float, default=15.0)
    p_qa.add_argument("--ground-tol-m", type=float, default=0.02)
    p_qa.add_argument("--require-pass", action="store_true")
    p_qa.add_argument("--json-out", default=None)

    p_fc = sub.add_parser("frame-check", help="Pure-stdlib camera safe-area & fill check")
    p_fc.add_argument("--demo", action="store_true")
    p_fc.add_argument("--config-json", default=None)
    p_fc.add_argument("--require-pass", action="store_true")

    p_rs = sub.add_parser("review-shots", help="Render 4-angle Workbench QA contact sheet")
    p_rs.add_argument("asset")
    p_rs.add_argument("--out-sheet", required=True)
    p_rs.add_argument("--res", type=int, default=640)
    p_rs.add_argument("--json-out", default=None)

    # Internal Blender worker subcommands
    p_iq = sub.add_parser("_internal-qa")
    p_iq.add_argument("--asset", required=True)
    p_iq.add_argument("--profile", required=True)
    p_iq.add_argument("--max-tris", type=int, required=True)
    p_iq.add_argument("--max-mb", type=float, required=True)
    p_iq.add_argument("--ground-tol-m", type=float, required=True)
    p_iq.add_argument("--internal-out", required=True)

    p_ir = sub.add_parser("_internal-review")
    p_ir.add_argument("--asset", required=True)
    p_ir.add_argument("--res", type=int, required=True)
    p_ir.add_argument("--internal-out-dir", required=True)

    args = ap.parse_args(raw)

    if args.which:
        info = probe_blender()
        print(json.dumps(info, indent=2))
        return EXIT_OK if info["found"] else EXIT_UNAVAILABLE

    if args.cmd == "_internal-qa":
        return _internal_blender_qa(args)
    if args.cmd == "_internal-review":
        return _internal_blender_review_shots(args)
    if args.cmd == "qa":
        return _run_blender_qa(args)
    if args.cmd == "review-shots":
        return _run_review_shots(args)
    if args.cmd == "frame-check":
        if args.demo or not args.config_json:
            cam = {"location": (2.35, 2.05, 1.30), "target": (-0.06, 0.0, 0.72), "lens_mm": 42.0, "res_x": 1280, "res_y": 960}
            bbs = [{"min": (-0.43, -0.35, 0.0), "max": (0.20, 0.35, 1.46)}]
            res = evaluate_camera_framing(cam, bbs, safe=(0.05, 0.05, 0.95, 0.95), min_fill=0.35)
        else:
            cfg = json.loads(Path(args.config_json).read_text(encoding="utf-8"))
            res = evaluate_camera_framing(
                cfg["camera"],
                cfg["subject_bboxes"],
                safe=tuple(cfg.get("safe", (0.05, 0.05, 0.95, 0.95))),
                min_fill=float(cfg.get("min_fill", 0.35)),
            )
        print(json.dumps(res, indent=2))
        if args.require_pass and not res.get("pass"):
            return EXIT_QA_FAILED
        return EXIT_OK

    ap.print_help()
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
