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
| **구조 안전계수 (Safety Factor)** | 완전마비 체중 지지 프레임·조인트는 항복 기준 **`SF ≥ 2.5` (`2.5×BW` 헛디딤)** 및 노치 피로 **`SF ≥ 1.5` (`10⁷`회)** | `structural_fracture_fatigue_auditor.py` + 3D FEA + 실물 더미 하중·피로 시험 |

### 1.1 파손·피로 방지 강제 게이트 (`structural_fracture_fatigue_auditor.py`)
1. **3D 프린팅 플라스틱 하중부 절대 금지 (`no_3dp_thermoplastic_load_bearing`):** `PLA`, `PETG`, `ABS`, `ASA`, `TPU`, SLA 레진, 비보강 `PA12` FDM/SLS 출력물은 외장 커버·패드 전용이며 **주 하중 지지 링크·요크·슬라이더·클레비스 적용 시 즉시 FAIL** 처리합니다.
2. **발목 L-요크 및 체결 간격 (`afo_lyoke_and_bolts`):** `2.5×BW` (`100 kg` 기준 `2,500 N`) 외측 오프셋 굽힘에서 안장·마스트·슬롯 클레비스 **`SF_static ≥ 2.5`**, 높이조절 볼트 쌍 **간격 `≥ 24 mm`** 및 전단 `SF ≥ 2.5` (예: `2× M6 @ 28 mm`).
3. **텔레스코픽 슬라이더 노치 피로 (`telescoping_slider_fatigue`):** 디텐트 홀 응력집중(`K_f ≈ 2.2`)을 반영한 `10⁷`회 피로 검증에서 **`SF_fatigue ≥ 1.5`**를 강제합니다 (`Al 7075` 박벽 홀은 장기 균열 위험 → `Ti-6Al-4V` `3.5 mm+` 벽두께 권장).
4. **골반 레일 정격 및 비틀림 (`pelvis_rail_and_arm`):** `100 kg` 완전마비 외골격은 소형 `MGN12` 대신 **`HIWIN HGR15R / HGW15CC`급 이상 (`C0 ≥ 25 kN`)**을 사용하고 폭조절 암 비틀림 피로 `SF ≥ 1.5`를 만족해야 합니다.
5. **경량 보조기 측면 충격 및 실관절 (`lightweight_lateral_impact_and_hinge`):** 비지지형 일상 보조기도 문틀 충돌 등 측면 `150 N` (`33 Nm`) 기준 **`SF ≥ 2.5`**를 만족하고, 장식용 캡이 아닌 **실제 관통 핀 외전 힌지**를 구비해야 합니다.
6. **편측 좌/우 100% 쏠림·관상면 붕괴 (`audit_asymmetric_coronal_lean`):** 텔레스코픽 디텐트 홀은 관상면 중립축(`Y`)에 배치해 좌/우 끝면 노치 피로를 원천 제거하고, 고관절 `400 Nm` (`THK RB8016`, `C0 = 42.1 kN`) · 발목 `20°` 꺾임 `212.5 Nm` (`THK RB6013`, `C0 = 24.3 kN`, `11/12.5 mm Ti-6Al-4V` 요크)에서 **`SF ≥ 2.5`**를 확보해야 합니다.
7. **인체공학·해부학·피부 안전 (`biomechanics_ergonomics_auditor.py`):** 성인 골반 내측 폭은 **ANSUR II `330–410 mm`**를 수용하고, 커프 압력은 **반복 `≤ 25 kPa` / 피크 `≤ 35 kPa`**, 비골두 하방 **총비골신경(CPN) 여유 `≥ 35 mm`**, 슬관절 ICR 불일치 흡수용 **수동 `±15 mm` 컴플라이언스 슬라이더**를 필수 탑재해야 합니다.
8. **인체 착용 전 필수 시험:** 위 해석적 게이트 통과는 **3D FEA (`CalculiX/Gmsh` 등) 및 실물 더미 정적(`2.5×BW`)·피로(`≥ 1M` 사이클) 시험**을 대체할 수 없습니다.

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
