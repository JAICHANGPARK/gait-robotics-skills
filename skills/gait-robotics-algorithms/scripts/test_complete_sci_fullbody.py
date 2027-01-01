#!/usr/bin/env python3
"""Unit tests for 12-DOF complete-SCI full-body anthropometry, IK/FK, and X/Y balance."""

from __future__ import annotations

import math
import unittest

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from complete_sci_fullbody_sim import (
    PatientAnthropometry,
    compute_12dof_torque_envelope,
    compute_support_polygon,
    forward_kinematics_leg_sagittal,
    inverse_kinematics_leg_sagittal,
    simulate_complete_sci_walk,
)


class TestCompleteSciFullBody(unittest.TestCase):
    def test_anthropometric_scaling_and_support_polygon(self) -> None:
        small = PatientAnthropometry(height_m=1.55, mass_kg=52.0)
        large = PatientAnthropometry(height_m=1.90, mass_kg=95.0)
        t_small = compute_12dof_torque_envelope(small)
        t_large = compute_12dof_torque_envelope(large)
        for dof in ("hip_pitch", "hip_roll", "hip_yaw", "knee_pitch", "ankle_pitch", "ankle_roll"):
            self.assertGreater(t_large[dof]["peak_nm"], t_small[dof]["peak_nm"])

        p_small = compute_support_polygon(small)
        p_large = compute_support_polygon(large)
        self.assertGreater(p_large["foot_toe_x_m"], p_small["foot_toe_x_m"])
        self.assertGreater(p_large["double_stance_half_width_y_m"], p_small["double_stance_half_width_y_m"])

    def test_explicit_custom_dimensions(self) -> None:
        custom = PatientAnthropometry(
            height_m=1.70,
            mass_kg=68.0,
            pelvis_width_m=0.36,
            thigh_len_m=0.44,
            shank_len_m=0.40,
            ankle_height_m=0.075,
            foot_len_m=0.27,
            foot_width_m=0.105,
        )
        self.assertAlmostEqual(custom.hip_height_m, 0.44 + 0.40 + 0.075, places=6)

    def test_ik_fk_round_trip(self) -> None:
        lt, ls = 0.42, 0.41
        hip_xz = (0.0, 0.85)
        targets = [(-0.10, 0.07), (0.0, 0.068), (0.12, 0.12), (0.18, 0.09)]
        for tgt in targets:
            qh, qk, qa, ok = inverse_kinematics_leg_sagittal(hip_xz, tgt, lt, ls)
            self.assertTrue(ok, f"Target {tgt} unreachable")
            fx, fz = forward_kinematics_leg_sagittal(hip_xz, qh, qk, lt, ls)
            err = math.hypot(fx - tgt[0], fz - tgt[1])
            self.assertLess(err, 1e-6)
            self.assertAlmostEqual(qa + (qh - qk), 0.0, places=6)

    def test_coupled_xy_complete_sci_walk(self) -> None:
        anthro = PatientAnthropometry(height_m=1.72, mass_kg=70.0)
        res = simulate_complete_sci_walk(anthro, num_steps=4, step_length_m=0.24, step_time_s=1.0)
        sim = res["walk_sim"]
        self.assertEqual(sim["zmp_x_violations"], 0)
        self.assertEqual(sim["zmp_y_violations"], 0)
        self.assertEqual(sim["rom_violations"], 0)
        self.assertLess(sim["ik_max_fk_err_m"], 1e-5)
        self.assertGreater(sim["final_com_x_m"], 0.80)


if __name__ == "__main__":
    unittest.main()
