---
name: gait-robot-rl-sim2real
description: >-
  Guides experiment-free Sim-to-Real reinforcement learning (RL) for lower-limb
  gait-rehabilitation exoskeletons and lightweight assistive wearables. Covers
  MDP/observation/action design, biomechanical and metabolic reward shaping,
  AMP gait-style imitation, patient/pHRI/actuator/terrain Domain Randomization,
  RMA adaptation, mandatory Layer-0 Ames HOCBF + NaN/watchdog safety shielding
  around neural policies, and zero-heap static-array C++20/C99 MLP deployment
  with locked weights for clinical compliance. Use when building RL gait
  controllers, reward functions, Domain Randomization configs, or deploying
  shielded neural policies to exoskeleton hardware.
  KO: 강화학습, Sim-to-Real, 도메인 랜덤화, 안전 쉴드, AI/LLM 연동, 음성 코파일럿, 가드레일, 임상 리포트, Edge AI.
---

# Gait Robot Sim-to-Real RL (`gait-robot-rl-sim2real`)

Engineering runbook for training, stress-testing, safety-shielding, and deploying **Sim-to-Real reinforcement learning (RL)** policies for lower-limb gait robots alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robotics-algorithms/SKILL.md), [gait-robot-user-personalization-hilo](../gait-robotics-algorithms/SKILL.md) (for safe per-user HiLO/GP-BO/CMA-ES & Locked-Weight RMA personalization without online weight mutation), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-vision-perception](../gait-robot-vision-perception/SKILL.md), and [gait-robot-interactive-simulator](../gait-robot-interactive-simulator/SKILL.md).

> **Hard Safety & Locked-Weights Invariant:** Neural RL policies **NEVER** drive actuators unguarded. Policies execute strictly in **Layer 1 (`50–200 Hz`)** emitting bounded residual corrections wrapped inside **Layer 0 (`1 kHz`)** deterministic safety (**Ames 2nd-order HOCBF**, non-finite `NaN`/`Inf` guard, inference watchdog, slew-rate limit, hard peak torque clamp, and impairment-matched fallback). **Online weight mutation is strictly forbidden** during human wear — deploy **locked, frozen weights** only after HIL verification.

## 1. RL Safety Boundary Matrix

| Layer | Rate | Component | Output Contract | Fault Guarantee |
| :--- | :---: | :--- | :--- | :--- |
| **Layer 1: Shielded RL Policy** | `50–200 Hz` | Locked compact MLP / RMA policy (residual over nominal gait) | Bounded `Δτ` (`±max_residual_nm`) | `NaN`/`Inf` or timeout (`> 15 ms`) drops policy immediately |
| **Layer 0: Hard-RT Shield** | `1 kHz` | Deterministic C++20/C99 Ames HOCBF + slew/torque clamp | Safe actuator torque `τ_cmd` | Complete SCI: holding-brake/viscous damping; Incomplete: compliant release |

## 2. Supported RL Robot Profiles

| Profile | Target | Obs Dim | Act Dim | Policy / RT Rate | Max Residual | Fallback Policy |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `complete_sci_12dof` | Complete-SCI 12-DOF bilateral exo | `12` | `3` (per leg sagittal) | `100 Hz / 1 kHz` | `±18 Nm` | `holding_brake_damped` |
| `incomplete_qdd_6dof` | Incomplete paralysis 6-DOF QDD | `12` | `3` (per leg sagittal) | `100 Hz / 1 kHz` | `±12 Nm` | `compliant_release` |
| `lightweight_hip_2dof` | `< 3 kg` daily hip wearable | `12` | `2` (L/R hip) | `50 Hz / 1 kHz` | `±8 Nm` | `compliant_release` |

## 3. Five-Step Sim-to-Real RL Workflow

1. **Build MDP, Biomechanical Rewards & Domain Randomization**
   - Run `scripts/rl_env_and_dr_builder.py --profile complete_sci_12dof --episodes 5` to emit `rl_training_config.json` with patient anthropometry, soft-tissue pHRI cuff, actuator latency/friction, ground friction, slope/stair, and push randomization ranges. Read [01-sim2real-rl-architecture-and-rewards.md](./references/01-sim2real-rl-architecture-and-rewards.md) and [02-domain-randomization-and-phri-gap.md](./references/02-domain-randomization-and-phri-gap.md).

2. **Train in Physics Sim (MuJoCo / MJX / Isaac Gym) with Curriculum**
   - Start from flat walking, expand to `±8°` ramps, `0.17 m` stairs, uneven terrain, and push perturbations while penalizing torque smoothness (`Δτ²`), metabolic proxy, and ROM boundary proximity.

3. **Wrap Trained Weights in Deterministic Layer-0 Safety Shield**
   - Run `scripts/rl_policy_shield_and_export.py --profile complete_sci_12dof --demo` to stress-test `nominal_walk`, `severe_dr_push`, and `adversarial_rl_spike` (`+500 Nm` spike + `NaN` injection).

