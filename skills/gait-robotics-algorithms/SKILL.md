---
name: gait-robotics-algorithms
description: >-
  Guides the design, mathematical formulation, simulation, safety verification,
  and multi-stack implementation (Python, C++20/ROS 2, TypeScript) of gait-impairment
  rehabilitation and assistive robotics algorithms. Use when developing exoskeleton
  or end-effector gait robot controllers for complete paralysis (SCI AIS A/B) or
  incomplete paralysis (stroke hemiparesis, SCI AIS C/D, cerebral palsy, Parkinson's
  FOG), IMU/sEMG continuous gait phase estimators, LIPM/ZMP/ICP/MPC balance
  planners, impedance/admittance Assist-as-Needed (AAN) controllers, or
  OpenSim/MuJoCo/Isaac Lab RL and Human-in-the-Loop optimization pipelines.
  KO: 보행 알고리즘, 제어기, FSM, 7-IMU 공간계, 이동거리/케이던스, 발 끌림, 능동제어, 역동역학, SE(3), DOB/ADRC, HZD, C++20/C99 제어기, 개인화, 사용자 맞춤, 환자별 파라미터 최적화, HiLO, BO/CMA-ES.
---

# Gait Robotics Algorithms

Systematic engineering runbook for designing software and control algorithms for lower-limb rehabilitation and assistive robots. Always keep biomechanical sign conventions, patient impairment class, actuator dynamics, and IEC 80601-2-78 safety envelopes aligned.

## 0. Quick-Start: One-Command Normal-Gait Software Generator

To help users generate ready-to-run **normal-gait correction software** for any of **6 gait disorders** (`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`) in one command:

```bash
# List all 6 supported disorders and synthesized control laws
uv run python scripts/generate_gait_software.py --list-disorders

# List all 5 supported locomotion terrains (level walk, ramp up/down, stair up/down)
uv run python scripts/generate_gait_software.py --list-terrains

# Generate full multi-terrain runnable bundle with explicit patient anthropometry
uv run python scripts/generate_gait_software.py \
  --disorder complete_sci --terrain multi_terrain --slope-deg 8.0 --stair-riser-m 0.175 \
  --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot

# Run Before-vs-After normal-gait simulation demo without writing files
uv run python scripts/generate_gait_software.py --disorder foot_drop --demo
```

Each generated bundle includes a standalone zero-dependency `python/normal_gait_controller.py --simulate --terrain all` comparing **Unassisted Pathological Walk** vs **Robot-Assisted Normal-Gait Correction** across **level walking, ramp ascent/descent, and stair ascent/descent** (DOB + impedance/CTC + Ames HOCBF + IEC 80601-2-78 safety limits), plus warning-clean single-joint AND **C1-blended multi-terrain C++20 / C99** headers and optional 15-file **ROS 2 `ros2_control` + Gazebo Sim** package.

## 1. Impairment-to-Architecture Routing Matrix

