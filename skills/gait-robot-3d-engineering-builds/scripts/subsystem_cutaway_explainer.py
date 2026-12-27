#!/usr/bin/env python3
"""Declarative Subsystem Cutaway Explainer Builder (Skill #19, v1.39.0).

Inspired by boraiks/illustrate (MIT, https://github.com/boraiks/illustrate),
this pure-stdlib tool separates **content** from **rendering**:

  1. Declarative `subject.json` schema describing one gait-robot subsystem
     (parts, support hierarchy, guided steps, interactive control, sourced
     side boxes & facts).
  2. Strict `validate_subject()` gate enforcing no floating parts, readability
     budgets, valid step focus refs, cutaway visibility, and mandatory
     citations on every side box and fact.
  3. Fixed offline HTML5 + WebGL 1.0 cutaway runtime (`build_explainer_html()`),
     with zero external CDNs, warm reference-book styling, cutaway slider,
     4-6 step story playback, interactive control slider, non-overlapping 2D
     callout pills, and URL query hooks (`?cutaway=65&step=2&control=80`) for
     automated visual QA capture.

Zero external Python dependencies (stdlib only).
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import pathlib
import sys
from typing import Any

SCHEMA_VERSION = "1.0"
DISCLAIMER_TEXT = "CONCEPT EXPLAINER — NOT FOR CONSTRUCTION / CLINICAL USE"
VALID_LAYERS = {"outer", "structure", "interior", "moving"}
VALID_SHAPES = {"cylinder", "ring", "box", "gear", "roller_ring", "cable"}
MIN_PARTS = 8
MAX_PARTS = 16
MIN_STEPS = 4
MAX_STEPS = 6
MAX_INTRO_WORDS = 45
MIN_QUOTE_LEN = 12


def _make_part(
    part_id: str,
    name: str,
    role: str,
    layer: str,
    shape: str,
    center_mm: list[float],
    size_mm: list[float],
    color: str,
    support_parent: str = "root",
    cutaway_hide: bool = False,
    anim: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": part_id,
        "name": name,
        "role": role,
        "layer": layer,
        "shape": shape,
        "center_mm": center_mm,
        "size_mm": size_mm,
        "color": color,
        "support_parent": support_parent,
        "cutaway_hide": cutaway_hide,
        "anim": anim or {"kind": "none"},
    }


BUILTIN_SUBSYSTEMS: dict[str, dict[str, Any]] = {
    "qdd_actuator": {
        "schema_version": SCHEMA_VERSION,
        "id": "qdd_actuator",
        "title": "Hollow-Shaft QDD Joint Actuator",
        "subtitle": "Pancake BLDC + Low-Ratio Planetary Stage + JointRing FOC",
        "audience": "Patient, Caregiver, Therapist & Clinical Review",
        "intro": (
            "This flat motorized joint sits beside the hip or knee. It turns "
            "battery power into smooth walking torque while letting the leg "
            "swing back freely when the user moves on their own."
        ),
        "control": {
            "name": "Assist Torque",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 55,
            "effect": "Scales rotor speed, planetary gear spin, and copper heat tint.",
        },
        "parts": [
            _make_part(
                "outer_shroud",
                "PC/ABS Protective Shroud",
                "Seals dust, sweat, and splash water away from moving gears and skin.",
                "outer",
                "ring",
                [0, 0, 0],
                [124, 34, 92],
                "#d8cfc0",
                support_parent="al_housing",
                cutaway_hide=True,
            ),
            _make_part(
                "front_cap",
                "Front Dust Cover",
                "Closes the gear face and carries the printed joint alignment mark.",
                "outer",
                "cylinder",
                [0, 21, 0],
                [112, 6, 112],
                "#c7bfb0",
                support_parent="outer_shroud",
                cutaway_hide=True,
            ),
            _make_part(
                "al_housing",
                "Al 7075 Finned Housing",
                "Holds the stator firmly and sheds heat through outer cooling ribs.",
                "structure",
                "ring",
                [0, -2, 0],
                [112, 32, 86],
                "#6d7a89",
                support_parent="root",
            ),
            _make_part(
                "stator_core",
                "Laminated Stator Core",
                "Stationary iron teeth that focus the pulsing magnetic field.",
                "interior",
                "ring",
                [0, -2, 0],
                [92, 22, 64],
                "#3e4c59",
                support_parent="al_housing",
            ),
            _make_part(
                "copper_windings",
                "Concentrated Copper Coils",
                "Carry controlled 3-phase current to pull the magnet ring around.",
                "interior",
                "ring",
                [0, -2, 0],
                [88, 25, 68],
                "#c46a2b",
                support_parent="stator_core",
                anim={"kind": "heat_pulse"},
            ),
            _make_part(
                "rotor_magnets",
                "Outer Rotor & NdFeB Ring",
                "Spins with the magnetic field to create raw motor torque.",
                "moving",
                "ring",
                [0, -2, 0],
                [66, 22, 50],
                "#2e86ab",
                support_parent="sun_gear",
                anim={"kind": "spin_y", "ratio": 6.0},
            ),
            _make_part(
                "sun_gear",
                "Input Sun Gear",
                "Feeds fast, light motor spin into the slow, strong planetary stage.",
                "moving",
                "gear",
                [0, 6, 0],
                [28, 12, 14],
                "#e0a458",
                support_parent="al_housing",
                anim={"kind": "spin_y", "ratio": 6.0},
            ),
            _make_part(
                "planet_carrier",
                "Planetary Gear Set",
                "Multiplies torque smoothly while keeping back-drive resistance very low.",
                "moving",
                "gear",
                [0, 6, 0],
                [56, 11, 30],
                "#d19a47",
                support_parent="sun_gear",
                anim={"kind": "spin_y", "ratio": -1.0},
            ),
            _make_part(
                "output_bearing",
                "Crossed-Roller Bearing",
                "Carries heavy sideways walking loads inside one thin ring.",
                "structure",
                "roller_ring",
                [0, 12, 0],
                [98, 12, 74],
                "#8fa3b0",
                support_parent="al_housing",
            ),
            _make_part(
                "hollow_cable_bore",
                "Hollow Cable Tube",
                "Routes protected differential wires straight through the turning joint.",
                "interior",
                "ring",
                [0, -2, 0],
                [26, 46, 18],
                "#22292f",
                support_parent="al_housing",
            ),
            _make_part(
                "foc_pcb_ring",
                "JointRing 6L FOC PCB",
                "Reads angle and current locally and switches the coils 40,000 times a second.",
                "interior",
                "ring",
                [0, -18, 0],
                [92, 6, 30],
                "#1f6f54",
                support_parent="al_housing",
                anim={"kind": "led_pulse"},
            ),
        ],
        "steps": [
            {
                "id": "step_cover",
                "title": "Sealed Outside",
                "caption": "The outer cover keeps water, sweat, and clothing away from moving parts during daily walking.",
                "focus_parts": ["outer_shroud", "front_cap"],
                "cutaway_pct": 0,
                "control_val": 20,
                "camera_yaw_deg": 32,
                "camera_pitch_deg": 24,
            },
            {
                "id": "step_coils",
                "title": "Magnetic Ring",
                "caption": "Opening the shell reveals wide copper coils that push the magnet ring using a short, flat disk shape.",
                "focus_parts": ["copper_windings", "stator_core", "rotor_magnets"],
                "cutaway_pct": 65,
                "control_val": 45,
                "camera_yaw_deg": 42,
                "camera_pitch_deg": 28,
            },
            {
                "id": "step_gears",
                "title": "Torque Stage",
                "caption": "A gentle planetary gear slows the spin and boosts push while still yielding smoothly when the leg swings.",
                "focus_parts": ["sun_gear", "planet_carrier", "output_bearing"],
                "cutaway_pct": 100,
                "control_val": 85,
                "camera_yaw_deg": 18,
                "camera_pitch_deg": 36,
            },
            {
                "id": "step_brain",
                "title": "Local Brain",
                "caption": "The ring-shaped board reads angle and current right beside the motor and sends clean packets down the center bore.",
                "focus_parts": ["foc_pcb_ring", "hollow_cable_bore"],
                "cutaway_pct": 100,
                "control_val": 60,
                "camera_yaw_deg": -35,
                "camera_pitch_deg": -24,
            },
        ],
        "side_boxes": [
            {
                "title": "Why Wide and Flat?",
                "caption": "A wide air-gap disk builds far more torque per gram than a long skinny motor cylinder.",
                "source_title": "Motor & Driver Physics Research",
                "source_path": "docs/06-electric-motor-and-driver-physics-research.md",
                "source_quote": "같은 질량이라면 길이를 늘리는 것보다 **공극 반경 $R_g$를 키우는 것($R_g^2$ 비례)**이 모터 상수 $K_m$과 토크 밀도에 절대적으로 유리합니다.",
            },
            {
                "title": "Real Pancake QDD Reference",
                "caption": "Peer-reviewed exoskeleton QDD drives reach strong push while keeping free-swing drag very tiny.",
                "source_title": "Yu et al. (2020) Summary",
                "source_path": "docs/06-electric-motor-and-driver-physics-research.md",
                "source_quote": "커스텀 외전형 팬케이크 QDD (`36` 슬롯 / `21` 극쌍 = **`36s42p` FSCW**, 공극 반경 `35–40 mm`), 정격 **`17.5 Nm`**, 역구동 토크 **`0.4 Nm`**, 대역폭 **`62.4 Hz`**, 양측 고관절 총 질량 **`3.4 kg`**.",
            },
        ],
        "facts": [
            {
                "text": "Hot copper windings lose efficiency: warming coils from room heat to 120 °C raises electrical heat loss noticeably.",
                "source_title": "Copper Resistance Temperature Coefficient",
                "source_path": "docs/06-electric-motor-and-driver-physics-research.md",
                "source_quote": "구리 온도계수 $\\alpha_{\\text{Cu}} \\approx 0.00393\\text{ /}^\\circ\\text{C}$로 인해 권선이 `20°C → 120°C`로 상승하면 동손이 약 **`+39%` 증가**합니다.",
            },
            {
                "text": "GaN switches avoid reverse-recovery loss but need shorter dead-time than silicon MOSFETs during free-wheeling.",
                "source_title": "Si vs eGaN Loss Physics",
                "source_path": "docs/06-electric-motor-and-driver-physics-research.md",
                "source_quote": "eGaN은 $Q_{rr} = 0$이지만 역방향 도통 전압 강하($V_{\\text{sd}} \\approx 1.8\\text{–}2.5\\text{ V}$)가 Si 바디 다이오드(`~0.8 V`)보다 큽니다.",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
    "sto_safety_brake": {
        "schema_version": SCHEMA_VERSION,
        "id": "sto_safety_brake",
        "title": "Dual-Channel NC E-Stop & STO Brake",
        "subtitle": "Hardware Torque Cutoff That Bypasses Software & Wireless Links",
        "audience": "Patient, Caregiver, Therapist & Safety Reviewer",
        "intro": (
            "If something goes wrong, safety cannot wait for software or Wi-Fi. "
            "Two independent normally-closed wires drop gate power straight at the "
            "motor driver while a spring-applied brake keeps complete-SCI users upright."
        ),
        "control": {
            "name": "Safety State (Normal → Trip)",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 15,
            "effect": "Slides from energized walking (0%) to dual-NC E-Stop brake lock (100%).",
        },
        "parts": [
            _make_part(
                "safety_shell",
                "Protective Safety Cover",
                "Guards the emergency switch terminals and brake drum from accidental bumps.",
                "outer",
                "box",
                [0, 0, 0],
                [140, 74, 88],
                "#d8cfc0",
                support_parent="backplate",
                cutaway_hide=True,
            ),
            _make_part(
                "estop_cap",
                "Red Mushroom E-Stop Button",
                "Single push opens two separate physical contacts at once.",
                "moving",
                "cylinder",
                [-42, 42, 0],
                [30, 14, 30],
                "#c0392b",
                support_parent="backplate",
                anim={"kind": "slide_y_trip", "distance": -8.0},
            ),
            _make_part(
                "backplate",
                "Isolated Mounting Chassis",
                "Rigid insulated frame carrying relays, bus rails, and the brake housing.",
                "structure",
                "box",
                [0, -28, 0],
                [136, 10, 82],
                "#52606d",
                support_parent="root",
            ),
            _make_part(
                "nc_loop_a",
                "NC Wire Channel A",
                "First hardwired loop that removes motor gate power when opened.",
                "interior",
                "cable",
                [-20, 10, -20],
                [76, 6, 6],
                "#e67e22",
                support_parent="backplate",
                anim={"kind": "trip_dim"},
            ),
            _make_part(
                "nc_loop_b",
                "NC Wire Channel B",
                "Second independent loop so one stuck switch still cuts torque safely.",
                "interior",
                "cable",
                [-20, -2, -20],
                [76, 6, 6],
                "#f39c12",
                support_parent="backplate",
                anim={"kind": "trip_dim"},
            ),
            _make_part(
                "sto_relay_pair",
                "Dual Force-Guided STO Relays",
                "Physically sever driver gate supply without asking the CPU for permission.",
                "interior",
                "box",
                [-2, 4, 14],
                [36, 30, 26],
                "#2e86ab",
                support_parent="backplate",
                anim={"kind": "trip_dim"},
            ),
            _make_part(
                "watchdog_chip",
                "Local Hardware Watchdog",
                "Trips into safe hold if central bus heartbeat stops longer than 8 ms.",
                "interior",
                "box",
                [32, -8, -16],
                [24, 12, 22],
                "#1f6f54",
                support_parent="backplate",
                anim={"kind": "led_pulse"},
            ),
            _make_part(
                "brake_coil",
                "24 V Release Coil",
                "Holds the brake open only while power is healthy; powerless means locked.",
                "interior",
                "ring",
                [42, 12, 16],
                [46, 12, 28],
                "#c46a2b",
                support_parent="backplate",
                anim={"kind": "trip_dim"},
            ),
            _make_part(
                "brake_plate",
                "Spring-Applied Friction Plate",
                "Clamps mechanically when power drops so the leg does not collapse suddenly.",
                "moving",
                "ring",
                [42, 24, 16],
                [46, 6, 20],
                "#7f8c8d",
                support_parent="brake_coil",
                anim={"kind": "slide_y_trip", "distance": -6.0},
            ),
        ],
        "steps": [
            {
                "id": "sto_cover",
                "title": "One-Push Access",
                "caption": "The red button sits within instant reach and works even if the phone app or main computer freezes.",
                "focus_parts": ["estop_cap", "safety_shell"],
                "cutaway_pct": 0,
                "control_val": 10,
                "camera_yaw_deg": 28,
                "camera_pitch_deg": 24,
            },
            {
                "id": "sto_dual",
                "title": "Two Separate Loops",
                "caption": "Two independent normally-closed wires run straight to the driver relays, bypassing the software network.",
                "focus_parts": ["nc_loop_a", "nc_loop_b", "sto_relay_pair"],
                "cutaway_pct": 70,
                "control_val": 25,
                "camera_yaw_deg": 38,
                "camera_pitch_deg": 30,
            },
            {
                "id": "sto_watchdog",
                "title": "Fast Heartbeat Watch",
                "caption": "If cable messages stop for just a few thousandths of a second, the local watchdog triggers safe fallback.",
                "focus_parts": ["watchdog_chip"],
                "cutaway_pct": 100,
                "control_val": 55,
                "camera_yaw_deg": -25,
                "camera_pitch_deg": 26,
            },
            {
                "id": "sto_brake",
                "title": "Spring-Lock Brake",
                "caption": "When power drops, springs press the friction plate shut automatically to stop sudden collapse.",
                "focus_parts": ["brake_coil", "brake_plate"],
                "cutaway_pct": 100,
                "control_val": 100,
                "camera_yaw_deg": 55,
                "camera_pitch_deg": 22,
            },
        ],
        "side_boxes": [
            {
                "title": "Power-Off Must Mean Safe",
                "caption": "Complete-SCI exoskeletons rely on holding brakes so a blackout never folds the standing patient.",
                "source_title": "SCI Clinical Safety Engineering",
                "source_path": "docs/01-gait-disorders-clinical-research.md",
                "source_quote": "완전마비용 로봇은 **정전 시 즉시 붕괴를 막는 기계식 유지 브레이크/고감쇠 폴백**과 **자립 균형/자가 착용(자립 균형 전신 외골격 아키텍처)**이 결정적 경쟁력입니다.",
            },
            {
                "title": "Independent Clinical Outcomes",
                "caption": "Safe hardware lets patients complete structured walking programs without relying on constant lifting.",
                "source_title": "Miller et al. (2016) Meta-Analysis",
                "source_path": "docs/01-gait-disorders-clinical-research.md",
                "source_quote": "외골격 훈련 프로그램 후 **`76%`의 SCI 환자**가 타인의 물리적 도움 없이 보행에 성공했습니다.",
            },
        ],
        "facts": [
            {
                "text": "The dual-NC E-Stop path feeds hardware STO directly alongside strict harness bend-radius and voltage-drop limits.",
                "source_title": "Electrical System Global Invariants",
                "source_path": "docs/SKILLS-SPECIFICATION.md",
                "source_quote": "이중화 NC E-Stop→STO, 왕복 전압강하 `≤ 3%`(`≤ 2.5%` 목표), 키드 커넥터, 관절 굽힘 반경 `≥ 8× OD`",
            },
            {
                "text": "Local joint watchdogs reject silence slower than 10 ms and target 5–8 ms reaction windows.",
                "source_title": "Joint-to-Central Bus Architecture",
                "source_path": "docs/10-joint-to-central-sensor-bus-architecture.md",
                "source_quote": "관절 로컬 워치독 `> 10 ms` 차단 (`5–8 ms` 권장)",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
    "battery_bms_pack": {
        "schema_version": SCHEMA_VERSION,
        "id": "battery_bms_pack",
        "title": "48 V 15S4P LiFePO4 Battery Cassette",
        "subtitle": "Waist-Mounted Power Core with Smart BMS, Main Fuse & Skin Guard",
        "audience": "Patient, Caregiver, Therapist & Hardware Review",
        "intro": (
            "The battery rides on the waist instead of the ankles so walking feels "
            "lighter. Inside its flame-retardant case, iron-phosphate cells work "
            "behind a smart monitor, main fuse, and charge interlock that prevent motion."
        ),
        "control": {
            "name": "Walking Power Load",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 40,
            "effect": "Increases cell current pulse glow and busbar thermal tint.",
        },
        "parts": [
            _make_part(
                "cassette_shell",
                "UL 94 V-0 PC/ABS Case",
                "Flame-retardant outer shell with splash sealing and rounded wearer corners.",
                "outer",
                "box",
                [0, 0, 0],
                [150, 54, 102],
                "#d8cfc0",
                support_parent="chassis_tray",
                cutaway_hide=True,
            ),
            _make_part(
                "chassis_tray",
                "Insulated Pelvic Bay Tray",
                "Locks the cassette onto the waist frame where carried weight costs least energy.",
                "structure",
                "box",
                [0, -24, 0],
                [144, 8, 96],
                "#52606d",
                support_parent="root",
            ),
            _make_part(
                "skin_pad",
                "EVA Thermal Spacer Pad",
                "Keeps warm power parts buffered so the surface touching skin stays comfortable.",
                "structure",
                "box",
                [0, -30, 0],
                [138, 6, 90],
                "#9fb3c8",
                support_parent="chassis_tray",
            ),
            _make_part(
                "cell_bank_a",
                "LiFePO4 Cell Bank (1–8S)",
                "Stable chemistry pack storing energy with low thermal-runaway risk.",
                "interior",
                "box",
                [-26, 0, 0],
                [56, 36, 78],
                "#2e86ab",
                support_parent="chassis_tray",
                anim={"kind": "heat_pulse"},
            ),
            _make_part(
                "cell_bank_b",
                "LiFePO4 Cell Bank (9–15S)",
                "Completes the 48 V stack for efficient low-current joint cables.",
                "interior",
                "box",
                [32, 0, 0],
                [52, 36, 78],
                "#3b9ab2",
                support_parent="chassis_tray",
                anim={"kind": "heat_pulse"},
            ),
            _make_part(
                "copper_busbar",
                "Copper Interconnect Busbar",
                "Carries high surge current across banks with minimal voltage drop.",
                "interior",
                "box",
                [3, 20, 0],
                [88, 4, 24],
                "#c46a2b",
                support_parent="cell_bank_a",
                anim={"kind": "heat_pulse"},
            ),
            _make_part(
                "smart_bms",
                "Smart BMS Board",
                "Monitors every cell voltage, pack temperature, and safe charging state.",
                "interior",
                "box",
                [0, 12, -36],
                [98, 18, 8],
                "#1f6f54",
                support_parent="chassis_tray",
                anim={"kind": "led_pulse"},
            ),
            _make_part(
                "main_fuse",
                "Main Bolt-Down Fuse",
                "Breaks short-circuit fault current immediately before cables overheat.",
                "interior",
                "cylinder",
                [-56, 12, 26],
                [16, 14, 16],
                "#d9534f",
                support_parent="chassis_tray",
            ),
            _make_part(
                "charge_interlock",
                "AC Charge Interlock Plug",
                "Locks out motor motion whenever a wall charger is connected.",
                "structure",
                "box",
                [60, 8, 30],
                [18, 16, 22],
                "#f39c12",
                support_parent="chassis_tray",
            ),
        ],
        "steps": [
            {
                "id": "bat_shell",
                "title": "Waist Placement",
                "caption": "Placing the heavy battery near the waist keeps leg swing light and reduces effort per step.",
                "focus_parts": ["cassette_shell", "skin_pad"],
                "cutaway_pct": 0,
                "control_val": 20,
                "camera_yaw_deg": 32,
                "camera_pitch_deg": 24,
            },
            {
                "id": "bat_cells",
                "title": "15S Cell Stack",
                "caption": "Two stable cell banks join in series to reach 48 V, cutting wire heat during uphill steps.",
                "focus_parts": ["cell_bank_a", "cell_bank_b", "copper_busbar"],
                "cutaway_pct": 70,
                "control_val": 55,
                "camera_yaw_deg": 38,
                "camera_pitch_deg": 30,
            },
            {
                "id": "bat_bms",
                "title": "Smart Cell Guard",
                "caption": "The BMS watches every cell group for heat, overcharge, or drain imbalance at all times.",
                "focus_parts": ["smart_bms"],
                "cutaway_pct": 100,
                "control_val": 75,
                "camera_yaw_deg": -155,
                "camera_pitch_deg": 20,
            },
            {
                "id": "bat_fuse",
                "title": "Fuse & Interlock",
                "caption": "A main fuse stops short circuits while the charge plug locks motors off during recharging.",
                "focus_parts": ["main_fuse", "charge_interlock"],
                "cutaway_pct": 100,
                "control_val": 90,
                "camera_yaw_deg": 18,
                "camera_pitch_deg": 22,
            },
        ],
        "side_boxes": [
            {
                "title": "Why Not on the Ankles?",
                "caption": "Moving just one kilogram from the foot up to the waist saves substantial walking energy.",
                "source_title": "Mooney Augmentation Factor (2014)",
                "source_path": "docs/02-biomechanics-energetics-and-power-output.md",
                "source_quote": "발에서 `1.0 kg`을 빼고 허리로 옮기면 `14.8 − 3.3 =` **`11.5 W`**의 대사 비용 페널티를 즉시 절약합니다.",
            },
            {
                "title": "Medical Pack Protection",
                "caption": "Certified battery design pairs a Smart BMS and main fuse with a wall-charger motion lockout.",
                "source_title": "Global Electrical Safety Invariants",
                "source_path": "docs/SKILLS-SPECIFICATION.md",
                "source_quote": "**IEC 62133-2** 배터리 팩 + Smart BMS + 주 퓨즈, AC 충전기 모션 인터록",
            },
        ],
        "facts": [
            {
                "text": "Motor drivers sized behind the pack enforce voltage-headroom margins and Kelvin current-sensing shunts.",
                "source_title": "PCB & Motor Driver Invariants",
                "source_path": "docs/SKILLS-SPECIFICATION.md",
                "source_quote": "`V_DS ≥ 1.5 × V_clamp`, 4선 켈빈 션트(`≥ 2×` 정격), 데드타임 `100–300 ns`",
            },
            {
                "text": "Patient-contact surfaces must stay cool enough to satisfy medical touch-temperature ceilings.",
                "source_title": "Thermal Safety Constraint",
                "source_path": "docs/06-electric-motor-and-driver-physics-research.md",
                "source_quote": "실제 착용 로봇 표면 온도는 `IEC 60601-1` `≤ 41–43°C` 별도 제약",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
    "foot_grf_sensor": {
        "schema_version": SCHEMA_VERSION,
        "id": "foot_grf_sensor",
        "title": "3-Zone Footplate GRF Sensor",
        "subtitle": "Heel / Midfoot / Forefoot Load Cells with Local Digitizing",
        "audience": "Patient, Caregiver, Therapist & Controls Engineer",
        "intro": (
            "Tiny force cells under the heel, arch, and toe detect every landing "
            "and push-off. Because raw sensor signals are fragile, a small board "
            "inside the foot converts them into noise-proof packets before climbing the leg."
        ),
        "control": {
            "name": "Gait Stance Phase",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 25,
            "effect": "Rolls body weight smoothly from heel strike (0%) to toe-off (100%).",
        },
        "parts": [
            _make_part(
                "rubber_sole",
                "Anti-Slip Outsole",
                "Grips indoor floors and shields the load sensors from impact grit.",
                "outer",
                "box",
                [0, -14, 0],
                [172, 8, 72],
                "#495057",
                support_parent="alu_footplate",
                cutaway_hide=True,
            ),
            _make_part(
                "insole_cover",
                "Comfort Top Insole",
                "Spreads pressure evenly beneath the shoe while transferring vertical load.",
                "outer",
                "box",
                [0, 12, 0],
                [168, 7, 68],
                "#d8cfc0",
                support_parent="alu_footplate",
                cutaway_hide=True,
            ),
            _make_part(
                "alu_footplate",
                "Al 7075 Rigid Footplate",
                "Carries patient weight cleanly across all three calibrated load zones.",
                "structure",
                "box",
                [0, 0, 0],
                [166, 8, 66],
                "#6d7a89",
                support_parent="root",
            ),
            _make_part(
                "heel_cell",
                "Heel Load Cell Zone",
                "Catches initial heel contact to confirm safe stance loading.",
                "moving",
                "cylinder",
                [-58, 6, 0],
                [30, 8, 30],
                "#2e86ab",
                support_parent="alu_footplate",
                anim={"kind": "grf_zone", "phase": 0.12},
            ),
            _make_part(
                "midfoot_cell",
                "Midfoot Load Cell Zone",
                "Tracks flat-foot rollover as body weight glides forward.",
                "moving",
                "cylinder",
                [-2, 6, 0],
                [30, 8, 30],
                "#1f9d8b",
                support_parent="alu_footplate",
                anim={"kind": "grf_zone", "phase": 0.50},
            ),
            _make_part(
                "forefoot_cell",
                "Forefoot Load Cell Zone",
                "Detects toe push-off so the swing leg lifts at the right moment.",
                "moving",
                "cylinder",
                [56, 6, 0],
                [30, 8, 30],
                "#e67e22",
                support_parent="alu_footplate",
                anim={"kind": "grf_zone", "phase": 0.85},
            ),
            _make_part(
                "analog_trace_short",
                "Ultra-Short Analog Lead",
                "Stays under 6 cm inside the sole so motor PWM noise cannot ruin signals.",
                "interior",
                "cable",
                [-28, 1, 20],
                [60, 4, 4],
                "#c46a2b",
                support_parent="alu_footplate",
            ),
            _make_part(
                "foot_grf_pcb",
                "FootGRF 4L Digitizer PCB",
                "Amplifies and packs heel, mid, toe, and center-of-pressure into 20 bytes.",
                "interior",
                "box",
                [-6, 1, -18],
                [46, 5, 22],
                "#1f6f54",
                support_parent="alu_footplate",
                anim={"kind": "led_pulse"},
            ),
            _make_part(
                "diff_bus_cable",
                "Differential RS-422 / CAN-FD",
                "Carries CRC-protected digital packets safely past moving ankle joints.",
                "interior",
                "cable",
                [-72, 16, -18],
                [10, 28, 10],
                "#f39c12",
                support_parent="foot_grf_pcb",
            ),
        ],
        "steps": [
            {
                "id": "grf_sole",
                "title": "Hidden in the Sole",
                "caption": "Smooth insole and grippy rubber cover the sensing plate so it feels like a normal shoe insert.",
                "focus_parts": ["insole_cover", "rubber_sole"],
                "cutaway_pct": 0,
                "control_val": 10,
                "camera_yaw_deg": 28,
                "camera_pitch_deg": 26,
            },
            {
                "id": "grf_zones",
                "title": "Three Force Zones",
                "caption": "Weight rolls from heel to arch to toe, lighting each load cell in exact step order.",
                "focus_parts": ["heel_cell", "midfoot_cell", "forefoot_cell"],
                "cutaway_pct": 75,
                "control_val": 50,
                "camera_yaw_deg": 12,
                "camera_pitch_deg": 42,
            },
            {
                "id": "grf_digitize",
                "title": "Digitize Locally",
                "caption": "A tiny board inside the sole converts weak millivolt signals before they leave the foot.",
                "focus_parts": ["analog_trace_short", "foot_grf_pcb"],
                "cutaway_pct": 100,
                "control_val": 75,
                "camera_yaw_deg": -135,
                "camera_pitch_deg": 32,
            },
            {
                "id": "grf_bus",
                "title": "Cross Joints Safely",
                "caption": "Only tough differential digital cables cross the ankle to reach the central waist board.",
                "focus_parts": ["diff_bus_cable"],
                "cutaway_pct": 100,
                "control_val": 90,
                "camera_yaw_deg": -55,
                "camera_pitch_deg": 24,
            },
        ],
        "side_boxes": [
            {
                "title": "Why Not Run I2C Up the Leg?",
                "caption": "Short board-level links pick up interference and fail capacitance limits when stretched across joints.",
                "source_title": "Joint-to-Central Sensor Bus Spec",
                "source_path": "docs/10-joint-to-central-sensor-bus-architecture.md",
                "source_quote": "단일종단 보드 내 통신(`I2C`, `SPI`, `UART TTL`, 아날로그 원시 신호)은 **절대 움직이는 관절이나 긴 케이블로 빼지 않습니다.**",
            },
            {
                "title": "Keep Analog Leads Tiny",
                "caption": "Raw load-cell millivolts drown in electrical noise when routed next to 48 V motor power lines.",
                "source_title": "Analog Raw Distance Limit",
                "source_path": "docs/10-joint-to-central-sensor-bus-architecture.md",
                "source_quote": "48 V/50 A PWM 옆 통과 시 SNR 붕괴",
            },
        ],
        "facts": [
            {
                "text": "I2C lines hit their 400 pF capacitance ceiling quickly, keeping them strictly inside a single PCB.",
                "source_title": "I2C Physical Limit",
                "source_path": "docs/10-joint-to-central-sensor-bus-architecture.md",
                "source_quote": "**총 버스 정전용량 `≤ 400 pF`** (`100 pF/m + 노드당 10 pF`), 모터 노이즈에 극도로 취약, 관절 횡단 금지",
            },
            {
                "text": "Each 20-byte FootGRF packet bundles heel, midfoot, forefoot forces, and center-of-pressure coordinates.",
                "source_title": "FootGRF Binary Frame Spec",
                "source_path": "docs/10-joint-to-central-sensor-bus-architecture.md",
                "source_quote": "`heel_n(2B)`, `midfoot_n(2B)`, `forefoot_n(2B)`, `cop_x_mm(2B)`, `cop_y_mm(2B)`",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
    "bowden_hip_drive": {
        "schema_version": SCHEMA_VERSION,
        "id": "bowden_hip_drive",
        "title": "Bowden Cable Daily Hip Drive",
        "subtitle": "Waist-Mounted Winch Pulling Lightweight Soft Exosuit Straps",
        "audience": "Daily-Wear User, Caregiver & Therapist",
        "intro": (
            "Instead of bolting heavy motors onto the legs, a light waist pack pulls "
            "flexible cables hidden inside fabric sleeves. Soft straps share the pull "
            "gently across the thigh to help each forward step."
        ),
        "control": {
            "name": "Hip Flexion Assist",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 50,
            "effect": "Spins the waist winch and tensions the flexible Bowden tendon line.",
        },
        "parts": [
            _make_part(
                "waist_cover",
                "Fabric-Wrapped Waist Shell",
                "Hides the compact winch under clothing with soft foam against the back.",
                "outer",
                "box",
                [0, 32, 0],
                [122, 42, 66],
                "#d8cfc0",
                support_parent="waist_frame",
                cutaway_hide=True,
            ),
            _make_part(
                "waist_frame",
                "Carbon Waist Anchor",
                "Holds the winch steady around the hips so cable force lifts the leg cleanly.",
                "structure",
                "box",
                [0, 32, 0],
                [112, 30, 56],
                "#52606d",
                support_parent="root",
            ),
            _make_part(
                "winch_motor",
                "Compact Brushless Motor",
                "Delivers brief, timed flexion pulses without heavy leg hardware.",
                "interior",
                "cylinder",
                [-26, 32, 0],
                [38, 30, 38],
                "#2e86ab",
                support_parent="waist_frame",
                anim={"kind": "spin_y", "ratio": 3.0},
            ),
            _make_part(
                "capstan_spool",
                "Cable Capstan Spool",
                "Winds the inner wire cleanly to pull upward on the thigh cuff.",
                "moving",
                "cylinder",
                [24, 32, 0],
                [34, 22, 34],
                "#e0a458",
                support_parent="winch_motor",
                anim={"kind": "spin_y", "ratio": -2.0},
            ),
            _make_part(
                "bowden_sheath",
                "Flexible Outer Sheath",
                "Guides the inner wire smoothly around hip curves while resisting buckling.",
                "structure",
                "cable",
                [24, -6, 12],
                [12, 62, 12],
                "#3e4c59",
                support_parent="waist_frame",
            ),
            _make_part(
                "inner_tendon",
                "Inner Steel / Dyneema Cable",
                "Slides inside the sheath to carry pure pulling force down to the thigh.",
                "moving",
                "cable",
                [24, -10, 12],
                [5, 76, 5],
                "#c46a2b",
                support_parent="capstan_spool",
                anim={"kind": "tension_glow"},
            ),
            _make_part(
                "load_cell_link",
                "Inline Tension Sensor",
                "Measures real pulling force at the strap so assist stays soft and predictable.",
                "interior",
                "box",
                [24, -36, 12],
                [18, 12, 14],
                "#1f6f54",
                support_parent="thigh_cuff",
                anim={"kind": "led_pulse"},
            ),
            _make_part(
                "thigh_cuff",
                "Soft Textile Thigh Cuff",
                "Spreads assist pull across a wide pad to stay comfortable on the skin.",
                "structure",
                "ring",
                [0, -48, 0],
                [84, 22, 66],
                "#6d8ea0",
                support_parent="bowden_sheath",
            ),
        ],
        "steps": [
            {
                "id": "bow_pack",
                "title": "Hidden at the Waist",
                "caption": "Keeping motors up at the hip makes the suit light enough to wear under everyday clothes.",
                "focus_parts": ["waist_cover", "waist_frame"],
                "cutaway_pct": 0,
                "control_val": 15,
                "camera_yaw_deg": 32,
                "camera_pitch_deg": 20,
            },
            {
                "id": "bow_spool",
                "title": "Timed Pull Pulse",
                "caption": "As your step begins, the small motor spins the spool to wind a short burst of cable tension.",
                "focus_parts": ["winch_motor", "capstan_spool"],
                "cutaway_pct": 70,
                "control_val": 60,
                "camera_yaw_deg": 40,
                "camera_pitch_deg": 28,
            },
            {
                "id": "bow_sheath",
                "title": "Flexible Route",
                "caption": "The inner tendon glides inside a curved outer tube so it bends naturally with every stride.",
                "focus_parts": ["bowden_sheath", "inner_tendon"],
                "cutaway_pct": 100,
                "control_val": 85,
                "camera_yaw_deg": 25,
                "camera_pitch_deg": 18,
            },
            {
                "id": "bow_cuff",
                "title": "Gentle Strap Delivery",
                "caption": "An inline sensor verifies pull force before the wide fabric cuff helps lift the thigh forward.",
                "focus_parts": ["load_cell_link", "thigh_cuff"],
                "cutaway_pct": 100,
                "control_val": 100,
                "camera_yaw_deg": -28,
                "camera_pitch_deg": -10,
            },
        ],
        "side_boxes": [
            {
                "title": "Soft Tissue Absorbs Energy",
                "caption": "Fabric and skin compress first, so controllers apply slight pre-tension and early timing.",
                "source_title": "Yandell et al. (2017) Interface Loss",
                "source_path": "docs/02-biomechanics-energetics-and-power-output.md",
                "source_quote": "초기 부하 구간(loading phase)에서 장치 엔드이펙터 일률의 약 **`55%`가 피부·연부조직·스트랩 변형에 흡수**됩니다.",
            },
            {
                "title": "Net Work Across a Stride",
                "caption": "Elastic recoil returns part of the stretch, leaving roughly three-quarters as useful push.",
                "source_title": "Yandell et al. (2017) Stride Efficiency",
                "source_path": "docs/02-biomechanics-energetics-and-power-output.md",
                "source_quote": "전체 보폭 주기 기준 실제 관절 증강에 기여하는 순 일(net work)은 약 **`75%`**이며 약 **`25%`는 손실 또는 위상 지연**됩니다.",
            },
        ],
        "facts": [
            {
                "text": "Light hip-flexion pulses averted indoor freezing of gait completely in a landmark Parkinson's study.",
                "source_title": "Kim et al. (2024, Nature Medicine)",
                "source_path": "docs/01-gait-disorders-clinical-research.md",
                "source_quote": "실내 보행 중 동결 시간 비율: **`39 ± 16%` → `0%`** (즉각 제거)",
            },
            {
                "text": "Heavy ankle hardware punishes walking economy severely compared with waist-mounted packs.",
                "source_title": "Browning et al. (2007) Distal Mass",
                "source_path": "docs/02-biomechanics-energetics-and-power-output.md",
                "source_quote": "양쪽 발에 각 `2 kg`씩(총 `4 kg`)만 추가해도 보행 순 대사율(net metabolic rate)이 **`~34%` 증가**합니다",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
    "crossed_roller_bearing": {
        "schema_version": SCHEMA_VERSION,
        "id": "crossed_roller_bearing",
        "title": "THK RB9016 Crossed-Roller Bearing",
        "subtitle": "Alternating ±45° Rollers Resisting Overturning Gait Moments",
        "audience": "Mechanical Reviewer, Therapist & Clinical Engineer",
        "intro": (
            "A single cantilevered joint must resist bending, sideways force, and "
            "spinning torque all at once. Alternating cylindrical rollers tilted at "
            "45 degrees hold those forces smoothly inside one compact steel ring."
        ),
        "control": {
            "name": "Moment Load & Rotation",
            "unit": "%",
            "min": 0,
            "max": 100,
            "default": 50,
            "effect": "Rotates the inner ring and highlights alternating load-sharing rollers.",
        },
        "parts": [
            _make_part(
                "lip_seal_top",
                "Top Rubber Lip Seal",
                "Keeps lint and moisture out while holding grease around the rollers.",
                "outer",
                "ring",
                [0, 10, 0],
                [118, 4, 92],
                "#495057",
                support_parent="outer_race",
                cutaway_hide=True,
            ),
            _make_part(
                "outer_cap_ring",
                "Outer Clamp Flange",
                "Locks the outer ring into the joint housing without distorting the raceway.",
                "outer",
                "ring",
                [0, 12, 0],
                [128, 6, 102],
                "#d8cfc0",
                support_parent="outer_race",
                cutaway_hide=True,
            ),
            _make_part(
                "outer_race",
                "Hardened Outer Race",
                "Split precision steel track bolted to the stationary leg frame.",
                "structure",
                "ring",
                [0, 0, 0],
                [120, 16, 100],
                "#6d7a89",
                support_parent="root",
            ),
            _make_part(
                "roller_set",
                "Alternating ±45° Rollers",
                "Crossed steel cylinders share push, pull, and tipping moments in one row.",
                "moving",
                "roller_ring",
                [0, 0, 0],
                [102, 12, 86],
                "#e0a458",
                support_parent="outer_race",
                anim={"kind": "spin_y", "ratio": 1.2},
            ),
            _make_part(
                "spacer_cage",
                "Low-Friction Retainer Spacers",
                "Separate neighbors so steel rollers never rub against each other.",
                "moving",
                "ring",
                [0, 0, 0],
                [97, 8, 91],
                "#1f6f54",
                support_parent="roller_set",
                anim={"kind": "spin_y", "ratio": 1.2},
            ),
            _make_part(
                "inner_race",
                "Hardened Inner Race",
                "Turns smoothly with the output limb flange under heavy single-side loads.",
                "moving",
                "ring",
                [0, 0, 0],
                [90, 16, 70],
                "#2e86ab",
                support_parent="outer_race",
                anim={"kind": "spin_y", "ratio": 2.4},
            ),
            _make_part(
                "pcd_flange",
                "PCD 52 Output Flange",
                "Connects torque reliably to the thigh or shank tube via M5 bolts.",
                "moving",
                "ring",
                [0, -10, 0],
                [84, 8, 42],
                "#8fa3b0",
                support_parent="inner_race",
                anim={"kind": "spin_y", "ratio": 2.4},
            ),
            _make_part(
                "cable_clearance",
                "Central Wiring Clearance",
                "Leaves room down the middle for protected sensor and power cables.",
                "interior",
                "ring",
                [0, -2, 0],
                [42, 26, 30],
                "#22292f",
                support_parent="inner_race",
            ),
        ],
        "steps": [
            {
                "id": "brg_seal",
                "title": "Compact Sealed Ring",
                "caption": "From outside, the bearing looks like a slim steel washer tucked behind its rubber lip seal.",
                "focus_parts": ["lip_seal_top", "outer_cap_ring"],
                "cutaway_pct": 0,
                "control_val": 20,
                "camera_yaw_deg": 32,
                "camera_pitch_deg": 28,
            },
            {
                "id": "brg_cross",
                "title": "Crossed Rollers",
                "caption": "Neighboring rollers lean opposite ways at 45 degrees so one row blocks both sideways push and tipping.",
                "focus_parts": ["roller_set", "spacer_cage"],
                "cutaway_pct": 75,
                "control_val": 60,
                "camera_yaw_deg": 42,
                "camera_pitch_deg": 35,
            },
            {
                "id": "brg_load",
                "title": "Line Contact Strength",
                "caption": "Cylinders spread load along a line instead of a single dot, cutting denting risk during hard landings.",
                "focus_parts": ["outer_race", "inner_race"],
                "cutaway_pct": 100,
                "control_val": 95,
                "camera_yaw_deg": 18,
                "camera_pitch_deg": 30,
            },
            {
                "id": "brg_pass",
                "title": "Open Center Bore",
                "caption": "The wide middle hole keeps leg cables tucked safely inside the turning joint axis.",
                "focus_parts": ["pcd_flange", "cable_clearance"],
                "cutaway_pct": 100,
                "control_val": 45,
                "camera_yaw_deg": -30,
                "camera_pitch_deg": -22,
            },
        ],
        "side_boxes": [
            {
                "title": "Why Not a Thin Ball Bearing?",
                "caption": "A single unsupported thin ball ring flexes rapidly under cantilevered exoskeleton overturning moments.",
                "source_title": "Bearings & Drivetrain Skill Guide",
                "source_path": "skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md",
                "source_quote": "Use **THK `RB`/`RU` crossed-roller rings** on cantilevered single-bearing exoskeleton joints instead of an unsupported thin-section deep-groove ball bearing.",
            },
            {
                "title": "Static Safety Headroom",
                "caption": "Roller rings are sized with generous static reserve against accidental stumbles or hard heel strikes.",
                "source_title": "ISO 76 Static Safety Gate",
                "source_path": "skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md",
                "source_quote": "static safety factor $S_0 = C_0/P_0 \\ge 2.5$",
            },
        ],
        "facts": [
            {
                "text": "High gear ratios lower copper heat but multiply reflected rotor inertia sharply during sudden impacts.",
                "source_title": "QDD Inertia Trade-Off",
                "source_path": "docs/03-actuator-physics-mechatronics-and-kinematics.md",
                "source_quote": "감속비 $N$을 높이면 동손은 $1/N^2$로 줄지만, **반사 관성 $J_{\\text{ref}}$는 $N^2$로 폭증**해 역구동성과 충격 흡수력이 무너집니다.",
            },
            {
                "text": "Clinical rigid frames combine passive alignment joints with telescoping adjustment to offload wearer knees.",
                "source_title": "Näf Misalignment Principle",
                "source_path": "docs/03-actuator-physics-mechatronics-and-kinematics.md",
                "source_quote": "병원용 **완전마비 고강성 프레임**은 `1R+1P` 수동 자유도 + 정밀 텔레스코픽 조정으로 관절 부하를 줄이고",
            },
        ],
        "disclaimer": DISCLAIMER_TEXT,
    },
}


def get_builtin_subject(subsystem_id: str) -> dict[str, Any]:
    if subsystem_id not in BUILTIN_SUBSYSTEMS:
        valid = ", ".join(sorted(BUILTIN_SUBSYSTEMS))
        raise KeyError(f"Unknown subsystem '{subsystem_id}'. Choose one of: {valid}")
    return copy.deepcopy(BUILTIN_SUBSYSTEMS[subsystem_id])


def _is_finite_pos(val: Any) -> bool:
    return isinstance(val, (int, float)) and math.isfinite(val) and val > 0


def _is_finite_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and math.isfinite(val)


def validate_subject(subject: dict[str, Any]) -> dict[str, Any]:
    """Strictly validate a declarative cutaway subject JSON dict."""
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def err(code: str, msg: str) -> None:
        errors.append({"code": code, "message": msg})

    def warn(code: str, msg: str) -> None:
        warnings.append({"code": code, "message": msg})

    for field in ("schema_version", "id", "title", "subtitle", "audience", "intro", "control", "parts", "steps", "side_boxes", "facts", "disclaimer"):
        if field not in subject or subject[field] in (None, ""):
            err("MISSING_FIELD", f"Required field '{field}' is missing or empty.")

    intro = str(subject.get("intro", "")).strip()
    intro_words = len(intro.split()) if intro else 0
    if intro_words > MAX_INTRO_WORDS:
        err("INTRO_TOO_LONG", f"intro has {intro_words} words (limit {MAX_INTRO_WORDS}).")

    ctrl = subject.get("control") or {}
    if isinstance(ctrl, dict):
        cmin, cmax = ctrl.get("min"), ctrl.get("max")
        if not (_is_finite_num(cmin) and _is_finite_num(cmax) and cmin < cmax):
            err("INVALID_CONTROL_RANGE", "control.min must be strictly less than control.max.")
        cdef = ctrl.get("default")
        if not _is_finite_num(cdef) or (_is_finite_num(cmin) and _is_finite_num(cmax) and not (cmin <= cdef <= cmax)):
            warn("CONTROL_DEFAULT_CLAMPED", "control.default is outside [min, max].")

    parts = subject.get("parts") or []
    part_map: dict[str, dict[str, Any]] = {}
    if not isinstance(parts, list) or not (MIN_PARTS <= len(parts) <= MAX_PARTS):
        err("PART_COUNT_OUT_OF_RANGE", f"Expected {MIN_PARTS}–{MAX_PARTS} parts, got {len(parts) if isinstance(parts, list) else 'non-list'}.")
    cutaway_hide_count = 0
    interior_or_moving_count = 0
    for idx, p in enumerate(parts if isinstance(parts, list) else []):
        pid = p.get("id")
        if not pid or not isinstance(pid, str):
            err("INVALID_PART_ID", f"Part index {idx} has missing/invalid id.")
            continue
        if pid in part_map:
            err("DUPLICATE_PART_ID", f"Duplicate part id '{pid}'.")
        part_map[pid] = p
        if p.get("layer") not in VALID_LAYERS:
            err("INVALID_PART_LAYER", f"Part '{pid}' layer '{p.get('layer')}' not in {sorted(VALID_LAYERS)}.")
        if p.get("shape") not in VALID_SHAPES:
            err("INVALID_PART_SHAPE", f"Part '{pid}' shape '{p.get('shape')}' not in {sorted(VALID_SHAPES)}.")
        ctr = p.get("center_mm")
        if not (isinstance(ctr, list) and len(ctr) == 3 and all(_is_finite_num(v) for v in ctr)):
            err("INVALID_PART_CENTER", f"Part '{pid}' center_mm must be 3 finite numbers.")
        sz = p.get("size_mm")
        if not (isinstance(sz, list) and len(sz) == 3 and all(_is_finite_pos(v) for v in sz)):
            err("INVALID_PART_SIZE", f"Part '{pid}' size_mm must be 3 positive finite numbers.")
        if p.get("cutaway_hide"):
            cutaway_hide_count += 1
        if p.get("layer") in {"interior", "moving"}:
            interior_or_moving_count += 1

    if cutaway_hide_count < 1:
        err("NO_CUTAWAY_SHELL", "At least one outer part must set cutaway_hide=true.")
    if interior_or_moving_count < 2:
        err("INSUFFICIENT_INTERIOR_PARTS", "At least two interior/moving parts are required.")

    # Floating-part & cycle check via support_parent graph
    root_count = 0
    for pid, p in part_map.items():
        parent = p.get("support_parent")
        if parent == "root":
            root_count += 1
            continue
        if parent == pid:
            err("FLOATING_PART", f"Part '{pid}' cannot set support_parent to itself.")
            continue
        if not parent or parent not in part_map:
            err("FLOATING_PART", f"Part '{pid}' references unknown support_parent '{parent}'.")
            continue
        seen = {pid}
        cur = parent
        while cur != "root":
            if cur in seen:
                err("SUPPORT_CYCLE", f"Cycle detected in support_parent graph starting at '{pid}'.")
                break
            seen.add(cur)
            if cur not in part_map:
                break
            cur = part_map[cur].get("support_parent")
    if part_map and root_count < 1:
        err("NO_ROOT_SUPPORT", "At least one structural part must anchor to support_parent='root'.")

    # Guided steps check
    steps = subject.get("steps") or []
    if not isinstance(steps, list) or not (MIN_STEPS <= len(steps) <= MAX_STEPS):
        err("STEP_COUNT_OUT_OF_RANGE", f"Expected {MIN_STEPS}–{MAX_STEPS} steps, got {len(steps) if isinstance(steps, list) else 'non-list'}.")
    for s in (steps if isinstance(steps, list) else []):
        sid = s.get("id", "<unnamed>")
        focus = s.get("focus_parts") or []
        if not focus:
            warn("EMPTY_STEP_FOCUS", f"Step '{sid}' has no focus_parts.")
        for fp in focus:
            if fp not in part_map:
                err("UNKNOWN_FOCUS_PART", f"Step '{sid}' references missing part '{fp}'.")

    # Mandatory citation gate on side_boxes & facts
    side_boxes = subject.get("side_boxes") or []
    if not isinstance(side_boxes, list) or len(side_boxes) < 2:
        err("TOO_FEW_SIDE_BOXES", "At least 2 side_boxes are required.")
    for idx, box in enumerate(side_boxes if isinstance(side_boxes, list) else []):
        st = str(box.get("source_title", "")).strip()
        sp = str(box.get("source_path", "")).strip()
        sq = str(box.get("source_quote", "")).strip()
        if not st or not sp or len(sq) < MIN_QUOTE_LEN:
            err("UNSOURCED_CLAIM", f"side_boxes[{idx}] lacks source_title, source_path, or source_quote (>= {MIN_QUOTE_LEN} chars).")

    facts = subject.get("facts") or []
    if not isinstance(facts, list) or len(facts) < 2:
        err("TOO_FEW_FACTS", "At least 2 facts are required.")
    for idx, fact in enumerate(facts if isinstance(facts, list) else []):
        st = str(fact.get("source_title", "")).strip()
        sp = str(fact.get("source_path", "")).strip()
        sq = str(fact.get("source_quote", "")).strip()
        if not st or not sp or len(sq) < MIN_QUOTE_LEN:
            err("UNSOURCED_CLAIM", f"facts[{idx}] lacks source_title, source_path, or source_quote (>= {MIN_QUOTE_LEN} chars).")

    return {
        "ok": len(errors) == 0,
        "id": subject.get("id", ""),
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "part_count": len(part_map),
            "cutaway_shell_parts": cutaway_hide_count,
            "interior_or_moving_parts": interior_or_moving_count,
            "step_count": len(steps) if isinstance(steps, list) else 0,
            "intro_words": intro_words,
            "citation_count": (len(side_boxes) if isinstance(side_boxes, list) else 0)
            + (len(facts) if isinstance(facts, list) else 0),
        },
    }


_HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>__TITLE__ — Interactive Cutaway Explainer</title>
<style>
:root {
  --bg: #faf7f0;
  --paper: #fffdf8;
  --ink: #1f2933;
  --muted: #52606d;
  --line: #d9d1c2;
  --accent: #c46a2b;
  --accent-2: #1f6f54;
  --pill: rgba(255, 253, 248, 0.94);
  --warn-bg: #fff3cd;
  --warn-ink: #7a4f01;
}
body.dark {
  --bg: #11161d;
  --paper: #19212c;
  --ink: #eef2f6;
  --muted: #9fb3c8;
  --line: #2d3a4b;
  --accent: #e09145;
  --accent-2: #4cc99c;
  --pill: rgba(25, 33, 44, 0.92);
  --warn-bg: #3b2f0b;
  --warn-ink: #ffd670;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.45;
}
header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding: 18px 24px 12px;
  border-bottom: 1px solid var(--line);
  background: var(--paper);
}
header h1 { margin: 0; font-size: 1.45rem; letter-spacing: -0.02em; }
.subtitle { margin: 2px 0 6px; color: var(--muted); font-size: 0.92rem; }
.intro { margin: 0; max-width: 78ch; font-size: 0.95rem; }
.badge-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.disclaimer {
  background: var(--warn-bg);
  color: var(--warn-ink);
  font-size: 0.72rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(180, 130, 20, 0.35);
  white-space: nowrap;
}
button, input[type=range] { font: inherit; }
.btn {
  border: 1px solid var(--line);
  background: var(--paper);
  color: var(--ink);
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.85rem;
  font-weight: 600;
}
.btn.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
.btn:hover { filter: brightness(0.96); }
main {
  display: grid;
  grid-template-columns: minmax(0, 1.85fr) minmax(300px, 1fr);
  gap: 18px;
  padding: 18px 24px 28px;
  max-width: 1480px;
  margin: 0 auto;
}
@media (max-width: 960px) {
  main { grid-template-columns: 1fr; }
}
.stage-card {
  position: relative;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 8px 24px rgba(31, 41, 51, 0.08);
}
.canvas-wrap { position: relative; width: 100%; height: 500px; background: radial-gradient(circle at 50% 35%, rgba(255,255,255,0.65), rgba(226,217,201,0.45)); }
body.dark .canvas-wrap { background: radial-gradient(circle at 50% 35%, #233040, #0d131a); }
canvas { width: 100%; height: 100%; display: block; cursor: grab; }
canvas:active { cursor: grabbing; }
.overlay-labels { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
.leader-svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
.callout {
  position: absolute;
  pointer-events: auto;
  transform: translate(0, -50%);
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--pill);
  border: 1px solid var(--line);
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
  cursor: pointer;
  box-shadow: 0 2px 6px rgba(0,0,0,0.12);
}
.callout.right { transform: translate(-100%, -50%); }
.callout.active { border-color: var(--accent); background: var(--accent); color: #fff; }
.controls-bar {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  gap: 14px;
  padding: 12px 16px;
  border-top: 1px solid var(--line);
  background: var(--paper);
  align-items: center;
}
.slider-box label { display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px; }
.slider-box input[type=range] { width: 100%; accent-color: var(--accent); }
.panel {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.panel h2 { margin: 0; font-size: 1rem; border-bottom: 1px solid var(--line); padding-bottom: 6px; }
.steps-list { display: flex; flex-direction: column; gap: 8px; }
.step-item {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 9px 11px;
  cursor: pointer;
  background: transparent;
  text-align: left;
  color: var(--ink);
}
.step-item.active { border-color: var(--accent); background: rgba(196, 106, 43, 0.11); }
.step-item .step-head { font-weight: 700; font-size: 0.88rem; }
.step-item .step-cap { font-size: 0.81rem; color: var(--muted); margin-top: 2px; }
.part-card {
  border-radius: 10px;
  padding: 10px 12px;
  background: rgba(31, 111, 84, 0.08);
  border: 1px solid rgba(31, 111, 84, 0.28);
  font-size: 0.84rem;
}
.cards-row {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
}
.info-card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 13px 15px;
}
.info-card h3 { margin: 0 0 4px; font-size: 0.92rem; color: var(--accent); }
.info-card.fact h3 { color: var(--accent-2); }
.info-card p { margin: 0 0 6px; font-size: 0.84rem; }
.src { font-size: 0.72rem; color: var(--muted); border-top: 1px dashed var(--line); padding-top: 5px; }
.src code { font-size: 0.7rem; }
</style>
</head>
<body>
<header>
  <div>
    <h1 id="title"></h1>
    <div class="subtitle" id="subtitle"></div>
    <p class="intro" id="intro"></p>
  </div>
  <div class="badge-row">
    <span class="disclaimer" id="disclaimer"></span>
    <button class="btn" id="themeBtn" type="button">Dark / Light</button>
    <button class="btn" id="labelsBtn" type="button">Labels On</button>
  </div>
</header>

<main>
  <section class="stage-card">
    <div class="canvas-wrap">
      <canvas id="glCanvas" width="960" height="500"></canvas>
      <svg class="leader-svg" id="leaderSvg"></svg>
      <div class="overlay-labels" id="labelsLayer"></div>
    </div>
    <div class="controls-bar">
      <div class="slider-box">
        <label for="cutawaySlider"><span>Cutaway Open</span><span id="cutawayVal">60%</span></label>
        <input id="cutawaySlider" type="range" min="0" max="100" value="60" />
      </div>
      <div class="slider-box">
        <label for="controlSlider"><span id="controlLabel">Control</span><span id="controlVal">50</span></label>
        <input id="controlSlider" type="range" min="0" max="100" value="50" />
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn primary" id="playBtn" type="button">Play Story</button>
        <button class="btn" id="resetBtn" type="button">Reset</button>
      </div>
    </div>
  </section>

  <aside class="panel">
    <h2>Guided Story</h2>
    <div class="steps-list" id="stepsList"></div>
    <h2>Selected Part</h2>
    <div class="part-card" id="partCard">Click any label or step to inspect how each component supports the subsystem.</div>
    <div style="font-size:0.76rem;color:var(--muted);" id="controlEffect"></div>
  </aside>

  <section class="cards-row" id="sideBoxesRow"></section>
  <section class="cards-row" id="factsRow"></section>
</main>

<script>
const SUBJECT = __SUBJECT_JSON__;

(function () {
  "use strict";

  const elTitle = document.getElementById("title");
  const elSubtitle = document.getElementById("subtitle");
  const elIntro = document.getElementById("intro");
  const elDisclaimer = document.getElementById("disclaimer");
  const elControlLabel = document.getElementById("controlLabel");
  const elControlVal = document.getElementById("controlVal");
  const elControlEffect = document.getElementById("controlEffect");
  const elCutawaySlider = document.getElementById("cutawaySlider");
  const elCutawayVal = document.getElementById("cutawayVal");
  const elControlSlider = document.getElementById("controlSlider");
  const elPlayBtn = document.getElementById("playBtn");
  const elResetBtn = document.getElementById("resetBtn");
  const elThemeBtn = document.getElementById("themeBtn");
  const elLabelsBtn = document.getElementById("labelsBtn");
  const elStepsList = document.getElementById("stepsList");
  const elPartCard = document.getElementById("partCard");
  const elLabelsLayer = document.getElementById("labelsLayer");
  const elLeaderSvg = document.getElementById("leaderSvg");
  const elSideBoxes = document.getElementById("sideBoxesRow");
  const elFacts = document.getElementById("factsRow");
  const canvas = document.getElementById("glCanvas");

  elTitle.textContent = SUBJECT.title;
  elSubtitle.textContent = SUBJECT.subtitle + " · Audience: " + SUBJECT.audience;
  elIntro.textContent = SUBJECT.intro;
  elDisclaimer.textContent = SUBJECT.disclaimer;
  elControlLabel.textContent = SUBJECT.control.name;
  elControlSlider.min = String(SUBJECT.control.min);
  elControlSlider.max = String(SUBJECT.control.max);
  elControlSlider.value = String(SUBJECT.control.default);
  elControlEffect.textContent = "Control: " + SUBJECT.control.effect;

  const state = {
    cutaway: 60,
    control: Number(SUBJECT.control.default),
    stepIdx: 0,
    yaw: 0.56,
    pitch: 0.42,
    targetYaw: 0.56,
    targetPitch: 0.42,
    dist: 270,
    dragging: false,
    lastX: 0,
    lastY: 0,
    playing: false,
    showLabels: true,
    selectedPartId: null,
    storyTimer: 0,
    phase: 0,
  };

  // URL query overrides for deterministic headless QA captures (?cutaway=65&step=2&control=80)
  const params = new URLSearchParams(window.location.search);
  if (params.has("step")) {
    const si = Math.max(0, Math.min(SUBJECT.steps.length - 1, parseInt(params.get("step"), 10) || 0));
    state.stepIdx = si;
    const st = SUBJECT.steps[si];
    state.cutaway = st.cutaway_pct;
    state.control = st.control_val;
    state.yaw = state.targetYaw = (st.camera_yaw_deg * Math.PI) / 180;
    state.pitch = state.targetPitch = (st.camera_pitch_deg * Math.PI) / 180;
  }
  if (params.has("cutaway")) {
    state.cutaway = Math.max(0, Math.min(100, parseFloat(params.get("cutaway")) || 0));
  }
  if (params.has("control")) {
    state.control = Math.max(SUBJECT.control.min, Math.min(SUBJECT.control.max, parseFloat(params.get("control")) || 0));
  }

  function syncSliders() {
    elCutawaySlider.value = String(Math.round(state.cutaway));
    elCutawayVal.textContent = Math.round(state.cutaway) + "%";
    elControlSlider.value = String(Math.round(state.control));
    elControlVal.textContent = Math.round(state.control) + " " + (SUBJECT.control.unit || "");
  }
  syncSliders();

  function selectPart(pid) {
    state.selectedPartId = pid;
    const part = SUBJECT.parts.find((p) => p.id === pid);
    if (!part) return;
    elPartCard.innerHTML =
      "<strong>" + part.name + "</strong> <span style='opacity:0.7'>(" + part.layer + ")</span><br>" +
      part.role + "<br><span style='font-size:0.75rem;opacity:0.75'>Support: " + part.support_parent + "</span>";
  }

  function applyStep(idx) {
    state.stepIdx = idx;
    const st = SUBJECT.steps[idx];
    state.cutaway = st.cutaway_pct;
    state.control = st.control_val;
    state.targetYaw = (st.camera_yaw_deg * Math.PI) / 180;
    state.targetPitch = (st.camera_pitch_deg * Math.PI) / 180;
    if (st.focus_parts && st.focus_parts.length) {
      selectPart(st.focus_parts[0]);
    }
    syncSliders();
    renderSteps();
  }

  function renderSteps() {
    elStepsList.innerHTML = "";
    SUBJECT.steps.forEach((st, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "step-item" + (i === state.stepIdx ? " active" : "");
      btn.innerHTML = "<div class='step-head'>" + (i + 1) + ". " + st.title + "</div><div class='step-cap'>" + st.caption + "</div>";
      btn.addEventListener("click", () => {
        state.playing = false;
        elPlayBtn.textContent = "Play Story";
        applyStep(i);
      });
      elStepsList.appendChild(btn);
    });
  }
  renderSteps();

  function renderCitations() {
    SUBJECT.side_boxes.forEach((box) => {
      const card = document.createElement("div");
      card.className = "info-card";
      card.innerHTML = "<h3>" + box.title + "</h3><p>" + box.caption + "</p><div class='src'>Source: <strong>" + box.source_title + "</strong> · <code>" + box.source_path + "</code></div>";
      elSideBoxes.appendChild(card);
    });
    SUBJECT.facts.forEach((fact, idx) => {
      const card = document.createElement("div");
      card.className = "info-card fact";
      card.innerHTML = "<h3>Verified Fact " + (idx + 1) + "</h3><p>" + fact.text + "</p><div class='src'>Source: <strong>" + fact.source_title + "</strong> · <code>" + fact.source_path + "</code></div>";
      elFacts.appendChild(card);
    });
  }
  renderCitations();
  if (SUBJECT.steps[state.stepIdx] && SUBJECT.steps[state.stepIdx].focus_parts.length) {
    selectPart(SUBJECT.steps[state.stepIdx].focus_parts[0]);
  }

  elCutawaySlider.addEventListener("input", () => {
    state.cutaway = Number(elCutawaySlider.value);
    syncSliders();
  });
  elControlSlider.addEventListener("input", () => {
    state.control = Number(elControlSlider.value);
    syncSliders();
  });
  elPlayBtn.addEventListener("click", () => {
    state.playing = !state.playing;
    elPlayBtn.textContent = state.playing ? "Pause Story" : "Play Story";
    state.storyTimer = 0;
  });
  elResetBtn.addEventListener("click", () => {
    state.playing = false;
    elPlayBtn.textContent = "Play Story";
    applyStep(0);
  });
  elThemeBtn.addEventListener("click", () => {
    document.body.classList.toggle("dark");
  });
  elLabelsBtn.addEventListener("click", () => {
    state.showLabels = !state.showLabels;
    elLabelsBtn.textContent = state.showLabels ? "Labels On" : "Labels Off";
  });

  canvas.addEventListener("pointerdown", (e) => {
    state.dragging = true;
    state.lastX = e.clientX;
    state.lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!state.dragging) return;
    const dx = e.clientX - state.lastX;
    const dy = e.clientY - state.lastY;
    state.lastX = e.clientX;
    state.lastY = e.clientY;
    state.yaw += dx * 0.009;
    state.pitch = Math.max(-1.2, Math.min(1.25, state.pitch + dy * 0.008));
    state.targetYaw = state.yaw;
    state.targetPitch = state.pitch;
  });
  canvas.addEventListener("pointerup", () => { state.dragging = false; });
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    state.dist = Math.max(150, Math.min(460, state.dist + e.deltaY * 0.25));
  }, { passive: false });

  // WebGL 1.0 renderer setup (offline zero-dependency)
  const gl = canvas.getContext("webgl", { antialias: true, alpha: true, preserveDrawingBuffer: true });
  const vsSrc = [
    "attribute vec3 aPos;",
    "attribute vec3 aNorm;",
    "uniform mat4 uMVP;",
    "uniform mat4 uModel;",
    "varying vec3 vNorm;",
    "varying vec3 vWorldPos;",
    "void main(){",
    "  vec4 wp = uModel * vec4(aPos, 1.0);",
    "  vWorldPos = wp.xyz;",
    "  vNorm = normalize(mat3(uModel) * aNorm);",
    "  gl_Position = uMVP * vec4(aPos, 1.0);",
    "}",
  ].join("\\n");
  const fsSrc = [
    "precision mediump float;",
    "uniform vec3 uColor;",
    "uniform float uAlpha;",
    "uniform vec3 uLightDir;",
    "uniform vec3 uEye;",
    "uniform float uHighlight;",
    "varying vec3 vNorm;",
    "varying vec3 vWorldPos;",
    "void main(){",
    "  vec3 n = normalize(vNorm);",
    "  float diff = max(dot(n, normalize(uLightDir)), 0.0);",
    "  float fill = max(dot(n, normalize(vec3(-0.6, 0.2, -0.5))), 0.0);",
    "  vec3 v = normalize(uEye - vWorldPos);",
    "  vec3 h = normalize(normalize(uLightDir) + v);",
    "  float spec = pow(max(dot(n, h), 0.0), 32.0) * 0.35;",
    "  float rim = pow(1.0 - max(dot(n, v), 0.0), 2.5) * 0.22;",
    "  vec3 col = uColor * (0.34 + 0.62 * diff + 0.22 * fill) + vec3(spec) + vec3(rim * 0.9);",
    "  col = mix(col, vec3(1.0, 0.85, 0.45), uHighlight * 0.32);",
    "  gl_FragColor = vec4(col, uAlpha);",
    "}",
  ].join("\\n");

  function compileShader(type, src) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(s) || "shader error");
    }
    return s;
  }

  let prog = null;
  let loc = {};
  if (gl) {
    prog = gl.createProgram();
    gl.attachShader(prog, compileShader(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(prog, compileShader(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(prog);
    gl.useProgram(prog);
    loc = {
      aPos: gl.getAttribLocation(prog, "aPos"),
      aNorm: gl.getAttribLocation(prog, "aNorm"),
      uMVP: gl.getUniformLocation(prog, "uMVP"),
      uModel: gl.getUniformLocation(prog, "uModel"),
      uColor: gl.getUniformLocation(prog, "uColor"),
      uAlpha: gl.getUniformLocation(prog, "uAlpha"),
      uLightDir: gl.getUniformLocation(prog, "uLightDir"),
      uEye: gl.getUniformLocation(prog, "uEye"),
      uHighlight: gl.getUniformLocation(prog, "uHighlight"),
    };
  }

  function hexToRgb(hex) {
    const s = (hex || "#888888").replace("#", "");
    return [
      parseInt(s.slice(0, 2), 16) / 255,
      parseInt(s.slice(2, 4), 16) / 255,
      parseInt(s.slice(4, 6), 16) / 255,
    ];
  }

  function pushQuad(pos, norm, p0, p1, p2, p3, n) {
    pos.push(...p0, ...p1, ...p2, ...p0, ...p2, ...p3);
    for (let i = 0; i < 6; i++) norm.push(...n);
  }

  function buildBoxMesh(sx, sy, sz) {
    const x = sx / 2, y = sy / 2, z = sz / 2;
    const pos = [], norm = [];
    pushQuad(pos, norm, [-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z],[0,0,1]);
    pushQuad(pos, norm, [x,-y,-z],[-x,-y,-z],[-x,y,-z],[x,y,-z],[0,0,-1]);
    pushQuad(pos, norm, [-x,y,z],[x,y,z],[x,y,-z],[-x,y,-z],[0,1,0]);
    pushQuad(pos, norm, [-x,-y,-z],[x,-y,-z],[x,-y,z],[-x,-y,z],[0,-1,0]);
    pushQuad(pos, norm, [x,-y,z],[x,-y,-z],[x,y,-z],[x,y,z],[1,0,0]);
    pushQuad(pos, norm, [-x,-y,-z],[-x,-y,z],[-x,y,z],[-x,y,-z],[-1,0,0]);
    return { pos: new Float32Array(pos), norm: new Float32Array(norm) };
  }

  function buildCylinderMesh(rOut, rIn, h, segs, halfCut) {
    const pos = [], norm = [];
    const hy = h / 2;
    const maxA = halfCut ? Math.PI * 1.18 : Math.PI * 2;
    const startA = halfCut ? -Math.PI * 0.59 : 0;
    for (let i = 0; i < segs; i++) {
      const a0 = startA + (i / segs) * maxA;
      const a1 = startA + ((i + 1) / segs) * maxA;
      const c0 = Math.cos(a0), s0 = Math.sin(a0);
      const c1 = Math.cos(a1), s1 = Math.sin(a1);
      const nm = [Math.cos((a0 + a1) / 2), 0, Math.sin((a0 + a1) / 2)];
      pushQuad(pos, norm, [rOut*c0,-hy,rOut*s0],[rOut*c1,-hy,rOut*s1],[rOut*c1,hy,rOut*s1],[rOut*c0,hy,rOut*s0], nm);
      if (rIn > 0.2) {
        const ni = [-nm[0], 0, -nm[2]];
        pushQuad(pos, norm, [rIn*c1,-hy,rIn*s1],[rIn*c0,-hy,rIn*s0],[rIn*c0,hy,rIn*s0],[rIn*c1,hy,rIn*s1], ni);
        pushQuad(pos, norm, [rIn*c0,hy,rIn*s0],[rOut*c0,hy,rOut*s0],[rOut*c1,hy,rOut*s1],[rIn*c1,hy,rIn*s1], [0,1,0]);
        pushQuad(pos, norm, [rOut*c0,-hy,rOut*s0],[rIn*c0,-hy,rIn*s0],[rIn*c1,-hy,rIn*s1],[rOut*c1,-hy,rOut*s1], [0,-1,0]);
      } else {
        pos.push(0,hy,0, rOut*c0,hy,rOut*s0, rOut*c1,hy,rOut*s1);
        norm.push(0,1,0, 0,1,0, 0,1,0);
        pos.push(0,-hy,0, rOut*c1,-hy,rOut*s1, rOut*c0,-hy,rOut*s0);
        norm.push(0,-1,0, 0,-1,0, 0,-1,0);
      }
    }
    if (halfCut && rIn > 0.2) {
      [startA, startA + maxA].forEach((a, idx) => {
        const c = Math.cos(a), s = Math.sin(a);
        const capN = idx === 0 ? [s, 0, -c] : [-s, 0, c];
        pushQuad(pos, norm, [rIn*c,-hy,rIn*s],[rOut*c,-hy,rOut*s],[rOut*c,hy,rOut*s],[rIn*c,hy,rIn*s], capN);
      });
    }
    return { pos: new Float32Array(pos), norm: new Float32Array(norm) };
  }

  function makeGpuMesh(data) {
    if (!gl) return { count: 0 };
    const pb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, pb);
    gl.bufferData(gl.ARRAY_BUFFER, data.pos, gl.STATIC_DRAW);
    const nb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, nb);
    gl.bufferData(gl.ARRAY_BUFFER, data.norm, gl.STATIC_DRAW);
    return { pb, nb, count: data.pos.length / 3 };
  }

  const partMeshes = {};
  SUBJECT.parts.forEach((p) => {
    const [sx, sy, sz] = p.size_mm;
    let raw;
    if (p.shape === "box" || p.shape === "cable") {
      raw = buildBoxMesh(sx, sy, sz);
    } else if (p.shape === "cylinder") {
      raw = buildCylinderMesh(sx / 2, 0, sy, 28, false);
    } else if (p.shape === "gear") {
      raw = buildCylinderMesh(sx / 2, Math.min(sx / 2 - 2, sz / 2), sy, 18, false);
    } else if (p.shape === "roller_ring") {
      raw = buildCylinderMesh(sx / 2, Math.min(sx / 2 - 3, sz / 2), sy, 24, false);
    } else {
      raw = buildCylinderMesh(sx / 2, Math.min(sx / 2 - 2, sz / 2), sy, 32, false);
    }
    partMeshes[p.id] = {
      full: makeGpuMesh(raw),
      cut: p.shape === "ring" ? makeGpuMesh(buildCylinderMesh(sx / 2, Math.min(sx / 2 - 2, sz / 2), sy, 28, true)) : null,
    };
  });

  function mat4Mul(a, b) {
    const o = new Float32Array(16);
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
      }
    }
    return o;
  }

  function mat4Perspective(fov, aspect, near, far) {
    const f = 1 / Math.tan(fov / 2), nf = 1 / (near - far);
    return new Float32Array([f / aspect,0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
  }

  function mat4LookAt(eye, target, up) {
    const z = [eye[0]-target[0], eye[1]-target[1], eye[2]-target[2]];
    const zl = Math.hypot(...z) || 1;
    z[0]/=zl; z[1]/=zl; z[2]/=zl;
    const x = [up[1]*z[2]-up[2]*z[1], up[2]*z[0]-up[0]*z[2], up[0]*z[1]-up[1]*z[0]];
    const xl = Math.hypot(...x) || 1;
    x[0]/=xl; x[1]/=xl; x[2]/=xl;
    const y = [z[1]*x[2]-z[2]*x[1], z[2]*x[0]-z[0]*x[2], z[0]*x[1]-z[1]*x[0]];
    return new Float32Array([
      x[0],y[0],z[0],0,
      x[1],y[1],z[1],0,
      x[2],y[2],z[2],0,
      -(x[0]*eye[0]+x[1]*eye[1]+x[2]*eye[2]),
      -(y[0]*eye[0]+y[1]*eye[1]+y[2]*eye[2]),
      -(z[0]*eye[0]+z[1]*eye[1]+z[2]*eye[2]),
      1,
    ]);
  }

  function mat4Model(tx, ty, tz, rotY) {
    const c = Math.cos(rotY), s = Math.sin(rotY);
    return new Float32Array([c,0,-s,0, 0,1,0,0, s,0,c,0, tx,ty,tz,1]);
  }

  function projectToScreen(pt, vp, w, h) {
    const x = vp[0]*pt[0] + vp[4]*pt[1] + vp[8]*pt[2] + vp[12];
    const y = vp[1]*pt[0] + vp[5]*pt[1] + vp[9]*pt[2] + vp[13];
    const ww = vp[3]*pt[0] + vp[7]*pt[1] + vp[11]*pt[2] + vp[15];
    if (ww <= 0.001) return null;
    return [(x / ww * 0.5 + 0.5) * w, (1 - (y / ww * 0.5 + 0.5)) * h];
  }

  const labelEls = {};
  SUBJECT.parts.forEach((p) => {
    const el = document.createElement("button");
    el.type = "button";
    el.className = "callout";
    el.textContent = p.name;
    el.addEventListener("click", () => selectPart(p.id));
    elLabelsLayer.appendChild(el);
    labelEls[p.id] = el;
  });

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(300, Math.round(rect.width * dpr));
    const h = Math.max(240, Math.round(rect.height * dpr));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
  }

  let lastTs = performance.now();
  function frame(ts) {
    const dt = Math.min(0.05, (ts - lastTs) / 1000);
    lastTs = ts;
    const ctrlNorm = (state.control - SUBJECT.control.min) / (SUBJECT.control.max - SUBJECT.control.min || 1);
    const cutNorm = state.cutaway / 100;
    state.phase += dt * (0.4 + ctrlNorm * 2.2);

    if (state.playing) {
      state.storyTimer += dt;
      if (state.storyTimer > 3.6) {
        state.storyTimer = 0;
        applyStep((state.stepIdx + 1) % SUBJECT.steps.length);
      }
    }
    state.yaw += (state.targetYaw - state.yaw) * Math.min(1, dt * 6);
    state.pitch += (state.targetPitch - state.pitch) * Math.min(1, dt * 6);

    resize();
    const w = canvas.width, h = canvas.height;
    const eye = [
      Math.cos(state.pitch) * Math.sin(state.yaw) * state.dist,
      Math.sin(state.pitch) * state.dist,
      Math.cos(state.pitch) * Math.cos(state.yaw) * state.dist,
    ];
    const proj = mat4Perspective(0.68, w / h, 5, 1200);
    const view = mat4LookAt(eye, [0, 0, 0], [0, 1, 0]);
    const vp = mat4Mul(proj, view);
    const focusSet = new Set((SUBJECT.steps[state.stepIdx] && SUBJECT.steps[state.stepIdx].focus_parts) || []);

    if (gl) {
      gl.viewport(0, 0, w, h);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform3f(loc.uLightDir, 0.55, 0.85, 0.55);
      gl.uniform3f(loc.uEye, eye[0], eye[1], eye[2]);

      const drawOrder = SUBJECT.parts.slice().sort((a, b) => (a.cutaway_hide ? 1 : 0) - (b.cutaway_hide ? 1 : 0));
      drawOrder.forEach((p) => {
        let alpha = 1.0;
        if (p.cutaway_hide) {
          if (cutNorm >= 0.85) return;
          alpha = Math.max(0.18, 1 - cutNorm * 0.92);
        }
        let [tx, ty, tz] = p.center_mm;
        let rotY = 0;
        const rgb = hexToRgb(p.color);
        const anim = p.anim || { kind: "none" };
        if (anim.kind === "spin_y") {
          rotY = state.phase * (anim.ratio || 1);
        } else if (anim.kind === "slide_y_trip") {
          ty += (anim.distance || -6) * ctrlNorm;
        } else if (anim.kind === "heat_pulse") {
          rgb[0] = Math.min(1, rgb[0] + ctrlNorm * 0.28);
          rgb[2] = Math.max(0, rgb[2] - ctrlNorm * 0.14);
        } else if (anim.kind === "trip_dim") {
          const factor = 1 - ctrlNorm * 0.55;
          rgb[0] *= factor; rgb[1] *= factor; rgb[2] *= factor;
        } else if (anim.kind === "tension_glow") {
          rgb[0] = Math.min(1, rgb[0] + ctrlNorm * 0.35);
          rgb[1] = Math.min(1, rgb[1] + ctrlNorm * 0.12);
        } else if (anim.kind === "grf_zone") {
          const d = Math.abs(ctrlNorm - (anim.phase || 0.5));
          const wgt = Math.max(0, 1 - d * 3.8);
          ty -= wgt * 4.5;
          rgb[0] = Math.min(1, rgb[0] + wgt * 0.4);
          rgb[1] = Math.max(0, rgb[1] - wgt * 0.15);
        } else if (anim.kind === "led_pulse") {
          const pulse = 0.5 + 0.5 * Math.sin(state.phase * 4);
          rgb[1] = Math.min(1, rgb[1] + pulse * 0.22);
        }

        const useCut = p.cutaway_hide && cutNorm > 0.2 && partMeshes[p.id].cut;
        const mesh = useCut ? partMeshes[p.id].cut : partMeshes[p.id].full;
        if (!mesh || !mesh.count) return;
        const model = mat4Model(tx, ty, tz, rotY);
        const mvp = mat4Mul(vp, model);
        gl.bindBuffer(gl.ARRAY_BUFFER, mesh.pb);
        gl.vertexAttribPointer(loc.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.enableVertexAttribArray(loc.aPos);
        gl.bindBuffer(gl.ARRAY_BUFFER, mesh.nb);
        gl.vertexAttribPointer(loc.aNorm, 3, gl.FLOAT, false, 0, 0);
        gl.enableVertexAttribArray(loc.aNorm);
        gl.uniformMatrix4fv(loc.uModel, false, model);
        gl.uniformMatrix4fv(loc.uMVP, false, mvp);
        gl.uniform3f(loc.uColor, rgb[0], rgb[1], rgb[2]);
        gl.uniform1f(loc.uAlpha, alpha);
        const hl = (focusSet.has(p.id) || state.selectedPartId === p.id) ? 1.0 : 0.0;
        gl.uniform1f(loc.uHighlight, hl);
        gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
      });
    }

    // Book-cutaway non-overlapping left/right label columns with crisp SVG leader lines
    const cssW = canvas.clientWidth || 800;
    const cssH = canvas.clientHeight || 500;
    const visible = [];
    SUBJECT.parts.forEach((p, idx) => {
      const el = labelEls[p.id];
      const hidden = !state.showLabels || (p.cutaway_hide && cutNorm >= 0.85);
      const isFocused = focusSet.has(p.id) || state.selectedPartId === p.id;
      const isInteresting = isFocused || cutNorm >= 0.45 || !p.cutaway_hide;
      if (hidden || !isInteresting) {
        el.style.display = "none";
        return;
      }
      const rad = Math.max(8, (p.size_mm[0] || 20) * 0.42);
      const sideSign = idx % 2 === 0 ? -1 : 1;
      const anchor = [
        p.center_mm[0] + (p.shape === "box" ? sideSign * (p.size_mm[0] * 0.35) : sideSign * rad * Math.cos(idx * 0.9)),
        p.center_mm[1],
        p.center_mm[2] + (p.shape === "box" ? 0 : rad * Math.sin(idx * 0.9) * 0.45),
      ];
      const pt = projectToScreen(anchor, vp, cssW, cssH);
      if (!pt) { el.style.display = "none"; return; }
      visible.push({ p, el, ax: pt[0], ay: pt[1], side: pt[0] < cssW * 0.5 ? "left" : "right", isFocused });
    });

    // Balance sides evenly so neither column crowds
    visible.sort((a, b) => a.ax - b.ax);
    visible.forEach((v, i) => {
      v.side = i < Math.ceil(visible.length / 2) ? "left" : "right";
    });

    const svgLines = [];
    ["left", "right"].forEach((side) => {
      const group = visible.filter((v) => v.side === side).sort((a, b) => a.ay - b.ay);
      if (!group.length) return;
      const padTop = 34;
      const padBot = cssH - 34;
      const stepY = group.length === 1 ? 0 : Math.min(46, (padBot - padTop) / (group.length - 1));
      const blockH = stepY * (group.length - 1);
      const startY = Math.max(padTop, Math.min(padBot - blockH, cssH * 0.5 - blockH * 0.5));
      group.forEach((v, i) => {
        const ly = startY + i * stepY;
        const lx = side === "left" ? 14 : cssW - 14;
        const anchorLineX = side === "left" ? 182 : cssW - 182;
        v.el.style.display = "block";
        v.el.style.left = lx + "px";
        v.el.style.top = ly + "px";
        v.el.className = "callout" + (side === "right" ? " right" : "") + (v.isFocused ? " active" : "");
        const col = v.isFocused ? "#c46a2b" : "#7b8794";
        const sw = v.isFocused ? 1.8 : 1.1;
        svgLines.push(
          `<polyline points="${anchorLineX.toFixed(1)},${ly.toFixed(1)} ${v.ax.toFixed(1)},${v.ay.toFixed(1)}" fill="none" stroke="${col}" stroke-width="${sw}" stroke-opacity="0.72" />` +
          `<circle cx="${v.ax.toFixed(1)}" cy="${v.ay.toFixed(1)}" r="${v.isFocused ? 3.8 : 2.6}" fill="${col}" />`
        );
      });
    });
    elLeaderSvg.setAttribute("viewBox", `0 0 ${cssW} ${cssH}`);
    elLeaderSvg.innerHTML = svgLines.join("");

    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""


def build_explainer_html(subject: dict[str, Any]) -> str:
    """Render a standalone, zero-CDN offline HTML5 cutaway explainer."""
    safe_json = json.dumps(subject, ensure_ascii=False).replace("</", "<\\/")
    return (
        _HTML_TEMPLATE.replace("__TITLE__", str(subject.get("title", "Cutaway Explainer")))
        .replace("__SUBJECT_JSON__", safe_json)
    )


def export_subsystem_bundle(subject: dict[str, Any], out_dir: pathlib.Path, validate_only: bool = False) -> dict[str, Any]:
    report = validate_subject(subject)
    if not report["ok"]:
        return {"ok": False, "report": report, "files": []}
    if validate_only:
        return {"ok": True, "report": report, "files": []}

    out_dir.mkdir(parents=True, exist_ok=True)
    sid = subject["id"]
    p_json = out_dir / f"{sid}_subject.json"
    p_html = out_dir / f"{sid}_cutaway_explainer.html"
    p_rep = out_dir / f"{sid}_validation_report.json"

    p_json.write_text(json.dumps(subject, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_html.write_text(build_explainer_html(subject), encoding="utf-8")
    p_rep.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "report": report,
        "files": [str(p_json), str(p_html), str(p_rep)],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Declarative subsystem cutaway explainer builder (Skill #19)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--subsystem", choices=sorted(BUILTIN_SUBSYSTEMS), help="Built-in subsystem id")
    group.add_argument("--all", action="store_true", help="Export/validate all 6 built-in subsystems")
    group.add_argument("--from-json", type=pathlib.Path, help="Path to a custom declarative subject.json")
    parser.add_argument("--validate-only", action="store_true", help="Validate without writing HTML/JSON bundles")
    parser.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path("./cutaway_explainer_out"))
    args = parser.parse_args(argv)

    targets: list[dict[str, Any]]
    if args.all:
        targets = [get_builtin_subject(k) for k in sorted(BUILTIN_SUBSYSTEMS)]
    elif args.subsystem:
        targets = [get_builtin_subject(args.subsystem)]
    else:
        targets = [json.loads(args.from_json.read_text(encoding="utf-8"))]

    all_ok = True
    summary: list[dict[str, Any]] = []
    for subj in targets:
        res = export_subsystem_bundle(subj, args.out_dir, validate_only=args.validate_only)
        all_ok = all_ok and res["ok"]
        summary.append(
            {
                "id": subj.get("id", "<unknown>"),
                "ok": res["ok"],
                "errors": len(res["report"]["errors"]),
                "warnings": len(res["report"]["warnings"]),
                "metrics": res["report"]["metrics"],
                "files": res["files"],
            }
        )
        if not res["ok"]:
            for e in res["report"]["errors"]:
                print(f"ERROR [{subj.get('id')}] {e['code']}: {e['message']}", file=sys.stderr)

    print(json.dumps({"ok": all_ok, "count": len(summary), "subsystems": summary}, indent=2, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
