---
name: gait-robot-thermal-stress-testing
description: >-
  Simulates extreme thermal and electrical stress scenarios for wearable gait
  rehabilitation and assistive robots, designs actuator/PCB heatsink stacks
  (Al6061 fins, stator vacuum potting, TIM pads, aerogel/PCM skin barriers,
  thermal vias, forced micro-blowers), enforces IEC 60601-1 Clause 11/13
  (41°C / 43°C skin-contact limits) and MOSFET/winding derating, and exports
  zero-heap C99/C++20 thermal foldback & 500 ms stall-watchdog headers. Use when
  performing worst-case thermal analysis, locked-rotor stall testing, hot-ambient
  endurance checks, regen-resistor pulse sizing, or heatsink optimization.
  KO: 발열 시뮬레이션, 쿨링팬, 히트싱크, 온도센서, 열 스트레스.
---

# Gait Robot Extreme Stress & Thermal/Heatsink Design Testing

End-to-end electro-thermal stress verification runbook complementing [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md) and [gait-robot-emc-kc-certification](../gait-robot-wireless-ble-mobile-control/SKILL.md).

## 1. Extreme Stress Test Matrix (6 Scenarios)

| Scenario Key | Stress Condition | Primary Risk | Safe Pass Limit (Protected) |
| :--- | :--- | :--- | :--- |
| **`hot_ambient_40c_walk_60min`** | `40°C` hot ambient, 60 min continuous walk | Cumulative housing & skin soak | `T_skin ≤ 43.0°C`, `T_j < 125°C` |
| **`stair_climb_100kg_burst_120s`** | `1.65×` nominal torque burst, 120 s stair climb | Fast MOSFET/winding $I^2R$ spike | `T_skin ≤ 41.0°C`, `T_j < 125°C` |
| **`locked_rotor_stall_15s`** | `0 RPM` locked rotor at peak torque, 15 s | Instant Back-EMF=0 ohmic runaway | `500 ms` stall trip → `T_skin ≤ 43.0°C`, `T_j < 125°C` |
| **`repeated_sts_5x_with_regen`** | `5×` consecutive Sit-to-Stand + Stand-to-Sit regen pulses | Brake dump resistor overheating | `T_regen < 150°C`, `T_skin ≤ 43.0°C` |
| **`blocked_airflow_single_fault`** | IEC 60601-1 Cl. 13 jacket/blocked vent (`0.4×` convection) | Single-fault thermal accumulation | `T_skin ≤ 43.0°C`, `T_j < 125°C` |
| **`low_soc_high_current_surge`** | `10% SoC` bus sag → `+18%` current surge | Higher conduction loss ($I^2R$) | `T_skin ≤ 43.0°C`, `T_j < 125°C` |

## 2. Five-Step Thermal Design & Open-Source Simulation Workflow

1. **Run Coupled 6-Node Cauer RC Stress Suite:**
   - Execute `uv run python scripts/thermal_and_stress_simulator.py --demo` (or `--profile exo12dof_48v --scenario all`) to check unprotected runaway vs firmware $I^2t$ foldback + `500 ms` stall watchdog.
2. **Compare Cooling & Heatsink Architectures:**
   - Evaluate `bare_enclosure`, `al6061_24fin_potted_tim`, `al6061_fin_plus_aerogel_pcm`, and `forced_micro_blower` using fin efficiency $\eta_f = \tanh(mL)/(mL)$, $R_{\text{th,ca}}$, added mass (g), and IEC 60601-1 skin temperature margin.
3. **Forced-Air Heatsink Duct & Airflow CFD Simulation (PC-Style Cooling):**
   - Execute `uv run python scripts/airflow_cfd_heatsink_simulator.py --demo --ip54-mesh` to match Fan `P-Q` curves (`40×40×10 mm` axial vs radial blower, `25×25×10 mm` joint micro-blower) against Al6061 fin-channel hydraulic resistance ($\Delta P$), solve the 2D coupled airflow/CHT temperature field (Passive vs Forced-Air), and verify `IEC 60601-1 ≤ 41°C` skin contact via aerogel barrier + `35°` outward exhaust louvers.
   - Export a ready-to-run 3D **OpenFOAM `chtMultiRegionFoam`** case (with real `fan` `jumpTable` `P-Q` boundary condition & localized `fvOptions` heat sources) via `--export-openfoam <dir>`.
4. **Run 3D PCB Thermal Field Check (Open-Source Toolchain):**
   - For board-level hot spots from real `.kicad_pcb` copper planes & via arrays:
     - **Kelvin `pcb xray`:** `kelvin pcb xray <board.kicad_pcb> --power ... --json`
     - **KiTherm** (`samerps/KiTherm`, browser-driven 3D voxel / Gmsh + Elmer FEM direct from `.kicad_pcb`)
     - **OpenPE** / **FreeCAD `fcad_pcb` + Gmsh + Elmer FEM / CalculiX** for housing-coupled thermal-mechanical warping.
