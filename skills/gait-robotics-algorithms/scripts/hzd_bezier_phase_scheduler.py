#!/usr/bin/env python3
"""HZD Bézier polynomial virtual constraints and C1 phase-scheduled impedance.

Zero-dependency (Python 3 stdlib only). References:
  - Westervelt, Grizzle & Koditschek (2003), IEEE TAC, DOI: 10.1109/TAC.2002.806653
  - Harib et al. (2018), IEEE CSM, DOI/arXiv: 10.48550/arXiv.1802.08322
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


def _comb(n: int, k: int) -> int:
    return math.comb(n, k)


def _smoothstep(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return 3.0 * x * x - 2.0 * x * x * x


@dataclass
class BezierVirtualConstraint:
    """M-th order Bézier polynomial h_d(s) with exact analytical 1st and 2nd derivatives."""

    coeffs: Sequence[float]

    def __post_init__(self) -> None:
        if len(self.coeffs) < 3:
            raise ValueError("Bezier constraint requires at least 3 coefficients (degree >= 2)")
        self.degree = len(self.coeffs) - 1

    def eval(self, s: float) -> float:
        t = max(0.0, min(1.0, s))
        m = self.degree
        return sum(
            self.coeffs[k] * _comb(m, k) * (t**k) * ((1.0 - t) ** (m - k))
            for k in range(m + 1)
        )

    def eval_d1(self, s: float) -> float:
        t = max(0.0, min(1.0, s))
        m = self.degree
        return m * sum(
            (self.coeffs[k + 1] - self.coeffs[k]) * _comb(m - 1, k) * (t**k) * ((1.0 - t) ** (m - 1 - k))
            for k in range(m)
        )

    def eval_d2(self, s: float) -> float:
        t = max(0.0, min(1.0, s))
        m = self.degree
        return m * (m - 1) * sum(
            (self.coeffs[k + 2] - 2.0 * self.coeffs[k + 1] + self.coeffs[k])
            * _comb(m - 2, k)
            * (t**k)
            * ((1.0 - t) ** (m - 2 - k))
            for k in range(m - 1)
        )


def phase_schedule_gains(
    phase_0_1: float,
    kp_stance: float = 55.0,
    kp_swing: float = 18.0,
    kd_stance: float = 4.5,
    kd_swing: float = 1.8,
    pushoff_ff_nm: float = 14.0,
) -> Tuple[float, float, float]:
    """Return C1-continuous (kp, kd, tau_ff_nm) across gait cycle phase s in [0, 1)."""
    s = phase_0_1 % 1.0
    # Smoothly blend stance (0..0.60) -> swing (0.60..0.95) -> stance
    if s < 0.50:
        w_stance = 1.0
    elif s < 0.65:
        w_stance = 1.0 - _smoothstep((s - 0.50) / 0.15)
    elif s < 0.88:
        w_stance = 0.0
    else:
        w_stance = _smoothstep((s - 0.88) / 0.12)

    kp = kp_swing + (kp_stance - kp_swing) * w_stance
    kd = kd_swing + (kd_stance - kd_swing) * w_stance

    # Smooth raised-cosine push-off feedforward pulse centered at s = 0.56 (width 0.16)
    center = 0.56
    half_w = 0.08
    if abs(s - center) < half_w:
        tau_ff = pushoff_ff_nm * 0.5 * (1.0 + math.cos(math.pi * (s - center) / half_w))
    else:
        tau_ff = 0.0
    return kp, kd, tau_ff


def _run_demo() -> Dict:
    hip_bez = BezierVirtualConstraint([0.42, 0.35, -0.18, -0.05, 0.48, 0.42])
    samples: List[Tuple[float, float, float]] = [phase_schedule_gains(i / 100.0) for i in range(101)]
    max_kp_step = max(abs(samples[i + 1][0] - samples[i][0]) for i in range(100))
    max_ff_step = max(abs(samples[i + 1][2] - samples[i][2]) for i in range(100))
    return {
        "bezier_h0_rad": round(hip_bez.eval(0.0), 4),
        "bezier_h_mid_rad": round(hip_bez.eval(0.5), 4),
        "bezier_h1_rad": round(hip_bez.eval(1.0), 4),
        "bezier_d1_mid_rad": round(hip_bez.eval_d1(0.5), 4),
        "bezier_d2_mid_rad": round(hip_bez.eval_d2(0.5), 4),
        "max_kp_step_per_1pct": round(max_kp_step, 3),
        "max_ff_step_nm_per_1pct": round(max_ff_step, 3),
        "peak_ff_nm": round(max(x[2] for x in samples), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="HZD Bézier & C1 phase scheduler demo")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
