# 08. 완전마비(SCI AIS A/B) 전신 12자유도 아키텍처 및 환자 맞춤형 인체 치수 공학

**완전마비 환자**는 스스로 걷거나 체중을 지탱할 수 없으므로 발목·무릎·고관절 단관절 보조기와 달리 **허리/체간 · 골반 · 양측 고관절(3DOF) · 대퇴 · 슬관절(1DOF) · 하퇴 · 족관절(2DOF) · 발판**이 하나로 통합된 **전신 12자유도(양측 각 6DOF) 폐루프 시스템**으로 설계해야 합니다.

---

## 1. 부위별 공학적 역할 및 핵심 파라미터 (12-DOF 구조)

| 신체 부위 | 핵심 치수 파라미터 | 기구·자유도 역할 | 직접 결정하는 제어/물리량 |
| :--- | :--- | :--- | :--- |
| **허리 / 체간 (Waist / Trunk)** | `trunk_height_m`, `mass_kg` | 전신 질량의 약 `~50%` 차지, 흉요추 하네스로 상체 기울기 제어 및 배터리/제어기 탑재 | 합성 무게중심 높이 **$z_c$**, 고유진동수 **$\omega_n = \sqrt{g/z_c}$** |
| **골반 (Pelvis)** | `pelvis_width_m` ($W_p$) | 양측 고관절 간격 결정, 좌우 체중 이동 기준 프레임 | 측방(Y) ZMP 스윙 폭, **고관절 Roll 토크** $\tau_{\text{hip,roll}} \approx (m_{\text{trunk}}+m_{\text{swing}}) g \frac{W_p}{2}$ |
| **고관절 (Hip, 3DOF)** | `hip_height_m` | **Pitch** (보폭/굴신), **Roll** (골반 수평·체중이동), **Yaw** (방향 전환) | 보폭 한계, 좌우 균형 안정성 |
| **대퇴 / 슬관절 (Thigh / Knee, 1DOF)** | `thigh_len_m` ($L_t$) | 입각기 체중 지지 신전, 유각기 발끝 여유고(MTC) 확보 | 대퇴 굽힘 모멘트 $M_b = F \cdot L_t$, IK 도달 영역 |
| **하퇴 (Shank)** | `shank_len_m` ($L_s$) | 대퇴와 짝을 이뤄 지면 도달 거리·무릎 높이 결정 | 유각기 관성 모멘트 $I \propto m L_s^2$ |
| **족관절 / 발판 (Ankle 2DOF + Foot)** | `ankle_height_m`, `foot_len_m` ($L_f$), `foot_width_m` ($W_f$) | **Pitch** (착지/추진), **Roll** (측방 미세 CoP 제어) | **전후(X)·좌우(Y) ZMP 지지 다각형 면적**, 정밀 균형 여유 |

> **핵심 설계 교훈:** 환자마다 `height_m`만 맞추는 것으로는 부족합니다. **골반 폭(`pelvis_width_m`)**, **대퇴/하퇴 길이 비(`thigh_len_m / shank_len_m`)**, **발 길이·너비(`foot_len_m`, `foot_width_m`)**, **체중(`mass_kg`)**을 독립 파라미터로 입력해야 IK 특이점, 커프 전단력, ZMP 지지 다각형 이탈을 막을 수 있습니다.

---

## 2. 환자 인체 치수 민감도 (Sensitivity Summary)

| 변화 파라미터 | `z_c` / `ω_n` 영향 | 요구 토크 영향 | ZMP 균형 영향 |
| :--- | :--- | :--- | :--- |
| **체중 증가 (`52 → 95 kg`)** | 미세 변화 | 고·슬·족 전 관절 토크 **거의 선형 급증** | 허용 절대 외란 모멘트 증가, 구조 안전계수 재검토 필수 |
| **골반 폭 증가 (`0.30 → 0.38 m`)** | 거의 무관 | **고관절 Roll 토크 비례 증가** | 양지지기(DS) 안정성 증가, 단지지기 이동량 확대 |
| **대퇴·하퇴 비대칭/장축화** | `z_c` 상승, `ω_n` 감소 | 굽힘 모멘트 및 유각기 관성 급증 | 전후 스텝 거리 및 IK 가동범위 재계산 필요 |
| **발 길이·너비 축소** | 거의 무관 | 발목 피크 토크 변화 작음 | **지지 다각형 급감 → 측방(Y)·전후(X) ZMP 마진 위축** |

---

## 3. 시상면 2링크 해석적 역기구학 (IK) 및 정합 부호 규약

고관절 위치 $(x_h, z_h)$에서 목표 발목 위치 $(x_a, z_a)$로 가는 벡터 $(\Delta x, \Delta z) = (x_a - x_h,\; z_a - z_h)$에 대해 도달 거리 $r = \sqrt{\Delta x^2 + \Delta z^2}$를 특이점 방지를 위해 $[|L_t - L_s| + \epsilon,\; L_t + L_s - \epsilon]$로 제한합니다:

### 정기구학 (FK, 굴곡 양 `+` 기준)
$$x_a = x_h + L_t \sin q_h + L_s \sin(q_h - q_k)$$
$$z_a = z_h - L_t \cos q_h - L_s \cos(q_h - q_k)$$

### 역기구학 (IK, 닫힌 해)
$$\cos q_k = \operatorname{clip}\!\left(\frac{r^2 - L_t^2 - L_s^2}{2 L_t L_s},\; -1,\; 1\right), \qquad q_k = \arccos(\cos q_k) \ge 0$$

$$q_h = \operatorname{atan2}(\Delta x, -\Delta z) + \operatorname{atan2}\!\left(L_s \sin q_k,\; L_t + L_s \cos q_k\right)$$

$$q_a = q_{\text{foot,target}} - (q_h - q_k)$$

---

## 4. 전후(X) + 좌우(Y) 결합 3D-LIPM 보행 상태 머신

완전마비 자립균형 보행은 시상면(X) 전진만으로 넘어지지 않으며, 반드시 **관상면(Y) 체중 이동**과 동기화되어야 합니다:

```text
[INIT_DS] ──▶ [SHIFT_Y_TO_RIGHT] ──▶ [LEFT_SWING (X 전진 + Z 여유고)]
                                              │
[FINAL_DS] ◀── [RIGHT_SWING] ◀── [SHIFT_Y_TO_LEFT] ◀── [MID_DS]
```

- **단일 지지기(SS):** ZMP(Y)는 지지발 중심 `±0.5 * pelvis_width_m` 내, 반폭 `±0.5 * foot_width_m` 안에 엄격히 머물러야 함.
- **이중 지지기(DS):** 양발 사이 전체 볼록 껍질 `[-0.5*(W_p+W_f), +0.5*(W_p+W_f)]`을 활용해 체중심을 반대쪽 발로 안전하게 이송.

---

## 5. 실행 검증 코드
- [`scripts/complete_sci_fullbody_sim.py`](../scripts/complete_sci_fullbody_sim.py): `PatientAnthropometry`, 2링크 FK/IK, 12-DOF 토크 엔벨로프, X+Y 결합 3D-LIPM 4보 보행 시뮬레이션 (`--demo` 및 개별 치수 CLI 플래그 지원).
- [`scripts/generate_gait_software.py`](../scripts/generate_gait_software.py): `--disorder complete_sci` 실행 시 환자 치수가 내장된 `python/complete_sci_12dof_controller.py`까지 함께 생성.
