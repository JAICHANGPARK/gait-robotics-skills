# 불완전마비(`AIS C/D`) AAN 협조제어 & 커프 슬립 자동 감지·안전정지 인터록 (`docs/32`)

본 문서는 두 가지 신규 구현 결과(**① `MyoLegs` 80-근육 불완전마비 `AIS C/D` AAN vs 100% 강제 위치제어 비교, ② 루즈 커프 자동 감지·안전정지 4계층 보완 및 Zero-Heap C99 펌웨어**)를 정리합니다. *(기존 GIF 전수 무변경, 두 신규 GIF 모두 **왼쪽 1번이 `NO ROBOT`**인 3-패널 레이아웃 + **Rev 6.2 `PEL-102B` 전방 C-아치 CAD** 적용)*

---

## Part A. `MyoLegs` 80-근육 불완전마비(`AIS C/D`) AAN 협조제어 비교 (`6/6 ALL GATES PASS`)

- **스크립트:** [`render_myosuite_incomplete_sci_aan.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_incomplete_sci_aan.py) (`test_myosuite_incomplete_sci_aan.py` `4/4 PASS`)
- **산출물:** [`demo_myosuite_80m_incomplete_sci_aan.gif`](../assets/demo_myosuite_80m_incomplete_sci_aan.gif) (`3.9 MB`) · [`myosuite_80m_incomplete_sci_aan_dashboard.png`](../assets/myosuite_80m_incomplete_sci_aan_dashboard.png) · [`myosuite_80m_incomplete_sci_aan_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_incomplete_sci_aan_report.json)
- **병리 모델:** 비대칭 `AIS C/D` 잔존 근력(**우측 `28%`, 좌측 `42%`**, 우측 전경골근 `18%`, 우측 햄스트링·가자미근 경직 토닉 `0.14–0.16`). 강제 위치제어(`STIFF_100PCT`)는 환자 자발 근동원 저하(`0.65×` slacking)를 유발하는 반면, **AAN(`AAN_COOP`)**은 `±6.0°` 자발 터널(`0.18×`) ~ `24.0°`(`0.62×`) 가변 임피던스로 부족한 힘만 부드럽게 보조(LPF `0.94/0.06`).

<p align="center">
  <img src="../assets/myosuite_80m_incomplete_sci_aan_dashboard.png" alt="Incomplete SCI AIS C/D AAN vs Stiff Dashboard" width="840" />
</p>

