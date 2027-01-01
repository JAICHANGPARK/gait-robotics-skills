# Changelog

All notable changes to **Gait Robotics Full-Stack Suite** (`gait-robotics-skills`) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Fixed — SBOM Evidence Gate Requires Listed Components
- `CYBERSECURITY_524B_SBOM` in [`medical_cert_gap_auditor.py`](skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py) and `sbom_generated` in [`safety_standards_compliance_verifier.py`](skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py) accepted an SBOM that lists no component. Both now count CycloneDX `components` and SPDX packages.

### Added — Quantitative One-Stop Safety Standards Verifier, 20-Gate Medical Gap Auditor, `ISO 5363:2024`, `ISO 13482` / `ASTM F48` & `ISO 13849-1` STO (`docs/30`)
- **One-Stop Verifier ([`safety_standards_compliance_verifier.py`](skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py)):** Pure Python 3 stdlib 14-check quantitative compliance verifier supporting both `medical_raca` (`IEC 80601-2-78 AMD1:2024`, `ISO 5363:2024`, `IEC 60601-1/-1-2`, `ISO 13849-1:2023`, `ISO 13854`, `ISO 10993`, `IEC 62304`, `FDA 524B`) and `personal_care_iso13482` (`ISO 13482:2014`, `ASTM F48` `F3323/F3427/F3517/F3771`, `EU Machinery Reg (EU) 2023/1230`), with cuff pressure physics (`32 mmHg / 4.27 kPa`), hard-stop kinetic energy (`<= 2.5 J`), `--init-template`, `--spec`, `--project-dir` auto-hydration, and Markdown reports (`test_safety_standards_compliance_verifier.py`).
- **Upgraded Auditors & Planner:** Expanded [`medical_cert_gap_auditor.py`](skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py) from 16 → **20 gates** (`ISO5363_WALKING_RACA_TESTS`, `BIOMECH_CUFF_PINCH_ACOUSTIC`, `FUNC_SAFETY_ISO13849_STO`, `STRUCTURAL_ANTI3DP_PREHUMAN`); added `ISO 5363:2024`, `ISO 13849-1:2023`, `ISO 13854` and `--non-medical-wellness` (`ISO 13482` + `ASTM F48`) routing to [`regulatory_pathway_planner.py`](skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py); added `evaluate_iso5363_walking_raca_gate()`, `evaluate_human_interface_biomech_gate()`, and `--spec-json` / `--out` CLI to [`vv_fmea_checker.py`](skills/gait-robot-medical-certification/scripts/vv_fmea_checker.py).
- **Docs:** Added [`references/05-iso5363-iso13482-biomechanical-and-functional-safety.md`](skills/gait-robot-medical-certification/references/05-iso5363-iso13482-biomechanical-and-functional-safety.md) and [`docs/30-safety-standards-compliance-verification.md`](docs/30-safety-standards-compliance-verification.md), fixed stale skill counts in both `SKILL.md` files, and updated `docs/README.md` and `docs/SKILLS-SPECIFICATION.md`.

### Added — Multi-IMU 3D Spatial Frame, Sensor-to-Segment PCA Calibration, Whole-Body Skeleton/XCoM, ZARU & Optional Layer-1 VIO Fusion (`docs/29`)
- **Estimator ([`imu_spatial_pose_and_motion_estimator.py`](skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py)):** Pure Python 3 stdlib module implementing (1) static gravity + deterministic `N×N` Jacobi PCA (`R_sb`) and exact S2S transform (`q_wb = q_ws ⊗ conj(q_sb)`), (2) **Markley (2007) exact `4×4` `SO(3)` quaternion averaging** (order/antipodal invariant, mirrored in C99 `isf_markley_mean4`), (3) exact `SO(3)` parent→child kinematic chain + Cardan joint extractor, (4) 15-landmark world skeleton incl. **3D heel/toe MTC** & Winter (2009) anatomical foot CoM, (5) **Andrew's monotone-chain 2D convex-hull signed `mos_polygon_m`**, (6) 3-axis ZARU, tilted **world-frame `ω_W`**, & sampling-rate-invariant IEEE-952 Allan-variance drift, (7) **3 PCB hardware presets** (`EXO_7IMU_LOGICAL`, `EXO_15IMU_REDUNDANT` with strict **shank vs. foot** separation, `GAITLITE_1IMU_2ENC`) + **gimbal-safe `BMM350` tilt + world-North declination + motor-EMI gate**, (8) optional Layer-1 VIO bounded fusion, and (9) zero-heap ISO C99/C++20 firmware codegen (`20/20` unit tests PASS incl. live `clang`/`clang++ -Werror` parity).
- **Docs & Cross-Links:** Added [`references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md`](skills/gait-robotics-algorithms/references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md) and [`docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md`](docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md), cross-linked `gait-robot-vision-perception` Layer-1 VIO output, and updated `docs/README.md` (`docs/28` + `docs/29`) and GitHub Pages (`site/app.js`).

### Added — Design-Time Agentic Closed-Loop Debug Harness, 6 Edge-Case Synthesizers, 3-Stage `Sim → Bench 25% → Human` Gate & Rule 14 (`docs/28`)
- **Harness ([`agentic_closed_loop_debug_harness.py`](skills/gait-robot-master-orchestrator/scripts/agentic_closed_loop_debug_harness.py)):** Pure Python 3 stdlib closed-loop `Sim → Observe → Repair → Re-Sim` debug harness with 6 KO/EN zero-shot edge-case MJCF synthesizers (`door_threshold`, `wet_tile_slip`, `narrow_stair_turn`, `elevator_gap`, `low_chair_sts`, `lateral_shove_spasm`), IEC 80601-2-78 ceiling clamps (`T_skin ≤ 41°C`, `SVPWM ≤ 92%`), SHA-256 immutable run-time freeze bundles, sequential 3-stage protection gate (`SIM_ONLY → BENCH_25PCT → HUMAN_VERIFIED`), and zero-heap C99/C++20 codegen (`8/8` unit tests PASS incl. live `clang`/`clang++ -Werror` parity).
- **Docs & Governance:** Added [`docs/28-agentic-robotics-closed-loop-debug-and-sim-to-human-gate.md`](docs/28-agentic-robotics-closed-loop-debug-and-sim-to-human-gate.md), [`references/02-design-time-agentic-and-sim-to-human-gate.md`](skills/gait-robot-master-orchestrator/references/02-design-time-agentic-and-sim-to-human-gate.md), **Rule 14** in `rules/AGENTS.md` (Design-Time Agentic / Run-Time Deterministic boundary), and linked `docs/28` in GitHub Pages (`site/app.js`).

---

## [1.49.0] - 2026-12-27

### Added — Pelvic-Driven Gait Intent, Hip-Hiking Clearance Compensation & 15-IMU Distributed Joint Fusion (`docs/24`)
- **Controller ([`pelvic_and_multi_imu_gait_controller.py`](skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py)):** Pure Python 3 stdlib module implementing (1) trunk (`T8` backpack) vs. pelvis (`S1` sacrum) quaternion separation with `0.85×` single-IMU fallback, (2) pelvic-driven step intent trigger (`80 ms` dwell / `450 ms` refractory / `0.25×` anti-fight compliance release), (3) swing-phase hip-hiking (`6.5°–12°`), yaw (`10°–18°`), and thigh circumduction (`8°–15°`) clearance boost (`≤ 22 / 18 / 12 Nm`, slew `≤ 350 Nm/s`), (4) distributed segment-IMU encoder cross-check (`> 6°` for `≥ 50 ms` → IMU fallback & `0.40×` torque cap) plus world-frame gravity feedforward correcting pelvic-tilt error (`17.14` vs `8.95 Nm` at `15°` tilt), and (5) zero-heap C99/C++20 codegen (`8/8` unit tests PASS incl. live `clang`/`clang++ -Werror` parity).
- **Docs & Sync:** Added [`references/15-pelvic-driven-gait-and-multi-imu-fusion.md`](skills/gait-robotics-algorithms/references/15-pelvic-driven-gait-and-multi-imu-fusion.md) and [`docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md`](docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md); synced `v1.49.0` (`114` exec scripts, **`533 Py + 6 TS`**) across all 5 manifests, `docs/README.md`, `docs/SKILLS-SPECIFICATION.md`, `docs/18`, 4 READMEs, and the GitHub Pages showcase (`site/`).

---

## [1.48.0] - 2026-12-27

### Added — Per-Board Temperature Sensing, NTC Diagnostics, `TMP117`/`TMP1075` `ALERT` Interlocks & GitHub Pages Showcase (`docs/23`)
- **Thermal Telemetry Suite ([`board_temp_sensor_and_telemetry.py`](skills/gait-robot-thermal-stress-testing/scripts/board_temp_sensor_and_telemetry.py)):** Covers all **7 production PCBs + skin cuffs** (`JointRing-6L`, `PelvicHub-8L`, `Exo-BMS-Charger-4L`, `FootGRF-4L`, `CrutchUI-2L`, `GaitLite-4L`, `GaitLite-BMS-6S`), Beta-equation NTC conversion with `0.08–3.15 V` open/short diagnostics, `TMP117` (`0.0078125°C/LSB`) & `TMP1075` (`0.0625°C/LSB`) big-endian `ALERT` register encoding, single-fault `0.25` fail-safe cap, `IEC 60601-1` `41.0°C` skin / BMS `60°C` / multi-fault `STO_TRIP`, `8-byte CAN-FD` (`<BBBBBBH`) frame packing, and zero-heap C99/C++20 codegen (`8/8` unit tests PASS incl. live `clang`/`clang++ -Werror` parity).
- **Non-Breaking PCB Auditor Field:** Added informational `thermal_sensor_coverage` to [`pcb_passive_protection_auditor.py`](skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py) reporting present/recommended `NTC`/`TMP117`/`TMP1075` references without altering existing `passed` gates.
- **Documentation & GitHub Pages Showcase:** Added [`docs/23-per-board-temperature-sensing-and-thermal-telemetry.md`](docs/23-per-board-temperature-sensing-and-thermal-telemetry.md), bilingual interactive **GitHub Pages** showcase (`site/`, `scripts/build_pages.py`, `.github/workflows/pages.yml`) built with `google-gemini/demolab` `gemini-frontend-design` standards, hosting live robot GIFs, 7-board thermal inspector, 28-skill explorer, and all 3 standalone offline HTML demos. Synced all 5 manifests and 4 READMEs (`v1.48.0`, **`525 Py + 6 TS`**).

