# PCB 커넥터 방향 전수 감사 · 수정 내역 및 매칭 케이블 구매/핀아웃 가이드 (`docs/26`)

> **작성 기준:** 2026-12-27 · KiCad `10.0.9` + Kelvin `v0.2.6` + 순수 Python 표준 라이브러리 자동 감사기(`audit_kicad_connector_orientations()`)  
> **적용 범위:** 양산형 7종 전체 PCB (`EXO-12DOF` 5종 `676 FPs` + `GaitLite-W1` 2종 `328 FPs`, 총 **`1,004 FPs`** / 전자소자 **`963`**, 수평 엣지 커넥터 **`47`개**)  
> **핵심 결과 (`Rev 4.7`):** 수평 엣지 커넥터 **`47/47 (100%)` 외곽 정상**, 공식 데이터시트 핀아웃 교정(`LAN9252 DS00001909`, `BQ76952PFBR SLUSDU1`, `DRV8353RS SLVSES1` + `SDO 10k` 풀업, `ADS1256 SBAS288`, `STM32H743 HSE+LSE`), **7/7 보드 DRC `0 ERR / 0 UNC`**, **7/7 `.kicad_sch` ERC `0 Errors`**, **7/7 `ORDERING_PACKAGE.zip` 리패키징(`0` 미매핑 BOM)**을 달성했습니다.
>
> **Rev 6.4 조립공정 산출물 추가:**
> - **암수 커넥터 페어링 BOM CSV (자동 생성기 [connector_mating_bom_generator.py](../skills/gait-robot-pcb-hardware-design/scripts/connector_mating_bom_generator.py)):**
>   - 12-DOF EXO (`154` 쌍/대, 크림프·페룰 `+15%` 여유분 `470`개, `J_CUFF_FIT`/`J_HEEL_CUP` 포함): [EXO12DOF_CONNECTOR_MATING_PAIR_BOM.csv](../samples/exo-12dof-sci-rehab/hardware/fab_release/EXO12DOF_CONNECTOR_MATING_PAIR_BOM.csv)
>   - GaitLite-W1 (`20` 쌍/대, 크림프·페룰 `+15%` 여유분 `71`개, `TI EV2400` 지그 포함): [GAITLITE_W1_CONNECTOR_MATING_PAIR_BOM.csv](../samples/gaitlite-w1-daily-wearable/fab_release/GAITLITE_W1_CONNECTOR_MATING_PAIR_BOM.csv)
> - **Build123d 체결 3D CAD `.step` 10종 & 조립 스펙 시트:** [connectors_mated_cad/](../samples/exo-12dof-sci-rehab/hardware/connectors_mated_cad/) (`CONN_01..CONN_10.step`, [CONNECTOR_MATING_SPEC_AND_ENVELOPE_SHEET.svg](../samples/exo-12dof-sci-rehab/hardware/connectors_mated_cad/CONNECTOR_MATING_SPEC_AND_ENVELOPE_SHEET.svg))
> - **프로그래밍 커넥터 교정 (`Rev 6.4`):** `U_RF` (`MDBT50Q-1MV2`, nRF52840) `RF_NRST` **Pin `43 → 40` (`P0.18/nRESET`)** 교정 + `J_SWD_RF` (`TC2030_NRF52`) **`USBLC6-4SC6` ESD / `33 Ω` 댐핑** 추가 (`PelvicHub-8L`, `GaitLite-4L`).
> - **Rev 6.3 신규 커넥터:** `PelvicHub-8L` **`J_CUFF_FIT`** (`SM05B-GHS-TB` ↔ `GHR-05V-S`, `C189625`), `FootGRF-4L` **`J_HEEL_CUP`** (`SM02B-GHS-TB` ↔ `GHR-02V-S`, `C189622`).

---

## 1. 감사 결과 요약 (Before → After)

### 1.1 왜 이런 문제가 발생했는가? — KiCad 10 풋프린트별 `rot=0°` 케이블 출구 벡터

KiCad 10(화면상 **Y-down 좌표계**, 반시계 회전 CCW)에서 각 공식 수평 커넥터의 `rot=0°` 기준 **실제 플러그/전선 삽입구 방향**은 다음과 같습니다. 특히 **`AMASS XT30PW-M`은 다른 모든 커넥터와 정반대(`-Y`)**를 향하므로, 단순 감으로 회전하면 반드시 반대로 배치됩니다.

| 커넥터 패밀리 | `rot=0°` 삽입구 벡터 | TOP (`-Y`) | BOT (`+Y`) | RIGHT (`+X`) | LEFT (`-X`) | KiCad 10 내장 `.step` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `JST_GH_SM*Horizontal` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | O (정상 렌더) |
| `JST_XH_S*Horizontal` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | O (정상 렌더) |
| `TerminalBlock_Phoenix_MKDS*Horizontal` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | O (정상 렌더) |
| `USB_C_Receptacle_GCT_USB4105*Horizontal` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | O (정상 렌더) |
| `microSD_HC_Hirose_DM3AT*` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | O (정상 렌더) |
| `RJ45_Abracon_ARJP11A*Horizontal` | `(0, +1)` (`+Y`) | **`180°`** | **`0°`** | **`90°`** | **`-90°`** | X *(아래 주석)* |
| `AMASS_XT30PW-M*Horizontal` | **`(0, -1)` (`-Y`)** | **`0°`** | **`180°`** | **`-90°`** | **`+90°`** | X *(아래 주석)* |

