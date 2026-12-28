#!/usr/bin/env python3
"""Clean-Room Originality & IP / Trademark / Patent Hygiene Auditor (Pure Python 3 Stdlib).

Scans non-regulatory skills and CAD B-Rep scripts to ensure our wearable gait-robot
designs remain 100% original (clean-room first-principles engineering), free of
competitor robot imitation cues, and free of patented third-party closure trademarks.

Excludes accredited regulatory predicate comparison folders:
  - skills/gait-robot-medical-certification/
  - skills/gait-robot-validation-regulatory/
and excludes this auditor/test pair itself.

Usage:
  python3 skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py --scan-repo
  python3 skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py --demo
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DEFAULT_REPO_ROOT = SCRIPT_DIR.parents[2]

EXCLUDED_PATH_PARTS = (
    "gait-robot-medical-certification",
    "gait-robot-validation-regulatory",
    "__pycache__",
)

EXCLUDED_FILENAMES = {
    "ip_cleanroom_auditor.py",
    "test_ip_cleanroom_auditor.py",
}

SCAN_EXTENSIONS = {".md", ".py", ".h", ".hpp", ".c", ".cpp", ".ts"}

COMPETITOR_PATTERN = re.compile(
    r"\b(ReWalk|Ekso|EksoNR|Indego|Wandercraft|Atalante|Cyberdyne|WalkON|Angel Legs|Angel Robotics|Angel)\b"
)
TRADEMARK_CLOSURE_PATTERN = re.compile(
    r"\b(Boa|BOA|Fidlock|Velcro)\b"
)

POLICY_REQUIRED_FILES = (
    "skills/gait-robot-master-orchestrator/SKILL.md",
    "skills/gait-robot-design-blender/SKILL.md",
)
POLICY_MARKERS = ("clean-room", "original", "anti-imitation")


def _is_excluded(rel_path: str, filename: str) -> bool:
    if filename in EXCLUDED_FILENAMES:
        return True
    parts = pathlib.PurePosixPath(rel_path).parts
    return any(ex in parts for ex in EXCLUDED_PATH_PARTS)


def scan_text(text: str, rel_path: str = "<string>") -> List[Dict[str, Any]]:
    """Scan a text string for competitor robot brands and patented closure trademarks."""
    findings: List[Dict[str, Any]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for m in COMPETITOR_PATTERN.finditer(line):
            findings.append({
                "category": "COMPETITOR_IMITATION_CUE",
                "term": m.group(0),
                "path": rel_path,
                "line": lineno,
                "snippet": line.strip()[:160],
            })
        for m in TRADEMARK_CLOSURE_PATTERN.finditer(line):
            findings.append({
                "category": "TRADEMARK_CLOSURE_LOCKIN",
                "term": m.group(0),
                "path": rel_path,
                "line": lineno,
                "snippet": line.strip()[:160],
            })
    return findings


def check_cleanroom_policies(repo_root: pathlib.Path) -> List[Dict[str, Any]]:
    """Verify core orchestrator & design skills carry explicit Clean-Room Originality rules."""
    issues: List[Dict[str, Any]] = []
    for rel in POLICY_REQUIRED_FILES:
        fp = repo_root / rel
        if not fp.exists():
            issues.append({"category": "MISSING_POLICY_FILE", "path": rel, "line": 0, "term": rel, "snippet": "File missing"})
            continue
        low = fp.read_text(encoding="utf-8", errors="replace").lower()
        missing = [mk for mk in POLICY_MARKERS if mk not in low]
        if missing:
            issues.append({
                "category": "MISSING_POLICY_MARKER",
                "path": rel,
                "line": 0,
                "term": ",".join(missing),
                "snippet": f"Missing required clean-room markers: {missing}",
            })
    return issues


def scan_repo(repo_root: pathlib.Path) -> Tuple[List[Dict[str, Any]], int]:
    """Scan non-regulatory skills/ and B-Rep CAD assemblies in repo_root."""
    targets = [
        repo_root / "skills",
        repo_root / "samples" / "exo-12dof-sci-rehab" / "hardware" / "brep_assemblies",
        repo_root / "samples" / "exo-12dof-sci-rehab" / "software",
    ]
    findings: List[Dict[str, Any]] = []
    files_scanned = 0
    for root in targets:
        if not root.exists():
            continue
        for fp in sorted(root.rglob("*")):
            if not fp.is_file() or fp.suffix not in SCAN_EXTENSIONS:
                continue
            rel = fp.relative_to(repo_root).as_posix()
            if _is_excluded(rel, fp.name):
                continue
            files_scanned += 1
            text = fp.read_text(encoding="utf-8", errors="replace")
            findings.extend(scan_text(text, rel))

    # Extended trademark-closure guard on public READMEs & active sample assembly plans
    extra_trademark_targets = (
        repo_root / "README.md",
        repo_root / "README.ko.md",
        repo_root / "samples" / "exo-12dof-sci-rehab" / "hardware" / "assembly_guide" / "assembly_plan.json",
        repo_root / "samples" / "exo-12dof-sci-rehab" / "release_dossier" / "stages" / "B_assembly_guide" / "assembly_plan.json",
    )
    for fp in extra_trademark_targets:
        if not fp.is_file():
            continue
        rel = fp.relative_to(repo_root).as_posix()
        files_scanned += 1
        text = fp.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            for m in TRADEMARK_CLOSURE_PATTERN.finditer(line):
                findings.append({
                    "category": "TRADEMARK_CLOSURE_LOCKIN",
                    "term": m.group(0),
                    "path": rel,
                    "line": lineno,
                    "snippet": line.strip()[:160],
                })

    findings.extend(check_cleanroom_policies(repo_root))
    return findings, files_scanned


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Clean-Room Originality & IP/Trademark Hygiene Auditor")
    ap.add_argument("--scan-repo", action="store_true", help="Scan live repository skills and CAD B-Rep scripts")
    ap.add_argument("--repo-root", type=pathlib.Path, default=DEFAULT_REPO_ROOT)
    ap.add_argument("--demo", action="store_true", help="Run self-demo on sample clean and flagged lines")
    ap.add_argument("--json", action="store_true", help="Emit JSON report")
    args = ap.parse_args(argv)

    if args.demo:
        clean = "Original cam-ratchet ladder strap with twin-tab quick-release buckle on DriverBoard."
        dirty = "Inspired by ReWalk / EksoNR with Boa® dial and Fidlock magnetic buckle."
        out = {
            "clean_findings": scan_text(clean, "demo_clean.md"),
            "dirty_findings": scan_text(dirty, "demo_dirty.md"),
        }
        print(json.dumps(out, indent=2))
        return 0

    findings, files_scanned = scan_repo(args.repo_root.resolve())
    report = {
        "repo_root": str(args.repo_root.resolve()),
        "files_scanned": files_scanned,
        "violation_count": len(findings),
        "status": "PASS" if not findings else "FAIL",
        "violations": findings,
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[ip-cleanroom] Scanned {files_scanned} files -> {report['violation_count']} violations [{report['status']}]")
        for v in findings[:50]:
            print(f"  - [{v['category']}] {v['path']}:{v['line']} ({v['term']}): {v['snippet']}")
        if len(findings) > 50:
            print(f"  ... ({len(findings) - 50} more)")
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