| Patient Profile | Primary Goal | Sensing Modality | Phase Estimator | Mid-Level Planner | Low-Level Controller | Safety Fallback Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Complete Paralysis** (SCI AIS A/B) | Full mobility replacement, posture, standing | IMU, joint encoders, FSR/load cells, optional F/T | State machine + kinematic progress / contralateral cues | 3D-LIPM, ICP push recovery, ZMP Preview / Linear MPC, quintic swing splines | High-bandwidth position/torque tracking with active balance | Controlled viscous damping / posture lock (prevent collapse) |
| **Incomplete Paralysis / Stroke** (Hemiparesis, AIS C/D) | Neuroplasticity, symmetry, anti-slacking | IMU, joint encoders, sEMG, interaction torque | Adaptive Frequency Oscillator (AFO), holonomic thigh phase variable, contralateral fusion | Virtual tunnel / reference trajectory scaled per joint & side | Impedance/Admittance **Assist-as-Needed (AAN)**, sEMG proportional | Compliant damping release (prevent spastic fight) |
| **Foot Drop** (Peroneal / Post-stroke) | Toe clearance & push-off propulsion | Foot/shank IMU, insole FSR, TA/GAS sEMG | Fast gait phase + Zeni HS/TO + MTC trigger | Ankle DF/PF torque pulse spline | Cable/QDD soft-exosuit torque control | Zero-tension / compliant free-wheel release |
| **Cerebral Palsy / Pediatric** | Guided alignment & functional walking | Encoders, load cells, IMU, optional sEMG | Robust phase variable or temporal CNN/TCN | Asymmetric joint-by-joint AAN corridor | Low-inertia impedance with tight pediatric torque limits | Immediate soft-wall + gentle viscous damping |
| **Parkinson's Disease (FOG)** | Cueing & freezing mitigation | Shank/waist IMU, FSR | Spectral Freeze Index ($E_{3\text{--}8\text{Hz}} / E_{0.5\text{--}3\text{Hz}}$) + phase | Adaptive cadence cueing / step initiation | Transparent impedance + rhythmic torque nudge | Halt actuation gently when tremor/freeze persists |

## 2. Five-Step Algorithm Selection Workflow

1. **Define Clinical Profile & Actuation**
   - Specify AIS/GMFCS/pathology, unilateral vs bilateral deficit, and hardware type:
     - **QDD / SEA (torque-controlled, backdrivable):** prefer **impedance control** + direct torque feed-forward.
     - **High-ratio geared / end-effector frames:** prefer **admittance control** using external F/T sensor feedback.
   - Lock ISB sagittal conventions (flexion positive) and patient anthropometry. Read [01-biomechanics-and-control-hierarchy.md](./references/01-biomechanics-and-control-hierarchy.md).

2. **Build Perception & Continuous Gait Phase Estimation**
   - Filter IMUs (Madgwick/Mahony or kinematic-constraint EKF) and preprocess sEMG (20–450 Hz bandpass, 50/60 Hz notch, rectification, 2–6 Hz envelope).
   - Select **AFO** for rhythmic steady-state speed tracking, **holonomic phase variable** for non-periodic perturbations/stops, or **contralateral fusion / deep temporal models** for severe asymmetry.
   - Read [02-perception-and-gait-phase-estimation.md](./references/02-perception-and-gait-phase-estimation.md).

3. **Design Mid-Level & Low-Level Control**
   - **Complete paralysis:** use 3D-LIPM, ICP step recovery, and ZMP-constrained Linear MPC with explicit support-polygon bounds. Read [03-complete-paralysis-balance-and-trajectory.md](./references/03-complete-paralysis-balance-and-trajectory.md).
   - **Incomplete paralysis:** avoid rigid position tracking (prevents motor *slacking*). Apply Emken-style forgetting-factor AAN impedance, deadzone virtual tunnels, or sEMG-driven Hill-type torque control. Read [04-incomplete-paralysis-aan-and-phri.md](./references/04-incomplete-paralysis-aan-and-phri.md).

4. **Simulate, Learn & Personalize**
   - Use **OpenSim** for offline anatomical IK/ID/CMC ground truth, **MuJoCo/MyoSuite** for contact-rich musculoskeletal co-simulation, and **Isaac Lab** for massively parallel RL with domain randomization.
   - Personalize low-dimensional torque splines via **HiLO** (CMA-ES / Bayesian Optimization) when real-world trials are feasible. Read [05-musculoskeletal-sim-rl-and-hilo.md](./references/05-musculoskeletal-sim-rl-and-hilo.md).

5. **Wrap in Safety Envelope & Validate Multi-Stack**
   - Wrap *every* controller output (classical or RL) inside an **IEC 80601-2-78** deterministic safety supervisor before reaching actuators.
   - Evaluate clinical outcomes (GPS/GVS, Robinson SI, Patterson swing-time ratio, MTC, CoT) and enforce real-time 1 kHz determinism in C++20/ROS 2. Read [06-safety-clinical-validation-and-stacks.md](./references/06-safety-clinical-validation-and-stacks.md).

