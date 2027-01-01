#!/usr/bin/env python3
"""Multi-Sheet Crisp Black-on-White 2D General Arrangement (GA) SVG Generator.

Produces two publication-grade engineering arrangement sheets inspired by
@meta_pavy Photo 2 (black-on-white vector CAD plates, dashed centerlines,
cross-hatching, dimension arrows, principal particulars, and ISO title blocks):

  - GA-01 (`ga_sheet_1_profile_and_section.svg`):
      Outboard Profile (Right Elevation) + Inboard Centerline Cutaway Section
      + Principal Particulars + Mass & Power Budget + Title Block
  - GA-02 (`ga_sheet_2_plan_and_details.svg`):
      Pelvis Deck Plan View + Concentric QDD Actuator Cross-Section
      + Footplate 3-Zone GRF Sensor Plan + Equipment Legend + Title Block

All outputs are pure Python 3 stdlib SVG with zero external dependencies and
explicit `CONCEPT — NOT FOR CONSTRUCTION` banners.
"""

from __future__ import annotations

import html
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _svg_defs() -> str:
    return """  <defs>
    <pattern id="hatch45" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="#64748b" stroke-width="0.9"/>
    </pattern>
    <pattern id="hatchCu" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
      <line x1="0" y1="0" x2="0" y2="6" stroke="#b45309" stroke-width="0.8"/>
    </pattern>
    <marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,1 L7,4 L0,7 z" fill="#0f172a"/>
    </marker>
    <style>
      .outline { fill: none; stroke: #0f172a; stroke-width: 1.8; }
      .thin { fill: none; stroke: #334155; stroke-width: 0.9; }
      .dim { fill: none; stroke: #0f172a; stroke-width: 0.85; marker-start: url(#arr); marker-end: url(#arr); }
      .center { fill: none; stroke: #475569; stroke-width: 0.8; stroke-dasharray: 8,3,1.5,3; }
      .hidden { fill: none; stroke: #64748b; stroke-width: 0.8; stroke-dasharray: 4,3; }
      .title { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 13px; font-weight: 700; fill: #0f172a; }
      .sub { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 9.5px; font-weight: 700; fill: #334155; }
      .lbl { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 8.5px; fill: #0f172a; }
      .small { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 7.5px; fill: #475569; }
      .warn { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 10px; font-weight: 700; fill: #991b1b; }
    </style>
  </defs>"""


def _frame_and_titleblock(dwg_no: str, sheet_title: str, twin: dict[str, Any], scale: str) -> str:
    inp = twin["inputs"]
    return f"""  <!-- Outer Sheet Border & Zone Grid -->
  <rect x="14" y="14" width="1172" height="812" fill="#ffffff" stroke="#0f172a" stroke-width="2.2"/>
  <rect x="22" y="22" width="1156" height="796" fill="none" stroke="#0f172a" stroke-width="0.9"/>
  <g class="small" text-anchor="middle">
    <text x="160" y="20">1</text><text x="380" y="20">2</text><text x="600" y="20">3</text><text x="820" y="20">4</text><text x="1040" y="20">5</text>
    <text x="160" y="824">1</text><text x="380" y="824">2</text><text x="600" y="824">3</text><text x="820" y="824">4</text><text x="1040" y="824">5</text>
  </g>
  <!-- Title Block (Bottom Right) -->
  <g transform="translate(768, 694)">
    <rect x="0" y="0" width="410" height="124" fill="#ffffff" stroke="#0f172a" stroke-width="1.6"/>
    <rect x="0" y="0" width="410" height="24" fill="#fef2f2" stroke="#991b1b" stroke-width="1.2"/>
    <text x="205" y="16" class="warn" text-anchor="middle">CONCEPT &#8212; NOT FOR CONSTRUCTION / CLINICAL USE</text>
    <line x1="0" y1="56" x2="410" y2="56" stroke="#0f172a" stroke-width="0.9"/>
    <line x1="0" y1="88" x2="410" y2="88" stroke="#0f172a" stroke-width="0.9"/>
    <line x1="250" y1="56" x2="250" y2="124" stroke="#0f172a" stroke-width="0.9"/>
    <line x1="330" y1="56" x2="330" y2="124" stroke="#0f172a" stroke-width="0.9"/>
    <text x="10" y="40" class="title">{_esc(sheet_title)}</text>
    <text x="10" y="51" class="small">{_esc(twin["display_name"])} · {_esc(inp["terrain_label"])}</text>
    <text x="10" y="70" class="small">REGULATORY TARGET</text>
    <text x="10" y="82" class="lbl">{_esc(twin["regulatory_target"])}</text>
    <text x="258" y="70" class="small">DWG NO.</text>
    <text x="258" y="83" class="title">{_esc(dwg_no)}</text>
    <text x="338" y="70" class="small">SCALE</text>
    <text x="338" y="83" class="lbl">{_esc(scale)}</text>
    <text x="10" y="102" class="small">DESIGN BASIS</text>
    <text x="10" y="116" class="lbl">Patient {inp["patient_mass_kg"]} kg · Height {inp["height_m"]} m · v={inp["speed_ms"]} m/s</text>
    <text x="258" y="102" class="small">UNITS</text>
    <text x="258" y="116" class="lbl">mm (Z-up)</text>
    <text x="338" y="102" class="small">REV / DATE</text>
    <text x="338" y="116" class="lbl">v{_esc(twin["skill_version"])}</text>
  </g>"""


