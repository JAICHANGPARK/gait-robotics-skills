#!/usr/bin/env python3
"""IEC 62304 Software Configuration Management 12-Gate Compliance Auditor.

Pure Python 3 standard-library auditor checking generated or edited software
configuration management dossiers (and optional live source repositories) across
12 deterministic gates aligned with IEC 62304 (Clauses 5-9), IEEE 828-2012,
Korea MFDS STED/KGMP, US FDA June 2023 Guidance, and EU MDR 2017/745.

Disclaimer: Automated engineering readiness check only; does not constitute
legal/regulatory advice or replace accredited audits/agency review.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
FLOATING_VER_RE = re.compile(r"(latest|\*|>=|<=|>|<|\^|~|tbd|n/a|unknown)", re.IGNORECASE)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _read_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.exists():
        return [], []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or [])
        rows = [{k: (v or "").strip() for k, v in row.items()} for row in reader]
    return fields, rows


def _make_gate(
    gate_id: str,
    severity: str,
    passed: bool,
    message: str,
    remediation: str = "",
) -> dict[str, Any]:
    return {
        "gate_id": gate_id,
        "severity": severity,
        "status": "PASS" if passed else "FAIL",
        "message": message,
        "remediation": "" if passed else remediation,
    }


def _parse_unresolved_anomalies_table(md_text: str) -> list[dict[str, str]]:
    """Extract markdown table rows under the Unresolved Anomalies section."""
    rows: list[dict[str, str]] = []
    in_section = False
    headers: list[str] = []
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if line.startswith("## "):
            if "unresolved anomalies" in line.lower():
                in_section = True
                headers = []
                continue
            if in_section:
                break
        if not in_section:
            continue
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip("|").split("|")]
        if not headers:
            headers = [h.lower() for h in cells]
            continue
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if len(cells) >= len(headers):
            rows.append({headers[i]: cells[i] for i in range(len(headers))})
    return rows


def audit_sw_cm_dossier(
    dossier_dir: str | Path,
    safety_class: str = "C",
    fda_level: str = "enhanced",
    repo_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run all 12 deterministic compliance gates against a dossier directory."""
    dpath = Path(dossier_dir).resolve()
    sc = safety_class.strip().upper()
    fl = fda_level.strip().lower()
    gates: list[dict[str, Any]] = []

    # 1. SCMP_PRESENT_AND_COMPLETE
    scmp_path = dpath / "01_SCMP_Software_Configuration_Management_Plan.md"
    scmp_txt = _read_text(scmp_path)
    scmp_lower = scmp_txt.lower()
    required_scmp_terms = [
        "configuration identification",
        "change control",
        "configuration status accounting",
        "custodial control",
        "fca",
        "pca",
    ]
    missing_terms = [t for t in required_scmp_terms if t not in scmp_lower]
    gates.append(
        _make_gate(
            "SCMP_PRESENT_AND_COMPLETE",
            "CRITICAL",
            scmp_path.exists() and not missing_terms,
            "SCMP covers Identification, Change Control (CCB), Status Accounting, Custodial Control, and FCA/PCA audits."
            if (scmp_path.exists() and not missing_terms)
            else f"SCMP missing or incomplete; missing sections: {missing_terms or ['file not found']}.",
            "Regenerate or complete 01_SCMP_Software_Configuration_Management_Plan.md with all IEEE 828 & IEC 62304 §8 sections.",
        )
    )

    # 2. CI_BASELINE_SHA256_INTEGRITY
    ci_path = dpath / "02_CI_Baseline_Register.csv"
    _, ci_rows = _read_csv_rows(ci_path)
    ci_ids: set[str] = set()
    dup_ids: list[str] = []
    bad_hashes: list[str] = []
    empty_versions: list[str] = []
    for r in ci_rows:
        cid = r.get("ci_id", "")
        if not cid or cid in ci_ids:
            dup_ids.append(cid or "<empty>")
        ci_ids.add(cid)
        if not r.get("version"):
            empty_versions.append(cid)
        if not HEX64_RE.match(r.get("sha256", "")):
            bad_hashes.append(cid)
    ci_ok = bool(ci_rows) and not dup_ids and not bad_hashes and not empty_versions
    gates.append(
        _make_gate(
            "CI_BASELINE_SHA256_INTEGRITY",
            "CRITICAL",
            ci_ok,
            f"All {len(ci_rows)} CI items have unique IDs, versions, and valid 64-hex SHA-256 hashes."
            if ci_ok
            else f"CI baseline error: count={len(ci_rows)}, dup={dup_ids}, bad_sha256={bad_hashes}, empty_ver={empty_versions}.",
            "Ensure every row in 02_CI_Baseline_Register.csv has a unique ci_id, version, and valid 64-char SHA-256 hex digest.",
        )
    )

    # 3. SOUP_VERSION_PINNING
    soup_path = dpath / "03_SOUP_Inventory_and_Risk_Eval.csv"
    _, soup_rows = _read_csv_rows(soup_path)
    floating_soup = [
        f"{r.get('soup_id', '?')}:{r.get('exact_version', '')}"
        for r in soup_rows
        if (not r.get("exact_version")) or FLOATING_VER_RE.search(r.get("exact_version", ""))
    ]
    soup_pin_ok = bool(soup_rows) and not floating_soup
    gates.append(
        _make_gate(
            "SOUP_VERSION_PINNING",
            "CRITICAL",
            soup_pin_ok,
            f"All {len(soup_rows)} SOUP components use exact pinned versions (no floating specifiers)."
            if soup_pin_ok
            else f"SOUP pinning failure: count={len(soup_rows)}, invalid={floating_soup}.",
            "Pin exact version numbers (e.g., 11.1.0, never latest/*/>=/^/~) in 03_SOUP_Inventory_and_Risk_Eval.csv.",
        )
    )

    # 4. SOUP_ANOMALY_AND_RISK_ASSESSED
    soup_rep_path = dpath / "03_SOUP_Evaluation_Report.md"
    unchecked_soup = [
        r.get("soup_id", "?")
        for r in soup_rows
        if r.get("known_anomalies_checked", "").lower() not in {"yes", "true", "reviewed", "checked"}
        or not r.get("risk_control_ref", "")
    ]
    soup_risk_ok = bool(soup_rows) and soup_rep_path.exists() and not unchecked_soup
    gates.append(
        _make_gate(
            "SOUP_ANOMALY_AND_RISK_ASSESSED",
            "MAJOR",
            soup_risk_ok,
            "All SOUP entries have anomaly checks, risk-control refs, and evaluation report."
            if soup_risk_ok
            else f"SOUP risk review incomplete: report_exists={soup_rep_path.exists()}, unchecked={unchecked_soup}.",
            "Complete CVE/anomaly screening, risk_control_ref, and 03_SOUP_Evaluation_Report.md per IEC 62304 §7.1.3.",
        )
    )

    # 5. CHANGE_CONTROL_RECORDED
    cc_path = dpath / "04_Change_Control_Request_and_Log.md"
    cc_lower = _read_text(cc_path).lower()
    cc_ok = cc_path.exists() and all(k in cc_lower for k in ("cr-2026-", "ccb", "iso 14971", "verification"))
    gates.append(
        _make_gate(
            "CHANGE_CONTROL_RECORDED",
            "MAJOR",
            cc_ok,
            "Change control log records CR entries, ISO 14971 impact, CCB decision, and verification."
            if cc_ok
            else "Change control log missing required Clause 8.2 fields (CR ID, CCB, ISO 14971 impact, verification).",
            "Populate 04_Change_Control_Request_and_Log.md with approved CRs, risk impact, CCB sign-off, and test links.",
        )
    )

    # 6. PROBLEM_RESOLUTION_AND_TREND_ANALYSIS
    pr_path = dpath / "05_Problem_Resolution_and_Unresolved_Anomalies.md"
    pr_text = _read_text(pr_path)
    pr_lower = pr_text.lower()
    pr_ok = pr_path.exists() and all(k in pr_lower for k in ("9.1", "9.6", "trend analysis", "regression"))
    gates.append(
        _make_gate(
            "PROBLEM_RESOLUTION_AND_TREND_ANALYSIS",
            "MAJOR",
            pr_ok,
            "Problem resolution workflow covers Clause 9.1-9.7 including §9.6 trend analysis."
            if pr_ok
            else "Problem resolution document missing Clause 9.1-9.7 workflow or §9.6 trend analysis.",
            "Include IEC 62304 §9.1-9.7 steps, regression verification, and quarterly §9.6 trend analysis in 05_Problem_Resolution_...md.",
        )
    )

    # 7. UNRESOLVED_ANOMALIES_JUSTIFIED
    anomalies = _parse_unresolved_anomalies_table(pr_text)
    unmitigated_high: list[str] = []
    for row in anomalies:
        status = row.get("status", "").upper()
        sev = row.get("severity", "").upper()
        just = row.get("risk-based justification / mitigation", "").upper()
        if status in {"OPEN", "UNRESOLVED", "DEFERRED"} and sev in {"CRITICAL", "HIGH"}:
            if (not just) or ("UNMITIGATED" in just) or ("BLOCKER" in just) or ("NONE" == just):
                unmitigated_high.append(f"{row.get('anomaly id', '?')}({sev})")
    anom_ok = pr_path.exists() and not unmitigated_high
    gates.append(
        _make_gate(
            "UNRESOLVED_ANOMALIES_JUSTIFIED",
            "CRITICAL",
            anom_ok,
            f"Zero unmitigated CRITICAL/HIGH unresolved anomalies ({len(anomalies)} total listed)."
            if anom_ok
            else f"Release blocked by unmitigated CRITICAL/HIGH anomalies: {unmitigated_high}.",
            "Resolve or document verified risk-control mitigation for every CRITICAL/HIGH anomaly before release.",
        )
    )

    # 8. BIDIRECTIONAL_TRACEABILITY_ZERO_ORPHANS
    tr_path = dpath / "06_Bidirectional_Traceability_Matrix.csv"
    _, tr_rows = _read_csv_rows(tr_path)
    req_fields = ("hazard_id", "urs_id", "srs_id", "sds_id", "ci_id", "test_id", "test_result")
    orphans: list[str] = []
    bad_ci_refs: list[str] = []
    non_pass_tests: list[str] = []
    for r in tr_rows:
        tid = r.get("trace_id", "?")
        if any(not r.get(f) for f in req_fields):
            orphans.append(tid)
        if r.get("ci_id") and r["ci_id"] not in ci_ids:
            bad_ci_refs.append(f"{tid}->{r['ci_id']}")
        if r.get("test_result", "").upper() != "PASS":
            non_pass_tests.append(f"{tid}:{r.get('test_result', '')}")
    tr_ok = bool(tr_rows) and not orphans and not bad_ci_refs and not non_pass_tests
    gates.append(
        _make_gate(
            "BIDIRECTIONAL_TRACEABILITY_ZERO_ORPHANS",
            "CRITICAL",
            tr_ok,
            f"All {len(tr_rows)} traceability chains link Hazard↔URS↔SRS↔SDS↔CI↔PASS Test with zero orphans."
            if tr_ok
            else f"Traceability defects: count={len(tr_rows)}, orphans={orphans}, bad_ci={bad_ci_refs}, non_pass={non_pass_tests}.",
            "Fix missing IDs, align every ci_id with 02_CI_Baseline_Register.csv, and re-run failing/pending verification tests.",
        )
    )

    # 9. BUILD_REPRODUCIBILITY_LOCKED
    rel_path = dpath / "07_Build_Reproducibility_and_Release_Record.md"
    rel_lower = _read_text(rel_path).lower()
    rel_ok = rel_path.exists() and all(k in rel_lower for k in ("compiler", "-std=c99", "-std=c++20", "sha-256", "git commit"))
    gates.append(
        _make_gate(
            "BUILD_REPRODUCIBILITY_LOCKED",
            "MAJOR",
            rel_ok,
            "Build reproducibility record locks compiler versions, flags, Git commit, and SHA-256 digests."
            if rel_ok
            else "Build reproducibility record missing compiler flags, Git commit, or SHA-256 evidence.",
            "Document pinned compilers, deterministic flags, Git commit/tag, and checksums in 07_Build_Reproducibility_and_Release_Record.md.",
        )
    )

    # 10. SBOM_CYCLONEDX_VALID
    sbom_path = dpath / "09_SBOM_CycloneDX.json"
    sbom_ok = False
    sbom_msg = ""
    if sbom_path.exists():
        try:
            sbom = json.loads(sbom_path.read_text(encoding="utf-8"))
            comps = sbom.get("components", [])
            sbom_names = {(c.get("name", ""), c.get("version", "")) for c in comps}
            soup_pairs = {(r.get("title", ""), r.get("exact_version", "")) for r in soup_rows}
            missing_in_sbom = sorted(soup_pairs - sbom_names)
            valid_hdr = sbom.get("bomFormat") == "CycloneDX" and bool(sbom.get("specVersion")) and bool(comps)
            sbom_ok = valid_hdr and not missing_in_sbom
            sbom_msg = (
                f"Valid CycloneDX {sbom.get('specVersion')} SBOM with {len(comps)} components matching SOUP register."
                if sbom_ok
                else f"SBOM invalid or out of sync with SOUP: valid_hdr={valid_hdr}, missing={missing_in_sbom}."
            )
        except json.JSONDecodeError as exc:
            sbom_msg = f"09_SBOM_CycloneDX.json JSON parse error: {exc}"
    else:
        sbom_msg = "09_SBOM_CycloneDX.json not found."
    gates.append(
        _make_gate(
            "SBOM_CYCLONEDX_VALID",
            "CRITICAL",
            sbom_ok,
            sbom_msg,
            "Regenerate 09_SBOM_CycloneDX.json as valid CycloneDX 1.5 JSON synchronized with 03_SOUP_Inventory_and_Risk_Eval.csv.",
        )
    )

    # 11. CLASS_C_SEGREGATION_VERIFIED
    seg_required = sc == "C" or fl == "enhanced"
    seg_found = ("segregation" in scmp_lower) and ("layer-0" in scmp_lower) and ("layer-2" in scmp_lower)
    seg_ok = (not seg_required) or seg_found
    gates.append(
        _make_gate(
            "CLASS_C_SEGREGATION_VERIFIED",
            "CRITICAL" if seg_required else "MINOR",
            seg_ok,
            "Layer-0 RT safety software segregation from Layer-2 non-safety telemetry documented per IEC 62304 §5.3.5."
            if seg_ok
            else "Class C / Enhanced submission missing Layer-0 vs Layer-2 architectural segregation evidence.",
            "Document IEC 62304 §5.3.5 segregation (hardware STO/watchdog/envelope checks isolating Layer-0 from Layer-2).",
        )
    )

    # 12. GIT_CUSTODIAL_HYGIENE (Manifest tamper check + optional live repo .git check)
    manifest_path = dpath / "sw_cm_dossier_manifest.json"
    tampered: list[str] = []
    manifest_ok = False
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            recorded = manifest.get("files_sha256", {})
            if recorded:
                for fname, expected in recorded.items():
                    fp = dpath / fname
                    if not fp.exists() or _sha256_file(fp) != expected:
                        tampered.append(fname)
                manifest_ok = not tampered
        except json.JSONDecodeError:
            manifest_ok = False

    git_ok = True
    git_note = "no --repo-dir specified"
    if repo_dir is not None:
        rpath = Path(repo_dir).resolve()
        git_ok = (rpath / ".git").exists()
        git_note = "live .git repository verified" if git_ok else "missing .git custodial repo"

    hygiene_ok = manifest_ok and git_ok
    gates.append(
        _make_gate(
            "GIT_CUSTODIAL_HYGIENE",
            "MAJOR",
            hygiene_ok,
            f"Manifest SHA-256 digests intact across all dossier files ({git_note})."
            if hygiene_ok
            else f"Custodial integrity issue: manifest_ok={manifest_ok}, tampered={tampered}, git_note={git_note}.",
            "Regenerate sw_cm_dossier_manifest.json after authorized edits and keep source under protected Git version control.",
        )
    )

    passed_count = sum(1 for g in gates if g["status"] == "PASS")
    total_count = len(gates)
    critical_failures = sum(1 for g in gates if g["status"] == "FAIL" and g["severity"] == "CRITICAL")
    major_failures = sum(1 for g in gates if g["status"] == "FAIL" and g["severity"] == "MAJOR")
    minor_failures = sum(1 for g in gates if g["status"] == "FAIL" and g["severity"] == "MINOR")
    readiness_pct = round(100.0 * passed_count / total_count, 1) if total_count else 0.0

    return {
        "dossier_dir": str(dpath),
        "safety_class": sc,
        "fda_level": fl,
        "passed_gates": passed_count,
        "total_gates": total_count,
        "readiness_score_pct": readiness_pct,
        "critical_failures": critical_failures,
        "major_failures": major_failures,
        "minor_failures": minor_failures,
        "release_ready": critical_failures == 0 and major_failures == 0,
        "gates": gates,
    }


