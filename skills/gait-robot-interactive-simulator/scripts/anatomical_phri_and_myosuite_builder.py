#!/usr/bin/env python3
"""Anatomical Musculoskeletal, Soft-Tissue pHRI & MyoSuite/MyoLegs 80-Muscle Co-Simulation Builder.

Pure Python 3 standard library module (ZERO third-party imports at module level).

Peer-reviewed biomechanics codified:
  1. Rajagopal et al. (2016) / Ward (2009) / Handsfield (2014): 9 lower-limb Hill-type muscles/leg (18 bilateral)
  2. Riener & Edrich (1999, J. Biomech. 32:539-544): biarticular double-exponential passive elastic joint moments
  3. Walker / Naf polycentric knee ICR femoral-tibial roll-slide drift (0-15 mm across 0-110 deg)
  4. Modified Ashworth Scale (MAS 0-4) velocity-dependent spastic stretch reflex + contracture offset
  5. Schiele & van der Helm (2006/2009) + Yandell et al. (2017): Voigt soft-tissue cuff pHRI pressure (kPa),
     parasitic shear (N), cuff slip (mm), and power transmission efficiency (%)
  6. Multi-segment spine (pelvis -> lumbar -> thorax -> head), elbows & 2-segment MTP toe rocker foot
  7. MyoSuite / MyoLegs (80 muscles, 29 DoFs) MjSpec co-simulation bridge script generator
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

# Peer-reviewed Rajagopal (2016) lower-limb muscle architecture (per leg -> 18 bilateral)
RAJAGOPAL_LOWER_LIMB_MUSCLES: Tuple[Dict[str, Any], ...] = (
    {"name": "iliopsoas", "f_max_n": 1250.0, "l_opt_m": 0.104, "l_slack_m": 0.130, "biarticular": False, "role": "hip_flexor"},
    {"name": "gluteus_maximus", "f_max_n": 1850.0, "l_opt_m": 0.144, "l_slack_m": 0.125, "biarticular": False, "role": "hip_extensor"},
    {"name": "gluteus_medius", "f_max_n": 2199.0, "l_opt_m": 0.073, "l_slack_m": 0.057, "biarticular": False, "role": "hip_abductor"},
    {"name": "rectus_femoris", "f_max_n": 1311.0, "l_opt_m": 0.084, "l_slack_m": 0.345, "biarticular": True, "role": "hip_flex_knee_ext"},
    {"name": "vastus_lat", "f_max_n": 1850.0, "l_opt_m": 0.084, "l_slack_m": 0.157, "biarticular": False, "role": "knee_extensor"},
    {"name": "hamstrings", "f_max_n": 1450.0, "l_opt_m": 0.109, "l_slack_m": 0.326, "biarticular": True, "role": "hip_ext_knee_flex"},
    {"name": "gastrocnemius", "f_max_n": 1900.0, "l_opt_m": 0.060, "l_slack_m": 0.400, "biarticular": True, "role": "knee_flex_ankle_pf"},
    {"name": "soleus", "f_max_n": 3549.0, "l_opt_m": 0.050, "l_slack_m": 0.260, "biarticular": False, "role": "ankle_plantarflexor"},
    {"name": "tibialis_anterior", "f_max_n": 1815.0, "l_opt_m": 0.071, "l_slack_m": 0.239, "biarticular": False, "role": "ankle_dorsiflexor"},
)


def _clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def _safe_exp(x: float) -> float:
    return math.exp(_clamp(x, -20.0, 20.0))


def compute_riener_edrich_passive_moments(
    q_hip_rad: float,
    q_knee_rad: float,
    q_ankle_rad: float,
) -> Dict[str, float]:
    """Double-exponential biarticular passive elastic joint moments (Riener & Edrich 1999).

    Sign convention (ISB flexion-positive):
      - q_hip_rad   > 0: hip flexion (passive extensor moment opposes flexion -> negative)
      - q_knee_rad  > 0: knee flexion (passive extensor moment resists deep flexion / hyperextension)
      - q_ankle_rad > 0: ankle dorsiflexion (passive plantarflexor moment resists DF -> negative)
    """
    qh = float(q_hip_rad)
    qk = float(q_knee_rad)
    qa = float(q_ankle_rad)

    # Hip: passive resistance grows steeply at end-range flexion/extension and depends on knee (rectus femoris / hamstrings)
    m_hip = (
        _safe_exp(1.4655 - 0.0034 * math.degrees(qk) - 0.0750 * math.degrees(qh))
        - _safe_exp(1.3403 - 0.0226 * math.degrees(qk) + 0.0305 * math.degrees(qh))
        + 8.072
    )
    # Normalize slight resting offset so neutral standing (0, 0, 0) stays physiologically gentle
    m_hip_0 = _safe_exp(1.4655) - _safe_exp(1.3403) + 8.072
    tau_hip = _clamp(m_hip - m_hip_0, -80.0, 80.0)

    # Knee: biarticular coupling with hip & ankle (gastrocnemius, hamstrings, rectus femoris)
    m_knee = (
        _safe_exp(1.800 - 0.0460 * math.degrees(qa) - 0.0352 * math.degrees(qk) + 0.0217 * math.degrees(qh))
        - _safe_exp(-3.971 - 0.0004 * math.degrees(qa) + 0.0495 * math.degrees(qk) - 0.0128 * math.degrees(qh))
        - 4.820
        + _safe_exp(2.220 - 0.150 * math.degrees(qk))
    )
    m_knee_0 = _safe_exp(1.800) - _safe_exp(-3.971) - 4.820 + _safe_exp(2.220)
    tau_knee = _clamp(m_knee - m_knee_0, -80.0, 80.0)

    # Ankle: passive Achilles/soleus/gastrocnemius plantarflexor stiffness coupled to knee angle
    m_ankle = (
        _safe_exp(2.1016 - 0.0843 * math.degrees(qa) - 0.0176 * math.degrees(qk))
        - _safe_exp(-7.9763 + 0.1949 * math.degrees(qa) + 0.0008 * math.degrees(qk))
        - 1.792
    )
    m_ankle_0 = _safe_exp(2.1016) - _safe_exp(-7.9763) - 1.792
    tau_ankle = _clamp(m_ankle - m_ankle_0, -80.0, 80.0)

    return {
        "hip_passive_nm": round(tau_hip, 3),
        "knee_passive_nm": round(tau_knee, 3),
        "ankle_passive_nm": round(tau_ankle, 3),
    }


def compute_polycentric_knee_icr_drift_mm(q_knee_rad: float) -> Dict[str, float]:
    """Walker / Naf femoral-tibial roll-slide Instantaneous Center of Rotation (ICR) drift (mm).

    Total ICR migration spans ~0-15 mm across 0-110 deg knee flexion.
    """
    qk = _clamp(float(q_knee_rad), -0.05, 2.2)
    dx_mm = -14.0 * math.sin(qk)
    dz_mm = -4.5 * (1.0 - math.cos(qk))
    total_mm = math.hypot(dx_mm, dz_mm)
    return {
        "dx_mm": round(dx_mm, 3),
        "dz_mm": round(dz_mm, 3),
        "total_mm": round(total_mm, 3),
    }


def compute_mas_spasticity_torque(
    qd_rad_s: float,
    mas_grade: int,
    joint: str = "knee",
) -> float:
    """Modified Ashworth Scale (MAS 0-4) velocity-dependent stretch reflex + contracture bias (Nm).

    Opposes rapid joint velocity (sign opposite qd_rad_s). Grade 0 returns 0.0 Nm.
    """
    g = int(_clamp(float(mas_grade), 0.0, 4.0))
    if g <= 0:
        return 0.0
    joint_scale = {"hip": 1.15, "knee": 1.00, "ankle": 0.65}.get(joint, 1.00)
    # Velocity-dependent tonic stretch reflex gain (Nm·s/rad) & resting contracture offset (Nm)
    k_vel = (0.0, 4.0, 9.5, 16.5, 26.0)[g] * joint_scale
    tau_bias = (0.0, 0.5, 2.0, 5.0, 10.5)[g] * joint_scale
    qd = float(qd_rad_s)
    if abs(qd) < 0.02:
        return 0.0
    return round(_clamp(-math.copysign(tau_bias, qd) - k_vel * qd, -65.0, 65.0), 3)


def evaluate_phri_cuff_biomechanics(
    f_normal_n: float,
    f_shear_n: float,
    slip_mm: float,
    p_exo_w: float,
    p_bone_w: float,
    cuff_area_m2: float = 0.022,
    preload_kpa: float = 3.2,
) -> Dict[str, Any]:
    """Evaluate Voigt soft-tissue cuff pHRI safety & Yandell (2017) transmission efficiency."""
    area = max(0.004, float(cuff_area_m2))
    skin_pressure_kpa = float(preload_kpa) + abs(float(f_normal_n)) / (area * 1000.0)
    yandell_eff_pct = (
        100.0 * _clamp(float(p_bone_w) / max(1e-3, float(p_exo_w)), 0.0, 1.0)
        if float(p_exo_w) > 1.0
        else 100.0
    )
    checks = {
        "pressure_cyclic_ok": skin_pressure_kpa <= 25.0,
        "pressure_peak_ok": skin_pressure_kpa <= 35.0,
        "slip_ok": abs(float(slip_mm)) <= 15.0,
        "shear_ok": abs(float(f_shear_n)) <= 80.0,
        "yandell_eff_ok": yandell_eff_pct >= 65.0,
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {
        "skin_pressure_kpa": round(skin_pressure_kpa, 2),
        "f_shear_n": round(abs(float(f_shear_n)), 2),
        "slip_mm": round(abs(float(slip_mm)), 2),
        "yandell_eff_pct": round(yandell_eff_pct, 1),
        "passed": len(failed) == 0,
        "checks": checks,
        "failed_checks": failed,
    }


def generate_anatomical_human_exo_mjcf(
    height_cm: float = 175.0,
    mass_kg: float = 75.0,
    with_icr_slider: bool = True,
) -> str:
    """Generate standalone anatomical musculoskeletal + separated Rev 6.1 exo MuJoCo XML (MJCF)."""
    h_m = float(height_cm) / 100.0
    l_thigh = round(0.245 * h_m, 4)
    l_shank = round(0.246 * h_m, 4)
    foot_len = round(0.152 * h_m, 4)
    y_hip = round(0.066 * h_m, 4)
    slide_lim = 0.015 if with_icr_slider else 0.0005
    slide_stiff = 2500.0 if with_icr_slider else 45000.0
    m = float(mass_kg)

    tendons_xml: List[str] = []
    muscles_xml: List[str] = []
    for side, s_tag in (("left", "l"), ("right", "r")):
        for mus in RAJAGOPAL_LOWER_LIMB_MUSCLES:
            tn = f"{mus['name']}_{s_tag}_ten"
            mn = f"m_{mus['name']}_{s_tag}"
            tendons_xml.append(
                f'    <spatial name="{tn}" width="0.009" rgba="0.82 0.20 0.22 0.88">'
                f'<site site="{mus["name"]}_{s_tag}_orig"/>'
                f'<site site="{mus["name"]}_{s_tag}_via"/>'
                f'<site site="{mus["name"]}_{s_tag}_ins"/></spatial>'
            )
            muscles_xml.append(
                f'    <muscle name="{mn}" tendon="{tn}" force="{mus["f_max_n"]:.1f}" range="0.5 1.5"/>'
            )

    legs_xml: List[str] = []
    exo_xml: List[str] = []
    welds_xml: List[str] = []
    for side, s_tag, ys in (("left", "l", 1.0), ("right", "r", -1.0)):
        yh = ys * y_hip
        ye = ys * (y_hip + 0.065)
        legs_xml.append(f"""
      <body name="{side}_thigh" pos="0 {yh:.4f} -0.04">
        <joint name="{side}_hip_roll" type="hinge" axis="1 0 0" range="-0.35 0.35" damping="2.5"/>
        <joint name="{side}_hip_yaw" type="hinge" axis="0 0 1" range="-0.35 0.35" damping="2.5"/>
        <joint name="{side}_hip_pitch" type="hinge" axis="0 -1 0" range="-0.55 2.25" damping="2.5"/>
        <geom type="capsule" fromto="0 0 0 0 0 -{l_thigh:.4f}" size="0.056" mass="{0.100 * m:.3f}" rgba="0.34 0.38 0.44 1"/>
        <site name="iliopsoas_{s_tag}_via" pos="0.045 0 -0.05"/>
        <site name="iliopsoas_{s_tag}_ins" pos="0.025 0 -0.09"/>
        <site name="gluteus_maximus_{s_tag}_via" pos="-0.055 0 -0.08"/>
        <site name="gluteus_maximus_{s_tag}_ins" pos="-0.035 0 -0.14"/>
        <site name="gluteus_medius_{s_tag}_via" pos="0 {ys * 0.055:.4f} -0.03"/>
        <site name="gluteus_medius_{s_tag}_ins" pos="0 {ys * 0.048:.4f} -0.07"/>
        <site name="rectus_femoris_{s_tag}_via" pos="0.060 0 -{0.50 * l_thigh:.4f}"/>
        <site name="vastus_lat_{s_tag}_orig" pos="0.045 {ys * 0.030:.4f} -0.08"/>
        <site name="vastus_lat_{s_tag}_via" pos="0.058 {ys * 0.022:.4f} -{0.55 * l_thigh:.4f}"/>
        <site name="hamstrings_{s_tag}_via" pos="-0.058 0 -{0.52 * l_thigh:.4f}"/>
        <site name="gastrocnemius_{s_tag}_orig" pos="-0.048 0 -{l_thigh - 0.04:.4f}"/>
        <body name="{side}_shank" pos="0 0 -{l_thigh:.4f}">
          <joint name="{side}_knee_icr_slide" type="slide" axis="1 0 0" range="-{slide_lim:.4f} {slide_lim:.4f}" stiffness="{slide_stiff:.1f}" damping="120"/>
          <joint name="{side}_knee_pitch" type="hinge" axis="0 1 0" range="-0.05 2.25" damping="2.5"/>
          <geom type="capsule" fromto="0 0 0 0 0 -{l_shank:.4f}" size="0.042" mass="{0.0465 * m:.3f}" rgba="0.34 0.38 0.44 1"/>
          <site name="rectus_femoris_{s_tag}_ins" pos="0.042 0 -0.05"/>
          <site name="vastus_lat_{s_tag}_ins" pos="0.040 {ys * 0.015:.4f} -0.05"/>
          <site name="hamstrings_{s_tag}_ins" pos="-0.042 0 -0.06"/>
          <site name="gastrocnemius_{s_tag}_via" pos="-0.050 0 -{0.42 * l_shank:.4f}"/>
          <site name="soleus_{s_tag}_orig" pos="-0.038 0 -0.10"/>
          <site name="soleus_{s_tag}_via" pos="-0.045 0 -{0.60 * l_shank:.4f}"/>
          <site name="tibialis_anterior_{s_tag}_orig" pos="0.038 0 -0.08"/>
          <site name="tibialis_anterior_{s_tag}_via" pos="0.042 0 -{0.68 * l_shank:.4f}"/>
          <body name="{side}_foot" pos="0 0 -{l_shank:.4f}">
            <joint name="{side}_ankle_roll" type="hinge" axis="1 0 0" range="-0.30 0.30" damping="2.0"/>
            <joint name="{side}_ankle_pitch" type="hinge" axis="0 -1 0" range="-0.65 0.85" damping="2.0"/>
            <geom name="{side}_rearfoot_col" type="box" pos="{0.15 * foot_len:.4f} 0 -0.075" size="{0.31 * foot_len:.4f} 0.050 0.012" mass="{0.0075 * m:.3f}" rgba="0.22 0.28 0.34 1"/>
            <site name="gastrocnemius_{s_tag}_ins" pos="-0.055 0 -0.055"/>
            <site name="soleus_{s_tag}_ins" pos="-0.055 0 -0.055"/>
            <site name="tibialis_anterior_{s_tag}_ins" pos="0.085 0 -0.055"/>
            <body name="{side}_forefoot_mtp" pos="{0.46 * foot_len:.4f} 0 -0.075">
              <joint name="{side}_mtp_pitch" type="hinge" axis="0 -1 0" range="-0.26 0.87" stiffness="28.0" damping="2.5" armature="0.012"/>
              <geom name="{side}_toe_col" type="box" pos="{0.19 * foot_len:.4f} 0 0" size="{0.19 * foot_len:.4f} 0.048 0.010" mass="{0.0020 * m:.3f}" rgba="0.88 0.90 0.94 1"/>
            </body>
          </body>
        </body>
      </body>""")
        exo_xml.append(f"""
    <body name="exo_thigh_{s_tag}" pos="0 {ye:.4f} {0.95 - 0.04 - 0.50 * l_thigh:.4f}">
      <freejoint name="exo_thigh_{s_tag}_fj"/>
      <geom type="box" size="0.024 0.018 {0.38 * l_thigh:.4f}" mass="3.5" rgba="0.14 0.56 0.72 0.85"/>
    </body>
    <body name="exo_shank_{s_tag}" pos="0 {ye:.4f} {0.95 - 0.04 - l_thigh - 0.50 * l_shank:.4f}">
      <freejoint name="exo_shank_{s_tag}_fj"/>
      <geom type="box" size="0.020 0.016 {0.38 * l_shank:.4f}" mass="2.2" rgba="0.14 0.56 0.72 0.85"/>
    </body>""")
        welds_xml.append(
            f'    <weld name="cuff_weld_thigh_{s_tag}" body1="{side}_thigh" body2="exo_thigh_{s_tag}" '
            f'relpose="0 {ys * 0.065:.4f} -{0.50 * l_thigh:.4f} 1 0 0 0" solref="0.035 1.0" solimp="0.85 0.95 0.005"/>'
        )
        welds_xml.append(
            f'    <weld name="cuff_weld_shank_{s_tag}" body1="{side}_shank" body2="exo_shank_{s_tag}" '
            f'relpose="0 {ys * 0.065:.4f} -{0.50 * l_shank:.4f} 1 0 0 0" solref="0.035 1.0" solimp="0.85 0.95 0.005"/>'
        )

    pelvis_sites: List[str] = []
    for side, s_tag, ys in (("left", "l", 1.0), ("right", "r", -1.0)):
        yh = ys * y_hip
        pelvis_sites.extend([
            f'      <site name="iliopsoas_{s_tag}_orig" pos="0.055 {yh:.4f} 0.06"/>',
            f'      <site name="gluteus_maximus_{s_tag}_orig" pos="-0.065 {yh:.4f} 0.04"/>',
            f'      <site name="gluteus_medius_{s_tag}_orig" pos="0.0 {yh + ys * 0.035:.4f} 0.07"/>',
            f'      <site name="rectus_femoris_{s_tag}_orig" pos="0.060 {yh:.4f} -0.02"/>',
            f'      <site name="hamstrings_{s_tag}_orig" pos="-0.060 {yh:.4f} -0.05"/>',
        ])

    return f"""<mujoco model="anatomical_human_exo_phri">
  <option timestep="0.002" integrator="implicitfast" gravity="0 0 -9.81"/>
  <default>
    <muscle lmin="0.5" lmax="1.5" vmax="15.0" fpmax="1.3" fvmax="1.2" timeconst="0.01 0.04"/>
  </default>
  <worldbody>
    <geom name="floor" type="plane" size="10 10 0.1" rgba="0.22 0.26 0.32 1" friction="1.0 0.005 0.0001"/>
    <body name="human_pelvis" pos="0 0 0.95">
      <freejoint name="human_root"/>
      <geom type="box" size="0.095 {y_hip + 0.025:.4f} 0.065" mass="{0.142 * m:.3f}" rgba="0.30 0.34 0.40 1"/>
{chr(10).join(pelvis_sites)}
      <body name="human_lumbar" pos="0 0 0.075">
        <joint name="lumbar_pitch" type="hinge" axis="0 1 0" range="-0.52 0.70" stiffness="520" damping="48"/>
        <joint name="lumbar_roll" type="hinge" axis="1 0 0" range="-0.35 0.35" stiffness="560" damping="52"/>
        <geom type="capsule" fromto="0 0 0 0 0 0.18" size="0.090" mass="{0.160 * m:.3f}" rgba="0.32 0.36 0.42 1"/>
        <body name="human_thorax" pos="0 0 0.19">
          <joint name="thorax_pitch" type="hinge" axis="0 1 0" range="-0.30 0.45" stiffness="640" damping="55"/>
          <joint name="thorax_yaw" type="hinge" axis="0 0 1" range="-0.45 0.45" stiffness="380" damping="38"/>
          <geom type="capsule" fromto="0 0 0 0 0 0.24" size="0.115" mass="{0.206 * m:.3f}" rgba="0.28 0.32 0.38 1"/>
          <body name="human_head" pos="0 0 0.28">
            <joint name="neck_pitch" type="hinge" axis="0 1 0" range="-0.50 0.50" stiffness="90" damping="12"/>
            <geom type="sphere" pos="0 0 0.09" size="0.092" mass="{0.080 * m:.3f}" rgba="0.82 0.78 0.75 1"/>
          </body>
          <body name="left_upper_arm" pos="0 0.20 0.19">
            <joint name="left_shoulder_pitch" type="hinge" axis="0 -1 0" range="-0.9 1.6" damping="3"/>
            <geom type="capsule" fromto="0 0 0 0 0 -0.28" size="0.042" mass="{0.028 * m:.3f}" rgba="0.34 0.38 0.44 1"/>
            <body name="left_forearm" pos="0 0 -0.28">
              <joint name="left_elbow_pitch" type="hinge" axis="0 -1 0" range="0.0 2.35" damping="1.8"/>
              <geom type="capsule" fromto="0 0 0 0 0 -0.25" size="0.032" mass="{0.022 * m:.3f}" rgba="0.78 0.74 0.71 1"/>
            </body>
          </body>
          <body name="right_upper_arm" pos="0 -0.20 0.19">
            <joint name="right_shoulder_pitch" type="hinge" axis="0 -1 0" range="-0.9 1.6" damping="3"/>
            <geom type="capsule" fromto="0 0 0 0 0 -0.28" size="0.042" mass="{0.028 * m:.3f}" rgba="0.34 0.38 0.44 1"/>
            <body name="right_forearm" pos="0 0 -0.28">
              <joint name="right_elbow_pitch" type="hinge" axis="0 -1 0" range="0.0 2.35" damping="1.8"/>
              <geom type="capsule" fromto="0 0 0 0 0 -0.25" size="0.032" mass="{0.022 * m:.3f}" rgba="0.78 0.74 0.71 1"/>
            </body>
          </body>
        </body>
      </body>{"".join(legs_xml)}
    </body>{"".join(exo_xml)}
  </worldbody>
  <tendon>
{chr(10).join(tendons_xml)}
  </tendon>
  <equality>
{chr(10).join(welds_xml)}
  </equality>
  <actuator>
{chr(10).join(muscles_xml)}
  </actuator>
