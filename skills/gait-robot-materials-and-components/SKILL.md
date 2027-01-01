---
name: gait-robot-materials-and-components
description: >-
  Guides break-proof structural material selection (Al 7075-T651, Ti-6Al-4V,
  CFRP T700/T800, 17-4PH H900, CF-PEEK, UL 94 V-0 PC/ABS, ISO 10993 silicone),
  10^7-cycle Modified Goodman fatigue & notch stress sizing, galvanic corrosion
  prevention (CFRP vs aluminum), distal mass minimization (Browning 2007),
  lightweight high-reliability electronic component selection (EPC2302/EPC2218
  eGaN vs Infineon OptiMOS 100V Si MOSFET, AEC-Q100, Rigid-Flex, hollow-shaft
  frameless motors), clean cable-hidden industrial packaging, datasheet
  sourcing (DigiKey, Mouser KR, DeviceMart, Eleparts, Octopart, MISUMI Korea,
  McMaster-Carr, LCSC/JLCPCB), zero-scraping parts search URL generation, and
  upload-ready PCB/mechanical BOM CSV export. Use whenever designing exoskeleton
  frames, choosing materials/bolts/FETs, preventing breakage or bulkiness,
  searching parts across Korea/global vendors, exporting PCB/hardware BOMs, or
  verifying component datasheets.
  KO: 소재 선정, 알루미늄/티타늄/CFRP, 피로 수명, 갈바닉 부식, 부품 소싱.
---

# Gait Robot Materials, Fatigue & Lightweight Clean Components

Materials, structural durability, high-density electronic components, and clean industrial packaging guide completing the **18-skill full-stack suite** alongside [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), [gait-robot-pcb-hardware-design](../gait-robot-pcb-hardware-design/SKILL.md), [gait-robot-electrical-system-harness](../gait-robot-electrical-system-harness/SKILL.md), and [gait-robot-medical-certification](../gait-robot-medical-certification/SKILL.md).

## 1. Part-by-Part Material & Component Selection Matrix

| Robot Subsystem | Avoid (Prototype Anti-Pattern) | Recommended Material / Component | Why It Wins (Strength, Mass & Cleanliness) |
| :--- | :--- | :--- | :--- |
| **Thigh / Shank Main Links** (distal mass critical) | PLA/ABS 3D print, thick Al 6061 bar | **CFRP T700/Epoxy** (quasi-isotropic tube) or **Al 7075-T651** | Highest specific strength & stiffness; cutting shank/ankle mass avoids severe metabolic penalty |
| **High-Stress Joint Housings, Output Shafts & Hard Stops** | Al 6061 soft brackets | **Ti-6Al-4V (Grade 5)** or **17-4PH SS (H900)** | True endurance limit (`500–750 MPa`), slim profile, thread durability |
| **Structural Fasteners / Pins** | A2-70 stainless in shear | **ISO 4762 Grade 12.9** alloy steel or **Ti-6Al-4V** + Nord-Lock / Loctite | Resists cyclic loosening and high-torque stair-climb shear |
| **Outer Industrial Covers** | Standard brittle ABS | **UL 94 V-0 PC/ABS** or **CF-PEEK (30% CF)** | Clean molded look, impact resistance, medical flame retardancy |
| **Skin-Contact Cuffs / Pads** | Consumer neoprene / EVA foam | **Medical platinum silicone, USP Class VI TPU, breathable mesh** | Lightweight, sweat-tolerant, **`ISO 10993-5/-10/-23`** ready |
| **48 V Motor-Driver Power Stage** | Bulky TO-220 Si MOSFET + large heatsink | **EPC2302 (`3×5 mm QFN` eGaN)** or **Infineon OptiMOS 6 100 V (`SuperSO8/TOLT`)** | Tiny annular joint PCB, low loss (`Q_rr = 0` on GaN), minimal heatsink mass |
| **Internal Routing & Sensors** | External zip-tied wire bundles | **Hollow-shaft frameless BLDC** + **through-bore silicone cable** + **Rigid-Flex** foot PCB | Zero snag hazards, clean silhouette, lighter distal harness |

