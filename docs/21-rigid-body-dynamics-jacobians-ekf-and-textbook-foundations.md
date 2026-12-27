# 21. 강체 동역학 · 야코비안 · `SE(3)` PoE · 하이브리드 GRF/충격 · Joseph EKF · DARE LQR & 로보틱스 4대 교과서 총람 (`v1.46.x`)

> **요약:** 본 문서는 `v1.46.0`에서 수행한 **동역학 코드 전수 감사(결함 3건 수정 + 5대 공백 보강)** 결과와, **`@sarthakforges` 로보틱스 8단계 로드맵 및 4대 핵심 교과서**(*Modern Robotics*, *Feedback Systems*, *Robotics, Vision and Control*, *Probabilistic Robotics*)의 이론·수식 대조표를 정리한 공식 기술 문서입니다.

---

## 1. `@sarthakforges` 8단계 로드맵 & 4대 교과서 반영 대조표

| 단계 | `@sarthakforges` 항목 | 우리 스킬 반영 상태 | 핵심 구현 스크립트 / 문서 |
| :-: | :--- | :---: | :--- |
| **01** | Python, C/C++, 자료구조/알고리즘, OOP, Git/Linux | **완벽 반영** | 전체 26종 스킬 (`uv` Python 3.12 · Zero-Heap `C99`/`C++20` · `clang -Werror` · GitHub Actions CI) |
| **02** | 아날로그/디지털 전자회로, MCU, 모터/드라이버, ADC/DAC, UART/SPI/I²C | **완벽 반영** | Group C·D (`gait-robot-pcb-hardware-design`, `gait-robot-electronics-firmware`, `gait-robot-comm-bus-signal-integrity`, `gait-robot-esp32-nrf-firmware`) |
| **03** | 선형대수, 미적분, 미분방정식, 확률/통계, 3D 기하, 좌표변환 (`SO(3)`/`SE(3)`) | **완벽 반영 (`v1.46.0`)** | [`hybrid_leg_3dof_and_se3_dynamics.py`](../skills/gait-robot-active-control-software/scripts/hybrid_leg_3dof_and_se3_dynamics.py), [`ekf_and_state_space_control.py`](../skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py) |
| **04** | 고전역학, 강체 변환, FK/IK, **로봇 야코비안(`J_s`, `J_c`)**, **동역학(`M, C, G, J_c^T F`)**, 궤적계획 | **완벽 반영 (`v1.46.0`)** | [`active_leg_dynamics_ctc.py`](../skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py), [`hybrid_leg_3dof_and_se3_dynamics.py`](../skills/gait-robot-active-control-software/scripts/hybrid_leg_3dof_and_se3_dynamics.py), [`complete_sci_fullbody_sim.py`](../skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py) |
| **05** | 피드백 제어, PID, **상태공간 모델 & 가제어성**, **안정성(`ρ(A−BK)<1`)**, **칼만 필터(EKF)**, 모션 제어 | **완벽 반영 (`v1.46.0`)** | [`ekf_and_state_space_control.py`](../skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py), [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py), [`dob_and_eso_observer.py`](../skills/gait-robot-active-control-software/scripts/dob_and_eso_observer.py) |
| **06** | ROS 2 (노드/토픽/서비스/액션, TF2, URDF, Launch, Navigation) | **반영** | [`gait-robot-ros2-integration`](../skills/gait-robot-ros2-integration/SKILL.md), [`urdf_mjcf_exporter.py`](../skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py) |
| **07** | Gazebo, Isaac Sim, MuJoCo, 물리/센서 시뮬레이션, Sim-to-Real | **완벽 반영** | [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md), [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md) (`docs/07, 15, 17`) |
| **08** | 컴퓨터 비전, 경로계획, 강화학습, **pHRI**, (외골격 범위 밖: 다중로봇/자율주행/SLAM*) | **도메인 맞춤 반영** | [`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md), [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md), [`gait-robot-ai-llm-integration`](../skills/gait-robot-ai-llm-integration/SKILL.md), [`docs/17`](./17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) |

\* *참고:* 본 스위트는 **착용형 보행재활 외골격 전용**이므로 다중 로봇 군집·2D 실내 SLAM·매니퓰레이터 파지는 범위에서 제외되며, 대신 **실시간 FK+ZUPT 보행 오도메트리(`docs/13`)·계단/경사 지형 인식·Voigt 연조직 pHRI(`docs/17`)·의료기기 인허가/형상관리(`docs/19`)**를 제공합니다.

### 4대 추천 교과서 매핑
1. **Kevin M. Lynch & Frank C. Park — *Modern Robotics*** (`modernrobotics.northwestern.edu`): `SO(3)` Rodrigues, `SE(3)` exponential/Adjoint, Product of Exponentials(`PoE`) FK, Spatial Jacobian `J_s`, 정역학 쌍대성 $\tau = J^T \mathcal{F}$, 라그랑지안 동역학
2. **Karl J. Åström & Richard M. Murray — *Feedback Systems*** (`fbsbook.org`): 상태공간 $(A, B)$, 가제어성 행렬 랭크, **DARE LQR** 최적 피드백 이득 $K$, 폐루프 고유값 스펙트럼 반경 안정성 $\rho(A - BK) < 1$
3. **Peter Corke — *Robotics, Vision and Control***: REP-103 3D 좌표변환, 기하 야코비안, 핀홀 RGB-D 지형 역투영(`gait-robot-vision-perception`)
4. **Sebastian Thrun, Wolfram Burgard & Dieter Fox — *Probabilistic Robotics***: **Joseph-form Extended Kalman Filter(EKF)** (자이로 바이어스 추정, 비선형 가속도계 틸트 융합, **Mahalanobis** 이상치 게이팅, 공분산 대칭/양정치 보장)

---

## 2. `v1.46.0` 동역학 결함 수정 3건

1. **2-DOF 라그랑지안 무릎 굴곡 부호 규약 통일 (`active_leg_dynamics_ctc.py`):**
   - REP-103 기본 규약(`knee_flexion_positive=True`, $\theta_1 = q_1$, $\theta_2 = q_1 - q_2$)으로 통일:
     - $M_{12} = -(\delta + \beta \cos q_2)$, $c_1 = \beta \sin q_2 (\dot{q}_2^2 - 2\dot{q}_1\dot{q}_2)$, $c_2 = \beta \sin q_2 \dot{q}_1^2$
     - $G_1 = (m_1 l_{c1} + m_2 l_1)g\sin q_1 + m_2 l_{c2} g \sin(q_1 - q_2)$, $G_2 = -m_2 l_{c2} g \sin(q_1 - q_2)$
   - 반사 로터 관성 $N_i^2 J_{mi}$를 $M(q)$ 대각항에 포함, 입각기 $J(q)^T F_{\text{GRF}}$ 지원 및 **4차 Runge-Kutta(`step_rk4`)** 적분기 적용.
2. **단하지 지지(Single Support) 전두면 ZMP 경계 교정 (`complete_sci_fullbody_sim.py`):**
   - 양발 지지 폭 대신 실제 지지발 단일 폭 `[side_y - foot_half_y, side_y + foot_half_y]`로 강화하고 `zmp_y_violations == 0` 검증.
3. **`mujoco_gait_sim.py` Dead Code 제거 & `urdf_mjcf_exporter.py` 모드별 `armature` 반영:**
   - `return` 이후 미실행 분기를 `res = {...}` 반환 구조로 수정.
   - 고정 `armature="0.02"` → QDD(`9:1`) **`0.0050`**, 임상 감속기(`24:1`) **`0.0350`**.

---

## 3. 신규 동역학 엔진 & 고급 수치 알고리즘 (`v1.46.0`)

- **3-DOF 시상면(고관절-무릎-발목) 하이브리드 동역학 + `SE(3)` PoE + HZD 발뒤꿈치 충격 맵 ([`hybrid_leg_3dof_and_se3_dynamics.py`](../skills/gait-robot-active-control-software/scripts/hybrid_leg_3dof_and_se3_dynamics.py))**
  - 정확한 $3\times 3$ 대칭 양정치 $M(q)$ 및 Christoffel 행렬 $C(q,\dot{q})$ (**수동성 반대칭 $\dot{M} - 2C = -(\dot{M} - 2C)^T$** 단위 테스트 검증)
  - 5-DOF 부동베이스(`[x_h, z_h, q1, q2, q3]`) 강체 비탄성 발뒤꿈치 충격 맵:
    $$\Lambda = -(J_c M_e^{-1} J_c^T)^{-1} J_c \dot{q}_e^-, \qquad \dot{q}_e^+ = \dot{q}_e^- + M_e^{-1} J_c^T \Lambda$$
    충돌 직후 발 속도 `||J_c qd^+|| < 1e-9` 및 운동에너지 소산 $\Delta K \ge 0$ 검증
  - RK4 자유 낙하 역학적 에너지 보존 (`< 1e-4` 상대 오차)
  - 결합 **2-DOF REP-103 역동역학 + GRF** Zero-Heap **C++20 (`.hpp`) / ISO C99 (`.h`)** 코드생성 (`clang++`/`clang -Wall -Wextra -Werror` 실컴파일 & Python 수치 일치 `< 1e-6`)
- **VHIP / Flywheel-LIPM 일반화 ZMP & DCM ([`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py)):**
  $$\text{ZMP}_x = x - \frac{z_c}{g + \ddot{z}_c}\ddot{x} - \frac{\dot{L}_y}{m(g + \ddot{z}_c)}, \qquad \omega_{\text{eff}} = \sqrt{\frac{\max(g + \ddot{z}_c, 0.5)}{z_c}}$$
