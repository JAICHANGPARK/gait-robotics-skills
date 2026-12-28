#!/usr/bin/env python3
"""Zero-heap C99 3-phase FOC + SVPWM + STO/OCP/OVP firmware header generator.

Python 3 standard library only.
Generated header compiles cleanly with: clang -std=c99 -Wall -Wextra -Werror
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path


def export_foc_c99_header(
    out_dir: str | Path,
    v_bus_nom_v: float = 48.0,
    i_max_a: float = 50.0,
    v_clamp_v: float = 54.5,
    v_ovp_v: float = 58.0,
    v_uvp_v: float = 34.0,
    t_max_c: float = 110.0,
    kp_i: float = 0.85,
    ki_i: float = 180.0,
) -> Path:
    """Write standalone zero-heap C99 FOC/SVPWM/STO/OCP/OVP driver header."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    header_path = out / "foc_motor_driver.h"

    code = f"""#ifndef GAIT_FOC_MOTOR_DRIVER_H
#define GAIT_FOC_MOTOR_DRIVER_H
/* Zero-heap C99 3-phase PMSM FOC + SVPWM + Hardware STO/OCP/OVP/UVP/OTEMP firmware header.
 * Nominal bus: {v_bus_nom_v:.1f} V | I_max: {i_max_a:.1f} A | Clamp: {v_clamp_v:.1f} V | OVP: {v_ovp_v:.1f} V
 * NOTE: Research/prototyping reference — verify on HIL dynamometer before power stage energization.
 */
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

enum {{
    GAIT_FAULT_NONE     = 0u,
    GAIT_FAULT_STO_OPEN = (1u << 0),
    GAIT_FAULT_OCP      = (1u << 1),
    GAIT_FAULT_OVP      = (1u << 2),
    GAIT_FAULT_UVP      = (1u << 3),
    GAIT_FAULT_OTEMP    = (1u << 4),
    GAIT_FAULT_NAN      = (1u << 5)
}};

typedef struct {{
    float kp_i;
    float ki_i;
    float i_max_a;
    float v_clamp_v;
    float v_ovp_v;
    float v_uvp_v;
    float t_max_c;
    float int_d;
    float int_q;
    uint32_t fault_flags;
}} GaitFocState;

typedef struct {{
    float duty_a;
    float duty_b;
    float duty_c;
    float id_a;
    float iq_a;
    bool brake_chopper_on;
    bool pwm_enabled;
    uint32_t fault_flags;
}} GaitFocOut;

static inline void gait_foc_init(GaitFocState *st) {{
    st->kp_i = {kp_i:.4f}f;
    st->ki_i = {ki_i:.4f}f;
    st->i_max_a = {i_max_a:.3f}f;
    st->v_clamp_v = {v_clamp_v:.3f}f;
    st->v_ovp_v = {v_ovp_v:.3f}f;
    st->v_uvp_v = {v_uvp_v:.3f}f;
    st->t_max_c = {t_max_c:.3f}f;
    st->int_d = 0.0f;
    st->int_q = 0.0f;
    st->fault_flags = GAIT_FAULT_NONE;
}}

static inline void gait_foc_clarke_park(
    float ia, float ib, float theta_e, float *id_out, float *iq_out) {{
    const float inv_sqrt3 = 0.577350269f;
    const float i_alpha = ia;
    const float i_beta = (ia + 2.0f * ib) * inv_sqrt3;
    const float c = cosf(theta_e);
    const float s = sinf(theta_e);
    *id_out =  c * i_alpha + s * i_beta;
    *iq_out = -s * i_alpha + c * i_beta;
}}

static inline void gait_foc_svpwm(
    float v_alpha, float v_beta, float v_bus,
    float *da, float *db, float *dc) {{
    const float half_sqrt3 = 0.866025404f;
    const float va = v_alpha;
    const float vb = -0.5f * v_alpha + half_sqrt3 * v_beta;
    const float vc = -0.5f * v_alpha - half_sqrt3 * v_beta;
    const float v_min = fminf(va, fminf(vb, vc));
    const float v_max = fmaxf(va, fmaxf(vb, vc));
    const float v_offset = -0.5f * (v_max + v_min);
    const float inv_vbus = 1.0f / fmaxf(v_bus, 1.0f);
    *da = fmaxf(0.03f, fminf(0.97f, 0.5f + (va + v_offset) * inv_vbus));
    *db = fmaxf(0.03f, fminf(0.97f, 0.5f + (vb + v_offset) * inv_vbus));
    *dc = fmaxf(0.03f, fminf(0.97f, 0.5f + (vc + v_offset) * inv_vbus));
}}

static inline bool gait_foc_clear_faults(GaitFocState *st, bool sto_ok, float iq_ref) {{
    /* Manual fault clear ONLY when hardware STO is closed and iq_ref is safely ~0 A. */
    if (!sto_ok || !isfinite(iq_ref) || fabsf(iq_ref) >= 0.01f) {{
        return false;
    }}
    st->fault_flags = GAIT_FAULT_NONE;
    st->int_d = 0.0f;
    st->int_q = 0.0f;
    return true;
}}

static inline GaitFocOut gait_foc_step(
    GaitFocState *st,
    float ia, float ib, float theta_e,
    float v_bus, float temp_c, bool sto_ok,
    float iq_ref, float dt) {{
    GaitFocOut out = {{0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false, false, GAIT_FAULT_NONE}};
    uint32_t faults = GAIT_FAULT_NONE;

    if (!isfinite(ia) || !isfinite(ib) || !isfinite(theta_e) ||
        !isfinite(v_bus) || !isfinite(temp_c) || !isfinite(iq_ref) ||
        !isfinite(dt) || dt <= 0.0f || dt > 0.01f) {{
        faults |= GAIT_FAULT_NAN;
    }} else {{
        if (!sto_ok) {{ faults |= GAIT_FAULT_STO_OPEN; }}
        const float ic = -(ia + ib);
        if (fabsf(ia) > st->i_max_a || fabsf(ib) > st->i_max_a || fabsf(ic) > st->i_max_a) {{
            faults |= GAIT_FAULT_OCP;
        }}
        if (v_bus > st->v_ovp_v) {{ faults |= GAIT_FAULT_OVP; }}
        if (v_bus < st->v_uvp_v) {{ faults |= GAIT_FAULT_UVP; }}
        if (temp_c > st->t_max_c) {{ faults |= GAIT_FAULT_OTEMP; }}
        if (v_bus >= st->v_clamp_v) {{ out.brake_chopper_on = true; }}
    }}

    /* Latch all faults persistently until explicit gait_foc_clear_faults()! */
    st->fault_flags |= faults;
    out.fault_flags = st->fault_flags;
    if (st->fault_flags != GAIT_FAULT_NONE) {{
        st->int_d = 0.0f;
        st->int_q = 0.0f;
        out.pwm_enabled = false;
        return out;
    }}

    /* Clamp commanded q-axis current to rated phase peak limit */
    iq_ref = fmaxf(-st->i_max_a, fminf(st->i_max_a, iq_ref));

    float id = 0.0f, iq = 0.0f;
    gait_foc_clarke_park(ia, ib, theta_e, &id, &iq);
    out.id_a = id;
    out.iq_a = iq;

    const float ed = -id;
    const float eq = iq_ref - iq;
    const float v_max = v_bus * 0.577350269f; /* v_bus / sqrt(3) linear SVPWM circle */

    float int_d_cand = fmaxf(-v_max, fminf(v_max, st->int_d + st->ki_i * ed * dt));
    float int_q_cand = fmaxf(-v_max, fminf(v_max, st->int_q + st->ki_i * eq * dt));
    float vd = st->kp_i * ed + int_d_cand;
    float vq = st->kp_i * eq + int_q_cand;
    const float v_mag = sqrtf(vd * vd + vq * vq);
    if (v_mag > v_max && v_mag > 1e-6f) {{
        const float sc = v_max / v_mag;
        vd *= sc;
        vq *= sc;
    }} else {{
        st->int_d = int_d_cand;
        st->int_q = int_q_cand;
    }}

    const float c = cosf(theta_e);
    const float s = sinf(theta_e);
    const float v_alpha = c * vd - s * vq;
    const float v_beta  = s * vd + c * vq;
    gait_foc_svpwm(v_alpha, v_beta, v_bus, &out.duty_a, &out.duty_b, &out.duty_c);
    out.pwm_enabled = true;
    return out;
}}

#endif /* GAIT_FOC_MOTOR_DRIVER_H */
"""
    header_path.write_text(code, encoding="utf-8")
    return header_path


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate zero-heap C99 3-phase FOC + SVPWM + STO/OCP/OVP header.")
    p.add_argument("--v-bus", type=float, default=48.0)
    p.add_argument("--i-max", type=float, default=50.0)
    p.add_argument("--out-dir", default="")
    p.add_argument("--demo", action="store_true")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    out_dir = args.out_dir or (str(Path(tempfile.gettempdir()) / "foc_driver_demo") if args.demo else ".")
    hp = export_foc_c99_header(out_dir, v_bus_nom_v=args.v_bus, i_max_a=args.i_max)
    print(f"Wrote C99 FOC motor-driver header to {hp}")


if __name__ == "__main__":
    main()
