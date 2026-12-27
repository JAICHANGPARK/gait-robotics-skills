# 14 — 임상 마스터 FSM · 회전/후진 · 걸림/미끄러짐/낙상 회복 · 클로누스 억제 · 인체 치수 전파 (`v1.42.0`)

본 문서는 보행장애 환자용 재활·보조 로봇 제어 스택의 **5대 임상 제어 빈틈 보강**, 기존 **발 끌림(`Foot Dragging`) 방지 알고리즘과의 통합 계층**, 그리고 **환자 인체 치수(`thigh_len`, `shank_len`, `foot_len`, `foot_width`, `ankle_height`, `pelvis_width`, `mass`) 전파 아키텍처**를 정리한 `v1.42.0` 기술 문서입니다.

- **핵심 구현:** [`clinical_fsm_turning_and_recovery_controller.py`](../skills/gait-robotics-algorithms/scripts/clinical_fsm_turning_and_recovery_controller.py)
- **레퍼런스:** [`14-clinical-fsm-turning-recovery-and-clonus.md`](../skills/gait-robotics-algorithms/references/14-clinical-fsm-turning-recovery-and-clonus.md)
- **단위 테스트 (C99/C++20 라이브 컴파일 포함):** [`test_clinical_fsm_turning_and_recovery.py`](../skills/gait-robotics-algorithms/scripts/test_clinical_fsm_turning_and_recovery.py)

---

## 1. 발 끌림(`Foot Dragging` / Drop-Foot Scuffing) 기존 대응 및 `v1.42.0` 확장

보행장애 환자(뇌졸중 편마비, 족하수, 불완전/완전 SCI, CP)의 **발 끌림**은 이미 [`swing_clearance_and_sts_controller.py`](../skills/gait-robotics-algorithms/scripts/swing_clearance_and_sts_controller.py) (단위 테스트 7종)에 구현되어 있습니다.

| 계층 | 기존 구현 (`swing_clearance_and_sts_controller.py`) | `v1.42.0` 확장 (`clinical_fsm_turning_and_recovery_controller.py`) |
| :--- | :--- | :--- |
| **발끝 여유고(MTC) 감지** | 시상면 FK `compute_toe_clearance_m()` · 목표 여유고 `target_clearance_m = 0.042 m` · 끌림 경보 `drag_alarm_m = 0.015 m` | `toe_clearance_m < 0.015 m` 또는 충격 감속 `> 18 m/s²` 발생 시 위상별 회복 전략 자동 분기 |
| **하중 해제 게이트** | `GRF_swing < 10% BW` AND `GRF_stance > 70% BW` 미충족 시 유각 진입 차단 | FSM 모드 전환 시 `double_stance=True` 및 저속 게이트(`<= 0.15 m/s` / 정지 `<= 0.08 m/s`) 이중 보호 |
| **경직 끌림 보상** | 1차 외란관측기(DOB) 경직 끌림 추정 + C1 삼중 굴곡(Hip/Knee/Ankle DF) 부스트 | **`6.5 Hz` RBJ Biquad Notch**로 `5–8 Hz` 클로누스 발진 억제 + RMS 감쇠 추가 |
| **과경직 보호** | MAS 4 급격한 경직 저항 시 양보 가드(Spasm-Yield Guard) | **초기 유각(`< 0.45`) `TRIP_ELEVATING`** (+4.5 cm 상승) / **후기 유각(`>= 0.45`) `TRIP_LOWERING`** (조기 착지) |
| **실시간 코드** | Zero-heap C99/C++20 내보내기 | Zero-heap `gait_master_fsm_and_recovery.h` / `.hpp` 통합 내보내기 |

---

## 2. 5대 제어 빈틈 보강 요약

### 2.1 임상 마스터 FSM 및 명령 우선순위 중재기 (`IEC 80601-2-78`)
- **우선순위:** `HW_ESTOP (4) > THERAPIST_PENDANT (3) > CRUTCH_UI (2) > BLE_APP (1)`
- **15개 상태:** `OFF`, `CALIBRATING`, `SEATED`, `STAND_PREP`, `STANDING`, `WALK_FORWARD`, `TURN_LEFT`, `TURN_RIGHT`, `PIVOT_LEFT`, `PIVOT_RIGHT`, `WALK_BACKWARD`, `STAIR_RAMP`, `TRIP_SLIP_RECOVERY`, `FALL_MITIGATION`, `ESTOP_LATCHED`
- **강제 인터록:**
  - `HW_ESTOP`는 모든 상태에서 즉시 `ESTOP_LATCHED` 진입; `sto_ok=True` 조건 하에 **`THERAPIST_PENDANT`만 해제 가능** (`BLE_APP`/`CRUTCH_UI` 불가).
  - `BLE_APP`는 기본(`allow_ble_locomotion=False`)으로 보행/기립 전이 명령 차단.
  - 미보정(`calibrated=False`) 상태 기립(STS) 차단.
  - 보행 중 `SEATED`/`OFF` 직행 차단(반드시 `STANDING` 경유).
  - 보행 모드 간 전환 시 양발 지지(`double_stance=True`) + 저속(`|v_com| <= 0.15 m/s`) 필수.

