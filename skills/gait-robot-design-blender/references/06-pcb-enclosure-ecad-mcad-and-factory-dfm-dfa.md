# 06. PCB-Matched Enclosure CAD, ECAD–MCAD Fit & Factory DFM/DFA Guide

Production-oriented mechanical enclosure design rules ensuring **PCBs snap into housings with exact tolerances**, **pass `IP54` / `UL 94 V-0` / `≤ 41°C` thermal requirements**, and **assemble rapidly and error-free on a factory line (DFM/DFA)**.

---

## 1. ECAD–MCAD Fit & Clearance Standards

| Interface | Target Tolerance / Rule | Reason |
| :--- | :--- | :--- |
| **PCB XY Edge Clearance** | **`+0.5 mm` per side** (`0.3–0.6 mm`) | Covers PCB depaneling burr (`±0.2 mm`) + mold/CNC tolerance stack |
| **Bottom Keep-Out Standoff Height** | **`≥ 4.0 mm`** (`≥ 5.0 mm` for `2×MOPP`) | Clears THT leads, underside passives, solder domes, and voltage creepage |
| **Top Component Headroom** | `max_comp_z_mm + 2.0 mm` | Prevents lid crush against electrolytic caps / inductors |
| **Thermal Gap-Pad Compression** | **`15–35%` squeeze** (e.g., `2.0 mm → 1.5 mm`, `25%`) | Reliable MOSFET heat transfer without bending the PCB or cracking MLCCs |
| **Connector Cutouts** (`XT90`, `M12`, `E-Stop`, `SWD`) | **`+0.5 mm` per side** | Allows mating plug boot entry without side-loading solder joints |
| **Patient Skin-Side Surface** | **`≤ 41.0°C` steady-state** (`IEC 60601-1` Table 24) | Heat-sink metal outward/away from skin; `UL 94 V-0 PC/ABS` barrier toward skin |

---

## 2. DFM Rules (Injection Molding & CNC Machining)

| Rule | Injection Molding (`UL 94 V-0 PC/ABS` / `CF-PEEK`) | CNC Machining (`Al 7075-T651`) |
| :--- | :--- | :--- |
| **Nominal Wall Thickness** | **`2.2–3.0 mm`** (uniform to prevent sink marks/warp) | **`2.0–3.0 mm`** |
| **Mold Draft Angle** | **`≥ 2.0°`** smooth (`≥ 2.5°` textured) | `0°` allowed |
| **Internal Pocket Fillet** | **`R ≥ 1.5–2.5 mm`** (reduces notch stress) | **`R ≥ 2.0 mm`** (matches Ø4 mm endmill) |
| **Boss OD / Rib Thickness** | Boss `OD ≤ 2.2 × d_screw`; Rib `≈ 0.55 × wall` | Helicoil/threaded steel insert for cyclic durability |
| **`IP54` Silicone O-Ring Gland** | **`15–25%` squeeze**, `~75–85%` groove fill (e.g., `2.0 mm` cord → `1.55 mm` deep × `2.6 mm` wide = `22.5%`) | Same gland spec, flat machined sealing face |

---

## 3. DFA Rules (Factory Assembly Line & Poka-Yoke)

1. **Unidirectional `+Z` Top-Down Assembly:** Drop-in sequence — *Bottom Base → O-Ring → Thermal Pad → PCB → Asymmetric Datum Pins → Top Lid → Single-Axis Vertical Screws* (no flipping, no blind side/bottom fasteners!).
2. **Asymmetric Poka-Yoke Datum Pins:** Place `2× Ø3.0 mm` locating pins at **non-symmetric coordinates** (`p1 ≠ −p2`) so operators physically **cannot install the PCB or lid `180°` backwards**.
3. **Single Fastener Family per Enclosure:** Standardize on one screw & drive (e.g., all **`M3 × 10 mm` Torx T10** into brass heat-set inserts) with **`≥ 2.2 × head_d`** radial tool clearance for electric torque screwdrivers.
4. **End-of-Line (EOL) Factory QC Gate:**
   - Logged electric driver torque (`M3`: `0.6–0.8 N·m`, `M2.5`: `0.4–0.5 N·m`) + tamper/torque-stripe paint.
   - Visual check of O-ring seated flush (no pinch), thermal pad present, and Poka-Yoke seated.
   - Automated fixture check: continuity/short test, hi-pot (`2×MOPP` charger port), SWD/SPI health, and hardware E-Stop/STO trip.

---

## 4. CAD Format Handoff
- **`enclosure_build123d.py`** → Run via Antigravity **`cad` plugin** (`cadquery_or_build123d_execute`) to emit exact **B-Rep `.STEP`** for CNC/mold vendors & FEA.
- **`enclosure_openscad.scad`** → Open in OpenSCAD to export quick **`.STL`** fit-check prints.
- **`enclosure_blender_bpy.py`** → Safe Blender `bpy` / **Blender Lab MCP** assembly visualization (never calls `read_factory_settings()`).
