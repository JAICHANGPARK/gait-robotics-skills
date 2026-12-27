# ISO 5363:2024, ISO 13482, ASTM F48, Functional Safety (ISO 13849-1) & Biomechanical Interface Limits

Quantitative engineering reference complementing [`02-iec80601-2-78-and-hardware-safety-standards.md`](./02-iec80601-2-78-and-hardware-safety-standards.md) for both **medical walking RACA exoskeletons** (`medical_raca`) and **non-medical personal-care / daily assist robots** (`personal_care_iso13482`).

---

## 1. `ISO 5363:2024` — Test Methods for Exoskeleton-Type Walking RACA Robots

First edition published April 2024. Defines standardized test methods verifying conformity with **`IEC 80601-2-78:2019+AMD1:2024`** for **powered** exoskeleton-type walking robots (passive exoskeletons excluded).

| Test Category | Quantitative Acceptance Target (Verifier) | Engineering Verification Focus |
| :--- | :--- | :--- |
| **Joint Positional Accuracy** | `≤ 2.0°` (`medical_raca`) / `≤ 3.0°` (`personal_care_iso13482`) | Joint tracking error across walking cycle under representative load |
| **Actuated Applied-Part Durability** | `≥ 1,000,000` cycles (`medical_raca`) / `≥ 500,000` (`personal_care`) | Motors, gearboxes, QDD bearings, encoders, holding brakes |
| **Support System Durability** | `≥ 1,000,000` cycles (`medical_raca`) / `≥ 500,000` (`personal_care`) | Frames, telescoping rails, brackets, cuffs, buckles, straps |

---

## 2. `ISO 13482:2014` & `ASTM F48` (Non-Medical Personal-Care Track)

- **`ISO 13482:2014`:** Safety requirements for personal care robots, explicitly covering **restraint-type physical assistant robots** strapped to a human body (non-medical wellness / daily mobility only — **excludes medical therapeutic claims**).
- **`EU Machinery Regulation (EU) 2023/1230`:** EU market conformity framework for non-medical wearable exoskeletons (replacing the Machinery Directive).
- **`ASTM Committee F48` Consensus Standards:**
  - `ASTM F3323`: Terminology for exoskeletons and exosuits
  - `ASTM F3427`: Routine maintenance, inspection, and disposal practices
  - `ASTM F3517`: Task performance and mobility evaluation
  - `ASTM F3771`: Digital Human Modeling (DHM) for evaluating joint stress, ergonomic fit, and misalignment before hardware builds

> [!WARNING]
> **Regulatory Boundary Rule:** The moment a product claims gait rehabilitation, spasticity relief, or compensation for SCI/stroke/Parkinson's paralysis, `ISO 13482` / `ASTM F48` alone is **not sufficient** — medical device law (`MFDS`, `US FDA 21 CFR 890.3480 PHL`, `EU MDR 2017/745`) and `IEC 80601-2-78` apply immediately.

---

## 3. `ISO 13849-1:2023` Functional Safety & `IEC 61800-5-2` STO

Safety-Related Parts of Control Systems (SRP/CS) for hardware torque cut-off, E-Stop, and fault detection:

| Use Case / Torque Tier | Minimum PL | Minimum Category | STO Channels | Watchdog | E-Stop Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`medical_raca` OR `τ_max ≥ 40 Nm`** | **`PL d`** | **`Cat. 3`** | **`≥ 2` (dual-channel)** | `≤ 10 ms` | `< 50 ms` |
| **`personal_care_iso13482` (`τ_max < 40 Nm`)** | **`PL c`** | **`Cat. 2`** | `≥ 1` | `≤ 10 ms` | `< 50 ms` |

- Dual-channel hardware **Safe Torque Off (STO)** must cut gate-driver supply independently of the main MCU firmware so a frozen microcontroller or software crash cannot sustain runaway torque.

---

## 4. `ISO 13854` Pinch/Crush Geometry & Kinematic Hard-Stop Energy

- **Moving-Part Gap Limits (`ISO 13854`):**
  - **Safe (finger-closed / guarded):** `gap < 4.0 mm`
  - **DANGER (finger-crush zone — FAIL):** `4.0 mm ≤ gap < 25.0 mm`
  - **Safe (finger-clear):** `gap ≥ 25.0 mm`
  - All rotating gears/joints and telescoping rails must have continuous guards/covers.
