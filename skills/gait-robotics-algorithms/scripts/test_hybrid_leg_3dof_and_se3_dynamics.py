#!/usr/bin/env python3
"""Unit tests for SE(3) Lie-group mechanics, 3-DOF hybrid GRF dynamics, impact map & codegen."""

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

from active_leg_dynamics_ctc import PlanarLeg2DOF
from hybrid_leg_3dof_and_se3_dynamics import (
    PlanarLeg3DOF,
    _eye,
    _mat_mul,
    _mat_T,
    compute_heel_strike_impact,
    fk_poe_se3,
    generate_coupled_2dof_c99_header,
    generate_coupled_2dof_cpp20_header,
    rodrigues_so3,
    space_jacobian_se3,
    wrench_to_joint_torques,
)


def _det3(R: list[list[float]]) -> float:
    return (
        R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1])
        - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0])
        + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0])
    )


class TestSE3And3DOFDynamics(unittest.TestCase):
    def test_so3_rodrigues_orthogonality_and_det(self) -> None:
        R = rodrigues_so3((1.0, -2.0, 0.5), 1.13)
        RtR = _mat_mul(_mat_T(R), R)
        I = _eye(3)
        for i in range(3):
            for j in range(3):
                self.assertAlmostEqual(RtR[i][j], I[i][j], places=9)
        self.assertAlmostEqual(_det3(R), 1.0, places=9)

    def test_poe_fk_spatial_jacobian_and_wrench_duality(self) -> None:
        l1, l2 = 0.429, 0.431
        M = _eye(4)
        M[2][3] = -(l1 + l2)
        screws = [
            [0.0, -1.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, l1, 0.0, 0.0],  # v = -w x [0, 0, -l1] = [+l1, 0, 0]
        ]
        q = [0.32, 0.48]
        T = fk_poe_se3(M, screws, q)
        th2 = q[0] - q[1]
        self.assertAlmostEqual(T[0][3], l1 * math.sin(q[0]) + l2 * math.sin(th2), places=9)
        self.assertAlmostEqual(T[2][3], -l1 * math.cos(q[0]) - l2 * math.cos(th2), places=9)

        Js = space_jacobian_se3(screws, q)
        self.assertEqual(len(Js), 6)
        self.assertEqual(len(Js[0]), 2)
        # Finite-difference check on spatial angular/linear twist [w; v] = (dT/dq * T^-1)
        eps = 1e-6
        Tp = fk_poe_se3(M, screws, [q[0], q[1] + eps])
        Tm = fk_poe_se3(M, screws, [q[0], q[1] - eps])
        dT = [[(Tp[i][j] - Tm[i][j]) / (2.0 * eps) for j in range(4)] for i in range(4)]
        Tinv = _eye(4)
        for i in range(3):
            for j in range(3):
                Tinv[i][j] = T[j][i]
        p = [T[0][3], T[1][3], T[2][3]]
        for i in range(3):
            Tinv[i][3] = -sum(Tinv[i][j] * p[j] for j in range(3))
        xi = _mat_mul(dT, Tinv)
        self.assertAlmostEqual(Js[1][1], xi[0][2], places=5)  # wy
        self.assertAlmostEqual(Js[3][1], xi[0][3], places=5)  # vx
        self.assertAlmostEqual(Js[5][1], xi[2][3], places=5)  # vz

        tau = wrench_to_joint_torques(Js, [0.0, 10.0, 0.0, 0.0, 0.0, 0.0])
        self.assertAlmostEqual(tau[0], -10.0, places=6)
        self.assertAlmostEqual(tau[1], 10.0, places=6)

    def test_3dof_mass_matrix_spd_and_skew_symmetry(self) -> None:
        leg = PlanarLeg3DOF.from_anthropometry(mass_kg=75.0)
        q = (0.35, 0.65, -0.15)
        qd = (1.1, -0.8, 0.5)
        M = leg.mass_matrix(q)
        for i in range(3):
            self.assertGreater(M[i][i], 0.0)
            for j in range(3):
                self.assertAlmostEqual(M[i][j], M[j][i], places=10)

        # Passivity check: S = M_dot - 2*C must be skew-symmetric (S + S^T == 0)
        eps = 1e-6
        qp = (q[0] + eps * qd[0], q[1] + eps * qd[1], q[2] + eps * qd[2])
        qm = (q[0] - eps * qd[0], q[1] - eps * qd[1], q[2] - eps * qd[2])
        Mp = leg.mass_matrix(qp)
        Mm = leg.mass_matrix(qm)
        M_dot = [[(Mp[i][j] - Mm[i][j]) / (2.0 * eps) for j in range(3)] for i in range(3)]
        C = leg.coriolis_matrix(q, qd)
        S = [[M_dot[i][j] - 2.0 * C[i][j] for j in range(3)] for i in range(3)]
        max_sym_err = max(abs(S[i][j] + S[j][i]) for i in range(3) for j in range(3))
        self.assertLess(max_sym_err, 1e-5)

    def test_3dof_rk4_energy_conservation(self) -> None:
        leg = PlanarLeg3DOF(b=(0.0, 0.0, 0.0), tau_c=(0.0, 0.0, 0.0))
        q = (0.55, 0.85, 0.25)
        qd = (0.2, -0.3, 0.1)
        e0 = leg.mechanical_energy(q, qd)
        dt = 0.002
        for _ in range(500):  # 1.0 s free-swing
            q, qd = leg.step_rk4(q, qd, (0.0, 0.0, 0.0), dt, include_friction=False)
        ef = leg.mechanical_energy(q, qd)
        self.assertLess(abs(ef - e0) / max(1.0, abs(e0)), 1e-4)

    def test_3dof_stance_id_fd_consistency(self) -> None:
        leg = PlanarLeg3DOF.from_anthropometry(mass_kg=80.0)
        q = (0.25, 0.40, 0.10)
        qd = (0.6, -0.5, 0.2)
        qdd_des = (2.1, -1.7, 0.9)
        f_grf = (-35.0, 680.0)
        tau = leg.stance_inverse_dynamics(q, qd, qdd_des, f_grf_xz=f_grf)
        qdd_rec = leg.forward_dynamics(q, qd, tau, f_grf_xz=f_grf)
        for i in range(3):
            self.assertAlmostEqual(qdd_rec[i], qdd_des[i], places=6)

    def test_heel_strike_impact_map_zero_vel_and_dissipation(self) -> None:
        leg = PlanarLeg3DOF.from_anthropometry(mass_kg=75.0)
        imp = compute_heel_strike_impact(leg, (0.38, 0.12, 0.08), (0.9, -0.7, -0.4, 0.25, 0.1))
        self.assertLess(imp["post_contact_vel_norm"], 1e-9)
        self.assertGreaterEqual(imp["energy_loss_j"], -1e-9)
        self.assertGreater(imp["impulse_xz_ns"][1], 0.0)  # upward vertical ground impulse

    def test_coupled_2dof_codegen_parity_and_compile(self) -> None:
        leg = PlanarLeg3DOF.from_anthropometry(mass_kg=75.0)
        leg2 = PlanarLeg2DOF(
            m1=leg.m1, m2=leg.m2, l1=leg.l1, l2=leg.l2, lc1=leg.lc1, lc2=leg.lc2,
            i1=leg.i1, i2=leg.i2, b1=leg.b[0], b2=leg.b[1], tau_c1=leg.tau_c[0], tau_c2=leg.tau_c[1],
            v_smooth=leg.v_smooth, gravity=leg.gravity, j_rotor1=leg.j_rotor1, n1=leg.n1,
            j_rotor2=leg.j_rotor2, n2=leg.n2, knee_flexion_positive=True,
        )
        q = (0.32, 0.55)
        qd = (0.9, -0.7)
        qdd = (1.4, -1.1)
        f_grf = (-30.0, 450.0)
        M2 = leg2.mass_matrix(q)
        c2 = leg2.coriolis_vector(q, qd)
        g2 = leg2.gravity_vector(q)
        f2 = leg2.friction_vector(qd)
        tg2 = leg2.stance_grf_torque(q, f_grf)
        tau_py = (
            M2[0][0] * qdd[0] + M2[0][1] * qdd[1] + c2[0] + g2[0] + f2[0] - tg2[0],
            M2[1][0] * qdd[0] + M2[1][1] * qdd[1] + c2[1] + g2[1] + f2[1] - tg2[1],
        )

        cpp_hdr = generate_coupled_2dof_cpp20_header(leg)
        c99_hdr = generate_coupled_2dof_c99_header(leg)
        clangpp = shutil.which("clang++")
        clang = shutil.which("clang")
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp)
            (td / "coupled.hpp").write_text(cpp_hdr, encoding="utf-8")
            (td / "coupled.h").write_text(c99_hdr, encoding="utf-8")
            if clangpp:
                drv = td / "drv.cpp"
                drv.write_text(
                    f"""
#include <cassert>
#include <cmath>
#include "coupled.hpp"
int main() {{
  auto t = gait_dyn::CoupledLeg2DOF::inverse_dynamics(0.32, 0.55, 0.9, -0.7, 1.4, -1.1, -30.0, 450.0);
  assert(std::abs(t[0] - ({tau_py[0]:.10f})) < 1e-6);
  assert(std::abs(t[1] - ({tau_py[1]:.10f})) < 1e-6);
  return 0;
}}
""",
                    encoding="utf-8",
                )
                exe = td / "drv_cpp"
                subprocess.run([clangpp, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(drv), "-o", str(exe)], check=True)
                subprocess.run([str(exe)], check=True)
            if clang:
                drvc = td / "drv.c"
                drvc.write_text(
                    f"""
#include <assert.h>
#include <math.h>
#include "coupled.h"
int main(void) {{
  double t[2];
  coupled_leg2dof_id(0.32, 0.55, 0.9, -0.7, 1.4, -1.1, -30.0, 450.0, t);
  assert(fabs(t[0] - ({tau_py[0]:.10f})) < 1e-6);
  assert(fabs(t[1] - ({tau_py[1]:.10f})) < 1e-6);
  return 0;
}}
""",
                    encoding="utf-8",
                )
                exec_c = td / "drv_c"
                subprocess.run([clang, "-std=c99", "-Wall", "-Wextra", "-Werror", str(drvc), "-lm", "-o", str(exec_c)], check=True)
                subprocess.run([str(exec_c)], check=True)


if __name__ == "__main__":
    unittest.main()