> **투명성 주석 (로컬 3D 미리보기 모델):** `RJ45_Abracon_ARJP11A-MA_Horizontal` 및 `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal`은 모두 KiCad 10 공식 풋프린트이며 구리 패드·홀·코트야드는 정확하지만, 현재 로컬 KiCad 10 기본 `3dmodels/` 번들에 해당 `.step` 파일이 포함되어 있지 않아 3D 뷰어에서 빈 패드 윤곽으로 표시됩니다. 제조용 Gerber/Drill/POS 출력 및 전기적 연결에는 전혀 영향이 없으나, 기구 케이스 간섭 검수 시 외형 치수(`RJ45: 19.5×24.3 mm`, `XT30PW-M: 14.3×18.0 mm`)를 직접 대조해야 합니다.

### 1.2 전 7종 PCB 감사·수정 및 DRC 검증 표

| PCB 보드 | 크기 / 층수 | FPs / Nets / Tracks / Vias | Before 안쪽 불량 | After 외곽 정상 | KiCad 10 DRC | 주요 회전·위치 수정 내역 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`gait_exo_pelvic_hub_8l`** | `136×96 mm` / 8L | `225 / 146 / 1,931 / 288` | **`8 / 10`** | **`12 / 12`** | **`0 ERR / 0 UNC`** (`65 WARN`) | **`LAN9252 DS00001909` (`1/2/11/52..55/57`)** · `H7 HSE+LSE` · `24AA16` · `J_CHG_OUT` · `J_HMI_PANEL` |
| **`gait_exo_joint_ring_6l`** | `OD94/ID26` / 6L | `140 / 99 / 999 / 202` | **`1 / 3`** | **`7 / 7`** | **`0 ERR / 0 UNC`** (`28 WARN`) | **`DRV8353RS SLVSES1` 전핀 + `R_DRV_SDO 10k`** · `J_PHASE_UVW/J_BRAKE/J_ENC_EXT` |
| **`gait_exo_bms_charger_4l`** | `124×76 mm` / 4L | `151 / 116 / 1,630 / 214` | **`4 / 4`** | **`4 / 4`** | **`0 ERR / 0 UNC`** (`239 WARN`) | **`BQ76952PFBR SLUSDU1` 48-TQFP 정식 핀 교정** · `STM32G431` FDCAN+HSE |
| **`gait_exo_foot_grf_4l`** | `88×48 mm` / 4L | `101 / 68 / 765 / 101` | **`5 / 5`** | **`6 / 6`** | **`0 ERR / 0 UNC`** (`28 WARN`) | **`ADS1256 SBAS288` (`XTAL 19/20`)** · `+Y_MCU 8 MHz HSE` · `48V→5.48V` 벅 |
| **`gait_exo_crutch_ui_2l`** | `68×36 mm` / 2L | `59 / 28 / 353 / 35` | **`1 / 1`** | **`1 / 1`** | **`0 ERR / 0 UNC`** (`20 WARN`) | `J_UI` `180°→0°` (RS-485 `STM32G031` SWD ESD 완비) |
| **`gaitlite_4l_mainboard`** | `134×66 mm` / 4L | `273 / 184 / 3,232 / 449` | **`8 / 11`** | **`12 / 12`** | **`0 ERR / 0 UNC`** (`76 WARN`) | **`+R_OSC_EXT`** · `2-ch FOC CSA` · `FB_BK/VREF` · `J_HMI_PANEL 6P` |
| **`gaitlite_bms_6s_4l`** | `80×42 mm` / 4L | `55 / 42 / 462 / 62` | **`5 / 5`** | **`5 / 5`** | **`0 ERR / 0 UNC`** (`68 WARN`) | **`BQ76942 6S VC10-VC9` 최상위 셀(`VC6_TOP`) 규칙 수정** |
| **합계** | **7종 전수** | **`1,004 FPs`** | **`32 / 39` 불량** | **`47 / 47` 정상** | **7/7 `0 ERR / 0 UNC`** | **7/7 `.kicad_sch` `ERC 0` · 7/7 발주 ZIP(`0` 미매핑) · `test_17` 핀 회귀 게이트** |

### 1.3 재발 방지 자동 게이트 실행 방법

```bash
# 수평 엣지 커넥터 외곽 방향만 빠르게 검사 (직사각형 + 원형 환형 Edge.Cuts 모두 지원, dot >= 0.5)
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py \
  --pcb samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb \
  --check-connectors-only

# 전체 안전·패시브·온도센서·커넥터 방향 통합 감사
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py \
  --pcb samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb \
  --profile pelvic_hub_8l
```

---

