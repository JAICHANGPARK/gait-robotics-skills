# 01. BLDC FOC 모터 드라이브, 듀얼 엔코더 및 하드웨어 STO

보행 로봇의 투명성(backdrivability)·저소음·정밀 토크 제어는 **20–40 kHz Field-Oriented Control (FOC)** 전류 루프와 **듀얼 절대 엔코더** 설계에서 결정됩니다.

---

## 1. d-q 좌표계 FOC 전류 제어 (PMSM)

3상 상전류 $(i_a, i_b, i_c)$를 Clarke → Park 변환으로 회전자 동기 좌표계 $(i_d, i_q)$로 변환한 뒤 제어합니다.

### 전자기 토크 및 전압 방정식 (Surface PMSM, $L_d = L_q = L$)
$$\tau_e = \frac{3}{2} p \psi_f i_q = K_t i_q$$

$$v_d = R i_d + L \frac{di_d}{dt} - \omega_e L i_q, \qquad v_q = R i_q + L \frac{di_q}{dt} + \omega_e (L i_d + \psi_f)$$

- $p$: 극쌍수(pole pairs), $\psi_f$: 영구자석 쇄교자속(`Wb`), $\omega_e = p \omega_m$: 전기 각속도(`rad/s`).
- **목표 전류 대역폭 $\omega_c$ 기반 PI 이득(Pole-Zero Cancellation):**
  $$K_p = L \cdot \omega_c, \qquad K_i = R \cdot \omega_c$$
  (예: 20 kHz 루프에서 $\omega_c = 2\pi \cdot 500\text{ rad/s}$ → $\Delta t \cdot \omega_c \approx 0.16 \ll 1$, 안정적 수렴)
- **전압 원(Voltage Circle) 포화 & Anti-Windup:**
  SVPWM 선형 영역의 최대 전압 크기:
  $$\sqrt{v_d^2 + v_q^2} \le \frac{V_{\text{bus}}}{\sqrt{3}}$$
  포화 시 벡터 크기를 비율 축소하고 적분기(integrator) 업데이트를 중단(clamping/back-calculation)해야 감속·고속 전환 시 오버슈트를 막을 수 있습니다.

---

## 2. 전류 센싱 및 PWM 주파수 선택

| 센싱 방식 | 장점 | 단점 / 설계 팁 |
| :--- | :--- | :--- |
| **인라인 션트 (In-line Shunt)** | PWM 듀티비 무관 연속 전류 측정 가능 | 고내압·고CMRR 전류 증폭기 필요 |
| **로우사이드 션트 (Low-side Shunt)** | 저비용, 회로 단순 | `95%+` 고속 듀티비에서 샘플링 창(window) 축소 → 최대 듀티 제한 필요 |

- **PWM 주파수:** 일상 보행 보조기(저소음)에서는 가청 대역(`20 kHz`)을 넘는 **`24–40 kHz`**를 사용해 고주파 스위칭 휘파람 소음을 제거합니다.

---

## 3. 듀얼 엔코더(Dual Encoder) 및 코깅 보상

| 엔코더 위치 | 해상도 권장 | 핵심 역할 |
| :--- | :--- | :--- |
| **모터 측 (Rotor)** | 14–17 bit 절대치 (자기식/광학식) | FOC 정류(commutation), 속도 추정, 코깅 토크 룩업 테이블 보상 |
| **출력 측 (Joint Output)** | 14–17 bit 절대치 | 기어 백래시(backlash)·벨트 슬립 검출, **SEA 스프링 변위($\theta_m/N - \theta_{\text{out}}$) 기반 토크 측정**, 영점 재보정 생략 |

- **코깅 토크(Cogging Torque) 보상:** 무부하 상태에서 모터 회전자 각도별 전류 리플을 캘리브레이션해 피드포워드 보정 테이블(`256–1024 pts`)로 저장하면 QDD 투명 모드에서 손가락 끝으로 돌려도 걸림이 느껴지지 않습니다.

---

## 4. 하드웨어 STO 및 유지 브레이크(Holding Brake) 구동

- **STO (Safe Torque Off):** MCU 펌웨어가 멈춰도 비상정지(E-Stop) 버튼이나 독립 하드웨어 워치독이 게이트 드라이버의 `EN/HI-LO` 전원을 물리적으로 차단.
- **완전마비 유지 브레이크:** Normally-Closed 전자식 브레이크 코일 사용(`24 V` 인가 후 홀딩 시 PWM `30–50%` 듀티로 낮춰 발열·전력 절감).

---

## 5. 실행 검증 코드
- [`scripts/foc_current_loop_sim.py`](../scripts/foc_current_loop_sim.py): 이산 d-q PMSM 전류 제어 루프, SVPWM 전압 원 포화, 회생 제동 브레이크 초퍼 비교 `--demo`.
