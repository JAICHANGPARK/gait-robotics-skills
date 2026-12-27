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
    simulate_paralytic_shoe_scenario,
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

    def test_lifted_shoe_tare_eliminates_false_swing_stance_on_light_patient(self) -> None:
        geom = FootGeometry(body_mass_kg=45.0, foot_len_m=0.24, foot_width_m=0.09)
        preload_ch = 10.0  # 40 N total shoe + cam-ratchet strap clamping preload
        lifted = AnkleSensorFrame(
            preload_ch, preload_ch, preload_ch, preload_ch,
            1.6, 9.81, 0.0, 0.0, 0.0, 0.0, toe_height_m=0.04,
            contralateral_grf_n=320.0,
        )
        legacy = AnkleFootTripleFusion(geom, paralytic_shoe_mode=False)
        res_legacy = legacy.update(lifted)
        # On a 45 kg patient under light loading, 40 N preload alone inflates p_fsr dangerously
        self.assertGreater(res_legacy["total_grf_n"], 35.0)

        aware = AnkleFootTripleFusion(geom, paralytic_shoe_mode=True)
        offsets = aware.calibrate_lifted_shoe_tare([lifted, lifted, lifted])
        self.assertEqual(offsets, (10.0, 10.0, 10.0, 10.0))
        res_aware = aware.update(lifted)
        self.assertFalse(res_aware["in_contact"])
        self.assertEqual(res_aware["total_grf_n"], 0.0)
        self.assertTrue(res_aware["tare_applied"])

    def test_paralytic_shoe_bws_eva_flat_landing_beats_legacy(self) -> None:
        legacy = simulate_paralytic_shoe_scenario(paralytic_shoe_mode=False)
        aware = simulate_paralytic_shoe_scenario(paralytic_shoe_mode=True)
        self.assertGreaterEqual(aware["contact_accuracy_pct"], 94.0)
        self.assertLess(aware["false_swing_stance_pct"], 5.0)
        self.assertGreater(aware["pre_swing_trigger_ticks"], 0)
        self.assertGreaterEqual(aware["contact_accuracy_pct"], legacy["contact_accuracy_pct"])
        self.assertLessEqual(aware["false_swing_stance_pct"], legacy["false_swing_stance_pct"])

    def test_paralyzed_ankle_zero_qd_triggers_preswing_via_bilateral_shift(self) -> None:
        geom = FootGeometry(body_mass_kg=55.0, foot_len_m=0.255, foot_width_m=0.095)
        aware = AnkleFootTripleFusion(geom, paralytic_shoe_mode=True)
        # Prime stance contact
        aware.update(
            AnkleSensorFrame(
                90.0, 90.0, 90.0, 90.0,
                0.05, 9.81, 0.0, 0.0, 0.0, 3.0, toe_height_m=0.0,
                contralateral_grf_n=40.0, heel_cup_seated_kpa=5.0,
            )
        )
        # Shift load to contralateral foot while paralyzed ankle qd == 0.0
        res = aware.update(
            AnkleSensorFrame(
                15.0, 15.0, 30.0, 30.0,
                0.20, 9.81, 0.02, 0.0, 0.0, 2.5, toe_height_m=0.0,
                contralateral_grf_n=320.0, heel_cup_seated_kpa=4.8,
            )
        )
        self.assertTrue(res["in_contact"])
        self.assertEqual(res["phase"], "PRE_SWING_TOE_OFF")
        self.assertLessEqual(res["load_share"], 0.36)

    def test_in_shoe_heel_lift_warning_triggers_below_threshold(self) -> None:
        aware = AnkleFootTripleFusion(paralytic_shoe_mode=True)
        res_ok = aware.update(
            AnkleSensorFrame(80.0, 80.0, 80.0, 80.0, 0.1, 9.81, 0.0, 0.0, 0.0, 2.5, heel_cup_seated_kpa=5.0)
        )
        self.assertFalse(res_ok["in_shoe_heel_lift_warn"])
        res_lift = aware.update(
            AnkleSensorFrame(80.0, 80.0, 80.0, 80.0, 0.1, 9.81, 0.0, 0.0, 0.0, 2.5, heel_cup_seated_kpa=0.8)
        )
        self.assertTrue(res_lift["in_shoe_heel_lift_warn"])


if __name__ == "__main__":
    unittest.main()
