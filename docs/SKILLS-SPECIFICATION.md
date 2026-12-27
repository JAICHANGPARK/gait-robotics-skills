# Gait Robotics Full-Stack Suite — 스킬 명세서 (Skills Specification)

> **버전:** `v1.42.0` | **스킬 수:** 25종 풀스택 모듈 | **런타임:** Python 3 표준 라이브러리 전용 · Bun 내장 전용 (`bpy`/`mujoco`는 선택 사용) | **라이선스:** MIT

본 문서는 보행장애 환자(완전마비 SCI AIS A/B, 불완전마비 뇌졸중·AIS C/D·뇌성마비·파킨슨·노인 보행약화)용 **병원 재활치료 로봇** 및 **일상 보행보조용 초경량 로봇(`< 3 kg`)**을 소프트웨어·**임상 마스터 FSM/회전/후진/걸림·낙상 회복/클로누스 억제/발 끌림 방지/실시간 오도메트리**·ROS 2·기구/CAD·**ISO 128 기술 도면**·**ISO 13485 조립 작업표준서**·**베어링/모터 제작/시중 구동계 호환**·**오픈소스 CAD/CAE/Web 3D(12대 저장소)**·**구조 소재/피로/경량 소자**·전장/펌웨어·**통신 버스 SI**·모듈형 PCB(`8L/6L/4L/2L`, **OpenPE/Backplane Works**)·**발열/CFD 스트레스 시험**·**글로벌 EMC/KC 인증**·시스템 전장부·**무선 BLE/Wi-Fi 모바일 제어(`nRF`/`ESP32`)**·인터랙티브 웹/MuJoCo 시뮬레이션·안전한 3계층 AI/LLM·카메라/비전 인식·Sim-to-Real 강화학습·임상 검증·**글로벌 의료기기 인증 및 설계 갭 감사(MFDS/FDA 510(k) `PHL`/EU MDR)**까지 일관되게 개발하기 위한 **25종 에이전트 스킬 공식 명세서**입니다.

---

## 1. 명세 개요 및 전역 불변 규칙 (Global Invariants)

### 1.1 크로스 에이전트 매니페스트 및 마켓플레이스 카탈로그
| 에이전트 | 매니페스트 / 카탈로그 경로 | 버전 |
| :--- | :--- | :---: |
| Google Antigravity | [`plugin.json`](../plugin.json) | `1.42.0` |
| Claude Code (Plugin) | [`.claude-plugin/plugin.json`](../.claude-plugin/plugin.json) | `1.42.0` |
| Claude Code (Marketplace) | [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) | `1.42.0` |
| OpenAI Codex (Plugin) | [`.codex-plugin/plugin.json`](../.codex-plugin/plugin.json) | `1.42.0` |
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
| 피부 온도 & 소음 | 접촉부 **`T_skin ≤ 41°C`**, 일상 보행보조기 **`< 50 dBA`** 목표 |

---

## 2. 스킬 간 End-to-End 데이터 흐름 아키텍처

```mermaid
flowchart TD
  S1["1. gait-robotics-algorithms (인식 / 3D-LIPM / 12-DOF / 생성기)"]
  S2["2. gait-robot-active-control-software (CTC / DOB / ESO / HZD / C++20·C99)"]
  S3["3. gait-robot-ros2-integration (ROS 2 ros2_control / Xacro / Validator)"]
  S4["4. gait-robot-design-blender (구동기 사이징 / Blender CAD / URDF·MJCF)"]
  S5["5. gait-robot-electronics-firmware (FOC / CAN-FD·EtherCAT / 전력·열 예산)"]
  S6["6. gait-robot-pcb-hardware-design (모듈형 PCB / BOM / KiCad DRC / Ngspice .cir)"]
  S7["7. gait-robot-electrical-system-harness (배터리 / AWG 하네스 / 커넥터 / E-Stop / .mmd)"]
  S8["8. gait-robot-lightweight-daily-wearable (<3 kg / 보우덴 / 최소 센서 / BLE)"]
  S9["9. gait-robot-validation-regulatory (HIL / ISO 14971 FMEA / MCID 임상)"]
  S10["10. gait-robot-interactive-simulator (오프라인 웹 Canvas / MuJoCo 3D 검증)"]
  S11["11. gait-robot-ai-llm-integration (3계층 Edge AI / LLM 가드레일 / SOAP 리포트)"]
  S12["12. gait-robot-vision-perception (RGB-D/스테레오/ToF 카메라 / 계단·경사·장애물 인식)"]
  S13["13. gait-robot-rl-sim2real (Sim-to-Real RL / DR / HOCBF 실드 / C++20·C99 MLP)"]
  S14["14. gait-robot-medical-certification (MFDS / FDA 510(k) PHL / EU MDR & 16-게이트 갭 감사)"]
  S15["15. gait-robot-materials-and-components (CFRP/Ti/7075 피로·갈바닉·eGaN·중공축 패키징)"]

  S1 -->|"Rancho 기준곡선 / 환자 치수 / JSON"| S2
  S1 -->|"완전마비 12-DOF 토크·치수"| S4
  S2 -->|"Zero-Heap C++20 / C99 헤더"| S3
  S4 -->|"URDF / MJCF / 치수 / 질량"| S3
  S4 -->|"MJCF 3D 모델"| S10
  S4 -->|"모터 피크·RMS 토크 / 전류"| S5
  S5 -->|"FOC·버스·열/회생 예산"| S6
  S6 -->|"BOM / KiCad DRC / Ngspice .cir"| S7
  S1 -->|"경량 일상 요구사항"| S8
  S8 -->|"질량·보우덴 효율·센서 요구"| S4
  S3 -->|"1 kHz 제어 패키지"| S10
  S10 -->|"4대 시나리오 통과"| S9
  S11 -->|"가드레일 검증 지형/보조 힌트"| S1
  S9 -->|"검증된 임상 KPI JSON"| S11
  S7 -->|"배터리·하네스·E-Stop 사양"| S9
  S9 -->|"V&V/FMEA/MCID 결과"| S14
  S6 -->|"PCB/발열 리포트"| S14
  S7 -->|"배터리·BOM·E-Stop"| S14
  S12 -->|"비전 프라이버시/FOV"| S14
  S13 -->|"RL HOCBF 스트레스"| S14
  S15 -->|"소재/피로/eGaN/패키징 사양"| S4
  S15 -->|"MOSFET/AEC-Q100/소싱"| S6
  S15 -->|"피로/ISO 10993/UL 94 V-0"| S14
```

---

## 3. 25종 스킬 마스터 요약 매트릭스

