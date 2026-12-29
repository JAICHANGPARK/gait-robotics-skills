# EXO-12DOF Complete-SCI Clinical Exoskeleton — 전 부품 3D 프린팅 출력 가이드 (`250 × 250 × 250 mm`)

> **요약:** 비-COTS 전 기계 부품 **`145`개** (수밀/매니폴드 검증 **`145/145`**, `Z=0` 평면 안착)를 **`28`장의 `.3mf` 빌드 플레이트**로 자동 패킹했습니다. 베어링·볼트·모터 코일·PCB·O링 등 COTS **`252`개**는 [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)에 전량 기록했습니다.

## 1. 안전 및 공정 3-Tier 분류 (반드시 준수!)

| Tier | 부품 수 | 권장 공정 / 소재 | 출력 설정 | 안전 주의사항 |
| :--- | :---: | :--- | :--- | :--- |
| **Tier 1** | `88` | **금속 LPBF** (`Ti-6Al-4V` / `AlSi10Mg` / `17-4PH`) 또는 **데스크톱 `PA12-CF`** | `0.20 mm` · `6 walls` · `60% gyroid` | **실제 환자 하중 착용 시 반드시 금속 LPBF/CNC 사용!** 데스크톱 `PA12-CF`/`PETG-CF`는 **핏체크·벤치 프로토타입 전용** |
| **Tier 2** | `41` | `SLS/MJF PA12` 또는 `FDM PA12-CF / PC-ABS / ASA` | `0.20 mm` · `4 walls` · `40% gyroid` | 외장 커버·하우징·커프·패들·칼라·버클 **실사용 직접 출력 가능** |
| **Tier 3** | `16` | `FDM TPU 95A / 85A` | `0.20 mm` · `3 walls` · `25% gyroid` | 쿠션 패드·밑창·풋베드·토범퍼 **실사용 직접 출력 가능** (피부 접촉 시 `ISO 10993` 슬리브 병용) |

## 2. `250 mm` 초과 대형 부품 자동 분할 내역

- **`PEL_101_CNC_Al7075_Pelvic_Spine (276×152×11 mm)`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)
- **`PEL_108_PCABS_White_Backpack_Shell (300×230×118 mm)`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)
- **`PEL_109_Lumbar_Inner_Shell (268×148×9 mm)`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)
- **`EXO_ID_01_Pelvis_Aero_Cowl (360×168×70 mm)`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)
- **`EXO_ID_04_Shank_Shin_Guard (250×78×36 mm)`**: `250 mm` 초과 → `_SplitA_250mm.stl` / `_SplitB_250mm.stl`로 자동 이등분 (원본 1-piece STL은 `oversized_industrial_stl/` 보관)

## 3. 슬라이서(Bambu Studio / PrusaSlicer / OrcaSlicer) 바로 출력 `.3mf` 목록

| 플레이트 `.3mf` | Tier | 부품 수 | 소재 / 안전 |
| :--- | :--- | :---: | :--- |
| [`plates_3mf/EXO_Plate_01_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_01_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_02_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_02_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_03_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_03_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_04_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_04_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_05_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_05_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_06_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_06_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `3` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_07_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_07_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `3` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_08_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_08_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `3` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_09_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_09_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `4` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_10_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_10_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `7` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_11_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_11_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `12` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_12_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_12_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `1` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_13_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_13_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `42` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_14_T1_LPBF_PA12CF.3mf`](./plates_3mf/EXO_Plate_14_T1_LPBF_PA12CF.3mf) | `T1: Metal LPBF / PA12-CF Proto` | `8` | LPBF Ti-6Al-4V / AlSi10Mg / 17-4PH (Desktop PA12-CF fit-check ONLY) |
| [`plates_3mf/EXO_Plate_15_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_15_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_16_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_16_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_17_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_17_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_18_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_18_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_19_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_19_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_20_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_20_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_21_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_21_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `1` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_22_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_22_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `3` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_23_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_23_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `2` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_24_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_24_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `11` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_25_T2_PA12CF_SLS.3mf`](./plates_3mf/EXO_Plate_25_T2_PA12CF_SLS.3mf) | `T2: PA12-CF / SLS Direct` | `18` | SLS/MJF PA12 or FDM PA12-CF / PC-ABS / ASA (direct-use) |
| [`plates_3mf/EXO_Plate_26_T3_TPU.3mf`](./plates_3mf/EXO_Plate_26_T3_TPU.3mf) | `T3: TPU 95A/85A Direct` | `2` | FDM TPU 95A / 85A (direct-use elastomer) |
| [`plates_3mf/EXO_Plate_27_T3_TPU.3mf`](./plates_3mf/EXO_Plate_27_T3_TPU.3mf) | `T3: TPU 95A/85A Direct` | `3` | FDM TPU 95A / 85A (direct-use elastomer) |
| [`plates_3mf/EXO_Plate_28_T3_TPU.3mf`](./plates_3mf/EXO_Plate_28_T3_TPU.3mf) | `T3: TPU 95A/85A Direct` | `11` | FDM TPU 95A / 85A (direct-use elastomer) |

## 4. 상세 파일
- 개별 `Z=0` STL 전체: `parts_stl/*.stl`
- 메타데이터/수밀 검증 결과: [`PRINT_3DP_MANIFEST.json`](./PRINT_3DP_MANIFEST.json)
- 슬라이싱 설정/BOM 표: [`PRINT_3DP_BOM_AND_SETTINGS.csv`](./PRINT_3DP_BOM_AND_SETTINGS.csv)
- 제외된 COTS 정량 목록: [`cots_excluded_manifest.json`](./cots_excluded_manifest.json)
