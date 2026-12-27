/* Auto-generated zero-heap C99 Sensor Health Gate & POST Header (exo_12dof)
 * Sits directly between DMA/FDCAN/SPI/I2C RX buffers and EKF/DOB/MPC/HOCBF control.
 * Blocks stale, CRC-corrupted, out-of-range, frozen, gear-slip, & PWM-EMI samples.
 *
 * DISCLAIMER: Research & prototyping reference only. Requires accredited
 * IEC 60601-1 / 60601-1-2 / 80601-2-78 verification before human clinical use.
 */
#ifndef GAIT_SENSOR_HEALTH_GATE_H_
#define GAIT_SENSOR_HEALTH_GATE_H_

#include <stdint.h>

#define GAIT_SHG_EXPECTED_WHOAMI_MASK (255u)
#define GAIT_SHG_N_CELLS              (15u)
#define GAIT_SHG_CELL_MIN_MV          (2800u)
#define GAIT_SHG_CELL_MAX_MV          (3650u)
#define GAIT_SHG_STALE_LIMIT_US       (2000u)   /* >2 ms @ 1 kHz */
#define GAIT_SHG_CRC_LATCH_CNT        (3u)      /* 3 consecutive CRC fails */
#define GAIT_SHG_STUCK_LIMIT_CNT      (20u)     /* 20 ms identical bits */
#define GAIT_SHG_XCHECK_LIMIT_MRAD    (80)      /* ~4.6 deg dual-encoder diff */
#define GAIT_SHG_EMI_BURST_LIMIT      (5u)      /* max errors per 20 ms window */
#define GAIT_SHG_TEMP_MIN_DECI_C      (-200)    /* -20.0 C NTC open detect */
#define GAIT_SHG_TEMP_MAX_DECI_C      (1500)    /* +150.0 C NTC short detect */
#define GAIT_SHG_SKIN_LIMIT_DECI_C    (410)     /* +41.0 C IEC 60601-1 STO */

/* 6 Mandatory MCU Input-Stage Fault Flags */
#define GAIT_SHG_FAULT_NONE      (0u)
#define GAIT_SHG_FAULT_STALE     (1u << 0)
#define GAIT_SHG_FAULT_CRC       (1u << 1)
#define GAIT_SHG_FAULT_RANGE     (1u << 2)
#define GAIT_SHG_FAULT_STUCK     (1u << 3)
#define GAIT_SHG_FAULT_XCHECK    (1u << 4)
#define GAIT_SHG_FAULT_EMI_BURST (1u << 5)
#define GAIT_SHG_FAULT_SKIN_STO  (1u << 6)

typedef struct {
    int16_t last_valid_q_mrad;
    int16_t last_raw_q_mrad;
    int16_t min_rom_mrad;
    int16_t max_rom_mrad;
    uint16_t crc_streak;
    uint16_t stuck_streak;
    uint16_t emi_window_errs;
    uint16_t emi_window_ticks;
    uint32_t last_rx_us;
    uint32_t fault_mask;
    uint32_t blocked_samples;
} gait_shg_joint_state_t;

static inline uint32_t gait_shg_run_post(
    uint16_t who_am_i_ok_mask,
    const int16_t *init_temps_deci_c,
    uint16_t n_temps,
    const uint16_t *cell_mv,
    uint16_t n_cells,
    uint8_t sto_loopback_ok
) {
    uint32_t faults = GAIT_SHG_FAULT_NONE;
    uint16_t i;
    if ((who_am_i_ok_mask & GAIT_SHG_EXPECTED_WHOAMI_MASK) != GAIT_SHG_EXPECTED_WHOAMI_MASK) {
        faults |= GAIT_SHG_FAULT_CRC;
    }
    if (!sto_loopback_ok) {
        faults |= GAIT_SHG_FAULT_SKIN_STO;
    }
    for (i = 0u; i < n_temps; ++i) {
        if (init_temps_deci_c[i] < GAIT_SHG_TEMP_MIN_DECI_C || init_temps_deci_c[i] > GAIT_SHG_TEMP_MAX_DECI_C) {
            faults |= GAIT_SHG_FAULT_RANGE;
        }
    }
    for (i = 0u; i < n_cells; ++i) {
        if (cell_mv[i] < GAIT_SHG_CELL_MIN_MV || cell_mv[i] > GAIT_SHG_CELL_MAX_MV) {
            faults |= GAIT_SHG_FAULT_RANGE;
        }
    }
    return faults;
}