| # | Skill ID | 담당 레이어 | 대상 질환 / 플랫폼 | 실행 스크립트 수 | 단위 테스트 수 |
| :-: | :--- | :--- | :--- | :-: | :-: |
| 1 | [`gait-robotics-algorithms`](../skills/gait-robotics-algorithms/SKILL.md) | 인식·**IMU/ZUPT**·**실시간 오도메트리(`docs/13`)**·**발 끌림 방지**·**마스터 FSM/회전/후진/걸림·낙상/클로누스(`docs/14`)**·균형·AAN·12-DOF | 6대 보행장애 × 5대 지형 | 13 (Py 12 + TS 1) | 70 Py + 6 TS |
| 2 | [`gait-robot-active-control-software`](../skills/gait-robot-active-control-software/SKILL.md) | CTC·DOB/ESO·HZD·HOCBF·**인체 치수 스케일링**·RT 코드생성 | 완전·불완전마비 능동 제어 | 4 | 8 |
| 3 | [`gait-robot-ros2-integration`](../skills/gait-robot-ros2-integration/SKILL.md) | ROS 2 Jazzy/Humble `ros2_control` · **`anthropometry:` YAML** | 6/12-DOF 실시간 제어기 | 2 | 3 |
| 4 | [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) | 구동기 사이징·Blender CAD·**PCB 케이스 DFM/DFA(`.STEP`/`.scad`/SOP)**·**기구 BOM CAD**·URDF/MJCF | QDD/SEA/하모닉 기구부 | 9 | 43 |
| 5 | [`gait-robot-electronics-firmware`](../skills/gait-robot-electronics-firmware/SKILL.md) | FOC·**C99 SVPWM/STO**·**2계층 관절↔중앙 버스/거리 린터(`docs/10`)**·**12종 엔코더 선정/8규칙 린터/듀얼 엔코더 C99(`docs/12`)**·**IC/MCU/CPU/플래싱 가이드**·회생·열/AFE | 24–48 V 전장/펌웨어 | 7 | 32 |
| 6 | [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md) | **17-PCB(`8L/6L/4L/2L`)**·**실제 핀별 넷리스트 & 멀티레이어 A\* 라우터(7대 DRC `0`/미연결 `0`)**·실제 KiCad 9/10 & **Specctra `.dsn`**·**Kelvin(`trykelvin.app`)/OpenPE/Backplane Works**·Cauer 발열·`docs/06` | 4종 로봇 PCB·IPC-2152/2141·KiCad 9/10/Kelvin | 15 | 70 |
| 7 | [`gait-robot-electrical-system-harness`](../skills/gait-robot-electrical-system-harness/SKILL.md) | 배터리·AWG 하네스·**100kg+ 코디자이너**·**케이블 화재/`I²t` 검증** | 4종 로봇 + 45–130 kg 전장부 | 5 | 22 |
| 8 | [`gait-robot-lightweight-daily-wearable`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md) | `< 3 kg` 보우덴/소프트·최소 센서 UX | 일상 보행보조·파킨슨·노인 | 4 | 11 |
| 9 | [`gait-robot-validation-regulatory`](../skills/gait-robot-validation-regulatory/SKILL.md) | HIL·ISO 14971 FMEA·규제·MCID 임상 | 인허가·임상시험 전 게이트 | 2 | 4 |
| 10 | [`gait-robot-interactive-simulator`](../skills/gait-robot-interactive-simulator/SKILL.md) | 오프라인 HTML5 웹·MuJoCo 3D·**측방 스트레스/FOC 텔레메트리/신체치수 ZMP·Before/After 게이트(`docs/15`)** | 6대 보행장애·완전마비 시각화/외란 | 4 | 31 |
| 11 | [`gait-robot-ai-llm-integration`](../skills/gait-robot-ai-llm-integration/SKILL.md) | 3계층 Edge AI/LLM·가드레일·리포트 | 의도/FOG/비전/음성 코파일럿/SOAP | 2 | 5 |
| 12 | [`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md) | 카메라·깊이 비전·지형/장애물 인식 | RGB-D/스테레오/ToF, 계단/경사/프라이버시 | 2 | 5 |
| 13 | [`gait-robot-rl-sim2real`](../skills/gait-robot-rl-sim2real/SKILL.md) | Sim-to-Real RL·DR·HOCBF 안전 실드 | 잔차 정책, NaN/워치독, C++20/C99 MLP | 2 | 3 |
| 14 | [`gait-robot-medical-certification`](../skills/gait-robot-medical-certification/SKILL.md) | **글로벌 의료기기 인증·16게이트 설계 갭 감사** | **MFDS / FDA 510(k) `PHL` / EU MDR / ISO 10993 / 524B SBOM / AI PCCP** | 2 | 7 |
| 15 | [`gait-robot-materials-and-components`](../skills/gait-robot-materials-and-components/SKILL.md) | **구조 소재·피로·갈바닉·경량 고신뢰 소자·국내/글로벌 소싱 & BOM** | **CFRP/Al 7075/Ti/eGaN/OptiMOS · MISUMI KR · Mouser KR · DeviceMart · Eleparts · LCSC SMT** | 3 | 14 |
| 16 | [`gait-robot-wireless-ble-mobile-control`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | **무선 BLE/Wi-Fi·RF 레이아웃·모바일 안전 브리지** | **`nRF5340/nRF52840` vs `ESP32-S3/C6`, `2.44 GHz` `50 Ω`, U.FL, C99 `CRC-16`** | 1 | 6 |
| 17 | [`gait-robot-opensource-cad-cae-web3d`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) | **오픈소스 12대 저장소 CAD/CAE/Web 3D 워크벤치** | **SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD/Pyleecan/Elmer/CalculiX/Three.js/glTF/meshopt/Model Viewer** | 1 | 6 |
| 18 | [`gait-robot-bearings-motors-and-drivetrain`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) | **베어링(`ISO 281/THK`)·모터 제작·COTS 구동계 호환** | **THK `RB/RU` vs `6806`, 분해 SVG/SOP, `AK80-9/RI70/80/Maxon/TQ/Kollmorgen`, 8게이트 드라이버 호환** | 1 | 7 |
| 19 | [`gait-robot-3d-engineering-builds`](../skills/gait-robot-3d-engineering-builds/SKILL.md) | **`@meta_pavy` 13-패널 3D 디지털 트윈 + `illustrate`형 서브시스템 컷어웨이 해설서** | **36 워터타이트 부품·`GA-01/02` SVG·12모드 WebGL PBR·6대 서브시스템 컷어웨이(`subject.json`)·4상태 시각 QA·원문 인용 검증(`docs/11`)** | 5 | 22 |
| 20 | [`gait-robot-esp32-nrf-firmware`](../skills/gait-robot-esp32-nrf-firmware/SKILL.md) | **ESP32 &amp; Nordic nRF 펌웨어 개발 &amp; BLE GATT/UUID 명세** | **`nRF54L15/5340/52840`(Zephyr/NCS + MCUboot A/B) · `ESP32-C5/C6/S3`(ESP-IDF/NimBLE) · `56` UUID 레지스트리(`docs/09`) · C99/Dart/Swift/Kotlin 생성** | 2 | 18 |
| 21 | [`gait-robot-technical-drawings`](../skills/gait-robot-technical-drawings/SKILL.md) | **ISO 128 / ISO 5457 / ISO 7200 기술 도면 자동 생성** | **`.STEP` → OpenCASCADE HLR 단면·치수체인·GD&T·분해 BOM SVG/PDF/PNG** | 5 | 13 |
| 22 | [`gait-robot-assembly-guide`](../skills/gait-robot-assembly-guide/SKILL.md) | **ISO 13485 부품별 조립 작업표준서(WI)·EOL QC** | **BOM/eBOM → 키팅·Mermaid DAG·토크/Loctite·Poka-Yoke·배터리 최종 연결** | 3 | 13 |
| 23 | [`gait-robot-comm-bus-signal-integrity`](../skills/gait-robot-comm-bus-signal-integrity/SKILL.md) | **관절↔중앙 통신 버스 물리·신호 무결성(SI) 분석** | **`I2C/UART/SPI` 거리 제한 vs `RS-422/BiSS-C/CAN-FD/EtherCAT` · 오실로스코프 SI** | 1 | 8 |
| 24 | [`gait-robot-thermal-stress-testing`](../skills/gait-robot-thermal-stress-testing/SKILL.md) | **극한 발열·전기 스트레스 시험 & 방열판/CFD 시뮬레이션** | **6대 극한 시나리오(`40°C`/구속/회생/계단)·`T_skin ≤ 41/43°C`·C99/C++20 폴드백** | 2 | 13 |
| 25 | [`gait-robot-emc-kc-certification`](../skills/gait-robot-emc-kc-certification/SKILL.md) | **글로벌 EMC/RF 인증 회로·접지 설계 & `.kicad_pcb` 감사** | **한국 KC(RRA/MFDS)·미국 FCC·EU CE RED/MDR·일본 MIC·중국 SRRC·Y캡 누설전류** | 1 | 6 |
| **합계** | **25 Full-Stack Skills** | **SW(FSM/회복/클로누스/발끌림/오도메트리) → ROS 2 → CAD/도면/조립/3D Twin → 베어링/소재/BOM → FW/통신SI/ESP32·nRF → PCB/발열/EMC·KC → 전장 → BLE → Sim → AI/LLM → Vision → RL → V&V → 인증** | **임상 재활 + 일상 경량** | **98 (Py 97 + TS 1)** | **436 Py + 6 TS** |

---

## 4. 스킬별 상세 명세서

### 4.1 Skill 1 — `gait-robotics-algorithms`
- **진입 문서:** [`skills/gait-robotics-algorithms/SKILL.md`](../skills/gait-robotics-algorithms/SKILL.md)
- **트리거 및 범위:** 보행 위상 추정(IMU/sEMG/AFO), 완전마비 3D-LIPM/ICP/ZMP-MPC 및 12-DOF 전신 IK/균형, 불완전마비 AAN 임피던스 + Ames HOCBF, 원클릭 정상보행 교정 소프트웨어 번들 생성.
- **주요 입력:** 질환 키(`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`), 신장(`--height`), 체중(`--mass`), 명시적 인체 치수(`--pelvis-width`, `--trunk-height`, `--thigh-len`, `--shank-len`, `--ankle-height`, `--foot-len`, `--foot-width`), `--include-ros2`.
- **주요 출력:** 전/후 비교 독립형 Python 시뮬레이터, 무동적할당 C++20/C99 헤더, 선택형 ROS 2 13파일 패키지, JSON 임상/토크 사양서.
- **레퍼런스 (14종):**
  - [`01-biomechanics-and-control-hierarchy.md`](../skills/gait-robotics-algorithms/references/01-biomechanics-and-control-hierarchy.md)
  - [`02-perception-and-gait-phase-estimation.md`](../skills/gait-robotics-algorithms/references/02-perception-and-gait-phase-estimation.md)
  - [`03-complete-paralysis-balance-and-trajectory.md`](../skills/gait-robotics-algorithms/references/03-complete-paralysis-balance-and-trajectory.md)
  - [`04-incomplete-paralysis-aan-and-phri.md`](../skills/gait-robotics-algorithms/references/04-incomplete-paralysis-aan-and-phri.md)
  - [`05-musculoskeletal-sim-rl-and-hilo.md`](../skills/gait-robotics-algorithms/references/05-musculoskeletal-sim-rl-and-hilo.md)
  - [`06-safety-clinical-validation-and-stacks.md`](../skills/gait-robotics-algorithms/references/06-safety-clinical-validation-and-stacks.md)
  - [`07-verified-references.md`](../skills/gait-robotics-algorithms/references/07-verified-references.md)
  - [`08-complete-sci-full-body-multijoint-architecture.md`](../skills/gait-robotics-algorithms/references/08-complete-sci-full-body-multijoint-architecture.md)
  - [`09-multi-terrain-walking-ramps-and-stairs.md`](../skills/gait-robotics-algorithms/references/09-multi-terrain-walking-ramps-and-stairs.md)
  - [`10-ankle-and-foot-contact-triple-fusion.md`](../skills/gait-robotics-algorithms/references/10-ankle-and-foot-contact-triple-fusion.md)
  - [`11-gait-phase-continuous-torque-and-heavy-duty-scaling.md`](../skills/gait-robotics-algorithms/references/11-gait-phase-continuous-torque-and-heavy-duty-scaling.md)
  - [`12-imu-attitude-alignment-and-motion-compensation.md`](../skills/gait-robotics-algorithms/references/12-imu-attitude-alignment-and-motion-compensation.md)
  - [`13-gait-odometry-speed-stride-and-cadence-estimation.md`](../skills/gait-robotics-algorithms/references/13-gait-odometry-speed-stride-and-cadence-estimation.md)
  - [`14-clinical-fsm-turning-recovery-and-clonus.md`](../skills/gait-robotics-algorithms/references/14-clinical-fsm-turning-recovery-and-clonus.md)
- **실행 스크립트 (13종: Py 12 + TS 1):** [`gait_phase_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_phase_estimator.py), [`gait_odometry_and_spatiotemporal_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py), [`imu_attitude_and_motion_compensator.py`](../skills/gait-robotics-algorithms/scripts/imu_attitude_and_motion_compensator.py), [`ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py), [`swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py), [`asymmetric_load_support_controller.py`](../skills/gait-robotics-algorithms/scripts/asymmetric_load_support_controller.py), [`gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/gait_torque_profile_planner.py), [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py), [`aan_impedance_controller.py`](../skills/gait-robotics-algorithms/scripts/aan_impedance_controller.py), [`complete_sci_fullbody_sim.py`](../skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py), [`clinical_fsm_turning_and_recovery_controller.py`](../skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py), [`generate_gait_software.py`](../skills/gait-robotics-algorithms/scripts/generate_gait_software.py), [`gait_control_bridge.ts`](../skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts)
- **검증 테스트 (10파일, 70 Py + 6 TS):** [`test_algorithms.py`](../skills/gait-robotics-algorithms/scripts/test_algorithms.py), [`test_clinical_fsm_turning_and_recovery.py`](../skills/gait-robotics-algorithms/scripts/test_clinical_fsm_turning_and_recovery.py) (12 Py), [`test_swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/test_swing_clearance_and_sts_controller.py) (7 Py), [`test_asymmetric_load_support.py`](../skills/gait-robotics-algorithms/scripts/test_asymmetric_load_support.py) (6 Py), [`test_gait_odometry.py`](../skills/gait-robotics-algorithms/scripts/test_gait_odometry.py) (10 Py), [`test_imu_compensation.py`](../skills/gait-robotics-algorithms/scripts/test_imu_compensation.py), [`test_ankle_foot_fusion.py`](../skills/gait-robotics-algorithms/scripts/test_ankle_foot_fusion.py), [`test_gait_torque_profile_planner.py`](../skills/gait-robotics-algorithms/scripts/test_gait_torque_profile_planner.py), [`test_complete_sci_fullbody.py`](../skills/gait-robotics-algorithms/scripts/test_complete_sci_fullbody.py), [`test_generator.py`](../skills/gait-robotics-algorithms/scripts/test_generator.py)

### 4.2 Skill 2 — `gait-robot-active-control-software`
- **진입 문서:** [`skills/gait-robot-active-control-software/SKILL.md`](../skills/gait-robot-active-control-software/SKILL.md)
- **트리거 및 범위:** 2자유도 라그랑지안 Computed Torque Control(CTC), 투명 모드, 속도형 Disturbance Observer(DOB) 및 ADRC/ESO 외란 관측기, HZD 베지어 가상 제약, C1 위상 스케줄링, Ames HOCBF, 무동적할당(zero-heap) C++20/C99 코드 생성.
- **주요 입력:** 관절 동역학 파라미터(`J`, `B`, `M*L*g`), DOB 차단주파수, Bézier 제어점, 안전 한계(토크/슬루율/ROM/워치독).
- **주요 출력:** 추적 오차·외란 추정 JSON, 실시간 임베디드용 C++20 `.hpp` 및 C99 `.h` 헤더(`clang++`/`clang -Wall -Wextra -Werror` 컴파일 검증 통과).
- **레퍼런스 (4종):** [`01-lagrangian-dynamics-ctc-and-transparency.md`](../skills/gait-robot-active-control-software/references/01-lagrangian-dynamics-ctc-and-transparency.md), [`02-disturbance-observer-and-adrc-eso.md`](../skills/gait-robot-active-control-software/references/02-disturbance-observer-and-adrc-eso.md), [`03-hzd-virtual-constraints-and-phase-scheduling.md`](../skills/gait-robot-active-control-software/references/03-hzd-virtual-constraints-and-phase-scheduling.md), [`04-qp-wbc-cbf-and-rt-codegen.md`](../skills/gait-robot-active-control-software/references/04-qp-wbc-cbf-and-rt-codegen.md)
- **실행 스크립트:** [`active_leg_dynamics_ctc.py`](../skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py), [`dob_and_eso_observer.py`](../skills/gait-robot-active-control-software/scripts/dob_and_eso_observer.py), [`hzd_bezier_phase_scheduler.py`](../skills/gait-robot-active-control-software/scripts/hzd_bezier_phase_scheduler.py), [`active_controller_codegen.py`](../skills/gait-robot-active-control-software/scripts/active_controller_codegen.py)
- **검증 테스트:** [`test_active_control.py`](../skills/gait-robot-active-control-software/scripts/test_active_control.py) (8 Py, Winter 2009 인체 치수 스케일링 테스트 포함)

### 4.3 Skill 3 — `gait-robot-ros2-integration`
- **진입 문서:** [`skills/gait-robot-ros2-integration/SKILL.md`](../skills/gait-robot-ros2-integration/SKILL.md)
- **트리거 및 범위:** ROS 2 Jazzy/Humble `ros2_control` 패키지 자동 생성(`ament_cmake`, `SystemInterface`, `ControllerInterface`, `pluginlib`), `<ros2_control>` Xacro, `controllers.yaml`(1 kHz, `rom_min_rad`/`rom_max_rad` 포함), launch, 커스텀 `.msg`/`.srv`, 정적/동적 검증.
- **주요 입력:** `--mode` (`incomplete_qdd` / `complete_sci`), `--out-dir`, `--package-name`, `--pkg-dir`.
- **주요 출력:** 15개 파일로 구성된 `colcon build` + **Gazebo Sim (`worlds/gait_lab.sdf`, `launch/gazebo_sim.launch.py`, `gz_ros2_control`)** 대응 패키지, XML/Xacro/YAML 관절 일치·`update_rate: 1000`·launch/SDF AST·C++20 `core_math.hpp` 런타임 검증 JSON.
- **레퍼런스 (3종):** [`01-ros2-control-architecture-and-realtime.md`](../skills/gait-robot-ros2-integration/references/01-ros2-control-architecture-and-realtime.md), [`02-urdf-xacro-sim-bridges-and-tf2.md`](../skills/gait-robot-ros2-integration/references/02-urdf-xacro-sim-bridges-and-tf2.md), [`03-ros2-interfaces-diagnostics-and-logging.md`](../skills/gait-robot-ros2-integration/references/03-ros2-interfaces-diagnostics-and-logging.md)
- **실행 스크립트:** [`ros2_package_generator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py), [`ros2_qos_and_urdf_validator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py)
- **검증 테스트:** [`test_ros2_integration.py`](../skills/gait-robot-ros2-integration/scripts/test_ros2_integration.py) (3 Py, `vision` + `anthropometry:` YAML 검증 포함)

### 4.4 Skill 4 — `gait-robot-design-blender`
- **진입 문서:** [`skills/gait-robot-design-blender/SKILL.md`](../skills/gait-robot-design-blender/SKILL.md)
- **트리거 및 범위:** BLDC/QDD/SEA/하모닉 구동기 사이징, Mooney Augmentation Factor & Yandell 인터페이스 손실, Winter 인체 치수 및 환자 맞춤 오버라이드, 6-DOF/12-DOF URDF·MuJoCo MJCF 내보내기, Blender `bpy`/공식 Blender Lab MCP 파라미터릭 3D 외골격 생성.
- **주요 입력:** `--mode`, `--dof-mode` (`6dof`/`12dof`), `--ros2-control`, `--height`, `--mass`, 환자 치수 오버라이드, `--dry-run` / `--out-dir`.
- **주요 출력:** 구동기/기어비/전력 사이징 JSON, 물리 관성 검증 통과 URDF & MJCF XML, Blender 3D 어셈블리 및 Rancho 보행 애니메이션(`read_factory_settings()` 미호출 보장).
- **레퍼런스 (5종):** [`01-actuator-and-motor-sizing.md`](../skills/gait-robot-design-blender/references/01-actuator-and-motor-sizing.md), [`02-anthropometry-kinematics-and-misalignment.md`](../skills/gait-robot-design-blender/references/02-anthropometry-kinematics-and-misalignment.md), [`03-blender-parametric-cad-and-mcp.md`](../skills/gait-robot-design-blender/references/03-blender-parametric-cad-and-mcp.md), [`04-urdf-mjcf-inertia-and-simulation-export.md`](../skills/gait-robot-design-blender/references/04-urdf-mjcf-inertia-and-simulation-export.md), [`05-mechanical-safety-and-references.md`](../skills/gait-robot-design-blender/references/05-mechanical-safety-and-references.md)
- **실행 스크립트:** [`actuator_sizing.py`](../skills/gait-robot-design-blender/scripts/actuator_sizing.py), [`urdf_mjcf_exporter.py`](../skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py), [`blender_exoskeleton_generator.py`](../skills/gait-robot-design-blender/scripts/blender_exoskeleton_generator.py)
- **검증 테스트:** [`test_design_tools.py`](../skills/gait-robot-design-blender/scripts/test_design_tools.py) (11 Py)

### 4.5 Skill 5 — `gait-robot-electronics-firmware`
- **진입 문서:** [`skills/gait-robot-electronics-firmware/SKILL.md`](../skills/gait-robot-electronics-firmware/SKILL.md)
- **트리거 및 범위:** 20–40 kHz d-q PMSM FOC 전류 루프, 회생 제동 브레이크 초퍼, IEC 60601-1 `2×MOPP` & Type BF 절연, CAN-FD(단일/듀얼) vs EtherCAT 버스 점유율 예산(`< 50%`), 전력 트리 및 접합부/피부 열 저항 네트워크(`T_j ≤ 125°C`, `T_skin ≤ 41°C`).
- **주요 입력:** 관절 수, 버스 종류/분할 수(`num_buses`), 모터/MOSFET 손실, 회생 피크 전력, 주위 온도.
- **주요 출력:** FOC 수렴 및 클램프 시뮬레이션 JSON, 버스 지연/점유율 검증 JSON, 전력/초퍼 저항/열 여유 JSON.
- **레퍼런스 (4종):** [`01-foc-motor-drive-and-dual-encoders.md`](../skills/gait-robot-electronics-firmware/references/01-foc-motor-drive-and-dual-encoders.md), [`02-power-bms-regen-and-isolation.md`](../skills/gait-robot-electronics-firmware/references/02-power-bms-regen-and-isolation.md), [`03-realtime-bus-and-mcu-rtos.md`](../skills/gait-robot-electronics-firmware/references/03-realtime-bus-and-mcu-rtos.md), [`04-sensor-afe-and-verified-references.md`](../skills/gait-robot-electronics-firmware/references/04-sensor-afe-and-verified-references.md)
- **실행 스크립트:** [`foc_current_loop_sim.py`](../skills/gait-robot-electronics-firmware/scripts/foc_current_loop_sim.py), [`canfd_bus_budget.py`](../skills/gait-robot-electronics-firmware/scripts/canfd_bus_budget.py), [`power_thermal_budget.py`](../skills/gait-robot-electronics-firmware/scripts/power_thermal_budget.py), [`foc_driver_c99_codegen.py`](../skills/gait-robot-electronics-firmware/scripts/foc_driver_c99_codegen.py), [`motor_ic_mcu_and_flashing_selector.py`](../skills/gait-robot-electronics-firmware/scripts/motor_ic_mcu_and_flashing_selector.py), [`joint_central_bus_architect.py`](../skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py), [`motor_angle_encoder_designer.py`](../skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py)
- **검증 테스트:** [`test_electronics_firmware.py`](../skills/gait-robot-electronics-firmware/scripts/test_electronics_firmware.py) (4 Py), [`test_foc_c99_codegen.py`](../skills/gait-robot-electronics-firmware/scripts/test_foc_c99_codegen.py) (2 Py), [`test_motor_ic_mcu_selector.py`](../skills/gait-robot-electronics-firmware/scripts/test_motor_ic_mcu_selector.py) (5 Py), [`test_joint_central_bus.py`](../skills/gait-robot-electronics-firmware/scripts/test_joint_central_bus.py) (11 Py), [`test_motor_angle_encoder_designer.py`](../skills/gait-robot-electronics-firmware/scripts/test_motor_angle_encoder_designer.py) (10 Py)

### 4.6 Skill 6 — `gait-robot-pcb-hardware-design`
- **진입 문서:** [`skills/gait-robot-pcb-hardware-design/SKILL.md`](../skills/gait-robot-pcb-hardware-design/SKILL.md)
- **트리거 및 범위:** 로봇 유형별 모듈형 PCB 분할(모듈 A~E), 3상 BLDC MOSFET/게이트/부트스트랩/4선 켈빈 션트/DC-Link/초퍼 설계, IPC-2221 외·내층 트레이스 폭(`1/2/3 oz`), IEC 60601-1 `2×MOPP` 밀링 슬롯, 스타터 BOM, KiCad DRC 규칙 및 Ngspice `.cir` 생성.
- **주요 입력:** `--profile` (`lightweight_hip_qdd`, `stroke_afo_ankle`, `clinical_6dof_incomplete`, `complete_sci_12dof`), 전압/전류/스위칭주파수/$R_{DS(\text{on})}$/동박 두께 오버라이드, `--out-dir`.
- **주요 출력:** `pcb_hardware_spec.json`, `bom_starter.csv`, `kicad_drc_rules.json`, 실행 가능한 `motor_driver_halfbridge.cir`.
- **레퍼런스 (3종):** [`01-modular-pcb-architectures-by-robot-type.md`](../skills/gait-robot-pcb-hardware-design/references/01-modular-pcb-architectures-by-robot-type.md), [`02-bldc-motor-driver-circuit-design.md`](../skills/gait-robot-pcb-hardware-design/references/02-bldc-motor-driver-circuit-design.md), [`03-pcb-layout-stackup-emc-and-kicad-spice.md`](../skills/gait-robot-pcb-hardware-design/references/03-pcb-layout-stackup-emc-and-kicad-spice.md)
- **실행 스크립트:** [`pcb_and_driver_designer.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py)
- **검증 테스트:** [`test_pcb_hardware.py`](../skills/gait-robot-pcb-hardware-design/scripts/test_pcb_hardware.py) (4 Py)