## 3. Reference Index (Progressive Disclosure)

Load only the reference file needed for the current task:

- [references/01-biomechanics-and-control-hierarchy.md](./references/01-biomechanics-and-control-hierarchy.md) — Gait cycle norms, ISB signs, Tucker 3-level hierarchy, actuator trade-offs.
- [references/02-perception-and-gait-phase-estimation.md](./references/02-perception-and-gait-phase-estimation.md) — IMU/sEMG pipelines, AFO equations, phase variables, Zeni HS/TO, MTC, FOG Freeze Index.
- [references/03-complete-paralysis-balance-and-trajectory.md](./references/03-complete-paralysis-balance-and-trajectory.md) — 3D-LIPM, ICP/DCM, ZMP Preview Control, Linear MPC QP, swing splines, state machines.
- [references/04-incomplete-paralysis-aan-and-phri.md](./references/04-incomplete-paralysis-aan-and-phri.md) — Slacking hypothesis, Impedance/Admittance, Emken AAN, virtual tunnels, Hill-type sEMG torque.
- [references/05-musculoskeletal-sim-rl-and-hilo.md](./references/05-musculoskeletal-sim-rl-and-hilo.md) — OpenSim/MuJoCo/Isaac Lab workflows, AMP, Sim-to-Real randomization, HiLO.
- [references/06-safety-clinical-validation-and-stacks.md](./references/06-safety-clinical-validation-and-stacks.md) — IEC 80601-2-78 safety supervisor, clinical KPIs, Python/C++20 ROS 2/TypeScript templates.
- [references/07-verified-references.md](./references/07-verified-references.md) — Verified DOI bibliography, standards, and textbooks.
- [references/08-complete-sci-full-body-multijoint-architecture.md](./references/08-complete-sci-full-body-multijoint-architecture.md) — Whole-body 12-DOF complete-SCI architecture (waist/pelvis/hip 3DOF/thigh/knee/shank/ankle 2DOF/foot), anthropometric sensitivity, analytic 2-link IK, and coupled X+Y 3D-LIPM state machine.
- [references/09-multi-terrain-walking-ramps-and-stairs.md](./references/09-multi-terrain-walking-ramps-and-stairs.md) — Multi-terrain locomotion (`level_walk`, `ramp_ascent`, `ramp_descent`, `stair_ascent`, `stair_descent`), gravitational/regen power equations, C1 cosine blending, MTC clearance & anti-buckle HOCBF.
- [references/10-ankle-and-foot-contact-triple-fusion.md](./references/10-ankle-and-foot-contact-triple-fusion.md) — 4-zone plantar FSR + foot/shank IMU/encoder + ankle motor-current torque observer triple fusion, 2-of-3 fault isolation, 5-state Perry rocker sub-phases, CoP/ankle torque/power & Swing MTC trip risk.
- [references/11-gait-phase-continuous-torque-and-heavy-duty-scaling.md](./references/11-gait-phase-continuous-torque-and-heavy-duty-scaling.md) — `0–100%` continuous support + phase-locked burst torque decomposition and `70 → 100 → 120 kg` heavy-duty multi-domain scaling table.
- [references/12-imu-attitude-alignment-and-motion-compensation.md](./references/12-imu-attitude-alignment-and-motion-compensation.md) — PCB/IMU mounting alignment (`R_sb`), shock-gated Madgwick quaternion filter (`2–4 g` heel-strike gating), online gyro bias + stance ZUPT, and trunk-tilt restoring torque.
- [references/13-gait-odometry-speed-stride-and-cadence-estimation.md](./references/13-gait-odometry-speed-stride-and-cadence-estimation.md) — Stance-foot 2-link FK odometry + Foot-IMU ZUPT linear-detrend INS fusion, false-step rejection, Robinson step-length SI, and automated `10MWT`/`6MWT`.
- [references/14-clinical-fsm-turning-recovery-and-clonus.md](./references/14-clinical-fsm-turning-recovery-and-clonus.md) — Clinical Master FSM priority arbiter, curved/pivot turning & backward stepping, trip/slip/fall recovery (extending foot-drag clearance), `6.5 Hz` clonus notch + sEMG `MDF` fatigue AAN, online ICP replanning, treadmill/BWS adapter & anthropometry propagation.
- [references/15-pelvic-driven-gait-and-multi-imu-fusion.md](./references/15-pelvic-driven-gait-and-multi-imu-fusion.md) — Trunk (`T8`) vs. pelvis (`S1`) separation, pelvic-driven step intent trigger with anti-fight compliance release, hip-hiking/circumduction clearance boost, 15-IMU encoder cross-check & world-frame gravity compensation ([docs/24](../../docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md)).
- [references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md](./references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md) — Static gravity + functional gyro PCA sensor-to-segment auto-calibration (`R_sb`), 11-landmark world skeleton + Winter (2009) CoM, stance-anchored 3D trajectory, ZARU yaw-bias estimator, Hof (2005) 3D XCoM/MoS, 11-state motion classifier & optional Layer-1 VIO bounded fusion ([docs/29](../../docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md)).
- [../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) — Peer-reviewed SCI complete/incomplete body-weight & BMI research, `135.30 kg` full-load model, FDA exoskeleton caps, and 12 hard-won Rev 1.0–6.4 engineering lessons.
- [../../docs/33-paralytic-shoe-on-robot-foot-sensor-resilience.md](../../docs/33-paralytic-shoe-on-robot-foot-sensor-resilience.md) — Shoe-on-robot foot-sensor resilience for weak/paralyzed patients (lifted auto-tare, bilateral BWS load ratio, EVA-tolerant ZUPT, in-shoe heel-lift warning & zero-heap C99 `paralytic_shoe_foot_contact.h`).

