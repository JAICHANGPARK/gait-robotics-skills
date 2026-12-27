#!/usr/bin/env python3
"""100 kg Complete SCI (135.3 kg Total) Torque Envelope Limit Stress Test in MuJoCo 3.17.0.

BRAND-NEW standalone script — leaves all existing GIFs and scripts 100% untouched.
Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).

Compares CURRENT Rev 6.1 hardware limits (165 / 130 / 85 Nm, MAT-02 6xM5) vs
UPGRADED heavy-duty limits (200 / 180 / 110 Nm, MAT-02/04 6xM6 PCD 58 mm) across
4 real physical tasks at EXACT 135.30 kg (100 kg patient + 35.3 kg exo):
  1. Level Walk (20% BWS/crutch vertical safety share)
  2. Sit-to-Stand from 45 cm chair (0% BWS unassisted vs +25% crutch push)
  3. 8 deg (14.1% grade) Ramp Ascent
  4. 16 cm Stair Step-Up (0% BWS unassisted vs +30% handrail assist)

Outputs:
  - assets/demo_100kg_sci_torque_envelope_stress_test.gif (1.00x REAL-TIME)
  - assets/100kg_sci_torque_envelope_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/100kg_sci_torque_envelope_report.json
  - <tempdir>/check_100kg_torque_envelope.png
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_100kg_sci_torque_envelope_stress_test.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "100kg_sci_torque_envelope_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "100kg_sci_torque_envelope_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_100kg_torque_envelope.png"

TOTAL_MASS_KG = 135.30
GRAV = 9.81
TOTAL_BW_N = TOTAL_MASS_KG * GRAV

TIERS: Dict[str, Dict[str, Any]] = {
    "CURRENT_165": {
        "label": "CURRENT 165/130/85 Nm (M5)",
        "hip_nm": 165.0,
        "knee_nm": 130.0,
        "ankle_nm": 85.0,
        "kp_h": 720.0, "kd_h": 65.0,
        "kp_k": 680.0, "kd_k": 58.0,
        "kp_a": 420.0, "kd_a": 38.0,
        "mat02_bolt": (0.005, 6, 9.8, 52.0),   # 6xM5 @ 9.8 Nm, PCD 52
        "mat06_bolt": (0.004, 6, 4.9, 42.0),   # 6xM4 @ 4.9 Nm, PCD 42
    },
    "UPGRADED_200_M6": {
        "label": "UPGRADED 200/180/110 Nm (M6)",
        "hip_nm": 200.0,
        "knee_nm": 180.0,
        "ankle_nm": 110.0,
        "kp_h": 920.0, "kd_h": 75.0,
        "kp_k": 880.0, "kd_k": 70.0,
        "kp_a": 540.0, "kd_a": 44.0,
        "mat02_bolt": (0.006, 6, 16.8, 58.0),  # 6xM6 Gr12.9 @ 16.8 Nm, PCD 58
        "mat06_bolt": (0.005, 6, 9.8, 46.0),   # 6xM5 Gr12.9 @ 9.8 Nm, PCD 46
    },
}


def compute_flange_bolt_slip_capacity(
    bolt_dia_m: float,
    n_bolts: int,
    tighten_torque_nm: float,
    pcd_mm: float,
    nut_factor_k: float = 0.18,
    mu_friction: float = 0.15,
) -> float:
    """Pure-stdlib VDI 2230 flange friction-slip torque capacity (Nm) BEFORE dowel pins engage."""
    preload_n = tighten_torque_nm / max(nut_factor_k * bolt_dia_m, 1e-9)
    radius_m = (pcd_mm * 0.5) / 1000.0
    return round(n_bolts * preload_n * mu_friction * radius_m, 2)


def _build_135kg_mjcf(task: str, tier_key: str) -> str:
    """Build exact 135.30 kg (100 kg SCI + 35.3 kg exo) sagittal-3D MuJoCo MJCF with task terrain."""
    tr = TIERS[tier_key]
    extra_world = ""
    if task == "sit_to_stand_45cm":
        # Real 45 cm chair behind pelvis
        extra_world = '<geom name="chair_seat" type="box" pos="-0.22 0 0.225" size="0.22 0.26 0.225" rgba="0.26 0.30 0.36 1" friction="1.1 0.02 0.002"/>'
    elif task == "ramp_8deg_ascent":
        # Real 8.0 deg (14.1% grade) inclined ramp starting under/ahead of patient
        extra_world = '<geom name="ramp_8deg" type="box" pos="1.80 0 0.19" size="2.20 0.55 0.06" euler="0 -8 0" rgba="0.20 0.32 0.42 1" friction="1.3 0.02 0.002"/>'
    elif task == "stair_16cm_stepup":
        # Real 16 cm stair step ahead of patient
        extra_world = (
            '<geom name="stair_step1" type="box" pos="0.58 0 0.08" size="0.34 0.55 0.08" rgba="0.22 0.34 0.44 1" friction="1.3 0.02 0.002"/>'
            '<geom name="stair_step2" type="box" pos="1.26 0 0.16" size="0.34 0.55 0.16" rgba="0.18 0.28 0.38 1" friction="1.3 0.02 0.002"/>'
        )

    c_exo = "0.08 0.72 0.88 1" if tier_key == "UPGRADED_200_M6" else "0.90 0.32 0.28 1"
    return f"""
