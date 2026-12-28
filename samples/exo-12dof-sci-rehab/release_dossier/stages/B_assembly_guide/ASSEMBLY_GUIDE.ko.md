# 12-DOF Clinical SCI Exoskeleton (100 kg급 임상 외골격) — 부품별 조립 가이드 (Work Instructions)

> **문서번호:** `WI-EXO12-ASM-001` | **개정:** `Rev 2.0` | **발행일:** `2026-12-28`  
> **적용 규격:** ISO 13485:2016 Work Instruction / IEC 80601-2-78 / ANSI/ESD S20.20  
> **목표 총질량:** `35.86 kg (7 modules)` | **예상 조립 공수:** `454 min` (`7.57 h`, 15 단계)

## 1. 검증 요약 및 KPI

| 항목 | 수치 / 판정 |
| :--- | :--- |
| **Overall Validation** | **PASS ✅** |
| **BOM Unique PNs / Total Instances** | `168` PNs / `2,017` pcs |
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
    EX_01["EX-01: 골반 척추 메인 프레임 및 MGN12H 폭조절 리니어 레일 조립"]
    EX_02["EX-02: 골반 IP54 쉘 황동 인서트·EPDM O-링·BLE 6.0 R…"]
    EX_03["EX-03: PelvicHub-8L 메인보드 PCBA·E-Stop·M12/X… [ESD]"]
    EX_04["EX-04: 골반 모듈 ISO 체결구 및 쉘 마감 토크 검수"]
    EX_05["EX-05: 고관절/슬관절 QDD (6축) 하우징·ROM 하드스톱·교차롤러 …"]
    EX_06["EX-06: QDD 10:1 유성감속기·18슬롯 스테이터·Halbach N5…"]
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
| 9 | `PEL-109` | 1 | `ASM-100` | Contoured Lumbar Inner Chassis Shell | UL 94 V-0 PC/ABS Charcoal | Injection Mold | ☐ |
| 10 | `PEL-110` | 1 | `ASM-100` | BLE 6.0 RF-Transparent Top Window Bezel | PC/ABS Unfilled Natural | Injection Mold | ☐ |
| 11 | `PEL-111` | 1 | `ASM-100` | Cyan Status LED Light-Pipe Diffuser Bar | PMMA Frosted Optical | Injection Mold | ☐ |
| 12 | `PEL-112` | 1 | `ASM-100` | Perimeter EPDM O-Ring Cord Ø2.15 mm | Shore 50A EPDM | Extruded Vulcanized | ☐ |
| 13 | `PEL-113` | 1 | `ASM-100` | Breathable Lumbar Ergonomic Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 14 | `PEL-114` | 1 | `ASM-100` | PelvicHub-8L Main Control PCB (Populated) | 8L FR-4 TG170 2oz ENIG | SMT + THT | ☐ |
| 15 | `PEL-115` | 1 | `ASM-100` | Quick-Swap 48 V 15S4P LiFePO4 Battery Cassette | UL 94 V-0 Shell (126×198×76) + 60× Cells | Pack Assembly | ☐ |
| 16 | `PEL-116` | 1 | `ASM-100` | IP67 E-Stop Mushroom Button Dual-NC | IEC 60947-5-5 | COTS | ☐ |
| 17 | `PEL-117` | 2 | `ASM-100` | M12 A/X-Coded Bulkhead Connector | IP67 Brass Nickel | COTS | ☐ |
| 18 | `PEL-118` | 2 | `ASM-100` | Panel-Mount Power Connector XT60E-M | Amass PA66 Gold 30A/60A | COTS | ☐ |
| 19 | `PEL-119` | 2 | `ASM-100` | Thermal Gap Pad 3.0 W/mK (2.0 mm) | Silicone Elastomer | Die-Cut | ☐ |
| 20 | `PEL-120` | 1 | `ASM-100` | U.FL Internal Flex Patch Antenna 2.44 GHz | FPC + Coax 1.13 mm | COTS | ☐ |
| 21 | `PEL-125` | 2 | `ASM-100` | Spotter Grab Handle + Internal Ti-6Al-4V Tie-Bar (L/R) | Ti-6Al-4V + TPU Grip Ø22 | CNC + Overmold | ☐ |
| 22 | `PEL-126` | 2 | `ASM-100` | Forged Overhead BWS Harness D-Ring Eye-Lug (L/R) | Ti-6Al-4V Grade 5 Forged | Forged + CNC | ☐ |
| 23 | `FST-P15` | 8 | `ASM-100` | ISO 4762 M6×20 Gr 12.9 SHCS + Nord-Lock X6 (Handles/BWS) | ISO 4762 Gr 12.9 + DIN 25201 | Cold Forged | ☐ |
| 24 | `FST-P01` | 12 | `ASM-100` | ISO 4762 M5×16 Grade 12.9 SHCS (Hip Flange) | ISO 4762 Gr 12.9 Black Ox | Cold Forged | ☐ |
| 25 | `FST-P02` | 12 | `ASM-100` | Nord-Lock X5 Wedge Washer Pair (M5) | DIN 25201 Delta Protekt | Stamped | ☐ |
| 26 | `FST-P03` | 4 | `ASM-100` | ISO 2338 Dowel Pin Ø4×12 m6 (Hip Locate) | 100Cr6 Hardened Steel | Ground | ☐ |
| 27 | `FST-P04` | 16 | `ASM-100` | ISO 4762 M3×10 Gr 12.9 SHCS (MGN12 Rail) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 28 | `FST-P05` | 16 | `ASM-100` | ISO 4762 M3×8 A4-80 SHCS (Carriage Blocks) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 29 | `FST-P06` | 4 | `ASM-100` | ISO 4762 M5×18 Gr 12.9 Pinch Bolt (Width Collar) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 30 | `FST-P07` | 12 | `ASM-100` | Tapered Brass Heat-Set Insert M3×5.7 | C36000 Knurled Brass | Turned | ☐ |
| 31 | `FST-P08` | 12 | `ASM-100` | ISO 4762 M3×12 A4-80 SHCS (Shell Perimeter) | ISO 4762 A4-80 SS | Cold Forged | ☐ |
| 32 | `FST-P09` | 12 | `ASM-100` | DIN 125 M3 Flat Washer SS | A4 Stainless | Stamped | ☐ |
| 33 | `FST-P10` | 6 | `ASM-100` | M2.5×6 Brass Hex Standoff F-F (PelvicHub) | Brass Nickel | Turned | ☐ |
| 34 | `FST-P11` | 12 | `ASM-100` | ISO 7380 M2.5×6 Button Head (PelvicHub) | A4 Stainless | Cold Forged | ☐ |
| 35 | `FST-P12` | 4 | `ASM-100` | ISO 7380 M2.5×8 SHCS (XT60E-M Flange) | A4 Stainless | Cold Forged | ☐ |
| 36 | `FST-P13` | 16 | `ASM-100` | Nord-Lock X3 Wedge Washer (M3) | DIN 25201 | Stamped | ☐ |
| 37 | `FST-P14` | 2 | `ASM-100` | ISO 2338 Dowel Pin Ø3×10 (Poka-Yoke PCB) | 100Cr6 Hardened | Ground | ☐ |
| 38 | `QDD-201` | 6 | `ASM-200A` | Finned Main Stator Housing (Ø116/Ø26, 24 Fins) | Al 7075-T651 Hard Anod. | 5-Axis CNC | ☐ |
| 39 | `QDD-202` | 6 | `ASM-200A` | Sculpted Output Flange (PCD 52, 6 Pockets) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 40 | `QDD-203` | 6 | `ASM-200A` | CRB Outer Bearing Retainer Ring | Al 7075-T651 | CNC Turn | ☐ |
| 41 | `QDD-204` | 12 | `ASM-200A` | ROM Mechanical Hard-Stop Pin Ø6×14 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 42 | `QDD-205` | 6 | `ASM-200A` | RB8016 Outer Race Ring (ID80/OD110/W16) | SUJ2 / 52100 Steel | Precision Ground | ☐ |
| 43 | `QDD-206` | 6 | `ASM-200A` | RB8016 Inner Race Ring | SUJ2 / 52100 Steel | Precision Ground | ☐ |
| 44 | `QDD-207` | 96 | `ASM-200A` | Orthogonal Cylindrical Rollers Ø4.5×4.5 | SUJ2 Hardened HRC62 | Ground | ☐ |
| 45 | `QDD-208` | 96 | `ASM-200A` | Spacer Separator Blocks (PTFE/PEEK) | PEEK | Injection Mold | ☐ |
| 46 | `QDD-209` | 6 | `ASM-200A` | Rotary Lip Seal NBR (Ø78×Ø90×5) | NBR 70A | Molded | ☐ |
| 47 | `QDD-210` | 6 | `ASM-200A` | Ring Gear S1 Z=72 / Output Ring S2 Z=69 m=0.85 | 42CrMo4 Nitride HRC58 | Wire EDM / Shaping | ☐ |
| 48 | `QDD-211` | 6 | `ASM-200A` | Sun Gear S1 Z=36 m=0.85 (Ø26 Hollow Bore) | 20MnCr5 Case-Hardened | CNC Hob + Grind | ☐ |
| 49 | `QDD-212` | 18 | `ASM-200A` | Stepped Planet Gear S1 Z=18 / S2 Z=15 m=0.85 | 20MnCr5 Case-Hardened | CNC Hob + Grind | ☐ |
| 50 | `QDD-213` | 18 | `ASM-200A` | Hardened Planet Carrier Pin Ø6×12 | 100Cr6 HRC60 | Centerless Grind | ☐ |
| 51 | `QDD-214` | 18 | `ASM-200A` | Needle Roller Cage K6×9×8 | 52100 + PA66 Cage | COTS | ☐ |
| 52 | `QDD-215` | 6 | `ASM-200A` | Machined 3-Arm Planet Carrier Plate | Al 7075-T651 | 5-Axis CNC | ☐ |
| 53 | `QDD-216` | 36 | `ASM-200A` | Bronze Thrust Washer Ø6×Ø12×0.5 | CuSn8 Phosphor Bronze | Stamped | ☐ |
| 54 | `QDD-217` | 6 | `ASM-200A` | Laminated 18-Slot Stator Core | M235-35A Si-Steel 0.35mm | Stamped Stack | ☐ |
| 55 | `QDD-218` | 108 | `ASM-200A` | Copper Concentrated Stator Bobbin/Coil | MW35-C Enam. Cu Class H | CNC Wind | ☐ |
| 56 | `QDD-219` | 120 | `ASM-200A` | Halbach NdFeB Arc Magnet Segment (N52SH) | NdFeB N52SH NiCuNi | Sintered | ☐ |
| 57 | `QDD-220` | 6 | `ASM-200A` | Hollow Rotor Bell Shell (Ø82/Ø26) | 4140 Steel Black Ox. | CNC Turn | ☐ |
| 58 | `QDD-221` | 12 | `ASM-200A` | Thin-Section Ball Bearing 6806-2RS (30×42×7) | ISO 15 / 52100 | COTS | ☐ |
| 59 | `QDD-222` | 12 | `ASM-200A` | DIN 471 External Snap Ring 30 mm | 65Mn Spring Steel | Stamped | ☐ |
| 60 | `QDD-223` | 6 | `ASM-200A` | 24 V Electromagnetic Brake Stator + Coil | Steel + Class H Cu | Assembly | ☐ |
| 61 | `QDD-224` | 6 | `ASM-200A` | Slotted Sintered Friction Disc | Bronze-Matrix Composite | Sintered | ☐ |
| 62 | `QDD-225` | 36 | `ASM-200A` | Brake Compression Springs Ø4×8 | SWP-B Music Wire | Coiled | ☐ |
| 63 | `QDD-225B` | 6 | `ASM-200A` | Manual Power-Off Brake Release Cam Lever (Red) | Al 7075-T651 Red Anod. | CNC Mill | ☐ |
| 64 | `QDD-226` | 6 | `ASM-200A` | JointRing-6L Annular FOC PCB (Populated) | 6L FR-4 TG170 2oz ENIG | SMT | ☐ |
| 65 | `QDD-227` | 12 | `ASM-200A` | Dual Off-Axis Magnetic Encoder Ring | Bonded Ferrite + 304 | COTS | ☐ |
| 66 | `QDD-228` | 6 | `ASM-200A` | Slim Sculpted Outer Shroud (≤48 mm stack) | UL 94 V-0 PC/ABS Med-White | Injection Mold | ☐ |
| 67 | `QDD-229` | 6 | `ASM-200A` | Anodized Cyan Status Bezel Ring | Al 6061-T6 Cyan Anod. | CNC Turn | ☐ |
| 68 | `QDD-230` | 6 | `ASM-200A` | Rear Shroud EPDM O-Ring Ø1.5 mm | Shore 50A EPDM | Molded | ☐ |
| 69 | `QDD-231` | 6 | `ASM-200A` | Thermal Interface Gap Pad (Ø84 Annular) | 3.5 W/mK Silicone | Die-Cut | ☐ |
| 70 | `FST-Q01` | 36 | `ASM-200A` | ISO 4762 M6×18 Gr 12.9 SHCS (Output PCD 52) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 71 | `FST-Q02` | 36 | `ASM-200A` | Nord-Lock X5 Wedge Washer Pair (M5) | DIN 25201 | Stamped | ☐ |
| 72 | `FST-Q03` | 12 | `ASM-200A` | ISO 2338 Dowel Pin Ø4×10 (Output Locate) | 100Cr6 Hardened | Ground | ☐ |
| 73 | `FST-Q04` | 48 | `ASM-200A` | ISO 4762 M4×12 Gr 12.9 SHCS (CRB Retainer) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 74 | `FST-Q05` | 36 | `ASM-200A` | ISO 10642 M3×10 CSK A4-80 (Outer Shroud) | ISO 10642 A4-80 | Cold Forged | ☐ |
| 75 | `FST-Q06` | 36 | `ASM-200A` | Tapered Brass Heat-Set Insert M3×5.7 | C36000 Brass | Turned | ☐ |
| 76 | `FST-Q07` | 24 | `ASM-200A` | M2.5×4 Brass Standoff (JointRing PCB) | Brass Nickel | Turned | ☐ |
| 77 | `FST-Q08` | 24 | `ASM-200A` | ISO 7380 M2.5×6 Button Head (PCB Mount) | A4 Stainless | Cold Forged | ☐ |
| 78 | `FST-Q09` | 24 | `ASM-200A` | ISO 4762 M4×14 Gr 12.9 (Rear Brake Mount) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 79 | `QDC-251` | 6 | `ASM-200B` | Compact Finned Housing (Ø96/Ø26) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 80 | `QDC-252` | 6 | `ASM-200B` | Compact Output Flange (PCD 42) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 81 | `QDC-253` | 6 | `ASM-200B` | Crossed Roller Bearing RB6013 (ID60/OD90/W13) | SUJ2 Steel | COTS | ☐ |
| 82 | `QDC-254` | 6 | `ASM-200B` | Compact 2-Stage 8:1 Planetary Sub-Kit | 20MnCr5 / 42CrMo4 | CNC Hob + Grind | ☐ |
| 83 | `QDC-255` | 6 | `ASM-200B` | Frameless Outrunner Stator+Rotor Pair | Si-Steel + Cu + N52SH | Assembly | ☐ |
| 84 | `QDC-256` | 6 | `ASM-200B` | JointRing-6L Compact FOC PCB | 6L FR-4 TG170 ENIG | SMT | ☐ |
| 85 | `QDC-257` | 6 | `ASM-200B` | Slim Compact PC/ABS Shroud + O-Ring | UL 94 V-0 PC/ABS + EPDM | Injection Mold | ☐ |
| 86 | `QDC-258` | 12 | `ASM-200B` | Compact ROM Hard-Stop Pin Ø5×10 | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 87 | `FST-C01` | 36 | `ASM-200B` | ISO 4762 M4×12 Gr 12.9 SHCS (Flange) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 88 | `FST-C02` | 12 | `ASM-200B` | ISO 2338 Dowel Pin Ø3×8 (Locate) | 100Cr6 Hardened | Ground | ☐ |
| 89 | `FST-C03` | 36 | `ASM-200B` | ISO 10642 M3×8 CSK A4-80 (Cover) | ISO 10642 A4-80 | Cold Forged | ☐ |
| 90 | `FST-C04` | 36 | `ASM-200B` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |
| 91 | `THG-301` | 2 | `ASM-300` | CNC Hip-Mating Clevis Yoke (PCD 52) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 92 | `THG-302` | 2 | `ASM-300` | CNC Knee-Mating Clevis Yoke (PCD 68) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 93 | `THG-303` | 4 | `ASM-300` | G10/GFRP Galvanic Barrier Sleeve (0.5 mm) | FR-4 / G10 Epoxy-Glass | CNC Turn | ☐ |
| 94 | `THG-304` | 2 | `ASM-300` | Aero-Oval Outer Tube (36×28, w=3.2) | CFRP T700/Epoxy QI | Autoclave Wrap | ☐ |
| 95 | `THG-305` | 2 | `ASM-300` | Keyed Inner Slider (3.5 mm wall, Y-axis Holes) | Ti-6Al-4V Grade 5 | CNC Mill + Turn | ☐ |
| 96 | `THG-306` | 2 | `ASM-300` | Flush Side Cable Raceway Cover Plate | UL 94 V-0 PC/ABS | Injection Mold | ☐ |
| 97 | `THG-307` | 2 | `ASM-300` | Teal Anodized Split-Clamp Locking Collar | Al 7075-T651 Teal Anod. | 5-Axis CNC | ☐ |
| 98 | `THG-308` | 2 | `ASM-300` | Quick-Release Spring Detent Pin Ø6 | 17-4PH H900 SS | COTS | ☐ |
| 99 | `THG-309` | 2 | `ASM-300` | Ergonomic Cam-Lock Lever + Bushing | Al 6061-T6 + Brass Bush | CNC Mill | ☐ |
| 100 | `THG-310` | 2 | `ASM-300` | Contoured Thigh Cuff Shell (H=120, 200°) + ±15mm ICR Slider | PA12-CF30 (UL 94 V-0) | Injection Mold | ☐ |
| 101 | `THG-311` | 2 | `ASM-300` | Breathable Skin-Contact Liner Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 102 | `THG-312` | 2 | `ASM-300` | Cam-Lever Micro-Ratchet Ladder Strap | PA + SS Wire | COTS | ☐ |
| 103 | `FST-T01` | 4 | `ASM-300` | ISO 4762 M5×18 Gr 12.9 Pinch Bolt (Collar) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 104 | `FST-T02` | 4 | `ASM-300` | DIN 985 M5 Nylock Nut (Collar) | A4-80 + PA Insert | Cold Forged | ☐ |
| 105 | `FST-T03` | 12 | `ASM-300` | ISO 4762 M4×14 Gr 12.9 (Knee Clevis) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 106 | `FST-T04` | 4 | `ASM-300` | ISO 2338 Dowel Pin Ø3×10 (Knee Locate) | 100Cr6 Hardened | Ground | ☐ |
| 107 | `FST-T05` | 8 | `ASM-300` | ISO 4762 M4×12 A4-80 (Thigh Cuff Boss) | ISO 4762 A4-80 | Cold Forged | ☐ |
| 108 | `FST-T06` | 12 | `ASM-300` | ISO 7380 M3×6 Button Head (Cable Cover) | A4 Stainless | Cold Forged | ☐ |
| 109 | `FST-T07` | 20 | `ASM-300` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |
| 110 | `FST-T08` | 8 | `ASM-300` | DIN 125 M5 Washer Hardened | 300HV Steel | Stamped | ☐ |
| 111 | `SHK-401` | 2 | `ASM-400` | CNC Knee-Mating Shank Clevis (PCD 52) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 112 | `SHK-402` | 2 | `ASM-400` | CNC Ankle Stirrup Clevis (PCD 42) | Al 7075-T651 | 5-Axis CNC | ☐ |
| 113 | `SHK-403` | 4 | `ASM-400` | G10/GFRP Galvanic Barrier Sleeve (0.5 mm) | FR-4 / G10 Epoxy-Glass | CNC Turn | ☐ |
| 114 | `SHK-404` | 2 | `ASM-400` | Oval Shank Outer Tube (32×25, w=3.0) | CFRP T700/Epoxy QI | Autoclave Wrap | ☐ |
| 115 | `SHK-405` | 2 | `ASM-400` | Keyed Shank Inner Slider (3.5 mm wall, Y-axis Holes) | Ti-6Al-4V Grade 5 | CNC Mill + Turn | ☐ |
| 116 | `SHK-406` | 2 | `ASM-400` | Teal Anodized Split-Clamp Collar + Cam | Al 7075-T651 Teal Anod. | 5-Axis CNC | ☐ |
| 117 | `SHK-407` | 2 | `ASM-400` | Quick-Release Spring Detent Pin Ø6 | 17-4PH H900 SS | COTS | ☐ |
| 118 | `SHK-408` | 2 | `ASM-400` | Contoured Tibia Cuff (H=115, 200°, 35mm CPN clr) + ±15mm ICR | PA12-CF30 (UL 94 V-0) | Injection Mold | ☐ |
| 119 | `SHK-409` | 2 | `ASM-400` | Breathable Tibia Skin-Contact Pad | USP Class VI TPU + Silicone | Compression Mold | ☐ |
| 120 | `SHK-410` | 8 | `ASM-400` | Snap-In Internal Cable Clip (PA66) | UL 94 V-0 PA66 | Injection Mold | ☐ |
| 121 | `FST-S01` | 12 | `ASM-400` | ISO 4762 M5×16 Gr 12.9 (Knee Output) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 122 | `FST-S02` | 4 | `ASM-400` | ISO 4762 M5×18 Gr 12.9 (Split Collar) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 123 | `FST-S03` | 8 | `ASM-400` | ISO 4762 M4×12 A4-80 (Tibia Cuff) | ISO 4762 A4-80 | Cold Forged | ☐ |
| 124 | `FST-S04` | 4 | `ASM-400` | ISO 2338 Dowel Pin Ø4×10 (Upper Locate) | 100Cr6 Hardened | Ground | ☐ |
| 125 | `FST-S05` | 16 | `ASM-400` | Nord-Lock X5 Wedge Washer (M5) | DIN 25201 | Stamped | ☐ |
| 126 | `FST-S06` | 8 | `ASM-400` | ISO 7380 M3×6 Button Head (Cable Clips) | A4 Stainless | Cold Forged | ☐ |
| 127 | `FT-501` | 2 | `ASM-500` | CFRP T700 Leaf-Spring AFO Sole (275×100) | CFRP T700/Epoxy | Autoclave Cure | ☐ |
| 128 | `FT-502` | 2 | `ASM-500` | Ti-6Al-4V Coronal-Safe L-Yoke & Clevis (11/12/12.5 mm, 2×M6 @28) | Ti-6Al-4V Grade 5 | 5-Axis CNC | ☐ |
| 129 | `FT-503` | 4 | `ASM-500` | G10/GFRP Galvanic Shim Plate | FR-4 / G10 | Waterjet | ☐ |
| 130 | `FT-504` | 8 | `ASM-500` | Compact Shear-Beam Load-Cell Puck | 17-4PH + Strain Gauge | COTS | ☐ |
| 131 | `FT-505` | 2 | `ASM-500` | Sealed FootGRF-4L Aluminum Pod + PCB | 4L FR-4 + Al 6061 Pod | SMT + CNC | ☐ |
| 132 | `FT-506` | 2 | `ASM-500` | Rigid-Flex Sensor Strip to 4 Load Cells | Polyimide 2L Flex | Flex PCB | ☐ |
| 133 | `FT-507` | 2 | `ASM-500` | Anti-Slip Molded Rubber Sole Tread | NBR/EPDM 65A | Compression Mold | ☐ |
| 134 | `FT-508` | 16 | `ASM-500` | ISO 10642 M4×10 CSK Gr 10.9 (Load Cells) | ISO 10642 Gr 10.9 | Cold Forged | ☐ |
| 135 | `FT-509` | 12 | `ASM-500` | ISO 4762 M4×12 Gr 12.9 (Stirrup PCD 42) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 136 | `FT-510` | 4 | `ASM-500` | ISO 2338 Dowel Pin Ø3×8 (Stirrup Locate) | 100Cr6 Hardened | Ground | ☐ |
| 137 | `CRU-601` | 2 | `ASM-600` | Carbon Crutch Telescoping Shaft | CFRP T700 | Pultruded | ☐ |
| 138 | `CRU-602` | 2 | `ASM-600` | Ergonomic Molded Handle + CrutchUI-2L PCB | UL 94 V-0 PC/ABS + 2L PCB | Injection Mold | ☐ |
| 139 | `CRU-603` | 2 | `ASM-600` | Rubber Anti-Slip Crutch Tip Ø22 | EPDM 70A | Molded | ☐ |
| 140 | `HRN-604` | 12 | `ASM-600` | High-Flex Silicone 48V + EtherCAT Trunk | Silicone Shielded 200°C | Harness Cut/Crimp | ☐ |
| 141 | `HRN-605` | 12 | `ASM-600` | IP67 Braided Cable Gland PG7/M12 | PA66 + EPDM | COTS | ☐ |
| 142 | `HRN-606` | 48 | `ASM-600` | Shielded Ferrule / Heat-Shrink Boot Kit | Sn-Cu + Dual-Wall PO | COTS | ☐ |
| 143 | `HRN-607` | 32 | `ASM-600` | Captive Tie-Mount & Spiral Wrap Clips | UL 94 V-0 PA66 | Injection Mold | ☐ |
| 144 | `FST-M01` | 24 | `ASM-600` | Spare ISO 4762 M3/M4/M5 Captive Fastener Pack | Gr 12.9 & A4-80 Assort. | Kitted | ☐ |
| 145 | `FST-M02` | 24 | `ASM-600` | Spare Nord-Lock X3/X4/X5 Washer Assort. | DIN 25201 | Kitted | ☐ |
| 146 | `QDD-232` | 24 | `ASM-200A` | Bearing Preload Shim Ø78×Ø84×0.1 | 304 Stainless Foil | Laser Cut | ☐ |
| 147 | `QDD-233` | 36 | `ASM-200A` | ISO 4762 M3×8 Gr 12.9 (Stator Clamp) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 148 | `QDD-234` | 36 | `ASM-200A` | Nord-Lock X3 Wedge Washer (M3) | DIN 25201 | Stamped | ☐ |
| 149 | `QDD-235` | 12 | `ASM-200A` | Encoder Dust Shield Seal Ø30×Ø42×1.0 | PTFE / FKM | Stamped | ☐ |
| 150 | `QDD-236` | 12 | `ASM-200A` | Through-Bore Silicone Grommet Ø26 | Silicone 50A | Molded | ☐ |
| 151 | `QDC-259` | 24 | `ASM-200B` | M2.5×4 Brass Standoff (Compact PCB) | Brass Nickel | Turned | ☐ |
| 152 | `QDC-260` | 24 | `ASM-200B` | ISO 7380 M2.5×6 Button Head (Compact PCB) | A4 Stainless | Cold Forged | ☐ |
| 153 | `QDC-261` | 12 | `ASM-200B` | DIN 471 External Snap Ring 24 mm | 65Mn Spring Steel | Stamped | ☐ |
| 154 | `QDC-262` | 12 | `ASM-200B` | Through-Bore Silicone Grommet Ø22 | Silicone 50A | Molded | ☐ |
| 155 | `PEL-121` | 8 | `ASM-100` | ISO 4762 M4×10 Gr 12.9 (Battery Latch) | ISO 4762 Gr 12.9 | Cold Forged | ☐ |
| 156 | `PEL-122` | 8 | `ASM-100` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |
| 157 | `PEL-123` | 4 | `ASM-100` | Captive Quarter-Turn Cam Fastener | 316 SS / Spring | COTS | ☐ |
| 158 | `PEL-124` | 16 | `ASM-100` | Adhesive Cable Anchor Tie Base | UL 94 V-0 PA66 | COTS | ☐ |
| 159 | `PEL-127` | 2 | `ASM-100` | IP54 Splash-Labyrinth Baffle + ePTFE Vent | Al 6061 + ePTFE Membrane | CNC + Die-Cut | ☐ |
| 160 | `PEL-128` | 1 | `ASM-100` | Battery-to-Lumbar Ceramic-Mica Thermal Barrier | 1.5 mm Mica Composite | Waterjet | ☐ |
| 161 | `PEL-129` | 1 | `ASM-100` | Directed Rear-Bottom Pressure-Relief Vent Cap | EPDM + Al 6061 | CNC + Mold | ☐ |
| 162 | `THG-313` | 2 | `ASM-300` | In-Cuff FSR Preload Pad + Buckle Microswitch | Silicone + PCB + Sw | Assembly | ☐ |
| 163 | `SHK-411` | 2 | `ASM-400` | In-Cuff FSR Preload Pad + Buckle Microswitch | Silicone + PCB + Sw | Assembly | ☐ |
| 164 | `FT-504B` | 8 | `ASM-500` | Ti-6Al-4V Load-Cell Overload Stopper Ring (0.25 mm) | Ti-6Al-4V Grade 5 | CNC Turn | ☐ |
| 165 | `FT-512` | 2 | `ASM-500` | In-Shoe Heel-Cup Seated Pressure Sensor (1.5 kPa) | Silicone FSR Pod | Assembly | ☐ |
| 166 | `FST-T09` | 8 | `ASM-300` | DIN 985 M4 Nylock Nut (Cuff Clamp) | A4-80 + PA | Cold Forged | ☐ |
| 167 | `FST-S07` | 4 | `ASM-400` | DIN 985 M5 Nylock Nut (Collar) | A4-80 + PA | Cold Forged | ☐ |
| 168 | `FT-511` | 28 | `ASM-500` | Nord-Lock X4 Wedge Washer (M4) | DIN 25201 | Stamped | ☐ |

