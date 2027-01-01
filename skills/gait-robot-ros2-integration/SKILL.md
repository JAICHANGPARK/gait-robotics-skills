---
name: gait-robot-ros2-integration
description: >-
  Scaffolds, configures, and validates ROS 2 (Jazzy/Humble) software stacks for
  lower-limb rehabilitation and assistive gait robots. Covers ros2_control
  SystemInterface and ControllerInterface, pluginlib registration, 1 kHz
  RT-PREEMPT/SCHED_FIFO determinism with realtime_tools, <ros2_control>
  URDF/Xacro, TF2 REP-103 trees, Gazebo Harmonic/MuJoCo/Isaac Sim bridges,
  custom .msg/.srv interfaces, diagnostic_updater health checks, and rosbag2
  MCAP clinical logging. Use when building or integrating gait robots with ROS 2.
  KO: ROS 2 패키지, ros2_control, QoS, URDF 연동.
---

# Gait Robot ROS 2 Integration (`ros2_control`)

Production **ROS 2 Jazzy / Humble** integration runbook connecting the algorithms, CAD/URDF assets, active control code, electronics buses, and clinical V&V layers of the full-stack suite.

## 1. ROS 2 Target Stack Matrix

| Deployment Target | Hardware Interface Plugin | Real-Time Bus & Host | Logging & Diagnostics |
| :--- | :--- | :--- | :--- |
| **Simulation Bring-up** (CI / Dev) | `mock_components/GenericSystem`, `gz_ros2_control`, or `mujoco_ros2_control` | Standard Linux (`use_mock_hardware:=true`) | RViz2 + TF2 + `rosbag2` MCAP |
| **Lightweight Wearable Host** (`< 3 kg`, 2–4 DOF) | `gait_exo_ros2_control/GaitExoHardwareInterface` (dual CAN-FD hook) | Compact Linux SBC + STM32G4/H7 slaves @ `1 kHz` | `SensorDataQoS` + BLE gateway + `diagnostic_updater` |
| **Complete-SCI Clinical Host** (6–12 DOF) | `gait_exo_ros2_control/GaitExoHardwareInterface` (EtherCAT hook) | **`PREEMPT_RT`**, `SCHED_FIFO`, `mlockall`, `1 kHz` | Mandatory `rosbag2` MCAP + lifecycle watchdog |

## 2. Five-Step ROS 2 Integration Workflow

1. **Export REP-103 URDF with `<ros2_control>`**
   - Run `../gait-robot-design-blender/scripts/urdf_mjcf_exporter.py --ros2-control` (or use the generated `urdf/gait_exo.ros2_control.xacro` macro) ensuring all 6 bilateral hip/knee/ankle joints share identical names and REP-103 axes (`hip/ankle: 0 -1 0`, `knee: 0 1 0`).

2. **Scaffold `ament_cmake` C++20 Package (+ Gazebo Sim)**
   - Run `scripts/ros2_package_generator.py --mode incomplete_qdd|complete_sci --out-dir <ws/src/gait_exo_ros2_control>` to generate 15 files: `package.xml`, `CMakeLists.txt`, `gait_exo_plugins.xml`, zero-heap `core_math.hpp`, `SystemInterface`, `ControllerInterface`, `controllers.yaml`, `bringup.launch.py`, `worlds/gait_lab.sdf` (`1 kHz` ODE + `5°` rehab ramp), `launch/gazebo_sim.launch.py` (`gz_ros2_control`), and custom `.msg`/`.srv`.

3. **Wire Real-Time Hardware & Active Control**
   - `GaitExoHardwareInterface::read()` and `write()` ship with real zero-heap C++20 `crc16_ccitt()`, `pack_joint_cmd_frame()` (`16 B`), `unpack_joint_fb_frame()` (`24 B`), `seq_gap_count_`, and stale-feedback fallback (`kWatchdogTimeoutS = 0.008`) matching the 2-tier bus architecture in [`docs/10-joint-to-central-sensor-bus-architecture.md`](../../docs/10-joint-to-central-sensor-bus-architecture.md) and [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md) (`joint_central_bus_architect.py`). Keep `update()` strictly non-blocking and heap-free using `realtime_tools::RealtimeBuffer` and `RealtimePublisher`. Read [01-ros2-control-architecture-and-realtime.md](./references/01-ros2-control-architecture-and-realtime.md).

