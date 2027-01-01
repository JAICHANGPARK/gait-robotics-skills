#!/usr/bin/env python3
"""Modern Robotics SO(3)/SE(3), 3-DOF Hybrid Leg Dynamics, Heel-Strike Impact & Coupled Codegen.

Pure Python 3 standard library only — zero external dependencies.

Covers:
  1. Lynch & Park *Modern Robotics* (Ch. 3-5): SO(3) Rodrigues, SE(3) PoE FK,
     Adjoint, Spatial Jacobian, and wrench-to-torque duality (tau = J^T * F).
  2. Exact REP-103 3-DOF sagittal leg (hip pitch q1, knee flexion q2, ankle DF q3)
     with M(q) (incl. reflected rotor inertias N^2 * J_m), Christoffel C(q, qd)
     satisfying skew-symmetry (M_dot - 2C is skew), gravity G(q), friction F_f(qd),
     contact Jacobian J_c(q), stance GRF torque J_c^T F_grf, and RK4 integration.
  3. Westervelt/Grizzle/Harib HZD rigid inelastic heel-strike impact map (5-DOF
     floating base [x_h, z_h, q1, q2, q3] -> Schur-complement impulse Lambda and
     post-impact velocities qd+ with kinetic energy dissipation check).
  4. Zero-heap C++20 (.hpp) and C99 (.h) coupled 2-DOF REP-103 inverse-dynamics +
     stance GRF headers.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]
Mat = List[List[float]]


# ---------------------------------------------------------------------------
# Linear Algebra Helpers (Pure Stdlib)
# ---------------------------------------------------------------------------
def _zeros(r: int, c: int) -> Mat:
    return [[0.0] * c for _ in range(r)]


def _eye(n: int) -> Mat:
    m = _zeros(n, n)
    for i in range(n):
        m[i][i] = 1.0
    return m


def _mat_mul(A: Mat, B: Mat) -> Mat:
    r, k_len, c = len(A), len(A[0]), len(B[0])
    out = _zeros(r, c)
    for i in range(r):
        for k in range(k_len):
            aik = A[i][k]
            if aik == 0.0:
                continue
            for j in range(c):
                out[i][j] += aik * B[k][j]
    return out


def _mat_T(A: Mat) -> Mat:
    r, c = len(A), len(A[0])
    return [[A[i][j] for i in range(r)] for j in range(c)]


def _mat_vec(A: Mat, v: Sequence[float]) -> List[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in A]


def _mat_solve(A: Mat, b: Sequence[float]) -> List[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(b)
    M = [list(A[i]) + [float(b[i])] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[pivot][col]) < 1e-14:
            raise ValueError("Singular matrix in linear solve")
        if pivot != col:
            M[col], M[pivot] = M[pivot], M[col]
        piv = M[col][col]
        for r in range(col + 1, n):
            factor = M[r][col] / piv
            for c in range(col, n + 1):
                M[r][c] -= factor * M[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = M[r][n] - sum(M[r][c] * x[c] for c in range(r + 1, n))
        x[r] = s / M[r][r]
    return x


def _mat_inv(A: Mat) -> Mat:
    n = len(A)
    cols: List[List[float]] = []
    for j in range(n):
        e = [1.0 if i == j else 0.0 for i in range(n)]
        cols.append(_mat_solve(A, e))
    return _mat_T(cols)


# ---------------------------------------------------------------------------
# Section A: Modern Robotics SO(3) / SE(3) Lie-Group Utilities
# ---------------------------------------------------------------------------
def skew(w: Sequence[float]) -> Mat:
    """Return 3x3 skew-symmetric matrix [w] for a 3-vector w."""
    return [
        [0.0, -w[2], w[1]],
        [w[2], 0.0, -w[0]],
        [-w[1], w[0], 0.0],
    ]


def rodrigues_so3(w_hat: Sequence[float], theta: float) -> Mat:
    """Matrix exponential exp([w_hat]*theta) in SO(3) (unit axis w_hat)."""
    norm = math.sqrt(w_hat[0] ** 2 + w_hat[1] ** 2 + w_hat[2] ** 2)
    if norm < 1e-12:
        return _eye(3)
    w = (w_hat[0] / norm, w_hat[1] / norm, w_hat[2] / norm)
    K = skew(w)
    K2 = _mat_mul(K, K)
    s = math.sin(theta)
    c = 1.0 - math.cos(theta)
    R = _eye(3)
    for i in range(3):
        for j in range(3):
            R[i][j] += s * K[i][j] + c * K2[i][j]
    return R


def se3_exp(screw_axis: Sequence[float], theta: float) -> Mat:
    """Matrix exponential exp([S]*theta) in SE(3) for 6D screw axis S = [w; v]."""
    w = (screw_axis[0], screw_axis[1], screw_axis[2])
    v = (screw_axis[3], screw_axis[4], screw_axis[5])
    wn = math.sqrt(w[0] ** 2 + w[1] ** 2 + w[2] ** 2)
    T = _eye(4)
    if wn < 1e-12:
        T[0][3] = v[0] * theta
        T[1][3] = v[1] * theta
        T[2][3] = v[2] * theta
        return T
    w_unit = (w[0] / wn, w[1] / wn, w[2] / wn)
    v_unit = (v[0] / wn, v[1] / wn, v[2] / wn)
    th = theta * wn
    R = rodrigues_so3(w_unit, th)
    K = skew(w_unit)
    K2 = _mat_mul(K, K)
    c1 = 1.0 - math.cos(th)
    c2 = th - math.sin(th)
    G = _zeros(3, 3)
    for i in range(3):
        for j in range(3):
            G[i][j] = (th if i == j else 0.0) + c1 * K[i][j] + c2 * K2[i][j]
    p = _mat_vec(G, v_unit)
    for i in range(3):
        for j in range(3):
            T[i][j] = R[i][j]
        T[i][3] = p[i]
    return T


def adjoint_se3(T: Mat) -> Mat:
    """Return 6x6 Adjoint matrix Ad_T for homogeneous transform T in SE(3)."""
    R = [[T[i][j] for j in range(3)] for i in range(3)]
    p = (T[0][3], T[1][3], T[2][3])
    pR = _mat_mul(skew(p), R)
    Ad = _zeros(6, 6)
    for i in range(3):
        for j in range(3):
            Ad[i][j] = R[i][j]
            Ad[i + 3][j] = pR[i][j]
            Ad[i + 3][j + 3] = R[i][j]
    return Ad


def fk_poe_se3(M: Mat, screw_axes: Sequence[Sequence[float]], q: Sequence[float]) -> Mat:
    """Forward kinematics via Product of Exponentials in space frame."""
    if len(screw_axes) != len(q):
        raise ValueError("screw_axes and q must have equal length")
    T = _eye(4)
    for s, th in zip(screw_axes, q):
        T = _mat_mul(T, se3_exp(s, th))
    return _mat_mul(T, M)


def space_jacobian_se3(screw_axes: Sequence[Sequence[float]], q: Sequence[float]) -> Mat:
    """Exact 6xN spatial Jacobian J_s(q) via Lie-group Adjoint recursion."""
    n = len(screw_axes)
    if n != len(q):
        raise ValueError("screw_axes and q must have equal length")
    Js = _zeros(6, n)
    T = _eye(4)
    for j in range(n):
        if j == 0:
            col = list(screw_axes[0])
        else:
            T = _mat_mul(T, se3_exp(screw_axes[j - 1], q[j - 1]))
            col = _mat_vec(adjoint_se3(T), screw_axes[j])
        for i in range(6):
            Js[i][j] = col[i]
    return Js


def wrench_to_joint_torques(J: Mat, wrench: Sequence[float]) -> List[float]:
    """Static duality tau = J^T * wrench."""
    return _mat_vec(_mat_T(J), wrench)


# ---------------------------------------------------------------------------
# Section B: Exact REP-103 3-DOF Sagittal Hybrid Stance/Swing Leg Dynamics
# ---------------------------------------------------------------------------
@dataclass
class PlanarLeg3DOF:
    """3-DOF sagittal leg: q1=hip flex (+X), q2=knee flex (-X), q3=ankle DF (+Z).

    Absolute link angles:
      theta1 = q1           (thigh from -Z toward +X)
      theta2 = q1 - q2      (shank from -Z toward +X)
      theta3 = q1 - q2 + q3 (foot sole from +X toward +Z)
    """

    m_hip_base: float = 55.0
    m1: float = 9.1
    m2: float = 4.4
    m3: float = 1.5
    l1: float = 0.429
    l2: float = 0.431
    l3: float = 0.200
    lc1: float = 0.186
    lc2: float = 0.187
    lc3: float = 0.100
    i1: float = 0.175
    i2: float = 0.075
    i3: float = 0.010
    j_rotor1: float = 6.0e-5
    n1: float = 24.0
    j_rotor2: float = 6.0e-5
    n2: float = 24.0
    j_rotor3: float = 4.5e-5
    n3: float = 20.0
    b: Vec3 = (0.20, 0.16, 0.12)
    tau_c: Vec3 = (0.25, 0.20, 0.15)
    v_smooth: float = 0.05
    gravity: float = 9.81

    @classmethod
    def from_anthropometry(
        cls,
        mass_kg: float = 75.0,
        thigh_len_m: float = 0.429,
        shank_len_m: float = 0.431,
        foot_len_m: float = 0.255,
        exo_thigh_mass_kg: float = 1.6,
        exo_shank_mass_kg: float = 0.9,
        exo_foot_mass_kg: float = 0.45,
        n_hip: float = 24.0,
        n_knee: float = 24.0,
        n_ankle: float = 20.0,
    ) -> "PlanarLeg3DOF":
        """Build 3-DOF Winter (2009) + exoskeleton inertial model."""
        m1 = 0.100 * mass_kg + exo_thigh_mass_kg
        m2 = 0.0465 * mass_kg + exo_shank_mass_kg
        m3 = 0.0145 * mass_kg + exo_foot_mass_kg
        m_base = max(10.0, mass_kg - (0.100 + 0.0465 + 0.0145) * mass_kg)
        return cls(
            m_hip_base=m_base,
            m1=m1,
            m2=m2,
            m3=m3,
            l1=thigh_len_m,
            l2=shank_len_m,
            l3=0.75 * foot_len_m,
            lc1=0.433 * thigh_len_m,
            lc2=0.433 * shank_len_m,
            lc3=0.50 * (0.75 * foot_len_m),
            i1=m1 * (0.323 * thigh_len_m) ** 2,
            i2=m2 * (0.302 * shank_len_m) ** 2,
            i3=m3 * (0.25 * foot_len_m) ** 2,
            n1=n_hip,
            n2=n_knee,
            n3=n_ankle,
        )

    def _com_and_contact_jacobians_5d(self, q_leg: Vec3) -> Dict[str, Any]:
        """Exact 2x5 translational Jacobians for floating-base q_e=[x_h, z_h, q1, q2, q3]."""
        q1, q2, q3 = q_leg
        th1 = q1
        th2 = q1 - q2
        th3 = q1 - q2 + q3
        c1, s1 = math.cos(th1), math.sin(th1)
        c2, s2 = math.cos(th2), math.sin(th2)
        c3, s3 = math.cos(th3), math.sin(th3)

        # J_v1 = d[p_c1]/d[xh, zh, q1, q2, q3]
        Jv1 = [
            [1.0, 0.0, self.lc1 * c1, 0.0, 0.0],
            [0.0, 1.0, self.lc1 * s1, 0.0, 0.0],
        ]
        # J_v2
        Jv2 = [
            [1.0, 0.0, self.l1 * c1 + self.lc2 * c2, -self.lc2 * c2, 0.0],
            [0.0, 1.0, self.l1 * s1 + self.lc2 * s2, -self.lc2 * s2, 0.0],
        ]
        # Foot CoM: p_c3 = p_ankle + [lc3*c3, lc3*s3] -> d/dth3 = [-lc3*s3, lc3*c3]
        Jv3 = [
            [1.0, 0.0, self.l1 * c1 + self.l2 * c2 - self.lc3 * s3, -self.l2 * c2 + self.lc3 * s3, -self.lc3 * s3],
            [0.0, 1.0, self.l1 * s1 + self.l2 * s2 + self.lc3 * c3, -self.l2 * s2 - self.lc3 * c3, self.lc3 * c3],
        ]
        # Foot contact (toe/sole) point: p_f = p_ankle + [l3*c3, l3*s3]
        Jc = [
            [1.0, 0.0, self.l1 * c1 + self.l2 * c2 - self.l3 * s3, -self.l2 * c2 + self.l3 * s3, -self.l3 * s3],
            [0.0, 1.0, self.l1 * s1 + self.l2 * s2 + self.l3 * c3, -self.l2 * s2 - self.lc3 * 0.0 - self.l3 * c3, self.l3 * c3],
        ]
        return {
            "th": (th1, th2, th3),
            "Jv_base": [[1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0, 0.0]],
            "Jv1": Jv1,
            "Jv2": Jv2,
            "Jv3": Jv3,
            "Jc": Jc,
            "Jw1": [[0.0, 0.0, 1.0, 0.0, 0.0]],
            "Jw2": [[0.0, 0.0, 1.0, -1.0, 0.0]],
            "Jw3": [[0.0, 0.0, 1.0, -1.0, 1.0]],
        }

    def floating_base_mass_matrix(self, q_leg: Vec3) -> Mat:
        """Exact 5x5 SPD floating-base mass matrix M_e(q_e) for [x_h, z_h, q1, q2, q3]."""
        jac = self._com_and_contact_jacobians_5d(q_leg)
        M = _zeros(5, 5)
        parts = [
            (self.m_hip_base, jac["Jv_base"]),
            (self.m1, jac["Jv1"]),
            (self.m2, jac["Jv2"]),
            (self.m3, jac["Jv3"]),
            (self.i1, jac["Jw1"]),
            (self.i2, jac["Jw2"]),
            (self.i3, jac["Jw3"]),
        ]
        for mass, J in parts:
            JtJ = _mat_mul(_mat_T(J), J)
            for i in range(5):
                for j in range(5):
                    M[i][j] += mass * JtJ[i][j]
        M[2][2] += (self.n1 ** 2) * self.j_rotor1
        M[3][3] += (self.n2 ** 2) * self.j_rotor2
        M[4][4] += (self.n3 ** 2) * self.j_rotor3
        return M

    def mass_matrix(self, q: Vec3) -> Mat:
        """Exact 3x3 SPD fixed-hip mass matrix M(q) (incl. N^2 * J_rotor)."""
        Me = self.floating_base_mass_matrix(q)
        return [[Me[i + 2][j + 2] for j in range(3)] for i in range(3)]

    def coriolis_matrix(self, q: Vec3, qd: Vec3, eps: float = 1e-6) -> Mat:
        """Exact Christoffel matrix C(q, qd) satisfying skew-symmetry of (M_dot - 2C)."""
        dM: List[Mat] = []
        for k in range(3):
            qp = list(q)
            qm = list(q)
            qp[k] += eps
            qm[k] -= eps
            Mp = self.mass_matrix((qp[0], qp[1], qp[2]))
            Mm = self.mass_matrix((qm[0], qm[1], qm[2]))
            dMk = [[(Mp[i][j] - Mm[i][j]) / (2.0 * eps) for j in range(3)] for i in range(3)]
            dM.append(dMk)
        C = _zeros(3, 3)
        for i in range(3):
            for j in range(3):
                s = 0.0
                for k in range(3):
                    s += 0.5 * (dM[k][i][j] + dM[j][i][k] - dM[i][j][k]) * qd[k]
                C[i][j] = s
        return C

    def coriolis_vector(self, q: Vec3, qd: Vec3) -> Vec3:
        cv = _mat_vec(self.coriolis_matrix(q, qd), qd)
        return (cv[0], cv[1], cv[2])

    def gravity_vector(self, q: Vec3) -> Vec3:
        """Exact gravity torque vector G_k = dV/dq_k = sum m_i * g * d(z_ci)/dq_k."""
        jac = self._com_and_contact_jacobians_5d(q)
        g = self.gravity
        out = [0.0, 0.0, 0.0]
        for k in range(3):
            out[k] = g * (
                self.m1 * jac["Jv1"][1][k + 2]
                + self.m2 * jac["Jv2"][1][k + 2]
                + self.m3 * jac["Jv3"][1][k + 2]
            )
        return (out[0], out[1], out[2])

    def contact_jacobian(self, q: Vec3) -> Mat:
        """Exact 2x3 foot contact Jacobian J_c(q) = d[x_f, z_f]/d[q1, q2, q3]."""
        Jc5 = self._com_and_contact_jacobians_5d(q)["Jc"]
        return [[Jc5[r][c + 2] for c in range(3)] for r in range(2)]

    def contact_jacobian_5d(self, q: Vec3) -> Mat:
        """Exact 2x5 floating-base foot contact Jacobian J_c(q_e)."""
        return self._com_and_contact_jacobians_5d(q)["Jc"]

    def friction_vector(self, qd: Vec3) -> Vec3:
        return (
            self.b[0] * qd[0] + self.tau_c[0] * math.tanh(qd[0] / self.v_smooth),
            self.b[1] * qd[1] + self.tau_c[1] * math.tanh(qd[1] / self.v_smooth),
            self.b[2] * qd[2] + self.tau_c[2] * math.tanh(qd[2] / self.v_smooth),
        )

    def mechanical_energy(self, q: Vec3, qd: Vec3, z_h: float = 0.9) -> float:
        """Total mechanical energy K + V for fixed-hip 3-DOF leg (energy conservation QA)."""
        M = self.mass_matrix(q)
        Mq = _mat_vec(M, qd)
        ke = 0.5 * sum(qd[i] * Mq[i] for i in range(3))
        th1 = q[0]
        th2 = q[0] - q[1]
        th3 = q[0] - q[1] + q[2]
        z1 = z_h - self.lc1 * math.cos(th1)
        z2 = z_h - self.l1 * math.cos(th1) - self.lc2 * math.cos(th2)
        z3 = z_h - self.l1 * math.cos(th1) - self.l2 * math.cos(th2) + self.lc3 * math.sin(th3)
        pe = self.gravity * (self.m1 * z1 + self.m2 * z2 + self.m3 * z3)
        return ke + pe

    def stance_inverse_dynamics(
        self,
        q: Vec3,
        qd: Vec3,
        qdd: Vec3,
        f_grf_xz: Vec2 = (0.0, 0.0),
        include_friction: bool = True,
    ) -> Vec3:
        """Inverse dynamics: tau = M(q)*qdd + C(q,qd)*qd + G(q) + F_f(qd) - J_c(q)^T F_grf."""
        M = self.mass_matrix(q)
        Mq = _mat_vec(M, qdd)
        c = self.coriolis_vector(q, qd)
        g = self.gravity_vector(q)
        f = self.friction_vector(qd) if include_friction else (0.0, 0.0, 0.0)
        tau_grf = _mat_vec(_mat_T(self.contact_jacobian(q)), f_grf_xz)
        return (
            Mq[0] + c[0] + g[0] + f[0] - tau_grf[0],
            Mq[1] + c[1] + g[1] + f[1] - tau_grf[1],
            Mq[2] + c[2] + g[2] + f[2] - tau_grf[2],
        )

    def forward_dynamics(
        self,
        q: Vec3,
        qd: Vec3,
        tau_act: Vec3,
        f_grf_xz: Vec2 = (0.0, 0.0),
        include_friction: bool = True,
    ) -> Vec3:
        M = self.mass_matrix(q)
        c = self.coriolis_vector(q, qd)
        g = self.gravity_vector(q)
        f = self.friction_vector(qd) if include_friction else (0.0, 0.0, 0.0)
        tau_grf = _mat_vec(_mat_T(self.contact_jacobian(q)), f_grf_xz)
        rhs = [tau_act[i] + tau_grf[i] - c[i] - g[i] - f[i] for i in range(3)]
        sol = _mat_solve(M, rhs)
        return (sol[0], sol[1], sol[2])

    def step_rk4(
        self,
        q: Vec3,
        qd: Vec3,
        tau_act: Vec3,
        dt: float,
        f_grf_xz: Vec2 = (0.0, 0.0),
        include_friction: bool = True,
    ) -> Tuple[Vec3, Vec3]:
        def deriv(sq: Vec3, sqd: Vec3) -> Tuple[Vec3, Vec3]:
            return sqd, self.forward_dynamics(sq, sqd, tau_act, f_grf_xz, include_friction)

        k1q, k1v = deriv(q, qd)
        k2q, k2v = deriv(
            (q[0] + 0.5 * dt * k1q[0], q[1] + 0.5 * dt * k1q[1], q[2] + 0.5 * dt * k1q[2]),
            (qd[0] + 0.5 * dt * k1v[0], qd[1] + 0.5 * dt * k1v[1], qd[2] + 0.5 * dt * k1v[2]),
        )
        k3q, k3v = deriv(
            (q[0] + 0.5 * dt * k2q[0], q[1] + 0.5 * dt * k2q[1], q[2] + 0.5 * dt * k2q[2]),
            (qd[0] + 0.5 * dt * k2v[0], qd[1] + 0.5 * dt * k2v[1], qd[2] + 0.5 * dt * k2v[2]),
        )
        k4q, k4v = deriv(
            (q[0] + dt * k3q[0], q[1] + dt * k3q[1], q[2] + dt * k3q[2]),
            (qd[0] + dt * k3v[0], qd[1] + dt * k3v[1], qd[2] + dt * k3v[2]),
        )
        q_next = (
            q[0] + (dt / 6.0) * (k1q[0] + 2.0 * k2q[0] + 2.0 * k3q[0] + k4q[0]),
            q[1] + (dt / 6.0) * (k1q[1] + 2.0 * k2q[1] + 2.0 * k3q[1] + k4q[1]),
            q[2] + (dt / 6.0) * (k1q[2] + 2.0 * k2q[2] + 2.0 * k3q[2] + k4q[2]),
        )
        qd_next = (
            qd[0] + (dt / 6.0) * (k1v[0] + 2.0 * k2v[0] + 2.0 * k3v[0] + k4v[0]),
            qd[1] + (dt / 6.0) * (k1v[1] + 2.0 * k2v[1] + 2.0 * k3v[1] + k4v[1]),
            qd[2] + (dt / 6.0) * (k1v[2] + 2.0 * k2v[2] + 2.0 * k3v[2] + k4v[2]),
        )
        return q_next, qd_next


# ---------------------------------------------------------------------------
# Section C: HZD Rigid Inelastic Heel-Strike Impact Map (Delta_qd)
# ---------------------------------------------------------------------------
def compute_heel_strike_impact(
    leg: PlanarLeg3DOF,
    q_leg: Vec3,
    qd_floating_5d: Sequence[float],
) -> Dict[str, Any]:
    """Solve rigid inelastic heel-strike impact for q_e = [x_h, z_h, q1, q2, q3].

    Lambda = -(J_c M_e^-1 J_c^T)^-1 J_c qd^-
    qd^+   = qd^- + M_e^-1 J_c^T Lambda
    """
    if len(qd_floating_5d) != 5:
        raise ValueError("qd_floating_5d must have length 5: [vx_h, vz_h, qd1, qd2, qd3]")
    Me = leg.floating_base_mass_matrix(q_leg)
    Me_inv = _mat_inv(Me)
    Jc = leg.contact_jacobian_5d(q_leg)
    JcT = _mat_T(Jc)
    A_imp = _mat_mul(_mat_mul(Jc, Me_inv), JcT)  # 2x2 Delassus matrix
    v_pre = _mat_vec(Jc, qd_floating_5d)
    lam = _mat_solve(A_imp, [-v_pre[0], -v_pre[1]])
    delta_qd = _mat_vec(_mat_mul(Me_inv, JcT), lam)
    qd_post = [float(qd_floating_5d[i]) + delta_qd[i] for i in range(5)]
    v_post = _mat_vec(Jc, qd_post)

    M_qd_pre = _mat_vec(Me, qd_floating_5d)
    M_qd_post = _mat_vec(Me, qd_post)
    ke_pre = 0.5 * sum(qd_floating_5d[i] * M_qd_pre[i] for i in range(5))
    ke_post = 0.5 * sum(qd_post[i] * M_qd_post[i] for i in range(5))
    return {
        "qd_post_5d": [round(x, 8) for x in qd_post],
        "impulse_xz_ns": [round(lam[0], 6), round(lam[1], 6)],
        "pre_contact_vel_xz_m_s": [round(v_pre[0], 6), round(v_pre[1], 6)],
        "post_contact_vel_norm": math.hypot(v_post[0], v_post[1]),
        "ke_pre_j": round(ke_pre, 6),
        "ke_post_j": round(ke_post, 6),
        "energy_loss_j": round(ke_pre - ke_post, 6),
    }


# ---------------------------------------------------------------------------
# Section D: Coupled 2-DOF REP-103 Zero-Heap C++20 / C99 Inverse-Dynamics Codegen
# ---------------------------------------------------------------------------
def generate_coupled_2dof_cpp20_header(leg: PlanarLeg3DOF) -> str:
    """Emit zero-heap C++20 coupled 2-DOF REP-103 inverse dynamics + stance GRF header."""
    alpha = leg.i1 + leg.i2 + leg.m1 * leg.lc1**2 + leg.m2 * (leg.l1**2 + leg.lc2**2)
    beta = leg.m2 * leg.l1 * leg.lc2
    delta = leg.i2 + leg.m2 * leg.lc2**2
    jm1 = (leg.n1**2) * leg.j_rotor1
    jm2 = (leg.n2**2) * leg.j_rotor2
    return f"""// Auto-generated coupled 2-DOF REP-103 inverse dynamics + GRF (C++20, zero-heap)
