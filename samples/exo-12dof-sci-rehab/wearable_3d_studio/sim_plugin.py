"""Simulation-side MuJoCo Studio plugin for the full clinical rehab exoskeleton.

Loads assets/wearable_exo.xml via MjSpec.from_file, adds the clinical gait-lab
floor (25 m walkway with cyan rails & 1 m distance markers) AND the 3D clinical
therapy bench (seat top at Z=0.500 m), and drives the full clinical session:
  Seated Donning -> Sit-to-Stand -> Squat Strength Training -> Stand-to-Sit
  -> Seated Rest -> Sit-to-Stand -> 3D SIMBICON Gait Training
with 4 selectable disorder-specific control algorithms.
"""

import math
import pathlib

import messages as user_messages
import mujoco
import numpy as np
from mujoco.studio import messages
from mujoco.studio import plugin
from walking_controller import WearableGaitController, quat_to_rpy, smoothstep

WORKSPACE_DIR = pathlib.Path(__file__).resolve().parent
EXO_XML = WORKSPACE_DIR / "assets" / "wearable_exo.xml"


def _add_therapy_bench(world: mujoco.MjsBody) -> None:
  """Add a sleek 3D clinical rehabilitation therapy bench (top at Z=0.500 m)."""
  world.add_geom(
      name="bench_seat",
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.24, 0.0, 0.475],
      size=[0.20, 0.30, 0.025],
      rgba=[0.17, 0.21, 0.27, 1.0],
      contype=1,
      conaffinity=2,
      condim=3,
      friction=[0.7, 0.01, 0.001],
  )
  world.add_geom(
      name="bench_skirt",
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.24, 0.0, 0.432],
      size=[0.18, 0.28, 0.020],
      rgba=[0.90, 0.93, 0.96, 1.0],
      contype=0,
      conaffinity=0,
  )
  world.add_geom(
      name="bench_rear_rail",
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.425, 0.0, 0.525],
      size=[0.016, 0.28, 0.026],
      rgba=[0.54, 0.59, 0.65, 1.0],
      contype=0,
      conaffinity=0,
  )
  for lx in (-0.39, -0.09):
    for ly in (-0.25, 0.25):
      world.add_geom(
          name=f"bench_leg_{lx:.2f}_{ly:.2f}",
          type=mujoco.mjtGeom.mjGEOM_CYLINDER,
          pos=[lx, ly, 0.215],
          size=[0.020, 0.215, 0.0],
          rgba=[0.58, 0.63, 0.69, 1.0],
          contype=0,
          conaffinity=0,
      )


def _add_spotter_therapists(spec: mujoco.MjSpec, world: mujoco.MjsBody) -> None:
  """Add left & right accompanying clinical physical therapists (mocap, zero physics interference)."""
  spec.add_material(name="mat_therapist_scrubs", rgba=[0.10, 0.48, 0.54, 1.0], metallic=0.0, roughness=0.72)
  spec.add_material(name="mat_therapist_skin", rgba=[0.84, 0.79, 0.76, 1.0], metallic=0.0, roughness=0.56)
  spec.add_material(name="mat_therapist_white", rgba=[0.93, 0.95, 0.97, 1.0], metallic=0.0, roughness=0.45)

  mesh_files = (
      "therapist_l_upper_scrubs",
      "therapist_l_upper_body",
      "therapist_l_badge_white",
      "therapist_r_upper_scrubs",
      "therapist_r_upper_body",
      "therapist_r_badge_white",
      "therapist_leg_scrubs",
      "therapist_leg_shoe",
  )
  for mf in mesh_files:
    spec.add_mesh(name=mf, file=f"{mf}.obj", inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)

  def _add_visual_geom(body: mujoco.MjsBody, mesh_name: str, mat_name: str) -> None:
    body.add_geom(
        type=mujoco.mjtGeom.mjGEOM_MESH,
        meshname=mesh_name,
        material=mat_name,
        group=2,
        contype=0,
        conaffinity=0,
        mass=0.0,
        density=0.0,
    )

  for side, s_lower in (("L", "l"), ("R", "r")):
    ub = world.add_body(name=f"therapist_{side}_upper", pos=[0.0, 0.0, -5.0], mocap=True)
    _add_visual_geom(ub, f"therapist_{s_lower}_upper_scrubs", "mat_therapist_scrubs")
    _add_visual_geom(ub, f"therapist_{s_lower}_upper_body", "mat_therapist_skin")
    _add_visual_geom(ub, f"therapist_{s_lower}_badge_white", "mat_therapist_white")
    for leg in ("leg_l", "leg_r"):
      lb = world.add_body(name=f"therapist_{side}_{leg}", pos=[0.0, 0.0, -5.0], mocap=True)
      _add_visual_geom(lb, "therapist_leg_scrubs", "mat_therapist_scrubs")
      _add_visual_geom(lb, "therapist_leg_shoe", "mat_therapist_white")


def _quat_from_euler_yz(pitch: float, yaw: float) -> list[float]:
  """Quaternion [w, x, y, z] for yaw around Z then pitch around local Y."""
  cy, sy = math.cos(yaw * 0.5), math.sin(yaw * 0.5)
  cp, sp = math.cos(pitch * 0.5), math.sin(pitch * 0.5)
  # q_z(yaw) * q_y(pitch)
  return [cy * cp, -sy * sp, cy * sp, sy * cp]


def update_spotter_therapists(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    phase_label: str,
    show: bool = True,
    close_spotter: bool = False,
) -> None:
  """Update mocap poses for left & right accompanying physical therapists."""
  names = (
      "therapist_L_upper", "therapist_L_leg_l", "therapist_L_leg_r",
      "therapist_R_upper", "therapist_R_leg_l", "therapist_R_leg_r",
  )
  mids = {}
  for n in names:
    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
    if bid < 0:
      return
    mid = int(model.body_mocapid[bid])
    if mid < 0:
      return
    mids[n] = mid

  if not show:
    for mid in mids.values():
      data.mocap_pos[mid] = [0.0, 0.0, -5.0]
      data.mocap_quat[mid] = [1.0, 0.0, 0.0, 0.0]
    return

  px = float(data.qpos[0])
  py = float(data.qpos[1])
  pz = float(data.qpos[2])

  is_walking = phase_label == "GAIT_TRAINING"
  base_x = max(-0.22, px - 0.22)
  bob = 0.0
  stride = 0.0
  crouch = 0.0
  if is_walking:
    sp = px * (2.0 * math.pi / 0.82)
    stride = 0.14 * math.sin(sp)
    bob = 0.008 * abs(math.sin(sp))
  elif pz < 0.78:
    crouch = 0.045

  hip_z = 0.94 + bob - crouch

  if close_spotter:
    # Far-side primary PT spotting close behind PEL-125 grab handle; hide near-side therapist so legs/exo stay clear
    for n_hide in ("therapist_R_upper", "therapist_R_leg_l", "therapist_R_leg_r"):
      data.mocap_pos[mids[n_hide]] = [0.0, 0.0, -5.0]
      data.mocap_quat[mids[n_hide]] = [1.0, 0.0, 0.0, 0.0]
    tx = px - 0.34
    ty = py + 0.44
    yaw = math.radians(-24.0)
    cy, sy = math.cos(yaw), math.sin(yaw)
    data.mocap_pos[mids["therapist_L_upper"]] = [tx, ty, hip_z]
    data.mocap_quat[mids["therapist_L_upper"]] = _quat_from_euler_yz(0.07, yaw)
    for leg, ly_off, lp in (("leg_l", +0.095, +stride), ("leg_r", -0.095, -stride)):
      lx = tx - sy * ly_off
      ly = ty + cy * ly_off
      data.mocap_pos[mids[f"therapist_L_{leg}"]] = [lx, ly, hip_z]
      data.mocap_quat[mids[f"therapist_L_{leg}"]] = _quat_from_euler_yz(lp, yaw)
    return

  for side, y_sign, yaw_deg in (("L", +1.0, -16.0), ("R", -1.0, +16.0)):
    tx = base_x
    ty = py + y_sign * 0.74
    yaw = math.radians(yaw_deg)
    cy, sy = math.cos(yaw), math.sin(yaw)

    data.mocap_pos[mids[f"therapist_{side}_upper"]] = [tx, ty, hip_z]
    data.mocap_quat[mids[f"therapist_{side}_upper"]] = _quat_from_euler_yz(0.06 if not is_walking else 0.02, yaw)

    # Slight opposite phase between left and right therapist so it feels natural
    leg_swing = stride if side == "L" else -stride
    for leg, ly_off, lp in (("leg_l", +0.095, +leg_swing), ("leg_r", -0.095, -leg_swing)):
      lx = tx - sy * ly_off
      ly = ty + cy * ly_off
      data.mocap_pos[mids[f"therapist_{side}_{leg}"]] = [lx, ly, hip_z]
      data.mocap_quat[mids[f"therapist_{side}_{leg}"]] = _quat_from_euler_yz(lp, yaw)


