<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>병원용 재활치료 로봇 및 일상 보행보조용 초경량 로봇(&lt; 3 kg)을 위한 20종 풀스택 에이전트 스킬 플러그인 스위트</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.39.0-06B6D4?style=flat-square" alt="Version v1.39.0" />
  <img src="https://img.shields.io/badge/skills-20%20Full--Stack-0EA5E9?style=flat-square" alt="20 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-232%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="232 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">스킬 명세서</a> ·
  <a href="./docs/README.md">딥리서치 문서</a> ·
  <a href="./CHANGELOG.md">변경 이력</a> ·
  <a href="./CONTRIBUTING.md">기여 가이드</a>
</p>

---

> **Google Antigravity**, **Claude Code**, **OpenAI Codex**에서 바로 활용할 수 있는 독립형 크로스 에이전트 플러그인 리포지토리입니다. **인식·능동 제어 알고리즘, C++20/C99 코드생성, ROS 2 `ros2_control`**부터 **기구/Blender CAD·URDF/MJCF**, **FOC 펌웨어·모듈형 PCB/모터드라이버(IPC-2221/KiCad/Ngspice)·시스템 전장부(배터리/하네스/커넥터/E-Stop)**, **초경량 일상 착용 UX**, **HIL/규제/임상 MCID 검증**까지 풀스택으로 다룹니다.

---

## 실시간 임상 3D 시뮬레이션 쇼케이스

<p align="center">
  <img src="assets/system_master_blueprint.png" alt="보행재활 외골격 전체 시스템 마스터 설계도 (17 PCBs, 12-DOF, 이중 전원, 15x IMU, BLE 6.0/6.2, 16x TC2030 포고핀, 794 PDN 커패시터)" width="880" />
</p>
<p align="center">
  <sub><strong>전체 시스템 마스터 설계도</strong>: <code>100–240 VAC 2×MOPP</code> + <code>48 V 15S4P LiFePO4</code> 이중 전원 · <strong>BLE 6.0/6.2 (<code>nRF54L15</code> / <code>ESP32-C5</code>)</strong> 스마트폰 앱 방화벽 · <code>PelvicHub-8L</code> + <code>12× JointRing-6L</code> + <code>2× FootGRF-4L</code> + <code>2× CrutchUI-2L</code> · <strong><code>15× ICM-42688-P</code> IMU</strong> · <strong><code>16× TC2030</code> SWD 포고핀</strong> · <strong><code>794</code>개 다중 대역 PDN 커패시터</strong>(<code>Z_pdn &lt; 99 mΩ</code>) · 이중화 NC STO.</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_clinical_rehab.gif" alt="102 kg 착용형 12-DOF 임상 보행재활 외골격 + 좌우 물리치료사 보조 동행 3D 시뮬레이션" width="860" />
</p>
<p align="center">
  <sub><strong>본 스킬 스위트로 이렇게 실제 제품급 3D 임상 시뮬레이션까지 구축할 수 있습니다</strong>: Blender PBR 착용형 외골격 + <strong>좌·우 물리치료사 보조 동행</strong> + 전체 임상 워크플로우(<strong>앉아서 착용 → 일어서기 → 스쿼트 근력훈련 → 앉기 → 4대 보행장애 맞춤 보행훈련</strong>) + 실시간 3D 궤적 트레일·관절각/GRF 그래프.</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="실제 OpenCASCADE B-Rep ASM-200A 중공축 QDD 액추에이터(102 솔리드), 크로스롤러 베어링, 유성기어 & FOC 드라이버" width="840" />
