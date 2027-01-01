# Communication Bus Physics, Termination & Oscilloscope Signal Integrity Reference

## 1. Closed-Form Physical Equations

### 1.1 I²C Open-Drain RC Rise-Time Limit (NXP UM10204)
Open-drain buses (`SDA`, `SCL`) rely solely on passive pull-up resistor `R_pu` to charge the total parasitic capacitance:

$$C_{\text{tot}} = C_{\text{cable}} \cdot L + N_{\text{node}} \cdot C_{\text{pin}} + C_{\text{pcb}}$$

$$t_{r\,(30\% \rightarrow 70\%)} = \ln\!\left(\frac{0.7}{0.3}\right) R_{\text{pu}} C_{\text{tot}} \approx 0.8473 \, R_{\text{pu}} C_{\text{tot}}$$

- **UM10204 hard limits:** `C_tot ≤ 400 pF`; `t_r ≤ 1000 ns` (`100 kHz`), `≤ 300 ns` (`400 kHz` FM), `≤ 120 ns` (`1 MHz` FM+).
- **Why `2.0 m` fails on a robot:** A typical `2 m` shielded sensor cable (`~120 pF/m` + `30 pF` connectors/ICs) hits `C_tot ≈ 270–420 pF`. With `R_pu = 4.7 kΩ`, `t_r = 0.8473 × 4700 × 270×10⁻¹² ≈ 1,075 ns` — **3.6× slower than the `300 ns` `400 kHz` limit!** Lowering `R_pu` below `~1.1 kΩ` violates `I_OL = 3 mA` (`V_OL > 0.4 V`) so the slave can no longer pull LOW cleanly.

### 1.2 Transmission-Line Critical Length & Reflections
Whenever a cable is longer than one-sixth of the signal's spatial edge length, it behaves as a transmission line rather than a lumped wire:

$$t_{\text{prop}} = \frac{L}{v_p}, \quad v_p \approx \frac{c}{\sqrt{\varepsilon_r}} \approx 0.66\,c \approx 2.0 \times 10^8\text{ m/s}$$

$$L_{\text{crit}} = \frac{t_r}{6} \cdot v_p$$

- For a `3.3 V` CMOS `SPI` or `UART` edge with `t_r = 5 ns`, **`L_crit ≈ 0.17 m` (17 cm!)** — at `2.0 m` (`t_prop = 10 ns`, round-trip `20 ns`), an unterminated wire produces severe ringing with reflection coefficient:

$$\Gamma_L = \frac{R_L - Z_0}{R_L + Z_0}, \quad \Gamma_S = \frac{R_S + R_{\text{out}} - Z_0}{R_S + R_{\text{out}} + Z_0}$$

- **Remediation for short (`≤ 0.35 m`) SPI:** Place source-series damping resistor **`R_s ≈ Z_0 − R_out`** (`33–47 Ω` for `Z_0 ≈ 75–90 Ω`, `R_out ≈ 25–35 Ω`) directly at the **transmitter pin** to absorb back-reflections.

### 1.3 Ground Bounce & Motor PWM Common-Mode Noise
High-current `24–48 V / 20–40 kHz` BLDC switching currents share frame/ground return paths:

$$\Delta V_{\text{GND}} = I_{\text{ret}} R_{\text{gnd}} + L_{\text{gnd}} \frac{dI_{\text{ret}}}{dt}$$

- **Single-ended (`I2C`/`UART`/`SPI`):** `ΔV_GND` adds *directly* to the logic input! On `3.3 V` CMOS (`V_IL ≈ 0.99 V`, `V_IH ≈ 2.31 V`), even `0.8 V` of ground shift + PWM capacitive coupling destroys noise margin and flips bits.
- **Differential (`CAN-FD` / `RS-485` / `EtherCAT`):** Both wires twist together (`STP`), so PWM EMI and `ΔV_GND` appear as a **common-mode voltage** rejected by the receiver (`V_diff = V_+ − V_−`). `CAN-FD` (`TCAN1044V`) tolerates `±12 V` CM; `RS-485` (`THVD1450`) tolerates `−7 V` to `+12 V` CM; `EtherCAT` adds `1.5 kVrms` galvanic transformer isolation.

### 1.4 Proper Termination Topologies
- **`CAN-FD` (`1/5 Mbps`, `Z_0 = 120 Ω`, TI `TCAN1044V` App Note):**
  - Strict physical layout order from connector inward: **`Connector → PESD2CAN ESD → Low-Leakage CMC (ACM2012 / TDK ACT1210R / Murata DLW43SH) → Split Termination (60.4 Ω + 60.4 Ω + 4.7 nF 50V X7R) → TCAN1044V`**. Place `100 nF` decoupling on **both `VCC` and `VIO`**.
  - Never double-terminate intermediate daisy-chain nodes (`R_eff` drops to `40 Ω` or `30 Ω` and collapses amplitude).
  - Keep drop stubs **`≤ 0.10 m` (10 cm)** at `5 Mbps` (strict high-speed CAN-FD rule).
