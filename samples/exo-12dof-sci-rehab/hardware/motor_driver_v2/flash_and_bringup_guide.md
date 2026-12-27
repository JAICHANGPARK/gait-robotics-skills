# Motor-Driver IC, MCU/CPU Selection & Firmware Flashing Guide

## Recommended Stack (`complete_sci_12dof`)
| Layer | Selected Part | Key Details |
| :--- | :--- | :--- |
| **Driver IC** | **TI DRV8353RS** | Max `100.0 V` · `SPI (configurable IDRIVE, VDS_LVL, DT)` · `VQFN` |
| **Motor-Control MCU** | **STM32G474 (Cortex-M4F 170 MHz)** | HRTIM (184 ps), CORDIC, FMAC, 5x fast ADCs, FDCAN |
| **High-Level Host CPU** | **NVIDIA Jetson Orin NX (16 GB)** | `10-25 W` · Multi-cam vision + edge VLM/LLM + RL |

## Datasheet Configuration Notes
- Set IDRIVEP/N to match Qg/trise, dead-time 150-200 ns, VDS_LVL above I_peak*Rds_hot.
- Toolchain: `arm-none-eabi-gcc + CMake / STM32CubeIDE`
- Field OTA / Update: **Signed CAN-FD bootloader (or external LAN9252 EtherCAT FoE)**

## Flashing & Installation Commands
```bash
STM32_Programmer_CLI -c port=SWD -w build/motor_foc.bin 0x08000000 -v -rst
openocd -f interface/stlink.cfg -f target/stm32g4x.cfg -c "program build/motor_foc.elf verify reset exit"
probe-rs download --chip STM32G474RETx build/motor_foc.elf
```

## 6-Step Safe Bench Bring-Up Checklist
- 1. Unpowered short check: VBUS+<->PGND, PHASE U/V/W<->PGND, 3V3<->GND.
- 2. Current-limited first power-on: PSU limit 0.5-1.0 A (motor disconnected), verify rails & I_q < 150 mA.
- 3. Flash via SWD/JTAG, verify driver IC SPI fault register = 0, press E-Stop and confirm EN_GATE_HW drops LOW.
- 4. Open-loop 1-2 A d-axis align (unloaded shaft): confirm phase order, pole pairs, encoder direction & zero offset.
- 5. Closed-loop d-q current step (2 -> 5 -> 10 A): check scope ringing/ripple and tune IDRIVE + PI gains.
- 6. Thermal soak (T_skin <= 41 C, T_j <= 125 C), then lock RDP Level 2 / TI CSM debug port for FDA 524B.

> **Safety Note:** Always use a current-limited bench power supply on first power-on and verify hardware STO independently of MCU firmware before attaching load or human wearers.
