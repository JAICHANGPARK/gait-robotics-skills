---
name: gait-robot-electrical-system-harness
description: >-
  Guides system-level electrical engineering and wiring harness design (전장부 설계)
  for lower-limb gait rehabilitation and wearable assistive robots. Covers SxP
  Li-ion/LiFePO4 battery pack and Smart BMS/main-fuse/pre-charge sizing (IEC 62133-2),
  single-line power/signal distribution architecture, AWG copper wire gauge selection
  with bundled thermal derating and round-trip voltage-drop limits (<= 3%), high-flex
  silicone routing across moving hip/knee/ankle joints (minimum bend radius >= 8x OD),
  keyed non-interchangeable connectors and standardized pinout tables, dual-channel NC
  E-Stop/STO safety chains and AC charger motion interlocks, 3-zone EMI cable
  segregation and 360-degree shielding, IP42-IP54 electronics bay integration, and
  export of wire cut-lists, pinouts, Mermaid single-line diagrams, and JSON specs.
  Use when designing robot wiring harnesses, battery packs, power distribution,
  connectors, E-Stop/safety chains, or electronics enclosures.
  KO: 전장부, 배선 하네스, 케이블, 그로밋, 배터리 팩, BMS, E-Stop, 통신 버스, 신호무결성, CAN-FD, EtherCAT, RS-485, 차동 임피던스, 종단저항.
---

# Gait Robot Electrical System & Harness Engineering (전장부 설계)

System-level electrical integration runbook bridging [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md), and [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md) — covering **battery packs, power distribution, wire harnesses, keyed connectors, E-Stop/STO safety chains, EMI segregation, and serviceable electronics bays**.

## 1. Electrical System Architecture Matrix by Robot Class

| Robot Profile | Battery Pack & Chemistry | System Bus & Protection | Harness & Joint Routing | Enclosure & Safety Chain |
| :--- | :--- | :--- | :--- | :--- |
| **`lightweight_hip_qdd`** (`< 3 kg`, ISO 13482) | `6S1P` `21700` Li-ion (`21.6 V`, `4.5 Ah`, compact waist pack) | Main fuse, Smart BMS, pre-charge e-fuse, `24 V` local bus | Short internal waist harness (minimal distal mass) | `IP42` low-profile waist bay, power button + HW STO |
| **`stroke_afo_ankle`** (Unilateral AFO) | `7S1P` `21700` Li-ion (`25.2 V`, `4.5 Ah`, waist/calf pack) | Main fuse, BMS, compact STO + `2×MOPP` Type-BF sEMG drop | High-flex silicone power + shielded sEMG/FSR calf drop | `IP44` sealed calf/waist pods, charger motion interlock |
| **`clinical_6dof_incomplete`** (6-DOF Rehab) | `13S2P` `21700` Li-ion (`46.8 V`, `9.0 Ah`, pelvic bay) | Main fuse, contactor/pre-charge, brake chopper, dual-bus trunk | 6-joint trunk harness (`hip/knee/ankle`), hinge loops `≥ 8× OD` | `IP54` pelvic backpack, dual-channel NC E-Stop + therapist pendant |
| **`complete_sci_12dof`** (12-DOF Complete SCI) | `15S2P` `32700` LiFePO4 (`48.0 V`, `12.0 Ah`, rear pelvic bay) | Main fuse, Smart BMS, pre-charge, `24 V` holding-brake rail | 12-joint EtherCAT/48 V daisy-chain + holding-brake harness | `IP54` rugged pelvic bay, dual-channel NC E-Stop + dead-man + charger interlock |
| **`heavy_48v_150kg_titanstride`** (Heavy `150 kg`, `280/280/170 Nm`) | `15S4P` `32700` LiFePO4 (`48.0 V`, `24.0 Ah`, **`11.1 L / ~11.2 kg`**, `160×240×290 mm`) | `80 A` MIDI bolt-down fuse, `XT90S` / `M6` lugs, `200 W` finned regen dump | `8 AWG` trunk, `10 AWG` leg trunks, `M5` lugs, `28:1`/`24:1` Wolfrom QDDs | `≥ 50 mm` deep `IP54` electronics/PDB bay + dual-NC E-Stop + dead-man |

