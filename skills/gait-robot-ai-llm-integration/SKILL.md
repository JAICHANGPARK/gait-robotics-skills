---
name: gait-robot-ai-llm-integration
description: >-
  Guides safe, deterministic integration of Edge AI (TCN/Transformer intent &
  FOG prediction, RGB-D vision terrain look-ahead, Sim-to-Real RL, HiLO
  personalization) and LLMs/VLMs (voice therapist/patient co-pilot, bounded
  JSON tool-calling, grounded clinical gait report generation) into lower-limb
  rehabilitation and wearable assistive robot software. Enforces a strict
  3-layer safety separation keeping LLMs completely outside 1 kHz real-time
  and raw-torque loops, validates every LLM tool call with deterministic
  delta/permission/prompt-injection guardrails, budgets edge NPU/GPU/CPU
  latency, and supports local-first quantized deployment for patient privacy.
  Use when adding AI, ML, RL, VLM, LLM voice co-pilots, or automated clinical
  gait reporting to gait robots.
  KO: AI/LLM 연동, 음성 코파일럿, 가드레일, 임상 리포트.
---

# Gait Robot AI & LLM Integration (Safe 3-Layer Architecture)

Engineering runbook for integrating **Edge AI / RL / Vision** and **supervisory LLMs / VLMs** cleanly and safely alongside [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-active-control-software](../gait-robot-active-control-software/SKILL.md), [gait-robot-user-personalization-hilo](../gait-robot-user-personalization-hilo/SKILL.md) (for bounded HiLO/GP-BO/CMA-ES & Locked-Weight RMA user personalization), [gait-robot-ros2-integration](../gait-robot-ros2-integration/SKILL.md), and [gait-robot-validation-regulatory](../gait-robot-validation-regulatory/SKILL.md).

> **Hard Safety Invariant:** LLMs/VLMs **NEVER** output raw motor torques (`Nm`) or sit inside the `1 kHz` real-time control loop. Every Edge AI / RL / LLM output must pass through deterministic safety boundaries (**Ames HOCBF**, **IEC 80601-2-78** supervisor, and bounded JSON tool-call guardrails).

## 1. Three-Layer AI / LLM Safety Separation Matrix

| Layer | Loop Rate | Allowed Models | Permitted Output | Failure Guarantee |
| :--- | :---: | :--- | :--- | :--- |
| **Layer 0: Hard-RT Safety** | `1–40 kHz` | **Zero AI / Zero LLM** (deterministic C++20/C99) | Motor PWM/FOC, STO, Ames HOCBF, slew/torque clamps, watchdog | Always active regardless of Layer 1/2 crashes |
| **Layer 1: Edge AI & RL** | `20–200 Hz` | TCN/Tiny-Transformer intent & FOG, RGB-D stair/ramp look-ahead, Sim-to-Real RL (Luo 2024) | Continuous gait phase, terrain hint, bounded target trajectory (wrapped in Layer 0 HOCBF) | Watchdog reverts to classical nominal gait controller |
| **Layer 2: Supervisory LLM / VLM** | `0.1–1 Hz` / Offline | Local-first quantized LLM/VLM (or HIPAA/PIPA-compliant API) | Bounded JSON tool calls (`Δassist`, `Δkp`, `cadence_cap`, `terrain_hint`, `trigger_safe_stop`), grounded SOAP clinical report | Timeout/disconnect causes **zero interruption** to walking |

## 2. Five-Step AI / LLM Integration Workflow

1. **Enforce Strict 3-Layer Isolation**
   - Separate deterministic `1 kHz` safety (`Layer 0`), bounded Edge AI/RL (`Layer 1`), and asynchronous supervisory LLM/VLM (`Layer 2`). Read [01-three-layer-ai-llm-safety-architecture.md](./references/01-three-layer-ai-llm-safety-architecture.md).

2. **Budget Edge AI Latency, RAM & Power**
   - Run `scripts/edge_ai_and_clinical_report.py --demo` to verify total Edge AI inference fits inside `≤ 70%` of the mid-level control period on `stm32n6_npu`, `jetson_orin_nano`, or `rpi5_cpu`. Read [02-edge-ai-intent-vision-rl-and-hilo.md](./references/02-edge-ai-intent-vision-rl-and-hilo.md).

