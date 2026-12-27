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
| [scripts/pcb_passive_protection_auditor.py](./scripts/pcb_passive_protection_auditor.py) | **Fire-safety, datasheet passive completeness & informational `thermal_sensor_coverage` auditor** (parses `.kicad_pcb` for floating `FB/COMP/SS/RON/UVLO/VCAP/BIAS` nets, fuses, TVS/ESD, bulk electrolytics, 6-MOSFET gate/bleed resistors, `REF5025`/RC filters, debounce caps, and `NTC`/`TMP117`/`TMP1075` coverage per [docs/23](../../docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) | `uv run python scripts/pcb_passive_protection_auditor.py --pcb <board.kicad_pcb> --profile <profile>` |
| [scripts/test_pcb_passive_protection_auditor.py](./scripts/test_pcb_passive_protection_auditor.py) | 6 unit tests covering floating `FB`, sparse 3-MOSFET bridge, missing `VCAP`/`R_BIAS`/`REF5025`, and complete board passes | `uv run python -m unittest -v scripts/test_pcb_passive_protection_auditor.py` |
| [scripts/kicad10_schematic_generator.py](./scripts/kicad10_schematic_generator.py) | **Synchronized KiCad 10 `.kicad_sch` generator** (100% 1:1 `sch_refs == pcb_refs` parity from `.kicad_pcb`, real `lib_symbols`, Apple-style `01..12` functional zones, orthogonal Manhattan wires) | `uv run python scripts/kicad10_schematic_generator.py --pcb <board.kicad_pcb> --out-sch <board.kicad_sch>` |
| [scripts/apple_pcb_layout_hygiene.py](./scripts/apple_pcb_layout_hygiene.py) | **Apple-grade PCB Matte-Black + ENIG & DFM hygiene auditor/patcher** (checks/patches `Black` soldermask, `ENIG`, `≥3` global SMT fiducials `FID*`, `TP_*` ICT test points, clean passive silkscreen, RF keepout & GND via count) | `uv run python scripts/apple_pcb_layout_hygiene.py --pcb <board.kicad_pcb> --apply-finish` |
| [scripts/test_apple_pcb_layout_hygiene.py](./scripts/test_apple_pcb_layout_hygiene.py) | Unit tests for Apple Matte-Black/ENIG stackup patching, clean board pass & dirty silkscreen/fiducial/keepout detection | `uv run python -m unittest -v scripts/test_apple_pcb_layout_hygiene.py` |
| [scripts/motor_emf_regen_and_emi_analyzer.py](./scripts/motor_emf_regen_and_emi_analyzer.py) | **Faraday Back-EMF, BMS CHG-FET open regen surge, active brake chopper sizing, 3-phase RC snubber (`f0`, `Rs`, `Cs`) & `dV/dt`/`dI/dt` EMI Pi-filter attenuation analyzer** | `uv run python scripts/motor_emf_regen_and_emi_analyzer.py --demo` |
| [scripts/test_motor_emf_regen_and_emi_analyzer.py](./scripts/test_motor_emf_regen_and_emi_analyzer.py) | 6 unit tests covering GaitLite `21.6 V` & Exo `48 V` chopper clamping, exact energy balance, `0603` snubber loss & `-60 dB` Pi-filter attenuation | `uv run python -m unittest -v scripts/test_motor_emf_regen_and_emi_analyzer.py` |

## 5. USB-C / Charge Port 3D Footprint Hygiene & Per-User Patient Training Data Storage

### 5.1 Mandatory KiCad 10 3D-Modeled Edge Connectors
Never select flat pad-only footprints (e.g. `USB_C_Receptacle_HRO_TYPE-C-31-M-12`, `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal`) whose `.kicad_mod` lacks a built-in KiCad 10 `.step` 3D model — they render as invisible empty outlines in 3D inspection and cause enclosure-cutout misses.

| Role | Approved KiCad 10 Footprint (`3D=True`) | Notes |
| :--- | :--- | :--- |
| **`USB-C` Diagnostic / PD 65W** | `Connector_USB.pretty:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | Set `min_hole_clearance: 0.15 mm` in `.kicad_pro` for NPTH alignment pegs (`0.194 mm` actual); pair with `USBLC6-2SC6` + `5.1 kΩ` CC or `STUSB4500QTR` PD 3.0 sink |
| **`microSD` Push-Push Slot** | `Connector_Card.pretty:microSD_HC_Hirose_DM3AT-SF-PEJM5` | Add `USBLC6-2SC6` ESD, `33 Ω` CLK series damping, `10 kΩ` CMD/CD pull-ups, and **`47–100 µF` power-loss holdup cap** |
| **On-Board `eMMC 5.1` (Clinical)** | `Package_BGA.pretty:LFBGA-100_10x10mm_Layout10x10_P0.8mm` | `0.8 mm` pitch escapes cleanly on 8L without microvias; route outer-ring balls + `33 Ω` CLK + `EMMC_VDDI` `100 nF` |
| **On-Board `QSPI SLC NAND` (Light)** | `Package_SON.pretty:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm` | `W25N01GV` `1 Gbit (128 MB)` SLC endurance (`100k P/E`), tiny `6×5 mm` footprint |
| **Crash / E-Stop `FRAM` Black-Box** | `Package_SO.pretty:SOIC-8_3.9x4.9mm_P1.27mm` | `MB85RS2MT` `2 Mbit` SPI FRAM (`10^13` write cycles, instant zero-latency fault ring-buffer) |
| **Battery / Charge Terminals** | `AMASS_XT60-M_1x02_P7.20mm_Vertical` / `TerminalBlock_Phoenix_MKDS-1,5-2/3-5.08` | Real 3D bodies rated `24–30 A` (`MKDS` / `XT60`) with unmistakable silkscreen voltage ratings |

### 5.2 Hybrid Dual-Tier Patient Training Data Storage Architecture
Gait telemetry at `500 Hz` (12-DOF IMU + encoders + phase currents + GRF + torque commands) consumes **`~40–60 MB/h` raw** (**`~8–15 MB/h`** delta-compressed). Wearable vibration can unseat spring-loaded cards mid-gait, so production boards pair **soldered non-volatile memory** with a **removable `microSD` slot**:

| Tier / Device | Capacity & Endurance | Approx. BOM Cost | Best Robot Role |
| :--- | :--- | :--- | :--- |
| **Soldered `2 Mbit SPI FRAM`** (`MB85RS2MT`) | `256 KB` / `10^13` cycles | **`~$2.20`** | Both robots: E-Stop/brownout black-box, session header, atomic metadata |
| **Soldered `1 Gbit QSPI SLC NAND`** (`W25N01GV`) | `128 MB` / `100k P/E` (~30+ h compressed) | **`~$1.80`** | `GaitLite-W1` (`< 2 kg`): vibration-proof primary log even with `microSD` removed |
| **Soldered `16 GB Industrial eMMC 5.1`** (`MTFC16G`) | `16 GB` / `3k–10k P/E` (300+ h raw) | **`~$4.50–$6.00`** | `EXO-12DOF` clinical: multi-patient encrypted archive on `SDMMC1` |
| **Removable `microSD` (`Hirose DM3AT`)** | `32–64 GB` industrial SLC/pSLC card | **`~$8–$12`** | Both robots: instant hospital/researcher drag-and-drop bulk log export |

- **Per-User Data Safety:** Partition logs by `/patients/<patient_uuid>/<session_ts>.bin`, commit via **`LittleFS` / CRC32 atomic blocks** with power-loss holdup capacitor, encrypt at rest with **`AES-256-GCM`** (HIPAA / 개인정보보호법), and **offload storage I/O off the `20 kHz` FOC MCU** (dedicated DMA on `STM32H743` or co-processor `nRF54L15` SPI bus on `GaitLite-4L`) so flash erases never inject motor-control jitter.

## 6. Hard Hardware & PCB Fabrication Checklist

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
- [ ] **Regulatory & Prototyping Disclaimer:** Generated specs, BOMs, KiCad rules, and Ngspice netlists are for **education, research, simulation, and prototyping**—not certified medical hardware—and require formal **IEC 60601-1 / IEC 60601-1-2 EMC / IEC 80601-2-78** (or **ISO 13482**) accredited lab testing before human trials.
