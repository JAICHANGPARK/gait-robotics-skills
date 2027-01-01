# Gait Robotics Skills — Always-Loaded Routing Constitution (`v1.50.0`)

이 문서는 **헤비(`HEAVY / TitanStride-H48`) · 노말(`NORMAL / EXO-12DOF`) · 라이트(`LIGHT / GaitLite-W1`) 및 신규 보행로봇 설계/수정/검수 요청** 시 에이전트가 **가장 먼저 자동으로 따라야 하는 최상위 라우팅 헌법**입니다. 모든 전역 안전 불변 규칙은 [rules/AGENTS.md](./rules/AGENTS.md) (**Rules 1–18**)에 정의되어 있습니다.

---

## 1. Mandatory First-Step & Final-Step Protocol

1. **신규 로봇 · 샘플 제작 · 전면 설계 요청 시 (FIRST STEP):**
   - 개별 스크립트를 임의로 작성하지 말고 반드시 [gait-robot-master-orchestrator](./skills/gait-robot-master-orchestrator/SKILL.md)의 `master_robot_orchestrator.py`를 먼저 실행해 단일 `robot_ssot_manifest.json` (SHA-256)을 생성합니다.
   - 지원 대표 프로파일: `heavy_48v_gait_assist` (`HEAVY`), `complete_sci_12dof` (`NORMAL`), `lightweight_daily_hip` (`LIGHT`), `stroke_hemiparesis_6dof`, `foot_drop_afo`, `parkinsons_fog_hip`, `cp_crouch_knee`.
2. **12-Point Mandatory Full-Stack Hardware Completeness Checklist (누락 금지):**
   - [ ] **3축 길이조절:** 허리(`pelvis`) + 허벅지(`thigh`) + 종아리(`shank`, 고관절 단독형은 허리+허벅지) 텔레스코핑 & 중립축(`Y`) 디텐트 핀
   - [ ] **정면(관상면) 일자 정렬:** 허벅지~종아리~발목 중심선 `|x_thigh - x_foot| ≤ 15 mm` (임상/헤비 발목 모멘트 암 `≤ 70 mm`)
   - [ ] **구동기 내부 물리 & 브레이크:** 고정자 적층 + 구리 코일 권선(`36s42p` 등), 로터, 감속기, 무전원 홀딩 브레이크(`≥ 48 V`/SCI)
   - [ ] **능동 냉각 & 팬 기구학:** `PA12-CF` 터치 세이프 슈라우드(`≤ 41/43°C`) + **팬 하우징 고정, 내부 임펠러 블레이드만 회전**
   - [ ] **케이블 관통홀 · 그로밋 · 외장 커버:** 배선 채널, `EPDM` 그로밋/스트레인 릴리프, 클리핑 `0`, `IP54`/`UL 94 V-0` 보호 커버
   - [ ] **인체 인터페이스 안전:** 곡면 `ISO 10993` 소프트 라이너(`≤ 4.27 kPa` 정적 Landis 한계), `ISO 13854` 협착 가드, `< 30 s` 탈의
   - [ ] **ECAD ↔ MCAD 정합성:** `0.0 mm³` 간섭, `solid_count == 1`, `H1..H4` 스탠드오프 정렬, `0` KiCad DRC/ERC error
   - [ ] **펌웨어 & 안전 헤더:** Zero-heap C99/C++20 (`cc -std=c99 -Wall -Wextra -Werror`)
   - [ ] **시뮬레이션 모델:** 양의 관성텐서 검증 완료 `.urdf` / MuJoCo `.xml`
   - [ ] **3D 프린팅 패키지:** 유효한 OPC `.3mf` 멀티플레이트 빌드팩
   - [ ] **제조 도면 & 조립 가이드:** 최신 길이조절·그로밋·브레이크·코일 주기 포함 JIS/ISO 도면 + 조립 가이드
   - [ ] **인간 승인 경계:** `release_dossier/PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`
