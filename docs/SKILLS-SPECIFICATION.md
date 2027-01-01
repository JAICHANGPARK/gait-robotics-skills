# Gait Robotics Full-Stack Suite — 스킬 명세서 (Skills Specification)

> **버전:** `v1.50.0` | **스킬 수:** 29종 풀스택 모듈 (**5대 도메인 그룹 정렬**) | **런타임:** **`uv` 기반 Python 3.12** (`.python-version` / `pyproject.toml`, 표준 라이브러리 전용 · 선택 extra `sim`/`cad`/`rf`) · Bun 내장 전용 | **라이선스:** MIT

본 문서는 보행장애 환자(완전마비 SCI AIS A/B, 불완전마비 뇌졸중·AIS C/D·뇌성마비·파킨슨·노인 보행약화)용 **병원 재활치료 로봇** 및 **일상 보행보조용 초경량 로봇(`< 3 kg`)**을 개발하기 위한 **29종 에이전트 스킬 공식 명세서**입니다.

> **디렉토리 호환성 안내:** Antigravity / Claude Code / OpenAI Codex 플러그인 로더와 CI 검증 규칙과의 100% 호환성을 위해 디스크상의 물리 경로는 1단계 플랫 구조(`skills/<skill-id>/SKILL.md`)를 그대로 유지하며, 본 명세서 및 4개 언어 README에서 **5대 공학 도메인 그룹(A~E)**으로 논리 분류·정렬해 관리합니다.  
> **과학적 근거 · 논문 · 표준 총람:** 28개 스킬 전체의 기반 이론, 검증된 `51`개 고유 DOI 동료심사 논문, `40+` 국제 표준은 [`18-scientific-foundations-theories-papers-and-standards.md`](./18-scientific-foundations-theories-papers-and-standards.md)에서, 의료기기 소프트웨어 형상관리(IEC 62304 Clause 5–9)는 [`19`](./19-iec62304-software-configuration-management-and-lifecycle.md), 마스터 오케스트레이션/ASME V&V 40은 [`20`](./20-master-orchestration-asme-vv40-hil-and-reliability.md), 강체 동역학/EKF/LQR은 [`21`](./21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md), 사용자별 HiLO 개인화(`GP-BO`/`CMA-ES`/`Locked-Weight RMA`)는 [`22`](./22-user-personalization-hilo-bo-cmaes-and-rma.md)에서 확인할 수 있습니다.

---

## 1. 명세 개요 및 전역 불변 규칙 (Global Invariants)

### 1.1 크로스 에이전트 매니페스트 및 마켓플레이스 카탈로그
| 에이전트 | 매니페스트 / 카탈로그 경로 | 버전 |
| :--- | :--- | :---: |
| Python (`uv`) | [`pyproject.toml`](../pyproject.toml) · [`.python-version`](../.python-version) | `1.50.0` (`3.12`) |
| Google Antigravity | [`plugin.json`](../plugin.json) | `1.50.0` |
| Claude Code (Plugin) | [`.claude-plugin/plugin.json`](../.claude-plugin/plugin.json) | `1.50.0` |
| Claude Code (Marketplace) | [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) | `1.50.0` |
| OpenAI Codex (Plugin) | [`.codex-plugin/plugin.json`](../.codex-plugin/plugin.json) | `1.50.0` |
| OpenAI Codex (Marketplace) | [`.agents/plugins/marketplace.json`](../.agents/plugins/marketplace.json) | `local (./)` |

### 1.2 단위계 및 좌표계 규약 (SI & REP-103)
- **내부 단위계:** SI 단위(`m`, `kg`, `s`, `rad`, `Nm`, `A`, `V`, `W`)만 사용하며 도(`deg`) 변환은 UI/리포트 경계에서만 수행합니다.
- **좌표계:** 오른손 좌표계 **REP-103 Z-up** (`+X` 전방, `+Y` 좌측, `+Z` 상방)을 Blender, URDF, MuJoCo, ROS 2 전체에 통일 적용합니다.
- **매달린 하지(`-Z`) 회전 부호:** 고관절 굴곡 `-Y`, 고관절 내/외전(Roll) `+X`, 고관절 내/외회전(Yaw) `+Z`, 무릎 굴곡 `+Y`, 발목 배굴(Dorsiflexion) `-Y`, 발목 Roll `+X`.

### 1.3 전역 하드 안전 불변 규칙 ([`rules/AGENTS.md`](../rules/AGENTS.md))
| 영역 | 강제 기준 / 표준 |
| :--- | :--- |
| 제어 안전 감독기 | **IEC 80601-2-78:2019 + AMD1:2024** — 피크 토크 클램프, 슬루율(`dτ/dt`), 이중 가상 ROM + 기계적 하드스톱, 과속 점성 감쇠, `1 kHz` 기준 `< 5–10 ms` 통신 워치독 |
| 장애별 안전 폴백 | **완전마비(SCI AIS A/B):** 붕괴 방지용 감쇠/유지 브레이크 잠금 · **불완전마비/일상형:** 경직 충돌 방지용 순응 해제(Compliant Release) |
| PCB & 모터 드라이버 | 독립 **하드웨어 STO**, `V_DS ≥ 1.5 × V_clamp`, 4선 켈빈 션트(`≥ 2×` 정격), 데드타임 `100–300 ns`, **IPC-2221** `ΔT ≤ 20°C`, **IEC 60601-1** `2×MOPP` + Type BF 절연 슬롯 |
| 시스템 전장부 & 하네스 | **IEC 62133-2** 배터리 팩 + Smart BMS + 주 퓨즈, AC 충전기 모션 인터록, 이중화 NC E-Stop→STO, 왕복 전압강하 `≤ 3%`(`≤ 2.5%` 목표), 키드 커넥터, 관절 굽힘 반경 `≥ 8× OD`, 3존 EMI 분리, `IEC 60529 IP42–IP54` |
| 무선 · 전파인증 & EMC | **KC(`KS X 3126`/`KS C 9832`) · FCC(`15.203`/`15.247`/`KDB 447498`) · CE RED(`EN 300 328`/`EN 62479`) · TELEC · SRRC** — `RP-SMA`/내장 `U.FL`, 고조파 LPF, `SWF`/`0 Ω` 전도 시험 포트, DTM 헤더, `λ_g/20` 비아 펜스, Y-캡 `≤ 100 µA` |
| 피부 온도 & 소음 | 접촉부 **`T_skin ≤ 41°C` (`43°C` 상한)**, 일상 보행보조기 **`< 50 dBA`** 목표 |

---

## 2. 5대 도메인 그룹 아키텍처 & End-to-End 데이터 흐름

```mermaid
flowchart TD
  A["Group A: 소프트웨어 · 제어 · ROS 2 · 비전 · AI/RL · 개인화 HiLO (7종)"]
  B["Group B: 기구 하드웨어 · CAD/CAE · 소재 · 도면 · 조립 (7종)"]
  C["Group C: 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열 (4종)"]
  D["Group D: 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (4종)"]
  E["Group E: 3D 시뮬레이션 · 디지털 트윈 · V&V · 의료기기 인허가 · SW 형상관리 · 마스터 오케스트레이터 · 적대적 비평가 (8종)"]

  A -->|"토크/치수/Zero-Heap C++20·C99"| B
  A -->|"제어 패키지/센서 요구"| E
  B -->|"URDF/MJCF/소재/베어링/BOM"| C
  B -->|"STEP/B-Rep 3D 모델"| E
  C -->|"17-PCB/전장/통신 SI/발열"| D
  D -->|"FOC/BLE GATT/전파·EMC 감사"| E
  C -->|"DFM/열/하네스 리포트"| E
```

---

## 3. 29종 스킬 마스터 요약 매트릭스 (5대 도메인 그룹 정렬)

