# Problem Resolution (PR/CAPA), §9.6 Trend Analysis & Unresolved Anomalies — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

Compliant with **IEC 62304 §9.1–9.7**, **Korea MFDS 미해결 결함 평가**, and **US FDA June 2023 Final Guidance (Unresolved Anomalies)**.

## 1. Clause 9.1–9.7 Workflow Policy

1. **Report (§9.1):** Log every defect, test failure, field incident, or SOUP vulnerability with severity (`CRITICAL` / `HIGH` / `MEDIUM` / `LOW`), affected baseline, and reproduction steps.
2. **Investigate & Assess Risk (§9.2):** Determine root cause and assess contribution to hazardous situations per ISO 14971.
3. **Advise Affected Parties (§9.3):** Notify QA, RA, and clinical/field stakeholders if safety or labeling is affected.
4. **Resolve via Change Control (§9.4):** Link every code/doc fix to an approved `CR-ID` under Clause 8.
5. **Maintain Records (§9.5):** Retain PR history, root cause, and updated risk controls in the DHF.
6. **Trend Analysis (§9.6):** Review defect counts by severity, layer, and SOUP vendor quarterly to detect systemic issues.
7. **Verify Resolution (§9.7):** Execute regression test (`Test-ID`) proving defect removal without regressions before closing.

## 2. Resolved Problem Report History

| PR ID | Reported | Layer / CI | Severity | Root Cause Summary | Linked CR | Advisory (§9.3) | Regression Test (§9.7) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-2026-001` | `2026-12-28` | `Layer-2 / CI-L2-001` | `MEDIUM` | BLE characteristic allowed advisory reset while stance latch active | `CR-2026-003` | Internal QA/SW notified | `TST-SYS-BLE-ISO-001` (`PASS`) | `CLOSED` |

## 3. Unresolved Anomalies List (Release Baseline `1.0.0`)

| Anomaly ID | Status | Severity | Affected Layer / CI | Problem Description | Safety / Effectiveness Impact | Risk-Based Justification / Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ANOM-2026-001` | `OPEN` | `LOW` | `Layer-2 / CI-L2-001` | Telemetry graph timestamp jitters by `±4 ms` during rapid phone app reconnect | `NONE` (display-only; zero control-loop impact) | `MITIGATED`: Layer-0 RT loop isolated; clinician-visible display lag does not affect torque/STO safety. Scheduled for next minor UI release. |

## 4. Clause 9.6 Trend Analysis Summary

- **Review Period:** Baseline `1.0.0` (`2026-12-28`)
- **Total PRs Logged:** `1` (`0 CRITICAL`, `0 HIGH`, `1 MEDIUM`, `0 LOW`)
- **Open Safety-Relevant Anomalies (`CRITICAL`/`HIGH`):** `0`
- **Module Concentration:** No recurring defect cluster detected in Layer-0 RT safety modules (`0` defects).
- **Action:** Continue quarterly monitoring and post-market surveillance (PMS) linkage per EU MDR Art. 83 / KGMP.
