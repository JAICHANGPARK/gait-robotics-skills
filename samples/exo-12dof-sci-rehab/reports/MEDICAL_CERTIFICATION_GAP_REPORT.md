# Medical Device Certification Gap Audit — heavy-sci-100kg-robot

> **Disclaimer:** Engineering design-gap audit only. Does NOT certify any device, does NOT constitute legal/regulatory advice, and does NOT replace licensed RA specialists, accredited labs, IRB/ethics review, or MFDS / US FDA / EU Notified Body conformity assessment.

## Summary

| Metric | Value |
| :--- | :--- |
| **Target Markets** | `all` |
| **Use Setting / Impairment** | `hospital_rehab` / `complete_sci` |
| **Certification Readiness Score** | **`37.5%`** |
| **Gate Breakdown** | PASS `3` · PARTIAL `6` · FAIL `7` (of `16`) |
| **Open Gaps by Severity** | CRITICAL `7` · MAJOR `6` · MINOR `0` |
| **Submission Ready?** | `NO — remediate CRITICAL/MAJOR gaps first` |

## 16-Gate Compliance Matrix

| Gate | Domain | Standard | Status | Severity | Observed Evidence |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `ELEC_SELV_AND_2XMOPP` | Electrical Safety | IEC 60601-1 (SELV & 2xMOPP) | **PARTIAL** | `CRITICAL` | Design specifies v_bus=48.0 V SELV and 2xMOPP charger (2xMOPP medical-grade isolated charger or interlock-disable during use), but accredited dielectric/leakage test & physical interlock evidence are missing. |
| `THERMAL_SKIN_LIMIT` | Thermal Safety | IEC 60601-1 Clause 11.1 Table 24 | **PASS** | `CRITICAL` | Max applied-part skin temp = 40.67 C in 'high_ambient_35c_walk' (<= 41.0 C ideal limit). |
| `BATTERY_AND_IP_SAFETY` | Battery & Enclosure | IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529 | **PARTIAL** | `MAJOR` | Design specifies IEC 62133-2 + Smart BMS (OV/UV/OC/OT/Balance) and IP54, but certified pack reports (IEC 62133-2 / UN 38.3) and UL 94 V-0 enclosure rating are not attached. |
| `CONFIG_BOM_CONSISTENCY` | Configuration Control | ISO 13485 Clause 7.3.8 (Design Transfer) | **PASS** | `CRITICAL` | Consistent pack configuration (15S4P). |
| `EMC_ACCREDITED_LAB` | EMC Safety | IEC 60601-1-2 Ed 4.1 (Class A) | **FAIL** | `CRITICAL` | No accredited IEC 60601-1-2 EMC lab test report found (12x BLDC inverters + compute/vision electronics create high radiated EMI risk). |
| `MECH_HARDSTOP_FATIGUE_EGRESS` | Mechanical Safety | IEC 80601-2-78 / EU Machinery Reg Art 1(6) | **FAIL** | `CRITICAL` | Rated mass=100.0 kg; fatigue cycles_completed=0; hard_stops=False; manual_egress_s=None. |
| `BIOCOMPATIBILITY_ISO10993` | Biocompatibility | ISO 10993-1 / -5 / -10 / -23 (Intact Skin) | **FAIL** | `CRITICAL` | No biocompatibility_iso10993.json evidence found for skin-contacting cuffs, straps, liners, or adhesives. |
| `LAYER0_DETERMINISTIC_SAFETY` | Essential Performance | IEC 80601-2-78 (Stop-and-Hold / ROM / E-Stop) | **PASS** | `CRITICAL` | MuJoCo 3D 4/4 scenarios PASS, HIL gate PASS, RL HOCBF stress suite PASS. |
| `SW_LIFECYCLE_IEC62304` | Software Lifecycle | IEC 62304 (Class C) | **PARTIAL** | `CRITICAL` | ros2_cpp20_compile_ok=True; iec62304_traceability.json=missing. |
| `AI_RL_VISION_LOCK_PCCP` | AI / ML Governance | FDA AI/ML PCCP / IEC 62304 | **PARTIAL** | `MAJOR` | privacy_ok=True, rl_shield_ok=True, llm_guardrail=True, weights_sha256_locked=False, ood_validation=False. |
| `CYBERSECURITY_524B_SBOM` | Cybersecurity | FDA Section 524B / IEC 81001-5-1 | **FAIL** | `CRITICAL` | sbom_present=False, cybersecurity_524b.json=missing. |
| `RISK_MGMT_ISO14971` | Risk Management | ISO 14971:2019 | **PARTIAL** | `MAJOR` | Starter FMEA has only 4 hazards (all_acceptable=True). |
| `USABILITY_IEC62366` | Usability & Human Factors | IEC 62366-1 / IEC 80601-2-78 AMD1:2024 | **FAIL** | `MAJOR` | summative_n_per_group=0, multimodal_situation_awareness=False. |
| `QMS_ISO13485_KGMP` | Quality Management System | ISO 13485:2016 / KGMP / FDA QMSR | **FAIL** | `CRITICAL` | No qms_iso13485.json certificate or compiled DHF/STED/GSPR dossier found. |
| `IFU_LABELING_UDI` | Labeling & IFU | FDA 21 CFR 801 / EU MDR GSPR §23 / MFDS IFU | **FAIL** | `MAJOR` | No controlled ifu_labeling.json found. |
| `CLINICAL_EVIDENCE_IND` | Clinical Evidence | ISO 14155 / MFDS IND / FDA IDE / EU MDR CER | **PARTIAL** | `MAJOR` | clinical_mcid_demo=present; clinical_protocol.json=missing. |

