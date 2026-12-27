# 보행보조 로봇 전장부(Electrical System) & 통신 하네스 통합 설계서

> **생성 및 검증 도구:** `gait-robot-electrical-system-harness` (`electrical_system_harness_designer.py` + `cable_fire_and_protection_validator.py`) & `gait-robot-comm-bus-signal-integrity` (`comm_bus_si_analyzer.py`)
>
> **웹 리서치 반영:** TI `TCAN1044V` (`5 Mbps` CAN-FD split `60.4+60.4 Ω + 4.7 nF`, **drop stub `≤ 0.10 m`**), TI `THVD1450` (`3.3 V` RS-485 fail-safe **`R_FS = 470 Ω` 1%** + 전용 **3rd signal GND**), 연속 굴곡 **`PUR Class-6` 케이블 (`≥ 8× OD`)**, `360°` EMC 쉴드 백셸, 프리차지(`20 Ω`), `I²t` 주/분기 퓨즈 협조, **IEC 60601-1 `2×MOPP` / Dual-NC STO**.

![전장부 단선결선 및 통신 버스 통합 아키텍처](../assets/electrical_harness_and_comm_architecture.png)

## 1. 두 로봇의 배터리·보호·프리차지·`I²t` 전장 스펙

| 항목 | `GaitLite-W1` (일상 경량 힙보조) | `12-DOF Clinical Exo` (100 kg 완전마비) |
| :--- | :--- | :--- |
| **배터리 팩 (`S×P`)** | `6S1P` `21700` Li-ion (`21.6 V`, `4.5 Ah`, `97.2 Wh`) | `15S2P` `32700` LiFePO4 (`48.0 V`, `12.0 Ah`, `576 Wh`) |
| **주 퓨즈 / 분기 협조** | `15 A` 메인 퓨즈 (`F_BAT` + `F_VBUS 5A`) · `W1~W3` **AWG 16** | **섀시 `48V PDB` (`XT90 60A MIDI`)** → `W2/W3 AWG 12 (35A)` 직결(`JointRing`/`FootGRF`) + `XT60 15A` 허브 분기(`PelvicHub F_48V 15A`) |
| **`cable_fire_audit.json`** | **`all_segments_ok_under_main_fuse_only: true`** (`branch_needed: []`) | **`all_segments_ok_under_main_fuse_only: true`** (`branch_needed: []`) |
| **DC-Link 프리차지** | `20 Ω` → 돌입전류 **`360 A → 1.08 A` (`220 ms`, `0.51 J`)** | `20 Ω` → 돌입전류 **`800 A → 2.40 A` (`220 ms`, `2.53 J`)** |
| **하네스 외피 / 굴곡** | `UL 3135` 200°C 실리콘 / `PUR STP` (`PVC` 전면 금지) | `UL 3135` 200°C 실리콘 / `PUR Class-6` 연속 굴곡 (`≥ 8× OD`) |
| **안전 체인 / 보호등급** | `IP42` (실링 오링 `IP54`) · SW+HW STO · **USB-C PD 3.0 `STUSB4500` 65W + `BQ76942` 6S BMS** | `IP54` · **이중채널 NC E-Stop → HW STO** · **외장 `2×MOPP 58V` + `BQ25756/BQ76952` 15S BMS 인터록** |

> **상세 배터리·BMS·충전 설계서:** [`BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md`](BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) | **종합 발주 감사 보고서:** [`PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md`](PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md)

## 2. `GaitLite-W1` 와이어 하네스 절단표 & 커넥터 핀맵

- 상세 원본: `electrical_system_spec.json` (`$SCRATCH/lightweight-daily-hip-robot/electrical_harness/electrical_system_spec.json`), `wire_harness_cutlist.csv` (`$SCRATCH/lightweight-daily-hip-robot/electrical_harness/wire_harness_cutlist.csv`), `connector_pinout_table.csv` (`$SCRATCH/lightweight-daily-hip-robot/electrical_harness/connector_pinout_table.csv`), `cable_fire_audit.json` (`$SCRATCH/lightweight-daily-hip-robot/electrical_harness/cable_fire_audit.json`)

