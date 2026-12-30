---
name: gait-robot-design-blender
description: >-
  Guides electromechanical design, motor/gearbox sizing (BLDC, QDD, SEA, harmonic,
  Bowden cable), Winter anthropometric link layout, passive-DOF misalignment
  mitigation, procedural Blender (bpy + official Blender Lab MCP) 3D CAD and
  gait-cycle animation, and URDF/MuJoCo MJCF/STL export for lower-limb gait
  rehabilitation and assistive robots. Use when designing exoskeleton frames,
  sizing joint actuators/batteries, generating Blender 3D models or renders,
  or exporting physically valid inertial robot descriptions for simulation and
  control co-design with gait-robotics-algorithms.
---

# Gait Robot Design & Blender CAD

End-to-end engineering runbook for designing lower-limb exoskeleton and gait-rehabilitation hardware that pairs directly with [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md). Keep units strictly metric (`m`, `kg`, `s`, `rad`, `Nm`), enforce REP-103 Z-up coordinate conventions across Blender/URDF/MuJoCo, and verify mechanical safety stops independently of software.

## 1. Impairment-to-Hardware Sizing Matrix

| Patient Profile | Target Torque Support | Preferred Actuator Topology | Structural Stiffness & Mass Priority | Mechanical Hard-Stop Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Complete Paralysis** (SCI AIS A/B) | ~100% sagittal load & posture | High-ratio harmonic/cycloidal (`N=50–100`) or high-torque planetary + brake | High bending stiffness (`SF ≥ 2.5–3.0`), pelvis/trunk frame | Mandatory rigid stops + locking brake on power loss |
| **Incomplete Paralysis / Stroke** (AIS C/D, Hemiparesis) | ~25–50% assist-as-needed | **QDD** (`N=6–12`) or **SEA** with high backdrivability | Ultra-low distal inertia (keep shank/ankle light) | Soft ROM margin + independent hard stops |
| **Foot Drop / Mild Deficit** (Soft Exosuit) | Ankle DF/PF pulse (~15–35% peak) | Waist-mounted BLDC + **Bowden cable** | Minimal distal mass (< 0.5 kg at foot/shank), compliant cuffs | Cable tension fuse + max travel stop |
| **Pediatric / Cerebral Palsy** | Low-to-moderate scaled by mass | Compact QDD (`N=6–9`) or miniature SEA | Telescopic multi-size adjusters, narrow cuffs | Tight pediatric ROM stops + low thermal limit |

## 2. Five-Step Co-Design Workflow

1. **Anthropometry & Joint Load Envelope**
   - Scale segment lengths (`thigh ≈ 0.245 H`, `shank ≈ 0.246 H`, `foot ≈ 0.152 H`, `pelvis ≈ 0.191 H`), masses, and CoM locations from target height `H` and mass `M` (Winter, 2009; Drillis & Contini, 1966).
   - Determine peak/RMS torques and velocities for Hip, Knee, and Ankle. Read [02-anthropometry-kinematics-and-misalignment.md](./references/02-anthropometry-kinematics-and-misalignment.md).

2. **Actuator, Gearbox & Thermal/Battery Sizing**
   - Compare **QDD**, **SEA**, **Harmonic**, and **Bowden cable** topologies. Verify torque margin, continuous $I^2 R$ copper loss, peak back-EMF voltage vs `V_bus`, reflected inertia $J_{\text{ref}} = N^2 J_m$, and battery Wh/mass.
   - Read [01-actuator-and-motor-sizing.md](./references/01-actuator-and-motor-sizing.md) and run `scripts/actuator_sizing.py`.

3. **Kinematic Compatibility & Passive DOFs**
   - Mitigate human knee polycentric ICR drift and oblique ankle misalignment using passive DOFs (`1R+1P` / `2R+1P`), compliant cuffs, and telescopic adjusters (`±5 cm`).
   - Check structural bending moments and distal mass penalty before locking link geometry.

