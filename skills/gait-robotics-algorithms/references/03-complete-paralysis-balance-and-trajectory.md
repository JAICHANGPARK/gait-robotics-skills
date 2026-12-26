# 03. 완전마비 환자를 위한 균형 제어 및 궤적 생성 (Complete Paralysis)

척수손상(SCI) AIS A/B 등급처럼 하지의 자발 근력과 체중 지지가 거의 없는 **완전마비 환자**에서는 로봇이 **체중 지지·보행 궤적 생성·동적 균형 유지**를 전담합니다. 본 문서는 **3D-LIPM**, **Capture Point(ICP)**, **ZMP Preview Control**, **선형 MPC(Model Predictive Control)**, 그리고 **유각기 스플라인·상태 머신**을 정리합니다.

---

## 1. 완전마비 외골격 패러다임 비교

| 방식 | 대표 사례 개념 | 균형 담당 주체 | 제어 핵심 알고리즘 |
| :--- | :--- | :--- | :--- |
| **목발 보조형 (Crutch-assisted)** | ReWalk, Ekso Indego 등 | 사용자 상체 + 목발이 측방/전후 균형 분담 | 상체 기울기/버튼 트리거 + 사전 검증 관절 궤적 추종 + 유한상태머신(FSM) |
| **자립 균형·핸즈프리형 (Self-balancing)** | Atalante X, WalkON Suit F1 등 | 로봇이 다관절 액추에이터로 전방향 능동 균형 수행 | 3D-LIPM / ICP / MPC 기반 실시간 ZMP·CoM 제어 + 전신 역기구학(WBIK) + 자가 도킹 상태 머신 |

---

## 2. 3차원 선형 역진자 모델 (3D-LIPM)

무게중심(CoM) 높이 $z_c$를 일정하게 유지하고 몸체 각운동량 변화가 작다고 가정하면, 시상면($x$)과 관상면($y$) 동역학은 디커플링된 선형 미분방정식으로 단순화됩니다.

$$\ddot{x} = \omega_n^2 (x - p_x), \qquad \ddot{y} = \omega_n^2 (y - p_y), \qquad \omega_n = \sqrt{\frac{g}{z_c}}$$

- $x, y$: 인체+로봇 합성 CoM 위치 (`m`)
- $p_x, p_y$: **Zero Moment Point (ZMP)** 위치 (`m`), 평지에서는 압력 중심(CoP)과 일치
- $g = 9.81\ \text{m/s}^2$, 성인 평균 $z_c \approx 0.85\text{–}1.00\ \text{m}$ ($\omega_n \approx 3.13\text{–}3.40\ \text{rad/s}$)

### 지지 다각형(Support Polygon) 제약
넘어지지 않기 위해 ZMP는 항상 지지발(또는 양발 볼록껍질) 내부에 안전 마진 $m_s$를 두고 위치해야 합니다:

$$p_{x,\min} + m_s \le p_x \le p_{x,\max} - m_s$$

---

## 3. Instantaneous Capture Point (ICP / DCM) 및 밀침 회복

**Pratt et al. (2006)**이 제안한 **Capture Point($\xi$)**는 CoM이 정지하기 위해 발을 내딛어야 하는 지점입니다. 2차 LIPM을 수렴 성분과 발산 성분으로 분해하면 발산 성분(DCM)이 곧 ICP가 됩니다:

$$\xi = x + \frac{\dot{x}}{\omega_n}, \qquad \dot{\xi} = \omega_n (\xi - p)$$

### 해석적 예측과 Push Recovery 착지 규칙
일정 ZMP $p$가 시간 $T$ 동안 유지되면:

$$\xi(T) = p + (\xi_0 - p)\,e^{\omega_n T}$$

