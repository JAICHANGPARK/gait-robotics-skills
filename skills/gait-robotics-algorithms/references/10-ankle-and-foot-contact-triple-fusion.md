# Ankle & Foot-Contact Triple-Fusion Architecture (FSR + IMU/Encoder + Motor Observer)

Reliable foot-contact detection and ankle torque estimation are safety-critical for both **complete-SCI 12-DOF exoskeletons** (preventing unintended stance release / collapse) and **incomplete-paralysis / foot-drop devices** (preventing premature push-off or late toe clearance). Relying on plantar FSR insoles alone is unsafe due to sweat drift, pad delamination, and open-circuit failures.

## 1. Three Independent Sensing Modalities

| Modality | Raw Signals | Physical Quantity Computed | Typical Failure Mode | Nominal Fusion Weight |
| :--- | :--- | :--- | :--- | :---: |
| **1. 4-Zone Plantar FSR / Load Cells** | `heel_med`, `heel_lat`, `toe_med`, `toe_lat` `[N]` | Total vertical GRF `F_z`, CoP `(x_cop, y_cop)`, heel/toe load share, Schmitt hysteresis (`0.08·mg` ON / `0.04·mg` OFF) | Sweat drift, pad wear, open-circuit `0 N` | `0.50` |
| **2. Foot/Shank IMU + Ankle Encoder** | `ω_y` `[rad/s]`, `a_z` `[m/s²]`, `q, qd`, `toe_height` `[m]` | ZUPT low-velocity stance, heel-strike shock peak, Swing Minimum Toe Clearance (`MTC`) | Slip on slick floor, impact ringing | `0.25` |
| **3. Ankle Motor-Current Torque Observer** | `i_q` `[A]`, `k_t`, `gear_ratio`, `q, qd, qdd` | Sensorless external ankle torque `τ_ext = k_t·N·i_q - (J_f·qdd + b_a·qd)` | Low sensitivity during light toe touch | `0.25` |

## 2. 2-of-3 Fault Voting & Graceful Degradation

Every control tick (`1 kHz`):

1. **Per-Channel Validity Check:** Reject `NaN`/`Inf`, negative force (`< -2 N`), or absurd force spikes (`> 3·mg`).
2. **Sustained Disagreement Voting:** If one channel differs by `> 0.60` from **both** other healthy channels for `>= 5` consecutive frames (e.g., FSR open-circuit reads `0 N` during loaded stance while IMU+Motor agree `p > 0.80`), isolate that channel into `faulted_sensors`.
3. **Dynamic Weight Renormalization:** Set the faulted channel's weight to `0.0` and renormalize across the remaining 2 healthy channels (`degraded_2of3 = True`), keeping stance/swing detection alive with zero sudden torque drop.

## 3. 5-State Perry Rocker Sub-Phase Detection

| Sub-Phase | Gait Timing | Physical Signature | Ankle Control Action |
| :--- | :---: | :--- | :--- |
| **`HEEL_STRIKE`** | `0–10%` | Contact active, `heel_share >= 0.65` (or impact shock) | Controlled eccentric dorsiflexion damping |
| **`FLAT_FOOT`** | `10–35%` | Contact active, balanced heel/toe (`0.35 < heel_share < 0.65`) | Full weight acceptance & ankle roll stabilization |
| **`HEEL_OFF`** | `35–50%` | Contact active, `toe_share >= 0.65`, rising `x_cop` | Build plantarflexion moment (`F_z · x_cop`) |
| **`PRE_SWING_TOE_OFF`** | `50–62%` | Contact active, rapid unloading + `qd_ankle < -0.5 rad/s` | Active push-off power burst (`P = τ · qd`) |
| **`SWING`** | `62–100%` | Contact inactive (`p_fused < 0.50`) | Dorsiflexion lift, monitor `MTC >= 15 mm` |

## 4. Ankle Lever-Arm Torque & Power Equations

- **Center of Pressure (`x_cop`, `y_cop`):**
  ```text
  x_cop = sum(F_i * x_i) / F_z   (relative to ankle projection)
  y_cop = sum(F_i * y_i) / F_z
  cop_norm = (x_cop - x_heel) / (x_toe - x_heel)   in [0, 1]
  ```
- **Ankle Moment & Mechanical Power:**
  ```text
  tau_ankle = F_z * x_cop   (FSR healthy)  OR  tau_ext   (FSR faulted)
  P_ankle   = tau_ankle * qd_ankle         (> 0 concentric push-off, < 0 eccentric damping)
  ```
- **Foot-Drop Trip-Risk Flag:** Assert `foot_drop_trip_risk = True` whenever `phase == SWING` and `mtc_mm < 15.0 mm`.
