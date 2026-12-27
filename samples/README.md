# Reference Robot Samples (`samples/`)

Complete, CI-verified reference outputs generated with the **Gait Robotics Full-Stack Suite (`v1.49.0`)** — covering mechanical B-Rep CAD (`.step`/`.stl`/`.3mf`/`.dxf`), ISO 2D drawing packs, KiCad 10 PCBs & turnkey fabrication Gerbers, electrical harness nailboards & BOMs, ISO 13485 modular assembly guides, firmware/ROS 2 control software, interactive HTML cutaways & simulators, and fresh `v1.49.0` **Master Orchestrator / ASME V&V 40** release dossiers.

이 디렉터리는 본 **28종 풀스택 스킬 스위트(`v1.49.0`)** 로 실제 생성·검증한 두 가지 보행로봇의 실물 엔지니어링 패키지 전체를 담고 있습니다. (기존 `assets/`의 렌더링 GIF/PNG 및 `docs/` 명세서 외에 실제 발주·시뮬레이션·개발에 쓰이는 CAD/PCB/Gerber/펌웨어/하네스/조립가이드/릴리스 도시에가 모두 포함됩니다.)

---

## 1. [`exo-12dof-sci-rehab/`](./exo-12dof-sci-rehab/) — `EXO-12DOF` Complete SCI Hospital Rehab Exoskeleton

- **Target Patient / Load:** Complete SCI (`ASIA A/B`), up to `100 kg` patient + `35.3 kg` Rev 6.1 exoskeleton (`12-DOF`, `48 V 15S4P LiFePO4`, `17 PCBs` across `5` unique board designs)
- **Fresh `v1.49.0` Orchestrator Gate:** `21/21` stages PASS · `10/10` consistency gates · `16/16` ASME V&V 40 corners · `103` hashed artifacts