### 4.7 Skill 7 — `gait-robot-electrical-system-harness`
- **진입 문서:** [`skills/gait-robot-electrical-system-harness/SKILL.md`](../skills/gait-robot-electrical-system-harness/SKILL.md)
- **트리거 및 범위:** 시스템 단위 전장부 설계 — `S×P` Li-ion/LiFePO4 배터리·Smart BMS·주 퓨즈(`IEC 62133-2`), 세그먼트별 AWG 선정(번들 디레이팅 + 고온 왕복 전압강하 `≤ 2.5–3%`), 이동 관절 초유연 실리콘 배선(`≥ 8× OD`), 키드 커넥터/표준 핀아웃, 이중화 NC E-Stop/STO & AC 충전기 인터록, 3존 EMI 분리, `IP42–IP54` 전장함.
- **주요 입력:** `--profile` (4종), `--target-runtime-h`(자동 `parallel_p` 스케일링), `--ambient-c`, `--max-vdrop-pct`, `--out-dir`.
- **주요 출력:** `electrical_system_spec.json`, `wire_harness_cutlist.csv`, `connector_pinout_table.csv`, `electrical_block_diagram.mmd`(Mermaid 단일선도).
- **레퍼런스 (3종):** [`01-battery-power-distribution-and-safety-chain.md`](../skills/gait-robot-electrical-system-harness/references/01-battery-power-distribution-and-safety-chain.md), [`02-wire-harness-awg-voltage-drop-and-joint-routing.md`](../skills/gait-robot-electrical-system-harness/references/02-wire-harness-awg-voltage-drop-and-joint-routing.md), [`03-connectors-pinouts-emi-shielding-and-enclosure.md`](../skills/gait-robot-electrical-system-harness/references/03-connectors-pinouts-emi-shielding-and-enclosure.md)
- **실행 스크립트:** [`electrical_system_harness_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py)
- **검증 테스트:** [`test_electrical_harness.py`](../skills/gait-robot-electrical-system-harness/scripts/test_electrical_harness.py) (5 Py)

### 4.8 Skill 8 — `gait-robot-lightweight-daily-wearable`
- **진입 문서:** [`skills/gait-robot-lightweight-daily-wearable/SKILL.md`](../skills/gait-robot-lightweight-daily-wearable/SKILL.md)
- **트리거 및 범위:** `< 2.5–3.5 kg` 일상 고관절/소프트 엑소슈트 아키텍처, 30–60초 단독 착탈, `< 50 dBA` 소음, 보우덴 케이블 Capstan 마찰/히스테리시스 & 연부조직 컴플라이언스, 최소 센서(무 FSR/sEMG) 5모드 보행 상태 분류기, BLE GATT/서명 OTA.
- **주요 입력:** 보우덴 굽힘 각도·마찰 계수·목표 장력, IMU/각속도 시계열 피처.
- **주요 출력:** 케이블 장력 전달 효율/손실 JSON, 5모드 분류 결과 JSON.
- **레퍼런스 (3종):** [`01-lightweight-architecture-ux-and-acoustics.md`](../skills/gait-robot-lightweight-daily-wearable/references/01-lightweight-architecture-ux-and-acoustics.md), [`02-bowden-cable-and-soft-exosuit-dynamics.md`](../skills/gait-robot-lightweight-daily-wearable/references/02-bowden-cable-and-soft-exosuit-dynamics.md), [`03-minimal-sensor-intelligence-and-ble-app.md`](../skills/gait-robot-lightweight-daily-wearable/references/03-minimal-sensor-intelligence-and-ble-app.md)
- **실행 스크립트:** [`bowden_cable_model.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/bowden_cable_model.py), [`minimal_sensor_classifier.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py)
- **검증 테스트:** [`test_lightweight_wearable.py`](../skills/gait-robot-lightweight-daily-wearable/scripts/test_lightweight_wearable.py) (4 Py)

### 4.9 Skill 9 — `gait-robot-validation-regulatory`
- **진입 문서:** [`skills/gait-robot-validation-regulatory/SKILL.md`](../skills/gait-robot-validation-regulatory/SKILL.md)
- **트리거 및 범위:** 인체 적용 전 HIL 다이나모미터 벤치 & 고장 주입, ISO 14971 FMEA 위험 평가, 의료기기(IEC 60601-1/80601-2-78/62304) vs 개인케어(ISO 13482) 이중 규제 트랙, IRB 임상 프로토콜, Perera (2006) MCID 및 Robinson 대칭성/MTC 낙상 위험 분석.
- **주요 입력:** FMEA 위험 항목/완화 전후 점수, HIL 벤치 실측값, 전/후 10MWT·대칭성·MTC 데이터.
- **주요 출력:** 감사 가능한 JSON 출시 게이트 판정서(`vv_fmea_checker.py`) 및 임상 유효성 분석 리포트(`clinical_outcome_analyzer.py`).
- **레퍼런스 (3종):** [`01-hil-bench-and-fault-injection.md`](../skills/gait-robot-validation-regulatory/references/01-hil-bench-and-fault-injection.md), [`02-regulatory-tracks-fmea-and-iec62304.md`](../skills/gait-robot-validation-regulatory/references/02-regulatory-tracks-fmea-and-iec62304.md), [`03-clinical-trial-protocol-and-outcomes.md`](../skills/gait-robot-validation-regulatory/references/03-clinical-trial-protocol-and-outcomes.md)
- **실행 스크립트:** [`vv_fmea_checker.py`](../skills/gait-robot-validation-regulatory/scripts/vv_fmea_checker.py), [`clinical_outcome_analyzer.py`](../skills/gait-robot-validation-regulatory/scripts/clinical_outcome_analyzer.py)
- **검증 테스트:** [`test_validation_regulatory.py`](../skills/gait-robot-validation-regulatory/scripts/test_validation_regulatory.py) (3 Py)

### 4.10 Skill 10 — `gait-robot-interactive-simulator`
- **진입 문서:** [`skills/gait-robot-interactive-simulator/SKILL.md`](../skills/gait-robot-interactive-simulator/SKILL.md)
- **트리거 및 범위:** 외부 CDN 없는 단일 오프라인 HTML5 Canvas 60 FPS 보행 시뮬레이터 생성 + MuJoCo 3D 강체 접촉/stdlib 1 kHz 폴백 시나리오(`flat_walk`, `push_perturbation`, `asymmetric_weight_shift`, `estop_fault`, `sensor_dropout`) + **6대 순수 stdlib 감사/텔레메트리 게이트**(`audit_clinical_gait_naturalness`, `audit_coronal_perturbation_stress`, `compute_pmsm_foc_bus_telemetry`, `audit_electromechanical_motor_telemetry`, `compute_anthropometric_control_params`, `audit_before_after_disorder_correction`, 상세 교훈: [`docs/15`](../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md)).
- **주요 입력:** `--disorder` (6대 보행장애), `--out` (HTML 경로), `--mode`, `--dof-mode`, `--mjcf`, `--scenario`, `--dry-run`.
- **주요 출력:** 오프라인 인터랙티브 `.html` 시뮬레이터(JSON 설정 내보내기 내장) 및 5대 시나리오/MJCF XML·신체치수 ZMP·FOC 텔레메트리·Before/After 검증 JSON 리포트.
- **레퍼런스 (3종):** [`01-interactive-web-and-kinematic-simulation.md`](../skills/gait-robot-interactive-simulator/references/01-interactive-web-and-kinematic-simulation.md), [`02-mujoco-gazebo-3d-contact-simulation.md`](../skills/gait-robot-interactive-simulator/references/02-mujoco-gazebo-3d-contact-simulation.md), [`03-claude-3d-builds-cad-try-build-workflow.md`](../skills/gait-robot-interactive-simulator/references/03-claude-3d-builds-cad-try-build-workflow.md)
- **실행 스크립트:** [`generate_web_gait_simulator.py`](../skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py), [`mujoco_gait_sim.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py)
- **검증 테스트:** [`test_simulator.py`](../skills/gait-robot-interactive-simulator/scripts/test_simulator.py) (7 Py)

