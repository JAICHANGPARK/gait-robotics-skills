# Fabrication Notes — `titanstride_h48_hub_8l`

| Parameter | Specification |
|---|---|
| Standard | **IPC-6012 Class 3** (Medical/High-Reliability) |
| Copper Layers | **8L** (3 oz outer / 2 oz inner) |
| Board Thickness | **2.0 mm ±10%** (FR-4 Tg170, S1000-2M / IT-180A) |
| Surface Finish | **ENIG (Immersion Gold, 1–2 u" Au over 120–200 u" Ni)** |
| Solder Mask / Silk | Matte Black / White (IPC-SM-840 Class H) |
| Impedance Control | IPC-6012 Class 3 Heavy-Class 8L (3 oz/2 oz); 50 ohm RF; 90 ohm USB-D+/-; 100 ohm EtherCAT; 120 ohm CAN-FD/RS-485 (±10%) |
| Min Track / Space | 0.10 mm / 0.10 mm (Power 0.35–0.55 mm) |
| Min Drill / Via | 0.20 mm tight QFN fanout / 0.25–0.35 mm power (AR ≥ 0.10 mm; ≤ 8:1–10:1) · **IPC-4761 Type VII VIPPO** (epoxy resin-plugged & copper-capped) MANDATORY on stitching, QFN/LGA EP & SMD power/shunt/fuse via-in-pad |
| Total Footprints / BOM Lines | **257 FPs / 108 unique BOM lines** (Unmapped: `0`) |
| KiCad 10 Official DRC | **`0` Errors · `0` Unconnected** |
| KiCad 10 Official ERC | **`0` Errors** |
| Datasheet/Safety Audit | **`all_checks_ok = True`** |

## High-Current Busbar, Stackup Option & Chassis ESD Grounding

- **Chassis Grounding & ESD (IEC 61000-4-2 ±8 kV contact / ±15 kV air):** Mounting hole **`H4`** is isolated to net `CHASSIS_PE` (use M3 serrated star washer + ring lug to Al7075 frame); `H1–H3` use nylon/insulating standoffs to avoid 30–80 A motor return loops through the frame. Onboard parallel RC/TVS bleed network: **`R_PE_BLEED` (`1 MΩ` 1206 HV)** || **`C_PE_YCAP` (`1 nF / 2 kV` 1206)** || **`D_PE_TVS` (`SMBJ58CA`)** tied directly to solid `In1.Cu` `GND`.
- **Exposed ENIG Copper Busbar Windows (`B.Mask`):** 2× exposed ENIG strips (`V48_RAW`, `GND`, 40 × 7 mm) for optional `C11000` copper busbar reinforcement.

## Anti-Short PCBA Post-Processing (IPC-CC-830C & IPC-4761 Type VII)

- **Conformal Coating (`IPC-CC-830C`, `25–75 um`, UV tracer 100% blacklight check after ionic-clean flux wash):** **Silicone (`SR`, `HumiSeal 1C49/1C55`)** or **Urethane (`UR`, `HumiSeal 1A33`)** for hospital disinfectant & moisture resistance (optional **Acrylic `AR 1B73`** for frequent prototype rework).
- **Mandatory Masking Keep-Outs:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `RJ45`, `USB-C`, `microSD`, `SWD 10P`, `BOOT0`), tactile switches (`PWR`/`MODE`/`ARM`), `TMP117` sensing face, `H4 (CHASSIS_PE)` star-washer land, and `B.Mask` busbar strips (coat/pot AFTER busbar soldering).
- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask / resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching vias (`>90%` exposed surface copper eliminated).
- **Physical Insulation & Enclosure Sealing:** Insert **`0.5 mm UL 94 V-0` polycarbonate sheet (`Formex GK-17` / `Nomex`)** beneath `Hub 8L` inside sealed **`IP54` bay (`EPDM` gasket + dust cable glands)** with external `TS-107` `200 W` finned heatsink isolated outside the PCB cavity; fit `UL 94 V-0` silicone terminal boots on high-current terminals.
- **Electrical Fault-Cutoff Chain:** `BQ76952` `<100 us` HW SCD -> `80 A MIDI` -> dual `40 A` joint fuses -> `15 A` hub/charge fuse -> external signal-port PTC polyfuses.
