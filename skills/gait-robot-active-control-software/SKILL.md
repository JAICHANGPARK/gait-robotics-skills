---
name: gait-robot-active-control-software
description: >-
  Synthesizes and generates deterministic active control software for lower-limb
  rehabilitation and assistive gait robots. Covers 2-DOF Lagrangian inverse
  dynamics and Computed Torque Control (CTC), zero-torque transparency,
  Ohnishi/Kong Disturbance Observers (DOB), Han ADRC/Linear ESO,
  Westervelt/Harib Hybrid Zero Dynamics (HZD) Bézier virtual constraints,
  C1-continuous Rancho 8-phase gain scheduling, Ames 2nd-order HOCBF safety
  filters, and zero-heap-allocation C++20 (ros2_control) / Embedded C99 (STM32)
  code generation. Use when implementing nonlinear active torque controllers,
  sensorless human-torque observers, smooth gait schedulers, or real-time
  controller code.
  KO: 능동제어, 역동역학, SE(3), DOB/ADRC, C++20/C99 제어기.
---

# Gait Robot Active Control Software & RT Codegen

Model-based active control synthesis and deterministic real-time code generation pairing directly with [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), and [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md).

## 1. Active Control Law Routing Matrix

| Operational Requirement | Primary Control Law | Disturbance / Interaction Layer | Safety Shield | Target Stack |
| :--- | :--- | :--- | :--- | :--- |
| **Zero-Torque Transparency** (unloaded / evaluation) | $\hat{G}(q) + \hat{F}_f(\dot{q})$ (+ bounded $\alpha M\ddot{q}$) | Velocity-form **DOB** (rejects friction & unmodeled load) | HOCBF + soft ROM | QDD / STM32 C99 |
| **Complete-SCI Dynamic Tracking** (AIS A/B) | **Computed Torque Control (CTC)** + **HZD Bézier** virtual constraints | High-bandwidth DOB / ESO | HOCBF + slew/clamp + holding brake | C++20 `ros2_control` |
| **Incomplete AAN + Spasticity Rejection** (Stroke / AIS C–D) | C1 **phase-scheduled impedance** + feedforward | **Linear ESO (ADRC)** or DOB (compliant release on spikes) | HOCBF + compliant watchdog | C++20 / C99 |
| **Sensorless Human-Torque Estimation** (no 6-axis F/T) | Nominal inverse model | **Q-filter DOB** (Ohnishi / Kong) | Low-pass cutoff `<` resonance | C99 1 kHz ISR |
| **Safety-Critical RL Policy Shielding** | Residual/learned nominal torque $u_{\text{nom}}$ | Domain-randomized observer | **2nd-order Ames HOCBF-QP** + STO | C++20 + RT-PREEMPT |

## 2. Five-Step Active Control Synthesis & Codegen Workflow

1. **Identify Lagrangian Dynamics**
   - Extract link lengths, masses, CoMs, and inertias from `gait-robot-design-blender` URDF/MJCF. Verify $M(q)$ symmetry and positive-definiteness (`M00 > 0, det(M) > 0`). Read [01-lagrangian-dynamics-ctc-and-transparency.md](./references/01-lagrangian-dynamics-ctc-and-transparency.md).

2. **Configure Disturbance Rejection / Sensorless Torque Estimation**
   - Use **velocity-form Q-filter DOB** (`f_q = 10–30 Hz`) or **3rd-order Linear ESO (ADRC)** to avoid noisy raw second derivatives while rejecting friction and model mismatch. Read [02-disturbance-observer-and-adrc-eso.md](./references/02-disturbance-observer-and-adrc-eso.md).

3. **Author Smooth Virtual Constraints & Phase Schedule**
   - Define HZD **Bézier polynomial trajectories** $h_d(s)$ with exact analytical $h_d'(s), h_d''(s)$ and **C1 raised-cosine blending** across Rancho gait phases to eliminate torque step jumps. Read [03-hzd-virtual-constraints-and-phase-scheduling.md](./references/03-hzd-virtual-constraints-and-phase-scheduling.md).

4. **Wrap in Provable Safety Filter (HOCBF + IEC 80601-2-78)**
   - Shield nominal torques using a 2nd-order **Ames HOCBF** enforcing forward invariance of `[rom_min, rom_max]`, followed by slew-rate, hard-torque, and watchdog supervision. Read [04-qp-wbc-cbf-and-rt-codegen.md](./references/04-qp-wbc-cbf-and-rt-codegen.md).

5. **Generate & Compile-Verify Deterministic RT Code**
   - Run `scripts/active_controller_codegen.py` to emit zero-heap-allocation **C++20 (`ros2_control`)** and **Embedded C99 (STM32 1 kHz ISR)** headers, and verify compilation and runtime behavior with `clang++`/`clang`.

## 3. Reference Index (Progressive Disclosure)

