---
name: gait-robot-pcb-hardware-design
description: >-
  Guides modular electronic circuit schematics, 3-phase BLDC motor-driver hardware
  design, and fabrication-ready PCB engineering for lower-limb gait rehabilitation
  and assistive robots. Covers modular PCB partitioning across robot topologies
  (lightweight hip QDD, stroke AFO, clinical 6-DOF incomplete SCI, 12-DOF complete
  SCI), MOSFET half-bridge conduction/switching loss and junction thermal sizing,
  gate-drive resistor and bootstrap capacitance, 4-wire Kelvin current-sense shunts,
  DC-link bulk capacitors, brake choppers, hardware STO, IPC-2221 trace width and
  copper weight sizing (1/2/3 oz), IEC 60601-1 2xMOPP creepage/clearance, KiCad
  DRC rules, and Ngspice .cir half-bridge netlist export. Use when designing custom
  robot PCBs, motor-driver boards, power backplanes, isolated sEMG AFEs, BOMs, or
  pre-fabrication SPICE/DRC packages.
---

# Gait Robot Electronic Circuit, Motor-Driver & PCB Hardware Design

Hardware engineering runbook beneath [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md) and [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md) for turning gait-robot electrical budgets into **modular, fabrication-ready PCBs, 3-phase BLDC motor drivers, BOMs, KiCad DRC rules, and Ngspice `.cir` netlists**. Pair with [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md) for system-level `S×P` battery packs, AWG wire harnesses, keyed connectors, E-Stop/STO chains, and `IP42–IP54` enclosures (전장부 설계).

## 1. Modular PCB Architecture Matrix by Robot Design

| Robot Profile | Bus / Current | Copper & Stackup | Modular PCB Set | Estimated PCB Mass |
| :--- | :--- | :--- | :--- | :--- |
| **`lightweight_hip_qdd`** (`< 3 kg`, ISO 13482) | `24 V`, `8 A` cont / `22 A` peak, `30 kHz` | 6-layer, `2 oz` Cu | 1× Integrated Waist Dual-QDD/MCU + 2× Encoder Carrier | Compact waist-centralized |
| **`stroke_afo_ankle`** (Unilateral AFO) | `24 V`, `10 A` cont / `28 A` peak, `25 kHz` | 4/6-layer, `2 oz` Cu | 1× Joint Driver + 1× Compact BMS/STO + 1× Foot FSR/IMU + 1× Type-BF sEMG AFE | Minimized ankle distal mass |
| **`clinical_6dof_incomplete`** (6-DOF Rehab) | `48 V`, `14 A` cont / `35 A` peak, `25 kHz` | 6-layer, `2 oz` / `3 oz` Cu | 6× Annular Joint Drivers + 1× Central `3 oz` Power/STO Backplane + 1× Type-BF sEMG AFE + 2× Foot FSR/IMU | Distributed joint modules |
| **`complete_sci_12dof`** (12-DOF Complete SCI) | `48 V`, `18 A` cont / `50 A` peak, `20 kHz` | 6-layer, `3 oz` Cu | 12× Annular Joint Drivers + 1× Central `3 oz` Power/BMS/STO/Holding-Brake Backplane + 2× Foot Load/IMU | Full-body distributed harness |
| **`heavy_48v_150kg_titanstride`** (`150 kg`, `280/280/170 Nm`) | `48 V`, `60 A` cont / `120 A` peak bus (`80 A` phase) | 4L/6L/8L, **`3 oz` outer / `2 oz` inner Cu** | `160×110` 8L Hub (`XT90S` + dual `200 W` regen chopper) + `Ø114/32` 6L Joint (`12×` `2P` FETs + `M5` lugs + dual `40 A` fuse) + `160×100` 4L BMS (`4P+4P` FETs + `2× 1 mΩ` + `80 A` MIDI) | Never clone `2 oz` EXO boards! |

> **Heavy-Class 48 V (`≥ 60 A` peak / `≥ 250 Nm`) PCB Scaling Rule:** Cloning a smaller `2 oz` robot's PCB (`XT60`, `6×` joint FETs, `4×` BMS FETs, `40 A` NANO²) is strictly forbidden. Every Heavy-Class board must pass `pcb_passive_protection_auditor.py --heavy-role {heavy_hub,heavy_joint,heavy_bms}` (`3 oz` outer Cu `0.105 mm`, expanded board envelope, `≥ 2P` parallel inverter FETs, `4P+4P` BMS FETs, `XT90S` / `M5–M6` bolt-down lugs, `80 A` MIDI or dual-`40 A` fusing, and dual parallel active regen chopper).

## 2. Five-Step Electronic Circuit & PCB Fabrication Workflow

1. **Select Modular PCB Partition**
   - Avoid one monolithic board across different robot classes. Partition high-current switching stages, central BMS/STO safety, isolated patient-contact sEMG AFEs, and rigid-flex foot sensors per [01-modular-pcb-architectures-by-robot-type.md](./references/01-modular-pcb-architectures-by-robot-type.md).

2. **Size 3-Phase BLDC Motor-Driver Circuit & Protection**
   - Compute MOSFET `V_DS ≥ 1.5 × V_clamp`, hot `R_DS(on)` conduction + switching losses, gate resistor `R_g`, bootstrap capacitor `C_boot`, 4-wire Kelvin shunt resistance/wattage (`≥ 2×` derating), DC-link capacitance/ripple current, RC snubber, active brake chopper, hardware STO pull-down, and holding-brake coil flyback protection per [02-bldc-motor-driver-circuit-design.md](./references/02-bldc-motor-driver-circuit-design.md).

3. **Design PCB Stackup, IPC-2221 Copper Width & IEC 60601-1 Isolation**
   - Choose 4-layer vs 6-layer stackup (`1 oz / 2 oz / 3 oz`), size power traces via IPC-2221 (`ΔT ≤ 20°C`, switching to copper pours or stitched busbars when width `> 8 mm`), enforce thermal via arrays under MOSFET pads, keep `PGND`/`AGND` star-tied, and apply `2×MOPP` creepage/clearance + milled slots on isolated patient-contact boards per [03-pcb-layout-stackup-emc-and-kicad-spice.md](./references/03-pcb-layout-stackup-emc-and-kicad-spice.md).

4. **Generate Hardware Spec, Starter BOM, KiCad DRC Rules & Ngspice Netlist**
   - Run `pcb_and_driver_designer.py --profile <name> --out-dir <dir>` to emit `pcb_hardware_spec.json`, `bom_starter.csv`, `kicad_drc_rules.json`, and `motor_driver_halfbridge.cir`.
   - Pass the generated `.cir` and KiCad design files into Antigravity's official **`cad` plugin** (`ngspice_run_simulation`, `kicad_pcb_and_drc`, `gemcad_viewer_open`) for transient switching verification and PCB layout DRC.

