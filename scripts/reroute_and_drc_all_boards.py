#!/usr/bin/env python3
"""Strip old copper, re-route via KiCad pcbnew + FreeRouting v2.1.0, refill zones,
inject DRC-safe twin power vias if needed, and verify with real kicad-cli DRC.

Pure Python 3 standard library only. Discovers KiCad & FreeRouting dynamically via
`kicad_freerouting_pipeline.discover_eda_tools()`. Never hardcodes user home paths.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
PCB_SCRIPTS_DIR = REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts"
if str(PCB_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(PCB_SCRIPTS_DIR))

import kicad_freerouting_pipeline as kfp  # noqa: E402
import pcb_placement_and_postroute_auditor as pp  # noqa: E402

FAILING_7_BOARDS: Tuple[str, ...] = (
    "samples/gaitlite-w1-daily-wearable/pcb_driver/gaitlite_4l_mainboard.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_hub_8l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_joint_6l.kicad_pcb",
    "samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/gait_exo_bms_charger_4l.kicad_pcb",
    "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb",
)


def _strip_blocks(text: str, prefixes: Sequence[str]) -> str:
    """Remove top-level balanced S-expression blocks starting with any of `prefixes`."""
    out: List[str] = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch == "(":
            matched = False
            for pref in prefixes:
                plen = len(pref)
                if text.startswith(pref, i) and (i + plen < n and text[i + plen] in " \t\r\n"):
                    depth = 0
                    in_str = False
                    j = i
                    while j < n:
                        c2 = text[j]
                        if in_str:
                            if c2 == "\\" and j + 1 < n:
                                j += 2
                                continue
                            if c2 == '"':
                                in_str = False
                        else:
                            if c2 == '"':
                                in_str = True
                            elif c2 == "(":
                                depth += 1
                            elif c2 == ")":
                                depth -= 1
                                if depth == 0:
                                    j += 1
                                    break
                        j += 1
                    i = j
                    # Consume trailing whitespace/newline cleanly
                    while i < n and text[i] in " \t\r\n":
                        i += 1
                    matched = True
                    break
            if matched:
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_zone_fills(text: str) -> str:
    """Remove stale `(filled_polygon ...)` blocks inside `(zone ...)` blocks."""
    out: List[str] = []
    n = len(text)
    i = 0
    tok = "(filled_polygon"
    tlen = len(tok)
    while i < n:
        if text[i] == "(" and text.startswith(tok, i) and (i + tlen < n and text[i + tlen] in " \t\r\n"):
            depth = 0
            in_str = False
            j = i
            while j < n:
                c2 = text[j]
                if in_str:
                    if c2 == "\\" and j + 1 < n:
                        j += 2
                        continue
                    if c2 == '"':
                        in_str = False
                else:
                    if c2 == '"':
                        in_str = True
                    elif c2 == "(":
                        depth += 1
                    elif c2 == ")":
                        depth -= 1
                        if depth == 0:
                            j += 1
                            break
                j += 1
            i = j
            while i < n and text[i] in " \t\r\n":
                i += 1
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def make_unrouted_copy(src_pcb: Path, dst_pcb: Path) -> None:
    """Create a clean unrouted copy preserving footprints, outline, keepouts, zones, and stackup."""
    text = src_pcb.read_text(encoding="utf-8")
    text = _strip_blocks(text, ("(segment", "(arc", "(via"))
    text = _strip_zone_fills(text)
    dst_pcb.parent.mkdir(parents=True, exist_ok=True)
    dst_pcb.write_text(text, encoding="utf-8")
    for ext in (".kicad_pro", ".kicad_dru"):
        cand = src_pcb.with_suffix(ext)
        if cand.exists():
            shutil.copy2(cand, dst_pcb.with_suffix(ext))


def run_drc(kicad_cli: str, pcb_path: Path, drc_json: Path) -> Dict[str, Any]:
    cmd = [
        kicad_cli, "pcb", "drc",
        "--severity-all",
        "--refill-zones",
        "--format", "json",
        "-o", str(drc_json),
        str(pcb_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not drc_json.exists():
        return {"ok": False, "returncode": r.returncode, "stderr": r.stderr[-1500:]}
    data = json.loads(drc_json.read_text(encoding="utf-8"))
    viols = data.get("violations", [])
    unconn = data.get("unconnected_items", [])
    errs = [v for v in viols if v.get("severity") == "error"]
    warns = [v for v in viols if v.get("severity") == "warning"]
    etype: Dict[str, int] = {}
    for e in errs:
        t = str(e.get("type", "unknown"))
        etype[t] = etype.get(t, 0) + 1
    wtype: Dict[str, int] = {}
    for w in warns:
        t = str(w.get("type", "unknown"))
        wtype[t] = wtype.get(t, 0) + 1
    return {
        "ok": len(errs) == 0 and len(unconn) == 0,
        "kicad_version": data.get("kicad_version", "unknown"),
        "error_count": len(errs),
        "unconnected_count": len(unconn),
        "warning_count": len(warns),
        "error_types": etype,
        "warning_types": wtype,
        "sample_errors": [
            {
                "type": e.get("type"),
                "description": e.get("description"),
                "items": [it.get("description") for it in e.get("items", [])[:2]],
            }
            for e in errs[:8]
        ],
        "sample_unconnected": [
            [it.get("description") for it in u.get("items", [])[:2]]
            for u in unconn[:5]
        ],
    }


def _route_with_kelvin(
    tools: Dict[str, Optional[str]],
    unrouted_pcb: Path,
    routed_pcb: Path,
    not_hv: Sequence[str] = (),
    max_seconds: int = 180,
) -> Dict[str, Any]:
    kelvin = tools.get("kelvin_cli")
    kicad_py = tools.get("kicad_python")
    assert kelvin and kicad_py
    if unrouted_pcb.resolve() != routed_pcb.resolve():
        shutil.copy2(unrouted_pcb, routed_pcb)
    for ext in (".kicad_pro", ".kicad_dru"):
        cand = unrouted_pcb.with_suffix(ext)
        if cand.exists() and cand.resolve() != routed_pcb.with_suffix(ext).resolve():
            shutil.copy2(cand, routed_pcb.with_suffix(ext))
    cmd = [kelvin, "pcb", "autoroute", str(routed_pcb), "--shove", "--retry", "--max-seconds", str(max_seconds), "--force"]
    for nn in not_hv:
        cmd += ["--not-hv", nn]
    rk = subprocess.run(cmd, capture_output=True, text=True, timeout=max_seconds + 60)
    fill_code = (
        "import pcbnew\n"
        f"b = pcbnew.LoadBoard({str(routed_pcb)!r})\n"
        "pcbnew.ZONE_FILLER(b).Fill(b.Zones())\n"
        f"pcbnew.SaveBoard({str(routed_pcb)!r}, b)\n"
    )
    subprocess.run([kicad_py, "-c", fill_code], capture_output=True, text=True, timeout=120)
    return {"ok": rk.returncode in (0, 2), "stage": "kelvin", "returncode": rk.returncode}


def _export_dsn_and_route(
    tools: Dict[str, Optional[str]],
    unrouted_pcb: Path,
    routed_pcb: Path,
    work_dir: Path,
    max_passes: int = 50,
    timeout_s: int = 420,
) -> Dict[str, Any]:
    kicad_py = tools["kicad_python"]
    java_bin = tools["java"]
    jar_path = tools["freerouting_jar"]
    assert kicad_py and java_bin and jar_path

    stem = unrouted_pcb.stem.replace("_unrouted", "")
    dsn_path = work_dir / f"{stem}.dsn"
    ses_path = work_dir / f"{stem}.ses"

    # 1. Export Specctra DSN (loads sibling .kicad_pro/.kicad_dru rules automatically)
    export_code = (
        "import pcbnew, sys\n"
        f"b = pcbnew.LoadBoard({str(unrouted_pcb)!r})\n"
        "filler = pcbnew.ZONE_FILLER(b)\n"
        "filler.Fill(b.Zones())\n"
        f"ok = pcbnew.ExportSpecctraDSN(b, {str(dsn_path)!r})\n"
        "sys.exit(0 if ok else 2)\n"
    )
    r1 = subprocess.run([kicad_py, "-c", export_code], capture_output=True, text=True, timeout=120)
    if r1.returncode != 0 or not dsn_path.exists():
        return {"ok": False, "stage": "export_dsn", "stderr": r1.stderr[-1500:], "stdout": r1.stdout[-1000:]}

    # 2. Run FreeRouting headless
    fr_cmd = [
        java_bin, "-Djava.awt.headless=true", "-jar", jar_path,
        "-de", str(dsn_path), "-do", str(ses_path),
        "-mp", str(max_passes),
        "--gui.enabled=false",
    ]
    r2 = subprocess.run(fr_cmd, capture_output=True, text=True, timeout=timeout_s)
    if not ses_path.exists():
        return {
            "ok": False,
            "stage": "freerouting",
            "returncode": r2.returncode,
            "stderr": r2.stderr[-1500:],
            "stdout": r2.stdout[-1500:],
        }

    # 3. Import SES + ZONE_FILLER + SaveBoard
    import_code = (
        "import pcbnew, sys\n"
        f"b = pcbnew.LoadBoard({str(unrouted_pcb)!r})\n"
        f"ok = pcbnew.ImportSpecctraSES(b, {str(ses_path)!r})\n"
        "if not ok: sys.exit(3)\n"
        "filler = pcbnew.ZONE_FILLER(b)\n"
        "filler.Fill(b.Zones())\n"
        f"pcbnew.SaveBoard({str(routed_pcb)!r}, b)\n"
        "print('TRACKS:', len(b.GetTracks()))\n"
    )
    r3 = subprocess.run([kicad_py, "-c", import_code], capture_output=True, text=True, timeout=120)
    if r3.returncode != 0 or not routed_pcb.exists():
        return {"ok": False, "stage": "import_ses", "stderr": r3.stderr[-1500:], "stdout": r3.stdout[-1000:]}

    # Copy rules beside routed_pcb
    for ext in (".kicad_pro", ".kicad_dru"):
        cand = unrouted_pcb.with_suffix(ext)
        if cand.exists() and cand.resolve() != routed_pcb.with_suffix(ext).resolve():
            shutil.copy2(cand, routed_pcb.with_suffix(ext))

    return {"ok": True, "stage": "routed", "tracks_line": r3.stdout.strip().splitlines()[-1] if r3.stdout.strip() else ""}


def _inject_twin_power_vias(kicad_py: str, pcb_path: Path) -> List[str]:
    """Ensure no power net has only 1 via (required by SL-14). Adds DRC-safe twin via adjacent to existing via."""
    audit = pp.audit_postroute_pcb(pcb_path)
    single_nets = audit.get("via_dfm", {}).get("single_via_power_nets", [])
    if not single_nets:
        return []

    code = f"""
