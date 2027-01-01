#!/usr/bin/env python3
"""Unit tests for gait-robot-active-control-software (incl. live C++20 & C99 compilation)."""

from __future__ import annotations

import math
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from active_controller_codegen import (
    PRESETS,
    generate_c99_header,
    generate_cpp20_header,
    scale_spec_for_anthropometry,
)
from active_leg_dynamics_ctc import PlanarLeg2DOF
from dob_and_eso_observer import DisturbanceObserver1DOF, LinearESO1DOF
from hzd_bezier_phase_scheduler import BezierVirtualConstraint, phase_schedule_gains


class TestActiveLegDynamicsCTC(unittest.TestCase):
    def test_mass_matrix_spd(self) -> None:
        leg = PlanarLeg2DOF()
        for q2 in (0.0, 0.4, 1.0, 1.6):
            m = leg.mass_matrix((0.2, q2))
            self.assertAlmostEqual(m[0][1], m[1][0], places=10)
            self.assertGreater(m[0][0], 0.0)
            det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
            self.assertGreater(det, 0.0)

    def test_ctc_tracking_accuracy(self) -> None:
        leg = PlanarLeg2DOF()
        dt = 0.002
        q, qd = (0.0, 0.3), (0.0, 0.0)
        w = 2.0 * math.pi * 0.8
        errs = []
        for k in range(1200):
            t = k * dt
            q_d = (0.3 * math.sin(w * t), 0.4 + 0.3 * math.sin(w * t - 0.4))
            qd_d = (0.3 * w * math.cos(w * t), 0.3 * w * math.cos(w * t - 0.4))
            qdd_d = (-0.3 * w * w * math.sin(w * t), -0.3 * w * w * math.sin(w * t - 0.4))
            tau = leg.computed_torque_control(q, qd, q_d, qd_d, qdd_d)
            qdd = leg.forward_dynamics(q, qd, tau)
            qd = (qd[0] + qdd[0] * dt, qd[1] + qdd[1] * dt)
            q = (q[0] + qd[0] * dt, q[1] + qd[1] * dt)
            if t >= 1.0:
                errs.append((q_d[0] - q[0]) ** 2 + (q_d[1] - q[1]) ** 2)
        rmse = math.sqrt(sum(errs) / (2.0 * len(errs)))
        self.assertLess(rmse, 0.02)

    def test_transparency_cancels_static_gravity(self) -> None:
        leg = PlanarLeg2DOF()
        q = (0.35, 0.5)
        tau_t = leg.zero_torque_transparency(q, (0.0, 0.0), gravity_scale=1.0, friction_scale=1.0)
        qdd = leg.forward_dynamics(q, (0.0, 0.0), tau_t)
        self.assertAlmostEqual(qdd[0], 0.0, places=6)
        self.assertAlmostEqual(qdd[1], 0.0, places=6)

    def test_anthropometry_scaling_dynamics_and_codegen(self) -> None:
        small_leg = PlanarLeg2DOF.from_anthropometry(mass_kg=50.0, thigh_len_m=0.37, shank_len_m=0.37, foot_len_m=0.22)
        large_leg = PlanarLeg2DOF.from_anthropometry(mass_kg=105.0, thigh_len_m=0.47, shank_len_m=0.47, foot_len_m=0.29)
        m_s = small_leg.mass_matrix((0.2, 0.5))
        m_l = large_leg.mass_matrix((0.2, 0.5))
        det_s = m_s[0][0] * m_s[1][1] - m_s[0][1] * m_s[1][0]
        det_l = m_l[0][0] * m_l[1][1] - m_l[0][1] * m_l[1][0]
        self.assertGreater(det_s, 0.0)
        self.assertGreater(det_l, det_s)
        self.assertGreater(large_leg.i1, small_leg.i1)

        base = PRESETS["incomplete_qdd_hip"]
        s_spec = scale_spec_for_anthropometry(base, mass_kg=50.0, thigh_len_m=0.37, shank_len_m=0.37, foot_len_m=0.22)
        l_spec = scale_spec_for_anthropometry(base, mass_kg=105.0, thigh_len_m=0.47, shank_len_m=0.47, foot_len_m=0.29)
        self.assertGreater(l_spec.j_nom, s_spec.j_nom)
        self.assertGreater(l_spec.m_l_g, s_spec.m_l_g)
        self.assertGreater(l_spec.max_torque_nm, s_spec.max_torque_nm)

    def test_rep103_knee_flexion_sign_and_reflected_inertia(self) -> None:
        leg_rep = PlanarLeg2DOF(j_rotor1=6e-5, n1=24.0, j_rotor2=6e-5, n2=24.0, knee_flexion_positive=True)
        leg_legacy = PlanarLeg2DOF(j_rotor1=0.0, n1=1.0, j_rotor2=0.0, n2=1.0, knee_flexion_positive=False)
        m_rep = leg_rep.mass_matrix((0.2, 0.5))
        m_no_rot = PlanarLeg2DOF(knee_flexion_positive=True).mass_matrix((0.2, 0.5))
        # Reflected rotor inertia N^2 * J_m added to diagonal
        self.assertAlmostEqual(m_rep[0][0] - m_no_rot[0][0], 24.0**2 * 6e-5, places=8)
        self.assertAlmostEqual(m_rep[1][1] - m_no_rot[1][1], 24.0**2 * 6e-5, places=8)
        # Opposite knee-flexion sign yields negative off-diagonal coupling M12
        self.assertLess(m_rep[0][1], 0.0)
        self.assertGreater(leg_legacy.mass_matrix((0.2, 0.5))[0][1], 0.0)
        # At hip=0, knee flexion q2=+0.5 bends shank toward -X -> gravity pulls shank back toward 0
        g_rep = leg_rep.gravity_vector((0.0, 0.5))
        self.assertGreater(g_rep[1], 0.0)
        # Stance GRF torque mapping reduces static gravity torque when upward Fz supports limb
        tg = leg_rep.stance_grf_torque((0.2, 0.4), (0.0, 500.0))
        self.assertTrue(all(math.isfinite(v) for v in tg))

    def test_rk4_step_accuracy(self) -> None:
        leg = PlanarLeg2DOF(b1=0.0, b2=0.0, tau_c1=0.0, tau_c2=0.0)
        q, qd = (0.3, 0.4), (0.0, 0.0)
        tau = leg.zero_torque_transparency(q, qd, gravity_scale=1.0, friction_scale=0.0)
        q_next, qd_next = leg.step_rk4(q, qd, tau, 0.005)
        self.assertAlmostEqual(q_next[0], q[0], places=6)
        self.assertAlmostEqual(q_next[1], q[1], places=6)
        self.assertAlmostEqual(qd_next[0], 0.0, places=6)
        self.assertAlmostEqual(qd_next[1], 0.0, places=6)


