#ifndef ASYMMETRIC_LOAD_SUPPORT_H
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
