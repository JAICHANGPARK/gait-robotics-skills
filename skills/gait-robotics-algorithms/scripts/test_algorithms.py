#!/usr/bin/env python3
"""Unit test suite for gait-robotics-algorithms reference scripts (stdlib unittest)."""

from __future__ import annotations

import math
import unittest

import pathlib
import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from aan_impedance_controller import (
    AANImpedanceController,
    AdmittanceLoop,
    SEMGProportionalAssist,
    SafetyLimits,
    SafetySupervisor,
    cbf_rom_safety_filter,
)
from balance_and_mpc import (
    LIPMBalanceController,
    compute_generalized_zmp,
    compute_vhip_dcm,
    compute_vhip_omega,
    quintic_swing_trajectory,
    zmp_bounds_from_foot,
)
from gait_phase_estimator import (
    TWO_PI,
    AdaptiveFrequencyOscillator,
    PhaseVariableEstimator,
    compute_fog_freeze_index,
    detect_gait_events,
)


class TestGaitPhaseEstimator(unittest.TestCase):
    def test_afo_frequency_convergence_and_shift(self) -> None:
        dt = 0.01
        afo = AdaptiveFrequencyOscillator(omega_init=TWO_PI * 0.75)

        # Converge to 1.0 Hz
        for i in range(1200):
            t = i * dt
            y = 0.5 * math.cos(TWO_PI * 1.0 * t)
            afo.step(y, dt)
        f1 = afo.omega / TWO_PI
        self.assertLess(abs(f1 - 1.0) / 1.0, 0.05, f"Expected ~1.0 Hz, got {f1}")

        # Adapt to frequency shift: 1.0 Hz -> 1.25 Hz (phase-continuous)
        phase = 12.0
        for _ in range(1200):
            phase += 1.25 * dt
            y = 0.5 * math.cos(TWO_PI * phase)
            afo.step(y, dt)
        f2 = afo.omega / TWO_PI
        self.assertLess(abs(f2 - 1.25) / 1.25, 0.05, f"Expected ~1.25 Hz, got {f2}")

    def test_phase_variable_monotonic_and_bounded(self) -> None:
        pv = PhaseVariableEstimator(omega_scale=TWO_PI * 1.0)
        phases = []
        for i in range(100):
            theta = TWO_PI * (i / 100.0)
            q = 0.4 * math.cos(theta)
            q_dot = -0.4 * TWO_PI * math.sin(theta)
            phi = pv.compute(q, q_dot)
            self.assertGreaterEqual(phi, 0.0)
            self.assertLess(phi, 1.0)
            phases.append(phi)

        # Check monotonicity away from wraparound boundary
        for i in range(1, len(phases)):
            self.assertGreater(phases[i], phases[i - 1])

    def test_fog_freeze_index_separation(self) -> None:
        fs_hz = 100.0
        dt = 1.0 / fs_hz
        n = 300
        normal = [1.5 * math.sin(TWO_PI * 1.2 * i * dt) for i in range(n)]
        freeze = [
            0.3 * math.sin(TWO_PI * 1.0 * i * dt) + 1.8 * math.sin(TWO_PI * 5.0 * i * dt)
            for i in range(n)
        ]
        fi_normal = compute_fog_freeze_index(normal, fs_hz)
        fi_freeze = compute_fog_freeze_index(freeze, fs_hz)
        self.assertLess(fi_normal, 1.5)
        self.assertGreater(fi_freeze, 3.0)

    def test_zeni_event_detection(self) -> None:
        dt = 0.01
        ankle_x = [0.3 * math.cos(TWO_PI * 1.0 * i * dt) for i in range(350)]
        hs, to = detect_gait_events(ankle_x, dt, min_interval_s=0.3)
        self.assertGreaterEqual(len(hs), 3)
        self.assertGreaterEqual(len(to), 3)


