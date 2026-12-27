#ifndef GAIT_BLE_UUIDS_H
#define GAIT_BLE_UUIDS_H

/* Auto-generated Wearable Gait-Robot BLE UUID Registry & Fault Bitmask (v1.37.0) */
/* Profile: lightweight_hip_2dof | Disconnect fallback: COMPLIANT_RAMP_DOWN */

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- Standard Bluetooth SIG 16-bit UUIDs ---- */
#define GAIT_UUID16_GAP_SVC                  0x1800U
#define GAIT_UUID16_GAP_DEV_NAME             0x2A00U
#define GAIT_UUID16_GAP_APPEARANCE           0x2A01U
#define GAIT_UUID16_GAP_PPCP                 0x2A04U
#define GAIT_UUID16_GATT_SVC                 0x1801U
#define GAIT_UUID16_GATT_SVC_CHANGED         0x2A05U
#define GAIT_UUID16_GATT_CLIENT_SUP_FEAT     0x2B29U
#define GAIT_UUID16_GATT_DB_HASH             0x2B2AU
#define GAIT_UUID16_DIS_SVC                  0x180AU
#define GAIT_UUID16_DIS_MFG_NAME             0x2A29U
#define GAIT_UUID16_DIS_MODEL_NUM            0x2A24U
#define GAIT_UUID16_DIS_SERIAL_NUM           0x2A25U
#define GAIT_UUID16_DIS_HW_REV               0x2A27U
#define GAIT_UUID16_DIS_FW_REV               0x2A26U
#define GAIT_UUID16_DIS_SW_REV               0x2A28U
#define GAIT_UUID16_DIS_REG_CERT             0x2A2AU
#define GAIT_UUID16_DIS_PNP_ID               0x2A50U
#define GAIT_UUID16_BAS_SVC                  0x180FU
#define GAIT_UUID16_BAS_LEVEL                0x2A19U
#define GAIT_UUID16_BAS_POWER_STATE          0x2A1AU
#define GAIT_UUID16_BAS_LEVEL_STATUS         0x2BEDU
#define GAIT_UUID16_CTS_SVC                  0x1805U
#define GAIT_UUID16_CTS_CURRENT_TIME         0x2A2BU
#define GAIT_UUID16_UDS_SVC                  0x181CU
#define GAIT_UUID16_UDS_HEIGHT               0x2A8EU
#define GAIT_UUID16_UDS_WEIGHT               0x2A98U
#define GAIT_UUID16_PAMS_SVC                 0x183EU
#define GAIT_UUID16_PAMS_SESSION_DATA        0x2B40U
#define GAIT_UUID16_RSC_SVC                  0x1814U
#define GAIT_UUID16_RSC_MEAS                 0x2A53U
#define GAIT_UUID16_RSC_FEAT                 0x2A54U

