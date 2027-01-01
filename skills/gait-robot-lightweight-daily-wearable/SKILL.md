---
name: gait-robot-lightweight-daily-wearable
description: >-
  Guides the product architecture, mechanical/textile comfort design, acoustics,
  Bowden-cable soft-exosuit dynamics, minimal-sensor locomotion mode recognition,
  and BLE companion app/OTA workflows for lightweight (< 3–4 kg) daily-life
  walking-assistance robots. Use when designing everyday hip/knee/ankle assist
  wearables, cable-driven soft exosuits, 30–60 s self-donning straps, low-noise
  drives (< 50 dBA), or zero-FSR/zero-sEMG waist-IMU mode classifiers.
  KO: 라이트 로봇, 경량 일상용 보행보조, GaitLite-W1, 보우덴 케이블.
---

# Gait Robot — Lightweight Daily-Life Wearables & Soft Exosuits

Engineering runbook for consumer, home, and community walking-assistance robots designed for effortless daily wear (distinct from heavy hospital treadmill/SCI frames). Pairs directly with [gait-robotics-algorithms](../gait-robotics-algorithms/SKILL.md), [gait-robot-design-blender](../gait-robot-design-blender/SKILL.md), and [gait-robot-electronics-firmware](../gait-robot-electronics-firmware/SKILL.md).

## 1. Daily-Wearable Product Class Matrix

| Product Class | Target Mass | Actuation & Transmission | Typical Assist | Key UX & Environment Targets |
| :--- | :--- | :--- | :--- | :--- |
| **Ultra-Light Rigid Hip Assist** (WIM / Bot Fit class) | `1.5–2.5 kg` | Waist-integrated bilateral QDD (`N=6–9`) | Hip flexion/extension (`8–18 Nm`) + exercise resistance mode | `30–60 s` one-hand donning, `< 45–50 dBA` at 1 m, IP54 |
| **Cable-Driven Soft Exosuit** (ReStore / Harvard class) | `2.0–4.0 kg` | Waist/backpack BLDC + **Bowden cable** + textile anchors | Ankle PF/DF or Hip ext (`15–30%` biological peak) | Minimal distal mass (`< 0.4 kg` at foot), washable textiles |
| **Modular Home Knee/Hip** | `3.5–5.5 kg` | Compact QDD/SEA + passive alignment cuffs | Unilateral or bilateral AAN support | Seated self-donning, swappable battery pack, signed BLE OTA |

## 2. Five-Step Daily-Wearable Design Workflow

1. **Lock Mass, Belt Retention, Acoustic & Donning Budgets**
   - Allocate mass centrally around the pelvis/waist (`> 80%` proximal). Target `30–60 s` self-donning with twin-tab QR / cam-ratchet buckles, washable pads, IP54 sweat/rain sealing, and `< 45–50 dBA` noise at `1 m` (`PWM > 24 kHz`, helical/polymer planetary stages). Size waist belt length adjusters and circumferential thigh wrap straps for anti-slip retention (`≤ 8 kPa` continuous waist pressure, `≤ 35 kPa` anterior thigh burst pressure, webbing `SF ≥ 10`, magnetic buckle `SF ≥ 4`). Read [01-lightweight-architecture-ux-and-acoustics.md](./references/01-lightweight-architecture-ux-and-acoustics.md).

2. **Model Cable & Soft-Tissue Compliance (Soft Exosuits)**
   - Account for Capstan sheath friction ($T_{\text{out}} = T_{\text{in}} e^{-\mu \theta}$), series cable + human soft-tissue stiffness ($1/k_{\text{eff}} = 1/k_c + 1/k_t$), pretension slack removal, and anchor migration limits. Read [02-bowden-cable-and-soft-exosuit-dynamics.md](./references/02-bowden-cable-and-soft-exosuit-dynamics.md).

3. **Build Minimal-Sensor Locomotion Intelligence**
   - Eliminate fragile insoles/sEMG in daily life by combining a **single waist IMU + bilateral hip encoders** with hysteresis dwell-time filtering to classify `STANDING`, `LEVEL_WALK`, `STAIR_ASCENT`, `STAIR_DESCENT`, and `SIT_TO_STAND`. Read [03-minimal-sensor-intelligence-and-ble-app.md](./references/03-minimal-sensor-intelligence-and-ble-app.md).

4. **Define Dual Modes (Assist + Exercise) & BLE/OTA UX**
   - Expose simple assist levels (`1–5`), optional gentle resistance-exercise mode, daily gait KPI summaries (distance, symmetry, fall-risk trends), and cryptographically signed OTA firmware updates.

5. **Verify Belt Retention, Factory-DFM Gate, Transmission & Mode Classifier**
   - Run `scripts/waist_thigh_belt_sizing.py`, `scripts/dfm_manufacturing_audit.py`, `scripts/bowden_cable_model.py`, and `scripts/minimal_sensor_classifier.py` before freezing strap hardware, enclosure/QDD CAD, motor torque margins, or state-transition thresholds.

