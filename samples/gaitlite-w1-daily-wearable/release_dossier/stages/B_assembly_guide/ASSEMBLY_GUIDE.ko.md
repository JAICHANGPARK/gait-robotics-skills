# GaitLite-W1 Rev 2.0 경량 일상 보행보조 로봇 — 부품별 조립 가이드 (Work Instructions)

> **문서번호:** `WI-GLW1-ASM-001` | **개정:** `Rev 2.0` | **발행일:** `2026-12-29`  
> **적용 규격:** ISO 13485:2016 Work Instruction / IEC 80601-2-78 / ANSI/ESD S20.20  
> **목표 총질량:** `2,348 g (1.89 kg dry + 0.46 kg pack, <= 2.5 kg)` | **예상 조립 공수:** `156 min` (`2.6 h`, 9 단계)

## 1. 검증 요약 및 KPI

| 항목 | 수치 / 판정 |
| :--- | :--- |
| **Overall Validation** | **PASS ✅** |
| **BOM Unique PNs / Total Instances** | `62` PNs / `187` pcs |
| **BOM Reconciliation Coverage** | **`100.0%`** (`missing: 0`, `unknown: 0`, `qty_mismatch: 0`) |
| **Sub-Assembly DAG Acyclic** | `PASS` |
| **Galvanic Barrier Before CFRP** | `PASS` |
| **Battery-Last Ordering** | `PASS` |
| **ESD Controls on PCBA Steps** | `PASS` |
| **Torque Within ISO Limits** | `PASS` |

## 2. 필수 공구·소모품·PPE 및 작업대 준비

- **ESD 보호구:** ANSI/ESD S20.20 접지 매트(`1 MΩ`), 일일 점검 손목 스트랩(`0.75–35 MΩ`), 이오나이저 송풍기
- **기계·토크 공구:** 교정 완료 토크 드라이버/렌치 (`M2.5 / M3 / M4 / M5`), 디지털 캘리퍼스, DTI 다이얼 게이지, 베어링 압입 슬리브
- **소모품:** `Loctite 222`(저강도 보라), `Loctite 243`(중강도 블루), `Loctite 263`(고강도 레드), `Loctite 609`(베어링 리테이닝 그린), `Loctite SF 7649`(부동태 금속 프라이머), `Nord-Lock` 쐐기 와셔, `MoS2` 기어 구리스, `Dow Corning 111` 실리콘 O-링 구리스, `99% IPA`, `Dykem Cross-Check` 토크 증표 페인트
- **안전 보호구(PPE):** 보안경, 내절단 니트릴 장갑(`N52SH` 자석 협착 방지), 열압입 화상 주의 장갑

## 3. 서브어셈블리 의존관계 DAG (공정 흐름도)

```mermaid
flowchart TD
    GL_01["GL-01: 작업대 준비, BOM 키팅 및 3D프린트/사출 황동 인서트 압입"]
    GL_02["GL-02: CNC 등뼈 아치·허리 윙 조립 및 허리 벨트 고정"]
    GL_03["GL-03: GaitLite-4L 메인보드 PCBA(134×66 mm) 장착… [ESD]"]
    GL_04["GL-04: QDD 좌/우 스테이터 하우징·권선·6802ZZ 베어링·자석 로…"]
    GL_05["GL-05: 유성감속기(Z=60/24/12, 6.00:1)·THK RB351… [ESD]"]
    GL_06["GL-06: G10/GFRP 갈바닉 절연 슬리브 장착 (CFRP 체결 전 필… [G10-ISO]"]
    GL_07["GL-07: CFRP 허벅지 블레이드·길이조절 슬라이더·요크·패들/스트랩 조립"]
    GL_08["GL-08: 고굴곡 실리콘 상/엔코더 하네스 배선 및 IP54 O-링 클램셸… [ESD]"]
    GL_09["GL-09: 배터리 팩 최종 도킹(Battery-Last)·펌웨어 플래싱 및… [BATTERY-LAST]"]
    GL_01 --> GL_02
    GL_02 --> GL_03
    GL_04 --> GL_05
    GL_05 --> GL_07
    GL_06 --> GL_07
    GL_03 --> GL_08
    GL_07 --> GL_08
    GL_08 --> GL_09
```

## 4. 100% BOM 키팅 검증표

