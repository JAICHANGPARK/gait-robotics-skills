# 9-Axis IMU & Magnetometer Datasheet Guide (Gait Robotics)

> **Purpose:** Replace simplified 6-axis or generic 8-pad IMU placeholders with **datasheet-exact 9-axis (3-axis accel + 3-axis gyro + 3-axis mag)** footprints, power rails, decoupling networks, and magnetic keepout rules verified against manufacturer datasheets.

---

## 1. Architecture Selection Matrix (7 Researched Options)

| Profile Key | IMU (6-Axis) | Magnetometer (3-Axis) | Package & Supply | Key Strength | Best Fit in Gait Robotics |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`icm42688p_bmm350`** *(Default)* | **TDK `ICM-42688-P`** | **Bosch `BMM350`** (TMR) | LGA-14 (`2.5×3.0`) + WLCSP-9 (`1.28×1.28`); `3.3 V` + **`1.8 V` LDO (`VDD`)** | Low noise + **Field Shock Recovery** (`400 Hz`), ultra-compact | `GaitLite-W1` waist mainboard, custom daily-wear hip robots |
| **`icm45686_bmm350`** | **TDK `ICM-45686`** | **Bosch `BMM350`** (TMR) | LGA-14 + WLCSP-9; `1.8–3.3 V` + **`1.8 V` LDO (`VDD`)** | BalancedGyro™ vibration rejection, next-gen low drift | High-vibration QDD / fast stair & running exoskeletons |
| **`icm42688p_mmc5983ma`** | **TDK `ICM-42688-P`** | **MEMSIC `MMC5983MA`** (AMR) | LGA-14 + LGA-16 (`3×3×1`); **single `3.3 V` rail** (`3.0 V` nom) | No `1.8 V` LDO required; `0.25 mG` noise, built-in SET/RESET coil | Simpler 2L/4L prototyping when WLCSP-9 assembly is undesirable |
| **`lsm6dsv16x_lis3mdl`** | **ST `LSM6DSV16X`** | **ST `LIS3MDL`** | LGA-14 + LGA-12 (`2×2`); `1.9–3.6 V` | Built-in **Edge MLC/FSM (`960 Hz`)** + sensor hub | On-IMU gait-phase/mode classification offloading MCU |
| **`bmi323_bmm350`** | **Bosch `BMI323`** | **Bosch `BMM350`** | LGA-14 + WLCSP-9; `1.8 V` + `3.3 V` | Ultra-low power (`~790 µA`), `< 1 ms` group delay | All-day battery-constrained ankle/soft exosuits |
| **`bno085_sip`** | **CEVA/Bosch `BNO085`** (SiP) | Integrated 9-axis | LGA-28 SiP (`3.8×5.2`); `2.4–3.6 V` | Embedded Cortex-M0+ SH-2 fusion & auto hard/soft-iron cal | Rapid clinical prototypes without custom EKF tuning |
| **`xsens_mti3`** | **Movella/Xsens `MTi-3`** | Integrated industrial AHRS | Module (`12.1×12.1 mm`); `2.8–3.6 V` | `~6 °/h` gyro bias stability, factory True-North AHRS | Gold-standard reference / clinical validation rigs |

### Deprecated / Avoid for New High-End Designs

- **`TDK ICM-20948` (Single-chip 9-axis):** Legacy AK09916 magnetometer + higher gyro noise/power than `ICM-42688-P` / `ICM-45686`. Avoid for new flagship designs unless locked to legacy software stacks.
- **`Bosch BMX160`:** End-of-Life (EOL). Migrate to `BMI323 + BMM350` or `ICM-42688-P + BMM350`.

*(Also researched standalone magnetometer reference: **`AKM AK09918C`**, 10-pin WLCSP, core `1.65–1.95 V`, I2C `0x0C`, `1 µF + 0.1 µF` decoupling — common in smartphones, sensitive to strong motor saturation without external field recovery.)*

---

## 2. Exact Pinout & Decoupling — `TDK ICM-42688-P` (LGA-14, `2.5×3.0×0.91 mm`)

- **Supply:** `VDD` & `VDDIO` = `1.71–3.6 V` (`3.3 V` nominal on `GaitLite-4L`).
- **Bus:** SPI up to `24 MHz`, I2C up to `1 MHz`, I3C up to `12.5 MHz`.
- **Mandatory Decoupling:** `VDD` (Pin 8) → `2.2 µF` + `0.1 µF` MLCC to `GND`; `VDDIO` (Pin 5) → `10 nF` MLCC to `GNDIO`/`GND`.