- **`RS-485` (`1 Mbps`, `Z_0 = 120 Ω`, TI `THVD1450` `3.3 V` App Note):**
  - Place `120 Ω (1%)` across `A–B` at both physical trunk ends only.
  - **Exact `3.3 V` fail-safe bias calculation:** For `V_CC = 3.3 V`, `V_AB ≥ 0.2 V`, and parallel `R_T = 60 Ω`, $R_{FS} = (V_{CC}/V_{AB} - 1)\times(R_T/2) = (16.5 - 1)\times 30\,\Omega = 465\,\Omega$ → use **`470 Ω` (1%)** (`A → 3.3 V`, `B → GND`). Note: `560 Ω` is for `5 V` rails and drops `V_AB` to ~`160 mV` on `3.3 V`! (`THVD1450` also has internal true fail-safe threshold, so `470 Ω` adds explicit margin for mixed/noisy buses.)
  - Always include a **dedicated 3rd signal GND conductor** (`A, B, GND`). Bond the `360°` braided shield at the master hub end **ONLY** — never use the cable shield as signal ground return.

## 2. Continuous-Flex Shielded Cable Matrix (Robot Harnesses)

| Cable Spec | Impedance | Conductor Gauge | Flex Rating | Bend Radius | Application |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`PUR STP 120 Ω` (2×24 AWG + 2×20 AWG)** | `120 Ω ±10%` | Signal `24 AWG` / Power `20 AWG` | `≥ 5M` cycles | `≥ 8× OD` | `CAN-FD` trunk (PelvicHub ↔ JointRings ↔ FootGRF) |
| **`PUR STP 120 Ω` (2×26 AWG + 2×24 AWG)** | `120 Ω ±10%` | Signal `26 AWG` / Power `24 AWG` | `≥ 5M` cycles | `≥ 8× OD` | `RS-485` tether (PelvicHub ↔ CrutchUI-2L) |
| **`PUR STP 100 Ω` Cat6A Flex** | `100 Ω ±10%` | `26 AWG` stranded pairs | `≥ 3M` cycles | `≥ 8× OD` | `EtherCAT` (`100BASE-TX`) host / high-rate trunk |
| **`Silicone Braided Shielded 6-Core`** | `~75 Ω` SE | `26 AWG` ultra-fine strand | `≥ 10M` cycles | `≥ 6× OD` | Short damped `SPI` encoder link (`≤ 0.35 m` ONLY) |

## 3. Oscilloscope Probing & Waveform Diagnosis Playbook

| Observed Waveform | Root Cause | Immediate Fix |
| :--- | :--- | :--- |
| **Rounded RC "shark-fin" rising edge** | `R_pu × C_tot` too large (`I2C` cable too long) | Shorten `< 0.25 m`, drop `R_pu` (check `I_OL ≤ 3 mA`), or switch to `CAN-FD`/`RS-485` |
| **High-frequency ringing / >25% overshoot** | Unterminated line (`L > L_crit`) or long probe ground clip | Add `120 Ω` end termination (diff) or `33–47 Ω` source damping (SPI); use **spring ground tip** |
| **Stair-step / collapsed plateau (`~1 V`)** | Missing or triple termination (`R_eff` mismatch) or wrong stub length | Verify `60 Ω` DC across `CANH–CANL` power-off (two `120 Ω` ends); trim stubs `≤ 0.3 m` |
| **60 kHz / 20–40 kHz spikes synced to motor PWM** | Common-mode EMI coupling or ground loop | Route bus `≥ 30 mm` from UVW wires, twist pairs, add `ACM2012` CMC + `360°` shield bond |
| **Baseline shifts upward during motor acceleration** | High `I_ret` on shared GND (`ΔV_GND`) | Separate power GND from signal GND; switch to differential `CAN-FD`/`RS-485` |

### Probing Setup Checklist
1. Bandwidth limit **OFF** (≥ `200 MHz` probe) when checking ringing/edges; use `20 MHz` limit only to isolate low-freq ripple.
2. Replace `15 cm` alligator ground wire with a **short ground spring coil** right on the receiver GND pin.
3. For `CAN-FD`/`RS-485`: connect `CH1` to `CANH/A`, `CH2` to `CANL/B` (DC-coupled, identical `10×` probes), enable **`MATH = CH1 − CH2`**, and trigger at `+1.0 V` (CAN-FD) / `0 V` (RS-485).
4. Always record waveforms **twice**: (a) motors disabled (baseline), and (b) motors under `50–100%` PWM load.
