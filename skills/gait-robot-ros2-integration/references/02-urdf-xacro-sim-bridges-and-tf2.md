# 02. `<ros2_control>` URDF/Xacro · TF2 · 시뮬레이터 브리지

하나의 REP-103 URDF/Xacro 설명 파일에서 **`use_mock_hardware`**, **Gazebo Harmonic**, **MuJoCo**, **실물 CAN-FD/EtherCAT**을 매끄럽게 전환하는 패턴입니다.

---

## 1. `<ros2_control>` Xacro 하드웨어 플러그인 스위칭

```xml
<ros2_control name="GaitExoSystem" type="system">
  <hardware>
    <xacro:if value="$(arg use_mock_hardware)">
      <plugin>mock_components/GenericSystem</plugin>
    </xacro:if>
    <xacro:unless value="$(arg use_mock_hardware)">
      <plugin>gait_exo_ros2_control/GaitExoHardwareInterface</plugin>
      <param name="mode">$(arg mode)</param>
      <param name="bus_type">$(arg bus_type)</param>
    </xacro:unless>
  </hardware>
  <joint name="left_hip_pitch">
    <command_interface name="effort">
      <param name="min">-35.0</param>
      <param name="max">35.0</param>
    </command_interface>
    <state_interface name="position"/>
    <state_interface name="velocity"/>
    <state_interface name="effort"/>
  </joint>
</ros2_control>
```

---

## 2. REP-103 `TF2` 트리 구조

```text
world
 └── odom (IMU + 오도메트리 / 시각 추적)
      └── pelvis (base_link)
           ├── left_thigh  (left_hip_pitch,  axis: 0 -1 0)
           │    └── left_shank  (left_knee_pitch,  axis: 0  1 0)
           │         └── left_foot  (left_ankle_pitch, axis: 0 -1 0)
           └── right_thigh (right_hip_pitch, axis: 0 -1 0)
                └── right_shank (right_knee_pitch,  axis: 0  1 0)
                     └── right_foot (right_ankle_pitch, axis: 0 -1 0)
```

---

## 3. 시뮬레이터별 ROS 2 브리지 선택

| 시뮬레이터 | 권장 연동 방식 | 강점 / 주 용도 |
| :--- | :--- | :--- |
| **Gazebo Harmonic** | `gz_ros2_control` 플러그인 | 표준 ROS 2 Launch/RViz2 통합 CI, 센서 플러그인(IMU/LIDAR) |
| **MuJoCo** | `mujoco_ros2_control` 또는 MJCF 직접 브리지 | 강건한 접촉 동역학, 발-지면 마찰·임피던스/RL 검증 |
| **NVIDIA Isaac Sim / Lab** | ROS 2 Bridge (`rclpy`/OmniGraph) | 대규모 병렬 GPU 강화학습, 합성 비전/센서 스트레스 테스트 |