- **Joseph-form EKF & 이산 상태공간 DARE LQR ([`ekf_and_state_space_control.py`](../skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py)):**
  - 공분산 대칭/양정치 보장 Joseph 업데이트 $P = (I - KH)P(I - KH)^T + KRK^T$, Mahalanobis 이상치 차단
  - 가제어성 랭크, DARE LQR 이득 $K$, 스펙트럼 반경 $\rho(A - BK) < 1$, Riccati 잔차 검증
- **관측기 이산화 & 액추에이터 사이징 고도화:**
  - [`dob_and_eso_observer.py`](../skills/gait-robot-active-control-software/scripts/dob_and_eso_observer.py): 쌍선형 **Tustin DOB** (`step_tustin`) & **RK4 3차 ESO** (`step_rk4`)
  - [`actuator_sizing.py`](../skills/gait-robot-design-blender/scripts/actuator_sizing.py): 로터 가속 토크 $J_m N |\ddot{q}_{\text{peak}}|$, 회생/구동 효율 분기(`evaluate_regenerative_torque`), **PMSM $d$-$q$ 전압 타원**

---

## 4. `uv` CLI 실행 예시

```bash
# 3-DOF 하이브리드 GRF/충격 맵 & SE(3) PoE 데모
uv run python skills/gait-robot-active-control-software/scripts/hybrid_leg_3dof_and_se3_dynamics.py --demo

# Joseph-form EKF & DARE LQR 데모
uv run python skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py --demo

# 수정된 2-DOF REP-103 동역학 & RK4 데모
uv run python skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py --demo
```

## 5. 참고 자료 (Verified Sources)
- Lynch, K. M., & Park, F. C. (2017). *Modern Robotics: Mechanics, Planning, and Control*. Cambridge University Press. (`https://modernrobotics.northwestern.edu`)
- Åström, K. J., & Murray, R. M. (2021). *Feedback Systems: An Introduction for Scientists and Engineers*. Princeton University Press. (`https://fbsbook.org`)
- Corke, P. (2023). *Robotics, Vision and Control*. Springer.
- Thrun, S., Burgard, W., & Fox, D. (2005). *Probabilistic Robotics*. MIT Press.
- Westervelt, E. R., Grizzle, J. W., & Koditschek, D. E. (2003). *Hybrid Zero Dynamics of Planar Biped Walkers*. IEEE TAC.
- Kajita, S., et al. (2003) & Pratt, J., et al. (2006). 3D-LIPM & Capture Point.
- `@sarthakforges` (2026-12-26) — Robotics Learning Path (`https://x.com/sarthakforges/status/2136687198023942612`)
