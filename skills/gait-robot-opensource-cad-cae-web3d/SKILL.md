---
name: gait-robot-opensource-cad-cae-web3d
description: >-
  Orchestrates the 12-repository open-source mechanical engineering, electric-machine
  CAE, and Web 3D workbench stack for gait-robot actuators, housings, and assemblies:
  SolidCraft (Rust + MCP), FreeCAD, CadQuery, build123d, OpenSCAD, Pyleecan, Elmer FEM,
  CalculiX, Three.js, glTF Transform, meshoptimizer, and Model Viewer. Enforces explicit
  assumption labeling, separate named assembly parts, coupled shaft-diameter interference
  propagation testing, analytic hollow-shaft pre-checks (strictly separated from real
  FEA/EM solver runs), and exports a 9-file multi-tool bundle including Python CAD/Pyleecan
  scripts, CalculiX .inp deck, OpenSCAD parts, GLB optimization shell script, and an
  interactive Three.js + <model-viewer> HTML preview. Use when designing editable
  open-source CAD motor/actuator assemblies, testing parametric fit propagation, setting up
  Elmer/CalculiX/Pyleecan simulations, or publishing optimized Web 3D hardware viewers.
  KO: 오픈소스 CAD/CAE, Build123d, FreeCAD, CalculiX, Web3D.
---

# Gait Robot Open-Source Mechanical CAD, CAE & Web 3D Workbench

Full open-source mechanical workbench completing the **18-skill full-stack suite** alongside [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-materials-and-components](../gait-robot-materials-and-components/SKILL.md), and [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md). Full 14-repo overview (including **OpenPE** & **Backplane Works**) lives in [docs/05-open-source-mechanical-cae-and-eda-stack.md](../../docs/05-open-source-mechanical-cae-and-eda-stack.md).

## 1. 12-Repository Open-Source Stack Matrix

| Layer | Tools | Primary Engineering Role |
| :--- | :--- | :--- |
| **Parametric 3D CAD (01–05)** | **SolidCraft**, **FreeCAD**, **CadQuery**, **build123d**, **OpenSCAD** | Rust MCP prototyping, STEP assemblies & TechDraw 2D drawings, hollow shafts/bearing seats, pulleys/spacers |
| **Electric Machine & CAE (06–08)** | **Pyleecan**, **Elmer FEM**, **CalculiX** | Motor EM modeling (`FEMM` on Windows or `Elmer`/`Gmsh`), heat transfer, structural shaft/housing FEA |
| **Web 3D & Optimization (09–12)** | **Three.js**, **glTF Transform**, **meshoptimizer**, **Model Viewer** | 5 s orbit + edge-reveal wipe + metallic finish + part labels, GLB compression, `<model-viewer>` publishing |

## 2. Five-Step Parametric CAD → CAE → Web 3D Workflow

1. **Ask Missing Dimensions & Label All Assumptions**
   - Confirm missing shaft OD/ID, bearing series, airgap, peak torque, and housing material before modeling. Tag every temporary value in `assumptions` and keep every part separately named (`hollow_shaft`, `rotor_core`, `stator_stack`, `end_windings`, `bearing_front`, `bearing_rear`, `housing_shell`, `output_flange_or_pulley`, `cooling_fan_or_encoder`). Read [01-parametric-cad-stack-and-interference-audit.md](./references/01-parametric-cad-stack-and-interference-audit.md).

2. **Run the Shaft-Diameter Interference Propagation Test**
   - Audit all 7 coupled mating interfaces (`shaft↔bearing`, `shaft↔rotor`, `bearing↔housing`, `rotor↔stator airgap`, `stator↔housing`, `end-winding axial`, `shaft↔output flange/pulley`). Test changing `--test-shaft-diameter` **without** and **with** `--auto-propagate` to prove fit propagation catches and resolves every mismatch.

3. **Run Real EM, Thermal & Structural CAE (Separate from Visuals)**
   - Use **Pyleecan** for motor geometry/EM, **Elmer FEM** for EM + heat transfer, and **CalculiX** for torsional/bending shaft & housing stress. Tag analytic formulas explicitly as `analytic_precheck_only_run_calculix_for_fea`. Read [02-electric-machine-em-thermal-and-fea-cae.md](./references/02-electric-machine-em-thermal-and-fea-cae.md).

