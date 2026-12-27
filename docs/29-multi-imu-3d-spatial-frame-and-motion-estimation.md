# 다중 IMU 기반 3D 공간 좌표계 · 전신 스켈레톤 · ZARU · Layer-1 VIO 융합 설계 가이드 (`docs/29`)

본 문서는 보행 로봇 회로에 분산 배치된 6축 IMU(`ICM-42688-P`: 백팩 `T8`, 천골 `S1`, 좌/우 대퇴·하퇴·발)로부터 **환자 전신 3D 공간 좌표계, 무게중심(CoM/XCoM), 로컬 3D 이동 궤적, 움직임 상태 분류**를 실시간 복원하고, 필요 시 **Layer-1 RGB-D VIO / UWB** 외부 위치 보정을 안전하게 결합하는 알고리즘 명세입니다.

- **핵심 구현체:** [`skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py)
- **단위 테스트 (20/20, C99/C++20 `-Werror` 동등성 검증 포함):** [`skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py)
- **스킬 레퍼런스:** [`skills/gait-robotics-algorithms/references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md`](../skills/gait-robotics-algorithms/references/16-multi-imu-3d-spatial-frame-and-vio-fusion.md)

---

## 1. 6축 IMU만으로 관측 가능한 공간 정보 vs 한계

| 추정 항목 | 6축 IMU + FSR/엔코더 | Layer-1 VIO / UWB 융합 | 물리적 근거 |
| :--- | :---: | :---: | :--- |
| **지면 기준 Roll / Pitch (중력축 `+Z`)** | 관측 가능 (드리프트 없음) | — | 정적/준정적 가속도계 중력 방향 기준 |
| **환자 전신 3D 스켈레톤 · CoM · 발 들림** | 관측 가능 | — | 골반-대퇴-하퇴-발 `SO(3)` 체인 + 인체 치수 |
| **로컬 3D 보행 궤적 · 회전 방향 · 케이던스** | 단·중거리 가능 | 장거리 드리프트 보정 | 지지발 앵커 전이(ZUPT/FK)로 이중 적분 드리프트 차단 |
| **장기 수평 방위각 (Yaw)** | 서서히 누적 드리프트 | **절대 보정** | 중력은 `+Z` 회전(Yaw)에 불변; 모터 자기장 간섭으로 지자기 단독 의존 불가 |
| **절대 실내 좌표 `(X, Y, Z)` · 계단/장애물 지도** | 불가 | **가능** | 내부 관성 센서만으로는 외부 지형/벽 정보 비관측 |

---

## 2. 좌표계 규약 & 센서–분절 자동 정렬 (`R_sb`)

- **전역/해부학적 좌표계 (ISB / REP-103):** `+X` 전방(Anterior), `+Y` 좌측(Medial-Lateral), `+Z` 상방(Superior), Hamilton 쿼터니언 `[w, x, y, z]`.
- **정확한 오른손 부호 규약:**
  - `+Y`(좌측) 축 피치: 상향 체간 전방 숙임 `+θ → +θ`, 하향 대퇴 굴곡 `+φ → -φ`, 무릎 굴곡 `+ψ → +ψ`, 발목 배측굴곡 `+δ → -δ`.
  - `+X`(전방) 축 롤: 좌 고관절 외전 `+α → +α`, 우 고관절 외전 `+α → -α`, 좌 발목 내번(발바닥 내측 `-Y`) `+β → -β`, 우 발목 내번(발바닥 내측 `+Y`) `+β → +β`.
- **2단계 자동 캘리브레이션 (`calibrate_sensor_to_segment`) & 정확한 `SO(3)` 변환:**
  1. 정적 기립 시 평균 가속도 벡터(상향 반력)를 정규화해 `z_b_in_s` 추출 (`|‖a‖ − 9.80665| ≤ 2.5 m/s²`).
  2. 기능적 굴곡/신전 자이로 샘플의 `3×3` 공분산을 결정론적 `N×N` **Jacobi 고유값 분해**(`_jacobi_eig_sym`)로 풀어 내외측 `+Y`축을 추출하고 `det(R_sb) > 0.999`, `‖R_sbᵀR_sb − I‖_F < 1e-6` 검증.
  3. 센서 원시 자세 `q_WS` → 분절 자세 `q_WB` 변환은 **우측 곱** `q_WB = q_WS ⊗ conj(q_SB)` (`apply_sensor_to_segment_orientation`)로 복원합니다.
  4. `make_anatomical_pose_quats`는 **완전한 `SO(3)` 부모→자식 체인**(`pelvis → thigh → shank → foot`)으로 합성되며, `extract_anatomical_joint_angles`로 10개 상대 관절각이 `< 1e-6 rad` 이내로 왕복 복원됩니다.

---

## 3. 전신 3D 스켈레톤(뒤꿈치/발끝 MTC 포함) & Winter (2009) CoM