#pragma once
#include <array>
#include <cmath>

namespace gait_dyn {{

struct CoupledLeg2DOF {{
  static constexpr double kAlpha = {alpha:.10f};
  static constexpr double kBeta  = {beta:.10f};
  static constexpr double kDelta = {delta:.10f};
  static constexpr double kJm1   = {jm1:.10f};
  static constexpr double kJm2   = {jm2:.10f};
  static constexpr double kM1Lc1 = {(leg.m1 * leg.lc1):.10f};
  static constexpr double kM2L1  = {(leg.m2 * leg.l1):.10f};
  static constexpr double kM2Lc2 = {(leg.m2 * leg.lc2):.10f};
  static constexpr double kL1    = {leg.l1:.10f};
  static constexpr double kL2    = {leg.l2:.10f};
  static constexpr double kG     = {leg.gravity:.10f};
  static constexpr double kB1    = {leg.b[0]:.10f};
  static constexpr double kB2    = {leg.b[1]:.10f};
  static constexpr double kTc1   = {leg.tau_c[0]:.10f};
  static constexpr double kTc2   = {leg.tau_c[1]:.10f};
  static constexpr double kVs    = {leg.v_smooth:.10f};

  static std::array<double, 2> inverse_dynamics(
      double q1, double q2, double qd1, double qd2,
      double qdd1, double qdd2, double fx_grf, double fz_grf) noexcept {{
    const double c2 = std::cos(q2);
    const double s2 = std::sin(q2);
    const double m11 = kAlpha + 2.0 * kBeta * c2 + kJm1;
    const double m12 = -(kDelta + kBeta * c2);
    const double m22 = kDelta + kJm2;

    const double c1_v = kBeta * s2 * (qd2 * qd2 - 2.0 * qd1 * qd2);
    const double c2_v = kBeta * s2 * (qd1 * qd1);

    const double th2 = q1 - q2;
    const double g1 = (kM1Lc1 + kM2L1) * kG * std::sin(q1) + kM2Lc2 * kG * std::sin(th2);
    const double g2 = -kM2Lc2 * kG * std::sin(th2);

    const double f1 = kB1 * qd1 + kTc1 * std::tanh(qd1 / kVs);
    const double f2 = kB2 * qd2 + kTc2 * std::tanh(qd2 / kVs);

    // Foot Jacobian J = d[x, z]/d[q1, q2] for REP-103 (theta2 = q1 - q2)
    const double j00 = kL1 * std::cos(q1) + kL2 * std::cos(th2);
    const double j01 = -kL2 * std::cos(th2);
    const double j10 = kL1 * std::sin(q1) + kL2 * std::sin(th2);
    const double j11 = -kL2 * std::sin(th2);
    const double tg1 = j00 * fx_grf + j10 * fz_grf;
    const double tg2 = j01 * fx_grf + j11 * fz_grf;

    return {{
        m11 * qdd1 + m12 * qdd2 + c1_v + g1 + f1 - tg1,
        m12 * qdd1 + m22 * qdd2 + c2_v + g2 + f2 - tg2,
    }};
  }}
}};

}}  // namespace gait_dyn
"""


def generate_coupled_2dof_c99_header(leg: PlanarLeg3DOF) -> str:
    """Emit zero-heap ISO C99 coupled 2-DOF REP-103 inverse dynamics + GRF header."""
    alpha = leg.i1 + leg.i2 + leg.m1 * leg.lc1**2 + leg.m2 * (leg.l1**2 + leg.lc2**2)
    beta = leg.m2 * leg.l1 * leg.lc2
    delta = leg.i2 + leg.m2 * leg.lc2**2
    jm1 = (leg.n1**2) * leg.j_rotor1
    jm2 = (leg.n2**2) * leg.j_rotor2
    return f"""/* Auto-generated coupled 2-DOF REP-103 inverse dynamics + GRF (ISO C99, zero-heap) */
