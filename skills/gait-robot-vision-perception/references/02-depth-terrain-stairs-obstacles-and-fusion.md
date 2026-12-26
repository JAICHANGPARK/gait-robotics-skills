# Depth-to-3D Terrain, Stair, Obstacle & Control Fusion

## 1. Pinhole Depth Unprojection (IMU Pitch-Stabilized)

For an image of size `W × H`, vertical field-of-view `VFOV`, optical center `(cx, cy)`, focal length `fy = (H / 2) / tan(VFOV / 2)`, and metric optical-axis depth `d` at pixel `(u, v)` (`v = 0` at image top):

```text
y_up = (cy - v) / fy
down_rad = -(cam_pitch_deg + pelvis_pitch_deg) * pi / 180

X_robot = cam_x + d * cos(down_rad) + (d * y_up) * sin(down_rad)
Z_robot = cam_z - d * sin(down_rad) + (d * y_up) * cos(down_rad)
```

Notice that adding live **pelvis IMU pitch** (`pelvis_pitch_deg`) to the nominal mount pitch removes torso oscillation from the reconstructed terrain profile in real time.

## 2. Robust Forward Elevation Profile `Z(x)`

1. Sample the **center corridor band** (`~30%` of image width, covering the robot's stance width + margin).
2. Filter invalid/saturated pixels (`d < 0.25 m` or `d > 3.5 m`). If the valid fraction drops below **`0.25`** (sunlight glare, mirror reflection, or hand occlusion), immediately report `terrain = "unknown"`, `confidence = 0.0`, `fault = "vision_degraded"`.
3. Bin `(X_robot, Z_robot)` into **`0.04 m` forward distance bins** across `X ∈ [0.35, 2.50] m` and compute the **median `Z`** per bin to reject salt-and-pepper stereo noise and flying edge pixels.

## 3. Terrain Classification Rules

| Terrain Class | Primary Signature | Key Extracted Metrics |
| :--- | :--- | :--- |
| `level_walk` | `\|slope_deg\| < 4.5°`, no step jump `≥ 0.09 m` | `slope_deg`, baseline `Z` variance |
| `ramp_ascent` | `slope_deg >= +4.5°`, monotonic smooth rise | `slope_deg`, ramp start distance |
| `ramp_descent` | `slope_deg <= -4.5°`, monotonic smooth drop | `slope_deg`, regenerative braking hint |
| `stair_ascent` | `>= 1` positive plateau jump `+0.10 m to +0.24 m` | `est_riser_m`, `est_tread_m`, `distance_to_first_step_m`, `step_count` |
| `stair_descent` | Negative drop-off `<= -0.10 m` | `est_riser_m`, `distance_to_first_step_m` |
| `floor_obstacle` | Narrow bump `>= 0.05 m` (`width < 0.35 m`) returning to floor | `obstacle_height_m`, `obstacle_distance_m` |

## 4. `VisionTerrainSupervisor` Safety Fusion

Vision **never** directly alters joint torque or instantaneously switches gait controllers. Every candidate classification passes through:

1. **Confidence Floor:** Reject frames with `confidence < 0.80`.
2. **Temporal Hysteresis:** Require **`3` consecutive consistent frames** (`~100 ms` at `30 Hz`) before recommending a terrain mode transition.
3. **Impairment Permission Gate:** For **`complete_sci`** (AIS A/B), transitions into `stair_ascent` or `stair_descent` return `requires_confirm = True` until a therapist or user confirms via button/HUD/voice.
4. **Proximity Obstacle Alert:** Any `floor_obstacle` closer than **`0.70 m`** emits `obstacle_alert = True` and holds cadence/requests safe stop.
5. **Dropout Watchdog (`> 200 ms`):** If `frame_age_ms > 200.0` or `fault == "vision_degraded"`, latch `fallback_active = True`, `source = "imu_fsr_nominal"`, and keep the robot safely in its current nominal gait using **Layer 0 IMU + foot FSR** signals.
