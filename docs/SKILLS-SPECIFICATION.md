# Gait Robotics Full-Stack Suite — 스킬 명세서 (Skills Specification)

> **버전:** `v1.51.0` | **스킬 수:** **19종 통합 풀스택 모듈** (`29 → 19` 무손실 통합 · **5대 도메인 그룹 정렬** · **155개 실행 스크립트 · 118개 테스트 파일 · `737 Py + 6 TS` · 116개 레퍼런스**) | **런타임:** **`uv` 기반 Python 3.12** (`.python-version` / `pyproject.toml`, 표준 라이브러리 전용 · 선택 extra `sim`/`cad`/`rf`) · Bun 내장 전용 | **라이선스:** MIT

본 문서는 보행장애 환자(완전마비 SCI AIS A/B, 불완전마비 뇌졸중·AIS C/D·뇌성마비·파킨슨·노인 보행약화)용 **병원 재활치료 로봇(`HEAVY` 48 V · `NORMAL` 36 V)** 및 **일상 보행보조용 초경량 로봇(`LIGHT` `< 3 kg`)**을 개발하기 위한 **19종 에이전트 스킬 공식 명세서**입니다.

> **무손실 통합 및 디렉토리 호환성 안내:** 기존 29종 스킬의 **모든 실행 스크립트·단위 테스트·레퍼런스를 1줄도 삭제하지 않고** 5대 공학 도메인 **19종**으로 슬림 통합했습니다. 흡수된 10개 스킬의 원본 `SKILL.md` 본문(5단계 워크플로, 라우팅 매트릭스, 체크리스트)은 각 부모 스킬의 `references/merged-<src>-playbook.md`에 **원문 그대로 보존**되어 있습니다. Antigravity / Claude Code / OpenAI Codex 플러그인 로더와 CI 검증 규칙과의 100% 호환성을 위해 디스크상의 물리 경로는 1단계 플랫 구조(`skills/<skill-id>/SKILL.md`)를 유지하며, 최상위 라우팅 헌법은 [`AGENTS.md`](../AGENTS.md) / [`CLAUDE.md`](../CLAUDE.md), 전역 안전 규칙(Rules 1–18)은 [`rules/AGENTS.md`](../rules/AGENTS.md)를 참조하세요.  
> **과학적 근거 · 논문 · 표준 총람:** 전체 스킬의 기반 이론, 검증된 고유 DOI 동료심사 논문, `40+` 국제 표준은 [`18-scientific-foundations-theories-papers-and-standards.md`](./18-scientific-foundations-theories-papers-and-standards.md)에서, 의료기기 소프트웨어 형상관리(IEC 62304 Clause 5–9)는 [`19`](./19-iec62304-software-configuration-management-and-lifecycle.md), 마스터 오케스트레이션/ASME V&V 40은 [`20`](./20-master-orchestration-asme-vv40-hil-and-reliability.md), 강체 동역학/EKF/LQR은 [`21`](./21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md), 사용자별 HiLO 개인화(`GP-BO`/`CMA-ES`/`Locked-Weight RMA`)는 [`22`](./22-user-personalization-hilo-bo-cmaes-and-rma.md)에서 확인할 수 있으며, 보드별 온도 센서(`23`), 골반/다중 IMU 융합(`24`), 실시간 텔레메트리(`27`), 7-IMU 공간계(`29`), 안전 규격 정량 검증(`30`), IP 클린룸(`34`), Shift-Left 15-게이트(`36`), 보행 자연스러움 감사(`37`) 문서도 함께 참조하세요.

---

## 1. 명세 개요 및 전역 불변 규칙 (Global Invariants)

### 1.1 크로스 에이전트 매니페스트 및 마켓플레이스 카탈로그 (`v1.51.0`)
| 에이전트 | 매니페스트 / 카탈로그 경로 | 버전 |
| :--- | :--- | :---: |
| Python (`uv`) | [`pyproject.toml`](../pyproject.toml) · [`.python-version`](../.python-version) | `1.51.0` (`3.12`) |
| Google Antigravity | [`plugin.json`](../plugin.json) | `1.51.0` |
| Claude Code (Plugin) | [`.claude-plugin/plugin.json`](../.claude-plugin/plugin.json) | `1.51.0` |
| Claude Code (Marketplace) | [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) | `1.51.0` |
| OpenAI Codex (Plugin) | [`.codex-plugin/plugin.json`](../.codex-plugin/plugin.json) | `1.51.0` |
| OpenAI Codex (Marketplace) | [`.agents/plugins/marketplace.json`](../.agents/plugins/marketplace.json) | `local (./)` |

### 1.2 단위계 및 좌표계 규약 (SI & REP-103)
- **내부 단위계:** SI 단위(`m`, `kg`, `s`, `rad`, `Nm`, `A`, `V`, `W`)만 사용하며 도(`deg`) 변환은 UI/리포트 경계에서만 수행합니다.
- **좌표계:** 오른손 좌표계 **REP-103 Z-up** (`+X` 전방, `+Y` 좌측, `+Z` 상방)을 Blender, URDF, MuJoCo, ROS 2 전체에 통일 적용합니다.
- **매달린 하지(`-Z`) 회전 부호:** 고관절 굴곡 `-Y`, 고관절 내/외전(Roll) `+X`, 고관절 내/외회전(Yaw) `+Z`, 무릎 굴곡 `+Y`, 발목 배굴(Dorsiflexion) `-Y`, 발목 Roll `+X`.

### 1.3 전역 하드 안전 불변 규칙 (Rules 1–18, [`rules/AGENTS.md`](../rules/AGENTS.md))
| 영역 | 강제 기준 / 표준 |
| :--- | :--- |
| 제어 안전 감독기 (Rule 2) | **IEC 80601-2-78:2019 + AMD1:2024** — 피크 토크 클램프, 슬루율(`dτ/dt`), 이중 가상 ROM + 기계적 하드스톱, 과속 점성 감쇠, `1 kHz` 기준 `< 5–10 ms` 통신 워치독 |
| 장애별 안전 폴백 (Rule 2) | **완전마비(SCI AIS A/B):** 붕괴 방지용 감쇠/유지 브레이크 잠금 · **불완전마비/일상형:** 경직 충돌 방지용 순응 해제(Compliant Release) |
| Blender / 물리 검증 (Rules 3–4) | Blender MCP 안전 규칙(비파괴 작업) 및 **실제 물리 기반 정량 검증·가공 금지 원칙** |
| PCB & 모터 드라이버 (Rule 5) | 독립 **하드웨어 STO**, `V_DS ≥ 1.5 × V_clamp`, 4선 켈빈 션트(`≥ 2×` 정격), 데드타임 `100–300 ns`, **IPC-2221** `ΔT ≤ 20°C`, **IEC 60601-1** `2×MOPP` + Type BF 절연 슬롯 |
| 시스템 전장부 & 하네스 (Rule 6) | **IEC 62133-2** 배터리 팩 + Smart BMS + 주 퓨즈, AC 충전기 모션 인터록, 이중화 NC E-Stop→STO, 왕복 전압강하 `≤ 3%`(`≤ 2.5%` 목표), 키드 커넥터, 관절 굽힘 반경 `≥ 8× OD`, 3존 EMI 분리, `IEC 60529 IP42–IP54` |
| AI/LLM · 비전 · RL (Rules 7–9) | LLM 감독 안전 경계(Rule 7), 하향 틸트 카메라 프라이버시 설계 및 IMU/FSR 폴백(Rule 8), Layer-0 HOCBF RL 쉴드 + Locked-Weights 배포(Rule 9) |
| 인허가 · 소재 · `uv` (Rules 10–12) | 의료기기 20게이트 갭 감사·사전 시장 경계(Rule 10), `10⁷` 피로/갈바닉·경량 클린 하드웨어(Rule 11), `uv` 기반 Python 3.12 실행(Rule 12) |
| 무선 · 전파인증 & EMC | **KC(`KS X 3126`/`KS C 9832`) · FCC(`15.203`/`15.247`/`KDB 447498`) · CE RED(`EN 300 328`/`EN 62479`) · TELEC · SRRC** — `RP-SMA`/내장 `U.FL`, 고조파 LPF, `SWF`/`0 Ω` 전도 시험 포트, DTM 헤더, `λ_g/20` 비아 펜스, Y-캡 `≤ 100 µA` |
| 피부 온도 & 소음 | 접촉부 **`T_skin ≤ 41°C` (`43°C` 상한)**, 일상 보행보조기 **`< 50 dBA`** 목표 |
| 오케스트레이션 & 경계 (Rules 13–15) | 원샷 SSOT + ASME V&V 40 + HIL 검증(Rule 13), 설계 시 에이전트 디버그 vs 런타임 결정론 경계(Rule 14), 데이터시트 우선·SWD 보호·15존 모듈 회로/PCB·Zero-BLE 텔레메트리(Rule 15) |
| Shift-Left & 신규 로봇 (Rules 16–18) | Pre-Commit **15-게이트 계약(`SL-1..SL-15`)**(Rule 16), 신규 로봇 필수 라우팅 및 하드웨어 완결성 계약(Rule 17), 설계 완료 후 **레드팀 적대적 비평(`CRIT-01..CRIT-12`)**(Rule 18) |

