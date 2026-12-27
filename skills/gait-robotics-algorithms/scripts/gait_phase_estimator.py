#!/usr/bin/env python3
"""Continuous gait phase estimation and pathological gait event detection.

Zero-dependency (Python 3 stdlib only) reference implementation covering:
  - AdaptiveFrequencyOscillator (Ronsse et al., 2011; DOI: 10.1109/TBME.2010.2089629)
  - PhaseVariableEstimator (Villarreal & Gregg, 2016/2017) with contralateral fusion
  - detect_gait_events (Zeni kinematic HS/TO local extrema)
  - compute_fog_freeze_index (spectral Freeze Index: E[3-8 Hz] / E[0.5-3 Hz])
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from typing import List, Tuple

TWO_PI = 2.0 * math.pi


def wrap_phase_0_1(phase: float) -> float:
    """Wrap an arbitrary phase value into [0, 1)."""
    return phase % 1.0


def circular_blend(phi_a: float, phi_b: float, weight_b: float) -> float:
    """Circular mean blend between two phases normalized to [0, 1)."""
    w_b = max(0.0, min(1.0, weight_b))
    w_a = 1.0 - w_b
    ang_a = TWO_PI * phi_a
    ang_b = TWO_PI * phi_b
    sin_sum = w_a * math.sin(ang_a) + w_b * math.sin(ang_b)
    cos_sum = w_a * math.cos(ang_a) + w_b * math.cos(ang_b)
    if abs(sin_sum) < 1e-12 and abs(cos_sum) < 1e-12:
        return wrap_phase_0_1(phi_a)
    return wrap_phase_0_1(math.atan2(sin_sum, cos_sum) / TWO_PI)


@dataclass
class AdaptiveFrequencyOscillator:
    """Adaptive Frequency Oscillator (Ronsse et al., 2011) for periodic gait signals.

    Uses fundamental cosine term (alpha_1 >= min_fundamental_amp, beta_1 = 0)
    as the phase-locking anchor so phi=0 aligns consistently with signal maxima.
    """

    num_harmonics: int = 3
    nu_phi: float = 12.0
    nu_omega: float = 8.0
    eta: float = 2.5
    omega_init: float = TWO_PI * 0.85
    omega_min: float = TWO_PI * 0.3
    omega_max: float = TWO_PI * 2.5
    min_fundamental_amp: float = 0.05

    phi: float = 0.0
    omega: float = field(init=False)
    alpha0: float = 0.0
    alpha: List[float] = field(init=False)
    beta: List[float] = field(init=False)

    def __post_init__(self) -> None:
        self.omega = self.omega_init
        self.alpha = [0.25] + [0.0] * max(0, self.num_harmonics - 1)
        self.beta = [0.0] * self.num_harmonics

    def predict(self) -> float:
        """Reconstruct current signal estimate y_hat from Fourier harmonics."""
        y_hat = self.alpha0
        for idx in range(self.num_harmonics):
            k = idx + 1
            angle = k * self.phi
            y_hat += self.alpha[idx] * math.cos(angle)
            if idx > 0:
                y_hat += self.beta[idx] * math.sin(angle)
        return y_hat

    def step(self, y: float, dt: float) -> Tuple[float, float, float, float]:
        """Advance oscillator by dt seconds using sample y.

        Returns (phase_0_1, omega_rad_s, y_hat, error).
        """
        if dt <= 0.0:
            raise ValueError("dt must be positive")

        y_hat = self.predict()
        error = y - y_hat

        # Normalize phase/frequency coupling by fundamental amplitude for scale invariance
        norm_denom = max(self.alpha[0], self.min_fundamental_amp)
        coupling = -(error / norm_denom) * math.sin(self.phi)

        d_phi = self.omega + self.nu_phi * coupling
        d_omega = self.nu_omega * coupling

        # Harmonic coefficient updates (beta[0] fixed at 0 to lock phase uniquely)
        self.alpha0 += self.eta * error * dt
        for idx in range(self.num_harmonics):
            k = idx + 1
            angle = k * self.phi
            self.alpha[idx] += self.eta * error * math.cos(angle) * dt
            if idx == 0:
                self.alpha[0] = max(self.min_fundamental_amp, self.alpha[0])
                self.beta[0] = 0.0
            else:
                self.beta[idx] += self.eta * error * math.sin(angle) * dt

        self.omega = max(self.omega_min, min(self.omega_max, self.omega + d_omega * dt))
        self.phi = (self.phi + d_phi * dt) % TWO_PI

        return self.phi / TWO_PI, self.omega, y_hat, error


@dataclass
class PhaseVariableEstimator:
    """Holonomic thigh-angle phase portrait estimator (Villarreal & Gregg, 2016/2017)."""

    q_offset: float = 0.0
    q_dot_offset: float = 0.0
    omega_scale: float = TWO_PI * 1.0

    def compute(
        self,
        q_rad: float,
        q_dot_rad_s: float,
        contra_phase: float | None = None,
        contra_weight: float = 0.0,
    ) -> float:
        """Compute continuous gait phase in [0, 1).

        If contra_phase is provided (e.g., healthier limb in stroke hemiparesis),
        blends ipsi phase with (contra_phase + 0.5) mod 1 using circular interpolation.
        """
        x = q_rad - self.q_offset
        y = -(q_dot_rad_s - self.q_dot_offset) / max(self.omega_scale, 1e-6)
        phi_ipsi = wrap_phase_0_1(math.atan2(y, x) / TWO_PI)

        if contra_phase is not None and contra_weight > 0.0:
            shifted_contra = wrap_phase_0_1(contra_phase + 0.5)
            return circular_blend(phi_ipsi, shifted_contra, contra_weight)
        return phi_ipsi


def detect_gait_events(
    ankle_rel_x: List[float],
    dt: float,
    min_interval_s: float = 0.25,
) -> Tuple[List[int], List[int]]:
    """Detect Heel-Strike (HS) and Toe-Off (TO) indices using Zeni kinematic extrema.

    HS corresponds to local maxima and TO to local minima of anterior-posterior
    ankle displacement relative to pelvis (x_ankle - x_pelvis).
    """
    n = len(ankle_rel_x)
    if n < 3 or dt <= 0.0:
        return [], []

    min_samples = max(1, int(round(min_interval_s / dt)))
    hs_indices: List[int] = []
    to_indices: List[int] = []

    for i in range(1, n - 1):
        prev_v, curr_v, next_v = ankle_rel_x[i - 1], ankle_rel_x[i], ankle_rel_x[i + 1]
        if curr_v >= prev_v and curr_v > next_v:
            if not hs_indices or (i - hs_indices[-1]) >= min_samples:
                hs_indices.append(i)
        elif curr_v <= prev_v and curr_v < next_v:
            if not to_indices or (i - to_indices[-1]) >= min_samples:
                to_indices.append(i)

    return hs_indices, to_indices


def compute_fog_freeze_index(accel_signal: List[float], fs_hz: float) -> float:
    """Compute Parkinson's Freezing-of-Gait Freeze Index (E[3-8 Hz] / E[0.5-3 Hz]).

    Uses a Hann-windowed zero-mean DFT implemented purely with Python stdlib.
    """
    n = len(accel_signal)
    if n < 8 or fs_hz <= 0.0:
        return 0.0

    mean_val = sum(accel_signal) / n
    windowed = [
        (accel_signal[i] - mean_val) * 0.5 * (1.0 - math.cos(TWO_PI * i / (n - 1)))
        for i in range(n)
    ]

    locomotion_energy = 0.0
    freeze_energy = 0.0

    max_k = n // 2
    for k in range(1, max_k + 1):
        freq = k * fs_hz / n
        if freq < 0.5 or freq > 8.0:
            continue
        re = 0.0
        im = 0.0
        omega_k = TWO_PI * k / n
        for i, sample in enumerate(windowed):
            ang = omega_k * i
            re += sample * math.cos(ang)
            im -= sample * math.sin(ang)
        power = re * re + im * im
        if freq < 3.0:
            locomotion_energy += power
        else:
            freeze_energy += power

    return freeze_energy / max(locomotion_energy, 1e-12)


def _run_demo() -> dict:
    dt = 0.01
    fs_hz = 1.0 / dt
    afo = AdaptiveFrequencyOscillator(omega_init=TWO_PI * 0.75)

    true_freq_hz = 1.0
    total_s = 12.0
    steps = int(total_s / dt)
    phase_errors: List[float] = []

    for step in range(steps):
        t = step * dt
        true_phase = (true_freq_hz * t) % 1.0
        y = 0.45 * math.cos(TWO_PI * true_phase) + 0.08 * math.cos(2.0 * TWO_PI * true_phase + 0.4)
        est_phase, est_omega, _, _ = afo.step(y, dt)
        if t >= 8.0:
            diff = abs(est_phase - true_phase)
            diff = min(diff, 1.0 - diff)
            phase_errors.append(diff)

    est_freq_hz = afo.omega / TWO_PI
    phase_rmse = math.sqrt(sum(e * e for e in phase_errors) / len(phase_errors))

    # Holonomic phase variable + contralateral fusion demo
    pv = PhaseVariableEstimator(omega_scale=TWO_PI * 1.0)
    phi_ipsi = pv.compute(0.35, 0.0)
    phi_fused = pv.compute(0.35, 0.0, contra_phase=0.52, contra_weight=0.5)

    # Zeni HS/TO demo on 4 s of synthetic ankle-relative-pelvis trajectory
    ankle_x = [0.35 * math.cos(TWO_PI * 1.0 * (i * dt)) for i in range(400)]
    hs_idx, to_idx = detect_gait_events(ankle_x, dt)

    # FOG Freeze Index demo (normal 1.2 Hz vs freezing tremor 5.0 Hz)
    win_n = int(3.0 * fs_hz)
    normal_acc = [1.5 * math.sin(TWO_PI * 1.2 * (i * dt)) for i in range(win_n)]
    freeze_acc = [
        0.3 * math.sin(TWO_PI * 1.0 * (i * dt)) + 1.8 * math.sin(TWO_PI * 5.0 * (i * dt))
        for i in range(win_n)
    ]
    fi_normal = compute_fog_freeze_index(normal_acc, fs_hz)
    fi_freeze = compute_fog_freeze_index(freeze_acc, fs_hz)

    return {
        "afo_true_freq_hz": true_freq_hz,
        "afo_est_freq_hz": round(est_freq_hz, 4),
        "afo_freq_error_pct": round(abs(est_freq_hz - true_freq_hz) / true_freq_hz * 100.0, 2),
        "afo_phase_rmse_cycle": round(phase_rmse, 4),
        "phase_var_ipsi": round(phi_ipsi, 4),
        "phase_var_fused": round(phi_fused, 4),
        "zeni_hs_count": len(hs_idx),
        "zeni_to_count": len(to_idx),
        "fog_index_normal": round(fi_normal, 4),
        "fog_index_freeze": round(fi_freeze, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Gait phase estimator demo")
    parser.add_argument("--demo", action="store_true", help="Run synthetic gait phase demo and print JSON")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
