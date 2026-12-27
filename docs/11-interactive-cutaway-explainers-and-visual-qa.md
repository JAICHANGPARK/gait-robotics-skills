# 11. 인터랙티브 서브시스템 컷어웨이 해설서 · 시각 QA · 원문 인용 검증 (`v1.39.0`)

본 문서는 오픈소스 에이전트 스킬 **[`boraiks/illustrate`](https://github.com/boraiks/illustrate)**(MIT, Python 3 표준 라이브러리 + 내장 Three.js)의 **검증된 3대 아키텍처 패턴**을 보행로봇 풀스택 스킬(`Skill #19: gait-robot-3d-engineering-builds`)에 내재화하고, 외부 동반 스킬(companion skill)로 함께 활용할 때의 역할 분담·사용 규칙을 정리한 가이드입니다.

> **출처 및 라이선스 고지:** `boraiks/illustrate` — MIT License (`https://github.com/boraiks/illustrate`). 본 저장소는 외부 코드를 복제하지 않고 Python 3 표준 라이브러리와 자체 WebGL 1.0 런타임으로 핵심 아키텍처 패턴(선언적 스키마 검증 · 원문 인용 대조 게이트 · 4상태 시각 QA 콘택트 시트)을 재구현했습니다.

---

## 1. 엔지니어링 디지털 트윈 vs 컷어웨이 해설서 vs 외부 `illustrate` 비교

| 구분 | Skill #19 **13-패널 디지털 트윈 스튜디오** (`generate_3d_engineering_builds_studio.py`) | Skill #19 **서브시스템 컷어웨이 해설서** (`subsystem_cutaway_explainer.py`, **신규**) | 외부 동반 스킬 **`boraiks/illustrate`** (선택 설치) |
| :--- | :--- | :--- | :--- |
| **주요 대상** | 기구/전장/제어 엔지니어 | **환자·보호자·물리치료사·IRB·투자자** | 일반 비전공자·교육용 도해 |
| **표현 범위** | 전신 `36` 워터타이트 부품(구조/전장/QDD/커프) | **단일 서브시스템 `8–16` 부품** (`6`종 내장) | 단일 기계/장기 `10–15` 부품 (책 단면도풍) |
| **산출물** | 12모드 WebGL PBR + `GA-01/02` SVG + `.3MF/.STL/.STEP/.GLB` 12파일 | `subject.json` + **오프라인 HTML** + 검증 리포트 | 단일 오프라인 HTML (~1.6 MB, Three.js 내장) |
| **핵심 강점** | 열적층 `20×`·모달 변형·FEA `SF`·Circle-Lasso·CAD 내보내기 | **4–6단계 스토리 · 조작 슬라이더 · 부유 부품 차단 · 인용 강제** | 자유 주제 설명, 팬-앤-워시 일러스트, 자동 줌 렌즈 |
| **시각/근거 QA** | 해석적 수식 검증 & `CONCEPT` 면책 고지 | **원문 인용 대조 (`quotes`) + 4상태 콘택트 시트 (`visual_qa`)** | `quotes.py` + `look.py` / `contact_sheet.py` |
| **한계** | 비전공자용 단계별 설명이 복잡함 | 공차/FEA/STEP 대체 불가 (**개념 해설 전용**) | 전신 외골격 불가, 관절 스타터 상대적으로 약함 |

---

## 2. 내재화된 3대 아키텍처 패턴

### ① 선언적 JSON → 검증기 → 고정 오프라인 런타임 (`subsystem_cutaway_explainer.py`)
에이전트가 매번 WebGL/Three.js 코드를 새로 작성하며 구문 오류·렌더링 버그를 내는 대신, **데이터(`subject.json`)만 작성**하고 검증기와 고정 런타임이 HTML을 조립합니다.

- **내장 `6`대 보행로봇 서브시스템:**
  1. `qdd_actuator` — 중공축 QDD 유성기어 구동기 (제어: `Assist Torque 0–100%`)
  2. `sto_safety_brake` — 이중화 NC 하드웨어 E-Stop / STO + 스프링 유지 브레이크 (제어: `Safety State 0–100%`)
  3. `battery_bms_pack` — `48 V 15S4P LiFePO4` 골반 배터리 카세트 & Smart BMS (제어: `Walking Power Load 0–100%`)
  4. `foot_grf_sensor` — 3존 발바닥 GRF 로드셀 & 로컬 `FootGRF 4L` 디지털 변환기 (제어: `Gait Stance Phase 0–100%`)
  5. `bowden_hip_drive` — `< 3 kg` 일상 보행보조용 보우덴 케이블 캡스턴 구동부 (제어: `Hip Flexion Assist 0–100%`)
  6. `crossed_roller_bearing` — `THK RB9016` ±45° 크로스롤러 베어링 (제어: `Moment Load & Rotation 0–100%`)
- **엄격한 검증 게이트 (`validate_subject()`):**
  - `8–16` 부품, `4–6` 단계 스토리, `intro <= 45` 단어, `cutaway_hide=true` 외장 쉘 `>= 1`, 내부/가동 부품 `>= 2`
  - **공중 부유 부품(Floating Part) 및 순환 참조 원천 차단** (`support_parent` 그래프 검증)
  - **무출처 주장 차단 (`UNSOURCED_CLAIM`)** — 모든 `side_boxes`와 `facts`에 `source_title`, `source_path`, `source_quote (>= 12자)` 필수

### ② 원문 인용 자동 검증 게이트 (`explainer_qa_and_quote_verifier.py`)
`boraiks/illustrate`의 `quotes.py` 개념을 도입하여, `subject.json`의 모든 `source_quote`가 실제 로컬 문서(`docs/`, `skills/`) 또는 웹 URL(`--fetch-web`)에 **글자 그대로(verbatim, 공백 정규화 후)** 존재하는지 자동 검증합니다.

- 판정 코드: `VERIFIED_LOCAL`, `VERIFIED_WEB`, `QUOTE_MISMATCH`, `SOURCE_NOT_FOUND`, `MISSING_QUOTE`, `SKIPPED_OFFLINE`
- 의료기기 임상설명서·IRB 동의서·내부 설계 리뷰에서 **허구 수치/환각 인용**을 빌드 단계에서 차단합니다.

### ③ 4상태 시각 QA 콘택트 시트 (`run_visual_qa()`)
생성된 HTML이 `?cutaway=...&step=...&control=...` 쿼리 파라미터를 지원하므로, 헤드리스 Chrome/Chromium/Edge(`--capture`)로 아래 4가지 상태를 자동 캡처하거나 오프라인 라이브 4분할 콘택트 시트를 생성합니다.

| 상태 ID | 쿼리 파라미터 | 검수 포인트 |
| :--- | :--- | :--- |
| `closed` | `cutaway=0&step=0&control=25` | 외장 쉘 마감, 면책 배너 가시성 |
| `half_cut` | `cutaway=55&step=1&control=60` | 단면 개방 시 내부 코일/배선 노출 및 콜아웃 비충돌 |
| `full_cut` | `cutaway=100&step=3&control=90` | 모든 내부 부품 지지 연결(공중 부유 0건) |
| `peak_control` | `cutaway=65&step=2&control=100` | 최대 제어값에서 변위/발열/부하 애니메이션 정상 여부 |

---

## 3. 빠른 실행 명령

```bash
# 6대 내장 서브시스템 검증 + 오프라인 HTML 일괄 생성
uv run python skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py \
  --all --out-dir ./cutaway_explainer_out

# 원문 인용 전수 대조 + 4상태 시각 QA 콘택트 시트 (+ 로컬 Chrome 존재 시 PNG 캡처)
uv run python skills/gait-robot-3d-engineering-builds/scripts/explainer_qa_and_quote_verifier.py \
  --subject-json ./cutaway_explainer_out/qdd_actuator_subject.json \
  --html ./cutaway_explainer_out/qdd_actuator_cutaway_explainer.html \
  --repo-root . --capture --out-dir ./cutaway_qa_out
```

---

## 4. 외부 `boraiks/illustrate` 동반 스킬 연동 가이드 (선택)

더 풍부한 책 단면도 스타일과 일러스트 카드가 필요할 때 아래 명령으로 병행 설치할 수 있습니다.

```bash
# 에이전트별 설치 (필요한 것만 선택)
npx skills add boraiks/illustrate -a antigravity
npx skills add boraiks/illustrate -a claude-code
npx skills add boraiks/illustrate -a codex
```

**핵심 사용 규칙 — 반드시 서브시스템 단위로 요청하세요:**
- **비권장:** `"전신 12-DOF 보행 재활 외골격 전체를 그려줘"` → 초대형 복합기계/전신 인체는 거칠게 출력됨.
- **권장 프롬프트 예시 (서브시스템 6종):**
  1. `"illustrate a hollow-shaft QDD planetary joint actuator for a gait exoskeleton, explaining backdrivability for a patient"`
  2. `"illustrate a spring-applied fail-safe electric brake with dual normally-closed E-stop relays"`
  3. `"illustrate a 48V LiFePO4 battery pack with a smart BMS and main fuse"`
  4. `"illustrate a three-zone insole force sensor that digitizes heel, arch, and toe pressure locally"`
  5. `"illustrate a waist-mounted Bowden cable winch pulling a soft thigh strap"`
  6. `"illustrate a crossed-roller bearing with alternating 45-degree rollers resisting tipping loads"`

> **안전 및 규제 면책:** 모든 컷어웨이 해설서(`CONCEPT EXPLAINER — NOT FOR CONSTRUCTION / CLINICAL USE`)는 의사소통·교육·사전 설계 검토 전용입니다. 실제 제작 및 임상 적용 전에는 FreeCAD/CalculiX/Elmer FEM/MuJoCo/Ngspice 정밀 해석 및 공인 시험소 **IEC 60601-1 / 80601-2-78 / ISO 14971** 검증을 완료해야 합니다.
