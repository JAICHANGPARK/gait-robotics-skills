# IEC 62304 Clauses 5–9, IEEE 828-2012 SCMP & ISO 13485:2016 Reference

This reference details the engineering controls required to satisfy **IEC 62304:2006+AMD1:2015** (*Medical device software — Software life cycle processes*), **IEEE Std 828-2012** (*Configuration Management in Systems and Software Engineering*), and **ISO 13485:2016** (*Quality Management Systems*).

---

## 1. Safety Class A / B / C Sub-Clause Applicability Matrix

Software Safety Classification (§4.3) is determined by the **worst-case hazardous situation** the software could contribute to **without taking credit for internal software controls** (external hardware controls may reduce contribution under AMD1:2015):
- **Class A**: No injury or damage to health is possible.
- **Class B**: Non-serious injury is possible.
- **Class C**: Death or serious injury is possible.

| Clause | Title | Class A | Class B | Class C |
| :--- | :--- | :---: | :---: | :---: |
| **5.1** | Software Development Planning | Yes | Yes | Yes |
| **5.2** | Software Requirements Analysis | Yes | Yes | Yes |
| **5.3** | Software Architectural Design | No* | Yes | Yes (incl. §5.3.5 segregation) |
| **5.4** | Software Detailed Design | No | No | Yes |
| **5.5** | Software Unit Implementation & Verification | §5.5.1 only | §5.5.1–5.5.5 | §5.5.1–5.5.5 (strict) |
| **5.6** | Software Integration & Integration Testing | No | Yes | Yes |
| **5.7** | Software System Testing | No | Yes | Yes |
| **5.8** | Software Release | Partial (§5.8.1–5.8.4) | Yes | Yes |
| **6.1–6.3** | Software Maintenance Process | Yes | Yes | Yes |
| **7.1–7.4** | Software Risk Management Process | No* | Yes | Yes |
| **8.1** | **Configuration Identification (incl. SOUP)** | **Yes (FULL)** | **Yes (FULL)** | **Yes (FULL)** |
| **8.2** | **Change Control** | **Yes (FULL)** | **Yes (FULL)** | **Yes (FULL)** |
| **8.3** | **Configuration Status Accounting** | **Yes (FULL)** | **Yes (FULL)** | **Yes (FULL)** |
| **9.1–9.7** | **Software Problem Resolution Process** | **Yes (FULL)** | **Yes (FULL)** | **Yes (FULL)** |

\* *Note:* Even for Class A software, **US FDA (June 2023)**, **Korea MFDS**, and **IEC 81001-5-1** cybersecurity rules typically expect SOUP inventory/SBOM documentation and basic hazard linkage.

---

## 2. Deep Dive: Clause 8 (Software Configuration Management)

### §8.1 Configuration Identification
- **§8.1.1 Establish means to identify configuration items**: Every controllable artifact must carry a unique `CI-ID`, version identifier, owner, safety class, and cryptographic checksum (`SHA-256`). Include source code, headers, linker scripts, build/test scripts, compiler/toolchain versions, CI pipeline definitions, hardware-interface specs, and lifecycle documents (SRS/SDS/Test Protocols/Risk File).
- **§8.1.2 Identify SOUP (Software of Unknown Provenance)**: Record exact **title**, **manufacturer/vendor**, and **unique version designator** (NO floating ranges such as `latest`, `*`, `>=1.0`, `^2.1`).
- **§8.1.3 Identify system configuration documentation**: Define the exact set of documents and binaries constituting a formal **baseline** (e.g., `REL-1.0.0-RC1`).

### §8.2 Change Control
- **§8.2.1 Approve change requests**: No baseline CI may change without a formally logged Change Request (`CR`/`ECO`) reviewed by a **Change Control Board (CCB)** representing SW Engineering, Safety/Risk (ISO 14971), QA/RA, and Manufacturing/Clinical Ops.
- **§8.2.2 Implement changes**: Record exact branch/PR/commit hashes linked to the approved `CR-ID`.
- **§8.2.3 Verify changes**: Execute targeted **unit, integration, system, and regression tests** (and update affected traceability links and risk controls) before approving release.
- **§8.2.4 Provide means for traceability**: Every approved `CR` must trace to linked `PR` (if defect-driven), modified `CI-ID`s, updated `SRS`/`SDS` items, and regression `Test-ID`s.

