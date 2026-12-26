# 05. 오픈소스 기계공학·전동기 CAE·Web 3D·AI 네이티브 EDA 14대 저장소 스택

보행 로봇 및 외골격의 **정밀 기구(B-Rep CAD) → 전동기/전자기/열/구조 해석(CAE) → 브라우저 인터랙티브 3D 시각화/경량화(Web 3D) → 전력전자/PCB(AI 네이티브 EDA)** 워크플로우를 라이선스 비용 없이 구축하기 위한 검증된 **14개 오픈소스 GitHub 저장소** 정리 문서입니다.

> 연계 스킬: [`gait-robot-opensource-cad-cae-web3d`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) (Skill #17), [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md) (Skill #4), [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md) (Skill #6).

---

## 1. 3D CAD 및 파라메트릭 모델링 (01–05)

| # | 저장소 | GitHub URL | 핵심 역할 | 보행 로봇 활용 포인트 |
| :-: | :--- | :--- | :--- | :--- |
| 01 | **SolidCraft** | https://github.com/tangency-labs/solidcraft | 순수 Rust 파라메트릭 3D CAD + **MCP** | AI 에이전트 직접 연결, 개별 부품 고속 시제품(MIT/Apache-2.0) |
| 02 | **FreeCAD** | https://github.com/FreeCAD/FreeCAD | 어셈블리, 간섭/여유 검사, **TechDraw 2D 도면** | 모터/감속기/케이스 조립, `KiCadStepUp` ECAD-MCAD 연동, `CROSS` URDF |
| 03 | **CadQuery** | https://github.com/CadQuery/cadquery | Python 파라메트릭 CAD & STEP 어셈블리 | 코드 기반 재현 가능한 모터·프레임 어셈블리 생성 |
| 04 | **build123d** | https://github.com/gumyr/build123d | Python 차세대 OpenCASCADE B-Rep | 중공축, 베어링 시트, 마운팅 브래킷, CNC/사출 `.STEP` |
| 05 | **OpenSCAD** | https://github.com/openscad/openscad | 선언형 파라메트릭 CSG 스크립트 | 풀리, 스페이서, 심(shim) 등 재사용 부품 즉시 재생성 |

---

## 2. 전동기 및 다중물리 시뮬레이션 / CAE (06–08)

치수, 재료, 운전 조건(토크/전류/속도/주위온도)이 확정된 뒤 **실제 물리 방정식 솔버**로 검증하는 단계입니다.

| # | 저장소 | GitHub URL | 핵심 역할 | 보행 로봇 활용 포인트 & 주의사항 |
| :-: | :--- | :--- | :--- | :--- |
| 06 | **Pyleecan** | https://github.com/Eomys/pyleecan | Python 전기기계(BLDC/PMSM/유도기) 모델링 | 고정자/회전자/권선 파라메트릭 설계 *(FEMM 연동은 Windows 별도 설치 필요; 크로스플랫폼은 Elmer/Gmsh 활용)* |
| 07 | **Elmer FEM** | https://github.com/ElmerCSC/elmerfem | 전자기장(EM) & 열전달 멀티피직스 FEM | 권선/코어 손실, 모터 발열, PCB 기생 성분 및 EMC 분석 |
| 08 | **CalculiX** | https://github.com/Dhondtguido/CalculiX | 구조 변형/응력 FEA (`.inp`) | 100 kg 환자 하중·피크 토크 조건 중공축 비틀림, 하우징 플랜지 안전계수 검증 |

---

## 3. Web 3D 렌더링, 최적화 및 브라우저 게시 (09–12)

| # | 저장소 | GitHub URL | 핵심 역할 | 보행 로봇 활용 포인트 |
| :-: | :--- | :--- | :--- | :--- |
| 09 | **Three.js** | https://github.com/mrdoob/three.js | WebGL/WebGPU 3D 뷰어 & 애니메이션 | 오빗 카메라, 투명 하우징, 수직 와이프 엣지 드러내기, 부품 콜아웃 라벨 |
| 10 | **glTF Transform** | https://github.com/donmccurdy/glTF-Transform | GLB/glTF 씬 최적화 & 텍스처 압축 | 웹 배포 전 용량 축소 및 머티리얼/노드 이름 보존 |
| 11 | **meshoptimizer** | https://github.com/zeux/meshoptimizer | 밀집 메시 단순화·압축 | 고해상도 CAD 내보내기 메시를 브라우저 60 FPS로 가속 |
| 12 | **Model Viewer** | https://github.com/google/model-viewer | `<model-viewer>` 웹 임베드 게시 | 문서·리뷰 페이지에서 클릭 한 번으로 회전/확대/AR 미리보기 |

---

## 4. AI 네이티브 전력전자 & PCB 에이전틱 워크벤치 (13–15)

| # | 저장소 | GitHub URL | 핵심 역할 | 보행 로봇 활용 포인트 |
| :-: | :--- | :--- | :--- | :--- |
| 13 | **OpenPE** | https://github.com/Open-Power-Electronics/OpenPE | **KiCad 10** + `ngspice` + **`Pulsim`** + **`Gmsh`/`Elmer`** + `Open CASCADE` AI 전력전자 워크벤치 | 20–40 kHz BLDC 모터드라이버 스위칭/기생/열/DC 전압강하/EMC 검증(Antigravity·Claude·Codex 연동) |
| 14 | **Backplane Works** | https://github.com/BackplaneWorks/Backplane | Rust 로컬 허브(`backplane-hub`) + **KiCad IPC API 포크** + FreeCAD/SolidCraft MCAD | Git 버전 관리 기반 멀티에이전트 회로/PCB/케이스 협업([backplaneworks.com](https://backplaneworks.com/)) |
| 15 | **Kelvin** | https://github.com/hridaya423/kelvin | Rust + `wgpu` 네이티브 **KiCad 10** EDA + **내장 오토라우터** + **AI MCP (`open`/`search`/`do`/`render`)** (GPL-3.0) | 단일 창 회로/PCB/3D/Gerber 뷰어, 에이전트 변경 **DRC Diff 리뷰**, Altium/Eagle 등 14종 이상 임포트([trykelvin.app](https://trykelvin.app/)) |

---

## 5. AI 생성 CAD 어셈블리 필수 엔지니어링 프로토콜

1. **누락 치수 먼저 질문 & 가정(Assumption) 라벨링:** 모델링 전 빠진 핵심 치수(축경, 베어링 규격, 공극, 토크)를 확인하고, 시각 시제품용으로 넣은 값은 모두 `assumptions`에 명시합니다.
2. **부품별 독립 네이밍 유지:** `hollow_shaft`, `rotor_core`, `stator_stack`, `end_windings`, `bearing_front`, `bearing_rear`, `housing_shell`, `output_flange_or_pulley`, `cooling_fan_or_encoder` 등 개별 이름을 STEP → GLB → Three.js까지 보존합니다.
3. **시각 효과와 시뮬레이션 결과의 엄격한 분리:** 렌더링/와이프/금속 셰이더는 시각화 계층일 뿐이며, FEA·전자기·열 결과는 반드시 실제 **CalculiX / Elmer / Pyleecan / Ngspice / Pulsim** 솔버 실행 여부(`solver_status`)로 구분해 표기합니다.
4. **축 지름 변경 간섭 전파 테스트 (최우선 검증):**
   - 기준 어셈블리를 만든 뒤 **축 지름(`shaft_od_mm`)을 바꿨을 때** 베어링 내경·회전자 보어·출력 플랜지/풀리 등 **맞물리지 않는 부품을 정확히 목록화**하고, `auto_propagate=True`로 연쇄 치수 업데이트 후 간섭 `0`건을 재확인합니다.

---

## 6. 주의 및 규제 범위
본 문서의 오픈소스 스택과 자동 생성 스크립트는 **교육·연구·시뮬레이션·초기 프로토타이핑**용입니다. 실제 환자 착용·상용화 전에는 공인 B-Rep 공차 검토, **IEC 60601-1 / 60601-1-2 / 80601-2-78** 시험 및 규제 인허가가 필수입니다.
