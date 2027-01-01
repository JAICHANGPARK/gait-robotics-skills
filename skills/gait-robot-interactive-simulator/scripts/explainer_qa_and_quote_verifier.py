#!/usr/bin/env python3
"""Visual QA Contact-Sheet & Verbatim Quote Verifier (Skill #19, v1.39.0).

Implements two quality-assurance gates inspired by boraiks/illustrate (MIT):
  1. `verify_subject_quotes()` (cf. `quotes.py`):
     Checks every `source_quote` inside `side_boxes` and `facts` verbatim
     against local repository documents (or live URLs when `--fetch-web`).
  2. `run_visual_qa()` (cf. `look.py` + `contact_sheet.py`):
     Runs static offline-HTML checks (zero external CDN tags, WebGL hooks,
     disclaimer banner, optional `node --check`), captures 4 deterministic
     states (`closed`, `half_cut`, `full_cut`, `peak_control`) via headless
     Chrome/Chromium/Edge when `--capture` is requested and available, and
     writes a self-contained visual QA contact sheet HTML + JSON report.

Zero external Python dependencies (stdlib only).
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from typing import Any

DEFAULT_QA_STATES: list[dict[str, Any]] = [
    {"id": "closed", "label": "Closed Shell (0% Cutaway)", "query": "cutaway=0&step=0&control=25"},
    {"id": "half_cut", "label": "Half Cutaway (55%)", "query": "cutaway=55&step=1&control=60"},
    {"id": "full_cut", "label": "Full Cutaway (100%)", "query": "cutaway=100&step=3&control=90"},
    {"id": "peak_control", "label": "Peak Control (100%)", "query": "cutaway=65&step=2&control=100"},
]

BROWSER_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
]


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _detect_browser() -> str | None:
    for cand in BROWSER_CANDIDATES:
        if pathlib.Path(cand).is_file():
            return cand
        found = shutil.which(cand)
        if found:
            return found
    return None


def verify_subject_quotes(
    subject: dict[str, Any],
    repo_root: pathlib.Path,
    fetch_web: bool = False,
    strict_web: bool = False,
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    """Verify every side_box and fact source_quote verbatim against its source."""
    items: list[tuple[str, dict[str, Any]]] = []
    for idx, box in enumerate(subject.get("side_boxes") or []):
        items.append((f"side_boxes[{idx}]", box))
    for idx, fact in enumerate(subject.get("facts") or []):
        items.append((f"facts[{idx}]", fact))

    file_cache: dict[pathlib.Path, str | None] = {}
    url_cache: dict[str, str | None] = {}
    results: list[dict[str, Any]] = []
    verified = 0
    failed = 0
    skipped = 0

    for ref, obj in items:
        source_path = str(obj.get("source_path", "")).strip()
        quote = _norm_ws(str(obj.get("source_quote", "")))
        if not quote or len(quote) < 12:
            failed += 1
            results.append({"ref": ref, "source_path": source_path, "status": "MISSING_QUOTE", "quote": quote})
            continue

        if source_path.startswith(("http://", "https://")):
            if not fetch_web:
                skipped += 1
                if strict_web:
                    failed += 1
                results.append({"ref": ref, "source_path": source_path, "status": "SKIPPED_OFFLINE", "quote": quote})
                continue
            if source_path not in url_cache:
                try:
                    req = urllib.request.Request(source_path, headers={"User-Agent": "gait-robotics-skills-quote-verifier/1.39"})
                    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                        url_cache[source_path] = _norm_ws(resp.read().decode("utf-8", errors="ignore"))
                except (urllib.error.URLError, TimeoutError, OSError):
                    url_cache[source_path] = None
            body = url_cache[source_path]
            if body is None:
                failed += 1
                results.append({"ref": ref, "source_path": source_path, "status": "SOURCE_NOT_FOUND", "quote": quote})
            elif quote.lower() in body.lower():
                verified += 1
                results.append({"ref": ref, "source_path": source_path, "status": "VERIFIED_WEB", "quote": quote})
            else:
                failed += 1
                results.append({"ref": ref, "source_path": source_path, "status": "QUOTE_MISMATCH", "quote": quote})
            continue

        target = (repo_root / source_path).resolve()
        if target not in file_cache:
            file_cache[target] = _norm_ws(target.read_text(encoding="utf-8", errors="ignore")) if target.is_file() else None
        content = file_cache[target]
        if content is None:
            failed += 1
            results.append({"ref": ref, "source_path": source_path, "status": "SOURCE_NOT_FOUND", "quote": quote})
        elif quote in content:
            verified += 1
            results.append({"ref": ref, "source_path": source_path, "status": "VERIFIED_LOCAL", "quote": quote})
        else:
            failed += 1
            results.append({"ref": ref, "source_path": source_path, "status": "QUOTE_MISMATCH", "quote": quote})

    return {
        "ok": failed == 0,
        "id": subject.get("id", ""),
        "total": len(items),
        "verified": verified,
        "skipped": skipped,
        "failed": failed,
        "results": results,
    }


def audit_html_static(html_path: pathlib.Path) -> dict[str, Any]:
    """Static offline-safety and JS-syntax checks for an explainer HTML page."""
    raw = html_path.read_text(encoding="utf-8")
    errors: list[str] = []

    if len(raw.encode("utf-8")) < 4096:
        errors.append("HTML file smaller than 4 KB.")
    if re.search(r'<script[^>]+src=["\']https?://', raw, flags=re.IGNORECASE):
        errors.append("External HTTP(S) <script> reference detected.")
    if re.search(r'<link[^>]+href=["\']https?://', raw, flags=re.IGNORECASE):
        errors.append("External HTTP(S) <link> reference detected.")
    for needle, label in [
        ("<canvas", "Missing <canvas> element"),
        ('getContext("webgl"', "Missing WebGL context setup"),
        ("cutawaySlider", "Missing cutaway slider"),
        ("controlSlider", "Missing control slider"),
        ("URLSearchParams", "Missing URL query hook for visual QA"),
        ("CONCEPT EXPLAINER", "Missing honest disclaimer text"),
    ]:
        if needle not in raw:
            errors.append(label)

    node_checked = False
    node_ok: bool | None = None
    node_bin = shutil.which("node")
    if node_bin:
        scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", raw, flags=re.DOTALL | re.IGNORECASE)
        if scripts:
            node_checked = True
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
                tmp.write("\n;\n".join(scripts))
                tmp_path = pathlib.Path(tmp.name)
            try:
                proc = subprocess.run([node_bin, "--check", str(tmp_path)], capture_output=True, text=True, timeout=15)
                node_ok = proc.returncode == 0
                if not node_ok:
                    errors.append(f"node --check failed: {proc.stderr.strip()[:400]}")
            finally:
                tmp_path.unlink(missing_ok=True)

    return {
        "ok": len(errors) == 0,
        "bytes": len(raw.encode("utf-8")),
        "node_checked": node_checked,
        "node_ok": node_ok,
        "errors": errors,
    }


def _build_contact_sheet_html(
    stem: str,
    html_rel: str,
    static_audit: dict[str, Any],
    captures: list[dict[str, Any]],
) -> str:
    cards: list[str] = []
    for cap in captures:
        if cap.get("png_rel"):
            media = f'<img src="{html.escape(cap["png_rel"])}" alt="{html.escape(cap["label"])}" />'
            mode = "Captured PNG"
        else:
            media = f'<iframe src="{html.escape(html_rel)}?{html.escape(cap["query"])}" loading="lazy"></iframe>'
            mode = "Live Interactive Frame"
        cards.append(
            f'<figure class="tile">'
            f'<figcaption><strong>{html.escape(cap["label"])}</strong> <span>{mode} · ?{html.escape(cap["query"])}</span></figcaption>'
            f'{media}'
            f'</figure>'
        )

    status_label = "PASS" if static_audit["ok"] else "FAIL"
    err_items = "".join(f"<li>{html.escape(e)}</li>" for e in static_audit["errors"]) or "<li>0 static audit errors.</li>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Visual QA Contact Sheet — {html.escape(stem)}</title>
<style>
body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:#f5f2eb; color:#1f2933; }}
header {{ padding:16px 22px; background:#fffdf8; border-bottom:1px solid #d9d1c2; display:flex; justify-content:space-between; align-items:center; }}
header h1 {{ margin:0; font-size:1.2rem; }}
.pill {{ padding:4px 10px; border-radius:999px; font-size:0.8rem; font-weight:700; background:{'#d4edda' if static_audit['ok'] else '#f8d7da'}; color:{'#155724' if static_audit['ok'] else '#721c24'}; }}
.grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; padding:18px 22px; }}
@media (max-width:980px) {{ .grid {{ grid-template-columns:1fr; }} }}
.tile {{ margin:0; background:#fffdf8; border:1px solid #d9d1c2; border-radius:12px; overflow:hidden; }}
.tile figcaption {{ padding:8px 12px; font-size:0.84rem; display:flex; justify-content:space-between; border-bottom:1px solid #e6dfd1; }}
.tile figcaption span {{ color:#52606d; font-size:0.74rem; }}
.tile img, .tile iframe {{ width:100%; height:360px; border:0; display:block; object-fit:contain; background:#faf7f0; }}
.checklist {{ margin:0 22px 24px; padding:14px 18px; background:#fffdf8; border:1px solid #d9d1c2; border-radius:12px; font-size:0.85rem; }}
.checklist h2 {{ margin:0 0 8px; font-size:0.95rem; }}
</style>
</head>
<body>
<header>
  <h1>Visual QA Contact Sheet — {html.escape(stem)}</h1>
  <span class="pill">Static Audit: {status_label}</span>
</header>
<section class="grid">{''.join(cards)}</section>
<section class="checklist">
  <h2>Self-Critique Inspection Checklist</h2>
  <ul>
    <li><strong>No floating parts:</strong> Every internal part visibly connects to its parent housing/frame.</li>
    <li><strong>Cutaway clearance:</strong> Half &amp; full cutaway views expose moving/interior mechanisms cleanly.</li>
    <li><strong>Label legibility:</strong> Callout pills remain readable and non-overlapping across all 4 states.</li>
    <li><strong>Honest framing:</strong> Concept disclaimer remains visible above the fold.</li>
  </ul>
  <h2>Static Audit Findings</h2>
  <ul>{err_items}</ul>
</section>
</body>
</html>
"""


