# 02. 센서 융합 및 연속 보행 위상 추정 (Perception & Gait Phase Estimation)

로봇이 환자의 보행을 자연스럽게 보조하려면 이산적인 유한상태머신(FSM)만으로는 부족합니다. 속도 변화·일시 정지·비대칭 병적 보행에 대응하는 **연속 보행 위상($\phi \in [0, 1)$)** 추정과 **병적 이벤트 검출(HS/TO, MTC, FOG)** 파이프라인을 다룹니다.

---

## 1. 센서 전처리 파이프라인

### 1.1 IMU 자세 추정: Madgwick 필터 & 제약 EKF
**Madgwick et al. (2011)** 경사하강법 필터는 쿼터니언 $\mathbf{q}$에 대해 자이로 적분과 가속도계(선택적으로 지자기계) 보정 항을 결합합니다.

$$\dot{\mathbf{q}}_{\text{est}, t} = \dot{\mathbf{q}}_{\omega, t} - \beta \frac{\nabla f(\mathbf{q}_{\text{est}, t-1}, \mathbf{a}_t)}{\|\nabla f(\mathbf{q}_{\text{est}, t-1}, \mathbf{a}_t)\|}$$

- **튜닝 파라미터 $\beta$:** 일반적으로 `0.033–0.1` rad/s. 자이로 드리프트가 크면 증가, 보행 중 충격 가속도가 심하면 감소시킴.
- **기구학 제약 EKF/UKF:** 하지 세그먼트(허벅지·종아리)는 무릎을 힌지 관절로 공유한다는 제약($\mathbf{v}_{\text{knee, thigh}} = \mathbf{v}_{\text{knee, shank}}$)을 측정 모델에 포함해 지자기 간섭이 심한 병원 실내에서도 Yaw 드리프트를 억제합니다.

### 1.2 sEMG(표면 근전도) 전처리
골격근의 전기적 활성화는 실제 기계적 토크 발생보다 **30–100 ms 선행(Electromechanical Delay, EMD)**하므로 의도 기반 보조에 핵심적입니다.

```text
Raw sEMG (1–2 kHz)
  → 1. Bandpass Filter (20–450 Hz, 4th-order Butterworth) — 모션 아티팩트·고주파 노이즈 제거
  → 2. Notch Filter (50 or 60 Hz) — 전원선 간섭 제거
  → 3. Full-wave Rectification |x(t)|
  → 4. Low-pass Envelope (2–6 Hz) 또는 RMS Sliding Window (50–150 ms)
  → 5. Normalization (MVC 또는 최대 동적 보행 피크 대비 [0, 1])
```

- **대상 근육(하지 기준):** `Rectus Femoris`(고관절 굴곡/무릎 신전), `Biceps Femoris`(무릎 굴곡/고관절 신전), `Tibialis Anterior`(발목 배측굴곡, 족하수 핵심), `Gastrocnemius / Soleus`(저측굴곡 추진력).
- **병적 보행 주의:** 편마비 환자는 비정상 공동수축(co-contraction)과 경직성 방전으로 인해 단순 MVC 정규화가 어렵습니다. **준정상 보행 시 95th percentile 동적 피크 정규화**가 더 안정적입니다.

### 1.3 압력 인솔 / FSR 융합
- 뒤꿈치(Heel)와 전족부(Metatarsal/Toe) FSR 신호는 보행 주기 시작(IC)과 종료(TO)의 지면 기준값(ground truth)을 제공합니다.
- 히스테리시스(Hysteresis) 임계값(예: 접지 `> 0.15 BW`, 이격 `< 0.08 BW`)을 두어 발끌림·경계 떨림으로 인한 채터링(chattering)을 방지합니다.

---

## 2. 연속 보행 위상 추정 알고리즘

### 2.1 적응 주파수 진동자 (Adaptive Frequency Oscillator, AFO)
**Ronsse et al. (2011)**이 제시한 AFO는 추가 캘리브레이션 없이 주기적 관절 각도(예: 고관절 시상면 각도 $y(t)$)의 **위상 $\phi$, 기본 각주파수 $\omega$, 푸리에 계수 $\alpha_k, \beta_k$**를 실시간 동기화합니다. (확장 응용: Qian et al., 2022)

추정 신호 및 오차:

$$\hat{y}(t) = \alpha_0 + \sum_{k=1}^{K} \left[\alpha_k \cos(k\phi) + \beta_k \sin(k\phi)\right], \qquad e(t) = y(t) - \hat{y}(t)$$

동역학 업데이트 법칙:

