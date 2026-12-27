# ISO 13485 Work Instructions, Torque, Safety & EOL QC Standards

Reference specification for generating repeatable, medical-device-grade assembly guides for wearable gait-assist robots (`GaitLite-W1` and `12-DOF Clinical Exoskeleton`).

## 1. ISO 4762 Socket Head Cap Screw (SHCS) Torque & Retention Matrix

| Thread | Class / Substrate | Recommended Torque (N·m) | Validator Upper Bound (N·m) | Threadlocker / Retention | Typical Gait Robot Joint |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **M2** | A4-80 / Brass Insert | `0.25–0.35` | `0.4` | Light nylon patch / dry | Encoder PCB mount, sensor bezel |
| **M2.5** | A4-80 / Al 7075-T6 | `0.45–0.55` | `0.8` | Dry or Loctite 222 (purple) | Mainboard PCBA to spine standoffs |
| **M3** | A4-80 / Brass Heat-Set | `0.70` | `2.2` | Brass insert + EPDM preload | IP54 PC/ABS clamshell cover |
| **M3** | A4-80 / Al 6061-T6 | `1.20` | `2.2` | Dry / Loctite 243 optional | Shell, belt anchor retention plate |
| **M3** | 12.9 / Al 7075-T6 | `1.50–2.15` | `2.2` | `Loctite 243` or `Nord-Lock X3` | QDD stator mount, MGN12H rail, cap |
| **M4** | 12.9 / Al 7075-T6 or Ti-6Al-4V | `3.00–4.90` | `5.0` | `Loctite 243` or `Nord-Lock X4` | Waist wing, yoke, CRB retainer, foot |
| **M5** | 12.9 / Al 7075-T6 / Nylock | `6.00–9.80` | `9.5` (nominal std) / `9.8` (12.9 high-grade) | `Nord-Lock X5` + `Loctite 243` | Pelvis↔Hip QDD, QDD↔Thigh/Shank |
| **M6** | 12.9 / Al 7075-T6 / Steel | `12.0–16.0` | `16.0` | `Nord-Lock X6` + `Loctite 243` | Heavy fixture / harness anchor |

> **Validator Note:** Standard engineering ceiling enforced by `assembly_guide_generator.py`: `M2.5 <= 0.8`, `M3 <= 2.2`, `M4 <= 5.0`, `M5 <= 9.5` (allow override only when verified by `fastener_audit` proof-utilization `< 0.75` for Class 12.9 lubricated joints), `M6 <= 16.0 N·m`.

### Star-Pattern Tightening & Witness Marks
1. Finger-start every bolt to prevent cross-threading in `Al 7075-T6` or brass inserts.
2. Snug opposing pairs at **30% target torque** first, then **70%**, then **100%** in a diametral star pattern (`1-4-2-5-3-6` for 6-bolt flanges).
3. Apply a torque-seal witness stripe (`Dykem Cross-Check` yellow/cyan tamper paint) across bolt head and housing after final click.
4. For `Loctite 243` (medium-strength blue, oil-tolerant): fixture time `10 min`, full cure `24 h` at `22°C` before dynamic load testing.

### 1.2 Complete Loctite, Retaining Compound & Activator Selection Matrix

