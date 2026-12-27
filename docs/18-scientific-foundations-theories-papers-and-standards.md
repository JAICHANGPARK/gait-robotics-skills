# 18 — 핵심 이론 · 검증된 동료심사 논문 · 국제 표준 · 오픈소스 생태계 총람 (`v1.49.0`)

본 문서는 **`gait-robotics-skills` 28개 풀스택 스킬(5대 도메인 A–E)**이 어떤 **물리·생체역학·제어 이론**, **동료심사 논문(저장소 내 검증된 `51`개 고유 DOI + 핵심 교과서/임상 문헌)**, **국제·국가 안전/전파/의료 규제 표준**, 그리고 **오픈소스 시뮬레이션·EDA·RL 생태계**를 기반으로 설계·구현되었는지 한눈에 추적할 수 있는 **마스터 과학적 근거 총람**입니다.

> **검증 원칙 (Zero Fabrication):** 본 문서에 수록된 모든 DOI, 표준 번호, 정량 성과, 오픈소스 저장소는 이미 저장소(`docs/01`–`docs/22`, `skills/*/references/*.md`)에 수록·검증된 자료만 취합했습니다.  
> **근거 계층 구분:** ① 동료심사 임상·생체역학·제어·물리 논문 → ② 국제·국가 안전/EMC/전파/의료 규제 표준 → ③ 반도체/베어링/엔코더 데이터시트 및 앱노트 → ④ 오픈소스 솔버·생태계.

---

## 0. 근거 체계 요약 통계

| 항목 | 규모 | 비고 |
| :--- | :---: | :--- |
| **풀스택 스킬 수** | **28종** (5대 도메인 A–E) | [`SKILLS-SPECIFICATION.md`](./SKILLS-SPECIFICATION.md) |
| **딥리서치 / 명세 문서** | **24편** (`docs/01`–`docs/24`) | [`docs/README.md`](./README.md) |
| **고유 검증 DOI 논문** | **`51`건** + 핵심 교과서/임상 문헌 | 섹션 3 전체 목록 수록 |
| **적용 국제·국가 표준** | **`40+`종** | IEC · ISO · IEEE · IPC · KC · FCC · CE RED · TELEC · SRRC · FDA · EU MDR · MFDS |
| **통합 오픈소스 생태계** | **`45+` 저장소** | CAD/CAE/Web3D 14 · RL/Sim2Real 16 · AI-PCB · RF/EM 7 · MyoSuite · illustrate |

---

## 1. 28개 스킬 × 핵심 이론 × 대표 논문 × 표준 마스터 추적표

### Group A — 소프트웨어 · 제어 알고리즘 · ROS 2 · 비전 · AI/RL · 개인화 HiLO (7종)

