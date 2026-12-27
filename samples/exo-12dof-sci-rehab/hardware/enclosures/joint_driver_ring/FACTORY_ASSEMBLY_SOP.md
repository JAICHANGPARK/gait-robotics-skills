# Factory Assembly SOP — Annular Hollow-Shaft Joint BLDC Driver Enclosure

- **Material / Process:** `Al 7075-T651 base (heatsink) + UL 94 V-0 PC/ABS outer cap` (`cnc_and_molded_cap`)
- **Ingress / Mass / Cycle Time:** **`IP54`** · `85.6 g` est. · **`73.0 s/unit`**
- **Fastener Standard:** Single family — `6× M3` Torx @ **`0.7 N·m`** (boss `OD 6.5 mm`)

## Unidirectional `+Z` Assembly Sequence
1. Inspect base enclosure, molded/CNC cutouts (`HOLLOW_BORE_24MM, BUS_ETHERCAT_IN_OUT, ENC_SPI_LOCKING`), and brass inserts.
2. Seat silicone O-ring (`Ø1.5 mm`) into groove (`1.18 mm D × 1.95 mm W` → **`21.3%` squeeze**).
3. Place thermal gap pad (`2.0 mm` → `1.5 mm`, **`25.0%` compression**) on MOSFET thermal boss.
4. Drop PCB vertically onto **asymmetric Poka-Yoke datum pins** (prevents `180°` reverse error):
  - `PY1`: `(x=28.0 mm, y=0.0 mm, Ø3.0 mm)`
  - `PY2`: `(x=-25.96 mm, y=10.49 mm, Ø3.0 mm)`
5. Lower top lid vertically (no side screws), drive `6× M3` in cross-pattern to **`0.7 N·m`**, apply torque-stripe paint.
6. **EOL QC Gate:** Continuity/short check, `2×MOPP` hi-pot (if charger port present), SWD/SPI self-test, hardware E-Stop/STO trip, and barcode/UDI log.
