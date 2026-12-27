#!/usr/bin/env python3
"""One-command Normal-Gait Correction Software Generator.

Synthesizes a complete, runnable, multi-language software bundle designed to
help patients with gait disorders walk closer to the normative healthy
Rancho Los Amigos 8-phase sagittal gait pattern:
  - config/robot_and_patient_spec.json
  - python/normal_gait_controller.py (zero-dep Before-vs-After closed-loop sim)
  - cpp/active_joint_controller.hpp    (zero-heap C++20 ros2_control header)
  - c/stm32_joint_controller.h         (zero-heap Embedded C99 STM32 ISR header)
  - ros2/gait_exo_ros2_control/        (optional full 15-file ROS 2 + Gazebo Sim package)
  - README.md                          (tailored build/run instructions)

Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import pathlib
import sys
import tempfile
from dataclasses import asdict, dataclass
from typing import Any, Dict, List

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPTS_DIR.parent.parent


def _load_sibling_module(module_name: str, file_path: pathlib.Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module {module_name} from {file_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


@dataclass(frozen=True)
class DisorderProfile:
    key: str
    title_ko: str
    title_en: str
    target_joint: str  # "hip" | "knee" | "ankle"
    ros2_mode: str     # "complete_sci" | "incomplete_qdd"
    actuator_topology: str
    control_law: str
    regulatory_track: str
    safety_fallback: str
    j_nom: float
    b_nom: float
    m_l_g: float
    coulomb_nm: float
    dob_cutoff_hz: float
    kp_base: float
    kd_base: float
    rom_min_rad: float
    rom_max_rad: float
    max_torque_nm: float
    max_rate_nm_s: float
    safe_damping: float
    watchdog_s: float
    # Pathological simulation parameters
    voluntary_gain: float
    deficit_bias_nm: float
    freeze_window: bool
    evidence_note: str


DISORDERS: Dict[str, DisorderProfile] = {
    "complete_sci": DisorderProfile(
        key="complete_sci",
        title_ko="완전마비 척수손상 (SCI AIS A/B)",
        title_en="Complete Spinal Cord Injury (AIS A/B)",
        target_joint="hip",
        ros2_mode="complete_sci",
        actuator_topology="High-ratio Harmonic / Planetary (60:1) + NC Holding Brake",
        control_law="HZD/CTC Full Trajectory + Velocity-Form DOB + Ames HOCBF",
        regulatory_track="IEC 80601-2-78:2019+AMD1:2024 / IEC 60601-1 / ISO 14971",
        safety_fallback="holding_brake_damped",
        j_nom=0.25, b_nom=0.80, m_l_g=6.5, coulomb_nm=0.45,
        dob_cutoff_hz=12.0, kp_base=65.0, kd_base=9.0,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=70.0, max_rate_nm_s=350.0,
        safe_damping=5.0, watchdog_s=0.008,
        voluntary_gain=0.0, deficit_bias_nm=-4.0, freeze_window=False,
        evidence_note="Miller et al. (2016): 76% unassisted ambulation post-training.",
    ),
    "stroke_hemiparesis": DisorderProfile(
        key="stroke_hemiparesis",
        title_ko="뇌졸중 편마비 (불완전마비)",
        title_en="Post-Stroke Hemiparesis",
        target_joint="knee",
        ros2_mode="incomplete_qdd",
        actuator_topology="Lightweight QDD (9:1) with High Backdrivability",
        control_law="Contralateral Phase Fusion + Emken AAN + Velocity-Form DOB + HOCBF",
        regulatory_track="IEC 80601-2-78:2019+AMD1:2024 / IEC 62304 / ISO 14971",
        safety_fallback="compliant_release",
        j_nom=0.14, b_nom=0.25, m_l_g=3.2, coulomb_nm=0.20,
        dob_cutoff_hz=15.0, kp_base=34.0, kd_base=5.2,
        rom_min_rad=-0.05, rom_max_rad=1.65,
        max_torque_nm=35.0, max_rate_nm_s=240.0,
        safe_damping=2.2, watchdog_s=0.008,
        voluntary_gain=0.32, deficit_bias_nm=-3.0, freeze_window=False,
        evidence_note="Mehrholz et al. (2020) Cochrane: active AAN avoids passive slacking.",
    ),
    "foot_drop": DisorderProfile(
        key="foot_drop",
        title_ko="족하수 / 계족 보행 (Foot Drop)",
        title_en="Peroneal / Post-Stroke Foot Drop",
        target_joint="ankle",
        ros2_mode="incomplete_qdd",
        actuator_topology="Waist-Mounted BLDC + Bowden Cable Soft Exosuit",
        control_law="Fast Phase + MSw Dorsiflexion Clearance Boost + PSw Push-Off + HOCBF",
        regulatory_track="IEC 80601-2-78 / Soft Exosuit Class",
        safety_fallback="zero_tension_release",
        j_nom=0.06, b_nom=0.12, m_l_g=0.9, coulomb_nm=0.10,
        dob_cutoff_hz=18.0, kp_base=22.0, kd_base=2.8,
        rom_min_rad=-0.50, rom_max_rad=0.40,
        max_torque_nm=25.0, max_rate_nm_s=200.0,
        safe_damping=1.2, watchdog_s=0.010,
        voluntary_gain=0.25, deficit_bias_nm=-2.2, freeze_window=False,
        evidence_note="Asbeck & Walsh (2013/2015); Yandell (2017) interface compliance.",
    ),
    "parkinsons_fog": DisorderProfile(
        key="parkinsons_fog",
        title_ko="파킨슨 보행동결 (FOG)",
        title_en="Parkinson's Disease Freezing of Gait",
        target_joint="hip",
        ros2_mode="incomplete_qdd",
        actuator_topology="Ultra-Light Soft Hip Apparel / Compact QDD",
        control_law="Freeze Index (3-8 Hz) + Rhythmic Hip-Flexion Cueing + DOB + HOCBF",
        regulatory_track="IEC 80601-2-78 / Wearable Assist",
        safety_fallback="compliant_release",
        j_nom=0.14, b_nom=0.22, m_l_g=4.5, coulomb_nm=0.15,
        dob_cutoff_hz=16.0, kp_base=30.0, kd_base=4.5,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=28.0, max_rate_nm_s=200.0,
        safe_damping=2.0, watchdog_s=0.010,
        voluntary_gain=0.35, deficit_bias_nm=-2.5, freeze_window=True,
        evidence_note="Kim et al. (2024, Nature Medicine): indoor FOG 39% -> 0%.",
    ),
    "cp_crouch": DisorderProfile(
        key="cp_crouch",
        title_ko="소아 뇌성마비 웅크림 보행 (Crouch Gait)",
        title_en="Pediatric Cerebral Palsy Crouch Gait",
        target_joint="knee",
        ros2_mode="incomplete_qdd",
        actuator_topology="Compact Pediatric QDD / Miniature SEA",
        control_law="Stance Knee-Extension Assist + AAN Impedance + HOCBF",
        regulatory_track="IEC 80601-2-78 (Pediatric) / ISO 14971",
        safety_fallback="compliant_damped",
        j_nom=0.09, b_nom=0.18, m_l_g=2.1, coulomb_nm=0.12,
        dob_cutoff_hz=16.0, kp_base=28.0, kd_base=3.8,
        rom_min_rad=-0.05, rom_max_rad=1.65,
        max_torque_nm=22.0, max_rate_nm_s=180.0,
        safe_damping=1.8, watchdog_s=0.008,
        voluntary_gain=0.40, deficit_bias_nm=3.2, freeze_window=False,
        evidence_note="Lerner et al. (2017, Sci. Transl. Med.): 6/7 surgical-level extension gain.",
    ),
    "geriatric_frailty": DisorderProfile(
        key="geriatric_frailty",
        title_ko="노인/일상 보행보조 초경량형 (<2.5 kg)",
        title_en="Daily-Life Mobility Weakness / Aging Assist",
        target_joint="hip",
        ros2_mode="incomplete_qdd",
        actuator_topology="Waist-Integrated Bilateral QDD (<2.5 kg, <50 dBA)",
        control_law="Minimal-Sensor 5-Mode Classifier + Phase-Lead Hip Assist + DOB + HOCBF",
        regulatory_track="ISO 13482 (Personal Care Assistant Robot)",
        safety_fallback="compliant_release",
        j_nom=0.08, b_nom=0.15, m_l_g=3.0, coulomb_nm=0.10,
        dob_cutoff_hz=18.0, kp_base=22.0, kd_base=3.4,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=18.0, max_rate_nm_s=160.0,
        safe_damping=1.5, watchdog_s=0.010,
        voluntary_gain=0.48, deficit_bias_nm=-2.0, freeze_window=False,
        evidence_note="Perera (2006) MCID 0.05/0.10 m/s; Mooney (2014) AF mass placement.",
    ),
}


TERRAIN_KEYS: List[str] = [
    "level_walk",
    "ramp_ascent",
    "ramp_descent",
    "stair_ascent",
    "stair_descent",
]

TERRAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "level_walk": {
        "label_ko": "평지 걷기",
        "label_en": "Level Walking",
        "torque_scale": 1.00,
        "kp_scale": 1.00,
        "kd_scale": 1.00,
        "stride_freq_hz": 0.85,
        "regenerative_braking": False,
        "power_mode": "balanced",
        "rom_override_rad": {"hip": (-0.45, 1.20), "knee": (-0.05, 1.65), "ankle": (-0.50, 0.40)},
        "norm_deg": {
            "hip": [(0.0, 25.0), (0.10, 22.0), (0.25, 5.0), (0.42, -10.0), (0.55, -5.0), (0.68, 15.0), (0.80, 28.0), (0.95, 27.0), (1.0, 25.0)],
            "knee": [(0.0, 5.0), (0.10, 15.0), (0.25, 5.0), (0.42, 5.0), (0.55, 35.0), (0.68, 60.0), (0.80, 50.0), (0.95, 8.0), (1.0, 5.0)],
            "ankle": [(0.0, 0.0), (0.10, -8.0), (0.25, 5.0), (0.42, 10.0), (0.55, -15.0), (0.68, -5.0), (0.80, 2.0), (0.95, 0.0), (1.0, 0.0)],
        },
    },
    "ramp_ascent": {
        "label_ko": "경사 오르기",
        "label_en": "Ramp Ascent (+8°)",
        "torque_scale": 1.28,
        "kp_scale": 1.15,
        "kd_scale": 1.05,
        "stride_freq_hz": 0.78,
        "regenerative_braking": False,
        "power_mode": "concentric_lift",
        "rom_override_rad": {"hip": (-0.45, 1.32), "knee": (-0.05, 1.72), "ankle": (-0.45, 0.50)},
        "norm_deg": {
            "hip": [(0.0, 36.0), (0.10, 32.0), (0.25, 16.0), (0.42, -4.0), (0.55, 4.0), (0.68, 24.0), (0.80, 40.0), (0.95, 38.0), (1.0, 36.0)],
            "knee": [(0.0, 18.0), (0.10, 26.0), (0.25, 12.0), (0.42, 8.0), (0.55, 34.0), (0.68, 62.0), (0.80, 52.0), (0.95, 22.0), (1.0, 18.0)],
            "ankle": [(0.0, 8.0), (0.10, 2.0), (0.25, 12.0), (0.42, 16.0), (0.55, -12.0), (0.68, 2.0), (0.80, 10.0), (0.95, 9.0), (1.0, 8.0)],
        },
    },
    "ramp_descent": {
        "label_ko": "경사 내려가기",
        "label_en": "Ramp Descent (-8°)",
        "torque_scale": 1.22,
        "kp_scale": 1.10,
        "kd_scale": 1.35,
        "stride_freq_hz": 0.80,
        "regenerative_braking": True,
        "power_mode": "eccentric_regen",
        "rom_override_rad": {"hip": (-0.45, 1.20), "knee": (-0.05, 1.75), "ankle": (-0.52, 0.45)},
        "norm_deg": {
            "hip": [(0.0, 20.0), (0.10, 16.0), (0.25, 2.0), (0.42, -10.0), (0.55, -2.0), (0.68, 12.0), (0.80, 25.0), (0.95, 22.0), (1.0, 20.0)],
            "knee": [(0.0, 12.0), (0.10, 24.0), (0.25, 22.0), (0.42, 28.0), (0.55, 48.0), (0.68, 66.0), (0.80, 50.0), (0.95, 18.0), (1.0, 12.0)],
            "ankle": [(0.0, -4.0), (0.10, -10.0), (0.25, 6.0), (0.42, 14.0), (0.55, -16.0), (0.68, -6.0), (0.80, 0.0), (0.95, -2.0), (1.0, -4.0)],
        },
    },
    "stair_ascent": {
        "label_ko": "계단 오르기",
        "label_en": "Stair Ascent",
        "torque_scale": 1.65,
        "kp_scale": 1.35,
        "kd_scale": 1.15,
        "stride_freq_hz": 0.62,
        "regenerative_braking": False,
        "power_mode": "high_concentric_lift",
        "rom_override_rad": {"hip": (-0.30, 1.42), "knee": (-0.05, 1.90), "ankle": (-0.45, 0.52)},
        "norm_deg": {
            "hip": [(0.0, 58.0), (0.10, 48.0), (0.25, 28.0), (0.42, 12.0), (0.55, 14.0), (0.68, 42.0), (0.80, 66.0), (0.95, 62.0), (1.0, 58.0)],
            "knee": [(0.0, 56.0), (0.10, 42.0), (0.25, 22.0), (0.42, 10.0), (0.55, 26.0), (0.68, 80.0), (0.80, 94.0), (0.95, 68.0), (1.0, 56.0)],
            "ankle": [(0.0, 10.0), (0.10, 8.0), (0.25, 12.0), (0.42, 16.0), (0.55, -14.0), (0.68, 0.0), (0.80, 14.0), (0.95, 12.0), (1.0, 10.0)],
        },
    },
    "stair_descent": {
        "label_ko": "계단 내려가기",
        "label_en": "Stair Descent",
        "torque_scale": 1.45,
        "kp_scale": 1.20,
        "kd_scale": 1.55,
        "stride_freq_hz": 0.65,
        "regenerative_braking": True,
        "power_mode": "high_eccentric_regen",
        "rom_override_rad": {"hip": (-0.35, 1.25), "knee": (-0.05, 1.92), "ankle": (-0.55, 0.50)},
        "norm_deg": {
            "hip": [(0.0, 18.0), (0.10, 14.0), (0.25, 10.0), (0.42, 14.0), (0.55, 26.0), (0.68, 38.0), (0.80, 32.0), (0.95, 22.0), (1.0, 18.0)],
            "knee": [(0.0, 12.0), (0.10, 26.0), (0.25, 44.0), (0.42, 68.0), (0.55, 88.0), (0.68, 94.0), (0.80, 62.0), (0.95, 24.0), (1.0, 12.0)],
            "ankle": [(0.0, -18.0), (0.10, -4.0), (0.25, 8.0), (0.42, 16.0), (0.55, 14.0), (0.68, -10.0), (0.80, -16.0), (0.95, -18.0), (1.0, -18.0)],
        },
    },
}


def compute_terrain_energy_budget(
    terrain: str,
    mass_kg: float,
    slope_deg: float = 8.0,
    stair_riser_m: float = 0.175,
    walk_speed_m_s: float = 1.0,
    step_time_s: float = 0.9,
) -> Dict[str, Any]:
    """Compute gravitational lift (+) or regenerative braking (-) power per terrain."""
    g = 9.81
    sin_theta = math.sin(math.radians(abs(slope_deg)))
    if terrain == "level_walk":
        grav_power_w = 0.0
    elif terrain == "ramp_ascent":
        grav_power_w = mass_kg * g * walk_speed_m_s * sin_theta
    elif terrain == "ramp_descent":
        grav_power_w = -mass_kg * g * walk_speed_m_s * sin_theta
    elif terrain == "stair_ascent":
        grav_power_w = (mass_kg * g * stair_riser_m) / max(step_time_s, 0.2)
    elif terrain == "stair_descent":
        grav_power_w = -(mass_kg * g * stair_riser_m) / max(step_time_s, 0.2)
    else:
        raise ValueError(f"Unknown terrain '{terrain}'")

    tp = TERRAIN_PROFILES[terrain]
    return {
        "terrain": terrain,
        "label_ko": tp["label_ko"],
        "label_en": tp["label_en"],
        "torque_scale": tp["torque_scale"],
        "kp_scale": tp["kp_scale"],
        "kd_scale": tp["kd_scale"],
        "stride_freq_hz": tp["stride_freq_hz"],
        "power_mode": tp["power_mode"],
        "gravitational_power_w": round(grav_power_w, 2),
        "regenerative_braking": tp["regenerative_braking"],
        "regen_peak_est_w": round(max(0.0, -grav_power_w * 1.4), 2),
        "rom_rad": tp["rom_override_rad"],
    }


def _render_standalone_python(prof: DisorderProfile, default_terrain: str = "level_walk") -> str:
    terrain_literal = repr(TERRAIN_PROFILES)
    default_cli_t = "all" if default_terrain == "multi_terrain" else default_terrain
    return f'''#!/usr/bin/env python3
"""Standalone Multi-Terrain Normal-Gait Correction Controller & Simulator.

