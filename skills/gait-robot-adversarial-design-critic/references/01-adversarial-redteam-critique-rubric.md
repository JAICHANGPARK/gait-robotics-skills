# Adversarial Red-Team Design Critique Rubric (`CRIT-01..CRIT-12`)

This rubric codifies **real engineering bugs caught during development** of `HEAVY (TitanStride-H48)`, `NORMAL (EXO-12DOF)`, and `LIGHT (GaitLite-W1)` so future robot designs cannot repeat them.

## Vector-by-Vector Failure Modes & Lessons Learned

### `CRIT-01` — 3-Axis Length Adjustment & Neutral-Axis Detent
- **Lesson Learned:** Early `HEAVY` assembly videos omitted visible length adjustment mechanisms, and early detent holes sat on extreme-fiber `X` bending axes.
- **What to Attack:**
  - Full-leg clinical/heavy robots MUST have telescoping adjusters for **waist (`pelvis`)**, **thigh**, and **shank**.
  - Hip-only lightweight daily robots (`GaitLite-W1`) MUST adjust **waist** and **thigh** (shank N/A).
  - Detent pin holes MUST be oriented along the **coronal neutral axis (`Y`)**, never the high-stress anterior/posterior bending fibers (`X`).

### `CRIT-02` — Coronal Straight-Leg & Ankle Alignment
- **Lesson Learned:** `NORMAL (EXO-12DOF)` shipped with a **`67.0 mm` inward coronal ankle kink** (`Thigh 185.5 / Shank 193.5 → Foot 126.5 mm`), which passed `SL-1..SL-14` because no gate checked coronal alignment!
- **What to Attack:**
  - Flag any unintended coronal offset `|x_thigh - x_foot| > 15.0 mm` (`CRITICAL`).
  - Flag any clinical/heavy ankle coronal lever arm `> 70.0 mm` (excessive subtalar inversion/eversion torque).

### `CRIT-03` — Actuator Internals & Power-Off Holding Brake
- **Lesson Learned:** Early rendered actuators showed bare aluminum cylinders with floating bolts and **zero stator copper coils** or holding brakes.
- **What to Attack:**
  - Verify stator + **copper coil/winding**, rotor, and gearbox ratio metadata exist in CAD/docs.
  - On `≥ 48 V` / clinical complete-SCI robots, require a **power-off electromagnetic holding brake** with manual release cam.

### `CRIT-04` — Active Thermal & Cooling Fan Kinematics
- **Lesson Learned:** Early `HEAVY` assembly video rotated the **entire cooling fan housing 360°** instead of spinning only the internal rotor blades!
- **What to Attack:**
  - On `≥ 48 V` heavy robots, require shrouded touch-safe cooling heatsink + fan (`≤ 41/43°C` outer shroud).
  - In CAD/animation specs, verify fan housing is fixed (`housing_static: true` or no whole-fan rotation) while internal blades/impeller rotate (`rotor_spins_only: true`).

### `CRIT-05` — Cable Routing, Grommets, Pass-Through Holes & Outer Covers
- **Lesson Learned:** Early renders routed cables straight through solid aluminum housings with **zero pass-through holes or rubber grommets**, and `LIGHT` had cables grazing waist wings.
- **What to Attack:**
  - Require explicit harness/cable routing definitions, pass-through holes or **grommets**, and **outer protective covers/shrouds**.

### `CRIT-06` — Full-Stack Deliverable Completeness
- **Lesson Learned:** `HEAVY (TitanStride-H48)` reached `318` files with CAD/PCB/video but had **`0` C99/C++20 firmware files, `0` URDF/MJCF files, and `0` `.3mf` build plates** compared to `NORMAL` (`968` files) and `LIGHT` (`562` files).
- **What to Attack:**
  - Require every production robot directory to contain: `.step`, `.stl`, `.3mf`, `.glb`, `.kicad_pcb`, `.kicad_sch`, Gerber `.zip`, ISO drawing `.pdf`/`.svg`, assembly guide `.md`, BOM `.csv`, C/C++ firmware (`.h`/`.hpp`/`.c`), simulation model (`.urdf`/`.xml`), and `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`.

### `CRIT-07` — ECAD ↔ MCAD Physical Fit, DRC/ERC & Standoff Fasteners
- **Lesson Learned:** `LIGHT` yellow `XT30` (`10 mm` height) poked through the rear wall until recessed to `y=-119.5 mm`. Early `HEAVY` PCB bolts also targeted copper power bus lugs instead of `H1..H4` M3 mounting holes.
- **What to Attack:**
  - Zero `interference_vol_mm3 > 0.0` in `ecad_mcad_step_fit_audit.json`.
  - Zero stray slivers (`solid_count == 1`).
  - Zero **`severity == "error"`** violations and **`0` unconnected items** in final `*_drc.json` (ignoring `preroute`) and `*_erc.json`.

### `CRIT-08` — Orthotic Interface, Ulcer Pressure, Pinch Guard & Doffing
- **What to Attack:**
  - Curved anatomical shells + `ISO 10993` soft liners, `ISO 13854` pinch guards, forward-open (`+X`) donning, `< 30 s` manual doffing, and Landis capillary limit **`≤ 4.27 kPa (32 mmHg)`** static cuff pressure.

### `CRIT-09` — Structural Anti-3DP Load Path, Coronal Bearings & Hard Stops
- **What to Attack:**
  - Independent mechanical ROM hard stops outside software limits.
  - Zero brittle FDM plastics (`PLA`/`PETG`/`ABS`) in primary load-bearing struts.
  - Crossed-roller bearings (`CRB`) and forged `ISO 10535` BWS D-rings / therapist grab handles on clinical/heavy robots (intentionally omitted on `< 3 kg` daily hip devices).

### `CRIT-10` — ISO Drawing & Documentation Sync
- **What to Attack:**
  - Drawing generator scripts must reflect length-adjustment features (`waist/adjust/detent` on full-leg robots).
  - Zero stale `REV 4.0` / `LEG Rev 4.0` box-SVG markers anywhere inside `release_dossier/`.

### `CRIT-11` — Simulation, Assembly Video & Visual QA
- **What to Attack:**
  - Presence of MuJoCo simulation artifact (`.gif` or `sim_report.json`), Blender assembly manifest/video, and asset QA report.

### `CRIT-12` — IP Clean-Room, Path Portability & Sign-Off Boundary
- **What to Attack:**
  - Zero hardcoded local-home absolute paths anywhere inside tracked text files of the robot directory.
  - Presence of explicit human sign-off checklist separating simulation pass from physical certification.