## 2. 보드별 전체 커넥터 → 매칭 케이블·하우징·핀아웃 완전 가이드

> **표기 규칙:** JST-GH 기성품 프리크림프 리드는 **`AGHGH26K305`**(`26 AWG`, 양단 크림프, `305 mm`, 고전류/신호용) 또는 **`AGHGH28K305`**(`28 AWG`, `305 mm`)를 구매해 **하우징(`GHR-xxV-S`)에 딸깍 소리 날 때까지 끼워 넣으면** 전용 압착기 없이 즉시 제작할 수 있습니다. Phoenix 나사 단자대는 **부트레이스 페룰(`AI 1,5-8 BK` / `AI 2,5-8 BU`)**을 압착해 체결 토크 **`0.5–0.6 Nm`**로 고정합니다.

### 2.1 `PelvicHub-8L` (`gait_exo_pelvic_hub_8l`, 중앙 제어 허브 · 15개 커넥터)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그 / 미디어** | **크림프 단자 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_BAT`** | 48 V 허브 분기 전원 입력 (`15 A`) | 수직 상면 (`0°`) | `AMASS XT60-M` (`XT60_48V_HUB_15A`) | **`AMASS XT60H-F`** (섀시 PDB 15 A 분기) | 납땜 후 열수축튜브 마감 | `12–14 AWG` 실리콘 (다리 `W2/W3` 35 A는 PDB 직결!) | `1: V48_RAW(+)`, `2: GND(-)` |
| **`J_CHG_DOCK`** | 58.4 V 의료용 충전 도크 입력 | RIGHT `+X` (`90°`) | `Phoenix MKDS-1,5-3-5.08` | 나사식 3P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `14–16 AWG` 실리콘 3심 | `1: V58_CHG_DOCK`, `2: STO_CHG_LOCK`, `3: GND` |
| **`J_CHG_OUT`** | **58.4 V 퓨즈 보호 충전 출력 (→ BMS)** | TOP `-Y` (`180°`) | `Phoenix MKDS-1,5-2-5.08` | 나사식 2P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `14–16 AWG` 실리콘 2심 (`F_CHG 15A` + `SMDJ60A` 보호) | `1: V58_CHG_FUSED(+)`, `2: GND(-)` |
| **`J_BRK_DUMP`** | 외장 회생 제동 저항 `4.7 Ω 100 W` | TOP `-Y` (`180°`) | `Phoenix MKDS-1,5-2-5.08` | 나사식 2P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `14–16 AWG` 내열 실리콘(`200°C`) | `1: V48_BUS`, `2: BRK_SW` |
| **`J_CAN_L`** | 좌측 다리 CAN-FD 5 Mbps 트렁크 | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANL_HX`, `2: CANL_LX`, `3: STO_A_IN`, `4: GND` |
| **`J_CAN_R`** | 우측 다리 CAN-FD 5 Mbps 트렁크 | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANR_HX`, `2: CANR_LX`, `3: STO_A_IN`, `4: GND` |
| **`J_TEMP_SKIN`** | 요추 피부온도 프로브 (`TMP117`) | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 4심 실드 I2C (`≤ 0.3 m`) | `1: 3V3_DIG`, `2: GND`, `3: I2C_SCL`, `4: I2C_SDA` |
| **`J_ESTOP`** | 이중화 NC 비상정지 (STO A/B) | BOT `+Y` (`0°`) | `JST SM06B-GHS-TB` | **`JST GHR-06V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 6심 (`STO` 채널별 리턴 분리) | `1: STO_A_RAW`, `2: GND`, `3: STO_B_RAW`, `4: GND`, `5: 3V3_DIG`, `6: GND` |
| **`J_CRUTCH`** | 듀얼모드 목발/핸드헬드 RS-485 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** *(또는 IP54 캡 마감)* | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 페어 실드 | `1: 5V`, `2: GND`, `3: RS485_A`, `4: RS485_B` |
| **`J_HMI_PANEL`** | **백팩 외장 물리 버튼 (`F_PANEL` GPIO)** | BOT `+Y` (`0°`) | `JST SM08B-GHS-TB` | **`JST GHR-08V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 8심 패널 하네스 (`USBLC6`+RC 보호) | `1: 3V3`, `2: GND`, `3: PWR`, `4: STAND(PD5)`, `5: WALK(PD6)`, `6: SIT(PD7)`, `7: PAUSE(PB4)`, `8: LED(PB5)` |
| **`J_ETH1`** | EtherCAT 입력 (`100BASE-TX`) | LEFT `-X` (`-90°`) | `Abracon ARJP11A-MA` | **표준 RJ45 플러그 (`T568B`)** | **기성품 `CAT6A S/FTP` 패치 케이블** | 이중차폐 STP (`≤ 10 m`) | `1: TX+`, `2: TX-`, `3: RX+`, `6: RX-`, `4/5/7/8/SH: GND` |
| **`J_USBC`** | USB-C 진단 · 펌웨어 콘솔 (5 V) | LEFT `-X` (`-90°`) | `GCT USB4105-xx-A` | **USB-C 수 플러그** | 기성품 `USB-C data cable` (`5 V/3 A`) | USB 2.0 데이터 지원 정품 케이블 | `A4/B4/A9/B9: 5V`, `A6/B6: D+`, `A7/B7: D-`, `A5/B5: CC1/2` |
| **`J_MSD`** | 환자 보행 로그 Primary 저장소 | LEFT `-X` (`-90°`) | `Hirose DM3AT-SF-PEJM5` | **산업용 `microSDHC/SDXC`** | `32–64 GB SLC/pSLC` (`-40~+85°C`) | 푸시-푸시 삽입 (IP54 TPU 도어) | `1: D2`, `2: D3`, `3: CMD`, `4: 3V3`, `5: CLK`, `6: GND`, `7: D0`, `8: D1`, `9: CD_N` |
| **`J_SWD_MCU`** | `STM32H743` 디버그/플래싱 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` / `J-Link` 리본 | `28 AWG` 10심 1.27 mm 플랫 리본 | `1: 3V3`, `2: SWDIO`, `3/5/9: GND`, `4: SWCLK`, `6: SWO`, `10: NRST` |
| **`J_SWD_RF`** | `nRF54L15` BLE 모듈 플래싱 | 수직 상면 (`0°`) | `Tag-Connect TC2030-IDC-NL` | **무솔더 6핀 포고 케이블** | **`TC2030-IDC-NL`** (+ `TC2030-CLIP`) | 전용 스프링 포고 케이블 (`15–30 cm`) | `1: 3V3_RF`, `2: RF_SWDIO`, `3: RF_NRST`, `4: RF_SWCLK`, `5: GND`, `6: NC` |
| **`J_ANT`** | 2.4 GHz BLE 외장 안테나 | 수직 상면 (`0°`) | `Hirose U.FL-R-SMT-1` | **`U.FL` ↔ `RP-SMA`** 피그테일 | `1.13 mm` / `RG178` 동축 점퍼 | `50 Ω` 저손실 동축 + 2.4 GHz 안테나 | `1: RF_50`, `2: GND` |
| **`J_BOOT0`** | DFU 부트로더 선택 점퍼 | 수직 상면 (`0°`) | `1×2 2.54 mm` 핀헤더 | **`2.54 mm` 표준 점퍼 션트** | 2핀 숏트캡 (평시 분리) | - | `1: 3V3_DIG`, `2: BOOT0` |

### 2.2 `JointRing-6L` (`gait_exo_joint_ring_6l`, 관절 12개 공용 · 9개 커넥터 · Rev 4.3)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_PWR_48V`** | 48 V 주전원 입력 (`24 A`) | LEFT 외주림 (`-90°`) | `Phoenix MKDS-1,5-2-5.08` | 나사식 2P 직결 (페룰 마감) | **`AI 2,5-8 BU`** (14 AWG 페룰) | `12–14 AWG` 실리콘 (섀시 PDB `W2/W3` 직결) | `1: V48_RAW(+)`, `2: GND(-)` |
| **`J_PHASE_UVW`** | **BLDC 모터 3상 출력 (`24 A / 300 V`)** | SOUTH 외주림 (`0°`) | `Phoenix MKDS-1,5-3-5.08` | 나사식 3P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `14–16 AWG` 3심 연질 실리콘 | `1: PH_A(U)`, `2: PH_B(V)`, `3: PH_C(W)` |
| **`J_BRAKE`** | **48 V 페일세이프 홀딩 브레이크 출력** | NE 외주림 (`180°`) | `JST S2B-XH-A` (`250V / 3A`) | **`JST XHP-2`** | `SXH-001T-P0.6` (`22–24 AWG`) | `22 AWG` 2심 (`DMN10H220L` + `SS310` 프리휠링 보호) | `1: V48_BUS(+)`, `2: BRK_SW(-)` |
| **`J_ENC_EXT`** | **외장 출력축 절대 엔코더 SPI** | RIGHT 외주림 (`90°`) | `JST SM06B-GHS-TB` | **`JST GHR-06V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 6심 실드 (`USBLC6` ESD + `10 kΩ` CS) | `1: 3V3`, `2: GND`, `3: CLK`, `4: MISO`, `5: MOSI`, `6: ENC_EXT_CS` |
| **`J_BUS_IN`** | CAN-FD + Enable 입력 | RIGHT 외주림 (`90°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANH_EXT`, `2: CANL_EXT`, `3: DRV_EN`, `4: GND` |
| **`J_BUS_OUT`** | CAN-FD 다음 관절 데이지체인 | RIGHT 외주림 (`90°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANH_EXT`, `2: CANL_EXT`, `3: DRV_EN`, `4: GND` |
| **`J_STATOR_NTC`** | 모터 권선 NTC (`103AT`) 입력 | OUTER_RIM 상좌 (`180°`) | `JST SM02B-GHS-TB` | **`JST GHR-02V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 2심 내열 테플론(`125°C+`) | `1: STATOR_NTC_ADC`, `2: GND` |
| **`J_SWD_MCU`** | `STM32G474` 펌웨어 플래싱 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` 10P 리본 | `28 AWG` 10심 플랫 리본 | `1: 3V3`, `2: SWDIO`, `3/5/9: GND`, `4: SWCLK`, `10: NRST` |
| **`J_BOOT0`** | DFU 부트로더 선택 점퍼 | 수직 상면 (`0°`) | `1×2 2.54 mm` 핀헤더 | **`2.54 mm` 표준 점퍼 션트** | 2핀 숏트캡 (평시 분리) | - | `1: 3V3_DIG`, `2: BOOT0` |

> **참고 (Rev 4.3 완비):** 기존 스테이터 납땜 패드 직결 방식 대신, 실제 정비·양산 조립이 가능한 **`J_PHASE_UVW` (`Phoenix MKDS-1,5-3-5.08`, 24 A)**, **`J_BRAKE` (`JST XH 2P`, 48 V 페일세이프 브레이크 + `DMN10H220L` + `SS310`)**, **`J_ENC_EXT` (`JST GH 6P`, 외장 출력축 절대 엔코더 SPI + `USBLC6` ESD)**까지 전량 실물 외곽 커넥터로 정규화했습니다. (`test_14_motor_driver_ports_gate`로 누락 방지 자동 검증)

### 2.3 `Exo-BMS-Charger-4L` (`gait_exo_bms_charger_4l`, 15S4P LiFePO4 BMS·충전기 · 8개 커넥터)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_CHG_58V`** | 외장 58.4 V 충전 입력 | 수직 상면 (`0°`) | `AMASS XT60-M` | **`AMASS XT60H-F`** | 납땜 + 열수축튜브 | `12 AWG` 실리콘 (적/흑) | `1: V58_RAW(+)`, `2: GND(-)` |
| **`J_CELL_48V`** | 15S4P 셀 스택 입력 | 수직 상면 (`0°`) | `AMASS XT60-M` | **`AMASS XT60H-F`** | 납땜 + 열수축튜브 | `10–12 AWG` 실리콘 (적/흑) | `1: CELL_48V(+)`, `2: SHUNT_P(-)` |
| **`J_PACK_48V`** | 보호 완료 48 V 팩 출력 | 수직 상면 (`0°`) | `AMASS XT60-M` | **`AMASS XT60H-F`** | 납땜 + 열수축튜브 | `10–12 AWG` 실리콘 (적/흑) | `1: V48_OUT(+)`, `2: GND(-)` |
| **`J_BAL_A`** | 15S 셀 밸런스 하단 (`B0–B7`) | TOP `-Y` (`180°`) | `JST SM08B-GHS-TB` | **`JST GHR-08V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 8심 실리콘 | `1: B0`, `2: B1`, `3: B2`, `4: B3`, `5: B4`, `6: B5`, `7: B6`, `8: B7` |
| **`J_BAL_B`** | 15S 셀 밸런스 상단 (`B8–B14, B16`) | TOP `-Y` (`180°`) | `JST SM08B-GHS-TB` | **`JST GHR-08V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 8심 실리콘 | `1: B8`, `2: B9`, `3: B10`, `4: B11`, `5: B12`, `6: B13`, `7: B14`, `8: B16` *(15S: `VC15=VC14`)* |
| **`J_NTC`** | 셀/충전 NTC 3+1채널 (`103AT`) | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 4심 실리콘 | `1: TS1`, `2: TS2`, `3: TS3`, `4: CHG_TS` |
| **`J_CAN_BMS`** | CAN-FD + 충전 인터록 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CAN_HX`, `2: CAN_LX`, `3: STO_CHG_LOCK`, `4: GND` |
| **`J_SWD_BMS`** | `STM32G031` BMS 펌웨어 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` 10P 리본 | `28 AWG` 10심 플랫 리본 | `1: 3V3`, `2: MCU_SWDIO`, `3/5/9: GND`, `4: MCU_SWCLK`, `10: MCU_NRST` |