| # | Part No | Qty | Module | Description | Material / Std | Process | Check |
| :-: | :--- | :-: | :--- | :--- | :--- | :--- | :-: |
| 1 | `LW-101` | 1 | `SPINE-BELT` | Contoured Breathable Lumbar Pad | ISO 10993-5/-10 Medical TPU + Mesh | Compression Molding | ☐ |
| 2 | `LW-102` | 1 | `SPINE-BELT` | CNC Rear Spine Arch (236 mm, 4× M2.5 127×59) | Al 7075-T6 | 3-Axis CNC Milling | ☐ |
| 3 | `LW-103` | 1 | `SPINE-BELT` | GaitLite-4L Mainboard PCBA (134×66 mm) | FR-4 4L 2oz + MDBT50Q (nRF52840) + STM32G474 | SMT Reflow + Conformal Coat | ☐ |
| 4 | `LW-104` | 1 | `SPINE-BELT` | Thin-Wall Rear Clamshell (234×92×58 mm, 21 mm cav.) | UL 94 V-0 PC/ABS | SLS Proto / Injection Mold | ☐ |
| 5 | `LW-104B` | 1 | `SPINE-BELT` | IP54 Perimeter Elastomer O-Ring | EPDM 70 Shore A (Ø1.5 mm cord) | COTS Spliced O-Ring | ☐ |
| 6 | `LW-105` | 1 | `SPINE-BELT` | BLE RF-Transparent Window (MDBT50Q nRF52840) | Polycarbonate (RF-clear) | Injection Mold / Snap-in | ☐ |
| 7 | `LW-106` | 1 | `SPINE-BELT` | Cyan LED Status Light-Pipe Ring | PMMA Frosted Diffuser | CNC / Injection Mold | ☐ |
| 8 | `LW-107` | 1 | `SPINE-BELT` | 24-Flute Knurled Mode/Assist Dial | Al 6061-T6 | CNC Lathe + Indexing | ☐ |
| 9 | `LW-108` | 1 | `SPINE-BELT` | 21.6V 5.0Ah (6S1P 21700) Swap Cassette (140×80×34) | 6S1P 21700 (414g) + PC/ABS Case | Spot-Weld + PC/ABS Case | ☐ |
| 10 | `LW-108B` | 1 | `SPINE-BELT` | XT30 Pass-Through Grommet Harness | AMASS XT30U-F + 14 AWG Silicone | COTS Harness | ☐ |
| 11 | `LW-108C` | 1 | `SPINE-BELT` | GaitLite-BMS-6S-4L PCB (80×42 mm) | FR-4 4L 2oz + BQ76942 + BQ34Z100 | SMT Reflow + Coat | ☐ |
| 12 | `LW-109` | 1 | `SPINE-BELT` | Battery Spring Release Latch | PA12-GF30 + SS304 Spring | SLS / Injection Mold | ☐ |
| 13 | `LW-110B` | 1 | `SPINE-BELT` | IP54 East-Edge USB-C + microSD Silicone Flap | TPU 95A | Mold / 3DP | ☐ |
| 14 | `LW-111` | 2 | `SPINE-BELT` | CNC Waist Wing w/ Ø66 mm Hip Flange (X=±95..186) | Al 7075-T6 | 5-Axis CNC Milling | ☐ |
| 15 | `LW-112` | 2 | `SPINE-BELT` | Waist Width Clamp Block (X=±100, ±112) | Al 6061-T6 | 3-Axis CNC Milling | ☐ |
| 16 | `LW-113` | 2 | `SPINE-BELT` | 38 mm Curved Waist Belt Strap | Nylon Webbing + TPU Sleeve | Die-Cut + Ultrasonic Weld | ☐ |
| 17 | `LW-113B` | 2 | `SPINE-BELT` | Belt Anchor Retention Plate | Al 6061-T6 | CNC / Stamping | ☐ |
| 18 | `LW-114` | 1 | `SPINE-BELT` | 2-Part Magnetic Quick-Release Buckle (38mm) | PA66-GF30 + N42 Neodymium | COTS Magnetic Quick-Buckle | ☐ |
| 19 | `LW-115` | 2 | `SPINE-BELT` | 3-Bar Slotted Ladder-Lock Adjuster (38mm) | POM Acetal / Al 6061 | CNC / Injection Mold | ☐ |
| 20 | `LW-116` | 2 | `SPINE-BELT` | Folded Waist Cinch Pull-Tab | Silicone-Coated Nylon | Sewn / Molded Grip | ☐ |
| 21 | `LW-201` | 2 | `QDD-HIP` | Finned QDD Stator Housing (Ø68×32 mm) | Al 7075-T6 | CNC Turn-Mill + 24 Fins | ☐ |
| 22 | `LW-201B` | 4 | `QDD-HIP` | ROM Mechanical Hard-Stop Pin Ø4×8 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 23 | `LW-202` | 2 | `QDD-HIP` | 12-Slot Laminated Stator Core | M270-35A Silicon Steel 0.35mm | Laser-Cut + Bonded Stack | ☐ |
| 24 | `LW-203` | 2 | `QDD-HIP` | QDD Phase Copper Windings (12-Slot) | AWG21 Enamelled Cu Class H | Concentrated Winding + Varnish | ☐ |
| 25 | `LW-204` | 2 | `QDD-HIP` | CNC Steel Rotor Bell & Ø6 Sun Journal Shaft | 4140 Alloy Steel (HT 38 HRC) | CNC Lathe + Cylindrical Grind | ☐ |
| 26 | `LW-204B` | 2 | `QDD-HIP` | 14-Pole N52SH Arc Magnets (set/pod) | NdFeB N52SH (150°C rated) | Sintered + Wire-EDM | ☐ |
| 27 | `LW-204C` | 2 | `QDD-HIP` | 6802ZZ Deep-Groove Rotor Bearing | SUJ2 52100 Bearing Steel | COTS Precision ABEC-5 | ☐ |
| 28 | `LW-204D` | 2 | `QDD-HIP` | AS5047P 14-Bit Encoder PCB + Mount Ring | FR-4 2L + AS5047P + SPI Header | SMT Reflow | ☐ |
| 29 | `LW-204E` | 2 | `QDD-HIP` | Ø6×2.5 mm Diametric Encoder Magnet | SmCo / N42H Diametric | COTS Magnet | ☐ |
| 30 | `LW-205` | 2 | `QDD-HIP` | Internal Ring Gear Z=60, m=0.85 (6.00:1) | 42CrMo4 Case-Hardened 58 HRC | Broach / Power Skiving | ☐ |
| 31 | `LW-206` | 2 | `QDD-HIP` | Sun Gear Z=12, m=0.85 (Ø6 Bore) | 20MnCr5 Carburized 60 HRC | Hobbing + Profile Grind | ☐ |
| 32 | `LW-207` | 6 | `QDD-HIP` | Planet Gear Z=24, m=0.85 (3/pod) | 20MnCr5 Carburized 60 HRC | Hobbing + Profile Grind | ☐ |
| 33 | `LW-208` | 2 | `QDD-HIP` | CNC 3-Pin Planet Carrier & Output Flange | Al 7075-T6 + Pressed Dowels | 5-Axis CNC Milling | ☐ |
| 34 | `LW-209` | 2 | `QDD-HIP` | THK RB3510 Crossed-Roller Bearing (ID35/OD55/W10) | SUJ2 Catalog Bearing | COTS Precision CRB | ☐ |
| 35 | `LW-210` | 2 | `QDD-HIP` | Domed Outer Cap + Cyan Trim Ring | UL 94 V-0 PC/ABS + PMMA | CNC / Injection Mold | ☐ |
| 36 | `LW-301A` | 2 | `THIGH-CUFF` | Upper Hip Output Flange Tang (PCD 35) | Al 7075-T6 | 3-Axis CNC Milling | ☐ |
| 37 | `LW-301B` | 2 | `THIGH-CUFF` | Lower Abduction Clevis Socket Fork (0.4 mm clr) | Al 7075-T6 | 3-Axis CNC Milling | ☐ |
| 38 | `LW-301C` | 2 | `THIGH-CUFF` | Abduction Pivot Pin Ø6×37 mm | 17-4PH SS | CNC Turn | ☐ |
| 39 | `LW-302` | 2 | `THIGH-CUFF` | G10/GFRP Galvanic Isolation Sleeve (0.5mm) | FR-4 / G10 Woven Glass Epoxy | CNC / Bonded Tube | ☐ |
| 40 | `LW-303` | 2 | `THIGH-CUFF` | Aero-Oval CFRP T700 Thigh Blade (24×14×2.5) | Toray T700 3K Twill Prepreg | Bladder Compression Mold | ☐ |
| 41 | `LW-304` | 2 | `THIGH-CUFF` | Split Clamp Collar (2 mm Pinch Slit) | Al 6061-T6 | 3-Axis CNC + Slitting Saw | ☐ |
| 42 | `LW-305` | 2 | `THIGH-CUFF` | Spring Detent Quick-Release Plunger | SS304 Shaft + PA66 Knob | COTS Indexing Plunger | ☐ |
| 43 | `LW-306` | 2 | `THIGH-CUFF` | Keyed Thigh Length Slider (6 Detents) | Al 7075-T6 | 3-Axis CNC Milling | ☐ |
| 44 | `LW-307` | 2 | `THIGH-CUFF` | Concentric Clevis Paddle Yoke (2× Ø4.4 Holes) | Al 7075-T6 | 3-Axis CNC Milling | ☐ |
| 45 | `LW-308` | 2 | `THIGH-CUFF` | PA12-CF30 Thigh Paddle w/ Webbing Slots | PA12-CF30 (30% Carbon Nylon) | SLS 3D Print / Inj. Mold | ☐ |
| 46 | `LW-309` | 2 | `THIGH-CUFF` | ISO 10993 Washable Thigh Cushion | Medical-Grade TPU Foam | Compression Mold | ☐ |
| 47 | `LW-310` | 2 | `THIGH-CUFF` | 32 mm Circumferential Thigh Wrap Strap | Nylon Webbing + Hook-Loop | Die-Cut + Box-X Stitch | ☐ |
| 48 | `LW-311` | 2 | `THIGH-CUFF` | 2-Part Thigh Magnetic Quick-Buckle (32mm) | PA66-GF30 + N42 Magnet | COTS Mag Quick-Buckle | ☐ |
| 49 | `LW-312` | 2 | `THIGH-CUFF` | 3-Bar Slotted Thigh Ladder-Lock (32mm) | POM Acetal / Al 6061 | CNC / Injection Mold | ☐ |
| 50 | `LW-313` | 2 | `THIGH-CUFF` | Folded Thigh Velcro Pull-Tab | Silicone-Coated Nylon | Sewn / Molded Grip | ☐ |
| 51 | `FST-M25` | 4 | `FASTENERS` | ISO 4762 M2.5×6 SHCS (PCB 127×59 → Spine) | A4-80 Stainless Steel | COTS DIN 912 | ☐ |
| 52 | `FST-M3A` | 4 | `FASTENERS` | ISO 4762 M3×12 SHCS (Clamshell → Spine Al 7075) | A4-80 Stainless Steel | COTS DIN 912 | ☐ |
| 53 | `FST-M3C` | 4 | `FASTENERS` | ISO 4762 M3×8 SHCS (Belt Anchor LW-113B→113) | A4-80 Stainless Steel | COTS DIN 912 | ☐ |
| 54 | `FST-M3B` | 36 | `FASTENERS` | ISO 4762 M3×10 Gr 12.9 Geomet SHCS (QDD Mount/Cap/Arm) | ISO 4762 Gr 12.9 Geomet (ISO 10683) | COTS DIN 912 | ☐ |
| 55 | `FST-M4A` | 6 | `FASTENERS` | ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Waist Wing/Collar) | ISO 4762 Gr 12.9 Geomet (ISO 10683) | COTS DIN 912 | ☐ |
| 56 | `FST-M4B` | 8 | `FASTENERS` | ISO 4762 M4×12 Gr 12.9 Geomet SHCS (Yoke/Thigh Paddle) | ISO 4762 Gr 12.9 Geomet (ISO 10683) | COTS DIN 912 | ☐ |
| 57 | `FST-N4` | 6 | `FASTENERS` | DIN 985 M4 Nylock Nut A4-80 (Collar & Thigh Paddle) | A4-80 + PA Insert | COTS DIN 985 | ☐ |
| 58 | `FST-W4` | 4 | `FASTENERS` | DIN 9021 M4 Wide Fender Washer (PA12-CF Paddle) | A4 Stainless DIN 9021 | COTS Stamped | ☐ |
| 59 | `FST-W4S` | 6 | `FASTENERS` | DIN 125 M4 Flat Washer A4-80 (Wing & Collar) | A4 Stainless DIN 125 | COTS Stamped | ☐ |
| 60 | `FST-W3` | 8 | `FASTENERS` | DIN 125 M3 Flat Washer A4-80 (Shell & Belt) | A4 Stainless DIN 125 | COTS Stamped | ☐ |
| 61 | `FST-D3` | 8 | `FASTENERS` | ISO 2338 Dowel Pin Ø3×6 m6 (MAT-GW02/GW03) | 100Cr6 Hardened Steel | COTS Ground | ☐ |
| 62 | `HAR-01` | 1 | `HARNESS` | High-Flex Silicone Phase/Encoder Harness | 16AWG + 28AWG Twisted Pair | Cut/Crimp/Overmold | ☐ |

