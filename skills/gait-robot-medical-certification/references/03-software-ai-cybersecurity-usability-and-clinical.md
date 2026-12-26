# Software (`IEC 62304`), AI/ML PCCP, Cybersecurity (`524B` / `IEC 81001-5-1`), Usability & Clinical Trials

Deep-researched compliance guide covering **firmware, ROS 2/Linux SOUP, Edge AI/RL/vision, cybersecurity, human factors, and clinical investigations** for medical gait robots.

---

## 1. Software Lifecycle (`IEC 62304` — Class B vs. Class C)

### 1.1 Safety Classification
- **Class A:** Cannot contribute to hazardous situation (rarely applicable to any active exoskeleton code).
- **Class B:** Non-serious injury possible (e.g., isolated reporting app, low-force comfort tuning).
- **Class C:** **Death or serious injury possible** (fall, osteoporotic fracture, uncontrolled joint hyper-extension). **Default classification for complete-SCI powered exoskeletons** unless hardware-independent risk controls strictly bound maximum harm.

### 1.2 Mandatory Lifecycle Artifacts
- **SDP (Software Development Plan)** & **Software Configuration Management Plan**.
- **SRS → SDS → Unit / Integration / System Test Traceability Matrix** (bidirectional IDs covering every safety requirement: SafetySupervisor, torque clamp, slew limit, HOCBF wall, E-Stop watchdog).
- **SOUP (Software of Unknown Provenance) Inventory:** Document exact pinned versions, known anomaly lists, and risk mitigations for **ROS 2**, **Ubuntu/Linux kernel**, **NVIDIA JetPack / CUDA / TensorRT**, **ONNX Runtime**, **FreeRTOS**, and vendor motor-driver SDKs.
- **Coding Standards & Determinism:** Static analysis (`MISRA-C:2012` for C99 firmware; `CERT C++` / `AUTOSAR C++14` for C++20 controllers), `-Wall -Wextra -Werror`, and **zero dynamic heap allocation (`malloc`/`new`) in the Layer 0 `1 kHz` real-time loop**.

---

## 2. AI/ML, Vision & Reinforcement Learning Governance

### 2.1 Architectural Safety Isolation (Mandatory)
- **Decouple AI from Essential Performance:** Place RGB-D vision (`15–30 Hz`), RL policy (`50–200 Hz`), and voice/LLM co-pilots (`Layer 2`) strictly **outside** the deterministic `1 kHz` Layer 0 safety loop.
- **Deterministic Wrapper:** Every RL/AI residual command passes through `SafetySupervisor` + **Ames HOCBF** ROM barrier + `NaN`/`Inf` guard + inference watchdog (`≤ 15 ms` RL / `> 200 ms` vision → safe fallback to IMU+FSR nominal gait).
- **Locked / Frozen Weights:** Never permit unsupervised online RL weight mutation during human wear. Store exact **SHA-256 checksums** of deployed model weights inside the Design History File (DHF).
- **Data Governance & Edge Cases:** Document training/validation dataset splits, demographic/anthropometric diversity (mass, height, impairment), and out-of-distribution (OOD) stress testing (glare, glass stairs, occlusion, dark hallways, sensor dropouts).

### 2.2 FDA AI/ML Predetermined Change Control Plan (PCCP)
If the manufacturer plans post-market updates to vision terrain classifiers or RL gait policies without filing a fresh 510(k) every time, include a **PCCP** with 3 mandatory sections:
1. **Description of Modifications:** Bounded, pre-specified changes (e.g., recalibrating stair-riser classifier for new flooring textures; **NOT** changing intended patient population or torque envelope).
2. **Modification Protocol:** Data management, retraining triggers, statistical acceptance criteria, regression tests, bias monitoring, and rollback procedure.
3. **Impact Assessment:** Quantitative risk-benefit evaluation linking every planned update back to `ISO 14971` hazards and `IEC 81001-5-1` security (protecting against data poisoning and adversarial attacks).

---

## 3. Medical Device Cybersecurity (`FDA Section 524B` & `IEC 81001-5-1`)

