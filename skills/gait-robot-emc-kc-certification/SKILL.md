---
name: gait-robot-emc-kc-certification
description: >-
  Guides comprehensive global EMC and RF certification circuit/grounding design
  for wearable gait rehabilitation and assistive robots — explicitly covering
  South Korea KC (RRA/MFDS, KS C IEC 60601-1-2, KS C 9832/9811 Class B, KS X 3126
  BLE 2.4 GHz), US FCC (Part 15B/15.247), EU CE RED/MDR (EN 300 328, EN 301 489,
  EN 55011 Class B), Japan MIC/TELEC (ARIB STD-T66), and China SRRC/YY 9706.102.
  Models conducted/radiated emissions, medical Y-capacitor leakage current
  (<= 100 uA NC), hybrid star/chassis grounding, 360-degree shield bonding,
  lambda/20 via fences, and directly audits real .kicad_pcb files for EMC
  readiness.
  Use when designing, auditing, or generating deliverables for this domain. KO: 전파인증, KC, FCC, CE, EMC, EMI, ESD, 접지 설계.
---

# Global EMC, RF Certification (incl. Korea KC) & Medical Grounding Design

Comprehensive pre-compliance EMC/RF design and real-`.kicad_pcb` auditing skill complementing [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-comm-bus-signal-integrity](../gait-robot-comm-bus-signal-integrity/SKILL.md), and [gait-robot-thermal-stress-testing](../gait-robot-thermal-stress-testing/SKILL.md).

## 1. Global EMC & Radio Certification Matrix

| Region / Mark | Agency | Medical EMC / Immunity | Emissions (Class B @ 3 m) | 2.4 GHz BLE Radio |
| :--- | :--- | :--- | :--- | :--- |
| **Korea — KC** | **RRA + MFDS** | `KS C IEC 60601-1-2` (Ed. 4.1) | `KS C 9832` / `KS C 9811` (`40 / 47 dBµV/m`) | `KS X 3126` (modular reuse + active host test) |
| **USA — FCC** | **FCC / FDA** | `IEC 60601-1-2` (FDA recognized) | `FCC Part 15B Class B` (`40–46 dBµV/m`) | `FCC Part 15.247` / `15.209` |
| **EU — CE RED/MDR** | **Notified Body** | `EN 60601-1-2` (Ed. 4.1) | `EN 55011` (CISPR 11 Grp 1 Class B) | `EN 300 328` + `EN 301 489-1/-17` |
| **Japan — MIC/TELEC** | **MIC / PMDA** | `JIS T 0601-1-2` | `VCCI Class B` / `CISPR 11` | `ARIB STD-T66` |
| **China — SRRC/NMPA** | **SRRC / NMPA** | `YY 9706.102` | `GB 4824` (CISPR 11 Class B) | `SRRC 2.4 GHz` |

## 2. Five-Step EMC & Grounding Design Workflow

1. **Apply Hybrid Medical Grounding Architecture:**
   - Quiet `AGND` star for `ADS1256`/`REF5025`/IMU, bulk-cap star for `PGND` switching return, solid `In1.Cu` GND reference plane, `2×MOPP` isolation moat on charging/mains interfaces, and **`360°` braided cable shield bonding** (ZERO pigtails!).
2. **Enforce Medical Y-Capacitor Leakage Limit (`IEC 60601-1`):**
   - Check $I_{\text{leak}} = 2\pi f V_{\text{ac}} C_Y$: keep total line-to-earth `C_Y ≤ 1.0 nF` (`90.5 µA < 100 µA` NC limit at `240 VAC / 60 Hz`) and lock motion during charging (`STO_CHG_LOCK`).
3. **Suppress Radiated & Conducted Emissions (`30 MHz – 1 GHz`):**
   - Size PWM switching `4.7 Ω + 1 nF` RC snubbers, `ACM2012` common-mode chokes, `600 Ω @ 100 MHz` logic-rail LC Pi-filters, `360°` shielded harnesses, and `≤ 4 mm` (`λ/20`) perimeter GND stitching via fence.
