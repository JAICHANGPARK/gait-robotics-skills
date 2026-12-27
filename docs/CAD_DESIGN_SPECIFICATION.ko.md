# 웨어러블 보행재활 외골격 상세 CAD 설계서 (v2.0)

> 대상 시스템: **12-DOF 임상 보행재활 외골격 (환자 신장 `155–195 cm` · 체중 `45–100 kg` · 신발 `EU 35–46` 대응)**  
> 검증 커널: **OpenCASCADE 7.9.3 (`build123d 0.12.0`) B-Rep `.STEP` 5종 · 총 `365` 솔리드 · `3,691` 면 · 유효하지 않은 솔리드 `0`개 · 배터리/보강부/인체공학/손잡이·D링 간섭 `0.0 mm³` (`5/5 valid=True`)**  
> 연계 BOM: `master_assembly_ebom.json` (`$SCRATCH/heavy-sci-100kg-robot/hardware/master_assembly_cad/master_assembly_ebom.json`) (`7` 모듈, `160` 고유 품번, **`1,993` 물리 부품**, **`1,012` ISO 체결류**, 총 질량 **`35.30 kg`**)  
> 도면 플레이트: [`hardware_frame_drawings_and_bom.png`](../assets/hardware_frame_drawings_and_bom.png) | 매크로 조립/조절 GIF: [`demo_leg_joint_adjuster_detail.gif`](../assets/demo_leg_joint_adjuster_detail.gif)  
> ISO 128 HLR 도면 팩 (**8장** `.PDF`/`.SVG`/`.PNG`, Sheet 7 외장 커버 전개도 + Sheet 8 길이조절부 포함): `Exo12DOF_ISO_Drawing_Pack.pdf` (`$SCRATCH/heavy-sci-100kg-robot/hardware/drawings/Exo12DOF_ISO_Drawing_Pack.pdf`) · [`Sheet 1 골반`](../assets/exo12dof_iso_sheet1_pelvis.png) · [`Sheet 2 QDD`](../assets/exo12dof_iso_qdd_drawing.png) · [`Sheet 3 허벅지/종아리`](../assets/exo12dof_iso_sheet3_legs.png) · [`Sheet 4 AFO/GRF`](../assets/exo12dof_iso_sheet4_afo.png) · [`Sheet 5 모터/브레이크/기어`](../assets/exo12dof_iso_sheet5_motor_gears.png) · [`Sheet 6 베어링/체결류 (레거시)`](../assets/exo12dof_iso_sheet6_bearings_fasteners.png) · [`Sheet 7 외장 커버`](../assets/exo12dof_cover_exploded_drawing.png)  
> 5종 PCB 실전 KiCad 10.0.9 + Kelvin v0.2.6 검증 (**Rev 4.0, `min_w=0.13 mm`, hybrid `2oz/1oz` + 구리 푸어**): `PCBA_ORDERING_MANIFEST.json` (`$SCRATCH/heavy-sci-100kg-robot/hardware/fab_release/PCBA_ORDERING_MANIFEST.json`) (**`PelvicHub-8L` · `BMS-Charger-4L` · `JointRing-6L` · `FootGRF-4L` · `CrutchUI-2L` 전수 `0 DRC Err · 0 Unconnected`**)  
> 의료용 PC-ABS 외장 커버 & 발주 BOM: [`product_industrial_design_covers.png`](../assets/product_industrial_design_covers.png) (`17 pcs · 1,549.4 g · 4/4 valid=True`) · [`exo12dof_modular_assembly_diagrams.png`](../assets/exo12dof_modular_assembly_diagrams.png) · `mechanical_ordering_bom.csv` (`$SCRATCH/heavy-sci-100kg-robot/hardware/mechanical_ordering_bom.csv`) · [`exo12dof_qdd_cutaway.html`](../docs/illustrate/exo12dof_qdd_cutaway.html)

---

## 1. 기준 좌표계 · 인체계측 커버리지 · B-Rep `.STEP` 검증 요약

