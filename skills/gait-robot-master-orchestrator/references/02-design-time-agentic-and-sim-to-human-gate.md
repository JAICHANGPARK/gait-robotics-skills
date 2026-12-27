# Design-Time Agentic Robotics & 3-Stage `Sim -> Bench 25% -> Human` Gate (`docs/28`)

Reference guide for [`scripts/agentic_closed_loop_debug_harness.py`](../scripts/agentic_closed_loop_debug_harness.py).

## 1. Two-Phase Architecture Invariant (Rule 14)

- **Design-Time (Agentic Robotics):** Agents freely synthesize zero-shot edge-case MuJoCo scenarios, execute closed-loop `Sim -> Observe -> Repair -> Re-Simulate` iterations, and verify all physical invariants (`T_skin <= 41.0°C`, `SVPWM <= 92%`, `16/16 ASME V&V 40` corners).
- **Run-Time (Deterministic Medical Execution):** Zero online LLM code mutation during human wear (`IEC 80601-2-78` / `IEC 62304` / `FDA PCCP`). Only a **SHA-256-frozen** zero-heap C99/C++20 bundle may run on hardware.

## 2. Six Zero-Shot Edge-Case Archetypes

`door_threshold`, `wet_tile_slip`, `narrow_stair_turn`, `elevator_gap`, `low_chair_sts`, and `lateral_shove_spasm` — triggered from Korean or English prompts with regex overrides for obstacle height (`cm`/`mm`), friction `mu`, patient mass (`kg`), and lateral force (`N`).

## 3. Three-Stage Hardware Protection Gate

| Stage | Requirements | Max Torque Scale |
| :--- | :--- | :---: |
| **`SIM_ONLY`** | Converged sim, all invariants pass, `T_skin <= 41°C`, `SVPWM <= 92%`, `16/16 VV40` | `0.00×` |
| **`BENCH_25PCT`** | `SIM_ONLY` + `estop <= 5.0 ms`, `RMSE <= 5.0%`, `zero_uncommanded_motion` | **`0.25×`** |
| **`HUMAN_VERIFIED`** | `BENCH_25PCT` + valid SHA-256 freeze manifest (`online_llm_mutation_allowed == false`) + `clinician_signoff == true` | `1.00×` |
