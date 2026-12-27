#ifndef GAIT_FOC_MOTOR_DRIVER_H
#define GAIT_FOC_MOTOR_DRIVER_H
/* Zero-heap C99 3-phase PMSM FOC + SVPWM + Hardware STO/OCP/OVP/UVP/OTEMP firmware header.
 * Nominal bus: 48.0 V | I_max: 50.0 A | Clamp: 54.5 V | OVP: 58.0 V
 * NOTE: Research/prototyping reference — verify on HIL dynamometer before power stage energization.
 */
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

enum {
    GAIT_FAULT_NONE     = 0u,
    GAIT_FAULT_STO_OPEN = (1u << 0),
    GAIT_FAULT_OCP      = (1u << 1),
    GAIT_FAULT_OVP      = (1u << 2),
    GAIT_FAULT_UVP      = (1u << 3),
    GAIT_FAULT_OTEMP    = (1u << 4),
    GAIT_FAULT_NAN      = (1u << 5)
};

typedef struct {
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
} GaitFocState;

typedef struct {
    float r_ph_ohm;
    float l_d_h;
    float l_q_h;
    float lambda_m_wb;
    uint32_t pole_pairs;
} GaitFocMotorParams;

typedef struct {
    float duty_a;
    float duty_b;
    float duty_c;
    float id_a;
    float iq_a;
    bool brake_chopper_on;
    bool pwm_enabled;
    uint32_t fault_flags;
} GaitFocOut;

static inline void gait_foc_init(GaitFocState *st) {
    st->kp_i = 0.8500f;
    st->ki_i = 180.0000f;
    st->i_max_a = 50.000f;
    st->v_clamp_v = 54.500f;
    st->v_ovp_v = 58.000f;
    st->v_uvp_v = 34.000f;
    st->t_max_c = 110.000f;
    st->int_d = 0.0f;
    st->int_q = 0.0f;
    st->fault_flags = GAIT_FAULT_NONE;
}

/* Pole-zero cancellation current-loop PI tuning: kp = wc*L, ki = wc*R. */
static inline void gait_foc_tune_pi(GaitFocState *st, float r_ph, float l_ph, float bw_hz) {
    const float two_pi = 6.283185307f;
    const float wc = two_pi * fmaxf(bw_hz, 1.0f);
    st->kp_i = wc * fmaxf(l_ph, 1e-7f);
    st->ki_i = wc * fmaxf(r_ph, 1e-4f);
    st->int_d = 0.0f;
    st->int_q = 0.0f;
}

static inline void gait_foc_clarke_park(
    float ia, float ib, float theta_e, float *id_out, float *iq_out) {
    const float inv_sqrt3 = 0.577350269f;
    const float i_alpha = ia;
    const float i_beta = (ia + 2.0f * ib) * inv_sqrt3;
    const float c = cosf(theta_e);
    const float s = sinf(theta_e);
    *id_out =  c * i_alpha + s * i_beta;
    *iq_out = -s * i_alpha + c * i_beta;
}

static inline void gait_foc_svpwm(
    float v_alpha, float v_beta, float v_bus,
    float *da, float *db, float *dc) {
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
}

static inline GaitFocOut gait_foc_step(
    GaitFocState *st,
    float ia, float ib, float theta_e,
    float v_bus, float temp_c, bool sto_ok,
    float iq_ref, float dt) {
    GaitFocOut out = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false, false, GAIT_FAULT_NONE};
    uint32_t faults = GAIT_FAULT_NONE;

    if (!isfinite(ia) || !isfinite(ib) || !isfinite(theta_e) ||
        !isfinite(v_bus) || !isfinite(temp_c) || !isfinite(iq_ref) ||
        !isfinite(dt) || dt <= 0.0f) {
        faults |= GAIT_FAULT_NAN;
    } else {
        if (!sto_ok) { faults |= GAIT_FAULT_STO_OPEN; }
        const float ic = -(ia + ib);
        if (fabsf(ia) > st->i_max_a || fabsf(ib) > st->i_max_a || fabsf(ic) > st->i_max_a) {
            faults |= GAIT_FAULT_OCP;
        }
        if (v_bus > st->v_ovp_v) { faults |= GAIT_FAULT_OVP; }
        if (v_bus < st->v_uvp_v) { faults |= GAIT_FAULT_UVP; }
        if (temp_c > st->t_max_c) { faults |= GAIT_FAULT_OTEMP; }
        if (v_bus >= st->v_clamp_v) { out.brake_chopper_on = true; }
    }

    st->fault_flags = faults;
    out.fault_flags = faults;
    if (faults != GAIT_FAULT_NONE) {
        st->int_d = 0.0f;
        st->int_q = 0.0f;
        return out;
    }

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
    if (v_mag > v_max && v_mag > 1e-6f) {
        const float sc = v_max / v_mag;
        vd *= sc;
        vq *= sc;
    } else {
        st->int_d = int_d_cand;
        st->int_q = int_q_cand;
    }

    const float c = cosf(theta_e);
    const float s = sinf(theta_e);
    const float v_alpha = c * vd - s * vq;
    const float v_beta  = s * vd + c * vq;
    gait_foc_svpwm(v_alpha, v_beta, v_bus, &out.duty_a, &out.duty_b, &out.duty_c);
    out.pwm_enabled = true;
    return out;
}

