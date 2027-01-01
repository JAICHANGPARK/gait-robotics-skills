---
name: gait-robot-iec62304-sw-lifecycle-cm
description: >-
  Generates and audits medical device software configuration management (SCM)
  and lifecycle documentation packs aligned with IEC 62304 (Clauses 5, 6, 7, 8,
  and 9), IEEE 828-2012 (SCMP), ISO 13485:2016 (§4.2.4, §4.2.5, §7.3.9), Korea
  MFDS (식약처 의료기기 소프트웨어 형상관리계획서, 밸리데이션, 요구사항/설계명세서
  SRS/SDS, 양방향 추적성 매트릭스, SOUP 목록 및 위험성 평가서, STED/KGMP), US
  FDA June 2023 Final Guidance (Content of Premarket Submissions for Device
  Software Functions, Basic vs Enhanced Documentation Level, Declaration of
  Conformity vs full CMP, Unresolved Anomalies, FD&C Act Section 524B SBOM in
  CycloneDX 1.5), and EU MDR 2017/745 (Annex II, MDCG 2019-11 Rule 11).
  Use whenever the user asks about 소프트웨어 형상관리, SCMP, IEC 62304 문서,
  SOUP 관리, 추적성 매트릭스, 변경관리(CR/ECO), 문제해결보고서(PR/CAPA),
  미해결 이상사례, 재현 빌드, CycloneDX SBOM, or FDA Basic/Enhanced SW
  documentation.
  KO: IEC 62304, 소프트웨어 형상관리, SCM, SOUP, 추적성.
---

# Gait Robot IEC 62304 Software Lifecycle & Configuration Management

Automated medical device **Software Configuration Management (SCM)** and **Software Lifecycle Dossier** authoring and compliance auditing, completing the 26-skill full-stack suite in **Group E** alongside [gait-robot-validation-regulatory](../gait-robot-validation-regulatory/SKILL.md), [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md), [gait-robot-interactive-simulator](../gait-robot-interactive-simulator/SKILL.md), and [gait-robot-3d-engineering-builds](../gait-robot-3d-engineering-builds/SKILL.md).

## 1. When to Use This Skill vs. Skills #9 and #14

| Need | Skill #9 (`gait-robot-validation-regulatory`) | Skill #14 (`gait-robot-medical-certification`) | Skill #26 (`gait-robot-iec62304-sw-lifecycle-cm`) |
| :--- | :--- | :--- | :--- |
| Engineering V&V, HIL bench, fault injection, starter FMEA, 10MWT/MCID KPIs | **Primary** | Consumes outputs | Links test IDs in traceability matrix |
| Global device pathway (MFDS / FDA 510(k) `PHL` / EU MDR) & 16-gate robot design gap audit | High-level | **Primary** | Consumes device safety class & target markets |
| **IEC 62304 Clause 8 & 9 SCM dossier** (`SCMP`, CI/SHA-256 register, SOUP, CR/ECO, PR/CAPA, unresolved anomalies, bidirectional traceability, reproducible build, CycloneDX 1.5 SBOM) | Not covered | High-level gate check | **Primary** (`iec62304_sw_cm_generator.py` + `iec62304_cm_compliance_auditor.py`) |

## 2. Critical Rule: Clauses 8 & 9 Apply in FULL to ALL Safety Classes (A, B, and C)

Unlike software design decomposition and unit verification sub-clauses (which scale by Safety Class A / B / C), **IEC 62304 Clause 8 (Configuration Management) and Clause 9 (Problem Resolution) are mandatory in FULL for Class A, Class B, and Class C** medical device software:

| IEC 62304 Process / Clause | Class A | Class B | Class C | Core Deliverable |
| :--- | :---: | :---: | :---: | :--- |
| **Clause 5.1–5.2** (Plan & SRS) | Required | Required | Required | Software Dev Plan & SRS |
| **Clause 5.3** (Architecture & SOUP) | **5.3.1–5.3.6 N/A** (5.3.3/5.3.4 best practice for FDA/MFDS) | Required | Required (+ segregation §5.3.5) | Architecture Spec & SOUP Register |
| **Clause 5.4** (Detailed Design) | N/A | N/A | Required | SDS / Module Specs |
| **Clause 5.5** (Unit Implementation & Verification) | 5.5.1 only | 5.5.1–5.5.5 | 5.5.1–5.5.5 (full) | Code Review & Unit Tests |
| **Clause 5.6–5.8** (Integration, System Test, Release) | 5.8 partial (5.8.1–5.8.4) | Required | Required | V&V Protocol/Report & Release Record |
| **Clause 6** (Maintenance) | Required | Required | Required | Maintenance Plan & Patch Log |
| **Clause 7** (Software Risk Management) | **7.1–7.3 N/A** (SOUP/hazard hooks if escalated) | Required | Required | Hazard/Risk Control Traceability |
| **Clause 8** (**Configuration Management**: 8.1, 8.2, 8.3) | **FULL** | **FULL** | **FULL** | `SCMP`, CI Baseline + SHA-256, CR/ECO Log |
| **Clause 9** (**Problem Resolution**: 9.1–9.7) | **FULL** | **FULL** | **FULL** | PR/CAPA Log, §9.6 Trend Analysis, Anomaly List |

> [!IMPORTANT]
> Under the **US FDA June 2023 Final Guidance** (*Content of Premarket Submissions for Device Software Functions*), the legacy *Level of Concern (Minor/Moderate/Major)* was replaced by **Basic** vs. **Enhanced** Documentation Level. Because failure of a powered lower-limb exoskeleton prior to risk controls poses a probable risk of death or serious injury (fall, fracture, over-torque), clinical gait robots default to **Enhanced** Documentation Level (requiring complete Configuration Management & Maintenance Plans or Declaration of Conformity to ANSI/AAMI IEC 62304, plus Section 524B SBOM).

## 3. Gait Exoskeleton 3-Layer Software Partitioning (IEC 62304 §5.3.5 Segregation)

| Layer | Hardware / Runtime | Typical IEC 62304 Class | Isolation / Risk Control |
| :--- | :--- | :---: | :--- |
| **Layer-0 (Safety-Critical RT)** | STM32H7 / AURIX MCU (`C99`, FreeRTOS / bare-metal) | **Class C** | Independent hardware STO (`< 10 ms`), external watchdog (`< 2 ms`), hard torque/ROM HOCBF clamp |
| **Layer-1 (Supervisory / Gait / AI)** | Jetson Orin / Linux (`C++20`, ROS 2 Jazzy) | **Class B / C** | Bounded command envelopes + `CRC-16/CCITT` CAN-FD heartbeats checked by Layer-0 |
| **Layer-2 (Telemetry / Mobile / App)** | ESP32-S3 / nRF5340 (`Zephyr`) + Smartphone BLE | **Class A / B** | Strictly read/advisory; cannot override Layer-0 STO or exceed clinical torque/ROM limits |

## 4. Five-Step Software Configuration Management Workflow

1. **Determine Safety Class & Regulatory Documentation Level**
   - Classify each software layer (`A`/`B`/`C`) and confirm FDA Documentation Level (`basic` vs `enhanced`) plus target markets (`MFDS`, `FDA`, `EU_MDR`).
   - Read [references/02-mfds-fda2023-eumdr-submission-mapping.md](./references/02-mfds-fda2023-eumdr-submission-mapping.md).
2. **Generate the 10-File Regulatory SCM Dossier (+ Manifest)**
   - Run `scripts/iec62304_sw_cm_generator.py` with `--safety-class`, `--fda-level`, `--markets`, and optional `--repo-dir` to hash real repository files and capture live `git` commit/tag metadata.
