# GaitLite-W1 Daily Wearable Hip Exoskeleton (< 2 kg) — 전 부품 3D 프린팅 출력 가이드 (`250 × 250 × 250 mm`)

> **요약:** 비-COTS 전 기계 부품 **`91`개** (수밀/매니폴드 검증 **`91/91`**, `Z=0` 평면 안착)를 **`8`장의 `.3mf` 빌드 플레이트**로 자동 패킹했습니다. 베어링·볼트·모터 코일·PCB·O링 등 COTS **`122`개**는 [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)에 전량 기록했습니다.

## 1. 안전 및 공정 3-Tier 분류 (반드시 준수!)

| Tier | 부품 수 | 권장 공정 / 소재 | 출력 설정 | 안전 주의사항 |
| :--- | :---: | :--- | :--- | :--- |
| **Tier 1** | `55` | **금속 LPBF** (`Ti-6Al-4V` / `AlSi10Mg` / `17-4PH`) 또는 **데스크톱 `PA12-CF`** | `0.20 mm` · `6 walls` · `60% gyroid` | **실제 환자 하중 착용 시 반드시 금속 LPBF/CNC 사용!** 데스크톱 `PA12-CF`/`PETG-CF`는 **핏체크·벤치 프로토타입 전용** |
| **Tier 2** | `32` | `SLS/MJF PA12` 또는 `FDM PA12-CF / PC-ABS / ASA` | `0.20 mm` · `4 walls` · `40% gyroid` | 외장 커버·하우징·커프·패들·칼라·버클 **실사용 직접 출력 가능** |
| **Tier 3** | `4` | `FDM TPU 95A / 85A` | `0.20 mm` · `3 walls` · `25% gyroid` | 쿠션 패드·밑창·풋베드·토범퍼 **실사용 직접 출력 가능** (피부 접촉 시 `ISO 10993` 슬리브 병용) |

## 2. `250 mm` 초과 대형 부품 자동 분할 내역

- 해당 없음 (모든 부품이 단일 `250 × 250 × 250 mm` 베드에 그대로 적재됩니다.)

## 3. 슬라이서(Bambu Studio / PrusaSlicer / OrcaSlicer) 바로 출력 `.3mf` 목록

| 플레이트 `.3mf` | Tier | 부품 수 | 소재 / 안전 |
| :--- | :--- | :---: | :--- |
| [`plates_3mf/GW1_Plate_01_T1_LPBF_PA12CF.3mf`](./plates_3mf/GW1_Plate_01_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `4` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/GW1_Plate_02_T1_LPBF_PA12CF.3mf`](./plates_3mf/GW1_Plate_02_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `8` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/GW1_Plate_03_T1_LPBF_PA12CF.3mf`](./plates_3mf/GW1_Plate_03_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `18` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/GW1_Plate_04_T1_LPBF_PA12CF.3mf`](./plates_3mf/GW1_Plate_04_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `25` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/GW1_Plate_05_T2_PA12CF_SLS.3mf`](./plates_3mf/GW1_Plate_05_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `2` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/GW1_Plate_06_T2_PA12CF_SLS.3mf`](./plates_3mf/GW1_Plate_06_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `15` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/GW1_Plate_07_T2_PA12CF_SLS.3mf`](./plates_3mf/GW1_Plate_07_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `15` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/GW1_Plate_08_T3_TPU.3mf`](./plates_3mf/GW1_Plate_08_T3_TPU.3mf) | `T3: TPU 95A/85A Direct` | `4` | FDM TPU 95A / 85A (direct-use elastomer) |

## 4. 상세 파일
- 개별 `Z=0` STL 전체: `parts_stl/*.stl`
- 메타데이터/수밀 검증 결과: [`PRINT_3DP_MANIFEST.json`](./PRINT_3DP_MANIFEST.json)
- 슬라이싱 설정/BOM 표: [`PRINT_3DP_BOM_AND_SETTINGS.csv`](./PRINT_3DP_BOM_AND_SETTINGS.csv)
- 제외된 COTS 정량 목록: [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)