/* Decoupled FOC step with d-q cross-coupling cancellation + Back-EMF feedforward:
 *   vd_ff = -omega_e * L_q * i_q
 *   vq_ff = +omega_e * (L_d * i_d + lambda_m)
 * Preserves identical hardware STO/OCP/OVP/UVP/OTEMP/NaN safety gates and
 * applies conditional anti-windup under linear SVPWM voltage-circle clamping.
 */
static inline GaitFocOut gait_foc_step_decoupled(
    GaitFocState *st,
    const GaitFocMotorParams *mp,
    float ia, float ib, float theta_e, float omega_e,
    float v_bus, float temp_c, bool sto_ok,
    float iq_ref, float dt) {
    GaitFocOut out = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false, false, GAIT_FAULT_NONE};
    uint32_t faults = GAIT_FAULT_NONE;

    if (!st || !mp || !isfinite(ia) || !isfinite(ib) || !isfinite(theta_e) ||
        !isfinite(omega_e) || !isfinite(v_bus) || !isfinite(temp_c) ||
        !isfinite(iq_ref) || !isfinite(dt) || dt <= 0.0f ||
        !isfinite(mp->r_ph_ohm) || !isfinite(mp->l_d_h) ||
        !isfinite(mp->l_q_h) || !isfinite(mp->lambda_m_wb)) {
        faults |= GAIT_FAULT_NAN;
    } else {
        if (!sto_ok) { faults |= GAIT_FAULT_STO_OPEN; }
        const float ic = -(ia + ib);
        if (fabsf(ia) > st->i_max_a || fabsf(ib) > st->i_max_a || fabsf(ic) > st->i_max_a) {
            faults |= GAIT_FAULT_OCP;
        }
        if (v_bus > st->v_ovp_v) { faults |= GAIT_FAULT_OVP; }
        if (v_bus < st->v_uvp_v) { faults |= GAIT_FAULT_UVP; }
        if (temp_c > st->t_max_c) { faults |= GAIT_FAULT_OTEMP; }
        if (v_bus >= st->v_clamp_v) { out.brake_chopper_on = true; }
    }

    if (st) { st->fault_flags = faults; }
    out.fault_flags = faults;
    if (faults != GAIT_FAULT_NONE) {
        if (st) {
            st->int_d = 0.0f;
            st->int_q = 0.0f;
        }
        return out;
    }

    float id = 0.0f, iq = 0.0f;
    gait_foc_clarke_park(ia, ib, theta_e, &id, &iq);
    out.id_a = id;
    out.iq_a = iq;

    const float ed = -id;
    const float eq = iq_ref - iq;
    const float v_max = v_bus * 0.577350269f; /* v_bus / sqrt(3) linear SVPWM circle */

    const float vd_ff = -omega_e * mp->l_q_h * iq;
    const float vq_ff =  omega_e * (mp->l_d_h * id + mp->lambda_m_wb);

    float int_d_cand = fmaxf(-v_max, fminf(v_max, st->int_d + st->ki_i * ed * dt));
    float int_q_cand = fmaxf(-v_max, fminf(v_max, st->int_q + st->ki_i * eq * dt));
    float vd = st->kp_i * ed + int_d_cand + vd_ff;
    float vq = st->kp_i * eq + int_q_cand + vq_ff;
    const float v_mag = sqrtf(vd * vd + vq * vq);
    if (v_mag > v_max && v_mag > 1e-6f) {
        const float sc = v_max / v_mag;
        vd *= sc;
        vq *= sc;
    } else {
        st->int_d = int_d_cand;
        st->int_q = int_q_cand;
    }

    const float c = cosf(theta_e);
    const float s = sinf(theta_e);
    const float v_alpha = c * vd - s * vq;
    const float v_beta  = s * vd + c * vq;
    gait_foc_svpwm(v_alpha, v_beta, v_bus, &out.duty_a, &out.duty_b, &out.duty_c);
    out.pwm_enabled = true;
    return out;
}

#endif /* GAIT_FOC_MOTOR_DRIVER_H */