| Category | Path | Highlights |
| :--- | :--- | :--- |
| Overview & Reports | [`README.md`](./exo-12dof-sci-rehab/README.md) · [`reports/`](./exo-12dof-sci-rehab/reports/) | Biomechanics, structural fatigue, FOC/MuJoCo & medical cert gap audits |
| Release Dossier (`v1.49.0`) | [`ORCHESTRATION_SUMMARY.md`](./exo-12dof-sci-rehab/release_dossier/ORCHESTRATION_SUMMARY.md) · [`PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`](./exo-12dof-sci-rehab/release_dossier/PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md) | `robot_ssot_manifest.json`, `asme_vv40_16corner_report.json`, HIL bench & stage outputs |
| Mechanical CAD (B-Rep) | [`CAD_DESIGN_SPECIFICATION.ko.md`](./exo-12dof-sci-rehab/hardware/master_assembly_cad/CAD_DESIGN_SPECIFICATION.ko.md) · [`brep_assemblies/`](./exo-12dof-sci-rehab/hardware/brep_assemblies/) · [`print_3dp_all_parts/`](./exo-12dof-sci-rehab/hardware/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md) | `ASM-100..500` `.step`/`.stl`, redesigned IP54 `USB-C/microSD` door + `58.4 V` dock + louvers + dual `TMP117` probes, **120 unique / 125 watertight 3DP STLs (`22` `.3MF` plates, `241` COTS excluded)** |
| ISO Drawings & Covers | [`Exo12DOF_ISO_Drawing_Pack.pdf`](./exo-12dof-sci-rehab/hardware/drawings/Exo12DOF_ISO_Drawing_Pack.pdf) · [`EXO_FAB01`](./exo-12dof-sci-rehab/hardware/drawings/EXO_FAB01_Pelvis_QDD_Parts.png) · [`EXO_FAB02`](./exo-12dof-sci-rehab/hardware/drawings/EXO_FAB02_Leg_Frame_Parts.png) · [`EXO_FAB03`](./exo-12dof-sci-rehab/hardware/drawings/EXO_FAB03_Foot_Cuff_Mold_Parts.png) · [`EXO_Motor_Frame_Coupling_Loctite`](./exo-12dof-sci-rehab/hardware/drawings/EXO_Motor_Frame_Coupling_Loctite.png) · [`EXO_Sheet3_Legs`](./exo-12dof-sci-rehab/hardware/drawings/EXO_Sheet3_Legs_ASM300_400.png) | Sheets 1–8 + **18 individual part fabrication sheets**, **motor↔frame coupling + Loctite chart**, **Rev 4.0 leg assembly**, modular assembly & nailboard |
| Assembly Guide & LEGO Manuals | [`ASSEMBLY_GUIDE.ko.md`](./exo-12dof-sci-rehab/hardware/assembly_guide/ASSEMBLY_GUIDE.ko.md) · [**Hybrid PDF**](./exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Hybrid.pdf) · [**Pure Eng PDF**](./exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Engineering.pdf) · [**HTML Flipbook**](./exo-12dof-sci-rehab/hardware/assembly_guide/EXO12DOF_LEGO_Manual_Flipbook.html) | 0→Finish 14-step/9-bag LEGO booklets (1:1 bolt gauge, real Blender 3D CAD steps, KiCad insets, Dual-Mode HMI priority) + ISO 13485 WI |
| KiCad 10 PCBs & Gerbers | [`eda_kicad_pro/`](./exo-12dof-sci-rehab/hardware/eda_kicad_pro/) · [`fab_release/`](./exo-12dof-sci-rehab/hardware/fab_release/) | **Rev 4.1 Power-Parity Verified (`902 FPs` total, `41/41` outward):** `PelvicHub-8L` (`187 FPs`, `15A` hub + `J_CRUTCH 5V`), `JointRing-6L` (`117 FPs`, `+J_PWR_48V 24A`), `FootGRF-4L` (`90 FPs`, `48V→5.48V` local buck + `U_3V3`), `Exo-BMS-Charger-4L` (`137 FPs`), `CrutchUI-2L` (`54 FPs`, dual-mode) — **`0/0 DRC`** |
| Electrical & Harness | [`electrical/`](./exo-12dof-sci-rehab/hardware/electrical/) · [`electrical_harness/`](./exo-12dof-sci-rehab/hardware/electrical_harness/) · [`EXO_System_Power_Tree`](./exo-12dof-sci-rehab/hardware/electrical_harness/EXO_System_Power_Tree_Voltage_Flow.png) · [`EXO_3D_Cable_Map`](./exo-12dof-sci-rehab/hardware/electrical_harness/EXO_Robot_3D_Voltage_Current_Cable_Map.png) · [`mechanical_ordering_bom.csv`](./exo-12dof-sci-rehab/hardware/mechanical_ordering_bom.csv) | `48 V 15S4P` BMS, **8-rail voltage/power tree**, **real 3D B-Rep overlay voltage/current/cable map (`EXO-PWR-ROUTE-002`)**, AWG cutlists, connectors & E-Stop/STO |
| Interactive Cutaway | [`exo12dof_qdd_cutaway.html`](./exo-12dof-sci-rehab/hardware/illustrate/exo12dof_qdd_cutaway.html) | Standalone offline HTML exploded/cutaway viewer |
| Control Software & ROS 2 | [`software/README.md`](./exo-12dof-sci-rehab/software/README.md) · [`models/`](./exo-12dof-sci-rehab/models/) | Zero-heap C++20/C99, ROS 2 `ros2_control`, URDF/MJCF, slope/stairs models |
| Simulation, Telemetry & Thermal | [`sim/gait_simulator.html`](./exo-12dof-sci-rehab/sim/gait_simulator.html) · [**`unified_control_room_monitor.html`**](./exo-12dof-sci-rehab/sim/unified_control_room_monitor.html) · [`gait_telemetry_hub.h`](./exo-12dof-sci-rehab/software/gait_telemetry_hub.h) · [`thermal/`](./exo-12dof-sci-rehab/thermal/) | Offline HTML5 sim, **4-tier zero-halt mission-control monitor (`docs/27`)**, C99 header (`clang -Werror`), 6-scenario Cauer RC thermal sim |

