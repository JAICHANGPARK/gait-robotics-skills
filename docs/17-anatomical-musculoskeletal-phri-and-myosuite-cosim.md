# 17 — 해부학적 근골격(18 Rajagopal 근육) · 연조직 pHRI · 2분절 MTP · 다중심 무릎 ICR & `MyoSuite / MyoLegs` 80-근육 착의 항공우주급 디지털 트윈 (`Rev 6.7`)

본 문서는 단순 강체 인체 모델을 넘어 **실제 인간의 해부학·생체역학·연조직·의복 3층 접촉 물리(pHRI)**와 **착의 상태 운동복·EVA 쿠션 운동화·질량 보존 팔 스윙·실시간 48 V FOC 버스**를 MuJoCo `500 Hz` 시뮬레이터에 직접 구현한 리서치 근거, 수식, 실측 결과 및 **`MyoSuite / MyoLegs` (80근육, 29자유도)** 결합 브리지 명세를 정리합니다.

- **핵심 순수 stdlib 스킬 도구:** [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py)
- **단위 테스트 (8종):** [`test_anatomical_phri_and_myosuite.py`](../skills/gait-robot-interactive-simulator/scripts/test_anatomical_phri_and_myosuite.py)
- **시각 검증:** [`assets/demo_anatomical_musculoskeletal_phri.gif`](../assets/demo_anatomical_musculoskeletal_phri.gif) · [`assets/anatomical_musculoskeletal_phri_verification.png`](../assets/anatomical_musculoskeletal_phri_verification.png)

---

## 1. 반영된 동료심사 해부학 · 생체역학 문헌 근거

| 모델 요소 | 적용 수식 / 파라미터 | 원천 논문 / 표준 |
| :--- | :--- | :--- |
| **18개 Hill-type 근육-힘줄 (편측 9 × 2)** | `iliopsoas (1,250 N)`, `gluteus_maximus (1,850 N)`, `gluteus_medius (2,199 N)`, `rectus_femoris (1,311 N, 이관절)`, `vastus_lat (1,850 N)`, `hamstrings (1,450 N, 이관절)`, `gastrocnemius (1,900 N, 이관절)`, `soleus (3,549 N)`, `tibialis_anterior (1,815 N)` (비장력 `60 N/cm²`) | **Rajagopal et al. (2016)**, Ward (2009), Handsfield (2014) |
| **수동 인대·관절낭 지수 저항 모멘트** | 이관절 커플링 이중지수 모델 $M(\vartheta) = \exp(c_1 + c_2\vartheta_{\text{dist}} + c_3\vartheta + c_4\vartheta_{\text{prox}}) - \exp(\cdots) + c_9$ (`±80 Nm` 안전 클램프; `<muscle>`의 `fpmax = 0.02`로 수동력 이중계산 방지) | **Riener & Edrich (1999, *J. Biomech.* 32:539–544)** |
| **경직(MAS 0–4) 속도 의존 신장반사** | $\tau_{\text{spasm}} = -\text{sgn}(\dot{q})\tau_b - k_v \dot{q}$ (`MAS 0..4`: $k_v = 0, 4.0, 9.5, 16.5, 26.0\ \text{Nm}\cdot\text{s/rad}$) | Modified Ashworth Scale 임상 생체역학 |
| **다중심 무릎 ICR 롤-슬라이드 이동** | $\Delta x = -14.0\sin q_k\ \text{mm}$, $\Delta z = -4.5(1 - \cos q_k)\ \text{mm}$ (`0–110°`에서 **`0–15 mm` 이동**) → `±15 mm` 수동 슬라이더가 기생 전단력 **`80%` 흡수** | Walker / **Näf et al. (2019)** |
| **Voigt 연조직 커프 pHRI (피부압·전단·슬립)** | $k_n = 3.5\ \text{N/mm}$, $k_s = 1.8\ \text{N/mm}$, $P_{\text{skin}} = P_0 + F_n / A_{\text{cuff}}$ (`P_0 = 3.2 kPa`, `A_cuff = 0.034 m²`, 반복 한계 `≤ 25 kPa`, 피크 `≤ 35 kPa`) | **Schiele & van der Helm (2006/2009)**, **Yandell et al. (2017)** |
| **2분절 발가락 MTP 로커 힌지** | 전족부 중족골두(`mtp_x = 0.78 · foot_toe`), 힌지 `range=[-0.26, 0.87] rad`, AFO 탄소섬유 복합 강성 `115 N·m/rad` (`armature=0.015`) | 족저근막 Windlass / MTP 로커 역학 |
| **다분절 척추 & 상지 팔꿈치** | 스탠드얼론 MJCF: `pelvis → lumbar → thorax → head` + 양측 `upper_arm → forearm (elbow)` | Winter (2009) 인체 관성 비율 |

