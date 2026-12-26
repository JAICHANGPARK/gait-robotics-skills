# 04. 불완전마비 환자를 위한 AAN 및 물리적 인간-로봇 상호작용 (pHRI)

뇌졸중(편마비), 불완전 척수손상(AIS C/D), 뇌성마비 환자의 목표는 로봇이 다리를 대신 끌어주는 것이 아니라 **환자의 잔존 신경-근육 경로를 자극해 신경가소성(Neuroplasticity)을 극대화**하는 것입니다.

---

## 1. Slacking 가설과 신경가소성 원칙

- **Slacking Hypothesis (Emken et al., 2007):** 로봇이 항상 일정하고 강한 위치 제어로 목표 궤적을 완벽히 따라가게 만들면, 중추신경계는 **노력 최소화(energy minimization)** 전략에 따라 근육 활성화를 스스로 줄여버립니다(slacking). 결과적으로 훈련 효과와 근력 회복이 저하됩니다.
- **설계 원칙:**
  1. **Error Augmentation / Deadzone 허용:** 해롭지 않은 범위의 작은 오차는 환자가 스스로 수정하도록 둔다.
  2. **망각 인자(Forgetting Factor) 도입:** 환자가 잘 따라가면 로봇 보조력을 점차 줄여 능동 참여를 유도한다.
  3. **비대칭 개별 제어:** 편마비 환자는 건측(정상측)은 **투명 모드(`Kp ≈ 0`)**, 환측은 **필요 관절·위상만 보조**한다.

---

## 2. 임피던스 제어 vs 어드미턴스 제어 (Hogan, 1985)

**Hogan (1985)**이 정립한 상호작용 제어는 인과성(causality)에 따라 두 가지로 나뉩니다.

### 2.1 임피던스 제어 (Impedance Control)
위치/속도 오차를 입력받아 **토크(힘)**를 출력합니다. **QDD / SEA 등 역구동성이 좋은 토크 제어 로봇**의 표준입니다.

$$\tau_{\text{imp}} = K_p(q_d - q) + K_d(\dot{q}_d - \dot{q}) + \tau_{\text{ff}}$$

- $K_p$: 가상 강성(`Nm/rad`), $K_d$: 가상 감쇠(`Nm·s/rad`)
- 중력·마찰·코리올리 보상항을 $\tau_{\text{ff}}$에 포함하면 $K_p = 0$일 때 환자가 무게감을 거의 느끼지 않는 **투명 모드(Transparent / Zero-Torque Mode)**가 됩니다.
- **안정성 기준 (임계 감쇠):**
  $$K_d = 2 \zeta \sqrt{K_p I_{\text{eff}}}, \qquad \zeta \in [0.7, 1.0]$$
  (과도하게 낮은 감쇠는 고주파 떨림/채터링 유발)

### 2.2 어드미턴스 제어 (Admittance Control)
외부 힘/토크 센서($\tau_{\text{ext}}$) 측정값을 입력받아 **가상 질량-댐퍼-스프링 동역학을 적분해 목표 위치/속도 $q_r$**을 생성합니다. **고감속비 기어드 외골격 및 발판형(End-Effector) 로봇**에 적합합니다.

$$M_d \ddot{q}_r + B_d \dot{q}_r + K_d (q_r - q_0) = \tau_{\text{ext}}$$

- 정적 정상 상태 변위 검증식: $\Delta q_{\text{ss}} = \tau_{\text{ext}} / K_d$.
- **수동성(Passivity) 제약:** 가상 질량 $M_d$가 너무 작으면 센서 노이즈·샘플링 지연과 결합해 발산(oscillation)합니다. 실무에서는 실제 링크 관성의 `50–100%` 이상으로 $M_d$를 설정하고 저역통과 필터를 병행합니다.

---

## 3. Assist-as-Needed (AAN) 적응 제어 알고리즘

### 3.1 망각 인자 기반 강성 적응 (Emken et al., 2007)
매 제어 스텝(또는 매 보행 주기)마다 추종 오차 $e_k = q_{d,k} - q_k$를 기반으로 강성 $K_p$를 자동 조절합니다:

$$K_{p, k+1} = \operatorname{clip}\!\left(\gamma K_{p, k} + \alpha_e \cdot \max\!\left(0,\, |e_k| - e_{\text{dead}}\right),\; K_{\min},\; K_{\max}\right)$$

| 파라미터 | 의미 | 권장 시작값(예시) | 동작 특성 |
| :--- | :--- | :--- | :--- |
| $\gamma \in (0, 1)$ | 망각 인자 (Forgetting Factor) | `0.995 – 0.999` (고주파), `0.90 – 0.97` (보폭당) | 오차가 작으면 보조력이 서서히 감소 → **Slacking 방지** |
| $\alpha_e > 0$ | 오차 적응 이득 | 문제/주기 스케일 맞춤 | 피로·근력 저하로 오차가 커지면 보조력 신속 증가 |
| $e_{\text{dead}}$ | 허용 데드존 (rad) | `0.03 – 0.09 rad` (`2°–5°`) | 정상적 변이성 내에서는 개입 억제 |
| $K_{\min}, K_{\max}$ | 최소/최대 강성 | 관절·질환별 설정 (예: `0 ~ 120 Nm/rad`) | 안전 상한과 투명 하한 보장 |

