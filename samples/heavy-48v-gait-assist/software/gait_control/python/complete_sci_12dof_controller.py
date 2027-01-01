#!/usr/bin/env python3
"""Complete-SCI 12-DOF patient-specific anthropometric & IK verification script."""
import json, math

PATIENT = {
  "height_m": 1.8,
  "mass_kg": 120.0,
  "pelvis_width_m": 0.36,
  "trunk_height_m": 0.5184,
  "thigh_len_m": 0.44,
  "shank_len_m": 0.44,
  "ankle_height_m": 0.085,
  "foot_len_m": 0.275,
  "foot_width_m": 0.105
}
TORQUE_12DOF_NM = {
  "hip_pitch": {
    "peak_nm": 134.34,
    "rms_nm": 48.36
  },
  "hip_roll": {
    "peak_nm": 125.34,
    "rms_nm": 45.12
  },
  "hip_yaw": {
    "peak_nm": 12.73,
    "rms_nm": 4.58
  },
  "knee_pitch": {
    "peak_nm": 93.33,
    "rms_nm": 33.6
  },
  "ankle_pitch": {
    "peak_nm": 186.88,
    "rms_nm": 67.28
  },
  "ankle_roll": {
    "peak_nm": 35.15,
    "rms_nm": 12.65
  }
}
SUPPORT_POLYGON_M = {
  "foot_heel_x_m": -0.0825,
  "foot_toe_x_m": 0.1925,
  "foot_half_width_y_m": 0.0525,
  "double_stance_half_width_y_m": 0.2325
}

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
    print(json.dumps({
        "patient": PATIENT,
        "support_polygon_m": SUPPORT_POLYGON_M,
        "torque_12dof_nm": TORQUE_12DOF_NM,
        "sample_ik_rad": {"hip_pitch": qh, "knee_pitch": qk, "ankle_pitch": qa},
    }, indent=2))