### 2.2 회전(`Curved`/`Pivot`) 및 후진(`Backward`) 보행
- **곡선 보행(`curved_left`/`curved_right`):** 외측 보폭 `L_outer = L_nom (R + W/2)/R >` 내측 보폭 `L_inner = L_nom max(0.35, (R - W/2)/R)`, 구심력 횡방향 ZMP 오프셋 `dy = (v²/R)(z_c/g)`(안전 여유 내 클램프), 고관절 요 `Δψ = L_nom/R`.
- **제자리 피벗(`pivot_left`/`pivot_right`):** 전후 보폭 `0 m`, 골반 폭 지지 유지, 스텝당 요 `<= 20°`, 여유고 `+1.0 cm`.
- **후진 보행(`backward`):** 보폭 크기 `<= 0.30 m` (발 길이 `1.15×` 상한 병행), 속도 `<= 0.45 m/s`, 여유고 `+1.5 cm`, 발목 배굴 `+0.08 rad`.

### 2.3 걸림(`Trip`) · 미끄러짐(`Slip`) · 낙상 완화(`Fall Mitigation`)
- Eng et al. (1994) 전략 계층화: `FALL_MITIGATION` (`|pitch| > 0.48 rad` / `|roll| > 0.35 rad` / `icp_margin < -0.18 m`, 체중 비례 점성 스쿼트 감속·추진 0) `>` `SLIP_BRAKE` (`|v_slip| > 0.25 m/s`, 지지측 제동 + 빠른 착지) `>` `TRIP_ELEVATING` (`phase < 0.45`) / `TRIP_LOWERING` (`phase >= 0.45`).

### 2.4 `5–8 Hz` 클로누스 억제 & sEMG `MDF` 근피로 적응형 AAN
- **Direct-Form-II Transposed RBJ Biquad Notch:** `f0 = 6.5 Hz, Q = 2.0, fs = 200.0 Hz` → `6.5 Hz` 대역 **`>= 12 dB` 감쇠**, `1.0 Hz` 보행 기본파 손실 `<= 1.5 dB`.
- 대역 제거 성분 RMS가 임계치 초과 시 비례 점성 감쇠(`clonus_damping_nm_s_rad`) 자동 부가.
- **sEMG `MDF` 피로 추적 (De Luca, 1984):** 중앙주파수 저하 비율로 피로 지수 `FI ∈ [0, 1]`을 산출해 AAN 보조 배율을 `1.0 → 1.35×`로 속도 제한(`0.25/s`) 적응.

### 2.5 온라인 ICP 발디딤 재계획 & 트레드밀/BWS 모드 전환
- Pratt et al. (2006) 3D-LIPM Capture Point를 환자 다리 가동 범위 `0.78 × (thigh_len + shank_len)`로 클램프하고 C2 5차 스플라인으로 스윙 궤적 재계획.
- 트레드밀 모드에서 `v_eff = belt_speed + v_com_rel`, 체중 지지(`BWS 0–60%`)에 따라 지지측 토크만 `clamp(1 - bws/100, 0.40, 1.00)` 스케일링(유각측 중력/관성 보상 `1.0` 유지).

---

## 3. 환자 인체 치수 전파 (Skills #1–#3)

| 스킬 | 스크립트 | 추가 API / CLI |
| :--- | :--- | :--- |
| **Skill #1** | [`balance_and_mpc.py`](../skills/gait-robotics-algorithms/scripts/balance_and_mpc.py) | `zmp_bounds_from_foot(foot_len_m, foot_width_m, pelvis_width_m, safety_margin_m)` · `--foot-len/--foot-width/--pelvis-width/--com-height` |
| **Skill #2** | [`active_leg_dynamics_ctc.py`](../skills/gait-robot-active-control-software/scripts/active_leg_dynamics_ctc.py) | `PlanarLeg2DOF.from_anthropometry(...)` (Winter 2009) · `--mass/--thigh-len/--shank-len/--foot-len` |
| **Skill #2** | [`active_controller_codegen.py`](../skills/gait-robot-active-control-software/scripts/active_controller_codegen.py) | `scale_spec_for_anthropometry(...)` · `--mass/--thigh-len/--shank-len/--foot-len` |
| **Skill #3** | [`ros2_package_generator.py`](../skills/gait-robot-ros2-integration/scripts/ros2_package_generator.py) | `config/controllers.yaml` 내 `anthropometry:` 7필드 블록 · `--mass/--thigh-len/--shank-len/--foot-len/--foot-width/--ankle-height/--pelvis-width` |

---

## 4. 주요 검증 문헌 및 표준

1. Eng, J. J., Winter, D. A., & Patla, A. E. (1994). *Strategies for recovery from a trip in early and late swing during human walking.* Exp. Brain Res., 102(2), 339–349.
2. Hof, A. L., Gazendam, M. G. J., & Sinke, W. E. (2005). *The condition for dynamic stability.* J. Biomech., 38(1), 1–8.
3. Pratt, J., Carff, J., Drakunov, S., & Goswami, A. (2006). *Capture Point: A step toward humanoid push recovery.* IEEE-RAS Humanoids.
4. Winter, D. A. (2009). *Biomechanics and Motor Control of Human Movement* (4th ed.). Wiley.
5. De Luca, C. J. (1984). *Myoelectrical manifestations of localized muscular fatigue in humans.* Crit. Rev. Biomed. Eng., 11(4), 251–279.
6. Hidler, J. M., & Rymer, W. Z. (1999). *A simulation study of reflex instability in spasticity: origins of clonus.* IEEE TNSRE, 7(3), 327–340.
7. **IEC 80601-2-78:2019 + AMD1:2024** — 재활·보조·대체용 의료용 로봇의 기본 안전 및 필수 성능.