## 5. 단계별 조립 작업지시서 (Step-by-Step Work Instructions)

### EX-01 — 골반 척추 메인 프레임 및 MGN12H 폭조절 리니어 레일 조립 
- **모듈:** `ASM-100` | **선행 단계:** 없음 (시작) | **예상 시간:** `35 min`
- **사용 부품 (7 PNs, 15 pcs):**
  - `PEL-101` × **1** — CNC Pelvic Spine Main Frame (Truss Pocketed)
  - `PEL-102` × **2** — Telescoping Pelvic Width Arm (L/R, 16 mm)
  - `PEL-103` × **2** — Hip Actuator Mounting Flange Adapter (PCD 68)
  - `PEL-104` × **2** — Linear Guide Rail HIWIN HGR15R (L=244 mm)
  - `PEL-105` × **4** — Linear Guide Carriage Block HGW15CC
  - `PEL-106` × **2** — Anodized Split-Clamp Width Locking Collar
  - `PEL-107` × **2** — Indexed Spring Detent Plunger Ø6×28
- **공구/치구:** 토크 렌치 M3 (2.15 N·m) / M5 (9.5 N·m); Nord-Lock X3/X5 와셔 & Loctite 243; 다이얼 게이지 (평행도 0.03 mm)
- **토크 / 풀림방지:**
  - J-PEL-RAIL (MGN12H Rails): `M3` × 16 → **`2.15 N·m`** (Nord-Lock X3)
  - J-PEL-HIP (Width Arm Flange): `M5` × 12 → **`9.50 N·m`** (Nord-Lock X5 + Loctite 243 (audit max 9.8 N·m))