> **Heavy-Class 48 V Battery Volumetric & Cell-Packing Rule:** Never pack `> 140 Wh/L` into a cylindrical LiFePO4 battery bay (`15S4P 32700` = `60 × Ø32.5×70.5 mm` cells → **`11.1 L` minimum, `160×240×290 mm`, `~11.2 kg`**), and always allocate **`≥ 50 mm` electronics/PDB bay depth** for `XT90S`, `80 A` MIDI fuse, and wire bend clearance. Enforced automatically by `size_battery_pack()` (`volumetric_density_realistic_ok`).

## 2. Five-Step Electrical System (전장부) Design Workflow

1. **Architect Single-Line Power Distribution & `S×P` Battery Pack**
   - Select cell chemistry (`Li-ion 21700` energy density vs `LiFePO4` cycle life/thermal stability), verify continuous/peak C-rates, runtime (`85%` usable DoD), main fuse (`1.25–1.5× I_cont`, `<` wire ampacity), pre-charge, and DC-DC rails (`48 V → 24 V brake → 12 V SBC → 5 V/3.3 V logic → 2×MOPP AFE`). Read [01-battery-power-distribution-and-safety-chain.md](./references/01-battery-power-distribution-and-safety-chain.md).

2. **Size Every Wire Harness Segment & Joint Hinge Routing**
   - Pick AWG gauge from derated chassis ampacity and round-trip hot voltage drop (`ΔV / V_bus ≤ 2.5–3%`). Enforce ultra-fine-strand high-flex silicone wire across moving hip/knee/ankle axes with **minimum bend radius `≥ 8× OD`**, bilateral strain relief, and abrasion sleeving. Read [02-wire-harness-awg-voltage-drop-and-joint-routing.md](./references/02-wire-harness-awg-voltage-drop-and-joint-routing.md).

3. **Standardize Keyed Connectors, Pinouts & Safety Chain**
   - Assign mechanically keyed, non-interchangeable connectors (`XT30/XT60/XT90`, Molex Mega-Fit/Micro-Fit, JST-GH, circular M8/M12) so power, bus, encoder, brake, and sEMG cables can never be cross-mated. Wire dual-channel NC E-Stop, therapist pendant, and AC charger interlock directly into the hardware STO loop.

4. **Apply 3-Zone EMI Cable Segregation & IP42–IP54 Enclosure Integration**
   - Physically separate Zone 1 (motor PWM/DC bus), Zone 2 (CAN-FD/EtherCAT/SPI), and Zone 3 (sEMG/FSR/load-cell analog); use `360°` shield terminations, common-mode ferrites, conformal coating, sweat/splash sealing (`IEC 60529 IP42–IP54`), and `T_skin ≤ 41°C` thermal barriers. Read [03-connectors-pinouts-emi-shielding-and-enclosure.md](./references/03-connectors-pinouts-emi-shielding-and-enclosure.md).

5. **Export Manufacturing & Review Artifacts**
   - Run `scripts/electrical_system_harness_designer.py --profile <name> --out-dir <dir>` to generate `electrical_system_spec.json`, `wire_harness_cutlist.csv`, `connector_pinout_table.csv`, and `electrical_block_diagram.mmd`.

## 3. Reference Index (Progressive Disclosure)

- [references/01-battery-power-distribution-and-safety-chain.md](./references/01-battery-power-distribution-and-safety-chain.md) — `Li-ion` vs `LiFePO4` `S×P` sizing, `IEC 62133-2`, main fuse/pre-charge, DC-DC rails, dual-channel NC E-Stop/STO & AC charger interlock.
- [references/02-wire-harness-awg-voltage-drop-and-joint-routing.md](./references/02-wire-harness-awg-voltage-drop-and-joint-routing.md) — AWG copper resistance & ampacity table, hot round-trip voltage drop formula, high-flex silicone joint routing (`≥ 8× OD`), and distal mass budget.
- [references/03-connectors-pinouts-emi-shielding-and-enclosure.md](./references/03-connectors-pinouts-emi-shielding-and-enclosure.md) — Keyed connector matrix, 6 standardized pinouts, 3-zone EMI cable segregation, `360°` shields, and `IP42–IP54` electronics bay design.
- [references/04-cable-specs-fire-prevention-and-fusing.md](./references/04-cable-specs-fire-prevention-and-fusing.md) — **`UL 3135` / `UL 1332` / `XLPE` / `PUR chainflex`** cable matrix (banning `80°C PVC`), **`I²t` short-circuit fusing**, **branch-wire fire traps**, **DC-Link pre-charge inrush**, connector crimp melting & regen OVP.

