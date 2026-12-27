#!/usr/bin/env python3
"""Complete-paralysis dynamic balance and ZMP-constrained Linear MPC.

Zero-dependency (Python 3 stdlib only) reference implementation covering:
  - 3D-LIPM natural frequency, ZMP, and Instantaneous Capture Point (Pratt et al., 2006)
  - Discrete jerk-input Linear MPC (Kajita et al., 2003; Wieber, 2006)
  - Exact box-constrained QP solved via ADMM with pure-stdlib Cholesky factorization
  - Quintic spline swing-foot trajectory generation
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple


def _mat_vec(mat: Sequence[Sequence[float]], vec: Sequence[float]) -> List[float]:
    return [sum(row[j] * vec[j] for j in range(len(vec))) for row in mat]


def _cholesky(mat: Sequence[Sequence[float]]) -> List[List[float]]:
    n = len(mat)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                val = mat[i][i] - s
                if val <= 0.0:
                    raise ValueError("Matrix is not positive definite")
                L[i][j] = math.sqrt(val)
            else:
                L[i][j] = (mat[i][j] - s) / L[j][j]
    return L


def _chol_solve(L: Sequence[Sequence[float]], rhs: Sequence[float]) -> List[float]:
    n = len(rhs)
    y = [0.0] * n
    for i in range(n):
        y[i] = (rhs[i] - sum(L[i][k] * y[k] for k in range(i))) / L[i][i]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - sum(L[k][i] * x[k] for k in range(i + 1, n))) / L[i][i]
    return x


def quintic_swing_trajectory(
    tau: float,
    x_start: float,
    x_end: float,
    clearance_m: float,
) -> Tuple[float, float]:
    """Generate (x, z) swing-foot coordinates using a C2 quintic spline for tau in [0, 1]."""
    t = max(0.0, min(1.0, tau))
    s = 10.0 * t**3 - 15.0 * t**4 + 6.0 * t**5
    x = x_start + (x_end - x_start) * s
    z = clearance_m * 16.0 * (t**2) * ((1.0 - t) ** 2)
    return x, z


def zmp_bounds_from_foot(
    foot_len_m: float = 0.255,
    foot_width_m: float = 0.095,
    pelvis_width_m: float = 0.24,
    safety_margin_m: float = 0.02,
) -> dict:
    """Compute safe sagittal/coronal ZMP support half-bounds from patient foot & pelvis geometry."""
    sag_half = max(0.03, 0.5 * foot_len_m - safety_margin_m)
    cor_single_half = max(0.015, 0.5 * foot_width_m - 0.5 * safety_margin_m)
    cor_double_half = max(0.05, 0.5 * pelvis_width_m + 0.5 * foot_width_m - safety_margin_m)
    return {
        "sagittal_half_m": round(sag_half, 4),
        "coronal_single_half_m": round(cor_single_half, 4),
        "coronal_double_half_m": round(cor_double_half, 4),
        "foot_len_m": foot_len_m,
        "foot_width_m": foot_width_m,
        "pelvis_width_m": pelvis_width_m,
        "safety_margin_m": safety_margin_m,
    }


def compute_vhip_omega(z_c: float, z_ddot: float = 0.0, gravity: float = 9.81) -> float:
    """Effective natural frequency for Variable-Height Inverted Pendulum (VHIP)."""
    if z_c <= 0.05:
        raise ValueError("z_c must be > 0.05 m")
    g_eff = max(0.5, gravity + z_ddot)
    return math.sqrt(g_eff / z_c)


def compute_vhip_dcm(
    x: float,
    x_dot: float,
    z_c: float,
    z_ddot: float = 0.0,
    gravity: float = 9.81,
) -> float:
    """Divergent Component of Motion (DCM/ICP) under vertical CoM acceleration z_ddot."""
    return x + x_dot / compute_vhip_omega(z_c, z_ddot=z_ddot, gravity=gravity)


def compute_generalized_zmp(
    x: float,
    x_ddot: float,
    z_c: float,
    z_ddot: float = 0.0,
    l_dot_y: float = 0.0,
    total_mass_kg: float = 85.0,
    gravity: float = 9.81,
) -> float:
    """Generalized VHIP + Flywheel-LIPM ZMP accounting for z_ddot and centroidal angular momentum rate.

    ZMP_x = x - (z_c / (g + z_ddot)) * x_ddot - L_dot_y / (m * (g + z_ddot))
    """
    if z_c <= 0.05 or total_mass_kg <= 1.0:
        raise ValueError("z_c must be > 0.05 m and total_mass_kg > 1.0 kg")
    g_eff = max(0.5, gravity + z_ddot)
    return x - (z_c / g_eff) * x_ddot - l_dot_y / (total_mass_kg * g_eff)


@dataclass
class LIPMBalanceController:
    """Discrete 3D-LIPM controller with ICP recovery and ZMP-constrained Linear MPC."""

    com_height_m: float = 0.9
    gravity: float = 9.81
    dt: float = 0.04
    horizon: int = 30
    jerk_weight: float = 1e-6
    icp_terminal_weight: float = 5.0
    admm_rho: float = 1.0
    admm_iters: int = 60

    def __post_init__(self) -> None:
        self.omega_n = math.sqrt(self.gravity / self.com_height_m)
        dt = self.dt
        # Discrete triple-integrator state [x, x_dot, x_ddot]
        self.A = [
            [1.0, dt, 0.5 * dt * dt],
            [0.0, 1.0, dt],
            [0.0, 0.0, 1.0],
        ]
        self.B = [(dt**3) / 6.0, 0.5 * dt * dt, dt]
        self.C = [1.0, 0.0, -self.com_height_m / self.gravity]
        self._build_prediction_matrices()

    def _mat_mul_3x3(
        self, m1: Sequence[Sequence[float]], m2: Sequence[Sequence[float]]
    ) -> List[List[float]]:
        return [
            [sum(m1[i][k] * m2[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)
        ]

    def _build_prediction_matrices(self) -> None:
        N = self.horizon
        # Powers A^k for k=0..N
        A_pow: List[List[List[float]]] = [[[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]]
        for _ in range(N):
            A_pow.append(self._mat_mul_3x3(A_pow[-1], self.A))

        self.P_x: List[List[float]] = []
        self.P_u: List[List[float]] = [[0.0] * N for _ in range(N)]

        for i in range(N):
            # Output row for step k = i + 1
            Ak = A_pow[i + 1]
            row_x = [sum(self.C[r] * Ak[r][c] for r in range(3)) for c in range(3)]
            self.P_x.append(row_x)
            for j in range(i + 1):
                Ap = A_pow[i - j]
                ApB = _mat_vec(Ap, self.B)
                self.P_u[i][j] = sum(self.C[r] * ApB[r] for r in range(3))

        # Terminal Capture Point row: xi_N = x_N + x_dot_N / omega_n
        c_icp = [1.0, 1.0 / self.omega_n, 0.0]
        A_N = A_pow[N]
        self.icp_x: List[float] = [sum(c_icp[r] * A_N[r][c] for r in range(3)) for c in range(3)]
        self.icp_u: List[float] = []
        for j in range(N):
            Ap = A_pow[N - 1 - j]
            ApB = _mat_vec(Ap, self.B)
            self.icp_u.append(sum(c_icp[r] * ApB[r] for r in range(3)))

        # Constant Hessian factor for ADMM U-update:
        # H = (1 + rho) * P_u^T P_u + w_icp * icp_u^T icp_u + jerk_weight * I
        scale = 1.0 + self.admm_rho
        w_icp = self.icp_terminal_weight
        H = [[0.0] * N for _ in range(N)]
        for i in range(N):
            for j in range(i + 1):
                dot = sum(self.P_u[k][i] * self.P_u[k][j] for k in range(N))
                val = (
                    scale * dot
                    + w_icp * self.icp_u[i] * self.icp_u[j]
                    + (self.jerk_weight if i == j else 0.0)
                )
                H[i][j] = val
                H[j][i] = val
        self._chol_H = _cholesky(H)

    def compute_icp(self, x: float, x_dot: float) -> float:
        """Compute Instantaneous Capture Point (DCM): xi = x + x_dot / omega_n."""
        return x + x_dot / self.omega_n

    def compute_zmp(self, x: float, x_ddot: float) -> float:
        """Compute Zero Moment Point: p = x - (z_c / g) * x_ddot."""
        return x - (self.com_height_m / self.gravity) * x_ddot

    def compute_capture_step(
        self,
        x: float,
        x_dot: float,
        current_zmp: float,
        remaining_time_s: float,
        desired_offset_m: float = 0.0,
    ) -> float:
        """Compute next foot placement to capture CoM after remaining_time_s."""
        xi = self.compute_icp(x, x_dot)
        xi_end = current_zmp + (xi - current_zmp) * math.exp(self.omega_n * remaining_time_s)
        return xi_end - desired_offset_m

    def solve_mpc(
        self,
        state: Sequence[float],
        zmp_ref: Sequence[float],
        zmp_min: Sequence[float],
        zmp_max: Sequence[float],
    ) -> Tuple[float, List[float]]:
        """Solve ZMP-constrained Linear MPC with terminal ICP stability via ADMM.

        Returns (optimal_first_jerk, predicted_zmp_horizon).
        """
        N = self.horizon
        if len(zmp_ref) != N or len(zmp_min) != N or len(zmp_max) != N:
            raise ValueError(f"Expected horizon arrays of length {N}")

        px_free = _mat_vec(self.P_x, state)
        icp_free = sum(self.icp_x[c] * state[c] for c in range(3))
        icp_err_free = zmp_ref[-1] - icp_free
        rho = self.admm_rho
        w_icp = self.icp_terminal_weight

        # Consensus variable z represents constrained ZMP trajectory P
        z = [max(zmp_min[i], min(zmp_max[i], zmp_ref[i])) for i in range(N)]
        d = [0.0] * N
        u = [0.0] * N

        for _ in range(self.admm_iters):
            target = [
                (zmp_ref[i] - px_free[i]) + rho * (z[i] - d[i] - px_free[i])
                for i in range(N)
            ]
            # rhs = P_u^T @ target + w_icp * icp_u * (zmp_ref[-1] - icp_free)
            rhs = [
                sum(self.P_u[k][j] * target[k] for k in range(N))
                + w_icp * self.icp_u[j] * icp_err_free
                for j in range(N)
            ]
            u = _chol_solve(self._chol_H, rhs)

            pu_u = _mat_vec(self.P_u, u)
            p_pred = [px_free[i] + pu_u[i] for i in range(N)]

            for i in range(N):
                v = p_pred[i] + d[i]
                z[i] = max(zmp_min[i], min(zmp_max[i], v))
                d[i] += p_pred[i] - z[i]

        pu_u = _mat_vec(self.P_u, u)
        p_final = [px_free[i] + pu_u[i] for i in range(N)]
        return u[0], p_final

    def propagate(self, state: Sequence[float], jerk: float) -> List[float]:
        """Propagate [x, x_dot, x_ddot] by one dt step with constant jerk."""
        ax = _mat_vec(self.A, state)
        return [ax[i] + self.B[i] * jerk for i in range(3)]


def _run_demo(
    foot_len_m: float | None = None,
    foot_width_m: float | None = None,
    pelvis_width_m: float | None = None,
    com_height_m: float = 0.9,
) -> dict:
    ctrl = LIPMBalanceController(com_height_m=com_height_m, dt=0.04, horizon=30, jerk_weight=1e-6)

    # 4-step reference footstep sequence (sagittal x in meters)
    step_duration_s = 0.8
    step_length_m = 0.25
    use_anthro = any(v is not None for v in (foot_len_m, foot_width_m, pelvis_width_m))
    bounds = zmp_bounds_from_foot(
        foot_len_m=foot_len_m if foot_len_m is not None else 0.255,
        foot_width_m=foot_width_m if foot_width_m is not None else 0.095,
        pelvis_width_m=pelvis_width_m if pelvis_width_m is not None else 0.24,
    )
    foot_half_len_m = bounds["sagittal_half_m"] if use_anthro else 0.08
    total_s = 4.4  # extra settling time after final step
    total_steps = int(round(total_s / ctrl.dt))

    def foot_center_at(t: float) -> float:
        idx = int(max(0.0, t) // step_duration_s)
        return min(idx, 3) * step_length_m

    state = [0.0, 0.0, 0.0]
    violations = 0
    max_zmp_err = 0.0

    for k in range(total_steps):
        t = k * ctrl.dt
        # Inject a mild forward push perturbation mid-walk (t = 1.2 s)
        if k == int(round(1.2 / ctrl.dt)):
            state[1] += 0.05  # +0.05 m/s push impulse

        zmp_ref = [foot_center_at(t + (i + 1) * ctrl.dt) for i in range(ctrl.horizon)]
        zmp_min = [p - foot_half_len_m for p in zmp_ref]
        zmp_max = [p + foot_half_len_m for p in zmp_ref]

        u0, _ = ctrl.solve_mpc(state, zmp_ref, zmp_min, zmp_max)
        state = ctrl.propagate(state, u0)

        p_actual = ctrl.compute_zmp(state[0], state[2])
        err = abs(p_actual - zmp_ref[0])
        max_zmp_err = max(max_zmp_err, err)
        if p_actual < zmp_min[0] - 1e-2 or p_actual > zmp_max[0] + 1e-2:
            violations += 1

    # Push-recovery capture point calculation
    icp = ctrl.compute_icp(x=0.25, x_dot=0.35)
    capture_step = ctrl.compute_capture_step(x=0.25, x_dot=0.35, current_zmp=0.25, remaining_time_s=0.3)
    swing_mid = quintic_swing_trajectory(0.5, 0.0, 0.25, clearance_m=0.06)

    out = {
        "omega_n_rad_s": round(ctrl.omega_n, 4),
        "total_mpc_steps": total_steps,
        "zmp_bound_violations": violations,
        "max_zmp_tracking_err_m": round(max_zmp_err, 4),
        "final_com_x_m": round(state[0], 4),
        "final_com_vel_m_s": round(state[1], 4),
        "sample_icp_m": round(icp, 4),
        "sample_capture_step_m": round(capture_step, 4),
        "swing_mid_x_z_m": [round(swing_mid[0], 4), round(swing_mid[1], 4)],
    }
    if use_anthro:
        out["zmp_bounds_from_foot"] = bounds
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="LIPM / ICP / ZMP-MPC demo")
    parser.add_argument("--demo", action="store_true", help="Run 4-step walk + push demo and print JSON")
    parser.add_argument("--foot-len", type=float, default=None, help="Patient foot length in meters")
    parser.add_argument("--foot-width", type=float, default=None, help="Patient foot width in meters")
    parser.add_argument("--pelvis-width", type=float, default=None, help="Patient pelvis width in meters")
    parser.add_argument("--com-height", type=float, default=0.9, help="CoM height in meters")
    args = parser.parse_args()
    if args.demo:
        print(
            json.dumps(
                _run_demo(
                    foot_len_m=args.foot_len,
                    foot_width_m=args.foot_width,
                    pelvis_width_m=args.pelvis_width,
                    com_height_m=args.com_height,
                ),
                indent=2,
            )
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