- **Poka-Yoke (오조립 방지):** 좌/우 MGN12H 레일(PEL-104)의 기준면 마킹을 척추 프레임(PEL-101) 홈에 밀착 후 2개 블록 슬라이드 유격 확인.
- **⚠ 안전 주의:** M5 12.9 볼트 체결 시 30%→70%→100% 대각선 체결 및 토크 페인트 마킹 필수.
- **QC 합격 기준:** 폭조절 스프링 플런저(PEL-107) 전 구간 걸림·해제 및 155–190 cm 호환 스트로크 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-02 — 골반 IP54 쉘 황동 인서트·EPDM O-링·BLE 6.0 RF 창 장착 
- **모듈:** `ASM-100` | **선행 단계:** `EX-01` | **예상 시간:** `20 min`
- **사용 부품 (6 PNs, 6 pcs):**
  - `PEL-108` × **1** — Sculpted Rear Backpack Outer Shell (300×230×118)
  - `PEL-109` × **1** — Contoured Lumbar Inner Chassis Shell
  - `PEL-110` × **1** — BLE 6.0 RF-Transparent Top Window Bezel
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
- **사용 부품 (7 PNs, 25 pcs):**
  - `PEL-114` × **1** — PelvicHub-8L Main Control PCB (Populated)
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
- **사용 부품 (23 PNs, 176 pcs):**
  - `PEL-125` × **2** — Spotter Grab Handle + Internal Ti-6Al-4V Tie-Bar (L/R)
  - `PEL-126` × **2** — Forged Overhead BWS Harness D-Ring Eye-Lug (L/R)
  - `FST-P15` × **8** — ISO 4762 M6×20 Gr 12.9 SHCS + Nord-Lock X6 (Handles/BWS)
  - `FST-P01` × **12** — ISO 4762 M5×16 Grade 12.9 SHCS (Hip Flange)
  - `FST-P02` × **12** — Nord-Lock X5 Wedge Washer Pair (M5)
  - `FST-P03` × **4** — ISO 2338 Dowel Pin Ø4×12 m6 (Hip Locate)
  - `FST-P04` × **16** — ISO 4762 M3×10 Gr 12.9 SHCS (MGN12 Rail)
  - `FST-P05` × **16** — ISO 4762 M3×8 A4-80 SHCS (Carriage Blocks)
  - `FST-P06` × **4** — ISO 4762 M5×18 Gr 12.9 Pinch Bolt (Width Collar)
  - `FST-P07` × **12** — Tapered Brass Heat-Set Insert M3×5.7
  - `FST-P08` × **12** — ISO 4762 M3×12 A4-80 SHCS (Shell Perimeter)
  - `FST-P09` × **12** — DIN 125 M3 Flat Washer SS
  - `FST-P10` × **6** — M2.5×6 Brass Hex Standoff F-F (PelvicHub)
  - `FST-P11` × **12** — ISO 7380 M2.5×6 Button Head (PelvicHub)
  - `FST-P12` × **4** — ISO 7380 M2.5×8 SHCS (XT60E-M Flange)
  - `FST-P13` × **16** — Nord-Lock X3 Wedge Washer (M3)
  - `FST-P14` × **2** — ISO 2338 Dowel Pin Ø3×10 (Poka-Yoke PCB)
  - `PEL-121` × **8** — ISO 4762 M4×10 Gr 12.9 (Battery Latch)
  - `PEL-122` × **8** — Nord-Lock X4 Wedge Washer (M4)
  - `PEL-123` × **4** — Captive Quarter-Turn Cam Fastener
  - `PEL-127` × **2** — IP54 Splash-Labyrinth Baffle + ePTFE Vent
  - `PEL-128` × **1** — Battery-to-Lumbar Ceramic-Mica Thermal Barrier
  - `PEL-129` × **1** — Directed Rear-Bottom Pressure-Relief Vent Cap
