#!/usr/bin/env python3
"""Full Clinical Rehabilitation Exoskeleton Controller with 4 Disorder Profiles.

Supports the complete clinical rehab workflow on the 102.2 kg wearable 12-DOF exoskeleton:
  SEATED_DONNING -> SIT_TO_STAND -> SQUAT_TRAINING -> STAND_TO_SIT -> SEATED_REST
  -> SIT_TO_STAND_FOR_GAIT -> STAND_PREP -> GAIT_TRAINING (3D SIMBICON)

Disorder-specific control algorithms (NOT one-size-fits-all):
  - complete_sci:        100% high-impedance symmetric tracking (AIS A/B)
  - stroke_hemiplegia:   Asymmetric AAN (L intact compliant, R affected stiff + foot-drop DF)
  - parkinsons_fog:      Rhythmic cueing + amplified stride + festination velocity damping
  - sarcopenia_strength: Soft compliant AAN + resistive/assistive squat strength training
"""

from __future__ import annotations

import math
from typing import Any, Dict, Tuple

import mujoco
import numpy as np

L_THIGH = 0.440
L_SHANK = 0.440

FOOT_X = 0.120
SEAT_PELVIS_X = -0.140
SEAT_PELVIS_Z = 0.580
STAND_PELVIS_Z = 0.968

JOINT_NAMES = (
    "left_hip_roll",
    "left_hip_yaw",
    "left_hip_pitch",
    "left_knee_pitch",
    "left_ankle_roll",
    "left_ankle_pitch",
    "right_hip_roll",
    "right_hip_yaw",
    "right_hip_pitch",
    "right_knee_pitch",
    "right_ankle_roll",
    "right_ankle_pitch",
    "left_shoulder_pitch",
    "right_shoulder_pitch",
)

DISORDER_PROFILES: Dict[str, Dict[str, Any]] = {
    "complete_sci": {
        "label": "Complete SCI (AIS A/B)",
        "algorithm_summary": "Clinical ZMP 4-rocker symmetric tracking + full trajectory assist",
        "default_speed": 0.36,
        "t_step": 1.02,
        "step_len": 0.36,
        "ds_frac": 0.34,
        "z_clear": 0.068,
        "heel_pitch": 0.13,
        "toeoff_pitch": -0.15,
        "y_shift": 0.074,
        "left_stiff_mult": 1.00,
        "right_stiff_mult": 1.00,
        "right_dorsiflex_add": 0.00,
        "trunk_stiff_mult": 1.00,
    },
    "stroke_hemiplegia": {
        "label": "Stroke (Right Hemiplegia)",
        "algorithm_summary": "Asymmetric AAN: L compliant, R high-assist + extra DF foot-drop clearance",
        "default_speed": 0.34,
        "t_step": 1.06,
        "step_len": 0.35,
        "ds_frac": 0.36,
        "z_clear": 0.068,
        "heel_pitch": 0.13,
        "toeoff_pitch": -0.15,
        "y_shift": 0.074,
        "left_stiff_mult": 0.99,
        "right_stiff_mult": 1.04,
        "right_dorsiflex_add": 0.10,
        "trunk_stiff_mult": 1.02,
    },
    "parkinsons_fog": {
        "label": "Parkinson's (FOG / Cueing)",
        "algorithm_summary": "Rhythmic cueing + boosted stride length/clearance + anti-festination cadence",
        "default_speed": 0.36,
        "t_step": 1.03,
        "step_len": 0.37,
        "ds_frac": 0.35,
        "z_clear": 0.070,
        "heel_pitch": 0.13,
        "toeoff_pitch": -0.15,
        "y_shift": 0.074,
        "left_stiff_mult": 1.00,
        "right_stiff_mult": 1.00,
        "right_dorsiflex_add": 0.04,
        "trunk_stiff_mult": 1.02,
    },
    "sarcopenia_strength": {
        "label": "Sarcopenia (AAN Strength)",
        "algorithm_summary": "Compliant AAN (0.94x) for volitional engagement & squat strength",
        "default_speed": 0.33,
        "t_step": 1.05,
        "step_len": 0.35,
        "ds_frac": 0.35,
        "z_clear": 0.066,
        "heel_pitch": 0.12,
        "toeoff_pitch": -0.14,
        "y_shift": 0.074,
        "left_stiff_mult": 0.94,
        "right_stiff_mult": 0.94,
        "right_dorsiflex_add": 0.00,
        "trunk_stiff_mult": 1.00,
    },
    "foot_drag_circumduction": {
        "label": "Foot-Drag & Circumduction",
        "algorithm_summary": "Asymmetric AAN + high DF foot-drop lift + straight sagittal swing tracking",
        "default_speed": 0.34,
        "t_step": 1.06,
        "step_len": 0.35,
        "ds_frac": 0.36,
        "z_clear": 0.068,
        "heel_pitch": 0.13,
        "toeoff_pitch": -0.15,
        "y_shift": 0.074,
        "left_stiff_mult": 0.99,
        "right_stiff_mult": 1.04,
        "right_dorsiflex_add": 0.10,
        "trunk_stiff_mult": 1.02,
    },
    "pelvic_waist_compensation": {
        "label": "Pelvic / Waist Compensation",
        "algorithm_summary": "High hip-roll coronal stabilization + anti-Trendelenburg pelvic leveling",
        "default_speed": 0.33,
        "t_step": 1.05,
        "step_len": 0.35,
        "ds_frac": 0.35,
        "z_clear": 0.066,
        "heel_pitch": 0.12,
        "toeoff_pitch": -0.14,
        "y_shift": 0.074,
        "left_stiff_mult": 1.00,
        "right_stiff_mult": 1.00,
        "right_dorsiflex_add": 0.00,
        "trunk_stiff_mult": 1.04,
    },
    "incomplete_sci": {
        "label": "Incomplete SCI (AIS C/D)",
        "algorithm_summary": "Compliant AAN (0.96x) for partial residual lower-limb strength & symmetric swing",
        "default_speed": 0.32,
        "t_step": 1.08,
        "step_len": 0.35,
        "ds_frac": 0.36,
        "z_clear": 0.068,
        "heel_pitch": 0.12,
        "toeoff_pitch": -0.14,
        "y_shift": 0.074,
        "left_stiff_mult": 0.96,
        "right_stiff_mult": 0.96,
        "right_dorsiflex_add": 0.04,
        "trunk_stiff_mult": 1.02,
    },
    "cp_crouch": {
        "label": "Cerebral Palsy (Crouch Gait)",
        "algorithm_summary": "Anti-crouch stance knee extension assist + elevated upright ZMP tracking",
        "default_speed": 0.31,
        "t_step": 1.08,
        "step_len": 0.34,
        "ds_frac": 0.36,
        "z_clear": 0.066,
        "heel_pitch": 0.12,
        "toeoff_pitch": -0.14,
        "y_shift": 0.074,
        "left_stiff_mult": 1.04,
        "right_stiff_mult": 1.04,
        "right_dorsiflex_add": 0.06,
        "trunk_stiff_mult": 1.04,
    },
}


def quat_to_rpy(w: float, x: float, y: float, z: float) -> Tuple[float, float, float]:
    sinr = 2.0 * (w * x + y * z)
    cosr = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr, cosr)
    sinp = 2.0 * (w * y - z * x)
    pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
    siny = 2.0 * (w * z + x * y)
    cosy = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(siny, cosy)
    return roll, pitch, yaw


def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))


def rpy_to_rot(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """R_z(yaw) @ R_y(pitch) @ R_x(roll)."""
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    return np.array([
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp,     cp * sr,                cp * cr],
    ], dtype=np.float64)


def ankle_z_for_pitch(
    z_clear: float,
    theta_toe_up: float,
    ankle_h: float = 0.095,
    foot_heel: float = 0.077,
    foot_toe: float = 0.213,
) -> float:
    """Exact ground-flush ankle height matching dynamic foot_col box.
    theta_toe_up > 0 = dorsiflexion (heel-strike); < 0 = plantarflexion (toe-off).
    """
    ct = math.cos(theta_toe_up)
    st = math.sin(theta_toe_up)
    return z_clear + ankle_h * ct + (foot_heel * st if theta_toe_up >= 0.0 else -foot_toe * st)


def leg_ik_3d(
    p_pelvis: np.ndarray,
    rpy_pelvis: Tuple[float, float, float],
    y_hip: float,
    p_ankle_world: np.ndarray,
    foot_pitch_toe_up: float,
    foot_yaw_world: float = 0.0,
    l_thigh: float = L_THIGH,
    l_shank: float = L_SHANK,
) -> Tuple[float, float, float, float, float, float]:
    """Exact analytical 3D 6-DOF leg IK verified against wearable_exo.xml joint axes:
      - hip_roll    (+X), hip_yaw (+Z), hip_pitch (-Y)
      - knee_pitch  (+Y)
      - ankle_roll  (+X), ankle_pitch (-Y)
    Returns (hr, hy, hp, kp, ar, ap).
    """
    roll, pitch, yaw = rpy_pelvis
    r_pel = rpy_to_rot(roll, pitch, yaw)
    p_hip = p_pelvis + r_pel @ np.array([0.0, y_hip, 0.0], dtype=np.float64)
    v = r_pel.T @ (p_ankle_world - p_hip)
    vx, vy, vz = float(v[0]), float(v[1]), float(v[2])
    neg_vz = max(0.20, -vz)
    hr = math.atan2(vy, neg_vz)
    hy = foot_yaw_world - yaw
    dz_eff = math.hypot(vy, neg_vz)
    r = max(0.24, min(l_thigh + l_shank - 0.008, math.hypot(vx, dz_eff)))
    ck = max(-1.0, min(1.0, (l_thigh * l_thigh + l_shank * l_shank - r * r) / (2.0 * l_thigh * l_shank)))
    kp = math.pi - math.acos(ck)
    alpha = math.atan2(vx, dz_eff)
    cb = max(-1.0, min(1.0, (l_thigh * l_thigh + r * r - l_shank * l_shank) / (2.0 * l_thigh * r)))
    hp = alpha + math.acos(cb)
    ar = -(roll + hr)
    ap = pitch - hp + kp + foot_pitch_toe_up
    return hr, hy, hp, kp, ar, ap


def leg_ik_sag(
    dx: float,
    dz: float,
    pitch_w: float = 0.0,
    l_thigh: float = L_THIGH,
    l_shank: float = L_SHANK,
) -> Tuple[float, float, float]:
    """Exact 2-link sagittal IK.
    +pitch_w leans torso FORWARD (+X), which INCREASES hip flexion (+pitch_w).
    World foot pitch = pitch_w - hp + kp - ap = 0 -> ap = pitch_w - hp + kp.
    """
    r = max(0.24, min(l_thigh + l_shank - 0.008, math.hypot(dx, dz)))
    ck = max(-1.0, min(1.0, (l_thigh * l_thigh + l_shank * l_shank - r * r) / (2.0 * l_thigh * l_shank)))
    kp = math.pi - math.acos(ck)
    alpha = math.atan2(dx, dz)
    cb = max(-1.0, min(1.0, (l_thigh * l_thigh + r * r - l_shank * l_shank) / (2.0 * l_thigh * r)))
    hp = alpha + math.acos(cb) + pitch_w
    ap = pitch_w - hp + kp
    return hp, kp, ap


