# Wearable Gait-Robot Thermal, Heatsink & Extreme Stress Engineering Guide

## 1. Open-Source & Real PCB Thermal Simulation Toolchain (2025–2026)

| Tool | Strength | Input / Solver | Best Use in Gait Robots |
| :--- | :--- | :--- | :--- |
| **Kelvin `pcb xray`** | Instant copper IR-drop, current crowding & local heating | `.kicad_pcb` + `--power` setup | Fast pre-fab hot-spot check on `JointRing-6L`, `PelvicHub-8L`, `GaitLite-4L` |
| **KiTherm** (`github.com/samerps/KiTherm`) | 3D copper-exact board temperatures, STEP die models, heatsinks, airflow | `.kicad_pcb` → voxel GPU / Gmsh + SPARTA / Elmer FEM | Detailed 3D steady/transient PCB thermal verification |
| **OpenPE Layout Thermal** | Power-electronics workbench plugin for 2L/4L boards | KiCad → Gmsh + Elmer FEM | Inverter/buck MOSFET pad spreading checks |
| **FreeCAD `fcad_pcb` + Gmsh + Elmer FEM / CalculiX** | Coupled thermal + structural warpage & housing airflow | `.kicad_pcb` / `.step` → 3D FEA | QDD stator + Al6061 housing + PCB stack warpage |
| **`thermal_and_stress_simulator.py`** (This Skill) | Fast zero-dependency 6-node Cauer RC transient & `I²t` stress suite | Pure Python 3 stdlib + C99/C++20 codegen | Continuous CI stress regression & firmware foldback tuning |

## 2. IEC 60601-1 Clause 11 & Clause 13 Thermal Safety

- **Clause 11 (Normal Use Skin Contact):** Prolonged skin-contact metallic surfaces must stay **`≤ 41.0°C`** (with `41–43°C` requiring explicit ISO 14971 risk-management justification & IFU labeling).
- **Clause 13 (Single Fault Condition):** Blocked airflow (jacket/blanket over exoskeleton), stalled rotor (`0 RPM` peak current), or fan failure must NOT exceed skin-burn limits or ignite enclosures before hardware/software thermal foldback trips.

## 3. Wearable QDD Actuator & PCB Heatsink Design Rules

1. **Stator Vacuum Potting:** Replace air gaps inside stator slots with thermally conductive epoxy (`k ≈ 1.5–3.0 W/m·K`), cutting coil-to-housing `R_th` by `35–50%`.
2. **Thermal Via Matrix:** Under `DRV8353RS` / `IPT015N10N5` / `BQ25756` exposed pads, place `≥ 9–16` plated `0.3–0.35 mm` Cu vias (`25 µm` plating) into `2–3 oz` inner GND planes.
3. **Outward Rounded Al6061 Fins:** Avoid sharp pin-fins near skin or clothing. Place low-profile rounded fins on the **outward** shell away from the limb; bond with `k ≥ 3 W/m·K` gap-pad TIM (`0.5–1.0 mm`).
4. **Inner Aerogel / PCM Barrier:** Insert a thin `1.5–3 mm` silica-aerogel sheet or micro-encapsulated Phase Change Material (PCM, `T_m ≈ 36–39°C`) between motor mount and patient cuff to absorb transient bursts (e.g., 120 s stair climb) while blocking heat flux to skin.
5. **Firmware `I²t` Foldback + `500 ms` Stall Watchdog:**
   - Start linear torque derating at `T_pcb/T_j ≥ 90°C`, `T_winding ≥ 100°C`, or `T_skin ≥ 38.5°C`.
   - Trip stall protection if `|ω_joint| < 0.05 rad/s` while `|τ_cmd| ≥ 0.80 × τ_peak` for `> 500 ms`.

## 4. References

- `samerps/KiTherm` — Open-source 3D KiCad thermal simulation (`github.com/samerps/KiTherm`)
- `Open-Power-Electronics/OpenPE` — Layout Thermal workbench (`Gmsh + Elmer FEM`)
- **IEC 60601-1 Ed. 3.2**, Clause 11 (Table 24 skin contact limits) & Clause 13 (single fault hazards)
- **IEC 80601-2-78:2019** — Particular requirements for rehabilitation robots
- **IPC-2152** — Standard for Determining Current-Carrying Capacity in Printed Board Design