### 4.11 Skill 11 — `gait-robot-ai-llm-integration`
- **진입 문서:** [`skills/gait-robot-ai-llm-integration/SKILL.md`](../skills/gait-robot-ai-llm-integration/SKILL.md)
- **트리거 및 범위:** 3계층 AI/LLM 안전 분리(`Layer 0` 1 kHz 결정론적 안전 / `Layer 1` Edge AI·비전·RL / `Layer 2` 제한된 LLM 음성 코파일럿·SOAP 리포트), 결정론적 가드레일(변화폭·권한·프롬프트 인젝션·신뢰도 차단), 엣지 NPU/GPU/CPU 지연 예산 검증.
- **주요 입력:** `--list-tools`, `--command "<음성 문장>"`, `--impairment {complete_sci,incomplete_qdd}`, `--demo`.
- **주요 출력:** 5대 JSON Tool Calling 스키마, 가드레일 판정 JSON, Edge AI 지연/RAM/전력 예산 JSON, Perera MCID 근거 기반 임상 리포트 프롬프트 JSON.
- **레퍼런스 (3종):** [`01-three-layer-ai-llm-safety-architecture.md`](../skills/gait-robot-ai-llm-integration/references/01-three-layer-ai-llm-safety-architecture.md), [`02-edge-ai-intent-vision-rl-and-hilo.md`](../skills/gait-robot-ai-llm-integration/references/02-edge-ai-intent-vision-rl-and-hilo.md), [`03-llm-voice-copilot-guardrails-and-clinical-reports.md`](../skills/gait-robot-ai-llm-integration/references/03-llm-voice-copilot-guardrails-and-clinical-reports.md)
- **실행 스크립트:** [`llm_safety_guardrail.py`](../skills/gait-robot-ai-llm-integration/scripts/llm_safety_guardrail.py), [`edge_ai_and_clinical_report.py`](../skills/gait-robot-ai-llm-integration/scripts/edge_ai_and_clinical_report.py)
- **검증 테스트:** [`test_ai_llm_integration.py`](../skills/gait-robot-ai-llm-integration/scripts/test_ai_llm_integration.py) (5 Py)

