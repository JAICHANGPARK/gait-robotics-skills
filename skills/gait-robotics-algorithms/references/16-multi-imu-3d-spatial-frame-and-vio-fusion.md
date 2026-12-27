# Multi-IMU 3D Spatial Frame, `SO(3)` Kinematics, Markley Mean & Layer-1 VIO Fusion

Reference guide for [`scripts/imu_spatial_pose_and_motion_estimator.py`](../scripts/imu_spatial_pose_and_motion_estimator.py). See also [`docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md`](../../../docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md).

## 1. Coordinate & ISB Sign Conventions (`+X` Forward, `+Y` Left, `+Z` Up)

- Hamilton quaternion `[w, x, y, z]`, `R = Rz(yaw) * Ry(pitch) * Rx(roll)`.
- **Pitch around `+Y` (left):**
  - Upward trunk `[0, 0, +L]`: forward lean `+θ` → `pitch_y = +θ`.
  - Downward leg `[0, 0, -L]`: hip flexion `+φ` → `pitch_y = -φ`, knee flexion `+ψ` → `pitch_y = +ψ`, ankle dorsiflexion `+δ` → `pitch_y = -δ`.
- **Roll around `+X` (forward):**
  - Left hip abduction `+α` → `roll_x = +α`; right hip abduction `+α` → `roll_x = -α`.
  - Left ankle inversion `+β` (sole turns medially `-Y`) → `roll_x = -β`; right ankle inversion `+β` (sole turns medially `+Y`) → `roll_x = +β`.

## 2. Core Rigorous Algorithms

1. **Sensor-to-Segment Auto-Calibration (`calibrate_sensor_to_segment` + S2S Helpers):**
   - Static upright gravity vector + deterministic `N×N` symmetric Jacobi PCA (`3×3`).
   - Exact right-multiplication orientation transform: `q_wb = q_ws_raw ⊗ conj(q_sb)` (`apply_sensor_to_segment_orientation`), vector transform `v_b = R_sb · v_s`.
2. **Markley (2007) Exact `SO(3)` Quaternion Averaging (`fuse_redundant_imu_cluster`):**
   - Outlier rejection (3-IMU majority vote / `N≥4` true median geodesic distance) followed by exact principal eigenvector of the `4×4` scatter matrix $M = \frac{1}{N}\sum q_i q_i^T$ (Python & C99 `isf_markley_mean4`).
   - Order-independent, antipodal-invariant (`q ≡ -q`), and globally chordal-L2 optimal.
3. **Exact `SO(3)` Parent→Child Chain & Joint Angle Extractor:**
   - `make_anatomical_pose_quats` composes `pelvis → thigh → shank → foot`; `extract_anatomical_joint_angles` recovers all 10 relative angles to `< 1e-6 rad`.
4. **3D Heel/Toe Geometry, Winter (2009) Foot CoM & True Minimum Foot Clearance (MTC):**
   - Computes `l_heel`, `l_toe`, `r_heel`, `r_toe`; places foot CoM at `50%` heel-to-toe; evaluates swing MTC as `min(heel.z, toe.z, foot.z) - floor_z` (captures plantarflexed foot-drop accurately).
5. **Exact 2D Convex Hull Support Polygon & Signed MoS (`mos_polygon_m`):**
   - Rotates all 4 corners of each active stance foot in 3D, computes Andrew's monotone-chain CCW convex hull, and returns exact signed Euclidean distance from `XCoM` to the polygon boundary.
6. **3-Axis ZARU, World-Frame $\boldsymbol{\omega}_W$ & Sampling-Rate-Invariant Allan-Variance Drift:**
   - Transforms unbiased body gyro into world frame: `omega_w = R_wb * (omega_b - b_b)`.
   - Integrates ARW variance (`arw² · dt`) and bias drift (`bias_rate · dt`) so uncertainty is invariant across `50 Hz` vs `1000 Hz`.
7. **Gimbal-Safe `BMM350` Tilt Compensation & World-North Alignment:**
   - Uses `q_rp = conj(Rz(yaw)) ⊗ q_pelvis` and exact `heading = wrap(atan2(-m_h.y, m_h.x) + mag_world_north_yaw_rad)` with motor-EMI (`|I| > 15 A`), norm (`±20%`), and dip (`±12°`) gates.

## 3. Hardware IMU Topology Presets

| Preset | Physical IMUs | Hardware Mapping | Key Feature |
| :--- | :---: | :--- | :--- |
| `EXO_7IMU_LOGICAL` | `7` | `PelvicHub-8L` (9-axis) + L/R hip (`2`) + L/R knee (`2`) + L/R ankle/foot (`2`) | Direct 7-node mapping (`trunk=None` → pelvis fallback) |
| `EXO_15IMU_REDUNDANT` | `15` | `PelvicHub-8L` (`1`) + `6×` hip `JointRing-6L` (thigh) + `2×` knee + `4×` ankle (shank) + `2×` `FootGRF-4L` (foot) | Markley outlier voting with strict **shank vs. foot** kinematic separation (no cross-joint fusion) |
| `GAITLITE_1IMU_2ENC` | `1` + `2 enc` | `GaitLite-4L` (9-axis) + L/R hip absolute encoders | Reconstructs thigh/shank 3D pose from waist IMU + encoders |

## 4. CLI & Tests

```bash
uv run python skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py --demo --out-dir ./spatial_out
uv run python -m unittest -v skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py
```
