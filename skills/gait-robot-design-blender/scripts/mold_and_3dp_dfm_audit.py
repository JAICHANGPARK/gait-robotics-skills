#!/usr/bin/env python3
"""Pure-stdlib Injection-Mold & 3D-Printing DFM auditor + .3MF exporter.

Provides:
  - evaluate_injection_mold_dfm(part_spec): checks wall thickness, draft angle,
    rib-to-wall ratio (prevents sink marks), corner fillets, undercut count,
    boss OD/ID ratio, and material shrinkage allowance.
  - evaluate_3dp_dfm(part_spec): checks watertight manifold flag, Z=0 bed seating,
    minimum wall thickness, max overhang angle, bed envelope fit, and heat-set
    insert boss wall allowance.
  - write_3mf_from_meshes(out_path, meshes, unit="millimeter"): pure-stdlib zipfile
    writer producing valid OPC .3MF 3D-printing packages with multiple named objects.
"""
from __future__ import annotations

import argparse
import json
import math
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

# Standard material shrinkage & molding windows (typical engineering resins)
MOLD_RESIN_PRESETS: Dict[str, Dict[str, Any]] = {
    "PC_ABS_FR": {"shrink_pct": [0.4, 0.7], "min_wall_mm": 1.8, "max_wall_mm": 4.0, "min_draft_deg": 1.5, "ul94": "V-0"},
    "PA66_GF30": {"shrink_pct": [0.2, 0.6], "min_wall_mm": 1.5, "max_wall_mm": 4.5, "min_draft_deg": 1.0, "ul94": "HB/V-0"},
    "TPU_95A":   {"shrink_pct": [1.0, 1.8], "min_wall_mm": 1.5, "max_wall_mm": 5.0, "min_draft_deg": 1.0, "ul94": "HB"},
}


