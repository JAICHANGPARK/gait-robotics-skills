---
name: gait-robot-3d-engineering-builds
description: >-
  Generates a standalone, zero-CDN, offline 12-mode full-system 3D digital-twin
  engineering studio inspired by @meta_pavy's 13-panel "Designing an Entire LNG
  Carrier with Claude 3D Builds" workflow — tailored for complete-paralysis
  (SCI AIS A/B 12-DOF), incomplete-paralysis (6-DOF), and lightweight daily
  assist (2-DOF) gait exoskeletons. Produces >= 26 distinct watertight manifold
  parts across Structure, Outfitting, Interior Machinery (15S4P battery core,
  copper busbar, 8L FOC PCB, eGaN heatsink, dual STO relay, Jetson/MCU bay,
  dissected QDD stator/windings/rotor/planetary/THK RB bearing/encoder, 3-zone
  GRF load cells), and Cuffs; two crisp black-on-white multi-sheet 2D General
  Arrangement SVG CAD plates (GA-01 & GA-02); 12 interactive WebGL 1.0 PBR & 2D
  engineering simulation modes with floating 3D callout pills, dark-glass bottom
  control sheets, 20x thermal wall-stack inset, modal vertex deformation, GPU
  X/Y/Z section clipping, circle-lasso Change requests, and honest analytical
  disclaimers; plus 12-file CLI & pure-JS in-browser .3MF/.STL/.STEP/.GLB/.OBJ
  exports. Use whenever the user asks for an all-in-one 3D engineering studio,
  digital twin, interior cutaway, multi-sheet GA drawings, or multi-physics
  interactive review of a gait robot from a single prompt.
  KO: 3D 엔지니어링 스튜디오, 절개도, 디지털 트윈.
---

# Gait Robot 3D Engineering Builds Studio (`@meta_pavy` 13-Panel Parity)

All-in-one **Full-System 3D Digital-Twin Engineering Studio** skill connecting [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md), [gait-robot-bearings-motors-and-drivetrain](../gait-robot-bearings-motors-and-drivetrain/SKILL.md), and [gait-robot-interactive-simulator](../gait-robot-interactive-simulator/SKILL.md).

## 1. Quick Start (Single-Command 12-File Studio Bundle)

```bash
uv run python skills/gait-robot-3d-engineering-builds/scripts/generate_3d_engineering_builds_studio.py \
  --profile complete_sci_12dof \
  --patient-mass-kg 100 \
  --height-m 1.78 \
  --terrain stair_ascent \
  --out-dir ./eng3d_out
```

Open `./eng3d_out/gait_3d_engineering_builds_studio.html` in any browser (**100% offline, zero external CDNs**).

## 2. 13-Panel Capability Matrix

| Panel | Studio Mode / Sheet | Engineering Output & Controls |
| :---: | :--- | :--- |
| **1** | `1. Structure` | `36` distinct watertight parts (`structure` / `outfitting` / `interior` / `cuff`), layer toggles, explode slider, per-part numeric editor (`SX/SY/SZ`, `DX/DY/DZ`, color) |
| **2** | `3. 2D GA` (`GA-01`, `GA-02`) | Two crisp **black-on-white** vector CAD plates: Outboard Profile + Centerline Cutaway Section (`GA-01`), Pelvis Plan + Concentric QDD Section + 3-Zone Footplate GRF Plan (`GA-02`) with **`CONCEPT — NOT FOR CONSTRUCTION`** |
| **3** | `2. Cutaway` | Auto GPU Y-section clip with amber interior cut wall, bottom floating pill bar **`보기` / `측정` / `변경` / `초기화`**, freehand **Circle-Lasso** Change prompt generator |
| **4** | `4. Gait Lab` | Speed, Assist `%`, Terrain (`flat_walk` / `stair_ascent` / `ramp_12deg`) sliders, peak GRF, `추정값` toggle |
| **5** | `5. Stability 6/6` | Live ZMP/CoM/GZ-equivalent restoring curve diagram, `Lean 0–25°` & `Patient mass 40–130 kg`, **`Meets 6 of 6 criteria`** |
| **6** | `6. Modal` | Real-time 3D **vertex-deformed** `1-node / 2-node / 3-node` bending/torsional heatmap, floating **`Node`** pins, Hz & real period |
| **7** | `7. X-Ray Energy` | Ghosted exterior shell revealing Battery, Regen, Inverter/Cu Loss & Avionics floating 3D pills, walking speed sweep |
| **8** | `8. Thermal 2D` | 2D cross-section conduction contour + **20× Enlarged Wall-Stack Inset** (`MOSFET Tj → Stator → Al 7075 → Air Gap → EVA/TPU → Skin <= 41°C`), Ambient slider |
| **9** | `9. QDD/Sole` | Planetary gear mesh animation (`gear_mesh_hz`) + 3-zone heel/midfoot/forefoot shock wave, Resonant/Shock test, Cadence slider |
| **10** | `10. Envelope` | Pelvis excursion `±cm`, foot clearance `±cm`, trunk pitch `±°`, wave/slope scale slider |
| **11** | `11. Comp FEA` | Isolated `hip_yoke_L` + `thigh_tube_L` with stress colormap, 3D load arrows, **`안전율 ≈ X.X`**, explicit disclaimer **`이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다`** |
| **12** | `12. Press/Bend` | Sub-tabs for Cuff Contact Pressure (`kPa`), Convective Airflow (`W/m²·K`), and Full-Body Bending Moment (`heel_strike` / `push_off` / `stair_ascent` / `sit_to_stand`) |
| **13** | `Build it ▾` | Pure-JS 1-click downloads (`.3MF`, `.STL`, `.STEP`, `.GLB`, `.OBJ`, `GA-01/02 .SVG`, `.CSV`, `.JSON`) + local `.STL`/`.JSON` import |