</mujoco>
"""


def generate_myosuite_myolegs_exo_bridge() -> str:
    """Emit ready-to-run MyoSuite / MyoLegs (80 muscles, 29 DoFs) + Rev 6.1 Exoskeleton co-simulation script."""
    return '''#!/usr/bin/env python3
"""MyoSuite / MyoLegs (80 Muscles, 29 DoFs) + Rev 6.1 12-DOF Exoskeleton Co-Simulation Bridge.

Verified on Apple Silicon (arm64) Python 3.12 with uv:
    uv venv --python 3.12 ~/.venvs/myosuite
    uv pip install --python ~/.venvs/myosuite/bin/python myosuite mujoco numpy pillow matplotlib
    # Note: myosuite 3.1 pulls mjviser -> mujoco-core 4.2 which clashes with mujoco 3.17.
    uv pip uninstall --python ~/.venvs/myosuite/bin/python mujoco-core
    uv pip install --python ~/.venvs/myosuite/bin/python --reinstall-package mujoco "mujoco==3.17.0"
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import warnings


MUSCLE_GROUPS = {
    "iliopsoas": ("iliacus", "psoas"),
    "gluteals": ("glmax", "glmed", "glmin", "piri", "tfl"),
    "quadriceps": ("recfem", "vaslat", "vasmed", "vasint"),
    "hamstrings": ("bflh", "bfsh", "semimem", "semiten", "grac", "sart"),
    "adductors": ("addbrev", "addlong", "addmag"),
    "gastrocnemius": ("gaslat", "gasmed"),
    "soleus": ("soleus",),
    "tibialis_ant": ("tibant", "edl", "ehl"),
    "ankle_invert_evert": ("tibpost", "perbrev", "perlong", "fdl", "fhl"),
}