## 4. Executable Verification Scripts

All Python scripts rely solely on the Python 3 standard library; the TypeScript bridge runs directly on Bun with zero external packages.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/generate_gait_software.py](./scripts/generate_gait_software.py) | One-command normal-gait correction software generator (6 disorders → Python/C++20/C99/ROS 2) | `uv run python scripts/generate_gait_software.py --demo` |
| [scripts/test_generator.py](./scripts/test_generator.py) | E2E verification across all 6 disorders (sim improvement, clang++/clang compile, ROS 2) | `uv run python -m unittest -v scripts/test_generator.py` |
| [scripts/asymmetric_load_support_controller.py](./scripts/asymmetric_load_support_controller.py) | Bilateral load-sharing (`L/R GRF`), anti-buckle stance-knee support, coronal Trendelenburg lift & C++20/C99 codegen | `uv run python scripts/asymmetric_load_support_controller.py --demo` |
| [scripts/test_asymmetric_load_support.py](./scripts/test_asymmetric_load_support.py) | 6 unit tests covering `50/50` symmetry, `75/25` unilateral overload, knee buckle arrest, Trendelenburg lift & `-Werror` C99/C++20 compile | `uv run python -m unittest -v scripts/test_asymmetric_load_support.py` |
| [scripts/swing_clearance_and_sts_controller.py](./scripts/swing_clearance_and_sts_controller.py) | Clinical anti-foot-drag swing clearance (`GRF < 10% BW` gate, DOB triple-flexion boost, MAS 4 spasm-yield guard), `45–100 kg` STS peak torque audit & C99/C++20 export | `uv run python scripts/swing_clearance_and_sts_controller.py --demo` |
| [scripts/test_swing_clearance_and_sts_controller.py](./scripts/test_swing_clearance_and_sts_controller.py) | 7 unit tests covering toe FK clearance, pre-swing block, spastic drag boost, MAS 4 yield clamp, NaN guard, `100 kg` STS margins & C99/C++20 export | `uv run python -m unittest -v scripts/test_swing_clearance_and_sts_controller.py` |
| [scripts/complete_sci_fullbody_sim.py](./scripts/complete_sci_fullbody_sim.py) | Patient-specific 12-DOF complete-SCI anthropometry, IK/FK, torque envelope, coupled X/Y 3D-LIPM walk | `uv run python scripts/complete_sci_fullbody_sim.py --demo` |
| [scripts/test_complete_sci_fullbody.py](./scripts/test_complete_sci_fullbody.py) | Unit tests for anthropometric scaling, IK/FK round-trip, and coupled X/Y ZMP stability | `uv run python -m unittest -v scripts/test_complete_sci_fullbody.py` |
| [scripts/gait_phase_estimator.py](./scripts/gait_phase_estimator.py) | AFO, holonomic phase variable, Zeni HS/TO, FOG Freeze Index | `uv run python scripts/gait_phase_estimator.py --demo` |
| [scripts/gait_odometry_and_spatiotemporal_estimator.py](./scripts/gait_odometry_and_spatiotemporal_estimator.py) | **Real-time FK + ZUPT linear-detrend gait odometry** (distance `m`, speed `m/s`, stride, cadence, SI `%`, `10MWT`/`6MWT`, false-step gate) + **zero-heap C++20/C99 export** | `uv run python scripts/gait_odometry_and_spatiotemporal_estimator.py --scenario all` |
| [scripts/test_gait_odometry.py](./scripts/test_gait_odometry.py) | 10 unit tests covering `15 m` overground, `0.15 m/s²` bias detrend, hemiparesis SI, marching rejection, `8°` ramp, dropouts, `NaN`, divergence & live C99/C++20 `-Werror` | `uv run python -m unittest -v scripts/test_gait_odometry.py` |
| [scripts/pelvic_and_multi_imu_gait_controller.py](./scripts/pelvic_and_multi_imu_gait_controller.py) | Trunk (`T8`) vs. pelvis (`S1`) separation, pelvic-driven step intent trigger (`0.25×` anti-fight release), hip-hiking/circumduction clearance boost, 15-IMU encoder cross-check (`6°/50 ms` → `0.40×` cap), world-frame gravity feedforward & zero-heap C99/C++20 export | `uv run python scripts/pelvic_and_multi_imu_gait_controller.py --demo` |
| [scripts/test_pelvic_and_multi_imu_controller.py](./scripts/test_pelvic_and_multi_imu_controller.py) | 8 unit tests: lumbar separation, intent debounce/refractory, hip-hiking boost, encoder mismatch fallback, pelvic-tilt gravity comp, NaN guard, CLI & live `clang`/`clang++ -Werror` parity | `uv run python -m unittest -v scripts/test_pelvic_and_multi_imu_controller.py` |
| [scripts/imu_spatial_pose_and_motion_estimator.py](./scripts/imu_spatial_pose_and_motion_estimator.py) | **Multi-IMU 3D spatial frame estimator**: `R_sb` static+PCA & exact `q_wb = q_ws ⊗ conj(q_sb)`, **Markley (2007) `4×4` `SO(3)` mean**, exact `SO(3)` kinematic chain & Cardan extractor, **3D heel/toe MTC**, **Andrew's convex-hull `mos_polygon_m`**, 3-axis ZARU & world-frame `ω_W`, sampling-rate-invariant Allan drift, **3 hardware presets (`EXO_7IMU_LOGICAL` / `EXO_15IMU_REDUNDANT` / `GAITLITE_1IMU_2ENC`) + gimbal-safe `BMM350` EMI/declination gate**, Layer-1 VIO gate & zero-heap C99/C++20 export | `uv run python scripts/imu_spatial_pose_and_motion_estimator.py --demo` |
| [scripts/test_imu_spatial_pose_and_motion_estimator.py](./scripts/test_imu_spatial_pose_and_motion_estimator.py) | 20 unit tests: `R_sb`/S2S exact recovery, Markley order/sign invariance, `SO(3)` joint round-trip & foot-drop MTC, convex-hull MoS, tilted `ω_W` & `50/1000 Hz` drift invariance, walk+90° turn 3D trajectory, 3 hardware IMU presets, tilted `BMM350` declination/EMI gates, VIO gates, NaN guard, CLI & live `clang`/`clang++ -Werror` parity | `uv run python -m unittest -v scripts/test_imu_spatial_pose_and_motion_estimator.py` |
| [scripts/imu_attitude_and_motion_compensator.py](./scripts/imu_attitude_and_motion_compensator.py) | PCB `R_sb` auto-alignment, shock-gated Madgwick, ZUPT bias, trunk-tilt torque & zero-heap C++20/C99 export | `uv run python scripts/imu_attitude_and_motion_compensator.py --demo` |
| [scripts/test_imu_compensation.py](./scripts/test_imu_compensation.py) | Unit tests for `R_sb` calibration, `3.5 g` gating, ZUPT bias, NaN guard, trunk torque & live `-Werror` C++20/C99 compile | `uv run python -m unittest -v scripts/test_imu_compensation.py` |
| [scripts/ankle_foot_contact_fusion.py](./scripts/ankle_foot_contact_fusion.py) | Ankle/foot-contact triple fusion (FSR/under-deck load cells + IMU/Encoder + Motor observer), 2-of-3 fault isolation, 5 rocker phases, CoP, MTC & **`paralytic_shoe_mode=True`** (lifted auto-tare, bilateral BWS load ratio, EVA-tolerant ZUPT, heel-lift warning, `docs/33`) | `uv run python scripts/ankle_foot_contact_fusion.py --paralytic-shoe-demo` |
| [scripts/test_ankle_foot_fusion.py](./scripts/test_ankle_foot_fusion.py) | 9 unit tests for CoP/ankle moment, 5 rocker phases, FSR fault fallback, foot-drop MTC, NaN guard, **lifted shoe tare, BWS/EVA/flat-landing, `qd=0` bilateral shift & heel-lift warning** | `uv run python -m unittest -v scripts/test_ankle_foot_fusion.py` |
| [scripts/gait_torque_profile_planner.py](./scripts/gait_torque_profile_planner.py) | `0–100%` continuous stance support + phase-burst torque planner (`45–130 kg`, 6 disorders × 5 terrains) + C++20/C99 LUT export | `uv run python scripts/gait_torque_profile_planner.py --demo` |
| [scripts/test_gait_torque_profile_planner.py](./scripts/test_gait_torque_profile_planner.py) | Unit tests for mass/terrain scaling, continuous support, biomechanical timing & live C++20/C99 LUT compile | `uv run python -m unittest -v scripts/test_gait_torque_profile_planner.py` |
| [scripts/balance_and_mpc.py](./scripts/balance_and_mpc.py) | 3D-LIPM, **VHIP / Flywheel-LIPM generalized ZMP & DCM** (`compute_generalized_zmp`), ICP capture step, receding-horizon ZMP-constrained MPC & anthropometric `zmp_bounds_from_foot()` | `uv run python scripts/balance_and_mpc.py --demo` |
| [scripts/ekf_and_state_space_control.py](./scripts/ekf_and_state_space_control.py) | **Joseph-form Extended Kalman Filter (EKF)** (gyro bias, nonlinear accel tilt, Mahalanobis gating) & discrete **DARE LQR** controllability / spectral-radius stability analyzer | `uv run python scripts/ekf_and_state_space_control.py --demo` |
| [scripts/test_ekf_and_state_space_control.py](./scripts/test_ekf_and_state_space_control.py) | 6 unit tests verifying EKF bias convergence, Joseph PSD covariance, Mahalanobis outlier rejection, DARE LQR stability & Riccati residual | `uv run python -m unittest -v scripts/test_ekf_and_state_space_control.py` |
| [scripts/clinical_fsm_turning_and_recovery_controller.py](./scripts/clinical_fsm_turning_and_recovery_controller.py) | Clinical Master FSM (`HW_ESTOP > THERAPIST > CRUTCH > BLE`), turning/pivot/backward, trip/slip/fall recovery, `6.5 Hz` clonus notch + sEMG `MDF` fatigue AAN, online ICP replan, treadmill/BWS adapter & zero-heap C99/C++20 export | `uv run python scripts/clinical_fsm_turning_and_recovery_controller.py --demo` |
| [scripts/test_clinical_fsm_turning_and_recovery.py](./scripts/test_clinical_fsm_turning_and_recovery.py) | 12 unit tests covering FSM guards, turning/backward, trip/slip/fall, `>= 12 dB` `6.5 Hz` notch, fatigue AAN, ICP/BWS & live `clang`/`clang++` `-Werror` compile | `uv run python -m unittest -v scripts/test_clinical_fsm_turning_and_recovery.py` |
| [scripts/aan_impedance_controller.py](./scripts/aan_impedance_controller.py) | Emken AAN impedance, admittance loop, sEMG proportional assist, SafetySupervisor | `uv run python scripts/aan_impedance_controller.py --demo` |
| [scripts/test_algorithms.py](./scripts/test_algorithms.py) | Unit test suite validating convergence, bounds, decay/growth, and safety limits | `uv run python -m unittest -v scripts/test_algorithms.py` |
| [scripts/gait_control_bridge.ts](./scripts/gait_control_bridge.ts) | Browser/GaitLab-compatible TypeScript bridge with mode routing and safety flags | `bun run scripts/gait_control_bridge.ts --test` |

