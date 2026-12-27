#!/usr/bin/env python3
"""Live 7-IMU (EXO_7IMU_LOGICAL) 3D Spatial Frame & Motion Estimation inside MuJoCo 3.17.0 x MyoLegs.

BRAND-NEW standalone script — leaves all existing GIFs and scripts 100% untouched.
Pure Python 3 standard library at module top-level (mujoco, numpy, PIL imported lazily).

Runs the REAL `MultiImuSpatialEstimator` + `build_quats_from_exo_7imu` from
`skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py`
on 7 physical IMU nodes mounted on OUR real OpenCASCADE B-Rep Rev 6.1 exoskeleton:
  1. Waist (PelvicHub-8L, 9-axis ICM-42688-P + BMM350) -> rev61_exo_pelvis
  2-3. Pelvis/Hip L/R (JointRing-6L)                     -> rev61_exo_thigh_l / r
  4-5. Knee L/R (JointRing-6L)                           -> rev61_exo_shank_l / r
  6-7. Ankle L/R (FootGRF-4L)                            -> rev61_exo_foot_l / r

Outputs (NEW files, 1.00x REAL-TIME, real 165/130/85 Nm caps):
  - assets/demo_myosuite_80m_7imu_spatial_frame_estimation.gif
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_7imu_spatial_estimation_report.json
  - <tempdir>/check_myosuite_7imu_spatial.png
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
ALGO_DIR = REPO_ROOT / "skills" / "gait-robotics-algorithms" / "scripts"
DEFAULT_BRIDGE_DIR = pathlib.Path(tempfile.gettempdir()) / "myosuite_rev61_bridge"
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_7imu_spatial_frame_estimation.gif"
DEFAULT_OUT_JSON = (
    REPO_ROOT
    / "samples"
    / "exo-12dof-sci-rehab"
    / "sim"
    / "myosuite_80m_7imu_spatial_estimation_report.json"
)
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_7imu_spatial.png"

# Exact right-handed +90 deg Z mapping: MyoLegs (-Y fwd, +X left, +Z up) -> ISB (+X fwd, +Y left, +Z up)
R_M2I: Tuple[Tuple[float, float, float], ...] = (
    (0.0, -1.0, 0.0),
    (1.0, 0.0, 0.0),
    (0.0, 0.0, 1.0),
)


def _mat3_mul(
    a: Tuple[Tuple[float, float, float], ...],
    b: Tuple[Tuple[float, float, float], ...],
) -> Tuple[Tuple[float, float, float], ...]:
    return tuple(
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
        for i in range(3)
    )  # type: ignore[return-value]


def _mat3_T(a: Tuple[Tuple[float, float, float], ...]) -> Tuple[Tuple[float, float, float], ...]:
    return tuple(tuple(a[j][i] for j in range(3)) for i in range(3))  # type: ignore[return-value]


def _mat3_vec(a: Tuple[Tuple[float, float, float], ...], v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (
        a[0][0] * v[0] + a[0][1] * v[1] + a[0][2] * v[2],
        a[1][0] * v[0] + a[1][1] * v[1] + a[1][2] * v[2],
        a[2][0] * v[0] + a[2][1] * v[1] + a[2][2] * v[2],
    )


def map_myolegs_rot_to_isb(
    r_now: Tuple[Tuple[float, float, float], ...],
    r_neutral: Tuple[Tuple[float, float, float], ...],
) -> Tuple[Tuple[float, float, float], ...]:
    """Map relative body orientation from MyoLegs frame to ISB/REP-103 frame:
    R_isb = R_M2I @ (R_now @ R_neutral^T) @ R_M2I^T.
    """
    r_rel = _mat3_mul(r_now, _mat3_T(r_neutral))
    return _mat3_mul(_mat3_mul(R_M2I, r_rel), _mat3_T(R_M2I))


def map_myolegs_vec_to_isb(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return _mat3_vec(R_M2I, v)


def _load_estimator_module() -> Any:
    if str(ALGO_DIR) not in sys.path:
        sys.path.insert(0, str(ALGO_DIR))
    import imu_spatial_pose_and_motion_estimator as est_mod  # type: ignore  # noqa: E402

    return est_mod


def _add_imu_triad(scn: Any, pos: Any, rmat: Any, axis_len: float = 0.115, is_waist: bool = False) -> None:
    """Inject a crisp 3D RGB coordinate triad (+X Red, +Y Green, +Z Blue) + cyan PCB puck into MjvScene."""
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    def _cap(p0: Any, p1: Any, r: float, rgba: Tuple[float, float, float, float]) -> None:
        if scn.ngeom >= scn.maxgeom:
            return
        g = scn.geoms[scn.ngeom]
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.eye(3).flatten(), np.array(rgba, dtype=np.float32))
        mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, float(r), np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64))
        scn.ngeom += 1

    if scn.ngeom < scn.maxgeom:
        g = scn.geoms[scn.ngeom]
        p_col = (0.98, 0.78, 0.10, 1.0) if is_waist else (0.08, 0.88, 0.98, 1.0)
        sz = np.array([0.024 if is_waist else 0.017, 0.024 if is_waist else 0.017, 0.008], dtype=np.float64)
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_BOX, sz, np.asarray(pos, dtype=np.float64), np.asarray(rmat, dtype=np.float64).flatten(), np.array(p_col, dtype=np.float32))
        scn.ngeom += 1

    p0 = np.asarray(pos, dtype=np.float64)
    rm = np.asarray(rmat, dtype=np.float64).reshape(3, 3)
    # +X Red, +Y Green, +Z Blue
    _cap(p0, p0 + rm[:, 0] * axis_len, 0.0065, (0.98, 0.24, 0.24, 1.0))
    _cap(p0, p0 + rm[:, 1] * axis_len, 0.0065, (0.20, 0.94, 0.42, 1.0))
    _cap(p0, p0 + rm[:, 2] * axis_len, 0.0065, (0.24, 0.56, 1.00, 1.0))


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


def _render_skeleton_panel(
    est: Any,
    gt_pel_isb: Tuple[float, float, float],
    est_mod: Any,
    width: int = 268,
    height: int = 368,
) -> Any:
    """Render the live 7-IMU reconstructed 3D skeleton, CoM, XCoM & convex-hull support polygon."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (width, height), (14, 21, 38))
    dr = ImageDraw.Draw(img)
    f_sm = _load_font(10, bold=False)
    f_b = _load_font(10, bold=True)

    skel = est.skeleton
    if skel is None:
        dr.text((12, 170), "INVALID SKELETON", fill=(239, 68, 68), font=f_b)
        return img

    lm = skel.landmarks
    ox, oy = lm["pelvis"][0], lm["pelvis"][1]

    # Isometric / 3/4 orthographic projection centered on pelvis XY
    def _proj(p: Tuple[float, float, float]) -> Tuple[float, float]:
        dx, dy, dz = p[0] - ox, p[1] - oy, p[2]
        scale = 185.0
        sx = width * 0.50 + scale * (0.78 * dx - 0.62 * dy)
        sy = height * 0.86 - scale * (dz + 0.18 * dx + 0.22 * dy)
        return (sx, sy)

    # Draw floor reference grid around patient
    for gx in (-0.4, -0.2, 0.0, 0.2, 0.4):
        dr.line([_proj((ox + gx, oy - 0.45, 0.0)), _proj((ox + gx, oy + 0.45, 0.0))], fill=(30, 41, 59), width=1)
    for gy in (-0.4, -0.2, 0.0, 0.2, 0.4):
        dr.line([_proj((ox - 0.45, oy + gy, 0.0)), _proj((ox + 0.45, oy + gy, 0.0))], fill=(30, 41, 59), width=1)

    # World floor axes at origin (ox, oy, 0)
    dr.line([_proj((ox, oy, 0.0)), _proj((ox + 0.22, oy, 0.0))], fill=(239, 68, 68), width=2)
    dr.line([_proj((ox, oy, 0.0)), _proj((ox, oy + 0.22, 0.0))], fill=(34, 197, 94), width=2)

    # 2D Convex-hull support polygon on floor (green)
    corners: List[Tuple[float, float]] = []
    for side in ("l", "r"):
        h = lm[f"{side}_heel"]
        t = lm[f"{side}_toe"]
        # Expand slightly by half foot width for visual clarity
        dx, dy = t[0] - h[0], t[1] - h[1]
        dn = max(math.hypot(dx, dy), 1e-4)
        nx, ny = -dy / dn * 0.045, dx / dn * 0.045
        if (side == "l" and est.anchor_mode in ("LEFT_FOOT", "DOUBLE_SUPPORT", "PELVIS_FREE")) or (
            side == "r" and est.anchor_mode in ("RIGHT_FOOT", "DOUBLE_SUPPORT", "PELVIS_FREE")
        ):
            corners.extend([(h[0] - nx, h[1] - ny), (h[0] + nx, h[1] + ny), (t[0] - nx, t[1] - ny), (t[0] + nx, t[1] + ny)])
    if len(corners) >= 3:
        hull = est_mod._convex_hull_2d(corners)
        poly_pts = [_proj((hx, hy, 0.0)) for hx, hy in hull]
        if len(poly_pts) >= 3:
            dr.polygon(poly_pts, fill=(14, 62, 52), outline=(52, 211, 153))

    # Ground-truth pelvis ghost ring (white)
    gt_sx, gt_sy = _proj(gt_pel_isb)
    dr.ellipse((gt_sx - 8, gt_sy - 8, gt_sx + 8, gt_sy + 8), outline=(226, 232, 240), width=1)

    # Skeleton bones (cyan = left/trunk, amber = right)
    edges = [
        ("pelvis", "trunk", (56, 189, 248)),
        ("pelvis", "l_hip", (34, 211, 238)),
        ("l_hip", "l_knee", (34, 211, 238)),
        ("l_knee", "l_ankle", (34, 211, 238)),
        ("l_ankle", "l_heel", (34, 211, 238)),
        ("l_heel", "l_toe", (34, 211, 238)),
        ("pelvis", "r_hip", (251, 146, 60)),
        ("r_hip", "r_knee", (251, 146, 60)),
        ("r_knee", "r_ankle", (251, 146, 60)),
        ("r_ankle", "r_heel", (251, 146, 60)),
        ("r_heel", "r_toe", (251, 146, 60)),
    ]
    for a, b, col in edges:
        if a in lm and b in lm:
            dr.line([_proj(lm[a]), _proj(lm[b])], fill=col, width=3)

    # 7 IMU landmark joints
    imu_nodes = ("pelvis", "l_hip", "r_hip", "l_knee", "r_knee", "l_ankle", "r_ankle")
    for nm in imu_nodes:
        if nm in lm:
            px, py = _proj(lm[nm])
            dr.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(250, 204, 21) if nm == "pelvis" else (241, 245, 249))

    # CoM (gold) vertical plumb line -> floor + XCoM (magenta)
    com_p = est.com_world_pos
    c_sx, c_sy = _proj(com_p)
    cf_sx, cf_sy = _proj((com_p[0], com_p[1], 0.0))
    dr.line([(c_sx, c_sy), (cf_sx, cf_sy)], fill=(250, 204, 21), width=1)
    dr.ellipse((c_sx - 6, c_sy - 6, c_sx + 6, c_sy + 6), fill=(250, 204, 21), outline=(15, 23, 42))

    x_sx, x_sy = _proj((est.xcom_world_xy[0], est.xcom_world_xy[1], 0.0))
    dr.ellipse((x_sx - 5, x_sy - 5, x_sx + 5, x_sy + 5), fill=(232, 121, 249), outline=(15, 23, 42))

    # Legend & live state badges
    dr.rectangle((6, 6, 214, 26), fill=(14, 116, 144))
    dr.text((12, 10), "7-IMU RECONSTRUCTED 3D POSE", fill=(255, 255, 255), font=f_b)
    dr.text((8, 32), f"Anchor: {est.anchor_mode}", fill=(167, 243, 208), font=f_sm)
    dr.text((8, 46), f"State:  {est.motion_state}", fill=(186, 230, 253), font=f_sm)
    dr.text((8, height - 30), "Gold=CoM  Mag=XCoM  Grn=Hull", fill=(203, 213, 225), font=f_sm)
    dr.text((8, height - 16), f"MoS={est.mos_polygon_m*100:+.1f}cm  MTC={skel.swing_foot_clearance_m*100:.1f}cm", fill=(167, 243, 208), font=f_sm)
    return img


