# 03. BLE GATT 프로파일, 실시간 MCU `CRC-16` 안전 브리지 & 모바일 앱 보안/OTA

스마트폰 앱과 무선 칩(`nRF`/`ESP32`)이 **환자의 실시간 균형/토크 루프에 직접 개입하면** 패킷 지연·끊김·오작동·해킹이 곧 낙상으로 이어집니다. 본 문서는 **완전한 계층 격리(Layer-2 UX ↔ Layer-0/1 실시간 안전)** 프로토콜을 정의합니다.

---

## 1. 계층 격리 아키텍처

```mermaid
flowchart LR
  APP["스마트폰 앱 (Flutter / iOS / Android)"] <-->|"BLE 5.x LE Secure Connections"| RF["무선 SoC (nRF5340 / nRF52840 / ESP32)"]
  RF <-->|"프레임 + CRC-16 UART/SPI"| MCU["실시간 제어 MCU (STM32G474 / C2000)"]
  MCU -->|"1 kHz FOC / HOCBF"| DRV["모터 드라이버 (하드웨어 STO)"]
  ESTOP["이중화 NC E-Stop"] -->|"MCU/BLE 우회 직접 차단"| DRV
```

- **무선 단으로 허용되는 명령:** 동작 모드 전환 요청(`Stand`/`Walk`/`Stair`/`Exercise`/`Sit`), 보조 강도(`0–100%` 범위 클램핑), 하트비트, 세션 시작/종료.
- **무선 단에서 절대 금지되는 명령:** 원시 토크/전류(`Nm`/`A`) 직접 지령, `ROM`/토크 하드 클램프 해제, `STO`/E-Stop 우회.

---

## 2. 표준 + 커스텀 BLE GATT 프로파일

| 서비스 | UUID | 특성(Characteristic) | 권한 | 주기 / 설명 |
| :--- | :--- | :--- | :--- | :--- |
| **Battery Service** | `0x180F` | Battery Level (`0x2A19`) | Read, Notify | `0.2–1 Hz` (`0–100%` SOC) |
| **Device Information** | `0x180A` | Mfg / Model / FW Rev | Read | 모델·펌웨어 버전 추적 |
| **Gait Control Service** | Custom 128-bit | `Mode_Cmd` | Write w/ Resp (Auth) | `CRC-16` 보호, **정지/기립 상태에서만 모드 변경** |
| **Gait Control Service** | Custom 128-bit | `Assist_Level` | Write w/ Resp (Auth) | `0–100%` 클램핑, 슬루율 제한 적용 |
| **Gait Telemetry Service** | Custom 128-bit | `Live_Telemetry` | Notify | `1–5 Hz` (모드, 걸음수, 보행대칭, `T_skin`/`T_j`, 경고코드) |
| **Gait Telemetry Service** | Custom 128-bit | `Safety_Fault` | Indicate | 폴트/E-Stop/배터리 저전압 즉시 알림 |
| **OTA Update Service** | Custom 128-bit | `Signed_FW_Image` | Write w/ Resp (Auth) | **비착용/정지 인터록 + 서명 검증** |

---

## 3. 질환별 통신 두절 폴백 & 사이버보안/OTA

- **BLE 연결 끊김(Heartbeat Timeout, 예: `> 1,500 ms`):**
  - **완전마비(SCI AIS A/B):** **절대 즉시 토크 0 해제(붕괴 위험) 금지** → 현재 기립 자세/감쇠 유지 브레이크 안전 상태로 전환 후 부저·LED 알림.
  - **불완전마비/일상형:** 안전한 순응 감쇠(`Assist` 부드러운 램프다운) 후 대기.
- **실시간 MCU 측 `CRC-16-CCITT` 브리지 (`wireless_safety_bridge.h`):**
  - 프레임 헤더(`0xA5 0x5A`) + 버전/시퀀스 + 명령 페이로드 + `CRC-16-CCITT`.
  - E-Stop 활성 시 모든 무선 명령 즉시 무시, 보조 강도 `[0, 100]` 강제 클램핑, `is_standing == 1`이 아닐 때 보행 모드 변경 거부.
- **보안 & 규제 정렬 (`FDA 524B` / `IEC 81001-5-1`):**
  - **LE Secure Connections (Numeric Comparison / Passkey MITM 보호)** + 암호화 본딩 필수(`Just Works` 금지).
  - **ECDSA P-256 / Ed25519 전자서명** + **듀얼 뱅크(A/B) 자동 롤백 부트로더**, 착용 중/구동 중 OTA 하드 인터록 차단.
  - 모바일 앱(Flutter/iOS/Android)은 개인정보 최소화(로컬 우선 저장) 및 의료기기 등급에 따라 SBOM·취약점 대응 절차 포함.