import json, math, pcbnew
pcb_path = {str(pcb_path)!r}
target_nets = set({json.dumps(single_nets)})
b = pcbnew.LoadBoard(pcb_path)
tracks = list(b.GetTracks())
existing_vias = [t for t in tracks if isinstance(t, pcbnew.PCB_VIA)]
existing_segs = [t for t in tracks if not isinstance(t, pcbnew.PCB_VIA)]

pads_info = []
for fp in b.GetFootprints():
    for pad in fp.Pads():
        pos = pad.GetPosition()
        sz = pad.GetSize()
        r = max(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)) * 0.5
        pads_info.append((pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), r, pad.GetNetname(), pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH))

def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

keepouts = []
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetDoNotAllowVias():
        keepouts.append(z)

added = []
for v in existing_vias:
    net = v.GetNetname()
    if net not in target_nets or net in added:
        continue
    vx, vy = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
    vd = pcbnew.ToMM(v.GetWidth())
    vdr = pcbnew.ToMM(v.GetDrill())
    net_code = v.GetNetCode()
    top_l, bot_l = v.TopLayer(), v.BottomLayer()
    placed = False
    for dist in (0.95, 1.15, 1.40, 1.70, 2.00):
        for ang_deg in range(0, 360, 15):
            nx = vx + dist * math.cos(math.radians(ang_deg))
            ny = vy + dist * math.sin(math.radians(ang_deg))
            pt = pcbnew.VECTOR2I(pcbnew.FromMM(nx), pcbnew.FromMM(ny))
            # Inside board outline bbox margin
            bb = b.GetBoardEdgesBoundingBox()
            if nx < pcbnew.ToMM(bb.GetLeft()) + 1.0 or nx > pcbnew.ToMM(bb.GetRight()) - 1.0:
                continue
            if ny < pcbnew.ToMM(bb.GetTop()) + 1.0 or ny > pcbnew.ToMM(bb.GetBottom()) - 1.0:
                continue
            # Check keepouts
            if any(z.HitTestInsideZone(pt) for z in keepouts):
                continue
            # Check clearance from pads
            bad = False
            for px, py, pr, pnet, is_npth in pads_info:
                min_d = pr + vd * 0.5 + (0.45 if pnet != net or is_npth else 0.25)
                if math.hypot(nx - px, ny - py) < min_d:
                    bad = True; break
            if bad: continue
            # Check clearance from other vias
            for ov in existing_vias:
                ox, oy = pcbnew.ToMM(ov.GetPosition().x), pcbnew.ToMM(ov.GetPosition().y)
                od = pcbnew.ToMM(ov.GetWidth())
                min_d = 0.5 * (vd + od) + (0.45 if ov.GetNetname() != net else 0.25)
                if math.hypot(nx - ox, ny - oy) < min_d:
                    bad = True; break
            if bad: continue
            # Check clearance from other-net segments
            for sg in existing_segs:
                if sg.GetNetname() == net:
                    continue
                sx1, sy1 = pcbnew.ToMM(sg.GetStart().x), pcbnew.ToMM(sg.GetStart().y)
                sx2, sy2 = pcbnew.ToMM(sg.GetEnd().x), pcbnew.ToMM(sg.GetEnd().y)
                sw = pcbnew.ToMM(sg.GetWidth())
                if seg_dist(nx, ny, sx1, sy1, sx2, sy2) < 0.5 * (vd + sw) + 0.45:
                    bad = True; break
            if bad: continue
            # Add twin via and short stub tracks on layers where original via connects
            nv = pcbnew.PCB_VIA(b)
            nv.SetPosition(pt)
            nv.SetWidth(pcbnew.FromMM(vd))
            nv.SetDrill(pcbnew.FromMM(vdr))
            nv.SetNetCode(net_code)
            nv.SetLayerPair(top_l, bot_l)
            b.Add(nv)
            existing_vias.append(nv)
            # Connect twin via to original via on F.Cu and B.Cu or matching segment layers
            hit_layers = set()
            for sg in existing_segs:
                if sg.GetNetname() != net:
                    continue
                sx1, sy1 = pcbnew.ToMM(sg.GetStart().x), pcbnew.ToMM(sg.GetStart().y)
                sx2, sy2 = pcbnew.ToMM(sg.GetEnd().x), pcbnew.ToMM(sg.GetEnd().y)
                if seg_dist(vx, vy, sx1, sy1, sx2, sy2) < 0.5 * (vd + pcbnew.ToMM(sg.GetWidth())) + 0.1:
                    hit_layers.add(sg.GetLayer())
            if not hit_layers:
                hit_layers = {{pcbnew.F_Cu, pcbnew.B_Cu}}
            for lay in hit_layers:
                tr = pcbnew.PCB_TRACK(b)
                tr.SetStart(v.GetPosition())
                tr.SetEnd(pt)
                tr.SetWidth(pcbnew.FromMM(max(0.25, min(0.45, vd - 0.1))))
                tr.SetLayer(lay)
                tr.SetNetCode(net_code)
                b.Add(tr)
            added.append(net)
            placed = True
            break
        if placed:
            break

