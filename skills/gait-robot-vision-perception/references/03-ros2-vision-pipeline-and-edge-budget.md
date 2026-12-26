# ROS 2 Vision Pipeline, Gazebo Sim Bridge & Edge Compute Budget

## 1. ROS 2 Jazzy / Humble Topic & QoS Design

| Topic | Message Type | Rate | QoS Profile | Notes |
| :--- | :--- | :---: | :--- | :--- |
| `/camera/image_raw` | `sensor_msgs/msg/Image` | `30 Hz` | `BestEffort`, `KeepLast(1)` | Onboard RGB preview (optional in prod) |
| `/camera/depth_image` | `sensor_msgs/msg/Image` | `30 Hz` | `BestEffort`, `KeepLast(1)` | `32FC1` meters or `16UC1` millimeters |
| `/camera/camera_info` | `sensor_msgs/msg/CameraInfo` | `30 Hz` | `BestEffort`, `KeepLast(1)` | Intrinsics (`fx, fy, cx, cy`) |
| `/perception/terrain_hint` | `std_msgs/msg/String` (JSON) | `15–30 Hz` | `Reliable`, `KeepLast(5)` | Bounded Layer 1 terrain hint only |

> **Never** use `Reliable` + deep queues for high-bandwidth camera frames — late frames cause stale-depth phase lag. Always pair `BestEffort` + `KeepLast(1)` with a **monotonic timestamp watchdog (`> 200 ms`)**.

## 2. Gazebo Sim `rgbd_camera` + `ros_gz_bridge`

When `urdf_mjcf_exporter.py --include-camera --ros2-control` and `ros2_package_generator.py --include-vision` are enabled:

- Gazebo publishes `gz.msgs.Image` and `gz.msgs.CameraInfo` from `ego_rgbd_cam`.
- `ros_gz_bridge` maps those topics to `/camera/image_raw`, `/camera/depth_image`, and `/camera/camera_info`.
- The Layer 1 terrain node publishes **bounded terrain hints** to the `ros2_control` supervisory service — keeping the `1 kHz` C++20 `GaitActiveController` completely decoupled from image processing.

## 3. Edge Compute Latency & Thermal Budget (`30 Hz` = `33.3 ms` Period)

| Target Platform | Depth Rectify | Unproject + Terrain | Optional Lightweight CNN | Total | Headroom | Power |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Jetson Orin Nano (15 W)** | `2.0 ms` | `2.5 ms` | `6.5 ms` | **`11.0 ms`** | `67%` | `~9–12 W` |
| **Raspberry Pi 5 (CPU)** | `5.0 ms` | `6.0 ms` | `N/A (geometry only)` | **`11.0 ms`** | `67%` | `~6 W` |
| **STM32N6 NPU (Low-Power)** | `3.0 ms` | `4.0 ms` | `8.0 ms` | **`15.0 ms`** | `55%` | `~1.5–2.5 W` |

For lightweight `< 3 kg` daily wearables, **geometry-only depth binning + ToF/passive stereo** eliminates GPU thermal load and extends battery runtime by `25–40%`.

## 4. Clinical Privacy, Cybersecurity & Regulatory Notes

- Process frames **locally on-device**; zero cloud video streaming.
- Apply **IEC 62304** software lifecycle classification to Layer 1 perception code if its output modifies gait mode selection.
- Run **ISO 14971** risk analysis covering glare/mirror depth holes, glass stairs, loose camera brackets, and USB disconnects.