/* ---- Custom 128-bit Vendor UUIDs (Zephyr + NimBLE + String) ---- */
#define GAIT_UUID_STR_MCUMGR_SMP_SVC         "8d53dc1d-1db7-4cd3-868b-8a527460aa84"
#define GAIT_ZEPHYR_MCUMGR_SMP_SVC           0x8d53dc1d, 0x1db7, 0x4cd3, 0x868b, 0x8a527460aa84ULL
#define GAIT_NIMBLE_MCUMGR_SMP_SVC           0x84, 0xaa, 0x60, 0x74, 0x52, 0x8a, 0x8b, 0x86, 0xd3, 0x4c, 0xb7, 0x1d, 0x1d, 0xdc, 0x53, 0x8d
#define GAIT_UUID_STR_MCUMGR_SMP_CHR         "da2e7828-fbce-4e01-ae9e-261174997c48"
#define GAIT_ZEPHYR_MCUMGR_SMP_CHR           0xda2e7828, 0xfbce, 0x4e01, 0xae9e, 0x261174997c48ULL
#define GAIT_NIMBLE_MCUMGR_SMP_CHR           0x48, 0x7c, 0x99, 0x74, 0x11, 0x26, 0x9e, 0xae, 0x01, 0x4e, 0xce, 0xfb, 0x28, 0x78, 0x2e, 0xda
#define GAIT_UUID_STR_NUS_SVC                "6e400001-b5a3-f393-e0a9-e50e24dcca9e"
#define GAIT_ZEPHYR_NUS_SVC                  0x6e400001, 0xb5a3, 0xf393, 0xe0a9, 0xe50e24dcca9eULL
#define GAIT_NIMBLE_NUS_SVC                  0x9e, 0xca, 0xdc, 0x24, 0x0e, 0xe5, 0xa9, 0xe0, 0x93, 0xf3, 0xa3, 0xb5, 0x01, 0x00, 0x40, 0x6e
#define GAIT_UUID_STR_NUS_RX                 "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
#define GAIT_ZEPHYR_NUS_RX                   0x6e400002, 0xb5a3, 0xf393, 0xe0a9, 0xe50e24dcca9eULL
#define GAIT_NIMBLE_NUS_RX                   0x9e, 0xca, 0xdc, 0x24, 0x0e, 0xe5, 0xa9, 0xe0, 0x93, 0xf3, 0xa3, 0xb5, 0x02, 0x00, 0x40, 0x6e
#define GAIT_UUID_STR_NUS_TX                 "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
#define GAIT_ZEPHYR_NUS_TX                   0x6e400003, 0xb5a3, 0xf393, 0xe0a9, 0xe50e24dcca9eULL
#define GAIT_NIMBLE_NUS_TX                   0x9e, 0xca, 0xdc, 0x24, 0x0e, 0xe5, 0xa9, 0xe0, 0x93, 0xf3, 0xa3, 0xb5, 0x03, 0x00, 0x40, 0x6e
#define GAIT_UUID_STR_GAIT_CTRL_SVC          "7a400001-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_GAIT_CTRL_SVC            0x7a400001, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_GAIT_CTRL_SVC            0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x01, 0x00, 0x40, 0x7a
#define GAIT_UUID_STR_CTRL_MODE_CMD          "7a400002-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CTRL_MODE_CMD            0x7a400002, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CTRL_MODE_CMD            0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x02, 0x00, 0x40, 0x7a
#define GAIT_UUID_STR_CTRL_ASSIST_PCT        "7a400003-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CTRL_ASSIST_PCT          0x7a400003, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CTRL_ASSIST_PCT          0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x03, 0x00, 0x40, 0x7a
#define GAIT_UUID_STR_CTRL_HEARTBEAT         "7a400004-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CTRL_HEARTBEAT           0x7a400004, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CTRL_HEARTBEAT           0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x04, 0x00, 0x40, 0x7a
#define GAIT_UUID_STR_CTRL_SESSION           "7a400005-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CTRL_SESSION             0x7a400005, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CTRL_SESSION             0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x05, 0x00, 0x40, 0x7a
#define GAIT_UUID_STR_GAIT_TELEM_SVC         "7a400101-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_GAIT_TELEM_SVC           0x7a400101, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_GAIT_TELEM_SVC           0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x01, 0x01, 0x40, 0x7a
#define GAIT_UUID_STR_TELEM_LIVE             "7a400102-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_TELEM_LIVE               0x7a400102, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_TELEM_LIVE               0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x02, 0x01, 0x40, 0x7a
#define GAIT_UUID_STR_TELEM_FAULT            "7a400103-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_TELEM_FAULT              0x7a400103, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_TELEM_FAULT              0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x03, 0x01, 0x40, 0x7a
#define GAIT_UUID_STR_TELEM_KINEMATICS_20HZ  "7a400104-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_TELEM_KINEMATICS_20HZ    0x7a400104, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_TELEM_KINEMATICS_20HZ    0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x04, 0x01, 0x40, 0x7a
#define GAIT_UUID_STR_TELEM_THERMAL_POWER    "7a400105-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_TELEM_THERMAL_POWER      0x7a400105, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_TELEM_THERMAL_POWER      0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x05, 0x01, 0x40, 0x7a
#define GAIT_UUID_STR_GAIT_OTA_SVC           "7a400201-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_GAIT_OTA_SVC             0x7a400201, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_GAIT_OTA_SVC             0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x01, 0x02, 0x40, 0x7a
#define GAIT_UUID_STR_OTA_IMAGE              "7a400202-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_OTA_IMAGE                0x7a400202, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_OTA_IMAGE                0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x02, 0x02, 0x40, 0x7a
#define GAIT_UUID_STR_OTA_CTRL_STATUS        "7a400203-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_OTA_CTRL_STATUS          0x7a400203, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_OTA_CTRL_STATUS          0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x03, 0x02, 0x40, 0x7a
#define GAIT_UUID_STR_GAIT_CFG_SVC           "7a400301-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_GAIT_CFG_SVC             0x7a400301, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_GAIT_CFG_SVC             0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x01, 0x03, 0x40, 0x7a
#define GAIT_UUID_STR_CFG_ANTHRO             "7a400302-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CFG_ANTHRO               0x7a400302, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CFG_ANTHRO               0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x02, 0x03, 0x40, 0x7a
#define GAIT_UUID_STR_CFG_CALIB_CMD          "7a400303-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CFG_CALIB_CMD            0x7a400303, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CFG_CALIB_CMD            0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x03, 0x03, 0x40, 0x7a
#define GAIT_UUID_STR_CFG_ROM_LIMITS         "7a400304-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_CFG_ROM_LIMITS           0x7a400304, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_CFG_ROM_LIMITS           0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x04, 0x03, 0x40, 0x7a
#define GAIT_UUID_STR_GAIT_LOG_SVC           "7a400401-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_GAIT_LOG_SVC             0x7a400401, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_GAIT_LOG_SVC             0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x01, 0x04, 0x40, 0x7a
#define GAIT_UUID_STR_LOG_SESSION_SUMMARY    "7a400402-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_LOG_SESSION_SUMMARY      0x7a400402, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_LOG_SESSION_SUMMARY      0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x02, 0x04, 0x40, 0x7a
#define GAIT_UUID_STR_LOG_RECORD_PULL        "7a400403-5b1e-4c9a-9f10-000000000001"
#define GAIT_ZEPHYR_LOG_RECORD_PULL          0x7a400403, 0x5b1e, 0x4c9a, 0x9f10, 0x000000000001ULL
#define GAIT_NIMBLE_LOG_RECORD_PULL          0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x9f, 0x9a, 0x4c, 0x1e, 0x5b, 0x03, 0x04, 0x40, 0x7a

