---
name: gait-robot-electronics-firmware
description: >-
  Guides embedded hardware, power electronics, and real-time firmware design for
  lower-limb gait rehabilitation and assistive robots. Covers 20–40 kHz BLDC FOC
  motor drives, dual encoders, DC-bus regenerative braking clamps, BMS/power trees,
  IEC 60601-1 2xMOPP and Type BF patient isolation, CAN-FD vs EtherCAT real-time
  bus budgeting, STM32/RTOS + Linux RT-PREEMPT split architectures, and sEMG/IMU/FSR
  analog front-ends (AFE). Use when designing motor driver PCBs, power/thermal
  budgets, embedded communication buses, or low-level firmware loops.
  KO: 임베디드 펌웨어, FOC 모터제어, 엔코더, 전류 루프, MCU 선정.
---

# Gait Robot Electronics & Real-Time Firmware

Engineering runbook for the electrical, power, sensing, and embedded-firmware layers beneath [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md) and [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md). For modular PCB partitioning, 3-phase BLDC motor-driver schematics, IPC-2221 copper/trace width sizing, BOMs, KiCad DRC rules, and Ngspice `.cir` netlist generation, pair with [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md). For system-level battery packs, AWG wire harnesses, keyed connectors, E-Stop/STO safety chains, and `IP42–IP54` enclosures (전장부 설계), pair with [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md).

## 1. Platform Architecture Routing Matrix

| Platform Class | Bus & Cycle Rate | MCU / Compute Split | Power & Safety Hardware | Sensor AFE Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Lightweight Daily Wearable** (`< 3 kg`, 2–4 DOF) | **CAN-FD** (`1/5 Mbps`, `1 kHz`) | Single **STM32G4/H7** per joint or dual-core central MCU (FreeRTOS/Zephyr) | `24–48 V` Li-ion + BMS, TVS/active regen clamp, MOSFET e-fuse, hardware STO | Low-power IMU (SPI DMA), single/dual magnetic encoders |
| **Clinical Rehab / Complete-SCI** (6–12 DOF) | **EtherCAT** (`100 Mbps`, `1–4 kHz`) | **Linux RT-PREEMPT** SBC (MPC/HL) + real-time **STM32/DSP** motor slave nodes | `48 V` LiFePO4/Li-ion + pre-charge, brake chopper resistor, mechanical holding brakes, `2×MOPP` | Isolated **Type BF sEMG AFE** (CMRR > 100 dB, DRL), dual encoders, F/T load cells |

## 2. Five-Step Electronics & Firmware Workflow

1. **Specify Motor Drive & Dual Encoders**
   - Design `20–40 kHz` FOC current loop (Clarke/Park, SVPWM, back-EMF decoupling, voltage-circle saturation, anti-windup) with rotor + joint output absolute encoders to detect backlash or SEA deflection. Read [01-foc-motor-drive-and-dual-encoders.md](./references/01-foc-motor-drive-and-dual-encoders.md).

2. **Size Power Tree, Regen Clamp & Isolation**
   - Include pre-charge inrush limiting, active brake chopper / TVS clamping for deceleration regeneration, and **IEC 60601-1 `2×MOPP` + Type BF** floating isolation for skin-contact sEMG/electrodes. Read [02-power-bms-regen-and-isolation.md](./references/02-power-bms-regen-and-isolation.md).

3. **Budget Real-Time Bus & RTOS Determinism**
   - Keep **CAN-FD / EtherCAT bus utilization `< 50%`** for worst-case jitter margin. Separate hard-RT DMA/ISRs (zero heap allocation, fixed priority) from telemetry/BLE tasks. Read [03-realtime-bus-and-mcu-rtos.md](./references/03-realtime-bus-and-mcu-rtos.md).

4. **Design Sensor AFE & Timestamping**
   - Match sEMG INA CMRR/DRL/ESD, IMU SPI DMA hardware timestamping, and load-cell/FSR Wheatstone bridge conditioning. Read [04-sensor-afe-and-verified-references.md](./references/04-sensor-afe-and-verified-references.md).

