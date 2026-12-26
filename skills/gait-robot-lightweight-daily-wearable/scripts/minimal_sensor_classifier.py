#!/usr/bin/env python3
"""Minimal-sensor (waist IMU + bilateral hip encoders) locomotion mode classifier.

Zero-dependency (Python 3 stdlib only). Includes dwell-time hysteresis to avoid
chattering transitions across STANDING, LEVEL_WALK, STAIR_ASCENT, STAIR_DESCENT,
and SIT_TO_STAND, plus phase-lead hip torque recommendations.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class MinimalSensorFrame:
    waist_pitch_deg: float       # Forward trunk lean positive
    vert_accel_g: float          # Net dynamic vertical acceleration (0 = static)
    hip_l_deg: float             # Flexion positive
    hip_r_deg: float
    hip_l_vel_deg_s: float
    hip_r_vel_deg_s: float


def classify_raw_mode(f: MinimalSensorFrame) -> str:
    """Instantaneous deterministic locomotion mode classification from minimal sensors."""
    mean_hip = 0.5 * (f.hip_l_deg + f.hip_r_deg)
    max_hip = max(f.hip_l_deg, f.hip_r_deg)
    hip_sym_diff = abs(f.hip_l_deg - f.hip_r_deg)
    max_vel = max(abs(f.hip_l_vel_deg_s), abs(f.hip_r_vel_deg_s))
    mean_vel = 0.5 * (f.hip_l_vel_deg_s + f.hip_r_vel_deg_s)

    # Sit-to-stand: both hips strongly flexed together + trunk leaning forward
    if mean_hip > 45.0 and hip_sym_diff < 20.0 and f.waist_pitch_deg > 18.0:
        return "SIT_TO_STAND"
    # Standing: low joint angles and low motion energy
    if abs(f.hip_l_deg) < 12.0 and abs(f.hip_r_deg) < 12.0 and max_vel < 15.0 and abs(f.vert_accel_g) < 0.08:
        return "STANDING"
    # Stair ascent: high single-leg flexion + forward pitch + positive upward accel
    if max_hip > 38.0 and f.waist_pitch_deg > 10.0 and f.vert_accel_g > 0.12:
        return "STAIR_ASCENT"
    # Stair descent: downward dynamic accel + lowering trend
    if f.vert_accel_g < -0.15 and mean_vel < -15.0:
        return "STAIR_DESCENT"
    return "LEVEL_WALK"


class HysteresisModeClassifier:
    """Wraps raw mode classification with dwell-time hysteresis (anti-chattering)."""

    def __init__(self, dwell_frames: int = 5, initial_mode: str = "STANDING") -> None:
        self.dwell_frames = max(1, dwell_frames)
        self.current_mode = initial_mode
        self._candidate = initial_mode
        self._streak = 0

    def update(self, frame: MinimalSensorFrame) -> str:
        raw = classify_raw_mode(frame)
        if raw == self.current_mode:
            self._candidate = raw
            self._streak = 0
            return self.current_mode
        if raw == self._candidate:
            self._streak += 1
        else:
            self._candidate = raw
            self._streak = 1
        if self._streak >= self.dwell_frames:
            self.current_mode = self._candidate
            self._streak = 0
        return self.current_mode


def recommend_hip_torque_nm(mode: str, phase_0_1: float, assist_level: int = 3) -> float:
    """Generate smooth phase-lead hip assist torque (Nm) for daily-assist wearables."""
    level_scale = max(0, min(5, assist_level)) / 5.0
    if mode == "STANDING":
        return 0.0
    if mode == "SIT_TO_STAND":
        return round(-14.0 * level_scale, 2)  # Bilateral extension assist
    if mode == "STAIR_ASCENT":
        return round(16.0 * level_scale * math.sin(2.0 * math.pi * (phase_0_1 + 0.08)), 2)
    if mode == "STAIR_DESCENT":
        return round(-6.0 * level_scale, 2)   # Gentle eccentric damping support
    # LEVEL_WALK with slight phase lead (+0.05 cycle)
    return round(10.0 * level_scale * math.sin(2.0 * math.pi * (phase_0_1 + 0.05)), 2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimal-sensor mode classifier demo")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        samples = [
            ("standing", MinimalSensorFrame(2.0, 0.01, 2.0, 1.0, 3.0, -2.0)),
            ("level_walk", MinimalSensorFrame(5.0, 0.08, 22.0, -10.0, 80.0, -60.0)),
            ("stair_ascent", MinimalSensorFrame(14.0, 0.22, 48.0, 8.0, 110.0, -35.0)),
            ("stair_descent", MinimalSensorFrame(4.0, -0.25, 18.0, 10.0, -45.0, -30.0)),
            ("sit_to_stand", MinimalSensorFrame(26.0, 0.18, 62.0, 60.0, -50.0, -48.0)),
        ]
        results: List[Dict] = []
        for label, fr in samples:
            mode = classify_raw_mode(fr)
            results.append({
                "scenario": label,
                "classified_mode": mode,
                "hip_torque_nm_lvl3": recommend_hip_torque_nm(mode, phase_0_1=0.2, assist_level=3),
            })
        print(json.dumps({"results": results}, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
