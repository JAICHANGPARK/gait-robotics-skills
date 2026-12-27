# 02. MuJoCo 3D 접촉 물리 및 ROS 2 Gazebo 시뮬레이션 연동

웹 시뮬레이터(Tier 1)로 파라미터 감각을 잡은 뒤에는 **발바닥-지면 접촉력(GRF), 마찰, 발 걸림, 실제 3D 낙상**을 검증하기 위해 **MuJoCo 3D 강체 물리(Tier 2)** 및 **ROS 2 Gazebo (`gz_ros2_control`)**로 넘어가야 합니다.

---

## 1. MuJoCo 3D 실행 방법

현재 시스템에 `mujoco`가 없어도 [`scripts/mujoco_gait_sim.py`](../scripts/mujoco_gait_sim.py)는 내장 **표준 라이브러리 `1 kHz` 폐루프 폴백 엔진**으로 4개 시나리오를 즉시 검증하며, `mujoco` 설치 환경에서는 자동으로 실제 `mujoco.mj_step()` 경로로 전환됩니다.

```bash
# 1) 12-DOF 완전마비 MJCF 모델 생성
python3 skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --out-dir ./sim_models

# 2) stdlib 폴백으로 4대 시나리오 + MJCF XML 즉시 검증
python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./sim_models/gait_exo_complete_sci.xml --scenario all

# 3) 실제 MuJoCo 엔진으로 실행 (uv 사용 시 별도 가상환경 오염 없이 실행 가능)
uv run --with mujoco python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./sim_models/gait_exo_complete_sci.xml --scenario all
```

---

## 2. 4대 표준 검증 시나리오 및 합격 기준

| 시나리오 | 주입 조건 | 주요 합격 기준 |
| :--- | :--- | :--- |
| **`flat_walk`** | 평지 정상 보행 (`1 kHz` 폐루프) | `rom_violations == 0`, `zmp_violations == 0`, 안정 전진 |
| **`push_perturbation`** | 보행 중 전방 외란 충격 (`+120 N` 상당 토크/가속도 펄스) | `rom_violations == 0`, 발산/낙상 없이 재수렴 |
| **`estop_fault`** | 주행 중 하드웨어 E-Stop 트리거 | `estop_triggered == True`, `estop_latency_ms ≤ 5.0` (완전마비: 감쇠/잠금, 불완전마비: 순응 해제) |
| **`sensor_dropout`** | 통신/엔코더 프레임 끊김 (`> 10 ms`) | 워치독 감지 및 안전 폴백 즉시 진입, 토크 폭주 없음 |

### 2.1 임상 보행 자연스러움 게이트 (`audit_clinical_gait_naturalness`)
비현실적인 종종걸음/호핑(예: `215 spm`, `0.106 m` 보폭, `0%` 양발지지)을 차단하기 위해 전신 MuJoCo 보행 시뮬레이션에는 **Clinical ZMP + Capture-Point(DCM) 4-로커 3D-IK 제어기**와 아래 게이트 통과가 필수입니다:

| 지표 | 허용 범위 (임상 재활 외골격 기준) | 차단 대상 |
| :--- | :---: | :--- |
| 케이던스 (`cadence_spm`) | **`35 – 85 spm`** | 과속 종종걸음 (`> 85 spm`) |
| 보폭 (`step_length_m`) | **`0.25 – 0.60 m`** | 미세 발 끌기 (`< 0.25 m`) |
| 양발지지 비율 (`ds_ratio_pct`) | **`15 – 55%`** | 뜀박질/불안정 전환 (`< 15%`) |
| 유각기 슬관절 굴곡 (`swing_knee_peak_deg`) | **`35 – 70°`** | 뻣뻣한 직선 보행 (`< 35°`) |
| 입각기 고관절 신전 (`stance_hip_ext_deg`) | **`≤ -2.0°`** | 후방 신전 없는 제자리 걷기 |
| 체간 최대 기울기 (`max_tilt_deg`) | **`≤ 12.0°`**, **`fell == False`** | 상체 전/측방 흔들림·낙상 |

---

## 3. 공식 플러그인 & ROS 2 Gazebo 연계

- **Antigravity 공식 `Robotics Simulation (MuJoCo)` 플러그인:** 생성된 `.xml` MJCF를 `mujoco-studio`(라이브 GUI), `mujoco-audit`(물리/관성 감사), `sysid-excitation`(시스템 식별), `sim2real-gauntlet`(외란 스트레스 테스트)로 바로 확장합니다.
- **ROS 2 Gazebo (`gz_ros2_control`):** [`gait-robot-ros2-integration`](../../gait-robot-ros2-integration/SKILL.md)으로 생성한 **15파일 C++20 `ros2_control` + Gazebo Sim(`worlds/gait_lab.sdf`, `launch/gazebo_sim.launch.py`, `gz_ros2_control`)** 패키지로 실제 1 kHz 토픽·서비스·TF2·접촉 환경에서 통합 검증합니다.

> **주의:** 시뮬레이션 통과 후에도 인체 적용 전에는 반드시 **물리 HIL 다이나모미터 벤치**, **ISO 14971 FMEA**, 공인 시험소 **IEC 60601-1 / 60601-1-2 / 80601-2-78** (또는 **ISO 13482**) 검증이 필요합니다.