Disorder: {prof.title_en} ({prof.title_ko})
Target Joint: {prof.target_joint}
Control Law: {prof.control_law}
Terrains: level_walk, ramp_ascent, ramp_descent, stair_ascent, stair_descent
Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict

TERRAINS = {terrain_literal}

JOINT = "{prof.target_joint}"
J_NOM = {prof.j_nom}
B_NOM = {prof.b_nom}
M_L_G = {prof.m_l_g}
OMEGA_Q = 2.0 * math.pi * {prof.dob_cutoff_hz}
KP_BASE = {prof.kp_base}
KD_BASE = {prof.kd_base}
MAX_TORQUE_BASE = {prof.max_torque_nm}
MAX_RATE_BASE = {prof.max_rate_nm_s}
VOL_GAIN = {prof.voluntary_gain}
DEFICIT_BIAS_NM = {prof.deficit_bias_nm}
FREEZE_WINDOW = {prof.freeze_window!r}
DEFAULT_TERRAIN = "{default_cli_t}"


def normal_ref_rad(terrain: str, phase_0_1: float) -> float:
    p = phase_0_1 % 1.0
    pts = TERRAINS[terrain]["norm_deg"][JOINT]
    for i in range(len(pts) - 1):
        p0, v0 = pts[i]
        p1, v1 = pts[i + 1]
        if p0 <= p <= p1:
            u = (p - p0) / max(p1 - p0, 1e-6)
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            return math.radians(v0 + w * (v1 - v0))
    return math.radians(pts[0][1])


