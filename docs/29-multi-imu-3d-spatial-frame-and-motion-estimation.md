# 다중 IMU 기반 3D 공간 좌표계 · 전신 스켈레톤 · ZARU · Layer-1 VIO 융합 설계 가이드 (`docs/29`)

본 문서는 보행 로봇 회로에 분산 배치된 6축 IMU(`ICM-42688-P`: 백팩 `T8`, 천골 `S1`, 좌/우 대퇴·하퇴·발)로부터 **환자 전신 3D 공간 좌표계, 무게중심(CoM/XCoM), 로컬 3D 이동 궤적, 움직임 상태 분류**를 실시간 복원하고, 필요 시 **Layer-1 RGB-D VIO / UWB** 외부 위치 보정을 안전하게 결합하는 알고리즘 명세입니다.

- **핵심 구현체:** [`skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py)
- **단위 테스트 (10/10, C99/C++20 `-Werror` 동등성 검증 포함):** [`skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py`](../skills/gait-robotics-algorithms/scripts/test_imu_spatial_pose_and_motion_estimator.py)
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
- **부호 규약 (`+Y` 좌측 축 오른손 법칙):**
  - 상향 체간 `[0, 0, +L]`: 전방 숙임 `+θ` → `pitch_y = +θ` (`x' = +L sin θ > 0`)
  - 하향 하지 `[0, 0, -L]`: 전방 굴곡 `+φ` → `pitch_y = -φ` (`x' = +L sin φ > 0`)
- **2단계 자동 캘리브레이션 (`calibrate_sensor_to_segment`):**
  1. 정적 기립 시 평균 가속도 벡터(상향 반력)를 정규화해 센서 좌표계 내 인체 `+Z`축(`z_b_in_s`) 추출 (`|‖a‖ − 9.80665| ≤ 2.5 m/s²` 검증).
  2. 기능적 굴곡/신전 자이로 샘플의 `3×3` 공분산 행렬을 결정론적 **Jacobi 고유값 분해**로 풀어 주 회전축(내외측 `+Y`, `RMS ≥ 0.25 rad/s`)을 추출하고, `z_b_in_s`와 직교화해 `R_sb` 생성 (`det(R_sb) > 0.999`, `‖R_sbᵀR_sb − I‖_F < 1e-6`).
  3. 기능적 동작이 부족하면 `STATIC_GRAVITY_ONLY`로 자동 폴백합니다.

---

## 3. 전신 11-랜드마크 3D 스켈레톤 & Winter (2009) CoM

- 출력 랜드마크(11개): `pelvis`, `trunk`, `l_hip`, `l_knee`, `l_ankle`, `l_foot`, `r_hip`, `r_knee`, `r_ankle`, `r_foot`, `com`.
- **Winter (2009) 분절 질량 가중치(합 = `1.000`):**
  - `HAT` (골반→체간 `50%` 지점): `0.678`
  - `Thigh` (고관절→무릎 `43.3%` 지점): 좌/우 각 `0.100`
  - `Shank` (무릎→발목 `43.3%` 지점): 좌/우 각 `0.0465`
  - `Foot` (`l_foot` / `r_foot`): 좌/우 각 `0.0145`
- 백팩(`T8`) IMU가 없을 때는 골반 자세를 체간 대용으로 사용하며 `trunk_fallback_used = True` 플래그를 반환합니다.

---

## 4. 지지발 앵커 전이 · ZARU · Hof (2005) 3D XCoM/MoS

1. **지지발 앵커 전이 (`DOUBLE_SUPPORT` / `LEFT_FOOT` / `RIGHT_FOOT` / `PELVIS_FREE`):**
   - 지지 상태가 전환되는 순간 새 지지발(또는 양발 중점)의 직전 월드 `(x, y)`와 바닥 `floor_z_m`을 앵커로 고정해 임의의 진행 방향 및 `90°` 회전 시에도 점프 없는 3D 궤적을 생성합니다.
2. **ZARU (Zero Angular Rate Update):**
   - 양발 입각기에서 `‖ω_pelvis‖ ≤ 0.04 rad/s`가 `0.25 s` 이상 유지되면 EMA로 `yaw_bias_rad_s`를 추정(`±0.05 rad/s` 클램프)하고, 매 프레임 `-yaw_bias · dt`로 방위각 보정하며 드리프트 불확실성 증가를 일시 정지합니다.
3. **Hof (2005) 3D 외삽 무게중심(`XCoM`) 및 안정 여유(`MoS`):**
   - $\omega_0 = \sqrt{g / \max(z_{\text{CoM}} - z_{\text{floor}},\, 0.35)}$, $\mathbf{x}_{\text{XCoM}} = \mathbf{p}_{\text{CoM},xy} + \mathbf{v}_{\text{CoM},xy} / \omega_0$.
   - 환자 진행 방향(`AP/ML`) 좌표계로 투영하여 지지 다각형 경계까지 여유(`mos_ap_m`, `mos_ml_m`)를 계산하고, 11개 상태(`STANDING_STILL`, `LEVEL_WALKING`, `TURNING_LEFT/RIGHT`, `SIT_TO_STAND`, `STAND_TO_SIT`, `LATERAL_SWAY_INSTABILITY`, `FALL_RISK_FORWARD/BACKWARD/LATERAL`, `FAULT_INVALID_IMU`)로 분류합니다.
   - 참고: 단발 지지(`LEFT_FOOT`/`RIGHT_FOOT`) 보행에서는 정상 보행도 도립진자 특성상 `XCoM`이 지지발 내측에 놓이므로, `LATERAL_SWAY_INSTABILITY` 임계값을 양발 지지(`-0.05 m`)와 단발 지지(`-0.22 m`)로 구분합니다.

---

## 5. Layer-1 RGB-D VIO / UWB 선택적 융합 게이트

[`gait-robot-vision-perception`](../skills/gait-robot-vision-perception/SKILL.md)의 Layer-1(`15–30 Hz`) 카메라 VIO 포즈 업데이트는 아래 3단 게이트를 모두 통과한 경우에만 제한된 EMA 보정(`α = 0.25`)으로 반영됩니다.

| 게이트 항목 | 기본 임계값 | 차단 시 상태 코드 | 동작 |
| :--- | :---: | :--- | :--- |
| **신선도 (`age_ms`)** | `0 ≤ age ≤ 200 ms` | `STALE_DROPOUT` | 기존 순수 IMU 추정치 유지 |
| **신뢰도 (`confidence`)** | `≥ 0.70` | `LOW_CONFIDENCE` | 기존 순수 IMU 추정치 유지 |
| **잔차 (`‖Δp‖`, `|Δψ|`)** | `≤ 0.75 m`, `≤ 0.50 rad` | `REJECTED_OUTLIER` | 아웃라이어 점프 완전 차단 |

---

## 6. 검증 결과 & Zero-Heap 임베디드 출력

- **C99 / C++20 코드젠:** `imu_spatial_frame_estimator.h` / `imu_spatial_frame_estimator.hpp` (`malloc` 0회, `clang -std=c99 -Wall -Wextra -Werror` & `clang++ -std=c++20 -Wall -Wextra -Werror` 경고 0개, Python 기준치와 `1e-4` 이내 일치).
- **데모 결과 (`--demo`, 180프레임: 캘리브레이션 + 직진 3보 + 좌회전 90° 3보 + VIO 정상/이상치 2회):**
  - 캘리브레이션: `STATIC_PLUS_FUNCTIONAL_PCA` (`gyro_axis_confidence = 1.0`)
  - 최종 골반 위치: `[1.6921, 0.7162, 0.9045] m`, 최종 방향: `88.51°`
  - 누적 이동거리 / 직선 변위: `2.5343 m` / `1.8374 m`
  - VIO 승인/거부: `1` / `1` (`+3.0 m` 점프 차단 확인)

---

## 7. 참고 문헌

1. **Winter, D. A.** (2009). *Biomechanics and Motor Control of Human Movement* (4th ed.). Wiley. (분절 질량비 및 CoM)
2. **Hof, A. L., Gazendam, M. G. J., & Sinke, W. E.** (2005). The condition for dynamic stability. *Journal of Biomechanics*, 38(1), 1–8. (`XCoM` & `MoS`)
3. **Foxlin, E.** (2005). Pedestrian tracking with shoe-mounted inertial sensors. *IEEE Computer Graphics and Applications*, 25(6), 38–46. (`ZUPT` 기반 보행 추측항법)
4. **Skog, I., Händel, P., Nilsson, J.-O., & Rantakokko, J.** (2010). Zero-velocity detection—An algorithm evaluation. *IEEE Transactions on Biomedical Engineering*, 57(11), 2657–2666. (`ZUPT`/`ZARU` 검출)
5. **Madgwick, S. O. H., Harrison, A. J. L., & Vaidyanathan, R.** (2011). Estimation of IMU and MARG orientation using a gradient descent algorithm. *IEEE ICORR*, 1–7. (6축 쿼터니언 자세 추정)
6. **Seel, T., Raisch, J., & Schauer, T.** (2014). IMU-based joint angle measurement for gait analysis. *Sensors*, 14(4), 6891–6909. (센서–분절 기능적 축 정렬)
