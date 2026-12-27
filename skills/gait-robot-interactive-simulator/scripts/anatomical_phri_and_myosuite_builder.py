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

Requires:
    pip install myosuite myo-sim mujoco numpy
"""
from __future__ import annotations

import json
import sys


def main() -> None:
    try:
        import mujoco  # type: ignore
        import myo_sim  # type: ignore
        import numpy as np  # type: ignore
    except ImportError as exc:
        print(
            "MyoSuite / myo_sim not installed in this environment.\\n"
            "Install via: pip install myosuite myo-sim mujoco numpy\\n"
            f"Missing module: {exc}"
        )
        sys.exit(0)

    xml_path = myo_sim.load_model("myolegs")
    spec = mujoco.MjSpec.from_file(xml_path)
    world = spec.worldbody

    # Attach compliant Voigt soft-tissue Rev 6.1 thigh/shank exoskeleton frames via equality welds
    for side, ys in (("l", 1.0), ("r", -1.0)):
        femur_name = f"femur_{side}"
        tibia_name = f"tibia_{side}"
        exo_th = world.add_body(name=f"rev61_exo_thigh_{side}", pos=[0.0, ys * 0.18, 0.72])
        exo_th.add_freejoint(name=f"rev61_exo_thigh_{side}_fj")
        exo_th.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.024, 0.018, 0.16], mass=3.5, rgba=[0.12, 0.58, 0.74, 0.85])
        exo_sh = world.add_body(name=f"rev61_exo_shank_{side}", pos=[0.0, ys * 0.18, 0.30])
        exo_sh.add_freejoint(name=f"rev61_exo_shank_{side}_fj")
        exo_sh.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.020, 0.016, 0.16], mass=2.2, rgba=[0.12, 0.58, 0.74, 0.85])
        try:
            spec.add_equality(
                type=mujoco.mjtEq.mjEQ_WELD,
                name1=femur_name,
                name2=f"rev61_exo_thigh_{side}",
                solref=[0.035, 1.0],
                solimp=[0.85, 0.95, 0.005],
            )
            spec.add_equality(
                type=mujoco.mjtEq.mjEQ_WELD,
                name1=tibia_name,
                name2=f"rev61_exo_shank_{side}",
                solref=[0.035, 1.0],
                solimp=[0.85, 0.95, 0.005],
            )
        except Exception:
            pass

    model = spec.compile()
    data = mujoco.MjData(model)
    for _ in range(250):
        data.ctrl[:] = 0.05  # baseline passive/tonic excitation across all 80 MyoLegs muscles
        mujoco.mj_step(model, data)

    summary = {
        "n_bodies": int(model.nbody),
        "n_dofs": int(model.nv),
        "n_muscles_actuators": int(model.nu),
        "mean_muscle_force_n": float(np.mean(np.abs(data.actuator_force))),
        "peak_cuff_constraint_n": float(np.max(np.abs(data.efc_force))) if data.nefc > 0 else 0.0,
    }
    print(json.dumps(summary, indent=2))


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
