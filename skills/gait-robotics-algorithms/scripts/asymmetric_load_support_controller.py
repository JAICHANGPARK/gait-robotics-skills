#!/usr/bin/env python3
"""
Asymmetric Unilateral Load-Sharing & Collapse-Prevention Controller.

Pure Python 3 standard library ONLY.
Handles hemiparetic / asymmetric gait impairments where patient weight dumps
onto one leg (e.g., 75% / 25% L-R load bias), stance knee begins to buckle,
or Trendelenburg pelvic drop exceeds safe thresholds:
  - Computes L/R load ratios (alpha_L, alpha_R) and load symmetry index (SI_load)
  - Triggers C1-smooth asymmetric AAN boost on weak/overloaded leg
  - Generates anti-buckle stance knee extension torque + viscous damping
  - Generates coronal hip abduction anti-Trendelenburg restoring torque
  - Exports zero-heap C++20 (.hpp) and Embedded C99 (.h) headers
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


def _clamp(v: float, lo: float, hi: float) -> float:
    if not math.isfinite(v):
        return 0.0
    return max(lo, min(hi, v))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = _clamp((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


@dataclass
class SupportConfig:
    patient_mass_kg: float = 75.0
    max_knee_torque_nm: float = 95.0
    max_hip_abd_torque_nm: float = 65.0
    max_slew_nm_per_s: float = 450.0
    overload_thresh: float = 0.62       # alpha > 0.62 -> unilateral overload
    buckle_dq_thresh_rad_s: float = 0.65
    pelvic_drop_thresh_rad: float = math.radians(5.0)
    k_knee_support_gain: float = 0.32   # fraction of load-scaled support
    k_buckle_damp_nms_rad: float = 18.0
    k_abd_kp_nm_rad: float = 180.0
    k_abd_kd_nms_rad: float = 22.0
    dt_s: float = 0.001


class AsymmetricLoadSupportController:
    """Real-time bilateral load-sharing, anti-buckle & anti-Trendelenburg controller."""

    def __init__(self, cfg: Optional[SupportConfig] = None) -> None:
        self.cfg = cfg or SupportConfig()
        self._prev_tau = {
            "knee_L": 0.0, "knee_R": 0.0,
            "abd_L": 0.0, "abd_R": 0.0,
        }

    def _slew(self, key: str, target: float, limit: float) -> float:
        tgt = _clamp(target, -limit, limit)
        max_delta = self.cfg.max_slew_nm_per_s * self.cfg.dt_s
        prev = self._prev_tau[key]
        out = _clamp(prev + _clamp(tgt - prev, -max_delta, max_delta), -limit, limit)
        self._prev_tau[key] = out
        return out

    def step(
        self,
        grf_left_n: float,
        grf_right_n: float,
        dq_knee_left: float,
        dq_knee_right: float,
        pelvic_roll_rad: float,
        pelvic_roll_vel_rad_s: float,
        weak_side: str = "right",
    ) -> Dict[str, Any]:
        """Compute one deterministic control tick.

        Sign conventions:
          - dq_knee > 0: knee flexion (buckling when under stance load)
          - pelvic_roll_rad > 0: pelvis dropping downward on RIGHT side
          - Positive knee torque: extension support (prevents collapse)
          - Positive abd torque: lateral pelvic lift / stabilization
        """
        # NaN / Inf safety guard
        vals = (grf_left_n, grf_right_n, dq_knee_left, dq_knee_right, pelvic_roll_rad, pelvic_roll_vel_rad_s)
        if not all(math.isfinite(x) for x in vals):
            return {
                "alpha_left": 0.5, "alpha_right": 0.5, "load_si": 0.0,
                "overload_side": "fault_nan", "buckle_left": False, "buckle_right": False,
                "trendelenburg_active": False,
                "aan_gain_left": 0.25, "aan_gain_right": 0.25,
                "tau_knee_ext_left_nm": 0.0, "tau_knee_ext_right_nm": 0.0,
                "tau_hip_abd_left_nm": 0.0, "tau_hip_abd_right_nm": 0.0,
                "nan_fault_clamped": True,
            }

        f_l = max(0.0, grf_left_n)
        f_r = max(0.0, grf_right_n)
        f_tot = f_l + f_r
        if f_tot < 25.0:
            alpha_l, alpha_r, load_si = 0.5, 0.5, 0.0
        else:
            alpha_l = f_l / f_tot
            alpha_r = f_r / f_tot
            load_si = (f_l - f_r) / f_tot

        bw_n = self.cfg.patient_mass_kg * 9.81
        ov_l = _smoothstep(0.54, self.cfg.overload_thresh + 0.14, alpha_l)
        ov_r = _smoothstep(0.54, self.cfg.overload_thresh + 0.14, alpha_r)
        overload_side = "left" if alpha_l > self.cfg.overload_thresh else ("right" if alpha_r > self.cfg.overload_thresh else "balanced")

        # Stance-knee buckle detection (high flexion velocity while loaded > 20% BW)
        loaded_l = f_l > 0.20 * bw_n
        loaded_r = f_r > 0.20 * bw_n
        buckle_l = loaded_l and (dq_knee_left > self.cfg.buckle_dq_thresh_rad_s)
        buckle_r = loaded_r and (dq_knee_right > self.cfg.buckle_dq_thresh_rad_s)

        # Asymmetric AAN scheduling (0.20 transparent on sound side -> up to 1.00 on weak/overloaded side)
        weak_bias_l = 0.35 if weak_side == "left" else 0.0
        weak_bias_r = 0.35 if weak_side == "right" else 0.0
        aan_l = _clamp(0.20 + 0.45 * ov_l + weak_bias_l + (0.35 if buckle_l else 0.0), 0.15, 1.0)
        aan_r = _clamp(0.20 + 0.45 * ov_r + weak_bias_r + (0.35 if buckle_r else 0.0), 0.15, 1.0)

        # Load-proportional knee extension support + anti-buckle viscous damping
        base_scale = 0.115 * self.cfg.patient_mass_kg  # ~8.6 Nm base per 75 kg
        tau_kn_l_raw = (base_scale * (0.35 + 2.2 * alpha_l * aan_l) if loaded_l else 0.0)
        tau_kn_r_raw = (base_scale * (0.35 + 2.2 * alpha_r * aan_r) if loaded_r else 0.0)
        if buckle_l:
            tau_kn_l_raw += self.cfg.k_buckle_damp_nms_rad * (dq_knee_left - 0.2) + 28.0 * alpha_l
        if buckle_r:
            tau_kn_r_raw += self.cfg.k_buckle_damp_nms_rad * (dq_knee_right - 0.2) + 28.0 * alpha_r

        # Coronal Trendelenburg anti-drop hip abduction torque
        # pelvic_roll_rad > 0 -> pelvis drops toward RIGHT -> LEFT stance hip abducts stronger (+roll)
        trend_active = abs(pelvic_roll_rad) > self.cfg.pelvic_drop_thresh_rad
        roll_term = self.cfg.k_abd_kp_nm_rad * abs(pelvic_roll_rad) + self.cfg.k_abd_kd_nms_rad * abs(pelvic_roll_vel_rad_s)
        if pelvic_roll_rad >= 0.0:
            tau_abd_l_raw = (0.35 + 0.85 * ov_l) * roll_term + (14.0 * ov_l if trend_active else 0.0)
            tau_abd_r_raw = (0.25 + 0.65 * ov_r) * roll_term
        else:
            tau_abd_r_raw = (0.35 + 0.85 * ov_r) * roll_term + (14.0 * ov_r if trend_active else 0.0)
            tau_abd_l_raw = (0.25 + 0.65 * ov_l) * roll_term

        return {
            "alpha_left": round(alpha_l, 4),
            "alpha_right": round(alpha_r, 4),
            "load_si": round(load_si, 4),
            "overload_side": overload_side,
            "buckle_left": buckle_l,
            "buckle_right": buckle_r,
            "trendelenburg_active": trend_active,
            "aan_gain_left": round(aan_l, 3),
            "aan_gain_right": round(aan_r, 3),
            "tau_knee_ext_left_nm": round(self._slew("knee_L", tau_kn_l_raw, self.cfg.max_knee_torque_nm), 3),
            "tau_knee_ext_right_nm": round(self._slew("knee_R", tau_kn_r_raw, self.cfg.max_knee_torque_nm), 3),
            "tau_hip_abd_left_nm": round(self._slew("abd_L", tau_abd_l_raw, self.cfg.max_hip_abd_torque_nm), 3),
            "tau_hip_abd_right_nm": round(self._slew("abd_R", tau_abd_r_raw, self.cfg.max_hip_abd_torque_nm), 3),
            "nan_fault_clamped": False,
        }


def run_demo() -> Dict[str, Any]:
    ctrl = AsymmetricLoadSupportController(SupportConfig(patient_mass_kg=75.0))
    bw = 75.0 * 9.81
    # Phase 1: balanced 50/50 stance (150 ticks)
    for _ in range(150):
        bal = ctrl.step(0.5 * bw, 0.5 * bw, 0.05, 0.05, 0.01, 0.0, weak_side="none")
    # Phase 2: 75/25 right weight dump + Trendelenburg drop + sudden knee buckle (220 ticks)
    for _ in range(220):
        asym = ctrl.step(0.25 * bw, 0.75 * bw, 0.05, 1.35, -math.radians(8.5), -0.4, weak_side="right")
    return {"balanced_50_50": bal, "right_overload_and_buckle_75_25": asym}


def export_codegen(out_dir: Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    c99_path = out_dir / "asymmetric_load_support.h"
    cpp_path = out_dir / "asymmetric_load_support.hpp"

    c99_code = """#ifndef ASYMMETRIC_LOAD_SUPPORT_H