## 3. Reference Index (Progressive Disclosure)

- [references/01-lightweight-architecture-ux-and-acoustics.md](./references/01-lightweight-architecture-ux-and-acoustics.md) — Mass budget, 30–60 s donning UX, `< 50 dBA` acoustics, IP54 sealing, assist/resistance dual modes.
- [references/02-bowden-cable-and-soft-exosuit-dynamics.md](./references/02-bowden-cable-and-soft-exosuit-dynamics.md) — Soft exosuit principles (Asbeck & Walsh, 2013/2015), Capstan friction, series tissue compliance, slack pretension.
- [references/03-minimal-sensor-intelligence-and-ble-app.md](./references/03-minimal-sensor-intelligence-and-ble-app.md) — Zero-FSR/zero-sEMG mode classification, hysteresis dwell, phase-lead shaping, BLE GATT & signed OTA.

## 4. Executable Verification Scripts

All scripts use **Python 3 standard library only**.

| Script | Purpose | Command |
| :--- | :--- | :--- |
| [scripts/waist_thigh_belt_sizing.py](./scripts/waist_thigh_belt_sizing.py) | Waist/thigh circumferential belt sizing, anti-slip friction retention, contact pressure, buckle/webbing SF & donning estimate | `uv run python scripts/waist_thigh_belt_sizing.py --demo` |
| [scripts/dfm_manufacturing_audit.py](./scripts/dfm_manufacturing_audit.py) | Factory-DFM audit gate: zero collisions, single connected assembly, ISO fasteners/torque, thin-wall/O-ring, drivetrain & strap hardware completeness | `uv run python scripts/dfm_manufacturing_audit.py --demo` |
| [scripts/bowden_cable_model.py](./scripts/bowden_cable_model.py) | Capstan friction loss, effective cable+tissue stiffness, and pretension slack stroke | `uv run python scripts/bowden_cable_model.py --demo` |
| [scripts/minimal_sensor_classifier.py](./scripts/minimal_sensor_classifier.py) | Waist-IMU + hip-encoder 5-mode classifier with dwell hysteresis & torque shaping | `uv run python scripts/minimal_sensor_classifier.py --demo` |
| [scripts/test_lightweight_wearable.py](./scripts/test_lightweight_wearable.py) | Unit tests for Capstan monotonicity, series stiffness, and hysteresis stability | `uv run python -m unittest -v scripts/test_lightweight_wearable.py` |

## 5. Daily-Wearable UX & Safety Checklist

- [ ] **Mass Allocation:** Distal limb mass kept minimal; total daily-assist system targets `≤ 2.5–3.5 kg`.
- [ ] **Self-Donning & Washability:** One-hand quick-release buckling in `< 60 s`; removable skin-contact liners.
- [ ] **Acoustic & Thermal Comfort:** `< 45–50 dBA` at 1 m (`PWM ≥ 24 kHz`); skin-contact surface `≤ 41°C`.
- [ ] **No-Power Transparency:** Backdrivable unpowered feel (or instant zero-tension cable release on fault).
- [ ] **Weight-Bearing Contraindication (MANDATORY):** Daily-assist wearables (`GaitLite-W1` class) are **NOT weight-bearing frames** — explicitly prohibit use by complete-SCI or severe unilateral-collapse patients requiring full body-weight support.
- [ ] **ANSUR II Adult Hip Fit & Ergonomics:** Inner hip breadth adjustable across **`330–410 mm` (`325–415+ mm`)**, cuff/paddle pressure `≤ 25 kPa` cyclic / `≤ 35 kPa` peak (`gait-robot-design-blender/scripts/biomechanics_ergonomics_auditor.py`), plus `orthotic_interface_spec.json` audit (curved flared `R ≥ 7 mm` waist/thigh docking shells, `≥ 6–8 mm` washable `ISO 10993` 3-layer soft liner, `±8°` self-aligning swivel gimbal, `≤ 4.27 kPa` static, `< 60 s` one-hand don/doff, `ISO 13854` hip cover).
- [ ] **Lateral Bump Impact & Real Abduction Hinge:** Survive accidental `150 N` (`33 Nm`) lateral thigh-cuff bump with **`SF ≥ 2.5`**, and include a **real through-bored articulating coronal abduction hinge** (never decorative caps) — verify with `gait-robot-design-blender/scripts/structural_fracture_fatigue_auditor.py`.
- [ ] **No 3D-Printed Thermoplastics in Load Paths:** Restrict `PLA`/`PETG`/`ABS`/SLA resin/unreinforced `PA12` to non-structural covers/pads; CNC `Al 7075`/`Ti-6Al-4V` or molded `CFRP` for load-bearing wings, blades, and sliders.
- [ ] **Compliance Track:** Align personal-care/daily-assist devices with **ISO 13482** (and **IEC 80601-2-78** if marketed as a medical rehabilitation device).
