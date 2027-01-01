---
name: gait-robot-user-personalization-hilo
description: >-
  Personalizes gait-assistance and rehabilitation exoskeleton parameters per
  individual user or patient — covering BOTH healthy daily walkers and 6
  clinical gait disorders (complete_sci, stroke_hemiparesis, foot_drop,
  cp_crouch, parkinsons_fog, geriatric_frailty) — using Safe-Bounded
  Human-in-the-Loop Optimization (HiLO: pure-stdlib RBF Gaussian Process
  Bayesian Optimization & Diagonal CMA-ES), 3-minute baseline calibration,
  Locked-Weight RMA context adaptation (SHA-256 frozen weights compliant with
  FDA AI/ML PCCP & IEC 62304), multi-session rehabilitation weaning (Perera
  2006 MCID), immediate safety rollback guards, and zero-heap C99/C++20 user
  profile export. Use whenever the user asks about 사용자별 개인화, 환자별 파라미터
  조정, HiLO, Bayesian Optimization, CMA-ES, 온라인 학습 대안, 보행 적응, or
  rehabilitation progression/weaning.
  KO: 개인화, 사용자 맞춤, 환자별 파라미터 최적화, HiLO.
---

# Gait Robot User Personalization & Safe HiLO (`gait-robot-user-personalization-hilo`)

Per-user / per-patient gait personalization engine in **Group A** completing the **28-skill full-stack suite** alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robot-active-control-software/SKILL.md), [gait-robot-rl-sim2real](../gait-robot-rl-sim2real/SKILL.md), and [gait-robot-ai-llm-integration](../gait-robot-ai-llm-integration/SKILL.md).

> **Mandatory Safety & Regulatory Invariant (IEC 80601-2-78 / IEC 62304 / FDA AI/ML PCCP):**
> **Never mutate neural network weights online during human wear.** Personalization adjusts ONLY **6 bounded low-dimensional physical assist-waveform parameters** (`onset_pct`, `peak_pct`, `rise_pct`, `fall_pct`, `peak_torque_nm`, `asym_lr_ratio`) inside strict Layer-0 clinical safety boxes (`max_delta_per_trial` slew limit + immediate `SAFETY_ROLLBACK` on discomfort, ROM violation, foot drag, spasm, or `> 41°C` skin temp), paired with a **cryptographically SHA-256-locked RMA context encoder**.

## 1. When to Use This Skill vs. Neighboring Group A Skills

| Need | Primary Skill |
| :--- | :--- |
| Base gait control (Rancho 8-phase, Emken AAN, FSM, turning/recovery, odometry, EKF/LQR) | [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md) |
| Offline Sim-to-Real RL training, Domain Randomization & locked MLP policy shielding | [gait-robot-rl-sim2real](../gait-robot-rl-sim2real/SKILL.md) |
| Voice/LLM therapist co-pilot delta guardrails & grounded SOAP reporting | [gait-robot-ai-llm-integration](../gait-robot-ai-llm-integration/SKILL.md) |
| **Per-user 3-min calibration, Safe-Bounded HiLO (GP-BO / CMA-ES), Locked-Weight RMA, multi-session weaning & C99/C++20 `user_profile` export** | **`gait-robot-user-personalization-hilo` (this skill)** |

## 2. Supported User & Patient Profiles (`7` Profiles)

| Profile Key | Use Case | Min Assist Floor | Max Single-Trial Torque Step |
| :--- | :--- | :---: | :---: |
| `healthy_daily_walk` | `< 3 kg` daily walking assist (individual pace/stride) | `10%` | `±3.0 Nm` |
| `complete_sci` | Complete SCI AIS A/B (non-collapse protection) | **`60%` (locked)** | `±5.0 Nm` |
| `stroke_hemiparesis` | Unilateral L/R asymmetry & paretic knee/hip support | `20%` | `±4.0 Nm` |
| `foot_drop` | Mid-swing dorsiflexion clearance boost | `10%` | `±2.5 Nm` |
| `cp_crouch` | Knee extension & crouch correction | `25%` | `±3.5 Nm` |
| `parkinsons_fog` | Cueing & hip-flexion FOG breakthrough | `15%` | `±3.0 Nm` |
| `geriatric_frailty` | Gentle balance & endurance assist | `10%` | `±2.5 Nm` |

## 3. Five-Step Personalization Workflow

1. **Run 3-Minute Baseline Calibration** — Capture natural cadence, L/R step asymmetry (`%`), swing MTC clearance, and anthropometry to build a safe individualized starting point $\theta_0$.
2. **Optimize Assist Waveform via Safe-Bounded HiLO (`bo` or `cmaes`)** — Tune the 6 physical waveform parameters over 10–25 walking bouts minimizing composite cost (effort/metabolic proxy + Robinson SI asymmetry + low MTC penalty + discomfort). Every proposal is clamped to `[lo, hi]` and single-trial slew bounds.
3. **Automatic Safety Rollback Guard** — Any trial triggering `rom_violation`, `foot_drag`, `spasm_triggered`, `skin_temp_c > 41.0`, or `discomfort_0_10 >= 4.0` triggers immediate `SAFETY_ROLLBACK` to `best_safe_theta`.
4. **Adapt Continuously via Locked-Weight RMA Context Encoder** — Verify `WEIGHTS_SHA256` before every inference and emit bounded `Δτ_trim` from a 5D rolling gait window (zero online weight mutation).
5. **Track Multi-Session Weaning & Export C99/C++20 Profile** — Apply Perera (2006) MCID (`+0.10 m/s`) across weeks to safely step down assistance (never below `min_assist_floor_pct`), then export `user_profile.json`, `hilo_user_profile.h`, and `hilo_user_profile.hpp`.

## 4. Reference & Executable Scripts (Pure Python 3 Stdlib)

- [references/01-hilo-bo-cmaes-and-rma-personalization.md](./references/01-hilo-bo-cmaes-and-rma-personalization.md) — HiLO theory (Zhang 2017 *Science*, Ding 2018 *Sci. Robotics*, Slade 2022 *Nature*), GP-BO vs CMA-ES math, Locked-Weight RMA, FDA PCCP & multi-session weaning.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/hilo_personalization_engine.py](./scripts/hilo_personalization_engine.py) | 3-min calibration, GP-BO / Diagonal CMA-ES HiLO supervisor with rollback, Locked-Weight RMA, weaning planner & C99/C++20 profile exporter | `uv run python scripts/hilo_personalization_engine.py --demo --profile stroke_hemiparesis --optimizer bo --out-dir ./user_profile_out` |
| [scripts/test_hilo_personalization.py](./scripts/test_hilo_personalization.py) | 10 unit tests covering BO/CMA-ES convergence for distinct users, slew limits, safety rollback, RMA SHA-256 tamper check, SCI `60%` floor & live `clang`/`clang++` `-Werror` parity | `uv run python -m unittest -v scripts/test_hilo_personalization.py` |

## 5. Mandatory Disclaimer

Generated personalization engines, profiles, and C99/C++20 headers are for **research, simulation, education, and engineering prototyping only**. Clinical use on human patients requires accredited **IEC 80601-2-78 / IEC 62304 / ISO 14971** verification, IRB/IND approval, and formal **MFDS / FDA / EU MDR** regulatory clearance.
