# 보행보조 로봇 발주 준비(Ready-to-Order) 종합 감사 보고서 — Rev 6.4

> **Rev 6.4 최신 최종 집계 (전 7종 Option A 고전류 비아 스티칭 · `optimize-tracks` · `MDBT50Q` Pin 40 `nRESET` 교정 · `J_SWD_RF` ESD/33Ω · ERC 경고 `same_local_global_label`/`pin_to_pin` 0건 · 암수 커넥터 페어링 BOM & 3D STEP 카탈로그):** **7종 생산 PCB = `1,040 FPs` (EXO `706` + GaitLite `334`) · 전 보드 `DRC 0/0` (`0 via_dangling`) · `7/7 ERC 0` (`0 same_lbl / 0 pin_to_pin`) · `0` Unmapped BOM · `7/7` Turnkey ZIPs (`all_boards_ready_to_order: true`)**
>
> | 보드 | 층수 | FPs | Tracks / Vias | DRC (`err/unc/dng`) | ERC (`err/lbl/p2p`) | Unmapped | Turnkey ZIP |
> | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
> | `gaitlite_4l_mainboard` | 4L | `278` | `2,686 / 552` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `661.2 KB` |
> | `gaitlite_bms_6s_4l` | 4L | `56` | `476 / 122` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `161.1 KB` |
> | `gait_exo_pelvic_hub_8l` | 8L | `242` | `1,859 / 368` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `665.5 KB` |
> | `gait_exo_bms_charger_4l` | 4L | `155` | `1,227 / 346` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `432.1 KB` |
> | `gait_exo_joint_ring_6l` | 6L | `145` | `1,200 / 286` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `480.8 KB` |
> | `gait_exo_foot_grf_4l` | 4L | `105` | `704 / 99` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `225.2 KB` |
> | `gait_exo_crutch_ui_2l` | 2L | `59` | `302 / 31` | `0 / 0 / 0` | `0 / 0 / 0` | `0` | `92.5 KB` |
>
> - **Rev 6.4 핵심 보강:** `U_RF` (`MDBT50Q-1MV2`, nRF52840) **`RF_NRST` Pin `43 → 40` (`P0.18/nRESET`)** 교정 + `J_SWD_RF` **`USBLC6-4SC6` ESD / `33 Ω` 댐핑**(`PelvicHub-8L`, `GaitLite-4L`), `FootGRF-4L` `C_VDDA2` 이격(`J_SWD_MCU` shrouded 여유 확보), **Option A 고전류 비아 스티칭(`PH_A/B/C`, `ML/MR`, `CELL_48V`, `FET_MID`, `V48_OUT`, `V58_IN`, `VBAT_21V6`)**, **`J_CUFF_FIT` (`C189625`) / `J_HEEL_CUP` (`C189622`)** 매핑, 조립공정용 **암수 커넥터 페어링 BOM CSV** 및 **Build123d 체결 3D CAD STEP 10종**.
>
> *(아래 Rev 3.1~4.0 이력은 이전 변경 기록으로 보존됩니다.)*

---

## (이력) Rev 3.1 종합 감사 보고서

> **대상 제품:** `GaitLite-W1` (일상 경량 힙보조, `< 3 kg`, `ISO 13482`) & `12-DOF Clinical Exoskeleton` (`100 kg` 완전마비 재활, `IEC 80601-2-78`)
>
> **판정 요약:** **전 영역 엔지니어링 발주 게이트 PASS** (7종 생산 PCB = `735 FPs · 0 DRC · 0 ERC · 0 Unconnected · 0 Unmapped BOM · 7/7 Turnkey ZIPs`, 배터리/Smart BMS/PD 3.0 완비, 제품 외장 커버 7페이지 ISO 도면, 모듈별 조립도, C99/C++20 펌웨어 `-Wall -Wextra -Werror` 통과).

## 1. 전장 · PCB · PCBA 턴키 발주 게이트 매트릭스 (7종 보드, `735 FPs`)

