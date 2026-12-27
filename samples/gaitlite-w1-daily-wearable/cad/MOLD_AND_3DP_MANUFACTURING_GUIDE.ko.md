# `GaitLite-W1` 금형 제작(사출성형) & 3D 프린팅 제조 가이드

> 본 문서는 [`build_mold_and_3dp_pack.py`](file://samples/gaitlite-w1-daily-wearable/cad/build_mold_and_3dp_pack.py) 및 [`mold_and_3dp_report.json`](file://samples/gaitlite-w1-daily-wearable/cad/mold_and_3dp_report.json) 검증 결과를 바탕으로 **금형/사출 업체 RFQ(견적·제작 의뢰)**와 **FDM/MJF/SLS 3D 프린팅 시제품 출력**에 바로 투입할 수 있도록 정리한 실무 가이드입니다.  
> 종합 DFM 리포트 이미지: [`gaitlite_mold_and_3dp_dfm.png`](file://./assets/gaitlite_mold_and_3dp_dfm.png)

---

## 1. 사출 금형(Injection Mold) 발주 파일 및 RFQ 체크리스트

| 부품 ID | `.STEP` 파일 (AP214/242) | 용량 | 권장 수지 | 공칭 살두께 / 구배각 | 수축률 보정 | 언더컷 / 특이사항 | DFM |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| **`LW_104`** | [`LW_104_Clamshell_MoldReady.step`](file://samples/gaitlite-w1-daily-wearable/cad/mold_ready/LW_104_Clamshell_MoldReady.step) | `581.1 KB` | **`PC/ABS` (UL94 V-0)** | `2.5 mm` / 외 `2.0°` · 내 `1.5°` | `0.4–0.7%` | `0`개 · 리브 `1.5 mm` (`0.60×`) · 보스 `OD/ID=2.06` · **IP54 O-링 글랜드 (`21.2%` 압축)** | **PASS** |
| **`LW_210`** | [`LW_210_DomedCover_MoldReady.step`](file://samples/gaitlite-w1-daily-wearable/cad/mold_ready/LW_210_DomedCover_MoldReady.step) | `98.6 KB` | **`PC/ABS` (UL94 V-0)** | `2.5 mm` / 외/내 `2.0°` | `0.4–0.7%` | `0`개 · `Ø46 mm` 회전 클리어런스 · `6× M3` 카운터보어 · 리브 `1.2 mm` (`0.48×`) | **PASS** |
| **`LW_308`** | [`LW_308_ThighPaddle_MoldReady.step`](file://samples/gaitlite-w1-daily-wearable/cad/mold_ready/LW_308_ThighPaddle_MoldReady.step) | `209.0 KB` | **`PA66-GF30`** | `2.7 mm` / 축방향 `1.5°` | `0.2–0.6%` | `0`개 · `3× 1.5 mm` 아치 보강 리브 · 스트레이트 풀 웨빙 슬롯 (`34×4.0 mm`) | **PASS** |

### 금형 업체 전달 시 필수 협의 항목 (DFM Sign-off)
1. **수지 등급 지정**: 피부 인접 외장부(`LW_104`, `LW_210`)는 `UL 94 V-0` 난연 `PC/ABS` (예: Lotte Starex / Covestro Bayblend FR3010), 하중 부담 허벅지 패들(`LW_308`)은 `PA66-GF30` (수분 컨디셔닝 포함).
2. **금형 강재 및 캐비티**: 양산 전 브리지 툴링(`P20` / 알루미늄 `7075`, ~5,000–20,000샷) vs 본금형(`NAK80` / `S136`, SPI 표면 유지).
3. **표면 텍스처(SPI/VDI)**: 외관면 **`VDI 24` / `SPI C1–C2`** (무광 파우더 질감, `2.0°` 이상 구배 권장), 내부 실링 홈(`LW_104` IP54 O-링 글랜드)은 **`SPI A2–A3` 경면 연마**.
4. **게이트 · 이젝터 핀 · 파팅 라인**: 금형사 **Moldflow(유동/변형/웰드라인)** 검토 후 `LW_104` 배터리 베이 안쪽 등 비노출면에 서브마린/핫러너 게이트 및 이젝터 핀 배치 확정.
5. **실링 부품**: `LW_104` O-링 글랜드(`1.6 mm` 폭 × `1.3 mm` 깊이)에는 `Ø1.65 mm` EPDM/실리콘 코드(`50–60 Shore A`, 목표 압축률 `~21.2%`) 매칭.

> **주의 (정직한 한계):** 본 `.STEP` 파일들은 구배각·보강리브·보스·O-링 홈·무언더컷 검증을 통과한 **DFM 준비 형상(Mold-Ready Handoff)**입니다. 최종 수축률 보정, 코어/캐비티 분할(파팅라인), 냉각 채널 및 러너/게이트 설계는 금형 제작사의 툴링 엔지니어와 함께 T0 시사출로 확정해야 합니다.

---

## 2. 3D 프린팅 시제품 출력 가이드 (`.3MF` / `.STL`, `Z=0` 안착 완료)

> 모든 메시가 **`watertight_manifold = True`**, **`z_min = 0.000 mm`** 안착 및 `250 × 250 × 250 mm` 빌드 볼륨 적합성 검증(`4/4 PASS`)을 통과했습니다.

- **일괄 원클릭 출력 플레이트 (`123.9 KB`):** [`GaitLite_W1_Full_BuildPlate.3mf`](file://samples/gaitlite-w1-daily-wearable/cad/print_3dp/GaitLite_W1_Full_BuildPlate.3mf) — `Bambu Studio`, `OrcaSlicer`, `PrusaSlicer`, `HP MJF`에서 열자마자 바로 슬라이싱 가능합니다.
- **개별 파일 목록 ([`cad/print_3dp/`](file://samples/gaitlite-w1-daily-wearable/cad/print_3dp/)):**
  - `LW_104_Clamshell_Z0.3mf` / `.stl` (`220.0 × 76.0 × 30.0 mm`, `6,884` tri) — **권장: `PA12 MJF/SLS`** 또는 `PETG-CF` / `ASA`
  - `LW_210_DomedCover_Z0.3mf` / `.stl` (`66.0 × 66.0 × 5.2 mm`, `2,580` tri) — **권장: `PETG-CF` / `PA12`**
  - `LW_308_ThighPaddle_Z0.3mf` / `.stl` (`115.0 × 59.6 × 56.0 mm`, `1,402` tri) — **권장: `PA12 MJF/SLS`** (웨빙 슬롯 브릿지·강도 우수)
  - `LW_Buckle_Strap_Kit_Z0.3mf` / `.stl` (`104.9 × 41.5 × 7.4 mm`, `2,252` tri) — **권장: `PETG-CF` / `PA6-CF` / `ASA`** (2× 래더락 + 2× 마그네틱 퀵버클 하우징)

### 권장 슬라이서 파라미터 (FDM 기준)
| 항목 | `LW_104` / `LW_210` | `LW_308` / 버클 키트 |
| :--- | :---: | :---: |
| **추천 필라멘트** | `PETG-CF` / `ASA` (내열 `≥ 80°C`) | `PA12-CF` / `PETG-CF` (내충격) |
| **노즐 / 레이어 높이** | `0.4 mm` (경화강) / `0.20 mm` | `0.4 mm` (경화강) / `0.16–0.20 mm` |
| **외벽(Wall Loops)** | `4`줄 (`1.6 mm`+) | `5–6`줄 (`2.0 mm`+) |
| **내부 채움(Infill)** | `30–40%` Gyroid | `45–60%` Gyroid |
| **서포트** | 배터리/리브 없음 (`0` 오버행), 기본 `Tree Auto` | 웨빙 슬롯 브릿지 가능 (`PA12 MJF`는 무서포트) |
| **황동 히트셋 인서트** | `LW_104` 보스 `ID 3.2 mm` → **`M3 Ø4.0×5.7 mm`** 열압입 시 `Ø4.0` 리밍 권장 | `LW_308`은 스트레이트 스루 볼트 체결 |

### 후가공 및 조립 팁
1. `PA12 MJF/SLS` 출력물은 **비드 블라스팅 + 증기 스무딩(Vapor Smoothing)** 적용 시 IP54 O-링 밀폐성과 피부 착용감이 크게 향상됩니다.
2. `LW_104` 모서리 보스 4곳에 `M3` 황동 히트셋 인서트(예: `Ruthex RX-M3x5.7`)를 `215–230°C`(PETG-CF 기준) / `260°C`(PA-CF 기준)로 수직 압입합니다.
3. 피부 직접 접촉부(`LW_101`, `LW_309` 쿠션)는 출력물이 아닌 `ISO 10993` 인증 TPU/의료용 실리콘 패드를 별도 적용해야 합니다.
