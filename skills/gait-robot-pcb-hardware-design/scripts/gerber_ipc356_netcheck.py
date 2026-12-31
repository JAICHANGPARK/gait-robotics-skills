#!/usr/bin/env python3
"""Independent Gerber/Excellon <-> IPC-D-356 Netlist & Fabrication Checker.

Pure Python 3 standard library imports ONLY at module top-level.
Raster operations (`netcheck`, `render`, `diff`) lazily import numpy, scipy, and Pillow.

Subcommands:
  layers   <release_dir_or_zip>
  netcheck <release_dir_or_zip> --ipc <board.d356> [--px-per-mm 35] [--json]
  render   <release_dir_or_zip> --out <prefix> [--px-per-mm 30] [--json]
  diff     <release_a> <release_b> [--px-per-mm 25] [--json]

Design inspired by studio-edul/pcb-layout-skill (MIT License) with clean-room
support for KiCad 10 X2 attributes, %AMRoundRect* macros, and MixedPlating drill files.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Release I/O & layer classification (pure stdlib)
# ---------------------------------------------------------------------------

ROLE_BY_EXT = {
    ".gtl": ("copper", 1),
    ".gbl": ("copper", 99),
    ".gts": ("mask_top", 0),
    ".gbs": ("mask_bottom", 0),
    ".gto": ("silk_top", 0),
    ".gbo": ("silk_bottom", 0),
    ".gtp": ("paste_top", 0),
    ".gbp": ("paste_bottom", 0),
    ".gko": ("outline", 0),
    ".gm1": ("outline", 0),
    ".gml": ("outline", 0),
    ".gm": ("outline", 0),
}
KICAD_HINTS = (
    ("f_cu", ("copper", 1)),
    ("b_cu", ("copper", 99)),
    ("f_mask", ("mask_top", 0)),
    ("b_mask", ("mask_bottom", 0)),
    ("f_silk", ("silk_top", 0)),
    ("b_silk", ("silk_bottom", 0)),
    ("f_paste", ("paste_top", 0)),
    ("b_paste", ("paste_bottom", 0)),
    ("edge_cuts", ("outline", 0)),
)


def read_release(path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if path.is_file() and path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                nm = Path(info.filename).name
                low = nm.lower()
                if low.endswith((".gbr", ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gtp", ".gbp", ".gm1", ".gko", ".gml", ".drl", ".xln", ".exc")) or re.search(r"\.g(?:p)?\d+$", low):
                    out[nm] = zf.read(info).decode("utf-8", "replace")
    elif path.is_dir():
        for f in sorted(path.iterdir()):
            if f.is_file():
                low = f.name.lower()
                if low.endswith((".gbr", ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gtp", ".gbp", ".gm1", ".gko", ".gml", ".drl", ".xln", ".exc")) or re.search(r"\.g(?:p)?\d+$", low):
                    out[f.name] = f.read_text("utf-8", "replace")
    else:
        raise FileNotFoundError(f"Release path not found: {path}")
    return out


def role_of(name: str, text: str) -> Tuple[Optional[str], Any]:
    low = name.lower()
    head = text[:4000]
    if low.endswith((".drl", ".xln", ".exc")) or re.search(r"^\s*M48\b", head, re.M):
        hl = head.lower()
        if "mixedplating" in hl:
            return "drill", "mixed"
        if "npth" in low or "non_plated" in hl or "nonplated" in hl or "non-plated" in hl:
            return "drill", False
        return "drill", True
    if "%FS" not in head and "FSLA" not in head:
        return None, None
    m = re.search(r"%TF\.FileFunction,([^*]*)\*%", head)
    if m:
        parts = [p.strip().lower() for p in m.group(1).split(",")]
        kind = parts[0]
        if kind == "copper":
            layer_num = int(re.sub(r"\D", "", parts[1]) or "0") if len(parts) > 1 else 0
            side = parts[2] if len(parts) > 2 else ""
            if side == "top":
                return "copper", 1
            if side == "bot":
                return "copper", 99
            return "copper", layer_num or 50
        side = "top" if "top" in parts[1:] else "bottom"
        if kind == "soldermask":
            return f"mask_{side}", 0
        if kind == "legend":
            return f"silk_{side}", 0
        if kind == "paste":
            return f"paste_{side}", 0
        if kind == "profile":
            return "outline", 0
    ext = Path(low).suffix
    if ext in ROLE_BY_EXT:
        return ROLE_BY_EXT[ext]
    mi = re.match(r"^\.g(?:p)?(\d+)$", ext)
    if mi:
        return "copper", 1 + int(mi.group(1))
    mi2 = re.search(r"in(\d+)_cu", low)
    if mi2:
        return "copper", 1 + int(mi2.group(1))
    for hint, res in KICAD_HINTS:
        if hint in low:
            return res
    return None, None


def classify_release(files: Dict[str, str]) -> Dict[str, Any]:
    roles: Dict[str, Any] = {"copper": [], "drill": [], "unknown": []}
    for name, text in files.items():
        r, extra = role_of(name, text)
        if r == "copper":
            roles["copper"].append((int(extra), name))
        elif r == "drill":
            roles["drill"].append((name, extra))
        elif r:
            roles.setdefault(r, name)
        else:
            roles["unknown"].append(name)
    roles["copper"].sort(key=lambda x: (x[0], x[1]))
    required = ["mask_top", "mask_bottom", "outline"]
    missing = [k for k in required if k not in roles]
    if not roles["copper"]:
        missing.append("copper")
    if not roles["drill"]:
        missing.append("drill")
    roles["missing_required"] = missing
    roles["complete"] = len(missing) == 0
    return roles


# ---------------------------------------------------------------------------
# RS-274X Gerber parser (pure stdlib -> geometric primitives in mm)
# ---------------------------------------------------------------------------

_COORD_RE = re.compile(r"([XYIJ])([+-]?\d+)")


def _parse_fmt(text: str) -> Tuple[int, int, str]:
    m = re.search(r"%FS([LT])([AI])X(\d)(\d)Y\d\d\*%", text)
    if not m:
        return 4, 6, "L"
    return int(m.group(3)), int(m.group(4)), m.group(1)


def _decode_coord(raw: str, int_d: int, dec_d: int, zero_mode: str, unit_scale: float) -> float:
    sign = -1.0 if raw.startswith("-") else 1.0
    digits = raw.lstrip("+-")
    if zero_mode == "T":
        digits = digits.ljust(int_d + dec_d, "0")
    val = int(digits) if digits else 0
    return sign * (val / (10 ** dec_d)) * unit_scale


def _parse_macro_defs(text: str) -> Dict[str, List[str]]:
    macros: Dict[str, List[str]] = {}
    for m in re.finditer(r"%AM([^*\s]+)\*(.*?)%", text, re.S):
        name = m.group(1).strip()
        body = [blk.strip() for blk in m.group(2).split("*") if blk.strip() and not blk.strip().startswith("0")]
        macros[name] = body
    return macros


def _eval_expr(expr: str, params: List[float]) -> float:
    s = expr.strip()
    # Replace $N (largest N first)
    for idx in range(len(params), 0, -1):
        s = re.sub(rf"\${idx}(?!\d)", repr(params[idx - 1]), s)
    s = s.replace("x", "*").replace("X", "*")
    if not re.fullmatch(r"[0-9eE+\-*/().\s]+", s):
        return 0.0
    try:
        return float(eval(s, {"__builtins__": {}}, {}))
    except Exception:
        return 0.0


def _macro_primitives(body: List[str], params: List[float], scale: float) -> List[Tuple[str, Any]]:
    prims: List[Tuple[str, Any]] = []
    for line in body:
        if "=" in line:
            # Simple variable assignment $k=expr
            left, right = line.split("=", 1)
            lm = re.match(r"^\$(\d+)$", left.strip())
            if lm:
                k = int(lm.group(1))
                while len(params) < k:
                    params.append(0.0)
                params[k - 1] = _eval_expr(right, params)
            continue
        toks = [t.strip() for t in line.split(",")]
        if not toks or not toks[0].isdigit():
            continue
        code = int(toks[0])
        if code == 1 and len(toks) >= 5:
            exp = int(_eval_expr(toks[1], params))
            dia = _eval_expr(toks[2], params) * scale
            cx = _eval_expr(toks[3], params) * scale
            cy = _eval_expr(toks[4], params) * scale
            if exp == 1:
                prims.append(("circle", (cx, cy, dia)))
        elif code == 4 and len(toks) >= 7:
            exp = int(_eval_expr(toks[1], params))
            nv = int(_eval_expr(toks[2], params))
            if exp == 1 and nv >= 3:
                pts = []
                for i in range(nv):
                    px = _eval_expr(toks[3 + 2 * i], params) * scale
                    py = _eval_expr(toks[4 + 2 * i], params) * scale
                    pts.append((px, py))
                if pts:
                    prims.append(("poly", pts))
        elif code == 20 and len(toks) >= 8:
            exp = int(_eval_expr(toks[1], params))
            w = _eval_expr(toks[2], params) * scale
            x1 = _eval_expr(toks[3], params) * scale
            y1 = _eval_expr(toks[4], params) * scale
            x2 = _eval_expr(toks[5], params) * scale
            y2 = _eval_expr(toks[6], params) * scale
            if exp == 1:
                prims.append(("line", (x1, y1, x2, y2, w)))
        elif code == 21 and len(toks) >= 7:
            exp = int(_eval_expr(toks[1], params))
            w = _eval_expr(toks[2], params) * scale
            h = _eval_expr(toks[3], params) * scale
            cx = _eval_expr(toks[4], params) * scale
            cy = _eval_expr(toks[5], params) * scale
            rot = math.radians(_eval_expr(toks[6], params))
            if exp == 1:
                hw, hh = w * 0.5, h * 0.5
                ca, sa = math.cos(rot), math.sin(rot)
                pts = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
                prims.append(("poly", pts))
    return prims


def parse_gerber(text: str) -> Dict[str, Any]:
    int_d, dec_d, zero_mode = _parse_fmt(text)
    unit_scale = 25.4 if "%MOIN*%" in text else 1.0
    macros = _parse_macro_defs(text)
    apertures: Dict[int, Dict[str, Any]] = {}
    for m in re.finditer(r"%ADD(\d+)([^*,]+)(?:,([^%*]+))?\*%", text):
        code = int(m.group(1))
        atype = m.group(2).strip()
        pstr = (m.group(3) or "").strip()
        raw_params = [float(p) for p in pstr.split("X") if p] if pstr else []
        if atype == "C":
            apertures[code] = {"type": "C", "d": raw_params[0] * unit_scale if raw_params else 0.1}
        elif atype == "R":
            w = raw_params[0] * unit_scale if raw_params else 0.1
            h = raw_params[1] * unit_scale if len(raw_params) > 1 else w
            apertures[code] = {"type": "R", "w": w, "h": h}
        elif atype == "O":
            w = raw_params[0] * unit_scale if raw_params else 0.1
            h = raw_params[1] * unit_scale if len(raw_params) > 1 else w
            apertures[code] = {"type": "O", "w": w, "h": h}
        elif atype == "P":
            d = raw_params[0] * unit_scale if raw_params else 0.1
            n = int(raw_params[1]) if len(raw_params) > 1 else 6
            rot = raw_params[2] if len(raw_params) > 2 else 0.0
            apertures[code] = {"type": "P", "d": d, "n": max(3, n), "rot": rot}
        elif atype in macros:
            apertures[code] = {"type": "M", "prims": _macro_primitives(macros[atype], list(raw_params), unit_scale)}
        else:
            d = raw_params[0] * unit_scale if raw_params else 0.1
            apertures[code] = {"type": "C", "d": d}

    # Remove %...% parameter blocks for drawing command scan, keeping %LPD% / %LPC% markers
    cleaned = re.sub(
        r"%[^%]*%",
        lambda mo: " __LPD__* " if mo.group(0).startswith("%LPD") else (" __LPC__* " if mo.group(0).startswith("%LPC") else ""),
        text,
    )
    ops: List[Tuple[str, bool, Any]] = []
    warnings: List[str] = []
    if "%IPNEG" in text:
        warnings.append("negative_image_not_supported")
    if "%SR" in text:
        warnings.append("step_and_repeat_not_supported")

    dark = True
    cur_ap = 10
    x = y = 0.0
    interp = 1  # 1=lin, 2=cw, 3=ccw
    in_region = False
    cur_poly: List[Tuple[float, float]] = []

    def _emit_arc(x0: float, y0: float, x1: float, y1: float, i_off: float, j_off: float, cw: bool, ap_info: Dict[str, Any]) -> None:
        cx, cy = x0 + i_off, y0 + j_off
        r = math.hypot(x0 - cx, y0 - cy)
        a0 = math.atan2(y0 - cy, x0 - cx)
        a1 = math.atan2(y1 - cy, x1 - cx)
        if cw:
            da = a0 - a1
            if da <= 0:
                da += 2 * math.pi
            n = max(6, int(math.ceil(da / (math.pi / 16))))
            pts = [(cx + r * math.cos(a0 - da * k / n), cy + r * math.sin(a0 - da * k / n)) for k in range(n + 1)]
        else:
            da = a1 - a0
            if da <= 0:
                da += 2 * math.pi
            n = max(6, int(math.ceil(da / (math.pi / 16))))
            pts = [(cx + r * math.cos(a0 + da * k / n), cy + r * math.sin(a0 + da * k / n)) for k in range(n + 1)]
        if in_region:
            cur_poly.extend(pts[1:])
        else:
            w = ap_info.get("d", max(ap_info.get("w", 0.1), ap_info.get("h", 0.1)))
            ops.append(("polyline", dark, (pts, w)))

    for raw_cmd in cleaned.split("*"):
        cmd = raw_cmd.strip()
        if not cmd or cmd.startswith("G04"):
            continue
        if cmd == "__LPD__":
            dark = True
            continue
        if cmd == "__LPC__":
            dark = False
            continue
        if cmd == "M02":
            break
        if cmd.startswith("G36"):
            in_region = True
            cur_poly = []
            continue
        if cmd.startswith("G37"):
            if len(cur_poly) >= 3:
                ops.append(("region", dark, cur_poly))
            cur_poly = []
            in_region = False
            continue
        # Strip leading G-code prefixes
        while cmd.startswith("G"):
            gm = re.match(r"^G(\d+)(.*)$", cmd)
            if not gm:
                break
            gcode = int(gm.group(1))
            if gcode in (1, 2, 3):
                interp = gcode
            cmd = gm.group(2).strip()
            if not cmd:
                break
        if not cmd:
            continue
        am = re.match(r"^D(\d+)$", cmd)
        if am:
            code = int(am.group(1))
            if code >= 10:
                cur_ap = code
            continue
        dm = re.search(r"D0?([123])$", cmd)
        if not dm and not _COORD_RE.search(cmd):
            continue
        dcode = int(dm.group(1)) if dm else 1
        nx, ny = x, y
        i_off = j_off = 0.0
        for cm in _COORD_RE.finditer(cmd):
            ax, val = cm.group(1), cm.group(2)
            dv = _decode_coord(val, int_d, dec_d, zero_mode, unit_scale)
            if ax == "X":
                nx = dv
            elif ax == "Y":
                ny = dv
            elif ax == "I":
                i_off = dv
            elif ax == "J":
                j_off = dv
        ap = apertures.get(cur_ap, {"type": "C", "d": 0.1})
        if dcode == 2:
            if in_region:
                if len(cur_poly) >= 3:
                    ops.append(("region", dark, cur_poly))
                cur_poly = [(nx, ny)]
            x, y = nx, ny
        elif dcode == 1:
            if in_region:
                if interp in (2, 3) and (i_off != 0.0 or j_off != 0.0):
                    _emit_arc(x, y, nx, ny, i_off, j_off, interp == 2, ap)
                else:
                    if not cur_poly:
                        cur_poly.append((x, y))
                    cur_poly.append((nx, ny))
            else:
                if interp in (2, 3) and (i_off != 0.0 or j_off != 0.0):
                    _emit_arc(x, y, nx, ny, i_off, j_off, interp == 2, ap)
                else:
                    w = ap.get("d", max(ap.get("w", 0.1), ap.get("h", 0.1)))
                    ops.append(("line", dark, (x, y, nx, ny, w)))
            x, y = nx, ny
        elif dcode == 3:
            ops.append(("flash", dark, (nx, ny, ap)))
            x, y = nx, ny

    # Compute bounding box
    xs: List[float] = []
    ys: List[float] = []
    for kind, _dk, data in ops:
        if kind == "line":
            x0, y0, x1, y1, w = data
            r = w * 0.5
            xs.extend((x0 - r, x1 + r, x0 + r, x1 - r))
            ys.extend((y0 - r, y1 + r, y0 + r, y1 - r))
        elif kind == "polyline":
            pts, w = data
            r = w * 0.5
            for px, py in pts:
                xs.extend((px - r, px + r))
                ys.extend((py - r, py + r))
        elif kind == "region":
            for px, py in data:
                xs.append(px)
                ys.append(py)
        elif kind == "flash":
            fx, fy, ap = data
            pad = max(ap.get("d", 0.2), ap.get("w", 0.2), ap.get("h", 0.2)) * 0.6
            xs.extend((fx - pad, fx + pad))
            ys.extend((fy - pad, fy + pad))
    bbox = (min(xs), min(ys), max(xs), max(ys)) if xs else (0.0, 0.0, 1.0, 1.0)
    return {"ops": ops, "bbox": bbox, "warnings": warnings}


# ---------------------------------------------------------------------------
# Excellon drill parser (pure stdlib; handles KiCad 10 MixedPlating)
# ---------------------------------------------------------------------------

def parse_excellon(text: str, default_plated: Any = True) -> List[Dict[str, Any]]:
    unit_scale = 1.0
    tools: Dict[str, Tuple[float, bool]] = {}
    hits: List[Dict[str, Any]] = []
    next_plated = True if default_plated in (True, "mixed") else False
    cur_tool: Optional[str] = None
    in_header = False
    x = y = 0.0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(";"):
            low = line.lower()
            if "nonplated" in low or "npth" in low:
                next_plated = False
            elif "plated" in low or "pth" in low:
                next_plated = True
            continue
        if line == "M48":
            in_header = True
            continue
        if line == "%":
            in_header = False
            continue
        if "INCH" in line.upper():
            unit_scale = 25.4
            continue
        if "METRIC" in line.upper():
            unit_scale = 1.0
            continue
        if in_header:
            tm = re.match(r"^(T\d+)C([0-9.]+)", line)
            if tm:
                pl = next_plated if default_plated == "mixed" else bool(default_plated)
                tools[tm.group(1)] = (float(tm.group(2)) * unit_scale, pl)
            continue
        if line in ("M30", "M00"):
            break
        tsel = re.match(r"^(T\d+)$", line)
        if tsel:
            cur_tool = tsel.group(1)
            continue
        if "G85" in line:
            sm = re.match(r"^X([+-]?[0-9.]+)Y([+-]?[0-9.]+)G85X([+-]?[0-9.]+)Y([+-]?[0-9.]+)", line)
            if sm and cur_tool in tools:
                dia, pl = tools[cur_tool]
                x1, y1, x2, y2 = (float(sm.group(i)) * unit_scale for i in range(1, 5))
                steps = max(2, int(math.ceil(math.hypot(x2 - x1, y2 - y1) / 0.15)))
                for k in range(steps + 1):
                    t = k / steps
                    hits.append({"x": x1 + (x2 - x1) * t, "y": y1 + (y2 - y1) * t, "d": dia, "plated": pl})
                x, y = x2, y2
            continue
        cm = re.match(r"^(?:X([+-]?[0-9.]+))?(?:Y([+-]?[0-9.]+))?$", line)
        if cm and (cm.group(1) is not None or cm.group(2) is not None):
            if cm.group(1) is not None:
                x = float(cm.group(1)) * unit_scale
            if cm.group(2) is not None:
                y = float(cm.group(2)) * unit_scale
            if cur_tool in tools:
                dia, pl = tools[cur_tool]
                hits.append({"x": x, "y": y, "d": dia, "plated": pl})
    return hits


# ---------------------------------------------------------------------------
# IPC-D-356 netlist parser (pure stdlib; supports KiCad 10 CUST 0 / IN / MM)
# ---------------------------------------------------------------------------

def parse_ipc356(text: str) -> List[Dict[str, Any]]:
    unit_scale = 0.00254  # Default CUST 0 = 0.0001 in = 0.00254 mm
    records: List[Dict[str, Any]] = []
    for raw in text.splitlines():
        if raw.startswith("P"):
            up = raw.upper()
            if "UNITS" in up:
                if "CUST 1" in up or "MM" in up:
                    unit_scale = 0.001
                else:
                    unit_scale = 0.00254
            continue
        if len(raw) < 55:
            continue
        code = raw[0:3]
        if code not in ("317", "327", "367"):
            continue
        net = raw[3:17].strip()
        if not net or net.upper() == "N/C":
            continue
        ref = raw[20:26].strip()
        pin = raw[27:31].strip()
        am = re.search(r"A(\d{2})X([+-]\d+)Y([+-]\d+)", raw)
        if not am:
            continue
        access = int(am.group(1))
        x = int(am.group(2)) * unit_scale
        y = int(am.group(3)) * unit_scale
        is_tht = (code in ("317", "367")) or (access == 0)
        dm = re.search(r"D(\d{4})", raw[31:41])
        drill_mm = int(dm.group(1)) * unit_scale if dm else 0.0
        records.append({
            "net": net,
            "ref": ref,
            "pin": pin,
            "code": code,
            "access": access,
            "x": x,
            "y": y,
            "is_tht": is_tht,
            "drill_mm": drill_mm,
        })
    return records


# ---------------------------------------------------------------------------
# Lazy-imported raster engine (numpy + scipy + Pillow)
# ---------------------------------------------------------------------------

def _rasterize_ops(parsed: Dict[str, Any], bbox: Tuple[float, float, float, float], px_per_mm: float):
    import numpy as np
    from PIL import Image, ImageDraw

    min_x, min_y, max_x, max_y = bbox
    w = max(8, int(math.ceil((max_x - min_x) * px_per_mm)) + 1)
    h = max(8, int(math.ceil((max_y - min_y) * px_per_mm)) + 1)
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)

    def _p(px: float, py: float) -> Tuple[float, float]:
        return ((px - min_x) * px_per_mm, (max_y - py) * px_per_mm)

    def _draw_poly(pts: List[Tuple[float, float]], col: int) -> None:
        if len(pts) >= 3:
            draw.polygon([_p(px, py) for px, py in pts], fill=col)

    def _draw_thick_seg(x0: float, y0: float, x1: float, y1: float, dia: float, col: int) -> None:
        pw = max(1, int(round(dia * px_per_mm)))
        p0, p1 = _p(x0, y0), _p(x1, y1)
        draw.line([p0, p1], fill=col, width=pw)
        r = max(0.0, dia * 0.5 * px_per_mm - 0.5)
        if r > 0:
            draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=col)
            draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)

    def _draw_flash(fx: float, fy: float, ap: Dict[str, Any], col: int) -> None:
        t = ap["type"]
        if t == "C":
            r = max(0.0, ap["d"] * 0.5 * px_per_mm - 0.5)
            cx, cy = _p(fx, fy)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        elif t == "R":
            hw, hh = ap["w"] * 0.5, ap["h"] * 0.5
            p0, p1 = _p(fx - hw, fy + hh), _p(fx + hw, fy - hh)
            draw.rectangle([min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])], fill=col)
        elif t == "O":
            ow, oh = ap["w"], ap["h"]
            if ow >= oh:
                d = (ow - oh) * 0.5
                _draw_thick_seg(fx - d, fy, fx + d, fy, oh, col)
            else:
                d = (oh - ow) * 0.5
                _draw_thick_seg(fx, fy - d, fx, fy + d, ow, col)
        elif t == "P":
            r = ap["d"] * 0.5
            n = ap["n"]
            rot = math.radians(ap.get("rot", 0.0))
            pts = [(fx + r * math.cos(rot + 2 * math.pi * k / n), fy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]
            _draw_poly(pts, col)
        elif t == "M":
            for pkind, pdata in ap.get("prims", []):
                if pkind == "circle":
                    cx, cy, dia = pdata
                    r = max(0.0, dia * 0.5 * px_per_mm - 0.5)
                    px_, py_ = _p(fx + cx, fy + cy)
                    draw.ellipse([px_ - r, py_ - r, px_ + r, py_ + r], fill=col)
                elif pkind == "poly":
                    _draw_poly([(fx + px_, fy + py_) for px_, py_ in pdata], col)
                elif pkind == "line":
                    x1, y1, x2, y2, lw = pdata
                    _draw_thick_seg(fx + x1, fy + y1, fx + x2, fy + y2, lw, col)

    for kind, dark, data in parsed["ops"]:
        col = 255 if dark else 0
        if kind == "line":
            _draw_thick_seg(*data, col)
        elif kind == "polyline":
            pts, lw = data
            for i in range(len(pts) - 1):
                _draw_thick_seg(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], lw, col)
        elif kind == "region":
            _draw_poly(data, col)
        elif kind == "flash":
            _draw_flash(*data, col)
    return np.asarray(img) > 127


def _union_bbox(bboxes: List[Tuple[float, float, float, float]], pad_mm: float = 0.5) -> Tuple[float, float, float, float]:
    return (
        min(b[0] for b in bboxes) - pad_mm,
        min(b[1] for b in bboxes) - pad_mm,
        max(b[2] for b in bboxes) + pad_mm,
        max(b[3] for b in bboxes) + pad_mm,
    )


def run_netcheck(release_path: Path, ipc_path: Path, px_per_mm: float = 35.0) -> Dict[str, Any]:
    import numpy as np
    from scipy import ndimage

    files = read_release(release_path)
    roles = classify_release(files)
    if not roles["copper"]:
        return {"ok": False, "error": "No copper layers found", "shorts": [], "opens": [], "undrilled": [], "no_copper": []}

    parsed_cu = [(order, name, parse_gerber(files[name])) for order, name in roles["copper"]]
    all_hits: List[Dict[str, Any]] = []
    for dname, pl in roles["drill"]:
        all_hits.extend(parse_excellon(files[dname], pl))
    pth_hits = [h for h in all_hits if h["plated"]]

    ipc_pts = parse_ipc356(ipc_path.read_text("utf-8", "replace"))
    bboxes = [pc[2]["bbox"] for pc in parsed_cu]
    if "outline" in roles:
        bboxes.append(parse_gerber(files[roles["outline"]])["bbox"])
    bbox = _union_bbox(bboxes, pad_mm=0.6)
    min_x, min_y, max_x, max_y = bbox

    # Rasterize & label each copper layer
    layers_lbl = []
    offsets: List[int] = []
    next_id = 1
    warnings: List[str] = []
    for order, name, pdata in parsed_cu:
        warnings.extend(pdata["warnings"])
        mask = _rasterize_ops(pdata, bbox, px_per_mm)
        # 4-connected labeling avoids false diagonal corner merges across tight QFN/LQFP gaps
        lbl, nfeat = ndimage.label(mask)
        layers_lbl.append((order, name, lbl, nfeat))
        offsets.append(next_id)
        next_id += nfeat

    parent = list(range(next_id))

    def _find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def _union(a: int, b: int) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb] = ra

    h, w = layers_lbl[0][2].shape
    # Stitch layers across plated-through drill hits using EXACT circular hole center (never square antipad!)
    for hit in pth_hits:
        px = int(round((hit["x"] - min_x) * px_per_mm))
        py = int(round((max_y - hit["y"]) * px_per_mm))
        r_mm = max(0.05, hit["d"] * 0.5 - 0.02)
        r = max(1, int(round(r_mm * px_per_mm)))
        x0, x1 = max(0, px - r), min(w, px + r + 1)
        y0, y1 = max(0, py - r), min(h, py + r + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        cmask = (xx - px) ** 2 + (yy - py) ** 2 <= r * r
        first_gid: Optional[int] = None
        for idx, (_ord, _nm, lbl, _nf) in enumerate(layers_lbl):
            patch = lbl[y0:y1, x0:x1]
            nz = patch[cmask & (patch > 0)]
            if nz.size == 0:
                continue
            vals = np.unique(nz)
            for v in vals:
                gid = offsets[idx] + int(v) - 1
                if first_gid is None:
                    first_gid = gid
                else:
                    _union(first_gid, gid)

    # Spatial index for PTH drill hits (fast 0.25 mm lookup)
    cell = 0.5
    pth_grid: Dict[Tuple[int, int], List[Tuple[float, float]]] = defaultdict(list)
    for hit in pth_hits:
        pth_grid[(int(math.floor(hit["x"] / cell)), int(math.floor(hit["y"] / cell)))].append((hit["x"], hit["y"]))

    def _has_pth(hx: float, hy: float, tol: float = 0.25) -> bool:
        cx, cy = int(math.floor(hx / cell)), int(math.floor(hy / cell))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for tx, ty in pth_grid.get((cx + dx, cy + dy), ()):
                    if math.hypot(hx - tx, hy - ty) <= tol:
                        return True
        return False

    # Official IPC-D-356A uses sequential 1-based layer numbers: A01=Top, A0N=Bottom on N-layer board!
    order_to_idx = {i + 1: i for i in range(len(layers_lbl))}
    top_idx = 0
    bot_idx = len(layers_lbl) - 1
    comp_nets: Dict[int, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))
    net_comps: Dict[str, Dict[int, List[str]]] = defaultdict(lambda: defaultdict(list))
    no_copper: List[Dict[str, Any]] = []
    undrilled: List[Dict[str, Any]] = []

    for rec in ipc_pts:
        tag = f"{rec['ref']}-{rec['pin']}"
        if rec["is_tht"] and not _has_pth(rec["x"], rec["y"], tol=0.25):
            undrilled.append({"net": rec["net"], "pin": tag, "x_mm": round(rec["x"], 3), "y_mm": round(rec["y"], 3)})
        px = int(round((rec["x"] - min_x) * px_per_mm))
        py = int(round((max_y - rec["y"]) * px_per_mm))
        if rec["access"] == 0:
            tgt_idxs = [top_idx, bot_idx]
        elif rec["access"] in order_to_idx:
            tgt_idxs = [order_to_idx[rec["access"]]]
        else:
            tgt_idxs = [top_idx, bot_idx]

        found_gids = set()
        r = max(0, int(round(0.03 * px_per_mm)))
        x0, x1 = max(0, px - r), min(w, px + r + 1)
        y0, y1 = max(0, py - r), min(h, py + r + 1)
        if x0 < x1 and y0 < y1:
            for tidx in tgt_idxs:
                patch = layers_lbl[tidx][2][y0:y1, x0:x1]
                nz = patch[patch > 0]
                if nz.size > 0:
                    # Pick the single most common copper region right at the pad center
                    vals, counts = np.unique(nz, return_counts=True)
                    best_v = int(vals[int(np.argmax(counts))])
                    found_gids.add(_find(offsets[tidx] + best_v - 1))
        if not found_gids:
            no_copper.append({"net": rec["net"], "pin": tag, "x_mm": round(rec["x"], 3), "y_mm": round(rec["y"], 3)})
            continue
        for gid in found_gids:
            comp_nets[gid][rec["net"]].append(tag)
            net_comps[rec["net"]][gid].append(tag)

    shorts = []
    for gid, nmap in comp_nets.items():
        if len(nmap) > 1:
            shorts.append({
                "nets": sorted(nmap.keys()),
                "pins_by_net": {k: sorted(set(v))[:6] for k, v in sorted(nmap.items())},
            })

    opens = []
    for net, cmap in net_comps.items():
        if len(cmap) > 1:
            groups = [sorted(set(pins))[:5] for pins in cmap.values()]
            opens.append({"net": net, "islands": len(cmap), "groups": groups})

    ok = not (shorts or opens or undrilled or no_copper)
    return {
        "ok": ok,
        "copper_layers": len(layers_lbl),
        "pth_drill_hits": len(pth_hits),
        "ipc_points": len(ipc_pts),
        "nets_checked": len(net_comps),
        "shorts_count": len(shorts),
        "opens_count": len(opens),
        "undrilled_count": len(undrilled),
        "no_copper_count": len(no_copper),
        "shorts": shorts[:20],
        "opens": opens[:20],
        "undrilled": undrilled[:20],
        "no_copper": no_copper[:20],
        "warnings": sorted(set(warnings)),
    }


def run_render_audit(release_path: Path, out_prefix: Optional[Path] = None, px_per_mm: float = 30.0) -> Dict[str, Any]:
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    files = read_release(release_path)
    roles = classify_release(files)
    bboxes = []
    parsed_map: Dict[str, Any] = {}
    for key in ("outline", "mask_top", "mask_bottom", "silk_top", "silk_bottom"):
        if key in roles:
            p = parse_gerber(files[roles[key]])
            parsed_map[key] = p
            bboxes.append(p["bbox"])
    top_cu = next((nm for ord_, nm in roles["copper"] if ord_ == 1), None)
    bot_cu = next((nm for ord_, nm in roles["copper"] if ord_ == 99), None)
    if top_cu:
        parsed_map["cu_top"] = parse_gerber(files[top_cu])
        bboxes.append(parsed_map["cu_top"]["bbox"])
    if bot_cu:
        parsed_map["cu_bot"] = parse_gerber(files[bot_cu])
        bboxes.append(parsed_map["cu_bot"]["bbox"])
    bbox = _union_bbox(bboxes, pad_mm=1.0)

    out_mask = _rasterize_ops(parsed_map["outline"], bbox, px_per_mm) if "outline" in parsed_map else None
    board_area = ndimage.binary_fill_holes(out_mask) if out_mask is not None else None
    if board_area is not None and int(board_area.sum()) < int(out_mask.sum()) * 2:
        # Fallback to bounding rectangle of outline if stroke has tiny gap
        ys, xs = np.where(out_mask)
        if ys.size:
            board_area = np.zeros_like(out_mask)
            board_area[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True

    res: Dict[str, Any] = {"ok": True, "sides": {}}
    px_area_mm2 = 1.0 / (px_per_mm * px_per_mm)
    for side, sk, mk, ck in (("top", "silk_top", "mask_top", "cu_top"), ("bottom", "silk_bottom", "mask_bottom", "cu_bot")):
        silk = _rasterize_ops(parsed_map[sk], bbox, px_per_mm) if sk in parsed_map else None
        mask_open = _rasterize_ops(parsed_map[mk], bbox, px_per_mm) if mk in parsed_map else None
        cu = _rasterize_ops(parsed_map[ck], bbox, px_per_mm) if ck in parsed_map else None
        silk_on_pad_px = int((silk & mask_open).sum()) if (silk is not None and mask_open is not None) else 0
        silk_outside_px = int((silk & (~board_area)).sum()) if (silk is not None and board_area is not None) else 0
        res["sides"][side] = {
            "silk_on_pad_mm2": round(silk_on_pad_px * px_area_mm2, 3),
            "silk_outside_outline_mm2": round(silk_outside_px * px_area_mm2, 3),
        }
        if out_prefix is not None and (cu is not None or silk is not None):
            h, w = (cu if cu is not None else silk).shape
            rgb = np.full((h, w, 3), (20, 26, 22), dtype=np.uint8)
            if board_area is not None:
                rgb[board_area] = (18, 44, 28)
            if cu is not None:
                rgb[cu] = (46, 130, 82)
            if mask_open is not None:
                rgb[mask_open] = (204, 174, 92)
            if silk is not None:
                rgb[silk] = (242, 245, 248)
            if out_mask is not None:
                rgb[out_mask] = (255, 220, 60)
            out_p = Path(f"{out_prefix}_{side}.png")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgb).save(out_p)
    return res


def run_diff(rel_a: Path, rel_b: Path, px_per_mm: float = 25.0) -> Dict[str, Any]:
    import numpy as np

    fa, fb = read_release(rel_a), read_release(rel_b)
    ra, rb = classify_release(fa), classify_release(fb)
    map_a = {f"cu_{o}": nm for o, nm in ra["copper"]}
    map_b = {f"cu_{o}": nm for o, nm in rb["copper"]}
    for k in ("mask_top", "mask_bottom", "silk_top", "silk_bottom", "outline"):
        if k in ra:
            map_a[k] = ra[k]
        if k in rb:
            map_b[k] = rb[k]
    keys = sorted(set(map_a) | set(map_b))
    px_area_mm2 = 1.0 / (px_per_mm * px_per_mm)
    changes: Dict[str, Any] = {}
    for k in keys:
        if k not in map_a or k not in map_b:
            changes[k] = {"status": "added_or_removed", "changed_mm2": -1.0}
            continue
        pa, pb = parse_gerber(fa[map_a[k]]), parse_gerber(fb[map_b[k]])
        bbox = _union_bbox([pa["bbox"], pb["bbox"]], pad_mm=0.5)
        ma = _rasterize_ops(pa, bbox, px_per_mm)
        mb = _rasterize_ops(pb, bbox, px_per_mm)
        diff_px = int((ma ^ mb).sum())
        changes[k] = {"status": "changed" if diff_px else "identical", "changed_pixels": diff_px, "changed_mm2": round(diff_px * px_area_mm2, 3)}
    return {"identical": all(v["status"] == "identical" for v in changes.values()), "layers": changes}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Independent Gerber/Excellon <-> IPC-D-356 verifier")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lay = sub.add_parser("layers", help="Classify fabrication layers")
    p_lay.add_argument("release")

    p_net = sub.add_parser("netcheck", help="Check copper + plated drills vs IPC-D-356")
    p_net.add_argument("release")
    p_net.add_argument("--ipc", required=True)
    p_net.add_argument("--px-per-mm", type=float, default=35.0)

    p_ren = sub.add_parser("render", help="Check silk-on-pad / outside-outline & optional preview PNGs")
    p_ren.add_argument("release")
    p_ren.add_argument("--out", default=None)
    p_ren.add_argument("--px-per-mm", type=float, default=30.0)

    p_dif = sub.add_parser("diff", help="Per-layer raster diff between two releases")
    p_dif.add_argument("release_a")
    p_dif.add_argument("release_b")
    p_dif.add_argument("--px-per-mm", type=float, default=25.0)

    args = ap.parse_args(argv)
    if args.cmd == "layers":
        res = classify_release(read_release(Path(args.release)))
        print(json.dumps(res, indent=2))
        return 0 if res["complete"] else 1
    if args.cmd == "netcheck":
        res = run_netcheck(Path(args.release), Path(args.ipc), px_per_mm=args.px_per_mm)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "render":
        out_p = Path(args.out) if args.out else None
        res = run_render_audit(Path(args.release), out_prefix=out_p, px_per_mm=args.px_per_mm)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "diff":
        res = run_diff(Path(args.release_a), Path(args.release_b), px_per_mm=args.px_per_mm)
        print(json.dumps(res, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