## 5. 단계별 조립 작업지시서 (Step-by-Step Work Instructions)

### GL-01 — 작업대 준비, BOM 키팅 및 3D프린트/사출 황동 인서트 압입 
- **모듈:** `SPINE-BELT` | **선행 단계:** 없음 (시작) | **예상 시간:** `12 min`
- **사용 부품 (5 PNs, 5 pcs):**
  - `LW-104` × **1** — Thin-Wall Rear Clamshell (234×92×58 mm, 21 mm cav.)
  - `LW-105` × **1** — BLE RF-Transparent Window (MDBT50Q nRF52840)
  - `LW-106` × **1** — Cyan LED Status Light-Pipe Ring
  - `LW-107` × **1** — 24-Flute Knurled Mode/Assist Dial
  - `LW-109` × **1** — Battery Spring Release Latch
- **공구/치구:** ESD 접지 매트 & 손목 스트랩 (1 MΩ); 디지털 캘리퍼스 (0.01 mm); 인서트 압입기 (230 °C PC/ABS용); 99% IPA 무진 와이퍼
- **Poka-Yoke (오조립 방지):** BLE 6.0 RF 투명창(LW-105)과 라이트파이프(LW-106)는 비대칭 키홈 방향을 확인하고 클릭음이 날 때까지 수직 장착.
- **⚠ 안전 주의:** 열압입 팁 화상 주의(230–240 °C). PC/ABS 보스 균열 방지를 위해 압입 후 60초 자연 냉각.
- **QC 합격 기준:** 황동 인서트 단면 -0.1 mm 이하 매립, USB-C 개스킷(LW-110) 밀착 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-02 — CNC 등뼈 아치·허리 윙 조립 및 허리 벨트 고정 
- **모듈:** `SPINE-BELT` | **선행 단계:** `GL-01` | **예상 시간:** `15 min`
- **사용 부품 (13 PNs, 31 pcs):**
  - `LW-101` × **1** — Contoured Breathable Lumbar Pad
  - `LW-102` × **1** — CNC Rear Spine Arch (236 mm, 4× M2.5 127×59)
  - `LW-111` × **2** — CNC Waist Wing w/ Ø66 mm Hip Flange (X=±95..186)
  - `LW-112` × **2** — Waist Width Clamp Block (X=±100, ±112)
  - `LW-113` × **2** — 38 mm Curved Waist Belt Strap
  - `LW-113B` × **2** — Belt Anchor Retention Plate
  - `LW-114` × **1** — 2-Part Magnetic Quick-Release Buckle (38mm)
  - `LW-115` × **2** — 3-Bar Slotted Ladder-Lock Adjuster (38mm)
  - `LW-116` × **2** — Folded Waist Cinch Pull-Tab
  - `FST-M4A` × **4** — ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Waist Wing/Collar)
  - `FST-M3C` × **4** — ISO 4762 M3×8 SHCS (Belt Anchor LW-113B→113)
  - `FST-W4S` × **4** — DIN 125 M4 Flat Washer A4-80 (Wing & Collar)
  - `FST-W3` × **4** — DIN 125 M3 Flat Washer A4-80 (Shell & Belt)