## Prioritized Design Modification Plan

### 1. [CRITICAL / FAIL] `BIOCOMPATIBILITY_ISO10993` — Biocompatibility (ISO 10993-1 / -5 / -10 / -23 (Intact Skin))
- Replace consumer foam/neoprene/Velcro glues with medical-grade platinum-cured silicone, USP Class VI TPU, or ISO 10993-backed breathable textiles.
- Compile Biological Evaluation Plan (ISO 10993-1) + chemical screen (ISO 10993-18) and pass Cytotoxicity (-5), Sensitization (-10), and RhE Irritation (-23).

### 2. [CRITICAL / FAIL] `CYBERSECURITY_524B_SBOM` — Cybersecurity (FDA Section 524B / IEC 81001-5-1)
- Generate machine-readable CycloneDX or SPDX SBOM covering all OS, ROS 2, firmware, and open-source libraries with End-of-Life tracking.
- Implement IEC 81001-5-1 SPDF: STRIDE threat model, hardware secure boot, ECDSA/Ed25519 signed OTA, disabled JTAG/SWD debug ports, and encrypted telemetry.
- Run SAST/DAST scanning and independent third-party penetration testing before submission.

### 3. [CRITICAL / FAIL] `EMC_ACCREDITED_LAB` — EMC Safety (IEC 60601-1-2 Ed 4.1 (Class A))
- Add common-mode chokes on 48 V DC bus & EtherCAT/CAN-FD lines, TVS ESD protection on all external ports, and solid 4/6-layer GND reference planes.
- Use shielded twisted-pair cables with 3-zone harness segregation (PWM/power vs digital vs analog).
- Run pre-compliance CISPR 11 Class A scan before scheduling accredited IEC 60601-1-2 Ed 4.1 lab testing.

### 4. [CRITICAL / FAIL] `MECH_HARDSTOP_FATIGUE_EGRESS` — Mechanical Safety (IEC 80601-2-78 / EU Machinery Reg Art 1(6))
- Execute B-Rep nonlinear + cyclic fatigue FEA and bench durability (>= 1,000,000 cycles) for 100.0 kg mass + stair-climb shock factor.
- Install independent mechanical hard ROM stops sized >= 2.0x actuator stall torque plus pinch/shear covers over rotating joints/linkages.
- Add tool-free quick-release buckles and verify unpowered patient egress time < 30 s (rehab) / < 60 s (daily wear).

### 5. [CRITICAL / FAIL] `QMS_ISO13485_KGMP` — Quality Management System (ISO 13485:2016 / KGMP / FDA QMSR)
- Establish ISO 13485:2016 QMS (document control, design reviews, CAPA, supplier qualification) or partner with an ISO 13485 / KGMP-certified contract manufacturer.
- Compile formal DHF / STED (MFDS) / eSTAR 510(k) (FDA) / Annex II-III GSPR Technical File (EU MDR).