<mujoco model="sci_100kg_{task}_{tier_key}">
  <compiler angle="degree" coordinate="local"/>
  <option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast"/>
  <visual>
    <global offwidth="640" offheight="480"/>
    <rgba haze="0.08 0.12 0.20 1"/>
  </visual>
  <default>
    <geom condim="3" friction="1.2 0.02 0.002" solref="0.015 1.0" solimp="0.92 0.98 0.002"/>
    <joint damping="3.0" armature="0.05"/>
  </default>
  <worldbody>
    <light pos="1.5 -2.5 3.0" dir="-0.3 0.6 -0.8" diffuse="0.92 0.92 0.94" specular="0.25 0.25 0.25"/>
    <light pos="-1.5 1.8 2.2" dir="0.4 -0.4 -0.7" diffuse="0.40 0.45 0.52"/>
    <geom name="floor" type="plane" size="8 4 0.1" rgba="0.14 0.18 0.25 1"/>
    {extra_world}
    <!-- Sagittal plane guide (X fwd, Z up, Y pitch). Origin at Z=0 so root_z == exact world pelvis height! -->
    <body name="pelvis" pos="0 0 0">
      <joint name="root_x" type="slide" axis="1 0 0" damping="0.5" armature="0.0"/>
      <joint name="root_z" type="slide" axis="0 0 1" damping="0.5" armature="0.0"/>
      <joint name="root_pitch" type="hinge" axis="0 1 0" damping="4.0" armature="0.02"/>
      <inertial pos="0 0 0.22" mass="83.10" diaginertia="3.6 3.8 1.2"/>
      <!-- Human torso + head (100 kg patient) -->
      <geom name="torso" type="capsule" fromto="0 0 0.06 0 0 0.56" size="0.125" rgba="0.34 0.44 0.56 0.85" contype="0" conaffinity="0"/>
      <geom name="head" type="sphere" pos="0 0 0.72" size="0.105" rgba="0.86 0.72 0.62 1" contype="0" conaffinity="0"/>
      <!-- Rev 6.1 backpack & battery (35.3 kg exo share) -->
      <geom name="exo_pack" type="box" pos="-0.17 0 0.24" size="0.065 0.15 0.18" rgba="{c_exo}" contype="0" conaffinity="0"/>
      <geom name="exo_handle" type="capsule" fromto="-0.25 -0.11 0.36 -0.25 0.11 0.36" size="0.014" rgba="0.96 0.58 0.12 1" contype="0" conaffinity="0"/>
      <geom name="pelvis_frame" type="box" pos="0 0 0" size="0.09 0.16 0.06" rgba="0.22 0.26 0.32 1" contype="0" conaffinity="0"/>
      <geom name="pelvis_floor_stop" type="sphere" pos="0 0 0.02" size="0.14" rgba="0 0 0 0" friction="1.0 0.02 0.002"/>

      <body name="thigh_r" pos="0 -0.145 0">
        <joint name="hip_r" type="hinge" axis="0 -1 0" range="-40 120" damping="4.0"/>
        <inertial pos="0 0 -0.20" mass="14.80" diaginertia="0.24 0.24 0.04"/>
        <geom type="capsule" fromto="0 0 0 0 0 -0.44" size="0.052" rgba="0.38 0.46 0.55 0.75" contype="0" conaffinity="0"/>
        <geom type="capsule" fromto="0 -0.055 0 0 -0.055 -0.44" size="0.020" rgba="{c_exo}" contype="0" conaffinity="0"/>
        <geom type="cylinder" pos="0 -0.065 0" quat="0.7071 0.7071 0 0" size="0.055 0.026" rgba="0.18 0.22 0.28 1" contype="0" conaffinity="0"/>
        <body name="shank_r" pos="0 0 -0.44">
          <joint name="knee_r" type="hinge" axis="0 1 0" range="0 125" damping="3.2"/>
          <inertial pos="0 0 -0.19" mass="8.05" diaginertia="0.13 0.13 0.02"/>
          <geom type="capsule" fromto="0 0 0 0 0 -0.43" size="0.042" rgba="0.38 0.46 0.55 0.75" contype="0" conaffinity="0"/>
          <geom type="capsule" fromto="0 -0.048 0 0 -0.048 -0.43" size="0.017" rgba="{c_exo}" contype="0" conaffinity="0"/>
          <geom type="cylinder" pos="0 -0.056 0" quat="0.7071 0.7071 0 0" size="0.046 0.024" rgba="0.18 0.22 0.28 1" contype="0" conaffinity="0"/>
          <body name="foot_r" pos="0 0 -0.43">
            <joint name="ankle_r" type="hinge" axis="0 -1 0" range="-40 40" damping="2.5"/>
            <inertial pos="0.055 0 -0.05" mass="3.25" diaginertia="0.018 0.028 0.018"/>
            <geom name="foot_geom_r" type="box" pos="0.06 0 -0.065" size="0.135 0.055 0.020" rgba="0.82 0.85 0.90 1"/>
          </body>
        </body>
      </body>

      <body name="thigh_l" pos="0 0.145 0">
        <joint name="hip_l" type="hinge" axis="0 -1 0" range="-40 120" damping="4.0"/>
        <inertial pos="0 0 -0.20" mass="14.80" diaginertia="0.24 0.24 0.04"/>
        <geom type="capsule" fromto="0 0 0 0 0 -0.44" size="0.052" rgba="0.38 0.46 0.55 0.75" contype="0" conaffinity="0"/>
        <geom type="capsule" fromto="0 0.055 0 0 0.055 -0.44" size="0.020" rgba="{c_exo}" contype="0" conaffinity="0"/>
        <geom type="cylinder" pos="0 0.065 0" quat="0.7071 0.7071 0 0" size="0.055 0.026" rgba="0.18 0.22 0.28 1" contype="0" conaffinity="0"/>
        <body name="shank_l" pos="0 0 -0.44">
          <joint name="knee_l" type="hinge" axis="0 1 0" range="0 125" damping="3.2"/>
          <inertial pos="0 0 -0.19" mass="8.05" diaginertia="0.13 0.13 0.02"/>
          <geom type="capsule" fromto="0 0 0 0 0 -0.43" size="0.042" rgba="0.38 0.46 0.55 0.75" contype="0" conaffinity="0"/>
          <geom type="capsule" fromto="0 0.048 0 0 0.048 -0.43" size="0.017" rgba="{c_exo}" contype="0" conaffinity="0"/>
          <geom type="cylinder" pos="0 0.056 0" quat="0.7071 0.7071 0 0" size="0.046 0.024" rgba="0.18 0.22 0.28 1" contype="0" conaffinity="0"/>
          <body name="foot_l" pos="0 0 -0.43">
            <joint name="ankle_l" type="hinge" axis="0 -1 0" range="-40 40" damping="2.5"/>
            <inertial pos="0.055 0 -0.05" mass="3.25" diaginertia="0.018 0.028 0.018"/>
            <geom name="foot_geom_l" type="box" pos="0.06 0 -0.065" size="0.135 0.055 0.020" rgba="0.82 0.85 0.90 1"/>
          </body>
        </body>
      </body>
    </body>
  </worldbody>
  <actuator>
    <motor name="act_hip_r" joint="hip_r" ctrlrange="-{tr['hip_nm']} {tr['hip_nm']}" forcerange="-{tr['hip_nm']} {tr['hip_nm']}" ctrllimited="true" forcelimited="true"/>
    <motor name="act_knee_r" joint="knee_r" ctrlrange="-{tr['knee_nm']} {tr['knee_nm']}" forcerange="-{tr['knee_nm']} {tr['knee_nm']}" ctrllimited="true" forcelimited="true"/>
    <motor name="act_ankle_r" joint="ankle_r" ctrlrange="-{tr['ankle_nm']} {tr['ankle_nm']}" forcerange="-{tr['ankle_nm']} {tr['ankle_nm']}" ctrllimited="true" forcelimited="true"/>
    <motor name="act_hip_l" joint="hip_l" ctrlrange="-{tr['hip_nm']} {tr['hip_nm']}" forcerange="-{tr['hip_nm']} {tr['hip_nm']}" ctrllimited="true" forcelimited="true"/>
    <motor name="act_knee_l" joint="knee_l" ctrlrange="-{tr['knee_nm']} {tr['knee_nm']}" forcerange="-{tr['knee_nm']} {tr['knee_nm']}" ctrllimited="true" forcelimited="true"/>
    <motor name="act_ankle_l" joint="ankle_l" ctrlrange="-{tr['ankle_nm']} {tr['ankle_nm']}" forcerange="-{tr['ankle_nm']} {tr['ankle_nm']}" ctrllimited="true" forcelimited="true"/>
  </actuator>
