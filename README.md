<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>End-to-end 15-skill Agent Plugin Suite for clinical gait-rehabilitation robots and lightweight (&lt; 3 kg) daily walking-assistance wearables</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.22.0-06B6D4?style=flat-square" alt="Version v1.22.0" />
  <img src="https://img.shields.io/badge/skills-15%20Full--Stack-0EA5E9?style=flat-square" alt="15 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-137%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="137 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">Skills Specification</a> ·
  <a href="./docs/README.md">Deep Research Docs</a> ·
  <a href="./CONTRIBUTING.md">Contributing</a>
</p>

---

> A standalone, shareable, **cross-agent plugin suite** for **Google Antigravity**, **Claude Code**, and **OpenAI Codex** covering the full engineering stack — from **perception & active control algorithms**, **zero-heap C++20/C99 codegen & ROS 2 `ros2_control`**, and **Blender CAD / URDF / MJCF** through **FOC firmware**, **modular PCB / BLDC motor-driver hardware (IPC-2221 / KiCad / Ngspice)**, **system-level electrical harness & battery/E-Stop design**, **lightweight daily-wear UX**, and **HIL / ISO 14971 / clinical MCID validation**.

---

## Live MuJoCo 3D & Onboard RGB-D Vision Showcase

<table>
  <tr>
    <th align="center">100 kg 12-DOF Complete-SCI Physics (DOB + HOCBF + E-Stop)</th>
    <th align="center">Live Onboard RGB-D Camera &amp; Stair Depth Detection</th>
  </tr>
  <tr>
    <td align="center"><img src="assets/demo_mujoco_3d_sim.gif" alt="100 kg SCI 12-DOF MuJoCo 3D Simulation" width="430" /></td>
    <td align="center"><img src="assets/demo_vision_rgbd_stairs.gif" alt="Live Onboard RGB-D Stair Detection" width="430" /></td>
  </tr>
  <tr>
    <td align="center"><sub>Active knee flexion · <code>+80 N</code> push recovery · <code>&lt; 1 ms</code> holding-brake lock (<code>GRF 697.6 / 697.5 N</code>, <code>fell = false</code>)</sub></td>
    <td align="center"><sub>3rd-person + <code>ego_rgbd_cam</code> RGB + metric depth: <code>stair_ascent (94%)</code>, <code>riser 0.17 m</code>, <code>step 0.89 m</code></sub></td>
  </tr>
</table>

---

## Highlights

- **Complete-SCI 12-DOF & Patient Anthropometry** — Coupled X+Y 3D-LIPM walking balance, analytic 2-link IK/FK, and explicit overrides for pelvis width, trunk height, thigh/shank lengths, ankle height, foot size, and body mass.
- **Safe 3-Layer Edge AI & LLM Integration** — Keeps LLMs strictly outside 1 kHz/raw-torque loops; adds Edge NPU/GPU/CPU latency budgets, 5 bounded JSON voice tool schemas, deterministic delta/permission/prompt-injection guardrails, and grounded Perera MCID SOAP clinical reports.
- **Multi-Terrain Locomotion Codegen (5 Modes)** — Generates C1 cosine-blended Python, zero-heap **C++20**, and **C99** controllers for **`level_walk`**, **`ramp_ascent`**, **`ramp_descent`** (regen), **`stair_ascent`** (`1.65×` torque, expanded MTC ROM), and **`stair_descent`** (anti-buckle damping + regen), plus matching live ramp/stair visuals in the offline HTML5 simulator.
- **One-Command Normal-Gait Correction Generator** — Emits a standalone Before-vs-After Python simulator, zero-heap C++20 `ros2_control` header, STM32 C99 header, optional 13-file ROS 2 package, and JSON spec for 6 disorders (`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`).
- **Lightweight Daily Wearables (`< 3 kg`)** — Bowden cable Capstan losses, soft-exosuit tissue compliance, `< 50 dBA` acoustics, 30–60 s donning, zero-FSR/sEMG 5-mode classifier, and BLE/signed OTA specs.
- **Hardware-Complete: PCB + Electrical System (전장부)** — Modular PCB partitioning across 4 robot classes, 3-phase MOSFET/gate/Kelvin-shunt/DC-link sizing, IPC-2221 trace widths (`1/2/3 oz`), starter BOM, KiCad DRC JSON, runnable Ngspice `.cir`, `S×P` Li-ion/LiFePO4 packs (`IEC 62133-2`), AWG round-trip voltage drop (`≤ 2.5–3%`), high-flex joint bend radius (`≥ 8× OD`), keyed connectors, dual-channel NC E-Stop/STO, and Mermaid single-line diagrams.
- **Real 3D Physics (MuJoCo + Gazebo Sim)** — 12-DOF MJCF with `human_torso` + soft-tissue **pHRI** cuff compliance, 8-point foot **GRF** `<touch>` + IMU sensors, `flat`/`slope`/`uneven` terrains, real `mj_contactForce` & `xfrc_applied` push testing (`uv run --with mujoco` verified), and 15-file ROS 2 packages including `worlds/gait_lab.sdf` & `launch/gazebo_sim.launch.py` (`gz_ros2_control`).
- **Zero External Dependencies** — Every Python script runs on **Python 3 standard library only** (`bpy` is imported only inside Blender/MCP; `mujoco` is optional); the TypeScript bridge runs on **Bun built-ins only**.