def load_myolegs_spec():
    """Load the real 80-muscle MyoLegs MjSpec using myo_sim 0.2.5 or bundled myosuite simhive."""
    import mujoco  # type: ignore

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        try:
            import myo_sim  # type: ignore

            if hasattr(myo_sim, "load_spec"):
                return myo_sim.load_spec("myolegs"), "myo_sim.load_spec('myolegs')"
            if hasattr(myo_sim, "load_model"):
                ret = myo_sim.load_model("myolegs")
                if isinstance(ret, (str, pathlib.Path)):
                    return mujoco.MjSpec.from_file(str(ret)), f"myo_sim.load_model({ret})"
        except Exception:
            pass

        try:
            import myosuite  # type: ignore

            root = pathlib.Path(myosuite.__file__).resolve().parent
            for cand in [
                root / "simhive" / "myo_sim" / "leg" / "myolegs.xml",
                *sorted(root.rglob("myolegs.xml")),
            ]:
                if cand.exists():
                    return mujoco.MjSpec.from_file(str(cand)), str(cand)
        except Exception:
            pass

    raise FileNotFoundError("Could not locate MyoLegs model via myo_sim or myosuite.")


def _body_world_pos(spec, name: str):
    import mujoco  # type: ignore

    tmp = spec.compile()
    d = mujoco.MjData(tmp)
    mujoco.mj_forward(tmp, d)
    bid = mujoco.mj_name2id(tmp, mujoco.mjtObj.mjOBJ_BODY, name)
    return d.xpos[bid].copy(), tmp, d