### 4.12 Skill 12 — `gait-robot-vision-perception`
- **진입 문서:** [`skills/gait-robot-vision-perception/SKILL.md`](../skills/gait-robot-vision-perception/SKILL.md)
- **트리거 및 범위:** 로봇 장착 RGB-D/스테레오/ToF 카메라 선정·마운팅·REP-103 광학 프레임, 핀홀 깊이 역투영 및 지형/계단/경사/바닥 장애물 선행 인식, 3프레임 히스테리시스·신뢰도(`≥ 0.80`)·`complete_sci` 계단 확인·`> 200 ms` IMU/FSR 폴백, 하향 틸트(`-30° ~ -45°`) 프라이버시 설계.
- **주요 입력:** `--preset`, `--mount`, `--pitch-deg`, `--height`, `--emit-xml`, `--scene`, `--depth-json`, `--impairment`, `--demo`.
- **주요 출력:** 카메라 FOV/사각지대/프라이버시 JSON + URDF/MJCF XML 스니펫, 7개 지형 분석 JSON, `VisionTerrainSupervisor` 안전 결정 JSON.
- **레퍼런스 (3종):** [`01-camera-selection-mounting-and-calibration.md`](../skills/gait-robot-vision-perception/references/01-camera-selection-mounting-and-calibration.md), [`02-depth-terrain-stairs-obstacles-and-fusion.md`](../skills/gait-robot-vision-perception/references/02-depth-terrain-stairs-obstacles-and-fusion.md), [`03-ros2-vision-pipeline-and-edge-budget.md`](../skills/gait-robot-vision-perception/references/03-ros2-vision-pipeline-and-edge-budget.md)
- **실행 스크립트:** [`camera_mount_and_fov_designer.py`](../skills/gait-robot-vision-perception/scripts/camera_mount_and_fov_designer.py), [`vision_terrain_analyzer.py`](../skills/gait-robot-vision-perception/scripts/vision_terrain_analyzer.py)
- **검증 테스트:** [`test_vision_perception.py`](../skills/gait-robot-vision-perception/scripts/test_vision_perception.py) (5 Py)

