# 03. 커스텀 ROS 2 인터페이스 · 진단(`diagnostic_updater`) · MCAP 로깅

임상 추적성(IEC 62304 / ISO 14971)과 현장 디버깅을 위해 **구조화된 텔레메트리 메시지, 모드 제어 서비스, 진단 경보, `rosbag2` MCAP 기록**을 표준화합니다.

---

## 1. 커스텀 인터페이스 (`msg/` & `srv/`)

### `msg/GaitTelemetry.msg`
- `std_msgs/Header header`
- `float32 gait_phase_0_1` — 연속 보행 위상 `[0, 1)`
- `uint8 rancho_phase` — `0=IC .. 7=TSw`
- `float64[6] joint_pos_rad`, `joint_vel_rad_s`, `joint_torque_cmd_nm`, `joint_torque_meas_nm`
- `float64[6] est_human_torque_nm` — DOB/sEMG 추정 자발 토크
- `float32 mtc_cm`, `freeze_index` — 발끝 여유고(`cm`) 및 파킨슨 FOG 동결 지수
- `uint32 safety_flags` — 비트마스크(Watchdog/CBF/Slew/Clamp/STO)

### `srv/SetAssistMode.srv`
- **Request:** `uint8 mode` (`0=OFF, 1=TRANSPARENT, 2=AAN, 3=FULL_TRAJ, 4=EXERCISE`), `uint8 assist_level` (`0..5`), `bool clear_fault`
- **Response:** `bool accepted`, `string message`

---

## 2. `diagnostic_updater` 안전 모니터링 항목

| 진단 키 | `OK` | `WARN` | `ERROR` (폴백 트리거) |
| :--- | :--- | :--- | :--- |
| `surface_temp_c` | `≤ 38°C` | `38–41°C` | **`> 41°C`** (전류 디레이팅/정지) |
| `mosfet_temp_c` | `≤ 95°C` | `95–115°C` | **`> 115°C`** (열 차단) |
| `battery_soc_pct` | `> 25%` | `15–25%` | **`< 15%`** (완전마비 안전 착석 유도) |
| `bus_drop_rate_pct` | `< 0.1%` | `0.1–1.0%` | **`> 1.0%`** (워치독 폴백) |
| `rt_jitter_p999_ms` | `< 0.3 ms` | `0.3–0.5 ms` | **`> 0.5 ms`** (RT 설정 점검 경고) |

---

## 3. `rosbag2` MCAP 임상 데이터 기록 워크플로우

```bash
# 1) 고효율 MCAP 형식으로 임상 세션 기록
ros2 bag record --storage mcap \
  /gait/telemetry /joint_states /imu/data /diagnostics \
  -o session_patient01_post

# 2) 녹화 정보 확인 및 오프라인 분석 스크립트 연동
ros2 bag info session_patient01_post
```
- MCAP 파일에서 추출한 시공간·보행속도·MTC 통계는 [`clinical_outcome_analyzer.py`](../../gait-robot-validation-regulatory/scripts/clinical_outcome_analyzer.py)로 Perera (2006) MCID 및 Robinson SI/Patterson Ratio 리포트로 바로 연결할 수 있습니다.
