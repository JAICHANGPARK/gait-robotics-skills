#!/usr/bin/env python3
"""Hospital Rehab Assist 80-Muscle MyoSuite/MyoLegs x OUR Real B-Rep Rev 6.1 CAD Suite.

BRAND-NEW standalone script — leaves all existing GIFs and scripts 100% untouched.
Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib
are imported lazily inside functions).

Run with MyoSuite venv:
  ~/.venvs/myosuite/bin/python skills/gait-robot-interactive-simulator/scripts/render_myosuite_hospital_rehab_assist.py --case all

Explicitly visualizes and quantifies REAL hospital rehab support tiers:
  1. Overhead Ceiling BWS Gantry & Harness (PEL-126 D-rings, dual yellow straps)
  2. Rear Physical Therapist holding PEL-125 orange backpack handles
  3. Side Physical Therapist guarding paretic side + EXO-HMI-701B BLE 6.0 remote
  4. Bilateral Forearm Crutches (CrutchUI-2L) alternating with gait phase

Outputs (all NEW files, 1.00x REAL-TIME, real 165/130/85 Nm motor caps):
  - assets/demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif
  - assets/demo_myosuite_80m_rehab_side_pt_stroke.gif
  - assets/demo_myosuite_80m_rehab_3tier_progression.gif
  - assets/myosuite_80m_hospital_rehab_assist_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_hospital_rehab_assist_report.json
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
DEFAULT_BRIDGE_DIR = pathlib.Path(tempfile.gettempdir()) / "myosuite_rev61_bridge"
DEFAULT_OUT_JSON = (
    REPO_ROOT
    / "samples"
    / "exo-12dof-sci-rehab"
    / "sim"
    / "myosuite_80m_hospital_rehab_assist_report.json"
)
DEFAULT_OUT_DASHBOARD = (
    REPO_ROOT / "assets" / "myosuite_80m_hospital_rehab_assist_dashboard.png"
)

SUPPORT_MODES: Dict[str, Dict[str, Any]] = {
    "overhead_bws_rear_pt": {
        "label": "BWS PEL-126 + REAR PT (PEL-125)",
        "short_label": "Complete SCI\nBWS + Rear PT",
        "disorder": "complete_sci",
        "freq_hz": 0.34,
        "bws_base_frac": 0.15,
        "rear_pt": True,
        "side_pt": False,
        "crutches": False,
        "crutch_load_share": 0.0,
        "cam_az": 124.0,
        "cam_el": -10.5,
        "cam_dist": 3.55,
        "fog_window": None,
    },
    "overhead_bws_side_pt": {
        "label": "BWS PEL-126 + SIDE PT (BLE REMOTE)",
        "short_label": "Stroke R-Hemi\nBWS + Side PT",
        "disorder": "stroke_hemiplegia",
        "freq_hz": 0.38,
        "bws_base_frac": 0.14,
        "rear_pt": False,
        "side_pt": True,
        "crutches": False,
        "crutch_load_share": 0.0,
        "cam_az": 152.0,
        "cam_el": -10.5,
        "cam_dist": 3.50,
        "fog_window": None,
    },
    "cp_crouch_crutches_side_pt": {
        "label": "BWS + CrutchUI-2L + SIDE PT",
        "short_label": "CP Crouch\nBWS+Crutch+PT",
        "disorder": "cp_crouch",
        "freq_hz": 0.36,
        "bws_base_frac": 0.15,
        "rear_pt": False,
        "side_pt": True,
        "crutches": True,
        "crutch_load_share": 0.28,
        "cam_az": 146.0,
        "cam_el": -10.0,
        "cam_dist": 3.60,
        "fog_window": None,
    },
    "parkinsons_crutches_rear_pt": {
        "label": "BWS + CrutchUI-2L + REAR PT (FOG)",
        "short_label": "Parkinson's FOG\nBWS+Crutch+PT",
        "disorder": "parkinsons_fog",
        "freq_hz": 0.38,
        "bws_base_frac": 0.15,
        "rear_pt": True,
        "side_pt": False,
        "crutches": True,
        "crutch_load_share": 0.26,
        "cam_az": 124.0,
        "cam_el": -10.0,
        "cam_dist": 3.65,
        "fog_window": (3.2, 6.2),
    },
}


def allocate_hospital_rehab_support_forces(
    support_mode: str,
    total_bw_n: float,
    floor_grf_n: float,
    vertical_support_n: float,
    lat_force_n: float,
    trunk_rot_torque_nm: float,
) -> Dict[str, float]:
    """Pure-stdlib load-sharing decomposition across Floor GRF, Ceiling BWS, Crutches & PT Hands.

    Preserves exact vertical balance (bws_n + crutch_n == vertical_support_n) so nothing is hidden.
    """
    if support_mode not in SUPPORT_MODES:
        raise ValueError(f"Unknown support_mode: {support_mode}")
    cfg = SUPPORT_MODES[support_mode]
    bw = max(total_bw_n, 1.0)
    v_sup = max(0.0, vertical_support_n)
    crutch_share = float(cfg["crutch_load_share"]) if cfg["crutches"] else 0.0
    crutch_n = v_sup * crutch_share
    bws_n = v_sup - crutch_n

    # Two-hand lever arm on PEL-125 backpack handles (0.23 m spacing) or Side PT trunk guard (0.32 m)
    lever_m = 0.23 if cfg["rear_pt"] else 0.32
    pt_balance_n = min(180.0, abs(trunk_rot_torque_nm) / max(lever_m, 0.1) * 0.18 + abs(lat_force_n))
    return {
        "feet_grf_pct_bw": round(100.0 * max(0.0, floor_grf_n) / bw, 2),
        "bws_n": round(bws_n, 2),
        "bws_pct_bw": round(100.0 * bws_n / bw, 2),
        "crutch_n": round(crutch_n, 2),
        "crutch_pct_bw": round(100.0 * crutch_n / bw, 2),
        "pt_hand_force_n": round(pt_balance_n, 2),
        "raw_trunk_moment_nm": round(abs(trunk_rot_torque_nm), 2),
    }


def _add_cap(scn: Any, p0: Any, p1: Any, radius: float, rgba: Tuple[float, float, float, float]) -> None:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    if scn.ngeom >= scn.maxgeom:
        return
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    if float(np.linalg.norm(b - a)) < 1e-4:
        return
    g = scn.geoms[scn.ngeom]
    col = np.array(rgba, dtype=np.float32)
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.eye(3).flatten(), col)
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, float(radius), a, b)
    scn.ngeom += 1


def _add_box(
    scn: Any,
    pos: Any,
    half_size: Tuple[float, float, float],
    rgba: Tuple[float, float, float, float],
    mat: Any = None,
) -> None:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    if scn.ngeom >= scn.maxgeom:
        return
    g = scn.geoms[scn.ngeom]
    rmat = np.eye(3).flatten() if mat is None else np.asarray(mat, dtype=np.float64).flatten()
    mujoco.mjv_initGeom(
        g,
        mujoco.mjtGeom.mjGEOM_BOX,
        np.array(half_size, dtype=np.float64),
        np.asarray(pos, dtype=np.float64),
        rmat,
        np.array(rgba, dtype=np.float32),
    )
    scn.ngeom += 1


def _add_sphere(scn: Any, pos: Any, radius: float, rgba: Tuple[float, float, float, float]) -> None:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    if scn.ngeom >= scn.maxgeom:
        return
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(
        g,
        mujoco.mjtGeom.mjGEOM_SPHERE,
        np.array([radius, 0.0, 0.0], dtype=np.float64),
        np.asarray(pos, dtype=np.float64),
        np.eye(3).flatten(),
        np.array(rgba, dtype=np.float32),
    )
    scn.ngeom += 1


def _inject_rehab_scene_geoms(
    scn: Any,
    p_pel: Any,
    p_exo: Any,
    r_exo: Any,
    t: float,
    support_mode: str,
) -> None:
    """Inject crisp, depth-buffered 3D Ceiling BWS Gantry, Rear/Side PT & Forearm Crutches into MjvScene."""
    import numpy as np  # type: ignore

    cfg = SUPPORT_MODES[support_mode]
    freq = float(cfg["freq_hz"])
    phi = (freq * t) % 1.0
    sw = math.sin(2.0 * math.pi * phi)

    def _exo_w(lx: float, ly: float, lz: float) -> Any:
        return p_exo + r_exo @ np.array([lx, ly, lz], dtype=np.float64)

    px, py = float(p_pel[0]), float(p_pel[1])

    # --- 1. Overhead Ceiling BWS Gantry & Dual Harness Straps (PEL-126) ---
    steel = (0.34, 0.39, 0.46, 1.0)
    dark_steel = (0.20, 0.24, 0.30, 1.0)
    yellow = (0.96, 0.72, 0.10, 1.0)
    black_strap = (0.12, 0.14, 0.18, 1.0)

    rail_z = 2.28
    # Main longitudinal ceiling I-beam
    _add_box(scn, [0.0, py, rail_z], (0.055, 3.2, 0.050), steel)
    _add_box(scn, [0.0, py, rail_z - 0.055], (0.085, 3.2, 0.012), dark_steel)
    # Cross gantry arches & vertical columns far outside camera foreground
    for dy in (-2.9, 2.9):
        yc = py + dy
        _add_box(scn, [0.0, yc, rail_z + 0.04], (1.75, 0.055, 0.045), dark_steel)
        for sx in (-1.70, 1.70):
            _add_cap(scn, [sx, yc, 0.0], [sx, yc, rail_z + 0.04], 0.042, steel)

    # Rolling yellow trolley following patient above backpack D-rings
    tr_y = py + 0.14
    _add_box(scn, [px, tr_y, rail_z - 0.09], (0.095, 0.14, 0.045), yellow)
    _add_cap(scn, [px, tr_y, rail_z - 0.13], [px, tr_y, 1.98], 0.010, black_strap)
    # Load-cell cylinder & spreader bar
    _add_box(scn, [px, tr_y, 1.97], (0.040, 0.032, 0.048), (0.85, 0.28, 0.20, 1.0))
    _add_cap(scn, [px - 0.17, tr_y, 1.92], [px + 0.17, tr_y, 1.92], 0.018, yellow)
    for xs in (-1.0, 1.0):
        dring = _exo_w(xs * 0.115, 0.205, 0.265)
        _add_cap(scn, [px + xs * 0.15, tr_y, 1.92], dring, 0.012, yellow)
        # Short harness carabiner ring indicator
        _add_sphere(scn, dring, 0.020, (0.95, 0.55, 0.08, 1.0))

    # --- 2. Rear Physical Therapist holding BOTH PEL-125 orange backpack handles ---
    scrubs = (0.09, 0.48, 0.56, 1.0)
    scrubs_lt = (0.14, 0.58, 0.66, 1.0)
    pants = (0.13, 0.20, 0.27, 1.0)
    skin = (0.90, 0.74, 0.63, 1.0)
    hair = (0.14, 0.12, 0.11, 1.0)
    shoe = (0.85, 0.88, 0.92, 1.0)

    if cfg["rear_pt"]:
        rx, ry = px, py + 0.66
        _add_cap(scn, [rx, ry, 0.94], [rx, ry, 1.41], 0.128, scrubs)
        _add_cap(scn, [rx - 0.16, ry, 1.38], [rx + 0.16, ry, 1.38], 0.055, scrubs)
        _add_sphere(scn, [rx, ry, 1.60], 0.098, skin)
        _add_sphere(scn, [rx, ry + 0.022, 1.635], 0.096, hair)
        # Walking legs in phase with patient
        for xs, sgn in ((-1.0, 1.0), (1.0, -1.0)):
            hip_pt = [rx + xs * 0.088, ry, 0.91]
            knee_pt = [rx + xs * 0.090, ry - 0.09 * sgn * sw, 0.48 + 0.03 * max(0.0, sgn * sw)]
            ft_pt = [rx + xs * 0.092, ry - 0.15 * sgn * sw, 0.045 + 0.04 * max(0.0, sgn * sw)]
            _add_cap(scn, hip_pt, knee_pt, 0.062, pants)
            _add_cap(scn, knee_pt, ft_pt, 0.050, pants)
            _add_box(scn, [ft_pt[0], ft_pt[1] - 0.05, ft_pt[2] - 0.01], (0.046, 0.095, 0.032), shoe)
        # Both arms reaching cleanly to exact PEL-125 orange handles on backpack!
        for xs in (-1.0, 1.0):
            handle_w = _exo_w(xs * 0.115, 0.285, 0.165)
            sh_pt = [rx + xs * 0.185, ry - 0.02, 1.37]
            el_pt = [rx + xs * 0.175, ry - 0.20, 1.15]
            _add_cap(scn, sh_pt, el_pt, 0.042, scrubs_lt)
            _add_cap(scn, el_pt, handle_w, 0.034, skin)
            _add_sphere(scn, handle_w, 0.032, skin)

    # --- 3. Side Physical Therapist guarding paretic right side (-X) + BLE Remote ---
    if cfg["side_pt"]:
        sx, sy = px - 0.62, py + 0.18
        _add_cap(scn, [sx, sy, 0.94], [sx, sy, 1.40], 0.125, scrubs)
        _add_cap(scn, [sx - 0.06, sy - 0.15, 1.37], [sx + 0.06, sy + 0.15, 1.37], 0.052, scrubs)
        _add_sphere(scn, [sx, sy, 1.59], 0.096, skin)
        _add_sphere(scn, [sx - 0.02, sy + 0.02, 1.625], 0.094, hair)
        for xs, sgn in ((-1.0, -1.0), (1.0, 1.0)):
            hip_s = [sx + xs * 0.082, sy, 0.90]
            knee_s = [sx + xs * 0.085, sy - 0.09 * sgn * sw, 0.48 + 0.03 * max(0.0, sgn * sw)]
            ft_s = [sx + xs * 0.085, sy - 0.14 * sgn * sw, 0.045 + 0.04 * max(0.0, sgn * sw)]
            _add_cap(scn, hip_s, knee_s, 0.060, pants)
            _add_cap(scn, knee_s, ft_s, 0.048, pants)
            _add_box(scn, [ft_s[0], ft_s[1] - 0.05, ft_s[2] - 0.01], (0.046, 0.095, 0.032), shoe)
        # Inner (left) arm guards patient's right pelvic handle/belt!
        guard_w = _exo_w(-0.185, 0.08, 0.045)
        sh_in = [sx + 0.13, sy - 0.02, 1.36]
        el_in = [sx + 0.25, sy - 0.08, 1.14]
        _add_cap(scn, sh_in, el_in, 0.040, scrubs_lt)
        _add_cap(scn, el_in, guard_w, 0.033, skin)
        _add_sphere(scn, guard_w, 0.032, skin)
        # Outer (right) arm holds EXO-HMI-701B BLE 6.0 Remote
        sh_out = [sx - 0.12, sy - 0.02, 1.36]
        el_out = [sx - 0.16, sy - 0.16, 1.12]
        rem_pos = [sx - 0.04, sy - 0.30, 1.17]
        _add_cap(scn, sh_out, el_out, 0.040, scrubs_lt)
        _add_cap(scn, el_out, rem_pos, 0.033, skin)
        _add_box(scn, rem_pos, (0.026, 0.048, 0.080), (0.10, 0.13, 0.18, 1.0))
        _add_box(scn, [rem_pos[0], rem_pos[1] - 0.050, rem_pos[2] + 0.024], (0.020, 0.004, 0.032), (0.10, 0.88, 0.98, 1.0))

    # --- 4. Bilateral Forearm Crutches (CrutchUI-2L) alternating with gait ---
    if cfg["crutches"]:
        shaft_col = (0.24, 0.29, 0.35, 1.0)
        cuff_col = (0.08, 0.62, 0.78, 1.0)
        pod_col = (0.16, 0.92, 0.98, 1.0)
        for xs, sgn in ((-1.0, 1.0), (1.0, -1.0)):
            # Opposite leg swings -> crutch plants slightly ahead of pelvis
            tip_y = py - 0.12 - 0.16 * sgn * sw
            tip_z = 0.025 + 0.035 * max(0.0, -sgn * sw)
            tip_x = px + xs * 0.34
            grip_x = px + xs * 0.27
            grip_y = py - 0.06 - 0.07 * sgn * sw
            grip_z = 0.93
            cuff_x = px + xs * 0.25
            cuff_y = grip_y + 0.12
            cuff_z = 1.15
            _add_cap(scn, [tip_x, tip_y, tip_z], [grip_x, grip_y, grip_z], 0.014, shaft_col)
            _add_cap(scn, [grip_x, grip_y, grip_z], [cuff_x, cuff_y, cuff_z], 0.015, shaft_col)
            # Rubber ferrule tip
            _add_sphere(scn, [tip_x, tip_y, tip_z], 0.022, (0.12, 0.14, 0.16, 1.0))
            # Forearm cuff + horizontal handle + cyan CrutchUI-2L thumb pod
            _add_box(scn, [cuff_x, cuff_y, cuff_z], (0.036, 0.044, 0.032), cuff_col)
            _add_cap(scn, [grip_x, grip_y, grip_z], [grip_x, grip_y - 0.11, grip_z], 0.016, (0.16, 0.18, 0.22, 1.0))
            _add_box(scn, [grip_x, grip_y - 0.08, grip_z + 0.028], (0.020, 0.026, 0.014), pod_col)


def _run_rehab_rollout(
    bridge: Any,
    dis_mod: Any,
    builder_mod: Any,
    support_mode: str,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (520, 368),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    cfg = SUPPORT_MODES[support_mode]
    disorder = cfg["disorder"]
    freq_hz = float(cfg["freq_hz"])
    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if rc_dir.exists() else None

    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant", visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=rc_arg
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    exo_pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_pelvis")
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    r_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_r", "toes_r", "talus_r")}
    l_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_l", "toes_l", "talus_l")}
    cal_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    toe_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_r")
    j_kr = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "knee_angle_r")
    th_bids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_thigh_{sd}") for sd in ("r", "l")]
    sh_bids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_shank_{sd}") for sd in ("r", "l")]

    y_start = float(data.xpos[pelvis_id, 1])
    sole_zr0 = min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2]))
    total_mass = float(np.sum(model.body_mass))
    bw_n = total_mass * 9.81
    bws_base = float(cfg["bws_base_frac"]) * bw_n
    pitch_rad = math.radians(-6.5)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = float(cfg["cam_dist"])
    cam.azimuth = float(cfg["cam_az"])
    cam.elevation = float(cfg["cam_el"])

    prev_exo_cmd = {an: 0.0 for an in meta["exo_act_indices"]}
    frames: List[Any] = []
    cap: Dict[str, List[float]] = {
        "t": [], "grf_pct": [], "bws_pct": [], "crutch_pct": [],
        "pt_n": [], "tau_hip": [], "tau_knee": [], "tau_ank": [],
        "pelz_m": [], "clr_r_cm": [], "knee_r_deg": [], "dist_m": [],
    }
    cf = np.zeros(6, dtype=np.float64)
    pk_hip, pk_knee, pk_ank = 0.0, 0.0, 0.0
    pk_th_m, pk_th_f, pk_sh_m, pk_sh_f = 0.0, 0.0, 0.0, 0.0
    all_grf, all_bws, all_crutch, all_pt, all_pelz, all_clr, all_virt = [], [], [], [], [], [], []
    dist_final = 0.0

    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            if disorder == "complete_sci":
                data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
            else:
                data.ctrl[i] = dis_mod.compute_disorder_muscle_ctrl(disorder, bn, t, freq_hz, True)

        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        if disorder == "stroke_hemiplegia":
            tgts["rev61_act_ankle_r"] = min(0.55, tgts["rev61_act_ankle_r"] + math.radians(8.0))
            tgts["rev61_act_knee_r"] = min(2.00, tgts["rev61_act_knee_r"] + math.radians(6.0))
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]
        for an, ix in meta["exo_act_indices"].items():
            data.ctrl[ix] = prev_exo_cmd[an]
            prev_exo_cmd[an] = tgts[an]

        pos = data.xpos[pelvis_id]
        vel = data.cvel[pelvis_id]
        rot = data.xmat[pelvis_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = -0.028 * math.sin(2.0 * math.pi * freq_hz * t)
        fx = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        fz = max(0.0, bws_base + 4500.0 * max(0.0, 0.965 - float(pos[2])) - 220.0 * float(vel[5]))
        trq_rot = -2800.0 * err_r - 300.0 * vel[0:3]

        data.xfrc_applied[pelvis_id, 0] = fx
        data.xfrc_applied[pelvis_id, 1] = 0.0
        data.xfrc_applied[pelvis_id, 2] = fz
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

        alloc = allocate_hospital_rehab_support_forces(
            support_mode=support_mode,
            total_bw_n=bw_n,
            floor_grf_n=grf_tot,
            vertical_support_n=fz,
            lat_force_n=fx,
            trunk_rot_torque_nm=float(np.linalg.norm(trq_rot)),
        )

        dist = -(float(data.xpos[pelvis_id, 1]) - y_start)
        dist_final = dist
        pelz = float(data.xpos[pelvis_id, 2])
        clr_r = max(0.0, 100.0 * (min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2])) - sole_zr0))
        kr_deg = abs(math.degrees(float(data.qpos[model.jnt_qposadr[j_kr]])))

        if s >= steady_start_step:
            mujoco.mj_rnePostConstraint(model, data)
            step_h, step_k, step_a = 0.0, 0.0, 0.0
            for an, ix in meta["exo_act_indices"].items():
                v = abs(float(data.actuator_force[ix]))
                if "_hip_" in an:
                    step_h = max(step_h, v)
                elif "_knee_" in an:
                    step_k = max(step_k, v)
                elif "_ankle_" in an:
                    step_a = max(step_a, v)
            pk_hip = max(pk_hip, step_h)
            pk_knee = max(pk_knee, step_k)
            pk_ank = max(pk_ank, step_a)
            for bid in th_bids:
                pk_th_m = max(pk_th_m, float(np.linalg.norm(data.cfrc_int[bid, 0:3])))
                pk_th_f = max(pk_th_f, float(np.linalg.norm(data.cfrc_int[bid, 3:6])))
            for bid in sh_bids:
                pk_sh_m = max(pk_sh_m, float(np.linalg.norm(data.cfrc_int[bid, 0:3])))
                pk_sh_f = max(pk_sh_f, float(np.linalg.norm(data.cfrc_int[bid, 3:6])))

            all_grf.append(alloc["feet_grf_pct_bw"])
            all_bws.append(alloc["bws_pct_bw"])
            all_crutch.append(alloc["crutch_pct_bw"])
            all_pt.append(alloc["pt_hand_force_n"])
            all_pelz.append(pelz)
            all_clr.append(clr_r)
            all_virt.append(alloc["raw_trunk_moment_nm"])

            if (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0 if not cfg["side_pt"] else -0.16, float(data.xpos[pelvis_id, 1]) + 0.16, 1.12]
                renderer.update_scene(data, camera=cam)
                _inject_rehab_scene_geoms(
                    renderer.scene,
                    data.xpos[pelvis_id].copy(),
                    data.xpos[exo_pel_id].copy(),
                    data.xmat[exo_pel_id].reshape(3, 3).copy(),
                    t,
                    support_mode,
                )
                frames.append(renderer.render().copy())
                cap["t"].append(t)
                cap["grf_pct"].append(alloc["feet_grf_pct_bw"])
                cap["bws_pct"].append(alloc["bws_pct_bw"])
                cap["crutch_pct"].append(alloc["crutch_pct_bw"])
                cap["pt_n"].append(alloc["pt_hand_force_n"])
                cap["tau_hip"].append(step_h)
                cap["tau_knee"].append(step_k)
                cap["tau_ank"].append(step_a)
                cap["pelz_m"].append(pelz)
                cap["clr_r_cm"].append(clr_r)
                cap["knee_r_deg"].append(kr_deg)
                cap["dist_m"].append(dist)

    renderer.close()
    sim_dur = steps * float(model.opt.timestep)
    mean_v = lambda arr: sum(arr) / max(len(arr), 1)
    mean_bws_tot = mean_v(all_bws) + mean_v(all_crutch)
    struct_audit = builder_mod.audit_reverse_reaction_and_fastener_integrity(
        peak_hip_nm=pk_hip,
        peak_knee_nm=pk_knee,
        peak_ankle_nm=pk_ank,
        peak_thigh_moment_nm=pk_th_m,
        peak_thigh_force_n=pk_th_f,
        peak_shank_moment_nm=pk_sh_m,
        peak_shank_force_n=pk_sh_f,
        mean_bws_pct_bw=mean_bws_tot,
        peak_virtual_rot_nm=max(all_virt or [0.0]),
    )
    return {
        "support_mode": support_mode,
        "frames": frames,
        "cap": cap,
        "summary": {
            "total_mass_kg": round(total_mass, 2),
            "freq_hz": freq_hz,
            "distance_m": round(dist_final, 2),
            "avg_speed_ms": round(dist_final / max(sim_dur, 1e-6), 3),
            "mean_pelvis_z_m": round(mean_v(all_pelz), 3),
            "max_r_foot_clr_cm": round(max(all_clr or [0.0]), 1),
            "mean_feet_grf_pct_bw": round(mean_v(all_grf), 1),
            "mean_bws_pct_bw": round(mean_v(all_bws), 1),
            "mean_crutch_pct_bw": round(mean_v(all_crutch), 1),
            "mean_pt_hand_force_n": round(mean_v(all_pt), 1),
            "peak_pt_hand_force_n": round(max(all_pt or [0.0]), 1),
            "structural_reaction_audit": struct_audit,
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


def _draw_lines_plot(
    draw: Any,
    box: Tuple[int, int, int, int],
    series: List[Tuple[List[float], Tuple[int, int, int]]],
    ymin: float,
    ymax: float,
    thresh: Optional[float] = None,
    thresh_col: Tuple[int, int, int] = (239, 68, 68),
) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thresh is not None and ymin <= thresh <= ymax:
        ty = int(y1 - (thresh - ymin) / (ymax - ymin) * (y1 - y0))
        draw.line([(x0 + 2, ty), (x1 - 2, ty)], fill=thresh_col, width=1)
    for vals, color in series:
        if len(vals) < 2:
            continue
        pts = []
        n = len(vals)
        for i, v in enumerate(vals):
            px = x0 + 3 + (x1 - x0 - 6) * i / max(1, n - 1)
            vc = max(ymin, min(ymax, v))
            py = y1 - 3 - (y1 - y0 - 6) * (vc - ymin) / (ymax - ymin)
            pts.append((px, py))
        draw.line(pts, fill=color, width=2)


def _compose_frame(roll: Dict[str, Any], f_idx: int, header_title: str) -> Any:
    from PIL import Image, ImageDraw

    W, H = 860, 440
    VW, VH = 520, 368
    HDR = 38
    PX = VW + 12
    PW = W - PX - 10

    cfg = SUPPORT_MODES[roll["support_mode"]]
    cap = roll["cap"]
    es = roll["summary"]
    sa = es["structural_reaction_audit"]
    cur = f_idx + 1
    t_s = cap["t"][f_idx]

    f_title = _load_font(12, bold=True)
    f_badge = _load_font(10, bold=True)
    f_sm = _load_font(10, bold=False)

    canvas = Image.new("RGB", (W, H), (11, 17, 32))
    dr = ImageDraw.Draw(canvas)
    dr.text((10, 6), header_title, fill=(241, 245, 249), font=f_title)
    dr.text(
        (10, 21),
        f"1.00x REAL-TIME · t={t_s:.2f} s · MyoLegs 80-Mus x OUR Real B-Rep Rev 6.1 (73 OBJs) · {cfg['freq_hz']:.2f} Hz · Caps 165/130/85 Nm",
        fill=(148, 163, 184),
        font=f_sm,
    )

    canvas.paste(Image.fromarray(roll["frames"][f_idx]), (0, HDR))
    dr.rectangle((0, HDR, VW - 1, HDR + VH - 1), outline=(34, 211, 238), width=2)

    # Active support badges stamped top-left of 3D view
    bx, by = 8, HDR + 8
    dr.rectangle((bx, by, bx + 168, by + 20), fill=(180, 120, 10))
    dr.text((bx + 6, by + 4), f"BWS PEL-126: {cap['bws_pct'][f_idx]:.0f}% BW", fill=(255, 255, 255), font=f_badge)
    by += 24
    if cfg["rear_pt"]:
        dr.rectangle((bx, by, bx + 188, by + 20), fill=(14, 116, 144))
        dr.text((bx + 6, by + 4), f"REAR PT PEL-125: {cap['pt_n'][f_idx]:.0f} N", fill=(255, 255, 255), font=f_badge)
        by += 24
    if cfg["side_pt"]:
        dr.rectangle((bx, by, bx + 210, by + 20), fill=(14, 116, 144))
        dr.text((bx + 6, by + 4), f"SIDE PT + BLE: {cap['pt_n'][f_idx]:.0f} N", fill=(255, 255, 255), font=f_badge)
        by += 24
    if cfg["crutches"]:
        dr.rectangle((bx, by, bx + 190, by + 20), fill=(6, 95, 70))
        dr.text((bx + 6, by + 4), f"CrutchUI-2L: {cap['crutch_pct'][f_idx]:.0f}% BW", fill=(255, 255, 255), font=f_badge)

    fog_w = cfg.get("fog_window")
    if fog_w and fog_w[0] <= t_s <= fog_w[1]:
        dr.rectangle((8, HDR + VH - 28, 224, HDR + VH - 8), fill=(180, 83, 9))
        dr.text((14, HDR + VH - 24), "FOG WINDOW: EXO + PT GUARD", fill=(255, 255, 255), font=f_badge)

    # Right 4-Channel Hospital Load-Sharing & Structural HUD
    y_top = HDR + 4
    dr.text((PX, y_top), "HOSPITAL LOAD-SHARING & TORQUE", fill=(226, 232, 240), font=f_badge)

    # 1. Load Sharing: Feet GRF (Cyan) vs Ceiling BWS (Yellow) vs Crutches (Green)
    y1 = y_top + 18
    dr.text((PX, y1), f"1. Feet {cap['grf_pct'][f_idx]:.0f}% | BWS {cap['bws_pct'][f_idx]:.0f}% | Cr {cap['crutch_pct'][f_idx]:.0f}%", fill=(203, 213, 225), font=f_sm)
    _draw_lines_plot(
        dr, (PX, y1 + 14, PX + PW, y1 + 80),
        [(cap["grf_pct"][:cur], (34, 211, 238)), (cap["bws_pct"][:cur], (250, 204, 21)), (cap["crutch_pct"][:cur], (52, 211, 153))],
        0.0, 110.0, thresh=70.0, thresh_col=(71, 85, 105),
    )

    # 2. Physical Therapist Hand Force (N)
    y2 = y1 + 88
    dr.text((PX, y2), f"2. PT Hand Assist (N): {cap['pt_n'][f_idx]:.0f} N", fill=(203, 213, 225), font=f_sm)
    _draw_lines_plot(dr, (PX, y2 + 14, PX + PW, y2 + 80), [(cap["pt_n"][:cur], (251, 146, 60))], 0.0, 200.0)

    # 3. Real Actuator Torques H/K/A (Nm) vs 165/130/85
    y3 = y2 + 88
    dr.text((PX, y3), f"3. Torque H/K/A: {cap['tau_hip'][f_idx]:.0f}/{cap['tau_knee'][f_idx]:.0f}/{cap['tau_ank'][f_idx]:.0f} Nm", fill=(203, 213, 225), font=f_sm)
    _draw_lines_plot(
        dr, (PX, y3 + 14, PX + PW, y3 + 80),
        [(cap["tau_hip"][:cur], (56, 189, 248)), (cap["tau_knee"][:cur], (167, 139, 250)), (cap["tau_ank"][:cur], (251, 191, 36))],
        0.0, 185.0, thresh=165.0, thresh_col=(239, 68, 68),
    )

    # 4. Kinematics: R Knee Flexion (deg) & Foot Lift (cm)
    y4 = y3 + 88
    dr.text((PX, y4), f"4. R-Knee {cap['knee_r_deg'][f_idx]:.0f}deg | R-Lift {cap['clr_r_cm'][f_idx]:.1f}cm", fill=(203, 213, 225), font=f_sm)
    _draw_lines_plot(
        dr, (PX, y4 + 14, PX + PW, y4 + 80),
        [(cap["knee_r_deg"][:cur], (244, 114, 182)), (cap["clr_r_cm"][:cur], (52, 211, 153))],
        0.0, 90.0,
    )

    # Footer
    fy = HDR + VH + 4
    dr.rectangle((0, fy, W, H), fill=(15, 23, 42))
    pt = sa["peak_torque_nm"]
    dr.text(
        (10, fy + 8),
        f"DIST {es['distance_m']:.2f}m ({es['avg_speed_ms']:.2f}m/s) | GRF {es['mean_feet_grf_pct_bw']:.0f}% / BWS {es['mean_bws_pct_bw']:.0f}% / Cr {es['mean_crutch_pct_bw']:.0f}% | "
        f"PT {es['mean_pt_hand_force_n']:.0f}N | H/K/A {pt['hip']:.0f}/{pt['knee']:.0f}/{pt['ankle']:.0f}Nm | "
        f"BoltSF {sa['sf_bolt_slip_min']:.2f} | CFRP {sa['sf_cfrp_thigh_fatigue_1e7']:.1f} {'PASS' if sa['passed'] else 'FAIL'}",
        fill=(167, 243, 208) if sa["passed"] else (252, 165, 165),
        font=f_badge,
    )
    return canvas


def _save_gif_and_sheet(
    out_frames: List[Any],
    out_gif: pathlib.Path,
    out_sheet: pathlib.Path,
    duration_ms: int,
    max_colors: int = 80,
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
        out_gif, save_all=True, append_images=q_frames[1:],
        duration=duration_ms, loop=0, optimize=True, disposal=2,
    )
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (W + 12, 0), (0, H + 12), (W + 12, H + 12)]):
        sheet.paste(out_frames[k], pos)
    sheet.save(out_sheet, format="PNG")
    return {
        "path": out_gif.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if out_gif.resolve().is_relative_to(REPO_ROOT.resolve()) else out_gif.name,
        "sheet_path": out_sheet.name,
        "frames": n,
        "duration_ms": duration_ms,
        "size_kb": round(out_gif.stat().st_size / 1024.0, 1),
    }


def render_dashboard(report: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    keys = [k for k in SUPPORT_MODES if k in report]
    if not keys:
        return
    labels = [SUPPORT_MODES[k]["short_label"] for k in keys]
    x = np.arange(len(keys))

    fig, axes = plt.subplots(2, 2, figsize=(12.6, 7.8), facecolor="#0b1120")
    fig.suptitle(
        "Hospital Rehab Assist: 80-Muscle MyoLegs x OUR B-Rep Rev 6.1 — Load Sharing & Fastener Safety",
        color="#f1f5f9", fontsize=12.6, fontweight="bold", y=0.97,
    )

    # Panel 1: Stacked vertical load sharing (% BW)
    ax = axes[0, 0]
    ax.set_facecolor("#111827")
    grf = np.array([report[k]["mean_feet_grf_pct_bw"] for k in keys])
    bws = np.array([report[k]["mean_bws_pct_bw"] for k in keys])
    cr = np.array([report[k]["mean_crutch_pct_bw"] for k in keys])
    ax.bar(x, grf, 0.56, color="#22d3ee", label="Feet GRF (% BW)")
    ax.bar(x, bws, 0.56, bottom=grf, color="#facc15", label="Ceiling BWS PEL-126 (% BW)")
    ax.bar(x, cr, 0.56, bottom=grf + bws, color="#34d399", label="CrutchUI-2L Share (% BW)")
    ax.axhline(100.0, color="#94a3b8", linestyle="--", linewidth=1.0)
    for i in range(len(keys)):
        ax.text(x[i], grf[i] * 0.5, f"{grf[i]:.0f}%", ha="center", va="center", color="#0f172a", fontsize=8, fontweight="bold")
        ax.text(x[i], grf[i] + bws[i] * 0.5, f"{bws[i]:.0f}%", ha="center", va="center", color="#0f172a", fontsize=7.8, fontweight="bold")
        if cr[i] >= 4.0:
            ax.text(x[i], grf[i] + bws[i] + cr[i] * 0.5, f"{cr[i]:.0f}%", ha="center", va="center", color="#0f172a", fontsize=7.2, fontweight="bold")
    ax.set_title("Vertical Load Sharing (% Body Weight)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 125)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.6, loc="upper center", ncol=2)

    # Panel 2: PT Hand Force (mean vs peak N)
    ax = axes[0, 1]
    ax.set_facecolor("#111827")
    pt_m = [report[k]["mean_pt_hand_force_n"] for k in keys]
    pt_p = [report[k]["peak_pt_hand_force_n"] for k in keys]
    b1 = ax.bar(x - 0.18, pt_m, 0.34, color="#fb923c", label="Mean PT Hand Force (N)")
    b2 = ax.bar(x + 0.18, pt_p, 0.34, color="#ef4444", label="Peak PT Guard Force (N)")
    for bars, col in ((b1, "#fed7aa"), (b2, "#fca5a5")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 3, f"{r.get_height():.0f}", ha="center", va="bottom", color=col, fontsize=7.8, fontweight="bold")
    ax.set_title("Physical Therapist Spotting Force (N)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(pt_p + [180]) * 1.44)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper left")

    # Panel 3: Peak Torque H/K/A vs Caps
    ax = axes[1, 0]
    ax.set_facecolor("#111827")
    ht = [report[k]["structural_reaction_audit"]["peak_torque_nm"]["hip"] for k in keys]
    kt = [report[k]["structural_reaction_audit"]["peak_torque_nm"]["knee"] for k in keys]
    at = [report[k]["structural_reaction_audit"]["peak_torque_nm"]["ankle"] for k in keys]
    bh = ax.bar(x - 0.24, ht, 0.22, color="#38bdf8", label="Hip (≤165 Nm)")
    bk = ax.bar(x, kt, 0.22, color="#a78bfa", label="Knee (≤130 Nm)")
    ba = ax.bar(x + 0.24, at, 0.22, color="#fbbf24", label="Ankle (≤85 Nm)")
    ax.axhline(165, color="#38bdf8", linestyle="--", linewidth=0.9)
    ax.axhline(130, color="#a78bfa", linestyle="--", linewidth=0.9)
    ax.axhline(85, color="#fbbf24", linestyle="--", linewidth=0.9)
    for bars, col in ((bh, "#bae6fd"), (bk, "#ddd6fe"), (ba, "#fde68a")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 3, f"{r.get_height():.0f}", ha="center", va="bottom", color=col, fontsize=7.5, fontweight="bold")
    ax.set_title("Peak Actuator Torque vs Hardware Rating (Nm)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 215)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.6, ncol=3, loc="upper center")

    # Panel 4: Safety factors
    ax = axes[1, 1]
    ax.set_facecolor("#111827")
    s2 = [report[k]["structural_reaction_audit"]["sf_bolt_slip_mat02"] for k in keys]
    s6 = [report[k]["structural_reaction_audit"]["sf_bolt_slip_mat06"] for k in keys]
    sc = [report[k]["structural_reaction_audit"]["sf_cfrp_thigh_fatigue_1e7"] for k in keys]
    b_s2 = ax.bar(x - 0.24, s2, 0.22, color="#2dd4bf", label="MAT-02 Hip Bolt Slip")
    b_s6 = ax.bar(x, s6, 0.22, color="#fb923c", label="MAT-06 Ankle Bolt Slip")
    b_sc = ax.bar(x + 0.24, sc, 0.22, color="#4ade80", label="THG-304 CFRP 10^7 Fat.")
    ax.axhline(1.50, color="#ef4444", linestyle="--", linewidth=1.3, label="Min Gate SF ≥ 1.50")
    ymax_s = max(s2 + s6 + sc + [2.5]) * 1.32
    for bars, col in ((b_s2, "#99f6e4"), (b_s6, "#fed7aa"), (b_sc, "#bbf7d0")):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + ymax_s * 0.015, f"{r.get_height():.2f}", ha="center", va="bottom", color=col, fontsize=7.2, fontweight="bold")
    ax.set_title("Reverse-Reaction Safety Factors (cfrc_int + VDI 2230)", color="#e2e8f0", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, ymax_s)
    ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.3, ncol=2, loc="upper center")

    for ax_i in axes.flat:
        ax_i.set_xticks(x)
        ax_i.set_xticklabels(labels, color="#cbd5e1", fontsize=8.3)
        ax_i.tick_params(axis="y", colors="#94a3b8", labelsize=8.3)
        ax_i.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax_i.spines.values():
            sp.set_color("#334155")

    fig.text(
        0.5, 0.014,
        "Hospital Rehab Transparency: Every run combines Feet GRF + visible Overhead BWS PEL-126 + visible PT/CrutchUI-2L spotting · Real MuJoCo 3.17.0 x 73 B-Rep OBJs",
        ha="center", color="#94a3b8", fontsize=8.2,
    )
    plt.tight_layout(rect=[0.01, 0.032, 0.99, 0.935])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150, facecolor="#0b1120")
    plt.close(fig)
    print(f"[dashboard] Saved {out_png}")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=("all", "bws_rear_pt", "side_pt_stroke", "3tier_progression", "dashboard"), default="all")
    args = ap.parse_args(argv)

    sys.path.insert(0, str(SCRIPT_DIR))
    import anatomical_phri_and_myosuite_builder as builder_mod  # noqa: E402
    import render_myosuite_disorders_suite as dis_mod  # noqa: E402

    report: Dict[str, Any] = {}
    if DEFAULT_OUT_JSON.exists():
        try:
            report = json.loads(DEFAULT_OUT_JSON.read_text(encoding="utf-8"))
        except Exception:
            report = {}

    if args.case != "dashboard":
        bridge = dis_mod._load_bridge(DEFAULT_BRIDGE_DIR)

        if args.case in ("all", "bws_rear_pt"):
            print("[1/3] Running Complete SCI: Overhead BWS PEL-126 + Rear PT PEL-125...")
            r1 = _run_rehab_rollout(bridge, dis_mod, builder_mod, "overhead_bws_rear_pt", steps=4500, steady_start_step=960, capture_every=60, max_frames=58)
            fr1 = [_compose_frame(r1, i, "HOSPITAL REHAB 80-MUSCLE: COMPLETE SCI — BWS + REAR PT") for i in range(len(r1["frames"]))]
            g1 = _save_gif_and_sheet(fr1, REPO_ROOT / "assets" / "demo_myosuite_80m_rehab_overhead_bws_rear_pt.gif", pathlib.Path(tempfile.gettempdir()) / "check_rehab_bws_rear_pt.png", duration_ms=120, max_colors=64)
            r1["summary"]["gif"] = g1
            report["overhead_bws_rear_pt"] = r1["summary"]
            print(f"  Saved {g1['path']} ({g1['size_kb']} KB) | Sheet: {g1['sheet_path']}")

        if args.case in ("all", "side_pt_stroke"):
            print("[2/3] Running Stroke R-Hemi: Overhead BWS + Side PT (BLE Remote)...")
            r2 = _run_rehab_rollout(bridge, dis_mod, builder_mod, "overhead_bws_side_pt", steps=4500, steady_start_step=960, capture_every=60, max_frames=58)
            fr2 = [_compose_frame(r2, i, "HOSPITAL REHAB 80-MUSCLE: STROKE R-HEMI — BWS + SIDE PT") for i in range(len(r2["frames"]))]
            g2 = _save_gif_and_sheet(fr2, REPO_ROOT / "assets" / "demo_myosuite_80m_rehab_side_pt_stroke.gif", pathlib.Path(tempfile.gettempdir()) / "check_rehab_side_pt_stroke.png", duration_ms=120, max_colors=64)
            r2["summary"]["gif"] = g2
            report["overhead_bws_side_pt"] = r2["summary"]
            print(f"  Saved {g2['path']} ({g2['size_kb']} KB) | Sheet: {g2['sheet_path']}")

        if args.case in ("all", "3tier_progression"):
            print("[3/3] Running 3-Act Progression (SCI RearPT -> CP Crouch Crutches+SidePT -> FOG Crutches+RearPT)...")
            p_frames: List[Any] = []
            acts = (
                ("ACT 1/3: COMPLETE SCI — BWS + REAR PT", "overhead_bws_rear_pt"),
                ("ACT 2/3: CP CROUCH — BWS + CrutchUI-2L + SIDE PT", "cp_crouch_crutches_side_pt"),
                ("ACT 3/3: PARKINSON'S FOG — BWS + CrutchUI-2L + REAR PT", "parkinsons_crutches_rear_pt"),
            )
            for act_title, mode_key in acts:
                ra = _run_rehab_rollout(bridge, dis_mod, builder_mod, mode_key, steps=3600, steady_start_step=900, capture_every=75, max_frames=20)
                for i in range(len(ra["frames"])):
                    p_frames.append(_compose_frame(ra, i, act_title))
                if mode_key != "overhead_bws_rear_pt":
                    report[mode_key] = ra["summary"]
            g3 = _save_gif_and_sheet(p_frames, REPO_ROOT / "assets" / "demo_myosuite_80m_rehab_3tier_progression.gif", pathlib.Path(tempfile.gettempdir()) / "check_rehab_3tier_progression.png", duration_ms=150, max_colors=64)
            report["rehab_3tier_progression_gif"] = g3
            print(f"  Saved {g3['path']} ({g3['size_kb']} KB) | Sheet: {g3['sheet_path']}")

        DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"[report] Wrote {DEFAULT_OUT_JSON}")

    render_dashboard(report, DEFAULT_OUT_DASHBOARD)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