class TestDOBandESO(unittest.TestCase):
    def test_dob_and_eso_converge_to_step_disturbance(self) -> None:
        dt = 0.001
        j_true, b_true = 0.15, 0.40
        dob = DisturbanceObserver1DOF(j_nom=j_true, b_nom=b_true, cutoff_hz=15.0)
        eso = LinearESO1DOF(j_nom=j_true, observer_bw_rad_s=60.0)
        q, qd = 0.0, 0.0
        d_true = 8.0
        for _ in range(1000):
            u = 0.0
            qdd = (u + d_true - b_true * qd) / j_true
            qd += qdd * dt
            q += qd * dt
            d_dob = dob.step(u, qd, dt)
            _, _, d_eso = eso.step(u, q, dt)

        self.assertLess(abs(d_dob - d_true) / d_true, 0.05)
        self.assertLess(abs(d_eso - (d_true - b_true * qd)) / d_true, 0.05)

    def test_dob_tustin_and_eso_rk4_converge(self) -> None:
        dt = 0.002
        j_true, b_true = 0.15, 0.40
        dob = DisturbanceObserver1DOF(j_nom=j_true, b_nom=b_true, cutoff_hz=15.0)
        eso = LinearESO1DOF(j_nom=j_true, observer_bw_rad_s=60.0)
        q, qd = 0.0, 0.0
        d_true = 8.0
        for _ in range(600):
            qdd = (d_true - b_true * qd) / j_true
            qd += qdd * dt
            q += qd * dt
            d_dob = dob.step_tustin(0.0, qd, dt)
            _, _, d_eso = eso.step_rk4(0.0, q, dt)
        self.assertLess(abs(d_dob - d_true) / d_true, 0.05)
        self.assertLess(abs(d_eso - (d_true - b_true * qd)) / d_true, 0.05)


class TestHZDBezierScheduler(unittest.TestCase):
    def test_bezier_endpoints_and_derivatives(self) -> None:
        coeffs = [0.42, 0.35, -0.18, -0.05, 0.48, 0.42]
        bez = BezierVirtualConstraint(coeffs)
        self.assertAlmostEqual(bez.eval(0.0), coeffs[0], places=9)
        self.assertAlmostEqual(bez.eval(1.0), coeffs[-1], places=9)

        eps = 1e-5
        s = 0.42
        fd1 = (bez.eval(s + eps) - bez.eval(s - eps)) / (2.0 * eps)
        fd2 = (bez.eval_d1(s + eps) - bez.eval_d1(s - eps)) / (2.0 * eps)
        self.assertLess(abs(bez.eval_d1(s) - fd1), 1e-4)
        self.assertLess(abs(bez.eval_d2(s) - fd2), 1e-4)

    def test_phase_schedule_c1_smoothness(self) -> None:
        vals = [phase_schedule_gains(i / 200.0) for i in range(201)]
        max_kp_jump = max(abs(vals[i + 1][0] - vals[i][0]) for i in range(200))
        max_ff_jump = max(abs(vals[i + 1][2] - vals[i][2]) for i in range(200))
        self.assertLess(max_kp_jump, 2.5)
        self.assertLess(max_ff_jump, 2.0)


