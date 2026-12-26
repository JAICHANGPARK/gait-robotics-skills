# 01. 무선 SoC/모듈 데이터시트 비교: Nordic `nRF` vs Espressif `ESP32`

보행 로봇과 스마트폰·태블릿 앱을 무선으로 연동할 때 가장 많이 채택되는 **Nordic Semiconductor (`nRF52840`/`nRF5340`/`nRF54L15`)**와 **Espressif (`ESP32-S3`/`ESP32-C6`)**의 데이터시트 기반 전기·무선·회로 설계 핵심 사양입니다.

---

## 1. 데이터시트 핵심 전기·RF 사양 비교 (Bluetooth SIG 최신 v6.0 / v6.1 / v6.2 반영)

> **Bluetooth SIG 공식 표준 타임라인:** **v6.0**(2024.09, Channel Sounding cm급 정밀 측위) · **v6.1**(2025.05, Randomized RPA 프라이버시) · **v6.2**(2025.11, **`375 µs` 초저지연 연결 간격**·Channel Sounding 보안 강화).

| 항목 | **`nRF54L15` (`NORA-B206` / `BL54L15`)** ⭐ | **`ESP32-C5` (`WROOM-1-N8`)** ⭐ | **`nRF5340` (`NORA-B10`)** | **`nRF52840` (`MDBT50Q`)** | **`ESP32-C6` (`WROOM-1`)** | **`ESP32-S3` (`WROOM-1`)** |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **통신 프로토콜** | **BLE 6.0 / 6.1 / 6.2** / Channel Sounding / 802.15.4 | **Dual-Band Wi-Fi 6 (2.4/5 GHz) + BLE 6.0** | BLE 5.3 / Thread / Zigbee | BLE 5.3 / Thread / Zigbee | Wi-Fi 6 (2.4 GHz) + BLE 5.3/6.0 | Wi-Fi 4 + BLE 5.0 |
| **CPU / 메모리** | 128 MHz Cortex-M33 + RISC-V, `1.5 MB` NVM / `256 KB` RAM | RISC-V (`240 MHz`), `8 MB` Flash | Dual Cortex-M33 (`128/64 MHz`), `1 MB` / `512 KB` | Cortex-M4F (`64 MHz`), `1 MB` / `256 KB` | RISC-V (`160 MHz`), `4–8 MB` Flash | Dual LX7 (`240 MHz`), `8–16 MB` Flash |
| **동작 전압** | `1.7–3.6 V` | `3.0–3.6 V` | `1.7–5.5 V` (`VDDH`) | `1.7–5.5 V` (`VDDH`) | `3.0–3.6 V` | `3.0–3.6 V` |
| **BLE TX 피크 (`0 dBm`)** | **`5.0 mA`** (DC/DC @ 3 V) | `140 mA` | `3.2 mA` | `4.8 mA` | `130 mA` | `187 mA` |
| **BLE TX 피크 (최대 출력)** | **`10.0 mA`** (`+8 dBm`) | **`331 mA`** (`+20 dBm`, 5 GHz Wi-Fi `~403 mA`) | `4.7 mA` (`+3 dBm`) | `14.8 mA` (`+8 dBm`) | `309 mA` (`+19 dBm`, Wi-Fi `~382 mA`) | `344 mA` (`+20 dBm`, Wi-Fi `~500 mA`) |
| **RX 수신 전류** | **`~3.3 mA`** | `~78 mA` | `~2.7 mA` | `~4.6 mA` | `~65–80 mA` | `~85–95 mA` |
| **On-Chip Balun** | 내장 (`50 Ω` + `π`-매치) | 모듈 통합 | 내장 | 내장 | 모듈 통합 | 모듈 통합 |
| **보안 / 권장 용도** | **PSA Certified Level 3** · **기본 BLE 권장** | **5 GHz 병원 저혼잡 Wi-Fi 6 권장** | 듀얼코어 BLE 5.3 호환 | 구형 BLE 5.3 호환 | 2.4 GHz 저가형 Wi-Fi 6 | 대용량 PSRAM 엣지 UI |

