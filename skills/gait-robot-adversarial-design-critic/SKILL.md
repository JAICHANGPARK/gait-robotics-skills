---
name: gait-robot-adversarial-design-critic
description: >-
  Red-Team adversarial design critic and flaw hunter for wearable gait
  rehabilitation and assistive robots. Ruthlessly critiques CAD assemblies,
  3-axis length adjustment, coronal leg/ankle alignment, motor coils and
  power-off brakes, cooling fan rotor kinematics, cable pass-through grommets,
  ECAD/MCAD physical fit, DRC/ERC, orthotic ulcer pressure, anti-3DP structural
  paths, ISO drawings, C99/C++20 firmware, URDF/MJCF, 3MF plates, and human
  safety boundaries across 12 attack vectors (CRIT-01..CRIT-12). Use whenever
  a user asks for 설계 비판, 비평, 설계 미스, 누락 검토, 레드팀, 적대적 감사,
  adversarial design critic, red-team review, flaw hunter, or completeness
  audit before releasing or claiming a robot design is complete.
---

# Gait Robot Adversarial Design Critic (Red-Team Flaw Hunter)

**"Assume the design is broken until proven otherwise."**

This skill operates as an independent, adversarial engineering reviewer (**Red-Team Critic**) that actively tries to break any wearable gait robot design—whether generated from a prompt, assembled in `samples/<robot>/`, or described in a custom `--spec-json`—before it ever reaches fabrication, animation release, or HIL bench testing.

## 1. Twelve Adversarial Attack Vectors (`CRIT-01..CRIT-12`)

| ID | Domain | Attack Vector | Default Failure Severity |
| :--- | :--- | :--- | :---: |
| **CRIT-01** | Mechanics | **3-Axis Length Adjustment & Neutral-Axis Detent** (waist + thigh + shank telescoping; `Y`-axis detent pin) | `CRITICAL` |
| **CRIT-02** | Alignment | **Coronal Straight-Leg & Ankle Alignment** (blocks `> 15 mm` ankle kink; clinical lever arm `≤ 70 mm`) | `CRITICAL` |
| **CRIT-03** | Actuator | **Motor Internals & Power-Off Holding Brake** (stator/copper coils, rotor, gearbox, holding brake on `≥ 48 V` / SCI) | `CRITICAL` |
| **CRIT-04** | Thermal | **Active Shrouded Cooling & Fan Kinematics** (stationary housing + spinning impeller only; `≤ 41/43°C` shroud) | `CRITICAL` |
| **CRIT-05** | Harness | **Cable Routing, Grommets, Pass-Through Holes & Covers** (zero clipping; protective outer shells) | `MAJOR` |
| **CRIT-06** | Deliverables | **Full-Stack Deliverable Completeness** (`.step`, `.stl`, `.3mf`, `.glb`, `.kicad_pcb/.sch`, Gerber `.zip`, PDF/SVG, guide, BOM, C/C++ firmware, URDF/MJCF, sign-off) | `CRITICAL` |
| **CRIT-07** | ECAD/MCAD | **Physical Fit, DRC/ERC Errors & Standoff Fasteners** (`0.0 mm³` interference, `solid_count == 1`, `0` DRC/ERC errors, `H1..H4` mounts) | `CRITICAL` |
| **CRIT-08** | Biomechanics | **Orthotic Interface, Ulcer Pressure, Pinch Guard & Doffing** (`ISO 10993` liners, `ISO 13854` guards, `< 30 s` doffing, `≤ 4.27 kPa` Landis limit) | `MAJOR` |
| **CRIT-09** | Structure | **Anti-3DP Load Path, Coronal Bearings & Hard Stops** (independent mechanical ROM hard stops, CRB bearings, BWS D-rings on clinical/heavy only) | `MAJOR` |
| **CRIT-10** | Drawings | **ISO Drawing & Documentation Sync** (length-adjustment callouts present; zero stale `Rev 4.0` box-SVG markers) | `MAJOR` |
| **CRIT-11** | Sim & Media | **Simulation, Assembly Video & Visual QA** (MuJoCo report/GIF, Blender QA report/manifest/video) | `MINOR` |
| **CRIT-12** | Governance | **IP Clean-Room, Path Portability & Sign-Off Boundary** (zero hardcoded local-home paths, clean-room terms, human sign-off checklist) | `CRITICAL` |

## 2. Severity & Release Verdicts

- **`CRITICAL`:** Physically unsafe, broken, unbuildable, or fundamentally missing deliverable → **`BLOCK_RELEASE`** (exit code `1` under `--strict`).
- **`MAJOR`:** Engineering omission or documentation/QA gap that risks rework → `CONDITIONAL_FIX` when `major_count >= 3` and `critical_count == 0`.
- **`MINOR`:** Secondary simulation/media polish item → logged in report without blocking HIL bench prep.
- **`READY_FOR_HIL_BENCH`:** `0 CRITICAL` and `< 3 MAJOR` (still requires physical HIL bench + accredited `IEC 60601-1 / 80601-2-78` lab tests before human wear!).

Score starts at `100` and deducts **`-20`** per `CRITICAL`, **`-5`** per `MAJOR`, and **`-2`** per `MINOR` (floored at `0`).

## 3. Quick-Start CLI (`uv`-First, Pure Python 3 Stdlib)

```bash
# 1) Critique all 3 production sample robots (HEAVY / NORMAL / LIGHT)
uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py \
  --all-samples --strict --lang ko

# 2) Critique a single robot directory and save Markdown + JSON reports
uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py \
  --robot-dir samples/heavy-48v-gait-assist --lang ko \
  --json-out samples/heavy-48v-gait-assist/release_dossier/adversarial_critique.json \
  --md-out samples/heavy-48v-gait-assist/release_dossier/ADVERSARIAL_DESIGN_CRITIQUE.md

# 3) Critique a custom design JSON spec before running expensive CAD/PCB builds
uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py \
  --spec-json ./my_robot_spec.json --strict

# 4) Built-in adversarial self-test demo (good vs flawed design)
uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py --demo

# 5) Run unit & fault-injection tests
uv run python -m unittest -v skills/gait-robot-adversarial-design-critic/scripts/test_adversarial_design_critic.py
```

## 4. Executable Scripts & References

| File | Purpose |
| :--- | :--- |
| [scripts/adversarial_design_critic.py](./scripts/adversarial_design_critic.py) | Pure-stdlib 12-vector Red-Team critic (`--robot-dir`, `--all-samples`, `--spec-json`, `--demo`, `--strict`, KO/EN Markdown + JSON) |
| [scripts/test_adversarial_design_critic.py](./scripts/test_adversarial_design_critic.py) | Unit & fault-injection tests verifying defective synthetic designs are blocked and all 3 live repo samples pass `0 CRITICAL` |
| [references/01-adversarial-redteam-critique-rubric.md](./references/01-adversarial-redteam-critique-rubric.md) | Real failure modes & lessons learned powering `CRIT-01..CRIT-12` |

## 5. Honest Verification Boundary

Automated Red-Team critique catches **engineering omissions, geometric regressions, ECAD/MCAD mismatches, stale docs, and missing safety checks** early. Passing `READY_FOR_HIL_BENCH` does **not** replace physical dynamometer HIL testing, native 3D FEA, accredited safety certification, or clinical trials.