| 조건 (`9.0 s`, `80`근육 × Rev 6.2) | 이동 거리 (`m`) | 평균 속도 (`m/s`) | 골반고 (`m`) | 발 들림 (`cm`) | 외골격 평균 출력 (`W`) | **단위거리 에너지 (`J/m`)** | **환자 자발 기여율 (`%`)** | 최대 토크 (`Nm`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`1. BARE_AIS_CD`** (무릎 꿇고 이동) | `3.14`* | `0.349` | **`0.656`** | `34.9`* | `0.0` | `0.0` | `100.0%` | `0.0` |
| **`2. STIFF_100PCT`** (강제 위치제어) | `1.02` | `0.113` | `0.928` | `13.4` | `216.5` | **`1,908.4`** | **`43.8%`** | `165.0` |
| **`3. AAN_COOP`** (`scale 0.448×`) | **`2.18`** (`+114%`) | **`0.242`** | **`0.856`** | **`15.9`** (`0%` 끌림) | **`196.2`** (`−9.4%`) | **`810.5`** (**`−57.5%`**) | **`56.5%`** (**`+12.7%p`**) | **`102.3`** (`−38%`) |

<sub>`* BARE_AIS_CD`는 잔존 근력으로 지지하지 못해 골반이 `0.656 m`까지 주저앉아 무릎을 꿇고 이동한 결과(발이 뒤로 들리며 `34.9 cm` 기록)이며 정상 직립 보행이 아닙니다.</sub>

---

## Part B. 루즈 커프 4계층 보완 & Zero-Heap C99 슬립 인터록

### B.1 4계층 보완 설계
1. **기구·소재:** 토크 리미팅 `Boa®`(`4–6 kPa` 클릭 표시) · 고마찰 실리콘 라이너(`μ≈0.8–1.0`) · 장골능/PTB/힐컵 골격 앵커링 · `±15 mm` 수동 무릎 ICR 슬라이더(왕복 펌핑 슬립 `−36%`).
2. **센서:** 커프 내장 FSR(`3.0–25.0 kPa`) + 버클 홀 스위치 + `엔코더 vs 7-IMU` 각도 슬립(`|θ_exo − θ_imu| > 8°`).
3. **제어 SW (`cuff_fit_safety_interlock.h`):** **슬립 시 절대 토크를 올리지 않음(`torque_scale ≤ 1.0`)** · 출발 전 미체결/저예압 차단 · `6–8°` 경고 구간 소프트 예압(`0.85×`) · `120 ms` 디바운스 후 `0.60 s` 감속 **직립 `SAFE_HOLD`** + 주황 HMI 경고.
4. **착용 UX:** 색상·숫자 눈금 스트랩, `microSD` 환자별 장력 프로필 저장, `30 N` pull test(`< 10 mm`).

### B.2 C99 펌웨어 & `MyoLegs` 80-근육 실시간 검증 (`t = 3.60 s` 고장 주입)
- **C99 헤더:** [`cuff_fit_safety_interlock.h`](../samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h) (`cc -std=c99 -Wall -Wextra -Werror` 컴파일·패리티 통과)
- **스크립트:** [`render_myosuite_cuff_slip_interlock.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_slip_interlock.py) (`test_myosuite_cuff_slip_interlock.py` `4/4 PASS`)
- **산출물:** [`demo_myosuite_80m_cuff_slip_interlock.gif`](../assets/demo_myosuite_80m_cuff_slip_interlock.gif) (`3.8 MB`) · [`myosuite_80m_cuff_slip_interlock_dashboard.png`](../assets/myosuite_80m_cuff_slip_interlock_dashboard.png) · [`myosuite_80m_cuff_slip_interlock_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_cuff_slip_interlock_report.json)

<p align="center">
  <img src="../assets/myosuite_80m_cuff_slip_interlock_dashboard.png" alt="MyoLegs Loose-Cuff Fault Interlock Dashboard" width="840" />
</p>

| 조건 (`t=3.60 s` 부터 `0.30 s` 간 커프 이완 주입) | 감지 지연 (`ms`) | 고장 후 최대 슬립 (`mm`) | 평균 슬립 (`mm`) | 최대 각도 슬립 (`°`) | 최저 골반고 (`m`) | 최대 토크 배율 | HMI 경고 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`1. BARE_SCI`** (미착용) | `—` | `—` | `—` | `—` | `0.580` | `—` | `—` |
| **`2. UNPROTECTED`** (미감지·계속 구동) | 미감지 | `88.9` | `45.9` | `2.2°` | `0.864` | `1.00×` | `OFF` |
| **`3. INTERLOCK_ON`** (`FSR+7-IMU`) | **`196.0 ms`** | **`84.5`** | `51.0`* | **`1.2°`** (**`−45%`**) | **`0.869`** | **`1.00×`** (증폭 금지) | **`ON` (`SAFE_HOLD`)** |

<sub>`*` `INTERLOCK_ON`은 `SAFE_HOLD`로 이완된 커프 위에서 체중을 정지 지지해 정적 처짐 평균 편차가 `51.0 mm`로 유지되나, 반복적 스윙 슬립·충격 피크는 `88.9→84.5 mm`, 각도 슬립은 **`2.2°→1.2°`**로 억제하며 `196 ms` 내 안전 정지합니다.</sub>

---

## 안전 및 인증 고지
본 결과는 디지털 트윈 및 소프트웨어 단위 검증 결과이며, 실제 임상 적용 전에는 실물 FSR/IMU 센서 캘리브레이션, 다이나모미터 시험, `ISO 14971` 위험관리 및 `IEC 60601-1 / 80601-2-78` 공인 시험이 필수입니다.