class TestBalanceAndMPC(unittest.TestCase):
    def test_icp_and_capture_step_math(self) -> None:
        ctrl = LIPMBalanceController(com_height_m=0.9, gravity=9.81)
        omega = math.sqrt(9.81 / 0.9)
        self.assertAlmostEqual(ctrl.omega_n, omega, places=6)
        self.assertAlmostEqual(ctrl.compute_icp(0.2, 0.5), 0.2 + 0.5 / omega, places=6)

        step = ctrl.compute_capture_step(0.2, 0.3, current_zmp=0.1, remaining_time_s=0.25)
        expected = 0.1 + ((0.2 + 0.3 / omega) - 0.1) * math.exp(omega * 0.25)
        self.assertAlmostEqual(step, expected, places=6)

    def test_mpc_respects_zmp_bounds(self) -> None:
        ctrl = LIPMBalanceController(com_height_m=0.9, dt=0.04, horizon=30, jerk_weight=1e-6)
        state = [0.0, 0.0, 0.0]
        zmp_ref = [0.0] * 15 + [0.2] * 15
        zmp_min = [p - 0.08 for p in zmp_ref]
        zmp_max = [p + 0.08 for p in zmp_ref]
        _, p_pred = ctrl.solve_mpc(state, zmp_ref, zmp_min, zmp_max)
        for p, lo, hi in zip(p_pred, zmp_min, zmp_max):
            self.assertGreaterEqual(p, lo - 1e-2)
            self.assertLessEqual(p, hi + 1e-2)

    def test_mpc_closed_loop_walk_stability(self) -> None:
        from balance_and_mpc import _run_demo

        res = _run_demo()
        self.assertEqual(res["zmp_bound_violations"], 0)
        self.assertGreater(res["final_com_x_m"], 0.65)
        self.assertLess(res["final_com_x_m"], 0.85)
        self.assertLess(abs(res["final_com_vel_m_s"]), 0.2)

    def test_vhip_and_flywheel_lipm_generalized_zmp(self) -> None:
        z_c = 0.9
        # Reduces identically to standard LIPM when z_ddot = 0 and L_dot_y = 0
        zmp_std = 0.2 - (z_c / 9.81) * 1.0
        self.assertAlmostEqual(compute_generalized_zmp(0.2, 1.0, z_c, 0.0, 0.0), zmp_std, places=9)
        # Positive vertical accel (stair ascent) increases effective gravity -> smaller ZMP excursion
        zmp_up = compute_generalized_zmp(0.2, 1.0, z_c, z_ddot=2.0, l_dot_y=0.0)
        self.assertGreater(zmp_up, zmp_std)
        # Centroidal angular momentum rate (lunging/braking) shifts ZMP by -L_dot/(m*g_eff)
        zmp_fw = compute_generalized_zmp(0.2, 1.0, z_c, z_ddot=0.0, l_dot_y=85.0 * 9.81 * 0.02, total_mass_kg=85.0)
        self.assertAlmostEqual(zmp_std - zmp_fw, 0.02, places=6)
        self.assertGreater(compute_vhip_omega(z_c, z_ddot=2.0), compute_vhip_omega(z_c, z_ddot=0.0))
        self.assertLess(compute_vhip_dcm(0.2, 0.5, z_c, z_ddot=2.0), compute_vhip_dcm(0.2, 0.5, z_c, z_ddot=0.0))

    def test_quintic_swing_boundaries(self) -> None:
        x0, z0 = quintic_swing_trajectory(0.0, 0.1, 0.4, 0.06)
        xm, zm = quintic_swing_trajectory(0.5, 0.1, 0.4, 0.06)
        x1, z1 = quintic_swing_trajectory(1.0, 0.1, 0.4, 0.06)
        self.assertAlmostEqual(x0, 0.1)
        self.assertAlmostEqual(z0, 0.0)
        self.assertAlmostEqual(xm, 0.25)
        self.assertAlmostEqual(zm, 0.06)
        self.assertAlmostEqual(x1, 0.4)
        self.assertAlmostEqual(z1, 0.0)

    def test_zmp_bounds_from_foot_scales_with_foot_size(self) -> None:
        small = zmp_bounds_from_foot(foot_len_m=0.220, foot_width_m=0.080, pelvis_width_m=0.200)
        large = zmp_bounds_from_foot(foot_len_m=0.295, foot_width_m=0.110, pelvis_width_m=0.320)
        self.assertGreater(large["sagittal_half_m"], small["sagittal_half_m"])
        self.assertGreater(large["coronal_single_half_m"], small["coronal_single_half_m"])
        self.assertGreater(large["coronal_double_half_m"], small["coronal_double_half_m"])


