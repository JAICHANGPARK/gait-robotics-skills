# 16 — BLE / Wi-Fi 전파인증 하드웨어·회로 설계, `SAR`/`MPE` 및 오픈소스 EM 시뮬레이션 스택 (`v1.43.0`)

본 문서는 보행로봇에 **BLE 6.0/6.2** 및 **Wi-Fi 6 (2.4/5 GHz)** 를 탑재할 때 필수적인 **5대 전파인증 하드웨어/회로 설계**, **웨어러블 인체 밀착 `SAR`/`MPE` 면제 경계**, 그리고 **오픈소스 무선 전파·전자기장(EM) 시뮬레이션 툴체인**을 정리한 기술 문서입니다.

- **전파인증·모듈·SAR·PCB RF 감사기:** [`emc_kc_and_grounding_analyzer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/emc_kc_and_grounding_analyzer.py) (`references/02`)
- **무선 회로/KiCad 회로도/BOM 설계기:** [`wireless_ble_circuit_and_app_designer.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py) (`references/04`)
- **오픈소스 RF/EM 시뮬레이션 자동 생성기:** [`rf_opensource_em_sim_exporter.py`](../skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py)
- **PCB 발주 전 20게이트 + RF 인증 감사:** [`pcb_14point_preorder_auditor.py`](../skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py)

---

## 1. 5대 전파인증 하드웨어·회로 보강 요소

| # | 보강 영역 | 구현 내용 | 대응 규격 |
| :-: | :--- | :--- | :--- |
| **1** | **사전인증 모듈 재사용 판별** | `evaluate_modular_approval()` — 모듈 인증 여부, 안테나 타입/이득(`<= 2.5 dBi`), **`SMA` 위반 vs `RP-SMA`/내장 `U.FL`**, 동시 송신(IMD/SAR), 호스트 PWM 공존 시험 자동 판정 | KC `KS X 3126` · **FCC 15.203 / 15.247** · CE RED `EN 300 328` · TELEC `ARIB STD-T66` · SRRC |
| **2** | **RF 프런트엔드 & 고조파 억제** | KiCad 회로도(`B7_RF_CERT_TEST`) 및 BOM에 **`FL_RF` 고조파 LPF**(`Johanson 2450LP14A100` / `TDK DEA165950LT-5040A1`), `π`-매칭, **`SH_RF` EMI 실드 캔**, `±10 ppm` 크리스탈 가드 링 자동 포함 | 2차(`4.9 GHz`)·3차(`7.35 GHz`) 스퓨리어스 억제 |
| **3** | **웨어러블 인체 밀착 `SAR` / `MPE`** | `evaluate_wearable_sar_mpe()` — **`BLE +8 dBm @ 10 mm`** 면제 vs **`Wi-Fi +20 dBm @ 10 mm`** 백오프 권고, **동시 송신(BLE+Wi-Fi) 합산비** 자동 산출 | **FCC KDB 447498** · **EU EN 62479** · **KC RRA** |
| **4** | **시험소 제출용 RF 테스트 회로** | **`J_SWF` (`MM8130-2600`) 전도 시험 포트 + `0 Ω` 안테나 절체 점퍼 (`R_RF_JMP`)**, **`J_DTM` 4핀 UART 테스트 헤더**(Bluetooth DTM / ESP32 RF Test Mode) 자동 삽입 | 시험소 전도 전력·대역외 방사·수신 감도 측정 |
| **5** | **실제 `.kicad_pcb` RF 인증 린터** | `audit_pcb_rf_certification()` & `audit_board_rf_cert_hardware()` — 안테나 킵아웃 내 신호선 침범, **`2.45 GHz (<= 4.0 mm)` / `5.8 GHz (<= 1.6 mm)`** `λ_g/20` 비아 펜스, RF 넷 `90°` 벤드, 필터·테스트 포트 유무 검사 | KC / FCC / CE RED Pre-Compliance |

---

## 2. 오픈소스 무선 전파·EM 시뮬레이션 스택 (`rf_opensource_em_sim_exporter.py`)

