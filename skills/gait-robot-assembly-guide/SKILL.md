---
name: gait-robot-assembly-guide
description: >-
  Generates ISO 13485-style part-by-part Work Instructions (assembly guides),
  kitting BOM verification tables, Mermaid sub-assembly dependency DAGs,
  torque/Loctite schedules, Poka-Yoke mistake-proofing tips, ESD/galvanic/battery-last
  safety invariants, and EOL QC sign-off sheets directly from manufacturing BOM CSVs
  or master eBOM JSONs. Pure Python 3 stdlib engine supporting both lightweight
  daily hip-assist robots (GaitLite-W1) and 12-DOF clinical exoskeletons.
  Use when designing, auditing, or generating deliverables for this domain. KO: 조립 가이드, 작업지시서, WI, 볼트 체결 순서, 레고 매뉴얼.
---

# Gait Robot — Part-by-Part Assembly Guide & Work Instructions

Reusable manufacturing runbook that turns structured CAD BOMs (`manufacturing_bom.csv`) and multi-module eBOMs (`master_assembly_ebom.json`) into **shop-floor-ready, ISO 13485-traceable assembly work instructions** (`.md`, `.json`, `.csv`). Pairs directly with [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-technical-drawings](../gait-robot-technical-drawings/SKILL.md), and [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md).

## 1. Five-Step Assembly Guide Workflow

1. **BOM / eBOM Ingestion & Kitting Verification**
   - Ingest exact part numbers, quantities, materials, processes, and torques from `manufacturing_bom.csv` (`GaitLite-W1`, 51 rows / 146 pcs) or `master_assembly_ebom.json` (`12-DOF Clinical Exoskeleton`, 7 modules / `160 PNs` / `1,993 pcs` / `35.30 kg` Rev 6.1).
   - Never drop fasteners, shims, seals, or isolation sleeves from the kitting table.

2. **Sub-Assembly DAG & Poka-Yoke Ordering**
   - Structure builds into independent bench sub-assemblies (Spine/Pelvis, QDD Actuator Pods, Links & Straps, Harness, Final Integration) connected by explicit `depends_on` edges.
   - Insert mechanical Poka-Yoke checks (keyed slider alignment, encoder airgap concentricity, crossed-roller bearing seating, connector latch click).

3. **Fastener, Torque, Loctite & Safety Standards**
   - Apply ISO 4762 (`A4-80` / `12.9`) torque limits, threadlocker (`Loctite 243` / `Nord-Lock` wedge washers), star-pattern tightening, heat-set insert temperatures, `G10/GFRP` galvanic isolation barriers before bolting `CFRP`, `ANSI/ESD S20.20` wrist-strap rules on all PCBA steps, and **battery-last** energization ordering. Read [01-iso13485-work-instructions-and-torque-standards.md](./references/01-iso13485-work-instructions-and-torque-standards.md).

