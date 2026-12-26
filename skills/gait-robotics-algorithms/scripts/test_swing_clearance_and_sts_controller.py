#!/usr/bin/env python3
"""Unit tests for swing_clearance_and_sts_controller.py."""

import math
import tempfile
import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import swing_clearance_and_sts_controller as scs


class TestSwingClearanceAndSTS(unittest.TestCase):
    def test_toe_clearance_geometry(self):
        z_pelv = 0.43 + 0.42 + 0.07
        # Neutral standing foot rests at ~0 mm
        self.assertAlmostEqual(scs.compute_toe_clearance_m(0.0, 0.0, 0.0, z_pelv), 0.0, places=4)
        # Plantarflexion foot-drop plunges below ground
        self.assertLess(scs.compute_toe_clearance_m(0.0, 0.0, math.radians(-15.0), z_pelv), -0.04)
        # Triple-flexion with DF raises toe cleanly > 40 mm
        h_rec = scs.compute_toe_clearance_m(math.radians(31.0), math.radians(62.0), math.radians(10.0), z_pelv)
        self.assertGreater(h_rec, 0.040)

    def test_preswing_unloading_gate_blocks_weighted_foot(self):
        ctrl = scs.SwingClearanceController(scs.SwingClearanceConfig(patient_mass_kg=75.0))
        bw = 75.0 * 9.81
        for _ in range(100):
            out = ctrl.step(0.12, 0.25 * bw, 0.75 * bw, 0.1, 0.2, -0.1, 0.02, 5.0)
        self.assertFalse(out["preswing_gate_open"])
        self.assertTrue(out["weight_shift_cue"])
        self.assertEqual(out["tau_hip_flex_boost_nm"], 0.0)
        self.assertGreater(out["tau_stance_abd_lift_nm"], 10.0)

    def test_spastic_drag_triggers_triple_flexion_boost(self):
        ctrl = scs.SwingClearanceController(scs.SwingClearanceConfig(patient_mass_kg=75.0))
        bw = 75.0 * 9.81
        for _ in range(200):
            out = ctrl.step(0.50, 0.02 * bw, 0.98 * bw, math.radians(22.0), math.radians(44.0), math.radians(-10.0), 0.05, 18.0)
        self.assertTrue(out["preswing_gate_open"])
        self.assertTrue(out["drag_detected"])
        self.assertGreater(out["spasm_dob_nm"], 10.0)
        self.assertGreater(out["tau_hip_flex_boost_nm"], 10.0)
        self.assertGreater(out["tau_knee_flex_boost_nm"], 12.0)
        self.assertGreater(out["tau_ankle_df_boost_nm"], 6.0)

    def test_mas4_spasm_yield_guard_clamps_torque(self):
        ctrl = scs.SwingClearanceController(scs.SwingClearanceConfig(patient_mass_kg=75.0))
        bw = 75.0 * 9.81
        for _ in range(220):
            out = ctrl.step(0.48, 0.02 * bw, 0.98 * bw, math.radians(20.0), math.radians(40.0), math.radians(-12.0), 0.01, 75.0)
        self.assertTrue(out["spasm_yield_active"])
        self.assertTrue(out["therapist_alarm"])
        self.assertLessEqual(out["tau_knee_flex_boost_nm"], 0.25 * ctrl.cfg.max_knee_boost_nm + 0.5)

    def test_nan_fault_clamped(self):
        ctrl = scs.SwingClearanceController()
        out = ctrl.step(0.5, float("nan"), 500.0, 0.2, 0.5, 0.0, 0.0, 0.0)
        self.assertTrue(out["nan_fault_clamped"])
        self.assertTrue(out["therapist_alarm"])
        self.assertEqual(out["tau_knee_flex_boost_nm"], 0.0)

    def test_sts_100kg_complete_sci_margin(self):
        a = scs.analyze_sit_to_stand(patient_mass_kg=100.0, trunk_lean_deg=25.0, crutch_unload_frac=0.15)
        self.assertTrue(a["exo12dof_120nm_evaluation"]["can_stand_complete_sci"])
        self.assertGreaterEqual(a["exo12dof_120nm_evaluation"]["knee_margin"], 1.25)
        self.assertTrue(a["undersized_60nm_stalls"])

        u = scs.analyze_sit_to_stand(patient_mass_kg=100.0, trunk_lean_deg=30.0, crutch_unload_frac=0.0)
        self.assertTrue(u["exo12dof_120nm_evaluation"]["can_stand_complete_sci"])
        self.assertGreaterEqual(u["exo12dof_120nm_evaluation"]["knee_margin"], 1.05)

    def test_codegen_export(self):
        with tempfile.TemporaryDirectory() as td:
            c_p = Path(td) / "swing_clearance_sts.h"
            cpp_p = Path(td) / "swing_clearance_sts.hpp"
            scs.main(["--emit-c", str(c_p), "--emit-cpp", str(cpp_p)])
            self.assertIn("scs_toe_clearance_m", c_p.read_text(encoding="utf-8"))
            self.assertIn("SwingClearanceStsNode", cpp_p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
