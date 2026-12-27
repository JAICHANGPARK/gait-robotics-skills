# 통합 실시간 관제 · 모터 열 시뮬레이션 · HMI 제어 우선순위 및 발목 전원 정합성 검증 (`docs/27`)

> **작성 기준:** 2026-12-27 · Pure Python 3 표준 라이브러리 검증 도구(`unified_telemetry_control_room.py`, `thermal_and_stress_simulator.py`, `pcb_passive_protection_auditor.py`) · KiCad `10.0.9` + Kelvin `v0.2.6` (**Rev 4.7, `1,004 FPs`, `47/47` 외곽 커넥터, `7/7` DRC `0/0`, `7/7` 15-zone `.kicad_sch` `ERC 0`, `7/7` 발주 ZIP 최신화**)

![모터·드라이버 열 시뮬레이션 & 4계층 통합 실시간 관제 아키텍처](../assets/unified_control_room_and_motor_thermal.png)

---

## 1. 질문에 대한 핵심 답변 요약

| 사용자 질문 | 핵심 결론 | 본 저장소 구현/검증 근거 |
| :--- | :--- | :--- |
| **관제 모니터링에 BLE를 써야 하나?** | **아니요 — 관제 모니터링에서 BLE를 완전히 배제합니다.** MCU는 센서 취득뿐 아니라 실시간 FOC/MPC 제어 알고리즘을 동시에 돌리므로, `15–30 ms` 지연·지터가 큰 BLE 스택을 관제에 쓰면 **6관절/전 센서 수신이 밀리고 제어 루프를 방해**합니다. | **유선·하드웨어 오프로드 전용:** `CAN-FD` 패시브 스니퍼(**`0%` 추가 CPU 부하**) · `LAN9252` EtherCAT ESC DMA (`<0.65%`) · 무정지 `SEGGER RTT` (`1.8 µs`) |
| **그러면 MCU 디버그 모드(SWD)로 실시간 모니터링해야 하나?** | **실보행 중 일반 SWD 디버거 정지(`Halt / Breakpoint`)는 절대 금지!** CPU가 멈추면 `20 kHz` FOC PWM이 정지/홀드되어 토크 폭주·낙상 사고를 유발합니다. 대신 **무정지 `SEGGER RTT` (`<2 µs` 오버헤드)** 또는 **`EtherCAT`/`USB-C` `1 kHz` 스트리밍**을 사용합니다. | [`gait_telemetry_hub.h`](../samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h) |
| **모터 발열·과열 온도 시뮬레이션도 가능한가?** | **가능합니다.** 6노드 연성 Cauer RC 과도 열 해석기(`Tw`, `Tj`, `Tpcb`, `Tregen`, `Thousing`, `Tskin`)로 **두 로봇 × 6개 극한 시나리오**를 모두 통과(`IEC 60601-1` 피부 `43°C` / 권선 `120°C` 이하)했습니다. | `thermal_and_stress_simulator.py` |
| **발목까지 가는 48 V / 5 V 전원이 충분한가?** | **실제 감사로 버그 4건을 잡아 수정 완료했습니다.** `FootGRF-4L`의 `1.85 m 5 V` 케이블 강하(`4.75 V` LDO 드롭아웃 위험)를 **`48 V` 탭 → 보드 내 `LM5164DDAR 5.48 V` 로컬 벅**으로 근본 해결했고, **`JointRing-6L`**에 `J_PWR_48V` 단자를 추가했습니다. | `audit_exo_interboard_power_parity()` = **`PASS`** |
| **조작 버튼 우선순위는? 크러치는 일반 크러치 아닌가?** | **① 1순위 기본: 백팩/본체 물리 버튼**(`SW_PWR / SW_MODE / SW_ARM` + E-Stop) → **② 2순위 확장: 유선 핸드헬드 리모컨 / 착탈식 `CrutchUI-2L` 스마트 목발 포드(`5 V`)** → **③ 3순위 관제: BLE 6.0 / `EtherCAT`**. 일반 무전원 목발도 `J_CRUTCH`에 **IP54 방수 캡**만 씌우면 완전 호환됩니다. | [`docs/26`](26-pcb-connector-orientation-and-mating-cable-bom.ko.md) |

---

## 2. 4계층 통합 실시간 관제 아키텍처 (Zero-Halt Mission Control)

