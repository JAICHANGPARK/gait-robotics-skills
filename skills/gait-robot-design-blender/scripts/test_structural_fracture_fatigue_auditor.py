#!/usr/bin/env python3
"""Unit tests for structural_fracture_fatigue_auditor.py (pure stdlib)."""

from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import structural_fracture_fatigue_auditor as aud  # noqa: E402


class TestStructuralFractureFatigueAuditor(unittest.TestCase):
    def test_rejects_3dp_thermoplastics_in_load_path(self) -> None:
        for bad_mat in ("PLA", "PETG", "ABS", "SLA_Resin", "PA12_FDM", "Nylon_FDM", "unreinforced PA12"):
            res = aud.check_load_bearing_materials({"HIP_ARM": bad_mat})
            self.assertFalse(res["passed"], f"Expected rejection for {bad_mat}")
            self.assertEqual(len(res["rejected"]), 1)

        ok = aud.check_load_bearing_materials({
            "FT_502A": "Ti_6Al_4V",
            "PEL_102": "Al_7075_T651",
            "THG_304": "CFRP_T700_QI",
        })
        self.assertTrue(ok["passed"])

    def test_afo_lyoke_catches_thin_saddle_and_close_bolts(self) -> None:
        bad = aud.audit_afo_lyoke_and_bolts(
            saddle_w_mm=34.0, saddle_t_mm=4.0,
            mast_w_mm=30.0, mast_t_mm=7.0,
            clevis_net_w_mm=21.8, clevis_t_mm=6.5,
            bolt_spacing_mm=12.0, bolt_stress_area_mm2=14.2,
            material="Ti_6Al_4V",
        )
        self.assertFalse(bad["passed"])
        self.assertIn("saddle_static_ok", bad["failed_checks"])
        self.assertIn("bolt_spacing_ok", bad["failed_checks"])

        good = aud.audit_afo_lyoke_and_bolts(
            saddle_w_mm=38.0, saddle_t_mm=8.5,
            mast_w_mm=34.0, mast_t_mm=12.0,
            clevis_net_w_mm=29.4, clevis_t_mm=10.5,
            bolt_spacing_mm=28.0, bolt_stress_area_mm2=20.1,
            material="Ti_6Al_4V",
        )
        self.assertTrue(good["passed"])
        self.assertGreaterEqual(good["saddle_sf_static"], 3.4)
        self.assertGreaterEqual(good["bolt_sf_shear"], 3.5)

    def test_slider_notched_fatigue_gate(self) -> None:
        old_thg = aud.audit_telescoping_slider_fatigue(
            29.2, 21.2, 3.2, 350.0, "Al_7075_T651", 120.0, 80.0
        )
        self.assertFalse(old_thg["passed"])
        self.assertIn("fatigue_1e7_notched_ok", old_thg["failed_checks"])

        new_thg = aud.audit_telescoping_slider_fatigue(
            29.2, 21.2, 3.5, 350.0, "Ti_6Al_4V", 120.0, 80.0
        )
        self.assertTrue(new_thg["passed"])
        self.assertGreaterEqual(new_thg["sf_fatigue_1e7"], 2.0)

        new_shk = aud.audit_telescoping_slider_fatigue(
            25.4, 18.4, 3.5, 350.0, "Ti_6Al_4V", 100.0, 65.0, net_section_factor=0.78
        )
        self.assertTrue(new_shk["passed"])
        self.assertGreaterEqual(new_shk["sf_fatigue_1e7"], 2.0)

    def test_pelvis_rail_and_arm_gate(self) -> None:
        old = aud.audit_pelvis_rail_and_arm(3920.0, 96.0, 52.0, 11.0, "Al_7075_T651")
        self.assertFalse(old["passed"])
        self.assertIn("rail_stumble_c0_ok", old["failed_checks"])
        self.assertIn("arm_torsion_fatigue_ok", old["failed_checks"])

        new = aud.audit_pelvis_rail_and_arm(25300.0, 96.0, 56.0, 16.0, "Al_7075_T651")
        self.assertTrue(new["passed"])
        self.assertGreaterEqual(new["rail_sf_stumble"], 9.0)
        self.assertGreaterEqual(new["arm_sf_fatigue"], 2.0)

    def test_lightweight_lateral_impact_and_real_hinge_gate(self) -> None:
        old = aud.audit_lightweight_lateral_impact(
            16.0, 6.0, 19.0, 6.0, "Al_7075_T651", has_real_abduction_hinge=False
        )
        self.assertFalse(old["passed"])
        self.assertIn("bridge_bump_ok", old["failed_checks"])
        self.assertIn("slider_bump_ok", old["failed_checks"])
        self.assertIn("real_abduction_hinge_ok", old["failed_checks"])

        new = aud.audit_lightweight_lateral_impact(
            22.0, 9.5, 19.0, 9.0, "Al_7075_T651", has_real_abduction_hinge=True
        )
        self.assertTrue(new["passed"])
        self.assertGreaterEqual(new["bridge_sf_bump"], 4.5)
        self.assertGreaterEqual(new["slider_sf_bump"], 3.0)

    def test_asymmetric_coronal_lean_and_contraindication(self) -> None:
        old = aud.audit_asymmetric_coronal_lean(
            29.2, 21.2, 3.5, 25.4, 18.4, 3.5,
            "Ti_6Al_4V", "X",
            hip_crb_c0_kn=24.3, hip_crb_dp_mm=75.0,
            ankle_crb_c0_kn=11.5, ankle_crb_dp_mm=45.0,
            ankle_saddle_w_mm=38.0, ankle_saddle_t_mm=8.5,
            ankle_clevis_net_w_mm=29.4, ankle_clevis_t_mm=10.5,
        )
        self.assertFalse(old["passed"])
        self.assertIn("detent_hole_neutral_axis_ok", old["failed_checks"])
        self.assertIn("shank_coronal_fatigue_ok", old["failed_checks"])
        self.assertIn("ankle_crb_c0_ok", old["failed_checks"])
        self.assertIn("hip_crb_c0_ok", old["failed_checks"])
        self.assertIn("ankle_saddle_inv_ok", old["failed_checks"])

        new = aud.audit_asymmetric_coronal_lean(
            29.2, 21.2, 3.5, 25.4, 18.4, 3.5,
            "Ti_6Al_4V", "Y",
            hip_crb_c0_kn=42.1, hip_crb_dp_mm=96.0,
            ankle_crb_c0_kn=24.3, ankle_crb_dp_mm=75.0,
            ankle_saddle_w_mm=40.0, ankle_saddle_t_mm=11.0,
            ankle_clevis_net_w_mm=31.4, ankle_clevis_t_mm=12.5,
        )
        self.assertTrue(new["passed"])
        self.assertGreaterEqual(new["hip_crb_sf_c0"], 3.5)
        self.assertGreaterEqual(new["ankle_crb_sf_c0"], 2.9)
        self.assertGreaterEqual(new["ankle_saddle_inv_sf"], 3.2)

        contra = aud.audit_asymmetric_coronal_lean(
            29.2, 21.2, 3.5, 25.4, 18.4, 3.5,
            "Ti_6Al_4V", "Y",
            hip_crb_c0_kn=42.1, hip_crb_dp_mm=96.0,
            ankle_crb_c0_kn=24.3, ankle_crb_dp_mm=75.0,
            ankle_saddle_w_mm=40.0, ankle_saddle_t_mm=11.0,
            ankle_clevis_net_w_mm=31.4, ankle_clevis_t_mm=12.5,
            is_weight_bearing=False,
            patient_requires_unilateral_weight_support=True,
        )
        self.assertFalse(contra["passed"])
        self.assertIn("weight_bearing_indication_ok", contra["failed_checks"])

    def test_demo_before_fails_after_passes(self) -> None:
        demo = aud.run_demo()
        self.assertFalse(demo["before_all_ok"])
        self.assertTrue(demo["after_all_ok"])
        self.assertEqual(demo["fea_3d_status"], "PENDING_NATIVE_CALCULIX_GMSH_BINARY")


if __name__ == "__main__":
    unittest.main()
