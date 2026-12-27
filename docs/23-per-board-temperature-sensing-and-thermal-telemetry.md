# 23. 보드별 온도센서 배치 · NTC 단선/쇼트 진단 · 전 보드 열 텔레메트리 (`v1.48.0`)

> **요약:** 본 문서는 보행로봇 **7종 전체 양산 PCB 및 피부 접촉 커프**의 온도센서 표준 배치, NTC 단선/쇼트 자가진단, `TMP117` / `TMP1075` 하드웨어 `ALERT -> STO` 인터록, `8-byte CAN-FD` 전 보드 열 텔레메트리 집계 및 Zero-heap C99/C++20 코드 생성 체계를 정리한 문서입니다.

---

## 1. 왜 보드별 온도 모니터링이 필수인가?

- **모터드라이버 MOSFET vs 고정자 권선 열지연:** PCB 위 센서만으로는 모터 내부 권선 발열을 `10–30초` 늦게 감지하므로, 구속(stall)·계단 등판 시 자석 감자 및 권선 절연 손상을 막으려면 **권선 직부착 NTC(`103AT`)** 와 **MOSFET 드레인 동박 인접 NTC(`0402`)** 를 함께 배치해야 합니다.
- **피부 저온화상 규제 (`IEC 60601-1` Table 24):** 특히 감각 저하 척수손상(SCI) 환자는 뜨거운 표면을 인지하지 못하므로, 접촉부 내벽에 **`TMP117` (`±0.1°C`)** 을 배치해 `39.5°C` 감량 / `41.0°C` 하드 STO 정지를 강제해야 합니다.
- **배터리 안전 (`IEC 62133-2`):** 충전 `0–45°C`, 방전 `≤ 60°C` 컷오프를 BMS 하드웨어와 이중화합니다.

---

## 2. 7종 전체 보드 온도센서 표준 아키텍처

| 보드 (수량) | 센서 레퍼런스 | 소자 / 인터페이스 | 감량 시작 (Warn) | 차단 (Trip) | 하드웨어 인터록 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **`GaitExo-JointRing-6L`** (`×12`) | `RT_FET`, `RT_STATOR`, `U_TEMP_BRD` | `10kΩ NTC` ×2 + `TMP1075` (`0x48`) | `85 / 90 / 75°C` | `108 / 115 / 95°C` | ADC + `ALERT` → 게이트 비활성화/STO |
| **`GaitExo-PelvicHub-8L`** (`×1`) | `U_TEMP_HUB`, `U_TEMP_SKIN_L/R` | `TMP1075` (`0x48`) + `TMP117` ×2 (`0x49/4A`) | `70 / 39.5°C` | `85 / 41.0°C` | `ALERT` → 하드웨어 STO 래치 |
| **`Exo-BMS-Charger-4L`** (`×1`) | `RT_CELL_1..4`, `RT_REGEN`, `U_TEMP_BMS` | `10kΩ 103AT` ×4 + 회생 NTC + `TMP1075` (`0x4B`) | `52 / 110 / 70°C` | `60 / 145 / 85°C` | `ALERT` + `BQ76952 TS` → `CHG_DIS`/`DSG_DIS` |
| **`GaitExo-FootGRF-4L`** (`×2`) | `RT_BRD` | `10kΩ NTC` (`INA333` 인접) | `60°C` | `75°C` | 로드셀 드리프트 보정 + CAN-FD 경고 |
| **`GaitExo-CrutchUI-2L`** (`×2`) | `RT_BRD` | `10kΩ NTC` (손잡이 접촉부) | `39.5°C` | `41.0°C` | `IEC 60601-1` 접촉 경고/정지 |
| **`GaitLite-4L`** (`×1`) | `RT_FET_L/R`, `RT_STATOR_L/R`, `RT_BRD`, `U_TEMP_SKIN` | `10kΩ NTC` ×5 + `TMP117` (`0x49`) | `85/90/75/39.5°C` | `108/115/95/41.0°C` | `TMP117 ALERT` → `Q_PWR_KILL`/STO |
| **`GaitLite-BMS-6S`** (`×1`) | `RT_CELL_1/2`, `U_TEMP_CHG` | `10kΩ 103AT` ×2 + `TMP1075` (`0x4B`) | `52 / 75°C` | `60 / 90°C` | `ALERT` + `BQ76942 TS` → `CHG_DIS`/`DSG_DIS` |

---

## 3. NTC 단선/쇼트 진단 · `ALERT` 레지스터 · `8-byte CAN-FD` 프레임

- **유효 전압 창 (`V_ref = 3.3 V`, `10 kΩ` 풀업):** `0.08 V` 미만 → `NTC_SHORT_GND`, `3.15 V` 초과 → `NTC_OPEN_CIRCUIT` (`115°C` 시 `R_ntc ≈ 444 Ω → 0.140 V`, `125°C` 시 `0.108 V`까지 정상 측정 가능).
  - 단일 센서 고장: 급격한 정지(낙상 위험) 대신 **`derate_scale = 0.25`** 안전 상한 캡 적용.
  - `≥ 2`개 동시 고장 또는 피부 `> 41.0°C` / MOSFET·권선·BMS 임계 초과 → **`STO_TRIP` (`derate_scale = 0.0`)**.
- **디지털 `ALERT` 레지스터 인코딩:**
  - `TMP117`: 16-bit 부호 있는 정수, `LSB = 0.0078125°C` (`T_HIGH = 0x02`, `T_LOW = 0x03`).
  - `TMP1075`: 12-bit 좌측 정렬, `LSB = 0.0625°C` (`T_HIGH = 0x03`, `T_LOW = 0x02`).
- **`8-byte CAN-FD` 열 텔레메트리 (`<BBBBBBH`):** `board_id`, `T_fet+40`, `T_stator+40`, `T_pcb+40`, `T_skin+40`, `derate_pct`, `fault_mask (uint16)`.

---

## 4. `uv` CLI 실행 예시

```bash
# EXO-12DOF 전 보드 온도 집계 + C99/C++20 헤더 생성
uv run python skills/gait-robot-thermal-stress-testing/scripts/board_temp_sensor_and_telemetry.py \
  --demo --profile exo12dof --out-dir ./thermal_telemetry_out

# GaitLite-W1 검증
uv run python skills/gait-robot-thermal-stress-testing/scripts/board_temp_sensor_and_telemetry.py \
  --demo --profile gaitlite_w1

# 단위 테스트 (라이브 clang/clang++ -Werror 패리티 포함)
uv run python -m unittest -v skills/gait-robot-thermal-stress-testing/scripts/test_board_temp_sensor_and_telemetry.py
```

> **면책 고지:** 본 아키텍처, Python 시뮬레이터 및 생성된 C99/C++20 헤더는 연구·시뮬레이션·엔지니어링 프로토타이핑 목적이며, 실제 임상 사용 전 공인 시험기관의 `IEC 60601-1` / `IEC 80601-2-78` / `IEC 62133-2` / `IEC 62304` 검증과 인허가가 필수입니다.
