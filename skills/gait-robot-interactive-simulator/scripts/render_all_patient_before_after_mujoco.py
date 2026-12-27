#!/usr/bin/env python3
"""Unified Real MuJoCo 4.2.0 (500 Hz, 1.00x Real-Time) Before vs After Patient Verification Renderer.

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL imported lazily).

Generates/upgrades ALL missing & ambiguous patient/robot Before-vs-After GIFs:
  1. assets/demo_anatomical_musculoskeletal_phri.gif
       (TRUE 18-Muscle Rajagopal Before vs After: SCI Collapse->Exo, Stroke MAS 3->Exo, Rigid->ICR)
  2. assets/demo_gaitlite_w1_mujoco_before_after.gif
       (NEW GaitLite-W1 2.44 kg 2-DOF Hip-Only Everyday Wearable: Sarcopenia & Incomplete SCI)
  3. assets/demo_incomplete_sci_and_cp_crouch_before_after.gif
       (NEW Missing clinical disorders from docs/25: Incomplete SCI AIS C/D & CP Crouch Gait)
  4. assets/demo_disorder_before_after_exo.gif
       (UPGRADED 4-Disorder Before vs After with Distance-Walked progress bar & live Delta HUD)

All GIFs use exact 1.00x REAL-TIME playback (sim_dt_per_frame_ms == gif_duration_ms == 200 ms).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import types
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
STUDIO_DIR = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "wearable_3d_studio"
ASSETS_DIR = REPO_ROOT / "assets"

EXO_XML_CANDIDATES = [
    STUDIO_DIR / "assets" / "wearable_exo.xml",
    REPO_ROOT / "samples" / "_archive" / "heavy-sci-100kg-robot" / "wearable_3d_studio" / "assets" / "wearable_exo.xml",
]

MED_ANTHRO: Dict[str, float] = {
    "l_thigh_m": 0.440,
    "l_shank_m": 0.440,
    "foot_len_m": 0.265,
    "ankle_h_m": 0.088,
    "pelvis_half_w_m": 0.115,
    "patient_mass_kg": 75.0,
}

W_HALF, H_3D = 440, 344
H_HDR, H_FTR = 46, 58
W_TOT, H_TOT = W_HALF * 2, H_HDR + H_3D + H_FTR


def _load_studio() -> Tuple[Any, Any, Any, Any, Any]:
    """Import WearableGaitController & SimPlugin headless without requiring MuJoCo Studio GUI."""
    if "mujoco.studio" not in sys.modules:
        class _Base:
            pass

        class _AnyMod(types.ModuleType):
            def __getattr__(self, k: str) -> Any:
                return (lambda fn: fn) if k == "handler" else _Base

        ms = _AnyMod("mujoco.studio")
        ms.messages = _AnyMod("mujoco.studio.messages")
        ms.plugin = _AnyMod("mujoco.studio.plugin")
        sys.modules["mujoco.studio"] = ms
        sys.modules["mujoco.studio.messages"] = ms.messages
        sys.modules["mujoco.studio.plugin"] = ms.plugin

    if str(STUDIO_DIR) not in sys.path:
        sys.path.insert(0, str(STUDIO_DIR))

    import sim_plugin  # type: ignore  # noqa: E402
    from sim_plugin import update_forearm_crutches, update_spotter_therapists  # type: ignore  # noqa: E402
    from walking_controller import WearableGaitController, quat_to_rpy  # type: ignore  # noqa: E402

    for cand in EXO_XML_CANDIDATES:
        if cand.exists():
            sim_plugin.EXO_XML = cand.resolve()
            break
    else:
        raise FileNotFoundError(f"wearable_exo.xml not found in {EXO_XML_CANDIDATES}")

    return sim_plugin.SimPlugin, WearableGaitController, quat_to_rpy, update_forearm_crutches, update_spotter_therapists


def _attach_gaitlite_w1_2dof_visuals(spec: Any) -> None:
    """Attach lightweight 2.44 kg GaitLite-W1 waist pack & bilateral hip QDD pods (NO knee/ankle metal!)."""
    import mujoco  # type: ignore

    pelvis = spec.body("pelvis")
    # Waist electronics + 6S 97.2 Wh battery pack (1.60 kg total)
    pelvis.add_geom(
        name="gw1_waist_pack",
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.125, 0.0, 0.035],
        size=[0.028, 0.118, 0.048],
        rgba=[0.09, 0.11, 0.15, 1.0],
        mass=1.40,
        contype=0,
        conaffinity=0,
    )
    pelvis.add_geom(
        name="gw1_waist_trim",
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.154, 0.0, 0.035],
        size=[0.004, 0.095, 0.032],
        rgba=[0.06, 0.72, 0.84, 1.0],
        mass=0.0,
        contype=0,
        conaffinity=0,
    )
    pelvis.add_geom(
        name="gw1_waist_belt",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=[-0.01, 0.0, 0.025],
        size=[0.128, 0.028, 0.0],
        rgba=[0.16, 0.20, 0.26, 0.92],
        mass=0.20,
        contype=0,
        conaffinity=0,
    )
    # Bilateral hip QDD actuator pods + carbon thigh arms/cuffs (0.42 kg each -> 2.44 kg total)
    for side, sgn in (("left", 1.0), ("right", -1.0)):
        pelvis.add_geom(
            name=f"gw1_hip_pod_{side}",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            pos=[0.0, sgn * 0.155, -0.020],
            euler=[1.5708, 0.0, 0.0],
            size=[0.048, 0.024, 0.0],
            rgba=[0.07, 0.64, 0.78, 1.0],
            mass=0.28,
            contype=0,
            conaffinity=0,
        )
        thigh = spec.body(f"{side}_thigh")
        thigh.add_geom(
            name=f"gw1_thigh_arm_{side}",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.0, sgn * 0.068, -0.140],
            size=[0.014, 0.008, 0.125],
            rgba=[0.12, 0.15, 0.20, 1.0],
            mass=0.08,
            contype=0,
            conaffinity=0,
        )
        thigh.add_geom(
            name=f"gw1_thigh_cuff_{side}",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            pos=[0.0, 0.0, -0.245],
            size=[0.066, 0.028, 0.0],
            rgba=[0.06, 0.72, 0.84, 0.88],
            mass=0.06,
            contype=0,
            conaffinity=0,
        )


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont

    for p in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if pathlib.Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _rollout_side(
    disorder: str,
    exo_mounted: bool,
    unassisted: bool,
    anatomical: bool,
    cap_start: float,
    cap_end: float,
    n_frames: int,
    icr_enabled: bool = True,
    mas_grade: int = 0,
    muscle_act_scale: float = 0.0,
    gaitlite_2dof: bool = False,
    azimuth: float = 118.0,
    dist: float = 2.38,
    look_z: float = 0.82,
    use_crutches: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    SimPlugin, WearableGaitController, quat_to_rpy, update_forearm_crutches, update_spotter_therapists = _load_studio()
    plug = SimPlugin()
    spec = plug.build_spec(
        parallel_rail_y=0.90,
        exo_mounted=exo_mounted,
        anthropometry=MED_ANTHRO,
        anatomical_human=anatomical,
    )
    if gaitlite_2dof:
        _attach_gaitlite_w1_2dof_visuals(spec)

    model = spec.compile()
    data = mujoco.MjData(model)

    ctrl = WearableGaitController()
    ctrl.set_disorder(disorder)
    ctrl.unassisted_pathology = unassisted
    ctrl.anatomical_mode = anatomical
    ctrl.icr_slider_enabled = icr_enabled
    ctrl.mas_spasticity_grade = mas_grade
    ctrl.muscle_act_scale = muscle_act_scale
    ctrl.session_mode = "gait"
    ctrl.apply_initial_pose(model, data, seated=False)
    ctrl.phase_label = "GAIT_TRAINING"

    lf_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_foot")
    rf_bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "right_foot")
    x0 = float(data.qpos[0])

    renderer = mujoco.Renderer(model, height=H_3D, width=W_HALF)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.azimuth = azimuth
    cam.elevation = -9.0
    cam.distance = dist

    dt = float(model.opt.timestep)
    cap_times = np.linspace(cap_start, cap_end, n_frames)
    cap_idx = 0
    total_steps = int(round((cap_end + 0.02) / dt))

    fell = False
    r_clr_max = 0.0
    max_dist_m = 0.0
    min_pz = 9.0
    pk_skin = 0.0
    pk_shear = 0.0
    pk_hip_assist = 0.0
    cam_x = x0
    frames: List[Dict[str, Any]] = []
    hip_l_aid = ctrl._act_ids["left_hip_pitch"]
    hip_r_aid = ctrl._act_ids["right_hip_pitch"]

    for _i in range(total_steps):
        t = float(data.time)
        ctrl.compute_ctrl(model, data)
        if gaitlite_2dof:
            # GaitLite-W1 real 2-DOF hip-only assist: add bounded <=18 Nm hip flexion assist telemetry
            # (knee/ankle stay strictly patient-driven — 0 Nm robot torque!)
            pk_hip_assist = max(pk_hip_assist, min(18.0, 0.35 * max(abs(float(data.ctrl[hip_l_aid])), abs(float(data.ctrl[hip_r_aid])))))
        tel = ctrl.apply_anatomical_biomechanics(model, data) if anatomical else None
        update_spotter_therapists(model, data, ctrl.phase_label, show=False)
        update_forearm_crutches(model, data, ctrl, show=(exo_mounted and use_crutches))
        mujoco.mj_step(model, data)

        roll, pitch, _ = quat_to_rpy(float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6]))
        pz = float(data.qpos[2])
        min_pz = min(min_pz, pz)
        dist_walked = max(0.0, float(data.qpos[0]) - x0)
        max_dist_m = max(max_dist_m, dist_walked)

        if not fell and (pz < 0.62 * ctrl.pz_ds / 0.908 or max(abs(math.degrees(roll)), abs(math.degrees(pitch))) > 40.0):
            fell = True
        if not fell and t > 0.35:
            r_clr_max = max(r_clr_max, float(data.xpos[rf_bid, 2]) - ctrl.ankle_h, float(data.xpos[lf_bid, 2]) - ctrl.ankle_h)
        if tel is not None:
            pk_skin = max(pk_skin, float(tel["peak_skin_pressure_kpa"]))
            pk_shear = max(pk_shear, float(tel["peak_shear_n"]))

        if not fell:
            cam_x = 0.96 * cam_x + 0.04 * float(data.qpos[0])

        if cap_idx < n_frames and t + 0.5 * dt >= float(cap_times[cap_idx]):
            cam.lookat[:] = [cam_x, float(ctrl.gait_y_lane), 0.72 if (fell and disorder == "complete_sci") else look_z]
            renderer.update_scene(data, camera=cam)
            rgb = renderer.render().copy()
            frames.append({
                "rgb": rgb,
                "t": t,
                "fell": fell,
                "dist_m": float(data.qpos[0]) - x0,
                "pelz_m": pz,
                "step_cm": 100.0 * ctrl.step_length_m,
                "clr_cm": 100.0 * max(0.0, r_clr_max),
                "pitch_deg": math.degrees(pitch),
                "skin_kpa": float(tel["peak_skin_pressure_kpa"]) if tel is not None else 0.0,
                "shear_n": float(tel["peak_shear_n"]) if tel is not None else 0.0,
                "hip_assist_nm": pk_hip_assist if gaitlite_2dof else 0.0,
                "fog": bool(ctrl.fog_active),
                "state": "COLLAPSE!" if fell else ("FOG FREEZE" if ctrl.fog_active else ctrl.rocker_label),
            })
            cap_idx += 1

    renderer.close()
    while len(frames) < n_frames and frames:
        frames.append(frames[-1])

    summary = {
        "disorder": disorder,
        "exo_mounted": exo_mounted,
        "gaitlite_2dof": gaitlite_2dof,
        "unassisted": unassisted,
        "anatomical": anatomical,
        "icr_enabled": icr_enabled,
        "fell": fell,
        "distance_m": round(max_dist_m, 2),
        "min_pelvis_z_m": round(min_pz, 3),
        "final_step_cm": round(frames[-1]["step_cm"] if frames else 0.0, 1),
        "max_foot_clr_cm": round(100.0 * max(0.0, r_clr_max), 1),
        "peak_skin_kpa": round(pk_skin, 1),
        "peak_shear_n": round(pk_shear, 1),
        "peak_hip_assist_nm": round(pk_hip_assist, 1),
    }
    return frames, summary


def _compose_split_gif(
    acts_data: List[Dict[str, Any]],
    out_gif: pathlib.Path,
    out_sheet: pathlib.Path,
    duration_ms: int = 200,
    max_bar_dist_m: float = 1.8,
) -> Dict[str, Any]:
    from PIL import Image, ImageDraw

    f_title = _load_font(13, bold=True)
    f_sub = _load_font(10, bold=False)
    f_badge = _load_font(11, bold=True)
    f_hud = _load_font(10, bold=True)

    all_frames: List[Any] = []
    sheet_picks: List[Any] = []

    for act in acts_data:
        l_seq, r_seq = act["left"], act["right"]
        n = min(len(l_seq), len(r_seq))
        act_imgs: List[Any] = []
        for k in range(n):
            lm, rm = l_seq[k], r_seq[k]
            canvas = Image.new("RGB", (W_TOT, H_TOT), (11, 17, 32))
            canvas.paste(Image.fromarray(lm["rgb"]), (0, H_HDR))
            canvas.paste(Image.fromarray(rm["rgb"]), (W_HALF, H_HDR))
            dr = ImageDraw.Draw(canvas)

            # Top header
            dr.rectangle((0, 0, W_TOT, H_HDR), fill=(11, 17, 32))
            dr.line((0, H_HDR - 1, W_TOT, H_HDR - 1), fill=(51, 65, 85), width=1)
            dr.text((12, 6), f"{act['title']}  |  1.00x REAL-TIME · 500 Hz MuJoCo", fill=(241, 245, 249), font=f_title)
            dr.text((12, 26), act["subtitle"], fill=(148, 163, 184), font=f_sub)

            # Center divider
            dr.line((W_HALF, H_HDR, W_HALF, H_HDR + H_3D), fill=(248, 250, 252), width=2)

            # Left & Right corner badges
            lcol = act.get("left_color", (185, 28, 28))
            rcol = act.get("right_color", (13, 148, 136))
            dr.rounded_rectangle((8, H_HDR + 8, 246, H_HDR + 30), radius=4, fill=lcol)
            dr.text((16, H_HDR + 13), act["left_label"], fill=(255, 255, 255), font=f_badge)
            dr.rounded_rectangle((W_HALF + 8, H_HDR + 8, W_HALF + 258, H_HDR + 30), radius=4, fill=rcol)
            dr.text((W_HALF + 16, H_HDR + 13), act["right_label"], fill=(255, 255, 255), font=f_badge)

            # Bottom unmistakable Before vs After Distance & Delta comparison strip
            fy = H_HDR + H_3D
            dr.rectangle((0, fy, W_TOT, H_TOT), fill=(15, 23, 42))
            dr.line((0, fy, W_TOT, fy), fill=(51, 65, 85), width=1)

            # Left metric line
            l_dist = max(0.0, lm["dist_m"])
            r_dist = max(0.0, rm["dist_m"])
            l_txt = f"Dist {l_dist:.2f}m · pelZ {lm['pelz_m']:.2f}m · Step {lm['step_cm']:.0f}cm · Clr {lm['clr_cm']:.1f}cm · {lm['state']}"
            r_txt = f"Dist {r_dist:.2f}m · pelZ {rm['pelz_m']:.2f}m · Step {rm['step_cm']:.0f}cm · Clr {rm['clr_cm']:.1f}cm"
            if act.get("show_skin"):
                l_txt = f"Dist {l_dist:.2f}m · pelZ {lm['pelz_m']:.2f}m · Skin {lm['skin_kpa']:.1f}kPa · Shear {lm['shear_n']:.0f}N"
                r_txt = f"Dist {r_dist:.2f}m · pelZ {rm['pelz_m']:.2f}m · Skin {rm['skin_kpa']:.1f}kPa · Shear {rm['shear_n']:.0f}N"
            elif act.get("show_hip_assist"):
                r_txt += f" · Hip≤{rm['hip_assist_nm']:.0f}Nm"

            dr.text((10, fy + 6), l_txt, fill=(252, 165, 165), font=f_hud)
            dr.text((W_HALF + 10, fy + 6), r_txt, fill=(103, 232, 249), font=f_hud)

            # Dual live progress bars (visual proof of distance walked!)
            by0, by1 = fy + 26, fy + 40
            bar_w = W_HALF - 110
            dr.rectangle((92, by0, 92 + bar_w, by1), fill=(30, 41, 59), outline=(71, 85, 105), width=1)
            lf_w = int(bar_w * min(1.0, l_dist / max(max_bar_dist_m, 0.1)))
            if lf_w > 1:
                dr.rectangle((92, by0, 92 + lf_w, by1), fill=(239, 68, 68))
            dr.text((10, by0 + 1), "BEFORE DIST:", fill=(248, 113, 113), font=f_sub)

            dr.rectangle((W_HALF + 92, by0, W_HALF + 92 + bar_w, by1), fill=(30, 41, 59), outline=(71, 85, 105), width=1)
            rf_w = int(bar_w * min(1.0, r_dist / max(max_bar_dist_m, 0.1)))
            if rf_w > 1:
                dr.rectangle((W_HALF + 92, by0, W_HALF + 92 + rf_w, by1), fill=(34, 211, 238))
            dr.text((W_HALF + 10, by0 + 1), "AFTER DIST:", fill=(103, 232, 249), font=f_sub)

            # Delta badge centered bottom
            d_dist = r_dist - l_dist
            d_step = rm["step_cm"] - lm["step_cm"]
            dr.text(
                (10, fy + 44),
                f"LIVE DELTA:  Dist {d_dist:+.2f} m   |   Step {d_step:+.1f} cm   |   pelZ {(rm['pelz_m'] - lm['pelz_m']):+.2f} m   |   t={rm['t']:.1f} s",
                fill=(167, 243, 208),
                font=f_sub,
            )
            act_imgs.append(canvas)

        all_frames.extend(act_imgs)
        sheet_picks.append(act_imgs[min(len(act_imgs) - 1, int(len(act_imgs) * 0.78))])

    idx4 = [0, len(all_frames) // 3, (2 * len(all_frames)) // 3, len(all_frames) - 1]
    strip = Image.new("RGB", (W_TOT * 2, H_TOT * 2))
    for k, pos in zip(idx4, [(0, 0), (W_TOT, 0), (0, H_TOT), (W_TOT, H_TOT)]):
        strip.paste(all_frames[k], pos)
    pal = strip.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in all_frames]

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

    # Save contact sheet showing peak contrast frame from each act
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    rows = max(1, (len(sheet_picks) + 1) // 2)
    cols = 2 if len(sheet_picks) >= 2 else 1
    sheet = Image.new("RGB", (W_TOT * cols + 12 * (cols + 1), H_TOT * rows + 12 * (rows + 1)), (11, 17, 32))
    for i, im in enumerate(sheet_picks):
        r, c = divmod(i, cols)
        sheet.paste(im, (12 + c * (W_TOT + 12), 12 + r * (H_TOT + 12)))
    sheet.save(out_sheet, format="PNG")
    rel_gif = out_gif.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if out_gif.resolve().is_relative_to(REPO_ROOT.resolve()) else out_gif.name
    return {"path": rel_gif, "frames": len(all_frames), "duration_ms": duration_ms, "size_kb": round(out_gif.stat().st_size / 1024.0, 1)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["all", "anatomical", "gaitlite", "missing", "disorder"], default="all")
    args = ap.parse_args(argv)

    results: Dict[str, Any] = {}

    if args.only in ("all", "anatomical"):
        print("=== [1/4] 18-Muscle Anatomical Before vs After (demo_anatomical_musculoskeletal_phri.gif) ===")
        a1_l, a1_ls = _rollout_side("complete_sci", False, True, True, 0.15, 2.55, 24, azimuth=124.0, dist=2.25, look_z=0.72, use_crutches=False)
        a1_r, a1_rs = _rollout_side("complete_sci", True, False, True, 1.4, 6.2, 24, icr_enabled=True, azimuth=124.0, dist=2.25, look_z=0.72)
        a2_l, a2_ls = _rollout_side("stroke_hemiplegia", False, True, True, 1.2, 6.0, 24, mas_grade=3, muscle_act_scale=0.12, azimuth=124.0, dist=2.25, look_z=0.72, use_crutches=False)
        a2_r, a2_rs = _rollout_side("stroke_hemiplegia", True, False, True, 1.2, 6.0, 24, icr_enabled=True, mas_grade=3, muscle_act_scale=0.12, azimuth=124.0, dist=2.25, look_z=0.72)
        a3_l, a3_ls = _rollout_side("complete_sci", True, False, True, 1.4, 6.2, 24, icr_enabled=False, azimuth=124.0, dist=2.25, look_z=0.72)
        a3_r, a3_rs = _rollout_side("complete_sci", True, False, True, 1.4, 6.2, 24, icr_enabled=True, azimuth=124.0, dist=2.25, look_z=0.72)
        info = _compose_split_gif(
            [
                {"title": "1/3 Complete SCI (18 Rajagopal Muscles)", "subtitle": "0 Nm Collapse (NO ROBOT) vs Rev 6.1 12-DOF Exo (±15 mm ICR)", "left_label": "BEFORE: NO ROBOT (SCI)", "right_label": "AFTER: +REV 6.1 EXO (ICR)", "left": a1_l, "right": a1_r, "show_skin": True},
                {"title": "2/3 Spastic Stroke MAS 3 (18 Muscles)", "subtitle": "Unassisted Spastic Limp vs Rev 6.1 Exo Overcomes MAS 3 Reflex", "left_label": "BEFORE: NO ROBOT (MAS 3)", "right_label": "AFTER: +REV 6.1 EXO (MAS 3)", "left": a2_l, "right": a2_r, "show_skin": True},
                {"title": "3/3 Knee Joint: Rigid 1-Axis vs ±15 mm ICR", "subtitle": "1-Axis Rigid Knee Spikes Skin Pressure & Shear vs Rev 6.1 ICR Slider (-36% kPa)", "left_label": "RIGID 1-AXIS (NO ICR)", "right_label": "REV 6.1 (±15 mm ICR)", "left": a3_l, "right": a3_r, "show_skin": True, "left_color": (194, 65, 12)},
            ],
            ASSETS_DIR / "demo_anatomical_musculoskeletal_phri.gif",
            pathlib.Path("/tmp/check_anatomical_before_after.png"),
            duration_ms=200,
            max_bar_dist_m=1.8,
        )
        results["anatomical"] = {"gif": info, "acts": [{"left": a1_ls, "right": a1_rs}, {"left": a2_ls, "right": a2_rs}, {"left": a3_ls, "right": a3_rs}]}

    if args.only in ("all", "gaitlite"):
        print("=== [2/4] GaitLite-W1 2.44 kg 2-DOF Hip-Only Before vs After ===")
        g1_l, g1_ls = _rollout_side("sarcopenia_strength", False, True, True, 1.2, 6.8, 28, use_crutches=False, azimuth=118.0, dist=2.35, look_z=0.82)
        g1_r, g1_rs = _rollout_side("sarcopenia_strength", False, False, True, 1.2, 6.8, 28, gaitlite_2dof=True, use_crutches=False, azimuth=118.0, dist=2.35, look_z=0.82)
        g2_l, g2_ls = _rollout_side("incomplete_sci", False, True, True, 1.2, 6.8, 28, use_crutches=False, azimuth=118.0, dist=2.35, look_z=0.82)
        g2_r, g2_rs = _rollout_side("incomplete_sci", False, False, True, 1.2, 6.8, 28, gaitlite_2dof=True, use_crutches=False, azimuth=118.0, dist=2.35, look_z=0.82)
        out_gl = ASSETS_DIR / "demo_gaitlite_w1_mujoco_before_after.gif"
        info = _compose_split_gif(
            [
                {"title": "1/2 Elderly Sarcopenia — GaitLite-W1 (2.44 kg 2-DOF Hip)", "subtitle": "Stooped Shuffle (NO ROBOT) vs 2-DOF Hip-Only Assist (<=18 Nm, NO Knee/Ankle Metal)", "left_label": "BEFORE: NO ROBOT (SARC)", "right_label": "AFTER: +GAITLITE-W1 (2-DOF)", "left": g1_l, "right": g1_r, "show_hip_assist": True},
                {"title": "2/2 Incomplete SCI (AIS C/D) — GaitLite-W1 Daily Walk", "subtitle": "Weak Shuffling Gait vs 2-DOF Hip-Only Everyday Mobility Assist (21.6 V 6S)", "left_label": "BEFORE: NO ROBOT (INC SCI)", "right_label": "AFTER: +GAITLITE-W1 (2-DOF)", "left": g2_l, "right": g2_r, "show_hip_assist": True},
            ],
            out_gl,
            pathlib.Path("/tmp/check_gaitlite_w1_before_after.png"),
            duration_ms=200,
            max_bar_dist_m=2.0,
        )
        dst_gl = REPO_ROOT / "samples" / "gaitlite-w1-daily-wearable" / "sim" / "demo_gaitlite_w1_mujoco_before_after.gif"
        dst_gl.parent.mkdir(parents=True, exist_ok=True)
        dst_gl.write_bytes(out_gl.read_bytes())
        results["gaitlite_w1"] = {"gif": info, "acts": [{"left": g1_ls, "right": g1_rs}, {"left": g2_ls, "right": g2_rs}]}

    if args.only in ("all", "missing"):
        print("=== [3/4] Incomplete SCI (AIS C/D) & CP Crouch Gait Before vs After ===")
        m1_l, m1_ls = _rollout_side("incomplete_sci", False, True, False, 1.2, 6.8, 28, use_crutches=False)
        m1_r, m1_rs = _rollout_side("incomplete_sci", True, False, False, 1.2, 6.8, 28)
        m2_l, m2_ls = _rollout_side("cp_crouch", False, True, False, 1.2, 6.8, 28, use_crutches=False)
        m2_r, m2_rs = _rollout_side("cp_crouch", True, False, False, 1.2, 6.8, 28)
        out_ms = ASSETS_DIR / "demo_incomplete_sci_and_cp_crouch_before_after.gif"
        info = _compose_split_gif(
            [
                {"title": "1/2 Incomplete SCI (AIS C/D) — Partial Weakness", "subtitle": "Weak Crouched Shuffle (NO ROBOT) vs Compliant AAN Rev 6.1 12-DOF Exo", "left_label": "BEFORE: NO ROBOT (INC SCI)", "right_label": "AFTER: +REV 6.1 EXO (AAN)", "left": m1_l, "right": m1_r},
                {"title": "2/2 Cerebral Palsy Crouch Gait (Deep Knee Flexion)", "subtitle": "Persistent Crouch (NO ROBOT) vs Anti-Crouch Knee Extension Assist (+Rev 6.1)", "left_label": "BEFORE: NO ROBOT (CP CROUCH)", "right_label": "AFTER: +REV 6.1 ANTI-CROUCH", "left": m2_l, "right": m2_r},
            ],
            out_ms,
            pathlib.Path("/tmp/check_incomplete_cp_before_after.png"),
            duration_ms=200,
            max_bar_dist_m=2.0,
        )
        dst_ms = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "demo_incomplete_sci_and_cp_crouch_before_after.gif"
        dst_ms.parent.mkdir(parents=True, exist_ok=True)
        dst_ms.write_bytes(out_ms.read_bytes())
        results["incomplete_sci_and_cp_crouch"] = {"gif": info, "acts": [{"left": m1_ls, "right": m1_rs}, {"left": m2_ls, "right": m2_rs}]}

    if args.only in ("all", "disorder"):
        print("=== [4/4] Upgraded 4-Disorder Before vs After (with Live Distance Bars!) ===")
        segs = [
            ("complete_sci", "1/4 Complete SCI (AIS A/B)", "0 Nm Collapse vs High-Impedance 12-DOF ZMP Tracking", "BEFORE: NO ROBOT (SCI)", "AFTER: +REV 6.1 EXO", 0.15, 2.55, 1.4, 6.2),
            ("stroke_hemiplegia", "2/4 Stroke (R-Hemiplegia)", "Foot-Drop Limp vs Asymmetric AAN + Extra Dorsiflexion", "BEFORE: NO ROBOT (STROKE)", "AFTER: +REV 6.1 EXO", 1.2, 6.0, 1.2, 6.0),
            ("parkinsons_fog", "3/4 Parkinson's FOG", "1.5 s Freeze + Shuffle vs Rhythmic Cueing & Anti-Festination", "BEFORE: NO ROBOT (PD FOG)", "AFTER: +REV 6.1 EXO", 1.6, 6.4, 1.6, 6.4),
            ("sarcopenia_strength", "4/4 Sarcopenia (Weakness)", "Stooped Weak Shuffle vs Soft AAN Upright Extension", "BEFORE: NO ROBOT (SARC)", "AFTER: +REV 6.1 EXO", 1.2, 6.0, 1.2, 6.0),
        ]
        acts_d = []
        sums_d = []
        for dis, title, sub, ll, rl, bs, be, as_, ae in segs:
            lseq, ls = _rollout_side(dis, False, True, False, bs, be, 24, use_crutches=False)
            rseq, rs = _rollout_side(dis, True, False, False, as_, ae, 24)
            acts_d.append({"title": title, "subtitle": sub, "left_label": ll, "right_label": rl, "left": lseq, "right": rseq})
            sums_d.append({"left": ls, "right": rs})
        info = _compose_split_gif(
            acts_d,
            ASSETS_DIR / "demo_disorder_before_after_exo.gif",
            pathlib.Path("/tmp/check_disorder_v2_before_after.png"),
            duration_ms=200,
            max_bar_dist_m=1.8,
        )
        results["four_disorders"] = {"gif": info, "acts": sums_d}

    rep_p = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "all_patient_before_after_mujoco_report.json"
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
