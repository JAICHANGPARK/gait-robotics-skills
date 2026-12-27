# Clinical 12-DOF Exoskeleton Factory Assembly (DFA) Sequence

1. **Station 1 — `ASM-200A/B` QDD Actuator Sub-Assembly (×12)**
   - Press `6806-2RS` bearings + `DIN 471` snap rings into rotor bell; seat 18-slot Cu stator + Halbach rotor.
   - Install planetary `Z=12/18/48` gear set with needle cages + bronze thrust washers; pack PTFE-grease.
   - Mount `RB9016` crossed roller bearing + retainer (`8× M4×12`, `4.90 Nm`, Loctite 243) + `Ti-6Al-4V` ROM hard-stops.
   - Mate `JointRing-6L` PCB on `M2.5` standoffs + thermal pad; flash firmware via `TC2030` pogo-pin pads; close sculpted `PC/ABS` cover (`6× M3×10 CSK`, `1.28 Nm`).
2. **Station 2 — `ASM-100` Pelvis Dual-Rail Chassis (×1)**
   - Bolt `2× MGN12H` rails (`16× M3×10`, `2.15 Nm`, Nord-Lock X3); install `4×` carriages + L/R pelvic width arms + split collars.
   - Ultrasonic-press `12× M3×5.7` brass heat-set inserts into `UL 94 V-0 PC/ABS` shell bosses.
   - Install `PelvicHub-8L`, `nRF54L15` U.FL patch antenna under RF window, E-Stop, `M12`/`XT60E-M` bulkheads, `Ø2.15` EPDM O-ring; close (`12× M3×12`, `1.28 Nm`).
3. **Station 3 — `ASM-300/400` Telescoping Limbs (×4)**
   - Wet-install `0.5 mm G10/GFRP` galvanic barrier sleeves onto `CFRP T700` outer tubes before inserting `Al 7075` clevises.
   - Slide keyed `Al 7075` inner slider; install teal split collar (`M5×18` pinch bolts `9.80 Nm` + `Ø6` 17-4PH detent pin + cam lever) & `ISO 10993` cuffs.
4. **Station 4 — Module-to-Module Final Integration & EOL Check**
   - Mate `ASM-100 ↔ ASM-200A ↔ ASM-300 ↔ ASM-200A ↔ ASM-400 ↔ ASM-200B ↔ ASM-500` via `ISO 2338` dowel pins + Grade 12.9 `PCD` bolt circles + Nord-Lock washers.
   - Route silicone 48 V + EtherCAT trunks strictly through hollow-shaft bores (≥ `8× OD` bend radius).
   - Verify torque-witness paint, IP54 pressure-decay, dual-NC STO cut, and `15× IMU` + `24× ROM hard-stop` sign-off.
