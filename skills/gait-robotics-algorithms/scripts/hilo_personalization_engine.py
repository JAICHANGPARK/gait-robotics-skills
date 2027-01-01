#!/usr/bin/env python3
"""Safe-Bounded HiLO (GP-BO / CMA-ES), Locked-Weight RMA & Multi-Session Personalization Engine.

Pure Python 3 standard library only — zero external dependencies.

Supports healthy daily walkers AND all 6 clinical gait disorders:
  healthy_daily_walk, complete_sci, stroke_hemiparesis, foot_drop,
  cp_crouch, parkinsons_fog, geriatric_frailty.

Regulatory invariant: NEVER mutates neural network weights online during human wear.
Optimizes only 6 bounded physical assist-waveform parameters inside clinical safety
boxes with per-trial slew limits, immediate safety rollback, and SHA-256-locked RMA.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Sequence, Tuple

PARAM_NAMES: Tuple[str, ...] = (
    "onset_pct",       # Assist start phase (% gait cycle)
    "peak_pct",        # Assist peak phase (% gait cycle)
    "rise_pct",        # Smooth rise window (% gait cycle)
    "fall_pct",        # Smooth fall window (% gait cycle)
    "peak_torque_nm",  # Peak assistive torque (Nm)
    "asym_lr_ratio",   # Right/Left scale (>1 boosts right, <1 boosts left)
)


@dataclass(frozen=True)
class ProfileBounds:
    key: str
    description: str
    lo: Tuple[float, float, float, float, float, float]
    hi: Tuple[float, float, float, float, float, float]
    default_theta: Tuple[float, float, float, float, float, float]
    max_delta_per_trial: Tuple[float, float, float, float, float, float]
    min_assist_floor_pct: float
    max_rma_trim_nm: float
    fallback_policy: str


USER_CLINICAL_BOUNDS: Dict[str, ProfileBounds] = {
    "healthy_daily_walk": ProfileBounds(
        key="healthy_daily_walk",
        description="Lightweight <3 kg daily walking assist for healthy users",
        lo=(15.0, 32.0, 6.0, 6.0, 2.0, 0.85),
        hi=(48.0, 62.0, 22.0, 22.0, 14.0, 1.15),
        default_theta=(30.0, 48.0, 12.0, 12.0, 7.0, 1.00),
        max_delta_per_trial=(6.0, 6.0, 4.0, 4.0, 3.0, 0.08),
        min_assist_floor_pct=10.0,
        max_rma_trim_nm=2.0,
        fallback_policy="compliant_release",
    ),
    "complete_sci": ProfileBounds(
        key="complete_sci",
        description="Complete SCI (AIS A/B) non-collapse full-support profile",
        lo=(0.0, 18.0, 8.0, 8.0, 32.0, 0.90),
        hi=(28.0, 56.0, 24.0, 24.0, 68.0, 1.10),
        default_theta=(8.0, 36.0, 14.0, 14.0, 48.0, 1.00),
        max_delta_per_trial=(4.0, 5.0, 3.0, 3.0, 5.0, 0.05),
        min_assist_floor_pct=60.0,
        max_rma_trim_nm=3.5,
        fallback_policy="holding_brake_damped",
    ),
    "stroke_hemiparesis": ProfileBounds(
        key="stroke_hemiparesis",
        description="Post-stroke hemiparesis with unilateral L/R asymmetry tuning",
        lo=(5.0, 25.0, 7.0, 7.0, 8.0, 0.65),
        hi=(42.0, 62.0, 22.0, 22.0, 34.0, 1.45),
        default_theta=(20.0, 44.0, 12.0, 12.0, 18.0, 1.10),
        max_delta_per_trial=(5.0, 5.0, 4.0, 4.0, 4.0, 0.10),
        min_assist_floor_pct=20.0,
        max_rma_trim_nm=2.5,
        fallback_policy="compliant_release",
    ),
    "foot_drop": ProfileBounds(
        key="foot_drop",
        description="Peroneal/post-stroke foot-drop mid-swing DF clearance boost",
        lo=(52.0, 68.0, 5.0, 5.0, 2.0, 0.70),
        hi=(76.0, 90.0, 18.0, 18.0, 16.0, 1.40),
        default_theta=(64.0, 78.0, 10.0, 10.0, 8.0, 1.05),
        max_delta_per_trial=(4.0, 4.0, 3.0, 3.0, 2.5, 0.10),
        min_assist_floor_pct=10.0,
        max_rma_trim_nm=1.8,
        fallback_policy="zero_tension_release",
    ),
    "cp_crouch": ProfileBounds(
        key="cp_crouch",
        description="Cerebral palsy crouch gait stance knee-extension support",
        lo=(0.0, 16.0, 7.0, 7.0, 10.0, 0.80),
        hi=(30.0, 48.0, 20.0, 20.0, 36.0, 1.25),
        default_theta=(10.0, 28.0, 12.0, 12.0, 20.0, 1.00),
        max_delta_per_trial=(4.0, 5.0, 3.0, 3.0, 3.5, 0.08),
        min_assist_floor_pct=25.0,
        max_rma_trim_nm=2.2,
        fallback_policy="compliant_release",
    ),
    "parkinsons_fog": ProfileBounds(
        key="parkinsons_fog",
        description="Parkinson's FOG rhythmic hip-flexion cueing & initiation assist",
        lo=(45.0, 62.0, 6.0, 6.0, 4.0, 0.80),
        hi=(74.0, 86.0, 18.0, 18.0, 20.0, 1.20),
        default_theta=(58.0, 72.0, 10.0, 10.0, 11.0, 1.00),
        max_delta_per_trial=(4.0, 5.0, 3.0, 3.0, 3.0, 0.08),
        min_assist_floor_pct=15.0,
        max_rma_trim_nm=2.0,
        fallback_policy="compliant_release",
    ),
    "geriatric_frailty": ProfileBounds(
        key="geriatric_frailty",
        description="Gentle endurance & balance support for older adults",
        lo=(10.0, 28.0, 8.0, 8.0, 3.0, 0.85),
        hi=(44.0, 60.0, 24.0, 24.0, 16.0, 1.15),
        default_theta=(24.0, 44.0, 14.0, 14.0, 8.5, 1.00),
        max_delta_per_trial=(5.0, 5.0, 4.0, 4.0, 2.5, 0.07),
        min_assist_floor_pct=10.0,
        max_rma_trim_nm=1.8,
        fallback_policy="compliant_release",
    ),
}


def _clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def _theta_to_dict(vals: Sequence[float]) -> Dict[str, float]:
    return {name: round(float(v), 4) for name, v in zip(PARAM_NAMES, vals)}


def _dict_to_theta(d: Dict[str, float]) -> Tuple[float, ...]:
    return tuple(float(d[name]) for name in PARAM_NAMES)


def _cholesky(mat: List[List[float]]) -> List[List[float]]:
    n = len(mat)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                val = mat[i][i] - s
                if val <= 1e-12:
                    val = 1e-12
                L[i][j] = math.sqrt(val)
            else:
                L[i][j] = (mat[i][j] - s) / L[j][j]
    return L


def _chol_solve(L: List[List[float]], rhs: Sequence[float]) -> List[float]:
    n = len(rhs)
    y = [0.0] * n
    for i in range(n):
        y[i] = (rhs[i] - sum(L[i][k] * y[k] for k in range(i))) / L[i][i]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - sum(L[k][i] * x[k] for k in range(i + 1, n))) / L[i][i]
    return x


def _halton(index: int, base: int) -> float:
    f = 1.0
    r = 0.0
    i = index
    while i > 0:
        f /= base
        r += f * (i % base)
        i //= base
    return r


# ---------------------------------------------------------------------------
# 1. Smooth Parameterized Assist Waveform
# ---------------------------------------------------------------------------
def eval_assist_waveform_nm(phase_0_1: float, side: str, theta: Dict[str, float]) -> float:
    """Evaluate smooth asymmetric raised-cosine assistive torque curve (Nm)."""
    phi = (phase_0_1 % 1.0) * 100.0
    onset = float(theta["onset_pct"])
    peak = float(theta["peak_pct"])
    rise = max(2.0, float(theta["rise_pct"]))
    fall = max(2.0, float(theta["fall_pct"]))
    tau_pk = max(0.0, float(theta["peak_torque_nm"]))
    asym = _clamp(float(theta["asym_lr_ratio"]), 0.5, 1.6)

    # Shortest circular signed distance relative to peak
    delta = (phi - peak + 50.0) % 100.0 - 50.0
    if -rise <= delta <= 0.0:
        env = 0.5 * (1.0 + math.cos(math.pi * (-delta) / rise))
    elif 0.0 < delta <= fall:
        env = 0.5 * (1.0 + math.cos(math.pi * delta / fall))
    else:
        env = 0.0

    # Gentle gating respect for onset window when onset < peak
    if onset > peak and phi < onset and delta < -rise:
        env = 0.0

    scale = asym if side.lower().startswith("r") else (2.0 - asym)
    scale = _clamp(scale, 0.5, 1.5)
    return tau_pk * scale * env


# ---------------------------------------------------------------------------
# 2. 3-Minute Initial Baseline Calibration
# ---------------------------------------------------------------------------
def calibrate_user_baseline(
    user_id: str,
    profile_key: str,
    height_m: float = 1.72,
    mass_kg: float = 70.0,
    left_step_m: float = 0.46,
    right_step_m: float = 0.40,
    cadence_spm: float = 78.0,
    min_mtc_m: float = 0.025,
) -> Dict[str, Any]:
    """Compute individualized baseline calibration & safe initial theta_0."""
    if profile_key not in USER_CLINICAL_BOUNDS:
        raise ValueError(f"Unknown profile '{profile_key}'. Choices: {sorted(USER_CLINICAL_BOUNDS)}")
    if height_m <= 0.5 or mass_kg <= 20.0:
        raise ValueError("Invalid anthropometric height_m or mass_kg")

    bounds = USER_CLINICAL_BOUNDS[profile_key]
    mean_step = max(1e-3, 0.5 * (left_step_m + right_step_m))
    robinson_si_pct = 100.0 * abs(left_step_m - right_step_m) / mean_step
    mass_scale = _clamp(mass_kg / 70.0, 0.65, 1.45)

    # Bias initial asymmetry ratio toward shorter-step side safely inside bounds
    raw_asym = 1.0 + _clamp((left_step_m - right_step_m) / max(0.05, mean_step) * 0.5, -0.25, 0.25)
    theta_list = list(bounds.default_theta)
    theta_list[4] = _clamp(theta_list[4] * mass_scale, bounds.lo[4], bounds.hi[4])
    theta_list[5] = _clamp(raw_asym, bounds.lo[5], bounds.hi[5])

    return {
        "user_id": user_id,
        "profile_key": profile_key,
        "description": bounds.description,
        "anthropometry": {"height_m": height_m, "mass_kg": mass_kg},
        "baseline_metrics": {
            "left_step_m": round(left_step_m, 4),
            "right_step_m": round(right_step_m, 4),
            "robinson_si_pct": round(robinson_si_pct, 2),
            "cadence_spm": round(cadence_spm, 1),
            "min_mtc_m": round(min_mtc_m, 4),
        },
        "initial_theta": _theta_to_dict(theta_list),
        "safety_bounds": {
            "lo": _theta_to_dict(bounds.lo),
            "hi": _theta_to_dict(bounds.hi),
            "max_delta_per_trial": _theta_to_dict(bounds.max_delta_per_trial),
            "min_assist_floor_pct": bounds.min_assist_floor_pct,
            "fallback_policy": bounds.fallback_policy,
        },
    }


# ---------------------------------------------------------------------------
# 3. Pure-Stdlib RBF-Kernel Gaussian Process Bayesian Optimization
# ---------------------------------------------------------------------------
class GaussianProcessBO:
    """Normalized [0, 1]^d RBF-kernel Gaussian Process BO using LCB acquisition."""

    def __init__(self, dim: int, lengthscale: float = 0.45, noise_var: float = 0.02, kappa: float = 1.6) -> None:
        self.dim = dim
        self.ls = lengthscale
        self.noise_var = noise_var
        self.kappa = kappa
        self.X: List[List[float]] = []
        self.y: List[float] = []

    def _kernel(self, a: Sequence[float], b: Sequence[float]) -> float:
        d2 = sum((a[i] - b[i]) ** 2 for i in range(self.dim))
        return math.exp(-0.5 * d2 / (self.ls * self.ls))

    def observe(self, x_unit: Sequence[float], cost: float) -> None:
        self.X.append([_clamp(float(v), 0.0, 1.0) for v in x_unit])
        self.y.append(float(cost))

    def predict(self, x_star: Sequence[float]) -> Tuple[float, float]:
        n = len(self.X)
        if n == 0:
            return 0.0, 1.0
        K = [[self._kernel(self.X[i], self.X[j]) + (self.noise_var if i == j else 0.0) for j in range(n)] for i in range(n)]
        L = _cholesky(K)
        y_mean = sum(self.y) / n
        y_centered = [yi - y_mean for yi in self.y]
        alpha = _chol_solve(L, y_centered)
        k_s = [self._kernel(self.X[i], x_star) for i in range(n)]
        mu = y_mean + sum(k_s[i] * alpha[i] for i in range(n))
        v = _chol_solve(L, k_s)
        var = max(1e-9, self._kernel(x_star, x_star) - sum(k_s[i] * v[i] for i in range(n)))
        return mu, math.sqrt(var)

    def suggest(self, step_idx: int, n_candidates: int = 128) -> List[float]:
        primes = (2, 3, 5, 7, 11, 13, 17, 19)
        if len(self.X) < 3:
            # Deterministic low-discrepancy space-filling warmup
            return [_halton(step_idx + 1, primes[d % len(primes)]) for d in range(self.dim)]
        best_x: List[float] = [0.5] * self.dim
        best_acq = float("inf")
        base_off = 10 + step_idx * n_candidates
        for c in range(n_candidates):
            cand = [_halton(base_off + c, primes[d % len(primes)]) for d in range(self.dim)]
            mu, std = self.predict(cand)
            acq = mu - self.kappa * std  # Lower Confidence Bound minimization
            if acq < best_acq:
                best_acq = acq
                best_x = cand
        return best_x


# ---------------------------------------------------------------------------
# 4. Pure-Stdlib Diagonal CMA-ES Optimizer
# ---------------------------------------------------------------------------
class DiagonalCMAES:
    """Deterministic (mu, lambda) Diagonal CMA-ES inside [0, 1]^d."""

    def __init__(self, x0_unit: Sequence[float], sigma: float = 0.22, pop_size: int = 6) -> None:
        self.dim = len(x0_unit)
        self.mean = [_clamp(float(v), 0.0, 1.0) for v in x0_unit]
        self.sigma = sigma
        self.pop_size = max(4, pop_size)
        self.mu = self.pop_size // 2
        self.diag_std = [1.0] * self.dim
        raw_w = [math.log(self.mu + 0.5) - math.log(i + 1) for i in range(self.mu)]
        ws = sum(raw_w)
        self.weights = [w / ws for w in raw_w]
        self._pending: List[Tuple[List[float], float]] = []
        self._gen = 0

    def _det_normal(self, idx: int, d: int) -> float:
        # Box-Muller transform driven by deterministic Halton pairs
        u1 = max(1e-6, _halton(idx + 1, (2, 5, 11, 17, 23, 31)[d % 6]))
        u2 = _halton(idx + 1, (3, 7, 13, 19, 29, 37)[d % 6])
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)

    def suggest(self, step_idx: int) -> List[float]:
        return [
            _clamp(self.mean[d] + self.sigma * self.diag_std[d] * self._det_normal(step_idx + self._gen * 13, d), 0.0, 1.0)
            for d in range(self.dim)
        ]

    def observe(self, x_unit: Sequence[float], cost: float) -> None:
        self._pending.append(([float(v) for v in x_unit], float(cost)))
        if len(self._pending) < self.pop_size:
            return
        self._pending.sort(key=lambda pair: pair[1])
        top = self._pending[: self.mu]
        old_mean = list(self.mean)
        new_mean = [sum(self.weights[i] * top[i][0][d] for i in range(self.mu)) for d in range(self.dim)]
        new_std = [
            _clamp(
                math.sqrt(
                    0.5 * (self.diag_std[d] ** 2)
                    + 0.5 * sum(self.weights[i] * ((top[i][0][d] - old_mean[d]) / max(self.sigma, 1e-4)) ** 2 for i in range(self.mu))
                ),
                0.08,
                1.5,
            )
            for d in range(self.dim)
        ]
        self.mean = [_clamp(v, 0.0, 1.0) for v in new_mean]
        self.diag_std = new_std
        self.sigma = _clamp(self.sigma * 0.90, 0.04, 0.35)
        self._pending.clear()
        self._gen += 1


# ---------------------------------------------------------------------------
# 5. Safe HiLO Supervisor (Bounds + Per-Trial Slew + Immediate Rollback)
# ---------------------------------------------------------------------------
def compute_composite_hilo_cost(
    effort_proxy: float,
    robinson_si_pct: float,
    min_mtc_m: float,
    discomfort_0_10: float = 0.0,
    mtc_target_m: float = 0.025,
) -> float:
    """Weighted clinical HiLO cost J(theta) (lower is better)."""
    mtc_pen = max(0.0, (mtc_target_m - min_mtc_m) * 100.0)
    return round(
        1.0 * effort_proxy
        + 0.08 * abs(robinson_si_pct)
        + 0.65 * mtc_pen
        + 0.50 * max(0.0, discomfort_0_10),
        5,
    )


class SafeHiLOSupervisor:
    """Wraps GP-BO or Diagonal CMA-ES with hard Layer-0 bounds, slew limits & rollback."""

    def __init__(self, profile_key: str, optimizer: str = "bo", initial_theta: Dict[str, float] | None = None) -> None:
        if profile_key not in USER_CLINICAL_BOUNDS:
            raise ValueError(f"Unknown profile '{profile_key}'")
        if optimizer not in ("bo", "cmaes"):
            raise ValueError("optimizer must be 'bo' or 'cmaes'")
        self.bounds = USER_CLINICAL_BOUNDS[profile_key]
        self.optimizer_name = optimizer
        self.dim = len(PARAM_NAMES)

        t0 = _dict_to_theta(initial_theta) if initial_theta else self.bounds.default_theta
        self.current_theta = self._clamp_box(t0)
        self.best_safe_theta = tuple(self.current_theta)
        self.best_safe_cost = float("inf")
        self.history: List[Dict[str, Any]] = []
        self.rollback_count = 0

        if optimizer == "bo":
            self._opt: Any = GaussianProcessBO(self.dim)
        else:
            self._opt = DiagonalCMAES(self._to_unit(self.current_theta))

    def _to_unit(self, theta: Sequence[float]) -> List[float]:
        return [
            (theta[d] - self.bounds.lo[d]) / max(1e-9, self.bounds.hi[d] - self.bounds.lo[d])
            for d in range(self.dim)
        ]

    def _from_unit(self, u: Sequence[float]) -> Tuple[float, ...]:
        return tuple(
            self.bounds.lo[d] + _clamp(u[d], 0.0, 1.0) * (self.bounds.hi[d] - self.bounds.lo[d])
            for d in range(self.dim)
        )

    def _clamp_box(self, theta: Sequence[float]) -> Tuple[float, ...]:
        return tuple(_clamp(theta[d], self.bounds.lo[d], self.bounds.hi[d]) for d in range(self.dim))

    def _apply_slew_limit(self, raw_theta: Sequence[float]) -> Tuple[float, ...]:
        out = []
        for d in range(self.dim):
            delta = raw_theta[d] - self.current_theta[d]
            md = self.bounds.max_delta_per_trial[d]
            clamped = self.current_theta[d] + _clamp(delta, -md, md)
            out.append(_clamp(clamped, self.bounds.lo[d], self.bounds.hi[d]))
        return tuple(out)

    def propose_next(self) -> Dict[str, float]:
        if len(self.history) == 0:
            return _theta_to_dict(self.current_theta)
        u_raw = self._opt.suggest(len(self.history))
        t_raw = self._from_unit(u_raw)
        return _theta_to_dict(self._apply_slew_limit(t_raw))

    def record_trial(
        self,
        theta_dict: Dict[str, float],
        cost: float,
        rom_violation: bool = False,
        foot_drag: bool = False,
        spasm_triggered: bool = False,
        skin_temp_c: float = 36.5,
        discomfort_0_10: float = 0.0,
    ) -> Dict[str, Any]:
        theta = self._clamp_box(_dict_to_theta(theta_dict))
        unsafe_reasons: List[str] = []
        if rom_violation:
            unsafe_reasons.append("rom_violation")
        if foot_drag:
            unsafe_reasons.append("foot_drag")
        if spasm_triggered:
            unsafe_reasons.append("spasm_triggered")
        if skin_temp_c > 41.0:
            unsafe_reasons.append("skin_temp_gt_41c")
        if discomfort_0_10 >= 4.0:
            unsafe_reasons.append("discomfort_ge_4")

        rolled_back = False
        eff_cost = float(cost)
        if unsafe_reasons:
            rolled_back = True
            self.rollback_count += 1
            eff_cost = max(eff_cost, 10.0) + 5.0 * len(unsafe_reasons)
            self.current_theta = tuple(self.best_safe_theta)
        else:
            self.current_theta = theta
            if eff_cost < self.best_safe_cost:
                self.best_safe_cost = eff_cost
                self.best_safe_theta = tuple(theta)

        self._opt.observe(self._to_unit(theta), eff_cost)
        entry = {
            "trial": len(self.history) + 1,
            "theta": _theta_to_dict(theta),
            "cost": round(eff_cost, 5),
            "safety_rollback": rolled_back,
            "unsafe_reasons": unsafe_reasons,
            "active_theta_after": _theta_to_dict(self.current_theta),
        }
        self.history.append(entry)
        return entry


# ---------------------------------------------------------------------------
# 6. Locked-Weight RMA Context Adapter (SHA-256 Frozen Weights)
# ---------------------------------------------------------------------------
_FROZEN_RMA_W: Tuple[Tuple[float, ...], ...] = (
    (0.45, -0.10, 0.25, -0.35, 0.30),
    (-0.20, 0.55, -0.15, 0.15, 0.25),
    (0.10, 0.20, 0.60, -0.25, 0.20),
    (-0.30, 0.15, 0.20, 0.45, 0.40),
)
_FROZEN_RMA_OUT: Tuple[float, ...] = (0.35, 0.30, 0.25, 0.40)


def compute_rma_weights_sha256(w_enc: Sequence[Sequence[float]], w_out: Sequence[float]) -> str:
    payload = json.dumps({"w_enc": [list(r) for r in w_enc], "w_out": list(w_out)}, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


FROZEN_RMA_SHA256 = compute_rma_weights_sha256(_FROZEN_RMA_W, _FROZEN_RMA_OUT)


class LockedWeightContextAdapter:
    """Zero-online-learning RMA-style context encoder with runtime SHA-256 integrity check."""

    def __init__(self, max_trim_nm: float = 2.5) -> None:
        self.max_trim_nm = float(max_trim_nm)
        self.w_enc: List[List[float]] = [list(r) for r in _FROZEN_RMA_W]
        self.w_out: List[float] = list(_FROZEN_RMA_OUT)
        self.expected_sha256 = FROZEN_RMA_SHA256

    def verify_integrity(self) -> str:
        live_sha = compute_rma_weights_sha256(self.w_enc, self.w_out)
        if live_sha != self.expected_sha256:
            raise RuntimeError(f"RMA locked-weight integrity violated! expected={self.expected_sha256[:12]} live={live_sha[:12]}")
        return live_sha

    def adapt(self, features_5d: Sequence[float]) -> Dict[str, Any]:
        """Infer latent context z_t in [-1, 1]^4 and bounded torque trim (no weight updates)."""
        if len(features_5d) != 5:
            raise ValueError("features_5d must contain 5 normalized gait context values")
        live_sha = self.verify_integrity()
        z = [math.tanh(sum(row[j] * float(features_5d[j]) for j in range(5))) for row in self.w_enc]
        raw_trim = sum(self.w_out[i] * z[i] for i in range(4))
        trim_nm = _clamp(raw_trim * self.max_trim_nm, -self.max_trim_nm, self.max_trim_nm)
        return {
            "latent_z": [round(v, 4) for v in z],
            "delta_torque_trim_nm": round(trim_nm, 4),
            "weights_sha256": live_sha,
            "weights_mutated": False,
        }


# ---------------------------------------------------------------------------
# 7. Multi-Session Rehabilitation Weaning (Perera 2006 MCID)
# ---------------------------------------------------------------------------
def evaluate_session_progression(profile_key: str, sessions: Sequence[Dict[str, float]]) -> Dict[str, Any]:
    """Recommend safe assist-ceiling weaning across sessions using Perera (2006) MCID (+0.10 m/s)."""
    if profile_key not in USER_CLINICAL_BOUNDS:
        raise ValueError(f"Unknown profile '{profile_key}'")
    if len(sessions) < 2:
        raise ValueError("At least 2 sessions required for progression evaluation")

    bounds = USER_CLINICAL_BOUNDS[profile_key]
    first, last = sessions[0], sessions[-1]
    speed_gain = float(last["speed_10mwt_m_s"]) - float(first["speed_10mwt_m_s"])
    si_improve = float(first["robinson_si_pct"]) - float(last["robinson_si_pct"])
    curr_assist = float(last.get("assist_pct", 100.0))

    mcid_met = speed_gain >= 0.10  # Perera (2006) substantial meaningful change
    if mcid_met and si_improve >= 3.0:
        rec_delta = -10.0
        reason = "mcid_met_and_symmetry_improved_wean_10pct"
    elif speed_gain >= 0.05 and si_improve >= 1.5:
        rec_delta = -5.0
        reason = "moderate_improvement_wean_5pct"
    elif speed_gain < -0.05 or si_improve < -5.0:
        rec_delta = 5.0
        reason = "fatigue_or_regression_increase_support_5pct"
    else:
        rec_delta = 0.0
        reason = "maintain_current_assist"

    next_assist = _clamp(curr_assist + rec_delta, bounds.min_assist_floor_pct, 100.0)
    return {
        "profile_key": profile_key,
        "speed_gain_m_s": round(speed_gain, 3),
        "mcid_met_0_10_m_s": mcid_met,
        "robinson_si_improvement_pct": round(si_improve, 2),
        "current_assist_pct": round(curr_assist, 1),
        "recommended_assist_pct": round(next_assist, 1),
        "min_assist_floor_pct": bounds.min_assist_floor_pct,
        "decision": reason,
    }


# ---------------------------------------------------------------------------
# 8. Zero-Heap C99 / C++20 User Profile Export
# ---------------------------------------------------------------------------
def export_user_profile_bundle(
    out_dir: str | pathlib.Path,
    profile_key: str,
    theta_opt: Dict[str, float],
    adapter: LockedWeightContextAdapter,
    user_id: str = "USER-001",
) -> Dict[str, Any]:
    out_path = pathlib.Path(out_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)
    bounds = USER_CLINICAL_BOUNDS[profile_key]
    rma_sha = adapter.verify_integrity()

    profile_doc = {
        "user_id": user_id,
        "profile_key": profile_key,
        "personalized_theta": theta_opt,
        "safety_bounds": {
            "lo": _theta_to_dict(bounds.lo),
            "hi": _theta_to_dict(bounds.hi),
            "min_assist_floor_pct": bounds.min_assist_floor_pct,
            "fallback_policy": bounds.fallback_policy,
        },
        "rma_weights_sha256": rma_sha,
    }
    profile_json = json.dumps(profile_doc, indent=2) + "\n"
    profile_sha = hashlib.sha256(profile_json.encode("utf-8")).hexdigest()
    profile_doc["profile_sha256"] = profile_sha
    (out_path / "user_profile.json").write_text(json.dumps(profile_doc, indent=2) + "\n", encoding="utf-8")

    c99_hdr = f"""/* Auto-generated zero-heap ISO C99 HiLO Personalized User Profile */
