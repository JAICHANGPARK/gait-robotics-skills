# 보행보조 로봇 배터리 팩 · Smart BMS · 충전 회로 통합 설계서 (Rev 3.1)

> **검증 엔진:** [`battery_pack_and_charger_designer.py`](../skills/gait-robot-electrical-system-harness/scripts/battery_pack_and_charger_designer.py) (`4/4 OK`) + KiCad 10.0.9 DRC/ERC (`0 Error`) + Kelvin v0.2.6 Autorouter + 공식 데이터시트 기반 수동소자 감사(`pcb_passive_protection_auditor.py`, `7/7 OK`).
>
> **핵심 업그레이드:** 기존 패시브 `5.1 kΩ` USB-C(5V 고정) 및 220V 상용 전원 직접 인입 구조를 전면 제거하고, **실제 셀 데이터시트 용량 산정 + 전용 Smart BMS PCB 2종(`BQ76942`, `BQ76952`) + Impedance-Track 연료계(`BQ34Z100-R2`) + USB-C PD 3.0 협상(`STUSB4500QTR`) + 70V 4-Switch Buck-Boost 충전기(`BQ25756RRVR`)**까지 발주 가능한 수준으로 완성했습니다.

![배터리 용량/런타임/돌입전류 분석 및 신규 BMS/충전기 PCB](../assets/battery_bms_charger_architecture.png)

## 1. 실제 셀 데이터시트 기반 배터리 용량 · 런타임 · 질량 · 안전 마진

| 항목 | `GaitLite-W1` (일상 경량 힙보조) | `12-DOF Clinical Exo` (100 kg 완전마비) |
| :--- | :--- | :--- |
| **적용 셀 (데이터시트)** | **Molicel `INR-21700-P45B`** (NMC/NCA Li-ion) | **Tier-1 `IFR32700-6000mAh`** (LiFePO4 / LFP) |
| **셀 단품 스펙** | `3.60 V` nom / `4.20 V` max / `4.5 Ah` typ (`4.3 Ah` min) / **`45 A` CDR** / `12 mΩ` DCIR / `70 g` (`Ø21.55×70.15 mm`) | `3.20 V` nom / `3.65 V` max / `6.0 Ah` typ (`5.8 Ah` min) / **`18 A` CDR, `30 A` pulse** / `10 mΩ` DCIR / `142 g` (`Ø32.2×70.5 mm`, `≥2,000` cycle) |
| **팩 구성 (`S×P`)** | **`6S1P`** (총 `6`셀) | **`15S2P`** (총 `30`셀) |
| **전압 범위 (`Min / Nom / Reg / Max`)** | `18.0 V / 21.6 V / 25.20 V / 25.20 V` | `37.5 V / 48.0 V / 54.00 V (3.60V/셀 수명형) / 54.75 V` |
| **공칭 / 가용 에너지 (`85% DoD`)** | **`97.2 Wh`** / `82.6 Wh` (**`< 100 Wh` UN38.3 · IATA 기내 반입 적합**) | **`576.0 Wh`** / `489.6 Wh` |
| **평균 소비 전력 (정격 / 최악)** | `34.0 W` / `38.6 W` | `195.0 W` / `220.0 W` |
| **연속 운용 시간 (목표 대비)** | **`2.43 h` 정격 / `2.14 h` 최악** (목표 `≥ 2.0 h` **PASS**) | **`2.51 h` 정격 / `2.23 h` 최악** (정격 목표 `≥ 2.5 h` **PASS**, 최악 `≥ 2.0 h` **PASS**) |
| **피크 전력 / 전류 / 마진** | `240 W` → `11.11 A` (`V_nom`), `13.33 A` (`V_min`) vs **`45 A` CDR (`3.38×` 여유)** | `1,600 W` → `33.33 A` (`V_nom` < **`36 A` CDR**), `42.67 A` (`V_min` < **`60 A` pulse**, `1.41×` 여유) |
| **팩 내부저항 / 피크 전압강하** | `80.0 mΩ` → `ΔV = 0.89 V` (`V_load = 20.71 V > 18.0 V`) | `83.0 mΩ` → `ΔV = 2.77 V` (`V_load = 45.23 V > 37.5 V`) |
| **총 팩 질량 (셀 + BMS/케이스)** | **`481.4 g`** (`420 g` 셀 + `61.4 g` 기구/BMS) | **`5,026.8 g`** (`4,260 g` 셀 + `766.8 g` 기구/BMS/충전기) |
| **외형 엔벨로프 (CAD 카세트)** | `119.4 × 57.4 × 21.0 mm` (`LW_108_Battery_21V6_Cassette`) | `230.0 × 148.0 × 78.0 mm` (백팩 퀵스왑 카세트) |
| **충전 입력 & 시간 (0→100%)** | **USB-C PD 3.0 `65 W`** (`20V/3.25A` → `25.2V/2.5A` CC/CV, **`~2.20 h`**) | **외장 IEC 60601-1 `2×MOPP` `58V/6A`** (`348W` → `54.0V/5.0A` CC/CV, **`~2.59 h`**) |
| **주 퓨즈 & 프리차지(`20 Ω`)** | `F_BMS = 20 A`, 돌입 `360 A → 1.26 A` (`0.14 J`, `44 ms`) | `F_PACK = 30 A`, 돌입 `782 A → 2.74 A` (`0.66 J`, `44 ms`) |

