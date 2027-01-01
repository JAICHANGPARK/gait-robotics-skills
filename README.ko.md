<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>병원용 재활치료 로봇 및 일상 보행보조용 초경량 로봇(&lt; 3 kg)을 위한 28종 풀스택 에이전트 스킬 플러그인 스위트</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.50.0-06B6D4?style=flat-square" alt="버전 v1.50.0" />
  <img src="https://img.shields.io/badge/skills-29%20Full--Stack-0EA5E9?style=flat-square" alt="29종 풀스택 스킬" />
  <img src="https://img.shields.io/badge/tests-723%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="723 Python + 6 TS 테스트" />
  <img src="https://img.shields.io/badge/PCBs-7%20Boards%20%C2%B7%201%2C034%20FPs%20%C2%B7%200%20DRC-8B5CF6?style=flat-square" alt="7종 PCB 1,034 FPs 0 DRC" />
  <img src="https://img.shields.io/badge/connectors-47%2F47%20Outward-14B8A6?style=flat-square" alt="47/47 외곽 커넥터" />
  <img src="https://img.shields.io/badge/3D%20Print-201%20Unique%20STLs%20%C2%B7%2029%203MF-F97316?style=flat-square" alt="201 고유 STL / 29 3MF 플레이트" />
  <img src="https://img.shields.io/badge/docs-26%20Guides%20%2B%20arXiv%20PDF-EC4899?style=flat-square" alt="26 딥리서치 + arXiv 논문 PDF" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT 라이선스" />
</p>

<p align="center">
  <a href="https://jaichangpark.github.io/gait-robotics-skills/">소개 페이지</a> ·
  <a href="./README.md">English</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">스킬 명세서</a> ·
  <a href="./docs/README.md">딥리서치 문서</a> ·
  <a href="./samples/README.md">샘플 로봇 (3종: HEAVY / NORMAL / LIGHT)</a> ·
  <a href="./CHANGELOG.md">변경 이력</a> ·
  <a href="./CONTRIBUTING.md">기여 가이드</a>
</p>

---

> **Google Antigravity**, **Claude Code**, **OpenAI Codex**에서 바로 활용할 수 있는 독립형 크로스 에이전트 플러그인 리포지토리입니다. **인식·능동 제어 알고리즘, C++20/C99 코드생성, ROS 2 `ros2_control`**부터 **기구/Blender CAD·URDF/MJCF**, **FOC 펌웨어·모듈형 PCB/모터드라이버(IPC-2221/KiCad/Ngspice)·시스템 전장부(배터리/하네스/커넥터/E-Stop)**, **초경량 일상 착용 UX**, **HIL/규제/임상 MCID 검증**까지 풀스택으로 다룹니다.

---

## 한눈에 보는 전체 산출물 — 3단계 레퍼런스 로봇 (`HEAVY` · `NORMAL` · `LIGHT`) & 실전 검증 패키지

> **3-Tier 라인업** — **`HEAVY` (`TitanStride-H48`)** [`heavy-48v-gait-assist/`](./samples/heavy-48v-gait-assist/) (`150 kg` 고하중, Rev 2.8 3축 길이조절) · **`NORMAL` (`EXO-12DOF`)** [`exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/) (`100 kg` 완전마비 재활) · **`LIGHT` (`GaitLite-W1`)** [`gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/) (`2.44 kg` 일상 보행보조) · [**3대 동시 조립 영상 (`45 s`)**](./samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4)