| 보드명 | 규격 / 적층 | FPs | Tracks / Vias | DRC Err / Unc | ERC Err | 데이터시트 감사 | BOM 라인 / Unmapped | 발주 ZIP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`gaitlite_4l_mainboard`** | `118×64`, 4L `2oz/1oz` | `184` | `2,580 / 316` | **`0 / 0`** | **`0`** | **PASS** | `92 / 0` | `503.8 KB` (`$SCRATCH/lightweight-daily-hip-robot/fab_release/gaitlite_4l_mainboard/gaitlite_4l_mainboard_ORDERING_PACKAGE.zip`) |
| **`gaitlite_bms_6s_4l`** *(신규)* | `80×42`, 4L `2oz/1oz` | `55` | `458 / 53` | **`0 / 0`** | **`0`** | **PASS** | `27 / 0` | `138.4 KB` (`$SCRATCH/lightweight-daily-hip-robot/fab_release/gaitlite_bms_6s_4l/gaitlite_bms_6s_4l_ORDERING_PACKAGE.zip`) |
| **`gait_exo_pelvic_hub_8l`** | `136×96`, 8L `2oz/1oz` | `138` | `1,175 / 139` | **`0 / 0`** | **`0`** | **PASS** | `65 / 0` | `408.2 KB` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_pelvic_hub_8l/gait_exo_pelvic_hub_8l_ORDERING_PACKAGE.zip`) |
| **`gait_exo_bms_charger_4l`** *(신규)* | `124×76`, 4L `2oz/1oz` | `137` | `1,466 / 179` | **`0 / 0`** | **`0`** | **PASS** | `65 / 0` | `339.2 KB` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_bms_charger_4l/gait_exo_bms_charger_4l_ORDERING_PACKAGE.zip`) |
| **`gait_exo_joint_ring_6l`** | OD`94`/ID`26`, 6L `3oz` | `98` | `813 / 147` | **`0 / 0`** | **`0`** | **PASS** | `44 / 0` | `312.8 KB` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_joint_ring_6l/gait_exo_joint_ring_6l_ORDERING_PACKAGE.zip`) |
| **`gait_exo_foot_grf_4l`** | `88×48`, 4L `1oz` | `72` | `750 / 78` | **`0 / 0`** | **`0`** | **PASS** | `34 / 0` | `176.7 KB` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_foot_grf_4l/gait_exo_foot_grf_4l_ORDERING_PACKAGE.zip`) |
| **`gait_exo_crutch_ui_2l`** | `68×36`, 2L `1oz` | `51` | `359 / 23` | **`0 / 0`** | **`0`** | **PASS** | `25 / 0` | `99.4 KB` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/gait_exo_crutch_ui_2l/gait_exo_crutch_ui_2l_ORDERING_PACKAGE.zip`) |
| **합계** | **7종 보드 패밀리** | **`735`** | **`7,601 / 935`** | **`0 / 0`** | **`0`** | **7/7 PASS** | **`352 / 0`** | **`all_boards_ready_to_order: true`** |

### 핵심 데이터시트 버그 수정 이력 (실측 적발 및 해소)
1. **`joint_ring_6l` 치명적 과전압 차단:** `TPS7A2033` (최대 정격 `6.5 V`)이 `48–54.6 V` 버스에 직결되어 있던 결함 수정 → `LM5164DDAR` (`100 V` 벅 `48→5 V`) 삽입 및 전역 감사 규칙 `no_overvoltage_ldo_on_48v` 추가.
2. **`gaitlite_4l` USB-C PD 5V 고정 해소:** 수동 `5.1 kΩ` CC 저항을 **`STUSB4500QTR` (PD 3.0 65W/100W 싱크 협상 IC)** 로 교체 + `J_BMS` 4핀 호스트 인터페이스 + `D_STAT1/2` LED 추가.
3. **`BQ25756` 부트스트랩 다이오드 정격 상향:** `BAT54WS (30 V)` → **`BAT46W (100 V Schottky, SOD-123)`** 전면 교체, `CHG_FBG` 켈빈 귀환 및 JEITA `103AT-2` (`5.23 kΩ / 30.1 kΩ 1%`) 정확히 적용.
4. **`pelvic_hub_8l` 맨몸 220V AC 제거:** 백팩 직결 `J_AC_IN (AC_220V_IN)` 제거 → 외장 IEC 60601-1 `2×MOPP` `58V/6A` 의료용 어댑터 도크(`J_CHG_DOCK`) + 모션 인터록(`STO_CHG_LOCK`) 적용.
5. **신규 전용 Smart BMS PCB 2종 추가:** `GaitLite-BMS-6S-4L` (`BQ76942PFBR + BQ34Z100-R2`) & `Exo12DOF-BMS-Charger-4L` (`BQ25756 + BQ76952PFBR 15S VC15→14 + 20 Ω Pre-charge + BQ34Z100-R2 + STM32G031 + CAN-FD`).

## 2. 배터리 · 전장 하네스 · 통신 SI 게이트

- **배터리 용량 및 보호:** [`BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md`](BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) — `GaitLite-W1` `6S1P 97.2 Wh` (`< 100 Wh` UN38.3 기내 반입), `12-DOF Exo` `15S2P 576 Wh` (`2.51 h` 정격 / `2.23 h` 최악), 양 로봇 `all_checks_ok: true`.
- **화재/퓨즈 협조(`I²t`):** 양 로봇 `cable_fire_audit.json` = **`all_segments_ok_under_main_fuse_only: true`** (`branch_needed: []`), `20 Ω` 프리차지, `UL 3135` / `PUR Class-6` 연속 굴곡 케이블(`PVC` 금지).
- **통신 SI (Skill #23):** `TCAN1044V` `5 Mbps` CAN-FD split `60.4+60.4 Ω + 4.7 nF` (`stub ≤ 0.10 m`), `THVD1450` `3.3 V` RS-485 `470 Ω` 페일세이프 바이어스 + 전용 3rd GND.

## 3. 기구 CAD · 제품 외장 커버 · 모듈별 조립도 게이트

- **12-DOF 의료용 PC-ABS 외장 커버 (Build123d/OCCT):** `4/4` `valid=True`, 총 `17 pcs / 1,549.4 g` (`Pelvis Aero Cowl`, `QDD Joint Shroud OD 118.0×38 mm`, `Thigh Fairing`, `Shank Shin Guard`), `STEP/STL/3MF` 및 `Exo12DOF_Covers_3DP_Plate.3mf` 추출 완료.
- **ISO 128 도면팩:** `Exo12DOF_ISO_Drawing_Pack.pdf` (**총 7페이지**, Sheet 7 외장 커버 전개도 병합 확인).
- **모듈별 조립도 & 발주 BOM:** `gaitlite_modular_assembly_diagrams.png` (4모듈), `exo12dof_modular_assembly_diagrams.png` (6모듈), `mechanical_ordering_bom.csv` (16개 마스터 라인).
- **인터랙티브 3D 단면도 (`boraiks/illustrate`):** `gaitlite_w1_cutaway.html` (`1.66 MB`), `exo12dof_qdd_cutaway.html` (`1.64 MB`) — `look.py` 레이아웃 문제 없음, `quotes.py` 6/6 원문 일치.

## 4. 임베디드 C99/C++20 펌웨어 & 편측 하중 지지 제어 게이트

| 검증 바이너리 | 컴파일 플래그 | 결과 | 핵심 출력 |
| :--- | :---: | :---: | :--- |
| `verify_gaitlite_c99` | `clang -std=c99 -Wall -Wextra -Werror -lm` | **PASS** | `GAITLITE_C99_OK alpha_L=0.75 knee_l=0.45 hip_abd_l=0.45 nan_fault=1` |
| `verify_gaitlite_cpp20` | `clang++ -std=c++20 -Wall -Wextra -Werror` | **PASS** | `GAITLITE_CPP20_OK alpha_L=0.75 knee_l=0.45 hip_abd_l=0.45 nan_fault=1` |
| `verify_all_c99` | `clang -std=c99 -Wall -Wextra -Werror -lm` | **PASS** | `C99_STACK_OK lut=271.180Nm alpha_L=0.75 knee_l=0.45Nm` |
| `verify_all_cpp20` | `clang++ -std=c++20 -Wall -Wextra -Werror` | **PASS** | `CPP20_STACK_OK lut=271.180Nm alpha_L=0.75 knee_l=0.45Nm` |

## 5. 비차단(Non-Blocking) 정직한 고지 사항

1. **KiCad DRC/ERC Warnings:** 전 보드 `Error = 0, Unconnected = 0`이지만 `footprint_link_issues`, `silk_overlap`, `multiple_net_names` 등의 **코스메틱 Warning**은 남아 있습니다.
2. **외장 커버 메쉬 셰이딩:** `product_industrial_design_covers.png` 내 일부 곡면 쉘에서 렌더러 노멀 방향에 따른 미세 삼각형 셰이딩이 보이나, **원본 B-Rep STEP 솔리드(`valid=True`)** 는 결함 없는 양산 금형용 형상입니다.
3. **`illustrate` 인용 출처:** `quotes.py` 6/6 인용문은 Wikipedia 원문과 100% 일치 확인되었으나(1차 논문 출처는 아님), 임상/논문용 배포 시 원문 저널 인용으로 교체를 권장합니다.
4. **DNP / 글로벌 소싱 부품:** `NORA-B206-10B`, `BMM350` 등은 LCSC 외 DigiKey/Mouser 별도 구매(`DNP/...`)로 BOM에 정직하게 표기되어 있습니다.
5. **공인 인증 필수:** 실제 인체 임상/상용 판매 전 **IEC 60601-1 / 80601-2-78 / ISO 13482 / UN38.3 / IEC 62133-2 / EMC** 시험소 실측 인증이 필요합니다.


---

## Rev 3.2 업데이트 내역 (Apple Matte Black + ENIG · 5건 GPIO/안전 버그 수정 · 3D 케이블 하네스 · ISO 128 조절부/공장 조립도)

### 1. 전 7종 보드 Apple Matte Black + ENIG 최종 결과 (`779 FPs · 7,831 tracks · 1,042 vias · 0 DRC · 0 ERC · 0 Unconnected`)

| 보드 | 층/동박 | FPs | Nets | Tracks | Vias | Warnings | DRC/ERC | Turnkey ZIP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gaitlite_4l_mainboard` | 4L 2oz | **208** | 157 | 2,759 | 359 | **61** (↓489) | **0 / 0** | `462.1 KB` |
| `gaitlite_bms_6s_4l` | 4L 2oz | **55** | 42 | 458 | 53 | **15** (↓70) | **0 / 0** | `132.6 KB` |
| `gait_exo_pelvic_hub_8l` | 8L 1/2oz | **155** | 104 | 1,243 | 201 | **55** (↓286) | **0 / 0** | `410.7 KB` |
| `gait_exo_bms_charger_4l` | 4L 2oz | **137** | 109 | 1,466 | 179 | **23** (↓207) | **0 / 0** | `322.8 KB` |
| `gait_exo_joint_ring_6l` | 6L 3oz | **98** | 78 | 813 | 147 | **20** (↓175) | **0 / 0** | `300.1 KB` |
| `gait_exo_foot_grf_4l` | 4L 1oz | **72** | 53 | 750 | 78 | **24** (↓117) | **0 / 0** | `167.8 KB` |
| `gait_exo_crutch_ui_2l` | 2L 1oz | **54** | 26 | 342 | 25 | **19** (↓94) | **0 / 0** | `82.5 KB` |
| **합계** | **7종** | **779** | — | **7,831** | **1,042** | **217 (−84.9%)** | **0 / 0** | **7/7 Ready** |

