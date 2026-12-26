#!/usr/bin/env python3
"""Depth-to-3D terrain, stair riser/tread, obstacle look-ahead & safety supervisor.

Python 3 standard library only. Works directly on nested Python lists (from
MuJoCo/RealSense/OAK-D metric depth buffers or JSON files) and includes 7
synthetic test scenes plus deterministic Layer 1 safety supervision.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from typing import Any, Dict, List, Sequence, Tuple


def _median(vals: Sequence[float]) -> float:
    return float(statistics.median(vals))


def unproject_depth_to_robot_xz(
    depth_rows: Sequence[Sequence[float]],
    vfov_deg: float = 58.0,
    cam_pos_xyz: Tuple[float, float, float] = (0.10, 0.0, 0.92),
    cam_pitch_deg: float = -35.0,
    pelvis_pitch_deg: float = 0.0,
    center_band_frac: float = 0.30,
    min_range_m: float = 0.25,
    max_range_m: float = 3.50,
) -> Tuple[List[Tuple[float, float]], float]:
    """Unproject optical-axis metric depth rows to robot (X_forward, Z_up) points.

    Uses exact pinhole convention matching MuJoCo <camera> and optical-axis z-depth:
      v = 0 is image top (y_up > 0), v = H-1 is image bottom (y_up < 0).
    Returns (points_xz, valid_pixel_fraction).
    """
    h = len(depth_rows)
    if h == 0:
        return [], 0.0
    w = len(depth_rows[0])
    if w == 0:
        return [], 0.0

    cy = 0.5 * (h - 1)
    fy = (0.5 * h) / math.tan(math.radians(0.5 * vfov_deg))
    down_rad = -math.radians(cam_pitch_deg + pelvis_pitch_deg)
    cos_d = math.cos(down_rad)
    sin_d = math.sin(down_rad)
    cam_x, _, cam_z = cam_pos_xyz

    band_half = max(1, int(0.5 * w * center_band_frac))
    u_mid = w // 2
    u0 = max(0, u_mid - band_half)
    u1 = min(w, u_mid + band_half)

    points: List[Tuple[float, float]] = []
    valid = 0
    total = 0
    for v in range(h):
        y_up = (cy - v) / fy
        row = depth_rows[v]
        for u in range(u0, u1):
            total += 1
            d = float(row[u])
            if not math.isfinite(d) or d < min_range_m or d > max_range_m:
                continue
            valid += 1
            x_r = cam_x + d * cos_d + (d * y_up) * sin_d
            z_r = cam_z - d * sin_d + (d * y_up) * cos_d
            if 0.20 <= x_r <= 3.00 and -0.80 <= z_r <= 1.20:
                points.append((x_r, z_r))

    valid_frac = valid / max(total, 1)
    return points, valid_frac


def _fit_slope_deg(profile: Sequence[Tuple[float, float]]) -> Tuple[float, float, float]:
    """Return (slope_deg, intercept_m, rmse_m) via ordinary least squares."""
    n = len(profile)
    if n < 3:
        return 0.0, 0.0, 0.0
    mx = sum(x for x, _ in profile) / n
    mz = sum(z for _, z in profile) / n
    num = sum((x - mx) * (z - mz) for x, z in profile)
    den = sum((x - mx) ** 2 for x, _ in profile)
    slope = num / den if den > 1e-9 else 0.0
    intercept = mz - slope * mx
    rmse = math.sqrt(sum((z - (slope * x + intercept)) ** 2 for x, z in profile) / n)
    return math.degrees(math.atan(slope)), intercept, rmse


def analyze_depth_map(
    depth_rows: Sequence[Sequence[float]],
    vfov_deg: float = 58.0,
    cam_pos_xyz: Tuple[float, float, float] = (0.10, 0.0, 0.92),
    cam_pitch_deg: float = -35.0,
    pelvis_pitch_deg: float = 0.0,
    x_min_m: float = 0.35,
    x_max_m: float = 2.50,
    bin_width_m: float = 0.04,
) -> Dict[str, Any]:
    """Classify ahead terrain, extract stair riser/tread or obstacle clearance."""
    pts, valid_frac = unproject_depth_to_robot_xz(
        depth_rows, vfov_deg=vfov_deg, cam_pos_xyz=cam_pos_xyz,
        cam_pitch_deg=cam_pitch_deg, pelvis_pitch_deg=pelvis_pitch_deg,
    )
    if valid_frac < 0.25 or len(pts) < 12:
        return {
            "terrain": "unknown",
            "confidence": 0.0,
            "fault": "vision_degraded",
            "valid_pixel_frac": round(valid_frac, 3),
            "slope_deg": 0.0,
            "est_riser_m": None,
            "est_tread_m": None,
            "distance_to_first_step_m": None,
            "step_count": 0,
            "obstacle_detected": False,
            "obstacle_distance_m": None,
            "obstacle_height_m": None,
            "profile_xz": [],
        }

    bins: Dict[int, List[float]] = {}
    for x, z in pts:
        if x_min_m <= x <= x_max_m:
            bi = int((x - x_min_m) / bin_width_m)
            bins.setdefault(bi, []).append(z)

    profile: List[Tuple[float, float]] = [
        (round(x_min_m + (bi + 0.5) * bin_width_m, 3), round(_median(vals), 4))
        for bi, vals in sorted(bins.items())
        if len(vals) >= 2
    ]
    if len(profile) < 5:
        return {
            "terrain": "unknown",
            "confidence": 0.0,
            "fault": "insufficient_ground_bins",
            "valid_pixel_frac": round(valid_frac, 3),
            "slope_deg": 0.0,
            "est_riser_m": None,
            "est_tread_m": None,
            "distance_to_first_step_m": None,
            "step_count": 0,
            "obstacle_detected": False,
            "obstacle_distance_m": None,
            "obstacle_height_m": None,
            "profile_xz": profile,
        }

    # Baseline floor elevation estimated from nearest 3 valid bins
    base_z = _median([z for _, z in profile[:3]])

    # Detect isolated floor obstacle (narrow bump >= 0.05 m that returns back to floor)
    obs_indices = [i for i, (_, z) in enumerate(profile) if z - base_z >= 0.05]
    if obs_indices:
        # Check longest contiguous cluster
        clusters: List[List[int]] = [[obs_indices[0]]]
        for idx in obs_indices[1:]:
            if idx <= clusters[-1][-1] + 1:
                clusters[-1].append(idx)
            else:
                clusters.append([idx])
        first_c = clusters[0]
        width_m = (profile[first_c[-1]][0] - profile[first_c[0]][0]) + bin_width_m
        has_tail_floor = first_c[-1] < len(profile) - 2 and _median([z for _, z in profile[first_c[-1] + 1:first_c[-1] + 4]]) - base_z < 0.04
        if has_tail_floor and width_m < 0.35:
            obs_h = max(profile[i][1] for i in first_c) - base_z
            obs_d = profile[first_c[0]][0]
            return {
                "terrain": "floor_obstacle",
                "confidence": round(min(0.96, 0.72 + 0.28 * valid_frac), 3),
                "fault": None,
                "valid_pixel_frac": round(valid_frac, 3),
                "slope_deg": 0.0,
                "est_riser_m": None,
                "est_tread_m": None,
                "distance_to_first_step_m": None,
                "step_count": 0,
                "obstacle_detected": True,
                "obstacle_distance_m": round(obs_d, 3),
                "obstacle_height_m": round(obs_h, 3),
                "profile_xz": profile,
            }

    # Detect abrupt step transitions and snap each to local peak |dz| straddling the riser face
    pos_steps: List[Tuple[float, float]] = []
    neg_steps: List[Tuple[float, float]] = []
    i = 2
    while i < len(profile) - 2:
        zb0 = _median([z for _, z in profile[max(0, i - 2):i]])
        za0 = _median([z for _, z in profile[i + 1:min(len(profile), i + 3)]])
        if abs(za0 - zb0) >= 0.095:
            # Find bin with steepest jump across [i, i+2]
            best_i = i
            best_dz = za0 - zb0
            for j in range(i + 1, min(len(profile) - 2, i + 3)):
                zb = _median([z for _, z in profile[max(0, j - 2):j]])
                za = _median([z for _, z in profile[j + 1:min(len(profile), j + 3)]])
                if abs(za - zb) > abs(best_dz):
                    best_i = j
                    best_dz = za - zb
            # Measure true flat plateau-to-plateau riser height, skipping the single riser-wall bin
            z_lo = _median([z for _, z in profile[max(0, best_i - 3):best_i]])
            z_hi = _median([z for _, z in profile[best_i + 1:min(len(profile), best_i + 4)]])
            riser = z_hi - z_lo
            if riser > 0:
                pos_steps.append((profile[best_i][0], riser))
            else:
                neg_steps.append((profile[best_i][0], riser))
            i = best_i + 4  # debounce so one riser isn't counted twice
            continue
        i += 1

    slope_deg, _, rmse_m = _fit_slope_deg(profile)

    if pos_steps and len(pos_steps) >= len(neg_steps):
        risers = [r for _, r in pos_steps if 0.09 <= r <= 0.26]
        if risers:
            # Estimate tread spacing if >= 2 risers visible
            tread_est = None
            if len(pos_steps) >= 2:
                gaps = [pos_steps[k + 1][0] - pos_steps[k][0] for k in range(len(pos_steps) - 1)]
                tread_est = round(_median(gaps), 3)
            # Also confirm step geometry isn't just a steep smooth ramp (plateaus have larger residual step jump)
            if rmse_m >= 0.012 or max(risers) >= 0.11:
                return {
                    "terrain": "stair_ascent",
                    "confidence": round(min(0.97, 0.78 + 0.19 * valid_frac), 3),
                    "fault": None,
                    "valid_pixel_frac": round(valid_frac, 3),
                    "slope_deg": round(slope_deg, 2),
                    "est_riser_m": round(_median(risers), 3),
                    "est_tread_m": tread_est,
                    "distance_to_first_step_m": round(pos_steps[0][0], 3),
                    "step_count": len(risers),
                    "obstacle_detected": False,
                    "obstacle_distance_m": None,
                    "obstacle_height_m": None,
                    "profile_xz": profile,
                }

    if neg_steps:
        drops = [abs(r) for _, r in neg_steps if 0.09 <= abs(r) <= 0.30]
        if drops and (rmse_m >= 0.012 or max(drops) >= 0.11):
            tread_est = None
            if len(neg_steps) >= 2:
                gaps = [neg_steps[k + 1][0] - neg_steps[k][0] for k in range(len(neg_steps) - 1)]
                tread_est = round(_median(gaps), 3)
            return {
                "terrain": "stair_descent",
                "confidence": round(min(0.95, 0.76 + 0.19 * valid_frac), 3),
                "fault": None,
                "valid_pixel_frac": round(valid_frac, 3),
                "slope_deg": round(slope_deg, 2),
                "est_riser_m": round(_median(drops), 3),
                "est_tread_m": tread_est,
                "distance_to_first_step_m": round(neg_steps[0][0], 3),
                "step_count": len(drops),
                "obstacle_detected": False,
                "obstacle_distance_m": None,
                "obstacle_height_m": None,
                "profile_xz": profile,
            }

    if slope_deg >= 4.5:
        terrain = "ramp_ascent"
        conf = min(0.95, 0.75 + 0.20 * valid_frac)
    elif slope_deg <= -4.5:
        terrain = "ramp_descent"
        conf = min(0.95, 0.75 + 0.20 * valid_frac)
    else:
        terrain = "level_walk"
        conf = min(0.96, 0.78 + 0.18 * valid_frac)

    return {
        "terrain": terrain,
        "confidence": round(conf, 3),
        "fault": None,
        "valid_pixel_frac": round(valid_frac, 3),
        "slope_deg": round(slope_deg, 2),
        "est_riser_m": None,
        "est_tread_m": None,
        "distance_to_first_step_m": None,
        "step_count": 0,
        "obstacle_detected": False,
        "obstacle_distance_m": None,
        "obstacle_height_m": None,
        "profile_xz": profile,
    }


def _scene_height(scene: str, x: float) -> float:
    if scene == "level_walk":
        return 0.0
    if scene == "ramp_ascent":
        return 0.0 if x < 0.6 else (x - 0.6) * math.tan(math.radians(8.5))
    if scene == "ramp_descent":
        return 0.0 if x < 0.6 else -(x - 0.6) * math.tan(math.radians(8.5))
    if scene == "stair_ascent":
        if x < 0.90:
            return 0.0
        if x < 1.18:
            return 0.17
        if x < 1.46:
            return 0.34
        return 0.51
    if scene == "stair_descent":
        if x < 0.90:
            return 0.0
        if x < 1.18:
            return -0.17
        if x < 1.46:
            return -0.34
        return -0.51
    if scene == "floor_obstacle":
        return 0.11 if 0.85 <= x <= 1.01 else 0.0
    return 0.0


def synthesize_depth_map(
    scene: str,
    width: int = 80,
    height: int = 60,
    vfov_deg: float = 58.0,
    cam_pos_xyz: Tuple[float, float, float] = (0.10, 0.0, 0.92),
    cam_pitch_deg: float = -35.0,
) -> List[List[float]]:
    """Ray-cast a synthetic optical-axis metric depth map for stdlib testing."""
    if scene == "glare_dropout":
        return [[float("nan") for _ in range(width)] for _ in range(height)]

    cy = 0.5 * (height - 1)
    fy = (0.5 * height) / math.tan(math.radians(0.5 * vfov_deg))
    down_rad = -math.radians(cam_pitch_deg)
    cos_d, sin_d = math.cos(down_rad), math.sin(down_rad)
    cam_x, _, cam_z = cam_pos_xyz

    rows: List[List[float]] = []
    for v in range(height):
        y_up = (cy - v) / fy
        dx = cos_d + y_up * sin_d
        dz = -sin_d + y_up * cos_d
        # March along optical depth d from 0.25 to 3.5 m to find first surface intersection
        hit = float("nan")
        d = 0.25
        while d <= 3.50:
            x_w = cam_x + d * dx
            z_w = cam_z + d * dz
            if z_w <= _scene_height(scene, x_w):
                hit = d
                break
            d += 0.015
        rows.append([round(hit, 4) if math.isfinite(hit) else float("nan") for _ in range(width)])
    return rows


class VisionTerrainSupervisor:
    """Layer 1 safety supervisor with hysteresis, stair confirmation & IMU/FSR fallback."""

    def __init__(
        self,
        impairment: str = "complete_sci",
        min_confidence: float = 0.80,
        hysteresis_frames: int = 3,
        watchdog_timeout_ms: float = 200.0,
        obstacle_stop_dist_m: float = 0.70,
    ) -> None:
        self.impairment = impairment
        self.min_confidence = min_confidence
        self.hysteresis_frames = hysteresis_frames
        self.watchdog_timeout_ms = watchdog_timeout_ms
        self.obstacle_stop_dist_m = obstacle_stop_dist_m
        self.current_terrain = "level_walk"
        self._pending_terrain: str | None = None
        self._pending_count = 0

    def update(self, analysis: Dict[str, Any], frame_age_ms: float = 33.0) -> Dict[str, Any]:
        # Hard watchdog fallback on stale frame or degraded vision
        if frame_age_ms > self.watchdog_timeout_ms or analysis.get("fault") is not None:
            self._pending_terrain = None
            self._pending_count = 0
            return {
                "recommended_terrain": self.current_terrain,
                "switched": False,
                "requires_confirm": False,
                "obstacle_alert": False,
                "fallback_active": True,
                "source": "imu_fsr_nominal",
                "reason": "frame_timeout" if frame_age_ms > self.watchdog_timeout_ms else str(analysis.get("fault")),
            }

        # Obstacle safety check
        if analysis.get("obstacle_detected"):
            dist = analysis.get("obstacle_distance_m")
            if dist is not None and dist < self.obstacle_stop_dist_m:
                return {
                    "recommended_terrain": self.current_terrain,
                    "switched": False,
                    "requires_confirm": True,
                    "obstacle_alert": True,
                    "fallback_active": False,
                    "source": "vision_layer1",
                    "reason": "obstacle_within_stop_distance",
                }
            return {
                "recommended_terrain": self.current_terrain,
                "switched": False,
                "requires_confirm": False,
                "obstacle_alert": True,
                "fallback_active": False,
                "source": "vision_layer1",
                "reason": "obstacle_ahead_monitor",
            }

        cand = str(analysis.get("terrain", "unknown"))
        conf = float(analysis.get("confidence", 0.0))
        if cand == "unknown" or conf < self.min_confidence:
            self._pending_terrain = None
            self._pending_count = 0
            return {
                "recommended_terrain": self.current_terrain,
                "switched": False,
                "requires_confirm": False,
                "obstacle_alert": False,
                "fallback_active": True,
                "source": "imu_fsr_nominal",
                "reason": "low_confidence",
            }

        if cand == self.current_terrain:
            self._pending_terrain = None
            self._pending_count = 0
            return {
                "recommended_terrain": self.current_terrain,
                "switched": False,
                "requires_confirm": False,
                "obstacle_alert": False,
                "fallback_active": False,
                "source": "vision_layer1",
                "reason": "terrain_steady",
            }

        if cand == self._pending_terrain:
            self._pending_count += 1
        else:
            self._pending_terrain = cand
            self._pending_count = 1

        if self._pending_count < self.hysteresis_frames:
            return {
                "recommended_terrain": self.current_terrain,
                "switched": False,
                "requires_confirm": False,
                "obstacle_alert": False,
                "fallback_active": False,
                "source": "vision_layer1",
                "reason": f"hysteresis_wait_{self._pending_count}_of_{self.hysteresis_frames}",
            }

        # Complete-SCI requires explicit confirmation before stair transitions
        if self.impairment == "complete_sci" and cand in ("stair_ascent", "stair_descent"):
            return {
                "recommended_terrain": cand,
                "switched": False,
                "requires_confirm": True,
                "obstacle_alert": False,
                "fallback_active": False,
                "source": "vision_layer1",
                "reason": "awaiting_confirm_for_stairs",
            }

        self.current_terrain = cand
        self._pending_terrain = None
        self._pending_count = 0
        return {
            "recommended_terrain": cand,
            "switched": True,
            "requires_confirm": False,
            "obstacle_alert": False,
            "fallback_active": False,
            "source": "vision_layer1",
            "reason": "hysteresis_confirmed_switch",
        }


def main() -> None:
    scenes = ["level_walk", "ramp_ascent", "ramp_descent", "stair_ascent", "stair_descent", "floor_obstacle", "glare_dropout"]
    parser = argparse.ArgumentParser(description="Analyze depth map for gait terrain, stairs, and obstacles")
    parser.add_argument("--scene", choices=scenes, default="stair_ascent")
    parser.add_argument("--depth-json", type=str, default=None, help="JSON file with 2D depth matrix (meters)")
    parser.add_argument("--impairment", choices=["complete_sci", "incomplete_qdd"], default="complete_sci")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.demo:
        results: Dict[str, Any] = {}
        for sc in scenes:
            dmap = synthesize_depth_map(sc)
            res = analyze_depth_map(dmap)
            sup = VisionTerrainSupervisor(impairment=args.impairment)
            decision = None
            for _ in range(3):
                decision = sup.update(res, frame_age_ms=33.0)
            res.pop("profile_xz", None)
            results[sc] = {"analysis": res, "supervisor_after_3_frames": decision}
        print(json.dumps(results, indent=2))
    elif args.depth_json:
        with open(args.depth_json, "r", encoding="utf-8") as fh:
            dmap = json.load(fh)
        res = analyze_depth_map(dmap)
        res.pop("profile_xz", None)
        print(json.dumps(res, indent=2))
    else:
        dmap = synthesize_depth_map(args.scene)
        res = analyze_depth_map(dmap)
        res.pop("profile_xz", None)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
