---
name: gait-robot-technical-drawings
description: >-
  Generates monochrome ISO 128 / ISO 5457 / ISO 7200 multi-sheet engineering
  drawings (General Arrangement, hatched cross-sections, individual CNC/SLS part
  fabrication details, and HLR isometric exploded BOM sheets) directly from 3D
  B-Rep .STEP assemblies using OpenCASCADE HLRBRep_Algo hidden-line removal.
  Use when producing print-ready vector .SVG, multi-page .PDF, and high-res .PNG
  manufacturing drawing packs with zone grids, title blocks, stacked dimension
  chains, GD&T fits, and Checks on the Arrangement tables.
  KO: 2D 도면, 정투상, 단면도, ISO 128, JIS B 0001, DXF.
---

# Gait Robot — ISO 128 / ISO 7200 Technical Engineering Drawings

Reusable drafting runbook that converts 3D B-Rep `.STEP` assemblies into **monochrome, print-ready multi-sheet engineering drawings** matching industrial General Arrangement (GA) standards (ISO 128 line hierarchy, ISO 5457 `1–16 × A–M` zone border, ISO 7200 bottom-right title block, section hatching, and `CHECKS ON THE ARRANGEMENT` verification tables). Pairs directly with [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md) and [gait-robot-lightweight-daily-wearable](../gait-robot-lightweight-daily-wearable/SKILL.md).

## 1. Multi-Sheet Drawing Set Architecture

| Sheet ID | Drawing Type | Required Views & Elements |
| :--- | :--- | :--- |
| **`GA-101` (Sheet 1)** | General Arrangement (GA) | True HLR Front/Side/Top views, `A–A / B–B / C–C` cutting-plane arrows, stacked envelope dimensions, `PRINCIPAL PARTICULARS`, `CHECKS ON THE ARRANGEMENT`, `SHEETS OF THIS DRAWING` |
| **`SEC-201` (Sheet 2)** | Hatched Cross-Sections | True B-Rep planar cuts (`2:1` / `1.5:1`) with alternating 45°/135° ISO 128 material hatching, centerlines, bearing/gear fits (`H7/g6`, `H7/k6`), `GD&T & SEALING SCHEDULE` |
| **`DET-301` (Sheet 3)** | CNC / SLS Part Fabrication | 6-part HLR Front + Side/Section detail grid, PCD bolt circles, bore tolerances, `Ra` roughness callouts, `MACHINING & SURFACE TREATMENT SCHEDULE` |
| **`EXP-401` (Sheet 4)** | Exploded Views & BOM | Monochrome HLR isometric exploded sub-assemblies with dashed explosion axes, numbered callout balloons (`1..N`), full hardware/fastener/torque BOM |
| **`MOT-501` (Sheet 5)** | Motor Internals & Involute Gears | True OCCT HLR stator/coil/rotor/brake internals, mathematically exact involute Sun/Planet/Ring gears (`DIN 3960` / `ISO 1328`), meshed planetary stage + `5:1` 3-tooth detail view |
| **`BRG-601` (Sheet 6)** | Bearings & ISO 4762 Fasteners | Hatched `6802ZZ`/`6806-2RS` ball & `RU42`/`RB9016` crossed-roller V-groove sections, `ISO 4762` `M2.5–M5` (`ISO 6410` threads & 3/4 circle), `Nord-Lock` & `ISO 2338` dowels, joint stack-up |

## 2. Five-Step Engineering Drawing Workflow

1. **Select & Validate the 3D B-Rep Source**
   - Verify the master `.STEP` passes `interference_free == True` and `mechanically_connected == True` before drafting. Never project placeholder primitives as fabrication drawings. Read [01-iso128-hlr-drafting-standards.md](./references/01-iso128-hlr-drafting-standards.md).

