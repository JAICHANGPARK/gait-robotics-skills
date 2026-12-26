# 01. ROS 2 `ros2_control` 아키텍처 및 실시간(`PREEMPT_RT`) 설계

**ROS 2 Jazzy / Humble** 환경에서 보행 로봇을 안정적인 **`1 kHz` 결정론적 실시간 루프**로 구동하기 위한 `ros2_control` 구조와 DDS QoS 기준입니다.

---

## 1. 계층 구조 (`ros2_control` + `pluginlib`)

```text
[Non-RT Nodes (ROS 2 Topics / Services / BLE / UI)]
   • /gait/assist_cmd (RELIABLE)  ──▶ RealtimeBuffer<AssistCmd>
   • /gait/telemetry (SensorDataQoS) ◀── RealtimePublisher (trylock)
                                    │
┌───────────────────────────────────▼───────────────────────────────────┐
│ controller_manager (1,000 Hz, PREEMPT_RT, SCHED_FIFO prio 80–90)      │
│  ├─ GaitActiveController (ControllerInterface plugin)                 │
│  │    └─ core_math.hpp: FF + Velocity-Form DOB + Impedance + HOCBF    │
│  │                      + IEC 80601-2-78 Slew / Clamp / Watchdog      │
│  ├─ joint_state_broadcaster                                           │
│  └─ GaitExoHardwareInterface (SystemInterface plugin)                 │
│       ├─ read():  CAN-FD / EtherCAT → pos/vel/effort state            │
│       └─ write(): torque effort cmd → bus frame (CRC16 + seq)         │
└───────────────────────────────────────────────────────────────────────┘
```

---

## 2. Linux `PREEMPT_RT` 및 Lock-Free 스레드 분리

- **스레드 설정:** `controller_manager`에 `SCHED_FIFO` 우선순위 `80–90`, `mlockall(MCL_CURRENT | MCL_FUTURE)` 적용, 가능 시 `isolcpus`로 1 kHz 코어 격리.
- **실시간 금지 사항 (`update()`, `read()`, `write()` 내부):**
  - 힙 할당(`new`/`malloc`/`std::vector` 리사이징) 금지
  - 블로킹 뮤텍스(`std::mutex::lock`), 파일/콘솔 I/O(`RCLCPP_INFO`) 금지
  - 동기식 서비스 호출 금지
- **`realtime_tools` 패턴:**
  - 수신 명령: `realtime_tools::RealtimeBuffer<T>` (`writeFromNonRT` / `readFromRT`)
  - 송신 텔레메트리: `realtime_tools::RealtimePublisher<T>` (`trylock()` 성공 시에만 발행)

---

## 3. 라이프사이클 전환 및 질환별 안전 폴백

| 상태 전환 | 완전마비 (SCI AIS A/B) 동작 | 불완전마비 / 소프트 보조기 동작 |
| :--- | :--- | :--- |
| **`on_activate()`** | 초기 자세 확인 후 저속 소프트 램핑으로 제어 인계 | 투명 모드(`Kp ≈ 0`)로 진입 후 사용자 명령 대기 |
| **`on_deactivate()`** | **기계식 유지 브레이크 체결 + 점성 감쇠 정지** | 토크 `0 Nm` 부드러운 램프다운(Compliant Release) |
| **`on_error()`** | **즉시 STO / 감쇠 하강 + 경보 발행** | **즉시 유연 해제(`0 Nm`) + 경보 발행** |

---

## 4. DDS QoS 프로파일 권장 (CycloneDDS / FastDDS)

| 토픽 종류 | Reliability | Durability | History / Depth | 이유 |
| :--- | :--- | :--- | :--- | :--- |
| 고주파 센서/관절 상태 (`200–1000 Hz`) | `BEST_EFFORT` | `VOLATILE` | `KEEP_LAST(1)` (`SensorDataQoS`) | 재전송으로 인한 실시간 지연·큐 적체 방지 |
| 보조 모드·안전 명령 / 상태 | `RELIABLE` | `TRANSIENT_LOCAL` | `KEEP_LAST(1)` | 제어 모드 전환 명령 누락 절대 방지 |
| 진단 로그 / `rosbag2` | `RELIABLE` | `VOLATILE` | `KEEP_LAST(10)` | 감사 및 임상 데이터 무손실 기록 |
