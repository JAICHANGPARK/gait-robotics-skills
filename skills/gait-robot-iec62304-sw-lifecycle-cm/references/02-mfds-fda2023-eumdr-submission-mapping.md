# Cross-Jurisdiction Submission Mapping: Korea MFDS, US FDA (2023) & EU MDR 2017/745

This reference maps the **10-file Software Configuration Management & Lifecycle Dossier** produced by `iec62304_sw_cm_generator.py` directly to submission requirements in **Korea MFDS (식약처)**, **US FDA (June 2023 Final Guidance)**, and **EU MDR 2017/745 (Annex II / MDCG 2019-11)**.

---

## 1. US FDA June 2023 Final Guidance (*Content of Premarket Submissions for Device Software Functions*)

In June 2023, the FDA replaced the legacy 2005 *Level of Concern* (`Minor` / `Moderate` / `Major`) framework with a **two-tier Documentation Level**:

| Criterion | **Basic Documentation Level** | **Enhanced Documentation Level** |
| :--- | :--- | :--- |
| **Trigger Rule** | Device software failure or latent flaw does **not** present a probable risk of death or serious injury **prior to implementation of risk control measures** | Failure/flaw **presents a probable risk of death or serious injury** prior to risk controls (OR part of a Class III device / combination product / blood establishment) |
| **Typical Gait Exoskeleton Assignment** | Isolated non-safety mobile UI / wellness analytics (no therapy claims, hard-isolated from motor drive) | **Default for powered clinical exoskeletons & SCI/stroke gait robots** (`21 CFR 890.3480`, Product Code `PHL`) |
| **Configuration Management Evidence** | Summary of CM & maintenance activities (or Declaration of Conformity to ANSI/AAMI IEC 62304) | **Complete Configuration Management & Maintenance Plans** (Identification, Change Accounting, Custodial Control of Source Code, Build Environment Reproducibility, Problem Resolution) **OR** DoC to ANSI/AAMI IEC 62304 |
| **Software Design Specification (SDS)** | Not required in Basic premarket packet (still maintained in DHF) | **Required** |
| **Unit / Integration Verification Summary** | System-level verification summary | **Unit, Integration, and System-level** V&V summaries + regression linkage |
| **Unresolved Anomalies** | List with brief impact assessment | Complete **Unresolved Anomalies List** with **problem description, safety/effectiveness impact, and rationale/risk-control justification** for release |
| **Cybersecurity & SBOM** | **FD&C Act Section 524B** applies to *cyber devices* regardless of Basic/Enhanced | Full **CycloneDX / SPDX SBOM**, threat model, vulnerability/CVE triage, update patching plan |

> [!TIP]
> Even when claiming **Declaration of Conformity (DoC)** to **ANSI/AAMI IEC 62304**, FDA reviewers frequently request the underlying `SCMP`, `SOUP` evaluation, `Revision History`, `Unresolved Anomalies`, and `Traceability Matrix` during interactive review. Maintaining the full 10-file dossier prevents costly `AI` (Additional Information) holds.

---

## 2. Korea MFDS (식품의약품안전처) Requirements (STED & KGMP)

Korea MFDS aligns medical device software review with **IEC 62304**, **ISO 13485 (KGMP)**, and **ISO 14971**, typically submitted within **STED (Summary Technical Documentation)** 기술문서:

| MFDS Submission Document (국문 / 영문) | Mapped Dossier File |
| :--- | :--- |
| 소프트웨어 형상관리계획서 (SCMP) | `01_SCMP_Software_Configuration_Management_Plan.md` |
| 형상항목(CI) 식별 목록 및 베이스라인 해시 대장 | `02_CI_Baseline_Register.csv` |
| **SOUP 목록 및 이상사례·위험성 평가서** (제조사·정확한 버전·보안취약점 포함) | `03_SOUP_Inventory_and_Risk_Eval.csv` + `03_SOUP_Evaluation_Report.md` |
| 변경관리 요청서/이력 (CR/ECO, 영향평가·CCB 승인) | `04_Change_Control_Request_and_Log.md` |
| 문제해결보고서(PR/CAPA), 경향분석(§9.6) 및 미해결 결함 목록 | `05_Problem_Resolution_and_Unresolved_Anomalies.md` |
| **양방향 추적성 매트릭스** (위해요인 ↔ URS ↔ SRS ↔ SDS ↔ 구현 CI ↔ 검증 시험) | `06_Bidirectional_Traceability_Matrix.csv` |
| 빌드 재현성·릴리즈 기록서 (컴파일러 버전/옵션·체크섬) | `07_Build_Reproducibility_and_Release_Record.md` |
| 사이버보안 / 소프트웨어 자재명세서 (SBOM) | `09_SBOM_CycloneDX.json` |
| 통합 인허가 제출 체크리스트 (STED/FDA/EU MDR) | `08_Software_Lifecycle_Submission_Checklist.md` |

Note: Full MFDS **STED** software validation submissions also include dedicated **SRS** (*요구사항명세서*), **SDS** (*설계명세서*), **V&V 계획/보고서** (*밸리데이션 계획서·보고서*), and **Risk Management Report** (*위험관리보고서* from Skill #9 / #14).

---

## 3. EU MDR 2017/745 (Annex II & MDCG 2019-11)

- **Classification (`MDCG 2019-11` & Annex VIII Rule 11 / Rule 9)**: Software driving or influencing a Class IIa/IIb therapeutic exoskeleton inherits the higher classification (**Class IIb** typical for high-torque SCI devices under strictest-rule-wins).
- **Annex II Technical Documentation Mapping**:
  - **§2 Information supplied by the manufacturer**: Software version/UDI-DI release traceability (`07_Build_Reproducibility_and_Release_Record.md`).
  - **§4 General Safety and Performance Requirements (GSPR 17.1–17.4)**: Repeatability, reliability, software lifecycle (EN 62304), cybersecurity, and mobile/platform constraints (`01_SCMP`, `03_SOUP`, `09_SBOM_CycloneDX.json`).
  - **§6 Product Verification and Validation**: Traceability (`06_Bidirectional_Traceability_Matrix.csv`), anomaly resolution (`05_Problem_Resolution`), and release/build evidence (`07_Build_Reproducibility`).
- **Post-Market Linkage (MDR Art. 83–86)**: Clause 6 (Maintenance) and Clause 9 (Problem Resolution & §9.6 Trend Analysis) feed directly into PMS, Trend Reporting, and PSUR cycles.

---

## 4. Gait Exoskeleton 3-Layer Software Segregation Mapping

Under **IEC 62304 §5.3.5**, when software items of differing safety classes coexist, the manufacturer must demonstrate **effective segregation** so a fault in lower-class software cannot cause a hazardous failure in higher-class software:

- **Layer-0 (`Class C`, STM32H7/AURIX RT MCU)**: Owns hardware STO relay (`< 10 ms`), external watchdog (`< 2 ms`), motor phase over-current/thermal cutoff (`≤ 41°C` skin contact limit), and hard torque/ROM **HOCBF** bounds. Written in deterministic zero-heap `C99`.
- **Layer-1 (`Class B/C`, Jetson Orin / ROS 2 Jazzy)**: Runs gait phase estimation, trajectory generation, vision/perception, and clamped RL/MPC policies. Transmits framed commands protected by `CRC-16/CCITT` + sequence counters + heartbeat timeout; Layer-0 rejects stale or out-of-envelope commands.
- **Layer-2 (`Class A/B`, ESP32-S3/nRF5340 BLE + Smartphone App)**: Strictly telemetry, session configuration within clinician-locked bounds, and OTA staging (signed images verified before flash). Cannot disable STO, clear fault latches remotely during active walking, or bypass Layer-0 limits.

---

## 5. Mandatory Regulatory Disclaimer

This mapping is for **engineering preparation and dossier structuring only**. Exact regulatory requirements evolve; verify current MFDS notices (*식약처 고시/가이드라인*), FDA final guidances, and EU MDCG documents with a licensed Regulatory Affairs (RA) professional prior to formal submission.