---

## 2. 5대 도메인 그룹 아키텍처 & End-to-End 데이터 흐름

```mermaid
flowchart TD
  A["Group A: 소프트웨어 · 제어 · ROS 2 · 비전 · RL/AI · 개인화 HiLO (4종)"]
  B["Group B: 기구 하드웨어 · 구동기/베어링 · 소재 · 도면 · 조립 (5종)"]
  C["Group C: 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열 (3종)"]
  D["Group D: 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (2종)"]
  E["Group E: 시뮬레이션 · 3D 트윈 · 인증 · CM · 오케스트레이션 · 적대적 비평 (5종)"]

  A -->|"토크/치수/Zero-Heap C++20·C99/RL 쉴드"| B
  A -->|"제어 패키지/센서 요구"| E
  B -->|"URDF/MJCF/소재/베어링/BOM/도면/WI"| C
  B -->|"STEP/GLB/3MF 3D 모델"| E
  C -->|"10-PCB/전장/통신 SI/발열 텔레메트리"| D
  D -->|"FOC/BLE GATT/전파·EMC 감사"| E
  C -->|"DFM/열/하네스 리포트"| E
  E -->|"SL-1..SL-15 & CRIT-01..12 레드팀 피드백"| A
```

---

## 3. 19종 통합 스킬 마스터 요약 매트릭스 (5대 도메인 그룹 정렬)