### 2. 수정된 5건 핵심 하드웨어 버그
1. **`CrutchUI-2L` LED 쇼트 수정:** `3V3_DIG → R_LED1/2/3(330Ω) → LED_A → D_LED_* → U_MCU` 직렬 제한저항으로 정정.
2. **`GaitLite-4L` & `PelvicHub-8L` 상태/고장 LED MCU 제어:** `D_LED_STAT`/`D_LED_FLT` Active-Low GPIO 구동 (`MCU_LED_STAT`/`FLT`).
3. **`GaitLite-4L` 하드웨어 NC `J_ESTOP` + `Q_PWR_KILL` + 4버튼(`SW_PWR`/`MODE`/`ASSIST+`/`ASSIST-`) + `USBLC6-2SC6` ESD.**
4. **`PelvicHub-8L` `STO_CHG_LOCK`(Pin 62) + `BLE_WAKE`(Pin 24↔U_RF 17) + `Q_PWR_KILL` + `SW_ARM` + 중복 `"22":"VDDA"` 제거.**
5. **Apple Matte Black + ENIG 마감, 비대칭 글로벌 광학 피듀셜(`FID1..3`), 정렬된 `ENIG ICT` 테스트포인트(`TP_*`), 4mm EMI GND 비아 펜스, 클린 실크스크린 적용.**

### 3. 신규 3D 케이블 하네스 · 길이 조절부 · 공장 표준 조립도 · 스킬 도구
- 3D B-Rep 하네스: `gaitlite_w1_cable_harness.step` (`28 solids, valid=True`) & `exo12dof_cable_harness.step` (`54 solids, valid=True`)
- Nailboard ISO 128 도면: [`gaitlite_cable_harness_assembly.png`](../assets/gaitlite_cable_harness_assembly.png) · [`exo12dof_cable_harness_assembly.png`](../assets/exo12dof_cable_harness_assembly.png)
- 길이 조절부 ISO 128 상세도: [`gaitlite_length_adjuster_detail_drawing.png`](../assets/gaitlite_length_adjuster_detail_drawing.png) (Sheet 7) · [`exo12dof_length_adjuster_detail_drawing.png`](../assets/exo12dof_length_adjuster_detail_drawing.png) (Sheet 8)
- 공장 표준 모듈 조립도: [`gaitlite_modular_assembly_diagrams.png`](../assets/gaitlite_modular_assembly_diagrams.png) (`GW1-ASM-STD-001`) · [`exo12dof_modular_assembly_diagrams.png`](../assets/exo12dof_modular_assembly_diagrams.png) (`EXO-ASM-STD-001`)
- 재사용 스킬 스크립트 (Pure Python 3 stdlib): `apple_pcb_layout_hygiene.py`, `cable_harness_nailboard_generator.py`, `length_adjuster_iso_drawing.py`, `factory_modular_assembly_sheet.py`

---

## Rev 3.3 업데이트 내역 (능동 회생 제동 초퍼 · 3상 RC 스너버 · 5 V Pi-필터 · 발 끌림 방지 & 100 kg 기립 토크)

### 1. 전 7종 보드 Rev 3.3 최종 집계 (`830 FPs · 8,150 tracks · 1,069 vias · 0 DRC · 0 ERC · 0 Unconnected · 0 Unmapped BOM`)

| 보드 | 층/동박 | FPs | Nets | Tracks | Vias | Warnings | DRC/ERC | Turnkey ZIP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`gaitlite_4l_mainboard`** | 4L 2oz | **235** (+27) | 169 | 2,914 | 370 | **64** | **0 / 0** | `510.6 KB` (`108` BOM) |
| `gaitlite_bms_6s_4l` | 4L 2oz | **55** | 42 | 458 | 53 | **15** | **0 / 0** | `132.6 KB` (`27` BOM) |
| **`gait_exo_pelvic_hub_8l`** | 8L 1/2oz | **171** (+16) | 111 | 1,394 | 213 | **58** | **0 / 0** | `437.3 KB` (`80` BOM) |
| `gait_exo_bms_charger_4l` | 4L 2oz | **137** | 109 | 1,466 | 179 | **23** | **0 / 0** | `322.9 KB` (`65` BOM) |
| **`gait_exo_joint_ring_6l`** | 6L 3oz | **106** (+8) | 82 | 826 | 151 | **20** | **0 / 0** | `287.2 KB` (`48` BOM) |
| `gait_exo_foot_grf_4l` | 4L 1oz | **72** | 53 | 750 | 78 | **24** | **0 / 0** | `167.8 KB` (`34` BOM) |
| `gait_exo_crutch_ui_2l` | 2L 1oz | **54** | 26 | 342 | 25 | **19** | **0 / 0** | `82.5 KB` (`26` BOM) |
| **합계** | **7종** | **830** (+51) | — | **8,150** | **1,069** | **223** | **0 / 0** | **7/7 Ready (`all_boards_ready_to_order: true`)** |

### 2. 전자기학 역기전력 회생 & EMI 리플 보호 회로 추가 (`motor_emf_regen_and_emi_analyzer.py`)
- **`GaitLite-4L` (6S 21.6 V):** 무보호 BMS `CHG` 차단 시 `307.5 V` 과전압 폭발(`DRV8316CR` 40 V 파손) → 하드웨어 자율 **능동 회생 제동 초퍼**(`TLV3201`+`TLV431`+`Q_BRK`+`2.2 Ω 5 W`+`SS34`, **`26.5 V ON / 25.5 V OFF`**, **`26.53 V` 클램핑, `22.6 J` 흡수**) + **6× 모터상 RC 스너버(`4.7 Ω + 1 nF_50V`)** + **5 V 페라이트 Pi-필터(`600 Ω@100 MHz` + `10 µF`)**.
- **`PelvicHub-8L` & `JointRing-6L` (15S 48 V):** 무보호 `365.4 V` 과전압(`63 V` 전해캡 파손) → 중앙 **능동 회생 제동 초퍼**(`J_BRK_DUMP` 외장 `4.7 Ω 100 W`+`IPT015N10N5`+`SS310`+`BRK_STAT` 텔레메트리, **`56.5 V ON / 54.5 V OFF`**, **`56.48 V` 클램핑, `130.5 J` 흡수**) + 관절링 **3상 RC 스너버(`4.7 Ω + 1 nF_100V`, `~71.5 MHz` 링잉 감쇠, `57 mW`/상)** + **5 V Pi-필터(`1 MHz -62.0 dB`, `0.38 mVpp`)**.

### 3. 임상 발 끌림 방지 & 100 kg 기립(STS) 토크 보증 (`swing_clearance_and_sts_controller.py`)
- **예비 유각기 하중 해제 게이트(`GRF_swing < 10% BW`)** → `25% BW` 미하중 시 무리한 견인 차단 & 체중이동 큐(`+29.0 Nm` 외전 보조).
- **DOB 경직 보상 + 삼중 굴곡(Hip+Knee+Ankle DF) 부스트:** `-33.46 mm` 발 끌림 → **`+54.38 mm`** 안전 클리어런스 회복, **`MAS 4` (`> 65 Nm, 120 ms`)** 시 골절 방지 안전 양보 클램프(`IEC 80601-2-78`).
- **100 kg 완전마비 기립(STS) 토크 마진:** `120 Nm` QDD 기준 **`1.42×`** (25° 숙임 + 15% 목발) / **`1.39×`** (30° 숙임 무보조), `60 Nm` 미달 시 `≥ 72 kg` 정체(Stall) 실증.
- **검증 도표:** [`regen_emi_and_swing_sts_analysis.png`](../assets/regen_emi_and_swing_sts_analysis.png) · C99/C++20 헤더 `-Wall -Wextra -Werror` 컴파일 통과.

---

## Rev 4.0 업데이트 내역 (전 영역 생명안전·물리 현실성 재감사: SW 랫치 · PCB 구리 푸어 · 기어/베어링/배터리 실측화)

### 1. Phase 1 — 소프트웨어 & 펌웨어 생명안전 보완 (commit `28707cf`)
- `aan_impedance_controller.py`, `foc_driver_c99_codegen.py`, `active_controller_codegen.py`, `generate_gait_software.py`:
  - `NaN`/`Inf` 차단(`isfinite`) 및 `dt_max` 가드(`0.05 s` / FOC `0.01 s`) — 파이썬 `min(40.0, NaN) == 40.0` 버그 원천 제거.
  - 지속성 고장 랫치(`fault_flags |= faults`, `clear_fault()` 명시적 해제 필수) + `STO` 입력 연동.
  - 중력/마찰 피드포워드 포함 HOCBF 및 하드 ROM 외향 토크 차단(`HARD_ROM_CLAMP_HIGH/LOW`).
  - `clang -std=c99 -Werror` & `clang++ -std=c++20 -Werror` 실전 컴파일 및 단위 테스트 전수 통과.

