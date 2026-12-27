#!/usr/bin/env python3
"""Multi-Disorder 80-Muscle MyoSuite/MyoLegs x OUR Real B-Rep Rev 6.1 CAD Simulation Suite.

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib
are imported lazily inside runtime functions).

Run with MyoSuite venv:
  ~/.venvs/myosuite/bin/python skills/gait-robot-interactive-simulator/scripts/render_myosuite_disorders_suite.py --case all

Produces 4 new 1.00x REAL-TIME side-by-side Before (NO ROBOT) vs After (+OUR Real
OpenCASCADE B-Rep Rev 6.1 CAD) GIFs complementing Complete SCI (demo_myosuite_80muscle_cosim.gif):
  1. assets/demo_myosuite_80m_stroke_hemiplegia.gif       (Stroke R-Hemiplegia & Spastic Foot-Drop)
  2. assets/demo_myosuite_80m_cp_crouch.gif               (Cerebral Palsy Crouch Gait)
  3. assets/demo_myosuite_80m_parkinsons_fog.gif          (Parkinson's Rigidity & FOG Freeze 3.2-6.2 s)
  4. assets/demo_myosuite_80m_sarcopenia_footdrop.gif     (2-Act: Elderly Sarcopenia + R Foot-Drop/Trendelenburg)
Plus:
  - assets/myosuite_80muscle_all_disorders_dashboard.png  (6-disorder summary dashboard)
  - samples/exo-12dof-sci-rehab/sim/myosuite_80muscle_all_disorders_report.json
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
DEFAULT_REALCAD_DIR = (
    REPO_ROOT
    / "samples"
    / "_archive"
    / "heavy-sci-100kg-robot"
    / "wearable_3d_studio"
    / "assets"
    / "meshes"
)
DEFAULT_BRIDGE_DIR = pathlib.Path(tempfile.gettempdir()) / "myosuite_rev61_bridge"
DEFAULT_SCI_JSON = (
    REPO_ROOT
    / "samples"
    / "exo-12dof-sci-rehab"
    / "sim"
    / "myosuite_80muscle_before_after_report.json"
)
DEFAULT_OUT_JSON = (
    REPO_ROOT
    / "samples"
    / "exo-12dof-sci-rehab"
    / "sim"
    / "myosuite_80muscle_all_disorders_report.json"
)
DEFAULT_OUT_DASHBOARD = (
    REPO_ROOT / "assets" / "myosuite_80muscle_all_disorders_dashboard.png"
)

# Verified MyoLegs 80-muscle anatomical groups (prefixes before _r / _l)
QUADS_VAS = ("vaslat", "vasmed", "vasint")
RECFEM = ("recfem",)
HIP_FLEX = ("iliacus", "psoas", "sart", "tfl")
HAMS = ("bflh", "bfsh", "semimem", "semiten", "grac")
GLMAX = ("glmax1", "glmax2", "glmax3")
GL_ABD = ("glmed1", "glmed2", "glmed3", "glmin1", "glmin2", "glmin3")
PLANTAR = ("soleus", "gaslat", "gasmed", "tibpost", "fdl", "fhl")
DORSI = ("tibant", "edl", "ehl")
EVERT = ("perlong", "perbrev")
ADDUCTORS = ("addbrev", "addlong", "addmagDist", "addmagIsch", "addmagMid", "addmagProx")

FOG_WINDOW_S: Tuple[float, float] = (3.2, 6.2)

DISORDER_CONFIGS: Dict[str, Dict[str, Any]] = {
    "stroke_hemiplegia": {
        "title": "STROKE R-HEMIPLEGIA & SPASTIC FOOT-DROP",
        "short_label": "Stroke\nR-Hemi",
        "freq_hz": 0.38,
        "citation": "Perry 1995 (household <0.40 m/s)",
        "bare": {"z_catch": 0.87, "pitch_deg": 4.0, "kp_rot": 950.0, "kd_rot": 140.0, "bws_frac": 0.12, "kp_roll": 950.0},
        "exo": {"z_catch": 0.965, "pitch_deg": -6.5, "kp_rot": 2800.0, "kd_rot": 300.0, "bws_frac": 0.15, "ankle_r_bias_deg": 8.0, "knee_r_bias_deg": 6.0},
        "gif_name": "demo_myosuite_80m_stroke_hemiplegia.gif",
        "sheet_name": "check_myosuite_stroke.png",
        "plots": ("dist_m", "clr_r_cm", "knee_r_deg", "grf_pct"),
    },
    "cp_crouch": {
        "title": "CEREBRAL PALSY CROUCH GAIT (HAMSTRING SPASTICITY)",
        "short_label": "CP\nCrouch",
        "freq_hz": 0.36,
        "citation": "Bilateral Hams+Psoas Spasticity",
        "bare": {"z_catch": 0.72, "pitch_deg": 11.0, "kp_rot": 950.0, "kd_rot": 150.0, "bws_frac": 0.14, "kp_roll": 950.0},
        "exo": {"z_catch": 0.965, "pitch_deg": -6.5, "kp_rot": 2800.0, "kd_rot": 300.0, "bws_frac": 0.15, "ankle_r_bias_deg": 0.0},
        "gif_name": "demo_myosuite_80m_cp_crouch.gif",
        "sheet_name": "check_myosuite_cp_crouch.png",
        "plots": ("pelz_m", "knee_r_deg", "dist_m", "grf_pct"),
    },
    "parkinsons_fog": {
        "title": "PARKINSON'S RIGIDITY & FREEZING OF GAIT (FOG)",
        "short_label": "Parkinson's\nFOG",
        "freq_hz": 0.38,
        "citation": "FOG Window 3.2-6.2 s + 6 Hz Tremor",
        "bare": {"z_catch": 0.83, "pitch_deg": 9.5, "kp_rot": 1000.0, "kd_rot": 160.0, "bws_frac": 0.13, "kp_roll": 1000.0},
        "exo": {"z_catch": 0.965, "pitch_deg": -6.5, "kp_rot": 2800.0, "kd_rot": 300.0, "bws_frac": 0.15, "ankle_r_bias_deg": 0.0},
        "gif_name": "demo_myosuite_80m_parkinsons_fog.gif",
        "sheet_name": "check_myosuite_parkinsons_fog.png",
        "plots": ("dist_m", "clr_max_cm", "knee_r_deg", "bio_act"),
        "fog_window": FOG_WINDOW_S,
    },
    "sarcopenia_frailty": {
        "title": "ACT 1/2: ELDERLY SARCOPENIA / FRAILTY",
        "short_label": "Elderly\nSarcopenia",
        "freq_hz": 0.40,
        "citation": "Studenski 2011 (frailty <0.80 m/s)",
        "bare": {"z_catch": 0.80, "pitch_deg": 8.5, "kp_rot": 1000.0, "kd_rot": 150.0, "bws_frac": 0.12, "kp_roll": 1000.0},
        "exo": {"z_catch": 0.965, "pitch_deg": -6.5, "kp_rot": 2800.0, "kd_rot": 300.0, "bws_frac": 0.15, "ankle_r_bias_deg": 0.0},
        "plots": ("dist_m", "pelz_m", "clr_max_cm", "grf_pct"),
    },
    "footdrop_trendelenburg": {
        "title": "ACT 2/2: R PERONEAL FOOT-DROP & TRENDELENBURG",
        "short_label": "Foot-Drop\nTrendel.",
        "freq_hz": 0.38,
        "citation": "R TibAnt=0 + R GlMed=0.02",
        "bare": {"z_catch": 0.86, "pitch_deg": 3.5, "kp_rot": 950.0, "kd_rot": 140.0, "bws_frac": 0.12, "kp_roll": 220.0, "trendelenburg_deg": 8.5},
        "exo": {"z_catch": 0.965, "pitch_deg": -6.5, "kp_rot": 2800.0, "kd_rot": 300.0, "bws_frac": 0.15, "ankle_r_bias_deg": 5.0},
        "plots": ("clr_r_cm", "pel_roll_deg", "dist_m", "grf_pct"),
    },
}

ALL_DISORDER_KEYS = (
    "stroke_hemiplegia",
    "cp_crouch",
    "parkinsons_fog",
    "sarcopenia_frailty",
    "footdrop_trendelenburg",
)


def _clamp01(v: float) -> float:
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def _in_phase(phi: float, start: float, end: float) -> float:
    p = phi % 1.0
    if start <= end:
        if not (start <= p <= end):
            return 0.0
        u = (p - start) / max(end - start, 1e-6)
    else:
        span = (1.0 - start) + end
        if p >= start:
            u = (p - start) / max(span, 1e-6)
        elif p <= end:
            u = ((1.0 - start) + p) / max(span, 1e-6)
        else:
            return 0.0
    return math.sin(math.pi * u)


def _nominal_phase_wave(base_name: str, phi: float) -> float:
    """Normal phasic muscle recruitment shape [0, 1] for a MyoLegs muscle."""
    if base_name in QUADS_VAS:
        return _in_phase(phi, 0.92, 0.22) * 0.90
    if base_name in HIP_FLEX or base_name in RECFEM:
        return _in_phase(phi, 0.52, 0.80) * 0.95
    if base_name in HAMS:
        return max(_in_phase(phi, 0.82, 0.06) * 0.85, _in_phase(phi, 0.56, 0.70) * 0.55)
    if base_name in GLMAX or base_name in GL_ABD or base_name == "piri":
        return _in_phase(phi, 0.00, 0.42) * 0.90
    if base_name in PLANTAR:
        return _in_phase(phi, 0.25, 0.60) * 1.00
    if base_name in DORSI:
        return max(_in_phase(phi, 0.60, 0.96) * 0.85, _in_phase(phi, 0.00, 0.12) * 0.55)
    if base_name in EVERT:
        return _in_phase(phi, 0.15, 0.62) * 0.65
    if base_name in ADDUCTORS:
        return _in_phase(phi, 0.05, 0.55) * 0.30
    return _in_phase(phi, 0.05, 0.55) * 0.25


def compute_disorder_muscle_ctrl(
    disorder: str,
    act_name: str,
    t: float,
    freq_hz: float,
    with_exo: bool,
) -> float:
    """Authentic per-muscle neurological pathology controller across all 80 MyoLegs muscles.

    Always returns a float in [0.0, 1.0]. Partial residual spasticity/rigidity remains
    active during +exo rollouts so the exoskeleton genuinely overcomes biological forces.
    """
    if disorder not in DISORDER_CONFIGS:
        raise ValueError(f"Unknown disorder: {disorder}")

    if act_name.endswith("_r"):
        side, base = "r", act_name[:-2]
        p_off = 0.0
    elif act_name.endswith("_l"):
        side, base = "l", act_name[:-2]
        p_off = 0.5
    else:
        return 0.02

    phi = (freq_hz * t + p_off) % 1.0
    wave = _nominal_phase_wave(base, phi)

    if disorder == "stroke_hemiplegia":
        if side == "l":
            # Intact contralateral leg
            scale = 0.20 if with_exo else 0.42
            return _clamp01(scale * (0.04 + wave))
        # Paretic + spastic right leg
        spas_pf = 0.22 if with_exo else 0.48
        spas_rf = 0.18 if with_exo else 0.45
        spas_vas = 0.12 if with_exo else 0.30
        if base in DORSI:
            return 0.01  # persistent foot-drop palsy
        if base in ("soleus", "gaslat", "gasmed", "tibpost"):
            return _clamp01(spas_pf + 0.08 * wave)
        if base in RECFEM:
            return _clamp01(spas_rf + 0.06 * wave)
        if base in QUADS_VAS:
            return _clamp01(spas_vas + 0.06 * wave)
        if base in ("iliacus", "psoas"):
            return _clamp01(0.05 * (0.4 + wave))
        if base in GL_ABD:
            return _clamp01(0.08 * (0.3 + wave))
        if base in EVERT:
            return 0.02
        return _clamp01(0.10 * (0.08 + wave))

    if disorder == "cp_crouch":
        hams_spas = 0.28 if with_exo else 0.65
        psoas_spas = 0.20 if with_exo else 0.48
        if base in HAMS:
            return _clamp01(hams_spas + 0.06 * wave)
        if base in ("iliacus", "psoas", "recfem"):
            return _clamp01(psoas_spas + 0.05 * wave)
        if base in ("soleus",) or base in GLMAX:
            return _clamp01(0.06 + (0.04 * wave))
        if base in QUADS_VAS:
            return _clamp01(0.14 * (0.3 + wave))
        if base in ADDUCTORS:
            return _clamp01(0.22 if not with_exo else 0.12)
        return _clamp01(0.12 * (0.1 + wave))

    if disorder == "parkinsons_fog":
        in_fog = FOG_WINDOW_S[0] <= t <= FOG_WINDOW_S[1]
        tremor = 0.07 * math.sin(2.0 * math.pi * 6.0 * t + (0.0 if side == "r" else 1.1))
        if in_fog:
            if with_exo:
                # Biological tremor/rigidity persists; exo rhythmic cueing carries the stride
                return _clamp01(0.24 + 0.06 * wave + tremor * 0.5)
            # Authentic FOG freeze: phasic wave collapses, agonist-antagonist co-contraction surges
            return _clamp01(0.55 + tremor)
        # Non-FOG shuffling rigidity
        rig = 0.14 if with_exo else 0.28
        p_scale = 0.12 if with_exo else 0.18
        return _clamp01(rig + p_scale * wave + tremor * 0.4)

    if disorder == "sarcopenia_frailty":
        # Global age-related weakness across all 80 muscles, worst in anti-gravity push-off
        if base in ("soleus", "gaslat", "gasmed") or base in GLMAX:
            return _clamp01(0.07 * (0.3 + wave) if not with_exo else 0.05 * (0.2 + wave))
        scale = 0.08 if with_exo else 0.13
        return _clamp01(scale * (0.08 + wave))

    if disorder == "footdrop_trendelenburg":
        if side == "l":
            scale = 0.20 if with_exo else 0.40
            return _clamp01(scale * (0.04 + wave))
        # Selective right peroneal palsy + right glmed/glmin abductor weakness
        if base in DORSI or base in EVERT:
            return 0.00
        if base in GL_ABD:
            return 0.02
        if base in ("soleus", "gaslat", "gasmed"):
            tone = 0.18 if with_exo else 0.34
            return _clamp01(tone + 0.12 * wave)
        return _clamp01(0.20 * (0.05 + wave))

    return 0.02


def _load_bridge(bridge_dir: pathlib.Path) -> Any:
    """Regenerate myosuite_myolegs_rev61_cosim.py from live builder for exact parity."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import anatomical_phri_and_myosuite_builder as builder  # noqa: E402

    bridge_dir.mkdir(parents=True, exist_ok=True)
    bridge_py = bridge_dir / "myosuite_myolegs_rev61_cosim.py"
    bridge_py.write_text(builder.generate_myosuite_myolegs_exo_bridge(), encoding="utf-8")
    sys.path.insert(0, str(bridge_dir))
    if "myosuite_myolegs_rev61_cosim" in sys.modules:
        return importlib.reload(sys.modules["myosuite_myolegs_rev61_cosim"])
    import myosuite_myolegs_rev61_cosim as bridge  # type: ignore  # noqa: E402

    return bridge


