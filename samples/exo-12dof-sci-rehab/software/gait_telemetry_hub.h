/* Auto-generated zero-heap C99 Unified Telemetry Hub Header (exo_12dof)
 * Non-blocking multi-transport fan-out:
 *   Tier-1 Bench   : SEGGER RTT over SWD (<2 us CPU, ZERO HALT — NO breakpoints!)
 *   Tier-1 Control : EtherCAT / 100BASE-TX UDP (J_ETH1) or USB-C CDC (J_USBC)
 *   Tier-2 Storage : microSD DMA Ring-Buffer (500 Hz lossless)
 *   Tier-3 UI      : BLE 6.0 nRF54L15 (decimated 20-50 Hz)
 */
#ifndef GAIT_TELEMETRY_HUB_H_
#define GAIT_TELEMETRY_HUB_H_

#include <stdint.h>
#include <stddef.h>

#define GAIT_TLM_N_JOINTS       (12u)
#define GAIT_TLM_N_IMUS         (15u)
#define GAIT_TLM_N_GRF          (8u)
#define GAIT_TLM_N_TEMPS        (20u)
#define GAIT_TLM_N_CELLS        (15u)
#define GAIT_TLM_RAW_BYTES      (436u)
#define GAIT_TLM_COBS_MAX_BYTES (439u)

/* Safety: NEVER halt live motor-control MCU with SWD breakpoints. */
#define GAIT_TLM_FORBID_SWD_HALT_LIVE (1u)

typedef struct __attribute__((packed)) {
    int16_t q_mrad;
    int16_t dq_mrad_s;
    int16_t tau_cnm;
    int16_t iq_ma_x10;
    int16_t vd_mv_x10;
    int16_t vq_mv_x10;
} gait_tlm_joint_t;

typedef struct __attribute__((packed)) {
    uint16_t sync;        /* 0xA55A */
    uint32_t seq;
    uint32_t ts_us;
    uint16_t mode;
    uint16_t sto_flags;
    uint16_t fault_mask;
    gait_tlm_joint_t joints[GAIT_TLM_N_JOINTS];
    int16_t temps_deci_c[GAIT_TLM_N_TEMPS];
    uint16_t cell_mv[GAIT_TLM_N_CELLS];
    uint16_t crc16_ccitt;
} gait_tlm_frame_t;

static inline uint16_t gait_tlm_crc16_ccitt(const uint8_t *buf, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)buf[i] << 8;
        for (int b = 0; b < 8; ++b) {
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

/* Transport decimation helper (returns 1 when frame should be pushed on ring). */
static inline uint8_t gait_tlm_should_send(uint32_t seq, uint16_t target_hz, uint16_t base_hz) {
    if (target_hz == 0u || target_hz >= base_hz) return 1u;
    uint32_t div = (uint32_t)(base_hz / target_hz);
    return (div == 0u) ? 1u : (uint8_t)((seq % div) == 0u);
}

#endif /* GAIT_TELEMETRY_HUB_H_ */