class TestActiveControllerCodegen(unittest.TestCase):
    def test_codegen_and_optional_compile(self) -> None:
        spec = PRESETS["incomplete_qdd_hip"]
        cpp_src = generate_cpp20_header(spec)
        c99_src = generate_c99_header(spec)

        self.assertIn("kWatchdogFallback", cpp_src)
        self.assertIn("kCbfIntervened", cpp_src)
        self.assertIn("noexcept", cpp_src)
        self.assertIn("FLAG_WATCHDOG", c99_src)
        self.assertIn("FLAG_CBF", c99_src)

        clangpp = shutil.which("clang++")
        clang = shutil.which("clang")
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp)
            (td / "ctrl.hpp").write_text(cpp_src, encoding="utf-8")
            (td / "ctrl.h").write_text(c99_src, encoding="utf-8")

            if clangpp:
                driver_cpp = td / "test_cpp.cpp"
                driver_cpp.write_text(
                    """
#include <cassert>
#include <cmath>
#include "ctrl.hpp"
int main() {
  gait_ctrl::IncompleteQddHipController ctrl;
  ctrl.reset();
  uint32_t flags = 0;
  // Watchdog test + fault latch persistence + manual clear
  double u_wd = ctrl.step(0.5, 2.0, 0.5, 0.0, 0.0, 0.01, 0.05, flags);
  assert((flags & gait_ctrl::IncompleteQddHipFlags::kWatchdogFallback) != 0u);
  assert(u_wd < 0.0);
  assert(ctrl.is_fault_latched());
  double u_lat = ctrl.step(0.5, 2.0, 0.5, 0.0, 0.0, 0.01, 0.0, flags);
  assert((flags & gait_ctrl::IncompleteQddHipFlags::kFaultLatched) != 0u && u_lat < 0.0);
  assert(!ctrl.clear_fault(false));
  assert(ctrl.clear_fault(true));
  // NaN input -> 0.0 Nm + latched shutdown
  double u_nan = ctrl.step(NAN, 0.0, 0.5, 0.0, 0.0, 0.001, 0.0, flags);
  assert(u_nan == 0.0 && (flags & gait_ctrl::IncompleteQddHipFlags::kInvalidInput) != 0u);
  assert(ctrl.clear_fault(true));
  // CBF test near upper ROM (1.20 rad) using real gravity/friction-loaded plant
  ctrl.reset();
  double q = 1.0, qd = 2.0;
  bool cbf_hit = false;
  for (int i = 0; i < 600; ++i) {
    double u = ctrl.step(q, qd, 1.8, 0.0, 10.0, 0.001, 0.0, flags);
    if (flags & gait_ctrl::IncompleteQddHipFlags::kCbfIntervened) cbf_hit = true;
    double ff = 8.0 * std::sin(q) + 0.25 * qd + 0.2 * std::tanh(qd / 0.05);
    qd += ((u - ff) / 0.15) * 0.001;
    q += qd * 0.001;
  }
  assert(cbf_hit);
  assert(q <= 1.21);
  // Hard ROM outward-torque block at upper stop
  ctrl.reset();
  double u_hr = ctrl.step(1.20, 0.0, 1.8, 0.0, 30.0, 0.001, 0.0, flags);
  assert(u_hr <= 0.0);
  return 0;
}
""",
                    encoding="utf-8",
                )
                bin_cpp = td / "test_cpp"
                subprocess.run(
                    [clangpp, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(driver_cpp), "-o", str(bin_cpp)],
                    check=True,
                )
                subprocess.run([str(bin_cpp)], check=True)

            if clang:
                driver_c = td / "test_c.c"
                driver_c.write_text(
                    """
#include <assert.h>
#include "ctrl.h"
int main(void) {
  incompleteqddhip_state_t st;
  incompleteqddhip_reset(&st);
  uint32_t flags = 0;
  double u_wd = incompleteqddhip_step(&st, 0.5, 2.0, 0.5, 0.0, 0.0, 0.01, 0.05, &flags);
  assert((flags & INCOMPLETEQDDHIP_FLAG_WATCHDOG) != 0u);
  assert(u_wd < 0.0);
  incompleteqddhip_reset(&st);
  double u_norm = incompleteqddhip_step(&st, 0.2, 0.0, 0.6, 0.0, 0.0, 0.01, 0.0, &flags);
  assert(u_norm > 0.0);
  assert(u_norm <= 35.0);
  return 0;
}
""",
                    encoding="utf-8",
                )
                bin_c = td / "test_c"
                subprocess.run(
                    [clang, "-std=c99", "-Wall", "-Wextra", "-Werror", str(driver_c), "-lm", "-o", str(bin_c)],
                    check=True,
                )
                subprocess.run([str(bin_c)], check=True)


if __name__ == "__main__":
    unittest.main()