- [references/01-lagrangian-dynamics-ctc-and-transparency.md](./references/01-lagrangian-dynamics-ctc-and-transparency.md) — 2-DOF sagittal $M(q), C(q,\dot{q}), G(q), F_f(\dot{q})$, Computed Torque Control, passivity-bounded transparency.
- [references/02-disturbance-observer-and-adrc-eso.md](./references/02-disturbance-observer-and-adrc-eso.md) — Velocity-form Q-filter DOB (Ohnishi 1996; Kong & Tomizuka 2009/2012), Linear ESO/ADRC (Han 2009).
- [references/03-hzd-virtual-constraints-and-phase-scheduling.md](./references/03-hzd-virtual-constraints-and-phase-scheduling.md) — HZD Bézier polynomials (Westervelt 2003; Harib 2018), analytical derivatives, C1 Rancho phase scheduling.
- [references/04-qp-wbc-cbf-and-rt-codegen.md](./references/04-qp-wbc-cbf-and-rt-codegen.md) — QP WBC + HOCBF safety shield (Ames 2019), C++20/C99 codegen architecture, verified bibliography.

## 4. Executable Verification & Codegen Scripts

All Python scripts rely strictly on the **Python 3 standard library**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/active_leg_dynamics_ctc.py](./scripts/active_leg_dynamics_ctc.py) | Exact REP-103 2-DOF planar leg Lagrangian dynamics (`knee_flexion_positive`, $N^2 J_m$, stance $J^T F_{\text{GRF}}$, `step_rk4`, `from_anthropometry`), CTC, transparency | `uv run python scripts/active_leg_dynamics_ctc.py --demo` |
| [scripts/hybrid_leg_3dof_and_se3_dynamics.py](./scripts/hybrid_leg_3dof_and_se3_dynamics.py) | `SO(3)`/`SE(3)` PoE & Spatial Jacobian (`Modern Robotics`), 3-DOF hybrid GRF leg (skew-symmetric $\dot{M}-2C$, RK4 energy conservation), HZD heel-strike impact map $\Delta_{\dot{q}}$, coupled 2-DOF C++20/C99 codegen | `uv run python scripts/hybrid_leg_3dof_and_se3_dynamics.py --demo` |
| [scripts/test_hybrid_leg_3dof_and_se3_dynamics.py](./scripts/test_hybrid_leg_3dof_and_se3_dynamics.py) | 7 unit tests verifying `SO(3)`, `SE(3)` Jacobian/wrench duality, passivity skew-symmetry, RK4 energy conservation, stance ID/FD, heel-strike dissipation & live `clang++`/`clang` `-Werror` | `uv run python -m unittest -v scripts/test_hybrid_leg_3dof_and_se3_dynamics.py` |
| [scripts/dob_and_eso_observer.py](./scripts/dob_and_eso_observer.py) | Velocity-form Q-filter DOB (`step` / `step_tustin`) & 3rd-order Linear ESO/ADRC (`step` / `step_rk4`) | `uv run python scripts/dob_and_eso_observer.py --demo` |
| [scripts/hzd_bezier_phase_scheduler.py](./scripts/hzd_bezier_phase_scheduler.py) | HZD Bézier polynomial virtual constraints & C1 phase-scheduled impedance/FF | `uv run python scripts/hzd_bezier_phase_scheduler.py --demo` |
| [scripts/active_controller_codegen.py](./scripts/active_controller_codegen.py) | Generates zero-heap C++20 (`ros2_control`) & C99 (STM32) active controller headers with `scale_spec_for_anthropometry()` (`--mass/--thigh-len/--shank-len/--foot-len`) | `uv run python scripts/active_controller_codegen.py --demo` |
| [scripts/test_active_control.py](./scripts/test_active_control.py) | Unit tests + live `clang++`/`clang` compilation & execution test of generated headers | `uv run python -m unittest -v scripts/test_active_control.py` |

## 5. Real-Time Active Control Verification Checklist

- [ ] **Dynamics Validity:** $M(q)$ symmetric positive-definite across entire workspace ROM.
- [ ] **Inertial Transparency Passivity:** Keep inertial compensation fraction $\alpha_{\text{inert}} < 0.7$ to avoid positive-feedback instability.
- [ ] **DOB / ESO Bandwidth Margin:** Q-filter cutoff (`10–30 Hz`) and $\omega_o$ stay strictly below gearbox/structural resonance.
- [ ] **C1 Smoothness:** Phase-scheduled gains and mode transitions use smoothstep/raised-cosine blending (zero step jumps).
- [ ] **Zero Heap & Strict Warnings:** Generated C++20 (`-std=c++20 -Wall -Wextra -Werror`) and C99 (`-std=c99 -Wall -Wextra -Werror`) compile cleanly with zero dynamic allocation in `step()`.
- [ ] **Layered Safety:** HOCBF mathematical shield + IEC 80601-2-78 `SafetySupervisor` + hardware STO present on all joints.
