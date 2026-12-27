#!/usr/bin/env python3
"""MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.3 CAD) Foot-Sensor Cable-Snap & Zero-Foot-Sensor Fallback Sim.

3-Panel 1.00x REAL-TIME comparison (980x440) testing real-world ankle-cable failure:
  - t = 4.0..4.5 s: Frayed wire chatter (0 <-> 360 N toggles on every other tick)
  - t >= 4.5 s:     Complete open-circuit cable snap (0 N on all 4 foot load cells!)
  1. NO ROBOT (Bare 80-Muscle SCI Baseline)
  2. FOOT CABLE SNAP (Legacy Fusion — no chatter detector, no upper-leg fallback)
  3. UPPER-LEG SENSORLESS FALLBACK (Chatter detected <50 ms -> seamless switch to
     Hip/Knee torque + bilateral FK foot-height delta-Z + Shank IMU + 0.75x speed scale!)

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).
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
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_foot_sensor_failure_fallback.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "myosuite_80m_foot_sensor_failure_fallback_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80m_foot_sensor_failure_fallback_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_foot_sensor_failure_fallback.png"

CHATTER_START_S = 4.00
SNAP_START_S = 4.50
TRUE_CONTACT_THR_N = 15.0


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
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (236, 336),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    model, meta = bridge.build_myolegs_rev61_model(
        mode="bare", visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=None,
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
        pos, vel, rot = data.xpos[pel_id], data.cvel[pel_id], data.xmat[pel_id].reshape(3, 3)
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
    return {"frames": frames, "summary": {"mode": "BARE_SCI", "mean_pelvis_z_m": round(sum(pelzs) / max(len(pelzs), 1), 3)}}


def _run_exo_failure_rollout(
    bridge: Any,
    dis_mod: Any,
    afc: Any,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (236, 336),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if rc_dir.exists() else None
    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant", visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=rc_arg,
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
    r_tib = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "tibia_r")
    r_exo_ft = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_r")
    l_cal = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_l")
    l_toe = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_l")
    l_exo_ft = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_l")

    r_heel_bodies = {r_cal, r_exo_ft}
    r_toe_bodies = {r_toe}
    l_bodies = {l_cal, l_toe, l_exo_ft}

    j_ank_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "rev61_ankle_pitch_r")
    a_hip_r = meta["exo_act_indices"]["rev61_act_hip_r"]
    a_kne_r = meta["exo_act_indices"]["rev61_act_knee_r"]
    a_ank_r = meta["exo_act_indices"]["rev61_act_ankle_r"]
    qp_a, qv_a = int(model.jnt_qposadr[j_ank_r]), int(model.jnt_dofadr[j_ank_r])

    total_mass_kg = float(np.sum(model.body_mass))
    patient_mass_kg = min(80.0, max(50.0, total_mass_kg * 0.72))
    geom = afc.FootGeometry(body_mass_kg=patient_mass_kg, foot_len_m=0.265, foot_width_m=0.10)
    fusion_leg = afc.AnkleFootTripleFusion(geom, paralytic_shoe_mode=False)
    fusion_fb = afc.AnkleFootTripleFusion(geom, paralytic_shoe_mode=True)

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
    min_toe_z = 1e9
    kt, gear = 0.12, 16.0
    base_gains = {"hip": (480.0, 40.0, 165.0), "knee": (380.0, 30.0, 130.0), "ankle": (210.0, 18.0, 85.0)}

    frames_mid: List[Any] = []
    frames_rgt: List[Any] = []
    cap: Dict[str, List[Any]] = {
        "t": [], "raw_foot_grf": [], "true_grf": [],
        "leg_p": [], "fb_p": [], "true_c": [],
        "leg_c": [], "fb_c": [], "fb_active": [], "spd_sc": [], "fk_dz_mm": [],
    }
    post_tot = 0
    leg_post_ok = 0
    fb_post_ok = 0
    fb_detect_s: Optional[float] = None
    pelzs: List[float] = []
    chatter_toggle = 0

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

        pos, vel, rot = data.xpos[pel_id], data.cvel[pel_id], data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = -0.028 * math.sin(2.0 * math.pi * freq_hz * t)
        fz = max(0.0, 0.25 * bw_n + 4200.0 * max(0.0, 0.96 - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -2800.0 * err_r - 300.0 * vel[0:3]

        mujoco.mj_step(model, data)

        r_heel_n, r_toe_n, l_tot_n = _extract_foot_floor_forces(
            mujoco, model, data, floor_gid, r_heel_bodies, r_toe_bodies, l_bodies
        )
        true_grf_r = r_heel_n + r_toe_n
        gt_contact = true_grf_r > TRUE_CONTACT_THR_N
        toe_z = float(data.xpos[r_toe, 2])
        if s >= 200:
            min_toe_z = min(min_toe_z, toe_z)
        toe_clr_m = max(0.0, toe_z - (min_toe_z if min_toe_z < 1e8 else toe_z))
        # Real above-ankle bilateral FK foot-height difference (R relative to L)
        fk_delta_z_m = max(0.0, float(data.xpos[r_toe, 2]) - float(data.xpos[l_toe, 2]))

        # Inject frayed wire chatter (t=4.0..4.5 s) then complete open-circuit snap (t>=4.5 s)
        if CHATTER_START_S <= t < SNAP_START_S:
            chatter_toggle += 1
            if chatter_toggle % 2 == 0:
                rh_in, rt_in = 180.0, 180.0
            else:
                rh_in, rt_in = 0.0, 0.0
        elif t >= SNAP_START_S:
            rh_in, rt_in = 0.0, 0.0
        else:
            rh_in, rt_in = r_heel_n, r_toe_n

        ft_cvel = data.cvel[r_cal]
        gyro_y = float(ft_cvel[0])
        sh_gy = float(data.cvel[r_tib][0])
        vz = float(ft_cvel[5])
        az = 9.81 + max(0.0, (vz - prev_vz) / max(dt, 1e-6))
        prev_vz = vz
        aq = float(data.qpos[qpos_a]) if "qpos_a" in locals() else float(data.qpos[qp_a])
        aqd = float(data.qvel[qv_a])
        aqdd = max(-20.0, min(20.0, (aqd - prev_qd) / max(dt, 1e-6)))
        prev_qd = aqd
        tau_hip_r = float(data.actuator_force[a_hip_r])
        tau_kne_r = float(data.actuator_force[a_kne_r])
        tau_ank_r = float(data.actuator_force[a_ank_r])
        iq = (tau_ank_r + geom.ankle_damping_nms_rad * aqd) / (kt * gear)

        if s >= steady_start_step:
            pelzs.append(float(pos[2]))
            fr = afc.AnkleSensorFrame(
                0.5 * rh_in, 0.5 * rh_in, 0.5 * rt_in, 0.5 * rt_in,
                gyro_y, az, aq, aqd, aqdd, iq, kt, gear, toe_clr_m,
                contralateral_grf_n=l_tot_n,
                heel_cup_seated_kpa=5.0 if t < SNAP_START_S else 0.0,
                hip_torque_nm=tau_hip_r,
                knee_torque_nm=tau_kne_r,
                shank_gyro_y_rad_s=sh_gy,
                fk_foot_delta_z_m=fk_delta_z_m,
                foot_sensor_disabled=False,
            )
            r_leg = fusion_leg.update(fr)
            r_fb = fusion_fb.update(fr)
            if fb_detect_s is None and t >= CHATTER_START_S and r_fb["fsr_chatter_fault"]:
                fb_detect_s = t
            if t >= CHATTER_START_S:
                post_tot += 1
                if r_leg["in_contact"] == gt_contact:
                    leg_post_ok += 1
                if r_fb["in_contact"] == gt_contact:
                    fb_post_ok += 1

            if (s - steady_start_step) % capture_every == 0 and len(frames_mid) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.84]
                renderer.update_scene(data, camera=cam)
                rgb = renderer.render().copy()
                frames_mid.append(rgb)
                frames_rgt.append(rgb)
                cap["t"].append(t)
                cap["raw_foot_grf"].append(rh_in + rt_in)
                cap["true_grf"].append(true_grf_r)
                cap["leg_p"].append(float(r_leg["p_fused"]))
                cap["fb_p"].append(float(r_fb["p_fused"]))
                cap["true_c"].append(1.0 if gt_contact else 0.0)
                cap["leg_c"].append(1.0 if r_leg["in_contact"] else 0.0)
                cap["fb_c"].append(1.0 if r_fb["in_contact"] else 0.0)
                cap["fb_active"].append(1.0 if r_fb["sensorless_fallback_active"] else 0.0)
                cap["spd_sc"].append(float(r_fb["recommended_speed_scale"]))
                cap["fk_dz_mm"].append(fk_delta_z_m * 1000.0)

    renderer.close()
    n_p = max(post_tot, 1)
    det_ms = round((fb_detect_s - CHATTER_START_S) * 1000.0, 1) if fb_detect_s is not None else None
    return {
        "frames_mid": frames_mid,
        "frames_rgt": frames_rgt,
        "cap": cap,
        "physics": {
            "total_model_mass_kg": round(total_mass_kg, 2),
            "mean_pelvis_z_m": round(sum(pelzs) / max(len(pelzs), 1), 3),
            "chatter_start_s": CHATTER_START_S,
            "snap_start_s": SNAP_START_S,
            "post_fault_ticks": post_tot,
        },
        "legacy": {
            "mode": "LEGACY_NO_FALLBACK",
            "post_fault_accuracy_pct": round(100.0 * leg_post_ok / n_p, 2),
            "chatter_detected": False,
            "recommended_speed_scale": 1.0,
        },
        "fallback": {
            "mode": "UPPER_LEG_SENSORLESS_FALLBACK",
            "post_fault_accuracy_pct": round(100.0 * fb_post_ok / n_p, 2),
            "chatter_detected": bool(fusion_fb.fsr_chatter_fault),
            "detect_latency_ms": det_ms,
            "recommended_speed_scale": 0.75 if fusion_fb.fsr_chatter_fault else 1.0,
            "faulted_sensors": sorted(fusion_fb.faulted_sensors),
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


def render_dashboard(s_bare: Dict[str, Any], s_leg: Dict[str, Any], s_fb: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    labels = ["1. NO ROBOT\n(Bare SCI)", "2. LEGACY SENSOR\n(No Fallback)", "3. UPPER-LEG FB\n(Zero-Foot-Sensor)"]
    x = np.arange(3)
    cols = ["#f59e0b", "#ef4444", "#22d3ee"]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles × Rev 6.3 CAD) — Foot-Cable Chatter (t=4.0 s) & Complete Snap (t=4.5 s) Survival QA",
        color="#f1f5f9", fontsize=11.6, fontweight="bold", y=0.97,
    )
    panels = [
        (axes[0, 0], "Post-Fault Contact Accuracy (%) — Gate ≥ 85%", [0.0, s_leg["post_fault_accuracy_pct"], s_fb["post_fault_accuracy_pct"]], 85.0, "%"),
        (axes[0, 1], "Chatter Detection Latency (ms) — Target ≤ 50 ms", [0.0, 0.0, float(s_fb["detect_latency_ms"] or 0.0)], 50.0, "ms"),
        (axes[1, 0], "Recommended Safe Speed Scale (×)", [0.0, s_leg["recommended_speed_scale"], s_fb["recommended_speed_scale"]], 0.75, "×"),
        (axes[1, 1], "Chatter Fault Caught? (0=Blind, 1=Caught)", [0.0, 0.0, 1.0 if s_fb["chatter_detected"] else 0.0], 1.0, "flag"),
    ]
    for ax, title, vals, thr, unit in panels:
        ax.set_facecolor("#111827")
        bars = ax.bar(x, vals, 0.50, color=cols)
        ymax = max(max(vals) * 1.32, thr * 1.35, 1.2)
        ax.axhline(thr, color="#10b981", linestyle="--", linewidth=1.3, label=f"Target ({thr:g} {unit})")
        ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper right")
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + ymax * 0.025, f"{h:.2f}" if ymax < 2 else f"{h:.1f}", ha="center", va="bottom", color="#f1f5f9", fontsize=8.4, fontweight="bold")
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
        f"Real MuJoCo 3.17.0 mj_contactForce · Bare pelZ={s_bare['mean_pelvis_z_m']:.2f} m · Chatter {CHATTER_START_S:.1f}s -> 0 N Snap {SNAP_START_S:.1f}s · Detected in {s_fb['detect_latency_ms']} ms -> Upper-Leg Fallback (Hip/Knee+FK+Shank IMU)",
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

    print("[snap-sim] Running 1. BARE_SCI...")
    r_bare = _run_bare_rollout(bridge, steps=4500)
    print(f"  -> {r_bare['summary']}")

    print("[snap-sim] Running 2+3. Foot cable chatter & open-circuit snap rollout...")
    r_exo = _run_exo_failure_rollout(bridge, dis_mod, afc, steps=4500)
    print(f"  -> physics : {r_exo['physics']}")
    print(f"  -> legacy  : {r_exo['legacy']}")
    print(f"  -> fallback: {r_exo['fallback']}")

    s0, s1, s2 = r_bare["summary"], r_exo["legacy"], r_exo["fallback"]
    cap = r_exo["cap"]
    n = min(len(r_bare["frames"]), len(r_exo["frames_mid"]), len(r_exo["frames_rgt"]))
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(9, bold=False)
    W, H = 980, 440
    out_frames: List[Any] = []
    grf_ymax = max(max(cap["true_grf"] + [400.0]) * 1.15, 500.0)

    for i in range(n):
        c = Image.new("RGB", (W, H), (11, 17, 32))
        dr = ImageDraw.Draw(c)
        t_s = cap["t"][i]
        phase_txt = "0 N CABLE SNAP!" if t_s >= SNAP_START_S else ("WIRE CHATTER!" if t_s >= CHATTER_START_S else "NORMAL FOOT SENSOR")
        dr.text((10, 6), "MYOSUITE 80-MUSCLE FOOT-CABLE SNAP SURVIVAL:  1. NO ROBOT   vs   2. NO FALLBACK   vs   3. UPPER-LEG SENSORLESS", fill=(241, 245, 249), font=f_t)
        dr.text((10, 22), f"1.00x REAL-TIME · t={t_s:.2f} s · [{phase_txt}] · Hip/Knee Torque + FK Delta-Z + Shank IMU Fallback", fill=(252, 211, 77) if t_s >= CHATTER_START_S else (148, 163, 184), font=f_s)

        c.paste(Image.fromarray(r_bare["frames"][i]), (0, 40))
        dr.rectangle((0, 40, 235, 375), outline=(245, 158, 11), width=2)
        dr.rectangle((5, 45, 180, 65), fill=(146, 64, 14))
        dr.text((10, 49), "1. NO ROBOT (Bare SCI)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r_exo["frames_mid"][i]), (240, 40))
        leg_err = cap["leg_c"][i] != cap["true_c"][i]
        dr.rectangle((240, 40, 475, 375), outline=(239, 68, 68), width=2)
        dr.rectangle((245, 45, 464, 65), fill=(153, 27, 27) if leg_err else (127, 29, 29))
        dr.text((250, 49), "2. LEGACY: FAULT BLIND!" if t_s >= CHATTER_START_S else "2. LEGACY: NORMAL", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r_exo["frames_rgt"][i]), (480, 40))
        fb_on = cap["fb_active"][i] > 0.5
        dr.rectangle((480, 40, 715, 375), outline=(245, 158, 11) if fb_on else (34, 211, 238), width=2)
        dr.rectangle((485, 45, 708, 65), fill=(180, 83, 9) if fb_on else (14, 116, 144))
        dr.text((490, 49), "3. FALLBACK 0.75x ACTIVE" if fb_on else "3. FOOT + TRIPLE OK", fill=(255, 255, 255), font=f_b)

        PX, PW = 726, 244
        cur = i + 1
        ct, c1, c2 = (16, 185, 129), (239, 68, 68), (34, 211, 238)
        dr.text((PX, 42), "GRN: TRUE | RED: LEGACY | CYN: UPPER-LEG", fill=(226, 232, 240), font=f_s)
        dr.text((PX, 60), f"1. Foot Wire GRF (N)={cap['raw_foot_grf'][i]:.0f} (True={cap['true_grf'][i]:.0f})", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 74, PX + PW, 160), [(cap["true_grf"][:cur], ct), (cap["raw_foot_grf"][:cur], c1)], 0.0, grf_ymax, thr=TRUE_CONTACT_THR_N, thr_col=(245, 158, 11))
        dr.text((PX, 170), f"2. Contact Prob: Leg={cap['leg_p'][i]:.2f} | FB={cap['fb_p'][i]:.2f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 184, PX + PW, 270), [(cap["true_c"][:cur], ct), (cap["leg_p"][:cur], c1), (cap["fb_p"][:cur], c2)], -0.05, 1.10, thr=0.56)
        dr.text((PX, 280), f"3. FK Foot Delta-Z (mm): {cap['fk_dz_mm'][i]:.1f} mm", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 294, PX + PW, 375), [(cap["fk_dz_mm"][:cur], c2)], 0.0, max(max(cap["fk_dz_mm"] + [60.0]) * 1.15, 80.0), thr=12.0, thr_col=(245, 158, 11))

        dr.rectangle((0, 386, W, H), fill=(15, 23, 42))
        dr.text(
            (10, 394),
            f"1. BARE: pelZ {s0['mean_pelvis_z_m']:.2f}m   |   "
            f"2. LEGACY (post-fault): acc {s1['post_fault_accuracy_pct']:.1f}% | chatterBlind | spd 1.00x",
            fill=(252, 211, 77), font=f_b,
        )
        dr.text(
            (10, 414),
            f"3. UPPER-LEG FB (detected {s2['detect_latency_ms']:.0f}ms): post-fault acc {s2['post_fault_accuracy_pct']:.1f}% | 0 N foot signal | spd {s2['recommended_speed_scale']:.2f}x",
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
        "physics": r_exo["physics"],
        "conditions": [s0, s1, s2],
        "gif": {"path": DEFAULT_OUT_GIF.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if DEFAULT_OUT_GIF.resolve().is_relative_to(REPO_ROOT.resolve()) else DEFAULT_OUT_GIF.name, "sheet_path": DEFAULT_OUT_SHEET.name, "frames": n, "duration_ms": 120, "size_kb": round(DEFAULT_OUT_GIF.stat().st_size / 1024.0, 1)},
    }
    DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    render_dashboard(s0, s1, s2, DEFAULT_OUT_DASH)
    print(f"Saved GIF: {DEFAULT_OUT_GIF} ({report['gif']['size_kb']} KB) | Sheet: {DEFAULT_OUT_SHEET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