Run these commands from `skills/gait-robotics-algorithms/` (or `cd skills/gait-robotics-algorithms/scripts`).

## 5. Hard Safety & Validation Checklist

Before finalizing any generated gait-robotics controller or algorithm, verify:

- [ ] **Torque & Slew-Rate Limits:** Hard peak torque clamp and `dτ/dt` rate limit enforced in SI units (`Nm`, `Nm/s`).
- [ ] **Dual ROM Protection:** Soft virtual spring-damper wall inside hard anatomical/mechanical ROM limits.
- [ ] **Watchdog & Safe Fallback:** Timeout `< 5–10 ms` (at 1 kHz) triggers safe viscous damping (complete SCI) or compliant release (incomplete paralysis/soft exo).
- [ ] **Overspeed & Spasticity Handling:** Velocity-dependent damping prevents runaway motion; sudden torque spikes trigger compliant release rather than rigid fighting.
- [ ] **Unit & Sign Verification:** Angles in `rad` inside controllers (convert `deg` only at UI boundary), ISB flexion-positive consistency, verified against `scripts/test_algorithms.py`.
- [ ] **Foot-Size ZMP Toe-Margin Scaling:** Never hardcode anterior CoM advance across foot sizes (`EU 35–46`). Scale by `foot_scale = foot_toe / 0.213` and `adv_scale` to maintain `≥ 15 mm · foot_scale` anterior toe margin (unscaled EU 41 `265 mm` foot overshoots the toe edge at `−0.2 mm`).
- [ ] **Empirical Torque-Sign Pulse, `mass_scale ≥ 0.65` & Stoop Compensation:** Verify MJCF actuator torque signs via a `+50 Nm` pulse before tuning gains; allow mass-proportional gain scaling down to `0.65` for bare/light patients (`75 kg` vs `102.2 kg` baseline); apply `stoop_back = 0.14 · max(0, pitch_des - 0.035)` for stooped gaits (Parkinson's/sarcopenia).
- [ ] **3-Tier Coronal Sway Physical Realism:** Never hide single-stance foot-ZMP limits (`~60–70 N` unassisted). Report separate protection tiers (`EXO` alone, `CrutchUI-2L ≤ 125 N`, `PEL-126` ceiling BWS catch) and deadzone-gate lateral Capture-Step & DOB trim to prevent nominal-gait fighting oscillations.
- [ ] **Real-World Clinical Field Compensations (`docs/15` Part 3):** Always model and test (1) Complete-SCI `0 Nm` rehabilitation with **therapist `PEL-125` handle spotting + `PEL-126` overhead BWS**, (2) **foot-drag + lateral circumduction** (`~76% → 12%` drag, `10.8 → 8.0 cm` arc), and (3) **waist/pelvic Trendelenburg & Duchenne lean** (`2°` pelvic obliquity `≈ 1 cm` lift; `11.7° → 6.6°` roll).
- [ ] **Regulatory Scope Note:** Clearly state that code is for research/simulation/prototyping and requires HIL testing and IEC 80601-2-78 conformity prior to human clinical use.

## 6. Ecosystem Co-Design

- For hardware/motor sizing, Blender 3D CAD, and URDF/MJCF generation that feeds directly into this skill, use [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md).
- For integrating with Antigravity's official **Blender**, **CAD and Simulation**, **Robotics Hardware Design**, **Robotics Simulation (MuJoCo)**, **Robotics Planning & Control**, and **Robotics Overview** plugins, read [PLUGIN-ECOSYSTEM-CODESIGN.md](../../docs/PLUGIN-ECOSYSTEM-CODESIGN.md).

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-active-control-software`

| Script / Test | Command |
| :--- | :--- |
| [scripts/active_controller_codegen.py](./scripts/active_controller_codegen.py) | `uv run python scripts/active_controller_codegen.py` |
| [scripts/active_leg_dynamics_ctc.py](./scripts/active_leg_dynamics_ctc.py) | `uv run python scripts/active_leg_dynamics_ctc.py` |
| [scripts/dob_and_eso_observer.py](./scripts/dob_and_eso_observer.py) | `uv run python scripts/dob_and_eso_observer.py` |
| [scripts/hybrid_leg_3dof_and_se3_dynamics.py](./scripts/hybrid_leg_3dof_and_se3_dynamics.py) | `uv run python scripts/hybrid_leg_3dof_and_se3_dynamics.py` |
| [scripts/hzd_bezier_phase_scheduler.py](./scripts/hzd_bezier_phase_scheduler.py) | `uv run python scripts/hzd_bezier_phase_scheduler.py` |
| [scripts/test_active_control.py](./scripts/test_active_control.py) | `uv run python -m unittest -v scripts/test_active_control.py` |
| [scripts/test_hybrid_leg_3dof_and_se3_dynamics.py](./scripts/test_hybrid_leg_3dof_and_se3_dynamics.py) | `uv run python -m unittest -v scripts/test_hybrid_leg_3dof_and_se3_dynamics.py` |

References: [merged-gait-robot-active-control-software-playbook.md](./references/merged-gait-robot-active-control-software-playbook.md) · [01-lagrangian-dynamics-ctc-and-transparency.md](./references/01-lagrangian-dynamics-ctc-and-transparency.md) · [02-disturbance-observer-and-adrc-eso.md](./references/02-disturbance-observer-and-adrc-eso.md) · [03-hzd-virtual-constraints-and-phase-scheduling.md](./references/03-hzd-virtual-constraints-and-phase-scheduling.md) · [04-qp-wbc-cbf-and-rt-codegen.md](./references/04-qp-wbc-cbf-and-rt-codegen.md)

### Consolidated from `gait-robot-user-personalization-hilo`

| Script / Test | Command |
| :--- | :--- |
| [scripts/hilo_personalization_engine.py](./scripts/hilo_personalization_engine.py) | `uv run python scripts/hilo_personalization_engine.py` |
| [scripts/test_hilo_personalization.py](./scripts/test_hilo_personalization.py) | `uv run python -m unittest -v scripts/test_hilo_personalization.py` |

References: [merged-gait-robot-user-personalization-hilo-playbook.md](./references/merged-gait-robot-user-personalization-hilo-playbook.md) · [01-hilo-bo-cmaes-and-rma-personalization.md](./references/01-hilo-bo-cmaes-and-rma-personalization.md)