def simulate(terrain: str, assisted: bool, duration_s: float = 2.4, dt: float = 0.002) -> Dict[str, float]:
    tp = TERRAINS[terrain]
    stride_freq_hz = tp["stride_freq_hz"]
    rom_min, rom_max = tp["rom_override_rad"][JOINT]
    max_torque = MAX_TORQUE_BASE * tp["torque_scale"]
    max_rate = MAX_RATE_BASE * tp["torque_scale"]
    kp = KP_BASE * tp["kp_scale"]
    kd = KD_BASE * tp["kd_scale"]

    steps = int(round(duration_s / dt))
    q = normal_ref_rad(terrain, 0.0)
    qd = 0.0
    dob_z = 0.0
    prev_tau = 0.0
    sq_err = 0.0
    eval_n = 0
    peak_tau = 0.0
    rom_violations = 0
    cbf_hits = 0

    for k in range(steps):
        t = k * dt
        phi = (stride_freq_hz * t) % 1.0
        q_ref = normal_ref_rad(terrain, phi)
        qd_ref = (normal_ref_rad(terrain, phi + 0.005) - normal_ref_rad(terrain, phi - 0.005)) / (0.01 / stride_freq_hz)

        freeze_mult = 0.05 if (FREEZE_WINDOW and 0.6 <= t <= 1.2) else 1.0
        tau_vol = VOL_GAIN * freeze_mult * (12.0 * (q_ref - q) + 2.0 * (qd_ref - qd))
        tau_path = DEFICIT_BIAS_NM

        if assisted:
            dz = -OMEGA_Q * dob_z + OMEGA_Q * (prev_tau + OMEGA_Q * J_NOM * qd - B_NOM * qd)
            dob_z += dz * dt
            d_hat = OMEGA_Q * J_NOM * qd - dob_z

            g_ff = M_L_G * math.sin(q)
            f_ff = B_NOM * qd
            u = kp * (q_ref - q) + kd * (qd_ref - qd) + g_ff + f_ff - 0.4 * d_hat

            a1, a2 = 12.0, 8.0
            u_max_cbf = J_NOM * (a1 * a2 * (rom_max - q) - (a1 + a2) * qd)
            u_min_cbf = J_NOM * (-(a1 + a2) * qd - a1 * a2 * (q - rom_min))
            u_cbf = max(u_min_cbf, min(u_max_cbf, u))
            if abs(u_cbf - u) > 1e-9:
                cbf_hits += 1

            max_step = max_rate * dt
            delta = u_cbf - prev_tau
            if abs(delta) > max_step:
                u_cbf = prev_tau + math.copysign(max_step, delta)
            tau_assist = max(-max_torque, min(max_torque, u_cbf))
            prev_tau = tau_assist
        else:
            tau_assist = 0.0

        peak_tau = max(peak_tau, abs(tau_assist))
        qdd = (tau_assist + tau_vol + tau_path - M_L_G * math.sin(q) - B_NOM * qd) / J_NOM
        qd += qdd * dt
        q += qd * dt

        if q > rom_max + 1e-4 or q < rom_min - 1e-4:
            if assisted:
                rom_violations += 1
            q = max(rom_min, min(rom_max, q))
            qd = 0.0

        if t >= 0.4:
            sq_err += (q_ref - q) ** 2
            eval_n += 1

    rmse_deg = math.degrees(math.sqrt(sq_err / max(eval_n, 1)))
    return {{
        "rmse_deg": round(rmse_deg, 3),
        "peak_assist_torque_nm": round(peak_tau, 3),
        "max_torque_nm": round(max_torque, 3),
        "rom_violations": rom_violations,
        "cbf_interventions": cbf_hits,
    }}


