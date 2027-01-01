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
  KO: BLE, Wi-Fi, 무선 RF, 안테나, 모바일 앱, 전파 시뮬레이션, ESP32, nRF54/53/52, BLE GATT, Zephyr, ESP-IDF, 전파인증, KC, FCC, CE RED, TELEC, SRRC, EMC, EMI, ESD, 접지, SAR.
---

# Gait Robot Wireless BLE/Wi-Fi Hardware & Mobile App Control

Hardware, RF layout, and cybersecurity/safety bridge runbook within the **25-skill full-stack suite** alongside [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), [gait-robot-lightweight-daily-wearable](../gait-robot-lightweight-daily-wearable/SKILL.md), [gait-robot-emc-kc-certification](./SKILL.md), and [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md).

> **Core Safety Principle (Layer Isolation):** The wireless SoC (`nRF` / `ESP32`) and smartphone app operate strictly at **Layer 2 (UX / Telemetry / Bounded Commands)**. The real-time `STM32G474` / `C2000` MCU and hardware E-Stop/STO loop **never depend on BLE/Wi-Fi uptime** to keep a patient balanced or safe.

## 1. Wireless SoC / Module Selection Matrix (Datasheet-Backed · Bluetooth 6.0/6.2)

> **Bluetooth SIG Latest Spec Baseline:** **v6.0** (Sept 2024, Channel Sounding cm-level ranging) · **v6.1** (May 2025, randomized RPA privacy) · **v6.2** (Nov 2025, sub-ms `375 µs` connection intervals & hardened Channel Sounding).

| SoC / Pre-Certified Module | Protocols | BLE TX Peak (`0 dBm` / Max) | Recommended Regulator | Best Gait-Robot Fit |
| :--- | :--- | :---: | :---: | :--- |
| **`nRF54L15` (`NORA-B206` / `BL54L15`)** ⭐ | **BLE 6.0 / 6.1 / 6.2** / Channel Sounding / 802.15.4 | **`5.0 mA` / `10.0 mA` (`+8 dBm`)** | `3.0 V`, `≥ 150 mA` low-noise LDO/buck | **Primary default**: PSA L3 security, lowest power, clinical & `< 3 kg` daily wearables |
| **`ESP32-C5` (`WROOM-1-N8`)** ⭐ | **Dual-Band Wi-Fi 6 (2.4/5 GHz) + BLE 6.0** + 802.15.4 | `140 mA` / `331 mA` (`+20 dBm`, 5 GHz Wi-Fi ~`403 mA`) | **`3.3 V`, `≥ 1.0 A` buck** | **Wi-Fi 6 default**: Hospital cloud logs, fast OTA & low-congestion 5 GHz |
| **`nRF5340` (`NORA-B10`)** *(legacy opt)* | BLE 5.3 / Thread / Zigbee | `3.2 mA` / `4.7 mA` (`+3 dBm`) | `3.3 V`, `≥ 150 mA` low-noise buck/LDO | Dual-core Cortex-M33 BLE 5.3 compatibility |
| **`nRF52840` (`MDBT50Q`)** *(legacy opt)* | BLE 5.3 / Thread / Zigbee | `4.8 mA` / `14.8 mA` (`+8 dBm`) | `3.3 V`, `≥ 150 mA` low-noise buck/LDO | Mature ecosystem BLE 5.3 option |
| **`ESP32-C6` (`WROOM-1`)** *(legacy opt)* | Wi-Fi 6 (2.4 GHz) + BLE 5.3/6.0 + 802.15.4 | `130 mA` / `309 mA` (`+19 dBm`, Wi-Fi ~`382 mA`) | **`3.3 V`, `≥ 1.0 A` buck** | Cost-effective 2.4 GHz Wi-Fi 6 + BLE |
| **`ESP32-S3` (`WROOM-1`)** *(legacy opt)* | Wi-Fi 4 + BLE 5.0 (Dual-core) | `187 mA` / `344 mA` (`+20 dBm`, Wi-Fi ~`500 mA`) | **`3.3 V`, `≥ 1.0 A` buck** | Legacy high-RAM edge UI / Wi-Fi 4 bridge |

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
- [references/04-rf-certification-circuit-and-opensource-em-sim.md](./references/04-rf-certification-circuit-and-opensource-em-sim.md) — `B7_RF_CERT_TEST` (`FL_RF`, `J_SWF`, `J_DTM`, `SH_RF`, `±10 ppm` XTAL, `RP-SMA`), wearable SAR/MPE checks, and open-source EM simulation decks (`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`/`Ngspice RF`).
- Canonical BLE GATT UUID Registry & multi-platform codegen (`C99` / `Dart` / `Swift` / `Kotlin`): [docs/09-wearable-gait-robot-ble-gatt-specification.md](../../docs/09-wearable-gait-robot-ble-gatt-specification.md) & [gait-robot-esp32-nrf-firmware](./SKILL.md).

