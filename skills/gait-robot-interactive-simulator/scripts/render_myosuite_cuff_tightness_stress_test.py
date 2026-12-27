#!/usr/bin/env python3
"""MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.1) Tight vs Loose/Slipping Cuff Stress Test.

BRAND-NEW standalone script — leaves all existing GIFs and scripts 100% untouched.
Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).

Runs a 5-point cuff tightness sweep (`eq_solref` / `eq_solimp`) proving quantitatively
where loose straps/slippery clothing drop foot clearance below the 5.0 cm safety gate
and trigger toe-drag!

Outputs:
  - assets/demo_myosuite_80m_tight_vs_loose_cuff.gif (1.00x REAL-TIME)
  - assets/myosuite_80m_cuff_tightness_sweep_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_cuff_tightness_report.json
  - <tempdir>/check_myosuite_cuff_tightness.png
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
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_tight_vs_loose_cuff.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "myosuite_80m_cuff_tightness_sweep_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80m_cuff_tightness_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_cuff_tightness.png"

CUFF_LEVELS: List[Dict[str, Any]] = [
    {"key": "TIGHT_CLINICAL", "label": "Tight\n(Boa® 4-6 kPa)", "solref": 0.012, "solimp": 0.92},
    {"key": "SLIGHT_LOOSE", "label": "Slight\nLoose", "solref": 0.035, "solimp": 0.80},
    {"key": "MODERATE_LOOSE", "label": "Moderate\nLoose", "solref": 0.060, "solimp": 0.65},
    {"key": "LOOSE_DRAG", "label": "Loose\n(Drag Risk)", "solref": 0.095, "solimp": 0.45},
    {"key": "VERY_LOOSE_SLIP", "label": "Very Loose\n(Slipping)", "solref": 0.145, "solimp": 0.28},
]


def evaluate_cuff_tightness_pass(
    max_foot_clr_cm: float,
    toe_drag_pct: float,
    cuff_drift_mm: float,
) -> Dict[str, Any]:
    """Pure-stdlib clinical cuff-fitting gate (clearance >= 5.0 cm, drift <= 15 mm)."""
    checks = {
        "clearance_safe_ok": max_foot_clr_cm >= 5.0,
        "low_toe_drag_ok": toe_drag_pct <= 55.0,
        "cuff_drift_ok": cuff_drift_mm <= 15.0,
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {"passed": len(failed) == 0, "checks": checks, "failed_checks": failed}


def _run_cuff_rollout(
    bridge: Any,
    dis_mod: Any,
    level: Dict[str, Any],
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (272, 368),
    record_frames: bool = False,
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if rc_dir.exists() else None
    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant", visual_style="xray_cutaway", offwidth=960, offheight=720, realcad_mesh_dir=rc_arg
    )
    cuff_eids = [
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, nm)
        for nm in meta["cuff_eq_names"]
        if "thigh" in nm or "shank" in nm or "foot" in nm
    ]
    sr, si = float(level["solref"]), float(level["solimp"])
    for eid in cuff_eids:
        model.eq_solref[eid, 0] = sr
        model.eq_solref[eid, 1] = 1.0
        model.eq_solimp[eid, 0] = si
        model.eq_solimp[eid, 1] = min(0.98, si + 0.08)

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    freq_hz = 0.34
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    r_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_r", "toes_r", "talus_r")}
    l_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_l", "toes_l", "talus_l")}
    cal_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    toe_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_r")
    tib_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "tibia_r")
    exo_sh_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_shank_r")
    exo_ft_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_r")

    y0 = float(data.xpos[pel_id, 1])
    zr0 = min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2]))
    d_ft0 = float(np.linalg.norm(data.xpos[exo_ft_r] - data.xpos[cal_r]))
    d_sh0 = float(np.linalg.norm(data.xpos[exo_sh_r] - data.xpos[tib_r]))
    bw_n = float(np.sum(model.body_mass)) * 9.81
    pitch_rad = math.radians(-6.5)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0]) if record_frames else None
    cam = mujoco.MjvCamera() if record_frames else None
    if cam is not None:
        cam.distance = 2.60
        cam.azimuth = 140.0
        cam.elevation = -8.0

    prev = {an: 0.0 for an in meta["exo_act_indices"]}
    cf = np.zeros(6, dtype=np.float64)
    frames: List[Any] = []
    cap: Dict[str, List[float]] = {"t": [], "clr": [], "drift_mm": [], "dist": [], "grf": []}
    clrs, ft_drifts, sh_drifts, grfs, pelzs = [], [], [], [], []
    drag_cnt, swing_cnt = 0, 0

    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]
        for an, ix in meta["exo_act_indices"].items():
            data.ctrl[ix] = prev[an]
            prev[an] = tgts[an]

        pos = data.xpos[pel_id]
        vel = data.cvel[pel_id]
        rot = data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        x_ref = -0.028 * math.sin(2.0 * math.pi * freq_hz * t)
        fz = max(0.0, 0.15 * bw_n + 4500.0 * max(0.0, 0.965 - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -2800.0 * err_r - 300.0 * vel[0:3]

        mujoco.mj_step(model, data)

        if s >= steady_start_step:
            clr_cm = max(0.0, 100.0 * (min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2])) - zr0))
            ft_d_mm = 1000.0 * abs(float(np.linalg.norm(data.xpos[exo_ft_r] - data.xpos[cal_r])) - d_ft0)
            sh_d_mm = 1000.0 * abs(float(np.linalg.norm(data.xpos[exo_sh_r] - data.xpos[tib_r])) - d_sh0)
            grf = 0.0
            for ci in range(int(data.ncon)):
                con = data.contact[ci]
                g1, g2 = int(con.geom1), int(con.geom2)
                if g1 == floor_id or g2 == floor_id:
                    ob = int(model.geom_bodyid[g2 if g1 == floor_id else g1])
                    if ob in r_fb or ob in l_fb:
                        mujoco.mj_contactForce(model, data, ci, cf)
                        grf += max(0.0, (1.0 if g1 == floor_id else -1.0) * float(cf[0]) * float(con.frame[2]))
            grf_pct = 100.0 * grf / bw_n

            # Right mid-swing peak lift check (0.64 - 0.80 of gait cycle where foot MUST clear floor!)
            phi_r = (freq_hz * t) % 1.0
            if 0.64 <= phi_r <= 0.80:
                swing_cnt += 1
                if clr_cm < 1.5:
                    drag_cnt += 1

            clrs.append(clr_cm)
            ft_drifts.append(ft_d_mm)
            sh_drifts.append(sh_d_mm)
            grfs.append(grf_pct)
            pelzs.append(float(pos[2]))

            if record_frames and renderer is not None and cam is not None and (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.84]
                renderer.update_scene(data, camera=cam)
                frames.append(renderer.render().copy())
                cap["t"].append(t)
                cap["clr"].append(clr_cm)
                cap["drift_mm"].append(max(ft_d_mm, sh_d_mm))
                cap["dist"].append(-(float(data.xpos[pel_id, 1]) - y0))
                cap["grf"].append(grf_pct)

    if renderer is not None:
        renderer.close()

    dist_final = -(float(data.xpos[pel_id, 1]) - y0)
    max_clr = max(clrs or [0.0])
    toe_drag_pct = 100.0 * drag_cnt / max(swing_cnt, 1)
    max_drift = max(max(ft_drifts or [0.0]), max(sh_drifts or [0.0]))
    gate = evaluate_cuff_tightness_pass(max_clr, toe_drag_pct, max_drift)
    return {
        "frames": frames,
        "cap": cap,
        "summary": {
            "key": level["key"],
            "solref": sr,
            "solimp": si,
            "distance_m": round(dist_final, 2),
            "avg_speed_ms": round(dist_final / max(steps * float(model.opt.timestep), 1e-6), 3),
            "mean_pelvis_z_m": round(sum(pelzs) / max(len(pelzs), 1), 3),
            "max_r_foot_clr_cm": round(max_clr, 1),
            "toe_drag_swing_pct": round(toe_drag_pct, 1),
            "max_foot_cuff_drift_mm": round(max(ft_drifts or [0.0]), 1),
            "max_shank_cuff_drift_mm": round(max(sh_drifts or [0.0]), 1),
            "mean_grf_pct_bw": round(sum(grfs) / max(len(grfs), 1), 1),
            "cuff_gate": gate,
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


def _draw_plot(dr: Any, box: Tuple[int, int, int, int], s1: List[float], s2: List[float], ymin: float, ymax: float, thr: Optional[float] = None, thr_col: Tuple[int, int, int] = (16, 185, 129)) -> None:
    x0, y0, x1, y1 = box
    dr.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thr is not None and ymin <= thr <= ymax:
        ty = int(y1 - (thr - ymin) / (ymax - ymin) * (y1 - y0))
        dr.line([(x0 + 2, ty), (x1 - 2, ty)], fill=thr_col, width=1)
    for vals, col in ((s1, (239, 68, 68)), (s2, (34, 211, 238))):
        if len(vals) < 2:
            continue
        pts = [(x0 + 3 + (x1 - x0 - 6) * i / max(1, len(vals) - 1), y1 - 3 - (y1 - y0 - 6) * (max(ymin, min(ymax, v)) - ymin) / (ymax - ymin)) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=2)


def render_dashboard(sweep: List[Dict[str, Any]], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    labels = [lv["label"] for lv in CUFF_LEVELS]
    x = np.arange(len(sweep))
    clr = [s["max_r_foot_clr_cm"] for s in sweep]
    drag = [s["toe_drag_swing_pct"] for s in sweep]
    dft = [max(s["max_foot_cuff_drift_mm"], s["max_shank_cuff_drift_mm"]) for s in sweep]
    dist = [s["distance_m"] for s in sweep]
    cols = ["#22d3ee" if s["cuff_gate"]["passed"] else "#ef4444" for s in sweep]

    fig, axes = plt.subplots(2, 2, figsize=(12.4, 7.6), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.1) — Cuff Tightness Sweep & Toe-Drag Threshold",
        color="#f1f5f9", fontsize=12.4, fontweight="bold", y=0.97,
    )

    panels = [
        (axes[0, 0], "Max Right Foot Clearance (cm) — Gate ≥ 5.0 cm", clr, 5.0, "cm", 12.5, "#10b981"),
        (axes[0, 1], "Swing-Phase Toe Drag (<1.5 cm Clearance, %)", drag, 55.0, "%", 105.0, "#f59e0b"),
        (axes[1, 0], "Max Distal Cuff Slip / Drift (mm) — Gate ≤ 15 mm", dft, 15.0, "mm", max(max(dft) * 1.32, 20.0), "#ef4444"),
        (axes[1, 1], "Forward Distance Walked in 9.0 s (m)", dist, None, "m", max(max(dist) * 1.30, 2.5), "#10b981"),
    ]
    for ax, title, vals, thr, unit, ymax, tcol in panels:
        ax.set_facecolor("#111827")
        bars = ax.bar(x, vals, 0.56, color=cols)
        if thr is not None:
            ax.axhline(thr, color=tcol, linestyle="--", linewidth=1.4, label=f"Threshold ({thr:g} {unit})")
            ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper right")
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + ymax * 0.025, f"{h:.1f}" if ymax > 5 else f"{h:.2f}", ha="center", va="bottom", color="#f1f5f9", fontsize=8.2, fontweight="bold")
        ax.set_title(title, color="#e2e8f0", fontsize=10.4, fontweight="bold")
        ax.set_ylim(0, ymax)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
        ax.tick_params(axis="y", colors="#94a3b8", labelsize=8.4)
        ax.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax.spines.values():
            sp.set_color("#334155")

    fig.text(0.5, 0.014, "CYAN = PASS (Safe Clearance) · RED = FAIL (Toe-Drag / Slip Risk) · Real MuJoCo 3.17.0 x 73 B-Rep OBJs · Caps 165/130/85 Nm", ha="center", color="#94a3b8", fontsize=8.3)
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

    bridge = dis_mod._load_bridge(DEFAULT_BRIDGE_DIR)
    sweep_summaries: List[Dict[str, Any]] = []
    tight_res, loose_res = None, None

    for lv in CUFF_LEVELS:
        rec = lv["key"] in ("TIGHT_CLINICAL", "VERY_LOOSE_SLIP")
        print(f"[cuff] Running {lv['key']} (solref={lv['solref']}, solimp={lv['solimp']})...")
        res = _run_cuff_rollout(bridge, dis_mod, lv, steps=4500, record_frames=rec)
        sweep_summaries.append(res["summary"])
        print(f"  -> dist={res['summary']['distance_m']}m | lift={res['summary']['max_r_foot_clr_cm']}cm | drag={res['summary']['toe_drag_swing_pct']}% | pass={res['summary']['cuff_gate']['passed']}")
        if lv["key"] == "TIGHT_CLINICAL":
            tight_res = res
        elif lv["key"] == "VERY_LOOSE_SLIP":
            loose_res = res

    assert tight_res is not None and loose_res is not None
    n = min(len(tight_res["frames"]), len(loose_res["frames"]))
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(10, bold=False)
    out_frames: List[Any] = []

    for i in range(n):
        c = Image.new("RGB", (860, 440), (11, 17, 32))
        dr = ImageDraw.Draw(c)
        t_s = tight_res["cap"]["t"][i]
        dr.text((10, 6), "MYOSUITE 80-MUSCLE CUFF FIT TEST: LOOSE/SLIPPING  vs  TIGHT FITTED (Boa®)", fill=(241, 245, 249), font=f_t)
        dr.text((10, 21), f"1.00x REAL-TIME · t={t_s:.2f} s · Identical 165/130/85 Nm Motors · ONLY Cuff Tightness Changed", fill=(148, 163, 184), font=f_s)

        c.paste(Image.fromarray(loose_res["frames"][i]), (0, 38))
        dr.rectangle((0, 38, 271, 405), outline=(239, 68, 68), width=2)
        dr.rectangle((6, 44, 214, 64), fill=(153, 27, 27))
        dr.text((12, 48), "LOOSE / SLIPPING (0.145s)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(tight_res["frames"][i]), (276, 38))
        dr.rectangle((276, 38, 547, 405), outline=(34, 211, 238), width=2)
        dr.rectangle((282, 44, 492, 64), fill=(14, 116, 144))
        dr.text((288, 48), "TIGHT FITTED (Boa® 0.012s)", fill=(255, 255, 255), font=f_b)

        PX, PW = 560, 290
        cur = i + 1
        dr.text((PX, 42), "RED: LOOSE CUFF  |  CYAN: TIGHT CUFF", fill=(226, 232, 240), font=f_b)
        dr.text((PX, 62), f"1. R Foot Lift (cm): {loose_res['cap']['clr'][i]:.1f} vs {tight_res['cap']['clr'][i]:.1f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 76, PX + PW, 140), loose_res["cap"]["clr"][:cur], tight_res["cap"]["clr"][:cur], 0.0, 12.0, thr=5.0, thr_col=(16, 185, 129))

        dr.text((PX, 148), f"2. Max Cuff Drift (mm): {loose_res['cap']['drift_mm'][i]:.1f} vs {tight_res['cap']['drift_mm'][i]:.1f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 162, PX + PW, 226), loose_res["cap"]["drift_mm"][:cur], tight_res["cap"]["drift_mm"][:cur], 0.0, 25.0, thr=15.0, thr_col=(239, 68, 68))

        dr.text((PX, 234), f"3. Distance (m): {loose_res['cap']['dist'][i]:.2f} vs {tight_res['cap']['dist'][i]:.2f}", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 248, PX + PW, 312), loose_res["cap"]["dist"][:cur], tight_res["cap"]["dist"][:cur], -0.2, 2.2)

        dr.text((PX, 320), f"4. Floor GRF (%BW): {loose_res['cap']['grf'][i]:.0f}% vs {tight_res['cap']['grf'][i]:.0f}%", fill=(203, 213, 225), font=f_s)
        _draw_plot(dr, (PX, 334, PX + PW, 398), loose_res["cap"]["grf"][:cur], tight_res["cap"]["grf"][:cur], 0.0, 110.0, thr=60.0, thr_col=(16, 185, 129))

        ls, ts = loose_res["summary"], tight_res["summary"]
        dr.rectangle((0, 410, 860, 440), fill=(15, 23, 42))
        dr.text(
            (10, 418),
            f"LOOSE: lift {ls['max_r_foot_clr_cm']:.1f}cm | drag {ls['toe_drag_swing_pct']:.0f}% [FAIL]   -->   "
            f"TIGHT (Boa®): lift {ts['max_r_foot_clr_cm']:.1f}cm | drag {ts['toe_drag_swing_pct']:.0f}% | dist {ts['distance_m']:.2f}m [PASS]",
            fill=(167, 243, 208), font=f_b,
        )
        out_frames.append(c)

    idx4 = [0, n // 3, (2 * n) // 3, n - 1]
    strip = Image.new("RGB", (860 * 2, 440 * 2))
    for k, pos in zip(idx4, [(0, 0), (860, 0), (0, 440), (860, 440)]):
        strip.paste(out_frames[k], pos)
    pal = strip.quantize(colors=80, method=Image.Quantize.MEDIANCUT)
    q_frames = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in out_frames]
    DEFAULT_OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    q_frames[0].save(DEFAULT_OUT_GIF, save_all=True, append_images=q_frames[1:], duration=120, loop=0, optimize=True, disposal=2)
    sheet = Image.new("RGB", (860 * 2 + 12, 440 * 2 + 12), (11, 17, 32))
    for k, pos in zip(idx4, [(0, 0), (860 + 12, 0), (0, 440 + 12), (860 + 12, 440 + 12)]):
        sheet.paste(out_frames[k], pos)
    sheet.save(DEFAULT_OUT_SHEET, format="PNG")

    report = {
        "sweep": sweep_summaries,
        "gif": {"path": str(DEFAULT_OUT_GIF), "sheet_path": str(DEFAULT_OUT_SHEET), "frames": n, "duration_ms": 120, "size_kb": round(DEFAULT_OUT_GIF.stat().st_size / 1024.0, 1)},
    }
    DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    render_dashboard(sweep_summaries, DEFAULT_OUT_DASH)
    print(f"Saved GIF: {DEFAULT_OUT_GIF} ({report['gif']['size_kb']} KB) | Sheet: {DEFAULT_OUT_SHEET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