5. **Simulate & Verify Budgets Before PCB Spin**
   - Run the three zero-dependency Python verification scripts below before freezing schematic values or ordering PCBs.

## 3. Reference Index (Progressive Disclosure)

- [references/01-foc-motor-drive-and-dual-encoders.md](./references/01-foc-motor-drive-and-dual-encoders.md) — d-q FOC equations, SVPWM, shunt sensing, dual encoders, cogging compensation, hardware STO/brake coils.
- [references/02-power-bms-regen-and-isolation.md](./references/02-power-bms-regen-and-isolation.md) — Power tree, pre-charge, regen brake chopper, `2×MOPP` / Type BF isolation, thermal network (`T_skin ≤ 41°C`).
- [references/03-realtime-bus-and-mcu-rtos.md](./references/03-realtime-bus-and-mcu-rtos.md) — CAN-FD vs EtherCAT bit-time budgeting, CRC/frame packing, STM32 + RT-PREEMPT split, watchdog FSM.
- [references/04-sensor-afe-and-verified-references.md](./references/04-sensor-afe-and-verified-references.md) — sEMG/IMU/FSR AFEs, EMI/ESD practices, verified standards and references.
- [references/05-motor-driver-ics-mcu-cpu-and-flashing-guide.md](./references/05-motor-driver-ics-mcu-cpu-and-flashing-guide.md) — Verified datasheet matrix (`DRV8353RS`, `DRV8323RS`, `LMG1210`, `TMC4671`, `STSPIN32G4`), **MCU vs CPU** selection (`STM32G474`, `TI C2000 F280049C/F28388D`, `Jetson Orin`), exact flashing (`SWD`/`openocd`/`UniFlash`/`FoE`), and 6-step safe bench bring-up.
- Deep physics monograph: [docs/06-electric-motor-and-driver-physics-research.md](../../docs/06-electric-motor-and-driver-physics-research.md) — **Harnefors & Nee (1998)** IMC FOC PI tuning, `1.5 T_s` phase margin, dead-time voltage distortion, and Miller $dV/dt$ / `DRV8353` `IDRIVE` notes.