def run_comparison(terrain: str | None = None) -> Dict:
    t_key = terrain or DEFAULT_TERRAIN
    if t_key == "all":
        per_t = {{k: run_comparison(k) for k in TERRAINS}}
        return {{
            "disorder": "{prof.key}",
            "target_joint": JOINT,
            "all_terrains_ok": all(v["converged_toward_normal_gait"] for v in per_t.values()),
            "all_terrains": per_t,
        }}
    unassisted = simulate(t_key, assisted=False)
    assisted = simulate(t_key, assisted=True)
    improv = (unassisted["rmse_deg"] - assisted["rmse_deg"]) / max(unassisted["rmse_deg"], 1e-6) * 100.0
    tp = TERRAINS[t_key]
    return {{
        "disorder": "{prof.key}",
        "terrain": t_key,
        "target_joint": JOINT,
        "regenerative_braking": tp["regenerative_braking"],
        "unassisted_rmse_deg": unassisted["rmse_deg"],
        "assisted_rmse_deg": assisted["rmse_deg"],
        "tracking_improvement_pct": round(improv, 2),
        "peak_assist_torque_nm": assisted["peak_assist_torque_nm"],
        "max_torque_nm": assisted["max_torque_nm"],
        "rom_violations": assisted["rom_violations"],
        "cbf_interventions": assisted["cbf_interventions"],
        "converged_toward_normal_gait": assisted["rmse_deg"] < unassisted["rmse_deg"] and assisted["rom_violations"] == 0,
    }}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--terrain", choices=[*TERRAINS.keys(), "all"], default=None)
    args = parser.parse_args()
    if args.simulate:
        print(json.dumps(run_comparison(args.terrain), indent=2))
    else:
        parser.print_help()
