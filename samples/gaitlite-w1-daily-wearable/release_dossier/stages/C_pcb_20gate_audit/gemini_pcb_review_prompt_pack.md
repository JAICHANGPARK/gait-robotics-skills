# Gemini Multimodal PCB & Datasheet Review Prompt Pack (v1.32.0)

Attach **PDF datasheets + exported schematics/netlist + Gerber images/layer SVGs + BOM/CPL** to a **fresh Gemini Neon/Carbon/Helium session** (no prior author reasoning):

```text
Perform an independent multimodal hardware design review for: GaitExo-PelvicHub-8L, GaitExo-JointRing-6L, GaitExo-FootGRF-4L, GaitExo-CrutchUI-2L.
Cross-check ONLY against the attached PDF datasheets, Gerber renders, and BOM/CPL:
1. [Builds] Verify every internal plane layer (In1.Cu/In2.Cu/...) has real filled copper — NOT 0.0% empty Gerber.
2. [Builds] Verify all fine-pitch QFN/LQFP (0.4-0.5 mm) pins have completed escape traces/vias (0 airwires).
3. [Fits] Verify EVERY FFC/FPC ribbon connector matches cable contact side (top vs bottom contact!) and Pin-1 polarity.
4. [Fits] Verify M3 5 mm hex standoff corner radius (>= 2.89 mm) and MLCC edge clearance (>= 2.5 mm).
5. [Works] Check shared analog mux/reference pins that could shift over-temp/STO/OVP thresholds; check total populated + DNP C_out <= datasheet C_out_max.
6. [Works] Check HS/LS half-bridge loop inductance, MOSFET V_DS >= 1.5x V_clamp, and IEC 60601-1 2xMOPP slot continuity.
7. [Craft] Flag unintended non-VIPPO via-in-pad, sharp 90-deg corners, THT-SMT < 1 mm rework spacing, and any unauthorized DRC rule/pad changes.
Return a table with columns: [Severity | Pillar | RefDes/Layer | Datasheet Limit | Observed | Exact Fix].
```