| 계층 | 전송 채널 | 지연시간 | CPU 부하 | 최대 주기 | 역할 및 안전 규칙 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **Tier-0** | **`CAN-FD 5 Mbps` 패시브 버스 스니퍼 (`J_CAN_L/R` 탭)** | **`0.80 ms`** | **`0.0 µs (0%)`** | **`1 kHz`** | **관제 MCU 부하 제로!** 이미 버스에 흐르는 12관절·GRF·BMS 프레임을 외장 `PCAN-USB FD` / `SocketCAN`으로 직접 도청 |
| **Tier-1A** | **`SEGGER RTT` (무정지 SWD 링버퍼)** | **`0.05 ms`** | **`1.8 µs`** | **`5 kHz`** | 실험실 벤치 `20 kHz` FOC 전류(`Iq/Id`)·위상·열폭주 무정지 오실로스코프 (SRAM DMA `memcpy`만 수행) |
| **Tier-1B** | **`EtherCAT / 100BASE-TX UDP` (`LAN9252` ESC + SPI DMA)** | **`0.50 ms`** | **`6.5 µs (<0.65%)`** | **`1–4 kHz`** | **하드웨어 오프로딩!** 436 B 더블버퍼만 DMA로 넘기면 `LAN9252` ASIC이 이더넷 송수신 전담 ([`unified_control_room_monitor.html`](../samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html)) |
| **Tier-1B** | **`USB-C CDC/Bulk` (`J_USBC`, DMA + COBS+CRC16)** | **`1.00 ms`** | `8.0 µs` | **`1 kHz`** | 유선 노트북 직결 현장 점검 (`GaitLite-W1` / `EXO-12DOF`) |
| **Tier-2** | **`microSD` SDMMC DMA 링버퍼 (`Hirose DM3AT`)** | `2.00 ms` | `3.5 µs` | **`500 Hz`** | 야외 보행 전 센서 무손실 블랙박스 (`32–64 GB SLC/pSLC`, `47 µF` 홀드업) |
| **관제 제외** | **BLE 6.0 (`nRF54L15`)** | `15–30 ms` | *스택 지터* | `20–50 Hz` | **실시간 관제 모니터링 경로에서 완전 배제** (선택형 스마트폰 보조 리모콘 용도 한정) |
| **금지** | **MCU SWD Halt / Breakpoint** | **`>999 ms`** | **정지** | `0 Hz` | **실보행 중 절대 금지** — CPU 정지 시 PWM 홀드/토크 상실로 낙상 위험 |

### 2.1 제로-힙 바이너리 프레임 크기 (`gait_telemetry_hub.h`)

- **`EXO-12DOF` (`12`관절, `15` IMU, `8` GRF, `20` 온도, `15S` BMS):** `436 B` 원시 프레임 (`439 B` COBS) @ `1 kHz` → **`3.51 Mbps`** (`100BASE-TX` 대역폭의 `3.5%` 여유!).
- **`GaitLite-W1` (`2`관절, `3` IMU, `0` GRF, `7` 온도, `6S` BMS):** `112 B` 원시 프레임 (`114 B` COBS) @ `1 kHz` → **`0.91 Mbps`**.
- **실제 발견·수정한 구조체 정합성 버그 (Rev 5.2):** 기존 `emit_c99_telemetry_header()`가 `imus[]`, `grf_deci_n[]`, `bms` 요약(`8 B`)을 구조체에서 누락하여 `sizeof(gait_tlm_frame_t)`가 명세(`436 B`)와 불일치했으며 온도 채널 이름 `enum`도 없었습니다. 현재는 **`gait_tlm_imu_t` + `gait_tlm_bms_summary_t` + `grf_deci_n` + `gait_tlm_temp_ch_t` + `gait_tlm_dblbuf_t` + 컴파일 타임 크기 단언(`gait_tlm_size_assert_`)**을 모두 포함해 양쪽 로봇 모두 `clang -std=c99 -Wall -Wextra -Werror`에서 `sizeof(gait_tlm_frame_t) == GAIT_TLM_RAW_BYTES`를 통과합니다.
- **C99 무동적할당 헤더:** [`EXO-12DOF gait_telemetry_hub.h`](../samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h) · [`GaitLite-W1 gait_telemetry_hub.h`](../samples/gaitlite-w1-daily-wearable/firmware_control/gait_telemetry_hub.h)
- **오프라인 통합 관제실 UI:** [`EXO-12DOF monitor.html`](../samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html) · [`GaitLite-W1 monitor.html`](../samples/gaitlite-w1-daily-wearable/sim/unified_control_room_monitor.html) (외부 CDN 제로, 단일 파일 오프라인 동작).

