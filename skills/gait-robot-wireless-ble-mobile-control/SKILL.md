---
name: gait-robot-wireless-ble-mobile-control
description: >-
  Guides datasheet-backed BLE and Wi-Fi wireless hardware design, RF PCB layout,
  and safe smartphone mobile-app control integration for lower-limb gait
  rehabilitation robots and lightweight wearable exoskeletons. Compares Nordic
  nRF5340/nRF52840/nRF54L15 vs Espressif ESP32-S3/ESP32-C6 modules (TX peak
  current, brownout decoupling, crystal load caps, strapping pins), computes
  2.44 GHz EM physics (50-ohm CPWG/microstrip, lambda_g/20 via fences, antenna
  keepouts, Friis link budget with body & metal/CFRP enclosure loss), designs
  BLE GATT profiles, CRC-16 UART/SPI safety bridges to real-time MCUs, signed
  dual-bank OTA, and exports KiCad 9 schematics, BOMs, GATT JSON, and zero-heap
  C99 safety bridge headers. Use when adding BLE/Wi-Fi wireless connectivity,
  selecting nRF vs ESP32 chips, laying out 2.4 GHz RF PCBs, or building safe
  smartphone control for gait robots.
---

# Gait Robot Wireless BLE/Wi-Fi Hardware & Mobile App Control

Hardware, RF layout, and cybersecurity/safety bridge runbook completing the **16-skill full-stack suite** alongside [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), [gait-robot-lightweight-daily-wearable](../gait-robot-lightweight-daily-wearable/SKILL.md), and [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md).

> **Core Safety Principle (Layer Isolation):** The wireless SoC (`nRF` / `ESP32`) and smartphone app operate strictly at **Layer 2 (UX / Telemetry / Bounded Commands)**. The real-time `STM32G474` / `C2000` MCU and hardware E-Stop/STO loop **never depend on BLE/Wi-Fi uptime** to keep a patient balanced or safe.

## 1. Wireless SoC / Module Selection Matrix (Datasheet-Backed)

| SoC / Pre-Certified Module | Protocols | BLE TX Peak (`0 dBm` / Max) | Recommended Regulator | Best Gait-Robot Fit |
| :--- | :--- | :---: | :---: | :--- |
| **`nRF5340` (`NORA-B10`)** | BLE 5.3 / Thread / Zigbee | `3.2 mA` / `4.7 mA` (`+3 dBm`) | `3.3 V`, `≥ 150 mA` low-noise buck/LDO | Dual-core, ultra-low-power clinical or daily wearable BLE + secure Element |
| **`nRF52840` (`MDBT50Q`)** | BLE 5.3 / Thread / Zigbee | `4.8 mA` / `14.8 mA` (`+8 dBm`) | `3.3 V`, `≥ 150 mA` low-noise buck/LDO | Lightweight `< 3 kg` daily hip/AFO wearable, longest battery life |
| **`nRF54L15`** *(reference option)* | BLE 5.4 / 802.15.4 | Ultra-low-power next-gen | `1.8–3.3 V` low-noise buck | Next-gen compact coin/pack wearables |
| **`ESP32-C6` (`WROOM-1`)** | Wi-Fi 6 + BLE 5.3 + 802.15.4 | `130 mA` / `309 mA` (`+19 dBm`) | **`3.3 V`, `≥ 1.0 A` buck** | Cost-effective BLE + Wi-Fi cloud logs / therapist dashboard |
| **`ESP32-S3` (`WROOM-1`)** | Wi-Fi 4 + BLE 5.0 (Dual-core) | `187 mA` / `344 mA` (`+20 dBm`, Wi-Fi ~500 mA burst) | **`3.3 V`, `≥ 1.0 A` buck** | High-throughput Wi-Fi telemetry, OTA staging, voice/edge UI bridge |

## 2. Five-Step Wireless Hardware & Mobile Control Workflow

1. **Select SoC/Module & Pre-Certified RF Architecture**
   - Default to **`nRF5340`/`nRF52840`** for BLE-only ultra-low-power wearables and **`ESP32-S3`/`ESP32-C6`** when Wi-Fi dashboard/fast OTA is required. Prefer pre-certified FCC/CE RED/KC/TELEC modules unless volume justifies custom RF certification. Read [01-wireless-soc-datasheets-nrf-vs-esp32.md](./references/01-wireless-soc-datasheets-nrf-vs-esp32.md).

2. **Verify Power-Burst Decoupling, Crystals & Strapping Pins**
   - Size the `3.3 V` rail for `≥ 2×` peak TX burst (`≥ 1.0 A` buck for ESP32 vs `≥ 150 mA` for nRF), check TX burst brownout droop (`ΔV < 100 mV`), calculate crystal load caps $C_1 = C_2 = 2(C_L - C_{\text{stray}})$, and protect ESP32 strapping pins (`GPIO0/45/46`).

