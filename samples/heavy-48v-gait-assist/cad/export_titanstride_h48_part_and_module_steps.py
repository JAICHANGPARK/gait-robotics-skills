#!/usr/bin/env python3
"""Export modular sub-assembly STEP files (ASM100..500) and unique CNC/machined
fabrication part STEP files from TitanStride-H48 Rev 2.1 Build123d B-Rep assembly.

Runs via:
  uv run --offline --with build123d python \
    samples/heavy-48v-gait-assist/cad/export_titanstride_h48_part_and_module_steps.py
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Dict, List

from build123d import Compound, export_step

CAD_DIR = pathlib.Path(__file__).resolve().parent
if str(CAD_DIR) not in sys.path:
    sys.path.insert(0, str(CAD_DIR))

import build_titanstride_h48_cad as cad  # noqa: E402

MOD_DIR = CAD_DIR / "modules_step"
CNC_DIR = CAD_DIR / "parts_cnc_step"


def _export_group(name: str, solids: List, out_path: pathlib.Path) -> Dict:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    comp = Compound(children=solids) if len(solids) > 1 else solids[0]
    export_step(comp, str(out_path))
    bb = comp.bounding_box()
    return {
        "file": out_path.name,
        "solid_count": len(solids),
        "size_kb": round(out_path.stat().st_size / 1024.0, 1),
        "dims_mm": [round(float(bb.size.X), 2), round(float(bb.size.Y), 2), round(float(bb.size.Z), 2)],
    }


def main() -> int:
    MOD_DIR.mkdir(parents=True, exist_ok=True)
    CNC_DIR.mkdir(parents=True, exist_ok=True)
    parts, _spec = cad.build_assembly()

    # 1. 5 modular sub-assembly STEP files
    module_rules = [
        ("ASM100_Pelvis_Backpack_Battery_Bay", lambda n: n.startswith(("TS_101", "TS_102", "TS_103", "TS_104", "TS_105", "TS_106", "TS_107", "TS_108", "TS_109", "TS_110"))),
        ("ASM200_Drivetrain_QDD_Guards", lambda n: n.startswith(("TS_201", "TS_202", "TS_203", "TS_204", "TS_205", "FST_Hip", "FST_Knee", "FST_Ankle"))),
        ("ASM300_Thigh_Frame_KAFO_Orthosis", lambda n: n.startswith(("TS_301", "TS_302", "FST_ThighDock"))),
        ("ASM400_Shank_Frame_AFO_Orthosis", lambda n: n.startswith(("TS_401", "TS_402", "FST_ShankDock"))),
        ("ASM500_Ankle_Stirrup_Footplate_HeelCup", lambda n: n.startswith(("TS_501", "TS_502", "TS_503"))),
    ]
    mod_index = []
    for mname, fn in module_rules:
        sols = [s for s, m in parts if fn(m["name"])]
        if sols:
            mod_index.append(_export_group(mname, sols, MOD_DIR / f"{mname}.step"))

    # 2. Unique CNC / structural / drivetrain fabrication part STEP files (exclude FST_* clones & _R mirrors of _L)
    cnc_index = []
    for s, m in parts:
        nm = m["name"]
        if nm.startswith("FST_"):
            continue
        if nm.endswith("_R"):
            continue
        if m.get("printable_3dp"):
            continue
        if nm == "TS_105_Battery_15S4P_32700":
            # Include pack envelope STEP for mechanical bay fit-check
            pass
        info = _export_group(nm, [s], CNC_DIR / f"{nm}.step")
        info["material"] = m["material"]
        info["mass_kg"] = m["mass_kg"]
        cnc_index.append(info)

    summary = {
        "robot": "TitanStride-H48 Rev 2.5",
        "modules": mod_index,
        "cnc_parts": cnc_index,
    }
    idx_path = CNC_DIR / "CNC_STEP_INDEX.json"
    idx_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported {len(mod_index)} module STEPs + {len(cnc_index)} unique CNC/structural part STEPs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
