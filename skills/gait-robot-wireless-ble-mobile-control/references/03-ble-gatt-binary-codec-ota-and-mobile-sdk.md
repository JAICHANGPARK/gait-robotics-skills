# 03. BLE GATT Binary Codec, Safety Gates, OTA & Flutter Client SDK

Exact byte-level contract shared between Skill #16 (`gait-robot-wireless-ble-mobile-control`), Skill #20 (`gait-robot-esp32-nrf-firmware`), and `mobile/gait_ble_client.dart`.

## 1. Command Frame (`8` bytes, Mobile → RF → Real-Time MCU)
| Byte Offset | Field | Notes |
| :---: | :--- | :--- |
| `0..1` | `sync0, sync1` | Fixed `0xA5, 0x5A` |
| `2` | `seq` | Rolling sequence counter `0..255` |
| `3` | `mode_req` | `0=Stand, 1=Walk, 2=StairAsc, 3=StairDesc, 4=Exercise, 5=SafeHold` |
| `4` | `assist_pct` | Clamped to `[0, 100]` |
| `5` | `flags` | Reserved / heartbeat flags |
| `6..7` | `crc16_le` | `CRC-16-CCITT` (`poly=0x1021, init=0xFFFF`) over bytes `0..5` |

## 2. Telemetry Frame (`20` bytes, Real-Time MCU → RF → Mobile)
| Byte Offset | Field | Scale / Units |
| :---: | :--- | :--- |
| `0..1` | `sync0, sync1` | Fixed `0xA5, 0x5A` |
| `2..5` | `seq, mode, assist_pct, soc_pct` | `uint8` (`assist/soc` clamped `0..100`) |
| `6..7` | `hip_deg_x10` | `int16_le` (`deg × 10`) |
| `8..9` | `knee_deg_x10` | `int16_le` (`deg × 10`) |
| `10..11` | `grf_n` | `uint16_le` (`N`) |
| `12..13` | `skin_c_x2, flags` | `uint8` (`°C × 2`) |
| `14..15` | `fault_code` | `uint16_le` |
| `16..17` | `step_cnt` | `uint16_le` |
| `18..19` | `crc16_le` | `CRC-16-CCITT` over bytes `0..17` |

## 3. Hard Safety & OTA Gate Matrix
- **Standing-Only Mode Switch:** Mode transitions are ignored unless `is_standing == 1`.
- **E-Stop Override:** Active hardware E-Stop forces `assist_pct = 0` and `GAIT_MODE_SAFE_HOLD`.
- **Disconnect Fallback:** `complete_sci_12dof` enters `GAIT_MODE_SAFE_HOLD` (never drops torque to zero mid-stance); lightweight/incomplete profiles ramp assist down compliantly.
- **OTA Gate (`gait_fw_ota_gate_check`):** Returns `0` **only** when `is_standing == 1 && is_worn == 0 && estop_active == 0 && sig_verified == 1`.