$$\dot{\phi} = \omega + \nu_\phi \cdot e(t) \cdot \cos(\phi)$$

$$\dot{\omega} = \nu_\omega \cdot e(t) \cdot \cos(\phi)$$

$$\dot{\alpha}_0 = \eta \cdot e(t), \qquad \dot{\alpha}_k = \eta \cdot e(t) \cos(k\phi), \qquad \dot{\beta}_k = \eta \cdot e(t) \sin(k\phi)$$

- **실제 구현 부호 주의:** 위상 오차 항의 부호는 $\hat{y}$ 정의($\sin(\phi)$ vs $\cos(\phi)$)에 따라 `−sin(φ)` 또는 `+cos(φ)`로 정합되어야 수렴합니다. 본 리포지토리의 [`scripts/gait_phase_estimator.py`](../scripts/gait_phase_estimator.py)는 표준 gradient-descent 결합 항 $\frac{\partial \hat{y}}{\partial \phi} = \sum_k k(-\alpha_k \sin k\phi + \beta_k \cos k\phi)$를 기반으로 안정적으로 위상·주파수 동기화를 수행하며, 음수 주파수 방지를 위해 $\omega \in [\omega_{\min}, \omega_{\max}]$ 클램프를 적용합니다.
- **권장 튜닝 범위:**

| 파라미터 | 역할 | 일반적 시작값 | 주의사항 |
| :--- | :--- | :--- | :--- |
| 고조파 수 $K$ | 비정현 보행 파형 근사 | `3` (단순), `5` (정밀) | 너무 크면 과적합·위상 지연 |
| $\nu_\phi$ | 위상 추종 이득 | `2.0 – 5.0` | 크면 노이즈에 민감 |
| $\nu_\omega$ | 주파수 적응 이득 | `0.5 – 2.0` | 크면 발걸음마다 $\omega$ 진동 |
| $\eta$ | 진폭·오프셋 학습률 | `1.0 – 3.0` | 급정거 시 오프셋 잔류 주의 |

- **한계(Failure Mode):** 갑작스러운 정지·회전·후진 또는 심한 실조/간헐적 정지 보행(FOG)에서는 발진기가 관성으로 계속 회전합니다. 반드시 **움직임 에너지 게이트(`|q_dot| < eps` 시 위상 정지)** 또는 **Heel-Strike 위상 리셋**과 병행해야 합니다.

### 2.2 홀로노믹 / 통합 위상 변수 (Holonomic Phase Variable)
**Villarreal, Poonawala & Gregg (2016)** 및 **Villarreal, Quintero & Gregg (2017)**는 시간($t$)이나 진동자 대신 **신체의 단조 기하 상태(허벅지 각도 $q_h$ 및 각속도 $\dot{q}_h$의 위상 평면)**로 위상을 정의합니다.

$$\phi_{\text{raw}}(t) = \operatorname{atan2}\!\left(-\frac{\dot{q}_h(t) - \dot{q}_{h0}}{\omega_0},\; q_h(t) - q_{h0}\right)$$

$$\phi(t) = \frac{\phi_{\text{raw}}(t) \bmod 2\pi}{2\pi} \in [0, 1)$$

- **핵심 장점:** 사용자가 멈추면 위상도 즉시 멈추고, 뒤로 걸으면 위상도 역방향으로 흐르며, **갑작스러운 외란(perturbation) 후 즉시 재동기화**됩니다.
- **불완전 편마비(Stroke) 확장 — 건측-환측 위상 융합(Contralateral Phase Fusion):**
  - 환측 다리의 위상 평면이 찌그러진 경우, 건측(건강한 쪽) 허벅지 위상 $\phi_{\text{contra}}$를 `0.5` 오프셋(`(φ_contra + 0.5) mod 1`)해 가중 융합합니다:
  $$\phi_{\text{fused}} = \text{wrap}_{[0,1)}\!\left(\text{circular\_blend}(\phi_{\text{ipsi}},\, \phi_{\text{contra}} + 0.5;\, w)\right)$$
  - 반드시 선형 평균이 아닌 **원형 평균(circular mean, $\operatorname{atan2}(\sum w \sin 2\pi\phi, \sum w \cos 2\pi\phi)$)**을 사용해야 `0.99`와 `0.01` 경계 랩어라운드 버그를 막을 수 있습니다.

