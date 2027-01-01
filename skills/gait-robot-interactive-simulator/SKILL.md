---
name: gait-robot-interactive-simulator
description: >-
  Generates an offline, zero-dependency interactive HTML5 Canvas gait-robot
  simulator and launches MuJoCo 3D rigid-body contact verification scenarios
  for complete-paralysis (SCI AIS A/B 12-DOF) and incomplete-paralysis
  rehabilitation or lightweight daily-assist robots. Visualizes sagittal &
  coronal walking kinematics, healthy Rancho Los Amigos ghost overlays,
  customizable patient anthropometry (height, mass, pelvis width, thigh, shank,
  foot), bilateral CoM/ZMP support polygons, live joint-angle/torque/HOCBF
  oscilloscopes, push perturbations, spasms/FOG triggers, and E-Stop/STO
  holding-brake vs compliant-release behavior. Use when visually simulating,
  tuning, demonstrating, or stress-testing gait-robot control before hardware
  build or HIL testing.
  KO: 보행 시뮬레이터, MuJoCo, MyoSuite 80근, 디지털 트윈, 3D 엔지니어링 스튜디오, 절개도, 디지털 트윈, 오픈소스 CAD/CAE, Build123d, FreeCAD, CalculiX, Web3D, glTF.
---

# Gait Robot Interactive Web & MuJoCo 3D Simulator

Interactive visual simulation and 3D contact-physics verification runbook connecting [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robotics-algorithms/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), and [gait-robot-validation-regulatory](../gait-robot-medical-certification/SKILL.md).

## 1. Two-Tier Simulation Matrix

| Tier | Engine & Dependencies | Primary Use Case | Key Visual / Quantitative Outputs |
| :--- | :--- | :--- | :--- |
| **Tier 1: Interactive Web Simulator** | Self-contained **offline HTML5 Canvas + JS** (zero external CDNs/packages) | Instant visual tuning, before-vs-after normal-gait demos, patient anthropometry inspection, push/spasm/E-Stop stress tests | Inverted-manipulator state (`BASE`/`EE`), sagittal skeleton + ghost, coronal shift + **ZMP polygon**, **L/R 6-joint sensor table (`AS5047P`, `ICM-42688-P`, `BMM350`, `ADS1256`)**, **3×2 6-joint trajectory scopes**, L/R torque/HOCBF & GRF scopes, JSON config export |
| **Tier 2: MuJoCo 3D Physics Launcher** | **MuJoCo** (`mj_step`, `mj_contactForce`, `xfrc_applied`, optional `uv run --with mujoco`) with stdlib `1 kHz` closed-loop fallback | 3D rigid-body ground contact (GRF), `human_torso` + soft-tissue pHRI cuff compliance, `flat`/`slope`/`uneven` terrains, fall detection, ROS 2 Gazebo Sim hand-off | JSON verification across `flat_walk`, `push_perturbation`, `estop_fault`, `sensor_dropout` (`fell == False`, `mean_total_grf_n ≈ mg`, `rom_violations == 0`, `estop_latency_ms ≤ 5.0`) |

## 2. Five-Step Simulation Workflow

1. **Generate & Open Offline Interactive Web Simulator**
   - Run `uv run python scripts/generate_web_gait_simulator.py --disorder complete_sci --out gait_simulator.html` and open in any browser (works fully offline with zero installs).

2. **Tune Patient Anthropometry & Disorder Profile**
   - Select any of the 6 disorders (`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`) and adjust height, mass, pelvis width, thigh/shank/foot lengths, assist gain, cadence, and torque limit live. Read [01-interactive-web-and-kinematic-simulation.md](./references/01-interactive-web-and-kinematic-simulation.md).

3. **Stress-Test Disturbances & E-Stop Fault Fallbacks**
   - Trigger **Push (+120 N)**, **Spasm / FOG**, and **E-Stop / Hardware STO** to visually confirm complete-SCI holding-brake/damped lock vs incomplete-SCI compliant release and Ames HOCBF torque clamping.

4. **Export Patient Config & Run MuJoCo 3D Scenarios**
   - Download the tuned JSON config from the web UI, generate matching 6/12-DOF MJCF via `gait-robot-design-blender`, and run `scripts/mujoco_gait_sim.py --mjcf <path> --scenario all`. Read [02-mujoco-gazebo-3d-contact-simulation.md](./references/02-mujoco-gazebo-3d-contact-simulation.md).

5. **Promote Validated Parameters to Full-Stack Artifacts**
   - Carry the validated anthropometry, gains, and torque limits directly into `generate_gait_software.py` (C++20/C99/ROS 2), `pcb_and_driver_designer.py` (KiCad/Ngspice), and `electrical_system_harness_designer.py` (battery/harness).

## 3. Reference Index (Progressive Disclosure)

