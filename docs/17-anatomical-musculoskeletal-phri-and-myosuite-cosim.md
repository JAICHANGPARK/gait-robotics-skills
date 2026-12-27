# 17 — 해부학적 근골격(18 Rajagopal 근육) · 연조직 pHRI · 2분절 MTP · 다중심 무릎 ICR & `MyoSuite / MyoLegs` 80-근육 공동 시뮬레이션 (`Rev 6.6`)

본 문서는 단순 강체 인체 모델을 넘어 **실제 인간의 해부학·생체역학·연조직 접촉 물리(pHRI)**를 MuJoCo `4.2` `500 Hz` 시뮬레이터에 직접 구현한 리서치 근거, 수식, 실측 결과 및 **`MyoSuite / MyoLegs` (80근육, 29자유도)** 결합 브리지 명세를 정리합니다.

- **핵심 순수 stdlib 스킬 도구:** [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py)
- **단위 테스트 (7종):** [`test_anatomical_phri_and_myosuite.py`](../skills/gait-robot-interactive-simulator/scripts/test_anatomical_phri_and_myosuite.py)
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

## 4. `MyoSuite / MyoLegs` (80근육 · 29관절) 실측 전진 보행 · 중력/GRF 보존 공동 시뮬레이션 (`uv` + MuJoCo `3.17.0`)

Apple Silicon(`arm64`) Python `3.12` 환경에 `uv`로 격리 가상환경을 구성하여 **`myosuite 3.1.0` + `myo-sim 0.2.5` + `mujoco 3.17.0`** 실측 **전진 보행(`Fy = 0.00 N`, 순수 지면반발력 추진)** 공동 시뮬레이션을 통과했습니다.

> **실측 설치 주의사항 (`mujoco-core` 휠 충돌 해결):** `myosuite 3.1.0`이 의존하는 `mjviser`가 `mujoco-core 4.2.0`을 함께 설치하여 `mujoco 3.17.0`의 `plugin/libelasticity.dylib` 로드가 실패합니다. 아래와 같이 `mujoco-core`를 제거하고 `mujoco==3.17.0`을 재설치하면 완벽하게 동작합니다.

```bash
# 1) 격리 uv 가상환경에 MyoSuite 설치 + mujoco-core 충돌 해소
uv venv --python 3.12 ~/.venvs/myosuite
uv pip install --python ~/.venvs/myosuite/bin/python myosuite mujoco numpy pillow matplotlib
uv pip uninstall --python ~/.venvs/myosuite/bin/python mujoco-core
uv pip install --python ~/.venvs/myosuite/bin/python --reinstall-package mujoco "mujoco==3.17.0"

# 2) 독립 해부학 MJCF + MyoLegs 80-근육 브리지 스크립트 생성 및 실측 전진 보행(4.0 s) 실행
python3 skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py \
  --height-cm 175 --mass-kg 75 --out-dir ./anat_out
~/.venvs/myosuite/bin/python ./anat_out/myosuite_myolegs_rev61_cosim.py --mode all --steps 2000
```

### 실측 중 잡아낸 핵심 결함 4건 (사용자 재검토 요청 기반 전수 교정)
1. **정적 원판(`y = 0`) 고정 버그 제거:** 초기 `-kp_xy * pos[1]`이 환자를 1.05 m 원판 중앙에 묶어 전진 보행을 차단하던 결함을 제거하고, `8 m` 임상 보행로(`0.5 m` 거리 눈금) 위에서 **`Fy = 0.00 N` 순수 지면반발력 추진**으로 전환했습니다.
2. **강체 1축 무릎(`mjEQ_WELD`) 잠김(`0.9°`) 규명 및 3D 컴플라이언트 해법:** 실제 `MyoLegs` 무릎은 `4°` 기울어진 축 + 병진(`translation1/2`) + 경골 스크루홈 회전(`rotation3`)이 결합되어 있어, 순수 1축 `[1,0,0]` 힌지를 용접하면 공중에서도 **`0.6°`로 잠깁니다.** **해부학적 축 정렬 + 임상 3D ICR 슬라이더(`X/Z ±10 mm`, `Y ±12 mm`) + 수동 스크루홈/외반순응 DOF**를 부여해 **`58.5°` 정상 굴곡 및 평균 커프 하중 `-75.4%`**를 달성했습니다.
3. **AFO 발판 이탈 · 후경 워터스키 자세 · 침하(`0.86 m`) 전수 교정:** 느슨한 발판 용접(`solref=0.024`) 및 약한 상체 자세 제어(`kp_rot=600`), 고관절 신전 부족(`Hr_min=+2.8°`)을 재검토로 적발해 **신발 스트랩 강성 용접(`solref=0.006` → 로컬 드리프트 `≤ 14.9 mm`), 고토크 서보(`hip 680 / knee 520 / ankle 280`, `-24°` 신전 목표), 자세 하네스(`kp_rot=2200, kd_rot=240`, `+3.5°` 전경)**로 교정하여 **실측 고관절 `-15.5° ~ +31.9°`, 골반 높이 `≥ 0.923 m`, 체간 피치 `≥ -2.0°` (12대 게이트 전원 `PASS`)**를 확보했습니다.
4. **근육 시각 가시성 & 상/하체 해부 범위 투명 안내:** `MyoLegs`는 **골격(두개골·척추·흉곽·골반·하지) + 하지 80개 Hill형 근육-힘줄(`1,060` 랩핑 사이트)** 구성이며(상체 팔/복근은 수동 관성 스캐폴드), 힘줄 두께를 `5 → 7.5 mm`로 보정해 붉은 80개 근육 경로가 한눈에 구분되도록 개선했습니다(물리량 불변).

