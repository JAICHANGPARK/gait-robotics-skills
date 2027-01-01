# 01. 파라메트릭 3D CAD 스택 & 축 지름 변경 간섭 전파 감사

오픈소스 5대 CAD 도구(**SolidCraft · FreeCAD · CadQuery · build123d · OpenSCAD**)의 역할을 명확히 나누고, AI가 생성한 어셈블리의 **가장 치명적인 결함(치수 변경 시 맞물림 붕괴)**을 잡는 검증 절차입니다.

---

## 1. 5대 파라메트릭 CAD 역할 분담

| 도구 | 입력 / 장점 | 보행 로봇 권장 부품 |
| :--- | :--- | :--- |
| **SolidCraft** (`Rust + MCP`) | AI 에이전트 MCP 실시간 제어, 히스토리 타임라인 | 개별 시제품 브래킷/하우징 고속 모델링 |
| **FreeCAD** (`OpenCASCADE`) | 어셈블리 제약, 여유 검사, **TechDraw 2D 도면**, `KiCadStepUp` | 전체 모터/감속기/케이스 조립 및 공장 제작도 |
| **CadQuery** (`Python`) | 코드 기반 파라메트릭 어셈블리, **STEP + GLB** | 고정자/회전자/축/베어링/엔드와인딩/팬/풀리 통합 어셈블리 |
| **build123d** (`Python`) | 현대적 B-Rep 문법, 깔끔한 필렛/홀/로프트 | 중공축(Hollow Shaft), 베어링 시트, 장착 플랜지 |
| **OpenSCAD** (`CSG`) | 초경량 스크립트, 매개변수 슬라이더 | V벨트 풀리, 스페이서, 심(shim), 지그 |

---

## 2. 7대 맞물림(Mating) 인터페이스 & ISO 286 공차 기준

| # | 인터페이스 | 허용 간극/간섭 범위 (예시 기준) | 의미 |
| :-: | :--- | :---: | :--- |
| 1 | `shaft_od` ↔ `bearing_id` | `[-0.02, +0.02] mm` | 전이/압입 끼워맞춤(k5/j6 근사) |
| 2 | `shaft_od` ↔ `rotor_bore` | `[-0.03, +0.03] mm` | 회전자 코어 동축 결합 |
| 3 | `bearing_od` ↔ `housing_bearing_seat` | `[-0.02, +0.03] mm` | 하우징 베어링 시트(H7 근사) |
| 4 | `rotor_od` ↔ `stator_id` | **편측 공극 `≥ 0.40 mm`** | 전자기 공극(충돌 방지 필수) |
| 5 | `stator_od` ↔ `housing_id` | `[-0.03, +0.04] mm` | 고정자 외경 압입/슬립 결합 |
| 6 | `end_winding_span` ↔ `housing_inner_len` | **축방향 여유 `≥ 1.50 mm`** | 코일 엔드와인딩-엔드캡 간섭 방지 |
| 7 | `shaft_od` ↔ `output_flange_bore` | `[-0.02, +0.05] mm` | 출력 플랜지/풀리 허브 결합 |

---

## 3. 축 지름 변경 간섭 전파 테스트 (AI CAD 필수 검증)
1. 기준 치수로 모든 7대 인터페이스가 `PASS`인지 확인합니다.
2. **`shaft_od`를 `+4.0 mm` 키운 뒤 `auto_propagate=False`**로 실행하면 **미갱신된 `bearing_front`, `bearing_rear`, `rotor_core`, `output_flange_or_pulley`**의 정확한 `mm` 간섭량을 즉시 보고해야 합니다.
3. **`auto_propagate=True`**로 재실행해 연관 내경(필요 시 베어링 외경·하우징 시트까지)을 연쇄 갱신하고 **간섭 `0`건**을 증명합니다.