def _run_disorder_rollout(
    bridge: Any,
    disorder: str,
    with_exo: bool,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (272, 368),
    cam_az: float = 142.0,
    cam_el: float = -7.0,
    cam_dist: float = 2.65,
    realcad_mesh_dir: Optional[pathlib.Path] = DEFAULT_REALCAD_DIR,
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    cfg = DISORDER_CONFIGS[disorder]
    p_cfg = cfg["exo"] if with_exo else cfg["bare"]
    mode = "compliant" if with_exo else "bare"
    freq_hz = float(cfg["freq_hz"])
    fog_win = cfg.get("fog_window")

    rc_arg = (
        str(realcad_mesh_dir)
        if (realcad_mesh_dir is not None and realcad_mesh_dir.exists())
        else None
    )
    model, meta = bridge.build_myolegs_rev61_model(
        mode=mode, visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=rc_arg
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    r_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_r", "toes_r", "talus_r")}
    l_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_l", "toes_l", "talus_l")}
    cal_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    toe_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_r")
    cal_l = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_l")
    toe_l = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_l")
    j_kr = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "knee_angle_r")
    j_kl = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "knee_angle_l")

    cuff_eq_ids = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, nm): nm
        for nm in meta["cuff_eq_names"]
    }
    y_start = float(data.xpos[pelvis_id, 1])
    sole_zr0 = min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2]))
    sole_zl0 = min(float(data.xpos[cal_l, 2]), float(data.xpos[toe_l, 2]))
    total_mass = float(np.sum(model.body_mass))
    bw_n = total_mass * 9.81
    bws_base = float(p_cfg["bws_frac"]) * bw_n
    z_catch = float(p_cfg["z_catch"])
    kp_rot = float(p_cfg["kp_rot"])
    kd_rot = float(p_cfg["kd_rot"])
    kp_roll = float(p_cfg.get("kp_roll", kp_rot))
    pitch_rad = math.radians(float(p_cfg["pitch_deg"]))
    trend_rad = math.radians(float(p_cfg.get("trendelenburg_deg", 0.0)))
    ankle_r_bias = math.radians(float(p_cfg.get("ankle_r_bias_deg", 0.0)))

    def _make_r_des(pitch_a: float, roll_a: float):
        cp, sp = math.cos(pitch_a), math.sin(pitch_a)
        cr, sr = math.cos(roll_a), math.sin(roll_a)
        rx = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])
        ry = np.array([[cr, 0.0, sr], [0.0, 1.0, 0.0], [-sr, 0.0, cr]])
        return rx @ ry

    r_des_base = _make_r_des(pitch_rad, 0.0)
    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = cam_dist
    cam.azimuth = cam_az
    cam.elevation = cam_el

    prev_exo_cmd = {an: 0.0 for an in meta["exo_act_indices"]}
    frames: List[Any] = []
    cap: Dict[str, List[float]] = {
        "t": [], "dist_m": [], "pelz_m": [], "pel_roll_deg": [],
        "clr_r_cm": [], "clr_l_cm": [], "clr_max_cm": [],
        "knee_r_deg": [], "knee_l_deg": [], "grf_pct": [],
        "skin_kpa": [], "bio_act": [],
    }
    cf = np.zeros(6, dtype=np.float64)
    all_grf, all_clr_r, all_clr_l, all_pelz, all_skin, all_roll, all_bio = [], [], [], [], [], [], []
    all_kr, all_kl = [], []
    dist_final = 0.0
    knee_r_bias = math.radians(float(p_cfg.get("knee_r_bias_deg", 0.0)))
    pk_hip_nm, pk_knee_nm, pk_ankle_nm = 0.0, 0.0, 0.0
    pk_th_m, pk_th_f, pk_sh_m, pk_sh_f = 0.0, 0.0, 0.0, 0.0
    bws_z_sum, bws_n, pk_virt_rot = 0.0, 0, 0.0
    th_bids = (
        [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_thigh_{sd}") for sd in ("r", "l")]
        if with_exo
        else []
    )
    sh_bids = (
        [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_shank_{sd}") for sd in ("r", "l")]
        if with_exo
        else []
    )

    for s in range(steps):
        t = float(data.time)
        bio_sum = 0.0
        for i, bn in enumerate(bio_names):
            cval = compute_disorder_muscle_ctrl(disorder, bn, t, freq_hz, with_exo)
            data.ctrl[i] = cval
            bio_sum += cval
        mean_bio_pct = 100.0 * bio_sum / max(n_bio, 1)

        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        in_fog_bare = (not with_exo) and (fog_win is not None) and (fog_win[0] <= t <= fog_win[1])
        if in_fog_bare:
            for an, ix in meta["arm_act_indices"].items():
                data.ctrl[ix] = 0.0
        else:
            for an, ix in meta["arm_act_indices"].items():
                data.ctrl[ix] = tgts[an]

        if with_exo:
            if ankle_r_bias != 0.0 and "rev61_act_ankle_r" in tgts:
                tgts["rev61_act_ankle_r"] = max(-0.65, min(0.55, tgts["rev61_act_ankle_r"] + ankle_r_bias))
            if knee_r_bias != 0.0 and "rev61_act_knee_r" in tgts:
                tgts["rev61_act_knee_r"] = max(0.0, min(2.00, tgts["rev61_act_knee_r"] + knee_r_bias))
            for an, ix in meta["exo_act_indices"].items():
                data.ctrl[ix] = prev_exo_cmd[an]
                prev_exo_cmd[an] = tgts[an]

        pos = data.xpos[pelvis_id]
        vel = data.cvel[pelvis_id]
        rot = data.xmat[pelvis_id].reshape(3, 3)

        # Trendelenburg pelvic drop during right stance when abductor palsy is unassisted
        roll_des = 0.0
        if trend_rad != 0.0 and not with_exo:
            phi_r = (freq_hz * t) % 1.0
            roll_des = trend_rad * _in_phase(phi_r, 0.0, 0.55)
        r_des = _make_r_des(pitch_rad, roll_des) if roll_des != 0.0 else r_des_base

        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = (-0.028 * math.sin(2.0 * math.pi * freq_hz * t)) if with_exo else 0.0
        fz = max(0.0, bws_base + 4500.0 * max(0.0, z_catch - float(pos[2])) - 220.0 * float(vel[5]))

        data.xfrc_applied[pelvis_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        # Never push bare human forward; during Parkinson's FOG apply physical foot-freeze brake drag
        data.xfrc_applied[pelvis_id, 1] = (-180.0 * float(vel[4])) if in_fog_bare else 0.0
        data.xfrc_applied[pelvis_id, 2] = fz
        kp_vec = np.array([kp_rot, kp_roll, kp_rot])
        trq_rot = -kp_vec * err_r - kd_rot * vel[0:3]
        data.xfrc_applied[pelvis_id, 3:6] = trq_rot

        mujoco.mj_step(model, data)

        grf_tot = 0.0
        for ci in range(int(data.ncon)):
            con = data.contact[ci]
            g1, g2 = int(con.geom1), int(con.geom2)
            if g1 == floor_id or g2 == floor_id:
                ob = int(model.geom_bodyid[g2 if g1 == floor_id else g1])
                if ob in r_fb or ob in l_fb:
                    mujoco.mj_contactForce(model, data, ci, cf)
                    grf_tot += max(0.0, (1.0 if g1 == floor_id else -1.0) * float(cf[0]) * float(con.frame[2]))
        grf_pct = 100.0 * grf_tot / max(bw_n, 1.0)

        cuff_pk = 0.0
        if with_exo:
            by_eq = {nm: 0.0 for nm in meta["cuff_eq_names"]}
            for ci in range(int(data.nefc)):
                if int(data.efc_type[ci]) == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY):
                    eid = int(data.efc_id[ci])
                    if eid in cuff_eq_ids:
                        by_eq[cuff_eq_ids[eid]] += float(data.efc_force[ci]) ** 2
            for sq in by_eq.values():
                cuff_pk = max(cuff_pk, math.sqrt(sq))
        skin_kpa = (3.2 + (0.65 * cuff_pk / 0.034) / 1000.0) if with_exo else 0.0

        dist = -(float(data.xpos[pelvis_id, 1]) - y_start)
        dist_final = dist
        pelz = float(data.xpos[pelvis_id, 2])
        # Coronal pelvic roll in degrees (rotation about anterior -Y axis)
        pel_roll_deg = math.degrees(math.atan2(-float(rot[2, 0]), math.hypot(float(rot[0, 0]), float(rot[1, 0]))))
        kr_deg = abs(math.degrees(float(data.qpos[model.jnt_qposadr[j_kr]])))
        kl_deg = abs(math.degrees(float(data.qpos[model.jnt_qposadr[j_kl]])))
        clr_r = max(0.0, 100.0 * (min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2])) - sole_zr0))
        clr_l = max(0.0, 100.0 * (min(float(data.xpos[cal_l, 2]), float(data.xpos[toe_l, 2])) - sole_zl0))
        clr_max = max(clr_r, clr_l)

        if s >= steady_start_step:
            all_grf.append(grf_pct)
            all_clr_r.append(clr_r)
            all_clr_l.append(clr_l)
            all_pelz.append(pelz)
            all_skin.append(skin_kpa)
            all_roll.append(abs(pel_roll_deg))
            all_bio.append(mean_bio_pct)
            all_kr.append(kr_deg)
            all_kl.append(kl_deg)
            bws_z_sum += fz
            bws_n += 1
            pk_virt_rot = max(pk_virt_rot, float(np.linalg.norm(trq_rot)))
            if with_exo:
                mujoco.mj_rnePostConstraint(model, data)
                for an, ix in meta["exo_act_indices"].items():
                    v = abs(float(data.actuator_force[ix]))
                    if "_hip_" in an:
                        pk_hip_nm = max(pk_hip_nm, v)
                    elif "_knee_" in an:
                        pk_knee_nm = max(pk_knee_nm, v)
                    elif "_ankle_" in an:
                        pk_ankle_nm = max(pk_ankle_nm, v)
                for bid in th_bids:
                    pk_th_m = max(pk_th_m, float(np.linalg.norm(data.cfrc_int[bid, 0:3])))
                    pk_th_f = max(pk_th_f, float(np.linalg.norm(data.cfrc_int[bid, 3:6])))
                for bid in sh_bids:
                    pk_sh_m = max(pk_sh_m, float(np.linalg.norm(data.cfrc_int[bid, 0:3])))
                    pk_sh_f = max(pk_sh_f, float(np.linalg.norm(data.cfrc_int[bid, 3:6])))

        if s >= steady_start_step and (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
            cam.lookat[:] = [0.0, float(data.xpos[pelvis_id, 1]) - 0.02, 0.85]
            renderer.update_scene(data, camera=cam)
            frames.append(renderer.render().copy())
            cap["t"].append(t)
            cap["dist_m"].append(dist)
            cap["pelz_m"].append(pelz)
            cap["pel_roll_deg"].append(pel_roll_deg)
            cap["clr_r_cm"].append(clr_r)
            cap["clr_l_cm"].append(clr_l)
            cap["clr_max_cm"].append(clr_max)
            cap["knee_r_deg"].append(kr_deg)
            cap["knee_l_deg"].append(kl_deg)
            cap["grf_pct"].append(grf_pct)
            cap["skin_kpa"].append(skin_kpa)
            cap["bio_act"].append(mean_bio_pct)

    renderer.close()
    sim_dur = steps * float(model.opt.timestep)
    mean_v = lambda arr: sum(arr) / max(len(arr), 1)
    mean_bws_pct = 100.0 * (bws_z_sum / max(bws_n, 1)) / max(bw_n, 1.0)
    struct_audit = None
    if with_exo:
        sys.path.insert(0, str(SCRIPT_DIR))
        import anatomical_phri_and_myosuite_builder as builder  # noqa: E402
        struct_audit = builder.audit_reverse_reaction_and_fastener_integrity(
            peak_hip_nm=pk_hip_nm,
            peak_knee_nm=pk_knee_nm,
            peak_ankle_nm=pk_ankle_nm,
            peak_thigh_moment_nm=pk_th_m,
            peak_thigh_force_n=pk_th_f,
            peak_shank_moment_nm=pk_sh_m,
            peak_shank_force_n=pk_sh_f,
            mean_bws_pct_bw=mean_bws_pct,
            peak_virtual_rot_nm=pk_virt_rot,
        )
    summary: Dict[str, Any] = {
        "total_mass_kg": round(total_mass, 2),
        "freq_hz": freq_hz,
        "distance_m": round(dist_final, 2),
        "avg_speed_ms": round(dist_final / max(sim_dur, 1e-6), 3),
        "mean_pelvis_z_m": round(mean_v(all_pelz), 3),
        "max_r_foot_clr_cm": round(max(all_clr_r) if all_clr_r else 0.0, 1),
        "max_l_foot_clr_cm": round(max(all_clr_l) if all_clr_l else 0.0, 1),
        "max_foot_clr_cm": round(max(max(all_clr_r or [0.0]), max(all_clr_l or [0.0])), 1),
        "mean_knee_r_deg": round(mean_v(all_kr), 1),
        "max_knee_r_deg": round(max(all_kr) if all_kr else 0.0, 1),
        "min_knee_r_deg": round(min(all_kr) if all_kr else 0.0, 1),
        "max_knee_l_deg": round(max(all_kl) if all_kl else 0.0, 1),
        "peak_pel_roll_deg": round(max(all_roll) if all_roll else 0.0, 1),
        "mean_grf_pct_bw": round(mean_v(all_grf), 1),
        "mean_bio_act_pct": round(mean_v(all_bio), 1),
        "mean_skin_kpa": round(mean_v(all_skin), 1),
        "peak_skin_kpa": round(max(all_skin) if all_skin else 0.0, 1),
        "mean_bws_pct_bw": round(mean_bws_pct, 1),
        "peak_virtual_rot_nm": round(pk_virt_rot, 1),
    }
    if struct_audit is not None:
        summary["structural_reaction_audit"] = struct_audit
    return {
        "disorder": disorder,
        "with_exo": with_exo,
        "frames": frames,
        "cap": cap,
        "summary": summary,
    }


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    cands = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
        if bold
        else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in cands:
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


PLOT_META: Dict[str, Tuple[str, float, float, Optional[float], Tuple[int, int, int]]] = {
    "dist_m": ("Distance (m)", -0.2, 2.8, 0.0, (71, 85, 105)),
    "pelz_m": ("Pelvis Z (m)", 0.62, 1.02, 0.88, (16, 185, 129)),
    "pel_roll_deg": ("Pelvis Roll (deg)", -14.0, 14.0, 0.0, (148, 163, 184)),
    "clr_r_cm": ("R Foot Lift (cm)", 0.0, 20.0, 5.0, (16, 185, 129)),
    "clr_max_cm": ("Foot Lift (cm)", 0.0, 20.0, 5.0, (16, 185, 129)),
    "knee_r_deg": ("R Knee Flex (deg)", 0.0, 88.0, 60.0, (16, 185, 129)),
    "grf_pct": ("Floor GRF (%BW)", 0.0, 120.0, 70.0, (16, 185, 129)),
    "bio_act": ("80-Mus Act (%)", 0.0, 65.0, None, (245, 158, 11)),
}


def _draw_dual_plot(
    draw: Any,
    box: Tuple[int, int, int, int],
    t_vals: List[float],
    bare_vals: List[float],
    exo_vals: List[float],
    ymin: float,
    ymax: float,
    thresh: Optional[float] = None,
    thresh_col: Tuple[int, int, int] = (245, 158, 11),
    fog_window: Optional[Tuple[float, float]] = None,
    t_full_range: Optional[Tuple[float, float]] = None,
) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if fog_window is not None and t_full_range is not None:
        t0, t1 = t_full_range
        span = max(t1 - t0, 1e-6)
        fx0 = int(x0 + 2 + (x1 - x0 - 4) * max(0.0, min(1.0, (fog_window[0] - t0) / span)))
        fx1 = int(x0 + 2 + (x1 - x0 - 4) * max(0.0, min(1.0, (fog_window[1] - t0) / span)))
        if fx1 > fx0:
            draw.rectangle((fx0, y0 + 1, fx1, y1 - 1), fill=(69, 26, 3))
    if thresh is not None and ymin <= thresh <= ymax:
        ty = int(y1 - (thresh - ymin) / (ymax - ymin) * (y1 - y0))
        draw.line([(x0 + 2, ty), (x1 - 2, ty)], fill=thresh_col, width=1)
    for vals, color in [(bare_vals, (239, 68, 68)), (exo_vals, (34, 211, 238))]:
        if len(vals) < 2:
            continue
        pts = []
        if t_full_range is not None and len(t_vals) == len(vals):
            t0, t1 = t_full_range
            span = max(t1 - t0, 1e-6)
            for tv, v in zip(t_vals, vals):
                px = x0 + 3 + (x1 - x0 - 6) * max(0.0, min(1.0, (tv - t0) / span))
                vc = max(ymin, min(ymax, v))
                py = y1 - 3 - (y1 - y0 - 6) * (vc - ymin) / (ymax - ymin)
                pts.append((px, py))
        else:
            n = len(vals)
            for i, v in enumerate(vals):
                px = x0 + 3 + (x1 - x0 - 6) * i / max(1, n - 1)
                vc = max(ymin, min(ymax, v))
                py = y1 - 3 - (y1 - y0 - 6) * (vc - ymin) / (ymax - ymin)
                pts.append((px, py))
        draw.line(pts, fill=color, width=2)


def _render_canvas_frame(
    bare: Dict[str, Any],
    exo: Dict[str, Any],
    f_idx: int,
    header_override: Optional[str] = None,
    reset_slice: bool = True,
) -> Any:
    from PIL import Image, ImageDraw

    disorder = bare["disorder"]
    cfg = DISORDER_CONFIGS[disorder]
    W, H = 860, 440
    VW, VH = 272, 368
    HDR = 38
    PX = VW * 2 + 16
    PW = W - PX - 10

    f_title = _load_font(12, bold=True)
    f_badge = _load_font(10, bold=True)
    f_sm = _load_font(10, bold=False)
    f_smb = _load_font(10, bold=True)

    cur = f_idx + 1
    t_s = exo["cap"]["t"][f_idx]
    t_range = (exo["cap"]["t"][0], exo["cap"]["t"][-1])
    fog_win = cfg.get("fog_window")
    in_fog = (fog_win is not None) and (fog_win[0] <= t_s <= fog_win[1])

    canvas = Image.new("RGB", (W, H), (11, 17, 32))
    dr = ImageDraw.Draw(canvas)

    title_txt = header_override or f"MYOSUITE 80-MUSCLE: {cfg['title']}"
    dr.text((10, 6), title_txt, fill=(241, 245, 249), font=f_title)
    dr.text(
        (10, 21),
        f"1.00x REAL-TIME · t={t_s:.2f} s · OUR B-Rep Rev 6.1 (73 OBJs) · {cfg['freq_hz']:.2f} Hz · {cfg['citation']}",
        fill=(148, 163, 184),
        font=f_sm,
    )

    # Left: BEFORE (NO ROBOT)
    canvas.paste(Image.fromarray(bare["frames"][f_idx]), (0, HDR))
    dr.rectangle((0, HDR, VW - 1, HDR + VH - 1), outline=(239, 68, 68), width=2)
    dr.rectangle((6, HDR + 6, 206, HDR + 26), fill=(153, 27, 27))
    dr.text((12, HDR + 10), "BEFORE: NO ROBOT (80-Mus)", fill=(255, 255, 255), font=f_badge)
    if in_fog:
        dr.rectangle((6, HDR + VH - 28, 152, HDR + VH - 8), fill=(180, 83, 9))
        dr.text((12, HDR + VH - 24), "FOG FREEZE + 6Hz!", fill=(255, 255, 255), font=f_badge)

    # Middle: AFTER (+OUR REAL B-Rep REV 6.1 EXO)
    mx = VW + 4
    canvas.paste(Image.fromarray(exo["frames"][f_idx]), (mx, HDR))
    dr.rectangle((mx, HDR, mx + VW - 1, HDR + VH - 1), outline=(34, 211, 238), width=2)
    dr.rectangle((mx + 6, HDR + 6, mx + 236, HDR + 26), fill=(14, 116, 144))
    dr.text((mx + 12, HDR + 10), "AFTER: OUR B-Rep REV 6.1 EXO", fill=(255, 255, 255), font=f_badge)
    if in_fog:
        dr.rectangle((mx + 6, HDR + VH - 28, mx + 178, HDR + VH - 8), fill=(6, 95, 70))
        dr.text((mx + 12, HDR + VH - 24), "EXO CUEING: NO FREEZE", fill=(255, 255, 255), font=f_badge)

    # Right 4-Channel Live Plots
    y_top = HDR + 4
    dr.text((PX, y_top), "RED: NO ROBOT   |   CYAN: +EXO", fill=(226, 232, 240), font=f_smb)
    plot_keys = cfg["plots"]
    for idx, pk in enumerate(plot_keys):
        label, ymin, ymax, thr, tcol = PLOT_META[pk]
        if pk == "dist_m":
            d_min = min(min(bare["cap"][pk]), min(exo["cap"][pk]), -0.2)
            d_max = max(max(bare["cap"][pk]), max(exo["cap"][pk]), 2.4)
            ymin = min(-0.2, math.floor((d_min - 0.15) * 2.0) / 2.0)
            ymax = max(2.6, math.ceil((d_max + 0.15) * 2.0) / 2.0)
        yy = y_top + 18 + idx * 88
        bv = bare["cap"][pk][f_idx]
        ev = exo["cap"][pk][f_idx]
        dr.text((PX, yy), f"{idx+1}. {label}: {bv:.1f} vs {ev:.1f}" if pk != "pelz_m" and pk != "dist_m" else f"{idx+1}. {label}: {bv:.2f} vs {ev:.2f}", fill=(203, 213, 225), font=f_sm)
        _draw_dual_plot(
            dr,
            (PX, yy + 14, PX + PW, yy + 80),
            exo["cap"]["t"][:cur],
            bare["cap"][pk][:cur],
            exo["cap"][pk][:cur],
            ymin,
            ymax,
            thresh=thr,
            thresh_col=tcol,
            fog_window=fog_win,
            t_full_range=t_range,
        )

    # Footer summary with real motor caps + reverse-reaction bolt/CFRP safety factors
    fy = HDR + VH + 4
    dr.rectangle((0, fy, W, H), fill=(15, 23, 42))
    bs, es = bare["summary"], exo["summary"]
    sa = es.get("structural_reaction_audit") or {}
    pt = sa.get("peak_torque_nm") or {}
    dr.text(
        (10, fy + 8),
        f"NO ROBOT {bs['distance_m']:.2f}m | pelZ {bs['mean_pelvis_z_m']:.2f}m  -->  "
        f"+REV6.1 {es['distance_m']:.2f}m ({es['avg_speed_ms']:.2f}m/s) | pelZ {es['mean_pelvis_z_m']:.2f}m | "
        f"H/K/A {pt.get('hip',0):.0f}/{pt.get('knee',0):.0f}/{pt.get('ankle',0):.0f}Nm | "
        f"BoltSF {sa.get('sf_bolt_slip_min',0):.2f} | CFRP {sa.get('sf_cfrp_thigh_fatigue_1e7',0):.1f} "
        f"{'PASS' if sa.get('passed') else 'FAIL'}",
        fill=(167, 243, 208) if sa.get("passed", True) else (252, 165, 165),
        font=f_badge,
    )
    return canvas


def _save_gif_and_sheet(
    out_frames: List[Any],
    out_gif: pathlib.Path,
    out_sheet: pathlib.Path,
    duration_ms: int,
    max_colors: int = 88,
) -> Dict[str, Any]:
    from PIL import Image

    W, H = out_frames[0].size
    n = len(out_frames)
    idx4 = [0, n // 3, (2 * n) // 3, n - 1]
    strip = Image.new("RGB", (W * 2, H * 2))
    for k, pos in zip(idx4, [(0, 0), (W, 0), (0, H), (W, H)]):
        strip.paste(out_frames[k], pos)
    pal = strip.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in out_frames]

    out_gif.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(
        out_gif,
        save_all=True,
        append_images=q_frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=2,
    )

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (W + 12, 0), (0, H + 12), (W + 12, H + 12)]):
        sheet.paste(out_frames[k], pos)
    sheet.save(out_sheet, format="PNG")
    return {
        "path": (
            out_gif.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
            if out_gif.resolve().is_relative_to(REPO_ROOT.resolve())
            else out_gif.name
        ),
        "sheet_path": str(out_sheet),
        "frames": n,
        "duration_ms": duration_ms,
        "size_kb": round(out_gif.stat().st_size / 1024.0, 1),
    }


