---
name: gait-robot-bearings-motors-and-drivetrain
description: >-
  Guides precision bearing engineering (THK RB/RU crossed-roller vs thin-section
  ball, ISO 281 L10 life with overturning moment 2M/dp, ISO 76 static safety S0,
  ISO 286 fits), custom hollow-shaft pancake BLDC/QDD motor fabrication &
  exploded assembly blueprint generation (SVG + SOP with non-magnetic airgap shim
  and Hi-Pot QC), COTS exoskeleton motor selection (T-Motor AK80-9, CubeMars
  RI70/RI80, Maxon EC 90 flat, TQ-RoboDrive ILM, Kollmorgen TBM2G), and 8-gate
  COTS motor-to-driver compatibility verification (Elmo Gold Twitter, Maxon
  EPOS4, ODrive Pro, mjbots moteus, VESC 6, custom STM32G474+DRV8353). Use when
  selecting exoskeleton joint bearings, designing custom motor fabrication/assembly
  drawings, picking commercial motors, or checking motor-driver compatibility.
  KO: 베어링, 크로스롤러(CRB), 모터, 코일, 브레이크, 감속기.
---

# Gait Robot Bearings, Custom Motor Fabrication & COTS Drivetrain Selection

Mechanical drivetrain engineering runbook completing the **18-skill full-stack suite** alongside [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), and [gait-robot-opensource-cad-cae-web3d](../gait-robot-opensource-cad-cae-web3d/SKILL.md).

## 1. Five-Step Drivetrain Selection & Assembly Workflow

1. **Size Joint Bearings Under Combined Load & Overturning Moment (`ISO 281` / `ISO 76`)**
   - Compute equivalent dynamic radial load $P_c = X(F_r + 2M/d_p) + Y F_a$, roller life $L_{10} = (C/P_c)^{10/3}$ (vs ball $p = 3$), oscillating gait-cycle life in hours, and static safety factor $S_0 = C_0/P_0 \ge 2.5$. Use **THK `RB`/`RU` crossed-roller rings** on cantilevered single-bearing exoskeleton joints instead of an unsupported thin-section deep-groove ball bearing. Read [01-bearing-selection-crossed-roller-and-iso281.md](./references/01-bearing-selection-crossed-roller-and-iso281.md).

2. **Plan Custom Hollow-Shaft Motor Fabrication & Safe Assembly Blueprint**
   - Follow the complete stator/rotor/magnet/VPI/balance/press-fit/encoder/brake flow with **non-magnetic brass/Mylar airgap shims**, strict bearing press-fit rules (never transmit force through rolling elements), and EOL `R_ph`/`L_ph`/`K_e`/Hi-Pot QC. Read [02-custom-motor-fabrication-and-assembly-blueprint.md](./references/02-custom-motor-fabrication-and-assembly-blueprint.md).

3. **Select COTS Motors (Integrated QDD vs Frameless Hollow-Shaft Kits)**
   - Compare verified commercial options (`T-Motor AK80-9`, `CubeMars RI70/RI80`, `Maxon EC 90 flat`, `TQ-RoboDrive ILM 70×18`, `Kollmorgen TBM2G-085`). Pick **frameless kits** when custom hollow-shaft cabling or strain-wave gearing is required, or **integrated QDD** for rapid prototyping. Read [03-cots-motors-drivers-and-compatibility-matrix.md](./references/03-cots-motors-drivers-and-compatibility-matrix.md).

4. **Verify 8-Gate COTS Motor ↔ Motor-Driver Compatibility**
   - Audit **voltage, current, PWM ripple (`≤ 25%`), eRPM, encoder (`BiSS-C`/`SPI`/`SSI`), fieldbus (`EtherCAT`/`CAN-FD`), integrated-driver conflict**, and **clinical hardware STO/holding-brake requirements** across `Elmo Gold Twitter`, `Maxon EPOS4`, `ODrive Pro`, `moteus`, `VESC 6`, and `Custom STM32G474+DRV8353`.

5. **Export Synchronized Drivetrain Package**
   - Run `scripts/bearing_motor_cots_and_assembly_designer.py --out-dir <dir>` to emit `bearing_motor_compat_report.json`, `motor_exploded_assembly.svg`, `MOTOR_FABRICATION_AND_ASSEMBLY_SOP.md`, and `cots_motor_driver_compatibility.csv`.