---

## Full-Stack Architecture

```mermaid
flowchart LR
  A["Control & Perception (DOB/ESO/HZD/HOCBF)"] --> B["ROS 2 Jazzy/Humble (ros2_control 1 kHz)"]
  A --> C["Mechanics & Blender CAD (URDF / MJCF)"]
  C --> B
  C --> D["Electronics & FOC Firmware (CAN-FD / EtherCAT)"]
  D --> E["Modular PCB & Motor Driver (KiCad / Ngspice)"]
  E --> F["Electrical System & Harness (Battery / AWG / E-Stop)"]
  B --> S["Interactive Web & MuJoCo 3D Simulator"]
  C --> S
  L["Edge AI & LLM Co-Pilot (3-Layer Guardrails)"] --> A
  L --> G
  S --> G["V&V, FMEA & Clinical (HIL / IEC / ISO / MCID)"]
  F --> G
```

---

## 15-Skill Suite Matrix

> Full input/output contracts, CLI flags, safety invariants, and inter-skill dataflows are documented in **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**.

| # | Skill | Full-Stack Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | Perception (**IMU `R_sb`/shock-gated Madgwick/ZUPT** C++20/C99), **ankle/foot triple fusion**, 3D-LIPM/ICP/ZMP-MPC, AAN+HOCBF, 12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2-DOF Lagrangian CTC, transparency, velocity-form **DOB** & **ADRC/ESO**, **HZD Bézier**, zero-heap **C++20 / C99 codegen** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`** (`SystemInterface`, `ControllerInterface`), `pluginlib`, Xacro, TF2, validator | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/harmonic sizing, **PCB-matched enclosure CAD & factory DFM/DFA** (`.STEP`/`.scad`/`bpy`/SOP), Blender CAD, URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC, **C99 SVPWM/STO**, **IC/MCU/CPU selector (`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`) & flashing guide** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | Modular PCBs (A–E), **motor-driver matcher & 7-block `.kicad_sch`**, **Cauer RC thermal**, **AI artwork** (`atopile`/KiCad 9/FreeRouting) | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, **100 kg+ co-designer**, **cable `I²t` fire/pre-charge/crimp validator**, AWG (`≤ 2.5%`), keyed connectors, E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` daily hip/soft-exosuit, `< 50 dBA` UX, Bowden Capstan/tissue compliance, minimal-sensor 5-mode classifier, BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL dynamometer bench & fault injection, ISO 14971 FMEA, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera MCID clinical analysis | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | Offline **HTML5 Canvas** 60 FPS gait/ZMP/HOCBF/E-Stop simulator + **MuJoCo 3D** & stdlib 1 kHz 4-scenario verifier | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | Safe 3-layer **Edge AI/RL** budgets + bounded **LLM/VLM** voice JSON tool guardrails + grounded SOAP clinical reports | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | Onboard **RGB-D/stereo/ToF camera** mount & privacy design, depth-to-3D **stair/ramp/obstacle** look-ahead, hysteresis & IMU/FSR dropout fallback | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | Experiment-free **Sim-to-Real RL**, pHRI/actuator/terrain **Domain Randomization**, Layer-0 **HOCBF + NaN/watchdog shield**, zero-heap **C++20/C99 MLP** export | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** pathway planner + **16-gate design gap auditor** (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** `10^7`-cycle Goodman fatigue & galvanic checker + **eGaN vs Si MOSFET**, hollow-shaft packaging & sourcing hubs | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |

---

## Quickstart Recipes

### 1. Patient-Specific 12-DOF Complete-SCI Normal-Gait Software Bundle
```bash
python3 skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. Matching 12-DOF URDF (`<ros2_control>`) & MuJoCo MJCF Export
```bash
python3 skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. Modular PCB, BLDC Motor-Driver BOM, KiCad DRC & Ngspice `.cir`
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. Electrical System: Battery Pack, Wire Harness Cut-List, Pinout & Mermaid Diagram
```bash
python3 skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. Interactive Offline HTML5 Web Simulator & MuJoCo 3D Verification
```bash
# Open in any browser with zero installs / zero internet
python3 skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# Verify all 4 scenarios (flat_walk, push_perturbation, estop_fault, sensor_dropout)
python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## Deep Research Knowledge Base & Specs (`docs/`)

| Document | Coverage |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **Formal v1.22.0 specification** for all 15 skills, invariants, I/O contracts, and verification gates |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI (Miller 2016), Stroke (Mehrholz 2020), Parkinson's FOG (Kim 2024 *Nature Medicine*), CP crouch gait (Lerner 2017), Perera (2006) MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins (2015), Browning (2007), **Mooney (2014) AF**, **Yandell (2017)** interface loss, metabolic economy through Luo (2024) |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | Gap-radius scaling, QDD/SEA physics, **Näf (2019)** misalignment taxonomy, Atalante & WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**, **Ames (2019) CBF**, **EES/BSI** (Wagner 2018; Lorach 2023), Sim-to-Real RL & AMP |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 7-stage co-design guide pairing these 15 skills with official Antigravity Robotics / CAD / Blender plugins |

---

## Cross-Agent Plugin Installation

- **Full plugin bundle (recommended):**
  - **Google Antigravity (workspace):** copy/symlink to `<project>/.agents/plugins/gait-robotics-skills`
  - **Google Antigravity (global):** `~/.gemini/config/plugins/gait-robotics-skills`
  - **Claude Code / OpenAI Codex:** load `.claude-plugin/plugin.json` or `.codex-plugin/plugin.json`
- **Individual skills:** copy or symlink any directory under `skills/` into `.agents/skills/` (or `~/.gemini/config/skills/`, `~/.claude/skills/`, `~/.codex/skills/`).

---

## Running the Full Test Suite

```bash
# Run all 15 skill unit-test suites (137 tests)
for d in skills/*/scripts; do
  python3 -m unittest discover -s "$d" -p "test_*.py" -v
done

# Run TypeScript bridge tests (6 checks)
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## Repository Layout

```text
gait-robotics-skills/
├── plugin.json                        # Antigravity native manifest (v1.22.0)
├── .claude-plugin/plugin.json         # Claude Code manifest
├── .codex-plugin/plugin.json          # OpenAI Codex manifest
├── .github/workflows/ci.yml           # Automated CI (Python 3.12 + Bun)
├── assets/logo.svg                    # Vector plugin logo
├── rules/AGENTS.md                    # Shared SI, REP-103 & hardware/control safety rules
├── docs/                              # Deep research monographs + SKILLS-SPECIFICATION.md
├── skills/                            # 15 self-contained full-stack skills
├── CONTRIBUTING.md
├── LICENSE                            # MIT
├── README.md
├── README.ko.md
├── README.ja.md
└── README.zh.md
```

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](./CONTRIBUTING.md) before opening a pull request. All submissions must keep Python scripts stdlib-only, follow SI units / REP-103 coordinates, cite only verified references, and pass all CI checks.

## Medical & Regulatory Disclaimer

This repository is strictly for **education, research, simulation, and prototyping**. It is **not** a certified medical device and does not replace dedicated B-Rep CAD tolerances/FEA, accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** testing, IRB clinical trials, or regulatory clearance (FDA, MFDS, CE MDR).

## License

[MIT](./LICENSE)