def render_ga_sheet_1_svg(assembly: dict[str, Any], twin: dict[str, Any]) -> str:
    """Sheet GA-01: Outboard Profile (Right Elevation) & Inboard Centerline Cutaway Section."""
    a = twin["anthropometry_m"]
    pw_mm = round(a["pelvis_width_m"] * 1000)
    tl_mm = round(a["thigh_length_m"] * 1000)
    sl_mm = round(a["shank_length_m"] * 1000)
    fl_mm = round(a["foot_length_m"] * 1000)
    ah_mm = round(a["ankle_height_m"] * 1000)
    hip_z = round(a["hip_height_m"] * 1000)
    knee_z = ah_mm + sl_mm
    tot_h = hip_z + 205

    # Horizontal layout scale: 0.24 px/mm for full-length elevation lying horizontally or vertical scale
    # Use crisp standing elevation side-by-side: Outboard (left) + Cutaway Section (right)
    sc = 0.44  # 1150 mm -> 506 px
    base_y = 630

    def y_of(z_mm: float) -> float:
        return base_y - z_mm * sc

    y_sole = y_of(0)
    y_ankle = y_of(ah_mm)
    y_knee = y_of(knee_z)
    y_hip = y_of(hip_z)
    y_top = y_of(tot_h)

    eb = twin["energy_balance"]
    th = twin["thermal_2d_section"]
    fea = twin["component_fea"]
    st = twin["stability"]

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 840" width="1200" height="840">
  <rect x="0" y="0" width="1200" height="840" fill="#ffffff"/>
{_svg_defs()}
{_frame_and_titleblock("GA-01", "GENERAL ARRANGEMENT — PROFILE & SECTION", twin, "1 : 4.5 (approx)")}

  <!-- VIEW 1 FRAME: OUTBOARD PROFILE (RIGHT ELEVATION) -->
  <rect x="38" y="38" width="540" height="638" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="52" y="58" class="title">A. OUTBOARD PROFILE (RIGHT ELEVATION)</text>
  <text x="52" y="72" class="small">Datum Z=0 at foot sole · Right-handed REP-103 (+X forward, +Z up)</text>

  <!-- Ground line & elevation datums -->
  <line x1="65" y1="{y_sole:.1f}" x2="555" y2="{y_sole:.1f}" stroke="#0f172a" stroke-width="1.6"/>
  <line x1="95" y1="{y_ankle:.1f}" x2="430" y2="{y_ankle:.1f}" class="center"/>
  <line x1="95" y1="{y_knee:.1f}" x2="430" y2="{y_knee:.1f}" class="center"/>
  <line x1="95" y1="{y_hip:.1f}" x2="430" y2="{y_hip:.1f}" class="center"/>
  <line x1="270" y1="{y_top - 18:.1f}" x2="270" y2="{y_sole + 12:.1f}" class="center"/>

  <!-- Outboard Exoskeleton Silhouette (x_center=270) -->
  <!-- Lumbar + Battery Pack Pod -->
  <rect x="192" y="{y_of(hip_z + 190):.1f}" width="46" height="{180 * sc:.1f}" rx="4" fill="#f8fafc" stroke="#0f172a" stroke-width="1.7"/>
  <rect x="238" y="{y_of(hip_z + 90):.1f}" width="48" height="{92 * sc:.1f}" rx="3" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.7"/>
  <!-- Waist harness cuff -->
  <rect x="278" y="{y_of(hip_z + 94):.1f}" width="24" height="{96 * sc:.1f}" rx="3" fill="none" stroke="#0f172a" stroke-width="1.5"/>
  <!-- Hip QDD Actuator -->
  <circle cx="270" cy="{y_hip:.1f}" r="25" fill="#ffffff" stroke="#0f172a" stroke-width="2.0"/>
  <circle cx="270" cy="{y_hip:.1f}" r="14" class="thin"/>
  <circle cx="270" cy="{y_hip:.1f}" r="4" fill="#0f172a"/>
  <!-- Thigh Tube & Cuff -->
  <rect x="259" y="{y_hip + 18:.1f}" width="22" height="{(y_knee - y_hip) - 34:.1f}" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.7"/>
  <rect x="282" y="{y_of(knee_z + tl_mm * 0.58):.1f}" width="32" height="{68 * sc:.1f}" rx="3" fill="#f8fafc" stroke="#0f172a" stroke-width="1.4"/>
  <!-- Cable Conduit -->
  <rect x="249" y="{y_hip + 12:.1f}" width="7" height="{(y_knee - y_hip) * 0.92:.1f}" fill="#e2e8f0" stroke="#475569" stroke-width="1.0"/>
  <!-- Knee QDD Actuator -->
  <circle cx="270" cy="{y_knee:.1f}" r="21" fill="#ffffff" stroke="#0f172a" stroke-width="1.9"/>
  <circle cx="270" cy="{y_knee:.1f}" r="11" class="thin"/>
  <circle cx="270" cy="{y_knee:.1f}" r="3.5" fill="#0f172a"/>
  <!-- Shank Tube & Cuff -->
  <rect x="261" y="{y_knee + 16:.1f}" width="18" height="{(y_ankle - y_knee) - 28:.1f}" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.7"/>
  <rect x="280" y="{y_of(ah_mm + sl_mm * 0.68):.1f}" width="28" height="{60 * sc:.1f}" rx="3" fill="#f8fafc" stroke="#0f172a" stroke-width="1.4"/>
  <!-- Ankle Fork & Carbon Footplate -->
  <rect x="254" y="{y_ankle - 16:.1f}" width="32" height="28" rx="3" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.6"/>
  <rect x="236" y="{y_sole - 10:.1f}" width="{fl_mm * sc:.1f}" height="10" rx="2" fill="#0f172a" stroke="#0f172a" stroke-width="1.2"/>
  <rect x="244" y="{y_sole - 15:.1f}" width="{fl_mm * sc * 0.78:.1f}" height="5" fill="#ffffff" stroke="#0f172a" stroke-width="0.9"/>

  <!-- Dimension Lines (View 1) -->
  <line x1="112" y1="{y_top:.1f}" x2="112" y2="{y_sole:.1f}" class="dim"/>
  <text x="104" y="{0.5 * (y_top + y_sole):.1f}" class="lbl" text-anchor="middle" transform="rotate(-90 104 {0.5 * (y_top + y_sole):.1f})">TOTAL {tot_h} mm</text>
  <line x1="395" y1="{y_hip:.1f}" x2="395" y2="{y_knee:.1f}" class="dim"/>
  <text x="403" y="{0.5 * (y_hip + y_knee):.1f}" class="lbl">THIGH {tl_mm} mm</text>
  <line x1="395" y1="{y_knee:.1f}" x2="395" y2="{y_ankle:.1f}" class="dim"/>
  <text x="403" y="{0.5 * (y_knee + y_ankle):.1f}" class="lbl">SHANK {sl_mm} mm</text>
  <line x1="395" y1="{y_ankle:.1f}" x2="395" y2="{y_sole:.1f}" class="dim"/>
  <text x="403" y="{y_ankle + 16:.1f}" class="lbl">ANKLE {ah_mm} mm</text>
  <line x1="236" y1="{y_sole + 20:.1f}" x2="{236 + fl_mm * sc:.1f}" y2="{y_sole + 20:.1f}" class="dim"/>
  <text x="{236 + fl_mm * sc * 0.5:.1f}" y="{y_sole + 34:.1f}" class="lbl" text-anchor="middle">FOOT {fl_mm} mm</text>

  <!-- Callouts -->
  <g class="small">
    <text x="435" y="{y_hip - 12:.1f}" font-weight="700">HIP QDD ACTUATOR</text>
    <text x="435" y="{y_hip:.1f}">Peak {_esc(twin["torques_and_grf"]["hip_peak_nm"])} N·m</text>
    <text x="435" y="{y_knee - 6:.1f}" font-weight="700">KNEE QDD ACTUATOR</text>
    <text x="435" y="{y_knee + 6:.1f}">Peak {_esc(twin["torques_and_grf"]["knee_peak_nm"])} N·m</text>
    <text x="155" y="{y_of(hip_z + 170):.1f}" text-anchor="end">BATTERY + COMPUTE</text>
    <text x="155" y="{y_of(hip_z + 145):.1f}" text-anchor="end">BAY (IEC 62133-2)</text>
  </g>

  <!-- VIEW 2 FRAME: INBOARD CENTERLINE CUTAWAY SECTION -->
  <rect x="592" y="38" width="570" height="638" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="606" y="58" class="title">B. INBOARD CENTERLINE CUTAWAY SECTION (A&#8211;A)</text>
  <text x="606" y="72" class="small">Hatched structure showing internal Battery, 8L FOC PCB, Heatsink, STO &amp; QDD Bay</text>

  <!-- Ground & centerlines -->
  <line x1="620" y1="{y_sole:.1f}" x2="1140" y2="{y_sole:.1f}" stroke="#0f172a" stroke-width="1.6"/>
  <line x1="875" y1="{y_top - 18:.1f}" x2="875" y2="{y_sole + 12:.1f}" class="center"/>

  <!-- Sectioned lumbar & electronics enclosure (with hatch45 wall) -->
  <rect x="748" y="{y_of(hip_z + 210):.1f}" width="175" height="{215 * sc:.1f}" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.8"/>
  <rect x="758" y="{y_of(hip_z + 200):.1f}" width="155" height="{195 * sc:.1f}" fill="#ffffff" stroke="#0f172a" stroke-width="1.1"/>
  <!-- Internal 15S4P Battery Cell Array -->
  <rect x="765" y="{y_of(hip_z + 188):.1f}" width="48" height="{142 * sc:.1f}" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.3"/>
  <line x1="777" y1="{y_of(hip_z + 188):.1f}" x2="777" y2="{y_of(hip_z + 46):.1f}" class="thin"/>
  <line x1="789" y1="{y_of(hip_z + 188):.1f}" x2="789" y2="{y_of(hip_z + 46):.1f}" class="thin"/>
  <line x1="801" y1="{y_of(hip_z + 188):.1f}" x2="801" y2="{y_of(hip_z + 46):.1f}" class="thin"/>
  <rect x="765" y="{y_of(hip_z + 196):.1f}" width="48" height="7" fill="url(#hatchCu)" stroke="#b45309" stroke-width="1.0"/>
  <!-- Internal Compute Box + 8L PCB + Heatsink + STO -->
  <rect x="822" y="{y_of(hip_z + 182):.1f}" width="44" height="{68 * sc:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.2"/>
  <rect x="822" y="{y_of(hip_z + 96):.1f}" width="14" height="{82 * sc:.1f}" fill="#0f172a" stroke="#0f172a" stroke-width="1.0"/>
  <rect x="840" y="{y_of(hip_z + 96):.1f}" width="18" height="{74 * sc:.1f}" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.0"/>
  <rect x="866" y="{y_of(hip_z + 92):.1f}" width="38" height="{58 * sc:.1f}" fill="#fef2f2" stroke="#991b1b" stroke-width="1.2"/>

  <!-- Sectioned hollow thigh & shank tubes -->
  <rect x="863" y="{y_hip + 22:.1f}" width="24" height="{(y_knee - y_hip) - 42:.1f}" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.5"/>
  <rect x="868" y="{y_hip + 22:.1f}" width="14" height="{(y_knee - y_hip) - 42:.1f}" fill="#ffffff" stroke="#0f172a" stroke-width="0.9"/>
  <rect x="865" y="{y_knee + 18:.1f}" width="20" height="{(y_ankle - y_knee) - 34:.1f}" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.5"/>
  <rect x="869" y="{y_knee + 18:.1f}" width="12" height="{(y_ankle - y_knee) - 34:.1f}" fill="#ffffff" stroke="#0f172a" stroke-width="0.9"/>
  <!-- Cutaway QDD Hip -->
  <circle cx="875" cy="{y_hip:.1f}" r="25" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.8"/>
  <circle cx="875" cy="{y_hip:.1f}" r="18" fill="url(#hatchCu)" stroke="#b45309" stroke-width="1.2"/>
  <circle cx="875" cy="{y_hip:.1f}" r="11" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>
  <circle cx="875" cy="{y_hip:.1f}" r="5" fill="#0f172a"/>
  <!-- Cutaway Footplate + 3-Zone Load Cell -->
  <rect x="840" y="{y_sole - 12:.1f}" width="{fl_mm * sc:.1f}" height="12" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.4"/>
  <rect x="848" y="{y_sole - 18:.1f}" width="18" height="6" fill="#0f172a"/>
  <rect x="{848 + fl_mm * sc * 0.36:.1f}" y="{y_sole - 18:.1f}" width="18" height="6" fill="#475569"/>
  <rect x="{848 + fl_mm * sc * 0.70:.1f}" y="{y_sole - 18:.1f}" width="18" height="6" fill="#0f172a"/>

  <!-- Section Leaders -->
  <g class="lbl">
    <line x1="789" y1="{y_of(hip_z + 196):.1f}" x2="725" y2="{y_of(hip_z + 250):.1f}" class="thin"/>
    <text x="612" y="{y_of(hip_z + 250):.1f}">1. Cu BUSBAR &amp; FUSE</text>
    <line x1="765" y1="{y_of(hip_z + 120):.1f}" x2="725" y2="{y_of(hip_z + 120):.1f}" class="thin"/>
    <text x="612" y="{y_of(hip_z + 124):.1f}">2. {_esc(eb["bus_v"])}V CELL PACK</text>
    <line x1="866" y1="{y_of(hip_z + 160):.1f}" x2="948" y2="{y_of(hip_z + 185):.1f}" class="thin"/>
    <text x="954" y="{y_of(hip_z + 188):.1f}">3. COMPUTE (MCU + JETSON)</text>
    <line x1="858" y1="{y_of(hip_z + 75):.1f}" x2="948" y2="{y_of(hip_z + 115):.1f}" class="thin"/>
    <text x="954" y="{y_of(hip_z + 118):.1f}">4. 8L FOC PCB + eGaN FINS</text>
    <line x1="904" y1="{y_of(hip_z + 65):.1f}" x2="948" y2="{y_of(hip_z + 65):.1f}" class="thin"/>
    <text x="954" y="{y_of(hip_z + 68):.1f}">5. DUAL-CH HW STO RELAY</text>
    <line x1="900" y1="{y_hip:.1f}" x2="948" y2="{y_hip:.1f}" class="thin"/>
    <text x="954" y="{y_hip + 3:.1f}">6. QDD STATOR / Cu / 9:1</text>
    <line x1="887" y1="{y_hip + 75:.1f}" x2="948" y2="{y_hip + 75:.1f}" class="thin"/>
    <text x="954" y="{y_hip + 78:.1f}">7. CFRP HOLLOW TUBE</text>
    <text x="954" y="{y_sole - 10:.1f}">8. 3-ZONE GRF LOAD CELLS</text>
  </g>

  <!-- BOTTOM TABLES: PRINCIPAL PARTICULARS & MASS/POWER BUDGET -->
  <g transform="translate(38, 694)">
    <rect x="0" y="0" width="365" height="124" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>
    <rect x="0" y="0" width="365" height="20" fill="#0f172a"/>
    <text x="8" y="14" class="small" fill="#ffffff" font-weight="700">PRINCIPAL PARTICULARS</text>
    <g class="lbl">
      <text x="8" y="36">Profile / DOF:</text><text x="165" y="36" font-weight="700">{_esc(twin["short_name"])} ({twin["dof"]}-DOF)</text>
      <text x="8" y="52">Pelvis Width:</text><text x="165" y="52">{pw_mm} mm (Winter 0.191·H)</text>
      <text x="8" y="68">Thigh / Shank:</text><text x="165" y="68">{tl_mm} / {sl_mm} mm</text>
      <text x="8" y="84">Foot / Ankle H:</text><text x="165" y="84">{fl_mm} / {ah_mm} mm</text>
      <text x="8" y="100">Watertight Parts:</text><text x="165" y="100">{assembly["part_count"]} parts ({assembly["total_triangles"]} tris)</text>
      <text x="8" y="116">Static / Fatigue SF:</text><text x="165" y="116">{fea["sf_static"]} / {fea["sf_fatigue_1e7"]} (Kt={fea["kt_fillet"]})</text>
    </g>
  </g>
  <g transform="translate(415, 694)">
    <rect x="0" y="0" width="340" height="124" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>
    <rect x="0" y="0" width="340" height="20" fill="#0f172a"/>
    <text x="8" y="14" class="small" fill="#ffffff" font-weight="700">MASS, POWER &amp; SAFETY SUMMARY</text>
    <g class="lbl">
      <text x="8" y="36">Patient / Exo Mass:</text><text x="158" y="36">{twin["inputs"]["patient_mass_kg"]} / {twin["inputs"]["exo_mass_kg"]} kg</text>
      <text x="8" y="52">Battery Pack:</text><text x="158" y="52">{_esc(eb["battery_spec"])}</text>
      <text x="8" y="68">Net Power / Regen:</text><text x="158" y="68">{eb["net_power_w"]} W / -{eb["regen_power_w"]} W</text>
      <text x="8" y="84">Est. Runtime:</text><text x="158" y="84">{eb["runtime_h"]} h (85% DoD)</text>
      <text x="8" y="100">Touch Temp (Skin):</text><text x="158" y="100">{th["t_cuff_skin_c"]} °C (limit &lt;= 41.0 °C)</text>
      <text x="8" y="116">Stability Criteria:</text><text x="158" y="116">{st["pass_count"]} / {st["total_criteria"]} PASS</text>
    </g>
  </g>
</svg>
"""


def render_ga_sheet_2_svg(assembly: dict[str, Any], twin: dict[str, Any]) -> str:
    """Sheet GA-02: Pelvis Deck Plan, Concentric QDD Section & Footplate 3-Zone GRF Plan."""
    a = twin["anthropometry_m"]
    pw_mm = round(a["pelvis_width_m"] * 1000)
    fl_mm = round(a["foot_length_m"] * 1000)
    qm = twin["qdd_sole_microsim"]

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 840" width="1200" height="840">
  <rect x="0" y="0" width="1200" height="840" fill="#ffffff"/>
{_svg_defs()}
{_frame_and_titleblock("GA-02", "PLAN VIEWS — PELVIS, QDD SECTION & FOOTPLATE", twin, "1 : 2.5 (approx)")}

  <!-- FRAME 1: PELVIS DECK & HARNESS PLAN VIEW (TOP DOWN) -->
  <rect x="38" y="38" width="560" height="320" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="52" y="58" class="title">C. PELVIS DECK &amp; ELECTRONICS BAY PLAN (TOP VIEW)</text>
  <line x1="318" y1="80" x2="318" y2="338" class="center"/>
  <line x1="78" y1="210" x2="558" y2="210" class="center"/>
  <!-- Outer frame U-shape -->
  <rect x="135" y="120" width="366" height="176" rx="14" fill="none" stroke="#0f172a" stroke-width="2.0"/>
  <rect x="155" y="138" width="326" height="72" fill="#f8fafc" stroke="#0f172a" stroke-width="1.3"/>
  <!-- Internal modules -->
  <rect x="206" y="146" width="224" height="56" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.4"/>
  <rect x="218" y="152" width="200" height="44" fill="#ffffff" stroke="#0f172a" stroke-width="1.0"/>
  <text x="318" y="178" class="lbl" text-anchor="middle">15S4P LiFePO4 PACK + BMS</text>
  <rect x="165" y="218" width="118" height="62" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.3"/>
  <text x="224" y="252" class="small" text-anchor="middle">8L FOC PCB + eGaN</text>
  <rect x="353" y="218" width="118" height="62" fill="#f1f5f9" stroke="#0f172a" stroke-width="1.3"/>
  <text x="412" y="246" class="small" text-anchor="middle">STO RELAY +</text>
  <text x="412" y="258" class="small" text-anchor="middle">MCU/JETSON</text>
  <!-- Left / Right Hip QDD flanges -->
  <rect x="92" y="168" width="43" height="84" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.6"/>
  <rect x="501" y="168" width="43" height="84" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.6"/>
  <text x="114" y="214" class="small" text-anchor="middle">QDD L</text>
  <text x="522" y="214" class="small" text-anchor="middle">QDD R</text>
  <!-- Dimensions -->
  <line x1="135" y1="320" x2="501" y2="320" class="dim"/>
  <text x="318" y="335" class="lbl" text-anchor="middle">PELVIS FRAME WIDTH {pw_mm} mm</text>

  <!-- FRAME 2: QDD ACTUATOR CONCENTRIC CROSS-SECTION -->
  <rect x="614" y="38" width="548" height="320" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="628" y="58" class="title">D. QDD ACTUATOR CONCENTRIC SECTION (SCALE 1:1.2)</text>
  <line x1="830" y1="90" x2="830" y2="335" class="center"/>
  <line x1="705" y1="212" x2="955" y2="212" class="center"/>
  <!-- Concentric rings -->
  <circle cx="830" cy="212" r="106" fill="url(#hatch45)" stroke="#0f172a" stroke-width="2.0"/>
  <circle cx="830" cy="212" r="92" fill="#f8fafc" stroke="#0f172a" stroke-width="1.4"/>
  <circle cx="830" cy="212" r="76" fill="url(#hatchCu)" stroke="#b45309" stroke-width="1.4"/>
  <circle cx="830" cy="212" r="58" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>
  <circle cx="830" cy="212" r="42" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>
  <circle cx="830" cy="212" r="24" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.2"/>
  <circle cx="830" cy="212" r="10" fill="#0f172a"/>
  <!-- Planet gears (3×) -->
  <circle cx="830" cy="180" r="9" fill="#ffffff" stroke="#0f172a" stroke-width="1.1"/>
  <circle cx="802" cy="228" r="9" fill="#ffffff" stroke="#0f172a" stroke-width="1.1"/>
  <circle cx="858" cy="228" r="9" fill="#ffffff" stroke="#0f172a" stroke-width="1.1"/>
  <!-- Leaders -->
  <g class="lbl">
    <line x1="930" y1="185" x2="980" y2="128" class="thin"/><text x="985" y="131">Al 7075 Housing (&#216;112)</text>
    <line x1="910" y1="205" x2="980" y2="164" class="thin"/><text x="985" y="167">M270-35A Stator Core</text>
    <line x1="896" y1="226" x2="980" y2="200" class="thin"/><text x="985" y="203">Cu End-Windings (AWG 19)</text>
    <line x1="882" y1="242" x2="980" y2="236" class="thin"/><text x="985" y="239">NdFeB N52SH Rotor</text>
    <line x1="862" y1="232" x2="980" y2="272" class="thin"/><text x="985" y="275">SCM415 {qm["gear_ratio"]}:1 Planetary</text>
    <text x="985" y="305" class="small">Pole Pairs: {qm["pole_pairs"]} · Ripple: {qm["torque_ripple_pct"]}%</text>
    <text x="985" y="320" class="small">Airgap Flux: {qm["airgap_flux_t"]} T · {qm["gear_mesh_hz"]} Hz</text>
  </g>

  <!-- FRAME 3: FOOTPLATE & 3-ZONE GRF SENSOR PLAN -->
  <rect x="38" y="374" width="560" height="302" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="52" y="394" class="title">E. FOOTPLATE &amp; 3-ZONE GRF SENSOR PLAN (BOTTOM VIEW)</text>
  <line x1="98" y1="528" x2="540" y2="528" class="center"/>
  <!-- Footplate contour -->
  <rect x="122" y="458" width="380" height="140" rx="46" fill="#f8fafc" stroke="#0f172a" stroke-width="2.0"/>
  <!-- 3 GRF load cell zones -->
  <rect x="150" y="484" width="76" height="88" rx="8" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.4"/>
  <text x="188" y="524" class="lbl" text-anchor="middle" font-weight="700">HEEL</text>
  <text x="188" y="540" class="small" text-anchor="middle">{qm["heel_pressure_kpa"]} kPa</text>
  <rect x="262" y="490" width="90" height="76" rx="8" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>
  <text x="307" y="524" class="lbl" text-anchor="middle" font-weight="700">MIDFOOT</text>
  <text x="307" y="540" class="small" text-anchor="middle">{qm["midfoot_pressure_kpa"]} kPa</text>
  <rect x="386" y="482" width="88" height="92" rx="8" fill="url(#hatch45)" stroke="#0f172a" stroke-width="1.4"/>
  <text x="430" y="524" class="lbl" text-anchor="middle" font-weight="700">FOREFOOT</text>
  <text x="430" y="540" class="small" text-anchor="middle">{qm["forefoot_pressure_kpa"]} kPa</text>
  <!-- Ankle Fork Bolts -->
  <circle cx="215" cy="472" r="4" fill="#0f172a"/><circle cx="245" cy="472" r="4" fill="#0f172a"/>
  <circle cx="215" cy="584" r="4" fill="#0f172a"/><circle cx="245" cy="584" r="4" fill="#0f172a"/>
  <line x1="122" y1="628" x2="502" y2="628" class="dim"/>
  <text x="312" y="644" class="lbl" text-anchor="middle">FOOTPLATE LENGTH {fl_mm} mm · CFRP PREPREG 6 mm · 6× M3 + 4× M4</text>

  <!-- FRAME 4: EQUIPMENT LEGEND & FASTENER SCHEDULE -->
  <rect x="614" y="374" width="548" height="302" fill="none" stroke="#cbd5e1" stroke-width="0.9"/>
  <text x="628" y="394" class="title">F. EQUIPMENT LEGEND &amp; FASTENER SCHEDULE</text>
  <g transform="translate(632, 412)" class="lbl">
    <text x="0" y="14" font-weight="700">ITEM / LAYER</text><text x="215" y="14" font-weight="700">MATERIAL / SPEC</text><text x="392" y="14" font-weight="700">FASTENER</text>
    <line x1="0" y1="22" x2="510" y2="22" stroke="#0f172a" stroke-width="1.2"/>
    <text x="0" y="42">Pelvis Main Frame [struct]</text><text x="215" y="42">Al 7075-T6 CNC</text><text x="392" y="42">12× M6 SHCS</text>
    <text x="0" y="64">Thigh/Shank Tubes [struct]</text><text x="215" y="64">CFRP T700 Hollow</text><text x="392" y="64">Clamp M5</text>
    <text x="0" y="86">Hip/Knee Yokes [struct]</text><text x="215" y="86">Ti-6Al-4V / 7075</text><text x="392" y="86">8× M6 Torx</text>
    <text x="0" y="108">Battery Cell Core [interior]</text><text x="215" y="108">LiFePO4 21700 Array</text><text x="392" y="108">IEC 62133 Cage</text>
    <text x="0" y="130">8L FOC Mainboard [interior]</text><text x="215" y="130">FR-4 Tg170 / 2 oz Cu</text><text x="392" y="130">8× M3 Standoff</text>
    <text x="0" y="152">Dual STO Relay [interior]</text><text x="215" y="152">PBT UL94 V-0 AgSnO2</text><text x="392" y="152">4× M3 Locknut</text>
    <text x="0" y="174">THK RB Bearing [interior]</text><text x="215" y="174">SUJ2 Cross-Roller</text><text x="392" y="174">12× M4 Bolts</text>
    <text x="0" y="196">Interface Cuffs [cuff]</text><text x="215" y="196">PA12-CF30 + EVA</text><text x="392" y="196">Cam-Ratchet / Twin-Tab QR</text>
    <text x="0" y="218">Cable Conduit [outfitting]</text><text x="215" y="218">TPU FR V-0 Shielded</text><text x="392" y="218">6× P-Clip M3</text>
    <text x="0" y="240" font-weight="700">Total Parts: {assembly["part_count"]} (Watertight: {assembly["all_watertight"]})</text>
  </g>
</svg>
"""
