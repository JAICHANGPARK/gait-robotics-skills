# Pelvic-Driven Gait Intent & Distributed Multi-IMU Fusion (`v1.49.0`)

Reference guide for [`scripts/pelvic_and_multi_imu_gait_controller.py`](../scripts/pelvic_and_multi_imu_gait_controller.py). See also [`docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md`](../../../docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md).

## 1. Why Pelvic-Driven Patients Need Multi-IMU Control

Many impaired walkers (hemiparetic stroke, incomplete/complete SCI, neuromuscular weakness) initiate steps and clear the ground using **active pelvic pitch, lateral weight shift, obliquity (hip-hiking), and yaw rotation**. Purely corrective pelvic PD loops fight these cues unless gated by intent and distributed segment IMUs (`15× ICM-42688-P` in `EXO-12DOF`).

## 2. Four Core Algorithms

1. **Trunk vs. Pelvis Separation (`separate_trunk_and_pelvis`):**
   - Computes $q_{\text{lumbar}} = q_{\text{pelvis,S1}}^{-1} \otimes q_{\text{backpack,T8}}$ when both a sacrum (`PelvicHub-8L`) IMU and upper-backpack IMU are present.
   - Single-IMU fallback flags `single_imu_lumbar_uncertainty = True` and applies `0.85×` conservative gain scaling.
2. **Pelvic-Driven Step Intent Trigger (`PelvicIntentTrigger`):**
   - Triggers `STEP_INTENT_LEFT` / `STEP_INTENT_RIGHT` when forward pelvic tilt (`≥ 4.0°`), lateral roll toward stance (`|roll| ≥ 3.0°`), and stance GRF ratio (`≥ 0.58`) hold for `≥ 80 ms` (`450 ms` refractory lockout).
   - Drops `pelvic_compliance_scale` to `0.25` for `250 ms` so the pelvic stabilizer yields instead of fighting step initiation.
3. **Hip-Hiking & Circumduction Compensation (`PelvicCompensationController`):**
   - During swing (`0.62 ≤ φ ≤ 0.90`), maps excessive swing-side hip-hiking (`6.5°–12.0°`), pelvic yaw (`10°–18°`), or thigh abduction (`8°–15°`) into C1-smooth clearance boosts (`Δτ_hip ≤ 22 Nm`, `Δτ_knee ≤ 18 Nm`, `Δτ_ankle ≤ 12 Nm`, slew `≤ 350 Nm/s`) while lowering pelvic PD stiffness (`anti_fight_pelvic_pd_scale`).
4. **Distributed Joint-IMU Fusion (`DistributedJointImuFusion`):**
   - Computes relative `SO(3)` joint pitch angles across adjacent segment IMUs and cross-checks against encoders (`> 6.0°` for `≥ 50 ms` → `ENCODER_IMU_MISMATCH`, IMU fallback, `0.40×` torque cap).
   - Computes true **world-frame gravity compensation** using world-frame thigh/shank IMU pitch, eliminating feedforward error when the pelvis tilts `10°–20°`.

## 3. CLI & Zero-Heap Firmware Export

```bash
uv run python skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py --demo --out-dir ./pelvic_out
uv run python -m unittest -v skills/gait-robotics-algorithms/scripts/test_pelvic_and_multi_imu_controller.py
```