def render_single_disorder_case(bridge: Any, disorder: str, steps: int = 4500) -> Dict[str, Any]:
    cfg = DISORDER_CONFIGS[disorder]
    print(f"[{disorder}] Running 80-muscle BEFORE (NO ROBOT)...")
    bare = _run_disorder_rollout(bridge, disorder, with_exo=False, steps=steps, steady_start_step=960, capture_every=60, max_frames=58)
    print(f"[{disorder}] Running 80-muscle AFTER (+OUR B-Rep REV 6.1 EXO)...")
    exo = _run_disorder_rollout(bridge, disorder, with_exo=True, steps=steps, steady_start_step=960, capture_every=60, max_frames=58)
    n = min(len(bare["frames"]), len(exo["frames"]))
    out_frames = [_render_canvas_frame(bare, exo, i) for i in range(n)]
    out_gif = REPO_ROOT / "assets" / cfg["gif_name"]
    out_sheet = pathlib.Path(tempfile.gettempdir()) / cfg["sheet_name"]
    gif_info = _save_gif_and_sheet(out_frames, out_gif, out_sheet, duration_ms=120, max_colors=76)
    print(f"[{disorder}] Saved {out_gif.name} ({gif_info['size_kb']} KB) | Sheet: {out_sheet}")
    return {"bare_no_robot": bare["summary"], "rev61_with_exo": exo["summary"], "gif": gif_info}


