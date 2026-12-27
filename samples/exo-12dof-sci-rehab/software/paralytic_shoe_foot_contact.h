#ifndef EXO_PARALYTIC_SHOE_FOOT_CONTACT_H
#define EXO_PARALYTIC_SHOE_FOOT_CONTACT_H

/*
 * Zero-Heap C99 Paralytic Shoe-On-Robot Foot-Contact Fusion (FootGRF-4L / STM32H7)
 *
 * Clean-room original algorithm mirroring AnkleFootTripleFusion(paralytic_shoe_mode=True)
 * for under-deck 4-point shear-beam load cells (HEEL_MED, HEEL_LAT, TOE_MED, TOE_LAT)
 * beneath a flush coplanar shoe cradle with cam-ratchet ladder strap and an in-shoe
 * heel-cup seated pressure sensor.
 *
 * Solves 5 paralytic shoe-on-robot failure modes:
 *   1. Lifted-foot Auto-Tare (cancels shoe weight + cam-ratchet strap clamping preload).
 *   2. BWS / Crutch bilateral relative load-share ratio (F_side / (F_L + F_R)).
 *   3. EVA midsole & slow-gait tolerant IMU/ZUPT shock bonus (> 11.2 m/s^2).
 *   4. Flat / toe-first paralytic phase classifier with bilateral weight-shift
 *      PRE_SWING_TOE_OFF trigger (works even when ankle angular velocity qd == 0).
 *   5. In-shoe heel-lift warning (heel_cup_seated_kpa < 1.5 kPa).
 *
 * DISCLAIMER: Research and prototyping reference only. Requires physical sensor
 * calibration, dynamometer bench testing, ISO 14971 risk management, and accredited
 * IEC 60601-1 / IEC 80601-2-78 verification before human clinical use.
 */

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PFOOT_GRAVITY_MPS2        9.81f
#define PFOOT_TARE_CAP_FRAC       0.15f
#define PFOOT_EFF_BW_MIN_FRAC     0.28f
#define PFOOT_HEEL_LIFT_MIN_KPA   1.50f
#define PFOOT_DISAGREE_FRAMES     5u

typedef enum {
    PFOOT_PHASE_SWING             = 0,
    PFOOT_PHASE_HEEL_STRIKE       = 1,
    PFOOT_PHASE_FLAT_FOOT         = 2,
    PFOOT_PHASE_HEEL_OFF          = 3,
    PFOOT_PHASE_PRE_SWING_TOE_OFF = 4
} ParalyticFootPhase;

enum {
    PFOOT_FAULT_NONE       = 0u,
    PFOOT_FAULT_FSR        = (1u << 0),
    PFOOT_FAULT_IMU        = (1u << 1),
    PFOOT_FAULT_MOTOR      = (1u << 2),
    PFOOT_WARN_HEEL_LIFT   = (1u << 3)
};

typedef struct {
    float body_mass_kg;
    float weight_n;
    float x_heel_m;
    float x_toe_m;
    float y_half_m;
    float foot_inertia_kgm2;
    float ankle_damping_nms_rad;

    float tare_sum[4];
    float tare_offset[4];
    uint32_t tare_count;
    uint8_t tare_applied;

    uint8_t fsr_in_contact;
    uint8_t fused_in_contact;
    uint32_t fault_counts[3]; /* 0:fsr, 1:imu, 2:motor */
    uint32_t fault_mask;
} ParalyticFootCtx;

typedef struct {
    float heel_med_n;
    float heel_lat_n;
    float toe_med_n;
    float toe_lat_n;
    float contralateral_grf_n;
    float heel_cup_seated_kpa;
    float foot_gyro_y_rad_s;
    float foot_accel_z_mps2;
    float ankle_q_rad;
    float ankle_qd_rad_s;
    float ankle_qdd_rad_s2;
    float motor_iq_a;
    float kt_nm_a;
    float gear_ratio;
    float toe_height_m;
} ParalyticFootInput;

typedef struct {
    uint8_t in_contact;
    uint8_t in_shoe_heel_lift_warn;
    uint8_t degraded_2of3;
    ParalyticFootPhase phase;
    uint32_t fault_mask;
    float p_fused;
    float p_fsr;
    float p_imu;
    float p_motor;
    float total_grf_n;
    float eff_bw_n;
    float load_share;
    float x_cop_m;
    float cop_norm_0_1;
    float heel_share;
    float toe_share;
    float tau_ext_obs_nm;
    float est_ankle_moment_nm;
    float ankle_mech_power_w;
    float mtc_mm;
    uint8_t foot_drop_trip_risk;
} ParalyticFootOutput;