5. **Pre-Fabrication DFM / DFT / EMC Sign-Off**
   - Verify Gerber/drill layers, BOM/CPL pick-and-place alignment, ICT/SWD test pads, differential impedance coupons (`120 Ω` CAN-FD / `100 Ω` EtherCAT), and thermal relief pads before ordering bare PCBs or PCBA.

## 3. Reference Index (Progressive Disclosure)

- [references/01-modular-pcb-architectures-by-robot-type.md](./references/01-modular-pcb-architectures-by-robot-type.md) — 5 reusable PCB board modules, partitioning rationale, connector & harness matrix across all 4 robot classes.
- [references/02-bldc-motor-driver-circuit-design.md](./references/02-bldc-motor-driver-circuit-design.md) — MOSFET loss & thermal equations, gate drive, bootstrap, dead-time, Kelvin shunt, DC-link, brake chopper, STO, and holding-brake drivers.
- [references/03-pcb-layout-stackup-emc-and-kicad-spice.md](./references/03-pcb-layout-stackup-emc-and-kicad-spice.md) — 4/6-layer stackups, IPC-2221 formulas, thermal vias, EMI/star ground, `2×MOPP` isolation slots, and KiCad/Ngspice hand-off.
- [references/04-pcb-thermal-and-ai-artwork-pipeline.md](./references/04-pcb-thermal-and-ai-artwork-pipeline.md) — Transient **Cauer RC** electro-thermal modeling, **IPC-2152** plane-assisted copper, thermal via matrices, **IEC 60601-1 `41°C / 43°C`** skin limits, and modern **AI PCB artwork** (**Kelvin `trykelvin.app`, OpenPE, Backplane Works, Quilter, Flux.ai, DeepPCB, JITX, atopile, KiCad 9/10 IPC API, FreeRouting**).
- [references/05-motor-driver-matching-and-full-schematic.md](./references/05-motor-driver-matching-and-full-schematic.md) — 5-point **motor-to-driver matching** (Back-EMF, PWM ripple, current, bus/encoder, STO/brake), COTS vs custom drivers, and **7-block 3-phase BLDC schematic** architecture.
- [references/06-connectors-em-routing-stackup-and-power-tree.md](./references/06-connectors-em-routing-stackup-and-power-tree.md) — **High-current connector derating** (`UL 1977`/`IEC 60512-5-2`), **EM/EE/circuit-theory routing formulas** (skin depth, `IPC-2141`, Faraday spike, snubber, `λ/20`, Johnson-Nyquist SNR), **2L/4L/6L/8L stackup & `NT1` star-ground**, per-IC **power-tree budget**, and **`110/220 VAC 2×MOPP` (`Mean Well RPS` vs `MSP`) vs `LiFePO4` battery** supply design.
- [references/07-14-point-pre-order-pcb-dfm-audit.md](./references/07-14-point-pre-order-pcb-dfm-audit.md) — **14-point pre-order PCB DFM & sanity audit** (beyond zero KiCad DRC errors): IC consolidation, Tag-Connect/BOOT0, DNP `C_out_max`, **JLCPCB `>= 0.09 mm` same-net copper gap**, **`>= 2.5 mm` edge MLCC**, thermal relief vs solid (`402°C` vs `536°C`), **`2.89 mm` M3 hex standoff keepout**, stub/duplicate cleanup, EMC edge stitching, rule-drift diff & blind second-model review.
- [docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md](../../docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) — **X.com 15-post PCB tips + Gemini Neon/Carbon/Helium workflows + PrimePCB benchmark (`17.2%` / `44.1%` / `74.7%`) + 2026 GitHub AI-PCB skills/MCP ecosystem** (`kicad-pcb-workflow`, `pcb-skill`, `PCB-skills`, `kicad-mcp-pro`, `tscircuit`, `atopile`, `OpenPE`, `Kelvin`).
- [references/08-9axis-imu-magnetometer-datasheet-guide.md](./references/08-9axis-imu-magnetometer-datasheet-guide.md) — **7 datasheet-verified 9-axis IMU/magnetometer architectures** (`ICM-42688-P + BMM350`, `ICM-45686 + BMM350`, `ICM-42688-P + MMC5983MA`, `LSM6DSV16X + LIS3MDL`, `BMI323 + BMM350`, `BNO085`, `Xsens MTi-3`), exact LGA-14 & WLCSP-9 pinouts, **`BMM350` `1.8 V` VDD & `2.2 µF CRST` safety rules**, magnetic keepout zones & `ICM-20948`/`BMX160` deprecation warnings.
- [references/09-kicad10-vs-kelvin-rust-eda-benchmark.md](./references/09-kicad10-vs-kelvin-rust-eda-benchmark.md) — **Real empirical benchmark: KiCad 10.0.9 + FreeRouting v2.1.0 vs Kelvin v0.2.6 (Rust + `wgpu` + MCP)** across `GaitLite-4L` and all 4 12-DOF exoskeleton PCBs (routing speed, shove/retry, pin-exact blocker diagnostics, `pcb xray`, 96-sample `--studio` raytrace, and **recommended hybrid workflow**).
- [references/10-pin-by-pin-silicon-datasheet-audit-checklist.md](./references/10-pin-by-pin-silicon-datasheet-audit-checklist.md) — **Web-search-first pin-by-pin silicon datasheet, SWD debugger, noise & 15-zone modular schematic checklist (`Rev 4.5`)**: mandatory official vendor datasheet verification protocol, why `DRC 0 / ERC 0` alone misses omitted IC subsystems, all **10 verified failure classes** (`LAN9252` `12.1 kΩ` `R_BIAS` & SII EEPROM, `STM32H743` `DS12110` `VBAT/VSSA/VREF+/VDDA/2× 2.2 µF VCAP`, SWD `USBLC6-4SC6` ESD/`33 Ω`/`10 kΩ` PU-PD & dual-cap `VDDA`, dangling `V58_CHG_DOCK`, `DRV8353RS` 3-ch CSA, `DRV8316CR` 2-ch CSA/`FB_BK`, CAN-FD FDCAN MCU + HSE, `BQ76942` 6S `VC10–VC9`, outward ports, **15-zone modular schematic**), and the 7-board `Rev 4.5` (`993 FPs`) baseline.

