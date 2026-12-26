# Sim-to-Real RL Architecture, Action Spaces & Biomechanical Rewards

## 1. Experiment-Free Sim-to-Real RL for Lower-Limb Exoskeletons

Recent clinical/wearable breakthroughs (e.g., Luo et al., *Nature* 2024, *"Experiment-free exoskeleton assistance via learning in simulation"*) demonstrate that a single policy trained purely in physics simulation with human-robot musculoskeletal/biomechanical models can reduce metabolic cost across walking, running, and stair climbing **without lengthy per-subject hardware tuning**.

## 2. Residual vs Direct Action Spaces

| Action Formulation | Formula | Pros | Risks | Recommended Use |
| :--- | :--- | :--- | :--- | :--- |
| **Residual over Nominal** | `τ = HOCBF(τ_nominal(φ) + Δτ_RL)` | Inherits smooth gait phase & safe fallback if RL drops out | Slightly smaller peak search space | **Default for clinical SCI & stroke** |
| **Direct Torque Policy** | `τ = HOCBF(τ_RL)` | Maximum agility across unseen transitions | Higher chattering/divergence risk without dense shaping | Research / agile lab benchmarks only |

## 3. Compact Observation Schema (`12`-D Core)

```text
[0] gait_phase_sin      sin(2πφ)
[1] gait_phase_cos      cos(2πφ)
[2] pelvis_pitch_rad    IMU pitch angle
[3] pelvis_pitch_vel    IMU pitch angular rate
[4] hip_q_rad           Hip flexion angle
[5] hip_qd_rad_s        Hip angular velocity
[6] knee_q_rad          Knee flexion angle
[7] knee_qd_rad_s       Knee angular velocity
[8] ankle_q_rad         Ankle dorsiflexion angle
[9] ankle_qd_rad_s      Ankle angular velocity
[10] grf_norm           Normalized vertical GRF (F_z / mg)
[11] terrain_code_norm  Layer-1 vision/mode hint ∈ [-1, +1]
```

## 4. Biomechanical Reward Shaping & AMP Style Imitation

- **Gait Tracking / Clearance (`+w_track`):** Tracks healthy kinematic references (flat, ramp, stair) with explicit Minimum Toe Clearance (MTC `≥ 20 mm`) bonus in swing.
- **Metabolic / Torque-Effort Proxy (`-w_effort`):** Penalizes `||τ||²` and excessive positive mechanical work so assistive power arrives at push-off rather than fighting the user.
- **Smoothness (`-w_smooth`):** Penalizes `||τ_t - τ_{t-1}||²` (`dτ/dt`) to prevent harmonic-drive/QDD chatter and acoustic noise (`< 50 dBA` daily wearable target).
- **Comfort / pHRI Force (`-w_phri`):** Penalizes excessive cuff shear/compression velocity and ROM wall proximity.
- **Adversarial Motion Prior (AMP):** Optionally replaces brittle hand-tuned tracking curves with a learned discriminator scoring natural human gait kinematics.

## 5. RMA (Rapid Motor Adaptation)

Pair the base policy with a lightweight history encoder (`0.2–0.5 s` rolling buffer of `(q, qd, τ_prev, GRF)`) producing a compact latent vector `z ∈ R^8` estimating **unknown patient mass, residual muscle effort, cuff compliance, and ground slope** online — with **frozen neural weights**!