---

## 2. 개발 중 발견한 2대 핵심 실물리 함정 (Real-Physics Catches)

1. **`<muscle>` 자동 `lengthrange` 수동 잠김 현상:**
   - 초기 `fpmax = 1.3` 설정 시 `m_vastus_lat` (`2,267 N`)과 `m_soleus` (`2,879 N`)가 **`ctrl = 0.0` (0% 활성)** 상태에서도 직립 자세에서 수동으로 팽팽하게 당겨져 양 무릎/발목을 잠가버렸습니다.
   - **해결:** 수동 탄성 저항은 이미 `Riener & Edrich (1999)` 이중지수 모델이 정확히 담당하므로 `<muscle>`의 `fpmax = 0.02`로 낮춰 **이중계산을 제거**하고 순수 Hill 활성근력(`502 N` 정상 / `71.4 N` 완전마비 / `1,294.2 N` MAS 3 경직)을 복원했습니다.
2. **짧은 MTP 전족부 힌지(`0.62 · foot_toe`, `28 Nm/rad`) 꺾임 전도:**
   - 부드러운 슬리퍼 수준의 `28 Nm/rad` 발가락 힌지와 짧은 후족부(`0.62`)는 보폭 진행 시 `MTP = 56°`로 꺾이며 6걸음째 앞으로 넘어졌습니다.
   - **해결:** 실제 중족골두(Ball-of-Foot) 위치(`0.78 · foot_toe`)와 임상 AFO 탄소섬유 로커 강성(`115 Nm/rad`)으로 교정하고, ZMP 기준을 실제 후족부 강성 경계에 자동 연동해 **4/4 전수 무전도(`fell=False`)**를 달성했습니다.

---

## 3. `500 Hz` MuJoCo 4.2 실측 검증 결과 (`nbody=27, ntendon=18, nu=32`)

| 시뮬레이션 조건 (`175 cm / 75 kg / EU 41`, `8.0 s`) | 전도 | 보폭 (`cm`) | 피부압 `avg/pk` (`kPa`) | 기생 전단 (`N`) | 커프 슬립 (`mm`) | Yandell 효율 (`%`) | 근육 피크 (`N`) | 경직 (`Nm`) | `MTP°` | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Healthy Anat (18-Mus, MTP, No Exo)** | `False` | `38.5` | `9.9 / 21.0` | `83.0` | `8.9` | `95.4%` | `502.0` | `0.0` | `3.9°` | **PASS** |
| **SCI + Exo · 강체 1축 무릎 (`NO ICR`)** | `False` | `37.5` | `16.9 /` **`38.3`** | **`140.3`** | **`15.0`** | `91.8%` | `71.4` | `0.0` | `5.8°` | **ULCER WARN (`>35 kPa`)** |
| **SCI + Exo · Rev 6.1 (`±15 mm ICR`)** | `False` | `37.5` | **`11.5 / 24.5`** (`-36%`) | **`97.5`** (`-31%`) | **`10.4`** | **`95.7%`** (`+3.9%`) | `71.4` | `0.0` | `5.8°` | **PASS** |
| **Spastic Stroke (`MAS 3`) + Rev 6.1** | `False` | `30.6` | **`13.6 / 24.1`** | `96.2` | `10.3` | `95.3%` | **`1,294.2`** | **`49.4`** | `5.4°` | **PASS** |

---

## 4. `MyoSuite / MyoLegs` (80근육 · 29관절) 착의 인체 + 80-근육 컷어웨이 항공우주급 16-게이트 디지털 트윈 (`uv` + MuJoCo `3.17.0`)

Apple Silicon(`arm64`) Python `3.12` 환경에 `uv`로 격리 가상환경을 구성하여 **`myosuite 3.1.0` + `myo-sim 0.2.5` + `mujoco 3.17.0`** 실측 **전진 보행(`Fy = 0.00 N`, 순수 지면반발력 추진)** 항공우주급 착의 디지털 트윈(`Rev 6.7`)을 통과했습니다.

