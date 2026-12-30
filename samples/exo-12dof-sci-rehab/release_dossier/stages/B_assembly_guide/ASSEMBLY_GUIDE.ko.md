# 12-DOF Clinical SCI Exoskeleton (100 kg급 임상 외골격) — 부품별 조립 가이드 (Work Instructions)

> **문서번호:** `WI-EXO12-ASM-001` | **개정:** `Rev 2.0` | **발행일:** `2026-12-30`  
> **적용 규격:** ISO 13485:2016 Work Instruction / IEC 80601-2-78 / ANSI/ESD S20.20  
> **목표 총질량:** `36.83 kg (7 modules)` | **예상 조립 공수:** `454 min` (`7.57 h`, 15 단계)

## 1. 검증 요약 및 KPI

| 항목 | 수치 / 판정 |
| :--- | :--- |
| **Overall Validation** | **PASS ✅** |
| **BOM Unique PNs / Total Instances** | `203` PNs / `2,164` pcs |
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
    EX_01["EX-01: 골반 척추 메인 프레임 및 HGR15R 폭조절 리니어 레일 조립"]
    EX_02["EX-02: 골반 IP54 쉘 황동 인서트·EPDM O-링·BLE 6.0 R…"]
    EX_03["EX-03: PelvicHub-8L 메인보드 PCBA·E-Stop·M12/X… [ESD]"]
    EX_04["EX-04: 골반 모듈 ISO 체결구 및 쉘 마감 토크 검수"]
    EX_05["EX-05: 고관절/슬관절 QDD (6축) 하우징·ROM 하드스톱·교차롤러 …"]
    EX_06["EX-06: QDD Wolfrom 23.0:1 복합 유성감속기·18슬롯 스테…"]
    EX_07["EX-07: JointRing-6L 링형 FOC 드라이버 PCBA·듀얼 엔코… [ESD]"]
    EX_08["EX-08: 발목/보조 QDC (6축) 하우징·베어링·감속기·모터 기계 조립"]
    EX_09["EX-09: JointRing-6L 소형 FOC PCBA·슈라우드·체결구 조… [ESD]"]
    EX_10["EX-10: G10/GFRP 갈바닉 절연 슬리브/심 전량 선행 장착 (CFR… [G10-ISO]"]
    EX_11["EX-11: 허벅지 텔레스코프 CFRP 스트럿·스플릿 클램프·캠-래칫 커프 …"]
    EX_12["EX-12: 종아리(하퇴) 텔레스코프 CFRP 스트럿·정강이 커프·케이블 클…"]
    EX_13["EX-13: CFRP 리프스프링 발판·4채널 GRF 로드셀·FootGRF-4… [ESD]"]
    EX_14["EX-14: 스마트 목발 CrutchUI-2L PCBA·48V/EtherCA… [ESD]"]
    EX_15["EX-15: 48 V LiFePO4 배터리 최종 도킹(Battery-Last… [BATTERY-LAST]"]
    EX_01 --> EX_02
    EX_02 --> EX_03
    EX_03 --> EX_04
    EX_05 --> EX_06
    EX_06 --> EX_07
    EX_08 --> EX_09
    EX_07 --> EX_11
    EX_10 --> EX_11
    EX_09 --> EX_12
    EX_10 --> EX_12
    EX_11 --> EX_12
    EX_10 --> EX_13
    EX_12 --> EX_13
    EX_04 --> EX_14
    EX_13 --> EX_14
    EX_14 --> EX_15
