---
name: gait-robot-vision-perception
description: >-
  Designs and integrates onboard camera and vision perception systems (RGB-D,
  stereo, ToF) for lower-limb gait-rehabilitation exoskeletons and lightweight
  assistive wearables. Covers sensor selection, mounting geometry, REP-103
  optical frames, IMU-stabilized pinhole depth unprojection, terrain look-ahead
  (level walk, ramp ascent/descent, stair riser/tread detection, floor obstacle
  clearance), hysteresis-guarded vision-to-control fusion with IMU/FSR dropout
  fallback, ROS 2 sensor_msgs / Gazebo Sim rgbd_camera bridging, edge compute
  budgets, and downward-pitch privacy-by-design. Use when adding cameras,
  depth sensors, computer vision, stair/ramp recognition, or obstacle
  avoidance to gait robots.
  KO: 카메라 비전, RGB-D, 계단/경사로 인식, 지형 인식.
---

# Gait Robot Vision & Camera Perception (Onboard RGB-D / Stereo / ToF)

Engineering runbook for adding **onboard cameras and metric depth perception** to lower-limb rehabilitation robots and daily-life walking wearables alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-ros2-integration](../gait-robot-ros2-integration/SKILL.md), [gait-robot-ai-llm-integration](../gait-robot-ai-llm-integration/SKILL.md), and [gait-robot-validation-regulatory](../gait-robot-validation-regulatory/SKILL.md).

> **Hard Safety & Privacy Invariant:** Cameras and vision perception live strictly in **Layer 1 (`15–30 Hz`)** and **NEVER** output raw motor torques (`Nm`) or sit inside the `1 kHz` real-time loop. Every vision-suggested terrain transition passes through hysteresis (`≥ 3` consistent frames), confidence gating (`≥ 0.80`), IMU/FSR cross-checking, and `complete_sci` stair confirmation. On glare, occlusion, or stale frames (`> 200 ms`), the supervisor falls back seamlessly to **Layer 0 IMU + foot FSR nominal gait**. Mount cameras pitched downward (`-30°` to `-45°`) so bystander faces remain out of frame (**privacy-by-design**).

## 1. Camera Selection Matrix

| Preset | Technology | HFOV × VFOV | Resolution @ Rate | Range | Power | Mass | Best Fit |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `realsense_d435i` | Active IR Stereo + IMU | `87° × 58°` | `640×480 @ 30 Hz` | `0.3–4.0 m` | `2.5 W` | `72 g` | Clinical 12-DOF indoor/clinic labs |
| `oak_d_lite` | Passive Stereo + Edge VPU | `73° × 58°` | `640×400 @ 30 Hz` | `0.2–4.5 m` | `2.2 W` | `61 g` | Onboard Edge AI offload |
| `zed_mini` | Wide Passive Stereo + IMU | `90° × 60°` | `672×376 @ 30 Hz` | `0.15–6.0 m` | `1.9 W` | `63 g` | Outdoor / sunlit ramps & stairs |
| `tof_pmd` | Solid-State ToF | `62° × 45°` | `224×171 @ 30 Hz` | `0.1–3.0 m` | `1.4 W` | `42 g` | Ultra-light `< 3 kg` daily wearables |

## 2. Mount Position Trade-Offs

| Mount | Approx. Height (`1.72 m` user) | Default Pitch | Blind Zone | Strength | Trade-Off |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `pelvis_front` | `~0.92 m` | `-35°` | Short | Low sway, protected by frame, sees feet + 2–3 strides | Slight occlusion from thighs during steep flexion |
| `chest_sternum` | `~1.24 m` | `-40°` | Medium | Wide obstacle & stair-landing look-ahead | Higher pitch motion, stricter privacy angle check |
| `shank_anterior` | `~0.48 m` | `-30°` | Very short | Direct curb / riser edge precision | High impact shock & leg-swing motion blur |

## 3. Five-Step Vision Integration Workflow

1. **Select Camera, Mount & Privacy Angle**
   - Run `scripts/camera_mount_and_fov_designer.py --preset realsense_d435i --mount pelvis_front --pitch-deg -35 --height 1.72 --emit-xml`.
   - Verify `bystander_face_privacy_ok == true`, `near_blind_zone_m < 0.70 m`, and `visible_strides_ahead >= 2.0`. Read [01-camera-selection-mounting-and-calibration.md](./references/01-camera-selection-mounting-and-calibration.md).

2. **Embed Camera Frame in URDF / Gazebo Sim / MuJoCo MJCF**
   - Pass `--include-camera --camera-mount pelvis_front` (and optionally `--terrain stairs`) to `urdf_mjcf_exporter.py` to generate exact optical frames (`rpy="-1.5708 0 -1.5708"`), Gazebo `rgbd_camera` sensors, and MuJoCo `<camera name="ego_rgbd_cam">`.

