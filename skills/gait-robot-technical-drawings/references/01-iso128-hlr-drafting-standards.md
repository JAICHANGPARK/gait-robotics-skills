# ISO 128 / ISO 5457 / ISO 7200 & OpenCASCADE HLR Drafting Standards

Engineering drafting conventions for robotic assemblies exported from `build123d` / OpenCASCADE `.STEP` models.

## 1. ISO 128 Line-Weight Hierarchy (A1 Print Scale)

| Line Role | ISO Stroke Width (mm) | SVG / Matplotlib Role | Pattern |
| :--- | :---: | :--- | :--- |
| Visible outer silhouettes & cutting-plane ends | `0.70 mm` | `lw_outline` | Continuous solid `#0A0A0A` |
| Visible interior edges & frame borders | `0.35 mm` | `lw_visible` | Continuous solid `#111111` |
| Hidden edges (internal bores/pockets) | `0.25 mm` | `lw_hidden` | Dashed `[2.2, 1.4]` `#444444` |
| Dimension, extension, leader & section hatching | `0.18–0.22 mm` | `lw_thin` / `lw_hatch` | Continuous solid `#222222` |
| Axes of symmetry & bolt-circle PCDs | `0.18 mm` | `lw_center` | Chain-dot `[5.0, 1.5, 0.8, 1.5]` `#333333` |
| Explosion path lines | `0.20 mm` | `lw_explode` | Long-dashed `[4.0, 2.0]` `#555555` |

## 2. ISO 5457 Sheet Layout (A1 Landscape: `841 × 594 mm`)

- Outer trim border: `0..841 × 0..594`.
- Drawing frame border: `10 mm` margin on top/right/bottom, `20 mm` filing margin on left (or uniform `12 mm` with `16` columns `1..16` across top/bottom and `12` rows `A..M` skipping `I`, matching industrial General Arrangement sheets).
- Four triangle/tick centering marks at exact midpoints (`420.5 mm`, `297.0 mm`).

## 3. ISO 7200 Title Block Schema (Bottom-Right Corner)

Contains:
1. Revision table (`REV | DATE | CHANGE | STATUS`).
2. Bold inverted-black status banner (`PROTOTYPE — FOR DFM / RFQ REVIEW` or `CONCEPT, NOT FOR CONSTRUCTION`).
3. `PROJECT` name & `DRAWING TITLE` + subtitle.
4. Metadata row: `DATE | UNITS (mm) | ORIGIN | DRAWING NO. | SCALE | SIZE | REV | SHEET`.

## 4. ISO 128 Section Hatching Conventions (Monochrome)

| Material Class | Hatch Pattern | Pitch / Angle |
| :--- | :--- | :--- |
| Aluminum alloys (`Al 7075`, `Al 6061`) | Single fine diagonal | `45°`, medium pitch |
| Alloy / bearing steel (`4140`, `42CrMo4`, `SUJ2`) | Single fine opposite diagonal | `135°`, tight pitch |
| Polymers (`PC/ABS`, `PA12-CF30`, `POM`) | Wide diagonal | `45°`, wide pitch |
| Elastomers / soft goods (`EPDM`, `TPU`) | Cross-hatch | `45° + 135°` |
| Composites (`CFRP`, `G10/GFRP`) | Double-paired diagonal | `135°`, fine pitch |
| Adjacent mating cut solids | **Always alternate angle** (`45° ↔ 135°`) or pitch so interfaces stay unmistakable. |

## 5. OpenCASCADE `OCP.HLRBRep_Algo` Extraction Rules

```python
hlr = HLRBRep_Algo()
hlr.Add(shape.wrapped)
ax2 = gp_Ax2(gp_Pnt(0, 0, 0), view_normal_dir, x_axis_dir)
hlr.Projector(HLRAlgo_Projector(ax2))
hlr.Update()
hlr.Hide()
h2s = HLRBRep_HLRToShape(hlr)
# Extract VCompound (visible interior), OutLineVCompound (silhouette), Rg1LineVCompound (tangent), HCompound (hidden)
```

- Always discretize edges with `BRepAdaptor_Curve` + `GCPnts_UniformDeflection(adaptor, deflection)` for smooth arcs/fillets/gear involutes without jagged chords.
- For large multi-solid assemblies, pass the exact camera-facing solid subset or run per-solid HLR and merge into clean 2D polylines so runtime stays `< 15 s` per sheet.
- For true hatched cross-sections, slice individual solids with `build123d.section(solid, section_by=plane)` and polygonize closed loops using `shapely.ops.polygonize` (falling back to exact `sec.faces()` outer/inner wires if needed).

## 6. Mechanical Component Detail Drafting (`DIN 3960` / `ISO 286` / `ISO 6410`)

- **Involute Spur & Internal Ring Gears (`DIN 3960` / `ISO 1328`, `MOT-501`):**
  - Generate flanks analytically via polar involute curve `inv(phi) = tan(phi) - phi` from base circle `d_b = m*z*cos(alpha)` (pressure angle `alpha = 20°`).
  - Verify planetary center-distance identity `Z_s + 2*Z_p == Z_r`, `a = 0.5*m*(Z_s + Z_p)`, and root clearance against hollow bores.
  - Render pitch circles (`d = m*z`) as chain-dot centerlines (`lw_center`), outer/root boundaries as solid lines, and accompany every gear pair with a `5:1` enlarged 3-tooth involute detail view + `DIN 3960` gear data table.
  - For internal ring gears (`Z_r`), teeth project **inward** (`d_tip < d_pitch < d_root`).
- **Precision Bearing Sections (`ISO 286`, `BRG-601`):**
  - **Deep-Groove Ball Bearings (`6802ZZ`, `6806-2RS`):** Opposing 45°/135° hatched inner/outer races with circular raceway grooves, steel balls centered at `r_pitch = (ID + OD)/4`, dual `ZZ` metal shields or `2RS` NBR contact lip seals, and shaft/housing fits (`k6`/`H7`).
  - **Crossed-Roller Bearings (`RU42`, `RB9016`):** Split outer race + inner race with **90° V-grooves**, alternating ±45° cylindrical rollers, front cutaway array showing spacers & mounting PCD, and `0.005 mm` runout tolerance.
- **Threaded Fasteners, Washers & Dowels (`ISO 6410` / `ISO 4762` / `ISO 2338`, `BRG-601`):**
  - **Elevation:** Half-sectioned head showing hex socket depth `t` + `120°` drill bottom cone, thick major diameter lines (`d`), **thin minor diameter lines (`d3`)**, `45°` tip chamfer, and runout line.
  - **End Views:** Head top view with regular hexagon (`s` AF); thread end view with thick full circle (`d`) + **3/4 thin circle (`d3`, 270° arc)** per ISO 6410.
  - **Retention & Shear Hardware:** `Nord-Lock` wedge-lock washer pair (cam wedge angle `alpha > beta`) and `ISO 2338` hardened shear dowel pins (`h6`).