3. **완료 선언 전 필수 게이트 (FINAL STEP — Red-Team Critic + Shift-Left):**
   - `uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py --robot-dir <dir> --strict --lang ko` → **`0 CRITICAL`**
   - `uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py` → **`15/15 PASS`**
   - 모든 Python 실행은 **`uv run python ...`** 사용 (Rule 12; 코어 스크립트는 순수 Python 3 표준 라이브러리만 top-level import).

---

## 2. 29-Skill KO/EN Intent-to-Skill Routing Table

### Group A — Software, Control, AI, Vision, RL & ROS 2 (6종)
| Skill | Key Triggers (KO / EN) |
| :--- | :--- |
| [gait-robotics-algorithms](./skills/gait-robotics-algorithms/SKILL.md) | 보행 알고리즘, FSM, EKF, LQR, MPC, 7-IMU 공간계, 이동거리/케이던스, 발 끌림, `gait control`, `LIPM`, `odometry` |
| [gait-robot-active-control-software](./skills/gait-robot-active-control-software/SKILL.md) | 능동제어, CTC, SE(3) 동역학, DOB/ADRC, HZD, C++20/C99 생성, `active control`, `inverse dynamics` |
| [gait-robot-ros2-integration](./skills/gait-robot-ros2-integration/SKILL.md) | ROS 2 패키지, `ros2_control`, QoS, URDF 통합, `ros2`, `jazzy`, `humble` |
| [gait-robot-vision-perception](./skills/gait-robot-vision-perception/SKILL.md) | 비전, RGB-D 카메라, 계단/경사로 인식, `vision`, `terrain`, `ToF` |
| [gait-robot-rl-sim2real](./skills/gait-robot-rl-sim2real/SKILL.md) | 강화학습, Sim-to-Real, 도메인 랜덤화, 정책 쉴드, `RL`, `policy shield` |
| [gait-robot-user-personalization-hilo](./skills/gait-robot-user-personalization-hilo/SKILL.md) | 사용자 맞춤, 개인화, 환자별 파라미터 최적화, HiLO, `Bayesian optimization`, `CMA-ES` |

### Group B — Mechanical Hardware, CAD/CAE, Materials, Drawings & Assembly (7종)
| Skill | Key Triggers (KO / EN) |
| :--- | :--- |
| [gait-robot-design-blender](./skills/gait-robot-design-blender/SKILL.md) | 기구 설계, 길이조절, 블렌더 3D, 조립 영상, STEP/GLB/STL/3MF, `actuator sizing`, `Blender`, `CAD`, `URDF/MJCF` |
| [gait-robot-bearings-motors-and-drivetrain](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) | 베어링, CRB, 모터, 감속기, 구리 코일, 브레이크, `drivetrain`, `THK RB`, `QDD` |
| [gait-robot-materials-and-components](./skills/gait-robot-materials-and-components/SKILL.md) | 소재 선정, 알루미늄 7075, 티타늄, CFRP, 피로 수명, 갈바닉 부식, `materials`, `fatigue`, `BOM sourcing` |
| [gait-robot-lightweight-daily-wearable](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) | 라이트 로봇, 일상용 경량, GaitLite-W1, `< 3 kg`, 보우덴 케이블, `lightweight wearable`, `soft exosuit` |
| [gait-robot-technical-drawings](./skills/gait-robot-technical-drawings/SKILL.md) | 2D 도면, 정투상, 단면도, ISO 128, JIS B 0001, DXF, `engineering drawings`, `PDF drawing pack` |
| [gait-robot-assembly-guide](./skills/gait-robot-assembly-guide/SKILL.md) | 조립 가이드, 작업지시서, WI, 볼트 체결 순서, 레고 매뉴얼, `assembly guide`, `kitting BOM` |
| [gait-robot-opensource-cad-cae-web3d](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) | 오픈소스 CAD/CAE, Build123d, FreeCAD, CalculiX, Web3D, `open-source stack` |

