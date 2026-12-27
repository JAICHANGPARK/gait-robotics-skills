# 13. 실시간 보행 오도메트리 — 이동거리 · 보행속도 · 보폭 · 케이던스 융합 추정 (`v1.41.0`)

> **핵심 문제:** 기존 스킬에는 IMU 자세 보정/ZUPT 플래그(`imu_attitude_and_motion_compensator.py`)와 사후 임상 분석기(`clinical_outcome_analyzer.py`)만 있었고, **센서 데이터로 실시간 이동거리(`m`), 보행속도(`m/s`), 보폭(`step/stride length`), 케이던스(`steps/min`), `10MWT`/`6MWT`를 산출하는 알고리즘**이 비어 있었습니다.  
> **구현 스크립트:** [`gait_odometry_and_spatiotemporal_estimator.py`](../skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py) · **연계 문서:** [01 임상 연구](./01-gait-disorders-clinical-research.md) · [10 버스 아키텍처](./10-joint-to-central-sensor-bus-architecture.md) · [12 엔코더 리서치](./12-motor-angle-encoders-magnetic-offaxis-inductive.md)

---

## 1. 듀얼 방식 융합 아키텍처 (FK + ZUPT Strapdown INS)

```mermaid
flowchart LR
  ENC["관절 엔코더 + 골반 IMU"] --> FK["Stance-Foot 2-Link FK 오도메트리\n(드리프트 0, 6–12 DOF 주센서)"]
  IMU["발 IMU (중력 제거 가속도)"] --> ZUPT["유각기 적분 + ZUPT 선형 디트렌드\n(상수 바이어스 드리프트 제거, < 3 kg 겸용)"]
  FK --> FUSE["적응형 융합 (0.72 FK + 0.28 ZUPT)\n고장 시 FK_ONLY / ZUPT_ONLY 폴백"]
  ZUPT --> FUSE
  FUSE --> GATE["오검출 게이트\n(dt >= 0.25 s, dx >= 0.08 m, NaN 차단)"]
  GATE --> MET["누적 거리(m) · 속도(m/s) · 케이던스(spm)\n좌/우 SI(%) · 10MWT · 6MWT"]
```

---

## 2. 핵심 수식 요약

1. **지지발 기준 FK 보폭 (`6–12 DOF` 외골격):**
   - $x_{\text{foot}} = L_t \sin(\theta_p + q_h) + L_s \sin(\theta_p + q_h - q_k)$
   - $z_{\text{foot}} = -L_t \cos(\theta_p + q_h) - L_s \cos(\theta_p + q_h - q_k)$
   - $\Delta x_{\text{FK}} = \max(0,\; x_{\text{lead}} - x_{\text{trail}})$
2. **ZUPT 선형 속도 디트렌드 (`< 3 kg` 경량 보조기 · 엔코더 폴백):**
   - $v_{\text{corr}}[k] = v_{\text{raw}}[k] - \frac{k}{N - 1}\, v_{\text{raw}}[N - 1]$
   - 입각기(Midstance) 정지 구속으로 상수 가속도계 바이어스(`0.15 m/s²`)로 인한 드리프트를 사실상 제거합니다.
3. **오검출 방지 & 센서 불일치 감시:**
   - 제자리걸음·착석 떨림·진동은 `dt_step < 0.25 s` 또는 `dx < 0.08 m` 게이트로 차단합니다.
   - 두 센서가 모두 정상일 때 `|dx_fk - dx_zupt_step| > 0.20 m`이면 `divergence_alerts`를 증가시킵니다(발 미끄러짐·엔코더 오프셋·IMU 포화 조기 감지).
4. **자동 임상 지표 산출:**
   - **케이던스:** `60 / dt_step` (`steps/min`)
   - **Robinson 대칭성 지수(`SI %`):** `|L - R| / (0.5 * (L + R)) * 100`
   - **자동 `10MWT` (Flying-Start):** `2.0 m → 12.0 m` 구간을 선형 보간으로 계측해 `10.0 / (t_12 - t_2)` 산출 → [Perera (2006)](./01-gait-disorders-clinical-research.md) MCID(`0.05 / 0.10 m/s`)와 직접 연결
   - **자동 `6MWT`:** 6분 도달 전 `mean_speed × 360 s` 예상치, 도달 후 실측치 고정

---

## 3. 실행 예시 & C++20/C99 임베디드 내보내기

```bash
# 5대 시나리오 전체 검증 (평지 15m / 경량 ZUPT 전용 / 편마비 비대칭 / 제자리걸음 차단 / 8° 경사 상승)
uv run python skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py \
  --scenario all

# Zero-heap C++20 (.hpp) & ISO C99 (.h) 헤더 내보내기
uv run python skills/gait-robotics-algorithms/scripts/gait_odometry_and_spatiotemporal_estimator.py \
  --scenario normal_overground_15m --emit-headers --out-dir ./odometry_out
```

---

## 4. 검증 근거 논문
- **Foxlin, E. (2005)**, *IEEE CG&A*, 25(6):38–46 — 신발 장착 IMU ZUPT 보행자 항법
- **Skog, I. et al. (2010)**, *IEEE Trans. Biomed. Eng.*, 57(11):2657–2666 — SHOE Zero-Velocity Detector 평가
- **Robinson, R. O. et al. (1987)**, *J. Manipulative Physiol. Ther.*, 10(4):172–176 — 보행 대칭성 지수(SI)
- **Perera, S. et al. (2006)**, *J. Am. Geriatr. Soc.*, 54(5):743–749 — `10MWT` 보행속도 MCID(`0.05 / 0.10 m/s`)
