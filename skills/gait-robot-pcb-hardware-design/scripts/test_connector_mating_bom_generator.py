#!/usr/bin/env python3
"""Unit tests for connector_mating_bom_generator.py (pure Python 3 stdlib)."""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import connector_mating_bom_generator as cm  # noqa: E402


class TestConnectorMatingBom(unittest.TestCase):
    def test_01_classify_all_major_families(self) -> None:
        self.assertEqual(cm.classify_connector("J_CUFF_FIT", "CUFF_FIT_5P", "JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal"), "JST_GH_5P")
        self.assertEqual(cm.classify_connector("J_HEEL_CUP", "HEEL_CUP_2P", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal"), "JST_GH_2P")
        self.assertEqual(cm.classify_connector("J_BRAKE", "BRAKE_48V_2P", "JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal"), "JST_XH_2P")
        self.assertEqual(cm.classify_connector("J_PHASE_UVW", "MOTOR_UVW_45A", "TerminalBlock_Phoenix_MKDS-3-3-5.08_1x03_P5.08mm_Horizontal"), "PHOENIX_MKDS_3_3P")
        self.assertEqual(cm.classify_connector("J_BAT", "XT60_48V", "AMASS_XT60-M_1x02_P7.20mm_Vertical"), "AMASS_XT60")
        self.assertEqual(cm.classify_connector("J_PACK_OUT", "XT30_21V6", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal"), "AMASS_XT30")
        self.assertEqual(cm.classify_connector("J_SWD_MCU", "ARM_SWD_10P", "PinHeader_2x05_P1.27mm_Vertical_SMD"), "ARM_SWD_10P")
        self.assertEqual(cm.classify_connector("J_SWD_RF", "TC2030_NRF52", "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical"), "TC2030_6P")

    def test_02_exo_bom_has_zero_unknown_and_scales_joint_ring_x12(self) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as td:
            res = cm.generate_mating_bom("exo_12dof", Path(td), repo_root)
            self.assertEqual(res["unknown_connectors"], [])
            csv_path = Path(td) / "EXO12DOF_CONNECTOR_MATING_PAIR_BOM.csv"
            self.assertTrue(csv_path.exists())
            with csv_path.open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            # Check JointRing-6L J_ENC_EXT scaled to 12 pairs + 15% crimp spares (12*6=72 -> 83)
            enc = [r for r in rows if r["Board"] == "gait_exo_joint_ring_6l" and r["Ref"] == "J_ENC_EXT"]
            self.assertEqual(len(enc), 1)
            self.assertEqual(int(enc[0]["Pairs_Per_Robot"]), 12)
            self.assertEqual(enc[0]["Cable_Side_Mating_MPN"], "JST GHR-06V-S")
            self.assertEqual(int(enc[0]["Crimp_Contacts_Plus15pct"]), 83)
            # Check Rev 6.3 J_CUFF_FIT & J_HEEL_CUP present
            self.assertTrue(any(r["Ref"] == "J_CUFF_FIT" and r["Cable_Side_Mating_MPN"] == "JST GHR-05V-S" for r in rows))
            self.assertTrue(any(r["Ref"] == "J_HEEL_CUP" and r["Cable_Side_Mating_MPN"] == "JST GHR-02V-S" for r in rows))


if __name__ == "__main__":
    unittest.main()
