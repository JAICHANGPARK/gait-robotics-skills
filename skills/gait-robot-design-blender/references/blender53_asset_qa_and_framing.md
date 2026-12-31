# Blender 5.3 Headless Asset QA, Round-Trip GLB & Camera-Framing Workflow

> **MIT Attribution:** Profile-driven QA (`web_viewer`, `render`, `print`), structured exit codes (`0/1/2/3`), export round-trip verification, and normalized safe-area camera framing patterns are adapted with attribution from [`EL4CTEO/blender-skills`](https://github.com/EL4CTEO/blender-skills) (**MIT License**). All script code in `scripts/blender_53_asset_qa_gate.py` is authored cleanly for gait-robotics CAD/web-viewer pipelines.

## 1. Profile-Driven QA Matrix

Run `scripts/blender_53_asset_qa_gate.py qa <asset> --profile <profile> --require-pass` to re-open exported `.glb`/`.gltf`/`.stl`/`.blend` files inside an isolated **Blender 5.3** background process (`--background --factory-startup`):

| Profile | Hard Fail Conditions (`exit 3` with `--require-pass`) | Warning Conditions |
| :--- | :--- | :--- |
| **`web_viewer`** (default) | `mesh_objects == 0`, `zero_triangles`, `negative_scale_objects > 0`, `file_mb > max_mb` (`15.0`), `total_triangles > max_tris`, `empty_material_slots > 0`, `unassigned_material_objects > 0` | `unapplied_scale_objects`, `non_manifold_edges`, `inverted_closed_shells`, `|ground_z_m| > ground_tol_m` |
| **`render`** | Same hard mesh/material/budget gates as `web_viewer` | Topology blemishes acceptable if shaded silhouette renders cleanly |
| **`print`** | Universal gates **plus** `non_manifold_edges > 0`, `boundary_edges > 0`, `wire_edges > 0`, `zero_area_faces > 0`, `inverted_closed_shells > 0` | — |

### Exit Code Contract
| Exit | Meaning |
|---:|---|
| `0` | Execution succeeded (and `pass == true` when `--require-pass` is set) |
| `1` | Runtime error or malformed input asset |
| `2` | Blender executable not found (set `BLENDER_EXE` env var) |
| `3` | `--require-pass` set and QA/framing returned `pass == false` |

## 2. Export Round-Trip & Defect Triage Checklist

1. **Never trust the exporter alone:** Always re-open the exported `.glb` in a fresh headless Blender 5.3 process (`qa`) and verify:
   - World bounding box in meters (`dx, dy, dz`) and ground contact (`ground_z_m ≈ 0.000 m`).
   - Triangle count & file size (`< 15.0 MB` web viewer cap).
   - Zero empty material slots, zero negative-scale objects, and applied `(1,1,1)` scale.
2. **Visual contact sheet:** Render 4-angle Workbench QA previews (`front`, `right`, `rear`, `three_quarter`) with `review-shots` before publishing.
3. **Final studio lookdev:** Render final marketing/CDR images in **Blender 5.3 Cycles (Intel Embree CPU) + `AgX` + `OpenImageDenoise`**; never substitute Matplotlib wireframes for final showcases.
4. **Live MCP Safety Reminder:** `--factory-startup` is used **only** inside isolated `--background` CLI QA subprocesses spawned by `blender_53_asset_qa_gate.py`. **Never** call `bpy.ops.wm.read_factory_settings()` inside an active Blender Lab MCP session.

## 3. Normalized Safe-Area Camera Framing (`frame-check`)

Verify shot composition in pure Python stdlib without opening Blender:
- Safe rectangle `--safe [L, B, R, T]` (bottom-left origin, default `[0.05, 0.05, 0.95, 0.95]`).
- Detects `behind_camera`, `near_clip`, `far_clip`, `clip_left/right/bottom/top`, and `underfilled` (`fill < min_fill`).
- Reports exact `tightest_margins` so showcase heroes and animation frames never crop feet/backpacks or leave tiny subjects.

## 4. CLI Recipes

```bash
# 1) Discover Blender binary & version
python3 skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py --which

# 2) Round-trip GLB QA gate (exit 3 on failure)
python3 skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py qa \
  samples/heavy-48v-gait-assist/cad/titanstride_h48_web_viewer.glb \
  --profile web_viewer --max-mb 15.0 --require-pass

# 3) Pure-stdlib camera safe-area framing check
python3 skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py frame-check --demo --require-pass

# 4) 4-angle Workbench QA contact sheet
python3 skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py review-shots \
  samples/heavy-48v-gait-assist/cad/titanstride_h48_web_viewer.glb \
  --out-sheet /tmp/ts_review_2x2.png --res 640
```
