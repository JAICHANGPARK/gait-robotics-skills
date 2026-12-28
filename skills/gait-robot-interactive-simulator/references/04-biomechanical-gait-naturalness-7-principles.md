# 7-Principle Biomechanical Gait Naturalness & Automated Motion Audit

Mandatory reference for generating natural human walking motion across both Tier-1 web animations and Tier-2 `MuJoCo 3D` / `MyoSuite/MyoLegs` simulations (`biomechanical_gait_motion_engine.py`).

## 1. Pre-Keyframe Biomechanics Literature Contract
Before authoring keyframes or procedural motion curves, ground kinematics in peer-reviewed gait literature:
- **Perry & Burnfield (2010)** — Rancho Los Amigos 8-phase gait cycle (`IC`, `LR`, `MSt`, `TSt`, `PSw`, `ISw`, `MSw`, `TSw`).
- **Winter (2009)** — normal sagittal hip/knee/ankle profiles and anthropometry.
- **Saunders, Inman & Eberhart (1953)** — 6 determinants of gait (pelvic rotation, obliquity, knee flexion in stance, double-frequency CoM vertical oscillation).
- **Murray et al. (1967)** & **Kuhtz-Buschbeck & Jing (2012)** — contralateral arm swing and upper-limb passive/active phase lag.
- **Louie, Eng & Lam (2015)** — clinical exoskeleton walking speeds (`0.10–0.45 m/s` complete SCI).

## 2. Explicit Per-Motion Gait Parameter Profiles (`GAIT_BIOMECHANICAL_PROFILES`)
Define `cadence_spm`, `stride_length_m`, `gait_speed_mps`, `stance_ratio`, `double_support_ratio`, `trunk_forward_lean_deg`, `pelvis_yaw_amp_deg`, `thorax_counter_yaw_amp_deg`, `pelvis_obliquity_amp_deg`, `head_stabilization_gain`, shoulder/elbow/wrist swing amplitudes & phase lags, and `swing_clearance_m` explicitly per pathology (`healthy_normal`, `complete_sci_exo`, `incomplete_sci_aan`, `stroke_hemiparesis`, `parkinsons_fog`, `cp_crouch`).

## 3. Full-Body Anatomical ROM Limits (`ANATOMICAL_ROM_LIMITS_DEG`)
Clamp every animated and actuated DOF:
- Hip flexion `[-25°, 120°]`, knee flexion `[0°, 140°]` (no hyperextension), ankle dorsiflexion `[-45°, 25°]`.
- Pelvis yaw `±18°`, thorax yaw `±25°`, neck pitch `[-35°, 45°]`, neck yaw `±65°`, neck roll `±35°`.
- Shoulder flexion `[-55°, 170°]`, **elbow flexion `[0°, 145°]`**, **wrist flexion `[-70°, 75°]`**, **wrist radial/ulnar deviation `[-20°, 35°]`**.

## 4. Hybrid Stance-IK / Swing-FK With `C¹` Continuity
- **Stance (`0 ≤ φ ≤ stance_ratio`):** Pin stance ankle to fixed world ground anchor `(x_anchor, h_ankle)` using exact analytical 2-link sagittal IK (`solve_2link_leg_ik`), eliminating foot skating (`0.00 mm` slip).
- **Swing (`stance_ratio < φ < 1`):** Advance swing leg via hip-driven FK with cubic Hermite endpoint matching (position + velocity) to toe-off and heel-strike IK plus a smooth `sin²(πu)` knee-flexion clearance bell (`C¹` loop periodicity).

## 5. Pelvis ↔ Thorax Counter-Rotation & VOR Head Stabilization
Rotate the thorax opposite to the pelvis (`180°` out of phase + `8–11°` subtle lag, Pearson `r ≤ -0.70`) and apply vestibulo-ocular reflex (VOR) neck counter-compensation (`80–85%` gain) so world-frame head yaw RMS stays `≤ 2.0°`.

## 6. Hierarchical Arm Follow-Through Phase Lag
Drive contralateral arm segments with cascading distal delay:
- **Shoulder:** `0°` lag (contralateral to ipsilateral hip flexion)
- **Elbow:** `+20° to +22°` lag
- **Wrist (flexion + radial/ulnar deviation):** `+36° to +42°` lag

## 7. Automated Motion Quality Audit (`audit_gait_motion_quality` / `SL-10`)
Enforced automatically across all 6 profiles on every commit and CI run via `shift_left_contract_gate.py`:
- `max_stance_foot_slip_mm ≤ 3.0` (verified `0.00 mm`)
- `rom_violation_count == 0`
- `max_joint_pop_deg_per_frame ≤ 6.5`
- `loop_pos_gap_deg ≤ 0.5` & `loop_vel_gap_deg_s ≤ 45.0`
- `pelvis_thorax_counter_corr ≤ -0.70`
- `head_world_yaw_rms_deg ≤ 2.0`
- `0 < elbow_lag_deg < wrist_lag_deg`
