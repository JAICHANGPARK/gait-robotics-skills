# 01. 배터리 팩, 전원 분배(Power Tree) 및 E-Stop/STO 안전 체인

보행 로봇의 전장부(Electrical System)는 개별 PCB 설계를 넘어 **배터리 안전, 주 퓨즈/프리차지, 멀티 레일 전원 분배, 이중화 E-Stop/STO 안전 체인, 충전기 인터록**을 하나의 신뢰성 있는 단일선도(single-line diagram)로 통합하는 단계입니다.

---

## 1. 배터리 화학종 선정: Li-ion 21700 vs LiFePO4

| 항목 | **Li-ion 21700 (NMC/NCA)** | **LiFePO4 (LFP 32700 등)** |
| :--- | :--- | :--- |
| 공칭 / 만충 / 종지 전압 | `3.6 V` / `4.2 V` / `3.0 V` | `3.2 V` / `3.65 V` / `2.5 V` |
| 에너지 밀도 | **매우 높음** (`~240–270 Wh/kg`) | 중간 (`~130–160 Wh/kg`) |
| 수명 / 열안정성 | 양호 (`500–800` 사이클) | **매우 우수** (`2000+` 사이클, 열폭주 내성) |
| 권장 플랫폼 | **초경량 일상 보조기(`< 3 kg`)**, 편측 AFO, 경량 6-DOF | **병원용 12-DOF 완전마비 외골격**, 다수 환자 교대 운용 |
| 대표 직렬 구성 | `6S` (`21.6 V`), `7S` (`25.2 V`), `13S` (`46.8 V`) | `8S` (`25.6 V`), `15S` (`48.0 V`) |

---

## 2. `S×P` 배터리 팩 및 주 퓨즈(Main Fuse) 사이징 수식

1. **총 에너지 / 사용 가능 에너지 (`DoD = 85%` 기준):**
   $$E_{\text{nom}} = (S \cdot V_{\text{cell, nom}}) \cdot (P \cdot C_{\text{cell}}), \quad E_{\text{usable}} = 0.85 \cdot E_{\text{nom}}$$
2. **예상 운용 시간:**
   $$t_{\text{runtime}} = \frac{E_{\text{usable}}}{P_{\text{avg, system}}}$$
3. **연속 / 피크 C-rate 검증:**
   $$I_{\text{pack, cont}} = \frac{P_{\text{avg}}}{V_{\text{nom}}}, \quad C_{\text{cont}} = \frac{I_{\text{pack, cont}}}{P \cdot C_{\text{cell}}} \le C_{\text{cell, max}}$$
   - 셀 및 팩은 반드시 **IEC 62133-2** 안전 요구사항을 충족하고, Smart BMS가 **셀별 과전압(OV)·저전압(UV)·과전류(OC)·과온(OT)·밸런싱**을 수행해야 합니다.
4. **주 퓨즈(Main Fuse) 정격:**
   $$1.25 \cdot I_{\text{pack, cont}} \le I_{\text{fuse}} < I_{\text{ampacity, trunk wire}}$$
   - 블레이드/볼트다운 차량용 DC 퓨즈(또는 정격 DC 차단용량 확인 퓨즈)를 **배터리 (+) 단자 바로 인접 위치**에 직렬 배치합니다.

---

## 3. 시스템 전원 분배 레일 (Power Distribution Rails)

```text
[Battery Pack (IEC 62133-2 + Smart BMS)]
   └── [Main Fuse] ── [Pre-charge Resistor / Bypass Contactor or e-Fuse]
          ├── [48 V / 24 V High-Current Bus] ── [Brake Chopper + TVS] ──▶ Joint Motor Drivers
          ├── [24 V Isolated/Regulated Buck] ──▶ Mechanical Holding Brakes (12-DOF Complete SCI)
          ├── [12 V Buck] ──▶ SBC (Linux RT-PREEMPT / ROS 2) & Cooling Fan
          ├── [5 V / 3.3 V Low-Noise Buck] ──▶ MCU, Dual Encoders, IMU, CAN-FD/EtherCAT PHY
          └── [2×MOPP Isolated DC-DC] ──▶ Type-BF sEMG / Skin Sensor AFE
```

---

## 4. 이중화 안전 체인 (Dual-Channel NC E-Stop + Charger Interlock)