### 2.3 심층 시계열 모델 (비정형 병적 보행)
심한 편마비·뇌성마비·척수손상에서는 해석적 모델이 깨지므로 경량 시계열 모델을 적용합니다.
- **모델 후보:** Causal **TCN**(Temporal Convolutional Network, 추론 지연 `< 2 ms`), **GRU/LSTM**, 경량 **Transformer**.
- **출력 설계:** 연속 각도 $\phi$를 직접 회귀하면 `0 ↔ 1` 경계에서 손실이 폭주하므로, 반드시 **$(\sin 2\pi\phi,\, \cos 2\pi\phi)$ 단위 벡터 2채널**로 회귀하고 $\operatorname{atan2}$로 복원합니다.
- **도메인 일반화:** 건강한 성인 데이터로만 학습된 모델은 병적 보행에서 위상 RMSE가 크게 악화됩니다. 속도 스케일링, 관절 비대칭 주입, 노이즈/센서 드롭아웃 증강을 반드시 포함해야 합니다.

---

## 3. 병적 보행 이벤트 검출 알고리즘

### 3.1 Zeni 기구학적 HS / TO 검출
발목/발끝의 **골반 상대 전후 위치($x_{\text{rel}} = x_{\text{foot}} - x_{\text{pelvis}}$)**에서:
- **Heel Strike (HS):** $x_{\text{rel}}$의 **국소 극댓값(local maximum)** (앞으로 가장 멀리 나간 순간)
- **Toe Off (TO):** $x_{\text{rel}}$의 **국소 극솟값(local minimum)** (뒤로 가장 멀리 빠진 순간)
- 최소 주기 간격(refractory period, 예: `0.25 s`)을 적용해 다중 오검출을 차단합니다.

### 3.2 최소 발끝 여유고 (Minimum Toe Clearance, MTC) 트리거
- 중간 유각기(MSw, 75–87%) 구간에서 발끝 높이의 국소 극솟값이 **MTC**입니다.
- 정상 성인 평균은 약 `1.5–2.0 cm` 수준이며, `MTC < 1.2–1.5 cm` 또는 지속 감소 추세면 **족하수(Foot Drop) / 걸려 넘어짐 위험 플래그**를 발생시켜 발목 배측굴곡(DF) 보조 토크를 증폭합니다.

### 3.3 파킨슨 보행동결 (FOG) 스펙트럼 동결 지수 (Freeze Index)
정강이(shank) 전후방 가속도 신호의 2–4초 슬라이딩 윈도우에서 전력 스펙트럼 밀도(PSD) 비율을 계산합니다:

$$\text{FI} = \frac{\int_{3\,\text{Hz}}^{8\,\text{Hz}} P(f)\,df}{\int_{0.5\,\text{Hz}}^{3\,\text{Hz}} P(f)\,df}$$

- 정상 보행 주파수는 `0.5–3 Hz` 대역에 집중되어 **$\text{FI} < 1.0\text{–}1.5$**.
- FOG 발생 시 다리 떨림이 `3–8 Hz` 대역으로 이동해 **$\text{FI} > 2.0\text{–}3.0$**으로 급증합니다.
- 오탐 방지를 위해 **최소 지속 시간(예: `0.5–1.0 s`) + 낮은 이동 속도** 조건을 함께 묶어 큐잉(리드미컬 토크 넛지/청각 신호) 또는 안전 정지를 트리거합니다.

---

## 4. 위상 추정 방법 선택 가이드

| 상황 | 권장 추정기 | 이유 |
| :--- | :--- | :--- |
| 규칙적 트레드밀/평지 보행, 속도 변화 완만 | **AFO** | 주파수 자동 추적, 부드러운 위상, 적은 연산량 |
| 빈번한 멈춤·시작·계단·외란 | **홀로노믹 위상 변수** | 정지/후진에 즉각 반응, 드리프트 없음 |
| 뇌졸중 편마비 (좌우 비대칭 큼) | **건측-환측 위상 융합** | 건측의 안정적 리듬을 환측 타이밍 기준으로 활용 |
| 중증 복합 병적 보행 (CP, AIS C 등) | **TCN/GRU ($\sin/\cos$ 출력) + FSR 보정** | 비선형·비주기 패턴 대응 |
| 파킨슨 환자 보행동결 모니터링 | **FOG Freeze Index + 위상 변수** | 동결 떨림 조기 감지 및 큐잉 전환 |

---

## 5. 실행 검증 코드
- [`scripts/gait_phase_estimator.py`](../scripts/gait_phase_estimator.py): AFO, 홀로노믹/건측융합 위상 변수, Zeni HS/TO, DFT 기반 FOG Freeze Index 구현 및 `--demo` 검증.
