# Structural Materials, Cyclic Fatigue & Galvanic Corrosion Safety

Verified mechanical, fatigue, and electrochemical reference for **break-proof, lightweight lower-limb exoskeleton frames** (`70–120 kg` clinical SCI systems and `< 3 kg` daily walking wearables).

---

## 1. Verified Engineering Material Property Matrix

| Material | Density (`g/cm³`) | Yield `σ_y` (`MPa`) | UTS `S_ut` (`MPa`) | `10^7` Fatigue `S_e` (`MPa`) | Modulus `E` (`GPa`) | Potential (`V vs SCE`) | Typical Exoskeleton Role |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **PLA (3D Print)** *(Anti-pattern)* | `1.24` | `45` | `55` | `12` *(Z-layer)* | `3.2` | Insulator | Non-load-bearing mockups ONLY (never gait links!) |
| **PC/ABS (`UL 94 V-0`)** | `1.18` | `55` | `62` | `18` | `2.3` | Insulator | Clean outer shrouds, battery housings, guards |
| **CF-PEEK (30% CF)** | `1.40` | `210` | `250` | `135` | `20` | `+0.15` *(partial)* | Slim molded brackets, structural covers, high-heat clips |
| **Al 6061-T6** | `2.70` | `276` | `310` | `96` | `69` | `-0.74` | Lightly loaded spacers, non-critical jigs |
| **Al 7075-T651** | `2.81` | `503` | `572` | `160` | `71.7` | `-0.75` | CNC machined lightweight links, clevis brackets |
| **CFRP T700/Epoxy (QI layup)** | `1.57` | `650`* | `780`* | `420`* | `55`* | `+0.25` | **Best thigh/shank main tubes** (UD 0° UTS `2000–2500 MPa`, QI used conservatively for bolted/multi-axis loads) |
| **Ti-6Al-4V (Grade 5, Annealed)** | `4.43` | `880` | `950` | `510` | `114` | `-0.05` | High-stress joint housings, hard stops, CFRP inserts, bolts |
| **17-4PH SS (H900)** | `7.80` | `1170` | `1310` | `750` | `197` | `-0.08` | Compact output shafts, spline hubs, shear pins |

*\*CFRP is anisotropic: UD 0° achieves `~2,000–2,500 MPa` tensile strength, whereas quasi-isotropic (QI `0/±45/90`) laminates used in multi-axis robotic tubes/brackets are conservatively modeled around `650–780 MPa` effective strength with `420 MPa` cyclic fatigue limit and require laminate FEA + coupon tests.*

---

## 2. Why Prototype Gait Robots Break (Top 4 Failure Modes)

1. **Cyclic Fatigue (`10^6–10^7` steps):** Walking 3,000–10,000 steps/day hits `10^6` cycles in under 1 year. Static `SF = 2.0` fails early if the alternating stress exceeds the Modified Goodman limit (`1/SF_f = σ_a / S_e' + σ_m / S_ut`).
2. **Notch Stress Concentration at Bolt Holes:** Sharp inner corners and countersunk holes multiply stress by `K_t = 2.0–3.0`. Always add fillets (`R ≥ 2–3 mm`), local bosses/pads around holes, and maintain edge distance `e ≥ 2.0 × D_bolt`.
3. **3D-Print Layer Delamination:** FDM PLA/PETG/ABS exhibits severe Z-axis weakness and creep under sustained cyclic clamping/bending. Restrict FDM strictly to non-structural cosmetic fit checks.
4. **CFRP + Aluminum Galvanic Corrosion:** Carbon fiber is cathodic (`+0.25 V SCE`) and Al 7075 is anodic (`-0.75 V SCE`) — a **`~1.00 V` galvanic cell**! Sweat or humidity causes rapid pitting and hidden structural thinning of the aluminum.

### Galvanic Corrosion Mitigation Rules
- **`|ΔV_SCE| ≤ 0.15 V` (`SAFE`):** Direct mating acceptable (e.g., `Ti-6Al-4V` + `17-4PH`).
- **`0.15 V < |ΔV_SCE| ≤ 0.35 V` (`MODERATE`):** Use structural epoxy, anodizing/passivation, or wet-installed fasteners (e.g., `CFRP` + `Ti-6Al-4V` `0.30 V`).
- **`|ΔV_SCE| > 0.35 V` (`HIGH RISK` — e.g., `CFRP` + `Al 7075` `1.00 V`):** **MANDATORY electrical isolation** — add a `0.2–0.5 mm` **fiberglass (GFRP) barrier ply**, structural adhesive bond line, anodized/Alodine coating + epoxy primer, and non-conductive sleeves/washers on bolts.

---

## 3. Distal Mass Penalty (Why Shank/Ankle Weight Matters Most)

Per **Browning et al. (2007)**, metabolic cost penalty escalates steeply toward the distal lower limb:
- **Waist / Pelvis:** `+~1.0%` metabolic cost per `+1 kg`
- **Thigh:** `+~2.5%` per `+1 kg`
- **Shank:** `+~4.5–5.0%` per `+1 kg`
- **Foot / Ankle:** **`+~8.0–9.0%` per `+1 kg`**

Shaving `0.5 kg` at each ankle/shank saves more walking effort than shaving `3 kg` from the pelvis battery pack. Use **hollow thin-walled circular or rectangular sections** (maximizing section modulus $Z$ per unit mass) in **CFRP T700** for shank/thigh links, and keep heavy batteries/compute at the **pelvis/waist CoM**.

---

## 4. Fasteners & Retention Best Practices

- **High-Load Bolts:** `ISO 4762 Grade 12.9` alloy steel (zinc-nickel or Geomet coated) or `Ti-6Al-4V` Grade 5 — never use soft A2-70 stainless in high-shear stair-climb joints.
- **Thread Engagement:** `≥ 1.5× D` in aluminum (or Helicoil/Keensert steel inserts); `≥ 1.0× D` in steel or titanium.
- **Anti-Loosening:** Pair critical cyclic joint bolts with **Nord-Lock wedge-locking washers** and **Loctite 243** (medium, serviceable) or **271** (permanent), plus visible **torque-stripe witness paint** for clinical maintenance inspection.
