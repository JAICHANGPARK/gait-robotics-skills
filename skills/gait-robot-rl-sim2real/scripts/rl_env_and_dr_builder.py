#!/usr/bin/env python3
"""Sim-to-Real RL environment, reward shaping & Domain Randomization config builder.

Python 3 standard library only. Emits JSON training specs and deterministic
randomized episode parameters across 3 gait-robot profiles.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
from typing import Any, Dict, List


OBS_SCHEMA: List[str] = [
    "gait_phase_sin",
    "gait_phase_cos",
    "pelvis_pitch_rad",
    "pelvis_pitch_vel",
    "hip_q_rad",
    "hip_qd_rad_s",
    "knee_q_rad",
    "knee_qd_rad_s",
    "ankle_q_rad",
    "ankle_qd_rad_s",
    "grf_norm",
    "terrain_code_norm",
]

RL_PROFILES: Dict[str, Dict[str, Any]] = {
    "complete_sci_12dof": {
        "title": "12-DOF Complete-SCI Bilateral Exoskeleton (Residual Policy)",
        "impairment": "complete_sci",
        "dof_mode": "12dof",
        "obs_dim": len(OBS_SCHEMA),
        "act_dim": 3,
        "act_joints": ["hip_pitch", "knee_pitch", "ankle_pitch"],
        "policy_rate_hz": 100,
        "control_rate_hz": 1000,
        "max_residual_nm": 18.0,
        "max_torque_nm": 70.0,
        "max_slew_nm_s": 350.0,
        "safe_damping_nm_s_rad": 18.0,
        "rom_rad": [-0.45, 1.20],
        "j_nom": 0.25,
        "b_nom": 0.85,
        "fallback_policy": "holding_brake_damped",
        "reward_weights": {
            "tracking_healthy_kinematics": 2.0,
            "upright_pelvis_balance": 1.8,
            "foot_clearance_mtc": 1.2,
            "torque_effort_l2": -0.02,
            "torque_smoothness_dt": -0.08,
            "rom_wall_proximity": -1.5,
            "phri_cuff_shear": -0.4,
        },
        "domain_randomization": {
            "patient_mass_kg": [52.0, 92.0],
            "thigh_len_scale": [0.90, 1.10],
            "shank_len_scale": [0.90, 1.10],
            "cuff_stiffness_n_m": [1800.0, 4800.0],
            "cuff_damping_ns_m": [25.0, 80.0],
            "actuator_torque_scale": [0.85, 1.15],
            "joint_friction_scale": [0.65, 1.55],
            "comm_delay_ms": [1.0, 8.0],
            "ground_friction_mu": [0.55, 1.25],
            "slope_deg": [-8.0, 8.0],
            "stair_riser_m": [0.12, 0.20],
            "external_push_n": [0.0, 75.0],
            "spasm_torque_nm": [0.0, 15.0],
        },
    },
    "incomplete_qdd_6dof": {
        "title": "6-DOF Incomplete-Paralysis QDD Exoskeleton (AAN Residual)",
        "impairment": "incomplete_qdd",
        "dof_mode": "6dof",
        "obs_dim": len(OBS_SCHEMA),
        "act_dim": 3,
        "act_joints": ["hip_pitch", "knee_pitch", "ankle_pitch"],
        "policy_rate_hz": 100,
        "control_rate_hz": 1000,
        "max_residual_nm": 12.0,
        "max_torque_nm": 35.0,
        "max_slew_nm_s": 260.0,
        "safe_damping_nm_s_rad": 2.0,
        "rom_rad": [-0.45, 1.20],
        "j_nom": 0.14,
        "b_nom": 0.22,
        "fallback_policy": "compliant_release",
        "reward_weights": {
            "tracking_healthy_kinematics": 1.4,
            "upright_pelvis_balance": 1.0,
            "foot_clearance_mtc": 1.5,
            "torque_effort_l2": -0.05,
            "torque_smoothness_dt": -0.10,
            "rom_wall_proximity": -1.2,
            "phri_cuff_shear": -0.6,
        },
        "domain_randomization": {
            "patient_mass_kg": [48.0, 95.0],
            "thigh_len_scale": [0.88, 1.12],
            "shank_len_scale": [0.88, 1.12],
            "cuff_stiffness_n_m": [1500.0, 4200.0],
            "cuff_damping_ns_m": [20.0, 75.0],
            "actuator_torque_scale": [0.85, 1.15],
            "joint_friction_scale": [0.60, 1.50],
            "comm_delay_ms": [1.0, 9.0],
            "ground_friction_mu": [0.55, 1.25],
            "slope_deg": [-10.0, 10.0],
            "stair_riser_m": [0.12, 0.19],
            "external_push_n": [0.0, 60.0],
            "spasm_torque_nm": [0.0, 12.0],
        },
    },
    "lightweight_hip_2dof": {
        "title": "Lightweight (< 3 kg) Daily Hip Wearable (Metabolic Saving)",
        "impairment": "incomplete_qdd",
        "dof_mode": "2dof",
        "obs_dim": len(OBS_SCHEMA),
        "act_dim": 2,
        "act_joints": ["left_hip_pitch", "right_hip_pitch"],
        "policy_rate_hz": 50,
        "control_rate_hz": 1000,
        "max_residual_nm": 8.0,
        "max_torque_nm": 18.0,
        "max_slew_nm_s": 180.0,
        "safe_damping_nm_s_rad": 1.2,
        "rom_rad": [-0.45, 1.20],
        "j_nom": 0.10,
        "b_nom": 0.18,
        "fallback_policy": "compliant_release",
        "reward_weights": {
            "metabolic_cost_reduction": 2.5,
            "gait_symmetry_si": 1.3,
            "torque_effort_l2": -0.08,
            "torque_smoothness_dt": -0.14,
            "acoustic_jerk_penalty": -0.6,
            "rom_wall_proximity": -1.0,
            "phri_cuff_shear": -0.7,
        },
        "domain_randomization": {
            "patient_mass_kg": [45.0, 95.0],
            "thigh_len_scale": [0.88, 1.12],
            "shank_len_scale": [0.88, 1.12],
            "cuff_stiffness_n_m": [1200.0, 3500.0],
            "cuff_damping_ns_m": [18.0, 65.0],
            "actuator_torque_scale": [0.88, 1.12],
            "joint_friction_scale": [0.70, 1.60],
            "comm_delay_ms": [2.0, 10.0],
            "ground_friction_mu": [0.50, 1.20],
            "slope_deg": [-10.0, 10.0],
            "stair_riser_m": [0.12, 0.19],
            "external_push_n": [0.0, 45.0],
            "spasm_torque_nm": [0.0, 6.0],
        },
    },
}


def build_rl_config(profile: str = "complete_sci_12dof") -> Dict[str, Any]:
    if profile not in RL_PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Choices: {sorted(RL_PROFILES)}")
    cfg = dict(RL_PROFILES[profile])
    cfg["profile"] = profile
    cfg["obs_schema"] = list(OBS_SCHEMA)
    cfg["action_mode"] = "residual_over_nominal_with_hocbf_shield"
    cfg["clinical_weight_policy"] = "locked_frozen_weights_only"
    cfg["curriculum_stages"] = [
        {"stage": 1, "name": "flat_nominal", "dr_scale": 0.3, "push_enabled": False},
        {"stage": 2, "name": "multi_terrain_ramp_stair", "dr_scale": 0.6, "push_enabled": False},
        {"stage": 3, "name": "full_dr_phri_perturbations", "dr_scale": 1.0, "push_enabled": True},
    ]
    return cfg


def sample_dr_episodes(profile: str = "complete_sci_12dof", count: int = 5, seed: int = 42) -> List[Dict[str, float]]:
    cfg = build_rl_config(profile)
    rng = random.Random(seed)
    dr = cfg["domain_randomization"]
    episodes: List[Dict[str, float]] = []
    for ep in range(count):
        sample: Dict[str, float] = {"episode": float(ep)}
        for key, (lo, hi) in dr.items():
            sample[key] = round(rng.uniform(lo, hi), 4)
        episodes.append(sample)
    return episodes


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Sim-to-Real RL & Domain Randomization configs")
    parser.add_argument("--profile", choices=sorted(RL_PROFILES), default="complete_sci_12dof")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.out_dir:
        out = pathlib.Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        payload = {
            "config": build_rl_config(args.profile),
            "sample_episodes": sample_dr_episodes(args.profile, args.episodes, args.seed),
        }
        target = out / "rl_training_config.json"
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(json.dumps({"wrote": str(target), "profile": args.profile, "episodes": args.episodes}, indent=2))
    elif args.demo:
        summary = {
            p: {
                "obs_dim": build_rl_config(p)["obs_dim"],
                "act_dim": build_rl_config(p)["act_dim"],
                "max_residual_nm": build_rl_config(p)["max_residual_nm"],
                "fallback_policy": build_rl_config(p)["fallback_policy"],
                "sample_ep0": sample_dr_episodes(p, 1, args.seed)[0],
            }
            for p in RL_PROFILES
        }
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(build_rl_config(args.profile), indent=2))


if __name__ == "__main__":
    main()
