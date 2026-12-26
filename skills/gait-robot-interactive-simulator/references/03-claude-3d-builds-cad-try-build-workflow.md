# Full Claude 3D Builds Workflow (`v1.33.0` — WebGL PBR · Import · Design It · Try It · Build It)

Comprehensive engineering guide for the **offline, zero-CDN, pure-stdlib** Claude 3D Builds-parity workflow inside `gait-robot-interactive-simulator`, implemented by [cad_3d_builds_engine.py](../scripts/cad_3d_builds_engine.py) and [exoskeleton_3d_builds_studio.py](../scripts/exoskeleton_3d_builds_studio.py).

---

## 1. Feature Parity Matrix

| Pillar | Claude 3D Builds Capability | `gait-robotics-skills` (`v1.31.0`) Implementation |
| :--- | :--- | :--- |
| **Design It** | Interactive multi-part 3D CAD viewer | Shaded solid triangle-mesh Canvas renderer with directional lighting, back-face culling, and crisp CAD edges (100% offline, zero CDNs) |
| **Design It** | Parts Tree (inspect / hide / solo) | Named parts panel (`pelvis_frame`, `hip_actuator_l/r`, `hip_bearing_thk_l/r`, `hip_jointring_pcb_l/r`, CFRP tubes, cuffs, battery, insoles) with **Show/Hide**, **Solo Isolate**, mass (`g`), and `W×D×H mm` bounds |
| **Design It** | Camera presets & orbit/zoom/pan | **6 presets** (`Iso`, `Front`, `Back`, `Left`, `Right`, `Top`) + `Reset`, mouse-drag orbit, wheel zoom, Shift-drag pan |
| **Design It** | Exact numeric spec editing (`mm`) | Live inputs (`Pelvis Width`, `Thigh Tube OD`, `Wall Thickness`, `Hollow Bore ID`, `Patient Mass`, `Height`) re-building 3D meshes, stress, modal, thermal, BOM, and live `.STL`/`.OBJ` downloads |
| **Design It** | **Section / Cutaway views (`X/Y/Z`)** | True geometric triangle clipping against **independent X, Y, Z section planes** (`-100%..+100%` + Flip) with highlighted cut edges + X-ray toggle |
| **Design It** | **Exploded view (`Explode`)** | Multi-axis radial/vertical explosion (`0–100%`) with dashed alignment guide lines back to assembled origins |
| **Design It** | **Measure tool (`Measure`)** | Click any two 3D snap points/vertices to draw an annotated dimension line reporting exact `ΔL`, `ΔX`, `ΔY`, `ΔZ` (`mm`) |
| **Design It** | **Click-to-pin Change tool (`Change`)** | Click any 3D part face to drop numbered pins (`#1`, `#2`, ...) recording `part_id` + `(x, y, z) mm` + edit note; 1-click **Copy Agent Edit Prompt** & **Download `change_requests.json`** |
| **Try It** | **Physics & mechanism simulation** | Animated Moving-Mechanism tab (`Walking` / `Stair Ascent` / `Sit-to-Stand`) with interactive **Push (`+120 N`)** impulse & **E-Stop / Hardware STO Brake** trigger, live CoM/ZMP polygon (`6/6`), and 12-DOF torques (paired with real MuJoCo 3D via `mujoco_gait_sim.py`) |
| **Try It** | **Stress & thermal visualization** | **3D Mesh Heatmaps** (`CAD Material` / `Stress MPa` / `Thermal °C`) painted directly on every part face + dedicated Bending/Von Mises (`SF_static`, `SF_fatigue 10^7`), Modal (`f1/f2 Hz`), and `IEC 60601-1 ≤ 41°C` Thermal/Power tabs |
| **Build It** | **`.STL` / `.3MF` / `.STEP` / `.OBJ` export** | Pure-stdlib watertight binary **`.STL`**, multi-color ZIP/XML **`.3MF`**, **`ISO-10303-21 .STEP`**, Wavefront **`.OBJ` + `.MTL`**, plus companion `parametric_cadquery_build123d.py` |
| **Build It** | **Cutting templates, assembly guide & BOM** | Printable scaled **`cutting_drilling_templates.svg`** (100 mm scale bar + Print-to-PDF), step-by-step **`assembly_guide.md`** (torque/Loctite/STO checks), **`build_bom.csv`**, and **1-click browser downloads** |

---

## 2. CLI Quick Start

```bash
# Generate full 12-file Design It / Try It / Build It package
python3 skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py \
  --profile complete_sci_12dof \
  --patient-mass-kg 100 \
  --height-m 1.78 \
  --terrain stair_ascent \
  --pelvis-width-mm 350 \
  --thigh-od-mm 40 \
  --wall-mm 3.5 \
  --bore-id-mm 26 \
  --out-dir ./my_exo_3d_build

# Export fabrication CAD/template pack only
python3 skills/gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py \
  --profile complete_sci_12dof --thigh-od-mm 42 --out-dir ./my_exo_fab
```

---

## 3. Output Artifacts (12 Synchronized Files)

1. `gait_exoskeleton_3d_builds_studio.html` — Offline zero-CDN 7-tab interactive studio
2. `2d_general_arrangement_drawing.svg` — Anterior/Lateral/Cross-Section GA blueprint + BOM table
3. `studio_engineering_summary.json` — Full quantitative summary & stability criteria
4. `assembly.stl` — Watertight binary STL (`84 + 50 × N` bytes)
5. `assembly.3mf` — Multi-material colored 3MF archive (`unit="millimeter"`)
6. `assembly.step` — `ISO-10303-21` AP214 faceted B-Rep STEP assembly
7. `assembly.obj` & 8. `assembly.mtl` — Wavefront OBJ/MTL with named part objects
9. `parametric_cadquery_build123d.py` — Editable NURBS CAD companion script for FreeCAD/CadQuery/build123d
10. `cutting_drilling_templates.svg` — Printable scaled cutting/drilling template (`100 mm` ruler bar)
11. `assembly_guide.md` — Step-by-step mechanical/electrical/safety assembly guide
12. `build_bom.csv` — Part-level bill of materials with masses, dimensions, materials & fasteners

---

## 4. Engineering Disclaimer

All geometry, analytical stress/modal/thermal heatmaps, and fabrication exports are **concept pre-checks for education, research, simulation, and prototyping** — NOT certified CAD/FEA or approved medical devices. Always verify tolerances in FreeCAD/CadQuery/build123d, run real **CalculiX / Elmer FEM / MuJoCo 3D** verification, inspect print slices/scale bars before cutting, and complete accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78** (or **ISO 13482**) testing prior to human wear.