| 그룹 | # | Skill ID | 담당 레이어 | 실행 스크립트 | 단위 테스트 |
| :--- | :-: | :--- | :--- | :-: | :-: |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 1 | [`gait-robotics-algorithms`](../skills/gait-robotics-algorithms/SKILL.md) | 인식·IMU/ZUPT·오도메트리(`docs/13`)·FSM/클로누스(`docs/14`)·**VHIP·EKF/LQR(`docs/21`)**·**골반 추진/15-IMU(`docs/24`)** | 15 (Py 14 + TS 1) | 84 Py + 6 TS |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 2 | [`gait-robot-active-control-software`](../skills/gait-robot-active-control-software/SKILL.md) | REP-103 2/3-DOF CTC·`SE(3)` PoE·충격 맵(`docs/21`)·Tustin DOB/RK4 ESO·HZD·HOCBF | 5 | 15 |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 3 | [`gait-robot-ros2-integration`](../skills/gait-robot-ros2-integration/SKILL.md) | ROS 2 Jazzy/Humble `ros2_control`·`crc16_ccitt` 코덱·`anthropometry:` YAML | 2 | 3 |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 4 | [`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md) | RGB-D/스테레오/ToF 카메라·계단/경사/장애물 인식·프라이버시·IMU/FSR 폴백 | 2 | 5 |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 5 | [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md) | Sim-to-Real RL·Domain Randomization·HOCBF 실드·Zero-Heap MLP | 2 | 3 |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 6 | [`gait-robot-ai-llm-integration`](../skills/gait-robot-ai-llm-integration/SKILL.md) | 3계층 Edge AI/LLM·가드레일·근거 기반 SOAP 임상 리포트 | 2 | 5 |
| **A. 소프트웨어 · 제어 · AI/RL · 개인화 (7)** | 7 | [`gait-robot-user-personalization-hilo`](../skills/gait-robot-user-personalization-hilo/SKILL.md) | **3분 캘리브레이션·Safe HiLO (`GP-BO`/`CMA-ES`)·`Locked-Weight RMA`·다회차 감량(`docs/22`)** | 1 | 10 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 8 | [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) | 구동기 사이징·Blender CAD·PCB 케이스 DFM/DFA·URDF/MJCF | 9 | 43 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 9 | [`gait-robot-lightweight-daily-wearable`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md) | `< 3 kg` 보우덴/소프트 엑소슈트·`< 50 dBA` UX·최소 센서 분류기 | 4 | 11 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 10 | [`gait-robot-materials-and-components`](../skills/gait-robot-materials-and-components/SKILL.md) | CFRP/Ti/Al 7075 피로·갈바닉·eGaN/Si·MISUMI/Mouser/디바이스마트/엘레파츠 BOM | 3 | 14 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 11 | [`gait-robot-bearings-motors-and-drivetrain`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) | THK `RB`/`RU` 베어링(`ISO 281/76`)·모터 제작 SVG/SOP·COTS 8게이트 호환 | 1 | 7 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 12 | [`gait-robot-opensource-cad-cae-web3d`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) | 12대 오픈소스 CAD/CAE/Web3D 통합·축경 간섭 전파 테스트 | 1 | 6 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 13 | [`gait-robot-technical-drawings`](../skills/gait-robot-technical-drawings/SKILL.md) | ISO 128/5457/7200 `.STEP`→OpenCASCADE HLR 도면·단면·BOM | 5 | 13 |
| **B. 기구 하드웨어 · CAD · 소재 · 제조 (7)** | 14 | [`gait-robot-assembly-guide`](../skills/gait-robot-assembly-guide/SKILL.md) | ISO 13485 부품별 조립 WI·Mermaid DAG·토크/Loctite·Poka-Yoke·EOL QC | 3 | 13 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (4)** | 15 | [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md) | 17-PCB(`8L/6L/4L/2L`)·A\* 라우팅·KiCad 9/10·PrimePCB 20게이트 + **RF 인증 감사** | 15 | 72 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (4)** | 16 | [`gait-robot-electrical-system-harness`](../skills/gait-robot-electrical-system-harness/SKILL.md) | 배터리 `S×P`·Smart BMS·AWG 하네스/`I²t` 화재·커넥터·E-Stop/STO | 5 | 22 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (4)** | 17 | [`gait-robot-comm-bus-signal-integrity`](../skills/gait-robot-comm-bus-signal-integrity/SKILL.md) | `I2C/UART/SPI` 2 m 한계 물리·`RS-422/BiSS-C/CAN-FD/EtherCAT` SI | 1 | 8 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (4)** | 18 | [`gait-robot-thermal-stress-testing`](../skills/gait-robot-thermal-stress-testing/SKILL.md) | 6대 극한 발열·CFD·**7-PCB `NTC`/`TMP117`/`TMP1075` 텔레메트리(`docs/23`)**·`41/43°C` 폴드백 | 3 | 21 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (4)** | 19 | [`gait-robot-electronics-firmware`](../skills/gait-robot-electronics-firmware/SKILL.md) | FOC·C99 SVPWM/STO·2계층 버스(`docs/10`)·12종 엔코더(`docs/12`)·IC/MCU 플래싱 | 7 | 32 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (4)** | 20 | [`gait-robot-esp32-nrf-firmware`](../skills/gait-robot-esp32-nrf-firmware/SKILL.md) | `nRF54L15/5340/52840`(Zephyr)·`ESP32-C5/C6/S3`(ESP-IDF)·`56` UUID(`docs/09`)·OTA | 2 | 18 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (4)** | 21 | [`gait-robot-wireless-ble-mobile-control`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | BLE 6.0/6.2 & Wi-Fi 6·`B7_RF_CERT_TEST`·SAR/모듈 게이트·**오픈소스 EM 6파일(`docs/16`)** | 2 | 14 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (4)** | 22 | [`gait-robot-emc-kc-certification`](../skills/gait-robot-emc-kc-certification/SKILL.md) | 5개국 KC/FCC/CE RED/TELEC/SRRC·**모듈 재사용·SAR/MPE·`.kicad_pcb` RF 감사(`docs/16`)** | 1 | 11 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 23 | [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md) | 오프라인 HTML5 Canvas·MuJoCo 3D·`135.3 kg` 풀로드(`docs/15`)·MyoSuite 착의 트윈(`docs/17`) | 5 | 37 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 24 | [`gait-robot-3d-engineering-builds`](../skills/gait-robot-3d-engineering-builds/SKILL.md) | 13-패널 3D 디지털 트윈·6대 서브시스템 컷어웨이·4상태 시각 QA(`docs/11`) | 5 | 22 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 25 | [`gait-robot-validation-regulatory`](../skills/gait-robot-validation-regulatory/SKILL.md) | HIL 다이나모·고장 주입·ISO 14971 FMEA·Perera MCID 임상 분석 | 2 | 4 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 26 | [`gait-robot-medical-certification`](../skills/gait-robot-medical-certification/SKILL.md) | MFDS / FDA 510(k) `PHL` / EU MDR 경로 & 16게이트 설계 갭 감사 | 2 | 7 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 27 | [`gait-robot-iec62304-sw-lifecycle-cm`](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) | **IEC 62304 §5–9·IEEE 828 SCMP·SOUP·추적성·CycloneDX 1.5 SBOM·12게이트 감사(`docs/19`)** | 2 | 10 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 28 | [`gait-robot-master-orchestrator`](../skills/gait-robot-master-orchestrator/SKILL.md) | **원샷 SSOT 오케스트레이터·ASME V&V 40 16-코너 스윕·HIL 잔차·27-스킬 CI 인증(`docs/20`)** | 3 | 10 |
| **E. 시뮬레이션 · V&V · 의료 인증 · SW CM · 오케스트레이션 · 적대적 비평가 (8)** | 29 | [`gait-robot-adversarial-design-critic`](../skills/gait-robot-adversarial-design-critic/SKILL.md) | **레드팀 적대적 설계 비평가 (`CRIT-01..CRIT-12`)**: 3축 길이조절·발목 정렬·코일/브레이크·팬 고정·그로밋·ECAD/MCAD·산출물 누락 강제 차단 | 1 | 4 |
| **합계** | **29** | **5대 도메인 그룹 · 29 Full-Stack Skills** | **SW/HiLO → 기구/제조 → PCB/전장/발열 → FW/무선/전파 → 시뮬/인증/SW CM/오케스트레이션/적대적 비평가** | **153 (Py 152 + TS 1)** | **723 Py + 6 TS** |

---

## 4. 도메인 그룹별 스킬 상세 명세서

### Group A — 소프트웨어 · 제어 알고리즘 · AI · 비전 · 강화학습 (6종)

#### A.1 `gait-robotics-algorithms`
- **진입 문서:** [`skills/gait-robotics-algorithms/SKILL.md`](../skills/gait-robotics-algorithms/SKILL.md)
- **핵심 범위:** 보행 위상 추정(IMU/sEMG/AFO), 충격 게이트 `R_sb` IMU/ZUPT, 실시간 FK+ZUPT 보행 오도메트리(`10MWT`/`6MWT`, `docs/13`), 발목·발 3중 접지 융합, 발 끌림 방지(`swing_clearance_and_sts_controller.py`), 임상 마스터 FSM·곡선/피벗 회전·후진·걸림/미끄러짐/낙상 회복·`6.5 Hz` 클로누스 노치·근피로 AAN·온라인 ICP·트레드밀/BWS(`docs/14`), 3D-LIPM/MPC(`zmp_bounds_from_foot`), 12-DOF 전신 SCI 생성기.
- **레퍼런스 (14종):** [`01`](../skills/gait-robotics-algorithms/references/01-biomechanics-and-control-hierarchy.md) · [`02`](../skills/gait-robotics-algorithms/references/02-perception-and-gait-phase-estimation.md) · [`03`](../skills/gait-robotics-algorithms/references/03-complete-paralysis-balance-and-trajectory.md) · [`04`](../skills/gait-robotics-algorithms/references/04-incomplete-paralysis-aan-and-phri.md) · [`05`](../skills/gait-robotics-algorithms/references/05-musculoskeletal-sim-rl-and-hilo.md) · [`06`](../skills/gait-robotics-algorithms/references/06-safety-clinical-validation-and-stacks.md) · [`07`](../skills/gait-robotics-algorithms/references/07-verified-references.md) · [`08`](../skills/gait-robotics-algorithms/references/08-complete-sci-full-body-multijoint-architecture.md) · [`09`](../skills/gait-robotics-algorithms/references/09-multi-terrain-walking-ramps-and-stairs.md) · [`10`](../skills/gait-robotics-algorithms/references/10-ankle-and-foot-contact-triple-fusion.md) · [`11`](../skills/gait-robotics-algorithms/references/11-gait-phase-continuous-torque-and-heavy-duty-scaling.md) · [`12`](../skills/gait-robotics-algorithms/references/12-imu-attitude-alignment-and-motion-compensation.md) · [`13`](../skills/gait-robotics-algorithms/references/13-gait-odometry-speed-stride-and-cadence-estimation.md) · [`14`](../skills/gait-robotics-algorithms/references/14-clinical-fsm-turning-recovery-and-clonus.md)
- **실행 스크립트 (13종):** [`gait_phase_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_phase_estimator.py), [`gait_odometry_and_spatiotemporal_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py), [`imu_attitude_and_motion_compensator.py`](../skills/gait-robotics-algorithms/scripts/imu_attitude_and_motion_compensator.py), [`ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py), [`swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py), [`asymmetric_load_support_controller.py`](../skills/gait-robotics-algorithms/scripts/asymmetric_load_support_controller.py), [`gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/gait_torque_profile_planner.py), [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py), [`aan_impedance_controller.py`](../skills/gait-robotics-algorithms/scripts/aan_impedance_controller.py), [`complete_sci_fullbody_sim.py`](../skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py), [`clinical_fsm_turning_and_recovery_controller.py`](../skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py), [`generate_gait_software.py`](../skills/gait-robotics-algorithms/scripts/generate_gait_software.py), [`gait_control_bridge.ts`](../skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts)
- **검증 테스트 (10파일, 70 Py + 6 TS):** [`test_algorithms.py`](../skills/gait-robotics-algorithms/scripts/test_algorithms.py), [`test_clinical_fsm_turning_and_recovery.py`](../skills/gait-robotics-algorithms/scripts/test_clinical_fsm_turning_and_recovery.py), [`test_swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/test_swing_clearance_and_sts_controller.py), [`test_asymmetric_load_support.py`](../skills/gait-robotics-algorithms/scripts/test_asymmetric_load_support.py), [`test_gait_odometry.py`](../skills/gait-robotics-algorithms/scripts/test_gait_odometry.py), [`test_imu_compensation.py`](../skills/gait-robotics-algorithms/scripts/test_imu_compensation.py), [`test_ankle_foot_fusion.py`](../skills/gait-robotics-algorithms/scripts/test_ankle_foot_fusion.py), [`test_gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/test_gait_torque_profile_planner.py), [`test_complete_sci_fullbody.py`](../skills/gait-robotics-algorithms/scripts/test_complete_sci_fullbody.py), [`test_generator.py`](../skills/gait-robotics-algorithms/scripts/test_generator.py)