---

## [1.47.0] - 2026-12-27

### Added — 28th Skill `gait-robot-user-personalization-hilo`: Safe-Bounded HiLO (GP-BO / CMA-ES), Locked-Weight RMA & Multi-Session Weaning (`docs/22`)
- **Skill #28 ([`gait-robot-user-personalization-hilo`](skills/gait-robotics-algorithms/SKILL.md), Group A):** Pure Python 3 stdlib personalization suite covering **healthy daily walkers (`healthy_daily_walk`) + all 6 clinical disorders** (`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `cp_crouch`, `parkinsons_fog`, `geriatric_frailty`).
- **Engine ([`hilo_personalization_engine.py`](skills/gait-robotics-algorithms/scripts/hilo_personalization_engine.py)):** 3-minute baseline calibration, smooth asymmetric raised-cosine assist waveform, pure-stdlib **RBF-kernel Gaussian Process Bayesian Optimization** (Cholesky + LCB) and **Diagonal CMA-ES**, per-trial slew limits, immediate `SAFETY_ROLLBACK` on ROM/drag/spasm/`>41°C`/discomfort faults, **SHA-256-locked RMA context adapter** (tamper check raises `RuntimeError`; zero online neural-weight mutation), Perera (2006) MCID multi-session weaning (`complete_sci >= 60%` floor), and zero-heap **C99/C++20 `user_profile` export** (`10/10` unit tests PASS incl. live `clang`/`clang++ -Werror` parity; `-67.3%` cost reduction in 18-trial GP-BO demo).
- Added [`docs/22-user-personalization-hilo-bo-cmaes-and-rma.md`](docs/22-user-personalization-hilo-bo-cmaes-and-rma.md), cross-linked `gait-robot-rl-sim2real` & `gait-robot-ai-llm-integration`, fixed broken `./paper/*` links in `docs/README.md`, updated `.github/workflows/ci.yml` & `verify_all_skills_reliability.py` (`27 → 28`), and synchronized all 5 manifests (`pyproject.toml`, `plugin.json`, `.claude-plugin/*`, `.codex-plugin/plugin.json`), `docs/SKILLS-SPECIFICATION.md`, `docs/18`, and 4 READMEs (`112` exec scripts, **`517 Py + 6 TS`**).

---

## [1.46.0] - 2026-12-27

### Added & Fixed — Dynamics Audit, 3-DOF Hybrid GRF/Impact/`SE(3)`, VHIP-Flywheel, Joseph EKF & DARE LQR (`docs/21`)
- **Priority-1 Audited Fixes:**
  - [`active_leg_dynamics_ctc.py`](skills/gait-robotics-algorithms/scripts/active_leg_dynamics_ctc.py): Unified default REP-103 knee-flexion sign (`knee_flexion_positive=True`, $\theta_2=q_1-q_2$), added reflected rotor inertias ($N_i^2 J_{mi}$), stance foot Jacobian $J^T F_{\text{GRF}}$, and `step_rk4()`.
  - [`complete_sci_fullbody_sim.py`](skills/gait-robotics-algorithms/scripts/complete_sci_fullbody_sim.py): Tightened single-support coronal ZMP bounds from double-stance width to true single-foot width (`[side_y - foot_half_y, side_y + foot_half_y]`, `zmp_y_violations == 0`).
  - [`mujoco_gait_sim.py`](skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py): Fixed unreachable dead code after `return` for `asymmetric_weight_shift` metrics.
  - [`urdf_mjcf_exporter.py`](skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py): Replaced fixed `armature="0.02"` with mode-specific reflected rotor inertia (`0.0050` QDD / `0.0350` clinical SCI).
  - [`dob_and_eso_observer.py`](skills/gait-robotics-algorithms/scripts/dob_and_eso_observer.py): Added bilinear Tustin DOB (`step_tustin`) and RK4 3rd-order ESO (`step_rk4`).
  - [`actuator_sizing.py`](skills/gait-robot-design-blender/scripts/actuator_sizing.py): Added rotor acceleration torque (`J_m * N * |qdd_peak|`), `evaluate_regenerative_torque()`, and optional PMSM $d$-$q$ voltage ellipse.
- **Priority-2 New Pure-Stdlib Dynamics & Textbook Foundations (`@sarthakforges` + 4 Classics):**
  - Added [`hybrid_leg_3dof_and_se3_dynamics.py`](skills/gait-robotics-algorithms/scripts/hybrid_leg_3dof_and_se3_dynamics.py) (`SO(3)`/`SE(3)` PoE & Spatial Jacobian, 3-DOF REP-103 leg with skew-symmetric $\dot{M}-2C$ & RK4 energy conservation, 5-DOF HZD heel-strike inelastic impact map $\Delta_{\dot{q}}$, coupled 2-DOF zero-heap C++20/C99 codegen; `7/7` tests PASS incl. live `clang++`/`clang` `-Werror`).
  - Upgraded [`balance_and_mpc.py`](skills/gait-robotics-algorithms/scripts/balance_and_mpc.py) with VHIP & Flywheel-LIPM generalized ZMP / DCM (`compute_generalized_zmp`, `compute_vhip_omega`, `compute_vhip_dcm`).
  - Added [`ekf_and_state_space_control.py`](skills/gait-robotics-algorithms/scripts/ekf_and_state_space_control.py) (Joseph-form EKF with Mahalanobis gating + discrete controllability/DARE LQR/spectral-radius stability; `6/6` tests PASS).
- Added [`docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md`](docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md) crosswalk and updated `docs/README.md`, `docs/18`, and both `SKILL.md` files.

---

## [1.45.0] - 2026-12-27

### Changed — Standardized Python Execution on `uv` Across All 26 Skills, Rules, Docs & CI
- Added [`.python-version`](.python-version) (`3.12`) and [`pyproject.toml`](pyproject.toml) (`dependencies = []`, `[tool.uv] package = false`, optional extras `sim` / `cad` / `rf`) preserving zero external core dependencies for instant `uv run python` execution.
- Added **Rule 12 (`uv`-First Python Execution & Reproducible Environments)** to [`rules/AGENTS.md`](rules/AGENTS.md).
- Converted **192 `python3 ` CLI invocations → `uv run python `** across all 26 `skills/*/SKILL.md` files, 6 CLI-emitting scripts, [`docs/19`](docs/19-iec62304-software-configuration-management-and-lifecycle.md), and [`CONTRIBUTING.md`](CONTRIBUTING.md) (`0` leftover `python3 ` commands in `SKILL.md`).
- Upgraded [`.github/workflows/ci.yml`](.github/workflows/ci.yml) from `actions/setup-python@v5` to **`astral-sh/setup-uv@v5` (`python-version: "3.12"`)**, running all Python steps via `uv run python` and asserting `pyproject.toml` (`tomllib`) version parity, empty core `dependencies`, and `[tool.uv].package = false`.
- Synchronized all 4 plugin manifests, [`docs/SKILLS-SPECIFICATION.md`](docs/SKILLS-SPECIFICATION.md), and all 4 READMEs (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`) to **`v1.45.0`**.

---

## [1.44.0] - 2026-12-27

### Added — 26th Skill `gait-robot-iec62304-sw-lifecycle-cm`: Medical Device Software Configuration Management, SOUP, Traceability & CycloneDX 1.5 SBOM (`docs/19`)
- **Skill #26 ([`gait-robot-iec62304-sw-lifecycle-cm`](skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md), Group E):** Pure Python 3 stdlib skill implementing **IEC 62304:2006+AMD1:2015 (Clauses 5–9, full Clause 8 & 9 for Class A/B/C)**, **IEEE Std 828-2012 (SCMP, FCA/PCA)**, **ISO 13485:2016 (§4.2.4, §4.2.5, §7.3.9)**, **Korea MFDS STED/KGMP**, **US FDA June 2023 Final Guidance** (*Basic* vs *Enhanced* Documentation Level + **Section 524B SBOM**), and **EU MDR 2017/745 (Annex II / MDCG 2019-11 Rule 11)**.
- **10-File Dossier Generator ([`iec62304_sw_cm_generator.py`](skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py)):** Outputs `01_SCMP_*.md`, `02_CI_Baseline_Register.csv` (with optional live `--repo-dir` Git/SHA-256 scan), `03_SOUP_Inventory_and_Risk_Eval.csv` & `.md`, `04_Change_Control_Request_and_Log.md`, `05_Problem_Resolution_and_Unresolved_Anomalies.md`, `06_Bidirectional_Traceability_Matrix.csv`, `07_Build_Reproducibility_and_Release_Record.md`, `08_Software_Lifecycle_Submission_Checklist.md`, `09_SBOM_CycloneDX.json` (`CycloneDX 1.5`), and `sw_cm_dossier_manifest.json`.
- **12-Gate Compliance Auditor ([`iec62304_cm_compliance_auditor.py`](skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py)):** Deterministically checks SCMP completeness, SHA-256 integrity, SOUP exact-version pinning, anomaly/risk evaluation, CR/CCB records, Clause 9.6 trend analysis, unresolved `CRITICAL`/`HIGH` anomaly blocking, zero-orphan bidirectional traceability, build reproducibility, CycloneDX 1.5 SBOM parity, Class C Layer-0/Layer-2 segregation, and manifest/Git custodial hygiene (`10/10` unit tests PASS).
- Added [`docs/19-iec62304-software-configuration-management-and-lifecycle.md`](docs/19-iec62304-software-configuration-management-and-lifecycle.md), cross-linked `gait-robot-medical-certification`, updated `.github/workflows/ci.yml` (`25 → 26`), and synchronized all 4 manifests, `docs/SKILLS-SPECIFICATION.md`, `docs/18`, `docs/README.md`, and 4 READMEs (`102` exec scripts, **`470 Py + 6 TS`**).

---

## [1.43.0] - 2026-12-27

### Added — BLE/Wi-Fi Radio-Certification Hardware, `SAR`/`MPE`, Open-Source EM Sim Exporter & 5-Domain 25-Skill Catalog (`docs/16`)
- **Skill #25 (`gait-robot-emc-kc-certification`):** Added `evaluate_modular_approval()` (`FCC 15.203` `RP-SMA` vs `sma_standard`, antenna type/gain ceiling, co-located TX & active-radio host PWM), `evaluate_wearable_sar_mpe()` (FCC KDB 447498, EU EN 62479, KC RRA, BLE vs Wi-Fi `+20 dBm` backoff & simultaneous TX summation), `audit_pcb_rf_certification()` (keepout trace intrusion, `2.45/5.8 GHz` `λ_g/20` via fence, `90°` RF bends, LPF/test port/shield check), `--rf-cert --max-freq-ghz`, and `references/02` (`11/11` tests PASS).
- **Skill #16 (`gait-robot-wireless-ble-mobile-control`):** Added [`rf_opensource_em_sim_exporter.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py) (7-tool open-source catalog: `openEMS`/`CSXCAD`, `gerber2ems`, `AWS Palace`, `scikit-rf`, `Ngspice RF`, `Elmer FEM`, `ParaView`/`Fairbeam`; 6-file executable solver deck exporter), `references/04`, `B7_RF_CERT_TEST` KiCad schematic/BOM block (`FL_RF`, `J_SWF`, `R_RF_JMP`, `J_DTM`, `SH_RF`, `±10 ppm` XTAL, `RP-SMA`), and SAR/modular CLI flags (`14/14` tests PASS).
- **Skill #6 (`gait-robot-pcb-hardware-design`):** Added `audit_board_rf_cert_hardware()` metadata check inside `pcb_14point_preorder_auditor.py` (preserving the 20-gate contract, `72/72` tests PASS).
- Added [`docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md`](docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) and **grouped/sorted all 25 skills into 5 canonical engineering domains (A–E)** in [`docs/SKILLS-SPECIFICATION.md`](docs/SKILLS-SPECIFICATION.md) and all 4 READMEs while keeping flat `skills/<id>/` paths intact (`99` exec scripts, **`452 Py + 6 TS`**).