> **솔직한 엔지니어링 노트:** `12-DOF Exo`의 `15S2P` 팩은 정격 평균(`195 W`)에서 `2.51 h`, 최악 연속 부하(`220 W`)에서 `2.23 h`를 제공합니다. 또한 `1,600 W` 피크는 계단·기립 과도 구간용으로, `V_nom (48 V)`에서는 CDR(`36 A`) 이내이며 `V_min (37.5 V)`에서는 `10 s` 펄스 정격(`60 A`) 이내입니다. 임상 장시간(3.5 h+) 버전이 필요하면 `15S3P (864 Wh, +2.13 kg)`로 병렬만 확장하면 됩니다.

> **참조 JSON:**
> - `lightweight-daily-hip-robot/electrical_harness/battery_and_charger_sizing.json` (`$SCRATCH/lightweight-daily-hip-robot/electrical_harness/battery_and_charger_sizing.json`)
> - `heavy-sci-100kg-robot/hardware/electrical_harness/battery_and_charger_sizing.json` (`$SCRATCH/heavy-sci-100kg-robot/hardware/electrical_harness/battery_and_charger_sizing.json`)

## 2. 공식 데이터시트 기반 핵심 IC 회로 설계 및 저항 계산식

### 2.1 `STUSB4500QTR` (USB-C PD 3.0 Standalone Sink — `GaitLite-4L`)
- 기존 수동 `5.1 kΩ` CC 저항을 제거해 **5V 고정 제한을 완전히 해소**하고 `20 V / 3.25 A (65 W)` ~ `100 W` PDO 계약을 협상합니다.
- 핀맵(ST **DS12499**, `QFN-24-1EP 4×4mm`): `Pin 1/2=USB_CC1`, `Pin 4/5=USB_CC2`, `Pin 6=RESET(10k GND)`, `Pin 7/8=SCL/SDA`, `Pin 9=DISCH(100R)`, `Pin 16=VBUS_EN_SNK(BQ25756 CE_N + 10k PU)`, `Pin 18=VBUS_VS_DISCH(1k)`, `Pin 21=VREG_1V2(1uF)`, `Pin 22=VSYS(3V3_DIG)`, `Pin 23=VREG_2V7(1uF)`, `Pin 24=VDD(4.7uF_35V)`, `EP(25)=GND`.

### 2.2 `BQ25756RRVR` (70V 4-Switch Synchronous Buck-Boost Charger — 양 로봇 공통)
- **피드백 분압 공식 (TI 데이터시트):**
  `R_FB_BOT = R_TOP × V_FB / (V_BAT_REG - V_FB) - R_FBG` (`R_TOP = 249 kΩ 0.1%`, `V_FB = 1.536 V`, `R_FBG = 33 Ω`)
  - `GaitLite-W1` (`25.20 V`, 6S): 이론 `16,129 Ω` → **`16.2 kΩ 0.1%`** (`V_HW = 25.098 V`, `I2C VFB_REG = 1.5422 V` 정밀 트림, **`CHG_FBG` 켈빈 귀환**)
  - `12-DOF Exo` (`54.00 V`, 15S LFP): 이론 `7,255 Ω` → **`7.32 kΩ 0.1%`** (`V_HW = 53.541 V`, `I2C VFB_REG = 1.5492 V` 정밀 트림)
- **부트스트랩 쇼트키 다이오드 업그레이드:** 기존 `BAT54WS (30 V)`는 6S/15S 스위치 노드 링잉에서 절연파괴 위험 → **`BAT46W (100 V Schottky, SOD-123)`** 로 전면 교체 (`V_RRM ≥ 1.5 × V_max` 충족!).
- **JEITA `103AT-2` 온도 보호 분압 (0°C~60°C):** `RT1 = 5.23 kΩ 1%` (`REGN→TS`), `RT2 = 30.1 kΩ 1%` (`TS→PGND`) + 외장 배터리 팩 `103AT-2` NTC 직결 (`J_BMS`).
- **상태 표시:** 오픈드레인 `STAT1/STAT2` → `D_STAT1 (GRN)` / `D_STAT2 (AMB)` + `1 kΩ` 풀업.

