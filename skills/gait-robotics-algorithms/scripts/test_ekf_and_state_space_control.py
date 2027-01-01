#!/usr/bin/env python3
"""Unit tests for Joseph-form EKF and discrete state-space DARE LQR analyzer."""

from __future__ import annotations

import math
import unittest

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from ekf_and_state_space_control import JointAndTrunkEKF, analyze_state_space_and_lqr


class TestEKFAndLQR(unittest.TestCase):
    def test_ekf_gyro_bias_convergence_and_joseph_psd(self) -> None:
        dt = 0.01
        ekf = JointAndTrunkEKF()
        true_bias = 0.05
        theta = 0.0
        for k in range(400):
            omega = 0.5 * math.cos(2.0 * math.pi * 0.6 * k * dt)
            theta += omega * dt
            ekf.predict(omega + true_bias, dt)
            accepted, _ = ekf.update_angle(theta)
            self.assertTrue(accepted)
        self.assertLess(abs(ekf.x[2] - true_bias), 0.005)
        self.assertLess(abs(ekf.x[0] - theta), 0.01)
        self.assertTrue(ekf.is_covariance_valid())

    def test_ekf_mahalanobis_outlier_rejection(self) -> None:
        ekf = JointAndTrunkEKF()
        for _ in range(30):
            ekf.predict(0.0, 0.01)
            ekf.update_angle(0.0)
        accepted, m_dist = ekf.update_angle(2.5)  # massive IMU/encoder glitch
        self.assertFalse(accepted)
        self.assertGreater(m_dist, ekf.mahalanobis_gate)
        self.assertLess(abs(ekf.x[0]), 0.05)

    def test_ekf_accel_tilt_fusion(self) -> None:
        ekf = JointAndTrunkEKF()
        target = math.radians(15.0)
        ax, az = 9.81 * math.sin(target), 9.81 * math.cos(target)
        for _ in range(100):
            ekf.predict(0.0, 0.01)
            ekf.update_accel_tilt(ax, az)
        self.assertLess(abs(ekf.x[0] - target), 0.02)
        self.assertTrue(ekf.is_covariance_valid())

    def test_dare_lqr_double_integrator_stability_and_residual(self) -> None:
        dt = 0.01
        A = [[1.0, dt], [0.0, 1.0]]
        B = [[0.5 * dt * dt], [dt]]
        Q = [[20.0, 0.0], [0.0, 2.0]]
        R = [[0.1]]
        res = analyze_state_space_and_lqr(A, B, Q, R)
        self.assertTrue(res["is_controllable"])
        self.assertEqual(res["controllability_rank"], 2)
        self.assertTrue(res["is_stable"])
        self.assertLess(res["spectral_radius"], 1.0)
        self.assertLess(res["riccati_residual"], 1e-6)

        # Simulate closed-loop step stabilization
        x = [0.4, -0.2]
        K = res["K"][0]
        for _ in range(300):
            u = -(K[0] * x[0] + K[1] * x[1])
            x = [A[0][0] * x[0] + A[0][1] * x[1] + B[0][0] * u, A[1][0] * x[0] + A[1][1] * x[1] + B[1][0] * u]
        self.assertLess(abs(x[0]), 0.01)
        self.assertLess(abs(x[1]), 0.01)

    def test_dare_lqr_lipm_3_state_controllable(self) -> None:
        dt = 0.04
        A = [[1.0, dt, 0.5 * dt * dt], [0.0, 1.0, dt], [0.0, 0.0, 1.0]]
        B = [[dt**3 / 6.0], [0.5 * dt * dt], [dt]]
        res = analyze_state_space_and_lqr(A, B, [[10.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 0.1]], [[0.01]])
        self.assertTrue(res["is_controllable"])
        self.assertTrue(res["is_stable"])
        self.assertLess(res["spectral_radius"], 1.0)
        self.assertLess(res["riccati_residual"], 1e-5)

    def test_uncontrollable_system_detected(self) -> None:
        A = [[1.0, 0.0], [0.0, 1.0]]
        B = [[1.0], [0.0]]
        res = analyze_state_space_and_lqr(A, B, [[1.0, 0.0], [0.0, 1.0]], [[1.0]])
        self.assertFalse(res["is_controllable"])
        self.assertEqual(res["controllability_rank"], 1)


if __name__ == "__main__":
    unittest.main()
