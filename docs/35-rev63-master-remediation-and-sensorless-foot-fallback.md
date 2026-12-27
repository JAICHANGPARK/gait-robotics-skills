# Rev 6.3 Master Remediation & Zero-Foot-Sensor Fallback Architecture (`docs/35`)

This document records the consolidated **Rev 6.3** cross-domain engineering remediation across PCB/schematics, B-Rep mechanical CAD, 3D-printable manufacturing packs, safety firmware, and real `MuJoCo 3.17.0` × 80-muscle `MyoLegs` physics verification — resolving all **8 Group-A design gaps** plus **Item 9 (real-world foot-sensor chatter, stuck values, load-cell overload protection, and zero-foot-sensor upper-leg fallback)**.

> **Clinical & Legal Boundary:** All digital checks (`verify_all_skills_reliability.py`, KiCad DRC/ERC, B-Rep geometry checks, C99 parity, and MuJoCo simulations) demonstrate **internal design consistency and simulation credibility only**. They do **not** replace physical 3D FEA, fatigue/thermal/EMC chamber testing, `ISO 10993` biocompatibility, `ISO 14971` risk sign-off, `IEC 60601-1 / 80601-2-78` accredited lab certification, or formal Freedom-to-Operate (FTO) clearance from a registered patent attorney prior to commercial production.

---

## 1. Summary of All 9 Remediated Items (Rev 6.3)

| ID | Priority | Gap Identified | Rev 6.3 Remediation (Verified) |
| :--- | :--- | :--- | :--- |
| **P0-1** | Critical | Schematic modular zoning (`1/7`) & `PCB↔SCH` parity (`6/7`) | Updated `classify_block()` in [`kicad10_schematic_generator.py`](../skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py); moved `C_USB_IN`/`Q_VBUS_SW` → `POWER_PROT`, `L_3V3`/`R_3V3_EN`/`R_3V3_FB`/`R_PGOOD`/`R_FSW`/`R_LD` → `REG_CHARGER`, `D_STO_AND`/`D_STO_OR` → `HMI_UI`, `J_HEEL_CUP`/`J_CUFF_FIT` passives/TVS → `SENSORS`. Regenerated all 7 `.kicad_sch` files → **`7/7` zoning clean, `7/7` `PCB↔SCH` parity, `0` ERC errors**. |
| **P0-2** | Critical | Gearbox ratio & flange bolt mismatch (`9.75:1 / M5` vs `200 Nm` clinical spec) | Replaced `ASM-200A` planetary stage with exact **`23.00:1` Wolfrom compound planetary** (`m=0.85`, `Z_s1=36`, `Z_p1=18`, `Z_r1=72`, `Z_p2=15`, `Z_r2=69`, `R_P=22.95 mm`) and upgraded output flange to **`6× M6 Gr 12.9` (`PCD 52 mm`)** + `2× Ø4` dowels. Synced master eBOM in [`mechanical_assembly_bom_cad.py`](../skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py). |
| **P0-3** | Critical | Missing power-off manual emergency brake release | Added red-anodized tool-free manual brake-release cam lever **`QDD_225B_Manual_Brake_Release_Cam`** (`< 3 s` release target) to [`asm200_qdd_joint_actuator.py`](../samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm200_qdd_joint_actuator.py) and master eBOM. |
| **P0-4** | Critical | Cooling louvers lacked IP54 splash protection | Added internal splash-labyrinth baffles + hydrophobic `ePTFE` vent membranes **`PEL_127_IP54_Baffle_ePTFE_Vent_{L,R}`** behind `ASM-100` dual cooling louvers. |
| **P1-5** | High | Firmware-referenced heel-cup & cuff-fit sensors lacked physical PCB ports & CAD pockets | Added **`J_HEEL_CUP`** (`FootGRF-4L`, `STM32G431KBU6` Pin 18 `PB0/ADC1_IN15`) + **`J_CUFF_FIT`** (`PelvicHub-8L`, `STM32H743VIT6` Pin 92 `PB6`, sharing `I2C_MAG_SCL/SDA`, placed at `(68.2, 4.2, rot=180°)` outside the `2×MOPP` keepout slot `x=98.0..101.5`) with ESD/pull-up/RC filters. Added CAD pockets **`THG_313_Cuff_FSR_Buckle_Sensor`**, **`SHK_411_Cuff_FSR_Buckle_Sensor`**, and **`FT_512_HeelCup_Seated_FSR`**. |
| **P1-6** | High | Cuff static vs cyclic pressure thresholds inconsistent | Reconciled [`cuff_fit_safety_interlock.h`](../samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h) & simulator scripts: **`2.5–4.2 kPa` static** (`≤ 4.27 kPa / 32 mmHg` capillary limit), **`≤ 25.0 kPa` cyclic walking peak**, and **`1800 s` `CUFF_WARN_PRESSURE_RELIEF`** standing relief alert (never boosts torque on slip; caps `torque_scale ≤ 1.0`). |
| **P1-7** | High | Stale downstream renders & 3D-print pack | Re-rendered `demo_myosuite_80m_tight_vs_loose_cuff.gif` + dashboard (`Tight Ratchet` terminology) and regenerated `EXO` 3DP pack (**`134` unique printable parts, `139` watertight STLs `≤ 250 mm`, `24` `.3MF` plates, `245` COTS excluded**). |
| **P1-8** | High | Battery bay lacked lumbar thermal barrier & directed vent | Added ceramic-mica thermal barrier **`PEL_128_Battery_Lumbar_Thermal_Barrier`** and rear-bottom directed pressure-relief vent cap **`PEL_129_Battery_Rear_Relief_Vent`** to [`asm100_pelvis_chassis_shell.py`](../samples/exo-12dof-sci-rehab/hardware/brep_assemblies/asm100_pelvis_chassis_shell.py). |
| **Item 9** | Critical | Real-world foot-sensor failure (chatter, stuck reading, overload, cable snap) | Added frayed-wire chatter detector, stuck-value detector, **`SENSORLESS_UPPER_LEG_FALLBACK`** (`Hip/Knee torque + FK delta-Z + Shank IMU`) in [`ankle_foot_contact_fusion.py`](../skills/gait-robotics-algorithms/scripts/ankle_foot_contact_fusion.py) & [`paralytic_shoe_foot_contact.h`](../samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h), plus 4× `Ti-6Al-4V` overload stopper rings **`FT_504B_Overload_Stop_{HEEL,MET1,MET5,TOE}`** (`0.25 mm` gap) in `ASM-500`, verified in a real `MuJoCo 3.17.0` cable-snap survival simulation. |