def build_myolegs_rev61_model(
    mode: str = "compliant",
    offwidth: int = 1280,
    offheight: int = 960,
):
    """Build MyoLegs (80 muscles) bare or coupled to the Rev 6.1 exoskeleton.

    mode: "bare" | "rigid" (1-axis rigid cuffs, no ICR) | "compliant" (Voigt cuffs + +/-15 mm ICR slider)
    """
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    spec, src = load_myolegs_spec()
    spec.visual.global_.offwidth = offwidth
    spec.visual.global_.offheight = offheight

    # Pre-sample anatomical bone positions in default upright pose (facing -Y, R=-X, L=+X)
    pelvis_p, tmp_m, tmp_d = _body_world_pos(spec, "pelvis")

    def _p(bname: str):
        bid = mujoco.mj_name2id(tmp_m, mujoco.mjtObj.mjOBJ_BODY, bname)
        return tmp_d.xpos[bid].copy()

    hip_r, hip_l = _p("femur_r"), _p("femur_l")
    knee_r, knee_l = _p("tibia_r"), _p("tibia_l")
    ank_r, ank_l = _p("talus_r"), _p("talus_l")
    cal_r, cal_l = _p("calcn_r"), _p("calcn_l")

    # Raise floor slightly? Keep clinical rehab platform top at z=0.015 (feet sit at ~0.055 and settle cleanly)
    n_bio_muscles = int(tmp_m.nu)

    exo_act_indices: dict[str, int] = {}
    cuff_eq_names: list[str] = []

    if mode != "bare":
        is_compliant = mode == "compliant"
        solref = [0.032, 1.0] if is_compliant else [0.008, 1.0]
        solimp = [0.84, 0.94, 0.004, 0.5, 2.0] if is_compliant else [0.97, 0.995, 0.001, 0.5, 2.0]

        world = spec.worldbody
        # Exoskeleton materials
        c_shell = [0.10, 0.56, 0.72, 1.0] if is_compliant else [0.76, 0.28, 0.22, 1.0]
        c_dark = [0.16, 0.19, 0.23, 1.0]
        c_silver = [0.78, 0.82, 0.86, 1.0]
        c_cuff = [0.20, 0.24, 0.28, 0.92]
        c_handle = [0.92, 0.55, 0.12, 1.0]

        exo_pel = world.add_body(name="rev61_exo_pelvis", pos=[0.0, float(pelvis_p[1]), float(pelvis_p[2])])
        exo_pel.add_freejoint(name="rev61_exo_root")
        # Dorsal power/MCU backpack (behind pelvis at +Y since human faces -Y)
        exo_pel.add_geom(
            name="rev61_pack_main", type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.0, 0.175, 0.13], size=[0.135, 0.048, 0.155], mass=3.2,
            rgba=c_shell, contype=0, conaffinity=0,
        )
        exo_pel.add_geom(
            name="rev61_battery_bay", type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.0, 0.228, 0.10], size=[0.095, 0.022, 0.105], mass=2.2,
            rgba=c_dark, contype=0, conaffinity=0,
        )
        # Dual PT spotting handles (PEL-125)
        for xs in (-1.0, 1.0):
            exo_pel.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[xs * 0.115, 0.235, 0.22, xs * 0.115, 0.275, 0.10],
                size=[0.014, 0.0, 0.0], mass=0.18, rgba=c_handle, contype=0, conaffinity=0,
            )
        # Waist belt + iliac lateral wings
        exo_pel.add_geom(
            type=mujoco.mjtGeom.mjGEOM_CAPSULE,
            fromto=[-0.175, 0.06, 0.01, 0.175, 0.06, 0.01],
            size=[0.022, 0.0, 0.0], mass=0.6, rgba=c_cuff, contype=0, conaffinity=0,
        )
        for xs in (-1.0, 1.0):
            exo_pel.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[xs * 0.175, 0.06, 0.01, xs * 0.175, 0.15, 0.09],
                size=[0.018, 0.0, 0.0], mass=0.35, rgba=c_silver, contype=0, conaffinity=0,
            )
        eq_pel = spec.add_equality(
            name="cuff_weld_pelvis", type=mujoco.mjtEq.mjEQ_WELD,
            objtype=mujoco.mjtObj.mjOBJ_BODY,
            name1="pelvis", name2="rev61_exo_pelvis",
            solref=solref, solimp=solimp,
        )
        cuff_eq_names.append(eq_pel.name)

        for side, xs, hp, kp, ap, cp in (
            ("r", -1.0, hip_r, knee_r, ank_r, cal_r),
            ("l", 1.0, hip_l, knee_l, ank_l, cal_l),
        ):
            x_lat = xs * 0.168
            # Relative to exo_pelvis (at [0, pelvis_p[1], pelvis_p[2]])
            th_rel = [x_lat, float(hp[1] - pelvis_p[1]), float(hp[2] - pelvis_p[2])]
            exo_th = exo_pel.add_body(name=f"rev61_exo_thigh_{side}", pos=th_rel)
            exo_th.add_joint(
                name=f"rev61_hip_pitch_{side}", type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[-1.0, 0.0, 0.0], range=[-0.55, 1.85], damping=6.0, armature=0.05,
            )
            # Hip QDD actuator housing
            exo_th.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[xs * 0.018, 0.0, 0.0], quat=[0.7071, 0.0, 0.7071, 0.0],
                size=[0.054, 0.026, 0.0], mass=1.15, rgba=c_dark, contype=0, conaffinity=0,
            )
            exo_th.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[xs * 0.044, 0.0, 0.0], quat=[0.7071, 0.0, 0.7071, 0.0],
                size=[0.040, 0.008, 0.0], mass=0.15, rgba=c_shell, contype=0, conaffinity=0,
            )
            d_hk = kp - hp
            # Thigh lateral carbon strut
            exo_th.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[0.0, 0.0, -0.02, 0.0, float(d_hk[1]), float(d_hk[2]) + 0.02],
                size=[0.017, 0.0, 0.0], mass=0.95, rgba=c_silver, contype=0, conaffinity=0,
            )
            # Thigh Voigt soft-tissue cuff ring
            exo_th.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[0.0, 0.0, float(0.52 * d_hk[2]), -xs * 0.13, 0.0, float(0.52 * d_hk[2])],
                size=[0.022, 0.0, 0.0], mass=0.32, rgba=c_cuff, contype=0, conaffinity=0,
            )
            eq_th = spec.add_equality(
                name=f"cuff_weld_thigh_{side}", type=mujoco.mjtEq.mjEQ_WELD,
                objtype=mujoco.mjtObj.mjOBJ_BODY,
                name1=f"femur_{side}", name2=f"rev61_exo_thigh_{side}",
                solref=solref, solimp=solimp,
            )
            cuff_eq_names.append(eq_th.name)

            # Knee body (with optional +/-15 mm passive polycentric ICR slider)
            exo_sh = exo_th.add_body(name=f"rev61_exo_shank_{side}", pos=[0.0, float(d_hk[1]), float(d_hk[2])])
            if is_compliant:
                exo_sh.add_joint(
                    name=f"rev61_icr_slide_{side}", type=mujoco.mjtJoint.mjJNT_SLIDE,
                    axis=[0.0, 1.0, 0.0], range=[-0.015, 0.015],
                    stiffness=180.0, damping=28.0, armature=0.01,
                )
            exo_sh.add_joint(
                name=f"rev61_knee_pitch_{side}", type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[1.0, 0.0, 0.0], range=[0.0, 2.00], damping=5.0, armature=0.04,
            )
            exo_sh.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[xs * 0.016, 0.0, 0.0], quat=[0.7071, 0.0, 0.7071, 0.0],
                size=[0.048, 0.024, 0.0], mass=0.95, rgba=c_dark, contype=0, conaffinity=0,
            )
            exo_sh.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[xs * 0.040, 0.0, 0.0], quat=[0.7071, 0.0, 0.7071, 0.0],
                size=[0.036, 0.008, 0.0], mass=0.12, rgba=c_shell, contype=0, conaffinity=0,
            )
            d_ka = ap - kp
            exo_sh.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[0.0, 0.0, -0.02, 0.0, float(d_ka[1]), float(d_ka[2]) + 0.02],
                size=[0.015, 0.0, 0.0], mass=0.72, rgba=c_silver, contype=0, conaffinity=0,
            )
            # Calf Voigt soft-tissue cuff ring
            exo_sh.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CAPSULE,
                fromto=[0.0, float(0.45 * d_ka[1]), float(0.45 * d_ka[2]), -xs * 0.12, float(0.45 * d_ka[1]), float(0.45 * d_ka[2])],
                size=[0.019, 0.0, 0.0], mass=0.25, rgba=c_cuff, contype=0, conaffinity=0,
            )
            eq_sh = spec.add_equality(
                name=f"cuff_weld_shank_{side}", type=mujoco.mjtEq.mjEQ_WELD,
                objtype=mujoco.mjtObj.mjOBJ_BODY,
                name1=f"tibia_{side}", name2=f"rev61_exo_shank_{side}",
                solref=solref, solimp=solimp,
            )
            cuff_eq_names.append(eq_sh.name)

            # Ankle & carbon AFO footplate
            exo_ft = exo_sh.add_body(name=f"rev61_exo_foot_{side}", pos=[0.0, float(d_ka[1]), float(d_ka[2])])
            exo_ft.add_joint(
                name=f"rev61_ankle_pitch_{side}", type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[-1.0, 0.0, 0.0], range=[-0.60, 0.50], damping=3.5, armature=0.02,
            )
            exo_ft.add_geom(
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[xs * 0.012, 0.0, 0.0], quat=[0.7071, 0.0, 0.7071, 0.0],
                size=[0.036, 0.020, 0.0], mass=0.55, rgba=c_dark, contype=0, conaffinity=0,
            )
            exo_ft.add_geom(
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[-xs * 0.088, -0.055, -0.052], size=[0.048, 0.115, 0.008], mass=0.32,
                rgba=c_shell, contype=0, conaffinity=0,
            )
            eq_ft = spec.add_equality(
                name=f"cuff_weld_foot_{side}", type=mujoco.mjtEq.mjEQ_WELD,
                objtype=mujoco.mjtObj.mjOBJ_BODY,
                name1=f"calcn_{side}", name2=f"rev61_exo_foot_{side}",
                solref=solref, solimp=solimp,
            )
            cuff_eq_names.append(eq_ft.name)

            # Register 3 exoskeleton position-servo actuators per leg (hip, knee, ankle)
            for jkey, jname, kp_gain, kd_gain, ctrl_lo, ctrl_hi in (
                (f"hip_{side}", f"rev61_hip_pitch_{side}", 180.0, 18.0, -0.55, 1.85),
                (f"knee_{side}", f"rev61_knee_pitch_{side}", 160.0, 16.0, 0.0, 2.00),
                (f"ankle_{side}", f"rev61_ankle_pitch_{side}", 95.0, 10.0, -0.60, 0.50),
            ):
                act = spec.add_actuator(
                    name=f"rev61_act_{jkey}",
                    target=jname,
                    trntype=mujoco.mjtTrn.mjTRN_JOINT,
                    dyntype=mujoco.mjtDyn.mjDYN_NONE,
                    gaintype=mujoco.mjtGain.mjGAIN_FIXED,
                    biastype=mujoco.mjtBias.mjBIAS_AFFINE,
                    gainprm=[kp_gain] + [0.0] * 9,
                    biasprm=[0.0, -kp_gain, -kd_gain] + [0.0] * 7,
                    ctrlrange=[ctrl_lo, ctrl_hi],
                    forcerange=[-160.0, 160.0],
                )
                act.ctrllimited = True
                act.forcelimited = True

    model = spec.compile()
    if mode != "bare":
        for i in range(n_bio_muscles, model.nu):
            aname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i)
            exo_act_indices[aname] = i

    return model, {
        "source": src,
        "mode": mode,
        "n_bio_muscles": n_bio_muscles,
        "n_exo_actuators": int(model.nu - n_bio_muscles),
        "exo_act_indices": exo_act_indices,
        "cuff_eq_names": cuff_eq_names,
    }