#### A.2 `gait-robot-active-control-software`
- **진입 문서:** [`skills/gait-robot-active-control-software/SKILL.md`](../skills/gait-robot-active-control-software/SKILL.md)
- **핵심 범위:** 2자유도 라그랑지안 CTC(`PlanarLeg2DOF.from_anthropometry`), 투명 모드, 속도형 DOB & ADRC/ESO, HZD 베지어 가상 제약, C1 위상 스케줄링, Ames HOCBF, 환자 치수 스케일링(`scale_spec_for_anthropometry`) 및 Zero-Heap C++20/C99 코드생성.
- **실행 스크립트 (4종):** [`active_leg_dynamics_ctc.py`](../skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py), [`dob_and_eso_observer.py`](../skills/gait-robot-active-control-software/scripts/dob_and_eso_observer.py), [`hzd_bezier_phase_scheduler.py`](../skills/gait-robot-active-control-software/scripts/hzd_bezier_phase_scheduler.py), [`active_controller_codegen.py`](../skills/gait-robot-active-control-software/scripts/active_controller_codegen.py)
- **검증 테스트:** [`test_active_control.py`](../skills/gait-robot-active-control-software/scripts/test_active_control.py) (8 Py)

#### A.3 `gait-robot-ros2-integration`
- **진입 문서:** [`skills/gait-robot-ros2-integration/SKILL.md`](../skills/gait-robot-ros2-integration/SKILL.md)
- **핵심 범위:** ROS 2 Jazzy/Humble `ros2_control` 패키지 자동 생성(15~16파일, `crc16_ccitt` `16B/24B` 코덱, `config/controllers.yaml` 내 `anthropometry:` 7필드, Gazebo Sim `1 kHz` ODE) 및 정적/동적 검증.
- **실행 스크립트 (2종):** [`ros2_package_generator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py), [`ros2_qos_and_urdf_validator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py)
- **검증 테스트:** [`test_ros2_integration.py`](../skills/gait-robot-ros2-integration/scripts/test_ros2_integration.py) (3 Py)

#### A.4 `gait-robot-vision-perception`
- **진입 문서:** [`skills/gait-robot-vision-perception/SKILL.md`](../skills/gait-robot-vision-perception/SKILL.md)
- **핵심 범위:** RGB-D/스테레오/ToF 카메라 선정·마운팅·REP-103 광학 프레임, 계단/경사/장애물 선행 인식, 3프레임 히스테리시스, `> 200 ms` IMU/FSR 폴백, 하향 틸트 프라이버시 설계.
- **실행 스크립트 (2종):** [`camera_mount_and_fov_designer.py`](../skills/gait-robot-vision-perception/scripts/camera_mount_and_fov_designer.py), [`vision_terrain_analyzer.py`](../skills/gait-robot-vision-perception/scripts/vision_terrain_analyzer.py)
- **검증 테스트:** [`test_vision_perception.py`](../skills/gait-robot-vision-perception/scripts/test_vision_perception.py) (5 Py)

#### A.5 `gait-robot-rl-sim2real`
- **진입 문서:** [`skills/gait-robot-rl-sim2real/SKILL.md`](../skills/gait-robot-rl-sim2real/SKILL.md)
- **핵심 범위:** Sim-to-Real 강화학습 환경/보상 설계, pHRI/액추에이터/지형 Domain Randomization, Layer-0 Ames HOCBF + NaN/워치독 실드, Zero-Heap C++20/C99 MLP 내보내기.
- **실행 스크립트 (2종):** [`rl_env_and_dr_builder.py`](../skills/gait-robot-rl-sim2real/scripts/rl_env_and_dr_builder.py), [`rl_policy_shield_and_export.py`](../skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py)
- **검증 테스트:** [`test_rl_sim2real.py`](../skills/gait-robot-rl-sim2real/scripts/test_rl_sim2real.py) (3 Py)

#### A.6 `gait-robot-ai-llm-integration`
- **진입 문서:** [`skills/gait-robot-ai-llm-integration/SKILL.md`](../skills/gait-robot-ai-llm-integration/SKILL.md)
- **핵심 범위:** 3계층 Edge AI/LLM 안전 분리, 결정론적 가드레일(변화폭·권한·프롬프트 인젝션·신뢰도 차단), 엣지 NPU/GPU/CPU 지연 예산, Perera MCID 근거 기반 SOAP 임상 리포트.
- **실행 스크립트 (2종):** [`llm_safety_guardrail.py`](../skills/gait-robot-ai-llm-integration/scripts/llm_safety_guardrail.py), [`edge_ai_and_clinical_report.py`](../skills/gait-robot-ai-llm-integration/scripts/edge_ai_and_clinical_report.py)
- **검증 테스트:** [`test_ai_llm_integration.py`](../skills/gait-robot-ai-llm-integration/scripts/test_ai_llm_integration.py) (5 Py)