#ifndef GAIT_COUPLED_LEG_2DOF_H
#define GAIT_COUPLED_LEG_2DOF_H

#include <math.h>

static inline void coupled_leg2dof_id(
    double q1, double q2, double qd1, double qd2,
    double qdd1, double qdd2, double fx_grf, double fz_grf,
    double out_tau[2]) {{
  const double alpha = {alpha:.10f};
  const double beta  = {beta:.10f};
  const double delta = {delta:.10f};
  const double jm1   = {jm1:.10f};
  const double jm2   = {jm2:.10f};
  const double m1lc1 = {(leg.m1 * leg.lc1):.10f};
  const double m2l1  = {(leg.m2 * leg.l1):.10f};
  const double m2lc2 = {(leg.m2 * leg.lc2):.10f};
  const double l1    = {leg.l1:.10f};
  const double l2    = {leg.l2:.10f};
  const double g     = {leg.gravity:.10f};
  const double b1    = {leg.b[0]:.10f};
  const double b2    = {leg.b[1]:.10f};
  const double tc1   = {leg.tau_c[0]:.10f};
  const double tc2   = {leg.tau_c[1]:.10f};
  const double vs    = {leg.v_smooth:.10f};

  const double c2 = cos(q2);
  const double s2 = sin(q2);
  const double m11 = alpha + 2.0 * beta * c2 + jm1;
  const double m12 = -(delta + beta * c2);
  const double m22 = delta + jm2;

  const double c1_v = beta * s2 * (qd2 * qd2 - 2.0 * qd1 * qd2);
  const double c2_v = beta * s2 * (qd1 * qd1);

  const double th2 = q1 - q2;
  const double g1 = (m1lc1 + m2l1) * g * sin(q1) + m2lc2 * g * sin(th2);
  const double g2 = -m2lc2 * g * sin(th2);

  const double f1 = b1 * qd1 + tc1 * tanh(qd1 / vs);
  const double f2 = b2 * qd2 + tc2 * tanh(qd2 / vs);

  const double j00 = l1 * cos(q1) + l2 * cos(th2);
  const double j01 = -l2 * cos(th2);
  const double j10 = l1 * sin(q1) + l2 * sin(th2);
  const double j11 = -l2 * sin(th2);
  const double tg1 = j00 * fx_grf + j10 * fz_grf;
  const double tg2 = j01 * fx_grf + j11 * fz_grf;

  out_tau[0] = m11 * qdd1 + m12 * qdd2 + c1_v + g1 + f1 - tg1;
  out_tau[1] = m12 * qdd1 + m22 * qdd2 + c2_v + g2 + f2 - tg2;
}}

