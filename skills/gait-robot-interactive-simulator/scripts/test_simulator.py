#!/usr/bin/env python3
"""Unit tests for interactive web gait simulator & MuJoCo/fallback runner."""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).parent
EXPORTER_DIR = SCRIPT_DIR.parent.parent / "gait-robot-design-blender" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(EXPORTER_DIR))

import generate_web_gait_simulator as web_sim  # noqa: E402
import mujoco_gait_sim as mj_sim  # noqa: E402
import urdf_mjcf_exporter as exporter  # noqa: E402


class TestGaitInteractiveSimulator(unittest.TestCase):
    def test_web_simulator_self_contained_offline_html(self) -> None:
        html = web_sim.build_simulator_html("complete_sci")
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("<canvas", html)
        for key in web_sim.DISORDER_PRESETS:
            self.assertIn(key, html)
        for tk in web_sim.TERRAIN_PRESETS:
            self.assertIn(tk, html)
        for slider_id in ("terrainSelect", "slHeight", "slMass", "slPelvis", "slThigh", "slShank", "slFoot", "slWeightBias", "btnBuckle", "btnEstop", "cvJointTraj", "jointSensorTable", "kinematicChainStatus"):
            self.assertIn(slider_id, html)
        for hmi_id in ("hmiBackpackPanel", "hmiRemotePanel", "hmiCrutchPanel", "chkRemoteLock", "chkCrutchSmart", "hmiBusLog", "btnBpStand", "btnBpSit", "btnRmWalk", "btnCrPause", "J_HMI_PANEL", "CrutchUI-2L"):
            self.assertIn(hmi_id, html)
        for sensor in ("AS5047P", "ICM-42688-P", "BMM350", "ADS1256"):
            self.assertIn(sensor, html)
        self.assertIn("HOCBF", html)
        # Ensure zero external CDN scripts, stylesheets, or URLs
        self.assertIsNone(re.search(r"https?://", html))

    def test_all_four_scenarios_both_modes(self) -> None:
        for mode in ("complete_sci", "incomplete_qdd"):
            out = mj_sim.run_simulation(mode=mode, dof_mode="12dof" if mode == "complete_sci" else "6dof", scenario="all", dry_run=True)
            self.assertTrue(out["all_scenarios_ok"], f"Failed mode {mode}")
            self.assertEqual(len(out["scenarios"]), 5)
            by_name = {s["scenario"]: s for s in out["scenarios"]}
            self.assertEqual(by_name["flat_walk"]["rom_violations"], 0)
            self.assertTrue(by_name["asymmetric_weight_shift"]["knee_buckle_arrested"])
            self.assertGreater(by_name["asymmetric_weight_shift"]["right_support_torque_nm"], by_name["asymmetric_weight_shift"]["left_support_torque_nm"])
            self.assertTrue(by_name["estop_fault"]["estop_triggered"])
            self.assertLessEqual(by_name["estop_fault"]["estop_latency_ms"], 5.0)
            self.assertTrue(by_name["sensor_dropout"]["estop_triggered"])

    def test_end_to_end_12dof_mjcf_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xml_path = pathlib.Path(tmp) / "gait_exo_complete_sci.xml"
            xml_path.write_text(exporter.generate_mjcf(height_m=1.72, mass_kg=70.0, mode="complete_sci", dof_mode="12dof"), encoding="utf-8")
            out = mj_sim.run_simulation(mode="complete_sci", dof_mode="12dof", scenario="all", mjcf_path=str(xml_path), dry_run=True)
            self.assertIsNotNone(out["mjcf_info"])
            self.assertTrue(out["mjcf_info"]["mjcf_valid"])
            self.assertGreaterEqual(out["mjcf_info"]["num_joints"], 12)
            self.assertTrue(out["all_scenarios_ok"])

    def test_clinical_gait_naturalness_gate(self) -> None:
        bad = mj_sim.audit_clinical_gait_naturalness(
            cadence_spm=215.0,
            step_length_m=0.106,
            ds_ratio_pct=0.0,
            swing_knee_peak_deg=53.2,
            stance_hip_ext_deg=2.0,
            max_tilt_deg=4.4,
            fell=False,
        )
        self.assertFalse(bad["passed"])
        self.assertIn("cadence_clinical_ok", bad["failed_checks"])
        self.assertIn("step_length_ok", bad["failed_checks"])
        self.assertIn("double_support_ok", bad["failed_checks"])
        self.assertIn("stance_hip_extension_ok", bad["failed_checks"])

        good = mj_sim.audit_clinical_gait_naturalness(
            cadence_spm=50.0,
            step_length_m=0.417,
            ds_ratio_pct=47.1,
            swing_knee_peak_deg=58.4,
            stance_hip_ext_deg=-14.7,
            max_tilt_deg=6.2,
            fell=False,
        )
        self.assertTrue(good["passed"], f"Unexpected failures: {good['failed_checks']}")
        self.assertEqual(good["failed_checks"], [])

    def test_coronal_perturbation_stress_gate(self) -> None:
        # 1. Nominal / CrutchUI-2L braced severe sway recovery passes
        ok = mj_sim.audit_coronal_perturbation_stress(
            max_roll_deg=12.0,
            recovery_time_s=0.45,
            peak_hip_roll_nm=240.0,
            peak_ankle_roll_nm=180.0,
            grf_asym_peak_pct=84.0,
            fell=False,
            bws_arrested=False,
        )
        self.assertTrue(ok["passed"], f"Unexpected failures: {ok['failed_checks']}")

        # 2. Extreme unarrested floor fall fails cleanly
        fail_fall = mj_sim.audit_coronal_perturbation_stress(
            max_roll_deg=179.6,
            recovery_time_s=99.0,
            peak_hip_roll_nm=240.0,
            peak_ankle_roll_nm=180.0,
            grf_asym_peak_pct=100.0,
            fell=True,
            bws_arrested=False,
        )
        self.assertFalse(fail_fall["passed"])
        self.assertIn("roll_controlled_ok", fail_fall["failed_checks"])
        self.assertIn("no_unarrested_fall_ok", fail_fall["failed_checks"])

        # 3. Extreme +220 N impulse caught mid-air by PEL-126 ceiling BWS passes under catch criteria
        bws_ok = mj_sim.audit_coronal_perturbation_stress(
            max_roll_deg=23.4,
            recovery_time_s=4.67,
            peak_hip_roll_nm=240.0,
            peak_ankle_roll_nm=180.0,
            grf_asym_peak_pct=96.0,
            fell=False,
            bws_arrested=True,
        )
        self.assertTrue(bws_ok["passed"], f"Unexpected failures: {bws_ok['failed_checks']}")

    def test_electromechanical_motor_telemetry_gate(self) -> None:
        # 1. Undersized qdd_9p75_baseline fails under 135.3 kg peak knee torque (260 Nm)
        el_bad = mj_sim.compute_pmsm_foc_bus_telemetry(
            {"left_knee_pitch": 260.0, "right_knee_pitch": 260.0},
            {"left_knee_pitch": 0.4, "right_knee_pitch": 0.4},
            drive_spec="qdd_9p75_baseline",
        )
        res_bad = mj_sim.audit_electromechanical_motor_telemetry(
            v_bus_min_v=el_bad["v_bus_v"],
            v_bus_max_v=47.2,
            max_svpwm_mod_pct=el_bad["svpwm_mod_max_pct"],
            peak_iq_a=el_bad["peak_iq_a"],
            track_rms_deg=2.87,
            fell=False,
        )
        self.assertFalse(res_bad["passed"])
        self.assertIn("svpwm_linear_ok", res_bad["failed_checks"])
        self.assertIn("iq_driver_rating_ok", res_bad["failed_checks"])

        # 2. Properly sized clinical_24_1 passes cleanly with SVPWM headroom & bus stability
        el_good = mj_sim.compute_pmsm_foc_bus_telemetry(
            {"left_knee_pitch": 260.0, "left_hip_pitch": 176.0, "left_ankle_pitch": 180.0},
            {"left_knee_pitch": 0.4, "left_hip_pitch": 0.2, "left_ankle_pitch": 0.1},
            drive_spec="clinical_24_1",
        )
        res_good = mj_sim.audit_electromechanical_motor_telemetry(
            v_bus_min_v=el_good["v_bus_v"],
            v_bus_max_v=48.01,
            max_svpwm_mod_pct=el_good["svpwm_mod_max_pct"],
            peak_iq_a=el_good["peak_iq_a"],
            track_rms_deg=2.87,
            fell=False,
        )
        self.assertTrue(res_good["passed"], f"Unexpected failures: {res_good['failed_checks']}")

        # 3. Regen rises bus voltage slightly above V_oc = 48.0 V
        el_reg = mj_sim.compute_pmsm_foc_bus_telemetry(
            {"left_knee_pitch": 180.0},
            {"left_knee_pitch": -1.8},
            drive_spec="clinical_24_1",
        )
        self.assertLess(el_reg["i_bus_a"], 0.0)
        self.assertGreater(el_reg["v_bus_v"], 48.0)

    def test_anthropometric_params_and_before_after_gate(self) -> None:
        # 1. Monotonically decreasing LIPM omega0 across 155 / 175 / 195 cm + ZMP toe safety
        p155 = mj_sim.compute_anthropometric_control_params(155.0, 55.0, 0.380, 0.360, 0.225, 0.075, 0.100)
        p175 = mj_sim.compute_anthropometric_control_params(175.0, 75.0, 0.440, 0.440, 0.265, 0.088, 0.115)
        p195 = mj_sim.compute_anthropometric_control_params(195.0, 100.0, 0.480, 0.460, 0.295, 0.095, 0.128)
        self.assertGreater(p155["omega0_rad_s"], p175["omega0_rad_s"])
        self.assertGreater(p175["omega0_rad_s"], p195["omega0_rad_s"])
        for p in (p155, p175, p195):
            self.assertTrue(p["zmp_toe_safe"], f"Unsafe ZMP toe margin: {p}")
            self.assertGreaterEqual(p["zmp_toe_margin_m"], 0.015 * p["foot_scale"])
        # Unscaled EU 41 (265 mm) foot reveals the exact toe-edge overshoot we caught in MuJoCo
        self.assertLess(p175["unscaled_zmp_toe_margin_m"], 0.015)
        # Bare 75 kg patient gets mass_gain_scale < 0.85 (no clipped 0.85 floor)
        p_bare = mj_sim.compute_anthropometric_control_params(175.0, 75.0, 0.440, 0.440, 0.265, 0.088, 0.115, exo_mass_kg=0.0)
        self.assertLess(p_bare["mass_gain_scale"], 0.80)

        # 2. Before/After gate passes for all 4 real measured disorder pairs
        cases = [
            ("complete_sci", {"fell": True, "step_length_m": 0.0, "r_clear_cm": 0.0, "max_pitch_deg": 89.7, "fog_ms": 0},
             {"fell": False, "step_length_m": 0.391, "r_clear_cm": 5.2, "max_pitch_deg": 6.1, "max_roll_deg": 6.7, "fog_ms": 0}),
            ("stroke_hemiplegia", {"fell": False, "step_length_m": 0.170, "r_clear_cm": 2.1, "max_pitch_deg": 5.9, "fog_ms": 0},
             {"fell": False, "step_length_m": 0.378, "r_clear_cm": 5.8, "max_pitch_deg": 6.3, "max_roll_deg": 6.7, "fog_ms": 0}),
            ("parkinsons_fog", {"fell": False, "step_length_m": 0.033, "r_clear_cm": 3.3, "max_pitch_deg": 12.9, "fog_ms": 1500},
             {"fell": False, "step_length_m": 0.404, "r_clear_cm": 5.6, "max_pitch_deg": 6.1, "max_roll_deg": 7.1, "fog_ms": 0}),
            ("sarcopenia_strength", {"fell": False, "step_length_m": 0.090, "r_clear_cm": 1.8, "max_pitch_deg": 9.4, "fog_ms": 0},
             {"fell": False, "step_length_m": 0.366, "r_clear_cm": 5.0, "max_pitch_deg": 6.2, "max_roll_deg": 6.5, "fog_ms": 0}),
        ]
        for dis, bef, aft in cases:
            res = mj_sim.audit_before_after_disorder_correction(dis, bef, aft)
            self.assertTrue(res["passed"], f"{dis} unexpectedly failed: {res['failed_checks']}")

        # 3. Failing case: FOG still active or foot-drop not improved
        bad_pd = mj_sim.audit_before_after_disorder_correction(
            "parkinsons_fog",
            {"fell": False, "step_length_m": 0.033, "r_clear_cm": 3.3, "max_pitch_deg": 12.9, "fog_ms": 1500},
            {"fell": False, "step_length_m": 0.320, "r_clear_cm": 5.0, "max_pitch_deg": 6.5, "max_roll_deg": 7.0, "fog_ms": 400},
        )
        self.assertFalse(bad_pd["passed"])
        self.assertIn("parkinsons_fog_eliminated", bad_pd["failed_checks"])

    def test_clinical_field_compensatory_gait_gate(self) -> None:
        # 1. Complete SCI with PT handle spotting + 20% BWS harness
        ok_sci = mj_sim.audit_compensatory_gait_reduction(
            "complete_sci_field_rehab",
            {"fell": True, "step_length_m": 0.0},
            {"fell": False, "step_length_m": 0.397, "r_clear_cm": 5.6, "bws_mean_n": 216.4, "pt_spot_mean_n": 3.9},
        )
        self.assertTrue(ok_sci["passed"], ok_sci["failed_checks"])
        bad_sci = mj_sim.audit_compensatory_gait_reduction(
            "complete_sci_field_rehab",
            {"fell": True, "step_length_m": 0.0},
            {"fell": False, "step_length_m": 0.397, "r_clear_cm": 5.6, "bws_mean_n": 0.0, "pt_spot_mean_n": 0.0},
        )
        self.assertFalse(bad_sci["passed"])
        self.assertIn("bws_harness_active", bad_sci["failed_checks"])
        self.assertIn("pt_handle_spotting_active", bad_sci["failed_checks"])

        # 2. Foot-drag & circumduction reduction
        ok_fd = mj_sim.audit_compensatory_gait_reduction(
            "foot_drag_circumduction",
            {"fell": False, "step_length_m": 0.123, "drag_pct": 76.4, "circumduction_cm": 10.8, "r_clear_cm": 2.4},
            {"fell": False, "step_length_m": 0.378, "drag_pct": 12.0, "circumduction_cm": 8.0, "r_clear_cm": 5.8},
        )
        self.assertTrue(ok_fd["passed"], ok_fd["failed_checks"])
        bad_fd = mj_sim.audit_compensatory_gait_reduction(
            "foot_drag_circumduction",
            {"fell": False, "step_length_m": 0.123, "drag_pct": 76.4, "circumduction_cm": 10.8, "r_clear_cm": 2.4},
            {"fell": False, "step_length_m": 0.350, "drag_pct": 55.0, "circumduction_cm": 11.2, "r_clear_cm": 3.0},
        )
        self.assertFalse(bad_fd["passed"])
        self.assertIn("drag_reduced", bad_fd["failed_checks"])

        # 3. Waist / pelvic Trendelenburg compensation reduction
        ok_pv = mj_sim.audit_compensatory_gait_reduction(
            "pelvic_waist_compensation",
            {"fell": False, "step_length_m": 0.080, "max_roll_deg": 11.7, "max_yaw_deg": 10.3},
            {"fell": False, "step_length_m": 0.370, "max_roll_deg": 6.6, "max_yaw_deg": 5.1},
        )
        self.assertTrue(ok_pv["passed"], ok_pv["failed_checks"])
        bad_pv = mj_sim.audit_compensatory_gait_reduction(
            "pelvic_waist_compensation",
            {"fell": False, "step_length_m": 0.080, "max_roll_deg": 11.7, "max_yaw_deg": 10.3},
            {"fell": False, "step_length_m": 0.350, "max_roll_deg": 10.5, "max_yaw_deg": 9.8},
        )
        self.assertFalse(bad_pv["passed"])
        self.assertIn("pelvic_roll_reduced", bad_pv["failed_checks"])

    def test_clinical_speed_and_realtime_credibility_gate(self) -> None:
        # 1. Complete SCI at 0.71 m/s, 81.6 spm, 20% DS must FAIL
        bad_fast = mj_sim.audit_clinical_speed_and_realtime_credibility(
            disorder="complete_sci",
            speed_mps=0.71,
            cadence_spm=81.6,
            ds_ratio_pct=20.0,
        )
        self.assertFalse(bad_fast["passed"])
        self.assertIn("speed_in_clinical_band_ok", bad_fast["failed_checks"])
        self.assertIn("cadence_in_clinical_band_ok", bad_fast["failed_checks"])
        self.assertIn("ds_in_clinical_band_ok", bad_fast["failed_checks"])

        # 2. Complete SCI clinical speed with hidden 2.15x fast-forward GIF must FAIL
        bad_tl = mj_sim.audit_clinical_speed_and_realtime_credibility(
            disorder="complete_sci",
            speed_mps=0.24,
            cadence_spm=36.0,
            ds_ratio_pct=54.0,
            sim_dt_per_frame_ms=290.0,
            gif_duration_ms=135.0,
        )
        self.assertFalse(bad_tl["passed"])
        self.assertIn("realtime_playback_1x_ok", bad_tl["failed_checks"])
        self.assertAlmostEqual(bad_tl["playback_ratio"], 290.0 / 135.0, places=2)

        # 3. Complete SCI clinical speed with exact 1.00x real-time GIF must PASS
        ok_sci = mj_sim.audit_clinical_speed_and_realtime_credibility(
            disorder="complete_sci",
            speed_mps=0.24,
            cadence_spm=36.0,
            ds_ratio_pct=54.0,
            step_length_m=0.34,
            sim_dt_per_frame_ms=150.0,
            gif_duration_ms=150.0,
        )
        self.assertTrue(ok_sci["passed"], ok_sci["failed_checks"])
        self.assertEqual(ok_sci["playback_ratio"], 1.0)

        # 4. Stroke hemiparesis household ambulator passes
        ok_stroke = mj_sim.audit_clinical_speed_and_realtime_credibility(
            disorder="stroke_hemiparesis",
            speed_mps=0.30,
            cadence_spm=44.0,
            ds_ratio_pct=44.0,
        )
        self.assertTrue(ok_stroke["passed"], ok_stroke["failed_checks"])


if __name__ == "__main__":
    unittest.main()
