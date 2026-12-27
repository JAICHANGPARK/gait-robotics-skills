# 15 — 척수손상(SCI) 환자 체중·BMI 문헌 리서치, `135.30 kg` 풀로드 실물리 및 12대 풀스택 설계 교훈 (`Rev 1.0 → Rev 6.4`)

본 문서는 **완전마비(AIS A/B) vs 불완전마비(AIS C/D) SCI 환자의 실제 체중·BMI·체성분 동료심사 문헌 리서치**, **상용/FDA 외골격 허용 한계 비교**, 그리고 `Rev 1.0 → Rev 6.4` 실제 MuJoCo `500 Hz` 물리 시뮬레이션·OpenCASCADE B-Rep CAD·KiCad PCB·eBOM 검증 과정에서 **직접 적발하고 수정한 12대 핵심 공학 교훈**을 정리한 영구 지식 문서입니다.

- **연계 스킬:** [`gait-robotics-algorithms`](../skills/gait-robotics-algorithms/SKILL.md) · [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) · [`gait-robot-electrical-system-harness`](../skills/gait-robot-electrical-system-harness/SKILL.md) · [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md) · [`gait-robot-bearings-motors-and-drivetrain`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) · [`gait-robot-assembly-guide`](../skills/gait-robot-assembly-guide/SKILL.md)
- **실측 감사 보고서:** [`PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md`](./PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) (Rev 6.1–6.4)

---

## Part 1 — 완전마비(AIS A/B) vs 불완전마비(AIS C/D) SCI 환자 실제 체중 · BMI · 체성분 문헌

### 1.1 핵심 문헌 근거 요약

| 연구 / 코호트 | 핵심 지표 | 정량 결과 | 로봇 설계 시사점 |
| :--- | :--- | :--- | :--- |
| **Spungen et al. (2003, *J. Appl. Physiol.*)** | 일란성 쌍둥이/코호트 DXA 체성분 | SCI 환자는 정상군 대비 **하지 제지방량(근육량) 현저히 감소**, 체지방률 대폭 상승. **사지마비는 하지마비 대비 총 제지방량 약 `−3.0 kg` 더 낮음** | 환자 질량만 볼 게 아니라 **하지 관성 저하 + 체간 상부 질량 집중**을 고려해야 함 |
| **Gorgey & Dudley (2007, *Spinal Cord*)** | 골격근 위축 및 대사 질환 위험 | 만성 하반신마비 남성 평균 체중 **`70–82 kg`**, BMI **`22–26 kg/m²`**, DXA 총 제지방량 **`42–48 kg`** | 표준 성인 `75 kg` 중심 + 극단 `100 kg` 설계 마진 확보 필수 |
| **Laughton et al. (2009, *Spinal Cord*)** | **SCI 전용 BMI 비만 기준** | 일반 BMI(`25 / 30`)는 근감소 때문에 체지방을 과소평가 → **과체중 `≥ 22 kg/m²`, 비만 `≥ 25 kg/m²`** 적용 권고 | 골반/대퇴 커프 폭(`ANSUR II 330–410 mm`) 및 조절 여유 확보 |
| **NSCISC / 급성·만성 SCI 체계적 문헌고찰** | **완전(AIS A/B) vs 불완전(AIS C/D)** 비교 | 급성·초기 재활 시 **단순 평균 BMI는 AIS A/B vs C/D 간 통계적으로 유의한 차이가 크지 않음**(전체 급성 평균 BMI `~24.0–25.0 ± 4.0–5.0 kg/m²`). 단, **극단 BMI(`< 17.5` 또는 `> 30.5 kg/m²`)에서 사망률 상승** 및 **완전마비·고위 손상일수록 체지방률 증가·근위축 심화** | 완전마비 로봇은 **체중 지지율 100% + 전도 시 무능동 보호(`PEL-126` BWS)** 전제로 사이징해야 함 |

### 1.2 Winter (2009) 10-세그먼트 질량 분포 & `135.30 kg` 풀로드 모델

`100.00 kg` 환자 + `35.30 kg` Rev 6.1 12-DOF 외골격 = **`135.30 kg` (`1,327.3 N`)**:

