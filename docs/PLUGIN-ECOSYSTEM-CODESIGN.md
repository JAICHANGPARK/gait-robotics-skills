# 공식 Antigravity 로보틱스·CAD·Blender 플러그인 연계 Co-Design 가이드

본 문서는 이 리포지토리의 **18종 풀스택 보행 로봇 스킬**과 Antigravity 공식 마켓플레이스 **Robotics & CAD 플러그인 스위트**를 연결해 **병원용 재활치료 로봇**과 **일상 보행보조용 초경량 로봇(`< 3 kg`)**을 소프트웨어부터 하드웨어·검증까지 일관되게 개발하는 실전 파이프라인입니다.

---

## 1. End-to-End 7단계 풀스택 Co-Design 아키텍처

```text
[Stage 1] 임상/제품 요구사항 & 생체역학 정의
  └─ gait-robotics-algorithms (재활치료 vs 일상보조, Rancho 8단계, KPI/MCID 목표)
                         ▼
[Stage 2] 기구·구동기·일상 착용성 사이징
  ├─ gait-robot-design-blender (QDD/SEA/하모닉, Winter 인체 비례, URDF/MJCF)
  └─ gait-robot-lightweight-daily-wearable (<3kg 질량 예산, 보우덴 Capstan, <50 dBA UX)
                         ▼  (sizing_report.json, .urdf, .xml MJCF)
[Stage 3] 전장·FOC 드라이브·모듈형 PCB/모터드라이버·전장부(배터리/하네스/커넥터/E-Stop)·AFE 설계
  ├─ gait-robot-electronics-firmware (FOC 전류루프, 회생 초퍼, 2×MOPP/Type BF, CAN-FD/EtherCAT, 열/전력 예산)
  ├─ gait-robot-pcb-hardware-design (모듈형 PCB 분할, MOSFET/션트/게이트/DC-Link 사이징, IPC-2221, BOM/KiCad DRC/Ngspice .cir)
  ├─ gait-robot-electrical-system-harness (S×P 배터리/BMS/퓨즈, AWG 전압강하, 관절 하네스 8×OD, 키드 커넥터, 이중화 E-Stop/STO, IP42–IP54)
  └─ CAD and Simulation 플러그인 (KiCad/Ngspice 회로/DRC 검증)
                         ▼  (회로/전력/열 사양서, BOM, kicad_drc_rules.json, .cir, 하네스 컷리스트, 핀아웃, 단일선도)
[Stage 4] 정밀 B-Rep CAD · FEA · Blender 시각화 · 3D 프린팅
  ├─ CAD and Simulation 플러그인 (Build123d/FreeCAD/SolidWorks .STEP, CalculiX FEA, 라이브 3D 뷰어)
  ├─ Blender 플러그인 + gait-robot-design-blender (조립, Rancho 60프레임 애니메이션, STL/GLB)
  └─ Robotics Hardware Design 플러그인 (커프/브래킷 3D 프린팅 및 fail-early 간섭 점검)
                         ▼  (.step, .stl, .blend, 프린팅 체크리스트)
[Stage 5] 물리 시뮬레이션 · 인터랙티브 웹 시각화 · 시스템 식별 · Sim-to-Real RL 검증
  └─ gait-robot-interactive-simulator (HTML5 웹 시뮬레이터 + MuJoCo 4대 시나리오)
     + Robotics Simulation (MuJoCo) 플러그인 + gait-robotics-algorithms + 최소 센서 분류기
     (mujoco-studio, mujoco-audit, sysid-excitation, sim2real-gauntlet)
                         ▼  (검증된 제어기 & SafetyLimits)
[Stage 6] HIL 벤치 · 고장 주입 · ISO 14971 FMEA · 규제/임상 검증
  └─ gait-robot-validation-regulatory
     (다이나모미터 벤치 게이트, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera MCID 분석)
                         ▼  (auditable V&V gate report)
[Stage 7] 실물 브링업 · 안전 시험 · 데모 패키징
  └─ Robotics Planning & Control 플러그인 (브링업, 캘리브레이션, live REPL, 안전 규칙)
     + Robotics Overview 플러그인 (share-example 데모 번들)
```

---

## 2. 18종 도메인 스킬 + 공식 플러그인 역할 분담표

