#!/usr/bin/env python3
"""Unit tests for anatomical_phri_and_myosuite_builder.py (pure stdlib)."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import anatomical_phri_and_myosuite_builder as anat  # noqa: E402


class TestAnatomicalPhriAndMyoSuite(unittest.TestCase):
    def test_rajagopal_18_muscle_table(self) -> None:
        self.assertEqual(len(anat.RAJAGOPAL_LOWER_LIMB_MUSCLES), 9)
        by_name = {m["name"]: m for m in anat.RAJAGOPAL_LOWER_LIMB_MUSCLES}
        self.assertAlmostEqual(by_name["soleus"]["f_max_n"], 3549.0)
        self.assertAlmostEqual(by_name["rectus_femoris"]["f_max_n"], 1311.0)
        self.assertTrue(by_name["gastrocnemius"]["biarticular"])

    def test_riener_edrich_passive_growth_and_coupling(self) -> None:
        p0 = anat.compute_riener_edrich_passive_moments(0.0, 0.0, 0.0)
        p_df = anat.compute_riener_edrich_passive_moments(0.0, 0.0, 0.55)
        p_flex = anat.compute_riener_edrich_passive_moments(1.2, 1.4, 0.0)
        self.assertAlmostEqual(p0["ankle_passive_nm"], 0.0, places=2)
        self.assertLess(p_df["ankle_passive_nm"], -7.0)  # opposes dorsiflexion steeply
        p_df_hi = anat.compute_riener_edrich_passive_moments(0.0, 0.0, 0.72)
        self.assertLess(p_df_hi["ankle_passive_nm"], p_df["ankle_passive_nm"])
        self.assertGreater(abs(p_flex["hip_passive_nm"]), 1.0)
        # Bounds never explode
        p_ext = anat.compute_riener_edrich_passive_moments(3.0, 3.0, 3.0)
        for v in p_ext.values():
            self.assertLessEqual(abs(v), 80.0)

    def test_polycentric_knee_icr_drift_mm(self) -> None:
        d0 = anat.compute_polycentric_knee_icr_drift_mm(0.0)
        d60 = anat.compute_polycentric_knee_icr_drift_mm(1.047)
        d110 = anat.compute_polycentric_knee_icr_drift_mm(1.92)
        self.assertAlmostEqual(d0["total_mm"], 0.0, places=2)
        self.assertGreater(d60["total_mm"], 10.0)
        self.assertLessEqual(d110["total_mm"], 16.5)

    def test_mas_spasticity_monotonicity(self) -> None:
        self.assertEqual(anat.compute_mas_spasticity_torque(2.0, 0, "knee"), 0.0)
        t1 = abs(anat.compute_mas_spasticity_torque(1.5, 1, "knee"))
        t3 = abs(anat.compute_mas_spasticity_torque(1.5, 3, "knee"))
        t4 = abs(anat.compute_mas_spasticity_torque(1.5, 4, "knee"))
        self.assertLess(t1, t3)
        self.assertLess(t3, t4)
        # Opposes positive velocity
        self.assertLess(anat.compute_mas_spasticity_torque(1.5, 3, "knee"), 0.0)

    def test_phri_cuff_biomechanics_pass_and_fail(self) -> None:
        good = anat.evaluate_phri_cuff_biomechanics(260.0, 22.0, 4.8, 200.0, 158.0)
        self.assertTrue(good["passed"], good["failed_checks"])
        self.assertLessEqual(good["skin_pressure_kpa"], 25.0)
        self.assertGreaterEqual(good["yandell_eff_pct"], 65.0)

        bad = anat.evaluate_phri_cuff_biomechanics(560.0, 105.0, 19.0, 200.0, 110.0)
        self.assertFalse(bad["passed"])
        for k in ("pressure_cyclic_ok", "slip_ok", "shear_ok", "yandell_eff_ok"):
            self.assertIn(k, bad["failed_checks"])

    def test_mjcf_generation_and_audit_pass_fail(self) -> None:
        xml = anat.generate_anatomical_human_exo_mjcf(175.0, 75.0, with_icr_slider=True)
        res = anat.audit_anatomical_human_model(xml)
        self.assertTrue(res["passed"], res["failed_checks"])
        self.assertEqual(res["counts"]["hill_muscles"], 18)
        self.assertEqual(res["counts"]["spatial_tendons"], 18)
        self.assertEqual(res["counts"]["mtp_joints"], 2)
        self.assertEqual(res["counts"]["icr_sliders"], 2)
        self.assertEqual(res["counts"]["elbow_joints"], 2)
        self.assertEqual(res["counts"]["cuff_welds"], 4)

        bad_xml = '<mujoco><worldbody><body name="pelvis"><joint name="hip"/></body></worldbody></mujoco>'
        bad_res = anat.audit_anatomical_human_model(bad_xml)
        self.assertFalse(bad_res["passed"])
        self.assertIn("has_18_hill_muscles", bad_res["failed_checks"])

    def test_clothed_phri_interface_pass_and_fail(self) -> None:
        good = anat.evaluate_clothed_phri_interface(245.0, 40.0, 200.0, 158.0)
        self.assertTrue(good["passed"], good["failed_checks"])
        self.assertLessEqual(good["skin_pressure_kpa"], 25.0)
        self.assertLessEqual(good["garment_slip_mm"], 12.0)
        self.assertGreater(good["k_eq_n_mm"], 2.0)
        self.assertLess(good["k_eq_n_mm"], 6.0)

        bad = anat.evaluate_clothed_phri_interface(1150.0, 320.0, 200.0, 118.0)
        self.assertFalse(bad["passed"])
        for k in ("pressure_cyclic_ok", "pressure_peak_ok", "garment_slip_ok", "shear_traction_ok", "yandell_eff_ok"):
            self.assertIn(k, bad["failed_checks"])

    def test_reverse_reaction_and_fastener_integrity_pass_and_fail(self) -> None:
        good = anat.audit_reverse_reaction_and_fastener_integrity(
            peak_hip_nm=165.0,
            peak_knee_nm=130.0,
            peak_ankle_nm=85.0,
            peak_thigh_moment_nm=229.6,
            peak_thigh_force_n=617.0,
            peak_shank_moment_nm=129.8,
            peak_shank_force_n=390.0,
            mean_bws_pct_bw=33.0,
            peak_virtual_rot_nm=285.0,
        )
        self.assertTrue(good["passed"], good["failed_checks"])
        self.assertTrue(good["motor_within_rating"])
        self.assertGreaterEqual(good["sf_bolt_slip_mat02"], 1.50)
        self.assertGreaterEqual(good["sf_bolt_slip_mat06"], 1.50)
        self.assertGreaterEqual(good["sf_cfrp_thigh_fatigue_1e7"], 1.50)
        self.assertGreaterEqual(good["sf_cfrp_shank_fatigue_1e7"], 1.50)
        self.assertIn("virtual_support_disclosure", good)

        bad = anat.audit_reverse_reaction_and_fastener_integrity(
            peak_hip_nm=264.5,
            peak_knee_nm=169.7,
            peak_ankle_nm=134.0,
            peak_thigh_moment_nm=287.7,
            peak_thigh_force_n=917.6,
            peak_shank_moment_nm=183.5,
            peak_shank_force_n=387.7,
        )
        self.assertFalse(bad["passed"])
        self.assertFalse(bad["motor_within_rating"])
        for k in ("motor_within_rating", "mat02_bolt_slip_ok", "mat06_bolt_slip_ok"):
            self.assertIn(k, bad["failed_checks"])

    def test_myosuite_bridge_and_cli_export(self) -> None:
        bridge = anat.generate_myosuite_myolegs_exo_bridge()
        for token in (
            "myo_sim.load_spec",
            "mjEQ_WELD",
            "rev61_icr_slide",
            "visual_style",
            '"clothed"',
            '"xray_cutaway"',
            "human_upper_arm_",
            "garment_slip_mm",
            "foc_svpwm_peak_pct",
            "aerospace_twin_pass",
        ):
            self.assertIn(token, bridge)
        with tempfile.TemporaryDirectory() as td:
            od = pathlib.Path(td)
            (od / "anatomical_human_exo_phri.xml").write_text(
                anat.generate_anatomical_human_exo_mjcf(), encoding="utf-8"
            )
            (od / "myosuite_myolegs_rev61_cosim.py").write_text(bridge, encoding="utf-8")
            self.assertTrue((od / "anatomical_human_exo_phri.xml").exists())
            self.assertTrue((od / "myosuite_myolegs_rev61_cosim.py").exists())


if __name__ == "__main__":
    unittest.main()