- [references/01-interactive-web-and-kinematic-simulation.md](./references/01-interactive-web-and-kinematic-simulation.md) — 60 FPS HTML5 Canvas architecture, Rancho 8-phase curves, 6 disorder models, CoM/ZMP polygon, and fault injection.
- [references/02-mujoco-gazebo-3d-contact-simulation.md](./references/02-mujoco-gazebo-3d-contact-simulation.md) — MuJoCo 3D launch commands, official Robotics Simulation (MuJoCo) plugin workflow, Gazebo `gz_ros2_control` bridge, and 4 standard test scenarios.
- [references/03-claude-3d-builds-cad-try-build-workflow.md](./references/03-claude-3d-builds-cad-try-build-workflow.md) — Full **Claude 3D Builds** parity matrix (**Design It · Try It · Build It**): shaded solid 3D CAD, X/Y/Z section-plane slicing, Click-to-Measure, Click-to-Pin Change requests, Parts Tree, Try It physics, and `.STL`/`.3MF`/`.STEP`/`.OBJ`/template/BOM exports.
- [references/04-biomechanical-gait-naturalness-7-principles.md](./references/04-biomechanical-gait-naturalness-7-principles.md) — **7-Principle Biomechanical Gait Naturalness** (`docs/37`): literature contract, per-motion params, full-body ROM (`elbow 0–145°`, `wrist -70..75° / -20..35°`), hybrid stance-IK / swing-FK, pelvis↔thorax counter-rotation, VOR head stabilization, shoulder→elbow→wrist follow-through lag & `SL-10` audit.
- [references/05-pendulum-actuator-characterization-and-bode-bench.md](./references/05-pendulum-actuator-characterization-and-bode-bench.md) — **3-Robot Pendulum Actuator & Motor-Driver Characterization Bench (`Exp 1–8`)**: literature benchmarks (Katz 2018, Yu et al. 2020 `arXiv:2004.00467`, IEC 80601-2-78), chirp `-3 dB` Bode bandwidth, CTC/impedance impulse recovery, and SVPWM torque-speed operating envelopes.

## 4. Executable Scripts

