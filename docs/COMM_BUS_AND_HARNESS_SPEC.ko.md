# 보행보조 로봇 관절↔중앙보드 통신 버스·케이블·신호무결성(SI) 규격서

> **생성 도구:** `skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py` (Pure Python 3 stdlib)
>
> **핵심 원칙:** 단일 종단(Single-Ended) `I2C`·`3.3 V UART`는 **2 m 로봇 하네스에서 RC 상승시간 초과·반사파 링잉·모터 PWM GND 바운스로 반드시 실패**하므로 **보드 내부(`< 0.15 m`)에만 제한**하고, 관절·발·목발 구간은 **`CAN-FD 5 Mbps` / `RS-485 1 Mbps` / `EtherCAT 100 Mbps` 차동 STP 케이블**로 전면 설계합니다.

## 1. `L = 2.0 m` 로봇 환경(모터 PWM `18 A` 인접) 프로토콜별 파형 비교

| 프로토콜 | 길이 | 속도 | 총 용량 `C_tot` | 상승시간 `t_r` | 반사계수 `\|Γ\|` | `ΔV_GND` | Eye Opening | 판정 | 주요 Failure / 비고 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **I2C** | 2.00 m | 0.40 Mbps | 252 pF | 1004 ns | 0.00 | 1.62 V | 0% | **FAIL** | RC rise time 1004 ns exceeds 300 ns limit (shark-fin edge); Single-ended noise margin collapsed (-0.63 V) due to ΔV_GND=1.62 V; Off-board I2C length 2.00 m > 0.35 m robot EMI limit |
| **UART** | 2.00 m | 1.00 Mbps | 252 pF | 17 ns | 0.75 | 1.73 V | 0% | **FAIL** | Single-ended 3.3V UART length 2.00 m > 0.50 m safe robot limit; Ground shift ΔV_GND=1.73 V causes false start bits (margin=-0.74 V); Line 2.00 m > L_crit=0.55 m without source-series damping (|Γ|=0.75) |
| **SPI** | 2.00 m | 2.00 Mbps | 252 pF | 14 ns | 0.46 | 1.51 V | 0% | **FAIL** | SPI length 2.00 m > 0.50 m max shielded limit; SPI needs 33-47 Ω source-series damping (L=2.00 m > L_crit=0.45 m); Off-board SPI > 0.15 m requires shielded cable with interleaved GND returns |
| **RS485** | 2.00 m | 1.00 Mbps | 252 pF | 30 ns | 0.00 | 0.20 V | 95% | **PASS** | 규격 충족 (Clean Eye) |
| **CANFD** | 2.00 m | 5.00 Mbps | 252 pF | 35 ns | 0.00 | 0.16 V | 100% | **PASS** | 규격 충족 (Clean Eye) |
| **ETHERCAT** | 2.00 m | 100.00 Mbps | 252 pF | 4 ns | 0.00 | 0.05 V | 97% | **PASS** | 규격 충족 (Clean Eye) |

## 2. GaitLite-W1 (<2 kg Hip Exo) — 링크별 통신 케이블 & 커넥터 정의

| Link ID | 경로 | 케이블 규격 | 커넥터 / 핀맵 | 종단·보호 회로 | 프레임·점유율 | SI 판정 (Eye) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `GL-BUS-01` | GaitLite-4L (J_ENC_L) ↔ Hip L AS5047P Encoder | Silicone 6-Core Braided Shielded 26 AWG (Flex ≥10M, R≥6×OD) | JST-GH 6P Keyed (3V3, GND, SCK, MISO, MOSI, CS_N) | 4× 47 Ω source-series damping + USBLC6-2SC6 ESD + shield @ hub GND | 16-bit Angle + CRC-4 @ 4 kHz (2.0 MHz SPI) (`12.8%`) | **PASS** (`91%`) |
| `GL-BUS-02` | GaitLite-4L (J_ENC_R) ↔ Hip R AS5047P Encoder | Silicone 6-Core Braided Shielded 26 AWG (Flex ≥10M, R≥6×OD) | JST-GH 6P Keyed (3V3, GND, SCK, MISO, MOSI, CS_N) | 4× 47 Ω source-series damping + USBLC6-2SC6 ESD + shield @ hub GND | 16-bit Angle + CRC-4 @ 4 kHz (2.0 MHz SPI) (`12.8%`) | **PASS** (`91%`) |
| `GL-BUS-03` | GaitLite-4L (J_CAN) ↔ External Dock / Smart BMS / Debug Trunk | PUR STP 120 Ω (2×24 AWG CAN + 2×20 AWG 5V/GND, R≥8×OD) | JST-GH 4P Keyed (CANH, CANL, 5V, GND) | TCAN1044V + ACM2012 CMC + PESD2CAN ESD + Split 60.4+60.4 Ω + 4.7 nF | CAN-FD 64B Telemetry/BMS @ 1 kHz (1/5 Mbps) (`14.5%`) | **PASS** (`100%`) |
| `GL-BUS-04` | GaitLite-4L On-Board (U_MCU ↔ ICM-42688-P + BMM350) | 4L PCB Microstrip (< 40 mm, L2 solid GND reference) | Soldered LGA-14 + WLCSP-9 (dedicated 1.8 V TPS7A2018 LDO) | 4.7 kΩ I2C pull-ups (BMM350 < 25 mm) · ≥ 40 mm motor keepout | 1 kHz 9-Axis IMU Fusion (SPI + 400 kHz local I2C) (`6.4%`) | **PASS** (`93%`) |

