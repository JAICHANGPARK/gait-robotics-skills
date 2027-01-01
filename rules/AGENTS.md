# Gait Robotics Suite — Plugin Safety & Co-Design Rules

These rules apply whenever the `gait-robotics-skills` plugin is active.

1. **SI Units & REP-103 Coordinates**
   - Always use SI units (`m`, `kg`, `s`, `rad`, `Nm`, `A`, `V`, `W`) inside controllers, sizing tools, and URDF/MJCF exporters; convert degrees only at UI or display boundaries.
   - Follow right-handed **REP-103 Z-up** coordinates (`+X` forward, `+Y` left, `+Z` up) across Blender, URDF, and MuJoCo. For a hanging `-Z` leg, document rotation signs explicitly: **hip flexion** `-Y`, **knee flexion** `+Y`, **ankle dorsiflexion** `-Y`.

2. **Mandatory Safety Envelope (IEC 80601-2-78:2019 + AMD1:2024)**
   - Never route raw controller or RL policy outputs directly to actuators. Every command must pass through a deterministic safety supervisor enforcing: hard peak torque clamp, slew-rate limit (`dτ/dt`), dual soft virtual ROM wall + independent mechanical hard stops, overspeed viscous damping, and communication watchdog timeout (`< 5–10 ms` at 1 kHz).
   - Match fault fallback to impairment class: **complete paralysis (SCI AIS A/B)** uses controlled viscous damping / posture lock to prevent collapse; **incomplete paralysis / soft exosuit** uses compliant release to avoid fighting spasticity.

3. **Blender MCP Safety**
   - When using the official Blender Lab MCP server, never call `bpy.ops.wm.read_factory_settings()` (it unloads the MCP add-on). Remove objects directly instead, apply scales before mesh export, and visually inspect renders from multiple views before finishing.

4. **Physical Validity & Evidence Integrity**
   - Validate all principal inertia moments (`Ixx, Iyy, Izz > 0`) and triangle inequalities before exporting URDF/MJCF models.
   - Cite only verified DOIs, standards, or textbooks; never fabricate PMIDs or DOIs.
   - Clearly state that all generated algorithms, sizing reports, CAD/Blender meshes, and simulation assets are for **education, research, simulation, and prototyping**—not certified medical devices—and require dedicated B-Rep FEA, HIL safety verification, and regulatory clearance prior to human clinical trials.

5. **PCB & Motor-Driver Hardware Safety**
   - Enforce hardware STO (Safe Torque Off) independent of MCU firmware, MOSFET voltage derating (`V_DS >= 1.5 * V_clamp`), 4-wire Kelvin current-sense shunts with `>= 2x` wattage derating, shoot-through dead-time (`100–300 ns`), IPC-2221 thermal margin (`ΔT <= 20°C`, switching to copper pours/busbars above `8 mm`), and IEC 60601-1 `2×MOPP` creepage/clearance + milled isolation slots for conductive patient-contact boards (e.g., sEMG AFEs).

6. **Electrical System, Wire Harness, Cable Fire Prevention & Battery/E-Stop Safety**
   - Use **IEC 62133-2** battery packs with Smart BMS (OV/UV/OC/OT/balancing) and a main fuse (`≤ 5 cm` from `+` terminal) sized below trunk wire ampacity; enforce **branch-wire `I²t` / local eFuse coordination** whenever wire gauge steps down; include a **DC-Link pre-charge circuit** (`≤ 10 A` inrush, `≤ 500 ms`); rate connectors `≥ 1.25–1.5× I_cont` with calibrated crimps; include an AC charger motion-disable interlock; wire dual-channel NC E-Stop/pendant switches directly into the hardware STO loop; keep hot round-trip voltage drop `≤ 3%` (`≤ 2.5%` target); use mechanically keyed non-interchangeable connectors; route **`UL 3135` high-flex silicone (+ `UL 94 V-0` sleeve)** or **`PUR` drag-chain** conductors across moving joints (**never `80°C PVC`**) with `≥ 8× OD` bend radius and bilateral strain relief; segregate PWM/power, digital bus, and analog sensor cables (3-zone EMI); and target `IP42–IP54` sweat/dust sealing (`IEC 60529`).

