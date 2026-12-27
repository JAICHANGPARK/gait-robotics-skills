# MyoSuite 80-근육 병원 재활 보조(BWS · 물리치료사 · 목발) & 실시간 7-IMU 3D 공간 좌표계 추정 (`docs/30`)

본 문서는 기존 6종 보행장애 `MyoSuite/MyoLegs` (80근육) 시뮬레이션과 **별도로 신규 생성된 2종의 확장 디지털 트윈**을 정리합니다.

- **기존 산출물 무변경 원칙:** 기존 `demo_myosuite_80*.gif` 5종 및 `myosuite_80muscle_all_disorders_dashboard.png`, 기존 스크립트 3종은 100% 그대로 유지했습니다.
- **모든 신규 시뮬레이션 조건:** `MuJoCo 3.17.0` × `MyoLegs` (80근육) × **실물 OpenCASCADE B-Rep `Rev 6.1` (`ASM-100..500`, 73개 `.obj`)** × **실물 모터 정격 (`165 / 130 / 85 Nm`)** × **`1.00×` 실시간** × 매 `500 Hz` 스텝 `mj_rnePostConstraint` 역반력·볼트 미끄럼/CFRP 검증.

---

## Part A. 병원 재활 3단 보조 환경 (천장 BWS · 후방/측면 물리치료사 · 양손 목발)

- **신규 스크립트:** [`render_myosuite_hospital_rehab_assist.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_hospital_rehab_assist.py)
- **단위 테스트 (`3/3 PASS`):** [`test_myosuite_hospital_rehab_assist.py`](../skills/gait-robot-interactive-simulator/scripts/test_myosuite_hospital_rehab_assist.py)
- **데이터 & 대시보드:** [`myosuite_80m_hospital_rehab_assist_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_hospital_rehab_assist_report.json) · [`myosuite_80m_hospital_rehab_assist_dashboard.png`](../assets/myosuite_80m_hospital_rehab_assist_dashboard.png)

<p align="center">
  <img src="../assets/myosuite_80m_hospital_rehab_assist_dashboard.png" alt="Hospital Rehab Assist 4-Panel Load Sharing and Safety Dashboard" width="840" />
</p>

### A.1 수직 하중 분담(`100% BW`) · 치료사 스포팅 · 역반력 안전율
> `bws_n + crutch_n == vertical_support_n`으로 모든 보조력을 투명하게 분리 계측합니다.

| 재활 보조 모드 (질환) | 거리 (속도) | 발바닥 `GRF` | 천장 `BWS` (`PEL-126`) | 목발 (`CrutchUI-2L`) | 치료사 손힘 `평균/피크` | `H/K/A` 피크 (Nm) | 최소 볼트 미끄럼 `SF` | `THG-304` `10⁷` `SF` | 10-게이트 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`overhead_bws_rear_pt`** (완전마비 SCI) | `1.99 m (0.22 m/s)` | **`65.8%`** | **`34.4%`** | `0.0%` | `103.0 / 180.0 N` | `165 / 93 / 58` | **`1.54`** | **`3.00`** | **PASS** |
| **`overhead_bws_side_pt`** (뇌졸중 우측 편마비) | `1.26 m (0.14 m/s)` | **`76.5%`** | **`23.6%`** | `0.0%` | `85.1 / 180.0 N` | `165 / 128 / 85` | **`1.51`** | **`3.25`** | **PASS** |
| **`cp_crouch_crutches_side_pt`** (CP 크라우치) | `1.66 m (0.23 m/s)` | **`60.0%`** | **`28.8%`** | **`11.2%`** | `90.1 / 180.0 N` | `165 / 126 / 52` | **`1.54`** | **`3.04`** | **PASS** |
| **`parkinsons_crutches_rear_pt`** (파킨슨 FOG) | `0.72 m (0.10 m/s)` | **`66.3%`** | **`25.0%`** | **`8.8%`** | `87.6 / 152.4 N` | `165 / 130 / 85` | **`1.51`** | **`2.61`** | **PASS** |

### A.2 신규 GIF 3종 (`1.00×` 실시간, `3.0–3.4 MB`)
- [`demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif`](../assets/demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif) — 완전마비 SCI: 천장 I-빔 갠트리 + 노란 트롤리/로드셀/하네스 스트랩(`PEL-126`) + 후방 물리치료사 양손(`PEL-125` 주황 손잡이 파지)
- [`demo_myosuite_80m_rehab_side_pt_stroke.gif`](../assets/demo_myosuite_80m_rehab_side_pt_stroke.gif) — 뇌졸중 우측 편마비: 천장 BWS + 우측 측면 물리치료사 골반 가드 및 **`EXO-HMI-701B` BLE 리모콘** 파지
- [`demo_myosuite_80m_rehab_3tier_progression.gif`](../assets/demo_myosuite_80m_rehab_3tier_progression.gif) — 3-Act 병원 재활 단계 전환 (`SCI 후방PT → CP 크라우치 목발+측면PT → 파킨슨 FOG 목발+후방PT`)

