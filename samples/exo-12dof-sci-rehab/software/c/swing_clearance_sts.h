#ifndef SWING_CLEARANCE_STS_H
#define SWING_CLEARANCE_STS_H
#include <math.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float patient_mass_kg;
    float thigh_len_m;
    float shank_len_m;
    float ankle_height_m;
    float foot_fore_len_m;
    float target_clearance_m;
    float drag_alarm_m;
    float preswing_unload_max_bw;
    float preswing_block_bw;
    float stance_support_min_bw;
    float max_hip_boost_nm;
    float max_knee_boost_nm;
    float max_ankle_df_boost_nm;
    float max_slew_nm_per_s;
    float dob_cutoff_hz;
    float integral_limit;
    float spasm_yield_torque_nm;
    float spasm_hold_time_s;
    float spasm_vel_thresh_rad_s;
    float dt_s;
    float dob_spasm_nm;
    float err_int;
    float stall_time_s;
    bool yield_latched;
    float prev_hip, prev_knee, prev_ankle_df, prev_stance_abd;
} SwingClearanceState;

typedef struct {
    float toe_clearance_m;
    float spasm_dob_nm;
    float tau_hip_flex_boost_nm;
    float tau_knee_flex_boost_nm;
    float tau_ankle_df_boost_nm;
    float tau_stance_abd_lift_nm;
    bool preswing_gate_open;
    bool weight_shift_cue;
    bool drag_detected;
    bool spasm_yield_active;
    bool therapist_alarm;
    bool nan_fault_clamped;
} SwingClearanceOutput;

