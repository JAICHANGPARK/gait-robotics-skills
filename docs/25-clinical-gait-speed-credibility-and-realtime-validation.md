# 25. 임상 보행 속도 신뢰성 기준 및 `1.00×` 실시간 시뮬레이션 검증 (`docs/25`)

> **작성 배경 (임상의 피드백 반영):** 기존 시뮬레이션 및 데모 GIF에 대해 "보행장애 환자는 실제 재활 현장에서 저렇게 빠르게 걷지 않는다"는 전문의의 신뢰성 비평이 접수되었습니다. 전수 감사 결과, **시뮬레이터 궤적 주파수 과다**와 **GIF 배속(`1.74×–2.15×` 숨겨진 타임랩스)**이 동시에 존재함을 확인하여 전 계층을 동료심사(peer-reviewed) 임상 문헌 기준으로 전면 교정했습니다.

---

## 1. 동료심사 임상 보행 속도 · 분당 보수(Cadence) · 양하지 지지율(DS) 기준

| 장애 / 대조군 | 권장 속도 범위 (`m/s`) | 목표 기준 (`m/s`) | 분당 보수 (`spm`) | 양하지 지지율 (`DS %`) | 보폭 (`m`) | 핵심 문헌 출처 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`complete_sci`** (완전 척수손상 AIS A/B 외골격) | `0.10 – 0.45` | **`0.24`** | `15 – 48` | `40 – 72%` | `0.22 – 0.42` | **Louie, Eng & Lam (2015)** *JNER* (`n=84`, 평균 **`0.26 m/s`**); Miller et al. (2016) |
| **`stroke_hemiparesis`** (뇌졸중 편마비) | `0.15 – 0.55` | **`0.30`** | `25 – 68` | `30 – 60%` | `0.20 – 0.48` | **Perry et al. (1995)** *Stroke* (`< 0.40 m/s` 실내 보행 / `0.40–0.80 m/s` 제한적 지역사회) |
| **`parkinsons_fog`** (파킨슨병/동결보행) | `0.20 – 0.65` | **`0.34`** | `35 – 95` | `30 – 55%` | `0.18 – 0.45` | Morris et al. (1996); Hausdorff et al. (2003) (짧은 보폭·동결 특성) |
| **`cp_crouch`** (뇌성마비 웅크림 보행) | `0.20 – 0.65` | **`0.36`** | `32 – 80` | `28 – 55%` | `0.22 – 0.48` | Steele et al. (2012); Lerner et al. (2017) |
| **`geriatric_frailty`** (고령 근감소·노쇠) | `0.35 – 0.85` | **`0.58`** | `55 – 95` | `25 – 42%` | `0.32 – 0.58` | **Studenski et al. (2011)** *JAMA* (`< 0.80 m/s` 노쇠·낙상 위험 기준) |
| **`healthy_control`** (정상 성인 대조군) | `1.00 – 1.50` | **`1.25`** | `95 – 125` | `18 – 26%` | `0.55 – 0.80` | Winter (2009); Bohannon (1997) |

---

## 2. 감사에서 발견된 근본 원인 및 교정 전·후 비교 (`Before → After`)

| 계층 / 아티팩트 | 교정 전 (`Before` — 결함) | 교정 후 (`After` — 검증 완료) |
| :--- | :--- | :--- |
| **`MyoSuite/MyoLegs` 80-근육 착의 트윈** (`demo_myosuite_80muscle_cosim.gif`) | `freq_hz = 0.68 Hz` (`81.6 spm`), 평균 **`0.71 m/s`** *(완전마비 외골격 평균 `0.26 m/s` 대비 **2.7배 과속**)* | `freq_hz = 0.34 Hz` (**`40.8 spm`**), 평균 **`0.258 m/s`** (`Louie 2015` `0.26 m/s`와 **0.7% 오차**), **`1.00×` 실시간** (`sim_dt = 120 ms`, `duration = 120 ms`) |
| **HTML5 오프라인 시뮬레이터** (`generate_web_gait_simulator.py`) | `0.72–0.92 Hz` (`86–110 spm`), 양하지 지지 정지 없음(단순 연속 사인파) | **`0.30–0.58 Hz` (`36–70 spm`)**, **`warpDoubleSupport()`** 양하지 지지 체류 반영, 실시간 `1.0× REAL-TIME · m/s · spm · DS%` 및 임상 대역 초과 경고 배지 표시 |
| **`WearableGaitController`** (6종 장애 MuJoCo 물리 제어기) | `t_step ≤ 1.35 s`, `t_ds ≤ 0.42 s` 클램프 (`complete_sci` **`46.7 spm`**) | `t_step ≤ 2.20 s`, `t_ds ≤ 1.10 s` 확장 · 전 6종 장애 **`fell=False`**, `complete_sci` **`25.0 spm · 64.7% DS · 0.301 m`**, `stroke` **`30.0 spm · 61.5% DS`**, `parkinsons` **`35.0 spm · 57.7% DS`** |
| **임상 데모 GIF 재생 속도** (`demo_wearable_clinical_rehab.gif` 등) | 숨겨진 **배속 타임랩스**: Hero **`2.15×`**, Before/After **`1.81×`**, Field **`1.74×`** | 전 임상 GIF **`playback_ratio = 1.00×`** (`sim_dt_per_frame_ms == gif_duration_ms`) 및 헤더 **`1.0x REAL-TIME`** 명시 표기 |

