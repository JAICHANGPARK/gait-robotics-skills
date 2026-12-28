# 7-Principle Biomechanical Gait Naturalness, Hybrid IK/FK & Automated Motion Audit (`Rev 6.5` · `docs/37`)

Implements all **7 biomechanical motion-realism principles** across the reusable kinematics engine, real `MuJoCo 3.17.0` × 80-muscle `MyoLegs` physics twin, Tier-1 interactive web simulator, and automated **`SL-10`** Shift-Left quality gate.

---

## 1. Real MuJoCo `3.17.0` × 80-Muscle `MyoLegs` 3-Panel Verification (`NO ROBOT` vs `+EXO LEGACY` vs `+EXO 7-PRINCIPLE`)

Clothed 80-muscle `MyoLegs` (`1.00×` real-time, `0.36 Hz`, `11` articulated upper-body DOFs):
- **`1. NO ROBOT (Bare SCI)`:** `mean_pelvis_z = 0.650 m`, `distance = 1.34 m` (unassisted collapse on knees, `0 Nm` exo torque)
- **`2. +EXO LEGACY (Rigid Upper)`:** `mean_pelvis_z = 0.932 m`, `distance = 1.87 m`, thorax `0.31°`, neck VOR `0.04°`, elbow `1.71°`, wrist `0.13°`
- **`3. +EXO 7-PRINCIPLE (Natural)`:** `mean_pelvis_z = 0.932 m`, `distance = 1.87 m`, thorax **`1.42°`**, neck VOR **`4.13°`**, elbow **`8.87°`**, wrist **`15.02°`**