### 2.2 백팩 MCU 전 센서·온도 취합 → 모니터링 프로그램 전달 End-to-End 파이프라인

백팩 메인 허브(`PelvicHub-8L`, `STM32H743VIT6`)는 **고속 운동·토크 데이터(`1 kHz`)**와 **저속 온도·BMS 데이터(`20–50 Hz` 다중화)**를 **DMA + 하드웨어 필터링**으로 CPU 개입 없이 취합하고, 제어 ISR이 **락프리 더블버퍼(`gait_tlm_dblbuf_t`)**에 스냅샷을 갱신하면 각 송신 계층이 비차단(Non-Blocking) DMA로 PC 관제 프로그램에 전달합니다.

```mermaid
flowchart LR
  subgraph IN["1. 하위 노드 & 백팩 로컬 센서"]
    L1["백팩 로컬 IMU/Mag<br/>ICM-42688-P + BMM350<br/>(SPI1/I2C1 · 1 kHz)"]
    L2["백팩 온도/피부/흡기<br/>TMP1075 + TMP117 + Regen NTC<br/>(I2C1/ADC3 · 20 Hz)"]
    J1["12x JointRing-6L<br/>AS5047P + IMU + Iq/Vd/Vq<br/>권선/MOSFET 온도 (FDCAN1/2 · 5 Mbps)"]
    F1["2x FootGRF-4L<br/>8-pt LoadCell + IMU + PCB 온도<br/>(FDCAN1/2 · 1 kHz)"]
    B1["Exo-BMS-Charger-4L<br/>15S 셀전압/전류/SoC + 4 NTC<br/>(절연 FDCAN3 · 50 Hz)"]
    H1["백팩 F_PANEL + Ø40 E-Stop<br/>+ CrutchUI-2L (RS-485)"]
  end

  subgraph MCU["2. 백팩 STM32H743 허브"]
    DMA["DMA Rx FIFO & NVIC 분리<br/>Prio 0: HW STO/E-Stop<br/>Prio 1-2: 1 kHz FOC/CAN/IMU<br/>Prio 6-7: 20-50 Hz Temp/BMS"]
    BUF["락프리 더블버퍼<br/>gait_tlm_dblbuf_t<br/>436 B Exact Packed + CRC16"]
  end

  subgraph OUT["3. 비차단 송신 계층"]
    O0["CAN-FD 패시브 스니퍼 (0% CPU)"]
    O1["LAN9252 EtherCAT/UDP (1 kHz)"]
    O2["USB-C CDC COBS+CRC16 (1 kHz)"]
    O3["SEGGER RTT 무정지 (5 kHz)"]
    O4["microSD 블랙박스 (500 Hz)"]
    O5["BLE 6.0 UI 전용 (20-50 Hz)"]
  end

  PC["4. 모니터링 프로그램<br/>unified_control_room_monitor.html<br/>Python / Foxglove / PlotJuggler"]

  L1 & L2 & J1 & F1 & B1 & H1 --> DMA --> BUF
  BUF --> O0 & O1 & O2 & O3 & O4 & O5
  O0 & O1 & O2 & O3 --> PC
```

#### ① 인바운드 수집 버스 & 주기 설계 (`CAN-FD` 부하 `<35%`, 제어 지터 `<10 µs`)