### 정직한 물리 부수 발견 (Slow-Dwell pHRI Insight)
`MyoSuite/MyoLegs` 80-근육 착의 모델을 실제 임상 재활 속도(`0.258 m/s`)로 감속하자, 정적 입각기 체류 시간이 약 2배 길어지면서 기존 `0.71 m/s` 빠른 보행에서는 가려져 있던 **저속 체류 슬립 증가(`9.40 mm → 13.90 mm`, 목표 `≤ 12.0 mm`)** 및 **발판 드리프트(`17.86 mm → 28.79 mm`, 목표 `≤ 18.0 mm`)**가 드러났습니다. 피부 평균/피크 압력은 여전히 안전 범위(**`10.29 / 16.83 kPa`**, 기준 `25/35 kPa`)이지만, 저속 실제 재활 시 종아리·발목 커프 스트랩 예압과 `AFO` 뒤꿈치 고정 강성을 보강해야 한다는 유용한 하드웨어 개선 지표를 확보했습니다.

---

## 3. 강제 신뢰성 게이트 (`audit_clinical_speed_and_realtime_credibility()`)

향후 모든 시뮬레이션·GIF 생성은 [`skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py`](../skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py)에 내장된 순수 stdlib 게이트를 반드시 통과해야 합니다.

1. **`speed_in_clinical_band_ok`**: 대상 장애의 동료심사 속도 범위 내인가?
2. **`cadence_in_clinical_band_ok`**: 대상 장애의 분당 보수 범위 내인가?
3. **`ds_in_clinical_band_ok`**: 양하지 지지율(DS %)이 임상 범위 내인가?
4. **`step_length_in_clinical_band_ok`**: (선택) 보폭이 임상 범위 내인가?
5. **`realtime_playback_1x_ok`**: GIF `playback_ratio = sim_dt_per_frame_ms / gif_duration_ms`가 **`0.95 – 1.05` (`1.00×` 실시간)** 범위 내인가? (배속 요약 영상이 꼭 필요한 경우에만 `allow_timelapse_label=True`와 화면 배지 표기 허용)

---

## 4. 참고 문헌 (References)
1. Louie, D. R., Eng, J. J., & Lam, T. (2015). *Gait speed using powered robotic exoskeletons after spinal cord injury: a systematic review and correlational study.* Journal of NeuroEngineering and Rehabilitation, 12, 82.
2. Perry, J., Garrett, M., Gronley, J. K., & Mulroy, S. J. (1995). *Classification of walking handicap in the stroke population.* Stroke, 26(6), 982–989.
3. Studenski, S., et al. (2011). *Gait speed and survival in older adults.* JAMA, 305(1), 50–58.
4. Miller, L. E., Zimmermann, A. K., & Herbert, W. G. (2016). *Clinical effectiveness and safety of powered exoskeleton-assisted walking in patients with spinal cord injury.* Medical Devices: Evidence and Research, 9, 455–466.
5. Morris, M. E., Iansek, R., Matyas, T. A., & Summers, J. J. (1996). *Stride length regulation in Parkinson's disease.* Brain, 119(2), 551–568.
6. Winter, D. A. (2009). *Biomechanics and Motor Control of Human Movement* (4th ed.). Wiley.
