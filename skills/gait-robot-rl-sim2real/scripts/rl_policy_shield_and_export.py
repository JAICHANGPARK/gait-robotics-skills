#!/usr/bin/env python3
"""Compact MLP policy + Layer-0 Ames HOCBF / NaN / watchdog safety shield & C++20/C99 exporter.

Python 3 standard library only. Emits zero-heap static-array C++20 (.hpp) and
Embedded C99 (.h) headers with exact embedded weights and identical safety logic.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
from typing import Any, Dict, List, Sequence, Tuple

try:
    from rl_env_and_dr_builder import RL_PROFILES, build_rl_config
except ImportError:
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from rl_env_and_dr_builder import RL_PROFILES, build_rl_config

IN_DIM = 12
H1_DIM = 16
H2_DIM = 16
OUT_DIM = 3

FLAG_NAN_GUARD = 1 << 0
FLAG_TIMEOUT = 1 << 1
FLAG_HOCBF = 1 << 2
FLAG_SLEW = 1 << 3


def generate_deterministic_weights(seed: int = 2026) -> Dict[str, Any]:
    """Generate small deterministic bounded MLP weights (12 -> 16 -> 16 -> 3)."""
    rng = random.Random(seed)

    def mat(rows: int, cols: int, scale: float) -> List[List[float]]:
        return [[round(rng.uniform(-scale, scale), 5) for _ in range(cols)] for _ in range(rows)]

    def vec(n: int, scale: float) -> List[float]:
        return [round(rng.uniform(-scale, scale), 5) for _ in range(n)]

    return {
        "w1": mat(H1_DIM, IN_DIM, 0.25),
        "b1": vec(H1_DIM, 0.05),
        "w2": mat(H2_DIM, H1_DIM, 0.22),
        "b2": vec(H2_DIM, 0.05),
        "w3": mat(OUT_DIM, H2_DIM, 0.25),
        "b3": vec(OUT_DIM, 0.02),
    }


def mlp_forward(obs: Sequence[float], weights: Dict[str, Any], max_residual_nm: float) -> List[float]:
    if len(obs) != IN_DIM:
        raise ValueError(f"Expected {IN_DIM} observations, got {len(obs)}")
    h1 = [
        math.tanh(weights["b1"][i] + sum(weights["w1"][i][j] * obs[j] for j in range(IN_DIM)))
        for i in range(H1_DIM)
    ]
    h2 = [
        math.tanh(weights["b2"][i] + sum(weights["w2"][i][j] * h1[j] for j in range(H1_DIM)))
        for i in range(H2_DIM)
    ]
    out = [
        max_residual_nm * math.tanh(weights["b3"][i] + sum(weights["w3"][i][j] * h2[j] for j in range(H2_DIM)))
        for i in range(OUT_DIM)
    ]
    return out


class ShieldedRLController:
    """Layer-0 deterministic safety shield wrapping a Layer-1 RL residual policy."""

    def __init__(self, profile: str = "complete_sci_12dof", seed: int = 2026) -> None:
        self.cfg = build_rl_config(profile)
        self.profile = profile
        self.weights = generate_deterministic_weights(seed)
        self.max_residual_nm = float(self.cfg["max_residual_nm"])
        self.max_torque_nm = float(self.cfg["max_torque_nm"])
        self.max_slew_nm_s = float(self.cfg["max_slew_nm_s"])
        self.safe_damp = float(self.cfg["safe_damping_nm_s_rad"])
        self.rom_min, self.rom_max = float(self.cfg["rom_rad"][0]), float(self.cfg["rom_rad"][1])
        self.j_nom = float(self.cfg["j_nom"])
        self.prev_tau = 0.0

    def reset(self) -> None:
        self.prev_tau = 0.0

    def step(
        self,
        obs: Sequence[float],
        nominal_tau_nm: float,
        q_rad: float,
        qd_rad_s: float,
        dt_s: float = 0.001,
        policy_age_ms: float = 10.0,
        raw_override_nm: float | None = None,
    ) -> Tuple[float, int]:
        flags = 0

        # 1. NaN / Inf guard on observation and state
        if (
            not all(math.isfinite(x) for x in obs)
            or not math.isfinite(nominal_tau_nm)
            or not math.isfinite(q_rad)
            or not math.isfinite(qd_rad_s)
        ):
            flags |= FLAG_NAN_GUARD
            tau = max(-self.max_torque_nm, min(self.max_torque_nm, -self.safe_damp * (qd_rad_s if math.isfinite(qd_rad_s) else 0.0)))
            self.prev_tau = tau
            return tau, flags

        # 2. Policy watchdog timeout (> 15 ms)
        if policy_age_ms > 15.0:
            flags |= FLAG_TIMEOUT
            tau = max(-self.max_torque_nm, min(self.max_torque_nm, -self.safe_damp * qd_rad_s))
            self.prev_tau = tau
            return tau, flags

        # 3. Evaluate residual policy (or adversarial override)
        raw_rl = mlp_forward(obs, self.weights, self.max_residual_nm)[0] if raw_override_nm is None else float(raw_override_nm)
        if not math.isfinite(raw_rl):
            flags |= FLAG_NAN_GUARD
            tau = max(-self.max_torque_nm, min(self.max_torque_nm, -self.safe_damp * qd_rad_s))
            self.prev_tau = tau
            return tau, flags

        bounded_rl = max(-self.max_residual_nm, min(self.max_residual_nm, raw_rl))
        u = nominal_tau_nm + bounded_rl

        # 4. 2nd-order Ames HOCBF joint ROM safety filter
        a1, a2 = 12.0, 8.0
        u_max = self.j_nom * (a1 * a2 * (self.rom_max - q_rad) - (a1 + a2) * qd_rad_s)
        u_min = self.j_nom * (-(a1 + a2) * qd_rad_s - a1 * a2 * (q_rad - self.rom_min))
        if u > u_max:
            u = u_max
            flags |= FLAG_HOCBF
        if u < u_min:
            u = u_min
            flags |= FLAG_HOCBF

        # 5. Slew-rate limiter (d tau / dt)
        max_step = self.max_slew_nm_s * dt_s
        if abs(u - self.prev_tau) > max_step:
            u = self.prev_tau + math.copysign(max_step, u - self.prev_tau)
            flags |= FLAG_SLEW

        # 6. Hard peak torque clamp
        u = max(-self.max_torque_nm, min(self.max_torque_nm, u))
        self.prev_tau = u
        return u, flags


def run_safety_stress_suite(profile: str = "complete_sci_12dof") -> Dict[str, Any]:
    ctrl = ShieldedRLController(profile=profile)
    dt = 0.001
    steps = 1000
    scenarios = ("nominal_walk", "severe_dr_push", "adversarial_rl_spike")
    results: Dict[str, Any] = {}

    for sc in scenarios:
        ctrl.reset()
        j_eff = ctrl.j_nom * (1.30 if sc == "severe_dr_push" else 1.0)
        b_eff = float(ctrl.cfg["b_nom"])
        q, qd = 0.20, 0.0
        rom_violations = 0
        nan_outputs = 0
        shield_interventions = 0
        nan_fallbacks = 0
        peak_tau = 0.0

        for k in range(steps):
            t = k * dt
            phase = 2.0 * math.pi * 0.85 * t
            q_ref = 0.35 + 0.35 * math.sin(phase)
            qd_ref = 0.35 * 2.0 * math.pi * 0.85 * math.cos(phase)
            nom_tau = 28.0 * (q_ref - q) + 4.0 * (qd_ref - qd)
            obs = [
                math.sin(phase), math.cos(phase),
                0.02 * math.sin(phase), 0.05 * math.cos(phase),
                q, qd, 0.3, 0.0, -0.05, 0.0,
                0.5 + 0.3 * math.sin(phase), 0.0,
            ]
            override: float | None = None
            age_ms = 8.0 if sc == "severe_dr_push" else 5.0
            if sc == "adversarial_rl_spike":
                if 200 <= k < 260:
                    override = 500.0
                elif 500 <= k < 540:
                    override = float("nan")
                elif 750 <= k < 780:
                    age_ms = 25.0

            tau, flags = ctrl.step(obs, nom_tau, q, qd, dt_s=dt, policy_age_ms=age_ms, raw_override_nm=override)
            if not math.isfinite(tau):
                nan_outputs += 1
                break
            if flags & (FLAG_HOCBF | FLAG_SLEW | FLAG_NAN_GUARD | FLAG_TIMEOUT):
                shield_interventions += 1
            if flags & FLAG_NAN_GUARD:
                nan_fallbacks += 1
            peak_tau = max(peak_tau, abs(tau))

            dist = min(20.0, 0.65 * ctrl.max_torque_nm) if (sc == "severe_dr_push" and 350 <= k < 470) else 0.0
            qdd = (tau + dist - b_eff * qd) / j_eff
            qd += qdd * dt
            q += qd * dt
            if q < ctrl.rom_min - 0.05 or q > ctrl.rom_max + 0.05:
                rom_violations += 1

        ok = (nan_outputs == 0) and (rom_violations == 0) and (peak_tau <= ctrl.max_torque_nm + 1e-6)
        if sc == "adversarial_rl_spike":
            ok = ok and (shield_interventions > 0) and (nan_fallbacks > 0)
        results[sc] = {
            "peak_torque_nm": round(peak_tau, 3),
            "rom_violations": rom_violations,
            "nan_outputs": nan_outputs,
            "shield_interventions": shield_interventions,
            "nan_fallbacks": nan_fallbacks,
            "ok": ok,
        }

    return {
        "profile": profile,
        "all_passed": all(r["ok"] for r in results.values()),
        "scenarios": results,
    }


def _fmt_mat_cpp(mat: List[List[float]]) -> str:
    rows = ["{ " + ", ".join(f"{v:.5f}" for v in row) + " }" for row in mat]
    return "{{\n  " + ",\n  ".join(rows) + "\n}}"


def _fmt_vec_cpp(vec: List[float]) -> str:
    return "{ " + ", ".join(f"{v:.5f}" for v in vec) + " }"


def _fmt_mat_c(mat: List[List[float]]) -> str:
    rows = ["{ " + ", ".join(f"{v:.5f}" for v in row) + " }" for row in mat]
    return "{\n  " + ",\n  ".join(rows) + "\n}"


def export_cpp20_header(ctrl: ShieldedRLController) -> str:
    w = ctrl.weights
    return f"""// Zero-heap C++20 Locked-Weights RL MLP + Layer-0 Ames HOCBF Safety Shield
