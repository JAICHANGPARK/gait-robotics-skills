#!/usr/bin/env python3
"""Exact 2-DOF sagittal planar leg Lagrangian dynamics, CTC, and transparency control.

Zero-dependency (Python 3 stdlib only). Computes symmetric positive-definite M(q),
Coriolis/centrifugal C(q, qd)*qd, gravity G(q), smooth viscous+Coulomb friction F_f(qd),
Computed Torque Control (CTC), and passivity-bounded zero-torque transparency.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict, Tuple

Vec2 = Tuple[float, float]
Mat2 = Tuple[Tuple[float, float], Tuple[float, float]]


@dataclass
class PlanarLeg2DOF:
    """2-link sagittal thigh+shank model (q1: thigh pitch from -Z, q2: knee flexion)."""

    m1: float = 1.6
    m2: float = 0.9
    l1: float = 0.429
    lc1: float = 0.215
    lc2: float = 0.215
    i1: float = 0.025
    i2: float = 0.014
    b1: float = 0.15
    b2: float = 0.12
    tau_c1: float = 0.25
    tau_c2: float = 0.20
    v_smooth: float = 0.05
    gravity: float = 9.81

    def _inertia_constants(self) -> Tuple[float, float, float]:
        alpha = self.i1 + self.i2 + self.m1 * self.lc1**2 + self.m2 * (self.l1**2 + self.lc2**2)
        beta = self.m2 * self.l1 * self.lc2
        delta = self.i2 + self.m2 * self.lc2**2
        return alpha, beta, delta

    def mass_matrix(self, q: Vec2) -> Mat2:
        alpha, beta, delta = self._inertia_constants()
        c2 = math.cos(q[1])
        m11 = alpha + 2.0 * beta * c2
        m12 = delta + beta * c2
        return ((m11, m12), (m12, delta))

    def coriolis_vector(self, q: Vec2, qd: Vec2) -> Vec2:
        _, beta, _ = self._inertia_constants()
        s2 = math.sin(q[1])
        c1 = -beta * s2 * (2.0 * qd[0] * qd[1] + qd[1] * qd[1])
        c2 = beta * s2 * (qd[0] * qd[0])
        return (c1, c2)

    def gravity_vector(self, q: Vec2) -> Vec2:
        g = self.gravity
        g1 = (self.m1 * self.lc1 + self.m2 * self.l1) * g * math.sin(q[0]) + self.m2 * self.lc2 * g * math.sin(q[0] + q[1])
        g2 = self.m2 * self.lc2 * g * math.sin(q[0] + q[1])
        return (g1, g2)

    def friction_vector(self, qd: Vec2) -> Vec2:
        f1 = self.b1 * qd[0] + self.tau_c1 * math.tanh(qd[0] / self.v_smooth)
        f2 = self.b2 * qd[1] + self.tau_c2 * math.tanh(qd[1] / self.v_smooth)
        return (f1, f2)

    def _solve_2x2(self, m: Mat2, rhs: Vec2) -> Vec2:
        det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
        if det <= 1e-12:
            raise ValueError("Singular or non-positive-definite mass matrix")
        x0 = (m[1][1] * rhs[0] - m[0][1] * rhs[1]) / det
        x1 = (-m[1][0] * rhs[0] + m[0][0] * rhs[1]) / det
        return (x0, x1)

    def forward_dynamics(
        self,
        q: Vec2,
        qd: Vec2,
        tau_act: Vec2,
        tau_human: Vec2 = (0.0, 0.0),
    ) -> Vec2:
        m = self.mass_matrix(q)
        c = self.coriolis_vector(q, qd)
        g = self.gravity_vector(q)
        f = self.friction_vector(qd)
        rhs = (
            tau_act[0] + tau_human[0] - c[0] - g[0] - f[0],
            tau_act[1] + tau_human[1] - c[1] - g[1] - f[1],
        )
        return self._solve_2x2(m, rhs)

    def computed_torque_control(
        self,
        q: Vec2,
        qd: Vec2,
        q_d: Vec2,
        qd_d: Vec2,
        qdd_d: Vec2,
        kp: Vec2 = (100.0, 100.0),
        kd: Vec2 = (20.0, 20.0),
    ) -> Vec2:
        m = self.mass_matrix(q)
        c = self.coriolis_vector(q, qd)
        g = self.gravity_vector(q)
        f = self.friction_vector(qd)
        aq0 = qdd_d[0] + kp[0] * (q_d[0] - q[0]) + kd[0] * (qd_d[0] - qd[0])
        aq1 = qdd_d[1] + kp[1] * (q_d[1] - q[1]) + kd[1] * (qd_d[1] - qd[1])
        return (
            m[0][0] * aq0 + m[0][1] * aq1 + c[0] + g[0] + f[0],
            m[1][0] * aq0 + m[1][1] * aq1 + c[1] + g[1] + f[1],
        )

    def zero_torque_transparency(
        self,
        q: Vec2,
        qd: Vec2,
        gravity_scale: float = 1.0,
        friction_scale: float = 0.8,
    ) -> Vec2:
        g = self.gravity_vector(q)
        f = self.friction_vector(qd)
        return (
            gravity_scale * g[0] + friction_scale * f[0],
            gravity_scale * g[1] + friction_scale * f[1],
        )


def _run_demo() -> Dict:
    leg = PlanarLeg2DOF()
    dt = 0.002
    steps = 1500  # 3.0 s
    q = (0.0, 0.2)
    qd = (0.0, 0.0)
    w = 2.0 * math.pi * 0.8

    err1_sq = 0.0
    err2_sq = 0.0
    for k in range(steps):
        t = k * dt
        q_d = (0.35 * math.sin(w * t), 0.45 + 0.35 * math.sin(w * t - 0.5))
        qd_d = (0.35 * w * math.cos(w * t), 0.35 * w * math.cos(w * t - 0.5))
        qdd_d = (-0.35 * w * w * math.sin(w * t), -0.35 * w * w * math.sin(w * t - 0.5))

        tau = leg.computed_torque_control(q, qd, q_d, qd_d, qdd_d)
        qdd = leg.forward_dynamics(q, qd, tau)
        qd = (qd[0] + qdd[0] * dt, qd[1] + qdd[1] * dt)
        q = (q[0] + qd[0] * dt, q[1] + qd[1] * dt)

        if t >= 1.0:
            err1_sq += (q_d[0] - q[0]) ** 2
            err2_sq += (q_d[1] - q[1]) ** 2

    n_eval = int(steps * 2 / 3)
    m_sample = leg.mass_matrix((0.2, 0.6))
    det_m = m_sample[0][0] * m_sample[1][1] - m_sample[0][1] * m_sample[1][0]
    g_static = leg.gravity_vector((0.35, 0.5))
    tau_trans = leg.zero_torque_transparency((0.35, 0.5), (0.0, 0.0), gravity_scale=1.0, friction_scale=0.8)

    return {
        "mass_matrix_det_sample": round(det_m, 6),
        "ctc_hip_rmse_rad": round(math.sqrt(err1_sq / n_eval), 5),
        "ctc_knee_rmse_rad": round(math.sqrt(err2_sq / n_eval), 5),
        "static_gravity_nm": [round(g_static[0], 4), round(g_static[1], 4)],
        "transparency_comp_nm": [round(tau_trans[0], 4), round(tau_trans[1], 4)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="2-DOF leg dynamics & CTC demo")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
