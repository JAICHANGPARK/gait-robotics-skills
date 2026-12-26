# 05. Motor-to-Driver Matching & 7-Block 3-Phase BLDC Driver Schematic

Actuator performance requires exact matching across **Motor → 3-Phase Driver Hardware (Schematic/Power/Sensing/Protection) → FOC Firmware**.

---

## 1. Five-Point Motor-to-Driver Matching Rules

| Check | Governing Criterion | Failure Mode if Mismatched |
| :--- | :--- | :--- |
| **1. Voltage & Back-EMF Margin** | $V_{\text{bus}} \ge 1.25 \cdot \sqrt{3}\,(K_e\,\omega_{\max} + I_{\text{peak}}\,R_{\text{ph}})$ and $V_{DS} \ge 1.5\,V_{\text{clamp}}$ | Torque roll-off at swing peak (voltage saturation) or MOSFET breakdown on regen spikes |
| **2. PWM Current Ripple ($\Delta I_{\text{pp}}$)** | $\Delta I_{\text{pp}} \approx \dfrac{V_{\text{bus}}}{4\,L_{\text{ph}}\,f_{\text{sw}}} \le 20\text{--}25\%$ of $I_{\text{cont}}$ | Low-inductance frameless motors (`45 µH`) driven at `20 kHz` suffer massive ripple, OCP trips & heating → use `40–80 kHz` eGaN/fast-Si |
| **3. Continuous & Peak Current** | $I_{\text{drv,cont}} \ge 1.25\,I_{\text{motor,cont}}$, $I_{\text{drv,peak}} \ge I_{\text{motor,peak}}$ | Premature thermal derating or stair-climb OCP shutdown |
| **4. Dual Encoders & Real-Time Bus** | Rotor + output absolute encoder (SPI/BiSS-C) + `1–4 kHz` EtherCAT (12-DOF) or CAN-FD (2–6 DOF) | Backlash drift, zeroing loss, or bus jitter above `50%` utilization |
| **5. Safety STO & Holding Brake** | Independent **hardware STO** + `24 V` NC holding-brake peak-and-hold driver | Uncontrolled knee collapse on power loss / E-Stop in complete-SCI patients |

---

## 2. COTS vs. Custom Driver Routing

| Option | Bus / Current | STO & Brake | Best Fit |
| :--- | :--- | :---: | :--- |
| **Synapticon SOMANET Circulo 9** | EtherCAT, `48 V`, `18/50 A` | Built-in HW STO + Brake | Rapid 12-DOF clinical SCI integration (hollow-shaft ring) |
| **Elmo Platinum Twitter 50A** | EtherCAT, `80 V`, `25/50 A` | Built-in HW STO + Brake | Ultra-compact high-current clinical prototypes |
| **ODrive Pro** | CAN-FD, `58 V`, `30/60 A` | Basic / External STO | R&D QDD / bench dynamometer rigs |
| **moteus r4.11** | CAN-FD, `44 V`, `20/50 A` | No built-in HW STO/brake | Low-cost lightweight QDD bench experiments |
| **Custom 7-Block PCB** | `48 V`, `18–50 A`, `40–80 kHz` | Custom Dual-NC STO + Brake | Production size/weight/cost optimization |

---

## 3. Seven-Block Custom 3-Phase BLDC Driver Schematic

1. **Block 1 — Input Power & Regen Protection:** `48 V` reverse-polarity MOSFET, `20 Ω` pre-charge, DC-Link bulk caps, **active brake chopper (`56 V` clamp)** + bidirectional TVS.
2. **Block 2 — 3-Phase Gate Driver & 6-FET Inverter:** `TI DRV8353RS` (with `Infineon OptiMOS 6 100 V` Si) or `LMG1210` (with `EPC2302` eGaN).
3. **Block 3 — Hardware STO (Safe Torque Off):** Dual-channel NC E-Stop directly cutting gate-driver `EN_GATE` / PWM power independent of MCU firmware.
4. **Block 4 — 3-Phase 4-Wire Kelvin Current Sense:** `1–3 mΩ` (`≤ 50 ppm/°C`) shunts + `INA240` high-CMRR PWM-rejection amplifiers.
5. **Block 5 — Real-Time FOC MCU:** `STM32G474` (`HRTIM` + `CORDIC`/`FMAC` math accelerators, hardware OCP/OVP break inputs).
6. **Block 6 — Dual Encoders & Isolated Bus:** Motor-axis + output-axis SPI/BiSS-C + isolated EtherCAT (`LAN9252`/`AX58100`) or CAN-FD (`ISO1042`).
7. **Block 7 — `24 V` Holding-Brake Driver:** Low-side MOSFET with PWM peak-and-hold (70% lower heat) + flyback/TVS coil suppression.