class WearableGaitController:
    """Full clinical rehab FSM + 4 disorder-specific gait/squat algorithms."""

    def __init__(self) -> None:
        # Configurable parameters (live from MuJoCo Studio UI)
        self.session_mode: str = "auto_full"  # auto_full, seated, sit_to_stand, squat, stand_to_sit, gait, stand
        self.disorder: str = "complete_sci"
        self.target_speed: float = 0.40       # m/s (0.25 .. 0.60)
        self.stride_scale: float = 1.0        # 0.70 .. 1.25
        self.squat_depth: float = 0.28        # m (0.14 .. 0.34)
        self.assist_pct: float = 65.0         # -30 .. +100 (%: negative = resistive training feel)
        self.bws_unload_pct: float = 0.0      # 0.0 .. 0.30 (overhead ceiling BWS unloading fraction)
        self.bws_force_n: float = 0.0
        self.fall_arrest_active: bool = False
        # Coronal sway / lateral stagger / extreme stress telemetry
        self.coronal_mode: str = "NOMINAL"
        self.ext_push_y_n: float = 0.0
        self.ext_roll_nm: float = 0.0
        self.pelvis_roll_deg: float = 0.0
        self.com_lat_err_cm: float = 0.0
        self.grf_asym_pct: float = 50.0
        self.hip_roll_l_nm: float = 0.0
        self.hip_roll_r_nm: float = 0.0
        self.ankle_roll_l_nm: float = 0.0
        self.ankle_roll_r_nm: float = 0.0
        self.knee_l_nm: float = 0.0
        self.knee_r_nm: float = 0.0
        self.stance_width_m: float = 0.230
        self.anti_buckle_active: bool = False
        self.capture_step_active: bool = False
        self._lat_dob_y: float = 0.0
        self.crutch_assist_max_n: float = 0.0   # 0.0 = unassisted exo; e.g. 125.0 = active CrutchUI-2L bracing
        self.crutch_force_y_n: float = 0.0
        self.therapist_spot_n: float = 0.0
        # Real-time PMSM FOC & 48 V 15S4P LiFePO4 telemetry
        self.q_ref_rad: Dict[str, float] = {}
        self.q_act_rad: Dict[str, float] = {}
        self.track_rms_deg: float = 0.0
        self.elec_telemetry: Dict[str, Any] = {}
        # Dynamic anthropometric dimensions (auto-read from compiled MjModel in _bind)
        self.l_thigh: float = L_THIGH
        self.l_shank: float = L_SHANK
        self.y_hip: float = 0.115
        self.ankle_h: float = 0.095
        self.foot_heel: float = 0.077
        self.foot_toe: float = 0.213
        self.leg_scale: float = 1.0
        self.pz_ds: float = 0.908
        self.omega0: float = 3.287
        # Bare-human unassisted pathological gait simulation flag (NO exoskeleton)
        self.unassisted_pathology: bool = False
        self.fog_active: bool = False
        # Anatomical musculoskeletal & soft-tissue pHRI mode (Rajagopal 18-muscle + Riener-Edrich + MAS + ICR)
        self.anatomical_mode: bool = False
        self.icr_slider_enabled: bool = True
        self.mas_spasticity_grade: int = 0
        self.muscle_act_scale: float = 0.0
        self.anatomical_telemetry: Dict[str, Any] = {}

        # Bound MuJoCo indices
        self._bound_model_id: int = -1
        self._act_ids: Dict[str, int] = {}
        self._qadr: Dict[str, int] = {}
        self._dadr: Dict[str, int] = {}
        self._lf_body: int = -1
        self._rf_body: int = -1
        self._lf_geom: int = -1
        self._rf_geom: int = -1
        self._c_force = np.zeros(6, dtype=np.float64)

        # Session & gait runtime state
        self.phase_label: str = "SEATED_DONNING"
        self.phase_t: float = 0.0
        self.gait_state: int = 0
        self.st_t: float = 0.0
        self.last_t: float = 0.0
        self.step_count: int = 0
        self.squat_reps: int = 0
        self._squat_prev_deep: bool = False
        self.squat_subphase: str = "-"
        self.foot_x_ref: float = FOOT_X
        self.gait_y_lane: float = 0.0
        self.peak_assist_nm: float = 0.0
        self.knee_deg: float = 0.0
        self._com_prev: np.ndarray | None = None
        self.vx_filt: float = 0.0
        self.vy_filt: float = 0.0
        self.left_grf_n: float = 0.0
        self.right_grf_n: float = 0.0
        self.tilt_deg: float = 0.0
        self._pending_gait_after_stand: bool = False

        # Clinical ZMP 4-rocker gait state
        self._gait_inited: bool = False
        self.gait_subphase: str = "DS_TO_LEFT"  # DS_TO_LEFT | SS_LEFT_STANCE | DS_TO_RIGHT | SS_RIGHT_STANCE
        self.rocker_label: str = "DOUBLE SUPPORT"
        self.lf_pos: np.ndarray = np.array([FOOT_X, +0.115], dtype=np.float64)
        self.rf_pos: np.ndarray = np.array([FOOT_X, -0.115], dtype=np.float64)
        self._sw_start_pos: np.ndarray = np.array([FOOT_X, -0.115], dtype=np.float64)
        self._px_start: float = FOOT_X
        self._py_start: float = 0.0
        self._first_step: bool = True
        self._cur_step_len: float = 0.21
        self._t_ds_cur: float = 0.35
        self._t_ss_cur: float = 0.69
        self._gait_time_s: float = 0.0
        self._gait_ds_time_s: float = 0.0
        self._step_lens: list[float] = []
        self._swing_knee_peak_deg: float = 0.0
        self._stance_hip_ext_deg: float = 0.0
        self.cadence_spm: float = 0.0
        self.step_length_m: float = 0.0
        self.ds_ratio_pct: float = 0.0
        self.swing_knee_peak_deg: float = 0.0
        self.hip_ext_min_deg: float = 0.0
        self.gait_sat_count: int = 0
        self.gait_act_samples: int = 0

    def profile(self) -> Dict[str, Any]:
        return DISORDER_PROFILES.get(self.disorder, DISORDER_PROFILES["complete_sci"])

    def set_disorder(self, disorder: str) -> None:
        if disorder in DISORDER_PROFILES:
            self.disorder = disorder
            self.target_speed = float(DISORDER_PROFILES[disorder]["default_speed"])

    def reset(self) -> None:
        self.phase_t = 0.0
        self.gait_state = 0
        self.st_t = 0.0
        self.last_t = 0.0
        self.step_count = 0
        self.squat_reps = 0
        self._squat_prev_deep = False
        self.squat_subphase = "-"
        self.foot_x_ref = FOOT_X
        self.gait_y_lane = 0.0
        self.peak_assist_nm = 0.0
        self._com_prev = None
        self.vx_filt = 0.0
        self.vy_filt = 0.0
        self.left_grf_n = 0.0
        self.right_grf_n = 0.0
        self.tilt_deg = 0.0
        self._pending_gait_after_stand = False
        self.coronal_mode = "NOMINAL"
        self.ext_push_y_n = 0.0
        self.ext_roll_nm = 0.0
        self.pelvis_roll_deg = 0.0
        self.com_lat_err_cm = 0.0
        self.grf_asym_pct = 50.0
        self.hip_roll_l_nm = 0.0
        self.hip_roll_r_nm = 0.0
        self.ankle_roll_l_nm = 0.0
        self.ankle_roll_r_nm = 0.0
        self.knee_l_nm = 0.0
        self.knee_r_nm = 0.0
        self.stance_width_m = 0.230
        self.anti_buckle_active = False
        self.capture_step_active = False
        self._lat_dob_y = 0.0
        self.crutch_force_y_n = 0.0
        self.therapist_spot_n = 0.0
        self.q_ref_rad = {}
        self.q_act_rad = {}
        self.track_rms_deg = 0.0
        self.elec_telemetry = {}
        self._reset_gait_state()
        if self.session_mode in ("auto_full", "seated", "sit_to_stand"):
            self.phase_label = "SEATED_DONNING" if self.session_mode != "sit_to_stand" else "SIT_TO_STAND"
        elif self.session_mode == "squat":
            self.phase_label = "SQUAT_TRAINING"
        elif self.session_mode == "stand_to_sit":
            self.phase_label = "STAND_TO_SIT"
        elif self.session_mode == "gait":
            self.phase_label = "GAIT_TRAINING"
        else:
            self.phase_label = "STANDING"

    def request_mode(self, mode: str, model: mujoco.MjModel, data: mujoco.MjData, reposition_to_bench: bool = False) -> None:
        """Switch exercise cleanly from live UI buttons."""
        self.session_mode = mode
        self.phase_t = 0.0
        self.gait_state = 0
        self.st_t = 0.0
        self._com_prev = None

        pz = float(data.qpos[2])
        px = float(data.qpos[0])
        is_seated = pz < 0.72
        far_from_bench = abs(px - FOOT_X) > 0.35 and not is_seated

        if mode == "auto_full":
            self.reset()
            self.apply_initial_pose(model, data, seated=True)
            self.phase_label = "SEATED_DONNING"
        elif mode == "seated":
            self.apply_initial_pose(model, data, seated=True)
            self.phase_label = "SEATED_DONNING"
        elif mode == "sit_to_stand":
            if not is_seated or reposition_to_bench:
                self.apply_initial_pose(model, data, seated=True)
            self._pending_gait_after_stand = False
            self.phase_label = "SIT_TO_STAND"
        elif mode == "squat":
            if is_seated or far_from_bench or reposition_to_bench:
                self.apply_initial_pose(model, data, seated=False)
            self.foot_x_ref = float(data.qpos[0])
            self.squat_reps = 0
            self._squat_prev_deep = False
            self.phase_label = "SQUAT_TRAINING"
        elif mode == "stand_to_sit":
            if is_seated or far_from_bench or reposition_to_bench:
                self.apply_initial_pose(model, data, seated=False)
            self.foot_x_ref = FOOT_X
            self.phase_label = "STAND_TO_SIT"
        elif mode == "gait":
            if is_seated:
                self._pending_gait_after_stand = True
                self.phase_label = "SIT_TO_STAND"
            else:
                self._reset_gait_state()
                self.phase_label = "GAIT_TRAINING"
                self.gait_y_lane = float(data.qpos[1])
        else:
            if is_seated:
                self.apply_initial_pose(model, data, seated=False)
            self.phase_label = "STANDING"

    def _bind(self, model: mujoco.MjModel) -> None:
        self._act_ids = {}
        self._qadr = {}
        self._dadr = {}
        for j in JOINT_NAMES:
            aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{j}_motor")
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, j)
            if aid >= 0 and jid >= 0:
                self._act_ids[j] = aid
                self._qadr[j] = int(model.jnt_qposadr[jid])
                self._dadr[j] = int(model.jnt_dofadr[jid])
        self._lf_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_foot")
        self._rf_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "right_foot")
        self._lf_geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "left_foot_col")
        self._rf_geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "right_foot_col")
        # Inspect real compiled MjModel anthropometric segment lengths & foot box geometry
        l_th_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_thigh")
        l_sh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_shank")
        if l_th_id >= 0:
            self.y_hip = abs(float(model.body_pos[l_th_id, 1]))
        if l_sh_id >= 0:
            self.l_thigh = abs(float(model.body_pos[l_sh_id, 2]))
        if self._lf_body >= 0:
            self.l_shank = abs(float(model.body_pos[self._lf_body, 2]))
        if self._lf_geom >= 0:
            self.ankle_h = abs(float(model.geom_pos[self._lf_geom, 2])) + float(model.geom_size[self._lf_geom, 2])
            self.foot_heel = float(model.geom_size[self._lf_geom, 0]) - float(model.geom_pos[self._lf_geom, 0])
            self.foot_toe = float(model.geom_size[self._lf_geom, 0]) + float(model.geom_pos[self._lf_geom, 0])
        self.leg_scale = (self.l_thigh + self.l_shank) / 0.880
        self.pz_ds = 0.931 * (self.l_thigh + self.l_shank) + 0.93 * self.ankle_h
        self.omega0 = math.sqrt(9.81 / max(0.55, self.pz_ds))
        self._bound_model_id = id(model)

    def apply_initial_pose(self, model: mujoco.MjModel, data: mujoco.MjData, seated: bool = True) -> None:
        if self._bound_model_id != id(model):
            self._bind(model)
        data.qvel[:] = 0.0
        data.ctrl[:] = 0.0
        data.qpos[1] = 0.0
        data.qpos[3:7] = [1.0, 0.0, 0.0, 0.0]
        if seated:
            hp, kp, ap = leg_ik_sag(FOOT_X - SEAT_PELVIS_X, SEAT_PELVIS_Z - 0.095, 0.0)
            data.qpos[0] = SEAT_PELVIS_X
            data.qpos[2] = SEAT_PELVIS_Z
            for s in ("left_", "right_"):
                data.qpos[self._qadr[f"{s}hip_roll"]] = 0.0
                data.qpos[self._qadr[f"{s}hip_yaw"]] = 0.0
                data.qpos[self._qadr[f"{s}hip_pitch"]] = hp
                data.qpos[self._qadr[f"{s}knee_pitch"]] = kp
                data.qpos[self._qadr[f"{s}ankle_roll"]] = 0.0
                data.qpos[self._qadr[f"{s}ankle_pitch"]] = ap
                data.qpos[self._qadr[f"{s}shoulder_pitch"]] = 0.30
            self.foot_x_ref = FOOT_X
        else:
            p_pel0 = np.array([FOOT_X, 0.0, self.pz_ds], dtype=np.float64)
            rpy0 = (0.0, 0.025, 0.0)
            az0 = ankle_z_for_pitch(0.0, 0.0, self.ankle_h, self.foot_heel, self.foot_toe)
            p_la0 = np.array([FOOT_X, +self.y_hip, az0], dtype=np.float64)
            p_ra0 = np.array([FOOT_X, -self.y_hip, az0], dtype=np.float64)
            ql0 = leg_ik_3d(p_pel0, rpy0, +self.y_hip, p_la0, 0.0, 0.0, self.l_thigh, self.l_shank)
            qr0 = leg_ik_3d(p_pel0, rpy0, -self.y_hip, p_ra0, 0.0, 0.0, self.l_thigh, self.l_shank)
            data.qpos[0] = float(p_pel0[0])
            data.qpos[1] = 0.0
            data.qpos[2] = float(p_pel0[2])
            cp, sp = math.cos(0.5 * rpy0[1]), math.sin(0.5 * rpy0[1])
            data.qpos[3:7] = [cp, 0.0, sp, 0.0]
            for s, qv in (("left_", ql0), ("right_", qr0)):
                data.qpos[self._qadr[f"{s}hip_roll"]] = qv[0]
                data.qpos[self._qadr[f"{s}hip_yaw"]] = qv[1]
                data.qpos[self._qadr[f"{s}hip_pitch"]] = qv[2]
                data.qpos[self._qadr[f"{s}knee_pitch"]] = qv[3]
                data.qpos[self._qadr[f"{s}ankle_roll"]] = qv[4]
                data.qpos[self._qadr[f"{s}ankle_pitch"]] = qv[5]
                data.qpos[self._qadr[f"{s}shoulder_pitch"]] = 0.0
            self.foot_x_ref = FOOT_X
            if self.session_mode == "gait":
                self._reset_gait_state()
                self.gait_y_lane = 0.0
        mujoco.mj_forward(model, data)

    def _read_grfs(self, model: mujoco.MjModel, data: mujoco.MjData) -> Tuple[float, float]:
        lf = rf = 0.0
        for ci in range(int(data.ncon)):
            c = data.contact[ci]
            g1, g2 = int(c.geom1), int(c.geom2)
            if g1 == self._lf_geom or g2 == self._lf_geom:
                mujoco.mj_contactForce(model, data, ci, self._c_force)
                lf += abs(float(self._c_force[0]))
            elif g1 == self._rf_geom or g2 == self._rf_geom:
                mujoco.mj_contactForce(model, data, ci, self._c_force)
                rf += abs(float(self._c_force[0]))
        return lf, rf

    def _run_bilateral_pose(
        self,
        model: mujoco.MjModel,
        data: mujoco.MjData,
        pelvis_x_des: float,
        pelvis_z_des: float,
        pitch_des: float,
        foot_x_ref: float,
        com_track: bool = True,
        arm_pitch: float = 0.0,
        donning_wiggle: float = 0.0,
        grav_comp_scale: float = 1.0,
    ) -> None:
        roll, pitch, yaw = quat_to_rpy(
            float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6])
        )
        wx, wy, wz = float(data.qvel[3]), float(data.qvel[4]), float(data.qvel[5])
        mujoco.mj_comPos(model, data)
        com = data.subtree_com[1]

        px_cmd = pelvis_x_des
        if com_track:
            com_x_tgt = foot_x_ref + 0.055
            ex = com_x_tgt - float(com[0])
            px_cmd += max(-0.08, min(0.08, 0.60 * ex - 0.12 * float(data.qvel[0])))

        dx = foot_x_ref - px_cmd
        dz = pelvis_z_des - 0.095
        hp, kp, ap = leg_ik_sag(dx, dz, pitch_des)

        tau_p = -2200.0 * (pitch - pitch_des) - 220.0 * wy
        tau_r = +2000.0 * roll + 200.0 * wx
        tau_y = +800.0 * yaw + 90.0 * wz

        ap_fb = 0.0
        ar_fb = 0.0
        if com_track:
            com_x_tgt = foot_x_ref + 0.055
            ex = com_x_tgt - float(com[0])
            ey = 0.0 - float(com[1])
            ap_fb = max(-0.12, min(0.12, 1.4 * ex - 0.25 * float(data.qvel[0]))) - 0.30 * (pitch - pitch_des) - 0.04 * wy
            ar_fb = max(-0.08, min(0.08, 1.0 * ey - 0.20 * float(data.qvel[1]))) + 0.35 * roll + 0.05 * wx

        # Modulate gravity compensation smoothly for assistive <-> resistive squat training feel
        # without ever destabilizing the closed-loop tracker!
        # Scale closed-loop gains cleanly by total dynamic mass (102.2 kg -> 1.000x, 135.3 kg -> 1.324x)
        mass_scale = max(0.85, min(1.50, float(np.sum(model.body_mass)) / 102.2))
        gc = max(0.55, min(1.05, grav_comp_scale))
        prof = self.profile()
        peak_t = 0.0

        for s in ("left_", "right_"):
            sm = float(prof["left_stiff_mult"] if s == "left_" else prof["right_stiff_mult"])
            sm_pose = max(0.85, min(1.12, 0.5 + 0.5 * sm)) * mass_scale
            q_hp = float(data.qpos[self._qadr[f"{s}hip_pitch"]])
            qd_hp = float(data.qvel[self._dadr[f"{s}hip_pitch"]])
            q_kp = float(data.qpos[self._qadr[f"{s}knee_pitch"]])
            qd_kp = float(data.qvel[self._dadr[f"{s}knee_pitch"]])
            q_ap = float(data.qpos[self._qadr[f"{s}ankle_pitch"]])
            qd_ap = float(data.qvel[self._dadr[f"{s}ankle_pitch"]])
            q_hr = float(data.qpos[self._qadr[f"{s}hip_roll"]])
            qd_hr = float(data.qvel[self._dadr[f"{s}hip_roll"]])
            q_ar = float(data.qpos[self._qadr[f"{s}ankle_roll"]])
            qd_ar = float(data.qvel[self._dadr[f"{s}ankle_roll"]])
            q_hy = float(data.qpos[self._qadr[f"{s}hip_yaw"]])
            qd_hy = float(data.qvel[self._dadr[f"{s}hip_yaw"]])
            q_sh = float(data.qpos[self._qadr[f"{s}shoulder_pitch"]])
            qd_sh = float(data.qvel[self._dadr[f"{s}shoulder_pitch"]])

            wig = donning_wiggle * (1.0 if s == "left_" else -1.0)
            self.q_ref_rad[f"{s}hip_roll"] = 0.0
            self.q_ref_rad[f"{s}hip_yaw"] = 0.0
            self.q_ref_rad[f"{s}hip_pitch"] = hp
            self.q_ref_rad[f"{s}knee_pitch"] = kp
            self.q_ref_rad[f"{s}ankle_roll"] = ar_fb
            self.q_ref_rad[f"{s}ankle_pitch"] = ap + ap_fb + wig
            self.q_act_rad[f"{s}hip_roll"] = q_hr
            self.q_act_rad[f"{s}hip_yaw"] = q_hy
            self.q_act_rad[f"{s}hip_pitch"] = q_hp
            self.q_act_rad[f"{s}knee_pitch"] = q_kp
            self.q_act_rad[f"{s}ankle_roll"] = q_ar
            self.q_act_rad[f"{s}ankle_pitch"] = q_ap
            u_hp = 1800.0 * sm_pose * (hp - q_hp) - 140.0 * mass_scale * qd_hp + 0.5 * tau_p * mass_scale + 0.85 * gc * float(data.qfrc_bias[self._dadr[f"{s}hip_pitch"]])
            u_kp = 2400.0 * sm_pose * (kp - q_kp) - 175.0 * mass_scale * qd_kp + 0.90 * gc * float(data.qfrc_bias[self._dadr[f"{s}knee_pitch"]])
            u_ap = 1400.0 * mass_scale * (ap + ap_fb + wig - q_ap) - 105.0 * mass_scale * qd_ap + 0.70 * gc * float(data.qfrc_bias[self._dadr[f"{s}ankle_pitch"]])
            u_hr = 1400.0 * mass_scale * (0.0 - q_hr) - 110.0 * mass_scale * qd_hr + 0.5 * tau_r * mass_scale
            u_ar = 900.0 * mass_scale * (ar_fb - q_ar) - 75.0 * mass_scale * qd_ar
            u_hy = 600.0 * mass_scale * (0.0 - q_hy) - 55.0 * mass_scale * qd_hy + 0.5 * tau_y * mass_scale
            u_sh = 90.0 * (arm_pitch - q_sh) - 12.0 * qd_sh

            for sh, u in (
                ("hip_pitch", u_hp),
                ("knee_pitch", u_kp),
                ("ankle_pitch", u_ap),
                ("hip_roll", u_hr),
                ("ankle_roll", u_ar),
                ("hip_yaw", u_hy),
                ("shoulder_pitch", u_sh),
            ):
                aid = self._act_ids[f"{s}{sh}"]
                cmin = float(model.actuator_ctrlrange[aid, 0])
                cmax = float(model.actuator_ctrlrange[aid, 1])
                uc = max(cmin, min(cmax, u))
                data.ctrl[aid] = uc
                peak_t = max(peak_t, abs(uc))
        self.peak_assist_nm = peak_t

    def _reset_gait_state(self) -> None:
        self._gait_inited = False
        self.gait_subphase = "DS_TO_LEFT"
        self.rocker_label = "DOUBLE SUPPORT"
        self.lf_pos = np.array([FOOT_X, +0.115], dtype=np.float64)
        self.rf_pos = np.array([FOOT_X, -0.115], dtype=np.float64)
        self._sw_start_pos = np.array([FOOT_X, -0.115], dtype=np.float64)
        self._px_start = FOOT_X
        self._py_start = 0.0
        self._first_step = True
        self._cur_step_len = 0.21
        self._t_ds_cur = 0.35
        self._t_ss_cur = 0.69
        self._gait_time_s = 0.0
        self._gait_ds_time_s = 0.0
        self._step_lens = []
        self._swing_knee_peak_deg = 0.0
        self._stance_hip_ext_deg = 0.0
        self.cadence_spm = 0.0
        self.step_length_m = 0.0
        self.ds_ratio_pct = 0.0
        self.swing_knee_peak_deg = 0.0
        self.hip_ext_min_deg = 0.0
        self.gait_sat_count = 0
        self.gait_act_samples = 0

    def _clinical_gait_params(self) -> Dict[str, float]:
        prof = self.profile()
        base_t_step = float(prof["t_step"])
        base_step = float(prof["step_len"]) * self.leg_scale
        base_speed = float(prof["default_speed"])
        speed_ratio = max(0.75, min(1.30, self.target_speed / max(0.15, base_speed)))
        stride_eff = max(0.72, min(1.22, self.stride_scale))
        step_len = max(0.22, min(0.50, base_step * stride_eff * (0.85 + 0.15 * speed_ratio)))
        t_step = max(0.80, min(1.35, base_t_step / max(0.80, 0.70 + 0.30 * speed_ratio)))
        ds_frac = float(prof["ds_frac"])
        t_ds = max(0.22, min(0.42, t_step * ds_frac))
        t_ss = max(0.54, t_step - t_ds)
        z_clear = float(prof["z_clear"]) * max(0.85, min(1.15, stride_eff)) * max(0.85, min(1.12, self.leg_scale))
        y_shift = float(prof["y_shift"]) * (self.y_hip / 0.115)
        if self.unassisted_pathology:
            if self.disorder == "parkinsons_fog":
                step_len = 0.16 * self.leg_scale
                t_ds, t_ss = 0.24, 0.44
                z_clear = 0.018
            elif self.disorder in ("sarcopenia_strength", "foot_drag_circumduction", "pelvic_waist_compensation"):
                step_len = 0.21 * self.leg_scale
                t_ds, t_ss = 0.38, 0.60
                z_clear = 0.028
            elif self.disorder == "incomplete_sci":
                step_len = 0.15 * self.leg_scale
                t_ds, t_ss = 0.42, 0.62
                z_clear = 0.022
            elif self.disorder == "cp_crouch":
                step_len = 0.14 * self.leg_scale
                t_ds, t_ss = 0.40, 0.60
                z_clear = 0.024
            elif self.disorder == "stroke_hemiplegia":
                step_len = 0.25 * self.leg_scale
                t_ds, t_ss = 0.36, 0.60
                z_clear = 0.052
        return {
            "t_step": t_ds + t_ss,
            "t_ds": t_ds,
            "t_ss": t_ss,
            "step_len": step_len,
            "z_clear": z_clear,
            "heel_pitch": float(prof["heel_pitch"]),
            "toeoff_pitch": float(prof["toeoff_pitch"]),
            "y_shift": y_shift,
        }

    def _init_gait_from_state(self, data: mujoco.MjData) -> None:
        lp = data.xpos[self._lf_body]
        rp = data.xpos[self._rf_body]
        self.lf_pos = np.array([float(lp[0]), float(lp[1])], dtype=np.float64)
        self.rf_pos = np.array([float(rp[0]), float(rp[1])], dtype=np.float64)
        self.gait_y_lane = 0.5 * (float(lp[1]) + float(rp[1]))
        self._px_start = float(data.qpos[0])
        self._py_start = float(data.qpos[1])
        self.gait_subphase = "DS_TO_LEFT"
        self.st_t = 0.0
        self._first_step = True
        p = self._clinical_gait_params()
        self._t_ds_cur = 0.35  # deliberate quiet-stance lateral weight shift before step 1
        self._t_ss_cur = p["t_ss"]
        self._cur_step_len = 0.55 * p["step_len"]
        self._sw_start_pos = self.rf_pos.copy()
        self._gait_inited = True

    def _run_clinical_zmp_gait(self, model: mujoco.MjModel, data: mujoco.MjData, dt: float) -> None:
        # Unassisted bare-human Complete SCI: total lower-limb paralysis (0 Nm torque -> gravity collapse!)
        if self.unassisted_pathology and self.disorder == "complete_sci":
            data.ctrl[:] = 0.0
            self.rocker_label = "NO-EXO PARALYSIS"
            self.peak_assist_nm = 0.0
            self.fog_active = False
            self._gait_time_s += dt
            return

        if not self._gait_inited:
            self._init_gait_from_state(data)

        prof = self.profile()
        gp = self._clinical_gait_params()
        t_ds_nom = gp["t_ds"]
        t_ss_nom = gp["t_ss"]
        step_len_nom = gp["step_len"]
        z_max = gp["z_clear"]
        heel_pitch = gp["heel_pitch"]
        toeoff_pitch = gp["toeoff_pitch"]
        y_shift = gp["y_shift"]
        pz_ds = self.pz_ds
        pz_amp = 0.020 * self.leg_scale
        pitch_des = 0.035
        roll_bias = 0.0
        self.fog_active = False
        if self.unassisted_pathology:
            if self.disorder == "parkinsons_fog":
                pitch_des = 0.14  # ~8.0 deg stooped posture
                pz_ds = self.pz_ds - 0.025 * self.leg_scale
                pz_amp = 0.008
                if 3.6 <= self._gait_time_s <= 5.1:
                    self.fog_active = True
            elif self.disorder in ("sarcopenia_strength", "foot_drag_circumduction", "pelvic_waist_compensation"):
                pitch_des = 0.06 if self.disorder == "foot_drag_circumduction" else 0.09
                pz_ds = self.pz_ds - 0.045 * self.leg_scale  # crouched knee-flexed weakness
                pz_amp = 0.010
            elif self.disorder == "incomplete_sci":
                pitch_des = 0.08
                pz_ds = self.pz_ds - 0.038 * self.leg_scale  # partial weakness crouch
                pz_amp = 0.009
            elif self.disorder == "cp_crouch":
                pitch_des = 0.13  # forward trunk lean during persistent crouch
                pz_ds = self.pz_ds - 0.095 * self.leg_scale  # deep 35-48 deg stance crouch!
                pz_amp = 0.008
            elif self.disorder == "stroke_hemiplegia":
                pitch_des = 0.05
                roll_bias = 0.0

        # Foot-size, stride-length & stoop-proportional ZMP law (prevents toe-edge tip across EU 35..46)
        foot_scale = self.foot_toe / 0.213
        adv_scale = min(1.0, step_len_nom / max(0.18, 0.35 * self.leg_scale))
        ss_adv = 0.17 * min(self.leg_scale, foot_scale) * adv_scale
        stoop_back = 0.14 * max(0.0, pitch_des - 0.035)

        self._gait_time_s += dt
        is_ds = self.gait_subphase in ("DS_TO_LEFT", "DS_TO_RIGHT")
        if is_ds:
            self._gait_ds_time_s += dt

        # Advance 4-subphase clinical FSM: DS_TO_LEFT -> SS_LEFT_STANCE -> DS_TO_RIGHT -> SS_RIGHT_STANCE
        # Always compute targets RELATIVE TO ACTUAL PLANTED STANCE FOOT so lateral drift can never desync CoM!
        mujoco.mj_comPos(model, data)
        com_cur = data.subtree_com[1]
        y_in_off = self.y_hip - y_shift
        w_min = max(0.185, 2.0 * self.y_hip - 0.018)
        w_max = 2.0 * self.y_hip + 0.115
        if self.gait_subphase == "DS_TO_LEFT":
            y_tgt_l = float(self.lf_pos[1]) - y_in_off
            com_ready = float(com_cur[1]) >= y_tgt_l - 0.042
            if not self.fog_active and self.st_t >= self._t_ds_cur and (com_ready or self.st_t >= 1.75 * self._t_ds_cur):
                self.gait_subphase = "SS_LEFT_STANCE"
                self.st_t = 0.0
                self._t_ss_cur = t_ss_nom
                r_fac = 0.76 if (self.unassisted_pathology and self.disorder == "stroke_hemiplegia") else 1.0
                self._cur_step_len = (0.55 if self._first_step else r_fac) * step_len_nom
                self._sw_start_pos = self.rf_pos.copy()
                self._px_start = float(self.lf_pos[0]) - 0.03
                self._py_start = y_tgt_l
        elif self.gait_subphase == "DS_TO_RIGHT":
            y_tgt_r = float(self.rf_pos[1]) + y_in_off
            com_ready = float(com_cur[1]) <= y_tgt_r + 0.042
            if not self.fog_active and self.st_t >= self._t_ds_cur and (com_ready or self.st_t >= 1.75 * self._t_ds_cur):
                self.gait_subphase = "SS_RIGHT_STANCE"
                self.st_t = 0.0
                self._t_ss_cur = t_ss_nom
                self._cur_step_len = (0.55 if self._first_step else 1.0) * step_len_nom
                self._sw_start_pos = self.lf_pos.copy()
                self._px_start = float(self.rf_pos[0]) - 0.03
                self._py_start = y_tgt_r
        elif self.gait_subphase == "SS_LEFT_STANCE":
            u_chk = self.st_t / max(0.2, self._t_ss_cur)
            if (u_chk >= 0.90 and self.right_grf_n > 60.0) or u_chk >= 1.18:
                rp = data.xpos[self._rf_body]
                old_x = float(self.rf_pos[0])
                land_x = float(rp[0])
                land_y = max(float(self.lf_pos[1]) - w_max, min(float(self.lf_pos[1]) - w_min, float(rp[1])))
                self.rf_pos = np.array([land_x, land_y], dtype=np.float64)
                self.gait_y_lane = 0.5 * (float(self.lf_pos[1]) + land_y)
                self._step_lens.append(max(0.0, land_x - float(self.lf_pos[0])))
                if not self._first_step:
                    self.step_length_m = float(np.mean(self._step_lens[-6:]))
                elif land_x - old_x > 0.05:
                    self.step_length_m = float(land_x - float(self.lf_pos[0]))
                self._first_step = False
                self.step_count += 1
                self.gait_subphase = "DS_TO_RIGHT"
                self.st_t = 0.0
                self._t_ds_cur = t_ds_nom
                self._px_start = float(data.qpos[0])
                self._py_start = float(data.qpos[1])
        elif self.gait_subphase == "SS_RIGHT_STANCE":
            u_chk = self.st_t / max(0.2, self._t_ss_cur)
            if (u_chk >= 0.90 and self.left_grf_n > 60.0) or u_chk >= 1.18:
                lp = data.xpos[self._lf_body]
                land_x = float(lp[0])
                land_y = max(float(self.rf_pos[1]) + w_min, min(float(self.rf_pos[1]) + w_max, float(lp[1])))
                self.lf_pos = np.array([land_x, land_y], dtype=np.float64)
                self.gait_y_lane = 0.5 * (land_y + float(self.rf_pos[1]))
                self._step_lens.append(max(0.0, land_x - float(self.rf_pos[0])))
                if not self._first_step:
                    self.step_length_m = float(np.mean(self._step_lens[-6:]))
                self._first_step = False
                self.step_count += 1
                self.gait_subphase = "DS_TO_LEFT"
                self.st_t = 0.0
                self._t_ds_cur = t_ds_nom
                self._px_start = float(data.qpos[0])
                self._py_start = float(data.qpos[1])

        # Read pelvis attitude & velocity before swing target so DCM lateral Capture-Point can react live
        roll, pitch, yaw = quat_to_rpy(
            float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6])
        )
        wx, wy, wz = float(data.qvel[3]), float(data.qvel[4]), float(data.qvel[5])
        com = com_cur
        vx_act = float(data.qvel[0])
        vy_act = float(data.qvel[1])
        omega0 = self.omega0
        roll_exc = max(0.0, abs(roll) - 0.155)
        vy_exc = max(0.0, abs(vy_act) - 0.30)
        dcm_shift = 0.0
        if roll_exc > 0.0 or vy_exc > 0.0:
            dcm_shift = max(-0.065, min(0.065, 0.42 * (vy_act / omega0) - 0.24 * roll))
        self.capture_step_active = False

        # Generate exact 4-rocker foot & pelvis reference trajectories
        yaw_amp = 0.120 if (self.unassisted_pathology and self.disorder == "pelvic_waist_compensation") else 0.045
        yaw_des = 0.0
        lf_z_clear = rf_z_clear = 0.0
        lf_theta = rf_theta = 0.0
        lf_x, lf_y = float(self.lf_pos[0]), float(self.lf_pos[1])
        rf_x, rf_y = float(self.rf_pos[0]), float(self.rf_pos[1])

        if self.gait_subphase in ("DS_TO_LEFT", "DS_TO_RIGHT"):
            u = max(0.0, min(1.0, self.st_t / max(0.10, self._t_ds_cur)))
            su = smoothstep(u)
            if self.gait_subphase == "DS_TO_LEFT":
                # Weight transfers onto LEFT (+Y) lead foot; RIGHT (-Y) trailing foot pushes off late (u > 0.72)
                new_x = float(self.lf_pos[0]) - 0.03 * foot_scale - stoop_back
                new_y = float(self.lf_pos[1]) - y_in_off
                if not self._first_step:
                    lead_u = max(0.0, min(1.0, u / 0.45))
                    lf_theta = heel_pitch * (1.0 - smoothstep(lead_u))
                    trail_u = max(0.0, min(1.0, (u - 0.72) / 0.28))
                    rf_theta = toeoff_pitch * smoothstep(trail_u)
                else:
                    trail_u = max(0.0, min(1.0, (u - 0.72) / 0.28))
                    rf_theta = 0.4 * toeoff_pitch * smoothstep(trail_u)
                # Keep BOTH feet actively pushing/pulling CoM across midline during DS!
                w_l = 0.5 + 0.5 * su
                w_r = 0.5 + 0.5 * (1.0 - su)
                yaw_des = -yaw_amp * (1.0 - su)
                self.rocker_label = "HEEL ROCKER" if (not self._first_step and u < 0.45) else "DOUBLE SUPPORT"
            else:
                # Weight transfers onto RIGHT (-Y) lead foot; LEFT (+Y) trailing foot pushes off late (u > 0.72)
                new_x = float(self.rf_pos[0]) - 0.03 * foot_scale - stoop_back
                new_y = float(self.rf_pos[1]) + y_in_off
                lead_u = max(0.0, min(1.0, u / 0.45))
                rf_theta = heel_pitch * (1.0 - smoothstep(lead_u))
                trail_u = max(0.0, min(1.0, (u - 0.72) / 0.28))
                lf_theta = toeoff_pitch * smoothstep(trail_u)
                w_r = 0.5 + 0.5 * su
                w_l = 0.5 + 0.5 * (1.0 - su)
                yaw_des = +yaw_amp * (1.0 - su)
                self.rocker_label = "HEEL ROCKER" if u < 0.45 else "DOUBLE SUPPORT"
            px_des = self._px_start + su * (new_x - self._px_start)
            py_des = self._py_start + su * (new_y - self._py_start)
            pz_des = pz_ds
            sw_side = ""
            st_side = ""
        else:
            u_raw = self.st_t / max(0.20, self._t_ss_cur)
            u = max(0.0, min(1.0, u_raw))
            su = smoothstep(u)
            s_arc = math.sin(math.pi * u)
            # If waiting for touchdown past u=1.0, gently settle foot downward to ensure ground contact
            z_sw = z_max * (s_arc ** 1.35) if u_raw <= 1.0 else -0.025 * min(1.0, (u_raw - 1.0) / 0.20)
            # Smooth ankle rocker in swing: toe-off (-0.17) -> mid-swing DF (+0.08) -> heel-strike (+0.14)
            is_right_sw = self.gait_subphase == "SS_LEFT_STANCE"
            df_extra = float(prof["right_dorsiflex_add"]) if is_right_sw else 0.0
            mid_df = 0.08 + df_extra
            if u < 0.50:
                th_sw = toeoff_pitch + smoothstep(u / 0.50) * (mid_df - toeoff_pitch)
            else:
                th_sw = mid_df + smoothstep((u - 0.50) / 0.50) * (heel_pitch - mid_df)
            if u_raw > 1.0:
                th_sw = heel_pitch * max(0.0, 1.0 - (u_raw - 1.0) / 0.20)

            self.capture_step_active = abs(dcm_shift) > 0.018
            nom_w = 2.0 * self.y_hip
            if is_right_sw:
                st_side, sw_side = "left", "right"
                st_x = float(self.lf_pos[0])
                st_y = float(self.lf_pos[1])
                tgt_x = st_x + self._cur_step_len
                widen_r = min(0.0, dcm_shift)
                tgt_y = max(st_y - (nom_w + 0.120), st_y - nom_w + widen_r)
                rf_x = float(self._sw_start_pos[0]) + su * (tgt_x - float(self._sw_start_pos[0]))
                circ_off = 0.0
                if self.unassisted_pathology and self.disorder == "foot_drag_circumduction":
                    circ_s = math.sin(math.pi * min(1.0, u / 0.82))
                    circ_off = -0.12 * (circ_s ** 1.3)  # outward right-leg circumduction arc!
                rf_y = float(self._sw_start_pos[1]) + su * (tgt_y - float(self._sw_start_pos[1])) + circ_off
                if self.unassisted_pathology and self.disorder == "stroke_hemiplegia":
                    rf_z_clear = 0.024 * (s_arc ** 1.3)
                    rf_theta = -0.02  # equinus foot-drop (low toe-down drag)
                else:
                    rf_z_clear = z_sw
                    rf_theta = th_sw
                if self.unassisted_pathology and self.disorder == "pelvic_waist_compensation":
                    roll_bias = +0.130 * s_arc  # Trendelenburg pelvic drop / waist obliquity
                px_des = (st_x - 0.03 * foot_scale - stoop_back) + su * ss_adv
                py_des = (st_y - y_in_off) + 0.008 * s_arc
                yaw_des = +yaw_amp * (2.0 * su - 1.0)
                w_l, w_r = 1.0, 0.0
            else:
                st_side, sw_side = "right", "left"
                st_x = float(self.rf_pos[0])
                st_y = float(self.rf_pos[1])
                tgt_x = st_x + self._cur_step_len
                widen_l = max(0.0, dcm_shift)
                tgt_y = min(st_y + (nom_w + 0.120), st_y + nom_w + widen_l)
                lf_x = float(self._sw_start_pos[0]) + su * (tgt_x - float(self._sw_start_pos[0]))
                lf_y = float(self._sw_start_pos[1]) + su * (tgt_y - float(self._sw_start_pos[1]))
                lf_z_clear = z_sw
                lf_theta = th_sw
                if self.unassisted_pathology and self.disorder == "pelvic_waist_compensation":
                    roll_bias = -0.130 * s_arc  # bilateral Trendelenburg pelvic obliquity
                px_des = (st_x - 0.03 * foot_scale - stoop_back) + su * ss_adv
                py_des = (st_y + y_in_off) - 0.008 * s_arc
                yaw_des = -yaw_amp * (2.0 * su - 1.0)
                w_l, w_r = 0.0, 1.0
            pz_des = pz_ds + pz_amp * s_arc
            if u < 0.28:
                self.rocker_label = "PUSH-OFF & LIFT"
            elif u < 0.76:
                self.rocker_label = "MID-STANCE SWING"
            else:
                self.rocker_label = "HEEL STRIKE PREP"
        if self.fog_active:
            self.rocker_label = "FOG FREEZE"

        # 3D analytical 6-DOF leg IK with smooth Capture-Point / DCM velocity damping + gentle lateral DOB trim
        vx_nom = 0.0 if (is_ds or self.fog_active) else (ss_adv / max(0.35, self._t_ss_cur))
        px_cmd = px_des - max(-0.07, min(0.07, 0.14 * (vx_act - vx_nom)))
        coronal_stress = min(1.0, max(0.0, (abs(roll) - 0.115) / 0.12) + max(0.0, (abs(vy_act) - 0.26) / 0.35))
        lat_err = float(com[1]) - py_des
        if abs(lat_err) > 0.045 and coronal_stress > 0.02:
            self._lat_dob_y = max(-0.030, min(0.030, self._lat_dob_y + 0.14 * dt * lat_err))
        else:
            self._lat_dob_y *= 0.985
        py_cmd = py_des - max(-0.08, min(0.08, 0.28 * vy_act)) - self._lat_dob_y

        p_pel_des = np.array([px_cmd, py_cmd, pz_des], dtype=np.float64)
        rpy_des = (roll_bias, pitch_des, yaw_des)
        p_la = np.array([lf_x, lf_y, ankle_z_for_pitch(lf_z_clear, lf_theta, self.ankle_h, self.foot_heel, self.foot_toe)], dtype=np.float64)
        p_ra = np.array([rf_x, rf_y, ankle_z_for_pitch(rf_z_clear, rf_theta, self.ankle_h, self.foot_heel, self.foot_toe)], dtype=np.float64)
        q_l = leg_ik_3d(p_pel_des, rpy_des, +self.y_hip, p_la, lf_theta, 0.0, self.l_thigh, self.l_shank)
        q_r = leg_ik_3d(p_pel_des, rpy_des, -self.y_hip, p_ra, rf_theta, 0.0, self.l_thigh, self.l_shank)

        # Scale closed-loop gains cleanly by total dynamic mass (102.2 kg -> 1.000x, 135.3 kg -> 1.324x)
        mass_scale = max(0.65, min(1.50, float(np.sum(model.body_mass)) / 102.2))

        # Direct ZMP ankle feedback torques scaled by effective foot load fraction * mass_scale
        load_frac = max(0.65, 1.0 - max(0.0, min(0.35, float(self.bws_unload_pct))))
        eff_scale = load_frac * mass_scale
        ar_lim = (45.0 + 65.0 * coronal_stress) * eff_scale
        ar_gain = (300.0 + 220.0 * coronal_stress) * eff_scale
        tau_ap_fb = max(-55.0 * eff_scale, min(55.0 * eff_scale, -260.0 * eff_scale * (float(com[0]) - (px_des + 0.055 * foot_scale + stoop_back)) - 90.0 * mass_scale * (vx_act - vx_nom)))
        tau_ar_fb = max(-ar_lim, min(ar_lim, -ar_gain * lat_err - (100.0 + 60.0 * coronal_stress) * mass_scale * vy_act))
        w_sum = max(1e-6, w_l + w_r)

        # Asymmetric load sharing for overload stiffening & telemetry
        grf_tot = self.left_grf_n + self.right_grf_n
        if grf_tot > 250.0:
            share_l = self.left_grf_n / grf_tot
            share_r = self.right_grf_n / grf_tot
            self.grf_asym_pct = 100.0 * max(share_l, share_r)
        else:
            share_l = share_r = 0.5
            self.grf_asym_pct = 50.0

        # Empirically sign-verified on wearable_exo.xml:
        #   +50 Nm hip_pitch -> pelvis d_pitch = +0.64 deg  => stabilizing tau_p = -kp*(pitch - pitch_des) - kd*wy
        #   +50 Nm hip_roll  -> pelvis d_roll  = -0.48 deg  => stabilizing tau_r = +kp*roll + kd*wx
        tr_mult = float(prof["trunk_stiff_mult"]) * mass_scale
        tau_p = -2200.0 * tr_mult * (pitch - pitch_des) - 220.0 * mass_scale * wy
        tau_r = (+2200.0 * (1.0 + 0.65 * coronal_stress)) * tr_mult * (roll - roll_bias) + (220.0 + 110.0 * coronal_stress) * mass_scale * wx
        tau_y = +800.0 * tr_mult * (yaw - yaw_des) + 90.0 * mass_scale * wz

        self.anti_buckle_active = False
        torques: Dict[str, float] = {}
        for side, q_des, w_s, leg_share, leg_grf in (
            ("left", q_l, w_l, share_l, self.left_grf_n),
            ("right", q_r, w_r, share_r, self.right_grf_n),
        ):
            hr_d, hy_d, hp_d, kp_d, ar_d, ap_d = q_des
            sm = float(prof["left_stiff_mult"] if side == "left" else prof["right_stiff_mult"])
            sm_eff = max(0.88 + 0.10 * w_s, min(1.12, sm)) * mass_scale
            w_m = w_s / w_sum

            # Record reference vs actual angles for live tracking-error telemetry
            for sh_k, q_r_val in (
                ("hip_roll", hr_d),
                ("hip_yaw", hy_d),
                ("hip_pitch", hp_d),
                ("knee_pitch", kp_d),
                ("ankle_roll", ar_d),
                ("ankle_pitch", ap_d),
            ):
                jn = f"{side}_{sh_k}"
                self.q_ref_rad[jn] = q_r_val
                self.q_act_rad[jn] = float(data.qpos[self._qadr[jn]])

            # Asymmetric overload boost (+12% hip/ankle roll stiffness on overloaded stance leg)
            overload_boost = 1.12 if (w_s > 0.35 and ((is_ds and leg_share > 0.68) or abs(roll) > 0.06)) else 1.0

            # Blend stance vs swing PD gains smoothly by load share w_s
            kp_hp = (1400.0 + 700.0 * w_s) * sm_eff
            kd_hp = (88.0 + 62.0 * w_s) * mass_scale
            kp_kp = (1500.0 + 900.0 * w_s) * sm_eff
            kd_kp = (94.0 + 78.0 * w_s) * mass_scale
            kp_hr = (1400.0 + 750.0 * w_s) * sm_eff * overload_boost
            kd_hr = (88.0 + 62.0 * w_s) * mass_scale
            kp_hy = (650.0 + 250.0 * w_s) * mass_scale
            kd_hy = (48.0 + 22.0 * w_s) * mass_scale
            kp_ap = (650.0 + 750.0 * w_s) * sm_eff
            kd_ap = (48.0 + 52.0 * w_s) * mass_scale
            kp_ar = (650.0 + 750.0 * w_s) * sm_eff * overload_boost
            kd_ar = (48.0 + 52.0 * w_s) * mass_scale

            gc = 0.92 * load_frac

            def _pd(jname: str, q_ref: float, kp: float, kd: float, ff_extra: float = 0.0) -> float:
                q_act = float(data.qpos[self._qadr[jname]])
                qd_act = float(data.qvel[self._dadr[jname]])
                bias = float(data.qfrc_bias[self._dadr[jname]])
                return kp * (q_ref - q_act) - kd * qd_act + gc * bias + ff_extra

            # Anti-buckle knee extension reflex (+Y axis = flexion; negative torque = extension)
            q_kp_act = float(data.qpos[self._qadr[f"{side}_knee_pitch"]])
            qd_kp_act = float(data.qvel[self._dadr[f"{side}_knee_pitch"]])
            u_buckle = 0.0
            if w_s > 0.35 and leg_grf > 300.0 and qd_kp_act > 0.35 and q_kp_act > kp_d + 0.04:
                u_buckle = -140.0 * (qd_kp_act - 0.35) - 650.0 * (q_kp_act - kp_d)
                self.anti_buckle_active = True

            torques[f"{side}_hip_roll"] = _pd(f"{side}_hip_roll", hr_d, kp_hr, kd_hr, w_m * tau_r)
            torques[f"{side}_hip_yaw"] = _pd(f"{side}_hip_yaw", hy_d, kp_hy, kd_hy, w_m * tau_y)
            torques[f"{side}_hip_pitch"] = _pd(f"{side}_hip_pitch", hp_d, kp_hp, kd_hp, w_m * tau_p)
            torques[f"{side}_knee_pitch"] = _pd(f"{side}_knee_pitch", kp_d, kp_kp, kd_kp, u_buckle)
            torques[f"{side}_ankle_roll"] = _pd(f"{side}_ankle_roll", ar_d, kp_ar, kd_ar, w_m * tau_ar_fb)
            torques[f"{side}_ankle_pitch"] = _pd(f"{side}_ankle_pitch", ap_d, kp_ap, kd_ap, w_m * tau_ap_fb)

        # Forward clinical crutch-holding arm posture with subtle reciprocal swing synced to opposite hip
        l_hp_act = float(data.qpos[self._qadr["left_hip_pitch"]])
        r_hp_act = float(data.qpos[self._qadr["right_hip_pitch"]])
        l_sh_ref = max(-0.04, min(0.40, 0.18 + 0.55 * (r_hp_act - 0.08)))
        r_sh_ref = max(-0.04, min(0.40, 0.18 + 0.55 * (l_hp_act - 0.08)))
        torques["left_shoulder_pitch"] = 85.0 * (l_sh_ref - float(data.qpos[self._qadr["left_shoulder_pitch"]])) - 10.0 * float(data.qvel[self._dadr["left_shoulder_pitch"]])
        torques["right_shoulder_pitch"] = 85.0 * (r_sh_ref - float(data.qpos[self._qadr["right_shoulder_pitch"]])) - 10.0 * float(data.qvel[self._dadr["right_shoulder_pitch"]])

        peak_t = 0.0
        for j, u in torques.items():
            aid = self._act_ids[j]
            cmin = float(model.actuator_ctrlrange[aid, 0])
            cmax = float(model.actuator_ctrlrange[aid, 1])
            if self.unassisted_pathology:
                if self.disorder == "stroke_hemiplegia" and j.startswith("right_"):
                    if j == "right_ankle_pitch" and self.gait_subphase == "SS_LEFT_STANCE":
                        u *= 0.85  # weak dorsiflexion -> foot-drop drag
                    elif j.endswith(("hip_pitch", "knee_pitch")):
                        cmin *= 0.90; cmax *= 0.90
                elif self.disorder in ("sarcopenia_strength", "foot_drag_circumduction", "pelvic_waist_compensation", "incomplete_sci", "cp_crouch") and j.endswith(("hip_pitch", "knee_pitch", "ankle_pitch")):
                    cap = 0.80 if self.disorder == "incomplete_sci" else 0.88
                    cmin *= cap; cmax *= cap
                elif self.disorder == "parkinsons_fog" and self.fog_active and j.endswith(("knee_pitch", "ankle_pitch")):
                    u += 8.0 * math.sin(2.0 * math.pi * 6.0 * self._gait_time_s)  # 6 Hz FOG festination tremor
            uc = max(cmin, min(cmax, u))
            if j.endswith(("hip_pitch", "knee_pitch", "ankle_pitch", "hip_roll")):
                self.gait_act_samples += 1
                if abs(uc) >= 0.99 * max(abs(cmin), abs(cmax)):
                    self.gait_sat_count += 1
            data.ctrl[aid] = uc
            peak_t = max(peak_t, abs(uc))
        self.peak_assist_nm = peak_t

        # Record live coronal sway & reactive torque telemetry
        self.hip_roll_l_nm = float(data.ctrl[self._act_ids["left_hip_roll"]])
        self.hip_roll_r_nm = float(data.ctrl[self._act_ids["right_hip_roll"]])
        self.ankle_roll_l_nm = float(data.ctrl[self._act_ids["left_ankle_roll"]])
        self.ankle_roll_r_nm = float(data.ctrl[self._act_ids["right_ankle_roll"]])
        self.knee_l_nm = float(data.ctrl[self._act_ids["left_knee_pitch"]])
        self.knee_r_nm = float(data.ctrl[self._act_ids["right_knee_pitch"]])
        self.pelvis_roll_deg = math.degrees(roll)
        self.com_lat_err_cm = 100.0 * (float(com[1]) - py_des)
        self.stance_width_m = abs(float(self.lf_pos[1]) - float(self.rf_pos[1]))
        if self.fall_arrest_active:
            self.coronal_mode = "BWS_ARREST"
        elif self.anti_buckle_active:
            self.coronal_mode = "ANTI_BUCKLE"
        elif self.capture_step_active:
            self.coronal_mode = "CAPTURE_STEP"
        elif coronal_stress > 0.15:
            self.coronal_mode = "SWAY_RECOVERY"
        elif is_ds and self.grf_asym_pct > 68.0:
            self.coronal_mode = "ASYM_BRACE"
        else:
            self.coronal_mode = "NOMINAL"

        # Live clinical gait metrics
        if self._gait_time_s > 0.5 and self.step_count > 0:
            self.cadence_spm = 60.0 * self.step_count / self._gait_time_s
            self.ds_ratio_pct = 100.0 * self._gait_ds_time_s / self._gait_time_s
        lk_deg = math.degrees(float(data.qpos[self._qadr["left_knee_pitch"]]))
        rk_deg = math.degrees(float(data.qpos[self._qadr["right_knee_pitch"]]))
        self.swing_knee_peak_deg = max(self.swing_knee_peak_deg, lk_deg, rk_deg)
        lh_deg = math.degrees(l_hp_act)
        rh_deg = math.degrees(r_hp_act)
        if self._gait_time_s > 1.0:
            self.hip_ext_min_deg = min(self.hip_ext_min_deg, lh_deg, rh_deg)

        self.st_t += dt

    def _run_sit_to_stand_step(self, model: mujoco.MjModel, data: mujoco.MjData, s: float) -> None:
        if s < 0.45:
            u = smoothstep(s / 0.45)
            px_d = SEAT_PELVIS_X + u * ((FOOT_X - 0.06) - SEAT_PELVIS_X)
            pz_d = SEAT_PELVIS_Z + u * 0.05
            p_d = 0.02 + u * 0.44
            arm_p = 0.30 + u * 0.45
            com_tr = u > 0.70
        else:
            u = smoothstep((s - 0.45) / 0.55)
            px_d = (FOOT_X - 0.06) + u * ((FOOT_X + 0.02) - (FOOT_X - 0.06))
            pz_d = (SEAT_PELVIS_Z + 0.05) + u * (STAND_PELVIS_Z - (SEAT_PELVIS_Z + 0.05))
            p_d = 0.46 * (1.0 - u)
            arm_p = 0.75 * (1.0 - u)
            com_tr = True
        self._run_bilateral_pose(model, data, px_d, pz_d, p_d, FOOT_X, com_track=com_tr, arm_pitch=arm_p)

    def _run_stand_to_sit_step(self, model: mujoco.MjModel, data: mujoco.MjData, s: float) -> None:
        if s < 0.68:
            u = smoothstep(s / 0.68)
            px_d = (FOOT_X + 0.02) + u * ((SEAT_PELVIS_X + 0.04) - (FOOT_X + 0.02))
            pz_d = STAND_PELVIS_Z + u * ((SEAT_PELVIS_Z + 0.01) - STAND_PELVIS_Z)
            p_d = u * 0.38
            arm_p = u * 0.55
            com_tr = u < 0.78
        else:
            u = smoothstep((s - 0.68) / 0.32)
            px_d = (SEAT_PELVIS_X + 0.04) + u * (SEAT_PELVIS_X - (SEAT_PELVIS_X + 0.04))
            pz_d = (SEAT_PELVIS_Z + 0.01) + u * (SEAT_PELVIS_Z - (SEAT_PELVIS_Z + 0.01))
            p_d = 0.38 * (1.0 - u) + 0.02 * u
            arm_p = 0.55 * (1.0 - u) + 0.30 * u
            com_tr = False
        self._run_bilateral_pose(model, data, px_d, pz_d, p_d, FOOT_X, com_track=com_tr, arm_pitch=arm_p)

    def _run_squat_step(self, model: mujoco.MjModel, data: mujoco.MjData, rep_t: float) -> None:
        s_rep = (rep_t % 2.5) / 2.5
        if s_rep < 0.40:
            d = smoothstep(s_rep / 0.40)
            self.squat_subphase = "Eccentric Descent"
        elif s_rep < 0.60:
            d = 1.0
            self.squat_subphase = "Isometric Hold"
        else:
            d = 1.0 - smoothstep((s_rep - 0.60) / 0.40)
            self.squat_subphase = "Concentric Lift"

        is_deep = d >= 0.90
        if is_deep and not self._squat_prev_deep:
            self.squat_reps += 1
        self._squat_prev_deep = is_deep

        depth = max(0.14, min(0.34, self.squat_depth))
        depth_frac = depth / 0.28
        pz_d = STAND_PELVIS_Z - d * depth
        px_d = (self.foot_x_ref + 0.02) - d * (0.11 * depth_frac)
        p_d = d * (0.34 * depth_frac)
        arm_p = d * (0.65 * depth_frac)
        # Map assist_pct (-30 .. +100) smoothly into gravity-comp blend (0.72 .. 1.02)
        gc = 0.78 + 0.24 * ((self.assist_pct + 30.0) / 130.0)
        self._run_bilateral_pose(
            model, data, px_d, pz_d, p_d, self.foot_x_ref, com_track=True, arm_pitch=arm_p, grav_comp_scale=gc
        )

    def compute_ctrl(self, model: mujoco.MjModel, data: mujoco.MjData) -> None:
        if self._bound_model_id != id(model):
            self._bind(model)

        t = float(data.time)
        dt = t - self.last_t
        if dt < 0.0 or dt > 0.2:
            self.last_t = t
            dt = float(model.opt.timestep)
        self.last_t = t

        mujoco.mj_comPos(model, data)
        com = data.subtree_com[1].copy()
        if self._com_prev is None or dt <= 1e-9:
            cv = np.zeros(3, dtype=np.float64)
        else:
            cv = (com - self._com_prev) / dt
        self._com_prev = com
        self.vx_filt += 0.10 * (float(cv[0]) - self.vx_filt)
        self.vy_filt += 0.10 * (float(cv[1]) - self.vy_filt)

        roll, pitch, _ = quat_to_rpy(
            float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6])
        )
        self.tilt_deg = math.degrees(math.hypot(roll, pitch))
        self.knee_deg = math.degrees(float(data.qpos[self._qadr["left_knee_pitch"]]))
        self.left_grf_n, self.right_grf_n = self._read_grfs(model, data)

        # AUTO FULL SESSION TIMELINE
        if self.session_mode == "auto_full":
            if self.phase_label == "SEATED_DONNING":
                self.squat_subphase = "-"
                wig = 0.03 * math.sin(2.0 * math.pi * 1.4 * self.phase_t)
                self._run_bilateral_pose(model, data, SEAT_PELVIS_X, SEAT_PELVIS_Z, 0.02, FOOT_X, com_track=False, arm_pitch=0.30, donning_wiggle=wig)
                if self.phase_t >= 2.5:
                    self.phase_label = "SIT_TO_STAND"
                    self.phase_t = 0.0
                    return
            elif self.phase_label == "SIT_TO_STAND":
                self._run_sit_to_stand_step(model, data, min(1.0, self.phase_t / 2.5))
                if self.phase_t >= 2.5:
                    self.phase_label = "SQUAT_TRAINING"
                    self.phase_t = 0.0
                    self.foot_x_ref = FOOT_X
                    self._squat_prev_deep = False
                    return
            elif self.phase_label == "SQUAT_TRAINING":
                self._run_squat_step(model, data, self.phase_t)
                if self.phase_t >= 5.0:
                    self.phase_label = "STAND_TO_SIT"
                    self.phase_t = 0.0
                    self.squat_subphase = "-"
                    return
            elif self.phase_label == "STAND_TO_SIT":
                self._run_stand_to_sit_step(model, data, min(1.0, self.phase_t / 2.5))
                if self.phase_t >= 2.5:
                    self.phase_label = "SEATED_REST"
                    self.phase_t = 0.0
                    return
            elif self.phase_label == "SEATED_REST":
                self._run_bilateral_pose(model, data, SEAT_PELVIS_X, SEAT_PELVIS_Z, 0.02, FOOT_X, com_track=False, arm_pitch=0.30)
                if self.phase_t >= 1.5:
                    self.phase_label = "SIT_TO_STAND_FOR_GAIT"
                    self.phase_t = 0.0
                    return
            elif self.phase_label == "SIT_TO_STAND_FOR_GAIT":
                self._run_sit_to_stand_step(model, data, min(1.0, self.phase_t / 2.5))
                if self.phase_t >= 2.5:
                    self.phase_label = "STAND_PREP"
                    self.phase_t = 0.0
                    return
            elif self.phase_label == "STAND_PREP":
                u_sp = smoothstep(min(1.0, self.phase_t / 0.65))
                pz_sp = STAND_PELVIS_Z + u_sp * (0.908 - STAND_PELVIS_Z)
                p_sp = u_sp * 0.030
                self._run_bilateral_pose(model, data, FOOT_X + 0.01, pz_sp, p_sp, FOOT_X, com_track=True, arm_pitch=0.0)
                if self.phase_t >= 0.70:
                    self._reset_gait_state()
                    self.phase_label = "GAIT_TRAINING"
                    self.phase_t = 0.0
                    self.gait_y_lane = float(data.qpos[1])
                    return
            else:
                self._run_clinical_zmp_gait(model, data, dt)
            self.phase_t += dt
            return

        # DIRECT SINGLE-EXERCISE MODES
        if self.phase_label == "SEATED_DONNING":
            self.squat_subphase = "-"
            wig = 0.025 * math.sin(2.0 * math.pi * 1.2 * self.phase_t)
            self._run_bilateral_pose(model, data, SEAT_PELVIS_X, SEAT_PELVIS_Z, 0.02, FOOT_X, com_track=False, arm_pitch=0.30, donning_wiggle=wig)
        elif self.phase_label == "SIT_TO_STAND":
            self._run_sit_to_stand_step(model, data, min(1.0, self.phase_t / 2.5))
            if self.phase_t >= 2.5:
                self.phase_t = 0.0
                if self._pending_gait_after_stand:
                    self._pending_gait_after_stand = False
                    self.phase_label = "STAND_PREP"
                else:
                    self.phase_label = "STANDING"
                return
        elif self.phase_label == "STAND_PREP":
            u_sp = smoothstep(min(1.0, self.phase_t / 0.65))
            pz_sp = STAND_PELVIS_Z + u_sp * (0.908 - STAND_PELVIS_Z)
            p_sp = u_sp * 0.030
            self._run_bilateral_pose(model, data, FOOT_X + 0.01, pz_sp, p_sp, FOOT_X, com_track=True, arm_pitch=0.0)
            if self.phase_t >= 0.70:
                self._reset_gait_state()
                self.phase_label = "GAIT_TRAINING"
                self.phase_t = 0.0
                self.gait_y_lane = float(data.qpos[1])
                return
        elif self.phase_label == "SQUAT_TRAINING":
            self._run_squat_step(model, data, self.phase_t)
        elif self.phase_label == "STAND_TO_SIT":
            self._run_stand_to_sit_step(model, data, min(1.0, self.phase_t / 2.5))
            if self.phase_t >= 2.5:
                self.phase_label = "SEATED_REST"
                self.phase_t = 0.0
                return
        elif self.phase_label == "SEATED_REST":
            self._run_bilateral_pose(model, data, SEAT_PELVIS_X, SEAT_PELVIS_Z, 0.02, FOOT_X, com_track=False, arm_pitch=0.30)
        elif self.phase_label == "GAIT_TRAINING":
            self.squat_subphase = "-"
            self._run_clinical_zmp_gait(model, data, dt)
        else:
            self.squat_subphase = "-"
            self._run_bilateral_pose(model, data, self.foot_x_ref + 0.02, STAND_PELVIS_Z, 0.0, self.foot_x_ref, com_track=True, arm_pitch=0.0)

        self.phase_t += dt

    def compute_bws_wrench(self, model: mujoco.MjModel, data: mujoco.MjData) -> np.ndarray:
        """Compute exact overhead ceiling BWS harness wrench [Fx, Fy, Fz, Tx, Ty, Tz] anchored above pelvis."""
        w = np.zeros(6, dtype=np.float64)
        pct = max(0.0, min(0.30, float(self.bws_unload_pct)))
        if pct <= 0.0:
            self.bws_force_n = 0.0
            self.fall_arrest_active = False
            return w
        total_mass = float(np.sum(model.body_mass))
        unload_n = pct * total_mass * 9.81
        pz = float(data.qpos[2])
        vz = float(data.qvel[2])
        roll, pitch, _ = quat_to_rpy(float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6]))
        wx, wy = float(data.qvel[3]), float(data.qvel[4])
        arrest_n = 0.0
        if pz < 0.84 or abs(roll) > 0.28:
            arrest_n = 4500.0 * max(0.0, 0.84 - pz) + 300.0 * max(0.0, -vz)
            self.fall_arrest_active = True
        else:
            self.fall_arrest_active = False
        fz = unload_n + arrest_n
        # Realistic ZeroG/LiteGait steel cable (ISO 10535 >= 2,500 N) attached to PEL-126 D-rings (+0.14 m above pelvis)
        dy = float(data.qpos[1]) - float(self.gait_y_lane)
        vy = float(data.qvel[1])
        fy_lim = 260.0 if self.fall_arrest_active else 140.0
        fy = max(-fy_lim, min(fy_lim, -(fz / 0.85) * dy - 55.0 * vy))
        tx = -(fz * 0.42) * roll - 32.0 * wx
        if self.fall_arrest_active:
            tx += -380.0 * roll - 45.0 * wx
        ty = -(fz * 0.25) * (pitch - 0.03) - 18.0 * wy
        w[1] = fy
        w[2] = fz
        w[3] = tx
        w[4] = ty
        self.bws_force_n = fz
        return w

    def compute_crutch_brace_wrench(self, model: mujoco.MjModel, data: mujoco.MjData) -> np.ndarray:
        """Optional physical bilateral CrutchUI-2L forearm-crutch lateral bracing wrench on human_torso.

        Default crutch_assist_max_n = 0.0 (unassisted exoskeleton).
        When > 0 (e.g. 125.0 N), models realistic human arm bracing through planted forearm crutches
        against lateral sway, lean, or external shoves.
        """
        w = np.zeros(6, dtype=np.float64)
        fmax = max(0.0, float(self.crutch_assist_max_n))
        if fmax <= 0.0:
            self.crutch_force_y_n = 0.0
            return w
        mujoco.mj_comPos(model, data)
        com_y = float(data.subtree_com[1][1])
        dy = com_y - float(self.gait_y_lane)
        vy = float(data.qvel[1])
        roll, _, _ = quat_to_rpy(float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6]))
        wx = float(data.qvel[3])
        if abs(roll) <= 0.065 and abs(vy) <= 0.18 and abs(dy) <= 0.045:
            self.crutch_force_y_n = 0.0
            return w
        fy_c = max(-fmax, min(fmax, -650.0 * dy - 180.0 * vy + 620.0 * roll + 60.0 * wx))
        tx_c = max(-45.0, min(45.0, -260.0 * roll - 32.0 * wx))
        fz_c = min(70.0, 0.45 * abs(fy_c))
        w[1] = fy_c
        w[2] = fz_c
        w[3] = tx_c
        self.crutch_force_y_n = fy_c
        return w

    def compute_therapist_spot_wrench(
        self,
        model: mujoco.MjModel,
        data: mujoco.MjData,
        max_fy_n: float = 35.0,
        max_tx_nm: float = 20.0,
    ) -> np.ndarray:
        """Compute physical therapist spotting guidance wrench on pelvis (PEL-125 rear grab handles)."""
        w = np.zeros(6, dtype=np.float64)
        roll, _, _ = quat_to_rpy(
            float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6])
        )
        wx = float(data.qvel[3])
        pt_fy = max(-max_fy_n, min(max_fy_n, -140.0 * (float(data.qpos[1]) - float(self.gait_y_lane)) - 30.0 * float(data.qvel[1])))
        pt_tx = max(-max_tx_nm, min(max_tx_nm, -90.0 * roll - 15.0 * wx))
        w[1] = pt_fy
        w[3] = pt_tx
        self.therapist_spot_n = abs(pt_fy)
        return w

    def apply_anatomical_biomechanics(self, model: mujoco.MjModel, data: mujoco.MjData) -> Dict[str, Any]:
        """Inject Riener-Edrich (1999) passive elastic moments, MAS 0-4 spasticity,
        drive 18 Rajagopal Hill-type <muscle> actuators, and compute live Voigt pHRI cuff telemetry.
        """
        cuff_k_n = 3500.0
        cuff_k_s = 1800.0
        cuff_area_m2 = 0.034  # realistic Rev 6.1 ANSUR II contoured thigh cuff (150 mm x 227 mm)
        preload_kpa = 3.2
        max_passive = 0.0
        max_spasm = 0.0
        max_mus_f = 0.0
        peak_pressure_kpa = preload_kpa
        peak_shear_n = 0.0
        peak_slip_mm = 0.0
        p_exo_w = 0.0
        p_loss_w = 0.0
        mtp_deg_max = 0.0

        # Clear passive/spastic DOFs safely before injecting biological torques
        for side, s_tag in (("left", "l"), ("right", "r")):
            q_hp = float(data.qpos[self._qadr[f"{side}_hip_pitch"]])
            q_kp = float(data.qpos[self._qadr[f"{side}_knee_pitch"]])
            q_ap = float(data.qpos[self._qadr[f"{side}_ankle_pitch"]])
            qd_hp = float(data.qvel[self._dadr[f"{side}_hip_pitch"]])
            qd_kp = float(data.qvel[self._dadr[f"{side}_knee_pitch"]])
            qd_ap = float(data.qvel[self._dadr[f"{side}_ankle_pitch"]])

            # Riener & Edrich (1999) biarticular double-exponential passive moments (clamped ±80 Nm)
            qh_d, qk_d, qa_d = math.degrees(q_hp), math.degrees(q_kp), math.degrees(q_ap)
            def _sexp(x: float) -> float:
                return math.exp(max(-20.0, min(20.0, x)))
            m_hp = (_sexp(1.4655 - 0.0034 * qk_d - 0.0750 * qh_d) - _sexp(1.3403 - 0.0226 * qk_d + 0.0305 * qh_d)) - (_sexp(1.4655) - _sexp(1.3403))
            m_kp = (_sexp(1.800 - 0.0460 * qa_d - 0.0352 * qk_d + 0.0217 * qh_d) - _sexp(-3.971 - 0.0004 * qa_d + 0.0495 * qk_d - 0.0128 * qh_d) + _sexp(2.220 - 0.150 * qk_d)) - (_sexp(1.800) - _sexp(-3.971) + _sexp(2.220))
            m_ap = (_sexp(2.1016 - 0.0843 * qa_d - 0.0176 * qk_d) - _sexp(-7.9763 + 0.1949 * qa_d + 0.0008 * qk_d)) - (_sexp(2.1016) - _sexp(-7.9763))
            p_hp = max(-60.0, min(60.0, m_hp))
            p_kp = max(-60.0, min(60.0, m_kp))
            p_ap = max(-60.0, min(60.0, m_ap))

            # Modified Ashworth Scale (MAS 0-4) velocity-dependent spastic stretch reflex
            g = int(max(0, min(4, self.mas_spasticity_grade)))
            if g > 0 and (side == "right" or self.disorder == "complete_sci"):
                kv = (0.0, 4.0, 9.5, 16.5, 26.0)[g]
                tb = (0.0, 0.5, 2.0, 5.0, 10.5)[g]
                s_hp = (-math.copysign(tb * 1.15, qd_hp) - kv * 1.15 * qd_hp) if abs(qd_hp) > 0.02 else 0.0
                s_kp = (-math.copysign(tb, qd_kp) - kv * qd_kp) if abs(qd_kp) > 0.02 else 0.0
                s_ap = (-math.copysign(tb * 0.65, qd_ap) - kv * 0.65 * qd_ap) if abs(qd_ap) > 0.02 else 0.0
            else:
                s_hp = s_kp = s_ap = 0.0

            # Gentle biological joint injection (scaled 0.35 for passive smoothness vs stiff exoskeleton fight)
            data.qfrc_applied[self._dadr[f"{side}_hip_pitch"]] = 0.35 * p_hp + s_hp
            data.qfrc_applied[self._dadr[f"{side}_knee_pitch"]] = 0.35 * p_kp + s_kp
            data.qfrc_applied[self._dadr[f"{side}_ankle_pitch"]] = 0.35 * p_ap + s_ap
            max_passive = max(max_passive, abs(p_hp), abs(p_kp), abs(p_ap))
            max_spasm = max(max_spasm, abs(s_hp), abs(s_kp), abs(s_ap))

            # Drive 9 Rajagopal Hill-type <muscle> actuators per leg
            is_st = (side == "left" and self.left_grf_n > 150.0) or (side == "right" and self.right_grf_n > 150.0)
            a_base = max(0.0, min(1.0, float(self.muscle_act_scale)))
            sp_act = min(0.65, 0.16 * g * max(0.0, abs(qd_kp) - 0.15)) if g >= 2 else 0.0
            act_map = {
                "iliopsoas": a_base * (0.15 if is_st else 0.65),
                "gluteus_maximus": a_base * (0.70 if is_st else 0.10),
                "gluteus_medius": a_base * (0.75 if is_st else 0.12),
                "rectus_femoris": a_base * (0.45 if is_st else 0.30) + sp_act * 0.6,
                "vastus_lat": a_base * (0.65 if is_st else 0.15) + sp_act * 0.8,
                "hamstrings": a_base * (0.35 if is_st else 0.40) + sp_act * 0.5,
                "gastrocnemius": a_base * (0.70 if is_st else 0.10) + sp_act * 0.7,
                "soleus": a_base * (0.85 if is_st else 0.08) + sp_act * 0.6,
                "tibialis_anterior": a_base * (0.12 if is_st else 0.75),
            }
            for mn, aval in act_map.items():
                aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"m_{mn}_{s_tag}")
                if aid >= 0:
                    data.ctrl[aid] = max(0.0, min(1.0, aval))
                    max_mus_f = max(max_mus_f, abs(float(data.actuator_force[aid])))

            # Real-time Voigt soft-tissue cuff normal force, ICR misalignment shear & Yandell (2017) efficiency
            tau_kp = abs(float(data.ctrl[self._act_ids[f"{side}_knee_pitch"]]))
            tau_hp = abs(float(data.ctrl[self._act_ids[f"{side}_hip_pitch"]]))
            f_norm = (tau_hp / 0.24 + tau_kp / 0.22) * 0.48
            dx_icr_m = math.hypot(0.014 * math.sin(max(0.0, q_kp)), 0.0045 * (1.0 - math.cos(max(0.0, q_kp))))
            # Passive ±15 mm slider absorbs 80% of polycentric ICR shear vs rigid 1-axis knee!
            eff_icr_m = dx_icr_m * (0.20 if self.icr_slider_enabled else 1.00)
            f_icr_shear = cuff_k_s * eff_icr_m * 3.6
            f_tot_shear = f_icr_shear + 0.12 * f_norm
            slip_m = f_tot_shear / (cuff_k_s * 5.2)
            # Include localized edge-pressure concentration under rigid misaligned cuff
            edge_mult = 1.0 if self.icr_slider_enabled else 1.65
            p_kpa = preload_kpa + (f_norm * edge_mult) / (cuff_area_m2 * 1000.0)
            peak_pressure_kpa = max(peak_pressure_kpa, p_kpa)
            peak_shear_n = max(peak_shear_n, f_tot_shear)
            peak_slip_mm = max(peak_slip_mm, 1000.0 * slip_m)

            # Drive physical Voigt cuff sensor pad slides inside MuJoCo (visual + inertial coupling)
            cid_s = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"cuff_thigh_{side}_shear")
            if cid_s >= 0:
                data.qfrc_applied[int(model.jnt_dofadr[cid_s])] = f_tot_shear * 0.35
            cid_n = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"cuff_thigh_{side}_norm")
            if cid_n >= 0:
                data.qfrc_applied[int(model.jnt_dofadr[cid_n])] = f_norm * 0.35

            p_exo_w += tau_hp * abs(qd_hp) + tau_kp * abs(qd_kp)
            p_loss_w += f_tot_shear * abs(qd_kp) * 0.045 + (f_norm * f_norm) / (cuff_k_n * 18.0)

            mtp_jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"{side}_mtp_pitch")
            if mtp_jid >= 0:
                mtp_deg_max = max(mtp_deg_max, abs(math.degrees(float(data.qpos[int(model.jnt_qposadr[mtp_jid])]))))

        eff_pct = 100.0 * max(0.55, min(0.98, 1.0 - p_loss_w / max(8.0, p_exo_w))) if p_exo_w > 4.0 else 95.0
        tel = {
            "max_passive_nm": max_passive,
            "max_spasm_nm": max_spasm,
            "max_muscle_force_n": max_mus_f,
            "peak_skin_pressure_kpa": peak_pressure_kpa,
            "peak_shear_n": peak_shear_n,
            "peak_slip_mm": peak_slip_mm,
            "yandell_eff_pct": eff_pct,
            "mtp_deg_max": mtp_deg_max,
        }
        self.anatomical_telemetry = tel
        return tel

    def compute_motor_electrical_telemetry(
        self,
        model: mujoco.MjModel,
        data: mujoco.MjData,
        drive_spec: str = "clinical_24_1",
    ) -> Dict[str, Any]:
        """Compute real-time PMSM FOC phase currents (Iq), DQ voltages (Vdq), power, and 48 V 15S4P bus sag/regen.

        Supported drive_spec presets:
          - "clinical_24_1": Properly sized frameless clinical stator (TQ ILM85x26 / Kollmorgen TBM2G class)
              ASM-200A (HP/KP/HR): G=24.0, eta=0.88, Kt=0.26 Nm/A, p=21, R_hot=0.140 ohm, L=95 uH
              ASM-200B (HY/AP/AR): G=20.0, eta=0.88, Kt=0.20 Nm/A, p=14, R_hot=0.180 ohm, L=115 uH
          - "qdd_9p75_baseline": Original small-QDD 17.5 Nm reference (undersized for 135.3 kg peak torque)
              ASM-200A: G=9.75, eta=0.93, Kt=0.28 Nm/A, p=21, R_hot=0.276 ohm, L=85 uH
              ASM-200B: G=9.75, eta=0.93, Kt=0.22 Nm/A, p=14, R_hot=0.340 ohm, L=110 uH
        """
        v_oc = 48.0
        r_pack = 0.0555
        p_avionics = 18.0
        r_ds_on = 0.0023

        joints_out: Dict[str, Dict[str, float]] = {}
        p_elec_sum = 0.0
        peak_iq_a = 0.0
        peak_vdq_v = 0.0
        sq_err_sum = 0.0
        n_track = 0

        for j in JOINT_NAMES[:12]:
            aid = self._act_ids[j]
            tau_j = float(data.ctrl[aid])
            qd_j = float(data.qvel[self._dadr[j]])
            is_200a = j.endswith(("hip_pitch", "knee_pitch", "hip_roll"))
            if drive_spec == "qdd_9p75_baseline":
                g_ratio, eta_g = 9.75, 0.93
                if is_200a:
                    kt, pp, r_ph, l_ph = 0.28, 21.0, 0.276, 85e-6
                else:
                    kt, pp, r_ph, l_ph = 0.22, 14.0, 0.340, 110e-6
            else:
                if is_200a:
                    g_ratio, eta_g = 24.0, 0.88
                    kt, pp, r_ph, l_ph = 0.26, 21.0, 0.140, 95e-6
                else:
                    g_ratio, eta_g = 20.0, 0.88
                    kt, pp, r_ph, l_ph = 0.20, 14.0, 0.180, 115e-6

            omega_m = g_ratio * qd_j
            if tau_j * qd_j >= 0.0:
                tau_m = tau_j / (g_ratio * eta_g)
            else:
                tau_m = (tau_j * eta_g) / g_ratio

            i_q = tau_m / kt
            omega_e = pp * omega_m
            lam_m = kt / (1.5 * pp)
            v_d = -omega_e * l_ph * i_q
            v_q = r_ph * i_q + omega_e * lam_m
            v_dq = math.hypot(v_d, v_q)

            p_mech = tau_m * omega_m
            p_cu = 1.5 * (i_q * i_q) * (r_ph + 2.0 * r_ds_on)
            p_elec = p_mech + p_cu + 0.8

            err_deg = 0.0
            if j in self.q_ref_rad and j in self.q_act_rad:
                err_deg = math.degrees(self.q_ref_rad[j] - self.q_act_rad[j])
                sq_err_sum += err_deg * err_deg
                n_track += 1

            joints_out[j] = {
                "tau_nm": tau_j,
                "vel_rad_s": qd_j,
                "iq_a": i_q,
                "vdq_v": v_dq,
                "p_elec_w": p_elec,
                "err_deg": err_deg,
            }
            p_elec_sum += p_elec
            peak_iq_a = max(peak_iq_a, abs(i_q))
            peak_vdq_v = max(peak_vdq_v, v_dq)

        p_tot = p_elec_sum + p_avionics
        disc = max(1.0, v_oc * v_oc - 4.0 * r_pack * p_tot)
        i_bus = (v_oc - math.sqrt(disc)) / (2.0 * r_pack)
        v_bus = max(37.5, min(58.0, v_oc - i_bus * r_pack))
        v_svpwm_max = v_bus / math.sqrt(3.0)
        svpwm_mod_pct = 100.0 * peak_vdq_v / max(1.0, v_svpwm_max)
        track_rms = math.sqrt(sq_err_sum / n_track) if n_track > 0 else 0.0
        self.track_rms_deg = track_rms

        res = {
            "drive_spec": drive_spec,
            "v_bus_v": v_bus,
            "i_bus_a": i_bus,
            "p_tot_w": p_tot,
            "peak_iq_a": peak_iq_a,
            "peak_vdq_v": peak_vdq_v,
            "v_svpwm_max_v": v_svpwm_max,
            "svpwm_mod_max_pct": svpwm_mod_pct,
            "track_rms_deg": track_rms,
            "joints": joints_out,
        }
        self.elec_telemetry = res
        return res
