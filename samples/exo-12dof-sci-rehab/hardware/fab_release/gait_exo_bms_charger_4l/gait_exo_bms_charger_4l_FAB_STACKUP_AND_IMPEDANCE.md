# Fabrication Notes — `gait_exo_bms_charger_4l`

| Parameter | Specification |
|---|---|
| Standard | **IPC-6012 Class 3** (Medical/High-Reliability) |
| Copper Layers | **4L** (2oz/1oz/1oz/2oz) |
| Board Thickness | **1.6 mm ±10%** (FR-4 Tg170, S1000-2M / IT-180A) |
| Surface Finish | **ENIG (Immersion Gold, 1–2 u" Au over 120–200 u" Ni)** |
| Solder Mask / Silk | Matte Black / White (IPC-SM-840 Class H) |
| Impedance Control | 15S2P LiFePO4 576Wh; BQ25756 58->54V/5A (BAT46W 100V); BQ76952 VC15->VC14 + 20R pre-charge (±10%) |
| Min Track / Space | 0.10 mm / 0.10 mm (Power 0.35–0.55 mm) |
| Min Drill / Via | 0.20 mm tight QFN fanout / 0.25–0.35 mm power (AR ≥ 0.10 mm; ≤ 8:1–10:1) · **IPC-4761 Type VII VIPPO** (epoxy resin-plugged & copper-capped) MANDATORY on stitching, QFN/LGA EP & SMD power/shunt/fuse via-in-pad |
| Total Footprints / BOM Lines | **158 FPs / 74 unique BOM lines** (Unmapped: `0`) |
| KiCad 10 Official DRC | **`0` Errors · `0` Unconnected** |
| KiCad 10 Official ERC | **`0` Errors** |
| Datasheet/Safety Audit | **`all_checks_ok = True`** |

## Anti-Short PCBA Post-Processing (IPC-CC-830C & IPC-4761 Type VII)

- **Conformal Coating (`IPC-CC-830C`, `25-75 um`, UV tracer 100% blacklight check after ionic-clean wash):** Silicone (`SR`, e.g., `HumiSeal 1C49 / 1C55`, `-55~+200 C`) for high-temp/vibration boards (`Joint` / `BMS`); Silicone (`SR`) or Urethane (`UR`, e.g., `HumiSeal 1A33`) for disinfectant-exposed hubs (Acrylic `AR 1B73` optional for prototype rework).
- **Mandatory Masking Keep-Outs:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `RJ45`, `USB-C`, `microSD`, `SWD 10P`, `BOOT0`), tactile switches (`PWR`/`MODE`/`ARM`), `TMP117` skin-temp sensing face, `H4 (CHASSIS_PE)` star-washer land, `M5/M6` lug bolted faces (over-coat/cap AFTER torquing), and `B.Mask` busbar strips (coat/pot AFTER busbar soldering).
- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask or resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching & QFN/LGA EP vias (`>90%` exposed copper removed).
- **Dual Physical Insulation & Sealing:** Insert `0.5 mm UL 94 V-0` polycarbonate insulation sheet (`Formex GK-17` / `Nomex`) under high-voltage `Hub`/`BMS` PCBs; apply selective silicone potting or `UL 94 V-0` silicone terminal boots over `M5/M6` lugs, busbars & `MIDI` fuse; keep internal gear-to-PCB baffle + shaft oil seal inside QDD actuators and sealed `IP54` bay (`EPDM` gasket + external heatsink).
