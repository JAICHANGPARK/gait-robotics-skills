# Wearable Gait-Robot BLE GATT Specification (`v1.37.0`)

> **Profile:** `lightweight_hip_2dof` (GaitLite-H2 (2-DOF Daily Assist Hip Wearable)) · **Base UUID:** `7a40xxxx-5b1e-4c9a-9f10-000000000001` · **Total UUIDs:** `56` · **Linter:** `OK=True`

## 1. Legacy Advertising (`<= 31 B`) & Scan Response

- **Advertising Packet:** `31 / 31 bytes`
- **Scan Response:** `20 / 31 bytes`

| AD Type | Bytes | Content |
| :--- | :---: | :--- |
| 0x01 Flags | `3` | LE General Discoverable + BR/EDR Not Supported (0x06) |
| 0x07 Complete List 128-bit UUID | `18` | 7a400001-5b1e-4c9a-9f10-000000000001 (Gait Control) |
| 0xFF Manufacturer Specific Data | `10` | AD hdr(2B) + 8B payload: CompanyID(2B, 0xFFFF test-only) + ProtoVer(1B) + Profile(0x03) + Mode(1B) + SoC%(1B) + Faults(2B) |

## 2. Standard & Custom GATT UUID Registry

| Service | Characteristic | UUID | Props | Bytes | Auth/Enc | Rate | Format |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **Generic Access (GAP)** | *(Service)* | `0x1800` | Primary | — | — | — | SIG |
| | `Device Name` | `0x2A00` | `read` | `20` | `-/-` | on_read | UTF-8 |
| | `Appearance (0x0540 Generic Sensor / Wearable)` | `0x2A01` | `read` | `2` | `-/-` | on_read | uint16_le |
| | `Peripheral Preferred Conn Params` | `0x2A04` | `read` | `8` | `-/-` | on_read | 4× uint16_le |
| **Generic Attribute (GATT)** | *(Service)* | `0x1801` | Primary | — | — | — | SIG |
| | `Service Changed` | `0x2A05` | `indicate` | `4` | `-/E` | on_ota | 2× uint16_le |
| | `Client Supported Features (Robust Caching)` | `0x2B29` | `read, write` | `1` | `-/E` | on_connect | bitfield (BT 5.1+) |
| | `Database Hash (Robust Caching)` | `0x2B2A` | `read` | `16` | `-/-` | on_connect | AES-CMAC 128-bit |
| **Device Information Service (DIS)** | *(Service)* | `0x180A` | Primary | — | — | — | SIG |
| | `Manufacturer Name` | `0x2A29` | `read` | `24` | `-/-` | on_read | UTF-8 |
| | `Model Number` | `0x2A24` | `read` | `20` | `-/-` | on_read | UTF-8 |
| | `Serial Number` | `0x2A25` | `read` | `20` | `-/E` | on_read | UTF-8 |
| | `Hardware Revision` | `0x2A27` | `read` | `12` | `-/-` | on_read | UTF-8 |
| | `Firmware Revision` | `0x2A26` | `read` | `16` | `-/-` | on_read | UTF-8 |
| | `Software Revision` | `0x2A28` | `read` | `16` | `-/-` | on_read | UTF-8 |
| | `IEEE 11073-20601 Regulatory Cert List` | `0x2A2A` | `read` | `24` | `-/-` | on_read | bytes |
| | `PnP ID` | `0x2A50` | `read` | `7` | `-/-` | on_read | uint8+3×uint16 |
| **Battery Service (BAS)** | *(Service)* | `0x180F` | Primary | — | — | — | SIG |
| | `Battery Level (%)` | `0x2A19` | `read, notify` | `1` | `-/-` | 0.2–1 Hz | uint8 (0..100) |
| | `Battery Power State` | `0x2A1A` | `read, notify` | `1` | `-/-` | on_change | bitfield |
| | `Battery Level Status` | `0x2BED` | `read, notify` | `4` | `-/-` | on_change | SIG BAS 1.1 bitfield |
| **Current Time Service (CTS — Log Timestamp Sync)** | *(Service)* | `0x1805` | Primary | — | — | — | SIG |
| | `Current Time` | `0x2A2B` | `read, write, notify` | `10` | `-/E` | on_connect | SIG Exact Time 256 |
| **User Data Service (UDS — Standard Biometrics)** | *(Service)* | `0x181C` | Primary | — | — | — | SIG |
| | `Height` | `0x2A8E` | `read, write` | `2` | `A/E` | setup | uint16 cm |
| | `Weight` | `0x2A98` | `read, write` | `2` | `A/E` | setup | uint16 0.005 kg |
| **Physical Activity Monitor Service (PAMS)** | *(Service)* | `0x183E` | Primary | — | — | — | SIG |
| | `General Activity Session Data` | `0x2B40` | `notify` | `20` | `-/E` | 1 Hz | SIG PAMS |
| **MCUmgr SMP OTA Service (Industry Standard)** | *(Service)* | `8d53dc1d-1db7-4cd3-868b-8a527460aa84` | Primary | — | — | — | Vendor |
| | `SMP Characteristic (CBOR DFU/Stats)` | `da2e7828-fbce-4e01-ae9e-261174997c48` | `write_without_response, notify` | `244` | `A/E` | ota_stream | MCUmgr CBOR (Zephyr/MCUboot) |
| **Nordic UART Service (NUS — Optional Bench Debug)** | *(Service)* | `6e400001-b5a3-f393-e0a9-e50e24dcca9e` | Primary | — | — | — | Vendor |
| | `NUS RX (Write to Robot Debug)` | `6e400002-b5a3-f393-e0a9-e50e24dcca9e` | `write, write_without_response` | `244` | `A/E` | debug_only | Disable in clinical release |
| | `NUS TX (Notify from Robot Debug)` | `6e400003-b5a3-f393-e0a9-e50e24dcca9e` | `notify` | `244` | `-/E` | debug_only | Disable in clinical release |
| **Running Speed & Cadence (RSC — Optional Interop)** | *(Service)* | `0x1814` | Primary | — | — | — | SIG |
| | `RSC Measurement` | `0x2A53` | `notify` | `10` | `-/-` | 1–2 Hz | SIG RSC |
| | `RSC Feature` | `0x2A54` | `read` | `2` | `-/-` | on_read | uint16_le |
| **Gait Control Service** | *(Service)* | `7a400001-5b1e-4c9a-9f10-000000000001` | Primary | — | — | — | Vendor |
| | `Mode_Cmd` | `7a400002-5b1e-4c9a-9f10-000000000001` | `write_with_response` | `1` | `A/E` | event | uint8 enum (0..5, standing-only) |
| | `Assist_Level_Pct` | `7a400003-5b1e-4c9a-9f10-000000000001` | `write_with_response` | `1` | `A/E` | event | uint8 clamped [0..100] |
| | `Heartbeat_Ping` | `7a400004-5b1e-4c9a-9f10-000000000001` | `write_without_response` | `8` | `A/E` | 2 Hz | 8B CRC-16 cmd frame |
| | `Session_Control` | `7a400005-5b1e-4c9a-9f10-000000000001` | `write_with_response` | `4` | `A/E` | event | start/pause/stop + flags |
| **Gait Telemetry & Kinematics Service** | *(Service)* | `7a400101-5b1e-4c9a-9f10-000000000001` | Primary | — | — | — | Vendor |
| | `Live_Telemetry_1_5Hz` | `7a400102-5b1e-4c9a-9f10-000000000001` | `notify` | `20` | `-/E` | 1–5 Hz | 20B CRC-16 frame |
| | `Safety_Fault_Event` | `7a400103-5b1e-4c9a-9f10-000000000001` | `indicate` | `8` | `-/E` | event | uint32 fault_bits + uint32 ts_ms |
| | `Bilateral_Kinematics_20Hz` | `7a400104-5b1e-4c9a-9f10-000000000001` | `notify` | `32` | `-/E` | 20 Hz | L/R hip/knee/ankle deg×10 + τ×10 + GRF |
| | `Thermal_Power_Status` | `7a400105-5b1e-4c9a-9f10-000000000001` | `notify` | `16` | `-/E` | 1 Hz | V_bus, I_bus, P_W, T_skin, T_mos, T_batt |
| **Signed Dual-Bank OTA Service** | *(Service)* | `7a400201-5b1e-4c9a-9f10-000000000001` | Primary | — | — | — | Vendor |
| | `Signed_FW_Image` | `7a400202-5b1e-4c9a-9f10-000000000001` | `write_with_response` | `244` | `A/E` | stream | ECDSA-P256 chunk (unworn+standing) |
| | `OTA_Control_Status` | `7a400203-5b1e-4c9a-9f10-000000000001` | `write_with_response, indicate` | `8` | `A/E` | event | state, pct, slot, err_code |
| **Anthropometry, Calibration & Patient Profile** | *(Service)* | `7a400301-5b1e-4c9a-9f10-000000000001` | Primary | — | — | — | Vendor |
| | `Patient_Anthropometry` | `7a400302-5b1e-4c9a-9f10-000000000001` | `read, write_with_response` | `16` | `A/E` | setup | H, m, pelvis, thigh, shank, foot, ankle (mm/100g) |
| | `Sensor_Calibration_Cmd` | `7a400303-5b1e-4c9a-9f10-000000000001` | `write_with_response, indicate` | `6` | `A/E` | setup | IMU/encoder/GRF zero-tare command |
| | `ROM_Safety_Limits` | `7a400304-5b1e-4c9a-9f10-000000000001` | `read, write_with_response` | `16` | `A/E` | setup | Clinician-locked min/max deg (cannot exceed HW stop) |
| **Clinical Session Log Service** | *(Service)* | `7a400401-5b1e-4c9a-9f10-000000000001` | Primary | — | — | — | Vendor |
| | `Session_Summary` | `7a400402-5b1e-4c9a-9f10-000000000001` | `read, notify` | `24` | `A/E` | end_session | steps, dist_m, dur_s, sym_pct, faults |
| | `Log_Record_Pull` | `7a400403-5b1e-4c9a-9f10-000000000001` | `write_with_response, notify` | `64` | `A/E` | on_pull | paged binary audit record |