### 6. [CRITICAL / PARTIAL] `ELEC_SELV_AND_2XMOPP` — Electrical Safety (IEC 60601-1 (SELV & 2xMOPP))
- Verify hardware motion-disable interlock physically cuts STO/motor enable whenever charger plug is inserted.
- Specify medical-grade 2xMOPP external AC charger (IEC 60601-1 certified) and >= 4 mm creepage + milled slot if adding conductive sEMG applied parts.
- Run accredited IEC 60601-1 dielectric & patient leakage tests (NC < 100 uA, SFC < 500 uA).

### 7. [CRITICAL / PARTIAL] `SW_LIFECYCLE_IEC62304` — Software Lifecycle (IEC 62304 (Class C))
- Create IEC 62304 Class C Software Development Plan (SDP) and bidirectional SRS->SDS->Unit/Integration/System test traceability matrix.
- Pin exact versions & document known anomalies for all SOUP (ROS 2, Linux kernel, JetPack/CUDA, TensorRT/ONNX, FreeRTOS).
- Run MISRA-C:2012 (C99 firmware) / CERT C++ (C++20) static analysis and enforce zero heap allocation in Layer 0 1 kHz loop.

### 8. [MAJOR / FAIL] `IFU_LABELING_UDI` — Labeling & IFU (FDA 21 CFR 801 / EU MDR GSPR §23 / MFDS IFU)
- Author controlled IFU specifying DEXA BMD exclusion threshold, Modified Ashworth Scale limit, mass/height/limb envelope, skin-check schedule, and clinic vs home supervision level.
- Validate cleaning/disinfection instructions for reusable cuffs/liners and assign UDI / Basic UDI-DI barcode labels.

### 9. [MAJOR / FAIL] `USABILITY_IEC62366` — Usability & Human Factors (IEC 62366-1 / IEC 80601-2-78 AMD1:2024)
- Add distinct visual (LED/screen) + audio + haptic alerts for gait mode, stair confirmation, vision fallback, low battery, and faults.
- Conduct uFMEA and formative + summative usability study (n >= 15 per group: PT clinicians, patients, caregivers) covering donning, emergency doffing, and stair confirmation.

### 10. [MAJOR / PARTIAL] `AI_RL_VISION_LOCK_PCCP` — AI / ML Governance (FDA AI/ML PCCP / IEC 62304)
- Lock/freeze all deployed RL and vision model weights with cryptographic SHA-256 checksums inside the DHF (zero online learning during human wear).
- Document training/validation dataset demographics and OOD stress tests (glare, glass stairs, occlusion, low light, sensor dropout fallback).
- Draft an FDA Predetermined Change Control Plan (PCCP) if post-market model updates are planned.

### 11. [MAJOR / PARTIAL] `BATTERY_AND_IP_SAFETY` — Battery & Enclosure (IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529)
- Procure or certify battery cells & pack to IEC 62133-2 plus UN 38.3 transport test.
- Specify UL 94 V-0 flame-retardant PC/ABS or composite battery/driver enclosure (FDA Special Control #4).
- Perform IEC 60529 IP54 dust/sweat/splash ingress test on production-equivalent gaskets.

### 12. [MAJOR / PARTIAL] `CLINICAL_EVIDENCE_IND` — Clinical Evidence (ISO 14155 / MFDS IND / FDA IDE / EU MDR CER)
- Draft clinical investigation protocol (ISO 14155 GCP) with inclusion/exclusion criteria, safety stopping rules, primary endpoints (10MWT, 6MWT, FAC, TUG, WISCI II), and AE tracking (falls, skin injury, fractures).
- Obtain IRB approval + MFDS IND (for Class 3 SCI robot) or FDA IDE (if Significant Risk) / EU MDR competent authority clearance before enrolling patients.

### 13. [MAJOR / PARTIAL] `RISK_MGMT_ISO14971` — Risk Management (ISO 14971:2019)
- Expand ISO 14971 RMF to >= 12–20 hazards including: osteoporotic fragility fracture, insensate pressure ulcer, low-temp burn, stair fall, crutch slip, involuntary mode switch, spasticity fight, battery thermal runaway, EMI false trigger, pinch/shear, power-loss collapse, and cyber hijack.
- Trace every residual risk control to objective verification evidence and sign off overall residual risk benefit-risk analysis.