### 실측 결과 (`500 Hz` MuJoCo `3.17.0`, `2,250` 스텝 / `4.5 s`, `g = −9.81 m/s²`, `Fy = 0.00 N`, `0 warnings`)

- **시각 검증:** [`assets/demo_myosuite_80muscle_cosim.gif`](../assets/demo_myosuite_80muscle_cosim.gif) (`860×440`, `48` 프레임, `2.76 MB`, **정상 보행 구간 `t=1.0→4.5 s` 듀얼 앵글: 순수 측면 + 3/4 사선 뷰**) · [`assets/myosuite_80muscle_cosim_verification.png`](../assets/myosuite_80muscle_cosim_verification.png) (4패널 비교 대시보드: `NO EXO` / `RIGID 1-AXIS` / `OUR REV 6.1`).

| 조건 (`myo_sim.load_spec('myolegs')`) | 전진 (`Fy=0`) | 고관절 `min/max` | 무릎 피크 | 발바닥 / 뒤꿈치 들림 | 피치 `mean/min` · `pelZ` | 피크 토크 (한계 `280`) | 발판 로컬 드리프트 | `GRF` / 힘 보존 | 커프 `avg / pk` | 12-게이트 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline: No Exo (`74.98 kg`)** | `+1.13 m` *(전도)* | `-19.4° / +40.6°` | `98.8°` *(붕괴)* | `1.8 / 18.8 cm` | `-1.4° / -3.0°` · `0.734 m` | — | — | `13.7% / 100.0%` | — | **FAIL** |
| **Baseline: Rigid 1-Axis (`93.0 kg`)** | `+0.44 m` | `0.0° / +28.1°` | **`1.0°` *(잠김)*** | `3.0 / 3.0 cm` | `+4.9° / -0.6°` · `0.947 m` | `280.0 Nm` *(포화)* | `3.1 mm` | `79.2% / 100.1%` | `1,134.7 / 2,135.4 N` | **FAIL** |
| **Our Rev 6.1 3D Compliant (`93.0 kg`)** | **`+3.24 m` (`0.72 m/s`)** | **`-12.9° / +35.6°`** | **`66.3°`** | **`9.7 / 25.0 cm`** | **`+4.3° / 0.0°` · `0.913 m`** | **`271.5 Nm` (비포화)** | **`17.1 mm`** | **`72.8% / 100.3%`** | **`243.5 / 539.5 N` (`-78.5% / -74.7%`)** | **PASS** |

- **시각 개선 포인트:** 이전 GIF 좌측의 `Rigid` 베이스라인(뒤로 기울고 무릎이 잠긴 붉은 모델)이 우리 로봇 실패로 오해되지 않도록 **GIF 3D 화면은 `OUR Rev 6.1` 듀얼 앵글(측면 + 3/4 사선) 정상 보행 구간(`t=1.0→4.5 s`)**으로 교체하고, 우측 오실로스코프에 `Rigid` 베이스라인을 붉은 점선으로 중첩했습니다.
- **토크 & 자세 요약:** `MyoLegs` 자체의 머리 `+5.3 cm` 후방 오프셋 및 수동 고관절 굴곡근(`recfem+psoas`) 장력을 고려해 **`±280 Nm` 비포화 헤드룸(`실측 271.5 Nm`)**과 **`+6°` 목표 전경 자세 하네스(`실측 +4.3° 평균, 최소 0.0°`)**로 교정해 뒤로 넘어짐·발 끌림·무릎 잠김을 완전히 제거했습니다.
