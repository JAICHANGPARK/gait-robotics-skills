---
name: gait-robot-esp32-nrf-firmware
description: >-
  Generates production-structured embedded firmware software projects for Nordic
  nRF (nRF54L15, nRF5340, nRF52840 — nRF Connect SDK / Zephyr RTOS + MCUboot)
  and Espressif ESP32 (ESP32-C5, ESP32-C6, ESP32-S3 — ESP-IDF v5.x + FreeRTOS +
  NimBLE) wireless SoCs in lower-limb gait rehabilitation and lightweight daily
  assist robots. Computes dual-bank A/B OTA flash/RAM/BLE link budgets, enforces
  Layer-2 isolation (no raw torque over RF), emits wire-exact GATT servers
  matching Skill #16 UUIDs & CRC-16-CCITT framing, strict zero-heap ISO C99
  protocol/safety/OTA headers, LE Secure Connections (MITM), SCI safe-hold vs
  compliant ramp-down disconnect fallback, Flutter BLE client SDKs, and
  west/idf.py build & flashing guides. Use whenever developing ESP32 or nRF
  firmware, Zephyr/ESP-IDF GATT servers, MCUboot/OTA rollback, or mobile BLE
  client code for gait exoskeletons.
  KO: ESP32, nRF54/53/52, BLE GATT, 웨어러블 펌웨어.
---

# Gait Robot ESP32 & Nordic nRF Firmware Development

Embedded wireless **software & firmware development** runbook pairing directly with [gait-robot-wireless-ble-mobile-control](../gait-robot-wireless-ble-mobile-control/SKILL.md) (RF PCB hardware & link budget), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md) (real-time `STM32G474`/`C2000` FOC MCU), and [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md) (`FDA 524B` / `IEC 81001-5-1`).

> **Strict Layer-2 Isolation:** `nRF`/`ESP32` firmware manages BLE/Wi-Fi UX, telemetry, signed OTA, and bounded high-level commands (`Stand`/`Walk`/`Stair`/`Assist 0–100%`). It **never** sends raw motor torque or bypasses hardware E-Stop/STO.

## 1. Supported Wireless Firmware Targets

| Target | Family / SDK | Protocols | Flash / RAM | Security / Bootloader |
| :--- | :--- | :--- | :---: | :--- |
| **`nrf54l15`** ⭐ | **nRF Connect SDK (Zephyr RTOS)** | **BLE 6.0 / 6.1 / 6.2**, CS, 802.15.4 | `1536 / 256 KB` | PSA Level 3 + MCUboot A/B |
| **`nrf5340`** | nRF Connect SDK (Zephyr RTOS) | BLE 5.3, Thread, Zigbee | `1024 / 512 KB` | TrustZone / CC312 + MCUboot A/B |
| **`nrf52840`** | nRF Connect SDK (Zephyr RTOS) | BLE 5.3, Thread, Zigbee | `1024 / 256 KB` | CC310 + MCUboot A/B |
| **`esp32_c5`** ⭐ | **ESP-IDF v5.x (FreeRTOS + NimBLE)** | **Dual-Band Wi-Fi 6**, BLE 6.0 | `8192 / 384 KB` | Secure Boot v2 + `ota_0`/`ota_1` |
| **`esp32_c6`** | ESP-IDF v5.x (FreeRTOS + NimBLE) | Wi-Fi 6 (2.4 GHz), BLE 5.3 | `8192 / 512 KB` | Secure Boot v2 + `ota_0`/`ota_1` |
| **`esp32_s3`** | ESP-IDF v5.x (FreeRTOS + NimBLE) | Wi-Fi 4, BLE 5.0 | `8192 / 512 KB` | Secure Boot v2 + `ota_0`/`ota_1` |

## 2. Five-Step Firmware Workflow

1. **Select Target & Compute Dual-Bank OTA / RAM / BLE Budget** — Verify `2 × app_slot + bootloader/nvs <= flash`, `used_ram <= 75%`, `supervision_timeout >= 4 × conn_interval × (1 + latency)`, and `MTU ∈ [23, 517]`.
2. **Generate Wire-Compatible GATT Server & Zero-Heap C99 Codec** — Reuses Skill #16 UUIDs (`7a400001-...`, `7a400101-...`, `7a400201-...`), `0xA5 0x5A` sync bytes, and `CRC-16-CCITT` (`poly=0x1021, init=0xFFFF`).
3. **Configure Hardened Security & Watchdog Rollback** — Enforce `LE Secure Connections` with MITM (`Just Works` forbidden), WDT feed tasks, and confirm images only after self-test (`boot_write_img_confirmed()` / `esp_ota_mark_app_valid_cancel_rollback()`).
4. **Enforce Disconnect Fallback & OTA Safety Gate** — `complete_sci_12dof` holds safe stance (`GAIT_MODE_SAFE_HOLD`) on BLE drop; lightweight/incomplete ramps down compliantly. OTA requires **`is_standing && !is_worn && !estop && sig_ok`**.
5. **Pair with Flutter BLE Client SDK & Bench Bring-Up** — Use generated `mobile/gait_ble_client.dart` (`flutter_blue_plus`) and follow the 6-step bring-up checklist in `FIRMWARE_BUILD_AND_FLASH.md`.

