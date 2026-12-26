<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>병원용 재활치료 로봇 및 일상 보행보조용 초경량 로봇(&lt; 3 kg)을 위한 15종 풀스택 에이전트 스킬 플러그인 스위트</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.22.0-06B6D4?style=flat-square" alt="Version v1.22.0" />
  <img src="https://img.shields.io/badge/skills-15%20Full--Stack-0EA5E9?style=flat-square" alt="15 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-137%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="137 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">스킬 명세서</a> ·
  <a href="./docs/README.md">딥리서치 문서</a> ·
  <a href="./CONTRIBUTING.md">기여 가이드</a>
</p>

---

> **Google Antigravity**, **Claude Code**, **OpenAI Codex**에서 바로 활용할 수 있는 독립형 크로스 에이전트 플러그인 리포지토리입니다. **인식·능동 제어 알고리즘, C++20/C99 코드생성, ROS 2 `ros2_control`**부터 **기구/Blender CAD·URDF/MJCF**, **FOC 펌웨어·모듈형 PCB/모터드라이버(IPC-2221/KiCad/Ngspice)·시스템 전장부(배터리/하네스/커넥터/E-Stop)**, **초경량 일상 착용 UX**, **HIL/규제/임상 MCID 검증**까지 풀스택으로 다룹니다.

---

## 실시간 MuJoCo 3D & 온보드 RGB-D 비전 시뮬레이션

<table>
  <tr>
    <th align="center">100 kg 완전마비(SCI) 12-DOF 물리 시뮬레이션 (DOB + HOCBF + E-Stop)</th>
    <th align="center">온보드 RGB-D 카메라 &amp; 계단 깊이 실시간 인식</th>
  </tr>
  <tr>
    <td align="center"><img src="assets/demo_mujoco_3d_sim.gif" alt="100 kg SCI 12-DOF MuJoCo 3D Simulation" width="430" /></td>
    <td align="center"><img src="assets/demo_vision_rgbd_stairs.gif" alt="Live Onboard RGB-D Stair Detection" width="430" /></td>
  </tr>
  <tr>
    <td align="center"><sub>능동 무릎 굴곡 · <code>+80 N</code> 전방 푸시 복원 · <code>&lt; 1 ms</code> 홀딩 브레이크 (<code>GRF 697.6 / 697.5 N</code>, <code>fell = false</code>)</sub></td>
    <td align="center"><sub>3인칭 + <code>ego_rgbd_cam</code> RGB + 깊이맵: <code>stair_ascent (94%)</code>, <code>단높이 0.17 m</code>, <code>거리 0.89 m</code></sub></td>
  </tr>
</table>

---

## 핵심 특징

- **완전마비(SCI) 12-DOF & 환자 맞춤 인체 치수** — X+Y 연성 3D-LIPM 균형, 해석적 2링크 IK/FK, 골반폭·몸통 높이·허벅지/종아리 길이·발목 높이·발 크기·체중 직접 지정.
- **안전한 3계층 AI / LLM 통합** — LLM을 1 kHz/원시 토크 루프에서 완전히 격리하고, Edge NPU/GPU/CPU 지연 예산, 5대 제한 JSON 음성 도구 스키마, 결정론적 변화폭/권한/프롬프트 인젝션 가드레일, 근거 기반 Perera MCID SOAP 임상 리포트 생성을 지원.
- **다지형 보행 알고리즘 자동 생성 (5모드)** — **평지 걷기(`level_walk`)·경사 오르기(`ramp_ascent`)·경사 내려가기(`ramp_descent`, 회생 제동)·계단 오르기(`stair_ascent`, `1.65×` 토크·확장 MTC ROM)·계단 내려가기(`stair_descent`, Anti-buckle 감쇠·회생)**용 C1 코사인 블렌딩 Python·무동적할당 **C++20**·**C99** 제어기 및 오프라인 HTML5 시뮬레이터 실시간 경사로/계단 시각화.
- **원클릭 정상 보행 교정 소프트웨어 생성기** — 6대 보행장애(`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`)용 전/후 비교 Python 시뮬레이터, 무동적할당 C++20 `ros2_control` 헤더, STM32 C99 헤더, 선택형 ROS 2 13파일 패키지, JSON 사양서를 한 번에 생성.
- **초경량 일상 보행보조기(`< 3 kg`)** — 보우덴 케이블 Capstan 마찰/연부조직 컴플라이언스, `< 50 dBA` 저소음, 30–60초 단독 착탈, 최소 센서 5모드 분류기, BLE/서명 OTA.
- **하드웨어 풀스택: PCB + 전장부 설계** — 4종 로봇 프로파일 모듈형 PCB 분할, 3상 MOSFET/게이트/켈빈 션트/DC-Link, IPC-2221 트레이스 폭(`1/2/3 oz`), BOM, KiCad DRC JSON, Ngspice `.cir`, `S×P` Li-ion/LiFePO4 배터리(`IEC 62133-2`), AWG 왕복 전압강하(`≤ 2.5–3%`), 관절 배선(`≥ 8× OD`), 키드 커넥터, 이중화 NC E-Stop/STO 및 Mermaid 단일선도.
- **실전 3D 물리엔진(MuJoCo + Gazebo Sim)** — `human_torso`·연부조직 **pHRI** 커프 컴플라이언스·양발 8점 **GRF** `<touch>`/IMU 센서·`flat`/`slope`/`uneven` 지형이 포함된 MJCF, 실제 `mj_contactForce`·`xfrc_applied` 외란·낙상 판정(`uv run --with mujoco` 검증 완료), 그리고 `worlds/gait_lab.sdf`·`launch/gazebo_sim.launch.py`(`gz_ros2_control`)를 포함한 15파일 ROS 2 패키지.
- **외부 의존성 0개** — 모든 Python 스크립트는 **표준 라이브러리만** 사용합니다(`bpy`는 Blender/MCP 실행 시에만, `mujoco`는 선택 사항). TypeScript 브리지는 **Bun 내장 기능만** 사용합니다.

