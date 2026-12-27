# Build Reproducibility & Release Record — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

Compliant with **IEC 62304 §5.8 (Software Release)**, **§8.3 (Configuration Status Accounting)**, and **US FDA June 2023 Build Environment Reproducibility**.

## 1. Release Identification & VCS State

- **Release Version / Baseline ID:** `1.0.0`
- **IEC 62304 Safety Class:** `Class A`
- **FDA Documentation Level:** `ENHANCED`
- **Git Commit (`HEAD`):** `BASELINE_TEMPLATE`
- **Git Tag:** `v1.0.0`
- **Git Branch:** `main`
- **Working Tree Dirty?:** `False` *(must be `False` for formal release freeze)*
- **Record Generated (UTC):** `2026-12-27T04:16:15Z`

## 2. Locked Build Environment & Toolchain

| Layer | Compiler / Runtime | Pinned Version | Deterministic Build Flags |
| :--- | :--- | :--- | :--- |
| Layer-0 (RT MCU) | `arm-none-eabi-gcc` | `13.2.1` | `-std=c99 -O2 -Wall -Wextra -Werror -fno-common -fstack-usage` |
| Layer-1 (ROS 2 / Control) | `gcc` / `g++` | `13.2.0` | `-std=c++20 -O2 -Wall -Wextra -Werror -DCMAKE_BUILD_TYPE=Release` |
| Layer-2 (Wireless BLE) | `zephyr-sdk` | `0.16.8` | `west build -p always -b nrf5340dk_nrf5340_cpuapp` |
| Verification Runner | `uv / python3` | `uv (Python 3.12)` | `uv run python -m unittest discover -p 'test_*.py' -v` |

## 3. Baseline Configuration Item Checksums (Sample / Full in `02_CI_Baseline_Register.csv`)

| CI ID | Path | Layer | Version | SHA-256 Digest |
| :--- | :--- | :--- | :--- | :--- |
| `CI-L0-001` | `firmware/layer0/sto_safety_interlock.c` | Layer-0-RT | `1.0.0` | `ee07f9366a426fe060e5dd71e310b90ce4c4fa3b17da2260f573da6fa76ec6fe` |
| `CI-L0-002` | `firmware/layer0/watchdog_supervisor.c` | Layer-0-RT | `1.0.0` | `7f2d963a9a6f660bf98d83ed32f5fa53287d9336425890a242f0de4ff4ca7c53` |
| `CI-L0-003` | `firmware/layer0/hocbf_torque_clamp.c` | Layer-0-RT | `1.0.0` | `171830611a4cac32a7225f2a4a790844725873b5dc28607ca5f7c8f8eae0fb60` |
| `CI-L0-004` | `firmware/layer0/canfd_crc16_codec.c` | Layer-0-RT | `1.0.0` | `d1ba78127f5b4cc94334acd4f10e7dab06be8a191dd029961da06b03fb3eddfa` |
| `CI-L0-005` | `firmware/layer0/thermal_cutoff_guard.c` | Layer-0-RT | `1.0.0` | `77b619ac2af2da6923ccb764aa2415547f3d75f42a1fff88d126ad77f3f0a45e` |
| `CI-L1-001` | `control/layer1/clinical_master_fsm.cpp` | Layer-1-Control | `1.0.0` | `8daa8a34a403368df0bb251a1455b178d8e8c3c10c978fef2726db8c22b7594e` |
| `CI-L1-002` | `control/layer1/swing_clearance_clonus.cpp` | Layer-1-Control | `1.0.0` | `df3aa962d1d0173417cd7641c12325cc0eacf6e09f4c0b66232815786e3c5e3e` |
| `CI-L2-001` | `wireless/layer2/ble_gatt_telemetry_svc.c` | Layer-2-Telemetry | `1.0.0` | `fbaee54e476aa7e99903ce9415bdead9bb84b8fdac1dfd1ea112e08e4d36604c` |
| `CI-DOC-001` | `docs/SRS_System_Software_Reqs.md` | Lifecycle-Docs | `1.0.0` | `b08f6dbfede298a39cd55486a362e93e325e21ecd8e8c602d956d2bcaf475f8e` |
| `CI-DOC-002` | `docs/SDS_Software_Design_Spec.md` | Lifecycle-Docs | `1.0.0` | `2b915162a7a67cfe095951389fe18a98271802b4d08992460d70630ebc0d6c3b` |

## 4. Release Verification Checklist (IEC 62304 §5.8 & FCA/PCA)

- [x] All scheduled unit, integration, and system verification tests passed (`06_Bidirectional_Traceability_Matrix.csv`)
- [x] Known unresolved anomalies evaluated and justified (`05_Problem_Resolution_and_Unresolved_Anomalies.md`)
- [x] SOUP versions pinned & CVE-screened (`03_SOUP_Inventory_and_Risk_Eval.csv`, `09_SBOM_CycloneDX.json`)
- [x] Release checksums recorded and matched by `sw_cm_dossier_manifest.json`
- [ ] Formal wet/electronic QA & RA signatures completed prior to commercial distribution
