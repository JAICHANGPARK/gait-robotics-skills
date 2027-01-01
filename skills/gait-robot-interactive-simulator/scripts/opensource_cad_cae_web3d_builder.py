#!/usr/bin/env python3
"""Open-Source Mechanical CAD, Electric-Machine CAE & Web 3D Workbench Builder.

Pure Python 3 standard library only — zero external dependencies.

Orchestrates the 12-repo open-source stack:
  CAD:   SolidCraft, FreeCAD, CadQuery, build123d, OpenSCAD
  CAE:   Pyleecan, Elmer FEM, CalculiX
  Web3D: Three.js, glTF Transform, meshoptimizer, Model Viewer

Features:
  - Explicit labeled assumptions & 9 separately named assembly parts
  - 7-interface coupled mating & interference audit
  - Shaft-diameter change interference propagation test (auto_propagate=False vs True)
  - Analytic hollow-shaft torsional pre-check (strictly tagged as pre-check, NOT FEA)
  - Exports a synchronized 9-file multi-tool bundle to --out-dir
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

NAMED_PARTS = [
    "hollow_shaft",
    "rotor_core",
    "stator_stack",
    "end_windings",
    "bearing_front",
    "bearing_rear",
    "housing_shell",
    "output_flange_or_pulley",
    "cooling_fan_or_encoder",
]


@dataclass
class MotorAssemblyParams:
    name: str = "GaitExo_HollowShaft_Actuator_V1"
    shaft_od_mm: float = 26.0
    shaft_id_mm: float = 16.0
    bearing_id_mm: float = 26.0
    bearing_od_mm: float = 42.0
    bearing_width_mm: float = 8.0
    rotor_bore_mm: float = 26.0
    rotor_od_mm: float = 64.0
    stator_id_mm: float = 65.4  # radial airgap = (65.4 - 64.0)/2 = 0.70 mm
    stator_od_mm: float = 96.0
    housing_id_mm: float = 96.02
    housing_od_mm: float = 106.0
    housing_bearing_seat_mm: float = 42.01
    stator_stack_len_mm: float = 24.0
    end_winding_overhang_each_mm: float = 6.5
    housing_inner_len_mm: float = 44.0
    output_flange_bore_mm: float = 26.01
    peak_torque_nm: float = 60.0
    yield_mpa: float = 450.0  # e.g., Al 7075-T651 / 4140 steel conservative demo baseline
    assumptions: dict[str, str] = field(
        default_factory=lambda: {
            "bearing_series": "61905-class thin-section assumed (verify catalog load rating)",
            "material": "Al 7075-T651 housing / 4140 or 17-4PH shaft assumed for pre-check",
            "cooling": "Passive finned housing + rear encoder/fan placeholder",
            "visual_vs_sim": "Visual prototype dimensions only — confirm with Pyleecan/Elmer/CalculiX",
        }
    )


def _eval_interface(
    name: str,
    parts: list[str],
    clearance_mm: float,
    min_ok_mm: float,
    max_ok_mm: float,
    kind: str,
) -> dict[str, Any]:
    ok = (min_ok_mm <= clearance_mm <= max_ok_mm)
    if clearance_mm < min_ok_mm:
        status = "COLLISION_OR_OVER_INTERFERENCE"
    elif clearance_mm > max_ok_mm:
        status = "EXCESSIVE_CLEARANCE"
    else:
        status = "PASS"
    return {
        "interface": name,
        "parts": parts,
        "kind": kind,
        "clearance_mm": round(clearance_mm, 4),
        "allowed_range_mm": [min_ok_mm, max_ok_mm],
        "status": status,
        "ok": ok,
    }


def audit_assembly_interference(p: MotorAssemblyParams) -> dict[str, Any]:
    """Check all 7 coupled mating interfaces for interference or excessive looseness."""
    end_winding_span = p.stator_stack_len_mm + 2.0 * p.end_winding_overhang_each_mm
    radial_airgap = (p.stator_id_mm - p.rotor_od_mm) / 2.0
    axial_clearance = p.housing_inner_len_mm - end_winding_span

    checks = [
        _eval_interface(
            "shaft_od_vs_bearing_id",
            ["hollow_shaft", "bearing_front", "bearing_rear"],
            p.bearing_id_mm - p.shaft_od_mm,
            -0.02, 0.02,
            "transition_fit",
        ),
        _eval_interface(
            "shaft_od_vs_rotor_bore",
            ["hollow_shaft", "rotor_core"],
            p.rotor_bore_mm - p.shaft_od_mm,
            -0.03, 0.03,
            "press_fit",
        ),
        _eval_interface(
            "bearing_od_vs_housing_seat",
            ["bearing_front", "bearing_rear", "housing_shell"],
            p.housing_bearing_seat_mm - p.bearing_od_mm,
            -0.02, 0.03,
            "housing_seat_fit",
        ),
        _eval_interface(
            "rotor_od_vs_stator_id_airgap",
            ["rotor_core", "stator_stack"],
            radial_airgap,
            0.40, 2.50,
            "radial_airgap",
        ),
        _eval_interface(
            "stator_od_vs_housing_id",
            ["stator_stack", "housing_shell"],
            p.housing_id_mm - p.stator_od_mm,
            -0.03, 0.04,
            "housing_press_slip",
        ),
        _eval_interface(
            "end_winding_axial_clearance",
            ["end_windings", "housing_shell"],
            axial_clearance,
            1.50, 20.0,
            "axial_clearance",
        ),
        _eval_interface(
            "shaft_od_vs_output_flange_bore",
            ["hollow_shaft", "output_flange_or_pulley"],
            p.output_flange_bore_mm - p.shaft_od_mm,
            -0.02, 0.05,
            "hub_fit",
        ),
    ]

    failed = [c for c in checks if not c["ok"]]
    mismatched_parts = sorted({part for c in failed for part in c["parts"]})
    return {
        "assembly_name": p.name,
        "named_parts": NAMED_PARTS,
        "assumptions": p.assumptions,
        "total_interfaces": len(checks),
        "interference_count": len(failed),
        "mismatched_parts": mismatched_parts,
        "all_checks_ok": len(failed) == 0,
        "interfaces": checks,
    }


def propagate_shaft_diameter(
    p: MotorAssemblyParams,
    new_shaft_od_mm: float,
    auto_propagate: bool = False,
) -> tuple[MotorAssemblyParams, dict[str, Any]]:
    """Test changing shaft OD either WITHOUT propagation (expose collisions) or WITH propagation."""
    if new_shaft_od_mm <= p.shaft_id_mm + 2.0:
        raise ValueError(f"new_shaft_od_mm ({new_shaft_od_mm}) must exceed shaft_id_mm + 2.0 ({p.shaft_id_mm + 2.0})")
    delta = new_shaft_od_mm - p.shaft_od_mm
    updated = MotorAssemblyParams(**asdict(p))
    updated.shaft_od_mm = new_shaft_od_mm

    if auto_propagate:
        updated.bearing_id_mm = new_shaft_od_mm
        updated.rotor_bore_mm = new_shaft_od_mm
        updated.output_flange_bore_mm = round(new_shaft_od_mm + 0.01, 4)
        # Keep realistic radial bearing wall thickness >= 7 mm
        min_bearing_od = new_shaft_od_mm + 16.0
        if updated.bearing_od_mm < min_bearing_od:
            updated.bearing_od_mm = min_bearing_od
            updated.housing_bearing_seat_mm = round(min_bearing_od + 0.01, 4)
        # Ensure rotor outer radial wall stays >= 8 mm
        min_rotor_od = updated.rotor_bore_mm + 16.0
        if updated.rotor_od_mm < min_rotor_od:
            grow = min_rotor_od - updated.rotor_od_mm
            updated.rotor_od_mm += grow
            updated.stator_id_mm += grow
            updated.stator_od_mm += grow
            updated.housing_id_mm += grow
            updated.housing_od_mm += grow
        updated.assumptions = dict(p.assumptions)
        updated.assumptions["propagation"] = f"Auto-propagated delta={delta:+.2f} mm across coupled bores/seats."

    report = audit_assembly_interference(updated)
    report["shaft_delta_mm"] = round(delta, 4)
    report["auto_propagated"] = auto_propagate
    return updated, report


def compute_hollow_shaft_precheck(
    shaft_od_mm: float,
    shaft_id_mm: float,
    peak_torque_nm: float,
    yield_mpa: float,
) -> dict[str, Any]:
    """Analytic hollow-shaft torsional stress pre-check (NOT a replacement for CalculiX FEA)."""
    if shaft_id_mm < 0.0 or shaft_id_mm >= shaft_od_mm:
        raise ValueError(f"Invalid hollow shaft geometry: shaft_id_mm ({shaft_id_mm}) must be in [0, {shaft_od_mm})")
    do_m = shaft_od_mm * 1e-3
    di_m = shaft_id_mm * 1e-3
    j_m4 = (math.pi / 32.0) * (do_m ** 4 - di_m ** 4)
    tau_pa = peak_torque_nm * (do_m / 2.0) / j_m4
    tau_mpa = tau_pa * 1e-6
    von_mises_mpa = math.sqrt(3.0) * tau_mpa
    sf = yield_mpa / max(von_mises_mpa, 1e-9)
    return {
        "solver_status": "analytic_precheck_only_run_calculix_for_fea",
        "shaft_od_mm": shaft_od_mm,
        "shaft_id_mm": shaft_id_mm,
        "peak_torque_nm": peak_torque_nm,
        "yield_mpa": yield_mpa,
        "polar_moment_mm4": round(j_m4 * 1e12, 2),
        "max_torsional_shear_mpa": round(tau_mpa, 2),
        "von_mises_mpa": round(von_mises_mpa, 2),
        "safety_factor": round(sf, 2),
        "precheck_ok": sf >= 2.0,
    }


def _cadquery_script(p: MotorAssemblyParams) -> str:
    return f'''"""Editable CadQuery motor/actuator assembly (exports STEP + GLB keeping named parts)."""
import cadquery as cq

# Labeled assumptions: {json.dumps(p.assumptions)}
SHAFT_OD = {p.shaft_od_mm}
SHAFT_ID = {p.shaft_id_mm}
BEARING_ID = {p.bearing_id_mm}
BEARING_OD = {p.bearing_od_mm}
BEARING_W = {p.bearing_width_mm}
ROTOR_BORE = {p.rotor_bore_mm}
ROTOR_OD = {p.rotor_od_mm}
STATOR_ID = {p.stator_id_mm}
STATOR_OD = {p.stator_od_mm}
STACK_LEN = {p.stator_stack_len_mm}
HOUSING_ID = {p.housing_id_mm}
HOUSING_OD = {p.housing_od_mm}
HOUSING_LEN = {p.housing_inner_len_mm}


def _tube(od: float, id_: float, length: float):
    return cq.Workplane("XY").circle(od / 2).circle(id_ / 2).extrude(length, both=True)


def build_assembly() -> cq.Assembly:
    assy = cq.Assembly(name="{p.name}")
    assy.add(_tube(SHAFT_OD, SHAFT_ID, HOUSING_LEN * 0.72), name="hollow_shaft")
    assy.add(_tube(ROTOR_OD, ROTOR_BORE, STACK_LEN / 2), name="rotor_core")
    assy.add(_tube(STATOR_OD, STATOR_ID, STACK_LEN / 2), name="stator_stack")
    assy.add(_tube(STATOR_OD - 6.0, STATOR_ID + 2.0, STACK_LEN / 2 + {p.end_winding_overhang_each_mm}), name="end_windings")
    assy.add(_tube(BEARING_OD, BEARING_ID, BEARING_W / 2), loc=cq.Location((0, 0, HOUSING_LEN / 2 - 4)), name="bearing_front")
    assy.add(_tube(BEARING_OD, BEARING_ID, BEARING_W / 2), loc=cq.Location((0, 0, -(HOUSING_LEN / 2 - 4))), name="bearing_rear")
    assy.add(_tube(HOUSING_OD, HOUSING_ID, HOUSING_LEN / 2), name="housing_shell")
    assy.add(_tube(SHAFT_OD + 24.0, {p.output_flange_bore_mm}, 5.0), loc=cq.Location((0, 0, HOUSING_LEN * 0.65)), name="output_flange_or_pulley")
    assy.add(_tube(HOUSING_OD * 0.72, SHAFT_OD + 2.0, 4.0), loc=cq.Location((0, 0, -HOUSING_LEN * 0.60)), name="cooling_fan_or_encoder")
    return assy


if __name__ == "__main__":
    a = build_assembly()
    a.export("motor_assembly.step")
    a.export("motor_assembly.glb")
    print("Exported motor_assembly.step and motor_assembly.glb")
'''


def _build123d_script(p: MotorAssemblyParams) -> str:
    return f'''"""build123d hollow shaft, bearing seat, and mounting bracket starter."""
from build123d import Cylinder, Part, export_step

SHAFT_OD = {p.shaft_od_mm}
SHAFT_ID = {p.shaft_id_mm}
SHAFT_LEN = {round(p.housing_inner_len_mm * 1.44, 2)}


def make_hollow_shaft() -> Part:
    outer = Cylinder(radius=SHAFT_OD / 2.0, height=SHAFT_LEN)
    bore = Cylinder(radius=SHAFT_ID / 2.0, height=SHAFT_LEN + 2.0)
    return outer - bore


if __name__ == "__main__":
    shaft = make_hollow_shaft()
    export_step(shaft, "hollow_shaft_build123d.step")
    print("Exported hollow_shaft_build123d.step")
'''


def _freecad_script(p: MotorAssemblyParams) -> str:
    return f'''"""Headless FreeCAD assembly STEP inspection script (clearances + TechDraw hook)."""
import FreeCAD as App
import Part


def inspect_step(step_path: str = "motor_assembly.step") -> None:
    doc = App.newDocument("{p.name}_Inspect")
    shape = Part.read(step_path)
    obj = doc.addObject("Part::Feature", "ImportedAssembly")
    obj.Shape = shape
    doc.recompute()
    bb = shape.BoundBox
    print(f"Loaded {{step_path}}: bbox={{bb.XLength:.2f}} x {{bb.YLength:.2f}} x {{bb.ZLength:.2f}} mm")
    print("Solids:", len(shape.Solids))
    # Pairwise interference check: shape.Solids[i].common(shape.Solids[j]).Volume > 1e-3


if __name__ == "__main__":
    inspect_step()
'''


def _openscad_script(p: MotorAssemblyParams) -> str:
    return f"""// Parametric OpenSCAD spacer & pulley starter (mm)
