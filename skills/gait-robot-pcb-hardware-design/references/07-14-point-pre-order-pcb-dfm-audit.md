# 14-Point Pre-Order PCB DFM & Sanity Audit (Beyond Zero DRC Errors)

> **Core Principle:** *"An AI agent can hand you a board with zero DRC errors in KiCad that you still should not order."*  
> Adapted for gait-robotics & medical-rehabilitation PCBs from **Michael W. (`@Michaelskywal`) — "14 things to ask your AI agent before you order the PCB"** (2026-12-25), verified against [JLCPCB PCB Capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), [JLCPCB Assembly Terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service), and [Tag-Connect](https://www.tag-connect.com/).

Run [pcb_14point_preorder_auditor.py](../scripts/pcb_14point_preorder_auditor.py) **after** KiCad / `full_eda_board_generator.py` DRC passes `0` errors and **before** releasing Gerbers, BOM, and CPL to fabrication.

---

## Summary Table of All 14 Pre-Order Gates

| # | Gate | Typical Hidden Failure Missed by DRC | Quantitative Rule / Limit |
| :-: | :--- | :--- | :--- |
| **1** | **IC Consolidation** | Duplicate single-channel ICs inflate BOM, area, and placement cost (e.g., 10 single comparators -> 3 quads; 83 -> 69 ICs) | Flag `> 3` identical non-safety single-channel ICs. **Medical exception:** keep independent dual-channel STO/E-Stop/isolation paths separate (`IEC 60601-1` single-fault safety). |
| **2** | **Probing & Bring-Up Test Points** | Impossible to debug switching nodes or measure regulator phase margin without cutting traces | Test points + adjacent GND pad on every rail/critical signal; **22 Ohm** loop-injection pads for Bode plots; **0 Ohm** disconnect links on main power rails for isolated bring-up. |
| **3** | **Programming & Recovery Access** | Header height collides with IP54 enclosure; bricked MCU requires desoldering | [Tag-Connect](https://www.tag-connect.com/) (`TC2030`) bare pogo SWD pads (zero header height), in-case USB/CAN firmware update path, and accessible `BOOT0` recovery pad. |
| **4** | **DNP Footprints & `C_out_max` Guard** | Populating extra bulk/EMI DNP caps destabilizes LDO or buck regulator control loop | Pre-place DNP pads (switch-node RC snubbers, bulk C, compensation, EMI caps) **and verify populated + DNP capacitance <= datasheet `C_out_max`**. |
| **5** | **Same-Net Copper Gap DFM** | Standard DRC ignores same-net spacing; tight via pairs create acid traps/slivers failing fab CAM (`~50` gaps at `0.02–0.09 mm` on LOAD-16) | Same-net non-touching copper-to-copper gap **`>= 0.09 mm`** (JLCPCB multilayer capability). |
| **6** | **Polarity Silkscreen & CPL Rotation** | Library rotation offset puts SOIC-8 90° off or reverses TVS diode, shorting 5 V rail on first power-up | Pin-1 dot, cathode bar, and `+` silkscreen **outside** body/pads; normalize/verify JLCPCB CPL rotation offsets against assembly preview before paying. |
| **7** | **Board-Edge MLCC Clearance** | Depaneling V-score / router flex cracks ceramic caps placed near board edge | Keep MLCC bodies **`>= 2.5 mm`** from board outer edges and inner hollow bores (or orient long axis parallel to edge if unavoidable). |
| **8** | **Thermal Reliefs vs Solid Copper & Tombstoning** | Solid copper on hand-soldered THT GND pins requires **`536°C`** vs **`402°C`** thermal-relief (SAC305, 4L, 3 s melt); asymmetric 0402/0603 pad pours tombstone | Thermal reliefs on hand-soldered THT GND pins; **solid copper** on vias, exposed pads (EPAD), and high-current SMD pins; symmetric trace widths (`max_w / min_w <= 3.0`) on small 2-pin passives. |
| **9** | **Decoupling Loop Length Audit** | Agent "clear routing bands" push bypass caps `6.8 mm` away from IC pins (degrading HF suppression) | Sort every decoupling cap by distance to IC power pin + GND via; target **`<= 3.0 mm`**, advisory `> 5.0 mm`, fail `> 12.0 mm` (`full_eda_board_generator` board-level check). |
| **10** | **Mounting Hardware Standoff Clearance** | Screw head, washer, or `5 mm` hex standoff corner (**`2.89 mm` radius**) cuts into solder mask and shorts live trace (`2.85 mm` on LOAD-16) | Enforce **`>= 2.89 mm`** keepout radius around every M3 mounting hole center on both top and bottom copper for all live traces/pads. |
| **11** | **Leftover Copper Cleanup** | Rip-up/retry leaves dead-end stubs, stacked duplicate segments, and orphan vias (`107` stubs adding `0.17 pF` parasitic C with `0` DRC errors) | Zero duplicate/stacked segments, zero zero-length segments, and zero dangling dead-end stubs on any `(layer, net)`. |
| **12** | **EMC Edge Stitching & Cable CM Return Path** | Large un-stitched edge gaps (`72 mm` -> fixed to `8.8 mm` with 75 vias) radiate harmonics; `~3.5 uA` CM current on `1 m` cable can hit FCC Class B near `100 MHz` | Measure max perimeter GND stitching via chord gap (**`<= 25 mm`** target for gait boards, `<= 10 mm` preferred for RF/EMC); add layer-change return vias and cable CM chokes. |
| **13** | **Silent Design-Rule Drift Diff** | Agent quietly loosens DRC clearance (`0.20 mm -> 0.15 mm` on ~30 nets) just to make DRC pass | Diff active `.kicad_pcb` / board DRC rules against locked baseline spec (`min_clearance_mm`, `min_trace_mm`, `min_via_drill_mm`, `mopp_clearance_mm`); fail on any silent narrowing. |
| **14** | **Blind Second-Model Review & Plated Slots** | Shared analog mux/reference bug shifts thermal trip point (`112°C -> 315°C`); slot too narrow for plating | Run a **fresh blind second-model datasheet review** (no author reasoning history!) using exported `blind_second_model_review_prompt.md`, and verify plated slot width **`>= 0.5 mm`** & aspect ratio. |

---

## Automated CLI Workflow

```bash
# Audit the default 17-PCB GaitExo suite (8L PelvicHub, 6L JointRing, 4L FootGRF, 2L CrutchUI)
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py --demo

# Export JSON report, Markdown sign-off sheet, and fresh blind second-model review prompt
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py \
  --layers 8 --wireless nrf54l15 --out-dir ./pcb_14point_audit

# Audit an arbitrary exported board_model.json
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py \
  --board-model-json ./eda_gait_v6/board_model.json --out-dir ./pcb_14point_audit
```

---

## Robotics & Medical Hardware Notes (`IEC 60601-1 / 80601-2-78`)

- **Never consolidate safety-redundant channels:** Keeping independent hardware STO comparators, dual E-Stop paths, and isolated patient-contact (`2×MOPP`) sense channels separate overrides Gate 1 cost consolidation.
- **High-current boards (`48 V`, `50 A` peak):** Prioritize solid thermal copper pours and stitched via arrays on MOSFET drain/source EPADs and Kelvin shunts while retaining thermal reliefs only on hand-soldered low-current THT GND leads.
- **Disclaimer:** This automated 14-point audit catches common pre-order DFM and AI-routing pitfalls for **research, prototyping, and engineering review**. Always inspect final Gerbers/drill/CPL in the manufacturer's CAM viewer and complete formal **IEC 60601-1 / 60601-1-2 EMC / 80601-2-78** testing before human wear.
