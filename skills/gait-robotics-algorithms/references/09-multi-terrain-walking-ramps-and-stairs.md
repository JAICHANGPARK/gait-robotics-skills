# 09. 다지형 보행 알고리즘 설계 (평지·경사 오르기/내리기·계단 오르기/내리기)

실제 일상생활 및 병원 재활 환경에서는 평지 걷기(`level_walk`)뿐 아니라 **경사 오르기(`ramp_ascent`)**, **경사 내려가기(`ramp_descent`)**, **계단 오르기(`stair_ascent`)**, **계단 내려가기(`stair_descent`)** 5대 보행 모드에 맞춘 기준 궤적·토크 배율·ROM 한계·전력 방향(동심 상승 vs 편심 회생제동)을 모두 생성할 수 있어야 합니다.

---

## 1. 5대 보행 지형별 생체역학·토크·에너지 비교

| 보행 모드 | 기본 지형 파라미터 | 고관절 / 무릎 / 발목 대표 피크 ROM | 토크 배율 (vs 평지) | 일률(Power) 방향 & 전장부 영향 |
| :--- | :--- | :--- | :---: | :--- |
| **`level_walk`** | 평지 (`0°`) | `Hip -10..28°` / `Knee 5..60°` / `Ankle -15..10°` | `1.00×` | 입·유각 균형 (`P ≈ baseline`) |
| **`ramp_ascent`** | 오르막 **`+8°`** | `Hip -5..40°` / `Knee 5..62°` / `Ankle -12..18°` | `1.28×` | **양(+)의 상승 일률**: $P_{\text{slope}} = m g v \sin\theta$ 추가 |
| **`ramp_descent`** | 내리막 **`-8°`** | `Hip -10..25°` / `Knee 10..68°` / `Ankle -18..14°` | `1.22×` | **음(-)의 회생 제동(Regen)**: 브레이크 초퍼 필수 |
| **`stair_ascent`** | 계단 단차 **`0.175 m`** | `Hip 10..66°` / `Knee 10..96°` / `Ankle -14..20°` | **`1.65×`** | **최대 양(+)의 상승 일률**: $P_{\text{stair}} = m g h_{\text{riser}} / t_{\text{step}}$ |
| **`stair_descent`** | 계단 단차 **`0.175 m`** | `Hip 5..40°` / `Knee 12..98°` / `Ankle -20..18°` | `1.45×` | **최대 편심 제동 / 회생**: 무릎 꺾임 방지 감쇠(Anti-buckle) |

*(참고: Winter, *Biomechanics and Motor Control of Human Movement*, 4th ed., Wiley, 2009 기반 대표 보행 패턴 근사)*

---

## 2. 지형 전환 상태기계 & C1 부드러운 코사인 블렌딩

지형 모드 전환 시 기준 궤적($q_{\text{ref}}$), 임피던스 게인($K_p, K_d$), ROM 한계가 불연속적으로 점프하면 **토크 스파이크와 낙상 위험**이 발생합니다.

1. **상위 지형 분류:** [`gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py`](../../gait-robot-lightweight-daily-wearable/scripts/minimal_sensor_classifier.py) (허벅지/정강이 IMU 피치 + 보행 주기 피처)로 5모드를 분류하고 **`150–250 ms` 히스테리시스(dwell-time)**로 오검출을 방지합니다.
2. **C1 코사인 블렌딩 (`T_blend = 0.25 s`):**
   $$\alpha(u) = \frac{1}{2}\left(1 - \cos(\pi u)\right), \quad u = \text{clip}\left(\frac{t - t_{\text{switch}}}{T_{\text{blend}}}, 0, 1\right)$$
   $$q_{\text{ref}}(t) = (1 - \alpha) q_{\text{prev}}(\phi) + \alpha q_{\text{next}}(\phi)$$
   - 전환 경계에서 속도와 토크 미분이 연속(C1)이 되어 환자가 이질감 없이 지형을 전환합니다.

---

## 3. 계단·경사 전용 안전 엔벨로프

- **계단 오르기(`stair_ascent`) 발끝 여유(MTC):** 계단 코(nosing) 걸림을 막기 위해 유각기 무릎 최대 ROM 상한을 평지 `1.65 rad`에서 **`1.90 rad`**, 고관절 굴곡 상한을 `1.20 rad`에서 **`1.42 rad`**로 안전하게 확장하되 **Ames 2차 HOCBF** 필터는 항상 활성화합니다.
- **계단·경사 내려가기(`stair_descent`, `ramp_descent`) Anti-Buckle:** 입각기 체중 수용 시 무릎 굴곡 속도가 임계치를 넘지 않도록 **고점성 편심 감쇠(`kd_scale = 1.35–1.55×`)**를 부여하고, 회생 전력이 DC-Link 버스로 역류하므로 [`gait-robot-pcb-hardware-design`](../../gait-robot-pcb-hardware-design/SKILL.md)의 **능동 브레이크 초퍼 저항** 정격을 반드시 확인합니다.

---

## 4. 원클릭 다지형 코드 생성 명령

```bash
python3 skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --terrain multi_terrain --slope-deg 8.0 --stair-riser-m 0.175 \
  --height 1.72 --mass 70 --out-dir ./my_multiterrain_robot
```

생성된 번들에는 `python/normal_gait_controller.py --simulate --terrain all`, 무동적할당 **`cpp/multi_terrain_gait_controller.hpp`**, 임베디드 **`c/stm32_multi_terrain_controller.h`**가 모두 포함됩니다.