'''


def _render_multi_terrain_cpp20(prof: DisorderProfile, ctrl_name: str, slope_deg: float, stair_riser_m: float) -> str:
    joint = prof.target_joint
    rows = []
    for tk in TERRAIN_KEYS:
        tp = TERRAIN_PROFILES[tk]
        pts = tp["norm_deg"][joint]
        vals = ", ".join(f"{math.radians(v):.5f}" for _, v in pts)
        rmin, rmax = tp["rom_override_rad"][joint]
        rows.append(
            f"  {{ {tp['torque_scale']:.2f}, {tp['kp_scale']:.2f}, {tp['kd_scale']:.2f}, "
            f"{tp['stride_freq_hz']:.2f}, {rmin:.3f}, {rmax:.3f}, "
            f"{'true' if tp['regenerative_braking'] else 'false'}, {{ {vals} }} }},"
        )
    phase_pts = ", ".join(f"{p:.2f}" for p, _ in TERRAIN_PROFILES["level_walk"]["norm_deg"][joint])
    return f"""// Zero-heap C++20 Multi-Terrain Gait Controller ({prof.key}, joint={joint})
// Modes: kLevelWalk, kRampAscent (+{slope_deg:.1f} deg), kRampDescent (-{slope_deg:.1f} deg),
//        kStairAscent (riser {stair_riser_m:.3f} m), kStairDescent (riser {stair_riser_m:.3f} m)
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace gait_ctrl {{

enum class TerrainMode : uint8_t {{
  kLevelWalk = 0,
  kRampAscent = 1,
  kRampDescent = 2,
  kStairAscent = 3,
  kStairDescent = 4,
}};

struct TerrainSpec {{
  double torque_scale;
  double kp_scale;
  double kd_scale;
  double stride_freq_hz;
  double rom_min_rad;
  double rom_max_rad;
  bool regen_braking;
  std::array<double, 9> ref_rad;
}};

class {ctrl_name}MultiTerrainController {{
 public:
  static constexpr double kPi = 3.14159265358979323846;
  static constexpr double kBlendDurationS = 0.25;
  static constexpr std::array<double, 9> kPhaseGrid = {{ {phase_pts} }};
  static constexpr std::array<TerrainSpec, 5> kTerrains = {{{{
{chr(10).join(rows)}
  }}}};

  void reset() noexcept {{
    cur_ = TerrainMode::kLevelWalk;
    prev_ = TerrainMode::kLevelWalk;
    blend_t_ = kBlendDurationS;
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
  }}

  void set_terrain(TerrainMode next) noexcept {{
    if (next == cur_) return;
    prev_ = cur_;
    cur_ = next;
    blend_t_ = 0.0;
  }}

  double reference_rad(double phase_0_1, TerrainMode mode) const noexcept {{
    double p = std::fmod(phase_0_1, 1.0);
    if (p < 0.0) p += 1.0;
    const auto& arr = kTerrains[static_cast<size_t>(mode)].ref_rad;
    for (size_t i = 0; i < 8; ++i) {{
      const double p0 = kPhaseGrid[i];
      const double p1 = kPhaseGrid[i + 1];
      if (p >= p0 && p <= p1) {{
        const double u = (p - p0) / std::max(p1 - p0, 1e-6);
        const double w = 0.5 * (1.0 - std::cos(kPi * u));
        return arr[i] + w * (arr[i + 1] - arr[i]);
      }}
    }}
    return arr[0];
  }}

  double step(double phase_0_1, double q, double qd, double dt, double cmd_age_s, uint32_t& flags) noexcept {{
    flags = 0u;
    if (!std::isfinite(phase_0_1) || !std::isfinite(q) || !std::isfinite(qd) ||
        !std::isfinite(dt) || !std::isfinite(cmd_age_s) || dt <= 0.0 || dt > 0.05) {{
      latched_flags_ |= (1u << 4);
      flags = latched_flags_ | (1u << 5);
      dob_z_ = 0.0;
      prev_tau_ = 0.0;
      return 0.0;
    }}
    const auto& tc = kTerrains[static_cast<size_t>(cur_)];
    const auto& tp = kTerrains[static_cast<size_t>(prev_)];
    blend_t_ = std::min(kBlendDurationS, blend_t_ + dt);
    const double u_b = blend_t_ / kBlendDurationS;
    const double alpha = 0.5 * (1.0 - std::cos(kPi * u_b));

    const double q_ref = (1.0 - alpha) * reference_rad(phase_0_1, prev_) + alpha * reference_rad(phase_0_1, cur_);
    const double kp = {prof.kp_base} * ((1.0 - alpha) * tp.kp_scale + alpha * tc.kp_scale);
    const double kd = {prof.kd_base} * ((1.0 - alpha) * tp.kd_scale + alpha * tc.kd_scale);
    const double rom_min = (1.0 - alpha) * tp.rom_min_rad + alpha * tc.rom_min_rad;
    const double rom_max = (1.0 - alpha) * tp.rom_max_rad + alpha * tc.rom_max_rad;
    const double max_tau = {prof.max_torque_nm} * ((1.0 - alpha) * tp.torque_scale + alpha * tc.torque_scale);
    const double max_rate = {prof.max_rate_nm_s} * ((1.0 - alpha) * tp.torque_scale + alpha * tc.torque_scale);

    if (cmd_age_s > {prof.watchdog_s}) {{
      latched_flags_ |= (1u << 0);
      flags = latched_flags_;
      prev_tau_ = std::clamp(-{prof.safe_damping} * qd, -max_tau, max_tau);
      return prev_tau_;
    }}
    if (latched_flags_ != 0u) {{
      flags = latched_flags_ | (1u << 5);
      if ((latched_flags_ & (1u << 4)) != 0u) {{
        prev_tau_ = 0.0;
        return 0.0;
      }}
      prev_tau_ = std::clamp(-{prof.safe_damping} * qd, -max_tau, max_tau);
      return prev_tau_;
    }}

    const double omega_q = 2.0 * kPi * {prof.dob_cutoff_hz};
    const double dz = -omega_q * dob_z_ + omega_q * (prev_tau_ + omega_q * {prof.j_nom} * qd - {prof.b_nom} * qd);
    dob_z_ += dz * dt;
    const double d_hat = omega_q * {prof.j_nom} * qd - dob_z_;

    const double ff_dyn = {prof.m_l_g} * std::sin(q) + {prof.b_nom} * qd;
    double u = kp * (q_ref - q) - kd * qd + ff_dyn - 0.4 * d_hat;

    // 2nd-order Ames HOCBF filter adapted to active terrain ROM (incl. gravity + damping feedforward)
    const double a1 = 12.0, a2 = 8.0;
    const double u_max = ff_dyn + {prof.j_nom} * (a1 * a2 * (rom_max - q) - (a1 + a2) * qd);
    const double u_min = ff_dyn + {prof.j_nom} * (-(a1 + a2) * qd - a1 * a2 * (q - rom_min));
    if (u_min > u_max) {{
      u = (q >= 0.5 * (rom_min + rom_max)) ? u_max : u_min;
      flags |= (1u << 1);
    }} else {{
      if (u > u_max) {{ u = u_max; flags |= (1u << 1); }}
      if (u < u_min) {{ u = u_min; flags |= (1u << 1); }}
    }}

    const double max_step = max_rate * dt;
    if (std::fabs(u - prev_tau_) > max_step) {{
      u = prev_tau_ + std::copysign(max_step, u - prev_tau_);
      flags |= (1u << 2);
    }}
    u = std::clamp(u, -max_tau, max_tau);
    if (q >= rom_max && u > 0.0) {{ u = 0.0; flags |= (1u << 6); }}
    else if (q <= rom_min && u < 0.0) {{ u = 0.0; flags |= (1u << 6); }}
    prev_tau_ = u;
    return u;
  }}

  bool clear_fault(bool sto_ok = true) noexcept {{
    if (!sto_ok) return false;
    latched_flags_ = 0u;
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
    return true;
  }}

 private:
  TerrainMode cur_ = TerrainMode::kLevelWalk;
  TerrainMode prev_ = TerrainMode::kLevelWalk;
  double blend_t_ = kBlendDurationS;
  double dob_z_ = 0.0;
  double prev_tau_ = 0.0;
  uint32_t latched_flags_ = 0u;
}};

}}  // namespace gait_ctrl
"""


def _render_multi_terrain_c99(prof: DisorderProfile, ctrl_name: str, slope_deg: float, stair_riser_m: float) -> str:
    joint = prof.target_joint
    pfx = f"{ctrl_name.lower()}_mt"
    rows = []
    for tk in TERRAIN_KEYS:
        tp = TERRAIN_PROFILES[tk]
        pts = tp["norm_deg"][joint]
        vals = ", ".join(f"{math.radians(v):.5f}" for _, v in pts)
        rmin, rmax = tp["rom_override_rad"][joint]
        rows.append(
            f"  {{ {tp['torque_scale']:.2f}, {tp['kp_scale']:.2f}, {tp['kd_scale']:.2f}, "
            f"{rmin:.3f}, {rmax:.3f}, {{ {vals} }} }},"
        )
    phase_pts = ", ".join(f"{p:.2f}" for p, _ in TERRAIN_PROFILES["level_walk"]["norm_deg"][joint])
    return f"""/* Embedded C99 Multi-Terrain Gait Controller ({prof.key}, joint={joint}) */
/* Terrains: 0=LEVEL, 1=RAMP_UP (+{slope_deg:.1f} deg), 2=RAMP_DOWN (-{slope_deg:.1f} deg), 3=STAIR_UP ({stair_riser_m:.3f} m), 4=STAIR_DOWN */
#ifndef {pfx.upper()}_H
#define {pfx.upper()}_H

#include <math.h>
#include <stdint.h>

typedef enum {{
  {pfx.upper()}_LEVEL_WALK = 0,
  {pfx.upper()}_RAMP_ASCENT = 1,
  {pfx.upper()}_RAMP_DESCENT = 2,
  {pfx.upper()}_STAIR_ASCENT = 3,
  {pfx.upper()}_STAIR_DESCENT = 4
}} {pfx}_terrain_t;

typedef struct {{
  double torque_scale;
  double kp_scale;
  double kd_scale;
  double rom_min_rad;
  double rom_max_rad;
  double ref_rad[9];
}} {pfx}_spec_t;

typedef struct {{
  {pfx}_terrain_t cur;
  {pfx}_terrain_t prev;
  double blend_t;
  double dob_z;
  double prev_tau;
  uint32_t latched_flags;
}} {pfx}_state_t;

static const double {pfx}_phase_grid[9] = {{ {phase_pts} }};
static const {pfx}_spec_t {pfx}_terrains[5] = {{
{chr(10).join(rows)}
}};

static inline void {pfx}_reset({pfx}_state_t* s) {{
  s->cur = {pfx.upper()}_LEVEL_WALK;
  s->prev = {pfx.upper()}_LEVEL_WALK;
  s->blend_t = 0.25;
  s->dob_z = 0.0;
  s->prev_tau = 0.0;
  s->latched_flags = 0u;
}}

static inline int {pfx}_clear_fault({pfx}_state_t* s, int sto_ok) {{
  if (!sto_ok) return 0;
  s->latched_flags = 0u;
  s->dob_z = 0.0;
  s->prev_tau = 0.0;
  return 1;
}}

static inline void {pfx}_set_terrain({pfx}_state_t* s, {pfx}_terrain_t next) {{
  if (next == s->cur || (int)next < 0 || (int)next > 4) return;
  s->prev = s->cur;
  s->cur = next;
  s->blend_t = 0.0;
}}

static inline double {pfx}_ref_rad(double phase_0_1, {pfx}_terrain_t mode) {{
  double p = fmod(phase_0_1, 1.0);
  if (p < 0.0) p += 1.0;
  const double* arr = {pfx}_terrains[(int)mode].ref_rad;
  for (int i = 0; i < 8; ++i) {{
    double p0 = {pfx}_phase_grid[i];
    double p1 = {pfx}_phase_grid[i + 1];
    if (p >= p0 && p <= p1) {{
      double denom = (p1 - p0 > 1e-6) ? (p1 - p0) : 1e-6;
      double u = (p - p0) / denom;
      double w = 0.5 * (1.0 - cos(3.14159265358979323846 * u));
      return arr[i] + w * (arr[i + 1] - arr[i]);
    }}
  }}
  return arr[0];
}}

static inline double {pfx}_step({pfx}_state_t* s, double phase_0_1, double q, double qd, double dt, double cmd_age_s, uint32_t* flags) {{
  *flags = 0u;
  if (!isfinite(phase_0_1) || !isfinite(q) || !isfinite(qd) ||
      !isfinite(dt) || !isfinite(cmd_age_s) || dt <= 0.0 || dt > 0.05) {{
    s->latched_flags |= 16u;
    *flags = s->latched_flags | 32u;
    s->dob_z = 0.0;
    s->prev_tau = 0.0;
    return 0.0;
  }}
  const {pfx}_spec_t* tc = &{pfx}_terrains[(int)s->cur];
  const {pfx}_spec_t* tp = &{pfx}_terrains[(int)s->prev];
  s->blend_t += dt;
  if (s->blend_t > 0.25) s->blend_t = 0.25;
  double alpha = 0.5 * (1.0 - cos(3.14159265358979323846 * (s->blend_t / 0.25)));

  double q_ref = (1.0 - alpha) * {pfx}_ref_rad(phase_0_1, s->prev) + alpha * {pfx}_ref_rad(phase_0_1, s->cur);
  double kp = {prof.kp_base} * ((1.0 - alpha) * tp->kp_scale + alpha * tc->kp_scale);
  double kd = {prof.kd_base} * ((1.0 - alpha) * tp->kd_scale + alpha * tc->kd_scale);
  double rom_min = (1.0 - alpha) * tp->rom_min_rad + alpha * tc->rom_min_rad;
  double rom_max = (1.0 - alpha) * tp->rom_max_rad + alpha * tc->rom_max_rad;
  double max_tau = {prof.max_torque_nm} * ((1.0 - alpha) * tp->torque_scale + alpha * tc->torque_scale);
  double max_rate = {prof.max_rate_nm_s} * ((1.0 - alpha) * tp->torque_scale + alpha * tc->torque_scale);

  if (cmd_age_s > {prof.watchdog_s}) {{
    s->latched_flags |= 1u;
    *flags = s->latched_flags;
    double wd = -{prof.safe_damping} * qd;
    if (wd > max_tau) wd = max_tau;
    if (wd < -max_tau) wd = -max_tau;
    s->prev_tau = wd;
    return wd;
  }}
  if (s->latched_flags != 0u) {{
    *flags = s->latched_flags | 32u;
    if ((s->latched_flags & 16u) != 0u) {{
      s->prev_tau = 0.0;
      return 0.0;
    }}
    double wd = -{prof.safe_damping} * qd;
    if (wd > max_tau) wd = max_tau;
    if (wd < -max_tau) wd = -max_tau;
    s->prev_tau = wd;
    return wd;
  }}

  double omega_q = 6.283185307179586 * {prof.dob_cutoff_hz};
  double dz = -omega_q * s->dob_z + omega_q * (s->prev_tau + omega_q * {prof.j_nom} * qd - {prof.b_nom} * qd);
  s->dob_z += dz * dt;
  double d_hat = omega_q * {prof.j_nom} * qd - s->dob_z;
  double ff_dyn = {prof.m_l_g} * sin(q) + {prof.b_nom} * qd;
  double u = kp * (q_ref - q) - kd * qd + ff_dyn - 0.4 * d_hat;

  double u_max = ff_dyn + {prof.j_nom} * (96.0 * (rom_max - q) - 20.0 * qd);
  double u_min = ff_dyn + {prof.j_nom} * (-20.0 * qd - 96.0 * (q - rom_min));
  if (u_min > u_max) {{
    u = (q >= 0.5 * (rom_min + rom_max)) ? u_max : u_min;
    *flags |= 2u;
  }} else {{
    if (u > u_max) {{ u = u_max; *flags |= 2u; }}
    if (u < u_min) {{ u = u_min; *flags |= 2u; }}
  }}

  double max_step = max_rate * dt;
  double delta = u - s->prev_tau;
  if (fabs(delta) > max_step) {{
    u = s->prev_tau + (delta >= 0.0 ? max_step : -max_step);
    *flags |= 4u;
  }}
  if (u > max_tau) u = max_tau;
  if (u < -max_tau) u = -max_tau;
  if (q >= rom_max && u > 0.0) {{ u = 0.0; *flags |= 64u; }}
  else if (q <= rom_min && u < 0.0) {{ u = 0.0; *flags |= 64u; }}
  s->prev_tau = u;
  return u;
}}

#endif /* {pfx.upper()}_H */
"""


def generate_bundle(
    disorder: str,
    out_dir: str | pathlib.Path,
    height_m: float = 1.72,
    mass_kg: float = 68.0,
    include_ros2: bool = False,
    terrain: str = "level_walk",
    slope_deg: float = 8.0,
    stair_riser_m: float = 0.175,
    pelvis_width_m: float | None = None,
    trunk_height_m: float | None = None,
    thigh_len_m: float | None = None,
    shank_len_m: float | None = None,
    ankle_height_m: float | None = None,
    foot_len_m: float | None = None,
    foot_width_m: float | None = None,
) -> Dict[str, Any]:
    """Generate a complete normal-gait & multi-terrain correction software bundle."""
    if disorder not in DISORDERS:
        raise ValueError(f"Unknown disorder '{disorder}'. Choose from: {list(DISORDERS.keys())}")
    if terrain not in (*TERRAIN_KEYS, "multi_terrain"):
        raise ValueError(f"Unknown terrain '{terrain}'. Choose from: {[*TERRAIN_KEYS, 'multi_terrain']}")
    prof = DISORDERS[disorder]

    codegen_mod = _load_sibling_module(
        "active_controller_codegen",
        SKILLS_ROOT / "gait-robot-active-control-software/scripts/active_controller_codegen.py",
    )
    sizing_mod = _load_sibling_module(
        "actuator_sizing",
        SKILLS_ROOT / "gait-robot-design-blender/scripts/actuator_sizing.py",
    )
    sys.path.insert(0, str(SCRIPTS_DIR))
    from complete_sci_fullbody_sim import (
        PatientAnthropometry,
        compute_12dof_torque_envelope,
        compute_support_polygon,
    )

    anthro = PatientAnthropometry(
        height_m=height_m,
        mass_kg=mass_kg,
        pelvis_width_m=pelvis_width_m,
        trunk_height_m=trunk_height_m,
        thigh_len_m=thigh_len_m,
        shank_len_m=shank_len_m,
        ankle_height_m=ankle_height_m,
        foot_len_m=foot_len_m,
        foot_width_m=foot_width_m,
    )
    torque_12dof = compute_12dof_torque_envelope(anthro)
    support_poly = compute_support_polygon(anthro)

    root = pathlib.Path(out_dir)
    for sub in ("config", "python", "cpp", "c"):
        (root / sub).mkdir(parents=True, exist_ok=True)

    # 1. Spec JSON (Explicit patient anthropometry + 12-DOF envelope + Mooney AF)
    af = sizing_mod.compute_augmentation_factor(
        pos_power_w=14.0 if prof.ros2_mode == "incomplete_qdd" else 28.0,
        interface_eff=0.75 if "Soft" in prof.actuator_topology or "Bowden" in prof.actuator_topology else 0.95,
        waist_kg=1.4 if prof.ros2_mode == "incomplete_qdd" else 5.0,
        thigh_kg=0.9 if prof.ros2_mode == "incomplete_qdd" else 3.0,
        shank_kg=0.4 if prof.ros2_mode == "incomplete_qdd" else 1.8,
        foot_kg=0.2 if prof.ros2_mode == "incomplete_qdd" else 0.8,
    )
    terrain_analysis = {
        tk: compute_terrain_energy_budget(tk, mass_kg, slope_deg=slope_deg, stair_riser_m=stair_riser_m)
        for tk in TERRAIN_KEYS
    }
    spec_data = {
        "patient": asdict(anthro),
        "support_polygon_m": support_poly,
        "torque_envelope_12dof": torque_12dof,
        "disorder_profile": asdict(prof),
        "selected_terrain": terrain,
        "terrain_analysis": terrain_analysis,
        "mooney_augmentation_factor": af,
    }
    (root / "config/robot_and_patient_spec.json").write_text(
        json.dumps(spec_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 2. Standalone runnable Python multi-terrain normal-gait simulator
    py_code = _render_standalone_python(prof, default_terrain=terrain)
    (root / "python/normal_gait_controller.py").write_text(py_code, encoding="utf-8")

    # 2b. For complete_sci, also emit standalone 12-DOF anthropometric controller spec script
    has_12dof_script = False
    if disorder == "complete_sci":
        has_12dof_script = True
        fullbody_py = f'''#!/usr/bin/env python3
