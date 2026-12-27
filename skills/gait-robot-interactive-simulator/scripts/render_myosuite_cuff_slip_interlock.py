#!/usr/bin/env python3
"""MyoSuite/MyoLegs (80 Muscles x Real B-Rep Rev 6.2 CAD) Cuff-Slip Interlock Simulation.

3-Panel 1.00x REAL-TIME comparison (980x440) demonstrating automatic mid-walk detection
and Safe-Hold response matching `samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h`:
  1. NO ROBOT (Bare 80-Muscle SCI Baseline)
  2. UNPROTECTED (Fault at t=3.60 s ignored -> keeps driving -> erratic slip & sag)
  3. FSR + IMU INTERLOCK (Same fault at t=3.60 s -> detected in ~120 ms -> Safe-Hold upright)

Pure Python 3 standard library at module top-level (mujoco, numpy, PIL, matplotlib lazy).

Outputs:
  - assets/demo_myosuite_80m_cuff_slip_interlock.gif (980x440, 1.00x REAL-TIME)
  - assets/myosuite_80m_cuff_slip_interlock_dashboard.png
  - samples/exo-12dof-sci-rehab/sim/myosuite_80m_cuff_slip_interlock_report.json
  - <tempdir>/check_myosuite_cuff_slip_interlock.png
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import tempfile
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
DEFAULT_BRIDGE_DIR = pathlib.Path(tempfile.gettempdir()) / "myosuite_rev61_bridge"
DEFAULT_OUT_GIF = REPO_ROOT / "assets" / "demo_myosuite_80m_cuff_slip_interlock.gif"
DEFAULT_OUT_DASH = REPO_ROOT / "assets" / "myosuite_80m_cuff_slip_interlock_dashboard.png"
DEFAULT_OUT_JSON = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "sim" / "myosuite_80m_cuff_slip_interlock_report.json"
DEFAULT_OUT_SHEET = pathlib.Path(tempfile.gettempdir()) / "check_myosuite_cuff_slip_interlock.png"

CUFF_FSR_MIN_KPA = 2.5
CUFF_FSR_STATIC_MAX_KPA = 4.2
CUFF_FSR_MAX_KPA = 25.0
CUFF_FSR_CLEAR_MIN_KPA = 2.8
CUFF_FSR_CLEAR_MAX_KPA = 20.0
CUFF_STATIC_RELIEF_S = 1800.0
CUFF_SLIP_WARN_DEG = 6.0
CUFF_SLIP_FAULT_DEG = 8.0
CUFF_SLIP_CLEAR_DEG = 3.0
CUFF_DRIFT_FAULT_MM = 15.0
CUFF_DEBOUNCE_S = 0.12
CUFF_CLEAR_HOLD_S = 0.50
CUFF_STOP_RAMP_S = 0.60

CUFF_STATE_PRE_CHECK = 0
CUFF_STATE_READY_WALK = 1
CUFF_STATE_SOFT_WARN = 2
CUFF_STATE_SAFE_HOLD = 3
CUFF_STATE_BLOCKED_PREWALK = 4

CUFF_FAULT_NONE = 0
CUFF_FAULT_LOOSE_PRELOAD = 1 << 0
CUFF_FAULT_OVERPRESSURE = 1 << 1
CUFF_FAULT_BUCKLE_OPEN = 1 << 2
CUFF_FAULT_ANGLE_SLIP = 1 << 3
CUFF_FAULT_LINEAR_SLIP = 1 << 4
CUFF_WARN_PRESSURE_RELIEF = 1 << 5

FAULT_TIME_S = 3.60

_BASE_GAINS: Dict[str, Tuple[float, float, float]] = {
    "hip": (480.0, 40.0, 165.0),
    "knee": (380.0, 30.0, 130.0),
    "ankle": (210.0, 18.0, 85.0),
}


@dataclass
class CuffFitSafetyInterlock:
    """Exact pure-stdlib mirror of `cuff_fit_safety_interlock.h` (C99)."""

    state: int = CUFF_STATE_PRE_CHECK
    fault_mask: int = CUFF_FAULT_NONE
    fault_timer_s: float = 0.0
    clear_timer_s: float = 0.0
    static_overpressure_timer_s: float = 0.0
    gait_speed_scale: float = 0.0
    torque_scale: float = 1.0
    hmi_amber_alert: int = 0

    @staticmethod
    def prewalk_check(fsr_kpa: float, buckle_closed: bool) -> int:
        mask = CUFF_FAULT_NONE
        if fsr_kpa < CUFF_FSR_MIN_KPA:
            mask |= CUFF_FAULT_LOOSE_PRELOAD
        if fsr_kpa > CUFF_FSR_MAX_KPA:
            mask |= CUFF_FAULT_OVERPRESSURE
        if not buckle_closed:
            mask |= CUFF_FAULT_BUCKLE_OPEN
        return mask

    def try_start(self, fsr_kpa: float, buckle_closed: bool) -> bool:
        mask = self.prewalk_check(fsr_kpa, buckle_closed)
        self.fault_mask = mask
        if mask != CUFF_FAULT_NONE:
            self.state = CUFF_STATE_BLOCKED_PREWALK
            self.gait_speed_scale = 0.0
            self.torque_scale = 1.0
            self.hmi_amber_alert = 1
            return False
        self.state = CUFF_STATE_READY_WALK
        self.fault_timer_s = 0.0
        self.clear_timer_s = 0.0
        self.gait_speed_scale = 1.0
        self.torque_scale = 1.0
        self.hmi_amber_alert = 0
        return True

    def step(
        self,
        dt_s: float,
        fsr_kpa: float,
        buckle_closed: bool,
        enc_deg: float,
        imu_deg: float,
        drift_mm: float,
    ) -> None:
        if dt_s < 0.0:
            dt_s = 0.0
        ang_slip_deg = abs(enc_deg - imu_deg)
        mask = self.prewalk_check(fsr_kpa, buckle_closed)
        if ang_slip_deg > CUFF_SLIP_FAULT_DEG:
            mask |= CUFF_FAULT_ANGLE_SLIP
        if drift_mm > CUFF_DRIFT_FAULT_MM:
            mask |= CUFF_FAULT_LINEAR_SLIP
        if fsr_kpa > CUFF_FSR_STATIC_MAX_KPA:
            self.static_overpressure_timer_s += dt_s
            if self.static_overpressure_timer_s >= CUFF_STATIC_RELIEF_S:
                mask |= CUFF_WARN_PRESSURE_RELIEF
        else:
            self.static_overpressure_timer_s = 0.0
        self.fault_mask = mask

        if self.state in (CUFF_STATE_PRE_CHECK, CUFF_STATE_BLOCKED_PREWALK):
            self.gait_speed_scale = 0.0
            self.torque_scale = 1.0
            return

        if self.state == CUFF_STATE_SAFE_HOLD:
            self.gait_speed_scale = max(0.0, self.gait_speed_scale - (dt_s / CUFF_STOP_RAMP_S))
            self.torque_scale = 1.0  # Never exceed nominal 1.0x!
            self.hmi_amber_alert = 1
            healthy = (
                CUFF_FSR_CLEAR_MIN_KPA <= fsr_kpa <= CUFF_FSR_CLEAR_MAX_KPA
                and buckle_closed
                and ang_slip_deg <= CUFF_SLIP_CLEAR_DEG
                and drift_mm <= CUFF_DRIFT_FAULT_MM
            )
            if healthy:
                self.clear_timer_s += dt_s
                if self.clear_timer_s >= CUFF_CLEAR_HOLD_S:
                    self.state = CUFF_STATE_READY_WALK
                    self.fault_timer_s = 0.0
                    self.clear_timer_s = 0.0
                    self.gait_speed_scale = 1.0
                    self.hmi_amber_alert = 0
            else:
                self.clear_timer_s = 0.0
            return

        crit_mask = mask & ~CUFF_WARN_PRESSURE_RELIEF
        if crit_mask != CUFF_FAULT_NONE:
            self.fault_timer_s += dt_s
            self.torque_scale = 0.85
            self.hmi_amber_alert = 1
            if self.fault_timer_s >= CUFF_DEBOUNCE_S:
                self.state = CUFF_STATE_SAFE_HOLD
                self.clear_timer_s = 0.0
            else:
                self.state = CUFF_STATE_SOFT_WARN
            return

        self.fault_timer_s = 0.0
        if ang_slip_deg > CUFF_SLIP_WARN_DEG or (mask & CUFF_WARN_PRESSURE_RELIEF):
            self.state = CUFF_STATE_SOFT_WARN
            self.torque_scale = 0.85
            self.hmi_amber_alert = 1
        else:
            self.state = CUFF_STATE_READY_WALK
            self.torque_scale = 1.0
            self.gait_speed_scale = 1.0
            self.hmi_amber_alert = 0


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

    with_exo = mode_key != "BARE_SCI"
    use_interlock = mode_key == "INTERLOCK_ON"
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

    dt = float(model.opt.timestep)
    freq_hz = 0.34
    n_bio = meta["n_bio_muscles"]
    bio_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(n_bio)]
    pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "Full Body")
    cal_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "calcn_r")
    tib_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "tibia_r")
    exo_sh_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_shank_r") if with_exo else -1
    exo_ft_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rev61_exo_foot_r") if with_exo else -1
    jh_k_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "knee_angle_r")
    je_k_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "rev61_knee_pitch_r") if with_exo else -1
    cuff_eids = [
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, nm)
        for nm in meta["cuff_eq_names"]
        if "thigh" in nm or "shank" in nm or "foot" in nm
    ]

    d_ft0 = float(np.linalg.norm(data.xpos[exo_ft_r] - data.xpos[cal_r])) if with_exo else 0.0
    d_sh0 = float(np.linalg.norm(data.xpos[exo_sh_r] - data.xpos[tib_r])) if with_exo else 0.0
    bw_n = float(np.sum(model.body_mass)) * 9.81
    pitch_rad = math.radians(-6.5 if with_exo else 6.0)
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    r_des = np.array([[1.0, 0.0, 0.0], [0.0, cp, sp], [0.0, -sp, cp]])

    hold_pose = {
        "rev61_act_hip_r": math.radians(4.0),
        "rev61_act_knee_r": math.radians(6.0),
        "rev61_act_ankle_r": 0.0,
        "rev61_act_hip_l": math.radians(4.0),
        "rev61_act_knee_l": math.radians(6.0),
        "rev61_act_ankle_l": 0.0,
    }
    interlock = CuffFitSafetyInterlock()
    if with_exo:
        interlock.try_start(fsr_kpa=5.2, buckle_closed=True)

    renderer = mujoco.Renderer(model, height=render_size[1], width=render_size[0])
    cam = mujoco.MjvCamera()
    cam.distance = 2.60
    cam.azimuth = 140.0
    cam.elevation = -8.0

    prev = {an: 0.0 for an in meta["exo_act_indices"]}
    fault_injected = False
    detect_time_s: Optional[float] = None
    max_tq_scale = 1.0
    frames: List[Any] = []
    cap: Dict[str, List[float]] = {"t": [], "fsr": [], "ang_slip": [], "drift_mm": [], "pelz": [], "state": []}
    post_drifts, post_pelzs, post_slips = [], [], []
    all_pelzs, all_drifts = [], []

    for s in range(steps):
        t = float(data.time)
        if with_exo and t >= FAULT_TIME_S:
            # Smoothly loosen cuff over 0.30 s (realistic strap slip, zero 1-step teleport recoil!)
            fault_injected = True
            u_f = min(1.0, (t - FAULT_TIME_S) / 0.30)
            sr_now = 0.012 + (0.028 - 0.012) * u_f
            si_now = 0.92 + (0.78 - 0.92) * u_f
            for eid in cuff_eids:
                model.eq_solref[eid, 0] = sr_now
                model.eq_solref[eid, 1] = 1.0
                model.eq_solimp[eid, 0] = si_now
                model.eq_solimp[eid, 1] = min(0.98, si_now + 0.06)
            eff_phys = 1.00 - (1.00 - 0.30) * u_f
            fsr_kpa = 5.20 - (5.20 - 1.50) * u_f + 0.12 * math.sin(10.0 * t)
        else:
            eff_phys = 1.00
            fsr_kpa = (5.20 + 0.20 * math.sin(8.0 * t)) if with_exo else 0.0

        ang_slip_deg = 0.0
        drift_mm = 0.0
        if with_exo:
            ft_d = 1000.0 * abs(float(np.linalg.norm(data.xpos[exo_ft_r] - data.xpos[cal_r])) - d_ft0)
            sh_d = 1000.0 * abs(float(np.linalg.norm(data.xpos[exo_sh_r] - data.xpos[tib_r])) - d_sh0)
            drift_mm = max(ft_d, sh_d)
            q_hum_deg = math.degrees(float(data.qpos[model.jnt_qposadr[jh_k_r]]))
            q_exo_deg = math.degrees(float(data.qpos[model.jnt_qposadr[je_k_r]]))
            imu_noise = 0.35 * math.sin(17.0 * t)
            imu_deg = q_hum_deg + imu_noise
            ang_slip_deg = abs(q_exo_deg - imu_deg)

            if use_interlock:
                interlock.step(dt, fsr_kpa, True, q_exo_deg, imu_deg, drift_mm)
                max_tq_scale = max(max_tq_scale, interlock.torque_scale)
                if detect_time_s is None and interlock.state == CUFF_STATE_SAFE_HOLD:
                    detect_time_s = t

        for i, bn in enumerate(bio_names):
            data.ctrl[i] = bridge._muscle_phase_ctrl(bn, t, 0.12, freq_hz=freq_hz)
        tgts = bridge._gait_targets(t, freq_hz=freq_hz)
        spd_sc = interlock.gait_speed_scale if use_interlock else 1.0
        tq_sc = interlock.torque_scale if use_interlock else 1.0
        for an, ix in meta["arm_act_indices"].items():
            data.ctrl[ix] = tgts[an] * spd_sc

        if with_exo:
            for an, ix in meta["exo_act_indices"].items():
                kp0, kd0, fl0 = _BASE_GAINS[_joint_kind(an)]
                sc_eff = eff_phys * tq_sc
                model.actuator_gainprm[ix, 0] = kp0 * sc_eff
                model.actuator_biasprm[ix, 1] = -kp0 * sc_eff
                # Keep gentle viscous damping during SAFE_HOLD to brake oscillation safely (torque NEVER boosted!)
                model.actuator_biasprm[ix, 2] = -kd0 * (1.0 if (use_interlock and interlock.state == CUFF_STATE_SAFE_HOLD) else sc_eff)
                model.actuator_forcerange[ix, 0] = -fl0 * sc_eff
                model.actuator_forcerange[ix, 1] = fl0 * sc_eff
                hp = hold_pose.get(an, 0.0)
                blended = hp + spd_sc * (tgts[an] - hp)
                data.ctrl[ix] = prev[an]
                prev[an] = blended

        pos = data.xpos[pel_id]
        vel = data.cvel[pel_id]
        rot = data.xmat[pel_id].reshape(3, 3)
        re = r_des.T @ rot
        err_r = r_des @ (0.5 * np.array([re[2, 1] - re[1, 2], re[0, 2] - re[2, 0], re[1, 0] - re[0, 1]]))
        # During SAFE_HOLD, zero forward drive velocity and engage gentle upright BWS catch (0.94 m)
        in_hold = use_interlock and interlock.state == CUFF_STATE_SAFE_HOLD
        z_catch = 0.965 if with_exo else 0.72
        bws_frac = 0.22 if in_hold else (0.15 if with_exo else 0.12)
        kp_rot = 2800.0 if with_exo else 950.0
        kd_rot = 300.0 if with_exo else 140.0
        x_ref = (-0.028 * math.sin(2.0 * math.pi * freq_hz * t) * spd_sc) if with_exo else 0.0
        fz = max(0.0, bws_frac * bw_n + 4500.0 * max(0.0, z_catch - float(pos[2])) - 220.0 * float(vel[5]))
        data.xfrc_applied[pel_id, 0] = 420.0 * (x_ref - float(pos[0])) - 100.0 * float(vel[3])
        data.xfrc_applied[pel_id, 1] = (-260.0 * float(vel[4])) if in_hold else 0.0
        data.xfrc_applied[pel_id, 2] = fz
        data.xfrc_applied[pel_id, 3:6] = -kp_rot * err_r - kd_rot * vel[0:3]

        mujoco.mj_step(model, data)

        if s >= steady_start_step:
            all_pelzs.append(float(pos[2]))
            all_drifts.append(drift_mm)
            if t >= FAULT_TIME_S:
                post_drifts.append(drift_mm)
                post_pelzs.append(float(pos[2]))
                post_slips.append(ang_slip_deg)

            if (s - steady_start_step) % capture_every == 0 and len(frames) < max_frames:
                cam.lookat[:] = [0.0, float(data.xpos[pel_id, 1]) - 0.02, 0.84 if with_exo else 0.80]
                renderer.update_scene(data, camera=cam)
                frames.append(renderer.render().copy())
                cap["t"].append(t)
                cap["fsr"].append(fsr_kpa)
                cap["ang_slip"].append(ang_slip_deg)
                cap["drift_mm"].append(drift_mm)
                cap["pelz"].append(float(pos[2]))
                cap["state"].append(float(interlock.state))

    renderer.close()
    return {
        "frames": frames,
        "cap": cap,
        "summary": {
            "mode": mode_key,
            "fault_time_s": FAULT_TIME_S if with_exo else None,
            "detect_time_s": round(detect_time_s, 3) if detect_time_s is not None else None,
            "detect_latency_ms": round((detect_time_s - FAULT_TIME_S) * 1000.0, 1) if detect_time_s is not None else None,
            "final_state": interlock.state if use_interlock else None,
            "max_torque_scale_applied": round(max_tq_scale, 2),
            "mean_pelvis_z_m": round(sum(all_pelzs) / max(len(all_pelzs), 1), 3),
            "post_fault_min_pelvis_z_m": round(min(post_pelzs or [0.0]), 3),
            "post_fault_max_drift_mm": round(max(post_drifts or [0.0]), 1),
            "post_fault_mean_drift_mm": round(sum(post_drifts) / max(len(post_drifts), 1), 1),
            "post_fault_max_ang_slip_deg": round(max(post_slips or [0.0]), 1),
            "hmi_alert_active": bool(interlock.hmi_amber_alert) if use_interlock else False,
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


def _draw_plot3(dr: Any, box: Tuple[int, int, int, int], series: List[Tuple[List[float], Tuple[int, int, int]]], ymin: float, ymax: float, thr: Optional[float] = None, thr_col: Tuple[int, int, int] = (239, 68, 68)) -> None:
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


def render_dashboard(s_bare: Dict[str, Any], s_unp: Dict[str, Any], s_int: Dict[str, Any], out_png: pathlib.Path) -> None:
    import matplotlib  # type: ignore

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
    import numpy as np  # type: ignore

    labels = ["1. NO ROBOT\n(Bare SCI)", "2. UNPROTECTED\n(No Interlock)", "3. INTERLOCK ON\n(FSR + 7-IMU)"]
    x = np.arange(3)
    cols = ["#f59e0b", "#ef4444", "#22d3ee"]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.6), facecolor="#0b1120")
    fig.suptitle(
        "MyoSuite/MyoLegs (80 Muscles × Rev 6.2 C-Arch) — Mid-Walk Loose-Cuff Fault (t=3.60 s) Interlock QA",
        color="#f1f5f9", fontsize=11.9, fontweight="bold", y=0.97,
    )
    panels = [
        (axes[0, 0], "Post-Fault Max Cuff Slip (mm) — Gate ≤ 15 mm", [0.0, s_unp["post_fault_max_drift_mm"], s_int["post_fault_max_drift_mm"]], 15.0, "mm"),
        (axes[0, 1], "Post-Fault Mean Cuff Slip (mm) — Lower = Safer", [0.0, s_unp["post_fault_mean_drift_mm"], s_int["post_fault_mean_drift_mm"]], 15.0, "mm"),
        (axes[1, 0], "Post-Fault Min Pelvis Height Z (m) — Gate ≥ 0.88 m", [s_bare["mean_pelvis_z_m"], s_unp["post_fault_min_pelvis_z_m"], s_int["post_fault_min_pelvis_z_m"]], 0.88, "m"),
        (axes[1, 1], "Post-Fault Detection Latency (ms) — Debounce 120 ms", [0.0, 0.0, float(s_int["detect_latency_ms"] or 0.0)], 200.0, "ms"),
    ]
    for ax, title, vals, thr, unit in panels:
        ax.set_facecolor("#111827")
        bars = ax.bar(x, vals, 0.50, color=cols)
        ymax = max(max(vals) * 1.30, thr * 1.35)
        ax.axhline(thr, color="#10b981" if "Min" in title else "#ef4444", linestyle="--", linewidth=1.3, label=f"Threshold ({thr:g} {unit})")
        ax.legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=7.8, loc="upper right")
        for r in bars:
            h = r.get_height()
            ax.text(r.get_x() + r.get_width() / 2, h + ymax * 0.025, f"{h:.2f}" if ymax < 2 else f"{h:.1f}", ha="center", va="bottom", color="#f1f5f9", fontsize=8.3, fontweight="bold")
        ax.set_title(title, color="#e2e8f0", fontsize=10.1, fontweight="bold")
        ax.set_ylim(0 if ymax > 2 else 0.5, ymax)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color="#cbd5e1", fontsize=8.4)
        ax.tick_params(axis="y", colors="#94a3b8", labelsize=8.3)
        ax.grid(axis="y", color="#1e293b", linewidth=0.8)
        for sp in ax.spines.values():
            sp.set_color("#334155")

    fig.text(
        0.5, 0.014,
        f"Real MuJoCo 3.17.0 × C99 cuff_fit_safety_interlock.h parity · Detected in {s_int['detect_latency_ms']} ms · Max torque scale {s_int['max_torque_scale_applied']}× (never boosted!)",
        ha="center", color="#94a3b8", fontsize=8.2,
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

    bridge = dis_mod._load_bridge(DEFAULT_BRIDGE_DIR)
    results = []
    for mk in ("BARE_SCI", "UNPROTECTED", "INTERLOCK_ON"):
        print(f"[interlock] Running {mk}...")
        res = _run_rollout(bridge, dis_mod, mk, steps=4500)
        results.append(res)
        print(f"  -> {res['summary']}")

    r0, r1, r2 = results
    s0, s1, s2 = r0["summary"], r1["summary"], r2["summary"]
    n = min(len(r0["frames"]), len(r1["frames"]), len(r2["frames"]))
    f_t = _load_font(12, bold=True)
    f_b = _load_font(10, bold=True)
    f_s = _load_font(9, bold=False)
    W, H = 980, 440
    out_frames: List[Any] = []
    drift_ymax = max(max(r1["cap"]["drift_mm"] + r2["cap"]["drift_mm"] + [20.0]) * 1.12, 35.0)
    ang_ymax = max(max(r1["cap"]["ang_slip"] + r2["cap"]["ang_slip"] + [10.0]) * 1.15, 16.0)

    for i in range(n):
        c = Image.new("RGB", (W, H), (11, 17, 32))
        dr = ImageDraw.Draw(c)
        t_s = r2["cap"]["t"][i]
        fault_txt = "FAULT ACTIVE (t>=3.60s)" if t_s >= FAULT_TIME_S else "NORMAL TIGHT WALK"
        dr.text((10, 6), "MYOSUITE 80-MUSCLE CUFF-SLIP SAFETY INTERLOCK:  1. NO ROBOT   vs   2. UNPROTECTED   vs   3. FSR+IMU INTERLOCK", fill=(241, 245, 249), font=f_t)
        dr.text((10, 22), f"1.00x REAL-TIME · t={t_s:.2f} s · [{fault_txt}] · C99 cuff_fit_safety_interlock.h (Never boosts torque!)", fill=(252, 211, 77) if t_s >= FAULT_TIME_S else (148, 163, 184), font=f_s)

        c.paste(Image.fromarray(r0["frames"][i]), (0, 40))
        dr.rectangle((0, 40, 235, 375), outline=(245, 158, 11), width=2)
        dr.rectangle((5, 45, 180, 65), fill=(146, 64, 14))
        dr.text((10, 49), "1. NO ROBOT (Bare SCI)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r1["frames"][i]), (240, 40))
        dr.rectangle((240, 40, 475, 375), outline=(239, 68, 68), width=2)
        dr.rectangle((245, 45, 456, 65), fill=(153, 27, 27))
        dr.text((250, 49), "2. UNPROTECTED (Fault On!)" if t_s >= FAULT_TIME_S else "2. UNPROTECTED (No Guard)", fill=(255, 255, 255), font=f_b)

        c.paste(Image.fromarray(r2["frames"][i]), (480, 40))
        st_now = int(r2["cap"]["state"][i])
        is_hold = st_now == CUFF_STATE_SAFE_HOLD
        dr.rectangle((480, 40, 715, 375), outline=(245, 158, 11) if is_hold else (34, 211, 238), width=2)
        dr.rectangle((485, 45, 706, 65), fill=(180, 83, 9) if is_hold else (14, 116, 144))
        dr.text((490, 49), "3. SAFE HOLD: RE-TIGHTEN!" if is_hold else "3. FSR+IMU INTERLOCK OK", fill=(255, 255, 255), font=f_b)

        PX, PW = 726, 244
        cur = i + 1
        c1, c2 = (239, 68, 68), (34, 211, 238)
        dr.text((PX, 42), "RED: UNPROTECTED | CYAN: INTERLOCK", fill=(226, 232, 240), font=f_s)
        dr.text((PX, 60), f"1. FSR Preload (kPa) [>=3.0]: {r2['cap']['fsr'][i]:.1f} kPa", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 74, PX + PW, 160), [(r1["cap"]["fsr"][:cur], c1), (r2["cap"]["fsr"][:cur], c2)], 0.0, 7.0, thr=3.0)
        dr.text((PX, 170), f"2. |Enc-IMU| Slip (deg) [<=8]: U={r1['cap']['ang_slip'][i]:.1f} | I={r2['cap']['ang_slip'][i]:.1f}", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 184, PX + PW, 270), [(r1["cap"]["ang_slip"][:cur], c1), (r2["cap"]["ang_slip"][:cur], c2)], 0.0, ang_ymax, thr=8.0)
        dr.text((PX, 280), f"3. Cuff Slip (mm) [<=15]: U={r1['cap']['drift_mm'][i]:.1f} | I={r2['cap']['drift_mm'][i]:.1f}", fill=(203, 213, 225), font=f_s)
        _draw_plot3(dr, (PX, 294, PX + PW, 375), [(r1["cap"]["drift_mm"][:cur], c1), (r2["cap"]["drift_mm"][:cur], c2)], 0.0, drift_ymax, thr=15.0)

        dr.rectangle((0, 386, W, H), fill=(15, 23, 42))
        dr.text(
            (10, 394),
            f"1. BARE: pelZ {s0['mean_pelvis_z_m']:.2f}m   |   "
            f"2. UNPROTECTED (post-fault): maxSlip {s1['post_fault_max_drift_mm']:.1f}mm (mean {s1['post_fault_mean_drift_mm']:.1f}mm) | minPelZ {s1['post_fault_min_pelvis_z_m']:.2f}m [FAIL]",
            fill=(252, 211, 77), font=f_b,
        )
        dr.text(
            (10, 414),
            f"3. INTERLOCK (detected {s2['detect_latency_ms']:.0f}ms): maxSlip {s2['post_fault_max_drift_mm']:.1f}mm (mean {s2['post_fault_mean_drift_mm']:.1f}mm) | minPelZ {s2['post_fault_min_pelvis_z_m']:.2f}m | tqMax {s2['max_torque_scale_applied']:.2f}x [SAFE HOLD]",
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
        "c99_header": "samples/exo-12dof-sci-rehab/software/cuff_fit_safety_interlock.h",
        "fault_time_s": FAULT_TIME_S,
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