// Assumption: visual prototype — confirm belt profile & keyway before CNC.
shaft_od = {p.shaft_od_mm};
flange_bore = {p.output_flange_bore_mm};
pulley_od = {round(p.shaft_od_mm + 24.0, 2)};
pulley_h = 10.0;
spacer_od = {round(p.shaft_od_mm + 8.0, 2)};
spacer_h = 4.0;
$fn = 96;

module pulley_hub() {{
    difference() {{
        cylinder(d = pulley_od, h = pulley_h, center = true);
        cylinder(d = flange_bore, h = pulley_h + 2, center = true);
    }}
}}

module bearing_spacer() {{
    difference() {{
        cylinder(d = spacer_od, h = spacer_h, center = true);
        cylinder(d = shaft_od + 0.1, h = spacer_h + 2, center = true);
    }}
}}

pulley_hub();
translate([pulley_od + 10, 0, 0]) bearing_spacer();
"""


def _pyleecan_script(p: MotorAssemblyParams) -> str:
    return f'''"""Pyleecan electric-machine EM modeling starter (note: FEMM workflow requires Windows)."""
# Reference: https://github.com/Eomys/pyleecan
# Cross-platform alternative for EM/thermal solves: Elmer FEM + Gmsh

def describe_machine_spec() -> dict:
    return {{
        "name": "{p.name}",
        "rotor_od_mm": {p.rotor_od_mm},
        "stator_id_mm": {p.stator_id_mm},
        "stator_od_mm": {p.stator_od_mm},
        "stack_len_mm": {p.stator_stack_len_mm},
        "radial_airgap_mm": {round((p.stator_id_mm - p.rotor_od_mm) / 2.0, 3)},
        "peak_torque_nm": {p.peak_torque_nm},
        "femm_note": "FEMM requires Windows; use Elmer FEM / Gmsh on macOS/Linux",
    }}


if __name__ == "__main__":
    print(describe_machine_spec())
'''


def _calculix_inp(p: MotorAssemblyParams, precheck: dict[str, Any]) -> str:
    return f"""** CalculiX C3D10/C3D20R starter deck for {p.name} hollow shaft
