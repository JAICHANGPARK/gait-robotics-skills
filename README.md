<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>End-to-end 20-skill Agent Plugin Suite for clinical gait-rehabilitation robots and lightweight (&lt; 3 kg) daily walking-assistance wearables</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.39.0-06B6D4?style=flat-square" alt="Version v1.39.0" />
  <img src="https://img.shields.io/badge/skills-20%20Full--Stack-0EA5E9?style=flat-square" alt="20 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-232%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="232 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">Skills Specification</a> ·
  <a href="./docs/README.md">Deep Research Docs</a> ·
  <a href="./CHANGELOG.md">Changelog</a> ·
  <a href="./CONTRIBUTING.md">Contributing</a>
</p>

---

> A standalone, shareable, **cross-agent plugin suite** for **Google Antigravity**, **Claude Code**, and **OpenAI Codex** covering the full engineering stack — from **perception & active control algorithms**, **zero-heap C++20/C99 codegen & ROS 2 `ros2_control`**, and **Blender CAD / URDF / MJCF** through **FOC firmware**, **modular PCB / BLDC motor-driver hardware (IPC-2221 / KiCad / Ngspice)**, **system-level electrical harness & battery/E-Stop design**, **lightweight daily-wear UX**, and **HIL / ISO 14971 / clinical MCID validation**.

---

## Live Clinical 3D Simulation Showcase

<p align="center">
  <img src="assets/system_master_blueprint.png" alt="Master Full-System Architecture Blueprint (17 PCBs, 12-DOF, Dual-Source Power, 15x IMU, BLE 6.0/6.2, 16x TC2030 SWD, 794 PDN Capacitors)" width="880" />
</p>
<p align="center">
  <sub><strong>Full-System Master Architecture Blueprint</strong>: <code>100–240 VAC 2×MOPP</code> + <code>48 V 15S4P LiFePO4</code> dual-source power · <strong>BLE 6.0/6.2 / Wi-Fi 6 (<code>nRF54L15</code> / <code>ESP32-C5</code>)</strong> smartphone app firewall · <code>PelvicHub-8L</code> + <code>12× JointRing-6L</code> + <code>2× FootGRF-4L</code> + <code>2× CrutchUI-2L</code> · <strong><code>15× ICM-42688-P</code> IMUs</strong> · <strong><code>16× TC2030</code> pogo SWD</strong> · <strong><code>794</code> PDN capacitors</strong> (<code>Z_pdn &lt; 99 mΩ</code>) · Dual-NC hardware STO.</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_clinical_rehab.gif" alt="102 kg Wearable 12-DOF Clinical Rehab Exoskeleton Simulation with Spotter Therapists" width="860" />
</p>
<p align="center">
  <sub><strong>Built end-to-end with this skill suite</strong>: Product-grade Blender PBR wearable exoskeleton + left/right accompanying physical therapists + full clinical workflow (<strong>Seated Donning → Sit-to-Stand → Squat Strength Training → Stand-to-Sit → 4-Disorder SIMBICON Gait Training</strong>) + live 3D COM/foot trails &amp; biomechanics telemetry.</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="Real OpenCASCADE B-Rep ASM-200A Hollow-Shaft QDD Actuator (102 Solids), Crossed Roller Bearing, Planetary Gears & FOC Driver" width="840" />
