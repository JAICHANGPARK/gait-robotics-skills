# 03. 임상시험(IRB) 프로토콜 및 보행 회복 평가 지표(MCID)

로봇의 공학적 성능이 검증된 이후에는 **IRB 승인 임상 프로토콜**과 **의미 있는 최소 임상 변화량(MCID)** 기준으로 실제 환자 효과를 입증해야 합니다.

---

## 1. 임상시험 설계 기본 구조
- **선정/제외 기준:** 질환별 표준 척도 명시(척수손상 `AIS A–D`, 뇌성마비 `GMFCS II–IV`, 뇌졸중 보행기능 `FAC 1–4`), 심혈관·골절·피부병변·중증 경직(MAS ≥ 3~4) 제외 기준 포함.
- **적응 세션(Habituation):** 초회 착용 학습 효과를 배제하기 위해 기저선 평가 전 1~2회 적응 보행 실시.
- **중지 기준(Stopping Criteria):** 어지러움, 급성 통증(`VAS ≥ 6`), 심박수 상한 초과, 피부 발적/욕창 징후, 기계/센서 경고 발생 시 즉시 중단.

---

## 2. 표준 임상 평가 지표 배터리

| 영역 | 지표 | 해석 / 참고 기준 |
| :--- | :--- | :--- |
| **보행 속도 (MCID)** | **10MWT** (`m/s`) | **Perera et al. (2006):** 소폭 임상적 의미 변화 **`0.04–0.06 m/s` (대표 `0.05 m/s`)**, 실질적 의미 변화 **`0.08–0.14 m/s` (대표 `0.10 m/s`)** |
| **지구력 · 균형** | **6MWT** (`m`), **TUG** (`s`), **BBS** | 기능적 이동성 및 낙상 위험 변화 추적 |
| **시공간 대칭성** | **Robinson SI** (`%`), **Patterson Swing-Time Ratio** | SI `< 10%`, Patterson `1.00–1.06` 근접 여부 |
| **발끝 걸림 위험** | **MTC** (Minimum Toe Clearance, `cm`) | `MTC < 1.5 cm` 비율 감소 여부 |
| **에너지 효율** | **CoT** (Cost of Transport) | 대사 비용 절감 비율 (보조기 효과 입증) |
| **사용성/피로도** | **Borg RPE**, **SUS** (System Usability Scale) | 주관적 노력도 및 착용 만족도(`SUS ≥ 68` 평균 상회) |

---

## 3. 검증된 참고 문헌
- Perera, S., Mody, S. H., Woodman, R. C., & Studenski, S. A. (2006). *Meaningful change and responsiveness in common physical performance measures in older adults*. J. Am. Geriatr. Soc. DOI: `10.1111/j.1532-5415.2006.00701.x`

## 4. 실행 검증 코드
- [`scripts/clinical_outcome_analyzer.py`](../scripts/clinical_outcome_analyzer.py): 전/후 10MWT 속도(Perera MCID 판정), Robinson SI, Patterson Swing-Time Ratio, MTC 위험 비율 계산 `--demo`.