- **공구/치구:** 토크 드라이버 M3 (1.2 N·m) / M4 (3.0 N·m); Loctite 243 (중강도 블루); 토크 마킹 펜 (노란색)
- **토크 / 풀림방지:**
  - Waist Wing → Spine Arch (M4×16 Geomet): `M4` × 4 → **`3.00 N·m`** (Loctite 243 + DIN 125 M4)
  - Belt Anchor Plate (LW-113B, M3×8): `M3` × 4 → **`1.20 N·m`** (A4-80 + DIN 125 M3)
- **Poka-Yoke (오조립 방지):** 좌/우 CNC 허리 윙(LW-111)의 Ø66 mm 고관절 플랜지가 앞쪽으로 향하도록 L/R 각인 확인 후 체결.
- **⚠ 안전 주의:** M4 나사는 대각선 순서(30%→70%→100%)로 체결해 아치 뒤틀림을 방지.
- **QC 합격 기준:** 트윈탭 퀵릴리즈 버클(LW-114) 350 N 전단 걸림·원터치 해제 확인, 요추 패드(LW-101) 중앙 정렬.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-03 — GaitLite-4L 메인보드 PCBA(134×66 mm) 장착 (ESD 필수) `ESD`
- **모듈:** `SPINE-BELT` | **선행 단계:** `GL-02` | **예상 시간:** `14 min`
- **사용 부품 (5 PNs, 8 pcs):**
  - `LW-103` × **1** — GaitLite-4L Mainboard PCBA (134×66 mm)
  - `LW-108B` × **1** — XT30 Pass-Through Grommet Harness
  - `LW-108C` × **1** — GaitLite-BMS-6S-4L PCB (80×42 mm)
  - `LW-110B` × **1** — IP54 East-Edge USB-C + microSD Silicone Flap
  - `FST-M25` × **4** — ISO 4762 M2.5×6 SHCS (PCB 127×59 → Spine)
