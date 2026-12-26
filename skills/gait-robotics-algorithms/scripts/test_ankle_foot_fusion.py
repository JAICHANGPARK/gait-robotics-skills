#!/usr/bin/env python3
"""Unit tests for ankle & foot-contact triple-fusion calculator."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ankle_foot_contact_fusion import (
    AnkleFootTripleFusion,
    AnkleSensorFrame,
    FootGeometry,
    simulate_gait_cycle,
)


class TestAnkleFootTripleFusion(unittest.TestCase):
    def test_cop_and_ankle_moment_geometry(self) -> None:
        geom = FootGeometry(body_mass_kg=70.0, foot_len_m=0.27, foot_width_m=0.10)
        fusion = AnkleFootTripleFusion(geom)

        heel_only = fusion.update(AnkleSensorFrame(200.0, 200.0, 0.0, 0.0, 0.1, 9.81, -0.05, 0.0, 0.0, -4.0))
        self.assertAlmostEqual(heel_only["cop_norm_0_1"], 0.0, delta=1e-3)
        self.assertAlmostEqual(heel_only["est_ankle_moment_nm"], 400.0 * geom.x_heel_m, delta=0.1)

        fusion.reset()
        flat = fusion.update(AnkleSensorFrame(150.0, 150.0, 150.0, 150.0, 0.1, 9.81, 0.0, 0.0, 0.0, 4.0))
        self.assertAlmostEqual(flat["cop_norm_0_1"], 0.5, delta=1e-3)
        self.assertGreater(flat["cop_margin_m"], 0.0)

        fusion.reset()
        toe_only = fusion.update(AnkleSensorFrame(0.0, 0.0, 250.0, 250.0, 0.4, 9.81, 0.1, -1.5, 0.0, 12.0))
        self.assertAlmostEqual(toe_only["cop_norm_0_1"], 1.0, delta=1e-3)
        self.assertAlmostEqual(toe_only["est_ankle_moment_nm"], 500.0 * geom.x_toe_m, delta=0.1)
        self.assertLess(toe_only["ankle_mech_power_w"], 0.0)

    def test_nominal_cycle_visits_all_five_rocker_phases(self) -> None:
        res = simulate_gait_cycle()
        for ph in ("HEEL_STRIKE", "FLAT_FOOT", "HEEL_OFF", "PRE_SWING_TOE_OFF", "SWING"):
            self.assertIn(ph, res["phases_visited"], f"Missing phase {ph}: {res}")
        self.assertGreaterEqual(res["contact_accuracy_pct"], 95.0)
        self.assertFalse(res["degraded_2of3"])
        self.assertEqual(res["foot_drop_trip_alerts"], 0)

    def test_fsr_open_circuit_fault_isolates_and_keeps_tracking(self) -> None:
        res = simulate_gait_cycle(inject_fsr_fault=True)
        self.assertTrue(res["degraded_2of3"])
        self.assertIn("fsr", res["faulted_sensors"])
        self.assertGreaterEqual(res["contact_accuracy_pct"], 90.0)

    def test_foot_drop_low_mtc_triggers_trip_risk(self) -> None:
        res = simulate_gait_cycle(inject_foot_drop=True)
        self.assertGreater(res["foot_drop_trip_alerts"], 0)
        self.assertLess(res["min_swing_mtc_mm"], 15.0)

    def test_nan_sensor_frame_guard(self) -> None:
        fusion = AnkleFootTripleFusion()
        res = fusion.update(
            AnkleSensorFrame(
                float("nan"), 100.0, 100.0, 100.0,
                float("nan"), 9.81, 0.0, 0.0, 0.0, 3.0,
            )
        )
        self.assertTrue(math.isfinite(res["p_fused"]))
        self.assertTrue(math.isfinite(res["est_ankle_moment_nm"]))
        self.assertIn("fsr", res["faulted_sensors"])
        self.assertIn("imu_enc", res["faulted_sensors"])


if __name__ == "__main__":
    unittest.main()