class TestAANAndSafety(unittest.TestCase):
    def test_aan_decay_and_growth(self) -> None:
        aan_ok = AANImpedanceController(kp_init=30.0)
        for _ in range(300):
            aan_ok.step(0.49, 0.0, 0.50, 0.0)
        self.assertLess(aan_ok.kp, 30.0)

        aan_err = AANImpedanceController(kp_init=30.0)
        for _ in range(300):
            aan_err.step(0.25, 0.0, 0.50, 0.0)
        self.assertGreater(aan_err.kp, 30.0)

    def test_admittance_steady_state(self) -> None:
        adm = AdmittanceLoop(mass=0.5, damping=4.0, stiffness=25.0, q_rest_rad=0.0)
        tau_ext = 5.0
        for _ in range(2000):
            q_ref, _ = adm.step(tau_ext, dt=0.002)
        self.assertAlmostEqual(q_ref, tau_ext / 25.0, places=2)

    def test_semg_proportional_direction(self) -> None:
        emg = SEMGProportionalAssist()
        tau_pos, _, _ = emg.step(u_flex=0.8, u_ext=0.0, dt=0.02)
        self.assertGreater(tau_pos, 0.0)
        emg_rev = SEMGProportionalAssist()
        tau_neg, _, _ = emg_rev.step(u_flex=0.0, u_ext=0.8, dt=0.02)
        self.assertLess(tau_neg, 0.0)

    def test_safety_supervisor_checks(self) -> None:
        lim = SafetyLimits(max_torque_nm=30.0, max_torque_rate_nm_s=200.0, watchdog_timeout_s=0.01)
        sup = SafetySupervisor(lim)

        # Slew-rate limit on sudden jump
        tau1, flags1 = sup.filter(100.0, q_rad=0.5, q_dot_rad_s=0.0, dt=0.01)
        self.assertAlmostEqual(tau1, 2.0, places=6)
        self.assertIn("SLEW_RATE_LIMITED", flags1)

        # Hard torque clamp after ramping
        for _ in range(50):
            tau_c, flags_c = sup.filter(100.0, q_rad=0.5, q_dot_rad_s=0.0, dt=0.01)
        self.assertEqual(tau_c, 30.0)
        self.assertIn("TORQUE_CLAMPED", flags_c)

        # Soft ROM virtual wall restoring torque near high stop
        sup.reset()
        tau_w, flags_w = sup.filter(0.0, q_rad=lim.rom_max_rad, q_dot_rad_s=0.0, dt=0.02)
        self.assertLess(tau_w, 0.0)
        self.assertIn("SOFT_ROM_WALL_HIGH", flags_w)

        # Watchdog damped fallback opposes motion & latches until manual clear_fault()
        sup.reset()
        tau_wd, flags_wd = sup.filter(20.0, q_rad=0.5, q_dot_rad_s=2.0, dt=0.02, cmd_age_s=0.05)
        self.assertLess(tau_wd, 0.0)
        self.assertIn("WATCHDOG_DAMPED_FALLBACK", flags_wd)
        self.assertTrue(sup.fault_latched)
        tau_lat, flags_lat = sup.filter(20.0, q_rad=0.5, q_dot_rad_s=2.0, dt=0.02, cmd_age_s=0.0)
        self.assertLess(tau_lat, 0.0)
        self.assertIn("FAULT_LATCHED", flags_lat)
        self.assertFalse(sup.clear_fault(sto_ok=False, cmd_torque_nm=0.0))
        self.assertFalse(sup.clear_fault(sto_ok=True, cmd_torque_nm=10.0))
        self.assertTrue(sup.clear_fault(sto_ok=True, cmd_torque_nm=0.0))
        self.assertFalse(sup.fault_latched)

        # NaN input -> immediate 0.0 Nm shutdown (never max torque!) + latch
        tau_nan, flags_nan = sup.filter(float("nan"), q_rad=0.5, q_dot_rad_s=0.0, dt=0.01)
        self.assertEqual(tau_nan, 0.0)
        self.assertIn("NAN_INPUT_FAULT", flags_nan)
        tau_after, flags_after = sup.filter(20.0, q_rad=0.5, q_dot_rad_s=0.0, dt=0.01)
        self.assertEqual(tau_after, 0.0)
        self.assertIn("FAULT_LATCHED", flags_after)
        self.assertTrue(sup.clear_fault(sto_ok=True, cmd_torque_nm=0.0))

        # dt overrun guard
        tau_dt, flags_dt = sup.filter(10.0, q_rad=0.5, q_dot_rad_s=0.0, dt=0.25)
        self.assertEqual(tau_dt, 0.0)
        self.assertIn("DT_OVERRUN_FAULT", flags_dt)
        self.assertTrue(sup.clear_fault(sto_ok=True, cmd_torque_nm=0.0))

        # Hard ROM outward-torque block (never push past anatomical hard stop)
        tau_hi, flags_hi = sup.filter(40.0, q_rad=lim.rom_max_rad, q_dot_rad_s=0.0, dt=0.01)
        self.assertLessEqual(tau_hi, 0.0)
        self.assertIn("HARD_ROM_CLAMP_HIGH", flags_hi)
        sup.reset()
        tau_lo, flags_lo = sup.filter(-40.0, q_rad=lim.rom_min_rad, q_dot_rad_s=0.0, dt=0.01)
        self.assertGreaterEqual(tau_lo, 0.0)
        self.assertIn("HARD_ROM_CLAMP_LOW", flags_lo)

    def test_cbf_rom_forward_invariance(self) -> None:
        # Simulate aggressive torque pushing joint toward rom_max=1.65 rad
        q, q_dot = 1.2, 1.5
        inertia = 0.15
        dt = 0.001
        intervened_ever = False
        for _ in range(1500):
            u, hit = cbf_rom_safety_filter(
                u_nom_nm=15.0, q_rad=q, q_dot_rad_s=q_dot,
                rom_min_rad=-0.35, rom_max_rad=1.65, inertia_kg_m2=inertia,
            )
            intervened_ever = intervened_ever or hit
            q_dot += (u / inertia) * dt
            q += q_dot * dt
            self.assertLessEqual(q, 1.65 + 1e-4)
            self.assertGreaterEqual(q, -0.35 - 1e-4)
        self.assertTrue(intervened_ever)


if __name__ == "__main__":
    unittest.main()