- **공구/치구:** ESD 접지 손목 스트랩 (매일 저항 테스트 0.75–35 MΩ); 이오나이저 송풍기; 프리시전 토크 드라이버 M2.5 (0.5 N·m); 디지털 멀티미터(DMM)
- **토크 / 풀림방지:**
  - Mainboard PCBA → Spine Standoffs (127×59): `M2.5` × 4 → **`0.50 N·m`** (A4-80 / Dry or Loctite 222)
- **Poka-Yoke (오조립 방지):** MDBT50Q-1MV2 (nRF52840) 안테나 킵아웃이 -X측 RF 투명창(LW-105) 바로 아래에 위치하도록 방향 확인.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: ESD 매트 접지 + 손목 스트랩 착용, 기판 모서리만 파지.
- **⚠ 안전 주의:** ICM-42688-P + BMM350 9축 IMU가 모터 커넥터에서 40.66 mm 이상 이격된 위치 유지 확인.
- **QC 합격 기준:** 배터리 미연결 상태에서 DMM으로 VBAT+ ↔ GND 단락 없음(> 10 kΩ) 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-04 — QDD 좌/우 스테이터 하우징·권선·6802ZZ 베어링·자석 로터 조립 
- **모듈:** `QDD-HIP` | **선행 단계:** 없음 (시작) | **예상 시간:** `28 min`
- **사용 부품 (7 PNs, 14 pcs):**
  - `LW-201` × **2** — Finned QDD Stator Housing (Ø68×32 mm)
  - `LW-202` × **2** — 12-Slot Laminated Stator Core
  - `LW-203` × **2** — QDD Phase Copper Windings (12-Slot)
  - `LW-204` × **2** — CNC Steel Rotor Bell & Ø6 Sun Journal Shaft
  - `LW-204B` × **2** — 14-Pole N52SH Arc Magnets (set/pod)
  - `LW-204C` × **2** — 6802ZZ Deep-Groove Rotor Bearing
  - `LW-204E` × **2** — Ø6×2.5 mm Diametric Encoder Magnet
- **공구/치구:** 베어링 압입 지그 (내륜/외륜 전용 슬리브); 비자성 황동/POM 자석 정렬 지그; 케블라/니트릴 내절단 장갑 & 보안경; LCR 미터 (상저항 0.14 Ω ±5% 확인)
- **Poka-Yoke (오조립 방지):** N52SH 아크 자석 14극은 N-S 교대 극성 표시 펜으로 검수 후 1개씩 황동 스페이서 지그로 접착(에어갭 0.6 mm).
- **⚠ 안전 주의:** N52SH 네오디뮴 자석 협착(Pinch) 위험! 강자성 공구 30 cm 밖 이격, 내절단 장갑 및 보안경 필수.
- **⚠ 안전 주의:** 6802ZZ 베어링 압입 시 절대 볼을 통해 하중 전달 금지(내/외륜 면만 가압).
- **QC 합격 기준:** 상저항 U-V / V-W / W-U 모두 0.14 Ω ±5% 대칭, 엔코더 자석(LW-204E) 런아웃 < 0.05 mm.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-05 — 유성감속기(Z=60/24/12, 6.00:1)·THK RB3510 베어링·AS5047P 엔코더 조립 `ESD`
- **모듈:** `QDD-HIP` | **선행 단계:** `GL-04` | **예상 시간:** `25 min`
- **사용 부품 (10 PNs, 50 pcs):**
  - `LW-201B` × **4** — ROM Mechanical Hard-Stop Pin Ø4×8
  - `LW-204D` × **2** — AS5047P 14-Bit Encoder PCB + Mount Ring
  - `LW-205` × **2** — Internal Ring Gear Z=60, m=0.85 (6.00:1)
  - `LW-206` × **2** — Sun Gear Z=12, m=0.85 (Ø6 Bore)
  - `LW-207` × **6** — Planet Gear Z=24, m=0.85 (3/pod)
  - `LW-208` × **2** — CNC 3-Pin Planet Carrier & Output Flange
  - `LW-209` × **2** — THK RB3510 Crossed-Roller Bearing (ID35/OD55/W10)
  - `LW-210` × **2** — Domed Outer Cap + Cyan Trim Ring
  - `FST-M3B` × **24** — ISO 4762 M3×10 Gr 12.9 Geomet SHCS (QDD Mount/Cap/Arm)
  - `FST-D3` × **4** — ISO 2338 Dowel Pin Ø3×6 m6 (MAT-GW02/GW03)
- **공구/치구:** ESD 접지 손목 스트랩 (AS5047P 취급); MoS2 합성 구리스 (치면 도포 0.3 g/조); 토크 드라이버 M3 (1.5 N·m) + Loctite 243; 다이얼 게이지 (런아웃 < 0.005 mm)
- **토크 / 풀림방지:**
  - QDD Stator Mount / Cap / CRB Retainer: `M3` × 24 → **`1.50 N·m`** (Loctite 243 (12.9))
