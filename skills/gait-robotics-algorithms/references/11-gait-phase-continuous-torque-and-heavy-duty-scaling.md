# Gait-Phase Continuous Support Torque & Heavy-Duty (`100–130 kg`) Scaling

Walking robots serving complete-paralysis (`SCI AIS A/B`) or weak adult patients cannot merely pulse actuators briefly—they must deliver **continuous anti-gravity, posture, and anti-buckle support torque throughout stance**, then superpose **phase-locked bursts** at exact biomechanical windows:

```text
tau_total(phi) = tau_continuous_support(phi) + tau_phase_burst(phi)
```

## 1. Where & When to Apply Torque (`0–100%` Gait Cycle)

| Gait Window | Perry Sub-Phase | Continuous Support (`tau_continuous`) | Targeted Phase Burst (`tau_burst`) | Primary Joint Action |
| :--- | :--- | :--- | :--- | :--- |
| **`0–12%`** | IC → LR (1st Heel Rocker) | Active stance support (`complete_sci` 100%, AAN 30–65%) | **Knee extension + Ankle eccentric DF damping** | Absorb heel impact, prevent knee buckling |
| **`12–35%`** | MSt (2nd Ankle Rocker) | **Peak continuous anti-gravity + Hip Roll holding** (`m_upper·g·W_p/2`) | Subtle ankle plantar stiffness | Keep pelvis level, transfer CoM forward |
| **`35–62%`** | TSt → PSw (3rd Forefoot Rocker) | Ramp-down weight acceptance | **Peak Ankle Plantarflexion Push-Off** | Drive forward propulsion & knee pre-flexion |
| **`62–87%`** | ISw → MSw (Swing Clearance) | Swing gravity compensation | **Hip/Knee flexion lift + Ankle DF boost** | Clear floor (`MTC ≥ 15 mm`, prevent foot-drop) |
| **`87–100%`** | TSw (Terminal Swing) | Light preparation damping | Deceleration & heel-strike alignment | Smooth landing transition |

## 2. Multi-Domain Heavy-Duty Scaling (`70 kg` vs `100 kg` vs `120 kg` Complete SCI, Stair Ascent)

| Subsystem | `70 kg` Standard | `100 kg` Heavy-Duty | `120 kg` Heavy-Duty | Engineering Reason |
| :--- | :---: | :---: | :---: | :--- |
| **Ankle / Hip Peak Torque** | `~116 / 83 Nm` | `~165 / 118 Nm` | `~198 / 142 Nm` | Scales linearly with `mass × height` |
| **Gearbox Ratio** | `60:1` Harmonic | **`80:1` Harmonic** | **`80:1` Harmonic** | Keeps motor phase current & heat manageable |
| **Driver `I_cont / I_peak`** | `~18 / 50 A` | **`~22 / 60 A`** | **`~26 / 72 A`** | `1.25×` margin, low `R_DS(on)` (`1.6 mΩ`) |
| **PCB Copper / Vias** | `3 oz` / `16` vias | **`3–4 oz` / `24–36` vias** | **`Busbar` / `36` vias** | `IPC-2152` & `IEC 60601-1 ≤ 41/43°C` skin |
| **Battery Pack (`< 60 V` SELV)** | `15S2P LiFePO4` | **`15S3P LiFePO4`** | **`15S4P LiFePO4`** | Stays `< 55 V max` SELV while meeting `2.5 h` & `≤ 4C` |
| **Main Fuse / Trunk AWG** | `15 A` / `10 AWG` | **`25 A` / `8 AWG`** | **`30 A` / `6–8 AWG`** | Hot round-trip voltage drop `≤ 2.5%` |
| **Power Connector** | `XT60` | **`XT90`** | **`Anderson SB120`** | Rated for peak surge + thermal derating |