### 3.2 가상 터널(Virtual Tunnel) / 역장(Force-Field) 제어
시간($t$)을 강제하지 않고 **기하학적 목표 경로 $\mathbf{q}_d(\phi)$** 주변에 원통형/띠형 복원 역장만 배치합니다.
- 경로 중심에서 거리 $d_{\perp} \le r_{\text{tunnel}}$이면 토크 `0` (자유 보행).
- 터널 벽을 벗어날 때만 안쪽으로 밀어주는 복원력 $F = K_{\text{wall}}(d_{\perp} - r_{\text{tunnel}})$을 가해 **보행 타이밍은 환자가 주도**하고 위험한 이탈만 방지합니다.

### 3.3 질환별 특화 스케일링
- **뇌졸중 편마비 (예: EksoNR/Angel Legs 계열 개념):** 좌·우 다리 및 고/슬/족관절별 $K_{\max}$와 위상별 보조 가중치를 개별화. 입각기 무릎 좌굴 방지와 유각기 발끌림 방지 위주로 집중.
- **발목 소프트 엑소슈트 (족하수/추진력 보조):** 케이블 장력으로 입각기 말기(PSw) 저측굴곡 추진 토크 펄스와 유각기(ISw–MSw) 배측굴곡 펄스를 각각 인가.

---

## 4. 자발 의도 및 생체신호(sEMG) 기반 토크 제어

### 4.1 sEMG 비례 보조 (HAL BES 개념)
전처리된 sEMG 포락선 $u_m(t) \in [0, 1]$을 1차 활성화 동역학과 비선형 성형(shaping) 함수에 통과시킵니다:

$$\dot{a} = \frac{u - a}{\tau_{\text{act}}}, \qquad \tilde{a} = \frac{e^{A \cdot a} - 1}{e^{A} - 1} \quad (A \in (-3, 0))$$

관절 보조 토크:

$$\tau_{\text{emg}} = G_{\text{assist}} \cdot \left(\tilde{a}_{\text{flex}} - \tilde{a}_{\text{ext}}\right)$$

- `A`가 음수일수록 약한 초기 의도 신호(불완전마비 환자의 미세 잔존 신호)를 더 민감하게 증폭합니다.
- 전극 탈락/접촉 불량 시 갑작스러운 풀토크 폭주를 막기 위해 **전극 임피던스/포화 체크 + 최대 토크 변화율(`dτ/dt`) 제한**이 필수입니다.

### 4.2 Hill형 근골격 모델 기반 토크 추정 (Sartori et al., 2012; Durandau et al., 2019)
단순 비례 제어는 관절 각도와 각속도에 따라 변하는 근육의 힘-길이($f_l$)·힘-속도($f_v$) 특성을 반영하지 못합니다. **Sartori et al. (2012)** 및 **Durandau et al. (2019)**의 신경-기계 모델링 파이프라인은 실시간으로 생체 관절 모멘트를 추정합니다:

$$F_m = F_{0,m}^{\max} \cdot \left[\tilde{a}_m(t)\, f_l(\tilde{l}_m)\, f_v(\tilde{v}_m) + f_p(\tilde{l}_m)\right] \cos(\alpha_m)$$

$$\tau_{\text{bio}, j} = \sum_{m \in \mathcal{M}_j} r_{m,j}(q)\, F_m, \qquad \tau_{\text{exo}, j} = \alpha_{\text{scale}} \cdot \tau_{\text{bio}, j}$$

- **강점:** 여러 자유도(고·슬·족)에서 자연스러운 근수축 의도를 물리적으로 일관되게 반영하며, 마비 환자의 자발 토크에 정확히 비례하는 보조를 제공합니다.
- **오프라인 보정:** 피험자별 최대 등척성 힘 $F_{0,m}^{\max}$, 최적 근섬유 길이 $l_{0,m}$, 건 이완 길이 $l_{s,m}$ 등을 **OpenSim 스케일링 및 보정 세션**으로 사전 동정해야 합니다.

---

## 5. 흔한 실패 모드

1. **초기 경직(Spasticity)과 충돌:** 불완전마비 환자의 갑작스러운 신근 경직 시 위치 제어가 강하게 버티면 통증·골절 위험. 급격한 상호작용 토크 스파이크 및 고속 저항 감지 시 즉시 강성 감쇠(`Kp → 0.2 Kp`)를 적용합니다.
2. **과도한 망각 속도:** $\gamma$를 너무 낮게 두면 보조력이 너무 빨리 빠져나가 환자가 발을 끌게 되고 낙상 위험이 증가합니다. 반드시 `K_min` 또는 안전 하한 터널을 유지하세요.
3. **sEMG 전극 드리프트·땀:** 장시간 훈련 중 피부 임피던스 변화로 진폭이 변하므로 세션 중간 기준선 재보정 및 상한 클램프가 필요합니다.

---

## 6. 실행 검증 코드
- [`scripts/aan_impedance_controller.py`](../scripts/aan_impedance_controller.py): `AANImpedanceController`, `AdmittanceLoop`, `SEMGProportionalAssist`, `SafetySupervisor` 및 고노력(강성 감소) vs 저노력(강성 증가) 검증 `--demo`.