All scripts use **Python 3 standard library only** (`mujoco` is imported strictly inside an optional runtime branch with a full stdlib fallback).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/generate_web_gait_simulator.py](./scripts/generate_web_gait_simulator.py) | Generate a self-contained offline HTML5 Canvas interactive gait-robot simulator w/ **3-tier hardware HMI deck (`J_HMI_PANEL` backpack panel, BLE remote w/ `LOCK`, `CrutchUI-2L` ↔ plain crutch toggle)** & **6-state machine (`OFF/STAND/WALK/PAUSE/SIT/E-STOP`)** | `uv run python scripts/generate_web_gait_simulator.py --disorder complete_sci --out ./gait_sim.html` |
| [scripts/mujoco_gait_sim.py](./scripts/mujoco_gait_sim.py) | Run 5 closed-loop gait scenarios (`flat_walk`, `push_perturbation`, `asymmetric_weight_shift`, `estop_fault`, `sensor_dropout`), enforce `audit_clinical_gait_naturalness()`, and **enforce disorder-specific speed & `1.00×` real-time GIF credibility via `audit_clinical_speed_and_realtime_credibility()` (`CLINICAL_GAIT_SPEED_NORMS`, [`docs/25`](../../docs/25-clinical-gait-speed-credibility-and-realtime-validation.md))** | `uv run python scripts/mujoco_gait_sim.py --demo` |
| [scripts/test_simulator.py](./scripts/test_simulator.py) | Unit tests for offline HTML completeness (zero CDNs), all 4 scenarios in both modes, and 12-DOF MJCF integration | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |
| [scripts/exoskeleton_3d_builds_studio.py](./scripts/exoskeleton_3d_builds_studio.py) | **Identical Claude 3D Builds** offline **WebGL 1.0 PBR** studio (`Parts` per-part editor, `Measure`, GPU X/Y/Z `Section`, `Explode`, click+circle-lasso `Change`, `.STL`/`.OBJ`/`.JSON` import, `Try it` hinge/`0–1500 N` bend/push/E-Stop, in-browser **`.3MF`/`.STL`/`.STEP`/`.GLB`/`.OBJ`** downloads, 13-file bundle) | `uv run python scripts/exoskeleton_3d_builds_studio.py --profile complete_sci_12dof --patient-mass-kg 100 --out-dir ./studio_out` |
| [scripts/cad_3d_builds_engine.py](./scripts/cad_3d_builds_engine.py) | Watertight solid mesh engine, **`export_glb()`**, **`.STL`/`.OBJ`/`.3MF` importers**, custom JSON composer & 10-file fabrication exporter | `uv run python scripts/cad_3d_builds_engine.py --import-file ./part.3mf --out-dir ./fab_out` |
| [scripts/test_cad_3d_builds_engine.py](./scripts/test_cad_3d_builds_engine.py) | 13 unit tests: watertight manifold, binary STL, 3MF ZIP/XML, STEP AP214, binary glTF 2.0 GLB, OBJ/MTL, STL/OBJ/3MF round-trips, custom JSON composer & 10-file export | `uv run python -m unittest -v scripts/test_cad_3d_builds_engine.py` |
| [scripts/test_exoskeleton_3d_builds_studio.py](./scripts/test_exoskeleton_3d_builds_studio.py) | 8 unit tests: WebGL PBR shaders, circle-lasso Change, per-part editor, in-browser 3MF/STL/STEP/GLB builders, 13-file export & `.3MF` re-import round-trip | `uv run python -m unittest -v scripts/test_exoskeleton_3d_builds_studio.py` |
| [scripts/anatomical_phri_and_myosuite_builder.py](./scripts/anatomical_phri_and_myosuite_builder.py) | Pure-stdlib **18-muscle Rajagopal anatomical MJCF builder**, Riener-Edrich (1999) passive moments, MAS 0–4 spasticity, polycentric knee ICR drift, Voigt + **3-layer clothed garment pHRI** gates, **`audit_reverse_reaction_and_fastener_integrity()` (`MAT-02/04/06` bolt slip + CFRP `10⁷` fatigue)** & **clothed `MyoSuite/MyoLegs` 80-muscle twin exporter (`165/130/85 Nm` real caps)** | `uv run python scripts/anatomical_phri_and_myosuite_builder.py --demo` |
| [scripts/test_anatomical_phri_and_myosuite.py](./scripts/test_anatomical_phri_and_myosuite.py) | 9 unit tests covering Rajagopal muscles, Riener-Edrich growth, ICR drift, MAS monotonicity, Schiele/Yandell & 3-layer clothed pHRI gates, **`audit_reverse_reaction_and_fastener_integrity()` pass/fail**, MJCF audit & clothed MyoSuite export | `uv run python -m unittest -v scripts/test_anatomical_phri_and_myosuite.py` |
| [scripts/render_myosuite_disorders_suite.py](./scripts/render_myosuite_disorders_suite.py) | **Multi-Disorder 80-Muscle `MyoSuite/MyoLegs` × Real B-Rep Rev 6.1 CAD** renderer (`stroke_hemiplegia`, `cp_crouch`, `parkinsons_fog`, `sarcopenia_frailty`, `footdrop_trendelenburg` + Complete SCI 6-panel dashboard) w/ live `mj_rnePostConstraint` reverse-reaction & bolt-slip/CFRP audit | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_disorders_suite.py --case all` |
| [scripts/test_myosuite_disorders_suite.py](./scripts/test_myosuite_disorders_suite.py) | 7 pure-stdlib unit tests verifying zero heavy top-level imports and bounded 80-muscle pathology activation profiles across all 5 disorders | `uv run python -m unittest -v scripts/test_myosuite_disorders_suite.py` |
| [scripts/render_myosuite_hospital_rehab_assist.py](./scripts/render_myosuite_hospital_rehab_assist.py) | **NEW Hospital Rehab 3-Tier Assist Suite** (`overhead_bws_rear_pt`, `overhead_bws_side_pt`, 3-act `BWS+CrutchUI-2L+PT` progression + 4-panel load-sharing dashboard) inside `MuJoCo 3.17.0 × MyoLegs` (80 muscles × real B-Rep Rev 6.1, `docs/30`) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_hospital_rehab_assist.py --case all` |
| [scripts/test_myosuite_hospital_rehab_assist.py](./scripts/test_myosuite_hospital_rehab_assist.py) | 3 pure-stdlib unit tests for vertical load conservation & support-mode integrity | `uv run python -m unittest -v scripts/test_myosuite_hospital_rehab_assist.py` |
| [scripts/render_myosuite_7imu_spatial_estimation.py](./scripts/render_myosuite_7imu_spatial_estimation.py) | **NEW Live 7-IMU (`EXO_7IMU_LOGICAL`: Waist×1, Hip L/R×2, Knee L/R×2, Ankle L/R×2) 3D Spatial Frame Estimator** running real `MultiImuSpatialEstimator` at `100 Hz` inside `MuJoCo 3.17.0 × MyoLegs` w/ RGB axis triads, 3D skeleton/hull & `BMM350` EMI gating (`docs/30`) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_7imu_spatial_estimation.py` |
| [scripts/test_myosuite_7imu_spatial_estimation.py](./scripts/test_myosuite_7imu_spatial_estimation.py) | 3 pure-stdlib unit tests verifying `MyoLegs -> ISB` frame transform & `EXO_7IMU_LOGICAL` round-trip | `uv run python -m unittest -v scripts/test_myosuite_7imu_spatial_estimation.py` |
| [scripts/render_100kg_torque_envelope_stress_test.py](./scripts/render_100kg_torque_envelope_stress_test.py) | **NEW `100 kg` Complete SCI (`135.3 kg`) Torque Envelope Test** (`165/130/85 M5` vs `200/180/110 M6` across Level Walk, Sit-to-Stand, `8°` Ramp, `16 cm` Stair, `docs/31`) | `~/.venvs/myosuite/bin/uv run python scripts/render_100kg_torque_envelope_stress_test.py` |
| [scripts/test_100kg_torque_envelope_stress_test.py](./scripts/test_100kg_torque_envelope_stress_test.py) | 3 pure-stdlib unit tests verifying `M5→M6` bolt-slip capacity & exact `135.30 kg` MJCF mass sum | `uv run python -m unittest -v scripts/test_100kg_torque_envelope_stress_test.py` |
| [scripts/render_myosuite_cuff_tightness_stress_test.py](./scripts/render_myosuite_cuff_tightness_stress_test.py) | **NEW `MyoLegs` 80-Muscle 5-Level Cuff Tightness Sweep** (`Tight Ratchet` → `Very Loose/Slipping`, toe-drag & drift threshold, `docs/31`) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_cuff_tightness_stress_test.py` |
| [scripts/test_myosuite_cuff_tightness_stress_test.py](./scripts/test_myosuite_cuff_tightness_stress_test.py) | 3 pure-stdlib unit tests for cuff-fit pass/fail gate & monotonic sweep | `uv run python -m unittest -v scripts/test_myosuite_cuff_tightness_stress_test.py` |
| [scripts/render_myosuite_paralytic_shoe_contact.py](./scripts/render_myosuite_paralytic_shoe_contact.py) | **NEW `MyoLegs` 80-Muscle Paralytic Shoe Foot-Sensor Resilience Test** (`1. NO ROBOT` vs `2. Legacy Sensor` vs `3. Paralytic Shoe-Aware` under `30% BWS` + `38 N` preload + `70%` EVA damping + heel-lift fault, `docs/33`) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_paralytic_shoe_contact.py` |
| [scripts/test_myosuite_paralytic_shoe_contact.py](./scripts/test_myosuite_paralytic_shoe_contact.py) | 2 pure-stdlib unit tests verifying zero heavy top-level imports & live `cc -std=c99 -Wall -Wextra -Werror` parity for `paralytic_shoe_foot_contact.h` | `uv run python -m unittest -v scripts/test_myosuite_paralytic_shoe_contact.py` |
| [scripts/render_myosuite_foot_sensor_failure_fallback.py](./scripts/render_myosuite_foot_sensor_failure_fallback.py) | **NEW `MyoLegs` 80-Muscle Foot-Cable Chatter & Snap Survival Test** (`1. NO ROBOT` vs `2. Legacy Blind` vs `3. Upper-Leg Sensorless Fallback` using Hip/Knee torque + FK ΔZ + Shank IMU, `docs/35`) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_foot_sensor_failure_fallback.py` |
| [scripts/test_myosuite_foot_sensor_failure_fallback.py](./scripts/test_myosuite_foot_sensor_failure_fallback.py) | 2 pure-stdlib unit tests verifying zero heavy top-level imports & fault timeline integrity | `uv run python -m unittest -v scripts/test_myosuite_foot_sensor_failure_fallback.py` |
| [scripts/unified_telemetry_control_room.py](./scripts/unified_telemetry_control_room.py) | **4-Tier Zero-Halt Mission-Control Telemetry Engine** ([`docs/27`](../../docs/27-unified-realtime-telemetry-and-control-room.ko.md)): latency/bandwidth analyzer (BLE 6.0 `15–30 ms` UI-only vs forbidden live SWD Halt vs `<2 µs` `SEGGER RTT` vs `1 kHz` `EtherCAT`/`USB-C` vs `500 Hz` `microSD`), zero-heap C99 header (`gait_telemetry_hub.h`) & offline dashboard HTML generator | `uv run python scripts/unified_telemetry_control_room.py --profile exo_12dof --out-dir ./ctrl_out` |
| [scripts/test_unified_telemetry_control_room.py](./scripts/test_unified_telemetry_control_room.py) | 3 unit tests covering bandwidth/latency invariants, live `clang -std=c99 -Wall -Wextra -Werror` compilation of `gait_telemetry_hub.h`, and offline dashboard HTML | `uv run python -m unittest -v scripts/test_unified_telemetry_control_room.py` |
| [scripts/algorithm_simulation_lab.py](./scripts/algorithm_simulation_lab.py) | **8-Suite Software Algorithm Interactive Simulation Lab** (offline HTML5 + JSON + lazy-matplotlib 8-panel PNG): EKF/multi-IMU, DOB/ESO+CTC, LIPM-MPC+anti-buckle, HZD Bézier+AAN, Locked-Weight RL+Ames HOCBF shield, HiLO GP-BO/CMA-ES+RMA, RGB-D Vision glare/timeout fallback & Layer-2 LLM Guardrail FSM | `uv run python scripts/algorithm_simulation_lab.py --out-html ./algo_lab.html --out-json ./algo_verify.json` |
| [scripts/test_algorithm_simulation_lab.py](./scripts/test_algorithm_simulation_lab.py) | Unit tests verifying all `8/8` algorithm simulation KPIs and offline zero-CDN HTML (educational/unit-test proxy only, NOT 3D physics proof) | `uv run python -m unittest -v scripts/test_algorithm_simulation_lab.py` |
| [scripts/mujoco_c99_closed_loop_hil.py](./scripts/mujoco_c99_closed_loop_hil.py) | **Genuine MuJoCo 4.2.0 × Native `clang`-Compiled C99 Binary Closed-Loop HIL**: compiles real `gait_sensor_health_gate.h` + `gait_telemetry_hub.h` (`436 B` exact) into a shared library invoked via `ctypes` every `1 ms` `mj_step` (lazy `mujoco`/`matplotlib`/`Pillow`) | `uv run --with mujoco --with matplotlib --with pillow python scripts/mujoco_c99_closed_loop_hil.py --out-gif ../../assets/demo_mujoco_c99_real_hil_closed_loop.gif` |
| [scripts/test_mujoco_c99_closed_loop_hil.py](./scripts/test_mujoco_c99_closed_loop_hil.py) | Pure-stdlib + `clang` CI unit test compiling & executing the real C99 HIL bridge library (`436 B` frame assert, `POST`, CRC-fault hold) | `uv run python -m unittest -v scripts/test_mujoco_c99_closed_loop_hil.py` |
| [scripts/sensor_mcu_ingestion_hil.py](./scripts/sensor_mcu_ingestion_hil.py) | **Wired Sensor-to-MCU Ingestion, 6-Fault Health Gate & Bench Verifier** (`gait_sensor_health_gate.h` C99 + `POST`, `COBS+CRC16` loopback verifier & offline educational HTML5 UI) | `uv run python scripts/sensor_mcu_ingestion_hil.py --profile exo_12dof --verify-loopback --emit-c ./gait_sensor_health_gate.h` |
| [scripts/test_sensor_mcu_ingestion_hil.py](./scripts/test_sensor_mcu_ingestion_hil.py) | 4 unit tests: `6/6` fault isolation, COBS+CRC16 loopback & fault inject, offline HTML/JS syntax, and live `clang -std=c99 -Werror` compile+run of `gait_sensor_health_gate.h` | `uv run python -m unittest -v scripts/test_sensor_mcu_ingestion_hil.py` |
| [scripts/biomechanical_gait_motion_engine.py](./scripts/biomechanical_gait_motion_engine.py) | **NEW 7-Principle Biomechanical Gait Synthesizer & `SL-10` Auditor** (literature contract, 6 profiles, 16-joint ROM, hybrid stance-IK / swing-FK `C¹` Hermite, counter-rot, VOR head stab, shoulder→elbow→wrist lag, `docs/37`) | `uv run python scripts/biomechanical_gait_motion_engine.py --demo` |
| [scripts/render_myosuite_natural_gait_biomechanics.py](./scripts/render_myosuite_natural_gait_biomechanics.py) | **NEW Real MuJoCo `3.17.0` × 80-Muscle `MyoLegs` Before-vs-After Natural Gait Renderer** (rigid upper body vs counter-rot/VOR head/3-seg arm follow-through GIF + dashboard) | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_natural_gait_biomechanics.py` |
| [scripts/render_all_patient_before_after_mujoco.py](./scripts/render_all_patient_before_after_mujoco.py) | **Side-by-Side Unassisted vs Assisted MuJoCo Renderer** covering all clinical patient disorder profiles with `1.00×` real-time GIF export | `~/.venvs/myosuite/bin/uv run python scripts/render_all_patient_before_after_mujoco.py` |
| [scripts/render_hmi_3mode_control_mujoco.py](./scripts/render_hmi_3mode_control_mujoco.py) | **3-Mode Operator Control MuJoCo Renderer** (PT Backpack Panel, Handheld BLE Remote, Patient `CrutchUI-2L` transitions & fall-safety check) | `~/.venvs/myosuite/bin/uv run python scripts/render_hmi_3mode_control_mujoco.py` |
| [scripts/render_myosuite_before_after_gif.py](./scripts/render_myosuite_before_after_gif.py) | **Synchronized `MyoSuite/MyoLegs` Before-vs-After GIF Exporter** pairing bare-patient vs exoskeleton-assisted kinematics side-by-side | `~/.venvs/myosuite/bin/uv run python scripts/render_myosuite_before_after_gif.py` |
| [scripts/actuator_pendulum_bench_sim.py](./scripts/actuator_pendulum_bench_sim.py) | **3-Robot (`HEAVY`/`NORMAL`/`LIGHT`) Pendulum Actuator & Motor-Driver Characterization Bench (`Exp 1–8`)**: pure-stdlib CI fallback + lazy MuJoCo 4.2.0 × native `clang`-compiled C99 `foc_motor_driver.h` (drop, torque step, regen chopper, STO/`R_GS`, 30-min thermal, chirp `-3 dB` Bode, CTC/impedance impulse recovery, SVPWM torque-speed envelope) | `uv run --extra sim python scripts/actuator_pendulum_bench_sim.py --robot all --mode mujoco` |
| [scripts/test_actuator_pendulum_bench_sim.py](./scripts/test_actuator_pendulum_bench_sim.py) | 8 pure-stdlib + optional `clang` unit tests covering zero heavy top-level imports, chopper math, live 3-robot KiCad PCB audit, torque-speed envelopes, Bode chirp extractor, Exp 1–8 pass/fail, MJCF XML & C99 `-Werror` compile | `uv run python -m unittest -v scripts/test_actuator_pendulum_bench_sim.py` |

## 5. Simulation Fidelity & Safety Disclaimer

- The Tier 1 HTML5 simulator models articulated sagittal/coronal kinematics, planar/lateral LIPM CoM-ZMP balance, and joint-level DOB/Impedance/HOCBF dynamics for **rapid visualization, intuition, and education** — it does **not** replace full 3D foot-ground contact friction/impact physics.
- Always run **Tier 2 MuJoCo / Gazebo 3D contact simulation**, followed by **physical HIL dynamometer bench testing**, **ISO 14971 FMEA**, and accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78** (or **ISO 13482**) safety testing before any human clinical trial.

### 5.1 Coronal Sway, Lateral Stagger & Extreme Field-Stress Gate
- `audit_coronal_perturbation_stress(...)` in [scripts/mujoco_gait_sim.py](./scripts/mujoco_gait_sim.py) provides a pure-stdlib pass/fail audit for left-right staggering, asymmetric weight shifts, and extreme lateral impulse testing (`hip_roll` / `ankle_roll` rating bounds, roll limits `≤ 18°` overground or `≤ 25°` with `PEL-126` ceiling BWS catch, recovery time, and no unarrested floor falls).
- Always test all **3 real-world clinical protection tiers** separately instead of hiding physical limits: (1) unassisted exoskeleton foot-ZMP limit, (2) clinical exoskeleton + active `CrutchUI-2L` forearm-crutch bracing, and (3) overhead `PEL-126` ceiling BWS steel tether catch.

### 5.2 Full-Load Electro-Mechanical Motor Telemetry (`135.30 kg` Real Data)
- `compute_pmsm_foc_bus_telemetry(...)` and `audit_electromechanical_motor_telemetry(...)` in [scripts/mujoco_gait_sim.py](./scripts/mujoco_gait_sim.py) compute real-time PMSM FOC phase currents (`Iq`), DQ voltages (`Vdq`), SVPWM modulation index (`V_bus / √3`), and quadratic `48 V 15S4P LiFePO4` bus voltage sag/regen directly from MuJoCo joint torques and velocities.
- **Verified hardware sizing catch at `135.30 kg` (`100 kg` patient + `35.3 kg` Rev 6.1 exo):** undersized `qdd_9p75_baseline` (`9.75:1 / 0.276 Ω`) failed (`3,738 W · 102.4 A · 151.5% SVPWM · 37.5 V sag · 0.26 h`), whereas properly sized `clinical_24_1` (`24:1 / 20:1, 0.14/0.18 Ω`, `TQ ILM85×26 / Kollmorgen TBM2G` class) passed cleanly (`520.9 W · 47.4 A pk · 64.0% SVPWM · 44.5–48.01 V · 1.88 h · 2.87° RMS`).

### 5.3 Anthropometric Control Parameterization & 4-Disorder Before/After Verification
- `compute_anthropometric_control_params(...)` in [scripts/mujoco_gait_sim.py](./scripts/mujoco_gait_sim.py) scales **3D-IK leg lengths (`L_thigh`, `L_shank`), foot-size ZMP toe margin (`foot_scale = foot_toe / 0.213`), ankle height (`pz_ds`), LIPM natural frequency (`ω₀ = √(g / pz_ds)`), pelvic lateral shift (`y_hip`), and mass-proportional PD gains (`mass_gain_scale`)** across `155–195 cm` (`EU 35–46`).
- **Real physics catch:** shrinking the foot from `290 mm` to `EU 41 (265 mm)` without `foot_scale` pushed anterior ZMP advance onto the toe edge (`margin ≈ 0 mm`), tipping `Stroke +EXO` and bare-human trials. Applying `foot_scale` + `adv_scale` + stoop compensation fixed all `4/4` disorders and `3/3` heights.
- `audit_before_after_disorder_correction(...)` verifies that every disorder profile improves significantly from **Before (bare human, no robot)** to **After (wearing 12-DOF exo)**: prevents `Complete SCI` `0 Nm` collapse, restores `Stroke` foot-drop clearance (`+3.7 cm`), eliminates `Parkinson's` `1,500 ms` FOG freeze, and corrects `Sarcopenia` crouched pitch (`9.4° → 6.2°`).