5. **Embed Real-Time Firmware Thermal Foldback & Stall Watchdog:**
   - Export zero-heap headers via `--emit-c <path>` and `--emit-cpp <path>` (`thermal_derating_guard.{h,hpp}`), compile with `-Wall -Wextra -Werror`.
6. **Physical Thermal Chamber & IR Camera Sign-Off:**
   - Validate predictions with NTC thermistors, thermocouple skin patch (`IEC 60601-1 Cl. 11`), and FLIR IR camera prior to human trials.

## 3. Reference Index

- [references/01-wearable-thermal-heatsink-and-extreme-stress-guide.md](./references/01-wearable-thermal-heatsink-and-extreme-stress-guide.md) — Open-source PCB/motor thermal tools (KiTherm, Kelvin `pcb xray`, Elmer FEM), IEC 60601-1 Clause 11/13 (`41°C/43°C`), QDD vacuum potting, rounded outward Al6061 fins, PCM/aerogel barriers & firmware $I^2t$ foldback.

## 4. Executable Scripts (Pure Python 3 Stdlib)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/thermal_and_stress_simulator.py](./scripts/thermal_and_stress_simulator.py) | 6-node coupled Cauer RC simulator, 6 extreme stress tests, heatsink/fin/PCM designer & C99/C++20 guard codegen | `uv run python scripts/thermal_and_stress_simulator.py --demo` |
| [scripts/test_thermal_and_stress_simulator.py](./scripts/test_thermal_and_stress_simulator.py) | 7 unit tests: unprotected stall runaway, 6/6 protected passes for both robots, heatsink monotonicity, regen pulse safety & C/C++ export | `uv run python -m unittest -v scripts/test_thermal_and_stress_simulator.py` |
| [scripts/board_temp_sensor_and_telemetry.py](./scripts/board_temp_sensor_and_telemetry.py) | All-7-PCB + skin temperature sensor architecture (`NTC`, `TMP117`, `TMP1075`), Beta/open/short diagnostics, I2C `ALERT` registers, `8-byte CAN-FD` telemetry & C99/C++20 codegen ([docs/23](../../docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) | `uv run python scripts/board_temp_sensor_and_telemetry.py --demo --profile exo12dof` |
| [scripts/test_board_temp_sensor_and_telemetry.py](./scripts/test_board_temp_sensor_and_telemetry.py) | 8 unit tests: NTC Beta accuracy, open/short diagnostics, `TMP117`/`TMP1075` `ALERT` roundtrip, `41.0°C` skin trip, single/multi-fault cap, CAN-FD frame & live `clang`/`clang++ -Werror` parity | `uv run python -m unittest -v scripts/test_board_temp_sensor_and_telemetry.py` |
| [scripts/airflow_cfd_heatsink_simulator.py](./scripts/airflow_cfd_heatsink_simulator.py) | Forced-air fan `P-Q` vs Al6061 fin-channel resistance matcher, 2D coupled airflow/CHT finite-volume solver, duct hardware spec & OpenFOAM `chtMultiRegionFoam` exporter | `uv run python scripts/airflow_cfd_heatsink_simulator.py --demo --ip54-mesh --export-openfoam <dir>` |
| [scripts/test_airflow_cfd_heatsink_simulator.py](./scripts/test_airflow_cfd_heatsink_simulator.py) | 7 unit tests: `P-Q` convergence, axial vs radial blower high-resistance check, forced vs passive CHT cooling, `IEC 60601-1` skin safety & OpenFOAM export | `uv run python -m unittest -v scripts/test_airflow_cfd_heatsink_simulator.py` |

## 5. Hard Thermal & Stress Safety Checklist

- [ ] **Skin-Contact Limit (`IEC 60601-1 Cl. 11`):** Keep metallic/housing contact `≤ 41.0°C` nominal (`≤ 43.0°C` single-fault / justified in ISO 14971 RMF).
- [ ] **Single-Fault Stall Protection (`Cl. 13`):** Hardware + firmware stall watchdog cuts or folds torque within `500 ms` at `0 RPM` peak current.
- [ ] **Outward Rounded Fins & Inner Barrier:** Direct rounded Al6061 fins strictly outward away from patient clothing/skin; place aerogel/PCM barrier toward cuff side.
- [ ] **Temperature-Dependent Resistance Feedback:** Always include $R_{\text{cu}}(T)$ (`+0.393%/°C`) and $R_{\text{DS(on)}}(T)$ (`+0.55%/°C`) to capture positive thermal-runaway feedback.
- [ ] **Regen Dump Resistor Pulse Rating:** Verify `5×` consecutive Sit-to-Stand eccentric braking keeps chassis resistor `< 150°C` (or derates cadence).
- [ ] **Forced-Air Duct & `P-Q` Fan Margin:** Match fan `P-Q` curve against Al6061 fin-channel + IP54 intake mesh resistance (`ΔP`), keep intake/exhaust open area `≥ 1.5×` fan sweep area, vent exhaust louvers **`35°` outward away from patient skin**, and apply `< 38 dBA` PWM acoustic scheduling.
