#ifndef THERMAL_DERATING_GUARD_H
#define THERMAL_DERATING_GUARD_H
#include <math.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float tj_start_c, tj_max_c;
    float tw_start_c, tw_max_c;
    float tskin_start_c, tskin_max_c;
    float stall_vel_rad_s;
    float stall_tau_ratio;
    float stall_trip_s;
    float dt_s;
    float stall_timer_s;
    bool stall_latched;
} ThermalGuardState;

typedef struct {
    float derate_scale;
    bool derating_active;
    bool stall_fault;
    bool overtemp_shutdown;
    bool nan_fault;
} ThermalGuardOutput;

static inline float tdg_clamp01(float v) {
    if (!isfinite(v)) return 0.0f;
    return (v < 0.0f) ? 0.0f : ((v > 1.0f) ? 1.0f : v);
}

static inline ThermalGuardOutput tdg_step(
    ThermalGuardState *s,
    float t_j_c, float t_winding_c, float t_skin_c,
    float omega_rad_s, float tau_cmd_nm, float tau_peak_nm
) {
    ThermalGuardOutput o = {0.0f, false, false, false, false};
    if (!isfinite(t_j_c) || !isfinite(t_winding_c) || !isfinite(t_skin_c) ||
        !isfinite(omega_rad_s) || !isfinite(tau_cmd_nm) || !isfinite(tau_peak_nm) || tau_peak_nm <= 0.0f) {
        o.nan_fault = true;
        o.overtemp_shutdown = true;
        return o;
    }
    if (fabsf(omega_rad_s) < s->stall_vel_rad_s && fabsf(tau_cmd_nm) >= s->stall_tau_ratio * tau_peak_nm) {
        s->stall_timer_s += s->dt_s;
    } else {
        float d = s->stall_timer_s - 2.0f * s->dt_s;
        s->stall_timer_s = (d > 0.0f) ? d : 0.0f;
    }
    if (s->stall_timer_s >= s->stall_trip_s) {
        s->stall_latched = true;
    }
    if (s->stall_latched || t_j_c >= s->tj_max_c || t_winding_c >= s->tw_max_c || t_skin_c >= s->tskin_max_c) {
        o.stall_fault = s->stall_latched;
        o.overtemp_shutdown = (t_j_c >= s->tj_max_c || t_winding_c >= s->tw_max_c || t_skin_c >= s->tskin_max_c);
        o.derate_scale = 0.08f;
        o.derating_active = true;
        return o;
    }
    float d = 1.0f;
    if (t_j_c > s->tj_start_c) {
        float r = tdg_clamp01(1.0f - (t_j_c - s->tj_start_c) / (s->tj_max_c - s->tj_start_c));
        if (r < d) d = r;
    }
    if (t_winding_c > s->tw_start_c) {
        float r = tdg_clamp01(1.0f - (t_winding_c - s->tw_start_c) / (s->tw_max_c - s->tw_start_c));
        if (r < d) d = r;
    }
    if (t_skin_c > s->tskin_start_c) {
        float r = tdg_clamp01(1.0f - (t_skin_c - s->tskin_start_c) / (s->tskin_max_c - s->tskin_start_c));
        if (r < d) d = r;
    }
    o.derate_scale = (d < 0.15f && d > 0.0f) ? 0.15f : d;
    o.derating_active = (o.derate_scale < 0.999f);
    return o;
}

#ifdef __cplusplus
}
#endif
#endif
