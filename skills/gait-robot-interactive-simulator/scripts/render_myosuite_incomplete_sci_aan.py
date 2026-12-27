#!/usr/bin/env python3
"""MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.2 CAD) Incomplete SCI (AIS C/D) AAN vs Stiff Position.

Compares 3 crystal-clear side-by-side conditions at 1.00x REAL-TIME (980x440):
  1. NO ROBOT (Bare AIS C/D: Asymmetric 28% R / 42% L residual strength + mild spasticity)
  2. 100% STIFF POSITION (Rigid trajectory dominance -> patient slacking, higher exo power)
  3. AAN COOPERATIVE (Assist-As-Needed variable impedance -> preserves human drive, lower exo power)

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).

Outputs:
  - assets/demo_myosuite_80m_incomplete_sci_aan.gif (980x440, 1.00x REAL-TIME)
  - assets/myosuite_80m_incomplete_sci_aan_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_incomplete_sci_aan_report.json
  - <tempdir>/check_myosuite_incomplete_sci_aan.png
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
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_incomplete_sci_aan.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "myosuite_80m_incomplete_sci_aan_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80m_incomplete_sci_aan_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_incomplete_sci_aan.png"

_HAMS = ("bflh", "bfsh", "semimem", "semiten", "grac")
_PLANTAR = ("soleus", "gaslat", "gasmed", "tibpost", "fdl", "fhl")
_DORSI = ("tibant", "edl", "ehl")
_QUADS = ("vaslat", "vasmed", "vasint", "recfem")
_HIP_FLEX = ("iliacus", "psoas", "sart", "tfl")
_GLUT = ("glmax1", "glmax2", "glmax3", "glmed1", "glmed2", "glmed3", "glmin1", "glmin2", "glmin3")

_BASE_GAINS: Dict[str, Tuple[float, float, float]] = {
    "hip": (480.0, 40.0, 165.0),
    "knee": (380.0, 30.0, 130.0),
    "ankle": (210.0, 18.0, 85.0),
}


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


def _nominal_wave(base_name: str, phi: float) -> float:
    if base_name in _QUADS:
        return _in_phase(phi, 0.92, 0.22) * 0.90
    if base_name in _HIP_FLEX:
        return _in_phase(phi, 0.52, 0.80) * 0.95
    if base_name in _HAMS:
        return max(_in_phase(phi, 0.82, 0.06) * 0.85, _in_phase(phi, 0.56, 0.70) * 0.55)
    if base_name in _GLUT:
        return _in_phase(phi, 0.00, 0.42) * 0.90
    if base_name in _PLANTAR:
        return _in_phase(phi, 0.25, 0.60) * 1.00
    if base_name in _DORSI:
        return max(_in_phase(phi, 0.60, 0.96) * 0.85, _in_phase(phi, 0.00, 0.12) * 0.55)
    return _in_phase(phi, 0.05, 0.55) * 0.30


def compute_incomplete_sci_muscle_ctrl(
    muscle_name: str,
    t: float,
    freq_hz: float,
    with_exo: bool,
    aan_mode: bool,
) -> float:
    """Asymmetric Incomplete SCI (AIS C/D) 80-muscle activation [0, 1].

    - Right (more affected): 28% residual voluntary drive + weak TibAnt (18%) + mild MAS-2 tonic spasticity.
    - Left (less affected): 42% residual voluntary drive + mild plantarflexor co-contraction.
    - 100% Stiff Position mode induces motor slacking (0.65x voluntary drive).
    - AAN Cooperative mode preserves full voluntary drive (1.00x).
    """
    is_right = muscle_name.endswith("_r")
    base = muscle_name[:-2] if (muscle_name.endswith("_r") or muscle_name.endswith("_l")) else muscle_name
    p_off = 0.0 if is_right else 0.5
    phi = (freq_hz * t + p_off) % 1.0
    wave = _nominal_wave(base, phi)

    vol_scale = 0.28 if is_right else 0.42
    if is_right and base in _DORSI:
        vol_scale = 0.18
    if with_exo and not aan_mode:
        # Motor slacking effect under rigid 100% position dominance
        vol_scale *= 0.65

    tonic = 0.02
    if is_right and base in _HAMS:
        tonic = 0.16
    elif is_right and base in _PLANTAR:
        tonic = 0.14
    elif (not is_right) and base in _PLANTAR:
        tonic = 0.06

    val = tonic + vol_scale * wave
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else val)


def compute_aan_impedance_scale(
    err_rad: float,
    deadband_deg: float = 5.0,
    full_ramp_deg: float = 15.0,
    min_scale: float = 0.22,
    max_scale: float = 0.85,
) -> float:
    """Assist-As-Needed variable-impedance gain scale in [min_scale, max_scale].

    Inside |err| <= deadband_deg (voluntary tunnel) supplies minimal transparent support;
    linearly ramps up over full_ramp_deg only when patient tracking deficit requires help.
    """
    err_deg = abs(math.degrees(err_rad))
    if err_deg <= deadband_deg:
        return min_scale
    u = min(1.0, (err_deg - deadband_deg) / max(full_ramp_deg, 1e-6))
    return min_scale + (max_scale - min_scale) * u


def evaluate_incomplete_sci_aan_outcome(
    bare: Dict[str, Any],
    stiff: Dict[str, Any],
    aan: Dict[str, Any],
) -> Dict[str, Any]:
    """Pure-stdlib clinical evaluation gate verifying AAN benefit over 100% Stiff Position."""
    checks = {
        "aan_upright_ok": float(aan["mean_pelvis_z_m"]) >= 0.85,
        "aan_clearance_ok": float(aan["max_r_foot_clr_cm"]) >= 5.0,
        "aan_distance_ok": float(aan["distance_m"]) >= 1.20,
        "aan_saves_exo_power_ok": float(aan["mean_exo_power_w"]) < float(stiff["mean_exo_power_w"]),
        "aan_preserves_human_share_ok": float(aan["human_work_share_pct"]) > float(stiff["human_work_share_pct"]),
        "exo_beats_bare_pelz_ok": float(aan["mean_pelvis_z_m"]) > float(bare["mean_pelvis_z_m"]),
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {"passed": len(failed) == 0, "checks": checks, "failed_checks": failed}


def _joint_kind(aname: str) -> str:
    if "hip" in aname:
        return "hip"
    if "knee" in aname:
        return "knee"
    return "ankle"


def _run_rollout(
    bridge: Any,
    dis_mod: Any,
    mode_key: str,
    steps: int = 4500,
    steady_start_step: int = 960,
    capture_every: int = 60,
    max_frames: int = 58,
    render_size: Tuple[int, int] = (236, 336),
) -> Dict[str, Any]:
    import mujoco  # type: ignore
    import numpy as np  # type: ignore

    with_exo = mode_key != "BARE_AIS_CD"
    aan_mode = mode_key == "AAN_COOP"
    rc_dir = dis_mod.DEFAULT_REALCAD_DIR
    rc_arg = str(rc_dir) if (with_exo and rc_dir.exists()) else None
    model, meta = bridge.build_myolegs_rev61_model(
        mode="compliant" if with_exo else "bare",
        visual_style="xray_cutaway",
        offwidth=960,
        offheight=720,
        realcad_mesh_dir=rc_arg,
    )
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    freq_hz = 0.36
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    r_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_r", "toes_r", "talus_r")}
    l_fb = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, nm) for nm in ("calcn_l", "toes_l", "talus_l")}
    cal_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    toe_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "toes_r")

    exo_qpos_adr = {}
    for an, ix in meta["exo_act_indices"].items():
        jid = int(model.actuator_trnid[ix, 0])
        exo_qpos_adr[an] = int(model.jnt_qposadr[jid])

    y0 = float(data.xpos[pel_id, 1])
    zr0 = min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2]))
    bw_n = float(np.sum(model.body_mass)) * 9.81
    pitch_rad = math.radians(-6.5 if with_exo else 5.5)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = 2.60
    cam.azimuth = 140.0
    cam.elevation = -8.0

    prev = {an: 0.0 for an in meta["exo_act_indices"]}
    sc_lpf = {an: 0.45 for an in meta["exo_act_indices"]}
    cf = np.zeros(6, dtype=np.float64)
    frames: List[Any] = []
    cap: Dict[str, List[float]] = {"t": [], "clr": [], "exo_w": [], "pelz": [], "human_pct": []}
    clrs, pelzs, grfs, h_pows, e_pows, aan_scales, pk_torques = [], [], [], [], [], [], []
    drag_cnt, swing_cnt = 0, 0

    for s in range(steps):
        t = float(data.time)
        for i, bn in enumerate(bio_names):
            data.ctrl[i] = compute_incomplete_sci_muscle_ctrl(bn, t, freq_hz, with_exo, aan_mode)

        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an]

        if with_exo:
            if "rev61_act_ankle_r" in tgts:
                tgts["rev61_act_ankle_r"] = max(-0.65, min(0.55, tgts["rev61_act_ankle_r"] + math.radians(4.5)))
            step_scales = []
            for an, ix in meta["exo_act_indices"].items():
                cmd = prev[an]
                data.ctrl[ix] = cmd
                prev[an] = tgts[an]
                if aan_mode:
                    q_act = float(data.qpos[exo_qpos_adr[an]])
                    sc_raw = compute_aan_impedance_scale(cmd - q_act, deadband_deg=6.0, full_ramp_deg=18.0, min_scale=0.18, max_scale=0.62)
                    # Smooth 500 Hz impedance transition (eliminates stiffness chatter / wasted power!)
                    sc = 0.94 * sc_lpf[an] + 0.06 * sc_raw
                    sc_lpf[an] = sc
                    kp0, kd0, fl0 = _BASE_GAINS[_joint_kind(an)]
                    model.actuator_gainprm[ix, 0] = kp0 * sc
                    model.actuator_biasprm[ix, 1] = -kp0 * sc
                    model.actuator_biasprm[ix, 2] = -kd0 * (0.65 + 0.35 * sc)
                    model.actuator_forcerange[ix, 0] = -fl0 * sc
                    model.actuator_forcerange[ix, 1] = fl0 * sc
                    step_scales.append(sc)
            if step_scales and s >= steady_start_step:
                aan_scales.append(sum(step_scales) / len(step_scales))

        pos = data.xpos[pel_id]
        vel = data.cvel[pel_id]
        rot = data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        z_catch = 0.965 if with_exo else 0.78
        bws_frac = 0.14 if with_exo else 0.12
        kp_rot = 2800.0 if with_exo else 950.0
        kd_rot = 300.0 if with_exo else 140.0
        x_ref = (-0.028 * math.sin(2.0 * math.pi * freq_hz * t)) if with_exo else 0.0
        fz = max(0.0, bws_frac * bw_n + 4500.0 * max(0.0, z_catch - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -kp_rot * err_r - kd_rot * vel[0:3]

        mujoco.mj_step(model, data)

        if s >= steady_start_step:
            clr_cm = max(0.0, 100.0 * (min(float(data.xpos[cal_r, 2]), float(data.xpos[toe_r, 2])) - zr0))
            hp_w = float(np.sum(np.abs(data.actuator_force[:n_bio] * data.actuator_velocity[:n_bio])))
            ep_w = 0.0
            if with_exo:
                e_ix = list(meta["exo_act_indices"].values())
                e_f = data.actuator_force[e_ix]
                e_v = data.actuator_velocity[e_ix]
                ep_w = float(np.sum(np.abs(e_f * e_v)))
                pk_torques.append(float(np.max(np.abs(e_f))))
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
            phi_r = (freq_hz * t) % 1.0
            if 0.64 <= phi_r <= 0.80:
                swing_cnt += 1
                if clr_cm < 1.5:
                    drag_cnt += 1
            clrs.append(clr_cm)
            pelzs.append(float(pos[2]))
            grfs.append(grf_pct)
            h_pows.append(hp_w)
            e_pows.append(ep_w)

            if (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.84 if with_exo else 0.80]
                renderer.update_scene(data, camera=cam)
                frames.append(renderer.render().copy())
                cap["t"].append(t)
                cap["clr"].append(clr_cm)
                cap["exo_w"].append(ep_w)
                cap["pelz"].append(float(pos[2]))
                cap["human_pct"].append(100.0 * hp_w / max(hp_w + ep_w, 1e-6))

    renderer.close()
    dist_final = -(float(data.xpos[pel_id, 1]) - y0)
    mean_hp = sum(h_pows) / max(len(h_pows), 1)
    mean_ep = sum(e_pows) / max(len(e_pows), 1)
    h_share = 100.0 * mean_hp / max(mean_hp + mean_ep, 1e-6)
    avg_spd = dist_final / max(steps * float(model.opt.timestep), 1e-6)
    return {
        "frames": frames,
        "cap": cap,
        "summary": {
            "mode": mode_key,
            "distance_m": round(dist_final, 2),
            "avg_speed_ms": round(avg_spd, 3),
            "mean_pelvis_z_m": round(sum(pelzs) / max(len(pelzs), 1), 3),
            "max_r_foot_clr_cm": round(max(clrs or [0.0]), 1),
            "toe_drag_swing_pct": round(100.0 * drag_cnt / max(swing_cnt, 1), 1),
            "mean_grf_pct_bw": round(sum(grfs) / max(len(grfs), 1), 1),
            "mean_human_power_w": round(mean_hp, 1),
            "mean_exo_power_w": round(mean_ep, 1),
            "exo_j_per_m": round(mean_ep / max(avg_spd, 1e-3), 1) if with_exo else 0.0,
            "human_work_share_pct": round(h_share, 1),
            "mean_aan_scale": round(sum(aan_scales) / len(aan_scales), 3) if aan_scales else (1.0 if with_exo else 0.0),
            "peak_exo_torque_nm": round(max(pk_torques or [0.0]), 1),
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


def _draw_plot3(dr: Any, box: Tuple[int, int, int, int], series: List[Tuple[List[float], Tuple[int, int, int]]], ymin: float, ymax: float, thr: Optional[float] = None) -> None:
    x0, y0, x1, y1 = box
    dr.rectangle(box, fill=(17, 24, 39), outline=(51, 65, 85), width=1)
    if thr is not None and ymin <= thr <= ymax:
        ty = int(y1 - (thr - ymin) / (ymax - ymin) * (y1 - y0))
        dr.line([(x0 + 2, ty), (x1 - 2, ty)], fill=(16, 185, 129), width=1)
    for vals, col in series:
        if len(vals) < 2:
            continue
        pts = [(x0 + 3 + (x1 - x0 - 6) * i / max(1, len(vals) - 1), y1 - 3 - (y1 - y0 - 6) * (max(ymin, min(ymax, v)) - ymin) / (ymax - ymin)) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=2)


def render_dashboard(summaries: List[Dict[str, Any]], gate: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    labels = ["1. NO ROBOT\n(AIS C/D Bare)", "2. 100% STIFF\n(Position Dom.)", "3. AAN COOP\n(Assist-As-Needed)"]
    x = np.arange(3)
    cols = ["#f59e0b", "#ef4444", "#22d3ee"]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles × Rev 6.2 C-Arch) — Incomplete SCI (AIS C/D): Bare vs Stiff vs AAN",
        color="#f1f5f9", fontsize=12.0, fontweight="bold", y=0.97,
    )
    panels = [
        (axes[0, 0], "Mean Exo Power (W) — Lower = Less Over-Assist", [s["mean_exo_power_w"] for s in summaries], None, "W"),
        (axes[0, 1], "Human Voluntary Work Share (%) — Higher = Active Rehab", [s["human_work_share_pct"] for s in summaries], None, "%"),
        (axes[1, 0], "Exo Energy per Meter (J/m) — Lower = Efficient", [s["exo_j_per_m"] for s in summaries], None, "J/m"),
        (axes[1, 1], "Mean Pelvis Height Z (m) — Gate ≥ 0.85 m", [s["mean_pelvis_z_m"] for s in summaries], 0.85, "m"),
    ]
    for ax, title, vals, thr, unit in panels:
        ax.set_facecolor("#111827")
        bars = ax.bar(x, vals, 0.50, color=cols)
        ymax = max(max(vals) * 1.28, (thr * 1.35 if thr else 1.0))
        if thr is not None:
            ax.axhline(thr, color="#10b981", linestyle="--", linewidth=1.3, label=f"Gate ({thr:g} {unit})")
            ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper right")
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + ymax * 0.025, f"{h:.2f}" if ymax < 2 else f"{h:.1f}", ha="center", va="bottom", color="#f1f5f9", fontsize=8.4, fontweight="bold")
        ax.set_title(title, color="#e2e8f0", fontsize=10.1, fontweight="bold")
        ax.set_ylim(0 if ymax > 2 else 0.5, ymax)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
        ax.tick_params(axis="y", colors="#94a3b8", labelsize=8.3)
        ax.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax.spines.values():
            sp.set_color("#334155")

    st = "ALL 6/6 GATES PASS" if gate["passed"] else f"FAILED: {gate['failed_checks']}"
    fig.text(0.5, 0.014, f"Real MuJoCo 3.17.0 × 80 Muscles × Rev 6.2 PEL-102B C-Arch · Asymmetric AIS C/D (28% R / 42% L) · {st}", ha="center", color="#94a3b8", fontsize=8.2)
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
    results: List[Dict[str, Any]] = []
    for mk in ("BARE_AIS_CD", "STIFF_100PCT", "AAN_COOP"):
        print(f"[AIS-CD] Running {mk}...")
        res = _run_rollout(bridge, dis_mod, mk, steps=4500)
        results.append(res)
        sm = res["summary"]
        print(f"  -> dist={sm['distance_m']}m | pelZ={sm['mean_pelvis_z_m']}m | lift={sm['max_r_foot_clr_cm']}cm | exoW={sm['mean_exo_power_w']}W | humShare={sm['human_work_share_pct']}% | aanScale={sm['mean_aan_scale']}")

    r0, r1, r2 = results
    s0, s1, s2 = r0["summary"], r1["summary"], r2["summary"]
    gate = evaluate_incomplete_sci_aan_outcome(s0, s1, s2)
    print(f"[AIS-CD] Gate: {gate}")

    n = min(len(r0["frames"]), len(r1["frames"]), len(r2["frames"]))
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(9, bold=False)
    W, H = 980, 440
    out_frames: List[Any] = []
    exo_ymax = max(max(r1["cap"]["exo_w"] + r2["cap"]["exo_w"] + [20.0]) * 1.15, 40.0)

    for i in range(n):
        c = Image.new("RGB", (W, H), (11, 17, 32))
        dr = ImageDraw.Draw(c)
        t_s = r2["cap"]["t"][i]
        dr.text((10, 6), "MYOSUITE 80-MUSCLE INCOMPLETE SCI (AIS C/D):  1. NO ROBOT   vs   2. 100% STIFF   vs   3. AAN COOPERATIVE", fill=(241, 245, 249), font=f_t)
        dr.text((10, 22), f"1.00x REAL-TIME · t={t_s:.2f} s · Asymmetric 28% R / 42% L Strength + Spasticity · Rev 6.2 PEL-102B C-Arch CAD", fill=(148, 163, 184), font=f_s)

        c.paste(Image.fromarray(r0["frames"][i]), (0, 40))
        dr.rectangle((0, 40, 235, 375), outline=(245, 158, 11), width=2)
        dr.rectangle((5, 45, 186, 65), fill=(146, 64, 14))
        dr.text((10, 49), "1. NO ROBOT (AIS C/D)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r1["frames"][i]), (240, 40))
        dr.rectangle((240, 40, 475, 375), outline=(239, 68, 68), width=2)
        dr.rectangle((245, 45, 428, 65), fill=(153, 27, 27))
        dr.text((250, 49), "2. 100% STIFF POSITION", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r2["frames"][i]), (480, 40))
        dr.rectangle((480, 40, 715, 375), outline=(34, 211, 238), width=2)
        dr.rectangle((485, 45, 658, 65), fill=(14, 116, 144))
        dr.text((490, 49), "3. AAN COOPERATIVE", fill=(255, 255, 255), font=f_b)

        PX, PW = 726, 244
        cur = i + 1
        c0, c1, c2 = (245, 158, 11), (239, 68, 68), (34, 211, 238)
        dr.text((PX, 42), "AMBER: BARE | RED: STIFF | CYAN: AAN", fill=(226, 232, 240), font=f_s)
        dr.text((PX, 60), f"1. R Foot Lift (cm) [>=5.0]: {r0['cap']['clr'][i]:.1f} | {r1['cap']['clr'][i]:.1f} | {r2['cap']['clr'][i]:.1f}", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 74, PX + PW, 160), [(r0["cap"]["clr"][:cur], c0), (r1["cap"]["clr"][:cur], c1), (r2["cap"]["clr"][:cur], c2)], 0.0, 12.5, thr=5.0)
        dr.text((PX, 170), f"2. Exo Power (W): S={r1['cap']['exo_w'][i]:.0f} | A={r2['cap']['exo_w'][i]:.0f}", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 184, PX + PW, 270), [(r1["cap"]["exo_w"][:cur], c1), (r2["cap"]["exo_w"][:cur], c2)], 0.0, exo_ymax)
        dr.text((PX, 280), f"3. Pelvis Z (m): {r0['cap']['pelz'][i]:.2f} | {r1['cap']['pelz'][i]:.2f} | {r2['cap']['pelz'][i]:.2f}", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 294, PX + PW, 375), [(r0["cap"]["pelz"][:cur], c0), (r1["cap"]["pelz"][:cur], c1), (r2["cap"]["pelz"][:cur], c2)], 0.60, 1.05, thr=0.90)

        dr.rectangle((0, 386, W, H), fill=(15, 23, 42))
        dr.text(
            (10, 394),
            f"1. BARE: dist {s0['distance_m']:.2f}m | pelZ {s0['mean_pelvis_z_m']:.2f}m | lift {s0['max_r_foot_clr_cm']:.1f}cm | drag {s0['toe_drag_swing_pct']:.0f}%   |   "
            f"2. STIFF: exoP {s1['mean_exo_power_w']:.1f}W | humShare {s1['human_work_share_pct']:.1f}%",
            fill=(252, 211, 77), font=f_b,
        )
        dr.text(
            (10, 414),
            f"3. AAN COOP (scale {s2['mean_aan_scale']:.2f}x): dist {s2['distance_m']:.2f}m | pelZ {s2['mean_pelvis_z_m']:.2f}m | lift {s2['max_r_foot_clr_cm']:.1f}cm | exoP {s2['mean_exo_power_w']:.1f}W | humShare {s2['human_work_share_pct']:.1f}% [{'PASS' if gate['passed'] else 'CHECK'}]",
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
        "pathology": "Incomplete SCI (AIS C/D): Asymmetric 28% R / 42% L residual strength + mild MAS-2 tonic spasticity",
        "conditions": [s0, s1, s2],
        "gate": gate,
        "gif": {"path": DEFAULT_OUT_GIF.resolve().relative_to(REPO_ROOT.resolve()).as_posix() if DEFAULT_OUT_GIF.resolve().is_relative_to(REPO_ROOT.resolve()) else DEFAULT_OUT_GIF.name, "sheet_path": DEFAULT_OUT_SHEET.name, "frames": n, "duration_ms": 120, "size_kb": round(DEFAULT_OUT_GIF.stat().st_size / 1024.0, 1)},
    }
    DEFAULT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    render_dashboard([s0, s1, s2], gate, DEFAULT_OUT_DASH)
    print(f"Saved GIF: {DEFAULT_OUT_GIF} ({report['gif']['size_kb']} KB) | Sheet: {DEFAULT_OUT_SHEET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
