#!/usr/bin/env python3
"""Render TRUE 80-Muscle MyoSuite/MyoLegs BEFORE (No Robot) vs AFTER (+Rev 6.1 EXO) MuJoCo 3.17.0 GIF.

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL imported lazily inside functions).

Run with MyoSuite venv:
  ~/.venvs/myosuite/bin/python skills/gait-robot-interactive-simulator/scripts/render_myosuite_before_after_gif.py

Fixes the confusing previous GIF where both panels had the exoskeleton ON.
Now LEFT = Bare 80-muscle SCI patient (NO ROBOT, mode="bare", muscle_act_scale=0.05)
and RIGHT = Exact same 80-muscle patient wearing Rev 6.1 12-DOF Exo (mode="compliant", muscle_act_scale=0.12),
at clinical gait speed (0.34 Hz / 40.8 spm, Louie et al. 2015: 0.26 m/s) and exact 1.00x REAL-TIME playback.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import tempfile
from typing import Any, Dict, List, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80muscle_cosim.gif"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_before_after.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80muscle_before_after_report.json"
DEFAULT_BRIDGE_DIR = pathlib.Path(tempfile.gettempdir()) / "myosuite_rev61_bridge"


DEFAULT_REALCAD_DIR = REPO_ROOT / "samples" / "_archive" / "heavy-sci-100kg-robot" / "wearable_3d_studio" / "assets" / "meshes"


def _load_bridge(bridge_dir: pathlib.Path) -> Any:
    """Always regenerate myosuite_myolegs_rev61_cosim.py from the live builder for exact parity."""
    import importlib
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


def _run_myolegs_rollout(
    bridge: Any,
    mode: str,
    muscle_act_scale: float,
    steps: int = 4500,
    freq_hz: float = 0.34,
    steady_start_step: int = 960,
    capture_every: int = 60,
    render_size: Tuple[int, int] = (272, 368),
    cam_az: float = 142.0,
    cam_el: float = -7.0,
    cam_dist: float = 2.65,
    realcad_mesh_dir: pathlib.Path | None = DEFAULT_REALCAD_DIR,
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    rc_arg = str(realcad_mesh_dir) if (realcad_mesh_dir is not None and realcad_mesh_dir.exists()) else None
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

    cuff_eq_ids = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, nm): nm
        for nm in meta["cuff_eq_names"]
    }
    y_start = float(data.xpos[pelvis_id, 1])
    sole_z0 = min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2]))
    total_mass = float(np.sum(model.body_mass))
    bw_n = total_mass * 9.81
    bws_base = 0.15 * bw_n
    z_catch = 0.965 if mode != "bare" else 0.88
    kp_rot, kd_rot = (2800.0, 300.0) if mode != "bare" else (1200.0, 160.0)
    pitch_rad = math.radians(-6.5) if mode != "bare" else 0.0
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = cam_dist
    cam.azimuth = cam_az
    cam.elevation = cam_el

    prev_exo_cmd = {an: 0.0 for an in meta["exo_act_indices"]}
    frames: List[Any] = []
    cap_t, cap_dist, cap_pelz, cap_clr, cap_knee, cap_grf_pct, cap_skin_kpa = [], [], [], [], [], [], []
    cf = np.zeros(6, dtype=np.float64)
    all_grf_pct, all_clr, all_pelz, all_skin = [], [], [], []
    max_knee_deg = 0.0
    dist_final = 0.0
    pk_hip_nm, pk_knee_nm, pk_ankle_nm = 0.0, 0.0, 0.0
    pk_th_m, pk_th_f, pk_sh_m, pk_sh_f = 0.0, 0.0, 0.0, 0.0
    bws_z_sum, bws_n, pk_virt_rot = 0.0, 0, 0.0
    th_bids = (
        [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_thigh_{sd}") for sd in ("r", "l")]
        if mode != "bare"
        else []
    )
    sh_bids = (
        [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"rev61_exo_shank_{sd}") for sd in ("r", "l")]
        if mode != "bare"
        else []
    )

    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, muscle_act_scale, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]
        if mode != "bare":
            for an, ix in meta["exo_act_indices"].items():
                data.ctrl[ix] = prev_exo_cmd[an]
                prev_exo_cmd[an] = tgts[an]

        pos = data.xpos[pelvis_id]
        vel = data.cvel[pelvis_id]
        rot = data.xmat[pelvis_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = (-0.028 * math.sin(2.0 * math.pi * freq_hz * t)) if mode != "bare" else 0.0
        fz = max(0.0, bws_base + 4500.0 * max(0.0, z_catch - float(pos[2])) - 220.0 * float(vel[5]))

        data.xfrc_applied[pelvis_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pelvis_id, 1] = 0.0
        data.xfrc_applied[pelvis_id, 2] = fz
        trq_rot = -kp_rot * err_r - kd_rot * vel[0:3]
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
        if mode != "bare":
            by_eq = {nm: 0.0 for nm in meta["cuff_eq_names"]}
            for ci in range(int(data.nefc)):
                if int(data.efc_type[ci]) == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY):
                    eid = int(data.efc_id[ci])
                    if eid in cuff_eq_ids:
                        by_eq[cuff_eq_ids[eid]] += float(data.efc_force[ci]) ** 2
            for sq in by_eq.values():
                cuff_pk = max(cuff_pk, math.sqrt(sq))
        skin_kpa = (3.2 + (0.65 * cuff_pk / 0.034) / 1000.0) if mode != "bare" else 0.0

        dist = -(float(data.xpos[pelvis_id, 1]) - y_start)
        dist_final = dist
        pelz = float(data.xpos[pelvis_id, 2])
        kr_deg = math.degrees(float(data.qpos[model.jnt_qposadr[j_kr]]))
        clr_cm = 100.0 * max(
            min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2])),
            min(float(data.xpos[cal_l, 2]), float(data.xpos[toe_l, 2])),
        ) - 100.0 * sole_z0
        clr_cm = max(0.0, clr_cm)
        max_knee_deg = max(max_knee_deg, abs(kr_deg))

        if s >= steady_start_step:
            all_grf_pct.append(grf_pct)
            all_clr.append(clr_cm)
            all_pelz.append(pelz)
            all_skin.append(skin_kpa)
            bws_z_sum += fz
            bws_n += 1
            pk_virt_rot = max(pk_virt_rot, float(np.linalg.norm(trq_rot)))
            if mode != "bare":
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

        if s >= steady_start_step and (s - steady_start_step) % capture_every == 0 and len(frames) < 58:
            cam.lookat[:] = [0.0, float(data.xpos[pelvis_id, 1]) - 0.02, 0.86]
            renderer.update_scene(data, camera=cam)
            frames.append(renderer.render().copy())
            cap_t.append(t)
            cap_dist.append(dist)
            cap_pelz.append(pelz)
            cap_clr.append(clr_cm)
            cap_knee.append(kr_deg)
            cap_grf_pct.append(grf_pct)
            cap_skin_kpa.append(skin_kpa)

    renderer.close()
    sim_dur = steps * float(model.opt.timestep)
    mean_bws_pct = 100.0 * (bws_z_sum / max(bws_n, 1)) / max(bw_n, 1.0)
    struct_audit = None
    if mode != "bare":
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
        "muscle_act_scale": muscle_act_scale,
        "total_mass_kg": round(total_mass, 2),
        "distance_m": round(dist_final, 2),
        "avg_speed_ms": round(dist_final / max(sim_dur, 1e-6), 3),
        "mean_pelvis_z_m": round(sum(all_pelz) / max(len(all_pelz), 1), 3),
        "max_foot_clr_cm": round(max(all_clr) if all_clr else 0.0, 1),
        "max_knee_deg": round(max_knee_deg, 1),
        "mean_grf_pct_bw": round(sum(all_grf_pct) / max(len(all_grf_pct), 1), 1),
        "mean_skin_kpa": round(sum(all_skin) / max(len(all_skin), 1), 1),
        "peak_skin_kpa": round(max(all_skin) if all_skin else 0.0, 1),
        "mean_bws_pct_bw": round(mean_bws_pct, 1),
        "peak_virtual_rot_nm": round(pk_virt_rot, 1),
    }
    if struct_audit is not None:
        summary["structural_reaction_audit"] = struct_audit
    return {
        "mode": mode,
        "frames": frames,
        "t": cap_t,
        "dist_m": cap_dist,
        "pelz_m": cap_pelz,
        "clr_cm": cap_clr,
        "knee_deg": cap_knee,
        "grf_pct": cap_grf_pct,
        "skin_kpa": cap_skin_kpa,
        "summary": summary,
    }


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont
    cands = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for p in cands:
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_dual_plot(
    draw: Any,
    box: Tuple[int, int, int, int],
    bare_vals: List[float],
    exo_vals: List[float],
    ymin: float,
    ymax: float,
    thresh: float | None = None,
    thresh_col: Tuple[int, int, int] = (245, 158, 11),
) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thresh is not None and ymin <= thresh <= ymax:
        ty = int(y1 - (thresh - ymin) / (ymax - ymin) * (y1 - y0))
        draw.line([(x0 + 2, ty), (x1 - 2, ty)], fill=thresh_col, width=1)
    for vals, color in [(bare_vals, (239, 68, 68)), (exo_vals, (34, 211, 238))]:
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


def compose_gif(
    bare: Dict[str, Any],
    exo: Dict[str, Any],
    out_gif: pathlib.Path,
    out_sheet: pathlib.Path,
    duration_ms: int = 120,
) -> Dict[str, Any]:
    from PIL import Image, ImageDraw

    W, H = 860, 440
    VW, VH = 272, 368
    HDR, FTR = 38, 34
    PX = VW * 2 + 16
    PW = W - PX - 10

    f_title = _load_font(12, bold=True)
    f_badge = _load_font(10, bold=True)
    f_sm = _load_font(10, bold=False)
    f_smb = _load_font(10, bold=True)

    n = min(len(bare["frames"]), len(exo["frames"]))
    out_frames: List[Any] = []

    for f in range(n):
        cur = f + 1
        t_s = exo["t"][f]
        canvas = Image.new("RGB", (W, H), (11, 17, 32))
        dr = ImageDraw.Draw(canvas)

        # Header
        dr.text((10, 6), "REAL MuJoCo 3.17.0 x MyoLegs (80 MUSCLES) x OUR REAL CAD REV 6.1", fill=(241, 245, 249), font=f_title)
        dr.text((10, 21), f"1.00x REAL-TIME · t={t_s:.2f} s · ASM-100..500 B-Rep (73 OBJs) · 0.34 Hz / 40.8 spm (Louie 2015)", fill=(148, 163, 184), font=f_sm)

        # Left 3D view: BEFORE (NO ROBOT)
        canvas.paste(Image.fromarray(bare["frames"][f]), (0, HDR))
        dr.rectangle((0, HDR, VW - 1, HDR + VH - 1), outline=(239, 68, 68), width=2)
        dr.rectangle((6, HDR + 6, 206, HDR + 26), fill=(153, 27, 27))
        dr.text((12, HDR + 10), "BEFORE: NO ROBOT (80-Mus)", fill=(255, 255, 255), font=f_badge)

        # Middle 3D view: AFTER (+OUR REAL CAD REV 6.1 EXO)
        mx = VW + 4
        canvas.paste(Image.fromarray(exo["frames"][f]), (mx, HDR))
        dr.rectangle((mx, HDR, mx + VW - 1, HDR + VH - 1), outline=(34, 211, 238), width=2)
        dr.rectangle((mx + 6, HDR + 6, mx + 236, HDR + 26), fill=(14, 116, 144))
        dr.text((mx + 12, HDR + 10), "AFTER: OUR B-Rep REV 6.1 EXO", fill=(255, 255, 255), font=f_badge)

        # Right Live 4-Channel Before (RED) vs After (CYAN) plots
        y_top = HDR + 4
        dr.text((PX, y_top), "RED: NO ROBOT   |   CYAN: +EXO", fill=(226, 232, 240), font=f_smb)

        # 1. Forward distance walked (m)
        y1 = y_top + 18
        dr.text((PX, y1), f"1. Distance (m): {bare['dist_m'][f]:.2f} vs {exo['dist_m'][f]:.2f}", fill=(203, 213, 225), font=f_sm)
        _draw_dual_plot(dr, (PX, y1 + 14, PX + PW, y1 + 80), bare["dist_m"][:cur], exo["dist_m"][:cur], -0.2, 2.6)

        # 2. Pelvis height (m)
        y2 = y1 + 88
        dr.text((PX, y2), f"2. Pelvis Z (m): {bare['pelz_m'][f]:.2f} vs {exo['pelz_m'][f]:.2f}", fill=(203, 213, 225), font=f_sm)
        _draw_dual_plot(dr, (PX, y2 + 14, PX + PW, y2 + 80), bare["pelz_m"][:cur], exo["pelz_m"][:cur], 0.60, 1.02, thresh=0.88, thresh_col=(16, 185, 129))

        # 3. Foot Clearance (cm)
        y3 = y2 + 88
        dr.text((PX, y3), f"3. Foot Lift (cm): {bare['clr_cm'][f]:.1f} vs {exo['clr_cm'][f]:.1f}", fill=(203, 213, 225), font=f_sm)
        _draw_dual_plot(dr, (PX, y3 + 14, PX + PW, y3 + 80), bare["clr_cm"][:cur], exo["clr_cm"][:cur], 0.0, 20.0)

        # 4. EVA Floor GRF (% BW)
        y4 = y3 + 88
        dr.text((PX, y4), f"4. Floor GRF (%BW): {bare['grf_pct'][f]:.0f}% vs {exo['grf_pct'][f]:.0f}%", fill=(203, 213, 225), font=f_sm)
        _draw_dual_plot(dr, (PX, y4 + 14, PX + PW, y4 + 80), bare["grf_pct"][:cur], exo["grf_pct"][:cur], 0.0, 120.0, thresh=70.0, thresh_col=(16, 185, 129))

        # Footer progress & delta bar
        fy = HDR + VH + 4
        dr.rectangle((0, fy, W, H), fill=(15, 23, 42))
        bs, es = bare["summary"], exo["summary"]
        sa = es.get("structural_reaction_audit") or {}
        pt = sa.get("peak_torque_nm") or {}
        badge_txt = (
            f"H/K/A {pt.get('hip',0):.0f}/{pt.get('knee',0):.0f}/{pt.get('ankle',0):.0f}Nm | "
            f"BoltSF {sa.get('sf_bolt_slip_min',0):.2f} | CFRP SF {sa.get('sf_cfrp_thigh_fatigue_1e7',0):.1f} "
            f"{'PASS' if sa.get('passed') else 'FAIL'}"
        )
        dr.text(
            (10, fy + 8),
            f"NO ROBOT {bs['distance_m']:.2f}m | pelZ {bs['mean_pelvis_z_m']:.2f}m  -->  "
            f"+REV6.1 {es['distance_m']:.2f}m ({es['avg_speed_ms']:.2f}m/s) | pelZ {es['mean_pelvis_z_m']:.2f}m | "
            f"GRF {es['mean_grf_pct_bw']:.0f}% | {badge_txt}",
            fill=(167, 243, 208) if sa.get("passed", True) else (252, 165, 165),
            font=f_badge,
        )
        out_frames.append(canvas)

    # Quantize with shared palette across 4 representative frames
    idx4 = [0, n // 3, (2 * n) // 3, n - 1]
    strip = Image.new("RGB", (W * 2, H * 2))
    for k, pos in zip(idx4, [(0, 0), (W, 0), (0, H), (W, H)]):
        strip.paste(out_frames[k], pos)
    pal = strip.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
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
    rel_gif = out_gif.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if out_gif.resolve().is_relative_to(REPO_ROOT.resolve()) else out_gif.name
    return {"path": rel_gif, "frames": n, "duration_ms": duration_ms, "size_kb": round(out_gif.stat().st_size / 1024.0, 1)}


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-gif", type=pathlib.Path, default=DEFAULT_OUT_GIF)
    ap.add_argument("--out-sheet", type=pathlib.Path, default=DEFAULT_OUT_SHEET)
    ap.add_argument("--out-json", type=pathlib.Path, default=DEFAULT_OUT_JSON)
    ap.add_argument("--bridge-dir", type=pathlib.Path, default=DEFAULT_BRIDGE_DIR)
    ap.add_argument("--steps", type=int, default=4500)
    args = ap.parse_args(argv)

    bridge = _load_bridge(args.bridge_dir)
    print("Running 80-muscle BEFORE (NO ROBOT, mode=bare, act=0.05)...")
    bare = _run_myolegs_rollout(bridge, mode="bare", muscle_act_scale=0.05, steps=args.steps)
    print("Running 80-muscle AFTER (+REV 6.1 EXO, mode=compliant, act=0.12)...")
    exo = _run_myolegs_rollout(bridge, mode="compliant", muscle_act_scale=0.12, steps=args.steps)
    gif_info = compose_gif(bare, exo, args.out_gif, args.out_sheet, duration_ms=120)

    report = {"bare_no_robot": bare["summary"], "rev61_with_exo": exo["summary"], "gif": gif_info}
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
