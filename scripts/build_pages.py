#!/usr/bin/env python3
"""Build static GitHub Pages showcase bundle from site/, assets/, and standalone sample demos.

Pure Python 3 standard library ONLY.
Features:
  - Copies site/, assets/ (including 1080p MP4 showcase videos), and 3 standalone offline HTML demos.
  - Converts all assets/videos/*.srt subtitle files into valid WebVTT (.vtt) tracks for HTML5 <video>.
  - Validates every ./assets/... and ./demos/... reference exists (exits non-zero if missing).
  - Prints exact asset utilization coverage against all media files in assets/.

Usage:
    uv run python scripts/build_pages.py --out-dir _site
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


DEMO_SOURCES = {
    "gait_simulator.html": Path("samples/exo-12dof-sci-rehab/sim/gait_simulator.html"),
    "exo12dof_qdd_cutaway.html": Path("samples/exo-12dof-sci-rehab/hardware/illustrate/exo12dof_qdd_cutaway.html"),
    "gaitlite_w1_cutaway.html": Path("samples/gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html"),
}

_SRT_TIME_RE = re.compile(r"(\d{2}:\d{2}:\d{2}),(\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}),(\d{3})")


def srt_to_vtt(srt_text: str) -> str:
    """Convert SubRip (.srt) subtitle content into valid WebVTT (.vtt)."""
    normalized = srt_text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff").strip()
    converted = _SRT_TIME_RE.sub(r"\1.\2 --> \3.\4", normalized)
    return "WEBVTT\n\n" + converted + "\n"


def build_pages(repo_root: Path, out_dir: Path) -> int:
    site_dir = repo_root / "site"
    assets_dir = repo_root / "assets"

    if not site_dir.is_dir():
        print(f"ERROR: Missing site directory: {site_dir}", file=sys.stderr)
        return 1
    if not assets_dir.is_dir():
        print(f"ERROR: Missing assets directory: {assets_dir}", file=sys.stderr)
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

    # 5. Write .nojekyll so GitHub Pages serves everything untouched
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 6. Validate every ./assets/... and ./demos/... reference in site/
    refs: set[str] = set()
    ref_pattern = re.compile(r"\./((?:assets|demos)/[A-Za-z0-9._\-/]+)")
    for src_name in ("index.html", "app.js", "styles.css"):
        fp = site_dir / src_name
        if fp.is_file():
            text = fp.read_text(encoding="utf-8")
            for match in ref_pattern.finditer(text):
                refs.add(match.group(1))

    missing = sorted(r for r in refs if not (out_dir / r).is_file())
    if missing:
        print("ERROR: Missing referenced local asset(s) in built site:", file=sys.stderr)
        for m in missing:
            print(f"  - ./{m}", file=sys.stderr)
        return 1

    # 7. Coverage audit against all PNG/GIF/MP4 media files in assets/
    all_media = {
        p.relative_to(repo_root).as_posix()
        for p in assets_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".png", ".gif", ".mp4"}
    }
    used_media = all_media & refs
    unused_media = sorted(all_media - refs)

    print(
        f"Built GitHub Pages bundle at {out_dir} | "
        f"Validated {len(refs)} ./assets and ./demos refs | "
        f"Media coverage: {len(used_media)}/{len(all_media)} | "
        f"WebVTT tracks: {vtt_count} | "
        f"Standalone demos: {len(DEMO_SOURCES)} | Missing: 0"
    )
    if unused_media:
        print(f"NOTE: {len(unused_media)} unreferenced media file(s):", file=sys.stderr)
        for u in unused_media:
            print(f"  - {u}", file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages showcase bundle")
    parser.add_argument("--out-dir", type=Path, default=Path("_site"), help="Output directory")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repository root")
    args = parser.parse_args()
    return build_pages(args.repo_root.resolve(), args.out_dir.resolve())


if __name__ == "__main__":
    sys.exit(main())