- **즉각적 외란(Push) 판단:** 현재 $\xi$가 지지 다각형 밖으로 벗어났다면 발목 토크만으로는 회복 불가 → **즉시 보상 보폭(Stepping Recovery)** 트리거.
- **다음 발 착지 목표($p_{\text{step}}$):** 원하는 ICP 오프셋 $b$와 남은 스텝 시간 $T_{\text{step}}$에 대해:
  $$p_{\text{step}} = \xi(t) + (\xi(t) - p_{\text{curr}})\frac{e^{\omega_n T_{\text{step}}} - 1}{1} \quad\text{(단순화: }\xi_0 e^{\omega_n T_{\text{step}}} - b\text{)}$$
  *(정확한 LIPM 역해: $\xi_{\text{end}} = \xi(0)e^{\omega_n T} - p(e^{\omega_n T} - 1)$에서 $p$를 풀면 $p_{\text{next}} = \xi(T_{\text{step}}) - b$)*
  보다 안정적으로 표현하면, **현재 스텝 종료 시점 예측 $\xi_{\text{end}} = p_{\text{curr}} + (\xi(t) - p_{\text{curr}}) e^{\omega_n (T_{\text{step}} - t)}$**을 구한 뒤, 다음 지지발 위치를 $\xi_{\text{end}} - b_{\text{des}}$로 배치합니다.

---

## 4. ZMP Preview Control (Kajita et al., 2003)

**Kajita et al. (2003)**은 저크(jerk) $u = \dddot{x}$를 제어 입력으로 두는 3차 적분기 시스템을 구성합니다:

