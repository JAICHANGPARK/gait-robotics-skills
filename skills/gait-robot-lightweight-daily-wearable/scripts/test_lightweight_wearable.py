#!/usr/bin/env python3
"""Unit tests for gait-robot-lightweight-daily-wearable scripts (stdlib unittest)."""

from __future__ import annotations

import unittest

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from bowden_cable_model import evaluate_bowden_transmission
from minimal_sensor_classifier import (
    HysteresisModeClassifier,
    MinimalSensorFrame,
    classify_raw_mode,
    recommend_hip_torque_nm,
)
from waist_thigh_belt_sizing import evaluate_waist_thigh_belts
from dfm_manufacturing_audit import _demo_inputs, audit_dfm_package


class TestLightweightWearable(unittest.TestCase):
    def test_capstan_efficiency_decreases_with_angle(self) -> None:
        r30 = evaluate_bowden_transmission(120.0, wrap_angle_deg=30.0)
        r90 = evaluate_bowden_transmission(120.0, wrap_angle_deg=90.0)
        r180 = evaluate_bowden_transmission(120.0, wrap_angle_deg=180.0)
        self.assertGreater(r30["capstan_efficiency_pct"], r90["capstan_efficiency_pct"])
        self.assertGreater(r90["capstan_efficiency_pct"], r180["capstan_efficiency_pct"])
        self.assertLess(r30["required_input_tension_n"], r180["required_input_tension_n"])

    def test_series_soft_tissue_stiffness_bounds(self) -> None:
        k_c = 100_000.0
        k_t = 3_000.0
        res = evaluate_bowden_transmission(150.0, wrap_angle_deg=60.0, k_cable_n_m=k_c, k_tissue_n_m=k_t)
        self.assertLess(res["effective_stiffness_n_m"], k_c)
        self.assertLess(res["effective_stiffness_n_m"], k_t)
        self.assertGreater(res["elastic_stroke_loss_cm"], 0.0)

    def test_minimal_sensor_classifies_all_five_modes(self) -> None:
        cases = {
            "STANDING": MinimalSensorFrame(2.0, 0.01, 2.0, 1.0, 3.0, -2.0),
            "LEVEL_WALK": MinimalSensorFrame(5.0, 0.08, 22.0, -10.0, 80.0, -60.0),
            "STAIR_ASCENT": MinimalSensorFrame(14.0, 0.22, 48.0, 8.0, 110.0, -35.0),
            "STAIR_DESCENT": MinimalSensorFrame(4.0, -0.25, 18.0, 10.0, -45.0, -30.0),
            "SIT_TO_STAND": MinimalSensorFrame(26.0, 0.18, 62.0, 60.0, -50.0, -48.0),
        }
        for expected, frame in cases.items():
            self.assertEqual(classify_raw_mode(frame), expected)

    def test_hysteresis_blocks_single_frame_glitch(self) -> None:
        clf = HysteresisModeClassifier(dwell_frames=3, initial_mode="STANDING")
        walk_frame = MinimalSensorFrame(5.0, 0.08, 22.0, -10.0, 80.0, -60.0)
        self.assertEqual(clf.update(walk_frame), "STANDING")
        self.assertEqual(clf.update(walk_frame), "STANDING")
        self.assertEqual(clf.update(walk_frame), "LEVEL_WALK")
        self.assertEqual(recommend_hip_torque_nm("STANDING", 0.2, assist_level=3), 0.0)

    def test_waist_thigh_belts_nominal_gaitlite_passes(self) -> None:
        res = evaluate_waist_thigh_belts()
        self.assertTrue(res["all_checks_ok"])
        self.assertTrue(res["waist_fit_ok"])
        self.assertTrue(res["thigh_fit_ok"])
        self.assertTrue(res["thigh_length_fit_ok"])
        self.assertGreaterEqual(res["waist_wing_width_mm"], 260.0)
        self.assertLessEqual(res["waist_wing_width_mm"], 390.0)
        self.assertGreaterEqual(res["waist_webbing_tail_per_side_mm"], 110.0)
        self.assertLessEqual(res["waist_contact_pressure_kpa"], 8.0)
        self.assertLessEqual(res["thigh_paddle_pressure_kpa"], 35.0)
        self.assertGreaterEqual(res["thigh_webbing_sf"], 10.0)
        self.assertGreaterEqual(res["thigh_buckle_sf"], 4.0)
        self.assertLessEqual(res["donning_time_est_s"], 25.0)

    def test_waist_thigh_belts_extremes_fit_range(self) -> None:
        small = evaluate_waist_thigh_belts(waist_circumference_cm=70.0, thigh_circumference_cm=40.0, thigh_length_cm=36.0)
        large = evaluate_waist_thigh_belts(waist_circumference_cm=114.0, thigh_circumference_cm=64.0, thigh_length_cm=46.0)
        self.assertTrue(small["all_checks_ok"])
        self.assertTrue(large["all_checks_ok"])
        self.assertLess(small["waist_wing_width_mm"], large["waist_wing_width_mm"])
        self.assertLess(small["thigh_slider_offset_mm"], large["thigh_slider_offset_mm"])

    def test_waist_thigh_belts_rejects_out_of_range_circumference(self) -> None:
        big_waist = evaluate_waist_thigh_belts(waist_circumference_cm=130.0)
        big_thigh = evaluate_waist_thigh_belts(thigh_circumference_cm=72.0)
        self.assertFalse(big_waist["waist_fit_ok"])
        self.assertFalse(big_waist["all_checks_ok"])
        self.assertFalse(big_thigh["thigh_fit_ok"])
        self.assertFalse(big_thigh["all_checks_ok"])

    def test_thigh_strap_force_and_pressure_scale_with_torque(self) -> None:
        low = evaluate_waist_thigh_belts(peak_hip_torque_nm=10.0)
        high = evaluate_waist_thigh_belts(peak_hip_torque_nm=20.0)
        self.assertAlmostEqual(high["thigh_tangential_force_n"], low["thigh_tangential_force_n"] * 2.0, delta=0.02)
        self.assertAlmostEqual(high["thigh_paddle_pressure_kpa"], low["thigh_paddle_pressure_kpa"] * 2.0, delta=0.02)
        self.assertAlmostEqual(high["thigh_wrap_strap_tension_n"], low["thigh_wrap_strap_tension_n"] * 2.0, delta=0.02)
        self.assertLess(high["thigh_buckle_sf"], low["thigh_buckle_sf"])

    def test_dfm_audit_passes_complete_buildable_package(self) -> None:
        cad, bom = _demo_inputs()
        res = audit_dfm_package(cad, bom)
        self.assertTrue(res["all_checks_ok"])
        self.assertTrue(res["checks"]["interference_free"])
        self.assertTrue(res["checks"]["mechanically_connected"])
        self.assertTrue(res["checks"]["fasteners_ok"])

    def test_dfm_audit_rejects_floating_or_colliding_cad(self) -> None:
        cad, bom = _demo_inputs()
        cad["connected_component_count"] = 12
        cad["mechanically_connected"] = False
        cad["colliding_pair_count"] = 3
        cad["interference_free"] = False
        res = audit_dfm_package(cad, bom)
        self.assertFalse(res["all_checks_ok"])
        self.assertFalse(res["checks"]["mechanically_connected"])
        self.assertFalse(res["checks"]["interference_free"])

    def test_dfm_audit_rejects_overweight_or_no_fasteners(self) -> None:
        cad, bom = _demo_inputs()
        bom_no_fst = [r for r in bom if r["category"] != "Fastener"]
        res = audit_dfm_package(cad, bom_no_fst)
        self.assertFalse(res["checks"]["fasteners_ok"])
        self.assertFalse(res["all_checks_ok"])
        bom_heavy = [dict(r) for r in bom]
        bom_heavy[0]["total_mass_g"] = "1900.0"
        res2 = audit_dfm_package(cad, bom_heavy)
        self.assertFalse(res2["checks"]["mass_ok"])
        self.assertFalse(res2["all_checks_ok"])


if __name__ == "__main__":
    unittest.main()