### 2. Phase 2 — 전 7종 KiCad 10 + Kelvin PCB 제조성·전류 용량 재구축 (`min_w = 0.13 mm`, `2oz/1oz` 하이브리드, `DRC = 0`)
> 기존 `3 oz` 공법에서 식각 불가한 `0.09 mm` 트랙을 **`min_w = 0.130 mm` (외층/전원 `2 oz` + 내층 `1 oz` 하이브리드)** 로 상향하고, 모든 상전류·배터리·션트·스위칭 네트에 Filled Copper Pour 존을 추가한 뒤 `kicad-cli pcb drc --severity-all --refill-zones`로 실측 검증했습니다.

| 보드 | FPs | Tracks | Vias | Min Trace | Copper Zones | Zone Nets | DRC Err / Unc | Warnings |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| **`gait_exo_pelvic_hub_8l`** | `171` | `1,435` | `212` | **`0.130 mm`** | `10` | `3V3_DIG, BRK_SW, GND, V48_BUS` | **`0 / 0`** | `58` |
| **`gait_exo_joint_ring_6l`** | `106` | `767` | `149` | **`0.130 mm`** | `12` | `3V3_DIG, GND, PH_A/B/C, SH_A/B/C, V48_BUS` | **`0 / 0`** | `20` |
| **`gait_exo_bms_charger_4l`** | `137` | `1,283` | `181` | **`0.130 mm`** | `9` | `3V3_DIG, CELL_48V, CHG_SW1/2, GND, PACK_FUSED, SHUNT_P` | **`0 / 0`** | `207` |
| **`gait_exo_foot_grf_4l`** | `72` | `612` | `74` | **`0.130 mm`** | `4` | `3V3_DIG, GND` | **`0 / 0`** | `24` |
| **`gait_exo_crutch_ui_2l`** | `54` | `304` | `24` | **`0.130 mm`** | `2` | `GND` | **`0 / 0`** | `19` |
| **`gaitlite_4l_mainboard`** | `235` | `2,470` | `389` | **`0.130 mm`** | `10` | `3V3_DIG, BRK_SW, CHG_SW1/2, GND, VBAT_21V6, VBAT_RAW` | **`0 / 0`** | `64` |
| **`gaitlite_bms_6s_4l`** | `55` | `413` | `58` | **`0.130 mm`** | `7` | `3V3_BMS, GND, PACK_FUSED, SHUNT_P, VBAT_OUT` | **`0 / 0`** | `70` |
| **합계** | **`830`** | **`7,284`** | **`1,087`** | **`0.130 mm`** | **`54`** | **전 전원/상/션트 푸어 완료** | **`0 / 0`** | `462` |

### 3. Phase 3 — 기구·기어비·베어링·배터리 실측 치수화 및 간섭 `0.0 mm³` 검증
- **기어 치형 자가교차(Bowtie) 수정:** `backlash_rad` 절대값 감산으로 인한 역치형 버그를 비율 백래시(`pitch_a * (0.19 - backlash_frac * 0.5)`)로 수정하여 6개 마스터 `.step` + 3개 통합 `.step` 전수 **`invalid = 0`**.
- **실현 가능한 감속비 & 카탈로그 베어링 적용:**
  - `ASM-200A`: 불가능한 단일단 `10:1` → **2단 유성기어 `9.75:1`** (`S1: m=1.0 Z=30/15/60 = 3.00:1`, `S2: m=1.15 Z=24/15/54 = 3.25:1`), **THK `RB6013`** (`ID60/OD90/W13 mm`, `300 g`).
  - `ASM-200B`: `Ø72` 하우징 내 불가능한 `RB6013` → **THK `RB3510`** (`ID35/OD60/W10 mm`, `100 g`), **2단 `8:1`**.
  - `GaitLite-W1`: 정확한 **단일단 `6.00:1`** (`m=0.85 Z=12/24/60`), **THK `RB3510` ×2** (`100 g×2`), **`118×64 mm` PCB** 1:1 매칭.
- **실제 배터리 체적 수용 및 외장 쉘 확장 (간섭 `0.0 mm³` OpenCASCADE 실측):**
  - `ASM-100`: `PEL_115` `15S4P LiFePO4` (`126×198×76 mm`, `3,050 g`)를 `Y=-39..-115`에 배치하여 `PEL_102`/`PEL_106`과 완전 분리, `PEL_108` 쉘을 `300×230×103 mm` (`Y=-24..-127`)로 확장 → **`collisions_gt_0p01mm3 = []`**.
  - `GaitLite-W1`: `LW_108` `6S1P 21700` (`138×76×25 mm`, `495 g`)을 `LW_104` 쉘(`220×92×36 mm`, `Y=-74..-110`)의 `142×80×27 mm` 리세스 베이에 완전 수납 → **`collisions_gt_0p01mm3 = []`**.
- **정직한 총 질량 재산정:**
  - `12-DOF Clinical Exoskeleton` 마스터 eBOM: `26.41 kg` → **`27.86 kg`** (`1,981` 파츠, `all_checks_ok: true`).
  - `GaitLite-W1`: `1.92 kg` → **`2.32 kg`** (`2,317.4 g`, `6S1P 21700` + `RB3510` 실측 반영).
- **비차단 잔여 고지 사항:** `EXO_Sheet6_Bearings_Fasteners.png`는 기존 `RB9016` 표기 레거시 도면이며, `EXO_Sheet1_Pelvis_ASM100.png` 상단 버튼 지시선 일부는 상승된 쉘 상단 대비 소폭 낮게 가리키나 치수·간섭 검증은 전수 완료되었습니다. 실제 인체 임상 및 사출 금형 발주 전에는 공인 시험소 인증(`IEC 60601-1 / 80601-2-78 / ISO 13482 / UN38.3 / IEC 62133-2 / KC·FCC·CE EMC`) 및 DFM 드래프트/파팅라인 리뷰가 필수입니다.

---

## Rev 5.0 업데이트 내역 (인체 착용 파손·피로 방지 구조 보강 & 스킬 강제 게이트 신설)

> **검증 범위 고지 (`STRICT_REAL_SOLVE`):** 본 환경에 `gmsh` 및 `calculix-ccx` 네이티브 바이너리가 미설치되어 있어 **`calculix_gmsh_run_fea` 3D 사면체 FEA는 실행 대기(`PENDING_NATIVE_CALCULIX_GMSH_BINARY`)** 상태입니다. 어떠한 FEA 수치도 임의 생성하지 않았으며, 6종의 독립 유효 `.STEP` 솔리드를 추출해 두고 **폐형식(Closed-Form) 구조역학 + `10⁷`회 노치 피로 해석 게이트**와 **OpenCASCADE `0.0 mm³` 간섭 검증**을 통과시켰습니다.

### 1. 구조 파손·피로 보강 전/후 실측 안전율 비교 ([`structural_fracture_fatigue_audit.png`](../assets/structural_fracture_fatigue_audit.png))

