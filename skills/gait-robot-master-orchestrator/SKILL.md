---
name: gait-robot-master-orchestrator
description: >-
  Single-command end-to-end master orchestrator, ASME V&V 40-2018 /
  NASA-STD-7009A 16-corner worst-case uncertainty auditor, HIL bench residual
  validator, cross-domain consistency checker, human tape-out sign-off gate,
  and repo-wide 28-skill reliability certification runner. Propagates one
  patient/product Single Source of Truth (SSOT) manifest with SHA-256 checksums
  across Groups A-E (control/ROS 2, mechanics/CAD/assembly, PCB/harness/SI/thermal,
  BLE/RF-EMC, MuJoCo/anatomical pHRI/MFDS-FDA-EU MDR/IEC 62304 CM). Use whenever
  a user asks to design or generate a complete wearable gait robot from a single
  prompt, audit cross-skill reliability, run worst-case tolerance sweeps, or
  compare simulation predictions against physical HIL bench data.
  KO: 헤비/노말/라이트 로봇, 신규 로봇 전체 생성, 샘플 제작, SSOT, 전체 검수.
---

# Gait Robot Master Orchestrator & Reliability Assurance (`v1.51.0`)

Top-level orchestration and engineering trust layer unifying all **19 consolidated full-stack skills (153 scripts)** across Domains A–E under one reproducible **Single Source of Truth (`robot_ssot_manifest.json`)**.

## 1. Six-Stage One-Command Pipeline

| Stage | Domains Executed | Real Outputs & Hard Gates |
| :--- | :--- | :--- |
| **1. SSOT Derivation** | Patient & product profile (`heavy_48v_gait_assist`, `complete_sci_12dof`, `stroke_hemiparesis_6dof`, `foot_drop_afo`, `parkinsons_fog_hip`, `cp_crouch_knee`, `lightweight_daily_hip`) | Winter (2009) anthropometry, gear ratios, nominal voltage (`48 V` / `21.6 V`), skin limit (`41.0°C`), IEC 62304 class |
| **2. Group A–E Subprocess Execution** | Real CLI runs across **all 19 consolidated full-stack skills (153 scripts)** (SW/ROS 2/RL/HiLO/Vision/AI, Mechanics/Bearings/Materials/DFM/CAD/Cutaway/Assembly, Harness/Battery/SI/PCB/Thermal, FOC/BLE/EMC, MuJoCo/Anatomical/V&V/MedCert/IEC 62304 CM/Red-Team Critic) | Isolated artifacts under `out_dir/stages/<group>_<step>/` with exact return-code tracking |
| **3. ASME V&V 40 16-Corner Sweep** | `{hot_cu_105c, eol_pack_esr_1p25, gear_eff_drop_0p92, patient_mass_1p10}` + cuff misalignment (`±5 mm`), fabric friction (`±25%`), MAS 3 impulse | Verifies `Iq`, `SVPWM ≤ 92%`, `V_bus_min`, `T_skin ≤ 41.0°C`, `P_skin ≤ 35 kPa`, `SF_static ≥ 2.0` on all 16/16 corners |
| **4. Physical HIL Protocol & Residuals** | Emits 8-test dynamometer bench protocol (`hil_bench_protocol.json`, `hil_bench_template.csv`) + Sim-vs-HIL RMSE comparator | `Torque/Current RMSE ≤ 5%`, `V_bus error ≤ 3%`, `E-Stop STO ≤ 5.0 ms`, `T_skin ≤ 41.0°C` |
| **5. Cross-Domain & Human Sign-Off** | 10 hard cross-domain consistency gates + SHA-256 checksums for every artifact | `robot_ssot_manifest.json`, `ORCHESTRATION_SUMMARY.md`, `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md` |
| **6. Repo-Wide 29-Skill Certification** | `verify_all_skills_reliability.py` wired directly into `.github/workflows/ci.yml` | Frontmatter, `py_compile`, stdlib isolation, manifest parity, live **triple-flagship** runs (`NORMAL`/`LIGHT`/`HEAVY`), **Rules 1–18**, root `AGENTS.md`/`CLAUDE.md`, **7/7 production PCB datasheet/connector/`PCB↔SCH` parity**, **11/11 real B-Rep dossier SVGs**, **15/15 Shift-Left contract gate** (incl. `SL-15` Red-Team Critic) |

## 2. Quick-Start CLI (`uv`-First, Pure Python 3 Stdlib)

```bash
# 1) Generate a complete end-to-end robot engineering package from ONE profile
uv run python skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py \
  --profile complete_sci_12dof --height-cm 175 --mass-kg 95 --foot-eu 42 \
  --markets MFDS,FDA,EU_MDR --out-dir ./sci_robot_package

# 2) Run lightweight (< 3 kg) daily wearable full-stack orchestration
uv run python skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py \
  --profile lightweight_daily_hip --height-cm 170 --mass-kg 70 --foot-eu 40 \
  --out-dir ./gaitlite_package

# 3) Run ASME V&V 40 16-corner tolerance sweep + HIL bench template generator
uv run python skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py \
  --profile complete_sci_12dof --out-dir ./hil_out

# 4) Compare measured physical HIL CSV against simulation predictions
uv run python skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py \
  --hil-csv ./measured_hil_run.csv --profile complete_sci_12dof

# 5) Run repo-wide 19-skill reliability certification (same gate run in CI)
uv run python skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py
# 6) Run Shift-Left 15-gate cross-domain contract check (incl. SL-15 Red-Team Critic; also wired into pre-commit & CI)
uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py
bash scripts/install_shift_left_hooks.sh
```