| 소스 노드 | 커넥터 / 버스 | 수집 센서 및 온도 항목 | 주기 | 백팩 MCU 수집 방식 | NVIC 우선순위 | 프레임 매핑 (`gait_tlm_frame_t`) |
| :--- | :--- | :--- | :---: | :--- | :---: | :--- |
| **백팩 로컬 IMU/Mag** | `SPI1 (10 MHz)` + `I2C1` | `ICM-42688-P` 6축 + `BMM350` | `1 kHz` | `DMA1_Stream0` 순환 | `2` | `imus[0]` |
| **백팩 로컬 온도·피부** | `I2C1 (400 kHz)` + `ADC3` | `TMP1075`(허브), 흡기, **`TMP117`(피부 `41°C` STO)**, 회생저항 NTC | `20 Hz` | 타이머 트리거 DMA | `6` | `temps_deci_c[0..3]` |
| **12× `JointRing-6L`** | `FDCAN1(L)/2(R)` `5 Mbps` | `AS5047P` 각도/속도, `FOC` 토크·`Iq/Vd/Vq`, 12 IMU, **권선/MOSFET 온도(`20 Hz` 다중화)** | `1 kHz` *(온도 `20 Hz`)* | HW 필터 FIFO0/1 + DMA | `1` | `joints[0..11]`, `imus[1..12]`, `temps_deci_c[8..17]` |
| **2× `FootGRF-4L`** | `FDCAN1/2` (`J_BUS 4P`) | 8채널 족저 하중(`Heel/Mid/Fore/Toe`), 2 IMU, **발판 PCB 온도** | `1 kHz` | FIFO1 (`0x310/0x320`) | `2` | `grf_deci_n[0..7]`, `imus[13..14]`, `temps_deci_c[18..19]` |
| **`Exo-BMS-Charger-4L`** | 절연 `FDCAN3 (1 Mbps)` | `15S` 개별 셀전압, 팩 전압·전류·SoC, **셀그룹 3 NTC + MOSFET NTC** | `50 Hz` | FIFO (`0x410..0x414`) | `7` | `bms`, `cell_mv[0..14]`, `temps_deci_c[4..7]` |
| **백팩 `F_PANEL` / `E-Stop`** | `J_HMI_PANEL (8P)` + `HW STO` | `PWR/STAND/WALK/PAUSE/SIT` + 이중 채널 `STO (<2 ms)` | `200 Hz` | EXTI + `5 ms` 디바운스 *(STO 하드와이어 직결)* | `0` | `mode`, `sto_flags`, `fault_mask` |
| **`CrutchUI-2L` (선택)** | `J_CRUTCH` (`RS-485 1 Mbps`) | `GO/STEP`, `STOP`, `MODE` 버튼 + LED ACK *(IP54 캡 호환)* | `100 Hz` | `USART2` DMA + `470 Ω` 바이어스 | `5` | `mode` *(Tier-3 우선순위)* |

#### ② `20`채널 온도 센서 인덱스 맵 (`EXO-12DOF` `gait_tlm_temp_ch_t`, 단위 `0.1 °C`)

| 인덱스 | Enum 이름 | 물리 위치 | 주요 임계/보호 기준 |
| :---: | :--- | :--- | :--- |
| `0..3` | `BACKPACK_HUB_PCB` / `AMBIENT_INTAKE` / `SKIN_CONTACT` / `REGEN_RESISTOR` | 백팩 허브 보드 · 흡기 · 요추 피부(`TMP117`) · 회생 저항 | 피부 `≤41.0°C` (`IEC 60601-1` ALERT→STO), 허브 `≤85°C` |
| `4..7` | `BMS_CELL_GRP1..3` / `BMS_MOSFET` | `15S4P` 셀팩 3구역 · BMS 방전/충전 FET | 셀 `≤55°C` 차단, FET `≤105°C` 디레이트 |
| `8..13` | `L_HIP/KNEE/ANKLE_STATOR` / `R_HIP/KNEE/ANKLE_STATOR` | 좌/우 6개 대표 관절 권선 (`103AT` NTC) | Class-F 디레이트 `105°C`, 컷오프 `120°C` |
| `14..17` | `L_HIP/KNEE_MOSFET` / `R_HIP/KNEE_MOSFET` | 좌/우 고출력 드라이버 MOSFET (`RT_FET`) | `≤105°C` 디레이트, `≤125°C` 보호 |
| `18..19` | `L_ANKLE_FOOT_PCB` / `R_ANKLE_FOOT_PCB` | 좌/우 `FootGRF-4L` 로컬 `LM5164` 보드 온도 | `≤85°C` 주의 |

#### ③ PC 모니터링 프로그램 수신·검증 프로토콜

