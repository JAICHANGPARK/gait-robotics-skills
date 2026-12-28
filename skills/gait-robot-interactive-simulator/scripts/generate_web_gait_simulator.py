#!/usr/bin/env python3
"""Generate a self-contained, offline interactive HTML5 Canvas gait-robot simulator.

Zero external dependencies (Python 3 stdlib only, zero external CDN URLs in HTML).
Visualizes 6 gait disorders (including 12-DOF complete-SCI), patient-specific
anthropometry sliders, sagittal + coronal/ZMP balance polygon views, live joint
angle & torque/HOCBF oscilloscopes, push/spasm/E-Stop fault injection, and JSON
config export.
"""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any, Dict

DISORDER_PRESETS: Dict[str, Dict[str, Any]] = {
    "complete_sci": {
        "label": "Complete SCI (AIS A/B, 12-DOF)",
        "mode": "complete_sci",
        "voluntary_gain": 0.0,
        "deficit_hip_deg": 0.0,
        "deficit_knee_deg": 0.0,
        "deficit_ankle_deg": -12.0,
        "assist_gain_pct": 95,
        "torque_limit_nm": 75,
        "cadence_hz": 0.30,
        "step_len_m": 0.34,
        "ds_pct": 54,
        "speed_min_mps": 0.10,
        "speed_max_mps": 0.45,
        "speed_ref": "0.10-0.45 m/s (Louie 2015: 0.26 m/s)",
        "fallback": "HOLDING_BRAKE_LOCK",
        "power_base_w": 195,
    },
    "stroke_hemiparesis": {
        "label": "Stroke Hemiparesis (Unilateral AAN)",
        "mode": "incomplete_qdd",
        "voluntary_gain": 0.45,
        "deficit_hip_deg": -8.0,
        "deficit_knee_deg": -18.0,
        "deficit_ankle_deg": -14.0,
        "assist_gain_pct": 65,
        "torque_limit_nm": 38,
        "cadence_hz": 0.38,
        "step_len_m": 0.36,
        "ds_pct": 44,
        "speed_min_mps": 0.15,
        "speed_max_mps": 0.55,
        "speed_ref": "0.15-0.55 m/s (Perry 1995 <0.40 household)",
        "fallback": "COMPLIANT_RELEASE",
        "power_base_w": 68,
    },
    "foot_drop": {
        "label": "Foot Drop (Ankle Dorsiflexion Assist)",
        "mode": "incomplete_qdd",
        "voluntary_gain": 0.75,
        "deficit_hip_deg": 0.0,
        "deficit_knee_deg": -4.0,
        "deficit_ankle_deg": -20.0,
        "assist_gain_pct": 70,
        "torque_limit_nm": 28,
        "cadence_hz": 0.48,
        "step_len_m": 0.44,
        "ds_pct": 36,
        "speed_min_mps": 0.30,
        "speed_max_mps": 0.80,
        "speed_ref": "0.35-0.75 m/s (Perry limited comm.)",
        "fallback": "COMPLIANT_RELEASE",
        "power_base_w": 38,
    },
    "parkinsons_fog": {
        "label": "Parkinson's FOG (Hip Flexion Cue/Assist)",
        "mode": "incomplete_qdd",
        "voluntary_gain": 0.62,
        "deficit_hip_deg": -12.0,
        "deficit_knee_deg": -8.0,
        "deficit_ankle_deg": -4.0,
        "assist_gain_pct": 72,
        "torque_limit_nm": 30,
        "cadence_hz": 0.50,
        "step_len_m": 0.32,
        "ds_pct": 40,
        "speed_min_mps": 0.20,
        "speed_max_mps": 0.65,
        "speed_ref": "0.25-0.65 m/s (short-step PD cueing)",
        "fallback": "COMPLIANT_RELEASE",
        "power_base_w": 42,
    },
    "cp_crouch": {
        "label": "CP Crouch Gait (Knee Extension Assist)",
        "mode": "incomplete_qdd",
        "voluntary_gain": 0.55,
        "deficit_hip_deg": 10.0,
        "deficit_knee_deg": 22.0,
        "deficit_ankle_deg": 8.0,
        "assist_gain_pct": 75,
        "torque_limit_nm": 35,
        "cadence_hz": 0.44,
        "step_len_m": 0.38,
        "ds_pct": 40,
        "speed_min_mps": 0.20,
        "speed_max_mps": 0.65,
        "speed_ref": "0.25-0.65 m/s (CP crouch rehab)",
        "fallback": "COMPLIANT_RELEASE",
        "power_base_w": 56,
    },
    "geriatric_frailty": {
        "label": "Geriatric Frailty (<3 kg Daily Hip QDD)",
        "mode": "incomplete_qdd",
        "voluntary_gain": 0.68,
        "deficit_hip_deg": -6.0,
        "deficit_knee_deg": -5.0,
        "deficit_ankle_deg": -3.0,
        "assist_gain_pct": 48,
        "torque_limit_nm": 18,
        "cadence_hz": 0.58,
        "step_len_m": 0.48,
        "ds_pct": 32,
        "speed_min_mps": 0.35,
        "speed_max_mps": 0.85,
        "speed_ref": "0.40-0.80 m/s (Studenski 2011 <0.80)",
        "fallback": "COMPLIANT_RELEASE",
        "power_base_w": 34,
    },
}


TERRAIN_PRESETS: Dict[str, Dict[str, Any]] = {
    "level_walk": {
        "label": "Level Walk (평지걷기)",
        "torque_scale": 1.00,
        "regen": False,
        "slope_deg": 0.0,
        "norm": {
            "hip": [[0.0,25],[0.10,22],[0.25,5],[0.42,-10],[0.55,-5],[0.68,15],[0.80,28],[0.95,27],[1.0,25]],
            "knee": [[0.0,5],[0.10,15],[0.25,5],[0.42,5],[0.55,35],[0.68,60],[0.80,50],[0.95,8],[1.0,5]],
            "ankle": [[0.0,0],[0.10,-8],[0.25,5],[0.42,10],[0.55,-15],[0.68,-5],[0.80,2],[0.95,0],[1.0,0]],
        },
    },
    "ramp_ascent": {
        "label": "Ramp Ascent +8° (경사 오르기)",
        "torque_scale": 1.28,
        "regen": False,
        "slope_deg": 8.0,
        "norm": {
            "hip": [[0.0,36],[0.10,32],[0.25,16],[0.42,-4],[0.55,4],[0.68,24],[0.80,40],[0.95,38],[1.0,36]],
            "knee": [[0.0,18],[0.10,26],[0.25,12],[0.42,8],[0.55,34],[0.68,62],[0.80,52],[0.95,22],[1.0,18]],
            "ankle": [[0.0,8],[0.10,2],[0.25,12],[0.42,16],[0.55,-12],[0.68,2],[0.80,10],[0.95,9],[1.0,8]],
        },
    },
    "ramp_descent": {
        "label": "Ramp Descent -8° (경사 내려가기)",
        "torque_scale": 1.22,
        "regen": True,
        "slope_deg": -8.0,
        "norm": {
            "hip": [[0.0,20],[0.10,16],[0.25,2],[0.42,-10],[0.55,-2],[0.68,12],[0.80,25],[0.95,22],[1.0,20]],
            "knee": [[0.0,12],[0.10,24],[0.25,22],[0.42,28],[0.55,48],[0.68,66],[0.80,50],[0.95,18],[1.0,12]],
            "ankle": [[0.0,-4],[0.10,-10],[0.25,6],[0.42,14],[0.55,-16],[0.68,-6],[0.80,0],[0.95,-2],[1.0,-4]],
        },
    },
    "stair_ascent": {
        "label": "Stair Ascent (계단 오르기)",
        "torque_scale": 1.65,
        "regen": False,
        "slope_deg": 28.0,
        "norm": {
            "hip": [[0.0,58],[0.10,48],[0.25,28],[0.42,12],[0.55,14],[0.68,42],[0.80,66],[0.95,62],[1.0,58]],
            "knee": [[0.0,56],[0.10,42],[0.25,22],[0.42,10],[0.55,26],[0.68,80],[0.80,94],[0.95,68],[1.0,56]],
            "ankle": [[0.0,10],[0.10,8],[0.25,12],[0.42,16],[0.55,-14],[0.68,0],[0.80,14],[0.95,12],[1.0,10]],
        },
    },
    "stair_descent": {
        "label": "Stair Descent (계단 내려가기)",
        "torque_scale": 1.45,
        "regen": True,
        "slope_deg": -28.0,
        "norm": {
            "hip": [[0.0,18],[0.10,14],[0.25,10],[0.42,14],[0.55,26],[0.68,38],[0.80,32],[0.95,22],[1.0,18]],
            "knee": [[0.0,12],[0.10,26],[0.25,44],[0.42,68],[0.55,88],[0.68,94],[0.80,62],[0.95,24],[1.0,12]],
            "ankle": [[0.0,-18],[0.10,-4],[0.25,8],[0.42,16],[0.55,14],[0.68,-10],[0.80,-16],[0.95,-18],[1.0,-18]],
        },
    },
}


def build_simulator_html(initial_disorder: str = "complete_sci", initial_terrain: str = "level_walk") -> str:
    """Return a 100% self-contained offline HTML5 Canvas simulator string."""
    if initial_disorder not in DISORDER_PRESETS:
        raise ValueError(f"Unknown disorder '{initial_disorder}'. Choose from: {list(DISORDER_PRESETS.keys())}")
    if initial_terrain not in TERRAIN_PRESETS:
        raise ValueError(f"Unknown terrain '{initial_terrain}'. Choose from: {list(TERRAIN_PRESETS.keys())}")
    presets_json = json.dumps(DISORDER_PRESETS)
    terrains_json = json.dumps(TERRAIN_PRESETS)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Gait Robotics Interactive Simulator — Offline Lab</title>
