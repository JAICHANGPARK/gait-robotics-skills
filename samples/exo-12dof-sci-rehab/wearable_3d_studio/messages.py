"""Shared message definitions between sim_plugin.py and viewer_plugin.py."""

import dataclasses
from mujoco.studio import messages


@dataclasses.dataclass(frozen=True)
class RehabConfig(messages.Snapshot):
  """UI -> sim: live clinical rehab & disorder algorithm parameters."""

  session_mode: str = "auto_full"
  disorder: str = "complete_sci"
  target_speed: float = 0.48
  stride_scale: float = 1.0
  squat_depth: float = 0.28
  assist_pct: float = 65.0
  show_therapists: bool = True


@dataclasses.dataclass(frozen=True)
class ModeCommand(messages.Event):
  """UI -> sim: switch clinical exercise cleanly from live buttons."""

  mode: str = "auto_full"
  reposition_to_bench: bool = False


@dataclasses.dataclass(frozen=True)
class PushEvent(messages.Event):
  """UI -> sim: apply a timed external perturbation push on pelvis."""

  force_x_n: float = 80.0
  duration_s: float = 0.15


@dataclasses.dataclass(frozen=True)
class RehabTelemetry(messages.Snapshot):
  """sim -> UI: latest-wins summary of live rehab session physics & kinematics."""

  sim_time: float = 0.0
  phase_label: str = "SEATED_DONNING"
  disorder: str = "complete_sci"
  distance_x: float = 0.0
  lateral_y: float = 0.0
  speed_mps: float = 0.0
  steps: int = 0
  squat_reps: int = 0
  squat_subphase: str = "-"
  knee_deg: float = 0.0
  tilt_deg: float = 0.0
  left_grf_n: float = 0.0
  right_grf_n: float = 0.0
  push_active: bool = False
  # Bilateral joint angles & attitude for live ImPlot trajectory graphs
  l_hip_deg: float = 0.0
  r_hip_deg: float = 0.0
  l_knee_deg: float = 0.0
  r_knee_deg: float = 0.0
  l_ankle_deg: float = 0.0
  r_ankle_deg: float = 0.0
  pelvis_z: float = 0.58
  pitch_deg: float = 0.0
  roll_deg: float = 0.0
  peak_torque_nm: float = 0.0
  # 3D world trajectories for live extra_geoms trails
  lf_xyz: tuple[float, float, float] = (0.12, 0.115, 0.095)
  rf_xyz: tuple[float, float, float] = (0.12, -0.115, 0.095)
  com_xyz: tuple[float, float, float] = (-0.14, 0.0, 0.58)
