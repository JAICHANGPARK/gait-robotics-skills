#!/usr/bin/env python3
"""Unit tests for emc_kc_and_grounding_analyzer.py."""

import tempfile
import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import emc_kc_and_grounding_analyzer as emc


class TestEmcKcAndGrounding(unittest.TestCase):
    def test_five_global_regions_present(self):
        for k in ("KC_Korea", "FCC_USA", "CE_EU", "TELEC_Japan", "SRRC_China"):
            self.assertIn(k, emc.GLOBAL_STANDARDS)

    def test_kc_class_b_emissions_fail_before_pass_after_with_6db_margin(self):
        raw = emc.simulate_radiated_emissions(mitigated=False)
        mit = emc.simulate_radiated_emissions(mitigated=True)
        self.assertFalse(raw["passes_kc_class_b"])
        self.assertTrue(mit["passes_kc_class_b"])
        self.assertTrue(mit["passes_6db_precompliance_margin"])

    def test_medical_y_cap_leakage_1nf_ok_4n7_fail(self):
        ok = emc.analyze_y_cap_leakage(1.0, 240.0, 60.0)
        bad = emc.analyze_y_cap_leakage(4.7, 240.0, 60.0)
        self.assertTrue(ok["passes_100ua_nc"])
        self.assertLess(ok["i_leak_ua"], 100.0)
        self.assertFalse(bad["passes_100ua_nc"])
        self.assertGreater(bad["i_leak_ua"], 400.0)

    def test_grounding_360_shield_and_via_fence(self):
        g = emc.analyze_grounding_and_shield(rf_freq_ghz=2.45, via_pitch_mm=4.0)
        self.assertTrue(g["via_fence_ok_at_2g4"])
        self.assertGreater(g["shield_improvement_db"], 30.0)

    def test_audit_pcb_emc_detects_missing_parts(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gaitlite_4l_sparse.kicad_pcb"
            p.write_text('(kicad_pcb (property "Reference" "R1"))', encoding="utf-8")
            rep = emc.audit_pcb_emc(p)
            self.assertFalse(rep["emc_ready"])
            self.assertIn("common_mode_choke_present", rep["failed_checks"])

    def test_audit_pcb_emc_passes_real_rev33_boards(self):
        real_boards = [
            Path("/Users/jaichang/.gemini/antigravity/scratch/lightweight-daily-hip-robot/pcb_driver/gaitlite_4l_mainboard.kicad_pcb"),
            Path("/Users/jaichang/.gemini/antigravity/scratch/heavy-sci-100kg-robot/hardware/eda_kicad_pro/gait_exo_pelvic_hub_8l.kicad_pcb"),
            Path("/Users/jaichang/.gemini/antigravity/scratch/heavy-sci-100kg-robot/hardware/eda_kicad_pro/gait_exo_joint_ring_6l.kicad_pcb"),
        ]
        for bp in real_boards:
            if bp.exists():
                rep = emc.audit_pcb_emc(bp)
                self.assertTrue(rep["emc_ready"], f"Failed EMC audit on {bp.name}: {rep['failed_checks']}")


if __name__ == "__main__":
    unittest.main()
