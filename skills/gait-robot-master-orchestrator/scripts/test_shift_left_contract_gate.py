#!/usr/bin/env python3
"""Unit & fault-injection tests for shift_left_contract_gate.py (pure Python 3 stdlib)."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import shift_left_contract_gate as sl  # noqa: E402


class TestShiftLeftContractGate(unittest.TestCase):
    def test_live_repo_all_10_gates_pass_fast(self) -> None:
        res = sl.run_shift_left_gate(REPO_ROOT)
        self.assertTrue(res["passed"], f"Shift-left gate failed: {res['failed_gates']} -> {res['gates']}")
        self.assertEqual(res["gates_passed"], 10)
        self.assertEqual(res["gates_total"], 10)
        self.assertLess(res["elapsed_ms"], 10000.0)

    def test_sl3_catches_pad_inside_2xmopp_keepout(self) -> None:
        synthetic_pcb = """
(kicad_pcb (version 20240108)
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal))
  (footprint "Diode_SMD:D_SOD-323"
    (at 100.8 79.6 0)
    (property "Reference" "D_CUFF_ESD")
    (pad "1" smd roundrect (at -1.05 0) (size 0.6 0.5) (layers "F.Cu" "F.Paste" "F.Mask"))
    (pad "2" smd roundrect (at 1.05 0) (size 0.6 0.5) (layers "F.Cu" "F.Paste" "F.Mask"))
  )
  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu")
    (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))
    (polygon (pts (xy 98.0 6.0) (xy 101.5 6.0) (xy 101.5 90.0) (xy 98.0 90.0)))
  )
)
"""
        hits = sl.find_keepout_pad_violations(synthetic_pcb, "synthetic.kicad_pcb")
        self.assertGreaterEqual(len(hits), 1)
        self.assertTrue(any("D_CUFF_ESD.1" in h for h in hits), hits)

    def test_sl3_allows_pad_outside_keepout(self) -> None:
        synthetic_pcb = """
(kicad_pcb (version 20240108)
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal))
  (footprint "Connector_JST:SM05B"
    (at 68.2 4.2 180)
    (property "Reference" "J_CUFF_FIT")
    (pad "1" smd rect (at -2.5 0) (size 0.6 1.2) (layers "F.Cu" "F.Mask"))
  )
  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu")
    (keepout (tracks not_allowed) (vias not_allowed) (pads allowed))
    (polygon (pts (xy 98.0 6.0) (xy 101.5 6.0) (xy 101.5 90.0) (xy 98.0 90.0)))
  )
)
"""
        self.assertEqual(sl.find_keepout_pad_violations(synthetic_pcb, "ok.kicad_pcb"), [])

    def test_sl3_rotation_math_catches_rotated_pad_inside_keepout(self) -> None:
        # Footprint at (97.5, 50.0) rotated 180 deg, pad at (-2.0, 0) -> world (99.5, 50.0) INSIDE (98..101.5)
        synthetic_pcb = """
(kicad_pcb (version 20240108)
  (layers (0 "F.Cu" signal))
  (footprint "R:R_0402"
    (at 97.5 50.0 180)
    (property "Reference" "R_ROT")
    (pad "1" smd rect (at -2.0 0) (size 0.5 0.5) (layers "F.Cu"))
  )
  (zone (net 0) (net_name "") (layers "F.Cu")
    (keepout (tracks not_allowed))
    (polygon (pts (xy 98.0 6.0) (xy 101.5 6.0) (xy 101.5 90.0) (xy 98.0 90.0)))
  )
)
"""
        hits = sl.find_keepout_pad_violations(synthetic_pcb, "rot.kicad_pcb")
        self.assertEqual(len(hits), 1)
        self.assertIn("R_ROT.1 (99.50,50.00)", hits[0])

    def test_sl1_catches_wolfrom_gear_ratio_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            asm_dir = root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies"
            asm_dir.mkdir(parents=True)
            (asm_dir / "asm200_qdd_joint_actuator.py").write_text(
                "Z_S1, Z_P1, Z_R1 = 30, 15, 60\nZ_P, Z_R = 12, 54\nFST_Q01_M6_Output_1\n",
                encoding="utf-8",
            )
            bom_p = root / "skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py"
            bom_p.parent.mkdir(parents=True)
            bom_p.write_text("23.0:1 QDD-225B PEL-127 PEL-128 PEL-129 M6×18 Gr 12.9\n", encoding="utf-8")
            man_p = root / "samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts/PRINT_3DP_MANIFEST.json"
            man_p.parent.mkdir(parents=True)
            man_p.write_text('{"exported_stl_files": 1, "watertight_count": 1, "fits_250mm_count": 1, "parts": []}', encoding="utf-8")
            res = sl._check_sl1_cad_ebom_3dp(root)
            self.assertFalse(res["passed"])
            self.assertTrue(any("ratio drift" in e for e in res["errors"]), res["errors"])

    def test_sl4_catches_static_pressure_over_landis_limit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            c_p = root / "samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h"
            py_p = root / "skills/gait-robot-interactive-simulator/scripts/render_myosuite_cuff_slip_interlock.py"
            c_p.parent.mkdir(parents=True)
            py_p.parent.mkdir(parents=True)
            c_p.write_text(
                "#define CUFF_FSR_MIN_KPA 2.5f\n"
                "#define CUFF_FSR_STATIC_MAX_KPA 6.5f\n"
                "#define CUFF_FSR_MAX_KPA 25.0f\n"
                "#define CUFF_STATIC_RELIEF_S 1800.0f\n",
                encoding="utf-8",
            )
            py_p.write_text(
                "CUFF_FSR_MIN_KPA = 2.5\n"
                "CUFF_FSR_STATIC_MAX_KPA = 6.5\n"
                "CUFF_FSR_MAX_KPA = 25.0\n"
                "CUFF_STATIC_RELIEF_S = 1800.0\n",
                encoding="utf-8",
            )
            res = sl._check_sl4_safety_constants_ssot(root)
            self.assertFalse(res["passed"])
            self.assertTrue(any("Landis" in e for e in res["errors"]), res["errors"])

    def test_sl7_catches_hardcoded_local_home_path(self) -> None:
        forbidden = "/" + "Users" + "/dev/project/asset.gif"
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "bad_report.json").write_text(f'{{"path": "{forbidden}"}}', encoding="utf-8")
            res = sl._check_sl7_portable_paths(root)
            self.assertFalse(res["passed"])
            self.assertTrue(any("bad_report.json" in e for e in res["errors"]), res["errors"])

    def test_sl9_catches_dup_dict_key_undef_name_and_mutable_default(self) -> None:
        bad_src = (
            "def f(x=[]):\n"
            "    d = {'a': 1, 'a': 2}\n"
            "    try:\n"
            "        return missing_var + d['a']\n"
            "    except:\n"
            "        return 0\n"
        )
        hits = sl.scan_python_ast_hygiene(bad_src, "bad.py")
        joined = "\n".join(hits)
        self.assertIn("MUTABLE_DEFAULT", joined)
        self.assertIn("DUP_DICT_KEY", joined)
        self.assertIn("BARE_EXCEPT", joined)
        self.assertIn("UNDEF_NAME", joined)

    def test_sl9_allows_clean_python(self) -> None:
        clean_src = (
            "import math\n"
            "def f(x=None):\n"
            "    return math.sqrt(4.0) if x is None else float(x)\n"
        )
        self.assertEqual(sl.scan_python_ast_hygiene(clean_src, "clean.py"), [])


if __name__ == "__main__":
    unittest.main()
