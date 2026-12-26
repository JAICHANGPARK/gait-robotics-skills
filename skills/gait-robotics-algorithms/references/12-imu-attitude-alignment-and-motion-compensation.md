# 12. IMU 자세 추정, PCB 장착 오차 보정, 충격 거부 Madgwick, ZUPT 및 몸통 기울어짐 보상

실제 보행 로봇의 골반·허리·종아리 PCB에 **6/9축 IMU**를 부착하면 이론과 달리 4가지 오차가 반드시 발생합니다: **(1) PCB 장착 기울어짐(`5~20°`)**, **(2) 보행 착지(Heel-Strike) `2~4 g` 충격 가속도 스파이크**, **(3) 자이로 온도 바이어스 드리프트**, **(4) 몸통 전후·좌우 흔들림(Trunk Sway)**. 본 문서는 이를 소프트웨어적으로 실시간 보정하고 **Zero-heap C++20/C99 펌웨어**로 내보내는 표준 파이프라인을 정리합니다.

---

## 1. PCB/센서 장착 오차 자동 정렬 (`Sensor-to-Body`, $R_{sb} \in SO(3)$)

정지 기립 중 가속도계 평균으로 중력 축(REP-103 `+Z` 상방)을 구하고, 필요 시 기능적 굴곡(시상면 피칭) 자이로 평균 벡터로 좌측 축(`+Y`)을 Gram-Schmidt 직교화합니다.

$$\mathbf{z}_b = \frac{\bar{\mathbf{a}}_s}{\|\bar{\mathbf{a}}_s\|}, \qquad \mathbf{y}_b = \text{norm}\!\left(\bar{\boldsymbol{\omega}}_{\text{flex}} - (\bar{\boldsymbol{\omega}}_{\text{flex}} \cdot \mathbf{z}_b)\mathbf{z}_b\right), \qquad \mathbf{x}_b = \mathbf{y}_b \times \mathbf{z}_b$$

$$R_{sb} = \begin{bmatrix} \mathbf{x}_b^T \\ \mathbf{y}_b^T \\ \mathbf{z}_b^T \end{bmatrix}, \qquad \mathbf{v}_{\text{body}} = R_{sb}\,\mathbf{v}_{\text{sensor}}$$

- `R_sb`는 항상 $R_{sb}^T R_{sb} = I$, $\det(R_{sb}) = +1$을 만족해야 합니다.
- 굴곡 동작 샘플이 없을 때는 센서 `+X` 축의 수평 투영을 전방 기준(`x_b`)으로 사용합니다.

---

## 2. 충격 거부형 Madgwick 쿼터니언 필터 (Shock-Gated Accel Blending)

보행 착지 순간 가속도 크기 $\|\mathbf{a}\|/g$가 `1.0`에서 크게 벗어나면(`2~4 g`), 일반 Madgwick 필터는 **충격을 중력으로 착각해 Roll/Pitch가 순간적으로 튑니다.** 본 구현은 적응형 게이팅을 적용합니다:

$$\beta_{\text{eff}} = \begin{cases} \beta_{\text{nom}}, & \delta_a \le \delta_{\text{low}} \;(0.15\,g) \\ \beta_{\min}, & \delta_a \ge \delta_{\text{high}} \;(0.35\,g) \\ \text{linear lerp}, & \text{otherwise} \end{cases} \qquad \delta_a = \left|\frac{\|\mathbf{a}\|}{g} - 1\right|$$

- 모든 입력에 `NaN`/`Inf` 가드를 적용하고, 매 스텝 쿼터니언을 정규화($\|\mathbf{q}\| = 1$)합니다.

---

## 3. 온라인 자이로 바이어스 보정 + 입각기 ZUPT

정지/입각기 조건(`stance_zupt=True` 또는 $\|\boldsymbol{\omega}\| < 0.12\text{ rad/s}$ 및 $|\|\mathbf{a}\|-g| < 0.08\,g$)에서:
- 자이로 바이어스 EMA 업데이트: $\hat{\mathbf{b}}_g \leftarrow (1-\alpha)\hat{\mathbf{b}}_g + \alpha\,\boldsymbol{\omega}_{\text{body}}$
- 적분 선속도 강제 영점화: $\mathbf{v} \leftarrow \mathbf{0}$ (이차 위치 드리프트 차단)

---

## 4. 몸통 기울어짐(Trunk Pitch/Roll) 실시간 안정화 보정 토크

불감대(Deadband: Pitch `±1.5°`, Roll `±1.0°`)를 적용해 정상 미세 흔들림에는 개입하지 않고, 과도 기울어짐 시에만 **IEC 80601-2-78** 안전 클램프 + 슬루율 제한 내에서 복원 토크를 출력합니다:

$$\tau_{\text{hip,pitch}} = \text{clip}\!\left(-K_{p,p}\,e_{\text{pitch}} - K_{d,p}\,\omega_y,\; -\tau_{\max}, +\tau_{\max}\right)$$
$$\tau_{\text{hip,roll}} = \text{clip}\!\left(-K_{p,r}\,e_{\text{roll}} - K_{d,r}\,\omega_x,\; -\tau_{\max}, +\tau_{\max}\right)$$

---

## 5. 하드웨어 배치 권장 (Skill #5 / #6 연계)
- 골반/허리 IMU는 가능한 **L5/S1 질량중심 부근**에 배치하고, 고무 댐퍼 마운트로 고주파 기어 진동을 감쇠합니다.
- SPI DMA **`500–1000 Hz`** + 전용 LDO/페라이트 비드 전원 분리를 유지하고, 발목/발 Rigid-Flex IMU는 [`ankle_foot_contact_fusion.py`](../scripts/ankle_foot_contact_fusion.py)와 결합합니다.