| 그룹 | # | Skill ID | 통합 범위 및 핵심 기능 | 실행 스크립트 | 테스트 파일 | 레퍼런스 |
| :--- | :-: | :--- | :--- | :-: | :-: | :-: |
| **A. SW · 제어 · 비전 · RL/AI · ROS 2 (4)** | 1 | [`gait-robotics-algorithms`](../skills/gait-robotics-algorithms/SKILL.md) | 임상 FSM, 7-IMU 공간계(`docs/29`), 오도메트리(`docs/13`), 골반 추진(`docs/24`), **`active-control-software`**, **`user-personalization-hilo`** | 22 | 16 | 23 |
| **A. SW · 제어 · 비전 · RL/AI · ROS 2 (4)** | 2 | [`gait-robot-ros2-integration`](../skills/gait-robot-ros2-integration/SKILL.md) | ROS 2 Jazzy/Humble `ros2_control`, QoS, URDF/Xacro, `crc16_ccitt` | 2 | 1 | 3 |
| **A. SW · 제어 · 비전 · RL/AI · ROS 2 (4)** | 3 | [`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md) | RGB-D/스테레오/ToF 카메라, 계단/경사로 지형 인식, 프라이버시/폴백 | 2 | 1 | 3 |
| **A. SW · 제어 · 비전 · RL/AI · ROS 2 (4)** | 4 | [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md) | Sim-to-Real RL, HOCBF 쉴드, Zero-Heap MLP, **`ai-llm-integration`** (Edge AI/LLM 코파일럿) | 4 | 2 | 7 |
| **B. 기구 · 구동기 · 소재 · 도면 · 조립 (5)** | 5 | [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) | 구동기 사이징, Blender 5.3 CAD/3대 조립 영상, STEP/GLB/3MF, IP 클린룸, **`bearings-motors-and-drivetrain`** | 19 | 16 | 12 |
| **B. 기구 · 구동기 · 소재 · 도면 · 조립 (5)** | 6 | [`gait-robot-materials-and-components`](../skills/gait-robot-materials-and-components/SKILL.md) | Al 7075/Ti/CFRP `10⁷` 피로, 갈바닉, BOM 소싱 (MISUMI/Mouser/디바이스마트 등) | 3 | 2 | 4 |
| **B. 기구 · 구동기 · 소재 · 도면 · 조립 (5)** | 7 | [`gait-robot-lightweight-daily-wearable`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md) | `< 3 kg` 일상 경량(`LIGHT`), 보우덴 마찰 모델, `< 50 dBA` UX | 4 | 1 | 3 |
| **B. 기구 · 구동기 · 소재 · 도면 · 조립 (5)** | 8 | [`gait-robot-technical-drawings`](../skills/gait-robot-technical-drawings/SKILL.md) | ISO 128/5457/7200 & JIS B 0001 HLR 도면, DXF/PDF/SVG | 9 | 5 | 1 |
| **B. 기구 · 구동기 · 소재 · 도면 · 조립 (5)** | 9 | [`gait-robot-assembly-guide`](../skills/gait-robot-assembly-guide/SKILL.md) | ISO 13485 WI, 키팅 BOM, Mermaid DAG, 레고 매뉴얼 | 5 | 5 | 1 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (3)** | 10 | [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md) | KiCad 10 회로/PCB, `A*` 라우터, `2×MOPP`, 구역별 `F.SilkS` 파티션, 거버/20게이트, RF 인증 감사 | 19 | 18 | 11 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (3)** | 11 | [`gait-robot-electrical-system-harness`](../skills/gait-robot-electrical-system-harness/SKILL.md) | 배터리/BMS, 퓨즈/`I²t`, AWG 하네스, **`comm-bus-signal-integrity`** | 8 | 7 | 6 |
| **C. 전자회로 · PCB · 전장 · SI · 발열 (3)** | 12 | [`gait-robot-thermal-stress-testing`](../skills/gait-robot-thermal-stress-testing/SKILL.md) | 극한 발열, CFD 방열판/팬, 보드별 NTC/`TMP117`(`docs/23`), `41/43°C` | 3 | 3 | 1 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (2)** | 13 | [`gait-robot-electronics-firmware`](../skills/gait-robot-electronics-firmware/SKILL.md) | FOC 20–40 kHz, C99 SVPWM/STO, 12종 엔코더(`docs/12`), MCU 선정/플래싱 | 7 | 5 | 5 |
| **D. 펌웨어 · 무선 · 전파/EMC 인증 (2)** | 14 | [`gait-robot-wireless-ble-mobile-control`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | BLE/Wi-Fi, `openEMS`, **`esp32-nrf-firmware`**, **`emc-kc-certification`** | 5 | 5 | 11 |
| **E. 시뮬 · 인증 · CM · 오케스트레이션 · 비평 (5)** | 15 | [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md) | MuJoCo/MyoSuite, HTML5, 3대 로봇 진자(`Exp 1–8`), **`3d-engineering-builds`**, **`opensource-cad-cae-web3d`** | 30 | 23 | 11 |
| **E. 시뮬 · 인증 · CM · 오케스트레이션 · 비평 (5)** | 16 | [`gait-robot-medical-certification`](../skills/gait-robot-medical-certification/SKILL.md) | MFDS/FDA/EU MDR 20게이트, 안전 규격 14체크(`docs/30`), **`validation-regulatory`** | 5 | 3 | 9 |
| **E. 시뮬 · 인증 · CM · 오케스트레이션 · 비평 (5)** | 17 | [`gait-robot-iec62304-sw-lifecycle-cm`](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) | IEC 62304 §5–9, IEEE 828 SCMP, SOUP, CycloneDX 1.5 SBOM(`docs/19`) | 2 | 1 | 2 |
| **E. 시뮬 · 인증 · CM · 오케스트레이션 · 비평 (5)** | 18 | [`gait-robot-master-orchestrator`](../skills/gait-robot-master-orchestrator/SKILL.md) | SSOT 오케스트레이터(`19/19`), ASME V&V 40, `SL-1..15`, CI 인증(`docs/20`) | 5 | 3 | 2 |
| **E. 시뮬 · 인증 · CM · 오케스트레이션 · 비평 (5)** | 19 | [`gait-robot-adversarial-design-critic`](../skills/gait-robot-adversarial-design-critic/SKILL.md) | 레드팀 적대적 설계 비평가(`CRIT-01..CRIT-12`, `--strict`) | 1 | 1 | 1 |
| **합계** | **19** | **5대 도메인 그룹 · 19 Full-Stack Skills** | **`29 → 19` 무손실 통합 (`737 Py + 6 TS = 743`)** | **155** | **118** | **116** |

---

## 4. 도메인 그룹별 스킬 상세 명세서

### Group A — 소프트웨어 · 제어 · ROS 2 · 비전 · RL/AI · 개인화 (4종)

#### A.1 `gait-robotics-algorithms` (통합: `active-control-software`, `user-personalization-hilo`)
- **진입 문서:** [`skills/gait-robotics-algorithms/SKILL.md`](../skills/gait-robotics-algorithms/SKILL.md)
- **핵심 범위:** 보행 위상 추정(IMU/sEMG/AFO), 충격 게이트 `R_sb` IMU/ZUPT, 실시간 FK+ZUPT 보행 오도메트리(`10MWT`/`6MWT`, `docs/13`), 발목·발 3중 접지 융합, 발 끌림 방지(`swing_clearance_and_sts_controller.py`), 임상 마스터 FSM·곡선/피벗 회전·후진·걸림/미끄러짐/낙상 회복·`6.5 Hz` 클로누스 노치·근피로 AAN·온라인 ICP·트레드밀/BWS(`docs/14`), 3D-LIPM/MPC(`zmp_bounds_from_foot`), 12-DOF 전신 SCI 생성기, **VHIP·EKF/LQR(`docs/21`)**, **골반 추진/다중 IMU(`docs/24`)**, **7-IMU 3D 공간계 예측(`docs/29`)**, 비대칭 하중 지지 제어.
- **통합된 능동 제어 (`active-control-software`):** REP-103 2/3-DOF 라그랑지안 CTC(`PlanarLeg2DOF.from_anthropometry`), `SE(3)` PoE·충격 맵(`docs/21`), 투명 모드, Tustin 속도형 DOB & RK4 ADRC/ESO, HZD 베지어 가상 제약, C1 위상 스케줄링, Ames HOCBF, 환자 치수 스케일링(`scale_spec_for_anthropometry`), Zero-Heap C++20/C99 코드생성.
- **통합된 개인화 (`user-personalization-hilo`):** 3분 캘리브레이션, Safe HiLO(`GP-BO`/`CMA-ES`), `Locked-Weight RMA` 및 다회차 감량(`docs/22`).
- **원문 보존 플레이북:** [`merged-gait-robot-active-control-software-playbook.md`](../skills/gait-robotics-algorithms/references/merged-gait-robot-active-control-software-playbook.md) · [`merged-gait-robot-user-personalization-hilo-playbook.md`](../skills/gait-robotics-algorithms/references/merged-gait-robot-user-personalization-hilo-playbook.md) (총 **23** 레퍼런스, **22** 실행 스크립트 [Py 21 + TS 1], **16** 테스트 파일).

#### A.2 `gait-robot-ros2-integration`
- **진입 문서:** [`skills/gait-robot-ros2-integration/SKILL.md`](../skills/gait-robot-ros2-integration/SKILL.md)
- **핵심 범위:** ROS 2 Jazzy/Humble `ros2_control` 패키지 자동 생성(15~16파일, `crc16_ccitt` `16B/24B` 코덱, `config/controllers.yaml` 내 `anthropometry:` 7필드, Gazebo Sim `1 kHz` ODE) 및 QoS/URDF 정적·동적 검증 (**2** 실행 스크립트, **1** 테스트 파일, **3** 레퍼런스).

#### A.3 `gait-robot-vision-perception`
- **진입 문서:** [`skills/gait-robot-vision-perception/SKILL.md`](../skills/gait-robot-vision-perception/SKILL.md)
- **핵심 범위:** RGB-D/스테레오/ToF 카메라 선정·마운팅·REP-103 광학 프레임, 계단/경사/장애물 선행 인식, 3프레임 히스테리시스, `> 200 ms` IMU/FSR 폴백, 하향 틸트 프라이버시 설계 (**2** 실행 스크립트, **1** 테스트 파일, **3** 레퍼런스).

#### A.4 `gait-robot-rl-sim2real` (통합: `ai-llm-integration`)
- **진입 문서:** [`skills/gait-robot-rl-sim2real/SKILL.md`](../skills/gait-robot-rl-sim2real/SKILL.md)
- **핵심 범위:** Sim-to-Real 강화학습 환경/보상 설계, pHRI/액추에이터/지형 Domain Randomization, Layer-0 Ames HOCBF + NaN/워치독 실드, Zero-Heap C++20/C99 MLP 내보내기.
- **통합된 AI/LLM (`ai-llm-integration`):** 3계층 Edge AI/LLM 안전 분리, 결정론적 가드레일(변화폭·권한·프롬프트 인젝션·신뢰도 차단), 엣지 NPU/GPU/CPU 지연 예산, Perera MCID 근거 기반 SOAP 임상 리포트.
- **원문 보존 플레이북:** [`merged-gait-robot-ai-llm-integration-playbook.md`](../skills/gait-robot-rl-sim2real/references/merged-gait-robot-ai-llm-integration-playbook.md) (총 **7** 레퍼런스, **4** 실행 스크립트, **2** 테스트 파일).

---

### Group B — 기구 하드웨어 · 구동기/베어링 · 소재 · 도면 · 조립 (5종)

#### B.1 `gait-robot-design-blender` (통합: `bearings-motors-and-drivetrain`)
- **진입 문서:** [`skills/gait-robot-design-blender/SKILL.md`](../skills/gait-robot-design-blender/SKILL.md)
- **핵심 범위:** BLDC/QDD/SEA/하모닉 구동기 사이징, Winter 인체 치수, 6-DOF/12-DOF URDF·MJCF 내보내기, PCB 케이스 DFM/DFA(`.STEP`/`.scad`/SOP), Blender 5.3 `bpy` 파라미터릭 3D 외골격 생성, **3대 로봇(`HEAVY`/`NORMAL`/`LIGHT`) 단계별·상업용·동시 조립 애니메이터**, GLB/glTF 및 STEP 결합 검증, 인체공학/파단·피로 감사, **IP 클린룸 및 FTO 감사(`docs/34`)**, 3DP 팩 내보내기.
- **통합된 베어링/모터/구동계 (`bearings-motors-and-drivetrain`):** THK `RB`/`RU` 크로스롤러 베어링(`ISO 281` `L10`, `2M/dp`, `ISO 76`), 커스텀 중공축 BLDC 제작 분해 SVG/SOP, 시중 모터(`AK80-9`, `RI70/80`, `Maxon`, `TQ ILM`, `Kollmorgen`) 및 8게이트 드라이버 호환성.
- **원문 보존 플레이북:** [`merged-gait-robot-bearings-motors-and-drivetrain-playbook.md`](../skills/gait-robot-design-blender/references/merged-gait-robot-bearings-motors-and-drivetrain-playbook.md) (총 **12** 레퍼런스, **19** 실행 스크립트, **16** 테스트 파일).

#### B.2 `gait-robot-materials-and-components`
- **진입 문서:** [`skills/gait-robot-materials-and-components/SKILL.md`](../skills/gait-robot-materials-and-components/SKILL.md)
- **핵심 범위:** CFRP/Al 7075/Ti-6Al-4V/CF-PEEK `10⁷` 사이클 Goodman 피로·갈바닉(`SCE`), eGaN vs OptiMOS 6, 중공축 패키징, **MISUMI KR / Mouser KR / 디바이스마트 / 엘레파츠 / DigiKey / LCSC** 부품 검색 URL & 6파일 BOM CSV 내보내기 (**3** 실행 스크립트, **2** 테스트 파일, **4** 레퍼런스).

#### B.3 `gait-robot-lightweight-daily-wearable`
- **진입 문서:** [`skills/gait-robot-lightweight-daily-wearable/SKILL.md`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md)
- **핵심 범위:** `< 2.5–3.5 kg` 일상 경량 고관절/소프트 엑소슈트(`LIGHT`), `< 50 dBA` 소음, 보우덴 Capstan 마찰/히스테리시스, 최소 센서 5모드 보행 분류기, 허리/허벅지 벨트 사이징 및 DFM 감사 (**4** 실행 스크립트, **1** 테스트 파일, **3** 레퍼런스).

#### B.4 `gait-robot-technical-drawings`
- **진입 문서:** [`skills/gait-robot-technical-drawings/SKILL.md`](../skills/gait-robot-technical-drawings/SKILL.md)
- **핵심 범위:** 3D B-Rep `.STEP` → OpenCASCADE `HLRBRep_Algo` 기반 **ISO 128 / 5457 / 7200 & JIS B 0001** 흑백 멀티시트 제작 도면(GA, 해칭 단면, CNC/SLS 상세, 길이 조절기, 모터·기어·베어링·체결부, HMI 리모컨, DXF 리버스 CAD, GD&T) `.SVG/.PDF/.PNG` 생성 (**9** 실행 스크립트, **5** 테스트 파일, **1** 레퍼런스).

#### B.5 `gait-robot-assembly-guide`
- **진입 문서:** [`skills/gait-robot-assembly-guide/SKILL.md`](../skills/gait-robot-assembly-guide/SKILL.md)
- **핵심 범위:** 제조 BOM CSV / eBOM JSON → **ISO 13485** 부품별 조립 작업표준서(WI), 키팅 검증표, Mermaid 의존성 DAG, 체결 토크/Loctite, Poka-Yoke, `ESD`/`G10 갈바닉`/`Battery-Last` 불변 규칙, **레고 스타일 매뉴얼 북클릿**, 모터·프레임·다리 및 PCB 케이스 조립 시트, EOL QC 서명 시트 (**5** 실행 스크립트, **5** 테스트 파일, **1** 레퍼런스).

---

### Group C — 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열/스트레스 (3종)

#### C.1 `gait-robot-pcb-hardware-design`
- **진입 문서:** [`skills/gait-robot-pcb-hardware-design/SKILL.md`](../skills/gait-robot-pcb-hardware-design/SKILL.md)
- **핵심 범위:** `8L/6L/4L/2L` 멀티보드 분할(`HEAVY` 607 + `NORMAL` 722 + `LIGHT` 337 = **10 프로덕션 보드 · 1,666 FPs · 0 DRC**), 3상 BLDC 드라이버·IPC-2221·`2×MOPP`, 실제 핀별 넷리스트 & 멀티레이어 옥틸리니어 `A*` 라우터, **KiCad 9/10** `.kicad_pcb`/`.kicad_sch` + Specctra `.dsn`, Gerber/IPC-356 넷체크, Cauer 발열, 커넥터 메이트 BOM(`docs/26`), **PrimePCB 20게이트 + RF 인증 하드웨어 감사(`audit_board_rf_cert_hardware`)** (**18** 실행 스크립트, **17** 테스트 파일, **11** 레퍼런스).

#### C.2 `gait-robot-electrical-system-harness` (통합: `comm-bus-signal-integrity`)
- **진입 문서:** [`skills/gait-robot-electrical-system-harness/SKILL.md`](../skills/gait-robot-electrical-system-harness/SKILL.md)
- **핵심 범위:** `S×P` Li-ion/LiFePO4 배터리·Smart BMS·주 퓨즈(`IEC 62133-2`), 100 kg+ 코디자이너, 케이블 `I²t` 화재/프리차지/압착 검증, AWG(`≤ 2.5%`), 키드 커넥터, 이중화 NC E-Stop/STO, 3존 EMI 분리, Nailboard SVG, 전력 트리 다이어그램, OCCT 3D 전력 케이블 오버레이.
- **통합된 통신 버스 SI (`comm-bus-signal-integrity`):** `I2C`/`UART`/`SPI` 보드 외부 배선 한계 물리(RC 지연, 그라운드 시프트, EMI) 및 `RS-422`/`BiSS-C`/`CAN-FD 5 Mbps`(`60.4+60.4 Ω + 4.7 nF`)/`EtherCAT` 거리·종단·오실로스코프 SI 검증.
- **원문 보존 플레이북:** [`merged-gait-robot-comm-bus-signal-integrity-playbook.md`](../skills/gait-robot-electrical-system-harness/references/merged-gait-robot-comm-bus-signal-integrity-playbook.md) (총 **6** 레퍼런스, **8** 실행 스크립트, **7** 테스트 파일).

#### C.3 `gait-robot-thermal-stress-testing`
- **진입 문서:** [`skills/gait-robot-thermal-stress-testing/SKILL.md`](../skills/gait-robot-thermal-stress-testing/SKILL.md)
- **핵심 범위:** 6대 극한 발열·전기 스트레스 시나리오(`40°C` 연속 보행, `100 kg` 계단 버스트, 구속 `15 s`, `5×` STS 회생), 방열판/진공포팅/TIM/강제공랭 CFD, **보드별 `NTC`/`TMP117`/`TMP1075` 텔레메트리(`docs/23`)**, `IEC 60601-1` `41/43°C` 피부 온도 및 Zero-Heap C99/C++20 열 폴드백·`500 ms` 스톨 워치독 (**3** 실행 스크립트, **3** 테스트 파일, **1** 레퍼런스).

---

### Group D — 임베디드 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (2종)

#### D.1 `gait-robot-electronics-firmware`
- **진입 문서:** [`skills/gait-robot-electronics-firmware/SKILL.md`](../skills/gait-robot-electronics-firmware/SKILL.md)
- **핵심 범위:** 20–40 kHz FOC 전류 루프, C99 SVPWM/STO, 2계층 관절↔중앙 버스 아키텍트(`docs/10`), 12종 엔코더 선정/8규칙 린터/듀얼 엔코더 C99(`docs/12`), IC/MCU/CPU 선정 및 플래싱 가이드, 전력/열/회생 예산 (**7** 실행 스크립트, **5** 테스트 파일, **5** 레퍼런스).

#### D.2 `gait-robot-wireless-ble-mobile-control` (통합: `esp32-nrf-firmware`, `emc-kc-certification`)
- **진입 문서:** [`skills/gait-robot-wireless-ble-mobile-control/SKILL.md`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md)
- **핵심 범위:** BLE 6.0/6.2 & Wi-Fi 6 SoC 선정, `50 Ω` CPWG·`λ_g/20`·Friis 링크버짓, **`B7_RF_CERT_TEST` 전파인증 회로도/BOM**(`FL_RF` 고조파 LPF, `J_SWF`+`0 Ω` 전도 시험 포트, `J_DTM`, `SH_RF`, `±10 ppm` 크리스탈, `RP-SMA`), SAR 백오프 게이트, **오픈소스 RF/EM 시뮬레이션 6파일 생성기(`openEMS`, `gerber2ems`, `AWS Palace`, `scikit-rf`, `Ngspice RF`, `Elmer FEM`, `ParaView`, [`docs/16`](./16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md))**.
- **통합된 무선 펌웨어 (`esp32-nrf-firmware`):** Nordic `nRF54L15/5340/52840`(Zephyr/NCS + MCUboot A/B OTA) 및 Espressif `ESP32-C5/C6/S3`(ESP-IDF v5.x + FreeRTOS + NimBLE), `56` UUID 레지스트리(`docs/09`), LE Secure Connections(MITM), Zero-Heap C99 프로토콜/안전/OTA 헤더, Flutter BLE SDK 생성.
- **통합된 EMC/KC 인증 (`emc-kc-certification`):** 5개국(**한국 KC** / FCC / CE RED / TELEC / SRRC) EMC/RF 매트릭스, 방사/전도 노이즈, Y-캡 누설전류(`≤ 100 µA`), `360°` 실드 본딩, 모듈 재사용 판별(`FCC 15.203`), 웨어러블 `SAR`/`MPE` 합산, `.kicad_pcb` EMC + 2.4/5 GHz RF 인증 감사.
- **원문 보존 플레이북:** [`merged-gait-robot-esp32-nrf-firmware-playbook.md`](../skills/gait-robot-wireless-ble-mobile-control/references/merged-gait-robot-esp32-nrf-firmware-playbook.md) · [`merged-gait-robot-emc-kc-certification-playbook.md`](../skills/gait-robot-wireless-ble-mobile-control/references/merged-gait-robot-emc-kc-certification-playbook.md) (총 **11** 레퍼런스, **5** 실행 스크립트, **5** 테스트 파일).

---

### Group E — 시뮬레이션 · 3D 트윈 · 인증 · CM · 오케스트레이션 · 적대적 비평 (5종)

#### E.1 `gait-robot-interactive-simulator` (통합: `3d-engineering-builds`, `opensource-cad-cae-web3d`)
- **진입 문서:** [`skills/gait-robot-interactive-simulator/SKILL.md`](../skills/gait-robot-interactive-simulator/SKILL.md)
- **핵심 범위:** 오프라인 HTML5 Canvas 60 FPS 시뮬레이터 + MuJoCo 3D / C99 폐루프 HIL / MCU 센서 수집 HIL + `135.3 kg` 풀로드/신체치수 ZMP·FOC 텔레메트리·Before/After(`docs/15`) + **18-근육 Rajagopal 해부학·Voigt/3층 의복 pHRI·2분절 MTP·다중심 ICR·착의 `MyoSuite/MyoLegs` 80-근육 디지털 트윈(`docs/17`, `docs/30..33`)**, 통합 실시간 텔레메트리 컨트롤룸(`docs/27`), 보행 자연스러움 운동학 감사(`docs/37`).
- **통합된 3D 디지털 트윈 (`3d-engineering-builds`):** `@meta_pavy` 13-패널 오프라인 WebGL 3D 디지털 트윈(`36` 부품, `GA-01/02` SVG, 12모드 물리, `.3MF/.STL/.STEP/.GLB`) + `boraiks/illustrate` 패턴 6대 서브시스템 컷어웨이 해설서·원문 인용 검증·4상태 시각 QA([`docs/11`](./11-interactive-cutaway-explainers-and-visual-qa.md)).
- **통합된 오픈소스 CAD/CAE/Web3D (`opensource-cad-cae-web3d`):** 12대 오픈소스 저장소(`SolidCraft`, `FreeCAD`, `CadQuery`, `build123d`, `OpenSCAD`, `Pyleecan`, `Elmer`, `CalculiX`, `Three.js`, `glTF Transform`, `meshoptimizer`, `Model Viewer`) 워크벤치 및 축경 간섭 전파 테스트.
- **원문 보존 플레이북:** [`merged-gait-robot-3d-engineering-builds-playbook.md`](../skills/gait-robot-interactive-simulator/references/merged-gait-robot-3d-engineering-builds-playbook.md) · [`merged-gait-robot-opensource-cad-cae-web3d-playbook.md`](../skills/gait-robot-interactive-simulator/references/merged-gait-robot-opensource-cad-cae-web3d-playbook.md) (총 **11** 레퍼런스, **30** 실행 스크립트, **23** 테스트 파일).

#### E.2 `gait-robot-medical-certification` (통합: `validation-regulatory`)
- **진입 문서:** [`skills/gait-robot-medical-certification/SKILL.md`](../skills/gait-robot-medical-certification/SKILL.md)
- **핵심 범위:** **한국 식약처(MFDS)** · **미국 FDA 510(k) `PHL`** · **EU MDR `2017/745`** 인허가 경로(`ISO 5363:2024`, `ISO 13849-1:2023`, `ISO 13854` 및 비의료 `--non-medical-wellness` `ISO 13482`/`ASTM F48` 분기), **20-게이트 설계 갭 감사**, **14-체크 원스톱 안전 규격 정량 검증기([`docs/30`](./30-safety-standards-compliance-verification.md))**.
- **통합된 V&V/FMEA/임상 (`validation-regulatory`):** HIL 다이나모미터 벤치·고장 주입, ISO 14971 FMEA, Perera (2006) MCID 임상 분석.
- **원문 보존 플레이북:** [`merged-gait-robot-validation-regulatory-playbook.md`](../skills/gait-robot-medical-certification/references/merged-gait-robot-validation-regulatory-playbook.md) (총 **9** 레퍼런스, **5** 실행 스크립트, **3** 테스트 파일).

#### E.3 `gait-robot-iec62304-sw-lifecycle-cm`
- **진입 문서:** [`skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md`](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md)
- **핵심 범위:** **IEC 62304 Clauses 5–9 (A/B/C 전면 적용 Clause 8/9)** · **IEEE 828-2012 SCMP** · **ISO 13485** · **식약처 MFDS STED/KGMP** · **FDA 2023년 6월 Basic vs Enhanced & Section 524B CycloneDX 1.5 SBOM** · **EU MDR Annex II / `MDCG 2019-11`** 기반 10파일 형상관리 패키지 생성기 + 12게이트 컴플라이언스 감사기([`docs/19`](./19-iec62304-software-configuration-management-and-lifecycle.md)) (**2** 실행 스크립트, **1** 테스트 파일, **2** 레퍼런스).

#### E.4 `gait-robot-master-orchestrator`
- **진입 문서:** [`skills/gait-robot-master-orchestrator/SKILL.md`](../skills/gait-robot-master-orchestrator/SKILL.md)
- **핵심 범위:** 단일 환자/제품 스펙(`heavy_48v_gait_assist` 포함 7종 프로파일)으로 **19개 스킬 전체를 일괄 실행**하고 `robot_ssot_manifest.json`(SHA-256), **ASME V&V 40-2018 16-코너 최악 공차 스윕**, **HIL 다이나모미터 8대 검증 프로토콜/잔차 비교기**, **Shift-Left 15-게이트(`SL-1..SL-15`, `docs/36`)**, **폐루프 디버그 하네스(`docs/28`)**, **19-스킬 CI 신뢰성 인증**을 통합 수행([`docs/20`](./20-master-orchestration-asme-vv40-hil-and-reliability.md)) (**5** 실행 스크립트, **3** 테스트 파일, **2** 레퍼런스).

#### E.5 `gait-robot-adversarial-design-critic`
- **진입 문서:** [`skills/gait-robot-adversarial-design-critic/SKILL.md`](../skills/gait-robot-adversarial-design-critic/SKILL.md)
- **핵심 범위:** **12개 벡터 레드팀 적대적 설계 비평가(`CRIT-01..CRIT-12`)** — 펌웨어·URDF/MJCF·기계적 길이조절기·3D 인쇄 플레이트·PCB·안전 마진·도면 주석 누락을 가차 없이 적발하고 `--all-samples --strict`로 `CRITICAL = 0`을 강제 (**1** 실행 스크립트, **1** 테스트 파일, **1** 레퍼런스).

---

## 5. 마스터 검증 합격 기준 (Acceptance Gates)

| 게이트 | 검증 명령 | 합격 기준 |
| :--- | :--- | :--- |
| Python 단위 테스트 | `for d in skills/*/scripts; do uv run python -m unittest discover -s "$d" -p "test_*.py"; done` | **19/19 스위트 · `737/737` Python PASS** (`118` 테스트 파일) |
| TypeScript 브리지 | `bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test` | **`6/6` PASS** |
| Shift-Left 계약 게이트 | `uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py` | **`15/15` PASS (`SL-1..SL-15`)** · 깨진 링크 `0` · IP 위반 `0` · 로컬 경로 `0` |
| 19-스킬 신뢰성 인증 | `uv run python skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py` | **3대 플래그십(`HEAVY`/`NORMAL`/`LIGHT`) · ASME V&V 40 16/16 · Rules 1–18 · `1.51.0` PASS** |
| 적대적 설계 비평가 | `uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py --all-samples --strict` | **`0 CRITICAL`** (`HEAVY`/`NORMAL`/`LIGHT` 각 `100/100`) |
| C++20/C99 라이브 컴파일 | `test_active_control.py`, `test_hybrid_leg_3dof_and_se3_dynamics.py`, `test_hilo_personalization.py`, `test_ros2_integration.py`, `test_generator.py`, `test_clinical_fsm_turning_and_recovery.py`, `test_gait_odometry.py`, `wireless_safety_bridge.h` (`clang++`/`clang` 존재 시) | `-Wall -Wextra -Werror` 통과 및 런타임 어서션 성공 |
| 매니페스트 & 링크 | JSON/`pyproject.toml`(`tomllib`) 파싱, `SKILL.md` frontmatter(19종), 상대 링크 검사, 고아 스크립트/레퍼런스 `0`, 로컬 홈 절대경로 무포함 | 깨진 링크 `0`, 모든 매니페스트 `version: 1.51.0` |

> **의료·규제 안내:** 본 명세서의 모든 산출물은 **교육·연구·시뮬레이션·초기 프로토타이핑 목적**입니다. 실제 인체 착용 및 상용화 전에는 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482 / KC·FCC·CE RED·TELEC·SRRC** 검증, IRB 임상시험 및 규제 당국 인허가가 필수입니다.

---

## 부록 A. 19개 스킬 전체 실행 스크립트 전수 인벤토리 (`155 / 155`)

### Group A — 소프트웨어 · 제어 · 비전 · RL/AI · ROS 2 (4종)
- **`gait-robotics-algorithms`** (22): [`aan_impedance_controller.py`](../skills/gait-robotics-algorithms/scripts/aan_impedance_controller.py), [`active_controller_codegen.py`](../skills/gait-robotics-algorithms/scripts/active_controller_codegen.py), [`active_leg_dynamics_ctc.py`](../skills/gait-robotics-algorithms/scripts/active_leg_dynamics_ctc.py), [`ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py), [`asymmetric_load_support_controller.py`](../skills/gait-robotics-algorithms/scripts/asymmetric_load_support_controller.py), [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py), [`clinical_fsm_turning_and_recovery_controller.py`](../skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py), [`complete_sci_fullbody_sim.py`](../skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py), [`dob_and_eso_observer.py`](../skills/gait-robotics-algorithms/scripts/dob_and_eso_observer.py), [`ekf_and_state_space_control.py`](../skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py), [`gait_control_bridge.ts`](../skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts), [`gait_odometry_and_spatiotemporal_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py), [`gait_phase_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_phase_estimator.py), [`gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/gait_torque_profile_planner.py), [`generate_gait_software.py`](../skills/gait-robotics-algorithms/scripts/generate_gait_software.py), [`hilo_personalization_engine.py`](../skills/gait-robotics-algorithms/scripts/hilo_personalization_engine.py), [`hybrid_leg_3dof_and_se3_dynamics.py`](../skills/gait-robotics-algorithms/scripts/hybrid_leg_3dof_and_se3_dynamics.py), [`hzd_bezier_phase_scheduler.py`](../skills/gait-robotics-algorithms/scripts/hzd_bezier_phase_scheduler.py), [`imu_attitude_and_motion_compensator.py`](../skills/gait-robotics-algorithms/scripts/imu_attitude_and_motion_compensator.py), [`imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py), [`pelvic_and_multi_imu_gait_controller.py`](../skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py), [`swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py)
- **`gait-robot-ros2-integration`** (2): [`ros2_package_generator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py), [`ros2_qos_and_urdf_validator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py)
- **`gait-robot-vision-perception`** (2): [`camera_mount_and_fov_designer.py`](../skills/gait-robot-vision-perception/scripts/camera_mount_and_fov_designer.py), [`vision_terrain_analyzer.py`](../skills/gait-robot-vision-perception/scripts/vision_terrain_analyzer.py)
- **`gait-robot-rl-sim2real`** (4): [`edge_ai_and_clinical_report.py`](../skills/gait-robot-rl-sim2real/scripts/edge_ai_and_clinical_report.py), [`llm_safety_guardrail.py`](../skills/gait-robot-rl-sim2real/scripts/llm_safety_guardrail.py), [`rl_env_and_dr_builder.py`](../skills/gait-robot-rl-sim2real/scripts/rl_env_and_dr_builder.py), [`rl_policy_shield_and_export.py`](../skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py)

### Group B — 기구 하드웨어 · 구동기/베어링 · 소재 · 도면 · 조립 (5종)
- **`gait-robot-design-blender`** (19): [`actuator_sizing.py`](../skills/gait-robot-design-blender/scripts/actuator_sizing.py), [`bearing_motor_cots_and_assembly_designer.py`](../skills/gait-robot-design-blender/scripts/bearing_motor_cots_and_assembly_designer.py), [`biomechanics_ergonomics_auditor.py`](../skills/gait-robot-design-blender/scripts/biomechanics_ergonomics_auditor.py), [`blender_53_asset_qa_gate.py`](../skills/gait-robot-design-blender/scripts/blender_53_asset_qa_gate.py), [`blender_exoskeleton_generator.py`](../skills/gait-robot-design-blender/scripts/blender_exoskeleton_generator.py), [`blender_multi_robot_commercial_animator.py`](../skills/gait-robot-design-blender/scripts/blender_multi_robot_commercial_animator.py), [`blender_step_by_step_assembly_animator.py`](../skills/gait-robot-design-blender/scripts/blender_step_by_step_assembly_animator.py), [`blender_trilogy_simultaneous_animator.py`](../skills/gait-robot-design-blender/scripts/blender_trilogy_simultaneous_animator.py), [`cad_interface_clearance_auditor.py`](../skills/gait-robot-design-blender/scripts/cad_interface_clearance_auditor.py), [`export_all_parts_3dp_pack.py`](../skills/gait-robot-design-blender/scripts/export_all_parts_3dp_pack.py), [`glb_gltf_validator_gate.py`](../skills/gait-robot-design-blender/scripts/glb_gltf_validator_gate.py), [`ip_cleanroom_auditor.py`](../skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py), [`mechanical_assembly_bom_cad.py`](../skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py), [`mold_and_3dp_dfm_audit.py`](../skills/gait-robot-design-blender/scripts/mold_and_3dp_dfm_audit.py), [`pcb_enclosure_cad_generator.py`](../skills/gait-robot-design-blender/scripts/pcb_enclosure_cad_generator.py), [`step_hardware_fit_validator.py`](../skills/gait-robot-design-blender/scripts/step_hardware_fit_validator.py), [`structural_fracture_fatigue_auditor.py`](../skills/gait-robot-design-blender/scripts/structural_fracture_fatigue_auditor.py), [`urdf_mjcf_exporter.py`](../skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py), [`wearable_sizing_enclosure_cad.py`](../skills/gait-robot-design-blender/scripts/wearable_sizing_enclosure_cad.py)
- **`gait-robot-materials-and-components`** (3): [`electronic_component_selector.py`](../skills/gait-robot-materials-and-components/scripts/electronic_component_selector.py), [`parts_search_and_bom_exporter.py`](../skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py), [`structural_material_fatigue_optimizer.py`](../skills/gait-robot-materials-and-components/scripts/structural_material_fatigue_optimizer.py)
- **`gait-robot-lightweight-daily-wearable`** (4): [`bowden_cable_model.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/bowden_cable_model.py), [`dfm_manufacturing_audit.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/dfm_manufacturing_audit.py), [`minimal_sensor_classifier.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py), [`waist_thigh_belt_sizing.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/waist_thigh_belt_sizing.py)
- **`gait-robot-technical-drawings`** (9): [`dxf_drawing_and_reverse_cad.py`](../skills/gait-robot-technical-drawings/scripts/dxf_drawing_and_reverse_cad.py), [`generate_motor_gear_bearing_fastener_drawings.py`](../skills/gait-robot-technical-drawings/scripts/generate_motor_gear_bearing_fastener_drawings.py), [`iso_drawing_engine.py`](../skills/gait-robot-technical-drawings/scripts/iso_drawing_engine.py), [`length_adjuster_iso_drawing.py`](../skills/gait-robot-technical-drawings/scripts/length_adjuster_iso_drawing.py), [`mechanical_detail_primitives.py`](../skills/gait-robot-technical-drawings/scripts/mechanical_detail_primitives.py), [`occt_hmi_remote_button_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_hmi_remote_button_drawings.py), [`occt_jis_assembly_and_fab_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_jis_assembly_and_fab_drawings.py), [`occt_step_to_iso_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_step_to_iso_drawings.py), [`part_fabrication_sheet_generator.py`](../skills/gait-robot-technical-drawings/scripts/part_fabrication_sheet_generator.py)
- **`gait-robot-assembly-guide`** (5): [`assembly_guide_generator.py`](../skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py), [`factory_modular_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/factory_modular_assembly_sheet.py), [`lego_manual_booklet_generator.py`](../skills/gait-robot-assembly-guide/scripts/lego_manual_booklet_generator.py), [`motor_frame_leg_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/motor_frame_leg_assembly_sheet.py), [`pcb_enclosure_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/pcb_enclosure_assembly_sheet.py)

### Group C — 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열 (3종)
- **`gait-robot-pcb-hardware-design`** (19): [`ai_pcb_artwork_planner.py`](../skills/gait-robot-pcb-hardware-design/scripts/ai_pcb_artwork_planner.py), [`apple_pcb_layout_hygiene.py`](../skills/gait-robot-pcb-hardware-design/scripts/apple_pcb_layout_hygiene.py), [`connector_mating_bom_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/connector_mating_bom_generator.py), [`full_eda_board_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/full_eda_board_generator.py), [`gerber_ipc356_netcheck.py`](../skills/gait-robot-pcb-hardware-design/scripts/gerber_ipc356_netcheck.py), [`imu_9axis_selector_and_validator.py`](../skills/gait-robot-pcb-hardware-design/scripts/imu_9axis_selector_and_validator.py), [`kicad10_schematic_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py), [`kicad_freerouting_pipeline.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad_freerouting_pipeline.py), [`motor_and_driver_physics_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_and_driver_physics_analyzer.py), [`motor_driver_matcher_and_schematic.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_driver_matcher_and_schematic.py), [`motor_emf_regen_and_emi_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_emf_regen_and_emi_analyzer.py), [`octilinear_astar_router.py`](../skills/gait-robot-pcb-hardware-design/scripts/octilinear_astar_router.py), [`pcb_14point_preorder_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py), [`pcb_and_driver_designer.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py), [`pcb_passive_protection_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py), [`pcb_placement_and_postroute_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_placement_and_postroute_auditor.py), [`pcb_thermal_simulator.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_thermal_simulator.py), [`pcb_zone_silkscreen_and_renderer.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_zone_silkscreen_and_renderer.py), [`pcba_manufacturing_release_packager.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcba_manufacturing_release_packager.py)
- **`gait-robot-electrical-system-harness`** (8): [`battery_pack_and_charger_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/battery_pack_and_charger_designer.py), [`cable_fire_and_protection_validator.py`](../skills/gait-robot-electrical-system-harness/scripts/cable_fire_and_protection_validator.py), [`cable_harness_nailboard_generator.py`](../skills/gait-robot-electrical-system-harness/scripts/cable_harness_nailboard_generator.py), [`comm_bus_si_analyzer.py`](../skills/gait-robot-electrical-system-harness/scripts/comm_bus_si_analyzer.py), [`electrical_system_harness_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py), [`fullstack_robot_co_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/fullstack_robot_co_designer.py), [`occt_robot_power_cable_overlay.py`](../skills/gait-robot-electrical-system-harness/scripts/occt_robot_power_cable_overlay.py), [`system_power_tree_diagram.py`](../skills/gait-robot-electrical-system-harness/scripts/system_power_tree_diagram.py)
- **`gait-robot-thermal-stress-testing`** (3): [`airflow_cfd_heatsink_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py), [`board_temp_sensor_and_telemetry.py`](../skills/gait-robot-thermal-stress-testing/scripts/board_temp_sensor_and_telemetry.py), [`thermal_and_stress_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/thermal_and_stress_simulator.py)

### Group D — 임베디드 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (2종)
- **`gait-robot-electronics-firmware`** (7): [`canfd_bus_budget.py`](../skills/gait-robot-electronics-firmware/scripts/canfd_bus_budget.py), [`foc_current_loop_sim.py`](../skills/gait-robot-electronics-firmware/scripts/foc_current_loop_sim.py), [`foc_driver_c99_codegen.py`](../skills/gait-robot-electronics-firmware/scripts/foc_driver_c99_codegen.py), [`joint_central_bus_architect.py`](../skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py), [`motor_angle_encoder_designer.py`](../skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py), [`motor_ic_mcu_and_flashing_selector.py`](../skills/gait-robot-electronics-firmware/scripts/motor_ic_mcu_and_flashing_selector.py), [`power_thermal_budget.py`](../skills/gait-robot-electronics-firmware/scripts/power_thermal_budget.py)
- **`gait-robot-wireless-ble-mobile-control`** (5): [`emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/emc_kc_and_grounding_analyzer.py), [`esp32_nrf_firmware_generator.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/esp32_nrf_firmware_generator.py), [`rf_opensource_em_sim_exporter.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py), [`wearable_ble_spec_generator.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py), [`wireless_ble_circuit_and_app_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py)

### Group E — 시뮬레이션 · 3D 트윈 · 인증 · CM · 오케스트레이션 · 적대적 비평 (5종)
- **`gait-robot-interactive-simulator`** (30): [`actuator_pendulum_bench_sim.py`](../skills/gait-robot-interactive-simulator/scripts/actuator_pendulum_bench_sim.py), [`algorithm_simulation_lab.py`](../skills/gait-robot-interactive-simulator/scripts/algorithm_simulation_lab.py), [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py), [`biomechanical_gait_motion_engine.py`](../skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py), [`cad_3d_builds_engine.py`](../skills/gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py), [`engineering_twin_models.py`](../skills/gait-robot-interactive-simulator/scripts/engineering_twin_models.py), [`exoskeleton_3d_builds_studio.py`](../skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py), [`explainer_qa_and_quote_verifier.py`](../skills/gait-robot-interactive-simulator/scripts/explainer_qa_and_quote_verifier.py), [`ga_drawing_sheets_svg.py`](../skills/gait-robot-interactive-simulator/scripts/ga_drawing_sheets_svg.py), [`generate_3d_engineering_builds_studio.py`](../skills/gait-robot-interactive-simulator/scripts/generate_3d_engineering_builds_studio.py), [`generate_web_gait_simulator.py`](../skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py), [`mujoco_c99_closed_loop_hil.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_c99_closed_loop_hil.py), [`mujoco_gait_sim.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py), [`opensource_cad_cae_web3d_builder.py`](../skills/gait-robot-interactive-simulator/scripts/opensource_cad_cae_web3d_builder.py), [`render_100kg_torque_envelope_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_100kg_torque_envelope_stress_test.py), [`render_all_patient_before_after_mujoco.py`](../skills/gait-robot-interactive-simulator/scripts/render_all_patient_before_after_mujoco.py), [`render_hmi_3mode_control_mujoco.py`](../skills/gait-robot-interactive-simulator/scripts/render_hmi_3mode_control_mujoco.py), [`render_myosuite_7imu_spatial_estimation.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_7imu_spatial_estimation.py), [`render_myosuite_before_after_gif.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_before_after_gif.py), [`render_myosuite_cuff_slip_interlock.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_slip_interlock.py), [`render_myosuite_cuff_tightness_stress_test.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_tightness_stress_test.py), [`render_myosuite_disorders_suite.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_disorders_suite.py), [`render_myosuite_foot_sensor_failure_fallback.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_foot_sensor_failure_fallback.py), [`render_myosuite_hospital_rehab_assist.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_hospital_rehab_assist.py), [`render_myosuite_incomplete_sci_aan.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_incomplete_sci_aan.py), [`render_myosuite_natural_gait_biomechanics.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_natural_gait_biomechanics.py), [`render_myosuite_paralytic_shoe_contact.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_paralytic_shoe_contact.py), [`sensor_mcu_ingestion_hil.py`](../skills/gait-robot-interactive-simulator/scripts/sensor_mcu_ingestion_hil.py), [`subsystem_cutaway_explainer.py`](../skills/gait-robot-interactive-simulator/scripts/subsystem_cutaway_explainer.py), [`unified_telemetry_control_room.py`](../skills/gait-robot-interactive-simulator/scripts/unified_telemetry_control_room.py)
- **`gait-robot-medical-certification`** (5): [`clinical_outcome_analyzer.py`](../skills/gait-robot-medical-certification/scripts/clinical_outcome_analyzer.py), [`medical_cert_gap_auditor.py`](../skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py), [`regulatory_pathway_planner.py`](../skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py), [`safety_standards_compliance_verifier.py`](../skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py), [`vv_fmea_checker.py`](../skills/gait-robot-medical-certification/scripts/vv_fmea_checker.py)
- **`gait-robot-iec62304-sw-lifecycle-cm`** (2): [`iec62304_cm_compliance_auditor.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py), [`iec62304_sw_cm_generator.py`](../skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py)
- **`gait-robot-master-orchestrator`** (5): [`agentic_closed_loop_debug_harness.py`](../skills/gait-robot-master-orchestrator/scripts/agentic_closed_loop_debug_harness.py), [`master_robot_orchestrator.py`](../skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py), [`reliability_and_hil_trust_auditor.py`](../skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py), [`shift_left_contract_gate.py`](../skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py), [`verify_all_skills_reliability.py`](../skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py)
- **`gait-robot-adversarial-design-critic`** (1): [`adversarial_design_critic.py`](../skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py)
