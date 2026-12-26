#!/usr/bin/env python3
"""Real KiCad 10 + FreeRouting + kicad-cli DRC/Gerber/3D-Render Orchestrator.

Pure Python 3 standard library only. Discovers installed KiCad CLI (`~/Applications/KiCad`
or `/Applications/KiCad` or PATH), KiCad's bundled `pcbnew` Python, and `freerouting.jar`.

Pipeline stages:
  1. Load unrouted `.kicad_pcb` via KiCad `pcbnew` -> export Specctra `.dsn`
  2. Run headless FreeRouting (`java -Djava.awt.headless=true -jar freerouting.jar -de ... -do ...`)
  3. Import routed `.ses` back into `.kicad_pcb` + fill all copper zones (`ZONE_FILLER`)
  4. Run official `kicad-cli pcb drc --severity-all --refill-zones --format json`
  5. Export manufacturing Gerbers + Excellon drill + POS CSV + per-layer SVGs + 3D PNG renders

Never fabricates DRC results or renders. When KiCad/FreeRouting is missing, reports
exact missing tools and installation instructions.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


def discover_eda_tools() -> Dict[str, Optional[str]]:
    """Locate kicad-cli, KiCad bundled Python (with pcbnew), java, and freerouting.jar."""
    home = Path.home()
    kicad_cli_candidates = [
        shutil.which("kicad-cli"),
        str(home / "Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"),
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
        "/usr/bin/kicad-cli",
        "/usr/local/bin/kicad-cli",
    ]
    kicad_cli = next((c for c in kicad_cli_candidates if c and Path(c).exists()), None)

    kicad_py_candidates = [
        str(home / "Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"),
        "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3",
        shutil.which("python3"),
    ]
    kicad_py = next((c for c in kicad_py_candidates if c and Path(c).exists()), None)

    env_jar = os.environ.get("FREEROUTING_JAR", "")
    jar_candidates = [
        env_jar,
        str(home / ".gemini/antigravity/scratch/tools/freerouting.jar"),
        str(home / "tools/freerouting.jar"),
        "/usr/local/share/freerouting/freerouting.jar",
    ]
    freerouting_jar = next((c for c in jar_candidates if c and Path(c).exists()), None)

    kelvin_candidates = [
        shutil.which("kelvin"),
        str(home / "Applications/Kelvin.app/Contents/MacOS/kelvin"),
        "/Applications/Kelvin.app/Contents/MacOS/kelvin",
    ]
    kelvin_bin = next((c for c in kelvin_candidates if c and Path(c).exists()), None)

    java_bin = shutil.which("java")
    return {
        "kicad_cli": kicad_cli,
        "kicad_python": kicad_py,
        "java": java_bin,
        "freerouting_jar": freerouting_jar,
        "kelvin_cli": kelvin_bin,
    }


def summarize_kicad_drc_json(drc_json_path: Path) -> Dict[str, Any]:
    """Summarize official `kicad-cli pcb drc --format json` output."""
    data = json.loads(drc_json_path.read_text(encoding="utf-8"))
    violations = data.get("violations", [])
    unconnected = data.get("unconnected_items", [])
    errors = [v for v in violations if v.get("severity") == "error"]
    warnings = [v for v in violations if v.get("severity") == "warning"]
    by_type: Dict[str, int] = {}
    for v in violations:
        t = str(v.get("type", "unknown"))
        by_type[t] = by_type.get(t, 0) + 1
    return {
        "kicad_version": data.get("kicad_version", "unknown"),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "unconnected_count": len(unconnected),
        "passed": len(errors) == 0 and len(unconnected) == 0,
        "violation_types": by_type,
        "sample_errors": [
            {"type": e.get("type"), "description": e.get("description")}
            for e in errors[:10]
        ],
        "sample_unconnected": [
            {"description": u.get("description")}
            for u in unconnected[:10]
        ],
    }


def run_kicad_freerouting_pipeline(
    pcb_in: Path,
    out_dir: Path,
    *,
    max_passes: int = 25,
    render_3d: bool = True,
    export_gerbers: bool = True,
    export_svgs: bool = True,
    timeout_s: int = 300,
) -> Dict[str, Any]:
    """Run full KiCad DSN -> FreeRouting SES -> ZONE_FILLER -> kicad-cli DRC & exports."""
    tools = discover_eda_tools()
    missing = [k for k in ("kicad_cli", "kicad_python", "java", "freerouting_jar") if not tools.get(k)]
    if missing:
        return {
            "ok": False,
            "missing_tools": missing,
            "tools": tools,
            "install_hint": (
                "Install KiCad 10 (https://kicad.org) and download freerouting-2.1.0.jar "
                "into ~/.gemini/antigravity/scratch/tools/freerouting.jar (or set FREEROUTING_JAR)."
            ),
        }

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = pcb_in.stem.replace("_unrouted", "")
    dsn_path = out_dir / f"{stem}.dsn"
    ses_path = out_dir / f"{stem}.ses"
    pcb_out = out_dir / f"{stem}.kicad_pcb"
    drc_json = out_dir / f"{stem}_drc.json"

    kicad_py = tools["kicad_python"]
    kicad_cli = tools["kicad_cli"]
    java_bin = tools["java"]
    jar_path = tools["freerouting_jar"]

    # Step 1: Export Specctra DSN via KiCad pcbnew
    export_dsn_code = (
        "import pcbnew, sys\n"
        f"b = pcbnew.LoadBoard({str(pcb_in)!r})\n"
        f"ok = pcbnew.ExportSpecctraDSN(b, {str(dsn_path)!r})\n"
        "sys.exit(0 if ok else 2)\n"
    )
    r1 = subprocess.run([kicad_py, "-c", export_dsn_code], capture_output=True, text=True, timeout=60)
    if r1.returncode != 0 or not dsn_path.exists():
        return {"ok": False, "stage": "export_dsn", "stderr": r1.stderr[-2000:], "stdout": r1.stdout[-1000:]}

    # Step 2: Run headless FreeRouting v2.1.0
    fr_cmd = [
        java_bin, "-Djava.awt.headless=true", "-jar", jar_path,
        "-de", str(dsn_path), "-do", str(ses_path),
        "-mp", str(max_passes),
        "--gui.enabled=false",
    ]
    r2 = subprocess.run(fr_cmd, capture_output=True, text=True, timeout=timeout_s)
    if not ses_path.exists():
        return {
            "ok": False, "stage": "freerouting", "returncode": r2.returncode,
            "stderr": r2.stderr[-2000:], "stdout": r2.stdout[-2000:],
        }

    # Step 3: Import Specctra SES + fill all zones + save
    import_ses_code = (
        "import pcbnew, sys\n"
        f"b = pcbnew.LoadBoard({str(pcb_in)!r})\n"
        f"ok = pcbnew.ImportSpecctraSES(b, {str(ses_path)!r})\n"
        "if not ok: sys.exit(3)\n"
        "filler = pcbnew.ZONE_FILLER(b)\n"
        "filler.Fill(b.Zones())\n"
        f"pcbnew.SaveBoard({str(pcb_out)!r}, b)\n"
        "print('TRACKS:', len(b.GetTracks()))\n"
    )
    r3 = subprocess.run([kicad_py, "-c", import_ses_code], capture_output=True, text=True, timeout=90)
    if r3.returncode != 0 or not pcb_out.exists():
        return {"ok": False, "stage": "import_ses", "stderr": r3.stderr[-2000:], "stdout": r3.stdout[-1000:]}

    # Step 4: Official kicad-cli DRC
    r4 = subprocess.run(
        [kicad_cli, "pcb", "drc", "--severity-all", "--refill-zones",
         "--format", "json", "--output", str(drc_json), str(pcb_out)],
        capture_output=True, text=True, timeout=120,
    )
    if not drc_json.exists():
        return {"ok": False, "stage": "drc", "stderr": r4.stderr[-2000:], "stdout": r4.stdout[-1000:]}
    drc_summary = summarize_kicad_drc_json(drc_json)

    # Optional exports: Gerbers/Drill/POS, SVGs, 3D PNG renders
    exported: Dict[str, Any] = {}
    if export_gerbers:
        gdir = out_dir / "fab_gerbers" / stem
        gdir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [kicad_cli, "pcb", "export", "gerbers", "--output", str(gdir) + "/", str(pcb_out)],
            capture_output=True, text=True, timeout=120,
        )
        subprocess.run(
            [kicad_cli, "pcb", "export", "drill", "--format", "excellon",
             "--output", str(gdir) + "/", str(pcb_out)],
            capture_output=True, text=True, timeout=120,
        )
        subprocess.run(
            [kicad_cli, "pcb", "export", "pos", "--format", "csv", "--units", "mm",
             "--output", str(gdir / f"{stem}_pos.csv"), str(pcb_out)],
            capture_output=True, text=True, timeout=120,
        )
        exported["gerber_dir"] = str(gdir)
        exported["gerber_file_count"] = len(list(gdir.iterdir()))

    if export_svgs:
        sdir = out_dir / "svgs" / stem
        sdir.mkdir(parents=True, exist_ok=True)
        for lyr in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"):
            svg_p = sdir / f"{stem}_{lyr.replace('.', '_')}.svg"
            res = subprocess.run(
                [kicad_cli, "pcb", "export", "svg", "--layers", f"{lyr},Edge.Cuts",
                 "--mode-single", "--page-size-mode", "2", "--check-zones",
                 "--exclude-drawing-sheet", "--output", str(svg_p), str(pcb_out)],
                capture_output=True, text=True, timeout=60,
            )
            if res.returncode != 0 and svg_p.exists():
                svg_p.unlink()
        exported["svg_dir"] = str(sdir)

    if render_3d:
        rdir = out_dir / "renders" / stem
        rdir.mkdir(parents=True, exist_ok=True)
        model_dir = Path.home() / "Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
        env = dict(os.environ)
        if model_dir.exists():
            env["KICAD10_3DMODEL_DIR"] = str(model_dir)
        for side, fname, extra in (
            ("top", f"{stem}_3d_top.png", []),
            ("bottom", f"{stem}_3d_bottom.png", []),
            ("top", f"{stem}_3d_iso.png", ["--perspective", "--rotate", "-40,0,28", "--floor", "--zoom", "0.85"]),
        ):
            out_png = rdir / fname
            subprocess.run(
                [kicad_cli, "pcb", "render", "--side", side, "--quality", "high",
                 "--width", "1600", "--height", "900", *extra,
                 "--output", str(out_png), str(pcb_out)],
                capture_output=True, text=True, timeout=180, env=env,
            )
        exported["render_dir"] = str(rdir)

    return {
        "ok": True,
        "pcb_out": str(pcb_out),
        "dsn_path": str(dsn_path),
        "ses_path": str(ses_path),
        "drc_json": str(drc_json),
        "drc_summary": drc_summary,
        "exported": exported,
        "freerouting_log_tail": r2.stdout[-600:],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="KiCad 10 + FreeRouting + kicad-cli DRC pipeline")
    parser.add_argument("--check-tools", action="store_true", help="Report discovered EDA binaries")
    parser.add_argument("--pcb", type=str, default="", help="Input unrouted .kicad_pcb path")
    parser.add_argument("--out-dir", type=str, default="", help="Output directory")
    parser.add_argument("--max-passes", type=int, default=25)
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--no-gerbers", action="store_true")
    args = parser.parse_args(argv)

    if args.check_tools:
        print(json.dumps(discover_eda_tools(), indent=2))
        return 0
    if not args.pcb or not args.out_dir:
        parser.error("--pcb and --out-dir are required unless --check-tools is set")
    res = run_kicad_freerouting_pipeline(
        Path(args.pcb), Path(args.out_dir),
        max_passes=args.max_passes,
        render_3d=not args.no_render,
        export_gerbers=not args.no_gerbers,
    )
    print(json.dumps(res, indent=2))
    return 0 if (res.get("ok") and res.get("drc_summary", {}).get("passed")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