- **Poka-Yoke (오조립 방지):** AS5047P 14비트 엔코더 PCB(LW-204D)는 Ø6×2.5 mm 자석(LW-204E)과 축방향 에어갭 1.0 mm, 동심도 ±0.10 mm 이내로 정렬.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: AS5047P 엔코더 PCB 장착 시 ESD 스트랩 착용.
- **⚠ 안전 주의:** 구리스 과도포 금지(엔코더 PCB 오염 및 브레이크 슬립 방지).
- **QC 합격 기준:** 출력 플랜지를 손으로 3회전 이상 돌렸을 때 걸림·이음 없이 부드럽고, THK RB3510 (ID35/OD55/W10) 런아웃 < 0.005 mm.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-06 — G10/GFRP 갈바닉 절연 슬리브 장착 (CFRP 체결 전 필수) `G10-ISOLATION`
- **모듈:** `THIGH-CUFF` | **선행 단계:** 없음 (시작) | **예상 시간:** `8 min`
- **사용 부품 (1 PNs, 2 pcs):**
  - `LW-302` × **2** — G10/GFRP Galvanic Isolation Sleeve (0.5mm)
- **공구/치구:** 99% IPA 무진 와이퍼; 디지털 멀티미터 (절연저항 확인)
- **Poka-Yoke (오조립 방지):** CFRP 허벅지 블레이드(LW-303)와 Al 7075 암/클램프 사이에 0.5 mm G10/GFRP 녹색 슬리브가 완전히 개재되도록 삽입.
- **⚠ 안전 주의:** 카본(CFRP)↔알루미늄 직접 접촉 금지(땀/습기 환경 갈바닉 부식 방지).
- **QC 합격 기준:** DMM으로 절연 구간 전도 없음(> 1 MΩ) 및 슬리브 균열·들뜸 없음 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-07 — CFRP 허벅지 블레이드·길이조절 슬라이더·요크·패들/스트랩 조립 `CFRP-CHECK`
- **모듈:** `THIGH-CUFF` | **선행 단계:** `GL-05`, `GL-06` | **예상 시간:** `20 min`
- **사용 부품 (21 PNs, 66 pcs):**
  - `LW-301A` × **2** — Upper Hip Output Flange Tang (PCD 35)
  - `LW-301B` × **2** — Lower Abduction Clevis Socket Fork (0.4 mm clr)
  - `LW-301C` × **2** — Abduction Pivot Pin Ø6×37 mm
  - `LW-303` × **2** — Aero-Oval CFRP T700 Thigh Blade (24×14×2.5)
  - `LW-304` × **2** — Split Clamp Collar (2 mm Pinch Slit)
  - `LW-305` × **2** — Spring Detent Quick-Release Plunger
  - `LW-306` × **2** — Keyed Thigh Length Slider (6 Detents)
  - `LW-307` × **2** — Concentric Clevis Paddle Yoke (2× Ø4.4 Holes)
  - `LW-308` × **2** — PA12-CF30 Thigh Paddle w/ Webbing Slots
  - `LW-309` × **2** — ISO 10993 Washable Thigh Cushion
  - `LW-310` × **2** — 32 mm Circumferential Thigh Wrap Strap
  - `LW-311` × **2** — 2-Part Thigh Magnetic Quick-Buckle (32mm)
  - `LW-312` × **2** — 3-Bar Slotted Thigh Ladder-Lock (32mm)
  - `LW-313` × **2** — Folded Thigh Velcro Pull-Tab
  - `FST-M3B` × **12** — ISO 4762 M3×10 Gr 12.9 Geomet SHCS (QDD Mount/Cap/Arm)
  - `FST-D3` × **4** — ISO 2338 Dowel Pin Ø3×6 m6 (MAT-GW02/GW03)
  - `FST-M4A` × **2** — ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Waist Wing/Collar)
  - `FST-M4B` × **8** — ISO 4762 M4×12 Gr 12.9 Geomet SHCS (Yoke/Thigh Paddle)
  - `FST-N4` × **6** — DIN 985 M4 Nylock Nut A4-80 (Collar & Thigh Paddle)
  - `FST-W4` × **4** — DIN 9021 M4 Wide Fender Washer (PA12-CF Paddle)
  - `FST-W4S` × **2** — DIN 125 M4 Flat Washer A4-80 (Wing & Collar)
- **공구/치구:** 토크 드라이버 M3 (1.5 N·m) / M4 (1.8·3.0 N·m); Loctite 243 (금속만) + 토크 마킹 펜
- **토크 / 풀림방지:**
  - Hip Output Arm (M3×10 Geomet, PCD 35): `M3` × 12 → **`1.50 N·m`** (Loctite 243 + 2× Ø3 Dowel)
  - Split Collar / Yoke (M4×16/12 Geomet): `M4` × 6 → **`3.00 N·m`** (DIN 985 Nylock (collar) / Loctite 243 (yoke))
  - PA12-CF Thigh Paddle (M4×12, Dry): `M4` × 4 → **`1.80 N·m`** (DIN 9021 Wide Fender + DIN 985 Nylock (NO Loctite/Nord-Lock))