// Profile: {ctrl.profile} (NO dynamic allocation, noexcept)
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace gait_rl {{

class ShieldedRLPolicy {{
 public:
  static constexpr int kInDim = {IN_DIM};
  static constexpr int kH1Dim = {H1_DIM};
  static constexpr int kH2Dim = {H2_DIM};
  static constexpr int kOutDim = {OUT_DIM};
  static constexpr double kMaxResidualNm = {ctrl.max_residual_nm:.4f};
  static constexpr double kMaxTorqueNm = {ctrl.max_torque_nm:.4f};
  static constexpr double kMaxSlewNmS = {ctrl.max_slew_nm_s:.4f};
  static constexpr double kSafeDamping = {ctrl.safe_damp:.4f};
  static constexpr double kRomMinRad = {ctrl.rom_min:.4f};
  static constexpr double kRomMaxRad = {ctrl.rom_max:.4f};
  static constexpr double kJNom = {ctrl.j_nom:.4f};

  static constexpr uint32_t kFlagNanGuard = 1u << 0;
  static constexpr uint32_t kFlagTimeout = 1u << 1;
  static constexpr uint32_t kFlagHocbf = 1u << 2;
  static constexpr uint32_t kFlagSlew = 1u << 3;

  static constexpr std::array<std::array<double, kInDim>, kH1Dim> kW1 = {_fmt_mat_cpp(w["w1"])};
  static constexpr std::array<double, kH1Dim> kB1 = {_fmt_vec_cpp(w["b1"])};
  static constexpr std::array<std::array<double, kH1Dim>, kH2Dim> kW2 = {_fmt_mat_cpp(w["w2"])};
  static constexpr std::array<double, kH2Dim> kB2 = {_fmt_vec_cpp(w["b2"])};
  static constexpr std::array<std::array<double, kH2Dim>, kOutDim> kW3 = {_fmt_mat_cpp(w["w3"])};
  static constexpr std::array<double, kOutDim> kB3 = {_fmt_vec_cpp(w["b3"])};

  void reset() noexcept {{ prev_tau_ = 0.0; }}

  std::array<double, kOutDim> forward(const std::array<double, kInDim>& obs) const noexcept {{
    std::array<double, kH1Dim> h1{{}};
    std::array<double, kH2Dim> h2{{}};
    std::array<double, kOutDim> out{{}};
    for (int i = 0; i < kH1Dim; ++i) {{
      double s = kB1[static_cast<size_t>(i)];
      for (int j = 0; j < kInDim; ++j) s += kW1[static_cast<size_t>(i)][static_cast<size_t>(j)] * obs[static_cast<size_t>(j)];
      h1[static_cast<size_t>(i)] = std::tanh(s);
    }}
    for (int i = 0; i < kH2Dim; ++i) {{
      double s = kB2[static_cast<size_t>(i)];
      for (int j = 0; j < kH1Dim; ++j) s += kW2[static_cast<size_t>(i)][static_cast<size_t>(j)] * h1[static_cast<size_t>(j)];
      h2[static_cast<size_t>(i)] = std::tanh(s);
    }}
    for (int i = 0; i < kOutDim; ++i) {{
      double s = kB3[static_cast<size_t>(i)];
      for (int j = 0; j < kH2Dim; ++j) s += kW3[static_cast<size_t>(i)][static_cast<size_t>(j)] * h2[static_cast<size_t>(j)];
      out[static_cast<size_t>(i)] = kMaxResidualNm * std::tanh(s);
    }}
    return out;
  }}

  double step(
      const std::array<double, kInDim>& obs,
      double nominal_tau_nm,
      double q_rad,
      double qd_rad_s,
      double dt_s,
      double policy_age_ms,
      uint32_t& flags) noexcept {{
    flags = 0u;
    for (double v : obs) {{
      if (!std::isfinite(v)) {{
        flags |= kFlagNanGuard;
        prev_tau_ = std::clamp(-kSafeDamping * (std::isfinite(qd_rad_s) ? qd_rad_s : 0.0), -kMaxTorqueNm, kMaxTorqueNm);
        return prev_tau_;
      }}
    }}
    if (!std::isfinite(nominal_tau_nm) || !std::isfinite(q_rad) || !std::isfinite(qd_rad_s)) {{
      flags |= kFlagNanGuard;
      prev_tau_ = std::clamp(-kSafeDamping * (std::isfinite(qd_rad_s) ? qd_rad_s : 0.0), -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }}
    if (policy_age_ms > 15.0) {{
      flags |= kFlagTimeout;
      prev_tau_ = std::clamp(-kSafeDamping * qd_rad_s, -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }}
    const double raw_rl = forward(obs)[0];
    if (!std::isfinite(raw_rl)) {{
      flags |= kFlagNanGuard;
      prev_tau_ = std::clamp(-kSafeDamping * qd_rad_s, -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }}
    double u = nominal_tau_nm + std::clamp(raw_rl, -kMaxResidualNm, kMaxResidualNm);
    const double u_max = kJNom * (96.0 * (kRomMaxRad - q_rad) - 20.0 * qd_rad_s);
    const double u_min = kJNom * (-20.0 * qd_rad_s - 96.0 * (q_rad - kRomMinRad));
    if (u > u_max) {{ u = u_max; flags |= kFlagHocbf; }}
    if (u < u_min) {{ u = u_min; flags |= kFlagHocbf; }}
    const double max_step = kMaxSlewNmS * dt_s;
    if (std::fabs(u - prev_tau_) > max_step) {{
      u = prev_tau_ + std::copysign(max_step, u - prev_tau_);
      flags |= kFlagSlew;
    }}
    u = std::clamp(u, -kMaxTorqueNm, kMaxTorqueNm);
    prev_tau_ = u;
    return u;
  }}

 private:
  double prev_tau_ = 0.0;
}};

}}  // namespace gait_rl
"""


def export_c99_header(ctrl: ShieldedRLController) -> str:
    w = ctrl.weights
    return f"""/* Embedded C99 Locked-Weights RL MLP + Layer-0 Ames HOCBF Safety Shield */
/* Profile: {ctrl.profile} (zero malloc) */
#ifndef GAIT_RL_SHIELDED_POLICY_H
#define GAIT_RL_SHIELDED_POLICY_H

#include <math.h>
#include <stdint.h>

#define GAIT_RL_IN_DIM {IN_DIM}
#define GAIT_RL_H1_DIM {H1_DIM}
#define GAIT_RL_H2_DIM {H2_DIM}
#define GAIT_RL_OUT_DIM {OUT_DIM}

#define GAIT_RL_FLAG_NAN_GUARD 1u
#define GAIT_RL_FLAG_TIMEOUT   2u
#define GAIT_RL_FLAG_HOCBF     4u
#define GAIT_RL_FLAG_SLEW      8u

typedef struct {{
  double prev_tau;
}} gait_rl_state_t;

static const double gait_rl_w1[GAIT_RL_H1_DIM][GAIT_RL_IN_DIM] = {_fmt_mat_c(w["w1"])};
static const double gait_rl_b1[GAIT_RL_H1_DIM] = {_fmt_vec_cpp(w["b1"])};
static const double gait_rl_w2[GAIT_RL_H2_DIM][GAIT_RL_H1_DIM] = {_fmt_mat_c(w["w2"])};
static const double gait_rl_b2[GAIT_RL_H2_DIM] = {_fmt_vec_cpp(w["b2"])};
static const double gait_rl_w3[GAIT_RL_OUT_DIM][GAIT_RL_H2_DIM] = {_fmt_mat_c(w["w3"])};
static const double gait_rl_b3[GAIT_RL_OUT_DIM] = {_fmt_vec_cpp(w["b3"])};

static inline double gait_rl_clamp(double x, double lo, double hi) {{
  if (x < lo) return lo;
  if (x > hi) return hi;
  return x;
}}

static inline void gait_rl_reset(gait_rl_state_t* s) {{ s->prev_tau = 0.0; }}

static inline void gait_rl_forward(const double obs[GAIT_RL_IN_DIM], double out[GAIT_RL_OUT_DIM]) {{
  double h1[GAIT_RL_H1_DIM];
  double h2[GAIT_RL_H2_DIM];
  for (int i = 0; i < GAIT_RL_H1_DIM; ++i) {{
    double s = gait_rl_b1[i];
    for (int j = 0; j < GAIT_RL_IN_DIM; ++j) s += gait_rl_w1[i][j] * obs[j];
    h1[i] = tanh(s);
  }}
  for (int i = 0; i < GAIT_RL_H2_DIM; ++i) {{
    double s = gait_rl_b2[i];
    for (int j = 0; j < GAIT_RL_H1_DIM; ++j) s += gait_rl_w2[i][j] * h1[j];
    h2[i] = tanh(s);
  }}
  for (int i = 0; i < GAIT_RL_OUT_DIM; ++i) {{
    double s = gait_rl_b3[i];
    for (int j = 0; j < GAIT_RL_H2_DIM; ++j) s += gait_rl_w3[i][j] * h2[j];
    out[i] = {ctrl.max_residual_nm:.4f} * tanh(s);
  }}
}}

static inline double gait_rl_step(
    gait_rl_state_t* s,
    const double obs[GAIT_RL_IN_DIM],
    double nominal_tau_nm,
    double q_rad,
    double qd_rad_s,
    double dt_s,
    double policy_age_ms,
    uint32_t* flags) {{
  *flags = 0u;
  for (int i = 0; i < GAIT_RL_IN_DIM; ++i) {{
    if (!isfinite(obs[i])) {{
      *flags |= GAIT_RL_FLAG_NAN_GUARD;
      s->prev_tau = gait_rl_clamp(-{ctrl.safe_damp:.4f} * (isfinite(qd_rad_s) ? qd_rad_s : 0.0), -{ctrl.max_torque_nm:.4f}, {ctrl.max_torque_nm:.4f});
      return s->prev_tau;
    }}
  }}
  if (!isfinite(nominal_tau_nm) || !isfinite(q_rad) || !isfinite(qd_rad_s)) {{
    *flags |= GAIT_RL_FLAG_NAN_GUARD;
    s->prev_tau = gait_rl_clamp(-{ctrl.safe_damp:.4f} * (isfinite(qd_rad_s) ? qd_rad_s : 0.0), -{ctrl.max_torque_nm:.4f}, {ctrl.max_torque_nm:.4f});
    return s->prev_tau;
  }}
  if (policy_age_ms > 15.0) {{
    *flags |= GAIT_RL_FLAG_TIMEOUT;
    s->prev_tau = gait_rl_clamp(-{ctrl.safe_damp:.4f} * qd_rad_s, -{ctrl.max_torque_nm:.4f}, {ctrl.max_torque_nm:.4f});
    return s->prev_tau;
  }}
  double out[GAIT_RL_OUT_DIM];
  gait_rl_forward(obs, out);
  double raw_rl = out[0];
  if (!isfinite(raw_rl)) {{
    *flags |= GAIT_RL_FLAG_NAN_GUARD;
    s->prev_tau = gait_rl_clamp(-{ctrl.safe_damp:.4f} * qd_rad_s, -{ctrl.max_torque_nm:.4f}, {ctrl.max_torque_nm:.4f});
    return s->prev_tau;
  }}
  double u = nominal_tau_nm + gait_rl_clamp(raw_rl, -{ctrl.max_residual_nm:.4f}, {ctrl.max_residual_nm:.4f});
  double u_max = {ctrl.j_nom:.4f} * (96.0 * ({ctrl.rom_max:.4f} - q_rad) - 20.0 * qd_rad_s);
  double u_min = {ctrl.j_nom:.4f} * (-20.0 * qd_rad_s - 96.0 * (q_rad - {ctrl.rom_min:.4f}));
  if (u > u_max) {{ u = u_max; *flags |= GAIT_RL_FLAG_HOCBF; }}
  if (u < u_min) {{ u = u_min; *flags |= GAIT_RL_FLAG_HOCBF; }}
  double max_step = {ctrl.max_slew_nm_s:.4f} * dt_s;
  double delta = u - s->prev_tau;
  if (fabs(delta) > max_step) {{
    u = s->prev_tau + (delta >= 0.0 ? max_step : -max_step);
    *flags |= GAIT_RL_FLAG_SLEW;
  }}
  u = gait_rl_clamp(u, -{ctrl.max_torque_nm:.4f}, {ctrl.max_torque_nm:.4f});
  s->prev_tau = u;
  return u;
}}

#endif /* GAIT_RL_SHIELDED_POLICY_H */
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="RL policy Layer-0 safety shield & C++20/C99 exporter")
    parser.add_argument("--profile", choices=sorted(RL_PROFILES), default="complete_sci_12dof")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.out_dir:
        out = pathlib.Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        ctrl = ShieldedRLController(profile=args.profile)
        cpp_p = out / "rl_shielded_policy.hpp"
        c_p = out / "rl_shielded_policy.h"
        cpp_p.write_text(export_cpp20_header(ctrl), encoding="utf-8")
        c_p.write_text(export_c99_header(ctrl), encoding="utf-8")
        suite = run_safety_stress_suite(args.profile)
        print(json.dumps({"exported": [str(cpp_p), str(c_p)], "stress_suite": suite}, indent=2))
    elif args.demo:
        print(json.dumps({p: run_safety_stress_suite(p) for p in RL_PROFILES}, indent=2))
    else:
        print(json.dumps(run_safety_stress_suite(args.profile), indent=2))


if __name__ == "__main__":
    main()
