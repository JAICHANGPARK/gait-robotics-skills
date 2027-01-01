# 01. 라그랑지안 동역학, Computed Torque Control (CTC) 및 투명 모드

고성능 능동 제어 소프트웨어는 단순 PID가 아니라 **로봇 다리 자체의 관성·코리올리·중력·마찰을 수학적으로 상쇄**하는 모델 기반 제어에서 시작합니다.

---

## 1. 시상면 2자유도(고관절·슬관절) 라그랑지안 운동방정식

$$M(q)\ddot{q} + C(q,\dot{q})\dot{q} + G(q) + F_f(\dot{q}) = \tau_{\text{act}} + \tau_{\text{human}} + J^T F_{\text{ext}}$$

여기서 $q = [q_1, q_2]^T$ (대퇴 절대/상대 피치, 무릎 상대 굴곡 각도, `rad`):

### 질량 행렬 $M(q)$ (대칭 양의 정부호)
보조 상수:
$$\alpha = I_1 + I_2 + m_1 l_{c1}^2 + m_2 (l_1^2 + l_{c2}^2), \qquad \beta = m_2 l_1 l_{c2}, \qquad \delta = I_2 + m_2 l_{c2}^2$$

$$M(q) = \begin{bmatrix} \alpha + 2\beta \cos q_2 & \delta + \beta \cos q_2 \\ \delta + \beta \cos q_2 & \delta \end{bmatrix}$$

### 코리올리·원심력 벡터 $C(q,\dot{q})\dot{q}$
크리스토펠 기호(Christoffel symbols)에서 유도($\dot{M} - 2C$ 반대칭 성질 만족):

$$C(q,\dot{q})\dot{q} = \begin{bmatrix} -\beta \sin q_2 \cdot (2\dot{q}_1 \dot{q}_2 + \dot{q}_2^2) \\ \beta \sin q_2 \cdot \dot{q}_1^2 \end{bmatrix}$$

### 중력 벡터 $G(q)$ ($q_1 = 0$ 수직 하방 정지 기준)
$$G(q) = \begin{bmatrix} (m_1 l_{c1} + m_2 l_1) g \sin q_1 + m_2 l_{c2} g \sin(q_1 + q_2) \\ m_2 l_{c2} g \sin(q_1 + q_2) \end{bmatrix}$$

### 매끄러운 마찰 모델 $F_f(\dot{q})$
불연속 `sign()` 떨림(chattering)을 막기 위해 `tanh`로 평활화:

$$F_{f,i}(\dot{q}_i) = b_i \dot{q}_i + \tau_{c,i} \tanh\!\left(\frac{\dot{q}_i}{v_0}\right)$$

---

## 2. Computed Torque Control (CTC, 완전마비 고정밀 궤적 추종)

$$e = q_d - q, \qquad \dot{e} = \dot{q}_d - \dot{q}$$

$$\tau_{\text{act}} = M(q)\left(\ddot{q}_d + K_d \dot{e} + K_p e\right) + C(q,\dot{q})\dot{q} + G(q) + F_f(\dot{q})$$

- **선형화 오차 동역학:** 모델이 정확하면 $\ddot{e} + K_d \dot{e} + K_p e = 0$으로 **전체 가동범위에서 균일한 임계 감쇠($K_d = 2\sqrt{K_p}$)** 특성을 얻습니다.
- **실무 주의:** 불완전마비 환자에게 큰 $K_p$의 CTC를 쓰면 **Slacking**을 유발하므로, 불완전마비에서는 $K_p$를 낮추거나 데드존·AAN 적응을 결합합니다.

---

## 3. 영토크 투명 모드 (Zero-Torque Transparency)

$$\tau_{\text{act}} = \gamma_g \hat{G}(q) + \gamma_f \hat{F}_f(\dot{q}) + \alpha_{\text{inert}} \hat{M}(q)\ddot{q}$$

- **수동성(Passivity) 한계:** 관성 보상 $\alpha_{\text{inert}}$를 `1.0`에 가깝게 올리면 센서 지연·노이즈와 결합해 양의 피드백 발진이 발생합니다. 실무에서는 **`α_inert < 0.7`**(보통 `0.0–0.5`), **마찰 보상 `γ_f ≈ 0.7–0.85`**로 제한합니다.

---

## 4. 실행 검증 코드
- [`scripts/active_leg_dynamics_ctc.py`](../scripts/active_leg_dynamics_ctc.py): 2자유도 시상면 다리 $M, C, G, F_f$, 순동역학 적분, CTC 추종 RMSE 및 투명 모드 중력 상쇄 검증 `--demo`.