1. **프레임 동기 & 무결성:** `0xA55A` 싱크 + **`COBS`** 바이트 스터핑(USB-C/UART) + **`CRC-16-CCITT`**(`0x1021`, 초기 `0xFFFF`) 검증 실패 시 해당 프레임 폐기.
2. **패킷 유실·지연 감지:** 단조 증가 `seq` 차분으로 누락 카운트(`Δseq > 1`)를 실시간 표시하고, `ts_us`로 `1 kHz` 지터를 감시.
3. **고장·비상 래치 표시:** `sto_flags`(하드웨어 E-Stop/피부과열 `STO`) 및 `fault_mask`(CAN 타임아웃, CRC 오류, 센서 단선, 과온 디레이트) 비트맵을 즉시 UI 적색 경보로 래치.
4. **GaitLite-W1 동일 구조:** 허리 메인보드(`GaitLite-4L`) 기준 `2`관절 · `3` IMU · `0` GRF · `7`채널 온도(`gait_tlm_temp_ch_t`) · `6S` BMS = **`112 B` 원시(`114 B` COBS)**로 동일한 프로토콜을 공유합니다.

### 2.3 유선 센서 → MCU 수신 검증 & 실물 MuJoCo 4.2.0 × C99 폐루프 HIL (`Rev 5.4`)

![실물 MuJoCo 4.2.0 × clang 컴파일 C99 바이너리 폐루프 HIL 검증 GIF](../assets/demo_mujoco_c99_real_hil_closed_loop.gif)

기존 단순 수식(`sin()`/`exp()`) 기반 합성 GIF 5종을 삭제하고, **실제 `clang -std=c99 -Wall -Wextra -Werror`로 컴파일된 공유 라이브러리(`gait_sensor_health_gate.h` + `gait_telemetry_hub.h` `436 B` exact)를 실제 MuJoCo 4.2.0 3D 물리엔진(`mj_step` @ `1 kHz`, `4,000` 스텝)에 `ctypes`로 직접 연결한 폐루프 HIL**로 교체했습니다.

- **실측 비교 (`mujoco_c99_closed_loop_hil.py`, `4.8 s · 4,800 mj_step @ 1 kHz`, 동일 6/6 고장 주입):**
  - **Gate OFF:** `max_tilt = 91.18°` · `min_pelvis_z = 0.066 m` (**실제 전도**) · `pk |tau| = 70.0 Nm`
  - **C99 Gate ON:** `max_tilt = 2.97°` · `min_pelvis_z = 0.938 m` (**안정 직립**) · `pk |tau| = 6.6 Nm` · **`3,211`건 오염 샘플 차단** · **`4,800/4,800` CRC-16 프레임 검증 (`100.0%`)** · **`0x3F` 전체 `6/6` 고장 게이트 실물 트리거 확인**

무선(BLE/Wi-Fi)은 지연·단절 위험이 커서 센서 검증에서 완전히 배제하고, **실물 로직 애널라이저(20–40 kHz 모터 PWM ON/OFF 비교) + `CAN-FD` 패시브 스니퍼 / `SEGGER RTT` / `USB-C COBS+CRC16` + MCU 입력단 6대 건전성 게이트**로 오염 신호가 EKF/DOB/MPC/HOCBF 제어 알고리즘에 들어가는 것을 차단합니다.

| # | MCU 건전성 게이트 (`gait_sensor_health_gate.h`) | 검출 조건 | 고장 주입 시 동작 (Gate OFF vs Gate ON) |
| :---: | :--- | :--- | :--- |
| 1 | **`GAIT_SHG_FAULT_STALE`** | `Δt > 2,000 µs` (`1 kHz` 미갱신) | 불연속 스파이크(`128 Nm`) → 직전 정상각 홀드 + 감쇠 + 정상 복구 시 타임스탬프 자동 갱신 |
| 2 | **`GAIT_SHG_FAULT_CRC`** | `SPI` 패리티 / `FDCAN` / `CRC-16` 연속 `3`회 실패 | `+118°` 비트플립 폭주(`180.5 Nm`) → 샘플 폐기 & 안전 홀드 |
| 3 | **`GAIT_SHG_FAULT_RANGE`** | ROM 초과 · NTC 단선(`< -20°C`)/단락(`> 150°C`) · 피부 `> 41°C STO` | 허위 과열/폭주(`142 Nm`) → 직전 유효 온도 유지 & 피부 초과 시 즉시 `STO` |
| 4 | **`GAIT_SHG_FAULT_STUCK`** | 보행 중 `20 ms` 이상 원시값 비트 고정 | SPI/I2C 락업 오차 누적 → 즉시 `STUCK` 격리 & 감쇠 |
| 5 | **`GAIT_SHG_FAULT_XCHECK`** | 이중 엔코더 차이 `|q_motor/ratio - q_out| > 80 mrad` (`4.6°`) | 기어 슬립/커플링 파손 → 토크 제한 & 격리 |
| 6 | **`GAIT_SHG_FAULT_EMI_BURST`** | `20 ms` 창 내 `20–40 kHz` PWM EMI 오류 `> 5`회 | EMI 버스트 폭주 → 감쇠 안전 홀드 |

