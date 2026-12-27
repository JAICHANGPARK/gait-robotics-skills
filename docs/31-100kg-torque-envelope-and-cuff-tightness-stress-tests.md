# `100 kg` 완전마비 토크 한계 테스트 & `MyoLegs` 80-근육 커프 밀착도 스윕 (`docs/31`)

본 문서는 사용자의 두 가지 핵심 안전 질문(**① 토크 힘이 진짜 충분한가? ② 허벅지·종아리 커프가 헐거우면 다리를 못 드는가?**)을 `MuJoCo 3.17.0` 실물 물리엔진으로 직접 검증한 **신규 독립 스트레스 테스트 결과**입니다. *(기존 GIF 및 기존 스크립트 무변경)*

---

## Part A. `100 kg` 완전마비 (`총 135.30 kg`) 토크 한계 스트레스 테스트

- **신규 스크립트:** [`render_100kg_torque_envelope_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_100kg_torque_envelope_stress_test.py) (`test_100kg_torque_envelope_stress_test.py` `3/3 PASS`)
- **산출물:** [`demo_100kg_sci_torque_envelope_stress_test.gif`](../assets/demo_100kg_sci_torque_envelope_stress_test.gif) (`2.5 MB`) · [`100kg_sci_torque_envelope_dashboard.png`](../assets/100kg_sci_torque_envelope_dashboard.png) · [`100kg_sci_torque_envelope_report.json`](../samples/exo-12dof-sci-rehab/sim/100kg_sci_torque_envelope_report.json)

<p align="center">
  <img src="../assets/100kg_sci_torque_envelope_dashboard.png" alt="100 kg Complete SCI Torque Envelope Dashboard" width="840" />
</p>

### A.1 `CURRENT_165 (M5)` vs `UPGRADED_200_M6 (M6)` 실측 비교 (`135.30 kg`)
- **현재 (`CURRENT_165`):** `165 / 130 / 85 Nm`, `MAT-02: 6× M5 Gr 12.9 @ 9.8 Nm, PCD 52` → 마찰 미끄럼 **`254.8 Nm`** (`SF_slip = 1.54`)
- **상향 (`UPGRADED_200_M6`):** `200 / 180 / 110 Nm`, `MAT-02: 6× M6 Gr 12.9 @ 16.8 Nm, PCD 58` → 마찰 미끄럼 **`406.0 Nm`** (`SF_slip = 2.03`)

| 과제 (`135.30 kg` 실물 질량) | `165/130/85 (M5)` 결과 | `200/180/110 (M6)` 결과 | 공학적 결론 |
| :--- | :--- | :--- | :--- |
| **평지 보행** (`20% BWS`) | **PASS** (`+1.36 m, Z=0.952 m, H-sat 16%, K-sat 4%, SF 1.54`) | **PASS** (`+1.46 m, Z=0.953 m, K-sat 1%, SF 2.03`) | 평지 재활은 현행 **`165/130/85`로 가능** |
| **의자 기립** (`45 cm`, `0% BWS` 무보조) | **FAIL** (`maxZ 0.708 m, H-sat 86.5%`, 후방 전도) | **FAIL** (`maxZ 0.943 m` 기립 도달 후 전방 전도) | **무보조 단독 기립 불가** |
| **의자 기립 + `25%` 목발/팔걸이 보조** | **PASS** (`Z 0.56→0.954 m, +39.4 cm, H-sat 0.3%, K-sat 1.0%`) | — | **`100 kg` 기립 시 목발/팔걸이 지지 필수** |
| **`8°` 경사로 (`14.1%`)** (`20% BWS`) | **FAIL** (`+0.17 m, H-sat 61%`) | **FAIL** (`-0.26 m, H-sat 79%`) | 폐루프 경사 MPC + 손잡이/BWS 필수 |
| **`16 cm` 계단 스텝업** (`0% BWS` 무보조) | **FAIL** (`+3.8 cm` 정체, `K-sat 92%, A-sat 100%`) | **FAIL** (`maxZ 1.054 m`, `K-sat 7.2%` 후 전도) | **무보조 계단 불가** (`≥180 Nm` + 난간 균형 필수) |

---

## Part B. `MyoSuite/MyoLegs` 80-근육 커프 밀착도 5단계 스윕

- **신규 스크립트:** [`render_myosuite_cuff_tightness_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_tightness_stress_test.py) (`test_myosuite_cuff_tightness_stress_test.py` `3/3 PASS`)
- **산출물:** [`demo_myosuite_80m_tight_vs_loose_cuff.gif`](../assets/demo_myosuite_80m_tight_vs_loose_cuff.gif) (`3.3 MB`) · [`myosuite_80m_cuff_tightness_sweep_dashboard.png`](../assets/myosuite_80m_cuff_tightness_sweep_dashboard.png) · [`myosuite_80m_cuff_tightness_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_cuff_tightness_report.json)

<p align="center">
  <img src="../assets/myosuite_80m_cuff_tightness_sweep_dashboard.png" alt="MyoLegs 80-Muscle Cuff Tightness Sweep Dashboard" width="840" />
</p>

### B.1 동일 `165 / 130 / 85 Nm` 모터 조건에서 커프 밀착도만 변경한 결과 (`9.0 s`)
| 체결 상태 (`eq_solref / solimp`) | 거리 (`m`) | 최대 발 들림 (`≥5 cm`) | 중간스윙 발 끌림 (`<1.5 cm`) | 최대 커프 드리프트 (`≤15 mm`) | `GRF` (`%BW`) | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`TIGHT_CLINICAL`** (`0.012 / 0.92`, `Boa® 4–6 kPa`) | **`2.07`** | **`9.8 cm`** | **`23.5%`** | **`14.6 mm`** | **`67.4%`** | **PASS** |
| `SLIGHT_LOOSE` (`0.035 / 0.80`) | `1.21` | `9.3 cm` | `28.5%` | `151.9 mm` (`10×`) | `55.8%` | **FAIL** |
| `MODERATE_LOOSE` (`0.060 / 0.65`) | `1.03` | `9.0 cm` | `42.4%` | `425.7 mm` | `53.3%` | **FAIL** |
| `LOOSE_DRAG` (`0.095 / 0.45`) | `1.75` | **`3.3 cm`** | **`80.2%`** | `604.4 mm` | `42.2%` | **FAIL** |
| `VERY_LOOSE_SLIP` (`0.145 / 0.28`) | `1.64` | `7.7 cm` | `55.4%` | **`650.6 mm`** | **`35.2%`** | **FAIL** |

- **핵심 결론:** 모터 토크가 충분해도 커프가 조금만 헐거워지면(`SLIGHT_LOOSE` 단계부터) 원위 커프가 `150 mm+` 밀리며 보행 거리가 `42%` 급감하고, `LOOSE_DRAG` 단계에서는 발 들림이 **`3.3 cm`**로 떨어져 중간 스윙의 **`80.2%`**에서 발끝이 끌립니다. 실제 임상 착용 시 **`Boa®` `4–6 kPa` 예압 확인 + 고마찰 실리콘 라이너 + `45°` 발등 스트랩 체결 체크**가 필수입니다.

---

## 안전 및 인증 고지
본 시뮬레이션은 설계 한계 탐색용 디지털 트윈 결과이며, 실제 인체 임상 적용 전에는 반드시 실물 다이나모미터 시험, 볼트 진동 풀림(Junker) 피로 시험, `ISO 14971` 위험관리 및 `IEC 60601-1 / 80601-2-78` 공인 시험을 거쳐야 합니다.
