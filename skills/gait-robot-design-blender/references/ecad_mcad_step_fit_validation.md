# ECAD↔MCAD STEP Fit, Stray-Sliver & Port-Alignment Validation (Clean-Room Guide)

> **Origin Note:** Clean-room original methodology and Build123d/OCCT tooling (`scripts/step_hardware_fit_validator.py`) for real KiCad-to-enclosure mechanical integration. Zero third-party code copied.

## 1. Measurement-First Workflow (`probe` Before Designing Enclosures)

Never size an electronics enclosure from 2D PCB drawings or silkscreen outlines alone. Export real 3D board geometry from KiCad (`kicad-cli pcb export step --subst-models`) and measure it programmatically first:

```bash
uv run --no-project --offline --with build123d \
  python3 skills/gait-robot-design-blender/scripts/step_hardware_fit_validator.py \
  probe path/to/board.step --top-n 10 --json-out /tmp/board_probe.json
```

What `probe` measures directly from real B-Rep solids:
- Exact overall 3D bounding box (`dx, dy, dz` in mm) and B-Rep validity (`valid_solids / invalid_solids`).
- Detected PCB substrate slab (`thickness_mm`, XY footprint, `z0..z1`).
- Tallest top-side components (`height_above_pcb_mm` above `slab.z1`) and deepest bottom-side protrusions (`depth_below_pcb_mm` below `slab.z0`).
- Edge-reaching / overhanging connectors (`X-/X+/Y-/Y+` overhang mm + exact 3D bbox for port cutout placement).
- Tactile / slide switch candidates near the perimeter (for button plunger relief).

## 2. Iterative Interference Check (`validate --locate`) & Stray-Sliver Gate

Once an enclosure shell is built around the probed PCB, validate it against the **real** exported PCB `.step`:

```bash
uv run --no-project --offline --with build123d \
  python3 skills/gait-robot-design-blender/scripts/step_hardware_fit_validator.py \
  validate path/to/enclosure.step \
  --board path/to/board.step \
  --rotate 90,0,90 --translate -371,0,1228 \
  --expected-solids 1 \
  --locate \
  --port-box "XT90_BAT:-372,70,1210,-338,95,1235" \
  --check-port-clear \
  --json-out /tmp/fit_audit.json
```

Every run enforces four hard gates:
1. **B-Rep Validity:** `invalid_solids == 0` across every solid in the enclosure STEP.
2. **Exact Solid Count (`--expected-solids 1`):** Catches boolean-cut leftover slivers (`solid_count == 2+`) immediately with each solid's `vol_mm3` and bbox.
3. **Exact OCCT Interference + `--locate`:** Fast AABB pre-filter followed by exact solid-pair boolean intersections (`enc_solid & board_solid`). Reports total `interference_vol_mm3` plus the top colliding chunks sorted by volume with exact millimeter `(x0..z1, cx/cy/cz)` so you know precisely where to add relief.
4. **3D Port / Cutout Alignment (`--port-box`):** Verifies each access channel actually intersects real target connector/switch solids (`ALIGNED` vs `MISS`) and, with `--check-port-clear`, verifies no accidental enclosure wall blocks the opening.

## 3. Verified FDM 3DP Electronics Enclosure Defaults

Query directly via `python3 scripts/step_hardware_fit_validator.py fdm-defaults`:

| Parameter | Default | Engineering Rationale |
|---|---:|---|
| Slip-fit clearance (radial/per-side) | `0.35 mm` | Sliding covers, bezels, and drop-in trays without binding on FDM layer lines |
| Snap-bead interference | `0.35 mm` | Positive detent feel in PETG / PA12-CF without whitening or permanent yield |
| Lead-in assembly chamfer | `0.90 mm` | Self-centering mating lip that hides first-layer elephant's foot |
| PCB-to-wall radial clearance | `0.70 mm` (`0.6–0.8 mm`) | Absorbs depaneling tab burr + FDM shrinkage |
| Min structural wall | `1.80 mm` | `4× 0.4 mm` nozzle perimeters + margin |
| Min IP54 gasketed wall | `2.50 mm` | Supports EPDM perimeter groove without weeping or boss cracking |

**Pocket & Ingress Rules:**
- **Rounded-rectangle pockets, never stadiums:** For rectangular LiFePO4/LiPo cells or PCBs, keep `corner_radius <= 0.25 * min(W, H)`. Full-width stadium slots crush cell corners or force oversized enclosures.
- **Blind internal relief vs external ports:** Relieve interior tall capacitors/inductors with **internal blind pockets** rather than through-holes; reserve through-wall cutouts strictly for Z-specific external connector ports to maintain IP54 dust/splash sealing.
- **Load-path reminder:** FDM thermoplastics (`PETG`/`PA12-CF`) are strictly for electronics bays, cosmetic covers, and shrouds — never primary exoskeleton load paths (`structural_fracture_fatigue_auditor.py`).

## 4. Worked Production Example & Mounting-Hole Alignment Rule (`TitanStride-H48`)

Real KiCad 10 exported 3D PCB `.step` probes recorded in `samples/heavy-48v-gait-assist/cad/ecad_mcad_step_fit_audit.json`:

| Board | Valid Solids | Measured Envelope (`mm`) | Top / Bottom Max (`mm`) | Real `H1–H4` Pitch (`mm`) | Key Mechanical Lesson |
|---|---:|---:|---:|---:|---|
| **`titanstride_h48_hub_8l`** | `275/275` | `176.00 × 110.00 × 17.30` | `13.955 / 1.693` | `126.0 × 86.0` | Upper co-planar bay; `16.39 mm` front clearance |
| **`titanstride_h48_bms_4l`** | `165/165` | `176.55 × 103.00 × 20.50` | `16.155 / 2.834` | `115.0 × 67.0` | **`+3.0 mm` `Y+` header overhang**; `14.33 mm` front clearance |
| **`titanstride_h48_joint_6l`** | `164/164` | `114.00 × 114.00 × 30.39` | `18.155 / 10.655` | `PCD Ø101.0` | Deep `10.655 mm` bottom protrusion inside QDD housing |

- **Why co-planar `Z` stacking is mandatory inside `TS_106`:** The `50 mm` outer bay yields `42 mm` inner depth and `32 mm` front depth above `10 mm` standoffs. Front-to-back `X` stacking (`17.3 + 20.5 = 37.8 mm`) **fails** by `5.8 mm`, whereas co-planar `Z` mounting passes with **`0.0 mm³` interference**, **`solid_count == 1`**, and **`15.5 mm` board-to-board gap**.
- **Direct-bolt standoff rule:** When mounting two different-pitch PCBs directly inside one shell (without an intermediate carrier plate or `Formex GK-17` tray), generate **separate standoff boss patterns matching each board's exact `H1–H4` hole coordinates** (`8` total bosses, not `4` generic corners).
