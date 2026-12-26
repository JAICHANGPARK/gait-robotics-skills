#!/usr/bin/env python3
"""Onboard camera & depth sensor mount, FOV, blind-zone, motion-blur, and privacy designer.

Python 3 standard library only. Emits validated JSON specs plus ready-to-embed
URDF (with REP-103 optical frame) and MuJoCo <camera> XML snippets.
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Any, Dict


CAMERA_PRESETS: Dict[str, Dict[str, Any]] = {
    "realsense_d435i": {
        "label": "Intel RealSense D435i (Active IR Stereo + IMU)",
        "technology": "active_ir_stereo",
        "hfov_deg": 87.0,
        "vfov_deg": 58.0,
        "width_px": 640,
        "height_px": 480,
        "fps": 30,
        "min_range_m": 0.30,
        "max_range_m": 4.00,
        "power_w": 2.5,
        "mass_g": 72.0,
        "size_m": (0.025, 0.090, 0.025),
        "outdoor_rating": "fair",
    },
    "oak_d_lite": {
        "label": "Luxonis OAK-D Lite (Passive Stereo + Onboard VPU)",
        "technology": "passive_stereo_vpu",
        "hfov_deg": 73.0,
        "vfov_deg": 58.0,
        "width_px": 640,
        "height_px": 400,
        "fps": 30,
        "min_range_m": 0.20,
        "max_range_m": 4.50,
        "power_w": 2.2,
        "mass_g": 61.0,
        "size_m": (0.018, 0.091, 0.028),
        "outdoor_rating": "good",
    },
    "zed_mini": {
        "label": "Stereolabs ZED Mini (Wide Passive Stereo + IMU)",
        "technology": "passive_stereo",
        "hfov_deg": 90.0,
        "vfov_deg": 60.0,
        "width_px": 672,
        "height_px": 376,
        "fps": 30,
        "min_range_m": 0.15,
        "max_range_m": 6.00,
        "power_w": 1.9,
        "mass_g": 63.0,
        "size_m": (0.027, 0.124, 0.030),
        "outdoor_rating": "excellent",
    },
    "tof_pmd": {
        "label": "PMD Solid-State ToF (Compact Wearable Depth)",
        "technology": "solid_state_tof",
        "hfov_deg": 62.0,
        "vfov_deg": 45.0,
        "width_px": 224,
        "height_px": 171,
        "fps": 30,
        "min_range_m": 0.10,
        "max_range_m": 3.00,
        "power_w": 1.4,
        "mass_g": 42.0,
        "size_m": (0.020, 0.068, 0.018),
        "outdoor_rating": "poor",
    },
}

MOUNT_PRESETS: Dict[str, Dict[str, Any]] = {
    "pelvis_front": {
        "parent_link": "pelvis",
        "height_ratio": 0.535,
        "default_pitch_deg": -35.0,
        "offset_from_pelvis_m": (0.085, 0.0, 0.020),
    },
    "chest_sternum": {
        "parent_link": "pelvis",
        "height_ratio": 0.720,
        "default_pitch_deg": -40.0,
        "offset_from_pelvis_m": (0.095, 0.0, 0.300),
    },
    "shank_anterior": {
        "parent_link": "left_shank",
        "height_ratio": 0.280,
        "default_pitch_deg": -30.0,
        "offset_from_pelvis_m": (0.055, 0.0, -0.200),
    },
}


def design_camera_mount(
    preset: str = "realsense_d435i",
    mount: str = "pelvis_front",
    pitch_deg: float | None = None,
    user_height_m: float = 1.72,
    walk_speed_mps: float = 1.2,
    stride_len_m: float = 0.65,
    emit_xml: bool = False,
) -> Dict[str, Any]:
    if preset not in CAMERA_PRESETS:
        raise ValueError(f"Unknown preset '{preset}'. Choices: {sorted(CAMERA_PRESETS)}")
    if mount not in MOUNT_PRESETS:
        raise ValueError(f"Unknown mount '{mount}'. Choices: {sorted(MOUNT_PRESETS)}")

    cam = CAMERA_PRESETS[preset]
    mnt = MOUNT_PRESETS[mount]
    p_deg = float(mnt["default_pitch_deg"] if pitch_deg is None else pitch_deg)
    if p_deg >= 0.0 or p_deg <= -85.0:
        raise ValueError("pitch_deg must be negative downward tilt in (-85, 0)")

    h_cam = mnt["height_ratio"] * user_height_m
    down_rad = math.radians(-p_deg)
    half_vfov = math.radians(0.5 * cam["vfov_deg"])
    half_hfov = math.radians(0.5 * cam["hfov_deg"])

    # Bottom ray hits ground closest (near blind zone)
    bot_down = down_rad + half_vfov
    if bot_down >= math.pi / 2.0 - 0.02:
        near_ground_m = 0.05
    else:
        near_ground_m = h_cam / math.tan(bot_down)

    # Respect minimum stereo depth range projected on ground
    min_stereo_ground = math.sqrt(max(0.0, cam["min_range_m"] ** 2 - h_cam ** 2)) if cam["min_range_m"] > h_cam else cam["min_range_m"] * math.cos(down_rad)
    near_blind_zone_m = max(near_ground_m, min_stereo_ground)

    # Top ray ground intersection (capped by usable sensor max range)
    top_down = down_rad - half_vfov
    max_ground_from_range = cam["max_range_m"] * math.cos(down_rad)
    if top_down <= 0.02:
        far_ground_m = max_ground_from_range
    else:
        far_ground_m = min(h_cam / math.tan(top_down), max_ground_from_range)

    usable_span_m = max(0.0, far_ground_m - near_blind_zone_m)
    visible_strides = usable_span_m / max(stride_len_m, 0.1)

    # Resolution & motion blur at 1 m ground/target distance
    fx = (0.5 * cam["width_px"]) / math.tan(half_hfov)
    spatial_res_mm_at_1m = (1.0 / fx) * 1000.0
    max_exposure_ms = (spatial_res_mm_at_1m / 1000.0) / max(walk_speed_mps, 0.05) * 1000.0

    # Privacy-by-design check: top ray height at 2.0 m forward distance (< 1.45 m keeps faces out)
    top_ray_z_at_2m = h_cam - 2.0 * math.tan(top_down)
    privacy_ok = top_ray_z_at_2m < 1.45

    ox, oy, oz = mnt["offset_from_pelvis_m"]
    sx, sy, sz = cam["size_m"]
    spec: Dict[str, Any] = {
        "preset": preset,
        "label": cam["label"],
        "technology": cam["technology"],
        "mount": mount,
        "mount_height_m": round(h_cam, 3),
        "pitch_deg": round(p_deg, 1),
        "hfov_deg": cam["hfov_deg"],
        "vfov_deg": cam["vfov_deg"],
        "resolution": f'{cam["width_px"]}x{cam["height_px"]}@{cam["fps"]}Hz',
        "near_blind_zone_m": round(near_blind_zone_m, 3),
        "far_ground_lookahead_m": round(far_ground_m, 3),
        "visible_strides_ahead": round(visible_strides, 2),
        "spatial_res_mm_at_1m": round(spatial_res_mm_at_1m, 2),
        "max_exposure_ms_for_1px_blur": round(max_exposure_ms, 2),
        "top_ray_z_at_2m_m": round(top_ray_z_at_2m, 3),
        "bystander_face_privacy_ok": privacy_ok,
        "power_w": cam["power_w"],
        "mass_g": cam["mass_g"],
        "outdoor_rating": cam["outdoor_rating"],
        "checks": {
            "blind_zone_lt_0_70m": near_blind_zone_m < 0.70,
            "lookahead_ge_2_strides": visible_strides >= 2.0,
            "privacy_ok": privacy_ok,
        },
    }

    if emit_xml:
        s_d = math.sin(down_rad)
        c_d = math.cos(down_rad)
        spec["urdf_snippet"] = (
            f'<joint name="ego_rgbd_cam_joint" type="fixed">\n'
            f'  <parent link="{mnt["parent_link"]}"/><child link="ego_rgbd_cam_link"/>\n'
            f'  <origin xyz="{ox:.4f} {oy:.4f} {oz:.4f}" rpy="0 {down_rad:.4f} 0"/>\n'
            f'</joint>\n'
            f'<link name="ego_rgbd_cam_link">\n'
            f'  <inertial><origin xyz="0 0 0"/><mass value="{cam["mass_g"] / 1000.0:.4f}"/>\n'
            f'    <inertia ixx="1e-5" ixy="0" ixz="0" iyy="1e-5" iyz="0" izz="1e-5"/></inertial>\n'
            f'  <visual><geometry><box size="{sx:.4f} {sy:.4f} {sz:.4f}"/></geometry></visual>\n'
            f'</link>\n'
            f'<joint name="ego_rgbd_cam_optical_joint" type="fixed">\n'
            f'  <parent link="ego_rgbd_cam_link"/><child link="ego_rgbd_cam_optical_frame"/>\n'
            f'  <origin xyz="0 0 0" rpy="-1.5708 0 -1.5708"/>\n'
            f'</joint>\n'
            f'<link name="ego_rgbd_cam_optical_frame"/>'
        )
        spec["mjcf_snippet"] = (
            f'<geom name="ego_rgbd_cam_geom" type="box" pos="{ox:.4f} {oy:.4f} {oz:.4f}" '
            f'size="{0.5 * sx:.4f} {0.5 * sy:.4f} {0.5 * sz:.4f}" rgba="0.12 0.14 0.18 1.0"/>\n'
            f'<camera name="ego_rgbd_cam" pos="{ox + 0.015:.4f} {oy:.4f} {oz:.4f}" '
            f'xyaxes="0 -1 0 {s_d:.4f} 0 {c_d:.4f}" fovy="{cam["vfov_deg"]:.1f}"/>'
        )
    return spec


def main() -> None:
    parser = argparse.ArgumentParser(description="Design onboard camera mount, FOV, and privacy geometry")
    parser.add_argument("--preset", choices=sorted(CAMERA_PRESETS), default="realsense_d435i")
    parser.add_argument("--mount", choices=sorted(MOUNT_PRESETS), default="pelvis_front")
    parser.add_argument("--pitch-deg", type=float, default=None)
    parser.add_argument("--height", type=float, default=1.72)
    parser.add_argument("--emit-xml", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.demo:
        out = {p: design_camera_mount(preset=p, mount=args.mount, user_height_m=args.height) for p in CAMERA_PRESETS}
        print(json.dumps(out, indent=2))
    else:
        print(json.dumps(design_camera_mount(args.preset, args.mount, args.pitch_deg, args.height, emit_xml=args.emit_xml), indent=2))


if __name__ == "__main__":
    main()
