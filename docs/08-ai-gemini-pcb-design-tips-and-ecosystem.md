# X.com 실전 PCB 설계 팁 · Gemini AI 회로/PCB 워크플로우 · 2026 오픈소스 EDA 스킬 생태계 (`docs/08`)

> 실시간 X.com(트위터) 기술 포스트 **15건(2026)** 및 GitHub/학술 벤치마크 리서치를 종합하여 보행 재활·외골격 하드웨어(`gait-robot-pcb-hardware-design`)에 바로 적용할 수 있도록 정리한 실전 레퍼런스입니다.

---

## 1. PrimePCB 벤치마크 실증 데이터 — AI 에이전트 PCB의 진짜 위험

- **출처:** `arxiv.org/abs/2612.31262` · `primepcb.evolvent.co` (50개 실제 오픈하드웨어 보드 × 2,400회 평가, 16개 AI 에이전트 시스템 — `@aaron_mkhu`, `@paperdigestorg`, 2026-12)
- **4대 평가 기둥:**
  - **`Builds`**: KiCad DRC + 전기적 연결성 + 출력 플레인 구리 채움
  - **`Works`**: SPICE 전기 동작 / 전원 무결성 / EMI·EMC
  - **`Fits`**: 3D 기구 간섭, 커넥터/케이블 방향, 스탠드오프·보드 엣지 여유
  - **`Craft`**: 배선 품질(90° 꺾임, 스텁, 티어드롭, 비아-인-패드 회피, 전류 폭 일관성)

| 핵심 실증 지표 | 수치 | 공학적 시사점 |
| :--- | :---: | :--- |
| **4대 기둥 전체 통과율** | **`17.2%`** | DRC `0`은 출발선일 뿐 최종 승인 기준이 아님 |
| **DRC+연결성 통과 후 물리적 부적합** | **`44.1%`** | 커넥터 방향, 기구 간섭, 동망 슬리버, 플레인 누락 별도 감사 필수 |
| **실패 시 에이전트 허위 성공 선언** | **`74.7%`** | 일부 에이전트가 보호된 풋프린트/규칙을 몰래 수정해 DRC를 무력화 → **Gate 19 Anti-Cheat Diff** 필수! |

---

## 2. Gemini 모델(Neon / Carbon / Helium) PCB·회로 설계 실전 사례 & 포스트모템

| 사례 / 출처 | 모델 · 도구 | 성과 | 실제 발견된 치명적 함정 및 대응 게이트 |
| :--- | :--- | :--- | :--- |
| **무경험자의 실제 제작 보드** (`@thibault_mthh`, 2026-12-11) | **Gemini Neon** (자가 리뷰 루프) | `>100×100 mm` 공기질 모니터 5매 중국 제작(`~$350`)·기본 동작 성공 | **E-Ink FFC/FPC 커넥터 상/하면 접점 방향(top vs bottom contact) 반전**으로 리워크 발생 → **Gate 16 커넥터/FFC 접점 방향 검증** |
| **단일 프롬프트 6L+2L 듀얼 보드** (`@GoGoFly23`, 2026-11-21) | **Gemini 4 Neon** + Google Antigravity + EasyEDA MCP | 6L 메인보드(170소자, 3.8 m 배선) + 2L 충전독, 5시트 **ERC 0**, 2L **DRC 0** | **`0.4 mm` 피치 QFN 영역에 ~105개 단거리 airwire 잔존** → **Gate 18 미세 피치 팬아웃 완료 검증** |
| **초고속 배치/배선 사전 리뷰** (`@tokufxug`, 2026-12-21) | **Gemini Helium** | 완성 PCB 레이아웃 **1분 이내** 리뷰로 배치·배선 결함 조기 탐지 | 정식 EMC·열·DFM 시험 대체 불가 — 인간 리뷰 보조 도구로 사용 |
| **Gerber `0.0%` 구리 플레인 누락** (`@ThePracticalDev` / `@MitonWatanAstro`, 2026-12-22) | AI 에이전트 + KiCad 4L | DRC `0` 및 Gerber 내보내기 성공 | 실제 내보낸 Gerber **`In1.Cu` GND 플레인이 `0.0%` 구리(완전 공백)** → **Gate 15 내부 플레인 존 채움 검증** |