- 출력 랜드마크(15개): `pelvis`, `trunk`, `l/r_hip`, `l/r_knee`, `l/r_ankle`, `l/r_foot`(발목 수직 투영), **`l/r_heel`**, **`l/r_toe`**, `com`.
- **Winter (2009) Table 4.1 분절 질량 가중치(합 = `1.000`):**
  - `HAT` (골반→체간 `50%` 지점): `0.678`
  - `Thigh` (고관절→무릎 `43.3%` 지점): 좌/우 각 `0.100`
  - `Shank` (무릎→발목 `43.3%` 지점): 좌/우 각 `0.0465`
  - `Foot` (`l_heel`→`l_toe` **해부학적 `50%` 지점**, 발목 전방 `+0.25·L_foot`): 좌/우 각 `0.0145`
- **실제 3D 최소 발 들림(MTC):** 스윙 발의 `min(heel.z, toe.z, foot.z) - floor_z`로 계산하므로, **족하수(foot-drop) 저측굴곡 시 발끝이 바닥에 끌리는 현상**을 정확히 포착합니다.
- 백팩(`T8`) IMU가 없을 때는 골반 자세를 체간 대용으로 사용하며 `trunk_fallback_used = True` 플래그를 반환합니다.

---

## 4. 지지발 앵커 전이 · 3축 ZARU · Allan 분산 드리프트 · 2D Convex Hull `MoS`

1. **지지발 앵커 전이 (`DOUBLE_SUPPORT` / `LEFT_FOOT` / `RIGHT_FOOT` / `PELVIS_FREE`):** 임의 진행 방향·`90°` 회전 시에도 점프 없는 3D 궤적 생성.
2. **3축 ZARU & 월드 좌표 각속도 $\boldsymbol{\omega}_W$:**
   - 양발 입각기 정지 중(`‖ω‖ ≤ 0.04 rad/s`, 체류 `≥ 0.25 s`) 바디 3축 자이로 바이어스 `b_B`를 추정하고, **경사진 골반에서도 정확한 월드 각속도** $\boldsymbol{\omega}_W = R_{WB}(\boldsymbol{\omega}_B - \mathbf{b}_B)$로 `pelvis_yaw_rate`와 `-ω_{bias,z}·dt` 보정을 계산합니다.
3. **샘플링 레이트 불변 IEEE-952 Allan 분산 드리프트:**
   - $\sigma^2_{\text{ARW}}(t) = \sum \text{ARW}^2 \Delta t$, $d_{\text{bias}}(t) = \sum b_{\text{res}} \Delta t$, $\sigma_{\psi}(t) = \sqrt{\sigma^2_{\text{ARW}} + d_{\text{bias}}^2}$ 로 **`50 Hz`와 `1000 Hz`에서 완전히 동일한 불확실성**(`< 1e-6 rad`)을 산출합니다.
4. **Hof (2005) 3D `XCoM` & Andrew's Monotone-Chain 2D Convex Hull `MoS` (`mos_polygon_m`):**
   - 회전된 각 지지발 4개 모서리(`heel/toe × ±foot_width/2`)를 3D 회전 후 XY에 투영해 **정확한 2D 볼록 껍질**을 구하고, `XCoM`에서 경계까지의 부호 있는 유클리드 거리(`mos_polygon_m`: 내부 `> 0`, 외부 `< 0`)를 반환합니다. (단발 지지 정상 보행 시 도립진자 특성상 `LATERAL_SWAY_INSTABILITY` 임계값은 양발 `-0.05 m`, 단발 `-0.22 m`로 분리)

---

## 5. Layer-1 RGB-D VIO / UWB 선택적 융합 게이트

