<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>End-to-end 29-skill Agent Plugin Suite for clinical gait-rehabilitation robots and lightweight (&lt; 3 kg) daily walking-assistance wearables</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.50.0-06B6D4?style=flat-square" alt="Version v1.50.0" />
  <img src="https://img.shields.io/badge/skills-29%20Full--Stack-0EA5E9?style=flat-square" alt="29 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-723%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="723 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/PCBs-7%20Boards%20%C2%B7%201%2C034%20FPs%20%C2%B7%200%20DRC-8B5CF6?style=flat-square" alt="7 PCBs 1,034 FPs 0 DRC" />
  <img src="https://img.shields.io/badge/connectors-47%2F47%20Outward-14B8A6?style=flat-square" alt="47/47 Outward Connectors" />
  <img src="https://img.shields.io/badge/3D%20Print-201%20Unique%20STLs%20%C2%B7%2029%203MF-F97316?style=flat-square" alt="201 Unique STLs and 29 3MF Plates" />
  <img src="https://img.shields.io/badge/docs-26%20Guides%20%2B%20arXiv%20PDF-EC4899?style=flat-square" alt="26 Docs + arXiv PDF" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="https://jaichangpark.github.io/gait-robotics-skills/">Live Showcase</a> ·
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">Skills Specification</a> ·
  <a href="./docs/README.md">Deep Research Docs</a> ·
  <a href="./samples/README.md">Samples (3 Robots: HEAVY / NORMAL / LIGHT)</a> ·
  <a href="./CHANGELOG.md">Changelog</a> ·
  <a href="./CONTRIBUTING.md">Contributing</a>
</p>

---

> A standalone, shareable, **cross-agent plugin suite** for **Google Antigravity**, **Claude Code**, and **OpenAI Codex** covering the full engineering stack — from **perception & active control algorithms**, **zero-heap C++20/C99 codegen & ROS 2 `ros2_control`**, and **Blender CAD / URDF / MJCF** through **FOC firmware**, **modular PCB / BLDC motor-driver hardware (IPC-2221 / KiCad / Ngspice)**, **system-level electrical harness & battery/E-Stop design**, **lightweight daily-wear UX**, and **HIL / ISO 14971 / clinical MCID validation**.

---

## What's Inside — 3-Tier Reference Robots (`HEAVY` · `NORMAL` · `LIGHT`) & Verified Deliverables

> **3-Tier Lineup** — **`HEAVY` (`TitanStride-H48`)** [`heavy-48v-gait-assist/`](./samples/heavy-48v-gait-assist/) (`150 kg` load, Rev 2.8 3-axis telescoping) · **`NORMAL` (`EXO-12DOF`)** [`exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/) (`100 kg` Complete-SCI) · **`LIGHT` (`GaitLite-W1`)** [`gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/) (`2.44 kg` Daily Hip) · [**3-Robot Simultaneous Assembly Video (`45 s`)**](./samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4)

