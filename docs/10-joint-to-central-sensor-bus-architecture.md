# 10. 관절 ↔ 중앙 보드 2계층 센서·구동기 통신 아키텍처 & 거리 제한 명세 (`v1.38.0`)

> **핵심 원칙:** 단일종단 보드 내 통신(`I2C`, `SPI`, `UART TTL`, 아날로그 원시 신호)은 **절대 움직이는 관절이나 긴 케이블로 빼지 않습니다.** 모든 관절/발바닥 센서는 각 노드에서 먼저 디지털화한 뒤 **차동 버스(`RS-422/BiSS-C`, `CAN-FD`, `EtherCAT`)**로 중앙 보드(`PelvicHub`)에 집선합니다.

---

## 1. 통신 프로토콜별 물리적 거리 · 정전용량 · EMI 제한 표

| 프로토콜 | 신호 방식 | 권장 최대 거리 | 절대 주의 사항 / 병목 | 보행로봇 내 적정 용도 |
| :--- | :--- | :---: | :--- | :--- |
| **`I2C`** | 단일종단 오픈드레인 | **`≤ 0.10 m`** *(하드 상한 `0.25 m`)* | **총 버스 정전용량 `≤ 400 pF`** (`100 pF/m + 노드당 10 pF`), 모터 노이즈에 극도로 취약, 관절 횡단 금지 | **동일 PCB 내부 전용** (`BMM350` 지자기, EEPROM, 보드 온도) |
| **`SPI`** | 단일종단 3.3 V (10–20 MHz) | **`≤ 0.12 m`** *(하드 상한 `0.20 m`)* | 반사/링잉/EMI 취약, 관절 횡단 금지 | **동일 PCB / 구동기 하우징 내부** (`AS5047P`, `ICM-42688-P` DMA) |
| **`UART TTL`** | 단일종단 3.3 V | **`≤ 0.30 m`** (`≥ 1 Mbps`) / **`≤ 0.50 m`** (`≤ 115.2 kbps`) | 보드 간 접지 전위차·EMI 취약, 관절 횡단 금지 | **동일 함체 보드 간** (`PelvicHub ↔ nRF54L15/ESP32-C5`) |
| **`Analog Raw`** | 미증폭 mV 브리지 | **`≤ 0.15 m`** | 48 V/50 A PWM 옆 통과 시 SNR 붕괴 | **`FootGRF` / `JointRing` / `Type-BF AFE`에서 즉시 디지털화** |
| **`RS-422 / BiSS-C`** | 차동 `120 Ω` 트위스트 | **`≤ 10 m`** (@ 10 Mbps) | 양단 `120 Ω` 종단 필수, 움직이는 관절 가능 | 오프보드 엔코더, `FootGRF→Ankle`, `CrutchUI` |
| **`CAN-FD`** (`1/5 Mbps`) | 차동 `120 Ω` 트위스트 | **`≤ 10 m`** (@ 5 Mbps) | 양단 `120 Ω` 종단 필수, 버스 사용률 **`≤ 50%`** (`2-DOF+2Foot = 46.39%`, `6-DOF+2Foot 듀얼 = 54.06% > 50%`) | **`2–4 DOF` 백본** (6관절+발센서 `1 kHz`는 `EtherCAT` 권장) |
| **`EtherCAT`** (`100BASE-TX`) | 절연 차동 `100 Ω` | **`≤ 100 m` / 홉** | 트랜스포머 절연 + `100 Ω` 매칭, DC `< 1 µs` (`6-DOF = 5.44%`, `12-DOF = 9.97%`) | **`6–12+ DOF` 동기화 백본** |
| **`BLE / Wi-Fi`** | 2.4 / 5 GHz RF | `~10 m` | **1 kHz 실시간 토크 루프 절대 금지** | **Layer-2 모바일 UX·텔레메트리·서명 OTA 전용** |

---

## 2. 3계층 데이터 집선 아키텍처

```mermaid
flowchart LR
  subgraph T1["Tier 1: 로컬 PCB (<= 0.12 m, 동일 하우징)"]
    ENC["AS5047P / IMU / 션트 / NTC"] -- "SPI DMA / I2C / ADC" --> JMCU["JointRing MCU (STM32G474)"]
    LC["3-Zone Load Cell"] -- "Analog <= 0.06 m" --> FMCU["FootGRF MCU"]
  end
  subgraph T2["Tier 2: 차동 백본 (<= 50% 사용률, 관절 횡단 OK)"]
    FMCU -- "RS-422 / CAN-FD / EtherCAT" --> JMCU
    JMCU -- "Dual CAN-FD (120 Ω) 또는 EtherCAT (100 Ω)" --> HUB["중앙 보드 PelvicHub (1 kHz Aggregator)"]
  end
  subgraph T3["Tier 3: Layer-2 무선 UX (실시간 토크 금지)"]
    HUB -- "UART TTL <= 0.10 m (CRC-16)" --> BLE["nRF54L15 / ESP32-C5"]
  end
  ESTOP["이중화 NC E-Stop / STO"] -- "버스 우회 하드와이어" --> JMCU
```

---

## 3. 바이너리 패킷 규격 (`CRC-16-CCITT`, `poly=0x1021, init=0xFFFF`)

- **Joint Command (`16 B`, Host → Joint):** `mode(1B)`, `seq(1B)`, `kp_q8_8(2B)`, `kd_q8_8(2B)`, `q_ref_mrad(4B)`, `tau_ff_mnm(4B)`, `crc16_le(2B)`
- **Joint Feedback (`24 B`, Joint → Host):** `status_flags(2B)`, `seq_echo(1B)`, `temp_c(1B)`, `q_mrad(4B)`, `qd_mrad_s(4B)`, `tau_mnm(4B)`, `v_bus_mv(2B)`, `imu_pitch_ddeg(2B)`, `reserved(2B)`, `crc16_le(2B)`
- **Foot GRF (`20 B`, Foot → Host):** `foot_id(1B)`, `seq(1B)`, `contact_flags(1B)`, `temp_c(1B)`, `heel_n(2B)`, `midfoot_n(2B)`, `forefoot_n(2B)`, `cop_x_mm(2B)`, `cop_y_mm(2B)`, `imu_pitch_ddeg(2B)`, `reserved(2B)`, `crc16_le(2B)`

---

## 4. 7대 물리·프로토콜 린터 (`joint_central_bus_architect.py`)

1. `PROTOCOL_DISTANCE_EXCEEDED` — 프로토콜별 권장 거리 초과 및 **`I2C > 400 pF`** 정전용량 초과 검출
2. `SINGLE_ENDED_CROSSING_MOVING_JOINT` — `I2C`/`SPI`/`UART TTL`/`Analog`가 가동 관절을 통과하는 설계 차단
3. `BUS_UTILIZATION_OVER_50PCT` — `CAN-FD` / `EtherCAT` 사용률 `50%` 초과 검출
4. `MISSING_TERMINATION` — `120 Ω` (`CAN-FD`/`RS-422`) 또는 `100 Ω` (`EtherCAT`) 종단 누락 검출
5. `RF_IN_REALTIME_LOOP` — `BLE`/`Wi-Fi`를 1 kHz 관절 제어 버스로 사용하는 설계 차단
6. `WATCHDOG_TOO_SLOW` — 관절 로컬 워치독 `> 10 ms` 차단 (`5–8 ms` 권장)
7. `ID_COLLISION` — 동일 버스 내 중복 CAN-FD ID / EtherCAT 슬레이브 번호 검출

```bash
uv run python skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py \
  --profile incomplete_qdd_6dof --out-dir ./bus_6dof_out
```
