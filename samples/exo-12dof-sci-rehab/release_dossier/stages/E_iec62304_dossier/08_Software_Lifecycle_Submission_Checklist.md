# Unified Software Lifecycle Submission Checklist — GaitExo-12DOF Clinical Exoskeleton (`1.0.0`)

- **Safety Class:** `Class C` | **FDA 2023 Level:** `ENHANCED` | **Markets:** `MFDS, FDA, EU_MDR`

## 1. Cross-Jurisdiction Artifact Matrix

| Deliverable File | IEC 62304 | IEEE 828 | Korea MFDS (STED/KGMP) | US FDA June 2023 | EU MDR 2017/745 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01_SCMP_Software_Configuration_Management_Plan.md` | §8.1–8.3, §5.3.5 | SCMP Core | 형상관리계획서 (SCMP) | CMP / Maintenance Plan (Enhanced) | Annex II §4 (GSPR 17.2) |
| `02_CI_Baseline_Register.csv` | §8.1.1, §8.1.3 | CI Baseline | 형상항목 식별 대장 | Config Identification & Custodial | Annex II §2 / §6 |
| `03_SOUP_Inventory_and_Risk_Eval.csv` & `.md` | §5.3.3, §7.1.3, §8.1.2 | Third-Party CM | SOUP 목록 및 위험성 평가서 | SOUP / Sec. 524B Input | Annex II §4 (GSPR 17.2/17.4) |
| `04_Change_Control_Request_and_Log.md` | §8.2, ISO 13485 §7.3.9 | CCB Control | 변경관리 이력 (CR/ECO) | Revision History / Change Accounting | Annex II §6 |
| `05_Problem_Resolution_and_Unresolved_Anomalies.md` | §9.1–9.7 | Problem Mgmt | PR/CAPA·경향분석·미해결 결함 | Unresolved Anomalies w/ Rationale | Annex II §6 + PMS Art. 83 |
| `06_Bidirectional_Traceability_Matrix.csv` | §5.2–5.7, §8.2.4 | Traceability | 양방향 추적성 매트릭스 | SRS↔SDS↔Test Traceability | Annex II §6 V&V |
| `07_Build_Reproducibility_and_Release_Record.md` | §5.8, §8.3 | PCA / Release | 빌드 재현성·릴리즈 기록서 | Build Environment Reproducibility | Annex II §2 / UDI-DI |
| `09_SBOM_CycloneDX.json` | §8.1.2 (IEC 81001-5-1) | Baseline BOM | 사이버보안 / SBOM | FD&C Act Section 524B SBOM | GSPR 17.4 Cybersecurity |

## 2. IEC 62304 Clause Applicability Check

| Clause | Applicability for This Device |
| :--- | :--- |
| `5.1_planning` | FULL |
| `5.2_requirements` | FULL |
| `5.3_architecture` | FULL (incl. 5.3.5 segregation) |
| `5.4_detailed_design` | FULL |
| `5.5_unit_verification` | FULL (5.5.1-5.5.5) |
| `5.6_integration_test` | FULL |
| `5.7_system_test` | FULL |
| `5.8_release` | FULL (5.8.1-5.8.8) |
| `6_maintenance` | FULL |
| `7_risk_management` | FULL (7.1-7.4) |
| `8_configuration_management` | FULL (8.1, 8.2, 8.3) |
| `9_problem_resolution` | FULL (9.1-9.7) |

## 3. Disclaimer

This checklist prepares engineering documentation only. Confirm exact current agency templates and test requirements with licensed RA specialists before submission.
