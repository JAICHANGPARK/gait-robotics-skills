#!/usr/bin/env python3
"""Build static GitHub Pages showcase bundle from site/, assets/, and standalone sample demos.

Pure Python 3 standard library ONLY.
Features:
  - Copies site/, assets/ (including 1080p MP4 showcase videos), and 3 standalone offline HTML demos.
  - Converts all assets/videos/*.srt subtitle files into valid WebVTT (.vtt) tracks for HTML5 <video>.
  - Generates assets_manifest.js listing EVERY PNG/GIF/MP4 inside out_dir/assets/ so the live
    Atlas stays at 100% asset coverage automatically (works over https:// and file:// with zero fetch).
  - Validates 30-language i18n completeness (site/i18n.js): 30 languages, 4 RTL (ar/he/fa/ur),
    and 100% non-empty key parity against English.
  - Strictly validates every required ./assets/... and ./demos/... reference in site/index.html,
    site/styles.css, and ./demos/... links in site/app.js (exits non-zero if missing).

Usage:
    uv run python scripts/build_pages.py --out-dir _site
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path


DEMO_SOURCES = {
    "gait_simulator.html": Path("samples/exo-12dof-sci-rehab/sim/gait_simulator.html"),
    "exo12dof_qdd_cutaway.html": Path("samples/exo-12dof-sci-rehab/hardware/illustrate/exo12dof_qdd_cutaway.html"),
    "gaitlite_w1_cutaway.html": Path("samples/gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html"),
}

MODEL_SOURCES = {
    "exo12dof.glb": Path("samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_web_viewer.glb"),
    "gaitlite_w1.glb": Path("samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_web_viewer.glb"),
    "titanstride_h48.glb": Path("samples/heavy-48v-gait-assist/cad/titanstride_h48_web_viewer.glb"),
}

VIDEO_SOURCES = {
    "trilogy_assembly.mp4": Path("samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4"),
    "exo12dof_assembly.mp4": Path("samples/blender-step-assembly/gait_robot_commercial_showcase.mp4"),
    "gaitlite_w1_assembly.mp4": Path("samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_commercial_assembly.mp4"),
    "titanstride_h48_assembly.mp4": Path("samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4"),
}

EXPECTED_LANG_COUNT = 30
EXPECTED_RTL_CODES = {"ar", "he", "fa", "ur"}

_SRT_TIME_RE = re.compile(r"(\d{2}:\d{2}:\d{2}),(\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}),(\d{3})")
_REF_RE = re.compile(r"\./((?:assets|demos|models|vendor|videos)/[A-Za-z0-9._\-/]+)")
_MEDIA_EXTS = {".png", ".gif", ".mp4"}


def srt_to_vtt(srt_text: str) -> str:
    """Convert SubRip (.srt) subtitle content into valid WebVTT (.vtt)."""
    normalized = srt_text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff").strip()
    converted = _SRT_TIME_RE.sub(r"\1.\2 --> \3.\4", normalized)
    return "WEBVTT\n\n" + converted + "\n"


def _collect_refs(file_path: Path) -> set[str]:
    if not file_path.is_file():
        return set()
    return {m.group(1) for m in _REF_RE.finditer(file_path.read_text(encoding="utf-8"))}


def validate_i18n_js(i18n_path: Path) -> tuple[bool, str]:
    """Validate pure-JSON-backed site/i18n.js for 30 languages, 4 RTL, and 100% key parity."""
    if not i18n_path.is_file():
        return False, f"Missing i18n bundle: {i18n_path}"
    raw = i18n_path.read_text(encoding="utf-8").strip()
    prefix = "window.__GAIT_I18N__ ="
    if not raw.startswith(prefix) or not raw.endswith(";"):
        return False, "site/i18n.js must be `window.__GAIT_I18N__ = { ... };`"
    payload_str = raw[len(prefix) : -1].strip()
    data = json.loads(payload_str)

    langs = data.get("LANGUAGES", [])
    translations = data.get("TRANSLATIONS", {})
    if len(langs) != EXPECTED_LANG_COUNT:
        return False, f"Expected {EXPECTED_LANG_COUNT} languages, found {len(langs)}"

    codes = [item["code"] for item in langs]
    if len(set(codes)) != EXPECTED_LANG_COUNT:
        return False, "Duplicate language codes found in site/i18n.js"

    rtl_codes = {item["code"] for item in langs if item.get("dir") == "rtl"}
    if not EXPECTED_RTL_CODES.issubset(rtl_codes):
        return False, f"Missing RTL languages: {sorted(EXPECTED_RTL_CODES - rtl_codes)}"

    en_dict = translations.get("en", {})
    if not en_dict:
        return False, "Missing 'en' base dictionary in site/i18n.js"
    en_keys = set(en_dict.keys())

    errors: list[str] = []
    for code in codes:
        td = translations.get(code)
        if not isinstance(td, dict):
            errors.append(f"Missing TRANSLATIONS['{code}']")
            continue
        missing = sorted(en_keys - set(td.keys()))
        if missing:
            errors.append(f"{code}: missing {len(missing)} key(s): {missing[:5]}")
        empties = [k for k in en_keys if not isinstance(td.get(k), str) or not td[k].strip()]
        if empties:
            errors.append(f"{code}: empty string(s) for {empties[:5]}")

    if errors:
        return False, "; ".join(errors[:5])
    return True, f"{len(langs)} ({len(rtl_codes)} RTL, 100% key parity across {len(en_keys)} keys)"


def build_pages(repo_root: Path, out_dir: Path) -> int:
    site_dir = repo_root / "site"
    assets_dir = repo_root / "assets"

    if not site_dir.is_dir():
        print(f"ERROR: Missing site directory: {site_dir}", file=sys.stderr)
        return 1
    if not assets_dir.is_dir():
        print(f"ERROR: Missing assets directory: {assets_dir}", file=sys.stderr)
        return 1

    i18n_ok, i18n_msg = validate_i18n_js(site_dir / "i18n.js")
    if not i18n_ok:
        print(f"ERROR: i18n validation failed: {i18n_msg}", file=sys.stderr)
        return 1

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy site source files
    for src in sorted(site_dir.rglob("*")):
        if src.is_file():
            rel = src.relative_to(site_dir)
            dst = out_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    # 2. Copy repository assets/ (including videos/)
    shutil.copytree(assets_dir, out_dir / "assets")

    # 3. Convert every assets/videos/*.srt -> out_dir/assets/videos/*.vtt
    vtt_count = 0
    videos_in = assets_dir / "videos"
    videos_out = out_dir / "assets" / "videos"
    if videos_in.is_dir():
        videos_out.mkdir(parents=True, exist_ok=True)
        for srt_path in sorted(videos_in.glob("*.srt")):
            vtt_path = videos_out / f"{srt_path.stem}.vtt"
            vtt_path.write_text(srt_to_vtt(srt_path.read_text(encoding="utf-8")), encoding="utf-8")
            vtt_count += 1

    # 4. Copy standalone offline HTML demos
    demos_out = out_dir / "demos"
    demos_out.mkdir(parents=True, exist_ok=True)
    for out_name, rel_src in DEMO_SOURCES.items():
        src_path = repo_root / rel_src
        if not src_path.is_file():
            print(f"ERROR: Missing standalone demo source: {src_path}", file=sys.stderr)
            return 1
        shutil.copy2(src_path, demos_out / out_name)

    # 4b. Copy real B-Rep 3D GLB models for interactive WebGL studio
    models_out = out_dir / "models"
    models_out.mkdir(parents=True, exist_ok=True)
    for out_name, rel_src in MODEL_SOURCES.items():
        src_path = repo_root / rel_src
        if not src_path.is_file():
            print(f"ERROR: Missing 3D GLB model source: {src_path}", file=sys.stderr)
            return 1
        shutil.copy2(src_path, models_out / out_name)

    # 4c. Copy latest Blender commercial/trilogy assembly MP4 videos
    videos_bundle_out = out_dir / "videos"
    videos_bundle_out.mkdir(parents=True, exist_ok=True)
    for out_name, rel_src in VIDEO_SOURCES.items():
        src_path = repo_root / rel_src
        if not src_path.is_file():
            print(f"ERROR: Missing assembly video source: {src_path}", file=sys.stderr)
            return 1
        shutil.copy2(src_path, videos_bundle_out / out_name)

    # 5. Generate static assets_manifest.js covering every PNG/GIF/MP4 in out_dir/assets/
    manifest_entries: list[dict[str, object]] = []
    out_assets_dir = out_dir / "assets"
    for p in sorted(out_assets_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in _MEDIA_EXTS:
            rel_posix = p.relative_to(out_dir).as_posix()
            size_kb = max(1, round(p.stat().st_size / 1024))
            manifest_entries.append({
                "path": f"./{rel_posix}",
                "ext": p.suffix.lower().lstrip("."),
                "sizeKb": size_kb,
            })
    manifest_js = "window.__ASSETS_MANIFEST__ = " + json.dumps(manifest_entries, indent=2) + ";\n"
    (out_dir / "assets_manifest.js").write_text(manifest_js, encoding="utf-8")

    # 6. Write .nojekyll so GitHub Pages serves everything untouched
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 7. Strictly validate required refs (index.html, styles.css, stage3d.js, and demos/models/vendor in app.js)
    html_refs = _collect_refs(site_dir / "index.html")
    css_refs = _collect_refs(site_dir / "styles.css")
    js_refs = _collect_refs(site_dir / "app.js")
    stage_refs = _collect_refs(site_dir / "stage3d.js")
    required_refs = (
        html_refs
        | css_refs
        | {r for r in (js_refs | stage_refs) if r.startswith(("demos/", "models/", "vendor/", "videos/"))}
    )

    missing_required = sorted(r for r in required_refs if not (out_dir / r).is_file())
    if missing_required:
        print("ERROR: Missing required local asset(s) in built site:", file=sys.stderr)
        for m in missing_required:
            print(f"  - ./{m}", file=sys.stderr)
        return 1

    # 8. Coverage audit against all PNG/GIF/MP4 media files in assets/
    all_refs = html_refs | css_refs | js_refs
    all_media = {e["path"].lstrip("./") for e in manifest_entries}
    curated_media = all_media & all_refs
    uncurated_media = sorted(all_media - curated_media)
    optional_missing_in_js = sorted(r for r in (js_refs - required_refs) if not (out_dir / r).is_file())

    print(
        f"Built GitHub Pages bundle at {out_dir} | "
        f"Languages: {i18n_msg} | "
        f"Curated media: {len(curated_media)}/{len(all_media)} | "
        f"Manifest auto-coverage: {len(manifest_entries)}/{len(all_media)} (100%) | "
        f"WebVTT tracks: {vtt_count} | "
        f"Standalone demos: {len(DEMO_SOURCES)} | "
        f"3D GLB models: {len(MODEL_SOURCES)} | "
        f"Assembly videos: {len(VIDEO_SOURCES)} | "
        f"Missing required: 0"
    )
    if uncurated_media:
        print(f"NOTE: {len(uncurated_media)} uncurated media file(s) auto-included via assets_manifest.js:", file=sys.stderr)
        for u in uncurated_media:
            print(f"  - {u}", file=sys.stderr)
    if optional_missing_in_js:
        print(f"NOTE: {len(optional_missing_in_js)} optional catalog ref(s) not present on disk (skipped at runtime):", file=sys.stderr)
        for o in optional_missing_in_js:
            print(f"  - ./{o}", file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages showcase bundle")
    parser.add_argument("--out-dir", type=Path, default=Path("_site"), help="Output directory")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repository root")
    args = parser.parse_args()
    return build_pages(args.repo_root.resolve(), args.out_dir.resolve())


if __name__ == "__main__":
    sys.exit(main())
