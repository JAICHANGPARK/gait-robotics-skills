# Pre-Placement, Locked-Baseline, Post-Route & Gerber/IPC-D-356 Verification Guide

This reference documents the deterministic pre-layout, post-route, and fabrication-file verification gates added to `gait-robot-pcb-hardware-design`. Patterns for deterministic placement checks, locked-part baseline diffs, post-route power-path bottleneck tables, 2D field-solver impedance, and independent Gerber-level netlist checks were inspired by [`studio-edul/pcb-layout-skill`](https://github.com/studio-edul/pcb-layout-skill) (MIT License), implemented clean-room with pure Python 3 stdlib at module top-level (lazy `numpy`/`scipy`/`Pillow`) and native KiCad 10 X2 / `RoundRect` / `MixedPlating` / `IPC-D-356A` support.

## 1. Pre-Placement Numeric Rules & Area Occupancy Gate
Run before sending coordinates to KiCad:
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py extract-kicad <board.kicad_pcb> --lock-mech-connectors -o placement.json
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py placement-check placement.json
```
- **Occupancy % verdict:** `< 40%` relaxed · `40–60%` normal (4L comfortable) · `60–75%` dense (enforced zone floorplan) · `> 75%` too dense (resize/split/double-sided warning).
- **Mandatory block `near`/`apart` limits:** decoupling `<= 4.0 mm`, buck input cap `<= 5.0 mm`, bootstrap cap `<= 5.0 mm`, ESD/TVS near connector `<= 8.0 mm`, crystal vs motor/SW `>= 12.0 mm`, analog/ADC/shunt vs SW/phase `>= 10.0 mm`.

## 2. Locked-Part Mechanical Baseline Guard
Lock mechanical mounting holes (`H*`, `FID*`) and housing-mating connectors (`J*`, `XT*`, `USB*`) once CAD interfaces are frozen:
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py baseline-diff <baseline.json> <current.json> --tol-mm 0.05 --tol-deg 0.5
```
Fails on `MOVED`, `ROTATED`, `SIDE`, `SIZE`, `REMOVED`, or board `OUTLINE` drift so PCB revisions cannot silently break CNC/3DP enclosure alignment.

## 3. Post-Route Beyond-DRC Audit & Power-Path Weakest-Element Table
DRC 0 only verifies clearance and net connectivity — it does NOT verify ampacity or noise coupling:
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py postroute-audit <board.kicad_pcb> --copper-oz 1.0
```
Reports:
1. Power/phase segments left at signal width (`< 0.5 mm`)
2. Signal via clustering causing inner-plane necks / via fences (`< 0.90 mm` center-to-center clusters)
3. Noisy (`SW`/`BOOT`/`PHASE`/`MOT_*`) vs sensitive (`FB`/`XTAL`/`ADC`/`SHUNT`/`ISENSE`) same-layer proximity (`< 0.8 mm`)
4. Signal vias placed under connector shells
5. **Power-Path Weakest-Element Rating Table** comparing IPC-2221 trace ampacity vs derated (`0.7×`) via-array current at `20°C` rise and naming the bottleneck (`trace_min_width` vs `via_array`).

## 4. 2D Field-Solver Impedance & Trace/Via Calculators
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py calc impedance --w-mm 0.24 --h-mm 0.18 --t-mm 0.035 --er 4.5 --diff-gap-mm 0.18
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py calc trace-width --current-a 5.0 --copper-oz 1.0 --temp-rise-c 10.0
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py calc via-current --hole-mm 0.30 --plating-um 20.0 --temp-rise-c 10.0
```
Uses a 2D electrostatic Laplace finite-difference solver including copper thickness and solder mask (`ε_r = 3.8`) when `numpy` + `scipy` are installed, with a pure-stdlib Hammerstad-Jensen closed-form fallback.

## 5. Independent Gerber/Excellon ↔ IPC-D-356A Fabrication Verification
Verify the exact fabrication files sent to the PCB fab (not just the KiCad database):
```bash
kicad-cli pcb export ipcd356 -o /tmp/board.d356 <board.kicad_pcb>
python3 skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py layers <fab_gerbers_or_zip>
python3 skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py netcheck <fab_gerbers_or_zip> --ipc /tmp/board.d356 --px-per-mm 40
python3 skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py render <fab_gerbers_or_zip> --out /tmp/preview
python3 skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py diff <old_release> <new_release>
```
- Uses official **IPC-D-356A sequential 1-based layer numbering** (`A01` = Top, `A04`/`A06`/`A08` = Bottom on 4L/6L/8L boards), `4-connected` raster labeling, and **exact circular plated-drill stitching** (supporting KiCad 10 `MixedPlating` `.drl` headers and `%AMRoundRect*` macros).
- Detects `SHORT`, `OPEN`, `NO_DRILL`, `NO_COPPER`, `silk_on_pad_mm2`, `silk_outside_outline_mm2`, and per-layer XOR regressions between two releases.

## 6. 10-Board Live Baseline Audit Summary (2026-12-31)
- Saved in `samples/PCB_GERBER_IPC356_AND_POSTROUTE_AUDIT.json` + 10 `*_locked_baseline.json` files.
- Caught & refreshed **2 stale Gerber exports** (`gaitlite_4l_mainboard`: `O=67 ND=586 NC=433 → 0/0/0/0`; `titanstride_h48_joint_6l`: `O=17 → 0/0/0/0`).
- Final live pass: **10/10 boards `S=0 O=0 ND=0 NC=0`** across `7,377` IPC-D-356 points (`50` copper layers total), `0` power traces `< 0.5 mm`, `0` noisy-near-sensitive hits.
- Known cosmetic follow-up: edge silkscreen clipping flagged on `titanstride_h48_bms_4l` (`18.71 mm²`), `gait_exo_bms_charger_4l` (`14.70 mm²`), and `titanstride_h48_hub_8l` (`3.11 mm²`).