### 4.13 Skill 13 — `gait-robot-rl-sim2real`
- **진입 문서:** [`skills/gait-robot-rl-sim2real/SKILL.md`](../skills/gait-robot-rl-sim2real/SKILL.md)
- **트리거 및 범위:** Sim-to-Real 강화학습 환경/보상 설계, 환자·연조직 pHRI·액추에이터·지형 Domain Randomization, Layer-0 Ames HOCBF + `NaN`/워치독 안전 실드, 동결 가중치(Locked Weights) Zero-heap C++20/C99 MLP 내보내기.
- **주요 입력:** `--profile {complete_sci_12dof,incomplete_qdd_6dof,lightweight_hip_2dof}`, `--episodes`, `--out-dir`, `--demo`.
- **주요 출력:** `rl_training_config.json`, 3-시나리오 스트레스 리포트(`nominal_walk`, `severe_dr_push`, `adversarial_rl_spike`), `rl_shielded_policy.hpp`, `rl_shielded_policy.h`.
- **레퍼런스 (3종):** [`01-sim2real-rl-architecture-and-rewards.md`](../skills/gait-robot-rl-sim2real/references/01-sim2real-rl-architecture-and-rewards.md), [`02-domain-randomization-and-phri-gap.md`](../skills/gait-robot-rl-sim2real/references/02-domain-randomization-and-phri-gap.md), [`03-hocbf-shielded-deployment-and-embedded-export.md`](../skills/gait-robot-rl-sim2real/references/03-hocbf-shielded-deployment-and-embedded-export.md)
- **실행 스크립트:** [`rl_env_and_dr_builder.py`](../skills/gait-robot-rl-sim2real/scripts/rl_env_and_dr_builder.py), [`rl_policy_shield_and_export.py`](../skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py)
- **검증 테스트:** [`test_rl_sim2real.py`](../skills/gait-robot-rl-sim2real/scripts/test_rl_sim2real.py) (3 Py, 라이브 C++20/C99 컴파일 포함)

### 4.14 Skill 14 — `gait-robot-medical-certification`
- **진입 문서:** [`skills/gait-robot-medical-certification/SKILL.md`](../skills/gait-robot-medical-certification/SKILL.md)
- **트리거 및 범위:** **한국 식약처(MFDS 2~3등급/STED/KGMP/IND)**, **미국 FDA(`21 CFR 890.3480`, `PHL`, 510(k)/De Novo, 5대 Special Controls, Section 524B SBOM, AI/ML PCCP)**, **EU MDR `2017/745`(Rule 9/11, GSPR, Machinery Reg Art 1(6))** 인허가 경로 수립 및 **설계된 로봇 프로젝트 16개 게이트 자동 갭 감사·수정 지침 도출**.
- **주요 입력:** `--markets {MFDS,FDA,EU_MDR,all}`, `--use-setting {hospital_rehab,personal_home}`, `--impairment {complete_sci,incomplete_qdd,soft_exosuit}`, `--has-ai-vision`, `--has-rl`, `--has-wireless`, `--project-dir <robot_dir>`, `--spec-json`, `--demo`.
- **주요 출력:** 규제 경로/공통 시험 증거 매트릭스 JSON, 16-게이트 인증 갭 감사 JSON + 우선순위 수정 실행 계획 Markdown 리포트(`CRITICAL`/`MAJOR`/`MINOR`, `CONFIG_BOM_CONSISTENCY` 불일치 탐지, `35°C` 최악 주위온도 `t_skin_peak_c` 검사 포함).
- **레퍼런스 (4종):** [`01-global-pathways-mfds-fda-eumdr.md`](../skills/gait-robot-medical-certification/references/01-global-pathways-mfds-fda-eumdr.md), [`02-iec80601-2-78-and-hardware-safety-standards.md`](../skills/gait-robot-medical-certification/references/02-iec80601-2-78-and-hardware-safety-standards.md), [`03-software-ai-cybersecurity-usability-and-clinical.md`](../skills/gait-robot-medical-certification/references/03-software-ai-cybersecurity-usability-and-clinical.md), [`04-design-remediation-playbook-prototype-to-medical.md`](../skills/gait-robot-medical-certification/references/04-design-remediation-playbook-prototype-to-medical.md)
- **실행 스크립트:** [`regulatory_pathway_planner.py`](../skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py), [`medical_cert_gap_auditor.py`](../skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py)
- **검증 테스트:** [`test_medical_certification.py`](../skills/gait-robot-medical-certification/scripts/test_medical_certification.py) (7 Py)