- **공구/치구:** 토크 드라이버 M3 (0.7 / 1.5 N·m); 토크 페인트 마킹 펜
- **토크 / 풀림방지:**
  - J-PEL-SHL (IP54 Shell): `M3` × 12 → **`0.70 N·m`** (Brass insert + EPDM O-ring)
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
  - J-QDD-CRB (CRB Retainer ×6): `M4` × 48 → **`4.90 N·m`** (Loctite 243 (star pattern))
- **Poka-Yoke (오조립 방지):** IEC 80601 ROM 기계식 하드스톱 핀(QDD-204, Ø6×14) 12개 모두 전량 장착 확인.
- **⚠ 안전 주의:** 립씰(QDD-209, Ø78×Ø90×5) 장착 시 샤프트 엣지에 립이 뒤집히지 않도록 가이드 콘 사용.
- **QC 합격 기준:** CRB 런아웃 < 0.005 mm 및 하드스톱 대칭 각도 실측 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-06 — QDD 10:1 유성감속기·18슬롯 스테이터·Halbach N52SH 로터·전자브레이크 
- **모듈:** `ASM-200A` | **선행 단계:** `EX-05` | **예상 시간:** `60 min`
- **사용 부품 (10 PNs, 318 pcs):**
  - `QDD-217` × **6** — Laminated 18-Slot Stator Core
  - `QDD-218` × **108** — Copper Concentrated Stator Bobbin/Coil
  - `QDD-219` × **120** — Halbach NdFeB Arc Magnet Segment (N52SH)
  - `QDD-220` × **6** — Hollow Rotor Bell Shell (Ø82/Ø26)
  - `QDD-221` × **12** — Thin-Section Ball Bearing 6806-2RS (30×42×7)
  - `QDD-222` × **12** — DIN 471 External Snap Ring 30 mm
  - `QDD-223` × **6** — 24 V Electromagnetic Brake Stator + Coil
  - `QDD-224` × **6** — Slotted Sintered Friction Disc
  - `QDD-225` × **36** — Brake Compression Springs Ø4×8
  - `QDD-225B` × **6** — Manual Power-Off Brake Release Cam Lever (Red)