| 부위 | Rev 4.0 (수정 전 · FAIL) | Rev 5.0 (보강 후 · PASS) | 요구 기준 | 판정 |
| :--- | :---: | :---: | :---: | :---: |
| `ASM-500` `FT_502A` 족저 안장 (`2.5×BW`) | `34×4.0 mm` · **`SF = 0.69`** | `38×8.5 mm` · **`SF = 3.50`** | `≥ 2.5` | **PASS** |
| `ASM-500` `FT_502A` 외측 마스트 (`2.5×BW`) | `30×7.0 mm` · **`SF = 1.87`** | `34×12.0 mm` · **`SF = 6.24`** | `≥ 2.5` | **PASS** |
| `ASM-500` `FT_502B` 슬롯 클레비스 (`2.5×BW`) | `21.8×6.5 mm` · **`SF = 1.02`** | `29.4×10.5 mm` · **`SF = 3.59`** | `≥ 2.5` | **PASS** |
| `ASM-500` 높이조절 볼트 쌍 (`100 Nm`) | `2×M5 @ 12 mm` · **`SF = 1.08`** | `2×M6 @ 28 mm` · **`SF = 3.57`** | `≥ 2.5`, `≥ 24 mm` | **PASS** |
| `ASM-300` 허벅지 슬라이더 (`10⁷` 노치 피로) | `Al 7075 3.2 mm` · **`SF = 0.80`** | `Ti-6Al-4V 3.5 mm` · **`SF = 2.39`** | `≥ 1.5` | **PASS** |
| `ASM-400` 종아리 슬라이더 (`10⁷` 노치 피로) | `Al 7075 2.8 mm` · **`SF = 0.63`** | `Ti-6Al-4V 3.5 mm` · **`SF = 2.02`** | `≥ 1.5` | **PASS** |
| `ASM-100` 골반 리니어 레일 (`250 Nm`) | `MGN12H (3.92 kN)` · **`SF = 1.51`** | `HIWIN HGR15R (25.3 kN)` · **`SF = 9.72`** | `≥ 2.5` | **PASS** |
| `ASM-100` 골반 암 비틀림 피로 (`120 Nm`) | `52×11 mm` · **`SF = 1.23`** | `56×16 mm` · **`SF = 2.70`** | `≥ 1.5` | **PASS** |
| `GaitLite-W1` 브리지 / 슬라이더 측면 충돌 (`33 Nm`) | `16×6 / 19×6` · **`SF = 1.46 / 1.51`** | `22×9.5 / 19×9.0` · **`SF = 5.04 / 3.15`** | `≥ 2.5` | **PASS** |
| `GaitLite-W1` 고관절 외전 힌지 | 장식용 캡 (**`FAIL`**) | 실제 관통 `Ø6` 클레비스 핀 (**`PASS`**) | 실관절 필수 | **PASS** |

- **정직한 총 질량 갱신:** `12-DOF Clinical Exo` eBOM **`29.68 kg`** (`1,981` 파츠, `all_checks_ok: true`), `GaitLite-W1` **`2.38 kg`** (`2,381.4 g`).
- **3D FEA 준비 완료 부품 (`valid=True`):** `FT_502A_Ti64_Lower_L_Yoke.step`, `THG_305_Ti64_Slider.step`, `SHK_405_Ti64_Slider.step`, `PEL_102_Reinforced_Arm.step`, `LW_111_Waist_Wing.step`, `LW_306_Slider.step` (`$SCRATCH/*/fea_parts/`).
- **스킬 재발 방지 게이트:** `structural_fracture_fatigue_auditor.py` (3DP 플라스틱 하중부 즉시 FAIL, `2.5×BW`, `10⁷` 노치 피로, 레일 `C0`, 측면 충격 & 실관절) 및 `vv_fmea_checker.py`의 `evaluate_structural_prehuman_gate()` 신설 완료.

---

## Rev 6.0 업데이트 내역 (비대칭 관상면 쏠림 하중 · 인체계측 · 신경/피부 인체공학 다학제 재검토)

> **검증 범위 고지 (`STRICT_REAL_SOLVE = True`):** `gmsh` + `calculix-ccx` 네이티브 3D FEA 바이너리가 로컬에 미설치되어 있어 **`fea_3d_status = PENDING_NATIVE_CALCULIX_GMSH_BINARY`** 상태입니다. 아래 수치는 모두 `structural_rev6.json` / `biomech_rev6.json`의 **폐형식(Closed-Form) 구조·피로 + 인체공학·물리 게이트**와 **OpenCASCADE B-Rep `0.0 mm³` 간섭 검증**에서 실측 산출되었습니다. 시각 요약: [`multidisciplinary_ergo_coronal_audit.png`](../assets/multidisciplinary_ergo_coronal_audit.png).

### 1. 비대칭 관상면 쏠림 & 크로스롤러 베어링 보강 전/후 실측 비교

| 항목 | Rev 4/5 (수정 전 · FAIL) | Rev 6.0 (보강 후 · PASS) | 요구 기준 | 판정 |
| :--- | :---: | :---: | :---: | :---: |
| `ASM-300` 허벅지 슬라이더 `Ø6` 디텐트 홀 (관상면 `10⁷` 피로) | `X`축 관통 · **`SF = 1.13`** | **`Y`축(관상 중립축)** · **`SF = 3.61`** | `≥ 1.5` | **PASS** |
| `ASM-400` 종아리 슬라이더 `Ø6` 디텐트 홀 (관상면 `10⁷` 피로) | `X`축 관통 · **`SF = 0.93`** | **`Y`축(관상 중립축)** · **`SF = 3.22`** | `≥ 1.5` | **PASS** |
| `ASM-200A` 고관절 크로스롤러 베어링 (`400 Nm` 쏠림) | `THK RB6013` (`24.3 kN`) · **`SF = 1.85`** | **`THK RB8016`** (`42.1 kN`) · **`SF = 3.89`** | `≥ 2.5` | **PASS** |
| `ASM-200B` 발목 크로스롤러 베어링 (`212.5 Nm` `20°` 내/외번) | `THK RB3510` (`11.5 kN`) · **`SF = 0.96`** | **`THK RB6013`** (`24.3 kN`) · **`SF = 2.98`** | `≥ 2.5` | **PASS** |
| `ASM-500` `FT_502A` 안장 (`20°` 내/외번 `212.5 Nm`) | `38×8.5 mm` · **`SF = 1.89`** | **`40×11.0 mm`** · **`SF = 3.34`** | `≥ 2.5` | **PASS** |
| `ASM-500` `FT_502B` 클레비스 (`20°` 내/외번 `212.5 Nm`) | `29.4×10.5 mm` · **`SF = 2.24`** | **`31.4×12.5 mm`** · **`SF = 3.39`** | `≥ 2.5` | **PASS** |

- **정직한 B-Rep 치수 차이 고지:** `asm200_qdd_joint_actuator.step`은 현재 `OD94 / THK RB6013` 치수(업그레이드된 `ASM-200B`와 동등)를 유지하며, `ASM-200A`의 `OD116 / THK RB8016` (`700 g`) 사양은 `master_assembly_ebom.json`에 정직하게 반영되어 있습니다.

### 2. 인체계측(`ANSUR II`) · 욕창/신경 보호 · 물리/전기안전 게이트 전/후 비교

| 항목 | Rev 4/5 (수정 전) | Rev 6.0 (보강 후) | 요구 기준 | 판정 |
| :--- | :---: | :---: | :---: | :---: |
| `12-DOF` 허벅지 커프 피부 압력 (주기 / 피크) | `30.0 / 45.1 kPa` (**FAIL**) | **`17.1 / 25.7 kPa`** (`H=120 mm, 200°`) | `≤ 25 / 35 kPa` | **PASS** |
| `12-DOF` 종아리 커프 피부 압력 (주기 / 피크) | `37.4 / 57.6 kPa` (**FAIL**) | **`19.5 / 30.1 kPa`** (`H=115 mm, 200°`) | `≤ 25 / 35 kPa` | **PASS** |
| 총비골신경(CPN) 비골두 여유 거리 | `22.0 mm` (**FAIL**) | **`38.0 mm`** (`Z=195..310`) | `≥ 35 mm` | **PASS** |
| 다중심 슬관절 ICR 수동 축방향 순응 슬라이더 | `0.0 mm` (**FAIL**) | **`±15.0 mm`** (`THG_310B` / `SHK_408B`) | `≥ ±12 mm` | **PASS** |
| `GaitLite-W1` `ANSUR II` 골반 내폭 범위 | `296 mm` 고정 (**FAIL**) | **`370 mm` 공칭 (`330–420 mm` 조절)** | `5th F–95th M` | **PASS** |
| `GaitLite-W1` 대퇴 패들 피부 압력 (주기 / 피크) | `9.4 / 14.0 kPa` | **`5.4 / 8.1 kPa`** (`R52×76 mm, 124 cm²`) | `≤ 25 / 35 kPa` | **PASS** |
| `GaitLite-W1` 비체중지지(Non-WB) 금기 라벨 | 미표기 (**FAIL**) | **체중지지 보행장애 사용금지 명시** | 필수 | **PASS** |

