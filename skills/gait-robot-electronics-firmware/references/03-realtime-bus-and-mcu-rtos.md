# 03. 실시간 통신 버스(CAN-FD / EtherCAT) 및 MCU·RTOS 아키텍처

멀티 관절 외골격에서는 센서 샘플링 → 제어기 계산 → 토크 명령 전달이 **매 `1 ms` (1 kHz) 이내에 지터 없이** 완료되어야 임피던스/MPC 안정성이 유지됩니다.

---

## 1. CAN-FD vs EtherCAT 비교 및 선정 기준

| 항목 | CAN-FD (`1 Mbps` Arb / `5 Mbps` Data) | EtherCAT (`100 Mbps`) |
| :--- | :--- | :--- |
| **배선/커넥터** | 트위스트 페어 2선, 극경량 | 이더넷 4/8선, 데이지체인 |
| **적합한 관절 수 (1 kHz)** | `2–6 DOF` (경량 일상/불완전마비 보조기) | `6–16+ DOF` (완전마비 자립균형, 다축 재활로봇) |
| **최대 페이로드** | 프레임당 `64 B` | 단일 이더넷 프레임으로 전체 슬레이브 동시 갱신 |
| **동기화 정밀도** | 소프트 타임스탬프 (수십 µs) | Distributed Clocks (`< 1 µs`) |
| **버스 사용률 목표** | **`< 50%`** (최악 비트 스터핑 포함) | **`< 40–50%`** (여유 주기 확보) |

---

## 2. 표준 액추에이터 통신 프레임 패킹 (`1 kHz`)

관절 1개당 명령/상태 패킷 예시 (`16–24 B` Compact CAN-FD):
- **Command (`Host → Joint`, 16 B):** `mode (1B)`, `seq (1B)`, `kp (2B q8.8)`, `kd (2B q8.8)`, `q_ref (4B rad f32)`, `tau_ff (4B Nm f32)`, `crc16 (2B)`
- **Feedback (`Joint → Host`, 24 B):** `status_flags (2B)`, `seq_echo (1B)`, `temp_c (1B)`, `q_joint (4B)`, `q_dot (4B)`, `tau_meas (4B)`, `v_bus (2B mV)`, `q_motor_err (2B)`, `crc16 (2B)`, `reserved (2B)`
- **실전 배선 팁:** 1 kHz에서 4관절 + 센서 2개를 단일 CAN-FD(1/5 Mbps)에 몰면 중재 구간 오버헤드만으로 사용률이 `> 80%`까지 상승합니다. 실제 외골격에서는 **좌/우 다리 듀얼 CAN-FD(`num_buses=2`, 버스당 ~41%)**로 분리하거나 브로드캐스트 명령 프레임을 사용하세요.

---

## 3. MCU (RTOS) + Host SBC 역할 분담

```text
[Joint Slave MCU: STM32G4 / STM32H7 (FreeRTOS / Zephyr)]
  • 20–40 kHz ISR (TIM/ADC DMA): FOC 전류 제어, SVPWM, 전압 원 포화
  • 1 kHz RT Task: 엔코더 융합, 안전 감독기(STO/ROM/과온), Bus 송수신
  • Local Watchdog: Host 통신 두절 > 5–8 ms 시 독자 안전 폴백 전환

[Central Host SBC: Linux RT-PREEMPT (Optional for ≥6 DOF)]
  • 1 kHz ros2_control Loop: 전체 상태 추정, AAN/임피던스 조합
  • 20–50 Hz High/Mid Loop: 3D-LIPM MPC, Locomotion Mode AI, BLE/UI
  • Non-RT Thread: 로깅, OTA, 클라우드/앱 동기화 (lock-free SPSC 버퍼)
```

### 펌웨어 결정론 규칙
1. **ISR 및 1 kHz 루프 내 동적 할당(`malloc`/`new`), `printf`, 블로킹 대기 절대 금지.**
2. **Double-buffered DMA**로 SPI(IMU/엔코더/ADC)를 비동기 수신해 CPU 점유율 절감.
3. **하드웨어 IWDG + 윈도우 워치독**으로 무한 루프 시 즉시 게이트 드라이버 비활성화.

---

## 4. 실행 검증 코드
- [`scripts/canfd_bus_budget.py`](../scripts/canfd_bus_budget.py): CAN-FD(`1/5 Mbps`)와 EtherCAT(`100 Mbps`)의 사이클 지연·버스 사용률·`50%` 마진 통과 여부 계산 `--demo`.
