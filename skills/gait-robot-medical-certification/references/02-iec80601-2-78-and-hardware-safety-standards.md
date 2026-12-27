# IEC 80601-2-78, Electrical, Thermal, EMC, Battery & Biocompatibility Standards

Engineering compliance guide translating medical hardware standards into **concrete PCB, mechanical, thermal, battery, and material specifications** for gait robots.

---

## 1. `IEC 80601-2-78:2019+AMD1:2024` (Edition 1.1 — Medical Rehabilitation Robots)

Joint IEC TC 62D / ISO TC 299 "double-logo" particular standard governing **basic safety and essential performance of medical robots for rehabilitation, assessment, compensation, or alleviation**.

- **Boundary vs. Adjacent Standards:**
  - `IEC 80601-2-78` → Medical rehabilitation/compensation robots (hospital & prescribed home exoskeletons).
  - `ISO 13482` → Non-medical personal care / daily wellness robots (NO therapeutic claim).
  - `ISO 22523` → External limb prostheses and orthoses (non-robotic / prosthetic replacement).

### 1.1 Essential Performance
The manufacturer must identify, risk-manage, and test **Essential Performance** — failure of which results in unacceptable patient risk:
1. **Trajectory & ROM Safety:** Joint angles never exceed safe anatomical/patient-configured limits (preventing hyper-extension, hyper-flexion, or valgus/varus injury).
2. **Intent Detection & Mode Transition Timing:** Deterministic trigger windows preventing unexpected swing initiation while standing or stair ascent without confirmation.
3. **Stop-and-Hold / Controlled Safe State:** On fault or E-Stop, complete-SCI robots engage controlled viscous damping / holding brake to prevent collapse (never sudden limp release), while incomplete-assist wearables release compliantly.

### 1.2 Key Hardware & Structural Requirements
- **Dual ROM Protection:** Soft virtual limits (firmware + HOCBF) **plus** independent **mechanical hard stops** sized for worst-case peak actuator stall torque × safety factor (`≥ 2.0×`).
- **Pinch, Shear & Crush Guarding:** Cover rotating gears, linkages, and telescoping rails; keep finger/skin gaps outside ISO 13854 crush hazards.
- **Single-Fault Tolerance (`SFC`):** No single component failure (MCU hang, MOSFET short, FSR open circuit, encoder jump) may lead to unrecoverable hazard. Requires **hardware STO independent of MCU firmware**.
- **Accessible E-Stop & Manual Override:** Dual-channel NC E-Stop accessible to both clinician/companion and wearer, plus **power-off manual patient egress (`< 30 s` for rehab, `< 60 s` daily wear)**.
- **Cyclic Structural Fatigue & Load Testing:** Validate primary load-bearing frames, fasteners, hip/knee/ankle brackets, and cuffs for **`≥ 10^6` gait cycles** at rated max patient mass (e.g., `100–120 kg`) plus dynamic stair-climbing shock factor.
- **`AMD1:2024` Enhanced Situation Awareness (`IEC 62366-1` linkage):** Unambiguous multimodal operator/patient cues for active mode (stand/walk/stairs/ramp), low battery, sensor degradation, charger interlock, and fault recovery.

---

## 2. `IEC 60601-1` (Edition 3.2 — Basic Electrical & Thermal Safety)

### 2.1 Electrical Isolation & Applied Parts
- **Internal Battery Bus:** Keep portable wearable bus **`< 60 V DC` SELV** (e.g., `48 V` nominal `15S LiFePO4` max `54.8 V` or `13S Li-ion` max `54.6 V`).
- **AC Charger Interface (`2×MOPP`):** Two Means of Patient Protection (`4 kVAC` dielectric strength, `8 mm` creepage / `5 mm` clearance at 250 VAC mains) OR medical-grade certified external charger **plus hardware motion-disable interlock** preventing motor activation while plugged in.
- **Applied Parts (Type BF):** Conductive patient-contact sensors (e.g., sEMG AFEs) require Type BF floating isolation (`≥ 4 mm` creepage + milled isolation slot) and strict leakage current limits (`< 100 µA` NC / `< 500 µA` SFC earth/patient leakage).

### 2.2 Thermal Safety — Applied-Part Surface Temperatures (`Clause 11.1, Table 24`)

| Steady-State Surface Temp (Applied Part) | `IEC 60601-1` Table 24 Status | Engineering Requirement for Gait Robots |
| :--- | :--- | :--- |
| **`≤ 41.0°C`** | **Pass — Ideal** (no low-temp burn disclosure required) | **Mandatory target for complete-SCI patients** who have impaired/absent thermal & pain sensation (insensate skin). |
| **`> 41.0°C` to `≤ 43.0°C`** | **Conditional Pass** (longer-term contact limit) | Must disclose max temp & safe continuous wear duration in **IFU** **AND** justify clinically in **ISO 14971 RMF** (accounting for skin pressure from straps). |
| **`> 43.0°C`** | **FAIL for prolonged intact-skin contact** | Redesign required: add thermal vias/spreader, derate current, relocate driver PCB away from skin, or enforce firmware thermal throttling (`≤ 41°C`). |

