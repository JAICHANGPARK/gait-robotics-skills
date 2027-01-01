---
name: gait-robot-comm-bus-signal-integrity
description: >-
  Designs and audits joint-to-central-board sensor and actuator communication
  buses, shielded differential harnesses, and oscilloscope signal integrity (SI)
  for lower-limb gait rehabilitation and wearable assistive robots. Explains and
  quantifies why single-ended I2C, UART, and SPI fail at 0.5-2.0 m beside
  20-40 kHz motor PWM (capacitive RC shark-fin rise time, >400 pF UM10204 limit,
  transmission-line ringing, ground bounce), selects differential CAN-FD / RS-485
  / EtherCAT PHYs with split 120-ohm termination, common-mode chokes, and ESD
  protection, defines per-link PUR STP cable specs and pinouts, and provides
  practical oscilloscope probing checklists. Use when designing inter-board robot
  communication cables, debugging dropped packets at ~2 m, or specifying bus PHYs.
  KO: 통신 버스, 신호무결성, CAN-FD, EtherCAT, RS-485.
---

# Gait Robot Comm-Bus & Signal Integrity (통신 케이블·프로토콜·파형 무결성)

Engineering runbook linking [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md), and [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md) to ensure **every joint sensor (encoder, IMU, load cell, Hall/temp, HMI) reaches the central controller reliably over real moving robot harnesses without oscilloscope waveform collapse**.

## 1. Why Single-Ended `I2C` / `UART` / `SPI` Fail at `~2 m` on Robots

| Bus / PHY | Signaling & Reference | Max Practical Robot Reach | Typical Failure Symptom on Oscilloscope at `2 m` | Where to Use on Exoskeleton |
| :--- | :--- | :--- | :--- | :--- |
| **`I2C`** (`400 kHz` FM) | Open-drain, single-ended `3.3 V` | **`≤ 0.25–0.35 m`** (`C_tot ≤ 400 pF`) | Rounded RC "shark-fin" rising edge (`t_r > 300 ns`), NACK / bus hang | **Board-local ONLY** (`BMM350`, `BQ25756`, `< 6 cm` PCB traces) |
| **`UART`** (`3.3 V TTL`) | Single-ended push-pull vs GND | **`≤ 0.50 m`** (noisy motor frame) | Ground-shift false start bits (`ΔV_GND > 0.6 V`), PWM spikes | **Board-local / chip-to-chip ONLY** (`STM32 ↔ nRF54L15`) |
| **`SPI`** (`2–10 MHz`) | Single-ended, fast edge (`3–10 ns`) | **`≤ 0.35–0.50 m`** w/ `47 Ω` damping | Severe ringing/overshoot (`|Γ| > 0.7`), double-clocking | **Short shielded hub-to-hip encoder** (`≤ 0.35 m`, `47 Ω` series + ESD) |
| **`RS-485`** (`1 Mbps`) | Differential `±1.5–5 V`, `120 Ω` STP | **`10–100+ m`** (`−7..+12 V` CM) | Clean differential eye (`CH1−CH2`) w/ `120 Ω` + **`470 Ω`** (`3.3 V`) bias + 3rd GND | **Crutch / Therapist pendant / HMI** (`1–3 m` moving tether) |
| **`CAN-FD`** (`1 / 5 Mbps`) | Differential dominant/recessive, `120 Ω` | **`5–25 m`** (`±12 V` CM, stub **`≤ 0.10 m`** @ `5 Mbps`) | Flat plateaus, crisp `60 ns` transitions w/ split `60.4+60.4 Ω + 4.7 nF` | **Joint ring nodes, foot GRF pods, battery BMS** (high-EMI trunk) |
| **`EtherCAT`** (`100BASE-TX`) | Transformer-isolated `100 Ω` STP | **`100 m` / hop** (`1.5 kV` iso) | Compliant `MLT-3` eye with `100 Ω` diff pairs + shield | **12-DOF high-rate (`1–4 kHz`) pelvic hub ↔ external host/daisy chain** |

> **Rule of Thumb (Golden Rule):** *Never run raw `I2C` or `3.3 V UART` off a board past `0.3–0.5 m` across a motor-bearing joint.* Put a small local MCU (`STM32G431` / `STM32G031`) on each remote sensor/HMI board, read sensors over `< 3 cm` local SPI/I2C, and cross the moving harness over **differential `CAN-FD` (`TCAN1044V`), `RS-485` (`THVD1450`), or `EtherCAT`** with twisted-pair shielding, common-mode choke, TVS/ESD, and proper `120 Ω` termination.

## 2. Five-Step Comm-Bus & Cable Engineering Workflow

1. **Audit Every Link's Length, Speed & EMI Zone**
   - Classify each sensor/actuator link as **on-board (`< 0.1 m`)**, **short intra-chassis (`≤ 0.35 m`)**, or **inter-joint trunk (`0.5–2.5 m`)** beside `20–40 kHz` PWM motor leads.
