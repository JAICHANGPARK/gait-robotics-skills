# 09. 웨어러블 보행로봇 BLE GATT 프로파일 명세서 & UUID 레지스트리 (`v1.37.0`)

> **적용 대상:** 완전마비(`complete_sci_12dof`), 불완전마비(`incomplete_qdd_6dof`), 초경량 일상 보행보조(`lightweight_hip_2dof`)  
> **호환 하드웨어/펌웨어:** Nordic `nRF54L15` / `nRF5340` / `nRF52840` (**Zephyr/NCS**) · Espressif `ESP32-C5` / `C6` / `S3` (**ESP-IDF v5.x + NimBLE**)  
> **단일 생성기:** [`skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py) → `MD` / `JSON` / `C99 .h` / `Dart` / `Swift` / `Kotlin` 동시 출력  
> **벤더 Base UUID:** `7a40xxxx-5b1e-4c9a-9f10-000000000001` *(Skill #16 · Skill #20과 100% 하위 호환)*

---

## 0. 공용 표준(Bluetooth SIG & 산업계 디팩토) vs 커스텀 UUID 채택 가이드

> **중요:** `7a40xxxx-...`는 본 저장소가 정의한 커스텀 UUID입니다. **표준화·타사 앱/도구 호환·인증 효율**을 위해 아래 공용 UUID를 우선 재사용하고, 외골격 고유 제어/안전 기능에만 커스텀 UUID를 사용하세요.

| 구분 | 공용 서비스 / 표준 | UUID | 역할 및 채택 권장 |
| :--- | :--- | :--- | :--- |
| **Bluetooth SIG** | **GAP / GATT Robust Caching** | `0x1800` / `0x1801` (`0x2B29`, `0x2B2A`) | 기기 식별 + **OTA 후 iOS/Android 오래된 GATT 캐시 방지** |
| **Bluetooth SIG** | **DIS / BAS (v1.1)** | `0x180A` / `0x180F` (`0x2A19`, `0x2A1A`, `0x2BED`) | 펌웨어/하드웨어 버전, 배터리 잔량·상태 |
| **Bluetooth SIG** | **Current Time Service (CTS)** | `0x1805` (`0x2A2B`) | 임상 세션 로그 타임스탬프 동기화 |
| **Bluetooth SIG** | **User Data Service (UDS)** | `0x181C` (`0x2A8E` 신장, `0x2A98` 체중) | 표준 신체 정보 연동 |
| **Bluetooth SIG** | **Physical Activity Monitor (PAMS)** | `0x183E` (`0x2B40`) | 웨어러블 활동량·세션 표준 |
| **Bluetooth SIG** | **RSC / FTMS** *(선택)* | `0x1814` / `0x1826` | 보행 케이던스·속도·트레드밀 장비 연동 |
| **산업계 디팩토** | **MCUmgr SMP (Zephyr/MCUboot)** | `8D53DC1D-1DB7-4CD3-868B-8A527460AA84` (`DA2E7828-...`) | **권장 OTA 표준** — `nRF Connect Device Manager` 앱 즉시 호환 *(구형 Nordic DFU `0xFE59` 대체)* |
| **산업계 디팩토** | **Nordic UART Service (NUS)** | `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` (`6E400002`/`0003`) | 벤치 디버그/로그 콘솔 *(양산·임상 릴리즈에서는 비활성화 권장)* |

> **상용 출시 주의 (`0xFFFF`):** Advertising `0xFF` Manufacturer Data의 Company ID `0xFFFF`는 **Bluetooth SIG 내부 테스트 전용**입니다. 상용 제품 출하 전 반드시 정식 등록된 16비트 Company ID를 발급받아 교체하세요.

---

## 1. 표준 Bluetooth SIG & 산업계 디팩토 서비스 (`16-bit` / `128-bit`)

| 서비스 | UUID | 주요 특성 (UUID) | 권한 / 용도 |
| :--- | :---: | :--- | :--- |
| **GAP** | `0x1800` | Device Name (`0x2A00`), Appearance (`0x2A01` = `0x0540`), PPCP (`0x2A04`) | `Read` — 기기 식별 및 연결 파라미터 |
| **GATT** | `0x1801` | Service Changed (`0x2A05`), Client Supported Features (`0x2B29`), Database Hash (`0x2B2A`) | `Indicate/Read/Write` — BT 5.1+ Robust Caching |
| **DIS** | `0x180A` | Mfg (`0x2A29`), Model (`0x2A24`), Serial (`0x2A25`, Enc), HW (`0x2A27`), FW (`0x2A26`), SW (`0x2A28`), IEEE 11073 (`0x2A2A`), PnP (`0x2A50`) | `Read` — 펌웨어/하드웨어 추적성 & SBOM 연계 |
| **BAS** | `0x180F` | Battery Level (`0x2A19`), Battery Power State (`0x2A1A`), Battery Level Status (`0x2BED`) | `Read, Notify` (`0.2–1 Hz`, `0–100%`) |
| **CTS** | `0x1805` | Current Time (`0x2A2B`) | `Read, Write, Notify` — 임상 로그 시각 동기화 |
| **UDS** | `0x181C` | Height (`0x2A8E`), Weight (`0x2A98`) | `Auth+Enc` — 표준 신장/체중 연동 |
| **PAMS** | `0x183E` | General Activity Session Data (`0x2B40`) | `Notify (Enc)` — 활동 세션 표준 |
| **RSC** *(선택)* | `0x1814` | RSC Measurement (`0x2A53`), RSC Feature (`0x2A54`) | `Notify/Read` — 일반 케이던스/속도 연동 |
| **MCUmgr SMP** | `8d53dc1d-...` | SMP Characteristic (`da2e7828-...`) | `Auth+Enc` — Zephyr/MCUboot 표준 CBOR OTA |
| **NUS** *(디버그)* | `6e400001-...` | RX (`6e400002-...`), TX (`6e400003-...`) | `Auth+Enc` — 벤치 진단용 (임상 릴리즈 비활성화) |

---

## 2. 커스텀 웨어러블 보행로봇 GATT 서비스 (`128-bit UUID`, 5 서비스 · 15 특성)

| 서비스 | 특성 | UUID | Props | Bytes | 보안 | 주기 / 페이로드 요약 |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Gait Control** | *(Service)* | `7a400001-5b1e-4c9a-9f10-000000000001` | Primary | — | — | 원격 명령 (**원시 토크 지령 절대 금지**) |
| | `Mode_Cmd` | `7a400002-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp` | `1` | **Auth+Enc** | `0=Stand..5=SafeHold` (**기립 정지 상태 인터록**) |
| | `Assist_Level_Pct` | `7a400003-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp` | `1` | **Auth+Enc** | 보조 강도 `[0..100%]` 강제 클램핑 |
| | `Heartbeat_Ping` | `7a400004-5b1e-4c9a-9f10-000000000001` | `Write w/o Resp` | `8` | **Auth+Enc** | `2 Hz`, `0xA5 0x5A` + `CRC-16-CCITT` (`1500 ms` 타임아웃) |
| | `Session_Control` | `7a400005-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp` | `4` | **Auth+Enc** | 시작/일시정지/종료 + 플래그 |
| **Gait Telemetry** | *(Service)* | `7a400101-5b1e-4c9a-9f10-000000000001` | Primary | — | — | 실시간 상태·운동학·발열 스트림 |
| | `Live_Telemetry_1_5Hz` | `7a400102-5b1e-4c9a-9f10-000000000001` | `Notify` | `20` | Enc | 20B `CRC-16` 프레임 (각도/GRF/온도/걸음수) |
| | `Safety_Fault_Event` | `7a400103-5b1e-4c9a-9f10-000000000001` | `Indicate` | `8` | Enc | `uint32 fault_bits` + `uint32 ts_ms` |
| | `Bilateral_Kinematics_20Hz` | `7a400104-5b1e-4c9a-9f10-000000000001` | `Notify` | `32` | Enc | 좌/우 고·무릎·발목 `deg×10`, 토크`×10`, GRF |
| | `Thermal_Power_Status` | `7a400105-5b1e-4c9a-9f10-000000000001` | `Notify` | `16` | Enc | `V_bus`, `I_bus`, `P_W`, `T_skin`, `T_mos`, `T_batt` |
| **Signed OTA** | *(Service)* | `7a400201-5b1e-4c9a-9f10-000000000001` | Primary | — | — | ECDSA-P256 + 듀얼뱅크 A/B 롤백 |
| | `Signed_FW_Image` | `7a400202-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp` | `244` | **Auth+Enc** | **비착용 + 기립 + 무E-Stop + 서명 검증 필수** |
| | `OTA_Control_Status` | `7a400203-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp, Ind` | `8` | **Auth+Enc** | 진행상태, `%`, 활성 슬롯, 오류코드 |
| **Patient / Calib** | *(Service)* | `7a400301-5b1e-4c9a-9f10-000000000001` | Primary | — | — | 환자 체형·센서 영점·임상 ROM 한계 |
| | `Patient_Anthropometry` | `7a400302-5b1e-4c9a-9f10-000000000001` | `Read, Write w/ Resp` | `16` | **Auth+Enc** | 신장/체중/골반/허벅지/종아리/발목/발 (`mm/100g`) |
| | `Sensor_Calibration_Cmd` | `7a400303-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp, Ind` | `6` | **Auth+Enc** | IMU / 엔코더 / GRF 영점(Tare) |
| | `ROM_Safety_Limits` | `7a400304-5b1e-4c9a-9f10-000000000001` | `Read, Write w/ Resp` | `16` | **Auth+Enc** | 치료사 잠금 최소/최대 각도(하드스톱 초과 불가) |
| **Clinical Log** | *(Service)* | `7a400401-5b1e-4c9a-9f10-000000000001` | Primary | — | — | 세션 요약 및 감사 로그 추출 |
| | `Session_Summary` | `7a400402-5b1e-4c9a-9f10-000000000001` | `Read, Notify` | `24` | **Auth+Enc** | 걸음수, 거리, 시간, 대칭도, 폴트 수 |
| | `Log_Record_Pull` | `7a400403-5b1e-4c9a-9f10-000000000001` | `Write w/ Resp, Notify` | `64` | **Auth+Enc** | 페이지 단위 바이너리 감사 레코드 |

---

## 3. Legacy Advertising (`31 / 31 Bytes`) & 링크/보안 파라미터

- **Advertising (`31 B <= 31 B`):** `0x01 Flags (3B)` + `0x07 Complete 128-bit UUID 7a400001... (18B)` + `0xFF Manufacturer Data (10B: CompanyID + ProtoVer + Profile + Mode + SoC% + Faults)`
- **Scan Response (`<= 31 B`):** `Complete Local Name` + `Appearance (0x0540)` + `TX Power`
- **PHY / MTU / 연결:** `ATT MTU = 247`, `DLE = 251`, `LE 2M PHY` (폴백 `1M` / `Coded S=2`), 활성 연결 주기 `15–30 ms` (`BT 6.2` 최소 `375 µs`), `Supervision Timeout = 1500 ms`
- **보안 & 폴백:** `LE Secure Connections` (Numeric Comparison MITM 필수, `Just Works` 금지), `BT 6.1` Randomized RPA, `BT 6.0` Channel Sounding 선택 근접 확인, 완전마비(SCI) 연결 끊김 시 **`SAFE_HOLD_STANCE`** (붕괴 금지)

---

## 4. 32비트 안전 폴트 비트마스크 (`Safety_Fault_Event`)

`0x0001 ESTOP_STO` · `0x0002 DC_BUS_OVP` · `0x0004 DC_BUS_UVP` · `0x0008 PHASE_OCP` · `0x0010 SKIN_TEMP_GT_41C` · `0x0020 MOSFET_TJ_GT_115C` · `0x0040 IMU_DROPOUT` · `0x0080 GRF_DROPOUT` · `0x0100 ROM_LIMIT_TRIP` · `0x0200 BLE_HB_TIMEOUT` · `0x0400 BATT_LOW_SOC` · `0x0800 MCU_WDT_RESET`

---

## 5. 다중 플랫폼 코드 생성 (C99 / Flutter / iOS / Android)

```bash
uv run python skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py \
  --profile complete_sci_12dof \
  --out-dir ./ble_spec_out
```

출력 6종: `wearable_ble_gatt_spec.md`, `wearable_ble_gatt_spec.json`, `gait_ble_uuids.h` (Zephyr `BT_UUID_128_ENCODE` + NimBLE `BLE_UUID128_DECLARE`), `gait_ble_uuids.dart`, `GaitBleUuids.swift`, `GaitBleUuids.kt`.

> **규제 참고:** 양산/임상 배포 전에는 Bluetooth SIG **QDID/Qualification** 절차 및 **FCC / CE RED / KC / TELEC**, **IEC 60601-1-2 EMC**, **FDA 524B / IEC 81001-5-1** 사이버보안 심사가 필수입니다.
