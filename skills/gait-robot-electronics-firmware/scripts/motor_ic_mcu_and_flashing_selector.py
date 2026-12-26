#!/usr/bin/env python3
"""Commercial motor-driver IC datasheet analyzer, MCU/CPU selector & flashing guide.

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DRIVER_ICS: dict[str, dict[str, Any]] = {
    "ti_drv8353rs": {
        "name": "TI DRV8353RS",
        "type": "3-Phase Smart Gate Driver",
        "v_max_v": 100.0,
        "i_source_a": 1.0,
        "i_sink_a": 2.0,
        "supports_gan": False,
        "has_integrated_csa": True,
        "interface": "SPI (configurable IDRIVE, VDS_LVL, DT)",
        "package": "VQFN",
        "spi_init_notes": "Set IDRIVEP/N to match Qg/trise, dead-time 150-200 ns, VDS_LVL above I_peak*Rds_hot.",
    },
    "ti_drv8323rs": {
        "name": "TI DRV8323RS",
        "type": "3-Phase Smart Gate Driver",
        "v_max_v": 60.0,
        "i_source_a": 1.0,
        "i_sink_a": 2.0,
        "supports_gan": False,
        "has_integrated_csa": True,
        "interface": "SPI",
        "package": "VQFN",
        "spi_init_notes": "Best for 24 V daily QDD; insufficient margin for 48 V / 56 V clamp regen spikes.",
    },
    "ti_lmg1210_gan": {
        "name": "TI LMG1210 (x3 Half-Bridge)",
        "type": "200 V GaN / High-Speed Si Half-Bridge Driver",
        "v_max_v": 200.0,
        "i_source_a": 1.5,
        "i_sink_a": 3.0,
        "supports_gan": True,
        "has_integrated_csa": False,
        "interface": "Logic PWM / IIM (0-20 ns dead-time)",
        "package": "WQFN",
        "spi_init_notes": "External INA240x3 CSAs required; tune dead-time resistor to 15-20 ns for EPC2302 eGaN.",
    },
    "trinamic_tmc4671": {
        "name": "Trinamic TMC4671",
        "type": "Dedicated Hardware FOC Servo Controller IC",
        "v_max_v": 0.0,  # Logic-level controller; requires external power driver stage
        "i_source_a": 0.0,
        "i_sink_a": 0.0,
        "supports_gan": True,
        "has_integrated_csa": True,
        "interface": "SPI / UART / Step-Dir",
        "package": "QFN",
        "spi_init_notes": "Logic-only silicon FOC; pair with DRV8353RS or LMG1210 power stage.",
    },
    "st_stspin32g4": {
        "name": "ST STSPIN32G4 (SiP)",
        "type": "System-in-Package (STM32G431 + 3-Phase Driver)",
        "v_max_v": 75.0,
        "i_source_a": 1.0,
        "i_sink_a": 1.0,
        "supports_gan": False,
        "has_integrated_csa": True,
        "interface": "CAN / SPI / UART / I2C",
        "package": "9x9 mm VFQFPN",
        "spi_init_notes": "Ultra-compact single-chip joint PCB; verify peak regen clamp stays well below 75 V.",
    },
}

MOTOR_MCUS: dict[str, dict[str, Any]] = {
    "stm32g474": {
        "name": "STM32G474 (Cortex-M4F 170 MHz)",
        "peripherals": "HRTIM (184 ps), CORDIC, FMAC, 5x fast ADCs, FDCAN",
        "native_ethercat": False,
        "toolchain": "arm-none-eabi-gcc + CMake / STM32CubeIDE",
        "flash_commands": [
            "STM32_Programmer_CLI -c port=SWD -w build/motor_foc.bin 0x08000000 -v -rst",
            'openocd -f interface/stlink.cfg -f target/stm32g4x.cfg -c "program build/motor_foc.elf verify reset exit"',
            "probe-rs download --chip STM32G474RETx build/motor_foc.elf",
        ],
        "field_ota": "Signed CAN-FD bootloader (or external LAN9252 EtherCAT FoE)",
    },
    "stspin32g4_sip": {
        "name": "STSPIN32G4 integrated STM32G431 (170 MHz)",
        "peripherals": "Built-in 75 V 3-ph gate driver, CORDIC, 3x PGA Op-Amps",
        "native_ethercat": False,
        "toolchain": "arm-none-eabi-gcc + STM32Cube MCSDK",
        "flash_commands": [
            "STM32_Programmer_CLI -c port=SWD -w build/stspin_foc.bin 0x08000000 -v -rst",
            'openocd -f interface/stlink.cfg -f target/stm32g4x.cfg -c "program build/stspin_foc.elf verify reset exit"',
        ],
        "field_ota": "Signed CAN-FD bootloader",
    },
    "ti_f280049c": {
        "name": "TI C2000 TMS320F280049C (C28x + CLA 100 MHz)",
        "peripherals": "ePWM + HRPWM, Trip-Zone, CLA coprocessor, SDFM, CAN",
        "native_ethercat": False,
        "toolchain": "TI Code Composer Studio (CCS) + C2000Ware MotorControl SDK",
        "flash_commands": [
            "dslite.sh --config=targetConfigs/TMS320F280049C.ccxml --flash --verify build/motor_foc.out",
        ],
        "field_ota": "Signed CAN bootloader + TI CSM JTAG lock",
    },
    "ti_f28388d_ethercat": {
        "name": "TI C2000 TMS320F28388D (Dual C28x + Dual CLA + M4)",
        "peripherals": "Dual-axis ePWM, native EtherCAT ESC (FoE), Position Manager",
        "native_ethercat": True,
        "toolchain": "TI Code Composer Studio (CCS) + C2000Ware MotorControl SDK",
        "flash_commands": [
            "dslite.sh --config=targetConfigs/TMS320F28388D.ccxml --flash --verify build/motor_foc.out",
        ],
        "field_ota": "Native EtherCAT FoE (File over EtherCAT) with signed image",
    },
}

HOST_CPUS: dict[str, dict[str, Any]] = {
    "jetson_orin_nano": {"name": "NVIDIA Jetson Orin Nano (8 GB)", "power_w": "7-15 W", "role": "RGB-D vision + TensorRT RL + ROS 2"},
    "jetson_orin_nx": {"name": "NVIDIA Jetson Orin NX (16 GB)", "power_w": "10-25 W", "role": "Multi-cam vision + edge VLM/LLM + RL"},
    "rpi_cm5_rtpreempt": {"name": "Raspberry Pi CM5 (RT-PREEMPT)", "power_w": "5-10 W", "role": "Lightweight ROS 2 MPC & telemetry"},
    "x86_rtpreempt_ethercat": {"name": "x86 Mini-PC (RT-PREEMPT)", "power_w": "15-35 W", "role": "Clinical 1-4 kHz SOEM EtherCAT master"},
    "none_mcu_only": {"name": "None (MCU-only standalone)", "power_w": "< 1 W", "role": "Ultra-light < 3 kg wearable with BLE"},
}

SAFE_BRINGUP_STEPS = [
    "1. Unpowered short check: VBUS+<->PGND, PHASE U/V/W<->PGND, 3V3<->GND.",
    "2. Current-limited first power-on: PSU limit 0.5-1.0 A (motor disconnected), verify rails & I_q < 150 mA.",
    "3. Flash via SWD/JTAG, verify driver IC SPI fault register = 0, press E-Stop and confirm EN_GATE_HW drops LOW.",
    "4. Open-loop 1-2 A d-axis align (unloaded shaft): confirm phase order, pole pairs, encoder direction & zero offset.",
    "5. Closed-loop d-q current step (2 -> 5 -> 10 A): check scope ringing/ripple and tune IDRIVE + PI gains.",
    "6. Thermal soak (T_skin <= 41 C, T_j <= 125 C), then lock RDP Level 2 / TI CSM debug port for FDA 524B.",
]


def analyze_driver_ic_datasheet(
    ic_key: str,
    v_clamp_v: float,
    q_g_nc: float = 48.0,
    t_rise_target_ns: float = 50.0,
    use_gan: bool = False,
) -> dict[str, Any]:
    """Check driver IC voltage headroom, gate-drive current & GaN compatibility."""
    if ic_key not in DRIVER_ICS:
        raise ValueError(f"Unknown IC '{ic_key}'. Choose from {sorted(DRIVER_ICS)}")
    ic = DRIVER_ICS[ic_key]
    if ic_key == "trinamic_tmc4671":
        return {
            "ic_key": ic_key,
            "name": ic["name"],
            "compatible": True,
            "note": "Logic-only hardware FOC controller; pair with external DRV8353RS or LMG1210 power stage.",
        }
    v_req = 1.25 * v_clamp_v
    voltage_ok = ic["v_max_v"] >= v_req
    i_drive_req_a = q_g_nc / max(t_rise_target_ns, 1.0)
    drive_ok = ic["i_source_a"] >= i_drive_req_a
    gan_ok = (not use_gan) or ic["supports_gan"]
    return {
        "ic_key": ic_key,
        "name": ic["name"],
        "v_max_v": ic["v_max_v"],
        "v_required_1_25x_clamp_v": round(v_req, 1),
        "voltage_ok": voltage_ok,
        "i_drive_req_a": round(i_drive_req_a, 2),
        "i_source_a": ic["i_source_a"],
        "drive_ok": drive_ok,
        "gan_ok": gan_ok,
        "has_integrated_csa": ic["has_integrated_csa"],
        "compatible": (voltage_ok and drive_ok and gan_ok),
        "spi_init_notes": ic["spi_init_notes"],
    }


def select_motor_compute_and_flash_plan(
    profile: str = "complete_sci_12dof",
    v_bus_v: float = 48.0,
    v_clamp_v: float = 56.0,
    use_gan: bool = False,
    bus: str = "ethercat",
    has_vision_rl: bool = True,
    prefer_native_ethercat: bool = False,
) -> dict[str, Any]:
    """Select optimal driver IC, motor-control MCU, host CPU & flashing/bring-up plan."""
    if use_gan:
        ic_key = "ti_lmg1210_gan"
        q_g, t_rise = 18.0, 15.0
    elif v_clamp_v <= 45.0:
        ic_key = "ti_drv8323rs"
        q_g, t_rise = 35.0, 50.0
    else:
        ic_key = "ti_drv8353rs"
        q_g, t_rise = 48.0, 60.0

    if prefer_native_ethercat and bus == "ethercat":
        mcu_key = "ti_f28388d_ethercat"
    elif profile == "lightweight_hip_qdd" and not use_gan and v_clamp_v <= 55.0:
        mcu_key = "stspin32g4_sip"
        ic_key = "st_stspin32g4"
    else:
        mcu_key = "stm32g474"

    if has_vision_rl:
        cpu_key = "jetson_orin_nx" if profile == "complete_sci_12dof" else "jetson_orin_nano"
    elif profile == "lightweight_hip_qdd":
        cpu_key = "none_mcu_only"
    else:
        cpu_key = "rpi_cm5_rtpreempt"

    ic_check = analyze_driver_ic_datasheet(ic_key, v_clamp_v, q_g_nc=q_g, t_rise_target_ns=t_rise, use_gan=use_gan)
    mcu = MOTOR_MCUS[mcu_key]
    cpu = HOST_CPUS[cpu_key]

    return {
        "schema": "motor_ic_mcu_cpu_flash_plan_v1",
        "inputs": {
            "profile": profile,
            "v_bus_v": v_bus_v,
            "v_clamp_v": v_clamp_v,
            "use_gan": use_gan,
            "bus": bus,
            "has_vision_rl": has_vision_rl,
            "prefer_native_ethercat": prefer_native_ethercat,
        },
        "recommended_driver_ic": {"key": ic_key, **DRIVER_ICS[ic_key], "datasheet_check": ic_check},
        "recommended_motor_mcu": {"key": mcu_key, **mcu},
        "recommended_host_cpu": {"key": cpu_key, **cpu},
        "safe_bringup_steps": SAFE_BRINGUP_STEPS,
    }


def export_flash_and_bringup_scripts(out_dir: str | Path, plan: dict[str, Any]) -> list[str]:
    """Export JSON selection report and Markdown firmware flashing & bring-up guide."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jp = out / "mcu_ic_selection_report.json"
    jp.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ic = plan["recommended_driver_ic"]
    mcu = plan["recommended_motor_mcu"]
    cpu = plan["recommended_host_cpu"]
    cmds = "\n".join(mcu["flash_commands"])
    steps = "\n".join(f"- {s}" for s in plan["safe_bringup_steps"])
    md = f"""# Motor-Driver IC, MCU/CPU Selection & Firmware Flashing Guide

## Recommended Stack (`{plan['inputs']['profile']}`)
| Layer | Selected Part | Key Details |
| :--- | :--- | :--- |
| **Driver IC** | **{ic['name']}** | Max `{ic['v_max_v']} V` · `{ic['interface']}` · `{ic['package']}` |
| **Motor-Control MCU** | **{mcu['name']}** | {mcu['peripherals']} |
| **High-Level Host CPU** | **{cpu['name']}** | `{cpu['power_w']}` · {cpu['role']} |

## Datasheet Configuration Notes
- {ic['spi_init_notes']}
- Toolchain: `{mcu['toolchain']}`
- Field OTA / Update: **{mcu['field_ota']}**

## Flashing & Installation Commands
```bash
{cmds}
```

## 6-Step Safe Bench Bring-Up Checklist
{steps}

> **Safety Note:** Always use a current-limited bench power supply on first power-on and verify hardware STO independently of MCU firmware before attaching load or human wearers.
"""
    mp = out / "flash_and_bringup_guide.md"
    mp.write_text(md, encoding="utf-8")
    return [str(jp), str(mp)]


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analyze motor-driver ICs, select MCU/CPU, and emit flashing guide.")
    p.add_argument("--profile", choices=("lightweight_hip_qdd", "clinical_6dof_incomplete", "complete_sci_12dof"), default="complete_sci_12dof")
    p.add_argument("--v-bus", type=float, default=48.0)
    p.add_argument("--v-clamp", type=float, default=56.0)
    p.add_argument("--use-gan", action="store_true")
    p.add_argument("--bus", choices=("can_fd", "ethercat"), default="ethercat")
    p.add_argument("--has-vision-rl", action="store_true")
    p.add_argument("--prefer-native-ethercat", action="store_true")
    p.add_argument("--out-dir", default="")
    p.add_argument("--demo", action="store_true")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        res = {
            "sci_12dof_stm32_drv8353": select_motor_compute_and_flash_plan("complete_sci_12dof", 48.0, 56.0, False, "ethercat", True, False),
            "sci_12dof_c2000_gan": select_motor_compute_and_flash_plan("complete_sci_12dof", 48.0, 56.0, True, "ethercat", True, True),
            "lightweight_hip_24v": select_motor_compute_and_flash_plan("lightweight_hip_qdd", 24.0, 28.0, False, "can_fd", False, False),
        }
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return

    plan = select_motor_compute_and_flash_plan(
        profile=args.profile,
        v_bus_v=args.v_bus,
        v_clamp_v=args.v_clamp,
        use_gan=args.use_gan,
        bus=args.bus,
        has_vision_rl=args.has_vision_rl,
        prefer_native_ethercat=args.prefer_native_ethercat,
    )
    if args.out_dir:
        files = export_flash_and_bringup_scripts(args.out_dir, plan)
        print(json.dumps({"exported_files": files, "driver_ic": plan["recommended_driver_ic"]["key"], "mcu": plan["recommended_motor_mcu"]["key"], "cpu": plan["recommended_host_cpu"]["key"]}, indent=2))
    else:
        print(json.dumps(plan, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
