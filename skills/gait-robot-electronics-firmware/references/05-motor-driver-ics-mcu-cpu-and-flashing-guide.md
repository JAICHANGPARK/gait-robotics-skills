# 05. Commercial Motor-Driver ICs, MCU/CPU Selection & Firmware Flashing Guide

Verified datasheet analysis for **dedicated BLDC motor-driver ICs**, **real-time FOC MCUs vs. high-level robotics CPUs**, and **exact firmware flashing + safe bench bring-up procedures**.

---

## 1. Commercial Dedicated Motor-Driver IC Datasheet Matrix

| IC | Type | Max `V_M` | Peak Drive (`Src / Sink`) | Interface | Integrated CSA / Amp | Integrated Buck / LDO | Package | Best Exoskeleton Fit |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :--- | :--- |
| **`TI DRV8353RS`** | 3-Phase Smart Gate Driver | **`100 V`** | `1.0 A / 2.0 A` | **SPI** (or HW) | 3× low-side CSA (`5/10/20/40 V/V`) | Buck `6–95 V → 3.5 V` (`350 mA`) | VQFN | **Best for `48 V` Si MOSFET (`56 V` clamp)** complete-SCI & 6-DOF rehab |
| **`TI DRV8323RS`** | 3-Phase Smart Gate Driver | `60 V` | `1.0 A / 2.0 A` | **SPI** (or HW) | 3× low-side CSA (`5/10/20/40 V/V`) | Buck `4–60 V` (`600 mA`) + `3.3 V` LDO | VQFN | **`24 V` lightweight daily QDD** (insufficient headroom above `56 V` clamp on `48 V`!) |
| **`TI LMG1210`** | Half-Bridge GaN / Fast-Si Driver (×3) | **`200 V`** | **`1.5 A / 3.0 A`** | Logic PWM / IIM (`0–20 ns` DT) | External (`INA240`×3) | Internal `5 V` gate LDO | WQFN | **Flagship `EPC2302` eGaN** high-frequency (`40–100 kHz+`) hollow-shaft annular PCB |
| **`Trinamic TMC4671`** | Dedicated **Hardware FOC** Servo IC | Logic only | External gate driver req. | SPI / UART / Step-Dir | Integrated $\Delta\Sigma$ ADC front-end | Internal logic regs | QFN | Offloads `100%` of FOC math into silicon (deterministic zero-CPU-jitter loop) |
| **`ST STSPIN32G4`** | **SiP:** `STM32G431` + 3-Phase Driver | `75 V` | `1.0 A / 1.0 A` | CAN / SPI / UART / I²C | 3× rail-to-rail Op-Amp (PGA) | Buck (`200 mA`) + LDO (`150 mA`) | **`9×9 mm` VFQFPN** | **Smallest single-chip PCB footprint** for compact `24–48 V` joints (check `75 V` clamp margin!) |

### Key Datasheet Parameters to Verify Before Firmware Coding
- **Voltage Headroom:** `V_M(max) ≥ 1.25 × V_clamp` (covers inductive switching ringing and stair-descent regen spikes).
- **Gate Drive Current (`IDRIVE`):** $I_{\text{drive}} \approx Q_g / t_{\text{rise}}$. Too low → excessive switching heat; too high → `dV/dt` ringing & EMI failures (`IEC 60601-1-2`). Configure `DRV8353RS` `IDRIVEP`/`IDRIVEN` over SPI at boot!
- **Hardware Overcurrent (`VDS_LVL` / `nFAULT`):** Set `VDS_LVL` slightly above $I_{\text{peak}} \times R_{DS(\text{on,hot})}$ so a phase short trips hardware protection in `< 2 µs` before software runs.
- **Dead-Time (`DT`):** `100–300 ns` for Si MOSFET (`DRV8353RS`), `0–20 ns` for eGaN (`LMG1210`).

---

## 2. Motor-Control MCU vs. High-Level Robotics CPU Matrix

### Layer 0 — Real-Time Motor-Control MCUs (`20–80 kHz` FOC)
| MCU | Core / Clock | Key Motor-Control Peripherals | Native Bus | Recommended Use |
| :--- | :--- | :--- | :--- | :--- |
| **`STM32G474`** | Cortex-M4F `170 MHz` | **`HRTIM` (`184 ps`)**, **`CORDIC`** (sin/cos/atan2), **`FMAC`**, 5× fast ADCs | FDCAN (`CAN-FD`) + ext. `LAN9252` EtherCAT | **Best all-around open-toolchain FOC MCU** (VS Code/OpenOCD/ST-Link) |
| **`STSPIN32G4` SiP** | Cortex-M4F `170 MHz` (`G431`) | Built-in `75 V` 3-phase gate driver + `CORDIC` + 3× Op-Amps | CAN / SPI / UART | Ultra-compact daily wearable / ankle QDD |
| **`TI TMS320F280049C`** | C28x DSP + **CLA** `100 MHz` | **`ePWM`** + HRPWM + Trip-Zone + SDFM | CAN | Rugged mid-range industrial motor drive |
| **`TI TMS320F28388D`** | **Dual C28x + Dual CLA** + M4 | Dual-axis `ePWM`, **native EtherCAT ESC (`FoE`)**, Position Mgr | **Native EtherCAT** | **Flagship clinical 12-DOF EtherCAT** (dual-axis + `FoE` OTA) |
| **`STM32H723`** | Cortex-M7 `550 MHz` | High-RAM real-time coordinator / gateway | Dual FDCAN + Ethernet | Central spine/backplane coordinator |

