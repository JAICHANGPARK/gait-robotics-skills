#!/usr/bin/env python3
"""Unit tests for gait-robot-materials-and-components."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import electronic_component_selector as ecs
import structural_material_fatigue_optimizer as mat_opt


class TestStructuralMaterialFatigueOptimizer(unittest.TestCase):
    def test_pla_fails_while_cfrp_and_ti_pass_100kg_thigh(self) -> None:
        pla = mat_opt.evaluate_link_material("pla_3dprint", "thigh_link", patient_mass_kg=100.0)
        cfrp = mat_opt.evaluate_link_material("cfrp_t700_qi", "thigh_link", patient_mass_kg=100.0)
        ti = mat_opt.evaluate_link_material("ti_6al_4v", "thigh_link", patient_mass_kg=100.0)

        self.assertFalse(pla["passes_all"])
        self.assertFalse(pla["static_ok"])
        self.assertFalse(pla["fatigue_ok"])
        self.assertTrue(cfrp["passes_all"])
        self.assertTrue(ti["passes_all"])

    def test_cfrp_lightest_passing_link(self) -> None:
        opt = mat_opt.optimize_exoskeleton_materials(100.0, "thigh_link")
        rec = opt["recommended_lightest_passing"]
        self.assertIsNotNone(rec)
        self.assertEqual(rec["material_key"], "cfrp_t700_qi")

        ti = mat_opt.evaluate_link_material("ti_6al_4v", "thigh_link", 100.0)
        ss = mat_opt.evaluate_link_material("ss_17_4ph_h900", "thigh_link", 100.0)
        self.assertLess(rec["link_mass_kg"], ti["link_mass_kg"])
        self.assertLess(ti["link_mass_kg"], ss["link_mass_kg"])

    def test_galvanic_corrosion_flags_cfrp_aluminum(self) -> None:
        bad = mat_opt.check_galvanic_pair("cfrp_t700_qi", "al_7075_t651")
        self.assertEqual(bad["risk"], "HIGH_RISK_INSULATION_MANDATORY")
        self.assertAlmostEqual(bad["delta_v_sce"], 1.0, places=2)

        safe = mat_opt.check_galvanic_pair("ti_6al_4v", "ss_17_4ph_h900")
        self.assertEqual(safe["risk"], "SAFE")

        insulator = mat_opt.check_galvanic_pair("cfrp_t700_qi", "pc_abs_ul94v0")
        self.assertEqual(insulator["risk"], "SAFE_NON_CONDUCTIVE")

    def test_distal_metabolic_penalty_exceeds_proximal(self) -> None:
        thigh = mat_opt.evaluate_link_material("al_7075_t651", "thigh_link", 100.0, od_mm=34.0, wall_mm=2.5, length_m=0.40)
        shank = mat_opt.evaluate_link_material("al_7075_t651", "shank_link", 100.0, od_mm=34.0, wall_mm=2.5, length_m=0.40)
        self.assertGreater(shank["distal_metabolic_penalty_pct"], thigh["distal_metabolic_penalty_pct"])


class TestElectronicComponentSelector(unittest.TestCase):
    def test_gan_zero_qrr_and_beats_si_at_60khz(self) -> None:
        cmp = ecs.compare_power_fets(v_bus_v=48.0, v_clamp_v=56.0, i_rms_a=15.0, f_sw_khz=60.0, prioritize_weight=True)
        by_key = {r["fet_key"]: r for r in cmp["comparison"]}
        gan = by_key["epc2302_gan_qfn"]
        si = by_key["infineon_optimos6_100v"]
        to220 = by_key["legacy_to220_si"]

        self.assertEqual(gan["p_qrr_w"], 0.0)
        self.assertGreater(si["p_qrr_w"], 0.0)
        self.assertLess(gan["p_sw_w"] + gan["p_gate_w"] + gan["p_qrr_w"], si["p_sw_w"] + si["p_gate_w"] + si["p_qrr_w"])
        self.assertLess(gan["est_heatsink_mass_g"], to220["est_heatsink_mass_g"])
        self.assertEqual(cmp["recommended_fet"]["fet_key"], "epc2302_gan_qfn")

    def test_vds_derating_rejects_high_clamp_voltage(self) -> None:
        # 1.5 * 70 V = 105 V > 100 V FET rating
        cmp = ecs.compare_power_fets(v_bus_v=60.0, v_clamp_v=70.0, i_rms_a=10.0, f_sw_khz=40.0)
        self.assertIsNone(cmp["recommended_fet"])
        self.assertTrue(all(not r["vds_derating_ok"] for r in cmp["comparison"]))

    def test_clean_hardware_stack_includes_sourcing_and_checklist(self) -> None:
        stack = ecs.recommend_clean_hardware_stack("complete_sci_12dof", 48.0, 56.0, 15.0, 40.0, True)
        self.assertIn("hollow-shaft", stack["clean_packaging_architecture"]["motor_and_gearbox"].lower())
        self.assertIn("Rigid-Flex", stack["clean_packaging_architecture"]["distal_sensor_pcb"])
        self.assertGreaterEqual(len(stack["sourcing_hubs"]["electronics"]), 4)
        self.assertGreaterEqual(len(stack["datasheet_verification_checklist"]), 5)


if __name__ == "__main__":
    unittest.main()
