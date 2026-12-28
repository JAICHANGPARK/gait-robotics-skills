#!/usr/bin/env python3
"""7-Principle Biomechanical Gait Motion Synthesizer & Automated Quality Auditor.

Pure Python 3 standard library only (zero third-party imports).

Implements all 7 motion-realism principles for wearable gait-robot simulations:
  1. Literature-grounded biomechanics contract (Perry & Burnfield 2010, Winter 2009,
     Saunders/Inman/Eberhart 1953, Murray 1967, Kuhtz-Buschbeck & Jing 2012)
  2. Explicit per-motion gait parameters (cadence, stride, lean, sway, clearances)
  3. Full-body anatomical ROM limits (spine, neck, shoulder, elbow, wrist, hip, knee, ankle)
  4. Hybrid Stance-IK (pinned ground anchor, <1 mm slip) + Swing-FK with C1 Hermite continuity
  5. Pelvis <-> thorax counter-rotation + vestibulo-ocular (VOR) head stabilization
  6. Hierarchical arm follow-through phase lag (shoulder -> elbow -> wrist)
  7. Automated quality audit (foot slip, joint pop, ROM, loop C1 continuity, counter-rot, lag)

Usage:
  uv run python skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py --demo
  uv run python skills/gait-robot-interactive-simulator/scripts/biomechanical_gait_motion_engine.py --profile healthy_normal --json-out out.json
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
from typing import Any, Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Principle 1: Literature-Grounded Biomechanics Research Contract
# ---------------------------------------------------------------------------
BIOMECHANICS_LITERATURE_SPEC: Dict[str, Any] = {
    "references": [
        "Perry & Burnfield (2010) Gait Analysis: Normal and Pathological Function (2nd ed.)",
        "Winter (2009) Biomechanics and Motor Control of Human Movement (4th ed.)",
        "Saunders, Inman & Eberhart (1953) The Major Determinants in Normal and Pathological Gait",
        "Murray, Sepic & Barnard (1967) Patterns of Sagittal Rotation of the Upper Limbs in Walking",
        "Kuhtz-Buschbeck & Jing (2012) Activity of Upper Limb Muscles During Human Walking",
        "Louie, Eng & Lam (2015) Gait Speed Using Powered Robotic Exoskeletons After SCI",
    ],
    "rancho_8_phases": [
        {"name": "Initial Contact (IC)", "start_pct": 0, "end_pct": 2},
        {"name": "Loading Response (LR)", "start_pct": 2, "end_pct": 12},
        {"name": "Mid Stance (MSt)", "start_pct": 12, "end_pct": 31},
        {"name": "Terminal Stance (TSt)", "start_pct": 31, "end_pct": 50},
        {"name": "Pre-Swing (PSw)", "start_pct": 50, "end_pct": 62},
        {"name": "Initial Swing (ISw)", "start_pct": 62, "end_pct": 75},
        {"name": "Mid Swing (MSw)", "start_pct": 75, "end_pct": 87},
        {"name": "Terminal Swing (TSw)", "start_pct": 87, "end_pct": 100},
    ],
    "coordination_targets": {
        "pelvis_thorax_counter_yaw_deg": 180.0,
        "head_vor_stabilization_gain_range": [0.75, 0.88],
        "shoulder_to_elbow_lag_deg_range": [15.0, 32.0],
        "elbow_to_wrist_lag_deg_range": [12.0, 28.0],
        "stance_foot_slip_limit_mm": 3.0,
        "loop_pos_continuity_limit_deg": 0.5,
    },
}

# ---------------------------------------------------------------------------
# Principle 2: Per-Motion Gait Parameter Profiles
# ---------------------------------------------------------------------------
GAIT_BIOMECHANICAL_PROFILES: Dict[str, Dict[str, float]] = {
    "healthy_normal": {
        "cadence_spm": 112.0,
        "stride_length_m": 1.32,
        "gait_speed_mps": 1.23,
        "stance_ratio": 0.60,
        "double_support_ratio": 0.20,
        "trunk_forward_lean_deg": 4.5,
        "pelvis_yaw_amp_deg": 5.5,
        "thorax_counter_yaw_amp_deg": 6.0,
        "thorax_lag_deg": 8.0,
        "pelvis_obliquity_amp_deg": 4.5,
        "pelvis_pitch_amp_deg": 2.0,
        "head_stabilization_gain": 0.84,
        "shoulder_swing_amp_deg": 22.0,
        "elbow_base_flex_deg": 24.0,
        "elbow_swing_amp_deg": 14.0,
        "elbow_phase_lag_deg": 22.0,
        "wrist_flex_amp_deg": 12.0,
        "wrist_dev_amp_deg": 5.5,
        "wrist_phase_lag_deg": 42.0,
        "swing_knee_peak_deg": 60.0,
        "swing_clearance_m": 0.032,
        "com_vert_amp_m": 0.021,
    },
    "complete_sci_exo": {
        "cadence_spm": 40.8,
        "stride_length_m": 0.76,
        "gait_speed_mps": 0.26,
        "stance_ratio": 0.68,
        "double_support_ratio": 0.36,
        "trunk_forward_lean_deg": 7.5,
        "pelvis_yaw_amp_deg": 4.5,
        "thorax_counter_yaw_amp_deg": 5.0,
        "thorax_lag_deg": 10.0,
        "pelvis_obliquity_amp_deg": 3.5,
        "pelvis_pitch_amp_deg": 2.2,
        "head_stabilization_gain": 0.82,
        "shoulder_swing_amp_deg": 16.0,
        "elbow_base_flex_deg": 28.0,
        "elbow_swing_amp_deg": 10.0,
        "elbow_phase_lag_deg": 21.0,
        "wrist_flex_amp_deg": 9.0,
        "wrist_dev_amp_deg": 4.5,
        "wrist_phase_lag_deg": 39.0,
        "swing_knee_peak_deg": 58.0,
        "swing_clearance_m": 0.042,
        "com_vert_amp_m": 0.015,
    },
    "incomplete_sci_aan": {
        "cadence_spm": 58.0,
        "stride_length_m": 0.92,
        "gait_speed_mps": 0.44,
        "stance_ratio": 0.65,
        "double_support_ratio": 0.30,
        "trunk_forward_lean_deg": 6.5,
        "pelvis_yaw_amp_deg": 5.0,
        "thorax_counter_yaw_amp_deg": 5.5,
        "thorax_lag_deg": 9.0,
        "pelvis_obliquity_amp_deg": 4.0,
        "pelvis_pitch_amp_deg": 2.1,
        "head_stabilization_gain": 0.82,
        "shoulder_swing_amp_deg": 18.0,
        "elbow_base_flex_deg": 26.0,
        "elbow_swing_amp_deg": 12.0,
        "elbow_phase_lag_deg": 22.0,
        "wrist_flex_amp_deg": 10.5,
        "wrist_dev_amp_deg": 5.0,
        "wrist_phase_lag_deg": 41.0,
        "swing_knee_peak_deg": 58.0,
        "swing_clearance_m": 0.038,
        "com_vert_amp_m": 0.017,
    },
    "stroke_hemiparesis": {
        "cadence_spm": 54.0,
        "stride_length_m": 0.84,
        "gait_speed_mps": 0.38,
        "stance_ratio": 0.66,
        "double_support_ratio": 0.32,
        "trunk_forward_lean_deg": 6.0,
        "pelvis_yaw_amp_deg": 5.8,
        "thorax_counter_yaw_amp_deg": 4.8,
        "thorax_lag_deg": 11.0,
        "pelvis_obliquity_amp_deg": 5.2,
        "pelvis_pitch_amp_deg": 2.4,
        "head_stabilization_gain": 0.80,
        "shoulder_swing_amp_deg": 15.0,
        "elbow_base_flex_deg": 32.0,
        "elbow_swing_amp_deg": 9.5,
        "elbow_phase_lag_deg": 20.0,
        "wrist_flex_amp_deg": 8.5,
        "wrist_dev_amp_deg": 4.0,
        "wrist_phase_lag_deg": 38.0,
        "swing_knee_peak_deg": 54.0,
        "swing_clearance_m": 0.035,
        "com_vert_amp_m": 0.016,
    },
    "parkinsons_fog": {
        "cadence_spm": 84.0,
        "stride_length_m": 0.72,
        "gait_speed_mps": 0.50,
        "stance_ratio": 0.64,
        "double_support_ratio": 0.28,
        "trunk_forward_lean_deg": 11.0,
        "pelvis_yaw_amp_deg": 3.8,
        "thorax_counter_yaw_amp_deg": 3.6,
        "thorax_lag_deg": 8.0,
        "pelvis_obliquity_amp_deg": 3.0,
        "pelvis_pitch_amp_deg": 1.6,
        "head_stabilization_gain": 0.85,
        "shoulder_swing_amp_deg": 11.0,
        "elbow_base_flex_deg": 30.0,
        "elbow_swing_amp_deg": 7.5,
        "elbow_phase_lag_deg": 20.0,
        "wrist_flex_amp_deg": 7.0,
        "wrist_dev_amp_deg": 3.5,
        "wrist_phase_lag_deg": 37.0,
        "swing_knee_peak_deg": 50.0,
        "swing_clearance_m": 0.028,
        "com_vert_amp_m": 0.013,
    },
    "cp_crouch": {
        "cadence_spm": 72.0,
        "stride_length_m": 0.80,
        "gait_speed_mps": 0.48,
        "stance_ratio": 0.64,
        "double_support_ratio": 0.28,
        "trunk_forward_lean_deg": 9.5,
        "pelvis_yaw_amp_deg": 5.2,
        "thorax_counter_yaw_amp_deg": 5.0,
        "thorax_lag_deg": 9.0,
        "pelvis_obliquity_amp_deg": 4.8,
        "pelvis_pitch_amp_deg": 2.5,
        "head_stabilization_gain": 0.82,
        "shoulder_swing_amp_deg": 17.0,
        "elbow_base_flex_deg": 28.0,
        "elbow_swing_amp_deg": 11.0,
        "elbow_phase_lag_deg": 21.0,
        "wrist_flex_amp_deg": 9.5,
        "wrist_dev_amp_deg": 4.5,
        "wrist_phase_lag_deg": 39.0,
        "swing_knee_peak_deg": 62.0,
        "swing_clearance_m": 0.032,
        "com_vert_amp_m": 0.015,
    },
}

# ---------------------------------------------------------------------------
# Principle 3: Full-Body Anatomical ROM Limits (degrees)
# ---------------------------------------------------------------------------
ANATOMICAL_ROM_LIMITS_DEG: Dict[str, Tuple[float, float]] = {
    "hip_flex_deg": (-25.0, 120.0),
    "hip_abd_deg": (-30.0, 45.0),
    "knee_flex_deg": (0.0, 140.0),
    "ankle_df_deg": (-45.0, 25.0),
    "pelvis_pitch_deg": (-15.0, 25.0),
    "pelvis_roll_deg": (-15.0, 15.0),
    "pelvis_yaw_deg": (-18.0, 18.0),
    "thorax_pitch_deg": (-15.0, 35.0),
    "thorax_yaw_deg": (-25.0, 25.0),
    "neck_pitch_deg": (-35.0, 45.0),
    "neck_yaw_deg": (-65.0, 65.0),
    "neck_roll_deg": (-35.0, 35.0),
    "shoulder_flex_deg": (-55.0, 170.0),
    "elbow_flex_deg": (0.0, 145.0),
    "wrist_flex_deg": (-70.0, 75.0),
    "wrist_radial_ulnar_deg": (-20.0, 35.0),
}


def clamp_anatomical_rom(angles_deg: Dict[str, float]) -> Dict[str, float]:
    """Clamp joint angles strictly to anatomical physiological ROM limits."""
    out: Dict[str, float] = {}
    for k, v in angles_deg.items():
        base_key = k[:-2] if k.endswith(("_l", "_r")) else k
        if base_key in ANATOMICAL_ROM_LIMITS_DEG:
            lo, hi = ANATOMICAL_ROM_LIMITS_DEG[base_key]
            out[k] = max(lo, min(hi, float(v)))
        else:
            out[k] = float(v)
    return out


# ---------------------------------------------------------------------------
# Principle 4: Analytical 2-Link Sagittal Leg IK & FK
# ---------------------------------------------------------------------------
def solve_2link_leg_ik(
    hip_xz: Tuple[float, float],
    ankle_xz: Tuple[float, float],
    l_thigh: float = 0.43,
    l_shank: float = 0.43,
) -> Tuple[float, float]:
    """Exact 2-link sagittal IK (+X forward, +Z up) returning (hip_flex_deg, knee_flex_deg).

    Guarantees knee_flex_deg >= 0 (never hyperextends) and avoids full-extension singularity.
    """
    dx = ankle_xz[0] - hip_xz[0]
    dz = ankle_xz[1] - hip_xz[1]
    d_raw = math.hypot(dx, dz)
    d_min = abs(l_thigh - l_shank) + 1e-4
    d_max = 0.992 * (l_thigh + l_shank)
    d = max(d_min, min(d_max, d_raw))

    cos_gamma = max(-1.0, min(1.0, (l_thigh * l_thigh + l_shank * l_shank - d * d) / (2.0 * l_thigh * l_shank)))
    knee_flex_rad = math.pi - math.acos(cos_gamma)

    alpha = math.atan2(dx, -dz)
    cos_beta = max(-1.0, min(1.0, (l_thigh * l_thigh + d * d - l_shank * l_shank) / (2.0 * l_thigh * d)))
    beta = math.acos(cos_beta)
    hip_flex_rad = alpha + beta
    return math.degrees(hip_flex_rad), math.degrees(knee_flex_rad)


def forward_2link_leg_fk(
    hip_xz: Tuple[float, float],
    hip_flex_deg: float,
    knee_flex_deg: float,
    l_thigh: float = 0.43,
    l_shank: float = 0.43,
) -> Tuple[float, float]:
    """Forward kinematics for 2-link sagittal leg returning ankle world (x, z)."""
    hf = math.radians(hip_flex_deg)
    kf = math.radians(knee_flex_deg)
    kx = hip_xz[0] + l_thigh * math.sin(hf)
    kz = hip_xz[1] - l_thigh * math.cos(hf)
    ax = kx + l_shank * math.sin(hf - kf)
    az = kz - l_shank * math.cos(hf - kf)
    return ax, az


def _hermite(u: float, p0: float, m0: float, p1: float, m1: float) -> float:
    u2 = u * u
    u3 = u2 * u
    return (
        (2.0 * u3 - 3.0 * u2 + 1.0) * p0
        + (u3 - 2.0 * u2 + u) * m0
        + (-2.0 * u3 + 3.0 * u2) * p1
        + (u3 - u2) * m1
    )


def _hip_trajectory(
    phi: float,
    prof: Dict[str, float],
    l_thigh: float,
    l_shank: float,
    h_ankle: float,
) -> Tuple[float, float]:
    stride = prof["stride_length_m"]
    st = prof["stance_ratio"]
    dx_max = 0.5 * st * stride
    max_reach = 0.94 * (l_thigh + l_shank)
    z_max_safe = h_ankle + math.sqrt(max(0.04, max_reach * max_reach - dx_max * dx_max))
    z_amp = min(prof["com_vert_amp_m"], 0.018)
    z_mean = min(h_ankle + 0.785 * (l_thigh + l_shank), z_max_safe - z_amp)
    x_h = stride * phi
    # Double-frequency CoM oscillation: peak at mid-stance (0.5 * st) and opposite mid-stance (+0.5)
    z_h = z_mean + z_amp * math.cos(4.0 * math.pi * (phi - 0.5 * st))
    return x_h, z_h


# ---------------------------------------------------------------------------
# Principle 5: Pelvis <-> Thorax Counter-Rotation & VOR Head Stabilization
# ---------------------------------------------------------------------------
def compute_pelvis_trunk_head_coordination(phi: float, prof: Dict[str, float]) -> Dict[str, float]:
    """Return coupled pelvis, thorax, and VOR-stabilized neck angles (degrees)."""
    w = 2.0 * math.pi * phi
    lag = math.radians(prof["thorax_lag_deg"])
    lean = prof["trunk_forward_lean_deg"]
    pel_pitch = lean * 0.45 + prof["pelvis_pitch_amp_deg"] * math.sin(2.0 * w)
    pel_roll = prof["pelvis_obliquity_amp_deg"] * math.sin(w)
    pel_yaw = prof["pelvis_yaw_amp_deg"] * math.cos(w)

    # Opposite axial rotation (180 deg out of phase + subtle lag)
    thorax_world_yaw = -prof["thorax_counter_yaw_amp_deg"] * math.cos(w + lag)
    thorax_world_pitch = lean + 1.2 * math.sin(2.0 * w)
    thorax_world_roll = -0.35 * pel_roll

    # Vestibulo-ocular reflex (VOR) keeps gaze/head horizon steady in world frame
    g_vor = prof["head_stabilization_gain"]
    neck_yaw = -g_vor * thorax_world_yaw
    neck_pitch = -g_vor * (thorax_world_pitch - lean)
    neck_roll = -g_vor * thorax_world_roll

    head_world_yaw = thorax_world_yaw + neck_yaw
    head_world_pitch = thorax_world_pitch + neck_pitch

    return {
        "pelvis_pitch_deg": pel_pitch,
        "pelvis_roll_deg": pel_roll,
        "pelvis_yaw_deg": pel_yaw,
        "thorax_pitch_deg": thorax_world_pitch,
        "thorax_yaw_deg": thorax_world_yaw,
        "neck_pitch_deg": neck_pitch,
        "neck_yaw_deg": neck_yaw,
        "neck_roll_deg": neck_roll,
        "head_world_yaw_deg": head_world_yaw,
        "head_world_pitch_deg": head_world_pitch,
    }


# ---------------------------------------------------------------------------
# Principle 6: Hierarchical Arm Follow-Through (Shoulder -> Elbow -> Wrist)
# ---------------------------------------------------------------------------
def compute_arm_follow_through_chain(phi: float, prof: Dict[str, float], side: str) -> Dict[str, float]:
    """Compute contralateral arm swing with hierarchical follow-through phase lags (deg)."""
    p_arm = (phi + (0.0 if side == "l" else 0.5)) % 1.0
    w = 2.0 * math.pi * p_arm
    elb_lag = math.radians(prof["elbow_phase_lag_deg"])
    wri_lag = math.radians(prof["wrist_phase_lag_deg"])

    sh_flex = prof["shoulder_swing_amp_deg"] * math.cos(w)
    elb_flex = prof["elbow_base_flex_deg"] + prof["elbow_swing_amp_deg"] * math.cos(w - elb_lag)
    wri_flex = prof["wrist_flex_amp_deg"] * math.cos(w - wri_lag)
    wri_dev = 5.0 + prof["wrist_dev_amp_deg"] * math.cos(w - wri_lag)

    clamped = clamp_anatomical_rom({
        f"shoulder_flex_deg_{side}": sh_flex,
        f"elbow_flex_deg_{side}": elb_flex,
        f"wrist_flex_deg_{side}": wri_flex,
        f"wrist_radial_ulnar_deg_{side}": wri_dev,
    })
    return clamped


def _eval_single_leg_hybrid(
    phi_leg: float,
    prof: Dict[str, float],
    l_thigh: float,
    l_shank: float,
    h_ankle: float,
) -> Dict[str, Any]:
    """Single-leg hybrid Stance-IK / Swing-FK with exact C1 cubic Hermite boundary match."""
    p = phi_leg % 1.0
    st = prof["stance_ratio"]
    stride = prof["stride_length_m"]
    x_anchor = 0.5 * st * stride
    hip_xz = _hip_trajectory(p, prof, l_thigh, l_shank, h_ankle)

    if p <= st:
        hf, kf = solve_2link_leg_ik(hip_xz, (x_anchor, h_ankle), l_thigh, l_shank)
        ax, az = forward_2link_leg_fk(hip_xz, hf, kf, l_thigh, l_shank)
        # Smooth C1 ankle rocker (0 value & 0 slope at heel-strike phi=0; -12 deg, 0 slope at toe-off phi=st)
        u_st = p / max(st, 1e-6)
        ankle_df = _hermite(u_st, 0.0, 0.0, -12.0, 0.0)
        ankle_df -= 4.5 * (math.sin(math.pi * min(1.0, u_st / 0.25)) ** 2) if u_st < 0.25 else 0.0
        ankle_df += 12.5 * (math.sin(math.pi * (u_st - 0.15) / 0.70) ** 2) if 0.15 <= u_st <= 0.85 else 0.0
        return {
            "hip_flex_deg": hf,
            "knee_flex_deg": kf,
            "ankle_df_deg": ankle_df,
            "hip_xz": hip_xz,
            "ankle_xz": (ax, az),
            "in_stance": True,
        }

    # Swing phase: hip-driven FK with exact C1 Hermite endpoint match to IK stance
    eps = 1e-4
    sw = max(1.0 - st, 1e-6)
    u = (p - st) / sw

    h_to_m = _hip_trajectory(st - eps, prof, l_thigh, l_shank, h_ankle)
    h_to = _hip_trajectory(st, prof, l_thigh, l_shank, h_ankle)
    hf_to_m, kf_to_m = solve_2link_leg_ik(h_to_m, (x_anchor, h_ankle), l_thigh, l_shank)
    hf_to, kf_to = solve_2link_leg_ik(h_to, (x_anchor, h_ankle), l_thigh, l_shank)
    m_hf_to = ((hf_to - hf_to_m) / eps) * sw
    m_kf_to = ((kf_to - kf_to_m) / eps) * sw

    h_hs = _hip_trajectory(0.0, prof, l_thigh, l_shank, h_ankle)
    h_hs_p = _hip_trajectory(eps, prof, l_thigh, l_shank, h_ankle)
    hf_hs, kf_hs = solve_2link_leg_ik(h_hs, (x_anchor, h_ankle), l_thigh, l_shank)
    hf_hs_p, kf_hs_p = solve_2link_leg_ik(h_hs_p, (x_anchor, h_ankle), l_thigh, l_shank)
    m_hf_hs = ((hf_hs_p - hf_hs) / eps) * sw
    m_kf_hs = ((kf_hs_p - kf_hs) / eps) * sw

    # Blend C1 Hermite base + smooth sin^2 swing knee-flexion clearance bell (0 pos & 0 vel at ends!)
    hf_sw = _hermite(u, hf_to, m_hf_to, hf_hs, m_hf_hs)
    kf_base = _hermite(u, kf_to, m_kf_to, kf_hs, m_kf_hs)
    bell = math.sin(math.pi * u) ** 2
    kf_extra = max(12.0, prof["swing_knee_peak_deg"] - 0.5 * (kf_to + kf_hs))
    kf_sw = kf_base + kf_extra * bell

    # Smooth ankle dorsiflexion during mid-swing to clear toes, matching -12 at TO and -4?->0 at HS
    ankle_sw = _hermite(u, -12.0, 0.0, 0.0, 0.0) + 14.0 * bell

    # Wrap hip_xz to same frame relative to swing anchor
    ax, az = forward_2link_leg_fk(hip_xz, hf_sw, kf_sw, l_thigh, l_shank)
    return {
        "hip_flex_deg": hf_sw,
        "knee_flex_deg": kf_sw,
        "ankle_df_deg": ankle_sw,
        "hip_xz": hip_xz,
        "ankle_xz": (ax, az),
        "in_stance": False,
    }


def synthesize_hybrid_ik_fk_gait_cycle(
    profile_name: str = "healthy_normal",
    n_frames: int = 120,
    l_thigh: float = 0.43,
    l_shank: float = 0.43,
    h_ankle: float = 0.075,
) -> Dict[str, Any]:
    """Synthesize a full periodic stride cycle using all 7 biomechanical principles."""
    if profile_name not in GAIT_BIOMECHANICAL_PROFILES:
        raise ValueError(f"Unknown profile '{profile_name}'. Choices: {sorted(GAIT_BIOMECHANICAL_PROFILES)}")
    prof = GAIT_BIOMECHANICAL_PROFILES[profile_name]
    period_s = 120.0 / prof["cadence_spm"]
    frames: List[Dict[str, Any]] = []

    for i in range(n_frames):
        phi = i / float(n_frames)
        leg_r = _eval_single_leg_hybrid(phi, prof, l_thigh, l_shank, h_ankle)
        leg_l = _eval_single_leg_hybrid((phi + 0.5) % 1.0, prof, l_thigh, l_shank, h_ankle)
        core = compute_pelvis_trunk_head_coordination(phi, prof)
        arm_l = compute_arm_follow_through_chain(phi, prof, "l")
        arm_r = compute_arm_follow_through_chain(phi, prof, "r")

        angles = clamp_anatomical_rom({
            "hip_flex_deg_r": leg_r["hip_flex_deg"],
            "knee_flex_deg_r": leg_r["knee_flex_deg"],
            "ankle_df_deg_r": leg_r["ankle_df_deg"],
            "hip_flex_deg_l": leg_l["hip_flex_deg"],
            "knee_flex_deg_l": leg_l["knee_flex_deg"],
            "ankle_df_deg_l": leg_l["ankle_df_deg"],
            "pelvis_pitch_deg": core["pelvis_pitch_deg"],
            "pelvis_roll_deg": core["pelvis_roll_deg"],
            "pelvis_yaw_deg": core["pelvis_yaw_deg"],
            "thorax_pitch_deg": core["thorax_pitch_deg"],
            "thorax_yaw_deg": core["thorax_yaw_deg"],
            "neck_pitch_deg": core["neck_pitch_deg"],
            "neck_yaw_deg": core["neck_yaw_deg"],
            "neck_roll_deg": core["neck_roll_deg"],
            **arm_l,
            **arm_r,
        })
        frames.append({
            "phi": round(phi, 6),
            "t_s": round(phi * period_s, 6),
            "angles_deg": angles,
            "head_world_yaw_deg": core["head_world_yaw_deg"],
            "head_world_pitch_deg": core["head_world_pitch_deg"],
            "stance_r": leg_r["in_stance"],
            "stance_l": leg_l["in_stance"],
            "ankle_xz_r": leg_r["ankle_xz"],
            "ankle_xz_l": leg_l["ankle_xz"],
        })

    return {
        "mode": "BIOMECHANICAL_7PRINCIPLE",
        "profile": profile_name,
        "parameters": prof,
        "n_frames": n_frames,
        "period_s": round(period_s, 4),
        "l_thigh_m": l_thigh,
        "l_shank_m": l_shank,
        "h_ankle_m": h_ankle,
        "frames": frames,
    }


def synthesize_legacy_fk_naive_cycle(
    profile_name: str = "healthy_normal",
    n_frames: int = 120,
    l_thigh: float = 0.43,
    l_shank: float = 0.43,
    h_ankle: float = 0.075,
) -> Dict[str, Any]:
    """Baseline legacy pure-FK cycle (no stance IK, no counter-rot, no head stab, 0-lag arms)."""
    prof = GAIT_BIOMECHANICAL_PROFILES[profile_name]
    period_s = 120.0 / prof["cadence_spm"]
    st = prof["stance_ratio"]
    frames: List[Dict[str, Any]] = []

    for i in range(n_frames):
        phi = i / float(n_frames)
        w = 2.0 * math.pi * phi
        hip_xz = _hip_trajectory(phi, prof, l_thigh, l_shank, h_ankle)
        hip_xz_l = _hip_trajectory((phi + 0.5) % 1.0, prof, l_thigh, l_shank, h_ankle)
        hf_r = 24.0 * math.cos(w)
        kf_r = 26.0 - 22.0 * math.cos(w - 0.9)
        hf_l = 24.0 * math.cos(w + math.pi)
        kf_l = 26.0 - 22.0 * math.cos(w + math.pi - 0.9)
        ax_r, az_r = forward_2link_leg_fk(hip_xz, hf_r, kf_r, l_thigh, l_shank)
        ax_l, az_l = forward_2link_leg_fk(hip_xz_l, hf_l, kf_l, l_thigh, l_shank)

        arm_l = 18.0 * math.cos(w)
        arm_r = 18.0 * math.cos(w + math.pi)
        frames.append({
            "phi": round(phi, 6),
            "t_s": round(phi * period_s, 6),
            "angles_deg": {
                "hip_flex_deg_r": hf_r,
                "knee_flex_deg_r": kf_r,
                "ankle_df_deg_r": 0.0,
                "hip_flex_deg_l": hf_l,
                "knee_flex_deg_l": kf_l,
                "ankle_df_deg_l": 0.0,
                "pelvis_pitch_deg": 0.0,
                "pelvis_roll_deg": 0.0,
                "pelvis_yaw_deg": 4.0 * math.cos(w),
                "thorax_pitch_deg": prof["trunk_forward_lean_deg"],
                "thorax_yaw_deg": 4.0 * math.cos(w),  # rigid: rotates WITH pelvis (bad!)
                "neck_pitch_deg": 0.0,
                "neck_yaw_deg": 0.0,
                "neck_roll_deg": 0.0,
                "shoulder_flex_deg_l": arm_l,
                "elbow_flex_deg_l": 20.0 + 8.0 * math.cos(w),  # 0 deg lag!
                "wrist_flex_deg_l": 6.0 * math.cos(w),          # 0 deg lag!
                "wrist_radial_ulnar_deg_l": 0.0,
                "shoulder_flex_deg_r": arm_r,
                "elbow_flex_deg_r": 20.0 + 8.0 * math.cos(w + math.pi),
                "wrist_flex_deg_r": 6.0 * math.cos(w + math.pi),
                "wrist_radial_ulnar_deg_r": 0.0,
            },
            "head_world_yaw_deg": 4.0 * math.cos(w),
            "head_world_pitch_deg": prof["trunk_forward_lean_deg"],
            "stance_r": phi <= st,
            "stance_l": ((phi + 0.5) % 1.0) <= st,
            "ankle_xz_r": (ax_r, az_r),
            "ankle_xz_l": (ax_l, az_l),
        })

    return {
        "mode": "LEGACY_NAIVE_FK",
        "profile": profile_name,
        "parameters": prof,
        "n_frames": n_frames,
        "period_s": round(period_s, 4),
        "l_thigh_m": l_thigh,
        "l_shank_m": l_shank,
        "h_ankle_m": h_ankle,
        "frames": frames,
    }


# ---------------------------------------------------------------------------
# Principle 7: Automated Biomechanical Motion Quality Auditor
# ---------------------------------------------------------------------------
def _pearson_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx < 1e-9 or dy < 1e-9:
        return 0.0
    return num / (dx * dy)


def _circular_phase_lag_deg(ref: Sequence[float], sig: Sequence[float]) -> float:
    """Lag in degrees (0..180) by which `sig` trails `ref` via periodic cross-correlation."""
    n = len(ref)
    if n < 8:
        return 0.0
    best_shift = 0
    best_c = -2.0
    max_shift = n // 2
    for shift in range(0, max_shift):
        # Test if sig[i + shift] aligns best with ref[i] => sig lags ref by shift
        shifted = [sig[(i + shift) % n] for i in range(n)]
        c = _pearson_corr(ref, shifted)
        if c > best_c:
            best_c = c
            best_shift = shift
    return (360.0 * best_shift) / float(n)


def audit_gait_motion_quality(cycle: Dict[str, Any]) -> Dict[str, Any]:
    """Audit foot slip, joint pops, ROM limits, C1 loop continuity, counter-rot, head stab & arm lag."""
    frames = cycle["frames"]
    n = len(frames)
    dt = float(cycle["period_s"]) / max(n, 1)

    # 1. Stance foot slip (world X drift across contiguous stance interval)
    def _stance_slip_mm(key_st: str, key_ax: str) -> float:
        xs = [fr[key_ax][0] for fr in frames if fr[key_st]]
        if len(xs) < 2:
            return 0.0
        return (max(xs) - min(xs)) * 1000.0

    slip_r_mm = _stance_slip_mm("stance_r", "ankle_xz_r")
    slip_l_mm = _stance_slip_mm("stance_l", "ankle_xz_l")
    max_slip_mm = max(slip_r_mm, slip_l_mm)

    # 2. ROM violations across all 16 anatomical limits
    rom_violations: List[str] = []
    for i, fr in enumerate(frames):
        for k, val in fr["angles_deg"].items():
            base = k[:-2] if k.endswith(("_l", "_r")) else k
            if base in ANATOMICAL_ROM_LIMITS_DEG:
                lo, hi = ANATOMICAL_ROM_LIMITS_DEG[base]
                if val < lo - 1e-6 or val > hi + 1e-6:
                    rom_violations.append(f"frame {i}: {k}={val:.2f} outside [{lo},{hi}]")

    # 3. Joint pops (max frame-to-frame step) & 4. Loop C1 continuity (seam frame[n-1] -> frame[0])
    joint_keys = list(frames[0]["angles_deg"].keys())
    max_pop_deg = 0.0
    max_pop_joint = ""
    loop_pos_gap_deg = 0.0
    loop_vel_gap_deg_s = 0.0

    for k in joint_keys:
        vals = [fr["angles_deg"][k] for fr in frames]
        for i in range(1, n):
            d = abs(vals[i] - vals[i - 1])
            if d > max_pop_deg:
                max_pop_deg = d
                max_pop_joint = f"{k}@{i}"
        # Periodic seam step: predicted frame[0] vs wrapped frame[n-1] -> frame[0]
        v_prev = (vals[n - 1] - vals[n - 2]) / dt
        v_next = (vals[1] - vals[0]) / dt
        v_seam = (vals[0] - vals[n - 1]) / dt
        # Compare adjacent extrapolated position at wrap boundary
        extrap_0 = vals[n - 1] + v_prev * dt
        pos_gap = abs(vals[0] - extrap_0)
        vel_gap = max(abs(v_seam - v_prev), abs(v_next - v_seam))
        if pos_gap > loop_pos_gap_deg:
            loop_pos_gap_deg = pos_gap
        if vel_gap > loop_vel_gap_deg_s:
            loop_vel_gap_deg_s = vel_gap

    # 5. Pelvis <-> thorax counter-rotation
    pel_yaw = [fr["angles_deg"]["pelvis_yaw_deg"] for fr in frames]
    thx_yaw = [fr["angles_deg"]["thorax_yaw_deg"] for fr in frames]
    counter_corr = _pearson_corr(pel_yaw, thx_yaw)

    # 6. Head world-frame yaw stabilization RMS
    head_yaw = [fr["head_world_yaw_deg"] for fr in frames]
    head_yaw_rms = math.sqrt(sum(v * v for v in head_yaw) / max(n, 1))

    # 7. Arm follow-through lag ordering (shoulder -> elbow -> wrist)
    sh_l = [fr["angles_deg"]["shoulder_flex_deg_l"] for fr in frames]
    el_l = [fr["angles_deg"]["elbow_flex_deg_l"] for fr in frames]
    wr_l = [fr["angles_deg"]["wrist_flex_deg_l"] for fr in frames]
    lag_elbow_deg = _circular_phase_lag_deg(sh_l, el_l)
    lag_wrist_deg = _circular_phase_lag_deg(sh_l, wr_l)
    arm_lag_ordered = (0.0 < lag_elbow_deg < lag_wrist_deg)

    checks = {
        "stance_foot_slip_ok": max_slip_mm <= 3.0,
        "rom_limits_ok": len(rom_violations) == 0,
        "no_joint_pop_ok": max_pop_deg <= 6.5,
        "loop_continuity_ok": (loop_pos_gap_deg <= 0.5) and (loop_vel_gap_deg_s <= 45.0),
        "pelvis_thorax_counter_rot_ok": counter_corr <= -0.70,
        "head_stabilization_ok": head_yaw_rms <= 2.0,
        "arm_follow_through_lag_ok": arm_lag_ordered,
    }
    failed = [k for k, v in checks.items() if not v]

    return {
        "passed": len(failed) == 0,
        "mode": cycle.get("mode", "UNKNOWN"),
        "profile": cycle.get("profile", "UNKNOWN"),
        "checks": checks,
        "failed_checks": failed,
        "metrics": {
            "max_stance_foot_slip_mm": round(max_slip_mm, 4),
            "rom_violation_count": len(rom_violations),
            "max_joint_pop_deg_per_frame": round(max_pop_deg, 3),
            "max_joint_pop_at": max_pop_joint,
            "loop_pos_gap_deg": round(loop_pos_gap_deg, 4),
            "loop_vel_gap_deg_s": round(loop_vel_gap_deg_s, 3),
            "pelvis_thorax_counter_corr": round(counter_corr, 4),
            "head_world_yaw_rms_deg": round(head_yaw_rms, 4),
            "elbow_lag_deg": round(lag_elbow_deg, 1),
            "wrist_lag_deg": round(lag_wrist_deg, 1),
        },
        "rom_violations_sample": rom_violations[:5],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="7-Principle Biomechanical Gait Motion Engine & Auditor")
    ap.add_argument("--profile", choices=sorted(GAIT_BIOMECHANICAL_PROFILES), default="healthy_normal")
    ap.add_argument("--demo", action="store_true", help="Compare legacy FK vs 7-principle hybrid across all 6 profiles")
    ap.add_argument("--json-out", type=pathlib.Path, default=None)
    args = ap.parse_args(argv)

    if args.demo:
        summary = {}
        for pname in GAIT_BIOMECHANICAL_PROFILES:
            leg = audit_gait_motion_quality(synthesize_legacy_fk_naive_cycle(pname))
            bio = audit_gait_motion_quality(synthesize_hybrid_ik_fk_gait_cycle(pname))
            summary[pname] = {"legacy_passed": leg["passed"], "legacy_failed": leg["failed_checks"], "bio_passed": bio["passed"], "bio_metrics": bio["metrics"]}
        out = json.dumps({"literature": len(BIOMECHANICS_LITERATURE_SPEC["references"]), "profiles": summary}, indent=2)
    else:
        cyc = synthesize_hybrid_ik_fk_gait_cycle(args.profile)
        rep = audit_gait_motion_quality(cyc)
        out = json.dumps(rep, indent=2)

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