## 4. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/electrical_system_harness_designer.py](./scripts/electrical_system_harness_designer.py) | `S×P` battery/fuse sizer, AWG voltage-drop/ampacity/mass/bend-radius harness calculator, safety-chain & Mermaid diagram generator, CSV/JSON exporter | `uv run python scripts/electrical_system_harness_designer.py --demo` |
| [scripts/electrical_system_harness_designer.py](./scripts/electrical_system_harness_designer.py) | Export full electrical-system manufacturing package (`spec.json`, `wire_harness_cutlist.csv`, `connector_pinout_table.csv`, `electrical_block_diagram.mmd`) | `uv run python scripts/electrical_system_harness_designer.py --profile complete_sci_12dof --out-dir ./elec_out` |
| [scripts/test_electrical_harness.py](./scripts/test_electrical_harness.py) | Unit tests for all 4 profiles, AWG monotonicity, runtime auto-scaling, holding-brake scaling, and exported JSON/CSV/Mermaid validity | `uv run python -m unittest discover -s scripts -p "test_*.py" -v` |
| [scripts/fullstack_robot_co_designer.py](./scripts/fullstack_robot_co_designer.py) | One-command **`45–130 kg`** multi-domain co-designer (gait torque → motor/gear/brake → PCB/thermal → SELV `< 60 V` battery/fuse/AWG/connector) + `--compare-classes` | `uv run python scripts/fullstack_robot_co_designer.py --demo` |
| [scripts/test_fullstack_co_designer.py](./scripts/test_fullstack_co_designer.py) | Unit tests for `70–120 kg` heavy-duty SELV checks, monotonic scaling, 4-class comparison & C++20/C99 LUT export | `uv run python -m unittest -v scripts/test_fullstack_co_designer.py` |
| [scripts/cable_fire_and_protection_validator.py](./scripts/cable_fire_and_protection_validator.py) | Validates cable specs (no PVC on flex/high-A), **adiabatic `I²t` & branch-fuse coordination**, **pre-charge inrush**, and **connector crimp heating** | `uv run python scripts/cable_fire_and_protection_validator.py --harness-json ./elec_out/electrical_system_spec.json` |
| [scripts/test_cable_fire_protection.py](./scripts/test_cable_fire_protection.py) | Unit tests for AWG 10 trunk, `AWG 18` behind `50 A` fire trap, PVC ban, pre-charge `20 Ω`, bad crimp `32 W`, and JSON audit | `uv run python -m unittest -v scripts/test_cable_fire_protection.py` |
| [scripts/battery_pack_and_charger_designer.py](./scripts/battery_pack_and_charger_designer.py) | Datasheet-verified `S×P` battery sizing, `BQ25756` FB/JEITA/bootstrap, `BQ34Z100-R2` divider & `20 Ω` pre-charge inrush calculator | `uv run python scripts/battery_pack_and_charger_designer.py --preset gaitlite` |
| [scripts/cable_harness_nailboard_generator.py](./scripts/cable_harness_nailboard_generator.py) | **ISO 128 Flat Nailboard / Formboard `.svg` & QA manifest generator** (from any `wire_harness_cutlist.csv` or preset `gaitlite\|exo12dof`; pinout boxes, `R_bend ≥ 8×OD`, `360°` shields, EMI zones A/B/C) | `uv run python scripts/cable_harness_nailboard_generator.py --preset exo12dof --out-svg ./harness_nailboard.svg` |
| [scripts/test_cable_harness_nailboard_generator.py](./scripts/test_cable_harness_nailboard_generator.py) | Unit tests for both Nailboard presets, CSV ingestion, shield/EMI tags & JSON manifest validation | `uv run python -m unittest -v scripts/test_cable_harness_nailboard_generator.py` |
| [scripts/system_power_tree_diagram.py](./scripts/system_power_tree_diagram.py) | **System-Wide Voltage & Power Tree Flow Diagram `.svg` + `power_tree_budget.json` generator** (Energy sources/chargers → BMS/Fuse/Pre-charge/Regen/Dual-NC STO split `_UNSW` vs `_MOTOR_SW` → Buck/Isolated DC-DC/ULN LDO rails → loads, `t0..E-STOP` sequencing timeline & rail budget table) | `uv run python scripts/system_power_tree_diagram.py --preset all --out-dir ./power_tree` |
| [scripts/occt_robot_power_cable_overlay.py](./scripts/occt_robot_power_cable_overlay.py) | **Real OpenCASCADE 3D B-Rep Robot Overlay Voltage, Current & Cable Routing Blueprint (`EXO-PWR-ROUTE-002` / `GW1-PWR-ROUTE-002`)** — imports actual `.step` robot assemblies, projects monochrome Front + 3/4 Isometric HLR views, overlays physical PCB/battery/`USB-C`/`microSD`/`eMMC`/`QSPI NAND` bays, color-coded harness paths with voltage/current flow arrows, 3-Zone EMI notes, `140 mm` slack loops & SSOT `wire_harness_cutlist.csv` table | `uv run --with build123d --with shapely --with matplotlib --with pillow python scripts/occt_robot_power_cable_overlay.py --preset all` |
| [scripts/test_system_power_tree_diagram.py](./scripts/test_system_power_tree_diagram.py) | Unit tests verifying XML validity, all regulated rails (`48V→1.8V` & `21.6V→1.8V`), `2×MOPP`, `STO`, runtime & brownout checks | `uv run python -m unittest -v scripts/test_system_power_tree_diagram.py` |