static inline float pfoot_clampf(float x, float lo, float hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

static inline void paralytic_foot_init(
    ParalyticFootCtx *ctx,
    float body_mass_kg,
    float foot_len_m,
    float foot_width_m
) {
    uint32_t i;
    ctx->body_mass_kg = (body_mass_kg > 1.0f) ? body_mass_kg : 55.0f;
    ctx->weight_n = ctx->body_mass_kg * PFOOT_GRAVITY_MPS2;
    ctx->x_heel_m = -0.25f * foot_len_m;
    ctx->x_toe_m = 0.75f * foot_len_m;
    ctx->y_half_m = 0.45f * foot_width_m;
    ctx->foot_inertia_kgm2 = 0.012f;
    ctx->ankle_damping_nms_rad = 0.15f;
    for (i = 0u; i < 4u; ++i) {
        ctx->tare_sum[i] = 0.0f;
        ctx->tare_offset[i] = 0.0f;
    }
    ctx->tare_count = 0u;
    ctx->tare_applied = 0u;
    ctx->fsr_in_contact = 0u;
    ctx->fused_in_contact = 0u;
    for (i = 0u; i < 3u; ++i) {
        ctx->fault_counts[i] = 0u;
    }
    ctx->fault_mask = PFOOT_FAULT_NONE;
}

static inline void paralytic_foot_tare_sample(
    ParalyticFootCtx *ctx,
    float hm,
    float hl,
    float tm,
    float tl
) {
    float max_f = 3.0f * ctx->weight_n;
    if (isfinite(hm) && isfinite(hl) && isfinite(tm) && isfinite(tl) &&
        hm >= -2.0f && hm <= max_f &&
        hl >= -2.0f && hl <= max_f &&
        tm >= -2.0f && tm <= max_f &&
        tl >= -2.0f && tl <= max_f) {
        ctx->tare_sum[0] += (hm > 0.0f) ? hm : 0.0f;
        ctx->tare_sum[1] += (hl > 0.0f) ? hl : 0.0f;
        ctx->tare_sum[2] += (tm > 0.0f) ? tm : 0.0f;
        ctx->tare_sum[3] += (tl > 0.0f) ? tl : 0.0f;
        ctx->tare_count += 1u;
    }
}

static inline void paralytic_foot_tare_finalize(ParalyticFootCtx *ctx) {
    uint32_t i;
    float cap_n = PFOOT_TARE_CAP_FRAC * ctx->weight_n;
    if (ctx->tare_count > 0u) {
        for (i = 0u; i < 4u; ++i) {
            float avg = ctx->tare_sum[i] / (float)ctx->tare_count;
            ctx->tare_offset[i] = (avg < cap_n) ? avg : cap_n;
        }
        ctx->tare_applied = 1u;
    }
}

static inline void paralytic_foot_step(
    ParalyticFootCtx *ctx,
    const ParalyticFootInput *in,
    ParalyticFootOutput *out
) {
    float max_f = 3.0f * ctx->weight_n;
    uint8_t fsr_valid = (uint8_t)(
        isfinite(in->heel_med_n) && in->heel_med_n >= -2.0f && in->heel_med_n <= max_f &&
        isfinite(in->heel_lat_n) && in->heel_lat_n >= -2.0f && in->heel_lat_n <= max_f &&
        isfinite(in->toe_med_n) && in->toe_med_n >= -2.0f && in->toe_med_n <= max_f &&
        isfinite(in->toe_lat_n) && in->toe_lat_n >= -2.0f && in->toe_lat_n <= max_f
    );
    uint8_t imu_valid = (uint8_t)(
        isfinite(in->foot_gyro_y_rad_s) &&
        isfinite(in->foot_accel_z_mps2) &&
        isfinite(in->toe_height_m) &&
        isfinite(in->ankle_qd_rad_s)
    );
    uint8_t motor_valid = (uint8_t)(
        isfinite(in->motor_iq_a) &&
        isfinite(in->ankle_qd_rad_s) &&
        isfinite(in->ankle_qdd_rad_s2)
    );

    float t0 = ctx->tare_applied ? ctx->tare_offset[0] : 0.0f;
    float t1 = ctx->tare_applied ? ctx->tare_offset[1] : 0.0f;
    float t2 = ctx->tare_applied ? ctx->tare_offset[2] : 0.0f;
    float t3 = ctx->tare_applied ? ctx->tare_offset[3] : 0.0f;
    float contra = (isfinite(in->contralateral_grf_n) && in->contralateral_grf_n > 0.0f)
        ? in->contralateral_grf_n
        : 0.0f;
    float heel_kpa = isfinite(in->heel_cup_seated_kpa) ? in->heel_cup_seated_kpa : 0.0f;

    float total_grf = 0.0f;
    float eff_bw_n = ctx->weight_n;
    float load_share = 0.0f;
    float x_cop = 0.0f;
    float heel_share = 0.0f;
    float toe_share = 0.0f;
    float cop_norm = 0.5f;
    float p_fsr = 0.5f;

    if (fsr_valid != 0u) {
        float hm = (in->heel_med_n - t0 > 0.0f) ? (in->heel_med_n - t0) : 0.0f;
        float hl = (in->heel_lat_n - t1 > 0.0f) ? (in->heel_lat_n - t1) : 0.0f;
        float tm = (in->toe_med_n - t2 > 0.0f) ? (in->toe_med_n - t2) : 0.0f;
        float tl = (in->toe_lat_n - t3 > 0.0f) ? (in->toe_lat_n - t3) : 0.0f;
        float bilat_sum;
        total_grf = hm + hl + tm + tl;
        bilat_sum = total_grf + contra;
        eff_bw_n = PFOOT_EFF_BW_MIN_FRAC * ctx->weight_n;
        if (bilat_sum > eff_bw_n) {
            eff_bw_n = bilat_sum;
        }
        if (bilat_sum > 5.0f) {
            load_share = total_grf / bilat_sum;
        } else {
            load_share = (total_grf > 5.0f) ? 1.0f : 0.0f;
        }

        if (ctx->fsr_in_contact != 0u) {
            if (total_grf < 0.04f * eff_bw_n) {
                ctx->fsr_in_contact = 0u;
            }
        } else {
            if (total_grf > 0.08f * eff_bw_n) {
                ctx->fsr_in_contact = 1u;
            }
        }
        p_fsr = pfoot_clampf(total_grf / (0.18f * eff_bw_n), 0.0f, 1.0f);
        if (total_grf > 5.0f) {
            float span = ctx->x_toe_m - ctx->x_heel_m;
            if (span < 1e-6f) span = 1e-6f;
            x_cop = ((hm + hl) * ctx->x_heel_m + (tm + tl) * ctx->x_toe_m) / total_grf;
            heel_share = (hm + hl) / total_grf;
            toe_share = (tm + tl) / total_grf;
            cop_norm = pfoot_clampf((x_cop - ctx->x_heel_m) / span, 0.0f, 1.0f);
        }
    } else {
        ctx->fault_mask |= PFOOT_FAULT_FSR;
    }

    float p_imu = 0.5f;
    if (imu_valid != 0u) {
        float zupt_s = pfoot_clampf(1.0f - fmaxf(0.0f, fabsf(in->foot_gyro_y_rad_s) - 0.35f) / 1.2f, 0.0f, 1.0f);
        float h_s = pfoot_clampf(1.0f - fmaxf(0.0f, in->toe_height_m - 0.015f) / 0.035f, 0.0f, 1.0f);
        float shock = (in->foot_accel_z_mps2 > 11.2f) ? 0.15f : 0.0f;
        p_imu = pfoot_clampf(h_s * (0.40f + 0.60f * zupt_s) + shock, 0.0f, 1.0f);
    } else {
        ctx->fault_mask |= PFOOT_FAULT_IMU;
    }

    float tau_ext = 0.0f;
    float p_motor = 0.5f;
    if (motor_valid != 0u) {
        float tau_motor = in->kt_nm_a * in->gear_ratio * in->motor_iq_a;
        float tau_int = ctx->foot_inertia_kgm2 * in->ankle_qdd_rad_s2 + ctx->ankle_damping_nms_rad * in->ankle_qd_rad_s;
        tau_ext = tau_motor - tau_int;
        p_motor = pfoot_clampf((fabsf(tau_ext) - 6.0f) / 12.0f, 0.0f, 1.0f);
    } else {
        ctx->fault_mask |= PFOOT_FAULT_MOTOR;
    }

    if (fsr_valid != 0u && imu_valid != 0u && motor_valid != 0u) {
        float probs[3] = { p_fsr, p_imu, p_motor };
        uint32_t ch;
        for (ch = 0u; ch < 3u; ++ch) {
            float o0 = probs[(ch + 1u) % 3u];
            float o1 = probs[(ch + 2u) % 3u];
            if (fabsf(o0 - o1) < 0.30f && fabsf(probs[ch] - 0.5f * (o0 + o1)) > 0.60f) {
                ctx->fault_counts[ch] += 1u;
                if (ctx->fault_counts[ch] >= PFOOT_DISAGREE_FRAMES) {
                    ctx->fault_mask |= (1u << ch);
                }
            } else {
                ctx->fault_counts[ch] = 0u;
            }
        }
    }

    float w_fsr = ((ctx->fault_mask & PFOOT_FAULT_FSR) != 0u) ? 0.0f : 0.50f;
    float w_imu = ((ctx->fault_mask & PFOOT_FAULT_IMU) != 0u) ? 0.0f : 0.25f;
    float w_mot = ((ctx->fault_mask & PFOOT_FAULT_MOTOR) != 0u) ? 0.0f : 0.25f;
    float w_sum = w_fsr + w_imu + w_mot;
    float p_fused = (w_sum > 1e-6f)
        ? ((w_fsr * p_fsr + w_imu * p_imu + w_mot * p_motor) / w_sum)
        : 0.5f;

    if (ctx->fused_in_contact != 0u) {
        if (p_fused < 0.38f) {
            ctx->fused_in_contact = 0u;
        }
    } else {
        if (p_fused > 0.58f) {
            ctx->fused_in_contact = 1u;
        }
    }

    uint8_t fsr_healthy = (uint8_t)((ctx->fault_mask & PFOOT_FAULT_FSR) == 0u);
    ParalyticFootPhase phase = PFOOT_PHASE_SWING;
    if (ctx->fused_in_contact == 0u) {
        phase = PFOOT_PHASE_SWING;
    } else if (fsr_healthy != 0u && total_grf > 5.0f) {
        uint8_t bilat_shift_to = (uint8_t)((contra > 0.25f * eff_bw_n) && (load_share <= 0.36f));
        if ((toe_share >= 0.65f && in->ankle_qd_rad_s < -0.45f) || bilat_shift_to != 0u) {
            phase = PFOOT_PHASE_PRE_SWING_TOE_OFF;
        } else if ((toe_share >= 0.60f && cop_norm >= 0.60f) || (load_share <= 0.48f && toe_share >= 0.58f)) {
            phase = PFOOT_PHASE_HEEL_OFF;
        } else if (heel_share >= 0.60f) {
            phase = PFOOT_PHASE_HEEL_STRIKE;
        } else {
            phase = PFOOT_PHASE_FLAT_FOOT;
        }
    } else {
        if (in->foot_accel_z_mps2 > 11.2f) {
            phase = PFOOT_PHASE_HEEL_STRIKE;
        } else if ((in->ankle_qd_rad_s < -0.45f && fabsf(tau_ext) > 3.5f) ||
                   (contra > 0.25f * eff_bw_n && load_share <= 0.36f)) {
            phase = PFOOT_PHASE_PRE_SWING_TOE_OFF;
        } else if (in->ankle_q_rad > 0.08f) {
            phase = PFOOT_PHASE_HEEL_OFF;
        } else {
            phase = PFOOT_PHASE_FLAT_FOOT;
        }
    }

    uint8_t heel_lift_warn = (uint8_t)(heel_kpa < PFOOT_HEEL_LIFT_MIN_KPA);
    if (heel_lift_warn != 0u) {
        ctx->fault_mask |= PFOOT_WARN_HEEL_LIFT;
    } else {
        ctx->fault_mask &= ~PFOOT_WARN_HEEL_LIFT;
    }

    float est_moment = (fsr_healthy != 0u && total_grf > 5.0f) ? (total_grf * x_cop) : tau_ext;
    float qd_safe = isfinite(in->ankle_qd_rad_s) ? in->ankle_qd_rad_s : 0.0f;
    float mtc_mm = isfinite(in->toe_height_m) ? fmaxf(0.0f, in->toe_height_m) * 1000.0f : 0.0f;

    out->in_contact = ctx->fused_in_contact;
    out->in_shoe_heel_lift_warn = heel_lift_warn;
    out->degraded_2of3 = (uint8_t)((ctx->fault_mask & (PFOOT_FAULT_FSR | PFOOT_FAULT_IMU | PFOOT_FAULT_MOTOR)) != 0u);
    out->phase = phase;
    out->fault_mask = ctx->fault_mask;
    out->p_fused = p_fused;
    out->p_fsr = p_fsr;
    out->p_imu = p_imu;
    out->p_motor = p_motor;
    out->total_grf_n = total_grf;
    out->eff_bw_n = eff_bw_n;
    out->load_share = load_share;
    out->x_cop_m = x_cop;
    out->cop_norm_0_1 = cop_norm;
    out->heel_share = heel_share;
    out->toe_share = toe_share;
    out->tau_ext_obs_nm = tau_ext;
    out->est_ankle_moment_nm = est_moment;
    out->ankle_mech_power_w = est_moment * qd_safe;
    out->mtc_mm = mtc_mm;
    out->foot_drop_trip_risk = (uint8_t)((phase == PFOOT_PHASE_SWING) && (mtc_mm < 15.0f));
}

#ifdef __cplusplus
}
#endif

#endif /* EXO_PARALYTIC_SHOE_FOOT_CONTACT_H */
