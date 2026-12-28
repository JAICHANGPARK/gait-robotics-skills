#!/usr/bin/env python3
"""
LEGO-Style 0-to-Finish Assembly Manual Booklet Planner & Offline Flipbook Builder.

Pure Python 3 standard library ONLY.
Generates validated, cumulative Bag-0..N step-by-step instruction plans for:
  - gaitlite_w1  (GaitLite-W1 Rev 6.0, 2.44 kg daily hip-assist wearable, 12 steps / 8 bags)
  - exo_12dof    (EXO-12DOF Rev 6.1, 35.30 kg 12-DOF clinical rehab exoskeleton, 14 steps / 9 bags)

Enforces strict manufacturing safety invariants:
  - zero_to_finish_continuous: Bag 0 -> Step 1..N monotonic numbering with zero gaps
  - cable_before_cover: every cable/connector plug-in step precedes final cover close
  - battery_last: final battery energization step comes strictly after all mechanical/PCB/cable steps
  - docs26_connector_coverage: every board edge connector referenced includes mating plug MPN from docs/26
  - dual_edition_supported: emits both Hybrid (Nano Banana 3 cover/donning + 100% real CAD/KiCad steps)
    and Pure Engineering (100% real CAD/KiCad + vector icons, zero AI images) metadata & interactive flipbook!
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


CABLE_COLOR_KEY: List[Dict[str, str]] = [
    {"net": "48V / 21.6V DC Power", "color": "#DC2626", "name_ko": "빨강 (전원 +) / 검정 (GND −)", "awg": "10–14 AWG 실리콘"},
    {"net": "3-Phase Motor U/V/W", "color": "#EA580C", "name_ko": "주황 (모터 3상)", "awg": "14–16 AWG 연질 실리콘"},
    {"net": "CAN-FD 5 Mbps Bus", "color": "#CA8A04", "name_ko": "노랑 (CAN-FD 트위스트 실드)", "awg": "26 AWG 120Ω 차폐"},
    {"net": "RS-485 / EtherCAT", "color": "#2563EB", "name_ko": "파랑 (RS-485 / CAT6A)", "awg": "26 AWG / CAT6A S/FTP"},
    {"net": "Encoder SPI / NTC / TMP117", "color": "#16A34A", "name_ko": "초록 (센서 · 온도 프로브)", "awg": "28 AWG 차폐 테플론"},
    {"net": "E-Stop NC / STO Safety", "color": "#DB2777", "name_ko": "분홍 (이중화 비상정지 NC)", "awg": "26 AWG 분리 리턴"},
]


def _gaitlite_plan() -> Dict[str, Any]:
    steps: List[Dict[str, Any]] = [
        {
            "step": 1, "bag": "Bag 1", "phase": "mech",
            "title_ko": "허리 스파인 아치 & 요추 패드 결합",
            "title_en": "Spine Arch & ISO 10993 Lumbar Pad",
            "stl_prefixes": ["LW_102", "LW_101"],
            "parts": [
                {"pn": "LW_102", "name": "Al 7075 Spine Arch", "qty": 1},
                {"pn": "LW_101", "name": "ISO 10993 Lumbar Pad", "qty": 1},
                {"pn": "LW_111B/C", "name": "AP Slider & Lock Pin L/R", "qty": 4},
            ],
            "fasteners": "M4×10 (4ea) · 2.8 Nm · Loctite 243",
            "tools": ["2.5 mm Hex", "Torque Driver", "Loctite 243"],
            "notes_ko": "요추 패드(LW_101)는 피부 접촉부이므로 볼트 머리가 돌출되지 않게 접시머리 깊이를 확인하세요.",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 2, "bag": "Bag 1", "phase": "mech",
            "title_ko": "허리 폭 조절 윙 & 클램프 블록 장착 (좌/우)",
            "title_en": "Waist Width Wings & Clamp Blocks (L/R)",
            "stl_prefixes": ["LW_111_", "LW_112", "LW_113B"],
            "parts": [
                {"pn": "LW_111_L/R", "name": "Waist Width Wing L/R", "qty": 2},
                {"pn": "LW_112_L/R", "name": "Waist Clamp Block L/R", "qty": 2},
                {"pn": "LW_113B_L/R", "name": "Belt Anchor Plate L/R", "qty": 2},
            ],
            "fasteners": "M4×12 (6ea) · 2.8 Nm · Loctite 243",
            "tools": ["3 mm Hex", "Torque Driver"],
            "notes_ko": "좌/우 대칭 레일 슬롯(330–420 mm)이 걸림 없이 왕복하는지 손으로 2회 확인하세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 3, "bag": "Bag 2", "phase": "pcb",
            "title_ko": "후면 케이스(LW_104) & GaitLite-4L 메인 PCB 안착",
            "title_en": "Rear Clamshell & GaitLite-4L Mainboard PCBA",
            "stl_prefixes": ["LW_104", "LW_105"],
            "parts": [
                {"pn": "LW_104", "name": "Single-Piece Rear Clamshell (234×92×36)", "qty": 1},
                {"pn": "LW_105", "name": "BLE 6.0 RF Window", "qty": 1},
                {"pn": "PCB-GW1-4L", "name": "GaitLite-4L Matte Black 4L (262 FPs)", "qty": 1},
            ],
            "fasteners": "M2.5×6 (4ea) · 0.45 Nm · 황동 스탠드오프 (ESD 필수)",
            "tools": ["ESD Wrist Strap", "PH1 / 2 mm Hex", "TIM Pad 1.0 mm"],
            "notes_ko": "USB-C(J_USBC)·microSD(J_MSD)·J_BAT 단자가 모두 오른쪽(+X) 케이스 개구부를 향하도록 장착하세요 (docs/26: 11/11 외곽).",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/gaitlite_pcb_kelvin_studio.png",
        },
        {
            "step": 4, "bag": "Bag 2", "phase": "pcb",
            "title_ko": "전면 HMI 포드 · 모드 다이얼 · cyan LED 링 결합",
            "title_en": "Front HMI Pod, Mode Dial & LED Ring",
            "stl_prefixes": ["LW_106", "LW_107"],
            "parts": [
                {"pn": "LW_106", "name": "Cyan LED Ring Lightpipe", "qty": 1},
                {"pn": "LW_107", "name": "Knurled Mode Dial", "qty": 1},
                {"pn": "LW_107B/C", "name": "HMI Pod + PWR/+/− Buttons", "qty": 4},
            ],
            "fasteners": "M2×6 (4ea) · 0.25 Nm (플라스틱 록타이트 금지!)",
            "tools": ["1.5 mm Hex", "ESD Wrist Strap"],
            "notes_ko": "PC/ABS 플라스틱 나사산에는 절대 Loctite를 바르지 마세요 (응력균열/크레이징 방지).",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 5, "bag": "Bag 3", "phase": "mech",
            "title_ko": "좌/우 QDD 하우징 · 고정자 · 코일 · 로터 조립 (×2)",
            "title_en": "L/R QDD Housing, Stator, Coils & Rotor (×2)",
            "stl_prefixes": ["LW_201", "LW_202", "LW_203", "LW_204"],
            "parts": [
                {"pn": "LW_201_L/R", "name": "Al6061 QDD Finned Housing L/R", "qty": 2},
                {"pn": "LW_202_L/R", "name": "Stator Laminations L/R", "qty": 2},
                {"pn": "LW_203_L/R", "name": "Copper Coil Winding + 103AT NTC", "qty": 2},
                {"pn": "LW_204_L/R", "name": "Rotor Bell Shaft L/R (N52SH 핀치 주의)", "qty": 2},
            ],
            "fasteners": "M3×8 (8ea) · 1.2 Nm · Loctite 243 + 방열 그리스",
            "tools": ["2.5 mm Hex", "Thermal Grease", "Anti-Pinch Gloves"],
            "notes_ko": "영구자석 로터 삽입 시 손가락 끼임에 주의하고, 103AT 권선 온도센서 리드선을 상단 슬롯으로 빼두세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 6, "bag": "Bag 3", "phase": "mech",
            "title_ko": "유성기어 감속단 조립 (Sun/Planet/Ring/Carrier ×2)",
            "title_en": "Planetary Gearbox Assembly (5:1, ×2)",
            "stl_prefixes": ["LW_205", "LW_206", "LW_207", "LW_208"],
            "parts": [
                {"pn": "LW_205_L/R", "name": "Ring Gear Z60 L/R", "qty": 2},
                {"pn": "LW_206_L/R", "name": "Sun Gear Z12 L/R", "qty": 2},
                {"pn": "LW_207_L/R", "name": "Planet Gear Z12 (set) L/R", "qty": 2},
                {"pn": "LW_208_L/R", "name": "CNC Planet Carrier L/R", "qty": 2},
            ],
            "fasteners": "M3×10 (6ea) · 1.2 Nm · 합성 그리스 도포",
            "tools": ["2.5 mm Hex", "Synthetic Gear Grease"],
            "notes_ko": "기어 치면에 얇게 윤활 후 손으로 돌려 소음·걸림이 없는지 확인하세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 7, "bag": "Bag 4", "phase": "mech",
            "title_ko": "QDD 외측 돔 커버 & 하드 스톱 장착 (좌/우)",
            "title_en": "QDD Domed Covers, Trim & ROM Hard Stops",
            "stl_prefixes": ["LW_210", "LW_201B"],
            "parts": [
                {"pn": "LW_201B_L/R", "name": "ROM Hard Stop L/R", "qty": 2},
                {"pn": "LW_210_L/R", "name": "Domed Outer Cover L/R", "qty": 2},
                {"pn": "LW_210B_L/R", "name": "Cyan Accent Trim Ring L/R", "qty": 2},
            ],
            "fasteners": "M3×8 (8ea) · 1.0 Nm · EPDM O-링 + 실리콘 오일",
            "tools": ["2 mm Hex", "Dow Corning 111"],
            "notes_ko": "물리적 ROM 하드 스톱이 소프트웨어 한계 바깥(+5°)에 정확히 위치하는지 확인하세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 8, "bag": "Bag 5", "phase": "cable",
            "title_ko": "케이블 배선 ①: 모터 3상(U/V/W) · 엔코더 · 권선 NTC 연결",
            "title_en": "Cable Routing ①: Motor UVW, Encoders & Stator NTC",
            "stl_prefixes": [],
            "parts": [
                {"pn": "CAB-MOT-L/R", "name": "16 AWG 3상 실리콘 + 페룰 AI 1,5-8 BK", "qty": 2},
                {"pn": "CAB-ENC-L/R", "name": "JST GHR-06V-S + AGHGH28K305 (≤0.32m)", "qty": 2},
                {"pn": "CAB-NTC-LR", "name": "JST GHR-04V-S (103AT L/R)", "qty": 1},
            ],
            "cables": [
                {"ref": "J_MOT_L", "dir": "BOT 0°", "plug": "AI 1,5-8 BK (×3)", "color": "#EA580C", "spec": "16 AWG 3상, 0.5 Nm"},
                {"ref": "J_MOT_R", "dir": "BOT 0°", "plug": "AI 1,5-8 BK (×3)", "color": "#EA580C", "spec": "16 AWG 3상, 0.5 Nm"},
                {"ref": "J_ENC_L", "dir": "TOP 180°", "plug": "GHR-06V-S", "color": "#16A34A", "spec": "28 AWG 6심 실드"},
                {"ref": "J_ENC_R", "dir": "TOP 180°", "plug": "GHR-06V-S", "color": "#16A34A", "spec": "28 AWG 6심 실드"},
                {"ref": "J_STATOR_NTC", "dir": "TOP 180°", "plug": "GHR-04V-S", "color": "#16A34A", "spec": "28 AWG 내열 테플론"},
            ],
            "fasteners": "Phoenix 나사 0.5–0.6 Nm (연선 직접 납땜 금지!)",
            "tools": ["Ferrule Crimper", "Precision Flat Driver", "Multimeter"],
            "notes_ko": "레고 테크닉처럼 모터 3상(주황)은 하단, 엔코더/NTC(초록)는 상단 클립을 따라 여유 루프(+25 mm)를 남기고 꽂으세요. 딸깍 잠금 소리 확인!",
            "sub_qty": 1, "is_cable": True, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/gaitlite_pcb_kelvin_studio.png",
        },
        {
            "step": 9, "bag": "Bag 5", "phase": "cable",
            "title_ko": "케이블 배선 ②: BMS · E-Stop NC · 확장 CAN · 전원 피그테일",
            "title_en": "Cable Routing ②: BMS, E-Stop NC, CAN-FD & Power Pigtail",
            "stl_prefixes": [],
            "parts": [
                {"pn": "CAB-BMS-4P", "name": "JST GHR-04V-S 양단 1:1 (≤0.15m)", "qty": 1},
                {"pn": "CAB-ESTOP-4P", "name": "JST GHR-04V-S (NC 비상정지)", "qty": 1},
                {"pn": "CAB-CAN-4P", "name": "JST GHR-04V-S (120Ω 트위스트)", "qty": 1},
                {"pn": "CAB-BAT-XT30", "name": "XT30U-F ↔ AI 2,5-8 BU (14 AWG)", "qty": 1},
            ],
            "cables": [
                {"ref": "J_BMS", "dir": "BOT 0°", "plug": "GHR-04V-S", "color": "#16A34A", "spec": "I2C SDA/SCL/CHG_TS/GND"},
                {"ref": "J_ESTOP", "dir": "BOT 0°", "plug": "GHR-04V-S", "color": "#DB2777", "spec": "26 AWG NC 안전 루프"},
                {"ref": "J_CAN", "dir": "BOT 0°", "plug": "GHR-04V-S", "color": "#CA8A04", "spec": "26 AWG 트위스트 실드"},
                {"ref": "J_BAT", "dir": "RIGHT 90°", "plug": "AI 2,5-8 BU (×2)", "color": "#DC2626", "spec": "14 AWG, 0.5–0.6 Nm (전원 미인가!)"},
            ],
            "fasteners": "Phoenix 0.5–0.6 Nm · 케이블 타이 스트레인 릴리프",
            "tools": ["Multimeter", "Flush Cutter", "Ferrule Crimper"],
            "notes_ko": "GaitLite-BMS-6S의 J_CELL(+90° LEFT)·J_PACK_OUT(−90° RIGHT) 극성(+/−)을 테스터기로 이중 확인하세요. 아직 배터리는 절대 꽂지 않습니다!",
            "sub_qty": 1, "is_cable": True, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_all_boards_3d_gallery.png",
        },
        {
            "step": 10, "bag": "Bag 6", "phase": "mech",
            "title_ko": "고관절 출력 암 · 갈바닉 슬리브 · 카본 블레이드 · 길이조절 (×2)",
            "title_en": "Hip Output Arms, GFRP Sleeves, CFRP Blades & Sliders (×2)",
            "stl_prefixes": ["LW_301", "LW_302", "LW_303", "LW_304", "LW_305", "LW_306"],
            "parts": [
                {"pn": "LW_301/B/C", "name": "Output Arm & Abduction Clevis L/R", "qty": 6},
                {"pn": "LW_302_L/R", "name": "0.5 mm GFRP Galvanic Sleeve L/R", "qty": 2},
                {"pn": "LW_303_L/R", "name": "CFRP Aero Thigh Blade L/R", "qty": 2},
                {"pn": "LW_304/305/306", "name": "Clamp Collar, Detent & Al7075 Slider", "qty": 6},
            ],
            "fasteners": "M5×12 (6ea) · 5.5 Nm (별표 순서) · M4 핀치 클램프",
            "tools": ["4 mm Hex", "Torque Wrench", "DMM (>10 MΩ 갈바닉 절연)"],
            "notes_ko": "Al 7075와 CFRP 사이에 GFRP 절연 슬리브(LW_302)를 반드시 먼저 끼운 뒤 볼트를 체결하세요 (부식 방지).",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 11, "bag": "Bag 7", "phase": "mech",
            "title_ko": "허벅지 패들 · 쿠션 패드 · 트윈탭 퀵릴리즈 버클 장착",
            "title_en": "Thigh Paddles, Cushion Pads & Twin-Tab QR Buckles",
            "stl_prefixes": ["LW_307", "LW_308", "LW_309", "LW_311", "LW_312", "LW_313", "LW_114", "LW_115", "LW_116"],
            "parts": [
                {"pn": "LW_307/308/309", "name": "Clevis Yoke, PA12-CF Paddle & Pad L/R", "qty": 6},
                {"pn": "LW_311..313", "name": "Thigh Magnetic Buckles & Pull Tabs", "qty": 8},
                {"pn": "LW_114..116", "name": "Waist Twin-Tab QR & Ladder Locks", "qty": 6},
            ],
            "fasteners": "M4×10 Nyloc (4ea) · 2.2 Nm (플라스틱 위 록타이트 금지)",
            "tools": ["2.5 mm Hex", "7 mm Spanner"],
            "notes_ko": "트윈탭 퀵릴리즈 버클을 5회 탈착해 한 손(30–60초 착탈 목표)으로 매끄럽게 체결되는지 점검하세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 12, "bag": "Bag 8", "phase": "final",
            "title_ko": "커버 닫기 → IP54 TPU 플랩 → 배터리 최후 체결 (완성!)",
            "title_en": "Close Covers, IP54 TPU Flap & Battery-Last Energization",
            "stl_prefixes": ["LW_108", "LW_109", "LW_110B"],
            "parts": [
                {"pn": "LW_110B", "name": "IP54 USB-C + microSD TPU Flap", "qty": 1},
                {"pn": "LW_109", "name": "Battery Spring Latch", "qty": 1},
                {"pn": "LW_108", "name": "21.6 V 6S1P 97.2 Wh Cassette (BMS 포함)", "qty": 1},
                {"pn": "SD-32GB-SLC", "name": "산업용 microSDHC (SLC/pSLC)", "qty": 1},
            ],
            "cables": [
                {"ref": "J_USBC", "dir": "RIGHT 90°", "plug": "USB-C PD 100W E-Marker", "color": "#2563EB", "spec": "충전(65W) & 유선 진단"},
                {"ref": "J_MSD", "dir": "RIGHT 90°", "plug": "microSD Push-Push", "color": "#16A34A", "spec": "32–64 GB 산업용"},
            ],
            "fasteners": "멀티미터 VBAT↔GND 저항 확인(>10 kΩ) 후 최후 삽입!",
            "tools": ["Multimeter", "ST-LINK V3SET", "USB-C PD 65W"],
            "notes_ko": "모든 커버와 TPU 플랩을 닫고, 단락 체크 통과 후 마지막에 배터리 카세트를 '딸깍' 밀어 넣으면 완성입니다!",
            "sub_qty": 1, "is_cable": False, "is_cover_close": True, "is_battery_last": True,
        },
    ]
    return {
        "robot": "gaitlite_w1",
        "title_ko": "GaitLite-W1 초경량 일상 보행보조 로봇 조립 설명서",
        "title_en": "GaitLite-W1 Lightweight Hip-Assist Wearable — LEGO-Style Manual",
        "version": "Rev 6.0 / Docs 26–27",
        "mass_kg": 2.44,
        "voltage": "21.6 V 6S1P (97.2 Wh)",
        "unique_3dp_parts": 81,
        "bags": ["Bag 1", "Bag 2", "Bag 3", "Bag 4", "Bag 5", "Bag 6", "Bag 7", "Bag 8"],
        "steps": steps,
    }


def _exo_plan() -> Dict[str, Any]:
    steps: List[Dict[str, Any]] = [
        {
            "step": 1, "bag": "Bag 1", "phase": "mech",
            "title_ko": "골반 척추 스파인(PEL_101) & BWS D링 · 치료사 그랩 핸들",
            "title_en": "Pelvic Spine, BWS D-Ring & Therapist Grab Handles",
            "stl_prefixes": ["PEL_101", "PEL_125", "PEL_126", "PEL_105"],
            "parts": [
                {"pn": "PEL_101", "name": "Al 7075 Main Pelvic Spine", "qty": 1},
                {"pn": "PEL_125_L/R", "name": "Therapist Grab Handles (직결 하중경로)", "qty": 2},
                {"pn": "PEL_126", "name": "ISO 10535 Forged BWS D-Ring (≥2,500 N)", "qty": 1},
            ],
            "fasteners": "M6×16 12.9 (6ea) · 13.5 Nm · Loctite 243 + Nord-Lock",
            "tools": ["5 mm Hex", "Torque Wrench", "Loctite 243"],
            "notes_ko": "D링(PEL_126)과 손잡이(PEL_125)는 플라스틱 껍질이 아닌 알루미늄 스파인(PEL_101)에 직접 볼팅되어야 합니다.",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 2, "bag": "Bag 1", "phase": "mech",
            "title_ko": "요추 윙 · 골반 폭 조절 슬라이더 · 패드 조립",
            "title_en": "Pelvic Width Wings, Sliders & Lumbar Pads",
            "stl_prefixes": ["PEL_102", "PEL_103", "PEL_104", "PEL_106", "PEL_107", "PEL_108", "PEL_109"],
            "parts": [
                {"pn": "PEL_102..109", "name": "Pelvic Wings, Clamps & Cushions", "qty": 1},
            ],
            "fasteners": "M5×14 (8ea) · 5.5 Nm · Loctite 243",
            "tools": ["4 mm Hex", "Torque Wrench"],
            "notes_ko": "환자 골반폭 범위에 맞춰 좌/우 대칭 레일이 0 mm 유격으로 잠기는지 확인하세요.",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 3, "bag": "Bag 2", "phase": "pcb",
            "title_ko": "PelvicHub-8L & Exo-BMS-Charger-4L 장착 + 방열 덕트",
            "title_en": "PelvicHub-8L, BMS-Charger-4L & Heatsink/Fan Duct",
            "stl_prefixes": ["PEL_110", "PEL_111", "PEL_112", "PEL_113", "PEL_114", "PEL_115"],
            "parts": [
                {"pn": "PCB-PH-8L", "name": "PelvicHub-8L Matte Black 8L (187 FPs)", "qty": 1},
                {"pn": "PCB-BMS-15S", "name": "Exo-BMS-Charger-4L (137 FPs)", "qty": 1},
                {"pn": "PEL_110..115", "name": "Heatsink, Fan Duct & Standoffs", "qty": 1},
            ],
            "fasteners": "M3×8 (8ea) · 0.65 Nm · TIM 패드 1.5 mm (ESD 필수)",
            "tools": ["ESD Wrist Strap", "2.5 mm Hex", "Torque Driver"],
            "notes_ko": "PelvicHub-8L은 15A 허브 전용(XT60_48V_HUB_15A)이며, 다리 35A 48V 트렁크(W2/W3, AWG12)는 섀시 48V PDB(XT90 60A MIDI)에서 직접 분기됩니다. USB-C·microSD·RJ45는 왼쪽(−X), 58.4 V 도크는 오른쪽(+X), CAN-FD/제동저항은 상단(−Y) 외곽 출구 확인 (docs/26: 10/10).",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_pelvic_hub_8l_kelvin_studio.png",
        },
        {
            "step": 4, "bag": "Bag 3", "phase": "mech",
            "title_ko": "골반 후면 브래킷 · 58.4 V 충전 도크 · 요추 TMP117 프로브",
            "title_en": "Rear Brackets, 58.4 V Dock & Lumbar TMP117 Probes",
            "stl_prefixes": ["PEL_116", "PEL_117", "PEL_118", "PEL_119", "PEL_120", "PEL_121", "PEL_122"],
            "parts": [
                {"pn": "PEL_119", "name": "IP54 USB-C + microSD TPU Door Frame", "qty": 1},
                {"pn": "PEL_120", "name": "58.4 V 2×MOPP Charge Dock Port", "qty": 1},
                {"pn": "PEL_121_L/R", "name": "Dual Lumbar TMP117 Skin Probes", "qty": 2},
            ],
            "fasteners": "M3×10 (6ea) · 0.8 Nm (실리콘 가스켓 균일 압착)",
            "tools": ["2.5 mm Hex", "Dow Corning 111"],
            "notes_ko": "요추 피부온도 프로브(TMP117 ±0.1°C)는 환자 허리와 직접 맞닿도록 플러시 정렬하세요 (39.5/41.0°C ALERT→STO).",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 5, "bag": "Bag 4", "phase": "pcb",
            "title_ko": "QDD 관절 액추에이터 서브조립 (×12 공통 모듈)",
            "title_en": "QDD Actuator Pod + JointRing-6L (×12 Sub-Assembly)",
            "stl_prefixes": ["QDD_"],
            "parts": [
                {"pn": "QDD-200A", "name": "Finned Housing, 2-Stage Planetary, RB Cross-Roller", "qty": 12},
                {"pn": "PCB-JR-6L", "name": "JointRing-6L Annular OD94/ID26 (116 FPs)", "qty": 12},
                {"pn": "RT-103AT", "name": "모터 권선 NTC 리드선 (J_STATOR_NTC)", "qty": 12},
            ],
            "fasteners": "M5×14 (6ea/관절) · 9.8 Nm 별표 순서 · Loctite 243 + Nord-Lock",
            "tools": ["4 mm Hex", "Torque Wrench", "ESD Wrist Strap"],
            "notes_ko": "JointRing-6L 중앙 홀(Ø26 mm)로 배선 관통. AS5047P 엔코더 에어갭 1.0±0.2 mm 및 J_STATOR_NTC 외곽(180°) 방향 확인!",
            "sub_qty": 12, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_joint_ring_6l_kelvin_studio.png",
        },
        {
            "step": 6, "bag": "Bag 5", "phase": "cable",
            "title_ko": "골반 허브 케이블 배선 ①: CAN-FD 트렁크 · 제동저항 · 충전도크",
            "title_en": "Pelvic Hub Cables ①: CAN-FD Trunks, Brake Dump & Charge Dock",
            "stl_prefixes": [],
            "parts": [
                {"pn": "CAB-CAN-L/R", "name": "JST GHR-04V-S (120Ω 트위스트 실드)", "qty": 2},
                {"pn": "CAB-BRK-DUMP", "name": "14 AWG 내열 실리콘 + AI 1,5-8 BK", "qty": 1},
                {"pn": "CAB-CHG-DOCK", "name": "14 AWG 3심 + AI 1,5-8 BK", "qty": 1},
            ],
            "cables": [
                {"ref": "J_CAN_L", "dir": "TOP 180°", "plug": "GHR-04V-S", "color": "#CA8A04", "spec": "좌측 다리 5 Mbps CAN-FD"},
                {"ref": "J_CAN_R", "dir": "TOP 180°", "plug": "GHR-04V-S", "color": "#CA8A04", "spec": "우측 다리 5 Mbps CAN-FD"},
                {"ref": "J_PWR_48V", "dir": "WEST −90° (×12)", "plug": "MKDS 2P (AWG12/14)", "color": "#DC2626", "spec": "섀시 PDB 직결 48V (관절 25A)"},
                {"ref": "J_BRK_DUMP", "dir": "TOP 180°", "plug": "AI 1,5-8 BK (×2)", "color": "#EA580C", "spec": "4.7Ω 100W 회생저항 (0.5 Nm)"},
                {"ref": "J_CHG_DOCK", "dir": "RIGHT 90°", "plug": "AI 1,5-8 BK (×3)", "color": "#DC2626", "spec": "58.4 V + 인터록 (0.5 Nm)"},
            ],
            "fasteners": "Phoenix 0.5–0.6 Nm · JST 래치 딸깍 체결",
            "tools": ["Ferrule Crimper", "Multimeter", "Precision Driver"],
            "notes_ko": "고전류(빨강/주황)와 통신선(노랑)은 최소 15 mm 이격하거나 직교 교차시키세요 (EMI 간섭 억제).",
            "sub_qty": 1, "is_cable": True, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_pelvic_hub_8l_kelvin_studio.png",
        },
        {
            "step": 7, "bag": "Bag 5", "phase": "cable",
            "title_ko": "골반 허브 케이블 배선 ②: E-Stop · 목발 RS-485 · 피부온도 · RJ45",
            "title_en": "Pelvic Hub Cables ②: Dual-NC E-Stop, Crutch RS-485, Skin & RJ45",
            "stl_prefixes": [],
            "parts": [
                {"pn": "CAB-ESTOP-6P", "name": "JST GHR-06V-S (이중화 NC STO)", "qty": 1},
                {"pn": "CAB-CRUTCH-4P", "name": "JST GHR-04V-S (RS-485 실드)", "qty": 1},
                {"pn": "CAB-SKIN-4P", "name": "JST GHR-04V-S (TMP117 I2C)", "qty": 1},
                {"pn": "CAB-ECAT-CAT6A", "name": "CAT6A S/FTP 차폐 패치 케이블", "qty": 1},
            ],
            "cables": [
                {"ref": "J_ESTOP", "dir": "BOT 0°", "plug": "GHR-06V-S", "color": "#DB2777", "spec": "STO_A / STO_B 분리 리턴"},
                {"ref": "J_CRUTCH", "dir": "BOT 0°", "plug": "GHR-04V-S (5V)", "color": "#2563EB", "spec": "2순위 확장: 리모컨/스마트목발/미연결(IP54캡)"},
                {"ref": "J_TEMP_SKIN", "dir": "TOP 180°", "plug": "GHR-04V-S", "color": "#16A34A", "spec": "TMP117 요추 프로브"},
                {"ref": "J_ETH1", "dir": "LEFT −90°", "plug": "RJ45 CAT6A S/FTP", "color": "#2563EB", "spec": "EtherCAT 1 kHz 관제 링크"},
            ],
            "fasteners": "케이블 글랜드 + 스트레인 릴리프 P-클립 고정",
            "tools": ["Multimeter", "Label Marker"],
            "notes_ko": "제어 우선순위: ① 1순위 기본은 백팩 물리 버튼(SW_PWR/SW_MODE/SW_ARM + E-Stop) 단독 조작 → ② 2순위 확장으로 유선 핸드헬드 리모컨/스마트 목발 포드(CrutchUI-2L, 5V) 선택 연결 (일반 목발 시 IP54 캡, 470Ω 바이어스)! BMS 밸런스(J_BAL_A/B)는 B0부터 전압 확인 후 체결하세요.",
            "sub_qty": 1, "is_cable": True, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_all_boards_3d_gallery.png",
        },
        {
            "step": 8, "bag": "Bag 6", "phase": "mech",
            "title_ko": "허벅지 프레임 · 0.5 mm G10 갈바닉 절연 · ±15 mm 무릎 ICR",
            "title_en": "Thigh Frame, G10 Galvanic Sleeve & ±15 mm Knee ICR",
            "stl_prefixes": ["THG_"],
            "parts": [
                {"pn": "THG_301..309", "name": "CFRP Strut, G10 Sleeve, Keyed Slider, MGN12H ICR, Cuff", "qty": 2},
            ],
            "fasteners": "M5×14 (6ea/다리) · 9.8 Nm · Loctite 243 (커프 Nyloc)",
            "tools": ["4 mm Hex", "Torque Wrench", "DMM (>10 MΩ)"],
            "notes_ko": "±15 mm 다중심 무릎 ICR 슬라이더 덕분에 착용 시 피부 전단력이 38.3 → 24.5 kPa(-36%)로 줄어듭니다.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 9, "bag": "Bag 7", "phase": "mech",
            "title_ko": "종아리 프레임 · 길이조절 슬라이더 · 하퇴 커프 조립",
            "title_en": "Shank Frame, Telescoping Slider & Calf Cuffs",
            "stl_prefixes": ["SHK_"],
            "parts": [
                {"pn": "SHK_401..409", "name": "CFRP Strut, G10 Sleeve, Al7075 Slider & Cuff", "qty": 2},
            ],
            "fasteners": "M5×14 (6ea/다리) · 9.8 Nm · 1,000 N 인장 QC",
            "tools": ["4 mm Hex", "Torque Wrench"],
            "notes_ko": "배선 덕트(등쪽 8 mm 채널) 내부로 140 mm 관절 여유 루프(Service Slack)를 남겨두세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 10, "bag": "Bag 8", "phase": "mech",
            "title_ko": "AFO 발판 섀시 · 발목 L-요크 · 사이즈 조절 레일 조립",
            "title_en": "AFO Footplate Chassis, Ti-6Al-4V Yoke & Sizing Rails",
            "stl_prefixes": ["FT_501", "FT_502", "FT_503", "FT_507"],
            "parts": [
                {"pn": "FT_501A..F", "name": "CFRP Heel/Forefoot & Al7075 Length Rails", "qty": 2},
                {"pn": "FT_502A..C", "name": "Ti-6Al-4V L-Yoke & Ankle Clevis", "qty": 2},
                {"pn": "FT_507A/B", "name": "EPDM Outsole Pads", "qty": 2},
            ],
            "fasteners": "M5×12 Ti-6Al-4V (6ea) · 9.8 Nm · SF 7649 + Loctite 243",
            "tools": ["4 mm Hex", "Loctite SF 7649", "Torque Wrench"],
            "notes_ko": "티타늄(Ti-6Al-4V)은 비활성 금속이므로 반드시 Loctite SF 7649 프라이머 도포 후 243을 사용하세요.",
            "sub_qty": 2, "is_cable": False, "is_cover_close": False, "is_battery_last": False,
        },
        {
            "step": 11, "bag": "Bag 8", "phase": "cable",
            "title_ko": "FootGRF-4L 족저 로드셀 포드 & 4채널 케이블 체결",
            "title_en": "FootGRF-4L IP67 Pod & 4× Load-Cell Cables",
            "stl_prefixes": ["FT_505"],
            "parts": [
                {"pn": "FT_505/B", "name": "FootGRF-4L IP67 Pod + Service Cover", "qty": 2},
                {"pn": "PCB-FG-4L", "name": "FootGRF-4L (72 FPs, ADS1256 + REF5025)", "qty": 2},
                {"pn": "CAB-LC1..4", "name": "JST GHR-04V-S ×4 (28 AWG 차폐)", "qty": 8},
            ],
            "cables": [
                {"ref": "J_LC1~4", "dir": "TOP 180°", "plug": "GHR-04V-S (×4)", "color": "#16A34A", "spec": "AVDD/GND/LC+/LC− 차폐"},
                {"ref": "J_BUS", "dir": "BOT 0°", "plug": "GHR-04V-S", "color": "#CA8A04", "spec": "1:CANH 2:CANL 3:STO_MON 4:GND"},
                {"ref": "J_PWR_48V", "dir": "BOT 0°", "plug": "MKDS 2P (18–20 AWG)", "color": "#DC2626", "spec": "48V 탭 → 내장 5.48V 벅/3.3V LDO"},
            ],
            "fasteners": "M2.5×6 (4ea) · 0.45 Nm · IP67 가스켓 압착",
            "tools": ["ESD Wrist Strap", "2 mm Hex"],
            "notes_ko": "1.85 m 케이블 전압강하를 없애기 위해 FootGRF-4L은 48V 탭(J_PWR_48V)을 받아 보드 내 LM5164(5.48 V)→TPS7A2050(5.0 V AVDD)/TPS7A2033(3.3 V)를 로컬 생성합니다!",
            "sub_qty": 2, "is_cable": True, "is_cover_close": False, "is_battery_last": False,
            "pcb_ref_image": "assets/exo_all_boards_3d_gallery.png",
        },
        {
            "step": 12, "bag": "Bag 9", "phase": "mech",
            "title_ko": "전신 외장 제품 디자인 커버 장착 (골반 · 관절 · 허벅지 · 정강이)",
            "title_en": "Product Design Aero Cowls, Shrouds & Shin Guards",
            "stl_prefixes": ["EXO_ID_01_", "EXO_ID_02", "EXO_ID_03", "EXO_ID_04"],
            "parts": [
                {"pn": "EXO_ID_01", "name": "Pelvis Aero Cowl Split A/B (250mm Bed)", "qty": 2},
                {"pn": "EXO_ID_02", "name": "QDD Joint Shrouds", "qty": 12},
                {"pn": "EXO_ID_03/04", "name": "Thigh Fairing & Shank Shin Guard", "qty": 6},
            ],
            "fasteners": "M3×8 (20ea) · 0.65 Nm (플라스틱 위 록타이트 금지)",
            "tools": ["2 mm Hex", "Torque Driver"],
            "notes_ko": "외장 커버 배기 루버(35° 외측 경사)가 막히지 않았는지 확인하세요 (IEC 60601-1 피부 41°C 유지).",
            "sub_qty": 1, "is_cable": False, "is_cover_close": True, "is_battery_last": False,
        },
        {
            "step": 13, "bag": "Bag 9", "phase": "mech",
            "title_ko": "IP54 TPU 도어 · 전신 직립 통합 · 관절 간섭 체크",
            "title_en": "IP54 TPU I/O Door & Full-Body ROM Clearance Check",
            "stl_prefixes": ["EXO_ID_01B", "PEL_123", "PEL_124"],
            "parts": [
                {"pn": "EXO_ID_01B", "name": "IP54 Tool-Free USB-C + microSD TPU Door", "qty": 1},
                {"pn": "SD-64GB-SLC", "name": "산업용 microSDXC (SLC/pSLC)", "qty": 1},
            ],
            "cables": [
                {"ref": "J_USBC", "dir": "LEFT −90°", "plug": "USB-C 5V/3A Data", "color": "#2563EB", "spec": "진단 콘솔 & 1 kHz 텔레메트리"},
                {"ref": "J_MSD", "dir": "LEFT −90°", "plug": "microSD Push-Push", "color": "#16A34A", "spec": "32–64 GB 환자 로그"},
            ],
            "fasteners": "수동 ROM 스윕 (고관절 −20°~+110°, 무릎 0°~105°) 케이블 장력 0 N 확인",
            "tools": ["Multimeter", "Flashlight"],
            "notes_ko": "전신 관절을 최대 굴곡/신전시키며 어떤 케이블도 끼이거나 팽팽해지지 않는지 반드시 점검하세요.",
            "sub_qty": 1, "is_cable": False, "is_cover_close": True, "is_battery_last": False,
        },
        {
            "step": 14, "bag": "Bag 9", "phase": "final",
            "title_ko": "48 V 15S4P 배터리 최후 체결 → 단락/E-Stop/STO 점검 (완성!)",
            "title_en": "Battery-Last (48 V XT60H-F) Energization & EOL QC",
            "stl_prefixes": [],
            "parts": [
                {"pn": "BAT-48V-15S4P", "name": "48 V 15S4P LiFePO4 Pack → PDB(XT90 60A)", "qty": 1},
                {"pn": "PCB-CRUTCH", "name": "CrutchUI-2L 듀얼모드 포드 (선택형 ×2, 5V)", "qty": 2},
            ],
            "cables": [
                {"ref": "PDB_XT90", "dir": "섀시 PDB", "plug": "XT90-F (60A MIDI)", "color": "#DC2626", "spec": "W2/W3 AWG12(35A) + 허브 XT60(15A) — 최후 체결!"},
            ],
            "fasteners": "멀티미터 V48↔GND 단락 점검 → E-Stop 눌림 상태 1차 투입!",
            "tools": ["Multimeter", "ST-LINK V3SET", "TC2030-IDC-NL", "CAT6A"],
            "notes_ko": "비상정지 버튼을 누른 상태로 섀시 PDB XT90을 체결(→ PelvicHub 15A XT60 + W2/W3 35A 트렁크)하세요. 기본 조작은 ① 백팩 물리 버튼(SW_PWR/SW_MODE/SW_ARM)이며, ② 핸드헬드 리모컨·CrutchUI-2L 스마트 목발은 선택형입니다!",
            "sub_qty": 1, "is_cable": False, "is_cover_close": False, "is_battery_last": True,
        },
    ]
    return {
        "robot": "exo_12dof",
        "title_ko": "EXO-12DOF 12관절 임상 보행재활 외골격 조립 설명서",
        "title_en": "EXO-12DOF Clinical Complete-SCI Exoskeleton — LEGO-Style Manual",
        "version": "Rev 6.1 / Docs 26–27",
        "mass_kg": 35.30,
        "voltage": "48 V 15S4P LiFePO4",
        "unique_3dp_parts": 120,
        "bags": ["Bag 1", "Bag 2", "Bag 3", "Bag 4", "Bag 5", "Bag 6", "Bag 7", "Bag 8", "Bag 9"],
        "steps": steps,
    }


def build_manual_plan(profile: str) -> Dict[str, Any]:
    if profile == "gaitlite_w1":
        return _gaitlite_plan()
    if profile == "exo_12dof":
        return _exo_plan()
    raise ValueError(f"Unknown manual profile: {profile}")


def validate_manual_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    steps = plan["steps"]
    expected = list(range(1, len(steps) + 1))
    actual = [s["step"] for s in steps]
    continuous_ok = actual == expected

    # Bag sequence non-decreasing
    bag_order = {b: idx for idx, b in enumerate(plan["bags"])}
    bag_indices = [bag_order.get(s["bag"], -1) for s in steps]
    bags_ok = all(bi >= 0 for bi in bag_indices) and bag_indices == sorted(bag_indices)

    # Every main internal cable step precedes the final cover close step
    cover_steps = [s["step"] for s in steps if s.get("is_cover_close")]
    cable_steps = [s["step"] for s in steps if s.get("is_cable")]
    last_cover = max(cover_steps) if cover_steps else 9999
    # Allow final FootGRF pod cable step only if before final full-body cover close
    cable_before_cover_ok = bool(cable_steps) and all(cs < last_cover for cs in cable_steps)

    # Battery-last invariant
    bat_steps = [s["step"] for s in steps if s.get("is_battery_last")]
    battery_last_ok = bat_steps == [len(steps)]

    # Connector mating plug MPN documented on every cable step (docs/26)
    docs26_ok = all(
        len(s.get("cables", [])) > 0 and all(c.get("plug") and c.get("dir") for c in s["cables"])
        for s in steps
        if s.get("is_cable")
    )

    checks = {
        "zero_to_finish_continuous": continuous_ok,
        "bag_order_monotonic": bags_ok,
        "cable_before_cover": cable_before_cover_ok,
        "battery_last": battery_last_ok,
        "docs26_mating_plug_mpn_present": docs26_ok,
        "has_step_parts": all(len(s.get("parts", [])) > 0 for s in steps),
    }
    return {
        "robot": plan["robot"],
        "step_count": len(steps),
        "bag_count": len(plan["bags"]),
        "cable_step_count": len(cable_steps),
        "checks": checks,
        "all_ok": all(checks.values()),
    }


def _img_data_uri(path: Optional[Path]) -> str:
    if path is None or not path.exists():
        return ""
    mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def generate_flipbook_html(
    plan: Dict[str, Any],
    step_images: Dict[int, Path],
    cover_hybrid: Optional[Path],
    cover_eng: Optional[Path],
    donning_hybrid: Optional[Path],
    out_html: Path,
) -> Path:
    """Build a standalone offline interactive LEGO Manual Flipbook HTML with Hybrid/Engineering toggle."""
    pages: List[Dict[str, Any]] = []
    pages.append({
        "kind": "cover",
        "num": "COVER",
        "bag": "START",
        "title": plan["title_ko"],
        "sub": f"{plan['version']} · {plan['mass_kg']} kg · {plan['voltage']} · {plan['unique_3dp_parts']} unique 3DP parts",
        "img_hybrid": _img_data_uri(cover_hybrid),
        "img_eng": _img_data_uri(cover_eng),
        "parts": [],
        "cables": [],
        "notes": "상단 버튼으로 [Hybrid (Nano Banana 3 표지)] ↔ [Pure Engineering (100% CAD)] 판본을 실시간 전환할 수 있습니다.",
        "fasteners": "← / → 키보드 방향키로 페이지를 넘기세요.",
    })
    for s in plan["steps"]:
        uri = _img_data_uri(step_images.get(s["step"]))
        pages.append({
            "kind": "step",
            "num": f"STEP {s['step']:02d}",
            "bag": s["bag"],
            "phase": s["phase"],
            "title": s["title_ko"],
            "sub": s["title_en"],
            "img_hybrid": uri,
            "img_eng": uri,
            "parts": s.get("parts", []),
            "cables": s.get("cables", []),
            "notes": s.get("notes_ko", ""),
            "fasteners": s.get("fasteners", ""),
            "sub_qty": s.get("sub_qty", 1),
        })
    pages.append({
        "kind": "donning",
        "num": "END",
        "bag": "WEAR & QC",
        "title": "안전 착용 & 전원 투입 점검",
        "sub": "Safe Donning Guide · Battery-Last & E-Stop Check",
        "img_hybrid": _img_data_uri(donning_hybrid),
        "img_eng": _img_data_uri(cover_eng),
        "parts": [],
        "cables": [],
        "notes": "1) 멀티미터 단락 확인 → 2) E-Stop 누른 채 배터리 체결 → 3) 4개 LED/온도센서/STO 차단 확인 후 환자 착용.",
        "fasteners": "교육·연구·프로토타이핑 전용 (임상 전 공인 시험 필수)",
    })

    data_json = json.dumps({"title": plan["title_ko"], "pages": pages, "colors": CABLE_COLOR_KEY}, ensure_ascii=False)
    doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{html.escape(plan['title_ko'])} — LEGO Flipbook</title>
<style>
  :root {{ --bg:#0f172a; --card:#f8fafc; --ink:#0f172a; --accent:#0284c7; --border:#cbd5e1; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif; background:var(--bg); color:#e2e8f0; min-height:100vh; display:flex; flex-direction:column; align-items:center; padding:18px; }}
  header {{ width:100%; max-width:1280px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px; }}
  header h1 {{ font-size:18px; font-weight:700; color:#f8fafc; }}
  .btns {{ display:flex; gap:8px; align-items:center; }}
  button {{ background:#1e293b; color:#f8fafc; border:1px solid #475569; padding:7px 14px; border-radius:8px; cursor:pointer; font-size:13px; font-weight:600; }}
  button.active {{ background:var(--accent); border-color:#38bdf8; }}
  button:hover {{ filter:brightness(1.15); }}
  .spread {{ width:100%; max-width:1280px; background:var(--card); color:var(--ink); border-radius:14px; overflow:hidden; box-shadow:0 24px 60px rgba(0,0,0,0.45); display:grid; grid-template-columns:340px 1fr; min-height:660px; }}
  @media (max-width:900px) {{ .spread {{ grid-template-columns:1fr; }} }}
  .sidebar {{ background:#f1f5f9; border-right:2px solid var(--border); padding:20px; display:flex; flex-direction:column; gap:14px; }}
  .badge-row {{ display:flex; gap:8px; align-items:center; }}
  .step-num {{ background:#0284c7; color:#fff; font-weight:800; font-size:18px; padding:4px 12px; border-radius:8px; letter-spacing:0.5px; }}
  .bag-tag {{ background:#0f172a; color:#fff; font-size:12px; font-weight:700; padding:4px 10px; border-radius:6px; }}
  .sub-qty {{ background:#f97316; color:#fff; font-size:13px; font-weight:800; padding:3px 9px; border-radius:99px; margin-left:auto; }}
  .title {{ font-size:18px; font-weight:800; line-height:1.3; }}
  .subtitle {{ font-size:12px; color:#475569; }}
  .box {{ background:#fff; border:2px solid #0284c7; border-radius:10px; padding:10px 12px; }}
  .box h3 {{ font-size:12px; color:#0284c7; margin-bottom:6px; text-transform:uppercase; letter-spacing:0.4px; }}
  .part-item {{ display:flex; justify-content:space-between; font-size:12px; padding:3px 0; border-bottom:1px dashed #e2e8f0; gap:6px; }}
  .part-item:last-child {{ border-bottom:none; }}
  .cable-chip {{ display:flex; align-items:center; gap:7px; font-size:11.5px; padding:4px 0; border-bottom:1px dashed #e2e8f0; }}
  .dot {{ width:11px; height:11px; border-radius:50%; flex-shrink:0; }}
  .note {{ font-size:12px; line-height:1.45; background:#fffbeb; border:1px solid #f59e0b; border-radius:8px; padding:9px 11px; color:#78350f; }}
  .torque {{ font-size:11.5px; font-weight:700; color:#334155; background:#e2e8f0; padding:7px 10px; border-radius:6px; }}
  .stage {{ position:relative; display:flex; align-items:center; justify-content:center; padding:18px; background:linear-gradient(135deg,#ffffff,#eef2f7); }}
  .stage img {{ max-width:100%; max-height:620px; border-radius:8px; object-fit:contain; box-shadow:0 4px 16px rgba(15,23,42,0.08); }}
  .nav {{ width:100%; max-width:1280px; margin-top:12px; display:flex; justify-content:space-between; align-items:center; gap:10px; }}
  .progress {{ flex:1; height:8px; background:#1e293b; border-radius:99px; overflow:hidden; }}
  .bar {{ height:100%; background:#38bdf8; transition:width 0.2s; }}
</style>
</head>
<body>
<header>
  <h1>{html.escape(plan['title_ko'])} · LEGO 0→완성 플립북</h1>
  <div class="btns">
    <button id="btnHybrid" class="active" onclick="setEd('hybrid')">Hybrid (Nano Banana 3 표지)</button>
    <button id="btnEng" onclick="setEd('eng')">Pure Engineering (100% CAD)</button>
  </div>
</header>
<main class="spread">
  <aside class="sidebar">
    <div class="badge-row">
      <span class="step-num" id="pNum"></span>
      <span class="bag-tag" id="pBag"></span>
      <span class="sub-qty" id="pQty" style="display:none"></span>
    </div>
    <div>
      <div class="title" id="pTitle"></div>
      <div class="subtitle" id="pSub"></div>
    </div>
    <div class="box" id="partsBox"><h3>필요 부품 (Parts Box)</h3><div id="partsList"></div></div>
    <div class="box" id="cablesBox" style="border-color:#ea580c;display:none"><h3 style="color:#ea580c">케이블 · 커넥터 (docs/26)</h3><div id="cablesList"></div></div>
    <div class="torque" id="pTorque"></div>
    <div class="note" id="pNote"></div>
  </aside>
  <section class="stage"><img id="pImg" alt="assembly step"/></section>
</main>
<div class="nav">
  <button onclick="go(-1)">← 이전 (Prev)</button>
  <div class="progress"><div class="bar" id="pBar"></div></div>
  <span id="pIdx" style="font-size:13px;min-width:64px;text-align:center"></span>
  <button onclick="go(1)">다음 (Next) →</button>
</div>
<script>
const DATA = {data_json};
let idx = 0, ed = 'hybrid';
function setEd(mode) {{
  ed = mode;
  document.getElementById('btnHybrid').classList.toggle('active', mode==='hybrid');
  document.getElementById('btnEng').classList.toggle('active', mode==='eng');
  render();
}}
function go(d) {{
  idx = Math.max(0, Math.min(DATA.pages.length - 1, idx + d));
  render();
}}
function render() {{
  const p = DATA.pages[idx];
  document.getElementById('pNum').textContent = p.num;
  document.getElementById('pBag').textContent = p.bag;
  const qEl = document.getElementById('pQty');
  if (p.sub_qty && p.sub_qty > 1) {{ qEl.style.display='inline'; qEl.textContent='×'+p.sub_qty; }} else {{ qEl.style.display='none'; }}
  document.getElementById('pTitle').textContent = p.title;
  document.getElementById('pSub').textContent = p.sub;
  document.getElementById('pTorque').textContent = p.fasteners || '';
  document.getElementById('pNote').textContent = p.notes || '';
  const pl = document.getElementById('partsList');
  pl.innerHTML = '';
  if (p.parts && p.parts.length) {{
    document.getElementById('partsBox').style.display='block';
    p.parts.forEach(pt => {{
      const row = document.createElement('div');
      row.className='part-item';
      row.innerHTML = `<span><b>${{pt.pn}}</b> · ${{pt.name}}</span><span><b>×${{pt.qty}}</b></span>`;
      pl.appendChild(row);
    }});
  }} else {{
    document.getElementById('partsBox').style.display='none';
  }}
  const cl = document.getElementById('cablesList');
  cl.innerHTML = '';
  if (p.cables && p.cables.length) {{
    document.getElementById('cablesBox').style.display='block';
    p.cables.forEach(cb => {{
      const row = document.createElement('div');
      row.className='cable-chip';
      row.innerHTML = `<span class="dot" style="background:${{cb.color}}"></span><span><b>${{cb.ref}}</b> (${{cb.dir}}) → <b>${{cb.plug}}</b><br/><span style="color:#475569">${{cb.spec}}</span></span>`;
      cl.appendChild(row);
    }});
  }} else {{
    document.getElementById('cablesBox').style.display='none';
  }}
  const src = (ed==='hybrid' ? p.img_hybrid : p.img_eng) || p.img_eng || p.img_hybrid || '';
  document.getElementById('pImg').src = src;
  document.getElementById('pIdx').textContent = `${{idx+1}} / ${{DATA.pages.length}}`;
  document.getElementById('pBar').style.width = `${{((idx+1)/DATA.pages.length)*100}}%`;
}}
document.addEventListener('keydown', e => {{
  if (e.key === 'ArrowRight') go(1);
  if (e.key === 'ArrowLeft') go(-1);
}});
render();
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="LEGO-Style 0-to-Finish Assembly Manual Planner & Flipbook Builder")
    ap.add_argument("--profile", choices=["gaitlite_w1", "exo_12dof"], default=None)
    ap.add_argument("--out-json", type=Path)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)

    if args.profile is None:
        if args.demo:
            args.profile = "gaitlite_w1"
        else:
            ap.error("--profile is required unless --demo is specified")

    plan = build_manual_plan(args.profile)
    audit = validate_manual_plan(plan)
    payload = {"plan": plan, "audit": audit}
    txt = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt, encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    return 0 if audit["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