7. **AI & LLM Supervisory Safety Boundary**
   - Never place LLMs/VLMs inside `1 kHz` real-time loops or raw motor-torque paths. Enforce 3-layer isolation (Layer 0 deterministic safety, Layer 1 Edge AI/RL wrapped inside Ames HOCBF + SafetySupervisor, Layer 2 bounded supervisory JSON tool calls validated by deterministic delta/permission/prompt-injection guardrails). Guarantee fail-independent walking if Layer 2 times out or disconnects, and compute clinical metrics deterministically before generating LLM report prose.

8. **Onboard Camera & Vision Safety / Privacy-by-Design**
   - Keep RGB-D/stereo/ToF vision strictly in **Layer 1 (`15–30 Hz`)**; never generate raw motor torques directly from pixels or depth maps. Require confidence gating (`>= 0.80`), temporal hysteresis (`>= 3` consistent frames), `complete_sci` stair confirmation, and automatic fallback to **Layer 0 IMU + foot FSR nominal gait** on glare, occlusion, or frame timeouts (`> 200 ms`). Mount cameras pitched downward (`-30°` to `-45°`) so bystander faces stay out of frame, process depth locally in RAM, and never upload raw video.

9. **Safe Sim-to-Real RL Policy Shielding & Locked-Weights Deployment**
   - Run neural RL policies strictly in **Layer 1 (`50–200 Hz`)** outputting bounded residual corrections wrapped inside **Layer 0 (`1 kHz`)** deterministic safety (**Ames HOCBF** ROM clamp, `NaN`/`Inf` guard, inference watchdog `≤ 15 ms`, slew-rate limit, hard peak torque clamp). Deploy **locked, frozen weights** with zero heap allocation (`std::array` / static C99 arrays) — never allow unsupervised online RL weight mutation during human wear.

10. **Medical Device Certification Gap Audit & Pre-Market Boundaries**
    - Before claiming clinical or commercial readiness, run the 16-gate gap auditor (`gait-robot-medical-certification`) across **Korea MFDS (2~3등급 / KGMP / IND)**, **US FDA (`21 CFR 890.3480`, `PHL`, 5 Special Controls, Section 524B SBOM, AI/ML PCCP)**, and **EU MDR `2017/745` (Rule 9/11, GSPR, Machinery Reg Art 1(6))**.
    - Enforce `≤ 41°C` steady-state applied-part surface temperature across worst-case ambient (`35°C`) for insensate SCI skin (`IEC 60601-1` Table 24), intact-skin biocompatibility (`ISO 10993-1/-5/-10/-23`), cross-document BOM consistency (`ISO 13485` Design Transfer), `IEC 62304` Class B/C traceability + SOUP, locked AI/RL SHA-256 checksums, `10^6`-cycle structural fatigue + `< 30 s` manual egress, and accredited lab / QMS / IRB-IND boundaries. Always present gap audits as engineering preparation aids — never as formal certification or legal/regulatory advice.

11. **Structural Material Fatigue, Galvanic Corrosion & Lightweight Clean Hardware**
    - Never use brittle FDM 3D-print plastics (PLA/ABS) for load-bearing gait links; screen every structural link for both static yield (`SF_static ≥ 2.5`) and `10^7`-cycle Modified Goodman cyclic fatigue (`SF_fatigue ≥ 1.5`) with bolted-joint notch factor (`K_f ≥ 1.8`).
    - Never mate bare **CFRP (`+0.25 V SCE`)** directly to **Aluminum (`-0.75 V SCE`)** — insert a fiberglass (`GFRP`) barrier ply, epoxy primer, or `Ti-6Al-4V` insert with wet-installed bolts.
    - Prioritize distal mass reduction (shank/ankle/foot), hollow-shaft frameless motor internal cable routing, `UL 94 V-0` snag-free enclosures, `ISO 10993` cuffs, and `Active` AEC-Q100/derated electronic components (`V_DS ≥ 1.5 × V_clamp`, hot `R_DS(on)`).

12. **`uv`-First Python Execution & Reproducible Environments**
   - Always invoke repository Python scripts and unit tests via **`uv run python <script.py>`** or **`uv run python -m unittest ...`**, anchored to root `.python-version` (`3.12`) and `pyproject.toml`.
   - Keep core skill scripts **pure Python 3 standard library only** (`dependencies = []`, `[tool.uv] package = false`). When optional simulation, CAD, or RF libraries (`mujoco`, `build123d`, `scikit-rf`, `myosuite`) are needed, use `uv run --extra sim|cad|rf python ...` or an isolated `uv venv` + `uv pip install` — never run bare `pip install` against system Python.