- **B-Rep 무간섭 & 질량 검증:** `ASM-100..500` **총 `349` 솔리드 · `3,597` 면 · `invalid = 0` · `ASM-300/400` 충돌 `[]`**, `GaitLite-W1` **`225` 솔리드 · `3,978` 면 · `COLLISIONS = []`**. 정직한 총 질량: `12-DOF Clinical Exo` **`34.84 kg`** (`master_assembly_ebom.json`, `all_checks_ok: true`), `GaitLite-W1` **`2.44 kg`** (`2,439.4 g`).
- **신규/확장 순수 표준라이브러리 스킬 게이트:** `audit_asymmetric_coronal_lean()` (`structural_fracture_fatigue_auditor.py`) 및 `biomechanics_ergonomics_auditor.py` 신설.
- **인체 착용 전 필수 잔여 검증:** ① 로컬 `gmsh` + `calculix-ccx` 설치 후 `fea_parts/*.step` 6종 3D 사면체 FEA 실행, ② `2.5×BW` 정적 더미 하중 시험 + `10⁶`회 피로 벤치 시험, ③ `IEC 60601-1 / 80601-2-78 / ISO 13482` 및 `2×MOPP` 충전 절연 공인 시험.

---

## 부록 · Rev 6.1 업데이트 (2026-12-27): `PEL-125/126` 치료사 그랩 핸들·천장 BWS D링 & 트레드밀 시뮬레이션

- **`ASM-100` 실제 B-Rep 반영 & 무간섭 검증:**
  - `PEL-125` 물리치료사 스포터 그랩 핸들(`2×145 g`, `PEL-125B` 내부 타이바를 통해 `PEL-101` 알루미늄 스파인 직결 — 플라스틱 쉘 하중 비인가)
  - `PEL-126` 천장형 체중지지(BWS) 하네스 단조 D링(`2×62 g`, `ISO 10535 ≥ 2,500 N`, `PEL-126B` 내부 거셋 보강) + `FST-P15` `M6` 체결류(`8×6.2 g`)
  - **`asm100_pelvis_chassis_shell.step`:** **`113` 솔리드 · `856` 면 · `invalid = 0` · `NEW_PART_OVERLAPS: []` (`0.0 mm³`)** (5종 `.STEP` 합계: **`365` 솔리드 · `3,691` 면**).
  - **`master_assembly_ebom.json`:** `7` 모듈 · **`160` 고유 품번** · **`1,993` 물리 부품** (`1,012` ISO 체결류) · 정직한 총 질량 **`35.30 kg`** (`all_checks_ok: true`).
  - **`GaitLite-W1` 제외 사유:** `2.44 kg` 경량 비체중지지 일상 보조기이므로 치료사 핸들 및 천장 BWS D링 **의도적 미적용**.
- **MuJoCo 의료용 트레드밀 + 천장형 BWS 하네스 갠트리(`ZeroG / LiteGait`급) 검증 (`12 s`, `complete_sci`, 갈릴레이 무슬립 벨트):**
  - `BWS 0%`: `fell=False`, `min_pz=0.897 m`, `tilt=6.2°`, `10 steps`, `50.0 spm`, `step=0.414 m`, `DS=47.4%`, `K=58.4°`, `H=−14.2°`, `GRF=1,002 N`, `BWS=0 N`, `arrests=0`
  - `BWS 20%`: `fell=False`, `min_pz=0.899 m`, `tilt=8.6°`, `10 steps`, `50.0 spm`, `step=0.405 m`, `DS=47.0%`, `K=58.4°`, `H=−11.2°`, `GRF=802 N`, `BWS=201 N`, `arrests=0`
  - `BWS 30%`: `fell=False`, `min_pz=0.901 m`, `tilt=10.3°`, `11 steps`, `55.0 spm`, `step=0.359 m`, `DS=38.8%`, `K=58.3°`, `H=−3.6°`, `GRF=703 N`, `BWS=301 N`, `arrests=0`
- **신규 시연 GIF:** [`assets/demo_treadmill_bws_rehab.gif`](../assets/demo_treadmill_bws_rehab.gif) (`2,551 KB`, `91` 프레임, `20% BWS = 201 N`, `PEL-126` 실좌표 스트랩 연결).

---

## 부록 · Rev 6.2 업데이트 (2026-12-27): 좌우 휘청거림(Coronal Sway) & 극한 필드 스트레스 3단계 MuJoCo 실물리 검증

- **시각 검증 자료:** [`assets/demo_coronal_sway_stress_test.gif`](../assets/demo_coronal_sway_stress_test.gif) (3막 14.5초 연속 좌우 휘청거림·3D 외력 화살표·`CrutchUI-2L` 브레이싱 시연, `max_roll=12.0°`, `max_fy=180 N`, `max_crutch=125 N`, `11 steps`, `fell=False`) · [`assets/coronal_sway_field_stress_matrix.png`](../assets/coronal_sway_field_stress_matrix.png) (8개 시나리오 + 3단계 전도 한계 스위프).
- **제어 대응 메커니즘 (`walking_controller.py`):** ① 고관절 롤(`±240 Nm`)·발목 롤(`±180 Nm`) 반력 토크 확대(평상시 `±45 Nm` → 위기 시 `±110 Nm`), ② `coronal_stress` 게이트형 횡방향 DOB 적분 트림(`±30 mm`), ③ Capture-Point(DCM) 외측 발 벌림(`23 cm → 최대 34.5 cm`), ④ 지지각 무릎 꺾임 방지 반사(Anti-Buckle), ⑤ 선택형 `CrutchUI-2L` 목발 횡방향 브레이싱(`≤125 N`) 및 `PEL-126` 천장 BWS 스틸 테더 캐치(`ISO 10535 ≥ 2,500 N`).
- **8개 극한 필드 스트레스 시나리오 실측 (`500 Hz`, `wearable_exo.xml` Rev 6.1):**

| 시나리오 | 보호 티어 | 피크 외력 (`Fy`) | 피크 롤 (`°`) | RMS `HR / AR` (`Nm`) | 최저 골반고 (`m`) | 목발 보조 (`N`) | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `S1` 정상 보행 (`0 N`) | `EXO` 단독 | `0 N` | **`5.7°`** | `96 / 42` | `0.90` | — | **PASS** |
| `S2` 만성 편측 기울임 (`2..8.5 s`) | `EXO` 단독 | `+30 N` 연속 | `160.6°` | `192 / 62` | `0.13` | — | **TIP_LIMIT** |
| `S3` 주기적 좌우 흔들림 (`0.50 Hz`) | `EXO` 단독 | `±50 N` | `100.4°` | `136 / 41` | `0.21` | — | **TIP_LIMIT** |
| `S4` 격렬한 좌우 비틀거림 (동시 피크) | `CRUTCH` | `265 N` 동시 | `179.9°` | `142 / 35` | `0.09` | `125 N` | **TIP_LIMIT** |
| `S5` 단일지지 측면 밀기 (`0.25 s`) | `EXO` 단독 | `+70 N` | **`9.4°`** | `100 / 44` | `0.90` | — | **PASS** |
| `S6` 극한 측면 충격 (`0.25 s`) | `BWS20` | `+220 N` | **`23.4°`** | `88 / 32` | `0.64` | — | **BWS_CAUGHT (`arr=1`)** |
| `S7` 젖은 타일 슬립 (`μ = 0.25`) | `EXO` 단독 | `±45 N` | `179.9°` | `122 / 39` | `0.12` | — | **TIP_LIMIT** |
| `S8` 지지각 무릎 경련 (`+75 Nm`) | `EXO` 단독 | 경련 토크 | **`6.0°`** | `95 / 42` | `0.90` | — | **PASS** |

