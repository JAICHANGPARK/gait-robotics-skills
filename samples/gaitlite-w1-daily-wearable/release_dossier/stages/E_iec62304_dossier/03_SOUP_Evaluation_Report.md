# SOUP Inventory & Risk Evaluation Report — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

Compliant with **IEC 62304 §5.3.3, §5.3.4, §7.1.2, §7.1.3, §8.1.2**, **Korea MFDS SOUP 평가서**, and **US FDA Section 524B**.

## 1. Evaluation Summary

- **Total Pinned SOUP Components:** 5
- **Floating Version Specifiers Permitted:** `0` (strictly exact versions only)
- **Known Anomalies & CVE Screening:** Reviewed against vendor advisories and NVD prior to baseline freeze
- **SBOM Mirror:** Exported verbatim in `09_SBOM_CycloneDX.json` (CycloneDX 1.5)

## 2. SOUP Register

| SOUP ID | Title | Vendor | Exact Version | License | Layer | CVE / Anomaly Status | Risk Control | Disposition |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SOUP-001` | FreeRTOS-Kernel | Amazon Web Services | `11.1.0` | MIT | Layer-0-RT | CLEAR (0 open Critical/High) | RC-WDG-001 (external HW watchdog + static pools) | **APPROVED** |
| `SOUP-002` | CMSIS-Core | ARM Limited | `6.1.0` | Apache-2.0 | Layer-0-RT | CLEAR (header-only register layer) | RC-STO-001 (HW STO relay independent of MCU) | **APPROVED** |
| `SOUP-003` | ROS 2 Jazzy Jalisco | Open Robotics | `2024.05.23` | Apache-2.0 | Layer-1-Control | MITIGATED (loopback/VLAN isolated DDS) | RC-SEG-001 (Layer-0 HOCBF & CRC-16 timeout) | **APPROVED** |
| `SOUP-004` | Eigen | Eigen Developers | `3.4.0` | MPL-2.0 | Layer-1-Control | CLEAR (0 open Critical/High) | RC-HOCBF-001 (fixed-size matrices + torque clamp) | **APPROVED** |
| `SOUP-005` | Zephyr RTOS | Linux Foundation | `3.7.0` | Apache-2.0 | Layer-2-Telemetry | MONITORED (non-safety isolated wireless stack) | RC-BLE-001 (read-only telemetry; cannot override STO) | **APPROVED** |

## 3. Ongoing Maintenance Monitoring (IEC 62304 §6.1 / §8.1.2)

Security advisories and vendor errata for all listed SOUP items are screened monthly and prior to every release candidate. Any newly discovered `CRITICAL`/`HIGH` vulnerability opens a Problem Report (`PR`) under Clause 9 and triggers ISO 14971 re-evaluation.

> **Disclaimer:** Pre-submission template. Verify live CVE databases (NVD/OSV/vendor bulletins) at actual design freeze.