</p>
<p align="center">
  <sub><strong>Real B-Rep Hollow-Shaft QDD Actuator (<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR)</strong>: <strong><code>102</code> valid B-Rep solids</strong> (<code>24</code> cooling fins · <code>RB9016</code> ±45° crossed roller bearing · <code>Z=54/30/12</code> planetary stage · <code>M5</code> PCD52 flange + <code>Ø4</code> dowels · <code>2× Ti-6Al-4V</code> ROM stops · <code>24 V</code> brake · <code>JointRing-6L</code> · PC/ABS shroud + EPDM O-ring) paired with <strong>40 kHz SVPWM</strong> &amp; <strong>Faraday snubber</strong> (<code>65.0 V &lt; 85 V</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_circuit_pcb_artwork.gif" alt="17-PCB GaitExo-17PCB-Suite-v5 (8L/6L/4L/2L) A3 Schematics, Octilinear A* Zero-Short Routing & Blender 3D Renders" width="840" />
</p>
<p align="center">
  <sub><strong>Full 17-PCB Clinical Exoskeleton EDA Suite (<code>full_eda_board_generator.py</code> + <code>octilinear_astar_router.py</code>)</strong>: 3 white <strong>A3 schematics</strong> · <strong><code>15× ICM-42688-P</code> IMUs</strong> · <strong>BLE 6.0/6.2 <code>NORA-B206-10B</code> (<code>ESP32-C5</code> opt)</strong> · <strong><code>16× TC2030</code> pogo SWD</strong> · <strong><code>155/818</code> PDN caps</strong> · <strong><code>1,671</code> A* segments / <code>1,221</code> vias / <code>22</code> copper pours</strong> (<code>Same-Layer Shorts 0 · DRC 0 · Unrouted 0</code>).</sub>
</p>

<p align="center">
  <img src="assets/pcb_layer_by_layer_breakdown.png" alt="Complete 20-Layer PCB Copper Artwork Breakdown across All 4 Boards" width="880" />
</p>
<p align="center">
  <sub><strong>Complete 20-Layer PCB Copper Artwork Breakdown (Antipads &amp; 4-Spoke Thermal Reliefs)</strong>: <strong><code>PelvicHub-8L</code> (8L)</strong> · <strong><code>JointRing-6L</code> (6L, in-line shunts, <code>SMDJ58CA</code>, dual NTC, <code>THVD1450</code> RS-422)</strong> · <strong><code>FootGRF-4L</code> (4L)</strong> · <strong><code>CrutchUI-2L</code> (2L)</strong> — <code>Same-Layer Shorts 0 · DRC 0</code>.</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="Individual Circuit Board Close-Up Tour: PelvicHub-8L, JointRing-6L, FootGRF-4L & CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>Per-Board Close-Up Tour (KiCad 9-Style Copper Pours/Pads + Solo Blender 3D)</strong>: <code>PelvicHub-8L</code> (<code>799</code> seg, <code>72</code> caps, <code>2× TC2030</code>, <code>2×MOPP</code>) · <code>JointRing-6L</code> (<code>942</code> seg, <code>56</code> caps, <code>Ø26 mm</code> bore, <code>TC2030</code>) · <code>FootGRF-4L</code> (<code>208</code> seg, <code>20</code> caps) · <code>CrutchUI-2L</code> (<code>63</code> seg, <code>5</code> caps).</sub>
</p>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="Hardware Frame & 4-Region Adjuster CAD Blueprint Plate (5 Zero-Collision B-Rep STEPs)" width="880" />
</p>
<p align="center">
  <sub><strong>Hardware Frame &amp; 4-Region Adjuster CAD Blueprint Plate (<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>)</strong>: Projected directly from 5 OpenCASCADE <code>.STEP</code> assemblies (<code>ASM-100/200A/300/400/500</code> · <strong><code>328</code> solids · <code>2,897</code> faces · <code>0</code> collisions</strong>) — Pelvis <code>310–430</code> · Thigh <code>360–480</code> · Shank <code>340–460</code> · Shoe <code>220–300</code> / Ankle <code>65–95</code> / Width <code>85–112 mm</code> · <code>1,981</code>-part eBOM.</sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4-Act Macro Adjuster & Joint Detail GIF from Zero-Collision B-Rep STLs" width="840" />
</p>
<p align="center">
  <sub><strong>4-Act Macro Adjuster &amp; Joint Detail (Real Zero-Collision B-Rep STLs · Blender 5.3.1 PBR)</strong>: (1) <code>ASM-100</code> dual-rail pelvis (<code>310↔430 mm</code>) · (2) <code>ASM-300</code> thigh <code>Ø6 17-4PH</code> pin &amp; <code>G10/GFRP</code> sleeves · (3) <code>ASM-300↔200A</code> <code>PCD 52</code> mating + cuff/<code>Boa®</code> · (4) <code>ASM-500</code> shoe slide (<code>220↔300 mm</code>) + Ti ankle stirrup (<code>65↔95 mm</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="Real OpenCASCADE B-Rep 1,981-Part Wearable Exoskeleton Sizing Sweep & ASM-100 Sculpted IP54 Pelvis Exploded View" width="840" />
</p>
<p align="center">
  <sub><strong>Real B-Rep Wearable Exoskeleton &amp; 1,981-Part Master eBOM (<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>)</strong>: <strong><code>7</code> modules · <code>157</code> unique PNs · <code>1,981</code> physical parts (<code>1,004</code> ISO fasteners &amp; retaining hardware) · <code>26.41 kg</code></strong> · <strong><code>155–195 cm</code> 3-axis telescoping sweep</strong> + exploded <code>ASM-100</code> sculpted <code>UL 94 V-0 PC/ABS</code> IP54 pelvis (<code>MGN12H</code> rails, <code>48 V</code> cassette, BLE 6.0 RF window, EPDM O-ring, brass inserts, <code>G10/GFRP</code> galvanic isolation).</sub>
</p>

<p align="center">
  <img src="assets/demo_hardware_enclosure_cad.gif" alt="Blender PBR 3D Mechanical Hardware & IP54 Enclosure Exploded DFA View" width="840" />
</p>
<p align="center">
  <sub><strong>3D Hardware &amp; IP54 Enclosure CAD (Blender PBR Exploded DFA)</strong>: CNC <code>Al 7075-T651</code> + PC/ABS annular joint driver ring (<code>Ø90×23.6 mm</code>, <code>85.6 g</code>, <code>73 s</code> DFA) and injection-molded <code>UL 94 V-0 PC/ABS</code> pelvic 15S4P backplane bay (<code>147×112×33.5 mm</code>, <code>165.8 g</code>, <code>11/11 DFM/DFA PASS</code>).</sub>
</p>

<p align="center">
  <img src="assets/demo_vision_rgbd_stairs.gif" alt="Live Onboard RGB-D Stair Detection" width="520" />
</p>
<p align="center">
  <sub><strong>Live Onboard RGB-D Perception</strong>: 3rd-person + <code>ego_rgbd_cam</code> RGB + metric depth — <code>stair_ascent (94%)</code>, <code>riser 0.17 m</code>, <code>step 0.89 m</code></sub>
</p>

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

## 20-Skill Suite Matrix

> Full input/output contracts, CLI flags, safety invariants, and inter-skill dataflows are documented in **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**.

| # | Skill | Full-Stack Layer | Entry Point |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | Perception (**IMU `R_sb`/shock-gated Madgwick/ZUPT** C++20/C99), **ankle/foot triple fusion**, 3D-LIPM/ICP/ZMP-MPC, AAN+HOCBF, 12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2-DOF Lagrangian CTC, transparency, velocity-form **DOB** & **ADRC/ESO**, **HZD Bézier**, zero-heap **C++20 / C99 codegen** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`** (`SystemInterface`, `ControllerInterface`), `pluginlib`, Xacro, TF2, validator | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/harmonic sizing, **PCB-matched enclosure CAD & factory DFM/DFA** (`.STEP`/`.scad`/`bpy`/SOP), Blender CAD, URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC, **C99 SVPWM/STO**, **IC/MCU/CPU selector (`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`) & flashing guide** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | **17-PCB (`8L/6L/4L/2L`)**, **real per-pin netlist & multi-layer A\* router (`2,372 segs / 1,088 vias`, `0` DRC / `0` shorts / `0` airwires)**, real KiCad 9/10 `.kicad_pcb`/`.kicad_sch` + **Specctra `.dsn`**, **Kelvin (`trykelvin.app`) / OpenPE / Backplane Works**, Cauer thermal | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, **100 kg+ co-designer**, **cable `I²t` fire/pre-charge/crimp validator**, AWG (`≤ 2.5%`), keyed connectors, E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` daily hip/soft-exosuit, `< 50 dBA` UX, Bowden Capstan/tissue compliance, minimal-sensor 5-mode classifier, BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL dynamometer bench & fault injection, ISO 14971 FMEA, IEC 60601-1/80601-2-78/62304 vs ISO 13482, Perera MCID clinical analysis | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | Offline **HTML5 Canvas** 60 FPS gait/ZMP/HOCBF/E-Stop simulator + **MuJoCo 3D** & stdlib 1 kHz 4-scenario verifier | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | Safe 3-layer **Edge AI/RL** budgets + bounded **LLM/VLM** voice JSON tool guardrails + grounded SOAP clinical reports | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | Onboard **RGB-D/stereo/ToF camera** mount & privacy design, depth-to-3D **stair/ramp/obstacle** look-ahead, hysteresis & IMU/FSR dropout fallback | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | Experiment-free **Sim-to-Real RL**, pHRI/actuator/terrain **Domain Randomization**, Layer-0 **HOCBF + NaN/watchdog shield**, zero-heap **C++20/C99 MLP** export | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** pathway planner + **16-gate design gap auditor** (`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP) | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** fatigue & galvanic checker + **eGaN vs Si**, hollow-shaft packaging, **MISUMI KR / Mouser KR / DeviceMart / Eleparts search & 6-file PCB/HW BOM CSV export** | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 16 | **`gait-robot-wireless-ble-mobile-control`** | **BLE 6.0/6.2 & Wi-Fi 6 (`nRF54L15` / `ESP32-C5` + `nRF5340/52840/ESP32-S3/C6`)**, `2.44 GHz` `50 Ω` RF layout & metal/CFRP U.FL link budget, KiCad schematic, GATT & **zero-heap C99 safety bridge** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 17 | **`gait-robot-opensource-cad-cae-web3d`** | **12-repo Open-Source CAD/CAE/Web3D** (`SolidCraft`, `FreeCAD`, `CadQuery`, `build123d`, `OpenSCAD`, `Pyleecan`, `Elmer`, `CalculiX`, `Three.js`, `glTF Transform`, `meshoptimizer`, `Model Viewer`) + shaft-diameter interference test | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 18 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` crossed-roller bearings (`ISO 281/76` `2M/dp`)**, custom motor fabrication & **exploded SVG/SOP blueprint**, COTS motors (`AK80-9`, `RI70/80`, `Maxon`, `TQ ILM`, `Kollmorgen`) & **8-gate driver compatibility** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 19 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13-panel offline WebGL 3D digital-twin + subsystem cutaway explainers** (`36` watertight parts, `GA-01`/`GA-02` SVGs, `12` physics modes, `.3MF/.STL/.STEP/.GLB` 12-file bundle, **6 `subject.json` cutaway explainers, verbatim quote gate & 4-state visual QA**) | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **ESP32 & Nordic nRF firmware development** (`nRF54L15/5340/52840` Zephyr/NCS + MCUboot A/B · `ESP32-C5/C6/S3` ESP-IDF v5.x + NimBLE · dual-bank OTA/RAM/BLE budget · zero-heap ISO C99 `CRC-16`/OTA gate · **Flutter BLE SDK**) | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |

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
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **Formal v1.39.0 specification** for all 20 skills, invariants, I/O contracts, and verification gates |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI (Miller 2016), Stroke (Mehrholz 2020), Parkinson's FOG (Kim 2024 *Nature Medicine*), CP crouch gait (Lerner 2017), Perera (2006) MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins (2015), Browning (2007), **Mooney (2014) AF**, **Yandell (2017)** interface loss, metabolic economy through Luo (2024) |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | Gap-radius scaling, QDD/SEA physics, **Näf (2019)** misalignment taxonomy, Atalante & WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**, **Ames (2019) CBF**, **EES/BSI** (Wagner 2018; Lorach 2023), Sim-to-Real RL & AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 open-source repos**: SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD, Pyleecan/Elmer/CalculiX, Three.js/glTF/meshopt/Model Viewer, **OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **Motor & Driver Deep Physics**: Seok (2015), Yu (2020 `36s42p`), Maxwell shear, **Bertotti (1988)**, NdFeB demag, **Kolar & Round (2006)**, **Harnefors & Nee (1998)**, Si vs eGaN & Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 Open-Source Humanoid RL / Sim2Real / VLA Repos**: `IsaacLab`, `mujoco_playground`, `mujoco_menagerie`, `HumanoidBench`, `loco-mujoco`, `GMR`, `PHC`, `ASAP`, `HOVER`, `holosoma`, `Isaac-GR00T`, `unitree_sdk2` (legacy Isaac Gym flagged + HOCBF exoskeleton mapping) |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com 15-Post PCB Tips · Gemini AI-EDA · PrimePCB (`17.2%`/`44.1%`/`74.7%`) · 2026 GitHub Skills/MCP**: `kicad-pcb-workflow`, `pcb-skill`, `PCB-skills`, `kicad-mcp-pro`, `Konnect`, `tscircuit`, `atopile`, `OpenPE`, `Kelvin` |
| [09-wearable-gait-robot-ble-gatt-specification.md](./docs/09-wearable-gait-robot-ble-gatt-specification.md) | **Wearable Gait-Robot BLE GATT spec & `56` UUID registry** (`7a40xxxx-...`, `31 B` adv, 32-bit fault mask, C99/Dart/Swift/Kotlin codegen) |
| [10-joint-to-central-sensor-bus-architecture.md](./docs/10-joint-to-central-sensor-bus-architecture.md) | **2-tier joint-to-central bus spec, distance & `I2C ≤ 400 pF` linter** (`CAN-FD`/`EtherCAT`/`RS-422`/`SPI`/`UART`, `CRC-16` `16B/24B/20B` & ROS 2 codec) |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./docs/11-interactive-cutaway-explainers-and-visual-qa.md) | **Subsystem cutaway explainers, 4-state visual QA & quote verifier** (`boraiks/illustrate` MIT patterns, 6 gait-robot subsystems, companion-skill guide) |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 7-stage co-design guide pairing these 18 skills with official Antigravity Robotics / CAD / Blender plugins |

---

## Installation (Claude Code · OpenAI Codex · Google Antigravity)

Install the entire 18-skill suite as a native plugin in any of the three supported coding agents.

### 1. Claude Code

**Marketplace install (recommended — run inside Claude Code):**
```text
/plugin marketplace add JAICHANGPARK/gait-robotics-skills
/plugin install gait-robotics-skills@gait-robotics-skills
```

**Or via terminal CLI:**
```bash
claude plugin marketplace add JAICHANGPARK/gait-robotics-skills
claude plugin install gait-robotics-skills@gait-robotics-skills
```

**Local / development loading (without global install):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
claude --plugin-dir ./gait-robotics-skills
```

Verify installation with `/plugin`, then invoke any skill with `/gait-robotics-skills:<skill-name>`.

### 2. OpenAI Codex

**Skills CLI (fastest one-liner):**
```bash
npx skills add JAICHANGPARK/gait-robotics-skills
```

**Repository / Local Plugin Marketplace (`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
cd gait-robotics-skills && codex
# Open /plugins and select "Gait Robotics Full-Stack Suite"
# (or register the cloned directory in ~/.agents/plugins/marketplace.json)
```

**Manual project or global skills directory:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
# Project-scoped
mkdir -p .agents/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* .agents/skills/
# Global (user-scoped)
mkdir -p ~/.codex/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* ~/.codex/skills/
```

### 3. Google Antigravity

**Workspace plugin (recommended):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git .agents/plugins/gait-robotics-skills
```

**Global plugin (macOS / Linux):**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git ~/.gemini/config/plugins/gait-robotics-skills
```

**Global plugin (Windows PowerShell):**
```powershell
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git "$env:USERPROFILE\.gemini\config\plugins\gait-robotics-skills"
```

Enable **Gait Robotics Full-Stack Suite** under **Customizations → Plugins** (restart/refresh if a newly cloned folder is not indexed yet).

### 4. Individual Skills Only

Copy or symlink any single directory under `skills/<skill-name>` into:
- `.agents/skills/` (workspace cross-agent)
- `~/.claude/skills/` (Claude Code)
- `~/.codex/skills/` (OpenAI Codex)
- `~/.gemini/config/skills/` (Google Antigravity)

---

## Usage Guide (How to Prompt & Invoke)

### How Skills Activate
- **Natural language (all 3 agents):** Describe your patient, exoskeleton, PCB, firmware, enclosure, or certification task. The agent automatically selects the matching skills and executes their zero-dependency calculators/generators.
- **Explicit skill invocation:**
  - **Claude Code:** `/gait-robotics-skills:<skill-name>` (e.g., `/gait-robotics-skills:gait-robotics-algorithms`)
  - **OpenAI Codex:** `$<skill-name>` (e.g., `$gait-robot-pcb-hardware-design`)
  - **Google Antigravity:** mention the skill name in chat or pick one of the suggested prompts from `plugin.json`

### Example Prompts (Copy & Paste)

1. **100 kg Complete-SCI Full-Stack Co-Design**
   > "Design a 12-DOF complete-SCI wearable exoskeleton for a 100 kg, 1.78 m adult (pelvis 0.37 m, thigh 0.44 m, shank 0.43 m, foot 0.28 m). Generate the C++20/C99/ROS 2 gait software bundle, matching URDF/MJCF, 15S battery pack, AWG wire harness, and run the 4-scenario simulator check."
2. **Motor-Driver Matching, `.kicad_sch` & FOC Firmware**
   > "Match a motor driver for a 48 V / 60 A peak QDD BLDC actuator (45 µH phase inductance), export the 7-block `.kicad_sch` schematic and BOM, recommend motor-driver IC + MCU (`DRV8353RS`/`LMG1210`, `STM32G474`/`C2000`) with flashing/bring-up steps, and generate zero-heap C99 FOC/SVPWM/STO firmware."
3. **PCB-Matched Enclosure CAD & Factory DFM/DFA**
   > "Generate an IP54 aluminum CNC enclosure (`.STEP`, `.scad`, and Blender script) around my 96×96 mm joint driver PCB with O-ring groove, thermal pad squeeze, Poka-Yoke mounting pins, unidirectional `+Z` assembly, and `FACTORY_ASSEMBLY_SOP.md`."
4. **IMU Calibration & Gait Motion Compensation**
   > "Add PCB-to-body `R_sb` auto-alignment, shock-gated Madgwick attitude estimation, online gyro bias + ZUPT, trunk-tilt torque compensation, and 3-way ankle/foot ground-contact fusion as zero-heap C++20/C99 headers."
5. **Lightweight Materials, GaN & Cable Fire Safety**
   > "Compare CFRP T700, Al 7075-T6, and Ti-6Al-4V for 10⁷-cycle Goodman fatigue and galvanic corrosion, compare eGaN vs Si MOSFETs for hollow-shaft packaging, and audit my harness cables for Onderdonk `I²t` fusing, pre-charge, and crimp heating."
6. **Medical Device Certification & 16-Gate Gap Audit**
   > "Create a regulatory roadmap for MFDS, FDA 510(k) (`PHL`), and EU MDR under IEC 80601-2-78, and run the 16-gate medical certification gap audit against my robot design config and BOM."
7. **BLE 6.0/6.2 & Wi-Fi 6 Wireless Hardware (`nRF54L15`/`ESP32-C5`) & Safe Smartphone App Control**
   > "Select a wireless SoC (BLE 6.0/6.2 `nRF54L15 NORA-B206` vs Dual-Band Wi-Fi 6 `ESP32-C5-WROOM-1`; legacy `nRF5340/52840/ESP32-S3/C6`) for my aluminum-framed 12-DOF exoskeleton, verify TX burst regulator/brownout and `2.44 GHz` Friis link margin with an external U.FL antenna, and export the KiCad 9 schematic, BOM, BLE GATT profile, and zero-heap C99 `CRC-16` safety bridge."
8. **Open-Source CAD/CAE/Web3D Motor Assembly & Shaft-Diameter Interference Test**
   > "Build an editable CadQuery/build123d/FreeCAD/OpenSCAD hollow-shaft motor assembly with separate named parts and labeled assumptions, run a `+4 mm` shaft-diameter interference propagation test, export Pyleecan/CalculiX CAE starters, GLB optimization (`gltf-transform` + `meshoptimizer`), and a Three.js + `<model-viewer>` preview separating visuals from simulation results."
9. **Joint Bearing Life (`ISO 281`), Motor Fabrication Blueprint & COTS Motor/Driver Compatibility**
   > "Compare `THK RU66` crossed-roller vs `6806-2RS` ball bearing under `120 Nm` overturning moment, recommend hollow-shaft COTS motors (`CubeMars RI80`, `TQ ILM 70x18`, `Kollmorgen TBM2G`), verify 8-gate compatibility with `Elmo Gold Twitter` / `EPOS4` / `ODrive Pro` / `Custom STM32G474+DRV8353`, and export the exploded SVG blueprint + assembly SOP."
10. **Korea/Global Parts Search & PCB/Hardware BOM Export (`MISUMI KR` · `Mouser` · `DeviceMart` · `Eleparts`)**
    > "Search required mechanical & electronic parts across MISUMI Korea, Mouser KR, DeviceMart, and Eleparts (no scraping — official search URLs), flag `medical_coc_required` items, and export a 6-file BOM package (`pcb_bom_mouser_kr.csv`, `pcb_bom_kr_devicemart_eleparts.csv`, `pcb_bom_jlcpcb_smt.csv`, `mechanical_bom_misumi_kr.csv`, JSON report, order guide) for a `complete_sci_12dof` robot."

---

## Running the Full Test Suite

```bash
# Run all 18 skill unit-test suites (181 tests)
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
├── plugin.json                        # Antigravity native manifest (v1.39.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code plugin manifest
│   └── marketplace.json               # Claude Code marketplace catalog
├── .codex-plugin/plugin.json          # OpenAI Codex plugin manifest
├── .agents/plugins/marketplace.json   # OpenAI Codex marketplace catalog
├── .github/workflows/ci.yml           # Automated CI (Python 3.12 + Bun)
├── assets/logo.svg                    # Vector plugin logo
├── rules/AGENTS.md                    # Shared SI, REP-103 & hardware/control safety rules
├── docs/                              # Deep research monographs + SKILLS-SPECIFICATION.md
├── skills/                            # 18 self-contained full-stack skills
├── CHANGELOG.md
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