** Analytic pre-check ONLY: von_mises={precheck['von_mises_mpa']} MPa, SF={precheck['safety_factor']}
** Replace *NODE / *ELEMENT blocks with Gmsh mesh exported from hollow_shaft_build123d.step
*HEADING
{p.name} Hollow Shaft Torsion ({p.peak_torque_nm} Nm)
*MATERIAL, NAME=SHAFT_ALLOY
*ELASTIC
205000.0, 0.29
*DENSITY
7.85E-9
*SOLID SECTION, ELSET=EALL, MATERIAL=SHAFT_ALLOY
*STEP
*STATIC
*BOUNDARY
N_FIXED, 1, 3, 0.0
*CLOAD
** Apply tangential force couple summing to {p.peak_torque_nm} Nm at r = {p.shaft_od_mm / 2.0:.2f} mm
*NODE FILE
U
*EL FILE
S, E
*END STEP
"""


def _optimize_glb_sh() -> str:
    return """#!/usr/bin/env bash
set -euo pipefail
# Optimize CAD-exported GLB while preserving named nodes for Three.js labels & wipe reveals.
IN="${1:-motor_assembly.glb}"
MID="motor_stage1.glb"
OUT="${2:-motor_optimized.glb}"

npx --yes @gltf-transform/cli optimize "$IN" "$MID" --compress meshopt --texture-size 1024
gltfpack -i "$MID" -o "$OUT" -kn -cc -si 0.85
rm -f "$MID"
echo "Optimized $IN -> $OUT (node names preserved)"
"""


def _viewer_html(p: MotorAssemblyParams, audit: dict[str, Any]) -> str:
    labels_json = json.dumps(NAMED_PARTS)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{p.name} — Three.js &amp; Model Viewer Preview</title>
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; }}
    .banner {{ padding: 10px 16px; background: #1e293b; border-bottom: 1px solid #334155; font-size: 13px; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; background: #f59e0b; color: #0f172a; font-weight: 700; margin-right: 8px; }}
    main {{ padding: 16px; max-width: 960px; margin: auto; }}
    pre {{ background: #020617; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12px; }}
  </style>
</head>
<body>
  <div class="banner">
    <span class="badge">VISUAL PROTOTYPE ONLY</span>
    Visual shaders (silver finish, orbit, vertical edge-reveal wipe) are strictly separated from
    <strong>Pyleecan / Elmer FEM / CalculiX</strong> simulation results.
    Interferences detected: <strong>{audit['interference_count']}</strong>.
  </div>
  <main>
    <h2>{p.name} — Open-Source Web 3D Choreography</h2>
    <ol>
      <li><strong>0–5 s:</strong> Slow orbit from cooling fan/encoder toward output pulley/flange.</li>
      <li><strong>5–8 s:</strong> Vertical clipping-plane wipe reveals stator, rotor &amp; bearings inside housing.</li>
      <li><strong>8–11 s:</strong> Switch housing to brushed silver finish &amp; show side-view labels (<code>end_windings</code>, <code>cooling_fan_or_encoder</code>).</li>
      <li><strong>11–14 s:</strong> Return smoothly to start angle for seamless loop.</li>
    </ol>
    <h3>Model Viewer Embed (serve <code>motor_optimized.glb</code> alongside this file)</h3>
    <pre>&lt;model-viewer src="motor_optimized.glb" camera-controls auto-rotate ar shadow-intensity="1"
  alt="{p.name} Visual Prototype"&gt;&lt;/model-viewer&gt;</pre>
    <h3>Preserved Named Parts</h3>
    <pre id="parts"></pre>
  </main>
  <script>
    document.getElementById("parts").textContent = JSON.stringify({labels_json}, null, 2);
  </script>
</body>
</html>
"""


