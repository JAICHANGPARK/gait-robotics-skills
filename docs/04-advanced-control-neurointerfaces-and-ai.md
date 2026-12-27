# 04. 차세대 제어 이론(HZD · CBF), 신경인터페이스(BSI) 및 Sim-to-Real AI

고전 PID·ZMP를 넘어, 현대 보행 로봇은 **수학적 안전성 보장(CBF)**, **비선형 동적 보행(HZD)**, **신경자극·뇌-척수 인터페이스(EES/BSI)**, 그리고 **대규모 시뮬레이션 강화학습(Sim-to-Real RL)**을 융합하는 방향으로 발전하고 있습니다.

---

## 1. Hybrid Zero Dynamics (HZD) & 가상 제약
- **Harib et al. (2018, *IEEE CSM*, `10.48550/arXiv.1802.08322`)**
- 시간($t$) 대신 **단조 증가하는 위상 변수 $\theta(q)$**에 대해 각 관절 목표 각도를 다항식 가상 제약 $y(q) = q_{\text{act}} - h_d(\theta(q)) = 0$으로 정의합니다.
- 이산 착지 충격(impact map)까지 포함한 하이브리드 시스템의 영동역학(Zero Dynamics)에서 **안정적인 주기 궤도(limit cycle)**를 오프라인 최적화해, 목발 없는 완전마비 외골격의 강건한 동적 보행을 구현합니다.

---

## 2. Control Barrier Functions (CBF) — 수학적 안전 필터

**Ames et al. (2019, *ECC*, `10.23919/ECC.2019.8796030`)**이 정립한 **CBF**는 RL 정책이나 임피던스 제어기가 내놓은 명목 토크 $u_{\text{nom}}$을 **안전 집합 $\mathcal{C} = \{x : h(x) \ge 0\}$ 밖으로 절대 나가지 않도록 최소 개입(minimally invasive)**으로 수정합니다.

### 2차 시스템(관절 가동범위 $q_{\min} \le q \le q_{\max}$) High-Order CBF (HOCBF)
장벽 함수 $h_{\text{hi}}(q) = q_{\max} - q \ge 0$, $h_{\text{lo}}(q) = q - q_{\min} \ge 0$에 대해:

$$\ddot{h} + (\alpha_1 + \alpha_2)\dot{h} + \alpha_1 \alpha_2 h \ge 0$$

최적 제어 필터(1자유도 해석해 / 다자유도 QP):

$$u^* = \arg\min_{u} \frac{1}{2}\|u - u_{\text{nom}}\|^2 \quad \text{s.t.} \quad \ddot{h}(x, u) + (\alpha_1 + \alpha_2)\dot{h}(x) + \alpha_1 \alpha_2 h(x) \ge 0$$

- **장점:** 단순 사후 토크 클램프나 경직된 소프트 벽과 달리 **관절 각속도($\dot{q}$)가 빠를수록 더 일찍, 부드럽게 감속**해 오버슈트를 수학적으로 차단합니다.
- **실행 구현:** [`aan_impedance_controller.py`](../skills/gait-robotics-algorithms/scripts/aan_impedance_controller.py)의 `cbf_rom_safety_filter()`에 직접 구현되어 있습니다.

---

## 3. 신경자극(EES) 및 뇌-척수 인터페이스(BSI)

외골격 로봇의 가장 강력한 차세대 파트너는 **척수 신경조절(Neuromodulation)**입니다.

| 연구 | 매체 / DOI | 핵심 Breakthrough | 외골격과의 하이브리드 시너지 |
| :--- | :--- | :--- | :--- |
| **Wagner et al. (2018)** | *Nature* (`10.1038/s41586-018-0649-2`) | **시공간 표적 경막외 전기자극(EES)**으로 만성 척수손상 환자의 자발적 보행 회복 | 외골격이 초기 체중 지지·낙상 방지, EES가 근육 능동 수축 유도 |
| **Lorach et al. (2023)** | *Nature* (`10.1038/s41586-023-06094-5`) | 무선 **뇌-척수 인터페이스(BSI)**로 대뇌 피질 운동 의도를 해독해 척수 자극 → 계단·경사로 자연 보행 | 환자의 생각(의도) → BSI 근육 동원 + 초경량 외골격 보조 결합 |

---

## 4. Sim-to-Real RL · AMP · 신경근골격 모델링
- **Luo et al. (2024, *Nature*, `10.1038/s41586-024-07382-4`):** 실제 인간 실험 없이 시뮬레이션만으로 범용 고관절 보조 정책을 학습해 걷기(`-24.3%`), 달리기(`-13.1%`), 계단(`-15.4%`) 대사 절감 달성.
- **Peng et al. (2021, *ACM TOG / SIGGRAPH*, `10.1145/3450626.3459670`):** **AMP** 판별기 보상으로 자연스럽고 생리적인 보행 스타일 유지.
- **Sartori / Durandau (2012, `10.1371/journal.pone.0052618`; 2019, `10.1186/s12984-019-0559-z`):** sEMG 구동 Hill형 신경근골격 모델로 마비 환자의 자발 관절 모멘트를 실시간 추정해 의도에 비례한 보조 토크 생성.

---

## 5. 향후 차세대 보행 로봇 통합 청사진
```text
[대뇌 의도 / sEMG / 최소 IMU]
      ▼
[적응 위상 추정 + 보편 Sim-to-Real RL / HZD / AAN]
      ▼
[HOCBF 수학적 안전 필터 (Ames 2019)] ──▶ [IEC 80601-2-78 하드웨어 STO]
      ▼
[초경량 QDD / 소프트 슈트 (Mooney AF 최적화)]  +  [선택: 척수 신경자극(EES/FES)]
```
