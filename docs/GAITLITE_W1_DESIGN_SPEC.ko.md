# 초경량 일상 보행보조 웨어러블 로봇 `GaitLite-W1` 풀스택 설계서 (Rev 2.0 — Factory-DFM)

> 대상 제품: **일상 보행 · 등산/계단 보조 · 근력 저항 운동 겸용 초경량 고관절 웨어러블 로봇 (`ISO 13482` 개인돌봄/일상보조 트랙)**  
> 핵심 목표: **총중량 `1,922.2 g` (51개 BOM 실합산, 배터리 포함 `≤ 2.0 kg`)** · **최대 보조 토크 `20 Nm / hip` (추정 `420 W` 피크)** · **저소음 `< 44 dBA @ 1 m`** · **무공구 자가 착용 `20.0 s`**  
> B-Rep `.STEP`: [`gaitlite_w1_complete.step`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/gaitlite_w1_complete.step) (**`12.49 MB` · `205` 단일 솔리드 · `3,487` 면 · `260` 정밀 접촉 · 간섭 `0`쌍 (`0.0 mm³`) · `1`개 완전 연결 어셈블리 (`mechanically_connected=True`)**)  
> 제작 패키지: 개별 가공 `.STEP` `11`종([`cad/parts/`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/parts/)) · CNC 2D `.DXF` `4`종([`cad/dxf/`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/dxf/)) · 공장 BOM([`manufacturing_bom.csv`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/manufacturing_bom.csv), `51`라인/`146`EA/`62` ISO DIN 912 SHCS) · DFM 게이트([`dfm_audit_report.json`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/dfm_audit_report.json), `9/9 PASS`)  
> 메인보드 PCB (Rev 3.1): [`gaitlite_4l_mainboard.kicad_pcb`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/pcb_driver/gaitlite_4l_mainboard.kicad_pcb) (**`118×64 mm` 4층 2 oz · 공식 KiCad 10 풋프린트 `184`개 · `152` 넷 · `2,580` 트랙 · `316` 비아 · `KiCad 10.0.9 DRC/ERC: 0 Errors · 0 Unconnected` · Kelvin v0.2.6 오토라우터 · Turnkey ZIP [`503.8 KB`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/fab_release/gaitlite_4l_mainboard/gaitlite_4l_mainboard_ORDERING_PACKAGE.zip)**)  
> 전용 6S Smart BMS PCB (Rev 3.1): [`gaitlite_bms_6s_4l.kicad_pcb`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/pcb_driver/gaitlite_bms_6s_4l.kicad_pcb) (**`80×42 mm` 4층 2 oz · `55`개 FPs · `42` 넷 · `458` 트랙 · `53` 비아 · `0 DRC / 0 ERC / 0 Unconnected` · `BQ76942PFBR` + `BQ34Z100PW-R2` + `2× IPT015N10N5` + Turnkey ZIP [`138.4 KB`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/fab_release/gaitlite_bms_6s_4l/gaitlite_bms_6s_4l_ORDERING_PACKAGE.zip)**)  
> 진짜 9축 IMU, PD 3.0 & 6S 충전기: **`ICM-42688-P` (LGA-14) + `BMM350` (WLCSP-9, `TPS7A2018` 1.8 V LDO, 모터 최원거리 `54.45 mm`)** + **`STUSB4500QTR` (USB-C PD 3.0 65W/100W 협상)** + **`TI BQ25756RRVR` (`BAT46W` 100V 쇼트키, `249k/16.2k 0.1%` Kelvin `CHG_FBG`, JEITA `5.23k/30.1k`, `D_STAT1/2`)**  
> 배터리 팩 & 안전 상세서: **`6S1P` Molicel `INR-21700-P45B` (`21.6 V / 4.5 Ah / 97.2 Wh < 100 Wh UN38.3 기내반입`, `2.43 h` 정격 / `2.14 h` 최악, `481.4 g`, `20 A` 퓨즈)** · [`BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · [`PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md)  
> 3D 단면도 & 모듈별 조립도: [`gaitlite_w1_cutaway.html`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/docs/illustrate/gaitlite_w1_cutaway.html) · [`illustrate_gaitlite_w1_cutaway.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/illustrate_gaitlite_w1_cutaway.png) · [`gaitlite_modular_assembly_diagrams.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_modular_assembly_diagrams.png) · [`gaitlite_4l_schematic.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_4l_schematic.png)  
> 벤치마크 & 스튜디오 렌더: [`gaitlite_pcb_kelvin_studio.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_pcb_kelvin_studio.png) · [`gaitlite_pcb_imu_macro.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_pcb_imu_macro.png) · [`09-kicad10-vs-kelvin-rust-eda-benchmark.md`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/skills/gait-robot-pcb-hardware-design/references/09-kicad10-vs-kelvin-rust-eda-benchmark.md)  
> 금형/3D프린팅 팩: [`mold_and_3dp_report.json`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/mold_and_3dp_report.json) (**금형 `.STEP` `3/3 PASS` · 3DP `.3MF`/`.STL` `4/4 PASS`**) · [`GaitLite_W1_Full_BuildPlate.3mf`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/print_3dp/GaitLite_W1_Full_BuildPlate.3mf) (`123.9 KB`) · [`MOLD_AND_3DP_MANUFACTURING_GUIDE.ko.md`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/MOLD_AND_3DP_MANUFACTURING_GUIDE.ko.md) · [`gaitlite_mold_and_3dp_dfm.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_mold_and_3dp_dfm.png)  
> 시연 GIF: [`demo_lightweight_daily_hip_robot.gif`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/demo_lightweight_daily_hip_robot.gif) | 단면 제조도: [`lightweight_hip_manufacturing_drawings.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/lightweight_hip_manufacturing_drawings.png) | 도면: [`lightweight_hip_cad_blueprint.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/lightweight_hip_cad_blueprint.png) | PCB: [`lightweight_hip_pcb_artwork.png`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/lightweight_hip_pcb_artwork.png)  
> ISO 128 도면 세트 (6장 `.PDF`/`.SVG`/`.PNG`): [`GaitLite_W1_ISO_Drawing_Pack.pdf`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/drawings/GaitLite_W1_ISO_Drawing_Pack.pdf) (`3.57 MB`) · [`Sheet 1 GA`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet1_ga.png) · [`Sheet 2 단면`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet2_sections.png) · [`Sheet 3 부품도`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet3_parts.png) · [`Sheet 4 분해도/BOM`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet4_exploded.png) · [`Sheet 5 모터/인볼류트 기어`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet5_motor_gears.png) · [`Sheet 6 베어링/ISO 4762 나사`](file:///Users/jaichang/.gemini/antigravity/scratch/gait-robotics-skills/assets/gaitlite_iso_sheet6_bearings_fasteners.png)

---

## 1. 글로벌 상용 초경량 보행보조 로봇 벤치마크 비교 (웹 리서치 기반)

| 제품명 | 총중량 | 최대 토크 / 출력 | 배터리 / 사용시간 | 핵심 특징 · 포지셔닝 |
| :--- | :---: | :---: | :---: | :--- |
| **WIRobotics WIM S** | `~1.6 kg` (배터리 포함) | `6 Nm` | 내장형 · 약 `2 h` 연속 | 단일 모터 대칭 보조, 고령자·일상 웰니스 |
| **WIRobotics WIM EX** | `~1.7 kg` | `~8 Nm` (`+33%`) | 탈부착 교체형 배터리 | 최대 시속 `10 km`, 경등산·조깅 보조 |
| **Samsung Bot Fit** | `~2.9 kg` | 듀얼 BLDC 보조/저항 | 앱 연동 데일리 | 자세 교정·피트니스·갤럭시 생태계 연동 |
| **Hypershell Carbon X** | `1.8 kg` (배터리 제외) | `32 Nm` / `800 W` | `72 Wh` (`~17.5 km`) | 등산·트레킹·AI 멀티포스처 |
| **Dnsys X1 Carbon** | `1.6 kg` (기구부) | `40 Nm` / `900 W` | `240 g` USB-C 교체형 + KERS | 트레일 러닝·고출력 대비 중량비 |
| **Angel Suit H10** | `2.8 kg` (Standard) | `15 Nm` (2등급 의료기기) | 탈부착 · 약 `2 h` | 병원/일상 재활, 7센서 AI 의도 파악 |
| **`GaitLite-W1` (Rev 2.0)** | **`1.92 kg` (51라인 BOM)** | **`20 Nm/hip` (`420 W` 추정)** | **`97.2 Wh` (`6S1P` P45B, `<100Wh` UN38.3, `2.43 h`)** | **205솔리드 DFM · `20.0 s` 착용 · `ISO 13482`** |

> 솔직한 한계 명시: `GaitLite-W1` Rev 2.0은 실제 가공·조립 가능한 B-Rep `.STEP`/`.DXF`/BOM 및 OpenCASCADE 무간섭·단일연결 검증까지 마쳤으나, 로컬 환경에 `gmsh`/`ccx`가 미설치되어 **3D 구조 FEA 피로해석, 실제 모터 다이나모 토크·발열 실측, `dBA` 무향실 소음 측정, `KC`·`ISO 13482` 공인 시험**은 시제품 제작 후 별도로 수행해야 합니다.

---

## 2. 질량 예산(`1,880 g`) 및 기구·길이조절 CAD 설계 (`gaitlite_w1_complete.step`)

무릎·종아리·신발 하드웨어를 완전히 제거하여 **사용자가 평소 신는 운동화·구두 그대로** 착용하며, 전체 질량의 `> 80%`를 골반/허리 중심부에 집중시켜 보행 관성 부담을 최소화했습니다.

| 서브시스템 | 핵심 소재 / COTS 사양 | 목표 질량 (g) | 비중 |
| :--- | :--- | :---: | :---: |
| 후면 C-아치 허리 코어 + 내부 스파인 | `UL 94 V-0 PC/ABS` + `CNC Al 7075` | `310 g` | `16.5%` |
| `GaitLite-4L` 단일 통합 메인보드 | `88×46 mm` 4L 2 oz + `nRF54L15` + `ICM-42688-P` | `45 g` | `2.4%` |
| `21.6 V` 교체형 USB-C PD 배터리 팩 | `6S` `108 Wh` 팩 (3초 마그네틱 탈착) | `260 g` | `13.8%` |
| 허리 벨트 + 요추 쿠션 + 버클 | `ISO 10993` TPU + `Fidlock®` 마그네틱 버클 | `215 g` | `11.4%` |
| 좌/우 팬케이크 고관절 QDD 포드 (`×2`) | `Ø64×24 mm` · `6:1` 유성(`Z=42/18/12`) · `RU42`급 | `640 g` | `34.0%` |
| 좌/우 커브드 CFRP 허벅지 블레이드 (`×2`) | `CFRP T700` + `G10/GFRP` 절연 + `Al` 슬라이더 | `210 g` | `11.2%` |
| 좌/우 전방 허벅지 패들 + 스트랩 (`×2`) | `PA12-CF30` + 세척 가능 TPU 쿠션 | `145 g` | `7.7%` |
| 체결류 · 내부 하네스 · 실링 | `M3/M4` A4 + 고굴곡 실리콘 + O-링 | `55 g` | `2.9%` |
| **총계** | **배터리 및 전체 스트랩 포함** | **`1,880 g`** | **`100%`** |

### 조절부 및 허리·허벅지 벨트 상세 (`waist_thigh_belt_sizing.py` · `waist_thigh_belt_spec.json`)
- **허리 폭 조절(`LW_111`, `260–390 mm`)**: `5 mm` 디텐트 인덱스 윙 + 티얼 락 탭(`LW_112`)으로 남녀노소 대칭 피팅.
- **허리 둘레 벨트 조절(`LW_113–116`, `68–118 cm`)**: 전면 `Fidlock®` 마그네틱 퀵버클(`LW_114`) + 좌/우 티얼 래더락 조절 버클(`LW_115`) + 오렌지 당김 탭(`LW_116`).
- **허벅지 길이 조절(`LW_303–306`, `60 mm` 스트로크)**: `10 mm × 6`단 디텐트 홀 + 일체형 오렌지 퀵릴리즈 핀(`LW_305`) + 티얼 분할 칼라 + `0.5 mm G10/GFRP` 갈바닉 절연 슬리브(`CFRP↔Al` 전위차 차단).
- **허벅지 둘레 360° 랩 벨트(`LW_310–313`, `38–66 cm`)**: 후면 32 mm 폭 랩 스트랩(`LW_310`) + 외측 티얼 마그네틱 퀵버클(`LW_311`) + 내측 래더락(`LW_312`) + 오렌지 벨크로 당김 탭(`LW_313`).

| 항목 (기준 체형: 허리 `84 cm` · 허벅지 `52 cm` · 허벅지 길이 `41 cm`, `1.88 kg`, `20 Nm`) | 계산값 | 설계 한계 | 판정 |
| :--- | :---: | :---: | :---: |
| 허리 윙 폭 / 측당 웨빙 여유 (`tail`) | `300.0 mm` / `235.0 mm` | `260–390 mm` / `≥ 110.0 mm` | PASS |
| 허리 동적 하중(`2.5g`) / 후프 장력 / 접촉압 | `46.11 N` / `16.31 N` / **`3.21 kPa`** | 연속 `≤ 8.0 kPa` | PASS |
| 허리 웨빙 SF / 마그네틱 버클 SF | **`122.65`** / **`21.46`** | `SF ≥ 10` / `SF ≥ 4` | PASS |
| 허벅지 슬라이더 오프셋 / 랩 스트랩 여유 | `30.0 mm` / `230.0 mm` | `0–60 mm` (`10 mm` 피치) | PASS |
| 허벅지 접선력 / 전방 패들 버스트 압력 (`68 cm²`) | `71.43 N` / **`10.5 kPa`** | `≤ 35.0 kPa` | PASS |
| 허벅지 후면 스트랩 장력 / 웨빙 SF / 버클 SF | `35.71 N` / **`56.0`** / **`9.8`** | `SF ≥ 10` / `SF ≥ 4` | PASS |
| 예상 자가 착용 시간 (Fidlock `4s` + 허리 조절 `4s` + 허벅지 버클 `6s` + 벨크로 `6s`) | **`20.0 s`** | `≤ 25.0 s` | PASS |
- **고관절 팬케이크 QDD(`LW_200_L/R`, `Ø64×24 mm`)**: `12`슬롯 구리 권선 + `6:1` 유성기어(`Z_s=18, Z_p=12, Z_r=42`) + `RU42`급 슬림 베어링.
  - **스킬 검증 주의점 (`drivetrain/bearing_motor_compat_report.json`)**: `THK_RU42` 단일 베어링에 임상급 대형 모멘트를 가정할 경우 `L10 = 300.9 h`, `static_s0 = 1.22`로 **`ok: false`**가 검출되었습니다. 일상 보조(피크 `20 Nm`)에서는 측면 패들 하중을 허리 벨트로 분산시키되, 장수명/고하중 모델은 **`THK_RU66` 또는 복열 베어링으로 상향**해야 함을 정직하게 명시합니다.

---

## 3. 단일 4층 메인보드(`GaitLite-4L`) · 전원 · 발열 · BLE 6.0

- **보드 사양**: **`102 × 52 mm`**, **4-Layer 2 oz** (`F.Cu` 신호/전력 · `In1.Cu` 안티패드/RF 킵아웃 적용 솔리드 `GND` · `In2.Cu` 분할 `21.6 V / 3V3` · `B.Cu` 방열/보조 배선). `LW_104` 하우징 내부 캐비티(`210 × 66 mm`)에 여유 있게 수납됩니다.
- **실제 KiCad 10.0.9 + Kelvin v0.2.6 검증**: 공식 KiCad 10 풋프린트 **`70`개** (내장 `.step` 3D 모델 포함) · **`82` 넷** · **`750` 트랙** · **`239` 비아** · **`6` 구리 존** · **`kicad-cli pcb drc --severity-all --refill-zones`: `0 Errors · 0 Unconnected` (`1` 경미한 Warning)** · **실제 Gerber/Excellon/POS `29`개 파일** 생성 완료.
- **주요 IC 구성**: `STM32G474CEU6`(듀얼 고관절 `40 kHz` FOC), `2× DRV8316CR`(내장 FET 드라이버, 핀 직결 디커플링 + `3×3` 서멀 비아), **`TI BQ25756RRVR`**(**1–14S / 6S 양방향 벅-부스트 USB-C PD 충전기**, 기존 1–4S `BQ25792` 오류 교정 완료!), `SMDJ28CA` 회생 TVS, `TPS54331`(`5 V`), `TPS7A2033`(`3V3_RF`), `NORA-B206-10B`(**`nRF54L15` BLE 6.0/6.2**, NW 모서리 전층 RF 킵아웃), **데이터시트 정합 진짜 9축 IMU: `ICM-42688-P` (14핀 LGA-14, `VDD 2.2 µF + 100 nF`, `VDDIO 10 nF`) + `Bosch BMM350` 3축 TMR 지자기 센서 (9핀 WLCSP, 모터에서 `40.66 mm` 최원거리 북측 배치, 전용 `TPS7A2018` `1.8 V` LDO, `CRST 2.2 µF` low-ESL, `I2C 4.7 kΩ` 풀업, Field Shock Recovery)**, `TC2030` 6핀 포고 SWD. (`imu_9axis_validation.json`: `all_checks_ok: true`, `issue_count: 0`, `warnings: []`)
- **발열 시뮬레이션 (`pcb_thermal_simulator.py`, `lightweight_hip_qdd`)**:
  - 평지 보행 30분: `T_j = 32.36°C`, `T_pcb = 29.31°C`, **`T_skin = 27.67°C` (`PASS ≤ 41°C`)**
  - 계단 오르기 60초 버스트: `T_j = 38.63°C`, **`T_skin = 28.96°C` (`PASS ≤ 41°C`)**
- **무선 통신 & 안전 방화벽 (`wireless_ble_circuit_and_app_designer.py`)**:
  - `nRF54L15` (`BLE 6.0`), 피크 TX `10.0 mA` / `TPS7A2033` `300 mA` (`30×` 마진), 브라운아웃 드룹 `4.7 mV`, `PC/ABS` 하우징 내 **`10 m` 링크 마진 `35.8 dB` (`all_checks_ok: true`)**.
- **참고 (`electrical_system_spec.json` vs 경량 팩)**: 스킬 기본값 `6S2P 21700`(`9.0 Ah`, `194.4 Wh`, `962.9 g`, `4.86 h`)은 장기 연속 운전용이고, `GaitLite-W1` 초경량(`1.88 kg`) 타겟에서는 **`6S1P` 고에너지 셀(`5.0 Ah`, `108 Wh`, `~260 g`, `2.5 h`)** 교체형 카세트(여분 팩 휴대) 구성을 채택했습니다.

---

## 4. 최소 센서 제어 (`minimal_sensor_classifier.py`) & 생성 펌웨어

발바닥 압력센서(FSR)와 근전도(sEMG)를 완전히 배제하고 **허리 `1× ICM-42688-P` IMU + 좌/우 고관절 엔코더 `2`개**만으로 5가지 모드를 판별합니다(히스테리시스 체류시간 적용):

| 시나리오 | 판별 모드 | 레벨 3 권장 보조 토크 (`Nm`) |
| :--- | :---: | :---: |
| 정지 기립 | `STANDING` | `0.0 Nm` |
| 평지 보행 | `LEVEL_WALK` | `+6.0 Nm` (위상 선행 `+0.05`) |
| 계단/경사 오르기 | `STAIR_ASCENT` | `+9.43 Nm` (위상 선행 `+0.08`) |
| 계단/경사 내려가기 | `STAIR_DESCENT` | `-3.6 Nm` (신전/감속 감쇠) |
| 앉았다 일어서기 | `SIT_TO_STAND` | `-8.4 Nm` (양측 신전 보조) |

- **스킬 생성 산출물 전체 경로**: [`/Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/) (`codesign/`, `pcb_driver/`, `electrical/`, `wireless_ble/`, `drivetrain/`, `materials/`, `control/`, `firmware_control/`, `cad/`).


---

## Rev 3.2 업데이트 (`GaitLite-4L` Apple Matte Black + ENIG · Sheet 7 조절부 · 공장 표준 조립도)

- **메인보드 (`gaitlite_4l_mainboard`):** `118×64 mm`, `4L 2oz`, **`208 FPs · 157 nets · 2,759 trk · 359 via · 0 DRC · 61 warn (↓489) · 0 ERC · 0 unc`**, `462.1 KB` Turnkey ZIP. (`J_ESTOP` 하드웨어 NC + `Q_PWR_KILL` + 2×2 4버튼/ESD + `MCU_LED_STAT/FLT` + `3×FID` + `5×ICT TP` + `BMM350` 모터 거리 `54.45 mm`.)
- **길이/벨트 조절부 상세도 (Sheet 7, `GW1-ADJ-701`):** [`gaitlite_length_adjuster_detail_drawing.png`](../assets/gaitlite_length_adjuster_detail_drawing.png) · **7페이지 통합 PDF:** [`GaitLite_W1_ISO_Drawing_Pack.pdf`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/drawings/GaitLite_W1_ISO_Drawing_Pack.pdf).
- **3D 케이블 하네스 (`GW1-HAR-001`):** [`gaitlite_w1_cable_harness.step`](file:///Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/cad/gaitlite_w1_cable_harness.step) (`28` solids, `valid=True`) · [`gaitlite_cable_harness_assembly.png`](../assets/gaitlite_cable_harness_assembly.png).
- **공장 표준 모듈별 조립도 (`GW1-ASM-STD-001`):** [`gaitlite_modular_assembly_diagrams.png`](../assets/gaitlite_modular_assembly_diagrams.png).
