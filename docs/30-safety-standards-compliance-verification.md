# 통합 보행로봇 안전 규격 검증 가이드 (`docs/30`)

보행로봇 설계자가 본인 로봇의 스펙(JSON) 또는 프로젝트 디렉토리를 입력하면 **의료용 RACA 외골격(`medical_raca`)** 및 **비의료 일상 보조 로봇(`personal_care_iso13482`)** 양대 트랙의 핵심 국제 안전 규격을 **단일 CLI로 정량 판정(PASS / PARTIAL / FAIL)** 할 수 있도록 보강한 통합 검증 가이드입니다.

> **면책 고지:** 본 검증기와 감사 스크립트는 **사전 설계 검증(Pre-submission Engineering Audit)** 전용이며, 실제 인체 임상·시판에는 공인 시험소 성적서(KTC/KTL/KTR, UL, TÜV, SGS), IRB 승인 및 식약처(MFDS)/FDA/EU NB 심사가 필수입니다.

---

## 1. 기존 대비 추가·보강된 누락 규격 (4대 핵심)

| 보강 규격 | 검증 항목 및 정량 기준 | 반영 스크립트 |
| :--- | :--- | :--- |
| **`ISO 5363:2024`**<br>(보행형 RACA 외골격 시험방법) | 관절 위치오차 `≤ 2.0°`(의료) / `≤ 3.0°`(비의료), 구동부·지지부 내구 `≥ 1,000,000` 사이클(비의료 `≥ 500,000`) | `safety_standards_compliance_verifier.py`, `medical_cert_gap_auditor.py` (Gate 17), `vv_fmea_checker.py` |
| **`ISO 13482:2014` + `ASTM F48`**<br>(비의료 개인지원 로봇) | `F3323`/`F3427`/`F3517`/`F3771`(DHM), `EU Machinery Reg (EU) 2023/1230` (치료·재활 표방 시 의료법 즉시 전환 경고) | `regulatory_pathway_planner.py` (`--non-medical-wellness`), `safety_standards_compliance_verifier.py` |
| **`ISO 13849-1:2023` / `IEC 61800-5-2`**<br>(기능안전 SRP/CS · STO) | 의료·고토크(`≥ 40 Nm`): **`PL d / Cat. 3`**, 2채널 하드웨어 STO, 워치독 `≤ 10 ms`, E-Stop `< 50 ms` | `safety_standards_compliance_verifier.py`, `medical_cert_gap_auditor.py` (Gate 19) |
| **생체역학 인터페이스·끼임·소음**<br>(`ISO 13854`, `32 mmHg`, `Cl. 9.6.2`) | 커프 지속 압력 `≤ 4.27 kPa`(`32 mmHg`, 무감각 SCI 기준), 끼임 간극 `< 4.0 mm` 또는 `≥ 25.0 mm`, 소음 `≤ 65 dB(A)` (`> 80` FAIL), 3DP 하중부 금지(`SF_static ≥ 2.5`, `SF_fatigue ≥ 1.5`) | `safety_standards_compliance_verifier.py`, `medical_cert_gap_auditor.py` (Gate 18, 20), `vv_fmea_checker.py` |

---

## 2. 물리 계산식 (`safety_standards_compliance_verifier.py`)

1. **커프 인터페이스 압력 (모세혈관 폐색 한계 `32 mmHg ≈ 4.27 kPa`):**
   $$F_n = \frac{|\tau|}{r}, \qquad P_{\text{kPa}} = \frac{F_n}{A_{\text{cm}^2}\times 10^{-4}} \div 1000, \qquad P_{\text{mmHg}} = 7.50062\,P_{\text{kPa}}$$
2. **기계적 하드스톱 충돌 운동에너지:**
   $$E_{\text{impact}} = \frac{1}{2} J_{\text{eff}} \omega_{\text{stop}}^2 \le 2.5\ \text{J}, \qquad \tau_{\text{hard\_stop}} \ge 2.0\,\tau_{\text{stall}}$$
3. **무릎 과신전 방지:** 소프트웨어 ROM `≥ 0°`, 기계적 하드스톱 `≥ -3.0°`, 여유 마진 `2°–8°`.

---

## 3. CLI 빠른 실행 방법

```bash
# 1) 설계자 입력 템플릿 생성 (medical_raca 또는 personal_care_iso13482)
uv run python skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py \
  --init-template my_robot_spec.json --track medical_raca

# 2) 단일 스펙 정량 검증 + Markdown 리포트 출력
uv run python skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py \
  --spec my_robot_spec.json --md-out SAFETY_REPORT.md

# 3) 기존 로봇 프로젝트 폴더 자동 수집·판정 (미검증 시험성적서는 절대 허위 PASS 처리 안 함)
uv run python skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py \
  --project-dir <robot_dir> --track medical_raca --md-out SAFETY_REPORT.md

# 4) 3종 내장 데모 (의료 준수 / 비의료 ISO 13482 준수 / 위험 시제품 위반 탐지)
uv run python skills/gait-robot-medical-certification/scripts/safety_standards_compliance_verifier.py --demo

# 5) 20-게이트 의료기기 인증 갭 감사 & 비의료 ISO 13482 경로 플래너
uv run python skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py --demo
uv run python skills/gait-robot-medical-certification/scripts/regulatory_pathway_planner.py --non-medical-wellness --has-wireless

# 6) V&V / ISO 5363 / 생체역학 인터페이스 사용자 JSON 게이트 검증
uv run python skills/gait-robot-validation-regulatory/scripts/vv_fmea_checker.py --spec-json <vv_spec.json> --out vv_result.json
```

---

## 4. 상세 참고문헌

- [`skills/gait-robot-medical-certification/references/05-iso5363-iso13482-biomechanical-and-functional-safety.md`](../skills/gait-robot-medical-certification/references/05-iso5363-iso13482-biomechanical-and-functional-safety.md)
- [`skills/gait-robot-medical-certification/references/02-iec80601-2-78-and-hardware-safety-standards.md`](../skills/gait-robot-medical-certification/references/02-iec80601-2-78-and-hardware-safety-standards.md)
- [`skills/gait-robot-medical-certification/SKILL.md`](../skills/gait-robot-medical-certification/SKILL.md)
- [`skills/gait-robot-validation-regulatory/SKILL.md`](../skills/gait-robot-validation-regulatory/SKILL.md)
