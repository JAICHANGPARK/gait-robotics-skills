# 06. 안전 규격(IEC 80601-2-78), 임상 검증 지표 및 멀티스택 구현 템플릿

로봇 소프트웨어의 최종 품질은 **안전성**과 **실시간 결정론(determinism)**, 그리고 **임상적 유효성 검증**으로 결정됩니다.

---

## 1. 안전 아키텍처 (IEC 80601-2-78:2019 + AMD1:2024)

**IEC 80601-2-78**은 재활·평가·보상·완화용 의료 로봇의 기본 안전 및 필수 성능에 관한 국제 표준입니다. 제어기(고전 제어든 RL이든)의 모든 출력은 액추에이터 구동 전 아래 다층 **Safety Supervisor**를 통과해야 합니다.

```text
Controller Command (τ_cmd)
  │
  ├─▶ [1] Watchdog Check (통신/루프 지연 > 5–10 ms at 1 kHz?)
  │         └─ YES → Safe Fallback (완전마비: 고감쇠 유지 / 불완전마비: 유연 감쇠 해제)
  ├─▶ [2] Spasticity / Sudden Resistance Check
  │         └─ 과도한 역방향 토크·급격한 속도 반전 시 강성 감쇠 & 경고 플래그
  ├─▶ [3] Overspeed Damping (|q̇| > ω_max?)
  │         └─ 초과분에 비례한 점성 브레이킹 토크 추가
  ├─▶ [4] Dual ROM Protection
  │         ├─ Soft Virtual Wall (기구/해부학적 한계 내측 margin 구간 복원 스프링-댐퍼)
  │         └─ Hard Stop (소프트웨어 강제 절단 + 독립 하드웨어/기계적 스토퍼)
  ├─▶ [5] Torque Slew-Rate Limiter (|τ_k - τ_{k-1}| / dt ≤ τ̇_max)
  └─▶ [6] Hard Torque Clamp (|τ_k| ≤ τ_max)
            ▼
       Actuator Driver
```

### 폴백 상태 분기 (치명적 실수 방지)
- **완전마비 (SCI AIS A/B):** 통신 끊김 시 즉시 **자유 회전(free-wheel)**으로 풀면 환자가 그대로 주저앉아 큰 부상을 입습니다. 반드시 **점성 댐핑(`-b_safe * q_dot`)으로 서서히 하강하거나 자세 유지 브레이크**를 작동시킵니다.
- **불완전마비 / 소프트 엑소슈트:** 환자의 경직이나 갑작스러운 저항(resistance) 시 무리하게 위치를 잠그면 위험하므로 **토크 감쇠 해제(compliant release)**를 우선합니다.

---

## 2. 임상·생체역학 검증 지표 (KPIs)

| 지표 | 정의 / 공식 | 정상 참고 방향 | 비고 |
| :--- | :--- | :--- | :--- |
| **GVS / GPS** | 관절별·전체 정상 곡선 대비 RMS 오차 (`deg`) | 낮을수록 정상 근접 | 임상 보행 품질의 통합 표준 |
| **Robinson SI** | $\frac{\|X_L - X_R\|}{0.5(X_L + X_R)} \times 100\%$ | `< 10%` 권장 | 보폭·지지기·ROM 좌우 대칭성 |
| **Patterson Swing-Time Ratio** | $\max(T_{\text{sw},L}/T_{\text{sw},R},\, T_{\text{sw},R}/T_{\text{sw},L})$ | `1.00–1.06` | 뇌졸중 편마비 대표 대칭성 지표 |
| **MTC (Minimum Toe Clearance)** | 중간 유각기 발끝 최소 높이 (`cm`) | `≥ 1.5 cm` (편차 낮음) | 낙상/걸림 위험 평가 |
| **10MWT / 6MWT** | 10 m 보행 속도 (`m/s`) / 6분 보행 거리 (`m`) | 높을수록 기능 향상 | 기능적 이동성 표준 평가 |
| **Cost of Transport (CoT)** | $\frac{P_{\text{metabolic}}}{m \cdot g \cdot v}$ (무차원) | 낮을수록 효율적 | HiLO/외골격 에너지 절감 검증 |
| **EMG Co-Contraction Index (CCI)** | 길항근 동시 수축 비율 | 과도한 동시수축 감소 | 신경 재활·경직 완화 평가 |

---

## 3. 멀티스택 구현 템플릿

### 3.1 Python (연구 · 오프라인 검증 · 프로토타이핑)
- `scipy` / `numpy` / `torch`로 알고리즘을 검증한 뒤, 외부 배포·경량 검증 모듈은 본 리포지토리처럼 **표준 라이브러리 기반 단위 테스트**로 교차 검증합니다.
- 예제 실행: [`scripts/aan_impedance_controller.py`](../scripts/aan_impedance_controller.py), [`scripts/balance_and_mpc.py`](../scripts/balance_and_mpc.py), [`scripts/gait_phase_estimator.py`](../scripts/gait_phase_estimator.py).

### 3.2 C++20 / ROS 2 (`ros2_control`) 실시간 1 kHz 제어 루프 블루프린트
하드웨어 제어 루프(`update()`) 내부에서는 **동적 메모리 할당(`new`/`malloc`), 뮤텍스 블로킹, I/O 로깅, 예외 던지기**를 절대 금지합니다.

