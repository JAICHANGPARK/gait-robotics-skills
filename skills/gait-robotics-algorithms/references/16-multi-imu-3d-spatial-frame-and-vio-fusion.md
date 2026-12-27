# Multi-IMU 3D Spatial Frame, Skeleton, ZARU & Optional Layer-1 VIO Fusion

Reference guide for [`scripts/imu_spatial_pose_and_motion_estimator.py`](../scripts/imu_spatial_pose_and_motion_estimator.py). See also [`docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md`](../../../docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md).

## 1. Coordinate & Sign Convention (ISB / REP-103)

- **World / Body axes:** `+X` forward (anterior), `+Y` left (medial-lateral), `+Z` up (superior), Hamilton quaternion `[w, x, y, z]`.
- **Right-hand rule around `+Y` (left):**
  - Upward trunk `[0, 0, +L]`: forward lean `+θ` → `pitch_y = +θ` (`x' = +L sin θ`).
  - Downward limbs `[0, 0, -L]`: forward flexion `+φ` → `pitch_y = -φ` (`x' = +L sin φ`).

## 2. Core Pipeline Components

1. **Sensor-to-Segment Auto-Calibration (`calibrate_sensor_to_segment`):**
   - Static upright gravity vector gives body `+Z` in sensor coordinates (`z_b_in_s`).
   - Functional flexion/extension gyro samples processed via deterministic symmetric `3×3` Jacobi PCA eigensolver yield the medial-lateral `+Y` axis (`STATIC_PLUS_FUNCTIONAL_PCA`), with automatic fallback to `STATIC_GRAVITY_ONLY` if RMS gyro `< 0.25 rad/s`.
   - Enforces proper rotation (`det(R_sb) > 0.999`, `||R_sbᵀ R_sb − I||_F < 1e-6`).
2. **11-Landmark 3D World Skeleton & Winter (2009) CoM (`reconstruct_world_skeleton`):**
   - Outputs `pelvis`, `trunk`, `l/r_hip`, `l/r_knee`, `l/r_ankle`, `l/r_foot`, and segment-mass-weighted `com` (`HAT=0.678`, `thigh=0.100×2`, `shank=0.0465×2`, `foot=0.0145×2`).
   - Reports swing-foot clearance and double-support closure error; degrades cleanly when trunk (`T8`) IMU is absent.
3. **Stance-Anchored 3D Trajectory, ZARU & Optional Layer-1 VIO (`MultiImuSpatialEstimator`):**
   - Transfers world anchor seamlessly across `DOUBLE_SUPPORT`, `LEFT_FOOT`, `RIGHT_FOOT`, and `PELVIS_FREE` across arbitrary headings and turns.
   - ZARU updates pelvis yaw bias during quiet double support (`||ω|| ≤ 0.04 rad/s`, dwell `≥ 0.25 s`) and pauses yaw-uncertainty growth.
   - Optional Layer-1 RGB-D VIO / UWB updates (`15–30 Hz`) pass strict freshness (`≤ 200 ms`), confidence (`≥ 0.70`), and residual (`≤ 0.75 m`, `≤ 0.50 rad`) gates before applying bounded correction (`α = 0.25`).
4. **Hof (2005) 3D XCoM/MoS & 11-State Motion Classifier:**
   - Projects extrapolated CoM into patient heading frame (`AP/ML`) and classifies `STANDING_STILL`, `LEVEL_WALKING`, `TURNING_LEFT/RIGHT`, `SIT_TO_STAND`, `STAND_TO_SIT`, `LATERAL_SWAY_INSTABILITY`, `FALL_RISK_FORWARD/BACKWARD/LATERAL`, and `FAULT_INVALID_IMU`.
5. **Zero-Heap C99 / C++20 Firmware Export:**
   - Emits `imu_spatial_frame_estimator.h` and `imu_spatial_frame_estimator.hpp` verified under `clang`/`clang++ -Wall -Wextra -Werror`.

## 3. CLI & Tests

```bash
uv run python skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py --demo --out-dir ./spatial_out
uv run python -m unittest -v skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py
```