**All `15/15` `assets/demo_myosuite_*.gif` animations** (Complete SCI, Stroke, CP Crouch, Parkinson's FOG, Sarcopenia Foot-Drop, Incomplete SCI AAN, 3 Hospital Rehab tiers, Cuff Tightness, Cuff Slip Interlock, Paralytic Shoe, Foot-Cable Snap Fallback, 7-IMU Spatial Pose, and 3-Panel Natural Gait) were regenerated with the `Rev 6.5` 7-principle biomechanics bridge.

<p align="center">
  <img src="../assets/myosuite_80m_natural_gait_biomechanics_dashboard.png" alt="MyoLegs 80-Muscle NO ROBOT vs +EXO LEGACY vs +EXO 7-PRINCIPLE Dashboard" width="840" /><br/>
  <img src="../assets/demo_myosuite_80m_natural_gait_biomechanics.gif" alt="MyoLegs 80-Muscle 3-Panel: NO ROBOT vs +EXO LEGACY vs +EXO 7-PRINCIPLE GIF" width="840" />
</p>

Report JSON: [`myosuite_80m_natural_gait_biomechanics_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_natural_gait_biomechanics_report.json).

---

## 2. All 7 Principles Mapped to Implementation

| # | Principle | Implementation | Verified Metric |
| :-: | :--- | :--- | :--- |
| **1** | Pre-keyframe biomechanics research | `BIOMECHANICS_LITERATURE_SPEC` (Perry & Burnfield 2010, Winter 2009, Saunders et al. 1953, Murray et al. 1967, Kuhtz-Buschbeck & Jing 2012, Louie et al. 2015) | `6` peer-reviewed references, `8` Rancho phases |
| **2** | Per-motion gait parameters | `GAIT_BIOMECHANICAL_PROFILES` (`healthy_normal`, `complete_sci_exo`, `incomplete_sci_aan`, `stroke_hemiparesis`, `parkinsons_fog`, `cp_crouch`) | Explicit cadence, stride, lean, sway, clearances |
| **3** | Full-body anatomical ROM limits | `ANATOMICAL_ROM_LIMITS_DEG` + `clamp_anatomical_rom()` + MJCF joint ranges (`elbow 0–145°`, `wrist -70–75° / -20–35°`, `neck ±65°/±35°`) | **`0` ROM violations** across all 6 profiles |
| **4** | Hybrid Stance-IK / Swing-FK | `solve_2link_leg_ik()` ground-pinned stance + `C¹` Hermite swing-FK (`biomechanical_gait_motion_engine.py`) + Web Simulator `solveLegIK2D()` | Stance slip **`455.5 mm → 0.00 mm`** |
| **5** | Pelvis↔thorax counter-rot & VOR head stab | `human_thorax_yaw` + `human_neck_yaw/pitch` in `MyoLegs` & Rajagopal MJCF; `compute_pelvis_trunk_head_coordination()` | `r = +1.000 → -0.988`, head yaw RMS **`0.38–0.70°`**; MuJoCo neck VOR **`0.04° → 4.13°`** |
| **6** | Shoulder → elbow → wrist follow-through lag | `human_hand_{l,r}` child body (`wrist_flex`, `wrist_dev`) + `compute_arm_follow_through_chain()` + Web `drawArmFollowThrough()` | Lag **`0°/0° → 21°/42°`**; MuJoCo wrist flex **`0.13° → 15.02°`**, elbow **`1.71° → 8.87°`** |
| **7** | Automated slip, pop, loop & coordination audit | `audit_gait_motion_quality()` wired permanently as **`SL-10`** in [`shift_left_contract_gate.py`](../skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py) | **`6/6` profiles PASS (`10/10` Shift-Left gates)** |

---

## 3. Quantitative `SL-10` Kinematic Audit (6/6 Profiles)

| Profile | Foot Slip (`mm`) | ROM Viol. | Max Pop (`°/fr`) | Loop Gap (`°`) | Counter-Rot `r` | Head Yaw RMS (`°`) | Elbow / Wrist Lag (`°`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`healthy_normal`** | `0.00` | `0` | `2.35` | `0.192` | `-0.990` | `0.68` | `21 / 42` |
| **`complete_sci_exo`** | `0.00` | `0` | `1.89` | `0.204` | `-0.985` | `0.64` | `21 / 39` |
| **`incomplete_sci_aan`** | `0.00` | `0` | `2.01` | `0.199` | `-0.988` | `0.70` | `21 / 42` |
| **`stroke_hemiparesis`** | `0.00` | `0` | `1.92` | `0.197` | `-0.982` | `0.68` | `21 / 39` |
| **`parkinsons_fog`** | `0.00` | `0` | `1.56` | `0.158` | `-0.990` | `0.38` | `21 / 36` |
| **`cp_crouch`** | `0.00` | `0` | `1.71` | `0.171` | `-0.988` | `0.64` | `21 / 39` |

*(Compare vs Legacy pure-FK baseline: **FAIL 4/7 checks** on every profile — `stance_foot_slip_ok`, `pelvis_thorax_counter_rot_ok`, `head_stabilization_ok`, `arm_follow_through_lag_ok`.)*

> **Honest Note on MuJoCo Thorax Yaw:** Inside the real `MyoLegs` dynamic rollout, passive lumbar/thorax stiffness (`180 Nm/rad`) damps `human_thorax_yaw` peak-to-peak to `1.42°` (vs `0.31°` legacy), while the `human_neck_yaw` VOR joint visibly compensates `4.13°` (vs `0.04°` legacy). This reflects real dynamic actuator-vs-stiffness coupling rather than a pure kinematic override.

---

## 4. Reproduce

```bash
# Pure-stdlib 6-profile audit (Legacy FK vs 7-Principle Hybrid IK/FK)
uv run python skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py --demo

# Real MuJoCo 3.17.0 x 80-muscle MyoLegs Before-vs-After GIF + dashboard
~/.venvs/myosuite/bin/python skills/gait-robot-interactive-simulator/scripts/render_myosuite_natural_gait_biomechanics.py

# Full 10-gate Shift-Left contract check (includes SL-10)
uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py
```