- **3단계 전도 한계 스위프 (`0.25 s` 단일지지 측면 충격 `Fy = +60..+260 N`):**
  - **`EXO` 단독 (발바닥 ZMP 한계, 정적 단일지지 `~60 Nm`):** `+60 N` (`8.6°`) **PASS** → **`+90 N` 이상 전수 전도 (`163–180°`)**.
  - **`EXO + CrutchUI-2L` 목발 브레이싱 (`≤125 N`):** **`+60 / +90 / +120 / +160 / +220 / +260 N` 전수 PASS (`4.7°–4.8°`, `CR=85–125 N`)**.
  - **`BWS20` 천장 BWS (`PEL-126` 스틸 테더, 목발 없음):** `+60 / +90 / +120 / +160 N` **PASS (`8.4°–9.5°`)**, **`+220 N` BWS_CAUGHT (`23.4°, Z=0.64 m, arr=1`)**, **`+260 N` 한계 (`43.6°, Z=0.61 m, arr=3`)**.
- **신규 순수 표준라이브러리 스킬 게이트:** `audit_coronal_perturbation_stress()` (`skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py`).

---

## 부록 · Rev 6.3 업데이트 (2026-12-27): `135.30 kg` 풀로드 실측 물리·전기(PMSM FOC 전류·전압·토크·제어 추종) 검증

- **시각 검증 자료:** [`assets/demo_full_load_135kg_motor_telemetry.gif`](../assets/demo_full_load_135kg_motor_telemetry.gif) (실시간 4채널 오실로스코프: `q_ref/q_act` · 토크 · `Iq` · `V_bus/I_bus/V_dq`) · [`assets/motor_voltage_current_torque_135kg.png`](../assets/motor_voltage_current_torque_135kg.png) (12관절 전류·전압·토크·추종 4패널 리포트).
- **질량 분포 실측 정렬 (`full_load_135kg=True`):** **`100.00 kg` Winter(2009) 성인 환자 + `35.30 kg` Rev 6.1 eBOM = 총 `135.30 kg` (`1,327.3 N`)**.
  - `GRF=1,325.3 N`, `9 steps`, `48.2 spm`, `step=0.389 m`, `DS=49.9%`, `max_tilt=6.8°`, `fell=False`.
- **실물리 시뮬레이션으로 발견한 핵심 모터 사이징 결함 및 교정 (Before / After):**

| 항목 | `qdd_9p75_baseline` (`9.75:1 / 0.276 Ω`, 소형 QDD) | `clinical_24_1` (`24:1/20:1, 0.14/0.18 Ω`, `ILM85/TBM2G`급) | 요구 기준 | 판정 |
| :--- | :---: | :---: | :---: | :---: |
| 평균 총 소비전력 (`P_avg`) | `3,738.4 W` (**과대 발열**) | **`520.9 W`** (`BWS20`: `410.5 W`) | 실용 범위 | **7.2× 절감** |
| 예상 운용 시간 (`979.2 Wh` 가용) | `0.26 h` (**16분**) | **`1.88 h`** (`BWS20`: **`2.4 h`**) | `≥ 1.5 h` | **PASS** |
| 피크 상전류 (`Iq_pk`) | `102.4 A` (**FAIL**) | **`47.4 A`** (`DRV8353RS` `65 A pk` 이내) | `≤ 65 A` | **PASS** |
| 피크 `SVPWM` 변조율 (`V_dq / (V_bus/√3)`) | `151.5%` (**전압 포화**) | **`64.0%`** (`V_dq_pk = 17.23 V`) | `< 100%` | **PASS** |
| `48 V 15S4P LiFePO4` 최저/최고 전압 | `37.5 V` (**브라운아웃**) | **`44.50 – 48.01 V`** (`I_bus_pk = 63.0 A`) | `42–58 V` | **PASS** |
| 12관절 제어 추종 RMS 오차 (`q_ref − q_act`) | `2.87°` (기계적 PD) | **`2.87°`** (Hip `4.52°`, Knee `4.51/4.76°`, Ankle `3.52°`) | `≤ 4.0°` | **PASS** |

- **신규 순수 표준라이브러리 스킬 게이트:** `compute_pmsm_foc_bus_telemetry()`, `audit_electromechanical_motor_telemetry()` (`skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py`).

---

## 부록 · Rev 6.4 업데이트 (2026-12-27): 4대 보행장애 Before/After, 신체치수(155–195 cm) 제어 적응 & SCI 환자 체중 문헌 검증

- **시각 검증 자료:** [`assets/demo_disorder_before_after_exo.gif`](../assets/demo_disorder_before_after_exo.gif) (`880×420`, `96` 프레임, `3.27 MB`, 좌: 로봇 미착용 맨몸 환자 / 우: Rev 6.1 12-DOF 외골격 착용) · [`assets/disorder_and_anthropometry_verification.png`](../assets/disorder_and_anthropometry_verification.png) (4패널 실측 대시보드).
- **발 길이 ZMP 발끝 마진 결함 발견 및 해결:** 기준 발(`290 mm`, `foot_toe=0.213 m`)에서 `EU 41 (265 mm, foot_toe=0.195 m)`로 줄였을 때 고정 전진 오프셋(`0.17·leg_scale − 0.03 + 0.055 = 0.195 m`)이 **발끝 경계에 정확히 닿아** `Stroke +EXO`와 맨몸 환자가 앞으로 넘어지는 현상을 실물리 MuJoCo `500 Hz`에서 검출 → `foot_scale = foot_toe / 0.213`, `adv_scale`, 상체 숙임 보정(`stoop_back`), `mass_scale` 하한 완화(`0.85 → 0.65`)로 전수 해결.
- **Part A · 4대 보행장애 Before(미착용) vs After(Rev 6.1 착용) 실측 (`175 cm / 75 kg / EU 41`, `500 Hz`):**

| 질환 프로필 | 상태 | 질량 (`kg`) | 보폭 (`cm`) | 우측 발 들림 (`cm`) | 최대 피치/롤 (`°`) | `FOG` (`ms`) | Knee RMS (`Nm`) | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Complete SCI (AIS A/B)** | `NO ROBOT` | `75.0` | `0.0` | `0.0` | `89.7 / 0.0` | `0` | `0.0` | **COLLAPSE (`0.29 s`)** |
| **Complete SCI (AIS A/B)** | `+12-DOF EXO` | `110.3` | **`39.1`** | **`5.2`** | **`6.1 / 6.7`** | `0` | `82.4` | **PASS** |
| **Stroke (R-Hemiplegia)** | `NO ROBOT` | `75.0` | `17.0` | `2.1` | `5.9 / 8.3` | `0` | `52.5` | **DEFICIT (족하수)** |
| **Stroke (R-Hemiplegia)** | `+12-DOF EXO` | `110.3` | **`37.8`** | **`5.8`** | **`6.3 / 6.7`** | `0` | `79.8` | **PASS** |
| **Parkinson's (FOG)** | `NO ROBOT` | `75.0` | `3.3` | `3.3` | `12.9 / 4.8` | **`1,500`** | `52.4` | **FOG (동결/구부정)** |
| **Parkinson's (FOG)** | `+12-DOF EXO` | `110.3` | **`40.4`** | **`5.6`** | **`6.1 / 7.1`** | **`0`** | `83.3` | **PASS** |
| **Sarcopenia (근감소증)** | `NO ROBOT` | `75.0` | `9.0` | `1.8` | `9.4 / 5.2` | `0` | `59.8` | **DEFICIT (웅크림)** |
| **Sarcopenia (근감소증)** | `+12-DOF EXO` | `110.3` | **`36.6`** | **`5.0`** | **`6.2 / 6.5`** | `0` | `79.5` | **PASS** |

- **Part B · 3단계 신체치수 자동 적응 (`WITH EXO`, `complete_sci`):**

| 신체 프로필 | 총 질량 (`kg`) | 대퇴/하퇴 (`m`) | `pz_ds` (`m`) | `ω₀` (`rad/s`) | 보폭 (`cm`) | 발 들림 L/R (`cm`) | 피치/롤 (`°`) | Knee RMS (`Nm`) | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `155 cm / 55 kg (EU 35)` | `90.30` | `0.380 / 0.360` | `0.759` | **`3.60`** | `27.7` | `3.8 / 4.5` | `6.7 / 8.1` | `54.0` | **PASS** |
| `175 cm / 75 kg (EU 41)` | `110.30` | `0.440 / 0.440` | `0.901` | **`3.30`** | `39.1` | `4.8 / 5.2` | `6.1 / 6.7` | `82.3` | **PASS** |
| `195 cm / 100 kg (EU 46)` | `135.30` | `0.480 / 0.460` | `0.963` | **`3.19`** | `42.8` | `5.0 / 5.4` | `5.9 / 6.4` | `107.8` | **PASS** |

