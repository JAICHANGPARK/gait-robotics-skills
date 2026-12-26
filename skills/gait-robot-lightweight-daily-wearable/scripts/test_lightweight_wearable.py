#!/usr/bin/env python3
"""Unit tests for gait-robot-lightweight-daily-wearable scripts (stdlib unittest)."""

from __future__ import annotations

import unittest

from bowden_cable_model import evaluate_bowden_transmission
from minimal_sensor_classifier import (
    HysteresisModeClassifier,
    MinimalSensorFrame,
    classify_raw_mode,
    recommend_hip_torque_nm,
)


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


if __name__ == "__main__":
    unittest.main()
