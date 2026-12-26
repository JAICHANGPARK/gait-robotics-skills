# 04. 관성 텐서, URDF / MuJoCo MJCF 내보내기 및 알고리즘 연동

Blender에서 시각화한 로봇을 **OpenSim · MuJoCo · Isaac Lab · ROS 2** 물리 시뮬레이터에 투입하려면 정확한 **질량·무게중심(CoM)·관성 텐서(Inertia Tensor)**와 **시각/충돌 메쉬 분리**가 필수입니다.

---

## 1. 해석적 관성 텐서 및 평행축 정리 (Parallel Axis Theorem)

### 기본 도형 주축 관성 (질량 $m$, 중심 기준)
- **중실 원기둥 (높이 $h$, 반지름 $r$, 축 $z$):**
  $$I_{zz} = \frac{1}{2} m r^2, \qquad I_{xx} = I_{yy} = \frac{1}{12} m (3r^2 + h^2)$$
- **직육면체 (크기 $a \times b \times c$):**
  $$I_{xx} = \frac{1}{12} m (b^2 + c^2), \qquad I_{yy} = \frac{1}{12} m (a^2 + c^2), \qquad I_{zz} = \frac{1}{12} m (a^2 + b^2)$$

### 평행축 정리 (링크 CoM이 관절 원점에서 $\mathbf{r} = (r_x, r_y, r_z)$만큼 떨어진 경우)
$$\mathbf{I}_O = \mathbf{I}_{\text{cm}} + m \left( \|\mathbf{r}\|^2 \mathbf{I}_3 - \mathbf{r}\mathbf{r}^T \right)$$

### 물리적 유효성 검증 (필수!)
시뮬레이터 폭발(NaN/jitter)을 막기 위해 모든 링크 관성 텐서는 아래 조건을 통과해야 합니다:
1. $I_{xx} > 0,\; I_{yy} > 0,\; I_{zz} > 0$
2. **삼각 부등식:** $I_{xx} + I_{yy} \ge I_{zz}$, $I_{yy} + I_{zz} \ge I_{xx}$, $I_{zz} + I_{xx} \ge I_{yy}$
3. **최소 질량 바닥:** 초경량 링크(예: `0.01 kg` 센서 마운트)는 물리 솔버 수치 불안정을 유발할 수 있으므로, 필요 시 현실적인 브래킷/패스너 질량을 통합 모델링합니다.

---

## 2. URDF 작성 표준 (ROS 2 / Isaac Lab)

- **Visual vs Collision 분리:** `<visual>`에는 부드러운 Blender STL/DAE/GLB 메쉬를 쓰고, `<collision>`에는 안정적이고 빠른 **박스·원기둥·캡슐 프리미티브**를 배치합니다.
- **관절 한계(`<limit>`):**
  - `lower`, `upper`: 하드 스톱 안쪽 소프트웨어 작동 범위 (`rad`).
  - `effort`: 구동기 최대 연속/피크 토크 (`Nm`).
  - `velocity`: 버스 전압·감속비 기준 최대 각속도 (`rad/s`).
- **`<dynamics damping="..." friction="..."/>`:** QDD는 낮은 감쇠/마찰, 고감속 하모닉은 상대적으로 높은 마찰을 반영합니다.
- **REP-103 축 방향:** [`03-blender-parametric-cad-and-mcp.md`](./03-blender-parametric-cad-and-mcp.md)와 동일하게 `hip`/`ankle` 굴곡-배측굴곡은 `axis="0 -1 0"`, `knee` 굴곡은 `axis="0 1 0"`을 사용합니다.

```xml
<joint name="left_hip_pitch" type="revolute">
  <parent link="pelvis"/>
  <child link="left_thigh"/>
  <origin xyz="0.0 0.167 0.0" rpy="0 0 0"/>
  <!-- REP-103: rotation around -Y swings hanging (-Z) thigh forward (+X, flexion) -->
  <axis xyz="0 -1 0"/>
  <limit lower="-0.45" upper="1.20" effort="35.0" velocity="6.0"/>
  <dynamics damping="0.15" friction="0.10"/>
</joint>
```

---

## 3. MuJoCo MJCF 작성 표준

- `<compiler angle="radian" coordinate="local" autolimits="true"/>` 명시로 각도 단위 혼선을 원천 차단합니다.
- 발바닥 접촉은 **캡슐(capsule) 또는 둥근 박스**와 적절한 마찰(`friction="0.9 0.005 0.0001"`), `condim="3"` 이상을 지정해 발끌림·미끄러짐 거동을 안정화합니다.
- 액추에이터 정의:
  - 토크 직접 제어(QDD / 임피던스 AAN 테스트): `<motor joint="left_hip_pitch" gear="1" ctrlrange="-35 35"/>`
  - 위치/PD 제어(완전마비 궤적 추종 테스트): `<position joint="left_hip_pitch" kp="60" dampratio="1.0" ctrlrange="-0.45 1.20"/>`

---

## 4. `gait-robotics-algorithms` 스킬과의 Co-Design 연동표

| 하드웨어/익스포터 출력 | `gait-robotics-algorithms` 입력 파라미터 |
| :--- | :--- |
| `anthropometry["com_height_m"]` | `LIPMBalanceController(com_height_m=...)` |
| `actuator_sizing.peak_torque_nm` (또는 `effort`) | `SafetyLimits(max_torque_nm=...)` |
| `actuator_sizing.peak_vel_rad_s` | `SafetyLimits(max_velocity_rad_s=...)` |
| URDF/MJCF `lower`, `upper` | `SafetyLimits(rom_min_rad=..., rom_max_rad=...)` (소프트 벽은 내측 `margin`) |
| `actuator_sizing.reflected_inertia` | 임피던스 감쇠비 튜닝 `Kd = 2 * zeta * sqrt(Kp * I_eff)` |
| URDF 링크 질량 `±15–20%` | RL Sim-to-Real 도메인 랜덤화 범위 |

---

## 5. 실행 검증 코드
- [`scripts/urdf_mjcf_exporter.py`](../scripts/urdf_mjcf_exporter.py): Winter 인체 비례 계산, 관성 텐서 삼각 부등식 검증, `complete_sci` / `incomplete_qdd` 모드 URDF & MJCF 생성 및 XML 파싱 검증(`--demo`, `--out-dir`).