- **공구/치구:** 비자성 Halbach 자석 조립 지그; 내절단 장갑 & 보안경; LCR 미터 & 24 V 브레이크 시험기
- **Poka-Yoke (오조립 방지):** Halbach 자석(QDD-219, 120개) 극성 화살표 검수 및 24 V 전자 브레이크(QDD-223) 코일 에어갭 검수.
- **⚠ 안전 주의:** N52SH 고자력 협착 위험! 강자성 공구 30 cm 이격 및 보호장구 착용 필수.
- **QC 합격 기준:** 3상 저항 균형(±5%), 무전원 시 전자 브레이크 즉시 잠김 및 24 V 인가 시 원활 해제.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-07 — JointRing-6L 링형 FOC 드라이버 PCBA·듀얼 엔코더·슈라우드 (ESD 필수) `ESD`
- **모듈:** `ASM-200A` | **선행 단계:** `EX-06` | **예상 시간:** `40 min`
- **사용 부품 (25 PNs, 510 pcs):**
  - `QDD-210` × **6** — Ring Gear S1 Z=72 / Output Ring S2 Z=69 m=0.85
  - `QDD-211` × **6** — Sun Gear S1 Z=36 m=0.85 (Ø26 Hollow Bore)
  - `QDD-212` × **18** — Stepped Planet Gear S1 Z=18 / S2 Z=15 m=0.85
  - `QDD-213` × **18** — Hardened Planet Carrier Pin Ø6×12
  - `QDD-214` × **18** — Needle Roller Cage K6×9×8
  - `QDD-215` × **6** — Machined 3-Arm Planet Carrier Plate
  - `QDD-216` × **36** — Bronze Thrust Washer Ø6×Ø12×0.5
  - `QDD-226` × **6** — JointRing-6L Annular FOC PCB (Populated)
  - `QDD-227` × **12** — Dual Off-Axis Magnetic Encoder Ring
  - `QDD-228` × **6** — Slim Sculpted Outer Shroud (≤48 mm stack)
  - `QDD-229` × **6** — Anodized Cyan Status Bezel Ring
  - `QDD-230` × **6** — Rear Shroud EPDM O-Ring Ø1.5 mm
  - `QDD-231` × **6** — Thermal Interface Gap Pad (Ø84 Annular)
  - `FST-Q01` × **36** — ISO 4762 M6×18 Gr 12.9 SHCS (Output PCD 52)
  - `FST-Q02` × **36** — Nord-Lock X5 Wedge Washer Pair (M5)
  - `FST-Q03` × **12** — ISO 2338 Dowel Pin Ø4×10 (Output Locate)
  - `FST-Q04` × **48** — ISO 4762 M4×12 Gr 12.9 SHCS (CRB Retainer)
  - `FST-Q05` × **36** — ISO 10642 M3×10 CSK A4-80 (Outer Shroud)
  - `FST-Q06` × **36** — Tapered Brass Heat-Set Insert M3×5.7
  - `FST-Q07` × **24** — M2.5×4 Brass Standoff (JointRing PCB)
  - `FST-Q08` × **24** — ISO 7380 M2.5×6 Button Head (PCB Mount)
  - `FST-Q09` × **24** — ISO 4762 M4×14 Gr 12.9 (Rear Brake Mount)
  - `QDD-233` × **36** — ISO 4762 M3×8 Gr 12.9 (Stator Clamp)
  - `QDD-234` × **36** — Nord-Lock X3 Wedge Washer (M3)
  - `QDD-236` × **12** — Through-Bore Silicone Grommet Ø26
