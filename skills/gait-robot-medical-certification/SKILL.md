---
name: gait-robot-medical-certification
description: >-
  Guides global medical device certification for gait-rehabilitation and
  powered lower-limb exoskeleton robots across Korea MFDS (식약처 2~3등급, KGMP,
  STED, IND), US FDA (21 CFR 890.3480, Product Code PHL, 510(k)/De Novo,
  5 Special Controls, Section 524B SBOM, AI/ML PCCP), and EU MDR 2017/745
  (Class IIa/IIb Rule 9 & Rule 11, GSPR, Machinery Regulation), AND audits an
  already-designed robot project directory or JSON spec to report exact
  hardware, PCB, electrical, thermal, mechanical, biocompatibility, software,
  AI/RL/vision, cybersecurity, usability, and clinical/IFU design modifications
  required to pass certification. Use whenever the user asks about 의료기기 인증,
  MFDS/FDA/CE MDR approval, IEC 80601-2-78, ISO 10993, IEC 62304, ISO 13485,
  or what parts of a designed gait robot must be improved for certification.
  KO: 의료기기 인증, 식약처 MFDS, FDA 510(k), EU MDR, ISO 13482, V&V, FMEA, HIL 벤치 테스트, ISO 5363, 임상 결과 분석, MCID, ISO 14971.
---

# Gait Robot Medical Device Certification & Design Gap Audit

Pre-market regulatory strategy, global standards compliance, and **automated Prototype-to-Medical-Device Design Gap Auditing** completing the 28-skill full-stack suite alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robotics-algorithms/SKILL.md), [gait-robot-ros2-integration](../gait-robot-ros2-integration/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md), [gait-robot-lightweight-daily-wearable](../gait-robot-lightweight-daily-wearable/SKILL.md), [gait-robot-validation-regulatory](./SKILL.md), [gait-robot-interactive-simulator](../gait-robot-interactive-simulator/SKILL.md), [gait-robot-ai-llm-integration](../gait-robot-rl-sim2real/SKILL.md), [gait-robot-vision-perception](../gait-robot-vision-perception/SKILL.md), [gait-robot-rl-sim2real](../gait-robot-rl-sim2real/SKILL.md), [gait-robot-materials-and-components](../gait-robot-materials-and-components/SKILL.md), and [gait-robot-iec62304-sw-lifecycle-cm](../gait-robot-iec62304-sw-lifecycle-cm/SKILL.md).

## 1. When to Use This Skill vs. Skill #9

| Need | Use Skill #9 (`gait-robot-validation-regulatory`) | Use Skill #14 (`gait-robot-medical-certification`) |
| :--- | :--- | :--- |
| Engineering V&V, HIL bench, fault injection, starter FMEA, 10MWT/MCID KPIs | **Primary** | Consumes Skill #9 JSON outputs |
| **MFDS / FDA 510(k) `PHL` / EU MDR** classification, Special Controls & submission dossier | High-level overview | **Primary** |
| **Auditing an actual designed robot folder** to list *exact parts to modify* for certification | Not covered | **Primary** (`medical_cert_gap_auditor.py`) |
| `ISO 10993`, `IEC 81001-5-1` / `524B` SBOM, AI/ML PCCP, `IEC 80601-2-78 AMD1:2024` | Summary | **Deep-Researched Playbook** |
| **IEC 62304 Clause 8 & 9 SCM dossier** (`SCMP`, CI/SHA-256, SOUP, CR/ECO, PR/CAPA, Traceability, CycloneDX 1.5 SBOM) | Not covered | High-level gate → use Skill #26 [gait-robot-iec62304-sw-lifecycle-cm](../gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) |

## 2. Global Regulatory Quick-Routing Matrix

| Jurisdiction | Typical Classification (Lower-Limb Gait Robot) | Primary Pathway | QMS Requirement | Clinical Evidence Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **Korea MFDS (식약처)** | `로봇보조정형용운동장치` (**3등급**), `의료용 착용형 로봇` (**2~3등급**, 위해도별), `전동식 기능회복용 기구` (**2등급**) | **STED** 기술문서 + 공인시험성적서 (KTC/KTL/KTR) + 제조허가 | **KGMP** (`ISO 13485` + `ISO 14971`) | 3등급/신개념 착용형 SCI 로봇 → **식약처 IND 임상시험계획 승인** |
| **US FDA (CDRH)** | **`21 CFR 890.3480`** (*Powered Lower Extremity Exoskeleton*), Product Code **`PHL`**, **Class II** (Rx) | De Novo precedent → **510(k)** + **5 Mandatory Special Controls** | `21 CFR 820` / **QMSR** (`ISO 13485` aligned) | Clinical testing required for novel claims, home use, or new indications (`IDE 21 CFR 812`) |
| **EU MDR 2017/745** | **Class IIa** (low-risk assist) or **Class IIb** (high-torque SCI under **Annex VIII Rule 9** & **Rule 11**; strictest rule wins) | **Annex II/III** Technical Doc + **GSPR** + **Machinery Reg Art 1(6)** + Notified Body CE | **ISO 13485** QMS | **CEP/CER**; Class IIb/novel exoskeletons normally require `ISO 14155` clinical investigation |

