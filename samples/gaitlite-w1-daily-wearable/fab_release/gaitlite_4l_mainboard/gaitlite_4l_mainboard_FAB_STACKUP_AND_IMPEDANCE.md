# Fabrication Notes — `gaitlite_4l_mainboard`

| Parameter | Specification |
|---|---|
| Standard | **IPC-6012 Class 3** (Medical/High-Reliability) |
| Copper Layers | **4L** (2oz/1oz/1oz/2oz) |
| Board Thickness | **1.6 mm ±10%** (FR-4 Tg170, S1000-2M / IT-180A) |
| Surface Finish | **ENIG (Immersion Gold, 1–2 u" Au over 120–200 u" Ni)** |
| Solder Mask / Silk | Matte Green / White (IPC-SM-840 Class H) |
| Impedance Control | 50Ω RF (U.FL/BLE 6.0); 90Ω USB-C; 120Ω CAN-FD; PD 3.0 65W + BQ25756 BAT46W 100V (±10%) |
| Min Track / Space | 0.10 mm / 0.10 mm (Power 0.35–0.55 mm) |
| Min Drill / Via | 0.15 mm (0.35 mm pad) · Via-in-pad resin plugged & capped for QFN/LGA EP |
| Total Footprints / BOM Lines | **235 FPs / 108 unique BOM lines** (Unmapped: `0`) |
| KiCad 10 Official DRC | **`0` Errors · `0` Unconnected** |
| KiCad 10 Official ERC | **`0` Errors** |
| Datasheet/Safety Audit | **`all_checks_ok = True`** |