## 4. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/pcb_and_driver_designer.py](./scripts/pcb_and_driver_designer.py) | Modular PCB suite sizer, BLDC MOSFET/shunt/gate/DC-link calculator, IPC-2221 trace width tool, BOM + KiCad DRC + Ngspice `.cir` exporter | `uv run python scripts/pcb_and_driver_designer.py --demo` |
| [scripts/pcb_and_driver_designer.py](./scripts/pcb_and_driver_designer.py) | Export full prototype hardware package (`spec.json`, `bom_starter.csv`, `kicad_drc_rules.json`, `motor_driver_halfbridge.cir`) | `uv run python scripts/pcb_and_driver_designer.py --profile complete_sci_12dof --out-dir ./pcb_out` |
| [scripts/test_pcb_hardware.py](./scripts/test_pcb_hardware.py) | Unit tests for all 4 profiles, IPC-2221 monotonicity, MOSFET/shunt derating, and exported JSON/CSV/SPICE validity | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |
| [scripts/pcb_thermal_simulator.py](./scripts/pcb_thermal_simulator.py) | 4-node **Cauer RC** transient thermal sim (`T_j/T_c/T_pcb/T_skin`), `R_DS(on)(T_j)`, thermal vias, **IPC-2152**, **IEC 60601-1 `41/43°C`**, throttling & Ngspice `.cir` | `uv run python scripts/pcb_thermal_simulator.py --demo` |
| [scripts/ai_pcb_artwork_planner.py](./scripts/ai_pcb_artwork_planner.py) | Hybrid **AI PCB artwork** constraint planner (**Quilter/DeepPCB/Flux/atopile/KiCad 9 IPC/FreeRouting**) & `.ato` starter exporter | `uv run python scripts/ai_pcb_artwork_planner.py --demo` |
| [scripts/test_pcb_thermal_and_ai_artwork.py](./scripts/test_pcb_thermal_and_ai_artwork.py) | Unit tests for thermal via monotonicity, throttling, Cauer `.cir` export, AI eligibility & FreeRouting/2×MOPP guardrails | `uv run python -m unittest -v scripts/test_pcb_thermal_and_ai_artwork.py` |
| [scripts/motor_driver_matcher_and_schematic.py](./scripts/motor_driver_matcher_and_schematic.py) | Matches motors to COTS/custom drivers (Back-EMF, PWM ripple, STO/brake) and exports **7-block schematic package** (`.json`, `.mmd`, `.csv`, `.kicad_sch`) | `uv run python scripts/motor_driver_matcher_and_schematic.py --demo` |
| [scripts/test_motor_driver_matcher.py](./scripts/test_motor_driver_matcher.py) | Unit tests for low-inductance `20 vs 80 kHz` ripple, SCI COTS matching, undervoltage flag & balanced `.kicad_sch` export | `uv run python -m unittest -v scripts/test_motor_driver_matcher.py` |
| [scripts/full_eda_board_generator.py](./scripts/full_eda_board_generator.py) | 17-PCB (`8L/6L/4L/2L`) **real per-pin netlist**, courtyard overlap resolver, **multi-layer A\* PCB router**, **7-rule DRC + Union-Find connectivity (`0/0`)**, real KiCad 9/10 `.kicad_pcb`/`.kicad_sch` (`lib_symbols`), **Specctra `.dsn`**, vector `.svg` breakdown, 15× `ICM-42688-P`, BLE 6.0/6.2 (`nrf54l15\|esp32c5`), 16× `TC2030` SWD | `uv run python scripts/full_eda_board_generator.py --out-dir ./eda_gait_v6 --wireless nrf54l15` |
| [scripts/test_full_eda_board_generator.py](./scripts/test_full_eda_board_generator.py) | Unit tests for EM/physics equations (skin depth, `Z_diff`, `L·dI/dt`, snubber, `λ/20`, Johnson-Nyquist SNR, Fourier via `R_th`), connector derating, `8L/6L/4L/2L` stackups & 12 synchronized EDA files | `uv run python -m unittest -v scripts/test_full_eda_board_generator.py` |
| [scripts/motor_and_driver_physics_analyzer.py](./scripts/motor_and_driver_physics_analyzer.py) | Peer-reviewed **FSCW / Maxwell / Bertotti (1988) / NdFeB demag / Kolar & Round (2006) DC-link / Harnefors & Nee (1998) IMC / Si vs eGaN 6-term loss / Miller `dV/dt`** analyzer (see [docs/06](../../docs/06-electric-motor-and-driver-physics-research.md)) | `uv run python scripts/motor_and_driver_physics_analyzer.py --demo` |
| [scripts/test_motor_and_driver_physics.py](./scripts/test_motor_and_driver_physics.py) | Unit tests for FSCW LCM, Bertotti monotonicity, `N42SH` vs `N45UH` demag, Kolar DC-link RMS, IMC phase margin, GaN dead-time `10×` scaling & Miller immunity | `uv run python -m unittest -v scripts/test_motor_and_driver_physics.py` |
| [scripts/pcb_14point_preorder_auditor.py](./scripts/pcb_14point_preorder_auditor.py) | Automated **14-point pre-order & PrimePCB 20-gate (`--primepcb`) PCB DFM auditor** (adds `0.0%` Gerber plane check, FFC contact side, craft/VIP/90° bends, fine-pitch QFN escape, anti-cheat geometry diff, **RF radio-cert keepout/`λ/20`/`90°` check (`audit_board_rf_cert_hardware`)** & Gemini multimodal prompt pack) | `uv run python scripts/pcb_14point_preorder_auditor.py --primepcb --out-dir ./pcb_20gate_audit` |
| [scripts/test_pcb_14point_preorder_auditor.py](./scripts/test_pcb_14point_preorder_auditor.py) | 8 unit tests including clean 17-PCB suite pass and fault-injection checks for G4, G5, G7, G10, G11, G12 & G13 | `uv run python -m unittest -v scripts/test_pcb_14point_preorder_auditor.py` |
| [scripts/test_pcb_primepcb_20gate_auditor.py](./scripts/test_pcb_primepcb_20gate_auditor.py) | 8 unit tests for **PrimePCB 20-gate** (`Builds/Works/Fits/Craft`), fault-injection G15–G19, Gemini prompt pack export & AI ecosystem planner | `uv run python -m unittest -v scripts/test_pcb_primepcb_20gate_auditor.py` |
| [scripts/imu_9axis_selector_and_validator.py](./scripts/imu_9axis_selector_and_validator.py) | **9-axis IMU + magnetometer** datasheet catalog (7 profiles), trade-off recommender & circuit validator (`BMM350` `1.8 V` core safety, `CRST`/`VDD` caps, I2C pull-ups, motor keepout) | `uv run python scripts/imu_9axis_selector_and_validator.py --demo` |
| [scripts/test_imu_9axis_selector.py](./scripts/test_imu_9axis_selector.py) | 6 unit tests covering `BMM350` `3.3 V` damage detection, missing `CRST` cap/LDO, 8-pin rejection & recommendations | `uv run python -m unittest -v scripts/test_imu_9axis_selector.py` |
| [scripts/kicad_freerouting_pipeline.py](./scripts/kicad_freerouting_pipeline.py) | **Production KiCad 10 + Kelvin v0.2.6 / FreeRouting v2.1.0 pipeline** (tool discovery, `.dsn→.ses` / Rust autoroute, `ZONE_FILLER`, official `kicad-cli pcb drc`, Gerbers/Drill/POS, SVG & 3D render) | `uv run python scripts/kicad_freerouting_pipeline.py --check-tools` |
| [scripts/test_kicad_freerouting_pipeline.py](./scripts/test_kicad_freerouting_pipeline.py) | 3 unit tests for tool discovery & official `kicad-cli` JSON DRC summarization | `uv run python -m unittest -v scripts/test_kicad_freerouting_pipeline.py` |
| [scripts/pcb_passive_protection_auditor.py](./scripts/pcb_passive_protection_auditor.py) | **Fire-safety, web-search-verified silicon datasheet completeness (`Rev 4.7`), official pin-level regression checks (`LAN9252 DS00001909`, `BQ76952PFBR SLUSDU1`, `DRV8353RS SLVSES1` + `SDO` pull-up, `ADS1256 SBAS288`, `STM32H743 HSE+LSE`), MCU SWD debugger ESD/damping/pull-resistor & dual-cap `VDDA`, physical motor-driver/HMI port, thermal-sensor (`docs/23`), outward connector-orientation (`47/47`, `docs/26`) & inter-board power-parity auditor** | `uv run python scripts/pcb_passive_protection_auditor.py --pcb <board.kicad_pcb> --profile <profile>` |
| [scripts/test_pcb_passive_protection_auditor.py](./scripts/test_pcb_passive_protection_auditor.py) | 17 unit tests covering floating `FB`, sparse 3-MOSFET bridge, missing `VCAP`/`R_BIAS`/`REF5025`, LED/MCU short detection, rectangular & circular connector-orientation gates, `J_PHASE_UVW`/`J_BRAKE`/`J_ENC_EXT` motor-driver ports, `Rev 4.4–4.5` silicon datasheet/SWD/VDDA gates, AND **`Rev 4.7` official `LAN9252` / `BQ76952PFBR` / `DRV8353RS` + `SDO` pull-up pin-regression gates** | `uv run python -m unittest -v scripts/test_pcb_passive_protection_auditor.py` |
| [scripts/kicad10_schematic_generator.py](./scripts/kicad10_schematic_generator.py) | **Synchronized KiCad 10 `.kicad_sch` generator** (100% 1:1 `sch_refs == pcb_refs` parity from `.kicad_pcb`, real `lib_symbols`, Apple-style **15 modular functional zones** w/ `0` misclassified non-`J_` parts in `CONNECTORS`, orthogonal Manhattan wires) | `uv run python scripts/kicad10_schematic_generator.py --pcb <board.kicad_pcb> --out-sch <board.kicad_sch>` |
| [scripts/apple_pcb_layout_hygiene.py](./scripts/apple_pcb_layout_hygiene.py) | **Apple-grade PCB Matte-Black + ENIG & DFM hygiene auditor/patcher** (checks/patches `Black` soldermask, `ENIG`, `≥3` global SMT fiducials `FID*`, `TP_*` ICT test points, clean passive silkscreen, RF keepout & GND via count) | `uv run python scripts/apple_pcb_layout_hygiene.py --pcb <board.kicad_pcb> --apply-finish` |
| [scripts/test_apple_pcb_layout_hygiene.py](./scripts/test_apple_pcb_layout_hygiene.py) | Unit tests for Apple Matte-Black/ENIG stackup patching, clean board pass & dirty silkscreen/fiducial/keepout detection | `uv run python -m unittest -v scripts/test_apple_pcb_layout_hygiene.py` |
| [scripts/motor_emf_regen_and_emi_analyzer.py](./scripts/motor_emf_regen_and_emi_analyzer.py) | **Faraday Back-EMF, BMS CHG-FET open regen surge, active brake chopper sizing, 3-phase RC snubber (`f0`, `Rs`, `Cs`) & `dV/dt`/`dI/dt` EMI Pi-filter attenuation analyzer** | `uv run python scripts/motor_emf_regen_and_emi_analyzer.py --demo` |
| [scripts/test_motor_emf_regen_and_emi_analyzer.py](./scripts/test_motor_emf_regen_and_emi_analyzer.py) | 6 unit tests covering GaitLite `21.6 V` & Exo `48 V` chopper clamping, exact energy balance, `0603` snubber loss & `-60 dB` Pi-filter attenuation | `uv run python -m unittest -v scripts/test_motor_emf_regen_and_emi_analyzer.py` |
| [scripts/connector_mating_bom_generator.py](./scripts/connector_mating_bom_generator.py) | **Male/Female Connector Mating BOM & Crimp Spec Generator** parsing `.kicad_pcb` board-mounted receptacles into matching harness plug housings, contacts, wire gauges & keying specs | `uv run python scripts/connector_mating_bom_generator.py --help` |
| [scripts/octilinear_astar_router.py](./scripts/octilinear_astar_router.py) | **Octilinear 45° A\* Copper Trace Router** (pure stdlib) for programmatic KiCad PCB routing, clearance enforcement & layer-transition via placement | `uv run python scripts/octilinear_astar_router.py --help` |
| [scripts/pcba_manufacturing_release_packager.py](./scripts/pcba_manufacturing_release_packager.py) | **Turnkey PCBA Manufacturing Release Packager** bundling Gerbers, Excellon drill, CPL pick-and-place, ordering BOM & checksums into fab-ready ordering ZIPs | `uv run python scripts/pcba_manufacturing_release_packager.py --help` |