#ifndef HILO_USER_PROFILE_H
#define HILO_USER_PROFILE_H

#include <math.h>

typedef struct {{
  double onset_pct;
  double peak_pct;
  double rise_pct;
  double fall_pct;
  double peak_torque_nm;
  double asym_lr_ratio;
}} hilo_user_profile_t;

static const hilo_user_profile_t HILO_DEFAULT_PROFILE = {{
  {theta_opt['onset_pct']:.6f}, {theta_opt['peak_pct']:.6f}, {theta_opt['rise_pct']:.6f},
  {theta_opt['fall_pct']:.6f}, {theta_opt['peak_torque_nm']:.6f}, {theta_opt['asym_lr_ratio']:.6f}
}};

static inline double hilo_clamp(double x, double lo, double hi) {{
  return (x < lo) ? lo : ((x > hi) ? hi : x);
}}

static inline double hilo_eval_assist_nm(double phase_0_1, int is_right_leg, const hilo_user_profile_t* p) {{
  const double pi = 3.14159265358979323846;
  double frac = phase_0_1 - floor(phase_0_1);
  double phi = frac * 100.0;
  double rise = (p->rise_pct < 2.0) ? 2.0 : p->rise_pct;
  double fall = (p->fall_pct < 2.0) ? 2.0 : p->fall_pct;
  double tau_pk = hilo_clamp(p->peak_torque_nm, {bounds.lo[4]:.6f}, {bounds.hi[4]:.6f});
  double asym = hilo_clamp(p->asym_lr_ratio, 0.5, 1.6);

  double delta = fmod(phi - p->peak_pct + 50.0, 100.0);
  if (delta < 0.0) delta += 100.0;
  delta -= 50.0;

  double env = 0.0;
  if (delta >= -rise && delta <= 0.0) {{
    env = 0.5 * (1.0 + cos(pi * (-delta) / rise));
  }} else if (delta > 0.0 && delta <= fall) {{
    env = 0.5 * (1.0 + cos(pi * delta / fall));
  }}
  if (p->onset_pct > p->peak_pct && phi < p->onset_pct && delta < -rise) {{
    env = 0.0;
  }}
  double scale = is_right_leg ? asym : (2.0 - asym);
  scale = hilo_clamp(scale, 0.5, 1.5);
  return tau_pk * scale * env;
}}

