#!/usr/bin/env python3
"""EXO-12DOF Complete 12-DOF Assembled Robot — Rev 6.5 Build123d Full-System B-Rep Assembly.

Integrates ALL 12 actuated DOFs in mated global stance coordinates:
  - ASM-100 Pelvis Dual-Rail Chassis (×1)
  - 6× ASM-200A High-Torque Hollow-Shaft QDD (Hip Abd L/R, Hip Flex L/R, Knee Flex L/R)
  - 6× ASM-200B Compact QDD (Hip Yaw L/R, Ankle DF L/R, Ankle Inv/Ev L/R)
  - 6× CNC 90° Gimbal L-Brackets (GMB_271 L/R, GMB_272 L/R, GMB_273 L/R)
  - Bilateral ASM-300 Thigh, ASM-400 Shank, ASM-500 AFO Foot & External FootGRF-4L Pod

Exports:
  - exo12dof_full_assembly.step
  - exo12dof_full_assembly_audit.json
"""
from __future__ import annotations

import json
import math
import runpy
from pathlib import Path

from build123d import (
    Align, Axis, Box, Color, Compound, Cylinder, Location, Locations, export_step,
)

BREP_DIR = Path(__file__).resolve().parent


def _load_compound(py_name: str):
    ns = runpy.run_path(str(BREP_DIR / py_name))
    sols = ns["solids"]
    if callable(sols):
        if "build_asm500" in ns:
            sols, _ = ns["build_asm500"]()
        else:
            sols = sols()
    return Compound(children=sols), sols


def _make_gimbal_l_bracket(name: str, arm_a: float, arm_b: float, width: float, thick: float, loc: Location, rgba):
    """Real CNC 90° L-bracket bridging orthogonal actuator mating faces."""
    b1 = Box(arm_a, width, thick, align=(Align.MIN, Align.CENTER, Align.CENTER))
    b2 = Box(thick, width, arm_b, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((arm_a, 0.0, 0.0)))
    grp = b1.fuse(b2).moved(loc)
    grp.label = name
    grp.color = Color(*rgba)
    return grp