## 5. USB-C / Charge Port 3D Footprint Hygiene & Per-User Patient Training Data Storage

### 5.1 Mandatory KiCad 10 3D-Modeled Edge Connectors
Never select flat pad-only footprints (e.g. `USB_C_Receptacle_HRO_TYPE-C-31-M-12`, `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal`) whose `.kicad_mod` lacks a built-in KiCad 10 `.step` 3D model — they render as invisible empty outlines in 3D inspection and cause enclosure-cutout misses.

| Role | Approved KiCad 10 Footprint (`3D=True`) | Notes |
| :--- | :--- | :--- |
| **`USB-C` Diagnostic / PD 65W** | `Connector_USB.pretty:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | Set `min_hole_clearance: 0.15 mm` in `.kicad_pro` for NPTH alignment pegs (`0.194 mm` actual); pair with `USBLC6-2SC6` + `5.1 kΩ` CC or `STUSB4500QTR` PD 3.0 sink |
| **`microSD` Push-Push Slot** | `Connector_Card.pretty:microSD_HC_Hirose_DM3AT-SF-PEJM5` | **Default populated primary storage:** add `USBLC6-2SC6` ESD, `33 Ω` CLK series damping, `10 kΩ` CMD/CD pull-ups, and **`47–100 µF` power-loss holdup cap** |
| **Optional `QSPI SLC NAND` (`DNP`)** | `Package_SON.pretty:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm` | `W25N01GV` `1 Gbit (128 MB)` SLC — keep **`DNP` (`$0` base BOM)** for zero-respin vibration-critical upgrades |
| **Optional `FRAM` Black-Box (`DNP`)** | `Package_SO.pretty:SOIC-8_3.9x4.9mm_P1.27mm` | `MB85RS2MT` `2 Mbit` SPI FRAM — keep **`DNP` (`$0` base BOM)** for zero-respin clinical fault ring-buffer upgrades |
| **Optional `eMMC 5.1` (Clinical Only)** | `Package_BGA.pretty:LFBGA-100_10x10mm_Layout10x10_P0.8mm` | **Removed from default `PelvicHub-8L` BOM** (saves `~$5.50` + BGA X-ray cost); add only on dedicated hospital archive SKUs |
| **Battery / Charge Terminals** | `AMASS_XT60-M_1x02_P7.20mm_Vertical` / `TerminalBlock_Phoenix_MKDS-1,5-2/3-5.08` | Real 3D bodies rated `24–30 A` (`MKDS` / `XT60`) with unmistakable silkscreen voltage ratings |

### 5.2 Cost-Optimized `microSD`-Primary Patient Training Data Storage Architecture
Gait telemetry at `500 Hz` (12-DOF IMU + encoders + phase currents + GRF + torque commands) consumes **`~40–60 MB/h` raw** (**`~8–15 MB/h`** delta-compressed). Mandatory soldered `eMMC 5.1` (`LFBGA-100`) increases base BOM cost by **`~$5.50+`** plus BGA X-ray inspection. Both reference robots therefore ship with **removable industrial `microSD` populated as primary storage** while retaining **`DNP` optional soldered pads (`$0` base BOM)** for zero-respin enterprise/clinical upgrades:

| Tier / Device | Default BOM Status | Capacity & Endurance | Approx. BOM Cost | Best Robot Role |
| :--- | :--- | :--- | :--- | :--- |
| **Removable `microSD` (`Hirose DM3AT`)** | **POPULATED (Primary)** | `32–64 GB` industrial SLC/pSLC card | **`~$1.20` socket** (`+$5–8` card) | Both robots: lowest BOM cost, tool-free hospital/researcher log export behind IP54 TPU flap |
| **Optional `2 Mbit SPI FRAM`** (`MB85RS2MT`, `SOIC-8`) | **`DNP` Spare Pad** | `256 KB` / `10^13` cycles | **`$0` base** (`~$2.20` opt) | Both robots: zero-respin upgrade for E-Stop/brownout black-box metadata |
| **Optional `1 Gbit QSPI SLC NAND`** (`W25N01GV`, `WSON-8`) | **`DNP` Spare Pad** | `128 MB` / `100k P/E` (~30+ h compressed) | **`$0` base** (`~$1.80` opt) | `GaitLite-W1` (`2.364 kg ≤ 2.50 kg`): zero-respin upgrade when vibration-proof internal backup is required |
| **`16 GB Industrial eMMC 5.1`** (`LFBGA-100`) | **Removed from base BOM** | `16 GB` / `3k–10k P/E` | Saved **`~$5.50+`** & X-ray | Reserved for custom multi-patient encrypted clinical SKUs only |

- **Per-User Data Safety:** Partition logs by `/patients/<patient_uuid>/<session_ts>.bin`, commit via **`LittleFS` / CRC32 atomic blocks** with **`47–100 µF` power-loss holdup capacitor**, encrypt at rest with **`AES-256-GCM`** (HIPAA / 개인정보보호법), and **offload storage I/O off the `20 kHz` FOC MCU** (dedicated DMA on `STM32H743` or co-processor `nRF54L15` SPI bus on `GaitLite-4L`) so flash erases never inject motor-control jitter.

### 5.5 Anti-Short PCBA Post-Processing & 4-Stage Environmental Protection (Dust, Sweat & Metal Filings)

In mass-produced gait robotics, dust, sweat, hospital disinfectants, and QDD gear-wear iron filings cause shorts across high-density `48 V` / `80 A` PCBAs. Apply all **4 defensive stages** together:

1. **Conformal Coating (`IPC-CC-830C`, `25–75 µm`, UV tracer 100% blacklight check after ionic-clean flux wash):**
   - **`Joint 6L` / `BMS 4L` (high temperature & vibration):** **Silicone (`SR`, e.g., `HumiSeal 1C49 / 1C55`)** — `-55~+200°C` rated, flexible so gait vibration does not crack the film.
   - **`Hub 8L` (hospital disinfectant & moisture):** **Silicone (`SR`)** or **Urethane (`UR`, e.g., `HumiSeal 1A33`)** for alcohol/disinfectant resistance (use Acrylic `AR 1B73` only for easily reworked prototypes).
   - **Mandatory Masking Keep-Out List:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `RJ45`, `USB-C`, `microSD`, `SWD 10P`, `BOOT0`), tactile switches (`PWR`/`MODE`/`ARM`), `TMP117` skin-temperature sensing face, `H4 (CHASSIS_PE)` star-washer chassis-ground land, `M5/M6` lug bolted contact faces (over-coat/cap **AFTER** torquing), and `BMS 4L` `B.Mask` exposed copper busbar strips (coat/pot **AFTER** busbar soldering).
2. **Dual Physical Insulation (`48 V / 80 A` Exposed Nodes & QDD Internals):**
   - Apply **selective silicone potting** or **`UL 94 V-0` silicone terminal boots/caps** over `BMS 4L` bottom busbars, `80 A MIDI` fuse, and `M5/M6` lugs.
   - Insert a **`0.5 mm UL 94 V-0` polycarbonate insulation sheet (`Formex GK-17` / `Nomex`)** between `BMS 4L` / `Hub 8L` bottom side and the battery / Al 7075 chassis.
   - Inside `Joint 6L` QDD actuators: install an **internal gear-to-PCB baffle + shaft oil seal** to physically isolate gear-wear iron filings and grease, combined with double-sided `SR` coating.
3. **PCB Fabrication Option — Via Tenting / VIPPO (`IPC-4761 Type VII`):**
   - Specify **Both-Sides Tented** soldermask or **resin-plugged & capped (`VIPPO`, `IPC-4761 Type VII`)** on all `Ø0.35 mm` stitching vias so **`> 90%`** of exposed surface copper targets are eliminated.
4. **Enclosure Sealing (`IP54/IP65`) & Multi-Stage Electrical Fault Cutoff:**
   - Mount high-power regen heatsinks (e.g., `TS-107` `200 W`) outside the sealed `IP54` bay (`EPDM` gasket + dust cable glands) so cooling airflow never carries dust/filings across PCBs. Back up with `BQ76952` `<100 µs` hardware SCD → `80 A MIDI` → dual `40 A` joint fuses → `15 A` hub/charge fuse → signal-port PTC polyfuses.

### 5.6 BLDC Motor-Driver DC-Link Ripple, Backside DNP MLCC Windows, Thermal Symmetry & Reverse-Polarity Rules

1. **DC-Link Ripple Current Sizing (Kolar & Round 2006) — Hybrid Polymer Only on `48 V` Joints:**
   - Never fit `≥ 47 µF / 80–100 V` bulk electrolytics into physically impossible `CP_Elec_6.3x9.9` footprints or mis-map `80 V` parts to `50 V` BOM lines (enforced by `no_undersized_hv_electrolytic_fp` & `pcba_manufacturing_release_packager.py`).
   - Use **`100 V` Hybrid Polymer Low-ESR SMD cans** (`Panasonic EEH-ZC2A101P` `100 µF / 100 V` in `CP_Elec_10x10.5`, `2.3 A RMS` or `Chemi-Con HHXC101ARA470MHA0G` `47 µF / 100 V` in `CP_Elec_8x10.5`) paired with per-phase **`1210` `4.7 µF / 100 V` X7S MLCCs** (`TDK C3225X7S2A475K200AB`). Heavy `Joint 6L` (`80 A` phase) mandates **`≥ 6× 100 µF` Hybrid Polymer (`13.8 A RMS`) + `≥ 3× 1210` MLCCs**.
2. **Backside `B.Mask` Exposed `DNP` `1210` MLCC Escape-Hatch Pads:**
   - Open `≥ 3` rectangular `B.Mask` solder-mask windows over solid `B.Cu` `V48_BUS` / `GND` pours near the 3 switching phases (normally `DNP`). Allows zero-respin hand-soldering of extra `1210` MLCCs directly across switching loops if lab EMI/ringing exceeds target.
3. **Reverse-Polarity Protection Architecture (Standalone vs Shared-`GND` Multi-Board):**
   - **Standalone motor drivers** may use low-side N-Ch FET + `BZT52C12` Zener (`12 V` clamp).
   - **Multi-board CAN-FD robots with shared `GND` harnesses** MUST **NOT** switch the low-side `GND` return (causes catastrophic ground-loop current through `CAN-FD` / `ENC` signal cables on miswire!). Instead use a **high-side ideal-diode (`LM74700`)** or **unidirectional `SMDJ58A` crowbar-to-fuse** downstream of the dual `40 A` input fuses.
4. **Symmetric 3-Phase Thermal & Copper Coupling:**
   - Match copper pour area, thermal-via density, and direct aluminum QDD-housing thermal-pad contact symmetrically across `U/V/W` phases so an edge-placed phase MOSFET never throttles prematurely under continuous load.

### 5.3 Per-Board, Motor Stator, MOSFET & Skin Thermal Monitoring (`docs/23`)
All three core KiCad 10 boards wire real multi-point thermal sensors verified by `pcb_passive_protection_auditor.py` (`has_any_thermal_sensor=True, has_digital_alert_sensor=True`) and aligned with redesigned IP54 backpack/waist cases:

| Board | Real Wired Sensors | Thresholds (`Warn / Trip`) | Enclosure / Hardware Coupling |
| :--- | :--- | :--- | :--- |
| **`PelvicHub-8L` (`136×96 mm`, `187 FPs`)** | `U_TEMP_HUB` (`TMP1075` `0x48`), `U_TEMP_SKIN` (`TMP117` `0x49`), `J_TEMP_SKIN` (`SM04B`) | PCB `70–75°C / 85–95°C`; Skin **`39.5°C / 41.0°C`** (`IEC 60601-1` `ALERT→STO`) | `ASM-100` dual-zone chimney louvers + `PEL_119`/`EXO_ID_01B` TPU IP54 door + `PEL_120` `58.4 V` dock + dual `PEL_121 L/R` lumbar skin probes |
| **`JointRing-6L` (`OD94/ID26`, `116 FPs`)** | `RT_FET` (`10 kΩ` NTC), `J_STATOR_NTC` (`SM02B`, `103AT`), `U_TEMP_BRD` (`TMP1075` `0x48`) | FET `85°C / 108°C`; Stator `90°C / 115°C`; PCB `70–75°C / 85–95°C` | Direct ADC/I2C monitoring into `STM32` + `TEMP_ALERT_N` derating & STO cutoff |
| **`GaitLite-4L` (`134×66 mm`, `262 FPs`)** | `RT_FET_L/R`, `RT_BRD`, `J_STATOR_NTC` (`SM04B` L/R `103AT`), `U_TEMP_SKIN` (`TMP117` `0x49`) | FET `85°C / 108°C`; Stator `90°C / 115°C`; Skin **`39.5°C / 41.0°C`** (`ALERT→STO`) | Single-piece `LW_104` (`234×92×36 mm < 250 mm`) + `LW_110B` East-edge TPU flap + micro-louvers + flush `LW_101B` lumbar skin probe |

### 5.4 Web-Search-First Datasheet Verification, SWD Debugger, 15-Zone Modular Schematic & `7/7 PCB↔SCH` Parity (`Rev 4.7`)
**Always verify every IC datasheet via live web search before editing or signing off.** `KiCad DRC 0 / ERC 0` only verifies that *drawn* pads are connected without shorts — it **cannot** catch omitted mandatory silicon subsystems, wrong MCU peripheral families, missing debugger ESD/damping, wrong bias resistors, or misclassified schematic zones. Every production board (`Rev 4.7`: `1,004 FPs`, `47/47` Outward, `7/7 DRC 0 / ERC 0`, `7/7 ORDERING_PACKAGE.zip` ready with `0` unmapped BOM lines) must pass [references/10-pin-by-pin-silicon-datasheet-audit-checklist.md](./references/10-pin-by-pin-silicon-datasheet-audit-checklist.md) and `pcb_passive_protection_auditor.py`:

| Silicon / Port / Zoning Rule | Mandatory Requirement |
| :--- | :--- |
| **`STM32H743VIT6` (`DS12110` / `AN4938`)** | `Pin 6 (VBAT)=3V3_DIG`, `Pin 10 (VSS)=GND`, `Pin 15 (VDD)=3V3_DIG`, `Pin 19 (VSSA)=GND`, `Pin 20 (VREF+)=VDDA`, `Pin 21 (VDDA)=VDDA`, **`2× 2.2 µF` `C_VCAP1/2`**. |
| **`LAN9252` (`DS00001909`) EtherCAT** | **`12.1 kΩ ±1%` `R_BIAS`** (NOT `12.4 kΩ`!) + `24AA16T-I/SN` SII EEPROM (`U_EE`) + `4.7 kΩ` I2C pull-ups + `R_E2PSIZE` + `RST#` RC. |
| **MCU Debugger (`SWD`) & Dual-Cap `VDDA`** | Every `ARM_SWD_10P` header gets **`D_SWD_ESD` (`USBLC6-4SC6`)**, **`33 Ω` `R_SWDIO/R_SWCLK`**, **`10 kΩ` `R_SWD_PU/PD`**, `NRST` RC, `BOOT0` PD, & **dual-cap `VDDA` (`1 µF + 100 nF`)** behind `600 Ω` ferrite. |
| **Zero Dangling Charge/Power Rails** | Terminate every charge dock (`V58_CHG_DOCK`) with `F_CHG (15 A)` + `D_CHG_TVS (SMDJ60A)` + outward `J_CHG_OUT` + ADC divider — **`0` single-pin nets**. |
| **`DRV8353RS` / `DRV8316CR` Motor Drivers** | `DRV8353RS`: `VDRAIN`, `SHA/B/C`, `SLA/B/C`, `VREF`, **3-ch CSA** (`R_SO_*/C_SO_*`). `DRV8316CR`: **2-ch FOC CSA**, `VREF` cap, `FB_BK → BK_L/R`. |
| **CAN-FD `5 Mbps` & `BQ76942` `6S`** | FDCAN MCU (`STM32G431/G474/H7`, **NEVER `G031`**!) + external **`±20–50 ppm` HSE crystal**. `BQ76942` `6S`: top cell on **`VC10–VC9`** (`VC6_TOP`, TI `SLUSDE9`). |
| **Motor-Driver, `F_PANEL` & **15-Zone** Modularity** | Joint drivers: outward `J_PHASE_UVW`, `J_BRAKE` (+ `Q_BRK`/`D_BRK_FW`), `J_ENC_EXT` (+ ESD). Mainboards: `J_HMI_PANEL` + `5 V J_CRUTCH`. **15 modular schematic/PCB zones** (`0` non-`J_` parts in `CONNECTORS`). |

