#!/usr/bin/env python3
"""Unit tests for pcba_manufacturing_release_packager.py (pure Python 3 stdlib)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcba_manufacturing_release_packager as pk  # noqa: E402


class TestPcbaPackager(unittest.TestCase):
    def test_01_maps_known_ics_and_passives(self) -> None:
        self.assertEqual(pk.resolve_part("U_MCU", "STM32G474RET6", "LQFP-64")[0], "STMicroelectronics")
        self.assertEqual(pk.resolve_part("U_5V", "LM5164DDAR", "SOIC-8")[1], "LM5164DDAR")
        self.assertEqual(pk.resolve_part("R_BIAS", "12.4k_1%", "R_0402")[0], "Yageo")
        self.assertEqual(pk.resolve_part("C_VCAP1", "4.7uF", "C_0603")[0], "Murata")
        self.assertEqual(pk.resolve_part("D_BTST1", "BAT54WS", "D_SOD-323")[1], "BAT54WS,115")
        self.assertEqual(
            pk.resolve_part("J_CUFF_FIT", "CUFF_FIT_5P", "JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal"),
            ("JST", "SM05B-GHS-TB(LF)(SN)", "C189625"),
        )
        self.assertEqual(
            pk.resolve_part("J_HEEL_CUP", "HEEL_CUP_2P", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal"),
            ("JST", "SM02B-GHS-TB(LF)(SN)", "C189622"),
        )

    def test_02_packages_zip_and_gates_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            pcb = t / "b.kicad_pcb"
            pcb.write_text(
                '(kicad_pcb (version 20260101)\n'
                '\t(footprint "Package_SO:SOIC-8" (layer "F.Cu")\n'
                '\t\t(property "Reference" "U_CAN")\n'
                '\t\t(property "Value" "TCAN1044VDRQ1")\n'
                '\t\t(pad "1" smd rect (net "CAN_TX"))\n'
                '\t)\n'
                '\t(footprint "Resistor_SMD:R_0402" (layer "F.Cu")\n'
                '\t\t(property "Reference" "R_CAN_STB")\n'
                '\t\t(property "Value" "10k")\n'
                '\t\t(pad "1" smd rect (net "GND"))\n'
                '\t)\n'
                ')',
                encoding="utf-8",
            )
            gdir = t / "gerbers"
            gdir.mkdir()
            (gdir / "b-F_Cu.gtl").write_text("G04*", encoding="utf-8")
            pos = t / "b_pos.csv"
            pos.write_text("Ref,Val,Package,PosX,PosY,Rot,Side\nU_CAN,TCAN1044VDRQ1,SOIC-8,10,20,0,top\n", encoding="utf-8")
            drc = t / "drc.json"
            drc.write_text(json.dumps({"violations": [], "unconnected_items": []}), encoding="utf-8")
            erc = t / "erc.json"
            erc.write_text(json.dumps({"sheets": [{"violations": []}]}), encoding="utf-8")
            aud = t / "audit.json"
            aud.write_text(json.dumps({"all_checks_ok": True}), encoding="utf-8")

            res = pk.package_board_release(
                "test_b", pcb, gdir, pos, drc, erc, aud, t / "out", 4, "2 oz"
            )
            self.assertTrue(res["ready_to_order"])
            self.assertEqual(res["unmapped_parts"], [])
            with zipfile.ZipFile(res["ordering_zip"]) as zf:
                names = set(zf.namelist())
                self.assertIn("gerbers/b-F_Cu.gtl", names)
                self.assertIn("test_b_BOM_JLCPCB_Orderable.csv", names)
                self.assertIn("test_b_CPL_JLCPCB.csv", names)

    def test_03_auto_soldermask_and_post_processing_notes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            pcb = t / "black_board.kicad_pcb"
            pcb.write_text(
                '(kicad_pcb (version 20260101)\n'
                '\t(setup (stackup\n'
                '\t\t(layer "F.Mask"\n'
                '\t\t\t(type "Top Solder Mask")\n'
                '\t\t\t(color "Black")\n'
                '\t\t)\n'
                '\t))\n'
                '\t(footprint "Resistor_SMD:R_0402" (layer "F.Cu")\n'
                '\t\t(property "Reference" "R1")\n'
                '\t\t(property "Value" "10k")\n'
                '\t\t(pad "1" smd rect (net "GND"))\n'
                '\t)\n'
                ')',
                encoding="utf-8",
            )
            gdir = t / "gerbers"
            gdir.mkdir()
            (gdir / "b-F_Cu.gtl").write_text("G04*", encoding="utf-8")
            pos = t / "b_pos.csv"
            pos.write_text("Ref,Val,Package,PosX,PosY,Rot,Side\nR1,10k,R_0402,10,20,0,top\n", encoding="utf-8")
            drc = t / "drc.json"
            drc.write_text(json.dumps({"violations": [], "unconnected_items": []}), encoding="utf-8")
            erc = t / "erc.json"
            erc.write_text(json.dumps({"sheets": [{"violations": []}]}), encoding="utf-8")
            aud = t / "audit.json"
            aud.write_text(json.dumps({"all_checks_ok": True}), encoding="utf-8")

            res = pk.package_board_release(
                "black_b", pcb, gdir, pos, drc, erc, aud, t / "out", 4, "3 oz"
            )
            self.assertTrue(res["ready_to_order"])
            with zipfile.ZipFile(res["ordering_zip"]) as zf:
                fab_txt = zf.read("black_b_FAB_STACKUP_AND_IMPEDANCE.md").decode("utf-8")
                self.assertIn("Matte Black", fab_txt)
                self.assertIn("IPC-CC-830C", fab_txt)
                self.assertIn("IPC-4761 Type VII", fab_txt)
                self.assertIn("Formex GK-17", fab_txt)

    def test_04_hv_hybrid_polymer_and_80v_no_50v_downgrade(self) -> None:
        self.assertEqual(
            pk.resolve_part("C_48_BULK1", "100uF_100V", "CP_Elec_10x10.5"),
            ("Panasonic", "EEH-ZC2A101P", "C2895610"),
        )
        self.assertEqual(
            pk.resolve_part("C_48_BULK2", "47uF_100V", "CP_Elec_8x10.5"),
            ("Nippon Chemi-Con", "HHXC101ARA470MHA0G", "C2895612"),
        )
        # MUST NEVER silently downgrade 80V to 50V!
        mfr, mpn, _lcsc = pk.resolve_part("C_48_BULK1", "100uF_80V", "CP_Elec_10x10.5")
        self.assertEqual((mfr, mpn), ("Panasonic", "EEH-ZA1K101P"))
        self.assertNotIn("50V", mpn)
        self.assertEqual(
            pk.resolve_part("C_48_MLCC_A", "4.7uF_100V", "C_1210_3225Metric"),
            ("TDK", "C3225X7S2A475K200AB", "C465527"),
        )
        self.assertEqual(
            pk.resolve_part("D_TVS48", "SMDJ58A", "D_SMC"),
            ("Littelfuse", "SMDJ58A", "C307646"),
        )


if __name__ == "__main__":
    unittest.main()