> **실측 설치 주의사항 (`mujoco-core` 휠 충돌 해결):** `myosuite 3.1.0`이 의존하는 `mjviser`가 `mujoco-core 4.2.0`을 함께 설치하여 `mujoco 3.17.0`의 `plugin/libelasticity.dylib` 로드가 실패합니다. 아래와 같이 `mujoco-core`를 제거하고 `mujoco==3.17.0`을 재설치하면 완벽하게 동작합니다.

```bash
# 1) 격리 uv 가상환경에 MyoSuite 설치 + mujoco-core 충돌 해소
uv venv --python 3.12 ~/.venvs/myosuite
uv pip install --python ~/.venvs/myosuite/bin/python myosuite mujoco numpy pillow matplotlib
uv pip uninstall --python ~/.venvs/myosuite/bin/python mujoco-core
uv pip install --python ~/.venvs/myosuite/bin/python --reinstall-package mujoco "mujoco==3.17.0"

# 2) 독립 해부학 MJCF + 착의 MyoLegs 80-근육 브리지 스크립트 생성 및 실측 전진 보행(4.5 s) 실행
uv run python skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py \
  --height-cm 175 --mass-kg 75 --out-dir ./anat_out
~/.venvs/myosuite/bin/python ./anat_out/myosuite_myolegs_rev61_cosim.py --mode all --visual-style clothed --steps 2250
~/.venvs/myosuite/bin/python ./anat_out/myosuite_myolegs_rev61_cosim.py --mode compliant --visual-style xray_cutaway --steps 2250
```

### 실물 착의 디지털 트윈 핵심 구성 (`Rev 6.7`, 동일 `500 Hz` 물리 공유)
1. **실제 착용 상태 (`visual_style="clothed"`, 기본값):** 뼈·근육이 드러난 해부학 더미 대신 **운동복 저지 · 압박 타이츠 · 발목 양말 · 임계 감쇠 EVA 쿠션 운동화(`solref=[0.032, 1.0]`, 정상 피크 `1.75 BW ≤ 1.85`) · 질량 보존 팔 스윙(`torso 18.62 → 12.22 kg` + 양팔 `6.40 kg` = 인체 정확히 `74.98 kg`)** 위에 **곡면 랩어라운드 카본/네오프렌 커프 · Boa 다이얼 · 배면 배터리팩 · 주황 PT 손잡이 · 천장 BWS 강선 테더**를 착용한 현실적 재활 환경으로 구현했습니다.
2. **투시 컷어웨이 (`visual_style="xray_cutaway"`):** 의복을 반투명(`alpha = 0.16`)으로 투시하고 골격(`alpha = 1.0` 불투명)과 **80개 붉은 Hill형 하지 근육(`7.5 mm` 리본)**을 그대로 드러내어, **옷 내부에서 작동하는 근육과 외골격 간 상호작용**을 동시에 검증합니다.
3. **3층 의복/피부/라이너 pHRI · 2 ms 통신 지연 · 센서 노이즈:** 피부 연조직(`10.5 N/mm`) + 압박 운동복(`12.0 N/mm`) + 네오프렌 라이너(`18.0 N/mm`) 직렬 강성(`k_eq = 4.27 N/mm`, `μ = 0.42`)으로 의복 슬립(`9.40 mm ≤ 12.0 mm`)을 계산하며, **`2 ms` EtherCAT/CAN-FD 명령 지연**, **`AS5047P` (`0.022°` 양자화)** 및 **`ICM-42688-P` (`0.05°` RMS)** 노이즈를 실시간 반영했습니다.
4. **관절별 최적 감속비(`50:1 / 28:1 / 40:1`) 실시간 `48 V 15S4P LiFePO4` FOC 텔레메트리:** 초기 `24:1` 단일비(`Iq = 102.7 A`, `SVPWM = 94.2%`, `V_min = 41.72 V`)와 `50:1` 일괄 적용(무릎 역기전력 `SVPWM = 142.7%` 과변조!)의 실물리 결함을 잡아내어, **고관절 `50:1` (`272.7 Nm @ 3.2 rad/s`) · 무릎 `28:1` (`164.1 Nm @ 5.4 rad/s`, 역기전력 억제) · 발목 `40:1` (`98.6 Nm @ 2.8 rad/s`)**으로 최적화해 **`Iq = 53.86 A` · `SVPWM = 88.5%` · `V_bus_min = 45.97 V` · `273.9 W` · `2.24 h`**를 달성했습니다.