- **Poka-Yoke (오조립 방지):** 키형 길이조절 슬라이더(LW-306) 6단 Ø5.1 디텐트 홀이 스프링 플런저(LW-305)와 정직선 정렬되는지 딸깍음으로 검수.
- **⚠ 안전 주의:** GL-06의 G10/GFRP 갈바닉 절연 슬리브 장착 확인 후 스플릿 클램프(LW-304) 체결.
- **QC 합격 기준:** 6개 볼트 PCD 35 대각선 체결 + 페인트 마킹 완료, 허벅지 쿠션(LW-309) 피부 접촉면 이물 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-08 — 고굴곡 실리콘 상/엔코더 하네스 배선 및 IP54 O-링 클램셸 밀봉 `ESD`
- **모듈:** `HARNESS` | **선행 단계:** `GL-03`, `GL-07` | **예상 시간:** `16 min`
- **사용 부품 (4 PNs, 10 pcs):**
  - `HAR-01` × **1** — High-Flex Silicone Phase/Encoder Harness
  - `LW-104B` × **1** — IP54 Perimeter Elastomer O-Ring
  - `FST-M3A` × **4** — ISO 4762 M3×12 SHCS (Clamshell → Spine Al 7075)
  - `FST-W3` × **4** — DIN 125 M3 Flat Washer A4-80 (Shell & Belt)
- **공구/치구:** Dow Corning 111 실리콘 구리스 (극박막); ESD 손목 스트랩 (하네스 커넥터 삽입); 토크 드라이버 M3 (0.85 N·m); 디지털 멀티미터 (DMM)
- **토크 / 풀림방지:**
  - IP54 Rear Clamshell Perimeter (M3×12 → Al 7075): `M3` × 4 → **`0.85 N·m`** (A4-80 + DIN 125 M3 + EPDM O-ring)
- **Poka-Yoke (오조립 방지):** EPDM O-링(LW-104B)에 Dow Corning 111을 광택 수준으로 얇게 도포하고 꼬임 없이 홈에 안착(20% 압축).
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: 상선(U/V/W) 및 엔코더 SPI 하네스(HAR-01) 커넥터 삽입 시 클릭음 확인.
- **⚠ 안전 주의:** 힌지/벨트 회전 반경에 배선 끼임·장력이 없는지 전체 ROM 확인.
- **QC 합격 기준:** DMM으로 섀시↔상선 절연(> 1 MΩ) 및 VBAT↔GND 무단락 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### GL-09 — 배터리 팩 최종 도킹(Battery-Last)·펌웨어 플래싱 및 EOL 출하 QC `BATTERY-LAST`
- **모듈:** `SPINE-BELT` | **선행 단계:** `GL-08` | **예상 시간:** `18 min`
- **사용 부품 (1 PNs, 1 pcs):**
  - `LW-108` × **1** — 21.6V 5.0Ah (6S1P 21700) Swap Cassette (140×80×34)
- **공구/치구:** SWD / 포고핀 플래셔 (STM32G474 + MDBT50Q-1MV2 nRF52840); BLE 모바일 앱 (nRF52840); 정밀 전자저울 (0.1 g, ≤ 2.5 kg 검증); 적외선 열화상/온도계
- **Poka-Yoke (오조립 방지):** 21.6 V 5.0 Ah 배터리(LW-108, 내장 GaitLite-BMS-6S-4L 80×42 mm)를 XT30 관통 하네스(LW-108B)로 연결 후 주황색 래치(LW-109) 이중 잠금 확인.
- **⚠ 안전 주의:** BATTERY-LAST 원칙: GL-08 무단락 DMM 판정 서명 전 절대 배터리 장착 금지.
- **⚠ 안전 주의:** 30분 열부하 시 피부 접촉면 온도 < 45 °C 초과 시 즉시 차단.
- **QC 합격 기준:** 펌웨어 부팅, 9축 IMU 자체진단 PASS, BLE RSSI > -65 dBm, AS5047P 영점 < 0.10°, 총질량 ≤ 2,500 g.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

## 6. 통합 토크 및 Loctite / 체결 사양표

| Step | Joint | Thread | Qty | Torque (N·m) | ISO Limit (N·m) | Retention |
| :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| `GL-02` | Waist Wing → Spine Arch (M4×16 Geomet) | `M4` | 4 | **3.00** | `5.0` | Loctite 243 + DIN 125 M4 |
| `GL-02` | Belt Anchor Plate (LW-113B, M3×8) | `M3` | 4 | **1.20** | `2.2` | A4-80 + DIN 125 M3 |
| `GL-03` | Mainboard PCBA → Spine Standoffs (127×59) | `M2.5` | 4 | **0.50** | `0.8` | A4-80 / Dry or Loctite 222 |
| `GL-05` | QDD Stator Mount / Cap / CRB Retainer | `M3` | 24 | **1.50** | `2.2` | Loctite 243 (12.9) |
| `GL-07` | Hip Output Arm (M3×10 Geomet, PCD 35) | `M3` | 12 | **1.50** | `2.2` | Loctite 243 + 2× Ø3 Dowel |
| `GL-07` | Split Collar / Yoke (M4×16/12 Geomet) | `M4` | 6 | **3.00** | `5.0` | DIN 985 Nylock (collar) / Loctite 243 (yoke) |
| `GL-07` | PA12-CF Thigh Paddle (M4×12, Dry) | `M4` | 4 | **1.80** | `5.0` | DIN 9021 Wide Fender + DIN 985 Nylock (NO Loctite/Nord-Lock) |
| `GL-08` | IP54 Rear Clamshell Perimeter (M3×12 → Al 7075) | `M3` | 4 | **0.85** | `2.2` | A4-80 + DIN 125 M3 + EPDM O-ring |