### 4.15 Skill 15 — `gait-robot-materials-and-components`
- **진입 문서:** [`skills/gait-robot-materials-and-components/SKILL.md`](../skills/gait-robot-materials-and-components/SKILL.md)
- **트리거 및 범위:** **CFRP T700 / Al 7075-T651 / Ti-6Al-4V / 17-4PH / CF-PEEK / `UL 94 V-0` PC/ABS** 물성·`10^7` 사이클 Goodman 피로·노치 응력·갈바닉 부식(`SCE`) 최적화, 원위부 질량 페널티, **EPC2302/EPC2218 eGaN vs Infineon OptiMOS 6 100 V Si** 손실/방열판 비교, 중공축 프레임리스 내부 배선·Rigid-Flex 패키징, **MISUMI Korea (`kr.misumi-ec.com`) · Mouser Korea (`mouser.kr`) · 디바이스마트 (`devicemart.co.kr`) · 엘레파츠 (`eleparts.co.kr`) · DigiKey KR · LCSC/JLCPCB** 무스크래핑 검색 URL 생성 및 6파일 PCB/기구 BOM CSV 내보내기.
- **실행 스크립트:** [`structural_material_fatigue_optimizer.py`](../skills/gait-robot-materials-and-components/scripts/structural_material_fatigue_optimizer.py), [`electronic_component_selector.py`](../skills/gait-robot-materials-and-components/scripts/electronic_component_selector.py), [`parts_search_and_bom_exporter.py`](../skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py)
- **검증 테스트:** [`test_materials_and_components.py`](../skills/gait-robot-materials-and-components/scripts/test_materials_and_components.py) (7 Py), [`test_parts_search_and_bom.py`](../skills/gait-robot-materials-and-components/scripts/test_parts_search_and_bom.py) (7 Py)

### 4.16 Skill 16 — `gait-robot-wireless-ble-mobile-control`
- **진입 문서:** [`skills/gait-robot-wireless-ble-mobile-control/SKILL.md`](../skills/gait-robot-wireless-ble-mobile-control/SKILL.md)
- **트리거 및 범위:** **Nordic `nRF5340`/`nRF52840`/`nRF54L15` vs Espressif `ESP32-S3`/`ESP32-C6`** 데이터시트 기반 선정, TX 버스트 브라운아웃(`ΔV < 100 mV`) 및 레귤레이터(`≥ 2×`) 검증, `2.44 GHz` EM 물리(`50 Ω` 마이크로스트립/CPWG, `λ_g/20` 비아 펜스, 금속/CFRP 하우징 `U.FL` 외장 안테나 Friis 링크버짓), **LE Secure Connections + 전자서명 A/B OTA + Layer-2 격리 C99 `CRC-16` 안전 브리지**.
- **실행 스크립트:** [`wireless_ble_circuit_and_app_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py) (5파일: `wireless_circuit_spec.json`, `wireless_ble_module.kicad_sch`, `wireless_bom.csv`, `ble_gatt_profile.json`, `wireless_safety_bridge.h`)
- **검증 테스트:** [`test_wireless_ble_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/test_wireless_ble_designer.py) (6 Py)

### 4.17 Skill 17 — `gait-robot-opensource-cad-cae-web3d`
- **진입 문서:** [`skills/gait-robot-opensource-cad-cae-web3d/SKILL.md`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md)
- **트리거 및 범위:** **12대 오픈소스 저장소**(SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD, Pyleecan/Elmer FEM/CalculiX, Three.js/glTF Transform/meshoptimizer/Model Viewer) 통합 워크벤치, 가정 라벨링·독립 부품명 유지, **7대 맞물림 간섭 감사 및 축 지름 변경 전파 테스트**, 중공축 해석적 사전 점검(실제 FEA와 엄격 분리), 9파일 번들 내보내기.
- **실행 스크립트:** [`opensource_cad_cae_web3d_builder.py`](../skills/gait-robot-opensource-cad-cae-web3d/scripts/opensource_cad_cae_web3d_builder.py)
- **검증 테스트:** [`test_opensource_cad_cae_web3d.py`](../skills/gait-robot-opensource-cad-cae-web3d/scripts/test_opensource_cad_cae_web3d.py) (6 Py)

### 4.18 Skill 18 — `gait-robot-bearings-motors-and-drivetrain`
- **진입 문서:** [`skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md`](../skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md)
- **트리거 및 범위:** **THK `RB`/`RU` 크로스롤러 베어링(`ISO 281` `L10`, `2M/dp` 전복 모멘트, `ISO 76` `S0 ≥ 2.5`)**, 커스텀 중공축 BLDC/QDD 제작·조립 절차 및 **분해 SVG 도면/비자성 심/Hi-Pot QC SOP**, 시중 외골격 모터(`T-Motor AK80-9`, `CubeMars RI70/RI80`, `Maxon EC 90 flat`, `TQ-RoboDrive ILM`, `Kollmorgen TBM2G`) 선정, **8게이트 모터↔드라이버 호환성** 검증(`Elmo`, `EPOS4`, `ODrive Pro`, `moteus`, `VESC 6`, `Custom STM32G474+DRV8353`).
- **실행 스크립트:** [`bearing_motor_cots_and_assembly_designer.py`](../skills/gait-robot-bearings-motors-and-drivetrain/scripts/bearing_motor_cots_and_assembly_designer.py)
- **검증 테스트:** [`test_bearing_motor_cots.py`](../skills/gait-robot-bearings-motors-and-drivetrain/scripts/test_bearing_motor_cots.py) (7 Py)

### 4.19 Skill 19 — `gait-robot-3d-engineering-builds`
- **진입 문서:** [`skills/gait-robot-3d-engineering-builds/SKILL.md`](../skills/gait-robot-3d-engineering-builds/SKILL.md)
- **트리거 및 범위:** `@meta_pavy` 13-패널 오프라인 WebGL 3D 디지털 트윈 스튜디오(`36` 워터타이트 부품, `GA-01/02` 백지 SVG, 12모드 물리, `.3MF/.STL/.STEP/.GLB` 12파일) **+ `boraiks/illustrate` 패턴 기반 6대 서브시스템 컷어웨이 해설서(`subject.json` 검증·부유 부품/무출처 차단), 원문 인용 대조 게이트, 4상태 헤드리스 시각 QA 콘택트 시트([`docs/11`](../docs/11-interactive-cutaway-explainers-and-visual-qa.md))**.
- **실행 스크립트:** [`engineering_twin_models.py`](../skills/gait-robot-3d-engineering-builds/scripts/engineering_twin_models.py), [`ga_drawing_sheets_svg.py`](../skills/gait-robot-3d-engineering-builds/scripts/ga_drawing_sheets_svg.py), [`generate_3d_engineering_builds_studio.py`](../skills/gait-robot-3d-engineering-builds/scripts/generate_3d_engineering_builds_studio.py), [`subsystem_cutaway_explainer.py`](../skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py), [`explainer_qa_and_quote_verifier.py`](../skills/gait-robot-3d-engineering-builds/scripts/explainer_qa_and_quote_verifier.py)
- **검증 테스트:** [`test_3d_engineering_builds.py`](../skills/gait-robot-3d-engineering-builds/scripts/test_3d_engineering_builds.py) (12 Py), [`test_cutaway_explainer_and_qa.py`](../skills/gait-robot-3d-engineering-builds/scripts/test_cutaway_explainer_and_qa.py) (10 Py)