---

### Group B — 기구 하드웨어 · CAD/CAE · 소재 · 도면 · 조립 (7종)

#### B.1 `gait-robot-design-blender`
- **진입 문서:** [`skills/gait-robot-design-blender/SKILL.md`](../skills/gait-robot-design-blender/SKILL.md)
- **핵심 범위:** BLDC/QDD/SEA/하모닉 구동기 사이징, Winter 인체 치수, 6-DOF/12-DOF URDF·MJCF 내보내기, PCB 케이스 DFM/DFA(`.STEP`/`.scad`/SOP), Blender `bpy` 파라미터릭 3D 외골격 생성.
- **주요 스크립트:** [`actuator_sizing.py`](../skills/gait-robot-design-blender/scripts/actuator_sizing.py), [`urdf_mjcf_exporter.py`](../skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py), [`blender_exoskeleton_generator.py`](../skills/gait-robot-design-blender/scripts/blender_exoskeleton_generator.py) 외 6종 (총 9 exec / 7 test 파일, 43 Py)

#### B.2 `gait-robot-lightweight-daily-wearable`
- **진입 문서:** [`skills/gait-robot-lightweight-daily-wearable/SKILL.md`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md)
- **핵심 범위:** `< 2.5–3.5 kg` 일상 고관절/소프트 엑소슈트, `< 50 dBA` 소음, 보우덴 Capstan 마찰/히스테리시스, 최소 센서 5모드 보행 분류기, BLE/OTA.
- **주요 스크립트:** [`bowden_cable_model.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/bowden_cable_model.py), [`minimal_sensor_classifier.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py) 외 2종 (총 4 exec / 11 Py)

#### B.3 `gait-robot-materials-and-components`
- **진입 문서:** [`skills/gait-robot-materials-and-components/SKILL.md`](../skills/gait-robot-materials-and-components/SKILL.md)
- **핵심 범위:** CFRP/Al 7075/Ti-6Al-4V/CF-PEEK `10^7` 사이클 Goodman 피로·갈바닉(`SCE`), eGaN vs OptiMOS 6, 중공축 패키징, **MISUMI KR / Mouser KR / 디바이스마트 / 엘레파츠 / DigiKey / LCSC** 부품 검색 URL & 6파일 BOM CSV 내보내기.
- **실행 스크립트 (3종):** [`structural_material_fatigue_optimizer.py`](../skills/gait-robot-materials-and-components/scripts/structural_material_fatigue_optimizer.py), [`electronic_component_selector.py`](../skills/gait-robot-materials-and-components/scripts/electronic_component_selector.py), [`parts_search_and_bom_exporter.py`](../skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py) (14 Py)

#### B.4 `gait-robot-bearings-motors-and-drivetrain`
- **진입 문서:** [`skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md)
- **핵심 범위:** THK `RB`/`RU` 크로스롤러 베어링(`ISO 281` `L10`, `2M/dp`, `ISO 76`), 커스텀 중공축 BLDC 제작 분해 SVG/SOP, 시중 모터(`AK80-9`, `RI70/80`, `Maxon`, `TQ ILM`, `Kollmorgen`) 및 8게이트 드라이버 호환성.
- **실행 스크립트 (1종):** [`bearing_motor_cots_and_assembly_designer.py`](../skills/gait-robot-bearings-motors-and-drivetrain/scripts/bearing_motor_cots_and_assembly_designer.py) (7 Py)

#### B.5 `gait-robot-opensource-cad-cae-web3d`
- **진입 문서:** [`skills/gait-robot-opensource-cad-cae-web3d/SKILL.md`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md)
- **핵심 범위:** 12대 오픈소스 저장소(`SolidCraft`, `FreeCAD`, `CadQuery`, `build123d`, `OpenSCAD`, `Pyleecan`, `Elmer`, `CalculiX`, `Three.js`, `glTF Transform`, `meshoptimizer`, `Model Viewer`) 워크벤치 및 축경 간섭 전파 테스트.
- **실행 스크립트 (1종):** [`opensource_cad_cae_web3d_builder.py`](../skills/gait-robot-opensource-cad-cae-web3d/scripts/opensource_cad_cae_web3d_builder.py) (6 Py)

#### B.6 `gait-robot-technical-drawings`
- **진입 문서:** [`skills/gait-robot-technical-drawings/SKILL.md`](../skills/gait-robot-technical-drawings/SKILL.md)
- **핵심 범위:** 3D B-Rep `.STEP` → OpenCASCADE `HLRBRep_Algo` 기반 **ISO 128 / 5457 / 7200** 흑백 멀티시트 제작 도면(GA, 해칭 단면, CNC/SLS 상세, 분해 BOM, GD&T) `.SVG/.PDF/.PNG` 생성.
- **실행 스크립트 (5종):** [`iso_drawing_engine.py`](../skills/gait-robot-technical-drawings/scripts/iso_drawing_engine.py), [`occt_step_to_iso_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_step_to_iso_drawings.py), [`length_adjuster_iso_drawing.py`](../skills/gait-robot-technical-drawings/scripts/length_adjuster_iso_drawing.py), [`mechanical_detail_primitives.py`](../skills/gait-robot-technical-drawings/scripts/mechanical_detail_primitives.py), [`generate_motor_gear_bearing_fastener_drawings.py`](../skills/gait-robot-technical-drawings/scripts/generate_motor_gear_bearing_fastener_drawings.py) (13 Py)

#### B.7 `gait-robot-assembly-guide`
- **진입 문서:** [`skills/gait-robot-assembly-guide/SKILL.md`](../skills/gait-robot-assembly-guide/SKILL.md)
- **핵심 범위:** 제조 BOM CSV / eBOM JSON → **ISO 13485** 부품별 조립 작업표준서(WI), 키팅 검증표, Mermaid 의존성 DAG, 체결 토크/Loctite, Poka-Yoke, `ESD`/`G10 갈바닉`/`Battery-Last` 불변 규칙, EOL QC 서명 시트.
- **실행 스크립트 (3종):** [`assembly_guide_generator.py`](../skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py), [`factory_modular_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/factory_modular_assembly_sheet.py), [`pcb_enclosure_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/pcb_enclosure_assembly_sheet.py) (13 Py)

---

### Group C — 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열/스트레스 (4종)

#### C.1 `gait-robot-pcb-hardware-design`
- **진입 문서:** [`skills/gait-robot-pcb-hardware-design/SKILL.md`](../skills/gait-robot-pcb-hardware-design/SKILL.md)
- **핵심 범위:** 17-PCB(`8L/6L/4L/2L`) 분할, 3상 BLDC 드라이버·IPC-2221·`2×MOPP`, 실제 핀별 넷리스트 & 멀티레이어 A\* 라우터, KiCad 9/10 `.kicad_pcb`/`.kicad_sch` + Specctra `.dsn`, Cauer 발열, **PrimePCB 20게이트 + RF 인증 하드웨어 감사(`audit_board_rf_cert_hardware`)**.
- **주요 스크립트 (15종, 72 Py):** [`pcb_and_driver_designer.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py), [`full_eda_board_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/full_eda_board_generator.py), [`pcb_14point_preorder_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py), [`pcb_thermal_simulator.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_thermal_simulator.py), [`ai_pcb_artwork_planner.py`](../skills/gait-robot-pcb-hardware-design/scripts/ai_pcb_artwork_planner.py), [`motor_and_driver_physics_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_and_driver_physics_analyzer.py), [`imu_9axis_selector_and_validator.py`](../skills/gait-robot-pcb-hardware-design/scripts/imu_9axis_selector_and_validator.py), [`kicad_freerouting_pipeline.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad_freerouting_pipeline.py), [`pcb_passive_protection_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py), [`apple_pcb_layout_hygiene.py`](../skills/gait-robot-pcb-hardware-design/scripts/apple_pcb_layout_hygiene.py) 등

#### C.2 `gait-robot-electrical-system-harness`
- **진입 문서:** [`skills/gait-robot-electrical-system-harness/SKILL.md`](../skills/gait-robot-electrical-system-harness/SKILL.md)
- **핵심 범위:** `S×P` Li-ion/LiFePO4 배터리·Smart BMS·주 퓨즈(`IEC 62133-2`), 100 kg+ 코디자이너, 케이블 `I²t` 화재/프리차지/압착 검증, AWG(`≤ 2.5%`), 키드 커넥터, 이중화 NC E-Stop/STO, 3존 EMI 분리, Nailboard SVG.
- **주요 스크립트 (5종, 22 Py):** [`electrical_system_harness_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py) 외 4종