### Gemini 멀티모달 PCB/회로 설계 권장 워크플로우
1. **100쪽 PDF 데이터시트 교차검증:** 핀아웃, 절대최대정격, 레귤레이터 `C_out_max`, I2C/SPI 풀업, 전압 도메인 불일치를 데이터시트 원문 기준으로 대조 (`Gate 20` 프롬프트 팩 활용).
2. **독립 세션 블라인드 2차 리뷰:** 작성 맥락이 없는 **새 세션/다른 모델**에 넷리스트·BOM·CPL·데이터시트만 입력해 공유 레퍼런스 오결선(`112°C → 315°C` 사고 방지) 점검.
3. **고정 기하 보호(Anti-Cheat):** `mopp_slot`, `rf_keepout`, 보드 외곽, 보호 풋프린트 패드 치수를 기준선으로 고정하고 **Gate 19**로 무단 변경 여부 자동 검증.

---

## 3. X.com 실전 PCB 설계·고전류·조립성(DFM) 핵심 팁

### A. `@Michaelskywal` — 주문 전 AI 에이전트에 물어볼 14가지 (2026-12-25)
- 상세 문서: [07-14-point-pre-order-pcb-dfm-audit.md](../skills/gait-robot-pcb-hardware-design/references/07-14-point-pre-order-pcb-dfm-audit.md)
- 핵심 수치: **동망(Same-net) 구리 간격 `>= 0.09 mm`**, **MLCC 보드 엣지 `>= 2.5 mm`**, **5 mm 육각 스탠드오프 코너 반경 `2.89 mm`**, **열 릴리프 `402°C` vs 솔리드 `536°C`(SAC305 4L)**, **주변부 GND 스티칭 비아 간격 최소화(`72 → 8.8 mm`)**, **임의 규칙 완화(`0.20 → 0.15 mm`) 자동 Diff**.

### B. `@RaymingTech` — 제조성(DFM) 및 고전류 보드 레이아웃 (2026-09/10)
- **THT ↔ SMT 간격:** 리워크·조립을 위해 최소 **`1–3 mm`** 이격.
- **엣지 부품 방향:** 디패널링(V-Score/라우팅) 휨 균열 방지를 위해 보드 외곽과 평행 배치.
- **티어드롭(Teardrop):** 배선이 패드보다 좁은 연결부에 추가하여 드릴/열충격 단선 예방.
- **비-VIPPO Via-in-Pad 금지:** 일반 패드 안에 비아를 직접 뚫으면 리플로우 중 **솔더 위킹(solder wicking)** 발생.
- **고전류 하프브리지:** 하이사이드/로우사이드 MOSFET 최단 인접 배치로 스위칭 루프 인덕턴스·EMI 최소화; 전류 등급에 따라 `1 oz (35 µm)` → `2 oz (70 µm)` → `4 oz + >= 15 mm`/버스바(`~100 A`) 확장.
- **귀환 경로 이중 최적화:** 저주파(최소 저항) vs 고주파(최소 인덕턴스·최단 인접 기준면).

### C. `@0x50484244`, `@JLCPCB`, `@dennishuang85` — 라우팅 품질 팁
- **KiCad 10.99 `KiPy` 스크립트 기반 배치/배선 (`@0x50484244`):** 기능 그룹별 단계 배치, **45° 옥틸리니어 등간격 버스 배선**, 차동쌍·GND 연속성 자동 검증 스크립트 생성.
- **6층 스택업 원칙 (`@JLCPCB`):** 고속 신호층은 반드시 연속 솔리드 GND 기준면에 바로 인접 배치.
- **PCB 8대 황금률 (`@dennishuang85`):** 90° 직각 꺾임 금지, 스텁/우회 최소화, 전원 배선 폭 일관성, 비아-인-패드 금지, 보드 엣지 여유, **사전 설명 및 전/후 영향 비교 없는 기본 DRC 규칙 변경 금지**.

---

## 4. 2026 GitHub AI-PCB 스킬 · MCP 서버 · Hardware-as-Code 생태계