- **시뮬레이션 실측 (`sensor_mcu_ingestion_hil.py`, `6.0 s @ 1 kHz`):** 6대 고장 **`6/6` 검출 · 제어기 유입 오염 샘플 `0` · Gate OFF 피크 `180.5 Nm` → Gate ON 피크 `50.0 Nm` (`≤ 75 Nm`)**, `COBS+CRC16` 루프백 **`200/200` (`0` CRC 오류, `0` 누락, `p99 지터 0.151 ms`)**.
- **오프라인 HIL 시뮬레이터 HTML:** [`EXO-12DOF`](../samples/exo-12dof-sci-rehab/sim/sensor_mcu_hil_simulator.html) · [`GaitLite-W1`](../samples/gaitlite-w1-daily-wearable/sim/sensor_mcu_hil_simulator.html)
- **엄격 C99 건전성 게이트 헤더 (`clang -std=c99 -Wall -Wextra -Werror` 런타임 검증 통과):** [`EXO-12DOF gait_sensor_health_gate.h`](../samples/exo-12dof-sci-rehab/software/gait_sensor_health_gate.h) · [`GaitLite-W1 gait_sensor_health_gate.h`](../samples/gaitlite-w1-daily-wearable/firmware_control/gait_sensor_health_gate.h)

---

## 3. 사용자 조작 우선순위 (Dual-Mode HMI Hierarchy)

![3대 HMI 조작 주체 실물 500 Hz MuJoCo 3D 시뮬레이션](../assets/demo_hmi_3mode_operator_control.gif)

- **실측 3대 조작 시뮬레이션 (`render_hmi_3mode_control_mujoco.py`, `1.00× 실시간 · 500 Hz MuJoCo · 3/3 무전도`):** (1) 후방 물리치료사 `PEL-125` 파지 + `F_PANEL` 조작(`2.04 m`), (2) 측면 물리치료사 `EXO-HMI-701B` 무선 리모콘(`LOCK` 오동작 차단 확인 → `UNLOCK` → `WALK`, `1.21 m`), (3) 보행자 독립 `CrutchUI-2L` 엄지 조작(`[SIT] 0.585 m` → `[STAND] 0.959 m` → `[WALK]`, `0.33 m`).

| 우선순위 | 조작 수단 | 하드웨어 / 포트 | 특징 및 호환성 |
| :---: | :--- | :--- | :--- |
| **1순위 (기본)** | **백팩/본체 물리 버튼 (`F_PANEL` 외장 GPIO)** | `PelvicHub-8L` **`J_HMI_PANEL` (`8P JST-GH`, `PD5/6/7/PB4/5`)** · `GaitLite-4L` **`J_HMI_PANEL` (`6P JST-GH`)** + `J_ESTOP` | PC 메인보드처럼 커넥터로 외장 패널 버튼을 바로 연결 (온보드 `USBLC6` ESD + `10k` 풀업 + `100nF` + `1k` 직렬 보호) |
| **2순위 (확장)** | **유선 핸드헬드 리모컨 / `CrutchUI-2L` 스마트 목발 포드** | `J_CRUTCH` (`5V / GND / RS485_A / RS485_B`) | 탈부착 4버튼(`STAND/WALK/SIT/PAUSE`) + LED 3개; **일반 무전원 목발 사용 시 IP54 방수 캡 마감** (`470 Ω` 페일세이프 바이어스로 오픈 상태 오동작 제로) |
| **3순위 (모니터링)** | **BLE 6.0 태블릿 / `EtherCAT` 관제실** | `nRF54L15` / `LAN9252` (`J_ETH1`) | 물리치료사 상태 감시·파라미터 조정·원격 비상정지 보조 |

---

## 4. 모터·MOSFET·피부 발열 시뮬레이션 실측 검증 (`thermal_and_stress_simulator.py`)

6노드 Cauer RC 열 해석기 기준 **두 로봇 × 6개 극한 시나리오 전수 `all_thermal_gates_ok = True`** (권선 Class-F `≤120°C`, `IEC 60601-1` 피부 접촉 `≤43°C`):

