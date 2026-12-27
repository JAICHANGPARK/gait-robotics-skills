# 28. Design-Time Agentic Robotics 폐루프 디버그 · 엣지 케이스 생성 · `Sim → Bench 25% → Human` 보호 게이트

> **배경:** Peter Welinder (`@npew`, OpenAI, 2026-12-25)의 **“Agentic Robotics”** 글([원문](https://x.com/npew/status/2136595923979604240))이 제시한 *“고전 로보틱스를 에이전트의 시뮬레이션-관측-디버깅 폐루프로 확장한다”*는 패러다임을 **의료기기 보행 로봇(`IEC 80601-2-78`, `IEC 62304`, `FDA PCCP`)** 규격에 맞게 구현한 문서입니다.

---

## 1. 핵심 원칙: Design-Time Agentic / Run-Time Deterministic

일반 가정·물류 로봇과 달리 의료용 외골격은 **착용 중(Run-Time) LLM이 제어 코드를 수정하면 인허가 및 안전 검증이 불가능**합니다. 따라서 본 저장소는 다음 2단계 원칙(**Rule 14**)을 강제합니다.

| 단계 | 허용 동작 | 핵심 산출물 |
| :--- | :--- | :--- |
| **Design-Time (개발·검증)** | 자연어 엣지 케이스 생성, 폐루프 `Sim → Observe → Repair → Re-Sim` 자동 디버깅 | `edge_case_scene.xml`, `agentic_debug_report.json` |
| **Run-Time (착용·임상)** | **온라인 코드 변이 절대 금지**, SHA-256 동결 Zero-Heap C99/C++20 + Layer-0 안전 게이트만 실행 | `agentic_frozen_gate.{h,hpp}`, `runtime_weights_frozen_sha256` |

---

## 2. 6종 제로샷 엣지 케이스 아키타입 (한국어 / 영어 자동 인식)

| 아키타입 | 예시 프롬프트 | 추출 파라미터 |
| :--- | :--- | :--- |
| `door_threshold` | `높이 4 cm 현관 문턱 넘기` | 높이(`cm`/`mm`), 체중(`kg`) |
| `wet_tile_slip` | `젖은 병원 타일 미끄러짐 mu=0.20` | 마찰계수 `mu` |
| `narrow_stair_turn` | `좁은 계단 회전 18 cm` | 단 높이(`cm`), 회전 각도 |
| `elevator_gap` | `엘리베이터 문틈 35 mm` | 문틈 폭(`mm`), 턱 높이 |
| `low_chair_sts` | `낮은 의자 기립 36 cm` | 좌석 높이(`cm`), 체중(`kg`) |
| `lateral_shove_spasm` | `측방 밀침 160 N 및 경직` | 외력(`N`), `MAS 3` 경직 토크 |

---

## 3. 3단계 하드웨어 보호 게이트 (`Sim → Bench 25% → Human`)

1. **`SIM_ONLY` (`0.00×`):** 폐루프 수렴 + 모든 불변식 통과 + `T_skin ≤ 41.0°C` + `SVPWM ≤ 92%` + `16/16 ASME V&V 40`.
2. **`BENCH_25PCT` (`0.25×` 상한):** `SIM_ONLY` 통과 + E-Stop `≤ 5.0 ms` + 토크 `RMSE ≤ 5.0%` + 무지령 동작 `0`건.
3. **`HUMAN_VERIFIED` (`1.00×`):** `BENCH_25PCT` 통과 + SHA-256 동결 무결성(`online_llm_mutation_allowed = false`) + 임상 담당자 서명(`clinician_signoff = true`).

---

## 4. `uv` CLI 실행 예시

```bash
# 문턱 엣지 케이스 합성 + 폐루프 디버그 + MJCF / C99 / C++20 출력
uv run python skills/gait-robot-master-orchestrator/scripts/agentic_closed_loop_debug_harness.py \
  --demo --prompt "높이 4 cm 현관 문턱 넘기 (80 kg 환자)" --out-dir ./agentic_out

# 단위 테스트 (라이브 clang/clang++ -Werror 패리티 포함)
uv run python -m unittest -v skills/gait-robot-master-orchestrator/scripts/test_agentic_closed_loop_debug_harness.py
```

> **면책 고지:** 본 하네스와 생성된 C99/C++20 헤더는 연구·시뮬레이션·엔지니어링 프로토타이핑 전용이며, 실제 임상 사용 전 공인 시험기관의 `IEC 80601-2-78` / `IEC 62304` / `ISO 14971` 검증 및 `MFDS / FDA / EU MDR` 인허가가 필수입니다.
