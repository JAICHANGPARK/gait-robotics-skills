#!/usr/bin/env python3
"""Offline 12-Mode Full-System 3D Digital-Twin Engineering Studio Generator.

Generates a single zero-CDN, self-contained HTML5/WebGL 1.0 PBR engineering
studio (`gait_3d_engineering_builds_studio.html`) plus the complete 12-file
fabrication & documentation bundle:

  1. gait_3d_engineering_builds_studio.html
  2. ga_sheet_1_profile_and_section.svg
  3. ga_sheet_2_plan_and_details.svg
  4. engineering_twin_report.json
  5. assembly.3mf
  6. assembly.stl
  7. assembly.step
  8. assembly.glb
  9. assembly.obj
 10. assembly.mtl
 11. build_bom.csv
 12. assembly_guide.md
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Any

# Ensure sibling imports work whether invoked directly or via unittest
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import engineering_twin_models as eng  # noqa: E402
import ga_drawing_sheets_svg as ga  # noqa: E402


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>__TITLE__ — GaitExo 3D Engineering Builds v__VERSION__</title>
<style>
  :root {
    --bg: #06090f;
    --panel: rgba(10, 15, 25, 0.84);
    --glass: rgba(15, 23, 42, 0.78);
    --border: rgba(148, 163, 184, 0.22);
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #06b6d4;
    --accent2: #22d3ee;
    --warn: #f59e0b;
    --danger: #ef4444;
    --ok: #10b981;
    --purple: #c084fc;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif; font-size: 12px; }
  #app { display: flex; flex-direction: column; width: 100vw; height: 100vh; }

  /* Top Mode Ribbon */
  #topbar {
    display: flex; align-items: center; gap: 6px; padding: 6px 10px;
    background: rgba(6, 10, 18, 0.94); border-bottom: 1px solid var(--border);
    z-index: 30; overflow-x: auto; white-space: nowrap; flex-shrink: 0;
  }
  #brand { font-weight: 800; color: #f8fafc; font-size: 12px; padding: 0 8px 0 2px; border-right: 1px solid var(--border); margin-right: 4px; display: flex; align-items: center; gap: 6px; }
  #brand .badge { background: linear-gradient(135deg,#06b6d4,#2563eb); color: #fff; padding: 2px 6px; border-radius: 5px; font-size: 10px; font-family: ui-monospace, monospace; }
  .mode-btn {
    background: rgba(30, 41, 59, 0.55); color: #cbd5e1; border: 1px solid transparent;
    border-radius: 7px; padding: 5px 9px; font-size: 11px; cursor: pointer; transition: 0.14s;
  }
  .mode-btn:hover { background: rgba(51, 65, 85, 0.78); color: #fff; }
  .mode-btn.active { background: rgba(6, 182, 212, 0.22); border-color: var(--accent); color: #67e8f9; font-weight: 700; }
  .spacer { flex: 1; }
  .action-btn {
    background: rgba(16, 185, 129, 0.2); border: 1px solid rgba(16, 185, 129, 0.55);
    color: #6ee7b7; border-radius: 7px; padding: 5px 10px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .action-btn:hover { background: rgba(16, 185, 129, 0.34); }
  select.top-sel {
    background: #0f172a; color: #e2e8f0; border: 1px solid var(--border); border-radius: 6px; padding: 4px 6px; font-size: 11px;
  }

  /* Main Stage */
  #stage { position: relative; flex: 1; overflow: hidden; background: radial-gradient(circle at 50% 42%, #111b2d 0%, #06090f 72%); }
  #glCanvas, #hudCanvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  #hudCanvas { pointer-events: none; z-index: 5; }
  #overlay2d {
    position: absolute; inset: 0; z-index: 8; display: none; overflow: auto;
    background: #06090f; padding: 14px;
  }
  #overlay2d.show { display: flex; flex-direction: column; align-items: center; justify-content: flex-start; }

  /* Floating Callout Hint Banner */
  #methodBanner {
    position: absolute; top: 12px; left: 14px; z-index: 15; max-width: 440px;
    background: var(--glass); backdrop-filter: blur(10px); border: 1px solid var(--border);
    border-radius: 10px; padding: 7px 11px; font-size: 11px; color: #cbd5e1; line-height: 1.4;
  }
  #methodBanner strong { color: #f8fafc; }
  #disclaimerTag {
    position: absolute; top: 12px; right: 14px; z-index: 15;
    background: rgba(127, 29, 29, 0.72); border: 1px solid rgba(248, 113, 113, 0.55);
    color: #fecaca; border-radius: 999px; padding: 4px 10px; font-size: 10.5px; font-weight: 700;
  }

  /* Left/Right Collapsible Drawers */
  #leftDrawer {
    position: absolute; top: 74px; left: 14px; bottom: 88px; width: 252px; z-index: 16;
    background: var(--panel); backdrop-filter: blur(12px); border: 1px solid var(--border);
    border-radius: 12px; padding: 10px; overflow-y: auto; display: none; flex-direction: column; gap: 8px;
  }
  #leftDrawer.open { display: flex; }
  #buildDrawer {
    position: absolute; top: 52px; right: 14px; width: 280px; max-height: 82%; z-index: 25;
    background: rgba(8, 13, 22, 0.94); backdrop-filter: blur(14px); border: 1px solid var(--accent);
    border-radius: 12px; padding: 12px; overflow-y: auto; display: none; flex-direction: column; gap: 8px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.6);
  }
  #buildDrawer.open { display: flex; }
  .sec-title { font-size: 10.5px; font-weight: 800; letter-spacing: 0.05em; color: var(--accent2); text-transform: uppercase; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
  .part-row {
    display: flex; align-items: center; justify-content: space-between; padding: 4px 6px;
    border-radius: 6px; cursor: pointer; font-size: 10.5px; border: 1px solid transparent;
  }
  .part-row:hover { background: rgba(51, 65, 85, 0.45); }
  .part-row.sel { background: rgba(6, 182, 212, 0.22); border-color: var(--accent); color: #fff; }
  .swatch { width: 9px; height: 9px; border-radius: 2px; display: inline-block; margin-right: 6px; flex-shrink: 0; }
  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }
  .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4px; }
  label.sm { font-size: 10px; color: var(--muted); display: flex; flex-direction: column; gap: 2px; }
  input[type=number], input[type=text], input[type=color] {
    background: #0f172a; color: #f8fafc; border: 1px solid var(--border); border-radius: 5px; padding: 3px 5px; font-size: 10.5px; width: 100%;
  }
  input[type=range] { width: 100%; accent-color: var(--accent); cursor: pointer; }
  .dl-btn {
    background: rgba(30, 41, 59, 0.85); color: #f8fafc; border: 1px solid var(--border);
    border-radius: 7px; padding: 6px 8px; font-size: 11px; cursor: pointer; text-align: left; display: flex; justify-content: space-between;
  }
  .dl-btn:hover { border-color: var(--accent); background: rgba(6, 182, 212, 0.18); }

  /* Floating Bottom Pill Bar (보기 / 측정 / 변경 / 초기화) */
  #pillBar {
    position: absolute; bottom: 14px; left: 50%; transform: translateX(-50%); z-index: 18;
    display: flex; align-items: center; gap: 6px; padding: 5px 8px;
    background: rgba(12, 18, 30, 0.86); backdrop-filter: blur(14px);
    border: 1px solid rgba(148, 163, 184, 0.30); border-radius: 999px;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.55);
  }
  .pill-btn {
    background: transparent; color: #e2e8f0; border: 1px solid transparent;
    border-radius: 999px; padding: 6px 14px; font-size: 11.5px; font-weight: 700; cursor: pointer;
  }
  .pill-btn:hover { background: rgba(51, 65, 85, 0.6); }
  .pill-btn.active { background: #f8fafc; color: #0f172a; }

  /* Floating Translucent Dark-Glass Bottom Control Sheet (@meta_pavy style) */
  #bottomSheet {
    position: absolute; bottom: 64px; left: 50%; transform: translateX(-50%); z-index: 17;
    width: min(640px, 92vw); background: rgba(14, 19, 30, 0.86); backdrop-filter: blur(16px);
    border: 1px solid rgba(148, 163, 184, 0.28); border-radius: 16px;
    padding: 11px 16px; box-shadow: 0 16px 40px rgba(0, 0, 0, 0.6);
    display: none; flex-direction: column; gap: 8px;
  }
  #bottomSheet.show { display: flex; }
  .sheet-hdr { display: flex; justify-content: space-between; align-items: center; }
  .sheet-hdr .big { font-size: 15px; font-weight: 800; color: #f8fafc; font-family: ui-monospace, monospace; }
  .sheet-hdr .sub { font-size: 10.5px; color: var(--muted); }
  .cbar { height: 7px; border-radius: 999px; background: linear-gradient(90deg, #2563eb, #06b6d4, #22c55e, #eab308, #ef4444); position: relative; }
  .cbar .marker { position: absolute; top: -3px; width: 4px; height: 13px; background: #fff; border-radius: 2px; transform: translateX(-50%); box-shadow: 0 0 6px #000; }
  .cbar.div { background: linear-gradient(90deg, #2563eb, #f8fafc 50%, #ef4444); }
  .sheet-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
  .ctrl-item { flex: 1; min-width: 120px; display: flex; flex-direction: column; gap: 2px; font-size: 10px; color: var(--muted); }
  .ctrl-item b { color: #f8fafc; font-family: ui-monospace, monospace; font-size: 11px; }
  .chip-row { display: flex; flex-wrap: wrap; gap: 5px; }
  .chip {
    background: rgba(30, 41, 59, 0.8); color: #cbd5e1; border: 1px solid var(--border);
    border-radius: 999px; padding: 3px 10px; font-size: 10.5px; cursor: pointer;
  }
  .chip.active { background: var(--accent); color: #042f2e; font-weight: 800; border-color: var(--accent2); }
  .kpi-strip { display: flex; gap: 10px; flex-wrap: wrap; font-size: 10.5px; font-family: ui-monospace, monospace; }
  .kpi-strip span b { color: #67e8f9; }
  .crit-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 10px; }
  .crit-item { padding: 3px 7px; border-radius: 6px; background: rgba(16, 185, 129, 0.14); border: 1px solid rgba(16, 185, 129, 0.35); color: #a7f3d0; display: flex; justify-content: space-between; }
  .crit-item.fail { background: rgba(239, 68, 68, 0.18); border-color: rgba(239, 68, 68, 0.5); color: #fecaca; }

  /* Change Prompt Toast */
  #changeBox {
    position: absolute; bottom: 68px; right: 14px; width: 320px; z-index: 26; display: none;
    background: rgba(9, 14, 24, 0.95); border: 1px solid var(--purple); border-radius: 12px; padding: 10px;
  }
  #changeBox.show { display: flex; flex-direction: column; gap: 6px; }
  #changeBox textarea { width: 100%; height: 68px; background: #0f172a; color: #f8fafc; border: 1px solid var(--border); border-radius: 6px; padding: 6px; font-size: 10.5px; font-family: ui-monospace, monospace; }
  /* 2D Canvas Views */
  .ga-sheet-wrap { background: #fff; border-radius: 8px; padding: 6px; max-width: 1120px; width: 100%; box-shadow: 0 20px 50px rgba(0,0,0,0.65); }
  .ga-sheet-wrap img { width: 100%; height: auto; display: block; }
  .canvas2d-box { width: 100%; max-width: 960px; background: #0b111d; border: 1px solid var(--border); border-radius: 14px; padding: 10px; }
</style>
</head>
<body>
<div id="app">
  <div id="topbar">
    <div id="brand"><span class="badge">3D BUILDS</span> __SHORT__</div>
    <button class="mode-btn active" data-mode="structure">1. Structure</button>
    <button class="mode-btn" data-mode="cutaway">2. Cutaway</button>
    <button class="mode-btn" data-mode="ga2d">3. 2D GA</button>
    <button class="mode-btn" data-mode="gaitlab">4. Gait Lab</button>
    <button class="mode-btn" data-mode="stability">5. Stability 6/6</button>
    <button class="mode-btn" data-mode="modal">6. Modal</button>
    <button class="mode-btn" data-mode="energy">7. X-Ray Energy</button>
    <button class="mode-btn" data-mode="thermal2d">8. Thermal 2D</button>
    <button class="mode-btn" data-mode="microsim">9. QDD/Sole</button>
    <button class="mode-btn" data-mode="envelope">10. Envelope</button>
    <button class="mode-btn" data-mode="fea">11. Comp FEA</button>
    <button class="mode-btn" data-mode="field_bending">12. Press/Bend</button>
    <div class="spacer"></div>
    <button class="mode-btn" id="togglePartsBtn">Parts</button>
    <button class="action-btn" id="toggleBuildBtn">Build it ▾</button>
  </div>

  <div id="stage">
    <canvas id="glCanvas"></canvas>
    <canvas id="hudCanvas"></canvas>
    <div id="overlay2d"></div>

    <div id="methodBanner"><strong>Full-System 3D Engineering Builds</strong> — Drag to orbit · Scroll to zoom · Right-drag pan.</div>
    <div id="disclaimerTag">CONCEPT ESTIMATE · 이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다</div>

    <!-- Parts Tree & Per-Part Numeric Editor -->
    <div id="leftDrawer">
      <div class="sec-title">Layer Visibility</div>
      <div class="chip-row">
        <button class="chip active" data-layer="structure">Structure</button>
        <button class="chip active" data-layer="outfitting">Outfitting</button>
        <button class="chip active" data-layer="interior">Interior</button>
        <button class="chip active" data-layer="cuff">Cuffs</button>
      </div>
      <label class="sm">Explode <span id="explodeLbl">0%</span>
        <input type="range" id="explodeSlider" min="0" max="100" value="0"/>
      </label>
      <label class="sm">Section Axis
        <div class="chip-row">
          <button class="chip active" data-clip="-1">Off</button>
          <button class="chip" data-clip="0">X</button>
          <button class="chip" data-clip="1">Y</button>
          <button class="chip" data-clip="2">Z</button>
        </div>
      </label>
      <label class="sm">Section Cut <span id="clipLbl">50%</span>
        <input type="range" id="clipSlider" min="-100" max="100" value="0"/>
      </label>
      <div class="sec-title">Parts Tree (<span id="partCountLbl">0</span>)</div>
      <div id="partsList"></div>
      <div class="sec-title">Selected Part Editor</div>
      <div id="partEditor">
        <div id="selName" style="font-weight:700;color:#fff;margin-bottom:4px;">Click a part</div>
        <div class="grid3">
          <label class="sm">SX %<input type="number" id="edSX" value="100" min="20" max="300"/></label>
          <label class="sm">SY %<input type="number" id="edSY" value="100" min="20" max="300"/></label>
          <label class="sm">SZ %<input type="number" id="edSZ" value="100" min="20" max="300"/></label>
        </div>
        <div class="grid3" style="margin-top:4px;">
          <label class="sm">DX mm<input type="number" id="edDX" value="0"/></label>
          <label class="sm">DY mm<input type="number" id="edDY" value="0"/></label>
          <label class="sm">DZ mm<input type="number" id="edDZ" value="0"/></label>
        </div>
        <div class="grid2" style="margin-top:5px;">
          <label class="sm">Color<input type="color" id="edCol" value="#38bdf8"/></label>
          <button class="dl-btn" id="edReset" style="justify-content:center;align-items:center;margin-top:11px;">Reset</button>
        </div>
      </div>
    </div>

    <!-- Build It Drawer (Pure-JS Zero-Dependency Downloads + Import) -->
    <div id="buildDrawer">
      <div class="sec-title">Build It — Live Exports</div>
      <button class="dl-btn" id="dl3mf"><span>Export .3MF (Multi-Part ZIP)</span><span>↓</span></button>
      <button class="dl-btn" id="dlStl"><span>Export .STL (Binary Mesh)</span><span>↓</span></button>
      <button class="dl-btn" id="dlStep"><span>Export .STEP (ISO-10303-21)</span><span>↓</span></button>
      <button class="dl-btn" id="dlGlb"><span>Export .GLB (glTF 2.0 PBR)</span><span>↓</span></button>
      <button class="dl-btn" id="dlObj"><span>Export .OBJ (Geometry)</span><span>↓</span></button>
      <button class="dl-btn" id="dlGa1"><span>Download GA-01 Profile SVG</span><span>↓</span></button>
      <button class="dl-btn" id="dlGa2"><span>Download GA-02 Plan SVG</span><span>↓</span></button>
      <button class="dl-btn" id="dlBom"><span>Download BOM (.CSV)</span><span>↓</span></button>
      <button class="dl-btn" id="dlJson"><span>Download Twin Report (.JSON)</span><span>↓</span></button>
      <div class="sec-title" style="margin-top:4px;">Import Local Mesh / Spec</div>
      <input type="file" id="importInput" accept=".stl,.obj,.json" style="font-size:10.5px;color:#cbd5e1;"/>
    </div>

    <!-- Floating Change Request Box (Lasso / Click-to-Pin) -->
    <div id="changeBox">
      <div class="sec-title">Change Request (Lasso / Pin)</div>
      <div id="changeMeta" style="font-size:10px;color:#e9d5ff;">Lasso parts in viewport or click any part to pin an edit.</div>
      <textarea id="changePrompt" placeholder="Describe edit (e.g., thicken hip yoke +2 mm, widen pelvis bay)..."></textarea>
      <div class="grid2">
        <button class="dl-btn" id="copyChangeBtn" style="justify-content:center;">Copy Prompt</button>
        <button class="dl-btn" id="closeChangeBtn" style="justify-content:center;">Close</button>
      </div>
    </div>

    <!-- Floating Translucent Dark-Glass Bottom Control Sheet -->
    <div id="bottomSheet"></div>

    <!-- Floating Bottom Pill Bar (보기 / 측정 / 변경 / 초기화) -->
    <div id="pillBar">
      <button class="pill-btn active" data-tool="view">보기</button>
      <button class="pill-btn" data-tool="measure">측정</button>
      <button class="pill-btn" data-tool="change">변경</button>
      <button class="pill-btn" id="resetViewBtn">초기화</button>
    </div>
  </div>
</div>

<script>
const PAYLOAD = __PAYLOAD_JSON__;
const GA1_B64 = "__GA1_B64__";
const GA2_B64 = "__GA2_B64__";

const ASM = PAYLOAD.assembly;
const TWIN = PAYLOAD.twin;
const PARTS = ASM.parts;

// App State
const state = {
  mode: 'structure',
  tool: 'view',
  yaw: 0.68,
  pitch: 0.30,
  dist: 1750,
  panX: 0,
  panY: -500,
  explode: 0.0,
  clipAxis: -1,
  clipFrac: 0.0,
  xray: 0.0,
  layers: { structure: true, outfitting: true, interior: true, cuff: true },
  selectedId: null,
  overrides: {},
  playing: true,
  phase: 0.0,
  // Simulation parameters
  speedMs: TWIN.inputs.speed_ms,
  assistPct: 85,
  terrain: TWIN.inputs.terrain,
  estToggle: true,
  patientMass: TWIN.inputs.patient_mass_kg,
  payloadKg: TWIN.inputs.payload_kg,
  leanDeg: 10,
  ambientC: TWIN.inputs.ambient_c,
  thermalView: 'whole',
  modalNum: 2,
  microTest: 'resonant',
  cadenceHz: 0.92,
  torqueLoadPct: 100,
  dampingPct: 45,
  waveAmp: 1.0,
  fieldSub: 'bending',
  bendPhase: 'stair_ascent',
  gaSheet: 1,
  // Tools
  measures: [],
  measureStart: null,
  lassoPts: [],
  lassoDrawing: false,
  pinnedPartIds: [],
  dragging: false,
  dragBtn: 0,
  lastX: 0,
  lastY: 0,
  lastTime: performance.now(),
};

const glCanvas = document.getElementById('glCanvas');
const hudCanvas = document.getElementById('hudCanvas');
const hudCtx = hudCanvas.getContext('2d');
const overlay2d = document.getElementById('overlay2d');
const bottomSheet = document.getElementById('bottomSheet');
const methodBanner = document.getElementById('methodBanner');

// ---------- Math Helpers ----------
function mat4Identity() { return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]); }
function mat4Mul(a, b) {
  const o = new Float32Array(16);
  for (let c=0;c<4;c++) for (let r=0;r<4;r++) {
    o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
  }
  return o;
}
function mat4Perspective(fov, asp, n, f) {
  const t = 1/Math.tan(fov*0.5), nf = 1/(n-f);
  return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);
}
function mat4LookAt(eye, ctr, up) {
  let zx=eye[0]-ctr[0], zy=eye[1]-ctr[1], zz=eye[2]-ctr[2];
  let l=Math.hypot(zx,zy,zz)||1; zx/=l; zy/=l; zz/=l;
  let xx=up[1]*zz-up[2]*zy, xy=up[2]*zx-up[0]*zz, xz=up[0]*zy-up[1]*zx;
  l=Math.hypot(xx,xy,xz)||1; xx/=l; xy/=l; xz/=l;
  let yx=zy*xz-zz*xy, yy=zz*xx-zx*xz, yz=zx*xy-zy*xx;
  return new Float32Array([
    xx,yx,zx,0, xy,yy,zy,0, xz,yz,zz,0,
    -(xx*eye[0]+xy*eye[1]+xz*eye[2]),
    -(yx*eye[0]+yy*eye[1]+yz*eye[2]),
    -(zx*eye[0]+zy*eye[1]+zz*eye[2]), 1
  ]);
}
function hexToRgb(hx) {
  const s = (hx || '#38bdf8').replace('#','');
  return [parseInt(s.slice(0,2),16)/255, parseInt(s.slice(2,4),16)/255, parseInt(s.slice(4,6),16)/255];
}
function triNormal(a, b, c) {
  const ux=b[0]-a[0], uy=b[1]-a[1], uz=b[2]-a[2];
  const vx=c[0]-a[0], vy=c[1]-a[1], vz=c[2]-a[2];
  const nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx;
  const ln=Math.hypot(nx,ny,nz)||1;
  return [nx/ln, ny/ln, nz/ln];
}
function getOv(id) {
  if (!state.overrides[id]) state.overrides[id] = { sx:1, sy:1, sz:1, dx:0, dy:0, dz:0, col:null };
  return state.overrides[id];
}
function transformedVerts(p) {
  const ov = getOv(p.id), ctr = p.metrics.center_mm;
  const ex = p.explode_vec_mm[0] * state.explode;
  const ey = p.explode_vec_mm[1] * state.explode;
  const ez = p.explode_vec_mm[2] * state.explode;
  return p.vertices.map(v => [
    ctr[0] + (v[0]-ctr[0])*ov.sx + ov.dx + ex,
    ctr[1] + (v[1]-ctr[1])*ov.sy + ov.dy + ey,
    ctr[2] + (v[2]-ctr[2])*ov.sz + ov.dz + ez,
  ]);
}
function getCamera() {
  const cx = 0 + state.panX * 0.2, cy = 0, cz = -state.panY;
  const ex = cx + state.dist * Math.cos(state.pitch) * Math.cos(state.yaw);
  const ey = cy + state.dist * Math.cos(state.pitch) * Math.sin(state.yaw);
  const ez = cz + state.dist * Math.sin(state.pitch);
  const w = glCanvas.width || 1200, h = glCanvas.height || 720;
  const proj = mat4Perspective(0.68, w/h, 20, 9000);
  const view = mat4LookAt([ex,ey,ez], [cx,cy,cz], [0,0,1]);
  return { vp: mat4Mul(proj, view), eye: [ex,ey,ez], w, h };
}
function project3D(pt, cam) {
  const m = cam.vp;
  const x=pt[0], y=pt[1], z=pt[2];
  const cx=m[0]*x+m[4]*y+m[8]*z+m[12];
  const cy=m[1]*x+m[5]*y+m[9]*z+m[13];
  const cw=m[3]*x+m[7]*y+m[11]*z+m[15];
  if (cw <= 1) return null;
  const dpr = window.devicePixelRatio || 1;
  return { x: (cx/cw*0.5+0.5)*cam.w/dpr, y: (1-(cy/cw*0.5+0.5))*cam.h/dpr, w: cw };
}

// ---------- Live Analytical Physics ----------
function computeLiveStats() {
  const mTot = state.patientMass + state.payloadKg + TWIN.inputs.exo_mass_kg;
  const mScale = mTot / Math.max(TWIN.inputs.total_mass_kg, 1);
  const tMult = { flat_walk:1.0, stair_ascent:1.58, ramp_12deg:1.32, uneven_cobble:1.22 }[state.terrain] || 1.0;
  const baseTMult = { flat_walk:1.0, stair_ascent:1.58, ramp_12deg:1.32, uneven_cobble:1.22 }[TWIN.inputs.terrain] || 1.0;
  const spRatio = state.speedMs / Math.max(TWIN.inputs.speed_ms, 0.2);
  const hipNm = TWIN.torques_and_grf.hip_peak_nm * mScale * (tMult/baseTMult) * (0.85+0.15*spRatio);
  const grfN = TWIN.torques_and_grf.peak_grf_n * mScale * (0.9+0.1*spRatio);
  const vmMpa = TWIN.component_fea.von_mises_mpa * mScale * (tMult/baseTMult) * (state.torqueLoadPct/100);
  const sfStatic = TWIN.component_fea.yield_mpa / Math.max(vmMpa, 1);
  const netW = TWIN.energy_balance.net_power_w * mScale * spRatio * (tMult/baseTMult) * (0.65+0.35*state.assistPct/100);
  const regenW = TWIN.energy_balance.regen_power_w * mScale * spRatio;
  const runtimeH = TWIN.energy_balance.usable_wh / Math.max(netW, 5);
  const tSkin = state.ambientC + (TWIN.thermal_2d_section.t_cuff_skin_c - TWIN.thermal_2d_section.ambient_c) * (0.7+0.3*spRatio) * (0.65+0.35*mScale);
  const tMos = state.ambientC + (TWIN.thermal_2d_section.t_mosfet_tj_c - TWIN.thermal_2d_section.ambient_c) * (0.7+0.3*spRatio);
  const zmpMargin = TWIN.stability.zmp_margin_mm - Math.max(0, state.leanDeg - 8) * 1.4 - Math.max(0, mScale - 1) * 12;
  const hConv = 6.2 + 8.5 * Math.sqrt(state.speedMs);
  const cuffKpa = TWIN.surface_fields.cuff_pressure_kpa * mScale * (tMult/baseTMult);
  return { mTot, hipNm, grfN, vmMpa, sfStatic, netW, regenW, runtimeH, tSkin, tMos, zmpMargin, hConv, cuffKpa, tMult };
}

// ---------- WebGL 1.0 PBR + Modal Vertex Deformation + GPU Section Clipping ----------
let gl = null, prog = null, gridBuf = null, gridVertCount = 0;
let partMeshes = {};
let uLoc = {};

function initWebGL() {
  gl = glCanvas.getContext('webgl', { antialias: true, alpha: true }) || glCanvas.getContext('experimental-webgl');
  if (!gl) return false;
  const vsSrc = `
    attribute vec3 aPos;
    attribute vec3 aNrm;
    uniform mat4 uVP;
    uniform float uModeAmp;
    uniform float uModeNum;
    uniform float uModePhase;
    varying vec3 vWorldPos;
    varying vec3 vNrm;
    varying float vDef;
    void main() {
      vec3 p = aPos;
      float u = clamp(p.z / 1080.0, 0.0, 1.0);
      float shape = 0.0;
      if (uModeNum < 1.5) shape = u * u;
      else if (uModeNum < 2.5) shape = sin(u * 3.14159 * 1.45) * u;
      else shape = sin(u * 3.14159 * 2.5) * u;
      float d = shape * uModeAmp * sin(uModePhase);
      p.x += d;
      p.y += d * 0.28 * sign(p.y + 0.001);
      vDef = clamp(abs(shape) * 1.15, 0.0, 1.0);
      vWorldPos = p;
      vNrm = aNrm;
      gl_Position = uVP * vec4(p, 1.0);
    }
  `;
  const fsSrc = `
    precision mediump float;
    uniform vec3 uColor;
    uniform vec3 uLightDir;
    uniform float uMetallic;
    uniform float uRoughness;
    uniform int uClipAxis;
    uniform float uClipVal;
    uniform float uAlpha;
    uniform int uFieldMode;
    uniform float uScalar;
    uniform float uSelected;
    varying vec3 vWorldPos;
    varying vec3 vNrm;
    varying float vDef;

    vec3 rainbow(float t) {
      t = clamp(t, 0.0, 1.0);
      return vec3(
        clamp(1.5 - abs(4.0*t - 3.0), 0.0, 1.0),
        clamp(1.5 - abs(4.0*t - 2.0), 0.0, 1.0),
        clamp(1.5 - abs(4.0*t - 1.0), 0.0, 1.0)
      );
    }
    vec3 diverging(float t) {
      t = clamp(t, -1.0, 1.0);
      if (t < 0.0) return mix(vec3(0.95,0.96,0.99), vec3(0.14,0.39,0.92), -t);
      return mix(vec3(0.95,0.96,0.99), vec3(0.93,0.26,0.26), t);
    }
    void main() {
      if (uClipAxis == 0 && vWorldPos.x > uClipVal) discard;
      if (uClipAxis == 1 && vWorldPos.y > uClipVal) discard;
      if (uClipAxis == 2 && vWorldPos.z > uClipVal) discard;

      vec3 n = normalize(gl_FrontFacing ? vNrm : -vNrm);
      vec3 base = uColor;
      if (!gl_FrontFacing && uClipAxis >= 0) {
        base = vec3(0.96, 0.62, 0.04); // Amber interior section cut face
      } else if (uFieldMode == 1) {
        base = rainbow(vDef);
      } else if (uFieldMode == 2) {
        base = rainbow(clamp(uScalar + 0.15 * sin(vWorldPos.z * 0.015), 0.0, 1.0));
      } else if (uFieldMode == 3) {
        float bm = sin(clamp(vWorldPos.z / 1000.0, 0.0, 1.0) * 3.14159);
        base = diverging((uScalar * bm - 0.5) * 1.8);
      } else if (uFieldMode == 4) {
        base = rainbow(clamp(uScalar, 0.0, 1.0));
      }
      if (uSelected > 0.5) base = mix(base, vec3(0.4, 0.92, 1.0), 0.45);

      float ndl = max(dot(n, normalize(uLightDir)), 0.0);
      float fill = max(dot(n, normalize(vec3(-0.6, -0.5, 0.4))), 0.0);
      vec3 h = normalize(normalize(uLightDir) + vec3(0.3, 0.3, 0.8));
      float specPow = mix(64.0, 8.0, uRoughness);
      float spec = pow(max(dot(n, h), 0.0), specPow) * mix(0.25, 0.95, uMetallic);
      vec3 col = base * (0.28 + 0.66 * ndl + 0.22 * fill) + vec3(spec);
      gl_FragColor = vec4(col, uAlpha);
    }
  `;
  function compile(t, s) {
    const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    return sh;
  }
  prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);

  ['aPos','aNrm'].forEach(k => uLoc[k] = gl.getAttribLocation(prog, k));
  ['uVP','uModeAmp','uModeNum','uModePhase','uColor','uLightDir','uMetallic','uRoughness','uClipAxis','uClipVal','uAlpha','uFieldMode','uScalar','uSelected']
    .forEach(k => uLoc[k] = gl.getUniformLocation(prog, k));

  rebuildAllMeshes();
  rebuildGrid();
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  return true;
}

function rebuildGrid() {
  const pts = [];
  for (let i=-600; i<=600; i+=100) {
    pts.push(i,-600,0, i,600,0, -600,i,0, 600,i,0);
  }
  gridVertCount = pts.length / 3;
  gridBuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pts), gl.STATIC_DRAW);
}

function rebuildPartMesh(p) {
  if (!gl) return;
  const vs = transformedVerts(p);
  const pos = new Float32Array(p.triangles.length * 9);
  const nrm = new Float32Array(p.triangles.length * 9);
  let k = 0;
  for (const t of p.triangles) {
    const a=vs[t[0]], b=vs[t[1]], c=vs[t[2]], n=triNormal(a,b,c);
    for (const v of [a,b,c]) {
      pos[k]=v[0]; pos[k+1]=v[1]; pos[k+2]=v[2];
      nrm[k]=n[0]; nrm[k+1]=n[1]; nrm[k+2]=n[2];
      k += 3;
    }
  }
  const existing = partMeshes[p.id];
  const pBuf = existing ? existing.pBuf : gl.createBuffer();
  const nBuf = existing ? existing.nBuf : gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, pBuf); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.DYNAMIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, nBuf); gl.bufferData(gl.ARRAY_BUFFER, nrm, gl.DYNAMIC_DRAW);
  partMeshes[p.id] = { pBuf, nBuf, count: p.triangles.length * 3 };
}
function rebuildAllMeshes() { PARTS.forEach(rebuildPartMesh); }

// ---------- Render Loop ----------
function resizeCanvases() {
  const rect = document.getElementById('stage').getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  glCanvas.width = Math.max(1, Math.floor(rect.width * dpr));
  glCanvas.height = Math.max(1, Math.floor(rect.height * dpr));
  hudCanvas.width = glCanvas.width;
  hudCanvas.height = glCanvas.height;
  hudCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (gl) gl.viewport(0, 0, glCanvas.width, glCanvas.height);
}

function drawCalloutPill(ctx, x, y, tx, ty, label, col) {
  ctx.save();
  ctx.strokeStyle = col || '#94a3b8';
  ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(tx, ty); ctx.stroke();
  ctx.fillStyle = col || '#f8fafc';
  ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI*2); ctx.fill();
  ctx.strokeStyle = '#06090f'; ctx.lineWidth = 1.5; ctx.stroke();

  ctx.font = '700 10.5px ui-monospace, Menlo, monospace';
  const tw = ctx.measureText(label).width;
  const bw = tw + 16, bh = 22;
  const bx = tx > x ? tx + 2 : tx - bw - 2;
  const by = ty - bh * 0.5;
  ctx.fillStyle = 'rgba(10,15,26,0.92)';
  ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 11); ctx.fill();
  ctx.strokeStyle = col || 'rgba(148,163,184,0.5)'; ctx.lineWidth = 1.2; ctx.stroke();
  ctx.fillStyle = '#f8fafc';
  ctx.fillText(label, bx + 8, by + 14.5);
  ctx.restore();
}

function drawLoadArrow(ctx, p0, p1, col) {
  ctx.save();
  ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 3.2;
  ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(p1.x, p1.y); ctx.stroke();
  const ang = Math.atan2(p1.y - p0.y, p1.x - p0.x);
  ctx.beginPath();
  ctx.moveTo(p1.x, p1.y);
  ctx.lineTo(p1.x - 10*Math.cos(ang-0.45), p1.y - 10*Math.sin(ang-0.45));
  ctx.lineTo(p1.x - 10*Math.cos(ang+0.45), p1.y - 10*Math.sin(ang+0.45));
  ctx.closePath(); ctx.fill();
  ctx.restore();
}

function renderFrame(now) {
  const dt = Math.min(0.05, (now - state.lastTime) * 0.001);
  state.lastTime = now;
  if (state.playing) state.phase += dt * 2.4;

  const st = computeLiveStats();
  const is2DOverlay = ['ga2d', 'stability', 'thermal2d', 'microsim'].includes(state.mode);
  overlay2d.classList.toggle('show', is2DOverlay);
  if (is2DOverlay) {
    render2DOverlay(st);
  } else if (gl) {
    const cam = getCamera();
    gl.clearColor(0.024, 0.035, 0.06, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.useProgram(prog);
    gl.uniformMatrix4fv(uLoc.uVP, false, cam.vp);
    gl.uniform3f(uLoc.uLightDir, 0.55, 0.45, 0.85);
    gl.uniform1f(uLoc.uModeAmp, state.mode === 'modal' ? 42.0 : (state.mode === 'envelope' ? state.waveAmp * 14.0 : 0.0));
    gl.uniform1f(uLoc.uModeNum, state.modalNum);
    gl.uniform1f(uLoc.uModePhase, state.phase);
    gl.uniform1i(uLoc.uClipAxis, state.clipAxis);
    gl.uniform1f(uLoc.uClipVal, state.clipFrac * 550.0 + (state.clipAxis === 2 ? 520.0 : 0.0));

    // Reference grid
    gl.uniform3f(uLoc.uColor, 0.16, 0.24, 0.36);
    gl.uniform1f(uLoc.uAlpha, 0.45);
    gl.uniform1i(uLoc.uFieldMode, 0);
    gl.uniform1f(uLoc.uSelected, 0.0);
    gl.uniform1f(uLoc.uModeAmp, 0.0);
    gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
    gl.vertexAttribPointer(uLoc.aPos, 3, gl.FLOAT, false, 0, 0);
    gl.enableVertexAttribArray(uLoc.aPos);
    gl.vertexAttribPointer(uLoc.aNrm, 3, gl.FLOAT, false, 0, 0);
    gl.enableVertexAttribArray(uLoc.aNrm);
    gl.drawArrays(gl.LINES, 0, gridVertCount);

    // Restore modal amp for solid parts
    gl.uniform1f(uLoc.uModeAmp, state.mode === 'modal' ? 44.0 : 0.0);

    for (const p of PARTS) {
      if (!state.layers[p.layer]) continue;
      if (state.mode === 'fea' && !['hip_yoke_L','thigh_tube_L'].includes(p.id)) continue;
      const pm = partMeshes[p.id]; if (!pm) continue;
      const rgb = hexToRgb(getOv(p.id).col || p.color_hex);
      const isInt = p.layer === 'interior';
      let alpha = 1.0, fMode = 0, scalar = 0.0;
      if (state.mode === 'energy') { alpha = isInt ? 0.96 : 0.16; }
      else if (state.mode === 'modal') { fMode = 1; alpha = isInt ? 0.2 : 0.92; }
      else if (state.mode === 'fea') { fMode = 2; scalar = Math.min(1.0, p.stress_mpa / Math.max(TWIN.component_fea.yield_mpa * 0.55, 1)); }
      else if (state.mode === 'field_bending') {
        if (state.fieldSub === 'bending') { fMode = 3; scalar = st.tMult * 0.55; }
        else if (state.fieldSub === 'pressure') { fMode = 4; scalar = Math.min(1, (p.contact_kpa || st.cuffKpa * 0.35) / 40.0); }
        else { fMode = 4; scalar = Math.min(1, st.hConv / 22.0); }
      }
      gl.uniform3f(uLoc.uColor, rgb[0], rgb[1], rgb[2]);
      gl.uniform1f(uLoc.uMetallic, ['actuator','bearing','frame'].includes(p.category) ? 0.78 : 0.12);
      gl.uniform1f(uLoc.uRoughness, ['bearing','actuator'].includes(p.category) ? 0.28 : 0.58);
      gl.uniform1f(uLoc.uAlpha, alpha);
      gl.uniform1i(uLoc.uFieldMode, fMode);
      gl.uniform1f(uLoc.uScalar, scalar);
      gl.uniform1f(uLoc.uSelected, (p.id === state.selectedId || state.pinnedPartIds.includes(p.id)) ? 1.0 : 0.0);

      gl.bindBuffer(gl.ARRAY_BUFFER, pm.pBuf);
      gl.vertexAttribPointer(uLoc.aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, pm.nBuf);
      gl.vertexAttribPointer(uLoc.aNrm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, pm.count);
    }
    render3DHudOverlay(cam, st);
  }
  requestAnimationFrame(renderFrame);
}

function render3DHudOverlay(cam, st) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = hudCanvas.width / dpr, h = hudCanvas.height / dpr;
  hudCtx.clearRect(0, 0, w, h);

  const hipZ = TWIN.anthropometry_m.hip_height_m * 1000;
  const kneeZ = (TWIN.anthropometry_m.ankle_height_m + TWIN.anthropometry_m.shank_length_m) * 1000;

  if (state.mode === 'energy') {
    const pins = [
      { pt:[-156, 0, hipZ+115], dx:-130, dy:-40, label:`Battery ${TWIN.energy_balance.battery_wh} Wh`, col:'#10b981' },
      { pt:[-110, -45, hipZ+44], dx:-140, dy:30, label:`Inverter/Cu Loss ${(st.netW*0.14).toFixed(1)} W`, col:'#f97316' },
      { pt:[-114, 56, hipZ+135], dx:110, dy:-50, label:`Avionics ${TWIN.energy_balance.avionics_w} W`, col:'#a855f7' },
      { pt:[0, 190, hipZ], dx:120, dy:15, label:`Regen Recovery ${st.regenW.toFixed(1)} W`, col:'#38bdf8' },
      { pt:[0, -190, kneeZ], dx:110, dy:45, label:`Net Power ${st.netW.toFixed(1)} W`, col:'#eab308' },
    ];
    pins.forEach(p => { const s=project3D(p.pt,cam); if(s) drawCalloutPill(hudCtx,s.x,s.y,s.x+p.dx,s.y+p.dy,p.label,p.col); });
  } else if (state.mode === 'modal') {
    const md = TWIN.modal.modes[state.modalNum - 1];
    md.node_fracs.forEach((f, i) => {
      const s = project3D([0, 195, f * hipZ], cam);
      if (s) drawCalloutPill(hudCtx, s.x, s.y, s.x + (i%2===0 ? -95 : 95), s.y - 20, `Node ${i+1} (${md.freq_hz} Hz)`, '#22d3ee');
    });
  } else if (state.mode === 'envelope') {
    const env = TWIN.terrain_envelope;
    const pPel = project3D([0, 0, hipZ + 120], cam);
    const pFt = project3D([90, 190, 40], cam);
    const pTr = project3D([-120, 0, hipZ + 190], cam);
    if (pPel) drawCalloutPill(hudCtx, pPel.x, pPel.y, pPel.x+100, pPel.y-35, `Pelvis ±${(env.pelvis_vertical_cm*state.waveAmp).toFixed(1)} cm`, '#38bdf8');
    if (pFt) drawCalloutPill(hudCtx, pFt.x, pFt.y, pFt.x+105, pFt.y-15, `Foot Clear ±${(env.foot_clearance_cm*state.waveAmp).toFixed(1)} cm`, '#10b981');
    if (pTr) drawCalloutPill(hudCtx, pTr.x, pTr.y, pTr.x-110, pTr.y-25, `Trunk Pitch ±${env.trunk_pitch_deg.toFixed(1)}°`, '#f59e0b');
  } else if (state.mode === 'fea') {
    const pYoke = project3D([0, 190, hipZ], cam);
    const pTop = project3D([0, 190, hipZ + 170], cam);
    const pTube = project3D([0, 190, kneeZ + 220], cam);
    const pLow = project3D([0, 190, kneeZ + 60], cam);
    if (pTop && pYoke) drawLoadArrow(hudCtx, pTop, pYoke, '#e879f9');
    if (pLow && pTube) drawLoadArrow(hudCtx, pLow, pTube, '#c084fc');
    if (pYoke) drawCalloutPill(hudCtx, pYoke.x, pYoke.y, pYoke.x+120, pYoke.y-60, `Hip QDD ${st.hipNm.toFixed(1)} N·m`, '#e879f9');
    if (pTube) drawCalloutPill(hudCtx, pTube.x, pTube.y, pTube.x-150, pTube.y-10, `Max ≈ ${st.vmMpa.toFixed(0)} MPa (필렛 응력↑)`, '#f59e0b');
  } else if (state.mode === 'field_bending') {
    const bp = TWIN.bending_moment_profiles[state.bendPhase];
    const pkZ = bp.peak_station_m * 1000;
    const pPk = project3D([0, 190, pkZ], cam);
    if (pPk) {
      const txt = state.fieldSub === 'bending' ? `Peak ${bp.peak_nm} N·m`
        : (state.fieldSub === 'pressure' ? `Cuff +${st.cuffKpa.toFixed(1)} kPa` : `h_conv ${st.hConv.toFixed(1)} W/m²·K`);
      drawCalloutPill(hudCtx, pPk.x, pPk.y, pPk.x+125, pPk.y-35, txt, '#f87171');
    }
  } else if (state.mode === 'gaitlab') {
    const pH = project3D([0, 0, hipZ+130], cam);
    if (pH) drawCalloutPill(hudCtx, pH.x, pH.y, pH.x+100, pH.y-40, `GRF ${st.grfN.toFixed(0)} N · Assist ${state.assistPct}%`, '#22d3ee');
  }

  // Measurements
  state.measures.forEach(m => {
    const a = project3D(m.a, cam), b = project3D(m.b, cam);
    if (!a || !b) return;
    hudCtx.strokeStyle = '#fbbf24'; hudCtx.lineWidth = 2;
    hudCtx.beginPath(); hudCtx.moveTo(a.x,a.y); hudCtx.lineTo(b.x,b.y); hudCtx.stroke();
    drawCalloutPill(hudCtx, (a.x+b.x)*0.5, (a.y+b.y)*0.5, (a.x+b.x)*0.5+40, (a.y+b.y)*0.5-30, `${m.mm.toFixed(1)} mm`, '#fbbf24');
  });

  // Freehand Circle-Lasso Change Overlay
  if (state.lassoPts.length > 1) {
    hudCtx.save();
    hudCtx.strokeStyle = '#c084fc'; hudCtx.fillStyle = 'rgba(192,132,252,0.16)'; hudCtx.lineWidth = 2.2;
    hudCtx.setLineDash([6,4]);
    hudCtx.beginPath();
    state.lassoPts.forEach((pt,i) => i===0 ? hudCtx.moveTo(pt.x,pt.y) : hudCtx.lineTo(pt.x,pt.y));
    hudCtx.closePath(); hudCtx.fill(); hudCtx.stroke();
    hudCtx.restore();
  }
}

// ---------- 2D Overlay Modes (GA-01/02, Stability 6/6, Thermal 20x, QDD/Sole Micro-Sim) ----------
function render2DOverlay(st) {
  if (state.mode === 'ga2d') {
    if (overlay2d.dataset.key !== 'ga_' + state.gaSheet) {
      overlay2d.dataset.key = 'ga_' + state.gaSheet;
      const b64 = state.gaSheet === 1 ? GA1_B64 : GA2_B64;
      overlay2d.innerHTML = `<div class="ga-sheet-wrap"><img src="data:image/svg+xml;base64,${b64}" alt="GA Sheet"/></div>`;
    }
    return;
  }
  const key = state.mode;
  if (overlay2d.dataset.key !== key) {
    overlay2d.dataset.key = key;
    overlay2d.innerHTML = `<div class="canvas2d-box"><canvas id="c2d" width="940" height="500" style="width:100%;height:auto;display:block;"></canvas></div>`;
  }
  const c = document.getElementById('c2d'); if (!c) return;
  const ctx = c.getContext('2d');
  ctx.clearRect(0,0,940,500);

  if (state.mode === 'stability') {
    // Live GZ/ZMP Stability Diagram (Photo 5 style)
    ctx.fillStyle = '#07111e'; ctx.fillRect(0,0,940,500);
    const cx = 310, gy = 390;
    ctx.fillStyle = 'rgba(14,116,144,0.32)'; ctx.fillRect(40, gy, 540, 80);
    ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(40,gy); ctx.lineTo(580,gy); ctx.stroke();
    // Support polygon
    const hw = 105;
    ctx.fillStyle = 'rgba(16,185,129,0.22)'; ctx.fillRect(cx-hw, gy-10, hw*2, 16);
    // Leaning Exoskeleton cross-section
    ctx.save(); ctx.translate(cx, gy-12); ctx.rotate(state.leanDeg * Math.PI / 180);
    ctx.fillStyle = '#cbd5e1'; ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.roundRect(-78, -220, 156, 210, 18); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#0f172a'; ctx.fillRect(-52, -195, 104, 155);
    ctx.fillStyle = '#ef4444'; ctx.beginPath(); ctx.arc(0, -135, 9, 0, Math.PI*2); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.font = 'bold 12px monospace'; ctx.fillText('G (CoM)', 14, -131);
    ctx.restore();
    // ZMP & restoring arm
    const zmpX = cx + Math.sin(state.leanDeg * Math.PI / 180) * 135;
    ctx.fillStyle = '#22d3ee'; ctx.beginPath(); ctx.arc(zmpX, gy-2, 8, 0, Math.PI*2); ctx.fill();
    ctx.strokeStyle = '#f59e0b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(cx, gy-2); ctx.lineTo(zmpX, gy-2); ctx.stroke();
    ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 13px monospace';
    ctx.fillText(`ZMP Margin: ${st.zmpMargin.toFixed(1)} mm`, 52, 46);
    // Right: GZ-equivalent restoring curve
    ctx.strokeStyle = '#334155'; ctx.strokeRect(610, 60, 300, 320);
    ctx.strokeStyle = '#22d3ee'; ctx.lineWidth = 2.5; ctx.beginPath();
    TWIN.stability.gz_curve.forEach((pt, i) => {
      const px = 625 + (pt.lean_deg/25)*270;
      const py = 350 - Math.max(0, pt.restoring_arm_mm/140)*250;
      if (i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
    });
    ctx.stroke();
    ctx.fillStyle = '#94a3b8'; ctx.font = 'bold 11px monospace'; ctx.fillText('Restoring Arm (mm) vs Lean (°)', 630, 44);
  } else if (state.mode === 'thermal2d') {
    // 2D Heat Conduction Contour + 20x Enlarged Wall-Stack Inset (Photo 8 style)
    const th = TWIN.thermal_2d_section;
    const rows = th.grid_rows, cols = th.grid_cols;
    const scaleT = t => {
      const u = Math.max(0, Math.min(1, (t - state.ambientC) / Math.max(st.tMos - state.ambientC, 15)));
      const r = Math.floor(255 * Math.min(1, Math.max(0, 1.5 - Math.abs(4*u - 3))));
      const g = Math.floor(255 * Math.min(1, Math.max(0, 1.5 - Math.abs(4*u - 2))));
      const b = Math.floor(255 * Math.min(1, Math.max(0, 1.5 - Math.abs(4*u - 1))));
      return `rgb(${r},${g},${b})`;
    };
    const gw = 460, gh = 320, gx = 40, gy = 70;
    for (let r=0;r<rows;r++) for (let col=0;col<cols;col++) {
      const base = th.temp_grid[r][col] - th.ambient_c + state.ambientC;
      ctx.fillStyle = scaleT(base);
      ctx.fillRect(gx + col*(gw/cols), gy + r*(gh/rows), gw/cols + 1, gh/rows + 1);
    }
    ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 2; ctx.strokeRect(gx, gy, gw, gh);
    ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 13px monospace';
    ctx.fillText(state.thermalView === 'whole' ? '2D Cross-Section Heat Conduction' : 'Housing & Skin Focus (<= 41°C IEC 60601-1)', gx, 48);
    // 20x Enlarged Wall-Stack Inset
    ctx.strokeStyle = '#22d3ee'; ctx.lineWidth = 2; ctx.strokeRect(540, 70, 360, 320);
    ctx.fillStyle = '#22d3ee'; ctx.font = 'bold 12px monospace'; ctx.fillText('ENLARGED 20× WALL-STACK INSULATION', 555, 52);
    let yCur = 90;
    th.wall_stack_layers.forEach(ly => {
      const h = 44;
      ctx.fillStyle = ly.color; ctx.fillRect(560, yCur, 105, h-6);
      ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 11px monospace';
      const tv = ly.temp_c - th.ambient_c + state.ambientC;
      ctx.fillText(`${ly.name}`, 678, yCur + 15);
      ctx.fillStyle = '#cbd5e1'; ctx.fillText(`${ly.thickness_mm} mm · ${tv.toFixed(1)} °C`, 678, yCur + 30);
      yCur += h;
    });
    // Legend
    ctx.fillStyle = st.tSkin > 41 ? '#fca5a5' : '#6ee7b7';
    ctx.font = 'bold 13px monospace';
    ctx.fillText(`Skin Contact: ${st.tSkin.toFixed(1)} °C  (IEC Limit 41.0 °C)`, 40, 435);
    ctx.fillStyle = '#cbd5e1';
    ctx.fillText(`MOSFET Tj: ${st.tMos.toFixed(1)} °C · Cells > 41°C: ${th.skin_exceed_pct}%`, 40, 460);
  } else if (state.mode === 'microsim') {
    // QDD Planetary Gear Mesh + Foot Sole 3-Zone Shock Wave (Photo 9 style)
    const qm = TWIN.qdd_sole_microsim;
    // Left: Planetary gears
    const gcx = 230, gcy = 240;
    ctx.fillStyle = '#0f172a'; ctx.fillRect(30, 50, 400, 390);
    ctx.strokeStyle = '#334155'; ctx.strokeRect(30, 50, 400, 390);
    ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 12px monospace'; ctx.fillText(`QDD ${qm.gear_ratio}:1 Planetary (${qm.gear_mesh_hz} Hz)`, 48, 76);
    ctx.strokeStyle = '#94a3b8'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(gcx, gcy, 118, 0, Math.PI*2); ctx.stroke();
    const rot = state.phase * (state.microTest === 'resonant' ? 2.4 : 1.0);
    ctx.fillStyle = '#facc15'; ctx.beginPath(); ctx.arc(gcx, gcy, 28, 0, Math.PI*2); ctx.fill();
    for (let i=0;i<3;i++) {
      const ang = rot + i * Math.PI * 2 / 3;
      const px = gcx + Math.cos(ang)*72, py = gcy + Math.sin(ang)*72;
      ctx.fillStyle = '#38bdf8'; ctx.beginPath(); ctx.arc(px, py, 34, 0, Math.PI*2); ctx.fill();
      ctx.fillStyle = '#0f172a'; ctx.beginPath(); ctx.arc(px, py, 9, 0, Math.PI*2); ctx.fill();
    }
    // Right: Foot Sole 3-Zone Pressure Wave
    ctx.fillStyle = '#0f172a'; ctx.fillRect(460, 50, 450, 390);
    ctx.strokeStyle = '#334155'; ctx.strokeRect(460, 50, 450, 390);
    ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 12px monospace'; ctx.fillText('Foot Sole 3-Zone Heel-Strike Shock Wave', 480, 76);
    const wave = Math.sin(state.phase * 2.0 * state.cadenceHz);
    const zones = [
      ['HEEL', qm.heel_pressure_kpa * (0.55 + 0.45*Math.max(0, wave)), '#ef4444', 520],
      ['MIDFOOT', qm.midfoot_pressure_kpa * (0.7 + 0.3*Math.abs(wave)), '#f59e0b', 640],
      ['FOREFOOT', qm.forefoot_pressure_kpa * (0.55 + 0.45*Math.max(0, -wave)), '#22d3ee', 760],
    ];
    zones.forEach(([lbl, val, col, x]) => {
      const bh = Math.min(260, val * 1.15);
      ctx.fillStyle = col; ctx.fillRect(x, 380 - bh, 80, bh);
      ctx.fillStyle = '#f8fafc'; ctx.font = 'bold 11px monospace';
      ctx.fillText(lbl, x+10, 405);
      ctx.fillText(`${val.toFixed(0)} kPa`, x+6, 370 - bh);
    });
  }
}

// ---------- Mode Switching & Bottom Sheet Builder ----------
function updateBottomSheet() {
  const st = computeLiveStats();
  const showSheet = ['gaitlab','stability','modal','energy','thermal2d','microsim','envelope','fea','field_bending','ga2d'].includes(state.mode);
  bottomSheet.classList.toggle('show', showSheet);
  if (!showSheet) return;

  if (state.mode === 'ga2d') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">2D GA Drawings (Black-on-White CAD)</span>
      <div class="chip-row"><button class="chip ${state.gaSheet===1?'active':''}" onclick="state.gaSheet=1;updateBottomSheet()">GA-01 Profile/Section</button>
      <button class="chip ${state.gaSheet===2?'active':''}" onclick="state.gaSheet=2;updateBottomSheet()">GA-02 Plan/QDD/Sole</button></div></div>`;
  } else if (state.mode === 'gaitlab') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">${state.speedMs.toFixed(2)} m/s · GRF ${st.grfN.toFixed(0)} N</span><span class="sub">Gait Lab Demo (${state.estToggle?'추정값 ON':'Raw'})</span></div>
      <div class="sheet-controls">
        <div class="ctrl-item">Speed <b>${state.speedMs.toFixed(2)} m/s</b><input type="range" min="0.2" max="1.6" step="0.05" value="${state.speedMs}" oninput="state.speedMs=+this.value;updateBottomSheet()"/></div>
        <div class="ctrl-item">Assist <b>${state.assistPct}%</b><input type="range" min="0" max="100" value="${state.assistPct}" oninput="state.assistPct=+this.value;updateBottomSheet()"/></div>
        <div class="chip-row">${['flat_walk','stair_ascent','ramp_12deg'].map(t=>`<button class="chip ${state.terrain===t?'active':''}" onclick="state.terrain='${t}';updateBottomSheet()">${t}</button>`).join('')}
          <button class="chip ${state.estToggle?'active':''}" onclick="state.estToggle=!state.estToggle;updateBottomSheet()">추정값</button></div>
      </div>`;
  } else if (state.mode === 'stability') {
    const passAll = TWIN.stability.criteria.map((c,i) => {
      const ok = i === 0 ? st.zmpMargin >= 12 : (i === 5 ? st.tSkin <= 41 : c.pass);
      return `<div class="crit-item ${ok?'':'fail'}"><span>${c.name}</span><b>${ok?'PASS':'WARN'}</b></div>`;
    }).join('');
    const okCnt = TWIN.stability.criteria.filter((c,i)=> i===0 ? st.zmpMargin>=12 : (i===5 ? st.tSkin<=41 : c.pass)).length;
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">Meets ${okCnt} of 6 criteria</span><span class="sub">ZMP Margin ${st.zmpMargin.toFixed(1)} mm</span></div>
      <div class="crit-grid">${passAll}</div>
      <div class="sheet-controls">
        <div class="ctrl-item">Lean/Heel Angle <b>${state.leanDeg}°</b><input type="range" min="0" max="25" value="${state.leanDeg}" oninput="state.leanDeg=+this.value;updateBottomSheet()"/></div>
        <div class="ctrl-item">Patient Mass <b>${state.patientMass} kg</b><input type="range" min="40" max="130" value="${state.patientMass}" oninput="state.patientMass=+this.value;updateBottomSheet()"/></div>
      </div>`;
  } else if (state.mode === 'modal') {
    const md = TWIN.modal.modes[state.modalNum - 1];
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">${md.label}: ${md.freq_hz} Hz</span><span class="sub">Real period ${md.period_ms} ms · Sep ${TWIN.modal.harmonic_separation_ratio}×</span></div>
      <div class="cbar"><div class="marker" style="left:${state.modalNum*28}%"></div></div>
      <div class="sheet-controls">
        <div class="chip-row">${[1,2,3].map(n=>`<button class="chip ${state.modalNum===n?'active':''}" onclick="state.modalNum=${n};updateBottomSheet()">${n}-node</button>`).join('')}
        <button class="chip" onclick="state.playing=!state.playing;updateBottomSheet()">${state.playing?'Pause':'Play'}</button></div>
      </div>`;
  } else if (state.mode === 'energy') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">Net ${st.netW.toFixed(1)} W · Runtime ${st.runtimeH.toFixed(2)} h</span><span class="sub">${TWIN.energy_balance.battery_spec}</span></div>
      <div class="kpi-strip"><span>Regen <b>-${st.regenW.toFixed(1)} W</b></span><span>Avionics <b>${TWIN.energy_balance.avionics_w} W</b></span><span>Bus <b>${TWIN.energy_balance.bus_v} V</b></span></div>
      <div class="ctrl-item">Walking Speed <b>${state.speedMs.toFixed(2)} m/s</b><input type="range" min="0.2" max="1.6" step="0.05" value="${state.speedMs}" oninput="state.speedMs=+this.value;updateBottomSheet()"/></div>`;
  } else if (state.mode === 'thermal2d') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">Skin ${st.tSkin.toFixed(1)} °C / 41.0 °C</span><span class="sub">MOSFET Tj ${st.tMos.toFixed(1)} °C · 20× Stack</span></div>
      <div class="sheet-controls">
        <div class="chip-row"><button class="chip ${state.thermalView==='whole'?'active':''}" onclick="state.thermalView='whole';updateBottomSheet()">Whole section</button>
        <button class="chip ${state.thermalView==='skin'?'active':''}" onclick="state.thermalView='skin';updateBottomSheet()">Housing &amp; Skin</button></div>
        <div class="ctrl-item">Ambient <b>${state.ambientC}°C</b><input type="range" min="10" max="40" value="${state.ambientC}" oninput="state.ambientC=+this.value;updateBottomSheet()"/></div>
      </div>`;
  } else if (state.mode === 'microsim') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">QDD &amp; Sole Micro-Sim</span><span class="sub">Shock period ${TWIN.qdd_sole_microsim.shock_period_s} s</span></div>
      <div class="sheet-controls">
        <div class="chip-row"><button class="chip ${state.microTest==='resonant'?'active':''}" onclick="state.microTest='resonant';updateBottomSheet()">Resonant Test</button>
        <button class="chip ${state.microTest==='shock'?'active':''}" onclick="state.microTest='shock';updateBottomSheet()">Shock Test</button>
        <button class="chip" onclick="state.playing=!state.playing;updateBottomSheet()">${state.playing?'Stop':'Play'}</button></div>
        <div class="ctrl-item">Cadence <b>${state.cadenceHz.toFixed(2)} Hz</b><input type="range" min="0.4" max="1.8" step="0.05" value="${state.cadenceHz}" oninput="state.cadenceHz=+this.value;updateBottomSheet()"/></div>
      </div>`;
  } else if (state.mode === 'envelope') {
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">Motion Envelope · Stride ${TWIN.terrain_envelope.stride_period_s} s</span><span class="sub">Pitch ±${TWIN.terrain_envelope.trunk_pitch_deg}°</span></div>
      <div class="ctrl-item">Terrain Wave / Slope Scale <b>${state.waveAmp.toFixed(2)}×</b><input type="range" min="0.2" max="2.0" step="0.05" value="${state.waveAmp}" oninput="state.waveAmp=+this.value;updateBottomSheet()"/></div>`;
  } else if (state.mode === 'fea') {
    const pct = Math.max(5, Math.min(95, (st.vmMpa / TWIN.component_fea.yield_mpa) * 100));
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">안전율 ≈ ${st.sfStatic.toFixed(2)}</span><span class="sub">Max ≈ ${st.vmMpa.toFixed(0)} MPa / Yield ${TWIN.component_fea.yield_mpa} MPa</span></div>
      <div class="cbar"><div class="marker" style="left:${pct}%"></div></div>
      <div class="ctrl-item">Torque Load Scale <b>${state.torqueLoadPct}%</b><input type="range" min="30" max="180" value="${state.torqueLoadPct}" oninput="state.torqueLoadPct=+this.value;updateBottomSheet()"/></div>`;
  } else if (state.mode === 'field_bending') {
    const bp = TWIN.bending_moment_profiles[state.bendPhase];
    bottomSheet.innerHTML = `<div class="sheet-hdr"><span class="big">Peak ${bp.peak_nm} N·m @ ${(bp.peak_station_m*1000).toFixed(0)} mm</span><span class="sub">Cuff +${st.cuffKpa.toFixed(1)} kPa · h=${st.hConv.toFixed(1)} W/m²·K</span></div>
      <div class="cbar div"><div class="marker" style="left:72%"></div></div>
      <div class="sheet-controls">
        <div class="chip-row">${['bending','pressure','airflow'].map(s=>`<button class="chip ${state.fieldSub===s?'active':''}" onclick="state.fieldSub='${s}';updateBottomSheet()">${s}</button>`).join('')}</div>
        <div class="chip-row">${['heel_strike','push_off','stair_ascent','sit_to_stand'].map(p=>`<button class="chip ${state.bendPhase===p?'active':''}" onclick="state.bendPhase='${p}';updateBottomSheet()">${p}</button>`).join('')}</div>
      </div>`;
  }
}

function setMode(m) {
  state.mode = m;
  document.querySelectorAll('.mode-btn[data-mode]').forEach(b => b.classList.toggle('active', b.dataset.mode === m));
  const banner = {
    structure: '<strong>1. 3D Structure &amp; Outfitting</strong> — Multi-layer watertight exoskeleton (Structure / Outfitting / Interior / Cuffs).',
    cutaway: '<strong>2. Interior Cutaway</strong> — GPU X/Y/Z section clipping with amber cut wall. Use <b>보기 / 측정 / 변경</b> below.',
    ga2d: '<strong>3. 2D GA Drawings</strong> — Crisp black-on-white vector CAD plates (CONCEPT — NOT FOR CONSTRUCTION).',
    gaitlab: '<strong>4. Gait Lab Demo</strong> — Tune walking speed, assist gain, and terrain conditions.',
    stability: '<strong>5. Stability 6/6</strong> — Live ZMP / CoM / GZ-equivalent restoring torque diagram.',
    modal: '<strong>6. 3D Modal Vibration</strong> — Real-time vertex-deformed 1/2/3-node bending modes with floating Node pins.',
    energy: '<strong>7. X-Ray Energy Balance</strong> — Semi-transparent shell revealing internal Battery, FOC, Regen &amp; Avionics pins.',
    thermal2d: '<strong>8. 2D Thermal Section</strong> — Coupled radial conduction + 20× enlarged wall-stack vs IEC 60601-1 (41°C).',
    microsim: '<strong>9. QDD &amp; Sole Micro-Sim</strong> — Planetary gear mesh + 3-zone heel-strike pressure wave.',
    envelope: '<strong>10. Terrain Motion Envelope</strong> — Pelvis excursion, foot clearance &amp; trunk pitch.',
    fea: '<strong>11. Component FEA</strong> — Isolated hip_yoke_L + thigh_tube_L stress check (verify in CalculiX!).',
    field_bending: '<strong>12. Pressure / Flow &amp; Bending</strong> — Cuff kPa, convective airflow &amp; axial bending moment profiles.',
  }[m] || '';
  methodBanner.innerHTML = banner;

  if (m === 'cutaway') {
    state.clipAxis = 1; state.clipFrac = 0.08;
    document.getElementById('clipSlider').value = 8;
  } else {
    state.clipAxis = -1;
  }
  updateBottomSheet();
}

// ---------- Parts Tree & Numeric Editor ----------
function renderPartsTree() {
  document.getElementById('partCountLbl').textContent = PARTS.length;
  const list = document.getElementById('partsList');
  list.innerHTML = PARTS.map(p =>
    `<div class="part-row ${state.selectedId===p.id?'sel':''}" data-pid="${p.id}">
      <span style="display:flex;align-items:center;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
        <span class="swatch" style="background:${getOv(p.id).col||p.color_hex}"></span>${p.id}
      </span>
      <span style="color:#64748b;font-size:9.5px;">${p.layer}</span>
    </div>`
  ).join('');
  list.querySelectorAll('.part-row').forEach(row => {
    row.onclick = () => selectPart(row.dataset.pid);
  });
}
function selectPart(id) {
  state.selectedId = id;
  const p = PARTS.find(x => x.id === id);
  if (!p) return;
  const ov = getOv(id);
  document.getElementById('selName').textContent = `${p.id} (${p.material})`;
  document.getElementById('edSX').value = Math.round(ov.sx * 100);
  document.getElementById('edSY').value = Math.round(ov.sy * 100);
  document.getElementById('edSZ').value = Math.round(ov.sz * 100);
  document.getElementById('edDX').value = ov.dx;
  document.getElementById('edDY').value = ov.dy;
  document.getElementById('edDZ').value = ov.dz;
  document.getElementById('edCol').value = ov.col || p.color_hex;
  renderPartsTree();
}
function applyEditor() {
  if (!state.selectedId) return;
  const ov = getOv(state.selectedId);
  ov.sx = Math.max(0.2, (+document.getElementById('edSX').value || 100) / 100);
  ov.sy = Math.max(0.2, (+document.getElementById('edSY').value || 100) / 100);
  ov.sz = Math.max(0.2, (+document.getElementById('edSZ').value || 100) / 100);
  ov.dx = +document.getElementById('edDX').value || 0;
  ov.dy = +document.getElementById('edDY').value || 0;
  ov.dz = +document.getElementById('edDZ').value || 0;
  ov.col = document.getElementById('edCol').value;
  const p = PARTS.find(x => x.id === state.selectedId);
  if (p) rebuildPartMesh(p);
  renderPartsTree();
}
['edSX','edSY','edSZ','edDX','edDY','edDZ','edCol'].forEach(id => {
  document.getElementById(id).addEventListener('input', applyEditor);
});
document.getElementById('edReset').onclick = () => {
  if (!state.selectedId) return;
  delete state.overrides[state.selectedId];
  const p = PARTS.find(x => x.id === state.selectedId);
  if (p) rebuildPartMesh(p);
  selectPart(state.selectedId);
};

// ---------- Pure-JS Zero-Dependency Exporters ----------
function dlBlob(name, data, mime) {
  const blob = data instanceof Blob ? data : new Blob([data], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 600);
}
function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i=0;i<bytes.length;i++) { c ^= bytes[i]; for (let k=0;k<8;k++) c = (c>>>1) ^ (0xEDB88320 & -(c&1)); }
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function zipStore(files) {
  const enc = new TextEncoder(), chunks = [], central = []; let off = 0;
  for (const [fn, content] of files) {
    const nb = enc.encode(fn), db = typeof content === 'string' ? enc.encode(content) : content;
    const crc = crc32(db);
    const lh = new Uint8Array(30 + nb.length); const lv = new DataView(lh.buffer);
    lv.setUint32(0,0x04034b50,true); lv.setUint16(4,20,true); lv.setUint32(14,crc,true);
    lv.setUint32(18,db.length,true); lv.setUint32(22,db.length,true); lv.setUint16(26,nb.length,true);
    lh.set(nb,30); chunks.push(lh, db);
    const ch = new Uint8Array(46 + nb.length); const cv = new DataView(ch.buffer);
    cv.setUint32(0,0x02014b50,true); cv.setUint16(4,20,true); cv.setUint16(6,20,true);
    cv.setUint32(16,crc,true); cv.setUint32(20,db.length,true); cv.setUint32(24,db.length,true);
    cv.setUint16(28,nb.length,true); cv.setUint32(42,off,true);
    ch.set(nb,46); central.push(ch); off += lh.length + db.length;
  }
  const cSize = central.reduce((s,b)=>s+b.length,0);
  const end = new Uint8Array(22); const ev = new DataView(end.buffer);
  ev.setUint32(0,0x06054b50,true); ev.setUint16(8,files.length,true); ev.setUint16(10,files.length,true);
  ev.setUint32(12,cSize,true); ev.setUint32(16,off,true);
  return new Blob([...chunks, ...central, end], { type: 'model/3mf' });
}
function liveStl() {
  const tris = [];
  PARTS.forEach(p => { const vs = transformedVerts(p); p.triangles.forEach(t => tris.push([vs[t[0]],vs[t[1]],vs[t[2]]])); });
  const buf = new ArrayBuffer(84 + 50 * tris.length); const dv = new DataView(buf);
  dv.setUint32(80, tris.length, true); let off = 84;
  tris.forEach(([a,b,c]) => {
    const n = triNormal(a,b,c);
    [n,a,b,c].forEach(v => { dv.setFloat32(off,v[0],true); dv.setFloat32(off+4,v[1],true); dv.setFloat32(off+8,v[2],true); off+=12; });
    dv.setUint16(off,0,true); off+=2;
  });
  return buf;
}
function live3mf() {
  const mats = PARTS.map(p => `<base name="${p.id}" displaycolor="${(getOv(p.id).col||p.color_hex).toUpperCase()}FF"/>`).join('');
  const objs = PARTS.map((p,i) => {
    const vs = transformedVerts(p).map(v => `<vertex x="${v[0].toFixed(2)}" y="${v[1].toFixed(2)}" z="${v[2].toFixed(2)}"/>`).join('');
    const ts = p.triangles.map(t => `<triangle v1="${t[0]}" v2="${t[1]}" v3="${t[2]}"/>`).join('');
    return `<object id="${i+2}" name="${p.id}" type="model" pid="1" pindex="${i}"><mesh><vertices>${vs}</vertices><triangles>${ts}</triangles></mesh></object>`;
  }).join('');
  const items = PARTS.map((_,i) => `<item objectid="${i+2}"/>`).join('');
  const model = `<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1">${mats}</basematerials>${objs}</resources><build>${items}</build></model>`;
  const ct = `<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>`;
  const rels = `<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>`;
  return zipStore([['[Content_Types].xml',ct],['_rels/.rels',rels],['3D/3dmodel.model',model]]);
}
function liveStep() {
  const ent = []; let id = 1; const add = s => { const c = id++; ent.push(`#${c}=${s};`); return c; };
  const ul = add('(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))');
  const ua = add('(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))');
  const us = add('(NAMED_UNIT(*)SOLID_ANGLE_UNIT()SI_UNIT($,.STERADIAN.))');
  const unc = add(`UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-03),#${ul},'MM','mm')`);
  const ctx = add(`(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#${unc}))GLOBAL_UNIT_ASSIGNED_CONTEXT((#${ul},#${ua},#${us}))REPRESENTATION_CONTEXT('C','3D'))`);
  const breps = PARTS.map(p => {
    const vs = transformedVerts(p).map(v => add(`CARTESIAN_POINT('',(${v[0].toFixed(2)},${v[1].toFixed(2)},${v[2].toFixed(2)}))`));
    const vps = vs.map(v => add(`VERTEX_POINT('',#${v})`));
    const fs = p.triangles.map(t => add(`FACE_SURFACE('',(#${add(`FACE_OUTER_BOUND('',#${add(`POLY_LOOP('',(#${vs[t[0]]},#${vs[t[1]]},#${vs[t[2]]}))`)},.T.)`)}),#${vps[t[0]]},.T.)`));
    return add(`FACETED_BREP('${p.id}',#${add(`CLOSED_SHELL('${p.id}',(${fs.map(f=>'#'+f).join(',')}))`)})`);
  });
  add(`SHAPE_REPRESENTATION('GaitExo',(${breps.map(b=>'#'+b).join(',')}),#${ctx})`);
  return `ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('GaitExo Live STEP'),'2;1');\nFILE_NAME('live.step','2026-12-26',(''),(''),'','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\nENDSEC;\nDATA;\n${ent.join('\n')}\nENDSEC;\nEND-ISO-10303-21;\n`;
}
function liveGlb() {
  const binParts = [], bvs = [], accs = [], mats = [], meshes = [], nodes = []; let binLen = 0;
  PARTS.forEach((p, i) => {
    const vs = transformedVerts(p);
    const pos = new Float32Array(p.triangles.length*9), nrm = new Float32Array(p.triangles.length*9), idx = new Uint32Array(p.triangles.length*3);
    let k=0, vi=0, mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
    p.triangles.forEach(t => {
      const a=[vs[t[0]][0]*0.001,vs[t[0]][2]*0.001,-vs[t[0]][1]*0.001];
      const b=[vs[t[1]][0]*0.001,vs[t[1]][2]*0.001,-vs[t[1]][1]*0.001];
      const c=[vs[t[2]][0]*0.001,vs[t[2]][2]*0.001,-vs[t[2]][1]*0.001];
      const n = triNormal(a,b,c);
      [a,b,c].forEach(v => {
        pos[k]=v[0]; pos[k+1]=v[1]; pos[k+2]=v[2]; nrm[k]=n[0]; nrm[k+1]=n[1]; nrm[k+2]=n[2]; idx[vi]=vi;
        if(v[0]<mn[0]) mn[0]=v[0]; if(v[1]<mn[1]) mn[1]=v[1]; if(v[2]<mn[2]) mn[2]=v[2];
        if(v[0]>mx[0]) mx[0]=v[0]; if(v[1]>mx[1]) mx[1]=v[1]; if(v[2]>mx[2]) mx[2]=v[2];
        k+=3; vi++;
      });
    });
    const pushBV = (arr, tgt) => { const b = new Uint8Array(arr.buffer); const bi = bvs.length; bvs.push({buffer:0,byteOffset:binLen,byteLength:b.length,target:tgt}); binParts.push(b); binLen+=b.length; return bi; };
    const bp = pushBV(pos,34962), bn = pushBV(nrm,34962), bi = pushBV(idx,34963);
    const ap = accs.length; accs.push({bufferView:bp,componentType:5126,count:vi,type:'VEC3',min:mn,max:mx});
    const an = accs.length; accs.push({bufferView:bn,componentType:5126,count:vi,type:'VEC3'});
    const ai = accs.length; accs.push({bufferView:bi,componentType:5125,count:vi,type:'SCALAR'});
    const rgb = hexToRgb(getOv(p.id).col || p.color_hex);
    mats.push({name:p.id,pbrMetallicRoughness:{baseColorFactor:[...rgb,1],metallicFactor:0.45,roughnessFactor:0.48}});
    meshes.push({name:p.id,primitives:[{attributes:{POSITION:ap,NORMAL:an},indices:ai,material:i}]});
    nodes.push({name:p.id,mesh:i});
  });
  const gltf = JSON.stringify({asset:{version:'2.0'},scene:0,scenes:[{nodes:nodes.map((_,i)=>i)}],nodes,meshes,materials,accessors:accs,bufferViews:bvs,buffers:[{byteLength:binLen}]});
  const enc = new TextEncoder(); const jb = enc.encode(gltf); const jPad = (4 - jb.length % 4) % 4;
  const jb2 = new Uint8Array(jb.length + jPad); jb2.set(jb); jb2.fill(0x20, jb.length);
  const total = 12 + 8 + jb2.length + 8 + binLen;
  const out = new Uint8Array(total); const dv = new DataView(out.buffer);
  dv.setUint32(0,0x46546C67,true); dv.setUint32(4,2,true); dv.setUint32(8,total,true);
  dv.setUint32(12,jb2.length,true); dv.setUint32(16,0x4E4F534A,true); out.set(jb2,20);
  const bo = 20 + jb2.length; dv.setUint32(bo,binLen,true); dv.setUint32(bo+4,0x004E4942,true);
  let p = bo + 8; binParts.forEach(bp => { out.set(bp,p); p += bp.length; });
  return new Blob([out], { type: 'model/gltf-binary' });
}
function liveObj() {
  const lines = ['# GaitExo 3D Engineering Builds OBJ (mm, Z-up)']; let off = 1;
  PARTS.forEach(pt => {
    const vs = transformedVerts(pt); lines.push(`o ${pt.id}`);
    vs.forEach(v => lines.push(`v ${v[0].toFixed(2)} ${v[1].toFixed(2)} ${v[2].toFixed(2)}`));
    pt.triangles.forEach(t => lines.push(`f ${t[0]+off} ${t[1]+off} ${t[2]+off}`));
    off += vs.length;
  });
  return lines.join('\n');
}
function b64ToText(b64) {
  return decodeURIComponent(escape(atob(b64)));
}

// ---------- Wire Events ----------
document.querySelectorAll('.mode-btn[data-mode]').forEach(b => b.onclick = () => setMode(b.dataset.mode));
document.getElementById('togglePartsBtn').onclick = () => document.getElementById('leftDrawer').classList.toggle('open');
document.getElementById('toggleBuildBtn').onclick = () => document.getElementById('buildDrawer').classList.toggle('open');
document.getElementById('resetViewBtn').onclick = () => {
  state.yaw = 0.68; state.pitch = 0.30; state.dist = 1750; state.panX = 0; state.panY = -500;
  state.measures = []; state.measureStart = null; state.pinnedPartIds = []; state.lassoPts = [];
};
document.querySelectorAll('.pill-btn[data-tool]').forEach(b => b.onclick = () => {
  state.tool = b.dataset.tool;
  document.querySelectorAll('.pill-btn[data-tool]').forEach(x => x.classList.toggle('active', x.dataset.tool === state.tool));
  document.getElementById('changeBox').classList.toggle('show', state.tool === 'change');
});
document.querySelectorAll('.chip[data-layer]').forEach(b => b.onclick = () => {
  const l = b.dataset.layer; state.layers[l] = !state.layers[l]; b.classList.toggle('active', state.layers[l]);
});
document.querySelectorAll('.chip[data-clip]').forEach(b => b.onclick = () => {
  state.clipAxis = +b.dataset.clip;
  document.querySelectorAll('.chip[data-clip]').forEach(x => x.classList.toggle('active', +x.dataset.clip === state.clipAxis));
});
document.getElementById('explodeSlider').oninput = e => {
  state.explode = e.target.value / 100; document.getElementById('explodeLbl').textContent = e.target.value + '%';
  rebuildAllMeshes();
};
document.getElementById('clipSlider').oninput = e => {
  state.clipFrac = e.target.value / 100; document.getElementById('clipLbl').textContent = Math.round((+e.target.value + 100)/2) + '%';
};
document.getElementById('closeChangeBtn').onclick = () => document.getElementById('changeBox').classList.remove('show');
document.getElementById('copyChangeBtn').onclick = () => {
  const txt = `[Change Request | ${TWIN.profile}]\nParts: ${state.pinnedPartIds.join(', ') || 'none'}\nEdit: ${document.getElementById('changePrompt').value}`;
  if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(()=>{});
};

// Build It downloads
document.getElementById('dl3mf').onclick = () => dlBlob('assembly.3mf', live3mf(), 'model/3mf');
document.getElementById('dlStl').onclick = () => dlBlob('assembly.stl', liveStl(), 'application/octet-stream');
document.getElementById('dlStep').onclick = () => dlBlob('assembly.step', liveStep(), 'application/step');
document.getElementById('dlGlb').onclick = () => dlBlob('assembly.glb', liveGlb(), 'model/gltf-binary');
document.getElementById('dlObj').onclick = () => dlBlob('assembly.obj', liveObj(), 'text/plain');
document.getElementById('dlGa1').onclick = () => dlBlob('ga_sheet_1_profile_and_section.svg', b64ToText(GA1_B64), 'image/svg+xml');
document.getElementById('dlGa2').onclick = () => dlBlob('ga_sheet_2_plan_and_details.svg', b64ToText(GA2_B64), 'image/svg+xml');
document.getElementById('dlBom').onclick = () => {
  const csv = ['Part_ID,Layer,Material,Mass_kg,Stress_MPa,Temp_C,Fasteners'].concat(
    PARTS.map(p => `${p.id},${p.layer},"${p.material}",${p.mass_kg},${p.stress_mpa},${p.temp_c},"${p.fasteners}"`)
  ).join('\n');
  dlBlob('build_bom.csv', csv, 'text/csv');
};
document.getElementById('dlJson').onclick = () => dlBlob('engineering_twin_report.json', JSON.stringify(TWIN, null, 2), 'application/json');

// Orbit / Pan / Measure / Freehand Circle-Lasso Change
glCanvas.addEventListener('contextmenu', e => e.preventDefault());
glCanvas.addEventListener('mousedown', e => {
  const r = glCanvas.getBoundingClientRect();
  const mx = e.clientX - r.left, my = e.clientY - r.top;
  if (state.tool === 'change' && e.button === 0) {
    state.lassoDrawing = true; state.lassoPts = [{x:mx,y:my}]; return;
  }
  if (state.tool === 'measure' && e.button === 0) {
    const cam = getCamera();
    let best = null, bd = 9999;
    PARTS.forEach(p => {
      if (!state.layers[p.layer]) return;
      const pr = project3D(p.metrics.center_mm, cam);
      if (pr) { const d = Math.hypot(pr.x - mx, pr.y - my); if (d < bd) { bd = d; best = p; } }
    });
    if (best && bd < 90) {
      if (!state.measureStart) state.measureStart = best.metrics.center_mm.slice();
      else {
        const a = state.measureStart, b = best.metrics.center_mm;
        const mm = Math.hypot(a[0]-b[0], a[1]-b[1], a[2]-b[2]);
        state.measures.push({ a, b, mm }); state.measureStart = null;
      }
    }
    return;
  }
  state.dragging = true; state.dragBtn = e.button; state.lastX = e.clientX; state.lastY = e.clientY;
});
window.addEventListener('mousemove', e => {
  if (state.lassoDrawing) {
    const r = glCanvas.getBoundingClientRect();
    state.lassoPts.push({x: e.clientX - r.left, y: e.clientY - r.top}); return;
  }
  if (!state.dragging) return;
  const dx = e.clientX - state.lastX, dy = e.clientY - state.lastY;
  state.lastX = e.clientX; state.lastY = e.clientY;
  if (state.dragBtn === 2 || e.shiftKey) { state.panX -= dx * 1.4; state.panY += dy * 1.4; }
  else { state.yaw -= dx * 0.008; state.pitch = Math.max(-1.25, Math.min(1.35, state.pitch + dy * 0.008)); }
});
window.addEventListener('mouseup', () => {
  if (state.lassoDrawing) {
    state.lassoDrawing = false;
    const xs = state.lassoPts.map(p=>p.x), ys = state.lassoPts.map(p=>p.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
    const cam = getCamera();
    state.pinnedPartIds = [];
    PARTS.forEach(p => {
      if (!state.layers[p.layer]) return;
      const pr = project3D(p.metrics.center_mm, cam);
      if (pr && pr.x >= minX && pr.x <= maxX && pr.y >= minY && pr.y <= maxY) state.pinnedPartIds.push(p.id);
    });
    document.getElementById('changeMeta').textContent = state.pinnedPartIds.length
      ? `Selected ${state.pinnedPartIds.length}: ${state.pinnedPartIds.slice(0,5).join(', ')}`
      : 'No parts inside lasso — draw wider circle.';
    document.getElementById('changeBox').classList.add('show');
    if (state.pinnedPartIds.length) selectPart(state.pinnedPartIds[0]);
  }
  state.dragging = false;
});
glCanvas.addEventListener('wheel', e => {
  e.preventDefault();
  state.dist = Math.max(480, Math.min(4200, state.dist * (e.deltaY > 0 ? 1.09 : 0.92)));
}, { passive: false });

// Import local .STL / .OBJ / .JSON
document.getElementById('importInput').addEventListener('change', async e => {
  const f = e.target.files[0]; if (!f) return;
  const ext = f.name.split('.').pop().toLowerCase();
  if (ext === 'json') {
    const d = JSON.parse(await f.text());
    if (Array.isArray(d.parts)) {
      d.parts.forEach(p => { PARTS.push(p); rebuildPartMesh(p); });
      renderPartsTree();
    }
  } else if (ext === 'stl') {
    const buf = await f.arrayBuffer(); const dv = new DataView(buf);
    const v = [], tri = [];
    if (buf.byteLength >= 84 && buf.byteLength === 84 + 50 * dv.getUint32(80,true)) {
      const n = dv.getUint32(80,true);
      for (let i=0;i<n;i++) {
        const o = 84 + i*50 + 12, bi = v.length;
        for (let k=0;k<3;k++) v.push([dv.getFloat32(o+k*12,true), dv.getFloat32(o+k*12+4,true), dv.getFloat32(o+k*12+8,true)]);
        tri.push([bi,bi+1,bi+2]);
      }
    }
    if (tri.length) {
      const np = { id:'imp_'+Date.now()%9999, name:f.name, layer:'outfitting', category:'frame', material:'Imported STL', color_hex:'#38bdf8', mass_kg:0.5, explode_vec_mm:[0,0,0], stress_mpa:20, temp_c:25, contact_kpa:0, fasteners:'TBD', vertices:v, triangles:tri, metrics:{center_mm:[0,0,300],size_mm:[100,100,100]} };
      PARTS.push(np); rebuildPartMesh(np); renderPartsTree();
    }
  }
});

// Boot
window.addEventListener('resize', resizeCanvases);
resizeCanvases();
initWebGL();
renderPartsTree();
setMode('structure');
requestAnimationFrame(renderFrame);
</script>
</body>
</html>
"""


