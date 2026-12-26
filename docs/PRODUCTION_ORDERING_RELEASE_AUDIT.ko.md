# 보행보조 로봇 발주 준비(Ready-to-Order) 종합 감사 보고서 — Rev 3.1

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