### 5.5 Optional 2.4 GHz RF/Antenna 3D FDTD Workflow (`Copperweft v0.7.1`)
- **Scope:** Standalone small `2.4 GHz` BLE/Wi-Fi PCB-antenna boards (e.g., wireless remote controller, therapist BLE dongle, wireless IMU node) using external **Copperweft CLI** (`copperweft-app`, `GPL-3.0-or-later` — invoke as an optional external CLI tool only; do **not** embed its GPL app code into this repository).
- **Workflow:**
  1. Generate antenna pattern & full-layer ground strip keepout: `copperweft-app do <proj.cwft> board antenna antenna.json` (`inverted_f` / `inverted_l` / `folded_monopole`).
  2. Preview 3D FDTD mesh budget & frame count: `copperweft-app do <proj.cwft> board fdtd grid fdtd.json`.
  3. Run converged 3D FDTD + far-field radiation pattern: `copperweft-app do <proj.cwft> board fdtd fdtd.json` (`band_ghz: [2.0, 3.0]`, `radiation_ghz: 2.44`, `loss_tangent: 0.02`, `double_decay: true`, `extended: true`, `duration: 2`). Pass criteria: **`provisional: false`**, **`S11 <= -10 dB`** across target band, **`power_balance_error < 3%`**, and verified E/H wave launch over the antenna strip.
  4. Auto-tune element length before fab: `copperweft-app do <proj.cwft> board antenna tune tune.json` (sweeps `±1, ±2 step_mm` and flags board-edge overhang).