4. **Procedural 3D CAD & Gait Rig in Blender (`bpy`)**
   - Use Blender for parametric visual assembly, actuator housings, articulated Rancho 8-phase animation, simplified collision hulls, and STL/OBJ/GLB export. (Note: use dedicated B-Rep CAD such as FreeCAD/CadQuery/SolidWorks for tolerance-critical CNC drawings and FEA.)
   - Follow REP-103 right-hand Z-up (`+X` forward, `+Y` left, `+Z` up; apply scale before export). Read [03-blender-parametric-cad-and-mcp.md](./references/03-blender-parametric-cad-and-mcp.md).

5. **Inertial Audit & Simulation Export**
   - Validate all principal inertia moments (`Ixx, Iyy, Izz > 0`) and triangle inequalities (`Ixx + Iyy >= Izz`, etc.).
   - Export URDF (ROS 2 / Isaac Lab) and MuJoCo MJCF (`scripts/urdf_mjcf_exporter.py`), then pass link masses, joint limits, and `max_torque_nm` into `gait-robotics-algorithms` (`SafetyLimits`, `LIPMBalanceController`). Read [04-urdf-mjcf-inertia-and-simulation-export.md](./references/04-urdf-mjcf-inertia-and-simulation-export.md).

## 3. Blender Lab MCP Guardrails

- Use the official **Blender Lab MCP** server (`blender_blender`) when connected; **never** run `pip`/`uv` against PyPI `blender-mcp` (unrelated package).
- **NEVER call `bpy.ops.wm.read_factory_settings()`** inside MCP sessions — it unloads the MCP add-on. Clear scene objects directly instead:
  `for obj in list(bpy.data.objects): bpy.data.objects.remove(obj, do_unlink=True)`
- Always visually inspect generated geometry via viewport render/screenshot (sagittal, frontal, and isometric views) before completing a CAD task.
- If `blender_blender` is unavailable, run `scripts/blender_exoskeleton_generator.py --dry-run` to validate parametric dimensions or run headless via `blender --background --python ...`.

## 4. Reference Index (Progressive Disclosure)

- [references/01-actuator-and-motor-sizing.md](./references/01-actuator-and-motor-sizing.md) — BLDC motor physics, QDD vs SEA vs Harmonic vs Bowden, thermal/voltage/battery equations.
- [references/02-anthropometry-kinematics-and-misalignment.md](./references/02-anthropometry-kinematics-and-misalignment.md) — Winter/Drillis-Contini scaling, polycentric knee misalignment, passive DOFs, beam bending sizing, and **clinical AFO / shoe cradle standard** (coplanar flush deck, 15° rocker outsole, L-yoke malleolus clearance, zero upward protrusions).
- [references/03-blender-parametric-cad-and-mcp.md](./references/03-blender-parametric-cad-and-mcp.md) — REP-103 coordinate alignment, Blender Lab MCP safe workflow, `bpy` collections, STL export & headless CLI.
- [references/04-urdf-mjcf-inertia-and-simulation-export.md](./references/04-urdf-mjcf-inertia-and-simulation-export.md) — Parallel Axis Theorem, inertia validity checks, URDF & MuJoCo MJCF templates, algorithm handoff.
- [references/05-mechanical-safety-and-references.md](./references/05-mechanical-safety-and-references.md) — IEC 80601-2-78 mechanical hard stops, pinch-point guards, quick-release straps, thermal limits, verified DOIs.
- [references/06-pcb-enclosure-ecad-mcad-and-factory-dfm-dfa.md](./references/06-pcb-enclosure-ecad-mcad-and-factory-dfm-dfa.md) — ECAD–MCAD PCB clearance, `IP54` O-ring squeeze (`15–25%`), mold draft/fillet DFM, **unidirectional `+Z` factory DFA**, asymmetric Poka-Yoke pins, and EOL QC SOP.
- Deep physics monograph: [docs/06-electric-motor-and-driver-physics-research.md](../../docs/06-electric-motor-and-driver-physics-research.md) — **Seok (2015)**, **Yu (2020) `36s42p` QDD**, Maxwell shear stress, **Bertotti (1988)** core loss, and **NdFeB `N42SH`/`N45UH`/`N42EH`** demagnetization.
- SCI weight literature & 12 lessons learned: [docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) — Spungen/Gorgey/Laughton body composition, FDA caps (`100–113 kg`), `135.30 kg` full-load catches & `PEL-125/126` load-path rules.
- Anatomical musculoskeletal & soft-tissue pHRI proof: [docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md](../../docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) — `500 Hz` MuJoCo 4.2 proof that `±15 mm` passive knee ICR slider cuts thigh cuff pressure (`38.3 → 24.5 kPa`, `-36%`) and parasitic shear (`140.3 → 97.5 N`, `-31%`) vs rigid 1-axis knee.