def _draw_lines(draw: Any, box: Tuple[int, int, int, int], series: List[Tuple[List[float], Tuple[int, int, int]]], ymin: float, ymax: float, thresh: Optional[float] = None, thresh_col: Tuple[int, int, int] = (245, 158, 11)) -> None:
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


def run_simulation(steps: int = 4500, steady_start_step: int = 960, capture_every: int = 60, max_frames: int = 58) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore
    from PIL import Image, ImageDraw  # type: ignore

    sys.path.insert(0, str(SCRIPT_DIR))
    import render_myosuite_disorders_suite as dis_mod  # noqa: E402

    est_mod = _load_estimator_module()
    bridge = dis_mod._load_bridge(DEFAULT_BRIDGE_DIR)
    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if rc_dir.exists() else None

    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant", visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=rc_arg
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    freq_hz = 0.34
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    r_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_r", "toes_r", "talus_r")}
    l_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_l", "toes_l", "talus_l")}
    j_kr = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "knee_angle_r")

    # 7 physical IMU mounting bodies (Waist 1 + Hip/Thigh L/R 2 + Knee/Shank L/R 2 + Ankle/Foot L/R 2)
    imu_body_names = {
        "waist": "rev61_exo_pelvis",
        "l_hip": "rev61_exo_thigh_l",
        "r_hip": "rev61_exo_thigh_r",
        "l_knee": "rev61_exo_shank_l",
        "r_knee": "rev61_exo_shank_r",
        "l_ankle": "rev61_exo_foot_l",
        "r_ankle": "rev61_exo_foot_r",
    }
    imu_bids = {k: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, bn) for k, bn in imu_body_names.items()}
    # Neutral standing calibration orientations (static sensor-to-segment reference)
    r_neutral: Dict[str, Tuple[Tuple[float, float, float], ...]] = {}
    for k, bid in imu_bids.items():
        rm = data.xmat[bid].reshape(3, 3)
        r_neutral[k] = tuple(tuple(float(rm[i, j]) for j in range(3)) for i in range(3))  # type: ignore[assignment]

    y_start = float(data.xpos[pelvis_id, 1])
    x_start = float(data.xpos[pelvis_id, 0])
    total_mass = float(np.sum(model.body_mass))
    bw_n = total_mass * 9.81
    pitch_rad = math.radians(-6.5)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    anthro = est_mod.SpatialAnthropometry(
        mass_kg=75.0, pelvis_width_m=0.33, thigh_len_m=0.405, shank_len_m=0.400,
        ankle_height_m=0.075, foot_len_m=0.26, foot_width_m=0.10, trunk_len_m=0.52,
    )
    cfg = est_mod.SpatialEstimatorConfig(mag_max_motor_current_a=15.0)
    estimator = est_mod.MultiImuSpatialEstimator(anthro=anthro, cfg=cfg)

    renderer = mujoco.Renderer(model, height=368, width=268)
    cam = mujoco.MjvCamera()
    cam.distance = 2.65
    cam.azimuth = 136.0
    cam.elevation = -8.0

    prev_exo_cmd = {an: 0.0 for an in meta["exo_act_indices"]}
    cf = np.zeros(6, dtype=np.float64)
    # Earth magnetic vector in world ISB frame (50 uT, 54 deg dip downward)
    dip_r = math.radians(54.0)
    mag_world_isb = (50.0 * math.cos(dip_r), 0.0, -50.0 * math.sin(dip_r))

    frames: List[Any] = []
    cap: Dict[str, List[float]] = {
        "t": [], "gt_dist": [], "est_dist": [], "gt_knee": [], "est_knee": [],
        "mos_cm": [], "i_motor": [], "mag_ok": [],
    }
    odom_sq_errs, knee_sq_errs = [], []
    mag_acc, mag_rej = 0, 0
    latest_est = None
    gt_dist_final, est_dist_final = 0.0, 0.0

    # Offset so est odom starts aligned at steady_start_step? No, let it track from t=0!
    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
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
        fz = max(0.0, 0.15 * bw_n + 4500.0 * max(0.0, 0.965 - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pelvis_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pelvis_id, 1] = 0.0
        data.xfrc_applied[pelvis_id, 2] = fz
        data.xfrc_applied[pelvis_id, 3:6] = -2800.0 * err_r - 300.0 * vel[0:3]

        mujoco.mj_step(model, data)

        # Feed REAL 100 Hz 7-IMU fusion loop (every 5th 500 Hz physics step)
        if s % 5 == 0:
            r_grf, l_grf = 0.0, 0.0
            for ci in range(int(data.ncon)):
                con = data.contact[ci]
                g1, g2 = int(con.geom1), int(con.geom2)
                if g1 == floor_id or g2 == floor_id:
                    ob = int(model.geom_bodyid[g2 if g1 == floor_id else g1])
                    if ob in r_fb or ob in l_fb:
                        mujoco.mj_contactForce(model, data, ci, cf)
                        fn = max(0.0, (1.0 if g1 == floor_id else -1.0) * float(cf[0]) * float(con.frame[2]))
                        if ob in r_fb:
                            r_grf += fn
                        else:
                            l_grf += fn

            # Deterministic micro ICM-42688-P orientation noise (~0.12 deg RMS)
            q_7: Dict[str, Any] = {}
            for idx_k, (k, bid) in enumerate(imu_bids.items()):
                rm = data.xmat[bid].reshape(3, 3)
                r_tup = tuple(tuple(float(rm[i, j]) for j in range(3)) for i in range(3))  # type: ignore[assignment]
                r_isb = map_myolegs_rot_to_isb(r_tup, r_neutral[k])
                q_raw = est_mod.rotmat_to_quat(r_isb)
                nr = math.radians(0.12) * math.sin(13.7 * t + idx_k * 1.3)
                np_ = math.radians(0.12) * math.cos(17.3 * t + idx_k * 0.9)
                q_7[k] = est_mod.quat_mul(q_raw, est_mod.quat_from_rpy(nr, np_, 0.0))

            quats_7 = est_mod.build_quats_from_exo_7imu(
                backpack_pelvis=q_7["waist"],
                l_hip_thigh=q_7["l_hip"],
                r_hip_thigh=q_7["r_hip"],
                l_knee_shank=q_7["l_knee"],
                r_knee_shank=q_7["r_knee"],
                l_ankle_foot=q_7["l_ankle"],
                r_ankle_foot=q_7["r_ankle"],
            )

            # Rotate Earth mag field into waist sensor frame
            r_waist_m = est_mod.quat_to_rotmat(q_7["waist"])
            mag_body = _mat3_vec(_mat3_T(r_waist_m), mag_world_isb)
            # Peak phase motor current proxy from real 6-joint actuator torques (triggers BMM350 EMI > 15 A)
            tau_sum = sum(abs(float(data.actuator_force[ix])) for ix in meta["exo_act_indices"].values())
            i_motor_a = tau_sum / (0.135 * 40.0 * 3.2)
            # Realistic magnetic distortion injected whenever motor current surges > 15 A
            if i_motor_a > 15.0:
                mag_body = (mag_body[0] + 18.0, mag_body[1] - 12.0, mag_body[2] + 9.0)

            w_isb = map_myolegs_vec_to_isb((float(vel[0]), float(vel[1]), float(vel[2])))
            sample = est_mod.SpatialImuSample(
                t_s=t,
                quats=quats_7,
                left_in_stance=(l_grf > 35.0),
                right_in_stance=(r_grf > 35.0),
                pelvis_gyro_rad_s=(w_isb[0] + 0.002, w_isb[1] - 0.001, w_isb[2] + 0.003),
                floor_z_m=0.0,
                bmm350_mag_ut=mag_body,
                motor_current_a=i_motor_a,
            )
            latest_est = estimator.update(sample)

            gt_dist = -(float(data.xpos[pelvis_id, 1]) - y_start)
            gt_lat = float(data.xpos[pelvis_id, 0]) - x_start
            gt_pelz = float(data.xpos[pelvis_id, 2])
            gt_dist_final = gt_dist
            est_dist_final = float(latest_est.pelvis_world_pos[0])
            gt_kr = abs(math.degrees(float(data.qpos[model.jnt_qposadr[j_kr]])))
            j_ang = est_mod.extract_anatomical_joint_angles(quats_7)
            est_kr = abs(math.degrees(j_ang["r_knee_flex_rad"]))

            if s >= steady_start_step:
                odom_sq_errs.append((est_dist_final - gt_dist) ** 2)
                knee_sq_errs.append((est_kr - gt_kr) ** 2)
                if "ACCEPTED" in latest_est.mag_gate_status:
                    mag_acc += 1
                else:
                    mag_rej += 1

            if s >= steady_start_step and (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pelvis_id, 1]) - 0.02, 0.86]
                renderer.update_scene(data, camera=cam)
                # Inject ALL 7 glowing RGB IMU coordinate triads onto the physical robot!
                for k, bid in imu_bids.items():
                    rm = data.xmat[bid].reshape(3, 3)
                    pos_b = data.xpos[bid].copy()
                    # Offset waist triad slightly behind backpack shell so it's unmistakable
                    if k == "waist":
                        pos_b = pos_b + rm @ np.array([0.0, 0.25, 0.14])
                    _add_imu_triad(renderer.scene, pos_b, rm, axis_len=0.13 if k == "waist" else 0.105, is_waist=(k == "waist"))
                left_img = Image.fromarray(renderer.render().copy())

                gt_pel_isb = (gt_dist, gt_lat, gt_pelz)
                mid_img = _render_skeleton_panel(latest_est, gt_pel_isb, est_mod, width=268, height=368)

                cap["t"].append(t)
                cap["gt_dist"].append(gt_dist)
                cap["est_dist"].append(est_dist_final)
                cap["gt_knee"].append(gt_kr)
                cap["est_knee"].append(est_kr)
                cap["mos_cm"].append(latest_est.mos_polygon_m * 100.0)
                cap["i_motor"].append(i_motor_a)
                cap["mag_ok"].append(1.0 if "ACCEPTED" in latest_est.mag_gate_status else 0.0)

                # Compose 860x440 dashboard frame
                W, H, HDR = 860, 440, 38
                canvas = Image.new("RGB", (W, H), (11, 17, 32))
                dr = ImageDraw.Draw(canvas)
                f_t = _load_font(12, bold=True)
                f_b = _load_font(10, bold=True)
                f_s = _load_font(10, bold=False)
                dr.text((10, 6), "LIVE 7-IMU (EXO_7IMU_LOGICAL) 3D SPATIAL FRAME ESTIMATION x MuJoCo 3.17.0", fill=(241, 245, 249), font=f_t)
                dr.text((10, 21), f"1.00x REAL-TIME · t={t:.2f} s · Waist(1) + Hip L/R(2) + Knee L/R(2) + Ankle L/R(2) · 100 Hz Fusion", fill=(148, 163, 184), font=f_s)

                canvas.paste(left_img, (0, HDR))
                dr.rectangle((0, HDR, 267, HDR + 367), outline=(250, 204, 21), width=2)
                dr.rectangle((6, HDR + 6, 214, HDR + 26), fill=(161, 98, 7))
                dr.text((12, HDR + 10), "7-IMU RGB TRIADS ON B-Rep CAD", fill=(255, 255, 255), font=f_b)

                canvas.paste(mid_img, (272, HDR))
                dr.rectangle((272, HDR, 539, HDR + 367), outline=(34, 211, 238), width=2)

                PX, PW = 552, 298
                cur = len(cap["t"])
                dr.text((PX, HDR + 4), "WHITE: MuJoCo GT  |  CYAN: 7-IMU EST", fill=(226, 232, 240), font=f_b)

                y1 = HDR + 22
                dr.text((PX, y1), f"1. Forward Odom (m): GT {gt_dist:.2f} vs Est {est_dist_final:.2f}", fill=(203, 213, 225), font=f_s)
                _draw_lines(dr, (PX, y1 + 14, PX + PW, y1 + 80), [(cap["gt_dist"], (241, 245, 249)), (cap["est_dist"], (34, 211, 238))], -0.1, 2.5)

                y2 = y1 + 88
                dr.text((PX, y2), f"2. R-Knee Angle (deg): GT {gt_kr:.1f} vs Est {est_kr:.1f}", fill=(203, 213, 225), font=f_s)
                _draw_lines(dr, (PX, y2 + 14, PX + PW, y2 + 80), [(cap["gt_knee"], (241, 245, 249)), (cap["est_knee"], (34, 211, 238))], 0.0, 82.0)

                y3 = y2 + 88
                dr.text((PX, y3), f"3. Convex-Hull MoS (cm): {latest_est.mos_polygon_m*100:+.1f} cm", fill=(203, 213, 225), font=f_s)
                _draw_lines(dr, (PX, y3 + 14, PX + PW, y3 + 80), [(cap["mos_cm"], (52, 211, 153))], -22.0, 14.0, thresh=0.0, thresh_col=(148, 163, 184))

                y4 = y3 + 88
                g_col = (52, 211, 153) if "ACCEPTED" in latest_est.mag_gate_status else (251, 146, 60)
                dr.text((PX, y4), f"4. BMM350 EMI (|I|={i_motor_a:.1f}A): {latest_est.mag_gate_status}", fill=g_col, font=f_s)
                _draw_lines(dr, (PX, y4 + 14, PX + PW, y4 + 80), [(cap["i_motor"], (251, 146, 60))], 0.0, 32.0, thresh=15.0, thresh_col=(239, 68, 68))

                fy = HDR + 372
                dr.rectangle((0, fy, W, H), fill=(15, 23, 42))
                o_rmse_cm = 100.0 * math.sqrt(sum(odom_sq_errs) / max(len(odom_sq_errs), 1))
                k_rmse_deg = math.sqrt(sum(knee_sq_errs) / max(len(knee_sq_errs), 1))
                dr.text(
                    (10, fy + 8),
                    f"ODOM RMSE: {o_rmse_cm:.1f} cm | KNEE RMSE: {k_rmse_deg:.2f} deg | "
                    f"BMM350 ACCEPT/EMI-BLOCK: {mag_acc}/{mag_rej} | "
                    f"YAW UNC: {math.degrees(latest_est.yaw_uncertainty_rad):.2f} deg",
                    fill=(167, 243, 208), font=f_b,
                )
                frames.append(canvas)

    renderer.close()
    n = len(frames)
    W, H = frames[0].size
    idx4 = [0, n // 3, (2 * n) // 3, n - 1]
    strip = Image.new("RGB", (W * 2, H * 2))
    for k, pos in zip(idx4, [(0, 0), (W, 0), (0, H), (W, H)]):
        strip.paste(frames[k], pos)
    pal = strip.quantize(colors=88, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]

    DEFAULT_OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(DEFAULT_OUT_GIF, save_all=True, append_images=q_frames[1:], duration=120, loop=0, optimize=True, disposal=2)
    sheet = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (W + 12, 0), (0, H + 12), (W + 12, H + 12)]):
        sheet.paste(frames[k], pos)
    sheet.save(DEFAULT_OUT_SHEET, format="PNG")

    odom_rmse_cm = 100.0 * math.sqrt(sum(odom_sq_errs) / max(len(odom_sq_errs), 1))
    knee_rmse_deg = math.sqrt(sum(knee_sq_errs) / max(len(knee_sq_errs), 1))
    report = {
        "imu_preset": "EXO_7IMU_LOGICAL",
        "imu_nodes": list(imu_body_names.keys()),
        "fusion_hz": 100,
        "gt_final_dist_m": round(gt_dist_final, 3),
        "est_final_dist_m": round(est_dist_final, 3),
        "odom_rmse_cm": round(odom_rmse_cm, 2),
        "r_knee_rmse_deg": round(knee_rmse_deg, 2),
        "bmm350_accepted_samples": mag_acc,
        "bmm350_emi_rejected_samples": mag_rej,
        "final_yaw_uncertainty_deg": round(math.degrees(latest_est.yaw_uncertainty_rad) if latest_est else 0.0, 2),
        "gif": {
            "path": DEFAULT_OUT_GIF.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if DEFAULT_OUT_GIF.resolve().is_relative_to(REPO_ROOT.resolve()) else DEFAULT_OUT_GIF.name,
            "sheet_path": DEFAULT_OUT_SHEET.name,
            "frames": n,
            "duration_ms": 120,
            "size_kb": round(DEFAULT_OUT_GIF.stat().st_size / 1024.0, 1),
        },
    }
    DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=4500)
    args = ap.parse_args(argv)
    rep = run_simulation(steps=args.steps)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
