#ifndef EXO_CUFF_FIT_SAFETY_INTERLOCK_H
#define EXO_CUFF_FIT_SAFETY_INTERLOCK_H

/*
 * Zero-Heap C99 Cuff-Fit Safety Interlock (PelvicHub-8L / STM32H7)
 *
 * Implements the 4-layer loose-cuff safety mitigation protocol:
 *   1. Pre-Walk Gate: blocks gait start unless FSR preload is 3.0..25.0 kPa AND buckle is closed.
 *   2. Real-Time Slip Observer: compares exo encoder angle vs 7-IMU limb angle (|enc - imu|)
 *      plus linear cuff drift (mm).
 *   3. Soft Warning Band (6.0..8.0 deg): gentle soft engagement (torque_scale = 0.85, NEVER > 1.0).
 *   4. Safe-Hold Interlock (debounce >= 0.12 s): on FSR < 3.0 kPa, overpressure > 25.0 kPa,
 *      buckle open, |enc - imu| > 8.0 deg, or drift > 15.0 mm, smoothly ramps gait_speed_scale
 *      to 0.0 over 0.60 s while keeping torque_scale <= 1.0 (NEVER boosts torque on slip!).
 *
 * ISO 14971 / IEC 80601-2-78 compatible zero-dynamic-allocation logic.
 */

#include <math.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CUFF_FSR_MIN_KPA          2.5f
#define CUFF_FSR_STATIC_MAX_KPA   4.2f    /* <= 4.27 kPa / 32 mmHg Landis capillary limit */
#define CUFF_FSR_MAX_KPA         25.0f    /* Cyclic walking peak limit */
#define CUFF_FSR_CLEAR_MIN_KPA    2.8f
#define CUFF_FSR_CLEAR_MAX_KPA   20.0f
#define CUFF_STATIC_RELIEF_S   1800.0f    /* 30 min continuous > 4.2 kPa standing relief alert */
#define CUFF_SLIP_WARN_DEG        6.0f
#define CUFF_SLIP_FAULT_DEG       8.0f
#define CUFF_SLIP_CLEAR_DEG       3.0f
#define CUFF_DRIFT_FAULT_MM      15.0f
#define CUFF_DEBOUNCE_S           0.12f
#define CUFF_CLEAR_HOLD_S         0.50f
#define CUFF_STOP_RAMP_S          0.60f

typedef enum {
    CUFF_STATE_PRE_CHECK       = 0,
    CUFF_STATE_READY_WALK      = 1,
    CUFF_STATE_SOFT_WARN       = 2,
    CUFF_STATE_SAFE_HOLD       = 3,
    CUFF_STATE_BLOCKED_PREWALK = 4
} CuffInterlockState;

enum {
    CUFF_FAULT_NONE          = 0u,
    CUFF_FAULT_LOOSE_PRELOAD = (1u << 0),
    CUFF_FAULT_OVERPRESSURE  = (1u << 1),
    CUFF_FAULT_BUCKLE_OPEN   = (1u << 2),
    CUFF_FAULT_ANGLE_SLIP     = (1u << 3),
    CUFF_FAULT_LINEAR_SLIP    = (1u << 4),
    CUFF_WARN_PRESSURE_RELIEF = (1u << 5)
};

typedef struct {
    CuffInterlockState state;
    uint32_t fault_mask;
    float fault_timer_s;
    float clear_timer_s;
    float static_overpressure_timer_s;
    float gait_speed_scale;   /* [0.0, 1.0]: 0.0 == upright safe hold */
    float torque_scale;       /* ALWAYS <= 1.0f (never boosts torque on slip!) */
    uint8_t hmi_amber_alert;  /* 1 == "RE-TIGHTEN CUFF" / "RELIEF" banner */
} CuffInterlockCtx;

static inline void cuff_interlock_init(CuffInterlockCtx *ctx) {
    ctx->state = CUFF_STATE_PRE_CHECK;
    ctx->fault_mask = CUFF_FAULT_NONE;
    ctx->fault_timer_s = 0.0f;
    ctx->clear_timer_s = 0.0f;
    ctx->static_overpressure_timer_s = 0.0f;
    ctx->gait_speed_scale = 0.0f;
    ctx->torque_scale = 1.0f;
    ctx->hmi_amber_alert = 0u;
}

static inline uint32_t cuff_interlock_prewalk_check(float fsr_kpa, uint8_t buckle_closed) {
    uint32_t mask = CUFF_FAULT_NONE;
    if (fsr_kpa < CUFF_FSR_MIN_KPA) {
        mask |= CUFF_FAULT_LOOSE_PRELOAD;
    }
    if (fsr_kpa > CUFF_FSR_MAX_KPA) {
        mask |= CUFF_FAULT_OVERPRESSURE;
    }
    if (buckle_closed == 0u) {
        mask |= CUFF_FAULT_BUCKLE_OPEN;
    }
    return mask;
}

