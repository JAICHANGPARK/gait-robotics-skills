# 34. Clean-Room Original Design, IP Hygiene & Patent Design-Around Guide

This repository commits to **clean-room, first-principles original robotics engineering**. Generated hardware, CAD geometries, industrial design trade dress, control firmware, and documentation **must never imitate existing commercial exoskeleton prototypes** or lock into patented third-party closure brands.

## 1. Original Architectural Differentiators (Our Own Robot)

| Subsystem | Our Clean-Room First-Principles Design | Why It Is Structurally Original |
| :--- | :--- | :--- |
| **Pelvic Load Frame (`ASM-100`)** | Exposed trapezoidal aluminum truss spine (`PEL-101`) + **forward wrap-around pelvic C-arch (`PEL-102B`, `95 mm` anterior reach to Greater Trochanter)** | Built strictly from coaxial load-path mechanics and `290 Nm` fatigue math (`SF_stat = 14.5× / SF_fat = 4.6×`) rather than copying any commercial shell silhouette |
| **Actuator Shrouds (`ASM-200A/B`)** | Stepped-chamfer low-stack (`≤ 48 mm`) modular PC/ABS shrouds with exposed anodized status rings and flush raceways | Function-driven thermal/IP54 housing derived from stator/FET clearance and `IEC 60601-1` `≤ 41°C` limits |
| **Limb Struts (`ASM-300/400`)** | Oval CFRP tubes + `0.5 mm` G10/GFRP galvanic isolation sleeves + `Ti-6Al-4V` keyed sliders with **coronal neutral (`Y`-axis) detent holes** | Optimized from composite fatigue & `400/212.5 Nm` coronal bending stress |
| **AFO Shoe Deck (`ASM-500`)** | Flush coplanar dual-rail deck with recessed sub-surface 4× `17-4PH` shear-beam load cells + `1.5 kPa` in-shoe heel-cup seated sensor | Derived from paralytic shoe-on-robot physics ([`docs/33`](./33-paralytic-shoe-on-robot-foot-sensor-resilience.md)) |
| **Control & Safety Stack** | Open first-principles 3-level hierarchy (EKF + 3D-LIPM/ICP + AAN + Ames HOCBF + zero-heap C99 safety gates) | Written from peer-reviewed textbooks and standards (`Winter 2009`, `Perry 1995`, `IEC 80601-2-78`) |

## 2. Six-Zone Exoskeleton Patent Design-Around Matrix

| Risk Zone | Common Commercial Patent Area | Clean-Room Design-Around Approach |
| :--- | :--- | :--- |
| **1. Closure & Tensioning** | Proprietary rotary cable-lace dials, patented magnetic snap latches | Use generic open-standard **cam-ratchet ladder straps**, **twin-tab mechanical quick-release buckles**, and **ISO 10993 hook-and-loop webbing** |
| **2. Step-Initiation Triggers** | Proprietary single-axis torso tilt / crutch-gesture initiation patent claims | Use multi-modal **bilateral under-deck load-share shift + pelvic-tilt/IMU intent + therapist/user hardware buttons** (`docs/24`, `docs/33`) |
| **3. Modular Couplings** | Proprietary bayonet/twist-lock quick-disconnect limb joints | Use standard **ISO 4762 SHCS + `2× ISO 2338` hardened dowel pins + `H7/g6` spigot pilots + split-clamp collars** |
| **4. Assist-as-Needed (AAN)** | Proprietary sEMG-gated neural-interface drive claims | Use **mechanical interaction torque observer + forgetting-factor impedance AAN** (`docs/32`) |
| **5. Industrial Trade Dress** | Distinctive curved outer shell contours, signature color-blocking & logos | Maintain clean, functional, original geometry and custom colorway; avoid copying any commercial outer housing |
| **6. Software & CAD Copyright** | Proprietary firmware/URDF/CAD meshes | Author all Python, C99/C++20, KiCad, and OpenCASCADE B-Rep scripts from scratch (note: keep external simulator asset licenses such as `MyoSuite/Apache-2.0` clearly attributed and isolated) |

## 3. Generic Engineering Terminology Standard (Trademark Hygiene)

| Avoid (Third-Party Trademark / Brand) | Use Instead (Generic Open Engineering Term) |
| :--- | :--- |
| Rotary cable-lace brand dial | **Cam-ratchet ladder strap / tensioner** |
| Proprietary magnetic snap buckle brand | **Twin-tab quick-release buckle** |
| Branded hook-and-loop fastener | **Hook-and-loop strap / webbing** |
| Commercial robot model comparisons (in CAD/design skills) | **Clinical architecture class** (e.g., *crutch-assisted 12-DOF exoskeleton*, *self-balancing multi-joint frame*, *asymmetric unilateral AAN*) |

> **Scope Note:** Regulatory **510(k) predicate comparison** documentation inside `skills/gait-robot-medical-certification/` and `skills/gait-robot-medical-certification/` legitimately references cleared devices as FDA/MFDS predicates and is intentionally excluded from the anti-imitation scanner.

## 4. Automated Verification Gate (`ip_cleanroom_auditor.py`)

Run the pure-stdlib clean-room auditor across all non-regulatory skills, B-Rep CAD scripts, and firmware headers:

```bash
python3 skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py --scan-repo
python3 -m unittest -v skills/gait-robot-design-blender/scripts/test_ip_cleanroom_auditor.py
```

The auditor enforces:
1. **Zero competitor robot imitation cues** in non-regulatory skills, CAD scripts, and firmware.
2. **Zero patented closure / third-party trademark lock-ins** (word-boundary safe so terms like `MainBoard` never false-positive).
3. **Explicit clean-room policy presence** in `gait-robot-master-orchestrator/SKILL.md` and `gait-robot-design-blender/SKILL.md`.

## 5. Legal Disclaimer (Not Legal Advice)

This clean-room originality process and automated scanner provide **engineering IP hygiene** to reduce obvious trademark, copyright, and imitation risks during prototyping. **They do NOT constitute legal advice and do NOT guarantee non-infringement.** Before commercial manufacturing, distribution, or filing patents/trademarks, engage a **registered patent attorney** to perform formal **Freedom-to-Operate (FTO) searches** covering all target jurisdictions (e.g., KR/US/EP/JP/CN), patent claim charts, and industrial design registration clearances.
