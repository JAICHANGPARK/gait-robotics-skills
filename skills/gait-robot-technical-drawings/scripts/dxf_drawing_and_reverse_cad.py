#!/usr/bin/env python3
"""2D DXF visual reading, dimension cross-check, editable dimensioned DXF export & Before/After QA.

Provides a clean Build123d + ezdxf workflow for:
  1. `dump-dims`: extract all DIMENSION entities (layer, kind, callout text, measured mm)
     from supplier 2D DXF drawings to cross-check visually read numbers.
  2. `render-dxf`: render any DXF onto a crisp white background with monochrome black lines
     for multimodal visual inspection.
  3. `export-dxf`: project a 3D B-Rep .STEP solid via build123d HLR into Front/Top/Side
     views on an editable ISO landscape DXF sheet (`Visible`, `Hidden`, `Center`,
     `Dimension`, `Frame` layers + real DIMENSION entities + title block) plus PNG preview.
  4. `before-after`: stitch two rendered views side-by-side for natural-language CAD edits.

All top-level imports are strictly Python 3 standard library. Optional third-party packages
(`build123d`, `ezdxf`, `PIL`, `matplotlib`) are lazy-imported inside functions.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

DIM_KIND_MAP = {
    0x0: "linear",
    0x1: "aligned",
    0x2: "angular",
    0x3: "diameter",
    0x4: "radius",
    0x5: "ordinate",
    0x6: "arc_length",
}

PAPER_MM = {
    "A4": (297.0, 210.0),
    "A3": (420.0, 297.0),
    "A2": (594.0, 420.0),
}


def decode_dxf_dimtype(raw_int: int) -> str:
    """Decode the low nibble of a DXF DIMENSION group-70 bitfield."""
    return DIM_KIND_MAP.get(int(raw_int) & 0x0F, f"type{int(raw_int) & 0x0F}")


def parse_ascii_dxf_dimensions(dxf_path: pathlib.Path) -> List[Dict[str, Any]]:
    """Pure-stdlib fallback parser for ASCII DXF DIMENSION entities."""
    if not dxf_path.exists():
        raise FileNotFoundError(f"DXF file not found: {dxf_path}")
    lines = [ln.rstrip("\r\n") for ln in dxf_path.read_text(encoding="utf-8", errors="replace").splitlines()]
    if len(lines) < 4 or "EOF" not in lines:
        raise ValueError(f"Malformed or truncated ASCII DXF: {dxf_path}")

    dims: List[Dict[str, Any]] = []
    in_entities = False
    cur: Optional[Dict[str, Any]] = None

    def _flush() -> None:
        nonlocal cur
        if cur is not None:
            dims.append({
                "layer": cur.get("layer", "0"),
                "kind": decode_dxf_dimtype(int(cur.get("dimtype", 0))),
                "text": cur.get("text", ""),
                "measured_mm": float(cur["measured"]) if "measured" in cur else None,
            })
            cur = None

    i = 0
    while i + 1 < len(lines):
        code = lines[i].strip()
        val = lines[i + 1].strip()
        i += 2
        if code == "2" and val == "ENTITIES":
            in_entities = True
            continue
        if in_entities and code == "0" and val == "ENDSEC":
            _flush()
            in_entities = False
            continue
        if not in_entities:
            continue
        if code == "0":
            _flush()
            if val == "DIMENSION":
                cur = {"layer": "0", "dimtype": 0, "text": ""}
        elif cur is not None:
            if code == "8":
                cur["layer"] = val
            elif code == "70":
                try:
                    cur["dimtype"] = int(val)
                except ValueError:
                    cur["dimtype"] = 0
            elif code == "1":
                cur["text"] = val
            elif code == "42":
                try:
                    cur["measured"] = float(val)
                except ValueError:
                    pass
    _flush()
    return dims


def dump_dxf_dimensions(dxf_path: pathlib.Path, use_ezdxf: bool = True) -> List[Dict[str, Any]]:
    """Extract all DIMENSION entities using ezdxf when available, else stdlib ASCII parser."""
    if not dxf_path.exists():
        raise FileNotFoundError(f"DXF file not found: {dxf_path}")
    if use_ezdxf:
        try:
            import ezdxf  # lazy import

            doc = ezdxf.readfile(str(dxf_path))
            rows: List[Dict[str, Any]] = []
            for ent in doc.modelspace():
                if ent.dxftype() != "DIMENSION":
                    continue
                base = int(ent.dxf.dimtype)
                measured: Optional[float] = None
                try:
                    m_val = float(ent.get_measurement())
                    measured = round(m_val, 3)
                except Exception:
                    am = getattr(ent.dxf, "actual_measurement", None)
                    if am is not None:
                        measured = round(float(am), 3)
                rows.append({
                    "layer": str(ent.dxf.layer),
                    "kind": decode_dxf_dimtype(base),
                    "text": str(ent.dxf.text or ""),
                    "measured_mm": measured,
                })
            rows.sort(key=lambda r: (r["layer"], r["measured_mm"] if r["measured_mm"] is not None else -1.0))
            return rows
        except ImportError:
            pass
    return parse_ascii_dxf_dimensions(dxf_path)


def render_dxf_to_png(dxf_path: pathlib.Path, out_png: pathlib.Path, dpi: int = 220) -> pathlib.Path:
    """Render any DXF to a crisp white-background monochrome PNG for visual reading."""
    import ezdxf
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()
    fig = plt.figure(figsize=(11.69, 8.27), dpi=dpi)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")
    cfg = Configuration(
        background_policy=BackgroundPolicy.WHITE,
        color_policy=ColorPolicy.BLACK,
    )
    ctx = RenderContext(doc)
    backend = MatplotlibBackend(ax)
    Frontend(ctx, backend, config=cfg).draw_layout(msp, finalize=True)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_png), dpi=dpi, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return out_png


def _project_edges_2d(model: Any, origin: Tuple[float, float, float], up: Tuple[float, float, float]):
    from build123d import Pos, Compound

    vis, hid = model.project_to_viewport(origin, up, look_at=(0, 0, 0))
    return vis, hid, (Pos, Compound)


def export_dimensioned_dxf(
    step_path: pathlib.Path,
    out_base: pathlib.Path,
    drawing_no: str,
    title: str,
    material: str = "Al7075-T6",
    qty: int = 1,
    paper: str = "A3",
    dpi: int = 200,
) -> Dict[str, Any]:
    """Convert a 3D B-Rep .STEP solid into an editable dimensioned DXF + monochrome PNG preview."""
    import ezdxf
    from build123d import ExportDXF, Pos, Unit, import_step, scale

    pw, ph = PAPER_MM.get(paper.upper(), PAPER_MM["A3"])
    ml, mr, mt, mb = 20.0, 10.0, 10.0, 10.0
    ix0, iy0, ix1, iy1 = ml, mb, pw - mr, ph - mt

    part = import_step(str(step_path))
    bb = part.bounding_box()
    cx, cy, cz = bb.center().X, bb.center().Y, bb.center().Z
    dx, dy, dz = float(bb.size.X), float(bb.size.Y), float(bb.size.Z)
    model = Pos(-cx, -cy, -cz) * part

    # Auto-fit scale so Front (dx x dz), Top (dx x dy), Right Side (dy x dz), and Isometric 3/4 view fill A3 cleanly
    gap = 40.0
    iso_est = max(dx, dy, dz) * 1.15
    usable_w = (ix1 - ix0) * 0.78
    usable_h = (iy1 - iy0) * 0.70
    sc_w = usable_w / max(dx + max(dy, iso_est * 0.85) + 45.0, 1.0)
    sc_h = usable_h / max(dz + max(dy, iso_est * 0.75) + 45.0, 1.0)
    sc = min(1.0, max(0.05, min(sc_w, sc_h)))
    for std_sc in (1.0, 0.8, 0.75, 0.5, 0.4, 0.33, 0.25, 0.2, 0.1, 0.05):
        if std_sc <= sc * 1.04:
            sc = std_sc
            break

    # View centers (Third-angle layout + upper-right Isometric 3/4 HLR view)
    fw, fh = dx * sc, dz * sc
    tw, th = dx * sc, dy * sc
    sw, sh = dy * sc, dz * sc
    fx = ix0 + 46.0 + fw * 0.5
    fy = iy0 + 38.0 + fh * 0.5
    tx = fx
    ty = min(iy1 - 24.0 - th * 0.5, fy + fh * 0.5 + gap + th * 0.5)
    sx = fx + fw * 0.5 + gap + sw * 0.5
    sy = fy
    iso_cx = max(sx + sw * 0.5 + 32.0, ix0 + (ix1 - ix0) * 0.73)
    iso_cx = min(iso_cx, ix1 - 68.0)
    iso_cy = iy0 + (iy1 - iy0) * 0.64

    fv, fhid = model.project_to_viewport((0, -10000, 0), (0, 0, 1), look_at=(0, 0, 0))
    tv, thid = model.project_to_viewport((0, 0, 10000), (0, 1, 0), look_at=(0, 0, 0))
    rv, rhid = model.project_to_viewport((10000, 0, 0), (0, 0, 1), look_at=(0, 0, 0))
    iv, _ihid = model.project_to_viewport((10000, -10000, 7500), (0, 0, 1), look_at=(0, 0, 0))

    # Scale iso separately so it fits neatly in upper-right quadrant (~120x110 mm max)
    iso_sc = sc
    try:
        from build123d import Compound as _Cmp

        ibb = _Cmp(children=list(iv)).bounding_box()
        i_w, i_h = max(float(ibb.size.X), 1.0), max(float(ibb.size.Y), 1.0)
        iso_sc = min(118.0 / i_w, 108.0 / i_h)
        iv_x0, iv_y0 = float(ibb.center().X), float(ibb.center().Y)
    except Exception:
        iv_x0, iv_y0 = 0.0, 0.0

    def _place(edges: Any, vx: float, vy: float, use_sc: float = sc, ox: float = 0.0, oy: float = 0.0) -> List[Any]:
        return [Pos(vx, vy, 0) * scale(Pos(-ox, -oy, 0) * e, use_sc) for e in edges]

    out_base.parent.mkdir(parents=True, exist_ok=True)
    dxf_path = out_base.with_suffix(".dxf")
    png_path = out_base.with_suffix(".png")

    with tempfile.NamedTemporaryFile(suffix=".dxf", delete=False) as tf:
        geo_path = pathlib.Path(tf.name)
    try:
        ex = ExportDXF(unit=Unit.MM)
        ex.add_layer("Visible", color=7, line_weight=0.35)
        ex.add_layer("Hidden", color=8, line_weight=0.18)
        ex.add_shape(_place(fv, fx, fy), layer="Visible")
        ex.add_shape(_place(fhid, fx, fy), layer="Hidden")
        ex.add_shape(_place(tv, tx, ty), layer="Visible")
        ex.add_shape(_place(thid, tx, ty), layer="Hidden")
        ex.add_shape(_place(rv, sx, sy), layer="Visible")
        ex.add_shape(_place(rhid, sx, sy), layer="Hidden")
        ex.add_shape(_place(iv, iso_cx, iso_cy, use_sc=iso_sc, ox=iv_x0, oy=iv_y0), layer="Visible")
        ex.write(str(geo_path))

        doc = ezdxf.readfile(str(geo_path))
    finally:
        geo_path.unlink(missing_ok=True)

    msp = doc.modelspace()
    for lname, lw, ltype in (
        ("Frame", 50, "Continuous"),
        ("Center", 18, "Continuous"),
        ("Dimension", 18, "Continuous"),
    ):
        if lname not in doc.layers:
            doc.layers.add(lname, color=7, lineweight=lw, linetype=ltype)

    # Outer trim, inner border & ISO 5457 Zone Grid (1-6 x A-D)
    from ezdxf.enums import TextEntityAlignment

    msp.add_lwpolyline([(0, 0), (pw, 0), (pw, ph), (0, ph), (0, 0)], dxfattribs={"layer": "Frame"})
    msp.add_lwpolyline([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1), (ix0, iy0)], dxfattribs={"layer": "Frame"})
    n_cols, n_rows = 6, 4
    for ci in range(1, n_cols):
        zx = ix0 + (ix1 - ix0) * ci / n_cols
        msp.add_line((zx, iy0), (zx, iy0 - 4.0), dxfattribs={"layer": "Frame"})
        msp.add_line((zx, iy1), (zx, iy1 + 4.0), dxfattribs={"layer": "Frame"})
    for ci in range(n_cols):
        zx = ix0 + (ix1 - ix0) * (ci + 0.5) / n_cols
        msp.add_text(str(ci + 1), height=2.6, dxfattribs={"layer": "Frame"}).set_placement((zx, iy0 - 4.5), align=TextEntityAlignment.MIDDLE_CENTER)
        msp.add_text(str(ci + 1), height=2.6, dxfattribs={"layer": "Frame"}).set_placement((zx, iy1 + 4.5), align=TextEntityAlignment.MIDDLE_CENTER)
    row_lbls = "DCBA"
    for ri in range(1, n_rows):
        zy = iy0 + (iy1 - iy0) * ri / n_rows
        msp.add_line((ix0, zy), (ix0 - 4.0, zy), dxfattribs={"layer": "Frame"})
        msp.add_line((ix1, zy), (ix1 + 4.0, zy), dxfattribs={"layer": "Frame"})
    for ri in range(n_rows):
        zy = iy0 + (iy1 - iy0) * (ri + 0.5) / n_rows
        msp.add_text(row_lbls[ri], height=2.6, dxfattribs={"layer": "Frame"}).set_placement((ix0 - 4.5, zy), align=TextEntityAlignment.MIDDLE_CENTER)
        msp.add_text(row_lbls[ri], height=2.6, dxfattribs={"layer": "Frame"}).set_placement((ix1 + 4.5, zy), align=TextEntityAlignment.MIDDLE_CENTER)

    # Centerlines
    for cx_v, cy_v, w_v, h_v in ((fx, fy, fw, fh), (tx, ty, tw, th), (sx, sy, sw, sh)):
        msp.add_line((cx_v - w_v * 0.56, cy_v), (cx_v + w_v * 0.56, cy_v), dxfattribs={"layer": "Center"})
        msp.add_line((cx_v, cy_v - h_v * 0.56), (cx_v, cy_v + h_v * 0.56), dxfattribs={"layer": "Center"})

    # View labels (center-aligned under each view so labels never collide)
    for lbl, lx, ly in (
        (f"FRONT (X-Z)  1:{1.0 / sc:.2g}", fx, fy - fh * 0.5 - 16.5),
        ("TOP (X-Y)", tx, ty - th * 0.5 - 10.5),
        ("RIGHT SIDE (Y-Z)", sx, sy - sh * 0.5 - 16.5),
        ("ISOMETRIC 3/4 (HLR REAL B-REP)", iso_cx, iso_cy - 60.0),
    ):
        msp.add_text(lbl, height=3.2, dxfattribs={"layer": "Frame"}).set_placement(
            (lx, ly), align=TextEntityAlignment.MIDDLE_CENTER
        )

    # Real editable DIMENSION entities with override text showing TRUE part mm values
    txt_h = 3.0 if paper.upper() == "A3" else 2.6
    ov = {"dimtxt": txt_h, "dimasz": 2.2, "dimexe": 1.2, "dimexo": 0.8}
    dim_specs = [
        # Front X width & Z height
        ((fx - fw * 0.5, fy - fh * 0.5), (fx + fw * 0.5, fy - fh * 0.5), (fx, fy - fh * 0.5 - 9.0), 0.0, f"{dx:.2f}"),
        ((fx - fw * 0.5, fy - fh * 0.5), (fx - fw * 0.5, fy + fh * 0.5), (fx - fw * 0.5 - 10.0, fy), 90.0, f"{dz:.2f}"),
        # Top Y depth
        ((tx - tw * 0.5, ty - th * 0.5), (tx - tw * 0.5, ty + th * 0.5), (tx - tw * 0.5 - 10.0, ty), 90.0, f"{dy:.2f}"),
        # Side Y width
        ((sx - sw * 0.5, sy - sh * 0.5), (sx + sw * 0.5, sy - sh * 0.5), (sx, sy - sh * 0.5 - 9.0), 0.0, f"{dy:.2f}"),
    ]
    for p1, p2, base, angle, text_val in dim_specs:
        d_ent = msp.add_linear_dim(
            base=base,
            p1=p1,
            p2=p2,
            angle=angle,
            dimstyle="Standard",
            text=text_val,
            override=ov,
            dxfattribs={"layer": "Dimension"},
        )
        d_ent.render()

    # ISO 7200-style Title Block (bottom-right)
    tb_w, tb_h = 135.0, 32.0
    tx0, ty0 = ix1 - tb_w, iy0
    msp.add_lwpolyline([(tx0, ty0), (ix1, ty0), (ix1, ty0 + tb_h), (tx0, ty0 + tb_h), (tx0, ty0)], dxfattribs={"layer": "Frame"})
    msp.add_line((tx0, ty0 + 16.0), (ix1, ty0 + 16.0), dxfattribs={"layer": "Frame"})
    msp.add_line((tx0 + 68.0, ty0), (tx0 + 68.0, ty0 + 16.0), dxfattribs={"layer": "Frame"})
    msp.add_text(title[:46], height=4.0, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ty0 + 23.0))
    msp.add_text(f"DWG: {drawing_no} | SCALE 1:{int(round(1.0 / sc))} | UNIT: mm", height=2.6, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ty0 + 18.0))
    msp.add_text(f"MAT: {material}", height=2.7, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ty0 + 9.0))
    msp.add_text(f"QTY: {qty} | ISO 2768-mK", height=2.7, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ty0 + 3.5))
    msp.add_text(f"BBOX: {dx:.1f} x {dy:.1f} x {dz:.1f} mm", height=2.6, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 71.0, ty0 + 9.0))
    msp.add_text("SOURCE: REAL B-REP STEP", height=2.4, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 71.0, ty0 + 3.5))

    # CNC Machining & GD&T Notes Box (stacked above title block)
    nb_h = 26.0
    ny0 = ty0 + tb_h
    msp.add_lwpolyline([(tx0, ny0), (ix1, ny0), (ix1, ny0 + nb_h), (tx0, ny0 + nb_h), (tx0, ny0)], dxfattribs={"layer": "Frame"})
    msp.add_text("MACHINING & GD&T NOTES", height=2.6, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ny0 + 21.0))
    for n_i, n_txt in enumerate((
        "1. GENERAL TOL: ISO 2768-mK (BORES H7/g6 PER BOM)",
        "2. FINISH: Ra 1.6 um ALL MACHINED FACES",
        "3. BREAK SHARP EDGES 0.5 x 45 DEG, DEBURR ALL HOLES",
        "4. ANODIZE / COAT PER MATERIAL SCHEDULE; LOCTITE 243",
    )):
        msp.add_text(n_txt, height=2.1, dxfattribs={"layer": "Frame"}).set_placement((tx0 + 3.0, ny0 + 16.0 - n_i * 4.4))

    doc.saveas(str(dxf_path))
    render_dxf_to_png(dxf_path, png_path, dpi=dpi)
    dims_out = dump_dxf_dimensions(dxf_path, use_ezdxf=True)
    return {
        "dxf": str(dxf_path),
        "png": str(png_path),
        "scale": sc,
        "paper": paper.upper(),
        "bbox_mm": [round(dx, 2), round(dy, 2), round(dz, 2)],
        "dimension_entities": len(dims_out),
        "dimensions": dims_out,
    }


def make_before_after_comparison(
    before_png: pathlib.Path,
    after_png: pathlib.Path,
    out_png: pathlib.Path,
    left_label: str = "BEFORE",
    right_label: str = "AFTER",
) -> pathlib.Path:
    """Stitch two PNG renders side-by-side for visual CAD modification review."""
    from PIL import Image, ImageDraw

    im_l = Image.open(str(before_png)).convert("RGB")
    im_r = Image.open(str(after_png)).convert("RGB")
    target_h = max(im_l.height, im_r.height)
    def _resize_h(im: Image.Image) -> Image.Image:
        if im.height == target_h:
            return im
        nw = int(round(im.width * (target_h / im.height)))
        return im.resize((nw, target_h), Image.Resampling.LANCZOS)

    im_l, im_r = _resize_h(im_l), _resize_h(im_r)
    pad, hdr = 16, 40
    canvas = Image.new("RGB", (im_l.width + im_r.width + pad * 3, target_h + hdr + pad * 2), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 12), left_label, fill=(20, 20, 20))
    draw.text((pad * 2 + im_l.width, 12), right_label, fill=(20, 20, 20))
    canvas.paste(im_l, (pad, hdr + pad))
    canvas.paste(im_r, (pad * 2 + im_l.width, hdr + pad))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_png))
    return out_png


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_dump = sub.add_parser("dump-dims", help="Dump DIMENSION entities from a DXF file")
    p_dump.add_argument("dxf", type=pathlib.Path)

    p_ren = sub.add_parser("render-dxf", help="Render a DXF to white-bg monochrome PNG")
    p_ren.add_argument("dxf", type=pathlib.Path)
    p_ren.add_argument("--out-png", type=pathlib.Path, required=True)
    p_ren.add_argument("--dpi", type=int, default=220)

    p_exp = sub.add_parser("export-dxf", help="Export STEP solid to editable dimensioned DXF + PNG")
    p_exp.add_argument("--step", type=pathlib.Path, required=True)
    p_exp.add_argument("--out-base", type=pathlib.Path, required=True)
    p_exp.add_argument("--drawing-no", default="DWG-001")
    p_exp.add_argument("--title", required=True)
    p_exp.add_argument("--material", default="Al7075-T6")
    p_exp.add_argument("--qty", type=int, default=1)
    p_exp.add_argument("--paper", default="A3")
    p_exp.add_argument("--dpi", type=int, default=200)

    p_ba = sub.add_parser("before-after", help="Create side-by-side BEFORE/AFTER comparison PNG")
    p_ba.add_argument("before_png", type=pathlib.Path)
    p_ba.add_argument("after_png", type=pathlib.Path)
    p_ba.add_argument("--out-png", type=pathlib.Path, required=True)
    p_ba.add_argument("--left-label", default="BEFORE")
    p_ba.add_argument("--right-label", default="AFTER")

    sub.add_parser("demo", help="Run pure-stdlib self-check demo")

    args = ap.parse_args(argv)
    if args.cmd == "demo":
        ok = (
            decode_dxf_dimtype(0x20) == "linear"
            and decode_dxf_dimtype(0x23) == "diameter"
            and decode_dxf_dimtype(0x24) == "radius"
        )
        print(json.dumps({"ok": ok, "supported_papers": sorted(PAPER_MM.keys())}, indent=2))
        return 0 if ok else 1
    if args.cmd == "dump-dims":
        rows = dump_dxf_dimensions(args.dxf)
        print(json.dumps({"dxf": args.dxf.name, "count": len(rows), "dimensions": rows}, indent=2))
        return 0
    if args.cmd == "render-dxf":
        out = render_dxf_to_png(args.dxf, args.out_png, dpi=args.dpi)
        print(json.dumps({"ok": True, "out_png": str(out)}, indent=2))
        return 0
    if args.cmd == "export-dxf":
        res = export_dimensioned_dxf(
            args.step,
            args.out_base,
            drawing_no=args.drawing_no,
            title=args.title,
            material=args.material,
            qty=args.qty,
            paper=args.paper,
            dpi=args.dpi,
        )
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "before-after":
        out = make_before_after_comparison(
            args.before_png, args.after_png, args.out_png, args.left_label, args.right_label
        )
        print(json.dumps({"ok": True, "out_png": str(out)}, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