/* ---- Structured 32-bit Safety Fault Bitmask ---- */
#define GAIT_FAULT_ESTOP_STO                (1UL << 0U)  /* 0x0001: Hardware E-Stop / STO loop open */
#define GAIT_FAULT_DC_BUS_OVP               (1UL << 1U)  /* 0x0002: DC bus over-voltage (regen clamp limit) */
#define GAIT_FAULT_DC_BUS_UVP               (1UL << 2U)  /* 0x0004: DC bus under-voltage brownout */
#define GAIT_FAULT_PHASE_OCP                (1UL << 3U)  /* 0x0008: Motor phase over-current trip */
#define GAIT_FAULT_SKIN_TEMP_GT_41C         (1UL << 4U)  /* 0x0010: IEC 60601-1 touch surface > 41.0 C */
#define GAIT_FAULT_MOSFET_TJ_GT_115C        (1UL << 5U)  /* 0x0020: Inverter MOSFET junction > 115 C */
#define GAIT_FAULT_IMU_DROPOUT              (1UL << 6U)  /* 0x0040: IMU SPI frame timeout / CRC error */
#define GAIT_FAULT_GRF_DROPOUT              (1UL << 7U)  /* 0x0080: Foot GRF load-cell dropout */
#define GAIT_FAULT_ROM_LIMIT_TRIP           (1UL << 8U)  /* 0x0100: Joint virtual ROM / HOCBF boundary hit */
#define GAIT_FAULT_BLE_HB_TIMEOUT           (1UL << 9U)  /* 0x0200: Mobile app heartbeat > 1500 ms */
#define GAIT_FAULT_BATT_LOW_SOC             (1UL << 10U)  /* 0x0400: Battery state-of-charge <= 15% */
#define GAIT_FAULT_MCU_WDT_RESET            (1UL << 11U)  /* 0x0800: Recent hardware watchdog recovery */

#ifdef __cplusplus
}
#endif

#endif /* GAIT_BLE_UUIDS_H */