```cpp
// rt_gait_controller.hpp — Real-time 1 kHz AAN + Safety Supervisor blueprint
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

struct SafetyConfig {
  double max_torque_nm = 40.0;
  double max_rate_nm_s = 250.0;
  double rom_min_rad = -0.35;
  double rom_max_rad = 1.65;
  double soft_margin_rad = 0.08;
  double soft_wall_kp = 80.0;
  double max_vel_rad_s = 6.0;
  double safe_damping = 4.0;
  double watchdog_s = 0.008;  // 8 ms at 1 kHz loop
};

class RealTimeAanController {
 public:
  // Called strictly inside 1 kHz SCHED_FIFO loop — NO heap allocation!
  double update(double q, double q_dot, double q_d, double q_d_dot,
                double dt, double cmd_age_s, uint32_t& flags) noexcept {
    flags = 0;
    if (cmd_age_s > cfg_.watchdog_s) {
      flags |= (1u << 0);  // WATCHDOG_DAMPED_FALLBACK
      return finalize(-cfg_.safe_damping * q_dot, dt, flags);
    }

    const double err = q_d - q;
    const double abs_err = std::abs(err);
    // Emken-style forgetting-factor AAN stiffness adaptation
    const double excess = std::max(0.0, abs_err - deadzone_rad_);
    kp_ = std::clamp(gamma_ * kp_ + alpha_e_ * excess, kp_min_, kp_max_);

    double tau = kp_ * err + kd_ * (q_d_dot - q_dot);

    // Overspeed damping
    if (std::abs(q_dot) > cfg_.max_vel_rad_s) {
      flags |= (1u << 1);
      const double excess_v = q_dot - std::copysign(cfg_.max_vel_rad_s, q_dot);
      tau -= cfg_.safe_damping * excess_v;
    }

    // Soft ROM virtual wall
    if (q < cfg_.rom_min_rad + cfg_.soft_margin_rad) {
      flags |= (1u << 2);
      tau += cfg_.soft_wall_kp * ((cfg_.rom_min_rad + cfg_.soft_margin_rad) - q);
    } else if (q > cfg_.rom_max_rad - cfg_.soft_margin_rad) {
      flags |= (1u << 2);
      tau -= cfg_.soft_wall_kp * (q - (cfg_.rom_max_rad - cfg_.soft_margin_rad));
    }

    return finalize(tau, dt, flags);
  }

 private:
  double finalize(double tau, double dt, uint32_t& flags) noexcept {
    const double max_step = cfg_.max_rate_nm_s * dt;
    const double delta = tau - prev_tau_;
    if (std::abs(delta) > max_step) {
      flags |= (1u << 3);  // SLEW_RATE_LIMITED
      tau = prev_tau_ + std::copysign(max_step, delta);
    }
    const double clamped = std::clamp(tau, -cfg_.max_torque_nm, cfg_.max_torque_nm);
    if (clamped != tau) flags |= (1u << 4);  // TORQUE_CLAMPED
    prev_tau_ = clamped;
    return clamped;
  }

  SafetyConfig cfg_{};
  double kp_ = 20.0, kp_min_ = 2.0, kp_max_ = 80.0;
  double kd_ = 2.5, gamma_ = 0.998, alpha_e_ = 0.5, deadzone_rad_ = 0.05;
  double prev_tau_ = 0.0;
};
```

**ROS 2 (`ros2_control`) 운영 체크리스트:**
- `controller_manager` 스레드에 `SCHED_FIFO` 우선순위 및 `mlockall(MCL_CURRENT | MCL_FUTURE)` 적용.
- 상위 MPC(20–50 Hz) 및 sEMG/AI 노드(100–200 Hz)와의 통신은 **lock-free SPSC ring buffer**로 분리.
- 텔레메트리/ROS 토픽 발행은 `realtime_tools::RealtimePublisher`의 `trylock()` 패턴 사용.

### 3.3 TypeScript / Web (`gait-lab` 등 브라우저 시뮬레이터 연동)
- 웹 환경에서는 영상 포즈 추정 결과(`hipDeg`, `kneeDeg`, `ankleDeg`, `mtcCm`, `ranchoPhase`)를 받아 실시간 가상 외골격 제어 모드·보조 토크·안전 플래그를 시각화합니다.
- 외부 의존성 없는 구현 참조: [`scripts/gait_control_bridge.ts`](../scripts/gait_control_bridge.ts).

---

## 4. 배포 전 최종 체크리스트

- [ ] **Hardware-in-the-Loop(HIL):** 실제 드라이버/모터 벤치에서 워치독·과속·ROM 벽·비상정지(E-Stop) 동작 측정 완료.
- [ ] **실시간 지터(Jitter):** 1 kHz 제어 루프의 `p99.9` 지연 및 최악 실행 시간(WCET)이 `dt`의 `50%` 미만.
- [ ] **환자군 안전 분리:** 완전마비/불완전마비 폴백 프로파일이 올바르게 매핑됨.
- [ ] **규제 준수 확인:** 실제 인체 임상/상용화 전 IEC 80601-2-78, ISO 14971 위험관리, IRB/식약처/FDA 승인 필수.
