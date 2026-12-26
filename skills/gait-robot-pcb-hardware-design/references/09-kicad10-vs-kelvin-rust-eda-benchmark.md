# KiCad 10.0.9 + FreeRouting v2.1.0 vs Kelvin v0.2.6 (Rust EDA) — Real Benchmark

> **Empirical testbed:** Actual `GaitLite-4L` (`102 × 52 mm`, 4-layer `2 oz`, `70` official KiCad 10 footprints, `82` real nets, `162` airwires, `0.4 mm`-pitch `DRV8316CR` QFN-40 ×2 & `BMM350` WLCSP-9) + **12-DOF Clinical Exoskeleton** 4-board suite (`CrutchUI-2L`, `FootGRF-4L`, `JointRing-6L`, `PelvicHub-8L`) on macOS Apple Silicon (OpenJDK 22, zero sudo).

---

## 1. Side-by-Side Comparison Matrix

| Metric / Capability | **KiCad 10.0.9 + FreeRouting v2.1.0** | **Kelvin v0.2.6 (Rust + `wgpu` + MCP)** | Winner / Note |
| :--- | :--- | :--- | :--- |
| **Language & Runtime** | C++ / wxWidgets + Java JAR (`FreeRouting`) | **Pure Rust + `wgpu` + embedded `libngspice`** | Kelvin (lightweight single binary, zero JVM) |
| **Footprint / 3D Library** | **105 official `.pretty` libs + 3.2 GB `.step` 3D models** | Opens/saves **native KiCad 10 `.kicad_pcb`** directly | **KiCad 10** (library source of truth) |
| **Autoroute Speed (`GaitLite-4L`, 162 conns)** | Timed out `> 180 s` (`-mp 8`, Java JVM stall on 0.4 mm QFN escape) | **`62.05 s` (`160/162` routed, `238` vias, `--shove --retry`)** | **Kelvin v0.2.6** (dramatically faster & shove-capable) |
| **Autoroute Failure Diagnostics** | Minimal stdout log | **Pin-exact JSON**: blocker net, exact `(x,y)` µm gap, suggested component move (`Move U_DRV_L...`) | **Kelvin v0.2.6** (actionable for AI agents & engineers!) |
| **Official DRC Speed (`GaitLite-4L`)** | **`1.09 s`** (`kicad-cli pcb drc --refill-zones`) | Fast built-in Rust check during routing (`full_check: true`) + safety rollback | **Tie / Complementary** (always sign off w/ `kicad-cli`!) |
| **3D Raytraced Render** | **`3.77 s`** (`kicad-cli pcb render --quality high`) | **`10.8 s`** (`--studio` 96-sample photoreal w/ etched markings & macro hero shots!) | **Kelvin `--studio`** for product hero visuals; **KiCad** for fast QA |
| **Unique Extra Features** | Official `pcbnew` API, ubiquitous fab acceptance | **`pcb xray`** (IR drop / heat), **`pcb stitch`**, **`pcb optimize-tracks`**, **`pcb ibom`**, **`sch sim` (`libngspice`)**, **native `kelvin mcp`** | **Kelvin v0.2.6** |
| **Manufacturing Sign-off** | **Industry standard Gerbers / Excellon / POS / IPC-2581** | Supports `pcb fab` + native KiCad 10 save | **KiCad 10 `kicad-cli`** final gate |

---

## 2. Recommended Hybrid Production Workflow (Best of Both Worlds!)

1. **Author & Floorplan (KiCad 10 Official Footprints & 3D):** Load ONLY official KiCad 10 `.kicad_mod` footprints (real numbered pads, silkscreen, courtyards, `.step` 3D models) using dynamic `board.GetLayerID(name)`. Align connectors flush to board edges, place decoupling caps `1.0–2.0 mm` beside IC power pins, and define real copper zones + all-layer RF / `2×MOPP` keepouts.
2. **Pre-Route Gate (`kicad-cli pcb drc`):** Verify **`0` placement errors, `0` OOB pads, `0` courtyard overlaps** *before* launching any autorouter!
3. **Route (Kelvin v0.2.6 Native Rust Autorouter):** Run:
   ```bash
   kelvin pcb autoroute board_unrouted.kicad_pcb \
     --layers F.Cu,In2.Cu,B.Cu --shove --retry --max-seconds 90 -o board.kicad_pcb --json
   ```
   (Use FreeRouting v2.1.0 as fallback for very simple 2-layer boards.) For `0.4 mm` pitch QFN/WLCSP power pins carrying wide `Phase` netclasses, apply short `0.20 mm` neck-down fanout before wide trunks.
4. **Final Official Sign-off (`kicad-cli pcb drc` + `fab_gerbers`):** Always run:
   ```bash
   kicad-cli pcb drc --severity-all --refill-zones --save-board --format json -o drc.json board.kicad_pcb
   ```
   Require **`error_count == 0` AND `unconnected_count == 0`** before exporting Gerbers, Excellon drills, POS CSV, per-layer SVGs, and `3D` / `--studio` renders!
5. **Interactive AI / Human Review:** Use `kelvin mcp`, `cad_cad` MCP `kicad_pcb_and_drc`, and `gemcad_viewer_file` side-panel inspection.

> **Do NOT use** mock matplotlib stick-figure scripts, `add_short_safe_stub`, or padless `(net 1)` dummy `.kicad_pcb` generators for any real hardware deliverable.
