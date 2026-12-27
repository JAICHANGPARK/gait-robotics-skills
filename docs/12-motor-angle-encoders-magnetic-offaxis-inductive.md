# 12. 모터 각도 엔코더 기술 리서치 — 마그네틱 · 오프액시스(중공축) · 유도식 · 레졸버

> **목적:** 보행재활 외골격 및 초경량 일상 보조기용 **BLDC/PMSM FOC 전류 제어(모터 축)**와 **절대 관절 각도·ROM 안전 감시(감속기 출력축)**에 적합한 각도 센서를 물리 원리, 해상도, 통신 프로토콜, 노이즈 내성, 기구 배치 관점에서 정리합니다.  
> **연계 문서:** [06-electric-motor-and-driver-physics-research.md](./06-electric-motor-and-driver-physics-research.md) · [10-joint-to-central-sensor-bus-architecture.md](./10-joint-to-central-sensor-bus-architecture.md)

---

## 1. 마그네틱 로터리 엔코더 작동 원리 & 경방향 착자 자석 (Diametric Magnet)

비접촉 **마그네틱 로터리 엔코더(Magnetic Rotary Encoder)**는 모터 축 끝에 부착된 작은 영구자석이 회전할 때 센서 IC 표면에 형성되는 자기장 벡터 각도를 읽어 **360° 절대 위치**를 계산합니다.

- **경방향 착자(Diametrically Magnetized) 필수:** 일반 축방향 자석(윗면 N / 아랫면 S)은 축이 회전해도 자기장 방향이 변하지 않아 각도 측정이 불가능합니다. 반드시 원판의 **좌/우 반쪽에 N극·S극이 나뉜 경방향 착자 NdFeB 자석**(예: `Ø6 × 2.5 mm`)을 사용해야 합니다.
- **기구 공차 및 자석 홀더 재질:**
  - **에어갭(Airgap):** 통상 **`0.5–3.0 mm`** 유지(자석 크기 및 IC 데이터시트 기준)
  - **동심 편심(Eccentricity):** 패키지 중심 대비 **`±0.5 mm` 이내** 권장 — 초과 시 고조파(정현파) 각도 오차 발생
  - **비자성체 홀더 필수:** 자석 마운트·축 허브는 **알루미늄, 황동, 엔지니어링 플라스틱, 비자성 스테인리스** 사용(철강 등 강자성체는 자기장을 왜곡·차폐)

---

## 2. 자기 센싱 물리 비교 (`Hall` vs `AMR` vs `iGMR` vs `TMR`)

| 센싱 기술 | 동작 원리 | 신호 진폭 / 노이즈 | 해상도 · 전력 · 특성 |
| :--- | :--- | :---: | :--- |
| **Hall Effect** (평면 홀) | IC 수직 자기장 성분 검출 | 낮음 / 보통 | 저렴·범용, 에어갭/온도 드리프트에 상대적으로 민감 |
| **AMR** (이방성 자기저항) | IC 표면 평행 자기장 방향 검출 | 중간 / 낮음 | 낮은 지터·부드러운 출력, 정류(commutation)에 유리 |
| **iGMR** (거대 자기저항) | 스핀 밸브 저항 변화 검출 | 높음 / 낮음 | 고온·가혹 환경 신뢰성 우수, 자동차급(`AEC-Q100`) 다수 |
| **TMR** (터널 자기저항) | 자기터널접합(MTJ) 저항 변화 | **최상 / 최저** | 초저노이즈·저전력, 광학급 초고해상도(**최대 21-bit**) 구현 |

---

## 3. On-Axis (축 끝 장착형) 대표 마그네틱 엔코더 IC 비교

모터 뒷축 중앙에 경방향 자석을 두고 PCB의 칩이 바로 마주보게 배치하는 방식입니다.