</p>
<p align="center">
  <sub><strong>실제 B-Rep 중공축 QDD 액추에이터 (<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR)</strong>: <strong>유효 솔리드 <code>102</code>개</strong>(냉각핀 <code>24</code> · <code>RB9016</code> ±45° 크로스롤러 · <code>Z=54/30/12</code> 유성기어 · <code>PCD52</code> <code>M5</code> 플랜지+<code>Ø4</code> 다웰 · <code>2× Ti-6Al-4V</code> ROM 스톱 · <code>24 V</code> 브레이크 · <code>JointRing-6L</code> · PC/ABS 쉘+EPDM O-링) + <strong>40 kHz SVPWM</strong> · <strong>Faraday 스너버</strong>(<code>65.0 V &lt; 85 V</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_circuit_pcb_artwork.gif" alt="17-PCB GaitExo-17PCB-Suite-v5 (8L/6L/4L/2L) A3 회로도 · 옥틸리니어 A* 제로-쇼트 PCB · Blender 3D 렌더" width="840" />
</p>
<p align="center">
  <sub><strong>17-PCB 임상 보행외골격 풀스택 EDA 스위트 (<code>full_eda_board_generator.py</code> + <code>octilinear_astar_router.py</code>)</strong>: 화이트 <strong>A3 회로도 3장</strong> · <strong><code>15× ICM-42688-P</code></strong> · <strong><code>16× TC2030</code> SWD 포고핀</strong> · <strong>BLE 6.0/6.2 <code>nRF54L15</code> (<code>ESP32-C5</code> 옵션)</strong> · <strong><code>155/818</code>개 PDN 커패시터</strong> · <strong><code>1,671</code> A* 배선 · <code>1,221</code> 비아 · <code>22</code> 구리 푸어</strong> (<code>Same-Layer Shorts 0 · DRC 0 · Unrouted 0</code>).</sub>
</p>

<p align="center">
  <img src="assets/pcb_layer_by_layer_breakdown.png" alt="전 4종 보드 20-레이어 구리 아트워크 상세 분해도 (PelvicHub-8L · JointRing-6L · FootGRF-4L · CrutchUI-2L)" width="880" />
</p>
<p align="center">
  <sub><strong>전 4종 보드 20-레이어 구리 아트워크 분해도 (안티패드·4-스포크 서멀 릴리프 반영)</strong>: <strong><code>PelvicHub-8L</code>(8층)</strong> · <strong><code>JointRing-6L</code>(6층, 인라인 션트·<code>SMDJ58CA</code>·듀얼 NTC·<code>THVD1450</code> RS-422)</strong> · <strong><code>FootGRF-4L</code>(4층)</strong> · <strong><code>CrutchUI-2L</code>(2층)</strong> — <code>Same-Layer Shorts 0 · DRC 0</code>.</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="개별 회로 기판 클로즈업 투어: PelvicHub-8L · JointRing-6L · FootGRF-4L · CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>보드별 단독 클로즈업 투어 (KiCad 9 스타일 2D 패드·푸어·드릴 + 솔로 Blender 3D)</strong>: <code>PelvicHub-8L</code>(<code>799</code> 배선, <code>72</code> caps, <code>2× TC2030</code>) · <code>JointRing-6L</code>(<code>942</code> 배선, <code>56</code> caps, <code>Ø26 mm</code> 중공홀) · <code>FootGRF-4L</code>(<code>208</code> 배선, <code>20</code> caps) · <code>CrutchUI-2L</code>(<code>63</code> 배선, <code>5</code> caps).</sub>
</p>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="하드웨어 프레임 형상 및 4대 조절부 CAD 정투상 도면 플레이트 (5종 무간섭 B-Rep STEP)" width="880" />
</p>
<p align="center">
  <sub><strong>하드웨어 프레임 형상 &amp; 4대 조절부 CAD 정투상 도면 (<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>)</strong>: 실제 OpenCASCADE <code>.STEP</code> 5종(<code>ASM-100/200A/300/400/500</code> · <strong><code>328</code> 솔리드 · <code>2,897</code> 면 · 전수 간섭 <code>0</code>쌍</strong>) 직접 투상 — 골반 <code>310–430</code> · 허벅지 <code>360–480</code> · 종아리 <code>340–460</code> · 신발 <code>220–300</code> / 발목 높이 <code>65–95</code> / 발볼 <code>85–112 mm</code> · <code>1,981</code> 파츠 eBOM.</sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="실제 B-Rep 기반 골반·허벅지/종아리·관절 PCD52·신발/발목 4막 매크로 조절부 디테일 GIF" width="840" />
</p>
<p align="center">
  <sub><strong>4막 매크로 길이·폭·높이 조절부 디테일 (실제 무간섭 B-Rep STL · Blender 5.3.1 PBR)</strong>: ① <code>ASM-100</code> 골반 듀얼 레일(<code>310↔430 mm</code>, <code>5 mm</code> 래크) · ② <code>ASM-300</code> 허벅지 <code>Ø6 17-4PH</code> 핀·<code>G10/GFRP</code> 절연 슬리브 · ③ <code>ASM-300↔200A</code> <code>PCD 52</code> 체결+커프/<code>Boa®</code> · ④ <code>ASM-500</code> 신발 전족 슬라이드(<code>220↔300 mm</code>, <code>GRF</code> 추적)+티타늄 발목 스터럽(<code>65↔95 mm</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="실제 OpenCASCADE B-Rep 1,981파츠 착용형 외골격 길이조절 & ASM-100 골반 IP54 분해조립 뷰" width="840" />
</p>
<p align="center">
  <sub><strong>실제 B-Rep 착용형 외골격 &amp; 1,981파츠 마스터 eBOM (<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>)</strong>: <strong><code>7</code>개 모듈 · <code>157</code> 고유 품번 · 총 <code>1,981</code>개 파츠 (ISO 체결품·리테이닝 <code>1,004</code>개) · <code>26.41 kg</code></strong> · <strong><code>155–195 cm</code> 3축 길이조절 스윕</strong> + <code>ASM-100</code> 사출 <code>UL 94 V-0 PC/ABS</code> IP54 골반 분해조립(<code>MGN12H</code> 레일 · <code>48 V</code> 카세트 · BLE 6.0 RF 윈도우 · EPDM O-링 · 황동 인서트 · <code>G10/GFRP</code> 갈바닉 절연).</sub>
</p>

<p align="center">
  <img src="assets/demo_hardware_enclosure_cad.gif" alt="Blender PBR 3D 기구·IP54 엔클로저 분해/조립 DFA CAD" width="840" />
</p>
<p align="center">
  <sub><strong>3D 하드웨어 &amp; IP54 엔클로저 설계 (Blender PBR 분해·조립 DFA)</strong>: CNC <code>Al 7075-T651</code> + PC/ABS 관절 링형 드라이버 하우징(<code>Ø90×23.6 mm</code>, <code>85.6 g</code>, <code>73 s</code> DFA) 및 사출 <code>UL 94 V-0 PC/ABS</code> 골반 15S4P 백플레인 베이(<code>147×112×33.5 mm</code>, <code>165.8 g</code>, <code>11/11 DFM/DFA PASS</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_vision_rgbd_stairs.gif" alt="온보드 RGB-D 카메라 및 계단 깊이 실시간 인식" width="520" />
</p>
<p align="center">
  <sub><strong>온보드 RGB-D 카메라 &amp; 계단 깊이 실시간 인식</strong>: 3인칭 + <code>ego_rgbd_cam</code> RGB + 깊이맵 — <code>stair_ascent (94%)</code>, <code>단높이 0.17 m</code>, <code>거리 0.89 m</code></sub>
</p>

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

## 포함 스킬 (20종 풀스택 모듈)

> 모든 스킬의 입출력 규약, CLI 옵션, 안전 불변 조건, 스킬 간 데이터 흐름은 **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)** 공식 명세서에 정리되어 있습니다.

| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 센서 융합(**IMU `R_sb`/충격 Madgwick/ZUPT** C++20/C99), **발목·발 접지 3중 융합**, 3D-LIPM/ICP/ZMP-MPC, AAN+HOCBF, 12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2자유도 라그랑지안 CTC, 투명 모드, 속도형 **DOB**·**ADRC/ESO**, **HZD 베지어**, 무동적할당 **C++20/C99 코드생성** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`** (`SystemInterface`, `ControllerInterface`), `pluginlib`, Xacro, TF2, 검증기 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/하모닉 사이징, **3축 길이조절 기구 &amp; 사출 IP54 외장 쉘 CAD**, **PCB 맞춤 케이스·공장 DFM/DFA**(`.STEP`/`.scad`/`bpy`/SOP), Blender CAD, URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC, **C99 SVPWM/STO**, **전용 IC/MCU/CPU 선정(`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`) & 플래싱 가이드** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | **17-PCB(`8L/6L/4L/2L`)**, **실제 핀별 넷리스트 & 멀티레이어 A\* 라우터 (`2,372 segs / 1,088 vias`, 7대 실측 DRC `0` / 쇼트 `0` / 미연결 `0`)**, 실제 KiCad 9/10 패드·넷·`lib_symbols` + **Specctra `.dsn`**, **Kelvin(`trykelvin.app`) / OpenPE / Backplane Works**, Cauer 발열 | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, **100 kg+ 코디자이너**, **케이블 `I²t` 화재/프리차지/압착 검증기**, AWG(`≤ 2.5%`), 키드 커넥터, E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 일상 고관절/소프트 엑소슈트, `< 50 dBA` UX, 보우덴 Capstan, 최소 센서 5모드 분류기, BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL 다이나모미터 벤치·고장 주입, ISO 14971 FMEA, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera MCID 분석 | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | 오프라인 **HTML5 Canvas** 60 FPS 보행·ZMP·HOCBF·E-Stop 시뮬레이터 + **MuJoCo 3D**/stdlib 4대 시나리오 검증기 | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | 안전한 3계층 **Edge AI/RL** 예산 + 제한된 **LLM/VLM** 음성 JSON 도구 가드레일 + 근거 기반 SOAP 임상 리포트 | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | 로봇 장착 **RGB-D/스테레오/ToF 카메라** FOV·프라이버시 설계, 깊이 기반 **계단/경사/장애물** 인식, 히스테리시스·IMU/FSR 폴백 | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | **Sim-to-Real 강화학습**, pHRI/액추에이터/지형 **Domain Randomization**, Layer-0 **HOCBF·NaN/워치독 실드**, Zero-heap **C++20/C99 MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **식약처 MFDS / FDA 510(k) `PHL` / EU MDR** 인증 경로 + **16게이트 설계 갭 감사기** (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** 피로·갈바닉 검증기 + **eGaN vs Si**, 중공축 패키징 + **MISUMI Korea · Mouser KR · 디바이스마트 · 엘레파츠 부품 검색 & 6파일 PCB/HW BOM CSV 내보내기** | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 16 | **`gait-robot-wireless-ble-mobile-control`** | **BLE 6.0/6.1/6.2 &amp; Wi-Fi 6 (`nRF54L15` / `ESP32-C5`, 구형 `nRF5340/nRF52840/ESP32-S3/C6` 옵션)**, `2.44 GHz` `50 Ω` RF 레이아웃·링크버짓, KiCad 회로도·GATT·**무동적할당 C99 안전 브리지** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 17 | **`gait-robot-opensource-cad-cae-web3d`** | **12대 오픈소스 CAD/CAE/Web3D**(`SolidCraft`·`FreeCAD`·`CadQuery`·`build123d`·`OpenSCAD`·`Pyleecan`·`Elmer`·`CalculiX`·`Three.js`·`glTF Transform`·`meshoptimizer`·`Model Viewer`) + 축경 변경 간섭 전파 테스트 | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 18 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` 크로스롤러 베어링(`ISO 281/76` `2M/dp`)**, 커스텀 모터 제작·**분해 SVG/SOP 도면**, 시중 모터(`AK80-9`·`RI70/80`·`Maxon`·`TQ ILM`·`Kollmorgen`) & **8게이트 드라이버 호환성** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 19 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13-패널 3D 디지털 트윈 + 서브시스템 컷어웨이 해설서** (`36` 워터타이트 부품·`GA-01`/`GA-02` SVG·12 물리·`.3MF/.STL/.STEP/.GLB` 12파일·**6대 `subject.json` 컷어웨이·원문 인용 대조·4상태 시각 QA**) | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **ESP32 & Nordic nRF 펌웨어 소프트웨어 개발** (`nRF54L15/5340/52840` Zephyr/NCS + MCUboot A/B · `ESP32-C5/C6/S3` ESP-IDF v5.x + NimBLE · 듀얼뱅크 OTA/RAM/BLE 예산 · Zero-heap C99 `CRC-16`/OTA 게이트 · **Flutter BLE SDK**) | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |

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
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **20종 스킬 공식 명세서(`v1.39.0`)** — 전역 불변 규칙, 입출력 규약, CLI, 검증 게이트 |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI(Miller 2016), 뇌졸중(Mehrholz 2020), 파킨슨 FOG(Kim 2024 *Nature Medicine*), 뇌성마비(Lerner 2017), Perera(2006) MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins(2015), Browning(2007), **Mooney(2014) AF**, **Yandell(2017)** 인터페이스 손실, Luo(2024)까지 대사 절감 계보 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | 공극 반경 스케일링, QDD/SEA 물리, **Näf(2019)** 정렬 오차 분류체계, Atalante·WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**, **Ames(2019) CBF**, **EES/BSI**(Wagner 2018; Lorach 2023), Sim-to-Real RL & AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14대 오픈소스 스택**: SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD, Pyleecan/Elmer/CalculiX, Three.js/glTF/meshopt/Model Viewer, **OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **전동기 & 드라이버 심화 물리**: Seok(2015), Yu(2020 `36s42p`), 맥스웰 전단, **Bertotti(1988)**, NdFeB 감자, **Kolar & Round(2006)**, **Harnefors & Nee(1998)**, Si vs eGaN·밀러 `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16대 오픈소스 휴머노이드 RL · Sim2Real · VLA 저장소**: `IsaacLab`, `mujoco_playground`, `mujoco_menagerie`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2` (Legacy Isaac Gym 경고 + HOCBF 안전 매핑) |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com 실전 PCB 팁 15선 · Gemini 회로/PCB 워크플로우 · PrimePCB(`17.2%`/`44.1%`/`74.7%`) · 2026 GitHub AI-PCB 스킬/MCP 생태계** |
| [09-wearable-gait-robot-ble-gatt-specification.md](./docs/09-wearable-gait-robot-ble-gatt-specification.md) | **웨어러블 보행로봇 BLE GATT 명세서 & `56` UUID 레지스트리** (`7a40xxxx-...`, `31 B` adv, 폴트 비트마스크, C99/Dart/Swift/Kotlin 생성) |
| [10-joint-to-central-sensor-bus-architecture.md](./docs/10-joint-to-central-sensor-bus-architecture.md) | **관절↔중앙 보드 2계층 센서 버스 & 거리·`I2C ≤ 400 pF` 린터 명세** (`CAN-FD`/`EtherCAT`/`RS-422`/`SPI`/`UART`, `CRC-16` `16B/24B/20B` & ROS 2 코덱) |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./docs/11-interactive-cutaway-explainers-and-visual-qa.md) | **서브시스템 컷어웨이 해설서 · 4상태 시각 QA · 원문 인용 검증** (`boraiks/illustrate` MIT 패턴, 6대 서브시스템, 동반 스킬 가이드) |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 18종 스킬 + Antigravity 공식 Robotics/CAD/Blender 플러그인 7단계 Co-Design 가이드 |

---

## 설치 방법 (Claude Code · OpenAI Codex · Google Antigravity)

3개 에이전트 모두에서 **18종 스킬 전체를 플러그인으로 한 번에 설치**할 수 있습니다.

### 1. Claude Code

**마켓플레이스 설치 (권장 — Claude Code 대화창에서 입력):**
```text
/plugin marketplace add JAICHANGPARK/gait-robotics-skills
/plugin install gait-robotics-skills@gait-robotics-skills
```

**또는 터미널 CLI로 설치:**
```bash
claude plugin marketplace add JAICHANGPARK/gait-robotics-skills
claude plugin install gait-robotics-skills@gait-robotics-skills
```

**전역 설치 없이 로컬/개발 모드로 실행:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
claude --plugin-dir ./gait-robotics-skills
```

설치 확인은 `/plugin`으로 하며, 스킬 직접 호출은 `/gait-robotics-skills:<스킬명>` 형식을 사용합니다.

### 2. OpenAI Codex

**Skills CLI 설치 (가장 빠른 원라이너):**
```bash
npx skills add JAICHANGPARK/gait-robotics-skills
```

**로컬/리포지토리 플러그인 마켓플레이스 (`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
cd gait-robotics-skills && codex
# /plugins 메뉴에서 "Gait Robotics Full-Stack Suite" 선택
# (또는 클론 경로를 ~/.agents/plugins/marketplace.json에 등록)
```

**수동 스킬 폴더 연결 (프로젝트 또는 전역):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
# 프로젝트 단위
mkdir -p .agents/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* .agents/skills/
# 전역(사용자 단위)
mkdir -p ~/.codex/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* ~/.codex/skills/
```

### 3. Google Antigravity

**워크스페이스 플러그인 설치 (권장):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git .agents/plugins/gait-robotics-skills
```

**전역 플러그인 설치 (macOS / Linux):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git ~/.gemini/config/plugins/gait-robotics-skills
```

**전역 플러그인 설치 (Windows PowerShell):**
```powershell
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git "$env:USERPROFILE\.gemini\config\plugins\gait-robotics-skills"
```

설치 후 Antigravity **Customizations → Plugins**에서 **Gait Robotics Full-Stack Suite**를 활성화하세요(새로 클론한 폴더가 보이지 않으면 새로고침/재시작).

### 4. 개별 스킬만 설치

`skills/<스킬명>` 폴더만 복사하거나 심볼릭 링크로 연결하면 됩니다:
- `.agents/skills/` (워크스페이스 공용)
- `~/.claude/skills/` (Claude Code)
- `~/.codex/skills/` (OpenAI Codex)
- `~/.gemini/config/skills/` (Google Antigravity)

---

## 사용법 (프롬프트 & 스킬 호출 가이드)

### 스킬 활성화 방식
- **자연어 자동 호출 (공통):** 환자 체격·보행장애·모터/PCB·케이스·인증 등 원하는 작업을 자연어로 요청하면 에이전트가 알맞은 스킬을 자동으로 선택해 계산기·코드 생성기를 실행합니다.
- **명시적 스킬 지정 호출:**
  - **Claude Code:** `/gait-robotics-skills:<스킬명>` (예: `/gait-robotics-skills:gait-robotics-algorithms`)
  - **OpenAI Codex:** `$<스킬명>` (예: `$gait-robot-pcb-hardware-design`)
  - **Google Antigravity:** 대화 중 스킬명을 직접 언급하거나 `plugin.json` 추천 프롬프트 사용

### 바로 복사해 쓰는 실전 프롬프트 7선

1. **성인 100 kg 완전마비(SCI) 풀스택 통합 설계**
   > "체중 100 kg, 신장 1.78 m 성인(골반폭 0.37 m, 허벅지 0.44 m, 종아리 0.43 m, 발 길이 0.28 m)용 전신 12-DOF 완전마비 보행재활 로봇을 설계해줘. C++20/C99/ROS 2 보행 제어 번들, 동일 치수 URDF/MJCF, 15S 배터리·AWG 하네스 설계와 4대 시나리오 시뮬레이션 검증까지 한 번에 뽑아줘."
2. **모터-드라이버 매칭, `.kicad_sch` 회로도 & FOC 펌웨어**
   > "48 V / 피크 60 A QDD BLDC 구동기(상 인덕턴스 45 µH)에 맞는 모터드라이버를 매칭하고, 7블록 `.kicad_sch` 회로도·BOM·전용 IC/MCU 추천(`DRV8353RS`/`LMG1210`, `STM32G474`/`C2000`)과 펌웨어 플래싱/브링업 절차, 무동적할당 C99 FOC/SVPWM/STO 코드까지 생성해줘."
3. **PCB 맞춤 케이스 CAD & 공장 조립(DFM/DFA)**
   > "96×96 mm 관절 드라이버 PCB와 딱 맞물리는 IP54 알루미늄 CNC 케이스(`.STEP`, `.scad`, Blender 스크립트)를 생성해줘. O-링 그루브, 서멀 패드 압착률, 포카요케 오삽 방지 핀, `+Z` 단방향 공장 조립과 `FACTORY_ASSEMBLY_SOP.md`까지 포함해줘."
4. **IMU 보정 & 발 접지 3중 융합 알고리즘**
   > "PCB 장착 오차 `R_sb` 자동 정렬, 충격 게이팅 Madgwick 자세 추정, 온라인 자이로 바이어스·ZUPT, 몸통 기울기 토크 보상, 발목/발 접지 3중 융합을 무동적할당 C++20/C99 헤더로 생성해줘."
5. **경량 소재 피로·GaN 소자·케이블 화재 안전 검증**
   > "CFRP T700, Al 7075-T6, Ti-6Al-4V의 `10^7` 사이클 Goodman 피로·갈바닉 부식 안전성을 비교하고, 중공축 내장용 eGaN vs Si MOSFET 선정 및 케이블 Onderdonk `I²t` 퓨즈·프리차지·압착 발열 화재 위험을 감사해줘."
6. **글로벌 의료기기 인증 경로 & 16게이트 갭 감사**
   > "식약처(MFDS), FDA 510(k)(`PHL`), EU MDR 및 IEC 80601-2-78 기준 인증 로드맵을 정리하고, 내 로봇 설계 config와 BOM을 기준으로 16게이트 설계 갭 감사를 수행해서 보완할 항목을 우선순위별로 알려줘."
7. **최신 BLE 6.0/6.2 무선 회로(`nRF54L15`/`ESP32-C5`) & 안전한 스마트폰 앱 제어**
   > "알루미늄 하우징 12-DOF 외골격용 최신 Bluetooth 6.0/6.2 무선 칩(`nRF54L15 NORA-B206-10B` 기본 vs 듀얼밴드 Wi-Fi 6 `ESP32-C5` 옵션)을 선정하고, TX 버스트 레귤레이터/브라운아웃 및 외장 U.FL 안테나 `2.44 GHz` 링크 마진을 검증해서 KiCad 9 회로도·BOM·BLE GATT 프로파일·무동적할당 C99 `CRC-16` 안전 브리지까지 생성해줘."
8. **오픈소스 CAD/CAE/Web3D 모터 어셈블리 & 축 지름 간섭 전파 테스트**
   > "CadQuery/build123d/FreeCAD/OpenSCAD로 편집 가능한 중공축 모터 어셈블리를 부품명 분리·가정 라벨링해서 만들어주고, 축 지름 `+4 mm` 변경 간섭 전파 테스트, Pyleecan/CalculiX CAE 스타터, `gltf-transform`+`meshoptimizer` 최적화 스크립트, 시각 효과와 시뮬레이션을 분리한 Three.js + `<model-viewer>` 뷰어까지 9파일 번들로 뽑아줘."
9. **관절 베어링 수명(`ISO 281`), 모터 제작/조립도 & 시중 모터·드라이버 호환성**
   > "전복 모멘트 `120 Nm` 조건에서 `THK RU66` 크로스롤러와 `6806-2RS` 볼 베어링 수명/안전계수를 비교하고, 중공축 시중 모터(`CubeMars RI80`, `TQ ILM 70x18`, `Kollmorgen TBM2G`) 추천 및 `Elmo`·`EPOS4`·`ODrive Pro`·커스텀 `STM32G474+DRV8353` 8게이트 호환성 검증, 모터 분해·조립 SVG 도면과 SOP까지 뽑아줘."
10. **국내/글로벌 부품 검색 & PCB/기구 BOM 내보내기 (`MISUMI Korea` · `Mouser KR` · `디바이스마트` · `엘레파츠`)**
    > "완전마비 12-DOF 로봇용 하드웨어·전자부품을 미스미코리아(`kr.misumi-ec.com`), 마우저코리아, 디바이스마트, 엘레파츠에서 검색 URL로 조회(스크래핑 없음)하고, 임상 CoC 필수 부품을 표시해서 Mouser·국내 시제품·JLCPCB SMT·MISUMI 기구 BOM CSV 6파일 패키지로 뽑아줘."

---

## 전체 테스트 실행

```bash
# 18종 스킬 단위 테스트 일괄 실행 (181개 테스트)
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
├── plugin.json                        # Antigravity 네이티브 매니페스트 (v1.39.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code 플러그인 매니페스트
│   └── marketplace.json               # Claude Code 마켓플레이스 카탈로그
├── .codex-plugin/plugin.json          # OpenAI Codex 플러그인 매니페스트
├── .agents/plugins/marketplace.json   # OpenAI Codex 마켓플레이스 카탈로그
├── .github/workflows/ci.yml           # 자동 CI (Python 3.12 + Bun)
├── assets/logo.svg                    # 벡터 플러그인 로고
├── rules/AGENTS.md                    # 공통 SI·REP-103·하드웨어/제어 안전 규칙
├── docs/                              # 딥리서치 논문 정리 + SKILLS-SPECIFICATION.md
├── skills/                            # 독립형 18종 풀스택 스킬
├── CHANGELOG.md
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