- **공구/치구:** ESD 접지 매트 & 손목 스트랩; 토크 드라이버 M3 (0.7 N·m) / M5 (9.5 N·m); DMM (MOSFET/전원 단락 체크)
- **토크 / 풀림방지:**
  - J-QDD-COV (Outer Shroud ×6): `M3` × 36 → **`0.70 N·m`** (Brass insert + EPDM preload)
  - J-QDD-OUT (Output Flange ×6): `M5` × 36 → **`9.50 N·m`** (Nord-Lock X5 + 2× Ø4 Dowel (audit max 9.8 N·m))
- **Poka-Yoke (오조립 방지):** 관통 중공 실리콘 그로밋(QDD-236, Ø26)을 먼저 끼워 링형 PCB 내경(ID 26) 손상 방지.
- **⚠ 안전 주의:** ANSI/ESD S20.20 필수: 6층 JointRing-6L FOC 보드(QDD-226) 장착 시 ESD 제어 필수.
- **QC 합격 기준:** 듀얼 오프축 엔코더(QDD-227) 동심도 확인 및 DMM 48V↔GND 단락 없음.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-08 — 발목/보조 QDC (6축) 하우징·베어링·감속기·모터 기계 조립 
- **모듈:** `ASM-200B` | **선행 단계:** 없음 (시작) | **예상 시간:** `35 min`
- **사용 부품 (7 PNs, 54 pcs):**
  - `QDC-251` × **6** — Compact Finned Housing (Ø96/Ø26)
  - `QDC-252` × **6** — Compact Output Flange (PCD 42)
  - `QDC-253` × **6** — Crossed Roller Bearing RB6013 (ID60/OD90/W13)
  - `QDC-254` × **6** — Compact 2-Stage 8:1 Planetary Sub-Kit
  - `QDC-255` × **6** — Frameless Outrunner Stator+Rotor Pair
  - `QDC-258` × **12** — Compact ROM Hard-Stop Pin Ø5×10
  - `QDC-262` × **12** — Through-Bore Silicone Grommet Ø22