def render_studio_html(assembly: dict[str, Any], twin: dict[str, Any], ga1_svg: str, ga2_svg: str) -> str:
    payload = {"assembly": assembly, "twin": twin}
    payload_json = json.dumps(payload, separators=(",", ":"))
    ga1_b64 = base64.b64encode(ga1_svg.encode("utf-8")).decode("ascii")
    ga2_b64 = base64.b64encode(ga2_svg.encode("utf-8")).decode("ascii")
    return (
        _HTML_TEMPLATE
        .replace("__TITLE__", twin["display_name"])
        .replace("__SHORT__", twin["short_name"])
        .replace("__VERSION__", twin["skill_version"])
        .replace("__PAYLOAD_JSON__", payload_json)
        .replace("__GA1_B64__", ga1_b64)
        .replace("__GA2_B64__", ga2_b64)
    )


def export_engineering_builds_bundle(
    out_dir: str | Path,
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
    ambient_c: float = 25.0,
    speed_ms: float = 0.85,
    payload_kg: float = 0.0,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    assembly, twin = eng.build_full_engineering_assembly(
        profile=profile,
        patient_mass_kg=patient_mass_kg,
        height_m=height_m,
        terrain=terrain,
        ambient_c=ambient_c,
        speed_ms=speed_ms,
        payload_kg=payload_kg,
    )
    ga1_svg = ga.render_ga_sheet_1_svg(assembly, twin)
    ga2_svg = ga.render_ga_sheet_2_svg(assembly, twin)
    studio_html = render_studio_html(assembly, twin, ga1_svg, ga2_svg)

    paths = {
        "studio_html": out / "gait_3d_engineering_builds_studio.html",
        "ga_sheet_1_svg": out / "ga_sheet_1_profile_and_section.svg",
        "ga_sheet_2_svg": out / "ga_sheet_2_plan_and_details.svg",
        "twin_report_json": out / "engineering_twin_report.json",
        "assembly_3mf": out / "assembly.3mf",
        "assembly_stl": out / "assembly.stl",
        "assembly_step": out / "assembly.step",
        "assembly_glb": out / "assembly.glb",
        "assembly_obj": out / "assembly.obj",
        "assembly_mtl": out / "assembly.mtl",
        "bom_csv": out / "build_bom.csv",
        "assembly_guide_md": out / "assembly_guide.md",
    }
    paths["studio_html"].write_text(studio_html, encoding="utf-8")
    paths["ga_sheet_1_svg"].write_text(ga1_svg, encoding="utf-8")
    paths["ga_sheet_2_svg"].write_text(ga2_svg, encoding="utf-8")
    paths["twin_report_json"].write_text(json.dumps(twin, indent=2), encoding="utf-8")
    eng.export_3mf(assembly["parts"], paths["assembly_3mf"])
    eng.export_binary_stl(assembly["parts"], paths["assembly_stl"])
    eng.export_step_ap214(assembly["parts"], paths["assembly_step"])
    eng.export_glb(assembly["parts"], paths["assembly_glb"])
    eng.export_obj_mtl(assembly["parts"], paths["assembly_obj"], paths["assembly_mtl"])
    eng.export_bom_csv_and_guide(assembly, twin, paths["bom_csv"], paths["assembly_guide_md"])

    return {
        "exported_count": len(paths),
        "part_count": assembly["part_count"],
        "layer_counts": assembly["layer_counts"],
        "all_watertight": assembly["all_watertight"],
        "total_triangles": assembly["total_triangles"],
        "exported": {k: str(v) for k, v in paths.items()},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate offline 12-mode Full-System 3D Engineering Builds studio (12 files).")
    ap.add_argument("--profile", choices=list(eng.PROFILES), default="complete_sci_12dof")
    ap.add_argument("--patient-mass-kg", type=float, default=100.0)
    ap.add_argument("--height-m", type=float, default=1.78)
    ap.add_argument("--terrain", choices=list(eng.TERRAINS), default="stair_ascent")
    ap.add_argument("--ambient-c", type=float, default=25.0)
    ap.add_argument("--speed-ms", type=float, default=0.85)
    ap.add_argument("--payload-kg", type=float, default=0.0)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    res = export_engineering_builds_bundle(
        out_dir=args.out_dir,
        profile=args.profile,
        patient_mass_kg=args.patient_mass_kg,
        height_m=args.height_m,
        terrain=args.terrain,
        ambient_c=args.ambient_c,
        speed_ms=args.speed_ms,
        payload_kg=args.payload_kg,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