3. **Run Depth-to-3D Terrain & Obstacle Analysis**
   - Execute `scripts/vision_terrain_analyzer.py --demo` to validate all 7 scenes (`level_walk`, `ramp_ascent`, `ramp_descent`, `stair_ascent`, `stair_descent`, `floor_obstacle`, `glare_dropout`).
   - Fuse IMU pitch/roll compensation into depth unprojection so pelvic sway does not create false slope changes. Read [02-depth-terrain-stairs-obstacles-and-fusion.md](./references/02-depth-terrain-stairs-obstacles-and-fusion.md).

4. **Guard Vision Decisions with `VisionTerrainSupervisor`**
   - Require `confidence >= 0.80`, `hysteresis_frames >= 3`, `frame_age_ms <= 200.0`, obstacle stop warning `< 0.70 m`, and explicit confirmation (`requires_confirm = true`) before `complete_sci` stair transitions.

5. **Wire ROS 2 `sensor_msgs` & Edge Compute Budget**
   - Pass `--include-vision` to `ros2_package_generator.py` to emit `config/vision_perception.yaml`, `sensor_msgs` / `image_transport` dependencies, and `ros_gz_bridge` RGB-D topics. Read [03-ros2-vision-pipeline-and-edge-budget.md](./references/03-ros2-vision-pipeline-and-edge-budget.md).

## 4. Reference Index (Progressive Disclosure)

- [references/01-camera-selection-mounting-and-calibration.md](./references/01-camera-selection-mounting-and-calibration.md) — Stereo/IR/ToF physics, optical frames, IMU extrinsics, shock isolation, EMI harness, privacy tilt.
- [references/02-depth-terrain-stairs-obstacles-and-fusion.md](./references/02-depth-terrain-stairs-obstacles-and-fusion.md) — Pinhole unprojection, slope regression, stair riser/tread extraction, obstacle MTC, hysteresis & dropout fallback.
- [references/03-ros2-vision-pipeline-and-edge-budget.md](./references/03-ros2-vision-pipeline-and-edge-budget.md) — ROS 2 `BestEffort` QoS, Gazebo RGB-D bridge, 30 Hz edge latency budget, HIPAA/PIPA/IEC 62304 compliance.
- **Layer-1 VIO → Multi-IMU 3D Spatial Frame Fusion:** Feed bounded `15–30 Hz` RGB-D VIO pose updates `(pos_world_m, yaw_rad, age_ms, confidence)` into [`../gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py`](../gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py) (see [`../../docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md`](../../docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md)). Stale (`> 200 ms`), low-confidence (`< 0.70`), and outlier (`> 0.75 m` / `> 0.50 rad`) updates are rejected automatically, falling back to pure-IMU local frame tracking.

## 5. Executable Scripts

All scripts use **Python 3 standard library only** (zero ML/OpenCV dependencies required).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/camera_mount_and_fov_designer.py](./scripts/camera_mount_and_fov_designer.py) | Camera FOV, blind-zone, motion-blur, bystander privacy calculator + URDF/MJCF XML emitter | `uv run python scripts/camera_mount_and_fov_designer.py --demo` |
| [scripts/vision_terrain_analyzer.py](./scripts/vision_terrain_analyzer.py) | Pinhole depth unprojection, terrain/stair/obstacle detector, 7 synthetic scenes & `VisionTerrainSupervisor` | `uv run python scripts/vision_terrain_analyzer.py --demo` |
| [scripts/test_vision_perception.py](./scripts/test_vision_perception.py) | Unit tests for FOV/privacy, XML validity, 7 terrain scenes, hysteresis, stair confirm & dropout fallback | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |

## 6. Hard Vision Safety & Privacy Checklist

- [ ] **Layer 1 Only:** Zero raw motor torque (`Nm`) commands generated from camera pixels or depth maps.
- [ ] **Optical Frame Verified:** ROS optical frame (`Z` forward, `X` right, `Y` down) matches `rpy="-1.5708 0 -1.5708"`; MuJoCo `<camera>` matches `xyaxes`.
- [ ] **Hysteresis & Dropout Fallback:** `>= 3` consistent frames required to switch terrain; stale frames (`> 200 ms`) or glare (`valid_ratio < 0.25`) revert to IMU + FSR nominal gait.
- [ ] **Stair Confirmation Gate:** `complete_sci` requires clinician/user confirmation before entering `stair_ascent` or `stair_descent`.
- [ ] **Privacy-by-Design:** Downward pitch keeps bystander faces out of frame (`top_ray_z_at_2m < 1.45 m`); process depth frames on-device and **never** upload raw video of bystanders or patients.
- [ ] **Regulatory Disclaimer:** Generated camera specs, vision algorithms, and simulations are for **research, education, simulation, and prototyping only** — clinical vision-guided exoskeletons require formal **IEC 62304 / ISO 14971 / IEC 80601-2-78** validation prior to human use.
