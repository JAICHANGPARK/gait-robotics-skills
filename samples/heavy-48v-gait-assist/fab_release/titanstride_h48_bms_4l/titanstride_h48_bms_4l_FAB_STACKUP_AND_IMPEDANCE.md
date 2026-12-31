# Fabrication Notes — `titanstride_h48_bms_4l`

| Parameter | Specification |
|---|---|
| Standard | **IPC-6012 Class 3** (Medical/High-Reliability) |
| Copper Layers | **4L** (3 oz outer / 2 oz inner) |
| Board Thickness | **2.0 mm ±10%** (FR-4 Tg170, S1000-2M / IT-180A) |
| Surface Finish | **ENIG (Immersion Gold, 1–2 u" Au over 120–200 u" Ni)** |
| Solder Mask / Silk | Matte Black / White (IPC-SM-840 Class H) |
| Impedance Control | IPC-6012 Class 3 Heavy-Class 4L (3 oz/2 oz); 80A/70VDC MIDI 498 fuse; 120 ohm CAN-FD; Kelvin dual 1mOhm shunts (±10%) |
| Min Track / Space | 0.10 mm / 0.10 mm (Power 0.35–0.55 mm) |
| Min Drill / Via | 0.20 mm tight QFN fanout / 0.25–0.35 mm power (AR ≥ 0.10 mm; ≤ 8:1–10:1) · **IPC-4761 Type VII VIPPO** (epoxy resin-plugged & copper-capped) MANDATORY on stitching, QFN/LGA EP & SMD power/shunt/fuse via-in-pad |
| Total Footprints / BOM Lines | **175 FPs / 82 unique BOM lines** (Unmapped: `0`) |
| KiCad 10 Official DRC | **`0` Errors · `0` Unconnected** |
| KiCad 10 Official ERC | **`0` Errors** |
| Datasheet/Safety Audit | **`all_checks_ok = True`** |

## High-Current Busbar, Stackup Option & Chassis ESD Grounding

- **Chassis Grounding & ESD (IEC 61000-4-2 ±8 kV contact / ±15 kV air):** Mounting hole **`H4`** is isolated to net `CHASSIS_PE` (use M3 serrated star washer + ring lug to Al7075 frame); `H1–H3` use nylon/insulating standoffs to avoid 30–80 A motor return loops through the frame. Onboard parallel RC/TVS bleed network: **`R_PE_BLEED` (`1 MΩ` 1206 HV)** || **`C_PE_YCAP` (`1 nF / 2 kV` 1206)** || **`D_PE_TVS` (`SMBJ58CA`)** tied directly to solid `In1.Cu` `GND`.
- **Exposed ENIG Copper Busbar Windows (`B.Mask`):** 5× exposed ENIG strips (`CELL_48V`, `SHUNT_P`, `V48_OUT`, `FET_MID`, `GND`, 15–40 × 7 mm) — optional tin-plated `C11000` copper busbar (`2.0 × 6.0 mm`) solder reinforcement upgrades board from `32 A` cont / `80 A` peak to **`100 A+` continuous** while keeping 4L cost.
- **Optional Medical-EMC Stackup Upgrade (`BMS`):** For extra CISPR 11 / IEC 60601-1-2 margin, `titanstride_h48_bms_4l` may be expanded to **6L (`Sig/GND/PACK_FUSED/FET/GND/Sig`)** (~1.7–2.2× fab cost).

## Anti-Short PCBA Post-Processing (IPC-CC-830C & IPC-4761 Type VII)

- **Conformal Coating (`IPC-CC-830C`, `25–75 um`, UV tracer 100% blacklight check after ionic-clean flux wash):** **Silicone (`SR`, `HumiSeal 1C49/1C55`, `-55~+200 C`)** for high thermal margin and gait-vibration flexibility.
- **Mandatory Masking Keep-Outs:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `SWD 10P`, `BOOT0`), tactile switches, `TMP117` sensing face, `H4 (CHASSIS_PE)` star-washer land, `M5/M6` lug bolted faces (over-coat/cap AFTER torquing), and all `5x B.Mask` copper busbar strips (coat/pot AFTER busbar soldering).
- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask / resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching vias (`>90%` exposed surface copper eliminated).
- **Dual Physical Insulation (`48 V / 80 A`):** Apply **selective silicone potting** or **`UL 94 V-0` silicone terminal boots/caps** over `BMS 4L` bottom busbars, **`80 A MIDI 498` fuse**, and `M5/M6` lugs; insert **`0.5 mm UL 94 V-0` polycarbonate sheet (`Formex GK-17` / `Nomex`)** between `BMS 4L` bottom and battery/Al7075 chassis.
- **Electrical Fault-Cutoff Chain:** `BQ76952` `<100 us` HW SCD -> `80 A MIDI` -> dual `40 A` joint fuses -> `15 A` hub/charge fuse -> signal-port PTC polyfuses.