| 모델명 | 감지 기술 | 최대 해상도 | 인터페이스 | 속도 · 핵심 특성 | 보행로봇 적용성 |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **`ams AS5600`** | Hall | 12-bit (`4,096`) | **`I²C`**, Analog, PWM | 비접촉 포텐셔미터 지향, 기본 필터/히스테리시스 지연 | **학습·저속(< 1,000 RPM) 전용** (`I²C` 지연으로 FOC `1–2 kHz` 한계, PWM EMI 취약) |
| **`ams AS5047P`** | Hall + **DAEC** | **14-bit** (`16,384`) | **`SPI` (10 MHz+)**, ABI, UVW | 동적 각도 오차 보정(**DAEC**), 최대 `28,000 RPM` | **보행로봇 `JointRing` 기본 권장** (`10–40 kHz` FOC, SimpleFOC/ODrive 표준) |
| **`MagnTek MT6835`** | **TMR** | **최대 21-bit** | `SPI`, ABI, UVW, PWM, SSI | 저노이즈·광학급 초고해상도 | 정밀 고토크 서보·저속 토크 리플 최소화 관절 |
| **`MPS MA732`** | Hall (MagAlpha) | 9–14-bit | `SPI`, ABZ (`1–1024 PPR`), PWM | 초소형 `QFN-16`, 최대 `60,000 RPM` | 공간 협소한 초경량 일상 보조기 관절 |
| **`Infineon TLE5012B`** | **iGMR** | 15-bit | `SPI` (SSC), IIF, HSM, PWM, SPC | **`AEC-Q100`**, 내장 자가진단(SIL) | 안전성/고장 진단이 중요한 의료·임상 재활 관절 |

---

## 4. 산업용 모듈형 마그네틱 엔코더 & 자주 헷갈리는 명칭 정리

### 4.1 RLS (Renishaw 계열) `RM` 시리즈
별도 베어링·실링이 없는 2파트 비접촉 모듈형 **OnAxis** 마그네틱 엔코더로, 방수/방진(`IP68`)과 모터 직결 내구성이 강점입니다.

- **`RM08`:** 초소형(`Ø8 mm`), 최대 12-bit(SSI)/인크리멘탈, `30,000 RPM`, `IP68` 옵션
- **`RM22`:** 컴팩트 모듈형(`Ø22 mm`), 최대 13-bit(`8,192 CPR`), `BiSS-C`/`SSI`/인크리멘탈/Sin-Cos, `30,000 RPM`, `IP68`
- **`RM44`:** 고내구성 금속 하우징, BLDC 정류(`UVW`) + 13-bit SSI / `8,192 CPR` 인크리멘탈, `5 V`/`24 V` 전원, 고EMC·진동 내성

### 4.2 명칭 혼동 주의: `RJ45` vs `RM44` vs `RS-485/422`

| 명칭 | 실제 정체 | 비고 |
| :--- | :--- | :--- |
| **`RJ45`** | **8P8C 이더넷 / `EtherCAT` 커넥터** | 센서가 아니라 통신 케이블 커넥터 (`RM44`와 철자/숫자 혼동 빈번) |
| **`RM44`** *(RM08/RM22)* | **RLS 산업용 마그네틱 로터리 엔코더** | 모터 축 뒤에 부착해 자석으로 각도 측정 |
| **`RS-485` / `RS-422`** | **차동 시리얼 통신 인터페이스** | 엔코더 각도 데이터를 노이즈 없이 장거리(`≤ 10 m`) 전송하는 규격 |

---

## 5. 보행로봇 중공축(Hollow-Shaft) 관절용 오프액시스 · 유도식 · 레졸버

보행로봇 관절은 **중앙 중공축(Through-Bore)**으로 전력선·센서선을 통과시켜야 하므로, 축 끝 자석 대신 **링형 오프액시스(Off-Axis)** 구조를 많이 사용합니다.

| 방식 | 대표 제품 / 칩 | 핵심 장점 | 단점 / 주의점 |
| :--- | :--- | :--- | :--- |
| **자기식 오프액시스 링** | **`RLS AksIM-2`** (최대 20-bit, `BiSS-C`/`SSI`, 최대 `10,000 RPM`)<br>**`iC-Haus iC-MU`** (OEM 커스텀 IC) | 얇은 평면 링 + 넓은 중공축, 전원 인가 즉시 절대각 인식, 협동로봇·외골격 업계 표준 | 강력한 모터 누설 자속 차폐·간격 관리 필요 |
| **유도식 (Inductive)** | **`Celera Motion IncOder`** | PCB 고정자/회전자 코일 전자기 유도 → **외부 강한 자석/모터 누설 자속에 완전 면역**, 중공축 지원 | 자기식 대비 단가 상승 |
| **레졸버 (Resolver)** | Tamagawa 등 산업용 모델 | 극한 온도·충격·진동 내성 최상 | 부피/중량 증가, 별도 **R-to-D 변환 회로** 필요 |

---