## 2. Five-Step Lightweight, Break-Proof & Clean Hardware Workflow

1. **Compute Bending / Cyclic Load & Distal Mass Budget**
   - Evaluate hollow tube sections under peak stair/walk bending moments, alternating/mean cyclic stress, and notch concentration (`K_f = 1.8` bolted joints).
   - Run `scripts/structural_material_fatigue_optimizer.py` to rank all 8 engineering materials by mass while enforcing **`SF_static ≥ 2.5`** and **`10^7`-cycle Modified Goodman `SF_fatigue ≥ 1.5`**.

2. **Prevent Fatigue Failure & Galvanic Corrosion**
   - Never rely on static yield alone — gait cycles accumulate **`10^6–10^7` loadings**.
   - **Never bolt bare CFRP directly to Aluminum (`|ΔV_SCE| ≈ 1.00 V`).** Insert a **fiberglass (GFRP) barrier ply**, structural epoxy primer, or **Ti-6Al-4V** insert with wet-installed fasteners. Read [01-structural-materials-fatigue-and-galvanic-safety.md](./references/01-structural-materials-fatigue-and-galvanic-safety.md).

3. **Select Compact High-Reliability Power & Sensor Components**
   - Run `scripts/electronic_component_selector.py` to compare **EPC2302 / EPC2218 eGaN** vs **Infineon OptiMOS 6 / TI NexFET 100 V Si** vs legacy TO-220 across conduction, switching, gate-drive, and `Q_rr` reverse-recovery losses, footprint (`mm²`), and heatsink mass.
   - Prefer **AEC-Q100 / AEC-Q200** MCUs, gate drivers, and X7R/C0G MLCCs (`≥ 2×` voltage derating).

4. **Package Cleanly (Zero Exposed Cables)**
   - Route high-flex silicone power & EtherCAT/CAN-FD conductors through **hollow-shaft frameless BLDC** bores, tuck annular driver PCBs behind stators, replace ankle wire headers with **Rigid-Flex PCBs**, and enclose joints inside **`UL 94 V-0` `IP54`** shells. Read [02-lightweight-electronic-components-and-clean-packaging.md](./references/02-lightweight-electronic-components-and-clean-packaging.md).

5. **Verify Datasheets, Search Vendors & Export PCB/Hardware BOMs**
   - Check `Active` lifecycle, hot `R_DS(on)` at `125°C`, MLCC DC-bias loss, `ISO 10993` / `UL 94 V-0` supplier certs, and pin-compatible second sources across **MISUMI Korea, Mouser Korea, DeviceMart, Eleparts, DigiKey Korea, LCSC/JLCPCB, Octopart, McMaster-Carr**. Read [03-datasheet-verification-and-sourcing-hubs.md](./references/03-datasheet-verification-and-sourcing-hubs.md) and [04-korea-sourcing-misumi-mouser-devicemart-eleparts-and-bom.md](./references/04-korea-sourcing-misumi-mouser-devicemart-eleparts-and-bom.md).
   - Run `scripts/parts_search_and_bom_exporter.py` to generate official zero-scraping search URLs and export a 6-file procurement package (`pcb_bom_mouser_kr.csv`, `pcb_bom_kr_devicemart_eleparts.csv`, `pcb_bom_jlcpcb_smt.csv`, `mechanical_bom_misumi_kr.csv`, `master_sourcing_report.json`, `SOURCING_ORDER_GUIDE.md`).

## 3. Reference Index (Progressive Disclosure)