Under **FDORA Section 524B**, any exoskeleton containing software or capable of connecting to networks/USB/BLE/OTA is legally a **"cyber device."** Failure to include cybersecurity documentation results in **Refuse-to-Accept (RTA)** at FDA.

| Requirement | Standard / Mandate | Concrete Engineering Action |
| :--- | :--- | :--- |
| **SPDF** | `IEC 81001-5-1` / `FDA 524B` | Embed Secure Product Development Framework into QMS (`ISO 13485`/`QMSR`) |
| **SBOM** | `FDA 524B` statutory mandate | Generate machine-readable **CycloneDX / SPDX SBOM** covering all COTS, open-source, Linux/ROS 2 packages + End-of-Life (EOL) status |
| **Threat Modeling** | `STRIDE` / `AAMI TIR57` | Map attack surfaces (BLE, Wi-Fi, USB-C, JTAG/SWD, EtherCAT, OTA, camera) & document mitigations |
| **Secure Boot & Signed OTA** | `FDA 524B` authenticity | Hardware root-of-trust, ECDSA/Ed25519 signed firmware & AI weight images, rollback protection |
| **Disable Debug Interfaces** | Production hardening | Fuse/lock production JTAG/SWD debug ports and remove default SSH passwords |
| **SAST / DAST & Pen-Test** | `IEC 81001-5-1` | Automated static/dynamic scanning + independent third-party penetration test prior to submission |
| **Post-Market CVD** | Coordinated Vulnerability Disclosure | Publish vulnerability reporting policy and patch SLA timeline |

---

## 4. Usability & Situation Awareness (`IEC 62366-1` + `AMD1:2024`)

- **Use-Related Risk Analysis (uFMEA):** Identify potential use errors (wrong thigh/shank length adjustment, loose strap causing pressure shear, accidental stair-mode trigger, wrong patient weight profile, failing to respond to low-battery alert).
- **Critical Tasks & Multimodal Cues (`IEC 80601-2-78 AMD1:2024`):** Provide distinct **visual (LED/screen) + auditory (chime/voice) + haptic** indicators for: *stand ready*, *walk active*, *stair confirmation required*, *vision fallback active*, *battery low / return to sit*, and *E-Stop / fault*.
- **Formative & Summative Human Factors Validation:** Summative validation uses representative end-users in realistic environments (**typically `n ≥ 15` per distinct user group**: physical therapists, SCI/stroke wearers, home caregivers) with zero unmitigated critical-task failures.

---

## 5. Clinical Investigation & IFU Contraindications (`ISO 14155` / `IND` / `IDE`)

### 5.1 Mandatory Patient Selection & Contraindications (IFU)
Complete-SCI exoskeletons carry well-documented clinical risks (Miller et al., 2016: **4.4% falls**, **3.4% fractures**). Your **IFU** must explicitly enforce objective screening criteria:
- **Bone Mineral Density (BMD / DEXA):** Minimum T-score threshold (commonly excluding severe osteoporosis at femoral neck / distal femur / proximal tibia) to prevent low-energy fragility fractures.
- **Spasticity:** Upper limit on **Modified Ashworth Scale (MAS)** (typically `≤ 3`) and absence of fixed joint contractures preventing safe ROM.
- **Anthropometry & Mass Envelope:** Strict min/max body mass (e.g., `45–100 kg`), height, pelvis width, and femur/tibia length ranges matching the rated structural & actuator envelope.
- **Skin Integrity & Vascular Health:** Screen for existing pressure ulcers, severe edema, DVT, or autonomic dysreflexia triggers.
- **Supervision Requirement:** Explicitly label whether approved for **hospital/clinic under licensed PT** vs **personal home use with trained companion**.

### 5.2 Pivotal Clinical Endpoints
- **Functional Gait Efficacy:** `10MWT` (Perera 2006 MCID: `0.05 m/s` small, `0.10 m/s` substantial), `6MWT`, `FAC` (Functional Ambulation Categories), `TUG`, `WISCI II`, `SCI-FAI`, gait symmetry (Robinson SI / Patterson Ratio).
- **Safety Endpoints:** Device-related adverse events (falls, near-falls, fractures, Stage I+ skin redness/pressure injury, thermal discomfort, pain score NRS).
