# Build Reproducibility & Release Record — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

Compliant with **IEC 62304 §5.8 (Software Release)**, **§8.3 (Configuration Status Accounting)**, and **US FDA June 2023 Build Environment Reproducibility**.

## 1. Release Identification & VCS State

- **Release Version / Baseline ID:** `1.0.0`
- **IEC 62304 Safety Class:** `Class C`
- **FDA Documentation Level:** `ENHANCED`
- **Git Commit (`HEAD`):** `BASELINE_TEMPLATE`
- **Git Tag:** `v1.0.0`
- **Git Branch:** `main`
- **Working Tree Dirty?:** `False` *(must be `False` for formal release freeze)*
- **Record Generated (UTC):** `2026-12-27T04:16:03Z`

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
| `CI-L0-001` | `firmware/layer0/sto_safety_interlock.c` | Layer-0-RT | `1.0.0` | `78012a352b12157f043e9a734510dd02f21b85f2952b55cf7421635f74d5cd47` |
| `CI-L0-002` | `firmware/layer0/watchdog_supervisor.c` | Layer-0-RT | `1.0.0` | `81681cf8c5d10c8538d98400fc5e97b6f321fc1e0cb0f9aba983b5b74df155ce` |
| `CI-L0-003` | `firmware/layer0/hocbf_torque_clamp.c` | Layer-0-RT | `1.0.0` | `05b84782571c6e901ad768fe6c0bdb659126ccfdaf64bea3f1057a0d55b4ad9a` |
| `CI-L0-004` | `firmware/layer0/canfd_crc16_codec.c` | Layer-0-RT | `1.0.0` | `3ff05b04fb82ab2fe37f50e6c8806128a64be8ce0c48b164a695f1c8dffdf4e9` |
| `CI-L0-005` | `firmware/layer0/thermal_cutoff_guard.c` | Layer-0-RT | `1.0.0` | `5bbead8f3ef6c801b2493efbb4c68ce691de8ef40e0fba12d96f36bd0253e2e9` |
| `CI-L1-001` | `control/layer1/clinical_master_fsm.cpp` | Layer-1-Control | `1.0.0` | `e9aec4e32bfd676ad2bf46268e886113f89a701f0189cbb570148f0f3aeb5990` |
| `CI-L1-002` | `control/layer1/swing_clearance_clonus.cpp` | Layer-1-Control | `1.0.0` | `8d24e60ad7b198bf8e9d9dc18deba1d5f5f83dc24f94e48aee252ec965be805e` |
| `CI-L2-001` | `wireless/layer2/ble_gatt_telemetry_svc.c` | Layer-2-Telemetry | `1.0.0` | `fbaee54e476aa7e99903ce9415bdead9bb84b8fdac1dfd1ea112e08e4d36604c` |
| `CI-DOC-001` | `docs/SRS_System_Software_Reqs.md` | Lifecycle-Docs | `1.0.0` | `e4ec444d840580a96d6f4b1dd797fc7fad8fb645fbf28587f0d9415d8f896a6a` |
| `CI-DOC-002` | `docs/SDS_Software_Design_Spec.md` | Lifecycle-Docs | `1.0.0` | `55f3ffeb9bc2029fec864d3926bd58ec26ac541e98acc19d486cd97979d662db` |

## 4. Release Verification Checklist (IEC 62304 §5.8 & FCA/PCA)

- [x] All scheduled unit, integration, and system verification tests passed (`06_Bidirectional_Traceability_Matrix.csv`)
- [x] Known unresolved anomalies evaluated and justified (`05_Problem_Resolution_and_Unresolved_Anomalies.md`)
- [x] SOUP versions pinned & CVE-screened (`03_SOUP_Inventory_and_Risk_Eval.csv`, `09_SBOM_CycloneDX.json`)
- [x] Release checksums recorded and matched by `sw_cm_dossier_manifest.json`
- [ ] Formal wet/electronic QA & RA signatures completed prior to commercial distribution
