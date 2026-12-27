# Factory Assembly SOP — Pelvic Central Backplane & 15S4P Battery IP54 Enclosure

- **Material / Process:** `UL 94 V-0 PC/ABS (Injection Molded)` (`injection_molding`)
- **Ingress / Mass / Cycle Time:** **`IP54`** · `165.8 g` est. · **`81.0 s/unit`**
- **Fastener Standard:** Single family — `6× M3` Torx @ **`0.7 N·m`** (boss `OD 6.5 mm`)

## Unidirectional `+Z` Assembly Sequence
1. Inspect base enclosure, molded/CNC cutouts (`XT90_BAT, ETHERCAT_M12, ESTOP_DUAL_NC, CHARGER_2XMOPP_INTERLOCK, SWD_SEALED_CAP`), and brass inserts.
2. Seat silicone O-ring (`Ø2.0 mm`) into groove (`1.55 mm D × 2.6 mm W` → **`22.5%` squeeze**).
3. Place thermal gap pad (`2.0 mm` → `1.5 mm`, **`25.0%` compression**) on MOSFET thermal boss.
4. Drop PCB vertically onto **asymmetric Poka-Yoke datum pins** (prevents `180°` reverse error):
  - `PY1`: `(x=-65.0 mm, y=-47.5 mm, Ø3.0 mm)`
  - `PY2`: `(x=65.0 mm, y=39.5 mm, Ø3.0 mm)`
5. Lower top lid vertically (no side screws), drive `6× M3` in cross-pattern to **`0.7 N·m`**, apply torque-stripe paint.
6. **EOL QC Gate:** Continuity/short check, `2×MOPP` hi-pot (if charger port present), SWD/SPI self-test, hardware E-Stop/STO trip, and barcode/UDI log.