4. **Optimize & Publish Web 3D Interactive Viewer**
   - Compress GLB exports via **glTF Transform** + **meshoptimizer** while preserving part names, then visualize in **Three.js** (5 s slow orbit → vertical edge-reveal wipe → brushed silver toggle → part labels → seamless loop) and **Model Viewer**. Read [03-web3d-threejs-gltf-meshopt-and-model-viewer.md](./references/03-web3d-threejs-gltf-meshopt-and-model-viewer.md).

5. **Export the 9-File Synchronized Workbench Bundle**
   - Run `scripts/opensource_cad_cae_web3d_builder.py --out-dir <dir>` to emit `assembly_interference_audit.json`, `motor_assembly_cadquery.py`, `shaft_and_brackets_build123d.py`, `assembly_inspect_freecad.py`, `pulley_and_spacer.scad`, `motor_em_pyleecan.py`, `shaft_torsion_calculix.inp`, `optimize_glb_pipeline.sh`, and `viewer_threejs_and_model_viewer.html`.

## 3. Reference Index (Progressive Disclosure)

- [references/01-parametric-cad-stack-and-interference-audit.md](./references/01-parametric-cad-stack-and-interference-audit.md) — SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD roles, ISO 286 fits, and coupled shaft-diameter propagation test.
- [references/02-electric-machine-em-thermal-and-fea-cae.md](./references/02-electric-machine-em-thermal-and-fea-cae.md) — Pyleecan (Windows FEMM vs Elmer/Gmsh), Elmer FEM, CalculiX `.inp` torsion/flange FEA, and visual-vs-simulation separation rules.
- [references/03-web3d-threejs-gltf-meshopt-and-model-viewer.md](./references/03-web3d-threejs-gltf-meshopt-and-model-viewer.md) — Three.js animation choreography, `gltf-transform`/`meshoptimizer` pipeline, and `<model-viewer>` publishing.
- Deep physics monograph: [docs/06-electric-motor-and-driver-physics-research.md](../../docs/06-electric-motor-and-driver-physics-research.md) — Physics inputs for **Pyleecan**, **Elmer FEM**, and **CalculiX** motor/shaft solves (FSCW, Bertotti, NdFeB demag, Kolar DC-link, Si vs eGaN).
- All-in-One Claude 3D Builds-Parity Studio: [gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py](../gait-robot-interactive-simulator/scripts/exoskeleton_3d_builds_studio.py) + [cad_3d_builds_engine.py](../gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py) — Offline shaded 3D CAD, X/Y/Z section-plane slicing, Measure 3D, Change Pins, Parts Tree, Try It Push/E-Stop physics, and 12-file `.STL`/`.3MF`/`.STEP`/`.OBJ`/template/BOM export.

## 4. Executable Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/opensource_cad_cae_web3d_builder.py](./scripts/opensource_cad_cae_web3d_builder.py) | 7-interface interference audit, shaft-diameter propagation test, hollow-shaft analytic pre-check & 9-file multi-tool bundle exporter | `uv run python scripts/opensource_cad_cae_web3d_builder.py --demo` |
| [scripts/opensource_cad_cae_web3d_builder.py](./scripts/opensource_cad_cae_web3d_builder.py) | Export full 9-file CAD/CAE/Web3D workbench bundle | `uv run python scripts/opensource_cad_cae_web3d_builder.py --shaft-od 26 --test-shaft-diameter 30 --out-dir ./cad_workbench` |
| [scripts/test_opensource_cad_cae_web3d.py](./scripts/test_opensource_cad_cae_web3d.py) | Unit tests for baseline fit, shaft mismatch detection, auto-propagate fix, airgap collision, torsion monotonicity & 9-file export | `uv run python -m unittest -v scripts/test_opensource_cad_cae_web3d.py` |

## 5. Hard Engineering & Prototyping Checklist

- [ ] **Missing Dimensions Asked & Assumptions Labeled:** Every placeholder dimension is explicitly flagged in `assumptions`.
- [ ] **Separate Named Parts Preserved:** All 9 motor/actuator parts remain distinct from STEP through GLB and Three.js.
- [ ] **Shaft-Diameter Propagation Verified:** Changing `shaft_od_mm` reliably flags mismatched bores/bearings/flanges and passes again after propagation.
- [ ] **Visual Effects Separated from Simulation Results:** Never present rendered shaders or analytic pre-checks as certified **CalculiX / Elmer / Pyleecan** FEA/EM outputs.
- [ ] **Medical & Regulatory Disclaimer:** Generated CAD/CAE/Web3D artifacts are for **education, research, simulation, and prototyping**—not certified medical or production hardware.