## 4. Executable Verification Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/foc_current_loop_sim.py](./scripts/foc_current_loop_sim.py) | Discrete d-q PMSM FOC PI loop + voltage-circle saturation + regen brake chopper sim | `uv run python scripts/foc_current_loop_sim.py --demo` |
| [scripts/canfd_bus_budget.py](./scripts/canfd_bus_budget.py) | CAN-FD (1/5 Mbps) & EtherCAT (100 Mbps) cycle latency and bus utilization calculator | `uv run python scripts/canfd_bus_budget.py --demo` |
| [scripts/power_thermal_budget.py](./scripts/power_thermal_budget.py) | System power tree, regen chopper sizing, and junction/skin thermal network checker | `uv run python scripts/power_thermal_budget.py --demo` |
| [scripts/test_electronics_firmware.py](./scripts/test_electronics_firmware.py) | Unit tests for FOC convergence, regen clamp, bus overload detection, and thermal limits | `uv run python -m unittest -v scripts/test_electronics_firmware.py` |
| [scripts/foc_driver_c99_codegen.py](./scripts/foc_driver_c99_codegen.py) | Generates zero-heap **C99 3-phase FOC + SVPWM + STO/OCP/OVP/UVP/OTEMP** firmware header (`foc_motor_driver.h`) | `uv run python scripts/foc_driver_c99_codegen.py --v-bus 48 --i-max 50 --out-dir ./fw_out` |
| [scripts/test_foc_c99_codegen.py](./scripts/test_foc_c99_codegen.py) | Live **`clang -std=c99 -Wall -Wextra -Werror`** compile & fault-matrix tests (STO/OCP/OVP/chopper/NaN) | `uv run python -m unittest -v scripts/test_foc_c99_codegen.py` |
| [scripts/motor_ic_mcu_and_flashing_selector.py](./scripts/motor_ic_mcu_and_flashing_selector.py) | Checks driver IC datasheet margins (`DRV8353/8323/LMG1210/TMC4671/STSPIN32G4`), selects MCU + Host CPU, exports flashing & bring-up guide | `uv run python scripts/motor_ic_mcu_and_flashing_selector.py --demo` |
| [scripts/test_motor_ic_mcu_selector.py](./scripts/test_motor_ic_mcu_selector.py) | Unit tests for `DRV8323` 48V rejection, GaN/`LMG1210` routing, `C2000`/`FoE`, Jetson/MCU-only routing & guide export | `uv run python -m unittest -v scripts/test_motor_ic_mcu_selector.py` |
| [scripts/joint_central_bus_architect.py](./scripts/joint_central_bus_architect.py) | **2-tier joint-to-central sensor bus architect & 7-rule distance/capacitance linter** (`I2C <= 0.10 m / 400 pF`, `SPI <= 0.12 m`, `UART TTL <= 0.30/0.50 m`, `Analog <= 0.15 m`, `RS-422/CAN-FD/EtherCAT`) + **zero-heap C99 aggregator** | `uv run python scripts/joint_central_bus_architect.py --profile complete_sci_12dof --out-dir ./bus_out` |
| [scripts/test_joint_central_bus.py](./scripts/test_joint_central_bus.py) | 11 unit tests incl. live **`-std=c99 -Wall -Wextra -Werror`** compile & execution of 16B/24B/20B codecs, aggregator freshness, seq-gaps & watchdogs | `uv run python -m unittest -v scripts/test_joint_central_bus.py` |
| [scripts/motor_angle_encoder_designer.py](./scripts/motor_angle_encoder_designer.py) | **12-encoder selector, 8-rule magnetic/mechanical/EMI linter & zero-heap C99 dual-encoder zero-homing/slip/ROM guard** (`AS5600` block, hollow-shaft, diametric magnet, non-ferromagnetic holder, airgap/eccentricity, `SPI <= 0.12 m`, stray-field shield) | `uv run python scripts/motor_angle_encoder_designer.py --profile incomplete_qdd_6dof --out-dir ./enc_out` |
| [scripts/test_motor_angle_encoder_designer.py](./scripts/test_motor_angle_encoder_designer.py) | 10 unit tests incl. live **`clang -std=c99 -Wall -Wextra -Werror`** verification of zero-homing init, multi-turn wrap, gear-slip & ROM fault latches | `uv run python -m unittest -v scripts/test_motor_angle_encoder_designer.py` |

- Canonical 2-tier bus & physical distance spec: [docs/10-joint-to-central-sensor-bus-architecture.md](../../docs/10-joint-to-central-sensor-bus-architecture.md)
- Motor angle encoder research (magnetic `AS5047P`/`MT6835`/`TLE5012B`/`RM44`, hollow-shaft `AksIM-2`/`iC-MU`/`IncOder`): [docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md](../../docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md)

## 5. Hard Electrical Safety Checklist

- [ ] **Hardware STO (Safe Torque Off):** Cuts gate-drive PWM independently of MCU firmware/software hang.
- [ ] **Regen Overvoltage Clamp:** Active brake chopper or TVS prevents DC-bus voltage spikes during eccentric braking.
- [ ] **Patient Isolation (IEC 60601-1):** `2×MOPP` barrier and **Type BF** floating isolation on conductive sEMG/sensor leads.
- [ ] **Thermal Limits:** MOSFET/motor winding `T_j ≤ 125°C` and patient-contactable enclosure `T_skin ≤ 41°C`.
- [ ] **Bus Margin & Watchdog:** Real-time bus utilization `< 50%`; missed frames trigger local damped safe fallback.
- [ ] **Regulatory Scope Note:** Reference scripts and schematics require formal **IEC 60601-1 / 60601-1-2 EMC** lab testing prior to human trials.
