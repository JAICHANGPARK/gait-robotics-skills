# 14 — Clinical Master FSM, Turning/Backward, Trip/Slip/Fall Recovery, Clonus Suppression & Anthropometry Propagation

Reference specification for [`scripts/clinical_fsm_turning_and_recovery_controller.py`](../scripts/clinical_fsm_turning_and_recovery_controller.py) (`v1.42.0`).

## 1. Clinical Master FSM & Priority Arbiter

Command-source priority (strict preemption):

| Priority | Source | Allowed Authority |
| :---: | :--- | :--- |
| **4 (Highest)** | `HW_ESTOP` | Immediately latches `ESTOP_LATCHED` from any state; zero-torque/STO disconnect. |
| **3** | `THERAPIST_PENDANT` | Full clinical authority; **only** source allowed to clear `ESTOP_LATCHED` (requires `sto_ok=True`, resets to `SEATED`). |
| **2** | `CRUTCH_UI` | Locomotion start/stop/turn switches when `calibrated=True`, `double_stance=True`, and speed gates pass. |
| **1 (Lowest)** | `BLE_APP` | Telemetry & safe E-Stop trigger only; direct locomotion / `STAND_PREP` commands blocked by default (`allow_ble_locomotion=False`). |

### Safety-Guarded Transitions (IEC 80601-2-78)
- **Uncalibrated Sit-to-Stand Block:** `SEATED -> STAND_PREP -> STANDING` requires `calibrated=True`.
- **No Direct Locomotion-to-Seated/OFF Jump:** Must decelerate to `STANDING` (`double_stance=True`, `|v_com| <= 0.08 m/s`) first.
- **Mode-Switch Gate:** Locomotion switches (`WALK_FORWARD`, `TURN_LEFT/RIGHT`, `PIVOT_LEFT/RIGHT`, `WALK_BACKWARD`, `STAIR_RAMP`) require `double_stance=True` and `|v_com| <= 0.15 m/s`.
- **Emergency Preemption:** `TRIP_SLIP_RECOVERY` and `FALL_MITIGATION` preempt immediately; exiting requires `double_stance=True` and `|v_com| <= 0.08 m/s`.

## 2. Turning & Backward Stepping Kinematics

| Mode | Stride / Yaw Law | Safety Constraints |
| :--- | :--- | :--- |
| **`curved_left` / `curved_right`** | `L_outer = L_nom * (R + W/2) / R`, `L_inner = L_nom * max(0.35, (R - W/2) / R)` | Centripetal lateral ZMP shift `dy = (v²/R)(z_c/g)` clamped to stance margin; hip yaw `L_nom / R`. |
| **`pivot_left` / `pivot_right`** | Sagittal stride `0.0 m`, maintain `pelvis_width_m` stance | Hip yaw step clamped `<= 20 deg`; toe clearance `+0.010 m`. |
| **`backward`** | Negative sagittal stride clamped `<= 0.30 m` (`<= 1.15 * foot_len_m`) | Speed capped `<= 0.45 m/s`; toe clearance `+0.015 m`; extra ankle DF `+0.08 rad`. |

## 3. Foot-Drag Prevention & Trip/Slip/Fall Recovery Hierarchy

Builds directly on existing foot-drag prevention in [`scripts/swing_clearance_and_sts_controller.py`](../scripts/swing_clearance_and_sts_controller.py) (exact sagittal FK `compute_toe_clearance_m`, `target_clearance_m=0.042 m`, `drag_alarm_m=0.015 m`, pre-swing unloading gate `GRF_swing < 10% BW & stance > 70% BW`, 1st-order DOB spastic drag estimator, C1 triple-flexion clearance boost, MAS 4 spasm-yield guard):

1. **`FALL_MITIGATION`** (highest): `|pitch| > 0.48 rad`, `|roll| > 0.35 rad`, or `icp_margin < -0.18 m` → viscous squat-arrest damping scaled by `mass_kg / 75.0`, zero propulsion.
2. **`SLIP_BRAKE`**: `|v_slip| > 0.25 m/s` → stance hip/knee damping arrest + swing fast touchdown.
3. **`TRIP_ELEVATING`** (Eng et al., 1994): early swing (`< 0.45`) with decel `> 18 m/s²` or `toe_clearance < 0.015 m` → extra hip/knee flexion + ankle DF (`+0.045 m` target clearance).
4. **`TRIP_LOWERING`** (Eng et al., 1994): late swing (`>= 0.45`) with decel `> 18 m/s²` or `toe_clearance < 0.015 m` → fast controlled touchdown and contralateral recovery step.

## 4. `5–8 Hz` Clonus Biquad Notch & sEMG `MDF` Fatigue-Adaptive AAN

- **RBJ 2nd-order Notch (DF-II Transposed):** `f0 = 6.5 Hz`, `Q = 2.0`, `fs = 200.0 Hz` → **`>= 12 dB` attenuation at `6.5 Hz`**, `<= 1.5 dB` loss at `1.0 Hz` gait fundamental.
- **Clonus RMS Damping:** exponential moving RMS on band-rejected residual `(x - y_notch)`; adds viscous damping when exceeding threshold.
- **sEMG `MDF` Fatigue Tracking (De Luca 1984):** `FI = clamp((MDF_base - MDF_cur) / (0.35 * MDF_base), 0, 1)`; smoothly scales AAN multiplier `1.0 -> 1.35x` with `0.25/s` rate limit.

## 5. Online ICP Footstep Replanner & Treadmill/BWS Adapter

- **Online ICP Replan (Pratt et al., 2006):** clamps landing point to anthropometric reach `0.78 * (thigh_len_m + shank_len_m)` and outputs a C2 quintic swing spline `(x_sw, z_sw)`.
- **Treadmill / Overground + BWS:** `v_eff = belt_speed + v_com_rel` (treadmill), stance torque scale `clamp(1 - bws_pct / 100, 0.40, 1.00)`, swing compensation preserved at `1.0`.

## 6. Anthropometry Propagation Across Skills #1–#3

| Skill | File | Anthropometry Support Added in `v1.42.0` |
| :--- | :--- | :--- |
| **#1** | `balance_and_mpc.py` | `zmp_bounds_from_foot(foot_len_m, foot_width_m, pelvis_width_m, safety_margin_m)` + CLI flags |
| **#2** | `active_leg_dynamics_ctc.py` | `PlanarLeg2DOF.from_anthropometry(mass_kg, thigh_len_m, shank_len_m, foot_len_m)` (Winter 2009) + CLI flags |
| **#2** | `active_controller_codegen.py` | `scale_spec_for_anthropometry(base_spec, mass_kg, thigh_len_m, shank_len_m, foot_len_m)` + CLI flags |
| **#3** | `ros2_package_generator.py` | `anthropometry:` YAML block (`patient_mass_kg`, `thigh_len_m`, `shank_len_m`, `foot_len_m`, `foot_width_m`, `ankle_height_m`, `pelvis_width_m`) in `config/controllers.yaml` + CLI flags |

## 7. Zero-Heap Embedded Headers

`export_cpp20_and_c99_headers(out_dir)` generates warning-clean (`-Wall -Wextra -Werror`) zero-heap:
- `gait_master_fsm_and_recovery.h` (ISO C99, `static inline`)
- `gait_master_fsm_and_recovery.hpp` (C++20, `noexcept`, `constexpr`)