"""Complete-SCI 12-DOF patient-specific anthropometric & IK verification script."""
import json, math

PATIENT = {json.dumps(asdict(anthro), indent=2)}
TORQUE_12DOF_NM = {json.dumps(torque_12dof, indent=2)}
SUPPORT_POLYGON_M = {json.dumps(support_poly, indent=2)}

def ik_sagittal(dx, dz):
    lt, ls = PATIENT["thigh_len_m"], PATIENT["shank_len_m"]
    r = max(abs(lt - ls) + 1e-4, min(lt + ls - 1e-4, math.hypot(dx, dz)))
    ck = max(-1.0, min(1.0, (r*r - lt*lt - ls*ls) / (2.0 * lt * ls)))
    qk = math.acos(ck)
    qh = math.atan2(dx, -dz) + math.atan2(ls * math.sin(qk), lt + ls * math.cos(qk))
    qa = -(qh - qk)
    return round(qh, 5), round(qk, 5), round(qa, 5)

if __name__ == "__main__":
    qh, qk, qa = ik_sagittal(0.10, -(PATIENT["thigh_len_m"] + PATIENT["shank_len_m"] - 0.04))
    print(json.dumps({{
        "patient": PATIENT,
        "support_polygon_m": SUPPORT_POLYGON_M,
        "torque_12dof_nm": TORQUE_12DOF_NM,
        "sample_ik_rad": {{"hip_pitch": qh, "knee_pitch": qk, "ankle_pitch": qa}},
    }}, indent=2))