### 2.4 `FootGRF-4L` (`gait_exo_foot_grf_4l`, 족저 하중/IMU · 8개 커넥터)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_LC1`~`J_LC4`** | 4채널 휘트스톤 로드셀 (`CH1–4`) | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** (×4) | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 트위스트 실드(노이즈 차폐) | `1: AVDD(5V)`, `2: GND`, `3: LCx_P(+)`, `4: LCx_N(-)` |
| **`J_BUS`** | CAN-FD + STO 상태 입력 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANH_EXT`, `2: CANL_EXT`, `3: STO_MON`, `4: GND` |
| **`J_PWR_48V`** | 48 V 탭 입력 (내장 `5.48 V` 벅) | BOT `+Y` (`0°`) | `Phoenix MKDS-1,5-2-5.08` | 나사식 2P 직결 (페룰 마감) | **`AI 0,75-8 GY`** (18–20 AWG 페룰) | `18–20 AWG` 실리콘 (`1 A` 퓨즈 보호) | `1: V48_RAW(+)`, `2: GND(-)` |
| **`J_SWD_MCU`** | `STM32G431` 플래싱 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` 10P 리본 | `28 AWG` 10심 플랫 리본 | `1: 3V3`, `2: SWDIO`, `3/5/9: GND`, `4: SWCLK`, `10: NRST` |
| **`J_BOOT0`** | DFU 부트로더 선택 점퍼 | 수직 상면 (`0°`) | `1×2 2.54 mm` 핀헤더 | **`2.54 mm` 표준 점퍼 션트** | 2핀 숏트캡 | - | `1: 3V3_DIG`, `2: BOOT0` |

