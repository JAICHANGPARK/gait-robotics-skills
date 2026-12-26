# 02. Espressif ESP-IDF v5.x + FreeRTOS + NimBLE Architecture

Target SoCs: **`ESP32-C5`** (default Wi-Fi 6 + BLE 6.0), **`ESP32-C6`** (Wi-Fi 6 2.4 GHz + BLE 5.3), **`ESP32-S3`** (Wi-Fi 4 + BLE 5.0).

## 1. Why NimBLE over Bluedroid
- **NimBLE** uses roughly half the RAM/flash of Bluedroid, simplifies static memory tuning, and integrates cleanly with `CONFIG_BT_NIMBLE_SM_SC=y` (LE Secure Connections) and `BLE_GATT_CHR_F_WRITE_ENC | BLE_GATT_CHR_F_WRITE_AUTHEN`.
- Keep Wi-Fi 6 TX bursts isolated from real-time tasks and verify `3.3 V ≥ 1.0 A` buck headroom (see Skill #16).

## 2. Dual-Bank OTA Partition Table (`partitions_ota.csv`)
| Partition | Type / SubType | Offset | Size |
| :--- | :--- | :--- | :--- |
| `nvs` | `data / nvs` | `0x9000` | `24 KB` |
| `otadata` | `data / ota` | `0xF000` | `8 KB` |
| `phy_init` | `data / phy` | `0x11000` | `4 KB` |
| `ota_0` | `app / ota_0` | `0x20000` | `1920 KB` (`2048 KB` on S3) |
| `ota_1` | `app / ota_1` | auto | `1920 KB` (`2048 KB` on S3) |

- Enable `CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y` and call `esp_ota_mark_app_valid_cancel_rollback()` only after self-tests pass.
- Enable `CONFIG_ESP_TASK_WDT_EN=y` (`CONFIG_ESP_TASK_WDT_TIMEOUT_S=2`).

## 3. Build, Flash & Monitor Commands
```bash
idf.py set-target esp32c5
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```