- **Explicit Boundaries (Verified Locally on `v0.7.1`):**
  - **NOT for 48 V / 80 A motor drivers** (`20–40 kHz` PWM switching, DC-link ripple, thermal, copper busbars).
  - **NOT a replacement for KiCad 10 + Kelvin production boards:** `import-kicad` (even with `--allow-loss`) currently hard-blocks KiCad 10 PCBs containing `pad_prop_heatsink`, `pad_prop_bga`, `pad_prop_fiducial_glob`, `pad_prop_mechanical`, standalone MOSFET aperture pads, footprint zones/edges, or `B.Mask` `gr_rect` busbar windows. Keep KiCad 10 + Kelvin as the main production backbone.

## 6. Hard Hardware & PCB Fabrication Checklist

- [ ] **DC-Link Hybrid Polymer, Backside DNP MLCC Windows & Reverse-Polarity Rule:** Enforce `no_undersized_hv_electrolytic_fp` (zero `CP_Elec_6.3x9.9` on `≥47 µF / 80–100 V`), zero `50 V` BOM downgrades on `48 V` buses, `≥ 6× 100 µF / 100 V` Hybrid Polymer + `≥ 3× 1210` `4.7 µF / 100 V` phase MLCCs + `≥ 3` backside `B.Mask` `DNP` escape pads on Heavy `Joint 6L`, and unidirectional `SMDJ58A` crowbar-to-fuse (or high-side `LM74700`) instead of low-side `GND` reverse-polarity switches on shared-`GND` CAN-FD robots.
- [ ] **4-Stage Anti-Short PCBA Post-Processing (`IPC-CC-830C` & `IPC-4761 Type VII`):** Include conformal coating spec (`SR` `HumiSeal 1C49/1C55` for `Joint`/`BMS`, `SR`/`UR` `1A33` for `Hub`, `25–75 µm` + UV tracer 100% check), mandatory masking keep-out list (`XT90PW-M`/`XT60`/`JST-GH`/`RJ45`/`USB-C`/`microSD`/`SWD 10P`/`BOOT0`, tactile switches, `TMP117`, `H4`, `M5/M6` bolted faces, `B.Mask` busbars), `IPC-4761 Type VII` via tenting/VIPPO on `Ø0.35 mm` stitching vias, `0.5 mm Formex GK-17 / Nomex` bottom insulation sheet, `UL 94 V-0` silicone terminal boots/potting, and QDD gear-to-PCB baffle + shaft oil seal inside `*_FAB_STACKUP_AND_IMPEDANCE.md` and ordering BOMs.
- [ ] **Web-Search-First Datasheet & SWD Debugger Gate (`Rev 4.7`):** Confirm official vendor datasheets via live web search before signing off; pass `pcb_passive_protection_auditor.py` across **all 7 boards** (`0` single-pin nets, `SWD` ESD/33R/PU-PD, dual-cap `VDDA`, `DS12110` `U_H7` pins & `2× 2.2 µF VCAP`, `DS00001909` `LAN9252` `1/2/11/52..55/57` & `12.1 kΩ` `R_BIAS`, `SLUSDU1` `BQ76952PFBR`, `SLVSES1` `DRV8353RS` + `SDO` 10k PU, `SBAS288` `ADS1256`), confirm `audit_exo_interboard_power_parity()`, regenerate **15-zone** `.kicad_sch` via `kicad10_schematic_generator.py` (`7/7 PCB↔SCH` 1:1 parity), pass `kicad-cli sch erc` (`0` errors) + `pcb drc --severity-all` (`0/0`), and repackage all 7 `ORDERING_PACKAGE.zip` archives (`0` unmapped BOM lines). See [references/10-pin-by-pin-silicon-datasheet-audit-checklist.md](./references/10-pin-by-pin-silicon-datasheet-audit-checklist.md).
- [ ] **Physical Motor-Driver & `F_PANEL` HMI Ports:** Verify outward **`J_PHASE_UVW`**, **`J_BRAKE`** (+ `100 V` MOSFET & freewheel diode), and **`J_ENC_EXT`** (+ ESD) on every joint motor driver (`JointRing-6L`, `GaitLite-4L` dual `J_MOT_L/R`), plus **`J_HMI_PANEL`** external button breakout and `5 V` `J_CRUTCH` parity on mainboards.

