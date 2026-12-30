# 초경량 일상 보행보조 웨어러블 로봇 `GaitLite-W1` 풀스택 설계서 (Rev 2.1 — Single-Truth SSOT)

> 대상 제품: **일상 보행 · 등산/계단 보조 · 근력 저항 운동 겸용 초경량 고관절 웨어러블 로봇 (`ISO 13482` 개인돌봄/일상보조 트랙)**  
> 핵심 목표: **총중량 `2,363.5 g (2.36 kg)` (62라인 공장 BOM 실합산, 배터리 포함)** · **실제 정격 보조 토크 `6.4 Nm pk / 4.5 Nm cont per hip`** (`6.00:1` 유성기어 × `η=0.92` × `Kt=0.155 Nm/A` × `≤7.5 A` = `6.42 Nm`, `TI DRV8316CR` `8 A` 한계 내 안전 동작) · **저소음 `< 44 dBA @ 1 m`** · **무공구 자가 착용 `20.0 s`**  
> B-Rep `.STEP`: [`gaitlite_w1_complete.step`](file://samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.step) (**`241` 단일 솔리드 · `4,266` 면 · `360` 정밀 접촉 · 간섭 `0`쌍 (`0.0 mm³`) · `1`개 완전 연결 어셈블리 (`mechanically_connected=True`) · `7/7` OCCT 인터페이스 PASS**)  
> 제작 패키지: 개별 가공 `.STEP` `11`종([`cad/parts/`](file://samples/gaitlite-w1-daily-wearable/cad/parts/)) · CNC 2D `.DXF` `4`종([`cad/dxf/`](file://samples/gaitlite-w1-daily-wearable/cad/dxf/)) · 공장 BOM([`manufacturing_bom.csv`](file://samples/gaitlite-w1-daily-wearable/cad/manufacturing_bom.csv), `62`라인/`2,363.5 g`/`62` ISO DIN 912 SHCS) · DFM 게이트([`dfm_audit_report.json`](file://samples/gaitlite-w1-daily-wearable/cad/dfm_audit_report.json))  
> 메인보드 PCB (Rev 5.0): [`gaitlite_4l_mainboard.kicad_pcb`](file://samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb) (**`134×66 mm` 4층 2 oz · 공식 KiCad 10 풋프린트 `275`개 · `188` 넷 · `3,293` 트랙 · `486` 비아 · 최소 비아 `0.20 mm` · `DRC/ERC: 0 Errors · 0 Unconnected` · Kelvin v0.2.6 · Turnkey ZIP [`643.8 KB`](file://samples/gaitlite-w1-daily-wearable/fab_release/gaitlite_4l_mainboard/gaitlite_4l_mainboard_ORDERING_PACKAGE.zip)**)  
> 전용 6S Smart BMS PCB (Rev 5.0): [`gaitlite_bms_6s_4l.kicad_pcb`](file://samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb) (**`80×42 mm` 4층 2 oz · `56`개 FPs · `43` 넷 · `545` 트랙 · `75` 비아 · 최소 비아 `0.20 mm` · `0 DRC / 0 ERC / 0 Unconnected` · `BQ76942PFBR TQFP-48` + `BQ34Z100PW-R2` + `2× ISC036N10NM6` + Turnkey ZIP [`161.3 KB`](file://samples/gaitlite-w1-daily-wearable/fab_release/gaitlite_bms_6s_4l/gaitlite_bms_6s_4l_ORDERING_PACKAGE.zip)**)  
> 진짜 9축 IMU, PD 3.0 & 6S 충전기: **`ICM-42688-P` (LGA-14) + `BMM350` (WLCSP-9, `TPS7A2018` 1.8 V LDO, 모터 최원거리 `54.45 mm`)** + **`STUSB4500QTR` (USB-C PD 3.0 65W/100W 협상)** + **`TI BQ25756RRVR` (`BAT46W` 100V 쇼트키, `249k/16.2k 0.1%` Kelvin `CHG_FBG`, JEITA `5.23k/30.1k`, `D_STAT1/2`)**  
> 배터리 팩 & 안전 상세서: **`6S1P` Molicel `INR-21700-P45B` (`21.6 V / 4.5 Ah / 97.2 Wh < 100 Wh UN38.3 기내반입`, `2.43 h` 정격 / `2.14 h` 최악, 셀 `414 g` / 케이스 포함 `455 g`, `20 A` 퓨즈)** · [`BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md`](file://./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · [`PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md`](file://./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md)  
> Cycles PBR 쇼케이스 & Web GLB: [`gaitlite_w1_studio_cycles_showcase.png`](file://samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_studio_cycles_showcase.png) · [`gaitlite_w1_web_viewer.glb`](file://samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_web_viewer.glb)  
> 3D 단면도 & 모듈별 조립도: [`gaitlite_w1_cutaway.html`](file://./docs/illustrate/gaitlite_w1_cutaway.html) · [`illustrate_gaitlite_w1_cutaway.png`](file://./assets/illustrate_gaitlite_w1_cutaway.png) · [`gaitlite_modular_assembly_diagrams.png`](file://./assets/gaitlite_modular_assembly_diagrams.png) · [`gaitlite_4l_schematic.png`](file://./assets/gaitlite_4l_schematic.png)  
> ISO 128 도면 세트 (6장 `.PDF`/`.SVG`/`.PNG`): [`GaitLite_W1_ISO_Drawing_Pack.pdf`](file://samples/gaitlite-w1-daily-wearable/cad/drawings/GaitLite_W1_ISO_Drawing_Pack.pdf) (`3.57 MB`) · [`Sheet 1 GA`](file://./assets/gaitlite_iso_sheet1_ga.png) · [`Sheet 2 단면`](file://./assets/gaitlite_iso_sheet2_sections.png) · [`Sheet 3 부품도`](file://./assets/gaitlite_iso_sheet3_parts.png) · [`Sheet 4 분해도/BOM`](file://./assets/gaitlite_iso_sheet4_exploded.png) · [`Sheet 5 모터/인볼류트 기어`](file://./assets/gaitlite_iso_sheet5_motor_gears.png) · [`Sheet 6 베어링/ISO 4762 나사`](file://./assets/gaitlite_iso_sheet6_bearings_fasteners.png)

---

## 1. 글로벌 상용 초경량 보행보조 로봇 벤치마크 비교

| 제품명 | 총중량 | 최대 토크 / 출력 | 배터리 / 사용시간 | 핵심 특징 · 포지셔닝 |
| :--- | :---: | :---: | :---: | :--- |
| **WIRobotics WIM S** | `~1.6 kg` (배터리 포함) | `6 Nm` | 내장형 · 약 `2 h` 연속 | 단일 모터 대칭 보조, 고령자·일상 웰니스 |
| **WIRobotics WIM EX** | `~1.7 kg` | `~8 Nm` (`+33%`) | 탈부착 교체형 배터리 | 최대 시속 `10 km`, 경등산·조깅 보조 |
| **Samsung Bot Fit** | `~2.9 kg` | 듀얼 BLDC 보조/저항 | 앱 연동 데일리 | 자세 교정·피트니스·모바일 앱 연동 |
| **Hypershell Carbon X** | `1.8 kg` (배터리 제외) | `32 Nm` / `800 W` | `72 Wh` (`~17.5 km`) | 등산·트레킹·AI 멀티포스처 |
| **Dnsys X1 Carbon** | `1.6 kg` (기구부) | `40 Nm` / `900 W` | `240 g` USB-C 교체형 + KERS | 트레일 러닝·고출력 대비 중량비 |
| **Angel Suit H10** | `2.8 kg` (Standard) | `15 Nm` (2등급 의료기기) | 탈부착 · 약 `2 h` | 병원/일상 재활, 다중 센서 AI 의도 파악 |
| **`GaitLite-W1` (Rev 2.1)** | **`2.36 kg` (62라인 BOM)** | **`6.4 Nm pk / 4.5 Nm cont` (`6.00:1`, `≤7.5 A`)** | **`97.2 Wh` (`6S1P` P45B, `<100 Wh` UN38.3, `2.43 h`)** | **`241`솔리드 DFM · `20.0 s` 착용 · `ISO 13482`** |

> **솔직한 한계 명시:** `GaitLite-W1` Rev 2.1은 실제 가공·조립 가능한 B-Rep `.STEP`/`.DXF`/BOM, SymPy 960프레임 유성기어 검증(`6.00:1`, 오차 `≤ 1e-13 rad/s`), KiCad 10 `0 DRC/0 ERC`, OpenCASCADE 무간섭·단일연결 검증까지 완료했습니다. 다만 로컬 환경에서 **3D 구조 FEA 피로해석, 실제 모터 다이나모 토크·발열 실측, `dBA` 무향실 소음 측정, `KC`·`ISO 13482` 공인 시험**은 시제품 제작 후 별도 수행해야 합니다.

---

## 2. 단일 진실 구동계·기구·질량 사양 (`gaitlite_w1_complete.step` ↔ `manufacturing_bom.csv`)

무릎·종아리·신발 하드웨어를 배제해 **평소 신는 운동화·구두 그대로** 착용하며, 배터리를 포함한 62라인 실합산 질량은 **`2,363.5 g (2.36 kg)`**입니다.

| 서브시스템 | 확정 사양 (`Rev 2.1` SSOT) | 질량 (`manufacturing_bom.csv`) | 비고 |
| :--- | :--- | :---: | :--- |
| 후면 C-아치 스파인 + PC/ABS 하우징 + 실링 | `CNC Al 7075-T6` + `UL 94 V-0 PC/ABS` + EPDM O-링 | `~260 g` | 벽두께 `2.5 mm`, IP54 |
| `GaitLite-4L` 메인보드 PCBA (`LW-103`) | **`134×66 mm` 4L 2 oz** · `STM32G474RET6` + `MDBT50Q-1MV2` | `48.0 g` | `275` FPs, `0 DRC / 0 ERC` |
| `GaitLite-BMS-6S-4L` PCBA (`LW-108C`) | `80×42 mm` 4L 2 oz · `BQ76942` + `BQ34Z100` | `26.0 g` | `56` FPs, `0 DRC / 0 ERC` |
| 교체형 `6S1P` 배터리 카세트 (`LW-108`) | `21.6 V / 4.5 Ah / 97.2 Wh` (`INR-21700-P45B`, `<100 Wh` UN38.3) | `455.0 g` | 셀 `414 g` (`6×69 g`) + 케이스 |
| 좌/우 팬케이크 고관절 QDD 포드 (`×2`) | **`Ø68×32 mm` · 1단 `6.00:1` 유성(`Z_s=12, Z_p=24, Z_r=60, m=0.85`) · `THK RB3510`** | `~1,040 g` | `AS5047P` + `6802ZZ` |
| 허리 폭 조절·커브드 CFRP 허벅지·패들·스트랩·체결구 | `CFRP T700` + `G10` 절연 + `PA12-CF30` + `ISO 10993` TPU + `62×` SHCS | `~534.5 g` | `20.0 s` 무공구 착용 |
| **총계 (`62`라인 실합산)** | **배터리·BMS·전체 스트랩·체결구 포함** | **`2,363.5 g`** | **`2.36 kg`** |

### 구동계 물리 검증 (`planetary_960frame_proof` — `gaitlite_w1_interface_audit.json`)
- **실제 CAD 기어 치수 (`m = 0.85 mm`, `3`유성):** `Z_sun = 12`, `Z_planet = 24`, `Z_ring = 60` (`12 + 2×24 = 60` 동심 만족, `(12 + 60) % 3 = 0` 조립조건 만족).
- **SymPy 960프레임 정확 감속비:** $\omega_c / \omega_s = 12 / (12 + 60) = 1/6 \Rightarrow \mathbf{6.00:1}$ (동방향, 최대 속도 오차 `2.842e-14 rad/s`).
- **토크 ↔ 드라이버 전류 정합성:**
  - `Option A (현행 CAD 6.00:1)`: $6.0 \times 0.92 \times 0.155\text{ Nm/A} \times 7.5\text{ A} = \mathbf{6.42\text{ Nm}}$ 피크 (`4.5 Nm` 연속), `TI DRV8316CR` (`8 A` 최대) 안전 마진 확보.
  - *(참고) `Option B` (`9.5 Nm` 목표 시)*: 기어비를 **`9.00:1`** (`2단` 또는 `m` 하향)으로 변경하거나 외장 FET(`DRV8353RS`)로 상향해야 합니다.

### 조절부 및 허리·허벅지 벨트 상세 (`waist_thigh_belt_sizing.py`)
- **허리 폭 조절(`LW_111`, `260–390 mm`)**: `5 mm` 디텐트 인덱스 윙 + 티얼 락 탭(`LW_112`).
- **허리 둘레 벨트 조절(`LW_113–116`, `68–118 cm`)**: 전면 마그네틱 퀵릴리즈 버클(`LW_114`) + 좌/우 티얼 래더락 조절 버클(`LW_115`) + 오렌지 당김 탭(`LW_116`).
- **허벅지 길이 조절(`LW_303–306`, `60 mm` 스트로크)**: `10 mm × 6`단 디텐트 홀 + 일체형 오렌지 퀵릴리즈 핀(`LW_305`) + 티얼 분할 칼라 + `0.5 mm G10/GFRP` 갈바닉 절연 슬리브(`CFRP↔Al` 전위차 차단).
- **허벅지 둘레 360° 랩 벨트(`LW_310–313`, `38–66 cm`)**: 후면 32 mm 폭 랩 스트랩(`LW_310`) + 외측 마그네틱 퀵버클(`LW_311`) + 내측 래더락(`LW_312`) + 오렌지 벨크로 당김 탭(`LW_313`).
- **베어링 검증 참고:** `THK RB3510 (ID35/OD55/W10)` 크로스롤러 베어링을 실제 CAD(`LW-209`)와 `manufacturing_bom.csv`에 적용했습니다.

---

## 3. 단일 4층 메인보드(`GaitLite-4L`) · 보호 소자 · 발열 · BLE 5.3

- **보드 사양:** **`134 × 66 mm`**, **4-Layer 2 oz** (`F.Cu` 신호/전력 · `In1.Cu` 솔리드 `GND` · `In2.Cu` 분할 `21.6 V / 3V3` · `B.Cu` 방열/보조 배선). `gaitlite_4l_mainboard.kicad_pcb` (`275` FPs, `0 DRC / 0 ERC / 0 Unconnected`).
- **주요 IC 및 안전 회로 (Rev 5.0):**
  - `STM32G474RET6` (LQFP-64, 듀얼 고관절 `40 kHz` FOC)
  - `2× DRV8316CR` (내장 FET 드라이버, `≤ 7.5 A` / `6.42 Nm` 정합) + `BAT54C` Fail-Safe E-Stop OR 다이오드(`D_STO_OR`)
  - **`TI BQ25756RRVR`** + **`STUSB4500QTR`** (USB-C PD 3.0 6S 충전기) + **`LM5164DDAR`** (`5.00 V` 동기 벅) + **`TPS7A2033`** (`3V3_RF`)
  - **`MDBT50Q-1MV2` (`nRF52840` BLE 5.3 모듈, PCB 안테나)** + NW 모서리 전층 RF 킵아웃
  - **9축 IMU:** `ICM-42688-P` (LGA-14) + `Bosch BMM350` (WLCSP-9, `TPS7A2018` `1.8 V` LDO)
  - **리셋터블 PTC 보호 (`gaitlite_4l_bom.csv` 수정 완료):** `F_PTC_ENCL/R` = **`Littelfuse 0805L020WR` (200 mA PTC)** · `F_PTC_HMI` = **`Littelfuse 0805L050YR` (500 mA PTC)**
- **발열 시뮬레이션 (`pcb_thermal_simulator.py`):** 평지 보행 30분 `T_skin = 27.67°C`, 계단 오르기 60초 버스트 `T_skin = 28.96°C` (`PASS ≤ 41°C`).

---

## 4. 최소 센서 제어 (`minimal_sensor_classifier.py`)

발바닥 압력센서(FSR)와 근전도(sEMG) 없이 **허리 `1× ICM-42688-P` IMU + 좌/우 고관절 `AS5047P` 엔코더 `2`개**만으로 5가지 모드를 판별합니다(`6.00:1`, `≤ 7.5 A` 안전 범위 내 토크 출력):

| 시나리오 | 판별 모드 | 권장 보조 토크 (`Nm`, `6.00:1` 기준) |
| :--- | :---: | :---: |
| 정지 기립 | `STANDING` | `0.0 Nm` |
| 평지 보행 | `LEVEL_WALK` | `+3.8 Nm` (위상 선행 `+0.05`) |
| 계단/경사 오르기 | `STAIR_ASCENT` | `+6.4 Nm` (위상 선행 `+0.08`, 피크 한계 내) |
| 계단/경사 내려가기 | `STAIR_DESCENT` | `-2.4 Nm` (신전/감속 감쇠) |
| 앉았다 일어서기 | `SIT_TO_STAND` | `-5.8 Nm` (양측 신전 보조) |

- **산출물 전체 경로:** [`samples/gaitlite-w1-daily-wearable/`](file://samples/gaitlite-w1-daily-wearable/)