### 2.5 `CrutchUI-2L` (`gait_exo_crutch_ui_2l`, 듀얼모드 스마트 목발 / 핸드헬드 리모컨 · 2개 커넥터)

> **듀얼모드 호환 & 제어 우선순위:** **① 1순위(기본): 백팩/본체 물리 버튼**(`PelvicHub-8L` `SW_PWR / SW_MODE / SW_ARM` + `J_ESTOP`)만으로 기립·보행·착석·비상정지 단독 운용 → **② 2순위(확장): 유선 핸드헬드 리모컨 또는 전완 목발 클립온 포드(`CrutchUI-2L`, `J_CRUTCH 5V`)** 선택 연결 → **③ 3순위(모니터링): BLE 6.0 앱 UI / `EtherCAT` 통합 관제실**. 일반 무전원 목발 사용 시 `J_CRUTCH`에 **IP54 방수 캡**을 씌우면 `PelvicHub`의 `470 Ω` RS-485 페일세이프 바이어스로 오픈 상태 오동작이 발생하지 않습니다.

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_UI`** | `PelvicHub-8L` RS-485 + 5 V | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 페어 실드(`1.2 m`) | `1: 5V_IN`, `2: GND`, `3: RS485_A`, `4: RS485_B` |
| **`J_SWD_MCU`** | `STM32G031` 플래싱 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` 10P 리본 | `28 AWG` 10심 플랫 리본 | `1: 3V3`, `2: SWDIO`, `3/5/9: GND`, `4: SWCLK/BOOT0`, `10: NRST` |