'''
        (root / "python/complete_sci_12dof_controller.py").write_text(fullbody_py, encoding="utf-8")

    # 3. C++20 & C99 headers via Skill #2 codegen
    ctrl_name = "".join(part.capitalize() for part in prof.key.split("_"))
    c_spec = codegen_mod.ControllerSpec(
        name=ctrl_name,
        j_nom=prof.j_nom,
        b_nom=prof.b_nom,
        m_l_g=prof.m_l_g,
        coulomb_nm=prof.coulomb_nm,
        dob_cutoff_hz=prof.dob_cutoff_hz,
        kp_base=prof.kp_base,
        kd_base=prof.kd_base,
        rom_min_rad=prof.rom_min_rad,
        rom_max_rad=prof.rom_max_rad,
        max_torque_nm=prof.max_torque_nm,
        max_rate_nm_s=prof.max_rate_nm_s,
        safe_damping=prof.safe_damping,
        watchdog_s=prof.watchdog_s,
    )
    (root / "cpp/active_joint_controller.hpp").write_text(
        codegen_mod.generate_cpp20_header(c_spec), encoding="utf-8"
    )
    (root / "c/stm32_joint_controller.h").write_text(
        codegen_mod.generate_c99_header(c_spec), encoding="utf-8"
    )
    (root / "cpp/multi_terrain_gait_controller.hpp").write_text(
        _render_multi_terrain_cpp20(prof, ctrl_name, slope_deg, stair_riser_m), encoding="utf-8"
    )
    (root / "c/stm32_multi_terrain_controller.h").write_text(
        _render_multi_terrain_c99(prof, ctrl_name, slope_deg, stair_riser_m), encoding="utf-8"
    )

    # 4. Optional full 13-file ROS 2 package
    ros2_info = None
    if include_ros2:
        ros2_mod = _load_sibling_module(
            "ros2_package_generator",
            SKILLS_ROOT / "gait-robot-ros2-integration/scripts/ros2_package_generator.py",
        )
        ros2_info = ros2_mod.generate_ros2_package(
            root / "ros2/gait_exo_ros2_control", mode=prof.ros2_mode
        )

    # 5. Tailored README
    readme = f"""# 정상 보행 교정 로봇 소프트웨어 — {prof.title_ko} ({prof.title_en})

- **타깃 관절:** `{prof.target_joint}`
- **권장 구동기:** {prof.actuator_topology}
- **합성 제어 법칙:** {prof.control_law}
- **안전 폴백:** `{prof.safety_fallback}`
- **규제 트랙:** {prof.regulatory_track}
- **근거:** {prof.evidence_note}

## 실행 방법

```bash
# 1. 정상 보행 교정 전/후(Unassisted vs Assisted) 시뮬레이션 검증
uv run python python/normal_gait_controller.py --simulate

# 2. 생성된 C++20 / C99 헤더 사용 위치
#    cpp/active_joint_controller.hpp  (ros2_control 1 kHz loop, noexcept, zero-heap)
#    c/stm32_joint_controller.h       (STM32 1 kHz ISR)
{"# 3. ROS 2 워크스페이스 빌드: colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release" if include_ros2 else ""}
```

> **주의:** 본 생성 코드는 연구·교육·시뮬레이션·프로토타이핑 용도입니다. 실제 인체 적용 전 HIL 시험, **IEC 80601-2-78 / ISO 13482** 적합성 검증 및 규제 인허가가 필수입니다.
"""
    (root / "README.md").write_text(readme, encoding="utf-8")

    return {
        "disorder": disorder,
        "terrain": terrain,
        "ctrl_name": ctrl_name,
        "out_dir": str(root),
        "included_ros2": bool(ros2_info),
        "included_12dof_controller": has_12dof_script,
        "included_multi_terrain": True,
        "ros2_files": ros2_info["files_generated"] if ros2_info else 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="One-command normal-gait & multi-terrain correction software generator")
    parser.add_argument("--list-disorders", action="store_true")
    parser.add_argument("--list-terrains", action="store_true")
    parser.add_argument("--disorder", choices=list(DISORDERS.keys()), default="stroke_hemiparesis")
    parser.add_argument("--terrain", choices=[*TERRAIN_KEYS, "multi_terrain"], default="level_walk")
    parser.add_argument("--slope-deg", type=float, default=8.0)
    parser.add_argument("--stair-riser-m", type=float, default=0.175)
    parser.add_argument("--height", type=float, default=1.72)
    parser.add_argument("--mass", type=float, default=68.0)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--trunk-height", type=float, default=None)
    parser.add_argument("--thigh-len", type=float, default=None)
    parser.add_argument("--shank-len", type=float, default=None)
    parser.add_argument("--ankle-height", type=float, default=None)
    parser.add_argument("--foot-len", type=float, default=None)
    parser.add_argument("--foot-width", type=float, default=None)
    parser.add_argument("--include-ros2", action="store_true")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    overrides = dict(
        pelvis_width_m=args.pelvis_width,
        trunk_height_m=args.trunk_height,
        thigh_len_m=args.thigh_len,
        shank_len_m=args.shank_len,
        ankle_height_m=args.ankle_height,
        foot_len_m=args.foot_len,
        foot_width_m=args.foot_width,
    )

    if args.list_terrains:
        t_list = [
            compute_terrain_energy_budget(tk, args.mass, slope_deg=args.slope_deg, stair_riser_m=args.stair_riser_m)
            for tk in TERRAIN_KEYS
        ]
        print(json.dumps({"terrains": t_list}, indent=2, ensure_ascii=False))
        return

    if args.list_disorders:
        listing = [
            {
                "key": d.key,
                "title_ko": d.title_ko,
                "target_joint": d.target_joint,
                "control_law": d.control_law,
                "regulatory_track": d.regulatory_track,
            }
            for d in DISORDERS.values()
        ]
        print(json.dumps({"disorders": listing}, indent=2, ensure_ascii=False))
        return

    if args.out_dir:
        info = generate_bundle(
            args.disorder, args.out_dir, args.height, args.mass, args.include_ros2,
            terrain=args.terrain, slope_deg=args.slope_deg, stair_riser_m=args.stair_riser_m, **overrides,
        )
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp) / "demo_robot"
            info = generate_bundle(
                args.disorder, td, args.height, args.mass, include_ros2=args.include_ros2,
                terrain=args.terrain, slope_deg=args.slope_deg, stair_riser_m=args.stair_riser_m, **overrides,
            )
            sim_mod = _load_sibling_module("normal_gait_sim", td / "python/normal_gait_controller.py")
            info["out_dir"] = "<tempdir>"
            info["simulation"] = sim_mod.run_comparison()
            print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