3. **Design `2.44 GHz` RF PCB Layout & Metallic/CFRP Enclosure Clearance**
   - Route `50 Ω` CPWG/microstrip traces, place `C-L-C` `π`-match near the antenna feed, enforce **all-layer copper-free antenna keepout**, surround the RF ground with **`λ_g/20 ≈ 3.0 mm` stitching vias**, and **require a `U.FL/IPEX` external antenna or PC/ABS radome** whenever housed inside aluminum or CFRP frames. Read [02-rf-pcb-layout-matching-and-coexistence.md](./references/02-rf-pcb-layout-matching-and-coexistence.md).

4. **Architect BLE GATT, CRC-16 Safety Bridge & Cybersecurity**
   - Define standard `0x180F`/`0x180A` + custom robot GATT services, bridge to `STM32G474`/`C2000` over framed **CRC-16 UART/SPI**, clamp assist levels (`0–100%`), allow mode switches **only while standing**, enforce **SCI non-collapse safe-hold on BLE disconnect**, require **LE Secure Connections (MITM)**, and stage **signed dual-bank A/B OTA** (`FDA 524B` / `IEC 81001-5-1`). Read [03-ble-gatt-mobile-app-protocol-and-safety-bridge.md](./references/03-ble-gatt-mobile-app-protocol-and-safety-bridge.md).

5. **Generate KiCad 9 Schematic, BOM, GATT Profile & Zero-Heap C99 Bridge**
   - Run `scripts/wireless_ble_circuit_and_app_designer.py --profile <name> --out-dir <dir>` to emit `wireless_circuit_spec.json`, `wireless_ble_module.kicad_sch`, `wireless_bom.csv`, `ble_gatt_profile.json`, and `wireless_safety_bridge.h`.

## 3. Reference Index (Progressive Disclosure)

- [references/01-wireless-soc-datasheets-nrf-vs-esp32.md](./references/01-wireless-soc-datasheets-nrf-vs-esp32.md) — `nRF5340`/`nRF52840`/`nRF54L15` vs `ESP32-S3`/`ESP32-C6` datasheet power/RF specs, pre-certified modules, crystal math, and strapping pins.
- [references/02-rf-pcb-layout-matching-and-coexistence.md](./references/02-rf-pcb-layout-matching-and-coexistence.md) — `2.44 GHz` EM physics, `50 Ω` CPWG, `π`-match, keepout rules, aluminum/CFRP enclosure shielding, Friis link budget, and BLDC EMI coexistence.
- [references/03-ble-gatt-mobile-app-protocol-and-safety-bridge.md](./references/03-ble-gatt-mobile-app-protocol-and-safety-bridge.md) — Layer-2 isolation, BLE GATT UUIDs, CRC-16 bridge protocol, standing-only interlock, SCI disconnect hold, security/OTA, and mobile app UX.

## 4. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/wireless_ble_circuit_and_app_designer.py](./scripts/wireless_ble_circuit_and_app_designer.py) | SoC selector, RF EM physics (`50 Ω`, `λ_g/20`, Friis), crystal/brownout calculator, and 5-file exporter (`.json`, `.kicad_sch`, `.csv`, `ble_gatt_profile.json`, `wireless_safety_bridge.h`) | `python3 scripts/wireless_ble_circuit_and_app_designer.py --demo` |
| [scripts/wireless_ble_circuit_and_app_designer.py](./scripts/wireless_ble_circuit_and_app_designer.py) | Export full wireless schematic & mobile-bridge package | `python3 scripts/wireless_ble_circuit_and_app_designer.py --profile complete_sci_12dof --wifi --enclosure aluminum --out-dir ./wireless_out` |
| [scripts/test_wireless_ble_designer.py](./scripts/test_wireless_ble_designer.py) | Unit tests for auto SoC selection, ESP32 burst buck sizing, aluminum/CFRP U.FL switching, RF EM math, KiCad balance & C99 safety invariants | `python3 -m unittest -v scripts/test_wireless_ble_designer.py` |

## 5. Wireless Hardware & Mobile Control Safety Checklist

- [ ] **No Real-Time Torque Over BLE/Wi-Fi:** Only bounded high-level parameters (mode, assist level, session start/stop) cross the wireless link.
- [ ] **Regulator & Brownout Margin:** `I_reg ≥ 2× I_peak_burst` (`≥ 1.0 A` buck for ESP32), `ΔV_droop < 100 mV` across TX burst.
- [ ] **RF Enclosure Clearance:** Aluminum/CFRP housings use `U.FL/IPEX` external antenna or PC/ABS radome (never trap PCB antenna inside metal/carbon).
- [ ] **All-Layer Antenna Keepout & `λ_g/20` Via Fence:** Zero copper under antenna on every layer; `≤ 3.0 mm` stitching via pitch around RF ground edge.
- [ ] **Hardened Link & Fail-Safe:** LE Secure Connections + signed A/B OTA (standing-only interlock); SCI enters safe holding stance (never collapses) on BLE disconnect.
- [ ] **Regulatory Disclaimer:** Generated RF schematics, BOMs, GATT profiles, and C99 headers are for **education, research, simulation, and prototyping**—not certified radio or medical hardware—and require formal **FCC / CE RED / KC / TELEC** and **IEC 60601-1-2 / 80601-2-78** testing before human use.