| 개발 영역 | 우선 사용할 스킬 / 플러그인 |
| :--- | :--- |
| 제어·위상추정·LIPM-MPC·AAN·RL/HiLO·안전 감독기 | **`gait-robotics-algorithms`** |
| **라그랑지안 CTC · 투명 모드 · DOB/ESO · HZD 베지어 · C++20/C99 코드생성** | **`gait-robot-active-control-software`** |
| **ROS 2 Jazzy/Humble `ros2_control` · Xacro · TF2 · MCAP · Gazebo/MuJoCo 브리지** | **`gait-robot-ros2-integration`** |
| 모터/감속기/배터리 사이징·Winter 비례·Blender `bpy`·URDF/MJCF | **`gait-robot-design-blender`** |
| FOC 드라이브·회생 초퍼·`2×MOPP`/Type BF 절연·CAN-FD/EtherCAT·MCU RTOS·sEMG AFE | **`gait-robot-electronics-firmware`** |
| **모듈형 PCB 설계·BLDC 모터드라이버 회로·IPC-2221·BOM·KiCad DRC·Ngspice `.cir`** | **`gait-robot-pcb-hardware-design`** |
| **전장부 설계·`S×P` 배터리/BMS/퓨즈·AWG 하네스·키드 커넥터·E-Stop/STO·3존 EMI·`IP42–IP54`** | **`gait-robot-electrical-system-harness`** |
| **`< 3 kg` 일상 보조·소프트 엑소슈트·보우덴 Capstan·최소 센서 5모드·BLE/OTA** | **`gait-robot-lightweight-daily-wearable`** |
| HIL 벤치·고장 주입·ISO 14971 FMEA·의료/일상 규제 트랙·IRB 임상/MCID 분석 | **`gait-robot-validation-regulatory`** |
| **오프라인 HTML5 웹 60 FPS 시뮬레이터·MuJoCo 3D/4대 시나리오 검증 런처** | **`gait-robot-interactive-simulator`** |
| **안전한 3계층 Edge AI/RL 예산·LLM 음성 JSON 도구 가드레일·SOAP 임상 리포트** | **`gait-robot-ai-llm-integration`** |
| 정밀 공차(`.STEP`)·FEA 응력·PCB/SPICE 시뮬레이션·라이브 뷰어 | **`CAD and Simulation` 플러그인** |
| 라이브 Blender MCP 조립·재질·보행 애니메이션·렌더 | **`Blender` 플러그인** |
| 3D 프린팅 커프·브래킷 조기 간섭 점검 | **`Robotics Hardware Design` 플러그인** |
| 실시간 MuJoCo 시뮬레이션·시스템 식별·GPU RL·외란 스트레스 테스트 | **`Robotics Simulation (MuJoCo)` 플러그인** |
| 실물 브링업·캘리브레이션·IK/플래닝·물리 안전 규칙 | **`Robotics Planning & Control` 플러그인** |
| 전체 스위트 라우팅·데모 패키징 | **`Robotics Overview` 플러그인** |
| **환자·치료사·IRB용 서브시스템 컷어웨이 해설서 & 시각/인용 QA** | **`gait-robot-3d-engineering-builds`** + 선택형 동반 스킬 **`boraiks/illustrate`** ([docs/11](./11-interactive-cutaway-explainers-and-visual-qa.md)) |

---

## 3. 대표 제품군별 실전 프롬프트 레시피

1. **초경량 일상 보행보조 고관절 로봇 (`~2.2 kg`, ISO 13482 트랙)**
   > `gait-robot-lightweight-daily-wearable`, `gait-robot-design-blender`, `gait-robot-electronics-firmware`를 조합해서 2.2 kg QDD 고관절 일상 보조기의 질량·소음(`< 50 dBA`)·CAN-FD 버스·FOC/열 예산과 최소 센서 5모드 분류기 설계를 검증해줘.

2. **완전마비(SCI AIS A/B) 병원/일상 자립균형 외골격 (IEC 80601-2-78 트랙)**
   > `gait-robot-design-blender`로 60:1 하모닉 사이징과 URDF/MJCF를 만들고, `gait-robot-electronics-firmware`로 12-DOF EtherCAT 버스·회생 제동 초퍼·유지 브레이크 전원을 검증한 뒤 `gait-robotics-algorithms`의 3D-LIPM/ICP/ZMP-MPC로 닫아줘.

3. **인체 적용 전 HIL 벤치 · FMEA · 임상 평가 게이트**
   > `gait-robot-validation-regulatory`를 사용해 ISO 14971 FMEA 위험표와 HIL 벤치 합격 기준을 점검하고, 뇌졸중 환자 전/후 10MWT·Robinson SI·MTC 데이터를 Perera MCID 기준으로 분석해줘.

---

## 3.5 선택형 동반 스킬 연동: `boraiks/illustrate` (서브시스템 컷어웨이 해설서)

엔지니어용 CAD/FEA가 아니라 **환자·보호자·치료사·IRB**에게 작동 원리를 쉽게 보여줘야 할 때는 Skill #19 내장 `subsystem_cutaway_explainer.py`와 함께 외부 오픈소스 스킬 **[`boraiks/illustrate`](https://github.com/boraiks/illustrate)**(MIT)를 병행 설치(`npx skills add boraiks/illustrate -a antigravity`)할 수 있습니다. 반드시 **서브시스템 단위**(`QDD 구동기`, `STO 브레이크`, `15S4P 배터리`, `FootGRF`, `보우덴 구동부`, `크로스롤러 베어링`)로 나눠 요청하며, 상세 규칙과 인용/시각 QA 워크플로우는 [`11-interactive-cutaway-explainers-and-visual-qa.md`](./11-interactive-cutaway-explainers-and-visual-qa.md)를 따릅니다.

---

## 4. 주의 및 규제 범위
본 가이드는 **연구·교육·시뮬레이션·프로토타이핑** 기준입니다. 실제 인체 적용 및 상용화 전에는 전용 B-Rep FEA, 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / ISO 13482** 검증, IRB 임상시험 및 규제 당국 인허가를 반드시 완료하세요.