4. **Configure Sim Bridges, TF2, Interfaces & MCAP**
   - Align `world → odom → pelvis → {left,right}_{thigh,shank,foot}` TF2 frames, Gazebo Harmonic / MuJoCo / Isaac Sim bridges, `GaitTelemetry.msg` / `SetAssistMode.srv`, `diagnostic_updater`, and `rosbag2 --storage mcap`. Read [02-urdf-xacro-sim-bridges-and-tf2.md](./references/02-urdf-xacro-sim-bridges-and-tf2.md) and [03-ros2-interfaces-diagnostics-and-logging.md](./references/03-ros2-interfaces-diagnostics-and-logging.md).

5. **Validate Cross-File Consistency & Compile C++20 Core**
   - Run `scripts/ros2_qos_and_urdf_validator.py --demo` (or pass `--pkg-dir <path>`) to verify XML/Xacro/YAML joint parity, `update_rate: 1000`, Python launch syntax, and clean `clang++ -std=c++20 -Wall -Wextra -Werror` compilation + execution of `core_math.hpp`.

## 3. Reference Index (Progressive Disclosure)

- [references/01-ros2-control-architecture-and-realtime.md](./references/01-ros2-control-architecture-and-realtime.md) — `SystemInterface`/`ControllerInterface`, `PREEMPT_RT`/`SCHED_FIFO`, `realtime_tools`, lifecycle fallbacks, DDS QoS.
- [references/02-urdf-xacro-sim-bridges-and-tf2.md](./references/02-urdf-xacro-sim-bridges-and-tf2.md) — `<ros2_control>` Xacro, TF2 REP-103 tree, Gazebo Harmonic / MuJoCo / Isaac Sim bridges.
- [references/03-ros2-interfaces-diagnostics-and-logging.md](./references/03-ros2-interfaces-diagnostics-and-logging.md) — Custom `GaitTelemetry.msg` / `SetAssistMode.srv`, `diagnostic_updater`, `rosbag2` MCAP clinical workflow.

## 4. Executable Verification & Generator Scripts

All scripts use **Python 3 standard library only** (no ROS 2 installation required to generate or validate packages).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/ros2_package_generator.py](./scripts/ros2_package_generator.py) | Generates full `colcon`-ready `ament_cmake` C++20 `ros2_control` package with `crc16_ccitt` `16B/24B` `read()`/`write()` codecs & `anthropometry:` YAML block (`--mass/--thigh-len/--shank-len/--foot-len/--foot-width/--ankle-height/--pelvis-width`) | `uv run python scripts/ros2_package_generator.py --demo` |
| [scripts/ros2_qos_and_urdf_validator.py](./scripts/ros2_qos_and_urdf_validator.py) | Validates XML/Xacro/YAML joint parity, launch AST, and live `clang++` C++20 core | `uv run python scripts/ros2_qos_and_urdf_validator.py --demo` |
| [scripts/test_ros2_integration.py](./scripts/test_ros2_integration.py) | Unit tests across both `incomplete_qdd` and `complete_sci` generated packages | `uv run python -m unittest -v scripts/test_ros2_integration.py` |

## 5. ROS 2 Real-Time & Safety Checklist

- [ ] **Real-Time Build:** Build with `colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release` on target robot.
- [ ] **RT Threading:** Enable `SCHED_FIFO` (prio 80–90) + `mlockall` on `controller_manager` under `PREEMPT_RT`.
- [ ] **Zero Allocation in `update()`:** No `new`/`malloc`, `std::cout`, mutex locking, or blocking service calls inside 1 kHz loops.
- [ ] **Lifecycle Fallback:** `on_deactivate()` / `on_error()` commands holding brake/damped fallback (complete SCI) or compliant release (incomplete paralysis).
- [ ] **QoS Split:** `SensorDataQoS` (`BEST_EFFORT`, `KEEP_LAST(1)`) for high-rate telemetry; `RELIABLE` + `TRANSIENT_LOCAL` for mode/safety commands.
- [ ] **Joint Parity:** Identical 6 joint names across URDF, `<ros2_control>`, `controllers.yaml`, and firmware bus mapping.