[`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md)의 Layer-1(`15–30 Hz`) 카메라 VIO 포즈 업데이트는 아래 3단 게이트를 모두 통과한 경우에만 제한된 EMA 보정(`α = 0.25`)으로 반영됩니다.

| 게이트 항목 | 기본 임계값 | 차단 시 상태 코드 | 동작 |
| :--- | :---: | :--- | :--- |
| **신선도 (`age_ms`)** | `0 ≤ age ≤ 200 ms` | `STALE_DROPOUT` | 기존 순수 IMU 추정치 유지 |
| **신뢰도 (`confidence`)** | `≥ 0.70` | `LOW_CONFIDENCE` | 기존 순수 IMU 추정치 유지 |
| **잔차 (`‖Δp‖`, `|Δψ|`)** | `≤ 0.75 m`, `≤ 0.50 rad` | `REJECTED_OUTLIER` | 아웃라이어 점프 완전 차단 |

---

## 6. 실제 PCB 하드웨어 프리셋 3종 & `BMM350` 자기장/모터 EMI 게이팅

우리 스킬이 생성한 실제 KiCad PCB 토폴로지와 1:1 대응하는 프리셋 3종과 `BMM350` 3축 지자기 게이트를 내장합니다.

| 프리셋 | 물리 IMU / 엔코더 | 실제 PCB 구성 | 핵심 기능 |
| :--- | :---: | :--- | :--- |
| **`EXO_7IMU_LOGICAL`** | `7`개 | `PelvicHub-8L`(허리 9축 1) + 좌·우 골반/고관절(`2`) + 무릎(`2`) + 발목/발(`2`) | 논리 7노드 직결 (`trunk=None` → 백팩 폴백) |
| **`EXO_15IMU_REDUNDANT`** | `15`개 | `PelvicHub-8L`(`1`) + 고관절 `JointRing-6L`(`6`, **thigh**) + 무릎(`2`)+발목(`4`, **shank**) + `FootGRF-4L`(`2`, **foot**) | **Markley (2007) `4×4` 평균 + 이상치 투표** · 굴곡하는 발목을 넘어 교차 융합하지 않는 엄격한 강체 분절 분리 |
| **`GAITLITE_1IMU_2ENC`** | `1`개 + 엔코더 `2`개 | `GaitLite-4L`(허리 9축 1) + 좌/우 고관절 절대 엔코더(`2`) | 허리 IMU + 엔코더로 양측 대퇴/하퇴 3D 복원 |

- **`BMM350` 게이팅 (`gate_bmm350_magnetometer_heading`):** 짐벌 안전 틸트 보정(`q_rp = conj(Rz(yaw)) ⊗ q_pelvis`) 및 **월드 북쪽 기준 정렬(`+mag_world_north_yaw_rad`)** 적용 후, **모터 대전류 EMI(`|I_motor| > 15 A`)**, **지구 자기장 크기 왜곡(`±20%`)**, **복각(dip) 왜곡(`±12°`)** 발생 시 즉시 방위각 융합을 차단하고, 정상 구간(`VIO` 미수신 시)에서만 `α = 0.05`의 완만한 `IMU_MAG_9AXIS_FUSED` 보정을 수행합니다.

---

## 7. 검증 결과 & Zero-Heap 임베디드 출력

- **C99 / C++20 코드젠:** `imu_spatial_frame_estimator.h` / `imu_spatial_frame_estimator.hpp` (`malloc` 0회, `clang -std=c99 -Wall -Wextra -Werror` & `clang++ -std=c++20 -Wall -Wextra -Werror` 경고 0개; **`isf_markley_mean4`**, **`isf_apply_s2s_quat`**, **3D 뒤꿈치/발끝 MTC**, **경사 골반 $\boldsymbol{\omega}_W$**, **`BMM350`+편각** 포함 Python 기준치와 `1e-4` 이내 일치).
- **단위 테스트 (`20/20 OK`, `1.502s`):** `SO(3)` 왕복 `< 1e-6 rad`, Markley 순서/부호 불변성 `< 1e-8°`, `50 Hz` vs `1000 Hz` 불확실성 불변성 `< 1e-6 rad`, 경사 `BMM350` 편각 복원 `< 1e-3°`, 볼록 껍질 `MoS` 내/외부 판정 검증.

---

## 8. 참고 문헌

1. **Winter, D. A.** (2009). *Biomechanics and Motor Control of Human Movement* (4th ed.). Wiley. (분절 질량비 및 CoM)
2. **Hof, A. L., Gazendam, M. G. J., & Sinke, W. E.** (2005). The condition for dynamic stability. *Journal of Biomechanics*, 38(1), 1–8. (`XCoM` & `MoS`)
3. **Markley, F. L., Cheng, Y., Crassidis, J. L., & Oshman, Y.** (2007). Averaging quaternions. *Journal of Guidance, Control, and Dynamics*, 30(4), 1193–1197. (최적 `SO(3)` 쿼터니언 평균)
4. **Foxlin, E.** (2005). Pedestrian tracking with shoe-mounted inertial sensors. *IEEE Computer Graphics and Applications*, 25(6), 38–46. (`ZUPT` 기반 보행 추측항법)
5. **Skog, I., Händel, P., Nilsson, J.-O., & Rantakokko, J.** (2010). Zero-velocity detection—An algorithm evaluation. *IEEE Transactions on Biomedical Engineering*, 57(11), 2657–2666. (`ZUPT`/`ZARU` 검출)
6. **Madgwick, S. O. H., Harrison, A. J. L., & Vaidyanathan, R.** (2011). Estimation of IMU and MARG orientation using a gradient descent algorithm. *IEEE ICORR*, 1–7. (6축 쿼터니언 자세 추정)
7. **Seel, T., Raisch, J., & Schauer, T.** (2014). IMU-based joint angle measurement for gait analysis. *Sensors*, 14(4), 6891–6909. (센서–분절 기능적 축 정렬)