### Layer 1 / 2 — High-Level Robotics CPUs (ROS 2 / Vision / RL / LLM)
| Host CPU | Power | Best Role |
| :--- | :---: | :--- |
| **`NVIDIA Jetson Orin Nano` (8 GB)** | `7–15 W` | Onboard RGB-D vision (`15–30 Hz`) + TensorRT RL (`50–200 Hz`) + ROS 2 |
| **`NVIDIA Jetson Orin NX` (16 GB)** | `10–25 W` | Multi-camera vision + edge VLM/LLM voice co-pilot + RL |
| **`Raspberry Pi CM5` (`RT-PREEMPT`)** | `5–10 W` | Lightweight ROS 2 high-level MPC/logging (no heavy GPU vision) |
| **`x86 Mini-PC` (`RT-PREEMPT`)** | `15–35 W` | Clinical hospital `1–4 kHz` SOEM EtherCAT master + HIL workstation |

---

## 3. Firmware Build, Flashing & Installation Guide

### 3.1 STM32G474 / STSPIN32G4 (SWD via ST-Link V2/V3)
**SWD 4-Pin Header:** `1: 3V3_VTREF`, `2: SWDIO`, `3: SWCLK`, `4: GND` (optional `5: NRST`).

```bash
# Build with arm-none-eabi-gcc + CMake
cmake -B build -DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake -DCMAKE_BUILD_TYPE=Release
cmake --build build -j

# Option A: STM32CubeProgrammer CLI
STM32_Programmer_CLI -c port=SWD -w build/motor_foc.bin 0x08000000 -v -rst

# Option B: OpenOCD (VS Code Cortex-Debug / CI friendly)
openocd -f interface/stlink.cfg -f target/stm32g4x.cfg \
  -c "program build/motor_foc.elf verify reset exit"

# Option C: probe-rs (modern fast CLI)
probe-rs download --chip STM32G474RETx build/motor_foc.elf
```

### 3.2 TI C2000 (`F280049C` / `F28388D`, JTAG via XDS110/XDS200)
```bash
# Build in Code Composer Studio (CCS) / C2000Ware MotorControl SDK, then flash via UniFlash:
dslite.sh --config=targetConfigs/TMS320F28388D.ccxml --flash --verify build/motor_foc.out
```

### 3.3 Field Updates Without Opening Enclosure
- **EtherCAT Systems:** **FoE (File over EtherCAT)** using signed binary image + dual-bank rollback bootloader.
- **CAN-FD Systems:** **Signed CAN-FD Bootloader** (ECDSA/Ed25519 signature verification per **`FDA Section 524B`**).

---

## 4. Six-Step Safe Bench Bring-Up Sequence (Never Burn a Fresh Board!)

1. **Unpowered Short Check:** Measure resistance between `VBUS+` ↔ `PGND`, `PHASE U/V/W` ↔ `PGND`, and `3V3` ↔ `GND` (confirm no shorts).
2. **Current-Limited First Power-On:** Set bench PSU to **`0.5–1.0 A` limit** (motor disconnected). Verify `3.3 V`, `5 V`, `12 V`, and `24 V` rails and quiescent current (`< 150 mA`).
3. **SWD/JTAG Flash & SPI/STO Verification:** Flash firmware, read `DRV8353` / `STSPIN32G4` status register (`0` faults), press **E-Stop** and confirm `EN_GATE_HW` drops low immediately.
4. **Open-Loop Alignment & Encoder Calibration:** Connect motor (**unloaded, shaft free!**), inject `1–2 A` `d`-axis vector to verify electrical phase order, pole pairs, and encoder zero offset / direction.
5. **Closed-Loop `d-q` Current Step:** Step `i_q` gradually (`2 A → 5 A → 10 A`), inspect current ripple and gate waveform overshoot on oscilloscope, tune `IDRIVE` & `K_p/K_i`.
6. **Thermal Soak & Production Security Lock:** Run full-load thermal soak (`T_skin ≤ 41°C`, `T_j ≤ 125°C`), then enable **RDP Level 2 / TI CSM JTAG lock** on production units (`FDA Section 524B` / `IEC 81001-5-1`).