### 4.20 Skill 20 — `gait-robot-esp32-nrf-firmware`
- **진입 문서:** [`skills/gait-robot-esp32-nrf-firmware/SKILL.md`](../skills/gait-robot-esp32-nrf-firmware/SKILL.md)
- **트리거 및 범위:** Nordic `nRF54L15/5340/52840`(nRF Connect SDK / Zephyr + MCUboot A/B OTA) 및 Espressif `ESP32-C5/C6/S3`(ESP-IDF v5.x + FreeRTOS + NimBLE) 펌웨어 프로젝트, `56` UUID 레지스트리([`docs/09`](../docs/09-wearable-gait-robot-ble-gatt-specification.md)), LE Secure Connections(MITM), Zero-heap ISO C99 프로토콜/안전/OTA 헤더, Flutter BLE 클라이언트 SDK 생성.
- **실행 스크립트:** [`esp32_nrf_firmware_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/esp32_nrf_firmware_generator.py), [`wearable_ble_spec_generator.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/wearable_ble_spec_generator.py)
- **검증 테스트:** [`test_esp32_nrf_firmware.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/test_esp32_nrf_firmware.py), [`test_wearable_ble_spec.py`](../skills/gait-robot-esp32-nrf-firmware/scripts/test_wearable_ble_spec.py) (18 Py)

### 4.21 Skill 21 — `gait-robot-technical-drawings`
- **진입 문서:** [`skills/gait-robot-technical-drawings/SKILL.md`](../skills/gait-robot-technical-drawings/SKILL.md)
- **트리거 및 범위:** 3D B-Rep `.STEP` 어셈블리에서 OpenCASCADE `HLRBRep_Algo` 기반 **ISO 128 / ISO 5457 / ISO 7200** 흑백 멀티시트 제작 도면(GA, 해칭 단면, CNC/SLS 부품 상세, 분해 BOM, GD&T 끼워맞춤) `.SVG`/`.PDF`/`.PNG` 생성.
- **실행 스크립트:** [`iso_drawing_engine.py`](../skills/gait-robot-technical-drawings/scripts/iso_drawing_engine.py), [`occt_step_to_iso_drawings.py`](../skills/gait-robot-technical-drawings/scripts/occt_step_to_iso_drawings.py), [`length_adjuster_iso_drawing.py`](../skills/gait-robot-technical-drawings/scripts/length_adjuster_iso_drawing.py), [`mechanical_detail_primitives.py`](../skills/gait-robot-technical-drawings/scripts/mechanical_detail_primitives.py), [`generate_motor_gear_bearing_fastener_drawings.py`](../skills/gait-robot-technical-drawings/scripts/generate_motor_gear_bearing_fastener_drawings.py)
- **검증 테스트:** [`test_iso_drawing_engine.py`](../skills/gait-robot-technical-drawings/scripts/test_iso_drawing_engine.py), [`test_length_adjuster_iso_drawing.py`](../skills/gait-robot-technical-drawings/scripts/test_length_adjuster_iso_drawing.py), [`test_mechanical_detail_primitives.py`](../skills/gait-robot-technical-drawings/scripts/test_mechanical_detail_primitives.py) (13 Py)

### 4.22 Skill 22 — `gait-robot-assembly-guide`
- **진입 문서:** [`skills/gait-robot-assembly-guide/SKILL.md`](../skills/gait-robot-assembly-guide/SKILL.md)
- **트리거 및 범위:** 제조 BOM CSV / eBOM JSON을 현장용 **ISO 13485** 부품별 조립 작업표준서(WI), 키팅 검증표, Mermaid 의존성 DAG, 체결 토크/Loctite 스케줄, Poka-Yoke, ESD/갈바닉/배터리 최종 연결 불변 규칙, EOL QC 서명 시트로 자동 변환.
- **실행 스크립트:** [`assembly_guide_generator.py`](../skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py), [`factory_modular_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/factory_modular_assembly_sheet.py), [`pcb_enclosure_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/pcb_enclosure_assembly_sheet.py)
- **검증 테스트:** [`test_assembly_guide_generator.py`](../skills/gait-robot-assembly-guide/scripts/test_assembly_guide_generator.py), [`test_factory_modular_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/test_factory_modular_assembly_sheet.py), [`test_pcb_enclosure_assembly_sheet.py`](../skills/gait-robot-assembly-guide/scripts/test_pcb_enclosure_assembly_sheet.py) (13 Py)

### 4.23 Skill 23 — `gait-robot-comm-bus-signal-integrity`
- **진입 문서:** [`skills/gait-robot-comm-bus-signal-integrity/SKILL.md`](../skills/gait-robot-comm-bus-signal-integrity/SKILL.md)
- **트리거 및 범위:** `I2C`/`UART`/`SPI` 보드 외부 배선 시 RC 지연·그라운드 시프트·EMI 붕괴 물리를 정량 분석하고 `RS-422`/`BiSS-C`/`CAN-FD`/`EtherCAT` 거리·종단·오실로스코프 SI 검증을 수행.
- **실행 스크립트:** [`comm_bus_si_analyzer.py`](../skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py)
- **검증 테스트:** [`test_comm_bus_si_analyzer.py`](../skills/gait-robot-comm-bus-signal-integrity/scripts/test_comm_bus_si_analyzer.py) (8 Py)

### 4.24 Skill 24 — `gait-robot-thermal-stress-testing`
- **진입 문서:** [`skills/gait-robot-thermal-stress-testing/SKILL.md`](../skills/gait-robot-thermal-stress-testing/SKILL.md)
- **트리거 및 범위:** 6대 극한 발열·전기 스트레스 시나리오(`40°C` 연속 보행, `100 kg` 계단 버스트, 구속 `15 s`, `5×` STS 회생 펄스 등), 방열판/진공포팅/TIM/강제공랭 CFD 시뮬레이션, **IEC 60601-1** 피부온도 한계(`41°C`/`43°C`) 및 Zero-heap C99/C++20 열 폴드백·`500 ms` 스톨 워치독 생성.
- **실행 스크립트:** [`thermal_and_stress_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/thermal_and_stress_simulator.py), [`airflow_cfd_heatsink_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py)
- **검증 테스트:** [`test_thermal_and_stress_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/test_thermal_and_stress_simulator.py), [`test_airflow_cfd_heatsink_simulator.py`](../skills/gait-robot-thermal-stress-testing/scripts/test_airflow_cfd_heatsink_simulator.py) (13 Py)

### 4.25 Skill 25 — `gait-robot-emc-kc-certification`
- **진입 문서:** [`skills/gait-robot-emc-kc-certification/SKILL.md`](../skills/gait-robot-emc-kc-certification/SKILL.md)
- **트리거 및 범위:** **한국 KC(RRA/MFDS, KS C IEC 60601-1-2, KS C 9832/9811, KS X 3126)**, 미국 FCC, EU CE RED/MDR, 일본 MIC/TELEC, 중국 SRRC/YY 9706.102 전역 EMC/RF 회로·접지 설계, Y캡 누설전류(`≤ 100 µA NC`), `λ/20` 비아 펜스 및 실제 `.kicad_pcb` 감사.
- **실행 스크립트:** [`emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-emc-kc-certification/scripts/emc_kc_and_grounding_analyzer.py)
- **검증 테스트:** [`test_emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-emc-kc-certification/scripts/test_emc_kc_and_grounding_analyzer.py) (6 Py)

---

## 5. 마스터 검증 합격 기준 (Acceptance Gates)

| 게이트 | 검증 명령 | 합격 기준 |
| :--- | :--- | :--- |
| 구문 컴파일 | `python3 -m py_compile <all .py>` | **167개 추적 `.py` 파일**, 오류 `0` |
| Python 단위 테스트 | `python3 -m unittest discover -s skills/<id>/scripts -p "test_*.py" -v` | **25개 스킬 436/436 PASS** |
| TypeScript 브리지 | `bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test` | **6/6 PASS** |
| C++20/C99 라이브 컴파일 | `test_active_control.py`, `test_ros2_integration.py`, `test_generator.py`, `test_clinical_fsm_turning_and_recovery.py`, `test_gait_odometry.py`, `wireless_safety_bridge.h` (`clang++`/`clang` 존재 시) | `-Wall -Wextra -Werror` 통과 및 런타임 어서션 성공 |
| 매니페스트 & 링크 | JSON 파싱, `SKILL.md` frontmatter(25종), 상대 링크 검사, 로컬 홈 절대경로 무포함 | 깨진 링크 `0`, 모든 매니페스트 `version: 1.42.0` |

> **의료·규제 안내:** 본 명세서의 모든 산출물은 **교육·연구·시뮬레이션·초기 프로토타이핑 목적**입니다. 실제 인체 착용 및 상용화 전에는 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** 검증, IRB 임상시험 및 규제 당국(식약처/FDA/CE MDR) 인허가가 필수입니다.