static inline uint8_t gait_shg_ingest_joint(
    gait_shg_joint_state_t *st,
    uint32_t now_us,
    int16_t raw_q_out_mrad,
    int16_t raw_q_motor_div_ratio_mrad,
    uint8_t crc_ok,
    uint8_t motion_active,
    uint8_t pwm_emi_err_pulse,
    int16_t *out_safe_q_mrad
) {
    uint32_t f = GAIT_SHG_FAULT_NONE;
    int32_t diff_xcheck;

    /* 1. Freshness / Watchdog */
    if (st->last_rx_us != 0u && (now_us - st->last_rx_us) > GAIT_SHG_STALE_LIMIT_US) {
        f |= GAIT_SHG_FAULT_STALE;
    }

    /* 2. CRC / Parity streak */
    if (!crc_ok) {
        if (st->crc_streak < 65535u) st->crc_streak++;
        if (st->crc_streak >= GAIT_SHG_CRC_LATCH_CNT) f |= GAIT_SHG_FAULT_CRC;
    } else {
        st->crc_streak = 0u;
    }

    /* 3. Physical ROM Range */
    if (raw_q_out_mrad < st->min_rom_mrad || raw_q_out_mrad > st->max_rom_mrad) {
        f |= GAIT_SHG_FAULT_RANGE;
    }

    /* 4. Frozen / Stuck Encoder during active motion */
    if (motion_active && raw_q_out_mrad == st->last_raw_q_mrad) {
        if (st->stuck_streak < 65535u) st->stuck_streak++;
        if (st->stuck_streak >= GAIT_SHG_STUCK_LIMIT_CNT) f |= GAIT_SHG_FAULT_STUCK;
    } else {
        st->stuck_streak = 0u;
    }
    st->last_raw_q_mrad = raw_q_out_mrad;

    /* 5. Dual-Encoder Cross-Check (Gear Slip / Coupling Failure) */
    diff_xcheck = (int32_t)raw_q_motor_div_ratio_mrad - (int32_t)raw_q_out_mrad;
    if (diff_xcheck < 0) diff_xcheck = -diff_xcheck;
    if (diff_xcheck > GAIT_SHG_XCHECK_LIMIT_MRAD) {
        f |= GAIT_SHG_FAULT_XCHECK;
    }

    /* 6. 20-40 kHz PWM EMI Burst Budget (rolling 20 ms window) */
    st->emi_window_ticks++;
    if (pwm_emi_err_pulse) {
        if (st->emi_window_errs < 65535u) st->emi_window_errs++;
    }
    if (st->emi_window_errs > GAIT_SHG_EMI_BURST_LIMIT) {
        f |= GAIT_SHG_FAULT_EMI_BURST;
    }
    if (st->emi_window_ticks >= 20u) {
        st->emi_window_ticks = 0u;
        st->emi_window_errs = 0u;
    }

    st->fault_mask = f;
    if (f == GAIT_SHG_FAULT_NONE && crc_ok) {
        st->last_valid_q_mrad = raw_q_out_mrad;
        st->last_rx_us = now_us;
        *out_safe_q_mrad = raw_q_out_mrad;
        return 1u;
    }

    /* Reject corrupted sample: hold last sanitized angle & increment block count.
     * Refresh watchdog timestamp only when a clean, uncorrupted packet arrives so
     * firmware recovers cleanly after a transient STALE gap. */
    if (crc_ok && (f & ~GAIT_SHG_FAULT_STALE) == GAIT_SHG_FAULT_NONE) {
        st->last_rx_us = now_us;
    }
    st->blocked_samples++;
    *out_safe_q_mrad = st->last_valid_q_mrad;
    return 0u;
}

static inline uint32_t gait_shg_ingest_temp(
    int16_t raw_deci_c,
    uint8_t is_skin_probe,
    int16_t last_valid_deci_c,
    int16_t *out_safe_deci_c
) {
    if (raw_deci_c < GAIT_SHG_TEMP_MIN_DECI_C || raw_deci_c > GAIT_SHG_TEMP_MAX_DECI_C) {
        *out_safe_deci_c = last_valid_deci_c;
        return GAIT_SHG_FAULT_RANGE;
    }
    *out_safe_deci_c = raw_deci_c;
    if (is_skin_probe && raw_deci_c > GAIT_SHG_SKIN_LIMIT_DECI_C) {
        return GAIT_SHG_FAULT_SKIN_STO;
    }
    return GAIT_SHG_FAULT_NONE;
}

#endif /* GAIT_SENSOR_HEALTH_GATE_H_ */