## 3. Executable Scripts & References

| File | Purpose |
| :--- | :--- |
| [scripts/master_robot_orchestrator.py](./scripts/master_robot_orchestrator.py) | Single-command SSOT builder, real subprocess runner across Groups A–E, SHA-256 manifest, 10-gate consistency audit & human sign-off checklist |
| [scripts/reliability_and_hil_trust_auditor.py](./scripts/reliability_and_hil_trust_auditor.py) | ASME V&V 40-2018 16-corner worst-case sweep, 8-test HIL bench protocol/CSV exporter & Sim-vs-HIL residual validator |
| [scripts/verify_all_skills_reliability.py](./scripts/verify_all_skills_reliability.py) | Repo-wide 28-skill CI certification gate (frontmatter, compile, pure-stdlib, manifest parity, dual-flagship end-to-end runs, HIL self-test, **Rules 1–16**, **7/7 `samples/` PCB datasheet/connector/inter-board/`PCB↔SCH` parity**, **11/11 zero-stale-Rev4 B-Rep dossier SVGs**, **14/14 Shift-Left contract gate**) |
| [scripts/shift_left_contract_gate.py](./scripts/shift_left_contract_gate.py) | Fast (`~7 s`) Shift-Left 14-gate cross-domain contract checker (`SL-1..SL-14`): `CAD↔eBOM↔3DP`, `Firmware↔PCB` & DRC, `2×MOPP` keepout pad clearance, clinical safety constants (`≤ 4.27 kPa`), C99 `-Werror`, IP clean-room, portable paths, Markdown links, **AST bug hygiene**, 7-principle gait realism, Part→Module→Full-Assembly parity, fastener stack-up, **Rev 6.7 Back-EMF/power/HV-fuse/PTC safety**, & **SL-14 (`10/10` Gerber/ZIP/IPC-D-356A, `0.000 mm²` outside silkscreen, `100%` mapped ordering BOMs & ECAD↔MCAD STEP fit)** ([docs/36](../../docs/36-shift-left-cross-domain-verification-architecture.md)) |
| [scripts/test_shift_left_contract_gate.py](./scripts/test_shift_left_contract_gate.py) | 10 unit & fault-injection tests covering live repo pass (`14/14`) plus `SL-1`, `SL-3` (incl. `180°` pad rotation), `SL-4` Landis limit, `SL-7` local-path, `SL-9` AST bug & `SL-14` silk/BOM/STEP-fit detection |
| [scripts/test_master_orchestrator_and_reliability.py](./scripts/test_master_orchestrator_and_reliability.py) | 10 unit & live end-to-end integration tests |
| [scripts/agentic_closed_loop_debug_harness.py](./scripts/agentic_closed_loop_debug_harness.py) | Design-Time Agentic closed-loop `Sim -> Observe -> Repair -> Re-Sim` harness, 6 KO/EN zero-shot edge-case MJCF synthesizers, SHA-256 run-time freeze bundle & 3-stage `Sim -> Bench 25% -> Human` C99/C++20 gate ([docs/28](../../docs/28-agentic-robotics-closed-loop-debug-and-sim-to-human-gate.md)) |
| [scripts/test_agentic_closed_loop_debug_harness.py](./scripts/test_agentic_closed_loop_debug_harness.py) | 8 unit tests: KO/EN edge-case synthesis, self-healing convergence, IEC 80601-2-78 ceilings, bypass blocks, SHA-256 tamper check & live `clang`/`clang++ -Werror` parity |
| [references/02-design-time-agentic-and-sim-to-human-gate.md](./references/02-design-time-agentic-and-sim-to-human-gate.md) | Two-phase **Design-Time Agentic / Run-Time Deterministic** architecture (Rule 14) & 3-stage protection gate |
| [references/01-asme-vv40-uncertainty-hil-and-reliability-assurance.md](./references/01-asme-vv40-uncertainty-hil-and-reliability-assurance.md) | Mathematical equations, V&V 40 credibility framework, HIL thresholds & AI-vs-human tape-out boundary |

## 4. Clean-Room Originality & Anti-Imitation Policy (`docs/34`)

Every robot generated through this orchestrator **must be an original, clean-room, first-principles design** — never an imitation of commercial prototypes or existing exoskeleton trade dress, silhouettes, or patented third-party closure mechanisms.

- **Anti-Imitation Gate:** Run `uv run python skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py --scan-repo` to block competitor robot naming/imitation cues and trademarked closure lock-ins in non-regulatory skills, CAD scripts, and firmware.
- **Generic Open Hardware Terminology:** Use `cam-ratchet ladder strap`, `twin-tab quick-release buckle`, `hook-and-loop strap`, and ISO/DIN fasteners rather than patented brand-specific assemblies.
- **Legal Boundary:** Engineering clean-room hygiene reduces obvious copyright/trademark/patent hazards, but **does not constitute legal advice** or replace a formal **Freedom-to-Operate (FTO)** search by a registered patent attorney before commercial production.

## 5. Honest AI vs. Physical Verification Boundary

Every generated package automatically emits `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`. Passing all digital gates (`10/10` cross-domain + `16/16` V&V 40 corners + `12/12` IEC 62304 CM) proves **internal engineering coherence and simulation credibility** — it does **not** replace physical HIL dynamometer testing, manufacturing DFM/datasheet 1:1 inspection, accredited `IEC 60601-1 / 60601-1-2 / 80601-2-78` lab testing, `ISO 10993` biocompatibility, or regulatory approval (`MFDS / FDA / EU MDR`).