static inline float scs_clampf(float v, float lo, float hi) {
    if (!isfinite(v)) return 0.0f;
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

static inline float scs_smoothstep(float e0, float e1, float x) {
    float d = (e1 - e0) > 1e-6f ? (e1 - e0) : 1e-6f;
    float t = scs_clampf((x - e0) / d, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

static inline float scs_slew(float *prev, float target, float limit, float max_d) {
    float tgt = scs_clampf(target, -limit, limit);
    float out = scs_clampf(*prev + scs_clampf(tgt - *prev, -max_d, max_d), -limit, limit);
    *prev = out;
    return out;
}

static inline float scs_toe_clearance_m(
    const SwingClearanceState *s,
    float q_hip_rad, float q_knee_rad, float q_ankle_df_rad, float z_pelvis_m
) {
    if (!isfinite(q_hip_rad) || !isfinite(q_knee_rad) || !isfinite(q_ankle_df_rad) || !isfinite(z_pelvis_m)) {
        return 0.0f;
    }
    float shank_ang = q_hip_rad - q_knee_rad;
    float foot_ang = shank_ang + q_ankle_df_rad;
    float z_knee = z_pelvis_m - s->thigh_len_m * cosf(q_hip_rad);
    float z_ankle = z_knee - s->shank_len_m * cosf(shank_ang);
    return z_ankle - s->ankle_height_m * cosf(foot_ang) + s->foot_fore_len_m * sinf(foot_ang);
}

static inline SwingClearanceOutput scs_step(
    SwingClearanceState *s,
    float swing_phase,
    float grf_swing_n,
    float grf_stance_n,
    float q_hip_rad,
    float q_knee_rad,
    float q_ankle_df_rad,
    float dq_knee_rad_s,
    float meas_resist_torque_nm,
    float z_pelvis_m
) {
    SwingClearanceOutput o = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false, false, false, false, false, false};
    if (!isfinite(swing_phase) || !isfinite(grf_swing_n) || !isfinite(grf_stance_n) ||
        !isfinite(q_hip_rad) || !isfinite(q_knee_rad) || !isfinite(q_ankle_df_rad) ||
        !isfinite(dq_knee_rad_s) || !isfinite(meas_resist_torque_nm) || !isfinite(z_pelvis_m)) {
        o.therapist_alarm = true;
        o.nan_fault_clamped = true;
        return o;
    }
    float bw = s->patient_mass_kg * 9.81f;
    if (bw < 1.0f) bw = 1.0f;
    float h_toe = scs_toe_clearance_m(s, q_hip_rad, q_knee_rad, q_ankle_df_rad, z_pelvis_m);
    float r_sw = (grf_swing_n > 0.0f ? grf_swing_n : 0.0f) / bw;
    float r_st = (grf_stance_n > 0.0f ? grf_stance_n : 0.0f) / bw;

    bool gate_open = (r_sw < s->preswing_unload_max_bw) && (r_st >= s->stance_support_min_bw);
    bool shift_cue = (swing_phase >= 0.0f && swing_phase <= 0.45f) && (r_sw >= s->preswing_block_bw);
    bool in_swing = (swing_phase >= 0.05f && swing_phase <= 0.90f);
    bool drag = in_swing && gate_open && (h_toe < s->drag_alarm_m);

    float alpha_dob = scs_clampf(6.2831853f * s->dob_cutoff_hz * s->dt_s, 0.0f, 1.0f);
    float raw_res = (in_swing && gate_open && meas_resist_torque_nm > 0.0f) ? meas_resist_torque_nm : 0.0f;
    s->dob_spasm_nm = (1.0f - alpha_dob) * s->dob_spasm_nm + alpha_dob * raw_res;

    if (in_swing && gate_open && meas_resist_torque_nm >= s->spasm_yield_torque_nm && fabsf(dq_knee_rad_s) < s->spasm_vel_thresh_rad_s) {
        s->stall_time_s += s->dt_s;
    } else {
        float d = s->stall_time_s - 2.0f * s->dt_s;
        s->stall_time_s = (d > 0.0f) ? d : 0.0f;
    }
    if (s->stall_time_s >= s->spasm_hold_time_s) {
        s->yield_latched = true;
    } else if (meas_resist_torque_nm < 0.45f * s->spasm_yield_torque_nm && r_sw > 0.25f) {
        s->yield_latched = false;
    }

    float th = 0.0f, tk = 0.0f, ta = 0.0f, tabd = 0.0f;
    if (shift_cue) {
        float sc = scs_smoothstep(s->preswing_block_bw, s->preswing_block_bw + 0.20f, r_sw);
        tabd = 18.0f + 22.0f * sc;
    } else if (in_swing && gate_open) {
        float err = s->target_clearance_m - h_toe;
        if (err < 0.0f) err = 0.0f;
        s->err_int = scs_clampf(s->err_int + err * s->dt_s, 0.0f, s->integral_limit);
        float dg = 1.0f + 0.85f * scs_smoothstep(s->drag_alarm_m + 0.015f, 0.0f, h_toe);
        float dob_ff = 0.65f * s->dob_spasm_nm;
        float win = sinf(3.14159265f * scs_clampf(swing_phase, 0.0f, 1.0f));
        th = win * (280.0f * err + 180.0f * s->err_int + 0.50f * dob_ff) * dg;
        tk = win * (320.0f * err + 210.0f * s->err_int + 0.55f * dob_ff) * dg;
        ta = win * (240.0f * err + 140.0f * s->err_int + 0.25f * dob_ff) * dg;
        if (s->yield_latched) {
            if (th > 0.22f * s->max_hip_boost_nm) th = 0.22f * s->max_hip_boost_nm;
            if (tk > 0.18f * s->max_knee_boost_nm) tk = 0.18f * s->max_knee_boost_nm;
            if (ta > 0.25f * s->max_ankle_df_boost_nm) ta = 0.25f * s->max_ankle_df_boost_nm;
            s->err_int *= 0.85f;
        }
    } else {
        s->err_int *= 0.96f;
    }

    float md = s->max_slew_nm_per_s * s->dt_s;
    o.toe_clearance_m = h_toe;
    o.spasm_dob_nm = s->dob_spasm_nm;
    o.preswing_gate_open = gate_open;
    o.weight_shift_cue = shift_cue;
    o.drag_detected = drag;
    o.spasm_yield_active = s->yield_latched;
    o.tau_hip_flex_boost_nm = scs_slew(&s->prev_hip, th, s->max_hip_boost_nm, md);
    o.tau_knee_flex_boost_nm = scs_slew(&s->prev_knee, tk, s->max_knee_boost_nm, md);
    o.tau_ankle_df_boost_nm = scs_slew(&s->prev_ankle_df, ta, s->max_ankle_df_boost_nm, md);
    o.tau_stance_abd_lift_nm = scs_slew(&s->prev_stance_abd, tabd, 45.0f, md);
    o.therapist_alarm = s->yield_latched || (drag && s->err_int > 0.03f);
    return o;
}

static inline float scs_sts_knee_torque_nm(
    float patient_mass_kg, float thigh_len_m, float shank_len_m,
    float ankle_height_m, float chair_height_m, float trunk_lean_deg,
    float crutch_unload_frac, float peak_accel_m_s2
) {
    if (!isfinite(patient_mass_kg) || !isfinite(chair_height_m) || !isfinite(trunk_lean_deg)) {
        return 0.0f;
    }
    float lean = scs_clampf(trunk_lean_deg, 5.0f, 45.0f) * 0.0174532925f;
    float crutch = scs_clampf(crutch_unload_frac, 0.0f, 0.35f);
    float dyn = 1.0f + (peak_accel_m_s2 > 0.0f ? peak_accel_m_s2 : 0.0f) / 9.81f;
    float fz = 0.5f * patient_mass_kg * 0.878f * (1.0f - crutch) * 9.81f * dyn;
    float dz = scs_clampf((shank_len_m + ankle_height_m) - chair_height_m, -0.08f, 0.14f);
    float r_knee = 0.34f * (thigh_len_m / 0.43f) + 0.30f * dz - 0.34f * sinf(lean);
    if (r_knee < 0.12f) r_knee = 0.12f;
    return fz * r_knee;
}

#ifdef __cplusplus
}
#endif
#endif
