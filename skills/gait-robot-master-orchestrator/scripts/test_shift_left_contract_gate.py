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
    def test_live_repo_all_15_gates_pass_fast(self) -> None:
        res = sl.run_shift_left_gate(REPO_ROOT)
        self.assertTrue(res["passed"], f"Shift-left gate failed: {res['failed_gates']} -> {res['gates']}")
        self.assertEqual(res["gates_passed"], 15)
        self.assertEqual(res["gates_total"], 15)
        self.assertLess(res["elapsed_ms"], 15000.0)

    def test_sl15_catches_missing_firmware_and_length_adjuster(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            critic_dst = root / "skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py"
            critic_dst.parent.mkdir(parents=True)
            critic_dst.write_text(
                (REPO_ROOT / "skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            rdir = root / "samples/heavy-48v-gait-assist"
            (rdir / "cad").mkdir(parents=True)
            (rdir / "cad/stub.py").write_text("# empty heavy robot\n", encoding="utf-8")
            res = sl._check_sl15_new_robot_completeness_and_adversarial_critic(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("CRIT-01", joined)
            self.assertIn("CRIT-06", joined)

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
            bom_p.write_text("23.0:1 QDD-225B PEL-127 PEL-128 PEL-129 M6×25 Gr 12.9\n", encoding="utf-8")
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

    def test_sl11_catches_phantom_connectors_cross_contam_and_collisions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            # Minimal GaitLite eBOM contaminated with EXO PN
            gw_ebom = root / "samples/gaitlite-w1-daily-wearable/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"
            gw_ebom.parent.mkdir(parents=True)
            gw_ebom.write_text(
                '{"all_checks_ok": true, "profile": "gaitlite_w1", "ebom": [{"pn": "PEL-101"}]}',
                encoding="utf-8",
            )
            # Audit with colliding pair
            exo_aud = root / "samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_full_assembly_audit.json"
            exo_aud.parent.mkdir(parents=True)
            exo_aud.write_text(
                '{"colliding_pair_count": 2, "all_12_dofs_present": true}',
                encoding="utf-8",
            )
            # Wire harness cutlist with phantom XT90 & MegaFit
            cut = root / "samples/exo-12dof-sci-rehab/release_dossier/stages/C_electrical_harness/wire_harness_cutlist.csv"
            cut.parent.mkdir(parents=True)
            cut.write_text("W1,BAT,HUB,power,2,10,0.3,0.35,0.2,40,30,False,XT90-M,MegaFit-2P\n", encoding="utf-8")

            res = sl._check_sl11_part_module_full_assembly_parity(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("PEL-101", joined)
            self.assertIn("colliding_pair_count=2", joined)
            self.assertIn("XT90", joined)
            self.assertIn("MegaFit", joined)

    def test_sl12_catches_short_engagement_black_ox_and_plastic_nordlock(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            exo_ebom = root / "samples/exo-12dof-sci-rehab/release_dossier/stages/B_mech_ebom/master_assembly_ebom.json"
            exo_ebom.parent.mkdir(parents=True)
            exo_ebom.write_text(
                '{"fastener_audit": ['
                '{"joint_id": "J-TEST-SHORT", "size": "M6", "substrate": "Al 7075-T651", "bolt_length_mm": 18.0, "clamp_stack_mm": 10.0, "washer_thickness_mm": 2.2, "effective_engagement_mm": 5.8, "retention": "Dry Nord-Lock X6", "ok": false},'
                '{"joint_id": "J-TEST-CUFF", "size": "M4", "substrate": "DIN 985 Nylock (PA12-CF)", "bolt_length_mm": 14.0, "clamp_stack_mm": 7.5, "washer_thickness_mm": 1.6, "effective_engagement_mm": 4.9, "retention": "Nord-Lock X4", "ok": true}'
                '], "parts": [{"part_no": "FST-BAD", "name": "M6x18", "material_or_std": "ISO 4762 Gr 12.9 Black Ox"}]}',
                encoding="utf-8",
            )
            res = sl._check_sl12_fastener_stackup_and_hardware_parity(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("short engagement", joined)
            self.assertIn("Nord-Lock forbidden on plastic cuff", joined)
            self.assertIn("DIN 9021", joined)
            self.assertIn("Black Ox forbidden", joined)

    def test_sl14_catches_silk_overflow_unmapped_bom_and_step_interference(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            aud = root / "samples/PCB_GERBER_IPC356_AND_POSTROUTE_AUDIT.json"
            aud.parent.mkdir(parents=True)
            aud.write_text(
                '[{"board": "b_bad", "gerber_netcheck": {"ok": true, "shorts_count": 0, "opens_count": 0, "undrilled_count": 0, "no_copper_count": 0}, '
                '"zip_netcheck_ok": false, "silk_audit": {"top": {"silk_outside_outline_mm2": 3.1}, "bottom": {"silk_outside_outline_mm2": 0.0}}, '
                '"postroute": {"total_vias": 0, "via_dfm": {"single_via_power_nets": [{"net": "V48_RAW", "via_count": 1}]}}}]',
                encoding="utf-8",
            )
            man = root / "samples/heavy-48v-gait-assist/fab_release/PCBA_ORDERING_MANIFEST.json"
            man.parent.mkdir(parents=True)
            man.write_text(
                '{"all_boards_ready_to_order": false, "boards": [{"board": "b_bad", "ready_to_order": false, "unmapped_parts": ["F_TEST"], '
                '"drc_errors": 0, "drc_unconnected": 0, "erc_errors": 0, "ordering_zip": "missing.zip"}]}',
                encoding="utf-8",
            )
            fit = root / "samples/heavy-48v-gait-assist/cad/ecad_mcad_step_fit_audit.json"
            fit.parent.mkdir(parents=True)
            fit.write_text(
                '{"all_ok": false, "coplanar_dual_board_layout": {"board_to_board_z_gap_mm": 0.0}, '
                '"ts106_fit_validations": {"titanstride_h48_hub_8l": {"ok": false, "interference_vol_mm3": 12.5, '
                '"enclosure_hygiene": {"solid_count": 2, "invalid_solids": 0}}}}',
                encoding="utf-8",
            )
            res = sl._check_sl14_fab_gerber_zip_and_ecad_mcad_step_fit(root)
            self.assertFalse(res["passed"])
            joined = "\n".join(res["errors"])
            self.assertIn("silk_outside_outline_mm2", joined)
            self.assertIn("zip_netcheck_ok", joined)
            self.assertIn("unmapped_parts", joined)
            self.assertIn("interference_vol_mm3=12.5", joined)
            self.assertIn("solid_count=2", joined)
            self.assertIn("postroute.total_vias=0", joined)
            self.assertIn("single_via_power_nets", joined)
            self.assertIn("titanstride_h48_joint_6l", joined)

    def test_sl2_catches_stale_drc_after_pcb_mutation(self) -> None:
        import hashlib, json
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            manifest_entries = []
            for rel in sl.PRODUCTION_PCBS:
                pcb_p = root / rel
                drc_rel = rel.replace(".kicad_pcb", "_drc.json")
                drc_p = root / drc_rel
                pcb_p.parent.mkdir(parents=True, exist_ok=True)
                pcb_p.write_text('(kicad_pcb "J_CUFF_FIT" "J_HEEL_CUP")\n', encoding="utf-8")
                drc_p.write_text('{"violations": [], "unconnected_items": []}\n', encoding="utf-8")
                manifest_entries.append({
                    "pcb_rel": rel,
                    "drc_rel": drc_rel,
                    "pcb_sha256": hashlib.sha256(pcb_p.read_bytes()).hexdigest(),
                    "drc_sha256": hashlib.sha256(drc_p.read_bytes()).hexdigest(),
                    "error_count": 0,
                    "unconnected_count": 0,
                })
            for fw_rel in (
                "samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h",
                "samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h",
            ):
                fp = root / fw_rel
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text("// stub\n", encoding="utf-8")
            (root / "samples/pcb_kicad_drc_manifest.json").write_text(
                json.dumps({"boards": manifest_entries}), encoding="utf-8"
            )
            # Clean before mutation
            ok_res = sl._check_sl2_firmware_pcb_drc(root)
            self.assertTrue(ok_res["passed"], ok_res["errors"])
            self.assertEqual(ok_res["drc_reports_checked"], 10)
            # Mutate one .kicad_pcb -> SL-2 must catch stale DRC
            mut_p = root / sl.PRODUCTION_PCBS[0]
            mut_p.write_text('(kicad_pcb "J_CUFF_FIT" "J_HEEL_CUP" "CHANGED")\n', encoding="utf-8")
            bad_res = sl._check_sl2_firmware_pcb_drc(root)
            self.assertFalse(bad_res["passed"])
            self.assertTrue(any("Stale DRC report" in e for e in bad_res["errors"]), bad_res["errors"])


if __name__ == "__main__":
    unittest.main()