4. **Harden Against `IEC 60601-1-2 Ed. 4.1` Immunity:**
   - Verify `ESD ±8 kV contact / ±15 kV air`, `RS 10 V/m`, `EFT ±2 kV`, `Surge ±1/±2 kV`, `CS 6 Vrms`, and `PFMF 30 A/m` using `USBLC6-2SC6`, `PESD2CAN`, `SM712`, `SMDJ58CA/28CA`, and `47 Ω` series damping.
5. **Audit Real `.kicad_pcb` & Run Active-Radio Pre-Compliance:**
   - Run `uv run python scripts/emc_kc_and_grounding_analyzer.py --pcb <board.kicad_pcb>` on every board before fab. At the RRA/KC lab, test **with BLE actively streaming during worst-case gait switching**.

## 3. Reference Index

- [references/01-global-emc-kc-fcc-ce-grounding-guide.md](./references/01-global-emc-kc-fcc-ce-grounding-guide.md) — Exact KC/FCC/CE/TELEC/SRRC limits, modular BLE coexistence rules, hybrid grounding, Y-cap leakage math & `360°` shield bonding.
- [references/02-rf-radio-certification-hardware-sar-and-modular.md](./references/02-rf-radio-certification-hardware-sar-and-modular.md) — Modular approval reuse rules (`FCC 15.203` `RP-SMA`), body-worn `SAR`/`MPE` exclusion math & collocation, RF front-end filters/`SWF`/`DTM`, and open-source EM simulation toolchain.

## 4. Executable Scripts (Pure Python 3 Stdlib)

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/emc_kc_and_grounding_analyzer.py](./scripts/emc_kc_and_grounding_analyzer.py) | 5-region certification matrix, KC/CISPR Class B spectrum model, Y-cap leakage check, `λ/20` via-fence, **modular approval reuse (`evaluate_modular_approval`), wearable `SAR`/`MPE` (`evaluate_wearable_sar_mpe`), & `.kicad_pcb` EMC + RF certification auditor (`--rf-cert --max-freq-ghz`)** | `uv run python scripts/emc_kc_and_grounding_analyzer.py --demo` |
| [scripts/test_emc_kc_and_grounding_analyzer.py](./scripts/test_emc_kc_and_grounding_analyzer.py) | 11 unit tests: KC Class B margin, Y-cap `100 µA`, `λ/20` via pitch, 360° shield, **modular `SMA`/gain gates, BLE vs Wi-Fi `SAR` backoff, simultaneous TX summation, & 2.4/5 GHz `.kicad_pcb` RF audits** | `uv run python -m unittest -v scripts/test_emc_kc_and_grounding_analyzer.py` |

## 5. Hard Global EMC / KC Sign-Off Checklist

- [ ] **Class B Margin ≥ 6 dB:** Pre-compliance radiated emissions (`30–1000 MHz @ 3 m`) maintain `≥ 6 dB` margin below `40 / 47 dBµV/m` (KC `KS C 9832` / CISPR 11).
- [ ] **Active BLE Coexistence:** Test lab runs with `NORA-B206-10B` (`nRF54L15`) actively transmitting during peak motor PWM switching.
- [ ] **No Pigtail Shields:** All off-board motor/CAN-FD/encoder shields terminate `360°` into metal backshells/EMC glands.
- [ ] **Medical Y-Cap Leakage:** Dock/charger Y-capacitance `≤ 1.0 nF` (`I_leak < 100 µA` @ `240 VAC / 60 Hz`) + `STO_CHG_LOCK` interlock.
- [ ] **ESD/TVS At Every Port:** `USBLC6-2SC6`, `PESD2CAN`, `SM712`, `SMDJ58CA/28CA` placed directly at connector entry pins ahead of IC/MCU.
