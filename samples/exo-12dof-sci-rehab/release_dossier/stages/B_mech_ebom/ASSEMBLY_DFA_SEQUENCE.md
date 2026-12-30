# Clinical 12-DOF Exoskeleton Factory Assembly (DFA) Sequence

1. **Station 1 — `ASM-200A/B` QDD Actuator Sub-Assembly (×12)**
   - Press `6806-2RS` bearings + `DIN 471` snap rings into rotor bell; seat 18-slot Cu stator + Halbach rotor.
   - Install exact `23.00:1` compound Wolfrom planetary (`S1 Z=36/18/72`, `S2 Z=15/69, m=0.85`) with needle cages + bronze thrust washers + `QDD-210C` output coupling ring; pack PTFE-grease.
   - Mount `RB8016` (`ID80/OD110/W16`) crossed roller bearing + retainer (`8× M4×12`, `4.90 Nm`, Loctite 243) + `Ti-6Al-4V` ROM hard-stops.
   - Mate `JointRing-6L` (`Ø94/Ø26`) PCB on `4× M3` standoffs (`PCD 84 mm`) + thermal pad; flash via `FTSH-105` 10P SWD; close `PC/ABS` shroud (`6× M3×10 CSK`, `0.70 Nm`).
2. **Station 2 — `ASM-100` Pelvis Dual-Rail Chassis (×1)**
   - Bolt `2× HGR15R` rails (`16× M4×12`, `4.90 Nm`, Nord-Lock X4); install `4× HGW15CC` carriages + L/R pelvic width arms + split collars.
   - Ultrasonic-press `12× M3×5.7` brass heat-set inserts into `UL 94 V-0 PC/ABS` shell bosses.
   - Install `PelvicHub-8L` (`136×96 mm`, `4× M3 126×86`), `MDBT50Q-1MV2` (`nRF52840`) under RF window, `Exo-BMS-Charger-4L` (`124×76 mm`), `48V Busbar PDB` (dual 30A fuses), E-Stop, `M12`/`XT60E-M` bulkheads, `Ø2.15` EPDM O-ring; close (`12× M3×12`, `0.70 Nm`).
3. **Station 3 — `ASM-300/400` Telescoping Limbs & `ASM-500` Foot Pod (×2)**
   - Wet-install `0.5 mm G10/GFRP` galvanic barrier sleeves onto `CFRP T700` outer tubes inserted `24 mm` into `Al 7075` clevis sockets.
   - Slide keyed `Ti-6Al-4V` inner slider; install teal split collar (`M5×18` pinch bolts `9.80 Nm` + `Ø6` 17-4PH detent pin + cam lever), external dorsal cable conduit & `ISO 10993` cuffs.
   - Bolt external IP67 `FootGRF-4L` pod (`88×48 mm`, `4× M2.5 81×41`) to `FT-502A` lateral-heel bridge.
4. **Station 4 — 12-DOF Gimbal & Full Robot Integration (`MAT-01..09`)**
   - Mate `ASM-100 ↔ ASM-200A Hip Abd (MAT-01 M6) ↔ GMB-271 C-Yoke (MAT-07 M6) ↔ ASM-200A Hip Flex ↔ ASM-300 Upper ↔ ASM-200B Inline Hip Yaw (MAT-08 M6) ↔ GMB-272 / ASM-300 Lower (MAT-02/03 M6) ↔ ASM-200A Knee ↔ ASM-400 (MAT-04 M6) ↔ ASM-200B Ankle DF (MAT-05 M4) ↔ GMB-273 Ti Cardan (MAT-09 M4) ↔ ASM-200C Subtalar Ø68 Inv/Ev ↔ ASM-500 Foot Boss (MAT-06 M4)` via `ISO 2338` dowel pins + Grade 12.9 `PCD` bolt circles + Nord-Lock washers.
   - Route silicone 48 V (`12AWG`/`XT60` + `MKDS 3`) + `CAN-FD/EtherCAT` trunks (`JST-GH`/`RJ45`) strictly through hollow-shaft bores & dorsal conduit (≥ `8× OD` bend radius).
   - Verify torque-witness paint, IP54 pressure-decay, dual-NC STO cut, `48V/24V-eq PWM` holding brake release, and `24× ROM hard-stop` sign-off.