> **Design Note (`JointRing-6L` → `PelvicHub-8L`):** Placing an extra 5-pin JST-GH cuff-fit connector on the compact `94/26 mm` annular `JointRing-6L` caused courtyard crowding; `J_CUFF_FIT` was pivoted cleanly to `PelvicHub-8L` (`136×96 mm`), where `cuff_fit_safety_interlock.h` executes, and placed on the top-edge digital pocket (`(68.2, 4.2), rot=180°`) 30 mm clear of the `2×MOPP` isolation slot.

---

## 2. Real MuJoCo `3.17.0` × 80-Muscle `MyoLegs` Foot-Sensor Failure Survival (`Item 9`)

Simulated on real `MuJoCo 3.17.0` physics with the 80-muscle `MyoLegs` model (`total_model_mass_kg = 93.36 kg`, `mean_pelvis_z_m = 0.926 m` assisted) and compiled zero-heap C99 header [`paralytic_shoe_foot_contact.h`](../samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h), injecting frayed-wire chatter (`t = 4.0–4.5 s`) followed by a hard `0 N` cable snap (`t ≥ 4.5 s`, `2,499` post-fault ticks):

<p align="center">
  <img src="../assets/myosuite_80m_foot_sensor_failure_fallback_dashboard.png" alt="MyoLegs 80-Muscle Foot-Sensor Chatter and Cable-Snap Survival Dashboard" width="840" /><br/>
  <img src="../assets/demo_myosuite_80m_foot_sensor_failure_fallback.gif" alt="MyoLegs 80-Muscle Foot-Sensor Failure Fallback: BARE_SCI vs Legacy vs Upper-Leg Sensorless Fallback GIF" width="840" />
</p>

| Condition | Mean Pelvis Z | Post-Fault Accuracy | Chatter Detected | Detect Latency | Speed Scale | Faulted Sensors Logged |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`BARE_SCI` (No Robot)** | `0.592 m` | — | — | — | — | — |
| **`LEGACY_NO_FALLBACK`** | — | `80.11%` | `False` | — | `1.00×` | — |
| **`UPPER_LEG_SENSORLESS_FALLBACK`** | `0.926 m` | **`96.00%` (`+15.89%p`)** | **`True`** | **`8.0 ms`** | **`0.75×`** | `fsr`, `imu_enc`, `motor` |