- [ ] **Outward Connector Orientation & Mating Cable BOM (`docs/26`):** Run `pcb_passive_protection_auditor.py --check-connectors-only` (`0` inward-facing across rectangular & circular `Edge.Cuts`; `dot >= 0.5`). Remember KiCad 10 `rot=0°` cable-entry vectors: `JST_GH`/`Phoenix_MKDS`/`USB4105`/`DM3AT`/`RJ45_ARJP11A` face `+Y` (`180°` TOP / `0°` BOT / `90°` RIGHT / `-90°` LEFT), while `AMASS_XT30PW-M` faces `-Y` (`90°` LEFT / `-90°` RIGHT). Document exact mating plug housings, crimp/pre-crimped cables, ferrules & pinouts in [docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md](../../docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md).
- [ ] **Apple-Grade Matte Black + ENIG & Silkscreen Hygiene:** Use `apple_pcb_layout_hygiene.py` (`Black` soldermask, `ENIG`, `≥ 3` asymmetric `FID*`, aligned `TP_*` ICT row/column, passive references moved off `F.SilkS` onto `F.Fab`).
- [ ] **LED / Button / E-Stop Safety Gates (`pcb_passive_protection_auditor.py`):** Every MCU-driven LED MUST have a series current-limiting resistor (no `3V3→LED→GPIO` short!); `D_LED_STAT`/`D_LED_FLT` MCU-driven active-low; all `SW_*` buttons have `1k` series R + ESD diode; mainboards include hardware NC `J_ESTOP` (`10k` pull-down) + `Q_PWR_KILL`.
- [ ] **Active Regen Brake Chopper, Phase RC Snubbers & 5 V Pi-Filter (Rev 3.3):** TVS diodes alone CANNOT absorb sustained `20–200 J` eccentric sit-down/stair-descent regen when the BMS `CHG` FET opens. Every motor controller/power hub MUST include a hardware-autonomous hysteresis regen brake chopper (`TLV3201` + `TLV431` + `Q_BRK` + `R_BRK_DUMP`/`J_BRK_DUMP` + `D_BRK_FW`), `4.7 Ω + 1 nF` phase RC snubbers on `PH_A/B/C` (damps `~72 MHz` switching ringing), and a `600 Ω @ 100 MHz` ferrite/LC Pi-filter (`5V_RAW → FB_5V_PI → 5V`) isolating logic & CAN-FD/SPI rails.