- [references/01-structural-materials-fatigue-and-galvanic-safety.md](./references/01-structural-materials-fatigue-and-galvanic-safety.md) — Verified mechanical/fatigue/SCE properties (`Al 7075`, `Ti-6Al-4V`, `17-4PH`, `CFRP T700`, `CF-PEEK`), galvanic corrosion mitigation, distal mass penalty, and fastener retention.
- [references/02-lightweight-electronic-components-and-clean-packaging.md](./references/02-lightweight-electronic-components-and-clean-packaging.md) — `100 V` eGaN vs OptiMOS Si comparison, AEC-Q100 passives, Rigid-Flex distal PCBs, and hollow-shaft clean industrial packaging.
- [references/03-datasheet-verification-and-sourcing-hubs.md](./references/03-datasheet-verification-and-sourcing-hubs.md) — Official electronic/mechanical sourcing hubs, datasheet derating verification checklist, and second-sourcing rules.
- [references/04-korea-sourcing-misumi-mouser-devicemart-eleparts-and-bom.md](./references/04-korea-sourcing-misumi-mouser-devicemart-eleparts-and-bom.md) — Korea & global distributor split (**MISUMI Korea**, **Mouser KR**, **DeviceMart**, **Eleparts**, **DigiKey KR**, **LCSC/JLCPCB**), zero-scraping search URL templates, clinical CoC traceability gates, and 6-file BOM export schemas.

## 4. Executable Optimization Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/structural_material_fatigue_optimizer.py](./scripts/structural_material_fatigue_optimizer.py) | Hollow-tube static & `10^7`-cycle Goodman fatigue ranker, galvanic corrosion checker (`SCE`), and distal metabolic mass-penalty calculator | `uv run python scripts/structural_material_fatigue_optimizer.py --mass-kg 100 --part-role thigh_link --compare-all` |
| [scripts/electronic_component_selector.py](./scripts/electronic_component_selector.py) | 100 V eGaN vs Si MOSFET loss/area/heatsink trade-off analyzer + clean hollow-shaft component stack & sourcing hub recommender | `uv run python scripts/electronic_component_selector.py --profile complete_sci_12dof --v-bus 48 --i-rms 15 --f-sw-khz 40 --prioritize-weight` |
| [scripts/test_materials_and_components.py](./scripts/test_materials_and_components.py) | Unit tests for PLA failure, CFRP mass advantage, galvanic risk flags, distal penalty ordering, GaN `Q_rr=0` savings, and `V_DS` derating | `uv run python -m unittest -v scripts/test_materials_and_components.py` |
| [scripts/parts_search_and_bom_exporter.py](./scripts/parts_search_and_bom_exporter.py) | Curated 32-part search & official URL generator (MISUMI KR, Mouser KR, DeviceMart, Eleparts, DigiKey KR, LCSC) + 6-file PCB/HW BOM CSV exporter | `uv run python scripts/parts_search_and_bom_exporter.py --export-bom --profile complete_sci_12dof --out-dir ./sourcing_sci_12dof` |
| [scripts/test_parts_search_and_bom.py](./scripts/test_parts_search_and_bom.py) | Unit tests for keyword search, URL encoding, 6× profile scaling (`12dof` vs `2dof`), custom URL lookup, 6-file BOM export, and clinical CoC flags | `uv run python -m unittest -v scripts/test_parts_search_and_bom.py` |

## 5. Break-Proof, Lightweight & Clean Hardware Checklist

- [ ] **Static + Cyclic Fatigue Verified:** `SF_static ≥ 2.5` and `10^7`-cycle Modified Goodman `SF_fatigue ≥ 1.5` (no load-bearing consumer PLA/ABS).
- [ ] **Galvanic Corrosion Mitigated:** No bare CFRP-to-aluminum contact (`GFRP` barrier ply, epoxy primer, or `Ti-6Al-4V` inserts + wet-installed bolts).
- [ ] **Distal Mass Minimized:** Shank/ankle/foot mass prioritized first using CFRP tubes, annular drivers, and Rigid-Flex sensor strips.
- [ ] **Clean Hidden-Cable Packaging:** Hollow-shaft motor/gearbox internal routing, `UL 94 V-0` covers, `IP42–IP54` sealing, and `ISO 10993` cuffs.
- [ ] **Datasheets Verified:** All active components confirmed `Active`, derated (`V_DS ≥ 1.5× V_clamp`, hot `R_DS(on)`), and backed by supplier certificates.
- [ ] **Engineering Disclaimer:** Analytical pre-FEA screening aids only — production exoskeleton hardware requires full B-Rep nonlinear/fatigue FEA, material mill certifications, coupon testing, and accredited `IEC 80601-2-78` / `IEC 60601-1` / `ISO 10993` testing prior to human wear.