3. **Populate Project-Specific Verification Evidence & SOUP Reviews**
   - Update `02_CI_Baseline_Register.csv`, `03_SOUP_Inventory_and_Risk_Eval.csv`, `05_Problem_Resolution_and_Unresolved_Anomalies.md`, and `06_Bidirectional_Traceability_Matrix.csv` with your real CI test IDs, CVE assessments, and released artifact SHA-256 checksums.
4. **Run the Deterministic 12-Gate Compliance Auditor**
   - Run `scripts/iec62304_cm_compliance_auditor.py --dossier-dir <dir>` to catch floating SOUP versions, broken traceability links, unverified tests, unmitigated `CRITICAL`/`HIGH` anomalies, tampered manifest hashes, and missing Class C segregation.
5. **Freeze Signed Release Tag & Archive DHF / STED / Annex II**
   - Re-run generator + auditor on a clean tagged Git commit before locking the Design History File (DHF) / STED technical dossier for MFDS, FDA, or EU Notified Body review.
   - Read [references/01-iec62304-clause8-9-ieee828-and-iso13485.md](./references/01-iec62304-clause8-9-ieee828-and-iso13485.md).

## 5. Reference Index (Progressive Disclosure)

- [references/01-iec62304-clause8-9-ieee828-and-iso13485.md](./references/01-iec62304-clause8-9-ieee828-and-iso13485.md) — IEC 62304:2006+AMD1:2015 Clauses 5–9, Safety Class A/B/C sub-clause matrix, IEEE 828-2012 SCMP structure & FCA/PCA audits, ISO 13485:2016 QMS hooks, and Git custodial control / reproducible builds.
- [references/02-mfds-fda2023-eumdr-submission-mapping.md](./references/02-mfds-fda2023-eumdr-submission-mapping.md) — Crosswalk mapping every generated dossier artifact to Korea MFDS (STED/KGMP), US FDA June 2023 Final Guidance (Basic vs Enhanced + Section 524B SBOM), and EU MDR 2017/745 (Annex II / MDCG 2019-11 Rule 11).

## 6. Executable Scripts (Pure Python 3 Stdlib)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/iec62304_sw_cm_generator.py](./scripts/iec62304_sw_cm_generator.py) | Generates 10-file IEC 62304 / IEEE 828 / MFDS / FDA 2023 / EU MDR SW CM dossier + CycloneDX 1.5 SBOM + SHA-256 manifest | `uv run python scripts/iec62304_sw_cm_generator.py --demo --safety-class C --fda-level auto --markets all --out-dir ./sw_cm_dossier` |
| [scripts/iec62304_cm_compliance_auditor.py](./scripts/iec62304_cm_compliance_auditor.py) | Audits generated dossier (and optional live `--repo-dir`) across 12 deterministic compliance gates (JSON + Markdown report) | `uv run python scripts/iec62304_cm_compliance_auditor.py --dossier-dir ./sw_cm_dossier --safety-class C --fda-level enhanced --md-out ./AUDIT_REPORT.md` |
| [scripts/test_iec62304_sw_cm_and_lifecycle.py](./scripts/test_iec62304_sw_cm_and_lifecycle.py) | Unit tests for Class A/B/C & FDA auto-derivation, 10-file dossier generation, CycloneDX 1.5 SBOM, 12-gate pass, fault injections, and live repo scan | `uv run python -m unittest -v scripts/test_iec62304_sw_cm_and_lifecycle.py` |

## 7. Mandatory Engineering & Regulatory Disclaimer

This skill and its scripts generate **engineering templates and automated pre-submission readiness checks** only. They do **not** constitute legal or regulatory advice, do **not** certify any software or medical device, and do **not** replace qualified Regulatory Affairs (RA) specialists, Quality Management System (ISO 13485 / KGMP) auditors, accredited test laboratories, or formal review by **Korea MFDS**, **US FDA**, or **EU Notified Bodies**.