## 5. Executable Scripts

All scripts work with **Python 3 standard library only** (`blender_exoskeleton_generator.py` uses `bpy` only when invoked inside Blender or MCP).

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/actuator_sizing.py](./scripts/actuator_sizing.py) | BLDC/QDD/harmonic torque, thermal, voltage, reflected inertia, and battery pack sizing | `uv run python scripts/actuator_sizing.py --demo` |
| [scripts/urdf_mjcf_exporter.py](./scripts/urdf_mjcf_exporter.py) | Winter anthropometric scaling, inertia validation, URDF & MuJoCo MJCF export | `uv run python scripts/urdf_mjcf_exporter.py --demo` |
| [scripts/blender_exoskeleton_generator.py](./scripts/blender_exoskeleton_generator.py) | Parametric exoskeleton spec (`--dry-run`) and live Blender `bpy` generator/animator/STL exporter | `uv run python scripts/blender_exoskeleton_generator.py --dry-run` |
| [scripts/blender_step_by_step_assembly_animator.py](./scripts/blender_step_by_step_assembly_animator.py) | **Blender 5.3.1 Real-CAD + Real-KiCad 10-stage assembly animator**: imports `ASM-100`/`ASM-200A` real B-Rep solids (`221` solids), parses all 3 real KiCad 10 `.kicad_pcb` boards (`PelvicHub-8L`, `JointRing-6L`, `BMS-Charger-4L`: `552` FPs, `3,978` `F.Cu` traces, `995` vias) & drives **quaternion 2-phase coaxial + helical-pitch fastener kinematics** (washers → bolts → rear hex nuts); exports `.blend`, MP4, GIF, close-ups & contact sheet | `uv run python scripts/blender_step_by_step_assembly_animator.py --dry-run` |
| [scripts/test_blender_step_by_step_assembly.py](./scripts/test_blender_step_by_step_assembly.py) | Pure-stdlib unit tests verifying real KiCad `.kicad_pcb` parsing (`136×96`, `OD 94/ID 26`, `124×76`, `>=500` FPs, `H1..H4`), quaternion 2-phase fastener metadata & `--dry-run` JSON export | `uv run python -m unittest -v scripts/test_blender_step_by_step_assembly.py` |
| [scripts/test_design_tools.py](./scripts/test_design_tools.py) | Unit test suite validating sizing math, XML validity, inertia tensors, and Blender spec safety | `uv run python -m unittest -v scripts/test_design_tools.py` |
| [scripts/pcb_enclosure_cad_generator.py](./scripts/pcb_enclosure_cad_generator.py) | Generates **PCB-matched enclosure CAD** (`Build123d .STEP`, `OpenSCAD`, `Blender bpy`), DFM/DFA checks & **`FACTORY_ASSEMBLY_SOP.md`** | `uv run python scripts/pcb_enclosure_cad_generator.py --demo` |
| [scripts/test_pcb_enclosure_cad.py](./scripts/test_pcb_enclosure_cad.py) | Unit tests for O-ring/thermal pad squeeze, draft/wall DFM failures, asymmetric Poka-Yoke pins & CAD syntax safety | `uv run python -m unittest -v scripts/test_pcb_enclosure_cad.py` |
| [scripts/wearable_sizing_enclosure_cad.py](./scripts/wearable_sizing_enclosure_cad.py) | Parametric **3-axis telescoping sizing** (`Pelvis 310–430 / Thigh 360–480 / Shank 340–460 mm`, `155–195 cm`), pin double-shear/Euler buckling SF, **molded UL94 V-0 PC/ABS IP54 shells** & OpenSCAD export | `uv run python scripts/wearable_sizing_enclosure_cad.py --height-cm 178 --mass-kg 100 --out-dir ./sizing_cad` |
| [scripts/test_wearable_sizing_enclosure_cad.py](./scripts/test_wearable_sizing_enclosure_cad.py) | Unit tests for patient height scaling, detent-pin shear/buckling `SF >= 3.0`, IP54 gasket squeeze & `.scad` export | `uv run python -m unittest -v scripts/test_wearable_sizing_enclosure_cad.py` |
| [scripts/mechanical_assembly_bom_cad.py](./scripts/mechanical_assembly_bom_cad.py) | Hierarchical **7-module / `160 PNs` / `1,993`-part / `1,012`-fastener (`35.30 kg` Rev 6.1) eBOM & mBOM generator** (ISO 4762/10642/2338/DIN 471, Nord-Lock, brass heat-set inserts, G10/GFRP galvanic isolation, `UL 94 V-0`, `ISO 10993`, `IEC 80601-2-78` ROM stops, module-to-module PCD mating & torque audit) | `uv run python scripts/mechanical_assembly_bom_cad.py --height-cm 178 --mass-kg 90 --out-dir ./master_assembly_cad` |
| [scripts/test_mechanical_assembly_bom_cad.py](./scripts/test_mechanical_assembly_bom_cad.py) | Unit tests verifying `>= 1,000` parts, fastener preload/engagement/clearance, galvanic/medical compliance & 5-file package export | `uv run python -m unittest -v scripts/test_mechanical_assembly_bom_cad.py` |
| [scripts/mold_and_3dp_dfm_audit.py](./scripts/mold_and_3dp_dfm_audit.py) | **Injection-mold tooling DFM** (draft, rib/wall `<= 0.65`, fillets, undercuts, IP54 O-ring squeeze) + **3D-print DFM** (watertight, `Z=0`, overhang, heat-set inserts) + **pure-stdlib `.3MF` writer** | `uv run python scripts/mold_and_3dp_dfm_audit.py --demo` |
| [scripts/export_all_parts_3dp_pack.py](./scripts/export_all_parts_3dp_pack.py) | **All-Parts 3D-Printable STL + Multi-Plate `.3MF` Pack Exporter** (`250×250×250 mm`): exports **100% of non-COTS mechanical parts** (optimal flat `Z=0`, auto-splits `>250 mm` into `_SplitA/_SplitB`, `trimesh` watertight repair, Tier 1 LPBF Metal/PA12-CF Proto vs Tier 2 Direct PA12-CF/SLS vs Tier 3 Direct TPU 95A/85A, `cots_excluded_manifest.json`, Korean print guide & build-plate contact sheets) | `uv run --with build123d --with trimesh --with matplotlib --with pillow --with scipy python scripts/export_all_parts_3dp_pack.py --preset all` |
| [scripts/test_mold_and_3dp_dfm_audit.py](./scripts/test_mold_and_3dp_dfm_audit.py) | 6 unit tests verifying mold sink/draft/undercut gates, FDM vs MJF overhang rules & valid OPC `.3MF` XML export | `uv run python -m unittest -v scripts/test_mold_and_3dp_dfm_audit.py` |
| [scripts/structural_fracture_fatigue_auditor.py](./scripts/structural_fracture_fatigue_auditor.py) | **Mandatory Anti-Fracture / Fatigue / Asymmetric Coronal / Anti-3DP Gate** (pure stdlib): rejects `PLA/PETG/ABS/FDM/resin` in load paths, checks `2.5×BW` AFO L-yoke & `≥ 24 mm` bolt spacing, `10⁷` notched fatigue, **Y-axis detent hole orientation, `400/212.5 Nm` coronal bearing `C0`**, `HGR15+` rails, and lightweight bump + real abduction hinge | `uv run python scripts/structural_fracture_fatigue_auditor.py --demo` |
| [scripts/test_structural_fracture_fatigue_auditor.py](./scripts/test_structural_fracture_fatigue_auditor.py) | Unit tests blocking 3DP load paths, thin saddles, close bolts, X-axis extreme-fiber holes, undersized CRB bearings, fake hinges & weight-bearing contraindications | `uv run python -m unittest -v scripts/test_structural_fracture_fatigue_auditor.py` |
| [scripts/ip_cleanroom_auditor.py](./scripts/ip_cleanroom_auditor.py) | **Clean-Room Originality & IP/Trademark Auditor** (pure stdlib): flags competitor robot imitation cues and patented third-party closure trademarks across non-regulatory skills & B-Rep CAD scripts (`docs/34`) | `python3 scripts/ip_cleanroom_auditor.py --scan-repo` |
| [scripts/test_ip_cleanroom_auditor.py](./scripts/test_ip_cleanroom_auditor.py) | 4 unit tests covering competitor cues, closure trademarks (`Board` safe), regulatory predicate exclusions & live-repo clean-room pass | `python3 -m unittest -v scripts/test_ip_cleanroom_auditor.py` |
| [scripts/biomechanics_ergonomics_auditor.py](./scripts/biomechanics_ergonomics_auditor.py) | **Mandatory Multidisciplinary Biomechanics, Ergonomics, Physics & EE Gate** (pure stdlib): ANSUR II `330–410 mm` hip fit, `≤ 25/35 kPa` cuff ulcer limits, `≥ 35 mm` peroneal nerve relief, `±15 mm` passive knee ICR compliance, Browning (2007) CoT, `≤ 41°C` thermal, doffing & `2×MOPP`/STO | `uv run python scripts/biomechanics_ergonomics_auditor.py --demo` |
| [scripts/test_biomechanics_ergonomics_auditor.py](./scripts/test_biomechanics_ergonomics_auditor.py) | Unit tests covering ANSUR II hip fit, cuff pressure limits, nerve/ICR alignment, Browning CoT/thermal & EE patient safety | `uv run python -m unittest -v scripts/test_biomechanics_ergonomics_auditor.py` |
| [scripts/cad_interface_clearance_auditor.py](./scripts/cad_interface_clearance_auditor.py) | **Clean-Room OCCT Interface Clearance, `0.000 mm` Seizure & Dual-Side Axial Retention Auditor** (pure stdlib top-level; lazy `build123d` `.distance()`): evaluates `MATE`/`RUB`/`CLEAR`/`ENGAGE`/`FREE` contracts, blocks coincident-face rotating seizures, requires declared bearings for `RUB`, enforces fixed `+axis`/`-axis` stop chains (rejecting floating spacers), and checks pre-build gear divisibility & mass/bbox bounds | `uv run --with build123d python scripts/cad_interface_clearance_auditor.py --contract <c.json> --step <a.step> --manifest <m.json>` |
| [scripts/test_cad_interface_clearance_auditor.py](./scripts/test_cad_interface_clearance_auditor.py) | Pure-stdlib unit tests (incl. mandatory negative tests) for `0.000 mm` seizure rejection, undeclared `RUB` bearing rejection, spacer-only retention rejection, and planetary assembly/mass drift gates | `uv run python -m unittest -v scripts/test_cad_interface_clearance_auditor.py` |
| [../../docs/CAD_DESIGN_SPECIFICATION.ko.md](../../docs/CAD_DESIGN_SPECIFICATION.ko.md) | Detailed Korean CAD Design Specification covering 6-DOF sizing/adjusters (pelvis `310–430`, thigh `360–480`, shank `340–460`, shoe `220–300` / ankle `65–95` / width `85–112 mm`), 5 zero-collision OpenCASCADE `.STEP` assemblies (`328` solids, `0` collisions), PCD mating/torque schedule, galvanic isolation & `< 90 s` clinical fitting SOP | Read directly |