2. **Extract Exact Hidden-Line-Removed (HLR) Curves & Cut Sections**
   - Run OpenCASCADE `OCP.HLRBRep_Algo` (`VCompound`, `OutLineVCompound`, optional `HCompound`) for orthographic/isometric views and `build123d.section()` + closed polygonization for true hatched cross-sections.

3. **Apply ISO 128 Line Hierarchy & Hatching**
   - Keep pure monochrome ink on white paper (`#FFFFFF` background, `#0A0A0A` ink). Differentiate outer silhouette (`0.70 mm` thick), visible interior edges (`0.35 mm` medium), hidden lines (`0.25 mm` dashed), dimension/extension/hatching (`0.18–0.25 mm` thin), and chain-dot axes.

4. **Populate Verified Engineering Tables & ISO 7200 Title Block**
   - Pull every metric in `PRINCIPAL PARTICULARS`, `CHECKS ON THE ARRANGEMENT`, and the BOM table **verbatim** from executed audit JSONs and CSV BOMs. Stamp an honest status banner (e.g., `PROTOTYPE — FOR DFM / RFQ REVIEW`).

5. **Export Vector `.SVG` / Multi-Page `.PDF` / High-Res `.PNG` & Visually Audit**
   - Emit both pure vector `.SVG` (via `scripts/iso_drawing_engine.py`) and combined multi-page `.PDF` + high-res `.PNG`. Inspect **every sheet** at high resolution for text collisions, broken hatching loops, and legible callouts.

## 3. Reference Index

- [references/01-iso128-hlr-drafting-standards.md](./references/01-iso128-hlr-drafting-standards.md) — ISO 128 line weights, ISO 5457 border/zone grid, ISO 7200 title block schema, material hatching rules, and `HLRBRep_Algo` API guide.

## 4. Executable Scripts