| 세그먼트 | Winter (2009) 환자 질량 비율 | `100 kg` 환자 (`kg`) | Rev 6.1 로봇 (`kg`) | 합계 (`kg`) |
| :--- | :---: | :---: | :---: | :---: |
| `human_torso` (상체·머리) | `44.60%` | `44.60` | — | `44.60` |
| `pelvis` (골반·허리허브·배터리) | `14.20%` | `14.20` | `13.96` | `28.16` |
| `left_arm` + `right_arm` | `2 × 5.00%` | `10.00` | — | `10.00` |
| `left_thigh` + `right_thigh` | `2 × 10.00%` | `20.00` | `14.14` | `34.14` |
| `left_shank` + `right_shank` | `2 × 4.65%` | `9.30` | `5.86` | `15.16` |
| `left_foot` + `right_foot` | `2 × 0.95%` | `1.90` | `1.34` | `3.24` |
| **총계** | **`100.00%`** | **`100.00`** | **`35.30`** | **`135.30`** |

### 1.3 상용 / FDA 허가 외골격 허용 체중·신장 대비 당사 설계 위치

| 제품명 | 최대 허용 체중 | 신장 범위 | 비고 (골반 폭 등) |
| :--- | :---: | :---: | :--- |
| **ReWalk Personal / Rehab** | **`100 kg`** | `160–190 cm` | 클리니컬 목발 병행 필수 |
| **Ekso / EksoNR** | **`100 kg`** | `155–191 cm` | 재활병원 스포터/하네스 운용 |
| **Parker Indego** | **`113 kg`** | `155–191 cm` | 골반 폭 `≤ 42.2 cm` |
| **당사 Rev 6.1 12-DOF Clinical Exo** | **`100 kg` (`135.30 kg` 풀로드)** | **`155–195 cm`** | `155/175/195 cm` MuJoCo `500 Hz` 검증 완료 |
| **당사 `GaitLite-W1` (일상보조)** | 경량 비체중지지 | 성인 범용 | **`2.44 kg`**, 완전마비·체중지지 금기(고관절 보조 전용) |

---

## Part 2 — 개발·검증 중 실제 적발·해결한 12대 풀스택 공학 교훈 (`Rev 1.0 → Rev 6.4`)

