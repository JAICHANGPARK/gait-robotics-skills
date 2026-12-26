# Global Medical Device Regulatory Pathways: Korea MFDS, US FDA & EU MDR

Deep-researched pre-market regulatory framework for **powered lower-limb exoskeletons and gait-rehabilitation robots** (complete-SCI 12-DOF, incomplete-paralysis QDD, and therapeutic soft exosuits).

---

## 1. Cross-Jurisdiction Summary Table

| Dimension | Korea MFDS (식약처) | US FDA (CDRH) | EU MDR 2017/745 |
| :--- | :--- | :--- | :--- |
| **Core Regulation** | 의료기기법 + 재활로봇 허가·심사 가이드라인(민원인안내서) | FD&C Act, **`21 CFR 890.3480`** (Rx), **FDORA Section 524B** | **Regulation (EU) 2017/745** + **EU Machinery Reg Art 1(6)** |
| **Typical Category / Code** | **로봇보조정형용운동장치** (3등급) / **의료용 착용형 로봇** (2~3등급) / **전동식 기능회복용 기구** (2등급) | *Powered Lower Extremity Exoskeleton*, Product Code **`PHL`** | Active therapeutic device (**Annex VIII Rule 9**) + Software (**Rule 11**) |
| **Risk Class** | **Class 2** (lower-risk assist) or **Class 3** (high-torque/complete SCI/novel) | **Class II** (prescription, NOT cGMP-exempt) | **Class IIa** (mild assist) or **Class IIb** (hazardous mechanical energy / SCI fall/fracture risk; **Implementing Rule 3.5: strictest wins**) |
| **Submission Pathway** | **STED** 기술문서 심사 + 제조허가 (신개념/3등급 임상 동반) | De Novo precedent → **510(k)** Substantial Equivalence (predicates: ReWalk, Ekso, Indego, Atalante, Trexo) | **Annex II & III** Technical Documentation + **GSPR** + **Notified Body** Conformity Assessment |
| **QMS Standard** | **KGMP** (`ISO 13485` + `ISO 14971` 실무 심사) | `21 CFR 820` / **QMSR** (harmonized to `ISO 13485:2016`) | **ISO 13485:2016** (+ PRRC designation) |
| **Primary Safety Standards** | `IEC 60601-1`, `IEC 60601-1-2`, `IEC 80601-2-78` (or MFDS 의료로봇 가이드라인), `IEC 62304`, `ISO 10993` | `IEC 60601-1`, `IEC 60601-1-2`, `IEC 80601-2-78`, `IEC 62133-2`, `IEC 62304`, `ISO 10993`, `IEC 81001-5-1` | Harmonized EN `60601-1`, EN `60601-1-2`, EN `80601-2-78`, EN `62304`, EN ISO `10993`, EN ISO `14971`, EN `62366-1` |
| **Clinical Data** | 3등급/신개념 → **식약처 IND 임상시험계획 승인** (`FAC`, `6MWT`, `10MWT`, AE) | **Special Control #5**: clinical study when home use, novel claims, or risk profile exceeds predicates (`IDE 21 CFR 812`) | **CEP/CER** (`Annex XIV`); Class IIb / novel wearable normally requires `ISO 14155` clinical investigation |
| **Typical Cost & Timeline Drivers** | Lab testing + KGMP audit + IRB/IND (12–24+ mo for Class 3) | Accredited labs + 510(k) `90-day` FDA clock (12–20 mo total prep; longer if IDE) | Notified Body capacity + MDR Technical File + CER (18–30 mo total) |

---

## 2. Korea MFDS (식품의약품안전처) Deep Dive

### 2.1 Device Classification
1. **로봇보조정형용운동장치 (Class 3 / 3등급):** High-risk robotic systems actively driving lower-limb motion for paralysis/rehabilitation in clinics or home. Almost all **12-DOF complete-SCI exoskeletons** fall here.
2. **의료용 착용형 로봇 (Class 2–3 / 2~3등급, 위해도별):** Classification depends on torque magnitude, whether the patient can independently recover balance, and clinical indication (hospital rehab vs personal mobility).
3. **전동식 기능회복용 기구 (Class 2 / 2등급):** Lower-risk assistive or passive-guided motion recovery trainers.

### 2.2 Mandatory Deliverables & Testing
- **KGMP (Korea Good Manufacturing Practice):** Audit of manufacturing facility aligned to `ISO 13485` + `ISO 14971` risk management.
- **STED (Summary Technical Documentation):** Device description, materials (`ISO 10993`), electrical/mechanical specs, risk analysis, verification/validation, labeling (Korean IFU), and software validation (`IEC 62304`).
- **Accredited Test Lab Reports (공인시험기관):** Reports from MFDS-designated labs (e.g., KTC, KTL, KTR, SGS Korea, TÜV) verifying `IEC 60601-1` (electrical/thermal), `IEC 60601-1-2` (EMC), medical robot safety (`IEC 80601-2-78` / MFDS guidelines), and `IEC 62133-2` battery safety.
- **MFDS Clinical Trial (`임상시험계획 승인`, IND):** Required for Class 3 / novel SCI wearable robots lacking equivalent domestic predicate data. Endpoints typically combine **FAC**, **10MWT**, **6MWT**, **TUG**, **WISCI II**, safety (falls, pressure/thermal skin injury, fractures), and therapist usability.

---

## 3. US FDA Deep Dive (`21 CFR 890.3480`, Product Code `PHL`)