| 시나리오 | `EXO-12DOF` `Tw / Tj / Tskin` | 보호 디레이트 | `GaitLite-W1` `Tw / Tj / Tskin` | 보호 디레이트 | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`40°C` 고온 보행 (`60 min`)** | `84.82 / 62.49 / 39.04°C` | `0.739` | `69.03 / 57.58 / 37.25°C` | `1.000` | **PASS** |
| **`100 kg` 계단 오르기 (`120 s`)** | `69.80 / 35.86 / 28.49°C` | `1.000` | `56.17 / 38.33 / 28.62°C` | `1.000` | **PASS** |
| **팬 차단 단일고장** | `79.85 / 57.92 / 41.92°C` | `0.100` | `64.10 / 53.13 / 39.61°C` | `0.596` | **PASS** |
| **저SoC 고전류 서지** | `81.81 / 51.06 / 34.15°C` | `1.000` | `61.05 / 47.01 / 33.22°C` | `1.000` | **PASS** |
| **구속 스톨 `15 s` (보호 ON)** | `31.79 / 35.78 / 28.03°C` | `0.080` *(WD)* | `31.62 / 41.70 / 28.04°C` | `0.080` *(WD)* | **PASS** |
| **구속 스톨 `15 s` (무보호 비교)** | `54.29 / 38.99 / 28.03°C` | `1.000` | `48.72 / 47.36 / 28.04°C` | `1.000` | *비교 기준* |

---

## 5. 발목 `48 V / 5.48 V` 전원·핀아웃 버그 4건 수정 & 정합성 검증 (Rev 4.1)

| # | 발견된 실제 결함 | 근본 수정 내용 | 검증 결과 |
| :---: | :--- | :--- | :---: |
| 1 | `PelvicHub-8L` `XT60 / 30 A`에 `W2/W3` 다리 출력 단자 부재 | 섀시 **`48 V PDB` (`XT90 60 A MIDI`)** 분리 (`W2/W3 AWG 12 35 A` 직결 + 허브 `XT60_48V_HUB_15A / F_48V 15A`) | **PASS** |
| 2 | `JointRing-6L` `V48_RAW` 입력 물리 커넥터 부재 | West(`-X`) 외주림에 **`J_PWR_48V` (`Phoenix MKDS-1,5-2-5.08`, `24 A`, `-90°`)** 추가 (`117 FPs`) | **0 ERR / 0 UNC** |
| 3 | `FootGRF-4L` `1.85 m 5 V` 케이블 강하(`4.75 V`) + `J_BUS` 핀아웃 불일치 | **`J_PWR_48V` + `F_48V 1A` + `D_TVS48` + `LM5164DDAR (48V→5.48V)` + `TPS7A2033`** 추가 (`90 FPs`), `J_BUS` 핀맵 `1:CANH, 2:CANL, 3:STO_MON, 4:GND` 통일 | **0 ERR / 0 UNC** |
| 4 | `PelvicHub J_CRUTCH[1]` `3V3_DIG` vs `CrutchUI J_UI[1]` `5V_IN` | `PelvicHub J_CRUTCH[1]`을 **`5V`**로 정정 + 듀얼모드(`IP54 캡` 호환) 명시 | **PASS** |

- **전 7종 PCB 통합 결과 (`Rev 4.2`):** 총 **`918 FPs`**, 수평 엣지 커넥터 **`43/43 (100%)` 외곽 정상**, **7/7 DRC `0 ERR / 0 UNC`**, **`4/4` 재생성 `.kicad_sch` `ERC 0`**, `audit_exo_interboard_power_parity()` = **`True`**, `has_external_hmi_panel_breakout` = **`True`**.
- **발목 `48 V` 전압강하 마진 (`60°C` 구리 기준):** `W2/W3` (`AWG 12`, `1.25 m`, `35 A` 피크) 강하 **`-0.94 V (1.96%)`** → 정격 **`47.06 V`** 도달(`10% SoC`에서도 `clinical_24_1` `30.7 V` SVPWM 피크 및 `DRV8353RS` `9 V` UVLO 대비 충분한 여유 확보).

> ⚠️ **인증 고지:** 본 설계·시뮬레이션 자료는 교육·연구·프로토타이핑 참고용이며, 실제 인체 임상 적용 전 공인 시험기관의 **IEC 60601-1 / IEC 60601-1-2 EMC / IEC 80601-2-78** (또는 **ISO 13482**) 적합성 시험이 필수입니다.