### 5.4 Real-World Clinical Field Scenarios (PT+BWS, Foot-Drag Circumduction & Waist/Pelvic Gait)
- `audit_compensatory_gait_reduction(...)` in [scripts/mujoco_gait_sim.py](./scripts/mujoco_gait_sim.py) enforces three field-realistic rehab gates:
  1. **`complete_sci_field_rehab`:** visible **physical therapist handle spotting** (`PEL-125`, `mean 3.9 N`) + **overhead `20%` ceiling BWS harness** (`PEL-126`, `216.4 N`) + `CrutchUI-2L` preventing `0 Nm` collapse.
  2. **`foot_drag_circumduction`:** reduces swing floor-drag (`76.4% → 12.0%`), cuts outward semicircle circumduction (`10.8 → 8.0 cm`), and raises clearance (`2.4 → 5.8 cm`).
  3. **`pelvic_waist_compensation`:** cuts Trendelenburg/hip-hiking coronal roll (`11.7° → 6.6°`) and waist yaw twist (`10.3° → 5.1°`).

### 5.5 Anatomical Musculoskeletal (`18` Rajagopal Muscles), Voigt Soft-Tissue pHRI & `MyoSuite/MyoLegs` (`80` Muscles)
- [scripts/anatomical_phri_and_myosuite_builder.py](./scripts/anatomical_phri_and_myosuite_builder.py) upgrades rigid lumped human dummies to **18 Hill-type muscles**, **Riener & Edrich (1999)** biarticular passive moments (`fpmax=0.02` avoids double-counting passive tendon lock-up!), **MAS 0–4** spasticity, **2-segment MTP toe rocker** (`0.78 · foot_toe`, `115 Nm/rad`), **multi-segment spine + elbows**, and **Voigt soft-tissue cuffs** (`docs/17`).
- **Real `500 Hz` MuJoCo 4.2 proof of passive `±15 mm` knee ICR slider:** Rigid 1-axis knee spiked thigh cuff pressure to **`38.3 kPa` (`ULCER WARN > 35 kPa`) / `140.3 N` shear**, whereas Rev 6.1 `±15 mm` ICR slider dropped it to **`24.5 kPa (-36%) / 97.5 N (-31%) / 95.7%` Yandell efficiency**.
- Also emits `myosuite_myolegs_rev61_cosim.py` coupling **`myo_sim.load_spec("myolegs")`** (`myosuite 3.1.0` + `myo-sim 0.2.5`, 80 lower-limb muscles, 29 joints, `74.98 kg` human mass conserved with articulated swinging arms) in two synchronized visual modes: **`visual_style="clothed"`** and **`visual_style="xray_cutaway"`**. **Clinical-speed recalibration (`docs/25`, Louie et al. 2015 `0.26 m/s` SCI norm, `1.00×` exact real-time GIF):** slowed default `freq_hz` from `0.68` (`0.71 m/s`) → **`0.34 Hz` (`40.8 spm`, `0.258 m/s`, `9.0 s / 4,500` steps)** — preserving **`GRF 69.7% BW` (`99.9% mg`), EVA steady peak `1.10 BW`, skin `10.3/16.8 kPa`, `SVPWM 65.6%`, `V_min 45.77 V` (`2.36 h`)** while honestly flagging slow-dwell garment slip (`13.9 mm`) and AFO drift (`28.8 mm`) for tighter strap preload.

