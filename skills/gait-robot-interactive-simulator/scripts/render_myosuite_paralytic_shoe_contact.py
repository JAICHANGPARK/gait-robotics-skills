#!/usr/bin/env python3
"""MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.2 CAD) Paralytic Shoe Foot-Sensor Resilience Sim.

3-Panel 1.00x REAL-TIME comparison (980x440) evaluating foot-contact detection when a weak/paralyzed
patient wears everyday athletic shoes (EVA cushioning + shoe mass + cam-ratchet ladder strap preload)
under 30% BWS inside the exoskeleton:
  1. NO ROBOT (Bare 80-Muscle SCI Baseline)
  2. LEGACY NORMAL SENSOR (AnkleFootTripleFusion paralytic_shoe_mode=False)
  3. PARALYTIC SHOE-AWARE (AnkleFootTripleFusion paralytic_shoe_mode=True + Lifted Auto-Tare
     + Bilateral BWS Load Ratio + EVA-Tolerant ZUPT + Heel-Cup Lift Warning)

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).

Outputs:
  - assets/demo_myosuite_80m_paralytic_shoe_contact.gif (980x440, 1.00x REAL-TIME)
  - assets/myosuite_80m_paralytic_shoe_contact_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_paralytic_shoe_contact_report.json
  - <tempdir>/check_myosuite_paralytic_shoe_contact.png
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
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_paralytic_shoe_contact.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "myosuite_80m_paralytic_shoe_contact_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80m_paralytic_shoe_contact_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_paralytic_shoe_contact.png"

BWS_FRAC = 0.30
SHOE_STRAP_PRELOAD_N = 38.0   # 350-500 g shoe + cam-ratchet ladder strap clamping preload
EVA_SHOCK_DAMPING = 0.70      # 70% vertical heel-strike shock attenuation through EVA midsole
HEEL_LIFT_WIN = (5.50, 7.00)  # In-shoe heel-lift fault window (heel_cup_seated_kpa: 5.2 -> 0.8 kPa)
TRUE_CONTACT_THR_N = 15.0     # Ground-truth floor contact threshold from MuJoCo mj_contactForce


def _load_fusion_module():
    if str(ALGO_DIR) not in sys.path:
        sys.path.insert(0, str(ALGO_DIR))
    import ankle_foot_contact_fusion as afc  # noqa: E402
    return afc


def _extract_foot_floor_forces(
    mujoco: Any,
    model: Any,
    data: Any,
    floor_gid: int,
    r_heel_bodies: set[int],
    r_toe_bodies: set[int],
    l_bodies: set[int],
) -> Tuple[float, float, float]:
    """Return exact vertical ground-reaction forces (r_heel_n, r_toe_n, l_total_n) from MuJoCo contacts."""
    import numpy as np  # type: ignore

    r_heel = 0.0
    r_toe = 0.0
    l_tot = 0.0
    c_force = np.zeros(6, dtype=float)
    for ci in range(int(data.ncon)):
        con = data.contact[ci]
        g1, g2 = int(con.geom1), int(con.geom2)
        if g1 != floor_gid and g2 != floor_gid:
            continue
        other_g = g2 if g1 == floor_gid else g1
        b_id = int(model.geom_bodyid[other_g])
        if b_id not in r_heel_bodies and b_id not in r_toe_bodies and b_id not in l_bodies:
            continue
        mujoco.mj_contactForce(model, data, ci, c_force)
        # Contact frame X-axis is normal (pointing away from geom1 toward geom2);
        # project contact force vector onto world +Z for true vertical GRF.
        frame = con.frame.reshape(3, 3)
        f_world = frame.T @ c_force[:3]
        fz = abs(float(f_world[2]))
        if b_id in r_heel_bodies:
            r_heel += fz
        elif b_id in r_toe_bodies:
            r_toe += fz
        elif b_id in l_bodies:
            l_tot += fz
    return r_heel, r_toe, l_tot


def _run_bare_rollout(
    bridge: Any,
    dis_mod: Any,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (236, 336),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    model, meta = bridge.build_myolegs_rev61_model(
        mode="bare",
        visual_style="xray_cutaway",
        offwidth=960,
        offheight=720,
        realcad_mesh_dir=None,
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    freq_hz = 0.34
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    bw_n = float(np.sum(model.body_mass)) * 9.81
    pitch_rad = math.radians(6.0)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = 2.60
    cam.azimuth = 140.0
    cam.elevation = -8.0

    frames: List[Any] = []
    pelzs: List[float] = []
    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]

        pos = data.xpos[pel_id]
        vel = data.cvel[pel_id]
        rot = data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        fz = max(0.0, 0.12 * bw_n + 4500.0 * max(0.0, 0.72 - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = -420.0 * float(pos[0]) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -950.0 * err_r - 140.0 * vel[0:3]

        mujoco.mj_step(model, data)
        if s >= steady_start_step:
            pelzs.append(float(pos[2]))
            if (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.80]
                renderer.update_scene(data, camera=cam)
                frames.append(renderer.render().copy())
    renderer.close()
    return {
        "frames": frames,
        "summary": {
            "mode": "BARE_SCI",
            "mean_pelvis_z_m": round(sum(pelzs) / max(len(pelzs), 1), 3),
        },
    }


def _run_exo_dual_sensor_rollout(
    bridge: Any,
    dis_mod: Any,
    afc: Any,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (236, 336),
) -> Dict[str, Any]:
    """Run ONE real MyoLegs x Rev 6.2 CAD rollout under 30% BWS and feed the exact same
    raw sensor streams (plus shoe+strap preload, EVA damping & heel-lift window) into
    BOTH Legacy (paralytic_shoe_mode=False) and Paralytic Shoe-Aware (True).
    """
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if rc_dir.exists() else None
    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant",
        visual_style="xray_cutaway",
        offwidth=960,
        offheight=720,
        realcad_mesh_dir=rc_arg,
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    dt = float(model.opt.timestep)
    freq_hz = 0.34
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    floor_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")

    r_cal = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    r_toe = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_r")
    r_exo_ft = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_r")
    l_cal = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_l")
    l_toe = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_l")
    l_exo_ft = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_l")

    r_heel_bodies = {r_cal, r_exo_ft}
    r_toe_bodies = {r_toe}
    l_bodies = {l_cal, l_toe, l_exo_ft}

    j_ank_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "rev61_ankle_pitch_r")
    a_ank_r = meta["exo_act_indices"]["rev61_act_ankle_r"]
    qpos_ank_r = int(model.jnt_qposadr[j_ank_r])
    qvel_ank_r = int(model.jnt_dofadr[j_ank_r])

    total_mass_kg = float(np.sum(model.body_mass))
    # Patient body mass excluding exoskeleton (~55-68 kg clinical band; use actual bare-ish scale clamped)
    patient_mass_kg = min(80.0, max(50.0, total_mass_kg * 0.72))
    geom = afc.FootGeometry(body_mass_kg=patient_mass_kg, foot_len_m=0.265, foot_width_m=0.10)
    fusion_legacy = afc.AnkleFootTripleFusion(geom, paralytic_shoe_mode=False)
    fusion_aware = afc.AnkleFootTripleFusion(geom, paralytic_shoe_mode=True)

    # Pre-walk lifted-shoe Auto-Tare (measures shoe weight + cam-ratchet strap clamping preload)
    per_ch_preload = 0.25 * SHOE_STRAP_PRELOAD_N
    tare_samples = [
        afc.AnkleSensorFrame(
            per_ch_preload, per_ch_preload, per_ch_preload, per_ch_preload,
            0.0, 9.81, 0.0, 0.0, 0.0, 0.0, toe_height_m=0.06,
        )
        for _ in range(12)
    ]
    tare_offsets = fusion_aware.calibrate_lifted_shoe_tare(tare_samples)

    bw_n = total_mass_kg * 9.81
    pitch_rad = math.radians(-6.5)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = 2.60
    cam.azimuth = 140.0
    cam.elevation = -8.0

    prev = {an: 0.0 for an in meta["exo_act_indices"]}
    prev_vz = 0.0
    prev_qd = 0.0
    # Track baseline floor height of toes_r so toe_height_m represents clearance above contact
    min_toe_z = 1e9

    frames_mid: List[Any] = []
    frames_rgt: List[Any] = []
    cap: Dict[str, List[float]] = {
        "t": [], "true_grf": [], "contra_grf": [],
        "leg_p": [], "aw_p": [],
        "leg_contact": [], "aw_contact": [], "true_contact": [],
        "heel_kpa": [], "aw_heel_warn": [],
        "leg_phase": [], "aw_phase": [],
    }
    stats = {
        "leg_correct": 0, "aw_correct": 0, "total": 0,
        "swing_ticks": 0, "leg_false_swing": 0, "aw_false_swing": 0,
        "leg_preswing": 0, "aw_preswing": 0,
        "aw_heel_warn_ticks": 0, "heel_fault_ticks": 0,
        "pelz": [], "leg_phases": set(), "aw_phases": set(),
        "true_grfs": [], "contra_grfs": [],
    }
    kt, gear = 0.12, 16.0
    base_gains = {"hip": (480.0, 40.0, 165.0), "knee": (380.0, 30.0, 130.0), "ankle": (210.0, 18.0, 85.0)}

    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]
        for an, ix in meta["exo_act_indices"].items():
            kind = "hip" if "hip" in an else ("knee" if "knee" in an else "ankle")
            kp0, kd0, fl0 = base_gains[kind]
            model.actuator_gainprm[ix, 0] = kp0
            model.actuator_biasprm[ix, 1] = -kp0
            model.actuator_biasprm[ix, 2] = -kd0
            model.actuator_forcerange[ix, 0] = -fl0
            model.actuator_forcerange[ix, 1] = fl0
            data.ctrl[ix] = prev[an]
            prev[an] = tgts[an]

        pos = data.xpos[pel_id]
        vel = data.cvel[pel_id]
        rot = data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = -0.028 * math.sin(2.0 * math.pi * freq_hz * t)
        # 30% BWS overhead clinical harness unloading
        fz = max(0.0, BWS_FRAC * bw_n + 4200.0 * max(0.0, 0.96 - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -2800.0 * err_r - 300.0 * vel[0:3]

        mujoco.mj_step(model, data)

        # Real MuJoCo vertical GRF on Right (heel vs toe) and Left foot
        r_heel_n, r_toe_n, l_tot_n = _extract_foot_floor_forces(
            mujoco, model, data, floor_gid, r_heel_bodies, r_toe_bodies, l_bodies
        )
        true_grf_r = r_heel_n + r_toe_n
        toe_z = float(data.xpos[r_toe, 2])
        if s >= 200:
            min_toe_z = min(min_toe_z, toe_z)
        toe_clr_m = max(0.0, toe_z - (min_toe_z if min_toe_z < 1e8 else toe_z))

        # Real foot IMU sagittal angular velocity (world X pitch axis for -Y walking) & EVA-damped az
        ft_cvel = data.cvel[r_cal]
        gyro_y = float(ft_cvel[0])
        vz = float(ft_cvel[5])
        raw_az = 9.81 + max(0.0, (vz - prev_vz) / max(dt, 1e-6))
        prev_vz = vz
        damped_az = 9.81 + (1.0 - EVA_SHOCK_DAMPING) * (raw_az - 9.81)

        aq = float(data.qpos[qpos_ank_r])
        aqd = float(data.qvel[qvel_ank_r])
        aqdd = (aqd - prev_qd) / max(dt, 1e-6)
        prev_qd = aqd
        tau_ank_r = float(data.actuator_force[a_ank_r])
        iq = (tau_ank_r + geom.ankle_damping_nms_rad * aqd) / (kt * gear)

        # Inject identical real-world shoe+strap preload bias & in-shoe heel-lift window
        hm = per_ch_preload + 0.50 * r_heel_n
        hl = per_ch_preload + 0.50 * r_heel_n
        tm = per_ch_preload + 0.50 * r_toe_n
        tl = per_ch_preload + 0.50 * r_toe_n
        heel_kpa = 0.80 if (HEEL_LIFT_WIN[0] <= t <= HEEL_LIFT_WIN[1]) else 5.20

        if s >= steady_start_step:
            frame = afc.AnkleSensorFrame(
                hm, hl, tm, tl, gyro_y, damped_az, aq, aqd, max(-20.0, min(20.0, aqdd)),
                iq, kt, gear, toe_clr_m,
                contralateral_grf_n=l_tot_n,
                heel_cup_seated_kpa=heel_kpa,
            )
            res_leg = fusion_legacy.update(frame)
            res_aw = fusion_aware.update(frame)
            gt_contact = true_grf_r > TRUE_CONTACT_THR_N

            stats["total"] += 1
            stats["pelz"].append(float(pos[2]))
            stats["true_grfs"].append(true_grf_r)
            stats["contra_grfs"].append(l_tot_n)
            if res_leg["in_contact"] == gt_contact:
                stats["leg_correct"] += 1
            if res_aw["in_contact"] == gt_contact:
                stats["aw_correct"] += 1
            if not gt_contact:
                stats["swing_ticks"] += 1
                if res_leg["in_contact"]:
                    stats["leg_false_swing"] += 1
                if res_aw["in_contact"]:
                    stats["aw_false_swing"] += 1
            if res_leg["phase"] == "PRE_SWING_TOE_OFF":
                stats["leg_preswing"] += 1
            if res_aw["phase"] == "PRE_SWING_TOE_OFF":
                stats["aw_preswing"] += 1
            if HEEL_LIFT_WIN[0] <= t <= HEEL_LIFT_WIN[1]:
                stats["heel_fault_ticks"] += 1
                if res_aw["in_shoe_heel_lift_warn"]:
                    stats["aw_heel_warn_ticks"] += 1
            stats["leg_phases"].add(res_leg["phase"])
            stats["aw_phases"].add(res_aw["phase"])

            if (s - steady_start_step) % capture_every == 0 and len(frames_mid) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.84]
                renderer.update_scene(data, camera=cam)
                rgb = renderer.render().copy()
                frames_mid.append(rgb)
                frames_rgt.append(rgb)
                cap["t"].append(t)
                cap["true_grf"].append(true_grf_r)
                cap["contra_grf"].append(l_tot_n)
                cap["leg_p"].append(float(res_leg["p_fused"]))
                cap["aw_p"].append(float(res_aw["p_fused"]))
                cap["leg_contact"].append(1.0 if res_leg["in_contact"] else 0.0)
                cap["aw_contact"].append(1.0 if res_aw["in_contact"] else 0.0)
                cap["true_contact"].append(1.0 if gt_contact else 0.0)
                cap["heel_kpa"].append(heel_kpa)
                cap["aw_heel_warn"].append(1.0 if res_aw["in_shoe_heel_lift_warn"] else 0.0)
                cap["leg_phase"].append(res_leg["phase"])
                cap["aw_phase"].append(res_aw["phase"])

    renderer.close()
    n_tot = max(stats["total"], 1)
    n_sw = max(stats["swing_ticks"], 1)
    n_hl = max(stats["heel_fault_ticks"], 1)
    summary_legacy = {
        "mode": "LEGACY_NORMAL_SENSOR",
        "paralytic_shoe_mode": False,
        "contact_accuracy_pct": round(100.0 * stats["leg_correct"] / n_tot, 2),
        "false_swing_stance_pct": round(100.0 * stats["leg_false_swing"] / n_sw, 2),
        "pre_swing_trigger_ticks": stats["leg_preswing"],
        "phases_visited": sorted(stats["leg_phases"]),
        "faulted_sensors": sorted(fusion_legacy.faulted_sensors),
    }
    summary_aware = {
        "mode": "PARALYTIC_SHOE_AWARE",
        "paralytic_shoe_mode": True,
        "tare_offsets_n": [round(x, 2) for x in tare_offsets],
        "contact_accuracy_pct": round(100.0 * stats["aw_correct"] / n_tot, 2),
        "false_swing_stance_pct": round(100.0 * stats["aw_false_swing"] / n_sw, 2),
        "pre_swing_trigger_ticks": stats["aw_preswing"],
        "heel_lift_detect_pct": round(100.0 * stats["aw_heel_warn_ticks"] / n_hl, 1),
        "phases_visited": sorted(stats["aw_phases"]),
        "faulted_sensors": sorted(fusion_aware.faulted_sensors),
    }
    physics_meta = {
        "total_model_mass_kg": round(total_mass_kg, 2),
        "patient_geom_mass_kg": round(patient_mass_kg, 2),
        "bws_frac": BWS_FRAC,
        "shoe_strap_preload_n": SHOE_STRAP_PRELOAD_N,
        "eva_shock_damping": EVA_SHOCK_DAMPING,
        "heel_lift_window_s": list(HEEL_LIFT_WIN),
        "mean_pelvis_z_m": round(sum(stats["pelz"]) / max(len(stats["pelz"]), 1), 3),
        "peak_true_grf_r_n": round(max(stats["true_grfs"] or [0.0]), 1),
        "peak_true_grf_l_n": round(max(stats["contra_grfs"] or [0.0]), 1),
        "swing_ticks": stats["swing_ticks"],
        "total_ticks": stats["total"],
    }
    return {
        "frames_mid": frames_mid,
        "frames_rgt": frames_rgt,
        "cap": cap,
        "physics": physics_meta,
        "legacy": summary_legacy,
        "aware": summary_aware,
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


def _draw_plot(dr: Any, box: Tuple[int, int, int, int], series: List[Tuple[List[float], Tuple[int, int, int]]], ymin: float, ymax: float, thr: Optional[float] = None, thr_col: Tuple[int, int, int] = (239, 68, 68)) -> None:
    x0, y0, x1, y1 = box
    dr.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thr is not None and ymin <= thr <= ymax:
        ty = int(y1 - (thr - ymin) / (ymax - ymin) * (y1 - y0))
        dr.line([(x0 + 2, ty), (x1 - 2, ty)], fill=thr_col, width=1)
    for vals, col in series:
        if len(vals) < 2:
            continue
        pts = [(x0 + 3 + (x1 - x0 - 6) * i / max(1, len(vals) - 1), y1 - 3 - (y1 - y0 - 6) * (max(ymin, min(ymax, v)) - ymin) / (ymax - ymin)) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=2)


def render_dashboard(s_bare: Dict[str, Any], s_leg: Dict[str, Any], s_aw: Dict[str, Any], phys: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    labels = ["1. NO ROBOT\n(Bare SCI)", "2. LEGACY SENSOR\n(No Tare / Fixed BW)", "3. PARALYTIC AWARE\n(Tare + Bilat + Heel)"]
    x = np.arange(3)
    cols = ["#f59e0b", "#ef4444", "#22d3ee"]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles × Rev 6.2 C-Arch) — Paralytic Shoe-On-Robot Foot-Sensor Resilience QA",
        color="#f1f5f9", fontsize=11.8, fontweight="bold", y=0.97,
    )
    panels = [
        (axes[0, 0], "Contact Accuracy vs True MuJoCo GRF (%) — Higher = Better", [0.0, s_leg["contact_accuracy_pct"], s_aw["contact_accuracy_pct"]], 90.0, "%"),
        (axes[0, 1], "False Swing Stance (%) — Lower = Better (Gate ≤ 5%)", [0.0, s_leg["false_swing_stance_pct"], s_aw["false_swing_stance_pct"]], 5.0, "%"),
        (axes[1, 0], "PRE_SWING_TOE_OFF Step Triggers (ticks) — Paralytic Readiness", [0.0, float(s_leg["pre_swing_trigger_ticks"]), float(s_aw["pre_swing_trigger_ticks"])], 10.0, "ticks"),
        (axes[1, 1], "In-Shoe Heel-Lift Fault Detection (%) — Window t=5.5–7.0 s", [0.0, 0.0, float(s_aw["heel_lift_detect_pct"])], 95.0, "%"),
    ]
    for ax, title, vals, thr, unit in panels:
        ax.set_facecolor("#111827")
        bars = ax.bar(x, vals, 0.50, color=cols)
        ymax = max(max(vals) * 1.28, thr * 1.35, 10.0)
        ax.axhline(thr, color="#10b981" if "Lower" not in title else "#ef4444", linestyle="--", linewidth=1.3, label=f"Target ({thr:g} {unit})")
        ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper right")
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + ymax * 0.025, f"{h:.1f}", ha="center", va="bottom", color="#f1f5f9", fontsize=8.4, fontweight="bold")
        ax.set_title(title, color="#e2e8f0", fontsize=10.0, fontweight="bold")
        ax.set_ylim(0, ymax)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color="#cbd5e1", fontsize=8.3)
        ax.tick_params(axis="y", colors="#94a3b8", labelsize=8.3)
        ax.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax.spines.values():
            sp.set_color("#334155")

    fig.text(
        0.5, 0.014,
        f"Real MuJoCo 3.17.0 mj_contactForce · {int(phys['bws_frac']*100)}% BWS · {phys['shoe_strap_preload_n']:.0f} N shoe+cam-ratchet strap preload · {int(phys['eva_shock_damping']*100)}% EVA damping · Bare pelZ={s_bare['mean_pelvis_z_m']:.2f} m vs Exo={phys['mean_pelvis_z_m']:.2f} m",
        ha="center", color="#94a3b8", fontsize=8.1,
    )
    plt.tight_layout(rect=[0.01, 0.032, 0.99, 0.93])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150, facecolor="#0b1120")
    plt.close(fig)
    print(f"[dashboard] Saved {out_png}")


def main(argv: Optional[List[str]] = None) -> int:
    from PIL import Image, ImageDraw

    ap = argparse.ArgumentParser()
    ap.parse_args(argv)
    sys.path.insert(0, str(SCRIPT_DIR))
    import render_myosuite_disorders_suite as dis_mod  # noqa: E402

    afc = _load_fusion_module()
    bridge = dis_mod._load_bridge(DEFAULT_BRIDGE_DIR)

    print("[shoe-sim] Running 1. BARE_SCI...")
    r_bare = _run_bare_rollout(bridge, dis_mod, steps=4500)
    print(f"  -> {r_bare['summary']}")

    print("[shoe-sim] Running 2+3. Dual-sensor Exo rollout (30% BWS + 38 N preload + 70% EVA damping)...")
    r_exo = _run_exo_dual_sensor_rollout(bridge, dis_mod, afc, steps=4500)
    print(f"  -> physics: {r_exo['physics']}")
    print(f"  -> legacy : {r_exo['legacy']}")
    print(f"  -> aware  : {r_exo['aware']}")

    s0 = r_bare["summary"]
    s1 = r_exo["legacy"]
    s2 = r_exo["aware"]
    phys = r_exo["physics"]
    cap = r_exo["cap"]

    n = min(len(r_bare["frames"]), len(r_exo["frames_mid"]), len(r_exo["frames_rgt"]))
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(9, bold=False)
    W, H = 980, 440
    out_frames: List[Any] = []
    grf_ymax = max(max(cap["true_grf"] + cap["contra_grf"] + [200.0]) * 1.15, 400.0)

    for i in range(n):
        c = Image.new("RGB", (W, H), (11, 17, 32))
        dr = ImageDraw.Draw(c)
        t_s = cap["t"][i]
        in_hl = HEEL_LIFT_WIN[0] <= t_s <= HEEL_LIFT_WIN[1]
        win_txt = "IN-SHOE HEEL LIFT FAULT!" if in_hl else "30% BWS + 38N PRELOAD + EVA"
        dr.text((10, 6), "MYOSUITE 80-MUSCLE SHOE FOOT-SENSOR TEST:  1. NO ROBOT   vs   2. LEGACY SENSOR   vs   3. PARALYTIC AWARE", fill=(241, 245, 249), font=f_t)
        dr.text((10, 22), f"1.00x REAL-TIME · t={t_s:.2f} s · [{win_txt}] · Under-Deck 4-Cell + Cam-Ratchet Tare + Heel-Cup Sensor", fill=(252, 211, 77) if in_hl else (148, 163, 184), font=f_s)

        c.paste(Image.fromarray(r_bare["frames"][i]), (0, 40))
        dr.rectangle((0, 40, 235, 375), outline=(245, 158, 11), width=2)
        dr.rectangle((5, 45, 180, 65), fill=(146, 64, 14))
        dr.text((10, 49), "1. NO ROBOT (Bare SCI)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r_exo["frames_mid"][i]), (240, 40))
        leg_err = cap["leg_contact"][i] != cap["true_contact"][i]
        dr.rectangle((240, 40, 475, 375), outline=(239, 68, 68), width=2)
        dr.rectangle((245, 45, 464, 65), fill=(153, 27, 27) if leg_err else (127, 29, 29))
        dr.text((250, 49), f"2. LEGACY: {cap['leg_phase'][i][:12]}" + (" [ERR!]" if leg_err else ""), fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r_exo["frames_rgt"][i]), (480, 40))
        hl_warn = cap["aw_heel_warn"][i] > 0.5
        dr.rectangle((480, 40, 715, 375), outline=(245, 158, 11) if hl_warn else (34, 211, 238), width=2)
        dr.rectangle((485, 45, 708, 65), fill=(180, 83, 9) if hl_warn else (14, 116, 144))
        dr.text((490, 49), "3. HEEL LIFT WARN!" if hl_warn else f"3. AWARE: {cap['aw_phase'][i][:13]}", fill=(255, 255, 255), font=f_b)

        PX, PW = 726, 244
        cur = i + 1
        c1, c2, ct = (239, 68, 68), (34, 211, 238), (16, 185, 129)
        dr.text((PX, 42), "GRN: TRUE | RED: LEGACY | CYN: AWARE", fill=(226, 232, 240), font=f_s)
        dr.text((PX, 60), f"1. MuJoCo GRF (N) R={cap['true_grf'][i]:.0f} L={cap['contra_grf'][i]:.0f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 74, PX + PW, 160), [(cap["true_grf"][:cur], ct), (cap["contra_grf"][:cur], (148, 163, 184))], 0.0, grf_ymax, thr=TRUE_CONTACT_THR_N, thr_col=(245, 158, 11))
        dr.text((PX, 170), f"2. Contact Prob p_fused: L={cap['leg_p'][i]:.2f} A={cap['aw_p'][i]:.2f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 184, PX + PW, 270), [(cap["true_contact"][:cur], ct), (cap["leg_p"][:cur], c1), (cap["aw_p"][:cur], c2)], -0.05, 1.10, thr=0.58)
        dr.text((PX, 280), f"3. Heel-Cup Pressure (kPa) [>=1.5]: {cap['heel_kpa'][i]:.1f}", fill=(252, 211, 77) if hl_warn else (203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 294, PX + PW, 375), [(cap["heel_kpa"][:cur], (245, 158, 11) if hl_warn else c2)], 0.0, 6.5, thr=1.5)

        dr.rectangle((0, 386, W, H), fill=(15, 23, 42))
        dr.text(
            (10, 394),
            f"1. BARE: pelZ {s0['mean_pelvis_z_m']:.2f}m   |   "
            f"2. LEGACY: acc {s1['contact_accuracy_pct']:.1f}% | falseSwing {s1['false_swing_stance_pct']:.1f}% | preSwing {s1['pre_swing_trigger_ticks']} ticks",
            fill=(252, 211, 77), font=f_b,
        )
        dr.text(
            (10, 414),
            f"3. PARALYTIC AWARE (tared): acc {s2['contact_accuracy_pct']:.1f}% | falseSwing {s2['false_swing_stance_pct']:.1f}% | preSwing {s2['pre_swing_trigger_ticks']} | heelWarn {s2['heel_lift_detect_pct']:.0f}%",
            fill=(103, 232, 249), font=f_b,
        )
        out_frames.append(c)

    idx4 = [0, n // 3, (2 * n) // 3, n - 1]
    strip = Image.new("RGB", (W * 2, H * 2))
    for k, pos in zip(idx4, [(0, 0), (W, 0), (0, H), (W, H)]):
        strip.paste(out_frames[k], pos)
    pal = strip.quantize(colors=80, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in out_frames]
    DEFAULT_OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(DEFAULT_OUT_GIF, save_all=True, append_images=q_frames[1:], duration=120, loop=0, optimize=True, disposal=2)
    sheet = Image.new("RGB", (W * 2 + 12, H * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (W + 12, 0), (0, H + 12), (W + 12, H + 12)]):
        sheet.paste(out_frames[k], pos)
    sheet.save(DEFAULT_OUT_SHEET, format="PNG")

    report = {
        "c99_header": "samples/exo-12dof-sci-rehab/software/paralytic_shoe_foot_contact.h",
        "physics": phys,
        "conditions": [s0, s1, s2],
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
    render_dashboard(s0, s1, s2, phys, DEFAULT_OUT_DASH)
    print(f"Saved GIF: {DEFAULT_OUT_GIF} ({report['gif']['size_kb']} KB) | Sheet: {DEFAULT_OUT_SHEET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