def _add_parallel_handrails(world: mujoco.MjsBody, rail_y: float = 0.90, rail_z: float = 0.88) -> None:
  """Add brushed stainless clinical parallel rehab handrails along the gait-lab walkway."""
  x0, x1 = 0.10, 12.10
  for side, sy in (("L", +rail_y), ("R", -rail_y)):
    world.add_geom(
        name=f"parallel_rail_top_{side}",
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[x0, sy, rail_z, x1, sy, rail_z],
        size=[0.017, 0.0, 0.0],
        rgba=[0.78, 0.82, 0.87, 1.0],
        contype=0,
        conaffinity=0,
    )
    for k, px in enumerate((0.10, 2.10, 4.10, 6.10, 8.10, 10.10, 12.10)):
      world.add_geom(
          name=f"parallel_rail_post_{side}_{k}",
          type=mujoco.mjtGeom.mjGEOM_CYLINDER,
          fromto=[px, sy, 0.015, px, sy, rail_z - 0.012],
          size=[0.013, 0.0, 0.0],
          rgba=[0.66, 0.71, 0.76, 1.0],
          contype=0,
          conaffinity=0,
      )
      world.add_geom(
          name=f"parallel_rail_base_{side}_{k}",
          type=mujoco.mjtGeom.mjGEOM_CYLINDER,
          pos=[px, sy, 0.008],
          size=[0.062, 0.008, 0.0],
          rgba=[0.20, 0.24, 0.29, 1.0],
          contype=0,
          conaffinity=0,
      )
      world.add_geom(
          name=f"parallel_rail_collar_{side}_{k}",
          type=mujoco.mjtGeom.mjGEOM_CYLINDER,
          pos=[px, sy, rail_z - 0.032],
          size=[0.020, 0.016, 0.0],
          rgba=[0.04, 0.58, 0.72, 1.0],
          contype=0,
          conaffinity=0,
      )


def _add_forearm_crutches(spec: mujoco.MjSpec, world: mujoco.MjsBody) -> None:
  """Add bilateral Loftstrand forearm crutches with CrutchUI-2L grip control pods (mocap, zero interference)."""
  del spec
  for side in ("L", "R"):
    ub = world.add_body(name=f"crutch_{side}_upper", pos=[0.0, 0.0, -5.0], mocap=True)
    # Ergonomic rubber hand grip (+X forward)
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[-0.045, 0.0, 0.0, 0.060, 0.0, 0.0],
        size=[0.017, 0.0, 0.0],
        material="mat_strap_padding",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    # CrutchUI-2L thumb control pod on front of grip + cyan Mode LED + red Stop button
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.052, 0.0, 0.018],
        size=[0.018, 0.014, 0.010],
        material="mat_gunmetal_dark",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_SPHERE,
        pos=[0.058, 0.0, 0.029],
        size=[0.0055, 0.0, 0.0],
        material="mat_accent_cyan",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_SPHERE,
        pos=[0.044, 0.0, 0.029],
        size=[0.0055, 0.0, 0.0],
        material="mat_estop_red",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    # Upper carbon shaft + anodized teal locking collar
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        fromto=[0.0, 0.0, -0.34, 0.0, 0.0, 0.24],
        size=[0.011, 0.0, 0.0],
        material="mat_carbon_dark",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        fromto=[0.0, 0.0, -0.355, 0.0, 0.0, -0.315],
        size=[0.015, 0.0, 0.0],
        material="mat_anodized_teal",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    # Loftstrand open C-shaped forearm cuff cradling the forearm (Z = +0.20..+0.255)
    ub.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.036, 0.0, 0.232],
        size=[0.010, 0.040, 0.026],
        material="mat_ceramic_white",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    for y_s in (-0.040, +0.040):
      ub.add_geom(
          type=mujoco.mjtGeom.mjGEOM_BOX,
          pos=[-0.004, y_s, 0.232],
          size=[0.034, 0.008, 0.024],
          material="mat_ceramic_white",
          contype=0,
          conaffinity=0,
          mass=0.0,
      )
      ub.add_geom(
          type=mujoco.mjtGeom.mjGEOM_CAPSULE,
          fromto=[-0.036, y_s, 0.256, 0.028, y_s, 0.256],
          size=[0.006, 0.0, 0.0],
          material="mat_anodized_teal",
          contype=0,
          conaffinity=0,
          mass=0.0,
      )

    # Lower telescoping titanium shaft + flared EPDM rubber ferrule tip at Z=0
    lb = world.add_body(name=f"crutch_{side}_lower", pos=[0.0, 0.0, -5.0], mocap=True)
    lb.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        fromto=[0.0, 0.0, 0.0, 0.0, 0.0, 0.042],
        size=[0.022, 0.0, 0.0],
        material="mat_gunmetal_dark",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    lb.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        fromto=[0.0, 0.0, 0.042, 0.0, 0.0, 0.56],
        size=[0.009, 0.0, 0.0],
        material="mat_titanium_machined",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )


def _quat_from_crutch_axis(p_grip: np.ndarray, p_tip: np.ndarray) -> np.ndarray:
  ez = p_grip - p_tip
  norm = float(np.linalg.norm(ez))
  if norm < 1e-4:
    return np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float64)
  ez = ez / norm
  fwd = np.array([1.0, 0.0, 0.0], dtype=np.float64)
  ey = np.cross(ez, fwd)
  yn = float(np.linalg.norm(ey))
  ey = ey / yn if yn > 1e-4 else np.array([0.0, 1.0, 0.0], dtype=np.float64)
  ex = np.cross(ey, ez)
  rot = np.column_stack((ex, ey, ez)).ravel()
  q = np.zeros(4, dtype=np.float64)
  mujoco.mju_mat2Quat(q, rot)
  return q