## 3. Executable Scripts & Tests

| Script | Purpose |
| :--- | :--- |
| [scripts/engineering_twin_models.py](./scripts/engineering_twin_models.py) | 3 profiles, `>= 26` watertight parts across 4 layers, 12-panel analytical twin solver, `.STL`/`.3MF`/`.STEP`/`.GLB`/`.OBJ`/`.MTL`/`.CSV`/`.MD` exporters |
| [scripts/ga_drawing_sheets_svg.py](./scripts/ga_drawing_sheets_svg.py) | Pure-Python crisp black-on-white multi-sheet CAD SVG generator (`GA-01` & `GA-02`) |
| [scripts/generate_3d_engineering_builds_studio.py](./scripts/generate_3d_engineering_builds_studio.py) | Offline 12-mode WebGL 1.0 PBR studio HTML generator & 12-file CLI bundler |
| [scripts/subsystem_cutaway_explainer.py](./scripts/subsystem_cutaway_explainer.py) | Declarative `subject.json` validator & fixed offline WebGL cutaway explainer builder for **6 gait-robot subsystems** (`qdd_actuator`, `sto_safety_brake`, `battery_bms_pack`, `foot_grf_sensor`, `bowden_hip_drive`, `crossed_roller_bearing`) inspired by `boraiks/illustrate` |
| [scripts/explainer_qa_and_quote_verifier.py](./scripts/explainer_qa_and_quote_verifier.py) | Verbatim quote verification gate (`quotes.py` pattern) + static offline-HTML audit + 4-state headless Chrome visual QA contact sheet (`look.py` / `contact_sheet.py` pattern) |
| [scripts/test_3d_engineering_builds.py](./scripts/test_3d_engineering_builds.py) | 12 unit tests covering profiles, watertight geometry, multi-physics invariants, GA SVGs, binary CAD exports & offline HTML parity |
| [scripts/test_cutaway_explainer_and_qa.py](./scripts/test_cutaway_explainer_and_qa.py) | 10 unit tests covering declarative validation, floating-part/unsourced-claim rejection, verbatim quote checks, JS syntax & QA contact sheet |

```bash
# Run all 22 Skill #19 unit tests
uv run python -m unittest discover -s skills/gait-robot-3d-engineering-builds/scripts -p "test_*.py" -v

# Generate patient/therapist subsystem cutaway explainers (6 built-in subsystems)
uv run python skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py --all --out-dir ./cutaway_out

# Verify verbatim doc quotes + generate 4-state visual QA contact sheet
uv run python skills/gait-robot-3d-engineering-builds/scripts/explainer_qa_and_quote_verifier.py \
  --subject-json ./cutaway_out/qdd_actuator_subject.json \
  --html ./cutaway_out/qdd_actuator_cutaway_explainer.html \
  --repo-root . --capture --out-dir ./cutaway_qa_out
```

## 4. Patient / Therapist Subsystem Cutaway Explainer Mode (`v1.39.0`)

Complements the engineer-facing 13-panel studio with a warm, reference-book-style **interactive subsystem cutaway** for patients, caregivers, therapists, and IRB consent reviews (inspired by `boraiks/illustrate`, MIT — see [`docs/11-interactive-cutaway-explainers-and-visual-qa.md`](../../docs/11-interactive-cutaway-explainers-and-visual-qa.md)):

- **Schema-first / Zero-drawing-code:** Agents author declarative `subject.json` (`8–16` parts, `4–6` guided steps, `support_parent` graph, sourced `side_boxes` & `facts`); `validate_subject()` blocks floating parts and `UNSOURCED_CLAIM` entries before HTML compilation.
- **Deterministic Visual QA Hooks:** Query parameters `?cutaway=55&step=1&control=60` let `explainer_qa_and_quote_verifier.py` capture 4 repeatable states into a self-critique contact sheet (`closed`, `half_cut`, `full_cut`, `peak_control`).
- **Verbatim Citation Traceability:** Every side box and verified fact requires a real verbatim `source_quote` checked against tracked local docs (or live URLs via `--fetch-web`).

## 5. Reference Documentation

- [references/01-meta-pavy-13-panel-digital-twin-architecture.md](./references/01-meta-pavy-13-panel-digital-twin-architecture.md) — Exact `@meta_pavy` 13-panel design grammar, analytical equations, UX architecture, and accredited solver hand-off.
- [../../docs/11-interactive-cutaway-explainers-and-visual-qa.md](../../docs/11-interactive-cutaway-explainers-and-visual-qa.md) — `boraiks/illustrate` pattern adoption, 6 subsystem recipes, visual QA workflow, and optional companion-skill guide.

## 6. Honest Estimate & Regulatory Safety Disclaimer

> **CONCEPT — NOT FOR CONSTRUCTION / CLINICAL USE.** All analytical 1D/2D/beam calculations (`이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다`) are strictly for rapid concept exploration and design review. Final structural, electromagnetic, thermal, and dynamic verification **must** be performed in **FreeCAD / CalculiX / Elmer FEM / MuJoCo / Ngspice** and accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78 / ISO 14971** (or **ISO 13482**) laboratories prior to human trials.
