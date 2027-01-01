# BLE / Wi-Fi Radio-Certification Hardware, Modular Reuse, SAR/MPE & Open-Source EM Simulation Guide

Reference guide for `v1.43.0` additions in [`emc_kc_and_grounding_analyzer.py`](../scripts/emc_kc_and_grounding_analyzer.py) and [`rf_opensource_em_sim_exporter.py`](../../gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py).

## 1. Modular Approval Reuse Rules (KC / FCC / CE RED / TELEC / SRRC)

Pre-certified modules (`NORA-B206-10B` / `nRF54L15`, `ESP32-C5-WROOM-1-N8`, `MDBT50Q`, etc.) reduce transmitter RF lab cost **only** when all 4 reuse conditions hold:

1. **Connector Compliance (`FCC 15.203`):** Standard `SMA` connectors invalidate modular approval. Use integrated PCB antennas, internal `U.FL/IPEX`, or **`RP-SMA`** reverse-polarity bulkheads.
2. **Identical Antenna Type:** Changing PCB trace → external whip or chip antenna requires C2PC / KC `KS X 3126` / TELEC re-evaluation.
3. **Gain Ceiling:** Installed antenna gain (`dBi`) must be `<=` certified maximum gain (`dBi`).
4. **Active-Radio Host EMC:** Even with a valid modular grant, the final wearable host MUST pass **KC `KS C 9832` / CISPR 11 Class B** and **`IEC 60601-1-2 Ed. 4.1`** with the radio actively streaming during peak motor PWM switching.

## 2. Wearable Body-Worn `SAR` / `MPE` Exclusion Thresholds

Analytical exclusion pre-checks (always confirm with accredited phantom SAR testing when not exempt):

- **FCC KDB 447498 D01 (1-g body-worn, `d <= 50 mm`, `d_eff = max(d, 5 mm)`):**
  $$\frac{P_{\text{cond,avg}}[\text{mW}]}{d_{\text{eff}}[\text{mm}]}\sqrt{f[\text{GHz}]} \le 3.0$$
- **EU EN 62479 / ICNIRP Low-Power Exclusion:** average `EIRP <= 20 mW` (`13 dBm`).
- **Korea KC RRA Low-Power Exclusion (`<= 20 mm`):** average conducted power `<= 20 mW`.
- **Simultaneous TX (BLE + Wi-Fi Collocation):**
  $$\sum_i \frac{\text{Metric}_i}{3.0} \le 1.0$$
- **Practical Exoskeleton Example (`10 mm` from skin):**
  - `BLE +8 dBm (6.3 mW)` + `2 dBi`: `FCC = 0.99 <= 3.0`, `EIRP = 10 mW <= 20 mW` → **SAR Exempt**.
  - `Wi-Fi +20 dBm (100 mW)` + `2 dBi`: `FCC = 15.65 > 3.0`, `EIRP = 158.5 mW > 20 mW` → **Requires TX backoff or accredited SAR testing**.

## 3. Certification-Ready RF Front-End Hardware Checklist

- **Harmonic Suppression LPF/BPF:** `2.4 GHz` → suppress `4.88 GHz` (2nd) & `7.32 GHz` (3rd) harmonics (`Johanson 2450LP14A100`); dual-band `2.4/5 GHz` → `TDK DEA165950LT-5040A1`.
- **Matching Network:** Place 0402 `C-L-C` `π`-match directly at antenna feed before the keepout boundary.
- **EMI Shield Can (`SH_RF`):** Solderable grounded RF shield enclosing bare SoC/RF matching area.
- **Reference Crystal:** `±10 ppm` carrier-frequency tolerance across `-20°C..+70°C` with grounded guard ring.
- **Conducted Lab Test Port:** Inline `0 Ω` jumper (`R_RF_JMP`) redirecting RF feed to a `SWF`/`MM8130-2600` test switch or `U.FL` probe port.
- **RF Test Mode Header (`J_DTM`):** Exposed 4-pin UART header for Bluetooth **DTM** / Espressif **RF Test Mode** continuous-wave & packet-loss testing.
- **`.kicad_pcb` RF Geometry Rules:**
  - All-layer copper-free antenna keepout (zero non-GND trace intrusion).
  - Ground stitching via fence `λ_g/20`: `<= 4.0 mm` (target `2.5–3.0 mm`) @ `2.45 GHz`, **`<= 1.6 mm` (target `1.2 mm`) @ `5.8 GHz`**.
  - Zero sharp `90°` bends on `RF`/`ANT`/`WIFI`/`BLE_RF` nets (use `45°` miters or curved arcs).

## 4. Open-Source RF / EM Simulation Toolchain

Generate ready-to-run simulation decks via [`rf_opensource_em_sim_exporter.py`](../../gait-robot-wireless-ble-mobile-control/scripts/rf_opensource_em_sim_exporter.py):
- **`openEMS` + `CSXCAD` (FDTD):** Full-wave PCB antenna `S11`, `NF2FF` 3D pattern, and body-phantom SAR voxel box.
- **`gerber2ems` (Antmicro):** Direct KiCad Gerber/Drill → openEMS FDTD mesh bridge.
- **`Palace` (AWS, FEM):** Parallel 3D cavity/shield-can resonance & enclosure coupling.
- **`Ngspice` (SPICE RF):** `π`-match + 5th-order LPF AC sweep (`100 MHz – 10 GHz`) for 2nd/3rd harmonic attenuation.
- **`scikit-rf`:** `.s1p`/`.s2p` Touchstone post-processing, Smith charts, VSWR, and VNA correlation.
- **Accredited SAR Note:** For final regulated anatomical SAR sign-off, commercial tools such as **Sim4Life** or certified measurement labs (`IEC/IEEE 62209-1528`) remain mandatory.