### 6.1 록타이트(Loctite)·체결 유지제 적용 기준표 (금속 vs 플라스틱 주의)

| 색상 | 등급 | 강도/유형 | 적용 부위 | 경화 (22°C) | 필수 수칙 / 금지 사항 |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **보라** | `Loctite 222` | 저강도 (분해용) | `M2–M2.5` PCB 스탠드오프, 엔코더 베젤, 소형 세트스크류 | `10 min / 24 h` | 육각홈 뭉개짐 없이 정비 가능 |
| **파랑** | `Loctite 243` | 중강도 (유분 내성) | **기본 표준**: `M3/M4/M5` 모터↔프레임, 플랜지, 레일, 클램프 | `10 min / 24 h` | 수공구 분해 가능 + `Dykem` 마킹 필수 |
| **빨강** | `Loctite 263` | 고강도 (영구 고정) | `Ti-6Al-4V` ROM 하드스톱 핀, 영구 스터드 | `10 min / 24 h` | 분해 시 `~250°C` 가열 필요(정비 볼트 금지) |
| **초록** | `Loctite 609` | 리테이닝 (원통) | `6802ZZ` / `RB8016` / `RB3510` 베어링 시트, 다웰 허브 | `10 min / 24 h` | 극박막 도포(전동체/씰 유입 금지) |
| **프라이머** | `Loctite SF 7649` | 활성제 | `Ti-6Al-4V`, `SS304/A4-80`, 경질 아노다이징 Al 등 부동태 금속 | `3–5 min` 건조 | 부동태 금속에 222/243/263 **도포 전 필수** |
| **금지** | **혐기성/쐐기 금지** | 플라스틱 크래킹/파임 | `PC/ABS` 커버, `PA12-CF30` 커프/패들, `POM` 버클 | **사용 금지** | `DIN 9021` 대형 평와셔 + `DIN 985 Nylock`(건식), 황동 인서트 사용 (`Nord-Lock`/`Loctite 243` 금지) |
| **건식 원칙** | **Geomet + Dry Nord-Lock** | 땀/IPA 부식·과토크 방지 | `M4×16`/`M6×25` Gr 12.9 구조 플랜지 (Hex 2.5/3/4/5 mm 4종 통일) | 건식 조립 | `Nord-Lock` 쐐기와 `Loctite 243` 동시 도포 시 축력 +15–20% 과상승 주의 |
| **점검** | `Dykem Cross-Check` | 토크 증표 페인트 | 최종 토크 완료된 전 구조 볼트 헤드 + 하우징 | 지촉건조 `5 min` | 풀림·미체결 육안 즉시 판별 |

### 6.2 나사 최소화(DFA) 및 체결 공구 통합 분석

- **체결 부품 집계:** 고유 PN `11`종 / 총 `94` pcs (규격별: `M2.5=4`, `M3=52`, `M4=30`, `M6=8`)
- **필요 육각렌치(공구) 수:** **`4`종** (`M2.5, M3, M4, M6`) — 목표 `≤ 4`종 PASS ✅
- **최소화 원칙:** ① 모터↔프레임 결합부에 `2× ISO 2338` 다웰핀 + `H7/g6` 스파이곳을 적용해 전단력을 핀이 부담하도록 하여 볼트 수 절감(단, 인체 하중 조인트는 단일고장점 방지를 위해 대칭 `6×` 이상 유지) · ② 환자 길이 조절부는 나사 대신 디텐트 핀/캠 레버/트윈탭 버클/캠-래칫 적용 · ③ 커버류는 텅앤그루브 리브+EPDM O-링으로 나사 수 최소화.

## 7. 전원 인가 전 점검 및 EOL 출하 성적서

| Gate | Check Item | Pass Criterion | Measured / Result | Sign |
| :-: | :--- | :--- | :--- | :-: |
| `QC-01` | 외관 & 토크 마킹 | 전 체결부 Witness Paint 정상, 배선 끼임 0건 | Pass / Fail | ☐ |
| `QC-02` | ROM & 하드스톱 | 대칭 각도 기계적 스톱 접촉, 걸림 0건 | Pass / Fail | ☐ |
| `QC-03` | 절연 / 무단락(DMM) | `VBAT↔GND > 10 kΩ`, `G10 > 1 MΩ`, 상저항 ±5% | `______ Ω` | ☐ |
| `QC-04` | 펌웨어 / IMU / 무선 | 부팅 PASS, 9축 IMU OK, BLE 6.0 `> -65 dBm` | Pass / Fail | ☐ |
| `QC-05` | 엔코더 영점 & FOC | 오차 `< 0.10°`, 코깅/이음 이상 없음 | `______ deg` | ☐ |
| `QC-06` | E-Stop / 전자브레이크 | 차단 `< 50 ms`, 복귀 시 안전 림프 모드 | `______ ms` | ☐ |
| `QC-07` | 30분 열부하 시험 | 환자 접촉 하우징 표면 `< 45 °C` | `______ °C` | ☐ |
| `QC-08` | 최종 질량 & 위생 | 목표 `2,348 g (1.89 kg dry + 0.46 kg pack, <= 2.5 kg)`, ISO 10993 패드 | `______ g/kg` | ☐ |

## 8. 참고 문헌
- ISO 13485:2016 — Medical devices Quality Management Systems (Work Instructions & DHR)
- IEC 80601-2-78:2019 — Rehabilitation / Robotic Assistive Devices Safety
- ISO 4762 / DIN 912 & Nord-Lock Torque Guidelines
- ANSI/ESD S20.20-2021 — Electrostatic Discharge Control Program
