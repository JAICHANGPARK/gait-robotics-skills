#!/usr/bin/env python3
"""Anthropometric scaling, inertia validation, and URDF / MuJoCo MJCF exporter.

Zero-dependency (Python 3 stdlib only). Supports explicit patient-specific segment
overrides (pelvis width, thigh/shank length, ankle height, foot length/width) and
both `6dof` (sagittal pitch) and `12dof` (full complete-SCI: hip pitch/roll/yaw,
knee pitch, ankle pitch/roll) topologies.

REP-103 right-handed Z-up coordinates (+X forward, +Y left, +Z up):
  - Hip flexion (swings hanging -Z thigh toward +X): axis = (0, -1, 0)
  - Hip roll (abduction/adduction): axis = (1, 0, 0)
  - Hip yaw (internal/external rotation): axis = (0, 0, 1)
  - Knee flexion (swings hanging -Z shank toward -X): axis = (0, 1, 0)
  - Ankle dorsiflexion (lifts +X toes toward +Z): axis = (0, -1, 0)
  - Ankle roll (inversion/eversion): axis = (1, 0, 0)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import xml.etree.ElementTree as ET
from typing import Dict, Tuple


def box_inertia(mass: float, dx: float, dy: float, dz: float) -> Tuple[float, float, float]:
    k = mass / 12.0
    return (k * (dy * dy + dz * dz), k * (dx * dx + dz * dz), k * (dx * dx + dy * dy))


def cylinder_inertia_z(mass: float, radius: float, length: float) -> Tuple[float, float, float]:
    ixy = (mass / 12.0) * (3.0 * radius * radius + length * length)
    izz = 0.5 * mass * radius * radius
    return (ixy, ixy, izz)


def validate_inertia_tensor(ixx: float, iyy: float, izz: float) -> bool:
    if ixx <= 0.0 or iyy <= 0.0 or izz <= 0.0:
        return False
    return (ixx + iyy >= izz) and (iyy + izz >= ixx) and (izz + ixx >= iyy)


def compute_anthropometry(
    height_m: float,
    mass_kg: float,
    mode: str = "incomplete_qdd",
    pelvis_width_m: float | None = None,
    thigh_len_m: float | None = None,
    shank_len_m: float | None = None,
    foot_len_m: float | None = None,
    foot_width_m: float | None = None,
    ankle_height_m: float | None = None,
    dof_mode: str = "6dof",
) -> Dict:
    if height_m <= 0.5 or mass_kg <= 10.0:
        raise ValueError("Invalid anthropometric height_m or mass_kg")
    if mode not in ("incomplete_qdd", "complete_sci"):
        raise ValueError("mode must be 'incomplete_qdd' or 'complete_sci'")
    if dof_mode not in ("6dof", "12dof"):
        raise ValueError("dof_mode must be '6dof' or '12dof'")

    pw = pelvis_width_m if pelvis_width_m is not None else 0.191 * height_m
    lt = thigh_len_m if thigh_len_m is not None else 0.245 * height_m
    ls = shank_len_m if shank_len_m is not None else 0.246 * height_m
    lf = foot_len_m if foot_len_m is not None else 0.152 * height_m
    fw = foot_width_m if foot_width_m is not None else 0.055 * height_m
    ah = ankle_height_m if ankle_height_m is not None else 0.039 * height_m
    hip_height = lt + ls + ah

    if mode == "complete_sci":
        pelvis_mass = 5.5
        thigh_mass = 3.2
        shank_mass = 2.0
        foot_mass = 0.9
        effort = {"hip": 70.0, "hip_roll": 65.0, "hip_yaw": 25.0, "knee": 55.0, "ankle": 60.0, "ankle_roll": 35.0}
        damping = {"hip": 1.2, "knee": 1.0, "ankle": 1.0}
    else:
        pelvis_mass = 2.8
        thigh_mass = 1.6
        shank_mass = 0.9
        foot_mass = 0.45
        effort = {"hip": 35.0, "hip_roll": 30.0, "hip_yaw": 15.0, "knee": 30.0, "ankle": 25.0, "ankle_roll": 18.0}
        damping = {"hip": 0.15, "knee": 0.12, "ankle": 0.10}

    carrier_mass = 0.35 if dof_mode == "12dof" else 0.0
    total_mass = pelvis_mass + 2.0 * (thigh_mass + shank_mass + foot_mass + 3.0 * carrier_mass)

    return {
        "mode": mode,
        "dof_mode": dof_mode,
        "height_m": round(height_m, 4),
        "body_mass_kg": round(mass_kg, 2),
        "pelvis_width_m": round(pw, 4),
        "thigh_len_m": round(lt, 4),
        "shank_len_m": round(ls, 4),
        "foot_len_m": round(lf, 4),
        "foot_width_m": round(fw, 4),
        "ankle_height_m": round(ah, 4),
        "hip_height_m": round(hip_height, 4),
        "com_height_m": round(hip_height + 0.05, 4),
        "link_masses_kg": {
            "pelvis": pelvis_mass,
            "thigh": thigh_mass,
            "shank": shank_mass,
            "foot": foot_mass,
        },
        "total_exo_mass_kg": round(total_mass, 3),
        "joint_effort_nm": effort,
        "joint_damping": damping,
        "joint_armature_kg_m2": 0.035 if mode == "complete_sci" else 0.005,
        "rom_rad": {
            "hip": [-0.45, 1.20],
            "hip_roll": [-0.30, 0.35],
            "hip_yaw": [-0.35, 0.35],
            "knee": [-0.05, 1.65],
            "ankle": [-0.50, 0.40],
            "ankle_roll": [-0.25, 0.25],
        },
    }


def _fmt_inertia(i: Tuple[float, float, float]) -> Tuple[str, str, str]:
    if not validate_inertia_tensor(*i):
        raise ValueError(f"Invalid inertia tensor: {i}")
    return (f"{i[0]:.6f}", f"{i[1]:.6f}", f"{i[2]:.6f}")


def generate_urdf(
    height_m: float = 1.75,
    mass_kg: float = 70.0,
    mode: str = "incomplete_qdd",
    include_ros2_control: bool = False,
    dof_mode: str = "6dof",
    include_camera: bool = False,
    camera_mount: str = "pelvis_front",
    **anthro_overrides: float | None,
) -> str:
    a = compute_anthropometry(height_m, mass_kg, mode, dof_mode=dof_mode, **anthro_overrides)
    pw, lt, ls, lf, fw, ah = (
        a["pelvis_width_m"], a["thigh_len_m"], a["shank_len_m"],
        a["foot_len_m"], a["foot_width_m"], a["ankle_height_m"],
    )
    m, eff, dmp, rom = a["link_masses_kg"], a["joint_effort_nm"], a["joint_damping"], a["rom_rad"]

    p_ixx, p_iyy, p_izz = _fmt_inertia(box_inertia(m["pelvis"], 0.14, pw + 0.08, 0.12))
    t_ixx, t_iyy, t_izz = _fmt_inertia(cylinder_inertia_z(m["thigh"], 0.03, lt))
    s_ixx, s_iyy, s_izz = _fmt_inertia(cylinder_inertia_z(m["shank"], 0.025, ls))
    f_ixx, f_iyy, f_izz = _fmt_inertia(box_inertia(m["foot"], lf, fw, ah * 0.6))
    c_ixx, c_iyy, c_izz = _fmt_inertia(box_inertia(0.35, 0.06, 0.06, 0.06))

    parts = [
        '<?xml version="1.0"?>',
        f'<robot name="gait_exo_{mode}_{dof_mode}">',
        '  <link name="pelvis">',
        '    <inertial><origin xyz="0 0 0" rpy="0 0 0"/>',
        f'      <mass value="{m["pelvis"]:.3f}"/>',
        f'      <inertia ixx="{p_ixx}" ixy="0" ixz="0" iyy="{p_iyy}" iyz="0" izz="{p_izz}"/></inertial>',
        f'    <visual><geometry><box size="0.14 {pw + 0.08:.4f} 0.12"/></geometry></visual>',
        f'    <collision><geometry><box size="0.14 {pw + 0.08:.4f} 0.12"/></geometry></collision>',
        '  </link>',
    ]

    joint_records: list[tuple[str, float]] = []

    for side, sign in (("left", 1.0), ("right", -1.0)):
        hip_y = sign * (pw * 0.5 + 0.04)
        parent_hip = "pelvis"
        hip_origin_y = hip_y

        if dof_mode == "12dof":
            parts.extend([
                f'  <joint name="{side}_hip_roll" type="revolute">',
                f'    <parent link="pelvis"/><child link="{side}_hip_roll_link"/>',
                f'    <origin xyz="0 {hip_y:.4f} 0" rpy="0 0 0"/>',
                '    <axis xyz="1 0 0"/>',
                f'    <limit lower="{rom["hip_roll"][0]}" upper="{rom["hip_roll"][1]}" effort="{eff["hip_roll"]}" velocity="4.0"/>',
                f'    <dynamics damping="{dmp["hip"]}" friction="0.1"/>',
                '  </joint>',
                f'  <link name="{side}_hip_roll_link"><inertial><origin xyz="0 0 0"/><mass value="0.35"/>',
                f'    <inertia ixx="{c_ixx}" ixy="0" ixz="0" iyy="{c_iyy}" iyz="0" izz="{c_izz}"/></inertial></link>',
                f'  <joint name="{side}_hip_yaw" type="revolute">',
                f'    <parent link="{side}_hip_roll_link"/><child link="{side}_hip_yaw_link"/>',
                '    <origin xyz="0 0 0" rpy="0 0 0"/>',
                '    <axis xyz="0 0 1"/>',
                f'    <limit lower="{rom["hip_yaw"][0]}" upper="{rom["hip_yaw"][1]}" effort="{eff["hip_yaw"]}" velocity="4.0"/>',
                f'    <dynamics damping="{dmp["hip"]}" friction="0.08"/>',
                '  </joint>',
                f'  <link name="{side}_hip_yaw_link"><inertial><origin xyz="0 0 0"/><mass value="0.35"/>',
                f'    <inertia ixx="{c_ixx}" ixy="0" ixz="0" iyy="{c_iyy}" iyz="0" izz="{c_izz}"/></inertial></link>',
            ])
            joint_records.append((f"{side}_hip_roll", eff["hip_roll"]))
            joint_records.append((f"{side}_hip_yaw", eff["hip_yaw"]))
            parent_hip = f"{side}_hip_yaw_link"
            hip_origin_y = 0.0

        parts.extend([
            f'  <joint name="{side}_hip_pitch" type="revolute">',
            f'    <parent link="{parent_hip}"/><child link="{side}_thigh"/>',
            f'    <origin xyz="0 {hip_origin_y:.4f} 0" rpy="0 0 0"/>',
            '    <axis xyz="0 -1 0"/>',
            f'    <limit lower="{rom["hip"][0]}" upper="{rom["hip"][1]}" effort="{eff["hip"]}" velocity="6.0"/>',
            f'    <dynamics damping="{dmp["hip"]}" friction="0.1"/>',
            '  </joint>',
            f'  <link name="{side}_thigh">',
            f'    <inertial><origin xyz="0 0 {-0.5 * lt:.4f}" rpy="0 0 0"/><mass value="{m["thigh"]:.3f}"/>',
            f'      <inertia ixx="{t_ixx}" ixy="0" ixz="0" iyy="{t_iyy}" iyz="0" izz="{t_izz}"/></inertial>',
            f'    <visual><origin xyz="0 0 {-0.5 * lt:.4f}"/><geometry><cylinder radius="0.028" length="{lt:.4f}"/></geometry></visual>',
            f'    <collision><origin xyz="0 0 {-0.5 * lt:.4f}"/><geometry><cylinder radius="0.028" length="{lt:.4f}"/></geometry></collision>',
            '  </link>',
            f'  <joint name="{side}_knee_pitch" type="revolute">',
            f'    <parent link="{side}_thigh"/><child link="{side}_shank"/>',
            f'    <origin xyz="0 0 {-lt:.4f}" rpy="0 0 0"/>',
            '    <axis xyz="0 1 0"/>',
            f'    <limit lower="{rom["knee"][0]}" upper="{rom["knee"][1]}" effort="{eff["knee"]}" velocity="6.0"/>',
            f'    <dynamics damping="{dmp["knee"]}" friction="0.1"/>',
            '  </joint>',
            f'  <link name="{side}_shank">',
            f'    <inertial><origin xyz="0 0 {-0.5 * ls:.4f}" rpy="0 0 0"/><mass value="{m["shank"]:.3f}"/>',
            f'      <inertia ixx="{s_ixx}" ixy="0" ixz="0" iyy="{s_iyy}" iyz="0" izz="{s_izz}"/></inertial>',
            f'    <visual><origin xyz="0 0 {-0.5 * ls:.4f}"/><geometry><cylinder radius="0.022" length="{ls:.4f}"/></geometry></visual>',
            f'    <collision><origin xyz="0 0 {-0.5 * ls:.4f}"/><geometry><cylinder radius="0.022" length="{ls:.4f}"/></geometry></collision>',
            '  </link>',
        ])
        joint_records.append((f"{side}_hip_pitch", eff["hip"]))
        joint_records.append((f"{side}_knee_pitch", eff["knee"]))

        ankle_parent = f"{side}_shank"
        ankle_origin_z = -ls
        if dof_mode == "12dof":
            parts.extend([
                f'  <joint name="{side}_ankle_roll" type="revolute">',
                f'    <parent link="{side}_shank"/><child link="{side}_ankle_roll_link"/>',
                f'    <origin xyz="0 0 {-ls:.4f}" rpy="0 0 0"/>',
                '    <axis xyz="1 0 0"/>',
                f'    <limit lower="{rom["ankle_roll"][0]}" upper="{rom["ankle_roll"][1]}" effort="{eff["ankle_roll"]}" velocity="4.0"/>',
                f'    <dynamics damping="{dmp["ankle"]}" friction="0.08"/>',
                '  </joint>',
                f'  <link name="{side}_ankle_roll_link"><inertial><origin xyz="0 0 0"/><mass value="0.35"/>',
                f'    <inertia ixx="{c_ixx}" ixy="0" ixz="0" iyy="{c_iyy}" iyz="0" izz="{c_izz}"/></inertial></link>',
            ])
            joint_records.append((f"{side}_ankle_roll", eff["ankle_roll"]))
            ankle_parent = f"{side}_ankle_roll_link"
            ankle_origin_z = 0.0

        parts.extend([
            f'  <joint name="{side}_ankle_pitch" type="revolute">',
            f'    <parent link="{ankle_parent}"/><child link="{side}_foot"/>',
            f'    <origin xyz="0 0 {ankle_origin_z:.4f}" rpy="0 0 0"/>',
            '    <axis xyz="0 -1 0"/>',
            f'    <limit lower="{rom["ankle"][0]}" upper="{rom["ankle"][1]}" effort="{eff["ankle"]}" velocity="6.0"/>',
            f'    <dynamics damping="{dmp["ankle"]}" friction="0.08"/>',
            '  </joint>',
            f'  <link name="{side}_foot">',
            f'    <inertial><origin xyz="{0.35 * lf:.4f} 0 {-0.5 * ah:.4f}" rpy="0 0 0"/><mass value="{m["foot"]:.3f}"/>',
            f'      <inertia ixx="{f_ixx}" ixy="0" ixz="0" iyy="{f_iyy}" iyz="0" izz="{f_izz}"/></inertial>',
            f'    <visual><origin xyz="{0.35 * lf:.4f} 0 {-0.5 * ah:.4f}"/><geometry><box size="{lf:.4f} {fw:.4f} {ah * 0.6:.4f}"/></geometry></visual>',
            f'    <collision><origin xyz="{0.35 * lf:.4f} 0 {-0.5 * ah:.4f}"/><geometry><box size="{lf:.4f} {fw:.4f} {ah * 0.6:.4f}"/></geometry></collision>',
            '  </link>',
        ])
        joint_records.append((f"{side}_ankle_pitch", eff["ankle"]))

    if include_camera:
        cam_x, cam_z, down_rad = (0.085, 0.020, 0.6109) if camera_mount == "pelvis_front" else (0.095, 0.300, 0.6981)
        parts.extend([
            '  <joint name="ego_rgbd_cam_joint" type="fixed">',
            '    <parent link="pelvis"/><child link="ego_rgbd_cam_link"/>',
            f'    <origin xyz="{cam_x:.4f} 0 {cam_z:.4f}" rpy="0 {down_rad:.4f} 0"/>',
            '  </joint>',
            '  <link name="ego_rgbd_cam_link">',
            '    <inertial><origin xyz="0 0 0"/><mass value="0.072"/>',
            '      <inertia ixx="0.000010" ixy="0" ixz="0" iyy="0.000010" iyz="0" izz="0.000010"/></inertial>',
            '    <visual><geometry><box size="0.025 0.090 0.025"/></geometry></visual>',
            '  </link>',
            '  <joint name="ego_rgbd_cam_optical_joint" type="fixed">',
            '    <parent link="ego_rgbd_cam_link"/><child link="ego_rgbd_cam_optical_frame"/>',
            '    <origin xyz="0 0 0" rpy="-1.5708 0 -1.5708"/>',
            '  </joint>',
            '  <link name="ego_rgbd_cam_optical_frame"/>',
        ])
        if include_ros2_control:
            parts.extend([
                '  <gazebo reference="ego_rgbd_cam_link">',
                '    <sensor name="ego_rgbd_cam" type="rgbd_camera">',
                '      <update_rate>30</update_rate>',
                '      <camera>',
                '        <horizontal_fov>1.5184</horizontal_fov>',
                '        <image><width>640</width><height>480</height><format>R8G8B8</format></image>',
                '        <clip><near>0.25</near><far>4.0</far></clip>',
                '      </camera>',
                '      <topic>/camera</topic>',
                '    </sensor>',
                '  </gazebo>',
            ])

    if include_ros2_control:
        parts.extend([
            '  <ros2_control name="GaitExoSystem" type="system">',
            '    <hardware>',
            '      <plugin>gait_exo_ros2_control/GaitExoHardwareInterface</plugin>',
            f'      <param name="mode">{mode}</param>',
            f'      <param name="dof_mode">{dof_mode}</param>',
            '    </hardware>',
        ])
        for jname, lim in joint_records:
            parts.extend([
                f'    <joint name="{jname}">',
                f'      <command_interface name="effort"><param name="min">{-lim}</param><param name="max">{lim}</param></command_interface>',
                '      <state_interface name="position"/><state_interface name="velocity"/><state_interface name="effort"/>',
                '    </joint>',
            ])
        parts.append('  </ros2_control>')

    parts.append('</robot>')
    return "\n".join(parts) + "\n"


def generate_mjcf(
    height_m: float = 1.75,
    mass_kg: float = 70.0,
    mode: str = "incomplete_qdd",
    dof_mode: str = "6dof",
    terrain: str = "flat",
    include_phri: bool = True,
    include_camera: bool = False,
    camera_mount: str = "pelvis_front",
    **anthro_overrides: float | None,
) -> str:
    if terrain not in ("flat", "slope", "uneven", "stairs"):
        raise ValueError("terrain must be 'flat', 'slope', 'uneven', or 'stairs'")
    a = compute_anthropometry(height_m, mass_kg, mode, dof_mode=dof_mode, **anthro_overrides)
    pw, lt, ls, lf, fw, ah = (
        a["pelvis_width_m"], a["thigh_len_m"], a["shank_len_m"],
        a["foot_len_m"], a["foot_width_m"], a["ankle_height_m"],
    )
    m, eff, dmp, rom = a["link_masses_kg"], a["joint_effort_nm"], a["joint_damping"], a["rom_rad"]

    # Foot box center is at -0.5*ah and half-height is 0.3*ah => bottom at -0.8*ah.
    # Start 2 mm above ground plane z=0 for clean contact settlement with zero initial interpenetration.
    pelvis_z0 = lt + ls + 0.8 * ah + 0.002

    p_ixx, p_iyy, p_izz = _fmt_inertia(box_inertia(m["pelvis"], 0.14, pw + 0.08, 0.12))
    t_ixx, t_iyy, t_izz = _fmt_inertia(cylinder_inertia_z(m["thigh"], 0.03, lt))
    s_ixx, s_iyy, s_izz = _fmt_inertia(cylinder_inertia_z(m["shank"], 0.025, ls))
    f_ixx, f_iyy, f_izz = _fmt_inertia(box_inertia(m["foot"], lf, fw, ah * 0.6))

    lines = [
        f'<mujoco model="gait_exo_{mode}_{dof_mode}">',
        '  <compiler angle="radian" coordinate="local" autolimits="true"/>',
        '  <option integrator="implicitfast" timestep="0.001" gravity="0 0 -9.81" cone="elliptic"/>',
        '  <default>',
        '    <geom condim="3" friction="1.0 0.01 0.0001" solref="0.015 1" solimp="0.9 0.95 0.001"/>',
        f'    <joint armature="{a["joint_armature_kg_m2"]:.4f}"/>',
        '  </default>',
        '  <worldbody>',
        '    <geom name="ground" type="plane" size="8 8 0.1" condim="3" friction="1.0 0.01 0.0001"/>',
    ]

    if terrain == "slope":
        lines.append('    <geom name="rehab_ramp_5deg" type="box" pos="1.6 0 0.07" size="0.8 0.8 0.02" euler="0 -0.087266 0" friction="1.0 0.01 0.0001"/>')
    elif terrain == "uneven":
        lines.append('    <geom name="bump_1" type="box" pos="0.65 0 0.009" size="0.12 0.6 0.009" friction="1.0 0.01 0.0001"/>')
        lines.append('    <geom name="bump_2" type="box" pos="1.15 0 0.009" size="0.14 0.6 0.009" friction="1.0 0.01 0.0001"/>')
        lines.append('    <geom name="bump_3" type="box" pos="1.65 0 0.009" size="0.12 0.6 0.009" friction="1.0 0.01 0.0001"/>')
    elif terrain == "stairs":
        lines.append('    <geom name="stair_step_1" type="box" pos="1.04 0 0.085" size="0.14 0.60 0.085" friction="1.0 0.01 0.0001" rgba="0.72 0.76 0.82 1.0"/>')
        lines.append('    <geom name="stair_step_2" type="box" pos="1.32 0 0.170" size="0.14 0.60 0.170" friction="1.0 0.01 0.0001" rgba="0.58 0.66 0.78 1.0"/>')
        lines.append('    <geom name="stair_step_3" type="box" pos="1.75 0 0.255" size="0.29 0.60 0.255" friction="1.0 0.01 0.0001" rgba="0.45 0.56 0.72 1.0"/>')

    lines.extend([
        f'    <body name="pelvis" pos="0 0 {pelvis_z0:.4f}">',
        '      <freejoint name="root"/>',
        '      <site name="pelvis_imu" pos="0 0 0" size="0.015"/>',
        f'      <inertial pos="0 0 0" mass="{m["pelvis"]:.3f}" diaginertia="{p_ixx} {p_iyy} {p_izz}"/>',
        f'      <geom name="pelvis_geom" type="box" size="0.07 {(pw + 0.08) * 0.5:.4f} 0.06"/>',
    ])
    if include_camera:
        cam_x, cam_z, s_d, c_d = (0.085, 0.020, 0.5736, 0.8192) if camera_mount == "pelvis_front" else (0.095, 0.300, 0.6428, 0.7660)
        lines.extend([
            f'      <geom name="ego_rgbd_cam_geom" type="box" pos="{cam_x:.4f} 0 {cam_z:.4f}" size="0.013 0.045 0.013" rgba="0.12 0.14 0.18 1.0"/>',
            f'      <camera name="ego_rgbd_cam" pos="{cam_x + 0.015:.4f} 0 {cam_z:.4f}" xyaxes="0 -1 0 {s_d:.4f} 0 {c_d:.4f}" fovy="58"/>',
        ])

    if include_phri:
        torso_h = 0.288 * height_m
        torso_mass = round(0.52 * mass_kg, 3)
        ht_ixx, ht_iyy, ht_izz = _fmt_inertia(box_inertia(torso_mass, 0.20, pw, torso_h))
        lines.extend([
            f'      <body name="human_torso" pos="0 0 {0.06 + 0.5 * torso_h:.4f}">',
            '        <joint name="human_waist_pitch" type="hinge" axis="0 -1 0" range="-0.25 0.25" stiffness="900" damping="60"/>',
            '        <joint name="human_waist_roll" type="hinge" axis="1 0 0" range="-0.20 0.20" stiffness="900" damping="60"/>',
            f'        <inertial pos="0 0 0" mass="{torso_mass:.3f}" diaginertia="{ht_ixx} {ht_iyy} {ht_izz}"/>',
            f'        <geom name="human_torso_geom" type="box" size="0.09 {0.46 * pw:.4f} {0.48 * torso_h:.4f}" rgba="0.3 0.65 0.85 0.35"/>',
            '      </body>',
        ])

    act_lines = ['  <actuator>']
    sensor_lines = [
        '  <sensor>',
        '    <accelerometer name="pelvis_accel" site="pelvis_imu"/>',
        '    <gyro name="pelvis_gyro" site="pelvis_imu"/>',
        '    <framequat name="pelvis_quat" objtype="site" objname="pelvis_imu"/>',
    ]

    for side, sign in (("left", 1.0), ("right", -1.0)):
        hip_y = sign * (pw * 0.5 + 0.04)
        lines.append(f'      <body name="{side}_thigh" pos="0 {hip_y:.4f} 0">')
        if dof_mode == "12dof":
            lines.append(f'        <joint name="{side}_hip_roll" type="hinge" axis="1 0 0" range="{rom["hip_roll"][0]} {rom["hip_roll"][1]}" damping="{dmp["hip"]}"/>')
            lines.append(f'        <joint name="{side}_hip_yaw" type="hinge" axis="0 0 1" range="{rom["hip_yaw"][0]} {rom["hip_yaw"][1]}" damping="{dmp["hip"]}"/>')
            act_lines.append(f'    <motor name="{side}_hip_roll_motor" joint="{side}_hip_roll" gear="1" ctrlrange="{-eff["hip_roll"]} {eff["hip_roll"]}"/>')
            act_lines.append(f'    <motor name="{side}_hip_yaw_motor" joint="{side}_hip_yaw" gear="1" ctrlrange="{-eff["hip_yaw"]} {eff["hip_yaw"]}"/>')
            sensor_lines.append(f'    <jointpos name="{side}_hip_roll_pos" joint="{side}_hip_roll"/>')
            sensor_lines.append(f'    <jointvel name="{side}_hip_roll_vel" joint="{side}_hip_roll"/>')
            sensor_lines.append(f'    <jointpos name="{side}_hip_yaw_pos" joint="{side}_hip_yaw"/>')
            sensor_lines.append(f'    <jointvel name="{side}_hip_yaw_vel" joint="{side}_hip_yaw"/>')

        lines.extend([
            f'        <joint name="{side}_hip_pitch" type="hinge" axis="0 -1 0" range="{rom["hip"][0]} {rom["hip"][1]}" damping="{dmp["hip"]}"/>',
            f'        <inertial pos="0 0 {-0.5 * lt:.4f}" mass="{m["thigh"]:.3f}" diaginertia="{t_ixx} {t_iyy} {t_izz}"/>',
            f'        <geom name="{side}_thigh_geom" type="capsule" fromto="0 0 0 0 0 {-lt:.4f}" size="0.028"/>',
        ])
        if include_phri:
            c_ixx, c_iyy, c_izz = _fmt_inertia(box_inertia(0.35, 0.08, 0.09, 0.06))
            lines.extend([
                f'        <body name="{side}_thigh_cuff" pos="0 0 {-0.55 * lt:.4f}">',
                f'          <joint name="{side}_thigh_cuff_phri" type="slide" axis="1 0 0" range="-0.018 0.018" stiffness="3000" damping="45" limited="true"/>',
                f'          <inertial pos="0 0 0" mass="0.350" diaginertia="{c_ixx} {c_iyy} {c_izz}"/>',
                f'          <geom name="{side}_thigh_cuff_geom" type="box" size="0.04 0.045 0.03" rgba="0.1 0.8 0.6 0.45"/>',
                '        </body>',
            ])
        lines.extend([
            f'        <body name="{side}_shank" pos="0 0 {-lt:.4f}">',
            f'          <joint name="{side}_knee_pitch" type="hinge" axis="0 1 0" range="{rom["knee"][0]} {rom["knee"][1]}" damping="{dmp["knee"]}"/>',
            f'          <inertial pos="0 0 {-0.5 * ls:.4f}" mass="{m["shank"]:.3f}" diaginertia="{s_ixx} {s_iyy} {s_izz}"/>',
            f'          <geom name="{side}_shank_geom" type="capsule" fromto="0 0 0 0 0 {-ls:.4f}" size="0.022"/>',
        ])
        if include_phri:
            c_ixx, c_iyy, c_izz = _fmt_inertia(box_inertia(0.35, 0.07, 0.08, 0.05))
            lines.extend([
                f'          <body name="{side}_shank_cuff" pos="0 0 {-0.5 * ls:.4f}">',
                f'            <joint name="{side}_shank_cuff_phri" type="slide" axis="1 0 0" range="-0.018 0.018" stiffness="3000" damping="45" limited="true"/>',
                f'            <inertial pos="0 0 0" mass="0.350" diaginertia="{c_ixx} {c_iyy} {c_izz}"/>',
                f'            <geom name="{side}_shank_cuff_geom" type="box" size="0.035 0.04 0.025" rgba="0.1 0.8 0.6 0.45"/>',
                '          </body>',
            ])
        lines.append(f'          <body name="{side}_foot" pos="0 0 {-ls:.4f}">')
        if dof_mode == "12dof":
            lines.append(f'            <joint name="{side}_ankle_roll" type="hinge" axis="1 0 0" range="{rom["ankle_roll"][0]} {rom["ankle_roll"][1]}" damping="{dmp["ankle"]}"/>')
            act_lines.append(f'    <motor name="{side}_ankle_roll_motor" joint="{side}_ankle_roll" gear="1" ctrlrange="{-eff["ankle_roll"]} {eff["ankle_roll"]}"/>')
            sensor_lines.append(f'    <jointpos name="{side}_ankle_roll_pos" joint="{side}_ankle_roll"/>')
            sensor_lines.append(f'    <jointvel name="{side}_ankle_roll_vel" joint="{side}_ankle_roll"/>')

        fx_c = 0.25 * lf
        hx_r = -0.25 * lf
        tx_f = 0.75 * lf
        fy_h = 0.45 * fw
        fz_s = -0.78 * ah
        lines.extend([
            f'            <joint name="{side}_ankle_pitch" type="hinge" axis="0 -1 0" range="{rom["ankle"][0]} {rom["ankle"][1]}" damping="{dmp["ankle"]}"/>',
            f'            <inertial pos="{fx_c:.4f} 0 {-0.5 * ah:.4f}" mass="{m["foot"]:.3f}" diaginertia="{f_ixx} {f_iyy} {f_izz}"/>',
            f'            <geom name="{side}_foot_geom" type="box" pos="{fx_c:.4f} 0 {-0.5 * ah:.4f}" size="{0.5 * lf:.4f} {0.5 * fw:.4f} {0.3 * ah:.4f}" condim="3" friction="1.0 0.01 0.0001"/>',
            f'            <site name="{side}_heel_med" pos="{hx_r:.4f} {-sign * fy_h:.4f} {fz_s:.4f}" size="0.012"/>',
            f'            <site name="{side}_heel_lat" pos="{hx_r:.4f} {sign * fy_h:.4f} {fz_s:.4f}" size="0.012"/>',
            f'            <site name="{side}_toe_med" pos="{tx_f:.4f} {-sign * fy_h:.4f} {fz_s:.4f}" size="0.012"/>',
            f'            <site name="{side}_toe_lat" pos="{tx_f:.4f} {sign * fy_h:.4f} {fz_s:.4f}" size="0.012"/>',
            '          </body>',
            '        </body>',
            '      </body>',
        ])
        for corner in ("heel_med", "heel_lat", "toe_med", "toe_lat"):
            sensor_lines.append(f'    <touch name="{side}_{corner}_touch" site="{side}_{corner}"/>')
        for jname, eff_key in (("hip_pitch", "hip"), ("knee_pitch", "knee"), ("ankle_pitch", "ankle")):
            e = eff[eff_key]
            act_lines.append(f'    <motor name="{side}_{jname}_motor" joint="{side}_{jname}" gear="1" ctrlrange="{-e} {e}"/>')
            sensor_lines.append(f'    <jointpos name="{side}_{jname}_pos" joint="{side}_{jname}"/>')
            sensor_lines.append(f'    <jointvel name="{side}_{jname}_vel" joint="{side}_{jname}"/>')

    act_lines.append('  </actuator>')
    sensor_lines.append('  </sensor>')
    lines.extend(['    </body>', '  </worldbody>', *act_lines, *sensor_lines, '</mujoco>'])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export anthropometric URDF and MuJoCo MJCF")
    parser.add_argument("--height", type=float, default=1.75)
    parser.add_argument("--mass", type=float, default=70.0)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--thigh-len", type=float, default=None)
    parser.add_argument("--shank-len", type=float, default=None)
    parser.add_argument("--foot-len", type=float, default=None)
    parser.add_argument("--foot-width", type=float, default=None)
    parser.add_argument("--ankle-height", type=float, default=None)
    parser.add_argument("--mode", choices=["incomplete_qdd", "complete_sci"], default="incomplete_qdd")
    parser.add_argument("--dof-mode", choices=["6dof", "12dof"], default="6dof")
    parser.add_argument("--terrain", choices=["flat", "slope", "uneven", "stairs"], default="flat")
    parser.add_argument("--no-phri", action="store_true", help="Disable human torso & soft-tissue pHRI cuff compliance in MJCF")
    parser.add_argument("--include-camera", action="store_true", help="Attach onboard RGB-D camera to URDF/Gazebo/MJCF")
    parser.add_argument("--camera-mount", choices=["pelvis_front", "chest_sternum"], default="pelvis_front")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--ros2-control", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    overrides = {
        "pelvis_width_m": args.pelvis_width,
        "thigh_len_m": args.thigh_len,
        "shank_len_m": args.shank_len,
        "foot_len_m": args.foot_len,
        "foot_width_m": args.foot_width,
        "ankle_height_m": args.ankle_height,
    }
    anthro = compute_anthropometry(args.height, args.mass, args.mode, dof_mode=args.dof_mode, **overrides)
    urdf_xml = generate_urdf(
        args.height, args.mass, args.mode, include_ros2_control=args.ros2_control,
        dof_mode=args.dof_mode, include_camera=args.include_camera, camera_mount=args.camera_mount, **overrides,
    )
    mjcf_xml = generate_mjcf(
        args.height, args.mass, args.mode, dof_mode=args.dof_mode, terrain=args.terrain,
        include_phri=not args.no_phri, include_camera=args.include_camera, camera_mount=args.camera_mount, **overrides,
    )

    urdf_root = ET.fromstring(urdf_xml)
    mjcf_root = ET.fromstring(mjcf_xml)

    if args.out_dir:
        out_path = pathlib.Path(args.out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / f"gait_exo_{args.mode}_{args.dof_mode}.urdf").write_text(urdf_xml, encoding="utf-8")
        (out_path / f"gait_exo_{args.mode}_{args.dof_mode}.xml").write_text(mjcf_xml, encoding="utf-8")

    summary = {
        "anthropometry": anthro,
        "urdf_valid": urdf_root.tag == "robot",
        "urdf_links": len(urdf_root.findall("link")),
        "urdf_joints": len(urdf_root.findall("joint")),
        "mjcf_valid": mjcf_root.tag == "mujoco",
        "mjcf_actuators": len(mjcf_root.findall("./actuator/motor")),
        "wrote_files": bool(args.out_dir),
    }
    if args.demo or args.out_dir:
        print(json.dumps(summary, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
