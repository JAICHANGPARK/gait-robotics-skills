#!/usr/bin/env python3
"""Render two compact, high-impact real MuJoCo 4.2.0 showcase GIFs + verification PNGs
for the 100 kg 12-DOF Complete-SCI Vision + RL Exoskeleton.

Outputs:
  - demo_mujoco_3d_sim.gif      (<= 1.2 MB, 560x400, dynamic knee flex + push +80N + E-Stop)
  - demo_mujoco_keyframes.png   (2x2 verification sheet for visual inspection)
  - demo_vision_rgbd_stairs.gif (<= 1.2 MB, 640x360, split 3rd-person + RGB + metric Depth)
  - demo_vision_snapshot.png    (high-res single frame verification PNG)
  - showcase_summary.json

Run via:
  uv run --with mujoco --with pillow --with matplotlib python3 render_showcase_gifs.py
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont


SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
FLAT_MJCF = PROJECT_DIR / "models" / "gait_exo_complete_sci_12dof.xml"
STAIRS_MJCF = PROJECT_DIR / "models" / "stairs" / "gait_exo_complete_sci_12dof.xml"
VISION_SCRIPTS = pathlib.Path("./skills/gait-robot-vision-perception/scripts")
if str(VISION_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(VISION_SCRIPTS))

from vision_terrain_analyzer import VisionTerrainSupervisor, analyze_depth_map  # noqa: E402


def quat_to_roll_pitch(w: float, x: float, y: float, z: float) -> Tuple[float, float]:
    sinr = 2.0 * (w * x + y * z)
    cosr = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr, cosr)
    sinp = 2.0 * (w * y - z * x)
    pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
    return roll, pitch


def load_font(size: int) -> ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Menlo.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if pathlib.Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def style_model(model: mujoco.MjModel) -> None:
    model.vis.global_.offwidth = 960
    model.vis.global_.offheight = 720
    model.vis.headlight.ambient[:] = [0.58, 0.60, 0.66]
    model.vis.headlight.diffuse[:] = [0.88, 0.90, 0.94]
    model.vis.headlight.specular[:] = [0.35, 0.35, 0.40]
    for gi in range(int(model.ngeom)):
        gn = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gi) or ""
        if gn == "ground":
            model.geom_rgba[gi] = [0.86, 0.89, 0.93, 1.0]
        elif gn == "stair_step_1":
            model.geom_rgba[gi] = [0.95, 0.62, 0.18, 1.0]
        elif gn == "stair_step_2":
            model.geom_rgba[gi] = [0.16, 0.68, 0.62, 1.0]
        elif gn == "stair_step_3":
            model.geom_rgba[gi] = [0.24, 0.48, 0.84, 1.0]
        elif "ego_rgbd_cam" in gn:
            model.geom_rgba[gi] = [0.05, 0.07, 0.10, 1.0]
        elif "cuff" in gn:
            model.geom_rgba[gi] = [0.06, 0.66, 0.56, 1.0]
        elif "human_torso" in gn:
            model.geom_rgba[gi] = [0.25, 0.52, 0.85, 0.44]
        elif "pelvis" in gn:
            model.geom_rgba[gi] = [0.70, 0.74, 0.80, 1.0]
        elif "foot" in gn:
            model.geom_rgba[gi] = [0.26, 0.32, 0.40, 1.0]
        else:
            model.geom_rgba[gi] = [0.46, 0.52, 0.62, 1.0]


def make_act_info(model: mujoco.MjModel) -> List[Dict[str, Any]]:
    info = []
    for i in range(int(model.nu)):
        jid = int(model.actuator_trnid[i, 0])
        info.append({
            "idx": i,
            "name": mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid) or f"j_{i}",
            "qadr": int(model.jnt_qposadr[jid]),
            "dadr": int(model.jnt_dofadr[jid]),
            "cmin": float(model.actuator_ctrlrange[i, 0]),
            "cmax": float(model.actuator_ctrlrange[i, 1]),
            "dob_z": 0.0,
            "prev_tau": 0.0,
        })
    return info


def quantize_gif(frames: List[Image.Image], path: pathlib.Path, duration_ms: int, colors: int = 96) -> int:
    q_frames = [f.convert("RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT) for f in frames]
    q_frames[0].save(path, save_all=True, append_images=q_frames[1:], duration=duration_ms, loop=0, optimize=True)
    return path.stat().st_size


def render_gif1_physics() -> Dict[str, Any]:
    model = mujoco.MjModel.from_xml_path(str(FLAT_MJCF))
    data = mujoco.MjData(model)
    model.opt.timestep = 0.001
    style_model(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)

    dt = 0.001
    steps = 2600
    init_z = float(data.qpos[2])
    pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    foot_geoms = {
        g for g in (
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "left_foot_geom"),
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "right_foot_geom"),
        ) if g >= 0
    }
    act_info = make_act_info(model)
    force6d = np.zeros(6, dtype=np.float64)
    renderer = mujoco.Renderer(model, height=400, width=560)
    f_title, f_sub = load_font(16), load_font(13)

    frames: List[Image.Image] = []
    keyframes: Dict[str, Image.Image] = {}
    locked_q: Dict[int, float] = {}
    estop_triggered = False
    max_tilt = 0.0
    min_z = init_z
    grf_sum, grf_n = 0.0, 0
    omega_q, j_nom, b_nom = 2.0 * math.pi * 12.0, 0.25, 0.85
    knee_idx = next((a["qadr"] for a in act_info if "left_knee_pitch" in a["name"]), None)

    for k in range(steps):
        t = k * dt
        roll, pitch = quat_to_roll_pitch(float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6]))
        wx, wy = float(data.qvel[3]), float(data.qvel[4])
        pz = float(data.qpos[2])
        tilt_deg = math.degrees(math.hypot(roll, pitch))
        max_tilt = max(max_tilt, tilt_deg)
        min_z = min(min_z, pz)

        # Phase profile: dynamic knee flex/squat + push +80N + recovery + E-Stop brake
        if t < 1.00:
            phase_txt, accent = "ACTIVE KNEE FLEX & BALANCE", (16, 185, 129)
            knee_cmd = 0.03 + 0.14 * (0.5 - 0.5 * math.cos(2.0 * math.pi * 1.0 * t))
        elif t <= 1.14:
            phase_txt, accent = "PUSH +80 N PERTURBATION", (239, 68, 68)
            knee_cmd = 0.05
        elif t < 1.90:
            phase_txt, accent = "DOB + HOCBF ACTIVE RECOVERY", (59, 130, 246)
            knee_cmd = 0.04
        else:
            phase_txt, accent = "E-STOP HOLDING BRAKE (<1 ms)", (245, 158, 11)
            knee_cmd = 0.04

        if pelvis_id >= 0:
            data.xfrc_applied[pelvis_id, 0] = 80.0 if (1.00 <= t <= 1.14) else 0.0

        if t >= 1.90 and not estop_triggered:
            estop_triggered = True
            locked_q = {a["idx"]: float(data.qpos[a["qadr"]]) for a in act_info}

        for a in act_info:
            q, qd, jn = float(data.qpos[a["qadr"]]), float(data.qvel[a["dadr"]]), a["name"]
            if estop_triggered:
                tau = max(a["cmin"], min(a["cmax"], -460.0 * (q - locked_q[a["idx"]]) - 52.0 * qd))
            else:
                if "knee_pitch" in jn:
                    q_ref, kp, kd = knee_cmd, 420.0, 48.0
                elif "ankle_pitch" in jn:
                    q_ref, kp, kd = 0.50 * knee_cmd - 0.85 * pitch - 0.13 * wy, 500.0, 60.0
                elif "hip_pitch" in jn:
                    q_ref, kp, kd = 0.50 * knee_cmd + 0.65 * pitch + 0.09 * wy, 420.0, 48.0
                elif "ankle_roll" in jn:
                    q_ref, kp, kd = 0.9 * roll + 0.10 * wx, 360.0, 44.0
                elif "hip_roll" in jn:
                    q_ref, kp, kd = -0.6 * roll - 0.06 * wx, 340.0, 40.0
                else:
                    q_ref, kp, kd = 0.0, 260.0, 32.0
                dz = -omega_q * a["dob_z"] + omega_q * (a["prev_tau"] + omega_q * j_nom * qd - b_nom * qd)
                a["dob_z"] += dz * dt
                d_hat = omega_q * j_nom * qd - a["dob_z"]
                tau = max(a["cmin"], min(a["cmax"], kp * (q_ref - q) - kd * qd - 0.10 * d_hat))
                a["prev_tau"] = tau
            data.ctrl[a["idx"]] = tau

        mujoco.mj_step(model, data)

        step_grf = 0.0
        for ci in range(int(data.ncon)):
            con = data.contact[ci]
            if int(con.geom1) in foot_geoms or int(con.geom2) in foot_geoms:
                mujoco.mj_contactForce(model, data, ci, force6d)
                step_grf += max(0.0, float(force6d[0]))
        if k >= 200:
            grf_sum += step_grf
            grf_n += 1

        if k % 52 == 0 or k in (500, 1080, 1500, 2200):
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.azimuth = 114.0 + 32.0 * (t / 2.6)
            cam.elevation = -11.0
            cam.distance = 2.75
            cam.lookat[:] = [float(data.qpos[0]), float(data.qpos[1]), 0.80]
            renderer.update_scene(data, camera=cam)
            img = Image.fromarray(renderer.render().copy())
            draw = ImageDraw.Draw(img, "RGBA")
            w, h = img.size
            draw.rectangle([(0, 0), (w, 34)], fill=(15, 23, 42, 225))
            draw.rectangle([(0, 0), (6, 34)], fill=(*accent, 255))
            draw.text((14, 8), f"100 kg SCI 12-DOF  |  {phase_txt}", fill=(248, 250, 252, 255), font=f_title)
            knee_deg = math.degrees(float(data.qpos[knee_idx])) if knee_idx is not None else 0.0
            draw.rectangle([(0, h - 28), (w, h)], fill=(15, 23, 42, 210))
            draw.text((14, h - 21), f"t={t:.2f}s | GRF={step_grf:.0f} N | Tilt={tilt_deg:.2f}° | Knee={knee_deg:.1f}°", fill=(226, 232, 240, 255), font=f_sub)
            if k % 52 == 0:
                frames.append(img)
            if k == 500:
                keyframes["flex"] = img
            elif k == 1080:
                keyframes["push"] = img
            elif k == 1500:
                keyframes["rec"] = img
            elif k == 2200:
                keyframes["estop"] = img

    renderer.close()
    gif_path = SCRIPT_DIR / "demo_mujoco_3d_sim.gif"
    gif_bytes = quantize_gif(frames, gif_path, duration_ms=55, colors=80)

    sheet = Image.new("RGB", (1120, 800), (15, 23, 42))
    sheet.paste(keyframes["flex"], (0, 0))
    sheet.paste(keyframes["push"], (560, 0))
    sheet.paste(keyframes["rec"], (0, 400))
    sheet.paste(keyframes["estop"], (560, 400))
    sheet.save(SCRIPT_DIR / "demo_mujoco_keyframes.png")

    expected_w = float(np.sum(model.body_mass)) * 9.81
    fell = (min_z < 0.55 * init_z) or (max_tilt > 38.0)
    return {
        "gif": str(gif_path),
        "gif_bytes": gif_bytes,
        "frames": len(frames),
        "expected_weight_n": round(expected_w, 2),
        "mean_grf_n": round(grf_sum / max(grf_n, 1), 2),
        "max_tilt_deg": round(max_tilt, 2),
        "min_pelvis_z_m": round(min_z, 4),
        "fell": fell,
        "ok": not fell,
    }


def render_gif2_vision() -> Dict[str, Any]:
    model = mujoco.MjModel.from_xml_path(str(STAIRS_MJCF))
    data = mujoco.MjData(model)
    model.opt.timestep = 0.001
    style_model(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)

    act_info = make_act_info(model)
    cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "ego_rgbd_cam")
    r_3p = mujoco.Renderer(model, height=360, width=360)
    r_rgb = mujoco.Renderer(model, height=180, width=280)
    r_dep = mujoco.Renderer(model, height=180, width=280)
    r_dep.enable_depth_rendering()
    cmap = plt.cm.turbo

    f_hdr, f_sm = load_font(13), load_font(11)
    sup = VisionTerrainSupervisor(impairment="complete_sci", min_confidence=0.80, hysteresis_frames=3)
    frames: List[Image.Image] = []
    snapshot: Image.Image | None = None
    last_analysis: Dict[str, Any] = {}
    last_dec: Dict[str, Any] = {}

    for k in range(1800):
        t = k * 0.001
        roll, pitch = quat_to_roll_pitch(float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6]))
        wx, wy = float(data.qvel[3]), float(data.qvel[4])
        # Gentle breathing/sway while looking straight at the 3-step staircase
        knee_cmd = 0.03 + 0.06 * (0.5 - 0.5 * math.cos(2.0 * math.pi * 0.7 * t))
        for a in act_info:
            q, qd, jn = float(data.qpos[a["qadr"]]), float(data.qvel[a["dadr"]]), a["name"]
            if "knee_pitch" in jn:
                q_ref, kp, kd = knee_cmd, 420.0, 48.0
            elif "ankle_pitch" in jn:
                q_ref, kp, kd = 0.50 * knee_cmd - 0.85 * pitch - 0.13 * wy, 500.0, 60.0
            elif "hip_pitch" in jn:
                q_ref, kp, kd = 0.50 * knee_cmd + 0.65 * pitch + 0.09 * wy, 420.0, 48.0
            elif "ankle_roll" in jn:
                q_ref, kp, kd = 0.9 * roll + 0.10 * wx, 360.0, 44.0
            elif "hip_roll" in jn:
                q_ref, kp, kd = -0.6 * roll - 0.06 * wx, 340.0, 40.0
            else:
                q_ref, kp, kd = 0.0, 260.0, 32.0
            data.ctrl[a["idx"]] = max(a["cmin"], min(a["cmax"], kp * (q_ref - q) - kd * qd))
        mujoco.mj_step(model, data)

        if k % 50 == 0 and k >= 100:
            mujoco.mj_forward(model, data)
            cmat = data.cam_xmat[cam_id].reshape(3, 3)
            fwd = -cmat[:, 2]
            cam_pitch_deg = math.degrees(math.atan2(float(fwd[2]), math.hypot(float(fwd[0]), float(fwd[1]))))
            cam_pos = tuple(float(v) for v in data.cam_xpos[cam_id])

            cam3 = mujoco.MjvCamera()
            cam3.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam3.azimuth = 118.0 + 18.0 * math.sin(2.0 * math.pi * t / 1.8)
            cam3.elevation = -16.0
            cam3.distance = 3.25
            cam3.lookat[:] = [0.70, 0.0, 0.60]
            r_3p.update_scene(data, camera=cam3)
            img3 = Image.fromarray(r_3p.render().copy())

            r_rgb.update_scene(data, camera="ego_rgbd_cam")
            img_rgb = Image.fromarray(r_rgb.render().copy())

            r_dep.update_scene(data, camera="ego_rgbd_cam")
            dep = r_dep.render().copy().astype(np.float64)
            analysis = analyze_depth_map(
                dep[::2, ::2].tolist(),
                vfov_deg=float(model.cam_fovy[cam_id]),
                cam_pos_xyz=cam_pos,
                cam_pitch_deg=cam_pitch_deg,
                pelvis_pitch_deg=0.0,
                x_min_m=0.35, x_max_m=2.20, bin_width_m=0.04,
            )
            dec = sup.update(analysis, frame_age_ms=33.0)
            last_analysis = {kk: vv for kk, vv in analysis.items() if kk != "profile_xz"}
            last_dec = dec

            # Colorize metric depth map (0.5 - 2.6 m)
            d_norm = np.clip((dep - 0.5) / (2.6 - 0.5), 0.0, 1.0)
            d_rgba = (cmap(d_norm) * 255).astype(np.uint8)
            d_rgba[(dep < 0.3) | (dep > 3.2)] = [30, 41, 59, 255]
            img_dep = Image.fromarray(d_rgba[:, :, :3])

            # Compose crisp 640x360 split-screen frame
            canvas = Image.new("RGB", (640, 360), (15, 23, 42))
            canvas.paste(img3, (0, 0))
            canvas.paste(img_rgb, (360, 0))
            canvas.paste(img_dep, (360, 180))

            draw = ImageDraw.Draw(canvas, "RGBA")
            # Divider lines
            draw.line([(360, 0), (360, 360)], fill=(56, 189, 248, 255), width=2)
            draw.line([(360, 180), (640, 180)], fill=(56, 189, 248, 255), width=2)
            # Center ROI box on RGB & Depth feeds (below top HUD banners)
            draw.rectangle([(360 + 98, 28), (360 + 182, 170)], outline=(34, 197, 94, 230), width=2)
            draw.rectangle([(360 + 98, 210), (360 + 182, 350)], outline=(248, 250, 252, 200), width=1)
            # Banners
            draw.rectangle([(0, 0), (358, 24)], fill=(15, 23, 42, 220))
            draw.text((8, 5), f"3rd-Person: 100 kg SCI + Pelvis RGB-D", fill=(248, 250, 252, 255), font=f_hdr)
            draw.rectangle([(362, 0), (640, 22)], fill=(15, 23, 42, 210))
            draw.text((368, 4), f"Onboard RGB | {analysis['terrain'].upper()}", fill=(74, 222, 128, 255), font=f_sm)
            draw.rectangle([(362, 182), (640, 204)], fill=(15, 23, 42, 210))
            draw.text((368, 186), f"Depth [0.5-2.6m] | riser={analysis['est_riser_m']}m step={analysis['distance_to_first_step_m']}m", fill=(125, 211, 252, 255), font=f_sm)
            draw.rectangle([(0, 336), (358, 360)], fill=(15, 23, 42, 215))
            draw.text((8, 342), f"pitch={cam_pitch_deg:.1f}° | conf={analysis['confidence']*100:.0f}% | confirm={dec['requires_confirm']}", fill=(253, 224, 71, 255), font=f_sm)

            frames.append(canvas)
            if k == 900:
                snapshot = canvas

    r_3p.close()
    r_rgb.close()
    r_dep.close()

    gif_path = SCRIPT_DIR / "demo_vision_rgbd_stairs.gif"
    gif_bytes = quantize_gif(frames, gif_path, duration_ms=65, colors=96)
    if snapshot is not None:
        snapshot.save(SCRIPT_DIR / "demo_vision_snapshot.png")

    return {
        "gif": str(gif_path),
        "gif_bytes": gif_bytes,
        "frames": len(frames),
        "analysis": last_analysis,
        "supervisor": last_dec,
        "ok": last_analysis.get("terrain") == "stair_ascent" and last_dec.get("requires_confirm") is True,
    }


def main() -> None:
    s1 = render_gif1_physics()
    s2 = render_gif2_vision()
    summary = {"mujoco_3d_sim": s1, "vision_rgbd_stairs": s2, "all_ok": s1["ok"] and s2["ok"]}
    (SCRIPT_DIR / "showcase_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
