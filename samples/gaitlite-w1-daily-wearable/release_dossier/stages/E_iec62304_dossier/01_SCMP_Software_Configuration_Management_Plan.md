# Software Configuration Management Plan (SCMP / 소프트웨어 형상관리계획서)

- **Device / System:** GaitExo-12DOF Clinical Exoskeleton
- **Software Release Baseline:** `1.0.0`
- **IEC 62304 Safety Class:** `Class A` (**Clauses 8 & 9 apply in FULL**)
- **FDA 2023 Documentation Level:** `ENHANCED`
- **Target Markets:** MFDS, FDA, EU_MDR
- **Standards Alignment:** IEC 62304:2006+AMD1:2015 (§8.1–8.3, §9.1–9.7), IEEE Std 828-2012, ISO 13485:2016 (§4.2.4, §4.2.5, §7.3.9), Korea MFDS STED/KGMP, US FDA June 2023 Final Guidance, EU MDR 2017/745 Annex II / MDCG 2019-11
- **Generated (UTC):** `2026-12-27T04:16:15Z`

> **Disclaimer:** Engineering template only. Not legal/regulatory advice and does not replace licensed RA review, ISO 13485/KGMP audits, or MFDS/FDA/EU Notified Body approval.

## 1. Purpose, Scope & Architectural Segregation (IEC 62304 §5.3.5)

This SCMP governs configuration identification, change control, status accounting, custodial source-code control, SOUP management, reproducible builds, and configuration audits across the three-layer gait-robot software architecture:

- **Layer-0 (`Class A`, Safety-Critical RT MCU):** Hardware STO (`< 10 ms`), external watchdog (`< 2 ms`), HOCBF torque/ROM clamp, `CRC-16/CCITT` validation, thermal cutoff (`<= 41 C` contact limit). Deterministic zero-heap `C99`.
- **Layer-1 (`Class A`, Supervisory / Gait / Control):** Clinical Master FSM, swing-clearance foot-drag protection, clonus suppression notch, bounded MPC/RL commands checked by Layer-0.
- **Layer-2 (`Class A`, Wireless Telemetry / BLE / Mobile App):** Strictly read-only / advisory telemetry segregated from Layer-0 safety actuation; cannot override STO or exceed clinician-locked envelopes.

## 2. CM Management, Roles & Change Control Board (CCB)

| Role | Responsibility | Approval Authority |
| :--- | :--- | :--- |
| **Configuration Manager (CM Lead)** | Maintains CI baseline register, SHA-256 manifests, Git tags & backups | Release Baseline Tagging |
| **Software Architect / Lead** | Technical impact analysis, Layer-0/1/2 segregation enforcement | Technical PR & SDS Sign-off |
| **Risk / Safety Engineer (ISO 14971)** | Evaluates hazard impact of CRs, PRs, and SOUP anomalies | Safety Impact Gate |
| **QA / Regulatory Affairs (Independent)** | Verifies Clause 8/9 compliance, runs FCA/PCA, signs release record | Final Release Gate |

## 3. Configuration Identification (IEC 62304 §8.1 / IEEE 828 §6.2)

- **Unique ID Convention:** `CI-L0-###` (Layer-0), `CI-L1-###` (Layer-1), `CI-L2-###` (Layer-2), `CI-DOC-###` (Docs), `CI-REPO-###` (Live scanned repo items), `SOUP-###` (Third-party software).
- **Versioning:** Semantic Versioning (`MAJOR.MINOR.PATCH`) paired with signed Git annotated release tags (e.g., `v1.0.0`).
- **Cryptographic Integrity:** Every baseline CI and release artifact carries a 64-character lowercase hexadecimal `SHA-256` digest in `02_CI_Baseline_Register.csv` and `sw_cm_dossier_manifest.json`.
- **SOUP Pinning Policy:** Floating version ranges (`latest`, `*`, `>=`, `^`, `~`) are **prohibited**. Exact pinned versions are maintained in `03_SOUP_Inventory_and_Risk_Eval.csv` and exported in `09_SBOM_CycloneDX.json`.

## 4. Custodial Control of Source Code & Git Branching (FDA 2023 CMP)

- **Primary VCS:** Protected Git repository (`git_head=BASELINE_TEMPLATE`, `git_tag=v1.0.0`, `git_dirty=False`).
- **Branch Model:** `main` (protected release trunk) → `release/X.Y` (freeze branch) → `feat/<CR-ID>-slug` / `fix/<PR-ID>-slug`.
- **Access & Backup Controls:** Least-privilege RBAC, mandatory MFA, protected tags, no force-push on `main`/`release/*`, daily encrypted off-site backups retained per ISO 13485 §4.2.5 (`device lifetime + 5 years`, minimum 10 years).

## 5. Change Control Procedure (IEC 62304 §8.2 / ISO 13485 §7.3.9)

1. Log Change Request (`CR-YYYY-###`) in `04_Change_Control_Request_and_Log.md`.
2. Perform technical, cybersecurity, and ISO 14971 safety/risk impact assessment.
3. Obtain formal **CCB approval** before merging into `main` or `release/*`.
4. Implement linked commits/PRs referencing `CR-ID` (and `PR-ID` if defect-driven).
5. Execute unit, integration, system, and regression tests; update `06_Bidirectional_Traceability_Matrix.csv`.
6. Independent QA verifies closure and updates release notes.

## 6. Configuration Status Accounting (IEC 62304 §8.3)

Every release baseline publishes:
- Complete CI list with versions & SHA-256 digests (`02_CI_Baseline_Register.csv`).
- Approved `CR` and closed/deferred `PR` status (`04_Change_Control...`, `05_Problem_Resolution...`).
- Exact build environment, compiler flags, and artifact digests (`07_Build_Reproducibility_and_Release_Record.md`).

## 7. Configuration Audits: FCA & PCA (IEEE 828)

- **Functional Configuration Audit (FCA):** Confirms 100% of linked SRS/SDS items passed verification (`06_Bidirectional_Traceability_Matrix.csv`) with zero orphan requirements and zero unmitigated `CRITICAL`/`HIGH` anomalies.
- **Physical Configuration Audit (PCA):** Confirms release binaries and documentation digests match the tagged source code and `sw_cm_dossier_manifest.json` exactly.

## 8. Build Reproducibility & Release Record

Deterministic build procedures, pinned compiler/toolchain versions, and binary checksum verification are documented in `07_Build_Reproducibility_and_Release_Record.md`.
