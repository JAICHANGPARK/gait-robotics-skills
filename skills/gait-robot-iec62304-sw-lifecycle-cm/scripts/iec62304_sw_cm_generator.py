#!/usr/bin/env python3
"""IEC 62304 Software Configuration Management & Lifecycle Dossier Generator.

Pure Python 3 standard-library tool that produces a 10-file regulatory-structured
software configuration management (SCM) and lifecycle dossier plus a SHA-256
integrity manifest aligned with:
  - IEC 62304:2006+AMD1:2015 (Clauses 5, 6, 7, 8, and 9)
  - IEEE Std 828-2012 (SCMP)
  - ISO 13485:2016 (§4.2.4, §4.2.5, §7.3.9)
  - Korea MFDS (STED / KGMP SW CM, Validation, Traceability, SOUP)
  - US FDA June 2023 Final Guidance (Basic vs Enhanced + Section 524B SBOM)
  - EU MDR 2017/745 (Annex II / MDCG 2019-11 Rule 11)

Disclaimer: Engineering template generator only; does not replace licensed RA
review, ISO 13485 / KGMP audits, accredited labs, or MFDS/FDA/Notified Body review.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import tempfile
import subprocess
import uuid
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "build",
    "dist",
    ".pytest_cache",
    ".mypy_cache",
}
SCAN_EXTS = {
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".py",
    ".ts",
    ".js",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".cmake",
    ".xml",
    ".ld",
    ".md",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_documentation_profile(
    safety_class: str,
    fda_level: str = "auto",
    markets: list[str] | None = None,
    serious_injury_risk: bool = True,
) -> dict[str, Any]:
    """Resolve exact IEC 62304, FDA 2023, MFDS & EU MDR deliverables."""
    sc = safety_class.strip().upper()
    if sc not in {"A", "B", "C"}:
        raise ValueError(f"Invalid safety_class '{safety_class}'. Must be A, B, or C.")

    fl = fda_level.strip().lower()
    if fl == "auto":
        resolved_fda = "enhanced" if (sc == "C" or serious_injury_risk) else "basic"
    elif fl in {"basic", "enhanced"}:
        resolved_fda = fl
    else:
        raise ValueError(f"Invalid fda_level '{fda_level}'. Must be auto, basic, or enhanced.")

    if not markets or any(m.strip().lower() == "all" for m in markets):
        resolved_markets = ["MFDS", "FDA", "EU_MDR"]
    else:
        resolved_markets = [m.strip().upper() for m in markets if m.strip()]
        allowed = {"MFDS", "FDA", "EU_MDR"}
        unknown = [m for m in resolved_markets if m not in allowed]
        if unknown:
            raise ValueError(f"Unknown market(s): {unknown}. Allowed: {sorted(allowed)} or 'all'.")

    # Clauses 8 and 9 ALWAYS apply in FULL to Class A, B, and C.
    clauses: dict[str, str] = {
        "5.1_planning": "FULL",
        "5.2_requirements": "FULL",
        "5.3_architecture": "N/A (SOUP recommended)" if sc == "A" else ("FULL" if sc == "B" else "FULL (incl. 5.3.5 segregation)"),
        "5.4_detailed_design": "FULL" if sc == "C" else "N/A",
        "5.5_unit_verification": "5.5.1 only" if sc == "A" else "FULL (5.5.1-5.5.5)",
        "5.6_integration_test": "N/A" if sc == "A" else "FULL",
        "5.7_system_test": "N/A" if sc == "A" else "FULL",
        "5.8_release": "Partial (5.8.1-5.8.4)" if sc == "A" else "FULL (5.8.1-5.8.8)",
        "6_maintenance": "FULL",
        "7_risk_management": "N/A (best practice for SOUP)" if sc == "A" else "FULL (7.1-7.4)",
        "8_configuration_management": "FULL (8.1, 8.2, 8.3)",
        "9_problem_resolution": "FULL (9.1-9.7)",
    }

    fda_docs = [
        "Documentation Level Evaluation",
        "Software Description",
        "Risk Management File (ISO 14971)",
        "Software Requirements Specification (SRS)",
        "System and Software Architecture Design Chart",
        "Software Lifecycle Process Description (CM & Maintenance Summary or IEC 62304 DoC)",
        "Software Testing Summary (System-level)",
        "Unresolved Anomalies List",
        "Section 524B Cybersecurity & SBOM (CycloneDX/SPDX)",
    ]
    if resolved_fda == "enhanced":
        fda_docs.extend([
            "Software Design Specification (SDS)",
            "Complete Configuration Management Plan (CMP) & Maintenance Plan (or IEC 62304 DoC)",
            "Unit & Integration Verification Summaries + Regression Linkage",
            "Detailed Unresolved Anomalies with Risk-Based Justification",
            "Source Code Custodial Control & Reproducible Build Environment Spec",
        ])

    return {
        "safety_class": sc,
        "fda_level": resolved_fda,
        "markets": resolved_markets,
        "serious_injury_risk": serious_injury_risk,
        "iec62304_clauses": clauses,
        "clause_8_mandatory_full": True,
        "clause_9_mandatory_full": True,
        "segregation_required": sc == "C" or resolved_fda == "enhanced",
        "fda_required_documents": fda_docs,
        "mfds_required_documents": [
            "소프트웨어 형상관리계획서 (SCMP)",
            "형상항목(CI) 식별 목록 및 SHA-256 해시 대장",
            "SOUP 목록 및 이상사례·위험성 평가서",
            "변경관리 요청서 및 이력 (CR/ECO)",
            "문제해결보고서 (PR/CAPA) 및 경향분석(§9.6)",
            "양방향 추적성 매트릭스 (위해요인-URS-SRS-SDS-CI-테스트)",
            "빌드 재현성 및 릴리즈 기록서",
            "사이버보안 / SBOM (CycloneDX 1.5)",
        ],
        "eu_mdr_required_documents": [
            "Annex II §4 GSPR 17.1-17.4 Software Lifecycle & Cybersecurity Evidence",
            "Annex II §6 Verification & Validation Traceability Matrix",
            "MDCG 2019-11 Rule 11 Classification Rationale",
            "Post-Market Surveillance (PMS) / Clause 6 & 9 Linkage",
        ],
    }


def _git_query(repo_dir: Path, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def scan_repo_configuration_items(repo_dir: Path, max_files: int = 80) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Scan a real project directory for CI baseline items + git metadata."""
    repo_dir = repo_dir.resolve()
    has_git = (repo_dir / ".git").exists()
    git_info: dict[str, Any] = {
        "repo_scanned": True,
        "has_git": has_git,
        "git_head": _git_query(repo_dir, ["rev-parse", "HEAD"]) if has_git else "NOT_A_GIT_REPO",
        "git_tag": _git_query(repo_dir, ["describe", "--tags", "--always"]) if has_git else "UNVERSIONED",
        "git_branch": _git_query(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"]) if has_git else "N/A",
        "git_dirty": bool(_git_query(repo_dir, ["status", "--porcelain"])) if has_git else False,
    }

    items: list[dict[str, str]] = []
    if not repo_dir.exists():
        return items, git_info

    candidates: list[Path] = []
    for path in sorted(repo_dir.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(repo_dir).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.suffix.lower() not in SCAN_EXTS:
            continue
        candidates.append(path)
        if len(candidates) >= max_files:
            break

    for idx, fp in enumerate(candidates, start=1):
        rel = fp.relative_to(repo_dir).as_posix()
        ext = fp.suffix.lower()
        if ext in {".c", ".h", ".ld"}:
            layer, sc = "Layer-0-RT", "C"
        elif ext in {".cpp", ".hpp", ".cc", ".cmake"}:
            layer, sc = "Layer-1-Control", "B"
        elif ext in {".ts", ".js"}:
            layer, sc = "Layer-2-App", "A"
        else:
            layer, sc = "Layer-1-Tooling", "B"
        items.append({
            "ci_id": f"CI-REPO-{idx:03d}",
            "name": fp.name,
            "path": rel,
            "layer": layer,
            "safety_class": sc,
            "version": git_info["git_tag"] or "0.1.0-dev",
            "sha256": sha256_file(fp),
            "status": "BASELINE",
            "owner": "SW-Eng",
        })
    return items, git_info


def _default_ci_baseline(version: str, safety_class: str) -> list[dict[str, str]]:
    """Deterministic gait-exoskeleton 3-layer baseline CI rows."""
    specs = [
        ("CI-L0-001", "sto_safety_interlock.c", "firmware/layer0/sto_safety_interlock.c", "Layer-0-RT", safety_class, "Safety-Lead"),
        ("CI-L0-002", "watchdog_supervisor.c", "firmware/layer0/watchdog_supervisor.c", "Layer-0-RT", safety_class, "Safety-Lead"),
        ("CI-L0-003", "hocbf_torque_clamp.c", "firmware/layer0/hocbf_torque_clamp.c", "Layer-0-RT", safety_class, "Control-Lead"),
        ("CI-L0-004", "canfd_crc16_codec.c", "firmware/layer0/canfd_crc16_codec.c", "Layer-0-RT", safety_class, "FW-Lead"),
        ("CI-L0-005", "thermal_cutoff_guard.c", "firmware/layer0/thermal_cutoff_guard.c", "Layer-0-RT", safety_class, "HW-FW-Lead"),
        ("CI-L1-001", "clinical_master_fsm.cpp", "control/layer1/clinical_master_fsm.cpp", "Layer-1-Control", "B" if safety_class == "C" else safety_class, "Control-Lead"),
        ("CI-L1-002", "swing_clearance_clonus.cpp", "control/layer1/swing_clearance_clonus.cpp", "Layer-1-Control", "B" if safety_class == "C" else safety_class, "Control-Lead"),
        ("CI-L2-001", "ble_gatt_telemetry_svc.c", "wireless/layer2/ble_gatt_telemetry_svc.c", "Layer-2-Telemetry", "A", "Wireless-Lead"),
        ("CI-DOC-001", "SRS_System_Software_Reqs.md", "docs/SRS_System_Software_Reqs.md", "Lifecycle-Docs", safety_class, "Systems-Lead"),
        ("CI-DOC-002", "SDS_Software_Design_Spec.md", "docs/SDS_Software_Design_Spec.md", "Lifecycle-Docs", safety_class, "SW-Architect"),
    ]
    rows: list[dict[str, str]] = []
    for ci_id, name, path, layer, sc, owner in specs:
        digest = sha256_bytes(f"{ci_id}|{path}|{version}|{sc}".encode("utf-8"))
        rows.append({
            "ci_id": ci_id,
            "name": name,
            "path": path,
            "layer": layer,
            "safety_class": sc,
            "version": version,
            "sha256": digest,
            "status": "BASELINE",
            "owner": owner,
        })
    return rows


def _default_soup_inventory() -> list[dict[str, str]]:
    return [
        {
            "soup_id": "SOUP-001",
            "title": "FreeRTOS-Kernel",
            "vendor": "Amazon Web Services",
            "exact_version": "11.1.0",
            "license": "MIT",
            "layer": "Layer-0-RT",
            "hw_sw_reqs": "ARM Cortex-M7/R52, 64 KB SRAM min, static allocation enabled",
            "known_anomalies_checked": "yes",
            "cve_status": "CLEAR (0 open Critical/High)",
            "risk_control_ref": "RC-WDG-001 (external HW watchdog + static pools)",
            "disposition": "APPROVED",
            "purl": "pkg:github/FreeRTOS/FreeRTOS-Kernel@11.1.0",
        },
        {
            "soup_id": "SOUP-002",
            "title": "CMSIS-Core",
            "vendor": "ARM Limited",
            "exact_version": "6.1.0",
            "license": "Apache-2.0",
            "layer": "Layer-0-RT",
            "hw_sw_reqs": "ARM Cortex-M headers, GCC 13.2.1+",
            "known_anomalies_checked": "yes",
            "cve_status": "CLEAR (header-only register layer)",
            "risk_control_ref": "RC-STO-001 (HW STO relay independent of MCU)",
            "disposition": "APPROVED",
            "purl": "pkg:github/ARM-software/CMSIS_6@6.1.0",
        },
        {
            "soup_id": "SOUP-003",
            "title": "ROS 2 Jazzy Jalisco",
            "vendor": "Open Robotics",
            "exact_version": "2024.05.23",
            "license": "Apache-2.0",
            "layer": "Layer-1-Control",
            "hw_sw_reqs": "Ubuntu 24.04 LTS, 4 GB RAM, deterministic DDS QoS",
            "known_anomalies_checked": "yes",
            "cve_status": "MITIGATED (loopback/VLAN isolated DDS)",
            "risk_control_ref": "RC-SEG-001 (Layer-0 HOCBF & CRC-16 timeout)",
            "disposition": "APPROVED",
            "purl": "pkg:generic/openrobotics/ros2-jazzy@2024.05.23",
        },
        {
            "soup_id": "SOUP-004",
            "title": "Eigen",
            "vendor": "Eigen Developers",
            "exact_version": "3.4.0",
            "license": "MPL-2.0",
            "layer": "Layer-1-Control",
            "hw_sw_reqs": "C++20 compiler, header-only, no dynamic resize in RT loop",
            "known_anomalies_checked": "yes",
            "cve_status": "CLEAR (0 open Critical/High)",
            "risk_control_ref": "RC-HOCBF-001 (fixed-size matrices + torque clamp)",
            "disposition": "APPROVED",
            "purl": "pkg:gitlab/libeigen/eigen@3.4.0",
        },
        {
            "soup_id": "SOUP-005",
            "title": "Zephyr RTOS",
            "vendor": "Linux Foundation",
            "exact_version": "3.7.0",
            "license": "Apache-2.0",
            "layer": "Layer-2-Telemetry",
            "hw_sw_reqs": "nRF5340 / ESP32-S3, BLE 5.4+ LESC pairing",
            "known_anomalies_checked": "yes",
            "cve_status": "MONITORED (non-safety isolated wireless stack)",
            "risk_control_ref": "RC-BLE-001 (read-only telemetry; cannot override STO)",
            "disposition": "APPROVED",
            "purl": "pkg:github/zephyrproject-rtos/zephyr@3.7.0",
        },
    ]


def _default_traceability_rows(safety_class: str) -> list[dict[str, str]]:
    l1_sc = "B" if safety_class == "C" else safety_class
    return [
        {
            "trace_id": "TR-001",
            "hazard_id": "HZ-001",
            "urs_id": "URS-STO-01",
            "srs_id": "SRS-L0-001",
            "sds_id": "SDS-L0-001",
            "ci_id": "CI-L0-001",
            "test_id": "TST-HIL-STO-001",
            "test_result": "PASS",
            "layer": "Layer-0-RT",
            "safety_class": safety_class,
        },
        {
            "trace_id": "TR-002",
            "hazard_id": "HZ-002",
            "urs_id": "URS-WDG-01",
            "srs_id": "SRS-L0-002",
            "sds_id": "SDS-L0-002",
            "ci_id": "CI-L0-002",
            "test_id": "TST-UNIT-WDG-001",
            "test_result": "PASS",
            "layer": "Layer-0-RT",
            "safety_class": safety_class,
        },
        {
            "trace_id": "TR-003",
            "hazard_id": "HZ-003",
            "urs_id": "URS-TRQ-01",
            "srs_id": "SRS-L0-003",
            "sds_id": "SDS-L0-003",
            "ci_id": "CI-L0-003",
            "test_id": "TST-SIL-HOCBF-001",
            "test_result": "PASS",
            "layer": "Layer-0-RT",
            "safety_class": safety_class,
        },
        {
            "trace_id": "TR-004",
            "hazard_id": "HZ-004",
            "urs_id": "URS-COM-01",
            "srs_id": "SRS-L0-004",
            "sds_id": "SDS-L0-004",
            "ci_id": "CI-L0-004",
            "test_id": "TST-UNIT-CRC16-001",
            "test_result": "PASS",
            "layer": "Layer-0-RT",
            "safety_class": safety_class,
        },
        {
            "trace_id": "TR-005",
            "hazard_id": "HZ-005",
            "urs_id": "URS-THM-01",
            "srs_id": "SRS-L0-005",
            "sds_id": "SDS-L0-005",
            "ci_id": "CI-L0-005",
            "test_id": "TST-HIL-THM41-001",
            "test_result": "PASS",
            "layer": "Layer-0-RT",
            "safety_class": safety_class,
        },
        {
            "trace_id": "TR-006",
            "hazard_id": "HZ-006",
            "urs_id": "URS-FSM-01",
            "srs_id": "SRS-L1-001",
            "sds_id": "SDS-L1-001",
            "ci_id": "CI-L1-001",
            "test_id": "TST-INT-FSM-001",
            "test_result": "PASS",
            "layer": "Layer-1-Control",
            "safety_class": l1_sc,
        },
        {
            "trace_id": "TR-007",
            "hazard_id": "HZ-007",
            "urs_id": "URS-CLN-01",
            "srs_id": "SRS-L1-002",
            "sds_id": "SDS-L1-002",
            "ci_id": "CI-L1-002",
            "test_id": "TST-INT-CLONUS-001",
            "test_result": "PASS",
            "layer": "Layer-1-Control",
            "safety_class": l1_sc,
        },
        {
            "trace_id": "TR-008",
            "hazard_id": "HZ-008",
            "urs_id": "URS-BLE-01",
            "srs_id": "SRS-L2-001",
            "sds_id": "SDS-L2-001",
            "ci_id": "CI-L2-001",
            "test_id": "TST-SYS-BLE-ISO-001",
            "test_result": "PASS",
            "layer": "Layer-2-Telemetry",
            "safety_class": "A",
        },
    ]


def _render_csv(fieldnames: list[str], rows: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in fieldnames})
    return buf.getvalue()


def _build_scmp_md(
    device_name: str,
    version: str,
    profile: dict[str, Any],
    git_info: dict[str, Any],
    timestamp: str,
) -> str:
    sc = profile["safety_class"]
    fda_lvl = profile["fda_level"].upper()
    markets = ", ".join(profile["markets"])
    return f"""# Software Configuration Management Plan (SCMP / 소프트웨어 형상관리계획서)

- **Device / System:** {device_name}
- **Software Release Baseline:** `{version}`
- **IEC 62304 Safety Class:** `Class {sc}` (**Clauses 8 & 9 apply in FULL**)
- **FDA 2023 Documentation Level:** `{fda_lvl}`
- **Target Markets:** {markets}
- **Standards Alignment:** IEC 62304:2006+AMD1:2015 (§8.1–8.3, §9.1–9.7), IEEE Std 828-2012, ISO 13485:2016 (§4.2.4, §4.2.5, §7.3.9), Korea MFDS STED/KGMP, US FDA June 2023 Final Guidance, EU MDR 2017/745 Annex II / MDCG 2019-11
- **Generated (UTC):** `{timestamp}`

> **Disclaimer:** Engineering template only. Not legal/regulatory advice and does not replace licensed RA review, ISO 13485/KGMP audits, or MFDS/FDA/EU Notified Body approval.

## 1. Purpose, Scope & Architectural Segregation (IEC 62304 §5.3.5)

This SCMP governs configuration identification, change control, status accounting, custodial source-code control, SOUP management, reproducible builds, and configuration audits across the three-layer gait-robot software architecture:

- **Layer-0 (`Class {sc}`, Safety-Critical RT MCU):** Hardware STO (`< 10 ms`), external watchdog (`< 2 ms`), HOCBF torque/ROM clamp, `CRC-16/CCITT` validation, thermal cutoff (`<= 41 C` contact limit). Deterministic zero-heap `C99`.
- **Layer-1 (`Class {"B" if sc == "C" else sc}`, Supervisory / Gait / Control):** Clinical Master FSM, swing-clearance foot-drag protection, clonus suppression notch, bounded MPC/RL commands checked by Layer-0.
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
- **Versioning:** Semantic Versioning (`MAJOR.MINOR.PATCH`) paired with signed Git annotated release tags (e.g., `v{version}`).
- **Cryptographic Integrity:** Every baseline CI and release artifact carries a 64-character lowercase hexadecimal `SHA-256` digest in `02_CI_Baseline_Register.csv` and `sw_cm_dossier_manifest.json`.
- **SOUP Pinning Policy:** Floating version ranges (`latest`, `*`, `>=`, `^`, `~`) are **prohibited**. Exact pinned versions are maintained in `03_SOUP_Inventory_and_Risk_Eval.csv` and exported in `09_SBOM_CycloneDX.json`.

## 4. Custodial Control of Source Code & Git Branching (FDA 2023 CMP)

- **Primary VCS:** Protected Git repository (`git_head={git_info.get("git_head", "N/A")}`, `git_tag={git_info.get("git_tag", "N/A")}`, `git_dirty={git_info.get("git_dirty", False)}`).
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
"""


def _build_soup_report_md(device_name: str, version: str, soup_rows: list[dict[str, str]]) -> str:
    table_lines = [
        "| SOUP ID | Title | Vendor | Exact Version | License | Layer | CVE / Anomaly Status | Risk Control | Disposition |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in soup_rows:
        table_lines.append(
            f"| `{r['soup_id']}` | {r['title']} | {r['vendor']} | `{r['exact_version']}` | "
            f"{r['license']} | {r['layer']} | {r['cve_status']} | {r['risk_control_ref']} | **{r['disposition']}** |"
        )
    return "\n".join([
        f"# SOUP Inventory & Risk Evaluation Report — {device_name} (`{version}`)",
        "",
        "Compliant with **IEC 62304 §5.3.3, §5.3.4, §7.1.2, §7.1.3, §8.1.2**, **Korea MFDS SOUP 평가서**, and **US FDA Section 524B**.",
        "",
        "## 1. Evaluation Summary",
        "",
        f"- **Total Pinned SOUP Components:** {len(soup_rows)}",
        "- **Floating Version Specifiers Permitted:** `0` (strictly exact versions only)",
        "- **Known Anomalies & CVE Screening:** Reviewed against vendor advisories and NVD prior to baseline freeze",
        "- **SBOM Mirror:** Exported verbatim in `09_SBOM_CycloneDX.json` (CycloneDX 1.5)",
        "",
        "## 2. SOUP Register",
        "",
        *table_lines,
        "",
        "## 3. Ongoing Maintenance Monitoring (IEC 62304 §6.1 / §8.1.2)",
        "",
        "Security advisories and vendor errata for all listed SOUP items are screened monthly and prior to every release candidate. Any newly discovered `CRITICAL`/`HIGH` vulnerability opens a Problem Report (`PR`) under Clause 9 and triggers ISO 14971 re-evaluation.",
        "",
        "> **Disclaimer:** Pre-submission template. Verify live CVE databases (NVD/OSV/vendor bulletins) at actual design freeze.",
        "",
    ])


def _build_change_control_md(device_name: str, version: str, timestamp: str) -> str:
    return f"""# Change Control Request (CR/ECO) & History Log — {device_name} (`{version}`)

Compliant with **IEC 62304 §8.2 (Change Control)** and **ISO 13485:2016 §7.3.9 (Control of Design & Development Changes)**.

## 1. Active Release Change Log

| CR ID | Date (UTC) | Affected CI(s) | Summary | Linked PR | ISO 14971 Risk Impact | CCB Decision | Verification Test | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CR-2026-001` | `{timestamp[:10]}` | `CI-L0-001`, `CI-L0-003` | Initial baseline freeze for hardware STO `<10 ms` and HOCBF torque clamp | `N/A (Baseline)` | Controlled (residual acceptable) | `APPROVED` | `TST-HIL-STO-001`, `TST-SIL-HOCBF-001` | `CLOSED` |
| `CR-2026-002` | `{timestamp[:10]}` | `CI-L1-002` | Added clonus suppression RBJ notch & swing-clearance foot-drag guard | `N/A (Feature)` | Controlled (bounded torque envelope) | `APPROVED` | `TST-INT-CLONUS-001` | `CLOSED` |
| `CR-2026-003` | `{timestamp[:10]}` | `CI-L2-001` | Enforced read-only BLE telemetry segregation from Layer-0 STO | `PR-2026-001` | Risk reduced (segregation verified) | `APPROVED` | `TST-SYS-BLE-ISO-001` | `CLOSED` |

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
"""


def _build_problem_resolution_md(device_name: str, version: str, timestamp: str) -> str:
    return f"""# Problem Resolution (PR/CAPA), §9.6 Trend Analysis & Unresolved Anomalies — {device_name} (`{version}`)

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
| `PR-2026-001` | `{timestamp[:10]}` | `Layer-2 / CI-L2-001` | `MEDIUM` | BLE characteristic allowed advisory reset while stance latch active | `CR-2026-003` | Internal QA/SW notified | `TST-SYS-BLE-ISO-001` (`PASS`) | `CLOSED` |

## 3. Unresolved Anomalies List (Release Baseline `{version}`)

| Anomaly ID | Status | Severity | Affected Layer / CI | Problem Description | Safety / Effectiveness Impact | Risk-Based Justification / Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ANOM-2026-001` | `OPEN` | `LOW` | `Layer-2 / CI-L2-001` | Telemetry graph timestamp jitters by `±4 ms` during rapid phone app reconnect | `NONE` (display-only; zero control-loop impact) | `MITIGATED`: Layer-0 RT loop isolated; clinician-visible display lag does not affect torque/STO safety. Scheduled for next minor UI release. |

## 4. Clause 9.6 Trend Analysis Summary

- **Review Period:** Baseline `{version}` (`{timestamp[:10]}`)
- **Total PRs Logged:** `1` (`0 CRITICAL`, `0 HIGH`, `1 MEDIUM`, `0 LOW`)
- **Open Safety-Relevant Anomalies (`CRITICAL`/`HIGH`):** `0`
- **Module Concentration:** No recurring defect cluster detected in Layer-0 RT safety modules (`0` defects).
- **Action:** Continue quarterly monitoring and post-market surveillance (PMS) linkage per EU MDR Art. 83 / KGMP.
"""


def _build_release_record_md(
    device_name: str,
    version: str,
    profile: dict[str, Any],
    ci_rows: list[dict[str, str]],
    git_info: dict[str, Any],
    timestamp: str,
) -> str:
    artifact_lines = [
        "| CI ID | Path | Layer | Version | SHA-256 Digest |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in ci_rows[:12]:
        artifact_lines.append(
            f"| `{r['ci_id']}` | `{r['path']}` | {r['layer']} | `{r['version']}` | `{r['sha256']}` |"
        )
    return "\n".join([
        f"# Build Reproducibility & Release Record — {device_name} (`{version}`)",
        "",
        "Compliant with **IEC 62304 §5.8 (Software Release)**, **§8.3 (Configuration Status Accounting)**, and **US FDA June 2023 Build Environment Reproducibility**.",
        "",
        "## 1. Release Identification & VCS State",
        "",
        f"- **Release Version / Baseline ID:** `{version}`",
        f"- **IEC 62304 Safety Class:** `Class {profile['safety_class']}`",
        f"- **FDA Documentation Level:** `{profile['fda_level'].upper()}`",
        f"- **Git Commit (`HEAD`):** `{git_info.get('git_head', 'NOT_A_GIT_REPO')}`",
        f"- **Git Tag:** `{git_info.get('git_tag', 'UNVERSIONED')}`",
        f"- **Git Branch:** `{git_info.get('git_branch', 'N/A')}`",
        f"- **Working Tree Dirty?:** `{git_info.get('git_dirty', False)}` *(must be `False` for formal release freeze)*",
        f"- **Record Generated (UTC):** `{timestamp}`",
        "",
        "## 2. Locked Build Environment & Toolchain",
        "",
        "| Layer | Compiler / Runtime | Pinned Version | Deterministic Build Flags |",
        "| :--- | :--- | :--- | :--- |",
        "| Layer-0 (RT MCU) | `arm-none-eabi-gcc` | `13.2.1` | `-std=c99 -O2 -Wall -Wextra -Werror -fno-common -fstack-usage` |",
        "| Layer-1 (ROS 2 / Control) | `gcc` / `g++` | `13.2.0` | `-std=c++20 -O2 -Wall -Wextra -Werror -DCMAKE_BUILD_TYPE=Release` |",
        "| Layer-2 (Wireless BLE) | `zephyr-sdk` | `0.16.8` | `west build -p always -b nrf5340dk_nrf5340_cpuapp` |",
        "| Verification Runner | `uv / python3` | `uv (Python 3.12)` | `uv run python -m unittest discover -p 'test_*.py' -v` |",
        "",
        "## 3. Baseline Configuration Item Checksums (Sample / Full in `02_CI_Baseline_Register.csv`)",
        "",
        *artifact_lines,
        "",
        "## 4. Release Verification Checklist (IEC 62304 §5.8 & FCA/PCA)",
        "",
        "- [x] All scheduled unit, integration, and system verification tests passed (`06_Bidirectional_Traceability_Matrix.csv`)",
        "- [x] Known unresolved anomalies evaluated and justified (`05_Problem_Resolution_and_Unresolved_Anomalies.md`)",
        "- [x] SOUP versions pinned & CVE-screened (`03_SOUP_Inventory_and_Risk_Eval.csv`, `09_SBOM_CycloneDX.json`)",
        "- [x] Release checksums recorded and matched by `sw_cm_dossier_manifest.json`",
        "- [ ] Formal wet/electronic QA & RA signatures completed prior to commercial distribution",
        "",
    ])


def _build_submission_checklist_md(
    device_name: str,
    version: str,
    profile: dict[str, Any],
) -> str:
    lines = [
        f"# Unified Software Lifecycle Submission Checklist — {device_name} (`{version}`)",
        "",
        f"- **Safety Class:** `Class {profile['safety_class']}` | **FDA 2023 Level:** `{profile['fda_level'].upper()}` | **Markets:** `{', '.join(profile['markets'])}`",
        "",
        "## 1. Cross-Jurisdiction Artifact Matrix",
        "",
        "| Deliverable File | IEC 62304 | IEEE 828 | Korea MFDS (STED/KGMP) | US FDA June 2023 | EU MDR 2017/745 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        "| `01_SCMP_Software_Configuration_Management_Plan.md` | §8.1–8.3, §5.3.5 | SCMP Core | 형상관리계획서 (SCMP) | CMP / Maintenance Plan (Enhanced) | Annex II §4 (GSPR 17.2) |",
        "| `02_CI_Baseline_Register.csv` | §8.1.1, §8.1.3 | CI Baseline | 형상항목 식별 대장 | Config Identification & Custodial | Annex II §2 / §6 |",
        "| `03_SOUP_Inventory_and_Risk_Eval.csv` & `.md` | §5.3.3, §7.1.3, §8.1.2 | Third-Party CM | SOUP 목록 및 위험성 평가서 | SOUP / Sec. 524B Input | Annex II §4 (GSPR 17.2/17.4) |",
        "| `04_Change_Control_Request_and_Log.md` | §8.2, ISO 13485 §7.3.9 | CCB Control | 변경관리 이력 (CR/ECO) | Revision History / Change Accounting | Annex II §6 |",
        "| `05_Problem_Resolution_and_Unresolved_Anomalies.md` | §9.1–9.7 | Problem Mgmt | PR/CAPA·경향분석·미해결 결함 | Unresolved Anomalies w/ Rationale | Annex II §6 + PMS Art. 83 |",
        "| `06_Bidirectional_Traceability_Matrix.csv` | §5.2–5.7, §8.2.4 | Traceability | 양방향 추적성 매트릭스 | SRS↔SDS↔Test Traceability | Annex II §6 V&V |",
        "| `07_Build_Reproducibility_and_Release_Record.md` | §5.8, §8.3 | PCA / Release | 빌드 재현성·릴리즈 기록서 | Build Environment Reproducibility | Annex II §2 / UDI-DI |",
        "| `09_SBOM_CycloneDX.json` | §8.1.2 (IEC 81001-5-1) | Baseline BOM | 사이버보안 / SBOM | FD&C Act Section 524B SBOM | GSPR 17.4 Cybersecurity |",
        "",
        "## 2. IEC 62304 Clause Applicability Check",
        "",
        "| Clause | Applicability for This Device |",
        "| :--- | :--- |",
    ]
    for k, v in profile["iec62304_clauses"].items():
        lines.append(f"| `{k}` | {v} |")
    lines.extend([
        "",
        "## 3. Disclaimer",
        "",
        "This checklist prepares engineering documentation only. Confirm exact current agency templates and test requirements with licensed RA specialists before submission.",
        "",
    ])
    return "\n".join(lines)


def _build_cyclonedx_sbom(
    device_name: str,
    version: str,
    soup_rows: list[dict[str, str]],
    timestamp: str,
) -> dict[str, Any]:
    components = []
    for r in soup_rows:
        components.append({
            "type": "library",
            "bom-ref": r["soup_id"],
            "name": r["title"],
            "version": r["exact_version"],
            "supplier": {"name": r["vendor"]},
            "licenses": [{"license": {"id": r["license"]}}],
            "purl": r.get("purl", f"pkg:generic/{r['title'].lower().replace(' ', '-')}@{r['exact_version']}"),
            "properties": [
                {"name": "iec62304:layer", "value": r["layer"]},
                {"name": "iec62304:disposition", "value": r["disposition"]},
                {"name": "iec62304:risk_control", "value": r["risk_control_ref"]},
            ],
        })
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": timestamp,
            "tools": [
                {
                    "vendor": "gait-robotics-skills",
                    "name": "iec62304_sw_cm_generator.py",
                    "version": "1.44.0",
                }
            ],
            "component": {
                "type": "device",
                "name": device_name,
                "version": version,
            },
        },
        "components": components,
    }


def generate_sw_cm_dossier(
    out_dir: str | Path,
    device_name: str = "GaitExo-12DOF Clinical Exoskeleton",
    version: str = "1.0.0",
    safety_class: str = "C",
    fda_level: str = "auto",
    markets: list[str] | None = None,
    serious_injury_risk: bool = True,
    repo_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate the complete 10-file IEC 62304 SW CM dossier + integrity manifest."""
    out_path = Path(out_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    profile = resolve_documentation_profile(
        safety_class=safety_class,
        fda_level=fda_level,
        markets=markets,
        serious_injury_risk=serious_injury_risk,
    )

    ci_rows = _default_ci_baseline(version=version, safety_class=profile["safety_class"])
    git_info: dict[str, Any] = {
        "repo_scanned": False,
        "has_git": False,
        "git_head": "BASELINE_TEMPLATE",
        "git_tag": f"v{version}",
        "git_branch": "main",
        "git_dirty": False,
    }
    if repo_dir is not None:
        scanned_items, git_info = scan_repo_configuration_items(Path(repo_dir))
        ci_rows.extend(scanned_items)

    soup_rows = _default_soup_inventory()
    trace_rows = _default_traceability_rows(safety_class=profile["safety_class"])

    ci_fields = ["ci_id", "name", "path", "layer", "safety_class", "version", "sha256", "status", "owner"]
    soup_fields = [
        "soup_id",
        "title",
        "vendor",
        "exact_version",
        "license",
        "layer",
        "hw_sw_reqs",
        "known_anomalies_checked",
        "cve_status",
        "risk_control_ref",
        "disposition",
    ]
    trace_fields = [
        "trace_id",
        "hazard_id",
        "urs_id",
        "srs_id",
        "sds_id",
        "ci_id",
        "test_id",
        "test_result",
        "layer",
        "safety_class",
    ]

    sbom_obj = _build_cyclonedx_sbom(device_name, version, soup_rows, timestamp)

    files_content: dict[str, str] = {
        "01_SCMP_Software_Configuration_Management_Plan.md": _build_scmp_md(
            device_name, version, profile, git_info, timestamp
        ),
        "02_CI_Baseline_Register.csv": _render_csv(ci_fields, ci_rows),
        "03_SOUP_Inventory_and_Risk_Eval.csv": _render_csv(soup_fields, soup_rows),
        "03_SOUP_Evaluation_Report.md": _build_soup_report_md(device_name, version, soup_rows),
        "04_Change_Control_Request_and_Log.md": _build_change_control_md(device_name, version, timestamp),
        "05_Problem_Resolution_and_Unresolved_Anomalies.md": _build_problem_resolution_md(
            device_name, version, timestamp
        ),
        "06_Bidirectional_Traceability_Matrix.csv": _render_csv(trace_fields, trace_rows),
        "07_Build_Reproducibility_and_Release_Record.md": _build_release_record_md(
            device_name, version, profile, ci_rows, git_info, timestamp
        ),
        "08_Software_Lifecycle_Submission_Checklist.md": _build_submission_checklist_md(
            device_name, version, profile
        ),
        "09_SBOM_CycloneDX.json": json.dumps(sbom_obj, indent=2) + "\n",
    }

    file_digests: dict[str, str] = {}
    for fname, content in files_content.items():
        fp = out_path / fname
        raw = content.encode("utf-8")
        fp.write_bytes(raw)
        file_digests[fname] = sha256_bytes(raw)

    manifest = {
        "schema_version": "1.0.0",
        "generator": "iec62304_sw_cm_generator.py",
        "device_name": device_name,
        "version": version,
        "generated_at_utc": timestamp,
        "profile": profile,
        "git_info": git_info,
        "counts": {
            "dossier_files": len(files_content),
            "ci_items": len(ci_rows),
            "soup_components": len(soup_rows),
            "traceability_links": len(trace_rows),
        },
        "files_sha256": file_digests,
    }
    manifest_path = out_path / "sw_cm_dossier_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate IEC 62304 / IEEE 828 / MFDS / FDA 2023 / EU MDR SW CM dossier."
    )
    parser.add_argument("--demo", action="store_true", help="Generate default 12-DOF clinical exoskeleton dossier.")
    parser.add_argument("--device-name", default="GaitExo-12DOF Clinical Exoskeleton")
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--safety-class", choices=["A", "B", "C"], default="C")
    parser.add_argument("--fda-level", choices=["auto", "basic", "enhanced"], default="auto")
    parser.add_argument("--markets", default="all", help="Comma-separated MFDS,FDA,EU_MDR or 'all'.")
    parser.add_argument("--no-serious-injury-risk", action="store_true", help="Set serious_injury_risk=False for Class A/B auto FDA level.")
    parser.add_argument("--repo-dir", default=None, help="Optional live source repo directory to scan SHA-256 & git metadata.")
    parser.add_argument("--out-dir", default=None, help="Output directory for generated dossier.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out_dir = args.out_dir or (str(Path(tempfile.gettempdir()) / "iec62304_sw_cm_dossier_demo") if args.demo else None)
    if not out_dir:
        raise SystemExit("ERROR: Provide --out-dir <path> (or use --demo).")

    markets = [m.strip() for m in args.markets.split(",") if m.strip()]
    manifest = generate_sw_cm_dossier(
        out_dir=out_dir,
        device_name=args.device_name,
        version=args.version,
        safety_class=args.safety_class,
        fda_level=args.fda_level,
        markets=markets,
        serious_injury_risk=not args.no_serious_injury_risk,
        repo_dir=args.repo_dir,
    )
    print(
        json.dumps(
            {
                "status": "OK",
                "out_dir": str(Path(out_dir).resolve()),
                "safety_class": manifest["profile"]["safety_class"],
                "fda_level": manifest["profile"]["fda_level"],
                "markets": manifest["profile"]["markets"],
                "counts": manifest["counts"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