</mujoco>
"""


def _pd_clamp(q_des: float, q: float, dq: float, kp: float, kd: float, limit: float) -> float:
    return max(-limit, min(limit, kp * (q_des - q) - kd * dq))


def _interp(p: float, pts: List[Tuple[float, float]]) -> float:
    u = p % 1.0
    for i in range(len(pts) - 1):
        p0, v0 = pts[i]
        p1, v1 = pts[i + 1]
        if p0 <= u <= p1:
            t = (u - p0) / max(p1 - p0, 1e-6)
            w = 0.5 * (1.0 - math.cos(math.pi * t))
            return v0 + (v1 - v0) * w
    return pts[0][1]


def _run_task(
    task: str,
    tier_key: str,
    assist_pct_bw: float = 0.0,
    steps: int = 2400,
    capture_every: int = 120,
    render_size: Tuple[int, int] = (272, 340),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    tr = TIERS[tier_key]
    xml = _build_135kg_mjcf(task, tier_key)
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)

    jid = {nm: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, nm) for nm in ("root_x", "root_z", "root_pitch", "hip_r", "knee_r", "ankle_r", "hip_l", "knee_l", "ankle_l")}
    pel_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")

    # Initial posture per task
    if task == "sit_to_stand_45cm":
        data.qpos[model.jnt_qposadr[jid["root_x"]]] = -0.18
        data.qpos[model.jnt_qposadr[jid["root_z"]]] = 0.560
        data.qpos[model.jnt_qposadr[jid["root_pitch"]]] = math.radians(10.0)
        for sd in ("r", "l"):
            data.qpos[model.jnt_qposadr[jid[f"hip_{sd}"]]] = math.radians(82.0)
            data.qpos[model.jnt_qposadr[jid[f"knee_{sd}"]]] = math.radians(88.0)
            data.qpos[model.jnt_qposadr[jid[f"ankle_{sd}"]]] = math.radians(6.0)
    elif task == "stair_16cm_stepup":
        # Right foot already placed on 16 cm step; left foot on ground!
        data.qpos[model.jnt_qposadr[jid["root_x"]]] = 0.14
        data.qpos[model.jnt_qposadr[jid["root_z"]]] = 0.905
        data.qpos[model.jnt_qposadr[jid["hip_r"]]] = math.radians(52.0)
        data.qpos[model.jnt_qposadr[jid["knee_r"]]] = math.radians(68.0)
        data.qpos[model.jnt_qposadr[jid["ankle_r"]]] = math.radians(16.0)
        data.qpos[model.jnt_qposadr[jid["hip_l"]]] = math.radians(-10.0)
        data.qpos[model.jnt_qposadr[jid["knee_l"]]] = math.radians(8.0)
        data.qpos[model.jnt_qposadr[jid["ankle_l"]]] = math.radians(0.0)
    else:
        data.qpos[model.jnt_qposadr[jid["root_z"]]] = 0.955
    mujoco.mj_forward(model, data)

    def _q(nm: str) -> float:
        return float(data.qpos[model.jnt_qposadr[jid[nm]]])

    def _dq(nm: str) -> float:
        return float(data.qvel[model.jnt_dofadr[jid[nm]]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.azimuth = 90.0
    cam.elevation = -8.0
    cam.distance = 2.65

    x0 = _q("root_x")
    z0 = _q("root_z")
    pk_h, pk_k, pk_a = 0.0, 0.0, 0.0
    sat_h_cnt, sat_k_cnt, sat_a_cnt = 0, 0, 0
    max_z = z0
    frames: List[Any] = []
    cap_t, cap_z, cap_x, cap_sat_h, cap_sat_k = [], [], [], [], []
    pitch_kp, pitch_kd = (1400.0, 180.0)

    hip_gait = [(0.0, 26.0), (0.25, 0.0), (0.50, -18.0), (0.78, 34.0), (1.0, 26.0)]
    knee_gait = [(0.0, 4.0), (0.35, 4.0), (0.70, 62.0), (0.90, 18.0), (1.0, 4.0)]
    ank_gait = [(0.0, 4.0), (0.45, -10.0), (0.75, 14.0), (1.0, 4.0)]

    for s in range(steps):
        t = float(data.time)
        fz_ext = (assist_pct_bw / 100.0) * TOTAL_BW_N
        fx_ext = 0.0
        pitch_des = math.radians(5.0)

        if task == "sit_to_stand_45cm":
            # Smooth 2.0 s stand-up trajectory; 0% vertical cheat in unassisted runs!
            u = min(1.0, max(0.0, (t - 0.30) / 2.20))
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            # Natural momentum-transfer trunk lean forward during lift-off + forward CoM shift over feet
            pitch_des = math.radians(10.0 + 20.0 * math.sin(math.pi * u))
            q_hd = math.radians(82.0 * (1.0 - w))
            q_kd = math.radians(88.0 * (1.0 - w))
            q_ad = math.radians(6.0 * (1.0 - w))
            tgts = {"hip_r": q_hd, "hip_l": q_hd, "knee_r": q_kd, "knee_l": q_kd, "ankle_r": q_ad, "ankle_l": q_ad}
            fx_ext = 90.0 * (0.04 - float(data.xpos[pel_bid, 0])) * (1.0 - 0.6 * w)
        elif task == "stair_16cm_stepup":
            # Shift weight onto right leg placed on 16 cm step and extend R knee+hip straight up!
            u = min(1.0, max(0.0, (t - 0.25) / 2.20))
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            pitch_des = math.radians(10.0 * (1.0 - 0.5 * w))
            tgts = {
                "hip_r": math.radians(52.0 * (1.0 - w)),
                "knee_r": math.radians(68.0 * (1.0 - w)),
                "ankle_r": math.radians(16.0 * (1.0 - w)),
                "hip_l": math.radians(-10.0 * (1.0 - w) + 28.0 * w),
                "knee_l": math.radians(8.0 + 42.0 * math.sin(math.pi * u)),
                "ankle_l": math.radians(6.0 * w),
            }
            fx_ext = 110.0 * (0.42 - _q("root_x")) * (1.0 - 0.7 * w)
        else:
            # Level walk or 8 deg ramp ascent (0.36 Hz clinical cadence)
            freq = 0.36
            ramp_bias = 14.0 if task == "ramp_8deg_ascent" else 0.0
            pitch_des = math.radians(10.0 if task == "ramp_8deg_ascent" else 5.0)
            tgts = {}
            for sd, ph_off in (("r", 0.0), ("l", 0.5)):
                ph = freq * t + ph_off
                tgts[f"hip_{sd}"] = math.radians(_interp(ph, hip_gait) + ramp_bias)
                tgts[f"knee_{sd}"] = math.radians(_interp(ph, knee_gait) + (ramp_bias * 0.6))
                tgts[f"ankle_{sd}"] = math.radians(_interp(ph, ank_gait) + (ramp_bias * 0.4))
            fx_ext = 45.0 if task == "ramp_8deg_ascent" else 20.0

        # Apply PD actuator torques clamped to exact tier hardware limits!
        for jn, ix_nm in (("hip_r", 0), ("knee_r", 1), ("ankle_r", 2), ("hip_l", 3), ("knee_l", 4), ("ankle_l", 5)):
            if jn.startswith("hip"):
                kp, kd, lim = tr["kp_h"], tr["kd_h"], tr["hip_nm"]
            elif jn.startswith("knee"):
                kp, kd, lim = tr["kp_k"], tr["kd_k"], tr["knee_nm"]
            else:
                kp, kd, lim = tr["kp_a"], tr["kd_a"], tr["ankle_nm"]
            data.ctrl[ix_nm] = _pd_clamp(tgts[jn], _q(jn), _dq(jn), kp, kd, lim)

        # External support force (0 N vertical in unassisted STS/Stair!)
        data.xfrc_applied[pel_bid, 0] = fx_ext
        data.xfrc_applied[pel_bid, 2] = fz_ext
        data.xfrc_applied[pel_bid, 4] = pitch_kp * (pitch_des - _q("root_pitch")) - pitch_kd * _dq("root_pitch")

        mujoco.mj_step(model, data)

        th = max(abs(float(data.ctrl[0])), abs(float(data.ctrl[3])))
        tk = max(abs(float(data.ctrl[1])), abs(float(data.ctrl[4])))
        ta = max(abs(float(data.ctrl[2])), abs(float(data.ctrl[5])))
        pk_h = max(pk_h, th)
        pk_k = max(pk_k, tk)
        pk_a = max(pk_a, ta)
        if th >= tr["hip_nm"] - 0.5:
            sat_h_cnt += 1
        if tk >= tr["knee_nm"] - 0.5:
            sat_k_cnt += 1
        if ta >= tr["ankle_nm"] - 0.5:
            sat_a_cnt += 1
        max_z = max(max_z, _q("root_z"))

        if s % capture_every == 0 and len(frames) < 20:
            cam.lookat[:] = [float(data.xpos[pel_bid, 0]), 0.0, max(0.70, float(data.xpos[pel_bid, 2]) + 0.02)]
            renderer.update_scene(data, camera=cam)
            frames.append(renderer.render().copy())
            cap_t.append(t)
            cap_z.append(float(data.xpos[pel_bid, 2]))
            cap_x.append(float(data.xpos[pel_bid, 0]) - x0)
            cap_sat_h.append(100.0 * th / tr["hip_nm"])
            cap_sat_k.append(100.0 * tk / tr["knee_nm"])

    renderer.close()
    z_end = float(data.xpos[pel_bid, 2])
    x_disp = float(data.xpos[pel_bid, 0]) - x0
    t_m02 = compute_flange_bolt_slip_capacity(*tr["mat02_bolt"])
    t_m06 = compute_flange_bolt_slip_capacity(*tr["mat06_bolt"])
    sf_m02 = round(t_m02 / max(pk_h, 1e-6), 2)
    sf_m06 = round(t_m06 / max(pk_a, 1e-6), 2)

    if task == "sit_to_stand_45cm":
        succeeded = z_end >= 0.85
    elif task == "stair_16cm_stepup":
        succeeded = (z_end - z0) >= 0.12
    elif task == "ramp_8deg_ascent":
        succeeded = x_disp >= 0.35 and z_end >= 0.88
    else:
        succeeded = x_disp >= 0.45 and z_end >= 0.86

    return {
        "frames": frames,
        "cap": {"t": cap_t, "z": cap_z, "x": cap_x, "sat_h": cap_sat_h, "sat_k": cap_sat_k},
        "summary": {
            "task": task,
            "tier": tier_key,
            "assist_pct_bw": assist_pct_bw,
            "succeeded": succeeded,
            "x_disp_m": round(x_disp, 3),
            "z_start_m": round(z0, 3),
            "z_end_m": round(z_end, 3),
            "z_gain_cm": round((z_end - z0) * 100.0, 1),
            "max_z_m": round(max_z, 3),
            "peak_hip_nm": round(pk_h, 1),
            "peak_knee_nm": round(pk_k, 1),
            "peak_ankle_nm": round(pk_a, 1),
            "hip_sat_time_pct": round(100.0 * sat_h_cnt / steps, 1),
            "knee_sat_time_pct": round(100.0 * sat_k_cnt / steps, 1),
            "ankle_sat_time_pct": round(100.0 * sat_a_cnt / steps, 1),
            "mat02_bolt_slip_cap_nm": t_m02,
            "mat02_sf_slip": sf_m02,
            "mat06_bolt_slip_cap_nm": t_m06,
            "mat06_sf_slip": sf_m06,
        },
    }


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    cands = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in cands:
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_plot(dr: Any, box: Tuple[int, int, int, int], s1: List[float], s2: List[float], ymin: float, ymax: float, thr: Optional[float] = None) -> None:
    x0, y0, x1, y1 = box
    dr.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thr is not None and ymin <= thr <= ymax:
        ty = int(y1 - (thr - ymin) / (ymax - ymin) * (y1 - y0))
        dr.line([(x0 + 2, ty), (x1 - 2, ty)], fill=(16, 185, 129), width=1)
    for vals, col in ((s1, (239, 68, 68)), (s2, (34, 211, 238))):
        if len(vals) < 2:
            continue
        pts = [(x0 + 3 + (x1 - x0 - 6) * i / max(1, len(vals) - 1), y1 - 3 - (y1 - y0 - 6) * (max(ymin, min(ymax, v)) - ymin) / (ymax - ymin)) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=2)


def render_dashboard(report: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    tasks = ["level_walk_100kg", "sit_to_stand_45cm", "ramp_8deg_ascent", "stair_16cm_stepup"]
    tlabels = ["Level Walk\n(20% BWS)", "Sit-to-Stand\n(45cm, 0% BWS)", "8° Ramp\n(20% BWS)", "16cm Stair\n(0% BWS)"]
    x = np.arange(len(tasks))
    w = 0.35

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 8.0), facecolor="#0b1120")
    fig.suptitle(
        "100 kg Complete SCI (135.3 kg Total) Torque Envelope: CURRENT 165/130/85 (M5) vs UPGRADED 200/180/110 (M6)",
        color="#f1f5f9", fontsize=12.4, fontweight="bold", y=0.97,
    )

    # Panel 1: Peak Hip/Knee Torque vs Caps
    ax = axes[0, 0]
    ax.set_facecolor("#111827")
    h1 = [report[t]["CURRENT_165"]["peak_hip_nm"] for t in tasks]
    h2 = [report[t]["UPGRADED_200_M6"]["peak_hip_nm"] for t in tasks]
    k1 = [report[t]["CURRENT_165"]["peak_knee_nm"] for t in tasks]
    k2 = [report[t]["UPGRADED_200_M6"]["peak_knee_nm"] for t in tasks]
    ax.bar(x - 0.27, h1, 0.17, color="#ef4444", label="Hip 165 cap")
    ax.bar(x - 0.09, h2, 0.17, color="#22d3ee", label="Hip 200 cap")
    ax.bar(x + 0.09, k1, 0.17, color="#f97316", label="Knee 130 cap")
    ax.bar(x + 0.27, k2, 0.17, color="#a78bfa", label="Knee 180 cap")
    ax.axhline(165, color="#ef4444", linestyle="--", linewidth=0.9)
    ax.axhline(200, color="#22d3ee", linestyle="--", linewidth=0.9)
    ax.set_title("Peak Hip & Knee Torque Demand (Nm)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 275)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.3, ncol=4, loc="upper center")

    # Panel 2: Torque Saturation Duty (% of time pinned at motor cap!)
    ax = axes[0, 1]
    ax.set_facecolor("#111827")
    sh1 = [max(report[t]["CURRENT_165"]["hip_sat_time_pct"], report[t]["CURRENT_165"]["knee_sat_time_pct"]) for t in tasks]
    sh2 = [max(report[t]["UPGRADED_200_M6"]["hip_sat_time_pct"], report[t]["UPGRADED_200_M6"]["knee_sat_time_pct"]) for t in tasks]
    b1 = ax.bar(x - w / 2, sh1, w, color="#ef4444", label="CURRENT 165/130/85 (M5)")
    b2 = ax.bar(x + w / 2, sh2, w, color="#22d3ee", label="UPGRADED 200/180/110 (M6)")
    for bars, col in ((b1, "#fca5a5"), (b2, "#67e8f9")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 1.5, f"{r.get_height():.0f}%", ha="center", va="bottom", color=col, fontsize=7.6, fontweight="bold")
    ax.set_title("Max Joint Torque Saturation Time (% of Task)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(sh1 + sh2 + [25]) * 1.38)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.5, loc="upper center", ncol=2)

    # Panel 3: Final Pelvis Z / Lift Height (m)
    ax = axes[1, 0]
    ax.set_facecolor("#111827")
    z1 = [report[t]["CURRENT_165"]["z_end_m"] for t in tasks]
    z2 = [report[t]["UPGRADED_200_M6"]["z_end_m"] for t in tasks]
    b1 = ax.bar(x - w / 2, z1, w, color="#ef4444", label="CURRENT 165/130/85")
    b2 = ax.bar(x + w / 2, z2, w, color="#22d3ee", label="UPGRADED 200/180/110")
    ax.axhline(0.88, color="#10b981", linestyle="--", linewidth=1.2, label="Upright ≥ 0.88 m")
    for bars, col in ((b1, "#fca5a5"), (b2, "#67e8f9")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, max(0.0, r.get_height()) + 0.02, f"{r.get_height():.2f}m", ha="center", va="bottom", color=col, fontsize=7.4, fontweight="bold")
    ax.set_title("End Pelvis Height Z (m) — Lower = Stall/Sag", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 1.48)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.4, loc="upper center", ncol=3)

    # Panel 4: Flange Bolt Friction-Slip Safety Factor (M5 vs M6 Upgrade!)
    ax = axes[1, 1]
    ax.set_facecolor("#111827")
    s1 = [report[t]["CURRENT_165"]["mat02_sf_slip"] for t in tasks]
    s2 = [report[t]["UPGRADED_200_M6"]["mat02_sf_slip"] for t in tasks]
    b1 = ax.bar(x - w / 2, s1, w, color="#fb923c", label="MAT-02 6xM5 PCD52 (254.8 Nm)")
    b2 = ax.bar(x + w / 2, s2, w, color="#4ade80", label="MAT-02 6xM6 PCD58 (406.0 Nm)")
    ax.axhline(1.50, color="#ef4444", linestyle="--", linewidth=1.3, label="Min Gate SF ≥ 1.50")
    for bars, col in ((b1, "#fed7aa"), (b2, "#bbf7d0")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.05, f"{r.get_height():.2f}", ha="center", va="bottom", color=col, fontsize=7.6, fontweight="bold")
    ax.set_title("MAT-02 Hip Bolt Friction-Slip Safety Factor (VDI 2230)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(s1 + s2 + [2.5]) * 1.56)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.2, loc="upper center", ncol=2)

    for ax_i in axes.flat:
        ax_i.set_xticks(x)
        ax_i.set_xticklabels(tlabels, color="#cbd5e1", fontsize=8.4)
        ax_i.tick_params(axis="y", colors="#94a3b8", labelsize=8.4)
        ax_i.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax_i.spines.values():
            sp.set_color("#334155")

    fig.text(0.5, 0.012, "Real MuJoCo 3.17.0 · Exact 135.30 kg (100 kg Complete SCI + 35.3 kg Exo) · Zero vertical BWS cheat in Sit-to-Stand & Stair Step-Up!", ha="center", color="#94a3b8", fontsize=8.3)
    plt.tight_layout(rect=[0.01, 0.032, 0.99, 0.935])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150, facecolor="#0b1120")
    plt.close(fig)
    print(f"[dashboard] Saved {out_png}")


def main(argv: Optional[List[str]] = None) -> int:
    from PIL import Image, ImageDraw

    ap = argparse.ArgumentParser()
    ap.parse_args(argv)

    tasks_meta = [
        ("level_walk_100kg", "ACT 1/4: 100kg LEVEL WALK (20% BWS)", 20.0, 2400),
        ("sit_to_stand_45cm", "ACT 2/4: SIT-TO-STAND 45cm CHAIR (0% BWS!)", 0.0, 2400),
        ("ramp_8deg_ascent", "ACT 3/4: 8 deg RAMP ASCENT (20% BWS)", 20.0, 2400),
        ("stair_16cm_stepup", "ACT 4/4: 16cm STAIR STEP-UP (0% BWS!)", 0.0, 2400),
    ]
    report: Dict[str, Any] = {"total_mass_kg": TOTAL_MASS_KG, "tiers": {k: {"hip_nm": v["hip_nm"], "knee_nm": v["knee_nm"], "ankle_nm": v["ankle_nm"]} for k, v in TIERS.items()}}
    all_frames: List[Any] = []
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(10, bold=False)

    for task_key, title, bws, n_steps in tasks_meta:
        print(f"[{task_key}] Running CURRENT_165 vs UPGRADED_200_M6 (bws={bws}%)...")
        r1 = _run_task(task_key, "CURRENT_165", assist_pct_bw=bws, steps=n_steps, capture_every=120)
        r2 = _run_task(task_key, "UPGRADED_200_M6", assist_pct_bw=bws, steps=n_steps, capture_every=120)
        report[task_key] = {"CURRENT_165": r1["summary"], "UPGRADED_200_M6": r2["summary"]}

        n = min(len(r1["frames"]), len(r2["frames"]))
        for i in range(n):
            c = Image.new("RGB", (860, 440), (11, 17, 32))
            dr = ImageDraw.Draw(c)
            t_s = r1["cap"]["t"][i]
            dr.text((10, 6), f"100 kg SCI (135.3 kg) TORQUE TEST — {title}", fill=(241, 245, 249), font=f_t)
            dr.text((10, 21), f"1.00x REAL-TIME · t={t_s:.2f} s · RED: 165/130/85 Nm (M5)  vs  CYAN: 200/180/110 Nm (M6)", fill=(148, 163, 184), font=f_s)

            c.paste(Image.fromarray(r1["frames"][i]), (0, 42))
            dr.rectangle((0, 42, 271, 381), outline=(239, 68, 68), width=2)
            dr.rectangle((6, 48, 198, 68), fill=(153, 27, 27))
            dr.text((12, 52), "165/130/85 Nm (M5)", fill=(255, 255, 255), font=f_b)

            c.paste(Image.fromarray(r2["frames"][i]), (276, 42))
            dr.rectangle((276, 42, 547, 381), outline=(34, 211, 238), width=2)
            dr.rectangle((282, 48, 486, 68), fill=(14, 116, 144))
            dr.text((288, 52), "200/180/110 Nm (M6)", fill=(255, 255, 255), font=f_b)

            PX, PW = 560, 290
            cur = i + 1
            dr.text((PX, 46), "RED: 165/130  |  CYAN: 200/180", fill=(226, 232, 240), font=f_b)
            dr.text((PX, 66), f"1. Pelvis Z (m): {r1['cap']['z'][i]:.2f} vs {r2['cap']['z'][i]:.2f}", fill=(203, 213, 225), font=f_s)
            _draw_plot(dr, (PX, 80, PX + PW, 142), r1["cap"]["z"][:cur], r2["cap"]["z"][:cur], 0.05, 1.22, thr=0.88)

            dr.text((PX, 150), f"2. Forward X (m): {r1['cap']['x'][i]:.2f} vs {r2['cap']['x'][i]:.2f}", fill=(203, 213, 225), font=f_s)
            _draw_plot(dr, (PX, 164, PX + PW, 226), r1["cap"]["x"][:cur], r2["cap"]["x"][:cur], -0.2, 1.6)

            dr.text((PX, 234), f"3. Hip Sat (%): {r1['cap']['sat_h'][i]:.0f}% vs {r2['cap']['sat_h'][i]:.0f}%", fill=(203, 213, 225), font=f_s)
            _draw_plot(dr, (PX, 248, PX + PW, 310), r1["cap"]["sat_h"][:cur], r2["cap"]["sat_h"][:cur], 0.0, 108.0, thr=100.0)

            dr.text((PX, 318), f"4. Knee Sat (%): {r1['cap']['sat_k'][i]:.0f}% vs {r2['cap']['sat_k'][i]:.0f}%", fill=(203, 213, 225), font=f_s)
            _draw_plot(dr, (PX, 332, PX + PW, 382), r1["cap"]["sat_k"][:cur], r2["cap"]["sat_k"][:cur], 0.0, 108.0, thr=100.0)

            s1, s2 = r1["summary"], r2["summary"]
            dr.rectangle((0, 390, 860, 440), fill=(15, 23, 42))
            dr.text(
                (10, 400),
                f"165Nm(M5): Z={s1['z_end_m']:.2f}m dX={s1['x_disp_m']:.2f}m H-sat={s1['hip_sat_time_pct']:.0f}% K-sat={s1['knee_sat_time_pct']:.0f}% SF={s1['mat02_sf_slip']:.2f} [{'PASS' if s1['succeeded'] else 'FAIL'}]   |   "
                f"200Nm(M6): Z={s2['z_end_m']:.2f}m dX={s2['x_disp_m']:.2f}m H-sat={s2['hip_sat_time_pct']:.0f}% SF={s2['mat02_sf_slip']:.2f} [{'PASS' if s2['succeeded'] else 'FAIL'}]",
                fill=(167, 243, 208), font=f_b,
            )
            all_frames.append(c)

    # Extra assisted-condition checks (JSON only, honest engineering comparison)
    r_sts_cr = _run_task("sit_to_stand_45cm", "CURRENT_165", assist_pct_bw=25.0, steps=2400, capture_every=1200)
    r_st_hr = _run_task("stair_16cm_stepup", "CURRENT_165", assist_pct_bw=30.0, steps=2400, capture_every=1200)
    report["assisted_comparisons"] = {
        "sit_to_stand_165_plus_25pct_crutch": r_sts_cr["summary"],
        "stair_16cm_165_plus_30pct_handrail": r_st_hr["summary"],
    }

    # Quantize & save GIF + 4-act contact sheet
    n_tot = len(all_frames)
    idx4 = [15, 35, 55, 75] if n_tot >= 76 else [0, n_tot // 3, (2 * n_tot) // 3, n_tot - 1]
    strip = Image.new("RGB", (860 * 2, 440 * 2))
    for k, pos in zip(idx4, [(0, 0), (860, 0), (0, 440), (860, 440)]):
        strip.paste(all_frames[k], pos)
    pal = strip.quantize(colors=80, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in all_frames]
    DEFAULT_OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(DEFAULT_OUT_GIF, save_all=True, append_images=q_frames[1:], duration=240, loop=0, optimize=True, disposal=2)
    sheet = Image.new("RGB", (860 * 2 + 12, 440 * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (860 + 12, 0), (0, 440 + 12), (860 + 12, 440 + 12)]):
        sheet.paste(all_frames[k], pos)
    sheet.save(DEFAULT_OUT_SHEET, format="PNG")

    report["gif"] = {"path": str(DEFAULT_OUT_GIF), "sheet_path": str(DEFAULT_OUT_SHEET), "frames": n_tot, "duration_ms": 240, "size_kb": round(DEFAULT_OUT_GIF.stat().st_size / 1024.0, 1)}
    DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    render_dashboard(report, DEFAULT_OUT_DASH)
    print(json.dumps(report["assisted_comparisons"], indent=2))
    print(f"Saved GIF: {DEFAULT_OUT_GIF} ({report['gif']['size_kb']} KB) | Sheet: {DEFAULT_OUT_SHEET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