if added:
    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcbnew.SaveBoard(pcb_path, b)
print(json.dumps(added))
"""
    r = subprocess.run([kicad_py, "-c", code], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return []
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "[]"
    try:
        return json.loads(last)
    except Exception:
        return []


def process_board(
    tools: Dict[str, Optional[str]],
    rel_pcb: str,
    work_root: Path,
    max_passes: int,
    apply_out: bool,
    timeout_s: int,
) -> Dict[str, Any]:
    src = REPO_ROOT / rel_pcb
    stem = src.stem
    wdir = work_root / stem
    wdir.mkdir(parents=True, exist_ok=True)
    unrouted = wdir / f"{stem}_unrouted.kicad_pcb"
    routed = wdir / f"{stem}.kicad_pcb"
    drc_json = wdir / f"{stem}_drc.json"

    make_unrouted_copy(src, unrouted)
    res_route = _export_dsn_and_route(tools, unrouted, routed, wdir, max_passes=max_passes, timeout_s=timeout_s)
    if not res_route.get("ok"):
        return {"board": rel_pcb, "route": res_route, "drc": None}

    twin_vias = _inject_twin_power_vias(tools["kicad_python"] or "", routed)
    res_drc = run_drc(tools["kicad_cli"] or "", routed, drc_json)
    if apply_out and res_drc.get("ok"):
        shutil.copy2(routed, src)

    return {
        "board": rel_pcb,
        "route": res_route,
        "twin_vias_added": twin_vias,
        "drc": res_drc,
        "copied_to_repo": bool(apply_out and res_drc.get("ok")),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boards", nargs="*", default=None, help="Repo-relative .kicad_pcb paths (default: 7 failing boards)")
    ap.add_argument("--work-dir", type=str, default=None, help="Scratch working directory")
    ap.add_argument("--max-passes", type=int, default=50)
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--apply", action="store_true", help="Copy DRC-clean routed .kicad_pcb back into repo")
    ap.add_argument("--json-out", type=str, default=None)
    args = ap.parse_args(argv)

    tools = kfp.discover_eda_tools()
    missing = [k for k in ("kicad_cli", "kicad_python", "java", "freerouting_jar") if not tools.get(k)]
    if missing:
        print(json.dumps({"ok": False, "missing_tools": missing, "tools": tools}, indent=2))
        return 2

    boards = list(args.boards) if args.boards else list(FAILING_7_BOARDS)
    if args.work_dir:
        work_root = Path(args.work_dir)
        work_root.mkdir(parents=True, exist_ok=True)
    else:
        work_root = Path(tempfile.mkdtemp(prefix="reroute_kicad_"))

    results = []
    for rel in boards:
        print(f"==> Routing {rel} (max_passes={args.max_passes}) ...", flush=True)
        r = process_board(tools, rel, work_root, args.max_passes, args.apply, args.timeout)
        results.append(r)
        drc = r.get("drc") or {}
        print(
            f"    -> ok={drc.get('ok')} err={drc.get('error_count')} "
            f"unconn={drc.get('unconnected_count')} warn={drc.get('warning_count')} "
            f"types={drc.get('error_types')} twin_vias={r.get('twin_vias_added')}",
            flush=True,
        )

    summary = {
        "all_ok": all((r.get("drc") or {}).get("ok") for r in results),
        "work_dir": str(work_root),
        "results": results,
    }
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