3. **Bind Bounded JSON Tool-Calling Schemas**
   - Restrict LLMs strictly to the 5 allowlisted tools emitted by `scripts/llm_safety_guardrail.py --list-tools` (`set_assist_delta`, `request_terrain_hint`, `set_cadence_cap`, `trigger_safe_stop`, `generate_session_summary`).

4. **Validate Every Tool Call with Deterministic Guardrails**
   - Block prompt injections (`ignore previous`, `disable_sto`, `raw_torque`, `bypass_hocbf`), reject low confidence (`< 0.75`), enforce impairment permissions (`complete_sci` cannot drop assist `< 60%`), clamp single-step deltas (`|Δassist| ≤ 10%`, `|Δkp| ≤ 15%`), require confirmation for stair transitions, and allow zero-delay `trigger_safe_stop`. Read [03-llm-voice-copilot-guardrails-and-clinical-reports.md](./references/03-llm-voice-copilot-guardrails-and-clinical-reports.md).

5. **Generate Grounded Post-Session Clinical Reports**
   - Compute exact KPIs (Perera 2006 MCID, Robinson SI, MTC risk, FOG count, skin temperature) in deterministic Python **before** passing the locked JSON block to an LLM for clinician-readable SOAP summaries.

## 3. Reference Index (Progressive Disclosure)

- [references/01-three-layer-ai-llm-safety-architecture.md](./references/01-three-layer-ai-llm-safety-architecture.md) — 3-layer separation, fail-independence, local-first quantized privacy (HIPAA/PIPA), SaMD change-control scope.
- [references/02-edge-ai-intent-vision-rl-and-hilo.md](./references/02-edge-ai-intent-vision-rl-and-hilo.md) — TCN/Transformer intent & FOG prediction, RGB-D terrain look-ahead, Sim-to-Real RL inside HOCBF, HiLO personalization.
- [references/03-llm-voice-copilot-guardrails-and-clinical-reports.md](./references/03-llm-voice-copilot-guardrails-and-clinical-reports.md) — JSON tool schemas, guardrail rules, impairment permissions, Korean/English voice examples, grounded SOAP reports.

## 4. Executable Scripts

All scripts use **Python 3 standard library only** (zero API keys or ML frameworks required).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/llm_safety_guardrail.py](./scripts/llm_safety_guardrail.py) | 5 bounded JSON tool schemas, deterministic guardrail validator, offline KO/EN voice command parser | `uv run python scripts/llm_safety_guardrail.py --demo` |
| [scripts/edge_ai_and_clinical_report.py](./scripts/edge_ai_and_clinical_report.py) | Edge NPU/GPU/CPU latency/RAM/thermal budgeter + deterministic Perera MCID clinical report prompt builder | `uv run python scripts/edge_ai_and_clinical_report.py --demo` |
| [scripts/test_ai_llm_integration.py](./scripts/test_ai_llm_integration.py) | Unit tests for schemas, delta clamping, injection rejection, `complete_sci` locks, E-Stop bypass, Edge budget & MCID report | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |

## 5. Hard AI / LLM Safety & SaMD Checklist

- [ ] **No LLM in 1 kHz / Raw-Torque Path:** Zero motor commands generated directly by an LLM or VLM.
- [ ] **Deterministic Guardrails Active:** Allowlist, delta clamp, confidence floor (`≥ 0.75`), impairment permission lock, and stair confirmation gate verified.
- [ ] **Immediate E-Stop Path:** `"비상정지"` / `trigger_safe_stop` bypasses confirmation/confidence gates (paired with physical NC E-Stop!).
- [ ] **Fail-Independent Operation:** Walking continues safely via Layer 0/1 if the LLM crashes, times out, or loses connectivity.
- [ ] **Grounded Clinical Numbers:** All KPIs computed deterministically prior to LLM prose generation (no fabricated metrics).
- [ ] **Privacy & Regulatory Disclaimer:** Prefer local/on-prem quantized models for patient telemetry (HIPAA/PIPA). Generated AI/LLM designs and scripts are for **education, research, simulation, and prototyping** — clinical AI/ML requires formal **IEC 62304 / ISO 14971 / SaMD regulatory approval** prior to human use.