#### C.3 `gait-robot-comm-bus-signal-integrity`
- **진입 문서:** [`skills/gait-robot-comm-bus-signal-integrity/SKILL.md`](../skills/gait-robot-comm-bus-signal-integrity/SKILL.md)
- **핵심 범위:** `I2C`/`UART`/`SPI` 보드 외부 배선 한계 물리(RC 지연, 그라운드 시프트, EMI) 및 `RS-422`/`BiSS-C`/`CAN-FD 5 Mbps`(`60.4+60.4 Ω + 4.7 nF`)/`EtherCAT` 거리·종단·오실로스코프 SI 검증.
- **실행 스크립트 (1종):** [`comm_bus_si_analyzer.py`](../skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py) (8 Py)

#### C.4 `gait-robot-thermal-stress-testing`
- **진입 문서:** [`skills/gait-robot-thermal-stress-testing/SKILL.md`](../skills/gait-robot-thermal-stress-testing/SKILL.md)
- **핵심 범위:** 6대 극한 발열·전기 스트레스 시나리오(`40°C` 연속 보행, `100 kg` 계단 버스트, 구속 `15 s`, `5×` STS 회생), 방열판/진공포팅/TIM/강제공랭 CFD, `IEC 60601-1` `41/43°C` 피부 온도 및 Zero-Heap C99/C++20 열 폴드백·`500 ms` 스톨 워치독.
- **실행 스크립트 (2종):** [`thermal_and_stress_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/thermal_and_stress_simulator.py), [`airflow_cfd_heatsink_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py) (13 Py)

---

### Group D — 임베디드 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (4종)

#### D.1 `gait-robot-electronics-firmware`
- **진입 문서:** [`skills/gait-robot-electronics-firmware/SKILL.md`](../skills/gait-robot-electronics-firmware/SKILL.md)
- **핵심 범위:** 20–40 kHz FOC 전류 루프, C99 SVPWM/STO, 2계층 관절↔중앙 버스 아키텍트(`docs/10`), 12종 엔코더 선정/8규칙 린터/듀얼 엔코더 C99(`docs/12`), IC/MCU/CPU 선정 및 플래싱 가이드, 전력/열/회생 예산.
- **실행 스크립트 (7종, 32 Py):** [`foc_current_loop_sim.py`](../skills/gait-robot-electronics-firmware/scripts/foc_current_loop_sim.py), [`canfd_bus_budget.py`](../skills/gait-robot-electronics-firmware/scripts/canfd_bus_budget.py), [`power_thermal_budget.py`](../skills/gait-robot-electronics-firmware/scripts/power_thermal_budget.py), [`foc_driver_c99_codegen.py`](../skills/gait-robot-electronics-firmware/scripts/foc_driver_c99_codegen.py), [`motor_ic_mcu_and_flashing_selector.py`](../skills/gait-robot-electronics-firmware/scripts/motor_ic_mcu_and_flashing_selector.py), [`joint_central_bus_architect.py`](../skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py), [`motor_angle_encoder_designer.py`](../skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py)

#### D.2 `gait-robot-esp32-nrf-firmware`
- **진입 문서:** [`skills/gait-robot-esp32-nrf-firmware/SKILL.md`](../skills/gait-robot-esp32-nrf-firmware/SKILL.md)
- **핵심 범위:** Nordic `nRF54L15/5340/52840`(Zephyr/NCS + MCUboot A/B OTA) 및 Espressif `ESP32-C5/C6/S3`(ESP-IDF v5.x + FreeRTOS + NimBLE), `56` UUID 레지스트리(`docs/09`), LE Secure Connections(MITM), Zero-Heap C99 프로토콜/안전/OTA 헤더, Flutter BLE SDK 생성.
- **실행 스크립트 (2종, 18 Py):** [`esp32_nrf_firmware_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py), [`wearable_ble_spec_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/wearable_ble_spec_generator.py)

#### D.3 `gait-robot-wireless-ble-mobile-control`
- **진입 문서:** [`skills/gait-robot-wireless-ble-mobile-control/SKILL.md`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md)
- **핵심 범위:** BLE 6.0/6.2 & Wi-Fi 6 SoC 선정, `50 Ω` CPWG·`λ_g/20`·Friis 링크버짓, **`B7_RF_CERT_TEST` 전파인증 회로도/BOM**(`FL_RF` 고조파 LPF, `J_SWF`+`0 Ω` 전도 시험 포트, `J_DTM`, `SH_RF`, `±10 ppm` 크리스탈, `RP-SMA`), SAR 백오프 게이트, **오픈소스 RF/EM 시뮬레이션 6파일 생성기(`openEMS`, `gerber2ems`, `AWS Palace`, `scikit-rf`, `Ngspice RF`, `Elmer FEM`, `ParaView`, [`docs/16`](../docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md))**.
- **레퍼런스 (4종):** [`01`](../skills/gait-robot-wireless-ble-mobile-control/references/01-wireless-soc-datasheets-nrf-vs-esp32.md) · [`02`](../skills/gait-robot-wireless-ble-mobile-control/references/02-rf-pcb-layout-matching-and-coexistence.md) · [`03`](../skills/gait-robot-wireless-ble-mobile-control/references/03-ble-gatt-mobile-app-protocol-and-safety-bridge.md) · [`04`](../skills/gait-robot-wireless-ble-mobile-control/references/04-rf-certification-circuit-and-opensource-em-sim.md)
- **실행 스크립트 (2종, 14 Py):** [`wireless_ble_circuit_and_app_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py), [`rf_opensource_em_sim_exporter.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py)
- **검증 테스트 (2파일):** [`test_wireless_ble_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/test_wireless_ble_designer.py) (8 Py), [`test_rf_opensource_em_sim_exporter.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/test_rf_opensource_em_sim_exporter.py) (6 Py)

#### D.4 `gait-robot-emc-kc-certification`
- **진입 문서:** [`skills/gait-robot-emc-kc-certification/SKILL.md`](../skills/gait-robot-emc-kc-certification/SKILL.md)
- **핵심 범위:** 5개국(**한국 KC** / FCC / CE RED / TELEC / SRRC) EMC/RF 매트릭스, 방사/전도 노이즈, Y-캡 누설전류(`≤ 100 µA`), `360°` 실드 본딩, **모듈 재사용 판별(`evaluate_modular_approval`, `FCC 15.203`)**, **웨어러블 인체 밀착 `SAR`/`MPE` 및 동시 송신 합산(`evaluate_wearable_sar_mpe`)**, **`.kicad_pcb` EMC + 2.4/5 GHz RF 인증 감사(`--rf-cert --max-freq-ghz`)**.
- **레퍼런스 (2종):** [`01`](../skills/gait-robot-emc-kc-certification/references/01-global-emc-kc-fcc-ce-grounding-guide.md) · [`02`](../skills/gait-robot-emc-kc-certification/references/02-rf-radio-certification-hardware-sar-and-modular.md)
- **실행 스크립트 (1종):** [`emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-emc-kc-certification/scripts/emc_kc_and_grounding_analyzer.py)
- **검증 테스트:** [`test_emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-emc-kc-certification/scripts/test_emc_kc_and_grounding_analyzer.py) (11 Py)

---

### Group E — 3D 시뮬레이션 · 디지털 트윈 · 임상 V&V · 의료기기 인허가 · SW 형상관리 · 마스터 오케스트레이션 · 적대적 비평가 (8종)