## 4. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/wireless_ble_circuit_and_app_designer.py](./scripts/wireless_ble_circuit_and_app_designer.py) | SoC selector, RF EM physics (`50 Ω`, `λ_g/20`, Friis), crystal/brownout, **modular `RP-SMA` / `SAR` backoff gates**, and 5-file exporter (incl. `FL_RF`/`J_SWF`/`J_DTM`/`SH_RF` in KiCad sch & BOM) | `uv run python scripts/wireless_ble_circuit_and_app_designer.py --demo` |
| [scripts/rf_opensource_em_sim_exporter.py](./scripts/rf_opensource_em_sim_exporter.py) | Exports 6 ready-to-run **open-source RF/EM solver decks** (`openEMS`/CSXCAD FDTD + phantom, `gerber2ems`, `AWS Palace` FEM, `Ngspice` RF LPF, `scikit-rf` `.s1p`, manifest) | `uv run python scripts/rf_opensource_em_sim_exporter.py --demo` |
| [scripts/test_wireless_ble_designer.py](./scripts/test_wireless_ble_designer.py) | 8 unit tests for auto SoC selection, ESP32 burst buck sizing, aluminum/CFRP U.FL switching, RF EM math, modular/SAR backoff gates, `B7_RF_CERT_TEST` sch/BOM & C99 safety invariants | `uv run python -m unittest -v scripts/test_wireless_ble_designer.py` |
| [scripts/test_rf_opensource_em_sim_exporter.py](./scripts/test_rf_opensource_em_sim_exporter.py) | 6 unit tests validating 7-tool catalog, `2.45/5.5 GHz` scaling, Python AST, JSON configs & Ngspice RF LPF deck | `uv run python -m unittest -v scripts/test_rf_opensource_em_sim_exporter.py` |

## 5. Wireless Hardware & Mobile Control Safety Checklist

- [ ] **No Real-Time Torque Over BLE/Wi-Fi:** Only bounded high-level parameters (mode, assist level, session start/stop) cross the wireless link.
- [ ] **Regulator & Brownout Margin:** `I_reg ≥ 2× I_peak_burst` (`≥ 1.0 A` buck for ESP32), `ΔV_droop < 100 mV` across TX burst.
- [ ] **RF Enclosure Clearance:** Aluminum/CFRP housings use `U.FL/IPEX` external antenna or PC/ABS radome (never trap PCB antenna inside metal/carbon).
- [ ] **All-Layer Antenna Keepout & `λ_g/20` Via Fence:** Zero copper under antenna on every layer; `≤ 3.0 mm` stitching via pitch around RF ground edge.
- [ ] **Hardened Link & Fail-Safe:** LE Secure Connections + signed A/B OTA (standing-only interlock); SCI enters safe holding stance (never collapses) on BLE disconnect.
- [ ] **Regulatory Disclaimer:** Generated RF schematics, BOMs, GATT profiles, and C99 headers are for **education, research, simulation, and prototyping**—not certified radio or medical hardware—and require formal **FCC / CE RED / KC / TELEC** and **IEC 60601-1-2 / 80601-2-78** testing before human use.

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-esp32-nrf-firmware`

| Script / Test | Command |
| :--- | :--- |
| [scripts/esp32_nrf_firmware_generator.py](./scripts/esp32_nrf_firmware_generator.py) | `uv run python scripts/esp32_nrf_firmware_generator.py` |
| [scripts/test_esp32_nrf_firmware.py](./scripts/test_esp32_nrf_firmware.py) | `uv run python -m unittest -v scripts/test_esp32_nrf_firmware.py` |
| [scripts/test_wearable_ble_spec.py](./scripts/test_wearable_ble_spec.py) | `uv run python -m unittest -v scripts/test_wearable_ble_spec.py` |
| [scripts/wearable_ble_spec_generator.py](./scripts/wearable_ble_spec_generator.py) | `uv run python scripts/wearable_ble_spec_generator.py` |

References: [merged-gait-robot-esp32-nrf-firmware-playbook.md](./references/merged-gait-robot-esp32-nrf-firmware-playbook.md) · [01-nrf-connect-sdk-zephyr-architecture.md](./references/01-nrf-connect-sdk-zephyr-architecture.md) · [02-esp-idf-freertos-nimble-architecture.md](./references/02-esp-idf-freertos-nimble-architecture.md) · [03-ble-gatt-binary-codec-ota-and-mobile-sdk.md](./references/03-ble-gatt-binary-codec-ota-and-mobile-sdk.md)

### Consolidated from `gait-robot-emc-kc-certification`

| Script / Test | Command |
| :--- | :--- |
| [scripts/emc_kc_and_grounding_analyzer.py](./scripts/emc_kc_and_grounding_analyzer.py) | `uv run python scripts/emc_kc_and_grounding_analyzer.py` |
| [scripts/test_emc_kc_and_grounding_analyzer.py](./scripts/test_emc_kc_and_grounding_analyzer.py) | `uv run python -m unittest -v scripts/test_emc_kc_and_grounding_analyzer.py` |

References: [merged-gait-robot-emc-kc-certification-playbook.md](./references/merged-gait-robot-emc-kc-certification-playbook.md) · [01-global-emc-kc-fcc-ce-grounding-guide.md](./references/01-global-emc-kc-fcc-ce-grounding-guide.md) · [02-rf-radio-certification-hardware-sar-and-modular.md](./references/02-rf-radio-certification-hardware-sar-and-modular.md)