- **Mechanical Hard-Stop Sizing (`IEC 80601-2-78`):**
  - Software ROM walls: Hip `[-20°, 120°]`, Knee `[0°, 130°]` (**zero hyperextension**), Ankle `[-35°, 25°]`.
  - Hard-stop margin: `2°–8°` beyond SW wall (`knee_hard_stop_min ≥ -3.0°`).
  - Torque rating: `τ_hard_stop ≥ 2.0 × τ_stall_peak`.
  - Impact kinetic energy at approach speed `ω_stop`:
    $$E_{\text{impact}} = \frac{1}{2} J_{\text{eff}} \omega_{\text{stop}}^2 \le 2.5\ \text{J}$$

---

## 5. Biomechanical Cuff Interface Pressure & Acoustic Noise

### 5.1 Capillary Closing Pressure (`32 mmHg` / `4.27 kPa`)
Average cuff pressure computed from transmitted torque $\tau$, moment arm $r$, and projected cuff contact area $A$:
$$F_n = \frac{|\tau|}{r}, \qquad P = \frac{F_n}{A} \quad (1\ \text{kPa} = 7.50062\ \text{mmHg})$$

| Mode | Sustained Pressure PASS | Sustained Warning | Sustained FAIL | Peak Transient PASS / FAIL |
| :--- | :---: | :---: | :---: | :---: |
| **`medical_raca` / insensate SCI** | `≤ 4.27 kPa` (`32 mmHg`) | `4.27–6.0 kPa` | `> 6.0 kPa` | `≤ 25 kPa` / `> 50 kPa` |
| **`personal_care_iso13482` (intact)** | `≤ 4.27 kPa` (`32 mmHg`) | `4.27–10.0 kPa` | `> 10.0 kPa` | `≤ 40 kPa` / `> 60 kPa` |

- Always pair pressure limits with **passive alignment DOF** or **compliant medical-silicone shear liners** to prevent tissue shear and pressure ulcers.

### 5.2 Acoustic Noise (`IEC 60601-1 Cl. 9.6.2` / `ISO 11201`)
- Measured A-weighted sound pressure level at **1 m** under rated walking load:
  - **`≤ 65.0 dB(A)`:** PASS (clinical/daily comfort)
  - **`65.0–80.0 dB(A)`:** PARTIAL (auditory fatigue warning; raise PWM `> 20 kHz` / add damping)
  - **`> 80.0 dB(A)`:** FAIL (hazard; redesign drivetrain/enclosure acoustics)

---

## 6. Executable Verification Links

- One-stop verifier: [`../scripts/safety_standards_compliance_verifier.py`](../scripts/safety_standards_compliance_verifier.py)
- 20-gate medical gap auditor: [`../scripts/medical_cert_gap_auditor.py`](../scripts/medical_cert_gap_auditor.py)
- Dual-track pathway planner: [`../scripts/regulatory_pathway_planner.py`](../scripts/regulatory_pathway_planner.py)

## 7. References

- **IEC 80601-2-78:2019+AMD1:2024**, *Medical electrical equipment — Part 2-78: Particular requirements for basic safety and essential performance of medical robots for rehabilitation, assessment, compensation or alleviation*.
- **ISO 5363:2024**, *Robotics — Test methods for exoskeleton-type walking RACA robot*.
- **ISO 13482:2014**, *Robots and robotic devices — Safety requirements for personal care robots*.
- **ISO 13849-1:2023**, *Safety of machinery — Safety-related parts of control systems — Part 1: General principles for design*.
- **ISO 13854:2017**, *Safety of machinery — Minimum gaps to avoid crushing of parts of the human body*.
- **ASTM F48** (`F3323`, `F3427`, `F3517`, `F3771`), *Committee on Exoskeletons and Exosuits*.
- **IEC 60601-1 Ed 3.2 (Cl. 9.6.2 & Cl. 11.1 Table 24)** & **ISO 11201**, *Acoustic noise emission test methods*.
- Landis, E. M. (1930), *Micro-injection studies of capillary blood pressure in human skin*, Heart 15, 209–228 (classic ~32 mmHg capillary closing benchmark).
