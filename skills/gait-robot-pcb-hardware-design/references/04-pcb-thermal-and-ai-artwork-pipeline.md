# PCB Transient Thermal Management & AI-Assisted Artwork Pipeline

Modern gait-rehabilitation exoskeletons combine high-current BLDC motor drivers (`10–50 A`), tight annular packaging, and prolonged skin contact against the patient's limbs. This reference synthesizes **2025–2026 industry practices** for **transient electro-thermal simulation** and **AI-assisted PCB layout**.

## 1. Transient Electro-Thermal Management

### 1.1 MOSFET Losses & Temperature-Dependent `R_DS(on)(T_j)`
Silicon MOSFET resistance rises positively with junction temperature (`α ≈ +0.0055 /°C` for typical trench MOSFETs):
```text
R_DS(on)(T_j) = R_DS(on)(25°C) · (1 + α · (T_j - 25°C))
P_cond(T_j)   = D_eff · I_rms² · R_DS(on)(T_j)
P_sw          = 0.5 · V_bus · I_phase · (t_r + t_f) · f_sw
```
If cooling is inadequate, rising `T_j` increases `P_cond`, creating positive feedback (**thermal runaway**). Always simulate **coupled** electro-thermal behavior across burst stair climbs and locked-rotor stalls rather than relying on static 25°C numbers.

### 1.2 IPC-2152 vs IPC-2221 & Heavy Copper Planes
- Legacy **IPC-2221** sizing ignores multi-layer copper plane spreading and board thickness.
- **IPC-2152** accounts for internal/ground plane heat spreading and FR-4 thickness, allowing narrower high-current routing (~`0.70–0.78×` legacy width for `2–3 oz` plane-assisted boards) while remaining thermally conservative.
- For phase currents `> 10 A` or trace widths `> 8 mm`, replace single tracks with **stitched copper pours or soldered copper busbars**.

### 1.3 Thermal Via Matrix (Vertical Heat Conduction)
- Place an array of **0.30–0.40 mm** drill thermal vias (`25 µm` plated Cu barrel) directly beneath exposed PQFN/LFPAK/D2PAK thermal pads at **1.0–1.2 mm pitch**.
- Use **tented, plugged, or VIPPO (via-in-pad plated over)** processing to prevent solder wicking and voids during reflow.

### 1.4 Foster vs Cauer RC Thermal Networks
- **Foster (curve-fit):** Derived directly from datasheet `Z_θJC(t)` curves; fast in SPICE, but internal nodes are mathematical (not physical layers).
- **Cauer (physical ladder):** Alternating `R_th–C_th` stages mapping directly to **Silicon Die → Case/Leadframe → Solder & Thermal Vias → PCB Plane → Housing/Skin → Ambient**. Lets you swap copper weight, via count, or heatsink resistance directly.

### 1.5 IEC 60601-1 (Clause 11, Table 24) Wearable Skin-Contact Limits
| Skin Surface Temp `T_skin` | Compliance Status | Required Engineering Action |
| :---: | :--- | :--- |
| **`≤ 41°C`** | Ideal Target | No special thermal disclosure required |
| **`> 41°C` to `≤ 43°C`** | Disclosure Required | Document clinical justification in **ISO 14971 RMF** and disclose max temperature in **IFU** |
| **`> 43°C`** (prolonged wear) | Fail (burn risk) | Add insulation, thermal pad/heatsink, or **software thermal throttling** before skin reaches `41°C` |

---

## 2. AI-Assisted PCB Artwork & Automated Layout Toolchain (2025–2026)

| Tool / Platform | Core Approach | Strengths | Power / Medical Electronics Guardrail |
| :--- | :--- | :--- | :--- |
| **Quilter** | Physics-driven RL placement + routing | Accepts KiCad/Altium schematics; generates multiple full layout candidates in hours | Best inside **`≤ 48 V / ≤ 10 A`, `≤ 6 GHz`** — lock high-current power loops first |
| **Flux.ai** | Collaborative cloud ECAD + AI copilot | Real-time interactive placement/wiring chat and rapid team reviews | Verify IPC-2152 pours & `2×MOPP` creepage manually |
| **DeepPCB** | RL autorouter (pre-placed boards) | Dense routing while leaving engineer-locked critical nets untouched | Pre-place switching loops, caps, Kelvin shunts & thermal vias manually |
| **JITX / atopile** | Hardware-as-Code (DSL / Python) | Git-diffable schematics/constraints, parametric module reuse | Pairs well with AI coding agents + KiCad 9 |
| **KiCad 9 IPC API** | Native `protobuf` + `pynng` API | Replaces brittle SWIG `pcbnew`; lets scripts/agents drive KiCad safely | Use as final **open-source sign-off & Gerber hub** |
| **OpenPE** ([Open-Power-Electronics/OpenPE](https://github.com/Open-Power-Electronics/OpenPE)) | AI-native **KiCad 10** power-electronics workbench bundling **`ngspice`**, **`Pulsim`**, **`Gmsh`/`Elmer` FEM**, and **`Open CASCADE`** | Unified BLDC switching transients, layout parasitics, steady-state thermal, DC drop & EMC checks with Antigravity / Claude / Codex | Ideal pre-sign-off multi-physics check; still close production/medical boards with native KiCad DRC and lab thermal/EMI measurements |
| **Backplane Works** ([backplaneworks.com](https://backplaneworks.com/), MIT) | Local-first Rust hub (`backplane-hub`) + KiCad IPC-API fork + FreeCAD/SolidCraft MCAD | Git-versioned multi-agent hardware workspace (Claude Code / Codex) keeping schematics/PCBs human-editable in KiCad | Feed this suite's physics, connector derating, `2×MOPP`, and DRC rules as guardrails to agents running inside Backplane |
| **Specctra DSN → FreeRouting → `.ses`** | Open-source autorouter pipeline | Zero-license automated routing pass back into KiCad | Always pass `--router.autorouter.ignore_net_classes=Power_Bus_Phase,PGND,Patient_TypeBF_Iso` |

### Mandatory Hybrid Rule for Gait-Robot Motor-Driver PCBs
**NEVER** ask a generic AI layout engine or autorouter to freely place/route:
1. **High-`di/dt` switching loops** (DC-link ceramic cap → HS/LS MOSFET → GND return, keep loop `≤ 6 mm`).
2. **4-wire Kelvin current-sense pairs** (symmetric differential pair from inner shunt pads to INA, match `≤ 0.5 mm`).
3. **Thermal via matrices & heavy copper pours** (locked beneath MOSFET exposed pads).
4. **IEC 60601-1 `2×MOPP` isolation barriers & milled slots** (`1.5 mm` air-slot keepout on Type-BF sEMG AFEs).

Lock those zones manually (or via `atopile` / KiCad 9 IPC API constraints), delegate low-voltage digital/SPI/encoder/status nets to **Quilter / DeepPCB / FreeRouting**, then perform final **KiCad DRC + Cauer thermal + Ngspice** sign-off.