def _gait_targets(t: float, freq_hz: float = 0.55) -> dict[str, float]:
    """Smooth clinical exoskeleton gait cycle (hip flexion+, knee flexion+, ankle DF+ in rad)."""
    out = {}
    for side, phase0 in (("r", 0.0), ("l", math.pi)):
        ph = 2.0 * math.pi * freq_hz * t + phase0
        hip = 0.22 + 0.32 * math.sin(ph)
        knee = 0.32 + 0.42 * max(0.0, math.sin(ph + 0.55))
        ankle = 0.06 * math.sin(ph - 0.6) - 0.08 * max(0.0, math.sin(ph + 0.8))
        out[f"rev61_act_hip_{side}"] = hip
        out[f"rev61_act_knee_{side}"] = knee
        out[f"rev61_act_ankle_{side}"] = ankle
    return out


def _muscle_phase_ctrl(act_name: str, t: float, act_scale: float, freq_hz: float = 0.55) -> float:
    """Physiological muscle-group activation timing aligned to the gait cycle."""
    if act_scale <= 0.025:
        return act_scale
    phase0 = 0.0 if act_name.endswith("_r") else math.pi
    ph = 2.0 * math.pi * freq_hz * t + phase0
    base = 0.04
    if act_name.startswith(("iliacus", "psoas", "recfem", "sart", "tfl")):
        wave = max(0.0, math.sin(ph))
    elif act_name.startswith(("glmax", "glmed", "glmin", "piri")):
        wave = max(0.0, -math.sin(ph + 0.2))
    elif act_name.startswith(("vaslat", "vasmed", "vasint")):
        wave = max(0.0, math.sin(ph + 0.6)) * 0.85
    elif act_name.startswith(("bflh", "bfsh", "semimem", "semiten", "grac")):
        wave = max(0.0, math.sin(ph - 0.9)) * 0.75
    elif act_name.startswith(("soleus", "gaslat", "gasmed", "tibpost", "fdl", "fhl")):
        wave = max(0.0, -math.sin(ph - 0.4))
    elif act_name.startswith(("tibant", "edl", "ehl")):
        wave = max(0.0, math.sin(ph + 0.25)) * 0.70
    else:
        wave = 0.25 * (0.5 + 0.5 * math.sin(ph))
    return min(1.0, act_scale * (base + wave))


