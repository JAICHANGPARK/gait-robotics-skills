#!/usr/bin/env python3
"""Build static GitHub Pages showcase bundle from site/, assets/, and standalone sample demos.

Pure Python 3 standard library ONLY.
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

    # 2. Copy repository assets/
    shutil.copytree(assets_dir, out_dir / "assets")

    # 3. Copy standalone offline HTML demos
    demos_out = out_dir / "demos"
    demos_out.mkdir(parents=True, exist_ok=True)
    for out_name, rel_src in DEMO_SOURCES.items():
        src_path = repo_root / rel_src
        if not src_path.is_file():
            print(f"ERROR: Missing standalone demo source: {src_path}", file=sys.stderr)
            return 1
        shutil.copy2(src_path, demos_out / out_name)

    # 4. Write .nojekyll so GitHub Pages serves everything untouched
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 5. Validate every ./assets/... and ./demos/... reference in site/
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

    print(
        f"Built GitHub Pages bundle at {out_dir} | "
        f"Validated {len(refs)} ./assets and ./demos references | "
        f"Standalone demos: {len(DEMO_SOURCES)} | Missing: 0"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages showcase bundle")
    parser.add_argument("--out-dir", type=Path, default=Path("_site"), help="Output directory")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repository root")
    args = parser.parse_args()
    return build_pages(args.repo_root.resolve(), args.out_dir.resolve())


if __name__ == "__main__":
    sys.exit(main())
