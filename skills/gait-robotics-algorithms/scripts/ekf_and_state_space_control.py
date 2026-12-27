#!/usr/bin/env python3
"""Joseph-Form Extended Kalman Filter (EKF) & Discrete State-Space DARE LQR Analyzer.

Pure Python 3 standard library only — zero external dependencies.

Grounded in classic robotics textbooks:
  - Thrun, Burgard & Fox, *Probabilistic Robotics* (EKF, innovation gating)
  - Astrom & Murray, *Feedback Systems* (state-space controllability, DARE LQR, stability)
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

Mat = List[List[float]]


def _zeros(r: int, c: int) -> Mat:
    return [[0.0] * c for _ in range(r)]


def _eye(n: int) -> Mat:
    m = _zeros(n, n)
    for i in range(n):
        m[i][i] = 1.0
    return m


def _mat_T(A: Mat) -> Mat:
    return [[A[i][j] for i in range(len(A))] for j in range(len(A[0]))]


def _mat_add(A: Mat, B: Mat) -> Mat:
    return [[A[i][j] + B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def _mat_sub(A: Mat, B: Mat) -> Mat:
    return [[A[i][j] - B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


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


def _mat_vec(A: Mat, v: Sequence[float]) -> List[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in A]


def _mat_solve(A: Mat, b: Sequence[float]) -> List[float]:
    n = len(b)
    M = [list(A[i]) + [float(b[i])] for i in range(n)]
    for col in range(n):
        piv_r = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv_r][col]) < 1e-14:
            raise ValueError("Singular matrix")
        if piv_r != col:
            M[col], M[piv_r] = M[piv_r], M[col]
        piv = M[col][col]
        for r in range(col + 1, n):
            fac = M[r][col] / piv
            for c in range(col, n + 1):
                M[r][c] -= fac * M[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][c] * x[c] for c in range(r + 1, n))) / M[r][r]
    return x


def _mat_inv(A: Mat) -> Mat:
    n = len(A)
    cols = [_mat_solve(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return _mat_T(cols)


def _matrix_rank(A: Mat, tol: float = 1e-9) -> int:
    M = [list(row) for row in A]
    r_cnt, c_cnt = len(M), len(M[0])
    rank = 0
    for col in range(c_cnt):
        if rank >= r_cnt:
            break
        piv_r = max(range(rank, r_cnt), key=lambda r: abs(M[r][col]))
        if abs(M[piv_r][col]) <= tol:
            continue
        M[rank], M[piv_r] = M[piv_r], M[rank]
        piv = M[rank][col]
        for r in range(rank + 1, r_cnt):
            fac = M[r][col] / piv
            for c in range(col, c_cnt):
                M[r][c] -= fac * M[rank][c]
        rank += 1
    return rank


def _is_spd(P: Mat) -> bool:
    """Sylvester leading-principal-minor check for small symmetric matrices."""
    n = len(P)
    for k in range(1, n + 1):
        sub = [[P[i][j] for j in range(k)] for i in range(k)]
        # Gaussian elimination determinant
        det = 1.0
        M = [list(r) for r in sub]
        for c in range(k):
            piv_r = max(range(c, k), key=lambda r: abs(M[r][c]))
            if abs(M[piv_r][c]) <= 1e-14:
                return False
            if piv_r != c:
                M[c], M[piv_r] = M[piv_r], M[c]
                det = -det
            det *= M[c][c]
            for r in range(c + 1, k):
                fac = M[r][c] / M[c][c]
                for cc in range(c, k):
                    M[r][cc] -= fac * M[c][cc]
        if det <= 0.0:
            return False
    return True


def _spectral_radius_estimate(A: Mat, steps: int = 80) -> float:
    """Estimate spectral radius rho(A) via power iteration on A and A^k norm (for small n)."""
    n = len(A)
    # Exact formula for 1x1 and 2x2 matrices
    if n == 1:
        return abs(A[0][0])
    if n == 2:
        tr = A[0][0] + A[1][1]
        det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
        disc = tr * tr - 4.0 * det
        if disc < 0.0:
            return math.sqrt(max(0.0, det))
        s = math.sqrt(disc)
        return max(abs(0.5 * (tr + s)), abs(0.5 * (tr - s)))
    # Gelfand's formula ||A^k||^(1/k) is immune to complex conjugate eigenvalues
    Ak = _eye(n)
    for _ in range(steps):
        Ak = _mat_mul(Ak, A)
    frob = math.sqrt(sum(Ak[i][j] ** 2 for i in range(n) for j in range(n)))
    return frob ** (1.0 / steps) if frob > 0.0 else 0.0


@dataclass
class JointAndTrunkEKF:
    """3-state Joseph-form EKF estimating [angle_rad, omega_rad_s, gyro_bias_rad_s]."""

    x: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    P: Mat = field(default_factory=lambda: [[0.05, 0.0, 0.0], [0.0, 0.1, 0.0], [0.0, 0.0, 0.02]])
    q_angle: float = 1e-4
    q_omega: float = 5e-3
    q_bias: float = 1e-5
    r_angle_meas: float = 4e-4
    r_accel_tilt: float = 2.5e-2
    mahalanobis_gate: float = 4.0

    def predict(self, gyro_meas_rad_s: float, dt: float) -> Tuple[List[float], Mat]:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        theta, _omega, bias = self.x
        omega_est = gyro_meas_rad_s - bias
        self.x = [theta + omega_est * dt, omega_est, bias]
        # State-transition Jacobian F = d f / d x
        F = [
            [1.0, 0.0, -dt],
            [0.0, 0.0, -1.0],
            [0.0, 0.0, 1.0],
        ]
        Q = [
            [self.q_angle * dt, 0.0, 0.0],
            [0.0, self.q_omega * dt, 0.0],
            [0.0, 0.0, self.q_bias * dt],
        ]
        self.P = _mat_add(_mat_mul(_mat_mul(F, self.P), _mat_T(F)), Q)
        # Symmetrize floating rounding
        for i in range(3):
            for j in range(i + 1, 3):
                avg = 0.5 * (self.P[i][j] + self.P[j][i])
                self.P[i][j] = avg
                self.P[j][i] = avg
        return list(self.x), [list(r) for r in self.P]

    def _scalar_update_joseph(self, H: List[float], innovation: float, R_var: float) -> Tuple[bool, float]:
        HP = [sum(H[j] * self.P[j][c] for j in range(3)) for c in range(3)]
        S = sum(HP[j] * H[j] for j in range(3)) + R_var
        if S <= 1e-12:
            return False, float("inf")
        m_dist = abs(innovation) / math.sqrt(S)
        if m_dist > self.mahalanobis_gate:
            return False, m_dist
        K = [sum(self.P[r][j] * H[j] for j in range(3)) / S for r in range(3)]
        self.x = [self.x[i] + K[i] * innovation for i in range(3)]

        # Joseph form: P = (I - K H) P (I - K H)^T + K R K^T
        I_KH = [[(1.0 if i == j else 0.0) - K[i] * H[j] for j in range(3)] for i in range(3)]
        P_new = _mat_mul(_mat_mul(I_KH, self.P), _mat_T(I_KH))
        for i in range(3):
            for j in range(3):
                P_new[i][j] += K[i] * R_var * K[j]
        for i in range(3):
            for j in range(i + 1, 3):
                avg = 0.5 * (P_new[i][j] + P_new[j][i])
                P_new[i][j] = avg
                P_new[j][i] = avg
        self.P = P_new
        return True, m_dist

    def update_angle(self, angle_meas_rad: float, r_var: float | None = None) -> Tuple[bool, float]:
        """Fuse linear joint encoder angle measurement."""
        return self._scalar_update_joseph(
            [1.0, 0.0, 0.0],
            angle_meas_rad - self.x[0],
            self.r_angle_meas if r_var is None else r_var,
        )

    def update_accel_tilt(self, ax_m_s2: float, az_m_s2: float) -> Tuple[bool, float]:
        """Fuse nonlinear accelerometer tilt atan2(ax, az) when gravity-dominated."""
        meas_tilt = math.atan2(ax_m_s2, az_m_s2)
        return self._scalar_update_joseph(
            [1.0, 0.0, 0.0],
            meas_tilt - self.x[0],
            self.r_accel_tilt,
        )

    def is_covariance_valid(self) -> bool:
        sym = all(abs(self.P[i][j] - self.P[j][i]) < 1e-10 for i in range(3) for j in range(3))
        return sym and _is_spd(self.P)


def analyze_state_space_and_lqr(
    A: Mat,
    B: Mat,
    Q: Mat,
    R: Mat,
    max_iters: int = 500,
    tol: float = 1e-9,
) -> Dict[str, Any]:
    """Check discrete controllability, solve DARE LQR, and verify closed-loop stability."""
    n = len(A)
    m = len(B[0])
    # 1. Controllability matrix C = [B, AB, ..., A^(n-1)B]
    ctrl_cols: List[List[float]] = []
    Apow = _eye(n)
    for _ in range(n):
        AB = _mat_mul(Apow, B)
        for j in range(m):
            ctrl_cols.append([AB[i][j] for i in range(n)])
        Apow = _mat_mul(Apow, A)
    C_mat = _mat_T(ctrl_cols)
    ctrl_rank = _matrix_rank(C_mat)
    is_controllable = ctrl_rank == n

    # 2. Value-iteration DARE solver
    P = [list(row) for row in Q]
    At = _mat_T(A)
    Bt = _mat_T(B)
    K = _zeros(m, n)
    for _ in range(max_iters):
        BtP = _mat_mul(Bt, P)
        S = _mat_add(R, _mat_mul(BtP, B))
        S_inv = _mat_inv(S)
        K_new = _mat_mul(_mat_mul(S_inv, BtP), A)
        PA = _mat_mul(P, A)
        P_new = _mat_add(Q, _mat_mul(At, _mat_sub(PA, _mat_mul(_mat_mul(P, B), K_new))))
        # Symmetrize
        for i in range(n):
            for j in range(i + 1, n):
                avg = 0.5 * (P_new[i][j] + P_new[j][i])
                P_new[i][j] = avg
                P_new[j][i] = avg
        diff = max(abs(P_new[i][j] - P[i][j]) for i in range(n) for j in range(n))
        P = P_new
        K = K_new
        if diff < tol:
            break

    A_cl = _mat_sub(A, _mat_mul(B, K))
    rho = _spectral_radius_estimate(A_cl)
    # Discrete Riccati / Lyapunov residual: A_cl^T P A_cl - P + Q + K^T R K == 0
    lhs = _mat_add(
        _mat_sub(_mat_mul(_mat_mul(_mat_T(A_cl), P), A_cl), P),
        _mat_add(Q, _mat_mul(_mat_mul(_mat_T(K), R), K)),
    )
    residual = max(abs(lhs[i][j]) for i in range(n) for j in range(n))
    return {
        "n_states": n,
        "m_inputs": m,
        "controllability_rank": ctrl_rank,
        "is_controllable": is_controllable,
        "K": K,
        "P": P,
        "A_cl": A_cl,
        "spectral_radius": rho,
        "is_stable": rho < 1.0,
        "riccati_residual": residual,
    }


def _run_demo() -> Dict[str, Any]:
    dt = 0.01
    ekf = JointAndTrunkEKF()
    true_bias = 0.05
    theta = 0.0
    for k in range(300):
        omega = 0.6 * math.cos(2.0 * math.pi * 0.5 * k * dt)
        theta += omega * dt
        ekf.predict(omega + true_bias, dt)
        ekf.update_angle(theta)
    A = [[1.0, dt], [0.0, 1.0]]
    B = [[0.5 * dt * dt], [dt]]
    lqr = analyze_state_space_and_lqr(A, B, [[10.0, 0.0], [0.0, 1.0]], [[0.1]])
    return {
        "ekf_bias_true": true_bias,
        "ekf_bias_est": round(ekf.x[2], 5),
        "ekf_cov_spd": ekf.is_covariance_valid(),
        "lqr_controllable": lqr["is_controllable"],
        "lqr_spectral_radius": round(lqr["spectral_radius"], 5),
        "lqr_riccati_residual": lqr["riccati_residual"],
        "lqr_K": [[round(v, 4) for v in row] for row in lqr["K"]],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Joseph-form EKF & discrete DARE LQR tool")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