def update_forearm_crutches(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    ctrl: WearableGaitController,
    show: bool = True,
) -> None:
  """Update bilateral Loftstrand forearm crutches with reciprocal 2-point clinical gait plant."""
  mids = {}
  for n in ("crutch_L_upper", "crutch_L_lower", "crutch_R_upper", "crutch_R_lower"):
    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
    if bid < 0:
      return
    mid = int(model.body_mocapid[bid])
    if mid < 0:
      return
    mids[n] = mid

  if not show:
    for mid in mids.values():
      data.mocap_pos[mid] = [0.0, 0.0, -5.0]
      data.mocap_quat[mid] = [1.0, 0.0, 0.0, 0.0]
    return

  la_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_arm")
  ra_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "right_arm")
  if la_id < 0 or ra_id < 0:
    return

  p_grip_l = data.xpos[la_id] + data.xmat[la_id].reshape(3, 3) @ np.array([0.081, +0.081, -0.621])
  p_grip_r = data.xpos[ra_id] + data.xmat[ra_id].reshape(3, 3) @ np.array([0.081, -0.081, -0.621])

  py = float(data.qpos[1])
  if ctrl.phase_label != "GAIT_TRAINING":
    # Planted firmly on Z=0 slightly ahead & lateral to patient during seated/STS/squat/stand
    tx_l = max(0.24, float(p_grip_l[0]) + 0.10)
    tx_r = max(0.24, float(p_grip_r[0]) + 0.10)
    p_tip_l = np.array([tx_l, py + 0.35, 0.0], dtype=np.float64)
    p_tip_r = np.array([tx_r, py - 0.35, 0.0], dtype=np.float64)
    ctrl._crutch_l_tip = p_tip_l[:2].copy()
    ctrl._crutch_r_tip = p_tip_r[:2].copy()
    ctrl._crutch_inited = False
  else:
    if not getattr(ctrl, "_crutch_inited", False):
      ctrl._crutch_l_tip = np.array([float(ctrl.lf_pos[0]) + 0.16, float(ctrl.lf_pos[1]) + 0.24], dtype=np.float64)
      ctrl._crutch_r_tip = np.array([float(ctrl.rf_pos[0]) + 0.16, float(ctrl.rf_pos[1]) - 0.24], dtype=np.float64)
      ctrl._crutch_l_start = ctrl._crutch_l_tip.copy()
      ctrl._crutch_r_start = ctrl._crutch_r_tip.copy()
      ctrl._crutch_prev_sub = ctrl.gait_subphase
      ctrl._crutch_inited = True

    if ctrl.gait_subphase != getattr(ctrl, "_crutch_prev_sub", ""):
      ctrl._crutch_l_start = ctrl._crutch_l_tip.copy()
      ctrl._crutch_r_start = ctrl._crutch_r_tip.copy()
      ctrl._crutch_prev_sub = ctrl.gait_subphase

    u = max(0.0, min(1.0, float(ctrl.st_t) / max(0.20, float(ctrl._t_ss_cur))))
    su = smoothstep(u)
    s_arc = math.sin(math.pi * u)

    if ctrl.gait_subphase == "SS_LEFT_STANCE":
      # Right leg swinging -> Right crutch planted, Left crutch swings reciprocally forward
      tgt_lx = float(ctrl.lf_pos[0]) + float(ctrl._cur_step_len) + 0.12
      tgt_ly = float(ctrl.lf_pos[1]) + 0.24
      lx = float(ctrl._crutch_l_start[0]) + su * (tgt_lx - float(ctrl._crutch_l_start[0]))
      ly = float(ctrl._crutch_l_start[1]) + su * (tgt_ly - float(ctrl._crutch_l_start[1]))
      ctrl._crutch_l_tip = np.array([lx, ly], dtype=np.float64)
      p_tip_l = np.array([lx, ly, 0.042 * s_arc], dtype=np.float64)
      p_tip_r = np.array([float(ctrl._crutch_r_tip[0]), float(ctrl._crutch_r_tip[1]), 0.0], dtype=np.float64)
    elif ctrl.gait_subphase == "SS_RIGHT_STANCE":
      # Left leg swinging -> Left crutch planted, Right crutch swings reciprocally forward
      tgt_rx = float(ctrl.rf_pos[0]) + float(ctrl._cur_step_len) + 0.12
      tgt_ry = float(ctrl.rf_pos[1]) - 0.24
      rx = float(ctrl._crutch_r_start[0]) + su * (tgt_rx - float(ctrl._crutch_r_start[0]))
      ry = float(ctrl._crutch_r_start[1]) + su * (tgt_ry - float(ctrl._crutch_r_start[1]))
      ctrl._crutch_r_tip = np.array([rx, ry], dtype=np.float64)
      p_tip_l = np.array([float(ctrl._crutch_l_tip[0]), float(ctrl._crutch_l_tip[1]), 0.0], dtype=np.float64)
      p_tip_r = np.array([rx, ry, 0.042 * s_arc], dtype=np.float64)
    else:
      # Double support: BOTH crutches planted flush at Z=0 (4-point stability tripod!)
      p_tip_l = np.array([float(ctrl._crutch_l_tip[0]), float(ctrl._crutch_l_tip[1]), 0.0], dtype=np.float64)
      p_tip_r = np.array([float(ctrl._crutch_r_tip[0]), float(ctrl._crutch_r_tip[1]), 0.0], dtype=np.float64)

  # Ensure grips never cause tips to invert underground
  p_tip_l[2] = max(0.0, float(p_tip_l[2]))
  p_tip_r[2] = max(0.0, float(p_tip_r[2]))

  q_l = _quat_from_crutch_axis(p_grip_l, p_tip_l)
  q_r = _quat_from_crutch_axis(p_grip_r, p_tip_r)
  data.mocap_pos[mids["crutch_L_upper"]] = p_grip_l
  data.mocap_quat[mids["crutch_L_upper"]] = q_l
  data.mocap_pos[mids["crutch_L_lower"]] = p_tip_l
  data.mocap_quat[mids["crutch_L_lower"]] = q_l
  data.mocap_pos[mids["crutch_R_upper"]] = p_grip_r
  data.mocap_quat[mids["crutch_R_upper"]] = q_r
  data.mocap_pos[mids["crutch_R_lower"]] = p_tip_r
  data.mocap_quat[mids["crutch_R_lower"]] = q_r


N_TREADMILL_CLEATS = 18