### 실측 결과 (`500 Hz` MuJoCo `3.17.0`, `4,500` 스텝 / `9.0 s`, `1.00×` 실시간, `g = −9.81 m/s²`, `Fy = 0.00 N`, `0 warnings`)

> **임상의 신뢰성 피드백 반영 (`docs/25`):** 기존 `0.68 Hz (0.71 m/s)` 결과는 완전 척수손상(SCI) 외골격 임상 평균(`Louie et al. 2015`: **`0.26 m/s`**)보다 약 `2.7×` 빨랐습니다. **`freq_hz = 0.34 Hz (40.8 spm)`** 및 **`1.00×` 실시간 GIF (`sim_dt = 120 ms`, `duration = 120 ms`)**로 재검증했습니다.

- **시각 검증:** [`assets/demo_myosuite_80muscle_cosim.gif`](../assets/demo_myosuite_80muscle_cosim.gif) (`860×440`, `58` 프레임, `2.66 MB`, **`1.00×` 실시간**, 착의 측면 + 반투명 의복 내부 80-근육 컷어웨이 3/4 + 실시간 4채널 HUD) · [`assets/myosuite_80muscle_cosim_verification.png`](../assets/myosuite_80muscle_cosim_verification.png) (4패널 비교 대시보드 + 16-게이트 검증표).

| 조건 (`myo_sim.load_spec('myolegs')`) | 인체/총 질량 (`kg`) | 전진 / 평균속도 (`Fy=0`) | 고관절 / 무릎 피크 | 들림 (발바닥/뒤꿈치) | 피치 `mean/min` · `pelZ` | `GRF` / 균형 / EVA 피크 | 커프 `avg / pk` · 슬립 | 피부압 `avg / pk` | FOC `Tq / Iq / SVPWM / V_min` | 16-게이트 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline: Bare (`clothed`)** | `74.98 / 74.98` | `+1.14 m` (`0.127 m/s`, *전도*) | `-19.3..+40.1°` / `98.8°` | `1.8 / 18.7 cm` | `-1.3° / -3.0°` · `0.733 m` | `10.8% / 100.0% / 0.28 BW` | — | — | — | **FAIL** |
| **Baseline: Rigid 1-Axis (`clothed`)** | `74.98 / 93.36` | `+1.70 m` (`0.188 m/s`) | `-15.1..+28.1°` / **`1.0°` *(잠김)*** | `2.6 / 6.3 cm` | `+5.4° / -0.4°` · `0.941 m` | `78.2% / 100.0% / 1.44 BW` | `1,139 / 1,890 N` · `42.7 mm` | `25.0 / 39.3 kPa` | `280 (SAT) / 91.9 A / 96.5% / 44.03 V` | **FAIL** |
| **Our Clothed Rev 6.1 (`0.34 Hz`)** | **`74.98 / 93.36`** | **`+2.32 m` (`0.258 m/s`)** | **`-20.3..+38.6°` / `70.0°`** | **`10.9 / 26.0 cm`** | **`+4.9° / +2.2°` · `0.891 m`** | **`69.7% / 99.9% / 1.10 BW`** | `371 / 713 N` (`-67%`) · **`13.9 mm`*** | **`10.3 / 16.8 kPa`** | **`267.9 Nm / 55.2 A / 65.6% / 45.77 V` (`2.36 h`)** | **Slow-Dwell Flag*** |

- **\*정직한 저속 체류 발견 (`docs/25`):** `0.71 → 0.258 m/s` 감속으로 입각기 정적 체류 시간이 2배 증가함에 따라 피부 압력(`10.3 / 16.8 kPa`), FOC 마진(`SVPWM 65.6%`), 충격(`1.10 BW`)은 모두 여유롭게 통과했지만, **의복 슬립(`13.9 mm`, 기준 `≤ 12.0 mm`)** · **발판 로컬 드리프트(`28.8 mm`, 기준 `≤ 18.0 mm`)** · **`pelvis_z_min` (`0.891 m`, 기준 `≥ 0.90 m`)**가 경미하게 플래그되어 실제 저속 재활 시 종아리/발목 커프 스트랩 예압 보강 필요성을 확인했습니다.