| Color / Label | Grade | Strength / Type | Target Joints in Wearable Gait Robots | Cure (22 °C) | Mandatory Rule / Warning |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PURPLE** | `Loctite 222` | Low (Removable) | `M2–M2.5` PCB standoffs, encoder bezel, small setscrews | `10 min / 24 h` | Easy service without stripping small hex sockets |
| **BLUE** | `Loctite 243` | Medium (Oil-Tolerant) | **Primary standard** for ALL `M3/M4/M5` motor↔frame, flange, rail, collar bolts | `10 min / 24 h` | Removable with standard hand tools; witness paint required |
| **RED** | `Loctite 263` / `271` | High (Permanent) | `Ti-6Al-4V` ROM hard-stop pins, permanent structural studs | `10 min / 24 h` | Needs `~250 °C` heat to remove — **never** on serviced bolts |
| **GREEN** | `Loctite 609` / `638` | Retaining (Cylindrical) | `6802ZZ` / `RB8016` / `RB3510` bearing races, pressed dowel hubs | `10 min / 24 h` | Thin film only; zero leak into rolling elements/seals |
| **PRIMER** | `Loctite SF 7649` | Activator / Primer | **Passive metals:** `Ti-6Al-4V` (`FT-502B`), `SS304/A4-80`, Hard-Anodized Al | Flash `3–5 min` | **Mandatory** before 222/243/263 on passive metals |
| **BANNED** | **NO ANAEROBIC** | Plastic Crazing Hazard | `PC/ABS` clamshells, `PA12-CF30` cuffs/paddles, `POM` buckles | **DO NOT USE** | Causes stress cracking! Use dry brass inserts, `Nyloc`, or `Loctite 425` |
| **INSPECT** | `Dykem Cross-Check` | Torque Witness Paint | Every torqued structural screw head + housing mating edge | Touch dry `5 min` | Instant visual tamper/backing-out check on floor & clinic |

### 1.3 Fastener Minimization & Consolidation Rules (Boothroyd-Dewhurst DFA)

- **Consolidate Drive Sizes:** Target **3–4 standard metric hex-key sizes** (`M2.5 / M3 / M4 / M5` ISO 4762 SHCS) across the entire robot (`GaitLite-W1`: `3` keys / `62` screws; `EXO-12DOF`: `4` keys / `1,004` screws).
- **Shear-Dowel Offloading (Halve Bolt Count Safely):** Pair every motor↔frame flange with **`2× ISO 2338` m6 dowel pins** + an **`H7/g6` spigot pilot**. Dowels carry radial torque shear while bolts carry pure axial preload — enabling `6×` bolts instead of `10–12×` while maintaining fail-safe redundancy (`zero` single-point failure on human-load joints).
- **Tool-Free Patient Adjustments:** Use spring-loaded detent pins, split-clamp cam levers, cam-ratchet ladder straps, and twin-tab quick-release buckles instead of hex screws on every daily fitting axis.
- **Snap/Lip Enclosure Reduction:** Use interlocking tongue-and-groove lips + perimeter `EPDM` O-ring to reduce cover screws to `4–6× M3` into brass heat-set inserts.
- **Minimum Thread Engagement:** Maintain `≥ 1.8D–2.0D` in `Al 7075-T6`, and specify stainless `Heli-Coil` / `Keensert` inserts on any aluminum flange expected to see `> 5` service disassembly cycles.

---

## 2. Brass Heat-Set Insert Installation (PC/ABS & PA12-CF30)

- **Recommended soldering tip temperature:**
  - `UL 94 V-0 PC/ABS`: `220–240 °C`
  - `PA12-GF30` / `PA12-CF30`: `260–280 °C`
- Press vertically with a dedicated flat heat-set press (`0.5–1.0 mm/s` descent); stop flush to `-0.1 mm` below boss face.
- Allow **60 s cool-down** undisturbed before threading any `M3` fastener. Check pull-out visually for absence of cracked boss walls.

---

## 3. Galvanic Isolation (`CFRP` ↔ `Al 7075-T6` / Steel)

- Raw carbon fiber (`CFRP T700`) coupled to aluminum (`Al 7075`) creates a `~0.6–1.0 V` SCE galvanic potential accelerating pitting corrosion in sweat/saline environments.
- **Mandatory Sequence (`galvanic_before_cfrp_bolt`):**
  1. Degrease mating `CFRP` bore/OD and aluminum clamp surface with `99% IPA`.
  2. Install **`G10/GFRP` 0.5 mm woven glass-epoxy isolation sleeve** (or glass-veil wet-film shim) onto every `CFRP` interface **before** sliding into split clamp collar or inserting structural bolts.
  3. Confirm zero bare carbon-to-aluminum electrical continuity (`> 1 MΩ` DMM check where applicable).

---

## 4. Precision Bearing Press-Fit & Gear Train Assembly

