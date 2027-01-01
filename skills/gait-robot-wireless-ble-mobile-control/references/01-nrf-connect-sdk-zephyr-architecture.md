# 01. Nordic nRF Connect SDK / Zephyr RTOS Architecture

Target SoCs: **`nRF54L15`** (default, BLE 6.0/6.2, PSA Level 3), **`nRF5340`** (dual-core M33, BLE 5.3), **`nRF52840`** (Cortex-M4F, BLE 5.3).

## 1. Zero-Heap Static Zephyr Design
- Disable dynamic app heap via `CONFIG_HEAP_MEM_POOL_SIZE=0`; allocate UART DMA RX/TX buffers and ring buffers statically.
- Recommended thread priority split:
  - `safety_wdog_task` (Realtime, 3 KB stack, 50 ms) — monitors heartbeat timeout & feeds hardware WDT.
  - `uart_bridge_dma` (High-1, 4 KB stack, 5 ms) — frames `0xA5 0x5A` + `CRC-16-CCITT` packets to/from `STM32G474`/`C2000`.
  - `ble_gatt_task` (High-2, 6 KB stack, 15 ms) — processes authenticated GATT writes (`BT_GATT_PERM_WRITE_AUTHEN`).
  - `telem_pub_task` (Normal, 4 KB stack, 250 ms) — publishes 20-byte `Live_Telemetry_1_5Hz` notifications.
  - `ota_verify_task` (Low, 8 KB stack) — verifies ECDSA-P256 MCUboot image signature while unworn.

## 2. Hardened BLE Security & MCUboot Rollback
- Mandatory `prj.conf` flags: `CONFIG_BT_SMP=y`, `CONFIG_BT_SMP_ENFORCE_MITM=y`, `CONFIG_BT_BONDABLE=y`, `CONFIG_BT_FIXED_PASSKEY=n`.
- Dual-bank MCUboot (`CONFIG_BOOTLOADER_MCUBOOT=y`, `CONFIG_MCUBOOT_IMG_MANAGER=y`): new firmware boots in *test* mode and **automatically rolls back** unless `boot_write_img_confirmed()` runs after power-on self-test.

## 3. Build & Flash Commands
```bash
west build -b nrf54l15dk/nrf54l15/cpuapp -p auto
west flash
imgtool verify --key ec_p256_pub.pem build/zephyr/zephyr.signed.bin
```