## 2. 12-DOF Clinical Complete-SCI Exoskeleton (100 kg) — 링크별 통신 케이블 & 커넥터 정의

| Link ID | 경로 | 케이블 규격 | 커넥터 / 핀맵 | 종단·보호 회로 | 프레임·점유율 | SI 판정 (Eye) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `EXO-BUS-01` | PelvicHub-8L (J_CAN_L) → Hip/Knee/Ankle JointRing-6L (L) → FootGRF-4L (L) | PUR STP 120 Ω Continuous-Flex (2×24 AWG CAN + 2×22 AWG STO/GND, R≥8×OD) | JST-GH 4P / M12 Keyed (CANH, CANL, STO_A, GND) | TCAN1044V + ACM2012 CMC + PESD2CAN + Split 60.4+60.4 Ω + 4.7 nF @ Hub & Foot | CAN-FD 64B (6× Joint State/Torque + 4-ch 24b GRF + IMU) @ 1 kHz (5 Mbps) (`38.2%`) | **PASS** (`100%`) |
| `EXO-BUS-02` | PelvicHub-8L (J_CAN_R) → Hip/Knee/Ankle JointRing-6L (R) → FootGRF-4L (R) | PUR STP 120 Ω Continuous-Flex (2×24 AWG CAN + 2×22 AWG STO/GND, R≥8×OD) | JST-GH 4P / M12 Keyed (CANH, CANL, STO_A, GND) | TCAN1044V + ACM2012 CMC + PESD2CAN + Split 60.4+60.4 Ω + 4.7 nF @ Hub & Foot | CAN-FD 64B (6× Joint State/Torque + 4-ch 24b GRF + IMU) @ 1 kHz (5 Mbps) (`38.2%`) | **PASS** (`100%`) |
| `EXO-BUS-03` | PelvicHub-8L (J_CRUTCH) ↔ CrutchUI-2L (4-Btn HMI + 3 LEDs) | PUR STP 120 Ω Tether (2×26 AWG A/B + 2×24 AWG 3V3/GND, coiled flex) | JST-GH 4P / M8 Keyed (3V3, GND, RS485_A, RS485_B) | THVD1450DR + SM712/SOT-23 ESD + 120 Ω end term + 470 Ω (3.3V) fail-safe bias + 3rd GND | RS-485 16B Packet + CRC-16 @ 200 Hz (1 Mbps) (`3.8%`) | **PASS** (`95%`) |
| `EXO-BUS-04` | PelvicHub-8L (J_ETH1 / M12) ↔ External Clinical PC / RT-PREEMPT Host | Cat6A Flex 100 Ω PUR STP (M12 X-Code / RJ45) | RJ45 Magnetics (ARJP11A) / M12 IP67 | LAN9252 4× 49.9 Ω + 1.5 kVrms Transformer Isolation | EtherCAT 100BASE-TX PDO Sync @ 2 kHz (100 Mbps) (`11.4%`) | **PASS** (`97%`) |

## 3. 오실로스코프 벤치 검증 체크리스트

1. **프로브 접지:** 15 cm 악어클립 금지 → 수신단 핀 바로 옆 **짧은 스프링 그라운드 팁** 사용.
2. **차동 측정:** `CAN-FD`·`RS-485`는 `CH1=CANH/A`, `CH2=CANL/B` 연결 후 **`MATH = CH1 − CH2`** 로 아이 다이어그램 확인.
3. **종단 저항 DC 점검:** 전원 OFF 상태에서 `CANH–CANL` / `A–B` 저항 **`60 Ω ±2 Ω`** (양 끝단 `120 Ω × 2` 병렬) 확인.
4. **부하 시험:** 모터 OFF 기준 파형과 **50–100% PWM 부하 인가 시 파형**을 모두 저장 (`오버슈트 < 20%`, `Eye ≥ 60%`).