- **`6802ZZ` Deep-Groove Rotor Bearing (`15×24×5 mm`, ABEC-5):** Press strictly on the **inner race** when seating onto the `Ø15 k6` steel shaft and on the **outer race** when seating into the `Ø24 H7` housing bore. Never transmit press force through the rolling balls.
- **`RU42` / `RU66` Crossed-Roller Output Bearing (P5):** Clean datum shoulders with `IPA` lint-free wipe; verify runout `< 0.005 mm` with dial test indicator (DTI) after star-pattern `M4` retainer tightening.
- **Planetary Gearset (`Z=42 / Z=18 / Z=12`, DIN 6):** Coat teeth sparingly with **`MoS2` synthetic grease** (`~0.3–0.5 g` per mesh). Verify smooth zero-binding rotation by hand over 3 full output revolutions before closing the cap.

---

## 5. IP54 Sealing & Elastomer O-Ring Lubrication

- Material: `EPDM 70 Shore A` (`Ø1.5 mm` cord) or `NBR` lip seals for rotating output shafts.
- Apply a **whisper-thin film of `Dow Corning 111` (Molykote 111) silicone compound** to O-rings (sheen only, no globs).
- Seat without twisting; verify uniform `20%` squeeze inside groove before lowering clamshell lid (`ISO 3601-1`).

---

## 6. Electrical, `ANSI/ESD S20.20`, Magnet Pinch & Battery-Last Safety

- **ESD Control (`esd_on_pcba`):** Grounded ESD mat (`1 MΩ` to earth), wrist strap tested `0.75–35 MΩ` daily, ionized bench blower for dry air (`RH < 35%`), handle PCBAs strictly by edges.
- **`N52SH` Neodymium Magnet Pinch Hazard:** Arc magnets generate high snap forces. Wear Kevlar/cut-resistant nitrile gloves and eye protection; assemble magnets one-at-a-time using non-magnetic brass/POM spacer jigs with Loctite 648/480 retaining bond. Keep ferromagnetic tools and pacemakers clear (`> 30 cm`).
- **Battery-Last Invariant (`battery_last`):** **Never** connect or dock the `6S` / `48V` Li-ion pack until:
  1. All PCBAs, encoder harnesses, and motor phase leads are bolted and strain-relieved.
  2. DMM continuity check confirms **zero short** between `VBAT+`/`GND` and `Phase U/V/W` to chassis (`> 10 kΩ` / expected coil resistance `R_ph ± 5%`).
  3. E-Stop / release latch mechanical action is verified.

---

## 7. Pre-Power-On & EOL (End-of-Line) QC Sign-Off Gates

| Gate ID | Test / Inspection | Pass Criterion | Record |
| :--- | :--- | :--- | :--- |
| `QC-01` | Visual & Witness Marks | All fasteners torqued + paint stripe intact; zero pinched wires | Pass / Fail |
| `QC-02` | Dimensional / Range of Motion (ROM) | Hard-stop pins engage symmetrically; no binding through full ROM | Pass / Fail |
| `QC-03` | Static Continuity & Insulation | Zero `VBAT↔GND` short; `G10` isolation verified; phase `R_ph ±5%` | `____ Ω` |
| `QC-04` | Firmware Flash & `BLE 6.0` / `CAN` Boot | Boot OK, 9-axis `ICM-42688-P + BMM350` self-test PASS, RSSI `> -65 dBm` | Pass / Fail |
| `QC-05` | Encoder Zeroing & FOC Open/Closed Loop | `AS5047P` concentricity error `< 0.10°`; zero cogging anomalies | `____ deg` |
| `QC-06` | Holding Brake / E-Stop Cutout | Failsafe brake locks within `< 50 ms` on E-stop; safe limp recovery | `____ ms` |
| `QC-07` | 30-min Thermal Soak & Current Draw | Idle `< spec`; continuous load housing temp `< 45 °C` patient-facing | `____ °C` |
| `QC-08` | Final Mass & Hygiene Wipe | `GaitLite-W1 <= 2.0 kg` (`12-DOF <= 27 kg`); `ISO 10993` liners fitted | `____ g` |