| Script | Dependencies | Purpose | Command |
| :--- | :--- | :--- | :--- |
| [scripts/iso_drawing_engine.py](./scripts/iso_drawing_engine.py) | **Python 3 stdlib only** | ISO 5457/7200 monochrome vector `.SVG` engine (border, zones, title block, tables, HLR views, `<pattern>` hatch, dims, callouts) | `uv run python scripts/iso_drawing_engine.py --demo --out-svg /tmp/demo_iso.svg` |
| [scripts/test_iso_drawing_engine.py](./scripts/test_iso_drawing_engine.py) | **Python 3 stdlib only** | Unit tests verifying XML validity, zone grid, title block, hatching patterns, dimensions, and tables | `uv run python -m unittest -v scripts/test_iso_drawing_engine.py` |
| [scripts/occt_step_to_iso_drawings.py](./scripts/occt_step_to_iso_drawings.py) | `OCP`/`build123d`/`shapely`/`matplotlib` (CAD venv) | True OpenCASCADE `HLRBRep_Algo` `.STEP` → 4-sheet ISO `.SVG` + `.PNG` + multi-page `.PDF` pack (plus standalone single-assembly `.STEP` proof mode) | `<cad-venv>/uv run python scripts/occt_step_to_iso_drawings.py --mode gaitlite` |
| [scripts/mechanical_detail_primitives.py](./scripts/mechanical_detail_primitives.py) | **Python 3 stdlib only** | Exact involute gears (`DIN 3960`), deep-groove/crossed-roller bearing sections, `ISO 4762` (`ISO 6410`), `Nord-Lock` & `ISO 2338` dowel 2D primitives | `uv run python -m unittest -v scripts/test_mechanical_detail_primitives.py` |
| [scripts/generate_motor_gear_bearing_fastener_drawings.py](./scripts/generate_motor_gear_bearing_fastener_drawings.py) | `OCP`/`build123d`/`shapely`/`matplotlib` (CAD venv) | Generates Sheets 5 & 6 (`MOT-501` & `BRG-601`) for both `GaitLite-W1` and `12-DOF Clinical Exoskeleton` and merges 6-page PDFs | `<cad-venv>/uv run python scripts/generate_motor_gear_bearing_fastener_drawings.py` |
| [scripts/length_adjuster_iso_drawing.py](./scripts/length_adjuster_iso_drawing.py) | **Python 3 stdlib only** | Generates white-paper **ISO 128 Length/Width/Height Adjuster Detail `.svg`** (`MIN` vs `MAX` stroke, `0.5 mm G10` sleeve, dual-lock pin + collar, `SECTION B–B`, internal cable slack loop & ISO 286 table) | `uv run python scripts/length_adjuster_iso_drawing.py --preset exo12dof --out-svg ./adj.svg` |
| [scripts/test_length_adjuster_iso_drawing.py](./scripts/test_length_adjuster_iso_drawing.py) | **Python 3 stdlib only** | Unit tests verifying dual-lock, `SECTION B–B`, cable slack loop & tolerance schedule output for both presets | `uv run python -m unittest -v scripts/test_length_adjuster_iso_drawing.py` |
| [scripts/occt_jis_assembly_and_fab_drawings.py](./scripts/occt_jis_assembly_and_fab_drawings.py) | `build123d`/`shapely`/`matplotlib`/`pillow` (`uv run --with ...`) | **PRIMARY JIS B 0001 / ISO 128 Real 3D B-Rep Fabrication & Exploded Assembly Generator** (11 monochrome A1 sheets: 30 individual real parts w/ Front+Side+Iso & exact `bounding_box()` dims, real exploded 3D legs/coupling/modules, real `build123d.section()` hatched cuts, exact HLR-centered JIS balloons, Loctite & DFA tables) | `uv run --with build123d --with shapely --with matplotlib --with pillow python scripts/occt_jis_assembly_and_fab_drawings.py --preset all` |
| [scripts/occt_hmi_remote_button_drawings.py](./scripts/occt_hmi_remote_button_drawings.py) | `build123d`/`shapely`/`matplotlib`/`pillow` (`uv run --with ...`) | **Real 3D B-Rep Physical HMI Buttons, E-Stop, Handheld Remote & Smart Crutch Pod (`HMI-701`) Generator** (exports `.STEP`/`.STL` + monochrome A1 JIS B 0001 sheets with hatched `build123d.section()` cuts for `EXO-HMI-701A/B/C` & `GW1-HMI-701A/B`) | `uv run --with build123d --with shapely --with matplotlib --with pillow python scripts/occt_hmi_remote_button_drawings.py --preset all` |
| [scripts/part_fabrication_sheet_generator.py](./scripts/part_fabrication_sheet_generator.py) | **Python 3 stdlib only** | Fallback schematic metadata sheet generator when OpenCASCADE/`build123d` is unavailable (never substitute for real B-Rep production drawings!) | `uv run python scripts/part_fabrication_sheet_generator.py --preset all --out-dir ./fab_drawings` |
| [scripts/test_part_fabrication_sheet_generator.py](./scripts/test_part_fabrication_sheet_generator.py) | **Python 3 stdlib only** | Unit tests verifying valid XML SVG output, all 30 custom part numbers, ISO 286 fits, GD&T & Loctite/G10 notes | `uv run python -m unittest -v scripts/test_part_fabrication_sheet_generator.py` |
| [scripts/dxf_drawing_and_reverse_cad.py](./scripts/dxf_drawing_and_reverse_cad.py) | Pure stdlib top-level (lazy `build123d`/`ezdxf`/`PIL`/`matplotlib`) | **Editable Dimensioned `.DXF` Export & Visual-First 2D→3D Reverse CAD Tool**: `export-dxf` (`.STEP` → Front/Top/Side HLR `.DXF` w/ `Visible`/`Hidden`/`Center`/`Dimension`/`Frame` layers + real `DIMENSION` entities + white-bg `.PNG`), `render-dxf` (monochrome visual reading PNG), `dump-dims` (`DIMENSION` cross-check w/ ASCII fallback), `before-after` (side-by-side modification review PNG) | `uv run --with build123d --with ezdxf --with matplotlib --with pillow python scripts/dxf_drawing_and_reverse_cad.py export-dxf --step <p.step> --out-base <out> --title <t>` |
| [scripts/test_dxf_drawing_and_reverse_cad.py](./scripts/test_dxf_drawing_and_reverse_cad.py) | **Python 3 stdlib only** | Unit tests verifying DXF `dimtype` decoding, pure-stdlib ASCII `DIMENSION` parser, missing/malformed error handling & CLI `demo` | `uv run python -m unittest -v scripts/test_dxf_drawing_and_reverse_cad.py` |