- [ ] **Hardware STO Independent of MCU:** Gate-driver `EN_GATE` / PWM enable cut by a dual-channel hardwired E-Stop chain.
- [ ] **MOSFET Voltage Margin:** Selected `V_DS ≥ 1.5 × V_clamp` (covers regen spikes and stray-inductance ringing).
- [ ] **4-Wire Kelvin Current Sense:** Shunt differential traces routed symmetrically from inner resistor pads to the INA (`≥ 2×` wattage derating).
- [ ] **Shoot-Through Dead-Time:** Hardware dead-time `100–300 ns` configured in gate driver and MCU complementary PWM timers.
- [ ] **IPC-2221 Thermal Margin:** Power trace width sized for `ΔT ≤ 20°C` (or replaced with stitched copper pours/busbars above `8 mm`).
- [ ] **IEC 60601-1 `2×MOPP` Isolation:** Reinforced creepage/clearance and milled isolation slots on any board with conductive patient contact (sEMG/electrodes).
- [ ] **IEC 60601-1 Skin Temperature (`41°C / 43°C`):** Run `pcb_thermal_simulator.py --scenario all` across 30-min walk, stair burst, 10 s stall, and `35°C` ambient; enable thermal throttling when `T_skin` nears `40°C`.
- [ ] **Hybrid AI PCB Artwork Lock-Down:** Keep high-`di/dt` switching loops, 4-wire Kelvin shunts, thermal via matrices, and `2×MOPP` barriers locked manually/`atopile` before running Quilter, DeepPCB, or FreeRouting.
- [ ] **Real Per-Pin A* Routing & 14-Point Pre-Order DFM Audit:** `full_eda_board_generator.py` routes via `route_board_real` (`drc_errors == 0`, `unrouted_airwires == 0`, 7-rule DRC + Union-Find connectivity, same-net via slivers eliminated, duplicate segments deduplicated, `2×MOPP` slot respected), and `pcb_14point_preorder_auditor.py` audits all 14 pre-order DFM gates before fab release.
- [ ] **Datasheet-Exact 9-Axis IMU Verification:** Validate exact pin counts (`ICM-42688-P` 14-pin LGA-14, `BMM350` 9-pin WLCSP), dedicated **`1.8 V` LDO** for `BMM350 VDD` (`1.72–1.98 V` max), mandatory `CRST`/`VDD`/`VDDIO` decoupling, and motor-farthest placement using `imu_9axis_selector_and_validator.py`.
- [ ] **Real EDA Sign-Off (No Mock Plots):** Use **official KiCad 10 footprints/3D models + Kelvin v0.2.6 Rust autorouter (`kelvin pcb autoroute`) or FreeRouting v2.1.0 + official `kicad-cli pcb drc --severity-all --refill-zones` (`0 errors, 0 unconnected`)** before exporting Gerbers/Excellon/POS. Never ship matplotlib stick-figure routing or stub-based `.kicad_pcb` files.
- [ ] **Pre-Placement, Locked-Part Baseline, Post-Route & Independent Gerber↔IPC-D-356A Gates ([references/postroute_and_gerber_verification.md](./references/postroute_and_gerber_verification.md)):**
  - `pcb_placement_and_postroute_auditor.py placement-check` (occupancy % verdict, courtyard overlaps, keepouts, numeric `near`/`apart` rules)
  - `pcb_placement_and_postroute_auditor.py baseline-diff` (`"locked": true` mounting holes & connectors protected against silent drift across revisions)
  - `pcb_placement_and_postroute_auditor.py postroute-audit` (power left at signal width, via-fence plane necks, noisy-vs-sensitive proximity, **Power-Path Weakest-Element Rating Table**)
  - `pcb_placement_and_postroute_auditor.py calc impedance` (2D electrostatic Laplace field solver incl. copper thickness & solder mask `ε_r=3.8`, with pure-stdlib closed-form fallback)
  - `gerber_ipc356_netcheck.py netcheck --ipc` + `render` + `diff` (independent RS-274X + Excellon `MixedPlating` + `IPC-D-356A` `A01..A0N` check for `SHORT`/`OPEN`/`NO_DRILL`/`NO_COPPER`, silk-on-pad, silk-outside-outline, and release-to-release XOR diff; verified **10/10 boards `0/0/0/0`** on 2026-12-31)
- [ ] **Regulatory & Prototyping Disclaimer:** Generated specs, BOMs, KiCad rules, and Ngspice netlists are for **education, research, simulation, and prototyping**—not certified medical hardware—and require formal **IEC 60601-1 / IEC 60601-1-2 EMC / IEC 80601-2-78** (or **ISO 13482**) accredited lab testing before human trials.