## 2. Reference Index (Progressive Disclosure)

- [references/01-bearing-selection-crossed-roller-and-iso281.md](./references/01-bearing-selection-crossed-roller-and-iso281.md) — THK `RB`/`RU` vs `6800/6900` ball vs `7000` angular-contact DB, $2M/d_p$, ISO 281/76/286, preload & backdrive drag.
- [references/02-custom-motor-fabrication-and-assembly-blueprint.md](./references/02-custom-motor-fabrication-and-assembly-blueprint.md) — Step-by-step hollow-shaft BLDC/QDD fabrication, VPI, magnet bonding, bearing press-fit, non-magnetic shim safety, and EOL Hi-Pot QC.
- [references/03-cots-motors-drivers-and-compatibility-matrix.md](./references/03-cots-motors-drivers-and-compatibility-matrix.md) — Verified COTS motor/driver datasheets & 8-gate compatibility matrix.
- Deep physics companion: [docs/06-electric-motor-and-driver-physics-research.md](../../docs/06-electric-motor-and-driver-physics-research.md).
- Full-load `135.30 kg` sizing catch & lessons: [docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md).

## 3. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/bearing_motor_cots_and_assembly_designer.py](./scripts/bearing_motor_cots_and_assembly_designer.py) | ISO 281/THK bearing life, COTS motor recommender, 8-gate motor-driver compatibility checker, and 4-file exporter (`.json`, `.svg`, `SOP.md`, `.csv`) | `uv run python scripts/bearing_motor_cots_and_assembly_designer.py --demo` |
| [scripts/bearing_motor_cots_and_assembly_designer.py](./scripts/bearing_motor_cots_and_assembly_designer.py) | Export full bearing, blueprint SVG, SOP & COTS compatibility bundle | `uv run python scripts/bearing_motor_cots_and_assembly_designer.py --bearing THK_RU66 --motor tq_ilm_70x18 --driver custom_stm32g474_drv8353 --clinical-sci --out-dir ./drivetrain_out` |
| [scripts/test_bearing_motor_cots.py](./scripts/test_bearing_motor_cots.py) | Unit tests for THK vs ball moment life, monotonicity, hollow-shaft filter, integrated-driver conflict, clinical STO gate, low-`L` PWM ripple & SVG/SOP export | `uv run python -m unittest -v scripts/test_bearing_motor_cots.py` |

## 4. Hard Drivetrain Safety & Prototyping Checklist

- [ ] **Overturning Moment Verified:** Joint bearing sized with $2M/d_p$ overturning moment, `S_0 ≥ 2.5`, and oscillating `L_10h ≥ 5,000 h`.
- [ ] **Safe Bearing Press-Fit:** Press force applied **only to the fitted ring** — never across rollers or balls.
- [ ] **Magnet Insertion Safety:** Use **non-magnetic brass/Mylar feeler shims** around `0.5–0.8 mm` airgap during rotor insertion to prevent pinch injuries and magnet chipping.
- [ ] **Zero Double-Driver Conflict:** Never wire an external FOC controller (`ODrive`/`moteus`/`VESC`) directly onto an integrated-driver actuator (`AK80-9`).
- [ ] **Clinical STO & Holding Brake:** Complete-SCI/clinical joints mandate hardware STO (`SIL-3`/`PLe` or dual-channel hardwired `EN_GATE` cutoff) plus `24 V` holding brake.
- [ ] **Full-Load `135.30 kg` Dynamic FOC Winding & Gear-Ratio Gate:** Never size `100 kg` complete-SCI actuators from static torque alone (`qdd_9p75` `9.75:1 / 0.276 Ω` failed dynamic gait at `3,738 W · 102.4 A · 151.5% SVPWM · 37.5 V`). Verify `clinical_24_1` (`24:1 / 20:1, 0.14–0.18 Ω`) class keeps `Iq_pk ≤ 65 A`, `SVPWM < 80%`, `V_bus ≥ 44 V`, and runtime `≥ 1.8 h`.
- [ ] **Prototyping Disclaimer:** All specs, SOPs, and SVG blueprints are for **education, research, simulation, and prototyping**—confirm final catalog ratings with THK/CubeMars/Maxon/TQ/Kollmorgen/Elmo prior to human trials.
