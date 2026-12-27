#ifndef GAIT_WIRELESS_SAFETY_BRIDGE_H
#define GAIT_WIRELESS_SAFETY_BRIDGE_H

/* Auto-generated zero-heap C99 safety bridge between wireless SoC (NRF54L15)
 * and real-time gait controller MCU (STM32G474 / C2000).
 * Profile: lightweight_hip_qdd | SCI safe-hold on BLE disconnect: 0
 * Pure Layer-2 boundary: NO raw torque commands allowed over BLE/Wi-Fi.
 */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define GAIT_BLE_SYNC0            0xA5U
#define GAIT_BLE_SYNC1            0x5AU
#define GAIT_BLE_MAX_ASSIST_PCT   100U
#define GAIT_BLE_HB_TIMEOUT_MS    1500U
#define GAIT_BLE_SCI_SAFE_HOLD    0U

typedef enum {
    GAIT_MODE_STAND        = 0U,
    GAIT_MODE_LEVEL_WALK   = 1U,
    GAIT_MODE_STAIR_ASCENT = 2U,
    GAIT_MODE_STAIR_DESC   = 3U,
    GAIT_MODE_EXERCISE     = 4U,
    GAIT_MODE_SAFE_HOLD    = 5U
} gait_ble_mode_t;

typedef struct {
    uint8_t  sync0;
    uint8_t  sync1;
    uint8_t  seq;
    uint8_t  mode_req;
    uint8_t  assist_pct;
    uint8_t  reserved;
    uint16_t crc16_ccitt;
} gait_ble_frame_t;

typedef struct {
    gait_ble_mode_t active_mode;
    uint8_t         assist_pct;
    uint32_t        last_hb_ms;
    uint8_t         last_seq;
    uint8_t         link_alive;
} gait_ble_bridge_state_t;

static inline uint16_t gait_ble_crc16_ccitt(const uint8_t *data, uint32_t len) {
    uint16_t crc = 0xFFFFU;
    uint32_t i = 0U;
    for (i = 0U; i < len; ++i) {
        uint8_t b = 0U;
        crc ^= (uint16_t)((uint16_t)data[i] << 8U);
        for (b = 0U; b < 8U; ++b) {
            if ((crc & 0x8000U) != 0U) {
                crc = (uint16_t)((crc << 1U) ^ 0x1021U);
            } else {
                crc = (uint16_t)(crc << 1U);
            }
        }
    }
    return crc;
}

static inline int gait_ble_apply_frame(
    gait_ble_bridge_state_t *st,
    const gait_ble_frame_t  *fr,
    uint32_t                 now_ms,
    uint8_t                  is_standing,
    uint8_t                  estop_active
) {
    uint8_t payload[6];
    uint16_t calc_crc = 0U;
    uint8_t clamped_assist = 0U;

    if (st == (gait_ble_bridge_state_t *)0 || fr == (const gait_ble_frame_t *)0) {
        return -1;
    }
    if (estop_active != 0U) {
        /* Hardware E-Stop overrides every wireless command immediately. */
        st->assist_pct = 0U;
        st->active_mode = GAIT_MODE_SAFE_HOLD;
        return -2;
    }
    if (fr->sync0 != GAIT_BLE_SYNC0 || fr->sync1 != GAIT_BLE_SYNC1) {
        return -3;
    }
    payload[0] = fr->sync0;
    payload[1] = fr->sync1;
    payload[2] = fr->seq;
    payload[3] = fr->mode_req;
    payload[4] = fr->assist_pct;
    payload[5] = fr->reserved;
    calc_crc = gait_ble_crc16_ccitt(payload, 6U);
    if (calc_crc != fr->crc16_ccitt) {
        return -4;
    }

    clamped_assist = (fr->assist_pct > GAIT_BLE_MAX_ASSIST_PCT) ? GAIT_BLE_MAX_ASSIST_PCT : fr->assist_pct;
    st->assist_pct = clamped_assist;
    st->last_hb_ms = now_ms;
    st->last_seq = fr->seq;
    st->link_alive = 1U;

    /* Standing-only interlock before transitioning between gait modes. */
    if (fr->mode_req == (uint8_t)GAIT_MODE_SAFE_HOLD) {
        /* Safe-hold may ALWAYS be commanded immediately, even mid-walk. */
        st->active_mode = GAIT_MODE_SAFE_HOLD;
    } else if (fr->mode_req <= (uint8_t)GAIT_MODE_EXERCISE) {
        if (is_standing != 0U || fr->mode_req == (uint8_t)st->active_mode) {
            st->active_mode = (gait_ble_mode_t)fr->mode_req;
        }
    }
    return 0;
}

static inline void gait_ble_watchdog_tick(gait_ble_bridge_state_t *st, uint32_t now_ms) {
    if (st == (gait_ble_bridge_state_t *)0) {
        return;
    }
    if ((uint32_t)(now_ms - st->last_hb_ms) > GAIT_BLE_HB_TIMEOUT_MS) {
        st->link_alive = 0U;
#if GAIT_BLE_SCI_SAFE_HOLD
        /* Complete-SCI: NEVER drop to zero torque mid-stance; hold safe stance! */
        st->active_mode = GAIT_MODE_SAFE_HOLD;
#else
        /* Incomplete / daily wearable: soft ramp-down toward compliant standby. */
        if (st->assist_pct > 2U) {
            st->assist_pct = (uint8_t)(st->assist_pct - 2U);
        } else {
            st->assist_pct = 0U;
            st->active_mode = GAIT_MODE_STAND;
        }
#endif
    }
}

#ifdef __cplusplus
}
#endif

#endif /* GAIT_WIRELESS_SAFETY_BRIDGE_H */
