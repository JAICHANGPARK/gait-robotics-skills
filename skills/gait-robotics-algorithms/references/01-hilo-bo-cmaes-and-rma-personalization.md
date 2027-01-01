# HiLO (Human-in-the-Loop Optimization), GP-BO, CMA-ES & Locked-Weight RMA

This reference documents the peer-reviewed personalization architecture implemented in `scripts/hilo_personalization_engine.py`.

---

## 1. What is HiLO (Human-in-the-Loop Optimization)?

**HiLO** puts a **real wearing human directly inside a safe, low-dimensional parameter optimization loop**:
1. The exoskeleton delivers a candidate assistance waveform parameterized by **6 physical quantities**:
   $$\theta = [t_{\text{onset}}, \; t_{\text{peak}}, \; t_{\text{rise}}, \; t_{\text{fall}}, \; \tau_{\text{peak}}, \; r_{L/R}]$$
2. The user walks briefly (e.g., 1–2 minutes or 15–30 strides) while sensors measure a **composite cost $J(\theta)$**:
   $$J(\theta) = w_{\text{met}} \cdot \text{EffortProxy} + w_{\text{si}} \cdot |\text{SI}_{LR}| + w_{\text{mtc}} \cdot \max(0, \text{MTC}_{\text{min}} - \text{MTC}) + w_{\text{comf}} \cdot \text{Discomfort}$$
3. A sample-efficient black-box optimizer (**Gaussian Process Bayesian Optimization** or **Diagonal CMA-ES**) proposes the next $\theta$ inside **hard clinical safety bounds**, subject to a **per-trial slew limit** and **automatic rollback** to the best safe setting if any comfort or safety fault occurs.

### Landmark Literature
- **Zhang et al. (2017, *Science*, `10.1126/science.aal5054`):** Tethered ankle exoskeleton personalized with **CMA-ES** reduced metabolic cost by **`-24.2%`** vs. zero-torque.
- **Ding et al. (2018, *Science Robotics*, `10.1126/scirobotics.aar5438`):** Soft hip exosuit personalized with **Bayesian Optimization** converged quickly on individual assist timing & magnitude.
- **Slade et al. (2022, *Nature*, `10.1038/s41586-022-05191-1`):** Portable, real-world personalized ankle exoskeleton cut walking energy cost by **`-17%`** outside the laboratory.

---

## 2. Why Not Online RL Weight Mutation?

Mutating deep neural-network weights online while worn by a patient creates:
- **Unpredictable exploration spikes** (fall/fracture/spasm risk under `IEC 80601-2-78`).
- **Non-reproducibility** (violating `IEC 62304` software verification & `FDA AI/ML PCCP` locked-version rules).

By separating **offline Sim-to-Real RL** (`gait-robot-rl-sim2real`), **bounded low-dimensional HiLO parameter tuning** (this skill), and **SHA-256-locked RMA context adaptation**, every user receives individualized assistance **without** modifying verified control software code or neural weights.

---

## 3. Two Pure-Stdlib Optimizers

| Method | Strengths | Best Use |
| :--- | :--- | :--- |
| **RBF-Kernel GP Bayesian Optimization (`GaussianProcessBO`)** | Ultra sample-efficient (10–20 trials); models uncertainty $\sigma(\theta)$ via Cholesky factorization and balances explore/exploit with LCB (`μ − κσ`) | Real clinical sessions with fatigued patients where total walking bouts must be minimized |
| **Diagonal CMA-ES (`DiagonalCMAES`)** | Robust to noisy measurements and multimodal cost landscapes; rank-weighted step-size adaptation | Simulation pre-tuning, healthy daily walkers, or longer multi-session adaptation |

---

## 4. Locked-Weight RMA Context Adaptation

Inspired by *Rapid Motor Adaptation (RMA)*, the adapter maps a 5D rolling gait summary `[cadence_norm, stride_asym_norm, mtc_deficit_norm, speed_norm, effort_norm]` through a **frozen matrix** whose `SHA-256` digest is checked on **every call** (`RuntimeError` on mismatch) into a bounded latent vector $z_t \in [-1, 1]^4$ and bounded torque trim $\Delta\tau_{\text{trim}} \in [-\tau_{\max}, +\tau_{\max}]$.

---

## 5. Multi-Session Rehabilitation Weaning

Across training sessions (`Week 1 → Week 4+`), `evaluate_session_progression()` checks **Perera et al. (2006) MCID (`+0.10 m/s` on `10MWT`)** and **Robinson SI (`< 8%` asymmetry)**:
- When both speed gain meets MCID and symmetry improves, the planner recommends a controlled **`-5%` to `-10%`** reduction in assistance ceiling (encouraging patient neuroplasticity & preventing slacking).
- Safety floors are **hard-locked** (e.g., **`complete_sci >= 60%`** to prevent collapse).