### 5.6 Mandatory Clinical Gait-Speed & `1.00×` Real-Time GIF Rule (`docs/25`)
- **NEVER** demo pathological gait at healthy-adult speeds (`> 0.8 m/s`) or ship hidden fast-forward GIFs (`playback_ratio > 1.05`).
- Always run `audit_clinical_speed_and_realtime_credibility(disorder, speed_mps, cadence_spm, ds_ratio_pct, sim_dt_per_frame_ms, gif_duration_ms)` before publishing simulation GIFs or claims, citing **Louie et al. (2015)** (`complete_sci`: `0.10–0.45 m/s`, mean `0.26 m/s`), **Perry et al. (1995)** (`stroke`: `< 0.40 m/s` household), and **Studenski et al. (2011)** (`frailty`: `< 0.80 m/s`).

### 5.7 7-Principle Biomechanical Gait Naturalness & `SL-10` Motion Quality Gate (`docs/37`)
- Every simulation animation and `MyoLegs` digital twin follows all 7 principles via [biomechanical_gait_motion_engine.py](./scripts/biomechanical_gait_motion_engine.py) (`6/6` profiles PASS `SL-10`: `0.00 mm` stance slip via analytical 2-link IK, `0` ROM violations across 16 joints, `C¹` Hermite swing-FK loop gap `≤ 0.204°`, pelvis↔thorax counter-rotation `r ≤ -0.98`, VOR head yaw RMS `≤ 0.70°`, and ordered shoulder→elbow→wrist follow-through `21° / 36–42°`).
- Both Rajagopal 18-muscle MJCF and clothed 80-muscle `MyoLegs` bridge expose articulated `human_thorax_yaw`, `human_neck_yaw/pitch`, and `human_hand_{l,r}` (`wrist_flex`, `wrist_dev`) DOFs (`11` upper-body actuators).
- Stamp every clinical GIF frame header with **`1.0x REAL-TIME`** and live speed (`m/s`).