---

## 풀스택 아키텍처

```mermaid
flowchart LR
  A["제어·인식 (DOB/ESO/HZD/HOCBF)"] --> B["ROS 2 Jazzy/Humble (ros2_control 1 kHz)"]
  A --> C["기구·Blender CAD (URDF / MJCF)"]
  C --> B
  C --> D["전장·FOC 펌웨어 (CAN-FD / EtherCAT)"]
  D --> E["모듈형 PCB·모터드라이버 (KiCad / Ngspice)"]
  E --> F["시스템 전장부·하네스 (배터리 / AWG / E-Stop)"]
  B --> S["인터랙티브 웹 & MuJoCo 3D 시뮬레이터"]
  C --> S
  L["Edge AI & LLM 코파일럿 (3계층 가드레일)"] --> A
  L --> G
  S --> G["V&V·FMEA·임상 (HIL / IEC / ISO / MCID)"]
  F --> G
```

---

## 포함 스킬 (15종 풀스택 모듈)

> 모든 스킬의 입출력 규약, CLI 옵션, 안전 불변 조건, 스킬 간 데이터 흐름은 **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)** 공식 명세서에 정리되어 있습니다.

| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 센서 융합(**IMU `R_sb`/충격 Madgwick/ZUPT** C++20/C99), **발목·발 접지 3중 융합**, 3D-LIPM/ICP/ZMP-MPC, AAN+HOCBF, 12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2자유도 라그랑지안 CTC, 투명 모드, 속도형 **DOB**·**ADRC/ESO**, **HZD 베지어**, 무동적할당 **C++20/C99 코드생성** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`** (`SystemInterface`, `ControllerInterface`), `pluginlib`, Xacro, TF2, 검증기 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/하모닉 사이징, **PCB 맞춤 케이스 CAD·공장 DFM/DFA**(`.STEP`/`.scad`/`bpy`/SOP), Blender CAD, URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC, **C99 SVPWM/STO**, **전용 IC/MCU/CPU 선정(`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`) & 플래싱 가이드** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | 모듈형 PCB(A–E), **모터-드라이버 매칭 & 7블록 `.kicad_sch`**, **Cauer RC 발열**, **AI 아트워크**(`atopile`/KiCad 9/FreeRouting) | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, **100 kg+ 코디자이너**, **케이블 `I²t` 화재/프리차지/압착 검증기**, AWG(`≤ 2.5%`), 키드 커넥터, E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 일상 고관절/소프트 엑소슈트, `< 50 dBA` UX, 보우덴 Capstan, 최소 센서 5모드 분류기, BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL 다이나모미터 벤치·고장 주입, ISO 14971 FMEA, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera MCID 분석 | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | 오프라인 **HTML5 Canvas** 60 FPS 보행·ZMP·HOCBF·E-Stop 시뮬레이터 + **MuJoCo 3D**/stdlib 4대 시나리오 검증기 | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | 안전한 3계층 **Edge AI/RL** 예산 + 제한된 **LLM/VLM** 음성 JSON 도구 가드레일 + 근거 기반 SOAP 임상 리포트 | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | 로봇 장착 **RGB-D/스테레오/ToF 카메라** FOV·프라이버시 설계, 깊이 기반 **계단/경사/장애물** 인식, 히스테리시스·IMU/FSR 폴백 | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | **Sim-to-Real 강화학습**, pHRI/액추에이터/지형 **Domain Randomization**, Layer-0 **HOCBF·NaN/워치독 실드**, Zero-heap **C++20/C99 MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **식약처 MFDS / FDA 510(k) `PHL` / EU MDR** 인증 경로 + **16게이트 설계 갭 감사기** (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** `10^7` 사이클 피로·갈바닉 검증기 + **eGaN vs Si MOSFET**, 중공축 내부배선 패키징·소싱 허브 | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |

---

## 빠른 시작 레시피

### 1. 환자 맞춤 전신 12-DOF 완전마비(SCI) 정상 보행 소프트웨어 번들 생성
```bash
python3 skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. 동일 치수 12-DOF URDF(`<ros2_control>`) & MuJoCo MJCF 내보내기
```bash
python3 skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. 모듈형 PCB·모터드라이버 BOM·KiCad DRC·Ngspice `.cir` 생성
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. 시스템 전장부: 배터리 팩·하네스 컷리스트·핀아웃표·Mermaid 단일선도 생성
```bash
python3 skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. 오프라인 인터랙티브 웹 시뮬레이터 & MuJoCo 3D 검증 실행
```bash
# 추가 설치·인터넷 없이 브라우저에서 바로 실행
python3 skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# 4대 시나리오 (flat_walk, push_perturbation, estop_fault, sensor_dropout) 자동 검증
python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## 딥리서치 지식 베이스 & 공식 명세서 (`docs/`)

| 문서 | 핵심 내용 |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **15종 스킬 공식 명세서(`v1.22.0`)** — 전역 불변 규칙, 입출력 규약, CLI, 검증 게이트 |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI(Miller 2016), 뇌졸중(Mehrholz 2020), 파킨슨 FOG(Kim 2024 *Nature Medicine*), 뇌성마비(Lerner 2017), Perera(2006) MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins(2015), Browning(2007), **Mooney(2014) AF**, **Yandell(2017)** 인터페이스 손실, Luo(2024)까지 대사 절감 계보 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | 공극 반경 스케일링, QDD/SEA 물리, **Näf(2019)** 정렬 오차 분류체계, Atalante·WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**, **Ames(2019) CBF**, **EES/BSI**(Wagner 2018; Lorach 2023), Sim-to-Real RL & AMP |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 15종 스킬 + Antigravity 공식 Robotics/CAD/Blender 플러그인 7단계 Co-Design 가이드 |

---

## 설치 방법 (선택 사항)

- **플러그인 번들 전체 설치 (권장):**
  - **Google Antigravity (워크스페이스):** `<project>/.agents/plugins/gait-robotics-skills`
  - **Google Antigravity (전역):** `~/.gemini/config/plugins/gait-robotics-skills`
  - **Claude Code / OpenAI Codex:** `.claude-plugin/plugin.json` 또는 `.codex-plugin/plugin.json` 참조
- **개별 스킬 설치:** `skills/` 아래 원하는 스킬 폴더를 `.agents/skills/`(또는 `~/.gemini/config/skills/`, `~/.claude/skills/`, `~/.codex/skills/`)에 복사/심볼릭 링크.

---

## 전체 테스트 실행

```bash
# 15종 스킬 단위 테스트 일괄 실행 (137개 테스트)
for d in skills/*/scripts; do
  python3 -m unittest discover -s "$d" -p "test_*.py" -v
done

# TypeScript 브리지 테스트 (6개 검증)
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## 리포지토리 구조

```text
gait-robotics-skills/
├── plugin.json                        # Antigravity 네이티브 매니페스트 (v1.22.0)
├── .claude-plugin/plugin.json         # Claude Code 매니페스트
├── .codex-plugin/plugin.json          # OpenAI Codex 매니페스트
├── .github/workflows/ci.yml           # 자동 CI (Python 3.12 + Bun)
├── assets/logo.svg                    # 벡터 플러그인 로고
├── rules/AGENTS.md                    # 공통 SI·REP-103·하드웨어/제어 안전 규칙
├── docs/                              # 딥리서치 논문 정리 + SKILLS-SPECIFICATION.md
├── skills/                            # 독립형 15종 풀스택 스킬
├── CONTRIBUTING.md
├── LICENSE                            # MIT
├── README.md
├── README.ko.md
├── README.ja.md
└── README.zh.md
```

---

## 기여하기

기여를 환영합니다! PR 전 [CONTRIBUTING.md](./CONTRIBUTING.md)를 확인해 주세요. 모든 스크립트는 Python 3 표준 라이브러리 전용 유지, SI 단위/REP-103 준수, 검증된 논문/표준만 인용해야 합니다.

## 의료·규제 안내

본 리포지토리의 모든 이론, 알고리즘, 회로/PCB/전장부 사양, 3D 모델, URDF/MJCF, FMEA 템플릿은 **교육·연구·시뮬레이션·초기 프로토타이핑 목적**입니다. 실제 인체 착용 및 상용화 전에는 전용 B-Rep CAD 공차/FEA, 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** 검증, IRB 임상시험 및 규제 당국(식약처/FDA/CE MDR) 인허가가 반드시 필요합니다.

## 라이선스

[MIT](./LICENSE)