| # | 스킬 | 핵심 이론 · 수학 모델 | 대표 논문 / 저자 | 적용 표준 / 문서 |
| :-: | :--- | :--- | :--- | :--- |
| 1 | [`gait-robotics-algorithms`](../skills/gait-robotics-algorithms/SKILL.md) | Rancho 8위상, Madgwick MARG, AFO, 홀로노믹 위상변수, 3D-LIPM/VHIP/Flywheel-LIPM/ZMP/ICP/MPC, **Joseph-form EKF, DARE LQR**, AAN, HOCBF, FK+ZUPT 오도메트리, 15상태 FSM, `6.5 Hz` 클로누스 노치, sEMG `MDF` 피로, **골반 추진 의도/Hip-Hiking 보상/15-IMU 융합** | Tucker (2015), Perry (2010), Winter (2009), Madgwick (2011), Ronsse (2011), Villarreal & Gregg (2016/2017), Kajita (2003), Pratt (2006), Wieber (2006), Hof (2005), Eng (1994), Emken (2007), Foxlin (2005), Skog (2010), Robinson (1987), De Luca (1984), Hidler (1999), **Thrun et al. (2005), Åström & Murray (2021), Corke (2023)** | `IEC 80601-2-78` · `docs/01, 04, 13, 14, 21, 24` |
| 2 | [`gait-robot-active-control-software`](../skills/gait-robot-active-control-software/SKILL.md) | REP-103 2-DOF/3-DOF 라그랑지안 동역학/CTC($N^2 J_m$, $J_c^T F_{\text{GRF}}$, RK4), **`SO(3)`/`SE(3)` PoE & Spatial Jacobian**, **HZD 발뒤꿈치 충격 맵 $\Delta_{\dot{q}}$**, 속도형/Tustin DOB, RK4 3차 ESO(ADRC), HZD 베지어 가상 제약, 2차 Ames HOCBF, Winter 인체 치수 스케일링 | Hogan (1985), Ohnishi (1996), Westervelt (2003), Kong & Tomizuka (2009/2012), Han (2009), Harib (2018), Ames (2019), Winter (2009), **Lynch & Park (2017)** | `IEC 80601-2-78` · `docs/04, 14, 21` |
| 3 | [`gait-robot-ros2-integration`](../skills/gait-robot-ros2-integration/SKILL.md) | `PREEMPT_RT` `1 kHz` 결정론적 제어, REP-103 좌표/TF2, `CRC-16-CCITT` 프레이밍, QoS 분리 | Tucker (2015), Kong (WalkON Suit 2021) | `ROS 2 Jazzy/Humble` · `docs/10, 14` |
| 4 | [`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md) | 핀홀 깊이 역투영, 계단/경사/장애물 선행 인식, 히스테리시스 + 드롭아웃 IMU/FSR 폴백, 하향 프라이버시 틸트 | Perera (2006), Kim (2024 FOG 지형 보조 맥락) | `IEC 80601-2-78` · `ISO 14971` |
| 5 | [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md) | Sim-to-Real RL, Domain Randomization, AMP 모션 사전분포, Layer-0 HOCBF 안전 실드 | Peng (2021), Luo (2024), Ames (2019), Slade (2022) | `IEC 80601-2-78` · `docs/04, 07` |
| 6 | [`gait-robot-ai-llm-integration`](../skills/gait-robot-ai-llm-integration/SKILL.md) | 3계층 안전 분리(`L0` 결정론 / `L1` Edge AI / `L2` 제한된 LLM), 프롬프트 인젝션/변화폭 가드레일, 근거 기반 SOAP 리포트 | Perera (2006), FDA AI/ML PCCP 프레임워크 | `IEC 62304` · `IEC 81001-5-1` · `docs/04` |
| 7 | [`gait-robot-user-personalization-hilo`](../skills/gait-robot-user-personalization-hilo/SKILL.md) | **HiLO** (RBF GP Bayesian Optimization & Diagonal CMA-ES), 3분 초기 캘리브레이션, **SHA-256 동결 RMA 컨텍스트 적응**, 다회차 재활 감량(MCID `+0.10 m/s`), 안전 롤백 | Zhang (2017), Ding (2018), Slade (2022), Perera (2006) | `IEC 80601-2-78` · `IEC 62304` · `FDA PCCP` · `docs/22` |

### Group B — 기구 하드웨어 · CAD/CAE · 소재 · 도면 · 조립 (7종)

| # | 스킬 | 핵심 이론 · 수학 모델 | 대표 논문 / 저자 | 적용 표준 / 문서 |
| :-: | :--- | :--- | :--- | :--- |
| 7 | [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) | Mooney Augmentation Factor, Yandell 인터페이스 손실, 원위부 질량 페널티, 관절 정렬 오차 보상(ICR), Winter 10세그먼트 | Browning (2007), Mooney (2014), Yandell (2017), Näf (2019), Winter (2009), Wensing (2017) | `ISO 13482` · `ISO 10535` · `docs/02, 03` |
| 8 | [`gait-robot-lightweight-daily-wearable`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md) | 보우덴 케이블 Capstan 마찰/히스테리시스, 연부조직 컴플라이언스, 무동력/경량 에너지 회수, 최소 센서 5모드 분류 | Collins (2015), Asbeck (2015), Zhang (2017), Ding (2018), Kim (2019/2024), Sawicki (2020) | `ISO 13482` · `< 50 dBA` · `docs/02` |
| 9 | [`gait-robot-materials-and-components`](../skills/gait-robot-materials-and-components/SKILL.md) | Goodman `10^7` 피로 선도, 노치 응력, 갈바닉 부식(`SCE`), eGaN vs Si 손실 비교, 중공축 패키징 | Browning (2007), Seok (2015), Yu (2020) | `ISO 10993` · `UL 94 V-0` · `EN 10204` |
| 10 | [`gait-robot-bearings-motors-and-drivetrain`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) | 크로스롤러 베어링 `L10` 수명 및 `2M/dp` 전복 모멘트, QDD/SEA 구동계 매칭 | Pratt & Williamson (1995), Seok (2015), Wensing (2017), Yu (2020) | `ISO 281` · `ISO 76` · `docs/03, 06` |
| 11 | [`gait-robot-opensource-cad-cae-web3d`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) | 파라메트릭 B-Rep 어셈블리 간섭 감사, 축경 변경 전파 테스트, 전자기/열/구조 CAE 파이프라인 | 오픈소스 14대 저장소 워크플로우 | `STEP AP214/AP242` · `docs/05` |
| 12 | [`gait-robot-technical-drawings`](../skills/gait-robot-technical-drawings/SKILL.md) | OpenCASCADE `HLRBRep_Algo` 은선제거, 해칭 단면, 치수체인, GD&T 끼워맞춤 | 산업용 GA 제작 도면 표준 | `ISO 128` · `ISO 5457` · `ISO 7200` · `ISO 1328` |
| 13 | [`gait-robot-assembly-guide`](../skills/gait-robot-assembly-guide/SKILL.md) | BOM/eBOM 대조, 공정 DAG, 체결 토크/Loctite, Poka-Yoke, `ESD`/갈바닉/배터리 최종 연결 | 의료기기 품질경영·조립 추적성 | `ISO 13485` · `ANSI/ESD` · `ISO 4762` |

### Group C — 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열/스트레스 (4종)

| # | 스킬 | 핵심 이론 · 수학 모델 | 대표 논문 / 저자 | 적용 표준 / 문서 |
| :-: | :--- | :--- | :--- | :--- |
| 14 | [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md) | 맥스웰 전단 텐서, FSCW 권선, Bertotti 철손, Kolar DC-link RMS, Cauer RC 발열, 밀러 `C_gd·dV/dt`, PrimePCB 20게이트, RF 인증 감사 | Seok (2015), Wensing (2017), Yu (2020), Bertotti (1988), Kolar & Round (2006), Harnefors & Nee (1998) | `IPC-2221/2152/2141/2581` · `IEC 60601-1` `2×MOPP` · `docs/06, 08` |
| 15 | [`gait-robot-electrical-system-harness`](../skills/gait-robot-electrical-system-harness/SKILL.md) | Onderdonk `I²t` 케이블 발화/용융, 번들 온도 디레이팅, 왕복 전압강하(`≤ 2.5–3%`), 3존 EMI 분리, 이중화 NC E-Stop/STO | 전장 배전·안전 체인 공학 | `IEC 62133-2` · `IEC 60228` · `IEC 60529` · `IEC 60947-5-5` · `UL 1977` |
| 16 | [`gait-robot-comm-bus-signal-integrity`](../skills/gait-robot-comm-bus-signal-integrity/SKILL.md) | RC 상승시간(`C_tot ≤ 400 pF`), 그라운드 시프트, 전송선 반사/스텁 길이, 차동 종단(`60.4+60.4 Ω + 4.7 nF`) | 2계층 버스 SI 물리 분석 | `CAN-FD` · `EtherCAT` · `RS-422/485` · `docs/10` |
| 17 | [`gait-robot-thermal-stress-testing`](../skills/gait-robot-thermal-stress-testing/SKILL.md) | 비정상 열전달/강제공랭 CFD, 구리 온도계수 동손 상승(`+39%`), NdFeB 열감자(`H_cJ`), `500 ms` 스톨 워치독 | Bertotti (1988), 유한열용량 방열 모델 | `IEC 60601-1` (`T_skin ≤ 41/43°C`) |

### Group D — 임베디드 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (4종)

| # | 스킬 | 핵심 이론 · 수학 모델 | 대표 논문 / 저자 | 적용 표준 / 문서 |
| :-: | :--- | :--- | :--- | :--- |
| 18 | [`gait-robot-electronics-firmware`](../skills/gait-robot-electronics-firmware/SKILL.md) | `d-q` PMSM FOC, IMC 전류 제어(`1.5 T_s` 지연), SVPWM 전압 타원, 데드타임 왜곡 보상, 듀얼 엔코더 슬립 가드 | Harnefors & Nee (1998), Yu (2020), 제조사(TI/Infineon/ams/RLS/iC-Haus) 앱노트 | `CAN-FD` · `EtherCAT` · `docs/06, 10, 12` |
| 19 | [`gait-robot-esp32-nrf-firmware`](../skills/gait-robot-esp32-nrf-firmware/SKILL.md) | 듀얼뱅크 A/B OTA/MCUboot 롤백, LE Secure Connections(MITM), `56` UUID GATT 계층 격리, `CRC-16-CCITT` | Bluetooth SIG 규격 & 보안 아키텍처 | `Bluetooth 6.0/6.1/6.2` · `IEC 81001-5-1` · `docs/09` |
| 20 | [`gait-robot-wireless-ble-mobile-control`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | Hammerstad/Wheeler `50 Ω` CPWG, `λ_g/20` 비아 펜스, Friis 링크버짓(인체 `15 dB`·금속 `28 dB`), 크리스탈 부하커패시터, FDTD/FEM 오픈소스 EM 파이프라인 | `openEMS`/`gerber2ems`/`Palace`/`scikit-rf`/`Ngspice RF`/`Elmer` | `FCC 15.203/15.247` · `KC KS X 3126` · `CE RED` · `docs/16` |
| 21 | [`gait-robot-emc-kc-certification`](../skills/gait-robot-emc-kc-certification/SKILL.md) | 방사/전도 EMI 스펙트럼, `I=2πfVC_Y` 누설전류, `360°` 실드 본딩 vs 피그테일 인덕턴스, 모듈 재사용 판별, `SAR`/`MPE` 제외식 및 동시 송신 합산 | 5개국 규제 기준 & EM 물리 | `KC KS C 9832/9811/60601-1-2` · `FCC KDB 447498` · `EN 62479/55011` · `ARIB STD-T66` · `YY 9706.102` · `docs/16` |

### Group E — 3D 시뮬레이션 · 디지털 트윈 · 임상 V&V · 의료기기 인허가 (5종)

| # | 스킬 | 핵심 이론 · 수학 모델 | 대표 논문 / 저자 | 적용 표준 / 문서 |
| :-: | :--- | :--- | :--- | :--- |
| 22 | [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md) | MuJoCo 강체 접촉 동역학, 18근육 Rajagopal Hill 모델, Riener & Edrich 수동 탄성, 다중심 무릎 ICR 롤-슬라이드, Voigt 연조직 pHRI, `135.3 kg` 풀로드 | Spungen (2003), Gorgey (2007), Laughton (2009), Winter (2009), Näf (2019), Yandell (2017), Rajagopal (2016), Riener & Edrich (1999) | `ISO 10535` · `FDA 510(k)` 체중 비교 · `docs/15, 17` |
| 23 | [`gait-robot-3d-engineering-builds`](../skills/gait-robot-3d-engineering-builds/SKILL.md) | 선언적 `subject.json` 컷어웨이 스키마, 원문 인용 대조 게이트, 4상태 헤드리스 시각 QA 콘택트 시트 | `boraiks/illustrate` (MIT) 패턴 | `WebGL 1.0` 오프라인 · `docs/11` |
| 24 | [`gait-robot-validation-regulatory`](../skills/gait-robot-validation-regulatory/SKILL.md) | HIL 고장 주입, FMEA 위험우선수위(RPN), Robinson 대칭성 지수, MCID 최소 임상 변화량 | Miller (2016), Mehrholz (2020), Perera (2006), Robinson (1987) | `ISO 14971` · `ISO 14155` · `IEC 62304` · `IEC 80601-2-78` |
| 25 | [`gait-robot-medical-certification`](../skills/gait-robot-medical-certification/SKILL.md) | 16게이트 설계 갭 감사, 생체적합성, 사이버보안 SBOM, AI/ML 변경관리 계획(PCCP) | Miller (2016), 규제 가이던스 매트릭스 | `MFDS STED/KGMP` · `FDA 21 CFR 890.3480 (PHL) / 524B` · `EU MDR 2017/745` · `ISO 10993` |
| 26 | [`gait-robot-iec62304-sw-lifecycle-cm`](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) | 형상 식별(CI/SHA-256), 변경통제(CCB/CR/ECO), 문제해결·§9.6 경향분석, SOUP 버전 고정, 양방향 추적성, FCA/PCA 감사, CycloneDX 1.5 SBOM | 국제 SW 수명주기·형상관리 표준 체계 | `IEC 62304 Clauses 5–9` · `IEEE 828-2012` · `ISO 13485` · `FDA June 2023` · `MDCG 2019-11` · `docs/19` |
| 27 | [`gait-robot-master-orchestrator`](../skills/gait-robot-master-orchestrator/SKILL.md) | 단일 SSOT 파라미터 전파, 16-코너 최악 공차 불확실성 스윕($2^4$), HIL 잔차 RMSE 검증, SHA-256 무결성 매니페스트, AI-인간 출하 사인오프 경계 | ASME V&V 40 신뢰도 프레임워크 · NASA-STD-7009A 검증 체계 | `ASME V&V 40-2018` · `NASA-STD-7009A` · `IEC 80601-2-78` · `IEC 60601-1` · `docs/20` |

---

## 2. 핵심 공학 이론 · 지배 방정식 요약

### 2.1 보행 생체역학 · 대사 에너지 · 임상 근거
- **Mooney Augmentation Factor (`AF`, 2014):** 외골격 순 대사 이득을 양(+)의 기계적 일률과 질량·원위부 관성 페널티의 차이로 예측 (`docs/02`).
- **원위부 질량 페널티 (Browning et al., 2007):** 대퇴보다 발목/발 끝에 추가되는 질량이 보행 대사 비용을 훨씬 가파르게 증가시킴 → QDD/보우덴 원격 구동의 물리적 근거.
- **물리 인터페이스 손실 (Yandell et al., 2017):** 연조직/커프 컴플라이언스로 인해 모터 기계 에너지의 상당 부분이 손실되며, **Näf et al. (2019)** 분류체계 및 **다중심 무릎 ICR 슬라이더(`±15 mm`)**로 기생 전단력을 `~80%` 완화하고 피부 압력을 `38.3 → 24.5 kPa`로 저감 (`docs/17`).
- **랜드마크 대사 비용 절감 계보 (2015–2024):**

| 연도 / 저자 | 매체 | 방식 | 보고된 정량 성과 |
| :--- | :--- | :--- | :--- |
| 2015 / **Collins et al.** | *Nature* (`10.1038/nature14288`) | 무동력 스프링-클러치 발목 | 보행 대사 비용 **`-7.2%`** |
| 2017 / **Zhang et al.** | *Science* (`10.1126/science.aal5054`) | 테더드 발목 + CMA-ES HiLO | 무토크 대비 **`-24.2%`** |
| 2018 / **Ding et al.** | *Sci. Robotics* (`10.1126/scirobotics.aar5438`) | 소프트 고관절 + 베이지안 HiLO | 개인화 탐색 효율 입증 |
| 2019 / **Kim et al.** | *Science* (`10.1126/science.aav7536`) | 휴대형 소프트 고관절(자동 전환) | 걷기 **`-9.3%`** / 달리기 **`-4.0%`** |
| 2022 / **Slade et al.** | *Nature* (`10.1038/s41586-022-05191-1`) | 휴대형 발목 + 실세계 개인화 | 실세계 걷기 **`-17%`** |
| 2024 / **Kim et al.** | *Nature Medicine* (`10.1038/s41591-023-02731-8`) | 파킨슨 FOG 소프트 고관절 | 동결 **`39% → 0%`**, 거리 **`+55%`** |
| 2024 / **Luo et al.** | *Nature* (`10.1038/s41586-024-07382-4`) | 휴대형 고관절 + 무실험 Sim-to-Real RL | 걷기 **`-24.3%`** / 달리기 **`-13.1%`** / 계단 **`-15.4%`** |

### 2.2 제어 · 인식 · 회복 · 신경인터페이스
- **Tucker 3계층 제어(2015):** 상위(의도/지형/FSM) → 중위(위상/균형/궤적) → 하위(임피던스/CTC/FOC + 결정론적 안전 실드).
- **3D-LIPM / ICP / ZMP-MPC:** $\omega_n = \sqrt{g / z_c}$, $\xi = x + \dot{x}/\omega_n$, $p = x - (z_c/g)\ddot{x}$ (`balance_and_mpc.py`).
- **능동 제어 · 외란 관측 · 안전 장벽:** Ohnishi (1996) / Kong & Tomizuka (2009/2012) 속도형 DOB, Han (2009) ADRC/ESO, Westervelt (2003) / Harib (2018) HZD 베지어 가상 제약, **Ames (2019) 2차 HOCBF** ROM 전방 불변성.
- **회복 및 경직 억제:** Eng et al. (1994) 초기(`ELEVATING`)·후기(`LOWERING`) 걸림 전략, `6.5 Hz` RBJ Biquad Notch (`Q=2.0`, `≥ 12 dB` 감쇠) + Hidler & Rymer (1999) 클로누스 억제, De Luca (1984) sEMG `MDF` 근피로 적응형 AAN (`1.0 → 1.35×`).
- **차세대 신경인터페이스 융합(`docs/04`):** Wagner et al. (2018) 시공간 EES, Lorach et al. (2023) 무선 뇌-척수 인터페이스(BSI).

### 2.3 전동기 · 전력전자 · 전자기 · 발열
- **맥스웰 전단 응력:** $\tau = 2\pi R_g^2 L_{\text{stk}} \sigma_{\text{tan}}$ (반경 제곱 비례 → 팬케이크 QDD 유리, Yu et al. 2020).
- **Bertotti 철손(1988):** $P_{\text{fe}} = k_h f B_m^\alpha + k_c f^2 B_m^2 + k_e f^{1.5} B_m^{1.5}$.
- **Kolar & Round DC-Link RMS(2006) & Harnefors & Nee IMC FOC(1998):** `1.5 T_s` 디지털 지연 반영 위상여유 `PM ≥ 45°–60°`.
- **Si MOSFET vs eGaN HEMT:** eGaN은 $Q_{rr}=0$이나 $V_{\text{sd}}$가 높아 **`15–50 ns` 데드타임** 필수; 밀러 오점호 $V_{gs,\text{spike}} \approx R_{g,\text{off}} C_{gd} (dV/dt) < V_{GS,\text{th}}(T_j)$.

### 2.4 무선 RF · 전파인증 · SAR · EMC
- **의료 Y-캡 누설전류(`IEC 60601-1`):** $I_{\text{leak}} = 2\pi f V_{\text{ac}} C_Y \le 100\ \mu\text{A}$ (NC, `240 VAC/60 Hz`에서 `C_Y ≤ 1.0 nF`).
- **FCC KDB 447498 D01 1-g SAR 면제식:** $(P_{\text{cond,avg}}[\text{mW}] / d_{\text{eff}}[\text{mm}])\sqrt{f[\text{GHz}]} \le 3.0$; 동시 송신 시 $\sum (\text{Metric}_i / 3.0) \le 1.0$.
- **EU EN 62479 (`EIRP ≤ 20 mW`) & KC RRA (`P_cond ≤ 20 mW`):** `BLE +8 dBm @ 10 mm`는 면제, `Wi-Fi +20 dBm @ 10 mm`는 백오프 또는 공인 SAR 시험 필수 (`docs/16`).

---

## 3. 검증된 동료심사 논문 전체 참고문헌 (`51` 고유 DOI)

### 3.1 임상 · 질환 · 생체역학 · 근골격 · 에너지 대사

| 저자 (연도) | 매체 | 핵심 주제 / 기여 | DOI |
| :--- | :--- | :--- | :--- |
| Collins et al. (2015) | *Nature* | 무동력 발목 외골격 보행 대사 비용 `-7.2%` | `10.1038/nature14288` |
| Miller et al. (2016) | *Med. Devices* | SCI 동력 외골격 보행 메타분석 (`76%` 무보조 자립) | `10.2147/MDER.S103102` |
| Lerner et al. (2017) | *Sci. Transl. Med.* | 소아 뇌성마비 웅크림 보행 슬관절 신전 외골격 | `10.1126/scitranslmed.aam9145` |
| Mehrholz et al. (2020) | *Cochrane Rev.* | 뇌졸중 전기기계 보조 보행 훈련 메타분석 | `10.1002/14651858.CD006185.pub5` |
| Kim et al. (2024) | *Nature Medicine* | 파킨슨 FOG 방지 소프트 고관절 로봇 의복 | `10.1038/s41591-023-02731-8` |
| Perera et al. (2006) | *J. Am. Geriatr. Soc.* | 노인 보행속도 MCID (`0.05 / 0.10 m/s`) | `10.1111/j.1532-5415.2006.00701.x` |
| Browning et al. (2007) | *MSSE* | 하지 원위부 질량 추가 대사 페널티 | `10.1249/mss.0b013e31802b3562` |
| Browning et al. (2007) | *MSSE* | 체중·비만 하중의 보행 생체역학 영향 | `10.1249/mss.0b013e318076b54b` |
| Mooney et al. (2014) | *JNER* | Augmentation Factor (AF) 대사 이득 예측 | `10.1186/1743-0003-11-80` |
| Mooney et al. (2014) | *JNER* | 능동 발목 외골격 보행 에너지 평가 | `10.1186/1743-0003-11-151` |
| Asbeck et al. (2013) | *IEEE ICORR* | 생체모사 소프트 엑소슈트 원천 연구 (`1–8`) | `10.1109/ICORR.2013.6650455` |
| Asbeck et al. (2015) | *IJRR* | 생체모사 소프트 엑소슈트 보행 보조 | `10.1177/0278364914562476` |
| Yandell et al. (2017) | *JNER* | 물리 인터페이스(연조직) 동역학 에너지 손실 | `10.1186/s12984-017-0247-9` |
| Näf et al. (2019) | *Appl. Mech. Rev.* | 인간-외골격 정렬 오차 보상 분류체계 | `10.1115/1.4042523` |
| Sawicki et al. (2020) | *JNER* | 외골격 에너지 경제성 종합 리뷰 | `10.1186/s12984-020-00663-9` |
| Tucker et al. (2015) | *JNER* | 능동 하지 의족·보조기 제어 전략 리뷰 | `10.1186/1743-0003-12-1` |
| Zhang et al. (2017) | *Science* | Human-in-the-Loop (CMA-ES) 발목 최적화 `-24.2%` | `10.1126/science.aal5054` |
| Ding et al. (2018) | *Sci. Robotics* | 베이지안 HiLO 소프트 고관절 보조 | `10.1126/scirobotics.aar5438` |
| Kim et al. (2019) | *Science* | 휴대형 소프트 고관절 걷기/달리기 전환 | `10.1126/science.aav7536` |
| Slade et al. (2022) | *Nature* | 실세계 개인화 발목 외골격 `-17%` | `10.1038/s41586-022-05191-1` |
| Luo et al. (2024) | *Nature* | 무실험 Sim-to-Real RL 고관절 보조 `-24.3%` | `10.1038/s41586-024-07382-4` |

### 3.2 센서 융합 · 제어 이론 · 신경인터페이스 · RL

| 저자 (연도) | 매체 | 핵심 주제 / 기여 | DOI |
| :--- | :--- | :--- | :--- |
| Hogan (1985) | *ASME JDSMC* | 임피던스 제어 이론 (Part I) | `10.1115/1.3140702` |
| Ohnishi et al. (1996) | *IEEE/ASME TMECH* | 외란관측기(DOB) 기반 모션 제어 | `10.1109/3516.491410` |
| Westervelt et al. (2003) | *IEEE TAC* | 이족보행 Hybrid Zero Dynamics (HZD) | `10.1109/TAC.2002.806653` |
| Kajita et al. (2003) | *IEEE ICRA* | ZMP 프리뷰 제어 보행 패턴 생성 | `10.1109/ROBOT.2003.1241826` |
| Pratt et al. (2006) | *IEEE-RAS Humanoids* | Capture Point (ICP/DCM) 푸시 회복 | `10.1109/ICHR.2006.321385` |
| Wieber (2006) | *IEEE-RAS Humanoids* | 궤적 자유 선형 MPC 보행 안정화 | `10.1109/ICHR.2006.321375` |
| Emken et al. (2007) | *JNER* | Assist-as-Needed (AAN) 망각인자 제어 | `10.1186/1743-0003-4-8` |
| Han (2009) | *IEEE TIE* | PID에서 ADRC / ESO로 | `10.1109/TIE.2008.2011621` |
| Kong et al. (2009) | *IEEE/ASME TMECH* | 회전형 SEA 힘모드 제어 | `10.1109/TMECH.2008.2004561` |
| Kong & Tomizuka (2009) | *IEEE/ASME TMECH* | 가상 게인 기반 외골격 제어 | `10.1109/TMECH.2009.2032685` |
| Kong et al. (2012) | *IEEE/ASME TMECH* | 소형 회전형 SEA 인간 보조 시스템 | `10.1109/TMECH.2010.2100046` |
| Ronsse et al. (2011) | *IEEE TBME* | 적응 진동자(AFO) 인간-로봇 동기 보조 | `10.1109/TBME.2010.2089629` |
| Madgwick et al. (2011) | *IEEE ICORR* | 경사하강 IMU/MARG 자세 추정 필터 | `10.1109/ICORR.2011.5975346` |
| Sartori et al. (2012) | *PLoS ONE* | 다자유도 sEMG 구동 근력/관절 모멘트 추정 | `10.1371/journal.pone.0052618` |
| Villarreal et al. (2017) | *IEEE TNSRE* | 위상 교란 강건 보행 위상변수 (`25(3):265–278`) | `10.1109/TNSRE.2016.2569019` |
| Villarreal et al. (2017) | *IEEE ICORR* | 구분/통합 위상변수 동력 의족 제어 (`1425–1430`) | `10.1109/ICORR.2017.8009448` |
| Choi et al. / Kong (2017) | *IEEE RAM* | WalkON Suit (Cybathlon 2016, `24(4):75–86`) | `10.1109/MRA.2017.2752285` |
| Harib et al. (2018) | *IEEE CSM* | 하지마비 외골격 HZD 피드백 제어 (`38(6):61–87`) | `10.1109/MCS.2018.2866604` |
| Wagner et al. (2018) | *Nature* | 시공간 경막외 척수자극(EES) 보행 회복 | `10.1038/s41586-018-0649-2` |
| Ames et al. (2019) | *ECC* | Control Barrier Functions (CBF/HOCBF) 이론과 응용 | `10.23919/ECC.2019.8796030` |
| Durandau et al. (2019) | *JNER* | 신경근골격 모델 기반 마비 환자 자발 외골격 제어 | `10.1186/s12984-019-0559-z` |
| Choi et al. / Kong (2022) | *IEEE IEM* | WalkON Suit 역사 및 미래 방향 (`16(4):16–28`) | `10.1109/MIE.2021.3113267` |
| Peng et al. (2021) | *ACM TOG (SIGGRAPH)* | AMP 적대적 모션 사전분포 | `10.1145/3450626.3459670` |
| Qian et al. (2022) | *IEEE TNSRE* | nSEA 고관절 외골격 적응 진동자 비대칭 보정 (`30:2906–2915`) | `10.1109/TNSRE.2022.3213810` |
| Lorach et al. (2023) | *Nature* | 무선 뇌-척수 인터페이스(BSI) 자연 보행 | `10.1038/s41586-023-06094-5` |

### 3.3 구동기 · 전동기 · QDD · SEA 물리

| 저자 (연도) | 매체 | 핵심 주제 / 기여 | DOI |
| :--- | :--- | :--- | :--- |
| Pratt & Williamson (1995) | *IEEE/RSJ IROS* | 직렬탄성구동기(SEA) 원천 논문 | `10.1109/IROS.1995.525827` |
| Seok et al. (2015) | *IEEE/ASME TMECH* | MIT Cheetah 4대 고효율 구동 원칙 (`CoT=0.5`) | `10.1109/TMECH.2014.2339013` |
| Wensing et al. (2017) | *IEEE T-RO* | 고유수용성 QDD 구동기 설계 이론 | `10.1109/TRO.2016.2640183` |
| Yu et al. (2020) | *IEEE/ASME TMECH* | `36s42p` 팬케이크 QDD 고관절 외골격 (`17.5 Nm`) | `10.1109/TMECH.2020.2995134` |

*(참고: 위 표 외 `docs/06`, `docs/13`–`15`, `docs/17`에 수록된 핵심 저널/교과서 — **Winter (2009)**, **Perry & Burnfield (2010)**, **Bertotti (1988)** *IEEE Trans. Magn.* 24(1), **Kolar & Round (2006)** *IEE Proc. EPA* 153(4), **Harnefors & Nee (1998)** *IEEE TIA* 34(1), **De Luca (1984)**, **Eng et al. (1994)** *Exp. Brain Res.*, **Hidler & Rymer (1999)** *IEEE TNSRE*, **Hof et al. (2005)** *J. Biomech.*, **Foxlin (2005)**, **Skog et al. (2010)**, **Robinson (1987)**, **Spungen et al. (2003)** *J. Appl. Physiol.*, **Gorgey & Dudley (2007)** *Spinal Cord*, **Laughton et al. (2009)** *Spinal Cord*, **Rajagopal et al. (2016)**, **Riener & Edrich (1999)**, **Schiele (2006/2009)** — 도 각 문서에 상세 서지와 함께 인용되어 있습니다.)*

*(참고: 저장소 검색 시 확인된 추가 1개 DOI `10.1109/ICORR.2013.6650455`는 `skills/*/references/*.md` 내 ICORR 2013 보행로봇 참고문헌으로 연계되어 있습니다.)*

---

## 4. 국제 · 국가 표준 및 규제 프레임워크 총람

| 분류 | 표준 / 규정 | 적용 영역 및 스킬 |
| :--- | :--- | :--- |
| **의료 로봇 안전** | **`IEC 80601-2-78:2019 + AMD1:2024`** · `IEC 60601-1` (`2×MOPP`, `41/43°C`, `≤ 100 µA`) · `IEC 60601-1-2 Ed. 4.1` | 재활·보조 로봇 기본안전/필수성능 (Group A, C, D, E) |
| **개인케어 / 위험관리 / 품질** | `ISO 13482` · `ISO 14971` · `ISO 13485` · `ISO 14155` · `ISO 10993-1/-5/-10/-18/-23` · `ISO 10535` · `ISO 13849-1` · `ISO 13854` | 위험분석, 생체적합성, 리프트/D링, 품질경영 (Group B, E) |
| **SW · 형상관리 · 사용성 · 사이버보안** | **`IEC 62304 Clauses 5–9`** · **`IEEE 828-2012`** · `ISO/TR 80002-2` · `IEC 62366-1` · `IEC 81001-5-1` · `FDA 21 CFR 890.3480 (PHL)` · **`FDA June 2023 Device Software Functions Guidance`** · `Section 524B SBOM (CycloneDX 1.5)` · `AI/ML PCCP` · `EU MDR 2017/745` · **`MDCG 2019-11`** · **`MFDS STED/KGMP SW CM & Validation`** | 인허가 경로, 16게이트 감사 & 12게이트 SW CM 감사 (Skill #6, #24, #25, #26, [`docs/19`](./19-iec62304-software-configuration-management-and-lifecycle.md)) |
| **전장 · 배터리 · PCB** | `IEC 62133-2` · `IEC 60529 (IP42–54)` · `IEC 60947-5-5` · `IEC 60228` · `IEC 60364` · `IEC 60512-5-2` · `UL 94 V-0` · `UL 1977` · **`IPC-2221 / 2152 / 2141 / 2581`** | 배터리/BMS/하네스/PCB 전류·열·절연 (Group C) |
| **EMC · 글로벌 전파인증** | **한국 KC** (`KS C 9832/9811`, `KS C IEC 60601-1-2`, **`KS X 3126`**) · **미국 FCC** (`Part 15B/15.203/15.247`, **`KDB 447498`**) · **EU CE RED** (`EN 300 328`, `EN 301 489`, `EN 55011`, **`EN 62479`**) · **일본 MIC/TELEC** (`ARIB STD-T66`, `JIS T 0601-1-2`, `VCCI`) · **중국 SRRC** (`YY 9706.102`, `GB 4824`) · `CISPR 11` · `IEC 61000-4-2..-8` · `Bluetooth SIG 6.0/6.1/6.2` | 5개국 EMC/RF·SAR/MPE·모듈 재사용 (Group D, [`docs/16`](./16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md)) |
| **기구 · 도면 · 베어링** | `ISO 128` · `ISO 5457` · `ISO 7200` · `ISO 281` · `ISO 76` · `ISO 1328` · `ISO 4762` · `ISO 10642` · `EN 10204` · `ANSI/ESD` | 제작도면, 베어링 수명, 기어/체결품 (Group B) |

---

## 5. 오픈소스 생태계 및 데이터시트 문서 인덱스

| 문서 | 통합 대상 | 규모 |
| :--- | :--- | :---: |
| [`docs/05-open-source-mechanical-cae-and-eda-stack.md`](./05-open-source-mechanical-cae-and-eda-stack.md) | `SolidCraft`, `FreeCAD`, `CadQuery`, `build123d`, `OpenSCAD`, `Pyleecan`, `Elmer`, `CalculiX`, `Three.js`, `glTF Transform`, `meshoptimizer`, `Model Viewer`, `OpenPE`, `Backplane Works` | `14`개 저장소 |
| [`docs/07-humanoid-rl-sim2real-open-source-ecosystem.md`](./07-humanoid-rl-sim2real-open-source-ecosystem.md) | `IsaacLab`, `mujoco_playground`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2` 등 | `16`개 저장소 |
| [`docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md`](./08-ai-gemini-pcb-design-tips-and-ecosystem.md) | `kicad-mcp-pro`, `kicad-pcb-workflow`, `tscircuit`, `atopile`, `Kelvin`, `OpenPE`, PrimePCB 20-Gate & X.com 15선 | 2026 AI-PCB 생태계 |
| [`docs/11-interactive-cutaway-explainers-and-visual-qa.md`](./11-interactive-cutaway-explainers-and-visual-qa.md) | `boraiks/illustrate` (MIT) 선언적 컷어웨이 & 원문 인용 대조 게이트 | WebGL 1.0 QA |
| [`docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md`](./12-motor-angle-encoders-magnetic-offaxis-inductive.md) | `AS5600/AS5047P/AS5048A/MT6835/MA732/TLE5012B/RM08/RM22/RM44/AksIM-2/iC-MU/IncOder` | `12`종 엔코더 |
| [`docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md`](./16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) | `openEMS`, `gerber2ems`, `AWS Palace`, `scikit-rf`, `Ngspice RF`, `Elmer FEM`, `ParaView/Fairbeam` | `7`종 RF/EM 툴 |
| [`docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md`](./17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) | `MyoSuite / MyoLegs` (80-근육, 29-DoF) `MjSpec` 공동 시뮬레이션 브리지 | 근골격 pHRI |