### 5.7 Zero-BLE Real-Time Control-Room Telemetry Boundary (`docs/27`)
- **BLE (`15–30 ms` jitter, multi-joint saturation) and live SWD CPU-Halt debugging are forbidden** for `1 kHz` closed-loop sensor/control monitoring because control-loop execution competes with telemetry bandwidth.
- Always route unified 6-joint/12-joint mission-control telemetry through hardware-offloaded **DMA `1 kHz EtherCAT / USB-C CDC` + `< 2 µs SEGGER RTT` + `500 Hz microSD`** via `scripts/unified_telemetry_control_room.py` (`gait_telemetry_hub.h`, zero-heap C99 with **exact compile-time `sizeof(gait_tlm_frame_t) == GAIT_TLM_RAW_BYTES` assert**, lock-free `gait_tlm_dblbuf_t`, and named `gait_tlm_temp_ch_t` temperature channel map), reserving BLE strictly for **`5–10 Hz` slow UI/configuration**.

### 5.8 Mandatory Reverse-Reaction (`mj_rnePostConstraint`), Realistic Hardware Torque Cap & Bolt-Slip / CFRP Gate
- **NEVER** leave flat oversized actuator caps (e.g., `[-280, +280] Nm` on an ankle rated `≤ 99 Nm`) inside musculoskeletal MuJoCo sims — they hide real motor saturation and bolt-loosening overload.
- Match `forcerange` to real joint hardware ratings (`hip ±165 Nm`, `knee ±130 Nm`, `ankle ±85 Nm` for `Rev 6.1`) and call `mujoco.mj_rnePostConstraint(model, data)` every steady-state physics step to read internal 6-axis link reactions (`data.cfrc_int`).
- Pass peak actuator torques and `cfrc_int` loads into `audit_reverse_reaction_and_fastener_integrity(...)` verifying **VDI 2230 bolt friction-slip (`MAT-02/04/06`, `SF ≥ 1.50` BEFORE dowels engage)**, **ISO 2338 dowel shear (`SF ≥ 2.50`)**, **`THG-304`/`SHK-404` CFRP static (`≥ 2.50`) & `10⁷` fatigue (`≥ 1.50`)**, and **`Ø6 17-4PH` detent pin double-shear (`≥ 10.0`)**.
- Always disclose virtual overhead BWS (`mean_bws_pct_bw`) and trunk stabilization torque (`peak_virtual_rot_nm`) in reports and dashboards when physical crutches are absent from the MuJoCo scene.