### §8.3 Configuration Status Accounting
Maintain auditable records answering at any point in time:
1. What is the exact baseline of deployed unit serial numbers / firmware releases?
2. Which `CR`s and `PR`s are incorporated into (or deferred from) release `X.Y.Z`?
3. What exact SHA-256 digest identifies each binary, script, and document in release `X.Y.Z`?

---

## 3. Deep Dive: Clause 9 (Software Problem Resolution)

| Sub-Clause | Requirement | Practical Artifact |
| :--- | :--- | :--- |
| **9.1** | Prepare Problem Reports (`PR`) documenting type, severity/criticality, affected version, and reproduction steps | `05_Problem_Resolution_and_Unresolved_Anomalies.md` |
| **9.2** | Investigate the problem and identify root cause + evaluate safety/ISO 14971 impact (create `CR` if fix required) | Root Cause & Risk Assessment table in PR |
| **9.3** | Advise relevant internal/external parties (QA, RA, clinical sites, users if field safety affected) | Escalation / Advisory log |
| **9.4** | Use Clause 8 Change Control process (`CR`/`ECO`) to implement and track resolution | Cross-reference `PR-ID ↔ CR-ID` |
| **9.5** | Maintain complete records of PRs, resolutions, and risk file updates | Archived DHF / CAPA record |
| **9.6** | **Analyze problems for trends** (recurring defects, modules with elevated defect density, SOUP failure patterns) | Quarterly §9.6 Trend Analysis summary |
| **9.7** | **Verify problem resolution** (confirm fix eliminated defect, introduced zero regressions, and updated documentation) | Regression `Test-ID` & closure sign-off |

---

## 4. IEEE Std 828-2012 SCMP Structure & Audits

Our generated `01_SCMP_Software_Configuration_Management_Plan.md` follows the canonical **IEEE 828-2012** outline:
1. **Introduction & Scope** (applicable products, safety classes, standards).
2. **CM Management** (organization, CCB charter, roles & authorities, independence of QA verifier).
3. **Configuration Identification** (CI taxonomy, naming/Semantic Versioning, baselines, SHA-256 digests, SOUP pinning).
4. **Configuration Control** (Git branching model, PR review gates, CR workflow, emergency hotfix policy).
5. **Configuration Status Accounting** (baseline manifests, release notes, history retention).
6. **Configuration Audits & Reviews**:
   - **FCA (Functional Configuration Audit)**: Verifies all SRS/SDS requirements passed V&V testing with zero orphan requirements and justified unresolved anomalies.
   - **PCA (Physical Configuration Audit)**: Verifies the built binary/release package matches the exact tagged source code, toolchain, and SHA-256 manifest ("as-built" matches "as-documented").
7. **Interface, Subcontractor & SOUP Control** (external libraries, vendor SDKs, third-party firmware, CycloneDX SBOM).

---

## 5. ISO 13485:2016 QMS Hooks

- **§4.2.4 Control of Documents**: Versioned approval, review, change history, and prevention of obsolete document use (enforced by SCMP headers + Git tags).
- **§4.2.5 Control of Records**: Legible, tamper-evident, retrievable retention of build logs, test reports, CR/PR records, and manifests (SHA-256 digest verification in `sw_cm_dossier_manifest.json`).
- **§7.3.9 Control of Design and Development Changes**: Mandatory risk/safety impact evaluation and verification/validation prior to implementing design changes.
- **§7.5.6 Validation of Processes / Tool Qualification**: Documented validation of automated build/CI/test tools where output is relied upon as regulatory evidence (ISO/TR 80002-2).

---

## 6. Recommended Git Custodial Control & Reproducible Build Practices

- Protect `main` and `release/*` branches (no force-push, signed commits/tags, minimum 1 independent reviewer + QA/Safety reviewer for Class C paths).
- Tag every formal submission/release build with an annotated signed tag (e.g., `v1.44.0-rc1`) and archive `git rev-parse HEAD` + `git status --porcelain` (must be empty/clean!).
- Lock compiler versions, flags (`-std=c99 -Wall -Wextra -Werror`, `-std=c++20`), SDK versions, and container image digests so any audit build reproduces identical binaries (or verified deterministic hashes).
- Never store mutable binaries outside the release manifest; link every binary checksum in `07_Build_Reproducibility_and_Release_Record.md`.