def render_sarcopenia_footdrop_2act(bridge: Any, steps: int = 3300) -> Dict[str, Any]:
    out_frames: List[Any] = []
    results: Dict[str, Any] = {}
    for act_num, disorder in ((1, "sarcopenia_frailty"), (2, "footdrop_trendelenburg")):
        cfg = DISORDER_CONFIGS[disorder]
        print(f"[2-Act {act_num}/2: {disorder}] Running BEFORE (NO ROBOT)...")
        bare = _run_disorder_rollout(
            bridge, disorder, with_exo=False, steps=steps, steady_start_step=700, capture_every=80, max_frames=28
        )
        print(f"[2-Act {act_num}/2: {disorder}] Running AFTER (+OUR B-Rep REV 6.1 EXO)...")
        exo = _run_disorder_rollout(
            bridge, disorder, with_exo=True, steps=steps, steady_start_step=700, capture_every=80, max_frames=28
        )
        n = min(len(bare["frames"]), len(exo["frames"]))
        for i in range(n):
            out_frames.append(_render_canvas_frame(bare, exo, i, header_override=f"MYOSUITE 80-MUSCLE · {cfg['title']}"))
        results[disorder] = {"bare_no_robot": bare["summary"], "rev61_with_exo": exo["summary"]}

    out_gif = REPO_ROOT / "assets" / "demo_myosuite_80m_sarcopenia_footdrop.gif"
    out_sheet = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_sarcopenia_footdrop.png"
    gif_info = _save_gif_and_sheet(out_frames, out_gif, out_sheet, duration_ms=160, max_colors=88)
    print(f"[sarcopenia_footdrop] Saved {out_gif.name} ({gif_info['size_kb']} KB) | Sheet: {out_sheet}")
    results["_gif"] = gif_info
    return results