### Group C — Electronics, PCB, Power Harness, Signal Integrity & Thermal (4종)
| Skill | Key Triggers (KO / EN) |
| :--- | :--- |
| [gait-robot-pcb-hardware-design](./skills/gait-robot-pcb-hardware-design/SKILL.md) | 회로 설계, PCB, KiCad 10, 모터드라이버, 거버, BOM, `schematic`, `DRC/ERC`, `Gerber`, `IPC-2221` |
| [gait-robot-electrical-system-harness](./skills/gait-robot-electrical-system-harness/SKILL.md) | 전장부, 케이블 하네스, 배터리 팩, BMS, 퓨즈, E-Stop, `wiring harness`, `power tree`, `XT60/XT90` |
| [gait-robot-comm-bus-signal-integrity](./skills/gait-robot-comm-bus-signal-integrity/SKILL.md) | 통신 버스, 신호무결성, CAN-FD, EtherCAT, RS-485, 차동 임피던스, `signal integrity` |
| [gait-robot-thermal-stress-testing](./skills/gait-robot-thermal-stress-testing/SKILL.md) | 발열 시뮬레이션, 쿨링팬, 히트싱크, 온도센서, NTC/TMP117, `thermal`, `CFD`, `IEC 60601-1 41C` |

### Group D — Embedded Firmware, Wireless & RF/EMC Certification (4종)
| Skill | Key Triggers (KO / EN) |
| :--- | :--- |
| [gait-robot-electronics-firmware](./skills/gait-robot-electronics-firmware/SKILL.md) | 모터 펌웨어, FOC, 엔코더, 전류 루프, C99 드라이버, `FOC`, `MCU selection` |
| [gait-robot-esp32-nrf-firmware](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) | ESP32, nRF54/53/52, BLE GATT, 웨어러블 펌웨어, `Zephyr`, `ESP-IDF` |
| [gait-robot-wireless-ble-mobile-control](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | BLE, Wi-Fi, 안테나, RF PCB, 모바일 앱, openEMS, `Touchstone`, `smartphone control` |
| [gait-robot-emc-kc-certification](./skills/gait-robot-emc-kc-certification/SKILL.md) | 전파인증, KC, FCC, CE, EMC, EMI, ESD, 접지, `RF compliance`, `IEC 60601-1-2` |

### Group E — Simulation, Digital Twin, V&V, Regulatory, CM, Orchestrator & Red-Team Critic (8종)
| Skill | Key Triggers (KO / EN) |
| :--- | :--- |
| [gait-robot-interactive-simulator](./skills/gait-robot-interactive-simulator/SKILL.md) | 시뮬레이터, MuJoCo, MyoSuite 80근, HTML5 캔버스, `digital twin`, `pHRI` |
| [gait-robot-3d-engineering-builds](./skills/gait-robot-3d-engineering-builds/SKILL.md) | 3D 엔지니어링 스튜디오, 절개도 설명기, `cutaway explainer`, `offline WebGL` |
| [gait-robot-ai-llm-integration](./skills/gait-robot-ai-llm-integration/SKILL.md) | AI/LLM 통합, 음성 코파일럿, 가드레일, 임상 리포트, `LLM safety` |
| [gait-robot-validation-regulatory](./skills/gait-robot-validation-regulatory/SKILL.md) | V&V, FMEA, HIL 벤치, ISO 5363, 임상 결과 분석, `MCID`, `regulatory test` |
| [gait-robot-medical-certification](./skills/gait-robot-medical-certification/SKILL.md) | 의료기기 인증, 식약처 MFDS, FDA 510(k), EU MDR, ISO 13482/13849, `safety standards` |
| [gait-robot-iec62304-sw-lifecycle-cm](./skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) | IEC 62304, 소프트웨어 형상관리, SCM, SOUP, 추적성, `ISO 13485` |
| [gait-robot-master-orchestrator](./skills/gait-robot-master-orchestrator/SKILL.md) | 헤비/노말/라이트 로봇, 신규 로봇 전체 생성, SSOT, ASME V&V 40, Shift-Left, `end-to-end`, `orchestrator` |
| [gait-robot-adversarial-design-critic](./skills/gait-robot-adversarial-design-critic/SKILL.md) | **설계 비판, 비평, 설계 미스, 누락 검토, 레드팀, 적대적 감사, `red-team`, `flaw hunter`, `critic`** |