> [!TIP]
> For **non-medical wellness / daily mobility assist** with zero therapeutic claims, route through **ISO 13482** (personal care robots) rather than `IEC 80601-2-78`. Once a product claims gait rehabilitation, spasticity therapy, or compensation for SCI/stroke paralysis, medical device regulations apply immediately.

## 3. Five-Step Prototype-to-Certification Workflow

1. **Map Regulatory Pathways & Shared Test Evidence**
   - Run `scripts/regulatory_pathway_planner.py` for target markets (`MFDS`, `FDA`, `EU_MDR`, or `all`), impairment class, use setting (`hospital_rehab` vs `personal_home`), and AI/RL/vision/wireless flags.
   - Read [references/01-global-pathways-mfds-fda-eumdr.md](./references/01-global-pathways-mfds-fda-eumdr.md).

2. **Audit the Designed Robot Project (`CRITICAL / MAJOR / MINOR` Gaps)**
   - Run `scripts/medical_cert_gap_auditor.py --project-dir <robot_project_dir>` to inspect real outputs from Skills #1–#13 (`pcb_hardware_spec.json`, `pcb_thermal_report.json`, `electrical_system_spec.json`, `fullstack_codesign_report.json`, `vision_camera_design.json`, `rl_shield_stress.json`, `llm_guardrail.json`, `vv_fmea_gate.json`, `mujoco_3d_verification.json`, etc.) plus any certification artifacts.
   - The auditor checks **20 gates across 12+ domains**, including cross-document BOM/battery consistency (e.g., `15S2P` vs `15S4P`), `high_ambient_35c` peak skin temperature (`≤ 41°C` ideal / `≤ 43°C` max), `2×MOPP`, `ISO 10993`, `IEC 62304`, `FDA 524B` SBOM, locked AI/RL weights, `10^6` cyclic fatigue, `< 30 s` manual egress, `IEC 62366-1` usability, `ISO 13485` QMS, IFU/DEXA contraindications, clinical protocols, **`ISO 5363:2024`** accuracy/durability, **cuff pressure (`≤ 4.27 kPa / 32 mmHg`) / `ISO 13854` pinch gap / acoustic noise (`≤ 65 dB(A)`)**, **`ISO 13849-1:2023` `PL d / Cat. 3` dual-channel STO**, and **structural anti-3DP pre-human verification**.
   - For external designers bringing their own robot specs (either **`medical_raca`** or non-medical **`personal_care_iso13482` + `ASTM F48`**), run the one-stop quantitative verifier `scripts/safety_standards_compliance_verifier.py` (`--init-template`, `--spec`, `--project-dir`, `--demo`).

3. **Execute Prioritized Design Remediations**
   - Work strictly top-down: **`CRITICAL`** (safety/stop-ship blockers) → **`MAJOR`** (submission/lab gates) → **`MINOR`** (labeling/documentation polish).
   - Consult [references/02-iec80601-2-78-and-hardware-safety-standards.md](./references/02-iec80601-2-78-and-hardware-safety-standards.md), [references/03-software-ai-cybersecurity-usability-and-clinical.md](./references/03-software-ai-cybersecurity-usability-and-clinical.md), and [references/04-design-remediation-playbook-prototype-to-medical.md](./references/04-design-remediation-playbook-prototype-to-medical.md).

4. **Re-Audit & Track Readiness Uplift**
   - Re-run `medical_cert_gap_auditor.py` after each design revision and verify `readiness_score_pct` rises and `CRITICAL`/`MAJOR` gaps drop to zero before locking Design Freeze.

5. **Compile DHF / STED / GSPR & Engage Accredited Labs / RA**
   - Freeze hardware revisions, lock AI/RL model SHA-256 checksums, submit production-equivalent units to accredited labs (IEC 60601-1 / 60601-1-2 / 80601-2-78 / 62133-2 / ISO 10993), complete `IEC 62366-1` summative usability (`n ≥ 15`/user group), and file with MFDS / FDA / EU Notified Body.

## 4. Reference Index (Progressive Disclosure)