def render_audit_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# IEC 62304 Software Configuration Management Audit Report",
        "",
        f"- **Safety Class:** `Class {report['safety_class']}` | **FDA Level:** `{report['fda_level'].upper()}`",
        f"- **Readiness Score:** **{report['readiness_score_pct']}%** ({report['passed_gates']}/{report['total_gates']} gates PASS)",
        f"- **Failures:** `{report['critical_failures']} CRITICAL`, `{report['major_failures']} MAJOR`, `{report['minor_failures']} MINOR`",
        f"- **Release Ready:** `{'YES' if report['release_ready'] else 'NO'}`",
        "",
        "| Gate ID | Severity | Status | Message | Remediation |",
        "| :--- | :--- | :---: | :--- | :--- |",
    ]
    for g in report["gates"]:
        lines.append(
            f"| `{g['gate_id']}` | `{g['severity']}` | **{g['status']}** | {g['message']} | {g['remediation'] or '—'} |"
        )
    lines.extend([
        "",
        "> **Disclaimer:** Automated engineering readiness check only; does not replace ISO 13485/KGMP audits or MFDS/FDA/Notified Body review.",
        "",
    ])
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit an IEC 62304 SW CM dossier across 12 compliance gates.")
    parser.add_argument("--dossier-dir", required=True, help="Path to generated dossier directory.")
    parser.add_argument("--repo-dir", default=None, help="Optional live source repo directory for .git custodial check.")
    parser.add_argument("--safety-class", choices=["A", "B", "C"], default="C")
    parser.add_argument("--fda-level", choices=["basic", "enhanced"], default="enhanced")
    parser.add_argument("--json-out", default=None, help="Optional path to save JSON report.")
    parser.add_argument("--md-out", default=None, help="Optional path to save Markdown report.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = audit_sw_cm_dossier(
        dossier_dir=args.dossier_dir,
        safety_class=args.safety_class,
        fda_level=args.fda_level,
        repo_dir=args.repo_dir,
    )
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(render_audit_markdown(report), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["release_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
