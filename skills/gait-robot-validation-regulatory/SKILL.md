---
name: gait-robot-validation-regulatory
description: >-
  Guides verification & validation (V&V), HIL dynamometer bench testing, fault
  injection, ISO 14971 FMEA risk management, IEC 60601-1 / IEC 80601-2-78 /
  IEC 62304 medical-device compliance vs ISO 13482 personal-care compliance,
  IRB clinical trial protocols, and MCID/symmetry gait outcome analysis for
  lower-limb rehabilitation and assistive robots. Use before human trials, when
  writing test plans or FMEA tables, or when evaluating pre/post patient gait data.
  Use when designing, auditing, or generating deliverables for this domain. KO: V&V, FMEA, HIL 벤치 테스트, ISO 5363, 임상 검증.
---

# Gait Robot Validation, Regulatory & Clinical Trials

Pre-human-trial verification, risk management, regulatory routing, and clinical evaluation runbook inside the 28-skill full-stack suite alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robot-active-control-software/SKILL.md), [gait-robot-ros2-integration](../gait-robot-ros2-integration/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md), [gait-robot-lightweight-daily-wearable](../gait-robot-lightweight-daily-wearable/SKILL.md), [gait-robot-interactive-simulator](../gait-robot-interactive-simulator/SKILL.md), [gait-robot-ai-llm-integration](../gait-robot-ai-llm-integration/SKILL.md), [gait-robot-vision-perception](../gait-robot-vision-perception/SKILL.md), [gait-robot-rl-sim2real](../gait-robot-rl-sim2real/SKILL.md), [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md), and [gait-robot-materials-and-components](../gait-robot-materials-and-components/SKILL.md).

## 1. Dual-Track Regulatory Routing Matrix

| Product Track | Target Market & Claim | Core Safety / Quality Standards | Key Pre-Launch Evidence |
| :--- | :--- | :--- | :--- |
| **Medical Rehabilitation / Therapeutic Robot** | Hospitals, clinics, prescribed SCI/stroke/CP therapy | **IEC 60601-1** (`2×MOPP`, Type BF), **IEC 60601-1-2** (EMC), **IEC 80601-2-78:2019+AMD1:2024**, **IEC 62304**, **ISO 14971** | Certified lab safety/EMC report, software lifecycle traceability, IRB clinical efficacy (FDA / MFDS / CE MDR) |
| **Personal Care / Daily Walking Assist Robot** | Non-medical wellness, daily mobility/exercise assist | **ISO 13482** (physical assistant robots), electrical/battery safety, EMC | Force/torque limits, pinch/thermal safety, human-factors usability & durability tests |

## 2. Five-Step V&V & Clinical Readiness Workflow

1. **HIL Dynamometer Bench & Fault Injection**
   - Verify torque RMSE `< ±5%`, closed-loop bandwidth, unpowered QDD backdriving torque `< 0.5 Nm`, E-Stop latency `< 50 ms`, and inject sensor/bus/power faults before any human wear. Read [01-hil-bench-and-fault-injection.md](./references/01-hil-bench-and-fault-injection.md).

2. **Risk Management (ISO 14971 FMEA) & Software Lifecycle (IEC 62304)**
   - Score every hazard (`Severity × Probability` pre- and post-mitigation). Trace safety-critical requirements (SafetySupervisor, STO, ROM walls) to automated unit/HIL tests. Read [02-regulatory-tracks-fmea-and-iec62304.md](./references/02-regulatory-tracks-fmea-and-iec62304.md).

3. **IRB Clinical Protocol Design**
   - Define AIS/GMFCS/FAC inclusion & exclusion criteria, habituation sessions, safety stopping criteria, and blinded/cross-over assessment windows. Read [03-clinical-trial-protocol-and-outcomes.md](./references/03-clinical-trial-protocol-and-outcomes.md).

4. **Analyze Pre/Post Gait Outcomes**
   - Evaluate 10MWT speed gain against **Perera et al. (2006) MCID** (`0.05 m/s` small, `0.10 m/s` substantial), Robinson Symmetry Index, Patterson Swing-Time Ratio, MTC fall-risk rate (`< 1.5 cm`), CoT, and SUS usability.

5. **Enforce Launch Gate Scripts**
   - Run `scripts/vv_fmea_checker.py` and `scripts/clinical_outcome_analyzer.py` to generate auditable JSON gate reports.

## 3. Reference Index (Progressive Disclosure)

- [references/01-hil-bench-and-fault-injection.md](./references/01-hil-bench-and-fault-injection.md) — Dynamometer bench KPIs, 1M-cycle fatigue, fault injection matrix, E-Stop & SCI descent checks.
- [references/02-regulatory-tracks-fmea-and-iec62304.md](./references/02-regulatory-tracks-fmea-and-iec62304.md) — Medical vs personal-care tracks, starter exoskeleton FMEA hazard table, IEC 62304 traceability.
- [references/03-clinical-trial-protocol-and-outcomes.md](./references/03-clinical-trial-protocol-and-outcomes.md) — IRB study structure, Perera (2006) MCID, symmetry/MTC/CoT clinical outcome battery.

## 4. Executable Verification Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/vv_fmea_checker.py](./scripts/vv_fmea_checker.py) | ISO 14971 FMEA scorer, HIL bench validator, **`evaluate_structural_prehuman_gate`**, **`evaluate_iso5363_walking_raca_gate`** (`ISO 5363:2024`), **`evaluate_human_interface_biomech_gate`** (`32 mmHg` cuff, `ISO 13854` gap, `65 dB(A)`), plus **`--spec-json` / `--out`** CLI | `uv run python scripts/vv_fmea_checker.py --demo` |
| [scripts/clinical_outcome_analyzer.py](./scripts/clinical_outcome_analyzer.py) | Pre/post Robinson SI, Patterson Ratio, MTC risk rate, and 10MWT Perera MCID analyzer | `uv run python scripts/clinical_outcome_analyzer.py --demo` |
| [scripts/test_validation_regulatory.py](./scripts/test_validation_regulatory.py) | Unit tests for FMEA mitigation, HIL gate failures, MCID classification, and symmetry math | `uv run python -m unittest -v scripts/test_validation_regulatory.py` |

## 5. Pre-Human-Trial Launch Gate Checklist

- [ ] **All High-Severity FMEA Hazards Mitigated:** Residual risk score meets acceptable threshold with verified evidence.
- [ ] **HIL Bench Passed:** Torque RMSE `< 5%`, 1 kHz `p99.9` jitter `< 0.5 ms`, QDD backdriving `< 0.5 Nm`, skin temp `≤ 41°C`, E-Stop `< 50 ms`.
- [ ] **Fault Injection Verified:** Encoder jump, IMU freeze, bus drop, and phase-open tests trigger deterministic safe fallback.
- [ ] **Mechanical Hard Stops & Quick Release:** Tested unpowered (`< 30 s` doffing for rehab, `< 60 s` daily wear).
- [ ] **Structural Fracture, Fatigue & Anti-3DP Gate:** `evaluate_structural_prehuman_gate()` PASS — no 3D-printed thermoplastics in load paths, `SF_static ≥ 2.5` (`2.5×BW`), `SF_fatigue ≥ 1.5` (`10⁷` notched), native **3D FEA completed**, plus physical **`2.5×BW` dummy static** and **`1M`-cycle fatigue** bench tests passed before any human wear.
- [ ] **Regulatory & Ethics Gate:** Formal **IRB approval**, accredited safety/EMC lab reports, and regulatory submission (FDA/MFDS/CE MDR) completed before clinical marketing.