### 2.6 `GaitLite-4L` (`gaitlite_4l_mainboard`, 초경량 `< 2 kg` 메인보드 · 15개 커넥터)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그 / 미디어** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_USBC`** | USB-C PD 3.0 **65 W 충전** + 진단 | RIGHT `+X` (`90°`) | `GCT USB4105-xx-A` | **USB-C 수 플러그 (`E-Marker`)** | 기성품 **`USB-C PD 100W (5A)`** | 차폐형 PD 케이블 + 65 W GaN 어댑터 | `A4/B4/A9/B9: VBUS(20V)`, `A5/B5: CC1/2`, `A6/B6: D+`, `A7/B7: D-` |
| **`J_MSD`** | 환자 보행 로그 Primary 저장소 | RIGHT `+X` (`90°`) | `Hirose DM3AT-SF-PEJM5` | **산업용 `microSDHC/SDXC`** | `32–64 GB SLC/pSLC` (`-40~+85°C`) | 푸시-푸시 삽입 (TPU 플랩 보호) | `2: CS_N`, `3: MOSI`, `4: 3V3`, `5: SCK_R`, `6: GND`, `7: MISO`, `9: CD_N` |
| **`J_BAT`** | 21.6 V 6S 배터리 입력 (`24 A`) | RIGHT `+X` (`90°`) | `Phoenix MKDS-1,5-2-5.08` | 나사식 2P 직결 (페룰 마감) | **`AI 2,5-8 BU`** + `XT30U-M` 피그테일 | `14 AWG` 실리콘 (적/흑, `0.5–0.6 Nm`) | `1: VBAT_RAW(+)`, `2: GND(-)` |
| **`J_ENC_L`** | 좌 고관절 엔코더 SPI | TOP `-Y` (`180°`) | `JST SM06B-GHS-TB` | **`JST GHR-06V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 6심 실드 (`≤ 0.32 m`) | `1: 3V3`, `2: GND`, `3: SCK`, `4: MISO`, `5: MOSI`, `6: CS` |
| **`J_ENC_R`** | 우 고관절 엔코더 SPI | TOP `-Y` (`180°`) | `JST SM06B-GHS-TB` | **`JST GHR-06V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 6심 실드 (`≤ 0.32 m`) | `1: 3V3`, `2: GND`, `3: SCK`, `4: MISO`, `5: MOSI`, `6: CS` |
| **`J_STATOR_NTC`** | 좌/우 모터 권선 NTC (`103AT`) | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 4심 내열 테플론 | `1: STATOR_L_NTC`, `2: GND`, `3: STATOR_R_NTC`, `4: GND` |
| **`J_MOT_L`** | 좌 고관절 BLDC 3상 (`U/V/W`) | BOT `+Y` (`0°`) | `Phoenix MKDS-1,5-3-5.08` | 나사식 3P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `16 AWG` 3심 연질 실리콘 | `1: ML_U`, `2: ML_V`, `3: ML_W` |
| **`J_MOT_R`** | 우 고관절 BLDC 3상 (`U/V/W`) | BOT `+Y` (`0°`) | `Phoenix MKDS-1,5-3-5.08` | 나사식 3P 직결 (페룰 마감) | **`AI 1,5-8 BK`** (16 AWG 페룰) | `16 AWG` 3심 연질 실리콘 | `1: MR_U`, `2: MR_V`, `3: MR_W` |
| **`J_ESTOP`** | 하드웨어 NC 비상정지 스위치 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 4심 (`NC` 접점 직결) | `1: 3V3_DIG`, `2: STO_RAW`, `3: GND`, `4: GND` |
| **`J_CAN`** | 확장 CAN-FD 버스 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 트위스트 실드(`120 Ω`) | `1: CANH_EXT`, `2: CANL_EXT`, `3: 5V`, `4: GND` |
| **`J_BMS`** | `GaitLite-BMS-6S` I2C/NTC 연동 | BOT `+Y` (`0°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 4심 실드 (`≤ 0.15 m`) | `1: I2C_SDA`, `2: I2C_SCL`, `3: CHG_TS`, `4: GND` |
| **`J_HMI_PANEL`** | **허리팩 외장 물리 버튼 (`F_PANEL` GPIO)** | BOT `+Y` (`0°`) | `JST SM06B-GHS-TB` | **`JST GHR-06V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 6심 패널 하네스 (온보드 `USBLC6` 병렬 보호) | `1: 3V3`, `2: GND`, `3: PWR(59)`, `4: MODE(9)`, `5: UP(58)`, `6: DN(28)` |
| **`J_SWD_MCU`** | `STM32` 메인 FOC 펌웨어 | 수직 상면 (`0°`) | `2×5 1.27 mm` SMD 헤더 | **`10P 1.27 mm IDC` 소켓** | `ST-LINK V3SET` 10P 리본 | `28 AWG` 10심 플랫 리본 | `1: 3V3`, `2: SWDIO`, `3/5/9: GND`, `4: SWCLK`, `6: SWO`, `10: NRST` |
| **`J_SWD_RF`** | `nRF54L15` BLE 모듈 플래싱 | 수직 상면 (`0°`) | `Tag-Connect TC2030-IDC-NL` | **무솔더 6핀 포고 케이블** | **`TC2030-IDC-NL`** | 전용 포고 케이블 | `1: 3V3_RF`, `2: RF_SWDIO`, `3: RF_NRST`, `4: RF_SWCLK`, `5: GND`, `6: NC` |
| **`J_ANT`** | 2.4 GHz BLE 외장 안테나 | 수직 상면 (`0°`) | `Hirose U.FL-R-SMT-1` | **`U.FL` ↔ `RP-SMA`** 피그테일 | `1.13 mm` / `RG178` 동축 점퍼 | `50 Ω` 저손실 동축 | `1: RF_50`, `2: GND` |
| **`J_BOOT0`** | DFU 부트로더 선택 점퍼 | 수직 상면 (`0°`) | `1×2 2.54 mm` 핀헤더 | **`2.54 mm` 표준 점퍼 션트** | 2핀 숏트캡 | - | `1: 3V3_DIG`, `2: BOOT0` |

### 2.7 `GaitLite-BMS-6S-4L` (`gaitlite_bms_6s_4l`, 6S1P 97.2 Wh Smart BMS · 5개 커넥터)

| Ref | 역할 | 출구 방향 (`Rot`) | 보드측 커넥터 (MPN) | **케이블측 매칭 플러그** | **크림프 / 기성 케이블** | 권장 전선 / 규격 | 핀아웃 (`1..N`) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **`J_CELL`** | 6S1P 셀 스택 입력 | LEFT `-X` (`90°`) | `AMASS XT30PW-M` | **`AMASS XT30U-F`** (암) | 납땜 + 열수축튜브 | `14–16 AWG` 실리콘 (적/흑) | `1: CELL_POS(+)`, `2: SHUNT_P(-)` |
| **`J_PACK_OUT`** | 보호 완료 21.6 V 출력 → `J_BAT` | RIGHT `+X` (`-90°`) | `AMASS XT30PW-M` | **`AMASS XT30U-F`** (암) | `XT30U-F` → `AI 2,5-8 BU` 피그테일 | `14 AWG` 실리콘 (적/흑) | `1: VBAT_OUT(+)`, `2: GND(-)` |
| **`J_BAL_7P`** | 6S 밸런스 리드 (`B0–B6`) | TOP `-Y` (`180°`) | `JST SM07B-GHS-TB` | **`JST GHR-07V-S`** | `SSHL-002T-P0.2` / `AGHGH26K305` | `26 AWG` 7심 실리콘 | `1: B0`, `2: B1`, `3: B2`, `4: B3`, `5: B4`, `6: B5`, `7: B6` |
| **`J_NTC`** | 셀 표면 온도 NTC 2채널 (`103AT`) | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | `SSHL-002T-P0.2` / `AGHGH28K305` | `28 AWG` 4심 실리콘 | `1: TS1`, `2: GND`, `3: TS2`, `4: BAT_NTC` |
| **`J_BMS_HOST`** | `GaitLite-4L` `J_BMS` 1:1 직결 | TOP `-Y` (`180°`) | `JST SM04B-GHS-TB` | **`JST GHR-04V-S`** | **양단 동일 `GHR-04V-S` (`1:1`)** | `28 AWG` 4심 실드 (`≤ 0.15 m`) | `1: I2C_SDA`, `2: I2C_SCL`, `3: BAT_NTC`, `4: GND` |

---

## 3. 초보자 / 프로토타이핑 바로 구매 체크리스트 (크림핑 공구 없이 시작하기)

전용 JST 압착기(`WC-GH26/28`, 수십만 원대)가 없어도 아래 구성만으로 **두 로봇 모두 바로 배선·디버깅**할 수 있습니다.

- [ ] **JST-GH 하우징 키트** (`GHR-02V-S`, `GHR-04V-S`, `GHR-06V-S`, `GHR-07V-S`, `GHR-08V-S` 각 10개 이상)
- [ ] **기성품 프리크림프 리드** — **`JST AGHGH26K305`**(`26 AWG`, `305 mm`, 양단 크림프, 전원/CAN/밸런스용) & **`AGHGH28K305`**(`28 AWG`, `305 mm`, SPI/I2C/NTC용) 각 50~100가닥
  - *더 쉬운 대안:* DigiKey/Mouser/AliExpress에서 **"JST GH 1.25mm 2P/4P/6P/7P/8P double-ended silicone wire"** 완성품 구매 (단, **핀 `1↔1` 직결 vs 교차(Reverse) 방향**을 반드시 테스터기 도통 모드로 확인!)
- [ ] **부트레이스 페룰 키트 + 압착기** — `Phoenix Contact AI 1,5-8 BK` (`16 AWG`, 모터 UVW / 충전 / 제동저항) + `AI 2,5-8 BU` (`14 AWG`, 배터리 입력) + 사각 페룰 플라이어
- [ ] **고전류 피그테일** — **`AMASS XT60H-F`** (`10–12 AWG`, `EXO-12DOF`용) ×3+, **`AMASS XT30U-F`** (`14–16 AWG`, `GaitLite-W1`용) ×2+
- [ ] **통신 · 충전 · 저장장치**
  - `CAT6A S/FTP` 이중차폐 패치 케이블 (EtherCAT `J_ETH1`)
  - **`USB-C to USB-C PD 100 W (5 A E-Marker)`** 데이터 겸용 케이블 + `65 W GaN PD` 어댑터 (`GaitLite-4L`)
  - 산업용 **`microSDHC/SDXC` `32–64 GB` SLC/pSLC** 카드 ×2 (운영온도 `-40~+85°C`)
  - `U.FL to RP-SMA` `50 Ω` 피그테일 (`1.13 mm` / `RG178`) + `2.4 GHz` 다이폴 안테나
- [ ] **펌웨어 플래싱 키트** — `ST-LINK V3SET`(또는 `J-Link EDU/BASE`) + `10P 1.27 mm IDC` 리본 케이블 + **`Tag-Connect TC2030-IDC-NL`** (무솔더 6핀 포고 케이블) + `2.54 mm` 점퍼 션트 5개

### 배선 시 반드시 지킬 안전 주의사항 (사고 예방)

1. **BMS 밸런스 커넥터(`J_BAL_A/B`, `J_BAL_7P`)는 `B0(GND)`부터 최상위 셀까지 순서대로 배선하고, 결합 전 멀티미터로 인접 핀 간 전압(`3.2–3.3 V LiFePO4` / `3.6–4.2 V Li-ion`)을 반드시 확인하세요.** 역배선 시 BMS IC(`BQ76952`/`BQ76942`)가 즉시 소손됩니다.
2. **JST-GH 커넥터를 뽑을 때는 절대 전선을 잡아당기지 말고 상단 잠금 래치(Thumb Latch)를 눌러 수직으로 분리하세요.**
3. **CAN-FD (`J_CAN_L/R`, `J_BUS_IN/OUT`, `J_BUS`)와 RS-485 (`J_CRUTCH`, `J_UI`)는 반드시 트위스트 페어(`120 Ω` 특성 임피던스)를 사용하세요.** 일반 평행 전선은 `5 Mbps` CAN-FD 파형 링잉 및 모터 EMI 오동작의 주원인입니다.
4. **Phoenix 나사 단자대(`MKDS-1,5`)에는 납땜한 연선을 그대로 넣지 마세요.** 납이 크리프(creep) 변형으로 풀려 발열·화재가 발생할 수 있으므로 반드시 **페룰 압착 후 `0.5–0.6 Nm`**로 조이세요.
5. **신호 검증 참고:** 본 문서와 생성된 PCB 설계는 교육·연구·프로토타이핑 목적이며, 실제 임상/인체 착용 전에는 공인 시험소의 **IEC 60601-1 / IEC 60601-1-2 EMC / IEC 80601-2-78** (또는 **ISO 13482**) 적합성 평가가 필요합니다.