### 1.1 전역 기준 좌표계 (ISO 8551 / ISB 준용)
- **`+X`**: 환자 우측(Lateral Right), 골반 중앙면 `X = 0`
- **`+Y`**: 환자 전방(Anterior / 보행 진행 방향), 요추 지지면이 `+Y`, 백팩 커버가 `-Y`
- **`+Z`**: 상방(Superior / 중력 반대 방향), 지면 `Z = 0`
- **해부학적 정렬 축**: 고관절(Hip) · 슬관절(Knee) · 족관절(Ankle) 굴곡/신전(Pitch) 회전축은 환자 관절 중심과 `±2.5 mm` 이내로 일치시켜 기생 전단력(Parasitic Shear Force)을 최소화합니다.

### 1.2 OpenCASCADE B-Rep `.STEP` 5대 모듈 무간섭 검증 결과
| 모듈 ID | B-Rep `.STEP` 파일 | 솔리드 수 | 면 수 | 유효성 (`valid`) | 간섭 검증 범위 | 충돌 쌍 | 체적 (mm³) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ASM-100`** | `asm100_pelvis_chassis_shell.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/asm100_pelvis_chassis_shell.step`) | **124** | 900+ | `True` | `HGR15R` + `16 mm` 암 + **`PEL-102B` `95 mm` 전방 C-아치** + `15S4P` + **`PEL-125/126`** | **0** | `3.2 MB` |
| **`ASM-200A`** | `asm200_qdd_joint_actuator.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/asm200_qdd_joint_actuator.step`) | **108** | 1,892 | `True` | 2단 `9.75:1` / **`THK RB8016` (eBOM; STEP은 `OD94/RB6013`)** | **0** | `6,943.8 KB` |
| **`ASM-300`** | `asm300_thigh_telescoping_module.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/asm300_thigh_telescoping_module.step`) | **46** | 289 | `True` | **`Ti-6Al-4V` `3.5 mm`, Y축 홀, `120 mm` 커프, `±15 mm` ICR** | **0** | `2,010+ KB` |
| **`ASM-400`** | `asm400_shank_telescoping_module.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/asm400_shank_telescoping_module.step`) | **48** | 305 | `True` | **`Ti-6Al-4V` `3.5 mm`, Y축 홀, `115 mm` 커프, `±15 mm` ICR** | **0** | `2,200+ KB` |
| **`ASM-500`** | `asm500_afo_shoe_adjuster_module.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/asm500_afo_shoe_adjuster_module.step`) | **50** | 349 | `True` | **Rev 6.0 (`11.0/12.5 mm`, `2×M6 @ 28`, 데크 `16.8 mm`)** | **0** | `2,330.1+ KB` |
| **합계** | **5종 실제 다부품 `.STEP` 어셈블리** | **365** | **3,691** | **5/5 True** | **유효하지 않은 솔리드 `0`** | **0** | **5/5 검증 완료** |

> 참고 (`PEL-125 / PEL-126` 임상 안전·치료사 보조 하드웨어, Rev 6.1): **중량 임상 외골격(`12-DOF Clinical Exo`, `35.30 kg`)**의 `ASM-100`에는 ① 플라스틱 외장 쉘이 아닌 **내부 `PEL-101` 알루미늄 스파인에 직접 타이바(`PEL-125B`)로 직결되는 물리치료사 스포터 그랩 핸들(`PEL-125`, `2×145 g`)**, ② **천장형 체중지지(BWS) 하네스 및 낙상방지 갠트리용 단조 D링(`PEL-126`, `2×62 g`, `ISO 10535 ≥ 2,500 N`, 내부 거셋 `PEL-126B` 보강)**, ③ `M6` 체결류(`FST-P15`, `8×6.2 g`)가 반영되어 `NEW_PART_OVERLAPS: []` (`0.0 mm³`)로 검증되었습니다. 반면 **경량 일상 보행보조기(`GaitLite-W1`, `2.44 kg`, 비체중지지)**는 목적상 치료사 그랩 핸들과 천장형 BWS D링을 **의도적으로 미적용**합니다.

> 참고: `ASM-200A`(고관절/슬관절)는 Rev 6.0 eBOM에서 **`THK RB8016` (`ID80/OD110/W16`, `C0 = 42.1 kN`, `700 g`, `OD116` 하우징, `400 Nm SF = 3.89`)**로 상향되었고, `ASM-200B`(발목/고관절 요 콤팩트 QDD)는 **`THK RB6013` (`ID60/OD90/W13`, `C0 = 24.3 kN`, `300 g`, `OD96` 하우징, `212.5 Nm SF = 2.98`)**로 상향되었습니다(기존 `asm200_qdd_joint_actuator.step`은 `OD94/RB6013` 치수를 유지하여 현 `ASM-200B`와 동등하며, `OD116/RB8016` `ASM-200A`는 eBOM에 정직하게 반영). `GaitLite-W1` 통합 모델(`gaitlite_w1_complete.step`)은 **`225` 유효 솔리드 · `3,978` 면 · `invalid=0`** (`ANSUR II` 내폭 **`370 mm` (`330–420 mm` 조절)**, `R52×76 mm` 인체공학 패들, `6.00:1` 단일 유성기어, `22×9.5 mm` 브리지, `19×9.0 mm` 슬라이더, 실제 관통 `Ø6` 외전 힌지, `118×64 mm` PCB, `138×76×25 mm` `6S1P 21700` 배터리 내장, `RB3510`, 실측 기반 총 질량 **`2.44 kg`**)입니다.

---

## 2. 4대 부위별 길이 · 폭 · 높이 조절 기구 상세설계

모든 조절 기구는 **① 1차 하중 지지용 정밀 인덱싱 핀/래크(기계적 포지티브 락)** + **② 2차 유격·진동 제거용 분할 클램프 칼라/캠 레버(마찰 락)**의 **이중 잠금(Dual-Lock)** 원칙으로 설계하여, 보행 중 백래시/딸깍거림(rattle)과 핀 이탈 위험을 동시에 차단합니다.

### 2.0 6-자유도 피팅 범위 및 구조 안전율 총괄표 (`100 kg` 환자 · `1.45×` 동적 계수 기준)
| 조절 부위 | 모듈 | 조절 범위 (mm) | 스트로크 | 인덱스 피치 | 최소 겹침 길이 | 잠금 방식 | 전단/좌굴 안전율 | 내부 배선 여유 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| **골반 폭 (L/R 대칭)** | `ASM-100` | `310 – 430` | `120 mm` (±60) | **`5 mm`** (황동 래크) | `75 mm` | **`HIWIN HGR15R / HGW15CC`** 듀얼 레일 + 분할 칼라 | `Rail SF = 9.72×` / `Arm Fat ≥ 2.7×` | `140 mm` |
| **허벅지 길이 (Hip–Knee)** | `ASM-300` | `360 – 480` | `120 mm` | **`10 mm`** (12단) | **`95 mm`** | `Ø6` `17-4PH` 핀 + 티얼 분할 칼라 + 캠 | `Pin SF ≥ 15×` / `Buckling ≥ 3×` | `140 mm` |
| **종아리 길이 (Knee–Ankle)** | `ASM-400` | `340 – 460` | `120 mm` | **`10 mm`** (12단) | **`90 mm`** | `Ø6` `17-4PH` 핀 + 티얼 분할 칼라 + 캠 | `Pin SF ≥ 15×` / `Buckling ≥ 3×` | `140 mm` |
| **신발/발판 길이 (EU 35–46)** | `ASM-500` | `220 – 300` | `80 mm` | **`5 mm`** (16단) | **`65 mm`** | 듀얼 `Al 7075` 가이드 레일 + `2×Ø4` 핀 + `4×M4` | `Pin SF ≥ 10×` / `Buckling ≥ 3×` | `100 mm` |
| **발목 복사뼈 높이** | `ASM-500` | `65 – 95` | `30 mm` | **`5 mm`** (세레이션) | `42 mm` | `Ti-6Al-4V` 슬롯 스터럽 + `2×M5` 톱니 클램프 | `Pin SF ≥ 10×` / `Buckling ≥ 3×` | `50 mm` |
| **발볼 폭 (Med/Lat Wing)** | `ASM-500` | `85 – 112` | `27 mm` | `4.5 mm` | `40 mm` | 양측 슬롯 윙 + `Boa®` 인스텝 다이얼 | `SF ≥ 10×` | N/A |

---

### 2.1 골반 폭 · 요추 깊이 조절 기구 (`ASM-100`)
- **기구 구조**:
  - **내부 골반 스파인(`PEL_101`)**: `CNC Al 7075-T651` (`276×152×11.4 mm`), 3개 트러스 경량화 포켓 + 4개 원형 릴리프 홀 가공.
  - **듀얼 리니어 가이드 레일(`PEL_104`, `Z = ±48 mm`)**: **`HIWIN HGR15R`** 경화강 레일 `2`열(`15×15 mm`, `L = 244 mm`, **`C0 = 25.3 kN`**), **레일당 `8× M4` 카운터보어 침두 매립 볼트** 적용(헛디딤 `250 Nm` 안전율 **`9.72×`**, 피치 풀아웃 **`20.24×`**).
  - **4× 플랜지 캐리지(`PEL_105`)**: 좌/우 각 `2`개씩 상·하 레일을 잡아 골반 굽힘 모멘트(`420 Nm` 피크)를 우력(couple)으로 분산 지지.
  - **5 mm 인덱스 래크(`PEL_107`)**: 상단 황동 래크 바(`21`개 홀, `Ø2.9 mm`, `10 mm` 표기 × 좌우 `5 mm` 대칭 증분).
  - **분할 클램프 칼라(`PEL_106`) + 오렌지 캠 레버(`PEL_107_Width_Cam_Lever`)**: 좌/우 신축 암(`PEL_102`) 외곽에 `0.2 mm` 간극으로 감싸는 클램핑 칼라; 쉘 측면 `16×136 mm` 패스스루 슬롯을 통해 백팩 하우징과 간섭 없이 `310–430 mm` 이동.
  - **전방 랩어라운드 골반 C-아치 (`PEL-102B_Forward_Hip_CArch_{L,R}`, Rev 6.2 필수 수정)**: 기존 후방 폭조절 암(`PEL-102`, `Y = -36.6 mm`) 끝에 `PEL-103` 플랜지가 직결되어 인체 고관절(대전자)보다 `~95 mm` 후방에 떠 있던 결함을 해결. `Al 7075-T651` `56×16 mm` 일리악 빔(`W_z = 8,363 mm³`, `SF_stat = 14.5× / SF_fat = 4.6× @ 290 Nm`)이 `Y = -36.5 → +116.6 mm`(요추 패드 전면 대비 **`+95.0 mm` 전방**, 백팩 외곽 대비 `18.0 mm` 이격, 내폭 `336 mm`)까지 감싸 내려와 `PEL-103` `PCD Ø68` 플랜지와 좌/우 고관절 QDD 모터를 **대전자 회전축에 동축 직결**(`FST-P16` `2×M6` 엘보 체결, `PEL-103B` `±20 mm` AP 슬라이더 유지, `124/124 valid=True`, 간섭 `0.0 mm³`).
  - **요추 깊이 조절**: 환자 접촉부 `ISO 10993` 통기성 패드(`PEL_113`)와 내부 쉘(`PEL_109`) 사이 `5 / 10 / 15 mm` 스냅 심(`±15 mm`).
- **공차 및 조립 기준**: 레일 평행도 `≤ 0.02 mm / 244 mm`, 슬라이딩 맞춤 `ISO 286 H7/g6`, `M3` 레일 체결 토크 `2.15 Nm` (`Nord-Lock X3`).
- **무공구 조절 절차**: ① 좌/우 오렌지 캠 레버 해제 → ② 황동 래크 눈금에 맞춰 양측 대칭 슬라이드(환자 장골능 폭 `+20 mm` 여유) → ③ 캠 레버 잠금 → ④ 측면 흔들림(play) `0 mm` 확인.

### 2.2 허벅지 길이 조절 기구 (`ASM-300`, `360–480 mm`)
- **비회전(Anti-Rotation) 에어로-오벌 단면**:
  - **외부 튜브(`THG_304`)**: `CFRP T700/Epoxy QI` 스타디움 단면 **`36×28 mm`, 벽두께 `3.2 mm`** (`L = 165.9 mm`), 원형 튜브와 달리 **비틀림 회전을 구조적으로 원천 차단**합니다.
  - **내부 슬라이더(`THG_305`)**: 하드 아노다이징 `Al 7075-T651` 스타디움 단면 **`29.2×21.2 mm`, 벽두께 `3.2 mm`**, `10 mm` 피치로 **`Ø6.05 mm` 관통 디텐트 홀 `10`개**(전체 조립 `12`단 스트로크 커버).
- **갈바닉 부식 완전 차단(`THG_303`)**:
  - `CFRP T700`과 `Al 7075-T651` 직접 접촉 시 전위차 `ΔE = 1.0 V (SCE)`로 인한 갈바닉 부식을 막기 위해 **상·하 접합부 모두 `0.5 mm G10/GFRP` 에폭시-글라스 절연 슬리브** 삽입.
- **이중 잠금 기구**:
  - **1차 정위치 핀(`THG_308`)**: `Ø6 mm 17-4PH H900` 스프링 퀵릴리즈 디텐트 핀(이중 전단 `τ_y ≈ 690 MPa`, `100 kg` 동적 하중 기준 `SF > 20×`).
  - **2차 마찰 클램프(`THG_307`, `THG_309`)**: 티얼 아노다이징 분할 칼라(`2× M5×18 Gr 12.9` 핀치 볼트 + `DIN 985` 나일록 + 오렌지 캠 레버).
- **내부 배선 여유(`THG_306`)**: 외부 면을 매끄럽게 감싸는 `8.0 mm` 매립 케이블 레이스웨이 커버 내부에 **최소 `140 mm`(`stroke 120 + 20 mm`) 실리콘 고굴곡 서비스 루프** 확보(최대 신장 시 커넥터 장력 `0 N`).
- **커프(`THG_310/311/312`)**: 오픈 프론트 `PA12-CF30` 쉘 + `ISO 10993` 세척 가능 TPU 라이너 + `Boa®` 래칫 다이얼.

### 2.3 종아리 길이 조절 기구 (`ASM-400`, `340–460 mm`)
- **경량 스윙 관성 최적화**: 원위부 질량(Distal Inertia)을 낮추기 위해 허벅지 대비 슬림한 스타디움 단면 적용.
  - **외부 튜브(`SHK_404`)**: `CFRP T700` **`32×25 mm`, 벽두께 `3.0 mm`**.
  - **내부 슬라이더(`SHK_405`)**: `Al 7075-T651` **`25.4×18.4 mm`, 벽두께 `2.8 mm`**, `10 mm` 피치 × **`12`개 디텐트 홀**.
- **상/하 클레비스 호환성**:
  - 상단(`SHK_401`): `PCD 52 mm` (`6× M5×16 Gr 12.9` + `2× Ø4` `ISO 2338` 다웰 핀) → `ASM-200A` 무릎 출력 플랜지 직결.
  - 하단(`SHK_402`): `PCD 42 mm` (`6× M4×12 Gr 12.9` + `2× Ø3` 다웰 핀) → `ASM-200B` 발목 액추에이터 직결.
- **절연/잠금/배선**: 허벅지와 동일한 `0.5 mm G10/GFRP` 슬리브(`SHK_403`), `Ø6 17-4PH` 핀(`SHK_407`), 티얼 분할 칼라(`SHK_406`), `140 mm` 내부 CAN-FD/48V 서비스 루프, 경골(Tibia) 정면 압박 없는 오픈 커프(`SHK_408/409`).

### 2.4 신발 · 발판 길이 / 발볼 폭 / 발목 높이 조절 기구 (`ASM-500`, **Rev 4.0 임상 신발 크래들**)
- **해부학적 비대칭 윤곽 & 동일 평면(`Z = 15.0 mm`) 무돌출 데크**:
  - 우족(Right-foot) 해부학적 스플라인 윤곽(내측 종아치 허리, 무지 연장, 제5중족골 볼 곡선)과 **ISO 10993 풀렝스 `EVA/Poron` 풋베드(`FT_508A/B`)** 적용.
  - 뒤꿈치(`FT_501A`)와 전족 슬라이더(`FT_501B`) 상면이 **동일 평면(`ΔZ = 0.0 mm`)**으로 이어지며, 모든 GRF 로드셀·레일 볼트·`FootGRF-4L` IP67 전자 포드(`FT_505`)를 **상부 데크 아래(sub-surface)**에 완전히 매립하여 감각저하(SCI) 환자의 족저 욕창 위험을 차단했습니다.
- **연속 접지 `EPDM 65A` 로커 아웃솔 (`ZERO Air Gap`)**:
  - 후족 `15°` 힐-스트라이크 베벨(`FT_507A`) + 전족 `15°` 토-오프 로커(`FT_507B`, `8.0 mm` 토 스프링)로 전족부까지 바닥에 연속 접지하여 자연스러운 보행 롤오버(Heel-Rocker → Forefoot-Rocker)를 지원합니다.
- **길이 조절 (`220–300 mm`, EU `35–46` 커버) & 센서 정렬 유지**:
  - 섀시 내부에 매립된 듀얼 `Al 7075` 가이드 레일(`FT_501C`, `0.5 mm G10/GFRP` 절연 심 `FT_503`, `5 mm × 16` 수평 인덱스 홀) + **외측면 수평 인출식 스프링 퀵핀(`FT_501D`)** + **하부 카운터싱크 `4× M4`** 체결.
  - `HEEL` 로드셀은 `FT_501A` 하부에 고정하고, **`MET1` / `MET5` / `TOE` 3개 로드셀은 `FT_501B` 전족 하부에 매립**되어 길이를 조절해도 압력 중심(CoP/GRF)이 항상 해부학적 하중점에 정렬됩니다.
- **모놀리식 `Ti-6Al-4V` 하부 안장 L-요크 & 복사뼈 오프셋 높이 조절 (`65–95 mm`)**:
  - **`FT_502A` 일체형 `Ti-6Al-4V` L-요크**: 족저 아웃솔 리세스(`Z = 1.2..5.2 mm`)에 매립되어 `4× M6`으로 관통 고정되고, 외측 거셋 마스트가 섀시 바깥(`X = +42.5..+49.5 mm`)으로 상승.
  - **`FT_502B` 텔레스코픽 클레비스**: `30 mm` 수직 장공 + `FT_502C` 티얼 세레이션 락 + **`2× M5` 체결**로 복사뼈 높이(`65–95 mm`)를 조절하고, 실제 복사뼈 여유 오프셋(`X = +64.5 mm`) 바깥에 `PCD 42 mm` (`OD 58 / ID 26 mm` 중공) 발목 출력 플랜지를 배치했습니다.
- **임상 신발 크래들 2점 구속 & 보호 구조**:
  - 아킬레스건 U자 릴리프 노치가 가공된 **`PA12` 힐 카운터(`FT_509`) + `EVA` 내피(`FT_509B`)**, `45°` 발등 **`BOA®` 인스텝 스트랩 아치(`FT_511A/D/E` + `FT_501F`)**, 전족 폭조절 윙(`85–112 mm`, `FT_501E`) 일체형 **마그네틱 버클 스트랩(`FT_511B/C`)**, 감각저하 발가락 보호용 **`TPU` 토 범퍼(`FT_510`)** 완비.

---

## 3. 모듈 간 체결 인터페이스 (`MAT-01` ~ `MAT-06`) & 토크 규격

| ID | 체결 모듈 A ↔ B | PCD (mm) | 메인 볼트 (Gr 12.9) | 위치결정 다웰 (ISO 2338) | 맞춤 공차 | 규정 토크 | 이완 방지 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `MAT-01` | `ASM-100` ↔ `ASM-200A` (고관절) | **68.0** | `6× M5` | `2× Ø4×12` | `H7/p6` | **`9.80 Nm`** | Nord-Lock X5 + Loctite 243 |
| `MAT-02` | `ASM-200A` ↔ `ASM-300` (대퇴 상부) | **52.0** | `6× M5` | `2× Ø4×10` | `H7/g6` | **`9.80 Nm`** | Nord-Lock X5 |
| `MAT-03` | `ASM-300` ↔ `ASM-200A` (슬관절) | **68.0** | `6× M4` | `2× Ø3×10` | `H7/g6` | **`4.90 Nm`** | Nord-Lock X4 |
| `MAT-04` | `ASM-200A` ↔ `ASM-400` (하퇴 상부) | **52.0** | `6× M5` | `2× Ø4×10` | `H7/g6` | **`9.80 Nm`** | Nord-Lock X5 |
| `MAT-05` | `ASM-400` ↔ `ASM-200B` (족관절) | **42.0** | `6× M4` | `2× Ø3×8` | `H7/g6` | **`4.90 Nm`** | Nord-Lock X4 |
| `MAT-06` | `ASM-200B` ↔ `ASM-500` (스터럽) | **42.0** | `6× M4` | `2× Ø3×8` | `H7/g6` | **`4.90 Nm`** | Nord-Lock X4 |

- **플라스틱 인서트 토크**: `PC/ABS` 쉘 내 황동 열삽입 인서트(`M3×5.7`, `FST-P07`/`FST-Q06`) 체결 토크는 **`0.70 Nm`**로 제한하여 보스 크랙을 방지합니다.
- **안전·규격 적용**:
  - `IEC 80601-2-78`: 12관절 전체 `24× Ti-6Al-4V` 기계적 ROM 하드스톱 핀 장착.
  - `UL 94 V-0` 난연 외장 쉘, `ISO 10993` 피부 접촉 TPU/실리콘 라이너, `IP54` EPDM O-링 압축률 **`25.6%`** (`2.15 mm` 코드 / `1.60 mm` 홈).

---

## 4. 임상 현장 환자 피팅 표준절차 (목표 소요시간 `< 90초`)

1. **사전 측정 (15초)**: 환자 장골능 폭(ASIS), 대전자–슬관절 열극, 슬관절 열극–외측 복사뼈, 족장/족폭 계측 또는 [`wearable_sizing_enclosure_cad.py`](../skills/gait-robot-design-blender/scripts/wearable_sizing_enclosure_cad.py) 실행.
2. **골반 폭 세팅 (15초)**: `ASM-100` 좌/우 캠 레버 해제 → 황동 `5 mm` 래크 눈금 대칭 설정 → 캠 잠금.
3. **신발/발목 세팅 (20초)**: `ASM-500` `FT_501D` 오렌지 핀 인출 후 `220–300 mm` 맞춤(`M4` 체결) → `FT_502` 스터럽 슬롯으로 외측 복사뼈 높이(`65–95 mm`) 일치 후 `2× M5` 체결.
4. **종아리·허벅지 길이 세팅 (25초)**: `ASM-400`/`ASM-300` 오렌지 캠 해제 → `Ø6` `17-4PH` 핀 인출 → `10 mm` 피치 맞춤 → 핀 완전 삽입 확인(`딸깍` 음) → 캠 레버 잠금.
5. **착용 및 커프 체결 (15초)**: `Boa®` 다이얼 및 인스텝 스트랩 균일 가압, 관절 회전 시 피부 말림/압박 및 유격 최종 확인 후 E-Stop 해제.


---

## Rev 3.2 길이 조절부 상세 ISO 128 도면 (Sheet 8) & 공장 표준 모듈 조립도

- **길이·폭·높이 조절부 상세도 (`EXO-ADJ-801`):** [`exo12dof_length_adjuster_detail_drawing.png`](../assets/exo12dof_length_adjuster_detail_drawing.png) — `ASM-300/400` 실제 B-Rep 해칭 단면 + 이중 잠금(`Ø6 17-4PH` 핀 + 분할 칼라 캠) + `0.5 mm G10/GFRP` 갈바닉 슬리브 + `MIN(360)/MAX(480)` 스트로크 + `140 mm` 내부 케이블 슬랙 루프 + `ASM-100` `MGN12H` 듀얼 레일 컷어웨이 + `ASM-500` AFO 3축 조절부.
- **공장 표준 모듈별 조립도 (`EXO-ASM-STD-001`):** [`exo12dof_modular_assembly_diagrams.png`](../assets/exo12dof_modular_assembly_diagrams.png) — 6개 모듈 실제 HLR 폭발도, `MAT-01`–`MAT-06` 인터페이스/토크 및 모듈별 센서 통신 커넥터 명시.
- **통합 PDF:** `Exo12DOF_ISO_Drawing_Pack.pdf` (`$SCRATCH/heavy-sci-100kg-robot/hardware/drawings/Exo12DOF_ISO_Drawing_Pack.pdf`) (**8페이지**, `3,627 KB`).