<style>
  :root {{
    --bg: #0b1120; --panel: #111827; --border: #1e293b;
    --text: #e2e8f0; --muted: #94a3b8; --cyan: #22d3ee;
    --green: #10b981; --amber: #f59e0b; --red: #ef4444; --indigo: #818cf8;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); min-height: 100vh; padding: 14px;
  }}
  header {{
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; padding: 10px 16px; background: var(--panel);
    border: 1px solid var(--border); border-radius: 10px; margin-bottom: 12px;
  }}
  header h1 {{ font-size: 16px; font-weight: 700; color: var(--cyan); }}
  header span {{ font-size: 12px; color: var(--muted); }}
  .badge {{
    padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: rgba(16,185,129,0.16); color: var(--green); border: 1px solid var(--green);
  }}
  .badge.fault {{ background: rgba(239,68,68,0.18); color: var(--red); border-color: var(--red); }}
  .badge.warn {{ background: rgba(245,158,11,0.18); color: var(--amber); border-color: var(--amber); }}
  .layout {{
    display: grid; grid-template-columns: 310px 1fr; gap: 12px;
  }}
  @media (max-width: 980px) {{ .layout {{ grid-template-columns: 1fr; }} }}
  .card {{
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 12px;
  }}
  .card h2 {{
    font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em;
    color: var(--muted); margin-bottom: 10px;
  }}
  .ctrl-group {{ margin-bottom: 10px; }}
  .ctrl-group label {{
    display: flex; justify-content: space-between; font-size: 12px;
    color: var(--text); margin-bottom: 4px;
  }}
  select, input[type="range"] {{ width: 100%; accent-color: var(--cyan); }}
  select {{
    background: #0f172a; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 6px 8px; font-size: 12px;
  }}
  .toggle-row {{ display: flex; gap: 10px; margin: 8px 0; font-size: 12px; }}
  .toggle-row label {{ display: flex; align-items: center; gap: 5px; cursor: pointer; }}
  .btn-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 8px; }}
  button {{
    border: 1px solid var(--border); background: #1e293b; color: var(--text);
    padding: 7px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;
  }}
  button:hover {{ border-color: var(--cyan); }}
  button.estop {{ background: #7f1d1d; border-color: var(--red); color: #fecaca; grid-column: span 2; }}
  button.estop.active {{ background: var(--red); color: #fff; }}
  button.push {{ background: #78350f; border-color: var(--amber); color: #fde68a; }}
  button.spasm {{ background: #312e81; border-color: var(--indigo); color: #e0e7ff; }}
  .views {{ display: grid; grid-template-columns: 1.55fr 1fr; gap: 12px; margin-bottom: 12px; }}
  @media (max-width: 1180px) {{ .views {{ grid-template-columns: 1fr; }} }}
  canvas {{
    width: 100%; display: block; background: #070d19;
    border-radius: 8px; border: 1px solid var(--border);
  }}
  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 12px; }}
  @media (max-width: 900px) {{ .kpis {{ grid-template-columns: repeat(2, 1fr); }} }}
  .kpi {{
    background: #0f172a; border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 10px;
  }}
  .kpi .k-label {{ font-size: 11px; color: var(--muted); }}
  .kpi .k-val {{ font-size: 16px; font-weight: 700; color: var(--cyan); margin-top: 2px; }}
  .chain-strip {{
    margin-bottom: 10px; padding: 7px 12px; border-radius: 8px;
    background: #0f172a; border: 1px solid var(--border);
    font-size: 12px; color: var(--cyan); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;
  }}
  .chain-strip span.sub {{ color: var(--muted); font-size: 11px; }}
  .sensor-table {{ width: 100%; border-collapse: collapse; font-size: 11px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  .sensor-table th, .sensor-table td {{ padding: 4px 7px; border-bottom: 1px solid #1e293b; text-align: right; white-space: nowrap; }}
  .sensor-table th {{ color: var(--muted); font-weight: 600; background: #0f172a; }}
  .sensor-table th:first-child, .sensor-table td:first-child {{ text-align: left; font-weight: 700; }}
  .sensor-table tr.pelvis-row td {{ color: #c4b5fd; background: rgba(129,140,248,0.08); }}
  .sensor-table td.left-lbl {{ color: var(--green); }}
  .sensor-table td.right-lbl {{ color: var(--amber); }}
  .table-wrap {{ overflow-x: auto; }}
  .hmi-deck {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 10px; }}
  @media (max-width: 1020px) {{ .hmi-deck {{ grid-template-columns: 1fr; }} }}
  .hmi-unit {{
    background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 10px 12px;
    display: flex; flex-direction: column; gap: 8px;
  }}
  .hmi-unit.primary {{ border-color: #0e7490; box-shadow: inset 0 0 0 1px rgba(34,211,238,0.16); }}
  .hmi-unit.remote {{ border-color: #4f46e5; }}
  .hmi-unit.crutch {{ border-color: #059669; }}
  .hmi-hdr {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 11px; font-weight: 700; }}
  .hmi-tag {{ font-size: 10px; color: var(--muted); font-family: ui-monospace, monospace; background: #1e293b; padding: 2px 6px; border-radius: 999px; }}
  .led-strip {{ display: flex; align-items: center; gap: 12px; font-size: 10px; font-family: ui-monospace, monospace; color: var(--muted); }}
  .led-item {{ display: flex; align-items: center; gap: 4px; }}
  .led {{ width: 9px; height: 9px; border-radius: 50%; background: #1e293b; border: 1px solid #475569; display: inline-block; }}
  .led.on-green {{ background: #10b981; box-shadow: 0 0 8px #10b981; }}
  .led.on-cyan {{ background: #22d3ee; box-shadow: 0 0 8px #22d3ee; }}
  .led.on-red {{ background: #ef4444; box-shadow: 0 0 8px #ef4444; }}
  .led.on-amber {{ background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }}
  .hmi-btns {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; }}
  .hmi-btns.two {{ grid-template-columns: repeat(2, 1fr); }}
  .hmi-btns button {{ font-size: 11px; padding: 6px 4px; }}
  .hmi-btns button.active-mode {{ background: #0e7490; border-color: var(--cyan); color: #fff; }}
  .hmi-btns button.estop-mini {{ background: #7f1d1d; border-color: var(--red); color: #fecaca; }}
  .hmi-btns button.estop-mini.active {{ background: var(--red); color: #fff; }}
  .hmi-btns button:disabled {{ opacity: 0.35; cursor: not-allowed; }}
  .hmi-lock-row {{ display: flex; align-items: center; justify-content: space-between; font-size: 11px; color: var(--muted); background: #0b1120; padding: 5px 8px; border-radius: 6px; border: 1px solid #1e293b; }}
  .hmi-lock-row label {{ display: flex; align-items: center; gap: 6px; cursor: pointer; margin: 0; color: var(--text); }}
  .hmi-log {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; background: #070d19; border: 1px solid #1e293b; border-radius: 8px; padding: 7px 10px; color: #cbd5e1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  footer {{ margin-top: 10px; font-size: 11px; color: var(--muted); text-align: center; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Gait Robotics Interactive Simulator (Offline Lab)</h1>
    <span>gait-robotics-skills v1.11.0 · 5-Terrain (Level/Ramp/Stair) · DOB + Impedance + Ames HOCBF + IEC 80601-2-78</span>
  </div>
  <div id="safetyBadge" class="badge">SAFETY: NORMAL</div>
</header>

<div class="layout">
  <aside class="card">
    <h2>Disorder &amp; Terrain Mode</h2>
    <div class="ctrl-group">
      <select id="disorderSelect"></select>
    </div>
    <div class="ctrl-group">
      <select id="terrainSelect"></select>
    </div>
    <div class="toggle-row">
      <label><input type="checkbox" id="assistToggle" checked /> Robot Assist ON</label>
      <label><input type="checkbox" id="ghostToggle" checked /> Normal Ghost</label>
    </div>

    <h2>Patient Anthropometry</h2>
    <div class="ctrl-group"><label>Height <span id="valHeight">1.72 m</span></label><input id="slHeight" type="range" min="1.45" max="1.95" step="0.01" value="1.72" /></div>
    <div class="ctrl-group"><label>Mass <span id="valMass">70 kg</span></label><input id="slMass" type="range" min="45" max="105" step="1" value="70" /></div>
    <div class="ctrl-group"><label>Pelvis Width <span id="valPelvis">0.34 m</span></label><input id="slPelvis" type="range" min="0.26" max="0.44" step="0.01" value="0.34" /></div>
    <div class="ctrl-group"><label>Thigh Length <span id="valThigh">0.43 m</span></label><input id="slThigh" type="range" min="0.34" max="0.52" step="0.01" value="0.43" /></div>
    <div class="ctrl-group"><label>Shank Length <span id="valShank">0.42 m</span></label><input id="slShank" type="range" min="0.34" max="0.50" step="0.01" value="0.42" /></div>
    <div class="ctrl-group"><label>Foot Length <span id="valFoot">0.26 m</span></label><input id="slFoot" type="range" min="0.21" max="0.31" step="0.01" value="0.26" /></div>

    <h2>Active Controller &amp; Unilateral Support</h2>
    <div class="ctrl-group"><label>Assist Gain <span id="valGain">95%</span></label><input id="slGain" type="range" min="0" max="100" step="1" value="95" /></div>
    <div class="ctrl-group"><label>Weight-Shift Bias <span id="valWeightBias">50/50</span></label><input id="slWeightBias" type="range" min="20" max="80" step="1" value="50" /></div>
    <div class="ctrl-group"><label>Stride Freq (1.0× RT) <span id="valCadence">0.30 Hz (36 spm)</span></label><input id="slCadence" type="range" min="0.20" max="1.05" step="0.02" value="0.30" /></div>
    <div class="ctrl-group"><label>Torque Limit (HOCBF) <span id="valTorqueLim">75 Nm</span></label><input id="slTorqueLim" type="range" min="15" max="100" step="1" value="75" /></div>

    <h2>Stress Tests &amp; Fault Injection</h2>
    <div class="btn-grid">
      <button id="btnPush" class="push">Push +120 N</button>
      <button id="btnSpasm" class="spasm">Spasm / FOG</button>
      <button id="btnBuckle" class="spasm" style="grid-column: span 2;">Knee Buckle / Weight Dump (R 75%)</button>
      <button id="btnPause">Pause</button>
      <button id="btnReset">Reset</button>
      <button id="btnEstop" class="estop">E-STOP / HARDWARE STO</button>
      <button id="btnExport" style="grid-column: span 2;">Download Patient Config JSON</button>
    </div>
  </aside>

  <main>
    <div class="kpis">
      <div class="kpi"><div class="k-label">Tracking RMSE</div><div class="k-val" id="kpiRmse">0.0°</div></div>
      <div class="kpi"><div class="k-label">L / R GRF Share</div><div class="k-val" id="kpiGrf">50 / 50%</div></div>
      <div class="kpi"><div class="k-label">Peak Joint Torque</div><div class="k-val" id="kpiTorque">0.0 Nm</div></div>
      <div class="kpi"><div class="k-label">Asym Support (L/R)</div><div class="k-val" id="kpiAsym">0 / 0 Nm</div></div>
      <div class="kpi"><div class="k-label">Enclosure Skin Temp</div><div class="k-val" id="kpiTemp">34.0°C</div></div>
    </div>

    <div class="chain-strip">
      <div id="kinematicChainStatus">INVERTED MANIPULATOR: Ground → Foot_L [BASE] → Pelvis [CoM] → Foot_R [Swing EE]</div>
      <span class="sub" id="speedCredStatus">1.0× REAL-TIME · 0.20 m/s · 36 spm · DS 54% · Ref: 0.10-0.45 m/s (Louie 2015: 0.26 m/s)</span>
    </div>

    <div class="views">
      <div class="card">
        <h2>Sagittal View (Side) — Inverted Manipulator (Stance Base / Swing EE) &amp; Healthy Ghost</h2>
        <canvas id="cvSagittal" width="700" height="360"></canvas>
      </div>
      <div class="card">
        <h2>Coronal Sway &amp; Top-Down ZMP Support Polygon</h2>
        <canvas id="cvBalance" width="440" height="360"></canvas>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px;">
      <h2>Interactive 3-Tier Hardware HMI Deck — 6-State Machine (OFF / STAND / WALK / PAUSE / SIT / E-STOP)</h2>
      <div class="hmi-deck">
        <div class="hmi-unit primary" id="hmiBackpackPanel">
          <div class="hmi-hdr"><span>Tier 1 · 백팩/허리 물리 패널</span><span class="hmi-tag">J_HMI_PANEL · 0.1ms</span></div>
          <div class="led-strip">
            <span class="led-item"><i class="led on-green" id="ledPwr"></i>PWR</span>
            <span class="led-item"><i class="led on-cyan" id="ledStat"></i>STAT</span>
            <span class="led-item"><i class="led" id="ledFlt"></i>FLT</span>
            <span class="hmi-tag" id="hmiModePill">MODE: WALK</span>
          </div>
          <div class="hmi-btns">
            <button id="btnBpPwr">PWR ON/OFF</button>
            <button id="btnBpStand">STAND</button>
            <button id="btnBpWalk" class="active-mode">WALK</button>
            <button id="btnBpSit">SIT</button>
            <button id="btnBpPause">PAUSE</button>
            <button id="btnBpEstop" class="estop-mini">E-STOP</button>
            <button id="btnBpAssistDn">ASSIST -5%</button>
            <button id="btnBpAssistUp" style="grid-column: span 2;">ASSIST +5%</button>
          </div>
        </div>
        <div class="hmi-unit remote" id="hmiRemotePanel">
          <div class="hmi-hdr"><span>Tier 2A · 핸드헬드 리모콘</span><span class="hmi-tag">BLE UI · 18ms</span></div>
          <div class="hmi-lock-row">
            <label><input type="checkbox" id="chkRemoteLock" /> 물리 LOCK 스위치</label>
            <span class="hmi-tag">BAT 94% · ZERO-LOOP</span>
          </div>
          <div class="hmi-btns two">
            <button id="btnRmStand">STAND</button>
            <button id="btnRmWalk">WALK</button>
            <button id="btnRmSit">SIT</button>
            <button id="btnRmPause">PAUSE</button>
            <button id="btnRmAssistDn">ASSIST -5%</button>
            <button id="btnRmAssistUp">ASSIST +5%</button>
          </div>
        </div>
        <div class="hmi-unit crutch" id="hmiCrutchPanel">
          <div class="hmi-hdr"><span>Tier 2B · 스마트 목발 포드</span><span class="hmi-tag">CrutchUI-2L · RS-485</span></div>
          <div class="hmi-lock-row">
            <label><input type="checkbox" id="chkCrutchSmart" checked /> CrutchUI-2L 장착</label>
            <span class="hmi-tag" id="crutchModeTag">5V · 1.2ms</span>
          </div>
          <div class="hmi-btns two">
            <button id="btnCrStand">STAND</button>
            <button id="btnCrWalk">WALK</button>
            <button id="btnCrSit">SIT</button>
            <button id="btnCrPause">PAUSE</button>
          </div>
          <div style="font-size:10px;color:var(--muted);">해제 시 일반 목발(무전원) 모드 — Tier 1/2A로 동일 제어</div>
        </div>
      </div>
      <div class="hmi-log" id="hmiBusLog">[HMI BUS READY] SRC: BACKPACK F_PANEL (0.1ms) · MODE: WALK · Zero-BLE closed-loop policy active</div>
    </div>

    <div class="card" style="margin-bottom: 12px;">
      <h2>Per-Joint Sensor Telemetry (Left &amp; Right — AS5047P · ICM-42688-P · BMM350 · ADS1256 GRF)</h2>
      <div class="table-wrap">
        <table class="sensor-table" id="jointSensorTable">
          <thead>
            <tr>
              <th>Joint / Node</th>
              <th>AS5047P θ (°)</th>
              <th>14-bit Tick</th>
              <th>ω (°/s)</th>
              <th>ICM-42688 Pitch (°)</th>
              <th>Gyro (°/s)</th>
              <th>τ (Nm)</th>
              <th>FOC I_q (A)</th>
              <th>GRF / h_toe</th>
            </tr>
          </thead>
          <tbody id="jointSensorBody"></tbody>
        </table>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px;">
      <h2>All 6-Joint Trajectory Graphs (Left = Emerald · Right = Amber · Dashed Cyan = Ref · Violet = IMU Pitch)</h2>
      <canvas id="cvJointTraj" width="1140" height="360"></canvas>
    </div>

    <div class="card">
      <h2>Live Oscilloscope — Left vs Right Peak Motor Torque (Nm) &amp; HOCBF Clamp · Foot GRF (N)</h2>
      <canvas id="cvScope" width="1140" height="220"></canvas>
    </div>
  </main>
</div>

<footer>Education, research, simulation &amp; prototyping only — not a certified medical device. Verify with MuJoCo 3D, HIL bench, and IEC 60601-1 / 80601-2-78 / ISO 13482 testing before human use.</footer>

<script>
const PRESETS = {presets_json};
const TERRAIN_NORM = {terrains_json};
const INITIAL_DISORDER = "{initial_disorder}";
const INITIAL_TERRAIN = "{initial_terrain}";

function interpNorm(joint, p, terrainKey) {{
  const ph = ((p % 1) + 1) % 1;
  const pts = TERRAIN_NORM[terrainKey].norm[joint];
  for (let i = 0; i < pts.length - 1; i++) {{
    const [p0, v0] = pts[i], [p1, v1] = pts[i + 1];
    if (ph >= p0 && ph <= p1) {{
      const u = (ph - p0) / Math.max(p1 - p0, 1e-6);
      const w = 0.5 * (1 - Math.cos(Math.PI * u));
      return v0 + w * (v1 - v0);
    }}
  }}
  return pts[0][1];
}}

const el = id => document.getElementById(id);
const sel = el("disorderSelect");
Object.entries(PRESETS).forEach(([k, v]) => {{
  const opt = document.createElement("option");
  opt.value = k; opt.textContent = v.label;
  sel.appendChild(opt);
}});
sel.value = INITIAL_DISORDER;

const tSel = el("terrainSelect");
Object.entries(TERRAIN_NORM).forEach(([k, v]) => {{
  const opt = document.createElement("option");
  opt.value = k; opt.textContent = v.label;
  tSel.appendChild(opt);
}});
tSel.value = INITIAL_TERRAIN;

let state = {{
  t: 0, phase: 0, paused: false, estop: false, frame: 0,
  robotMode: "WALK", prevActiveMode: "WALK", modeBlend: 0,
  lastCmdSource: "BACKPACK F_PANEL (0.1ms)", hmiLogText: "[HMI READY] SRC: BACKPACK F_PANEL · MODE: WALK",
  curH: 0, curK: 4, curA: 0, curHR: 0, curKR: 4, curAR: 0,
  pushTimer: 0, pushForce: 0, spasmTimer: 0, buckleTimer: 0,
  comX: 0, comY: 0, zmpX: 0, zmpY: 0,
  errSq: 0, errN: 0, peakTau: 0, tempC: 31.0,
  hist: [],
  lockedAngles: null,
  prevAngles: null,
}};

function getParams() {{
  return {{
    disorder: sel.value,
    terrain: tSel.value,
    terrainSpec: TERRAIN_NORM[tSel.value],
    preset: PRESETS[sel.value],
    assist: el("assistToggle").checked,
    ghost: el("ghostToggle").checked,
    height: +el("slHeight").value,
    mass: +el("slMass").value,
    pelvis: +el("slPelvis").value,
    thigh: +el("slThigh").value,
    shank: +el("slShank").value,
    foot: +el("slFoot").value,
    gain: +el("slGain").value / 100,
    weightBiasR: +el("slWeightBias").value / 100,
    cadence: +el("slCadence").value,
    torqueLim: +el("slTorqueLim").value,
  }};
}}

function applyPreset(key) {{
  const p = PRESETS[key];
  el("slGain").value = p.assist_gain_pct;
  el("slCadence").value = p.cadence_hz;
  el("slTorqueLim").value = p.torque_limit_nm;
  state.estop = false;
  state.robotMode = "WALK";
  state.lockedAngles = null;
  if (el("chkCrutchSmart")) el("chkCrutchSmart").checked = (PRESETS[key].mode === "complete_sci");
  updateLabels();
  syncHmiDeck();
}}

function logHmi(msg) {{
  state.hmiLogText = `[t=${{state.t.toFixed(1)}}s] ${{msg}}`;
  const lg = el("hmiBusLog");
  if (lg) lg.textContent = state.hmiLogText;
}}

function syncHmiDeck() {{
  const m = state.estop ? "ESTOP" : state.robotMode;
  const pill = el("hmiModePill");
  if (pill) pill.textContent = `MODE: ${{m}}`;
  const pwrOn = m !== "OFF";
  const lp = el("ledPwr"), ls = el("ledStat"), lf = el("ledFlt");
  if (lp) lp.className = "led" + (pwrOn ? " on-green" : "");
  if (ls) ls.className = "led" + (m === "WALK" ? " on-cyan" : (m === "STAND" || m === "SIT" || m === "PAUSE" ? " on-amber" : ""));
  if (lf) lf.className = "led" + (m === "ESTOP" ? " on-red" : "");

  const modeMap = {{
    STAND: ["btnBpStand", "btnRmStand", "btnCrStand"],
    WALK: ["btnBpWalk", "btnRmWalk", "btnCrWalk"],
    SIT: ["btnBpSit", "btnRmSit", "btnCrSit"],
    PAUSE: ["btnBpPause", "btnRmPause", "btnCrPause"],
  }};
  Object.values(modeMap).flat().forEach(id => {{ if (el(id)) el(id).classList.remove("active-mode"); }});
  if (modeMap[m]) modeMap[m].forEach(id => {{ if (el(id)) el(id).classList.add("active-mode"); }});
  const bpE = el("btnBpEstop");
  if (bpE) {{
    bpE.classList.toggle("active", state.estop);
    bpE.textContent = state.estop ? "RESET STO" : "E-STOP";
  }}
  const crOn = el("chkCrutchSmart") ? el("chkCrutchSmart").checked : false;
  ["btnCrStand", "btnCrWalk", "btnCrSit", "btnCrPause"].forEach(id => {{ if (el(id)) el(id).disabled = !crOn; }});
  const ct = el("crutchModeTag");
  if (ct) ct.textContent = crOn ? "5V · 1.2ms" : "PLAIN CRUTCH";
}}

function sendHmiCmd(source, busLabel, cmd) {{
  if (source === "REMOTE" && el("chkRemoteLock") && el("chkRemoteLock").checked) {{
    logHmi(`BLOCKED: Remote LOCKED (${{cmd}}) — slide LOCK off first`);
    return;
  }}
  if (source === "CRUTCH" && el("chkCrutchSmart") && !el("chkCrutchSmart").checked) {{
    logHmi(`IGNORED: CrutchUI-2L unmounted (Plain Crutch mode)`);
    return;
  }}
  if (cmd === "ESTOP") {{
    state.estop = !state.estop;
    state.robotMode = state.estop ? "ESTOP" : "PAUSE";
    state.paused = false;
    if (!state.estop) state.lockedAngles = null;
    state.lastCmdSource = `HW_STO (<2ms)`;
    logHmi(`HW_STO (<2ms) · ${{state.estop ? "ENGAGED E-STOP" : "RESET -> PAUSE"}}`);
    updateLabels(); syncHmiDeck(); return;
  }}
  if (state.estop && cmd !== "PWR_TOGGLE") {{
    logHmi(`BLOCKED: ${{busLabel}} ${{cmd}} while E-STOP active — reset STO first`);
    return;
  }}
  if (cmd === "PWR_TOGGLE") {{
    state.estop = false;
    state.robotMode = (state.robotMode === "OFF") ? "STAND" : "OFF";
    state.paused = false;
    state.lastCmdSource = busLabel;
    logHmi(`${{busLabel}} · PWR -> MODE: ${{state.robotMode}}`);
    updateLabels(); syncHmiDeck(); return;
  }}
  if (cmd === "ASSIST_UP" || cmd === "ASSIST_DN") {{
    const delta = cmd === "ASSIST_UP" ? 5 : -5;
    const nv = Math.max(0, Math.min(100, (+el("slGain").value) + delta));
    el("slGain").value = nv;
    state.lastCmdSource = busLabel;
    logHmi(`${{busLabel}} · ASSIST -> ${{nv}}%`);
    updateLabels(); syncHmiDeck(); return;
  }}
  if (state.robotMode === "OFF") {{
    logHmi(`BLOCKED: Power is OFF — press PWR ON first`);
    return;
  }}
  state.robotMode = cmd;
  state.paused = (cmd === "PAUSE");
  if (el("btnPause")) el("btnPause").textContent = state.paused ? "Resume" : "Pause";
  state.lastCmdSource = busLabel;
  logHmi(`${{busLabel}} · CMD ${{cmd}} -> MODE: ${{cmd}}`);
  syncHmiDeck();
}}

function updateLabels() {{
  el("valHeight").textContent = (+el("slHeight").value).toFixed(2) + " m";
  el("valMass").textContent = (+el("slMass").value) + " kg";
  el("valPelvis").textContent = (+el("slPelvis").value).toFixed(2) + " m";
  el("valThigh").textContent = (+el("slThigh").value).toFixed(2) + " m";
  el("valShank").textContent = (+el("slShank").value).toFixed(2) + " m";
  el("valFoot").textContent = (+el("slFoot").value).toFixed(2) + " m";
  el("valGain").textContent = (+el("slGain").value) + "%";
  const wbR = +el("slWeightBias").value;
  el("valWeightBias").textContent = `L${{100 - wbR}}% / R${{wbR}}%`;
  const cadHz = +el("slCadence").value;
  el("valCadence").textContent = `${{cadHz.toFixed(2)}} Hz (${{Math.round(cadHz * 120)}} spm)`;
  el("valTorqueLim").textContent = (+el("slTorqueLim").value) + " Nm";
  const b = el("btnEstop");
  b.classList.toggle("active", state.estop);
  b.textContent = state.estop ? "RELEASE E-STOP (RESET STO)" : "E-STOP / HARDWARE STO";
}}

sel.addEventListener("change", () => applyPreset(sel.value));
["slHeight","slMass","slPelvis","slThigh","slShank","slFoot","slGain","slWeightBias","slCadence","slTorqueLim"].forEach(id =>
  el(id).addEventListener("input", updateLabels)
);
el("btnPush").addEventListener("click", () => {{ state.pushTimer = 0.45; state.pushForce = 120; }});
el("btnSpasm").addEventListener("click", () => {{ state.spasmTimer = 0.70; }});
el("btnBuckle").addEventListener("click", () => {{ state.buckleTimer = 0.90; el("slWeightBias").value = 75; updateLabels(); }});
el("btnPause").addEventListener("click", () => {{
  state.paused = !state.paused;
  state.robotMode = state.paused ? "PAUSE" : "WALK";
  el("btnPause").textContent = state.paused ? "Resume" : "Pause";
  syncHmiDeck();
}});
el("btnReset").addEventListener("click", () => {{
  state = {{ t:0, phase:0, paused:false, estop:false, frame:0,
    robotMode:"WALK", prevActiveMode:"WALK", modeBlend:0,
    lastCmdSource:"BACKPACK F_PANEL (0.1ms)", hmiLogText:"[HMI READY] SRC: BACKPACK F_PANEL · MODE: WALK",
    curH:0, curK:4, curA:0, curHR:0, curKR:4, curAR:0,
    pushTimer:0, pushForce:0, spasmTimer:0, buckleTimer:0,
    comX:0, comY:0, zmpX:0, zmpY:0, errSq:0, errN:0, peakTau:0, tempC:31.0, hist:[], lockedAngles:null, prevAngles:null }};
  el("slWeightBias").value = 50;
  el("btnPause").textContent = "Pause";
  updateLabels();
  syncHmiDeck();
}});
el("btnEstop").addEventListener("click", () => sendHmiCmd("BACKPACK", "HW_STO (<2ms)", "ESTOP"));
// Tier 1 Backpack F_PANEL bindings
el("btnBpPwr").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "PWR_TOGGLE"));
el("btnBpStand").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "STAND"));
el("btnBpWalk").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "WALK"));
el("btnBpSit").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "SIT"));
el("btnBpPause").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "PAUSE"));
el("btnBpEstop").addEventListener("click", () => sendHmiCmd("BACKPACK", "HW_STO (<2ms)", "ESTOP"));
el("btnBpAssistUp").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "ASSIST_UP"));
el("btnBpAssistDn").addEventListener("click", () => sendHmiCmd("BACKPACK", "BACKPACK F_PANEL (0.1ms)", "ASSIST_DN"));
// Tier 2A Handheld Remote Fob bindings
el("btnRmStand").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "STAND"));
el("btnRmWalk").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "WALK"));
el("btnRmSit").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "SIT"));
el("btnRmPause").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "PAUSE"));
el("btnRmAssistUp").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "ASSIST_UP"));
el("btnRmAssistDn").addEventListener("click", () => sendHmiCmd("REMOTE", "REMOTE BLE-UI (18ms)", "ASSIST_DN"));
el("chkRemoteLock").addEventListener("change", () => {{
  logHmi(el("chkRemoteLock").checked ? "REMOTE LOCK ENGAGED (Pocket-Safe)" : "REMOTE UNLOCKED");
}});
// Tier 2B Smart Crutch Pod (CrutchUI-2L) bindings
el("chkCrutchSmart").addEventListener("change", () => {{
  syncHmiDeck();
  logHmi(el("chkCrutchSmart").checked ? "CrutchUI-2L MOUNTED (5V RS-485, 1.2ms)" : "PLAIN CRUTCH MODE (Unpowered — Tier 1/2A Active)");
}});
el("btnCrStand").addEventListener("click", () => sendHmiCmd("CRUTCH", "CRUTCHUI-2L RS-485 (1.2ms)", "STAND"));
el("btnCrWalk").addEventListener("click", () => sendHmiCmd("CRUTCH", "CRUTCHUI-2L RS-485 (1.2ms)", "WALK"));
el("btnCrSit").addEventListener("click", () => sendHmiCmd("CRUTCH", "CRUTCHUI-2L RS-485 (1.2ms)", "SIT"));
el("btnCrPause").addEventListener("click", () => sendHmiCmd("CRUTCH", "CRUTCHUI-2L RS-485 (1.2ms)", "PAUSE"));
el("btnExport").addEventListener("click", () => {{
  const p = getParams();
  const payload = {{
    exported_by: "gait-robotics-skills v1.11.0 interactive simulator",
    disorder: p.disorder,
    terrain: p.terrain,
    assist_enabled: p.assist,
    anthropometry: {{ height_m: p.height, mass_kg: p.mass, pelvis_width_m: p.pelvis, thigh_len_m: p.thigh, shank_len_m: p.shank, foot_len_m: p.foot }},
    control: {{ assist_gain: p.gain, cadence_hz: p.cadence, torque_limit_nm: p.torqueLim, fallback: p.preset.fallback }},
  }};
  const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: "application/json" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `gait_config_${{p.disorder}}.json`;
  a.click();
}});

function solveLegIK2D(hx, hy, ax, ay, lT, lS) {{
  const dx = ax - hx, dy = ay - hy;
  const dMax = 0.992 * (lT + lS), dMin = Math.abs(lT - lS) + 0.5;
  const d = Math.max(dMin, Math.min(dMax, Math.hypot(dx, dy)));
  const cosK = Math.max(-1, Math.min(1, (lT * lT + lS * lS - d * d) / (2 * lT * lS)));
  const qk = Math.PI - Math.acos(cosK);
  const alpha = Math.atan2(dx, dy);
  const cosB = Math.max(-1, Math.min(1, (lT * lT + d * d - lS * lS) / (2 * lT * d)));
  const qh = alpha + Math.acos(cosB);
  return [qh * 180 / Math.PI, qk * 180 / Math.PI];
}}

function drawArmFollowThrough(ctx, sx, sy, upperPx, forePx, handPx, phiArm, color, width) {{
  // Anatomical ROM + hierarchical phase lags: shoulder 0°, elbow +22°, wrist +42°
  const w = phiArm * Math.PI * 2;
  const shDeg = Math.max(-55, Math.min(170, 20 * Math.cos(w)));
  const elDeg = Math.max(0, Math.min(145, 26 + 13 * Math.cos(w - 22 * Math.PI / 180)));
  const wrDeg = Math.max(-70, Math.min(75, 11 * Math.cos(w - 42 * Math.PI / 180)));
  const shR = shDeg * Math.PI / 180;
  const elR = (shDeg + elDeg) * Math.PI / 180;
  const wrR = (shDeg + elDeg + wrDeg) * Math.PI / 180;
  const ex = sx + upperPx * Math.sin(shR), ey = sy + upperPx * Math.cos(shR);
  const wx = ex + forePx * Math.sin(elR), wy = ey + forePx * Math.cos(elR);
  const hx = wx + handPx * Math.sin(wrR), hy = wy + handPx * Math.cos(wrR);
  ctx.save();
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(ex, ey); ctx.lineTo(wx, wy); ctx.lineTo(hx, hy); ctx.stroke();
  ctx.fillStyle = "#38bdf8";
  [[ex, ey, 3.2], [wx, wy, 2.8]].forEach(([x, y, r]) => {{ ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }});
  ctx.restore();
}}

function drawStickLeg(ctx, hx, hy, thighPx, shankPx, footPx, qhDeg, qkDeg, qaDeg, color, width, glowTauRatio, dashed) {{
  const qh = qhDeg * Math.PI / 180;
  const qk = qkDeg * Math.PI / 180;
  const qa = qaDeg * Math.PI / 180;
  const kx = hx + thighPx * Math.sin(qh);
  const ky = hy + thighPx * Math.cos(qh);
  const ax = kx + shankPx * Math.sin(qh - qk);
  const ay = ky + shankPx * Math.cos(qh - qk);
  const fang = qh - qk + qa;
  const tx = ax + footPx * Math.cos(fang);
  const ty = ay - footPx * Math.sin(fang);
  const heelX = ax - footPx * 0.3 * Math.cos(fang);
  const heelY = ay + footPx * 0.3 * Math.sin(fang);

  ctx.save();
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
  if (dashed) ctx.setLineDash([6, 5]);
  ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(kx, ky); ctx.lineTo(ax, ay); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(heelX, heelY); ctx.lineTo(tx, ty); ctx.stroke();
  if (!dashed) {{
    [[hx, hy, glowTauRatio], [kx, ky, glowTauRatio * 0.85], [ax, ay, glowTauRatio * 0.7]].forEach(([x, y, r]) => {{
      const clamped = Math.min(1, Math.max(0, r));
      ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fillStyle = clamped > 0.85 ? "#ef4444" : clamped > 0.5 ? "#f59e0b" : "#22d3ee";
      ctx.fill();
      ctx.strokeStyle = "#0b1120"; ctx.lineWidth = 2; ctx.stroke();
    }});
  }}
  ctx.restore();
}}

function warpDoubleSupport(phi, dsPct) {{
  // Pause legs visibly during bilateral double-support weight transfer (2x per stride)
  const p = ((phi % 1.0) + 1.0) % 1.0;
  const dsHalf = Math.min(0.32, Math.max(0.08, (dsPct / 100) * 0.5));
  const ss = 0.5 - dsHalf;
  if (p < dsHalf) return 0.05 * (p / dsHalf);
  if (p < 0.5) return 0.05 + 0.45 * ((p - dsHalf) / ss);
  if (p < 0.5 + dsHalf) return 0.50 + 0.05 * ((p - 0.5) / dsHalf);
  return 0.55 + 0.45 * ((p - 0.5 - dsHalf) / ss);
}}

function stepAndRender() {{
  const dt = 1 / 60;
  const p = getParams();

  if (!state.paused) {{
    if (state.pushTimer > 0) state.pushTimer = Math.max(0, state.pushTimer - dt);
    if (state.spasmTimer > 0) state.spasmTimer = Math.max(0, state.spasmTimer - dt);
    if (state.buckleTimer > 0) state.buckleTimer = Math.max(0, state.buckleTimer - dt);
    if (!state.estop && state.robotMode === "WALK") {{
      const fogFreeze = (p.disorder === "parkinsons_fog" && state.spasmTimer > 0 && !p.assist) ? 0.08 : 1.0;
      state.t += dt;
      state.phase = (state.phase + dt * p.cadence * fogFreeze) % 1.0;
    }}
  }}

  const dsPct = p.preset.ds_pct || 40;
  const legScale = (p.thigh + p.shank) / 0.85;
  const stepLenM = (p.preset.step_len_m || 0.34) * legScale;
  const liveCadSpm = p.cadence * 120.0;
  const liveSpeedMps = p.cadence * 2.0 * stepLenM;
  const speedInBand = liveSpeedMps >= p.preset.speed_min_mps && liveSpeedMps <= p.preset.speed_max_mps;

  const wL = warpDoubleSupport(state.phase, dsPct);
  const wR = warpDoubleSupport(state.phase + 0.5, dsPct);
  const refH = interpNorm("hip", wL, p.terrain);
  const refK = interpNorm("knee", wL, p.terrain);
  const refA = interpNorm("ankle", wL, p.terrain);
  const refH_R = interpNorm("hip", wR, p.terrain);
  const refK_R = interpNorm("knee", wR, p.terrain);
  const refA_R = interpNorm("ankle", wR, p.terrain);

  const spasmDeg = (state.spasmTimer > 0) ? 14 * Math.sin(state.t * 28) : 0;
  const pushDeg = (state.pushTimer > 0) ? 12 * (state.pushForce / 120) : 0;

  let actH, actK, actA, actH_R, actK_R, actA_R, tauCmd = 0;
  if (state.estop) {{
    if (!state.lockedAngles) {{
      state.lockedAngles = state.hist.length ? state.hist[state.hist.length - 1] : {{ actH: refH, actK: refK, actA: refA }};
    }}
    if (p.preset.mode === "complete_sci") {{
      actH = state.lockedAngles.actH; actK = state.lockedAngles.actK; actA = state.lockedAngles.actA;
      actH_R = refH_R; actK_R = refK_R; actA_R = refA_R;
    }} else {{
      // Compliant release gently relaxes toward neutral
      actH = state.lockedAngles.actH * 0.9 + 5 * 0.1;
      actK = state.lockedAngles.actK * 0.9 + 12 * 0.1;
      actA = state.lockedAngles.actA * 0.9;
      actH_R = refH_R * 0.85; actK_R = refK_R * 0.85; actA_R = refA_R * 0.85;
    }}
    tauCmd = 0;
  }} else if (state.robotMode === "OFF") {{
    actH = 12; actK = 22; actA = -4; actH_R = 12; actK_R = 22; actA_R = -4;
    tauCmd = 0;
  }} else if (state.robotMode === "STAND") {{
    actH = 0; actK = 4; actA = 0; actH_R = 0; actK_R = 4; actA_R = 0;
    tauCmd = Math.min(p.torqueLim, 14 * (p.mass / 70.0) * (p.assist ? p.gain : 0.0));
  }} else if (state.robotMode === "SIT") {{
    actH = 82; actK = 88; actA = 5; actH_R = 82; actK_R = 88; actA_R = 5;
    tauCmd = Math.min(p.torqueLim, 32 * (p.mass / 70.0) * (p.assist ? p.gain : 0.0));
  }} else {{
    const effGain = p.assist ? p.gain : 0.0;
    const resid = 1.0 - Math.min(0.96, effGain * 0.95);
    const scaleDef = (p.preset.voluntary_gain === 0 ? 1.0 : 1.0);
    actH = refH + (p.preset.deficit_hip_deg * scaleDef + spasmDeg * 0.4 + pushDeg * 0.6) * resid;
    actK = refK + (p.preset.deficit_knee_deg * scaleDef + spasmDeg * 0.8) * resid;
    actA = refA + (p.preset.deficit_ankle_deg * scaleDef - spasmDeg * 0.3) * resid;
    actH_R = refH_R + p.preset.deficit_hip_deg * resid * 0.6;
    actK_R = refK_R + p.preset.deficit_knee_deg * resid * 0.6;
    actA_R = refA_R + p.preset.deficit_ankle_deg * resid * 0.6;

    // Torque scales with mass, height lever arm, and assist gain + perturbation
    const massScale = p.mass / 70.0;
    const leverScale = (p.thigh + p.shank) / 0.85;
    const rawTau = p.assist ? (Math.abs(refH - actH) * 2.2 + 18 * p.gain * massScale * leverScale * p.terrainSpec.torque_scale + (state.pushTimer > 0 ? 22 : 0) + Math.abs(spasmDeg) * 0.9) * (0.4 + 0.6 * Math.abs(Math.sin(state.phase * Math.PI * 2))) : 0;
    tauCmd = Math.min(p.torqueLim, rawTau);
  }}

  // Smooth posture blend for STAND / SIT / OFF transitions
  if (state.robotMode !== "WALK" || state.estop) {{
    const alpha = state.estop ? 0.25 : 0.14;
    state.curH += (actH - state.curH) * alpha; state.curK += (actK - state.curK) * alpha; state.curA += (actA - state.curA) * alpha;
    state.curHR += (actH_R - state.curHR) * alpha; state.curKR += (actK_R - state.curKR) * alpha; state.curAR += (actA_R - state.curAR) * alpha;
    actH = state.curH; actK = state.curK; actA = state.curA;
    actH_R = state.curHR; actK_R = state.curKR; actA_R = state.curAR;
  }} else {{
    state.curH = actH; state.curK = actK; state.curA = actA;
    state.curHR = actH_R; state.curKR = actK_R; state.curAR = actA_R;
  }}

  const errH = Math.abs(refH - actH);
  const errK = Math.abs(refK - actK);
  const errA = Math.abs(refA - actA);
  const instErr = Math.sqrt((errH*errH + errK*errK + errA*errA) / 3);
  if (!state.paused && !state.estop) {{
    state.errSq += instErr * instErr; state.errN += 1;
    state.peakTau = Math.max(state.peakTau, tauCmd);
  }}
  const rmse = state.errN ? Math.sqrt(state.errSq / state.errN) : 0;

  // Balance CoM & ZMP approximation inside bilateral foot support polygon
  const wbR = p.weightBiasR;
  const wbL = 1.0 - wbR;
  const biasOffsetY = (wbL - wbR) * p.pelvis * 0.65;
  const swayAmp = p.preset.mode === "complete_sci" ? p.pelvis * 0.28 : p.pelvis * 0.16;
  state.comY = swayAmp * Math.sin(state.phase * Math.PI * 2) - biasOffsetY * 0.7;
  state.zmpY = state.comY * (p.assist ? 0.85 : 1.15);
  state.comX = 0.03 * Math.sin(state.phase * Math.PI * 4) + (state.pushTimer > 0 ? 0.055 : 0);
  state.zmpX = state.comX + (state.pushTimer > 0 ? 0.065 : 0);

  // Asymmetric unilateral anti-buckle / anti-Trendelenburg support torque
  const asymL = state.estop ? 0 : Math.min(p.torqueLim, (0.115 * p.mass) * (0.35 + 2.2 * wbL * (wbL > 0.62 ? 0.92 : 0.35)));
  const asymR = state.estop ? 0 : Math.min(p.torqueLim, (0.115 * p.mass) * (0.35 + 2.2 * wbR * (wbR > 0.62 ? 0.92 : 0.35)) + (state.buckleTimer > 0 ? 34 : 0));

  const basePower = p.preset.power_base_w * p.terrainSpec.torque_scale;
  const instPower = state.estop ? 8 : Math.round(basePower * (p.mass / 70) * (p.assist ? (0.4 + 0.6 * p.gain) : 0.12) + tauCmd * 1.1);
  state.tempC = state.tempC * 0.992 + (30.5 + instPower * 0.032) * 0.008;

  if (!state.paused) {{
    state.frame += 1;
  }}

  // Compute per-joint angular velocities, link IMU pitches, torques, FOC currents, GRF & toe clearance
  const kt = 1.65; // Nm/A (12-DOF QDD motor constant)
  const prevA = state.prevAngles || {{ actH, actK, actA, actH_R, actK_R, actA_R }};
  const dHL = (actH - prevA.actH) / dt, dKL = (actK - prevA.actK) / dt, dAL = (actA - prevA.actA) / dt;
  const dHR = (actH_R - prevA.actH_R) / dt, dKR = (actK_R - prevA.actK_R) / dt, dAR = (actA_R - prevA.actA_R) / dt;
  if (!state.paused) state.prevAngles = {{ actH, actK, actA, actH_R, actK_R, actA_R }};

  const imuPitchHL = actH, imuPitchKL = actH - actK, imuPitchAL = actH - actK + actA;
  const imuPitchHR = actH_R, imuPitchKR = actH_R - actK_R, imuPitchAR = actH_R - actK_R + actA_R;
  const pelvisPitch = 4.0 * Math.sin(state.phase * Math.PI * 2) + (state.pushTimer > 0 ? 6.5 : 0);
  const pelvisRoll = (state.comY / Math.max(p.pelvis, 0.1)) * 18.0;
  const pelvisYaw = 5.0 * Math.cos(state.phase * Math.PI * 2);

  // Smooth L/R GRF split reflecting stance/swing alternation + user weight-shift bias
  const bwN = p.mass * 9.81;
  const stWave = 0.5 + 0.45 * Math.cos(state.phase * Math.PI * 2);
  const grfL = Math.max(0, bwN * Math.min(1, stWave * 1.45 * (2 * wbL) * 0.5 + (wbL - 0.5) * 0.5));
  const grfR = Math.max(0, bwN * Math.min(1, (1 - stWave) * 1.45 * (2 * wbR) * 0.5 + (wbR - 0.5) * 0.5));

  // Geometric toe clearance [mm] (ISB flexion positive, neutral standing = 0 mm)
  const zPelv = p.thigh + p.shank + 0.07;
  const toeMm = (qhD, qkD, qaD) => {{
    const qh = qhD * Math.PI / 180, qk = qkD * Math.PI / 180, qa = qaD * Math.PI / 180;
    const sh = qh - qk, ft = sh + qa;
    const zAnk = zPelv - p.thigh * Math.cos(qh) - p.shank * Math.cos(sh);
    return (zAnk - 0.07 * Math.cos(ft) + 0.20 * Math.sin(ft)) * 1000.0;
  }};
  const toeL = toeMm(actH, actK, actA), toeR = toeMm(actH_R, actK_R, actA_R);

  // Per-joint motor torque estimates [Nm]
  const tauHL = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 0.85 + Math.abs(refH - actH) * 0.9);
  const tauKL = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 1.00 + asymL * 0.12);
  const tauAL = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 0.42 + Math.abs(refA - actA) * 0.6);
  const tauHR = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 0.78 + Math.abs(refH_R - actH_R) * 0.8);
  const tauKR = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 0.95 + asymR * 0.15);
  const tauAR = state.estop ? 0 : Math.min(p.torqueLim, tauCmd * 0.40 + Math.abs(refA_R - actA_R) * 0.6);
  const tauPkL = Math.max(tauHL, tauKL, tauAL), tauPkR = Math.max(tauHR, tauKR, tauAR);

  // Inverted-manipulator kinematic chain classification
  const lStance = grfL > 0.18 * bwN, rStance = grfR > 0.18 * bwN;
  const chainEl = el("kinematicChainStatus");
  if (lStance && rStance) {{
    chainEl.textContent = "INVERTED MANIPULATOR · DOUBLE SUPPORT (CLOSED LOOP): Foot_L ── Pelvis [CoM] ── Foot_R";
  }} else if (lStance) {{
    chainEl.textContent = `INVERTED MANIPULATOR · SINGLE SUPPORT (L-BASE): Ground → Foot_L [BASE] → Pelvis [CoM] → Foot_R [EE, h=${{toeR.toFixed(0)}}mm]`;
  }} else {{
    chainEl.textContent = `INVERTED MANIPULATOR · SINGLE SUPPORT (R-BASE): Ground → Foot_R [BASE] → Pelvis [CoM] → Foot_L [EE, h=${{toeL.toFixed(0)}}mm]`;
  }}

  if (!state.paused) {{
    state.hist.push({{
      refH, actH, refK, actK, refA, actA,
      refHR: refH_R, actHR: actH_R, refKR: refK_R, actKR: actK_R, refAR: refA_R, actAR: actA_R,
      imuPitchHL, imuPitchKL, imuPitchAL, imuPitchHR, imuPitchKR, imuPitchAR,
      tauCmd, tauPkL, tauPkR, grfL, grfR, lim: p.torqueLim, bwN,
    }});
    if (state.hist.length > 220) state.hist.shift();
  }}

  // Update per-joint L/R sensor telemetry table every 3 frames for crisp readability
  if (state.frame % 3 === 0 || state.frame <= 1) {{
    const tick14 = deg => Math.round((((deg % 360) + 360) % 360) / 360 * 16384) & 16383;
    const rows = [
      ["L-Hip (J1)", "left-lbl", actH, dHL, imuPitchHL, dHL, tauHL, `${{grfL.toFixed(0)}} N`],
      ["L-Knee (J2)", "left-lbl", actK, dKL, imuPitchKL, dHL - dKL, tauKL, `—`],
      ["L-Ankle (J3)", "left-lbl", actA, dAL, imuPitchAL, dHL - dKL + dAL, tauAL, `h=${{toeL.toFixed(0)}} mm`],
      ["R-Hip (J4)", "right-lbl", actH_R, dHR, imuPitchHR, dHR, tauHR, `${{grfR.toFixed(0)}} N`],
      ["R-Knee (J5)", "right-lbl", actK_R, dKR, imuPitchKR, dHR - dKR, tauKR, `—`],
      ["R-Ankle (J6)", "right-lbl", actA_R, dAR, imuPitchAR, dHR - dKR + dAR, tauAR, `h=${{toeR.toFixed(0)}} mm`],
    ];
    let tbodyHtml = rows.map(([nm, cls, th, om, ip, gy, tq, ex]) =>
      `<tr><td class="${{cls}}">${{nm}}</td><td>${{th.toFixed(1)}}</td><td>${{tick14(th)}}</td><td>${{om.toFixed(0)}}</td>` +
      `<td>${{ip.toFixed(1)}}</td><td>${{gy.toFixed(0)}}</td><td>${{tq.toFixed(1)}}</td><td>${{(tq / kt).toFixed(1)}}</td><td>${{ex}}</td></tr>`
    ).join("");
    tbodyHtml += `<tr class="pelvis-row"><td>Pelvis 9-Axis (BMM350)</td><td>yaw ${{pelvisYaw.toFixed(1)}}°</td><td>—</td><td>—</td>` +
      `<td>${{pelvisPitch.toFixed(1)}}</td><td>roll ${{pelvisRoll.toFixed(1)}}°</td><td>—</td><td>—</td><td>CoM</td></tr>`;
    el("jointSensorBody").innerHTML = tbodyHtml;
  }}

  // Update KPIs & Safety badge
  el("kpiRmse").textContent = rmse.toFixed(1) + "°";
  el("kpiGrf").textContent = `${{Math.round(wbL * 100)}} / ${{Math.round(wbR * 100)}}%`;
  el("kpiTorque").textContent = tauCmd.toFixed(1) + " Nm";
  el("kpiAsym").textContent = `${{asymL.toFixed(0)}} / ${{asymR.toFixed(0)}} Nm`;
  el("kpiTemp").textContent = state.tempC.toFixed(1) + "°C";
  const scEl = el("speedCredStatus");
  if (scEl) {{
    scEl.textContent = `1.0× REAL-TIME · ${{liveSpeedMps.toFixed(2)}} m/s · ${{Math.round(liveCadSpm)}} spm · DS ${{dsPct}}% · Ref: ${{p.preset.speed_ref}}${{speedInBand ? " [OK]" : " [FAST! > CLINICAL BAND]"}}`;
    scEl.style.color = speedInBand ? "#34d399" : "#fbbf24";
  }}

  const badge = el("safetyBadge");
  if (state.estop) {{
    badge.className = "badge fault";
    badge.textContent = "E-STOP: " + p.preset.fallback;
  }} else if (!speedInBand) {{
    badge.className = "badge warn";
    badge.textContent = `SPEED ${{liveSpeedMps.toFixed(2)}} m/s (OUTSIDE CLINICAL BAND)`;
  }} else if (state.buckleTimer > 0 || Math.abs(wbR - 0.5) > 0.12) {{
    badge.className = "badge warn";
    badge.textContent = state.buckleTimer > 0 ? "ANTI-BUCKLE SUPPORT ACTIVE" : "ASYMMETRIC LOAD SUPPORT";
  }} else if (tauCmd >= p.torqueLim * 0.98 || state.pushTimer > 0 || state.spasmTimer > 0) {{
    badge.className = "badge warn";
    badge.textContent = tauCmd >= p.torqueLim * 0.98 ? "HOCBF / TORQUE CLAMP" : "DISTURBANCE COMPENSATION";
  }} else {{
    badge.className = "badge";
    badge.textContent = p.assist ? "SAFETY: ACTIVE ASSIST" : "SAFETY: UNASSISTED BASELINE";
  }}

  // 1) Sagittal Canvas
  const cs = el("cvSagittal"), ctx = cs.getContext("2d");
  ctx.clearRect(0, 0, cs.width, cs.height);
  const groundY = 306, scale = 195 / (p.thigh + p.shank + 0.08);
  const thighPx = p.thigh * scale, shankPx = p.shank * scale, footPx = p.foot * scale * 0.85;
  const trunkPx = Math.max(85, (p.height - p.thigh - p.shank - 0.08) * scale * 0.65);
  const hipX = 330 + state.comX * 140, hipY = groundY - (thighPx + shankPx) * 0.96;

  // Terrain-matched moving ground (level / ramp ±8° / stairs) proportional to live speed (m/s)
  const effectiveSpeed = (state.robotMode === "WALK" && !state.estop && !state.paused) ? liveSpeedMps : 0.0;
  ctx.strokeStyle = "#334155"; ctx.lineWidth = 2.5;
  const offset = (state.t * effectiveSpeed * scale * 0.92) % 60;
  if (p.terrain === "stair_ascent" || p.terrain === "stair_descent") {{
    const dir = p.terrain === "stair_ascent" ? -1 : 1;
    ctx.beginPath();
    const tread = 56, riser = 20;
    for (let i = -3; i < 16; i++) {{
      const sx = i * tread - offset + 20;
      const sy = groundY + dir * (i - 5) * riser;
      if (i === -3) ctx.moveTo(sx, sy);
      ctx.lineTo(sx + tread, sy);
      ctx.lineTo(sx + tread, sy + dir * riser);
    }}
    ctx.stroke();
  }} else if (p.terrain === "ramp_ascent" || p.terrain === "ramp_descent") {{
    const dir = p.terrain === "ramp_ascent" ? -1 : 1;
    const slopeTan = Math.tan(8 * Math.PI / 180) * dir;
    ctx.beginPath();
    ctx.moveTo(20, groundY - slopeTan * (hipX - 20));
    ctx.lineTo(cs.width - 20, groundY + slopeTan * (cs.width - 20 - hipX));
    ctx.stroke();
    ctx.strokeStyle = "#1e293b";
    for (let x = 20 - (offset % 40); x < cs.width - 20; x += 40) {{
      const gy = groundY + slopeTan * (x - hipX);
      ctx.beginPath(); ctx.moveTo(x, gy); ctx.lineTo(x - 10, gy + 14); ctx.stroke();
    }}
  }} else {{
    ctx.beginPath(); ctx.moveTo(20, groundY); ctx.lineTo(cs.width - 20, groundY); ctx.stroke();
    ctx.strokeStyle = "#1e293b";
    for (let x = 20 - (offset % 40); x < cs.width - 20; x += 40) {{
      ctx.beginPath(); ctx.moveTo(x, groundY); ctx.lineTo(x - 10, groundY + 14); ctx.stroke();
    }}
  }}

  // Push force arrow
  if (state.pushTimer > 0) {{
    ctx.strokeStyle = "#f59e0b"; ctx.fillStyle = "#f59e0b"; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(hipX - 110, hipY - trunkPx * 0.5); ctx.lineTo(hipX - 24, hipY - trunkPx * 0.5); ctx.stroke();
    ctx.fillText("+120 N PUSH", hipX - 110, hipY - trunkPx * 0.5 - 10);
  }}

  // Healthy Ghost
  if (p.ghost) {{
    drawStickLeg(ctx, hipX, hipY, thighPx, shankPx, footPx, refH, refK, refA, "rgba(34,211,238,0.45)", 3, 0, true);
  }}
  // Right (back) leg
  const tauRatio = tauCmd / Math.max(p.torqueLim, 1);
  drawStickLeg(ctx, hipX, hipY, thighPx, shankPx, footPx, actH_R, actK_R, actA_R, "#475569", 7, tauRatio * 0.5, false);
  // Trunk + Counter-Rotated Thorax + VOR-Stabilized Head + 3-Segment Follow-Through Arms
  const shX = hipX + state.comX * 90, shY = hipY - trunkPx;
  const pelvisYawLive = 5.5 * Math.cos(state.phase * Math.PI * 2);
  const thoraxYawLive = -6.0 * Math.cos(state.phase * Math.PI * 2 + 0.14);
  const headYawLive = thoraxYawLive * 0.16; // 84% VOR stabilization
  // Back (right) arm contralateral to left leg
  drawArmFollowThrough(ctx, shX, shY + 6, trunkPx * 0.42, trunkPx * 0.36, trunkPx * 0.14, (state.phase + 0.5) % 1.0, "#475569", 5.5);
  ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 10; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(hipX, hipY); ctx.lineTo(shX, shY); ctx.stroke();
  // Head + horizontal VOR gaze stabilization bar
  ctx.beginPath(); ctx.arc(shX, shY - 18, 16, 0, Math.PI * 2);
  ctx.fillStyle = "#1e293b"; ctx.fill(); ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = 2; ctx.stroke();
  ctx.strokeStyle = "#10b981"; ctx.lineWidth = 1.6;
  ctx.beginPath(); ctx.moveTo(shX + 4, shY - 20); ctx.lineTo(shX + 26, shY - 20 + Math.sin(headYawLive * Math.PI / 180) * 6); ctx.stroke();
  // Hybrid stance-IK pin demo for front (left) leg when in stance
  let drawH = actH, drawK = actK;
  if (lStance && state.robotMode === "WALK" && !state.estop) {{
    const stU = Math.min(1, state.phase / 0.60);
    const pinAx = hipX + (0.5 - stU) * footPx * 1.4;
    const ikPair = solveLegIK2D(hipX, hipY, pinAx, groundY - 4, thighPx, shankPx);
    drawH = 0.35 * actH + 0.65 * ikPair[0];
    drawK = 0.35 * actK + 0.65 * ikPair[1];
  }}
  // Left (front active) leg
  drawStickLeg(ctx, hipX, hipY, thighPx, shankPx, footPx, drawH, drawK, actA, "#e2e8f0", 8, tauRatio, false);
  // Front (left) arm with shoulder -> elbow (+22°) -> wrist (+42°) lag
  drawArmFollowThrough(ctx, shX, shY + 6, trunkPx * 0.42, trunkPx * 0.36, trunkPx * 0.14, state.phase % 1.0, "#cbd5e1", 6);

  // Hardware Backpack / Waist Control Panel Pod + Live LEDs
  const bpW = 22, bpH = Math.min(54, trunkPx * 0.56);
  const bpX = hipX - bpW - 8, bpY = hipY - bpH - 6;
  ctx.fillStyle = "#1e293b"; ctx.strokeStyle = state.estop ? "#ef4444" : "#22d3ee"; ctx.lineWidth = 1.6;
  ctx.fillRect(bpX, bpY, bpW, bpH); ctx.strokeRect(bpX, bpY, bpW, bpH);
  // 3 Live LED dots on backpack pod (PWR / STAT / FLT)
  const ledColors = [
    state.robotMode === "OFF" ? "#334155" : "#10b981",
    state.robotMode === "WALK" ? "#22d3ee" : (state.robotMode === "STAND" || state.robotMode === "SIT" || state.robotMode === "PAUSE" ? "#f59e0b" : "#334155"),
    state.estop ? "#ef4444" : "#334155",
  ];
  ledColors.forEach((lc, idx) => {{
    ctx.beginPath(); ctx.arc(bpX + 6, bpY + 10 + idx * 10, 2.8, 0, Math.PI * 2);
    ctx.fillStyle = lc; ctx.fill();
  }});
  // Red E-Stop mushroom cap at top of backpack pod
  ctx.fillStyle = state.estop ? "#ff2222" : "#991b1b";
  ctx.fillRect(bpX + 10, bpY - 5, 10, 5);

  // Stylized Forearm Crutch (Smart CrutchUI-2L Pod vs Plain Crutch)
  const crSmart = el("chkCrutchSmart") ? el("chkCrutchSmart").checked : false;
  if (crSmart || p.preset.mode === "complete_sci") {{
    const cxTop = hipX + 26, cyTop = hipY - trunkPx * 0.42;
    const cxBot = hipX + 66, cyBot = groundY;
    ctx.strokeStyle = crSmart ? "#34d399" : "#94a3b8"; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(cxTop, cyTop); ctx.lineTo(cxBot, cyBot); ctx.stroke();
    ctx.fillStyle = crSmart ? "#0d9488" : "#475569";
    ctx.fillRect(cxTop + 6, cyTop + 26, 13, 18);
    ctx.fillStyle = "#e2e8f0"; ctx.font = "9px ui-monospace, monospace";
    ctx.fillText(crSmart ? "CrutchUI-2L" : "Plain Crutch", cxTop + 18, cyTop + 38);
  }}

  // Top-right Live Mode & Source Pill
  const modeStr = state.estop ? "E-STOP" : state.robotMode;
  ctx.fillStyle = "rgba(15,23,42,0.88)"; ctx.strokeStyle = state.estop ? "#ef4444" : "#334155"; ctx.lineWidth = 1.2;
  ctx.fillRect(cs.width - 236, 10, 224, 34); ctx.strokeRect(cs.width - 236, 10, 224, 34);
  ctx.fillStyle = state.estop ? "#fca5a5" : "#22d3ee"; ctx.font = "bold 11px ui-monospace, monospace";
  ctx.fillText(`MODE: ${{modeStr}}`, cs.width - 226, 24);
  ctx.fillStyle = "#94a3b8"; ctx.font = "10px ui-monospace, monospace";
  ctx.fillText(`SRC: ${{state.lastCmdSource.slice(0, 28)}}`, cs.width - 226, 38);

  // CoM & ZMP markers
  const zmpPx = hipX + state.zmpX * 220;
  ctx.beginPath(); ctx.arc(hipX, hipY - trunkPx * 0.25, 6, 0, Math.PI * 2);
  ctx.fillStyle = "#10b981"; ctx.fill();
  ctx.beginPath(); ctx.arc(zmpPx, groundY, 6, 0, Math.PI * 2);
  ctx.fillStyle = Math.abs(state.zmpX) > p.foot * 0.4 ? "#ef4444" : "#22d3ee"; ctx.fill();
  ctx.fillStyle = "#94a3b8"; ctx.font = "11px sans-serif";
  ctx.fillText("Cyan dashed = Healthy Ref | Emerald = Left (BASE/EE) | Slate = Right | Ring glow = Torque %", 18, 22);
  ctx.fillStyle = "#38bdf8"; ctx.font = "bold 10px ui-monospace, monospace";
  ctx.fillText(`7P BIO | Pel:${{pelvisYawLive.toFixed(1)}}° Thx:${{thoraxYawLive.toFixed(1)}}° Head:${{headYawLive.toFixed(1)}}° | ArmLag:+22°/+42° | Stance-IK/Swing-FK | ROM OK`, 18, 38);
  // Inverted-manipulator BASE / EE ground foot labels
  ctx.font = "bold 10px ui-monospace, monospace";
  ctx.fillStyle = lStance ? "#10b981" : "#22d3ee";
  ctx.fillText(lStance ? "L:BASE" : `L:EE(${{toeL.toFixed(0)}}mm)`, hipX - 58, groundY + 26);
  ctx.fillStyle = rStance ? "#10b981" : "#f59e0b";
  ctx.fillText(rStance ? "R:BASE" : `R:EE(${{toeR.toFixed(0)}}mm)`, hipX + 12, groundY + 26);

  // 2) Balance Canvas (Coronal + Top-Down Support Polygon)
  const cb = el("cvBalance"), bctx = cb.getContext("2d");
  bctx.clearRect(0, 0, cb.width, cb.height);
  const cx = cb.width / 2;
  // Upper half: Coronal Pelvis Sway
  bctx.fillStyle = "#94a3b8"; bctx.font = "11px sans-serif";
  bctx.fillText("Coronal Pelvis Shift (12-DOF Weight Transfer)", 16, 20);
  const pHalf = p.pelvis * 210;
  const swayPx = state.comY * 260;
  bctx.strokeStyle = "#e2e8f0"; bctx.lineWidth = 6;
  bctx.beginPath(); bctx.moveTo(cx + swayPx - pHalf * 0.5, 72); bctx.lineTo(cx + swayPx + pHalf * 0.5, 72); bctx.stroke();
  bctx.strokeStyle = "#64748b"; bctx.lineWidth = 5;
  bctx.beginPath(); bctx.moveTo(cx + swayPx - pHalf * 0.5, 72); bctx.lineTo(cx - pHalf * 0.5, 148); bctx.stroke();
  bctx.beginPath(); bctx.moveTo(cx + swayPx + pHalf * 0.5, 72); bctx.lineTo(cx + pHalf * 0.5, 148); bctx.stroke();
  bctx.beginPath(); bctx.arc(cx + swayPx, 72, 7, 0, Math.PI * 2); bctx.fillStyle = "#10b981"; bctx.fill();

  // Lower half: Top-Down Bilateral Support Polygon
  bctx.fillStyle = "#94a3b8";
  bctx.fillText("Top-Down Foot Support Polygon & Live ZMP", 16, 182);
  const polyY = 272;
  const fw = p.foot * 300, fh = 34;
  const stanceHalfY = p.pelvis * 180;
  bctx.fillStyle = "rgba(16,185,129,0.12)"; bctx.strokeStyle = "#10b981"; bctx.lineWidth = 1.5;
  bctx.fillRect(cx - fw * 0.55, polyY - stanceHalfY - fh * 0.5, fw * 1.1, stanceHalfY * 2 + fh);
  bctx.strokeRect(cx - fw * 0.55, polyY - stanceHalfY - fh * 0.5, fw * 1.1, stanceHalfY * 2 + fh);
  // Left & Right feet
  bctx.fillStyle = "#1e293b"; bctx.strokeStyle = "#22d3ee";
  bctx.fillRect(cx - fw * 0.5, polyY - stanceHalfY - fh * 0.5, fw, fh);
  bctx.strokeRect(cx - fw * 0.5, polyY - stanceHalfY - fh * 0.5, fw, fh);
  bctx.fillRect(cx - fw * 0.5, polyY + stanceHalfY - fh * 0.5, fw, fh);
  bctx.strokeRect(cx - fw * 0.5, polyY + stanceHalfY - fh * 0.5, fw, fh);
  // Live ZMP dot
  const zx = cx + state.zmpX * 360, zy = polyY - state.zmpY * 360;
  const zmpSafe = Math.abs(state.zmpX) <= p.foot * 0.45 && Math.abs(state.zmpY) <= p.pelvis * 0.48;
  bctx.beginPath(); bctx.arc(zx, zy, 8, 0, Math.PI * 2);
  bctx.fillStyle = zmpSafe ? "#10b981" : "#ef4444"; bctx.fill();
  bctx.fillStyle = "#e2e8f0"; bctx.fillText(zmpSafe ? "ZMP INSIDE" : "ZMP EDGE!", zx + 12, zy + 4);

  // 3) 6-Joint Left & Right Trajectory Grid Canvas (3x2)
  const cj = el("cvJointTraj"), jctx = cj.getContext("2d");
  jctx.clearRect(0, 0, cj.width, cj.height);
  const specs = [
    ["L-Hip (deg)",   "refH",  "actH",  "imuPitchHL", "#10b981", -25, 75, 0, 0],
    ["R-Hip (deg)",   "refHR", "actHR", "imuPitchHR", "#f59e0b", -25, 75, 0, 1],
    ["L-Knee (deg)",  "refK",  "actK",  "imuPitchKL", "#10b981", -15, 105, 1, 0],
    ["R-Knee (deg)",  "refKR", "actKR", "imuPitchKR", "#f59e0b", -15, 105, 1, 1],
    ["L-Ankle (deg)", "refA",  "actA",  "imuPitchAL", "#10b981", -35, 30, 2, 0],
    ["R-Ankle (deg)", "refAR", "actAR", "imuPitchAR", "#f59e0b", -35, 30, 2, 1],
  ];
  const cw = (cj.width - 36) / 2, ch = (cj.height - 28) / 3;
  specs.forEach(([title, rk, ak, ik, col, ymin, ymax, row, colIdx]) => {{
    const x0 = 12 + colIdx * (cw + 12);
    const y0 = 10 + row * (ch + 6);
    const pt = y0 + 20, ph = ch - 26;
    jctx.fillStyle = "#0b1220"; jctx.fillRect(x0, y0, cw, ch);
    jctx.strokeStyle = "#1e293b"; jctx.lineWidth = 1; jctx.strokeRect(x0, y0, cw, ch);
    const mapY = v => pt + ph - ((v - ymin) / (ymax - ymin)) * ph;
    // Zero line
    const zy = mapY(0);
    if (zy >= pt && zy <= pt + ph) {{
      jctx.strokeStyle = "#334155"; jctx.setLineDash([2, 3]);
      jctx.beginPath(); jctx.moveTo(x0 + 4, zy); jctx.lineTo(x0 + cw - 4, zy); jctx.stroke();
      jctx.setLineDash([]);
    }}
    jctx.fillStyle = "#e2e8f0"; jctx.font = "bold 11px sans-serif";
    jctx.fillText(title, x0 + 8, y0 + 14);
    if (state.hist.length > 1) {{
      const last = state.hist[state.hist.length - 1];
      jctx.fillStyle = col; jctx.font = "11px ui-monospace, monospace";
      jctx.fillText(`Enc:${{last[ak].toFixed(1)}}°  Ref:${{last[rk].toFixed(1)}}°  IMU:${{last[ik].toFixed(1)}}°`, x0 + cw - 235, y0 + 14);
      const drawSeries = (key, stroke, lw, dash) => {{
        jctx.strokeStyle = stroke; jctx.lineWidth = lw; jctx.setLineDash(dash);
        jctx.beginPath();
        state.hist.forEach((h, i) => {{
          const px = x0 + 4 + (i / 220) * (cw - 8);
          const py = Math.max(pt, Math.min(pt + ph, mapY(h[key])));
          i ? jctx.lineTo(px, py) : jctx.moveTo(px, py);
        }});
        jctx.stroke(); jctx.setLineDash([]);
      }};
      drawSeries(rk, "#22d3ee", 1.5, [4, 4]);
      drawSeries(ik, "rgba(167,139,250,0.65)", 1.3, []);
      drawSeries(ak, col, 2.2, []);
    }}
  }});

  // 4) Oscilloscope Canvas: L/R Peak Torque & L/R Foot GRF
  const co = el("cvScope"), octx = co.getContext("2d");
  octx.clearRect(0, 0, co.width, co.height);
  const scopeWL = co.width * 0.48, scopeWR = co.width * 0.48;
  // Left plot: L vs R Peak Torque & HOCBF Limit
  octx.strokeStyle = "#1e293b"; octx.strokeRect(10, 18, scopeWL, 184);
  octx.fillStyle = "#94a3b8"; octx.font = "11px sans-serif";
  octx.fillText("L (Emerald) vs R (Amber) Peak Torque (Nm) & Red HOCBF Clamp", 18, 14);
  if (state.hist.length > 1) {{
    const mapT = v => 196 - (v / 105) * 168;
    const limY = mapT(p.torqueLim);
    octx.strokeStyle = "#ef4444"; octx.setLineDash([6,4]); octx.lineWidth = 1.5;
    octx.beginPath(); octx.moveTo(10, limY); octx.lineTo(10 + scopeWL, limY); octx.stroke();
    octx.setLineDash([]);
    [["tauPkL", "#10b981"], ["tauPkR", "#f59e0b"]].forEach(([k, col]) => {{
      octx.strokeStyle = col; octx.lineWidth = 2.2;
      octx.beginPath();
      state.hist.forEach((h, i) => {{ const x = 10 + (i / 220) * scopeWL; i ? octx.lineTo(x, mapT(h[k])) : octx.moveTo(x, mapT(h[k])); }});
      octx.stroke();
    }});
  }}
  // Right plot: L vs R ADS1256 Foot GRF (N)
  const rx0 = scopeWL + 30;
  octx.strokeStyle = "#1e293b"; octx.strokeRect(rx0, 18, scopeWR, 184);
  octx.fillStyle = "#94a3b8";
  octx.fillText("ADS1256 Foot GRF (N): Left (Emerald) vs Right (Amber)", rx0 + 8, 14);
  if (state.hist.length > 1) {{
    const fMax = Math.max(800, p.mass * 9.81 * 1.1);
    const mapF = v => 196 - (v / fMax) * 168;
    [["grfL", "#10b981"], ["grfR", "#f59e0b"]].forEach(([k, col]) => {{
      octx.strokeStyle = col; octx.lineWidth = 2.2;
      octx.beginPath();
      state.hist.forEach((h, i) => {{ const x = rx0 + (i / 220) * scopeWR; i ? octx.lineTo(x, mapF(h[k])) : octx.moveTo(x, mapF(h[k])); }});
      octx.stroke();
    }});
  }}

  requestAnimationFrame(stepAndRender);
}}

applyPreset(INITIAL_DISORDER);
requestAnimationFrame(stepAndRender);
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate offline interactive HTML5 gait-robot simulator")
    parser.add_argument("--disorder", choices=list(DISORDER_PRESETS.keys()), default="complete_sci")
    parser.add_argument("--terrain", choices=list(TERRAIN_PRESETS.keys()), default="level_walk")
    parser.add_argument("--out", type=str, default=None, help="Output HTML file path")
    parser.add_argument("--demo", action="store_true", help="Print JSON metadata summary without writing file")
    args = parser.parse_args()

    if args.demo:
        html = build_simulator_html(args.disorder, args.terrain)
        print(json.dumps({
            "disorder": args.disorder,
            "terrain": args.terrain,
            "num_presets": len(DISORDER_PRESETS),
            "num_terrains": len(TERRAIN_PRESETS),
            "html_bytes": len(html.encode("utf-8")),
            "offline_zero_cdn": ("http://" not in html and "https://" not in html),
        }, indent=2))
        return

    if args.out:
        html = build_simulator_html(args.disorder, args.terrain)
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        print(json.dumps({
            "disorder": args.disorder,
            "terrain": args.terrain,
            "output_path": str(out_path),
            "html_bytes": len(html.encode("utf-8")),
            "offline_zero_cdn": ("http://" not in html and "https://" not in html),
        }, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