> **설계 → 회로 → 3D 프린트 → 도면 → 레고식 매뉴얼 → 배선 → 시뮬레이션 → 통합 관제 → 논문까지 모두 리포에 들어 있습니다** — [샘플 전체 보기](./samples/README.md) · [arXiv 프리프린트 논문 PDF](./docs/paper/main.pdf) · [딥리서치 27종](./docs/README.md) · [커넥터·케이블 구매 BOM (`docs/26`)](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) · [실시간 관제·발열 검증 (`docs/27`)](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) · [28종 스킬 매트릭스](#포함-스킬-28종-풀스택--5대-도메인-그룹-정렬) · [설치하기](#설치-방법-claude-code--openai-codex--google-antigravity).

| 산출물 레이어 | **`NORMAL` (`EXO-12DOF`)** ([`samples/exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/))<br/>병원용 완전마비 재활 (`100 kg` 환자 + `35.30 kg`) | **`LIGHT` (`GaitLite-W1`)** ([`samples/gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/))<br/>일상용 초경량 고관절 보조 (`2.44 kg`, 비체중지지) |
| :--- | :--- | :--- |
| **기구 CAD & IP54 케이스** | `ASM-100..500` 실물 OpenCASCADE B-Rep `.step`/`.stl`, 듀얼존 루버, IP54 `USB-C/microSD` 도어, `58.4 V` 충전독, 요추 `TMP117` 프로브 ([설계서](./docs/CAD_DESIGN_SPECIFICATION.ko.md)) | `234×92×36 mm` 단일 출력 `LW_104` 케이스, `LW_110B` IP54 TPU 플랩, 마이크로 루버, 플러시 `TMP117` ([설계서](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)) |
| **전 파츠 3D 프린트 팩 (`.stl`/`.3mf`)** | **고유 `120`종 / `125` STL · `.3MF` `22`판** (COTS `241`개 제외) ([출력 가이드](./samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) | **고유 `81`종 / `81` STL · `.3MF` `7`판** (COTS `114`개 제외) ([출력 가이드](./samples/gaitlite-w1-daily-wearable/cad/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) |
| **KiCad 10 + Kelvin PCB (`1,034 FPs` · `Rev 6.3`)** | **5종 (`703 FPs`)**: `PelvicHub-8L`(`239`, `LAN9252 DS00001909` + `H7 HSE/LSE` + `J_CUFF_FIT`) · `JointRing-6L`(`145`, `DRV8353RS SLVSES1` + `SDO` PU) · `Exo-BMS-Charger-4L`(`155`, `BQ76952 SLUSDU1`) · `FootGRF-4L`(`105`, `ADS1256 SBAS288` + `J_HEEL_CUP`) · `CrutchUI-2L`(`59`) — **`0/0 DRC · 7/7 ERC 0 · 5/5 발주 ZIP 완료`** | **2종 (`331 FPs`)**: `GaitLite-4L`(`275`, `+R_OSC_EXT` + `2ch FOC CSA` + `J_HMI_PANEL`) · `GaitLite-BMS-6S-4L`(`56`, `BQ76942 VC10-VC9`) — **`0/0 DRC · 7/7 ERC 0 · 2/2 발주 ZIP 완료`** |
| **버튼·리모콘 CAD & 실물 MuJoCo×C99 HIL (`Rev 5.4`)** | **`EXO-HMI-701`** 실물 B-Rep `.STEP`/`.STL`/JIS A1 ([도면](./assets/exo_hmi_remote_buttons_sheet.png)) · **[실물 MuJoCo 4.2.0 × C99 HIL GIF](./assets/demo_mujoco_c99_real_hil_closed_loop.gif)** (`91.2° 전도 → 2.97° 직립`, `3,211건` 차단, **`6/6` (`0x3F`) 게이트**, **`4,800/4,800` CRC-16**) · [`docs/27` 436B 취합+6게이트](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) · *단위테스트 보조 UI:* [`algorithm_simulation_lab.html`](./samples/exo-12dof-sci-rehab/sim/algorithm_simulation_lab.html) | **`GW1-HMI-701`** 실물 B-Rep `.STEP`/`.STL`/JIS A1 ([도면](./assets/gw1_hmi_remote_buttons_sheet.png)) · [`112B` 허브](./samples/gaitlite-w1-daily-wearable/firmware_control/gait_telemetry_hub.h) + [`6게이트 C99`](./samples/gaitlite-w1-daily-wearable/firmware_control/gait_sensor_health_gate.h) |
| **레고식 0→완성 매뉴얼 (2종 에디션)** | [**하이브리드 PDF**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Hybrid.pdf) · [**순수 CAD PDF**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Engineering.pdf) · [**플립북 HTML**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Flipbook.html) (`14` 스텝 / `9` 백) | [**하이브리드 PDF**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Hybrid.pdf) · [**순수 CAD PDF**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Engineering.pdf) · [**플립북 HTML**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Flipbook.html) (`12` 스텝 / `8` 백) |
| **케이블 · 커넥터 · 전압 흐름도** | `48 V 15S4P LiFePO4`, 8-레일 Power Tree, 실물 3D B-Rep 전압/전류 배선도, `JST-GH`/`XT60`/`CAT6A`/`TC2030` BOM ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) | `21.6 V 6S1P 21700`(`97.2 Wh`), 6-레일 Power Tree, 실물 3D B-Rep 전압/전류 배선도, `XT30`/`Phoenix`/`JST-GH` BOM ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) |
| **JIS/ISO 도면 & 현장 조립 가이드** | ISO 도면 8장 + 개별 부품 제작도 18종 + 모터↔프레임 록타이트 + **`160 PNs / 1,993 pcs`** WI ([조립 가이드](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md)) | ISO 도면 7장 + 개별 부품 제작도 12종 + 다리 프레임 실 B-Rep Rev 5.0 + **`51 PNs / 146 pcs`** WI ([조립 가이드](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md)) |
| **온도센서 · 저장장치 · 안전** | `TMP1075` + `TMP117`(`39.5/41.0°C ALERT→STO`) + `RT_FET` + `103AT` 권선 NTC, `microSD` 기본 + `DNP` `FRAM` ([`docs/23`](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) | `RT_FET_L/R` + `J_STATOR_NTC` + `TMP117` 피부(`ALERT→STO`), `microSD` 기본 + `DNP` `NAND/FRAM` ([`docs/23`](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) |
| **임상 시뮬레이션 & 컷어웨이 뷰어** | `1.00×` 실시간 MuJoCo + **`MyoSuite/MyoLegs` 80근육(`0.258 m/s`, Louie 2015)**, HTML5 웹 시뮬, [QDD 컷어웨이](./samples/exo-12dof-sci-rehab/hardware/illustrate/exo12dof_qdd_cutaway.html) ([`docs/25`](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md)) | `2-DOF` 고관절 보조 시뮬, Zero-Heap C++20/C99 + BLE 6.0 GATT, [컷어웨이 뷰어](./samples/gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html) |
| **오케스트레이터 & V&V 40 게이트** | **`21/21` 단계 · `10/10` 게이트 · `16/16` ASME V&V 40 코너 · PASS** ([도시에](./samples/exo-12dof-sci-rehab/release_dossier/ORCHESTRATION_SUMMARY.md)) | **`23/23` 단계 · `10/10` 게이트 · `16/16` ASME V&V 40 코너 · PASS** ([도시에](./samples/gaitlite-w1-daily-wearable/release_dossier/ORCHESTRATION_SUMMARY.md)) |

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
  <sub><strong>본 스킬 스위트로 이렇게 실제 제품급 3D 임상 시뮬레이션까지 구축할 수 있습니다</strong>: <strong>실제 Rev 6.1 OpenCASCADE B-Rep CAD 1:1 MuJoCo 탑재 (<code>ASM-100..500</code>, OBJ 73종)</strong> + <strong>양손 <code>CrutchUI-2L</code> 전완목발·임상 평행봉 손잡이</strong> + <strong><code>PEL-125</code> 치료사 그랩 핸들·<code>PEL-126</code> 천장 BWS D링</strong> + <strong>좌·우 물리치료사 보조 동행</strong> + 전체 임상 워크플로우(<strong>앉아서 착용 → 일어서기 → 스쿼트 근력훈련 → 앉기 → 임상 ZMP 4-로커 보행훈련</strong>: <code>48–51 spm</code> · 보폭 <code>41.1–41.3 cm</code> · 양발지지 <code>45–47%</code> · 슬관절 <code>58.4°</code> · 고관절 신전 <code>−13.8°</code> · 체간 기울기 <code>≤ 7.2°</code>) + 실시간 3D 궤적·GRF 그래프 (<a href="assets/demo_mujoco_3d_sim.gif"><strong>측면 3/4 평행봉·목발 보행 GIF</strong></a>).</sub>
</p>

<details>
<summary><strong>펼치기: 트레드밀 BWS · 좌우 휘청거림 스트레스 · 135.3 kg FOC 텔레메트리 GIF (3종)</strong></summary>

<p align="center">
  <img src="assets/demo_treadmill_bws_rehab.gif" alt="의료용 트레드밀 + 천장형 체중지지(BWS) 하네스 갠트리 (20% 하중 분산) · PEL-125 손잡이 & PEL-126 ISO 10535 D링 시뮬레이션" width="860" />
</p>
<p align="center">
  <sub><strong>의료용 재활 트레드밀 + 천장형 체중지지(BWS) 하네스 갠트리(<code>ZeroG / LiteGait</code>급)</strong>: 갈릴레이 무슬립 벨트 클릿, 양측 핸드레일·콘솔 비상정지, <strong><code>PEL-126</code> 단조 D링(<code>ISO 10535 ≥ 2,500 N</code>)</strong>에 실좌표로 체결된 오렌지 하네스 스트랩 및 <strong>내부 <code>PEL-101</code> 알루미늄 스파인에 직결된 <code>PEL-125</code> 치료사 스포터 핸들</strong>. <code>0% / 20% / 30%</code> 부분 하중 분산 + 펜듈럼 복원 검증 완료(<code>20% BWS: 201 N · GRF 802 N · 46–50 spm · 40.3–40.5 cm · 47–48% DS · 낙상 0회</code>). 경량 <code>GaitLite-W1</code>(<code>2.44 kg</code> 비체중지지)은 의도적으로 미적용합니다.</sub>
</p>

<p align="center">
  <img src="assets/demo_coronal_sway_stress_test.gif" alt="좌우 휘청거림(Coronal Sway) 및 극한 측면 외력 필드 스트레스 테스트 MuJoCo 3D 시뮬레이션" width="860" />
</p>
<p align="center">
  <sub><strong>좌우 휘청거림(Coronal Sway) &amp; 3단계 극한 필드 스트레스 테스트 (500 Hz MuJoCo)</strong>: 3막 연속 보행(<code>+95 N</code> 편측 기울임 → <code>±105–230 N</code> 좌우 비틀거림 → <code>+180 N</code> 충격 + <code>+75 Nm</code> 무릎 경련; <code>최대 롤 12.0° · 11걸음 · 낙상 0회</code>). <code>hip_roll/ankle_roll</code> 반력 토크 확대·횡방향 DOB·Capture-Point 발 벌림(<code>23→34.5 cm</code>)·Anti-Buckle·<code>CrutchUI-2L</code> 브레이싱 실측 한계: <strong>외골격 단독</strong> <code>+60–70 N PASS / ≥90 N 전도</code> · <strong>+목발</strong> <code>+60..260 N PASS (≤4.8°)</code> · <strong><code>PEL-126</code> 20% BWS</strong> <code>+160 N PASS / +220 N 캐치 (23.4°)</code> (<a href="assets/coronal_sway_field_stress_matrix.png"><strong>8-시나리오·3단계 스트레스 매트릭스 PNG</strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_full_load_135kg_motor_telemetry.gif" alt="135.30 kg 풀로드(100 kg 환자 + 35.3 kg Rev 6.1 외골격) 실시간 PMSM FOC 전류·전압·토크·제어 추종 오실로스코프 GIF" width="860" />
</p>
<p align="center">
  <sub><strong><code>135.30 kg</code> 풀로드 실물리 &amp; 실시간 FOC 모터 전류·전압·토크 텔레메트리 (<code>100 kg</code> 환자 + <code>35.3 kg</code> Rev 6.1 로봇 · 500 Hz MuJoCo)</strong>: 실시간 4채널 오실로스코프(<code>q_ref vs q_act</code> <strong><code>2.87°</code> RMS</strong> · 토크 <code>≤260 Nm</code> · FOC <code>Iq_pk 47.4 A</code> · <code>48 V 15S4P</code> 버스 <strong><code>44.5–48.01 V</code></strong> / <code>I_bus_pk 63.0 A</code> / <code>SVPWM 64.0%</code> / <strong><code>521 W · 1.88 h</code></strong>). 기존 소형 권선 병목(<code>qdd_9p75: 3,738 W · 102 A · 151.5% SVPWM · 37.5 V</code>)을 실측으로 적발하고 <code>clinical_24_1</code>(<code>24:1/20:1, 0.14/0.18 Ω</code>)로 교정 (<a href="assets/motor_voltage_current_torque_135kg.png"><strong>12관절 전압·전류·토크 리포트 PNG</strong></a>).</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_disorder_before_after_exo.gif" alt="4대 보행장애 Before(로봇 미착용) vs After(Rev 6.1 12-DOF 외골격 착용) MuJoCo 500 Hz 분할 시뮬레이션 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>4대 보행장애 Before/After 외골격 교정 (<code>500 Hz</code> MuJoCo · <code>1.00× 실시간</code> · 실시간 이동거리 바 &amp; ΔHUD · <code>175 cm / 75 kg / EU 41</code>)</strong>: 좌측 = 맨몸 환자(<strong>미착용</strong>), 우측 = 동일 환자 <strong>Rev 6.1 12-DOF 외골격 착용</strong>. <strong>완전마비(SCI)</strong> <code>전도 0.01 m / pelZ 0.47 m</code> → <strong><code>1.55 m / 0.89 m / 35.2 cm</code></strong> · <strong>뇌졸중(우측 편마비)</strong> <code>0.81 m / 16.0 cm / Clr 3.3 cm</code> → <strong><code>1.37 m / 33.2 cm / 5.8 cm</code></strong> · <strong>파킨슨 FOG</strong> <code>0.10 m / 1.9 cm</code> → <strong><code>1.69 m / 36.5 cm</code></strong> · <strong>근감소증</strong> <code>0.38 m / 7.9 cm</code> → <strong><code>1.34 m / 32.4 cm</code></strong> (<a href="assets/disorder_and_anthropometry_verification.png"><strong>4패널 실측 대시보드 PNG</strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_incomplete_sci_and_cp_crouch_before_after.gif" alt="불완전 마비(AIS C/D) & 뇌성마비 웅크림 보행(CP Crouch) Before vs After MuJoCo 500 Hz GIF" width="860" />
</p>
<p align="center">
  <sub><strong>신규 추가 임상 케이스 — 불완전 마비(AIS C/D) &amp; 뇌성마비 웅크림 보행(<code>500 Hz</code> MuJoCo · <code>1.00× 실시간</code>)</strong>: <strong>불완전 마비</strong> <code>0.09 m / pelZ 0.846 m / 1.9 cm</code> → <strong><code>1.56 m / 0.891 m / 33.4 cm / Clr 5.4 cm</code></strong> · <strong>뇌성마비(CP Crouch)</strong> <code>0.11 m / 웅크림 pelZ 0.787 m / 2.2 cm</code> → <strong><code>1.54 m / 직립 0.892 m (+10.5 cm) / 32.7 cm / Clr 5.4 cm</code></strong>.</sub>
</p>

<details>
<summary><strong>펼치기: 실제 임상 필드 보상(발끌림/골반보상) · 18근육 해부학 pHRI GIF (2종)</strong></summary>

<p align="center">
  <img src="assets/demo_clinical_field_compensations.gif" alt="실제 임상 필드 3대 시나리오: 완전마비 물리치료사 스포팅+천장 BWS 하네스 · 발 끌림/회선보행 · 허리/골반 보상 보행 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>실제 임상 필드 3대 시나리오 (<code>500 Hz</code> MuJoCo · <code>175 cm / 75 kg / EU 41</code>)</strong>: (1) <strong>완전마비(SCI)</strong> <code>0 Nm 주저앉음</code> → <strong>Rev 6.1 + 물리치료사 <code>PEL-125</code> 손잡이 스포팅(<code>3.9 N</code>) + 천장 <code>PEL-126</code> 20% BWS 하네스(<code>216 N</code>) + 목발</strong>(<code>39.7 cm · Roll 5.6°</code>); (2) <strong>발 끌림 · 회선보행</strong> <code>끌림 76% / 외측 10.8 cm / R-Clr 2.4 cm</code> → <strong><code>끌림 12% / 8.0 cm / 5.8 cm</code></strong>; (3) <strong>허리 · 골반 보상(Trendelenburg/Hip-Hiking)</strong> <code>Roll 11.7° / Yaw 10.3° / 8.0 cm</code> → <strong><code>Roll 6.6° / Yaw 5.1° / 37.0 cm</code></strong> (<a href="assets/clinical_field_compensations_verification.png"><strong>4패널 필드 대시보드 PNG</strong></a> · <a href="docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md"><strong>문헌·교훈 <code>docs/15</code></strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_anatomical_musculoskeletal_phri.gif" alt="실제 18근육 Rajagopal 해부학 Before(미착용) vs After(Rev 6.1 착용) & 강체 1축 vs ±15 mm ICR MuJoCo 500 Hz GIF" width="860" />
</p>
<p align="center">
  <sub><strong>실제 18근육 해부학 Before vs After &amp; 연조직 pHRI (<code>500 Hz</code> MuJoCo <code>4.2</code> · <code>1.00× 실시간</code> · Rajagopal 18근육)</strong>: <strong>Act 1 완전마비(SCI)</strong> <code>미착용 전도(0.01 m / pelZ 0.47 m)</code> → <strong><code>+Rev 6.1 1.67 m / pelZ 0.893 m / 36.5 cm</code></strong> · <strong>Act 2 경직성 뇌졸중(MAS 3)</strong> <code>0.61 m / 13.2 cm / Clr 3.8 cm</code> → <strong><code>1.18 m / 29.2 cm / Clr 6.0 cm / 24.4 kPa</code></strong> · <strong>Act 3 강체 1축 무릎 vs ±15 mm ICR</strong> <strong><code>41.3 kPa / 150.2 N (욕창 경고)</code></strong> → <strong><code>26.3 kPa (-36%) / 104.3 N (-31%)</code></strong> (<a href="assets/anatomical_musculoskeletal_phri_verification.png"><strong>4패널 해부학 PNG</strong></a> · <a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a>).</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_myosuite_80muscle_cosim.gif" alt="실제 80근육 MyoSuite / MyoLegs BEFORE(로봇 미착용) vs AFTER(우리 실물 B-Rep Rev 6.1 외골격) MuJoCo 3.17.0 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>실제 80근육 MyoSuite/MyoLegs × 우리 실물 OpenCASCADE B-Rep CAD (<code>ASM-100..500</code>, 73개 <code>.obj</code> · MuJoCo <code>3.17.0</code> · <code>1.00× 실시간 · 9.0 s · Fy=0 N</code> · 실물 모터 정격 <code>165/130/85 Nm</code>)</strong>: 좌측 = 맨몸 80근육 SCI 환자(<code>미착용, act=0.05</code>: <strong><code>1.18 m (0.132 m/s) · pelZ 0.754 m · 들림 3.2 cm · GRF 7.8% BW</code></strong>). 중앙 = 동일 환자가 <strong>우리 실물 B-Rep <code>Rev 6.1</code> 외골격 착용</strong>(<strong><code>pelZ 0.926 m (+17.2 cm) · 1.99 m (0.221 m/s) · 들림 8.7 cm · GRF 65.8% BW · H/K/A 165/93/58 Nm · 볼트 미끄럼 SF 1.54 · CFRP 피로 SF 3.00 PASS</code></strong>; 가상 BWS <code>34.4% BW</code>). (<a href="assets/myosuite_80muscle_all_disorders_dashboard.png"><strong>6질환 비교·역하중 안전율 6패널 대시보드 PNG</strong></a> · <a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a> · <a href="docs/25-clinical-gait-speed-credibility-and-realtime-validation.md"><strong><code>docs/25</code></strong></a>).</sub>
</p>

<details>
<summary><strong>추가 5종 80근육 MyoSuite/MyoLegs 보행장애 시뮬레이션 &amp; 역반력·볼트/CFRP 구조 검증 펼치기 (뇌졸중 · 뇌성마비 크라우치 · 파킨슨 FOG · 근감소증 · 하수족/트렌델렌부르크)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80muscle_all_disorders_dashboard.png" alt="6종 보행장애 80근육 MyoSuite/MyoLegs Before/After 및 역반력·볼트/CFRP 안전율 6패널 대시보드" width="860" />
</p>

| 보행장애 (`MyoLegs` 80근육, `1.00× 실시간`) | 미착용 (`NO ROBOT`) | 착용 후 (`OUR B-Rep Rev 6.1`, `≤165/130/85 Nm`) | 피크 `H/K/A` (Nm) | 최소 볼트 미끄럼 `SF` (`≥1.50`) | `THG-304` CFRP `10⁷` `SF` (`≥1.50`) | 가상 BWS 근사 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **완전마비 SCI (AIS A/B)** | `1.18 m · pelZ 0.75 m · 들림 3.2 cm · GRF 7.8%` | **`1.99 m (0.22 m/s) · 0.93 m · 8.7 cm · 65.8%`** | `165 / 93 / 58` | **`1.54` PASS** | **`3.00` PASS** | `34.4% BW` |
| **뇌졸중 우측 편마비** (경직 무릎+하수족) | `-1.31 m · pelZ 0.79 m · 우측 들림 0.0 cm · 무릎 0.5°` | **`+1.63 m (0.18 m/s) · 0.95 m · 9.0 cm · 69.4°`** | `165 / 128 / 85` | **`1.51` PASS** | **`3.17` PASS** | `23.8% BW` |
| **뇌성마비 크라우치 보행** (양측 햄스트링 경직) | `1.14 m · pelZ 0.60 m · 우측 무릎 104° · GRF 10.5%` | **`2.23 m (0.25 m/s) · 0.91 m · 11.5–72° · 60.0%`** | `165 / 126 / 54` | **`1.54` PASS** | **`3.04` PASS** | `39.9% BW` |
| **파킨슨 FOG** (`3.2–6.2 s` 동결+`6 Hz` 진전) | `0.80 m · pelZ 0.76 m · 근활성 61% 스파이크` | **`1.11 m (0.12 m/s) · 0.93 m · 동결 해제 · 66.7%`** | `165 / 130 / 85` | **`1.51` PASS** | **`2.61` PASS** | `33.4% BW` |
| **노인성 근감소증** (`Act 1/2`, 전신 근력 저하) | `1.70 m · pelZ 0.67 m · 들림 2.6 cm · GRF 9.7%` | **`1.80 m (0.27 m/s) · 0.93 m · 9.9 cm · 68.0%`** | `165 / 95 / 55` | **`1.54` PASS** | **`2.56` PASS** | `31.9% BW` |
| **우측 하수족 · 트렌델렌부르크** (`Act 2/2`) | `0.60 m · pelZ 0.77 m · 골반 롤 15.4° · GRF 30.5%` | **`1.38 m (0.21 m/s) · 0.93 m · 롤 2.1° (-86%)`** | `165 / 106 / 85` | **`1.51` PASS** | **`3.33` PASS** | `32.6% BW` |

<p align="center">
  <img src="assets/demo_myosuite_80m_stroke_hemiplegia.gif" alt="80근육 MyoSuite 뇌졸중 우측 편마비 및 경직성 하수족 Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_cp_crouch.gif" alt="80근육 MyoSuite 뇌성마비 크라우치 보행 Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_parkinsons_fog.gif" alt="80근육 MyoSuite 파킨슨병 강직 및 보행동결(FOG) Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_sarcopenia_footdrop.gif" alt="80근육 MyoSuite 노인성 근감소증 및 우측 하수족·트렌델렌부르크 2-Act Before vs After GIF" width="840" />
</p>

<sub><em>물리 투명성 고지:</em> 모든 <code>+EXO</code> 실행은 <code>500 Hz</code> 매 스텝 <code>mujoco.mj_rnePostConstraint</code>로 링크 내부 역반력(<code>cfrc_int</code>)을 추출해 실물 모터 정격(<code>165/130/85 Nm</code>), <code>MAT-02/04/06</code> 볼트 마찰 미끄럼(VDI 2230, <code>SF≥1.50</code>)+다웰 전단 백업, <code>THG-304/SHK-404</code> CFRP 10⁷ 피로 한계를 검증합니다. <code>MyoLegs</code> 씬에는 물리 목발이 없어 천장 BWS 하네스 근사 지지력(<code>23.8–39.9% BW</code>)이 병행 적용되었습니다.</sub>

</details>

<details>
<summary><strong>신규: 병원 재활 3단 보조(천장 BWS · 후방/측면 물리치료사 · 목발) &amp; 실시간 7-IMU 3D 공간 좌표계 추정 (<code>docs/30</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_hospital_rehab_assist_dashboard.png" alt="병원 재활 보조 4패널 하중 분담 및 구조 안전율 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif" alt="80근육 완전마비 SCI — 천장 BWS PEL-126 + 후방 물리치료사 PEL-125" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_side_pt_stroke.gif" alt="80근육 뇌졸중 우측 편마비 — 천장 BWS + 측면 물리치료사 BLE 리모콘" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_3tier_progression.gif" alt="80근육 3-Act 병원 재활 보조 전환 — BWS + 후방PT + 측면PT + CrutchUI-2L" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_7imu_spatial_frame_estimation.gif" alt="실시간 7-IMU(허리1·골반좌우2·무릎좌우2·발목좌우2) 3D 공간 좌표계 추정 MuJoCo 3.17.0 GIF" width="840" />
</p>

<sub><strong>실시간 7-IMU <code>EXO_7IMU_LOGICAL</code> × 실제 <code>MultiImuSpatialEstimator</code> (<code>MuJoCo 3.17.0</code> 내 <code>100 Hz</code> 융합):</strong> <code>GT 1.985 m vs Est 2.000 m</code> (<strong><code>ODOM RMSE 1.38 cm</code></strong>) · <strong><code>무릎 RMSE 1.12°</code></strong> · <code>BMM350</code> 모터 EMI 게이팅(<strong><code>518 수용 / 190 차단 &gt;15 A</code></strong>) · <code>Yaw 불확실성 2.87°</code>. 상세 문서: <a href="docs/30-myosuite-80muscle-hospital-rehab-bws-pt-crutch-cosim.md"><strong><code>docs/30</code></strong></a>.</sub>

</details>

<details>
<summary><strong>신규: <code>100 kg</code> 완전마비 토크 한계(<code>NO ROBOT | 165 M5 | 200 M6</code>, Real B-Rep CAD) &amp; 80-근육 커프 밀착도 스윕 (<code>docs/31</code>)</strong></summary>

<p align="center">
  <img src="assets/100kg_sci_torque_envelope_dashboard.png" alt="100 kg 완전마비 토크 한계 4패널 대시보드" width="840" /><br/>
  <img src="assets/demo_100kg_sci_torque_envelope_stress_test.gif" alt="100 kg 완전마비 3패널 토크 한계 테스트: NO ROBOT vs 165/130 M5 vs 200/180 M6" width="840" /><br/>
  <img src="assets/myosuite_80m_cuff_tightness_sweep_dashboard.png" alt="80근육 커프 밀착도 5단계 스윕 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_tight_vs_loose_cuff.gif" alt="80근육 3패널 커프 밀착 테스트: NO ROBOT vs 헐거운 커프 vs 밀착 커프(캠-래칫)" width="840" />
</p>

<sub><strong>3-패널 재검증 결과 (<code>docs/31</code>):</strong> 두 GIF 모두 <strong>왼쪽(1번)이 <code>NO ROBOT</code>(미착용)</strong>입니다. 실제 Rev 6.1 B-Rep CAD(<code>135.30 kg</code>) 기준 평지 보행·<code>8°</code> 경사로(<code>20% BWS</code>)는 양 체급 모두 <strong>PASS</strong>(<code>165 M5 SF 1.54</code> / <code>200 M6 SF 2.03</code>), 무보조 기립·<code>16 cm</code> 계단은 <code>200/180/110 (M6)</code>만 <strong>PASS</strong>하며 <code>165/130/85 (M5)</code>는 <code>+25%</code> 목발 / <code>+30%</code> 난간 보조 시 <strong>PASS</strong>합니다. 칼라 구속 커프 스윕(<code>14.6–90.9 mm</code> 슬립, 공중 분리 제거): <code>TIGHT_CLINICAL (캠-래칫 100%)</code>만 <strong>PASS</strong>(<code>9.8 cm, 14.6 mm, pelZ 0.929 m</code>)하며 느슨해지면 골반이 <code>0.856 m</code>로 처지고 GRF가 <code>67.4%→31.4% BW</code>로 급감합니다.</sub>

</details>

<details>
<summary><strong>신규: 80-근육 불완전마비(<code>AIS C/D</code>) AAN 협조제어 &amp; C99 루즈 커프 안전정지 인터록 (<code>docs/32</code> · Rev 6.2 C-아치)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_incomplete_sci_aan_dashboard.png" alt="불완전마비 AIS C/D AAN vs 강제 위치제어 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_incomplete_sci_aan.gif" alt="80근육 불완전마비 AIS C/D: NO ROBOT vs 강제 위치제어 vs AAN 협조제어 GIF" width="840" /><br/>
  <img src="assets/myosuite_80m_cuff_slip_interlock_dashboard.png" alt="80근육 루즈 커프 고장 인터록 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_cuff_slip_interlock.gif" alt="80근육 커프 슬립 인터록: NO ROBOT vs 미감지 vs FSR+IMU 안전정지 GIF" width="840" />
</p>

<sub><strong><code>6/6</code> AAN PASS &amp; C99 패리티 (<code>docs/32</code>):</strong> 두 GIF 모두 <strong>왼쪽(1번)이 <code>NO ROBOT</code></strong>이며 <strong>Rev 6.2 <code>PEL-102B</code> 95 mm 전방 C-아치 CAD</strong>가 적용되었습니다. 불완전마비(<code>우 28% / 좌 42%</code>): AAN 협조제어는 <strong><code>2.18 m (+114%)</code></strong> 보행, 단위거리 에너지 <strong><code>1,908→811 J/m (−57.5%)</code></strong> 절감, 자발 기여율 <strong><code>43.8%→56.5%</code></strong> 향상을 달성했습니다. 루즈 커프 인터록(<code>cuff_fit_safety_interlock.h</code>, Zero-Heap C99): <code>t=3.60 s</code> 이완 고장을 <strong><code>196.0 ms</code></strong> 내 감지해 직립 <code>SAFE_HOLD</code> 진입(<code>각도 슬립 2.2°→1.2°</code>, <code>토크 배율 ≤ 1.0×</code>).</sub>

</details>

<details>
<summary><strong>신규: 마비 환자 신발 착용 발 센서 복원력 (<code>docs/33</code>) &amp; 클린룸 독자 설계·지식재산권 가이드 (<code>docs/34</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_paralytic_shoe_contact_dashboard.png" alt="80근육 마비 환자 신발 착용 발 센서 복원력 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_paralytic_shoe_contact.gif" alt="80근육 마비 환자 신발 착용 발 센서 테스트: NO ROBOT vs 기존 센서 vs 마비·신발 대응 GIF" width="840" />
</p>

<sub><strong>마비 환자 신발 착용 발 센서 복원력 (<code>docs/33</code> · Zero-Heap C99 <code>paralytic_shoe_foot_contact.h</code>):</strong> 실물 MuJoCo <code>3.17.0 mj_contactForce</code> × 80근육 <code>MyoLegs</code> × Rev 6.2 C-아치 (<code>30% BWS</code> + <code>38 N</code> 신발·캠-래칫 스트랩 예압 + <code>70%</code> EVA 충격 감쇠 + <code>t=5.5–7.0 s</code> 신발 내 뒤꿈치 들림 고장). <strong>기존 일반 센서:</strong> 정확도 <code>97.03%</code> / 유각기 오인식 <code>6.21%</code> / 전환 트리거 <code>134</code>회. <strong>마비·신발 대응 모드(자동 영점 보정):</strong> <strong>정확도 <code>99.35%</code> / 유각기 오인식 <code>0.0%</code> / 전환 트리거 <code>269</code>회(<code>2.0×</code>) / 뒤꿈치 들림 감지 <code>100.0%</code></strong>.</sub><br/>
<sub><strong>클린룸 독자 설계 &amp; IP 위생 감사 (<code>docs/34</code>):</strong> 자동 감사기 <a href="skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py"><code>ip_cleanroom_auditor.py</code></a>가 비규제 스킬·CAD B-Rep·펌웨어 헤더 내 경쟁 시제품 모방 표현 및 특허 결속 상표를 차단합니다(범용 공학 용어: <em>캠-래칫 래더 스트랩</em>, <em>트윈탭 퀵릴리즈 버클</em>, <em>후크-앤-루프 스트랩</em>). <em>※ 엔지니어링 IP 위생 도구이며, 상용화 전 변리사의 정식 FTO(침해 방지 조사)를 대체하지 않습니다.</em></sub>

</details>

<details>
<summary><strong>신규: Rev 6.3 마스터 통합 정비 — 9개 교차 도메인 수정 &amp; 발 센서 단선 폴백 (<code>docs/35</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_foot_sensor_failure_fallback_dashboard.png" alt="80근육 발 센서 채터링 및 케이블 단선 생존 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_foot_sensor_failure_fallback.gif" alt="80근육 발 센서 단선 폴백: BARE_SCI vs 기존 로직 vs 상부다리 무센서 폴백 GIF" width="840" />
</p>

<sub><strong>Rev 6.3 전체 7종 PCB·5종 B-Rep·28개 스킬 통합 인증 (<code>docs/35</code>):</strong> A그룹 8건 + 9번 발 센서 고장 대응 일괄 완료 — <strong><code>7/7</code> PCB DRC <code>err=0/unc=0</code> · ERC <code>0</code> (<code>1,034</code> 소자 동기화)</strong>, <strong><code>7/7</code> <code>PCB↔SCH</code>·모듈 구역화 통과</strong>, 정밀 <strong><code>23.00:1</code> Wolfrom 복합 유성감속기 + <code>6× M6 Gr 12.9</code> + <code>QDD-225B</code> 수동 브레이크 해제 레버</strong>, <strong><code>PEL-127</code> IP54 ePTFE 벤트 + <code>PEL-128/129</code> 요추 열차단·후방 배기</strong>, <strong><code>J_HEEL_CUP</code> (<code>FootGRF-4L</code>) + <code>J_CUFF_FIT</code> (<code>PelvicHub-8L</code>)</strong>, <strong>커프 정적 <code>2.5–4.2 kPa</code> / 보행 피크 <code>≤ 25 kPa</code> 기준 일원화</strong>, <strong><code>EXO</code> 3DP 팩(<code>134</code>부품·<code>139</code>개 수밀 STL)</strong>. 실물 MuJoCo <code>3.17.0</code> 단선 시뮬: <strong>고장 후 정확도 <code>96.0%</code> (기존 <code>80.11%</code> 대비 <code>+15.89%p</code>) / 채터링 감지 <code>8.0 ms</code> / 속도 <code>0.75×</code> 감속</strong>. <em>※ 디지털 검증 결과이며, 임상·상용화 전 실물 FEA, IEC 60601-1 / 80601-2-78 공인시험, ISO 10993 및 변리사 FTO가 필수입니다.</em></sub>

</details>

> **Shift-Left 엔지니어링 게이트 (`Rev 6.5` · [`docs/36`](docs/36-shift-left-cross-domain-verification-architecture.md)):** `uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py` 또는 `bash scripts/install_shift_left_hooks.sh` (`.git/hooks/pre-commit` 자동 실행)로 `~3 s` 내 **10개 교차 도메인 계약 게이트**(`CAD↔eBOM↔3DP`, `Firmware↔PCB`·DRC, `2×MOPP` keepout 패드 여유, 임상 커프 압력 한계 `≤ 4.27 kPa`, C99 `-Werror`, IP 클린룸, 상대 경로 이식성, Markdown 링크 무결성, Python AST 버그 위생, **7원칙 보행 생체역학 자연스러움**)를 설계·라우팅 전·커밋 전·CI 단계에서 즉시 차단합니다.

<details>
<summary><strong>신규: 보행 동작 자연스러움 7원칙 — Hybrid IK/FK·역회전·3분절 팔 후속 움직임 (<code>docs/37</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_natural_gait_biomechanics_dashboard.png" alt="80근육 MyoLegs 7원칙 보행 자연스러움 대시보드" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_natural_gait_biomechanics.gif" alt="80근육 MyoLegs 기존 동작 vs 7원칙 생체역학 보행 GIF" width="840" />
</p>

<sub><strong>7원칙 보행 리얼리즘 (<code>docs/37</code> · <code>SL-10</code> 게이트 · 전체 <code>15/15</code> MyoLegs GIF 재렌더링 완료):</strong> 3패널 실물 MuJoCo <code>3.17.0 × MyoLegs</code> (<code>1.00×</code>): <strong>1. 로봇 미착용(완전마비)</strong> <code>pelZ = 0.650 m</code> 무릎 붕괴 vs <strong>2. +EXO 기존(경직 상체)</strong> <code>pelZ = 0.932 m</code> (흉추 <code>0.3°</code>/목 <code>0.0°</code>/손목 <code>0.1°</code>) vs <strong>3. +EXO 7원칙</strong> <code>pelZ = 0.932 m</code> (흉추 <code>1.4°</code>, 목 VOR <code>4.1°</code>, 팔꿈치 <code>8.9°</code>, 손목 <code>15.0°</code>). <strong><code>SL-10</code> (<code>6/6</code> 프로필 PASS):</strong> <strong>미끄러짐 <code>0.00 mm</code> (기존 <code>455.5 mm</code>) / ROM 위반 <code>0</code> / <code>r = -0.988</code> / 머리 RMS <code>0.38–0.70°</code> / 팔 지연 <code>21° / 36–42°</code> / 루프 오차 <code>≤ 0.204°</code></strong>.</sub>

</details>

### 실물 MuJoCo 4.2.0 × 네이티브 컴파일 C99 바이너리 폐루프 HIL (`Rev 5.4`)

> **정직한 정정 안내:** 기존에 단순 수식(`sin()`/`exp()`)으로 그렸던 합성 2D GIF 5종은 모두 삭제했습니다. 앞으로는 **실제 MuJoCo 3D 물리엔진(`mj_step`) + 실제 `clang` 컴파일 바이너리**가 연동된 검증 결과만 라이브 GIF로 게시합니다. ([`algorithm_simulation_lab.html`](./samples/exo-12dof-sci-rehab/sim/algorithm_simulation_lab.html), [`sensor_mcu_hil_simulator.html`](./samples/exo-12dof-sci-rehab/sim/sensor_mcu_hil_simulator.html)는 교육·단위테스트용 경량 도구로만 구분 표기합니다.)

<p align="center">
  <img src="assets/demo_mujoco_c99_real_hil_closed_loop.gif" alt="실물 MuJoCo 4.2.0 3D 물리 × clang 컴파일 C99 바이너리 폐루프 HIL 검증 GIF" width="860" />
</p>
<p align="center">
  <img src="assets/demo_hmi_3mode_operator_control.gif" alt="3대 HMI 조작 주체 실물 500 Hz MuJoCo 3D 시뮬레이션: 후방 치료사 백팩 F_PANEL · 측면 무선 리모콘 BLE 6.0 · 환자 크러치 CrutchUI-2L" width="860" />
</p>
<p align="center">
  <sub><strong>3대 HMI 조작 주체 실물 <code>500 Hz</code> MuJoCo 시뮬레이션 (<code>1.00× 실시간</code> · 실물 B-Rep <code>Rev 6.1</code> · <code>3/3</code> 전 Act 무전도 <code>fell=False</code>)</strong>: (1) <strong>후방 물리치료사 — 백팩 손잡이 <code>PEL-125</code> &amp; <code>F_PANEL</code> (<code>J_HMI_PANEL 8P GPIO &lt;0.1 ms</code>)</strong> (<code>[WALK] → [ASSIST+ 110%] → [120%]</code>, <strong><code>2.04 m</code></strong>); (2) <strong>측면 물리치료사 — 무선 리모콘 (<code>EXO-HMI-701B BLE 6.0</code>)</strong> (<code>LOCK</code> 오동작 차단 확인 → <code>[UNLOCK] → [WALK] → [ASSIST+ 115%]</code>, <strong><code>1.21 m</code></strong>); (3) <strong>보행자 자가 조작 — <code>CrutchUI-2L</code> 엄지 버튼 (<code>RS-485 &lt;0.8 ms</code>)</strong> (독립 <code>[SIT]</code> 벤치 착석 <code>0.585 m</code> → <code>[STAND] 0.959 m</code> → <code>[WALK]</code>, <strong><code>0.33 m</code></strong>).</sub>
</p>
<p align="center">
  <sub><strong>실물 MuJoCo 4.2.0 × 네이티브 <code>clang -std=c99 -Werror</code> 폐루프 HIL (<code>mujoco_c99_closed_loop_hil.py</code> · <code>1.00× REAL-TIME · 4,800 mj_step @ 1 kHz</code>)</strong>: 실제 <a href="./samples/exo-12dof-sci-rehab/software/gait_sensor_health_gate.h"><code>gait_sensor_health_gate.h</code></a> + <a href="./samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h"><code>gait_telemetry_hub.h</code></a>(<code>436 B</code> exact)를 공유 라이브러리로 컴파일해 매 <code>1 ms</code> 물리 스텝마다 <code>ctypes</code>로 호출했습니다. 동일 고장 주입(<strong>전체 <code>6/6</code> 게이트 <code>0x3F</code>:</strong> <code>CRC +1.4 rad · STALE 10 ms · RANGE +2.6 rad · STUCK 400 ms · XCHECK 0.22 rad · 20 kHz PWM EMI</code>) 시 <strong>Gate OFF는 실제 전도(<code>91.18° · z=0.066 m · 70.0 Nm 포화</code>)</strong>, <strong>C99 Gate ON은 안정 직립 유지(<code>2.97° · z=0.938 m · 6.6 Nm · 3,211건 차단 · 4,800/4,800 CRC-16 검증</code>)</strong>.</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="실제 OpenCASCADE B-Rep ASM-200A 중공축 QDD 액추에이터(108 솔리드), 크로스롤러 베어링, 2단 9.75:1 유성기어 & FOC 드라이버" width="840" />
</p>
<p align="center">
  <sub><strong>실제 B-Rep 중공축 QDD 액추에이터 (<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR)</strong>: <strong>유효 솔리드 <code>108</code>개</strong>(냉각핀 <code>24</code> · <code>OD94 / THK RB6013</code> STEP=<code>ASM-200B</code>, Rev 6.0 eBOM <code>ASM-200A</code>는 <code>THK RB8016</code> · <code>2단 9.75:1</code> 유성기어 · <code>PCD52</code> <code>M5</code> 플랜지+<code>Ø4</code> 다웰 · <code>2× Ti-6Al-4V</code> ROM 스톱 · <code>24 V</code> 브레이크 · <code>JointRing-6L</code> · PC/ABS 쉘+EPDM O-링) + <strong>40 kHz SVPWM</strong> · <strong>Faraday 스너버</strong>(<code>65.0 V &lt; 85 V</code>).</sub>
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
  <sub><strong>[KiCad 10.0.9 + Kelvin v0.2.6 Rev 6.3 공식 실리콘 핀아웃 & 양산 발주 감사 완료 — 7종 보드 / <code>1,034</code> FPs · <code>47/47</code> 외곽 커넥터 · <code>7/7</code> 발주 ZIP 최신화]</strong> <code>GaitLite-4L</code>(275 FPs) · <code>GaitLite-BMS-6S</code>(56 FPs) · <code>PelvicHub-8L</code>(239 FPs, 2,079 trk) · <code>Exo-BMS-Charger-4L</code>(155 FPs, 1,436 trk) · <code>JointRing-6L</code>(145 FPs, 1,260 trk) · <code>FootGRF-4L</code>(105 FPs, 807 trk) · <code>CrutchUI-2L</code>(59 FPs, 337 trk) — <strong>전 7종 DRC <code>0/0</code> · 7/7 15구역 <code>.kicad_sch</code> ERC <code>0</code> · 미매핑 BOM <code>0</code>건 · 단일핀 넷 <code>0</code>건</strong> (<a href="./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md">종합 감사 보고서</a> · <a href="./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md">케이블 BOM</a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="개별 회로 기판 클로즈업 투어: PelvicHub-8L · JointRing-6L · FootGRF-4L · CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>보드별 단독 클로즈업 투어 (KiCad 9 스타일 2D 패드·푸어·드릴 + 솔로 Blender 3D)</strong>: <code>PelvicHub-8L</code>(<code>799</code> 배선, <code>72</code> caps, <code>2× TC2030</code>) · <code>JointRing-6L</code>(<code>942</code> 배선, <code>56</code> caps, <code>Ø26 mm</code> 중공홀) · <code>FootGRF-4L</code>(<code>208</code> 배선, <code>20</code> caps) · <code>CrutchUI-2L</code>(<code>63</code> 배선, <code>5</code> caps).</sub>
</p>

### 전 7종 보드 공식 KiCad 10 회로도 (Rev 3.3 · Apple Matte Black + ENIG · `883 FPs` · `ERC 0 Error`)

> 종합 감사 보고서: [PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) · 배터리/BMS/충전 설계서: [BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · 전장부: [ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · 통신 SI: [COMM_BUS_AND_HARNESS_SPEC.ko.md](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · **커넥터 방향·매칭 케이블 BOM (`39/39` 외곽):** [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)

<p align="center">
  <img src="assets/exo_joint_ring_6l_kelvin_studio.png" alt="JointRing-6L 실제 중공 관절 모터드라이버 6L 2oz/1oz 3D PCB (116 FPs, OD94/ID26, RT_FET, J_STATOR_NTC, TMP1075, 0 DRC / 0 Unc)" width="880" />
</p>
<p align="center">
  <sub><strong><code>JointRing-6L</code> 실제 각 관절 구동부 모터드라이버 PCB (12관절 공통 · <code>OD 94 / ID 26 mm</code> · 6L 2oz/1oz 하이브리드 · <code>116 FPs / 86 nets / 893 tracks / 162 vias</code> · 0 DRC / 0 Unc · <code>3/3</code> 외곽)</strong>: <code>DRV8353RS</code> + <strong><code>6× IPT015N10N5</code></strong> + <strong><code>AS5047P</code></strong> + <strong><code>ICM-42688-P</code></strong> + <strong><code>RT_FET</code> + <code>J_STATOR_NTC (103AT)</code> + <code>U_TEMP_BRD (TMP1075)</code></strong> + <code>3× RC 스너버</code> + <code>5 V Pi-필터</code>.</sub>
</p>

<p align="center">
  <img src="assets/exo_pelvic_hub_8l_kelvin_studio.png" alt="PelvicHub-8L 중앙 허브 8L 3D PCB (187 FPs, USB-C USB4105, microSD 기본, DNP FRAM, TMP1075, TMP117 피부온도, 0 DRC / 0 Unc)" width="880" />
</p>
<p align="center">
  <sub><strong><code>PelvicHub-8L</code> 중앙 허브 PCB (<code>136×96 mm</code> · 8L · <code>187 FPs / 124 nets / 1,655 tracks / 248 vias</code> · Matte Black + ENIG · 0 DRC / 0 Unc · <code>10/10</code> 외곽)</strong>: 3D 실물 <strong><code>USB-C (GCT USB4105)</code></strong> · 원가절감 <strong><code>microSD 기본 (Hirose DM3AT · 47µF 홀드업)</code></strong> + <strong><code>DNP</code> 옵션 <code>FRAM</code> 패드</strong>(<code>eMMC</code> 제거로 BOM 절감) · <strong><code>U_TEMP_HUB (TMP1075)</code></strong> + <strong><code>U_TEMP_SKIN (TMP117)</code></strong> + <strong><code>J_TEMP_SKIN</code></strong> · <code>58.4 V 2×MOPP</code> 충전독 + <code>XT60</code> · <code>STM32H743</code> · <code>LAN9252</code> · <code>BLE 6.0</code>.</sub>
</p>

<p align="center">
  <img src="assets/exo_all_boards_3d_gallery.png" alt="나머지 4종 PCB 매크로 3D 스튜디오 갤러리 (Exo-BMS-Charger-4L, GaitLite-BMS-6S-4L, FootGRF-4L, CrutchUI-2L)" width="880" />
</p>
<p align="center">
  <sub><strong>나머지 4종 PCB 매크로 3D 스튜디오 갤러리</strong>: <code>Exo-BMS-Charger-4L</code>(<code>137 FPs</code>) · <code>GaitLite-BMS-6S-4L</code>(<code>55 FPs</code>) · <code>FootGRF-4L</code>(<code>72 FPs</code>) · <code>CrutchUI-2L</code>(<code>54 FPs</code>) — <strong>전 7/7 실제 레이트레이싱 3D PCB 공개 완료!</strong></sub>
</p>

<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Matte Black + ENIG 3D Studio 렌더 (262 FPs, microSD 기본, DNP NAND/FRAM, RT_FET_L/R, J_STATOR_NTC, TMP117 피부온도)" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> Matte Black + ENIG (<code>134×66 mm</code> · 4L · <code>262 FPs / 182 nets / 2,930 tracks / 429 vias</code> · 0 DRC / 0 Unc · <code>11/11</code> 외곽)</strong>: 3D 실물 <strong><code>USB-C PD 65W (USB4105)</code></strong> · 원가절감 <strong><code>microSD 기본 (DM3AT · 47µF 홀드업)</code></strong> + <strong><code>DNP</code> 옵션 <code>NAND/FRAM</code> 패드</strong>(기본 BOM <code>$0</code>) · <strong><code>RT_FET_L/R</code> + <code>J_STATOR_NTC (L/R 103AT)</code> + <code>U_TEMP_SKIN (TMP117 0x49)</code></strong> · <code>21.6 V Phoenix 2P (24 A)</code> · <code>nRF54L15</code> 오프로드 · <code>J_ESTOP</code> NC.</sub>
</p>

<p align="center">
  <img src="assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png" alt="EXO-12DOF 및 GaitLite-W1 백팩/허리 케이스 재설계 (실물 3D B-Rep, IP54 USB-C/microSD 플랩, 냉각 루버, TMP117 피부온도 프로브)" width="880" />
</p>
<p align="center">
  <sub><strong>백팩·허리 하드웨어 케이스 &amp; 커버 재설계 (실물 OpenCASCADE B-Rep)</strong>: <strong>EXO-12DOF(<code>ASM-100 + EXO_ID_01/01B</code>)</strong> 무공구 IP54 <code>USB-C + microSD</code> TPU 도어(<code>PEL_119 / EXO_ID_01B</code>), 반대측 <code>58.4 V 2×MOPP</code> 충전독(<code>PEL_120</code>), 듀얼존 굴뚝형 냉각 루버 &amp; 요추 <code>TMP117</code> 피부온도 프로브(<code>PEL_121 L/R</code>) · <strong>GaitLite-W1(<code>LW_104</code>, <code>234×92×36 mm &lt; 250 mm</code> 단일 출력)</strong> 동측 <code>USB-C PD 65W + microSD</code> TPU 플랩(<code>LW_110B</code>), 마이크로 루버 배기구 &amp; 플러시 요추 <code>TMP117</code> 프로브(<code>LW_101B</code>).</sub>
</p>

<details>
<summary><strong>펼치기: PCB 구리 레이어 분해도 · 전 7종 회로도 · 열/CFD · EMC/KC · KiCad vs Kelvin 비교</strong></summary>

<p align="center">
  <img src="assets/gaitlite_4l_schematic.png" alt="GaitLite-4L 메인보드 공식 KiCad 10 회로도 (Rev 4.6 · 273 FPs · +R_OSC_EXT · ERC 0 Error)" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> 메인보드 회로도 (Rev 3.3 · A1 · <code>262 FPs</code> · <code>ERC Errors = 0</code>)</strong>: Apple 스타일 <code>01..12</code> 기능 존 · <code>STUSB4500QTR</code> PD 3.0 + <code>BQ25756RRVR</code> (<code>BAT46W</code>, <code>CHG_FBG</code>, JEITA <code>5.23k/30.1k</code>) + <code>2× DRV8316CR</code> + <code>STM32G474RET6</code> + <code>J_ESTOP</code> + 4버튼 + <code>J_BMS</code>.</sub>
</p>

<p align="center">
  <img src="assets/bms_charger_schematics.png" alt="신규 Smart BMS 및 충전기 공식 KiCad 10 회로도 (GaitLite-BMS-6S 55 FPs + Exo12DOF-BMS-Charger-4L 137 FPs · ERC 0 Error)" width="880" />
</p>
<p align="center">
  <sub><strong>신규 Smart BMS &amp; 충전기 회로도 (Rev 3.3 · A1 · <code>ERC Errors = 0</code>)</strong>: 좌 <code>GaitLite-BMS-6S-4L</code>(<code>55 FPs</code> · <code>BQ76942PFBR</code> + <code>BQ34Z100PW-R2</code>) · 우 <code>Exo12DOF-BMS-Charger-4L</code>(<code>137 FPs</code> · <code>BQ25756</code> + <code>BQ76952PFBR</code> 15S <code>VC15→VC14</code> + <code>20 Ω</code> 프리차지 + <code>STM32G031</code>/CAN-FD).</sub>
</p>

<p align="center">
  <img src="assets/exo12dof_4board_schematics.png" alt="12-DOF 임상 외골격 4종 보드 공식 KiCad 10 회로도 (Rev 4.7 · 공식 실리콘 핀아웃 · ERC 0 Error)" width="880" />
</p>
<p align="center">
  <img src="assets/mcu_clock_crystal_circuits_rev46.png" alt="Rev 4.6/4.7 MCU 및 IC 크리스탈·클럭 회로 확대도 (공식 데이터시트 핀 & IEEE |[]| 심볼)" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 6.3 공식 데이터시트 핀아웃 교정 &amp; 양산 발주 패키지 전면 갱신 (KiCad 10 <code>.kicad_sch</code> · IEEE <code>|[]|</code> 심볼 · <code>7/7 DRC 0/0 · 7/7 ERC 0 · 7/7 ZIP 최신화</code>)</strong>: <strong><code>LAN9252</code></strong>(<code>DS00001909</code>: <code>OSCI/O 1/2</code>, <code>TX/RX 52–55</code>, <code>RBIAS 57</code>), <strong><code>BQ76952PFBR</code></strong>(<code>SLUSDU1</code>/KiCad 10 공식 48-TQFP: <code>SRN 20, REG18 24, SCL/SDA 26/27, PCHG 40, DSG 43, CHG 45, CP1 46, BAT 47</code>), <strong><code>DRV8353RS</code></strong>(<code>SLVSES1</code> RGZ-48 + <code>R_DRV_SDO 10k</code> 풀업), <strong><code>ADS1256</code></strong>(<code>SBAS288</code> SSOP-28: <code>XTAL 19/20</code>) 전수 교정 및 7종 <code>ORDERING_PACKAGE.zip</code>(<strong><code>1,034 FPs</code> · 미매핑 BOM <code>0</code>건</strong>) 리패키징 완료.</sub>
</p>
<p align="center">
  <sub><strong><code>12-DOF Exo</code> 4종 보드 회로도 (Rev 3.3 · <code>ERC Errors = 0</code>)</strong>: <code>PelvicHub-8L</code>(<code>171 FPs</code>, <code>58V_MED_DOCK</code>+<code>BLE_WAKE</code>+<code>SW_ARM</code>+<code>STO_CHG_LOCK</code>+<code>5×ICT</code>) · <code>JointRing-6L</code>(<code>106 FPs</code>, <code>LM5164 48→5V</code>) · <code>FootGRF-4L</code>(<code>72 FPs</code>, <code>5VA+REF5025</code>) · <code>CrutchUI-2L</code>(<code>54 FPs</code>, 직렬 <code>330R</code> LED 수정).</sub>
</p>

<p align="center">
  <img src="assets/thermal_and_extreme_stress_simulation.png" alt="Skill #24 극한 스트레스 & 6-노드 Cauer RC 발열·방열 검증 (IEC 60601-1 41/43°C)" width="880" />
</p>
<p align="center">
  <sub><strong>Skill #24 (<code>gait-robot-thermal-stress-testing</code>)</strong>: 6-노드 Cauer RC 열폭주 vs <code>500 ms</code> 스톨 워치독 &amp; <code>I²t</code> 폴드백 · <strong>6/6 극한 스트레스 PASS</strong>(<code>40°C</code> 60분, <code>100 kg</code> 계단, <code>15 s</code> 스톨, <code>5×</code> STS 회생, <code>Cl. 13</code> 통풍 차단, 저SoC 서지) · 방열핀/포팅/에어로겔-PCM 설계.</sub>
</p>
<p align="center">
  <img src="assets/demo_airflow_thermal_cfd.gif" alt="강제공랭 방열판/팬 덕트 vs 자연대류 정체 2D CHT 공기흐름 실시간 CFD 애니메이션" width="860" />
</p>
<p align="center">
  <img src="assets/airflow_cfd_heatsink_simulation.png" alt="Skill #24 강제공랭 방열판 덕트 2D CHT CFD & 팬 P-Q 곡선 매칭 (OpenFOAM chtMultiRegionFoam 내보내기)" width="880" />
</p>
<p align="center">
  <sub><strong>강제공랭 방열판·팬 덕트 하드웨어 &amp; 2D CHT 공기흐름 CFD (<code>airflow_cfd_heatsink_simulator.py</code>)</strong>: <code>40×40×10 mm</code> 블로워 팬 <code>P–Q</code> × Al6061 16핀 + IP54 메쉬(<strong><code>3.58 CFM @ 10.6 Pa · 1.42 m/s</code></strong>) · <code>MOSFET 127.3 → 38.6°C (−88.7°C)</code> · <code>Regen 129.1 → 45.5°C</code> · <strong><code>피부 접촉 48.3 [FAIL] → 29.6°C [IEC 60601-1 PASS]</code></strong> · <code>35°</code> 외부 배기 루버 · <strong><code>pelvic_cooling_duct_heatsink.step</code></strong>(유효 B-Rep 7 솔리드) + <strong>OpenFOAM <code>chtMultiRegionFoam</code></strong> 케이스 자동 생성.</sub>
</p>

<p align="center">
  <img src="assets/emc_kc_global_certification_guide.png" alt="Skill #25 글로벌 전자파/전파인증 (한국 KC, FCC, CE RED, TELEC, SRRC) & 접지 설계" width="880" />
</p>
<p align="center">
  <sub><strong>Skill #25 (<code>gait-robot-emc-kc-certification</code>)</strong>: <strong>한국 KC (<code>KS C 9832 / 60601-1-2 / KS X 3126</code>), FCC, CE RED, TELEC, SRRC</strong> · Class B <code>+17.6 dB</code> 마진 · 의료용 <code>C_Y ≤ 1.0 nF</code>(<code>90.5 µA &lt; 100 µA</code>) · <code>360°</code> 쉴드 접지(<code>+35.9 dB</code>) · <strong>실제 <code>.kicad_pcb</code> EMC 감사 3/3 PASS</strong>.</sub>
</p>

<p align="center">
  <img src="assets/regen_emi_and_swing_sts_analysis.png" alt="Rev 3.3 전자기학 역기전력 회생 초퍼, EMI Pi-필터, 발 끌림 방지 & 100 kg 기립(STS) 토크 검증 도표" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 3.3 전자기학 보호 &amp; 임상 제어 검증</strong>: 하드웨어 자율 <strong>능동 회생 제동 초퍼</strong>(<code>Exo 365.4 → 56.48 V</code>, <code>130.5 J</code> · <code>GaitLite 307.5 → 26.53 V</code>, <code>22.6 J</code>) · <strong><code>4.7 Ω + 1 nF</code> 3상 RC 스너버</strong> · <strong><code>600 Ω</code> 5 V LC Pi-필터</strong>(<code>1 MHz −62.0 dB</code>, <code>0.38 mVpp</code>) · <strong>발 끌림 방지</strong>(<code>GRF &lt; 10% BW</code> 게이트, <code>−33.5 → +54.4 mm</code>, <code>MAS 4</code> 안전 양보) · <strong><code>100 kg</code> 기립(STS) 토크 마진</strong>(<code>1.39–1.42×</code>).</sub>
</p>

<p align="center">
  <img src="assets/battery_bms_charger_architecture.png" alt="배터리 용량/런타임/돌입전류 분석 및 신규 BMS/충전기 PCB (Rev 3.1)" width="880" />
</p>
<p align="center">
  <img src="assets/swd_firmware_flashing_map.png" alt="SWD / BOOT0 / NRST 펌웨어 플래싱 맵" width="880" />
</p>
<p align="center">
  <img src="assets/electrical_harness_and_comm_architecture.png" alt="전장부 단선결선 및 통신 버스 통합 아키텍처" width="880" />
</p>
<p align="center">
  <img src="assets/comm_bus_oscilloscope_si_guide.png" alt="통신 SI 오실로스코프 파형 가이드 (Skill #23)" width="880" />
</p>

### KiCad 10.0.9 vs Kelvin v0.2.6 (Rust) 실전 비교 & 하이브리드 권장 워크플로우

| 항목 | KiCad 10.0.9 | Kelvin v0.2.6 (Rust) | 권장 역할 |
| :--- | :---: | :---: | :--- |
| 공식 풋프린트 · `.kicad_sch` / `.kicad_pcb` | **표준 원본 (100%)** | KiCad 포맷 호환 | **KiCad 10** 원본 생성·관리 |
| 오토라우팅 속도 (`262 FPs / 380 nets`) | 수동/외부 의존 | **`27.7 s` (`0 open`)** | **Kelvin v0.2.6** 고속 라우팅 |
| 최종 DRC / ERC · Gerber / Excellon / POS | **권위 있는 출하 게이트** | 보조 검증 | **KiCad 10 CLI** 최종 검증·출력 |
| GPU Studio 포토리얼 3D 렌더 (`64 samples`) | 기본 Raytracer | **`15.8 s` (`172/179` 3D)** | **Kelvin v0.2.6** 리뷰/문서 렌더 |

</details>

<details>
<summary><strong>펼치기: 12-DOF ISO 128 / 5457 / 7200 도면 세트 (8장 + 구조/피로 감사)</strong></summary>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="하드웨어 프레임 형상 및 4대 조절부 CAD 정투상 도면 플레이트 (5종 무간섭 B-Rep STEP)" width="880" />
</p>
<p align="center">
  <sub><strong>하드웨어 프레임 형상 &amp; 4대 조절부 CAD 정투상 도면 (<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>)</strong>: 실제 OpenCASCADE <code>.STEP</code> 5종(<code>ASM-100/200A/300/400/500</code> · <strong><code>365</code> 솔리드 · <code>3,691</code> 면 · 유효하지 않은 솔리드 <code>0</code> · 간섭 <code>0.0 mm³</code></strong>) 직접 투상 — 골반 <code>310–430</code> (+ <code>PEL-125/122</code>) · 허벅지 <code>360–480</code> · 종아리 <code>340–460</code> · 신발 <code>220–300</code> / 발목 높이 <code>65–95</code> / 발볼 <code>85–112 mm</code> · <code>1,993</code> 파츠 eBOM · <a href="assets/structural_fracture_fatigue_audit.png"><strong>Rev 5.0 파손·피로 감사</strong></a> · <a href="assets/multidisciplinary_ergo_coronal_audit.png"><strong>Rev 6.0 관상면·인체공학 감사</strong></a>.</sub>
</p>

#### 12-DOF 임상 외골격 ISO 128 / 5457 / 7200 흑백 엔지니어링 도면 세트 (`Exo12DOF_ISO_Drawing_Pack.pdf`, 7장)

<p align="center">
  <img src="assets/exo12dof_iso_sheet1_pelvis.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 1 골반 섀시 및 폭 조절부 (EXO-ASM100-101)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_qdd_drawing.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 2 ASM-200A QDD 액추에이터 (EXO-QDD-201)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet3_legs.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 3 허벅지/종아리 신축 모듈 (EXO-ASM340-301)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet4_afo.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 4 AFO 신발 크래들 및 발목/GRF Rev 4.0 (EXO-ASM500-401)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet5_motor_gears.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 5 모터 내부·24V 브레이크·중공 인볼류트 기어 Z=30/12/54 (EXO-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet6_bearings_fasteners.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 6 레거시 베어링 도면 (실제 Rev 6.0은 THK RB8016/RB6013 적용)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cover_exploded_drawing.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 7 외장 제품 커버 전개도 (EXO-COV-701)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_length_adjuster_detail_drawing.png" alt="12-DOF 임상 외골격 ISO 128 Sheet 8 길이·폭·높이 조절부 상세설계도 (EXO-ADJ-801)" width="880" />
</p>
<p align="center">
  <sub><strong>12-DOF 임상 외골격 8장 ISO 128 HLR 도면 팩 (<code>EXO-ASM100-101</code> · <code>EXO-QDD-201</code> · <code>EXO-ASM340-301</code> · <code>EXO-ASM500-401</code> · <code>EXO-MOT-501</code> · <code>EXO-BRG-601</code> · <code>EXO-COV-701</code> · <code>EXO-ADJ-801</code>)</strong>: OpenCASCADE B-Rep 단면·투상 + <strong>길이 조절부(이중 잠금 핀/칼라·<code>0.5 mm G10</code>·<code>MIN/MAX</code> 스트로크·<code>140 mm</code> 케이블 루프)</strong> + 8페이지 통합 PDF.</sub>
</p>

### 3D 케이블 하네스 · Nailboard 조립도 · 공장 표준 모듈별 조립도 (ISO 128 / 13485)

</details>

<details>
<summary><strong>펼치기: 케이블 Nailboard · 전압 흐름도 · 모터/다리 결합 · 개별 제작도 · 커버 · 3D 컷어웨이 (1/2)</strong></summary>

<p align="center">
  <img src="assets/gaitlite_length_adjuster_detail_drawing.png" alt="GaitLite-W1 ISO 128 Sheet 7 허벅지·허리·AP 조절부 및 퀵릴리즈 버클 스트랩 상세설계도 (GW1-ADJ-701)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_cable_harness_assembly.png" alt="GaitLite-W1 3D 케이블 하네스 & Nailboard 조립도 (W1–W7 · GW1-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cable_harness_assembly.png" alt="12-DOF 임상 외골격 3-Zone EMI 케이블 하네스 & Nailboard 조립도 (W1–W12 · EXO-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_system_power_tree_voltage_flow.png" alt="12-DOF 임상 외골격 전체 시스템 전압·전원 트리 흐름도 (EXO-PWR-TREE-001 · 48V→24V/12V/5V/3.3V/1.8V)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_system_power_tree_voltage_flow.png" alt="GaitLite-W1 전체 시스템 전압·전원 트리 흐름도 (GW1-PWR-TREE-001 · 21.6V→5V/3.3V/RF/ANA/1.8V)" width="880" />
</p>
<p align="center">
  <sub><strong>로봇 전체 전압 흐름도 &amp; 파워 트리 (<code>EXO-PWR-TREE-001</code> · <code>GW1-PWR-TREE-001</code> · <code>system_power_tree_diagram.py</code>)</strong>: AC <code>2×MOPP</code>/USB-C PD 충전 → BMS/퓨즈/프리차지/회생클램프 → <strong><code>_UNSW</code>(상시 유지) vs <code>_MOTOR_SW</code>(이중화 NC STO/E-Stop 차단)</strong> 분리 → 전 <code>Buck/Iso/ULN LDO</code> 레일(<code>48V/24V/12V/5V/3.3V/1.8V</code> · <code>21.6V→1.8V</code>) → <code>t0..E-STOP</code> 시퀀싱 &amp; 전류/전력/리플 예산표.</sub>
</p>

</details>

<p align="center">
  <img src="assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png" alt="12-DOF 임상 외골격 실물 3D B-Rep 오버레이 전압·전류·케이블 배선도 (EXO-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png" alt="GaitLite-W1 실물 3D B-Rep 오버레이 전압·전류·케이블 배선도 (GW1-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <sub><strong>실물 3D 로봇 오버레이 전압·전류·케이블 배선 설계도 (<code>EXO-PWR-ROUTE-002</code> · <code>GW1-PWR-ROUTE-002</code> · <code>occt_robot_power_cable_overlay.py</code>)</strong>: 실제 OpenCASCADE <code>.step</code> 정면 + 후면 3/4 등각투영 형상 위에 PCB 베이(<code>USB-C</code> · <code>microSD</code> · <code>eMMC/QSPI NAND</code> · <code>FRAM</code> · BMS 팩), 전압·전류 방향 화살표 색상별 하네스 경로, 3-Zone EMI 이격, <code>140 mm</code> 여유 루프, SSOT <code>wire_harness_cutlist.csv</code> 배선표를 직접 오버레이.</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_modular_assembly_diagrams.png" alt="GaitLite-W1 공장 표준 ISO 128 모듈별 폭발 조립도 (GW1-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_modular_assembly_diagrams.png" alt="12-DOF 임상 외골격 공장 표준 ISO 128 모듈별 폭발 조립도 (EXO-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/EXO_AllParts_3DP_BuildPlates.png" alt="EXO-12DOF 전 부품 3D 프린팅 빌드 플레이트 (120종 고유 / 125 STLs, 22 .3MF 플레이트, 250×250×250 mm)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_AllParts_3DP_BuildPlates.png" alt="GaitLite-W1 전 부품 3D 프린팅 빌드 플레이트 (81종 고유 / 81 STLs, 7 .3MF 플레이트, 250×250×250 mm)" width="880" />
</p>
<p align="center">
  <sub><strong>전 부품 3D 프린팅 STL &amp; 멀티 플레이트 <code>.3MF</code> 팩 (<code>export_all_parts_3dp_pack.py</code> · <code>250×250×250 mm</code>)</strong>: 비-COTS 전 기계 부품 100% — <strong>EXO-12DOF <code>120</code>종 고유 / <code>125</code>개 수밀 STL (<code>22</code>장 <code>.3MF</code>, <code>250 mm</code> 초과 <code>5</code>종 자동 분할, COTS <code>241</code>건 제외)</strong> · <strong>GaitLite-W1 <code>81</code>종 고유 / <code>81</code>개 수밀 STL (<code>7</code>장 <code>.3MF</code>, COTS <code>114</code>건 제외)</strong>. Tier 1 하중 프레임 = <strong>실착용 시 금속 LPBF/CNC 필수</strong>(데스크톱 <code>PA12-CF</code>는 핏체크 전용), Tier 2 = <code>PA12-CF/SLS</code> 실사용, Tier 3 = <code>TPU 95A/85A</code> 실사용(IP54 <code>USB-C/microSD</code> 플랩 포함).</sub>
</p>
<details>
<summary><strong>펼치기: 케이블 Nailboard · 전압 흐름도 · 모터/다리 결합 · 개별 제작도 · 커버 · 3D 컷어웨이 (2/2)</strong></summary>

<p align="center">
  <img src="assets/exo12dof_motor_frame_coupling_assembly.png" alt="12-DOF 임상 외골격 모터-프레임 결합 단면도, 다웰핀 하중 경로 및 록타이트 기준표 (EXO-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_motor_frame_coupling_assembly.png" alt="GaitLite-W1 모터-프레임 결합 단면도, 다웰핀 하중 경로 및 록타이트 기준표 (GW1-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_leg_frame_assembly_drawing.png" alt="GaitLite-W1 허벅지 프레임·Ø6 수동 외전 힌지·커프 실 B-Rep 폭발 조립도 (GW1-LEG-301 Rev 5.0)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab01_pelvis_qdd_parts.png" alt="12-DOF 임상 외골격 개별 부품 제작도 1 — 골반 및 QDD 액추에이터 (EXO-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab02_leg_frame_parts.png" alt="12-DOF 임상 외골격 개별 부품 제작도 2 — 다리 프레임 및 신축 파트 (EXO-FAB-02)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab03_foot_cuff_mold_parts.png" alt="12-DOF 임상 외골격 개별 부품 제작도 3 — 발목·발판·커프·사출쉘·G10 절연 (EXO-FAB-03)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab01_spine_wings_qdd_parts.png" alt="GaitLite-W1 개별 부품 제작도 1 — 등뼈·허리윙·QDD 모터 (GW1-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab02_leg_arm_mold_parts.png" alt="GaitLite-W1 개별 부품 제작도 2 — 다리암·슬라이더·사출쉘 (GW1-FAB-02)" width="880" />
</p>
<p align="center">
  <sub><strong>개별 부품 제작도 30종 &amp; 모터↔프레임 결합 · 록타이트 기준표 (Rev 5.0 · 실 OpenCASCADE B-Rep HLR · JIS B 0001)</strong>: <code>EXO-FAB-01..03</code>(18부품) · <code>GW1-FAB-01..02</code>(12부품) 3면 정투상/아이소메트릭·CMM BBox·GD&amp;T·<code>Ra</code>·ISO 286 공차 + <code>EXO-CPL-202</code>/<code>GW1-CPL-202</code>(실제 2:1 해칭 축단면·스파이곳·다웰핀·스타패턴 토크·<strong>Loctite 222/243/263/609/SF 7649 + 플라스틱 금지</strong>) + <code>EXO-ASM340-301</code>/<code>GW1-LEG-301</code> 실 B-Rep 다리 프레임 폭발 조립도 &amp; XZ/XY 절단 단면 + <strong>DFA 나사 최소화 분석</strong> (<code>release_dossier/stages/B_*</code> 동기화 완료).</sub>
</p>
<p align="center">
  <img src="assets/pcb_in_enclosure_assembly_drawings.png" alt="ISO 128 실 B-Rep HLR 하드웨어 내부 PCB·배터리 통합 조립도 (ALL-PCBA-BAT-ASM-001 Rev 4.0)" width="880" />
</p>
<p align="center">
  <sub><strong>하드웨어 내부 PCB &amp; 배터리 통합 조립도 (실 OpenCASCADE B-Rep HLR · <code>ALL-PCBA-BAT-ASM-001 Rev 4.0</code> · <code>pcb_enclosure_assembly_sheet.py</code>)</strong>: 기구물-PCB-배터리 +Z 분해 조립 스택 3종 — <strong><code>PelvicHub-8L + 48V 15S4P LiFePO4 카세트 + Exo-BMS-Charger-4L + Al6061 16핀/40mm 팬 덕트</code></strong>(<code>STN-A</code>), <strong><code>JointRing-6L</code> OD94/ID26</strong> 동축 <code>AS5047P 1.0±0.15 mm</code> 공극(<code>STN-B</code>), <strong><code>GaitLite-4L + 21.6V 6S1P (6× 21700) + GaitLite-BMS-6S-4L</code></strong> 포고 독 &amp; <code>BLE 6.0</code> RF 윈도우(<code>STN-C</code>).</sub>
</p>
<p align="center">
  <img src="assets/product_industrial_design_covers.png" alt="양 로봇 의료용 PC-ABS 외장 제품 커버 (17 pcs · 1,549.4 g)" width="880" />
</p>
<p align="center">
  <sub><strong>신규 사용자 친화 Pure-Stdlib 스킬 도구 (Rev 3.3)</strong>: <code>apple_pcb_layout_hygiene.py</code>(Matte Black+ENIG·피듀셜·ICT) · <code>cable_harness_nailboard_generator.py</code>(Nailboard SVG) · <code>length_adjuster_iso_drawing.py</code>(조절부 ISO 128 SVG) · <code>factory_modular_assembly_sheet.py</code>(공장 표준 조립도 SVG) · <code>battery_pack_and_charger_designer.py</code>(배터리/BMS/충전기).</sub>
</p>
<p align="center">
  <img src="assets/illustrate_gaitlite_w1_cutaway.png" alt="GaitLite-W1 boraiks/illustrate 3D 단면도" width="435" />
  <img src="assets/illustrate_exo12dof_qdd_cutaway.png" alt="12-DOF QDD boraiks/illustrate 3D 단면도" width="435" />
</p>
<p align="center">
  <sub>인터랙티브 3D 단면 HTML: <a href="./docs/illustrate/gaitlite_w1_cutaway.html">gaitlite_w1_cutaway.html</a> · <a href="./docs/illustrate/exo12dof_qdd_cutaway.html">exo12dof_qdd_cutaway.html</a></sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="실제 B-Rep 기반 골반·허벅지/종아리·관절 PCD52·신발/발목 4막 매크로 조절부 디테일 GIF" width="840" />
</p>
<p align="center">
  <sub><strong>4막 매크로 길이·폭·높이 조절부 디테일 (실제 무간섭 B-Rep STL · Blender 5.3.1 PBR)</strong>: ① <code>ASM-100</code> 골반 듀얼 레일(<code>310↔430 mm</code>, <code>5 mm</code> 래크) · ② <code>ASM-300</code> 허벅지 <code>Ø6 17-4PH</code> 핀·<code>G10/GFRP</code> 절연 슬리브 · ③ <code>ASM-300↔200A</code> <code>PCD 52</code> 체결+커프/캠-래칫 · ④ <strong><code>ASM-500</code> Rev 4.0 임상 신발 크래들</strong>(해부학적 윤곽·<code>15°</code> 로커 아웃솔·동일 평면 데크·매립형 4-pt <code>GRF</code>·모놀리식 <code>Ti-6Al-4V</code> L-요크·<code>45° 캠-래칫</code> 스트랩).</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="실제 OpenCASCADE B-Rep 1,993파츠 착용형 외골격 길이조절 & ASM-100 골반 IP54 분해조립 뷰" width="840" />
</p>
<p align="center">
  <sub><strong>실제 B-Rep 착용형 외골격 &amp; 1,993파츠 마스터 eBOM (<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>)</strong>: <strong><code>7</code>개 모듈 · <code>160</code> 고유 품번 · 총 <code>1,993</code>개 파츠 (ISO 체결품·리테이닝 <code>1,012</code>개) · <code>35.30 kg</code></strong> · <strong><code>155–195 cm</code> 3축 길이조절 스윕</strong> + <code>ASM-100</code> 사출 <code>UL 94 V-0 PC/ABS</code> IP54 골반 분해조립(<code>HIWIN HGR15R</code> 레일 · <code>16 mm</code> 암 · <code>PEL-125</code> 그랩 핸들 · <code>PEL-126</code> <code>ISO 10535</code> D링 · <code>RB8016/RB6013</code> · Y축 디텐트 홀 · <code>±15 mm</code> ICR · <code>48 V 15S4P</code> 카세트 · BLE 6.0 RF 윈도우 · EPDM O-링 · 황동 인서트 · <code>G10/GFRP</code> 갈바닉 절연).</sub>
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

### 초경량 일상 보행보조 로봇 (`GaitLite-W1` Rev 6.0 · `2.44 kg` 실측 정직 질량 · `ANSUR II` `330–420 mm` · 비체중지지 전용)

> 상세 한국어 설계서: **[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

</details>

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 실측 2.44 kg 일상 보행보조 고관절 웨어러블 3막 PBR 시연 GIF (ANSUR II 370 mm + 실관통 Ø6 외전 힌지)" width="840" />
</p>
<p align="center">
  <img src="assets/demo_gaitlite_w1_mujoco_before_after.gif" alt="GaitLite-W1 실측 2.44 kg 2-DOF 고관절 전용 MuJoCo 500 Hz Before vs After 보행 검증 GIF" width="860" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> 실물 <code>500 Hz</code> MuJoCo 2-DOF 고관절 전용 Before vs After (<code>1.00× 실시간</code> · 무릎/발목 프레임 없음 · <code>≤18 Nm</code>)</strong>: <strong>고령 근감소증</strong> <code>0.48 m / pelZ 0.846 m / 9.9 cm / Clr 2.4 cm</code> → <strong><code>1.68 m (3.5×) / 0.894 m / 33.9 cm / 4.9 cm</code></strong> · <strong>불완전 마비(AIS C/D)</strong> <code>0.18 m / pelZ 0.852 m / 3.8 cm / Clr 2.1 cm</code> → <strong><code>1.63 m (9.1×) / 0.893 m / 34.1 cm / 5.4 cm</code></strong>.</sub>
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Rev 6.0 초경량 일상 보행보조 로봇</strong>: <strong><code>2,439.4 g</code> (`2.44 kg`)</strong> · <strong><code>225</code> 유효 솔리드 / <code>3,978</code> 면 / 간섭 <code>0</code></strong> · <strong><code>ANSUR II</code> 골반 내폭 <code>370 mm</code> (<code>330–420 mm</code> 조절)</strong> · <strong><code>R52×76 mm</code> 패들 (<code>5.4 / 8.1 kPa</code>)</strong> · <strong>체중지지 보행장애 사용금지</strong>.</sub>
</p>
<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 단면 제조도 및 51라인 공장 BOM" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 정투상 CAD 도면 및 벤치마크" width="880" />
</p>

#### `GaitLite-W1` ISO 128 / 5457 / 7200 흑백 엔지니어링 도면 세트 (`gait-robot-technical-drawings`, 6장)

<details>
<summary><strong>펼치기: GaitLite-W1 ISO 도면 세트 (6장) · PCB 매크로 · 금형/3DP DFM</strong></summary>

<p align="center">
  <img src="assets/gaitlite_iso_sheet1_ga.png" alt="GaitLite-W1 ISO 128 Sheet 1 (GW1-GA-101)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet2_sections.png" alt="GaitLite-W1 ISO 128 Sheet 2 (GW1-SEC-201)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet3_parts.png" alt="GaitLite-W1 ISO 128 Sheet 3 (GW1-DET-301)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet4_exploded.png" alt="GaitLite-W1 ISO 128 Sheet 4 (GW1-EXP-401)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet5_motor_gears.png" alt="GaitLite-W1 ISO 128 Sheet 5 모터 내부·14극 로터·인볼류트 유성기어 Z=18/12/42 (GW1-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet6_bearings_fasteners.png" alt="GaitLite-W1 ISO 128 Sheet 6 6802ZZ·RU42 베어링 및 ISO 4762 M2.5–M4/갈바닉 조인트 (GW1-BRG-601)" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 118x64 mm 4층 2 oz 단일 메인보드 KiCad 10.0.9 + Kelvin v0.2.6 Rust 3D 및 4층 아트워크" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Rev 3.1 Kelvin v0.2.6 64-샘플 스튜디오 3D 레이트레이스 PCB 렌더" width="435" />
  <img src="assets/gaitlite_pcb_imu_macro.png" alt="GaitLite-4L ICM-42688-P LGA-14 + MLCC 디커플링 매크로 3D 렌더" width="435" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> Rev 3.1 메인보드 (<code>134×66 mm</code> · KiCad 10.0.9 + Kelvin v0.2.6 Rust) + 전용 <code>GaitLite-BMS-6S</code> (<code>55 FPs</code>)</strong>: 공식 KiCad 10 풋프린트 <code>184</code>개 + 내장 <code>.step</code> 3D 모델 · <code>STM32G474RET6</code> + <code>2× DRV8316CR</code> + <strong><code>STUSB4500QTR</code> PD 3.0</strong> + <strong><code>TI BQ25756RRVR</code> (<code>BAT46W 100V</code>, <code>CHG_FBG</code>, JEITA <code>5.23k/30.1k</code>)</strong> + <code>J_BMS</code> + <code>nRF54L15</code> BLE 6.0 + <strong>진짜 9축 IMU (<code>ICM-42688-P</code> LGA-14 + <code>BMM350</code> WLCSP-9 + <code>TPS7A2018</code> 1.8 V LDO, 모터 최원거리 <code>54.45 mm</code>)</strong> · <strong><code>2,580</code> 트랙 · <code>316</code> 비아 · <code>KiCad 10 DRC/ERC: 0 Errors · 0 Unconnected</code> · Gerber/Excellon <code>29</code>개 파일</strong>.</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_mold_and_3dp_dfm.png" alt="GaitLite-W1 사출 금형 제작용(.STEP) 및 3D 프린팅(.3MF/.STL) DFM 검증 팩" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> 금형 제작(<code>.STEP</code>) &amp; 3D 프린팅(<code>.3MF</code>/<code>.STL</code>) DFM 팩</strong>: 구배각 <code>1.5°–2.0°</code> · 보강리브 <code>0.60×</code> 살두께 · IP54 O-링 <code>21.2%</code> 압축 · 무언더컷 (<strong>금형 <code>3/3 PASS</code></strong>) · Watertight <code>Z=0</code> 안착 · <code>250×250 mm</code> 통합 빌드플레이트 <code>123.9 KB</code> (<strong>3DP <code>4/4 PASS</code></strong>).</sub>
</p>

#### 부품별 조립 가이드 (Work Instructions — `gait-robot-assembly-guide`, ISO 13485)

</details>

<p align="center">
  <img src="assets/parts_assembly_guide_overview.png" alt="GaitLite-W1 및 12-DOF 임상 외골격 ISO 13485 부품별 조립 가이드 개요 포스터" width="880" />
</p>
<p align="center">
  <sub><strong><code>gait-robot-assembly-guide</code> 자동 검증 완료 (<code>7/7 Unit Tests OK</code> · Pure Python 3 Stdlib)</strong>: <strong>GaitLite-W1</strong> (<code>51</code> PNs / <code>146</code> pcs · 9단계 · 156분 · <a href="./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md">조립 가이드 KO</a>) · <strong>12-DOF 임상 외골격</strong> (<code>160</code> PNs / <code>1,993</code> pcs · 7모듈 15단계 · 454분 · <a href="./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md">조립 가이드 KO</a>) · 스킬 문서: <a href="./skills/gait-robot-assembly-guide/SKILL.md">SKILL.md</a> · <code>100% BOM 대조 · Kahn DAG 무순환 · ESD · G10 갈바닉 · Battery-Last · ISO 토크</code>.</sub>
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

## 포함 스킬 (28종 풀스택 · 5대 도메인 그룹 정렬)

> 플러그인 로더 호환성을 위해 디스크 경로는 `skills/<skill-id>/` 1단계 구조를 유지하고, 아래 매트릭스와 **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)** 에서 **5대 공학 도메인(A~E)**으로 분류·정렬해 관리합니다.

### Group A — 소프트웨어 · 제어 알고리즘 · ROS 2 · 비전 · AI/RL · 개인화 HiLO (7종)
| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 인식(`R_sb` IMU/ZUPT)·오도메트리(`docs/13`)·3중 발 접지·발 끌림 방지·**마스터 FSM/회전/후진/걸림·낙상/클로누스(`docs/14`)**·12-DOF | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2-DOF CTC(`from_anthropometry`)·투명 모드·DOB/ADRC/ESO·HZD 베지어·인체 치수 스케일링 **C++20/C99** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**·`crc16_ccitt` 코덱·`anthropometry:` YAML·Xacro·TF2 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-vision-perception`** | 온보드 **RGB-D/스테레오/ToF 카메라**·계단/경사/장애물 인식·프라이버시·IMU/FSR 폴백 | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 5 | **`gait-robot-rl-sim2real`** | **Sim-to-Real RL**·Domain Randomization·Layer-0 **HOCBF/NaN/워치독 실드**·Zero-Heap **MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 6 | **`gait-robot-ai-llm-integration`** | 3계층 **Edge AI/LLM** 예산·음성 JSON 가드레일·근거 기반 SOAP 임상 리포트 | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 7 | **`gait-robot-user-personalization-hilo`** | **3분 캘리브레이션 · Safe HiLO (`GP-BO`/`CMA-ES`)** · **Locked-Weight RMA** · 다회차 감량 · C99/C++20 프로파일(`docs/22`) | [SKILL.md](./skills/gait-robot-user-personalization-hilo/SKILL.md) |

### Group B — 기구 하드웨어 · CAD/CAE · 소재 · 도면 · 조립 (7종)
| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 8 | **`gait-robot-design-blender`** | BLDC/QDD/하모닉 사이징·**PCB 맞춤 케이스 DFM/DFA**·Blender CAD·URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 9 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 일상 고관절/소프트 엑소슈트·`< 50 dBA` UX·보우덴 Capstan·최소 센서 5모드 | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 10 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** 피로·갈바닉·eGaN/Si·**MISUMI/Mouser/디바이스마트/엘레파츠** BOM CSV | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 11 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` 베어링(`ISO 281/76`)**·모터 제작 분해 SVG/SOP·COTS **8게이트 드라이버 호환** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 12 | **`gait-robot-opensource-cad-cae-web3d`** | **12대 오픈소스 CAD/CAE/Web3D**(`FreeCAD`·`CadQuery`·`build123d`·`Pyleecan`·`Elmer`·`CalculiX`·`Three.js`) | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 13 | **`gait-robot-technical-drawings`** | **ISO 128 / 5457 / 7200** 흑백 도면 엔진(`OCP.HLRBRep_Algo`·단면·분해 BOM·`.SVG/.PDF/.PNG`) | [SKILL.md](./skills/gait-robot-technical-drawings/SKILL.md) |
| 14 | **`gait-robot-assembly-guide`** | **ISO 13485** 부품별 조립 작업표준서(WI)·Mermaid DAG·토크/Loctite·Poka-Yoke·EOL QC | [SKILL.md](./skills/gait-robot-assembly-guide/SKILL.md) |

### Group C — 전자회로 · PCB · 전장 하네스 · 통신 SI · 발열/스트레스 (4종)
| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 15 | **`gait-robot-pcb-hardware-design`** | **17-PCB(`8L/6L/4L/2L`)**·A\* 라우팅·KiCad 9/10·Specctra `.dsn`·Cauer 발열·**PrimePCB 20게이트 + RF 인증 감사** | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 16 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**·100 kg+ 코디자이너·케이블 `I²t` 화재/압착 검증·AWG(`≤ 2.5%`)·E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 17 | **`gait-robot-comm-bus-signal-integrity`** | **통신 버스 SI**(`I2C/UART` 2 m 한계·`CAN-FD 5 Mbps` split 종단·`RS-485`·`EtherCAT` 하네스) | [SKILL.md](./skills/gait-robot-comm-bus-signal-integrity/SKILL.md) |
| 18 | **`gait-robot-thermal-stress-testing`** | 6대 극한 발열·구속·회생 스트레스·방열판/CFD·**`IEC 60601-1` `41/43°C`**·C99/C++20 폴드백 | [SKILL.md](./skills/gait-robot-thermal-stress-testing/SKILL.md) |

### Group D — 임베디드 펌웨어 · 무선 BLE/Wi-Fi · 전파/EMC 인증 (4종)
| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 19 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC·C99 SVPWM/STO·2계층 버스(`docs/10`)·**12종 엔코더(`docs/12`)**·IC/MCU 플래싱 | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **Nordic nRF(Zephyr/MCUboot A/B)** & **ESP32(ESP-IDF/NimBLE)**·`56` UUID(`docs/09`)·Flutter SDK | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |
| 21 | **`gait-robot-wireless-ble-mobile-control`** | BLE 6.0/6.2 & Wi-Fi 6·**`B7_RF_CERT_TEST`(LPF/`SWF`/`DTM`/실드캔/`RP-SMA`)**·**오픈소스 EM 6파일(`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`, `docs/16`)** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 22 | **`gait-robot-emc-kc-certification`** | 5개국 **KC/FCC/CE RED/TELEC/SRRC**·**모듈 재사용·`SAR`/`MPE` 동시 송신·2.4/5 GHz `.kicad_pcb` RF 감사(`docs/16`)** | [SKILL.md](./skills/gait-robot-emc-kc-certification/SKILL.md) |

### Group E — 3D 시뮬레이션 · 디지털 트윈 · 임상 V&V · 의료기기 인허가 · SW 형상관리 (6종)
| # | 스킬 | 담당 레이어 | 진입 문서 |
| :-: | :--- | :--- | :--- |
| 23 | **`gait-robot-interactive-simulator`** | 오프라인 **HTML5 Canvas** + **MuJoCo 3D** 검증기·`135.3 kg` 풀로드/신체치수(`docs/15`) | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 24 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13-패널 3D 디지털 트윈** + **6대 `subject.json` 컷어웨이·원문 인용·4상태 시각 QA(`docs/11`)** | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 25 | **`gait-robot-validation-regulatory`** | HIL 다이나모미터·고장 주입·ISO 14971 FMEA·IEC 60601/80601/62304 vs ISO 13482·MCID | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 26 | **`gait-robot-medical-certification`** | **식약처 MFDS / FDA 510(k) `PHL` / EU MDR** 경로 + **16게이트 설계 갭 감사기**(`ISO 10993`·`524B` SBOM·AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 27 | **`gait-robot-iec62304-sw-lifecycle-cm`** | **IEC 62304 §5–9 · IEEE 828 SCMP** 10파일 패키지·**SOUP**·추적성·**CycloneDX 1.5 SBOM**·**12게이트 감사**(`docs/19`) | [SKILL.md](./skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) |
| 28 | **`gait-robot-master-orchestrator`** | **단일 명령 SSOT 오케스트레이터** (**29/29 스킬**)·**ASME V&V 40 16-코너 스윕**·**HIL 잔차 검증**·**SL-1..SL-15**·**3대 플래그십 CI 인증**(`docs/20`) | [SKILL.md](./skills/gait-robot-master-orchestrator/SKILL.md) |
| 29 | **`gait-robot-adversarial-design-critic`** | **적대적 레드팀 설계 비평가** (`CRIT-01..CRIT-12`): 3축 길이조절·발목 일자 정렬·코일/브레이크·팬 하우징 고정·케이블 그로밋·ECAD/MCAD 정합성·DRC/ERC·산출물 누락 강제 차단(`--strict`) | [SKILL.md](./skills/gait-robot-adversarial-design-critic/SKILL.md) |

---

## 빠른 시작 레시피

### 1. 환자 맞춤 전신 12-DOF 완전마비(SCI) 정상 보행 소프트웨어 번들 생성
```bash
uv run python skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. 동일 치수 12-DOF URDF(`<ros2_control>`) & MuJoCo MJCF 내보내기
```bash
uv run python skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. 모듈형 PCB·모터드라이버 BOM·KiCad DRC·Ngspice `.cir` 생성
```bash
uv run python skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. 시스템 전장부: 배터리 팩·하네스 컷리스트·핀아웃표·Mermaid 단일선도 생성
```bash
uv run python skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. 오프라인 인터랙티브 웹 시뮬레이터 & MuJoCo 3D 검증 실행
```bash
# 추가 설치·인터넷 없이 브라우저에서 바로 실행
uv run python skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# 4대 시나리오 (flat_walk, push_perturbation, estop_fault, sensor_dropout) 자동 검증
uv run python skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## 딥리서치 지식 베이스 & 공식 명세서 (`docs/`)

| 문서 | 핵심 내용 |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **28종 스킬 공식 명세서(`v1.49.0`, 5대 도메인 그룹 정렬, `uv` Python 3.12)** — 전역 불변 규칙, 입출력 규약, CLI, 검증 게이트 |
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
| [12-motor-angle-encoders-magnetic-offaxis-inductive.md](./docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md) | **모터 각도 엔코더 리서치 & 설계기** (`AS5600`/`AS5047P`/`MT6835`/`TLE5012B`/`RM44` vs `RJ45`, `AksIM-2`/`iC-MU`/`IncOder`, 8규칙 린터 & C99 듀얼 엔코더) |
| [13-gait-odometry-distance-speed-and-cadence.md](./docs/13-gait-odometry-distance-speed-and-cadence.md) | **실시간 보행 오도메트리** (지지발 FK + 발 IMU ZUPT 융합, 이동거리·속도·보폭·케이던스·`10MWT`/`6MWT`·C++20/C99) |
| [14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md](./docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md) | **임상 마스터 FSM · 회전/후진 · 걸림/미끄러짐/낙상 회복 · 클로누스 억제 · 인체 치수 전파** (발 끌림 통합·`6.5 Hz` 노치·근피로 AAN·ICP·트레드밀/BWS) |
| [16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md](./docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) | **BLE/Wi-Fi 전파인증 하드웨어·회로 · `SAR`/`MPE` · 오픈소스 EM 시뮬레이션 스택** (모듈 재사용·`FL_RF`/`SWF`/`DTM`·`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`/`Ngspice RF`) |
| [18-scientific-foundations-theories-papers-and-standards.md](./docs/18-scientific-foundations-theories-papers-and-standards.md) | **핵심 이론 · 검증된 `51` 고유 DOI 동료심사 논문 · `40+` 국제 표준 · `45+` 오픈소스 생태계 총람** (28개 스킬 전체 근거 추적표) |
| [19-iec62304-software-configuration-management-and-lifecycle.md](./docs/19-iec62304-software-configuration-management-and-lifecycle.md) | **의료기기 소프트웨어 형상관리(SCM) & 수명주기 규격 심층 가이드 (`v1.44.0`)** — `IEC 62304` §5–9, `IEEE 828` SCMP, `ISO 13485`, **MFDS STED**, **FDA 2023 Basic/Enhanced & 524B SBOM**, EU MDR Annex II |
| [20-master-orchestration-asme-vv40-hil-and-reliability.md](./docs/20-master-orchestration-asme-vv40-hil-and-reliability.md) | **통합 마스터 오케스트레이터 · ASME V&V 40 16-코너 스윕 · HIL 잔차 검증 · 28-스킬 CI 인증 (`v1.49.0`)** |
| [21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md](./docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md) | **강체 동역학 · `SE(3)` PoE · 3-DOF 하이브리드 GRF/충격 · VHIP · Joseph EKF · DARE LQR & 4대 교과서 총람** |
| [22-user-personalization-hilo-bo-cmaes-and-rma.md](./docs/22-user-personalization-hilo-bo-cmaes-and-rma.md) | **사용자별 개인화 · Safe HiLO (`GP-BO`/`CMA-ES`) · Locked-Weight RMA · 다회차 재활 감량 (`v1.49.0`)** |
| [paper/main.pdf](./docs/paper/main.pdf) | **arXiv 프리프린트 논문 (`v1.49.0`, 영문 LaTeX/PDF)** — 28종 스킬 아키텍처, 4계층 실시간 제어, ASME V&V 40, Crossref+DataCite 검증 92편 참고문헌 |
| [15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](./docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) | **SCI 환자 체중/BMI 문헌 · `135.30 kg` 풀로드 물리 · 12대 풀스택 교훈 (`Rev 1.0 → 6.4`)** |
| [17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md](./docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) | **18근육 Rajagopal + Voigt 연조직 pHRI + `±15 mm` ICR 슬라이더 + `MyoSuite/MyoLegs` 80근육 디지털 트윈** |
| [23-per-board-temperature-sensing-and-thermal-telemetry.md](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md) | **보드별 온도센서 (`TMP117`/`TMP1075`/`103AT` NTC), `ALERT→STO` & 8바이트 CAN-FD 열 텔레메트리** |
| [24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md](./docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md) | **골반 추진 보행 의도 · Hip-Hiking 자동 보상 · 15-IMU 분산 관절 융합** |
| [25-clinical-gait-speed-credibility-and-realtime-validation.md](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md) | **임상 보행 속도 신뢰성 기준 (`0.258 m/s`, Louie 2015) & `1.00×` 실시간 GIF 검증** |
| [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) | **PCB 커넥터 방향(`47/47`) · Rev 6.3 공식 실리콘 핀아웃·발주 ZIP 감사(`1,034 FPs`, `7/7 ERC 0`, 15구역 회로도) · 케이블 BOM** |
| [27-unified-realtime-telemetry-and-control-room.ko.md](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) | **BLE 완전 배제 · 무부하 실시간 관제(`CAN-FD` 0% 스니퍼 / `LAN9252` DMA / `RTT` / `microSD`) · 열 시뮬 검증** |

### 신규 — 레고식 0→완성 조립 매뉴얼 & 통합 실시간 관제 / 모터 발열 검증

<p align="center">
  <img src="assets/GaitLite_W1_LEGO_Manual_Preview.png" alt="GaitLite-W1 레고식 조립 매뉴얼 프리뷰" width="49%" />
  <img src="assets/EXO12DOF_LEGO_Manual_Preview.png" alt="EXO-12DOF 레고식 조립 매뉴얼 프리뷰" width="49%" />
</p>
<p align="center">
  <img src="assets/unified_control_room_and_motor_thermal.png" alt="모터 발열 시뮬레이션 & 4계층 통합 실시간 관제 아키텍처" width="92%" />
</p>
<p align="center">
  <sub><strong>조작 우선순위(Dual-Mode HMI):</strong> ① 1순위 기본: 백팩/본체 물리 버튼(<code>SW_PWR/MODE/ARM</code> + E-Stop) → ② 2순위 확장: 유선 핸드헬드 리모컨 / 착탈식 <code>CrutchUI-2L</code> 스마트 목발 포드(<code>5 V</code> RS-485, 일반 목발 시 IP54 캡) → ③ 3순위 관제: BLE 6.0 UI / <code>1 kHz</code> EtherCAT 관제실(<a href="./samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html">오프라인 통합 모니터 HTML</a>).</sub>
</p>
| **8대 하드웨어·조립·출하 명세서 (`.ko.md`)** | [EXO CAD](./docs/CAD_DESIGN_SPECIFICATION.ko.md) · [GW1 CAD](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md) · [배터리/BMS](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · [전장/하네스](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · [통신 SI](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · [EXO 조립](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md) · [GW1 조립](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md) · [출하 감사](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 28종 스킬 + Antigravity 공식 Robotics/CAD/Blender 플러그인 7단계 Co-Design 가이드 |

---

## 설치 방법 (Claude Code · OpenAI Codex · Google Antigravity)

3개 에이전트 모두에서 **28종 스킬 전체를 플러그인으로 한 번에 설치**할 수 있습니다.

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

> **Python 런타임 (`uv`):** 모든 핵심 스크립트는 [`pyproject.toml`](./pyproject.toml)과 [`.python-version`](./.python-version)(`3.12`, `[tool.uv] package = false`)에 고정된 **외부 의존성 0개** 구조입니다. 기본 실행은 `uv run python ...`, 선택 패키지(`mujoco`/`build123d`/`scikit-rf`)는 `uv run --extra sim|cad|rf python ...`으로 실행하세요.

```bash
# uv로 28종 스킬 단위 테스트 일괄 실행 (535개 테스트)
for d in skills/*/scripts; do
  uv run python -m unittest discover -s "$d" -p "test_*.py" -v
done

# TypeScript 브리지 테스트 (6개 검증)
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## 리포지토리 구조

```text
gait-robotics-skills/
├── .python-version                    # uv 고정 Python 3.12
├── pyproject.toml                     # uv 설정 (코어 무의존성 + sim/cad/rf extra)
├── plugin.json                        # Antigravity 네이티브 매니페스트 (v1.49.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code 플러그인 매니페스트
│   └── marketplace.json               # Claude Code 마켓플레이스 카탈로그
├── .codex-plugin/plugin.json          # OpenAI Codex 플러그인 매니페스트
├── .agents/plugins/marketplace.json   # OpenAI Codex 마켓플레이스 카탈로그
├── .github/workflows/ci.yml           # 자동 CI (uv / Python 3.12 + Bun)
├── assets/logo.svg                    # 벡터 플러그인 로고
├── rules/AGENTS.md                    # 공통 SI·REP-103·uv·하드웨어/제어 안전 규칙
├── docs/                              # 딥리서치 논문 정리 + SKILLS-SPECIFICATION.md
├── samples/                           # 완성형 레퍼런스 로봇 2종 (EXO-12DOF · GaitLite-W1)
├── skills/                            # 독립형 28종 풀스택 스킬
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
