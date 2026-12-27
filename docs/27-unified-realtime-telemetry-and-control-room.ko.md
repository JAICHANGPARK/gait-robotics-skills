# 통합 실시간 관제 · 모터 열 시뮬레이션 · HMI 제어 우선순위 및 발목 전원 정합성 검증 (`docs/27`)

> **작성 기준:** 2026-12-27 · Pure Python 3 표준 라이브러리 검증 도구(`unified_telemetry_control_room.py`, `thermal_and_stress_simulator.py`, `pcb_passive_protection_auditor.py`) · KiCad `10.0.9` + Kelvin `v0.2.6` (**Rev 4.2, `918 FPs`, `43/43` 외곽 커넥터, `7/7` DRC `0 ERR / 0 UNC`, `4/4` 재생성 `.kicad_sch` `ERC 0`**)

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

- **`EXO-12DOF` (`12`관절, `15` IMU, `8` GRF, `20` 온도, `15S` BMS):** `436 B` 원시 프레임 @ `1 kHz` → **`3.51 Mbps`** (`100BASE-TX` 대역폭의 `3.5%` 여유!).
- **C99 무동적할당 헤더:** [`samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h`](../samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h) (`clang -std=c99 -Wall -Wextra -Werror` 컴파일 검증 완료).
- **오프라인 통합 관제실 UI:** [`samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html`](../samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html) (외부 CDN 제로, 단일 파일 오프라인 동작).

---

## 3. 사용자 조작 우선순위 (Dual-Mode HMI Hierarchy)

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