## 3. 32-bit Safety Fault Bitmask

| Bit | Hex | Flag | Severity | Description |
| :---: | :---: | :--- | :---: | :--- |
| `0` | `0x0001` | `ESTOP_STO` | `CRITICAL` | Hardware E-Stop / STO loop open |
| `1` | `0x0002` | `DC_BUS_OVP` | `CRITICAL` | DC bus over-voltage (regen clamp limit) |
| `2` | `0x0004` | `DC_BUS_UVP` | `ERROR` | DC bus under-voltage brownout |
| `3` | `0x0008` | `PHASE_OCP` | `CRITICAL` | Motor phase over-current trip |
| `4` | `0x0010` | `SKIN_TEMP_GT_41C` | `CRITICAL` | IEC 60601-1 touch surface > 41.0 C |
| `5` | `0x0020` | `MOSFET_TJ_GT_115C` | `ERROR` | Inverter MOSFET junction > 115 C |
| `6` | `0x0040` | `IMU_DROPOUT` | `WARNING` | IMU SPI frame timeout / CRC error |
| `7` | `0x0080` | `GRF_DROPOUT` | `WARNING` | Foot GRF load-cell dropout |
| `8` | `0x0100` | `ROM_LIMIT_TRIP` | `ERROR` | Joint virtual ROM / HOCBF boundary hit |
| `9` | `0x0200` | `BLE_HB_TIMEOUT` | `WARNING` | Mobile app heartbeat > 1500 ms |
| `10` | `0x0400` | `BATT_LOW_SOC` | `WARNING` | Battery state-of-charge <= 15% |
| `11` | `0x0800` | `MCU_WDT_RESET` | `ERROR` | Recent hardware watchdog recovery |
