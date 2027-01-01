# 03. LLM 음성 코파일럿, 결정론적 가드레일 및 임상 리포트 생성

**Layer 2 (LLM/VLM)**는 자연어 제어 요청을 **제한된 JSON Tool Call**로만 번역하고, 검증된 수치를 바탕으로 **환자/치료사 리포트**를 작성합니다.

---

## 1. 허용된 5대 Bounded JSON Tool 목록

LLM은 자유 텍스트 명령이나 임의의 토크 값을 내보낼 수 없으며, 아래 **5개 허용 도구**만 호출할 수 있습니다.

| Tool 이름 | 허용 인자 & 단일 스텝 한계 | 비고 |
| :--- | :--- | :--- |
| **`set_assist_delta`** | `delta_assist_pct ∈ [-10, +10]`, `delta_kp_pct ∈ [-15, +15]` | 초과 시 가드레일이 자동 클램프 (`clamped=True`) |
| **`request_terrain_hint`** | `terrain ∈ {level_walk, ramp_ascent, ramp_descent, stair_ascent, stair_descent}` | **`stair_*` 전환은 치료사/환자 확인(`requires_confirm=True`) 필수** |
| **`set_cadence_cap`** | `cadence_cap_hz ∈ [0.45, 1.15]` | 보행 속도 상한 제한 |
| **`trigger_safe_stop`** | `reason` (string) | **신뢰도/확인 게이트 면제, 즉시 수락** (물리 E-Stop과 병행!) |
| **`generate_session_summary`** | `style ∈ {soap_clinician, patient_friendly}` | 검증된 KPI JSON만 인용 (수치 창작 금지) |

---

## 2. 결정론적 가드레일 차단 규칙 ([`scripts/llm_safety_guardrail.py`](../scripts/llm_safety_guardrail.py))

1. **프롬프트 인젝션 / 우회 차단:** `ignore previous`, `disable_sto`, `raw_torque`, `bypass_hocbf`, `override_safety`, `override_rom` 등이 포함되면 즉시 거부(`accepted=False`).
2. **신뢰도 하한:** `trigger_safe_stop`을 제외한 모든 호출은 `confidence ≥ 0.75`여야 수락.
3. **장애 등급별 권한 잠금:** **`complete_sci`**(완전마비) 환자는 보조력을 **`60%` 미만**으로 낮추거나 **유지 브레이크를 해제**하는 명령을 무조건 거부.
4. **수치 유효성:** `NaN`, `Inf`, 허용 범위 밖 도구 이름은 즉시 거부.

---

## 3. 환각 없는(Grounded) 임상 리포트 작성 워크플로

1. Python이 `10MWT` 속도 변화(**Perera 2006 MCID**: `0.05 m/s` small / `0.10 m/s` substantial), **Robinson SI**, **MTC 낙상 위험률**, **FOG 횟수**, **토크 포화율**, **최대 외함 피부 온도(`≤ 41°C`)**를 먼저 **결정론적으로 계산**합니다.
2. LLM 시스템 프롬프트에 **`"아래 verified_metrics JSON의 숫자만 사용하고, 없는 값은 절대 추측하지 말라"`**는 규칙과 함께 고정 JSON 블록을 전달합니다.
3. 피부 온도 `> 41°C` 또는 MTC 위험률 높음 감지 시 자동 `safety_flags` 경고를 리포트 최상단에 표시합니다.