2. **Run Closed-Form SI & Eye-Margin Analysis**
   - Execute `scripts/comm_bus_si_analyzer.py --compare-2m` to quantify RC rise time, `C_tot`, critical length `L_crit`, reflection coefficient `|Γ|`, ground-bounce noise margin, and estimated eye opening %.
3. **Specify Transceiver, Protection & Termination on the Schematic/PCB**
   - **CAN-FD (`TCAN1044VDRQ1`, `5 Mbps`):** Strict layout order from connector inward: **`Connector → PESD2CAN ESD → Low-leakage CMC (ACM2012 / TDK ACT1210R / Murata DLW43SH) → Split 120 Ω (60.4 Ω + 60.4 Ω + 4.7 nF 50V X7R @ trunk ends only) → TCAN1044V`**. Decouple **both `VCC` and `VIO` with `100 nF`**, keep drop stubs **`≤ 0.10 m`** at `5 Mbps`.
   - **RS-485 (`THVD1450DR`, `3.3 V`):** `SOT-23` TVS (`SM712`), `120 Ω` end termination, **`470 Ω` (1%)** pull-up/pull-down fail-safe bias (`R_FS = ((3.3/0.2)−1)×30 Ω = 465 Ω` per TI app note; `560 Ω` is for `5 V` rails only!), plus a **dedicated 3rd signal GND conductor** (never use the shield as return!).
   - **Short SPI (`≤ 0.35 m`):** `47 Ω` source-series damping resistors + `USBLC6-2SC6` ESD + individual ground return per signal pair.
4. **Select Continuous-Flex Shielded Cable & Pinout**
   - Use **PUR-jacketed shielded twisted-pair (STP)** rated for robot flexing (`120 Ω` characteristic impedance, `24–26 AWG` signal / `20–22 AWG` power, bend radius `≥ 8× OD`, `360°` braid termination at chassis GND). Key every connector (`JST-GH`, `M12 A/X-code`) so power and signal can never cross-mate.
5. **Verify on the Bench Oscilloscope**
   - Measure **differential `CH1 − CH2`** (or true diff probe) directly at the **receiver pins** using a **short spring ground clip** (never a `15 cm` alligator lead). Confirm overshoot `< 20%`, steady dominant/recessive levels, and clean eye opening while motors run under load.

## 3. Reference Index

- [references/01-comm-bus-physics-and-oscilloscope-si.md](./references/01-comm-bus-physics-and-oscilloscope-si.md) — Exact equations (I2C RC, `L_crit`, `Γ`, `R_s`, `ΔV_GND`, CAN-FD split term, RS-485 fail-safe), cable matrix, and oscilloscope troubleshooting playbook.

## 4. Executable Scripts (Pure Python 3 stdlib ONLY)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/comm_bus_si_analyzer.py](./scripts/comm_bus_si_analyzer.py) | Analyzes SI (`C_tot`, `t_r`, `L_crit`, `|Γ|`, `ΔV_GND`, eye %), compares protocols at `2 m`, and emits full robot harness JSON/MD specs | `uv run python scripts/comm_bus_si_analyzer.py --compare-2m` |
| [scripts/comm_bus_si_analyzer.py](./scripts/comm_bus_si_analyzer.py) | Generate complete `GaitLite-W1` & `12-DOF` inter-board comm & cable specs | `uv run python scripts/comm_bus_si_analyzer.py --robot all --out-spec-md ../../docs/COMM_BUS_AND_HARNESS_SPEC.ko.md` |
| [scripts/test_comm_bus_si_analyzer.py](./scripts/test_comm_bus_si_analyzer.py) | 8 unit tests covering `I2C`/`UART` `2 m` failures, damped `SPI`, split-term `CAN-FD`, unterminated `CAN-FD`, `RS-485`, and both robot presets | `uv run python -m unittest -v scripts/test_comm_bus_si_analyzer.py` |

## 5. Pre-Build Hardware & Bench Checklist

- [ ] Zero off-board `I2C` or `3.3 V UART` runs exceeding `0.35 m` across moving joints.
- [ ] Every remote sensor/HMI pod contains a local MCU + differential transceiver (`CAN-FD` or `RS-485`).
- [ ] `120 Ω` termination placed **only at the two physical trunk ends** (split `60.4+60.4 Ω + 4.7 nF` for CAN-FD).
- [ ] Common-mode choke (`ACM2012`) + TVS/ESD (`PESD2CAN` / `SM712`) placed immediately inside every external connector.
- [ ] Twisted-pair shield bonded `360°` to chassis/PGND at the central hub (single-point or HF capacitive ground at distal end).
- [ ] Bench oscilloscope verified at `50%–100%` PWM motor load with spring ground tip (`eye opening ≥ 60%`, `|Γ| < 0.20`).