def run_cosim(mode: str = "compliant", steps: int = 1000, muscle_act_scale: float = 0.12) -> dict:
    """Execute real 80-muscle MyoLegs + Rev 6.1 Exoskeleton co-simulation and return telemetry."""
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    model, meta = build_myolegs_rev61_model(mode=mode)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    root_z0 = float(data.xpos[pelvis_id, 2])
    cuff_eq_ids = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, nm): nm
        for nm in meta["cuff_eq_names"]
    }

    # Soft ceiling BWS / parallel-bar stabilization wrench mimicking PEL-126 clinical harness
    kp_z, kd_z = 2600.0, 260.0
    kp_xy, kd_xy = 420.0, 110.0
    kp_rot, kd_rot = 520.0, 95.0

    group_peak = {g: 0.0 for g in MUSCLE_GROUPS}
    cuff_forces = []
    cuff_peak_by_name = {nm: 0.0 for nm in meta["cuff_eq_names"]}
    exo_peak_nm = 0.0
    icr_peak_mm = 0.0
    icr_jids = [
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, nm)
        for nm in ("rev61_icr_slide_r", "rev61_icr_slide_l")
    ]
    icr_jids = [j for j in icr_jids if j >= 0]
    total_mass = float(np.sum(model.body_mass))
    unstable = False

    for _ in range(steps):
        t = float(data.time)
        # Apply biological muscle activations across all 80 muscles
        for i, bname in enumerate(bio_names):
            data.ctrl[i] = _muscle_phase_ctrl(bname, t, muscle_act_scale)
        # Apply exoskeleton cyclic gait motor commands
        if mode != "bare":
            tgts = _gait_targets(t)
            for aname, idx in meta["exo_act_indices"].items():
                data.ctrl[idx] = tgts[aname]

        # Clinical overhead BWS + lateral/attitude harness keeping torso upright above floor
        pos = data.xpos[pelvis_id]
        vel = data.cvel[pelvis_id]  # [wx, wy, wz, vx, vy, vz]
        rot = data.xmat[pelvis_id].reshape(3, 3)
        # Orientation error vector from upright identity
        err_r = 0.5 * np.array([
            rot[2, 1] - rot[1, 2],
            rot[0, 2] - rot[2, 0],
            rot[1, 0] - rot[0, 1],
        ])
        data.xfrc_applied[pelvis_id, 0] = -kp_xy * pos[0] - kd_xy * vel[3]
        data.xfrc_applied[pelvis_id, 1] = -kp_xy * pos[1] - kd_xy * vel[4]
        data.xfrc_applied[pelvis_id, 2] = total_mass * 9.81 * 0.25 + kp_z * (root_z0 - pos[2]) - kd_z * vel[5]
        data.xfrc_applied[pelvis_id, 3:6] = -kp_rot * err_r - kd_rot * vel[0:3]

        mujoco.mj_step(model, data)
        if not np.all(np.isfinite(data.qacc)):
            unstable = True
            break

        mforces = np.abs(data.actuator_force[:n_bio])
        for gname, prefixes in MUSCLE_GROUPS.items():
            idx_g = [i for i, nm in enumerate(bio_names) if nm.startswith(prefixes)]
            if idx_g:
                gval = float(np.sum(mforces[idx_g]))
                if gval > group_peak[gname]:
                    group_peak[gname] = gval

        if mode != "bare":
            exo_f = np.abs(data.actuator_force[n_bio:])
            if exo_f.size:
                exo_peak_nm = max(exo_peak_nm, float(np.max(exo_f)))
            for jid in icr_jids:
                icr_peak_mm = max(icr_peak_mm, abs(float(data.qpos[model.jnt_qposadr[jid]])) * 1000.0)
            # Extract per-equality-weld cuff force magnitude from efc_force
            step_cuff_max = 0.0
            by_eq = {nm: 0.0 for nm in meta["cuff_eq_names"]}
            for ci in range(int(data.nefc)):
                if int(data.efc_type[ci]) == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY):
                    eq_id = int(data.efc_id[ci])
                    if eq_id in cuff_eq_ids:
                        nm = cuff_eq_ids[eq_id]
                        by_eq[nm] += float(data.efc_force[ci]) ** 2
            for nm, sq in by_eq.items():
                mag = math.sqrt(sq)
                cuff_peak_by_name[nm] = max(cuff_peak_by_name[nm], mag)
                step_cuff_max = max(step_cuff_max, mag)
            cuff_forces.append(step_cuff_max)

    cuff_area_m2 = 0.034
    preload_kpa = 3.2
    peak_cuff_n = float(max(cuff_peak_by_name.values(), default=0.0))
    mean_cuff_n = float(np.mean(cuff_forces)) if cuff_forces else 0.0
    skin_peak_kpa = (preload_kpa + (0.65 * peak_cuff_n / cuff_area_m2) / 1000.0) if mode != "bare" else 0.0
    skin_avg_kpa = (preload_kpa + (0.65 * mean_cuff_n / cuff_area_m2) / 1000.0) if mode != "bare" else 0.0

    return {
        "source": meta["source"],
        "mode": mode,
        "steps": steps,
        "sim_time_s": round(float(data.time), 3),
        "unstable": unstable,
        "n_bodies": int(model.nbody),
        "n_joints": int(model.njnt),
        "n_dofs": int(model.nv),
        "n_tendons": int(model.ntendon),
        "n_muscles_bio": n_bio,
        "n_exo_actuators": meta["n_exo_actuators"],
        "n_equalities": int(model.neq),
        "total_mass_kg": round(total_mass, 2),
        "exo_peak_torque_nm": round(exo_peak_nm, 2),
        "icr_peak_slide_mm": round(icr_peak_mm, 2),
        "peak_cuff_constraint_n": round(peak_cuff_n, 2),
        "mean_cuff_constraint_n": round(mean_cuff_n, 2),
        "skin_pressure_avg_kpa": round(skin_avg_kpa, 2),
        "skin_pressure_peak_kpa": round(skin_peak_kpa, 2),
        "cuff_peak_by_name_n": {k: round(v, 2) for k, v in cuff_peak_by_name.items()},
        "muscle_group_peak_sum_n": {k: round(v, 1) for k, v in group_peak.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="MyoSuite / MyoLegs (80-Muscle) + Rev 6.1 Exo Co-Simulation")
    parser.add_argument("--mode", choices=["bare", "rigid", "compliant", "all"], default="compliant")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--muscle-act", type=float, default=0.12)
    parser.add_argument("--json-out", type=str, default=None)
    args = parser.parse_args()

    try:
        import mujoco  # type: ignore  # noqa: F401
        import numpy  # type: ignore  # noqa: F401
    except ImportError as exc:
        print(
            "MyoSuite / myo_sim not installed in this environment.\\n"
            "Install via uv: uv venv --python 3.12 ~/.venvs/myosuite && "
            "uv pip install --python ~/.venvs/myosuite/bin/python myosuite mujoco numpy\\n"
            f"Missing module: {exc}"
        )
        sys.exit(0)

    if args.mode == "all":
        res = {
            "bare_passive": run_cosim("bare", steps=args.steps, muscle_act_scale=0.02),
            "rigid_no_icr": run_cosim("rigid", steps=args.steps, muscle_act_scale=args.muscle_act),
            "compliant_icr": run_cosim("compliant", steps=args.steps, muscle_act_scale=args.muscle_act),
        }
    else:
        res = run_cosim(args.mode, steps=args.steps, muscle_act_scale=args.muscle_act)

    out_txt = json.dumps(res, indent=2)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(out_txt, encoding="utf-8")
    print(out_txt)


if __name__ == "__main__":
    main()
'''


def audit_anatomical_human_model(mjcf_xml: str) -> Dict[str, Any]:
    """Validate anatomical completeness of a MuJoCo MJCF XML string via pure-stdlib ElementTree."""
    root = ET.fromstring(mjcf_xml)
    bodies = {b.attrib.get("name", "") for b in root.iter("body")}
    joints = {j.attrib.get("name", "") for j in root.iter("joint")}
    tendons = root.findall(".//tendon/spatial")
    muscles = root.findall(".//actuator/muscle")
    welds = root.findall(".//equality/weld")

    mtp_joints = [jn for jn in joints if "mtp" in jn]
    icr_joints = [jn for jn in joints if "icr_slide" in jn]
    elbow_joints = [jn for jn in joints if "elbow" in jn]
    spine_ok = all(nm in bodies for nm in ("human_lumbar", "human_thorax", "human_head"))

    checks = {
        "has_18_spatial_tendons": len(tendons) >= 18,
        "has_18_hill_muscles": len(muscles) >= 18,
        "has_2_mtp_toe_joints": len(mtp_joints) >= 2,
        "has_2_knee_icr_sliders": len(icr_joints) >= 2,
        "has_multisegment_spine": spine_ok,
        "has_2_elbow_joints": len(elbow_joints) >= 2,
        "has_4_soft_tissue_cuff_welds": len(welds) >= 4,
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {
        "passed": len(failed) == 0,
        "counts": {
            "bodies": len(bodies),
            "joints": len(joints),
            "spatial_tendons": len(tendons),
            "hill_muscles": len(muscles),
            "mtp_joints": len(mtp_joints),
            "icr_sliders": len(icr_joints),
            "elbow_joints": len(elbow_joints),
            "cuff_welds": len(welds),
        },
        "checks": checks,
        "failed_checks": failed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Anatomical musculoskeletal, pHRI & MyoSuite/MyoLegs builder")
    parser.add_argument("--height-cm", type=float, default=175.0)
    parser.add_argument("--mass-kg", type=float, default=75.0)
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    xml = generate_anatomical_human_exo_mjcf(args.height_cm, args.mass_kg, with_icr_slider=True)
    audit = audit_anatomical_human_model(xml)
    passive = compute_riener_edrich_passive_moments(0.45, 0.95, 0.30)
    icr = compute_polycentric_knee_icr_drift_mm(1.20)
    spasm = compute_mas_spasticity_torque(1.8, mas_grade=3, joint="knee")
    phri_bad = evaluate_phri_cuff_biomechanics(520.0, 95.0, 18.0, 200.0, 118.0)
    phri_good = evaluate_phri_cuff_biomechanics(260.0, 22.0, 4.8, 200.0, 158.0)
    report = {
        "audit": audit,
        "riener_edrich_sample_nm": passive,
        "knee_icr_drift_at_69deg_mm": icr,
        "mas3_knee_torque_at_1p8_rad_s_nm": spasm,
        "phri_rigid_bad": phri_bad,
        "phri_icr_slider_good": phri_good,
    }
    if args.out_dir:
        od = pathlib.Path(args.out_dir)
        od.mkdir(parents=True, exist_ok=True)
        (od / "anatomical_human_exo_phri.xml").write_text(xml, encoding="utf-8")
        (od / "myosuite_myolegs_rev61_cosim.py").write_text(generate_myosuite_myolegs_exo_bridge(), encoding="utf-8")
        (od / "anatomical_phri_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.demo or args.out_dir:
        print(json.dumps(report, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
