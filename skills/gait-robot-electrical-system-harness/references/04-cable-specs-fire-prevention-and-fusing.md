# Cable Specs, Short-Circuit `I²t` Protection & Electrical Fire Prevention

High-power exoskeletons (`20–60 A` peak on `48 V` buses) experience repeated joint flexing, regenerative voltage spikes, and massive DC-Link inrush currents. Selecting the wrong cable insulation, omitting branch fuses, or ignoring crimp contact resistance causes **melted insulation, board burnout, and electrical fire**.

---

## 1. Cable Specification Matrix (Never Use Standard `80°C PVC` on Moving High-Power Joints)

| Cable Spec | Temp Rating | Construction / Key Property | Onderdonk `k` | Best Exoskeleton Use |
| :--- | :---: | :--- | :---: | :--- |
| **`UL 3135 / UL 3239` Silicone** | **`200°C`** | Ultra-fine tinned copper strands (`0.05–0.08 mm`), extreme flex life | `165` | High-current main trunk & moving hip/knee/ankle power — **wrap with `UL 94 V-0` PET braided sleeve** against cuts/abrasion |
| **`UL 1332` PTFE (Teflon)** | **`200°C`** | Thin outer diameter, high chemical/heat/abrasion resistance | `165` | Tight fixed internal wiring inside actuator housings & pelvic bay |
| **`XLPE / FLRY` (Automotive)** | `125°C` | Cross-linked polyethylene, oil/sweat resistant, cost-effective | `143` | Fixed low-flex battery/backplane power runs |
| **`PUR` Drag-Chain Shielded TP** (`igus chainflex`, `VW-1`) | `80–90°C` | Torsion/flex-rated (`10^6+` cycles), `360°` braided EMI shield | `143` | **EtherCAT / CAN-FD / encoder** cables crossing moving joints |
| **Standard `80°C PVC`** *(Anti-pattern)* | `80°C` | Hardens, cracks, breaks strands on flex → local arc/fire | `115` | **Avoid on moving or high-power (`≥ 10 A`) exoskeleton runs** |

---

## 2. Why `48 V` Slashes Cable Fire Risk vs. `24 V`

For the same **`1,000 W`** peak load:
- At **`24 V`:** `I = 41.7 A` → heavy `AWG 10–8` cable, **`4×` higher** $I^2 R$ heating!
- At **`48 V` (< `60 V` DC SELV):** `I = 20.8 A` → slimmer `AWG 14–12` cable, **`75%` lower copper heating**, and much lower distal mass penalty.

---

## 3. Adiabatic Short-Circuit Protection (`I²t`, IEC 60364 / Onderdonk)

Every cable has a maximum short-circuit thermal limit before its insulation melts or ignites:

$$I^2 t_{\text{wire,max}} = (k \cdot A_{\text{mm}^2})^2$$

- **Place the main battery fuse within `≤ 5 cm` of the battery pack `+` terminal** (before any chassis edge).
- **The Branch-Wire Fire Trap:** Placing an `AWG 18` (`10 A` chassis) branch wire directly behind a `50 A` main fuse guarantees that **during a branch short circuit, the `AWG 18` wire glows red-hot and ignites before the `50 A` fuse ever clears.**
- **Mandatory Coordination Rule:** Every step-down in wire gauge requires a **local branch fuse or electronic fuse (eFuse)** satisfying:
  1. $I_{\text{fuse}} \le 1.25 \times I_{\text{wire,derated}}$ (continuous thermal protection)
  2. $I^2 t_{\text{fuse,clear}} < I^2 t_{\text{wire,max}}$ (short-circuit adiabatic protection)

---

## 4. DC-Link Pre-Charge Inrush Protection

Connecting a `48 V` battery directly to `12×` BLDC drivers (`2,000–5,000 µF` total DC-Link capacitance) across `~0.06 Ω` loop resistance drives **`~800 A` instantaneous inrush current** — welding relay/connector contacts and destroying BMS MOSFETs.

- **Pre-Charge Resistor Sizing:** Use `R_pre = 10–50 Ω` (pulse-rated wirewound or thick-film) bypassed by a main relay/back-to-back MOSFET once `V_bus ≥ 0.90 × V_bat`:
  - Peak inrush: $I_{\text{inrush}} = V_{\text{bus}} / R_{\text{pre}} \le 10\text{ A}$ (typically `1–5 A`)
  - Settle time: $5 \cdot R_{\text{pre}} \cdot C_{\text{total}} \le 500\text{ ms}$
  - Pulse energy: $E = \frac{1}{2} C_{\text{total}} V_{\text{bus}}^2$

---

## 5. Connector Crimp Contact Resistance & Overvoltage Protection

- **Bad Crimp Fire Hazard:** At `40 A`, a healthy `XT60`/`XT90`/`Anderson` crimp (`~0.8 mΩ`) dissipates **`1.28 W`**. A poorly crimped/oxidized pin (`20 mΩ`) dissipates **`32 W` at a single plastic pin** — melting the housing into a dead short! Always rate connectors **`≥ 1.25–1.5×` continuous current**, use calibrated ratchet crimpers, and inspect at full load with a thermal camera.
- **Regen Overvoltage & TVS/OVP:** Stair descent and E-Stop turn motors into generators. Pair an **active brake chopper (`V_clamp = 56 V` on `48 V` bus)** with **bidirectional TVS diodes** and **hardware OVP** so bus surges cannot reach `70–90 V` and destroy MOSFETs, MCUs, or Jetson boards.