---

## [1.42.0] - 2026-12-27

### Added — Clinical Master FSM, Turning/Backward, Trip/Slip/Fall Recovery, Clonus Notch, Anthropometry Propagation & 25-Skill Spec Sync (`docs/14`)
- Added [`clinical_fsm_turning_and_recovery_controller.py`](skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py), [`references/14-clinical-fsm-turning-recovery-and-clonus.md`](skills/gait-robotics-algorithms/references/14-clinical-fsm-turning-recovery-and-clonus.md), and [`docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md`](docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md):
  - **Clinical Master FSM** (15 states, `HW_ESTOP > THERAPIST_PENDANT > CRUTCH_UI > BLE_APP`, uncalibrated STS block, no direct locomotion→`SEATED`/`OFF`, double-stance/low-speed mode switches).
  - **Curved/Pivot Turning & Backward Stepping** (outer > inner stride + centripetal ZMP shift, pivot yaw clamped `<= 20°`, backward stride `<= 0.30 m` & extra DF clearance).
  - **Trip/Slip/Fall Recovery** extending existing foot-drag prevention ([`swing_clearance_and_sts_controller.py`](skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py)): `FALL_MITIGATION` viscous squat-arrest > `SLIP_BRAKE` > Eng et al. (1994) `TRIP_ELEVATING` (`< 0.45`) / `TRIP_LOWERING` (`>= 0.45`).
  - **`6.5 Hz` RBJ Biquad Clonus Notch (`Q=2.0, fs=200 Hz`, `>= 12 dB` attenuation)** + RMS damping & **sEMG `MDF` fatigue-adaptive AAN (`1.0 → 1.35×`)**.
  - **Online ICP Footstep Replanner** (C2 quintic spline clamped to anthropometric reach) + **Treadmill/Overground & BWS Adapter** (`stance_scale ∈ [0.40, 1.00]`).
  - **Zero-heap ISO C99 (`.h`) / C++20 (`.hpp`) header export** verified live with `-Wall -Wextra -Werror`.
