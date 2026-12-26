# Camera Selection, Mounting Geometry & Calibration

## 1. Depth Sensing Modalities for Gait Robots

| Modality | Mechanism | Outdoor Sunlight | Dark / Low Texture | Power | Key Risk |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Active IR Stereo** (e.g., D435i) | Projected IR dot pattern + dual IR stereo | Fair (IR washes out > 2 m in direct sun) | Excellent | `~2.5 W` | Reflective hospital floors / glass walls cause holes |
| **Passive Stereo** (e.g., ZED Mini, OAK-D) | Visible RGB disparity matching | Excellent | Poor without lighting | `~1.9–2.2 W` | Blank white corridors degrade disparity |
| **Time-of-Flight (ToF)** (e.g., PMD) | Phase-shift modulated IR light | Poor–Fair | Excellent | `~1.4 W` | Multi-path bounce on glossy tiles, lower resolution |

**Recommendation:** For indoor rehabilitation clinics, **Active IR Stereo** (`realsense_d435i`) gives crisp metric edges on tiled stairs. For outdoor community ambulation, **Wide Passive Stereo** (`zed_mini` or `oak_d_lite`) resists solar IR saturation.

## 2. Coordinate Frames (REP-103 vs Optical Frame vs MuJoCo)

- **Robot base / `pelvis` (REP-103):** `+X` forward, `+Y` left, `+Z` up.
- **ROS Optical Frame (`ego_rgbd_cam_optical_frame`):** `+Z` forward (along optical axis), `+X` right, `+Y` down.
  - Transform from camera link (REP-103, pitched downward by `θ` around `+Y`): apply `rpy="-1.5708 0 -1.5708"`.
- **MuJoCo `<camera>`:** looks along local `-Z`, `+X` right, `+Y` up.
  - For a camera pitched downward by `θ = 35°` facing `+X`:
    - Local `+X_cam` = `(0, -1, 0)` (robot right)
    - Local `+Y_cam` = `(sin 35°, 0, cos 35°)` = `(0.5736, 0, 0.8192)` (robot forward-up)
    - Local `-Z_cam` = `X_cam × Y_cam` reversed = `(cos 35°, 0, -sin 35°)` (robot forward-down)
    - XML: `xyaxes="0 -1 0 0.5736 0 0.8192"`.

## 3. Extrinsic Calibration & Vibration Isolation

1. **Camera-to-Pelvis IMU Extrinsics:** Measure rigid mount lever-arm `(x, y, z)` and pitch/roll offset to `< 1.0°` using a checkerboard/ChArUco target. Uncalibrated `2°` pitch error causes `~0.05 m` height error at `1.5 m` ahead — enough to trigger false curb alerts!
2. **Mechanical Shock Isolation:** Heel-strike impulses reach `3–6 g` on the shank and `1–2 g` on the pelvis. Use elastomer standoffs tuned above gait sway (`> 10 Hz` transmissibility roll-off) without introducing low-frequency pitch bounce.
3. **Electrical Harness & EMI:** Route shielded USB 3.2 (with locking screws), MIPI-CSI coax, or GMSL2 away from `48 V` BLDC phase cables (`≥ 30 mm` separation or grounded braid barrier). Include inline TVS ESD protection and strain relief across waist/hip flex points (`≥ 8× OD` bend radius).

## 4. Privacy-by-Design Mounting

- Set downward pitch between **`-30°` and `-45°`** so the camera's **uppermost vertical ray** stays below **`1.45 m` at `2.0 m` distance** (bystander waist/torso height, keeping faces out of frame).
- Store **ephemeral metric depth arrays only** in RAM; disable video recording by default for clinical compliance (HIPAA / PIPA / GDPR).