#define ASYMMETRIC_LOAD_SUPPORT_H
#include <math.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float patient_mass_kg;
    float max_knee_torque_nm;
    float max_hip_abd_torque_nm;
    float max_slew_nm_per_s;
    float overload_thresh;
    float buckle_dq_thresh;
    float pelvic_drop_thresh_rad;
    float k_buckle_damp;
    float k_abd_kp;
    float k_abd_kd;
    float dt_s;
    float prev_knee_l, prev_knee_r, prev_abd_l, prev_abd_r;
} AsymLoadSupport;

typedef struct {
    float alpha_l, alpha_r;
    float aan_l, aan_r;
    float tau_knee_ext_l, tau_knee_ext_r;
    float tau_hip_abd_l, tau_hip_abd_r;
    bool buckle_l, buckle_r, trendelenburg, nan_fault;
} AsymLoadOutput;

static inline float als_clampf(float v, float lo, float hi) {
    if (!isfinite(v)) return 0.0f;
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

static inline float als_smoothstep(float e0, float e1, float x) {
    float d = (e1 - e0) > 1e-6f ? (e1 - e0) : 1e-6f;
    float t = als_clampf((x - e0) / d, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

static inline float als_slew(float *prev, float target, float limit, float max_delta) {
    float tgt = als_clampf(target, -limit, limit);
    float out = als_clampf(*prev + als_clampf(tgt - *prev, -max_delta, max_delta), -limit, limit);
    *prev = out;
    return out;
}

static inline AsymLoadOutput als_step(
    AsymLoadSupport *s,
    float grf_l, float grf_r,
    float dq_k_l, float dq_k_r,
    float roll_rad, float roll_vel,
    int weak_side /* 0=none, 1=left, 2=right */
) {
    AsymLoadOutput o = {0.5f, 0.5f, 0.25f, 0.25f, 0.0f, 0.0f, 0.0f, 0.0f, false, false, false, false};
    if (!isfinite(grf_l) || !isfinite(grf_r) || !isfinite(dq_k_l) || !isfinite(dq_k_r) ||
        !isfinite(roll_rad) || !isfinite(roll_vel)) {
        o.nan_fault = true;
        return o;
    }
    float fl = grf_l > 0.0f ? grf_l : 0.0f;
    float fr = grf_r > 0.0f ? grf_r : 0.0f;
    float ft = fl + fr;
    o.alpha_l = (ft >= 25.0f) ? (fl / ft) : 0.5f;
    o.alpha_r = (ft >= 25.0f) ? (fr / ft) : 0.5f;
    float bw = s->patient_mass_kg * 9.81f;
    float ov_l = als_smoothstep(0.54f, s->overload_thresh + 0.14f, o.alpha_l);
    float ov_r = als_smoothstep(0.54f, s->overload_thresh + 0.14f, o.alpha_r);
    bool ld_l = fl > 0.20f * bw, ld_r = fr > 0.20f * bw;
    o.buckle_l = ld_l && (dq_k_l > s->buckle_dq_thresh);
    o.buckle_r = ld_r && (dq_k_r > s->buckle_dq_thresh);
    o.aan_l = als_clampf(0.20f + 0.45f * ov_l + (weak_side == 1 ? 0.35f : 0.0f) + (o.buckle_l ? 0.35f : 0.0f), 0.15f, 1.0f);
    o.aan_r = als_clampf(0.20f + 0.45f * ov_r + (weak_side == 2 ? 0.35f : 0.0f) + (o.buckle_r ? 0.35f : 0.0f), 0.15f, 1.0f);

    float bsc = 0.115f * s->patient_mass_kg;
    float kl = ld_l ? bsc * (0.35f + 2.2f * o.alpha_l * o.aan_l) : 0.0f;
    float kr = ld_r ? bsc * (0.35f + 2.2f * o.alpha_r * o.aan_r) : 0.0f;
    if (o.buckle_l) kl += s->k_buckle_damp * (dq_k_l - 0.2f) + 28.0f * o.alpha_l;
    if (o.buckle_r) kr += s->k_buckle_damp * (dq_k_r - 0.2f) + 28.0f * o.alpha_r;

    o.trendelenburg = fabsf(roll_rad) > s->pelvic_drop_thresh_rad;
    float rt = s->k_abd_kp * fabsf(roll_rad) + s->k_abd_kd * fabsf(roll_vel);
    float al = 0.0f, ar = 0.0f;
    if (roll_rad >= 0.0f) {
        al = (0.35f + 0.85f * ov_l) * rt + (o.trendelenburg ? 14.0f * ov_l : 0.0f);
        ar = (0.25f + 0.65f * ov_r) * rt;
    } else {
        ar = (0.35f + 0.85f * ov_r) * rt + (o.trendelenburg ? 14.0f * ov_r : 0.0f);
        al = (0.25f + 0.65f * ov_l) * rt;
    }
    float md = s->max_slew_nm_per_s * s->dt_s;
    o.tau_knee_ext_l = als_slew(&s->prev_knee_l, kl, s->max_knee_torque_nm, md);
    o.tau_knee_ext_r = als_slew(&s->prev_knee_r, kr, s->max_knee_torque_nm, md);
    o.tau_hip_abd_l = als_slew(&s->prev_abd_l, al, s->max_hip_abd_torque_nm, md);
    o.tau_hip_abd_r = als_slew(&s->prev_abd_r, ar, s->max_hip_abd_torque_nm, md);
    return o;
}

#ifdef __cplusplus
}
#endif
#endif
"""

    cpp_code = """#pragma once
#include "asymmetric_load_support.h"

namespace gait::control {

class AsymmetricLoadSupportNode {
public:
    explicit AsymmetricLoadSupportNode(float mass_kg = 75.0f, float dt_s = 0.001f) noexcept
        : state_{mass_kg, 95.0f, 65.0f, 450.0f, 0.62f, 0.65f, 0.087266f, 18.0f, 180.0f, 22.0f, dt_s, 0, 0, 0, 0} {}

    AsymLoadOutput step(float grf_l, float grf_r, float dq_k_l, float dq_k_r,
                        float roll_rad, float roll_vel, int weak_side = 2) noexcept {
        return als_step(&state_, grf_l, grf_r, dq_k_l, dq_k_r, roll_rad, roll_vel, weak_side);
    }

private:
    AsymLoadSupport state_;
};

} // namespace gait::control
"""
    c99_path.write_text(c99_code, encoding="utf-8")
    cpp_path.write_text(cpp_code, encoding="utf-8")
    return {"c99": str(c99_path), "cpp20": str(cpp_path)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Asymmetric Unilateral Load-Sharing & Collapse Support")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--export-codegen", type=Path)
    args = ap.parse_args(argv)
    out: Dict[str, Any] = {}
    if args.demo or not args.export_codegen:
        out["demo"] = run_demo()
    if args.export_codegen:
        out["codegen"] = export_codegen(args.export_codegen)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