## 3. Quick Start CLI

```bash
# Nordic nRF54L15 (Zephyr / NCS + MCUboot)
uv run python skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py \
  --target nrf54l15 --profile complete_sci_12dof --out-dir ./fw_nrf54l15

# Espressif ESP32-C5 (ESP-IDF v5.x + NimBLE + FreeRTOS)
uv run python skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py \
  --target esp32_c5 --profile complete_sci_12dof --out-dir ./fw_esp32c5

# Emit both scaffolds + common C99 protocol + Flutter Dart client
uv run python skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py \
  --target nrf54l15 --emit-both --out-dir ./fw_both
```

## 4. Reference Index

- [references/01-nrf-connect-sdk-zephyr-architecture.md](./references/01-nrf-connect-sdk-zephyr-architecture.md) — Zephyr RTOS threads, `BT_GATT_SERVICE_DEFINE`, MCUboot A/B rollback, `CONFIG_BT_SMP_ENFORCE_MITM`, `west build/flash`.
- [references/02-esp-idf-freertos-nimble-architecture.md](./references/02-esp-idf-freertos-nimble-architecture.md) — ESP-IDF v5.x FreeRTOS task layout, NimBLE vs Bluedroid, `partitions_ota.csv`, Task WDT, `idf.py`.
- [references/03-ble-gatt-binary-codec-ota-and-mobile-sdk.md](./references/03-ble-gatt-binary-codec-ota-and-mobile-sdk.md) — Exact 8-byte command & 20-byte telemetry binary codec, `CRC-16-CCITT`, OTA gate matrix, Flutter `gait_ble_client.dart`.

## 5. Executable Scripts & Live C99 Verification

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/esp32_nrf_firmware_generator.py](./scripts/esp32_nrf_firmware_generator.py) | Flash/RAM/BLE budget validator + multi-file Zephyr/NCS, ESP-IDF/NimBLE, C99 header & Flutter Dart SDK generator | `uv run python scripts/esp32_nrf_firmware_generator.py --target nrf54l15 --out-dir ./fw_out` |
| [scripts/wearable_ble_spec_generator.py](./scripts/wearable_ble_spec_generator.py) | Canonical wearable BLE GATT spec & UUID linter (`41` UUIDs, `31 B` adv, `12`-bit fault mask) → **6-file export (`MD`, `JSON`, `C99 .h`, `Dart`, `Swift`, `Kotlin`)** | `uv run python scripts/wearable_ble_spec_generator.py --profile complete_sci_12dof --out-dir ./ble_spec_out` |
| [scripts/test_esp32_nrf_firmware.py](./scripts/test_esp32_nrf_firmware.py) | 10 unit tests incl. live **`-std=c99 -Wall -Wextra -Werror`** compile & execution of `CRC-16`, round-trip codec, clamping, OTA gate & SCI disconnect hold | `uv run python -m unittest -v scripts/test_esp32_nrf_firmware.py` |
| [scripts/test_wearable_ble_spec.py](./scripts/test_wearable_ble_spec.py) | 8 unit tests: linter, `<= 31 B` adv, Skill #16/#20 parity, auth/enc enforcement, C99/Dart/Swift/Kotlin codegen | `uv run python -m unittest -v scripts/test_wearable_ble_spec.py` |

- Canonical specification table: [docs/09-wearable-gait-robot-ble-gatt-specification.md](../../docs/09-wearable-gait-robot-ble-gatt-specification.md)

## 6. Safety & Regulatory Disclaimer

Generated firmware scaffolds are for **prototyping, architecture validation, and education**. Certified commercial/clinical deployment requires formal **FCC / CE RED / KC / TELEC** radio testing, **IEC 60601-1-2** EMC immunity, and **FDA 524B / IEC 81001-5-1** cybersecurity/SBOM compliance.
