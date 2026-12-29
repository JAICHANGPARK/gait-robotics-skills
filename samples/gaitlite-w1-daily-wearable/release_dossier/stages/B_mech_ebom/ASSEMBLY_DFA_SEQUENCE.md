# GaitLite-W1 (<2 kg) Factory Assembly (DFA) Sequence

1. **Station 1 — `ASM-LW200` Compact Hip QDD Sub-Assembly (×2)**
   - Press `6802ZZ` bearing (`15×24×5 mm`) into `LW-201` housing; seat 12-slot stator + 14-pole N52SH rotor (`Ø6 mm` sun journal).
   - Install exact `6.00:1` planetary gearset (`Z=12/24/60, m=0.85`) + `THK RB3510` (`ID35/OD55/W10 mm`) crossed roller bearing.
   - Mount `AS5047P` encoder PCB (`LW-204D`) with `1.0 mm` axial air-gap to `LW-204E` magnet; close domed cover (`6× M3×10`, `1.50 Nm`).
2. **Station 2 — `ASM-LW100` Spine, Waist Wings & Electronics (×1)**
   - Overlap `LW-111` waist wings onto widened `LW-102` spine (`236 mm`) and clamp via `LW-112` (`4× M4×12`, `3.00 Nm`, Loctite 243 at `X=±96, ±110`).
   - Mount `GaitLite-4L` (`134×66 mm`, `MDBT50Q-1MV2 nRF52840`) on `4× M2.5` standoffs (`127×59 mm`, `0.50 Nm`).
   - Close `LW-104` clamshell (`20 mm` PCB cavity, aligned east-edge USB-C/mSD flap & RF window) at `(±106, 26±26)` (`4× M3×8`, `1.20 Nm`).
3. **Station 3 — `ASM-LW300` Articulating Thigh Blade & Cuffs (×2)**
   - Assemble `LW-301A` / `LW-301B` articulating abduction hinge (`±12°`) with `LW-301C` (`Ø6 mm`) pivot pin.
   - Fit `0.5 mm G10/GFRP` sleeve (`LW-302`) before `LW-303` CFRP blade; bolt `LW-307` yoke & `LW-308` paddle (`2× M4`, `3.00 Nm`).
4. **Station 4 — Battery-Last Final Integration & EOL Check**
   - Route silicone `16AWG`/`28AWG` harness (`Phoenix MKDS` + `JST-GH`); confirm `VBAT↔GND > 10 kΩ` before docking `LW-108` (`6S1P 21700` + `GaitLite-BMS-6S-4L` `80×42 mm`) via `XT30`.