4. **Automated 100% BOM & Safety Invariant Validation**
   - Execute `validate_assembly_plan(plan, bom_parts)` (Kahn's topological sort for DAG acyclicity, 100% part & quantity reconciliation, `galvanic_before_cfrp_bolt`, `battery_last`, `esd_on_pcba`, `torque_within_iso`).

5. **Multi-Format Shop-Floor Export**
   - Emit `ASSEMBLY_GUIDE.ko.md` (or `.en.md`) with Mermaid `flowchart TD` DAG, step-by-step work instruction cards, consolidated torque schedule, and pre-power-on / EOL QC sign-off tables; plus `assembly_plan.json` (machine-readable) and `assembly_checklist.csv` (traveler sheet).

## 2. Reference Index

- [references/01-iso13485-work-instructions-and-torque-standards.md](./references/01-iso13485-work-instructions-and-torque-standards.md) — ISO 4762 torque/Loctite/Nord-Lock tables (`M2–M6`), star-pattern tightening, heat-set brass insert specs, `G10/GFRP` galvanic isolation, `6802ZZ`/`RU42`/`RU66` bearing press-fit, IP54 `Dow Corning 111` O-ring lubrication, `ANSI/ESD S20.20`, `N52SH` magnet pinch safety, and EOL QC gates.

## 3. Executable Scripts (Pure Python 3 Stdlib Only)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/assembly_guide_generator.py](./scripts/assembly_guide_generator.py) | Generates & validates `.md` / `.json` / `.csv` part-by-part assembly guides | `uv run python scripts/assembly_guide_generator.py --profile gaitlite_w1 --bom-csv <path/manufacturing_bom.csv> --lang ko --out-dir <out>` |
| [scripts/assembly_guide_generator.py](./scripts/assembly_guide_generator.py) (`exo_12dof_sci`) | 7-module 12-DOF exoskeleton guide from master eBOM JSON | `uv run python scripts/assembly_guide_generator.py --profile exo_12dof_sci --ebom-json <path/master_assembly_ebom.json> --lang ko --out-dir <out>` |
| [scripts/test_assembly_guide_generator.py](./scripts/test_assembly_guide_generator.py) | 7 unit tests (BOM reconciliation, cycle detection, battery-last, over-torque, ESD, export) | `uv run python -m unittest -v scripts/test_assembly_guide_generator.py` |
| [scripts/factory_modular_assembly_sheet.py](./scripts/factory_modular_assembly_sheet.py) | **White-paper ISO 128 / ISO 13485 Factory Shop-Floor Modular Assembly `.svg` generator (Rev 4.0)** (exploded mechanical sub-drawings, `MOD-i ↔ MOD-j` motor/frame mating badges, **per-module sensor comm cables/connectors**, Loctite 222/243/263/609 + plastic ban, Fastener DFA KPI & EOL QC table) | `uv run python scripts/factory_modular_assembly_sheet.py --preset gaitlite --out-svg ./asm.svg` |
| [scripts/motor_frame_leg_assembly_sheet.py](./scripts/motor_frame_leg_assembly_sheet.py) | **Motor-to-Frame Coupling & Loctite Engineering Sheet (`CPL-202`) + Detailed Leg Frame Exploded Assembly (`ASM340-301` / `GW1-LEG-301`) `.svg` generator** (2:1 axial cross-section, spigot/dowel shear load path, star-pattern `1→2→3→4→5→6` torque, full Loctite `222/243/263/609/SF 7649` matrix, leg `L1–L6` sequence) | `uv run python scripts/motor_frame_leg_assembly_sheet.py --preset all --out-dir ./drawings` |
| [scripts/test_motor_frame_leg_assembly_sheet.py](./scripts/test_motor_frame_leg_assembly_sheet.py) | Unit tests verifying XML validity, Loctite grades, plastic crazing ban, dowel/spigot coupling & leg frame sections for both presets | `uv run python -m unittest -v scripts/test_motor_frame_leg_assembly_sheet.py` |
| [scripts/test_factory_modular_assembly_sheet.py](./scripts/test_factory_modular_assembly_sheet.py) | Unit tests verifying white-paper ISO 128 styling, `Mate:` badges, `LOCTITE KEY`, `Fastener DFA` & torque tables for both presets | `uv run python -m unittest -v scripts/test_factory_modular_assembly_sheet.py` |
| [scripts/pcb_enclosure_assembly_sheet.py](./scripts/pcb_enclosure_assembly_sheet.py) | **White-paper ISO 128 PCBA-in-Hardware Enclosure Integration Drawing `.svg` generator** (brass standoffs, M2.5/M3 torque, TIM squeeze, Poka-Yoke pins, Star-GND, `BLE 6.0` RF window, `AS5047P` `1.0 mm` air-gap, Al6061 heatsink + 40 mm fan duct & internal connectors) | `uv run python scripts/pcb_enclosure_assembly_sheet.py --preset all --out-svg ./pcba_asm.svg` |
| [scripts/test_pcb_enclosure_assembly_sheet.py](./scripts/test_pcb_enclosure_assembly_sheet.py) | 5 unit tests covering `PelvicHub-8L`, `JointRing-6L`, `GaitLite-4L` hardware mounting annotations & CLI presets | `uv run python -m unittest -v scripts/test_pcb_enclosure_assembly_sheet.py` |
| [scripts/lego_manual_booklet_generator.py](./scripts/lego_manual_booklet_generator.py) | **0→Finish LEGO-Style Booklet Planner & Offline Dual-Edition Flipbook HTML Exporter** (Bag 1..N kitting, cable-before-cover & battery-last invariants, **Dual-Mode HMI priority: 1순위 본체/백팩 물리 버튼 → 2순위 핸드헬드/CrutchUI-2L 스마트 목발 포드**, Hybrid NB3 + Pure Engineering 100% CAD modes) | `uv run python scripts/lego_manual_booklet_generator.py --demo` |
| [scripts/test_lego_manual_booklet_generator.py](./scripts/test_lego_manual_booklet_generator.py) | 5 unit tests validating GW1 (12-step/8-bag) & EXO (14-step/9-bag) invariants, battery-last, cable-before-cover, and offline dual-edition flipbook HTML | `uv run python -m unittest -v scripts/test_lego_manual_booklet_generator.py` |

## 4. Assembly Guide QA Checklist

- [ ] **NO-CARTOON / REAL B-REP MANDATE (JIS B 0001 / ISO 128):** Always prefer `../gait-robot-technical-drawings/scripts/occt_jis_assembly_and_fab_drawings.py` (real OpenCASCADE 3D B-Rep exploded projections + real `build123d.section()` hatched cuts + exact HLR-centered JIS leader balloons) for production assembly, leg-frame, and motor-to-frame coupling drawings — NEVER hand-coded colored SVG boxes!
- [ ] **Authentic LEGO Technic / LPub3D Freestyle `0→Finish` Booklet Standard:** Build step-by-step `0→Finish` booklets using crisp white/clean-card CAD/Blender Freestyle line-art geometry, explicit **Parts-Callout Boxes** per step, Bag `1..N` kitting, cable-before-cover & battery-last invariants, and **Dual-Mode HMI priority** (`1순위 본체/백팩 물리 버튼 → 2순위 핸드헬드/CrutchUI-2L`).
- [ ] **Release Dossier Sync:** Whenever regenerating `occt_jis_assembly_and_fab_drawings.py`, overwrite any legacy `Rev 4.0` box SVGs under `samples/*/release_dossier/stages/B_*` and update `robot_ssot_manifest.json` `artifacts_sha256` hashes (enforced automatically by repo CI).
- [ ] **Industrial Factory Assembly Format:** Always generate white-paper ISO 128/5457/7200 shop-floor sheets (real B-Rep exploded views, dashed axes, circular ISO balloons, per-module sensor comm connectors, torque/Loctite/Nord-Lock & QC table) — never dark flowchart boxes!
- [ ] **PCBA & Battery-in-Hardware Integration Drawings:** Never show mechanical shells alone — explicitly draw (via real OpenCASCADE B-Rep HLR where available) how each PCB AND battery pack (`15S4P LiFePO4` / `6S1P 21700` + BMS + quick-swap rails/pogo dock) mounts inside its housing (brass inserts/standoffs, M2.5/M3 torque + Loctite 243, TIM pad squeeze %, Poka-Yoke alignment pins, Star-GND/EMI gaskets, RF keepout windows, encoder magnet air-gap, heatsink/fan duct & internal mated connectors).

- [ ] **100% BOM Reconciliation:** `bom_coverage_pct == 100.0`, `missing_parts == []`, `unknown_parts == []`, `qty_mismatches == []`.
- [ ] **Unique Part-Number Collision Check & Spine Load-Path Sign-Off:** Enforce `DUP_PNS == {}` before generating traveler sheets (preventing cross-module clashes such as `PEL-121/122` vs `PEL-125/126`) and explicitly verify `PEL-125/126` handles/D-rings bolt directly into the `PEL-101` aluminum spine via internal tie-bars/gussets (never plastic shells). See [docs/15](../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md).
- [ ] **Acyclic Sub-Assembly DAG:** Kahn's topological sort succeeds with zero missing `depends_on` references.
- [ ] **Safety Invariants Green:** `galvanic_before_cfrp_bolt`, `battery_last`, `esd_on_pcba`, and `torque_within_iso` all report `true`.
- [ ] **Traceable Sign-Offs:** Every step includes tools, torque/retention spec, Poka-Yoke check, QC criterion, duration estimate, and operator/QC initials slot.
- [ ] **Pre-Power-On & EOL Gates Present:** Continuity/short check, encoder index check, thermal soak, and emergency-stop / brake release test documented before patient use.