| Pin | Name | GaitLite-4L Net | Role |
| :---: | :--- | :--- | :--- |
| 1 | `AP_SDO / AP_AD0` | `IMU_MISO` | SPI MISO (or I2C LSB addr) |
| 2 | `ASDx` | `NC` | Aux sensor I2C SDA (tie/leave per mode) |
| 3 | `ASCx` | `NC` | Aux sensor I2C SCL |
| 4 | `INT1` | `IMU_INT1` | Data-ready / motion interrupt to MCU |
| 5 | `VDDIO` | `3V3_DIG` | Digital I/O supply (**`10 nF`** cap) |
| 6 | `GNDIO` | `GND` | Digital I/O ground |
| 7 | `GND` | `GND` | Analog/core ground |
| 8 | `VDD` | `3V3_DIG` | Core supply (**`2.2 µF + 0.1 µF`** caps) |
| 9 | `INT2 / FSYNC / CLKIN` | `IMU_INT2` | Optional `32.768 kHz` external RTC clock / FSYNC |
| 10 | `OCSB` | `NC` | OIS SPI CSB (tie high/NC if unused) |
| 11 | `OSDO` | `NC` | OIS SPI SDO |
| 12 | `CSB` | `IMU_CS_N` | SPI Chip Select (Low=SPI, High=I2C) |
| 13 | `SCX (SCL/SPC)` | `IMU_SCK` | SPI Clock / I2C SCL |
| 14 | `SDX (SDA/SDI)` | `IMU_MOSI` | SPI MOSI / I2C SDA |

---

## 3. Exact Pinout & Critical `1.8 V` Rule — `Bosch BMM350` (9-pin WLCSP, `1.28×1.28×0.5 mm`, `0.4 mm` pitch)

> **CRITICAL HARDWARE HAZARD:** `BMM350` Pin `C1 (VDD)` is strictly rated **`1.72–1.98 V` (`1.8 V` nominal)**. Connecting `3.3 V` to `C1` permanently destroys the TMR sensor! Always supply `C1` from a dedicated ultra-low-noise **`1.8 V` LDO (e.g., `TPS7A2018PDBVR`)**. `B3 (VDDIO)` accepts `1.72–3.6 V` and connects safely to `3V3_DIG`.

| Ball | Name | GaitLite-4L Net | Role / Required External Component |
| :---: | :--- | :--- | :--- |
| `A1` | `INT` | `MAG_INT` | Open-drain / push-pull data-ready interrupt |
| `A2` | `SDA` | `I2C_MAG_SDA` | I2C data (**`4.7 kΩ`** pull-up to `VDDIO`) |
| `A3` | `SCK` | `I2C_MAG_SCL` | I2C clock (**`4.7 kΩ`** pull-up to `VDDIO`) |
| `B1` | `GND` | `GND` | Ground |
| `B2` | `ADSEL` | `GND` | I2C address select (`GND` → `0x14`, `VDDIO` → `0x15`) |
| `B3` | `VDDIO` | `3V3_DIG` | Digital I/O supply (`1.72–3.6 V`, **`100 nF`** cap) |
| `C1` | `VDD` | **`1V8_MAG`** | **Core TMR supply (`1.72–1.98 V` ONLY!, `100 nF` cap)** |
| `C2` | `CRST` | `MAG_CRST` | **Mandatory `2.2 µF` low-ESL ceramic cap to `GND`** (Field Shock Recovery charge store) |
| `C3` | `BYPASS` | `GND` | Tie directly to `GND` per Bosch datasheet |

---

## 4. Other Magnetometer Decoupling Quick-Check

- **`MEMSIC MMC5983MA` (LGA-16):** `VDD` `2.8–3.6 V` (`3.0 V` nom), `100 nF` MLCC; SPI `10 MHz` or I2C `0x30`; run internal SET/RESET pulse before heading reads.
- **`ST LIS3MDL` (LGA-12):** `VDD` `1.9–3.6 V`, `100 nF + 1 µF` on `VDD`, **`100–220 nF` on `C1` (Pin 5) to `GND`**, `CS` tied high for I2C (`0x1C` / `0x1E`).
- **`AKM AK09918C` (WLCSP-10):** Core `1.65–1.95 V`, `1 µF + 0.1 µF`, I2C `0x0C`.

---

## 5. PCB Placement & Magnetic Keepout Rules (Exoskeletons)

1. **Maximize distance from BLDC motors & high-current battery traces:** Place `U_MAG` in the motor-farthest edge/northern zone of the waist mainboard (`>= 20 mm` from phase connectors and `>= 15 mm` from high-`di/dt` `VBAT` return loops whenever board size allows).
2. **Avoid ferromagnetic parts nearby:** No steel M2.5/M3 screws, nickel-plated shields, or ferrous SMD inductors within `>= 8–10 mm` of `U_MAG`; use titanium/brass/A2-304 austenitic fasteners if nearby.
3. **No copper loops under the magnetometer:** Keep high-current switching return paths out of the inner layer directly beneath `U_MAG`.
4. **Hard/Soft-Iron Calibration & Shock Recovery:** Combine factory ellipsoid calibration (`offset` + `3×3` soft-iron matrix) with `BMM350` Field Shock Recovery after peak motor stalls (`> 15 A`).
