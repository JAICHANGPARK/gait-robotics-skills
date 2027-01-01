#!/usr/bin/env python3
"""Velocity-form Disturbance Observer (DOB) and 3rd-order Linear ESO (ADRC).

Zero-dependency (Python 3 stdlib only). References:
  - Ohnishi et al. (1996), IEEE/ASME TMECH, DOI: 10.1109/3516.491410
  - Kong, Bae & Tomizuka (2009), IEEE/ASME TMECH, DOI: 10.1109/TMECH.2008.2004561
  - Han (2009), IEEE TIE, DOI: 10.1109/TIE.2008.2011621
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict


@dataclass
class DisturbanceObserver1DOF:
    """Noise-resistant velocity-form 1st-order Q-filter DOB for J*qdd + b*qd = u + d."""

    j_nom: float = 0.15
    b_nom: float = 0.4
    cutoff_hz: float = 15.0
    z_state: float = 0.0

    def step(self, u_applied_nm: float, q_dot_rad_s: float, dt: float) -> float:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        w_q = 2.0 * math.pi * self.cutoff_hz
        dz = -w_q * self.z_state + w_q * (u_applied_nm + w_q * self.j_nom * q_dot_rad_s - self.b_nom * q_dot_rad_s)
        self.z_state += dz * dt
        d_hat = w_q * self.j_nom * q_dot_rad_s - self.z_state
        return d_hat

    def step_tustin(self, u_applied_nm: float, q_dot_rad_s: float, dt: float) -> float:
        """Exact bilinear (Tustin) discretization for improved high-bandwidth stability."""
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        w_q = 2.0 * math.pi * self.cutoff_hz
        inp = u_applied_nm + (w_q * self.j_nom - self.b_nom) * q_dot_rad_s
        alpha = 0.5 * w_q * dt
        self.z_state = ((1.0 - alpha) * self.z_state + 2.0 * alpha * inp) / (1.0 + alpha)
        return w_q * self.j_nom * q_dot_rad_s - self.z_state


@dataclass
class LinearESO1DOF:
    """3rd-order Linear Extended State Observer (Han, 2009) estimating [q, q_dot, d_accel]."""

    j_nom: float = 0.15
    observer_bw_rad_s: float = 80.0
    z1: float = 0.0
    z2: float = 0.0
    z3: float = 0.0

    def step(self, u_applied_nm: float, q_meas_rad: float, dt: float) -> tuple[float, float, float]:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        w = self.observer_bw_rad_s
        b1, b2, b3 = 3.0 * w, 3.0 * w * w, w * w * w
        b0 = 1.0 / max(self.j_nom, 1e-6)
        err = q_meas_rad - self.z1
        dz1 = self.z2 + b1 * err
        dz2 = self.z3 + b0 * u_applied_nm + b2 * err
        dz3 = b3 * err
        self.z1 += dz1 * dt
        self.z2 += dz2 * dt
        self.z3 += dz3 * dt
        return self.z1, self.z2, self.z3 * self.j_nom  # returns total disturbance torque estimate (Nm)

    def step_rk4(self, u_applied_nm: float, q_meas_rad: float, dt: float) -> tuple[float, float, float]:
        """Integrate 3rd-order Linear ESO using 4th-order Runge-Kutta (RK4)."""
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        w = self.observer_bw_rad_s
        b1, b2, b3 = 3.0 * w, 3.0 * w * w, w * w * w
        b0 = 1.0 / max(self.j_nom, 1e-6)

        def rhs(z1: float, z2: float, z3: float) -> tuple[float, float, float]:
            err = q_meas_rad - z1
            return z2 + b1 * err, z3 + b0 * u_applied_nm + b2 * err, b3 * err

        k1 = rhs(self.z1, self.z2, self.z3)
        k2 = rhs(self.z1 + 0.5 * dt * k1[0], self.z2 + 0.5 * dt * k1[1], self.z3 + 0.5 * dt * k1[2])
        k3 = rhs(self.z1 + 0.5 * dt * k2[0], self.z2 + 0.5 * dt * k2[1], self.z3 + 0.5 * dt * k2[2])
        k4 = rhs(self.z1 + dt * k3[0], self.z2 + dt * k3[1], self.z3 + dt * k3[2])
        self.z1 += (dt / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0])
        self.z2 += (dt / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1])
        self.z3 += (dt / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2])
        return self.z1, self.z2, self.z3 * self.j_nom


def _run_demo() -> Dict:
    dt = 0.001
    steps = 1200  # 1.2 s
    j_true, b_true = 0.16, 0.45  # slight mismatch vs nominal (0.15, 0.40)
    dob = DisturbanceObserver1DOF(j_nom=0.15, b_nom=0.40, cutoff_hz=15.0)
    eso = LinearESO1DOF(j_nom=0.15, observer_bw_rad_s=60.0)

    q, qd = 0.0, 0.0
    d_true = 8.0
    d_dob = 0.0
    d_eso_total = 0.0

    for k in range(steps):
        t = k * dt
        u = 2.0 * math.sin(2.0 * math.pi * 1.0 * t)
        dist_ext = d_true if t >= 0.2 else 0.0
        qdd = (u + dist_ext - b_true * qd) / j_true
        qd += qdd * dt
        q += qd * dt

        d_dob = dob.step(u, qd, dt)
        _, _, d_eso_total = eso.step(u, q, dt)

    # Note: ESO estimates lumped disturbance (dist_ext - b_true*qd), so compare against true lumped
    true_lumped_eso = d_true - b_true * qd - (j_true - 0.15) * ((u + d_true - b_true * qd) / j_true)
    true_lumped_dob = d_true - (b_true - 0.40) * qd - (j_true - 0.15) * ((u + d_true - b_true * qd) / j_true)

    dob_err_pct = abs(d_dob - true_lumped_dob) / d_true * 100.0
    eso_err_pct = abs(d_eso_total - true_lumped_eso) / d_true * 100.0

    return {
        "injected_human_torque_nm": d_true,
        "dob_est_nm": round(d_dob, 3),
        "dob_true_lumped_nm": round(true_lumped_dob, 3),
        "dob_error_pct": round(dob_err_pct, 2),
        "eso_est_lumped_nm": round(d_eso_total, 3),
        "eso_true_lumped_nm": round(true_lumped_eso, 3),
        "eso_error_pct": round(eso_err_pct, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="DOB and Linear ESO observer demo")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