## 6. Mechanical Safety Checklist

- [ ] **Independent Mechanical Hard Stops:** Physical lugs/bumpers placed outside software soft ROM walls (`IEC 80601-2-78`).
- [ ] **Pinch-Point & Shear Shielding:** Rotating gears, linkages, and telescoping sliders enclosed or guarded.
- [ ] **Modular Orthotic Docking (`LSO / KAFO / AFO` Don-then-Dock) & Anti-Injury CAD Standard:** Never model sharp 90° rectangular box cuffs against human skin. Every wearable cuff must pass `audit_orthotic_interface_safety()` (`--audit-orthotic-spec orthotic_interface_spec.json`): curved anatomical shell, **flared rim lip (`R ≥ 6–8 mm`)**, **3-layer washable `ISO 10993-5/-10` soft liner** (`viscoelastic open-cell PU foam` + `3D breathable spacer mesh` + `medical silicone micro-grip`, `≥ 10 mm` clinical/heavy, `≥ 6 mm` daily), **`±15 mm` passive vertical ICR slider + `±6–8°` swivel gimbal quick-release dock**, bony/nerve relief (`≥ 35 mm` peroneal nerve, `≥ 12 mm` malleolus, `≥ 6 mm` tibial crest, ASIS/sacral), **`ISO 13854` anti-pinch joint shields**, **recessed body-side fasteners**, **`≤ 4.27 kPa (32 mmHg)` static / `≤ 25 kPa` cyclic / `≤ 35 kPa` peak**, and generic open-standard closures (`cam-ratchet ladder strap`, `twin-tab quick-release buckle`, `hook-and-loop strap`).
- [ ] **Quick-Release Doffing & 4-Layer Loose-Cuff Prevention (`docs/32` / `docs/35`):** Straps and cuffs releasable in `< 30 s` without power (including red-anodized **`QDD-225B` manual power-off brake release cam** on holding-brake actuators); pair torque-limiting cam-ratchet ladder strap (`2.5–4.2 kPa` static ≤ `32 mmHg` Landis limit / `≤ 25 kPa` cyclic + `1,800 s` relief alert), `ISO 10993` silicone micro-grip liners (`μ ≈ 0.8–1.0`), skeletal anchoring, and `J_CUFF_FIT` FSR + buckle interlock (`torque_scale ≤ 1.0`).
- [ ] **Paralytic Shoe-On-Robot Foot Sensing & Overload Stops (`docs/33` / `docs/35`):** Place 4× `17-4PH` shear-beam load cells sub-surface under a coplanar shoe deck protected by **4× `FT-504B` `Ti-6Al-4V` `0.25 mm` overload stopper rings**, add `FT-512` `1.5 kPa` in-shoe heel-cup seated sensor (`J_HEEL_CUP` on `FootGRF-4L`), and run `paralytic_shoe_foot_contact.h` lifted auto-tare + chatter/stuck + `SENSORLESS_UPPER_LEG_FALLBACK`.
- [ ] **IP54 Louver Baffles & Battery Thermal Shielding (`Rev 6.3`, `docs/35`):** Pair open cooling louvers with **internal splash-labyrinth baffles + hydrophobic `ePTFE` vent membranes (`PEL-127`)**, a **`1.5 mm` ceramic-mica lumbar thermal barrier (`PEL-128`)**, and a **rear-bottom pressure-relief vent (`PEL-129`)** directed away from the patient's spine (`IEC 62133-2`).
- [ ] **Clean-Room Originality & Anti-Imitation IP Hygiene (`docs/34`):** Create an **original** first-principles robot architecture — NEVER imitate existing commercial exoskeleton silhouettes, industrial trade dress, or patented closure brands. Use generic open-standard hardware terms (`cam-ratchet ladder strap`, `twin-tab quick-release buckle`, `hook-and-loop strap`) and pass `scripts/ip_cleanroom_auditor.py --scan-repo`. *(Engineering hygiene only — complete a formal patent-attorney Freedom-to-Operate (FTO) search prior to commercialization.)*
- [ ] **Surface Temperature & STO:** Touchable surfaces stay below `41–43°C` continuous; hardware E-Stop / Safe Torque Off present.
- [ ] **No 3D-Printed Thermoplastics in Load Paths:** **HARD REJECT** `PLA`/`PETG`/`ABS`/`ASA`/`TPU`/SLA resin/unreinforced `PA12` FDM/SLS on primary load-bearing struts, yokes, sliders, clevises, or brackets (cosmetic covers/pads only).
- [ ] **Structural Fracture & `10⁷`-Cycle Fatigue Gate:** Run `scripts/structural_fracture_fatigue_auditor.py` — enforce `SF_static ≥ 2.5` at `2.5×BW` stumble, `SF_fatigue ≥ 1.5` at `10⁷` notched cycles (use `Ti-6Al-4V` / `17-4PH` for high-cycle detent-hole sliders), `HGR15+` pelvic rails for `100 kg` loads, and height-lock bolt spacing `≥ 24 mm`.
- [ ] **Asymmetric Left/Right Leaning & Coronal Collapse (`audit_asymmetric_coronal_lean`):** Orient telescoping detent holes along the **coronal neutral axis (`Y`)**, size Hip CRB for `400 Nm` (`THK RB8016`, `C0 = 42.1 kN`) and Ankle CRB for `212.5 Nm` (`THK RB6013`, `C0 = 24.3 kN`), and reinforce ankle L-yoke (`11.0/12.5 mm Ti-6Al-4V`, `SF ≥ 3.3`).
- [ ] **Biomechanics, Anatomy & Ergonomics (`biomechanics_ergonomics_auditor.py`):** Adult hip inner breadth covers **ANSUR II `330–410 mm`**, cuff interface pressure **`≤ 25 kPa` cyclic / `≤ 35 kPa` peak**, common peroneal nerve clearance **`≥ 35 mm`** below fibular head, **`±15 mm` passive knee ICR compliance slider**, **`audit_pelvic_hip_coaxial_carch(...)` forward wrap-around pelvic C-arch (`85–115 mm` anterior reach to Greater Trochanter + `≥ ±15 mm` AP adjuster + `SF_stat ≥ 2.5 / SF_fat ≥ 1.5 @ 290 Nm`)**, and `IEC 60601-1` `≤ 41°C` / `< 30 s` doffing.
- [ ] **Therapist Grab Handles & Ceiling BWS D-Rings (Clinical Only):** Anchor `PEL-125` therapist handles and `PEL-126` forged D-rings (`ISO 10535 ≥ 2,500 N`) directly into the `PEL-101` aluminum spine via internal tie-bars/gussets — **never** into plastic outer shells; intentionally omit them on `< 3 kg` non-weight-bearing daily devices (`GaitLite-W1`).
- [ ] **Unique eBOM PN, Zero B-Rep Overlap & High-Res Visual QA:** Enforce `DUP_PNS == {}` (caught `PEL-121/122` latch-fastener collision → renamed `PEL-125/126`), `0.0 mm³` solid overlap on `.STEP` checks, and inspect every rendered drawing/GIF contact sheet at high resolution before release.
- [ ] **OCCT Interface Clearance, `0 mm` Seizure, Exact Wolfrom Kinematics & PBR Studio QA:** Run `scripts/cad_interface_clearance_auditor.py` on rotating joints/carriers/guards — volume-overlap `0` is NOT enough because coincident faces (`0.000 mm`) bind in hardware. Require declared `CLEAR` gaps (`>= 1.5 mm` QDD housing↔carrier, `>= 0.8 mm` pinch guard↔carrier), explicit `RUB` bearing elements (`THK RB8016`/`RB6013` CRB), fixed `+axis`/`-axis` retention chains (never terminating on a floating spacer/washer/shim), pre-build planetary divisibility + `verify_wolfrom_kinematics_960_frames` exact Willis check, and **render final 3D CAD showcases in Blender Cycles (Intel Embree) PBR**, never Matplotlib wireframe `Poly3DCollection` plots.
- [ ] **Physical Disclaimer & Pre-Human Bench Gate:** Generated CAD/URDF/MJCF assets are for research/prototyping and require native **3D FEA (`CalculiX/Gmsh`, `ANSYS`, or `Abaqus`)**, physical **`2.5×BW` dummy static load + `1M`-cycle fatigue bench tests**, manufacturing tolerances, HIL testing, and regulatory clearance before human wear.

## 7. Ecosystem Co-Design

- For control algorithms, perception/phase estimation, LIPM-MPC, AAN impedance, and IEC 80601-2-78 software safety envelopes, pair with [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md).
- For the full 6-stage handoff across **Blender**, **CAD and Simulation**, **Robotics Hardware Design**, **Robotics Simulation (MuJoCo)**, **Robotics Planning & Control**, and **Robotics Overview**, read [PLUGIN-ECOSYSTEM-CODESIGN.md](../../docs/PLUGIN-ECOSYSTEM-CODESIGN.md).
