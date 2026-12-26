# 04. 센서 아날로그 프론트엔드(AFE) 및 검증된 참고 문헌

sEMG·IMU·FSR/로드셀의 노이즈는 알고리즘으로 완전히 지우기 어렵습니다. 하드웨어 AFE 설계 원칙과 본 스킬이 준수하는 검증된 국제 표준·참고 문헌을 정리합니다.

---

## 1. 센서별 AFE 설계 기준

| 센서 | 신호 특성 | 핵심 AFE 요구사항 | EMI / 노이즈 대책 |
| :--- | :--- | :--- | :--- |
| **sEMG (표면 근전도)** | `10 µV – 5 mV`, `20–450 Hz` | 고입력 임피던스(`> 1 GΩ`), 계측 증폭기(INA) **CMRR `> 100 dB`**, **DRL (Driven Right Leg)** 공통모드 제거, 24-bit Sigma-Delta ADC, **Type BF 절연** | 차폐 케이블, 전극 바로 뒤 입력 ESD/RF 필터, 모터 PWM 스위칭 주파수 동기 노이즈 차폐 |
| **IMU (6/9-DoF)** | 가속도·자이로 `200–1000 Hz` | SPI DMA 연결, 하드웨어 `DRDY` 인터럽트 기반 마이크로초 타임스탬핑, 고무 댐퍼 마운트(기계적 고주파 공진 차단) | 전원 레일 페라이트 비드 + LDO 분리(디지털 모터 노이즈 차단) |
| **로드셀 / FSR / 인솔** | mV/V 브리지 또는 저항 변화 | 휘트스톤 브리지 정밀 여기 전압 + INA + 안티앨리어싱 LPF(`50–100 Hz`), 히스테리시스 캘리브레이션 | 4선식 Kelvin 배선, 케이블 굴곡부 스트레인 릴리프 |

---

## 2. 보드 레이아웃 및 EMC (IEC 60601-1-2) 체크리스트
1. **파워 그라운드(PGND)와 아날로그/신호 그라운드(AGND/DGND) 스타 포인트 단일 연결.**
2. **모터 3상 케이블은 트위스트 + 편조 차폐** 처리해 엔코더/sEMG 배선과 물리적으로 분리 배선.
3. **고속 SPI/CAN 라인 직렬 종단 저항** 및 공통모드 초크(CMC) 배치.

---

## 3. 검증된 국제 표준 및 참고 문헌

| 식별자 / 저자 | 연도 | 제목 / 범위 | 적용 영역 |
| :--- | :--- | :--- | :--- |
| **IEC 60601-1** | 현행 | *Medical electrical equipment — General requirements for basic safety and essential performance* (`2×MOPP`, Type BF applied parts) | `02`, `04`, `SKILL.md` |
| **IEC 60601-1-2** | 현행 | *Medical electrical equipment — Electromagnetic disturbances (EMC)* | `04` |
| **IEC 80601-2-78** | 2019 + AMD1:2024 | *Medical robots for rehabilitation, assessment, compensation or alleviation* | `01`, `02`, `SKILL.md` |
| Wensing, P. M., et al. | 2017 | *Proprioceptive Actuator Design in the MIT Cheetah*, IEEE T-RO, DOI: `10.1109/TRO.2016.2640183` | `01`, `foc_current_loop_sim.py` |
| Yu, S., et al. | 2020 | *Quasi-Direct Drive Actuation for a Lightweight Hip Exoskeleton*, IEEE/ASME TMECH, DOI: `10.1109/TMECH.2020.2995134` | `01` |
| Pratt, G. A., & Williamson, M. M. | 1995 | *Series Elastic Actuators*, IEEE/RSJ IROS, DOI: `10.1109/IROS.1995.525827` | `01` |