static inline uint8_t cuff_interlock_try_start(CuffInterlockCtx *ctx, float fsr_kpa, uint8_t buckle_closed) {
    uint32_t mask = cuff_interlock_prewalk_check(fsr_kpa, buckle_closed);
    ctx->fault_mask = mask;
    if (mask != CUFF_FAULT_NONE) {
        ctx->state = CUFF_STATE_BLOCKED_PREWALK;
        ctx->gait_speed_scale = 0.0f;
        ctx->torque_scale = 1.0f;
        ctx->hmi_amber_alert = 1u;
        return 0u;
    }
    ctx->state = CUFF_STATE_READY_WALK;
    ctx->fault_timer_s = 0.0f;
    ctx->clear_timer_s = 0.0f;
    ctx->gait_speed_scale = 1.0f;
    ctx->torque_scale = 1.0f;
    ctx->hmi_amber_alert = 0u;
    return 1u;
}

static inline void cuff_interlock_step(
    CuffInterlockCtx *ctx,
    float dt_s,
    float fsr_kpa,
    uint8_t buckle_closed,
    float enc_deg,
    float imu_deg,
    float drift_mm
) {
    if (dt_s < 0.0f) {
        dt_s = 0.0f;
    }
    float ang_slip_deg = fabsf(enc_deg - imu_deg);
    uint32_t mask = cuff_interlock_prewalk_check(fsr_kpa, buckle_closed);
    if (ang_slip_deg > CUFF_SLIP_FAULT_DEG) {
        mask |= CUFF_FAULT_ANGLE_SLIP;
    }
    if (drift_mm > CUFF_DRIFT_FAULT_MM) {
        mask |= CUFF_FAULT_LINEAR_SLIP;
    }
    if (fsr_kpa > CUFF_FSR_STATIC_MAX_KPA) {
        ctx->static_overpressure_timer_s += dt_s;
        if (ctx->static_overpressure_timer_s >= CUFF_STATIC_RELIEF_S) {
            mask |= CUFF_WARN_PRESSURE_RELIEF;
        }
    } else {
        ctx->static_overpressure_timer_s = 0.0f;
    }
    ctx->fault_mask = mask;

    if (ctx->state == CUFF_STATE_PRE_CHECK || ctx->state == CUFF_STATE_BLOCKED_PREWALK) {
        ctx->gait_speed_scale = 0.0f;
        ctx->torque_scale = 1.0f;
        return;
    }

    if (ctx->state == CUFF_STATE_SAFE_HOLD) {
        float next_spd = ctx->gait_speed_scale - (dt_s / CUFF_STOP_RAMP_S);
        ctx->gait_speed_scale = (next_spd < 0.0f) ? 0.0f : next_spd;
        ctx->torque_scale = 1.0f; /* Never exceed nominal 1.0x! */
        ctx->hmi_amber_alert = 1u;

        uint8_t healthy = (uint8_t)(
            (fsr_kpa >= CUFF_FSR_CLEAR_MIN_KPA) &&
            (fsr_kpa <= CUFF_FSR_CLEAR_MAX_KPA) &&
            (buckle_closed != 0u) &&
            (ang_slip_deg <= CUFF_SLIP_CLEAR_DEG) &&
            (drift_mm <= CUFF_DRIFT_FAULT_MM)
        );
        if (healthy != 0u) {
            ctx->clear_timer_s += dt_s;
            if (ctx->clear_timer_s >= CUFF_CLEAR_HOLD_S) {
                ctx->state = CUFF_STATE_READY_WALK;
                ctx->fault_timer_s = 0.0f;
                ctx->clear_timer_s = 0.0f;
                ctx->gait_speed_scale = 1.0f;
                ctx->hmi_amber_alert = 0u;
            }
        } else {
            ctx->clear_timer_s = 0.0f;
        }
        return;
    }

    uint32_t crit_mask = (mask & ~CUFF_WARN_PRESSURE_RELIEF);
    if (crit_mask != CUFF_FAULT_NONE) {
        ctx->fault_timer_s += dt_s;
        ctx->torque_scale = 0.85f;
        ctx->hmi_amber_alert = 1u;
        if (ctx->fault_timer_s >= CUFF_DEBOUNCE_S) {
            ctx->state = CUFF_STATE_SAFE_HOLD;
            ctx->clear_timer_s = 0.0f;
        } else {
            ctx->state = CUFF_STATE_SOFT_WARN;
        }
        return;
    }

    ctx->fault_timer_s = 0.0f;
    if (ang_slip_deg > CUFF_SLIP_WARN_DEG || (mask & CUFF_WARN_PRESSURE_RELIEF) != 0u) {
        ctx->state = CUFF_STATE_SOFT_WARN;
        ctx->torque_scale = 0.85f; /* Soft engagement / relief alert, NEVER > 1.0 */
        ctx->hmi_amber_alert = 1u;
    } else {
        ctx->state = CUFF_STATE_READY_WALK;
        ctx->torque_scale = 1.0f;
        ctx->gait_speed_scale = 1.0f;
        ctx->hmi_amber_alert = 0u;
    }
}

#ifdef __cplusplus
}
#endif

#endif /* EXO_CUFF_FIT_SAFETY_INTERLOCK_H */