> **최신 선택 원칙:** 순수 **BLE 6.0 / 6.2 저전력·보안(PSA L3)·초소형 착용기**는 **`nRF54L15` (`NORA-B206` / `BL54L15`)**를 기본으로, 병원 내 **5 GHz Wi-Fi 6 클라우드 로그·빠른 대용량 OTA**가 필요하면 **`ESP32-C5-WROOM-1-N8`**를 우선 권장합니다. (`nRF5340`/`nRF52840`/`ESP32-C6`/`ESP32-S3`는 하위 호환 프로파일로 유지됩니다.)

---

## 2. 전원 버스트·디커플링 및 브라운아웃 방지

특히 `ESP32` 계열은 `300–500 mA`의 순간 TX 버스트 전류가 발생하므로, 소형 LDO(`300 mA`)를 붙이면 **부팅/페어링 시 브라운아웃 리셋**이 반복됩니다.

$$\Delta V_{\text{droop}} = \frac{I_{\text{burst}} \cdot t_{\text{reg\_resp}}}{C_{\text{bulk}}} + I_{\text{burst}} \cdot \text{ESR} < 100\text{ mV}$$

*(여기서 $t_{\text{reg\_resp}} \approx 10\,\mu\text{s}$는 벅/LDO 제어 루프가 부하 급변에 응답해 전류를 회복하기 전까지의 과도 구간입니다.)*

- **레귤레이터 용량:** `I_reg ≥ 2.0 × I_peak_burst` (`ESP32`: **`≥ 1.0 A` 벅 컨버터**, `nRF`: **`≥ 150 mA` 저잡음 벅/LDO**).
- **디커플링:** 전원 핀 최인접 `100 nF` + `1 µF` X7R MLCC, 모듈 전원 인입부 `22–47 µF` 벌크 커패시터(`ESR ≤ 25 mΩ`).

---

## 3. 크리스탈 부하 커패시턴스 수식 & 부팅 스트래핑 핀 주의

Bare SoC 설계 시 외부 크리스탈(`32 MHz` 고속 / `32.768 kHz` 저속) 부하 커패시터는 다음 식으로 정확히 계산합니다.

$$C_L = \frac{C_1 \cdot C_2}{C_1 + C_2} + C_{\text{stray}} \xrightarrow{C_1 = C_2} C_1 = C_2 = 2\,(C_L - C_{\text{stray}})$$

- 보통 $C_{\text{stray}} \approx 2\text{–}5\text{ pF}$를 가정하며, 예: $C_L = 12\text{ pF}, C_{\text{stray}} = 3\text{ pF} \Rightarrow C_1 = C_2 = 18\text{ pF}$ (`C0G/NP0` ±5% 권장).
- **`ESP32-S3` / `ESP32-C6` 스트래핑 핀 함정:** `GPIO0`(부트 모드), `GPIO45`(VDD_SPI 전압), `GPIO46`(ROM 로그) 등은 리셋 해제 순간 외부 풀업/풀다운으로 인해 부팅 실패·플래시 전압 오류가 날 수 있으므로, **모터 드라이버/EN 신호나 큰 커패시턴스 부하를 직접 물리지 않습니다.**
- **`nRF5340` / `nRF52840` 디버그:** `SWDIO`/`SWDCLK`/`RESET` 10-pin Tag-Connect 또는 Cortex-M SWD 패드를 항상 외부로 인출합니다.

---

## 4. 주의 및 규제 범위
사전 인증 모듈을 쓰더라도 최종 제품 조립 후 금속 하우징·배터리 배치·동일 대역 인접 회로가 있으면 **FCC Part 15 / CE RED / KC / TELEC** 불요복사·안테나 적합성 재시험(또는 호스트 통합 평가)이 필요합니다.