#### E.1 `gait-robot-interactive-simulator`
- **진입 문서:** [`skills/gait-robot-interactive-simulator/SKILL.md`](../skills/gait-robot-interactive-simulator/SKILL.md)
- **핵심 범위:** 오프라인 HTML5 Canvas 60 FPS 시뮬레이터 + MuJoCo 3D / stdlib 1 kHz 5대 시나리오 + `135.3 kg` 풀로드/신체치수 ZMP·FOC 텔레메트리·Before/After·임상 필드 3대 시나리오(`audit_compensatory_gait_reduction`, [`docs/15`](../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md)) + **18-근육 Rajagopal 해부학·Voigt/3층 의복 pHRI·2분절 MTP·다중심 ICR·착의 `MyoSuite/MyoLegs` 80-근육 16-게이트 항공우주급 디지털 트윈([`docs/17`](../docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md))**.
- **주요 스크립트 (5종, 37 Py):** [`generate_web_gait_simulator.py`](../skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py), [`mujoco_gait_sim.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py), [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py) 외 2종

#### E.2 `gait-robot-3d-engineering-builds`
- **진입 문서:** [`skills/gait-robot-3d-engineering-builds/SKILL.md`](../skills/gait-robot-3d-engineering-builds/SKILL.md)
- **핵심 범위:** `@meta_pavy` 13-패널 오프라인 WebGL 3D 디지털 트윈(`36` 부품, `GA-01/02` SVG, 12모드 물리, `.3MF/.STL/.STEP/.GLB` 12파일) + `boraiks/illustrate` 패턴 6대 서브시스템 컷어웨이 해설서·원문 인용 검증·4상태 시각 QA([`docs/11`](../docs/11-interactive-cutaway-explainers-and-visual-qa.md)).
- **실행 스크립트 (5종, 22 Py):** [`engineering_twin_models.py`](../skills/gait-robot-3d-engineering-builds/scripts/engineering_twin_models.py), [`ga_drawing_sheets_svg.py`](../skills/gait-robot-3d-engineering-builds/scripts/ga_drawing_sheets_svg.py), [`generate_3d_engineering_builds_studio.py`](../skills/gait-robot-3d-engineering-builds/scripts/generate_3d_engineering_builds_studio.py), [`subsystem_cutaway_explainer.py`](../skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py), [`explainer_qa_and_quote_verifier.py`](../skills/gait-robot-3d-engineering-builds/scripts/explainer_qa_and_quote_verifier.py)

#### E.3 `gait-robot-validation-regulatory`
- **진입 문서:** [`skills/gait-robot-validation-regulatory/SKILL.md`](../skills/gait-robot-validation-regulatory/SKILL.md)
- **핵심 범위:** HIL 다이나모미터 벤치·고장 주입, ISO 14971 FMEA, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera (2006) MCID 임상 분석.
- **실행 스크립트 (2종, 4 Py):** [`vv_fmea_checker.py`](../skills/gait-robot-validation-regulatory/scripts/vv_fmea_checker.py), [`clinical_outcome_analyzer.py`](../skills/gait-robot-validation-regulatory/scripts/clinical_outcome_analyzer.py)

#### E.4 `gait-robot-medical-certification`
- **진입 문서:** [`skills/gait-robot-medical-certification/SKILL.md`](../skills/gait-robot-medical-certification/SKILL.md)
- **핵심 범위:** **한국 식약처(MFDS)** · **미국 FDA 510(k) `PHL`** · **EU MDR `2017/745`** 인허가 경로 수립 및 설계된 로봇 프로젝트 **16게이트 자동 갭 감사·수정 지침** (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP).
- **실행 스크립트 (3종):** [`regulatory_pathway_planner.py`](../skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py) (`ISO 5363:2024`, `ISO 13849-1:2023`, `ISO 13854` 및 `--non-medical-wellness` `ISO 13482`/`ASTM F48` 분기), [`medical_cert_gap_auditor.py`](../skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py) (**20-게이트** 갭 감사), [`safety_standards_compliance_verifier.py`](../skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py) (**14-체크 원스톱 정량 검증기**, [`docs/30`](./30-safety-standards-compliance-verification.md))

#### E.5 `gait-robot-iec62304-sw-lifecycle-cm`
- **진입 문서:** [`skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md`](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md)
- **핵심 범위:** **IEC 62304 Clauses 5–9 (A/B/C 전면 적용 Clause 8/9)** · **IEEE 828-2012 SCMP** · **ISO 13485** · **식약처 MFDS STED/KGMP** · **FDA 2023년 6월 Basic vs Enhanced & Section 524B CycloneDX 1.5 SBOM** · **EU MDR Annex II / `MDCG 2019-11`** 기반 10파일 형상관리 패키지 생성기 + 12게이트 컴플라이언스 감사기([`docs/19`](./19-iec62304-software-configuration-management-and-lifecycle.md)).
- **레퍼런스 (2종):** [`01`](../skills/gait-robot-iec62304-sw-lifecycle-cm/references/01-iec62304-clause8-9-ieee828-and-iso13485.md) · [`02`](../skills/gait-robot-iec62304-sw-lifecycle-cm/references/02-mfds-fda2023-eumdr-submission-mapping.md)
- **실행 스크립트 (2종, 10 Py):** [`iec62304_sw_cm_generator.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py), [`iec62304_cm_compliance_auditor.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py)
- **검증 테스트:** [`test_iec62304_sw_cm_and_lifecycle.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/test_iec62304_sw_cm_and_lifecycle.py) (10 Py)

#### E.6 `gait-robot-master-orchestrator`
- **진입 문서:** [`skills/gait-robot-master-orchestrator/SKILL.md`](../skills/gait-robot-master-orchestrator/SKILL.md)
- **핵심 범위:** 단일 환자/제품 스펙으로 **Groups A–E 실제 스크립트를 일괄 실행**하고 `robot_ssot_manifest.json`(SHA-256), **ASME V&V 40-2018 16-코너 최악 공차 스윕**, **HIL 다이나모미터 8대 검증 프로토콜/잔차 비교기**, **10대 교차 정합성 게이트**, **인간 출하 사인오프 체크리스트** 및 **29-스킬 CI 신뢰성 인증**을 통합 수행([`docs/20`](./20-master-orchestration-asme-vv40-hil-and-reliability.md)).
- **레퍼런스 (1종):** [`01`](../skills/gait-robot-master-orchestrator/references/01-asme-vv40-uncertainty-hil-and-reliability-assurance.md)
- **실행 스크립트 (3종, 10 Py):** [`master_robot_orchestrator.py`](../skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py), [`reliability_and_hil_trust_auditor.py`](../skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py), [`verify_all_skills_reliability.py`](../skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py)
- **검증 테스트:** [`test_master_orchestrator_and_reliability.py`](../skills/gait-robot-master-orchestrator/scripts/test_master_orchestrator_and_reliability.py) (10 Py)

#### E.7 `gait-robot-adversarial-design-critic`
- **진입 문서:** [`skills/gait-robot-adversarial-design-critic/SKILL.md`](../skills/gait-robot-adversarial-design-critic/SKILL.md)
- **핵심 범위:** 12대 적대적 공격 벡터(`CRIT-01..CRIT-12`) 기반 레드팀 설계 비평기 — 3축 길이조절·중립축 `Y` 디텐트, 정면 발목 정렬(`> 15 mm` 꺾임 차단), 구리 코일/무전원 브레이크, 팬 하우징 고정/임펠러 회전, 케이블 그로밋/외장 커버, 산출물 12종 완전성, ECAD/MCAD `0.0 mm³` 간섭 & DRC/ERC `0` error, Landis `≤ 4.27 kPa`, `SL-15` 연동 강제 차단(`--strict`).
- **레퍼런스 (1종):** [`01-adversarial-redteam-critique-rubric.md`](../skills/gait-robot-adversarial-design-critic/references/01-adversarial-redteam-critique-rubric.md)
- **실행 스크립트 (1종, 4 Py):** [`adversarial_design_critic.py`](../skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py)
- **검증 테스트:** [`test_adversarial_design_critic.py`](../skills/gait-robot-adversarial-design-critic/scripts/test_adversarial_design_critic.py) (4 Py)

---

## 5. 마스터 검증 합격 기준 (Acceptance Gates)

| 게이트 | 검증 명령 | 합격 기준 |
| :--- | :--- | :--- |
| 구문 컴파일 | `uv run python -m py_compile <all .py>` | **328개 `.py` 파일**, 오류 `0` |
| Python 단위 테스트 | `uv run python -m unittest discover -s skills/<id>/scripts -p "test_*.py" -v` | **29개 스킬 (5대 그룹) 723/723 PASS** |
| 29-스킬 신뢰성 인증 | `uv run python skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py` | **3대 플래그십(NORMAL/LIGHT/HEAVY) End-to-End · 29/29 스킬 · ASME V&V 40 16/16 · stdlib 격리 · Rules 1–18 · AGENTS.md/CLAUDE.md · SL-1..SL-15 PASS** |
| TypeScript 브리지 | `bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test` | **6/6 PASS** |
| C++20/C99 라이브 컴파일 | `test_active_control.py`, `test_hybrid_leg_3dof_and_se3_dynamics.py`, `test_hilo_personalization.py`, `test_ros2_integration.py`, `test_generator.py`, `test_clinical_fsm_turning_and_recovery.py`, `test_gait_odometry.py`, `wireless_safety_bridge.h` (`clang++`/`clang` 존재 시) | `-Wall -Wextra -Werror` 통과 및 런타임 어서션 성공 |
| 매니페스트 & 링크 | JSON/`pyproject.toml`(`tomllib`) 파싱, `SKILL.md` frontmatter(29종), 상대 링크 검사, 로컬 홈 절대경로 무포함 | 깨진 링크 `0`, 모든 매니페스트 & `pyproject.toml` `version: 1.50.0` |

