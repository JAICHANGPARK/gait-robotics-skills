# 05. 기구·전기 안전 설계 및 검증된 참고 문헌

하드웨어 설계 단계에서의 안전 결함은 소프트웨어로 완전히 덮을 수 없습니다. 본 문서는 **IEC 80601-2-78:2019 + AMD1:2024** 관점의 필수 기구·전기 안전 기준과 본 스킬의 검증된 참고 문헌 목록을 정리합니다.

---

## 1. 필수 기구·전기 안전 설계 항목

| 안전 영역 | 설계 요구사항 (권장 기준) | 검증 방법 |
| :--- | :--- | :--- |
| **독립 기계적 하드 스톱 (Hard ROM Stops)** | 소프트웨어 소프트 벽(`soft_wall_margin`) 바깥쪽에 물리적 금속/우레탄 스토퍼를 배치해 전원이 나가도 해부학적 과신전·과굴곡 방지 | 무전원 상태에서 수동 풀스윙 시험 + 충격 하중 해석 |
| **협착/전단 방지 (Pinch-Point Shielding)** | 노출된 기어, 링크 회전부, 텔레스코픽 슬롯에 손가락·의복이 끼이지 않도록 커버/벨로우즈 적용 | 전 관절 ROM 스윕 간극(gap) 점검 |
| **비상 퀵 릴리즈 (Quick-Release Doffing)** | 정전·경련·의료 응급 상황 시 **무전원 상태에서 `< 30 s` 이내** 착용 해제 가능한 버클·벨크로 구조 | 실착용 모의 비상 해제 타이머 시험 |
| **피부 접촉 온도 & 발열** | 환자와 직접 닿는 프레임·모터 하우징 표면은 연속 운용 중 **`< 41–43°C`** 유지 (단열 패드 또는 열적 디레이팅) | 최대 RMS 전류 연속 부하 열화상/온도계 측정 |
| **하드웨어 E-Stop / STO** | 보호자/환자가 즉시 누를 수 있는 유선·버튼 비상정지(Safe Torque Off) 회로. 완전마비 기기는 **기계식 유지 브레이크** 병행 | 전원 차단 시 붕괴 방지·급정지 동작 벤치 시험 |
| **구조 안전계수 (Safety Factor)** | 완전마비 체중 지지 프레임·조인트는 항복 및 피로 기준 **`SF ≥ 2.5–3.0`** | 전용 CAD/FEA 정적·피로 해석 및 낙하/충격 벤치 시험 |

---

## 2. 검증된 참고 문헌 및 표준 목록

| 저자 / 표준 | 연도 | 제목 / 매체 | DOI / 식별자 | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Pratt, G. A., & Williamson, M. M. | 1995 | *Series Elastic Actuators*, IEEE/RSJ IROS | `10.1109/IROS.1995.525827` | `01-actuator-and-motor-sizing.md` |
| Wensing, P. M., Wang, A., Seok, S., Otten, D. M., Lang, J. H., & Kim, S. | 2017 | *Proprioceptive Actuator Design in the MIT Cheetah: Impact Mitigation and High-Bandwidth Physical Interaction for Dynamic Legged Robots*, IEEE Trans. Robotics (T-RO) | `10.1109/TRO.2016.2640183` | `01`, `actuator_sizing.py` |
| Yu, S., Huang, T.-H., Yang, X., Jiao, C., Yang, J., Chen, Y., Yi, J., & Su, H. | 2020 | *Quasi-Direct Drive Actuation for a Lightweight Hip Exoskeleton With High Backdrivability and High Bandwidth*, IEEE/ASME Trans. Mechatronics | `10.1109/TMECH.2020.2995134` | `01`, `actuator_sizing.py` |
| Tucker, M. R., et al. | 2015 | *Control strategies for active lower extremity prosthetics and orthotics: a review*, J. NeuroEngineering Rehabil., 12:1 | `10.1186/1743-0003-12-1` | `SKILL.md`, `01` |
| Winter, D. A. | 2009 | *Biomechanics and Motor Control of Human Movement* (4th ed.), Wiley | Textbook | `02`, `04`, `urdf_mjcf_exporter.py` |
| Drillis, R., & Contini, R. | 1966 (1964) | *Body Segment Parameters*, Technical Report 1166-03, NYU | Technical Report | `02`, `urdf_mjcf_exporter.py` |
| Perry, J., & Burnfield, J. M. | 2010 | *Gait Analysis: Normal and Pathological Function* (2nd ed.), SLACK | Textbook | `01`, `03`, `blender_exoskeleton_generator.py` |
| **IEC 80601-2-78** | 2019 + AMD1:2024 | *Medical electrical equipment – Part 2-78: Particular requirements for basic safety and essential performance of medical robots for rehabilitation, assessment, compensation or alleviation* | International Standard | `SKILL.md`, `05`, `01` |

---

## 3. 규제 및 활용 범위 안내
본 스킬이 생성하는 치수 계산, Blender 3D 모델, URDF/MJCF 파일은 **교육·연구·시뮬레이션·초기 프로토타이핑 목적**입니다. 실제 인체 착용 및 임상 적용 전에는 반드시 전용 B-Rep CAD 정밀 공차 설계, FEA 구조·피로 검증, 실물 벤치 HIL 안전 시험, **IEC 80601-2-78 / ISO 14971** 위험관리 및 규제 당국 인허가를 완료해야 합니다.