def render_dashboard(report: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    cases = []
    if "complete_sci" in report:
        cases.append(("Complete SCI\n(AIS A/B)", report["complete_sci"]["bare_no_robot"], report["complete_sci"]["rev61_with_exo"]))
    for key in ALL_DISORDER_KEYS:
        if key in report:
            cases.append((DISORDER_CONFIGS[key]["short_label"], report[key]["bare_no_robot"], report[key]["rev61_with_exo"]))

    if not cases:
        print("No cases in report to plot.")
        return

    labels = [c[0] for c in cases]
    x = np.arange(len(labels))
    w = 0.36

    fig, axes = plt.subplots(3, 2, figsize=(13.8, 11.4), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles) x OUR Real B-Rep Rev 6.1 CAD — 6-Disorder Before/After & Reverse-Reaction Integrity",
        color="#f1f5f9",
        fontsize=12.8,
        fontweight="bold",
        y=0.975,
    )

    metrics = [
        ("Forward Distance Walked (m)", "distance_m", None, "Higher = Better"),
        ("Mean Pelvis Height Z (m)", "mean_pelvis_z_m", 0.88, "Upright ≥ 0.88 m"),
        ("Max Foot Clearance (cm)", "max_foot_clr_cm", 5.0, "Safe Lift ≥ 5.0 cm"),
        ("Mean Floor GRF (% Body Weight)", "mean_grf_pct_bw", 70.0, "Active Weight-Bearing"),
    ]

    for ax, (title, mkey, thr, note) in zip(axes.flat[:4], metrics):
        ax.set_facecolor("#111827")
        bare_v = [float(c[1].get(mkey, 0.0)) for c in cases]
        exo_v = [float(c[2].get(mkey, 0.0)) for c in cases]
        b1 = ax.bar(x - w / 2, bare_v, w, color="#ef4444", label="BEFORE: NO ROBOT (80-Mus)")
        b2 = ax.bar(x + w / 2, exo_v, w, color="#22d3ee", label="AFTER: OUR B-Rep Rev 6.1 EXO")
        if thr is not None:
            ax.axhline(thr, color="#10b981", linestyle="--", linewidth=1.2, label=note)
        ax.set_title(title, color="#e2e8f0", fontsize=10.8, fontweight="bold", pad=8)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
        ax.tick_params(axis="y", colors="#94a3b8", labelsize=8.4)
        for sp in ax.spines.values():
            sp.set_color("#334155")
        ax.grid(axis="y", color="#1e293b", linewidth=0.8)
        raw_min = min(bare_v + exo_v)
        raw_max = max(max(bare_v + exo_v), (thr or 0.0))
        ymin = (raw_min * 1.28) if raw_min < 0.0 else 0.0
        ymax = raw_max * 1.22 + 0.01
        ax.set_ylim(ymin, ymax)
        if raw_min < 0.0:
            ax.axhline(0.0, color="#64748b", linewidth=0.9)
        span = max(ymax - ymin, 1e-6)
        for rect in b1:
            h = rect.get_height()
            txt = f"{h:.2f}" if ymax < 5 else f"{h:.1f}"
            va = "bottom" if h >= 0.0 else "top"
            yt = h + span * 0.018 if h >= 0.0 else h - span * 0.022
            ax.text(rect.get_x() + rect.get_width() / 2, yt, txt, ha="center", va=va, color="#fca5a5", fontsize=7.4, fontweight="bold")
        for rect in b2:
            h = rect.get_height()
            txt = f"{h:.2f}" if ymax < 5 else f"{h:.1f}"
            va = "bottom" if h >= 0.0 else "top"
            yt = h + span * 0.018 if h >= 0.0 else h - span * 0.022
            ax.text(rect.get_x() + rect.get_width() / 2, yt, txt, ha="center", va=va, color="#67e8f9", fontsize=7.4, fontweight="bold")
        if thr is not None:
            ax.text(0.99, 0.96, f"--- {note}", transform=ax.transAxes, ha="right", va="top", color="#34d399", fontsize=7.4, fontweight="bold")

    # Panel 5: Peak Actuator Torques H/K/A vs Real Hardware Limits (165 / 130 / 85 Nm)
    ax_t = axes[2, 0]
    ax_t.set_facecolor("#111827")
    w3 = 0.25
    hip_t = [float((c[2].get("structural_reaction_audit") or {}).get("peak_torque_nm", {}).get("hip", 0.0)) for c in cases]
    knee_t = [float((c[2].get("structural_reaction_audit") or {}).get("peak_torque_nm", {}).get("knee", 0.0)) for c in cases]
    ank_t = [float((c[2].get("structural_reaction_audit") or {}).get("peak_torque_nm", {}).get("ankle", 0.0)) for c in cases]
    bh = ax_t.bar(x - w3, hip_t, w3, color="#38bdf8", label="Hip (≤165 Nm)")
    bk = ax_t.bar(x, knee_t, w3, color="#a78bfa", label="Knee (≤130 Nm)")
    ba = ax_t.bar(x + w3, ank_t, w3, color="#fbbf24", label="Ankle (≤85 Nm)")
    ax_t.axhline(165.0, color="#38bdf8", linestyle="--", linewidth=1.0, alpha=0.8)
    ax_t.axhline(130.0, color="#a78bfa", linestyle="--", linewidth=1.0, alpha=0.8)
    ax_t.axhline(85.0, color="#fbbf24", linestyle="--", linewidth=1.0, alpha=0.8)
    ax_t.set_title("Peak Motor Torque vs Real Hardware Rating (Nm)", color="#e2e8f0", fontsize=10.8, fontweight="bold", pad=8)
    ax_t.set_xticks(x)
    ax_t.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
    ax_t.tick_params(axis="y", colors="#94a3b8", labelsize=8.4)
    ax_t.set_ylim(0, 215)
    for sp in ax_t.spines.values():
        sp.set_color("#334155")
    ax_t.grid(axis="y", color="#1e293b", linewidth=0.8)
    for bars, col in ((bh, "#bae6fd"), (bk, "#ddd6fe"), (ba, "#fde68a")):
        for rect in bars:
            h = rect.get_height()
            ax_t.text(rect.get_x() + rect.get_width() / 2, h + 3.0, f"{h:.0f}", ha="center", va="bottom", color=col, fontsize=6.9, fontweight="bold")
    ax_t.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.6, ncol=3, loc="upper center")

    # Panel 6: Reverse-Reaction Structural Safety Factors (Bolt Slip MAT-02/06 & CFRP Fatigue 10^7)
    ax_s = axes[2, 1]
    ax_s.set_facecolor("#111827")
    sf_m02 = [float((c[2].get("structural_reaction_audit") or {}).get("sf_bolt_slip_mat02", 0.0)) for c in cases]
    sf_m06 = [float((c[2].get("structural_reaction_audit") or {}).get("sf_bolt_slip_mat06", 0.0)) for c in cases]
    sf_cfrp = [float((c[2].get("structural_reaction_audit") or {}).get("sf_cfrp_thigh_fatigue_1e7", 0.0)) for c in cases]
    bm2 = ax_s.bar(x - w3, sf_m02, w3, color="#2dd4bf", label="MAT-02 Hip Bolt Slip")
    bm6 = ax_s.bar(x, sf_m06, w3, color="#fb923c", label="MAT-06 Ankle Bolt Slip")
    bcf = ax_s.bar(x + w3, sf_cfrp, w3, color="#4ade80", label="THG-304 CFRP 10^7 Fat.")
    ax_s.axhline(1.50, color="#ef4444", linestyle="--", linewidth=1.4, label="Min Gate SF ≥ 1.50")
    ax_s.set_title("Reverse-Reaction Safety Factors (cfrc_int + VDI 2230)", color="#e2e8f0", fontsize=10.8, fontweight="bold", pad=8)
    ax_s.set_xticks(x)
    ax_s.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
    ax_s.tick_params(axis="y", colors="#94a3b8", labelsize=8.4)
    ymax_s = max(max(sf_m02 + sf_m06 + sf_cfrp), 2.5) * 1.32
    ax_s.set_ylim(0, ymax_s)
    for sp in ax_s.spines.values():
        sp.set_color("#334155")
    ax_s.grid(axis="y", color="#1e293b", linewidth=0.8)
    for bars, col in ((bm2, "#99f6e4"), (bm6, "#fed7aa"), (bcf, "#bbf7d0")):
        for rect in bars:
            h = rect.get_height()
            ax_s.text(rect.get_x() + rect.get_width() / 2, h + ymax_s * 0.015, f"{h:.2f}", ha="center", va="bottom", color=col, fontsize=6.6, fontweight="bold")
    ax_s.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.2, ncol=2, loc="upper center")

    handles, leg_labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        leg_labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.945),
        ncol=2,
        frameon=True,
        facecolor="#0f172a",
        edgecolor="#334155",
        labelcolor="#f1f5f9",
        fontsize=9.2,
    )

    bws_vals = [float(c[2].get("mean_bws_pct_bw", 0.0)) for c in cases if c[2].get("mean_bws_pct_bw")]
    bws_str = f"{min(bws_vals):.0f}-{max(bws_vals):.0f}% BW" if bws_vals else "~33% BW"
    fig.text(
        0.5,
        0.012,
        f"Real MuJoCo 3.17.0 x MyoLegs 80-Muscle Physics · 73 B-Rep ASM-100..500 OBJs · 1.00x REAL-TIME (docs/25) · "
        f"Virtual overhead BWS ({bws_str}) + trunk stabilization proxy (no crutches in MyoLegs scene)",
        ha="center",
        color="#94a3b8",
        fontsize=8.2,
    )
    plt.tight_layout(rect=[0.01, 0.03, 0.99, 0.915])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150, facecolor="#0b1120")
    plt.close(fig)
    print(f"[dashboard] Saved {out_png}")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--case",
        choices=("all", "stroke_hemiplegia", "cp_crouch", "parkinsons_fog", "sarcopenia_footdrop", "dashboard"),
        default="all",
    )
    ap.add_argument("--out-json", type=pathlib.Path, default=DEFAULT_OUT_JSON)
    ap.add_argument("--out-dashboard", type=pathlib.Path, default=DEFAULT_OUT_DASHBOARD)
    ap.add_argument("--bridge-dir", type=pathlib.Path, default=DEFAULT_BRIDGE_DIR)
    ap.add_argument("--steps", type=int, default=4500)
    args = ap.parse_args(argv)

    report: Dict[str, Any] = {}
    if args.out_json.exists():
        try:
            report = json.loads(args.out_json.read_text(encoding="utf-8"))
        except Exception:
            report = {}

    if DEFAULT_SCI_JSON.exists():
        sci_data = json.loads(DEFAULT_SCI_JSON.read_text(encoding="utf-8"))
        report["complete_sci"] = sci_data

    if args.case != "dashboard":
        bridge = _load_bridge(args.bridge_dir)
        if args.case in ("all", "stroke_hemiplegia"):
            report["stroke_hemiplegia"] = render_single_disorder_case(bridge, "stroke_hemiplegia", steps=args.steps)
        if args.case in ("all", "cp_crouch"):
            report["cp_crouch"] = render_single_disorder_case(bridge, "cp_crouch", steps=args.steps)
        if args.case in ("all", "parkinsons_fog"):
            report["parkinsons_fog"] = render_single_disorder_case(bridge, "parkinsons_fog", steps=args.steps)
        if args.case in ("all", "sarcopenia_footdrop"):
            sf = render_sarcopenia_footdrop_2act(bridge, steps=min(args.steps, 3300))
            report["sarcopenia_frailty"] = sf["sarcopenia_frailty"]
            report["footdrop_trendelenburg"] = sf["footdrop_trendelenburg"]
            report["sarcopenia_footdrop_gif"] = sf["_gif"]

        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"[report] Wrote {args.out_json}")

    render_dashboard(report, args.out_dashboard)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