상용 HFSS / CST 라이선스 없이도 **실제 풀웨이브 전자기장(FDTD/FEM) · 회로 · 네트워크 분석**을 수행할 수 있도록 7종 오픈소스 툴을 통합하고 **6개의 즉시 실행 가능한 시뮬레이션 파일**을 자동 생성합니다. (해석적 사전 점검 수치는 풀웨이브 FDTD/FEM 결과와 엄격히 분리 표기합니다.)

```mermaid
flowchart LR
  K["KiCad .kicad_pcb / Gerber"] --> G["gerber2ems (Antmicro)"]
  G --> O["openEMS + CSXCAD (3D FDTD)"]
  K --> P["AWS Palace (3D FEM Cavity/Shield)"]
  O --> S["scikit-rf (.s1p/.s2p, VSWR, Smith)"]
  O --> V["ParaView / Fairbeam (3D E/HViz)"]
  N["Ngspice RF (Pi-Match + LPF AC)"] --> S
```

| 오픈소스 도구 | 해석 방식 | 보행로봇 활용처 | 저장소 |
| :--- | :--- | :--- | :--- |
| **`openEMS` + `CSXCAD`** | 3D FDTD (풀웨이브) | PCB 모노폴/MIFA `S11`, `NF2FF` 3D 방사 패턴, 인체 팬텀 근접 SAR 박스 | `github.com/thliebig/openEMS-Project` |
| **`gerber2ems`** | Gerber/Drill → openEMS 브리지 | KiCad 제조 파일을 3D EM 메쉬로 자동 변환 | `github.com/antmicro/gerber2ems` |
| **`Palace` (AWS)** | 병렬 3D FEM | RF 실드 캔·금속 하우징 공동 공진 및 S-파라미터 | `github.com/awslabs/palace` |
| **`scikit-rf` (`skrf`)** | RF 네트워크 분석 | `.s1p`/`.s2p` 임피던스 대역폭(`-10 dB`), VSWR, Smith 차트, 실측 VNA 비교 | `github.com/scikit-rf/scikit-rf` |
| **`Ngspice` (RF AC)** | SPICE 회로 시뮬레이션 | `π`-매칭 + 5차 LPF 2/3차 고조파 감쇠(`100 MHz – 10 GHz`) | `ngspice.sourceforge.io` |
| **`Elmer FEM`** | 다중물리 FEM | 와전류·모터↔RF 유도 결합·RF 발열 | `github.com/ElmerCSC/elmerfem` |
| **`ParaView` + `Fairbeam`** | 3D 필드 가시화 / GUI | E/H 필드·표면전류 시각화 및 안테나 튜닝 | `paraview.org` |

> **정식 인체 SAR 인증 참고:** 최종 규격 인증용 해부학적 1g/10g 인체 모델 SAR 시험(`IEC/IEEE 62209-1528`)에는 **Sim4Life** 등 상용 인체 팬텀 해석 또는 공인 시험소 측정이 필수입니다.

---

## 3. 실행 예시

```bash
# 1) BLE/Wi-Fi 전파인증 모듈·SAR·5개국 매트릭스 데모 & 실제 .kicad_pcb RF 감사
uv run python skills/gait-robot-wireless-ble-mobile-control/scripts/emc_kc_and_grounding_analyzer.py --demo
uv run python skills/gait-robot-wireless-ble-mobile-control/scripts/emc_kc_and_grounding_analyzer.py --pcb board.kicad_pcb --rf-cert --max-freq-ghz 5.8

# 2) 전파인증 대응 RF 회로도(B7_RF_CERT_TEST)·BOM·GATT·C99 브리지 생성
uv run python skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py \
  --profile complete_sci_12dof --wifi --body-sep-mm 15 --out-dir ./wireless_out

# 3) openEMS / gerber2ems / AWS Palace / Ngspice RF / scikit-rf 6파일 시뮬레이션 팩 생성
uv run python skills/gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py \
  --band-ghz 2.45 --enclosure aluminum --body-sep-mm 12 --tx-dbm 8 --out-dir ./em_sim_out
```
