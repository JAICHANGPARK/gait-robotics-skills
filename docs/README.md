# 보행 장애 · 로보틱스 딥리서치 지식 베이스 (`docs/`)

본 `docs/` 디렉토리는 **병원용 재활치료 로봇**(완전·불완전마비)과 **일상 보행보조용 초경량 로봇(`< 3 kg`)**의 공학적 설계·제어·임상 근거를 동료 심사(Peer-reviewed) 논문과 국제 표준만으로 정리한 **딥리서치 지식 베이스**입니다.

---

## 1. 문서 목록

| 문서 | 핵심 주제 | 주요 검증 논문 / 표준 |
| :--- | :--- | :--- |
| [01-gait-disorders-clinical-research.md](./01-gait-disorders-clinical-research.md) | 척수손상(SCI), 뇌졸중 편마비, 파킨슨 FOG, 뇌성마비(CP) 첨족/웅크림 보행, 노인 보행속도 MCID 임상 메타분석 및 공학 설계 매핑 | Miller (2016), Mehrholz (2020), Kim (2024), Lerner (2017), Perera (2006), Kong (WalkON Suit) |
| [02-biomechanics-energetics-and-power-output.md](./02-biomechanics-energetics-and-power-output.md) | 생체 관절 일률, 원위부 질량 페널티, **Mooney Augmentation Factor (AF)**, **Yandell 물리 인터페이스 손실**, 대사 비용 절감 연구 계보 | Collins (2015), Browning (2007), Mooney (2014), Yandell (2017), Zhang (2017), Ding (2018), Kim (2019), Sawicki (2020), Slade (2022), Luo (2024) |
| [03-actuator-physics-mechatronics-and-kinematics.md](./03-actuator-physics-mechatronics-and-kinematics.md) | 전자기 공극 반경 스케일링($\tau \propto r^2 L$), QDD/SEA 물리, **Näf 관절 정렬 오차 보상 분류체계**, Atalante·WalkON Suit 메카트로닉스 | Wensing (2017), Yu (2020), Pratt & Williamson (1995), Näf (2019), Harib (2018), Kong (WalkON Suit) |
| [04-advanced-control-neurointerfaces-and-ai.md](./04-advanced-control-neurointerfaces-and-ai.md) | **Hybrid Zero Dynamics (HZD)**, **Control Barrier Functions (CBF)**, **경막외 척수자극(EES) / 뇌-척수 인터페이스(BSI)**, Sim-to-Real RL & 신경근골격 모델링 | Harib (2018), Ames (2019), Wagner (2018), Lorach (2023), Luo (2024), Peng (2021), Sartori/Durandau (2012/2019) |
| [05-open-source-mechanical-cae-and-eda-stack.md](./05-open-source-mechanical-cae-and-eda-stack.md) | **14대 오픈소스 기계공학·전동기 CAE·Web 3D·AI EDA 스택** (SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD, Pyleecan/Elmer/CalculiX, Three.js/glTF/meshopt/Model Viewer, **OpenPE & Backplane Works**) | 전체 14개 GitHub 오픈소스 저장소 + 축경 간섭 전파 프로토콜 |
| [06-electric-motor-and-driver-physics-research.md](./06-electric-motor-and-driver-physics-research.md) | **전동기(BLDC/PMSM) & 3상 모터드라이버 심화 물리** — FSCW, 맥스웰 전단, Bertotti 철손, NdFeB 열감자, Kolar & Round DC-Link, Harnefors & Nee IMC, Si vs eGaN 6대 손실·데드타임·밀러 `dV/dt` | Seok (2015), Wensing (2017), Yu (2020), Bertotti (1988), Kolar & Round (2006), Harnefors & Nee (1998), TI/Infineon 앱노트 |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16대 오픈소스 휴머노이드 RL · Sim-to-Real · VLA 생태계** — `IsaacLab`, `mujoco_playground`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2` (Legacy Isaac Gym 경고 포함) | 16개 GitHub 오픈소스 저장소 + 외골격 Layer-0 HOCBF 안전 매핑 |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com 15선 PCB 팁 · Gemini AI-EDA · PrimePCB 20-Gate · 2026 GitHub AI-PCB 생태계** — `FFC` 접점 오류, `0.0%` Gerber 플레인 누락, `0.4 mm` QFN 병목, `kicad-mcp-pro`, `kicad-pcb-workflow`, `tscircuit`, `atopile`, `OpenPE`, `Kelvin` | X.com 15포스트 + `arxiv.org/abs/2612.31262` |
| [09-wearable-gait-robot-ble-gatt-specification.md](./09-wearable-gait-robot-ble-gatt-specification.md) | **웨어러블 보행로봇 BLE GATT 프로파일 명세서 & `56` UUID 레지스트리** — 공용 SIG(`0x1805`/`0x181C`/`0x183E`/`0x2B29`/`0x2B2A`/`0x2BED`), **MCUmgr SMP · NUS**, 커스텀 `7a40xxxx-...`, `31 B` Advertising, **C99/Dart/Swift/Kotlin 생성** | Bluetooth 5.3/6.0/6.1/6.2 + LE Secure Connections |
| [10-joint-to-central-sensor-bus-architecture.md](./10-joint-to-central-sensor-bus-architecture.md) | **관절 ↔ 중앙 보드 2계층 센서·구동기 통신 & 거리 제한 명세** — `I2C (<=0.10m/400pF)` · `SPI (<=0.12m)` · `UART TTL (<=0.30/0.50m)` · `Analog` · `RS-422/BiSS-C` · `CAN-FD` · `EtherCAT`, **7대 린터 & C99 집계기** | `CAN-FD (1/5 Mbps)` / `EtherCAT (100BASE-TX)` |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./11-interactive-cutaway-explainers-and-visual-qa.md) | **인터랙티브 서브시스템 컷어웨이 해설서 · 4상태 시각 QA · 원문 인용 검증 (`boraiks/illustrate` 패턴)** — 선언적 `subject.json` 검증, 부유 부품/무출처 차단, 6대 보행로봇 서브시스템 해설 HTML, 동반 스킬 연동 가이드 | `boraiks/illustrate` (MIT) + WebGL 1.0 + Headless Chrome |
| [12-motor-angle-encoders-magnetic-offaxis-inductive.md](./12-motor-angle-encoders-magnetic-offaxis-inductive.md) | **모터 각도 엔코더 리서치** — 경방향 착자 자석, `Hall`/`AMR`/`iGMR`/`TMR`, `AS5600`/`AS5047P`/`MT6835`/`MA732`/`TLE5012B`, **`RM44` vs `RJ45`**, 중공축 `AksIM-2`/`iC-MU`/`IncOder`/레졸버 & 듀얼 엔코더 아키텍처 | ams · MagnTek · MPS · Infineon · RLS/Renishaw · iC-Haus · Celera |
| [13-gait-odometry-distance-speed-and-cadence.md](./13-gait-odometry-distance-speed-and-cadence.md) | **실시간 보행 오도메트리 — 이동거리 · 속도 · 보폭 · 케이던스 · `10MWT`/`6MWT`** — 지지발 2링크 FK + 발 IMU ZUPT 선형 디트렌드 융합, 오검출 차단, C++20/C99 | Foxlin (2005), Skog (2010), Robinson (1987), Perera (2006) |
| [14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md](./14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md) | **임상 마스터 FSM · 회전/후진 · 걸림/미끄러짐/낙상 회복 · `6.5 Hz` 클로누스 억제 · 인체 치수 전파 (`v1.42.0`)** — 발 끌림 방지 통합 계층 + sEMG `MDF` 근피로 AAN + 온라인 ICP + 트레드밀/BWS | Eng (1994), Hof (2005), Pratt (2006), Winter (2009), De Luca (1984), IEC 80601-2-78 |
| [15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](./15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) | **SCI 완전/불완전마비 환자 체중·BMI 문헌 리서치 · `135.30 kg` 풀로드 물리 · 12대 풀스택 설계 교훈 (`Rev 1.0 → 6.4`)** — `foot_scale` ZMP 발끝 마진, `clinical_24_1` 권선 사이징, 3단계 측방 스트레스, 상용 FDA 허용 체중 비교 | Spungen (2003), Gorgey (2007), Laughton (2009), Winter (2009), NSCISC, ISO 10535, FDA 510(k) |
| [16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md](./16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) | **BLE/Wi-Fi 전파인증 하드웨어·회로 · `SAR`/`MPE` · 오픈소스 EM 시뮬레이션 스택 (`v1.43.0`)** — 모듈 재사용 판별(`FCC 15.203`), 고조파 LPF/`SWF`/`DTM`, 동시 송신 SAR 합산, **`openEMS`·`gerber2ems`·`AWS Palace`·`scikit-rf`·`Ngspice RF`** | KC `KS X 3126`, FCC `15.247/KDB 447498`, CE RED `EN 300 328/62479`, TELEC, SRRC |
| [17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md](./17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) | **해부학적 근골격(18 Rajagopal 근육) · Voigt 연조직 pHRI · 2분절 MTP · 다중심 무릎 ICR · `MyoSuite/MyoLegs` 80-근육 착의 디지털 트윈 (`Rev 6.7`)** — `±15 mm` ICR 슬라이더 전단/피부압 실증(`38.3 → 24.5 kPa`), `MAS 3` 경직 반사 | Rajagopal (2016), Riener & Edrich (1999), Schiele (2006/2009), Yandell (2017), Näf (2019), MyoSuite |
| [18-scientific-foundations-theories-papers-and-standards.md](./18-scientific-foundations-theories-papers-and-standards.md) | **핵심 이론 · 검증된 동료심사 논문(`51` 고유 DOI) · 국제 표준(`40+`) · 오픈소스 생태계(`45+`) 총람** — 27개 스킬 × 이론 × 논문 × 표준 마스터 추적표 | 전체 27종 스킬 · `docs/01`–`docs/20` 검증 문헌 통합 |
| [19-iec62304-software-configuration-management-and-lifecycle.md](./19-iec62304-software-configuration-management-and-lifecycle.md) | **의료기기 소프트웨어 형상관리(SCM) & 수명주기 규격 심층 가이드 (`v1.44.0`)** — `IEC 62304` Clause 5–9 (A/B/C 전면 적용 Clause 8/9), `IEEE 828-2012` SCMP/FCA/PCA, `ISO 13485`, 식약처 MFDS STED/KGMP, **FDA 2023 Basic vs Enhanced & Section 524B SBOM**, EU MDR Annex II / `MDCG 2019-11` | IEC 62304:2006+AMD1:2015, IEEE 828-2012, ISO 13485:2016, FDA June 2023, MDCG 2019-11 |
| [20-master-orchestration-asme-vv40-hil-and-reliability.md](./20-master-orchestration-asme-vv40-hil-and-reliability.md) | **통합 마스터 오케스트레이터 · ASME V&V 40 16-코너 불확실성 스윕 · HIL 잔차 검증 · 27-스킬 CI 신뢰성 인증 (`v1.46.0`)** — 단일 SSOT(`robot_ssot_manifest.json`) SHA-256 전파, 10대 교차 정합성 게이트, 인간/공인시험소 출하 사인오프 체크리스트 | ASME V&V 40-2018, NASA-STD-7009A, IEC 80601-2-78, IEC 60601-1 Table 24 |
| [21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md](./21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md) | **강체 동역학 · 야코비안 · `SE(3)` PoE · 하이브리드 GRF/충격 맵 · VHIP/Flywheel-LIPM · Joseph EKF · DARE LQR & `@sarthakforges` 4대 교과서 총람 (`v1.46.x`)** | Lynch & Park (2017), Åström & Murray (2021), Corke (2023), Thrun et al. (2005), Westervelt (2003) |
| [22-user-personalization-hilo-bo-cmaes-and-rma.md](./22-user-personalization-hilo-bo-cmaes-and-rma.md) | **사용자별 개인화 · HiLO (`GP-BO` / `CMA-ES`) · `Locked-Weight RMA` · 다회차 재활 감량 (`v1.47.0`)** — 일반 보행자 + 6대 질환 3분 캘리브레이션, 즉시 롤백, Zero-Heap C99/C++20 프로파일 | Zhang (2017), Ding (2018), Slade (2022), Perera (2006), FDA AI/ML PCCP |
| [23-per-board-temperature-sensing-and-thermal-telemetry.md](./23-per-board-temperature-sensing-and-thermal-telemetry.md) | **보드별 온도센서 배치 · NTC 단선/쇼트 진단 · `TMP117`/`TMP1075` `ALERT -> STO` · `8-byte CAN-FD` 열 텔레메트리 (`v1.48.0`)** — 7종 양산 PCB + 피부 접촉부 모니터링, Zero-Heap C99/C++20 | `IEC 60601-1` Table 24, `IEC 62133-2`, `IEC 80601-2-78` |
| [24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md](./24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md) | **골반 추진 보행 의도 · Hip-Hiking 자동 보상 · 15-IMU 분산 관절 융합 (`v1.49.0`)** — 백팩(`T8`) vs 천골(`S1`) 분리, `0.25×` Anti-Fight 순응 해제, 엔코더 교차검증(`6°/50 ms`) & 월드좌표 중력보상 | `IEC 80601-2-78`, Winter (2009), ReWalk/Ekso/WalkON |
| [25-clinical-gait-speed-credibility-and-realtime-validation.md](./25-clinical-gait-speed-credibility-and-realtime-validation.md) | **임상 보행 속도 신뢰성 기준 · `1.00×` 실시간 GIF 검증 (`v1.49.x`)** — 전문의 피드백 반영, **`MyoSuite 0.258 m/s` (Louie 2015 `0.26 m/s`)**, HTML5 `warpDoubleSupport()`, `audit_clinical_speed_and_realtime_credibility()` | Louie (2015), Perry (1995), Studenski (2011), Miller (2016) |
| [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./26-pcb-connector-orientation-and-mating-cable-bom.ko.md) | **PCB 커넥터 방향(`46/46`) · `J_HMI_PANEL` (`F_PANEL` GPIO) · `JointRing-6L` 모터 포트(`UVW/BRAKE/ENC`) · 발목 전원 정합성(`Rev 4.3, 927 FPs`) · 케이블/핀아웃 BOM** — KiCad 10 `rot=0°` 출구 벡터표, `audit_kicad_connector_orientations()` + `audit_exo_interboard_power_parity()`, `4/4` 동기화 `.kicad_sch` `ERC 0` | KiCad 10.0.9, Kelvin v0.2.6, JST GH/XH, Phoenix MKDS, IEC 60601-1 |
| [27-unified-realtime-telemetry-and-control-room.ko.md](./27-unified-realtime-telemetry-and-control-room.ko.md) | **BLE 완전 배제 · 무부하 실시간 관제(`CAN-FD` 0% 스니퍼 / `LAN9252` DMA / `RTT` / `microSD`) · HMI 우선순위 · 발열 검증** — 6노드 Cauer RC 열 해석기, `gait_telemetry_hub.h` | `IEC 60601-1`, `SEGGER RTT`, `EtherCAT`, `CAN-FD 5M` |
| [paper/main.pdf](./paper/main.pdf) ([`main.tex`](./paper/main.tex) · [`references.bib`](./paper/references.bib) · [`README.md`](./paper/README.md)) | **arXiv 프리프린트 논문 (`v1.49.0`, 영문 LaTeX/PDF)** — 임상 배경(보행장애·완전/불완전마비), 28종 풀스택 스킬 아키텍처, **4계층 실시간 SW/제어 알고리즘**(CTC·Tustin DOB·RK4 ESO·HZD·HOCBF·AAN·골반 의도/15-IMU 융합·ROS 2·C99/C++20), `docs/21–24`, ASME V&V 40 16-코너 검증 & `EXO-12DOF` vs. `GaitLite-W1` 사례 연구 | 92건 Crossref+DataCite 검증 참고문헌 (79 + 국제 표준 13) |
| [SKILLS-SPECIFICATION.md](./SKILLS-SPECIFICATION.md) | **28종 풀스택 스킬 공식 명세서 (`v1.49.0`, 5대 도메인 그룹 정렬)** — 전역 안전/좌표 규약, 스킬 간 데이터 흐름, 입출력/CLI/검증 게이트 | 전체 28종 스킬 + MFDS/FDA/EU MDR/IEC/ISO/IPC/ASME 표준 |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./PLUGIN-ECOSYSTEM-CODESIGN.md) | 27종 풀스택 스킬 + Antigravity 공식 **Blender · CAD · MuJoCo · Hardware Design · Planning & Control · Overview** 플러그인 7단계 Co-Design 가이드 | 전체 생태계 통합 |

### 1.2 하드웨어 · 전장 · 조립 · 출하 감사 설계 명세서 (`.ko.md`)

| 문서 | 핵심 주제 | 대상 제품군 |
| :--- | :--- | :--- |
| [CAD_DESIGN_SPECIFICATION.ko.md](./CAD_DESIGN_SPECIFICATION.ko.md) | 12-DOF 재활 외골격 기구·커버·길이조절부·내부 PCB 통합 CAD 설계 명세서 | `EXO-12DOF` (`Rev 6.1`) |
| [GAITLITE_W1_DESIGN_SPEC.ko.md](./GAITLITE_W1_DESIGN_SPEC.ko.md) | 초경량 `< 3 kg` 일상 보행보조 고관절 로봇 CAD·금형/3DP·DFM 설계 명세서 | `GaitLite-W1` |
| [BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md](./BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) | `15S4P LiFePO4` / `8S2P` 배터리 팩, Smart BMS, 충전 회로 및 보호 소자 설계서 | 공통 (`EXO-12DOF` / `GaitLite-W1`) |
| [ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md](./ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) | 시스템 전장부, AWG 배선, 퓨즈 `I²t`, 커넥터 핀아웃, 이중화 E-Stop/STO 규격서 | 공통 |
| [COMM_BUS_AND_HARNESS_SPEC.ko.md](./COMM_BUS_AND_HARNESS_SPEC.ko.md) | 관절 ↔ 중앙보드 통신 버스(`CAN-FD` / `EtherCAT` / `RS-422`) 신호무결성 및 하네스 사양서 | 공통 |
| [EXO12DOF_ASSEMBLY_GUIDE.ko.md](./EXO12DOF_ASSEMBLY_GUIDE.ko.md) | `EXO-12DOF` 부품별·모듈별·PCB 통합 현장 조립 작업지도서 (ISO 13485 WI) | `EXO-12DOF` (`Rev 6.1`) |
| [GAITLITE_W1_ASSEMBLY_GUIDE.ko.md](./GAITLITE_W1_ASSEMBLY_GUIDE.ko.md) | `GaitLite-W1` 부품별·모듈별·PCB 통합 현장 조립 작업지도서 (ISO 13485 WI) | `GaitLite-W1` |
| [PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md](./PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) | 실물 발주·출하 전 풀스택 설계 검증 감사 리포트 | 공통 |

---

## 2. 랜드마크 정량 성과 비교표 (Verified Milestones)

| 연구 | 대상 / 플랫폼 | 핵심 방법론 | 보고된 대표 정량 성과 |
| :--- | :--- | :--- | :--- |
| **Collins et al. (2015, *Nature*)** | 건강 성인 / 무동력 발목 외골격 | 스프링-클러치 수동 탄성 회수 | 보행 대사 비용 **`-7.2%`** |
| **Miller et al. (2016, *Med. Devices*)** | 척수손상(SCI) 메타분석 | 동력 외골격 보행 훈련 | 훈련 후 **`76%`** 무보조 자립 보행 (낙상 `4.4%`, 골절 `3.4%`) |
| **Lerner et al. (2017, *Sci. Transl. Med.*)** | 소아 뇌성마비 웅크림 보행 | 동력 슬관절 신전 외골격 | **`6/7명`**이 정형외과 수술 수준에 필적하는 신전 개선 (평균 최대 `~13°`, 개별 최대 `~20.7°`) |
| **Zhang et al. (2017, *Science*)** | 건강 성인 / 테더드 발목 | CMA-ES HiLO 개인화 | 무토크 대비 대사 비용 **`-24.2%`** |
| **Kim et al. (2019, *Science*)** | 건강 성인 / 휴대형 소프트 고관절 | 걷기/달리기 자동 전환 슈트 | 대사 비용 걷기 **`-9.3%`**, 달리기 **`-4.0%`** |
| **Slade et al. (2022, *Nature*)** | 건강 성인 / 실세계 발목 | 휴대형 ML 개인화 최적화 | 실세계 보행 대사 비용 **`-17%`** |
| **Kim et al. (2024, *Nature Medicine*)** | 파킨슨 FOG 환자 / 소프트 고관절 의복 | 실시간 고관절 굴곡 보조 | 실내 동결 시간 **`39 ± 16% → 0%`**, 보행 거리 **`+55%`**, 변동성 **`-25%`** |
| **Luo et al. (2024, *Nature*)** | 건강 성인 / 휴대형 고관절 | 무실험 시뮬레이션 RL (`Sim-to-Real`) | 대사 비용 걷기 **`-24.3%`**, 달리기 **`-13.1%`**, 계단 **`-15.4%`** |

---

## 3. 문서 ↔ 스킬·스크립트 추적성 매트릭스

| 딥리서치 문서 | 연계 스킬 | 직접 구현·검증 스크립트 |
| :--- | :--- | :--- |
| `01-gait-disorders-clinical-research.md` | `gait-robotics-algorithms`, `gait-robot-validation-regulatory` | `gait_phase_estimator.py`, `clinical_outcome_analyzer.py` |
| `02-biomechanics-energetics-and-power-output.md` | `gait-robot-design-blender`, `gait-robot-lightweight-daily-wearable` | `actuator_sizing.py` (`compute_augmentation_factor`), `bowden_cable_model.py` |
| `03-actuator-physics-mechatronics-and-kinematics.md` | `gait-robot-design-blender`, `gait-robot-electronics-firmware`, `gait-robot-pcb-hardware-design`, `gait-robot-electrical-system-harness` | `actuator_sizing.py`, `foc_current_loop_sim.py`, `pcb_and_driver_designer.py`, `electrical_system_harness_designer.py`, `urdf_mjcf_exporter.py` |
| `04-advanced-control-neurointerfaces-and-ai.md` | `gait-robotics-algorithms`, `gait-robot-active-control-software`, `gait-robot-interactive-simulator`, `gait-robot-ai-llm-integration` | `aan_impedance_controller.py` (`cbf_rom_safety_filter`), `balance_and_mpc.py`, `active_controller_codegen.py`, `dob_and_eso_observer.py`, `mujoco_gait_sim.py`, `llm_safety_guardrail.py` |
| `05-open-source-mechanical-cae-and-eda-stack.md` | `gait-robot-opensource-cad-cae-web3d`, `gait-robot-design-blender`, `gait-robot-pcb-hardware-design` | `opensource_cad_cae_web3d_builder.py`, `pcb_enclosure_cad_generator.py`, `full_eda_board_generator.py` |
| `06-electric-motor-and-driver-physics-research.md` | `gait-robot-pcb-hardware-design`, `gait-robot-electronics-firmware`, `gait-robot-design-blender`, `gait-robot-opensource-cad-cae-web3d` | `motor_and_driver_physics_analyzer.py`, `foc_current_loop_sim.py`, `actuator_sizing.py` |
| `07-humanoid-rl-sim2real-open-source-ecosystem.md` | `gait-robot-rl-sim2real`, `gait-robot-interactive-simulator` | `rl_env_and_dr_builder.py`, `rl_policy_shield_and_export.py`, `exoskeleton_3d_builds_studio.py` |
| `08-ai-gemini-pcb-design-tips-and-ecosystem.md` | `gait-robot-pcb-hardware-design` | `pcb_14point_preorder_auditor.py` (`--primepcb`), `ai_pcb_artwork_planner.py`, `full_eda_board_generator.py` |
| `09-wearable-gait-robot-ble-gatt-specification.md` | `gait-robot-esp32-nrf-firmware`, `gait-robot-wireless-ble-mobile-control` | `wearable_ble_spec_generator.py`, `esp32_nrf_firmware_generator.py`, `wireless_ble_circuit_and_app_designer.py` |
| `10-joint-to-central-sensor-bus-architecture.md` | `gait-robot-electronics-firmware`, `gait-robot-ros2-integration` | `joint_central_bus_architect.py`, `canfd_bus_budget.py`, `ros2_package_generator.py` |
| `11-interactive-cutaway-explainers-and-visual-qa.md` | `gait-robot-3d-engineering-builds` | `subsystem_cutaway_explainer.py`, `explainer_qa_and_quote_verifier.py` |
| `12-motor-angle-encoders-magnetic-offaxis-inductive.md` | `gait-robot-electronics-firmware`, `gait-robot-materials-and-components`, `gait-robot-pcb-hardware-design`, `gait-robot-bearings-motors-and-drivetrain` | `motor_angle_encoder_designer.py`, `parts_search_and_bom_exporter.py`, `foc_current_loop_sim.py`, `joint_central_bus_architect.py` |
| `13-gait-odometry-distance-speed-and-cadence.md` | `gait-robotics-algorithms` | `gait_odometry_and_spatiotemporal_estimator.py`, `test_gait_odometry.py` |
| `14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md` | `gait-robotics-algorithms`, `gait-robot-active-control-software`, `gait-robot-ros2-integration` | `clinical_fsm_turning_and_recovery_controller.py`, `swing_clearance_and_sts_controller.py`, `balance_and_mpc.py`, `active_leg_dynamics_ctc.py`, `active_controller_codegen.py`, `ros2_package_generator.py` |
| `15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md` | `gait-robot-interactive-simulator`, `gait-robotics-algorithms`, `gait-robot-design-blender`, `gait-robot-bearings-motors-and-drivetrain`, `gait-robot-electrical-system-harness`, `gait-robot-assembly-guide` | `mujoco_gait_sim.py` (`compute_anthropometric_control_params`, `audit_before_after_disorder_correction`, `compute_pmsm_foc_bus_telemetry`, `audit_coronal_perturbation_stress`), `test_simulator.py` |
| `16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md` | `gait-robot-emc-kc-certification`, `gait-robot-wireless-ble-mobile-control`, `gait-robot-pcb-hardware-design` | `emc_kc_and_grounding_analyzer.py`, `wireless_ble_circuit_and_app_designer.py`, `rf_opensource_em_sim_exporter.py`, `pcb_14point_preorder_auditor.py` |
| `17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md` | `gait-robot-interactive-simulator`, `gait-robot-design-blender` | `anatomical_phri_and_myosuite_builder.py`, `test_anatomical_phri_and_myosuite.py` |
| `18-scientific-foundations-theories-papers-and-standards.md` | 전체 27종 스킬 (Group A–E) | 전 스킬 `SKILL.md` · `references/*.md` · `docs/01`–`docs/20` 과학적 근거/DOI/표준 총람 |
| `19-iec62304-software-configuration-management-and-lifecycle.md` | `gait-robot-iec62304-sw-lifecycle-cm`, `gait-robot-medical-certification` | `iec62304_sw_cm_generator.py`, `iec62304_cm_compliance_auditor.py`, `test_iec62304_sw_cm_and_lifecycle.py` |
| `20-master-orchestration-asme-vv40-hil-and-reliability.md` | `gait-robot-master-orchestrator` | `master_robot_orchestrator.py`, `reliability_and_hil_trust_auditor.py`, `verify_all_skills_reliability.py`, `test_master_orchestrator_and_reliability.py` |
| `21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md` | `gait-robot-active-control-software`, `gait-robotics-algorithms`, `gait-robot-design-blender` | `hybrid_leg_3dof_and_se3_dynamics.py`, `ekf_and_state_space_control.py`, `active_leg_dynamics_ctc.py`, `balance_and_mpc.py`, `actuator_sizing.py` |
| `22-user-personalization-hilo-bo-cmaes-and-rma.md` | `gait-robot-user-personalization-hilo`, `gait-robot-rl-sim2real` | `hilo_personalization_engine.py`, `test_hilo_personalization.py` |
| `26-pcb-connector-orientation-and-mating-cable-bom.ko.md` | `gait-robot-pcb-hardware-design`, `gait-robot-electrical-system-harness` | `pcb_passive_protection_auditor.py` (`audit_kicad_connector_orientations`, `audit_exo_interboard_power_parity`), `test_pcb_passive_protection_auditor.py` |
| `27-unified-realtime-telemetry-and-control-room.ko.md` | `gait-robot-interactive-simulator`, `gait-robot-thermal-stress-testing`, `gait-robot-assembly-guide` | `unified_telemetry_control_room.py`, `thermal_and_stress_simulator.py`, `lego_manual_booklet_generator.py` |
| `COMM_BUS_AND_HARNESS_SPEC.ko.md` | `gait-robot-comm-bus-signal-integrity`, `gait-robot-electrical-system-harness` | `comm_bus_si_analyzer.py`, `cable_harness_nailboard_generator.py` |
| `CAD_DESIGN_SPECIFICATION.ko.md` · `GAITLITE_W1_DESIGN_SPEC.ko.md` | `gait-robot-technical-drawings`, `gait-robot-design-blender` | `iso_drawing_engine.py`, `occt_step_to_iso_drawings.py`, `length_adjuster_iso_drawing.py` |
| `PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md` | `gait-robot-thermal-stress-testing`, `gait-robot-vision-perception`, `gait-robot-medical-certification` | `airflow_cfd_heatsink_simulator.py`, `thermal_and_stress_simulator.py`, `terrain_hazard_classifier.py`, `medical_cert_gap_auditor.py` |