## 6. 보행로봇 듀얼 엔코더 아키텍처 & 통신 규칙 연계

```mermaid
flowchart LR
  M["BLDC 모터 축 (고속)"] -- "경방향 자석 (0.5–3.0 mm)" --> E1["AS5047P / MT6835 / TLE5012B"]
  E1 -- "SPI DMA (<= 0.12 m, 동일 PCB)" --> MCU["JointRing MCU (20–40 kHz FOC)"]
  G["감속기 출력축 (중공축 관절)"] -- "링/코일 비접촉" --> E2["AksIM-2 / iC-MU / IncOder"]
  E2 -- "BiSS-C / RS-422 차동 (<= 10 m)" --> MCU
  MCU -- "CAN-FD (2–4 DOF) / EtherCAT (6–12+ DOF)" --> HUB["중앙 보드 PelvicHub (1 kHz)"]
```

- **모터 축 엔코더(`AS5047P` / `MT6835` / `TLE5012B`):** `JointRing` 내부 동일 PCB에서 **`SPI ≤ 0.12 m`**로 읽어 `20–40 kHz` FOC 정류에 사용합니다(`AS5600` `I²C`는 48 V PWM 환경에서 비권장).
- **출력축 절대 엔코더(`AksIM-2` / `iC-MU` / `IncOder`):** 호밍(homing) 없이 부팅 즉시 실제 관절 각도를 파악하고, 기어 백래시·파손 감지 및 하드웨어 ROM 안전 한계 검증에 활용합니다. 오프보드 배치 시 반드시 **`BiSS-C` / `RS-422` 차동 버스**를 사용합니다([docs/10](./10-joint-to-central-sensor-bus-architecture.md) 규칙 준수).

---

## 7. 참고 문헌 및 제조사 공식 자료

1. **ams OSRAM — `AS5047P` / `AS5600`:** DAEC™ 고속 보정 및 경방향 착자 마그네틱 포지션 센서 데이터시트 ([DigiKey KR AS5047P](https://www.digikey.kr/), [Mouser](https://www.mouser.com/)).
2. **MagnTek — `MT6835`:** 21-bit TMR 마그네틱 로터리 엔코더 제품 소개 ([EE Times](https://www.eetimes.com/)).
3. **Monolithic Power Systems (MPS) — `MA732`:** MagAlpha 고속 디지털 각도 센서 데이터시트 ([monolithicpower.com](https://www.monolithicpower.com/)).
4. **Infineon Technologies — `TLE5012B`:** iGMR 자동차급(`AEC-Q100`) 15-bit 각도 센서 데이터시트 ([infineon.com](https://www.infineon.com/)).
5. **RLS (Renishaw associate) — `RM08` / `RM22` / `RM44` / `AksIM-2`:** OnAxis 및 오프액시스 중공축 절대 마그네틱 엔코더 기술 문서 ([rls.si](https://www.rls.si/), [renishaw.com](https://www.renishaw.com/)).
6. **iC-Haus — `iC-MU`:** 오프액시스 자기 엔코더 신호처리 IC ([mouser.kr](https://www.mouser.kr/)).
7. **Celera Motion — `IncOder`:** 비접촉 유도식 중공축 절대 로터리 엔코더 (전자기 간섭 면역).
8. **SimpleFOC Community Technical Discussions:** `AS5600(I²C)` vs `AS5047P(SPI)` BLDC FOC 루프 속도·EMI 한계 비교 ([simplefoc.com](https://www.simplefoc.com/)).

---

## 8. 실행형 엔코더 설계·린터·BOM 검색 CLI (`v1.40.0`)

```bash
# 3개 프로파일 듀얼 엔코더 자동 설계 + 8대 물리/자기/EMI 린트 + C99 헤더 내보내기
uv run python skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py \
  --profile complete_sci_12dof --out-dir ./encoder_sci_out

# AS5600(I2C) 고출력 FOC 오용 차단 테스트 (exit 1)
uv run python skills/gait-robot-electronics-firmware/scripts/motor_angle_encoder_designer.py \
  --profile incomplete_qdd_6dof --motor-encoder AS5600

# BOM 검색 카탈로그에서 신규 엔코더 조회 (Mouser KR / DigiKey KR / DeviceMart / Eleparts URL 자동 생성)
uv run python skills/gait-robot-materials-and-components/scripts/parts_search_and_bom_exporter.py \
  --search MT6835
```