#endif /* GAIT_COUPLED_LEG_2DOF_H */
"""


def _run_demo() -> Dict[str, Any]:
    leg = PlanarLeg3DOF.from_anthropometry(mass_kg=75.0)
    q = (0.30, 0.45, 0.12)
    qd = (0.8, -0.6, 0.3)
    qdd = (1.5, -1.0, 0.5)
    tau_stance = leg.stance_inverse_dynamics(q, qd, qdd, f_grf_xz=(-45.0, 720.0))
    imp = compute_heel_strike_impact(leg, (0.35, 0.10, 0.05), (0.8, -0.6, -0.5, 0.2, 0.1))
    M_home = _eye(4)
    M_home[2][3] = -(leg.l1 + leg.l2)
    screws = [
        [0.0, -1.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, leg.l1, 0.0, 0.0],  # v = -w x [0, 0, -l1] = [+l1, 0, 0]
    ]
    T_fk = fk_poe_se3(M_home, screws, [0.3, 0.45])
    return {
        "stance_inverse_dynamics_nm": [round(x, 3) for x in tau_stance],
        "heel_strike_impact": imp,
        "poe_ankle_xz_m": [round(T_fk[0][3], 5), round(T_fk[2][3], 5)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="3-DOF hybrid leg dynamics, SE(3) PoE & heel-strike impact")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