- **공구/치구:** 베어링 프레스 & 내절단 장갑; MoS2 구리스 & LCR 미터
- **Poka-Yoke (오조립 방지):** 소형 ROM 하드스톱 핀(QDC-258, Ø5×10) 12개 누락 여부 육안 검수.
- **⚠ 안전 주의:** 프레임리스 스테이터/로터(QDC-255) 합체 시 손가락 끼임 주의.
- **QC 합격 기준:** 무부하 3회전 원활 작동 및 중공 그로밋(QDC-262) 밀착 확인.
- **작업자 / QC 서명:** `________` / `________` | **일시:** `____-__-__`

### EX-09 — JointRing-6L 소형 FOC PCBA·슈라우드·체결구 조립 (ESD 필수) `ESD`
- **모듈:** `ASM-200B` | **선행 단계:** `EX-08` | **예상 시간:** `28 min`
- **사용 부품 (9 PNs, 192 pcs):**
  - `QDC-256` × **6** — JointRing-6L Compact FOC PCB
  - `QDC-257` × **6** — Slim Compact PC/ABS Shroud + O-Ring
  - `FST-C01` × **36** — ISO 4762 M4×12 Gr 12.9 SHCS (Flange)
  - `FST-C02` × **12** — ISO 2338 Dowel Pin Ø3×8 (Locate)
  - `FST-C03` × **36** — ISO 10642 M3×8 CSK A4-80 (Cover)
  - `FST-C04` × **36** — Nord-Lock X4 Wedge Washer (M4)
  - `QDC-259` × **24** — M2.5×4 Brass Standoff (Compact PCB)
  - `QDC-260` × **24** — ISO 7380 M2.5×6 Button Head (Compact PCB)
  - `QDC-261` × **12** — DIN 471 External Snap Ring 24 mm