def evaluate_injection_mold_dfm(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Audit a molded plastic enclosure/bracket specification for tooling readiness."""
    resin = spec.get("resin", "PC_ABS_FR")
    preset = MOLD_RESIN_PRESETS.get(resin, MOLD_RESIN_PRESETS["PC_ABS_FR"])
    wall = float(spec["nominal_wall_mm"])
    draft_ext = float(spec["draft_ext_deg"])
    draft_rib = float(spec.get("draft_rib_deg", draft_ext))
    rib_ratio = float(spec.get("rib_thickness_mm", 0.0)) / wall if wall > 0 else 0.0
    fillet_r = float(spec.get("internal_fillet_mm", 0.0))
    undercuts = int(spec.get("undercut_count", 0))
    boss_od = float(spec.get("boss_od_mm", 0.0))
    boss_id = float(spec.get("boss_id_mm", 0.0))
    has_oring_gland = bool(spec.get("has_oring_gland", False))
    oring_squeeze_pct = float(spec.get("oring_squeeze_pct", 0.0))

    checks: List[Tuple[str, bool, str]] = [
        ("wall_thickness", preset["min_wall_mm"] <= wall <= preset["max_wall_mm"],
         f"{wall:.2f} mm in [{preset['min_wall_mm']}, {preset['max_wall_mm']}] mm ({resin})"),
        ("draft_exterior", draft_ext >= preset["min_draft_deg"],
         f"{draft_ext:.2f} deg >= {preset['min_draft_deg']:.2f} deg"),
        ("draft_ribs", draft_rib >= 0.5,
         f"{draft_rib:.2f} deg >= 0.50 deg"),
        ("rib_to_wall_ratio", rib_ratio <= 0.65,
         f"rib/wall={rib_ratio:.2f} <= 0.65 (sink-mark prevention)"),
        ("internal_fillets", fillet_r >= 0.5,
         f"R{fillet_r:.2f} mm >= R0.50 mm"),
        ("undercuts_zero_or_sliders", undercuts == 0 or bool(spec.get("has_slider_action_defined", False)),
         f"undercuts={undercuts}, slider_defined={bool(spec.get('has_slider_action_defined', False))}"),
    ]
    if boss_od > 0 and boss_id > 0:
        boss_ratio = boss_od / boss_id
        checks.append(("boss_od_to_id_ratio", boss_ratio >= 1.8, f"OD/ID={boss_ratio:.2f} >= 1.80"))
    if has_oring_gland:
        checks.append(("ip54_oring_squeeze", 15.0 <= oring_squeeze_pct <= 28.0,
                       f"squeeze={oring_squeeze_pct:.1f}% in [15, 28]%"))

    failed = [name for name, ok, _ in checks if not ok]
    return {
        "part_id": spec.get("part_id", "unknown"),
        "resin": resin,
        "shrinkage_pct_range": preset["shrink_pct"],
        "mold_checks_ok": len(failed) == 0,
        "failed_checks": failed,
        "checks": {name: {"ok": ok, "detail": detail} for name, ok, detail in checks},
    }


def evaluate_3dp_dfm(spec: Dict[str, Any], bed_xy_mm: Tuple[float, float] = (250.0, 250.0), bed_z_mm: float = 250.0) -> Dict[str, Any]:
    """Audit a 3D-printable mesh specification for FDM/SLS/MJF printability."""
    sx, sy, sz = (float(v) for v in spec["bbox_size_mm"])
    z_min = float(spec.get("z_min_mm", 0.0))
    wall = float(spec["min_wall_mm"])
    max_overhang = float(spec.get("max_overhang_deg", 0.0))
    is_watertight = bool(spec.get("is_watertight", False))
    tri_count = int(spec.get("triangle_count", 0))
    has_heatset = bool(spec.get("has_heatset_insert", False))
    insert_boss_wall = float(spec.get("insert_boss_wall_mm", 0.0))

    process = spec.get("process", "PA12_MJF")
    overhang_limit = 90.0 if process in ("PA12_MJF", "PA12_SLS") else 50.0
    wall_limit = 1.2 if process in ("PA12_MJF", "PA12_SLS") else 1.6

    checks: List[Tuple[str, bool, str]] = [
        ("watertight_manifold", is_watertight and tri_count >= 12,
         f"watertight={is_watertight}, triangles={tri_count}"),
        ("bed_seated_z0", abs(z_min) <= 0.15,
         f"z_min={z_min:.3f} mm (|z_min| <= 0.15 mm)"),
        ("fits_build_volume", sx <= bed_xy_mm[0] and sy <= bed_xy_mm[1] and sz <= bed_z_mm,
         f"{sx:.1f}x{sy:.1f}x{sz:.1f} mm <= {bed_xy_mm[0]:.0f}x{bed_xy_mm[1]:.0f}x{bed_z_mm:.0f} mm"),
        ("min_wall_thickness", wall >= wall_limit,
         f"{wall:.2f} mm >= {wall_limit:.2f} mm ({process})"),
        ("overhang_angle", max_overhang <= overhang_limit,
         f"{max_overhang:.1f} deg <= {overhang_limit:.1f} deg ({process})"),
    ]
    if has_heatset:
        checks.append(("heatset_boss_wall", insert_boss_wall >= 1.6,
                       f"{insert_boss_wall:.2f} mm >= 1.60 mm radial wall for brass insert"))

    failed = [name for name, ok, _ in checks if not ok]
    return {
        "part_id": spec.get("part_id", "unknown"),
        "process": process,
        "print_checks_ok": len(failed) == 0,
        "failed_checks": failed,
        "checks": {name: {"ok": ok, "detail": detail} for name, ok, detail in checks},
    }


def write_3mf_from_meshes(
    out_path: Path | str,
    meshes: Sequence[Dict[str, Any]],
    unit: str = "millimeter",
    title: str = "GaitLite-W1 Print Pack",
) -> Path:
    """Write a valid 3MF archive using Python stdlib zipfile only.

    Each item in ``meshes`` must contain:
      - ``name``: str
      - ``vertices``: Sequence[Tuple[float, float, float]]
      - ``triangles``: Sequence[Tuple[int, int, int]]
      - optional ``translation``: Tuple[float, float, float]
    """
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    if not meshes:
        raise ValueError("meshes must not be empty")

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '</Types>\n'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )

    obj_chunks: List[str] = []
    item_chunks: List[str] = []
    for idx, mesh in enumerate(meshes, start=1):
        name = escape(str(mesh.get("name", f"part_{idx}")))
        verts = mesh["vertices"]
        tris = mesh["triangles"]
        v_lines = [f'          <vertex x="{float(x):.4f}" y="{float(y):.4f}" z="{float(z):.4f}"/>' for x, y, z in verts]
        t_lines = [f'          <triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>' for a, b, c in tris]
        obj_chunks.append(
            f'    <object id="{idx}" name="{name}" type="model">\n'
            f'      <mesh>\n'
            f'        <vertices>\n' + "\n".join(v_lines) + "\n        </vertices>\n"
            f'        <triangles>\n' + "\n".join(t_lines) + "\n        </triangles>\n"
            f'      </mesh>\n'
            f'    </object>'
        )
        tx, ty, tz = mesh.get("translation", (0.0, 0.0, 0.0))
        if abs(tx) > 1e-6 or abs(ty) > 1e-6 or abs(tz) > 1e-6:
            tfm = f' transform="1 0 0 0 1 0 0 0 1 {float(tx):.4f} {float(ty):.4f} {float(tz):.4f}"'
        else:
            tfm = ""
        item_chunks.append(f'    <item objectid="{idx}"{tfm}/>')

    model_xml = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model unit="{escape(unit)}" xml:lang="en-US" '
        f'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Title">{escape(title)}</metadata>\n'
        f'  <resources>\n' + "\n".join(obj_chunks) + "\n  </resources>\n"
        f'  <build>\n' + "\n".join(item_chunks) + "\n  </build>\n"
        f'</model>\n'
    )

    with zipfile.ZipFile(out_p, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
    return out_p


def _unit_box_mesh(name: str, sx: float, sy: float, sz: float) -> Dict[str, Any]:
    verts = [
        (0, 0, 0), (sx, 0, 0), (sx, sy, 0), (0, sy, 0),
        (0, 0, sz), (sx, 0, sz), (sx, sy, sz), (0, sy, sz),
    ]
    tris = [
        (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
        (0, 4, 7), (0, 7, 3), (1, 2, 6), (1, 6, 5),
    ]
    return {"name": name, "vertices": verts, "triangles": tris}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Injection-mold & 3D-printing DFM auditor")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args(argv)
    if args.demo:
        mold = evaluate_injection_mold_dfm({
            "part_id": "LW_104_Clamshell",
            "resin": "PC_ABS_FR",
            "nominal_wall_mm": 2.4,
            "draft_ext_deg": 2.0,
            "draft_rib_deg": 1.0,
            "rib_thickness_mm": 1.44,
            "internal_fillet_mm": 1.0,
            "undercut_count": 0,
            "boss_od_mm": 6.4,
            "boss_id_mm": 3.2,
            "has_oring_gland": True,
            "oring_squeeze_pct": 21.0,
        })
        p3d = evaluate_3dp_dfm({
            "part_id": "LW_104_Clamshell",
            "process": "PA12_MJF",
            "bbox_size_mm": [108.0, 62.0, 26.0],
            "z_min_mm": 0.0,
            "min_wall_mm": 2.2,
            "max_overhang_deg": 42.0,
            "is_watertight": True,
            "triangle_count": 4800,
            "has_heatset_insert": True,
            "insert_boss_wall_mm": 2.0,
        })
        print(json.dumps({"mold_dfm": mold, "print_3dp_dfm": p3d}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