---

## 2. [`gaitlite-w1-daily-wearable/`](./gaitlite-w1-daily-wearable/) — `GaitLite-W1` Lightweight Daily Wearable Hip Robot (`< 3 kg`)

- **Target User / Form Factor:** Daily community walking assistance, `2.44 kg` non-weight-bearing hip exoskeleton (`2-DOF` QDD, `6S` Li-ion Smart BMS, BLE 6.0, injection-mold & 3D-print ready)
- **Fresh `v1.49.0` Orchestrator Gate:** `23/23` stages PASS · `10/10` consistency gates · `16/16` ASME V&V 40 corners · `104` hashed artifacts

| Category | Path | Highlights |
| :--- | :--- | :--- |
| Design Spec | [`GAITLITE_W1_DESIGN_SPEC.ko.md`](./gaitlite-w1-daily-wearable/GAITLITE_W1_DESIGN_SPEC.ko.md) | Full mechanical, belt-sizing, drivetrain, thermal & UX design spec |
| Release Dossier (`v1.49.0`) | [`ORCHESTRATION_SUMMARY.md`](./gaitlite-w1-daily-wearable/release_dossier/ORCHESTRATION_SUMMARY.md) · [`PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`](./gaitlite-w1-daily-wearable/release_dossier/PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md) | `robot_ssot_manifest.json`, `asme_vv40_16corner_report.json`, HIL bench & stage outputs |
| Mechanical CAD, Mold & 3DP | [`gaitlite_w1_complete.step`](./gaitlite-w1-daily-wearable/cad/gaitlite_w1_complete.step) · [`MOLD_AND_3DP_MANUFACTURING_GUIDE.ko.md`](./gaitlite-w1-daily-wearable/cad/MOLD_AND_3DP_MANUFACTURING_GUIDE.ko.md) · [`print_3dp_all_parts/`](./gaitlite-w1-daily-wearable/cad/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md) | Complete `.step`/`.stl`, single-piece `234×92×36 mm` `LW_104` case + `LW_110B` IP54 flap + `LW_101B` `TMP117` probe, **81 unique / 81 watertight 3DP STLs (`7` `.3MF` plates, `114` COTS excluded)**, `dxf/` |
| ISO Drawings | [`GaitLite_W1_ISO_Drawing_Pack.pdf`](./gaitlite-w1-daily-wearable/cad/drawings/GaitLite_W1_ISO_Drawing_Pack.pdf) · [`GW1_FAB01`](./gaitlite-w1-daily-wearable/cad/drawings/GW1_FAB01_Spine_Wings_QDD_Parts.png) · [`GW1_FAB02`](./gaitlite-w1-daily-wearable/cad/drawings/GW1_FAB02_Leg_Arm_Mold_Parts.png) · [`GW1_Motor_Frame_Coupling_Loctite`](./gaitlite-w1-daily-wearable/cad/drawings/GW1_Motor_Frame_Coupling_Loctite.png) · [`GW1_Sheet8_Leg_Frame`](./gaitlite-w1-daily-wearable/cad/drawings/GW1_Sheet8_Leg_Frame_Assembly.png) | Sheets 1–7 + **12 individual part fabrication sheets**, **motor↔frame coupling + Loctite chart**, **Rev 4.0 leg assembly**, modular assembly & nailboard |
| Assembly Guide & LEGO Manuals | [`ASSEMBLY_GUIDE.ko.md`](./gaitlite-w1-daily-wearable/cad/assembly_guide/ASSEMBLY_GUIDE.ko.md) · [**Hybrid PDF**](./gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Hybrid.pdf) · [**Pure Eng PDF**](./gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Engineering.pdf) · [**HTML Flipbook**](./gaitlite-w1-daily-wearable/cad/assembly_guide/GaitLite_W1_LEGO_Manual_Flipbook.html) | 0→Finish 12-step/8-bag LEGO booklets (1:1 bolt gauge, real Blender 3D CAD steps, KiCad insets) + ISO 13485 WI |
| KiCad 10 PCBs & Gerbers | [`pcb_driver/`](./gaitlite-w1-daily-wearable/pcb_driver/) · [`fab_release/`](./gaitlite-w1-daily-wearable/fab_release/) | `gaitlite_4l_mainboard` (`134×66 mm`, `262 FPs`: 3D `USB-C PD 65W`, `microSD` primary + `DNP` `NAND/FRAM`, `RT_FET_L/R` + `J_STATOR_NTC` + `TMP117`, `21.6 V Phoenix 2P`, `11/11` outward, `0/0 DRC`), `gaitlite_bms_6s_4l` (`5/5` outward, `0/0 DRC`), [Mating Cable BOM (`docs/26`)](../docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md), Gerbers, SPICE `.cir`, BOM |
| Electrical, Harness & BLE | [`electrical/`](./gaitlite-w1-daily-wearable/electrical/) · [`electrical_harness/`](./gaitlite-w1-daily-wearable/electrical_harness/) · [`GW1_System_Power_Tree`](./gaitlite-w1-daily-wearable/electrical_harness/GW1_System_Power_Tree_Voltage_Flow.png) · [`GW1_3D_Cable_Map`](./gaitlite-w1-daily-wearable/electrical_harness/GW1_Robot_3D_Voltage_Current_Cable_Map.png) · [`wireless_ble/`](./gaitlite-w1-daily-wearable/wireless_ble/) | `6S` BMS spec, **6-rail voltage/power tree**, **real 3D B-Rep overlay voltage/current/cable map (`GW1-PWR-ROUTE-002`)**, harness cutlists, BLE GATT profile & safety bridge |
| Interactive Cutaway | [`gaitlite_w1_cutaway.html`](./gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html) | Standalone offline HTML exploded/cutaway viewer |
| Firmware & Control | [`firmware_control/README.md`](./gaitlite-w1-daily-wearable/firmware_control/README.md) · [`control/`](./gaitlite-w1-daily-wearable/control/) · [`drivetrain/`](./gaitlite-w1-daily-wearable/drivetrain/) | C++20/C99 verification sources, Python controller, actuator sizing & fatigue reports |