---

## Part B. 실시간 7-IMU (`EXO_7IMU_LOGICAL`) 3D 공간 좌표계 & 동작 추정

[`docs/29`](./29-multi-imu-3d-spatial-frame-and-motion-estimation.md)에 추가된 실제 [`MultiImuSpatialEstimator`](../skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py) + `build_quats_from_exo_7imu` 알고리즘을 `MuJoCo 3.17.0 × MyoLegs` (80근육 × 실물 B-Rep Rev 6.1) 루프 내부에서 **실제 `100 Hz` 실시간 폐루프**로 검증했습니다.

- **신규 스크립트:** [`render_myosuite_7imu_spatial_estimation.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_7imu_spatial_estimation.py)
- **단위 테스트 (`3/3 PASS`):** [`test_myosuite_7imu_spatial_estimation.py`](../skills/gait-robot-interactive-simulator/scripts/test_myosuite_7imu_spatial_estimation.py)
- **데이터 & GIF (`2.6 MB`):** [`myosuite_80m_7imu_spatial_estimation_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_7imu_spatial_estimation_report.json) · [`demo_myosuite_80m_7imu_spatial_frame_estimation.gif`](../assets/demo_myosuite_80m_7imu_spatial_frame_estimation.gif)

<p align="center">
  <img src="../assets/demo_myosuite_80m_7imu_spatial_frame_estimation.gif" alt="Live 7-IMU 3D Spatial Frame Estimation inside MuJoCo 3.17.0 x MyoLegs" width="840" />
</p>

### B.1 7개 물리 IMU 장착 위치 & 좌표계 변환 (`MyoLegs → ISB/REP-103`)
| 논리 노드 | 개수 | 장착 바디 (`MyoLegs × Rev 6.1`) | 실제 PCB 노드 |
| :--- | :---: | :--- | :--- |
| **허리 (`waist`)** | `1` | `rev61_exo_pelvis` | `PelvicHub-8L` (`ICM-42688-P` + `BMM350` 9축) |
| **골반/고관절 좌·우 (`l_hip`, `r_hip`)** | `2` | `rev61_exo_thigh_l / r` | `JointRing-6L` |
| **무릎 좌·우 (`l_knee`, `r_knee`)** | `2` | `rev61_exo_shank_l / r` | `JointRing-6L` |
| **발목 좌·우 (`l_ankle`, `r_ankle`)** | `2` | `rev61_exo_foot_l / r` | `FootGRF-4L` |

- **좌표계 변환:** `MyoLegs`(`-Y` 전방, `+X` 좌측, `+Z` 상방) → `ISB/REP-103`(`+X` 전방, `+Y` 좌측, `+Z` 상방): $R_{\text{M2I}} = R_z(+90^\circ)$, $R_{\text{ISB}} = R_{\text{M2I}} (R(t) R_0^\top) R_{\text{M2I}}^\top$.

### B.2 MuJoCo Ground Truth 대비 7-IMU 추정 정확도 (`9.0 s`, `100 Hz` 융합)
| 지표 | 실측 결과 |
| :--- | :---: |
| **최종 전진 이동거리 (GT vs 7-IMU Est)** | `1.985 m` vs **`2.000 m`** |
| **3D 전진 오도메트리 RMSE** | **`1.38 cm`** |
| **우측 무릎 굴곡각 RMSE** | **`1.12°`** |
| **`BMM350` 모터 대전류 EMI 게이팅 (`|I| > 15 A`)** | **`518` 정상 수용 / `190` EMI 차단** |
| **최종 Yaw 불확실성 (`Allan` 분산)** | **`2.87°`** |

---

## 안전 및 인증 고지
본 시뮬레이션 결과는 설계·알고리즘 검증용 디지털 트윈이며, 실제 인체 임상 적용 전에는 반드시 실물 다이나모미터 시험, 볼트 진동 풀림(Junker) 피로 시험, `ISO 14971` 위험관리 및 `IEC 60601-1 / 80601-2-78` 공인 시험을 수행해야 합니다.
