# Datasheet Verification & Official Component/Material Sourcing Hubs

Structured sourcing directory and datasheet review checklist to avoid counterfeit parts, obsolete SKUs, derating surprises, and certification blockers.

---

## 1. Official Sourcing Hubs

| Domain | Trusted Distributors / Suppliers | Best Use |
| :--- | :--- | :--- |
| **Electronic Components** | [DigiKey](https://www.digikey.com/), [Mouser](https://www.mouser.com/), [Octopart](https://octopart.com/), [LCSC](https://www.lcsc.com/), [Arrow](https://www.arrow.com/) | Parametric filtering, official PDF datasheets, stock, lifecycle (`Active`/`NRND`), CAD footprints/STEP |
| **Power Semiconductors** | [EPC](https://epc-co.com/) (eGaN), [Infineon](https://www.infineon.com/) (OptiMOS / CoolGaN), [TI](https://www.ti.com/) (NexFET / DRV / INA) | Application notes, reference half-bridge layouts, SPICE/thermal models |
| **Metals, Fasteners & Seals** | [MISUMI](https://www.misumi-ec.com/), [McMaster-Carr](https://www.mcmaster.com/) | Exact CAD STEP models, `Al 7075-T651`, `Ti-6Al-4V`, `17-4PH`, `ISO 4762 12.9`, Nord-Lock, `IP54` O-rings |
| **Composites & Polymer Bearings** | Toray / Hexcel (CFRP T700/T800), [igus](https://www.igus.com/) (lightweight drylin bushings) | Prepreg TDS, layup data, lubrication-free silent pivot bushings |
| **Actuators & Gearheads** | Harmonic Drive, Maxon, CubeMars, T-Motor, TQ-RoboDrive | Hollow-shaft frameless motors, torque-speed curves, `Kt`/`R_ph`/`L_ph`, thermal resistance |
| **Edge Compute & Vision** | NVIDIA Jetson (Orin Nano/NX), Intel RealSense (D435i/D455) | Power envelope (`7–25 W`), thermal throttle specs, FOV, depth accuracy, OS lifecycle |

---

## 2. Mandatory Datasheet Verification Checklist (Before Ordering)

- [ ] **Lifecycle Status:** Confirm **`Active`** (never design-in `NRND`, `Last Time Buy`, or `Obsolete` parts).
- [ ] **Second-Source Backup:** Identify at least one pin-compatible alternate for FETs, gate drivers, LDOs, MCUs, and connectors.
- [ ] **Hot/Derated Specs (Not Just 25°C Marketing Numbers):**
  - MOSFET: `V_DS ≥ 1.5 × V_clamp` and `R_DS(on)` at `T_j = 100–125°C` (`1.5–1.8×` higher than `25°C`!).
  - MLCC: Check DC-bias derating curve at actual operating voltage (`≥ 2×` voltage rating).
  - Shunt: Continuous power `≤ 50%` of rated wattage; `TCR ≤ 50 ppm/°C`.
  - Motor: Continuous RMS torque vs peak 2 s torque, phase resistance at `100°C`, winding insulation class (`Class F/H`).
- [ ] **Material & Medical Compliance Certificates:**
  - Enclosure resin: **`UL 94 V-0`** yellow card.
  - Structural metal/CFRP: **EN 10204 3.1 mill test certificate** / prepreg batch CoA.
  - Skin-contact cuffs/pads: **`ISO 10993-1/-5/-10/-23`** supplier master file or biocompatibility declaration.
  - Environmental: **RoHS 3 / REACH** compliance.
- [ ] **Supply Chain & Traceability:** Record Manufacturer Part Number (`MPN`), lot code, and distributor invoice for **`ISO 13485` / DHF** traceability.
