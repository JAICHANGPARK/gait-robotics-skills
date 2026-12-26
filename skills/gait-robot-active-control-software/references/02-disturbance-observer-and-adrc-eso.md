# 02. 외란 관측기(DOB) 및 능동 외란 제거 제어(ADRC / Linear ESO)

실제 보행 로봇에서는 환자 체격 변동, 커프 슬립, 기어 마찰 변화, 경직(spasticity) 때문에 모델 오차가 필연적으로 발생합니다. **DOB(Ohnishi, 1996; Kong et al., 2009/2012)**와 **Linear ESO/ADRC(Han, 2009)**는 고가의 6축 힘/토크 센서 없이도 총 외란(인간 상호작용 토크 포함)을 실시간 추정·보상합니다.

---

## 1. 속도형 외란 관측기 (Velocity-Form Disturbance Observer, DOB)

공칭 1자유도 플랜트 $J_n \ddot{q} + b_n \dot{q} = u + d_{\text{ext}}$에서 **가속도 수치 미분 노이즈를 완전히 피하는 속도형 상태변수 구현**:

$$\dot{z} = -\omega_q z + \omega_q \left(u + \omega_q J_n \dot{q} - b_n \dot{q}\right)$$

$$\hat{d}_{\text{ext}} = \omega_q J_n \dot{q} - z$$

라플라스 변환 검증:

$$\hat{D}(s) = \frac{\omega_q}{s + \omega_q}\left(J_n s^2 Q(s) + b_n s Q(s) - U(s)\right) = Q(s)\,D_{\text{ext}}(s)$$

- **Q-필터 차단 주파수 $f_q = \omega_q / (2\pi)$ 선정:**
  - 너무 낮으면(`1–3 Hz`): 마찰·인간 토크 응답 지연.
  - 너무 높으면(`> 50 Hz`): 엔코더 속도 노이즈 증폭 및 기어/링크 구조 공진 여기.
  - **권장 범위:** 외골격에서 **`10–30 Hz`**.
- **2가지 활용법:**
  1. **완전마비 강건 추종:** `u = u_nom - d_hat` (외란 즉시 상쇄).
  2. **불완전마비 센서리스 상호작용 추정:** `tau_human_est ≈ d_hat` (F/T 센서 없이 투명/순응 모드 구현 — **Kong, Bae & Tomizuka, 2009**).

---

## 2. 3차 선형 확장 상태 관측기 (Linear ESO / ADRC, Han 2009)

총 외란 가속도 $d_a = (d_{\text{ext}} - b \dot{q} - G(q)) / J_n$를 **3번째 확장 상태($z_3$)**로 두고 위치 $q$와 입력 $u$만으로 추정합니다:

$$\dot{z}_1 = z_2 + \beta_1 (q - z_1)$$
$$\dot{z}_2 = z_3 + b_0 u + \beta_2 (q - z_1)$$
$$\dot{z}_3 = \beta_3 (q - z_1)$$

여기서 $b_0 = 1 / J_n$이며, **단일 대역폭 파라미터 $\omega_o$ 극배치(Bandwidth Parameterization)**:

$$\beta_1 = 3\omega_o, \qquad \beta_2 = 3\omega_o^2, \qquad \beta_3 = \omega_o^3$$

ADRC 피드백 제어 법칙:

$$u = J_n \left[ K_p (q_d - z_1) + K_d (\dot{q}_d - z_2) - z_3 \right]$$

- **강점:** 튜닝 파라미터가 사실상 **관측기 대역폭 $\omega_o$ 하나**뿐이며, 비선형 마찰·불확실한 환자 질량·갑작스러운 경직을 하나의 총외란(total disturbance)으로 묶어 실시간 상쇄합니다.

---

## 3. Fictitious Gain 기반 외골격 결합 제어 (Kong & Tomizuka, 2009)
- DOI: `10.1109/TMECH.2009.2032685`
- 인간과 로봇의 동적 결합을 반영해, 과도한 모델링 없이도 인간 모델의 가상 이득(fictitious gain) 원리로 안정성과 투명성을 동시에 확보하는 대표 외골격 이론입니다.

---

## 4. 실행 검증 코드
- [`scripts/dob_and_eso_observer.py`](../scripts/dob_and_eso_observer.py): 미지의 `+8.0 Nm` 인간 외란 토크 주입 시 속도형 DOB 및 3차 Linear ESO 추정 오차 `< 5%` 검증 `--demo`.