$$\frac{d}{dt}\begin{bmatrix} x \\ \dot{x} \\ \ddot{x} \end{bmatrix} = \begin{bmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ 0 & 0 & 0 \end{bmatrix}\begin{bmatrix} x \\ \dot{x} \\ \ddot{x} \end{bmatrix} + \begin{bmatrix} 0 \\ 0 \\ 1 \end{bmatrix} u, \qquad p = \begin{bmatrix} 1 & 0 & -\frac{z_c}{g} \end{bmatrix}\begin{bmatrix} x \\ \dot{x} \\ \ddot{x} \end{bmatrix}$$

미래 $N_L$ 스텝의 목표 ZMP $p^{\text{ref}}_{k+1}, \dots, p^{\text{ref}}_{k+N_L}$를 미리 참조하는 최적 제어 입력:

$$u_k = -G_i \sum_{j=0}^{k}(p_j - p^{\text{ref}}_j) - G_x \mathbf{x}_k - \sum_{j=1}^{N_L} G_p(j)\,p^{\text{ref}}_{k+j}$$

- **장점:** DARE(이산 대수 리카티 방정식)를 오프라인에서 한 번 풀어 `G_i, G_x, G_p`를 저장하면 온라인은 단순 내적만으로 `< 0.05 ms`에 실행됨.
- **한계:** 명시적 부등식 제약($p_{\min} \le p_k \le p_{\max}$)을 직접 보장하지 못하므로, 강한 외란 시 ZMP가 지지 다각형을 벗어날 수 있습니다.

---

## 5. Trajectory-Free 선형 MPC (Wieber, 2006)

강한 외란과 지지 다각형 제약을 명시적으로 다루기 위해 **Wieber (2006)**는 미래 $N$ 스텝을 이산 예측 행렬로 묶은 **이차 계획법(QP)**을 정식화합니다.

$$\mathbf{P}_k = \mathbf{P}_x \mathbf{x}_k + \mathbf{P}_u \mathbf{U}_k, \qquad \mathbf{X}_k = \mathbf{S}_x \mathbf{x}_k + \mathbf{S}_u \mathbf{U}_k$$

최적화 문제:

$$\min_{\mathbf{U}_k} \; \frac{1}{2} \left\| \mathbf{P}_k - \mathbf{P}^{\text{ref}}_k \right\|_{\mathbf{Q}}^2 + \frac{1}{2} \left\| \mathbf{U}_k \right\|_{\mathbf{R}}^2$$

$$\text{subject to} \quad \mathbf{P}^{\min}_k \le \mathbf{P}_x \mathbf{x}_k + \mathbf{P}_u \mathbf{U}_k \le \mathbf{P}^{\max}_k$$

- **핵심 파라미터:**
  - 샘플링 주기 $\Delta t = 0.02\text{–}0.05\ \text{s}$ (20–50 Hz 상위 MPC) + 하위 1 kHz 보간
  - 예측 지평 $N = 15\text{–}30$ (`0.75–1.5 s`, 약 1–2 보폭)
  - 가중치 비율 $R / Q$: 보통 $10^{-6} \sim 10^{-4}$ (낮을수록 ZMP 정밀 추종, 높을수록 CoM 저크가 부드러움)
- **완전마비 외골격 적용 포인트:** **발 위치 자체를 최적화 변수에 포함**하면, 예기치 않은 외란이 들어올 때 로봇이 착지 위치를 스스로 수정해 넘어짐을 방지할 수 있습니다.
- **실행 검증 참고:** [`scripts/balance_and_mpc.py`](../scripts/balance_and_mpc.py)는 외부 솔버 없이 순수 Python 표준 라이브러리만으로 투영 경사법(Projected Gradient) 기반 박스 제약 ZMP-MPC를 구현해 제약 만족 여부를 검증합니다.

---

## 6. 유각기 발 궤적 생성 (Quintic Spline)

지면 충돌과 관절 토크 충격(jerk)을 막기 위해 위치·속도·가속도 경계 조건(시작/끝 속도·가속도 = 0)을 만족하는 **5차 다항식 스플라인**을 사용합니다.

정규화 시간 $\tau = t / T_{\text{swing}} \in [0, 1]$에서:

$$s(\tau) = 10\tau^3 - 15\tau^4 + 6\tau^5$$

- 수평 발 궤적: $x_{\text{foot}}(\tau) = x_0 + (x_f - x_0)\,s(\tau)$
- 수직 여유고 궤적(대칭 종 모양): $z_{\text{foot}}(\tau) = h_{\text{clear}} \cdot 16\tau^2(1-\tau)^2$ (또는 `sin^2(πτ)` 프로파일)
- 장애물/계단 환경에서는 상단 여유고 $h_{\text{clear}}$를 최소 `+3–5 cm` 이상 추가 확보합니다.

---

## 7. 상위 상태 머신 (Sit-to-Stand / Autonomous Docking / Walk)

완전마비 로봇은 보행 외 상태 전환의 안전성이 사고를 좌우합니다:

```text
[IDLE / DOCKED] ──(자세 확인 & 스트랩 잠금 센서 OK)──▶ [SEATED]
       ▲                                                │
       │                                          (기립 명령)
   (도킹 완료)                                          ▼
[AUTO_APPROACH]* ◀──(하차 명령)── [STANDING] ◀── [SIT_TO_STAND]
                                    │   ▲
                            (보행 시작) (정지/양하지 지지 완료)
                                    ▼   │
                               [WALKING (L_SS ↔ DS ↔ R_SS)]
```
*\*자율 접근·전면 착용 도킹 모드는 비전/라이다 장애물 회피와 초저속 강성 제한을 별도 적용.*

---

## 8. 흔한 실패 모드

1. **CoM 높이 $z_c$ 변동 무시:** 앉기→서기 전환이나 계단 보행에서는 $\dot{z}_c, \ddot{z}_c \neq 0$이므로 LIPM 가정($z_c = \text{const}$)이 깨집니다. 반드시 $(g + \ddot{z}_c)/(z_c - z_p)$ 형태의 가변 높이 모델 또는 전신 역동역학으로 전환해야 합니다.
2. **측면(관상면) ZMP 마진 부족:** 인간 외골격은 전후보다 좌우 지지폭이 좁아 낙상이 측면에서 더 빈번합니다. 이중 지지기(DS) 비중을 확보하고 측방 발폭(step width) 여유를 설계합니다.
3. **착지 충격으로 인한 MPC 발산:** 유각발이 예상보다 일찍 지면에 닿으면(early contact) 실제 ZMP가 점프합니다. 접촉 감지(FSR/IMU 충격) 시 즉시 상태 머신 위상을 전이시키고 MPC를 재초기화합니다.