## 5. Hard Electrical-System Safety & Integration Checklist

- [ ] **COTS vs DIY Battery Spec, Pricing & Dual-Path Assembly Guide (Real B-Rep JIS A1 Only):** Document exact cell datasheet specs (`32700 6 Ah` / `EVE 33140 15 Ah` / `A123` / `P45B`), real USD/KRW unit prices, itemized DIY build steps (`OCV/IR` matching, **`Cu-Ni` sandwich busbar** for `≥ 50 A`, sequential `B0..B15` tap check, `80 A MIDI` at `B15+`), AND COTS drop-in guide (**dual-BMS bypass**, spacer shims, and **`15S (56.4 V)` vs `16S (59.5 V)` regen chopper calibration**). **Anti-Cartoon Rule:** Always model real 3D B-Rep cell stacks/holders/busbars/enclosures in Build123d (`.step`) and project monochrome **JIS B 0001 / ISO 128** HLR drawings via `JisSheet` — never emit pastel Matplotlib block diagrams.
- [ ] **Battery Pack & Main Fuse (`IEC 62133-2`):** Certified cell/pack BMS with cell-level OV/UV/OC/OT cutoff and main fuse sized below trunk wire ampacity.
- [ ] **AC Charger Motion Interlock:** Hardware interlock disables actuator power whenever plugged into AC mains (unless formally certified `2×MOPP` on-body operation).
- [ ] **Dual-Channel NC E-Stop → Hardware STO:** Both patient/frame E-Stop and therapist pendant open the STO loop independently of software/ROS 2.
- [ ] **Round-Trip Voltage Drop:** Every power and brake harness run stays `≤ 2.5–3.0%` hot round-trip voltage drop at continuous load.
- [ ] **Keyed Non-Interchangeable Connectors:** Power, CAN-FD/EtherCAT, encoder, brake, and sEMG connectors use distinct mechanical keying/families.
- [ ] **Moving-Joint Strain Relief:** High-flex silicone conductors with `≥ 8× OD` bend radius, bilateral strain-relief clamps, and zero pinch points across full ROM.
- [ ] **3-Zone EMI & `IP42–IP54` Protection:** PWM/power, digital bus, and microvolt analog cables physically separated; sweat/dust sealing and `T_skin ≤ 41°C` barrier verified.
- [ ] **System-Wide Voltage & Power Tree Flow Verified:** Emit complete block power tree (`system_power_tree_diagram.py`) **AND** real 3D B-Rep robot-overlay voltage/current/cable-routing blueprint (`occt_robot_power_cable_overlay.py`) showing actual chassis PCB bays, cable raceways, `USB-C`/charge ports, and storage slots.
- [ ] **Chassis `48 V PDB` Split & Protected `58.4 V` Charge-Dock Pass-Through:** Split `XT90 60 A` high-current leg trunks from the `XT60 15 A` `PelvicHub-8L` logic/brake branch inside the chassis PDB; terminate every external charge dock through protection (`J_CHG_DOCK → F_CHG 15 A + SMDJ60A → J_CHG_OUT` + ADC divider — zero dangling charge rails).
- [ ] **Ankle Local `48 V → 5.48 V` Buck (`FootGRF-4L`) & Inter-Board Parity:** Never feed `5 V` down a `1.85 m` leg harness (`IR` brownout); supply `48 V` directly to `FootGRF-4L` with a local `LM5164` buck + `3.3 V` LDO, and verify all pinouts match via `audit_exo_interboard_power_parity()` in `pcb_passive_protection_auditor.py`.
- [ ] **Tiered Physical HMI Harness (`1순위 F_PANEL 본체/백팩 버튼 → 2순위 5 V CrutchUI/리모콘`):** Wire a PC-motherboard `F_PANEL`-style `J_HMI_PANEL` breakout (ESD + pull-ups + series R + debounce RC) to backpack/chassis buttons as Tier-1 default primary control; keep `J_CRUTCH` (`5 V` + RS-485) optional and backward-compatible with plain unpowered crutches.
- [ ] **Complete Motor-Driver Harnessing & `47/47` Outward Connectors:** Terminate 3-phase motor stator (`J_PHASE_UVW`, `Phoenix MKDS-1,5-3-5.08`), `48 V` fail-safe holding brake (`J_BRAKE`, `JST_XH_S2B-XH-A`), and external output shaft encoder (`J_ENC_EXT`, `JST_GH_SM06B`) on outward-facing connectors (`dot >= 0.5`) with matching cut-lists in [docs/26](../../docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md).
- [ ] **Full-Load `135.30 kg` Quadratic Bus-Sag & Regen OVP Audit:** Verify peak gait bus voltage stays `V_bus_min ≥ 42 V` (`44.50–48.01 V` on `15S4P LiFePO4` with `clinical_24_1` drive vs `37.5 V` brownout on undersized `9.75:1` baseline) and regen/Faraday-snubber peak remains `< 65 V < 85 V`. See [docs/15](../../docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md).
- [ ] **Real 3D PCB Bay-Depth & Co-Planar Dual-Board Packing:** Verify internal bay depth after subtracting wall thickness and standoff height (`50 mm` outer → `42 mm` inner → `32 mm` clearance above `10 mm` standoffs). Do NOT stack dual boards front-to-back when combined real heights exceed clearance (`Hub 17.3 + BMS 20.5 = 37.8 mm > 32 mm`); arrange co-planarly along `Z`/`Y`, leave **`>= 3.5 mm` edge margin** for overhanging `JST-XH`/`XT90PW-M` headers (`+3.0 mm` measured on `BMS 4L`), and validate against real KiCad `.step` exports with `step_hardware_fit_validator.py`.
- [ ] **Regulatory & Prototyping Disclaimer:** Generated specs, cut-lists, pinouts, and diagrams are for **education, research, simulation, and prototyping**—not certified medical hardware—and require accredited **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2** (or **ISO 13482**) testing before human trials.

---

## Merged Modules & Scripts (`v1.51.0` Consolidation)


### Consolidated from `gait-robot-comm-bus-signal-integrity`

| Script / Test | Command |
| :--- | :--- |
| [scripts/comm_bus_si_analyzer.py](./scripts/comm_bus_si_analyzer.py) | `uv run python scripts/comm_bus_si_analyzer.py` |
| [scripts/test_comm_bus_si_analyzer.py](./scripts/test_comm_bus_si_analyzer.py) | `uv run python -m unittest -v scripts/test_comm_bus_si_analyzer.py` |

References: [merged-gait-robot-comm-bus-signal-integrity-playbook.md](./references/merged-gait-robot-comm-bus-signal-integrity-playbook.md) · [01-comm-bus-physics-and-oscilloscope-si.md](./references/01-comm-bus-physics-and-oscilloscope-si.md)