### 5.9 Incomplete SCI (`AIS C/D`) AAN & Loose-Cuff Safety Interlock (`docs/32`)
- **Incomplete SCI AAN (`render_myosuite_incomplete_sci_aan.py`):** Always compare `1. NO ROBOT (Bare AIS C/D)` vs `2. 100% Stiff Position` vs `3. AAN Cooperative` using **both raw power (`W`) and velocity-normalized Energy per Meter (`J/m`)** so faster AAN walking is never misread as wasteful.
- **Loose-Cuff Interlock (`cuff_fit_safety_interlock.h` / `render_myosuite_cuff_slip_interlock.py`):** **NEVER** boost motor torque or position gain when a cuff loosens (`torque_scale <= 1.0` strictly enforced). Block gait start unless FSR preload is `3.0–25.0 kPa` and buckle is closed; debounce mid-walk faults (`>= 120 ms`) on FSR `< 3.0 kPa`, `|θ_exo - θ_imu| > 8°`, or drift `> 15 mm` into a smooth `0.60 s` deceleration **`SAFE_HOLD`** with amber HMI alert.

### 5.10 Paralytic Shoe-On-Robot Foot-Sensor Resilience (`docs/33`)
- **Sub-surface load cells + lifted auto-tare (`paralytic_shoe_foot_contact.h` / `render_myosuite_paralytic_shoe_contact.py`):** Always evaluate foot-contact estimators against real `mj_contactForce` floor contacts with **`30% BWS` + `38 N` shoe/cam-ratchet strap preload + `70%` EVA shock damping + low clinical gait speed (`~0.34 Hz`)**. Lifted auto-tare + bilateral load-share (`F_side / (F_L + F_R)`) + clearance-gated ZUPT cut false swing stance from **`6.21% → 0.0%`**, raised contact accuracy **`97.03% → 99.35%`**, doubled `PRE_SWING_TOE_OFF` triggers (`134 → 269` ticks), and detected `100.0%` of in-shoe heel-lift faults (`< 1.5 kPa`).