def run_visual_qa(
    html_path: pathlib.Path,
    out_dir: pathlib.Path,
    capture: bool = False,
    states: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run static offline audit + 4-state contact sheet (+ optional headless capture)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    qa_states = states or DEFAULT_QA_STATES
    static_audit = audit_html_static(html_path)
    stem = html_path.stem
    browser = _detect_browser() if capture else None
    captures: list[dict[str, Any]] = []

    for st in qa_states:
        entry: dict[str, Any] = {
            "id": st["id"],
            "label": st["label"],
            "query": st["query"],
            "captured": False,
            "png_rel": None,
        }
        if browser:
            png_path = out_dir / f"{stem}_qa_{st['id']}.png"
            target_url = f"{html_path.resolve().as_uri()}?{st['query']}"
            for flag in ("--headless=new", "--headless"):
                cmd = [
                    browser,
                    flag,
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                    "--ignore-gpu-blocklist",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--hide-scrollbars",
                    "--window-size=1280,820",
                    "--virtual-time-budget=2500",
                    f"--screenshot={png_path}",
                    target_url,
                ]
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                    if proc.returncode == 0 and png_path.is_file() and png_path.stat().st_size > 1024:
                        entry["captured"] = True
                        entry["png_rel"] = png_path.name
                        break
                except (subprocess.TimeoutExpired, OSError):
                    continue
        captures.append(entry)

    try:
        html_rel = pathlib.Path(html_path.resolve()).relative_to(out_dir.resolve()).as_posix()
    except ValueError:
        html_rel = html_path.resolve().as_uri()

    sheet_path = out_dir / f"{stem}_visual_qa_contact_sheet.html"
    report_path = out_dir / f"{stem}_visual_qa_report.json"
    sheet_path.write_text(_build_contact_sheet_html(stem, html_rel, static_audit, captures), encoding="utf-8")

    report = {
        "ok": static_audit["ok"],
        "html_path": str(html_path),
        "browser_detected": browser,
        "capture_requested": capture,
        "captured_count": sum(1 for c in captures if c["captured"]),
        "static_audit": static_audit,
        "captures": captures,
        "contact_sheet": str(sheet_path),
    }
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Visual QA contact-sheet & verbatim quote verifier (Skill #19)")
    parser.add_argument("--subject-json", type=pathlib.Path, help="Path to subject.json for quote verification")
    parser.add_argument("--html", type=pathlib.Path, help="Path to generated cutaway explainer HTML for visual QA")
    parser.add_argument("--repo-root", type=pathlib.Path, default=pathlib.Path("."))
    parser.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("./cutaway_qa_out"))
    parser.add_argument("--fetch-web", action="store_true", help="Fetch http(s) citations to verify verbatim quotes")
    parser.add_argument("--strict-web", action="store_true", help="Fail if http(s) citations are skipped offline")
    parser.add_argument("--capture", action="store_true", help="Capture 4 PNG screenshots with headless Chrome/Edge if present")
    args = parser.parse_args(argv)

    if not args.subject_json and not args.html:
        parser.error("Provide at least one of --subject-json or --html.")

    out: dict[str, Any] = {"ok": True}
    if args.subject_json:
        subject = json.loads(args.subject_json.read_text(encoding="utf-8"))
        qrep = verify_subject_quotes(
            subject,
            repo_root=args.repo_root.resolve(),
            fetch_web=args.fetch_web,
            strict_web=args.strict_web,
        )
        out["quote_verification"] = qrep
        out["ok"] = out["ok"] and qrep["ok"]

    if args.html:
        vrep = run_visual_qa(args.html, args.out_dir, capture=args.capture)
        out["visual_qa"] = vrep
        out["ok"] = out["ok"] and vrep["ok"]

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