| # | 적발된 실제 결함 / 함정 | 정량 증거 (Before → After) | 확립된 공학 규칙 / 반영 스킬 |
| :---: | :--- | :--- | :--- |
| **1** | **발 길이 미보정 ZMP 발끝 초과 전도** | `290 mm` 기준에서 `EU 41 (265 mm)`로 축소 시 고정 오프셋이 발끝 경계 **`−0.2 mm`**에 도달 → `Stroke +EXO` 전도(`7.53 s`) → `foot_scale = foot_toe / 0.213`, `adv_scale`, `stoop_back` 적용 후 **4/4 질환 · 3/3 신장 PASS** | `compute_anthropometric_control_params()` (`gait-robot-interactive-simulator`, `gait-robotics-algorithms`) |
| **2** | **`135.30 kg` 풀로드 권선·SVPWM·전압 강하 병목** | `qdd_9p75` (`9.75:1 / 0.276 Ω`): **`3,738.4 W · 102.4 A · 151.5% SVPWM · 37.5 V · 0.26 h` FAIL** → `clinical_24_1` (`24:1/20:1, 0.14/0.18 Ω`): **`520.9 W · 47.4 A · 64.0% SVPWM · 44.5–48.01 V · 1.88 h` PASS** | `compute_pmsm_foc_bus_telemetry()` (`gait-robot-bearings-motors-and-drivetrain`, `gait-robot-electrical-system-harness`) |
| **3** | **좌우 휘청거림 3단계 보호 한계 은폐 금지 & 반발 제어 금지** | 단일지지 `EXO` 단독 발바닥 ZMP 한계는 **`~60–70 N`** (`≥ 90 N` 전도). `CrutchUI-2L ≤ 125 N`은 **`+260 N` (`4.8°`) PASS**, `PEL-126` BWS는 **`+220 N` (`23.4°`) 캐치**. `roll_exc` 데드존 및 `_lat_dob_y` 게이트로 제어기 간 간섭 제거 | `audit_coronal_perturbation_stress()` (`gait-robot-interactive-simulator`, `gait-robotics-algorithms`) |
| **4** | **과속 종종걸음/호핑(SIMBICON) 비현실 보행** | 초기 `215 spm / 0.106 m / DS 0%` → **Clinical ZMP 4-Rocker 3D-IK** 적용 후 **`44–50 spm / 0.36–0.43 m / DS 47–51% / 무릎 58° / 고관절 신전 ≤ −11°`** | `audit_clinical_gait_naturalness()` (`gait-robot-interactive-simulator`) |
| **5** | **MJCF 조인트 토크 부호 가정 오류** | `+50 Nm hip_pitch → d_pitch = +0.64°`, `+50 Nm hip_roll → d_roll = −0.48°`, `+Y knee_pitch = 굴곡` 실측 검증 후 PID/피드포워드 부호 확정 | 게인 튜닝 전 **단위 토크 펄스 실측 검증** 필수 (`gait-robotics-algorithms`, `gait-robot-interactive-simulator`) |
| **6** | **경량/맨몸 환자의 `mass_scale` 하한 과대 클램프 & 숙임 보정 누락** | `75 kg` 맨몸 환자에서 `mass_scale = max(0.85, ...)`로 `+16%` 과다 강성·바운스 발생 → 하한 **`0.65`**로 완화 + **`stoop_back = 0.14·(pitch − 0.035)`**로 정상 맨몸 및 4대 병적 보행 분리 성공 | 질량 비례 게인 하한 `0.65` + 숙임 골반 후방 보정 (`gait-robotics-algorithms`) |
| **7** | **트레드밀 벨트 매몰·배경 그리드 슬라이딩·플라스틱 쉘 하중 연결** | `Z=0` 보이지 않는 물리 평면 + `Z=-0.15 m` 고정 병원 바닥 + 후방 갠트리 배치로 개선. **`PEL-125/126`** 그랩 핸들·D링(`ISO 10535 ≥ 2,500 N`)은 내부 타이바/거셋으로 **`PEL-101` 알루미늄 스파인 직결** | `gait-robot-design-blender`, `gait-robot-interactive-simulator`, `gait-robot-assembly-guide` |
| **8** | **eBOM 고유 품번 충돌 (`DUP_PNS`)** | 신규 핸들/D링 `PEL-121/122`가 기존 배터리 래치 패스너와 충돌 → `PEL-125/126`로 재부여 후 **160 고유 품번 · 1,993 부품 · `1,012` 패스너 · `0.0 mm³` 간섭 · `35.30 kg`** 확정 | `DUP_PNS == {}` 자동 게이트 필수 (`gait-robot-design-blender`, `gait-robot-assembly-guide`) |
| **9** | **비대칭 편측 전도 모멘트 베어링·홀 방향 & 3DP 구조물 금지** | Hip **`THK RB8016` (`C0 = 42.1 kN`, `400 Nm`)**, Ankle **`THK RB6013` (`C0 = 24.3 kN`, `212.5 Nm`)**, 길이조절 디텐트 홀 **중립축(`Y`) 방향**, 하중 경로 **FDM/SLA 플라스틱 전면 금지** | `structural_fracture_fatigue_auditor.py` (`gait-robot-design-blender`) |
| **10** | **데이터시트 핀맵·통신 거리·EMC·PCB 라우팅 엄격 검증** | `ICM-42688-P` `LGA-14` + `BMM350` 9축 교정, `I2C ≤ 0.10 m / SPI ≤ 0.12 m` vs **`CAN-FD/EtherCAT`** 2계층 버스, Faraday 스너버(`65.0 V < 85 V`), `DRC=0` 실배선 | `gait-robot-pcb-hardware-design`, `gait-robot-comm-bus-signal-integrity`, `gait-robot-emc-kc-certification` |
| **11** | **표/도면/GIF 클리핑·중첩 방치 방지** | Panel D 테이블 우측 잘림, 대시보드 범례 겹침, 매몰 벨트 등을 모두 **고해상도 컨택트 시트 `read_file` 시각 검수**로 사전 적발·수정 | 모든 CAD/차트/PCB/GIF **고해상도 시각 QA 필수** (`gait-robot-design-blender`, `gait-robot-interactive-simulator`) |
| **12** | **체중지지 임상용 vs 비체중지지 일상용 경계 엄수** | `12-DOF Rev 6.1` (`35.30 kg`)과 `GaitLite-W1` (`2.44 kg`)의 기능·핸들·BWS D링·적응증 경계 명확 분리(오적용 사고 차단) | `gait-robot-lightweight-daily-wearable`, `gait-robot-design-blender` |

---

## 주요 검증 문헌

1. Spungen, A. M., Adkins, R. H., Stewart, C. A., et al. (2003). *Factors influencing body composition in persons with spinal cord injury: a cross-sectional study.* J. Appl. Physiol., 95(6), 2398–2407.
2. Gorgey, A. S., & Dudley, G. A. (2007). *Skeletal muscle atrophy and increased intramuscular fat after incomplete spinal cord injury.* Spinal Cord, 45(4), 304–309.
3. Laughton, G. E., Buchholz, A. C., Martin Ginis, K. A., & Goy, R. E. (2009). *Lowering body mass index cutoffs better identifies obese persons with spinal cord injury.* Spinal Cord, 47(10), 757–762.
4. Winter, D. A. (2009). *Biomechanics and Motor Control of Human Movement* (4th ed.). Wiley.
5. **ISO 10535** (환자 이송 호이스트/하네스 `≥ 2,500 N`) · **IEC 80601-2-78** (재활·보조 로봇 안전) · **FDA 510(k)** (`ReWalk`, `EksoNR`, `Indego` 라벨 체중/신장 제한).