> **의료·규제 안내:** 본 명세서의 모든 산출물은 **교육·연구·시뮬레이션·초기 프로토타이핑 목적**입니다. 실제 인체 착용 및 상용화 전에는 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482 / KC·FCC·CE RED·TELEC·SRRC** 검증, IRB 임상시험 및 규제 당국 인허가가 필수입니다.

---

## 부록 A. 29개 스킬 전체 실행 스크립트 전수 인벤토리 (`153 / 153`)

이 부록은 저장소의 실제 `skills/*/scripts/` 디렉토리와 1:1로 동기화된 전체 실행 스크립트 목록입니다.

- **`gait-robot-3d-engineering-builds`** (5): [`engineering_twin_models.py`](../skills/gait-robot-3d-engineering-builds/scripts/engineering_twin_models.py), [`explainer_qa_and_quote_verifier.py`](../skills/gait-robot-3d-engineering-builds/scripts/explainer_qa_and_quote_verifier.py), [`ga_drawing_sheets_svg.py`](../skills/gait-robot-3d-engineering-builds/scripts/ga_drawing_sheets_svg.py), [`generate_3d_engineering_builds_studio.py`](../skills/gait-robot-3d-engineering-builds/scripts/generate_3d_engineering_builds_studio.py), [`subsystem_cutaway_explainer.py`](../skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py)
- **`gait-robot-active-control-software`** (5): [`active_controller_codegen.py`](../skills/gait-robot-active-control-software/scripts/active_controller_codegen.py), [`active_leg_dynamics_ctc.py`](../skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py), [`dob_and_eso_observer.py`](../skills/gait-robot-active-control-software/scripts/dob_and_eso_observer.py), [`hybrid_leg_3dof_and_se3_dynamics.py`](../skills/gait-robot-active-control-software/scripts/hybrid_leg_3dof_and_se3_dynamics.py), [`hzd_bezier_phase_scheduler.py`](../skills/gait-robot-active-control-software/scripts/hzd_bezier_phase_scheduler.py)
- **`gait-robot-adversarial-design-critic`** (1): [`adversarial_design_critic.py`](../skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py)
- **`gait-robot-ai-llm-integration`** (2): [`edge_ai_and_clinical_report.py`](../skills/gait-robot-ai-llm-integration/scripts/edge_ai_and_clinical_report.py), [`llm_safety_guardrail.py`](../skills/gait-robot-ai-llm-integration/scripts/llm_safety_guardrail.py)
- **`gait-robot-assembly-guide`** (5): [`assembly_guide_generator.py`](../skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py), [`factory_modular_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/factory_modular_assembly_sheet.py), [`lego_manual_booklet_generator.py`](../skills/gait-robot-assembly-guide/scripts/lego_manual_booklet_generator.py), [`motor_frame_leg_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/motor_frame_leg_assembly_sheet.py), [`pcb_enclosure_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/pcb_enclosure_assembly_sheet.py)
- **`gait-robot-bearings-motors-and-drivetrain`** (1): [`bearing_motor_cots_and_assembly_designer.py`](../skills/gait-robot-bearings-motors-and-drivetrain/scripts/bearing_motor_cots_and_assembly_designer.py)
- **`gait-robot-comm-bus-signal-integrity`** (1): [`comm_bus_si_analyzer.py`](../skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py)
- **`gait-robot-design-blender`** (18): [`actuator_sizing.py`](../skills/gait-robot-design-blender/scripts/actuator_sizing.py), [`biomechanics_ergonomics_auditor.py`](../skills/gait-robot-design-blender/scripts/biomechanics_ergonomics_auditor.py), [`blender_53_asset_qa_gate.py`](../skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py), [`blender_exoskeleton_generator.py`](../skills/gait-robot-design-blender/scripts/blender_exoskeleton_generator.py), [`blender_multi_robot_commercial_animator.py`](../skills/gait-robot-design-blender/scripts/blender_multi_robot_commercial_animator.py), [`blender_step_by_step_assembly_animator.py`](../skills/gait-robot-design-blender/scripts/blender_step_by_step_assembly_animator.py), [`blender_trilogy_simultaneous_animator.py`](../skills/gait-robot-design-blender/scripts/blender_trilogy_simultaneous_animator.py), [`cad_interface_clearance_auditor.py`](../skills/gait-robot-design-blender/scripts/cad_interface_clearance_auditor.py), [`export_all_parts_3dp_pack.py`](../skills/gait-robot-design-blender/scripts/export_all_parts_3dp_pack.py), [`glb_gltf_validator_gate.py`](../skills/gait-robot-design-blender/scripts/glb_gltf_validator_gate.py), [`ip_cleanroom_auditor.py`](../skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py), [`mechanical_assembly_bom_cad.py`](../skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py), [`mold_and_3dp_dfm_audit.py`](../skills/gait-robot-design-blender/scripts/mold_and_3dp_dfm_audit.py), [`pcb_enclosure_cad_generator.py`](../skills/gait-robot-design-blender/scripts/pcb_enclosure_cad_generator.py), [`step_hardware_fit_validator.py`](../skills/gait-robot-design-blender/scripts/step_hardware_fit_validator.py), [`structural_fracture_fatigue_auditor.py`](../skills/gait-robot-design-blender/scripts/structural_fracture_fatigue_auditor.py), [`urdf_mjcf_exporter.py`](../skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py), [`wearable_sizing_enclosure_cad.py`](../skills/gait-robot-design-blender/scripts/wearable_sizing_enclosure_cad.py)
- **`gait-robot-electrical-system-harness`** (7): [`battery_pack_and_charger_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/battery_pack_and_charger_designer.py), [`cable_fire_and_protection_validator.py`](../skills/gait-robot-electrical-system-harness/scripts/cable_fire_and_protection_validator.py), [`cable_harness_nailboard_generator.py`](../skills/gait-robot-electrical-system-harness/scripts/cable_harness_nailboard_generator.py), [`electrical_system_harness_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py), [`fullstack_robot_co_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/fullstack_robot_co_designer.py), [`occt_robot_power_cable_overlay.py`](../skills/gait-robot-electrical-system-harness/scripts/occt_robot_power_cable_overlay.py), [`system_power_tree_diagram.py`](../skills/gait-robot-electrical-system-harness/scripts/system_power_tree_diagram.py)
- **`gait-robot-electronics-firmware`** (7): [`canfd_bus_budget.py`](../skills/gait-robot-electronics-firmware/scripts/canfd_bus_budget.py), [`foc_current_loop_sim.py`](../skills/gait-robot-electronics-firmware/scripts/foc_current_loop_sim.py), [`foc_driver_c99_codegen.py`](../skills/gait-robot-electronics-firmware/scripts/foc_driver_c99_codegen.py), [`joint_central_bus_architect.py`](../skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py), [`motor_angle_encoder_designer.py`](../skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py), [`motor_ic_mcu_and_flashing_selector.py`](../skills/gait-robot-electronics-firmware/scripts/motor_ic_mcu_and_flashing_selector.py), [`power_thermal_budget.py`](../skills/gait-robot-electronics-firmware/scripts/power_thermal_budget.py)
- **`gait-robot-emc-kc-certification`** (1): [`emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-emc-kc-certification/scripts/emc_kc_and_grounding_analyzer.py)
- **`gait-robot-esp32-nrf-firmware`** (2): [`esp32_nrf_firmware_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py), [`wearable_ble_spec_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/wearable_ble_spec_generator.py)
- **`gait-robot-iec62304-sw-lifecycle-cm`** (2): [`iec62304_cm_compliance_auditor.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py), [`iec62304_sw_cm_generator.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py)
- **`gait-robot-interactive-simulator`** (23): [`algorithm_simulation_lab.py`](../skills/gait-robot-interactive-simulator/scripts/algorithm_simulation_lab.py), [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py), [`biomechanical_gait_motion_engine.py`](../skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py), [`cad_3d_builds_engine.py`](../skills/gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py), [`exoskeleton_3d_builds_studio.py`](../skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py), [`generate_web_gait_simulator.py`](../skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py), [`mujoco_c99_closed_loop_hil.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_c99_closed_loop_hil.py), [`mujoco_gait_sim.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py), [`render_100kg_torque_envelope_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_100kg_torque_envelope_stress_test.py), [`render_all_patient_before_after_mujoco.py`](../skills/gait-robot-interactive-simulator/scripts/render_all_patient_before_after_mujoco.py), [`render_hmi_3mode_control_mujoco.py`](../skills/gait-robot-interactive-simulator/scripts/render_hmi_3mode_control_mujoco.py), [`render_myosuite_7imu_spatial_estimation.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_7imu_spatial_estimation.py), [`render_myosuite_before_after_gif.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_before_after_gif.py), [`render_myosuite_cuff_slip_interlock.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_slip_interlock.py), [`render_myosuite_cuff_tightness_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_tightness_stress_test.py), [`render_myosuite_disorders_suite.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_disorders_suite.py), [`render_myosuite_foot_sensor_failure_fallback.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_foot_sensor_failure_fallback.py), [`render_myosuite_hospital_rehab_assist.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_hospital_rehab_assist.py), [`render_myosuite_incomplete_sci_aan.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_incomplete_sci_aan.py), [`render_myosuite_natural_gait_biomechanics.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_natural_gait_biomechanics.py), [`render_myosuite_paralytic_shoe_contact.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_paralytic_shoe_contact.py), [`sensor_mcu_ingestion_hil.py`](../skills/gait-robot-interactive-simulator/scripts/sensor_mcu_ingestion_hil.py), [`unified_telemetry_control_room.py`](../skills/gait-robot-interactive-simulator/scripts/unified_telemetry_control_room.py)
- **`gait-robot-lightweight-daily-wearable`** (4): [`bowden_cable_model.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/bowden_cable_model.py), [`dfm_manufacturing_audit.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/dfm_manufacturing_audit.py), [`minimal_sensor_classifier.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py), [`waist_thigh_belt_sizing.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/waist_thigh_belt_sizing.py)
- **`gait-robot-master-orchestrator`** (5): [`agentic_closed_loop_debug_harness.py`](../skills/gait-robot-master-orchestrator/scripts/agentic_closed_loop_debug_harness.py), [`master_robot_orchestrator.py`](../skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py), [`reliability_and_hil_trust_auditor.py`](../skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py), [`shift_left_contract_gate.py`](../skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py), [`verify_all_skills_reliability.py`](../skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py)
- **`gait-robot-materials-and-components`** (3): [`electronic_component_selector.py`](../skills/gait-robot-materials-and-components/scripts/electronic_component_selector.py), [`parts_search_and_bom_exporter.py`](../skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py), [`structural_material_fatigue_optimizer.py`](../skills/gait-robot-materials-and-components/scripts/structural_material_fatigue_optimizer.py)
- **`gait-robot-medical-certification`** (3): [`medical_cert_gap_auditor.py`](../skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py), [`regulatory_pathway_planner.py`](../skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py), [`safety_standards_compliance_verifier.py`](../skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py)
- **`gait-robot-opensource-cad-cae-web3d`** (1): [`opensource_cad_cae_web3d_builder.py`](../skills/gait-robot-opensource-cad-cae-web3d/scripts/opensource_cad_cae_web3d_builder.py)
- **`gait-robot-pcb-hardware-design`** (18): [`ai_pcb_artwork_planner.py`](../skills/gait-robot-pcb-hardware-design/scripts/ai_pcb_artwork_planner.py), [`apple_pcb_layout_hygiene.py`](../skills/gait-robot-pcb-hardware-design/scripts/apple_pcb_layout_hygiene.py), [`connector_mating_bom_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/connector_mating_bom_generator.py), [`full_eda_board_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/full_eda_board_generator.py), [`gerber_ipc356_netcheck.py`](../skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py), [`imu_9axis_selector_and_validator.py`](../skills/gait-robot-pcb-hardware-design/scripts/imu_9axis_selector_and_validator.py), [`kicad10_schematic_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py), [`kicad_freerouting_pipeline.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad_freerouting_pipeline.py), [`motor_and_driver_physics_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_and_driver_physics_analyzer.py), [`motor_driver_matcher_and_schematic.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_driver_matcher_and_schematic.py), [`motor_emf_regen_and_emi_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_emf_regen_and_emi_analyzer.py), [`octilinear_astar_router.py`](../skills/gait-robot-pcb-hardware-design/scripts/octilinear_astar_router.py), [`pcb_14point_preorder_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py), [`pcb_and_driver_designer.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py), [`pcb_passive_protection_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py), [`pcb_placement_and_postroute_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py), [`pcb_thermal_simulator.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_thermal_simulator.py), [`pcba_manufacturing_release_packager.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcba_manufacturing_release_packager.py)
- **`gait-robot-rl-sim2real`** (2): [`rl_env_and_dr_builder.py`](../skills/gait-robot-rl-sim2real/scripts/rl_env_and_dr_builder.py), [`rl_policy_shield_and_export.py`](../skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py)
- **`gait-robot-ros2-integration`** (2): [`ros2_package_generator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py), [`ros2_qos_and_urdf_validator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py)
- **`gait-robot-technical-drawings`** (9): [`dxf_drawing_and_reverse_cad.py`](../skills/gait-robot-technical-drawings/scripts/dxf_drawing_and_reverse_cad.py), [`generate_motor_gear_bearing_fastener_drawings.py`](../skills/gait-robot-technical-drawings/scripts/generate_motor_gear_bearing_fastener_drawings.py), [`iso_drawing_engine.py`](../skills/gait-robot-technical-drawings/scripts/iso_drawing_engine.py), [`length_adjuster_iso_drawing.py`](../skills/gait-robot-technical-drawings/scripts/length_adjuster_iso_drawing.py), [`mechanical_detail_primitives.py`](../skills/gait-robot-technical-drawings/scripts/mechanical_detail_primitives.py), [`occt_hmi_remote_button_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_hmi_remote_button_drawings.py), [`occt_jis_assembly_and_fab_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_jis_assembly_and_fab_drawings.py), [`occt_step_to_iso_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_step_to_iso_drawings.py), [`part_fabrication_sheet_generator.py`](../skills/gait-robot-technical-drawings/scripts/part_fabrication_sheet_generator.py)
- **`gait-robot-thermal-stress-testing`** (3): [`airflow_cfd_heatsink_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py), [`board_temp_sensor_and_telemetry.py`](../skills/gait-robot-thermal-stress-testing/scripts/board_temp_sensor_and_telemetry.py), [`thermal_and_stress_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/thermal_and_stress_simulator.py)
- **`gait-robot-user-personalization-hilo`** (1): [`hilo_personalization_engine.py`](../skills/gait-robot-user-personalization-hilo/scripts/hilo_personalization_engine.py)
- **`gait-robot-validation-regulatory`** (2): [`clinical_outcome_analyzer.py`](../skills/gait-robot-validation-regulatory/scripts/clinical_outcome_analyzer.py), [`vv_fmea_checker.py`](../skills/gait-robot-validation-regulatory/scripts/vv_fmea_checker.py)
- **`gait-robot-vision-perception`** (2): [`camera_mount_and_fov_designer.py`](../skills/gait-robot-vision-perception/scripts/camera_mount_and_fov_designer.py), [`vision_terrain_analyzer.py`](../skills/gait-robot-vision-perception/scripts/vision_terrain_analyzer.py)
- **`gait-robot-wireless-ble-mobile-control`** (2): [`rf_opensource_em_sim_exporter.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py), [`wireless_ble_circuit_and_app_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py)
- **`gait-robotics-algorithms`** (16): [`aan_impedance_controller.py`](../skills/gait-robotics-algorithms/scripts/aan_impedance_controller.py), [`ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py), [`asymmetric_load_support_controller.py`](../skills/gait-robotics-algorithms/scripts/asymmetric_load_support_controller.py), [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py), [`clinical_fsm_turning_and_recovery_controller.py`](../skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py), [`complete_sci_fullbody_sim.py`](../skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py), [`ekf_and_state_space_control.py`](../skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py), [`gait_control_bridge.ts`](../skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts), [`gait_odometry_and_spatiotemporal_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py), [`gait_phase_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_phase_estimator.py), [`gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/gait_torque_profile_planner.py), [`generate_gait_software.py`](../skills/gait-robotics-algorithms/scripts/generate_gait_software.py), [`imu_attitude_and_motion_compensator.py`](../skills/gait-robotics-algorithms/scripts/imu_attitude_and_motion_compensator.py), [`imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py), [`pelvic_and_multi_imu_gait_controller.py`](../skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py), [`swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py)
