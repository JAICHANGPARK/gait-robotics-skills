# Layer-0 HOCBF Safety Shielding & Zero-Heap Embedded Deployment

## 1. Deterministic Layer-0 Shield Equations

Every neural RL torque proposal `τ_rl` passes through 5 deterministic gates inside the `1 kHz` hard-RT loop:

1. **Finite Input / Output Guard:** If any observation `obs[i]` or raw policy output `τ_raw` is `NaN` or `Inf`, latch `FLAG_NAN_GUARD` (`1`) and output safe viscous damping `τ = -b_safe * qd`.
2. **Policy Watchdog:** If `policy_age_ms > 15.0`, latch `FLAG_TIMEOUT` (`2`) and output safe viscous damping `τ = -b_safe * qd` (complete SCI uses higher holding damping/brake policy).
3. **2nd-Order Ames HOCBF (Joint ROM Forward Invariance):**
   ```text
   h(q) = q_max - q  (upper),  q - q_min  (lower)
   τ_max_cbf = J * (a1*a2*(q_max - q) - (a1 + a2)*qd)
   τ_min_cbf = J * (-(a1 + a2)*qd - a1*a2*(q - q_min))
   τ = clamp(τ, τ_min_cbf, τ_max_cbf)   -> sets FLAG_HOCBF (4)
   ```
4. **Slew-Rate Limiter (`dτ/dt`):** `|τ - τ_prev| <= max_slew_nm_s * dt` -> sets `FLAG_SLEW` (`8`).
5. **Hard Peak Torque Clamp:** `τ = clamp(τ, -max_tau_nm, +max_tau_nm)`.

## 2. Zero-Heap Embedded C++20 / C99 Export

- Exported headers (`rl_shielded_policy.hpp`, `rl_shielded_policy.h`) embed MLP weights as `static constexpr std::array` / `static const double` tables.
- **Zero dynamic allocation** (`malloc`/`new`/`std::vector` strictly absent).
- Compact `12 → 16 → 16 → 3` `tanh` MLP performs **~512 MACs** per forward pass — **`< 0.05 ms`** on Cortex-M7/STM32H7 (`480 MHz`) or Jetson Orin Nano, leaving vast margin inside a `1 kHz` (`1.0 ms`) loop.

## 3. Clinical Locked-Weights Compliance (IEC 62304 / ISO 14971)

- **No Online Weight Mutation:** Clinical/human-worn deployments **MUST** freeze neural network weights after training, store a SHA-256 checksum verified at boot, and disable gradient updates on the robot.
- **Documented Verification Package:** Archive `rl_training_config.json`, stress-suite results (`nominal_walk`, `severe_dr_push`, `adversarial_rl_spike`), and C++20/C99 numerical parity logs alongside ISO 14971 hazard mitigations (`H-01` torque runaway, `H-02` NaN policy spike, `H-03` inference stall).