---

## Part 3 — 실제 임상 필드 보행 패턴 문헌 리서치 및 `500 Hz` MuJoCo 반영 (`Rev 6.5`)

병원 재활 현장에서 실제로 관찰되는 **3대 핵심 임상 시나리오**를 추가 리서치하고 실물리 MuJoCo로 구현·검증했습니다.

### 3.1 동료심사 문헌 근거
1. **완전마비(AIS A/B) 병원 재활 프로토콜 (`ReWalk` / `EksoNR` / `ZeroG`):**
   - 자발 하체 근력이 **`0 Nm`**이므로 보행을 단독 수행할 수 없으며, 실제 임상에서는 **전담 물리치료사(PT) 1차 스포터가 후방 `PEL-125` 손잡이/보행벨트를 잡고**, **천장형 `PEL-126` BWS 하네스(`20%`, `ISO 10535 ≥ 2,500 N`)**와 **전완 목발(`CrutchUI-2L`)**을 병행해 기립·보행을 점진 훈련합니다.
2. **편측 발 끌림 · 회선보행 (Foot-Drag & Stiff-Knee Circumduction):**
   - 족하수(배굴 부족) 및 강직 슬관절(굴곡 저하) 환자는 유각기 발끝을 들기 위해 환측 다리를 바깥쪽 반원 호(Circumduction)로 돌려 내딛습니다.
   - 임상 외골격/소프트 엑소수트 연구에서는 발목 배굴·저굴 보조 시 **힙하이킹 `~27%` 감소 · 회선보행 `~20%` 감소**가 보고되었습니다.
3. **허리 · 골반 보상 보행 (Hip-Hiking + Trendelenburg / Duchenne Trunk Lean):**
   - 중둔근·소둔근 약화 시 단일지지 외전 모멘트(`2.5–3× BW`) 결손을 보완하기 위해:
     - **Trendelenburg 보행:** 지지 반대측(유각측) 골반이 아래로 처짐.
     - **Duchenne 보상 보행:** 상체를 환측으로 **`10–15°` 측굴**시켜 외부 내전 모멘트암을 `0`에 가깝게 줄임.
     - **"2-Degree Rule" (임상 운동학):** 유각기 **골반 경사 `2°` ≈ 수직 발 들림 `1 cm`** (슬관절 굴곡 `10°`와 동등)이므로 에너지 비용이 크고 요방형근 과사용·요통·슬외반을 유발함에도 환자가 허리/골반 보행에 의존하게 됩니다.

### 3.2 `500 Hz` MuJoCo 실측 Before vs After (`175 cm / 75 kg / EU 41`)

| 임상 필드 시나리오 | 상태 | 보폭 (`cm`) | 우측 발 들림 (`cm`) | 발 끌림 (`%`) | 외측 회선 (`cm`) | 골반 롤 / 허리 요 (`°`) | 보조력 | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **완전마비 (PT + BWS)** | `NO ROBOT` | `0.0` | `0.0` | — | — | `0.0 / 0.0` | — | **COLLAPSE (`0.29 s`)** |
| **완전마비 (PT + BWS)** | `+Exo/PT/BWS` | **`39.7`** | **`5.6`** | `10%` | `9.3` | **`5.6 / 7.2`** | **`BWS 216.4 N · PT 3.9 N`** | **PASS** |
| **발 끌림 · 회선보행** | `NO ROBOT` | `12.3` | `2.4` | **`76%`** | **`10.8`** | `4.6 / 8.4` | — | **COMPENS.** |
| **발 끌림 · 회선보행** | `+12-DOF EXO` | **`37.8`** | **`5.8`** | **`12%`** (`-84%`) | **`8.0`** (`-26%`) | `6.7 / 5.3` | — | **PASS** |
| **허리 · 골반 보상 보행** | `NO ROBOT` | `8.0` | `2.9` | `74%` | `7.3` | **`11.7 / 10.3`** | — | **COMPENS.** |
| **허리 · 골반 보상 보행** | `+12-DOF EXO` | **`37.0`** | **`5.1`** | **`12%`** | `7.8` | **`6.6 / 5.1`** (`-44%/-50%`) | — | **PASS** |
