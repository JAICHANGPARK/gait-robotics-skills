# `100 kg` 완전마비 토크 한계 테스트 & `MyoLegs` 80-근육 커프 밀착도 스윕 (`docs/31`)

본 문서는 사용자의 두 가지 핵심 안전 질문(**① 토크 힘이 진짜 충분한가? ② 허벅지·종아리 커프가 헐거우면 다리를 못 드는가?**)을 `MuJoCo 3.17.0` 실물 물리엔진 + **실제 OpenCASCADE B-Rep Rev 6.1 CAD (`realcad_*.obj`, 73개)**로 직접 검증한 **독립 3-패널(`NO ROBOT` | `비교군` | `기준군`) 스트레스 테스트 결과**입니다. *(기존 5종 질환 GIF, 3종 병원재활 GIF, 7-IMU GIF 무변경)*

> **이전 버전 대비 핵심 수정 (사용자 피드백 반영):**
> 1. **3-패널 레이아웃 명확화:** 두 GIF 모두 **왼쪽(1번)**을 명확히 **`NO ROBOT` (미착용 상태)**로 배치하고, **중앙(2번)**과 **오른쪽(3번)**에 로봇 착용 조건을 나란히 비교합니다.
> 2. **커프 공중 분리(`650 mm`) 결함 수정:** `eq_solref=0.145`로 로봇 다리가 인체에서 `65 cm` 떨어지던 비현실적 결함을 제거하고, **물리적 칼라 구속(`solref=0.012..0.036, solimp=0.92..0.72`) + Yandell (2017) 스트랩 슬랙 토크 전달 손실(`100%→25%`)**을 적용하여 실제 슬립(`14.6–90.9 mm`, 공중 분리 없음)과 골반 처짐(`0.929→0.856 m`)을 재현했습니다.
> 3. **`100 kg` 더미 모델·역전 버그 수정:** 원통형 간이 더미를 **실제 Rev 6.1 OpenCASCADE B-Rep CAD 73개 OBJ**로 교체하고, 폐루프 CoM-발지지점 균형 제어(수직 BWS 치트 `0 N`)를 적용하여 **4개 과제 모두 `200/180/110 Nm (M6)` ≥ `165/130/85 Nm (M5)` > `NO ROBOT (0 Nm)`의 단조적·물리적 정합성**을 확보했습니다.

---

## Part A. `100 kg` 완전마비 (`총 135.30 kg`, Real B-Rep Rev 6.1 CAD) 토크 한계 테스트