Report JSON: [`myosuite_80m_foot_sensor_failure_fallback_report.json`](../samples/exo-12dof-sci-rehab/sim/myosuite_80m_foot_sensor_failure_fallback_report.json).

---

## 3. Verified 7-Board KiCad 10 Production Suite (`1,034` Synced Components)

All 7 production PCBs pass official `kicad-cli pcb drc` (`err=0, unc=0`), official `kicad-cli sch erc --severity-error` (`0` errors), `PCB↔SCH` 1:1 reference parity (`7/7`), and modular functional zoning (`7/7`).

| Board | Components | Wired Local Nets | Sheet | DRC Errors | Unconnected | ERC Errors |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `gait_exo_pelvic_hub_8l` | `239` | `83` | `A0` | `0` (`warn=70`) | `0` | `0` |
| `gait_exo_joint_ring_6l` | `145` | `56` | `A1` | `0` (`warn=29`) | `0` | `0` |
| `gait_exo_foot_grf_4l` | `105` | `45` | `A1` | `0` (`warn=29`) | `0` | `0` |
| `gait_exo_bms_charger_4l` | `155` | `76` | `A1` | `0` (`warn=42`) | `0` | `0` |
| `gait_exo_crutch_ui_2l` | `59` | `11` | `A1` | `0` (`warn=20`) | `0` | `0` |
| `gaitlite_4l_mainboard` | `275` | `125` | `A0` | `0` (`warn=71`) | `0` | `0` |
| `gaitlite_bms_6s_4l` | `56` | `32` | `A1` | `0` (`warn=77`) | `0` | `0` |
| **Total** | **`1,034`** | **`428`** | — | **`0`** | **`0`** | **`0`** |

---

## 4. Verification Summary (`verify_all_skills_reliability.py` & Clean-Room Audit)

- **Repo-Wide 28-Skill Certification (`verify_all_skills_reliability.py`):** **`"passed": true`**, `237` Python files compiled, `errors: []`.
  - `pcb_boards_passed`: **`7/7`**, `exo_interboard_parity_ok`: **`true`**, `pcb_sch_parity`: **`7/7`**, `schematic_zoning_clean`: **`7/7`**, `dossier_brep_svgs`: **`11/11`**.
  - Flagship `complete_sci_12dof`: `21/21` stages, `10/10` gates, `16/16` V&V 40 corners, `96` artifacts.
  - Flagship `lightweight_daily_hip`: `23/23` stages, `10/10` gates, `16/16` V&V 40 corners, `98` artifacts.
- **Clean-Room IP Audit (`ip_cleanroom_auditor.py --scan-repo`):** **`0 violations [PASS]`** (generic open hardware terminology: *cam-ratchet ladder strap*, *twin-tab quick-release buckle*, *hook-and-loop strap*).
- **3D-Printable Manufacturing Pack (`EXO`):** `134` unique printable parts, `139` watertight STLs (`≤ 250 mm`), `24` `.3MF` build plates, `245` COTS instances excluded.
- **Unit Test Suites:** `algorithms` (`113`), `interactive-simulator` (`82`), `design-blender` (`49`), `pcb-hardware-design` (`81`), `assembly-guide` (`20`, 2 skipped), `technical-drawings` (`16`), `3d-engineering-builds` (`22`), `master-orchestrator` (`19`) — **all OK (`402` tests executed, `2` skipped)**.

---

## 5. Remaining Physical & Regulatory Gates

Before human clinical trials or commercial manufacture, the following physical gates remain mandatory outside software simulation:
1. Full 3D linear/nonlinear FEA on the `23.00:1` Wolfrom carrier, `6× M6 Gr 12.9` flange, and `FT-504B` overload stops under peak shock loads.
2. Physical dynamometer HIL testing, fatigue cycling, `IP54` ingress chamber test, thermal runaway vent validation (`PEL-128`/`PEL-129`), and `< 3 s` manual brake release verification (`QDD-225B`).
3. Accredited `IEC 60601-1`, `IEC 60601-1-2` (EMC), `IEC 80601-2-78` (rehabilitation robot safety), `ISO 10993` (skin-contact biocompatibility), and `ISO 14971` clinical risk file sign-off.
4. Formal Freedom-to-Operate (FTO) opinion by a registered patent attorney.
