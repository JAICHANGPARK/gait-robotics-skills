# Global EMC, RF Certification (Korea KC / FCC / CE / TELEC / SRRC) & Medical Grounding Guide

## 1. South Korea KC (RRA + MFDS) Essentials

- **Medical EMC & Immunity:** **`KS C IEC 60601-1-2`** (aligned with IEC 60601-1-2 Ed. 4.1, Home Healthcare & Professional Healthcare environments).
- **Radiated Emissions Class B Limits (`KS C 9832` / `KS C 9811`, Quasi-Peak):**
  - **At 3 m:** `30–230 MHz`: **`40 dBµV/m`** · `230–1000 MHz`: **`47 dBµV/m`**
  - **At 10 m:** `30–230 MHz`: **`30 dBµV/m`** · `230–1000 MHz`: **`37 dBµV/m`**
  - **1–6 GHz:** Peak & Average limits apply (Average sits `6 dB` below Peak).
- **BLE 2.4 GHz (`KS X 3126`) Modular Approval & Host Coexistence:**
  - Pre-certified KC modules (e.g., `NORA-B206-10B` / `nRF54L15`) reuse RF test reports for the transmitter core, **but** final host integration STILL requires KC EMC registration tested with **BLE actively streaming during worst-case motor PWM operation**.

## 2. Hybrid Medical Grounding Architecture

1. **Solid `In1.Cu` Reference Plane:** Continuous low-inductance return directly under top-layer signal traces (zero splits under high-speed SPI/CAN-FD/Ethernet).
2. **Quiet `AGND` & Bulk-Cap `PGND` Star Separation:** Isolate `ADS1256` / `REF5025` / `ICM-42688-P` / `BMM350` return from high-`dI/dt` switching returns, tying together at a single star node near the bulk capacitor.
3. **`2×MOPP` Isolation Moat (`PelvicHub-8L`):** Maintain creepage/clearance barrier (`x = 98.0..101.5 mm` milled keepout) separating the `58 V` medical charging dock from the logic/patient domain; enforce `STO_CHG_LOCK` motion lockout during charging.
4. **360° Braided Shield Bonding (NO Pigtails):** A `50 mm` pigtail adds `~50 nH` (`~314 Ω` @ `1 GHz`!), destroying high-frequency ESD/EMI attenuation. Clamp braided shields `360°` into metallic backshells or EMC cable glands at enclosure entry.
5. **Perimeter `λ/20` GND Via Fence:** At `2.4 GHz` in FR-4 ($\varepsilon_r \approx 4.3$), $\lambda_g \approx 60\text{ mm}$ → keep via fence pitch `≤ 3–4 mm` (`λ/15–λ/20`) around board edges (skipping RF antenna keepout).

## 3. Y-Capacitor Leakage Current (`IEC 60601-1`)

- Formula: $I_{\text{leak}} = 2 \pi f V_{\text{ac}} C_Y$
- At `240 VAC, 60 Hz`:
  - **`C_Y = 1.0 nF`:** `90.5 µA` (**PASS `< 100 µA` Normal Condition**)
  - **`C_Y = 4.7 nF`:** `425.2 µA` (**FAIL `> 100 µA`** — typical industrial PSU trap!)
- Never place uncertified Y-capacitors across the patient `2×MOPP` isolation barrier.

## 4. IEC 60601-1-2 Ed. 4.1 Immunity Mapping

| Test | Level | Hardware Defense on Rev 3.3 PCBs |
| :--- | :--- | :--- |
| **ESD (`IEC 61000-4-2`)** | `±8 kV` Contact / `±15 kV` Air | `USBLC6-2SC6`, `PESD2CAN`, `SM712`, `D_SW_ESD` + `1 kΩ` series R |
| **Radiated Immunity (`4-3`)** | `10 V/m` (`80 MHz–2.7 GHz`) | Solid `In1.Cu` plane, `4 mm` via fence, `360°` cable shields, `FB_5V_PI` |
| **EFT / Burst (`4-4`)** | `±2 kV` Power / `±1 kV` I/O | `ACM2012` CMC, `FB_5V_PI`, split `60.4+60.4 Ω + 4.7 nF` CAN termination |
| **Surge (`4-5`)** | `±1 kV` DM / `±2 kV` CM | `SMDJ58CA` / `SMDJ28CA` TVS + `F_48V` / `F_BAT` fuse + `58V_MED_DOCK` |
| **Conducted Immunity (`4-6`)** | `6 Vrms` (`0.15–80 MHz`) | `ACM2012` CMC + `47 Ω` SPI damping + RC snubbers |
| **Power-Freq Magnetic (`4-8`)** | `30 A/m` (`50/60 Hz`) | Differential twisted pair + `BMM350` kept `54.45 mm` from motors |
