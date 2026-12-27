# 33. Paralytic Shoe-On-Robot Foot-Sensor Resilience (`Rev 6.2`)

Weak and paralyzed patients wear everyday athletic shoes (EVA-cushioned midsole, `350–500 g`) inside the exoskeleton footplate cradle (`ASM-500`), secured with a `45°` instep **cam-ratchet ladder strap**. Even though our clean-room `ASM-500` design mounts **4× `17-4PH` shear-beam load cells sub-surface beneath the coplanar footbed deck** (avoiding insole FSR collapse when foot plantar pressure is weak), five real-world failure modes break normal-gait foot-contact algorithms unless compensated explicitly.

## 1. Five Shoe-On-Robot Failure Modes & Clean-Room Fixes

| # | Real-World Failure Mode | Why Normal Algorithms Fail | Engineering Fix (`paralytic_shoe_mode=True`) |
| :---: | :--- | :--- | :--- |
| **1** | **Shoe mass + strap clamping preload** | `350–500 g` shoe + `20–50 N` cam-ratchet ladder strap clamping preload exceeds `0.08·BW` (`≈35 N` for a `45 kg` patient), triggering false swing stance | **Lifted-Foot Auto-Tare** (`calibrate_lifted_shoe_tare()`), per-channel safety cap `0.15·BW` |
| **2** | **BWS & crutch unloading** | Under `20–30% BWS` + `25%` crutches, absolute `0.08/0.18·BW` misses real stance contact | **Bilateral Relative Load Ratio**: `eff_bw_n = max(0.28·BW, F_L + F_R)`, `load_share = F_side / (F_L + F_R)` |
| **3** | **EVA cushion + slow clinical gait** | `70%` vertical heel-strike shock attenuation + slow `0.25–0.35 m/s` speed kills `a_z > 14.5 m/s²`, keeps `gyro_y` low in mid-air (`p_imu → 0.50`), and adds `2–6 Nm` shoe-hold torque in swing | Clearance-gated ZUPT (`h_s · (0.40 + 0.60·zupt_slow)`), `a_z > 11.2 m/s²` shock bonus (`+0.15`), motor deadband `(|τ_ext| − 6.0) / 12.0` |
| **4** | **Flat / toe-first landing & `qd ≈ 0`** | `heel_share ≥ 0.65` and `qd_ankle < -0.45 rad/s` deadlock paralyzed ankles | Bilateral weight-shift **`PRE_SWING_TOE_OFF`** trigger (`contra > 0.25·eff_bw_n && load_share <= 0.36`) even when `qd_ankle == 0` |
| **5** | **In-shoe heel lift / inversion** | Foot lifting off footbed inside the shoe is invisible to under-deck load cells | Dedicated **in-shoe heel-cup seated pressure sensor** asserting `in_shoe_heel_lift_warn` when `heel_cup_seated_kpa < 1.5 kPa` |

## 2. Software & Zero-Heap C99 Firmware Deliverables

- **Python reference (backward-compatible):** [`skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py) (`paralytic_shoe_mode=False` keeps all legacy behavior unchanged; `paralytic_shoe_mode=True` enables all 5 mitigations).
- **Zero-heap C99 firmware header:** [`samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h`](../samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h) (`cc -std=c99 -Wall -Wextra -Werror` clean; parity verified by [`test_myosuite_paralytic_shoe_contact.py`](../skills/gait-robot-interactive-simulator/scripts/test_myosuite_paralytic_shoe_contact.py)).
- **Unit test suite:** [`test_ankle_foot_fusion.py`](../skills/gait-robotics-algorithms/scripts/test_ankle_foot_fusion.py) (`9/9 OK`).

## 3. Real MuJoCo `3.17.0` × 80-Muscle `MyoLegs` × Rev 6.2 CAD Verification

Source script: [`render_myosuite_paralytic_shoe_contact.py`](../skills/gait-robot-interactive-simulator/scripts/render_myosuite_paralytic_shoe_contact.py) · Report JSON: [`myosuite_80m_paralytic_shoe_contact_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_paralytic_shoe_contact_report.json).

Ground-truth foot contact comes directly from MuJoCo `mj_contactForce` (`true_grf_r > 15 N`) under **`30% BWS` + `38 N` shoe/cam-ratchet strap preload + `70%` EVA midsole shock damping + `t = 5.5–7.0 s` in-shoe heel-lift fault (`5.2 → 0.8 kPa`)**. Both algorithms receive the exact same raw sensor signals from the exact same physics rollout (`total mass 93.36 kg`, `patient geom mass 67.22 kg`, `peak R/L GRF 612.7 / 604.2 N`, `3,540` ticks / `1,659` swing ticks).

| Metric | 1. NO ROBOT (Bare SCI) | 2. Legacy Normal Sensor | 3. Paralytic Shoe-Aware (Tared) |
| :--- | :---: | :---: | :---: |
| **Mean Pelvis Z (m)** | `0.592 m` | `0.927 m` | `0.927 m` |
| **Contact Accuracy vs `mj_contactForce`** | N/A | `97.03%` | **`99.35%`** |
| **False Swing Stance (%)** | N/A | `6.21%` (FAIL `> 5%`) | **`0.0%`** (PASS) |
| **`PRE_SWING_TOE_OFF` Triggers (ticks)** | N/A | `134` | **`269` (`2.0×`)** |
| **In-Shoe Heel-Lift Detection (`5.5–7.0 s`)** | N/A | `0.0%` (blind) | **`100.0%`** |
| **Sensor Voter Diagnostics** | N/A | `['motor']` isolated | `['imu_enc', 'motor']` isolated (relied safely on tared 4-cell deck) |

> **Honest Real-Physics Note:** Running on real slow `0.34 Hz` `MyoLegs` motion exposed two real issues that synthetic sinusoids missed: (1) low swing `gyro_y` kept naive `zupt_score` near `0.50` in mid-air, and (2) `2–6 Nm` ankle gravity-hold torque for a heavy shoe tripped the legacy motor observer during swing. Both were fixed physically via clearance-gated ZUPT and raised motor deadband, and the voter's isolation of low-velocity `imu_enc`/`motor` transitions is reported transparently above.

<p align="center">
  <img src="../assets/myosuite_80m_paralytic_shoe_contact_dashboard.png" alt="MyoLegs 80-Muscle Paralytic Shoe Foot-Sensor Resilience Dashboard" width="860" /><br/>
  <img src="../assets/demo_myosuite_80m_paralytic_shoe_contact.gif" alt="MyoLegs 80-Muscle Paralytic Shoe Foot-Sensor Resilience 3-Panel GIF" width="860" />
</p>

## 4. Clinical Safety Disclaimer

This documentation, Python model, C99 header, and MuJoCo simulation are **research and prototyping references only**. Before any human clinical use, perform physical sensor calibration (load-cell linearity, creep, hysteresis, and temperature drift), dynamometer bench testing, `ISO 14971` risk management, and accredited `IEC 60601-1` / `IEC 60601-1-2` / `IEC 80601-2-78` verification.