| ID | 구간 | 신호 등급 | 규격 / 도체수 | 길이 | `I_cont / I_pk` | 커넥터 (키잉) | 퓨즈 협조 / SI |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| `W1` | `BAT_PACK ↔ WAIST_PCB` | Power | **`AWG 16`** ×2 `UL 3135` | `0.18 m` | `4 / 14 A` | `XT30-M / XT30-F` | **PASS** (`I²t 115×`) |
| `W2` | `WAIST_PCB ↔ L_HIP_QDD` | Motor PWM | **`AWG 16`** ×3 `UL 3135` | `0.22 m` | `4 / 14 A` | `MicroFit-3P` | **PASS** (업그레이드 완료) |
| `W3` | `WAIST_PCB ↔ R_HIP_QDD` | Motor PWM | **`AWG 16`** ×3 `UL 3135` | `0.22 m` | `4 / 14 A` | `MicroFit-3P` | **PASS** (업그레이드 완료) |
| `W4` | `WAIST_PCB ↔ L_R_ENC` | Damped SPI | **`AWG 26`** ×6 Shielded | `0.30–0.32 m` | `0.2 / 0.5 A` | `JST-GH-6P` | **PASS** (`47 Ω + ESD`) |
| `W5` | `ESTOP_SW ↔ WAIST_STO` | Dual-NC STO | **`AWG 24`** ×4 Twisted | `0.28 m` | `0.1 / 0.2 A` | `JST-GH-4P` | **PASS** |
| `CAN` | `J_CAN ↔ Dock / BMS` | `CAN-FD 5M` | `PUR STP 120 Ω` (`2×24 + 2×20`) | `1.50 m` | `0.5 A` | `JST-GH-4P` | **PASS** (`Split 60.4+60.4Ω+4.7nF`) |

## 3. `12-DOF Clinical Exo` 와이어 하네스 절단표 & 커넥터 핀맵

- 상세 원본: `electrical_system_spec.json` (`$SCRATCH/heavy-sci-100kg-robot/hardware/electrical_harness/electrical_system_spec.json`), `wire_harness_cutlist.csv` (`$SCRATCH/heavy-sci-100kg-robot/hardware/electrical_harness/wire_harness_cutlist.csv`), `connector_pinout_table.csv` (`$SCRATCH/heavy-sci-100kg-robot/hardware/electrical_harness/connector_pinout_table.csv`), `cable_fire_audit.json` (`$SCRATCH/heavy-sci-100kg-robot/hardware/electrical_harness/cable_fire_audit.json`)

| ID | 구간 | 신호 등급 | 규격 / 도체수 | 길이 | `I_cont / I_pk` | 커넥터 (키잉) | 퓨즈 협조 / SI |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| `W1` | `BAT_PACK ↔ BACKPLANE` | Power `48V` | **`AWG 10`** ×2 `UL 3135` | `0.28 m` | `16 / 42 A` | `XT90-M / XT90-F` | **PASS** (`I²t 1,860×`) |
| `W2/W3` | `BACKPLANE ↔ L/R_6DOF_TRUNK` | Power `48V` | **`AWG 12`** ×2 `UL 3135` | `1.25 m` | `8 / 24 A` | `MegaFit-2P` / `XT60E-M` | **PASS** (`I²t 736×`) |
| `W4/W5` | `BACKPLANE ↔ L/R_HOLDING_BRAKES` | Brake `24V` | **`AWG 16`** ×2 `UL 3135` | `1.20 m` | `2 / 4 A` | `MicroFit-BRK-2P` | **PASS** (업그레이드 완료) |
| `W6/W7` | `BACKPLANE ↔ L/R_LEG_BUS` | `CAN-FD 5M` | `PUR STP 120 Ω` (`2×24 + 2×22`) | `1.85 m` | `0.35 A` | `M12-A / JST-GH-4P` | **PASS** (`Stub≤0.1m`) |
| `RS485` | `PelvicHub ↔ CrutchUI-2L` *(선택형 듀얼모드)* | `RS-485 1M` | `PUR STP 120 Ω` (`A,B,5V,GND`) | `2.20 m` | `0.2 A` | `M8 / JST-GH-4P` *(미연결 시 IP54 캡)* | **PASS** (`5V` + `470 Ω Bias`) |
| `ETH` | `PelvicHub ↔ RT-PREEMPT Host` | `EtherCAT` | `Cat6A Flex 100 Ω PUR STP` | `5.00 m` | — | `M12-X / RJ45 Mag` | **PASS** (`1.5 kVrms Iso`) |