- **E-Stop 구성 (ISO 13849-1 이중화 아키텍처 개념):**
  - 본체(환자/프레임 접근부) E-Stop과 **치료사 펜던트(therapist pendant)**, 필요 시 **데드맨 스위치(dead-man switch)**를 **2채널 상시 닫힘(NC, Normally Closed)** 접점으로 직렬 구성합니다.
  - 단선·접촉 불량 시에도 즉시 안전 상태(Safe Torque Off)로 전이(fail-safe)됩니다.
- **하드웨어 STO 직접 연동:** E-Stop 및 안전 릴레이 출력은 MCU/ROS 2 소프트웨어를 거치지 않고 **게이트 드라이버 `EN_GATE` / 메인 드라이브 전원 레일을 물리적으로 차단**합니다.
- **AC 충전기 인터록(Charger Motion Interlock):** 유선 AC 충전기가 꽂힌 상태에서는 감지 핀/리드 스위치가 메인 구동기 릴레이를 차단해, **충전 중 오작동·감전 위험**을 원천 방지합니다(공인 `2×MOPP` 의료용 유선 운전 인증 제품 제외).

---

## 5. 기성품(COTS) 팩 vs 자체 셀 조립(DIY/OEM) 선정, 셀 스펙·단가 기준 및 조립 안전 규칙

시제품·소량 양산 단계에서는 기성품(COTS) 완성팩과 셀 단위 자체 조립(DIY/OEM) 두 경로를 명확히 구분해 BOM·단가·조립 가이드를 모두 제공해야 합니다.

| 셀 모델 | 화학종 / 치수 | 용량 / 연속 방전 | AC IR | 참고 단가 (USD) | 권장 용도 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`32700 6 Ah`** (`IFR32700`) | LFP / `Ø32.2×70.5 mm` (`145 g`) | `6.0 Ah` / `18 A` (`3C`) | `≤ 8–15 mΩ` | `$3.50–$5.50` 도매 | `15S4P` Heavy `48 V 24 Ah / 72 A` 표준 |
| **`EVE 33140 15 Ah`** (`C33`) | LFP / `Ø33.3×140.8 mm` (`267 g`) | `15.0 Ah` / `15 A` std (`45 A` pk) | `≤ 3.0 mΩ` | `$3.50–$9.00` | `15S2P` `30 Ah / 1,440 Wh` (**용접 절반!**) |
| **`A123 ANR26650M1B`** | LFP / `Ø26×65 mm` (`76 g`) | `2.5 Ah` / **`50 A`** | 초저저항 | `$5.50–$7.00` | 초고출력/저온 의료용 레퍼런스 |
| **`Molicel P45B (21700)`** | NMC / `Ø21.5×70.1 mm` (`70 g`) | `4.5 Ah` / **`45 A`** | 저저항 | `$5.50–$8.00` | 초경량 `<3 kg` 보조기 레퍼런스 |

- **고전류 버스바 규칙 (`≥ 50 A`):** 단일 `0.15 mm` 니켈도금강 사용을 **금지**하고, **`0.2 mm` 구리 + `0.15 mm` 순니켈 샌드위치 버스바** + 피쉬페이퍼 + `1.0 mm FR4/G10` + `0.5 mm Formex GK-17` 절연을 적용합니다.
- **이중 BMS 충돌 방지 (COTS 적용 시):** 기성품 팩에 이미 Smart BMS가 내장된 경우, 로봇 본체의 `bms_4l` 보드를 반드시 우회해 **충·방전 OCP 오작동**을 차단합니다.
- **`15S` vs `16S` 회생 초퍼 전압 정합:** `15S LiFePO4 (54.75 V max)` → `56.4 V ON / 54.9 V OFF`, `16S LiFePO4 (58.40 V max)` → **`59.5 V ON / 58.0 V OFF`** 로 `TLV431` 분압 저항을 반드시 재설정합니다.
- **소비자용 기성팩 전류 함정:** `20 A`급 소형 `48 V` 기성팩은 `150 kg` Heavy 보행 피크에서 BMS OCP가 차단되므로 반드시 **`≥ 60–80 A` 연속 BMS** 또는 벤치 테스트 한정으로 표기합니다.

## 6. 참고 표준
- **IEC 62133-2** / **UN38.3** / **UL 2580** (리튬 이차전지 안전 및 운송)
- **IEC 60601-1** / **IEC 80601-2-78** (의료·재활 로봇 전기/안전)
- **ISO 13849-1** (기계 안전 제어시스템 이중화 개념) / **ISO 13482** (개인케어 로봇)