## 5. Drafting QA Checklist

- [ ] **NO-CARTOON / REAL B-REP MANDATE (JIS B 0001 / ISO 128):** NEVER draw hand-coded colored SVG boxes/rectangles as mechanical fabrication or exploded assembly drawings. Always load the real `.STEP`/`build123d` B-Rep solids and project true OpenCASCADE HLR (`project_to_viewport` centered at origin, `10 m` orthographic distance) + real planar hatched cuts (`build123d.section()`) in pure monochrome black ink on white paper!
- [ ] **Release Dossier Parity (`ZERO STALE REV 4.0 BOX SVGS`):** Whenever regenerating `Rev 5.0` OpenCASCADE JIS B 0001 B-Rep SVGs, ALWAYS sync all 11 outputs over any legacy files inside `samples/*/release_dossier/stages/B_*` and update `robot_ssot_manifest.json` `artifacts_sha256` hashes. Repo CI (`verify_all_skills_reliability.py`) blocks any stale `Rev 4.0` box-mock SVG left in `release_dossier/stages/B_*`.
- [ ] **Title-Block Wrapping & Full CMM/Material Legends:** Wrap long drawing titles across 2 lines (`textwrap.wrap`) instead of slicing (`[:48]`), never truncate CMM datum descriptions, and print complete material/hatch legends without placeholder shorthand.
- [ ] **Pure Monochrome Engineering Clarity:** White paper, black ink hierarchy, zero decorative gradients or cartoon fills.
- [ ] **Standards Frame Complete:** Outer trim frame, `1–16 × A–M` zone indices, centering marks, revision history, and inverted status banner in ISO 7200 title block.
- [ ] **Exact Real-Geometry Projections:** Every silhouette, bore, fin, gear tooth, O-ring gland, and strap slot projected from real B-Rep via `HLRBRep_Algo` / `section()`.
- [ ] **Verifiable Numbers Only:** `CHECKS ON THE ARRANGEMENT` and BOM values match executed audit JSON/CSV files verbatim.
- [ ] **Editable Dimensioned `.DXF` & Visual-First 2D→3D Reverse CAD:** For CNC/sheet-metal RFQ handoff, export editable `.DXF` sheets (`Visible`/`Hidden`/`Center`/`Dimension`/`Frame` + real `DIMENSION` entities) via `dxf_drawing_and_reverse_cad.py export-dxf`. When reverse-engineering supplier 2D `.DXF` drawings into `build123d`, **render visually first** (`render-dxf`), cross-check every numeric callout with `dump-dims`, and review edits with `before-after` side-by-side PNGs.
- [ ] **SSOT Post-CDR Numeric Parity & Multi-Modal Visual Sign-Off:** Sync every A1 sheet title block, torque/mass/envelope table, and BOM verbatim with the latest executed `robot_ssot_manifest.json` and ASME V&V 40 report (never leave stale pre-CDR peak/continuous ratings), and pair 2D monochrome HLR drawings with Blender Cycles PBR renders to catch multi-DOF gimbal overlaps and human-leg fit errors.
- [ ] **Zero Visual Collisions:** No overlapping leader callouts, dimension text, view headers, or clipped table cells on high-res visual sign-off.