4. **Export Zero-Heap Static-Array C++20 & Embedded C99**
   - Pass `--out-dir <dir>` to emit `rl_shielded_policy.hpp` (`noexcept`, `std::array`) and `rl_shielded_policy.h` (zero `malloc`), compile under `-Wall -Wextra -Werror`, and verify bit-tight numerical parity with Python. Read [03-hocbf-shielded-deployment-and-embedded-export.md](./references/03-hocbf-shielded-deployment-and-embedded-export.md).

5. **Run HIL Bench & Pre-Clinical Validation Before Human Wear**
   - Freeze weights (cryptographic SHA-256 checksum), verify latency `< 0.5 ms` on target MCU/edge computer, run `gait-robot-validation-regulatory` FMEA/HIL gates, and complete formal safety testing.

## 4. Reference Index (Progressive Disclosure)

- [references/01-sim2real-rl-architecture-and-rewards.md](./references/01-sim2real-rl-architecture-and-rewards.md) — Experiment-free Sim-to-Real RL (Luo 2024), residual vs direct actions, metabolic/AMP rewards, RMA latent adaptation.
- [references/02-domain-randomization-and-phri-gap.md](./references/02-domain-randomization-and-phri-gap.md) — Anthropometry, pHRI cuff stiffness/slip, actuator latency/friction, contact & 5-terrain DR ranges.
- [references/03-hocbf-shielded-deployment-and-embedded-export.md](./references/03-hocbf-shielded-deployment-and-embedded-export.md) — Ames HOCBF + NaN/watchdog shield, zero-heap C++20/C99 MLP export, locked-weights IEC 62304 / ISO 14971 compliance.
- [docs/07-humanoid-rl-sim2real-open-source-ecosystem.md](../../docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) — **16 open-source humanoid RL / Sim-to-Real / retargeting / VLA repos** (`IsaacLab`, `mujoco_playground`, `mujoco_menagerie`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `human2humanoid`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2`, flagging legacy Isaac Gym deprecation) mapped to exoskeleton safety.

## 5. Executable Scripts

All scripts use **Python 3 standard library only** (zero PyTorch/JAX dependencies required).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/rl_env_and_dr_builder.py](./scripts/rl_env_and_dr_builder.py) | 3 robot RL profiles, MDP/reward spec, pHRI/actuator/terrain DR builder & deterministic episode sampler | `uv run python scripts/rl_env_and_dr_builder.py --demo` |
| [scripts/rl_policy_shield_and_export.py](./scripts/rl_policy_shield_and_export.py) | Compact MLP + Layer-0 Ames HOCBF/NaN/watchdog shield, 3-scenario stress suite & zero-heap C++20/C99 exporter | `uv run python scripts/rl_policy_shield_and_export.py --demo` |
| [scripts/test_rl_sim2real.py](./scripts/test_rl_sim2real.py) | Unit tests for DR ranges, stress tests, adversarial spike/NaN rejection & live C++20/C99 compile + parity | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |

## 6. Hard RL Safety & Regulatory Checklist

- [ ] **Residual & Bounded Action Space:** RL outputs bounded residual correction `Δτ`, never unbounded actuator commands.
- [ ] **Layer-0 Deterministic Shield Active:** Ames HOCBF ROM clamp, `NaN`/`Inf` rejection, inference watchdog (`≤ 15 ms`), slew limit, and peak torque clamp verified.
- [ ] **Adversarial Stress Tests Passed:** `nominal_walk`, `severe_dr_push`, and `adversarial_rl_spike` (`+500 Nm` + `NaN`) pass with `rom_violations == 0` and `nan_outputs == 0`.
- [ ] **Zero-Heap Fixed-Latency Deployment:** C++20/C99 exported MLP compiles cleanly with `-Wall -Wextra -Werror` and matches Python within `< 1e-6 Nm`.
- [ ] **Locked Weights Only:** No unsupervised online RL weight updates during human clinical wear; freeze and hash weights per **IEC 62304 / ISO 14971 / IEC 80601-2-78** workflows.
- [ ] **Regulatory Disclaimer:** Generated RL configs, shielded policies, and exported headers are for **research, education, simulation, and prototyping only** — clinical deployment requires formal HIL validation and regulatory clearance prior to human use.

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-ai-llm-integration`

| Script / Test | Command |
| :--- | :--- |
| [scripts/edge_ai_and_clinical_report.py](./scripts/edge_ai_and_clinical_report.py) | `uv run python scripts/edge_ai_and_clinical_report.py` |
| [scripts/llm_safety_guardrail.py](./scripts/llm_safety_guardrail.py) | `uv run python scripts/llm_safety_guardrail.py` |
| [scripts/test_ai_llm_integration.py](./scripts/test_ai_llm_integration.py) | `uv run python -m unittest -v scripts/test_ai_llm_integration.py` |

References: [merged-gait-robot-ai-llm-integration-playbook.md](./references/merged-gait-robot-ai-llm-integration-playbook.md) · [01-three-layer-ai-llm-safety-architecture.md](./references/01-three-layer-ai-llm-safety-architecture.md) · [02-edge-ai-intent-vision-rl-and-hilo.md](./references/02-edge-ai-intent-vision-rl-and-hilo.md) · [03-llm-voice-copilot-guardrails-and-clinical-reports.md](./references/03-llm-voice-copilot-guardrails-and-clinical-reports.md)