def _add_treadmill_and_bws_gantry(spec: mujoco.MjSpec, world: mujoco.MjsBody) -> None:
  """Add realistic raised 15 cm medical rehab treadmill (h/p/cosmos / Woodway class) + BWS gantry.

  Renders a stationary hospital room floor at Z = -0.15 m inside treadmill_frame so the entire
  treadmill sits firmly planted (zero sliding world grid) while the Galilean slat belt scrolls cleanly.
  All geoms are mocap with contype=0/conaffinity=0/mass=0.0 so Z=0 contact physics is untouched.
  """
  del spec
  tm = world.add_body(name="treadmill_frame", pos=[0.0, 0.0, -5.0], mocap=True)

  # --- 1. Stationary Clinical Room Floor (Z = -0.150 m) ---
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[0.0, 0.0, -0.160],
      size=[16.0, 16.0, 0.010],
      rgba=[0.84, 0.87, 0.90, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Subtle stationary hospital floor tile joints (±4 m, 1.0 m pitch)
  for k in range(-4, 5):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[float(k), 0.0, -0.1495],
        size=[0.008, 4.5, 0.0005],
        rgba=[0.74, 0.78, 0.83, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.0, float(k), -0.1495],
        size=[4.5, 0.008, 0.0005],
        rgba=[0.74, 0.78, 0.83, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
  # Dark anti-fatigue rubber equipment mat right beneath the treadmill
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.05, 0.0, -0.148],
      size=[1.78, 0.85, 0.002],
      rgba=[0.18, 0.21, 0.25, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )

  # --- 2. Raised 15 cm Medical Treadmill Chassis (Z = -0.146 .. -0.002 m) ---
  # Heavy charcoal steel deck core
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[0.12, 0.0, -0.078],
      size=[1.16, 0.54, 0.068],
      rgba=[0.14, 0.17, 0.21, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # 4 rubber leveling feet grounded onto anti-fatigue mat
  for fx in (-0.92, +1.14):
    for fy in (-0.50, +0.50):
      tm.add_geom(
          type=mujoco.mjtGeom.mjGEOM_BOX,
          pos=[fx, fy, -0.142],
          size=[0.06, 0.05, 0.008],
          rgba=[0.08, 0.09, 0.11, 1.0],
          contype=0,
          conaffinity=0,
          mass=0.0,
      )
  # Clean medical-white side shrouds + anodized teal medical accent stripe
  for sy_s, sy_st in ((-0.56, -0.581), (+0.56, +0.581)):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.12, sy_s, -0.072],
        size=[1.14, 0.020, 0.068],
        rgba=[0.90, 0.92, 0.95, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.12, sy_st, -0.032],
        size=[1.08, 0.004, 0.011],
        material="mat_anodized_teal",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # --- 3. Raised Sloped Front Motor Hood (X = +0.92 .. +1.36 m) ---
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[1.14, 0.0, -0.025],
      size=[0.22, 0.56, 0.115],
      rgba=[0.90, 0.92, 0.95, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[1.12, 0.0, 0.098],
      size=[0.20, 0.52, 0.024],
      euler=[0.0, 0.14, 0.0],
      rgba=[0.16, 0.19, 0.24, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Front motor cooling louver slats
  for vz in (-0.075, -0.045, -0.015, 0.015, 0.045):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[1.362, 0.0, vz],
        size=[0.004, 0.34, 0.007],
        rgba=[0.22, 0.26, 0.32, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # --- 4. Matte Black Woodway Running Belt + Raised Non-Slip Footboards ---
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.03, 0.0, -0.003],
      size=[0.95, 0.38, 0.002],
      rgba=[0.07, 0.08, 0.10, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  for sy in (-0.475, +0.475):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.02, sy, 0.004],
        size=[0.96, 0.085, 0.010],
        rgba=[0.17, 0.20, 0.24, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
  for sy_y in (-0.392, +0.392):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.02, sy_y, 0.011],
        size=[0.95, 0.012, 0.004],
        rgba=[0.94, 0.74, 0.14, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # Visible rear drive roller & sloped rear access ramp descending to Z = -0.15 m floor
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      fromto=[-0.99, -0.40, -0.052, -0.99, 0.40, -0.052],
      size=[0.044, 0.0, 0.0],
      rgba=[0.48, 0.54, 0.61, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-1.28, 0.0, -0.078],
      size=[0.28, 0.44, 0.008],
      euler=[0.0, -0.27, 0.0],
      rgba=[0.56, 0.61, 0.67, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Anti-slip grip strips on rear access ramp
  for rk in (-0.18, -0.06, 0.06, 0.18):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-1.28 + rk, 0.0, -0.070 + rk * 0.276],
        size=[0.014, 0.42, 0.002],
        euler=[0.0, -0.27, 0.0],
        rgba=[0.18, 0.21, 0.25, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # --- 5. Swept Upright Masts & Angled 30° Medical Touchscreen Console ---
  for sy in (-0.45, +0.45):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[1.08, sy, 0.06, 0.92, sy, 1.16],
        size=[0.032, 0.0, 0.0],
        rgba=[0.20, 0.24, 0.30, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CAPSULE,
      fromto=[0.92, -0.45, 1.16, 0.92, 0.45, 1.16],
      size=[0.026, 0.0, 0.0],
      rgba=[0.22, 0.26, 0.32, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Angled console child body tilted 30° toward patient (-0.52 rad about +Y)
  console = tm.add_body(name="treadmill_console", pos=[0.90, 0.0, 1.22], euler=[0.0, -0.52, 0.0])
  console.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      size=[0.14, 0.39, 0.032],
      rgba=[0.15, 0.19, 0.24, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  console.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.005, 0.0, 0.035],
      size=[0.095, 0.23, 0.006],
      material="mat_accent_cyan",
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Green START button & red E-Stop mushroom with yellow collar
  console.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      pos=[-0.02, +0.29, 0.042],
      size=[0.022, 0.012, 0.0],
      rgba=[0.12, 0.80, 0.42, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  console.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      pos=[-0.02, -0.29, 0.036],
      size=[0.036, 0.006, 0.0],
      rgba=[0.94, 0.78, 0.12, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  console.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      pos=[-0.02, -0.29, 0.052],
      size=[0.024, 0.014, 0.0],
      material="mat_estop_red",
      contype=0,
      conaffinity=0,
      mass=0.0,
  )

  # --- 6. Full-Length Double-Tier Stainless Parallel Handrails (Y = ±0.45 m) ---
  for sy in (-0.45, +0.45):
    # Upper Ø34 mm rail (Z = 0.90 m) + ergonomic grip sleeve
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[-0.78, sy, 0.90, 0.96, sy, 0.90],
        size=[0.017, 0.0, 0.0],
        rgba=[0.80, 0.84, 0.89, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[0.05, sy, 0.90, 0.55, sy, 0.90],
        size=[0.0195, 0.0, 0.0],
        rgba=[0.16, 0.19, 0.23, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    # Lower Ø26 mm secondary rail (Z = 0.72 m)
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_CAPSULE,
        fromto=[-0.78, sy, 0.72, 0.98, sy, 0.72],
        size=[0.013, 0.0, 0.0],
        rgba=[0.74, 0.79, 0.84, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    # Rear & mid vertical stanchions bolted into side footboards
    for sx_p in (-0.76, +0.10):
      tm.add_geom(
          type=mujoco.mjtGeom.mjGEOM_CYLINDER,
          fromto=[sx_p, sy, 0.00, sx_p, sy, 0.90],
          size=[0.017, 0.0, 0.0],
          rgba=[0.62, 0.67, 0.73, 1.0],
          contype=0,
          conaffinity=0,
          mass=0.0,
      )

  # --- 7. Overhead Ceiling BWS Track Gantry (offset rear X = -0.35 m for clear side view!) ---
  for sy in (-1.06, +1.06):
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.35, sy, 1.165],
        size=[0.048, 0.048, 1.315],
        rgba=[0.74, 0.78, 0.84, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    tm.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[-0.35, sy, -0.135],
        size=[0.17, 0.15, 0.015],
        rgba=[0.20, 0.24, 0.30, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
  # Crossbeam + overhead longitudinal I-beam rail
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.35, 0.0, 2.48],
      size=[0.055, 1.10, 0.055],
      rgba=[0.72, 0.77, 0.82, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[0.20, 0.0, 2.52],
      size=[0.65, 0.065, 0.070],
      rgba=[0.30, 0.35, 0.42, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  # Motorized BWS winch trolley
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_BOX,
      pos=[-0.04, 0.0, 2.40],
      size=[0.12, 0.11, 0.055],
      material="mat_anodized_teal",
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  tm.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      pos=[-0.04, 0.0, 2.34],
      size=[0.036, 0.025, 0.0],
      rgba=[0.18, 0.22, 0.28, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )

  # --- 8. 18 Galilean Zero-Slip Woodway Rubber Slat Treads + Center Alignment Dashes ---
  for i in range(N_TREADMILL_CLEATS):
    cb = world.add_body(name=f"treadmill_cleat_{i}", pos=[0.0, 0.0, -5.0], mocap=True)
    cb.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        size=[0.024, 0.365, 0.0012],
        rgba=[0.18, 0.21, 0.25, 1.0],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
    cb.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.0, 0.0, 0.0005],
        size=[0.010, 0.035, 0.0012],
        rgba=[0.62, 0.70, 0.78, 0.80],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # Overhead spreader bar + twin carabiner rings
  sb = world.add_body(name="bws_spreader_bar", pos=[0.0, 0.0, -5.0], mocap=True)
  sb.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CAPSULE,
      fromto=[0.0, -0.22, 0.0, 0.0, +0.22, 0.0],
      size=[0.016, 0.0, 0.0],
      material="mat_titanium_machined",
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  for sy in (-0.22, +0.22):
    sb.add_geom(
        type=mujoco.mjtGeom.mjGEOM_SPHERE,
        pos=[0.0, sy, -0.016],
        size=[0.018, 0.0, 0.0],
        material="mat_cam_orange",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )

  # Vertical winch steel cable + L/R diagonal orange BWS harness straps
  cv = world.add_body(name="bws_cable_vert", pos=[0.0, 0.0, -5.0], mocap=True)
  cv.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      fromto=[0.0, 0.0, -0.24, 0.0, 0.0, 0.24],
      size=[0.0055, 0.0, 0.0],
      rgba=[0.72, 0.76, 0.80, 1.0],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  for side in ("L", "R"):
    st = world.add_body(name=f"bws_strap_{side}", pos=[0.0, 0.0, -5.0], mocap=True)
    st.add_geom(
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.0, 0.0, 0.0],
        size=[0.008, 0.018, 0.42],
        material="mat_cam_orange",
        contype=0,
        conaffinity=0,
        mass=0.0,
    )


def update_treadmill_and_bws(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    ctrl: WearableGaitController,
    show: bool = True,
) -> None:
  """Update treadmill deck (Galilean frame), zero-slip cleats, and ceiling BWS straps anchored to PEL_122."""
  names = ["treadmill_frame", "bws_spreader_bar", "bws_cable_vert", "bws_strap_L", "bws_strap_R"] + [
      f"treadmill_cleat_{i}" for i in range(N_TREADMILL_CLEATS)
  ]
  mids = {}
  for n in names:
    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, n)
    if bid < 0:
      return
    mid = int(model.body_mocapid[bid])
    if mid < 0:
      return
    mids[n] = mid

  if not show:
    for mid in mids.values():
      data.mocap_pos[mid] = [0.0, 0.0, -5.0]
      data.mocap_quat[mid] = [1.0, 0.0, 0.0, 0.0]
    return

  px = float(data.qpos[0])
  py_lane = float(ctrl.gait_y_lane)
  data.mocap_pos[mids["treadmill_frame"]] = [px, py_lane, 0.0]
  data.mocap_quat[mids["treadmill_frame"]] = [1.0, 0.0, 0.0, 0.0]

  # Galilean-exact zero-slip Woodway slat cleats scrolling across [-0.95, +0.89] (span = 1.84 m)
  span = 1.84
  pitch = span / float(N_TREADMILL_CLEATS)
  for i in range(N_TREADMILL_CLEATS):
    s_i = ((i * pitch - px) % span) - 0.95
    data.mocap_pos[mids[f"treadmill_cleat_{i}"]] = [px + s_i, py_lane, -0.0005]
    data.mocap_quat[mids[f"treadmill_cleat_{i}"]] = [1.0, 0.0, 0.0, 0.0]

  # Spreader bar + vertical cable anchored overhead above pelvis
  p_spread = np.array([px - 0.04, py_lane, 1.90], dtype=np.float64)
  data.mocap_pos[mids["bws_spreader_bar"]] = p_spread
  data.mocap_quat[mids["bws_spreader_bar"]] = [1.0, 0.0, 0.0, 0.0]
  data.mocap_pos[mids["bws_cable_vert"]] = [px - 0.04, py_lane, 2.14]
  data.mocap_quat[mids["bws_cable_vert"]] = [1.0, 0.0, 0.0, 0.0]

  # Exact live 3D coordinates of PEL_122_BWS_Harness_DRing_L/R on pelvis
  pel_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
  if pel_id < 0:
    return
  p_pel = data.xpos[pel_id]
  r_pel = data.xmat[pel_id].reshape(3, 3)
  # PEL_122 CAD: X=±116 mm, Y=-36 mm, Z=134.4 mm -> MuJoCo xf_pel: x=(y-54)/1000=-0.090, y=-x/1000=∓0.116, z=(z+8)/1000=0.1424
  for side, y_dring, y_sp in (("L", +0.116, +0.22), ("R", -0.116, -0.22)):
    p_dr = p_pel + r_pel @ np.array([-0.090, y_dring, 0.1424], dtype=np.float64)
    p_top = p_spread + np.array([0.0, y_sp, -0.016], dtype=np.float64)
    mid = 0.5 * (p_dr + p_top)
    q = _quat_from_crutch_axis(p_top, p_dr)
    data.mocap_pos[mids[f"bws_strap_{side}"]] = mid
    data.mocap_quat[mids[f"bws_strap_{side}"]] = q


def _add_perturbation_arrow(spec: mujoco.MjSpec, world: mujoco.MjsBody) -> None:
  """Add a bright crimson 3D lateral force vector arrow (mocap, zero physics interference)."""
  del spec
  shaft = world.add_body(name="perturb_arrow_shaft", pos=[0.0, 0.0, -5.0], mocap=True)
  shaft.add_geom(
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      fromto=[0.0, -0.34, 0.0, 0.0, -0.06, 0.0],
      size=[0.024, 0.0, 0.0],
      rgba=[0.96, 0.18, 0.16, 0.96],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )
  head = world.add_body(name="perturb_arrow_head", pos=[0.0, 0.0, -5.0], mocap=True)
  for k, (y0, y1, rad) in enumerate(((-0.14, -0.10, 0.072), (-0.10, -0.06, 0.052), (-0.06, -0.02, 0.032), (-0.02, 0.015, 0.012))):
    head.add_geom(
        name=f"perturb_cone_{k}",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        fromto=[0.0, y0, 0.0, 0.0, y1, 0.0],
        size=[rad, 0.0, 0.0],
        rgba=[0.98, 0.22, 0.18, 0.98],
        contype=0,
        conaffinity=0,
        mass=0.0,
    )
  head.add_geom(
      name="perturb_impact_ring",
      type=mujoco.mjtGeom.mjGEOM_CYLINDER,
      fromto=[0.0, 0.022, 0.0, 0.0, 0.034, 0.0],
      size=[0.074, 0.0, 0.0],
      rgba=[1.0, 0.45, 0.25, 0.72],
      contype=0,
      conaffinity=0,
      mass=0.0,
  )


def update_perturbation_arrow(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    fy_n: float,
    torso_body_id: int,
) -> None:
  """Position the 3D crimson lateral force arrow pushing directly onto human_torso along +sign(fy_n)."""
  sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "perturb_arrow_shaft")
  hid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "perturb_arrow_head")
  if sid < 0 or hid < 0 or torso_body_id < 0:
    return
  sm = int(model.body_mocapid[sid])
  hm = int(model.body_mocapid[hid])
  if sm < 0 or hm < 0:
    return
  if abs(fy_n) < 12.0:
    data.mocap_pos[sm] = [0.0, 0.0, -5.0]
    data.mocap_pos[hm] = [0.0, 0.0, -5.0]
    return
  tp = data.xpos[torso_body_id]
  sgn = 1.0 if fy_n > 0.0 else -1.0
  quat = [1.0, 0.0, 0.0, 0.0] if sgn > 0.0 else [0.0, 0.0, 0.0, 1.0]
  # Keep shaft tucked into the cone base (-0.06..-0.14 overlap) while growing tail length with |Fy|
  tail_ext = min(0.24, max(0.0, (abs(fy_n) - 80.0) / 140.0 * 0.20))
  tip_y = float(tp[1]) - sgn * 0.21
  z_hit = float(tp[2]) + 0.24
  data.mocap_pos[hm] = [float(tp[0]), tip_y, z_hit]
  data.mocap_quat[hm] = quat
  data.mocap_pos[sm] = [float(tp[0]), tip_y - sgn * tail_ext, z_hit]
  data.mocap_quat[sm] = quat


def _add_anatomical_musculoskeletal_and_phri(
    spec: mujoco.MjSpec,
    anthropometry: dict[str, float] | None = None,
) -> None:
  """Add 18 visible Rajagopal (2016) Hill-type muscles, articulated 2-seg MTP toes,
  realistic lumbar stiffness, and 4 Voigt soft-tissue cuff sensor bodies.
  """
  ap = anthropometry or {}
  l_thigh = float(ap.get("l_thigh_m", 0.440))
  l_shank = float(ap.get("l_shank_m", 0.440))
  foot_len = float(ap.get("foot_len_m", 0.265))
  ankle_h = float(ap.get("ankle_h_m", 0.088))
  y_hip = float(ap.get("pelvis_half_w_m", 0.115))

  # Realistic lumbar stiffness (vs rigid 2600/2800 placeholder) while keeping walking stable
  for jn, st, dp in (("human_waist_pitch", 820.0, 95.0), ("human_waist_roll", 920.0, 105.0)):
    j = spec.joint(jn)
    if j is not None:
      j.stiffness = [st, st, st]
      j.damping = [dp, dp, dp]

  # Shorten rearfoot collision slightly & attach articulated 2-segment forefoot MTP toe rocker
  # Real ball-of-foot rocker / AFO hinge sits at ~78% of anterior foot length
  foot_heel = 0.265 * foot_len
  foot_toe = 0.735 * foot_len
  mtp_x = 0.78 * foot_toe
  rf_half_x = 0.5 * (foot_heel + mtp_x)
  rf_cx = 0.5 * (mtp_x - foot_heel)
  toe_len = foot_toe - mtp_x
  fc_cz = -(ankle_h - 0.010)
  fc_sy = 0.056 * (foot_len / 0.290)

  for side, ys in (("left", 1.0), ("right", -1.0)):
    fg = spec.geom(f"{side}_foot_col")
    if fg is not None:
      fg.pos = [rf_cx, 0.0, fc_cz]
      fg.size = [rf_half_x, fc_sy, 0.010]
    fb = spec.body(f"{side}_foot")
    mtp_b = fb.add_body(name=f"{side}_forefoot_mtp", pos=[mtp_x, 0.0, fc_cz])
    mtp_b.add_joint(
        name=f"{side}_mtp_pitch",
        type=mujoco.mjtJoint.mjJNT_HINGE,
        axis=[0.0, -1.0, 0.0],
        range=[-0.26, 0.87],
        stiffness=115.0,
        damping=4.5,
        armature=0.015,
    )
    mtp_b.add_geom(
        name=f"{side}_toe_col",
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=[0.5 * toe_len, 0.0, 0.0],
        size=[0.5 * toe_len, fc_sy * 0.94, 0.009],
        rgba=[0.88, 0.90, 0.94, 1.0],
        contype=1,
        conaffinity=1,
        condim=4,
        friction=[1.2, 0.02, 0.005],
        mass=0.14,
    )

    # Compliant Voigt soft-tissue cuff sensor pad on thigh & shank (real k_n=3500, k_s=1800 N/m)
    th_b = spec.body(f"{side}_thigh")
    c_th = th_b.add_body(name=f"cuff_thigh_{side}", pos=[0.0, ys * 0.068, -0.52 * l_thigh])
    c_th.add_joint(
        name=f"cuff_thigh_{side}_shear",
        type=mujoco.mjtJoint.mjJNT_SLIDE,
        axis=[0.0, 0.0, 1.0],
        range=[-0.025, 0.025],
        stiffness=1800.0,
        damping=85.0,
        armature=0.01,
    )
    c_th.add_joint(
        name=f"cuff_thigh_{side}_norm",
        type=mujoco.mjtJoint.mjJNT_SLIDE,
        axis=[0.0, 1.0, 0.0],
        range=[-0.020, 0.020],
        stiffness=3500.0,
        damping=110.0,
        armature=0.01,
    )
    c_th.add_geom(
        name=f"cuff_thigh_{side}_pad",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=[0.0, -ys * 0.010, 0.0],
        size=[0.062, 0.022, 0.0],
        rgba=[0.08, 0.72, 0.84, 0.45],
        contype=0,
        conaffinity=0,
        mass=0.08,
    )

    sh_b = spec.body(f"{side}_shank")
    c_sh = sh_b.add_body(name=f"cuff_shank_{side}", pos=[0.0, ys * 0.056, -0.46 * l_shank])
    c_sh.add_joint(
        name=f"cuff_shank_{side}_shear",
        type=mujoco.mjtJoint.mjJNT_SLIDE,
        axis=[0.0, 0.0, 1.0],
        range=[-0.025, 0.025],
        stiffness=1800.0,
        damping=85.0,
        armature=0.01,
    )
    c_sh.add_geom(
        name=f"cuff_shank_{side}_pad",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=[0.0, -ys * 0.008, 0.0],
        size=[0.050, 0.020, 0.0],
        rgba=[0.08, 0.72, 0.84, 0.45],
        contype=0,
        conaffinity=0,
        mass=0.06,
    )

  # 18 visible Rajagopal (2016) Hill-type <tendon><spatial> + <muscle> actuators (9 per leg)
  mus_defs = (
      ("iliopsoas", 1250.0, [0.88, 0.24, 0.24, 0.88]),
      ("gluteus_maximus", 1850.0, [0.80, 0.16, 0.20, 0.88]),
      ("gluteus_medius", 2199.0, [0.92, 0.36, 0.20, 0.88]),
      ("rectus_femoris", 1311.0, [0.90, 0.22, 0.28, 0.90]),
      ("vastus_lat", 1850.0, [0.84, 0.28, 0.22, 0.86]),
      ("hamstrings", 1450.0, [0.76, 0.18, 0.26, 0.88]),
      ("gastrocnemius", 1900.0, [0.88, 0.26, 0.24, 0.88]),
      ("soleus", 3549.0, [0.78, 0.20, 0.20, 0.85]),
      ("tibialis_anterior", 1815.0, [0.94, 0.42, 0.22, 0.88]),
  )
  pel = spec.body("pelvis")
  for side, s_tag, ys in (("left", "l", 1.0), ("right", "r", -1.0)):
    yh = ys * y_hip
    th_b = spec.body(f"{side}_thigh")
    sh_b = spec.body(f"{side}_shank")
    ft_b = spec.body(f"{side}_foot")
    pel.add_site(name=f"iliopsoas_{s_tag}_orig", pos=[0.060, yh, 0.060], size=[0.008])
    pel.add_site(name=f"gluteus_maximus_{s_tag}_orig", pos=[-0.075, yh, 0.045], size=[0.008])
    pel.add_site(name=f"gluteus_medius_{s_tag}_orig", pos=[0.0, yh + ys * 0.045, 0.075], size=[0.008])
    pel.add_site(name=f"rectus_femoris_{s_tag}_orig", pos=[0.068, yh, -0.015], size=[0.008])
    pel.add_site(name=f"hamstrings_{s_tag}_orig", pos=[-0.068, yh, -0.045], size=[0.008])

    th_b.add_site(name=f"iliopsoas_{s_tag}_via", pos=[0.055, ys * 0.01, -0.05], size=[0.006])
    th_b.add_site(name=f"iliopsoas_{s_tag}_ins", pos=[0.035, ys * 0.01, -0.10], size=[0.006])
    th_b.add_site(name=f"gluteus_maximus_{s_tag}_via", pos=[-0.068, ys * 0.01, -0.08], size=[0.006])
    th_b.add_site(name=f"gluteus_maximus_{s_tag}_ins", pos=[-0.045, ys * 0.01, -0.15], size=[0.006])
    th_b.add_site(name=f"gluteus_medius_{s_tag}_via", pos=[0.0, ys * 0.068, -0.03], size=[0.006])
    th_b.add_site(name=f"gluteus_medius_{s_tag}_ins", pos=[0.0, ys * 0.058, -0.08], size=[0.006])
    th_b.add_site(name=f"rectus_femoris_{s_tag}_via", pos=[0.072, ys * 0.008, -0.50 * l_thigh], size=[0.006])
    th_b.add_site(name=f"vastus_lat_{s_tag}_orig", pos=[0.055, ys * 0.042, -0.08], size=[0.006])
    th_b.add_site(name=f"vastus_lat_{s_tag}_via", pos=[0.068, ys * 0.035, -0.55 * l_thigh], size=[0.006])
    th_b.add_site(name=f"hamstrings_{s_tag}_via", pos=[-0.070, 0.0, -0.52 * l_thigh], size=[0.006])
    th_b.add_site(name=f"gastrocnemius_{s_tag}_orig", pos=[-0.058, 0.0, -(l_thigh - 0.04)], size=[0.006])

    sh_b.add_site(name=f"rectus_femoris_{s_tag}_ins", pos=[0.052, ys * 0.008, -0.055], size=[0.006])
    sh_b.add_site(name=f"vastus_lat_{s_tag}_ins", pos=[0.050, ys * 0.024, -0.055], size=[0.006])
    sh_b.add_site(name=f"hamstrings_{s_tag}_ins", pos=[-0.052, 0.0, -0.065], size=[0.006])
    sh_b.add_site(name=f"gastrocnemius_{s_tag}_via", pos=[-0.060, 0.0, -0.40 * l_shank], size=[0.006])
    sh_b.add_site(name=f"soleus_{s_tag}_orig", pos=[-0.048, 0.0, -0.10], size=[0.006])
    sh_b.add_site(name=f"soleus_{s_tag}_via", pos=[-0.055, 0.0, -0.58 * l_shank], size=[0.006])
    sh_b.add_site(name=f"tibialis_anterior_{s_tag}_orig", pos=[0.048, 0.0, -0.08], size=[0.006])
    sh_b.add_site(name=f"tibialis_anterior_{s_tag}_via", pos=[0.052, 0.0, -0.66 * l_shank], size=[0.006])

    ft_b.add_site(name=f"gastrocnemius_{s_tag}_ins", pos=[-0.060, 0.0, -0.055], size=[0.006])
    ft_b.add_site(name=f"soleus_{s_tag}_ins", pos=[-0.060, 0.0, -0.055], size=[0.006])
    ft_b.add_site(name=f"tibialis_anterior_{s_tag}_ins", pos=[0.082, 0.0, -0.055], size=[0.006])

    for mname, fmax, rgba in mus_defs:
      tn = f"{mname}_{s_tag}_ten"
      ten = spec.add_tendon(name=tn, width=0.009, rgba=rgba)
      ten.wrap_site(f"{mname}_{s_tag}_orig")
      ten.wrap_site(f"{mname}_{s_tag}_via")
      ten.wrap_site(f"{mname}_{s_tag}_ins")
      act = spec.add_actuator(name=f"m_{mname}_{s_tag}", target=tn, trntype=mujoco.mjtTrn.mjTRN_TENDON)
      act.gaintype = mujoco.mjtGain.mjGAIN_MUSCLE
      act.biastype = mujoco.mjtBias.mjBIAS_MUSCLE
      act.dynprm[0] = 0.01
      act.dynprm[1] = 0.04
      act.dyntype = mujoco.mjtDyn.mjDYN_MUSCLE
      # fpmax=0.02 avoids double-counting passive tendon force on top of Riener & Edrich (1999) moments
      prm = [0.5, 1.5, fmax, 200.0, 0.5, 1.6, 1.5, 0.02, 1.2, 0.0]
      act.gainprm = prm
      act.biasprm = prm
      act.ctrlrange = [0.0, 1.0]
      act.ctrllimited = True


class SimPlugin(plugin.SimPlugin):
  """Drives the wearable 12-DOF exoskeleton through the full clinical session."""

  controller: WearableGaitController | None = None
  pelvis_id: int = -1
  push_until_t: float = -1.0
  push_force_x: float = 0.0
  session_mode: str = "auto_full"
  disorder: str = "complete_sci"
  target_speed: float = 0.48
  stride_scale: float = 1.0
  squat_depth: float = 0.28
  assist_pct: float = 65.0
  show_therapists: bool = True
  initialized_once: bool = False

  def _ensure_controller(self) -> WearableGaitController:
    if self.controller is None:
      self.controller = WearableGaitController()
    self.controller.disorder = self.disorder
    self.controller.target_speed = self.target_speed
    self.controller.stride_scale = self.stride_scale
    self.controller.squat_depth = self.squat_depth
    self.controller.assist_pct = self.assist_pct
    return self.controller

  def build_spec(
      self,
      parallel_rail_y: float = 0.90,
      treadmill_bws: bool = False,
      perturbation_arrow: bool = False,
      full_load_135kg: bool = False,
      exo_mounted: bool = True,
      anthropometry: dict[str, float] | None = None,
      anatomical_human: bool = False,
  ) -> mujoco.MjSpec:
    spec = mujoco.MjSpec.from_file(str(EXO_XML))
    spec.modelname = "wearable_sci_12dof_clinical_rehab"
    spec.option.timestep = 0.002
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST

    # Apply anthropometric dimensions & Winter (2009) segment masses (plus 35.30 kg Rev 6.1 exo if mounted)
    if anthropometry is not None or not exo_mounted or full_load_135kg:
      ap = anthropometry or {}
      l_thigh = float(ap.get("l_thigh_m", 0.440))
      l_shank = float(ap.get("l_shank_m", 0.440))
      foot_len = float(ap.get("foot_len_m", 0.290))
      ankle_h = float(ap.get("ankle_h_m", 0.095))
      y_hip = float(ap.get("pelvis_half_w_m", 0.115))
      if full_load_135kg and anthropometry is None:
        m_pat = 100.0
      else:
        m_pat = float(ap.get("patient_mass_kg", 67.0 if exo_mounted else 75.0))

      # Kinematic link lengths & hip width
      if anthropometry is not None:
        spec.body("left_thigh").pos = [0.0, +y_hip, 0.0]
        spec.body("right_thigh").pos = [0.0, -y_hip, 0.0]
        spec.body("left_shank").pos = [0.0, 0.0, -l_thigh]
        spec.body("right_shank").pos = [0.0, 0.0, -l_thigh]
        spec.body("left_foot").pos = [0.0, 0.0, -l_shank]
        spec.body("right_foot").pos = [0.0, 0.0, -l_shank]
        foot_heel = 0.265 * foot_len
        foot_toe = 0.735 * foot_len
        fc_cx = 0.5 * (foot_toe - foot_heel)
        fc_cz = -(ankle_h - 0.010)
        fc_sy = 0.060 * (foot_len / 0.290)
        for gn in ("left_foot_col", "right_foot_col"):
          fg = spec.geom(gn)
          if fg is not None:
            fg.pos = [fc_cx, 0.0, fc_cz]
            fg.size = [0.5 * foot_len, fc_sy, 0.010]
        # Scale collision capsule lengths proportionally to leg segments
        if abs(l_thigh - 0.440) > 1e-4 or abs(l_shank - 0.440) > 1e-4:
          for s in ("left", "right"):
            for g in spec.body(f"{s}_thigh").geoms:
              if g.type == mujoco.mjtGeom.mjGEOM_CAPSULE and g.contype == 2:
                g.fromto = [0.0, 0.0, -0.04, 0.0, 0.0, -(l_thigh - 0.04)]
            for g in spec.body(f"{s}_shank").geoms:
              if g.type == mujoco.mjtGeom.mjGEOM_CAPSULE and g.contype == 2:
                g.fromto = [0.0, 0.0, -0.03, 0.0, 0.0, -(l_shank - 0.04)]

      # Segment mass distribution: exact Winter (2009) human fractions + Rev 6.1 35.30 kg exo when mounted
      exo_on = 1.0 if exo_mounted else 0.0
      if full_load_135kg and anthropometry is None and exo_mounted:
        body_targets = {
            "human_torso": (44.60, 46.00),
            "pelvis": (28.16, 14.00),
            "left_arm": (5.00, 3.20),
            "right_arm": (5.00, 3.20),
            "left_thigh": (17.07, 10.50),
            "right_thigh": (17.07, 10.50),
            "left_shank": (7.58, 5.20),
            "right_shank": (7.58, 5.20),
            "left_foot": (1.62, 2.20),
            "right_foot": (1.62, 2.20),
        }
      else:
        body_targets = {
            "human_torso": (0.446 * m_pat, 46.00),
            "pelvis": (0.142 * m_pat + 13.96 * exo_on, 14.00),
            "left_arm": (0.050 * m_pat, 3.20),
            "right_arm": (0.050 * m_pat, 3.20),
            "left_thigh": (0.100 * m_pat + 7.07 * exo_on, 10.50),
            "right_thigh": (0.100 * m_pat + 7.07 * exo_on, 10.50),
            "left_shank": (0.0465 * m_pat + 2.93 * exo_on, 5.20),
            "right_shank": (0.0465 * m_pat + 2.93 * exo_on, 5.20),
            "left_foot": (0.0095 * m_pat + 0.67 * exo_on, 2.20),
            "right_foot": (0.0095 * m_pat + 0.67 * exo_on, 2.20),
        }
      for bname, (m_new, m_old) in body_targets.items():
        b = spec.body(bname)
        if b is None:
          raise ValueError(f"Body not found: {bname}")
        scale = m_new / m_old
        b.mass = m_new
        b.inertia = [float(b.inertia[0]) * scale, float(b.inertia[1]) * scale, float(b.inertia[2]) * scale]

      # Hide exoskeleton meshes & add clean bare-human sneakers when exo_mounted=False
      if not exo_mounted:
        for b in spec.bodies:
          to_hide = []
          for g in b.geoms:
            mn = str(g.meshname) if g.meshname else ""
            if mn.startswith("realcad_") or mn in ("pelvis_waist_strap", "torso_harness_strap"):
              to_hide.append(g)
          for g in to_hide:
            g.pos = [0.0, 0.0, -50.0]
            g.rgba = [0.0, 0.0, 0.0, 0.0]
            g.material = ""
        foot_heel = 0.265 * foot_len
        foot_toe = 0.735 * foot_len
        sx = 0.5 * (foot_toe - foot_heel)
        sy_half = 0.056 * (foot_len / 0.290)
        for s in ("left", "right"):
          fb = spec.body(f"{s}_foot")
          fb.add_geom(
              name=f"{s}_bare_shoe_upper",
              type=mujoco.mjtGeom.mjGEOM_BOX,
              pos=[sx, 0.0, -(ankle_h - 0.042)],
              size=[0.48 * foot_len, sy_half, 0.032],
              rgba=[0.24, 0.29, 0.36, 1.0],
              contype=0,
              conaffinity=0,
              mass=0.0,
          )
          fb.add_geom(
              name=f"{s}_bare_shoe_sole",
              type=mujoco.mjtGeom.mjGEOM_BOX,
              pos=[sx, 0.0, -(ankle_h - 0.010)],
              size=[0.49 * foot_len, sy_half * 1.04, 0.010],
              rgba=[0.90, 0.92, 0.95, 1.0],
              contype=0,
              conaffinity=0,
              mass=0.0,
          )
          fb.add_geom(
              name=f"{s}_bare_ankle_sock",
              type=mujoco.mjtGeom.mjGEOM_CYLINDER,
              fromto=[0.0, 0.0, 0.0, 0.0, 0.0, -(ankle_h - 0.048)],
              size=[0.038 * (foot_len / 0.290), 0.0, 0.0],
              rgba=[0.78, 0.80, 0.84, 1.0],
              contype=0,
              conaffinity=0,
              mass=0.0,
          )

    spec.visual.headlight.ambient = [0.38, 0.40, 0.43]
    spec.visual.headlight.diffuse = [0.64, 0.66, 0.70]
    spec.visual.headlight.specular = [0.35, 0.36, 0.38]
    spec.visual.rgba.haze = [0.85, 0.89, 0.93, 1.0]
    spec.visual.map.fogstart = 10.0
    spec.visual.map.fogend = 45.0
    spec.visual.global_.azimuth = 128
    spec.visual.global_.elevation = -14

    spec.add_texture(
        type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
        builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
        rgb1=[0.88, 0.92, 0.96],
        rgb2=[0.70, 0.76, 0.84],
        width=256,
        height=512,
    )
    spec.add_texture(
        name="floor_tex",
        type=mujoco.mjtTexture.mjTEXTURE_2D,
        file="gait_lab_floor.png",
        colorspace=mujoco.mjtColorSpace.mjCOLORSPACE_SRGB,
    )
    floor_mat = spec.add_material(
        name="floor_mat",
        texrepeat=[1.0, 1.0],
        texuniform=True,
        reflectance=0.06,
    )
    floor_mat.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "floor_tex"

    world = spec.worldbody
    world.add_light(
        pos=[6.0, -4.0, 6.0],
        dir=[-0.3, 0.35, -1.0],
        diffuse=[0.85, 0.87, 0.90],
        specular=[0.4, 0.4, 0.4],
        castshadow=True,
    )
    world.add_light(
        pos=[-3.0, 4.0, 4.0],
        dir=[0.45, -0.45, -0.8],
        diffuse=[0.42, 0.46, 0.52],
        specular=[0.18, 0.18, 0.20],
        castshadow=False,
    )
    if treadmill_bws:
      world.add_geom(
          name="ground",
          type=mujoco.mjtGeom.mjGEOM_PLANE,
          size=[60, 60, 0.1],
          rgba=[0.0, 0.0, 0.0, 0.0],
          contype=1,
          conaffinity=1,
          condim=4,
          friction=[1.2, 0.02, 0.005],
      )
      _add_treadmill_and_bws_gantry(spec, world)
    else:
      world.add_geom(
          name="ground",
          type=mujoco.mjtGeom.mjGEOM_PLANE,
          size=[60, 60, 0.1],
          material="floor_mat",
          contype=1,
          conaffinity=1,
          condim=4,
          friction=[1.2, 0.02, 0.005],
      )
      _add_therapy_bench(world)
      _add_parallel_handrails(world, rail_y=parallel_rail_y, rail_z=0.88)
    _add_spotter_therapists(spec, world)
    _add_forearm_crutches(spec, world)
    if perturbation_arrow:
      _add_perturbation_arrow(spec, world)

    if anatomical_human:
      _add_anatomical_musculoskeletal_and_phri(spec, anthropometry)

    if not treadmill_bws:
      for y_edge in (-0.85, 0.85):
        world.add_geom(
            name=f"lane_edge_{y_edge:.2f}",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[12.0, y_edge, 0.001],
            size=[14.0, 0.025, 0.001],
            rgba=[0.08, 0.72, 0.82, 0.90],
            contype=0,
            conaffinity=0,
        )
      for m in range(26):
        world.add_geom(
            name=f"marker_{m}m",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[float(m), 0.0, 0.001],
            size=[0.018, 0.82, 0.001],
            rgba=[0.45, 0.52, 0.60, 0.65] if m % 2 else [0.10, 0.36, 0.60, 0.88],
            contype=0,
            conaffinity=0,
        )

    return spec

  @messages.handler
  def on_load_model(self, event: messages.LoadModelEvent) -> bool:
    if event.path:
      return False
    spec = self.build_spec()
    self.handle.set_model(spec, watch=[str(EXO_XML)])
    return True

  @messages.handler
  def on_post_model(self, event: messages.PostModelEvent) -> None:
    self.pelvis_id = mujoco.mj_name2id(
        event.model, mujoco.mjtObj.mjOBJ_BODY, "pelvis"
    )
    ctrl = self._ensure_controller()
    if not self.initialized_once:
      ctrl.session_mode = self.session_mode
      ctrl.reset()
      ctrl.apply_initial_pose(event.model, event.data, seated=True)
      self.initialized_once = True
    update_spotter_therapists(event.model, event.data, ctrl.phase_label, show=self.show_therapists)
    update_forearm_crutches(event.model, event.data, ctrl, show=True)
    self.push_until_t = -1.0

  @messages.handler
  def on_reset(self, event: messages.ResetEvent) -> None:
    del event
    ctrl = self._ensure_controller()
    ctrl.session_mode = self.session_mode
    ctrl.reset()
    self.push_until_t = -1.0
    if self.handle is not None and self.handle.model is not None and self.handle.data is not None:
      seated = self.session_mode in ("auto_full", "seated", "sit_to_stand")
      ctrl.apply_initial_pose(self.handle.model, self.handle.data, seated=seated)
      update_spotter_therapists(self.handle.model, self.handle.data, ctrl.phase_label, show=self.show_therapists)
      update_forearm_crutches(self.handle.model, self.handle.data, ctrl, show=True)

  @messages.handler
  def on_hot_reload(self, event: messages.HotReloadEvent) -> None:
    if self in event.plugins:
      self.handle.reload()

  @messages.handler
  def on_rehab_config(self, snapshot: user_messages.RehabConfig) -> None:
    self.session_mode = str(snapshot.session_mode)
    self.disorder = str(snapshot.disorder)
    self.target_speed = float(snapshot.target_speed)
    self.stride_scale = float(snapshot.stride_scale)
    self.squat_depth = float(snapshot.squat_depth)
    self.assist_pct = float(snapshot.assist_pct)
    self.show_therapists = bool(snapshot.show_therapists)
    ctrl = self._ensure_controller()
    ctrl.disorder = self.disorder
    ctrl.target_speed = self.target_speed
    ctrl.stride_scale = self.stride_scale
    ctrl.squat_depth = self.squat_depth
    ctrl.assist_pct = self.assist_pct

  @messages.handler
  def on_mode_command(self, event: user_messages.ModeCommand) -> None:
    self.session_mode = str(event.mode)
    self.push_until_t = -1.0
    if self.handle is not None and self.handle.model is not None and self.handle.data is not None:
      ctrl = self._ensure_controller()
      ctrl.request_mode(
          self.session_mode,
          self.handle.model,
          self.handle.data,
          reposition_to_bench=bool(event.reposition_to_bench),
      )

  @messages.handler
  def on_push(self, event: user_messages.PushEvent) -> None:
    if self.handle is None or self.handle.data is None:
      return
    self.push_force_x = float(event.force_x_n)
    self.push_until_t = float(self.handle.data.time) + float(event.duration_s)

  @messages.handler
  def on_pre_step(self, event: messages.PreStepEvent) -> None:
    ctrl = self._ensure_controller()
    ctrl.compute_ctrl(event.model, event.data)
    update_spotter_therapists(event.model, event.data, ctrl.phase_label, show=self.show_therapists)
    update_forearm_crutches(event.model, event.data, ctrl, show=True)
    if self.pelvis_id >= 0:
      if float(event.data.time) < self.push_until_t:
        event.data.xfrc_applied[self.pelvis_id, :] = [
            self.push_force_x,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0,
        ]
      else:
        event.data.xfrc_applied[self.pelvis_id, :] = 0.0

  @messages.handler
  def on_post_step(self, event: messages.PostStepEvent) -> None:
    ctrl = self._ensure_controller()
    data = event.data
    qadr = ctrl._qadr
    roll, pitch, _ = quat_to_rpy(
        float(data.qpos[3]), float(data.qpos[4]), float(data.qpos[5]), float(data.qpos[6])
    )

    def _deg(jname: str) -> float:
      idx = qadr.get(jname)
      return math.degrees(float(data.qpos[idx])) if idx is not None else 0.0

    lf_p = data.xpos[ctrl._lf_body] if ctrl._lf_body >= 0 else (0.12, 0.115, 0.095)
    rf_p = data.xpos[ctrl._rf_body] if ctrl._rf_body >= 0 else (0.12, -0.115, 0.095)
    com_p = data.subtree_com[1] if event.model.nbody > 1 else (float(data.qpos[0]), float(data.qpos[1]), float(data.qpos[2]))

    self.handle.send_to_viewer(
        user_messages.RehabTelemetry(
            sim_time=float(data.time),
            phase_label=str(ctrl.phase_label),
            disorder=str(ctrl.disorder),
            distance_x=float(data.qpos[0]),
            lateral_y=float(data.qpos[1]),
            speed_mps=float(ctrl.vx_filt),
            steps=int(ctrl.step_count),
            squat_reps=int(ctrl.squat_reps),
            squat_subphase=str(ctrl.squat_subphase),
            knee_deg=float(ctrl.knee_deg),
            tilt_deg=float(ctrl.tilt_deg),
            left_grf_n=float(ctrl.left_grf_n),
            right_grf_n=float(ctrl.right_grf_n),
            push_active=bool(float(data.time) < self.push_until_t),
            l_hip_deg=_deg("left_hip_pitch"),
            r_hip_deg=_deg("right_hip_pitch"),
            l_knee_deg=_deg("left_knee_pitch"),
            r_knee_deg=_deg("right_knee_pitch"),
            l_ankle_deg=_deg("left_ankle_pitch"),
            r_ankle_deg=_deg("right_ankle_pitch"),
            pelvis_z=float(data.qpos[2]),
            pitch_deg=math.degrees(pitch),
            roll_deg=math.degrees(roll),
            peak_torque_nm=float(ctrl.peak_assist_nm),
            lf_xyz=(float(lf_p[0]), float(lf_p[1]), float(lf_p[2])),
            rf_xyz=(float(rf_p[0]), float(rf_p[1]), float(rf_p[2])),
            com_xyz=(float(com_p[0]), float(com_p[1]), float(com_p[2])),
        )
    )