- Propagated explicit patient anthropometry (`thigh_len`, `shank_len`, `foot_len`, `foot_width`, `ankle_height`, `pelvis_width`, `mass`) across [`balance_and_mpc.py`](skills/gait-robotics-algorithms/scripts/balance_and_mpc.py) (`zmp_bounds_from_foot`), [`active_leg_dynamics_ctc.py`](skills/gait-robotics-algorithms/scripts/active_leg_dynamics_ctc.py) (`PlanarLeg2DOF.from_anthropometry`), [`active_controller_codegen.py`](skills/gait-robotics-algorithms/scripts/active_controller_codegen.py) (`scale_spec_for_anthropometry`), and [`ros2_package_generator.py`](skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py) (`anthropometry:` block in `config/controllers.yaml`).
- Added [`test_clinical_fsm_turning_and_recovery.py`](skills/gait-robotics-algorithms/scripts/test_clinical_fsm_turning_and_recovery.py) (`12/12` PASS) plus anthropometry tests in `test_algorithms.py`, `test_active_control.py`, and `test_ros2_integration.py` (Skill #1 `70/70`, Skill #2 `8/8`, Skill #3 `3/3`, total **`436 Py + 6 TS`** across **`25` skills / `98` exec scripts**).
- Synced [`docs/SKILLS-SPECIFICATION.md`](docs/SKILLS-SPECIFICATION.md) to all **25 skills**, updated all plugin/marketplace manifests to **`1.42.0` (`25-skill`)**, and updated all 4 READMEs (`436 Py + 6 TS` badge & `docs/14`).

---

## [1.41.0] - 2026-12-27

### Added — Real-Time Gait Odometry, Walking Speed, Stride Length, Cadence & `10MWT`/`6MWT` Estimator (`docs/13`)
- Added [`gait_odometry_and_spatiotemporal_estimator.py`](skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py), [`references/13-gait-odometry-speed-stride-and-cadence-estimation.md`](skills/gait-robotics-algorithms/references/13-gait-odometry-speed-stride-and-cadence-estimation.md), and [`docs/13-gait-odometry-distance-speed-and-cadence.md`](docs/13-gait-odometry-distance-speed-and-cadence.md):
  - Fuses **Stance-Foot 2-link FK odometry** (`0.72` weight, drift-free for 6–12 DOF) with **Foot-IMU ZUPT linear-velocity detrending** (`0.28` weight, cancels constant accelerometer bias for `< 3 kg` wearables) and automatic `FK_ONLY`/`ZUPT_ONLY` dropout fallbacks.
  - Includes false-step rejection (`dt < 0.25 s` or `dx < 0.08 m`), FK/ZUPT divergence alerts (`> 0.20 m`), `NaN`/`Inf` fault guard, Robinson step-length symmetry (`SI %`), automated flying-start **`10MWT`** (`2.0 → 12.0 m`), **`6MWT`**, and **zero-heap ISO C99 (`.h`) / C++20 (`.hpp`) header codegen**.
- Added [`test_gait_odometry.py`](skills/gait-robotics-algorithms/scripts/test_gait_odometry.py) (`10/10` PASS incl. live `clang -std=c99 -Wall -Wextra -Werror` and `clang++ -std=c++20 -Wall -Wextra -Werror`).

---

## [1.40.0] - 2026-12-27

### Added — Motor Angle Encoder Selector, 8-Rule Magnetic/EMI Linter, C99 Dual-Encoder Slip Guard & BOM Catalog (`docs/12`)
- Added [`motor_angle_encoder_designer.py`](skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py) & canonical research doc [`docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md`](docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md):
  - 12-encoder catalog covering On-Axis ICs (`AS5600`, `AS5047P`, `AS5048A`, `MT6835` TMR 21-bit, `MA732`, `TLE5012B` iGMR `AEC-Q100`), industrial housed modules (`RLS_RM08`, `RLS_RM22`, `RLS_RM44` — clarifying `RM44` vs `RJ45`), and hollow-shaft off-axis rings (`RLS_AKSIM2`, `IC_HAUS_ICMU`, inductive `CELERA_INCODER`).
  - **8 hard engineering lint rules:** `AS5600_OR_I2C_IN_FOC`, `ON_AXIS_IN_HOLLOW_SHAFT`, `AXIAL_MAGNET_INVALID`, `FERROMAGNETIC_HOLDER_DISTORTION`, `AIRGAP_OUT_OF_SPEC`, `ECCENTRICITY_EXCEEDED`, `SINGLE_ENDED_OFFBOARD_CABLE`, `STRAY_FIELD_UNSHIELDED`.
  - Exports 4 files incl. strict zero-heap ISO C99 `gait_dual_encoder_guard.h` (zero-homing startup alignment from absolute output shaft, multi-turn wrap tracking, gear-slip & ROM fault latches).
- Expanded [`parts_search_and_bom_exporter.py`](skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py) with 7 optional-alt encoder entries (`EL-ENC-02`..`EL-ENC-08`) searchable with live distributor URLs without inflating default BOM quantities.
- Added [`test_motor_angle_encoder_designer.py`](skills/gait-robot-electronics-firmware/scripts/test_motor_angle_encoder_designer.py) (`10/10` PASS incl. live `-std=c99 -Wall -Wextra -Werror`) and `test_new_magnetic_offaxis_inductive_encoders_searchable` (`Skill #5: 32/32`, `Skill #15: 14/14` PASS).

---

## [1.39.0] - 2026-12-26

### Added — Declarative Subsystem Cutaway Explainer, Visual QA Contact Sheet & Verbatim Quote Verifier (`docs/11`, `boraiks/illustrate` Patterns)
- Integrated three core architectural patterns from [`boraiks/illustrate`](https://github.com/boraiks/illustrate) (MIT) into Skill #19 ([`gait-robot-3d-engineering-builds`](skills/gait-robot-interactive-simulator/SKILL.md)):
  - Added [`subsystem_cutaway_explainer.py`](skills/gait-robot-interactive-simulator/scripts/subsystem_cutaway_explainer.py): schema-first declarative `subject.json` validator (`validate_subject()` blocking floating parts, support cycles, readability overflows, and `UNSOURCED_CLAIM` items) + fixed zero-CDN offline WebGL 1.0 cutaway runtime for **6 built-in gait-robot subsystems** (`qdd_actuator`, `sto_safety_brake`, `battery_bms_pack`, `foot_grf_sensor`, `bowden_hip_drive`, `crossed_roller_bearing`) with cutaway slider, 4–6 step story playback, interactive control slider, non-overlapping 2D callout pills, and deterministic `?cutaway=&step=&control=` QA query hooks.
  - Added [`explainer_qa_and_quote_verifier.py`](skills/gait-robot-interactive-simulator/scripts/explainer_qa_and_quote_verifier.py): verbatim quote verification gate (`VERIFIED_LOCAL`/`VERIFIED_WEB`/`QUOTE_MISMATCH`/`SOURCE_NOT_FOUND`), static offline-HTML + `node --check` audit, and 4-state headless Chrome/Edge visual QA contact sheet generator.
  - Added [`test_cutaway_explainer_and_qa.py`](skills/gait-robot-interactive-simulator/scripts/test_cutaway_explainer_and_qa.py) (`10/10` PASS; Skill #19 `22/22` PASS total, `100%` verbatim local quote match across all 6 subsystems + `node --check` clean).
- Added [`docs/11-interactive-cutaway-explainers-and-visual-qa.md`](docs/11-interactive-cutaway-explainers-and-visual-qa.md) and companion-skill entry in [`docs/PLUGIN-ECOSYSTEM-CODESIGN.md`](docs/PLUGIN-ECOSYSTEM-CODESIGN.md).

---

## [1.38.0] - 2026-12-26

### Added — 2-Tier Joint-to-Central Sensor Bus Architect, Per-Protocol Distance/I2C-pF Linter & Real ROS 2 Codec Hooks (`docs/10`)
- Added [`joint_central_bus_architect.py`](skills/gait-robot-electronics-firmware/scripts/joint_central_bus_architect.py) & canonical spec [`docs/10-joint-to-central-sensor-bus-architecture.md`](docs/10-joint-to-central-sensor-bus-architecture.md):
  - First-class physical distance & capacitance limits: **`I2C <= 0.10 m (<= 400 pF)`**, **`SPI <= 0.12 m`**, **`UART TTL <= 0.30 m (>= 1 Mbps) / 0.50 m (<= 115.2 kbps)`**, **`Analog Raw <= 0.15 m`**, **`RS-422/BiSS-C <= 10 m`**, **`CAN-FD <= 10 m`**, **`EtherCAT <= 100 m/hop`**, and **`BLE/Wi-Fi` forbidden in 1 kHz loops**.
  - **7-rule topology linter** (`PROTOCOL_DISTANCE_EXCEEDED`, `SINGLE_ENDED_CROSSING_MOVING_JOINT`, `BUS_UTILIZATION_OVER_50PCT`, `MISSING_TERMINATION`, `RF_IN_REALTIME_LOOP`, `WATCHDOG_TOO_SLOW`, `ID_COLLISION`).
  - Physics-verified profile sizing: `lightweight_hip_2dof` (`CAN-FD`, `20 B` FootGRF, **`46.39%`**), `incomplete_qdd_6dof` (**`EtherCAT`, `5.44%`** — honest upgrade after Dual CAN-FD hit **`54.06% > 50%`**), `complete_sci_12dof` (**`EtherCAT`, `9.97%`**).
  - Exports 5 synchronized files incl. zero-heap ISO C99 `gait_joint_bus_protocol.h` (16B Cmd / 24B Joint FB / 20B FootGRF codecs, central aggregator freshness/seq-gap tracker, and SCI `SAFE_HOLD` vs `COMPLIANT_RELEASE` local watchdog).
- Replaced empty `// Hook:` stubs in [`ros2_package_generator.py`](skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py) (`read()`/`write()`) with real zero-heap C++20 `crc16_ccitt()`, `pack_joint_cmd_frame()` (`16 B`), `unpack_joint_fb_frame()` (`24 B`), sequence-gap counter, and stale-feedback fallback.
- Added [`test_joint_central_bus.py`](skills/gait-robot-electronics-firmware/scripts/test_joint_central_bus.py) (`11/11` PASS incl. live `-std=c99 -Wall -Wextra -Werror`; Skill #5 `22/22` + Skill #3 `2/2` PASS).

---

## [1.37.0] - 2026-12-26

### Fixed — BLE / ESP32 / Zephyr Audit Bugs & Public Standards Integration (`docs/09`)
- **Fixed 7 real audit bugs** across [`esp32_nrf_firmware_generator.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/esp32_nrf_firmware_generator.py), [`wireless_ble_circuit_and_app_designer.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py), and [`wearable_ble_spec_generator.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py):
  1. `GAIT_MODE_SAFE_HOLD` mid-walk lockout in `gait_fw_apply_cmd` & `gait_ble_apply_frame` — now allowed immediately regardless of `is_standing`.
  2. ESP-IDF NimBLE `on_ctrl_access` shared callback overwriting mode with assist bytes — split into `on_mode_access` (`7a400002`) & `on_assist_access` (`7a400003`).
  3. ESP-IDF NimBLE raw `ctxt->om->om_data[0]` without mbuf chain/length check — replaced with `OS_MBUF_PKTLEN` + `os_mbuf_copydata`.
  4. ESP-IDF v5.x `esp_task_wdt_reset()` missing `esp_task_wdt_add(NULL)`.
  5. Zephyr `prj.conf` non-standard `CONFIG_MCUBOOT_IMG_MANAGER=y` — replaced with `CONFIG_MCUBOOT_BOOTUTIL_LIB=y`.
  6. Hardcoded `is_standing=1U, estop=0U` in Zephyr & NimBLE GATT callbacks — replaced with `volatile g_mcu_is_standing`/`g_mcu_estop` + setter hooks.
  7. 48-bit Zephyr `BT_UUID_128_ENCODE` hex literal missing `ULL` suffix for 32-bit MCU targets + explicit `0xFFFF` test-only Company ID shipping warning.
- **Integrated public Bluetooth SIG & industry-standard BLE UUIDs (`41 → 56` validated UUIDs):**
  - GATT Robust Caching `0x2B29`/`0x2B2A`, BAS `0x2BED`, **CTS `0x1805`**, **UDS `0x181C` (`0x2A8E`/`0x2A98`)**, **PAMS `0x183E` (`0x2B40`)**, **MCUmgr SMP (`8D53DC1D-...` / `DA2E7828-...`)**, and optional **Nordic UART Service (`6E400001-...`)**.
- Added regression tests (`18/18` Skill #20 + `6/6` Skill #16 PASS, live `clang -std=c99 -Wall -Wextra -Werror` check).

---

## [1.36.0] - 2026-12-26

### Added — Wearable Gait-Robot BLE GATT Specification, UUID Registry & Multi-Platform Codegen (`docs/09`)
- Added [`wearable_ble_spec_generator.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/wearable_ble_spec_generator.py) & canonical spec [`docs/09-wearable-gait-robot-ble-gatt-specification.md`](docs/09-wearable-gait-robot-ble-gatt-specification.md):
  - **`41` validated UUIDs** (`5` standard SIG services + `5` custom vendor services / `15` characteristics under `7a40xxxx-5b1e-4c9a-9f10-000000000001`), 100% backward-compatible superset of Skill #16 & Skill #20.
  - Extends baseline with **Bilateral Kinematics (20 Hz)**, **Thermal/Power Status**, **Patient Anthropometry**, **Sensor Calibration**, **ROM Safety Limits**, **Clinical Session Summary**, **Log Record Pull**, `31 / 31 B` Legacy Advertising spec, and `12`-bit safety fault bitmask.
  - Generates 6 synchronized files: `wearable_ble_gatt_spec.md`, `wearable_ble_gatt_spec.json`, `gait_ble_uuids.h` (Zephyr `BT_UUID_128_ENCODE` + NimBLE `BLE_UUID128_DECLARE`), `gait_ble_uuids.dart`, `GaitBleUuids.swift`, and `GaitBleUuids.kt`.
- Added [`test_wearable_ble_spec.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/test_wearable_ble_spec.py) (`8/8` PASS incl. strict `-std=c99 -Wall -Wextra -Werror` compile & runtime check; `18/18` total inside Skill #20).
- Updated Skill #16/#20 cross-links, all manifests, 4 READMEs, `docs/README.md`, and `docs/SKILLS-SPECIFICATION.md` to `v1.36.0`.

---

## [1.35.0] - 2026-12-26

### Added — 20th Skill: `gait-robot-esp32-nrf-firmware` (Nordic nRF Zephyr/NCS & ESP32 ESP-IDF/NimBLE Firmware + Flutter BLE SDK)
- Created standalone, zero-dependency 20th skill [`skills/gait-robot-esp32-nrf-firmware/`](skills/gait-robot-wireless-ble-mobile-control/SKILL.md) pairing with Skill #16 (`gait-robot-wireless-ble-mobile-control`):
  - [`esp32_nrf_firmware_generator.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/esp32_nrf_firmware_generator.py): 6 targets (`nrf54l15`, `nrf5340`, `nrf52840` Zephyr/NCS + MCUboot A/B; `esp32_c5`, `esp32_c6`, `esp32_s3` ESP-IDF v5.x + FreeRTOS + NimBLE), dual-bank OTA flash/RAM/BLE supervision/MTU budget validator, exact Skill #16 128-bit UUID & `0xA5 0x5A` + `CRC-16-CCITT` wire parity, strict zero-heap ISO C99 header (`common/gait_ble_protocol.h`), Flutter `flutter_blue_plus` client (`mobile/gait_ble_client.dart`), custom service injection, and `FIRMWARE_BUILD_AND_FLASH.md`.
  - [`test_esp32_nrf_firmware.py`](skills/gait-robot-wireless-ble-mobile-control/scripts/test_esp32_nrf_firmware.py): `10/10` unit tests passing including **live `-std=c99 -Wall -Wextra -Werror` compilation & execution** of `CRC-16-CCITT` (`0x29B1`), 8B/20B binary codecs, `[0..100]` clamping, standing-only lock, E-Stop override, OTA safety gate, and SCI `SAFE_HOLD` vs lightweight compliant ramp-down.
  - References: [`01-nrf-connect-sdk-zephyr-architecture.md`](skills/gait-robot-wireless-ble-mobile-control/references/01-nrf-connect-sdk-zephyr-architecture.md), [`02-esp-idf-freertos-nimble-architecture.md`](skills/gait-robot-wireless-ble-mobile-control/references/02-esp-idf-freertos-nimble-architecture.md), [`03-ble-gatt-binary-codec-ota-and-mobile-sdk.md`](skills/gait-robot-wireless-ble-mobile-control/references/03-ble-gatt-binary-codec-ota-and-mobile-sdk.md).
- Updated `.github/workflows/ci.yml` (`19` → `20` skills), all plugin/marketplace manifests, 4 READMEs, `docs/README.md`, and `docs/SKILLS-SPECIFICATION.md` to `v1.35.0`.

---

## [1.34.0] - 2026-12-26

### Added — 19th Skill: `gait-robot-3d-engineering-builds` (`@meta_pavy` 13-Panel Full-System 3D Digital-Twin Studio)
- Created standalone, zero-CDN 19th skill [`skills/gait-robot-3d-engineering-builds/`](skills/gait-robot-interactive-simulator/SKILL.md) reproducing the complete `@meta_pavy` (*"Designing an Entire LNG Carrier with Claude 3D Builds"*) 13-panel engineering digital-twin workflow for gait exoskeletons:
  - [`engineering_twin_models.py`](skills/gait-robot-interactive-simulator/scripts/engineering_twin_models.py): 3 profiles (`complete_sci_12dof`, `incomplete_qdd_6dof`, `lightweight_hip_2dof`), **`36` distinct watertight manifold parts** across `structure` (`14`), `outfitting` (`3`), `interior` (`14` — battery core, copper busbar, 8L FOC PCB, eGaN heatsink, dual STO relay, Jetson/MCU bay, dissected QDD stator/windings/rotor/planetary/THK RB bearing/encoder, 3-zone GRF load cells), and `cuff` (`5`), coupled 12-panel analytical twin solver, and pure-stdlib `.3MF`/`.STL`/`.STEP`/`.GLB`/`.OBJ`/`.MTL`/`.CSV`/`.MD` exporters.
  - [`ga_drawing_sheets_svg.py`](skills/gait-robot-interactive-simulator/scripts/ga_drawing_sheets_svg.py): Two crisp **black-on-white** multi-sheet vector CAD plates (`GA-01` Profile & Centerline Cutaway Section, `GA-02` Pelvis Plan, Concentric QDD Section & 3-Zone Footplate GRF Plan) with `CONCEPT — NOT FOR CONSTRUCTION` banners.
  - [`generate_3d_engineering_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/generate_3d_engineering_builds_studio.py): Offline **WebGL 1.0 PBR** 12-mode studio (`1. Structure`, `2. Cutaway` w/ `보기`/`측정`/`변경`/`초기화` & Circle-Lasso, `3. 2D GA`, `4. Gait Lab`, `5. Stability 6/6`, `6. Modal` real-time vertex deformation, `7. X-Ray Energy`, `8. Thermal 2D` w/ **20× Enlarged Wall-Stack Inset**, `9. QDD/Sole`, `10. Envelope`, `11. Comp FEA` w/ **`안전율 ≈ X.X`** & **`이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다`**, `12. Press/Bend`) + pure-JS `Build it ▾` downloads & 12-file CLI bundle.
  - [`test_3d_engineering_builds.py`](skills/gait-robot-interactive-simulator/scripts/test_3d_engineering_builds.py): `12/12` unit tests passing (`py_compile` + `node --check` `JS SYNTAX OK` + `EXTERNAL_HTTP_REFS=0`).
  - [`01-meta-pavy-13-panel-digital-twin-architecture.md`](skills/gait-robot-interactive-simulator/references/01-meta-pavy-13-panel-digital-twin-architecture.md).
- Updated `.github/workflows/ci.yml` (`18` → `19` skills), all plugin/marketplace manifests, 4 READMEs, `docs/README.md`, and `docs/SKILLS-SPECIFICATION.md` to `v1.34.0`.

---

## [1.33.0] - 2026-12-26

### Added & Upgraded — Identical Claude 3D Builds Experience (`Design It · Try It · Build It`)
- **Offline Hardware-Accelerated WebGL 1.0 PBR 3D Engine** in [`exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py) (zero external CDNs, automatic Canvas 2D fallback):
  - Real 32-bit Z-buffer (`gl.DEPTH_TEST`), PBR directional/fill/specular shaders, distinct metallic vs matte finishes, **GPU per-pixel X/Y/Z section-plane clipping** (`gl_FrontFacing` amber interior shading), and live 3D Stress/Thermal heatmap coloring.
  - Transparent 2D HUD overlay for crisp labels, explode guide lines, 3D measurement arrows, numbered Change pins, and **glowing freehand Circle-Lasso Change selections**.
  - **Per-Part Numeric Editor** (`W / H / D mm`, `Off X / Y / Z mm`, `Color`, `Show/Hide`, `Solo`, `Reset Part`).
  - **In-Browser `.STL` / `.OBJ` / `.JSON` File Import & Drag-and-Drop** + upgraded **Try it** (`Walk` / `Stair` / `STS` / `Joint Hinge Test`, manual `Hip°`/`Knee°`/`Ankle°`, `0–1500 N` load bending test, `Apply Push +120 N`, `E-Stop / Hardware STO`).
  - **Full Pure-JS 1-Click In-Browser Exports:** **`.3MF`** (ZIP-store + CRC32 + multi-color XML), **binary `.STL`**, **`ISO-10303-21 .STEP`**, **binary glTF 2.0 `.GLB`**, **`.OBJ`**, template `.SVG`, `BOM .CSV`, `change_requests.json`.
- **Importers, Custom Composer & Binary `.GLB` Exporter** in [`cad_3d_builds_engine.py`](skills/gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py):
  - Added `export_glb()` (`b"glTF"` v2, PBR materials, mm → m), `import_stl()` (binary + ASCII), `import_obj()`, `import_3mf()`, `build_custom_assembly_from_spec()`, `build_assembly_from_imported_file()`, and `--import-file` CLI flag.
  - Studio export bundle upgraded to **13 synchronized files** (incl. `assembly.glb`).
- Expanded [`test_cad_3d_builds_engine.py`](skills/gait-robot-interactive-simulator/scripts/test_cad_3d_builds_engine.py) (`13` tests) and [`test_exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/test_exoskeleton_3d_builds_studio.py) (`8` tests incl. `.3MF` re-import round-trip).
- Synchronized manifests, 4 READMEs (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`), `docs/README.md`, and `docs/SKILLS-SPECIFICATION.md` to `v1.33.0`.

---

## [1.32.0] - 2026-12-26

### Added
- **X.com PCB Tips · Gemini AI-EDA · PrimePCB · 2026 GitHub Ecosystem (`docs/08`)**:
  - Added [`docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md`](docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) synthesizing 15 live X.com 2026 technical posts, PrimePCB (`arxiv.org/abs/2612.31262`: `17.2%` 4-pillar pass, `44.1%` DRC-clean physical failures, `74.7%` false success / tampering), Gemini Neon/Carbon/Helium real-world post-mortems (`FFC/FPC` contact-side reversal, `0.4 mm` QFN escape bottleneck, `0.0%` Gerber plane void), `@RaymingTech` high-current/DFM rules, `@dennishuang85` 8 golden routing rules, and verified GitHub MCP servers/skills (`hminhphi/kicad-pcb-workflow`, `1999AZZAR/pcb-skill`, `dennishuang85/PCB-skills`, `aklofas/kicad-happy`, `oaslananka/kicad-mcp-pro`, `Seeed-Studio/kicad-mcp-server`, `mixelpixx/Konnect`, `atopile`, `tscircuit`, `OpenPE`, `Kelvin`).
- **PrimePCB 20-Gate Auditor Extension (`--primepcb` / `--mode 20gate`)** in [`pcb_14point_preorder_auditor.py`](skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py) (100% backward-compatible with `14gate`):
  - **Gate 15:** Plane Copper & Zone Fill check (catches empty `0.0%` Gerber internal planes).
  - **Gate 16:** Connector Mating & FFC/FPC Contact-Side check (`top` vs `bottom` reversal).
  - **Gate 17:** Craft Routing Quality (unintended non-VIPPO signal/foreign via-in-pad, `90°` sharp bends, THT-to-SMT rework spacing).
  - **Gate 18:** Fine-Pitch QFN/LQFP active-pin escape completion.
  - **Gate 19:** Protected Geometry **Anti-Cheat Diff** (locks board outline, `mopp_slot`, `rf_keepout`, and footprint pad sizes).
  - **Gate 20:** **Gemini Multimodal Datasheet & Layout Review Prompt Pack** export (`gemini_pcb_review_prompt_pack.md`).
  - Computes **PrimePCB 4-Pillar Scorecard** (`Builds`, `Works`, `Fits`, `Craft`).
- Added [`test_pcb_primepcb_20gate_auditor.py`](skills/gait-robot-pcb-hardware-design/scripts/test_pcb_primepcb_20gate_auditor.py) (8 unit tests including G15–G19 fault-injection & Gemini prompt pack export).

### Changed
- Added `recommended_ai_pcb_ecosystem` (Gemini multimodal review, KiCad MCP servers, GitHub skills, Hardware-as-Code, PrimePCB pillars) to [`ai_pcb_artwork_planner.py`](skills/gait-robot-pcb-hardware-design/scripts/ai_pcb_artwork_planner.py).
- Synchronized `references/04-pcb-thermal-and-ai-artwork-pipeline.md`, `SKILL.md`, `docs/README.md`, `docs/SKILLS-SPECIFICATION.md`, all 4 manifests, and all 4 READMEs (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`) to `v1.32.0`.

---

## [1.31.0] - 2026-12-26

### Added
- **Full Claude 3D Builds Parity (`Design It · Try It · Build It`) in Skill #10 (`gait-robot-interactive-simulator`)**:
  - Added [`references/03-claude-3d-builds-cad-try-build-workflow.md`](skills/gait-robot-interactive-simulator/references/03-claude-3d-builds-cad-try-build-workflow.md) documenting the complete feature parity matrix.
  - Added [`scripts/cad_3d_builds_engine.py`](skills/gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py) (Python 3 stdlib only): watertight closed-manifold solid mesh primitives (`non_manifold_edges == 0`, strictly positive signed volume across all 3 profiles), numeric millimeter spec overrides (`pelvis_width_mm`, `thigh_tube_od_mm`, `wall_thickness_mm`, `hollow_bore_id_mm`), and **real 9-file fabrication exporter**:
    - Binary **`.STL`** (`84 + 50 × N` bytes)
    - Multi-color **`.3MF`** (Core Spec ZIP + XML, `unit="millimeter"`)
    - **`ISO-10303-21 .STEP`** (AP214 faceted B-Rep closed shells)
    - Wavefront **`.OBJ` + `.MTL`** (named objects & materials)
    - Companion `parametric_cadquery_build123d.py` script
    - Printable scaled **`cutting_drilling_templates.svg`** (`100 mm` calibration ruler bar + drill patterns)
    - Step-by-step **`assembly_guide.md`** & **`build_bom.csv`**
  - Added [`scripts/test_cad_3d_builds_engine.py`](skills/gait-robot-interactive-simulator/scripts/test_cad_3d_builds_engine.py) (8 unit tests).

### Changed
- Upgraded [`scripts/exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py) to a **zero-CDN, 100% offline 7-tab studio** (`12` synchronized exported files):
  - **Design It:** Shaded solid triangle-mesh 3D Canvas renderer with directional lighting, **6 Camera Presets** (`Iso`/`Front`/`Back`/`Left`/`Right`/`Top` + zoom/pan), **Parts Tree** (Show/Hide/Solo Isolate/mass/bounds), **Live Numeric Spec Editor (`mm`)**, **True Geometric X/Y/Z Section-Plane Slicing** (Sutherland-Hodgman polygon clipping + Flip + highlight), **Multi-Axis Explode** with guide lines, **Click-to-Measure 3D** (`ΔL/ΔX/ΔY/ΔZ mm`), **Click-to-Pin 3D "Change" tool** (`change_requests.json` + AI edit prompt copy), and **3D Stress/Thermal Mesh Heatmaps**.
  - **Try It:** Interactive moving sagittal mechanism (`Walking`/`Stair Ascent`/`Sit-to-Stand`) with **Push (`+120 N`)** impulse and **E-Stop / Hardware STO Brake** toggle.
  - **Build It (`pane-build`):** Live **1-click browser Blob downloads** (`.STL`, `.OBJ`, cutting template `.SVG`, `Print / Save PDF`, `build_bom.csv`, `change_requests.json`), copyable `.3MF`/`.STEP` CLI command, embedded cutting template preview, and interactive assembly checklist.
- Expanded [`scripts/test_exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/test_exoskeleton_3d_builds_studio.py) (7 unit tests) and synchronized manifests, 4 READMEs (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`), `docs/README.md`, `docs/SKILLS-SPECIFICATION.md`, and `SKILL.md` references to `v1.31.0`.

---

## [1.30.0] - 2026-12-26

### Added
- **14-Point Pre-Order PCB DFM & Sanity Auditor (Skill #6 `gait-robot-pcb-hardware-design`)**:
  - Added [`references/07-14-point-pre-order-pcb-dfm-audit.md`](skills/gait-robot-pcb-hardware-design/references/07-14-point-pre-order-pcb-dfm-audit.md) documenting all 14 pre-order gates adapted from Michael W. (`@Michaelskywal`, *"14 things to ask your AI agent before you order the PCB"*): IC consolidation (with medical STO/safety exception), probing/Bode/0 Ω test points, Tag-Connect `TC2030` + `BOOT0`, DNP `C_out_max` stability guard, JLCPCB `>= 0.09 mm` same-net copper gap, polarity silkscreen & CPL rotation, `>= 2.5 mm` MLCC edge clearance, thermal relief vs solid (`402°C` vs `536°C` SAC305) & tombstoning balance, decoupling loop length, `2.89 mm` M3/5 mm hex standoff clearance, leftover copper cleanup, EMC edge stitching & cable CM path, silent DRC rule-drift diff, and blind second-model datasheet review + plated-slot DFM.
  - Added [`scripts/pcb_14point_preorder_auditor.py`](skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py) (Python 3 stdlib only, exports JSON + Markdown + blind second-model review prompt) and [`scripts/test_pcb_14point_preorder_auditor.py`](skills/gait-robot-pcb-hardware-design/scripts/test_pcb_14point_preorder_auditor.py) (8 unit tests including fault-injection for G4/G5/G7/G10/G11/G12/G13).
- **All-in-One Offline 3D CAD + 2D GA + Multi-Physics Exoskeleton Studio (Skill #10 `gait-robot-interactive-simulator`)**:
  - Added [`scripts/exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py) (inspired by `@meta_pavy`'s integrated *"Claude 3D Builds"* workflow): zero-CDN offline HTML5 studio (`gait_exoskeleton_3d_builds_studio.html`) with 6 interactive tabs (`3D CAD & Cutaway` orbit/explode/cutaway, `2D GA Drawings`, `Gait & ZMP Stability` `6/6`, `Structural & FEA Stress` analytical pre-check, `Modal Vibration`, `Thermal & Power` `IEC 60601-1 <= 41°C`), pure-Python `2d_general_arrangement_drawing.svg` (`CONCEPT — NOT FOR CONSTRUCTION`), and `studio_engineering_summary.json`.
  - Added [`scripts/test_exoskeleton_3d_builds_studio.py`](skills/gait-robot-interactive-simulator/scripts/test_exoskeleton_3d_builds_studio.py) (6 unit tests verifying 3 profiles, mass/terrain monotonicity, IEC 60601-1 thermal check, zero external CDN URLs, 2D GA SVG, and bundle export).
- **16-Repo Open-Source Humanoid RL / Sim-to-Real / VLA Ecosystem (`docs/07`)**:
  - Added [`docs/07-humanoid-rl-sim2real-open-source-ecosystem.md`](docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) compiling 16 verified repositories (`@0x_meden`: `IsaacLab`, `mujoco_playground`, `mujoco_menagerie`, `legged_gym`, `unitree_rl_gym`, `humanoid-gym`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `human2humanoid`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2`), flagging legacy Isaac Gym deprecation and mapping each stage to exoskeleton Layer-0 HOCBF safety shielding & locked-weights compliance.

### Fixed & Changed
- Fixed real pre-order DFM defects caught by the new 14-point auditor inside `full_eda_board_generator.py`:
  - **G5 (`same_net_copper_gap`):** Prevented same-net via slivers (`0.001 < gap < 0.09 mm`) inside `via_clear_of_vias()` (**`4 → 0`**).
  - **G7 (`board_edge_mlcc_clearance`):** Reversed `C_DRV` row outward (`-19.0 → -28.0 mm`, `y = -9.8 mm`) to clear both the `Ø26 mm` bore (`>= 2.5 mm`) and `U2` PWM escape (**`2 → 0`**).
  - **G11 (`leftover_copper_cleanup`):** Deduplicated stacked same-`(layer, net)` segments and zero-length stubs right after routing (**`23 → 0`**).
  - **G12 (`emc_edge_stitching_and_cm`):** Added left/right `AGND` stitching on `foot_grf`, fixed `pelvic_hub` top-edge stitching `y = 2.5 → 6.0 mm` (inside `GND` zone `y0 = 5.2 mm`), and updated Gate 12 to respect intentional `2×MOPP` isolation slot domains (`mopp_slot`).
- Synchronized manifests (`plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json` incl. stale `15-skill → 18-skill`), 4 READMEs (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`), `docs/README.md`, `docs/SKILLS-SPECIFICATION.md`, and `SKILL.md` indexes to `v1.30.0`.

---

## [1.29.0] - 2026-12-26

### Fixed & Changed
- **Root-Cause Overhaul of `full_eda_board_generator.py` (Skill #6 — Real Per-Pin Netlist, Multi-Layer A\* Router & Honest 7-Rule DRC)**:
  - Fixed `R_TERM_ENC` `TypeError` (`"r0603"` missing category argument).
  - Replaced dummy single-net ICs (**`27 → 0`**) and wrong-pin-count connectors/load cells (`4P`/`6P` headers had 2 pads, Wheatstone sensors had 1 pad) with real per-pin net assignments (`_make_header`, `_make_wheatstone`, real `_make_qfp`/`_make_dual` maps, `STM32G474RET6` `LQFP-80` odd-pin spacing, `DRV8353RS` `VQFN-48` odd-pin spacing).
  - Added deterministic courtyard overlap resolver (**`40 → 0`** component body collisions) and stackup-faithful zones for `--layers 2|4|6|8`.
  - Replaced blind straight-line chamfers and dead-end fanout stubs (**`865` trace shorts & `296` orphan nets → `0` / `0`**) with a real **multi-layer orthogonal grid A\* router** (`0.50 mm` grid, `0.14 mm` trace, `0.36/0.20 mm` via, `O(1)` blocked-edge table, outward IC pin escape bias, plane-via stitching, non-VIPPO plane anchor vias, Prim MST, `AGND` priority 1, rip-up/retry).
  - Upgraded `_audit_board_drc()` to a genuine **7-rule geometric + Union-Find electrical connectivity verifier** (`keepout_violations=0`, `trace_shorts=0`, `pad_trace_shorts=0`, `via_shorts=0`, `footprint_overlaps=0`, `orphan_seg_nets=0`, `single_net_dummy_ics=0`, **`unrouted_airwires=0`** across both `8L nRF54L15` and `4L ESP32-C5` — `2,372` routed segments, `1,088` vias, `818` caps, `132` VIPPOs).
  - Fixed `export_kicad_pcb()` to emit real `(net ...)` declarations, `(pad ... (net id name))`, `F.SilkS`/`F.CrtYd` `fp_rect`, and exact per-net IDs (never hardcoded `(net 1)`).
  - Populated `(lib_symbols ...)` and instance properties in `export_kicad_sch()` and `motor_driver_matcher_and_schematic.py`.
- Refreshed `assets/pcb_layer_by_layer_breakdown.png` (`1920×1080` uncropped render inspected directly).

### Added
- **Specctra `.dsn` & pure-Python vector `.svg` exports** (`gait_exo_*.dsn`, `gait_exo_*.svg`, `pcb_layer_by_layer_breakdown.svg`) in `full_eda_board_generator.py`.
- **Kelvin (`trykelvin.app` · `github.com/hridaya423/kelvin`, GPL-3.0)** Rust/`wgpu` native KiCad 10 AI-MCP EDA integrated into `references/04-pcb-thermal-and-ai-artwork-pipeline.md`, `ai_pcb_artwork_planner.py`, `SKILL.md`, and `docs/05-open-source-mechanical-cae-and-eda-stack.md`.
- **`@Michaelskywal` (Michael Walker) AI-PCB benchmark guardrails** (functional block placement, decoupling proximity, crossing minimization, native DRC vs thermal/SI/EMI/DFM gap) documented in `references/04-pcb-thermal-and-ai-artwork-pipeline.md`.
- Expanded `test_full_eda_board_generator.py` (`+1` test → `5/5` strict tests covering all 7 DRC rules, Union-Find connectivity, exact 4P/6P/Wheatstone pin counts, KiCad 9 pads/nets/`lib_symbols`, `.dsn`/`.svg` exports, and 4L `ESP32-C5` stackup fidelity).

### Synced
- Synchronized manifests, 4 READMEs (`181` Python + `6` Bun TS tests, `90` Python files), `docs/SKILLS-SPECIFICATION.md`, and `docs/README.md` to `v1.29.0`.

---

## [1.28.0] - 2026-12-26

### Added
- **Skill #15 (`gait-robot-materials-and-components`)** — Korea & global hardware/PCB sourcing search URLs and 6-file BOM CSV exporter:
  - Added `references/04-korea-sourcing-misumi-mouser-devicemart-eleparts-and-bom.md` documenting distributor splits (**MISUMI Korea**, **Mouser Korea**, **DeviceMart**, **Eleparts**, **DigiKey Korea**, **LCSC/JLCPCB**), verified zero-scraping search URL templates, and prototype vs clinical/medical CoC (`ISO 13485` Clause 7.4) traceability gates.
  - Added `scripts/parts_search_and_bom_exporter.py` (Python 3 stdlib only, 32 curated parts: 20 PCB electronic + 12 MISUMI mechanical) with `build_vendor_urls()`, `search_parts()`, `build_profile_bom()`, and `export_sourcing_bom_package()` exporting 6 upload-ready files (`pcb_bom_mouser_kr.csv`, `pcb_bom_kr_devicemart_eleparts.csv`, `pcb_bom_jlcpcb_smt.csv`, `mechanical_bom_misumi_kr.csv`, `master_sourcing_report.json`, `SOURCING_ORDER_GUIDE.md`).
  - Added `scripts/test_parts_search_and_bom.py` (6 unit tests verifying keyword search, URL encoding, 6× `complete_sci_12dof` vs `bilateral_hip_2dof` scaling, custom URL lookup, 6-file CSV export, and `medical_coc_required` flags).
- **Skill #6 (`gait-robot-pcb-hardware-design`)** — Multi-layer copper & chip-to-chip routing check (`test_all_copper_layers_populated_and_chip_to_chip_routed`, +1 unit test) and updated PCB/motor/enclosure showcase GIFs + `assets/pcb_layer_by_layer_breakdown.png`.

### Changed
- Synchronized manifests, 4 READMEs (`180` Python + `6` Bun TS tests, `89` Python files), `docs/SKILLS-SPECIFICATION.md`, and `docs/README.md` to `v1.28.0`.

---

## [1.27.0] - 2026-12-26

### Added
- **Skill #18 (`gait-robot-bearings-motors-and-drivetrain`)** — Precision bearings, custom motor fabrication blueprints & COTS motor/driver compatibility:
  - Added `bearing_motor_cots_and_assembly_designer.py` & `test_bearing_motor_cots.py` (7 unit tests).
  - **Bearings (`ISO 281` / `ISO 76` / THK `RB`/`RU`):** Computes equivalent load with overturning moment ($2M/d_p$), oscillating gait-cycle $L_{10h}$ life, static safety $S_0 \ge 2.5$, and flags unsupported single deep-groove ball bearings (`6806-2RS`) under high moment.
  - **Custom Motor Fabrication & Exploded Blueprint:** Exports `motor_exploded_assembly.svg` and `MOTOR_FABRICATION_AND_ASSEMBLY_SOP.md` covering `NO20`/`Nomex 410`/FSCW/VPI/`N45UH`/G2.5 balance/ring-only bearing press-fit/non-magnetic airgap shims/`24 V` brake/EOL Hi-Pot QC.
  - **COTS Motors & 8-Gate Driver Compatibility:** Compares `T-Motor AK80-9`, `CubeMars RI70/RI80`, `Maxon EC 90 flat`, `TQ-RoboDrive ILM 70x18`, and `Kollmorgen TBM2G-085` against `Elmo Gold Twitter`, `Maxon EPOS4`, `ODrive Pro`, `mjbots moteus`, `VESC 6`, and `Custom STM32G474+DRV8353`.
  - Added 3 progressive-disclosure references (`01-...`, `02-...`, `03-...`).

### Changed
- Synchronized manifests, CI (`18` skills), 4 READMEs (`173` Python + `6` Bun TS tests, `87` Python files), `docs/SKILLS-SPECIFICATION.md`, `docs/README.md`, and `docs/PLUGIN-ECOSYSTEM-CODESIGN.md` to `v1.27.0`.

---

## [1.26.0] - 2026-12-26

### Added
- **Deep research monograph (`docs/06-electric-motor-and-driver-physics-research.md`)** grounded in verified peer-reviewed literature and vendor app notes:
  - **Electric motor physics:** Seok et al. (2015, *IEEE/ASME TMECH*), Wensing et al. (2017, *IEEE T-RO*), Yu et al. (2020, *IEEE/ASME TMECH*, `36s42p` pancake QDD), Maxwell shear stress, hot $K_m$/copper loss, Zhu & Howe FSCW (`12s14p`/`18s20p`/`24s28p`/`36s42p`), **Bertotti (1988)** 3-term iron loss separation, NdFeB thermal demagnetization (`N42SH`/`N45UH`/`N42EH`), and DQ-axis SVPWM voltage ellipse.
  - **3-phase motor-driver physics:** **Kolar & Round (2006)** DC-link capacitor RMS ripple current, **Harnefors & Nee (1998)** IMC FOC PI tuning & `1.5 T_s` phase margin, 6-component Si MOSFET vs eGaN losses (`Q_rr = 0` vs `V_sd` dead-time scaling), dead-time voltage distortion, and Miller $C_{gd}\cdot dV/dt$ false turn-on immunity / `DRV8353` / `INA240` practices.
- **First-principles analyzer & tests (`Skill #6`)**:
  - Added `motor_and_driver_physics_analyzer.py` and `test_motor_and_driver_physics.py` (7 unit tests).
  - Cross-linked `docs/06` across Skills #4, #5, #6, and #17.

### Changed
- Synchronized manifests, 4 READMEs (`166` Python + `6` Bun TS tests, `85` Python files), `docs/README.md`, and `docs/SKILLS-SPECIFICATION.md` to `v1.26.0`.

---

## [1.25.0] - 2026-12-26

### Added
- **Skill #17 (`gait-robot-opensource-cad-cae-web3d`)** — 12-repository open-source mechanical CAD, electric-machine CAE & Web 3D workbench:
  - Added `opensource_cad_cae_web3d_builder.py` orchestrating SolidCraft, FreeCAD, CadQuery, build123d, OpenSCAD, Pyleecan, Elmer FEM, CalculiX, Three.js, glTF Transform, meshoptimizer, and Model Viewer.
  - Implements 7-interface coupled mating & interference auditing, shaft-diameter change propagation testing (`auto_propagate=False` vs `True`), analytic hollow-shaft torsional pre-check (strictly separated from real FEA), and a 9-file multi-tool bundle export.
  - Added 3 progressive-disclosure references and 6 unit tests (`test_opensource_cad_cae_web3d.py`).
- **Deep research monograph (`docs/05-open-source-mechanical-cae-and-eda-stack.md`)** documenting all 14 verified open-source repositories (12 CAD/CAE/Web3D + **OpenPE** & **Backplane Works**).
- Added **OpenPE** (`Open-Power-Electronics/OpenPE`) AI-native KiCad 10 power-electronics workbench (`ngspice` + `Pulsim` + `Gmsh`/`Elmer` + `Open CASCADE`) to Skill #6's `references/04-pcb-thermal-and-ai-artwork-pipeline.md`.

### Changed
- Synchronized manifests, CI (`17` skills), 4 READMEs (`155` Python + `6` Bun TS tests), `docs/SKILLS-SPECIFICATION.md`, `docs/README.md`, and `docs/PLUGIN-ECOSYSTEM-CODESIGN.md` to `v1.25.0`.

---

## [1.24.0] - 2026-12-26

### Added
- **Skill #16 (`gait-robot-wireless-ble-mobile-control`)** — Datasheet-backed BLE/Wi-Fi wireless hardware, RF PCB layout, and safe smartphone control:
  - Added `wireless_ble_circuit_and_app_designer.py` comparing Nordic (`nRF5340 NORA-B10`, `nRF52840 MDBT50Q`, `nRF54L15` reference) vs Espressif (`ESP32-S3-WROOM-1`, `ESP32-C6-WROOM-1`), computing `2.44 GHz` EM physics (`50 Ω` microstrip width, `λ_g/20` via-fence pitch, crystal load caps, `10 µs` load-step brownout droop `< 100 mV`, Friis link budget with body shadowing & aluminum/CFRP shielding penalty), and exporting 5 synchronized artifacts (`.json`, balanced KiCad 9 `.kicad_sch`, `.csv`, `ble_gatt_profile.json`, zero-heap C99 `wireless_safety_bridge.h`).
  - Added 3 progressive-disclosure references and 6 unit tests (`test_wireless_ble_designer.py`).
- **Skill #6 (`gait-robot-pcb-hardware-design`)** — 17-PCB (`8L/6L/4L/2L`) EM/physics EDA & power-tree suite:
  - Added `full_eda_board_generator.py` and `test_full_eda_board_generator.py` (`PelvicHub-8L ×1`, `JointRing-6L ×12`, `FootGRF-4L ×2`, `CrutchUI-2L ×2`) with EM/physics sign-off, connector derating (`XT90-S`, `Mega-Fit`, `XT60PW-M`, `M3` lugs, `JST-VH`, `Micro-Fit 3.0`, signal-only `JST-GH`), and dual-source `100–240 VAC 2×MOPP` + `48 V 15S4P LiFePO4` power-tree budgeting (`TPS563201 3 A`, `TPS7A47 5.0 V`).
  - Added `references/06-connectors-em-routing-stackup-and-power-tree.md` covering `UL 1977`/`IEC 60512-5-2` derating, EM/circuit-theory formulas, 2L/4L/6L/8L stackups, `NT1` star-grounding, and `Mean Well RPS` (`2×MOPP` Type BF) vs `MSP` (`MOOP`).
  - Added **Backplane Works** (`backplaneworks.com`, MIT) local-first Rust + KiCad IPC-API multi-agent workspace to `references/04-pcb-thermal-and-ai-artwork-pipeline.md`.

### Changed
- Synchronized manifests, CI (`16` skills), 4 READMEs (`146` Python + `6` Bun TS tests), `docs/SKILLS-SPECIFICATION.md`, `docs/README.md`, and `docs/PLUGIN-ECOSYSTEM-CODESIGN.md` to `v1.24.0`.

---

## [1.23.0] - 2026-12-26

### Added
- **Cross-agent marketplace catalogs** (`371196f`):
  - Added `.claude-plugin/marketplace.json` (`source: "./"`, `1.23.0`) for direct Claude Code installation (`/plugin marketplace add` + `/plugin install`).
  - Added `.agents/plugins/marketplace.json` (`source: { source: "local", path: "./" }`) alongside `.codex-plugin/plugin.json` for OpenAI Codex.
- **4-language Installation & Usage Guides** (`README.md`, `README.ko.md`, `README.ja.md`, `README.zh.md`):
  - Copy-pasteable install commands for **Claude Code**, **OpenAI Codex**, **Google Antigravity**, and individual skills.
  - Skill invocation syntax and 6 ready-to-paste end-to-end prompt examples in each language.
- **End-to-end showcase GIFs** under `assets/`:
  - `demo_wearable_clinical_rehab.gif`
  - `demo_circuit_pcb_artwork.gif`
  - `demo_hardware_enclosure_cad.gif`

### Changed
- Synchronized `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `docs/SKILLS-SPECIFICATION.md`, and `docs/README.md` to `1.23.0`.
- Extended `.github/workflows/ci.yml` to validate all 5 plugin/marketplace manifests, `SKILL.md` frontmatters, Markdown links, and zero hardcoded local home-directory paths.

---

## [1.22.0] - 2026-12-26

### Added
- **Skill #4 (`gait-robot-design-blender`)** — PCB-matched enclosure CAD & factory DFM/DFA generator (`f192c7d`):
  - Added `pcb_enclosure_cad_generator.py` supporting Build123d `.STEP`, OpenSCAD `.scad`, and Blender `bpy` outputs.
  - Models O-ring groove / thermal-pad squeeze, asymmetric Poka-Yoke mounting pins, unidirectional `+Z` factory assembly, and `FACTORY_ASSEMBLY_SOP.md`.

---

## [1.21.0] - 2026-12-26

### Added
- **Skill #5 (`gait-robot-electronics-firmware`)** — Motor-driver IC datasheet analyzer, MCU/CPU selector, and flashing/bring-up guide (`3c76852`):
  - Added `motor_ic_mcu_and_flashing_selector.py` covering `DRV8353RS`, `DRV8323RS`, `LMG1210`, `TMC4671`, and `STSPIN32G4` alongside `STM32G474`, `C2000`, and `Jetson Orin`, plus SWD/OpenOCD/UniFlash/FoE bring-up checklists.

---

## [1.20.0] - 2026-12-26

### Added
- **Skill #6 (`gait-robot-pcb-hardware-design`)** — 5-point motor-driver matcher & 7-block `.kicad_sch` generator (`dff850e`):
  - Added `motor_driver_matcher_and_schematic.py` exporting `.mmd`, `.csv`, and `.kicad_sch` artifacts.
- **Skill #5 (`gait-robot-electronics-firmware`)** — Zero-heap C99 3-phase FOC/SVPWM/STO firmware generator (`foc_driver_c99_codegen.py`).

### Fixed
- Completed full 15-skill audit and fixed 4 stale skill-count references across skill docs and `docs/`.

---

## [1.19.0] - 2026-12-26

### Added
- **Skill #1 (`gait-robotics-algorithms`)** — IMU attitude alignment & motion compensator (`c8be03d`):
  - Added `imu_attitude_and_motion_compensator.py` with PCB `R_sb` auto-alignment, shock-gated Madgwick attitude estimation, online gyro bias + ZUPT, trunk-tilt torque compensation, and zero-heap C++20/C99 export.

---

## [1.18.1] - 2026-12-26

### Fixed
- **Skill #7 (`gait-robot-electrical-system-harness`)** — Updated `cable_fire_and_protection_validator.py` to read nested `sizing.awg` and `local_fuse_a` fields from harness designer reports, with regression tests (`768b302`).

---

## [1.18.0] - 2026-12-26

### Added
- **Skill #7 (`gait-robot-electrical-system-harness`)** — Cable specifications, Onderdonk `I²t` fusing, DC-Link pre-charge, and crimp contact heating fire validator (`ec7b015`, `cable_fire_and_protection_validator.py`).

---

## [1.17.0] - 2026-12-26

### Added
- **Skill #15 (`gait-robot-materials-and-components`)** (`2c8705f`):
  - `structural_material_fatigue_optimizer.py` for CFRP T700, Al 7075-T6, Ti-6Al-4V, 17-4PH, and CF-PEEK (`10^7`-cycle Goodman fatigue & galvanic corrosion checks).
  - `electronic_component_selector.py` for eGaN vs Si MOSFET comparison, hollow-shaft clean packaging, and sourcing hubs.

---

## [1.16.0] - 2026-12-26

### Added
- **Skill #14 (`gait-robot-medical-certification`)** (`80687e8`):
  - `regulatory_pathway_planner.py` for MFDS, FDA 510(k) (`PHL`), and EU MDR pathways under `IEC 80601-2-78`.
  - `medical_cert_gap_auditor.py` providing a 16-gate design gap audit (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, FDA `524B` SBOM, AI PCCP).

---

## [1.15.0] - 2026-12-26

### Added
- Gait-phase 0–100% continuous support + peak torque LUT planner and 100 kg+ heavy-duty full-stack co-designer (`2d886be`).
- Live MuJoCo 3D & onboard RGB-D vision showcase GIFs added to READMEs (`3098874`).

---

## [1.14.0] - 2026-12-26

### Added
- **Skill #6 (`gait-robot-pcb-hardware-design`)** — PCB Cauer RC thermal simulator and AI PCB artwork pipeline (`atopile` / KiCad 9 / FreeRouting) (`286f623`).

---

## [1.13.0] - 2026-12-26

### Added
- **Skill #1 (`gait-robotics-algorithms`)** — Ankle and foot ground-contact 3-way sensor fusion calculator (`b77ece4`).

---

## [1.12.0] - 2026-12-26

### Added
- **Skill #12 (`gait-robot-vision-perception`)** — Onboard RGB-D/stereo/ToF camera mount, privacy design, depth-to-3D stair/ramp/obstacle look-ahead, hysteresis, and IMU/FSR dropout fallback (`fcaa919`).
- **Skill #13 (`gait-robot-rl-sim2real`)** — Sim-to-Real RL with Domain Randomization, Layer-0 HOCBF + NaN/watchdog safety shield, and zero-heap C++20/C99 MLP export (`fcaa919`).

---

## [1.11.0] - 2026-12-26

### Added
- **Skill #11 (`gait-robot-ai-llm-integration`)** — Safe 3-layer Edge AI/RL latency budgets, bounded LLM/VLM voice JSON tool guardrails, and grounded Perera MCID SOAP clinical reports (`19304e8`).

---

## [1.10.0] - 2026-12-26

### Added
- 5-terrain locomotion codegen (`level_walk`, `ramp_ascent`, `ramp_descent`, `stair_ascent`, `stair_descent`) with C1 cosine blending (Python, zero-heap C++20, C99) and matching offline HTML5 simulator visuals (`e126afe`).

---

## [1.9.0] - 2026-12-26

### Added
- Real MuJoCo 3D contact/GRF/pHRI/terrain physics (`human_torso`, 8-point foot `<touch>`, IMU, `flat`/`slope`/`uneven` terrains) and Gazebo Sim `gz_ros2_control` world/launch files (`42a44cf`).

---

## [1.8.0] - 2026-12-26

### Added
- **Skill #10 (`gait-robot-interactive-simulator`)** — Offline HTML5 Canvas 60 FPS gait/ZMP/HOCBF/E-Stop simulator and 4-scenario MuJoCo 3D / stdlib verifier (`d0542cc`).
- Added Japanese (`README.ja.md`) and Chinese (`README.zh.md`) README translations cross-linked across all 4 languages (`409f496`).

### Changed
- Renamed repository to `gait-robotics-skills` (`d0542cc`).

---

## [1.7.0] - 2026-12-26

### Added
- Initial public release of **Gait Robotics Full-Stack Suite** (`b158ddf`) with Skills #1–#9:
  1. `gait-robotics-algorithms`
  2. `gait-robot-active-control-software`
  3. `gait-robot-ros2-integration`
  4. `gait-robot-design-blender`
  5. `gait-robot-electronics-firmware`
  6. `gait-robot-pcb-hardware-design`
  7. `gait-robot-electrical-system-harness`
  8. `gait-robot-lightweight-daily-wearable`
  9. `gait-robot-validation-regulatory`
- Deep research monographs (`docs/`), formal `SKILLS-SPECIFICATION.md`, cross-agent manifests (`plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`), `CONTRIBUTING.md`, MIT `LICENSE`, and GitHub Actions CI.

---

[1.23.0]: https://github.com/JAICHANGPARK/gait-robotics-skills/releases/tag/v1.23.0