> **Everything is generated, cross-verified, and ready to explore** — jump directly to [Samples](./samples/README.md) · [arXiv Paper PDF](./docs/paper/main.pdf) · [27 Research Docs](./docs/README.md) · [Connector & Cable BOM (`docs/26`)](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) · [Real-Time Telemetry & Thermal (`docs/27`)](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) · [28 Skills Matrix](#28-skill-suite-matrix-5-engineering-domains) · [Install](#installation-claude-code--openai-codex--google-antigravity).

| Deliverable Layer | **`NORMAL` (`EXO-12DOF`)** ([`samples/exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/))<br/>Hospital Complete-SCI (`100 kg` patient + `35.30 kg`) | **`LIGHT` (`GaitLite-W1`)** ([`samples/gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/))<br/>Daily Community Hip Assist (`2.44 kg` non-WB) |
| :--- | :--- | :--- |
| **Mechanical CAD & IP54 Cases** | `ASM-100..500` real OpenCASCADE B-Rep `.step`/`.stl`, dual-zone chimney louvers, IP54 `USB-C/microSD` door, `58.4 V` dock, dual `TMP117` lumbar probes ([Spec](./docs/CAD_DESIGN_SPECIFICATION.ko.md)) | Single-piece `234×92×36 mm` `LW_104` case (`< 250 mm` bed), `LW_110B` IP54 TPU flap, micro-louvers, flush `LW_101B` `TMP117` probe ([Spec](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)) |
| **3D-Printable Packs (`.stl`/`.3mf`)** | **`120` unique / `125` watertight STLs** · **`22` `.3MF` build plates** (`241` COTS excluded) ([Guide](./samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) | **`81` unique / `81` watertight STLs** · **`7` `.3MF` build plates** (`114` COTS excluded) ([Guide](./samples/gaitlite-w1-daily-wearable/cad/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) |
| **KiCad 10 + Kelvin PCBs (`1,034 FPs` · `Rev 6.3`)** | **5 boards (`703 FPs`)**: `PelvicHub-8L` (`239`, `LAN9252 DS00001909` + `H7 HSE/LSE` + `J_CUFF_FIT`) · `JointRing-6L` (`145`, `DRV8353RS SLVSES1` + `SDO` PU) · `Exo-BMS-Charger-4L` (`155`, `BQ76952 SLUSDU1`) · `FootGRF-4L` (`105`, `ADS1256 SBAS288` + `J_HEEL_CUP`) · `CrutchUI-2L` (`59`) — **`0/0 DRC · 7/7 ERC 0 · 5/5 ZIPs ready`** | **2 boards (`331 FPs`)**: `GaitLite-4L` (`275`, `+R_OSC_EXT` + `2-ch FOC CSA` + `J_HMI_PANEL`) · `GaitLite-BMS-6S-4L` (`56`, `BQ76942 VC10-VC9`) — **`0/0 DRC · 7/7 ERC 0 · 2/2 ZIPs ready`** |
| **HMI / Remote / Button CAD & Real MuJoCo×C99 HIL (`Rev 5.4`)** | **`EXO-HMI-701`** real B-Rep `.STEP`/`.STL`/JIS A1 ([sheet](./assets/exo_hmi_remote_buttons_sheet.png)) · **[Real MuJoCo 4.2.0 × C99 HIL GIF](./assets/demo_mujoco_c99_real_hil_closed_loop.gif)** (`91.2° fall → 2.97° upright`, `3,211` blocked, **`6/6` (`0x3F`) gates**, **`4,800/4,800` CRC-16**) · [`docs/27` 436 B Hub + 6-Gate](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) · *Unit-test proxy HTML:* [`algorithm_simulation_lab.html`](./samples/exo-12dof-sci-rehab/sim/algorithm_simulation_lab.html) | **`GW1-HMI-701`** real B-Rep `.STEP`/`.STL`/JIS A1 ([sheet](./assets/gw1_hmi_remote_buttons_sheet.png)) · [`112 B` Hub](./samples/gaitlite-w1-daily-wearable/firmware_control/gait_telemetry_hub.h) + [`6-Gate C99`](./samples/gaitlite-w1-daily-wearable/firmware_control/gait_sensor_health_gate.h) |
| **LEGO 0→Finish Manuals (Both Editions)** | [**Hybrid PDF**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Hybrid.pdf) · [**Pure Eng PDF**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Engineering.pdf) · [**Flipbook**](./samples/exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Flipbook.html) (`14` steps / `9` bags) | [**Hybrid PDF**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Hybrid.pdf) · [**Pure Eng PDF**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Engineering.pdf) · [**Flipbook**](./samples/gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Flipbook.html) (`12` steps / `8` bags) |
| **Cable / Connector & Power Tree** | `48 V 15S4P LiFePO4`, 8-rail Power Tree, 3D B-Rep voltage/current map, `JST-GH`/`XT60`/`CAT6A`/`TC2030` BOM ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) | `21.6 V 6S1P 21700` (`97.2 Wh`), 6-rail Power Tree, 3D B-Rep voltage/current map, `XT30`/`Phoenix`/`JST-GH` BOM ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) |
| **JIS/ISO Drawings & Assembly Guides** | 8-sheet ISO PDF + 18 part fab sheets + motor↔frame Loctite + **160 PNs / 1,993 pcs** WI ([Guide](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md)) | 7-sheet ISO PDF + 12 part fab sheets + Real B-Rep leg frame Rev 5.0 + **51 PNs / 146 pcs** WI ([Guide](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md)) |
| **Thermal, Storage & Safety** | `TMP1075` + `TMP117` (`39.5/41.0°C ALERT→STO`) + `RT_FET` + `103AT` stator NTC, `microSD` primary + `DNP` `FRAM` ([`docs/23`](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) | `RT_FET_L/R` + `J_STATOR_NTC` + `TMP117` skin (`ALERT→STO`), `microSD` primary + `DNP` `NAND/FRAM` ([`docs/23`](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md)) |
| **Clinical Sim & Interactive Viewers** | `1.00×` real-time MuJoCo + **`MyoSuite/MyoLegs` 80-muscle (`0.258 m/s`, Louie 2015)**, HTML5 sim, [QDD Cutaway](./samples/exo-12dof-sci-rehab/hardware/illustrate/exo12dof_qdd_cutaway.html) ([`docs/25`](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md)) | `2-DOF` hip assist sim, zero-heap C++20/C99 + BLE 6.0 GATT, [Hip Cutaway](./samples/gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html) |
| **Orchestrator & V&V 40 Gate** | **`21/21` stages · `10/10` gates · `16/16` ASME V&V 40 corners · PASS** ([Dossier](./samples/exo-12dof-sci-rehab/release_dossier/ORCHESTRATION_SUMMARY.md)) | **`23/23` stages · `10/10` gates · `16/16` ASME V&V 40 corners · PASS** ([Dossier](./samples/gaitlite-w1-daily-wearable/release_dossier/ORCHESTRATION_SUMMARY.md)) |

---

## Live Clinical 3D Simulation Showcase

<p align="center">
  <img src="assets/system_master_blueprint.png" alt="Master Full-System Architecture Blueprint (17 PCBs, 12-DOF, Dual-Source Power, 15x IMU, BLE 6.0/6.2, 16x TC2030 SWD, 794 PDN Capacitors)" width="880" />
</p>
<p align="center">
  <sub><strong>Full-System Master Architecture Blueprint</strong>: <code>100–240 VAC 2×MOPP</code> + <code>48 V 15S4P LiFePO4</code> dual-source power · <strong>BLE 6.0/6.2 / Wi-Fi 6 (<code>nRF54L15</code> / <code>ESP32-C5</code>)</strong> smartphone app firewall · <code>PelvicHub-8L</code> + <code>12× JointRing-6L</code> + <code>2× FootGRF-4L</code> + <code>2× CrutchUI-2L</code> · <strong><code>15× ICM-42688-P</code> IMUs</strong> · <strong><code>16× TC2030</code> pogo SWD</strong> · <strong><code>794</code> PDN capacitors</strong> (<code>Z_pdn &lt; 99 mΩ</code>) · Dual-NC hardware STO.</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_clinical_rehab.gif" alt="102 kg Wearable 12-DOF Clinical Rehab Exoskeleton Simulation with Spotter Therapists" width="860" />
</p>
<p align="center">
  <sub><strong>Built end-to-end with this skill suite</strong>: <strong>Real Rev 6.1 OpenCASCADE B-Rep CAD mounted 1:1 in MuJoCo (<code>ASM-100..500</code>, 73 OBJs)</strong> + <strong>bilateral Loftstrand forearm crutches (<code>CrutchUI-2L</code>) &amp; clinical parallel rehab handrails</strong> + <strong><code>PEL-125</code> therapist spotter grab handles &amp; <code>PEL-126</code> overhead BWS D-rings</strong> + left/right accompanying physical therapists + full clinical workflow (<strong>Seated Donning → Sit-to-Stand → Squat Strength Training → Stand-to-Sit → Clinical ZMP 4-Rocker Gait Training</strong>: <code>48–51 spm</code> · <code>41.1–41.3 cm</code> step · <code>45–47%</code> double support · <code>58.4°</code> knee · <code>−13.8°</code> hip ext · <code>≤ 7.2°</code> tilt) + live 3D COM/foot trails &amp; telemetry (<a href="assets/demo_mujoco_3d_sim.gif"><strong>Unobstructed Side-3/4 Parallel Bars GIF</strong></a>).</sub>
</p>

<details>
<summary><strong>Expand: Treadmill BWS, Coronal Sway Stress & 135.3 kg FOC Telemetry GIFs (3 more)</strong></summary>

<p align="center">
  <img src="assets/demo_treadmill_bws_rehab.gif" alt="Medical Rehab Treadmill + Overhead Ceiling BWS Harness Gantry (20% Body-Weight Unloading) with PEL-125 Grab Handles & PEL-126 ISO 10535 D-Rings" width="860" />
</p>
<p align="center">
  <sub><strong>Medical Rehab Treadmill + Overhead Ceiling BWS Harness Gantry (<code>ZeroG / LiteGait</code>-class)</strong>: Galilean-exact zero-slip belt cleats, bilateral handrails, console E-Stop, and orange harness straps physically anchored to <strong><code>PEL-126</code> forged D-rings (<code>ISO 10535 ≥ 2,500 N</code>)</strong> + <strong><code>PEL-125</code> rear therapist grab handles</strong> (tied directly to the internal <code>PEL-101</code> aluminum spine). Verified <code>0% / 20% / 30%</code> partial unloading + pendulum stabilization (<code>20% BWS: 201 N · GRF 802 N · 46–50 spm · 40.3–40.5 cm · 47–48% DS · 0 arrests</code>). Lightweight <code>GaitLite-W1</code> (<code>2.44 kg</code> non-WB) intentionally omits handles/D-rings.</sub>
</p>

<p align="center">
  <img src="assets/demo_coronal_sway_stress_test.gif" alt="Coronal Sway, Lateral Stagger & Extreme Field-Stress Test in MuJoCo (3D Force Vector Arrow, CrutchUI-2L Bracing & Counter-Torques)" width="860" />
</p>
<p align="center">
  <sub><strong>Coronal Sway / Lateral Stagger &amp; 3-Tier Extreme Field-Stress Test (500 Hz MuJoCo)</strong>: 3-Act walk (<code>+95 N</code> hemiplegic lean → <code>±105–230 N</code> L/R stagger wave → <code>+180 N</code> shove + <code>+75 Nm</code> knee spasm; <code>max roll 12.0° · 11 steps · fell=False</code>) with reactive <code>hip_roll/ankle_roll</code> torque boost, lateral DOB, Capture-Point foot widening (<code>23→34.5 cm</code>), anti-buckle reflex, and <code>CrutchUI-2L</code> bracing. Real tipping boundary: <strong>Unassisted Exo</strong> <code>+60–70 N PASS / ≥90 N FALL</code> · <strong>+<code>CrutchUI-2L</code></strong> <code>+60..260 N PASS (≤4.8°)</code> · <strong><code>PEL-126</code> 20% BWS</strong> <code>+160 N PASS / +220 N BWS_CAUGHT (23.4°)</code> (<a href="assets/coronal_sway_field_stress_matrix.png"><strong>8-Scenario &amp; 3-Tier Stress Matrix PNG</strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_full_load_135kg_motor_telemetry.gif" alt="135.30 kg Full-Load (100 kg Patient + 35.3 kg Rev 6.1 Exo) MuJoCo Walk with Live PMSM FOC Current, Voltage, Torque & Control Tracking Oscilloscope" width="860" />
</p>
<p align="center">
  <sub><strong><code>135.30 kg</code> Full-Load Dynamics &amp; Live FOC Motor Telemetry (<code>100 kg</code> Winter Patient + <code>35.3 kg</code> Rev 6.1 Exo · 500 Hz MuJoCo)</strong>: Real-time 4-channel oscilloscope (<code>q_ref vs q_act</code> <strong><code>2.87°</code> RMS</strong> · Torques <code>≤260 Nm</code> · FOC <code>Iq_pk 47.4 A</code> · <code>48 V 15S4P</code> bus <strong><code>44.5–48.01 V</code></strong> / <code>I_bus_pk 63.0 A</code> / <code>SVPWM 64.0%</code> / <strong><code>521 W · 1.88 h</code></strong>). Caught real undersized-winding bottleneck (<code>qdd_9p75: 3,738 W · 102 A · 151.5% SVPWM · 37.5 V</code> → fixed with <code>clinical_24_1</code> <code>24:1/20:1, 0.14/0.18 Ω</code>, <a href="assets/motor_voltage_current_torque_135kg.png"><strong>12-Joint Voltage/Current/Torque Report PNG</strong></a>).</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_disorder_before_after_exo.gif" alt="4-Disorder Before (No Robot) vs After (With 12-DOF Rev 6.1 Exo) Split-Screen MuJoCo 500 Hz Simulation GIF" width="860" />
</p>
<p align="center">
  <sub><strong>4-Disorder Before/After Exoskeleton (<code>500 Hz</code> MuJoCo · <code>1.00× REAL-TIME</code> · Live Distance Bars &amp; ΔHUD · <code>175 cm / 75 kg / EU 41</code>)</strong>: Left = bare patient (<strong>No Robot</strong>), Right = same patient in <strong>Rev 6.1 12-DOF Exo</strong>. <strong>Complete SCI</strong> <code>Collapse 0.01 m / pelZ 0.47 m</code> → <strong><code>1.55 m / 0.89 m / 35.2 cm</code></strong> · <strong>Stroke (R-Hemi)</strong> <code>0.81 m / 16.0 cm / Clr 3.3 cm</code> → <strong><code>1.37 m / 33.2 cm / 5.8 cm</code></strong> · <strong>Parkinson's FOG</strong> <code>0.10 m / 1.9 cm</code> → <strong><code>1.69 m / 36.5 cm</code></strong> · <strong>Sarcopenia</strong> <code>0.38 m / 7.9 cm</code> → <strong><code>1.34 m / 32.4 cm</code></strong> (<a href="assets/disorder_and_anthropometry_verification.png"><strong>4-Panel Verification Dashboard PNG</strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_incomplete_sci_and_cp_crouch_before_after.gif" alt="Incomplete SCI (AIS C/D) & Cerebral Palsy Crouch Gait Before (No Robot) vs After (+Rev 6.1 12-DOF Exo) MuJoCo 500 Hz GIF" width="860" />
</p>
<p align="center">
  <sub><strong>Missing Clinical Pathologies Added — Incomplete SCI (AIS C/D) &amp; CP Crouch Gait (<code>500 Hz</code> MuJoCo · <code>1.00× REAL-TIME</code>)</strong>: <strong>Incomplete SCI</strong> <code>0.09 m / pelZ 0.846 m / 1.9 cm</code> → <strong><code>1.56 m / 0.891 m / 33.4 cm / Clr 5.4 cm</code></strong> · <strong>CP Crouch Gait</strong> <code>0.11 m / crouched pelZ 0.787 m / 2.2 cm</code> → <strong><code>1.54 m / upright 0.892 m (+10.5 cm) / 32.7 cm / Clr 5.4 cm</code></strong>.</sub>
</p>

<details>
<summary><strong>Expand: Clinical Field Compensations & Anatomical 18-Muscle pHRI GIFs (2 more)</strong></summary>

<p align="center">
  <img src="assets/demo_clinical_field_compensations.gif" alt="Real-World Clinical Field Scenarios: Complete SCI PT Spotter + Ceiling BWS Harness, Foot-Drag Circumduction & Waist/Pelvic Gait GIF" width="860" />
</p>
<p align="center">
  <sub><strong>Real-World Clinical Field Scenarios (<code>500 Hz</code> MuJoCo · <code>175 cm / 75 kg / EU 41</code>)</strong>: (1) <strong>Complete SCI</strong> <code>0 Nm Collapse</code> → <strong>Rev 6.1 Exo + Physical Therapist spotting <code>PEL-125</code> handle (<code>3.9 N</code>) + <code>20%</code> Ceiling BWS (<code>PEL-126, 216 N</code>) + <code>CrutchUI-2L</code></strong> (<code>39.7 cm · Roll 5.6°</code>); (2) <strong>Foot-Drag &amp; Circumduction</strong> <code>Drag 76% / Arc 10.8 cm / R-Clr 2.4 cm</code> → <strong><code>Drag 12% / Arc 8.0 cm / R-Clr 5.8 cm</code></strong>; (3) <strong>Waist / Pelvic Gait (Trendelenburg/Hip-Hiking)</strong> <code>Roll 11.7° / Yaw 10.3° / Step 8.0 cm</code> → <strong><code>Roll 6.6° / Yaw 5.1° / Step 37.0 cm</code></strong> (<a href="assets/clinical_field_compensations_verification.png"><strong>4-Panel Field Dashboard PNG</strong></a> · <a href="docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md"><strong>Research &amp; Lessons <code>docs/15</code></strong></a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_anatomical_musculoskeletal_phri.gif" alt="TRUE 18-Muscle Rajagopal Anatomical Before (No Robot) vs After (+Rev 6.1 Exo) & Rigid vs ±15 mm ICR MuJoCo 500 Hz GIF" width="860" />
</p>
<p align="center">
  <sub><strong>TRUE 18-Muscle Anatomical Before vs After &amp; Soft-Tissue pHRI (<code>500 Hz</code> MuJoCo <code>4.2</code> · <code>1.00× REAL-TIME</code> · 18 Rajagopal Muscles)</strong>: <strong>Act 1 Complete SCI</strong>: <code>NO ROBOT falls (0.01 m / pelZ 0.47 m)</code> → <strong><code>+Rev 6.1 walks 1.67 m / pelZ 0.893 m / 36.5 cm</code></strong> · <strong>Act 2 Spastic Stroke (MAS 3)</strong>: <code>0.61 m / 13.2 cm / Clr 3.8 cm</code> → <strong><code>1.18 m / 29.2 cm / Clr 6.0 cm / 24.4 kPa</code></strong> · <strong>Act 3 Rigid 1-Axis Knee vs ±15 mm ICR</strong>: <strong><code>41.3 kPa / 150.2 N (ULCER WARN)</code></strong> → <strong><code>26.3 kPa (-36%) / 104.3 N (-31%)</code></strong> (<a href="assets/anatomical_musculoskeletal_phri_verification.png"><strong>4-Panel Anatomical PNG</strong></a> · <a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a>).</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_myosuite_80muscle_cosim.gif" alt="TRUE 80-Muscle MyoSuite / MyoLegs BEFORE (No Robot) vs AFTER (OUR Real OpenCASCADE B-Rep Rev 6.1 Exo) MuJoCo 3.17.0 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>TRUE 80-Muscle MyoSuite/MyoLegs × OUR Real OpenCASCADE B-Rep CAD (<code>ASM-100..500</code>, 73 <code>.obj</code> parts · MuJoCo <code>3.17.0</code> · <code>1.00× REAL-TIME · 9.0 s · Fy=0 N</code> · Real Motor Caps <code>165/130/85 Nm</code>)</strong>: Left = bare 80-muscle SCI patient (<code>NO ROBOT, act=0.05</code>: <strong><code>1.18 m (0.132 m/s) · pelZ 0.754 m · lift 3.2 cm · GRF 7.8% BW</code></strong>). Center = exact same 80-muscle patient wearing <strong>our actual 1:1 B-Rep <code>Rev 6.1</code> exoskeleton</strong> (<strong><code>pelZ 0.926 m (+17.2 cm) · 1.99 m (0.221 m/s) · lift 8.7 cm · GRF 65.8% BW · H/K/A 165/93/58 Nm · Bolt SF_slip 1.54 · CFRP SF_fat 3.00 PASS</code></strong>; virtual BWS <code>34.4% BW</code>). (<a href="assets/myosuite_80muscle_all_disorders_dashboard.png"><strong>6-Panel Multi-Disorder &amp; Reaction Dashboard PNG</strong></a> · <a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a> · <a href="docs/25-clinical-gait-speed-credibility-and-realtime-validation.md"><strong><code>docs/25</code></strong></a>).</sub>
</p>

<details>
<summary><strong>Expand 5 More 80-Muscle MyoSuite/MyoLegs Gait-Disorder Simulations &amp; Reverse-Reaction Structural Audit (Stroke · CP Crouch · Parkinson's FOG · Elderly Sarcopenia · Foot-Drop/Trendelenburg)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80muscle_all_disorders_dashboard.png" alt="6-Disorder 80-Muscle MyoSuite/MyoLegs Before/After & Reverse-Reaction Bolt/CFRP Structural Integrity 6-Panel Dashboard" width="860" />
</p>

| Disorder (80-Muscle `MyoLegs`, `1.00× REAL-TIME`) | BEFORE (`NO ROBOT`) | AFTER (`OUR B-Rep Rev 6.1`, `≤165/130/85 Nm`) | Peak `H/K/A` (Nm) | Min Bolt Slip `SF` (`≥1.50`) | `THG-304` CFRP `10⁷` `SF` (`≥1.50`) | Virtual BWS Proxy |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **Complete SCI (AIS A/B)** | `1.18 m · pelZ 0.75 m · lift 3.2 cm · GRF 7.8%` | **`1.99 m (0.22 m/s) · 0.93 m · 8.7 cm · 65.8%`** | `165 / 93 / 58` | **`1.54` PASS** | **`3.00` PASS** | `34.4% BW` |
| **Stroke R-Hemiplegia** (`R-Knee` stiff + foot-drop) | `-1.31 m · pelZ 0.79 m · R-lift 0.0 cm · R-knee 0.5°` | **`+1.63 m (0.18 m/s) · 0.95 m · 9.0 cm · 69.4°`** | `165 / 128 / 85` | **`1.51` PASS** | **`3.17` PASS** | `23.8% BW` |
| **CP Crouch Gait** (bilat. hams/psoas spasticity) | `1.14 m · pelZ 0.60 m · R-knee 104° · GRF 10.5%` | **`2.23 m (0.25 m/s) · 0.91 m · 11.5–72° · 60.0%`** | `165 / 126 / 54` | **`1.54` PASS** | **`3.04` PASS** | `39.9% BW` |
| **Parkinson's FOG** (`3.2–6.2 s` freeze + `6 Hz` tremor) | `0.80 m · pelZ 0.76 m · 80-Mus 61% spike` | **`1.11 m (0.12 m/s) · 0.93 m · no freeze · 66.7%`** | `165 / 130 / 85` | **`1.51` PASS** | **`2.61` PASS** | `33.4% BW` |
| **Elderly Sarcopenia** (`Act 1/2`, global weakness) | `1.70 m · pelZ 0.67 m · lift 2.6 cm · GRF 9.7%` | **`1.80 m (0.27 m/s) · 0.93 m · 9.9 cm · 68.0%`** | `165 / 95 / 55` | **`1.54` PASS** | **`2.56` PASS** | `31.9% BW` |
| **R-Foot-Drop & Trendelenburg** (`Act 2/2`, `glmed_r=0.02`) | `0.60 m · pelZ 0.77 m · Roll 15.4° · GRF 30.5%` | **`1.38 m (0.21 m/s) · 0.93 m · Roll 2.1° (-86%)`** | `165 / 106 / 85` | **`1.51` PASS** | **`3.33` PASS** | `32.6% BW` |

<p align="center">
  <img src="assets/demo_myosuite_80m_stroke_hemiplegia.gif" alt="80-Muscle MyoSuite Stroke Right-Hemiplegia & Spastic Foot-Drop Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_cp_crouch.gif" alt="80-Muscle MyoSuite Cerebral Palsy Crouch Gait Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_parkinsons_fog.gif" alt="80-Muscle MyoSuite Parkinson's Rigidity & Freezing of Gait Before vs After GIF" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_sarcopenia_footdrop.gif" alt="80-Muscle MyoSuite Elderly Sarcopenia and Right Foot-Drop / Trendelenburg 2-Act Before vs After GIF" width="840" />
</p>

<sub><em>Transparency note:</em> Every <code>+EXO</code> run calls <code>mujoco.mj_rnePostConstraint</code> at <code>500 Hz</code> to verify Newton-3rd-law reverse reaction loads (<code>cfrc_int</code>) against real hardware ratings (<code>165/130/85 Nm</code>), <code>MAT-02/04/06</code> bolt friction-slip (VDI 2230, <code>SF≥1.50</code>) + dowel shear backups, and <code>THG-304/SHK-404</code> CFRP 10⁷ fatigue limits. Overhead BWS forces (<code>23.8–39.9% BW</code>) approximate harness/crutch stabilization since no physical crutches are attached in the <code>MyoLegs</code> scene.</sub>

</details>

<details>
<summary><strong>NEW: Hospital Rehab 3-Tier Assist (Overhead BWS · Rear/Side PT · CrutchUI-2L) &amp; Live 7-IMU 3D Spatial Frame Estimation (<code>docs/30</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_hospital_rehab_assist_dashboard.png" alt="Hospital Rehab Assist 4-Panel Load Sharing and Structural Safety Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif" alt="80-Muscle Complete SCI with visible Overhead BWS PEL-126 & Rear PT holding PEL-125" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_side_pt_stroke.gif" alt="80-Muscle Stroke R-Hemiplegia with visible Overhead BWS & Side PT BLE Remote" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_rehab_3tier_progression.gif" alt="80-Muscle 3-Act Hospital Rehab Progression: BWS + Rear PT + Side PT + CrutchUI-2L" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_7imu_spatial_frame_estimation.gif" alt="Live 7-IMU (Waist 1, Hip L/R 2, Knee L/R 2, Ankle L/R 2) 3D Spatial Frame Estimation inside MuJoCo 3.17.0 x MyoLegs" width="840" />
</p>

<sub><strong>Live 7-IMU <code>EXO_7IMU_LOGICAL</code> × Real <code>MultiImuSpatialEstimator</code> (<code>100 Hz</code> inside <code>MuJoCo 3.17.0</code>):</strong> <code>GT 1.985 m vs Est 2.000 m</code> (<strong><code>ODOM RMSE 1.38 cm</code></strong>) · <strong><code>R-Knee RMSE 1.12°</code></strong> · <code>BMM350</code> motor-EMI gate (<strong><code>518 accepted / 190 blocked &gt;15 A</code></strong>) · <code>Yaw unc. 2.87°</code>. Full details: <a href="docs/30-myosuite-80muscle-hospital-rehab-bws-pt-crutch-cosim.md"><strong><code>docs/30</code></strong></a>.</sub>

</details>

<details>
<summary><strong>NEW: <code>100 kg</code> SCI Torque Envelope (<code>NO ROBOT | 165 M5 | 200 M6</code>, Real B-Rep CAD) &amp; 80-Muscle Cuff Tightness Sweep (<code>docs/31</code>)</strong></summary>

<p align="center">
  <img src="assets/100kg_sci_torque_envelope_dashboard.png" alt="100 kg Complete SCI Torque Envelope Dashboard" width="840" /><br/>
  <img src="assets/demo_100kg_sci_torque_envelope_stress_test.gif" alt="100 kg Complete SCI 3-Panel Torque Stress Test: NO ROBOT vs 165/130 (M5) vs 200/180 (M6)" width="840" /><br/>
  <img src="assets/myosuite_80m_cuff_tightness_sweep_dashboard.png" alt="MyoLegs 80-Muscle Cuff Tightness Sweep Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_tight_vs_loose_cuff.gif" alt="MyoLegs 80-Muscle 3-Panel Cuff Fit Test: NO ROBOT vs Loose Cuff vs Tight Fitted (Cam-Ratchet)" width="840" />
</p>

<sub><strong>3-Panel Verified Limits (<code>docs/31</code>):</strong> Both GIFs show <strong><code>1. NO ROBOT</code></strong> on the left. With real Rev 6.1 B-Rep CAD at <code>135.30 kg</code>: Level Walk (<code>20% BWS</code>) &amp; <code>8°</code> Ramp <strong>PASS</strong> on both tiers (<code>165 M5 SF 1.54</code> / <code>200 M6 SF 2.03</code>); unassisted <code>Sit-to-Stand</code> &amp; <code>16 cm Stair</code> <strong>PASS</strong> on <code>200/180/110 (M6)</code> while <code>165/130/85 (M5)</code> requires <code>+25%</code> crutch / <code>+30%</code> handrail assist. Collared cuff sweep (<code>14.6–90.9 mm</code> slip, zero mid-air detachment): only <code>TIGHT_CLINICAL (cam-ratchet 100%)</code> passes (<code>9.8 cm, 14.6 mm, pelZ 0.929 m</code>); loose cuffs sag to <code>0.856 m</code> &amp; drop GRF <code>67.4%→31.4% BW</code>.</sub>

</details>

<details>
<summary><strong>NEW: 80-Muscle Incomplete SCI (<code>AIS C/D</code>) AAN &amp; C99 Loose-Cuff Safety Interlock (<code>docs/32</code> · Rev 6.2 C-Arch)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_incomplete_sci_aan_dashboard.png" alt="Incomplete SCI AIS C/D AAN vs Stiff Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_incomplete_sci_aan.gif" alt="MyoLegs 80-Muscle Incomplete SCI AIS C/D: NO ROBOT vs Stiff vs AAN GIF" width="840" /><br/>
  <img src="assets/myosuite_80m_cuff_slip_interlock_dashboard.png" alt="MyoLegs Loose-Cuff Fault Interlock Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_cuff_slip_interlock.gif" alt="MyoLegs 80-Muscle Cuff-Slip Interlock: NO ROBOT vs Unprotected vs FSR+IMU Safe-Hold GIF" width="840" />
</p>

<sub><strong><code>6/6</code> AAN Gates PASS &amp; C99 Parity (<code>docs/32</code>):</strong> Both GIFs show <strong><code>1. NO ROBOT</code></strong> on the left with <strong>Rev 6.2 <code>PEL-102B</code> 95 mm C-Arch CAD</strong>. Incomplete SCI (<code>28% R / 42% L</code>): AAN Cooperative walks <strong><code>2.18 m (+114%)</code></strong>, cuts exo energy <strong><code>1,908→811 J/m (−57.5%)</code></strong>, and raises human voluntary share <strong><code>43.8%→56.5%</code></strong>. Loose-cuff interlock (<code>cuff_fit_safety_interlock.h</code>, zero-heap C99): detects <code>t=3.60 s</code> loosening in <strong><code>196.0 ms</code></strong>, enters upright <code>SAFE_HOLD</code> (<code>angSlip 2.2°→1.2°</code>, <code>torque_scale ≤ 1.0×</code>).</sub>

</details>

<details>
<summary><strong>NEW: Paralytic Shoe-On-Robot Foot-Sensor Resilience (<code>docs/33</code>) &amp; Clean-Room IP/Anti-Imitation Guide (<code>docs/34</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_paralytic_shoe_contact_dashboard.png" alt="MyoLegs 80-Muscle Paralytic Shoe Foot-Sensor Resilience Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_paralytic_shoe_contact.gif" alt="MyoLegs 80-Muscle Paralytic Shoe Foot-Sensor Resilience: NO ROBOT vs Legacy vs Paralytic Shoe-Aware GIF" width="840" />
</p>

<sub><strong>Paralytic Shoe Foot-Sensor Resilience (<code>docs/33</code> · Zero-Heap C99 <code>paralytic_shoe_foot_contact.h</code>):</strong> Real MuJoCo <code>3.17.0 mj_contactForce</code> × 80-muscle <code>MyoLegs</code> × Rev 6.2 C-Arch under <code>30% BWS</code> + <code>38 N</code> shoe/cam-ratchet strap preload + <code>70%</code> EVA midsole damping + <code>t=5.5–7.0 s</code> heel-lift fault. <strong>Legacy Normal Sensor:</strong> <code>97.03%</code> acc / <code>6.21%</code> false swing stance / <code>134</code> pre-swing ticks. <strong>Paralytic Shoe-Aware (tared):</strong> <strong><code>99.35%</code> acc / <code>0.0%</code> false swing stance / <code>269</code> pre-swing ticks (<code>2.0×</code>) / <code>100.0%</code> heel-lift alert</strong>.</sub><br/>
<sub><strong>Clean-Room Original Design &amp; IP Hygiene (<code>docs/34</code>):</strong> Automated <a href="skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py"><code>ip_cleanroom_auditor.py</code></a> enforces zero competitor imitation cues and zero patented closure trademarks across non-regulatory skills, CAD B-Rep scripts, and firmware headers (generic open terms: <em>cam-ratchet ladder strap</em>, <em>twin-tab quick-release buckle</em>, <em>hook-and-loop strap</em>). <em>Note: engineering hygiene only — formal patent-attorney FTO required before commercialization.</em></sub>

</details>

<details>
<summary><strong>NEW: Rev 6.3 Master Remediation — 9 Cross-Domain Fixes &amp; Zero-Foot-Sensor Fallback (<code>docs/35</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_foot_sensor_failure_fallback_dashboard.png" alt="MyoLegs 80-Muscle Foot-Sensor Chatter and Cable-Snap Survival Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_foot_sensor_failure_fallback.gif" alt="MyoLegs 80-Muscle Foot-Sensor Failure Fallback: BARE_SCI vs Legacy vs Upper-Leg Sensorless Fallback GIF" width="840" />
</p>

<sub><strong>Rev 6.3 Certified Across All 7 PCBs, 5 B-Rep Assemblies &amp; 28 Skills (<code>docs/35</code>):</strong> Resolved all 8 Group-A gaps + Item 9 foot-sensor failure resilience — <strong><code>7/7</code> PCB DRC <code>err=0/unc=0</code> &amp; ERC <code>0</code> (<code>1,034</code> synced components)</strong>, <strong><code>7/7</code> <code>PCB↔SCH</code> &amp; modular zoning clean</strong>, exact <strong><code>23.00:1</code> Wolfrom compound planetary + <code>6× M6 Gr 12.9</code> + <code>QDD-225B</code> manual brake release</strong>, <strong><code>PEL-127</code> IP54 ePTFE vents + <code>PEL-128/129</code> lumbar barrier &amp; rear relief vent</strong>, <strong><code>J_HEEL_CUP</code> (<code>FootGRF-4L</code>) + <code>J_CUFF_FIT</code> (<code>PelvicHub-8L</code>)</strong>, reconciled <strong><code>2.5–4.2 kPa</code> static / <code>≤ 25 kPa</code> cyclic cuff limits</strong>, and <strong><code>134</code>-part / <code>139</code>-STL <code>EXO</code> 3DP pack</strong>. Real MuJoCo <code>3.17.0</code> cable-snap test: <strong><code>96.0%</code> post-fault accuracy (vs <code>80.11%</code> legacy) / <code>8.0 ms</code> chatter detect / <code>0.75×</code> speed derate</strong>. <em>Digital verification only — physical FEA, IEC 60601-1 / 80601-2-78 lab testing, ISO 10993, and patent-attorney FTO remain mandatory before clinical use.</em></sub>

</details>

> **Shift-Left Engineering Gate (`Rev 6.7` · [`docs/36`](docs/36-shift-left-cross-domain-verification-architecture.md)):** Run `uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py` (or install `.git/hooks/pre-commit` via `bash scripts/install_shift_left_hooks.sh`) for `~4 s` **13-gate cross-domain checks** (`SL-1..SL-13`: `CAD↔eBOM↔3DP`, `Firmware↔PCB` & DRC, `2×MOPP` keepout pad clearance, clinical cuff limits `≤ 4.27 kPa`, C99 `-Werror`, IP clean-room, portable paths, Markdown link integrity, Python AST bug hygiene, 7-principle gait realism, Part→Module→Full-Assembly parity, fastener stack-up, and **Rev 6.7 Back-EMF/HV-fuse/100V-cap/P-Ch precharge/PTC safety across all 10 PCBs**) — enforced at Design-Time, Pre-Route, Pre-Commit, and CI.

<details>
<summary><strong>NEW: 7-Principle Biomechanical Gait Naturalness — Hybrid IK/FK, Counter-Rotation &amp; 3-Seg Arm Follow-Through (<code>docs/37</code>)</strong></summary>

<p align="center">
  <img src="assets/myosuite_80m_natural_gait_biomechanics_dashboard.png" alt="MyoLegs 80-Muscle 7-Principle Biomechanical Gait Naturalness Dashboard" width="840" /><br/>
  <img src="assets/demo_myosuite_80m_natural_gait_biomechanics.gif" alt="MyoLegs 80-Muscle Legacy vs 7-Principle Biomechanical Gait GIF" width="840" />
</p>

<sub><strong>7-Principle Motion Realism (<code>docs/37</code> · <code>SL-10</code> Gate · All <code>15/15</code> MyoLegs GIFs Regenerated):</strong> 3-panel real MuJoCo <code>3.17.0 × MyoLegs</code> (<code>1.00×</code>): <strong>1. NO ROBOT (Bare SCI)</strong> <code>pelZ = 0.650 m</code> collapse vs <strong>2. +EXO LEGACY</strong> <code>pelZ = 0.932 m</code> (rigid <code>0.3°/0.0°/0.1°</code>) vs <strong>3. +EXO 7-PRINCIPLE</strong> <code>pelZ = 0.932 m</code> (thorax <code>1.4°</code>, neck VOR <code>4.1°</code>, elbow <code>8.9°</code>, wrist <code>15.0°</code>). <strong><code>SL-10</code> (<code>6/6</code> profiles PASS):</strong> <strong><code>0.00 mm</code> slip (vs <code>455.5 mm</code>) / <code>0</code> ROM violations / <code>r = -0.988</code> / head RMS <code>0.38–0.70°</code> / lag <code>21° / 36–42°</code> / loop gap <code>≤ 0.204°</code></strong>.</sub>

</details>

### Real MuJoCo 4.2.0 × Native Compiled C99 Binary Closed-Loop HIL (`Rev 5.4`)

> **Honesty note:** Earlier synthetic 2D GIFs (`sin()`/`exp()` proxies) were removed. Only genuine physics-engine (`mj_step`) and native `clang`-compiled binary simulations are shown as live GIFs. Offline unit-test visualizers ([`algorithm_simulation_lab.html`](./samples/exo-12dof-sci-rehab/sim/algorithm_simulation_lab.html), [`sensor_mcu_hil_simulator.html`](./samples/exo-12dof-sci-rehab/sim/sensor_mcu_hil_simulator.html)) are kept explicitly as lightweight educational/unit-test tools — not 3D physics proofs.

<p align="center">
  <img src="assets/demo_mujoco_c99_real_hil_closed_loop.gif" alt="Real MuJoCo 4.2.0 3D Physics x Native clang-Compiled C99 Closed-Loop HIL Verification GIF" width="860" />
</p>
<p align="center">
  <img src="assets/demo_hmi_3mode_operator_control.gif" alt="Real 500 Hz MuJoCo 3D Simulation of All 3 HMI Operator Control Modes: Rear PT Backpack F_PANEL, Side PT BLE 6.0 Remote & Patient CrutchUI-2L" width="860" />
</p>
<p align="center">
  <sub><strong>All 3 HMI Operator Control Modes in Real <code>500 Hz</code> MuJoCo (<code>1.00× REAL-TIME</code> · Real B-Rep <code>Rev 6.1</code> · <code>3/3</code> Acts Upright, <code>fell=False</code>)</strong>: (1) <strong>Rear PT — Backpack <code>F_PANEL</code> (<code>J_HMI_PANEL 8P GPIO &lt;0.1 ms</code>)</strong> gripping <code>PEL-125</code> behind patient (<code>[WALK] → [ASSIST+ 110%] → [120%]</code>, <strong><code>2.04 m</code></strong>); (2) <strong>Side PT — Wireless Remote (<code>EXO-HMI-701B BLE 6.0</code>)</strong> (<code>LOCK</code> blocks accidental <code>[WALK]</code> → <code>[UNLOCK] → [WALK] → [ASSIST+ 115%]</code>, <strong><code>1.21 m</code></strong>); (3) <strong>Self-Controlled Patient — <code>CrutchUI-2L</code> Thumb Pod (<code>RS-485 &lt;0.8 ms</code>)</strong> (independent <code>[SIT]</code> bench <code>0.585 m</code> → <code>[STAND] 0.959 m</code> → <code>[WALK]</code>, <strong><code>0.33 m</code></strong>).</sub>
</p>
<p align="center">
  <sub><strong>Real MuJoCo 4.2.0 × Native <code>clang -std=c99 -Werror</code> Closed-Loop HIL (<code>mujoco_c99_closed_loop_hil.py</code> · <code>1.00× REAL-TIME · 4,800 mj_step @ 1 kHz</code>)</strong>: Compiles real <a href="./samples/exo-12dof-sci-rehab/software/gait_sensor_health_gate.h"><code>gait_sensor_health_gate.h</code></a> + <a href="./samples/exo-12dof-sci-rehab/software/gait_telemetry_hub.h"><code>gait_telemetry_hub.h</code></a> (<code>436 B</code> exact) into a native shared library called via <code>ctypes</code> on every <code>1 ms</code> physics tick. Under identical fault injection (<strong>ALL <code>6/6</code> gates <code>0x3F</code>:</strong> <code>CRC +1.4 rad · STALE 10 ms · RANGE +2.6 rad · STUCK 400 ms · XCHECK 0.22 rad · 20 kHz PWM EMI</code>): <strong>Gate OFF collapses (<code>91.18° · z=0.066 m · 70.0 Nm rail</code>)</strong> vs <strong>C99 Gate ON stays rock-solid upright (<code>2.97° · z=0.938 m · 6.6 Nm · 3,211 blocked · 4,800/4,800 CRC-16 verified</code>)</strong>.</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="Real OpenCASCADE B-Rep ASM-200A Hollow-Shaft QDD Actuator (108 Solids), Crossed Roller Bearing, Planetary Gears & FOC Driver" width="840" />
</p>
<p align="center">
  <sub><strong>Real B-Rep Hollow-Shaft QDD Actuator (<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR)</strong>: <strong><code>108</code> valid B-Rep solids</strong> (<code>24</code> cooling fins · <code>OD94 / THK RB6013</code> STEP = <code>ASM-200B</code>; <code>ASM-200A</code> upgraded to <code>THK RB8016</code> in Rev 6.0 eBOM · <code>2-stage 9.75:1</code> planetary stage · <code>M5</code> PCD52 flange + <code>Ø4</code> dowels · <code>2× Ti-6Al-4V</code> ROM stops · <code>24 V</code> brake · <code>JointRing-6L</code> · PC/ABS shroud + EPDM O-ring) paired with <strong>40 kHz SVPWM</strong> &amp; <strong>Faraday snubber</strong> (<code>65.0 V &lt; 85 V</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_circuit_pcb_artwork.gif" alt="17-PCB GaitExo-17PCB-Suite-v5 (8L/6L/4L/2L) A3 Schematics, Octilinear A* Zero-Short Routing & Blender 3D Renders" width="840" />
</p>
<p align="center">
  <sub><strong>Full 17-PCB Clinical Exoskeleton EDA Suite (<code>full_eda_board_generator.py</code> + <code>octilinear_astar_router.py</code>)</strong>: 3 white <strong>A3 schematics</strong> · <strong><code>15× ICM-42688-P</code> IMUs</strong> · <strong>BLE 6.0/6.2 <code>NORA-B206-10B</code> (<code>ESP32-C5</code> opt)</strong> · <strong><code>16× TC2030</code> pogo SWD</strong> · <strong><code>155/818</code> PDN caps</strong> · <strong><code>1,671</code> A* segments / <code>1,221</code> vias / <code>22</code> copper pours</strong> (<code>Same-Layer Shorts 0 · DRC 0 · Unrouted 0</code>).</sub>
</p>

<p align="center">
  <img src="assets/pcb_layer_by_layer_breakdown.png" alt="Complete 20-Layer PCB Copper Artwork Breakdown across All 4 Boards" width="880" />
</p>
<p align="center">
  <sub><strong>[Verified Real KiCad 10.0.9 + Kelvin v0.2.6 Rev 6.3 Full Datasheet Remediation — 7 Boards / <code>1,034</code> FPs · Min Via <code>0.20 mm</code> · <code>7/7</code> Ordering ZIPs]</strong> <code>GaitLite-4L</code> (275 FPs) · <code>GaitLite-BMS-6S</code> (56 FPs) · <code>PelvicHub-8L</code> (239 FPs, 2,079 trk) · <code>Exo-BMS-Charger-4L</code> (155 FPs, 1,436 trk) · <code>JointRing-6L</code> (145 FPs, 1,260 trk) · <code>FootGRF-4L</code> (105 FPs, 807 trk) · <code>CrutchUI-2L</code> (59 FPs, 337 trk) — <strong>ALL 7 DRC <code>0/0</code> · 7/7 <code>.kicad_sch</code> ERC <code>0</code> · <code>0</code> Unmapped BOM Parts · Real Copper/FR-4 Stackup</strong> (<a href="./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md">Release Audit</a> · <a href="./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md">Cable BOM</a>).</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="Individual Circuit Board Close-Up Tour: PelvicHub-8L, JointRing-6L, FootGRF-4L & CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>Per-Board Close-Up Tour (KiCad 9-Style Copper Pours/Pads + Solo Blender 3D)</strong>: <code>PelvicHub-8L</code> (<code>799</code> seg, <code>72</code> caps, <code>2× TC2030</code>, <code>2×MOPP</code>) · <code>JointRing-6L</code> (<code>942</code> seg, <code>56</code> caps, <code>Ø26 mm</code> bore, <code>TC2030</code>) · <code>FootGRF-4L</code> (<code>208</code> seg, <code>20</code> caps) · <code>CrutchUI-2L</code> (<code>63</code> seg, <code>5</code> caps).</sub>
</p>

### Official KiCad 10 Schematics — All 7 Boards (Rev 3.3 · Apple Matte Black + ENIG · `883 FPs` · `ERC 0 Errors`)

> Release Audit: [PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) · Battery/BMS/Charger: [BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · Harness: [ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · Comm SI: [COMM_BUS_AND_HARNESS_SPEC.ko.md](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · **Connector Orientation & Mating Cable BOM (`39/39` outward):** [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)

<p align="center">
  <img src="assets/exo_joint_ring_6l_kelvin_studio.png" alt="JointRing-6L Actual Annular 6L 2oz/1oz Hybrid Joint Motor-Driver 3D PCB (116 FPs, OD94/ID26, RT_FET, J_STATOR_NTC, TMP1075, 0 DRC / 0 Unc)" width="880" />
</p>
<p align="center">
  <sub><strong><code>JointRing-6L</code> Actual Joint Motor-Driver PCB (All 12 Joints · <code>OD 94 / ID 26 mm</code> · 6L 2oz/1oz Hybrid · <code>145 FPs / 101 nets / 1,260 tracks / 213 vias</code> · 0 DRC / 0 Unc · 0 ERC)</strong>: <code>DRV8353RS</code> + <strong><code>6× ISC036N10NM6</code></strong> + <strong><code>BAT54A</code> HW STO Isolation</strong> + <strong><code>MKDS-3 45A</code> Terminals</strong> + <strong><code>AS5047P</code></strong> + <strong><code>ICM-42688-P</code></strong> + <code>TMP1075 / Stator NTC</code> + <code>3× RC Snubbers</code> + <code>5 V Pi-Filter</code>.</sub>
</p>

<p align="center">
  <img src="assets/exo_pelvic_hub_8l_kelvin_studio.png" alt="PelvicHub-8L Central Hub 3D PCB (187 FPs, 8L, USB-C USB4105, microSD primary, DNP FRAM, TMP1075, TMP117 skin, 0 DRC / 0 Unc)" width="880" />
</p>
<p align="center">
  <sub><strong><code>PelvicHub-8L</code> Central Hub PCB (<code>136×96 mm</code> · 8L · <code>187 FPs / 124 nets / 1,655 tracks / 248 vias</code> · Matte Black + ENIG · 0 DRC / 0 Unc · <code>10/10</code> outward)</strong>: 3D <strong><code>USB-C (GCT USB4105)</code></strong> · cost-optimized <strong><code>microSD Primary (Hirose DM3AT, 47µF holdup)</code></strong> + <strong><code>DNP</code> optional <code>FRAM</code> pad</strong> (<code>eMMC</code> removed to cut BOM) · <strong><code>U_TEMP_HUB (TMP1075)</code></strong> + <strong><code>U_TEMP_SKIN (TMP117)</code></strong> + <strong><code>J_TEMP_SKIN</code></strong> · <code>58.4 V 2×MOPP</code> dock + <code>XT60</code> · <code>STM32H743</code> · <code>LAN9252</code> · <code>BLE 6.0</code>.</sub>
</p>

<p align="center">
  <img src="assets/exo_all_boards_3d_gallery.png" alt="4-Board Macro 3D Studio Gallery (Exo-BMS-Charger-4L, GaitLite-BMS-6S-4L, FootGRF-4L, CrutchUI-2L)" width="880" />
</p>
<p align="center">
  <sub><strong>Remaining 4-Board Macro 3D Studio Gallery (Rev 6.3 · <code>1,034 Total FPs</code>)</strong>: <code>Exo-BMS-Charger-4L</code> (<code>155 FPs</code>) · <code>GaitLite-BMS-6S-4L</code> (<code>56 FPs</code>) · <code>FootGRF-4L</code> (<code>105 FPs</code>) · <code>CrutchUI-2L</code> (<code>59 FPs</code>) — <strong>7/7 real raytraced 3D PCBs shown!</strong></sub>
</p>

<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L 4-Layer Matte Black + ENIG 3D Studio Render (262 FPs, microSD primary, DNP NAND/FRAM, RT_FET_L/R, J_STATOR_NTC, TMP117 skin)" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> Matte Black + ENIG (<code>134×66 mm</code> · 4L · <code>275 FPs / 188 nets / 3,293 tracks / 486 vias</code> · 0 DRC / 0 Unc · 0 ERC)</strong>: <strong><code>LM5164DDAR</code></strong> (<code>5.00 V</code>, <code>158k/49.9k</code>) · <strong><code>BQ25756RRVR + Bourns SRP1038C + 4× BSC016N06NS</code></strong> · <strong><code>STUSB4500 + SI4435DDY</code></strong> · <strong><code>BAT54C</code> Fail-Safe NC E-Stop</strong> · <strong><code>MDBT50Q-1MV2</code></strong> (PCB ant) · <strong><code>Hirose DM3AT microSD</code></strong> · <strong><code>MKDS-3 24A</code></strong>.</sub>
</p>

<p align="center">
  <img src="assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png" alt="EXO-12DOF and GaitLite-W1 Redesigned Backpack and Waist Cases (Real 3D B-Rep, IP54 USB-C/microSD Flaps, Cooling Louvers, TMP117 Skin Probes)" width="880" />
</p>
<p align="center">
  <sub><strong>Backpack &amp; Waist Case Redesign (Real OpenCASCADE B-Rep · Zero Cartoon Primitives)</strong>: <strong>EXO-12DOF (<code>ASM-100 + EXO_ID_01/01B</code>)</strong> tool-free IP54 <code>USB-C + microSD</code> TPU door (<code>PEL_119 / EXO_ID_01B</code>), opposite-side <code>58.4 V 2×MOPP</code> charge dock (<code>PEL_120</code>), dual-zone chimney cooling louvers &amp; dual lumbar <code>TMP117</code> probes (<code>PEL_121 L/R</code>) · <strong>GaitLite-W1 (<code>LW_104</code>, <code>234×92×36 mm &lt; 250 mm</code> single-piece 3DP)</strong> East-edge <code>USB-C PD 65W + microSD</code> TPU flap (<code>LW_110B</code>), micro-louvers &amp; flush lumbar <code>TMP117</code> probe (<code>LW_101B</code>).</sub>
</p>

<details>
<summary><strong>Expand: PCB Copper Layer Breakdown, All 7 Official Schematics, Thermal CFD, EMC/KC & KiCad vs Kelvin</strong></summary>

<p align="center">
  <img src="assets/gaitlite_4l_schematic.png" alt="GaitLite-4L Mainboard Official KiCad 10 Schematic (Rev 4.6 · 273 FPs · +R_OSC_EXT · ERC 0)" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> Mainboard Schematic (Rev 5.0 · A1 · <code>275 FPs</code> · <code>ERC 0 Errors / 0 MNN</code>)</strong>: <code>STUSB4500QTR</code> + <code>SI4435DDY</code> + <code>BQ25756RRVR</code> (<code>BAT46W</code>, <code>SRP1038C</code>, <code>4× BSC016N06NS</code>) + <code>LM5164DDAR</code> (<code>5.00 V</code>) + <code>2× DRV8316CR</code> + <code>STM32G474RET6</code> + <code>BAT54C</code> E-Stop + <code>MDBT50Q-1MV2</code>.</sub>
</p>

<p align="center">
  <img src="assets/bms_charger_schematics.png" alt="Smart BMS and Charger Official KiCad 10 Schematics (GaitLite-BMS-6S 55 FPs + Exo12DOF-BMS-Charger-4L 137 FPs · ERC 0)" width="880" />
</p>
<p align="center">
  <sub><strong>Smart BMS &amp; Charger Schematics (Rev 5.0 · A1 · <code>ERC 0 Errors / 0 MNN</code>)</strong>: Left <code>GaitLite-BMS-6S-4L</code> (<code>56 FPs</code> · <code>BQ76942PFBR TQFP-48</code> + <code>BQ34Z100PW-R2</code> + <code>2× ISC036N10NM6</code>) · Right <code>Exo12DOF-BMS-Charger-4L</code> (<code>155 FPs</code> · <code>BQ25756 + SRP1245A</code> + <code>BQ76952PFBR TQFP-48</code> + <code>STM32G431</code> CAN-FD + <code>JST-XH</code> 250V).</sub>
</p>

<p align="center">
  <img src="assets/exo12dof_4board_schematics.png" alt="12-DOF Clinical Exoskeleton 4-Board Official KiCad 10 Schematics (Rev 4.7 · Verified Silicon Pinouts · ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/mcu_clock_crystal_circuits_rev46.png" alt="Rev 4.6/4.7 MCU & IC Crystal / Clock Circuit Close-Up (Official Datasheet Pins & IEEE |[]| Crystal Symbols)" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 5.0 Official Silicon Pinouts &amp; Turnkey Fab Release (KiCad 10 <code>.kicad_sch</code> · <code>7/7 DRC 0/0 · 8/8 ERC 0 · 0 MNN · 7/7 ZIPs Ready</code>)</strong>: Fixed <strong><code>LAN9252</code></strong> (<code>TQFP-64-1EP</code>, <code>OSCI/O 1/2</code>, <code>TX/RX 52–55</code>, <code>RBIAS 57</code>), <strong><code>BQ76952PFBR</code> / <code>BQ76942PFBR</code></strong> (<code>TQFP-48</code>, no EPAD), <strong><code>DRV8353RS</code></strong> (<code>RGZ-48</code>), <strong><code>ADS1256IDBR</code></strong> (<code>SSOP-28</code>: <code>XTAL 18/19</code>, <code>CS/DRDY/SPI 20–24</code>), <strong><code>STM32H743/G474/G431/G031</code></strong>, &amp; <strong><code>LM5164DDAR</code></strong> (<code>SOIC-8-1EP</code>); repackaged all 7 <code>ORDERING_PACKAGE.zip</code> archives (<strong><code>1,026 FPs</code> · <code>0</code> unmapped BOM lines</strong>).</sub>
</p>
<p align="center">
  <sub><strong><code>12-DOF Exo</code> 4-Board Schematics (Rev 6.3 · <code>ERC 0 Errors / 0 MNN</code>)</strong>: <code>PelvicHub-8L</code> (<code>239 FPs</code>, <code>TPS563201</code>+<code>SS34</code>+<code>BSC070N10LS5</code>+<code>TLV431DBZ</code>) · <code>JointRing-6L</code> (<code>145 FPs</code>, <code>6× ISC036N10NM6</code>+<code>BAT54A STO</code>) · <code>FootGRF-4L</code> (<code>105 FPs</code>, <code>ADS1256 SSOP-28</code>) · <code>CrutchUI-2L</code> (<code>59 FPs</code>, <code>STM32G031G8U6</code>).</sub>
</p>

<p align="center">
  <img src="assets/thermal_and_extreme_stress_simulation.png" alt="Skill #24 Extreme Stress & 6-Node Cauer RC Thermal / Heatsink Verification (IEC 60601-1 41/43C)" width="880" />
</p>
<p align="center">
  <sub><strong>Skill #24 (<code>gait-robot-thermal-stress-testing</code>)</strong>: 6-node Cauer RC thermal runaway vs <code>500 ms</code> stall watchdog &amp; <code>I²t</code> foldback · <strong>6/6 extreme stress scenarios PASS</strong> (<code>40°C</code> 60 min, <code>100 kg</code> stair, <code>15 s</code> stall, <code>5×</code> STS regen, <code>Cl. 13</code> blocked airflow, low-SoC surge) · Heatsink/potting/aerogel-PCM sizing.</sub>
</p>
<p align="center">
  <img src="assets/demo_airflow_thermal_cfd.gif" alt="Live 2D CHT Forced-Air Cooling Duct vs Passive Stagnation Airflow Streamline Animation" width="860" />
</p>
<p align="center">
  <img src="assets/airflow_cfd_heatsink_simulation.png" alt="Skill #24 Forced-Air Heatsink Duct 2D CHT CFD & Fan P-Q Curve Matching (OpenFOAM chtMultiRegionFoam Export)" width="880" />
</p>
<p align="center">
  <sub><strong>Forced-Air Cooling Duct Hardware &amp; 2D CHT Airflow CFD (<code>airflow_cfd_heatsink_simulator.py</code>)</strong>: <code>40×40×10 mm</code> radial blower matched to Al6061 16-fin + IP54 mesh (<strong><code>3.58 CFM @ 10.6 Pa · 1.42 m/s</code></strong>) · <code>MOSFET 127.3 → 38.6°C (−88.7°C)</code> · <code>Regen 129.1 → 45.5°C</code> · <strong><code>Skin 48.3 [FAIL] → 29.6°C [IEC 60601-1 PASS]</code></strong> · <code>35°</code> outward exhaust louvers · <strong><code>pelvic_cooling_duct_heatsink.step</code></strong> (7 valid B-Rep solids) + <strong>OpenFOAM <code>chtMultiRegionFoam</code></strong> case export.</sub>
</p>

<p align="center">
  <img src="assets/emc_kc_global_certification_guide.png" alt="Skill #25 Global EMC & RF Certification (Korea KC, FCC, CE RED, TELEC, SRRC) & Grounding" width="880" />
</p>
<p align="center">
  <sub><strong>Skill #25 (<code>gait-robot-emc-kc-certification</code>)</strong>: <strong>Korea KC (<code>KS C 9832 / 60601-1-2 / KS X 3126</code>), FCC, CE RED, TELEC, SRRC</strong> · Class B <code>+17.6 dB</code> margin · <code>C_Y ≤ 1.0 nF</code> (<code>90.5 µA &lt; 100 µA</code>) · <code>360°</code> shield bonding (<code>+35.9 dB</code>) · <strong>Live <code>.kicad_pcb</code> EMC audit PASS (3/3)</strong>.</sub>
</p>

<p align="center">
  <img src="assets/regen_emi_and_swing_sts_analysis.png" alt="Rev 3.3 Electromagnetic Back-EMF Regen, EMI Pi-Filter, Anti-Foot-Drag Swing & 100 kg STS Torque Verification" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 3.3 EM Protection &amp; Clinical Control Verification</strong>: Autonomous <strong>Active Regen Brake Choppers</strong> (<code>Exo 365.4 → 56.48 V</code>, <code>130.5 J</code> · <code>GaitLite 307.5 → 26.53 V</code>, <code>22.6 J</code>) · <strong><code>4.7 Ω + 1 nF</code> Phase RC Snubbers</strong> · <strong><code>600 Ω</code> 5 V LC Pi-Filter</strong> (<code>1 MHz −62.0 dB</code>, <code>0.38 mVpp</code>) · <strong>Anti-Foot-Drag</strong> (<code>GRF &lt; 10% BW</code> gate, <code>−33.5 → +54.4 mm</code>, <code>MAS 4</code> yield) · <strong><code>100 kg</code> STS Margin</strong> (<code>1.39–1.42×</code> vs <code>120 Nm</code> QDD).</sub>
</p>

<p align="center">
  <img src="assets/battery_bms_charger_architecture.png" alt="Battery Sizing, Runtime, Inrush Suppression & BMS/Charger PCBs (Rev 3.1)" width="880" />
</p>
<p align="center">
  <img src="assets/swd_firmware_flashing_map.png" alt="SWD / BOOT0 / NRST Firmware Flashing Map" width="880" />
</p>
<p align="center">
  <img src="assets/electrical_harness_and_comm_architecture.png" alt="Electrical Harness & Comm-Bus Architecture" width="880" />
</p>
<p align="center">
  <img src="assets/comm_bus_oscilloscope_si_guide.png" alt="Comm-Bus Oscilloscope SI Guide (Skill #23)" width="880" />
</p>

### KiCad 10.0.9 vs Kelvin v0.2.6 (Rust) Hybrid Workflow

| Metric | KiCad 10.0.9 | Kelvin v0.2.6 (Rust) | Recommended Role |
| :--- | :---: | :---: | :--- |
| Official footprints, `.kicad_sch` / `.kicad_pcb` | **Source of truth (100%)** | Native KiCad compat | **KiCad 10** authoring |
| Autoroute (`262 FPs / 380 nets`) | Manual / external | **`27.7 s` (`0 open`)** | **Kelvin v0.2.6** routing |
| Final DRC / ERC, Gerber / Excellon / POS | **Authoritative release gate** | Secondary | **KiCad 10 CLI** sign-off |
| GPU Studio raytrace (`64 samples`) | Basic raytracer | **`15.8 s` (`172/179` 3D)** | **Kelvin v0.2.6** visual QA |

</details>

<details>
<summary><strong>Expand: 12-DOF ISO 128 / 5457 / 7200 Drawing Pack (8 Sheets + Fatigue Audit)</strong></summary>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="Hardware Frame & 4-Region Adjuster CAD Blueprint Plate (5 Zero-Collision B-Rep STEPs)" width="880" />
</p>
<p align="center">
  <sub><strong>Hardware Frame &amp; 4-Region Adjuster CAD Blueprint Plate (<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>)</strong>: Projected directly from 5 OpenCASCADE <code>.STEP</code> assemblies (<code>ASM-100/200A/300/400/500</code> · <strong><code>365</code> solids · <code>3,691</code> faces · <code>0</code> invalid / <code>0.0 mm³</code> overlaps</strong>) — Pelvis <code>310–430</code> (+ <code>PEL-125/122</code>) · Thigh <code>360–480</code> · Shank <code>340–460</code> · Shoe <code>220–300</code> / Ankle <code>65–95</code> / Width <code>85–112 mm</code> · <code>1,993</code>-part eBOM · <a href="assets/structural_fracture_fatigue_audit.png"><strong>Rev 5.0 Anti-Fracture Audit</strong></a> · <a href="assets/multidisciplinary_ergo_coronal_audit.png"><strong>Rev 6.0 Coronal &amp; Ergonomics Audit</strong></a>.</sub>
</p>

#### 12-DOF Clinical Exoskeleton ISO 128 / 5457 / 7200 Drawing Pack (`Exo12DOF_ISO_Drawing_Pack.pdf`, 7 Sheets)

<p align="center">
  <img src="assets/exo12dof_iso_sheet1_pelvis.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 1 Pelvis Chassis (EXO-ASM100-101)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_qdd_drawing.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 2 ASM-200A QDD Actuator (EXO-QDD-201)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet3_legs.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 3 Thigh & Shank Telescoping Modules (EXO-ASM340-301)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet4_afo.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 4 AFO Shoe Cradle & Foot GRF Rev 4.0 (EXO-ASM500-401)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet5_motor_gears.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 5 Motor Internals, 24V Brake & Hollow Involute Gears Z=30/12/54 (EXO-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet6_bearings_fasteners.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 6 Legacy RB9016 & 6806-2RS Bearings, ISO 4762 SHCS, Nord-Lock & Dowels (EXO-BRG-601; live Rev 6.0 uses THK RB8016/RB6013)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cover_exploded_drawing.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 7 Outer Product Covers Exploded Drawing (EXO-COV-701)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_length_adjuster_detail_drawing.png" alt="12-DOF Clinical Exoskeleton ISO 128 Sheet 8 Length/Width/Height Adjusters Detail Drawing (EXO-ADJ-801)" width="880" />
</p>
<p align="center">
  <sub><strong>12-DOF Clinical Exoskeleton 8-Sheet ISO 128 HLR Pack (<code>EXO-ASM100-101</code> · <code>EXO-QDD-201</code> · <code>EXO-ASM340-301</code> · <code>EXO-ASM500-401</code> · <code>EXO-MOT-501</code> · <code>EXO-BRG-601</code> · <code>EXO-COV-701</code> · <code>EXO-ADJ-801</code>)</strong>: Real B-Rep sections + <strong>dual-lock length adjusters (<code>0.5 mm G10</code>, <code>MIN/MAX</code> stroke, <code>140 mm</code> cable loops)</strong> + 8-page vector PDF.</sub>
</p>

### 3D Cable Harnesses · Nailboard Drawings · Factory Shop-Floor Modular Assembly (ISO 128 / 13485)

</details>

<details>
<summary><strong>Expand: Cable Nailboards, Power Trees, Motor/Leg Couplings, Part Fab Sheets, Covers & 3D Cutaways (1/2)</strong></summary>

<p align="center">
  <img src="assets/gaitlite_length_adjuster_detail_drawing.png" alt="GaitLite-W1 ISO 128 Sheet 7 Thigh/Waist/AP Adjusters & Quick-Release Buckle Threading (GW1-ADJ-701)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_cable_harness_assembly.png" alt="GaitLite-W1 3D Cable Harness & Nailboard Assembly (W1–W7 · GW1-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cable_harness_assembly.png" alt="12-DOF Exo 3-Zone EMI Cable Harness & Nailboard Assembly (W1–W12 · EXO-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_system_power_tree_voltage_flow.png" alt="12-DOF Exo System-Wide Voltage & Power Tree Flow Diagram (EXO-PWR-TREE-001 · 48V→24V/12V/5V/3.3V/1.8V)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_system_power_tree_voltage_flow.png" alt="GaitLite-W1 System-Wide Voltage & Power Tree Flow Diagram (GW1-PWR-TREE-001 · 21.6V→5V/3.3V/RF/ANA/1.8V)" width="880" />
</p>
<p align="center">
  <sub><strong>System-Wide Voltage &amp; Power Tree Flow Diagrams (<code>EXO-PWR-TREE-001</code> · <code>GW1-PWR-TREE-001</code> · <code>system_power_tree_diagram.py</code>)</strong>: AC <code>2×MOPP</code>/USB-C PD charger → BMS/fuse/pre-charge/regen clamp → <strong><code>_UNSW</code> (always-on) vs <code>_MOTOR_SW</code> (dual-NC STO/E-Stop cutoff)</strong> split → all Buck/Iso/ULN LDO rails → <code>t0..E-STOP</code> sequencing &amp; current/power/ripple budget.</sub>
</p>

</details>

<p align="center">
  <img src="assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png" alt="12-DOF Exo Real 3D B-Rep Overlay Voltage, Current & Cable Routing Blueprint (EXO-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png" alt="GaitLite-W1 Real 3D B-Rep Overlay Voltage, Current & Cable Routing Blueprint (GW1-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <sub><strong>Real 3D Robot Overlay Voltage, Current &amp; Cable Routing Blueprints (<code>EXO-PWR-ROUTE-002</code> · <code>GW1-PWR-ROUTE-002</code> · <code>occt_robot_power_cable_overlay.py</code>)</strong>: Real OpenCASCADE <code>.step</code> Front + Rear 3/4 Iso projections overlaid with actual PCB bays (<code>USB-C</code>, <code>microSD</code>, <code>eMMC/QSPI NAND</code>, <code>FRAM</code>, BMS pack), color-coded directional voltage/current harness paths, 3-Zone EMI gap, <code>140 mm</code> flex loops, and live SSOT <code>wire_harness_cutlist.csv</code> table.</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_modular_assembly_diagrams.png" alt="GaitLite-W1 Production Shop-Floor Modular Assembly Drawing (GW1-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_modular_assembly_diagrams.png" alt="12-DOF Exo Production Shop-Floor Modular Assembly Drawing (EXO-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/EXO_AllParts_3DP_BuildPlates.png" alt="EXO-12DOF All-Parts 3D-Printable Build Plates (120 unique / 125 STLs, 22 .3MF plates, 250x250x250 mm)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_AllParts_3DP_BuildPlates.png" alt="GaitLite-W1 All-Parts 3D-Printable Build Plates (81 unique / 81 STLs, 7 .3MF plates, 250x250x250 mm)" width="880" />
</p>
<p align="center">
  <sub><strong>All-Parts 3D-Printable STL &amp; Multi-Plate <code>.3MF</code> Packs (<code>export_all_parts_3dp_pack.py</code> · <code>250×250×250 mm</code>)</strong>: 100% of non-COTS mechanical hardware — <strong>EXO-12DOF <code>120</code> unique / <code>125</code> watertight STLs (<code>22</code> <code>.3MF</code> plates, <code>5</code> oversized auto-split, <code>241</code> COTS excluded)</strong> · <strong>GaitLite-W1 <code>81</code> unique / <code>81</code> watertight STLs (<code>7</code> <code>.3MF</code> plates, <code>114</code> COTS excluded)</strong>. Tier 1 load-bearing frames = <strong>Metal LPBF for human wear</strong> (desktop <code>PA12-CF</code> fit-check only); Tier 2 = direct <code>PA12-CF/SLS</code>; Tier 3 = direct <code>TPU 95A/85A</code> (incl. IP54 <code>USB-C/microSD</code> flaps!).</sub>
</p>
<details>
<summary><strong>Expand: Cable Nailboards, Power Trees, Motor/Leg Couplings, Part Fab Sheets, Covers & 3D Cutaways (2/2)</strong></summary>

<p align="center">
  <img src="assets/exo12dof_motor_frame_coupling_assembly.png" alt="12-DOF Exo Motor-to-Frame Coupling, Shear-Dowel Load Path & Loctite Standard (EXO-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_motor_frame_coupling_assembly.png" alt="GaitLite-W1 Motor-to-Frame Coupling, Shear-Dowel Load Path & Loctite Standard (GW1-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_leg_frame_assembly_drawing.png" alt="GaitLite-W1 Thigh Frame, Ø6 Passive Abduction Hinge & Cuff Real B-Rep Exploded Assembly (GW1-LEG-301 Rev 5.0)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab01_pelvis_qdd_parts.png" alt="12-DOF Exo Part Fabrication Sheet 1 — Pelvis & QDD Parts (EXO-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab02_leg_frame_parts.png" alt="12-DOF Exo Part Fabrication Sheet 2 — Leg Frame & Telescoping Parts (EXO-FAB-02)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab03_foot_cuff_mold_parts.png" alt="12-DOF Exo Part Fabrication Sheet 3 — Foot, Cuffs, Molded Shells & G10 (EXO-FAB-03)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab01_spine_wings_qdd_parts.png" alt="GaitLite-W1 Part Fabrication Sheet 1 — Spine, Wings & QDD Parts (GW1-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab02_leg_arm_mold_parts.png" alt="GaitLite-W1 Part Fabrication Sheet 2 — Leg Arm, Slider & Molded Shells (GW1-FAB-02)" width="880" />
</p>
<p align="center">
  <sub><strong>30 Individual Part Fabrication Drawings &amp; Motor↔Frame Coupling / Loctite Standard (Rev 5.0 · Real OpenCASCADE B-Rep HLR · JIS B 0001)</strong>: <code>EXO-FAB-01..03</code> (18 parts) &amp; <code>GW1-FAB-01..02</code> (12 parts) with 3-view orthographic/isometric, CMM BBox, GD&amp;T, <code>Ra</code> &amp; ISO 286 fits + <code>EXO-CPL-202</code>/<code>GW1-CPL-202</code> (real 2:1 hatched axial section, spigot pilot, shear dowels, star-pattern torque &amp; <strong>Loctite 222/243/263/609/SF 7649 + plastic ban</strong>) + <code>EXO-ASM340-301</code>/<code>GW1-LEG-301</code> real B-Rep exploded leg frame assemblies &amp; XZ/XY cuts + <strong>DFA fastener minimization audit</strong> (synced to <code>release_dossier/stages/B_*</code>).</sub>
</p>
<p align="center">
  <img src="assets/pcb_in_enclosure_assembly_drawings.png" alt="ISO 128 Real B-Rep HLR PCBA & Battery-in-Enclosure Integration Assembly (ALL-PCBA-BAT-ASM-001 Rev 4.0)" width="880" />
</p>
<p align="center">
  <sub><strong>PCBA &amp; Battery-in-Enclosure Integration (Real OpenCASCADE B-Rep HLR · <code>ALL-PCBA-BAT-ASM-001 Rev 4.0</code> · <code>pcb_enclosure_assembly_sheet.py</code>)</strong>: Explicit +Z mechanical mounting stacks for <strong><code>PelvicHub-8L + 48V 15S4P LiFePO4 Cassette + Exo-BMS-Charger-4L + Al6061 16-Fin/40 mm Fan Duct</code></strong> (<code>STN-A</code>), <strong><code>JointRing-6L</code> OD94/ID26</strong> coaxial <code>AS5047P 1.0±0.15 mm</code> air-gap (<code>STN-B</code>), and <strong><code>GaitLite-4L + 21.6V 6S1P (6× 21700) + GaitLite-BMS-6S-4L</code></strong> pogo dock &amp; <code>BLE 6.0</code> RF window (<code>STN-C</code>).</sub>
</p>
<p align="center">
  <img src="assets/product_industrial_design_covers.png" alt="Industrial Design Outer Product Covers (PC-ABS · 1,549.4 g)" width="880" />
</p>
<p align="center">
  <sub><strong>New User-Friendly Pure-Stdlib Skill Tools (Rev 3.3)</strong>: <code>apple_pcb_layout_hygiene.py</code> · <code>cable_harness_nailboard_generator.py</code> · <code>length_adjuster_iso_drawing.py</code> · <code>factory_modular_assembly_sheet.py</code> · <code>battery_pack_and_charger_designer.py</code>.</sub>
</p>
<p align="center">
  <img src="assets/illustrate_gaitlite_w1_cutaway.png" alt="GaitLite-W1 boraiks/illustrate 3D Cutaway" width="435" />
  <img src="assets/illustrate_exo12dof_qdd_cutaway.png" alt="12-DOF QDD boraiks/illustrate 3D Cutaway" width="435" />
</p>
<p align="center">
  <sub>Interactive 3D Cutaway HTML: <a href="./docs/illustrate/gaitlite_w1_cutaway.html">gaitlite_w1_cutaway.html</a> · <a href="./docs/illustrate/exo12dof_qdd_cutaway.html">exo12dof_qdd_cutaway.html</a></sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4-Act Macro Adjuster & Joint Detail GIF from Zero-Collision B-Rep STLs" width="840" />
</p>
<p align="center">
  <sub><strong>4-Act Macro Adjuster &amp; Joint Detail (Real Zero-Collision B-Rep STLs · Blender 5.3.1 PBR)</strong>: (1) <code>ASM-100</code> dual-rail pelvis (<code>310↔430 mm</code>) · (2) <code>ASM-300</code> thigh <code>Ø6 17-4PH</code> pin &amp; <code>G10/GFRP</code> sleeves · (3) <code>ASM-300↔200A</code> <code>PCD 52</code> mating + cuff/cam-ratchet · (4) <strong><code>ASM-500</code> Rev 4.0 clinical shoe cradle</strong> (anatomical outline, <code>15°</code> rocker outsole, coplanar flush deck, sub-deck 4-pt <code>GRF</code>, monolithic <code>Ti-6Al-4V</code> L-yoke &amp; <code>45° cam-ratchet</code> strap).</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="Real OpenCASCADE B-Rep 1,993-Part Wearable Exoskeleton Sizing Sweep & ASM-100 Sculpted IP54 Pelvis Exploded View" width="840" />
</p>
<p align="center">
  <sub><strong>Real B-Rep Wearable Exoskeleton &amp; 1,993-Part Master eBOM (<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>)</strong>: <strong><code>7</code> modules · <code>160</code> unique PNs · <code>1,993</code> physical parts (<code>1,012</code> ISO fasteners &amp; retaining hardware) · <code>35.30 kg</code></strong> · <strong><code>155–195 cm</code> 3-axis telescoping sweep</strong> + exploded <code>ASM-100</code> sculpted <code>UL 94 V-0 PC/ABS</code> IP54 pelvis (<code>HIWIN HGR15R</code> rails, <code>16 mm</code> arms, <code>PEL-125</code> grab handles, <code>PEL-126</code> <code>ISO 10535</code> D-rings, <code>RB8016/RB6013</code> CRBs, Y-axis detent holes, <code>±15 mm</code> ICR sliders, <code>48 V 15S4P</code> cassette, BLE 6.0 RF window, EPDM O-ring, brass inserts, <code>G10/GFRP</code> galvanic isolation).</sub>
</p>

<p align="center">
  <img src="assets/demo_hardware_enclosure_cad.gif" alt="Blender PBR 3D Mechanical Hardware & IP54 Enclosure Exploded DFA View" width="840" />
</p>
<p align="center">
  <sub><strong>3D Hardware &amp; IP54 Enclosure CAD (Blender PBR Exploded DFA)</strong>: CNC <code>Al 7075-T651</code> + PC/ABS annular joint driver ring (<code>Ø90×23.6 mm</code>, <code>85.6 g</code>, <code>73 s</code> DFA) and injection-molded <code>UL 94 V-0 PC/ABS</code> pelvic 15S4P backplane bay (<code>147×112×33.5 mm</code>, <code>165.8 g</code>, <code>11/11 DFM/DFA PASS</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_vision_rgbd_stairs.gif" alt="Live Onboard RGB-D Stair Detection" width="520" />
</p>
<p align="center">
  <sub><strong>Live Onboard RGB-D Perception</strong>: 3rd-person + <code>ego_rgbd_cam</code> RGB + metric depth — <code>stair_ascent (94%)</code>, <code>riser 0.17 m</code>, <code>step 0.89 m</code></sub>
</p>

### Ultra-Lightweight Daily Walking-Assist Hip Wearable (`GaitLite-W1` Rev 6.0 · `2.44 kg` Honest Mass · `ANSUR II` `330–420 mm` · Non-WB Only)

> Detailed engineering specification (Korean): **[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

</details>

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 2.44 kg Daily Hip Exoskeleton 3-Act PBR Demo (6S1P 21700 + RB3510 + ANSUR II 370 mm + Real Ø6 Hinge)" width="840" />
</p>
<p align="center">
  <img src="assets/demo_gaitlite_w1_mujoco_before_after.gif" alt="GaitLite-W1 2.44 kg 2-DOF Hip-Only Exoskeleton Real MuJoCo 500 Hz Before vs After Walking Verification GIF" width="860" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Real <code>500 Hz</code> MuJoCo 2-DOF Hip-Only Before vs After (<code>1.00× REAL-TIME</code> · NO Knee/Ankle Metal · <code>≤18 Nm</code>)</strong>: <strong>Elderly Sarcopenia</strong> <code>0.48 m / pelZ 0.846 m / 9.9 cm / Clr 2.4 cm</code> → <strong><code>1.68 m (3.5×) / 0.894 m / 33.9 cm / 4.9 cm</code></strong> · <strong>Incomplete SCI (AIS C/D)</strong> <code>0.18 m / pelZ 0.852 m / 3.8 cm / Clr 2.1 cm</code> → <strong><code>1.63 m (9.1×) / 0.893 m / 34.1 cm / 5.4 cm</code></strong>.</sub>
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Rev 2.0 Daily Walking-Assist Hip Wearable</strong>: <strong><code>1,922.2 g</code> (51-line BOM)</strong> · <strong><code>205</code> single solids / <code>0</code> collisions / <code>1</code> connected assembly</strong> · <strong><code>11</code> part <code>.STEP</code>s + <code>4</code> CNC <code>.DXF</code>s</strong> · <strong>DFM gate <code>9/9 PASS</code></strong>.</sub>
</p>
<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 Cross-Section Manufacturing Drawings & BOM" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 Orthographic CAD Blueprint & Benchmark" width="880" />
</p>

#### `GaitLite-W1` ISO 128 / 5457 / 7200 Drawing Pack (`gait-robot-technical-drawings`, 6 Sheets)

<details>
<summary><strong>Expand: GaitLite-W1 ISO Drawing Pack (6 Sheets), Legacy PCB Artwork & Mold/3DP DFM</strong></summary>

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
  <img src="assets/gaitlite_iso_sheet5_motor_gears.png" alt="GaitLite-W1 ISO 128 Sheet 5 Motor Internals, 14-Pole Rotor & Involute Planetary Gears Z=18/12/42 (GW1-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet6_bearings_fasteners.png" alt="GaitLite-W1 ISO 128 Sheet 6 6802ZZ & RU42 Bearings, ISO 4762 M2.5–M4 & Galvanic Joint Stack-Up (GW1-BRG-601)" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 118x64 mm 4-Layer 2 oz Mainboard Genuine KiCad 10.0.9 + Kelvin v0.2.6 Rust 3D & Layers" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Rev 3.1 Kelvin v0.2.6 64-sample Studio 3D Raytraced PCB Render" width="435" />
  <img src="assets/gaitlite_pcb_imu_macro.png" alt="GaitLite-4L ICM-42688-P LGA-14 + MLCC Decoupling Macro 3D Render" width="435" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> Rev 3.1 Mainboard (<code>134×66 mm</code> · KiCad 10.0.9 + Kelvin v0.2.6 Rust) + Dedicated <code>GaitLite-BMS-6S</code> (<code>55 FPs</code>)</strong>: <code>184</code> official KiCad 10 footprints w/ <code>.step</code> 3D models · <code>STM32G474RET6</code> + <code>2× DRV8316CR</code> + <strong><code>STUSB4500QTR</code> PD 3.0</strong> + <strong><code>TI BQ25756RRVR</code> (<code>BAT46W 100V</code>, <code>CHG_FBG</code>, JEITA <code>5.23k/30.1k</code>)</strong> + <code>J_BMS</code> + <code>nRF54L15</code> BLE 6.0 + <strong>True 9-Axis IMU (<code>ICM-42688-P</code> LGA-14 + <code>BMM350</code> WLCSP-9 + <code>TPS7A2018</code> 1.8 V LDO, <code>54.45 mm</code> from motor)</strong> · <strong><code>2,580</code> tracks · <code>316</code> vias · <code>KiCad 10 DRC/ERC: 0 Errors · 0 Unconnected</code> · <code>29</code> Gerber/Excellon files</strong>.</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_mold_and_3dp_dfm.png" alt="GaitLite-W1 Injection-Mold Tooling (.STEP) and 3D-Printing (.3MF/.STL) DFM Pack" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Injection-Mold (<code>.STEP</code>) &amp; 3D-Printing (<code>.3MF</code>/<code>.STL</code>) DFM Pack</strong>: <code>1.5°–2.0°</code> draft · <code>0.60×</code> anti-sink ribs · IP54 O-ring <code>21.2%</code> squeeze · 0 undercuts (<strong>Mold <code>3/3 PASS</code></strong>) · Watertight <code>Z=0</code> · <code>250×250 mm</code> full plate <code>123.9 KB</code> (<strong>3DP <code>4/4 PASS</code></strong>).</sub>
</p>

#### Part-by-Part Assembly Guides (Work Instructions — `gait-robot-assembly-guide`, ISO 13485)

</details>

<p align="center">
  <img src="assets/parts_assembly_guide_overview.png" alt="ISO 13485 Part-by-Part Assembly Guide Overview Poster for GaitLite-W1 and 12-DOF Clinical Exoskeleton" width="880" />
</p>
<p align="center">
  <sub><strong><code>gait-robot-assembly-guide</code> Verified (<code>7/7 Unit Tests OK</code> · Pure Python 3 Stdlib)</strong>: <strong>GaitLite-W1</strong> (<code>51</code> PNs / <code>146</code> pcs · 9 steps · 156 min · <a href="./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md">Assembly Guide KO</a>) · <strong>12-DOF Clinical Exoskeleton</strong> (<code>160</code> PNs / <code>1,993</code> pcs · 7 modules / 15 steps · 454 min · <a href="./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md">Assembly Guide KO</a>) · Skill: <a href="./skills/gait-robot-assembly-guide/SKILL.md">SKILL.md</a> · <code>100% BOM · Kahn DAG · ESD · G10 Galvanic · Battery-Last · ISO Torque</code>.</sub>
</p>

---

## Highlights

- **Complete-SCI 12-DOF & Patient Anthropometry** — Coupled X+Y 3D-LIPM walking balance, analytic 2-link IK/FK, and explicit overrides for pelvis width, trunk height, thigh/shank lengths, ankle height, foot size, and body mass.
- **Safe 3-Layer Edge AI & LLM Integration** — Keeps LLMs strictly outside 1 kHz/raw-torque loops; adds Edge NPU/GPU/CPU latency budgets, 5 bounded JSON voice tool schemas, deterministic delta/permission/prompt-injection guardrails, and grounded Perera MCID SOAP clinical reports.
- **Multi-Terrain Locomotion Codegen (5 Modes)** — Generates C1 cosine-blended Python, zero-heap **C++20**, and **C99** controllers for **`level_walk`**, **`ramp_ascent`**, **`ramp_descent`** (regen), **`stair_ascent`** (`1.65×` torque, expanded MTC ROM), and **`stair_descent`** (anti-buckle damping + regen), plus matching live ramp/stair visuals in the offline HTML5 simulator.
- **One-Command Normal-Gait Correction Generator** — Emits a standalone Before-vs-After Python simulator, zero-heap C++20 `ros2_control` header, STM32 C99 header, optional 13-file ROS 2 package, and JSON spec for 6 disorders (`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`).
- **Lightweight Daily Wearables (`< 3 kg`)** — Bowden cable Capstan losses, soft-exosuit tissue compliance, `< 50 dBA` acoustics, 30–60 s donning, zero-FSR/sEMG 5-mode classifier, and BLE/signed OTA specs.
- **Hardware-Complete: PCB + Electrical System (전장부)** — Modular PCB partitioning across 4 robot classes, 3-phase MOSFET/gate/Kelvin-shunt/DC-link sizing, IPC-2221 trace widths (`1/2/3 oz`), starter BOM, KiCad DRC JSON, runnable Ngspice `.cir`, `S×P` Li-ion/LiFePO4 packs (`IEC 62133-2`), AWG round-trip voltage drop (`≤ 2.5–3%`), high-flex joint bend radius (`≥ 8× OD`), keyed connectors, dual-channel NC E-Stop/STO, and Mermaid single-line diagrams.
- **Real 3D Physics (MuJoCo + Gazebo Sim)** — 12-DOF MJCF with `human_torso` + soft-tissue **pHRI** cuff compliance, 8-point foot **GRF** `<touch>` + IMU sensors, `flat`/`slope`/`uneven` terrains, real `mj_contactForce` & `xfrc_applied` push testing (`uv run --with mujoco` verified), and 15-file ROS 2 packages including `worlds/gait_lab.sdf` & `launch/gazebo_sim.launch.py` (`gz_ros2_control`).
- **Zero External Dependencies** — Every Python script runs on **Python 3 standard library only** (`bpy` is imported only inside Blender/MCP; `mujoco` is optional); the TypeScript bridge runs on **Bun built-ins only**.

---

## Full-Stack Architecture

```mermaid
flowchart LR
  A["Control & Perception (DOB/ESO/HZD/HOCBF)"] --> B["ROS 2 Jazzy/Humble (ros2_control 1 kHz)"]
  A --> C["Mechanics & Blender CAD (URDF / MJCF)"]
  C --> B
  C --> D["Electronics & FOC Firmware (CAN-FD / EtherCAT)"]
  D --> E["Modular PCB & Motor Driver (KiCad / Ngspice)"]
  E --> F["Electrical System & Harness (Battery / AWG / E-Stop)"]
  B --> S["Interactive Web & MuJoCo 3D Simulator"]
  C --> S
  L["Edge AI & LLM Co-Pilot (3-Layer Guardrails)"] --> A
  L --> G
  S --> G["V&V, FMEA & Clinical (HIL / IEC / ISO / MCID)"]
  F --> G
```

---

## 29-Skill Suite Matrix (5 Engineering Domains)

> All 29 skills keep flat `skills/<skill-id>/` paths for plugin-loader compatibility while being logically grouped into **5 domains (A–E)**. Full I/O contracts, CLI flags, safety invariants, and inter-skill dataflows are documented in **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**.

### Group A — Software, Control Algorithms, ROS 2, Vision, AI/RL & HiLO Personalization (7)
| # | Skill | Domain Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | Perception (`R_sb` IMU/ZUPT), FK+ZUPT odometry (`docs/13`), triple foot fusion, foot-drag guard, **Master FSM/turning/backward/trip-slip-fall/clonus notch (`docs/14`)**, 12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2-DOF Lagrangian CTC (`from_anthropometry`), transparency, **DOB/ADRC/ESO**, **HZD Bézier**, anthropometry-scaled zero-heap **C++20/C99 codegen** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**, `crc16_ccitt` codecs, `anthropometry:` YAML, Xacro, TF2 & validator | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-vision-perception`** | Onboard **RGB-D/stereo/ToF camera**, **stair/ramp/obstacle** look-ahead, privacy tilt & IMU/FSR fallback | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 5 | **`gait-robot-rl-sim2real`** | **Sim-to-Real RL**, Domain Randomization, Layer-0 **HOCBF + NaN/watchdog shield**, zero-heap **C++20/C99 MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 6 | **`gait-robot-ai-llm-integration`** | Safe 3-layer **Edge AI/LLM** budgets, bounded voice JSON tool guardrails & grounded SOAP clinical reports | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 7 | **`gait-robot-user-personalization-hilo`** | **3-min calibration · Safe HiLO (`GP-BO`/`CMA-ES`)** · **Locked-Weight RMA** · multi-session weaning · C99/C++20 profiles (`docs/22`) | [SKILL.md](./skills/gait-robot-user-personalization-hilo/SKILL.md) |

### Group B — Mechanical Hardware, CAD/CAE, Materials, Drawings & Assembly (7)
| # | Skill | Domain Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 8 | **`gait-robot-design-blender`** | BLDC/QDD/harmonic sizing, **PCB-matched enclosure CAD & DFM/DFA**, Blender CAD, URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 9 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` daily hip/soft-exosuit, `< 50 dBA` UX, Bowden Capstan & minimal-sensor 5-mode classifier | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 10 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** fatigue & galvanic, eGaN vs Si, **MISUMI KR / Mouser KR / DeviceMart / Eleparts** BOM CSV | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 11 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` bearings (`ISO 281/76`)**, custom motor exploded SVG/SOP, COTS motors & **8-gate driver compat** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 12 | **`gait-robot-opensource-cad-cae-web3d`** | **12-repo Open-Source CAD/CAE/Web3D** (`FreeCAD`, `CadQuery`, `build123d`, `Pyleecan`, `Elmer`, `CalculiX`, `Three.js`) | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 13 | **`gait-robot-technical-drawings`** | **ISO 128 / 5457 / 7200** monochrome drawings (`OCP.HLRBRep_Algo`, sections, exploded BOM, `.SVG/.PDF/.PNG`) | [SKILL.md](./skills/gait-robot-technical-drawings/SKILL.md) |
| 14 | **`gait-robot-assembly-guide`** | **ISO 13485 Work Instructions** (BOM reconciliation, Mermaid DAG, torque/Loctite, Poka-Yoke, EOL QC) | [SKILL.md](./skills/gait-robot-assembly-guide/SKILL.md) |

### Group C — Electronics, PCB, Harness, Comm-Bus SI & Thermal Stress (4)
| # | Skill | Domain Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 15 | **`gait-robot-pcb-hardware-design`** | **17-PCB (`8L/6L/4L/2L`)**, A\* router, KiCad 9/10, Specctra `.dsn`, Cauer thermal, **PrimePCB 20-gate + RF cert audit** | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 16 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, 100 kg+ co-designer, cable `I²t` fire/crimp validator, AWG (`≤ 2.5%`), E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 17 | **`gait-robot-comm-bus-signal-integrity`** | **Comm-bus SI** (`I2C/UART` 2 m physics, `CAN-FD 5 Mbps` split term, `RS-485`, `EtherCAT` harnesses) | [SKILL.md](./skills/gait-robot-comm-bus-signal-integrity/SKILL.md) |
| 18 | **`gait-robot-thermal-stress-testing`** | 6 extreme thermal/stall/regen stress scenarios, heatsink/CFD, **`IEC 60601-1` `41/43°C`**, C99/C++20 foldback | [SKILL.md](./skills/gait-robot-thermal-stress-testing/SKILL.md) |

### Group D — Firmware, Wireless BLE/Wi-Fi & RF/EMC Certification (4)
| # | Skill | Domain Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 19 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC, **C99 SVPWM/STO**, 2-tier bus (`docs/10`), **12-encoder guard (`docs/12`)**, IC/MCU flashing | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **Nordic nRF (`Zephyr`/MCUboot A/B)** & **ESP32 (`ESP-IDF`/NimBLE)**, `56` UUIDs (`docs/09`), Flutter BLE SDK | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |
| 21 | **`gait-robot-wireless-ble-mobile-control`** | BLE 6.0/6.2 & Wi-Fi 6, **`B7_RF_CERT_TEST` (LPF/`SWF`/`DTM`/shield/`RP-SMA`)**, **open-source EM sim (`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`, `docs/16`)** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 22 | **`gait-robot-emc-kc-certification`** | 5-region **KC/FCC/CE RED/TELEC/SRRC**, **modular reuse, wearable `SAR`/`MPE` & collocation, 2.4/5 GHz `.kicad_pcb` RF audit (`docs/16`)** | [SKILL.md](./skills/gait-robot-emc-kc-certification/SKILL.md) |

### Group E — Simulation, 3D Digital Twin, V&V, Medical Cert & IEC 62304 SW CM (6)
| # | Skill | Domain Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 23 | **`gait-robot-interactive-simulator`** | Offline **HTML5 Canvas** + **MuJoCo 3D** 1 kHz verifier, `135.3 kg` full-load & anthropometry (`docs/15`) | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 24 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13-panel 3D twin** + **6 `subject.json` cutaway explainers, quote gate & 4-state visual QA (`docs/11`)** | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 25 | **`gait-robot-validation-regulatory`** | HIL dynamometer & fault injection, ISO 14971 FMEA, IEC 60601/80601/62304 vs ISO 13482, Perera MCID | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 26 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** planner + **16-gate design gap auditor** (`ISO 10993`, `524B` SBOM, AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 27 | **`gait-robot-iec62304-sw-lifecycle-cm`** | **IEC 62304 §5–9 · IEEE 828 SCMP** 10-file dossier, **SOUP**, traceability, **CycloneDX 1.5 SBOM** & **12-gate auditor** (`docs/19`) | [SKILL.md](./skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) |
| 28 | **`gait-robot-master-orchestrator`** | **One-command SSOT orchestrator** (Groups A–E, **29/29 skills**), **ASME V&V 40 16-corner sweep**, **HIL residual auditor**, **SL-1..SL-15** & **triple-flagship CI gate** (`docs/20`) | [SKILL.md](./skills/gait-robot-master-orchestrator/SKILL.md) |
| 29 | **`gait-robot-adversarial-design-critic`** | **Red-Team Adversarial Design Critic & Flaw Hunter** (`CRIT-01..CRIT-12`): 3-axis sizing, coronal ankle alignment, coils/brake, static fan housing, cable grommets, ECAD/MCAD fit, DRC/ERC & deliverable completeness (`--strict`) | [SKILL.md](./skills/gait-robot-adversarial-design-critic/SKILL.md) |

---

## Quickstart Recipes

### 1. Patient-Specific 12-DOF Complete-SCI Normal-Gait Software Bundle
```bash
uv run python skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. Matching 12-DOF URDF (`<ros2_control>`) & MuJoCo MJCF Export
```bash
uv run python skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. Modular PCB, BLDC Motor-Driver BOM, KiCad DRC & Ngspice `.cir`
```bash
uv run python skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. Electrical System: Battery Pack, Wire Harness Cut-List, Pinout & Mermaid Diagram
```bash
uv run python skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. Interactive Offline HTML5 Web Simulator & MuJoCo 3D Verification
```bash
# Open in any browser with zero installs / zero internet
uv run python skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# Verify all 4 scenarios (flat_walk, push_perturbation, estop_fault, sensor_dropout)
uv run python skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## Deep Research Knowledge Base & Specs (`docs/`)

| Document | Coverage |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **Formal v1.50.0 specification** for all 29 skills (5 engineering domains, `uv`-managed Python 3.12), invariants, I/O contracts, and verification gates |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI (Miller 2016), Stroke (Mehrholz 2020), Parkinson's FOG (Kim 2024 *Nature Medicine*), CP crouch gait (Lerner 2017), Perera (2006) MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins (2015), Browning (2007), **Mooney (2014) AF**, **Yandell (2017)** interface loss, metabolic economy through Luo (2024) |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | Gap-radius scaling, QDD/SEA physics, **Näf (2019)** misalignment taxonomy, Atalante & WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**, **Ames (2019) CBF**, **EES/BSI** (Wagner 2018; Lorach 2023), Sim-to-Real RL & AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 open-source repos**: SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD, Pyleecan/Elmer/CalculiX, Three.js/glTF/meshopt/Model Viewer, **OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **Motor & Driver Deep Physics**: Seok (2015), Yu (2020 `36s42p`), Maxwell shear, **Bertotti (1988)**, NdFeB demag, **Kolar & Round (2006)**, **Harnefors & Nee (1998)**, Si vs eGaN & Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 Open-Source Humanoid RL / Sim2Real / VLA Repos**: `IsaacLab`, `mujoco_playground`, `mujoco_menagerie`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2` (legacy Isaac Gym flagged + HOCBF exoskeleton mapping) |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com 15-Post PCB Tips · Gemini AI-EDA · PrimePCB (`17.2%`/`44.1%`/`74.7%`) · 2026 GitHub Skills/MCP**: `kicad-pcb-workflow`, `pcb-skill`, `PCB-skills`, `kicad-mcp-pro`, `Konnect`, `tscircuit`, `atopile`, `OpenPE`, `Kelvin` |
| [09-wearable-gait-robot-ble-gatt-specification.md](./docs/09-wearable-gait-robot-ble-gatt-specification.md) | **Wearable Gait-Robot BLE GATT spec & `56` UUID registry** (`7a40xxxx-...`, `31 B` adv, 32-bit fault mask, C99/Dart/Swift/Kotlin codegen) |
| [10-joint-to-central-sensor-bus-architecture.md](./docs/10-joint-to-central-sensor-bus-architecture.md) | **2-tier joint-to-central bus spec, distance & `I2C ≤ 400 pF` linter** (`CAN-FD`/`EtherCAT`/`RS-422`/`SPI`/`UART`, `CRC-16` `16B/24B/20B` & ROS 2 codec) |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./docs/11-interactive-cutaway-explainers-and-visual-qa.md) | **Subsystem cutaway explainers, 4-state visual QA & quote verifier** (`boraiks/illustrate` MIT patterns, 6 gait-robot subsystems, companion-skill guide) |
| [12-motor-angle-encoders-magnetic-offaxis-inductive.md](./docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md) | **Motor angle encoders** (`AS5600`/`AS5047P`/`MT6835`/`TLE5012B`/`RM44` vs `RJ45`, `AksIM-2`/`iC-MU`/`IncOder`, 8-rule linter & C99 dual-encoder guard) |
| [13-gait-odometry-distance-speed-and-cadence.md](./docs/13-gait-odometry-distance-speed-and-cadence.md) | **Real-time gait odometry** (FK + ZUPT linear-detrend fusion, distance, speed, stride, cadence, SI `%`, `10MWT`/`6MWT`, C++20/C99) |
| [14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md](./docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md) | **Clinical Master FSM, turning/backward, trip/slip/fall recovery, `6.5 Hz` clonus notch & anthropometry propagation** (foot-drag integration, sEMG `MDF` fatigue AAN, online ICP, treadmill/BWS) |
| [16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md](./docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) | **BLE/Wi-Fi radio-certification hardware, `SAR`/`MPE` & open-source EM simulation stack** (modular `FCC 15.203`, harmonic LPF/`SWF`/`DTM`, collocation SAR, `openEMS`/`gerber2ems`/`Palace`/`scikit-rf`/`Ngspice RF`) |
| [18-scientific-foundations-theories-papers-and-standards.md](./docs/18-scientific-foundations-theories-papers-and-standards.md) | **Master scientific foundations, theories, verified `51`-DOI bibliography, `40+` standards & `45+` open-source ecosystems** mapped across all 28 skills |
| [19-iec62304-software-configuration-management-and-lifecycle.md](./docs/19-iec62304-software-configuration-management-and-lifecycle.md) | **Medical device SW configuration management & lifecycle guide (`v1.44.0`)** — `IEC 62304` §5–9, `IEEE 828` SCMP, `ISO 13485`, **MFDS STED**, **FDA June 2023 Basic/Enhanced & Sec. 524B SBOM**, EU MDR Annex II |
| [20-master-orchestration-asme-vv40-hil-and-reliability.md](./docs/20-master-orchestration-asme-vv40-hil-and-reliability.md) | **Master SSOT Orchestrator · ASME V&V 40 16-Corner Sweep · HIL Residuals · 28-Skill CI Gate (`v1.49.0`)** — End-to-end reliability & human sign-off boundary |
| [21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md](./docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md) | **Rigid-body dynamics · `SE(3)` PoE · 3-DOF hybrid GRF/impact · VHIP/Flywheel-LIPM · Joseph EKF · DARE LQR & 4 textbooks** |
| [22-user-personalization-hilo-bo-cmaes-and-rma.md](./docs/22-user-personalization-hilo-bo-cmaes-and-rma.md) | **Per-user personalization · Safe HiLO (`GP-BO`/`CMA-ES`) · Locked-Weight RMA · weaning (`v1.49.0`)** |
| [paper/main.pdf](./docs/paper/main.pdf) | **arXiv Preprint Paper (`v1.49.0`, LaTeX/PDF)** — 28-skill architecture, 4-layer control, ASME V&V 40 & 92 Crossref+DataCite verified refs |
| [15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](./docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) | **SCI anthropometry, `135.30 kg` full-load physics & 12 full-stack lessons learned (`Rev 1.0 → 6.4`)** |
| [17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md](./docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) | **18-muscle Rajagopal + Voigt soft-tissue pHRI + `±15 mm` ICR slider + `MyoSuite/MyoLegs` 80-muscle twin** |
| [23-per-board-temperature-sensing-and-thermal-telemetry.md](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md) | **Per-board thermal sensors (`TMP117`/`TMP1075`/`103AT` NTC), `ALERT→STO` & 8-byte CAN-FD telemetry** |
| [24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md](./docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md) | **Pelvic-driven gait intent, Hip-Hiking compensation & 15-IMU distributed sensor fusion** |
| [25-clinical-gait-speed-credibility-and-realtime-validation.md](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md) | **Clinical gait-speed credibility norms (`0.258 m/s`, Louie 2015) & `1.00×` real-time GIF verification** |
| [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) | **PCB connector orientation (`47/47`), Rev 4.5 web-search datasheet/SWD audit (`993 FPs`, `7/7 ERC 0`, 15-zone SCH) & cable BOM** |
| [27-unified-realtime-telemetry-and-control-room.ko.md](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) | **Zero-BLE, zero-stall monitoring (`CAN-FD` 0% CPU sniffer / `LAN9252` DMA / `RTT` / `microSD`), HMI priority & thermal sim** |

### New — LEGO-Style 0→Finish Assembly Manuals & Mission-Control Telemetry

<p align="center">
  <img src="assets/GaitLite_W1_LEGO_Manual_Preview.png" alt="GaitLite-W1 LEGO-Style Manual Preview" width="49%" />
  <img src="assets/EXO12DOF_LEGO_Manual_Preview.png" alt="EXO-12DOF LEGO-Style Manual Preview" width="49%" />
</p>
<p align="center">
  <img src="assets/unified_control_room_and_motor_thermal.png" alt="Motor Thermal Simulation & 4-Tier Zero-Halt Control Room Architecture" width="92%" />
</p>
<p align="center">
  <sub><strong>Dual-Mode HMI Priority:</strong> ① Backpack/mainboard physical buttons (<code>SW_PWR/MODE/ARM</code> + E-Stop) → ② Handheld remote / optional clip-on <code>CrutchUI-2L</code> smart crutch pod (<code>5 V</code> RS-485, IP54 cap when using plain crutches) → ③ BLE 6.0 UI / <code>1 kHz</code> EtherCAT control room (<a href="./samples/exo-12dof-sci-rehab/sim/unified_control_room_monitor.html">Offline Monitor HTML</a>).</sub>
</p>
| **8 Engineering Spec Books (`.ko.md`)** | [CAD Spec](./docs/CAD_DESIGN_SPECIFICATION.ko.md) · [GaitLite Spec](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md) · [Battery/BMS](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · [Harness](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · [Comm SI](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · [EXO WI](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md) · [GW1 WI](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md) · [Release Audit](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 7-stage co-design guide pairing these 28 skills with official Antigravity Robotics / CAD / Blender plugins |

---

## Installation (Claude Code · OpenAI Codex · Google Antigravity)

Install the entire 28-skill suite as a native plugin in any of the three supported coding agents.

### 1. Claude Code

**Marketplace install (recommended — run inside Claude Code):**
```text
/plugin marketplace add JAICHANGPARK/gait-robotics-skills
/plugin install gait-robotics-skills@gait-robotics-skills
```

**Or via terminal CLI:**
```bash
claude plugin marketplace add JAICHANGPARK/gait-robotics-skills
claude plugin install gait-robotics-skills@gait-robotics-skills
```

**Local / development loading (without global install):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
claude --plugin-dir ./gait-robotics-skills
```

Verify installation with `/plugin`, then invoke any skill with `/gait-robotics-skills:<skill-name>`.

### 2. OpenAI Codex

**Skills CLI (fastest one-liner):**
```bash
npx skills add JAICHANGPARK/gait-robotics-skills
```

**Repository / Local Plugin Marketplace (`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
cd gait-robotics-skills && codex
# Open /plugins and select "Gait Robotics Full-Stack Suite"
# (or register the cloned directory in ~/.agents/plugins/marketplace.json)
```

**Manual project or global skills directory:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
# Project-scoped
mkdir -p .agents/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* .agents/skills/
# Global (user-scoped)
mkdir -p ~/.codex/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* ~/.codex/skills/
```

### 3. Google Antigravity

**Workspace plugin (recommended):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git .agents/plugins/gait-robotics-skills
```

**Global plugin (macOS / Linux):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git ~/.gemini/config/plugins/gait-robotics-skills
```

**Global plugin (Windows PowerShell):**
```powershell
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git "$env:USERPROFILE\.gemini\config\plugins\gait-robotics-skills"
```

Enable **Gait Robotics Full-Stack Suite** under **Customizations → Plugins** (restart/refresh if a newly cloned folder is not indexed yet).

### 4. Individual Skills Only

Copy or symlink any single directory under `skills/<skill-name>` into:
- `.agents/skills/` (workspace cross-agent)
- `~/.claude/skills/` (Claude Code)
- `~/.codex/skills/` (OpenAI Codex)
- `~/.gemini/config/skills/` (Google Antigravity)

---

## Usage Guide (How to Prompt & Invoke)

### How Skills Activate
- **Natural language (all 3 agents):** Describe your patient, exoskeleton, PCB, firmware, enclosure, or certification task. The agent automatically selects the matching skills and executes their zero-dependency calculators/generators.
- **Explicit skill invocation:**
  - **Claude Code:** `/gait-robotics-skills:<skill-name>` (e.g., `/gait-robotics-skills:gait-robotics-algorithms`)
  - **OpenAI Codex:** `$<skill-name>` (e.g., `$gait-robot-pcb-hardware-design`)
  - **Google Antigravity:** mention the skill name in chat or pick one of the suggested prompts from `plugin.json`

### Example Prompts (Copy & Paste)

1. **100 kg Complete-SCI Full-Stack Co-Design**
   > "Design a 12-DOF complete-SCI wearable exoskeleton for a 100 kg, 1.78 m adult (pelvis 0.37 m, thigh 0.44 m, shank 0.43 m, foot 0.28 m). Generate the C++20/C99/ROS 2 gait software bundle, matching URDF/MJCF, 15S battery pack, AWG wire harness, and run the 4-scenario simulator check."
2. **Motor-Driver Matching, `.kicad_sch` & FOC Firmware**
   > "Match a motor driver for a 48 V / 60 A peak QDD BLDC actuator (45 µH phase inductance), export the 7-block `.kicad_sch` schematic and BOM, recommend motor-driver IC + MCU (`DRV8353RS`/`LMG1210`, `STM32G474`/`C2000`) with flashing/bring-up steps, and generate zero-heap C99 FOC/SVPWM/STO firmware."
3. **PCB-Matched Enclosure CAD & Factory DFM/DFA**
   > "Generate an IP54 aluminum CNC enclosure (`.STEP`, `.scad`, and Blender script) around my 96×96 mm joint driver PCB with O-ring groove, thermal pad squeeze, Poka-Yoke mounting pins, unidirectional `+Z` assembly, and `FACTORY_ASSEMBLY_SOP.md`."
4. **IMU Calibration & Gait Motion Compensation**
   > "Add PCB-to-body `R_sb` auto-alignment, shock-gated Madgwick attitude estimation, online gyro bias + ZUPT, trunk-tilt torque compensation, and 3-way ankle/foot ground-contact fusion as zero-heap C++20/C99 headers."
5. **Lightweight Materials, GaN & Cable Fire Safety**
   > "Compare CFRP T700, Al 7075-T6, and Ti-6Al-4V for 10⁷-cycle Goodman fatigue and galvanic corrosion, compare eGaN vs Si MOSFETs for hollow-shaft packaging, and audit my harness cables for Onderdonk `I²t` fusing, pre-charge, and crimp heating."
6. **Medical Device Certification & 16-Gate Gap Audit**
   > "Create a regulatory roadmap for MFDS, FDA 510(k) (`PHL`), and EU MDR under IEC 80601-2-78, and run the 16-gate medical certification gap audit against my robot design config and BOM."
7. **BLE 6.0/6.2 & Wi-Fi 6 Wireless Hardware (`nRF54L15`/`ESP32-C5`) & Safe Smartphone App Control**
   > "Select a wireless SoC (BLE 6.0/6.2 `nRF54L15 NORA-B206` vs Dual-Band Wi-Fi 6 `ESP32-C5-WROOM-1`; legacy `nRF5340/52840/ESP32-S3/C6`) for my aluminum-framed 12-DOF exoskeleton, verify TX burst regulator/brownout and `2.44 GHz` Friis link margin with an external U.FL antenna, and export the KiCad 9 schematic, BOM, BLE GATT profile, and zero-heap C99 `CRC-16` safety bridge."
8. **Open-Source CAD/CAE/Web3D Motor Assembly & Shaft-Diameter Interference Test**
   > "Build an editable CadQuery/build123d/FreeCAD/OpenSCAD hollow-shaft motor assembly with separate named parts and labeled assumptions, run a `+4 mm` shaft-diameter interference propagation test, export Pyleecan/CalculiX CAE starters, GLB optimization (`gltf-transform` + `meshoptimizer`), and a Three.js + `<model-viewer>` preview separating visuals from simulation results."
9. **Joint Bearing Life (`ISO 281`), Motor Fabrication Blueprint & COTS Motor/Driver Compatibility**
   > "Compare `THK RU66` crossed-roller vs `6806-2RS` ball bearing under `120 Nm` overturning moment, recommend hollow-shaft COTS motors (`CubeMars RI80`, `TQ ILM 70x18`, `Kollmorgen TBM2G`), verify 8-gate compatibility with `Elmo Gold Twitter` / `EPOS4` / `ODrive Pro` / `Custom STM32G474+DRV8353`, and export the exploded SVG blueprint + assembly SOP."
10. **Korea/Global Parts Search & PCB/Hardware BOM Export (`MISUMI KR` · `Mouser` · `DeviceMart` · `Eleparts`)**
    > "Search required mechanical & electronic parts across MISUMI Korea, Mouser KR, DeviceMart, and Eleparts (no scraping — official search URLs), flag `medical_coc_required` items, and export a 6-file BOM package (`pcb_bom_mouser_kr.csv`, `pcb_bom_kr_devicemart_eleparts.csv`, `pcb_bom_jlcpcb_smt.csv`, `mechanical_bom_misumi_kr.csv`, JSON report, order guide) for a `complete_sci_12dof` robot."

---

## Running the Full Test Suite

> **Python Runtime (`uv`):** All core scripts use zero external dependencies managed via [`pyproject.toml`](./pyproject.toml) and [`.python-version`](./.python-version) (`3.12`, `[tool.uv] package = false`). Run core tools directly with `uv run python ...`, and optional stacks with `uv run --extra sim|cad|rf python ...`.

```bash
# Run all 28 skill unit-test suites (535 tests) via uv
for d in skills/*/scripts; do
  uv run python -m unittest discover -s "$d" -p "test_*.py" -v
done

# Run TypeScript bridge tests (6 checks)
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## Repository Layout

```text
gait-robotics-skills/
├── .python-version                    # Pinned Python 3.12 for uv
├── pyproject.toml                     # uv config (zero core deps + sim/cad/rf extras)
├── plugin.json                        # Antigravity native manifest (v1.49.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code plugin manifest
│   └── marketplace.json               # Claude Code marketplace catalog
├── .codex-plugin/plugin.json          # OpenAI Codex plugin manifest
├── .agents/plugins/marketplace.json   # OpenAI Codex marketplace catalog
├── .github/workflows/ci.yml           # Automated CI (uv / Python 3.12 + Bun)
├── assets/logo.svg                    # Vector plugin logo
├── rules/AGENTS.md                    # Shared SI, REP-103, uv & hardware/control safety rules
├── docs/                              # Deep research monographs + SKILLS-SPECIFICATION.md
├── samples/                           # 2 complete reference robots (EXO-12DOF & GaitLite-W1)
├── skills/                            # 28 self-contained full-stack skills
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                            # MIT
├── README.md
├── README.ko.md
├── README.ja.md
└── README.zh.md
```

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](./CONTRIBUTING.md) before opening a pull request. All submissions must keep Python scripts stdlib-only, follow SI units / REP-103 coordinates, cite only verified references, and pass all CI checks.

## Medical & Regulatory Disclaimer

This repository is strictly for **education, research, simulation, and prototyping**. It is **not** a certified medical device and does not replace dedicated B-Rep CAD tolerances/FEA, accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** testing, IRB clinical trials, or regulatory clearance (FDA, MFDS, CE MDR).

## License

[MIT](./LICENSE)