#endif /* HILO_USER_PROFILE_H */
"""
    cpp_hdr = f"""// Auto-generated zero-heap C++20 HiLO Personalized User Profile
#pragma once
#include <algorithm>
#include <cmath>

namespace gait_hilo {{

struct UserProfile {{
  double onset_pct      = {theta_opt['onset_pct']:.6f};
  double peak_pct       = {theta_opt['peak_pct']:.6f};
  double rise_pct       = {theta_opt['rise_pct']:.6f};
  double fall_pct       = {theta_opt['fall_pct']:.6f};
  double peak_torque_nm = {theta_opt['peak_torque_nm']:.6f};
  double asym_lr_ratio  = {theta_opt['asym_lr_ratio']:.6f};
  static constexpr double kMinTorqueNm = {bounds.lo[4]:.6f};
  static constexpr double kMaxTorqueNm = {bounds.hi[4]:.6f};

  double eval_assist_nm(double phase_0_1, bool is_right_leg) const noexcept {{
    constexpr double kPi = 3.14159265358979323846;
    const double frac = phase_0_1 - std::floor(phase_0_1);
    const double phi = frac * 100.0;
    const double rise = std::max(2.0, rise_pct);
    const double fall = std::max(2.0, fall_pct);
    const double tau_pk = std::clamp(peak_torque_nm, kMinTorqueNm, kMaxTorqueNm);
    const double asym = std::clamp(asym_lr_ratio, 0.5, 1.6);

    double delta = std::fmod(phi - peak_pct + 50.0, 100.0);
    if (delta < 0.0) delta += 100.0;
    delta -= 50.0;

    double env = 0.0;
    if (delta >= -rise && delta <= 0.0) {{
      env = 0.5 * (1.0 + std::cos(kPi * (-delta) / rise));
    }} else if (delta > 0.0 && delta <= fall) {{
      env = 0.5 * (1.0 + std::cos(kPi * delta / fall));
    }}
    if (onset_pct > peak_pct && phi < onset_pct && delta < -rise) {{
      env = 0.0;
    }}
    const double scale = std::clamp(is_right_leg ? asym : (2.0 - asym), 0.5, 1.5);
    return tau_pk * scale * env;
  }}
}};

}}  // namespace gait_hilo
"""
    (out_path / "hilo_user_profile.h").write_text(c99_hdr, encoding="utf-8")
    (out_path / "hilo_user_profile.hpp").write_text(cpp_hdr, encoding="utf-8")
    return {
        "out_dir": str(out_path),
        "profile_sha256": profile_sha,
        "rma_weights_sha256": rma_sha,
        "files": ["user_profile.json", "hilo_user_profile.h", "hilo_user_profile.hpp"],
    }


def run_simulated_hilo_session(
    profile_key: str,
    optimizer: str,
    trials: int,
    target_theta: Dict[str, float],
) -> Dict[str, Any]:
    """Run deterministic simulated HiLO personalization loop for verification & demo."""
    bounds = USER_CLINICAL_BOUNDS[profile_key]
    sup = SafeHiLOSupervisor(profile_key, optimizer=optimizer)

    def hidden_user_cost(th: Dict[str, float]) -> float:
        cost = 0.0
        for d, name in enumerate(PARAM_NAMES):
            span = max(1e-6, bounds.hi[d] - bounds.lo[d])
            cost += ((th[name] - target_theta[name]) / span) ** 2
        return 1.2 + 4.5 * cost

    for _ in range(trials):
        cand = sup.propose_next()
        sup.record_trial(cand, hidden_user_cost(cand))

    first_cost = sup.history[0]["cost"]
    best_cost = sup.best_safe_cost
    improvement_pct = 100.0 * (first_cost - best_cost) / max(1e-6, first_cost)
    return {
        "profile_key": profile_key,
        "optimizer": optimizer,
        "trials": trials,
        "initial_cost": round(first_cost, 4),
        "best_safe_cost": round(best_cost, 4),
        "improvement_pct": round(improvement_pct, 1),
        "best_safe_theta": _theta_to_dict(sup.best_safe_theta),
        "rollbacks": sup.rollback_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safe-bounded HiLO personalization engine.")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--profile", choices=sorted(USER_CLINICAL_BOUNDS), default="stroke_hemiparesis")
    parser.add_argument("--optimizer", choices=["bo", "cmaes"], default="bo")
    parser.add_argument("--trials", type=int, default=18)
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args(argv)

    if not args.demo and not args.out_dir:
        parser.print_help()
        return 0

    bounds = USER_CLINICAL_BOUNDS[args.profile]
    # Pick a distinct target away from default to demonstrate true personalization convergence
    target = {
        name: round(bounds.lo[d] + 0.72 * (bounds.hi[d] - bounds.lo[d]), 4)
        for d, name in enumerate(PARAM_NAMES)
    }
    res = run_simulated_hilo_session(args.profile, args.optimizer, args.trials, target)
    adapter = LockedWeightContextAdapter(max_trim_nm=bounds.max_rma_trim_nm)
    res["calibration"] = calibrate_user_baseline("USER-DEMO", args.profile)
    res["rma_sample"] = adapter.adapt([0.2, 0.4, 0.3, -0.1, 0.25])
    if args.out_dir:
        res["export"] = export_user_profile_bundle(args.out_dir, args.profile, res["best_safe_theta"], adapter)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
