#!/usr/bin/env python3
"""Khronos-compatible GLB 2.0 binary validator & optional `gltf-validator` CI gate.

Pure Python 3 standard library at top level so offline CI works with zero extra installs.
Validates:
  - 12-byte GLB header (`magic == b"glTF"`, `version == 2`, exact total length)
  - 4-byte-aligned JSON (`0x4E4F534A`) and optional BIN (`0x004E4942`) chunks
  - `asset.version == "2.0"`, non-empty `scenes`/`nodes`/`meshes`
  - Every `bufferView` inside BIN byteLength & every `accessor` inside its `bufferView`
  - Every mesh primitive has a valid `POSITION` accessor with non-zero vertex/triangle count
  - File size ceiling (`--max-mb`, default `15.0 MB` for fast web viewers)
  - Optional `--khronos`: invokes external Khronos `gltf_validator` / `npx gltf-validator`
    and requires `numErrors == 0` AND `numWarnings == 0`.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence

GLB_MAGIC = b"glTF"
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

COMPONENT_BYTES = {
    5120: 1,  # BYTE
    5121: 1,  # UNSIGNED_BYTE
    5122: 2,  # SHORT
    5123: 2,  # UNSIGNED_SHORT
    5125: 4,  # UNSIGNED_INT
    5126: 4,  # FLOAT
}

TYPE_COMPONENTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}


def validate_glb_binary_stdlib(glb_path: pathlib.Path, max_mb: float = 15.0) -> Dict[str, Any]:
    """Validate a binary glTF 2.0 (.glb) file strictly with Python stdlib."""
    errors: List[str] = []
    warnings: List[str] = []
    stats: Dict[str, Any] = {
        "file": glb_path.name,
        "bytes": 0,
        "mb": 0.0,
        "nodes": 0,
        "meshes": 0,
        "primitives": 0,
        "materials": 0,
        "animations": 0,
        "vertices": 0,
        "triangles": 0,
    }
    if not glb_path.exists():
        return {"ok": False, "errors": [f"file_not_found:{glb_path.name}"], "warnings": [], "stats": stats}

    data = glb_path.read_bytes()
    size = len(data)
    stats["bytes"] = size
    stats["mb"] = round(size / (1024 * 1024), 3)
    if size > max_mb * 1024 * 1024:
        errors.append(f"file_exceeds_max_mb:{stats['mb']}>{max_mb}")
    if size < 20:
        errors.append(f"glb_too_short:{size}")
        return {"ok": False, "errors": errors, "warnings": warnings, "stats": stats}

    magic, version, total_len = struct.unpack_from("<4sII", data, 0)
    if magic != GLB_MAGIC:
        errors.append(f"bad_magic:{magic!r}")
    if version != 2:
        errors.append(f"unsupported_glb_version:{version}")
    if total_len != size:
        errors.append(f"length_mismatch:header={total_len}!=actual={size}")
    if size % 4 != 0:
        errors.append(f"unaligned_glb_size:{size}")

    offset = 12
    gltf_doc: Optional[Dict[str, Any]] = None
    bin_len = 0
    while offset + 8 <= size:
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        if chunk_len % 4 != 0:
            errors.append(f"unaligned_chunk_len:{chunk_len}")
        if offset + chunk_len > size:
            errors.append(f"truncated_chunk:type=0x{chunk_type:08X}")
            break
        chunk_bytes = data[offset:offset + chunk_len]
        offset += chunk_len
        if chunk_type == CHUNK_JSON:
            try:
                gltf_doc = json.loads(chunk_bytes.decode("utf-8").rstrip(" \x00"))
            except Exception as exc:
                errors.append(f"invalid_json_chunk:{exc}")
        elif chunk_type == CHUNK_BIN:
            bin_len = chunk_len

    if gltf_doc is None:
        errors.append("missing_json_chunk")
        return {"ok": False, "errors": errors, "warnings": warnings, "stats": stats}

    asset = gltf_doc.get("asset", {})
    if str(asset.get("version", "")) != "2.0":
        errors.append(f"invalid_asset_version:{asset.get('version')}")

    scenes = gltf_doc.get("scenes", [])
    nodes = gltf_doc.get("nodes", [])
    meshes = gltf_doc.get("meshes", [])
    materials = gltf_doc.get("materials", [])
    animations = gltf_doc.get("animations", [])
    buffers = gltf_doc.get("buffers", [])
    buffer_views = gltf_doc.get("bufferViews", [])
    accessors = gltf_doc.get("accessors", [])

    stats["nodes"] = len(nodes)
    stats["meshes"] = len(meshes)
    stats["materials"] = len(materials)
    stats["animations"] = len(animations)

    if not scenes:
        errors.append("empty_scenes")
    if not nodes:
        errors.append("empty_nodes")
    if not meshes:
        errors.append("empty_meshes")

    for bi, buf in enumerate(buffers):
        blen = int(buf.get("byteLength", 0))
        if "uri" not in buf and blen > bin_len:
            errors.append(f"buffer_{bi}_exceeds_bin_chunk:{blen}>{bin_len}")

    for bvi, bv in enumerate(buffer_views):
        b_idx = int(bv.get("buffer", -1))
        if b_idx < 0 or b_idx >= len(buffers):
            errors.append(f"bufferView_{bvi}_invalid_buffer:{b_idx}")
            continue
        b_off = int(bv.get("byteOffset", 0))
        b_len = int(bv.get("byteLength", 0))
        max_b = bin_len if "uri" not in buffers[b_idx] else int(buffers[b_idx].get("byteLength", 0))
        if b_off < 0 or b_len <= 0 or b_off + b_len > max_b:
            errors.append(f"bufferView_{bvi}_out_of_bounds:{b_off}+{b_len}>{max_b}")

    for ai, acc in enumerate(accessors):
        if "bufferView" not in acc:
            continue
        bv_idx = int(acc["bufferView"])
        if bv_idx < 0 or bv_idx >= len(buffer_views):
            errors.append(f"accessor_{ai}_invalid_bufferView:{bv_idx}")
            continue
        bv = buffer_views[bv_idx]
        comp_sz = COMPONENT_BYTES.get(int(acc.get("componentType", 0)), 0)
        n_comp = TYPE_COMPONENTS.get(str(acc.get("type", "")), 0)
        count = int(acc.get("count", 0))
        acc_off = int(acc.get("byteOffset", 0))
        stride = int(bv.get("byteStride", comp_sz * n_comp))
        if comp_sz == 0 or n_comp == 0 or count <= 0:
            errors.append(f"accessor_{ai}_invalid_schema")
            continue
        needed = acc_off + (count - 1) * stride + comp_sz * n_comp
        if needed > int(bv.get("byteLength", 0)):
            errors.append(f"accessor_{ai}_overflow:{needed}>{bv.get('byteLength')}")

    total_verts = 0
    total_tris = 0
    for mi, mesh in enumerate(meshes):
        prims = mesh.get("primitives", [])
        if not prims:
            errors.append(f"mesh_{mi}_no_primitives")
        for pi, prim in enumerate(prims):
            stats["primitives"] += 1
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                errors.append(f"mesh_{mi}_prim_{pi}_missing_POSITION")
                continue
            pos_idx = int(attrs["POSITION"])
            if 0 <= pos_idx < len(accessors):
                v_cnt = int(accessors[pos_idx].get("count", 0))
                total_verts += v_cnt
            else:
                errors.append(f"mesh_{mi}_prim_{pi}_bad_POSITION_idx:{pos_idx}")
                continue
            if "indices" in prim:
                i_idx = int(prim["indices"])
                if 0 <= i_idx < len(accessors):
                    total_tris += int(accessors[i_idx].get("count", 0)) // 3
                else:
                    errors.append(f"mesh_{mi}_prim_{pi}_bad_indices_idx:{i_idx}")
            else:
                total_tris += v_cnt // 3

    stats["vertices"] = total_verts
    stats["triangles"] = total_tris
    if total_tris == 0:
        errors.append("zero_triangles")

    return {"ok": len(errors) == 0 and len(warnings) == 0, "errors": errors, "warnings": warnings, "stats": stats}


def run_khronos_gltf_validator(glb_path: pathlib.Path) -> Dict[str, Any]:
    """Run external Khronos gltf_validator or `npx --yes gltf-validator` if available."""
    cli = shutil.which("gltf_validator")
    if cli:
        cmd = [cli, "-p", "-o", str(glb_path)]
    elif shutil.which("node"):
        js_driver = (
            "const fs=require('fs'),v=require('gltf-validator');"
            "const p=process.argv[1];"
            "v.validateBytes(new Uint8Array(fs.readFileSync(p)))"
            ".then(r=>console.log(JSON.stringify(r)))"
            ".catch(e=>{console.error(e);process.exit(2);});"
        )
        # Try locally cached/installed gltf-validator first
        proc_chk = subprocess.run(["node", "-e", "require.resolve('gltf-validator')"], capture_output=True)
        if proc_chk.returncode == 0:
            cmd = ["node", "-e", js_driver, str(glb_path)]
        else:
            return {"available": False, "reason": "gltf_validator_not_installed"}
    else:
        return {"available": False, "reason": "no_validator_cli"}

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode not in (0, 1):
        return {"available": True, "ok": False, "errors": [proc.stderr.strip()[:200]], "warnings": []}
    try:
        rep = json.loads(proc.stdout)
        iss = rep.get("issues", {})
        n_err = int(iss.get("numErrors", 0))
        n_wrn = int(iss.get("numWarnings", 0))
        return {
            "available": True,
            "ok": n_err == 0 and n_wrn == 0,
            "num_errors": n_err,
            "num_warnings": n_wrn,
            "num_infos": int(iss.get("numInfos", 0)),
        }
    except Exception as exc:
        return {"available": True, "ok": False, "errors": [str(exc)], "warnings": []}


def build_minimal_valid_glb(out_path: pathlib.Path) -> pathlib.Path:
    """Create a tiny valid 1-triangle GLB 2.0 file (pure stdlib) for self-test / CI."""
    verts = struct.pack("<9f", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    idxs = struct.pack("<3H", 0, 1, 2) + b"\x00\x00"  # padded to 4 bytes
    bin_data = verts + idxs
    gltf = {
        "asset": {"version": "2.0", "generator": "glb_gltf_validator_gate"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "buffers": [{"byteLength": len(bin_data)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(verts), "target": 34962},
            {"buffer": 0, "byteOffset": len(verts), "byteLength": 6, "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0], "max": [1, 1, 0]},
            {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"},
        ],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    header = struct.pack("<4sII", GLB_MAGIC, 2, total_len)
    payload = (
        header
        + struct.pack("<II", len(json_bytes), CHUNK_JSON)
        + json_bytes
        + struct.pack("<II", len(bin_data), CHUNK_BIN)
        + bin_data
    )
    out_path.write_bytes(payload)
    return out_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("glbs", nargs="*", type=pathlib.Path, help="One or more .glb files to validate")
    ap.add_argument("--demo", action="store_true", help="Synthesize & validate a minimal GLB 2.0")
    ap.add_argument("--max-mb", type=float, default=15.0, help="Max allowed .glb size in MiB")
    ap.add_argument("--khronos", action="store_true", help="Also run external Khronos validator if available")
    ap.add_argument("--out-json", type=pathlib.Path, help="Optional JSON report path")
    args = ap.parse_args(argv)

    results = []
    if args.demo:
        with tempfile.TemporaryDirectory() as td:
            p = build_minimal_valid_glb(pathlib.Path(td) / "demo_tri.glb")
            results.append(validate_glb_binary_stdlib(p, max_mb=args.max_mb))
    elif args.glbs:
        for p in args.glbs:
            rep = validate_glb_binary_stdlib(p, max_mb=args.max_mb)
            if args.khronos:
                kh = run_khronos_gltf_validator(p)
                rep["khronos_validator"] = kh
                if kh.get("available") and not kh.get("ok"):
                    rep["ok"] = False
            results.append(rep)
    else:
        ap.error("Pass one or more .glb files or --demo")
        return 2

    all_ok = all(r["ok"] for r in results)
    summary = {"all_ok": all_ok, "checked": len(results), "results": results}
    txt = json.dumps(summary, indent=2)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
