# 12-DOF 임상 외골격 제품 디자인 외장 커버 설계 사양서 (`EXO-ID-Rev1`)

- **재질 (의료용 인증 등급)**: `Covestro Makrolon 2458` 의료용 **PC-ABS** (`ISO 10993-5` 생체적합성, `UL 94 V-0` 난연)
- **CMF 컬러 팔레트**:
  - **Main Shell (Pearl Clinical White)**: `#F4F6F9` (`VDI 27` 미세 무광, 반사/오염 방지)
  - **Structural Trim & Louvers (Graphite Slate)**: `#1E293B` (`VDI 30` 매트, 스크래치 은폐)
  - **Safety Accents (Medical Teal / Emergency Red)**: `#06B6D4` (LED 헤일로 / 포트 캡) · `#DC2626` (E-Stop 가드 칼라)
- **공통 금형 / 3D 프린팅 DFM 기준**:
  - 균일 살두께 **`2.5 mm`** (국부 수축·싱크마크 방지)
  - 드래프트 구배 **`≥ 2.5°`** (파팅라인 Z=0 하단 평면 기준 언더컷 0)
  - 내·외부 필렛 **`R ≥ 1.5 mm`**, M3/M4 황동 열융착 인서트 보스 (`Ø4.2/Ø5.6 mm` 파일럿홀)
  - **3D 프린팅 권장**: SLS `PA12` 또는 FDM `PETG / PC-ABS`, 노즐 `0.4 mm`, 레이어 `0.2 mm`, 벽 4줄, 인필 35% Gyroid (`Exo12DOF_Covers_3DP_Plate.3mf`)
- **방진·방수 (IP54)**: `ASM-100` 하단 체결 림 `1.2 mm` O-링 홈 + `EPDM Ø2.0 mm` 코드 (압축률 `25%`)

## 파트 구성 (총 17개 외장 커버)

| Part ID | 대상 모듈 | 수량 | 체결 & 실링 | 주요 기능 |
|---|---|---:|---|---|
| `EXO_ID_01_Pelvis_Aero_Cowl` | `ASM-100` 골반 섀시 | 1 | `4× M4×10` (`1.6 Nm`) + `EPDM` O-링 | E-Stop 가드 칼라, LED 라이트파이프, USB-C/XT60 캡, 배기 루버 8개 |
| `EXO_ID_02_QDD_Joint_Shroud` | `ASM-200A` QDD 관절 | 12 | `4× M3×8` 캡티브 (`0.8 Nm`) | `OD 118 mm` 돔 쉘, 방열핀 정렬 12슬롯, 중심 상태 링 창 |
| `EXO_ID_03_Thigh_Fairing_Shell` | `ASM-300` 허벅지 모듈 | 2 | `6× M3×8` (`0.8 Nm`) | `CAN-FD+48V` 배선 은폐, 스트랩 관통 슬롯, 점검창 |
| `EXO_ID_04_Shank_Shin_Guard` | `ASM-400` 종아리 모듈 | 2 | `4× M3×8` (`0.8 Nm`) | 정강이 보호 보강 리브, `Boa®` 스트랩 슬롯 2개 |