- **공구/치구:** ESD 접지 손목 스트랩 & 매트; 토크 드라이버 M3 (0.7 N·m) / M4 (4.9 N·m)
- **토크 / 풀림방지:**
  - Compact QDC Shroud: `M3` × 36 → **`0.70 N·m`** (EPDM O-ring preload)
  - Compact QDC Flange: `M4` × 12 → **`4.90 N·m`** (Loctite 243)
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
- **사용 부품 (21 PNs, 104 pcs):**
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
  - `FST-T01` × **4** — ISO 4762 M5×18 Gr 12.9 Pinch Bolt (Collar)
  - `FST-T02` × **4** — DIN 985 M5 Nylock Nut (Collar)
  - `FST-T03` × **12** — ISO 4762 M4×14 Gr 12.9 (Knee Clevis)
  - `FST-T04` × **4** — ISO 2338 Dowel Pin Ø3×10 (Knee Locate)
  - `FST-T05` × **8** — ISO 4762 M4×12 A4-80 (Thigh Cuff Boss)
  - `FST-T06` × **12** — ISO 7380 M3×6 Button Head (Cable Cover)
  - `FST-T07` × **20** — Nord-Lock X4 Wedge Washer (M4)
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
- **사용 부품 (17 PNs, 82 pcs):**
  - `SHK-401` × **2** — CNC Knee-Mating Shank Clevis (PCD 52)
  - `SHK-402` × **2** — CNC Ankle Stirrup Clevis (PCD 42)
  - `SHK-404` × **2** — Oval Shank Outer Tube (32×25, w=3.0)
  - `SHK-405` × **2** — Keyed Shank Inner Slider (3.5 mm wall, Y-axis Holes)
  - `SHK-406` × **2** — Teal Anodized Split-Clamp Collar + Cam
  - `SHK-407` × **2** — Quick-Release Spring Detent Pin Ø6
  - `SHK-408` × **2** — Contoured Tibia Cuff (H=115, 200°, 35mm CPN clr) + ±15mm ICR
  - `SHK-409` × **2** — Breathable Tibia Skin-Contact Pad
  - `SHK-410` × **8** — Snap-In Internal Cable Clip (PA66)
  - `FST-S01` × **12** — ISO 4762 M5×16 Gr 12.9 (Knee Output)
  - `FST-S02` × **4** — ISO 4762 M5×18 Gr 12.9 (Split Collar)
  - `FST-S03` × **8** — ISO 4762 M4×12 A4-80 (Tibia Cuff)
  - `FST-S04` × **4** — ISO 2338 Dowel Pin Ø4×10 (Upper Locate)
  - `FST-S05` × **16** — Nord-Lock X5 Wedge Washer (M5)
  - `FST-S06` × **8** — ISO 7380 M3×6 Button Head (Cable Clips)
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
- **사용 부품 (12 PNs, 88 pcs):**
  - `FT-501` × **2** — CFRP T700 Leaf-Spring AFO Sole (275×100)
  - `FT-502` × **2** — Ti-6Al-4V Coronal-Safe L-Yoke & Clevis (11/12/12.5 mm, 2×M6 @28)
  - `FT-504` × **8** — Compact Shear-Beam Load-Cell Puck
  - `FT-505` × **2** — Sealed FootGRF-4L Aluminum Pod + PCB
  - `FT-506` × **2** — Rigid-Flex Sensor Strip to 4 Load Cells
  - `FT-507` × **2** — Anti-Slip Molded Rubber Sole Tread
  - `FT-508` × **16** — ISO 10642 M4×10 CSK Gr 10.9 (Load Cells)
  - `FT-509` × **12** — ISO 4762 M4×12 Gr 12.9 (Stirrup PCD 42)
  - `FT-510` × **4** — ISO 2338 Dowel Pin Ø3×8 (Stirrup Locate)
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
  - `FST-M01` × **24** — Spare ISO 4762 M3/M4/M5 Captive Fastener Pack
  - `FST-M02` × **24** — Spare Nord-Lock X3/X4/X5 Washer Assort.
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
| `EX-01` | J-PEL-RAIL (MGN12H Rails) | `M3` | 16 | **2.15** | `2.2` | Nord-Lock X3 |
| `EX-01` | J-PEL-HIP (Width Arm Flange) | `M5` | 12 | **9.50** | `9.5` | Nord-Lock X5 + Loctite 243 (audit max 9.8 N·m) |
| `EX-03` | PelvicHub-8L & Connectors | `M3` | 12 | **0.70** | `2.2` | Brass insert + EPDM preload |
| `EX-04` | J-PEL-SHL (IP54 Shell) | `M3` | 12 | **0.70** | `2.2` | Brass insert + EPDM O-ring |
| `EX-05` | J-QDD-CRB (CRB Retainer ×6) | `M4` | 48 | **4.90** | `5.0` | Loctite 243 (star pattern) |
| `EX-07` | J-QDD-COV (Outer Shroud ×6) | `M3` | 36 | **0.70** | `2.2` | Brass insert + EPDM preload |
| `EX-07` | J-QDD-OUT (Output Flange ×6) | `M5` | 36 | **9.50** | `9.5` | Nord-Lock X5 + 2× Ø4 Dowel (audit max 9.8 N·m) |
| `EX-09` | Compact QDC Shroud | `M3` | 36 | **0.70** | `2.2` | EPDM O-ring preload |
| `EX-09` | Compact QDC Flange | `M4` | 12 | **4.90** | `5.0` | Loctite 243 |
| `EX-11` | J-THG-COL (Split Clamp Pinch) | `M5` | 4 | **9.50** | `9.5` | Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m) |
| `EX-12` | J-SHK-COL (Split Clamp Pinch) | `M5` | 4 | **9.50** | `9.5` | Nylock + Ø6 17-4PH Detent (audit max 9.8 N·m) |
| `EX-13` | J-FT-ANK (Ti-6Al-4V Stirrup ↔ Ankle QDC) | `M4` | 12 | **4.90** | `5.0` | Nord-Lock X4 + 2× Ø3 Dowel |

### 6.1 록타이트(Loctite)·체결 유지제 적용 기준표 (금속 vs 플라스틱 주의)

| 색상 | 등급 | 강도/유형 | 적용 부위 | 경화 (22°C) | 필수 수칙 / 금지 사항 |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **보라** | `Loctite 222` | 저강도 (분해용) | `M2–M2.5` PCB 스탠드오프, 엔코더 베젤, 소형 세트스크류 | `10 min / 24 h` | 육각홈 뭉개짐 없이 정비 가능 |
| **파랑** | `Loctite 243` | 중강도 (유분 내성) | **기본 표준**: `M3/M4/M5` 모터↔프레임, 플랜지, 레일, 클램프 | `10 min / 24 h` | 수공구 분해 가능 + `Dykem` 마킹 필수 |
| **빨강** | `Loctite 263` | 고강도 (영구 고정) | `Ti-6Al-4V` ROM 하드스톱 핀, 영구 스터드 | `10 min / 24 h` | 분해 시 `~250°C` 가열 필요(정비 볼트 금지) |
| **초록** | `Loctite 609` | 리테이닝 (원통) | `6802ZZ` / `RB8016` / `RB3510` 베어링 시트, 다웰 허브 | `10 min / 24 h` | 극박막 도포(전동체/씰 유입 금지) |
| **프라이머** | `Loctite SF 7649` | 활성제 | `Ti-6Al-4V`, `SS304/A4-80`, 경질 아노다이징 Al 등 부동태 금속 | `3–5 min` 건조 | 부동태 금속에 222/243/263 **도포 전 필수** |
| **금지** | **혐기성 금지** | 플라스틱 크래킹 | `PC/ABS` 커버, `PA12-CF30` 커프/패들, `POM` 버클 | **사용 금지** | 황동 인서트·`Nyloc`·스틸 백플레이트·`Loctite 425` 사용 |
| **점검** | `Dykem Cross-Check` | 토크 증표 페인트 | 최종 토크 완료된 전 구조 볼트 헤드 + 하우징 | 지촉건조 `5 min` | 풀림·미체결 육안 즉시 판별 |

### 6.2 나사 최소화(DFA) 및 체결 공구 통합 분석

- **체결 부품 집계:** 고유 PN `61`종 / 총 `1,012` pcs (규격별: `M2.5=118`, `M3=308`, `M4=272`, `M5=116`, `M6=48`)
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
| `QC-08` | 최종 질량 & 위생 | 목표 `35.86 kg (7 modules)`, ISO 10993 패드 | `______ g/kg` | ☐ |

## 8. 참고 문헌
- ISO 13485:2016 — Medical devices Quality Management Systems (Work Instructions & DHR)
- IEC 80601-2-78:2019 — Rehabilitation / Robotic Assistive Devices Safety
- ISO 4762 / DIN 912 & Nord-Lock Torque Guidelines
- ANSI/ESD S20.20-2021 — Electrostatic Discharge Control Program