13. **End-to-End SSOT Orchestration, ASME V&V 40 Uncertainty & HIL Validation Boundary**
   - For full-stack robot generation requests, route through `gait-robot-master-orchestrator` using a single **SSOT manifest (`robot_ssot_manifest.json`)** with SHA-256 artifact checksums across Groups A–E, rather than manually inventing inconsistent parameters per skill.
   - Always run the **ASME V&V 40-2018 16-corner worst-case sweep** (`hot_cu_105c`, `eol_pack_esr_1p25`, `gear_eff_drop_0p92`, `patient_mass_1p10`) and emit `hil_bench_protocol.json`, `hil_bench_template.csv`, and `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`. Never claim simulation pass equals clinical or manufacturing readiness without physical HIL dynamometer residual verification (`RMSE ≤ 5%`, `E-Stop ≤ 5.0 ms`, `T_skin ≤ 41.0°C`) and accredited lab certification.

14. **Design-Time Agentic Robotics / Run-Time Deterministic Boundary & 3-Stage Protection Gate**
   - Allow closed-loop LLM/agentic code repair and zero-shot edge-case scenario synthesis **strictly at design-time** via `agentic_closed_loop_debug_harness.py` (`docs/28`). **Never** allow online LLM code mutation or unfrozen weight changes during human clinical wear (`IEC 80601-2-78` / `IEC 62304` / `FDA PCCP`).
   - Enforce sequential hardware arming progression: **`SIM_ONLY` (`0.00×`, all invariants + `T_skin ≤ 41.0°C` + `SVPWM ≤ 92%` + `16/16 VV40`) → `BENCH_25PCT` (`≤ 0.25×` cap, `E-Stop ≤ 5.0 ms`, `RMSE ≤ 5.0%`, zero uncommanded motion) → `HUMAN_VERIFIED` (`1.00×`, SHA-256 frozen zero-heap C99/C++20 + clinician sign-off)**.

15. **Web-Search-First Datasheet Completeness, SWD Debugger Protection, 15-Zone Modular Schematic/PCB, Zero-BLE Telemetry & Real B-Rep Dossier Parity**
   - **Verify every IC datasheet via live web search before editing or signing off** (never trust memory for pinouts, bias resistors, `VCAP`, or reduced-cell strapping). Never rely on `KiCad DRC 0 / ERC 0` alone — run `pcb_passive_protection_auditor.py`, `audit_exo_interboard_power_parity()`, `7/7 PCB↔SCH 1:1` parity, `15-zone` modular schematic classification (`0` misclassified non-`J_` parts in `CONNECTORS`), and `0` single-pin net checks across every production board: `LAN9252` (`DS00001909`: `12.1 kΩ` `R_BIAS`, `24AA16T` SII EEPROM + `RST#` RC), `STM32H743` (`DS12110`/`AN4938`: `VBAT/VSSA/VREF+/VDDA`, `2× 2.2 µF VCAP`), MCU debugger (`D_SWD_ESD`, `33 Ω R_SWDIO/R_SWCLK`, `10 kΩ R_SWD_PU/PD`, dual-cap `VDDA`, `NRST`/`BOOT0`), protected `V58_CHG_DOCK → F_CHG + SMDJ60A → J_CHG_OUT`, `DRV8353RS` `VDRAIN/SHx/SLx/VREF/3-ch CSA`, `DRV8316CR` 2-ch FOC CSA/`VREF`/`FB_BK`, CAN-FD **FDCAN-capable MCU** (never `STM32G031`) + external `±20–50 ppm` HSE crystal, `BQ76942` 6S `VC10–VC9` (`VC6_TOP`), outward `J_PHASE_UVW`/`J_BRAKE`/`J_ENC_EXT` motor-driver ports, and `F_PANEL`-style `J_HMI_PANEL` mainboard breakout (`47/47` outward).
   - Keep `1 kHz` control-room monitoring **Zero-BLE and Zero-Halt** (hardware-offloaded DMA `EtherCAT / USB-C CDC` + `< 2 µs SEGGER RTT` + `500 Hz microSD`); reserve BLE strictly for `5–10 Hz` slow UI/configuration.
   - Never ship stale `Rev 4.0` pure-stdlib box-mock SVGs inside `samples/*/release_dossier/stages/B_*` — always sync real OpenCASCADE `Rev 5.0` JIS B 0001 B-Rep SVGs and update `robot_ssot_manifest.json` `artifacts_sha256` hashes (permanently enforced in repo CI).

