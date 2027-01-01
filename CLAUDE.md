# Gait Robotics Skills — Always-Loaded Routing Constitution (`v1.51.0`)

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

## 2. 19-Skill KO/EN Intent-to-Skill Routing Table (`29 → 19` Lossless Consolidation)

### Group A — Software, Control, Vision, RL/AI & ROS 2 (4종)
| Skill | Absorbed | Key Triggers (KO / EN) |
| :--- | :--- | :--- |
| [gait-robotics-algorithms](./skills/gait-robotics-algorithms/SKILL.md) | `+ active-control-software`, `+ user-personalization-hilo` | 보행 알고리즘, FSM, EKF/LQR/MPC, 7-IMU 공간계, 이동거리/케이던스, 발 끌림, 능동제어, CTC, SE(3), DOB/ADRC, HZD, HiLO 개인화, `BO/CMA-ES` |
| [gait-robot-ros2-integration](./skills/gait-robot-ros2-integration/SKILL.md) | — | ROS 2 패키지, `ros2_control`, QoS, URDF 통합, `jazzy`, `humble` |
| [gait-robot-vision-perception](./skills/gait-robot-vision-perception/SKILL.md) | — | 비전, RGB-D 카메라, 계단/경사로 인식, `ToF`, `terrain` |
| [gait-robot-rl-sim2real](./skills/gait-robot-rl-sim2real/SKILL.md) | `+ ai-llm-integration` | 강화학습, Sim-to-Real, 정책 쉴드, Edge AI, LLM 음성 코파일럿, 가드레일, 임상 리포트 |

### Group B — Mechanical Hardware, Drivetrain, Materials, Drawings & Assembly (5종)
| Skill | Absorbed | Key Triggers (KO / EN) |
| :--- | :--- | :--- |
| [gait-robot-design-blender](./skills/gait-robot-design-blender/SKILL.md) | `+ bearings-motors-and-drivetrain` | 기구 설계, 길이조절, 블렌더 3D, 조립 영상, STEP/GLB/3MF, 베어링(CRB/THK), 모터 코일/브레이크, QDD 감속기 |
| [gait-robot-materials-and-components](./skills/gait-robot-materials-and-components/SKILL.md) | — | 소재 선정, 알루미늄 7075, 티타늄, CFRP, 피로 수명, 갈바닉 부식, 부품 소싱 BOM |
| [gait-robot-lightweight-daily-wearable](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) | — | 라이트 로봇, 일상용 경량, GaitLite-W1, `< 3 kg`, 보우덴 케이블, 소프트 엑소슈트 |
| [gait-robot-technical-drawings](./skills/gait-robot-technical-drawings/SKILL.md) | — | 2D 도면, 정투상, 단면도, ISO 128, JIS B 0001, DXF, PDF 도면팩 |
| [gait-robot-assembly-guide](./skills/gait-robot-assembly-guide/SKILL.md) | — | 조립 가이드, 작업지시서, WI, 볼트 체결 순서, 레고 매뉴얼, `kitting BOM` |

### Group C — Electronics, PCB, Power Harness, Bus SI & Thermal (3종)
| Skill | Absorbed | Key Triggers (KO / EN) |
| :--- | :--- | :--- |
| [gait-robot-pcb-hardware-design](./skills/gait-robot-pcb-hardware-design/SKILL.md) | — | 회로 설계, PCB, KiCad 10, 모터드라이버, 거버, BOM, `DRC/ERC`, `IPC-2221` |
| [gait-robot-electrical-system-harness](./skills/gait-robot-electrical-system-harness/SKILL.md) | `+ comm-bus-signal-integrity` | 전장부, 케이블 하네스, 그로밋, 배터리/BMS, 퓨즈, E-Stop, 통신 버스 SI(`CAN-FD/EtherCAT/RS-485`) |
| [gait-robot-thermal-stress-testing](./skills/gait-robot-thermal-stress-testing/SKILL.md) | — | 발열 시뮬레이션, 쿨링팬, 히트싱크, 온도센서(NTC/TMP117), CFD, `IEC 60601-1 41C` |

### Group D — Embedded Firmware, Wireless & RF/EMC Certification (2종)
| Skill | Absorbed | Key Triggers (KO / EN) |
| :--- | :--- | :--- |
| [gait-robot-electronics-firmware](./skills/gait-robot-electronics-firmware/SKILL.md) | — | 모터 펌웨어, FOC, 엔코더, 전류 루프, C99 드라이버, MCU 선정 |
| [gait-robot-wireless-ble-mobile-control](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) | `+ esp32-nrf-firmware`, `+ emc-kc-certification` | BLE/Wi-Fi, nRF54/ESP32(Zephyr/ESP-IDF), GATT, 안테나/RF PCB, openEMS, KC/FCC/CE/EMC/SAR 전파인증 |

### Group E — Simulation, 3D Digital Twin, Medical Cert, CM, Orchestrator & Red-Team Critic (5종)
| Skill | Absorbed | Key Triggers (KO / EN) |
| :--- | :--- | :--- |
| [gait-robot-interactive-simulator](./skills/gait-robot-interactive-simulator/SKILL.md) | `+ 3d-engineering-builds`, `+ opensource-cad-cae-web3d` | 시뮬레이터, MuJoCo, MyoSuite 80근, HTML5, 3D 스튜디오/절개도, 오픈소스 CAD/CAE/Web3D |
| [gait-robot-medical-certification](./skills/gait-robot-medical-certification/SKILL.md) | `+ validation-regulatory` | 의료기기 인증, MFDS/FDA/EU MDR, V&V, FMEA, HIL 벤치, ISO 5363/13482/13849/14971, MCID |
| [gait-robot-iec62304-sw-lifecycle-cm](./skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) | — | IEC 62304, 소프트웨어 형상관리, SCM, SOUP, 추적성, CycloneDX SBOM |
| [gait-robot-master-orchestrator](./skills/gait-robot-master-orchestrator/SKILL.md) | — | 헤비/노말/라이트 로봇, 신규 로봇 전체 생성, SSOT, ASME V&V 40, Shift-Left `SL-1..15` |
| [gait-robot-adversarial-design-critic](./skills/gait-robot-adversarial-design-critic/SKILL.md) | — | **설계 비판, 비평, 설계 미스, 누락 검토, 레드팀, 적대적 감사, `red-team`, `flaw hunter`** |