- **스크립트:** [`render_100kg_torque_envelope_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_100kg_torque_envelope_stress_test.py) (`test_100kg_torque_envelope_stress_test.py` `4/4 PASS`)
- **산출물:** [`demo_100kg_sci_torque_envelope_stress_test.gif`](../assets/demo_100kg_sci_torque_envelope_stress_test.gif) (`3.6 MB`, 3-패널 `NO ROBOT | 165/130 M5 | 200/180 M6`) · [`100kg_sci_torque_envelope_dashboard.png`](../assets/100kg_sci_torque_envelope_dashboard.png) · [`100kg_sci_torque_envelope_report.json`](../samples/exo-12dof-sci-rehab/sim/100kg_sci_torque_envelope_report.json)

<p align="center">
  <img src="../assets/100kg_sci_torque_envelope_dashboard.png" alt="100 kg Complete SCI Torque Envelope Dashboard" width="840" />
</p>

### A.1 `NO ROBOT (0 Nm)` vs `CURRENT_165 (M5)` vs `UPGRADED_200_M6 (M6)` (`135.30 kg`)
- **현재 (`CURRENT_165`):** `165 / 130 / 85 Nm`, `MAT-02: 6× M5 Gr 12.9 @ 9.8 Nm, PCD 52` → 마찰 미끄럼 **`254.8 Nm`** (`SF_slip = 1.54`), `MAT-06: 6× M4 @ 4.9 Nm` → **`128.63 Nm`** (`SF_slip = 1.51`)
- **상향 (`UPGRADED_200_M6`):** `200 / 180 / 110 Nm`, `MAT-02: 6× M6 Gr 12.9 @ 16.8 Nm, PCD 58` → 마찰 미끄럼 **`406.0 Nm`** (`SF_slip = 2.03`), `MAT-06: 6× M5 @ 9.8 Nm` → **`225.4 Nm`** (`SF_slip = 2.05`)

| 과제 (`135.30 kg` 실물 질량) | `1. NO ROBOT (0 Nm)` | `2. 165/130/85 (M5)` | `3. 200/180/110 (M6)` | 공학적 결론 |
| :--- | :--- | :--- | :--- | :--- |
| **평지 보행** (`20% BWS`) | **FAIL** (`−0.57 m, Z=0.14 m`) | **PASS** (`+1.30 m, Z=0.953 m, H-sat 7.6%, K-sat 5.7%, SF 1.54`) | **PASS** (`+1.34 m, Z=0.953 m, H-sat 7.5%, K-sat 1.1%, SF 2.03`) | 평지 재활은 현행 **`165/130/85`로 가능** |
| **의자 기립** (`45 cm`, `0% BWS` 무보조) | **FAIL** (`Z=0.578 m` 착석) | **FAIL** (`Z=0.905 m, dX=+0.56 m, A-sat 65.0%`) | **PASS** (`Z=0.949 m, dX=+0.37 m, H-sat 0.4%, K-sat 0.9%, A-sat 27.0%`) | **`165 Nm` 무보조 기립 미달** (아래 목발 보조 시 PASS) |
| **의자 기립 + `25%` 목발/팔걸이 보조** | — | **PASS** (`Z 0.56→0.949 m, +38.9 cm, H-sat 0.5%, K-sat 1.0%, A-sat 27.1%`) | — | **`165 Nm` 운용 시 목발/팔걸이 지지 필수** |
| **`8°` 경사로 (`14.1%`)** (`20% BWS`) | **FAIL** (`−0.59 m, Z=0.14 m`) | **PASS** (`+0.79 m, Z=1.070 m, H-sat 31.2%, K-sat 5.2%`) | **PASS** (`+0.91 m, Z=1.087 m, H-sat 29.7%, K-sat 1.3%`) | `M6`가 더 빠른 등반 및 낮은 포화율 달성 |
| **`16 cm` 계단 스텝업** (`0% BWS` 무보조) | **FAIL** (`−0.48 m, Z=0.312 m`) | **FAIL** (`−1.13 m, Z=0.120 m, H-sat 75.0%, K-sat 38.0%`) | **PASS** (`+0.07 m, Z=1.100 m, H-sat 54.6%, K-sat 3.5%`) | 무보조 계단은 **`M6` 필요** (`165 Nm`는 난간 보조 시 가능) |
| **`16 cm` 계단 + `30%` 난간 보조** | — | **PASS** (`+0.14 m, Z=1.110 m, +20.5 cm, H-sat 55.2%, K-sat 2.2%`) | — | **`165 Nm` 운용 시 난간 `30%` 지지 필수** |

---

## Part B. `MyoSuite/MyoLegs` 80-근육 커프 밀착도 5단계 스윕 (`NO ROBOT | LOOSE | TIGHT`)

- **스크립트:** [`render_myosuite_cuff_tightness_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_tightness_stress_test.py) (`test_myosuite_cuff_tightness_stress_test.py` `3/3 PASS`)
- **산출물:** [`demo_myosuite_80m_tight_vs_loose_cuff.gif`](../assets/demo_myosuite_80m_tight_vs_loose_cuff.gif) (`3.8 MB`, 3-패널 `NO ROBOT | LOOSE 25% | TIGHT Cam-Ratchet 100%`) · [`myosuite_80m_cuff_tightness_sweep_dashboard.png`](../assets/myosuite_80m_cuff_tightness_sweep_dashboard.png) · [`myosuite_80m_cuff_tightness_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_cuff_tightness_report.json)

<p align="center">
  <img src="../assets/myosuite_80m_cuff_tightness_sweep_dashboard.png" alt="MyoLegs 80-Muscle Cuff Tightness Sweep Dashboard" width="840" />
</p>

### B.1 동일 `165 / 130 / 85 Nm` 모터 조건에서 커프 밀착도 및 토크 전달률만 변경한 결과 (`9.0 s`)
| 조건 (`eq_solref / solimp / torque_eff`) | 거리 (`m`) | 평균 골반고 (`m`) | 최대 발 들림 (`≥5 cm`) | 중간스윙 끌림 (`<1.5 cm`) | 최대 커프 슬립 (`≤15 mm`) | `GRF` (`%BW`) | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`NO_ROBOT_BARE_SCI`** (미착용 기준) | `1.76` | **`0.592`** | **`3.2 cm`** | **`100.0%`** | `—` | `9.5%` | **BASE** |
| **`TIGHT_CLINICAL`** (`0.012 / 0.92 / 100%`, `캠-래칫 정적 2.5–4.2 kPa`) | **`2.07`** | **`0.929`** | **`9.8 cm`** | **`23.5%`** | **`14.6 mm`** | **`67.4%`** | **PASS** |
| `SLIGHT_LOOSE` (`0.018 / 0.88 / 78%`) | `1.76` | `0.921` | `7.9 cm` | `20.5%` | `29.5 mm` | `63.7%` | **FAIL** |
| `MODERATE_LOOSE` (`0.024 / 0.84 / 58%`) | `1.35` | `0.913` | `4.9 cm` | `52.6%` | `66.3 mm` | `59.7%` | **FAIL** |
| `LOOSE_DRAG` (`0.030 / 0.78 / 40%`) | `1.20` | `0.897` | `8.9 cm` | `57.3%` | `72.1 mm` | `52.0%` | **FAIL** |
| `VERY_LOOSE_SLIP` (`0.036 / 0.72 / 25%`) | `1.30` | **`0.856`** | `7.7 cm` | `32.1%` | **`90.9 mm`** | **`31.4%`** | **FAIL** |

- **핵심 결론:** 모터 토크(`165/130/85 Nm`)가 동일하더라도 커프가 느슨해지면(`SLIGHT_LOOSE` 단계부터) 원위 커프 슬립이 `29.5 mm`로 안전 한계(`15 mm`)를 즉시 초과하고, `VERY_LOOSE_SLIP`에서는 **골반 높이가 `0.929 → 0.856 m`로 주저앉고 지면반력(`GRF`)이 `67.4% → 31.4% BW`로 반감**하며 슬립이 `90.9 mm`까지 벌어집니다. 실제 임상 착용 시 **`캠-래칫` 정적 `2.5–4.2 kPa` (`≤ 32 mmHg` Landis 모세혈관 한계, `docs/35`) 예압 확인 + 고마찰 실리콘 라이너 + `45°` 발등 스트랩 체결 체크**가 필수입니다.

---

## 안전 및 인증 고지
본 시뮬레이션은 설계 한계 탐색용 디지털 트윈 결과이며, 실제 인체 임상 적용 전에는 반드시 실물 다이나모미터 시험, 볼트 진동 풀림(Junker) 피로 시험, `ISO 14971` 위험관리 및 `IEC 60601-1 / 80601-2-78` 공인 시험을 거쳐야 합니다.
