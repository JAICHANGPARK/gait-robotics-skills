# Pendulum Actuator Characterization & Frequency-Response Bode Bench (`Exp 1–8`)

> **Scope:** Standardized simulation and bench characterization protocol for wearable exoskeleton actuators and 3-phase PMSM/FOC motor drivers across all three flagship robots: **`HEAVY` (`TitanStride-H48`, 48 V 27:1 / 23:1 Wolfrom QDD)**, **`NORMAL` (`EXO-12DOF`, 48 V 50:1)**, and **`LIGHT` (`GaitLite-W1`, 21.6 V 9:1 / 10:1 QDD)**.
>
> **DISCLAIMER:** Research, simulation, and prototyping reference only. Physical HIL dynamometer verification and accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78** testing are mandatory before human clinical use.

---

## 1. Literature & Standards Benchmarks

| Source | Method Adopted | Key Metrics |
| :--- | :--- | :--- |
| **Katz (2018)**, MIT Mini Cheetah MS Thesis; **Wensing et al. (2017)**, *IEEE Trans. Robotics* | Unpowered pendulum drop, reflected inertia (`N² J_m`), low-ratio QDD impact transparency | Natural period `T`, decay amplitude, passive backdrive torque (`Nm`) |
| **Yu, Huang, Chen, Su et al. (2020)**, *IEEE/ASME Trans. Mechatronics* (`arXiv:2004.00467`) | *Quasi-Direct Drive Actuation for a Lightweight Hip Exoskeleton with High Backdrivability and High Bandwidth* | Unpowered backdrive torque, step/gait RMSE (`%` peak), chirp `-3 dB` closed-loop Bode torque bandwidth |
| **Kang, Hsu, Young (2019/2020)**, *IEEE RA-L / TNSRE* | Wearable exoskeleton dynamometer/pendulum torque bandwidth & impedance transparency | Sinusoidal tracking RMSE, compliant deflection under impulse, settling time |
| **IEC 80601-2-78:2019 + AMD1:2024 & IEC 60601-1** | Hardware safety cutoff, regen over-voltage clamp, sustained thermal equilibrium | Hardware STO cutoff (`≤ 2 ms`), active brake chopper release above `V_bat,max`, 30-min skin `T_skin ≤ 41°C` |

---

## 2. Eight-Experiment Characterization Protocol (`Exp 1 – Exp 8`)

| Exp | Name | Input / Fault Condition | Pass Gate |
| :-: | :--- | :--- | :--- |
| **Exp 1** | Pendulum Drop & Transparency | Unpowered `90°` release + gravity-comp hold (`0.6 rad`) with external pulse (`0.8–1.05 s`) | Drift `< 6.0°`, compliant yield `> 1.5°` |
| **Exp 2** | Step & Gait Torque Tracking | Staircase step to rated peak + multi-harmonic clinical gait (`0.5–4 Hz`) | `RMSE < 4.5%`, zero faults, decoupled `i_d,rms < 1.0 A` (48 V) |
| **Exp 3** | Regen Brake Chopper (`100% SoC`) | Eccentric braking pulse with BMS `CHG-FET` open (`i_bat ≥ 0`) | `V_off > V_bat,max`, chopper releases (no latch), `V_peak` below OVP |
| **Exp 4** | Hardware E-Stop (STO) & `R_GS` | Mid-swing `STO_OPEN` (`t = 0.30 s`) + high-side gate pull-down thermal check | Torque cutoff `≤ 2.0 ms`, final `τ < 10%`, `P_Rgs ≤ 50%` rated |
| **Exp 5** | 30-Min Sustained Thermal RC | Real Exp 2 `i_q,rms` over `1,800 s` 2-node RC thermal model | `T_mos < 125°C`, `T_wnd < 130°C`, `T_skin ≤ 41°C`, no chopper latch |
| **Exp 6** | **Chirp Frequency-Response Bode** | `0.5 → 60 Hz` logarithmic torque chirp (`35%` rated peak, stiff dyno load) | `-3 dB` closed-loop torque bandwidth `≥ 25.0 Hz` |
| **Exp 7** | **CTC/Impedance & Impulse Recovery** | `0.8 Hz`, `±30°` sinusoidal swing + `0.12 s` external torque impulse (`25%` peak) | Tracking `RMSE ≤ 3.0°`, yield `> 1.5°`, recovery `≤ 0.40 s` |
| **Exp 8** | **Torque-Speed Operating Envelope** | SVPWM linear circle (`V_bus / √3`) minus `R_ph` & `R_ds` drops vs `ω_e · λ_m` | Continuous/peak gait speed (`3.5–4.5 rad/s`) voltage headroom `≥ 15%` |

---

## 3. CLI Usage

```bash
# Pure Python stdlib analytical/numerical CI check (zero external deps):
uv run python skills/gait-robot-interactive-simulator/scripts/actuator_pendulum_bench_sim.py --robot all --mode stdlib

# Genuine MuJoCo 4.2.0 × native clang-compiled C99 FOC simulation:
uv run --extra sim python skills/gait-robot-interactive-simulator/scripts/actuator_pendulum_bench_sim.py --robot all --mode mujoco

# Full 3-robot MuJoCo 4.2.0 suite + 3x3 dashboard PNG + 3-up GIF + real CAD close-up PNG:
uv run --extra sim python scripts/verify_motor_driver_mujoco_bench.py
```

---

## 4. Three Flagship Actuator Profiles

| Robot | Joint | Bus | Reduction | Rated Peak / Cont | Live PCB Reference |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`HEAVY` (`TitanStride-H48`)** | Hip/Knee (`TS-201/202`) | `48 V` (15S4P LiFePO4) | `27.00:1` Wolfrom QDD | `180 / 75 Nm` | `titanstride_h48_{hub_8l,joint_6l}.kicad_pcb` |
| **`HEAVY` (`TitanStride-H48`)** | Ankle (`TS-203`) | `48 V` (15S4P LiFePO4) | `23.00:1` Wolfrom QDD | `125 / 55 Nm` | `titanstride_h48_{hub_8l,joint_6l}.kicad_pcb` |
| **`NORMAL` (`EXO-12DOF`)** | Hip/Knee | `48 V` (15S LiFePO4) | `50.00:1` | `120 / 48 Nm` | `gait_exo_{pelvic_hub_8l,joint_ring_6l}.kicad_pcb` |
| **`LIGHT` (`GaitLite-W1`)** | Hip QDD (Opt A / B) | `21.6 V` (6S Li-ion) | `9.00:1` / `10.00:1` | `9.5 / 18 Nm` pk | `gaitlite_4l_mainboard.kicad_pcb` |