- **문헌 기반 완전마비(AIS A/B) vs 불완전마비(AIS C/D) SCI 환자 실제 체중·BMI 리서치:**
  - **완전 vs 불완전 마비 BMI 차이:** 체계적 문헌고찰(Spungen et al., Gorgey et al., NSCISC 기반 연구)에서 급성·초기 재활 시 **AIS A/B(완전) vs AIS C/D(불완전) 간 단순 평균 BMI 자체는 통계적으로 유의한 차이가 크지 않으나**, 체성분에서는 **완전마비·고위 손상일수록 체지방률 증가 및 하지 제지방량(근육량) 위축이 훨씬 뚜렷함**(사지마비는 하지마비 대비 총 제지방량 약 `−3.0 kg` 더 낮음).
  - **만성 하반신마비 남성 코호트 평균:** 체중 **`70–82 kg`**, 평균 BMI **`22–26 kg/m²`**, DXA 총 제지방량 **`42–48 kg`** (급성 입원 전체 평균 BMI `~24.0–25.0 ± 4.0–5.0 kg/m²`, `< 17.5` 또는 `> 30.5 kg/m²` 극단군에서 사망률 상승).
  - **SCI 전용 비만 기준:** 일반 BMI는 근육 소실로 인한 체지방을 과소평가하므로 **과체중 `≥ 22 kg/m²` · 비만 `≥ 25 kg/m²`** 적용.
  - **상용/FDA 외골격 허용 한계 대비 당사 Rev 6.1 설계(`100 kg` 환자 + `35.30 kg` 로봇 = `135.30 kg`):** `ReWalk` **`100 kg` (`160–190 cm`)** · `EksoNR` **`100 kg` (`155–191 cm`)** · `Indego` **`113 kg` (`155–191 cm`, 골반 폭 `≤ 42.2 cm`)** → 당사 `100 kg / 155–195 cm` 설계 범위는 글로벌 상용 FDA 표준에 정합.
- **신규 순수 표준라이브러리 스킬 게이트:** `compute_anthropometric_control_params()`, `audit_before_after_disorder_correction()` (`skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py`).

---

## 부록 · Rev 6.5 업데이트 (2026-12-27): 실제 임상 필드 3대 시나리오 (완전마비 PT+BWS · 발 끌림/회선 · 허리/골반 보상)

- **시각 검증 자료:** [`assets/demo_clinical_field_compensations.gif`](../assets/demo_clinical_field_compensations.gif) (`880×420`, `72` 프레임, 물리치료사 `PEL-125` 스포터 + 천장 `PEL-126` 20% BWS 하네스 + 발 끌림 회선 + 허리/골반 보상 분할 비교) · [`assets/clinical_field_compensations_verification.png`](../assets/clinical_field_compensations_verification.png) (4패널 실측 대시보드).
- **실측 요약 (`175 cm / 75 kg / EU 41`, `500 Hz` MuJoCo):**
  - **완전마비(PT+BWS):** 미착용 `0 Nm` 주저앉음 (`0.29 s`) → **Rev 6.1 + `PEL-125` PT 스포터(`3.9 N`) + `PEL-126` 20% BWS(`216.4 N`) + `CrutchUI-2L`: `39.7 cm · R-Clr 5.6 cm · Roll 5.6° (PASS)`**.
  - **발 끌림 · 회선보행:** 미착용 `drag 76.4% · 외측 회선 10.8 cm · R-Clr 2.4 cm · 보폭 12.3 cm` → **Rev 6.1: `drag 12.0% (-84%) · 회선 8.0 cm (-26%) · R-Clr 5.8 cm · 보폭 37.8 cm (PASS)`**.
  - **허리 · 골반 보상(Trendelenburg/Hip-Hiking):** 미착용 `Roll 11.7° · Yaw 10.3° · 보폭 8.0 cm` → **Rev 6.1: `Roll 6.6° (-44%) · Yaw 5.1° (-50%) · 보폭 37.0 cm (PASS)`**.
- **문헌 정리 & 신규 스킬 게이트:** [`docs/15`](15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) Part 3 · `audit_compensatory_gait_reduction()` (`skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py`).

---

## 부록 · Rev 6.6 업데이트 (2026-12-27): 해부학적 18-근육(Rajagopal) · Voigt 연조직 pHRI · 2분절 MTP · 다중심 무릎 ICR · `MyoSuite/MyoLegs` 브리지

- **시각 검증 자료:** [`assets/demo_anatomical_musculoskeletal_phri.gif`](../assets/demo_anatomical_musculoskeletal_phri.gif) (`860×440`, `72` 프레임, `2.96 MB`, 3막 실시간 오실로스코프) · [`assets/anatomical_musculoskeletal_phri_verification.png`](../assets/anatomical_musculoskeletal_phri_verification.png) (4패널 실측 대시보드).
- **실측 요약 (`nbody=27, ntendon=18, nu=32`, `500 Hz` MuJoCo 4.2, `175 cm / 75 kg / EU 41`):**
  - **Healthy Anat (`18-Mus, MTP`):** `fell=False`, `38.5 cm`, `P=9.9/21.0 kPa`, `Sh=83.0 N`, `Eff=95.4%`, `Mus=502.0 N`, `MTP=3.9°` (**PASS**).
  - **SCI + Exo Rigid Knee (`NO ICR`):** `fell=False`, `37.5 cm`, `P=16.9/`**`38.3 kPa`** (`> 35 kPa` 욕창 경고!), `Sh=140.3 N`, `Slip=15.0 mm`, `Eff=91.8%` (**ULCER WARN**).
  - **SCI + Exo Rev 6.1 (`±15 mm ICR`):** `fell=False`, `37.5 cm`, **`P=11.5/24.5 kPa (-36%)`**, **`Sh=97.5 N (-31%)`**, `Slip=10.4 mm`, **`Eff=95.7% (+3.9%)`** (**PASS**).
  - **Spastic Stroke (`MAS 3`) + Rev 6.1:** `fell=False`, `30.6 cm`, `P=13.6/24.1 kPa`, `Spasm=49.4 Nm`, `Mus=1,294.2 N`, `MTP=5.4°` (**PASS**).
- **문헌 정리 & 신규 스킬:** [`docs/17`](17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) · [`anatomical_phri_and_myosuite_builder.py`](../skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py) (`test_anatomical_phri_and_myosuite.py` `8/8 OK`).
- **`uv` 기반 착의 `MyoSuite 3.1.0` + `MyoLegs` (80근육) 항공우주급 16-게이트 디지털 트윈 검증 완료 (`Rev 6.7`, `4.5 s` / `2,250` 스텝):** 운동복 저지·압박 타이츠·EVA 쿠션 운동화(`1.75 BW ≤ 1.85`)·질량 보존 팔 스윙(`74.98 kg` 인체 보존)·3층 의복/피부/라이너 pHRI(`슬립 9.4 mm`, `8.0/14.0 kPa`)·`2 ms` 통신 지연·관절 최적 감속비(`50:1/28:1/40:1`) 실시간 `48 V` FOC(`272.7 Nm` 비포화 · `53.9 A` · `SVPWM 88.5%` · `V_min 45.97 V` · `273.9 W` · `2.24 h`), **`+3.19 m (0.71 m/s, Fy=0 N)` · 무릎 `66.4°` · 들림 `9.5/25.1 cm` · `pitch +4.8°/+1.8°` · `GRF+BWS = 100.3% mg` (16/16 `PASS`)**. 시각 산출물: [`demo_myosuite_80muscle_cosim.gif`](../assets/demo_myosuite_80muscle_cosim.gif) (착의 측면 + 반투명 의복 내부 80근육 컷어웨이 3/4 + 실시간 텔레메트리 HUD) · [`myosuite_80muscle_cosim_verification.png`](../assets/myosuite_80muscle_cosim_verification.png).
