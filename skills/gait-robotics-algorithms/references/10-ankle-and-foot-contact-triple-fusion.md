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

## 5. Paralytic Shoe-On-Robot Resilience (`paralytic_shoe_mode=True`, `docs/33`)

Weak and paralyzed patients wear everyday shoes (EVA-cushioned athletic footwear, `350–500 g`) inside the exoskeleton footplate cradle (`ASM-500`), secured with a `45°` instep **cam-ratchet ladder strap**. Even though the **4× `17-4PH` shear-beam load cells sit sub-surface under the footbed deck** (preserving vertical GRF better than insole FSRs), five real-world failure modes degrade normal-gait thresholds unless `paralytic_shoe_mode=True` (and zero-heap C99 [`paralytic_shoe_foot_contact.h`](../../../samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h)) is enabled:

| Failure Mode | Why Normal Thresholds Fail | `paralytic_shoe_mode=True` Mitigation |
| :--- | :--- | :--- |
| **1. Shoe mass + strap preload** | `350–500 g` shoe + `20–50 N` cam-ratchet strap clamping preload exceeds `0.08·BW` on light patients (`45 kg ≈ 35 N`) | **Lifted-Foot Auto-Tare** (`calibrate_lifted_shoe_tare()`), per-channel safety cap `0.15·BW` |
| **2. BWS / crutches unloading** | Fixed `0.08/0.18·BW` drops under `20–30% BWS` + `25%` crutches | **Bilateral Relative Load Ratio**: `eff_bw_n = max(0.28·BW, F_L + F_R)`, `load_share = F_side / (F_L + F_R)` |
| **3. EVA cushion + slow gait** | `70%` heel-strike damping + `0.25–0.35 m/s` gait kills `a_z > 14.5 m/s²`, keeps `gyro_y` low in mid-air, and adds `2–6 Nm` shoe-hold torque in swing | Clearance-gated ZUPT `h_s·(0.40 + 0.60·zupt_slow)`, `a_z > 11.2 m/s²` shock bonus (`+0.15`), motor deadband `(|τ_ext| − 6.0) / 12.0` |
| **4. Flat / toe-first landing & `qd ≈ 0`** | `heel_share ≥ 0.65` and `qd_ankle < -0.45 rad/s` deadlock paralyzed ankles | Bilateral weight-shift **`PRE_SWING_TOE_OFF`** trigger (`contra > 0.25·eff_bw_n && load_share <= 0.36`) even at `qd_ankle == 0` |
| **5. In-shoe heel lift / inversion** | Foot lifting off footbed inside the shoe is invisible to under-deck load cells | Dedicated **in-shoe heel-cup seated pressure sensor**: assert `in_shoe_heel_lift_warn = True` when `heel_cup_seated_kpa < 1.5 kPa` |

- **Verified MuJoCo/MyoLegs (`80` muscles × Rev 6.2 CAD, `30% BWS`, `38 N` preload, `70%` EVA damping):** Legacy `97.03%` acc / **`6.21%` false swing stance** / `134` pre-swing ticks → Paralytic Shoe-Aware **`99.35%` acc / `0.0%` false swing stance / `269` pre-swing ticks / `100.0%` heel-lift detection** ([`docs/33`](../../../docs/33-paralytic-shoe-on-robot-foot-sensor-resilience.md)).

## 6. Real-World Foot-Sensor Failure Survival & Zero-Foot-Sensor Fallback (`Rev 6.3`, `docs/35`)

In real clinical deployments, ankle cables, insole FSRs, and footplate load cells are the **#1 field failure item**. `AnkleFootTripleFusion(paralytic_shoe_mode=True)` and [`paralytic_shoe_foot_contact.h`](../../../samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h) add three survival mechanisms:

- **Frayed-Wire Chatter Detector (`PFOOT_FAULT_FSR_CHATTER`):** `≥ 4` jumps with `|ΔF_z| > 60 N` inside a 20-tick rolling window latches `fsr` faulted immediately (prevents `disagree_frames` reset blind spot).
- **Stuck-Value Detector (`PFOOT_FAULT_FSR_STUCK`):** `|ΔF_z| < 0.05 N` for `≥ 40` consecutive ticks while `|shank_gyro_y| > 0.35 rad/s` latches `fsr` faulted even when the frozen value is finite and in-range.
- **`SENSORLESS_UPPER_LEG_FALLBACK` (`foot_sensor_disabled=True` or `fsr` faulted):** Estimates stance/swing purely from **above-ankle sensors**: `p_upper = 0.45·p_fk(Δz_foot) + 0.35·p_sup(|τ_hip|+|τ_knee|) + 0.20·p_sh(shank_gyro_y)`. On mid-walk fault, asserts `hmi_foot_fault_alert = True` and caps `recommended_speed_scale = 0.75×`.
- **Verified MuJoCo/MyoLegs Cable-Snap Test (`t=4.0–4.5 s` chatter → `t ≥ 4.5 s` `0 N` snap):** Legacy blind **`80.11%`** post-fault accuracy → Upper-Leg Fallback **`96.0%` (`+15.9%p`)**, chatter caught in **`8.0 ms`** ([`docs/35`](../../../docs/35-rev63-master-remediation-and-sensorless-foot-fallback.md)).
