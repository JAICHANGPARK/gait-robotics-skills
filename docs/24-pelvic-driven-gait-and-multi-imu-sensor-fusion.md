# 24. 골반 추진 보행 의도 · Hip-Hiking 자동 보상 · 15-IMU 분산 관절 융합 (`v1.49.0`)

> **요약:** 본 문서는 보행장애 환자가 **골반과 허리의 힘으로 걷는 생체역학적 패턴**을 로봇이 억누르지 않고 **보행 의도(Intent) 및 클리어런스 보조로 전환**하며, **백팩(T8) + 천골 골반(S1) + 각 관절 분산 IMU(`15× ICM-42688-P`)**를 융합해 엔코더 교차검증 및 월드좌표계 중력보상까지 수행하는 [`pelvic_and_multi_imu_gait_controller.py`](../skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py)의 설계 명세서입니다.

---

## 1. 백팩 IMU vs 천골(S1) 골반 IMU 분리

- **문제:** 백팩 상단(`T8–L1`) IMU만 쓰면 요추 굽힘 때문에 실제 골반(`S1`) 각도와 `5–15°` 오차가 발생합니다.
- **해결:** `q_lumbar = conj(q_pelvis_s1) ⊗ q_backpack_t8`로 **상체 숙임**과 **실제 골반 움직임(Tilt / Obliquity / Yaw)**을 분리합니다. 단일 IMU 모드에서는 `single_imu_lumbar_uncertainty = True`와 보수적 게인(`0.85×`)을 자동 적용합니다.

---

## 2. 골반 추진 의도 트리거 & Anti-Fight 순응 해제

| 조건 / 파라미터 | 기본값 | 동작 |
| :--- | :---: | :--- |
| 골반 전방 기울임 (`pelvic_pitch`) | `≥ 4.0°` | 전방 추진 의도 |
| 지지발 측방 체중이동 (`pelvic_roll` + GRF 비) | `|roll| ≥ 3.0°`, `GRF ≥ 58%` | `STEP_INTENT_LEFT` / `RIGHT` 판별 |
| 유지 디바운스 / 재트리거 금지 | `80 ms` / `450 ms` | 노이즈·이중 트리거 차단 |
| **골반 PD 순응 해제 (`pelvic_compliance_scale`)** | **`0.25×` (`250 ms`)** | **환자와 힘겨루기 방지** |

---

## 3. 유각기 Hip-Hiking & 외전 보행(Circumduction) 자동 해소

- 유각 중기(`0.62 ≤ φ ≤ 0.90`)에서 **골반 치켜올림(`6.5°–12°`)**, **과회전(`10°–18°`)**, 또는 **대퇴 외전(`8°–15°`)**이 감지되면 골반을 억지로 누르지 않고, 대신 고관절 굴곡(`≤ 22 Nm`)·무릎 굴곡(`≤ 18 Nm`)·발목 배굴(`≤ 12 Nm`, 슬루율 `≤ 350 Nm/s`) 클리어런스 보조를 C1-부드럽게 증폭합니다.

---

## 4. 15-IMU 분산 관절 융합 · 엔코더 교차검증 · 월드좌표 중력보상

- **엔코더 vs IMU 교차검증:** 인접 세그먼트 IMU 상대 각도와 엔코더 차이가 `6.0°` 이상 `50 ms` 지속되면 **`ENCODER_IMU_MISMATCH`** 고장을 띄우고 IMU 각도로 즉시 폴백하며 안전 상한 캡(`0.40×`)을 적용합니다.
- **월드좌표계 중력보상:** 골반이 `10–20°` 기울어져 있을 때에도 대퇴·하퇴 IMU의 실제 월드 기울기를 사용해 정확한 $m g L_{\text{com}} \sin(\theta_{\text{world}})$ 피드포워드 토크를 계산합니다.

---

## 5. `uv` CLI & Zero-Heap C99/C++20 실행

```bash
uv run python skills/gait-robotics-algorithms/scripts/pelvic_and_multi_imu_gait_controller.py \
  --demo --out-dir ./pelvic_multi_imu_out

uv run python -m unittest -v skills/gait-robotics-algorithms/scripts/test_pelvic_and_multi_imu_controller.py
```

> **면책 고지:** 본 알고리즘과 생성된 C99/C++20 헤더는 연구·시뮬레이션·프로토타이핑 전용이며, 실제 임상 적용 전 공인 시험기관의 `IEC 80601-2-78` / `IEC 62304` / `ISO 14971` 검증과 인허가가 필수입니다.