### 5.11 Real-World Foot-Cable Snap & Zero-Foot-Sensor Fallback (`Rev 6.3`, `docs/35`)
- **Chatter/stuck detectors + Upper-Leg Fallback (`render_myosuite_foot_sensor_failure_fallback.py`):** Frayed wire chatter (`t=4.0–4.5 s`, `0↔360 N`) followed by complete open-circuit cable snap (`t ≥ 4.5 s`, `0 N`!) is detected in **`8.0 ms`**, triggering seamless fallback to Hip/Knee torque + bilateral FK `Δz` + Shank IMU (`0.75×` safe speed): **`80.11%` (legacy blind) → `96.0%` (`+15.9%p`)** post-fault contact accuracy!

### 5.12 3-Robot MuJoCo 4.2.0 × C99 FOC Pendulum Characterization Bench (`Exp 1–8`)
- [scripts/actuator_pendulum_bench_sim.py](./scripts/actuator_pendulum_bench_sim.py) and `scripts/verify_motor_driver_mujoco_bench.py` characterize **ALL three flagship robots** (`HEAVY` `TitanStride-H48` `27:1 / 23:1 Wolfrom QDD`, `NORMAL` `EXO-12DOF` `50:1`, `LIGHT` `GaitLite-W1` `9:1 / 10:1`) on real B-Rep CAD STL pendulum rigs against literature benchmarks (**Katz 2018**, **Yu et al. 2020 `arXiv:2004.00467`**, **IEC 80601-2-78**).
- Verified `5/5` fixed variants **`ALL=PASS`** (`E1–E8`: `0.32–0.56%` torque RMSE, `1.0 ms` hardware STO cutoff, `> 60 Hz` current-loop Bode bandwidth, `102–400 ms` impulse recovery, `34.4–67.5%` gait voltage headroom, `32.9–38.5°C` 30-min skin temp) and `3/3` intentional legacy `*_before` variants **`ALL=FAIL`** (catching `BAT54A` STO failure, chopper latch, `R_GS` overload, and `8 A` clipping).

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-3d-engineering-builds`

| Script / Test | Command |
| :--- | :--- |
| [scripts/engineering_twin_models.py](./scripts/engineering_twin_models.py) | `uv run python scripts/engineering_twin_models.py` |
| [scripts/explainer_qa_and_quote_verifier.py](./scripts/explainer_qa_and_quote_verifier.py) | `uv run python scripts/explainer_qa_and_quote_verifier.py` |
| [scripts/ga_drawing_sheets_svg.py](./scripts/ga_drawing_sheets_svg.py) | `uv run python scripts/ga_drawing_sheets_svg.py` |
| [scripts/generate_3d_engineering_builds_studio.py](./scripts/generate_3d_engineering_builds_studio.py) | `uv run python scripts/generate_3d_engineering_builds_studio.py` |
| [scripts/subsystem_cutaway_explainer.py](./scripts/subsystem_cutaway_explainer.py) | `uv run python scripts/subsystem_cutaway_explainer.py` |
| [scripts/test_3d_engineering_builds.py](./scripts/test_3d_engineering_builds.py) | `uv run python -m unittest -v scripts/test_3d_engineering_builds.py` |
| [scripts/test_cutaway_explainer_and_qa.py](./scripts/test_cutaway_explainer_and_qa.py) | `uv run python -m unittest -v scripts/test_cutaway_explainer_and_qa.py` |

References: [merged-gait-robot-3d-engineering-builds-playbook.md](./references/merged-gait-robot-3d-engineering-builds-playbook.md) · [01-meta-pavy-13-panel-digital-twin-architecture.md](./references/01-meta-pavy-13-panel-digital-twin-architecture.md)

### Consolidated from `gait-robot-opensource-cad-cae-web3d`

| Script / Test | Command |
| :--- | :--- |
| [scripts/opensource_cad_cae_web3d_builder.py](./scripts/opensource_cad_cae_web3d_builder.py) | `uv run python scripts/opensource_cad_cae_web3d_builder.py` |
| [scripts/test_opensource_cad_cae_web3d.py](./scripts/test_opensource_cad_cae_web3d.py) | `uv run python -m unittest -v scripts/test_opensource_cad_cae_web3d.py` |

References: [merged-gait-robot-opensource-cad-cae-web3d-playbook.md](./references/merged-gait-robot-opensource-cad-cae-web3d-playbook.md) · [01-parametric-cad-stack-and-interference-audit.md](./references/01-parametric-cad-stack-and-interference-audit.md) · [02-electric-machine-em-thermal-and-fea-cae.md](./references/02-electric-machine-em-thermal-and-fea-cae.md) · [03-web3d-threejs-gltf-meshopt-and-model-viewer.md](./references/03-web3d-threejs-gltf-meshopt-and-model-viewer.md)