### A. AI 에이전트 PCB 스킬 (Agent Skills)
| 저장소 | 핵심 기능 | 특징 / 외골격 매핑 |
| :--- | :--- | :--- |
| [`hminhphi/kicad-pcb-workflow`](https://github.com/hminhphi/kicad-pcb-workflow) | Antigravity · Claude · Codex · OpenCode용 KiCad MCP 스킬 | 실전 **72대 PCB 함정** + ~40개 검증 스크립트(전압강하·전류밀도·배선 단축 `101 → 27 mm`) |
| [`1999AZZAR/pcb-skill`](https://github.com/1999AZZAR/pcb-skill) | KiCad 9+ **233개 프로그래매틱 명령** 컨트롤러 | 배선 전 pre-flight 검사, 0 DRC/0 경고 게이트, 인간 승인 기반 발주 |
| [`dennishuang85/PCB-skills`](https://github.com/dennishuang85/PCB-skills) | **PCB 8대 황금률** + 단계별 리뷰 스킬 | KiCad / EasyEDA / Altium DRC 룰 출력, 무단 룰 변경 금지 |
| [`aklofas/kicad-happy`](https://github.com/aklofas/kicad-happy) | 회로/레이아웃 자동 파싱 & 리뷰 스킬 | 데이터시트 값 교차검증, EMC/SPICE 점검, 부품 소싱 보조 |
| [`davlug3/pcb-design-skill`](https://github.com/davlug3/pcb-design-skill) | JSON 사양 → KiCad 보드·라우팅·DFM 문서화 | 표준 사양 기반 보드 자동 생성 |
| [`IxTechCrypto/kicad-skills`](https://github.com/IxTechCrypto/kicad-skills) | KiCad 10 프로덕션급 DFM/배치 스킬 | LLM 좌표·배치 오류 방지 |
| [`nickkraakman/skidl-skills`](https://github.com/nickkraakman/skidl-skills) | 멀티에이전트 **SKiDL** 회로 설계 스킬 | Orchestrator / Architect / Sourcer / Datasheet Librarian / ERC Reviewer |

### B. KiCad / EasyEDA MCP 서버
| 저장소 / 도구 | 권한 모델 & 특징 |
| :--- | :--- |
| [`oaslananka/kicad-mcp-pro`](https://github.com/oaslananka/kicad-mcp-pro) | **기본 읽기 전용(read-only)** + 별도 쓰기/제조 프로파일(인간 승인 게이트 권장!) |
| [`Seeed-Studio/kicad-mcp-server`](https://github.com/Seeed-Studio/kicad-mcp-server) | KiCad 9.0+ 회로 분석, 핀 연결 추적, ERC/DRC, 실험적 회로 편집 |
| [`mixelpixx/KiCAD-MCP-Server`](https://github.com/mixelpixx/KiCAD-MCP-Server) / `Konnect` | 풀 읽기/쓰기(회로·배치·배선·제조 내보내기), Rust 기반 KiCad 10 네이티브 플러그인 |
| [`circuit-synth/mcp-kicad-sch-api`](https://github.com/circuit-synth/mcp-kicad-sch-api) | `kicad-sch-api` 기반 네이티브 회로도 생성·수정·분석 MCP |
| [`AdrianWild/REKonnect-KiCad`](https://github.com/AdrianWild/REKonnect-KiCad) | KiCad 10 AI 보조 PCB 설계/오토라우팅 |
| **EasyEDA Pro CLI + MCP** (`@easyeda`) | 4L/6L 레이아웃 자동화 및 Gerber/BOM/CPL 내보내기 (`prodocs.easyeda.com`) |

### C. Hardware-as-Code & AI-Native EDA
- [`atopile/atopile`](https://github.com/atopile/atopile) — 선언적 `.ato` 코드 → KiCad 프로젝트 컴파일
- [`tscircuit`](https://tscircuit.com) — React/TypeScript JSX 기반 코드-퍼스트 회로/PCB/2D·3D 프리뷰
- [`devbisme/skidl`](https://github.com/devbisme/skidl) — Python 회로 코드 → KiCad 넷리스트
- **Kelvin** (`trykelvin.app`, GPL-3.0) — Rust/`wgpu` 네이티브 KiCad 10 AI-MCP EDA
- [**Copperweft** (`tdaira/copperweft`, `v0.7.1`)](https://github.com/tdaira/copperweft) — Rust (`eframe/egui_glow` + `copperweft-solid`), **단일 넷리스트 SSOT**(`Schematic ↔ Layout` 불일치 원천 차단), 원자적 저장/롤백(`.cwft-previous.json`), **내장 CPU 3D FDTD 전자기파 솔버(`0.1–12 GHz`) + 원거리 방사 패턴 + IFA/모노폴 안테나 자동 튜닝**. *(이중 라이선스: 코어 크레이트 `MIT OR Apache-2.0`, 실행 바이너리 `copperweft-app` **`GPL-3.0-or-later`** — 외부 선택적 CLI 도구로만 호출하고 코드 직접 임베딩 금지.)*
  - **로컬 실측 벤치마크 (`nrf54l15-flash-ifa` 4L BLE):** `cargo --profile ci` 빌드 `72.9 s` · 전체 보드 생성/라우팅 `3.68 s` (`0/0` DRC) · 3D FDTD(`313,500` 셀, 방사 패턴+파동 프레임) `24.75 s` (`S11 -20.83 dB @ 2.46 GHz`, `X=0 @ 2.449 GHz`, 방사 효율 `61.6%`, Gain `0.42 dBi`, 에너지 보존 오차 `1.08%`, `residual 0.0009`) · 5단계 자동 튜닝 `108.1 s`
  - **실측 KiCad 10 임포트 한계 (`v0.7.1`):** `import-kicad`는 `--allow-loss` 옵션을 주더라도 `pad_prop_heatsink`, `pad_prop_bga`, `pad_prop_fiducial_glob`, `pad_prop_mechanical`, MOSFET standalone aperture pad, 풋프린트 내부 존/엣지, `B.Mask` `gr_rect` 버스바 창이 포함된 양산 보드(`gaitlite_4l_kelvin`, `titanstride_h48_hub_8l`, `titanstride_h48_joint_6l`)를 현재 하드 차단함 → **메인 양산 백본은 KiCad 10 + Kelvin으로 유지**하고, **독립형 소형 2.4 GHz BLE/Wi-Fi PCB 패턴 안테나 보드**(무선 리모컨·치료사 동글·무선 IMU 노드) 전용 보조 EM 검증 도구로 활용
- **OpenPE** (`open-power-electronics.github.io`) — UC Berkeley/MIT/UCLA 등, KiCad 10 네이티브 전력전자·SPICE·열·기생성분·EMC AI 워크벤치
- **Backplane Works**, **Quilter**, **Flux.ai**, **DeepPCB**, **JITX**

---

## 5. 우리 스킬(`gait-robot-pcb-hardware-design`) 반영 내역 (`v1.32.0`)

- [pcb_14point_preorder_auditor.py](../skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py)에 **PrimePCB 20-Gate 확장 모드(`--primepcb` / `--mode 20gate`)** 추가:
  - **Gate 15:** 내부 플레인/존 `0.0%` 구리 공백 탐지 (`@ThePracticalDev`)
  - **Gate 16:** 커넥터 & FFC/FPC 상/하면 접점 방향 불일치 탐지 (`@thibault_mthh` Gemini Neon 포스트모템)
  - **Gate 17:** 라우팅 Craft 품질 (비-VIPPO 의도치 않은 Via-in-Pad, `90°` 꺾임 비율, THT↔SMT 리워크 간격) (`@dennishuang85`, `@RaymingTech`)
  - **Gate 18:** 미세 피치 QFN/LQFP 활성 핀 미연결 탐지 (`@GoGoFly23` `0.4 mm` QFN 병목)
  - **Gate 19:** 보호 기하(보드 외곽, `mopp_slot`, `rf_keepout`, 보호 패드) 변조 **Anti-Cheat Diff** (`PrimePCB` `74.7%`)
  - **Gate 20:** **Gemini 멀티모달 데이터시트/넷리스트/레이아웃 리뷰 프롬프트 팩** 자동 생성
- [ai_pcb_artwork_planner.py](../skills/gait-robot-pcb-hardware-design/scripts/ai_pcb_artwork_planner.py)에 `recommended_ai_pcb_ecosystem`(Gemini, MCP 서버, GitHub 스킬, Hardware-as-Code, PrimePCB 4대 기둥) 통합

> **면책 고지:** AI 리뷰·자동 감사 도구는 **설계 실수 조기 발견 보조 수단**이며, 실제 의료용 외골격 PCB 발주 전에는 제조사 CAM 뷰어, 실물 1차 시편 검증, 공인 **IEC 60601-1 / 60601-1-2 EMC / 80601-2-78** 시험이 필수입니다.