> [!IMPORTANT]
> Always evaluate skin temperature at **worst-case ambient (`35°C`)** and **continuous stair/high-load profiles**, not only at `25°C` level walking!

> [!TIP]
> For **`ISO 5363:2024`** walking accuracy/durability tests, **`ISO 13482:2014` + `ASTM F48`** non-medical personal-care routing, **`ISO 13849-1:2023`** (`PL d / Cat. 3` dual-channel STO), **`ISO 13854`** finger-crush gap rules (`< 4 mm` or `≥ 25 mm`), capillary-closing cuff pressure (`≤ 4.27 kPa / 32 mmHg`), and **`IEC 60601-1 Cl. 9.6.2`** acoustic noise limits (`≤ 65 dB(A)`), see [`05-iso5363-iso13482-biomechanical-and-functional-safety.md`](./05-iso5363-iso13482-biomechanical-and-functional-safety.md).

---

## 3. `IEC 60601-1-2` (Edition 4.1 — EMC)

High-power exoskeletons combine **12× 20–40 kHz BLDC PWM inverters**, **EtherCAT/CAN-FD**, **Jetson/GPU boards**, **RGB-D cameras**, and **BLE/Wi-Fi**. EMC failures are one of the #1 causes of certification delays.

- **Emissions (`CISPR 11`, Group 1):**
  - **Class A** → Professional healthcare facilities (hospitals/clinics).
  - **Class B** → **Home healthcare environment** (personal-use exoskeletons; ~10 dB tighter!).
- **Immunity:**
  - **ESD (`IEC 61000-4-2`):** `±8 kV` contact / `±15 kV` air discharge (critical on external buttons, E-Stop, USB/charger ports, metallic cuffs).
  - **Radiated RF Immunity (`IEC 61000-4-3`):** `3 V/m` (clinic) or **`10 V/m` (home)**, `80 MHz–2.7 GHz`, plus proximity wireless fields (smartphones, Wi-Fi, 5G).
  - **Magnetic Fields (`IEC 61000-4-8`):** `30 A/m` power frequency (critical for Hall encoders & IMU magnetometers).
- **Pre-Compliance PCB/Harness Mitigations:** Solid GND plane on 4–6 layer boards, Kelvin current sensing, TVS diodes on every external port, common-mode chokes on DC bus & EtherCAT/CAN-FD, shielded twisted pairs, 3-zone harness segregation (PWM/power vs digital vs analog).

---

## 4. Battery, Enclosure & Ingress Standards

| Standard | Scope | Target Spec for Exoskeletons |
| :--- | :--- | :--- |
| **`IEC 62133-2`** | Secondary lithium cells & packs (portable safety) | Cell + pack certification, Smart BMS (OV/UV/OC/OT/cell balance), thermal runaway spacing |
| **`UN 38.3`** | Air/land transport testing for Li-ion/LiFePO4 packs | Altitude, thermal, vibration, shock, external short, crush tests before shipping units |
| **`UL 94 V-0`** | Plastic/composite enclosure flame retardancy | Self-extinguishing battery housing & motor-driver covers (mandatory under FDA Special Controls) |
| **`IEC 60529` (`IP`)** | Dust & liquid/sweat ingress protection | Minimum **`IP42`** (clinic) to **`IP54`** (sweat/splash/daily outdoor walking) |

---

## 5. `ISO 10993` Biocompatibility (Intact Skin Interface)

Under **`ISO 10993-1`**, exoskeleton cuffs, thigh/shank shells, pelvic belts, straps, foot insoles, and adhesives are classified as:
- **Nature of Body Contact:** Surface-contacting device
- **Contact Type:** **Intact skin**
- **Contact Duration:** *Prolonged* (`24 h–30 d` cumulative wear) or *Long-term* (`> 30 d` cumulative repeated use)

### Mandatory Evaluation Endpoints ("Big Three" + Chemistry)
1. **`ISO 10993-18` (Chemical Characterization):** Extractables/leachables screen if material history is unverified (dyes, plasticizers, adhesives, flame retardants).
2. **`ISO 10993-5` (Cytotoxicity):** In-vitro L-929 fibroblast extract assay confirming no cell toxicity.
3. **`ISO 10993-10` (Skin Sensitization):** Evaluates allergic contact dermatitis potential from repeated exposure.
4. **`ISO 10993-23` (Skin Irritation):** Localized erythema/edema assessment (**in-vitro Reconstructed Human Epidermis [RhE]** strongly preferred).

**Recommended Medical-Grade Materials:** Platinum-cured medical silicone, USP Class VI TPU, medical-grade PEEK/PC, nylon/Lycra breathable liners with OEKO-TEX / ISO 10993 supplier master files (avoid undocumented consumer neoprene glues or recycled foam).