### 3.1 Classification & Predicates
- **Regulation:** `21 CFR 890.3480` — *Powered Lower Extremity Exoskeleton*.
- **Product Code:** `PHL` (Physical Medicine / Neurology panel, CDRH).
- **Class:** **Class II**, prescription-only (`Rx`), **NOT exempt** from cGMP (`21 CFR 820` / **QMSR**).
- **Pathway:** Originally authorized via **De Novo** (`DEN130034` precedent) and now cleared via **510(k)** Substantial Equivalence against established predicates (e.g., ReWalk, Ekso, Indego, Atalante, Trexo). Novel autonomous/unsupervised home claims or non-equivalent mechanisms may trigger De Novo.

### 3.2 The 5 Mandatory Special Controls (`21 CFR 890.3480(b)`)
1. **Biocompatibility (`ISO 10993`):** Patient-contacting materials (cuffs, straps, pads, contact plates, adhesives) must be demonstrated biocompatible for intact-skin contact.
2. **Electrical, Thermal, Battery, Wireless & EMC Safety:**
   - `IEC 60601-1` (basic safety, `2×MOPP` charger isolation, applied-part temperatures `≤ 41/43°C`)
   - `IEC 60601-1-2` Ed 4.1 (EMC; Class A clinic vs Class B home)
   - `IEC 80601-2-78` (medical rehab robot essential performance)
   - `IEC 62133-2` (lithium battery pack safety) & FCC/wireless coexistence if BLE/Wi-Fi/LTE is present
3. **Software Verification, Validation & Hazard Analysis (`IEC 62304` + `ISO 14971`):** Full traceability from safety requirements to unit/integration/system tests, SOUP evaluation, plus **FDORA Section 524B Cybersecurity** (SBOM, SPDF, `IEC 81001-5-1`).
4. **Non-Clinical Performance & Durability Testing:** Cyclic fatigue/durability (`10^6+` cycles), worst-case simulated use, **manual override / power-off egress**, ingress protection (`IEC 60529`), enclosure flame retardancy (`UL 94 V-0`), actuator torque/speed/braking verification.
5. **Clinical Testing:** Demonstrating safe and effective performance for the intended population and supervision level (e.g., trained companion/clinician in hospital vs home), tracking falls, skin breakdown, and musculoskeletal/bone-fracture adverse events.

---

## 4. EU MDR `2017/745` Deep Dive

### 4.1 Classification Rules (`Annex VIII`)
- **Rule 9 (Active Therapeutic Devices):** Active devices administering or exchanging energy to/from the human body are **Class IIa**, *unless* energy characteristics present a potentially hazardous nature (considering nature, density, site of application) → **Class IIb**. High-torque complete-SCI exoskeletons capable of causing severe falls or osteoporotic fractures are routinely classified **Class IIb**.
- **Rule 11 (Software):** Software intended to provide information used for diagnostic/therapeutic decisions or influencing monitoring of physiological processes triggers **Class IIa / IIb / III**.
- **Implementing Rule 3.5:** Where multiple rules apply, the **strictest (highest) classification** governs.

### 4.2 Machinery Regulation Interplay & GSPR
- **EU MDR Article 1(6) / Annex I GSPR:** Where a medical device is also a machine under the EU Machinery Regulation (high-power articulated robotic actuators, pinch/crush hazards), **relevant Essential Health and Safety Requirements (EHSRs)** of the Machinery Regulation must be satisfied in addition to MDR GSPRs.
- **Technical File (`Annex II` & `Annex III`):** Device description, UDI, GSPR checklist, risk management (`EN ISO 14971`), verification/validation, `CEP`/`CER` (`Annex XIV`), Post-Market Surveillance (`PMS`), and `PSUR` (annual for Class IIb).
- **EUDAMED & PRRC:** Registration of device + UDI + Economic Operators and appointment of a qualified **Person Responsible for Regulatory Compliance (PRRC)**.

---

## 5. Smart Sequencing Strategy to Minimize Duplicate Testing

1. **Design once to the strictest envelope:** Build hardware/thermal/software to **`IEC 80601-2-78:2019+AMD1:2024` + `IEC 60601-1` (`≤ 41°C` skin temp) + `IEC 60601-1-2` Class B (if home use possible) + `IEC 62304` Class C + `ISO 10993-5/-10/-23`**.
2. **Use ILAC/CB Scheme test reports:** Accredited `IECEE CB` reports for `IEC 60601-1`, `60601-1-2`, and `62133-2` drastically reduce rework between **MFDS**, **US FDA**, and **EU MDR**.
3. **Run One Pivotal Clinical Dataset Where Feasible:** Harmonize endpoints (`10MWT`, `6MWT`, `FAC`, `TUG`, `WISCI II`, falls, skin AEs) under **`ISO 14155` GCP** so data can support both domestic MFDS submission and global CER/510(k) filings.

---

## 6. Verified Regulatory Sources
- US FDA `21 CFR 890.3480` — Powered Lower Extremity Exoskeleton (`PHL`, De Novo/510(k) Special Controls)
- US FDA *Cybersecurity in Medical Devices: Quality Management System Considerations and Content of Premarket Submissions* (Section 524B, FDORA)
- US FDA *Marketing Submission Recommendations for a Predetermined Change Control Plan for Artificial Intelligence-Enabled Device Software Functions*
- Regulation (EU) 2017/745 (MDR), Annex I (GSPR), Annex VIII (Rules 9 & 11, Implementing Rule 3.5), Article 1(6)
- Korea MFDS (식약처) 재활로봇 허가·심사 가이드라인 및 의료기기 품목분류(로봇보조정형용운동장치 / 의료용 착용형 로봇)