```

## 4. 100% BOM 키팅 검증표

| # | Part No | Qty | Module | Description | Material / Std | Process | Check |
| :-: | :--- | :-: | :--- | :--- | :--- | :--- | :-: |
| 1 | `PEL-101` | 1 | `ASM-100` | CNC Pelvic Spine Main Frame (Truss Pocketed) | Al 7075-T651 Hard Anodized | 5-Axis CNC | ☐ |
| 2 | `PEL-102` | 2 | `ASM-100` | Telescoping Pelvic Width Arm (L/R, 16 mm) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 3 | `PEL-103` | 2 | `ASM-100` | Hip Actuator Mounting Flange Adapter (PCD 68) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 4 | `PEL-104` | 2 | `ASM-100` | Linear Guide Rail HIWIN HGR15R (L=244 mm) | Hardened Bearing Steel | Precision Ground | ☐ |
| 5 | `PEL-105` | 4 | `ASM-100` | Linear Guide Carriage Block HGW15CC | Alloy Steel + Seals | COTS | ☐ |
| 6 | `PEL-106` | 2 | `ASM-100` | Anodized Split-Clamp Width Locking Collar | Al 6061-T6 Teal Anod. | CNC Mill | ☐ |
| 7 | `PEL-107` | 2 | `ASM-100` | Indexed Spring Detent Plunger Ø6×28 | 17-4PH H900 SS | COTS | ☐ |
| 8 | `PEL-108` | 1 | `ASM-100` | Sculpted Rear Backpack Outer Shell (300×230×118) | UL 94 V-0 PC/ABS Med-White | Injection Mold | ☐ |
| 9 | `PEL-108B` | 1 | `ASM-100` | Quick-Swap Battery Bay Hatch Door (Tool-Free Latch) | UL 94 V-0 PC/ABS Med-White | Injection Mold | ☐ |
| 10 | `PEL-109` | 1 | `ASM-100` | Contoured Lumbar Inner Chassis Shell | UL 94 V-0 PC/ABS Charcoal | Injection Mold | ☐ |
| 11 | `PEL-110` | 1 | `ASM-100` | BLE RF-Transparent Top Window Bezel (nRF52840) | PC/ABS Unfilled Natural | Injection Mold | ☐ |
| 12 | `PEL-111` | 1 | `ASM-100` | Cyan Status LED Light-Pipe Diffuser Bar | PMMA Frosted Optical | Injection Mold | ☐ |
| 13 | `PEL-112` | 1 | `ASM-100` | Perimeter EPDM O-Ring Cord Ø2.15 mm | Shore 50A EPDM | Extruded Vulcanized | ☐ |
| 14 | `PEL-113` | 1 | `ASM-100` | Breathable Lumbar Ergonomic Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 15 | `PEL-114` | 1 | `ASM-100` | PelvicHub-8L Main Control PCB (136×96 mm, Populated) | 8L FR-4 TG170 2oz ENIG | SMT + THT | ☐ |
| 16 | `PEL-114B` | 1 | `ASM-100` | Exo-BMS-Charger-4L PCB (124×76 mm, BQ76952+BQ25756) | 4L FR-4 TG170 2oz ENIG | SMT + THT | ☐ |
| 17 | `PEL-114C` | 1 | `ASM-100` | 48V Busbar Power Distribution Block (Dual 30A Midi Fuse) | CuZn + UL 94 V-0 PA66 | CNC Busbar + Mold | ☐ |
| 18 | `PEL-115` | 1 | `ASM-100` | Quick-Swap 48 V 15S4P LiFePO4 Battery Cassette | UL 94 V-0 Shell (138×214×94) + 60× Cells | Pack Assembly | ☐ |
| 19 | `PEL-116` | 1 | `ASM-100` | IP67 E-Stop Mushroom Button Dual-NC | IEC 60947-5-5 | COTS | ☐ |
| 20 | `PEL-117` | 2 | `ASM-100` | M12 A/X-Coded Bulkhead Connector | IP67 Brass Nickel | COTS | ☐ |
| 21 | `PEL-118` | 2 | `ASM-100` | Panel-Mount Power Connector XT60E-M | Amass PA66 Gold 30A/60A | COTS | ☐ |
| 22 | `PEL-119` | 2 | `ASM-100` | Thermal Gap Pad 3.0 W/mK (2.0 mm) | Silicone Elastomer | Die-Cut | ☐ |
| 23 | `PEL-120` | 1 | `ASM-100` | U.FL Internal Flex Patch Antenna 2.44 GHz | FPC + Coax 1.13 mm | COTS | ☐ |
| 24 | `PEL-125` | 2 | `ASM-100` | Spotter Grab Handle + Internal Ti-6Al-4V Tie-Bar (L/R) | Ti-6Al-4V + TPU Grip Ø22 | CNC + Overmold | ☐ |
| 25 | `PEL-126` | 2 | `ASM-100` | Forged Overhead BWS Harness D-Ring Eye-Lug (L/R) | Ti-6Al-4V Grade 5 Forged | Forged + CNC | ☐ |
| 26 | `FST-P15` | 8 | `ASM-100` | ISO 4762 M6×25 Gr 12.9 Geomet SHCS + Nord-Lock X6 (Handles/BWS) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) + DIN 25201 | Cold Forged | ☐ |
| 27 | `FST-P01` | 12 | `ASM-100` | ISO 4762 M6×25 Grade 12.9 Geomet SHCS (Hip Flange PCD 68) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 28 | `FST-P02` | 12 | `ASM-100` | Nord-Lock X6 Wedge Washer Pair (M6) | DIN 25201 Delta Protekt | Stamped | ☐ |
| 29 | `FST-P03` | 4 | `ASM-100` | ISO 2338 Dowel Pin Ø4×12 m6 (Hip Locate) | 100Cr6 Hardened Steel | Ground | ☐ |
| 30 | `FST-P04` | 16 | `ASM-100` | ISO 4762 M4×12 Gr 12.9 Geomet SHCS (HGR15R Rail) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 31 | `FST-P05` | 16 | `ASM-100` | ISO 4762 M4×10 A4-80 SHCS (HGW15CC Carriage) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 32 | `FST-P06` | 4 | `ASM-100` | ISO 4762 M5×18 Gr 12.9 Geomet Pinch Bolt (Width Collar) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 33 | `FST-P06N` | 4 | `ASM-100` | DIN 985 M5 Nylock Nut (Width Collar) | A4-80 + PA Insert | Cold Forged | ☐ |
| 34 | `FST-P06W` | 4 | `ASM-100` | DIN 125 M5 Hardened Flat Washer (Width Collar) | 300HV Steel Zinc-Flake | Stamped | ☐ |
| 35 | `FST-P07` | 8 | `ASM-100` | Tapered Brass Heat-Set Insert M3×5.7 (Shell Front Flange) | C36000 Knurled Brass | Turned | ☐ |
| 36 | `FST-P08` | 8 | `ASM-100` | ISO 4762 M3×12 A4-80 SHCS (Shell Perimeter) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 37 | `FST-P09` | 8 | `ASM-100` | DIN 125 M3 Flat Washer SS (Shell Perimeter) | A4 Stainless | Stamped | ☐ |
| 38 | `FST-P10` | 4 | `ASM-100` | M3×8 Brass Hex Standoff F-F (PelvicHub 126×86) | Brass Nickel | Turned | ☐ |
| 39 | `FST-P11` | 4 | `ASM-100` | ISO 7380 M3×6 Button Head (PelvicHub) | A4 Stainless | Cold Forged | ☐ |
| 40 | `FST-P12` | 4 | `ASM-100` | ISO 7380 M2.5×8 SHCS (XT60E-M Flange) | A4 Stainless | Cold Forged | ☐ |
| 41 | `FST-P13` | 16 | `ASM-100` | Nord-Lock X4 Wedge Washer Pair (M4 HGR15R) | DIN 25201 | Stamped | ☐ |
| 42 | `FST-P14` | 2 | `ASM-100` | ISO 2338 Dowel Pin Ø3×10 (Poka-Yoke PCB) | 100Cr6 Hardened | Ground | ☐ |
| 43 | `QDD-201` | 6 | `ASM-200A` | Finned Main Stator Housing (Ø116/Ø26, 24 Fins) | Al 7075-T651 Hard Anod. | 5-Axis CNC | ☐ |
| 44 | `QDD-202` | 6 | `ASM-200A` | Sculpted Output Flange (PCD 52, 6 Pockets) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 45 | `QDD-203` | 6 | `ASM-200A` | CRB Outer Bearing Retainer Ring | Al 7075-T651 | CNC Turn | ☐ |
| 46 | `QDD-204` | 12 | `ASM-200A` | ROM Mechanical Hard-Stop Pin Ø6×14 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 47 | `QDD-205` | 6 | `ASM-200A` | RB8016 Outer Race Ring (ID80/OD110/W16) | SUJ2 / 52100 Steel | Precision Ground | ☐ |
| 48 | `QDD-206` | 6 | `ASM-200A` | RB8016 Inner Race Ring | SUJ2 / 52100 Steel | Precision Ground | ☐ |
| 49 | `QDD-207` | 96 | `ASM-200A` | Orthogonal Cylindrical Rollers Ø4.5×4.5 | SUJ2 Hardened HRC62 | Ground | ☐ |
| 50 | `QDD-208` | 96 | `ASM-200A` | Spacer Separator Blocks (PTFE/PEEK) | PEEK | Injection Mold | ☐ |
| 51 | `QDD-209` | 6 | `ASM-200A` | Rotary Lip Seal NBR (Ø78×Ø90×5) | NBR 70A | Molded | ☐ |
| 52 | `QDD-210` | 6 | `ASM-200A` | Ring Gear S1 Z=72 / Output Ring S2 Z=69 m=0.85 | 42CrMo4 Nitride HRC58 | Wire EDM / Shaping | ☐ |
| 53 | `QDD-211` | 6 | `ASM-200A` | Sun Gear S1 Z=36 m=0.85 (Ø26 Hollow Bore) | 20MnCr5 Case-Hardened | CNC Hob + Grind | ☐ |
| 54 | `QDD-212` | 18 | `ASM-200A` | Stepped Planet Gear S1 Z=18 / S2 Z=15 m=0.85 | 20MnCr5 Case-Hardened | CNC Hob + Grind | ☐ |
| 55 | `QDD-213` | 18 | `ASM-200A` | Hardened Planet Carrier Pin Ø6×12 | 100Cr6 HRC60 | Centerless Grind | ☐ |
| 56 | `QDD-214` | 18 | `ASM-200A` | Needle Roller Cage K6×9×8 | 52100 + PA66 Cage | COTS | ☐ |
| 57 | `QDD-215` | 6 | `ASM-200A` | Machined 3-Arm Planet Carrier Plate | Al 7075-T651 | 5-Axis CNC | ☐ |
| 58 | `QDD-216` | 36 | `ASM-200A` | Bronze Thrust Washer Ø6×Ø12×0.5 | CuSn8 Phosphor Bronze | Stamped | ☐ |
| 59 | `QDD-217` | 6 | `ASM-200A` | Laminated 18-Slot Stator Core | M235-35A Si-Steel 0.35mm | Stamped Stack | ☐ |
| 60 | `QDD-218` | 108 | `ASM-200A` | Copper Concentrated Stator Bobbin/Coil | MW35-C Enam. Cu Class H | CNC Wind | ☐ |
| 61 | `QDD-219` | 120 | `ASM-200A` | Halbach NdFeB Arc Magnet Segment (N52SH) | NdFeB N52SH NiCuNi | Sintered | ☐ |
| 62 | `QDD-220` | 6 | `ASM-200A` | Hollow Rotor Bell Shell (Ø82/Ø26) | 4140 Steel Zinc-Flake | CNC Turn | ☐ |
| 63 | `QDD-221` | 12 | `ASM-200A` | Thin-Section Ball Bearing 6806-2RS (30×42×7) | ISO 15 / 52100 | COTS | ☐ |
| 64 | `QDD-222` | 12 | `ASM-200A` | DIN 471 External Snap Ring 30 mm | 65Mn Spring Steel | Stamped | ☐ |
| 65 | `QDD-223` | 6 | `ASM-200A` | 48 V Nominal Holding Brake Stator + Coil (PWM 24V-eq Hold) | Steel + Class H Cu | Assembly | ☐ |
| 66 | `QDD-224` | 6 | `ASM-200A` | Slotted Sintered Friction Disc | Bronze-Matrix Composite | Sintered | ☐ |
| 67 | `QDD-225` | 36 | `ASM-200A` | Brake Compression Springs Ø4×8 | SWP-B Music Wire | Coiled | ☐ |
| 68 | `QDD-225B` | 6 | `ASM-200A` | Manual Power-Off Brake Release Cam Lever (Red) | Al 7075-T651 Red Anod. | CNC Mill | ☐ |
| 69 | `QDD-226` | 6 | `ASM-200A` | JointRing-6L Annular FOC PCB (Ø94/Ø26, Populated) | 6L FR-4 TG170 2oz ENIG | SMT | ☐ |
| 70 | `QDD-227` | 12 | `ASM-200A` | Dual Off-Axis Magnetic Encoder Ring | Bonded Ferrite + 304 | COTS | ☐ |
| 71 | `QDD-228` | 6 | `ASM-200A` | Slim Sculpted Outer Shroud (Ø110/Ø102, ≤48 mm stack) | UL 94 V-0 PC/ABS Med-White | Injection Mold | ☐ |
| 72 | `QDD-229` | 6 | `ASM-200A` | Anodized Cyan Status Bezel Ring | Al 6061-T6 Cyan Anod. | CNC Turn | ☐ |
| 73 | `QDD-230` | 6 | `ASM-200A` | Rear Shroud EPDM O-Ring Ø1.5 mm | Shore 50A EPDM | Molded | ☐ |
| 74 | `QDD-231` | 6 | `ASM-200A` | Thermal Interface Gap Pad (Ø84 Annular) | 3.5 W/mK Silicone | Die-Cut | ☐ |
| 75 | `FST-Q01` | 36 | `ASM-200A` | ISO 4762 M6×25 Gr 12.9 Geomet SHCS (Output PCD 52) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 76 | `FST-Q02` | 36 | `ASM-200A` | Nord-Lock X6 Wedge Washer Pair (M6) | DIN 25201 | Stamped | ☐ |
| 77 | `FST-Q03` | 12 | `ASM-200A` | ISO 2338 Dowel Pin Ø4×10 (Output Locate) | 100Cr6 Hardened | Ground | ☐ |
| 78 | `FST-Q04` | 48 | `ASM-200A` | ISO 4762 M4×12 Gr 12.9 Geomet SHCS (CRB Retainer) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 79 | `FST-Q04W` | 48 | `ASM-200A` | Nord-Lock X4 Wedge Washer Pair (M4 CRB Retainer) | DIN 25201 | Stamped | ☐ |
| 80 | `FST-Q05` | 36 | `ASM-200A` | ISO 4762 M3×14 A4-80 SHCS (Outer Shroud → Al 7075 Tap) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 81 | `FST-Q06W` | 36 | `ASM-200A` | DIN 125 M3 Flat Washer A4-80 (Outer Shroud) | A4 Stainless | Stamped | ☐ |
| 82 | `FST-Q07` | 24 | `ASM-200A` | M3×5 Brass Standoff (JointRing PCD 84) | Brass Nickel | Turned | ☐ |
| 83 | `FST-Q08` | 24 | `ASM-200A` | ISO 7380 M3×6 Button Head (PCB Mount) | A4 Stainless | Cold Forged | ☐ |
| 84 | `FST-Q09` | 24 | `ASM-200A` | ISO 4762 M4×14 Gr 12.9 Geomet (Rear Brake Mount) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 85 | `QDC-251` | 4 | `ASM-200B` | Compact Finned Housing (Ø96/Ø26) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 86 | `QDC-252` | 4 | `ASM-200B` | Compact Output Flange (PCD 42) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 87 | `QDC-253` | 4 | `ASM-200B` | Crossed Roller Bearing RB6013 (ID60/OD90/W13) | SUJ2 Steel | COTS | ☐ |
| 88 | `QDC-254` | 4 | `ASM-200B` | Compact 2-Stage 8:1 Planetary Sub-Kit | 20MnCr5 / 42CrMo4 | CNC Hob + Grind | ☐ |
| 89 | `QDC-255` | 4 | `ASM-200B` | Frameless Outrunner Stator+Rotor Pair | Si-Steel + Cu + N52SH | Assembly | ☐ |
| 90 | `QDC-256` | 4 | `ASM-200B` | JointRing-6L Compact FOC PCB | 6L FR-4 TG170 ENIG | SMT | ☐ |
| 91 | `QDC-257` | 4 | `ASM-200B` | Slim Compact PC/ABS Shroud + O-Ring | UL 94 V-0 PC/ABS + EPDM | Injection Mold | ☐ |
| 92 | `QDC-258` | 8 | `ASM-200B` | Compact ROM Hard-Stop Pin Ø5×10 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 93 | `GMB-271` | 2 | `ASM-200B` | Curved Hip Abd→Flex C-Yoke (L/R) | Al 7075-T651 Hard Anod. | 5-Axis CNC | ☐ |
| 94 | `GMB-272` | 2 | `ASM-200B` | Inline Hip Yaw Thigh Coupling Flange (L/R) | Al 7075-T651 Hard Anod. | 5-Axis CNC | ☐ |
| 95 | `GMB-273` | 2 | `ASM-200B` | Compact Ankle DF→Inv/Ev Cardan L-Arm (L/R) | Ti-6Al-4V Grade 5 | 5-Axis CNC | ☐ |
| 96 | `FST-C01` | 24 | `ASM-200B` | ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Flange PCD 42) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 97 | `FST-C02` | 8 | `ASM-200B` | ISO 2338 Dowel Pin Ø3×8 (Locate) | 100Cr6 Hardened | Ground | ☐ |
| 98 | `FST-C03` | 24 | `ASM-200B` | ISO 4762 M3×10 A4-80 SHCS (Cover) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 99 | `FST-C04` | 24 | `ASM-200B` | Nord-Lock X4 Wedge Washer Pair (M4) | DIN 25201 | Stamped | ☐ |
| 100 | `FST-G01` | 24 | `ASM-200B` | ISO 4762 M6×25 Gr 12.9 Geomet SHCS (GMB-271/272) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 101 | `FST-G02` | 24 | `ASM-200B` | Nord-Lock X6 Wedge Washer Pair (M6 Gimbal) | DIN 25201 | Stamped | ☐ |
| 102 | `FST-G03` | 8 | `ASM-200B` | ISO 2338 Dowel Pin Ø4×12 m6 (Hip Gimbal Locate) | 100Cr6 Hardened | Ground | ☐ |
| 103 | `FST-G04` | 12 | `ASM-200B` | ISO 4762 M4×16 Gr 12.9 Geomet SHCS (GMB-273 Ankle) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 104 | `FST-G05` | 12 | `ASM-200B` | Nord-Lock X4 Wedge Washer Pair (M4 Ankle Gimbal) | DIN 25201 | Stamped | ☐ |
| 105 | `FST-G06` | 4 | `ASM-200B` | ISO 2338 Dowel Pin Ø3×8 m6 (Ankle Gimbal Locate) | 100Cr6 Hardened | Ground | ☐ |
| 106 | `QDS-261` | 2 | `ASM-200C` | Subtalar 16-Fin Compact Housing (Ø68/Ø20) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 107 | `QDS-262` | 2 | `ASM-200C` | Subtalar Output Flange (PCD 42) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 108 | `QDS-263` | 2 | `ASM-200C` | Crossed Roller Bearing RB4010 (ID40/OD65/W10) | SUJ2 Steel | COTS | ☐ |
| 109 | `QDS-264` | 2 | `ASM-200C` | Subtalar 8:1 Planetary Sub-Kit | 20MnCr5 / 42CrMo4 | CNC Hob + Grind | ☐ |
| 110 | `QDS-265` | 2 | `ASM-200C` | Subtalar Frameless Outrunner Pair | Si-Steel + Cu + N52SH | Assembly | ☐ |
| 111 | `QDS-266` | 2 | `ASM-200C` | Compact Subtalar FOC PCB | 6L FR-4 TG170 ENIG | SMT | ☐ |
| 112 | `QDS-267` | 2 | `ASM-200C` | Subtalar PC/ABS Shroud + O-Ring | UL 94 V-0 PC/ABS + EPDM | Injection Mold | ☐ |
| 113 | `QDS-268` | 4 | `ASM-200C` | Subtalar ROM Hard-Stop Pin Ø4×8 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 114 | `FST-U01` | 12 | `ASM-200C` | ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Subtalar PCD 42) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 115 | `FST-U02` | 4 | `ASM-200C` | ISO 2338 Dowel Pin Ø3×8 (Subtalar Locate) | 100Cr6 Hardened | Ground | ☐ |
| 116 | `FST-U03` | 12 | `ASM-200C` | ISO 4762 M3×10 A4-80 SHCS (Subtalar Cover) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 117 | `FST-U04` | 12 | `ASM-200C` | Nord-Lock X4 Wedge Washer Pair (M4 Subtalar) | DIN 25201 | Stamped | ☐ |
| 118 | `THG-301` | 2 | `ASM-300` | CNC Hip-Mating Clevis Yoke (PCD 52) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 119 | `THG-302` | 2 | `ASM-300` | CNC Knee-Mating Clevis Yoke (PCD 68) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 120 | `THG-303` | 4 | `ASM-300` | G10/GFRP Galvanic Barrier Sleeve (0.5 mm) | FR-4 / G10 Epoxy-Glass | CNC Turn | ☐ |
| 121 | `THG-304` | 2 | `ASM-300` | Aero-Oval Outer Tube (36×28, w=3.2) | CFRP T700/Epoxy QI | Autoclave Wrap | ☐ |
| 122 | `THG-305` | 2 | `ASM-300` | Keyed Inner Slider (3.5 mm wall, Y-axis Holes) | Ti-6Al-4V Grade 5 | CNC Mill + Turn | ☐ |
| 123 | `THG-306` | 2 | `ASM-300` | Flush Side Cable Raceway Cover Plate | UL 94 V-0 PC/ABS | Injection Mold | ☐ |
| 124 | `THG-307` | 2 | `ASM-300` | Teal Anodized Split-Clamp Locking Collar | Al 7075-T651 Teal Anod. | 5-Axis CNC | ☐ |
| 125 | `THG-308` | 2 | `ASM-300` | Quick-Release Spring Detent Pin Ø6 | 17-4PH H900 SS | COTS | ☐ |
| 126 | `THG-309` | 2 | `ASM-300` | Ergonomic Cam-Lock Lever + Bushing | Al 6061-T6 + Brass Bush | CNC Mill | ☐ |
| 127 | `THG-310` | 2 | `ASM-300` | Contoured Thigh Cuff Shell (H=120, 200°) + ±15mm ICR Slider | PA12-CF30 (UL 94 V-0) | Injection Mold | ☐ |
| 128 | `THG-311` | 2 | `ASM-300` | Breathable Skin-Contact Liner Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 129 | `THG-312` | 2 | `ASM-300` | Cam-Lever Micro-Ratchet Ladder Strap | PA + SS Wire | COTS | ☐ |
| 130 | `FST-T01` | 4 | `ASM-300` | ISO 4762 M5×18 Gr 12.9 Geomet Pinch Bolt (Collar) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 131 | `FST-T02` | 4 | `ASM-300` | DIN 985 M5 Nylock Nut (Collar) | A4-80 + PA Insert | Cold Forged | ☐ |
| 132 | `FST-T03` | 12 | `ASM-300` | ISO 4762 M6×25 Gr 12.9 Geomet (Knee Rear Clevis PCD 68) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 133 | `FST-T03B` | 12 | `ASM-300` | Nord-Lock X6 Wedge Washer Pair (M6 Knee Clevis) | DIN 25201 | Stamped | ☐ |
| 134 | `FST-T04` | 4 | `ASM-300` | ISO 2338 Dowel Pin Ø4×12 (Knee Locate) | 100Cr6 Hardened | Ground | ☐ |
| 135 | `FST-T05` | 8 | `ASM-300` | ISO 4762 M4×14 A4-80 (Thigh Cuff Boss) | ISO 4762 A4-80 | Cold Forged | ☐ |
| 136 | `FST-T06` | 12 | `ASM-300` | ISO 7380 M3×6 Button Head (Cable Cover) | A4 Stainless | Cold Forged | ☐ |
| 137 | `FST-T07` | 8 | `ASM-300` | DIN 9021 M4 Wide Fender Washer A4-80 (PA12-CF Cuff) | A4 Stainless DIN 9021 | Stamped | ☐ |
| 138 | `FST-T08` | 8 | `ASM-300` | DIN 125 M5 Washer Hardened | 300HV Steel Zinc-Flake | Stamped | ☐ |
| 139 | `SHK-401` | 2 | `ASM-400` | CNC Knee-Mating Shank Clevis (PCD 52) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 140 | `SHK-402` | 2 | `ASM-400` | CNC Ankle Stirrup Clevis (PCD 42) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 141 | `SHK-403` | 4 | `ASM-400` | G10/GFRP Galvanic Barrier Sleeve (0.5 mm) | FR-4 / G10 Epoxy-Glass | CNC Turn | ☐ |
| 142 | `SHK-404` | 2 | `ASM-400` | Oval Shank Outer Tube (32×25, w=3.0) | CFRP T700/Epoxy QI | Autoclave Wrap | ☐ |
| 143 | `SHK-405` | 2 | `ASM-400` | Keyed Shank Inner Slider (3.5 mm wall, Y-axis Holes) | Ti-6Al-4V Grade 5 | CNC Mill + Turn | ☐ |
| 144 | `SHK-406` | 2 | `ASM-400` | Teal Anodized Split-Clamp Collar + Cam | Al 7075-T651 Teal Anod. | 5-Axis CNC | ☐ |
| 145 | `SHK-407` | 2 | `ASM-400` | Quick-Release Spring Detent Pin Ø6 | 17-4PH H900 SS | COTS | ☐ |
| 146 | `SHK-408` | 2 | `ASM-400` | Contoured Tibia Cuff (H=115, 200°, 35mm CPN clr) + ±15mm ICR | PA12-CF30 (UL 94 V-0) | Injection Mold | ☐ |
| 147 | `SHK-409` | 2 | `ASM-400` | Breathable Tibia Skin-Contact Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 148 | `SHK-410` | 8 | `ASM-400` | Snap-In Internal Cable Clip (PA66) | UL 94 V-0 PA66 | Injection Mold | ☐ |
| 149 | `FST-S01` | 12 | `ASM-400` | ISO 4762 M6×25 Gr 12.9 Geomet (Knee Output / Gimbal PCD 52) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 150 | `FST-S02` | 4 | `ASM-400` | ISO 4762 M5×18 Gr 12.9 Geomet (Split Collar) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 151 | `FST-S03` | 8 | `ASM-400` | ISO 4762 M4×14 A4-80 (Tibia Cuff) | ISO 4762 A4-80 | Cold Forged | ☐ |
| 152 | `FST-S04` | 4 | `ASM-400` | ISO 2338 Dowel Pin Ø4×10 (Upper Locate) | 100Cr6 Hardened | Ground | ☐ |
| 153 | `FST-S05` | 12 | `ASM-400` | Nord-Lock X6 Wedge Washer Pair (M6 Knee/Gimbal) | DIN 25201 | Stamped | ☐ |
| 154 | `FST-S06` | 8 | `ASM-400` | ISO 7380 M3×6 Button Head (Cable Clips) | A4 Stainless | Cold Forged | ☐ |
| 155 | `FST-S08` | 8 | `ASM-400` | DIN 985 M4 Nylock Nut (Tibia Cuff) | A4-80 + PA Insert | Cold Forged | ☐ |
| 156 | `FST-S09` | 8 | `ASM-400` | DIN 9021 M4 Wide Fender Washer A4-80 (Tibia Cuff) | A4 Stainless DIN 9021 | Stamped | ☐ |
| 157 | `FT-501` | 2 | `ASM-500` | CFRP T700 Leaf-Spring AFO Sole (275×100) | CFRP T700/Epoxy | Autoclave Cure | ☐ |
| 158 | `FT-502` | 2 | `ASM-500` | Ti-6Al-4V Coronal-Safe L-Yoke & Clevis (11/12/12.5 mm, 2×M6 @28) | Ti-6Al-4V Grade 5 | 5-Axis CNC | ☐ |
| 159 | `FT-503` | 4 | `ASM-500` | G10/GFRP Galvanic Shim Plate | FR-4 / G10 | Waterjet | ☐ |
| 160 | `FT-504` | 8 | `ASM-500` | Compact Shear-Beam Load-Cell Puck | 17-4PH + Strain Gauge | COTS | ☐ |
| 161 | `FT-505` | 2 | `ASM-500` | Sealed FootGRF-4L External IP67 Pod + PCB (88×48 mm) | 4L FR-4 + Al 6061 Pod | SMT + CNC | ☐ |
| 162 | `FT-506` | 2 | `ASM-500` | Rigid-Flex Sensor Strip to 4 Load Cells | Polyimide 2L Flex | Flex PCB | ☐ |
| 163 | `FT-507` | 2 | `ASM-500` | Anti-Slip Molded Rubber Sole Tread | NBR/EPDM 65A | Compression Mold | ☐ |
| 164 | `FT-508` | 16 | `ASM-500` | ISO 10642 M4×10 CSK Gr 10.9 Geomet (Load Cells) | ISO 10642 Gr 10.9 Geomet | Cold Forged | ☐ |
| 165 | `FT-509` | 12 | `ASM-500` | ISO 4762 M4×16 Gr 12.9 Geomet (Stirrup PCD 42) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 166 | `FT-510` | 4 | `ASM-500` | ISO 2338 Dowel Pin Ø3×8 (Stirrup Locate) | 100Cr6 Hardened | Ground | ☐ |
| 167 | `FST-F01` | 8 | `ASM-500` | ISO 4762 M6×20 Gr 12.9 Geomet (L-Yoke → Heel Chassis) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 168 | `FST-F02` | 8 | `ASM-500` | DIN 985 M6 Nylock Nut / Ti Backing Bar (Heel Yoke) | A4-80 + PA Insert | Cold Forged | ☐ |
| 169 | `FST-F03` | 4 | `ASM-500` | ISO 4762 M6×30 Gr 12.9 Geomet (Height Adjuster) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 170 | `FST-F03W` | 4 | `ASM-500` | Nord-Lock X6 Wedge Washer Pair (M6 Height Adjuster) | DIN 25201 | Stamped | ☐ |
| 171 | `FST-F04` | 8 | `ASM-500` | ISO 10642 M4×10 CSK Gr 10.9 Geomet (Forefoot Rail) | ISO 10642 Gr 10.9 Geomet | Cold Forged | ☐ |
| 172 | `CRU-601` | 2 | `ASM-600` | Carbon Crutch Telescoping Shaft | CFRP T700 | Pultruded | ☐ |
| 173 | `CRU-602` | 2 | `ASM-600` | Ergonomic Molded Handle + CrutchUI-2L PCB | UL 94 V-0 PC/ABS + 2L PCB | Injection Mold | ☐ |
| 174 | `CRU-603` | 2 | `ASM-600` | Rubber Anti-Slip Crutch Tip Ø22 | EPDM 70A | Molded | ☐ |
| 175 | `HRN-604` | 12 | `ASM-600` | High-Flex Silicone 48V + EtherCAT Trunk | Silicone Shielded 200°C | Harness Cut/Crimp | ☐ |
| 176 | `HRN-605` | 12 | `ASM-600` | IP67 Braided Cable Gland PG7/M12 | PA66 + EPDM | COTS | ☐ |
| 177 | `HRN-606` | 48 | `ASM-600` | Shielded Ferrule / Heat-Shrink Boot Kit | Sn-Cu + Dual-Wall PO | COTS | ☐ |
| 178 | `HRN-607` | 32 | `ASM-600` | Captive Tie-Mount & Spiral Wrap Clips | UL 94 V-0 PA66 | Injection Mold | ☐ |
| 179 | `FST-M01` | 24 | `ASM-600` | Spare ISO 4762 M3/M4/M5/M6 Geomet + DIN 985 M4/M5/M6 Nylock Pack | Gr 12.9 Geomet & A4-80 Assort. | Kitted | ☐ |
| 180 | `FST-M02` | 24 | `ASM-600` | Spare Nord-Lock X4/X6 Wedge Washer Assort. | DIN 25201 | Kitted | ☐ |
| 181 | `QDD-232` | 24 | `ASM-200A` | Bearing Preload Shim Ø78×Ø84×0.1 | 304 Stainless Foil | Laser Cut | ☐ |
| 182 | `QDD-233` | 36 | `ASM-200A` | ISO 4762 M3×8 Gr 12.9 Geomet (Stator Clamp) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 183 | `QDD-234` | 36 | `ASM-200A` | Nord-Lock X3 Wedge Washer (M3) | DIN 25201 | Stamped | ☐ |
| 184 | `QDD-235` | 12 | `ASM-200A` | Encoder Dust Shield Seal Ø30×Ø42×1.0 | PTFE / FKM | Stamped | ☐ |
| 185 | `QDD-236` | 12 | `ASM-200A` | Through-Bore Silicone Grommet Ø26 | Silicone 50A | Molded | ☐ |
| 186 | `QDC-259` | 16 | `ASM-200B` | M3×5 Brass Standoff (JointRing PCD 84) | Brass Nickel | Turned | ☐ |
| 187 | `QDC-260` | 16 | `ASM-200B` | ISO 7380 M3×6 Button Head (Compact PCB) | A4 Stainless | Cold Forged | ☐ |
| 188 | `QDC-261` | 8 | `ASM-200B` | DIN 471 External Snap Ring 24 mm | 65Mn Spring Steel | Stamped | ☐ |
| 189 | `QDC-262` | 8 | `ASM-200B` | Through-Bore Silicone Grommet Ø22 | Silicone 50A | Molded | ☐ |
| 190 | `PEL-121` | 8 | `ASM-100` | ISO 4762 M4×10 Gr 12.9 Geomet (Battery Latch) | ISO 4762 Gr 12.9 Geomet (ISO 10683 Zinc-Flake) | Cold Forged | ☐ |
| 191 | `PEL-122` | 8 | `ASM-100` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |
| 192 | `PEL-123` | 4 | `ASM-100` | Captive Quarter-Turn Cam Fastener | 316 SS / Spring | COTS | ☐ |
| 193 | `PEL-124` | 16 | `ASM-100` | Adhesive Cable Anchor Tie Base | UL 94 V-0 PA66 | COTS | ☐ |
| 194 | `PEL-127` | 2 | `ASM-100` | IP54 Splash-Labyrinth Baffle + ePTFE Vent | Al 6061 + ePTFE Membrane | CNC + Die-Cut | ☐ |
| 195 | `PEL-128` | 1 | `ASM-100` | Battery-to-Lumbar Ceramic-Mica Thermal Barrier | 1.5 mm Mica Composite | Waterjet | ☐ |
| 196 | `PEL-129` | 1 | `ASM-100` | Directed Rear-Bottom Pressure-Relief Vent Cap | EPDM + Al 6061 | CNC + Mold | ☐ |
| 197 | `THG-313` | 2 | `ASM-300` | In-Cuff FSR Preload Pad + Buckle Microswitch | Silicone + PCB + Sw | Assembly | ☐ |
| 198 | `SHK-411` | 2 | `ASM-400` | In-Cuff FSR Preload Pad + Buckle Microswitch | Silicone + PCB + Sw | Assembly | ☐ |
| 199 | `FT-504B` | 8 | `ASM-500` | Ti-6Al-4V Load-Cell Overload Stopper Ring (0.25 mm) | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 200 | `FT-512` | 2 | `ASM-500` | In-Shoe Heel-Cup Seated Pressure Sensor (1.5 kPa) | Silicone FSR Pod | Assembly | ☐ |
| 201 | `FST-T09` | 8 | `ASM-300` | DIN 985 M4 Nylock Nut (Cuff Clamp) | A4-80 + PA | Cold Forged | ☐ |
| 202 | `FST-S07` | 4 | `ASM-400` | DIN 985 M5 Nylock Nut (Collar) | A4-80 + PA | Cold Forged | ☐ |
| 203 | `FT-511` | 28 | `ASM-500` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |

## 5. 단계별 조립 작업지시서 (Step-by-Step Work Instructions)

### EX-01 — 골반 척추 메인 프레임 및 HGR15R 폭조절 리니어 레일 조립 
- **모듈:** `ASM-100` | **선행 단계:** 없음 (시작) | **예상 시간:** `35 min`
- **사용 부품 (7 PNs, 15 pcs):**
  - `PEL-101` × **1** — CNC Pelvic Spine Main Frame (Truss Pocketed)
  - `PEL-102` × **2** — Telescoping Pelvic Width Arm (L/R, 16 mm)
  - `PEL-103` × **2** — Hip Actuator Mounting Flange Adapter (PCD 68)
  - `PEL-104` × **2** — Linear Guide Rail HIWIN HGR15R (L=244 mm)
  - `PEL-105` × **4** — Linear Guide Carriage Block HGW15CC
  - `PEL-106` × **2** — Anodized Split-Clamp Width Locking Collar
  - `PEL-107` × **2** — Indexed Spring Detent Plunger Ø6×28
- **공구/치구:** 토크 렌치 M4 (4.90 N·m) / M6 (16.60 N·m); Nord-Lock X4/X6 와셔 & Loctite 243; 다이얼 게이지 (평행도 0.03 mm)
- **토크 / 풀림방지:**
  - J-PEL-RAIL (HGR15R Rails, M4×12 Geomet): `M4` × 16 → **`4.90 N·m`** (Dry Nord-Lock X4)
  - J-PEL-HIP (Width Arm Flange PCD 68, M6×25 Geomet): `M6` × 12 → **`16.60 N·m`** (Dry Nord-Lock X6 (no wet Loctite over-torque))
- **Poka-Yoke (오조립 방지):** 좌/우 HGR15R 레일(PEL-104)의 기준면 마킹을 척추 프레임(PEL-101) 홈에 밀착 후 4개 HGW15CC 블록 슬라이드 유격 확인.
- **⚠ 안전 주의:** M6 12.9 볼트 체결 시 30%→70%→100% 대각선 체결 및 토크 페인트 마킹 필수.
- **QC 합격 기준:** 폭조절 스프링 플런저(PEL-107) 전 구간 걸림·해제 및 155–190 cm 호환 스트로크 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-02 — 골반 IP54 쉘 황동 인서트·EPDM O-링·BLE 6.0 RF 창 장착 
- **모듈:** `ASM-100` | **선행 단계:** `EX-01` | **예상 시간:** `20 min`
- **사용 부품 (7 PNs, 7 pcs):**
  - `PEL-108` × **1** — Sculpted Rear Backpack Outer Shell (300×230×118)
  - `PEL-108B` × **1** — Quick-Swap Battery Bay Hatch Door (Tool-Free Latch)
  - `PEL-109` × **1** — Contoured Lumbar Inner Chassis Shell
  - `PEL-110` × **1** — BLE RF-Transparent Top Window Bezel (nRF52840)
  - `PEL-111` × **1** — Cyan Status LED Light-Pipe Diffuser Bar
  - `PEL-112` × **1** — Perimeter EPDM O-Ring Cord Ø2.15 mm
  - `PEL-113` × **1** — Breathable Lumbar Ergonomic Pad
- **공구/치구:** 황동 인서트 프레스 (230 °C); Dow Corning 111 실리콘 구리스
- **Poka-Yoke (오조립 방지):** BLE 6.0 RF 투명창 베젤(PEL-110)이 상단 U.FL 안테나 위치와 일치하도록 장착.
- **⚠ 안전 주의:** EPDM O-링(PEL-112) 과도 윤활·꼬임 금지.
- **QC 합격 기준:** ISO 10993 요추 패드(PEL-113) 부착력 및 라이트파이프(PEL-111) 균일 안착 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-03 — PelvicHub-8L 메인보드 PCBA·E-Stop·M12/XT60E 커넥터 장착 (ESD 필수) `ESD`
- **모듈:** `ASM-100` | **선행 단계:** `EX-02` | **예상 시간:** `28 min`
- **사용 부품 (9 PNs, 27 pcs):**
  - `PEL-114` × **1** — PelvicHub-8L Main Control PCB (136×96 mm, Populated)
  - `PEL-114B` × **1** — Exo-BMS-Charger-4L PCB (124×76 mm, BQ76952+BQ25756)
  - `PEL-114C` × **1** — 48V Busbar Power Distribution Block (Dual 30A Midi Fuse)
  - `PEL-116` × **1** — IP67 E-Stop Mushroom Button Dual-NC
  - `PEL-117` × **2** — M12 A/X-Coded Bulkhead Connector
  - `PEL-118` × **2** — Panel-Mount Power Connector XT60E-M
  - `PEL-119` × **2** — Thermal Gap Pad 3.0 W/mK (2.0 mm)
  - `PEL-120` × **1** — U.FL Internal Flex Patch Antenna 2.44 GHz
  - `PEL-124` × **16** — Adhesive Cable Anchor Tie Base
- **공구/치구:** ESD 접지 매트 & 손목 스트랩 (0.75–35 MΩ); 이오나이저 & DMM; 토크 드라이버 M3 (0.7 N·m)
- **토크 / 풀림방지:**
  - PelvicHub-8L & Connectors: `M3` × 12 → **`0.70 N·m`** (Brass insert + EPDM preload)
- **Poka-Yoke (오조립 방지):** 2.0 mm 써멀 갭패드(PEL-119) 이형지 양면 제거 후 알루미늄 방열면에 기포 없이 밀착.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: PelvicHub-8L(8층, STM32H7+LAN9252) 취급 시 스트랩 착용 및 모서리 파지.
- **⚠ 안전 주의:** 배터리 카세트(PEL-115)는 EX-15 이전 절대 삽입 금지!
- **QC 합격 기준:** IP67 듀얼-NC E-Stop(PEL-116) 눌림/회전 복귀 접촉저항 확인(< 0.1 Ω).
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-04 — 골반 모듈 ISO 체결구 및 쉘 마감 토크 검수 
- **모듈:** `ASM-100` | **선행 단계:** `EX-03` | **예상 시간:** `20 min`
- **사용 부품 (25 PNs, 162 pcs):**
  - `PEL-125` × **2** — Spotter Grab Handle + Internal Ti-6Al-4V Tie-Bar (L/R)
  - `PEL-126` × **2** — Forged Overhead BWS Harness D-Ring Eye-Lug (L/R)
  - `FST-P15` × **8** — ISO 4762 M6×25 Gr 12.9 Geomet SHCS + Nord-Lock X6 (Handles/BWS)
  - `FST-P01` × **12** — ISO 4762 M6×25 Grade 12.9 Geomet SHCS (Hip Flange PCD 68)
  - `FST-P02` × **12** — Nord-Lock X6 Wedge Washer Pair (M6)
  - `FST-P03` × **4** — ISO 2338 Dowel Pin Ø4×12 m6 (Hip Locate)
  - `FST-P04` × **16** — ISO 4762 M4×12 Gr 12.9 Geomet SHCS (HGR15R Rail)
  - `FST-P05` × **16** — ISO 4762 M4×10 A4-80 SHCS (HGW15CC Carriage)
  - `FST-P06` × **4** — ISO 4762 M5×18 Gr 12.9 Geomet Pinch Bolt (Width Collar)
  - `FST-P06N` × **4** — DIN 985 M5 Nylock Nut (Width Collar)
  - `FST-P06W` × **4** — DIN 125 M5 Hardened Flat Washer (Width Collar)
  - `FST-P07` × **8** — Tapered Brass Heat-Set Insert M3×5.7 (Shell Front Flange)
  - `FST-P08` × **8** — ISO 4762 M3×12 A4-80 SHCS (Shell Perimeter)
  - `FST-P09` × **8** — DIN 125 M3 Flat Washer SS (Shell Perimeter)
  - `FST-P10` × **4** — M3×8 Brass Hex Standoff F-F (PelvicHub 126×86)
  - `FST-P11` × **4** — ISO 7380 M3×6 Button Head (PelvicHub)
  - `FST-P12` × **4** — ISO 7380 M2.5×8 SHCS (XT60E-M Flange)
  - `FST-P13` × **16** — Nord-Lock X4 Wedge Washer Pair (M4 HGR15R)
  - `FST-P14` × **2** — ISO 2338 Dowel Pin Ø3×10 (Poka-Yoke PCB)
  - `PEL-121` × **8** — ISO 4762 M4×10 Gr 12.9 Geomet (Battery Latch)
  - `PEL-122` × **8** — Nord-Lock X4 Wedge Washer (M4)
  - `PEL-123` × **4** — Captive Quarter-Turn Cam Fastener
  - `PEL-127` × **2** — IP54 Splash-Labyrinth Baffle + ePTFE Vent
  - `PEL-128` × **1** — Battery-to-Lumbar Ceramic-Mica Thermal Barrier
  - `PEL-129` × **1** — Directed Rear-Bottom Pressure-Relief Vent Cap
- **공구/치구:** 토크 드라이버 M3 (0.7 / 1.5 N·m); 토크 페인트 마킹 펜
- **토크 / 풀림방지:**
  - J-PEL-SHL (IP54 Shell, M3×12): `M3` × 8 → **`0.70 N·m`** (Brass insert (front flange) + DIN 125 M3)
- **Poka-Yoke (오조립 방지):** 17종 골반 체결구 키트 전량 수량 대조 및 여분 0개 원칙 확인.
- **⚠ 안전 주의:** 브라스 인서트 파손 방지를 위해 0.7 N·m 초과 체결 금지.
- **QC 합격 기준:** 골반 어셈블리 IP54 심(seam) 균일 밀착 및 증표 마킹 완료.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-05 — 고관절/슬관절 QDD (6축) 하우징·ROM 하드스톱·교차롤러 베어링 조립 
- **모듈:** `ASM-200A` | **선행 단계:** 없음 (시작) | **예상 시간:** `45 min`
- **사용 부품 (11 PNs, 276 pcs):**
  - `QDD-201` × **6** — Finned Main Stator Housing (Ø116/Ø26, 24 Fins)
  - `QDD-202` × **6** — Sculpted Output Flange (PCD 52, 6 Pockets)
  - `QDD-203` × **6** — CRB Outer Bearing Retainer Ring
  - `QDD-204` × **12** — ROM Mechanical Hard-Stop Pin Ø6×14
  - `QDD-205` × **6** — RB8016 Outer Race Ring (ID80/OD110/W16)
  - `QDD-206` × **6** — RB8016 Inner Race Ring
  - `QDD-207` × **96** — Orthogonal Cylindrical Rollers Ø4.5×4.5
  - `QDD-208` × **96** — Spacer Separator Blocks (PTFE/PEEK)
  - `QDD-209` × **6** — Rotary Lip Seal NBR (Ø78×Ø90×5)
  - `QDD-232` × **24** — Bearing Preload Shim Ø78×Ø84×0.1
  - `QDD-235` × **12** — Encoder Dust Shield Seal Ø30×Ø42×1.0
- **공구/치구:** 베어링 프레스 & DTI 다이얼 게이지; 토크 렌치 M4 (4.9 N·m); 99% IPA & MoS2 / 합성 구리스
- **토크 / 풀림방지:**
  - J-QDD-CRB (CRB Retainer ×6, M4×12 Geomet): `M4` × 48 → **`4.90 N·m`** (Dry Nord-Lock X4 (star pattern))
- **Poka-Yoke (오조립 방지):** IEC 80601 ROM 기계식 하드스톱 핀(QDD-204, Ø6×14) 12개 모두 전량 장착 확인.
- **⚠ 안전 주의:** 립씰(QDD-209, Ø78×Ø90×5) 장착 시 샤프트 엣지에 립이 뒤집히지 않도록 가이드 콘 사용.
- **QC 합격 기준:** CRB 런아웃 < 0.005 mm 및 하드스톱 대칭 각도 실측 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-06 — QDD Wolfrom 23.0:1 복합 유성감속기·18슬롯 스테이터·Halbach 로터·48V/PWM 브레이크 
- **모듈:** `ASM-200A` | **선행 단계:** `EX-05` | **예상 시간:** `60 min`
- **사용 부품 (17 PNs, 426 pcs):**
  - `QDD-210` × **6** — Ring Gear S1 Z=72 / Output Ring S2 Z=69 m=0.85
  - `QDD-211` × **6** — Sun Gear S1 Z=36 m=0.85 (Ø26 Hollow Bore)
  - `QDD-212` × **18** — Stepped Planet Gear S1 Z=18 / S2 Z=15 m=0.85
  - `QDD-213` × **18** — Hardened Planet Carrier Pin Ø6×12
  - `QDD-214` × **18** — Needle Roller Cage K6×9×8
  - `QDD-215` × **6** — Machined 3-Arm Planet Carrier Plate
  - `QDD-216` × **36** — Bronze Thrust Washer Ø6×Ø12×0.5
  - `QDD-217` × **6** — Laminated 18-Slot Stator Core
  - `QDD-218` × **108** — Copper Concentrated Stator Bobbin/Coil
  - `QDD-219` × **120** — Halbach NdFeB Arc Magnet Segment (N52SH)
  - `QDD-220` × **6** — Hollow Rotor Bell Shell (Ø82/Ø26)
  - `QDD-221` × **12** — Thin-Section Ball Bearing 6806-2RS (30×42×7)
  - `QDD-222` × **12** — DIN 471 External Snap Ring 30 mm
  - `QDD-223` × **6** — 48 V Nominal Holding Brake Stator + Coil (PWM 24V-eq Hold)
  - `QDD-224` × **6** — Slotted Sintered Friction Disc
  - `QDD-225` × **36** — Brake Compression Springs Ø4×8
  - `QDD-225B` × **6** — Manual Power-Off Brake Release Cam Lever (Red)
- **공구/치구:** 비자성 Halbach 자석 조립 지그; 내절단 장갑 & 보안경; LCR 미터 & 48 V / 24V-eq PWM 브레이크 시험기
- **Poka-Yoke (오조립 방지):** Halbach 자석(QDD-219, 120개) 극성 화살표 검수 및 48V 풀인 / 50% PWM 24V-eq 홀딩 브레이크(QDD-223) 코일 에어갭 검수.
- **⚠ 안전 주의:** N52SH 고자력 협착 위험! 강자성 공구 30 cm 이격 및 보호장구 착용 필수.
- **QC 합격 기준:** 3상 저항 균형(±5%), 무전원 시 전자 브레이크 즉시 잠김 및 48V 80ms 풀인 후 PWM 홀딩 해제.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-07 — JointRing-6L 링형 FOC 드라이버 PCBA·듀얼 엔코더·슈라우드 (ESD 필수) `ESD`
- **모듈:** `ASM-200A` | **선행 단계:** `EX-06` | **예상 시간:** `40 min`
- **사용 부품 (19 PNs, 450 pcs):**
  - `QDD-226` × **6** — JointRing-6L Annular FOC PCB (Ø94/Ø26, Populated)
  - `QDD-227` × **12** — Dual Off-Axis Magnetic Encoder Ring
  - `QDD-228` × **6** — Slim Sculpted Outer Shroud (Ø110/Ø102, ≤48 mm stack)
  - `QDD-229` × **6** — Anodized Cyan Status Bezel Ring
  - `QDD-230` × **6** — Rear Shroud EPDM O-Ring Ø1.5 mm
  - `QDD-231` × **6** — Thermal Interface Gap Pad (Ø84 Annular)
  - `FST-Q01` × **36** — ISO 4762 M6×25 Gr 12.9 Geomet SHCS (Output PCD 52)
  - `FST-Q02` × **36** — Nord-Lock X6 Wedge Washer Pair (M6)
  - `FST-Q03` × **12** — ISO 2338 Dowel Pin Ø4×10 (Output Locate)
  - `FST-Q04` × **48** — ISO 4762 M4×12 Gr 12.9 Geomet SHCS (CRB Retainer)
  - `FST-Q04W` × **48** — Nord-Lock X4 Wedge Washer Pair (M4 CRB Retainer)
  - `FST-Q05` × **36** — ISO 4762 M3×14 A4-80 SHCS (Outer Shroud → Al 7075 Tap)
  - `FST-Q06W` × **36** — DIN 125 M3 Flat Washer A4-80 (Outer Shroud)
  - `FST-Q07` × **24** — M3×5 Brass Standoff (JointRing PCD 84)
  - `FST-Q08` × **24** — ISO 7380 M3×6 Button Head (PCB Mount)
  - `FST-Q09` × **24** — ISO 4762 M4×14 Gr 12.9 Geomet (Rear Brake Mount)
  - `QDD-233` × **36** — ISO 4762 M3×8 Gr 12.9 Geomet (Stator Clamp)
  - `QDD-234` × **36** — Nord-Lock X3 Wedge Washer (M3)
  - `QDD-236` × **12** — Through-Bore Silicone Grommet Ø26
- **공구/치구:** ESD 접지 매트 & 손목 스트랩; 토크 드라이버 M3 (0.7 N·m) / M6 (16.60 N·m); DMM (MOSFET/전원 단락 체크)
- **토크 / 풀림방지:**
  - J-QDD-COV (Outer Shroud ×6, M3×14 → Al 7075): `M3` × 36 → **`0.85 N·m`** (DIN 125 M3 + EPDM preload (direct Al tap))
  - J-QDD-OUT (Output Flange ×6, M6×25 Geomet): `M6` × 36 → **`16.60 N·m`** (Dry Nord-Lock X6 + 2× Ø4 Dowel)
- **Poka-Yoke (오조립 방지):** 관통 중공 실리콘 그로밋(QDD-236, Ø26)을 먼저 끼우고 Ø94 JointRing-6L PCB를 M3 스탠드오프(PCD 84)에 정렬.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: 6층 JointRing-6L FOC 보드(QDD-226) 장착 시 ESD 제어 필수.
- **QC 합격 기준:** 듀얼 오프축 엔코더(QDD-227) 동심도 확인 및 DMM 48V↔GND 단락 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-08 — 발목/보조 QDC (6축) 하우징·베어링·감속기·모터 기계 조립 
- **모듈:** `ASM-200B / ASM-200C` | **선행 단계:** 없음 (시작) | **예상 시간:** `35 min`
- **사용 부품 (16 PNs, 56 pcs):**
  - `QDC-251` × **4** — Compact Finned Housing (Ø96/Ø26)
  - `QDC-252` × **4** — Compact Output Flange (PCD 42)
  - `QDC-253` × **4** — Crossed Roller Bearing RB6013 (ID60/OD90/W13)
  - `QDC-254` × **4** — Compact 2-Stage 8:1 Planetary Sub-Kit
  - `QDC-255` × **4** — Frameless Outrunner Stator+Rotor Pair
  - `QDC-258` × **8** — Compact ROM Hard-Stop Pin Ø5×10
  - `GMB-271` × **2** — Curved Hip Abd→Flex C-Yoke (L/R)
  - `GMB-272` × **2** — Inline Hip Yaw Thigh Coupling Flange (L/R)
  - `GMB-273` × **2** — Compact Ankle DF→Inv/Ev Cardan L-Arm (L/R)
  - `QDS-261` × **2** — Subtalar 16-Fin Compact Housing (Ø68/Ø20)
  - `QDS-262` × **2** — Subtalar Output Flange (PCD 42)
  - `QDS-263` × **2** — Crossed Roller Bearing RB4010 (ID40/OD65/W10)
  - `QDS-264` × **2** — Subtalar 8:1 Planetary Sub-Kit
  - `QDS-265` × **2** — Subtalar Frameless Outrunner Pair
  - `QDS-268` × **4** — Subtalar ROM Hard-Stop Pin Ø4×8
  - `QDC-262` × **8** — Through-Bore Silicone Grommet Ø22
- **공구/치구:** 베어링 프레스 & 내절단 장갑; MoS2 구리스 & LCR 미터
- **Poka-Yoke (오조립 방지):** 소형 ROM 하드스톱 핀(QDC-258, Ø5×10) 12개 누락 여부 육안 검수.
- **⚠ 안전 주의:** 프레임리스 스테이터/로터(QDC-255) 합체 시 손가락 끼임 주의.
- **QC 합격 기준:** 무부하 3회전 원활 작동 및 중공 그로밋(QDC-262) 밀착 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-09 — JointRing-6L 소형 FOC PCBA·슈라우드·체결구 조립 (ESD 필수) `ESD`
- **모듈:** `ASM-200B / ASM-200C` | **선행 단계:** `EX-08` | **예상 시간:** `28 min`
- **사용 부품 (21 PNs, 256 pcs):**
  - `QDC-256` × **4** — JointRing-6L Compact FOC PCB
  - `QDC-257` × **4** — Slim Compact PC/ABS Shroud + O-Ring
  - `FST-C01` × **24** — ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Flange PCD 42)
  - `FST-C02` × **8** — ISO 2338 Dowel Pin Ø3×8 (Locate)
  - `FST-C03` × **24** — ISO 4762 M3×10 A4-80 SHCS (Cover)
  - `FST-C04` × **24** — Nord-Lock X4 Wedge Washer Pair (M4)
  - `FST-G01` × **24** — ISO 4762 M6×25 Gr 12.9 Geomet SHCS (GMB-271/272)
  - `FST-G02` × **24** — Nord-Lock X6 Wedge Washer Pair (M6 Gimbal)
  - `FST-G03` × **8** — ISO 2338 Dowel Pin Ø4×12 m6 (Hip Gimbal Locate)
  - `FST-G04` × **12** — ISO 4762 M4×16 Gr 12.9 Geomet SHCS (GMB-273 Ankle)
  - `FST-G05` × **12** — Nord-Lock X4 Wedge Washer Pair (M4 Ankle Gimbal)
  - `FST-G06` × **4** — ISO 2338 Dowel Pin Ø3×8 m6 (Ankle Gimbal Locate)
  - `QDS-266` × **2** — Compact Subtalar FOC PCB
  - `QDS-267` × **2** — Subtalar PC/ABS Shroud + O-Ring
  - `FST-U01` × **12** — ISO 4762 M4×16 Gr 12.9 Geomet SHCS (Subtalar PCD 42)
  - `FST-U02` × **4** — ISO 2338 Dowel Pin Ø3×8 (Subtalar Locate)
  - `FST-U03` × **12** — ISO 4762 M3×10 A4-80 SHCS (Subtalar Cover)
  - `FST-U04` × **12** — Nord-Lock X4 Wedge Washer Pair (M4 Subtalar)
  - `QDC-259` × **16** — M3×5 Brass Standoff (JointRing PCD 84)
  - `QDC-260` × **16** — ISO 7380 M3×6 Button Head (Compact PCB)
  - `QDC-261` × **8** — DIN 471 External Snap Ring 24 mm
- **공구/치구:** ESD 접지 손목 스트랩 & 매트; 토크 드라이버 M3 (0.7 N·m) / M4 (4.9 N·m)
- **토크 / 풀림방지:**
  - Compact QDC Shroud (M3×10, Hex 2.5): `M3` × 36 → **`0.70 N·m`** (EPDM O-ring preload)
  - Compact QDC Flange (M4×16 Geomet): `M4` × 12 → **`4.90 N·m`** (Dry Nord-Lock X4 + 2× Ø3 Dowel)
- **Poka-Yoke (오조립 방지):** Ø22 관통 배선 경로가 엔코더/MOSFET 엣지에 간섭되지 않도록 실리콘 그로밋으로 중심 유지.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: JointRing-6L 소형 FOC 보드(QDC-256) ESD 보호.
- **QC 합격 기준:** DMM 전원선 단락 없음 및 6축 외관 마킹 완료.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-10 — G10/GFRP 갈바닉 절연 슬리브/심 전량 선행 장착 (CFRP 체결 전 필수) `G10-ISOLATION`
- **모듈:** `ASM-300/400/500` | **선행 단계:** 없음 (시작) | **예상 시간:** `12 min`
- **사용 부품 (3 PNs, 12 pcs):**
  - `THG-303` × **4** — G10/GFRP Galvanic Barrier Sleeve (0.5 mm)
  - `SHK-403` × **4** — G10/GFRP Galvanic Barrier Sleeve (0.5 mm)
  - `FT-503` × **4** — G10/GFRP Galvanic Shim Plate
- **공구/치구:** 99% IPA 무진 와이퍼; DMM (절연저항 > 1 MΩ)
- **Poka-Yoke (오조립 방지):** 허벅지(THG-303)·종아리(SHK-403) 0.5 mm 슬리브 8개와 발목 AFO 심(FT-503) 4개 전량 분리 배치 확인.
- **⚠ 안전 주의:** 카본(CFRP)↔알루미늄/티타늄 직결 금지(갈바닉 부식 차단 필수).
- **QC 합격 기준:** DMM 전도 없음(> 1 MΩ) 및 슬리브/심 손상 없음 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-11 — 허벅지 텔레스코프 CFRP 스트럿·스플릿 클램프·캠-래칫 커프 조립 `CFRP-CHECK`
- **모듈:** `ASM-300` | **선행 단계:** `EX-07`, `EX-10` | **예상 시간:** `25 min`
- **사용 부품 (22 PNs, 104 pcs):**
  - `THG-301` × **2** — CNC Hip-Mating Clevis Yoke (PCD 52)
  - `THG-302` × **2** — CNC Knee-Mating Clevis Yoke (PCD 68)
  - `THG-304` × **2** — Aero-Oval Outer Tube (36×28, w=3.2)
  - `THG-305` × **2** — Keyed Inner Slider (3.5 mm wall, Y-axis Holes)
  - `THG-306` × **2** — Flush Side Cable Raceway Cover Plate
  - `THG-307` × **2** — Teal Anodized Split-Clamp Locking Collar
  - `THG-308` × **2** — Quick-Release Spring Detent Pin Ø6
  - `THG-309` × **2** — Ergonomic Cam-Lock Lever + Bushing
  - `THG-310` × **2** — Contoured Thigh Cuff Shell (H=120, 200°) + ±15mm ICR Slider
  - `THG-311` × **2** — Breathable Skin-Contact Liner Pad
  - `THG-312` × **2** — Cam-Lever Micro-Ratchet Ladder Strap
  - `FST-T01` × **4** — ISO 4762 M5×18 Gr 12.9 Geomet Pinch Bolt (Collar)
  - `FST-T02` × **4** — DIN 985 M5 Nylock Nut (Collar)
  - `FST-T03` × **12** — ISO 4762 M6×25 Gr 12.9 Geomet (Knee Rear Clevis PCD 68)
  - `FST-T03B` × **12** — Nord-Lock X6 Wedge Washer Pair (M6 Knee Clevis)
  - `FST-T04` × **4** — ISO 2338 Dowel Pin Ø4×12 (Knee Locate)
  - `FST-T05` × **8** — ISO 4762 M4×14 A4-80 (Thigh Cuff Boss)
  - `FST-T06` × **12** — ISO 7380 M3×6 Button Head (Cable Cover)
  - `FST-T07` × **8** — DIN 9021 M4 Wide Fender Washer A4-80 (PA12-CF Cuff)
  - `FST-T08` × **8** — DIN 125 M5 Washer Hardened
  - `THG-313` × **2** — In-Cuff FSR Preload Pad + Buckle Microswitch
  - `FST-T09` × **8** — DIN 985 M4 Nylock Nut (Cuff Clamp)
- **공구/치구:** 토크 렌치 M5 (9.5 N·m); DIN 985 Nylock & 토크 마킹 펜
- **토크 / 풀림방지:**
  - J-THG-COL (Split Clamp Pinch): `M5` × 4 → **`9.50 N·m`** (Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m))
- **Poka-Yoke (오조립 방지):** EX-10 G10/GFRP 절연 슬리브 위에 에어로 오벌 CFRP 튜브(THG-304) 삽입 후 Ø6 퀵릴리즈 핀 작동 검증.
- **⚠ 안전 주의:** 절연 슬리브 누락 시 즉시 분해 후 EX-10 재실시.
- **QC 합격 기준:** 캠-래칫 스트랩(THG-312) 장력 체결/해제 원활, 케이블 레이스웨이 커버(THG-306) 단차 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-12 — 종아리(하퇴) 텔레스코프 CFRP 스트럿·정강이 커프·케이블 클립 조립 `CFRP-CHECK`
- **모듈:** `ASM-400` | **선행 단계:** `EX-09`, `EX-10`, `EX-11` | **예상 시간:** `22 min`
- **사용 부품 (19 PNs, 94 pcs):**
  - `SHK-401` × **2** — CNC Knee-Mating Shank Clevis (PCD 52)
  - `SHK-402` × **2** — CNC Ankle Stirrup Clevis (PCD 42)
  - `SHK-404` × **2** — Oval Shank Outer Tube (32×25, w=3.0)
  - `SHK-405` × **2** — Keyed Shank Inner Slider (3.5 mm wall, Y-axis Holes)
  - `SHK-406` × **2** — Teal Anodized Split-Clamp Collar + Cam
  - `SHK-407` × **2** — Quick-Release Spring Detent Pin Ø6
  - `SHK-408` × **2** — Contoured Tibia Cuff (H=115, 200°, 35mm CPN clr) + ±15mm ICR
  - `SHK-409` × **2** — Breathable Tibia Skin-Contact Pad
  - `SHK-410` × **8** — Snap-In Internal Cable Clip (PA66)
  - `FST-S01` × **12** — ISO 4762 M6×25 Gr 12.9 Geomet (Knee Output / Gimbal PCD 52)
  - `FST-S02` × **4** — ISO 4762 M5×18 Gr 12.9 Geomet (Split Collar)
  - `FST-S03` × **8** — ISO 4762 M4×14 A4-80 (Tibia Cuff)
  - `FST-S04` × **4** — ISO 2338 Dowel Pin Ø4×10 (Upper Locate)
  - `FST-S05` × **12** — Nord-Lock X6 Wedge Washer Pair (M6 Knee/Gimbal)
  - `FST-S06` × **8** — ISO 7380 M3×6 Button Head (Cable Clips)
  - `FST-S08` × **8** — DIN 985 M4 Nylock Nut (Tibia Cuff)
  - `FST-S09` × **8** — DIN 9021 M4 Wide Fender Washer A4-80 (Tibia Cuff)
  - `SHK-411` × **2** — In-Cuff FSR Preload Pad + Buckle Microswitch
  - `FST-S07` × **4** — DIN 985 M5 Nylock Nut (Collar)
- **공구/치구:** 토크 렌치 M5 (9.5 N·m); DIN 985 Nylock & 토크 마킹 펜
- **토크 / 풀림방지:**
  - J-SHK-COL (Split Clamp Pinch): `M5` × 4 → **`9.50 N·m`** (Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m))
- **Poka-Yoke (오조립 방지):** EX-10 절연 슬리브(SHK-403) 개재 후 스플릿 클램프 체결; 내부 PA66 케이블 클립(SHK-410) 8개 스냅 안착.
- **⚠ 안전 주의:** CFRP 튜브 압궤 방지를 위해 과토크 엄금.
- **QC 합격 기준:** 상/하 클레비스 동축 정렬 및 피부 접촉 패드(SHK-409) 청결 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-13 — CFRP 리프스프링 발판·4채널 GRF 로드셀·FootGRF-4L PCBA 조립 (ESD) `ESD` `CFRP-CHECK`
- **모듈:** `ASM-500` | **선행 단계:** `EX-10`, `EX-12` | **예상 시간:** `24 min`
- **사용 부품 (17 PNs, 120 pcs):**
  - `FT-501` × **2** — CFRP T700 Leaf-Spring AFO Sole (275×100)
  - `FT-502` × **2** — Ti-6Al-4V Coronal-Safe L-Yoke & Clevis (11/12/12.5 mm, 2×M6 @28)
  - `FT-504` × **8** — Compact Shear-Beam Load-Cell Puck
  - `FT-505` × **2** — Sealed FootGRF-4L External IP67 Pod + PCB (88×48 mm)
  - `FT-506` × **2** — Rigid-Flex Sensor Strip to 4 Load Cells
  - `FT-507` × **2** — Anti-Slip Molded Rubber Sole Tread
  - `FT-508` × **16** — ISO 10642 M4×10 CSK Gr 10.9 Geomet (Load Cells)
  - `FT-509` × **12** — ISO 4762 M4×16 Gr 12.9 Geomet (Stirrup PCD 42)
  - `FT-510` × **4** — ISO 2338 Dowel Pin Ø3×8 (Stirrup Locate)
  - `FST-F01` × **8** — ISO 4762 M6×20 Gr 12.9 Geomet (L-Yoke → Heel Chassis)
  - `FST-F02` × **8** — DIN 985 M6 Nylock Nut / Ti Backing Bar (Heel Yoke)
  - `FST-F03` × **4** — ISO 4762 M6×30 Gr 12.9 Geomet (Height Adjuster)
  - `FST-F03W` × **4** — Nord-Lock X6 Wedge Washer Pair (M6 Height Adjuster)
  - `FST-F04` × **8** — ISO 10642 M4×10 CSK Gr 10.9 Geomet (Forefoot Rail)
  - `FT-504B` × **8** — Ti-6Al-4V Load-Cell Overload Stopper Ring (0.25 mm)
  - `FT-512` × **2** — In-Shoe Heel-Cup Seated Pressure Sensor (1.5 kPa)
  - `FT-511` × **28** — Nord-Lock X4 Wedge Washer (M4)
- **공구/치구:** ESD 접지 손목 스트랩 (FootGRF-4L); 토크 렌치 M4 (4.9 N·m) + Nord-Lock X4
- **토크 / 풀림방지:**
  - J-FT-ANK (Ti-6Al-4V Stirrup ↔ Ankle QDC): `M4` × 12 → **`4.90 N·m`** (Nord-Lock X4 + 2× Ø3 Dowel)
- **Poka-Yoke (오조립 방지):** EX-10 G10 심(FT-503)을 Ti-6Al-4V 요크(FT-502)와 CFRP 밑창(FT-501) 사이에 배치 후 체결.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: 밀봉 FootGRF-4L PCBA(FT-505) 및 리지드플렉스 스트립(FT-506) 취급 시 스트랩 착용.
- **QC 합격 기준:** 4개 로드셀(FT-504) 5 kg 분동 시험 선형성 확인 및 미끄럼 방지 러버 솔(FT-507) 들뜸 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-14 — 스마트 목발 CrutchUI-2L PCBA·48V/EtherCAT 통합 하네스 배선 (ESD) `ESD`
- **모듈:** `ASM-600` | **선행 단계:** `EX-04`, `EX-13` | **예상 시간:** `30 min`
- **사용 부품 (9 PNs, 158 pcs):**
  - `CRU-601` × **2** — Carbon Crutch Telescoping Shaft
  - `CRU-602` × **2** — Ergonomic Molded Handle + CrutchUI-2L PCB
  - `CRU-603` × **2** — Rubber Anti-Slip Crutch Tip Ø22
  - `HRN-604` × **12** — High-Flex Silicone 48V + EtherCAT Trunk
  - `HRN-605` × **12** — IP67 Braided Cable Gland PG7/M12
  - `HRN-606` × **48** — Shielded Ferrule / Heat-Shrink Boot Kit
  - `HRN-607` × **32** — Captive Tie-Mount & Spiral Wrap Clips
  - `FST-M01` × **24** — Spare ISO 4762 M3/M4/M5/M6 Geomet + DIN 985 M4/M5/M6 Nylock Pack
  - `FST-M02` × **24** — Spare Nord-Lock X4/X6 Wedge Washer Assort.
- **공구/치구:** ESD 접지 손목 스트랩; 페룰 압착기 & 히트건 (IP67 글랜드); DMM (연속성/절연저항 시험기)
- **Poka-Yoke (오조립 방지):** 모든 IP67 PG7/M12 글랜드(HRN-605) 및 실드 페룰(HRN-606)에 열수축 부트 장착, 좌/우 트렁크 라벨 색상 일치 확인.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: CrutchUI-2L PCBA(CRU-602) 장착 및 하네스 연결 시 ESD 보호.
- **⚠ 안전 주의:** 배터리(PEL-115) 장착 전 전체 48V/GND/섀시 절연저항 > 1 MΩ 필수 확인.
- **QC 합격 기준:** 전 관절 12축 풀 ROM 굴곡 시 배선 당김/마찰 없음, 스마트 목발 팁(CRU-603) 유격 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-15 — 48 V LiFePO4 배터리 최종 도킹(Battery-Last) 및 12축 EOL 출하 QC `BATTERY-LAST`
- **모듈:** `ASM-100` | **선행 단계:** `EX-14` | **예상 시간:** `30 min`
- **사용 부품 (1 PNs, 1 pcs):**
  - `PEL-115` × **1** — Quick-Swap 48 V 15S4P LiFePO4 Battery Cassette
- **공구/치구:** EtherCAT 마스터 PC & SWD 플래셔; E-Stop 스톱워치 (< 50 ms 브레이크 잠금); 열화상 카메라 (< 45 °C 확인)
- **Poka-Yoke (오조립 방지):** 48 V 15S4P LiFePO4 카세트(PEL-115)를 가이드 레일 끝까지 밀어 잠금 클릭 확인.
- **⚠ 안전 주의:** BATTERY-LAST 원칙: EX-14 절연/무단락 DMM 성적서 서명 전 절대 배터리 장착 금지.
- **QC 합격 기준:** EtherCAT 1 kHz 12축 동기, E-Stop 차단 < 50 ms, 30분 연속 부하 피부 접촉면 < 45 °C, 총질량 ≤ 27 kg.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

## 6. 통합 토크 및 Loctite / 체결 사양표

| Step | Joint | Thread | Qty | Torque (N·m) | ISO Limit (N·m) | Retention |
| :--- | :--- | :-: | :-: | :-: | :-: | :--- |
| `EX-01` | J-PEL-RAIL (HGR15R Rails, M4×12 Geomet) | `M4` | 16 | **4.90** | `5.0` | Dry Nord-Lock X4 |
| `EX-01` | J-PEL-HIP (Width Arm Flange PCD 68, M6×25 Geomet) | `M6` | 12 | **16.60** | `17.0` | Dry Nord-Lock X6 (no wet Loctite over-torque) |
| `EX-03` | PelvicHub-8L & Connectors | `M3` | 12 | **0.70** | `2.2` | Brass insert + EPDM preload |
| `EX-04` | J-PEL-SHL (IP54 Shell, M3×12) | `M3` | 8 | **0.70** | `2.2` | Brass insert (front flange) + DIN 125 M3 |
| `EX-05` | J-QDD-CRB (CRB Retainer ×6, M4×12 Geomet) | `M4` | 48 | **4.90** | `5.0` | Dry Nord-Lock X4 (star pattern) |
| `EX-07` | J-QDD-COV (Outer Shroud ×6, M3×14 → Al 7075) | `M3` | 36 | **0.85** | `2.2` | DIN 125 M3 + EPDM preload (direct Al tap) |
| `EX-07` | J-QDD-OUT (Output Flange ×6, M6×25 Geomet) | `M6` | 36 | **16.60** | `17.0` | Dry Nord-Lock X6 + 2× Ø4 Dowel |
| `EX-09` | Compact QDC Shroud (M3×10, Hex 2.5) | `M3` | 36 | **0.70** | `2.2` | EPDM O-ring preload |
| `EX-09` | Compact QDC Flange (M4×16 Geomet) | `M4` | 12 | **4.90** | `5.0` | Dry Nord-Lock X4 + 2× Ø3 Dowel |
| `EX-11` | J-THG-COL (Split Clamp Pinch) | `M5` | 4 | **9.50** | `9.8` | Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m) |
| `EX-12` | J-SHK-COL (Split Clamp Pinch) | `M5` | 4 | **9.50** | `9.8` | Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m) |
| `EX-13` | J-FT-ANK (Ti-6Al-4V Stirrup ↔ Ankle QDC) | `M4` | 12 | **4.90** | `5.0` | Nord-Lock X4 + 2× Ø3 Dowel |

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

- **체결 부품 집계:** 고유 PN `82`종 / 총 `1,154` pcs (규격별: `M2.5=4`, `M3=336`, `M4=392`, `M5=36`, `M6=240`)
- **필요 육각렌치(공구) 수:** **`5`종** (`M2.5, M3, M4, M5, M6`) — 목표 `≤ 4`종 REVIEW ⚠️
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
| `QC-08` | 최종 질량 & 위생 | 목표 `36.83 kg (7 modules)`, ISO 10993 패드 | `______ g/kg` | ☐ |

## 8. 참고 문헌
- ISO 13485:2016 — Medical devices Quality Management Systems (Work Instructions & DHR)
- IEC 80601-2-78:2019 — Rehabilitation / Robotic Assistive Devices Safety
- ISO 4762 / DIN 912 & Nord-Lock Torque Guidelines
- ANSI/ESD S20.20-2021 — Electrostatic Discharge Control Program