### 2.3 `BQ76942PFBR` (`6S`) & `BQ76952PFBR` (`15S`) Smart BMS 보호 회로
- **셀 밸런싱 & RC 필터:** 셀당 `100 Ω` + `100 nF` 차동 필터(`50 V` / `100 V` 정격).
  - `GaitLite-BMS-6S-4L` (`BQ76942PFBR`, 3~10S): `VC0..VC6` 사용, 미사용 `VC7..VC10`은 데이터시트 규정에 따라 **`VC6`에 직접 타이**.
  - `Exo12DOF-BMS-Charger-4L` (`BQ76952PFBR`, 3~16S): **TI Table 16-3 (15S 모드)** 에 따라 `VC0..VC14` + `VC16` 사용, **미사용 `VC15`를 `VC14`에 단락**, 소프트웨어 `Vcell Mode` Bit 14 = `0`, Bit 15 = `1`.
- **High-Side Back-to-Back NFET 스위치:** `IPT015N10N5 (100 V, 1.5 mΩ)` — `GaitLite` `2개(1CHG+1DSG)`, `12-DOF Exo` `4개(2CHG∥+2DSG∥)` + `10 Ω` 게이트 저항 + `BZT52C15 (15 V)` 제너 클램프 + **`Q_PCHG (BSS123) + R_PCHG (20 Ω 5W)` 프리차지 패스**.
- **REG0 프리레귤레이터:** 고전압 직렬 스택에서 내부 LDO 발열 억제를 위해 **`MMBT5551 (160 V NPN)`** + `100 Ω` 장착.

### 2.4 `BQ34Z100PW-R2` Impedance-Track 연료계 (SoC / SoH 정밀 추정)
- **외장 전압 분압 공식 (TI TRM, `VOLTSEL = 1`, `BAT ≤ 1.0 V`):**
  `R_SERIES = R_DWN × (V_max_mV - 900) / 900` (`R_DWN = 16.5 kΩ 0.1%`, `BSS138` `VEN` 스위칭으로 대기전류 차단)
  - `GaitLite-W1` (`25.2 V`): 이론 `445.5 kΩ` → **`442 kΩ 0.1%`** (`V_BAT = 906.9 mV < 1.0 V` **PASS**)
  - `12-DOF Exo` (`54.75 V`): 이론 `987.3 kΩ` → **`1.0 MΩ 0.1%`** (`V_BAT = 888.7 mV < 1.0 V` **PASS**)

## 3. 신규 전용 Smart BMS / Charger 회로도 (Rev 3.1, ERC Errors = 0)

![신규 Smart BMS 및 충전기 회로도](../assets/bms_charger_schematics.png)

- **`gaitlite_bms_6s_4l`** (`80×42 mm`, 4L `2 oz`, `55 FPs · 42 nets · 458 tr · 53 via · 0 DRC / 0 ERC`): `gaitlite_bms_6s_4l_ORDERING_PACKAGE.zip` (`$SCRATCH/lightweight-daily-hip-robot/fab_release/gaitlite_bms_6s_4l/gaitlite_bms_6s_4l_ORDERING_PACKAGE.zip`) (`138.4 KB`)
- **`gait_exo_bms_charger_4l`** (`124×76 mm`, 4L `2 oz`, `137 FPs · 109 nets · 1,466 tr · 179 via · 0 DRC / 0 ERC`): `gait_exo_bms_charger_4l_ORDERING_PACKAGE.zip` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_bms_charger_4l/gait_exo_bms_charger_4l_ORDERING_PACKAGE.zip`) (`339.2 KB`)
- **안전 개선:** `gait_exo_pelvic_hub_8l`에서 맨몸 백팩에 노출되던 `J_AC_IN (220V AC)`를 제거하고 **외장 IEC 60601-1 `2×MOPP` `58V/6A` 의료용 어댑터 도크(`J_CHG_DOCK`) + 모션 인터록(`STO_CHG_LOCK`)** 으로 대체했습니다.

## 4. 물리 패키징 & 인증 고지

- **셀 간 절연/고정:** 난연 `UL 94 V-0` PC-ABS 셀 홀더 + 니켈 도금 구리 버스바(`0.2 mm` 스폿용접/레이저용접) + 각 셀군 `103AT-2` 열접착 NTC(`2개`/`3개`) + 난연 캡톤/피시페이퍼 절연.
- **인증 주의:** 본 산출물은 발주·시제품 제작 검토용 엔지니어링 패키지이며, 양산/항공 운송/임상 인체 적용 전 **UN38.3(운송)**, **IEC 62133-2(리튬 배터리 안전)**, **IEC 60601-1 / 80601-2-78(의료용 `2×MOPP`)** 또는 **ISO 13482** 공인 시험소 실측 인증이 필수입니다.
