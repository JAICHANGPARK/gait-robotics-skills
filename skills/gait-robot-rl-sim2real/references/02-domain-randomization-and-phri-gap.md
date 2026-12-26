# Domain Randomization & Closing the Human-Robot Sim-to-Real Gap

## 1. Why Naive Sim-to-Real Fails on Exoskeletons

Unlike quadrupedal robots, exoskeletons are **physically coupled to a living human**. Unmodeled soft-tissue compliance, belt slip, variable voluntary patient effort (spasticity or fatigue), and actuator bus latency quickly break brittle policies trained on a single nominal URDF/MJCF.

## 2. Mandatory Domain Randomization Dimensions

| Category | Parameter | Typical Clinical DR Range | Physical Phenomenon Captured |
| :--- | :--- | :---: | :--- |
| **Patient Anthropometry** | Body mass | `±22%` (e.g., `54–88 kg`) | Population weight & carried clothing |
| **Patient Anthropometry** | Thigh / shank length | `±10%` | Individual leg proportions & cuff offset |
| **pHRI Soft Tissue** | Cuff stiffness `k_cuff` | `1500–5000 N/m` | Muscle compression, adipose tissue, strap tension |
| **pHRI Soft Tissue** | Cuff damping `b_cuff` | `20–85 Ns/m` | Viscoelastic energy dissipation (Yandell 2017) |
| **Actuator Dynamics** | Torque scale | `0.85–1.15` | Back-EMF/temperature/winding variation |
| **Actuator Dynamics** | Friction / damping | `0.6–1.6×` | Gearbox grease viscosity & Bowden Capstan loss |
| **Timing / Bus** | Control + sensor delay | `1–10 ms` | CAN-FD/EtherCAT jitter, filter phase lag |
| **Contact / Terrain** | Foot friction `μ` | `0.55–1.25` | Hospital tile, rubber mat, wet hallway |
| **Terrain Curriculum** | Slope / stair riser | `-10° to +10°`, `0.12–0.20 m` | Multi-terrain generalization |
| **External Disturbances** | Push / spasm impulse | `0–80 N` (`0.12 s`) / `0–15 Nm` | Accidental bump or stroke/SCI spasm |

## 3. Curriculum Strategy

1. **Stage 1 (Stability):** Nominal flat walking, small DR (`±10%`), no external pushes.
2. **Stage 2 (Multi-Terrain):** Mix `level_walk`, `ramp_ascent`, `ramp_descent`, `stair_ascent`, `stair_descent` with `±8°` / `0.17 m`.
3. **Stage 3 (Full DR + Perturbations):** Enable full cuff/latency/friction randomization, sensor noise, and sudden push/spasm impulses.
4. **Stage 4 (Stress Verification):** Evaluate with `rl_policy_shield_and_export.py` adversarial spike & `NaN` tests before any hardware bench trial.