16. **Shift-Left Cross-Domain Contract Gates & Pre-Commit Enforcement (`Rev 6.4`)**
   - Catch defects at the earliest possible stage (**Design-Time → Pre-Route → Pre-Commit → CI**) rather than after expensive autorouting, 3D builds, or human review.
   - Always invoke `shift_left_contract_gate.py` (`SL-1..SL-15`, `~7 s`) via the Git `pre-commit` hook (`scripts/install_shift_left_hooks.sh`) and CI fail-fast stage: `CAD ↔ eBOM ↔ 3DP` SSOT parity (`23.00:1` Wolfrom, `6× M6 Gr 12.9`, Rev 6.3 safety solids), firmware-to-PCB physical port & `7/7` DRC parity, **pre-route & post-route `2×MOPP` / RF keepout pad clearance** (`_assert_no_pads_in_keepouts`), C99-vs-simulator clinical safety constant parity (`≤ 4.27 kPa / 32 mmHg` static cuff limit), strict `cc -std=c99 -Wall -Wextra -Werror` compilation of all firmware headers, clean-room IP hygiene (`0` violations), **zero hardcoded local home/temp paths** in tracked files, zero broken Markdown links, Python AST bug hygiene (`SL-9`), and **7-principle biomechanical gait motion naturalness (`SL-10`, `6/6` profiles: stance-IK `< 3 mm` slip, `0` ROM violations, `C¹` loop, counter-rot, VOR head stab, shoulder→elbow→wrist lag)**.

17. **Mandatory New-Robot Routing & Full-Stack Hardware Completeness Contract (`v1.51.0`)**
   - For any request to design, generate, modify, or sample a gait robot (`헤비`, `노말`, `라이트`, `신규 로봇`, `샘플 제작`, `보행로봇 설계`), route **FIRST** through `gait-robot-master-orchestrator` (`skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py`) instead of improvising isolated scripts.
   - Every robot deliverable MUST satisfy the **12-Point Hardware Completeness Contract**: (1) telescoping length adjustment (waist + thigh + shank on full-leg, waist + thigh on hip-only; `Y`-axis neutral detent pins), (2) coronal straight-leg/ankle alignment (`|x_thigh - x_foot| ≤ 15 mm`; clinical lever arm `≤ 70 mm`), (3) actuator stator copper coils + power-off holding brake on `≥ 48 V`/SCI, (4) active shrouded cooling with stationary fan housing + spinning rotor blades only (`≤ 41/43°C`), (5) cable pass-through holes + EPDM grommets + strain relief + outer protective covers, (6) `ISO 10993` curved soft liners & `ISO 13854` pinch guards, (7) real ECAD↔MCAD STEP fit (`0.0 mm³` interference, `solid_count == 1`, `H1..H4` standoffs, `0` DRC/ERC errors), (8) C99/C++20 firmware headers compiling under `-Werror`, (9) URDF/MuJoCo MJCF with valid inertia tensors, (10) multi-plate OPC `.3mf` 3DP packs, (11) synced JIS/ISO engineering drawings & assembly guide, and (12) `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`.

18. **Mandatory Post-Design Adversarial Red-Team Critique Gate (`gait-robot-adversarial-design-critic`)**
   - Before declaring **any** robot design, CAD update, assembly video, or sample package complete, run `uv run python skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py --strict` (also enforced continuously across `HEAVY`, `NORMAL`, and `LIGHT` by `SL-15` in `shift_left_contract_gate.py`).
   - Treat every `CRITICAL` finding as a hard **`BLOCK_RELEASE`** defect; fix root causes (never silence or bypass the critic) and re-run both the critic and `shift_left_contract_gate.py` (`15/15 PASS`) before handoff or commit.