def export_opensource_workbench_bundle(
    params: MotorAssemblyParams,
    out_dir: str | Path,
) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    audit = audit_assembly_interference(params)
    precheck = compute_hollow_shaft_precheck(
        params.shaft_od_mm, params.shaft_id_mm, params.peak_torque_nm, params.yield_mpa
    )
    audit["hollow_shaft_precheck"] = precheck

    files: dict[str, str] = {
        "assembly_interference_audit.json": json.dumps(audit, indent=2),
        "motor_assembly_cadquery.py": _cadquery_script(params),
        "shaft_and_brackets_build123d.py": _build123d_script(params),
        "assembly_inspect_freecad.py": _freecad_script(params),
        "pulley_and_spacer.scad": _openscad_script(params),
        "motor_em_pyleecan.py": _pyleecan_script(params),
        "shaft_torsion_calculix.inp": _calculix_inp(params, precheck),
        "optimize_glb_pipeline.sh": _optimize_glb_sh(),
        "viewer_threejs_and_model_viewer.html": _viewer_html(params, audit),
    }

    written: list[Path] = []
    for fname, content in files.items():
        fp = out / fname
        fp.write_text(content, encoding="utf-8")
        written.append(fp)
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="Open-source CAD/CAE/Web3D workbench builder & shaft interference tester")
    ap.add_argument("--demo", action="store_true", help="Run baseline vs +4 mm shaft-diameter propagation demo")
    ap.add_argument("--shaft-od", type=float, default=26.0, help="Baseline shaft OD (mm)")
    ap.add_argument("--test-shaft-diameter", type=float, default=None, help="New shaft OD (mm) for interference test")
    ap.add_argument("--auto-propagate", action="store_true", help="Propagate shaft OD change across coupled bores/seats")
    ap.add_argument("--peak-torque", type=float, default=60.0, help="Peak torque for hollow-shaft pre-check (Nm)")
    ap.add_argument("--out-dir", type=str, default=None, help="Export 9-file multi-tool bundle to directory")
    args = ap.parse_args()

    base = MotorAssemblyParams(shaft_od_mm=args.shaft_od, bearing_id_mm=args.shaft_od, rotor_bore_mm=args.shaft_od,
                               output_flange_bore_mm=round(args.shaft_od + 0.01, 4), peak_torque_nm=args.peak_torque)
    if args.demo:
        base_audit = audit_assembly_interference(base)
        _, raw_audit = propagate_shaft_diameter(base, base.shaft_od_mm + 4.0, auto_propagate=False)
        _, prop_audit = propagate_shaft_diameter(base, base.shaft_od_mm + 4.0, auto_propagate=True)
        pre = compute_hollow_shaft_precheck(base.shaft_od_mm, base.shaft_id_mm, base.peak_torque_nm, base.yield_mpa)
        print(f"[Baseline] shaft={base.shaft_od_mm}mm | interferences={base_audit['interference_count']} | ok={base_audit['all_checks_ok']}")
        print(f"[+4mm RAW] interferences={raw_audit['interference_count']} | mismatched={raw_audit['mismatched_parts']}")
        print(f"[+4mm PROPAGATED] interferences={prop_audit['interference_count']} | ok={prop_audit['all_checks_ok']}")
        print(f"[Precheck ({pre['solver_status']})] vm={pre['von_mises_mpa']} MPa | SF={pre['safety_factor']}")
        return

    if args.test_shaft_diameter is not None:
        active, report = propagate_shaft_diameter(base, args.test_shaft_diameter, auto_propagate=args.auto_propagate)
    else:
        active, report = base, audit_assembly_interference(base)

    report["hollow_shaft_precheck"] = compute_hollow_shaft_precheck(
        active.shaft_od_mm, active.shaft_id_mm, active.peak_torque_nm, active.yield_mpa
    )
    print(json.dumps(report, indent=2))
    if args.out_dir:
        paths = export_opensource_workbench_bundle(active, args.out_dir)
        print(f"Exported {len(paths)} files to {args.out_dir}")


if __name__ == "__main__":
    main()