---

## Curation Policy / 정리 기준

To keep the Git repository fast, clean, and well under GitHub file-size limits (largest single file in `samples/` is `gaitlite_w1_complete.step` at `~13.8 MB`; **zero** files ≥ `20 MB`):

- **Included:** Exact OpenCASCADE B-Rep `.step` assemblies & cable harnesses, complete module `.stl`/`.3mf`/`.dxf`, ISO PDF/SVG drawing packs, final KiCad 10 `.kicad_pcb`/`.kicad_sch` + Gerbers + BOM + DRC/ERC, firmware/ROS 2 source code, HTML cutaways/simulators, assembly guides, and fresh `v1.49.0` orchestrator release dossiers.
- **Excluded (regenerable or superseded):** Un-decimated harness tessellations (`exo12dof_cable_harness.stl` `85.8 MB`, `gaitlite_w1_cable_harness.stl` `11.0 MB`), 300+ un-merged `*_solid_*.stl` shard files, superseded `eda_pro_v3/` & `eda_gait_v4/` directories, `*_unrouted.kicad_*` pre-route intermediates, duplicate `renders/` & `sch_svgs/` already showcased in [`../assets/`](../assets/), nested `.history/`/`.git/`, `__pycache__/`, and compiled local macOS binaries.
- **Path & Hash Hygiene:** All hardcoded local machine paths were replaced with repository-relative paths, and `artifacts_sha256` inside both `release_dossier/robot_ssot_manifest.json` files were updated to match the sanitized files.

<p align="center">
  <img src="../assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png" alt="EXO-12DOF and GaitLite-W1 Redesigned Backpack and Waist Cases (Real 3D B-Rep)" width="880" />
</p>