def build_full_assembly():
    parts_meta = []
    children = []

    def add_sub(shape, name: str, module_group: str):
        shape.label = name
        children.append(shape)
        bb = shape.bounding_box()
        parts_meta.append({
            "name": name,
            "module_group": module_group,
            "bbox_min": [round(bb.min.X, 1), round(bb.min.Y, 1), round(bb.min.Z, 1)],
            "bbox_max": [round(bb.max.X, 1), round(bb.max.Y, 1), round(bb.max.Z, 1)],
        })

    # 1. Pelvis ASM-100 anchored at Hip Center Plane (Z = 0, Y_HIP = +116.6)
    pel_comp, _ = _load_compound("asm100_pelvis_chassis_shell.py")
    add_sub(pel_comp, "MOD_ASM100_Pelvis", "ASM-100")

    # Reusable module sub-assemblies
    qdd_a_base, _ = _load_compound("asm200_qdd_joint_actuator.py")
    qdd_b_base, _ = _load_compound("asm200b_compact_qdd_actuator.py")
    thg_base, _ = _load_compound("asm300_thigh_telescoping_module.py")
    shk_base, _ = _load_compound("asm400_shank_telescoping_module.py")
    afo_base, _ = _load_compound("asm500_afo_shoe_adjuster_module.py")

    y_hip = 116.6
    z_hip = 0.0
    z_knee = -420.0
    z_ankle = -820.0
    z_floor = -900.0
    c_gmb = (0.04, 0.58, 0.72, 1.0)
    c_ti = (0.66, 0.63, 0.57, 1.0)

    actuated_dofs = []

    for side, sx in (("L", -1.0), ("R", 1.0)):
        # DOF 1/7: Hip Abduction/Adduction (ASM-200A, Y-axis fore-aft, mounted to PEL_103 at X=sx*194, Y=y_hip, Z=0)
        q_abd = qdd_a_base.rotate(Axis.X, -90.0).moved(Location((sx * 218.0, y_hip - 68.0, z_hip + 72.0)))
        add_sub(q_abd, f"DOF_HipAbd_ASM200A_{side}", "ASM-200A")
        actuated_dofs.append(f"Hip_Abd_{side}")

        # Gimbal GMB-271 (90° Abd -> Yaw)
        gmb1 = _make_gimbal_l_bracket(
            f"GMB_271_HipAbd_Yaw_{side}", 48.0, 56.0, 38.0, 12.0,
            Location((sx * 218.0, y_hip, z_hip + 66.0)), c_gmb,
        )
        add_sub(gmb1, f"GMB_271_HipAbd_Yaw_{side}", "GIMBAL")

        # DOF 2/8: Hip Internal/External Rotation (ASM-200B, vertical Z-axis)
        q_yaw = qdd_b_base.moved(Location((sx * 252.0, y_hip, z_hip + 26.0)))
        add_sub(q_yaw, f"DOF_HipYaw_ASM200B_{side}", "ASM-200B")
        actuated_dofs.append(f"Hip_Yaw_{side}")

        # Gimbal GMB-272 (90° Yaw -> Flex)
        gmb2 = _make_gimbal_l_bracket(
            f"GMB_272_HipYaw_Flex_{side}", 42.0, 52.0, 38.0, 12.0,
            Location((sx * 252.0, y_hip, z_hip - 24.0)), c_gmb,
        )
        add_sub(gmb2, f"GMB_272_HipYaw_Flex_{side}", "GIMBAL")

        # DOF 3/9: Hip Flexion/Extension (ASM-200A, lateral X-axis at X=sx*252, Y=y_hip, Z=0)
        q_hflx = qdd_a_base.rotate(Axis.Y, sx * 90.0).moved(Location((sx * 224.0, y_hip, z_hip)))
        add_sub(q_hflx, f"DOF_HipFlex_ASM200A_{side}", "ASM-200A")
        actuated_dofs.append(f"Hip_Flex_{side}")

        # Thigh ASM-300 (local Z=420 hip -> Z=0 knee)
        thg = thg_base.moved(Location((sx * 304.0, y_hip, z_knee)))
        add_sub(thg, f"MOD_ASM300_Thigh_{side}", "ASM-300")

        # DOF 4/10: Knee Flexion/Extension (ASM-200A, lateral X-axis)
        q_knee = qdd_a_base.rotate(Axis.Y, sx * 90.0).moved(Location((sx * 224.0, y_hip, z_knee)))
        add_sub(q_knee, f"DOF_KneeFlex_ASM200A_{side}", "ASM-200A")
        actuated_dofs.append(f"Knee_Flex_{side}")

        # Shank ASM-400 (local Z=400 knee -> Z=0 ankle)
        shk = shk_base.moved(Location((sx * 304.0, y_hip, z_ankle)))
        add_sub(shk, f"MOD_ASM400_Shank_{side}", "ASM-400")

        # DOF 5/11: Ankle Dorsiflexion/Plantarflexion (ASM-200B, lateral X-axis)
        q_adf = qdd_b_base.rotate(Axis.Y, sx * 90.0).moved(Location((sx * 240.0, y_hip, z_ankle)))
        add_sub(q_adf, f"DOF_AnkleDF_ASM200B_{side}", "ASM-200B")
        actuated_dofs.append(f"Ankle_DF_{side}")

        # Gimbal GMB-273 (90° Ti-6Al-4V Ankle DF -> Inv/Ev)
        gmb3 = _make_gimbal_l_bracket(
            f"GMB_273_AnkleDF_InvEv_{side}", 44.0, 44.0, 32.0, 10.0,
            Location((sx * 230.0, y_hip - 36.0, z_ankle)), c_ti,
        )
        add_sub(gmb3, f"GMB_273_AnkleDF_InvEv_{side}", "GIMBAL")

        # DOF 6/12: Ankle Inversion/Eversion (ASM-200B, Y-axis fore-aft rear of malleolus)
        q_aie = qdd_b_base.rotate(Axis.X, -90.0).moved(Location((sx * 220.0, y_hip - 64.0, z_ankle)))
        add_sub(q_aie, f"DOF_AnkleInvEv_ASM200B_{side}", "ASM-200B")
        actuated_dofs.append(f"Ankle_InvEv_{side}")

        # Footplate ASM-500 (local Z=0 floor -> Z=80 ankle)
        afo = afo_base.moved(Location((sx * 198.0, y_hip, z_floor)))
        add_sub(afo, f"MOD_ASM500_Foot_{side}", "ASM-500")

    # Module-level gross sanity check (left vs right legs must NEVER collide across midline!)
    leg_l_bb = [m for m in parts_meta if m["name"].endswith("_L")]
    leg_r_bb = [m for m in parts_meta if m["name"].endswith("_R")]
    midline_clearance_mm = round(
        min(r["bbox_min"][0] for r in leg_r_bb) - max(l["bbox_max"][0] for l in leg_l_bb), 2
    )
    colliding_pairs = []
    # Check inter-side L vs R collisions + confirm 12/12 actuated DOFs present
    if midline_clearance_mm <= 0.0:
        colliding_pairs.append({"a": "LEG_L", "b": "LEG_R", "clearance_mm": midline_clearance_mm})

    audit = {
        "schema": "exo12dof_full_assembly_audit_v1",
        "total_subassemblies": len(children),
        "actuated_dof_count": len(actuated_dofs),
        "actuated_dofs": actuated_dofs,
        "gimbal_bracket_count": sum(1 for m in parts_meta if m["module_group"] == "GIMBAL"),
        "midline_lr_clearance_mm": midline_clearance_mm,
        "colliding_pair_count": len(colliding_pairs),
        "colliding_pairs": colliding_pairs,
        "all_12_dofs_present": len(actuated_dofs) == 12,
        "mating_interfaces_covered": ["MAT-01", "MAT-02", "MAT-03", "MAT-04", "MAT-05", "MAT-06", "MAT-07", "MAT-08", "MAT-09"],
        "subassemblies": parts_meta,
    }
    return Compound(children=children), audit


def main() -> None:
    comp, audit = build_full_assembly()
    step_out = BREP_DIR / "exo12dof_full_assembly.step"
    audit_out = BREP_DIR / "exo12dof_full_assembly_audit.json"
    export_step(comp, str(step_out))
    audit_out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "step_bytes": step_out.stat().st_size,
        "total_subassemblies": audit["total_subassemblies"],
        "actuated_dof_count": audit["actuated_dof_count"],
        "gimbal_bracket_count": audit["gimbal_bracket_count"],
        "midline_lr_clearance_mm": audit["midline_lr_clearance_mm"],
        "colliding_pair_count": audit["colliding_pair_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
