#!/usr/bin/env python3
"""
True mechanical engineering detail primitives for ISO 128 / DIN 3960 / ISO 6410 drawings.

Pure Python 3 standard library ONLY (math, dataclasses, typing).
Provides exact 2D geometric profiles for:
  - Involute spur & internal ring gears (DIN 3960 / ISO 1328) + 5:1 tooth detail views
  - Deep-groove ball bearing cross-sections (6802ZZ, 6806-2RS)
  - Crossed-roller bearing V-groove sections & front cutaways (RU42, RB9016)
  - ISO 4762 / DIN 912 SHCS fasteners (M2.5, M3, M4, M5) with ISO 6410 thread conventions
  - Nord-Lock wedge-lock washers & ISO 2338 hardened shear dowel pins
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

Point2D = Tuple[float, float]
Polyline = List[Point2D]

ISO4762_SPECS: Dict[str, Dict[str, float]] = {
    "M2.5": {"d": 2.5, "P": 0.45, "d3": 1.95, "dk": 4.5, "k": 2.5, "s": 2.0, "t": 1.1},
    "M3":   {"d": 3.0, "P": 0.50, "d3": 2.39, "dk": 5.5, "k": 3.0, "s": 2.5, "t": 1.3},
    "M4":   {"d": 4.0, "P": 0.70, "d3": 3.14, "dk": 7.0, "k": 4.0, "s": 3.0, "t": 2.0},
    "M5":   {"d": 5.0, "P": 0.80, "d3": 4.02, "dk": 8.5, "k": 5.0, "s": 4.0, "t": 2.5},
    "M6":   {"d": 6.0, "P": 1.00, "d3": 4.77, "dk": 10.0, "k": 6.0, "s": 5.0, "t": 3.0},
}


# ---------------------------------------------------------------------------
# 1. Involute Gears (DIN 3960 / ISO 1328)
# ---------------------------------------------------------------------------

def _inv(alpha_rad: float) -> float:
    return math.tan(alpha_rad) - alpha_rad


def gear_geometry_spec(
    z: int,
    m: float,
    alpha_deg: float = 20.0,
    internal: bool = False,
    profile_shift: float = 0.0,
) -> Dict[str, float]:
    """Return exact DIN 3960 gear geometry parameters in mm."""
    alpha = math.radians(alpha_deg)
    d_pitch = m * z
    d_base = d_pitch * math.cos(alpha)
    if internal:
        # Internal gear: teeth project inward -> tip diameter < pitch < root diameter
        addendum = 0.80 * m * (1.0 - profile_shift)
        dedendum = 1.10 * m * (1.0 + profile_shift)
        d_tip = d_pitch - 2.0 * addendum
        d_root = d_pitch + 2.0 * dedendum
    else:
        addendum = 0.90 * m * (1.0 + profile_shift) if z <= 14 else 1.00 * m * (1.0 + profile_shift)
        dedendum = 1.20 * m * (1.0 - profile_shift) if z <= 14 else 1.25 * m * (1.0 - profile_shift)
        d_tip = d_pitch + 2.0 * addendum
        d_root = d_pitch - 2.0 * dedendum
    tooth_thickness = 0.5 * math.pi * m
    return {
        "z": float(z),
        "m": float(m),
        "alpha_deg": float(alpha_deg),
        "internal": 1.0 if internal else 0.0,
        "d_pitch": d_pitch,
        "d_base": d_base,
        "d_tip": d_tip,
        "d_root": d_root,
        "addendum": addendum,
        "dedendum": dedendum,
        "tooth_thickness": tooth_thickness,
    }


def _involute_radius_angle(
    r: float,
    r_base: float,
    r_pitch: float,
    alpha_rad: float,
    half_angle_pitch: float,
) -> float:
    """Compute polar offset angle (relative to tooth centerline) of an involute flank at radius r."""
    if r <= r_base:
        # Below base circle: radial flank angle equals involute angle at base
        return half_angle_pitch + _inv(alpha_rad)
    phi = math.acos(max(-1.0, min(1.0, r_base / r)))
    return half_angle_pitch + _inv(alpha_rad) - _inv(phi)


def _single_tooth_points(
    z: int,
    m: float,
    alpha_deg: float = 20.0,
    internal: bool = False,
    samples_per_flank: int = 7,
    backlash_rad: float = 0.015,
    center_angle: float = 0.0,
) -> Polyline:
    """Return ordered CCW points of one complete tooth (root-left -> tip -> root-right)."""
    spec = gear_geometry_spec(z, m, alpha_deg=alpha_deg, internal=internal)
    alpha = math.radians(alpha_deg)
    r_p = 0.5 * spec["d_pitch"]
    r_b = 0.5 * spec["d_base"]
    r_a = 0.5 * spec["d_tip"]
    r_f = 0.5 * spec["d_root"]

    # Half angular tooth thickness at pitch circle (positive value)
    pitch_ang = 2.0 * math.pi / z
    if not internal:
        # External tooth occupies ~0.5 * pitch_ang minus backlash
        half_th = 0.25 * pitch_ang - 0.5 * backlash_rad
        r_start = max(r_f, r_b)
        rs = [r_start + (r_a - r_start) * i / max(1, samples_per_flank - 1) for i in range(samples_per_flank)]
        # Right flank goes root -> tip, angle shrinks slightly as r increases
        pts: Polyline = []
        # Root fillet point on -side
        ang_root_neg = -_involute_radius_angle(r_f, r_b, r_p, alpha, half_th)
        pts.append((r_f * math.cos(center_angle + ang_root_neg), r_f * math.sin(center_angle + ang_root_neg)))
        for r in rs:
            ang = -_involute_radius_angle(r, r_b, r_p, alpha, half_th)
            pts.append((r * math.cos(center_angle + ang), r * math.sin(center_angle + ang)))
        # Tip arc midpoint (prevents flat chord on small z)
        tip_ang_max = _involute_radius_angle(r_a, r_b, r_p, alpha, half_th)
        if tip_ang_max > 0.002:
            pts.append((r_a * math.cos(center_angle), r_a * math.sin(center_angle)))
        # Left flank goes tip -> root
        for r in reversed(rs):
            ang = _involute_radius_angle(r, r_b, r_p, alpha, half_th)
            pts.append((r * math.cos(center_angle + ang), r * math.sin(center_angle + ang)))
        ang_root_pos = _involute_radius_angle(r_f, r_b, r_p, alpha, half_th)
        pts.append((r_f * math.cos(center_angle + ang_root_pos), r_f * math.sin(center_angle + ang_root_pos)))
        return pts
    else:
        # Internal ring gear: tooth projects INWARD from r_f (larger) to r_a (smaller).
        # At pitch circle, tooth space is slightly wider than tooth thickness (+backlash).
        half_th = 0.25 * pitch_ang - 0.5 * backlash_rad
        r_inner_inv = max(r_a, r_b * 0.999) if r_a >= r_b else r_a
        r_start = max(r_inner_inv, r_b)
        rs_in_to_out = [
            r_start + (r_f - r_start) * i / max(1, samples_per_flank - 1)
            for i in range(samples_per_flank)
        ]
        # Internal involute: tooth gets THINNER toward the tip (smaller r)
        # Use flipped involute relative to r_p so tip narrows inward properly.
        def ang_internal(r: float) -> float:
            if r <= r_b:
                # Below base circle clamp smoothly
                return max(0.006, half_th - (_inv(alpha)))
            phi = math.acos(max(-1.0, min(1.0, r_b / r)))
            # As r increases above r_p, phi > alpha -> tooth widens into root
            val = half_th + (_inv(phi) - _inv(alpha))
            return max(0.004, min(0.46 * pitch_ang, val))

        pts = []
        # Go from root(-angle) -> tip(-angle) -> tip(0) -> tip(+angle) -> root(+angle)
        for r in reversed(rs_in_to_out):
            ang = -ang_internal(r)
            pts.append((r * math.cos(center_angle + ang), r * math.sin(center_angle + ang)))
        if r_a < r_b:
            ang_t = -ang_internal(r_a)
            pts.append((r_a * math.cos(center_angle + ang_t), r_a * math.sin(center_angle + ang_t)))
        pts.append((r_a * math.cos(center_angle), r_a * math.sin(center_angle)))
        if r_a < r_b:
            ang_t = ang_internal(r_a)
            pts.append((r_a * math.cos(center_angle + ang_t), r_a * math.sin(center_angle + ang_t)))
        for r in rs_in_to_out:
            ang = ang_internal(r)
            pts.append((r * math.cos(center_angle + ang), r * math.sin(center_angle + ang)))
        return pts


def involute_gear_profile(
    z: int,
    m: float,
    alpha_deg: float = 20.0,
    internal: bool = False,
    samples_per_flank: int = 7,
    backlash_rad: float = 0.015,
    rot_deg: float = 0.0,
) -> Polyline:
    """Return closed 2D polyline of a full involute gear profile in mm."""
    rot_rad = math.radians(rot_deg)
    pitch_ang = 2.0 * math.pi / z
    all_pts: Polyline = []
    for k in range(z):
        c_ang = rot_rad + k * pitch_ang
        tpts = _single_tooth_points(
            z,
            m,
            alpha_deg=alpha_deg,
            internal=internal,
            samples_per_flank=samples_per_flank,
            backlash_rad=backlash_rad,
            center_angle=c_ang,
        )
        all_pts.extend(tpts)
    if all_pts:
        all_pts.append(all_pts[0])
    return all_pts


def enlarged_tooth_profile(
    z: int,
    m: float,
    alpha_deg: float = 20.0,
    n_teeth: int = 3,
    internal: bool = False,
    samples_per_flank: int = 12,
) -> Dict[str, Any]:
    """Return n adjacent involute teeth centered around +Y (90°) plus reference arcs."""
    spec = gear_geometry_spec(z, m, alpha_deg=alpha_deg, internal=internal)
    pitch_ang = 2.0 * math.pi / z
    half_span = 0.5 * n_teeth * pitch_ang
    center_base = math.pi * 0.5
    poly: Polyline = []
    start_k = -(n_teeth // 2)
    for idx in range(n_teeth):
        k = start_k + idx
        c_ang = center_base + k * pitch_ang
        poly.extend(
            _single_tooth_points(
                z,
                m,
                alpha_deg=alpha_deg,
                internal=internal,
                samples_per_flank=samples_per_flank,
                center_angle=c_ang,
            )
        )

    def arc(radius: float, steps: int = 48) -> Polyline:
        a0 = center_base - half_span - 0.15 * pitch_ang
        a1 = center_base + half_span + 0.15 * pitch_ang
        return [
            (radius * math.cos(a0 + (a1 - a0) * i / steps), radius * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)
        ]

    return {
        "spec": spec,
        "tooth_poly": poly,
        "pitch_arc": arc(0.5 * spec["d_pitch"]),
        "base_arc": arc(0.5 * spec["d_base"]),
        "tip_arc": arc(0.5 * spec["d_tip"]),
        "root_arc": arc(0.5 * spec["d_root"]),
    }


# ---------------------------------------------------------------------------
# 2. Bearing Cross-Sections (Deep-Groove & Crossed-Roller)
# ---------------------------------------------------------------------------

def _chamfer_rect(x0: float, x1: float, y0: float, y1: float, c: float) -> Polyline:
    """Closed rectangle polygon with chamfered corners."""
    c = min(c, 0.25 * (x1 - x0), 0.25 * (y1 - y0))
    return [
        (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c),
        (x0 + c, y0),
    ]


def deep_groove_bearing_section(
    id_mm: float,
    od_mm: float,
    width_mm: float,
    shield_type: str = "ZZ",
    chamfer_mm: float = 0.3,
) -> Dict[str, Any]:
    """Return exact 2D axial cross-section geometry centered at (x=0, y=0 shaft axis)."""
    ri = 0.5 * id_mm
    ro = 0.5 * od_mm
    hw = 0.5 * width_mm
    r_pitch = 0.5 * (ri + ro)
    ball_d = 0.52 * (ro - ri)
    ball_r = 0.5 * ball_d
    groove_depth = 0.22 * ball_d
    inner_top = r_pitch - ball_r + groove_depth
    outer_bot = r_pitch + ball_r - groove_depth

    def half_section(sign: float) -> Dict[str, Any]:
        # Inner race polygon with circular raceway groove (simplified smooth notch)
        def groove_arc(cy_race: float, y_edge: float, is_outer: bool) -> Polyline:
            r_g = ball_r * 1.04
            span = math.asin(max(-0.98, min(0.98, (abs(y_edge - cy_race) / r_g))))
            pts: Polyline = []
            n = 12
            for i in range(n + 1):
                # outer groove curves up (+sign); inner groove curves down (-sign)
                if is_outer:
                    a = math.pi * 0.5 - span + (2.0 * span) * i / n
                    # centered at cy_race (near r_pitch), groove bulges toward ro
                    gx = r_g * math.cos(a)
                    gy = cy_race + sign * r_g * math.sin(a)
                else:
                    a = math.pi * 0.5 - span + (2.0 * span) * i / n
                    gx = r_g * math.cos(a)
                    gy = cy_race - sign * r_g * math.sin(a)
                pts.append((gx, gy))
            return pts

        y_i0 = sign * ri
        y_i1 = sign * inner_top
        y_o0 = sign * outer_bot
        y_o1 = sign * ro
        c = chamfer_mm

        # Inner race closed contour
        ir_g = groove_arc(sign * r_pitch, y_i1, is_outer=False)
        inner_race: Polyline = [
            (-hw + c, y_i0), (hw - c, y_i0), (hw, y_i0 + sign * c),
            (hw, y_i1),
        ] + list(ir_g) + [
            (-hw, y_i1), (-hw, y_i0 + sign * c), (-hw + c, y_i0),
        ]

        # Outer race closed contour
        or_g = groove_arc(sign * r_pitch, y_o0, is_outer=True)
        outer_race: Polyline = [
            (-hw + c, y_o1), (hw - c, y_o1), (hw, y_o1 - sign * c),
            (hw, y_o0),
        ] + list(or_g) + [
            (-hw, y_o0), (-hw, y_o1 - sign * c), (-hw + c, y_o1),
        ]

        # Shields (ZZ metal plate) or Contact Seals (2RS NBR lip)
        shield_t = max(0.32, width_mm * 0.065)
        sx_off = hw - shield_t - 0.12
        y_s0 = sign * (inner_top + 0.12)
        y_s1 = sign * (outer_bot + 0.18)
        shields = []
        for side in (-1.0, 1.0):
            x_a = side * sx_off
            x_b = side * (sx_off + shield_t)
            x0, x1 = min(x_a, x_b), max(x_a, x_b)
            yy0, yy1 = min(y_s0, y_s1), max(y_s0, y_s1)
            shields.append([(x0, yy0), (x1, yy0), (x1, yy1), (x0, yy1), (x0, yy0)])

        return {
            "inner_race": inner_race,
            "outer_race": outer_race,
            "ball_center": (0.0, sign * r_pitch),
            "ball_radius": ball_r,
            "shields": shields,
            "shield_type": shield_type,
        }

    return {
        "id_mm": id_mm,
        "od_mm": od_mm,
        "width_mm": width_mm,
        "ball_d": ball_d,
        "r_pitch": r_pitch,
        "shield_type": shield_type,
        "upper": half_section(+1.0),
        "lower": half_section(-1.0),
    }


def crossed_roller_bearing_section(
    id_mm: float,
    od_mm: float,
    width_mm: float,
    n_rollers: int = 16,
    pcd_mount_mm: Optional[float] = None,
    chamfer_mm: float = 0.35,
) -> Dict[str, Any]:
    """Return axial V-groove cross-section (+45°/-45° rollers) & front cutaway geometry."""
    ri = 0.5 * id_mm
    ro = 0.5 * od_mm
    hw = 0.5 * width_mm
    r_pitch = 0.5 * (ri + ro)
    radial_h = ro - ri
    roller_d = min(width_mm * 0.62, radial_h * 0.56)
    roller_l = roller_d * 0.96
    c = chamfer_mm

    def make_half(sign: float, roller_angle_deg: float) -> Dict[str, Any]:
        # Split outer race (left + right halves around V-groove) & solid inner race with V-groove
        vg_depth = roller_d * 0.52
        outer_half = 0.5 * hw * 0.08
        gap = outer_half

        # Outer race left half
        ol_y_bot = sign * (r_pitch + 0.16 * radial_h)
        ol_y_top = sign * ro
        outer_left: Polyline = [
            (-hw + c, ol_y_top), (-gap, ol_y_top), (-gap, ol_y_bot),
            (-vg_depth, sign * r_pitch), (-hw, ol_y_bot),
            (-hw, ol_y_top - sign * c), (-hw + c, ol_y_top),
        ]
        # Outer race right half
        outer_right: Polyline = [
            (gap, ol_y_top), (hw - c, ol_y_top), (hw, ol_y_top - sign * c),
            (hw, ol_y_bot), (vg_depth, sign * r_pitch), (gap, ol_y_bot),
            (gap, ol_y_top),
        ]
        # Inner race with 90° V-groove at r_pitch
        ir_y_bot = sign * ri
        ir_y_top = sign * (r_pitch - 0.16 * radial_h)
        inner_race: Polyline = [
            (-hw + c, ir_y_bot), (hw - c, ir_y_bot), (hw, ir_y_bot + sign * c),
            (hw, ir_y_top), (vg_depth, ir_y_top), (0.0, sign * (r_pitch - vg_depth * 0.92)),
            (-vg_depth, ir_y_top), (-hw, ir_y_top), (-hw, ir_y_bot + sign * c),
            (-hw + c, ir_y_bot),
        ]
        # Cylindrical roller rotated ±45° inside V-groove
        ang = math.radians(roller_angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        hl, hd = 0.5 * roller_l, 0.5 * roller_d
        rc = (0.0, sign * r_pitch)
        roller_poly: Polyline = []
        for lx, ly in [(-hl, -hd), (hl, -hd), (hl, hd), (-hl, hd), (-hl, -hd)]:
            roller_poly.append((rc[0] + lx * ca - ly * sa, rc[1] + lx * sa + ly * ca))
        return {
            "outer_left": outer_left,
            "outer_right": outer_right,
            "inner_race": inner_race,
            "roller": roller_poly,
            "roller_angle_deg": roller_angle_deg,
        }

    # Front cutaway roller array (alternating radial vs axial-projected rectangles)
    front_rollers: List[Dict[str, Any]] = []
    for k in range(n_rollers):
        theta = 2.0 * math.pi * k / n_rollers
        cx, cy = r_pitch * math.cos(theta), r_pitch * math.sin(theta)
        ca, sa = math.cos(theta), math.sin(theta)
        is_radial = (k % 2 == 0)
        w_r = roller_l if is_radial else roller_d
        h_r = roller_d if is_radial else roller_l * 0.72
        pts: Polyline = []
        for lx, ly in [(-0.5 * w_r, -0.5 * h_r), (0.5 * w_r, -0.5 * h_r), (0.5 * w_r, 0.5 * h_r), (-0.5 * w_r, 0.5 * h_r), (-0.5 * w_r, -0.5 * h_r)]:
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
        front_rollers.append({"poly": pts, "orientation": "radial_45" if is_radial else "axial_45"})

    return {
        "id_mm": id_mm,
        "od_mm": od_mm,
        "width_mm": width_mm,
        "r_pitch": r_pitch,
        "roller_d": roller_d,
        "roller_l": roller_l,
        "n_rollers": n_rollers,
        "pcd_mount_mm": pcd_mount_mm,
        "upper": make_half(+1.0, +45.0),
        "lower": make_half(-1.0, -45.0),
        "front_rollers": front_rollers,
    }


# ---------------------------------------------------------------------------
# 3. ISO 4762 SHCS, Nord-Lock & ISO 2338 Dowel Pins (ISO 6410 Conventions)
# ---------------------------------------------------------------------------

def iso4762_shcs_spec(size: str, length_mm: float) -> Dict[str, float]:
    key = size.strip().upper()
    if key not in ISO4762_SPECS:
        raise ValueError(f"Unsupported ISO 4762 size: {size!r} (expected one of {sorted(ISO4762_SPECS)})")
    base = dict(ISO4762_SPECS[key])
    base["length_mm"] = float(length_mm)
    return base


def iso4762_shcs_views(size: str, length_mm: float) -> Dict[str, Any]:
    """
    Return ISO 6410 conventional 2D views for an ISO 4762 socket head cap screw.
    Axis along X: head sits in [-k, 0], shank extends [0, length_mm].
    """
    sp = iso4762_shcs_spec(size, length_mm)
    d, d3, dk, k, s, t = sp["d"], sp["d3"], sp["dk"], sp["k"], sp["s"], sp["t"]
    ch = max(0.35, 0.14 * d)
    r_d, r_d3, r_dk = 0.5 * d, 0.5 * d3, 0.5 * dk
    r_s = 0.5 * s
    # Bottom cone angle 120° -> cone depth = r_s / tan(60°)
    cone_d = r_s / math.tan(math.radians(60.0))

    head_outline: Polyline = [
        (-k + ch * 0.6, -r_dk), (0.0, -r_dk), (0.0, r_dk), (-k + ch * 0.6, r_dk),
        (-k, r_dk - ch * 0.6), (-k, -r_dk + ch * 0.6), (-k + ch * 0.6, -r_dk),
    ]
    # Half-section cutaway of head showing hex socket depth t and 120° drill cone
    socket_profile: Polyline = [
        (-k, r_s), (-k + t, r_s), (-k + t + cone_d, 0.0), (-k + t, -r_s), (-k, -r_s),
    ]
    # Threaded shank outline (major diameter thick lines + 45° end chamfer)
    shank_outline: Polyline = [
        (0.0, -r_d), (length_mm - ch, -r_d), (length_mm, -r_d3),
        (length_mm, r_d3), (length_mm - ch, r_d), (0.0, r_d), (0.0, -r_d),
    ]
    # Minor-diameter thin lines per ISO 6410
    thread_minor_lines = [
        [(0.0, r_d3), (length_mm, r_d3)],
        [(0.0, -r_d3), (length_mm, -r_d3)],
    ]
    thread_end_line = [(length_mm - ch, -r_d), (length_mm - ch, r_d)]
    runout_line = [(0.6, -r_d), (0.6, r_d)]

    # Top head end-view (regular hex with across-flats = s -> circumradius = s / sqrt(3))
    r_hex = s / math.sqrt(3.0)
    hex_poly: Polyline = [
        (r_hex * math.cos(math.radians(a)), r_hex * math.sin(math.radians(a)))
        for a in (0, 60, 120, 180, 240, 300, 0)
    ]
    # ISO 6410 thread end-view: full thick circle d + 3/4 thin circle d3 (270° arc)
    thread_3q_arc: Polyline = [
        (r_d3 * math.cos(math.radians(a)), r_d3 * math.sin(math.radians(a)))
        for a in range(-45, 226, 6)
    ]

    return {
        "spec": sp,
        "head_outline": head_outline,
        "socket_profile": socket_profile,
        "shank_outline": shank_outline,
        "thread_minor_lines": thread_minor_lines,
        "thread_end_line": thread_end_line,
        "runout_line": runout_line,
        "head_end_radius": r_dk,
        "hex_poly": hex_poly,
        "thread_end_outer_r": r_d,
        "thread_end_3q_arc": thread_3q_arc,
    }


def nordlock_and_dowel_views(
    thread_size: str,
    dowel_d_mm: float = 4.0,
    dowel_l_mm: float = 12.0,
) -> Dict[str, Any]:
    """Return 2D cross-section geometry for a Nord-Lock wedge-lock washer pair + ISO 2338 dowel."""
    sp = ISO4762_SPECS[thread_size.strip().upper()]
    d_in = sp["d"] + 0.4
    d_out = sp["dk"] + 1.6
    h_pair = 2.5 if sp["d"] >= 4.0 else 1.8
    r_in, r_out = 0.5 * d_in, 0.5 * d_out
    # Sawtooth cam profile line splitting pair horizontally (alpha > beta wedge locking)
    n_teeth = 6
    x_pts = [r_in + (r_out - r_in) * i / n_teeth for i in range(n_teeth + 1)]
    cam_line: Polyline = []
    for i, xv in enumerate(x_pts):
        yv = 0.5 * h_pair + (0.14 if i % 2 == 0 else -0.14)
        cam_line.append((xv, yv))
    # Dowel pin ISO 2338 (h6 tolerance, chamfered ends 15°/45°)
    dr = 0.5 * dowel_d_mm
    dc = min(0.8, 0.18 * dowel_d_mm)
    dowel_outline: Polyline = [
        (dc, -dr), (dowel_l_mm - dc, -dr), (dowel_l_mm, -dr + dc * 0.7),
        (dowel_l_mm, dr - dc * 0.7), (dowel_l_mm - dc, dr), (dc, dr),
        (0.0, dr - dc * 0.7), (0.0, -dr + dc * 0.7), (dc, -dr),
    ]
    return {
        "thread_size": thread_size.upper(),
        "washer_d_in": d_in,
        "washer_d_out": d_out,
        "washer_h_pair": h_pair,
        "washer_cam_line": cam_line,
        "dowel_d_mm": dowel_d_mm,
        "dowel_l_mm": dowel_l_mm,
        "dowel_outline": dowel_outline,
    }