- [references/01-global-pathways-mfds-fda-eumdr.md](./references/01-global-pathways-mfds-fda-eumdr.md) — Korea MFDS, US FDA `21 CFR 890.3480` (`PHL`, 5 Special Controls), EU MDR `2017/745` (Rule 9/11, GSPR, Machinery Reg), and cross-market timelines.
- [references/02-iec80601-2-78-and-hardware-safety-standards.md](./references/02-iec80601-2-78-and-hardware-safety-standards.md) — `IEC 80601-2-78:2019+AMD1:2024`, `IEC 60601-1` (`2×MOPP`, Table 24 `41/43°C`), `IEC 60601-1-2` Ed 4.1 EMC, `IEC 62133-2`, `UL 94 V-0`, `IP42–IP54`, and `ISO 10993-1/-5/-10/-23` intact-skin biocompatibility.
- [references/03-software-ai-cybersecurity-usability-and-clinical.md](./references/03-software-ai-cybersecurity-usability-and-clinical.md) — `IEC 62304` Class B/C, AI/ML locked weights & **FDA PCCP**, **FDA Section 524B / IEC 81001-5-1** cybersecurity & SBOM, `IEC 62366-1` usability/situation awareness, and `ISO 14155` clinical trials (DEXA BMD exclusion, `10MWT`/`6MWT`/`FAC`).
- [references/04-design-remediation-playbook-prototype-to-medical.md](./references/04-design-remediation-playbook-prototype-to-medical.md) — Concrete Prototype-to-Medical-Device modification matrix mapping specific design weaknesses to exact hardware, PCB, mechanical, firmware, AI, and IFU fixes.
- [references/05-iso5363-iso13482-biomechanical-and-functional-safety.md](./references/05-iso5363-iso13482-biomechanical-and-functional-safety.md) — `ISO 5363:2024` walking RACA tests, `ISO 13482:2014` + `ASTM F48` non-medical track, `ISO 13849-1:2023` (`PL d / Cat. 3` STO), `ISO 13854` pinch gap limits, capillary-closing cuff pressure (`32 mmHg / 4.27 kPa`), and `IEC 60601-1 Cl. 9.6.2` acoustic noise.

## 5. Executable Certification Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/regulatory_pathway_planner.py](./scripts/regulatory_pathway_planner.py) | Multi-market (MFDS / FDA / EU MDR) + non-medical **`--non-medical-wellness` (`ISO 13482` + `ASTM F48`)** classification, standards (`ISO 5363:2024`, `ISO 13849-1:2023`, `ISO 13854`), lab tests & dossier planner | `uv run python scripts/regulatory_pathway_planner.py --markets all --impairment complete_sci --use-setting hospital_rehab --has-ai-vision --has-rl --has-wireless` |
| [scripts/medical_cert_gap_auditor.py](./scripts/medical_cert_gap_auditor.py) | Audits a generated robot project directory or JSON spec across **20 gates** and outputs a prioritized design modification plan (JSON + Markdown) | `uv run python scripts/medical_cert_gap_auditor.py --project-dir <robot_dir> --markets all --md-out GAP_REPORT.md` |
| [scripts/safety_standards_compliance_verifier.py](./scripts/safety_standards_compliance_verifier.py) | **One-stop 14-check quantitative verifier** for any designer spec (`medical_raca` & `personal_care_iso13482`): ROM/hard-stop energy, cuff pressure physics, `ISO 13854` pinch gap, anti-3DP/fatigue, `ISO 5363`, `ISO 13849-1` STO, egress, SELV/2×MOPP, battery/IP, thermal, acoustic, EMC/RF, SW/AI/524B, bio/usability/risk | `uv run python scripts/safety_standards_compliance_verifier.py --demo` |
| [scripts/test_medical_certification.py](./scripts/test_medical_certification.py) | Unit tests for pathway classification (incl. `ISO 13482` non-medical), 20-gate BOM/thermal/safety auditor, and Markdown export | `uv run python -m unittest -v scripts/test_medical_certification.py` |
| [scripts/test_safety_standards_compliance_verifier.py](./scripts/test_safety_standards_compliance_verifier.py) | Unit tests for all 3 demo profiles, cuff pressure physics, `ISO 13854` pinch boundaries, template round-trip, and `--project-dir` hydration | `uv run python -m unittest -v scripts/test_safety_standards_compliance_verifier.py` |

## 6. Mandatory Engineering & Regulatory Disclaimer

This skill and its automated scripts are strictly for **engineering preparation, design gap analysis, education, and research prototyping**. They do **not** constitute legal/regulatory advice, do **not** certify any device, and do **not** replace licensed Regulatory Affairs (RA) specialists, accredited testing laboratories (e.g., KTC/KTL/KTR, UL, TÜV, SGS), IRB/ethics committees, or formal review by **MFDS**, **US FDA**, or **EU Notified Bodies**.

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-validation-regulatory`

| Script / Test | Command |
| :--- | :--- |
| [scripts/clinical_outcome_analyzer.py](./scripts/clinical_outcome_analyzer.py) | `uv run python scripts/clinical_outcome_analyzer.py` |
| [scripts/test_validation_regulatory.py](./scripts/test_validation_regulatory.py) | `uv run python -m unittest -v scripts/test_validation_regulatory.py` |
| [scripts/vv_fmea_checker.py](./scripts/vv_fmea_checker.py) | `uv run python scripts/vv_fmea_checker.py` |

References: [merged-gait-robot-validation-regulatory-playbook.md](./references/merged-gait-robot-validation-regulatory-playbook.md) · [01-hil-bench-and-fault-injection.md](./references/01-hil-bench-and-fault-injection.md) · [02-regulatory-tracks-fmea-and-iec62304.md](./references/02-regulatory-tracks-fmea-and-iec62304.md) · [03-clinical-trial-protocol-and-outcomes.md](./references/03-clinical-trial-protocol-and-outcomes.md)
