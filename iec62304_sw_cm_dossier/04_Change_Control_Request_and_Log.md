# Change Control Request (CR/ECO) & History Log — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

Compliant with **IEC 62304 §8.2 (Change Control)** and **ISO 13485:2016 §7.3.9 (Control of Design & Development Changes)**.

## 1. Active Release Change Log

| CR ID | Date (UTC) | Affected CI(s) | Summary | Linked PR | ISO 14971 Risk Impact | CCB Decision | Verification Test | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CR-2026-001` | `2026-12-28` | `CI-L0-001`, `CI-L0-003` | Initial baseline freeze for hardware STO `<10 ms` and HOCBF torque clamp | `N/A (Baseline)` | Controlled (residual acceptable) | `APPROVED` | `TST-HIL-STO-001`, `TST-SIL-HOCBF-001` | `CLOSED` |
| `CR-2026-002` | `2026-12-28` | `CI-L1-002` | Added clonus suppression RBJ notch & swing-clearance foot-drag guard | `N/A (Feature)` | Controlled (bounded torque envelope) | `APPROVED` | `TST-INT-CLONUS-001` | `CLOSED` |
| `CR-2026-003` | `2026-12-28` | `CI-L2-001` | Enforced read-only BLE telemetry segregation from Layer-0 STO | `PR-2026-001` | Risk reduced (segregation verified) | `APPROVED` | `TST-SYS-BLE-ISO-001` | `CLOSED` |

## 2. Standard Change Request Template (Blank Form)

- **CR / ECO ID:** `CR-YYYY-###`
- **Originator / Date:** `<Name / YYYY-MM-DD>`
- **Linked Problem Report (if any):** `PR-YYYY-###` or `N/A`
- **Affected CIs & Versions:** `<CI-ID(s), path(s), current → target version>`
- **Description & Technical Rationale:** `<What changes and why>`
- **ISO 14971 Safety & Risk Impact Assessment:** `[ ] None  [ ] Low  [ ] Major — Risk File updated`
- **Cybersecurity / SOUP Impact Assessment:** `[ ] None  [ ] SBOM updated`
- **Regression Verification Plan (Test IDs):** `<TST-...>`
- **CCB Sign-Off:**
  - SW Lead: `_______________` Date: `________`
  - Safety / Risk Lead: `_______________` Date: `________`
  - QA / RA (Independent): `_______________` Date: `________`
- **Post-Merge Verification & Closure:** `Commit SHA / Tag: ____________ | Result: PASS/FAIL`