## 4. 3-Zone EMI 물리 격리 및 `360°` 실드 접지 수칙

1. **Zone 1 (High `dV/dt`):** `48 V` DC 버스 및 BLDC UVW 모터 상선 — 프레임 외측 채널 고정.
2. **Zone 2 (Differential Digital):** `CAN-FD` / `RS-485` / `EtherCAT` STP — Zone 1과 **`≥ 30 mm` 이격**, 교차 시 **`90°` 직교 교차**.
3. **Zone 3 (Microvolt Analog):** `FootGRF` 로드셀 브리지 / sEMG — 개별 차폐선 + `RC` 안티에일리어싱 필터.
4. **`360°` EMC 백셸 접지:** 피그테일 금지! **마스터 허브 측 한쪽 끝에만 `360°` 클램프 접지**, RS-485는 반드시 **별도의 3번째 신호 GND 심선** 연결.

> ⚠️ **인증 고지:** 본 설계 문서는 교육·연구·시제품 검토용이며, 실제 인체 임상 적용 전 공인 시험기관의 **IEC 60601-1 / IEC 60601-1-2 EMC / IEC 80601-2-78** (또는 **ISO 13482**) 시험 및 단락/열포화 실측이 필수입니다.


---

## Rev 3.2 3D B-Rep 케이블 하네스 & ISO 128 Nailboard 조립도

- **`GaitLite-W1` 하네스 (`GW1-HAR-001`):** `gaitlite_w1_cable_harness.step` (`$SCRATCH/lightweight-daily-hip-robot/cad/gaitlite_w1_cable_harness.step`) (`28` solids, `valid=True`) · [`gaitlite_cable_harness_assembly.png`](../assets/gaitlite_cable_harness_assembly.png) — `W1`(`XT30`), `W2/W3`(`MicroFit-3P`), `W4_L/R`(`JST-GH-6P` `AS5047P` 차폐 SPI), `W5`(`JST-GH-4P` NC E-Stop), `W6_BMS`(`JST-GH-4P` I2C+NTC), `W7_CAN`(`JST-GH-4P` CAN-FD 5 Mbps).
- **`12-DOF Exo` 3-Zone EMI 하네스 (`EXO-HAR-001`):** `exo12dof_cable_harness.step` (`$SCRATCH/heavy-sci-100kg-robot/hardware/brep_assemblies/exo12dof_cable_harness.step`) (`54` solids, `valid=True`) · [`exo12dof_cable_harness_assembly.png`](../assets/exo12dof_cable_harness_assembly.png) — `W1`(`XT90`), `W2/W3`(`MegaFit-2P` 48V + `140 mm` 신축 루프), `W4/W5`(`24V` 브레이크), `W6/W7`(`M12-D-4P`/`JST-GH-4P` CAN-FD 데이지체인), `W8/W9`(`4× GRF` + `100 mm` 슬랙), `W10`(`M8-4P` Dual-NC STO), `W11`(`RS-485` CrutchUI), `W12`(`58V_MED_DOCK` 인터록).
- **신규 자동 생성 스킬:** [`cable_harness_nailboard_generator.py`](../skills/gait-robot-electrical-system-harness/scripts/cable_harness_nailboard_generator.py) (Pure Python 3 stdlib).
