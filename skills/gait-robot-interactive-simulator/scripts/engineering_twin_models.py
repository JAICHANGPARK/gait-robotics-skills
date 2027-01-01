#!/usr/bin/env python3
"""Full-System 3D Digital-Twin Geometry, Multi-Physics & Fabrication Exporter.

Standalone, zero-dependency (Python 3 standard library only) engine powering
the `gait-robot-3d-engineering-builds` skill (@meta_pavy 13-panel parity):

  - 3 exoskeleton profiles:
      complete_sci_12dof  (21.4 kg, 12-DOF, 48 V 15S4P LiFePO4 960 Wh)
      incomplete_qdd_6dof (11.2 kg,  6-DOF, 48 V 13S2P Li-ion   480 Wh)
      lightweight_hip_2dof (2.45 kg, 2-DOF, 24 V  6S2P Li-ion   144 Wh)
  - >= 26 distinct watertight manifold parts tagged by layer:
      structure | outfitting | interior | cuff
  - Coupled analytical 12-panel digital-twin solver (CONCEPT PRE-CHECK ONLY)
  - Watertight exporters:
      binary .STL, .3MF (ZIP+XML), ISO-10303-21 .STEP, binary glTF 2.0 .GLB,
      .OBJ/.MTL, build_bom.csv, assembly_guide.md
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import struct
import zipfile
from pathlib import Path
from typing import Any

SKILL_VERSION = "1.34.0"
DISCLAIMER = "concept_analytical_precheck_not_verified_for_clinical_or_construction_use"

# ---------------------------------------------------------------------------
# Profile Specifications
# ---------------------------------------------------------------------------

PROFILES: dict[str, dict[str, Any]] = {
    "complete_sci_12dof": {
        "display_name": "GaitExo-SCI12 (12-DOF Complete SCI AIS A/B)",
        "short_name": "SCI-12DOF",
        "dof": 12,
        "exo_mass_kg": 21.4,
        "bus_v": 48.0,
        "battery_spec": "48 V 15S4P LiFePO4 (960 Wh, 20 Ah)",
        "battery_wh": 960.0,
        "actuator_cap_nm": 120.0,
        "gear_ratio": 9.0,
        "pole_pairs": 21,
        "tube_od_mm": 38.0,
        "tube_id_mm": 32.0,
        "yield_mpa": 680.0,        # CFRP + Ti-6Al-4V / Al 7075-T6 hybrid
        "endurance_mpa": 270.0,
        "kt_fillet": 1.45,
        "regulatory_target": "IEC 80601-2-78 / IEC 60601-1 (2xMOPP) / ISO 14971",
        "fallback_mode": "Holding-brake damped lock (prevent collapse)",
    },
    "incomplete_qdd_6dof": {
        "display_name": "GaitExo-QDD6 (6-DOF Incomplete SCI / Stroke)",
        "short_name": "QDD-6DOF",
        "dof": 6,
        "exo_mass_kg": 11.2,
        "bus_v": 48.0,
        "battery_spec": "48 V 13S2P Li-ion (480 Wh, 10 Ah)",
        "battery_wh": 480.0,
        "actuator_cap_nm": 72.0,
        "gear_ratio": 8.0,
        "pole_pairs": 14,
        "tube_od_mm": 32.0,
        "tube_id_mm": 27.0,
        "yield_mpa": 503.0,        # Al 7075-T6
        "endurance_mpa": 160.0,
        "kt_fillet": 1.55,
        "regulatory_target": "IEC 80601-2-78 / IEC 60601-1 / ISO 14971",
        "fallback_mode": "Compliant torque release + soft damping",
    },
    "lightweight_hip_2dof": {
        "display_name": "GaitLite-H2 (2-DOF Daily Assist Hip Wearable)",
        "short_name": "HIP-2DOF",
        "dof": 2,
        "exo_mass_kg": 2.45,
        "bus_v": 24.0,
        "battery_spec": "24 V 6S2P Li-ion (144 Wh, 6 Ah)",
        "battery_wh": 144.0,
        "actuator_cap_nm": 28.0,
        "gear_ratio": 6.0,
        "pole_pairs": 14,
        "tube_od_mm": 22.0,
        "tube_id_mm": 18.0,
        "yield_mpa": 310.0,        # Al 6061-T6 / PA12-CF30
        "endurance_mpa": 105.0,
        "kt_fillet": 1.65,
        "regulatory_target": "ISO 13482 / IEC 62133-2 / KC/FCC BLE",
        "fallback_mode": "Immediate free-swing backdrivable release",
    },
}

TERRAINS: dict[str, dict[str, Any]] = {
    "flat_walk": {"label": "Level Overground Walk", "torque_mult": 1.00, "power_mult": 1.00, "riser_m": 0.0, "slope_deg": 0.0, "wave_amp_m": 0.015},
    "stair_ascent": {"label": "Stair Ascent (17 cm Riser)", "torque_mult": 1.58, "power_mult": 1.48, "riser_m": 0.17, "slope_deg": 30.0, "wave_amp_m": 0.085},
    "ramp_12deg": {"label": "Ramp Ascent (12 deg Slope)", "torque_mult": 1.32, "power_mult": 1.28, "riser_m": 0.0, "slope_deg": 12.0, "wave_amp_m": 0.055},
    "uneven_cobble": {"label": "Uneven Cobblestone", "torque_mult": 1.22, "power_mult": 1.18, "riser_m": 0.04, "slope_deg": 4.0, "wave_amp_m": 0.045},
}


# ---------------------------------------------------------------------------
# Watertight Solid Mesh Primitives (Right-handed outward winding, mm, Z-up)
# ---------------------------------------------------------------------------

def _tri_cross(a: list[float], b: list[float], c: list[float]) -> tuple[float, float, float]:
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)


def _tri_normal(a: list[float], b: list[float], c: list[float]) -> tuple[float, float, float]:
    nx, ny, nz = _tri_cross(a, b, c)
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-12:
        return (0.0, 0.0, 1.0)
    return (nx / ln, ny / ln, nz / ln)


def _make_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> tuple[list[list[float]], list[list[int]]]:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    v = [
        [cx - hx, cy - hy, cz - hz],  # 0
        [cx + hx, cy - hy, cz - hz],  # 1
        [cx + hx, cy + hy, cz - hz],  # 2
        [cx - hx, cy + hy, cz - hz],  # 3
        [cx - hx, cy - hy, cz + hz],  # 4
        [cx + hx, cy - hy, cz + hz],  # 5
        [cx + hx, cy + hy, cz + hz],  # 6
        [cx - hx, cy + hy, cz + hz],  # 7
    ]
    # Strict outward CCW normals
    f = [
        [0, 3, 2], [0, 2, 1],  # -Z
        [4, 5, 6], [4, 6, 7],  # +Z
        [0, 1, 5], [0, 5, 4],  # -Y
        [2, 3, 7], [2, 7, 6],  # +Y
        [1, 2, 6], [1, 6, 5],  # +X
        [3, 0, 4], [3, 4, 7],  # -X
    ]
    return v, f


def _make_cylinder(
    cx: float, cy: float, cz: float, radius: float, length: float,
    axis: str = "z", segs: int = 16,
) -> tuple[list[list[float]], list[list[int]]]:
    return _make_frustum(cx, cy, cz, radius, radius, length, axis=axis, segs=segs)


def _make_frustum(
    cx: float, cy: float, cz: float, r0: float, r1: float, length: float,
    axis: str = "z", segs: int = 16,
) -> tuple[list[list[float]], list[list[int]]]:
    half = length * 0.5
    v: list[list[float]] = []

    def _pt(u: float, w: float, a: float) -> list[float]:
        if axis == "z":
            return [cx + u, cy + w, cz + a]
        if axis == "y":
            return [cx + u, cy + a, cz - w]
        return [cx + a, cy + u, cz + w]

    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        v.append(_pt(r0 * math.cos(ang), r0 * math.sin(ang), -half))
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        v.append(_pt(r1 * math.cos(ang), r1 * math.sin(ang), +half))
    c0 = len(v)
    v.append(_pt(0.0, 0.0, -half))
    c1 = len(v)
    v.append(_pt(0.0, 0.0, +half))

    f: list[list[int]] = []
    for i in range(segs):
        j = (i + 1) % segs
        b0, b1 = i, j
        t0, t1 = segs + i, segs + j
        f.append([b0, b1, t1])
        f.append([b0, t1, t0])
        f.append([c0, b1, b0])
        f.append([c1, t0, t1])
    return v, f


def _make_hollow_tube(
    cx: float, cy: float, cz: float, r_outer: float, r_inner: float, length: float,
    axis: str = "z", segs: int = 16,
) -> tuple[list[list[float]], list[list[int]]]:
    half = length * 0.5
    v: list[list[float]] = []

    def _pt(u: float, w: float, a: float) -> list[float]:
        if axis == "z":
            return [cx + u, cy + w, cz + a]
        if axis == "y":
            return [cx + u, cy + a, cz - w]
        return [cx + a, cy + u, cz + w]

    # 4 rings: 0=outer-, 1=outer+, 2=inner-, 3=inner+
    for r, a in ((r_outer, -half), (r_outer, +half), (r_inner, -half), (r_inner, +half)):
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            v.append(_pt(r * math.cos(ang), r * math.sin(ang), a))

    f: list[list[int]] = []
    for i in range(segs):
        j = (i + 1) % segs
        ob0, ob1 = i, j
        ot0, ot1 = segs + i, segs + j
        ib0, ib1 = 2 * segs + i, 2 * segs + j
        it0, it1 = 3 * segs + i, 3 * segs + j
        # Outer wall (+normal outward)
        f.append([ob0, ob1, ot1])
        f.append([ob0, ot1, ot0])
        # Inner wall (+normal inward toward axis)
        f.append([ib0, it1, ib1])
        f.append([ib0, it0, it1])
        # Bottom annulus (-axis)
        f.append([ob0, ib1, ob1])
        f.append([ob0, ib0, ib1])
        # Top annulus (+axis)
        f.append([ot0, ot1, it1])
        f.append([ot0, it1, it0])
    return v, f


def _compute_mesh_metrics(vertices: list[list[float]], triangles: list[list[int]]) -> dict[str, Any]:
    vol6 = 0.0
    area = 0.0
    min_p = [float("inf"), float("inf"), float("inf")]
    max_p = [float("-inf"), float("-inf"), float("-inf")]
    directed_edges: dict[tuple[int, int], int] = {}

    for vx, vy, vz in vertices:
        if vx < min_p[0]:
            min_p[0] = vx
        if vy < min_p[1]:
            min_p[1] = vy
        if vz < min_p[2]:
            min_p[2] = vz
        if vx > max_p[0]:
            max_p[0] = vx
        if vy > max_p[1]:
            max_p[1] = vy
        if vz > max_p[2]:
            max_p[2] = vz

    for i0, i1, i2 in triangles:
        a, b, c = vertices[i0], vertices[i1], vertices[i2]
        cx, cy, cz = _tri_cross(a, b, c)
        area += 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
        # Signed volume of tetrahedron with origin
        vol6 += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        for u, w in ((i0, i1), (i1, i2), (i2, i0)):
            directed_edges[(u, w)] = directed_edges.get((u, w), 0) + 1

    watertight = True
    for (u, w), cnt in directed_edges.items():
        if cnt != 1 or directed_edges.get((w, u), 0) != 1:
            watertight = False
            break

    vol_cm3 = abs(vol6) / 6.0 / 1000.0
    size_mm = [round(max_p[k] - min_p[k], 2) for k in range(3)]
    center_mm = [round(0.5 * (min_p[k] + max_p[k]), 2) for k in range(3)]
    return {
        "vertex_count": len(vertices),
        "triangle_count": len(triangles),
        "volume_cm3": round(vol_cm3, 3),
        "surface_area_cm2": round(area / 100.0, 2),
        "size_mm": size_mm,
        "center_mm": center_mm,
        "bbox_min_mm": [round(x, 2) for x in min_p],
        "bbox_max_mm": [round(x, 2) for x in max_p],
        "watertight": watertight,
        "positive_signed_volume": vol6 > 0.0,
    }


def _ensure_outward_winding(vertices: list[list[float]], triangles: list[list[int]]) -> list[list[int]]:
    vol6 = 0.0
    for i0, i1, i2 in triangles:
        a, b, c = vertices[i0], vertices[i1], vertices[i2]
        vol6 += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
    if vol6 < 0.0:
        return [[t[0], t[2], t[1]] for t in triangles]
    return triangles


def _make_part(
    pid: str, name: str, layer: str, category: str, material: str, color_hex: str,
    mass_kg: float, explode_vec_mm: list[float], stress_mpa: float, temp_c: float,
    contact_kpa: float, fasteners: str, mesh: tuple[list[list[float]], list[list[int]]],
) -> dict[str, Any]:
    verts, tris = mesh
    tris = _ensure_outward_winding(verts, tris)
    verts_r = [[round(c, 3) for c in v] for v in verts]
    metrics = _compute_mesh_metrics(verts_r, tris)
    return {
        "id": pid,
        "name": name,
        "layer": layer,            # structure | outfitting | interior | cuff
        "category": category,      # frame | tube | actuator | bearing | electronics | battery | cuff | sensor
        "material": material,
        "color_hex": color_hex,
        "mass_kg": round(mass_kg, 3),
        "explode_vec_mm": explode_vec_mm,
        "stress_mpa": round(stress_mpa, 1),
        "temp_c": round(temp_c, 1),
        "contact_kpa": round(contact_kpa, 1),
        "fasteners": fasteners,
        "vertices": verts_r,
        "triangles": tris,
        "metrics": metrics,
    }


# ---------------------------------------------------------------------------
# Coupled Multi-Physics Digital-Twin Solver (12 Panels)
# ---------------------------------------------------------------------------

def compute_full_digital_twin(
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
    ambient_c: float = 25.0,
    speed_ms: float = 0.85,
    payload_kg: float = 0.0,
) -> dict[str, Any]:
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    if terrain not in TERRAINS:
        raise ValueError(f"Unknown terrain: {terrain}")

    pf = PROFILES[profile]
    tr = TERRAINS[terrain]
    g = 9.81
    m_pat = max(35.0, min(150.0, float(patient_mass_kg)))
    m_pay = max(0.0, min(40.0, float(payload_kg)))
    m_exo = pf["exo_mass_kg"]
    m_tot = m_pat + m_pay + m_exo
    h_m = max(1.40, min(2.10, float(height_m)))
    v_ms = max(0.20, min(1.80, float(speed_ms)))
    t_amb = max(0.0, min(45.0, float(ambient_c)))

    # Winter (2009) anthropometric segment ratios
    pelvis_w = 0.191 * h_m
    thigh_l = 0.245 * h_m
    shank_l = 0.246 * h_m
    foot_l = 0.152 * h_m
    ankle_h = 0.039 * h_m
    hip_z = ankle_h + shank_l + thigh_l

    # Dynamics & torques
    grf_dyn_factor = 1.15 + 0.18 * v_ms + 0.22 * (tr["torque_mult"] - 1.0)
    peak_grf_n = m_tot * g * grf_dyn_factor
    hip_peak_nm = m_tot * g * 0.095 * (h_m / 1.75) * tr["torque_mult"] * (0.85 + 0.18 * v_ms)
    knee_peak_nm = m_tot * g * 0.112 * (h_m / 1.75) * tr["torque_mult"] * (0.85 + 0.18 * v_ms)
    ankle_peak_nm = m_tot * g * 0.118 * (h_m / 1.75) * (0.92 + 0.45 * (tr["torque_mult"] - 1.0))

    # Structural tube FEA (isolated hip yoke + thigh tube)
    od_m = pf["tube_od_mm"] * 1e-3
    id_m = pf["tube_id_mm"] * 1e-3
    i_bend = math.pi * (od_m**4 - id_m**4) / 64.0
    j_tors = 2.0 * i_bend
    bending_moment_nm = hip_peak_nm * 1.15 + m_tot * g * 0.035 * (0.5 + 0.5 * v_ms)
    torsion_moment_nm = hip_peak_nm * 0.24
    sigma_nom_mpa = (bending_moment_nm * (od_m * 0.5) / i_bend) / 1e6
    sigma_max_mpa = sigma_nom_mpa * pf["kt_fillet"]
    tau_tors_mpa = (torsion_moment_nm * (od_m * 0.5) / j_tors) / 1e6
    von_mises_mpa = math.sqrt(sigma_max_mpa**2 + 3.0 * tau_tors_mpa**2)
    sf_static = pf["yield_mpa"] / max(von_mises_mpa, 1.0)
    sf_fatigue = pf["endurance_mpa"] / max(von_mises_mpa * 0.55, 1.0)

    # Modal vibration (3-node cantilever-coupled beam approximation)
    e_gpa = 92.0 if profile == "complete_sci_12dof" else 71.7
    rho_kgm3 = 2150.0 if profile == "complete_sci_12dof" else 2810.0
    area_m2 = math.pi * (od_m**2 - id_m**2) / 4.0
    lin_mass = rho_kgm3 * area_m2 + (m_exo * 0.28) / max(thigh_l + shank_l, 0.5)
    l_eff = thigh_l + shank_l
    base_omega = math.sqrt((e_gpa * 1e9 * i_bend) / max(lin_mass * l_eff**4, 1e-6))
    f1_hz = (1.875**2 / (2.0 * math.pi)) * base_omega * 0.55
    f2_hz = f1_hz * 3.18
    f3_hz = f1_hz * 6.08
    stride_hz = v_ms / max(1.18 * (h_m / 1.75), 0.7)
    sep_ratio = f1_hz / max(stride_hz, 0.1)

    # Stability & GZ-equivalent restoring curve
    com_h = 0.56 * h_m
    support_half_w = max(0.095, 0.48 * pelvis_w)
    zmp_margin_mm = (support_half_w - 0.042 * tr["torque_mult"] - 0.015 * v_ms) * 1000.0
    capture_margin_mm = zmp_margin_mm * 0.82
    gz_curve = []
    for deg in range(0, 26, 2):
        rad = math.radians(deg)
        eff_arm = max(-0.08, support_half_w * math.cos(rad) - com_h * 0.18 * math.sin(rad))
        gz_curve.append({
            "lean_deg": deg,
            "restoring_arm_mm": round(eff_arm * 1000.0, 1),
            "restoring_torque_nm": round(m_tot * g * eff_arm * 0.45, 1),
        })

    # Energy balance & X-ray pins
    mech_power_w = (m_tot * g * v_ms * 0.155 * tr["power_mult"]) * (0.45 if profile == "lightweight_hip_2dof" else 1.0)
    regen_power_w = mech_power_w * (0.14 if profile != "lightweight_hip_2dof" else 0.08)
    copper_loss_w = mech_power_w * 0.115
    inverter_loss_w = mech_power_w * 0.055
    avionics_w = 18.5 if profile == "complete_sci_12dof" else (11.2 if profile == "incomplete_qdd_6dof" else 3.8)
    net_power_w = mech_power_w + copper_loss_w + inverter_loss_w + avionics_w - regen_power_w
    usable_wh = pf["battery_wh"] * 0.85
    runtime_h = usable_wh / max(net_power_w, 5.0)

    speed_sweep = []
    for sp in (0.3, 0.5, 0.75, 1.0, 1.25, 1.5):
        pm = (m_tot * g * sp * 0.155 * tr["power_mult"]) * (0.45 if profile == "lightweight_hip_2dof" else 1.0)
        rg = pm * (0.14 if profile != "lightweight_hip_2dof" else 0.08)
        nt = pm * 1.17 + avionics_w - rg
        speed_sweep.append({"speed_ms": sp, "net_w": round(nt, 1), "runtime_h": round(usable_wh / max(nt, 5.0), 2)})

    # 2D radial/wall-stack thermal model (actuator -> housing -> air gap -> cuff -> skin)
    p_loss_per_joint = (copper_loss_w + inverter_loss_w) / max(pf["dof"], 1) * 1.65
    h_conv = 6.2 + 8.5 * math.sqrt(v_ms)
    t_skin_c = t_amb + 6.8 + 0.21 * p_loss_per_joint + 0.08 * (tr["power_mult"] - 1.0) * 14.0
    t_cuff_in_c = t_skin_c + 2.4 + 0.14 * p_loss_per_joint
    t_housing_outer_c = t_cuff_in_c + 3.8 + 0.28 * p_loss_per_joint
    t_housing_inner_c = t_housing_outer_c + 1.9 + 0.15 * p_loss_per_joint
    t_winding_c = t_housing_inner_c + 11.5 + 1.05 * p_loss_per_joint
    t_stator_c = t_winding_c - 3.2
    t_mosfet_tj_c = t_housing_inner_c + 18.0 + 1.65 * p_loss_per_joint
    t_air_gap_c = 0.5 * (t_housing_outer_c + t_cuff_in_c)

    # 16 x 12 2D thermal cross-section contour grid (row 0 = outer skin, row 11 = core)
    grid_rows, grid_cols = 12, 16
    temp_grid: list[list[float]] = []
    for r in range(grid_rows):
        u = r / (grid_rows - 1)  # 0=core(hot), 1=skin(cool)
        row_vals: list[float] = []
        for c in range(grid_cols):
            w_rad = abs((c / (grid_cols - 1)) - 0.5) * 2.0
            t_base = t_mosfet_tj_c * (1.0 - u) + t_skin_c * u
            t_local = t_base - 3.5 * w_rad * (1.0 - 0.4 * u) + 1.2 * math.sin(u * math.pi)
            row_vals.append(round(t_local, 1))
        temp_grid.append(row_vals)

    exceed_cells = sum(1 for row in temp_grid[-3:] for val in row if val > 41.0)
    skin_exceed_pct = round(100.0 * exceed_cells / (3 * grid_cols), 1)

    # QDD gear mesh + foot sole 3-zone micro-sim
    motor_rpm = (stride_hz * 60.0 * 0.48) * pf["gear_ratio"] * 4.2
    gear_mesh_hz = (motor_rpm / 60.0) * 18.0  # 18-tooth sun gear
    torque_ripple_pct = 2.8 + 0.6 * (tr["torque_mult"] - 1.0)
    heel_kpa = 148.0 * (m_tot / 100.0) * tr["torque_mult"] * 0.85
    midfoot_kpa = 72.0 * (m_tot / 100.0)
    forefoot_kpa = 175.0 * (m_tot / 100.0) * tr["torque_mult"] * 0.90
    shock_period_s = round(1.0 / max(stride_hz * 2.0, 0.4), 3)

    # Cuff contact pressure & convective airflow fields
    cuff_pressure_kpa = 11.5 * (m_tot / 110.0) * tr["torque_mult"]
    stagnation_kpa = cuff_pressure_kpa * 1.85

    # Full-body bending moment axial distribution (10 stations: 0=foot -> 9=pelvis)
    stations_m = [round(hip_z * i / 9.0, 3) for i in range(10)]
    bending_profiles: dict[str, dict[str, Any]] = {}
    for ph_name, scale, shape in (
        ("heel_strike", 0.95, 0.35),
        ("push_off", 1.12, 0.25),
        ("stair_ascent", 1.48, 0.55),
        ("sit_to_stand", 1.62, 0.68),
    ):
        vals = []
        for idx, z in enumerate(stations_m):
            u = idx / 9.0
            m_val = hip_peak_nm * scale * (0.28 + 0.72 * math.sin((u + shape * 0.25) * math.pi * 0.82))
            vals.append(round(m_val, 1))
        pk = max(vals)
        bending_profiles[ph_name] = {
            "stations_m": stations_m,
            "moments_nm": vals,
            "peak_nm": round(pk, 1),
            "peak_station_m": stations_m[vals.index(pk)],
        }

    # 6/6 Stability Criteria
    criteria = [
        {"name": "ZMP Inside Support Polygon", "value": f"{zmp_margin_mm:+.1f} mm margin", "pass": zmp_margin_mm >= 12.0},
        {"name": "Capture-Point Margin", "value": f"{capture_margin_mm:+.1f} mm", "pass": capture_margin_mm >= 8.0},
        {"name": "Static Structural Safety Factor", "value": f"{sf_static:.2f} (target >= 2.0)", "pass": sf_static >= 2.0},
        {"name": "10^7-Cycle Fatigue SF", "value": f"{sf_fatigue:.2f} (target >= 1.5)", "pass": sf_fatigue >= 1.5},
        {"name": "Modal Harmonic Separation", "value": f"{sep_ratio:.1f}x (target >= 10x)", "pass": sep_ratio >= 10.0},
        {"name": "IEC 60601-1 Touch Temp (<=41°C)", "value": f"{t_skin_c:.1f} °C", "pass": t_skin_c <= 41.0},
    ]

    return {
        "skill_version": SKILL_VERSION,
        "verification_disclaimer": DISCLAIMER,
        "profile": profile,
        "display_name": pf["display_name"],
        "short_name": pf["short_name"],
        "dof": pf["dof"],
        "regulatory_target": pf["regulatory_target"],
        "fallback_mode": pf["fallback_mode"],
        "inputs": {
            "patient_mass_kg": round(m_pat, 1),
            "payload_kg": round(m_pay, 1),
            "exo_mass_kg": round(m_exo, 2),
            "total_mass_kg": round(m_tot, 1),
            "height_m": round(h_m, 3),
            "terrain": terrain,
            "terrain_label": tr["label"],
            "ambient_c": round(t_amb, 1),
            "speed_ms": round(v_ms, 2),
        },
        "anthropometry_m": {
            "pelvis_width_m": round(pelvis_w, 3),
            "thigh_length_m": round(thigh_l, 3),
            "shank_length_m": round(shank_l, 3),
            "foot_length_m": round(foot_l, 3),
            "ankle_height_m": round(ankle_h, 3),
            "hip_height_m": round(hip_z, 3),
        },
        "stability": {
            "com_height_m": round(com_h, 3),
            "support_half_width_m": round(support_half_w, 3),
            "zmp_margin_mm": round(zmp_margin_mm, 1),
            "capture_margin_mm": round(capture_margin_mm, 1),
            "gz_curve": gz_curve,
            "criteria": criteria,
            "pass_count": sum(1 for c in criteria if c["pass"]),
            "total_criteria": len(criteria),
        },
        "modal": {
            "modes": [
                {"mode": 1, "label": "1-node bending", "freq_hz": round(f1_hz, 2), "period_ms": round(1000.0 / f1_hz, 1), "node_fracs": [0.0]},
                {"mode": 2, "label": "2-node bending", "freq_hz": round(f2_hz, 2), "period_ms": round(1000.0 / f2_hz, 1), "node_fracs": [0.22, 0.78]},
                {"mode": 3, "label": "3-node torsional", "freq_hz": round(f3_hz, 2), "period_ms": round(1000.0 / f3_hz, 1), "node_fracs": [0.15, 0.50, 0.85]},
            ],
            "stride_hz": round(stride_hz, 2),
            "harmonic_separation_ratio": round(sep_ratio, 1),
        },
        "energy_balance": {
            "bus_v": pf["bus_v"],
            "battery_spec": pf["battery_spec"],
            "battery_wh": pf["battery_wh"],
            "usable_wh": round(usable_wh, 1),
            "mech_power_w": round(mech_power_w, 1),
            "regen_power_w": round(regen_power_w, 1),
            "copper_loss_w": round(copper_loss_w, 1),
            "inverter_loss_w": round(inverter_loss_w, 1),
            "avionics_w": round(avionics_w, 1),
            "net_power_w": round(net_power_w, 1),
            "runtime_h": round(runtime_h, 2),
            "speed_sweep": speed_sweep,
        },
        "thermal_2d_section": {
            "ambient_c": round(t_amb, 1),
            "t_mosfet_tj_c": round(t_mosfet_tj_c, 1),
            "t_winding_c": round(t_winding_c, 1),
            "t_stator_core_c": round(t_stator_c, 1),
            "t_housing_inner_c": round(t_housing_inner_c, 1),
            "t_housing_outer_c": round(t_housing_outer_c, 1),
            "t_air_gap_c": round(t_air_gap_c, 1),
            "t_cuff_inner_c": round(t_cuff_in_c, 1),
            "t_cuff_skin_c": round(t_skin_c, 1),
            "iec_skin_limit_c": 41.0,
            "skin_limit_ok": t_skin_c <= 41.0,
            "skin_exceed_pct": skin_exceed_pct,
            "wall_stack_layers": [
                {"name": "MOSFET / Die Attach", "thickness_mm": 0.4, "temp_c": round(t_mosfet_tj_c, 1), "color": "#ef4444"},
                {"name": "Stator Iron & Cu Slot", "thickness_mm": 6.5, "temp_c": round(t_winding_c, 1), "color": "#f97316"},
                {"name": "Al 7075 Housing Wall", "thickness_mm": 3.0, "temp_c": round(t_housing_outer_c, 1), "color": "#eab308"},
                {"name": "Thermal Air Gap", "thickness_mm": 2.0, "temp_c": round(t_air_gap_c, 1), "color": "#22d3ee"},
                {"name": "EVA Foam + TPU Liner", "thickness_mm": 8.0, "temp_c": round(t_cuff_in_c, 1), "color": "#38bdf8"},
                {"name": "Patient Skin Contact", "thickness_mm": 1.0, "temp_c": round(t_skin_c, 1), "color": "#22c55e"},
            ],
            "grid_rows": grid_rows,
            "grid_cols": grid_cols,
            "temp_grid": temp_grid,
        },
        "qdd_sole_microsim": {
            "gear_ratio": pf["gear_ratio"],
            "pole_pairs": pf["pole_pairs"],
            "motor_rpm": round(motor_rpm, 1),
            "gear_mesh_hz": round(gear_mesh_hz, 1),
            "torque_ripple_pct": round(torque_ripple_pct, 2),
            "airgap_flux_t": 0.94,
            "heel_pressure_kpa": round(heel_kpa, 1),
            "midfoot_pressure_kpa": round(midfoot_kpa, 1),
            "forefoot_pressure_kpa": round(forefoot_kpa, 1),
            "shock_period_s": shock_period_s,
            "resonant_cadence_hz": round(stride_hz * 1.15, 2),
        },
        "terrain_envelope": {
            "riser_m": tr["riser_m"],
            "slope_deg": tr["slope_deg"],
            "pelvis_vertical_cm": round(tr["wave_amp_m"] * 100.0 * 0.55 + 2.1, 1),
            "foot_clearance_cm": round(tr["wave_amp_m"] * 100.0 + 3.2, 1),
            "trunk_pitch_deg": round(2.4 + tr["slope_deg"] * 0.35 + v_ms * 1.8, 1),
            "stride_period_s": round(1.0 / max(stride_hz, 0.25), 2),
        },
        "component_fea": {
            "target_part_id": "hip_yoke_L",
            "applied_torque_nm": round(hip_peak_nm, 1),
            "reaction_force_n": round(peak_grf_n * 0.62, 1),
            "peak_grf_n": round(peak_grf_n, 1),
            "bending_moment_nm": round(bending_moment_nm, 1),
            "torsion_moment_nm": round(torsion_moment_nm, 1),
            "sigma_nom_mpa": round(sigma_nom_mpa, 1),
            "sigma_max_mpa": round(sigma_max_mpa, 1),
            "tau_torsion_mpa": round(tau_tors_mpa, 1),
            "von_mises_mpa": round(von_mises_mpa, 1),
            "kt_fillet": pf["kt_fillet"],
            "yield_mpa": pf["yield_mpa"],
            "endurance_mpa": pf["endurance_mpa"],
            "sf_static": round(sf_static, 2),
            "sf_fatigue_1e7": round(sf_fatigue, 2),
            "note_ko": "최대 응력은 필렛·모서리 응력집중(Kt)으로 더 높을 수 있습니다.",
            "disclaimer_ko": "이 시뮬레이션은 검증되지 않았으며 틀릴 수 있습니다",
        },
        "surface_fields": {
            "cuff_pressure_kpa": round(cuff_pressure_kpa, 1),
            "stagnation_kpa": round(stagnation_kpa, 1),
            "capillary_limit_kpa": 4.3,
            "comfort_limit_kpa": 35.0,
            "h_conv_wm2k": round(h_conv, 1),
        },
        "bending_moment_profiles": bending_profiles,
        "torques_and_grf": {
            "hip_peak_nm": round(hip_peak_nm, 1),
            "knee_peak_nm": round(knee_peak_nm, 1),
            "ankle_peak_nm": round(ankle_peak_nm, 1),
            "actuator_cap_nm": pf["actuator_cap_nm"],
            "peak_grf_n": round(peak_grf_n, 1),
        },
    }


# ---------------------------------------------------------------------------
# Multi-Layer Full-System 3D Assembly Builder (>= 26 watertight parts)
# ---------------------------------------------------------------------------

def build_full_engineering_assembly(
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
    ambient_c: float = 25.0,
    speed_ms: float = 0.85,
    payload_kg: float = 0.0,
) -> tuple[dict[str, Any], dict[str, Any]]:
    twin = compute_full_digital_twin(
        profile=profile,
        patient_mass_kg=patient_mass_kg,
        height_m=height_m,
        terrain=terrain,
        ambient_c=ambient_c,
        speed_ms=speed_ms,
        payload_kg=payload_kg,
    )
    pf = PROFILES[profile]
    a = twin["anthropometry_m"]
    pw = a["pelvis_width_m"] * 1000.0
    tl = a["thigh_length_m"] * 1000.0
    sl = a["shank_length_m"] * 1000.0
    fl = a["foot_length_m"] * 1000.0
    ah = a["ankle_height_m"] * 1000.0

    half_hip_y = pw * 0.56
    knee_z = ah + sl
    hip_z = knee_z + tl
    r_out = pf["tube_od_mm"] * 0.5
    r_in = pf["tube_id_mm"] * 0.5
    act_r = 56.0 if profile == "complete_sci_12dof" else (46.0 if profile == "incomplete_qdd_6dof" else 34.0)
    act_w = 54.0 if profile == "complete_sci_12dof" else (42.0 if profile == "incomplete_qdd_6dof" else 28.0)

    vm = twin["component_fea"]["von_mises_mpa"]
    th = twin["thermal_2d_section"]
    sf = twin["surface_fields"]
    is_light = profile == "lightweight_hip_2dof"

    parts: list[dict[str, Any]] = []

    # ---- LAYER: STRUCTURE (12-14 parts) ----
    parts.append(_make_part(
        "pelvis_main_frame", "Pelvis Main Structural Frame", "structure", "frame",
        "Al 7075-T6 CNC", "#475569", 2.8 if not is_light else 0.55,
        [0, 0, 110], vm * 0.62, th["t_housing_outer_c"], 0.0, "12× M6 ISO 4762 SHCS",
        _make_box(-68, 0, hip_z + 40, 108, pw * 1.12, 92),
    ))
    parts.append(_make_part(
        "pelvis_backplate_spine", "Lumbar Spine Support Plate", "structure", "frame",
        "CFRP Quasi-Iso", "#334155", 1.1 if not is_light else 0.25,
        [-130, 0, 130], vm * 0.50, th["t_housing_outer_c"] - 3.0, 0.0, "8× M5 Ti-6Al-4V",
        _make_box(-128, 0, hip_z + 115, 28, pw * 0.72, 165),
    ))

    for side, sgn in (("L", +1.0), ("R", -1.0)):
        hy = sgn * half_hip_y
        parts.append(_make_part(
            f"hip_yoke_{side}", f"Hip Joint Yoke ({side})", "structure", "frame",
            "Ti-6Al-4V / 7075-T6", "#64748b", 0.92 if not is_light else 0.18,
            [0, sgn * 80, 30], vm, th["t_housing_outer_c"] + 1.5, 0.0, "8× M6 Torx",
            _make_box(0, hy, hip_z, 84, 34, 88),
        ))
        parts.append(_make_part(
            f"thigh_tube_{side}", f"Thigh Structural Tube ({side})", "structure", "tube",
            "CFRP T700 / Al 7075", "#3b82f6", 0.85 if not is_light else 0.19,
            [0, sgn * 95, 0], vm * 0.88, th["t_air_gap_c"], 0.0, "2× Clamp M5",
            _make_hollow_tube(0, hy, knee_z + tl * 0.5, r_out, r_in, max(120.0, tl - 60.0), axis="z", segs=16),
        ))
        parts.append(_make_part(
            f"knee_yoke_{side}", f"Knee Joint Yoke ({side})", "structure", "frame",
            "Al 7075-T6", "#64748b", 0.68 if not is_light else 0.08,
            [0, sgn * 105, -20], vm * 0.94, th["t_housing_outer_c"] - 1.0, 0.0, "8× M5 SHCS",
            _make_cylinder(0, hy, knee_z, act_r * 0.88, act_w * 0.9, axis="y", segs=16),
        ))
        parts.append(_make_part(
            f"shank_tube_{side}", f"Shank Structural Tube ({side})", "structure", "tube",
            "CFRP T700", "#0ea5e9", 0.62 if not is_light else 0.09,
            [0, sgn * 115, -40], vm * 0.72, th["t_ambient_c"] if "t_ambient_c" in th else ambient_c + 4.0, 0.0, "2× Clamp M5",
            _make_hollow_tube(0, hy, ah + sl * 0.5, r_out * 0.88, r_in * 0.88, max(110.0, sl - 58.0), axis="z", segs=16),
        ))
        parts.append(_make_part(
            f"ankle_fork_{side}", f"Ankle Articulation Fork ({side})", "structure", "frame",
            "Ti-6Al-4V", "#94a3b8", 0.44 if not is_light else 0.05,
            [15, sgn * 120, -65], vm * 0.78, ambient_c + 5.5, 0.0, "6× M5 SHCS",
            _make_box(0, hy, ah + 14.0, 62, 46, 56),
        ))
        parts.append(_make_part(
            f"footplate_carbon_{side}", f"Carbon Footplate ({side})", "structure", "frame",
            "CFRP Prepreg 6 mm", "#1e293b", 0.48 if not is_light else 0.12,
            [30, sgn * 120, -105], vm * 0.52, ambient_c + 2.5, twin["qdd_sole_microsim"]["forefoot_pressure_kpa"], "4× M4 Countersunk",
            _make_box(fl * 0.25, hy * 0.86, 12.0, fl, 102.0, 20.0),
        ))

    # ---- LAYER: CUFFS & OUTFITTING (7 parts) ----
    parts.append(_make_part(
        "waist_harness_cuff", "Waist Ergonomic Pad & Harness", "cuff", "cuff",
        "EVA Foam + TPU Knit", "#0284c7", 0.75 if not is_light else 0.22,
        [80, 0, 120], 4.2, th["t_cuff_skin_c"], sf["cuff_pressure_kpa"], "Twin-Tab QR Buckle",
        _make_box(18, 0, hip_z + 48, 42, pw * 0.98, 96),
    ))
    for side, sgn in (("L", +1.0), ("R", -1.0)):
        hy = sgn * half_hip_y
        parts.append(_make_part(
            f"thigh_cuff_{side}", f"Thigh Compression Cuff ({side})", "cuff", "cuff",
            "PA12-CF30 + EVA", "#06b6d4", 0.34 if not is_light else 0.14,
            [70, sgn * 65, 0], 6.5, th["t_cuff_skin_c"] - 1.2, sf["cuff_pressure_kpa"] * 0.92, "2× Cam-Ratchet Strap",
            _make_box(38, hy * 0.72, knee_z + tl * 0.52, 54, 112, 68),
        ))
        parts.append(_make_part(
            f"shank_cuff_{side}", f"Shank Interface Cuff ({side})", "cuff", "cuff",
            "PA12-CF30 + EVA", "#06b6d4", 0.28 if not is_light else 0.06,
            [70, sgn * 65, -35], 5.1, th["t_cuff_skin_c"] - 2.0, sf["cuff_pressure_kpa"] * 0.80, "1× Cam-Ratchet Strap",
            _make_box(30, hy * 0.74, ah + sl * 0.62, 48, 98, 60),
        ))
        parts.append(_make_part(
            f"harness_cable_duct_{side}", f"EMI-Shielded Cable Conduit ({side})", "outfitting", "frame",
            "TPU Flame-Retardant V-0", "#f59e0b", 0.22 if not is_light else 0.04,
            [-45, sgn * 130, 0], 2.0, ambient_c + 7.5, 0.0, "6× P-Clip M3",
            _make_box(-26, hy + sgn * 18, knee_z + tl * 0.22, 16, 18, max(220.0, tl * 0.92)),
        ))

    # ---- LAYER: DETAILED INTERIOR MACHINERY & ELECTRONICS (13 parts) ----
    parts.append(_make_part(
        "battery_pack_cells_core", "15S4P LiFePO4 Cell Module Core", "interior", "battery",
        "LiFePO4 21700 Array", "#10b981", 4.2 if not is_light else 0.68,
        [-190, 0, 120], 8.0, th["t_housing_outer_c"] - 2.0, 0.0, "IEC 62133-2 Cage",
        _make_box(-156, 0, hip_z + 108, 66, pw * 0.56, 142),
    ))
    parts.append(_make_part(
        "battery_copper_busbar", "Battery Copper Busbar & Fuse", "interior", "electronics",
        "Cu C1100 Ni-Plated", "#d97706", 0.35 if not is_light else 0.06,
        [-210, 0, 165], 12.0, th["t_housing_inner_c"] + 2.0, 0.0, "6× M4 Brass Stud",
        _make_box(-152, 0, hip_z + 184, 24, pw * 0.48, 16),
    ))
    parts.append(_make_part(
        "pcb_8l_foc_mainboard", "8-Layer FOC Motor Driver Mainboard", "interior", "electronics",
        "FR-4 Tg170 / 2 oz Cu", "#16a34a", 0.26 if not is_light else 0.09,
        [-175, -52, 42], 6.0, th["t_mosfet_tj_c"] - 26.0, 0.0, "8× M3 Standoff",
        _make_box(-110, -45, hip_z + 44, 18, 118, 82),
    ))
    parts.append(_make_part(
        "gan_heatsink_fins", "eGaN Power Stage Heatsink Fins", "interior", "electronics",
        "Al 6063 Extruded", "#cbd5e1", 0.42 if not is_light else 0.08,
        [-220, -52, 42], 4.5, th["t_housing_outer_c"] + 4.5, 0.0, "4× M3 Spring Screw",
        _make_box(-128, -45, hip_z + 44, 20, 108, 72),
    ))
    parts.append(_make_part(
        "sto_safety_relay_module", "Dual-Channel Hardware STO Relay", "interior", "electronics",
        "PBT UL94 V-0 + AgSnO2", "#ef4444", 0.18 if not is_light else 0.05,
        [-175, 62, 42], 3.0, th["t_housing_inner_c"], 0.0, "4× M3 Locknut",
        _make_box(-112, 58, hip_z + 42, 26, 64, 58),
    ))
    parts.append(_make_part(
        "compute_jetson_mcu_box", "Compute Core (STM32G474 + Jetson)", "interior", "electronics",
        "Al 6061 EMI Shield", "#8b5cf6", 0.58 if not is_light else 0.11,
        [-180, 58, 145], 5.0, th["t_housing_outer_c"] + 8.0, 0.0, "6× M3 EMI Gasket",
        _make_box(-114, 56, hip_z + 128, 34, 92, 68),
    ))

    # Detailed left Hip QDD Actuator internal cutaway stack (visible in Cutaway/Micro-Sim)
    hy_l = half_hip_y
    parts.append(_make_part(
        "hip_qdd_stator_L", "Hip QDD Laminated Stator Core (L)", "interior", "actuator",
        "Si-Steel M270-35A", "#475569", 0.72 if not is_light else 0.22,
        [0, half_hip_y + 115, 0], 42.0, th["t_stator_core_c"], 0.0, "Press-Fit + Loctite 648",
        _make_hollow_tube(0, hy_l, hip_z, act_r * 0.96, act_r * 0.72, act_w * 0.85, axis="y", segs=18),
    ))
    parts.append(_make_part(
        "hip_qdd_copper_windings_L", "Hip QDD Copper End-Windings (L)", "interior", "actuator",
        "Enamelled Cu AWG 19", "#ea580c", 0.44 if not is_light else 0.14,
        [0, half_hip_y + 150, 0], 18.0, th["t_winding_c"], 0.0, "Potted Epoxy Resin",
        _make_hollow_tube(0, hy_l, hip_z, act_r * 0.71, act_r * 0.54, act_w * 0.92, axis="y", segs=18),
    ))
    parts.append(_make_part(
        "hip_qdd_rotor_magnets_L", "Hip QDD N52SH Magnet Rotor (L)", "interior", "actuator",
        "NdFeB N52SH + 4140", "#dc2626", 0.36 if not is_light else 0.11,
        [0, half_hip_y + 185, 0], 35.0, th["t_stator_core_c"] - 6.0, 0.0, "Retaining Ring",
        _make_hollow_tube(0, hy_l, hip_z, act_r * 0.52, act_r * 0.32, act_w * 0.78, axis="y", segs=18),
    ))
    parts.append(_make_part(
        "hip_qdd_planetary_gears_L", "Hip QDD 9:1 Planetary Stage (L)", "interior", "actuator",
        "SCM415 Carburized", "#facc15", 0.52 if not is_light else 0.15,
        [0, half_hip_y + 225, 0], vm * 1.05, th["t_housing_inner_c"] + 8.0, 0.0, "3× Needle Pins",
        _make_cylinder(0, hy_l + 6.0, hip_z, act_r * 0.30, act_w * 0.65, axis="y", segs=16),
    ))
    parts.append(_make_part(
        "hip_qdd_thk_rb_bearing_L", "THK Cross-Roller Bearing RB (L)", "interior", "bearing",
        "SUJ2 Hardened Steel", "#e2e8f0", 0.28 if not is_light else 0.08,
        [0, half_hip_y + 260, 0], vm * 0.65, th["t_housing_outer_c"], 0.0, "12× M4 Bearing Bolts",
        _make_hollow_tube(0, hy_l + 18.0, hip_z, act_r * 0.90, act_r * 0.66, 16.0, axis="y", segs=18),
    ))
    parts.append(_make_part(
        "hip_qdd_encoder_pcb_L", "14-Bit Magnetic Encoder PCB (L)", "interior", "sensor",
        "FR-4 / AS5047P", "#22d3ee", 0.04,
        [0, half_hip_y + 295, 0], 2.0, th["t_housing_inner_c"] - 3.0, 0.0, "3× M2.5 Standoff",
        _make_cylinder(0, hy_l - act_w * 0.48, hip_z, act_r * 0.46, 6.0, axis="y", segs=16),
    ))
    # Right side simplified QDD drum
    parts.append(_make_part(
        "hip_qdd_drum_R", "Hip QDD Actuator Housing (R)", "outfitting", "actuator",
        "Al 7075-T6 Anodized", "#0284c7", 1.95 if not is_light else 0.62,
        [0, -half_hip_y - 95, 0], vm * 0.85, th["t_housing_outer_c"], 0.0, "8× M5 SHCS",
        _make_cylinder(0, -half_hip_y, hip_z, act_r, act_w, axis="y", segs=18),
    ))
    for side, sgn in (("L", +1.0), ("R", -1.0)):
        parts.append(_make_part(
            f"foot_grf_sensor_array_{side}", f"3-Zone Foot GRF Load Cell ({side})", "interior", "sensor",
            "17-4PH Steel / FSR", "#a855f7", 0.16 if not is_light else 0.05,
            [32, sgn * 120, -135], 24.0, ambient_c + 3.0, twin["qdd_sole_microsim"]["heel_pressure_kpa"], "6× M3 Countersunk",
            _make_box(fl * 0.18, sgn * half_hip_y * 0.86, 26.0, fl * 0.78, 76.0, 10.0),
        ))

    total_tris = sum(p["metrics"]["triangle_count"] for p in parts)
    watertight_all = all(p["metrics"]["watertight"] for p in parts)
    assembly = {
        "profile": profile,
        "display_name": pf["display_name"],
        "part_count": len(parts),
        "layer_counts": {
            ly: sum(1 for p in parts if p["layer"] == ly)
            for ly in ("structure", "outfitting", "interior", "cuff")
        },
        "total_triangles": total_tris,
        "all_watertight": watertight_all,
        "parts": parts,
    }
    return assembly, twin


# ---------------------------------------------------------------------------
# Pure-Stdlib Watertight Exporters
# ---------------------------------------------------------------------------

def export_binary_stl(parts: list[dict[str, Any]], path: str | Path) -> int:
    tris: list[tuple[list[float], list[float], list[float]]] = []
    for p in parts:
        vs = p["vertices"]
        for i0, i1, i2 in p["triangles"]:
            tris.append((vs[i0], vs[i1], vs[i2]))
    out = bytearray(80 + 4 + 50 * len(tris))
    hdr = b"GaitExo 3D Engineering Builds Binary STL (mm, Z-up)"
    out[:len(hdr)] = hdr
    struct.pack_into("<I", out, 80, len(tris))
    off = 84
    for a, b, c in tris:
        n = _tri_normal(a, b, c)
        struct.pack_into("<12fH", out, off, n[0], n[1], n[2], a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0)
        off += 50
    Path(path).write_bytes(bytes(out))
    return len(tris)


def export_3mf(parts: list[dict[str, Any]], path: str | Path) -> int:
    mats_xml = []
    objs_xml = []
    items_xml = []
    total_tris = 0
    for idx, p in enumerate(parts):
        col = str(p.get("color_hex", "#38bdf8")).upper()
        if not col.startswith("#"):
            col = "#" + col
        mats_xml.append(f'    <base name="{p["id"]}" displaycolor="{col}FF"/>')
        vs_xml = "\n".join(
            f'          <vertex x="{v[0]:.3f}" y="{v[1]:.3f}" z="{v[2]:.3f}"/>'
            for v in p["vertices"]
        )
        ts_xml = "\n".join(
            f'          <triangle v1="{t[0]}" v2="{t[1]}" v3="{t[2]}"/>'
            for t in p["triangles"]
        )
        total_tris += len(p["triangles"])
        oid = idx + 2
        objs_xml.append(
            f'    <object id="{oid}" name="{p["id"]}" type="model" pid="1" pindex="{idx}">\n'
            f'      <mesh>\n        <vertices>\n{vs_xml}\n        </vertices>\n'
            f'        <triangles>\n{ts_xml}\n        </triangles>\n      </mesh>\n    </object>'
        )
        items_xml.append(f'    <item objectid="{oid}"/>')

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '  <metadata name="Title">GaitExo 3D Engineering Builds</metadata>\n'
        '  <resources>\n    <basematerials id="1">\n'
        + "\n".join(mats_xml) + "\n    </basematerials>\n"
        + "\n".join(objs_xml) + "\n  </resources>\n  <build>\n"
        + "\n".join(items_xml) + "\n  </build>\n</model>\n"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)
    return total_tris


def export_step_ap214(parts: list[dict[str, Any]], path: str | Path) -> int:
    entities: list[str] = []
    eid = 1

    def add(expr: str) -> int:
        nonlocal eid
        cur = eid
        eid += 1
        entities.append(f"#{cur}={expr};")
        return cur

    ul = add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    ua = add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    us = add("(NAMED_UNIT(*)SOLID_ANGLE_UNIT()SI_UNIT($,.STERADIAN.))")
    unc = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-03),#{ul},'DISTANCE_ACCURACY_VALUE','mm')")
    ctx = add(
        f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{ul},#{ua},#{us}))REPRESENTATION_CONTEXT('GaitExo','3D'))"
    )
    breps: list[int] = []
    for p in parts:
        pt_ids = [add(f"CARTESIAN_POINT('',({v[0]:.3f},{v[1]:.3f},{v[2]:.3f}))") for v in p["vertices"]]
        vp_ids = [add(f"VERTEX_POINT('',#{pid})") for pid in pt_ids]
        face_ids: list[int] = []
        for i0, i1, i2 in p["triangles"]:
            loop = add(f"POLY_LOOP('',(#{pt_ids[i0]},#{pt_ids[i1]},#{pt_ids[i2]}))")
            bnd = add(f"FACE_OUTER_BOUND('',#{loop},.T.)")
            face_ids.append(add(f"FACE_SURFACE('',(#{bnd}),#{vp_ids[i0]},.T.)"))
        shell = add(f"CLOSED_SHELL('{p['id']}',({','.join('#' + str(x) for x in face_ids)}))")
        breps.append(add(f"FACETED_BREP('{p['id']}',#{shell})"))
    add(f"SHAPE_REPRESENTATION('GaitExo_3D_Engineering_Builds',({','.join('#' + str(x) for x in breps)}),#{ctx})")

    text = (
        "ISO-10303-21;\nHEADER;\n"
        "FILE_DESCRIPTION(('GaitExo Full-System 3D Engineering Builds — Concept AP214'),'2;1');\n"
        "FILE_NAME('assembly.step','2026-12-26T00:00:00',('gait-robotics-skills'),(''),'','','');\n"
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\nENDSEC;\nDATA;\n"
        + "\n".join(entities)
        + "\nENDSEC;\nEND-ISO-10303-21;\n"
    )
    Path(path).write_text(text, encoding="utf-8")
    return len(breps)


def export_glb(parts: list[dict[str, Any]], path: str | Path) -> int:
    """Write valid binary glTF 2.0 (.glb) with PBR materials (Z-up mm -> glTF Y-up m)."""
    bin_buf = bytearray()
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    meshes: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []
    total_tris = 0

    def _pad4(buf: bytearray, fill: bytes = b"\x00") -> None:
        rem = len(buf) % 4
        if rem:
            buf.extend(fill * (4 - rem))

    def _append_bv(raw: bytes, target: int) -> int:
        _pad4(bin_buf)
        off = len(bin_buf)
        bin_buf.extend(raw)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": off, "byteLength": len(raw), "target": target})
        return bv_idx

    for idx, p in enumerate(parts):
        hx = str(p.get("color_hex", "#38bdf8")).lstrip("#")
        if len(hx) < 6:
            hx = "38bdf8"
        r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
        cat = str(p.get("category", "")).lower()
        metallic = 0.78 if cat in ("actuator", "bearing", "frame") else (0.18 if cat == "electronics" else 0.08)
        roughness = 0.28 if cat in ("bearing", "actuator") else (0.42 if cat in ("frame", "tube") else 0.68)
        materials.append({
            "name": p["id"],
            "pbrMetallicRoughness": {
                "baseColorFactor": [round(r, 4), round(g, 4), round(b, 4), 1.0],
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
        })

        pos_bytes = bytearray()
        nrm_bytes = bytearray()
        idx_bytes = bytearray()
        min_v = [float("inf"), float("inf"), float("inf")]
        max_v = [float("-inf"), float("-inf"), float("-inf")]
        vs = p["vertices"]
        v_cursor = 0
        for i0, i1, i2 in p["triangles"]:
            # Convert Z-up mm -> glTF Y-up meters: (x, z, -y) * 0.001
            tri_m = [[vs[i][0] * 0.001, vs[i][2] * 0.001, -vs[i][1] * 0.001] for i in (i0, i1, i2)]
            n = _tri_normal(tri_m[0], tri_m[1], tri_m[2])
            for vx, vy, vz in tri_m:
                pos_bytes.extend(struct.pack("<3f", vx, vy, vz))
                nrm_bytes.extend(struct.pack("<3f", n[0], n[1], n[2]))
                idx_bytes.extend(struct.pack("<I", v_cursor))
                if vx < min_v[0]:
                    min_v[0] = vx
                if vy < min_v[1]:
                    min_v[1] = vy
                if vz < min_v[2]:
                    min_v[2] = vz
                if vx > max_v[0]:
                    max_v[0] = vx
                if vy > max_v[1]:
                    max_v[1] = vy
                if vz > max_v[2]:
                    max_v[2] = vz
                v_cursor += 1
            total_tris += 1

        bp = _append_bv(bytes(pos_bytes), 34962)
        bn = _append_bv(bytes(nrm_bytes), 34962)
        bi = _append_bv(bytes(idx_bytes), 34963)
        ap = len(accessors)
        accessors.append({"bufferView": bp, "componentType": 5126, "count": v_cursor, "type": "VEC3", "min": [round(x, 6) for x in min_v], "max": [round(x, 6) for x in max_v]})
        an = len(accessors)
        accessors.append({"bufferView": bn, "componentType": 5126, "count": v_cursor, "type": "VEC3"})
        ai = len(accessors)
        accessors.append({"bufferView": bi, "componentType": 5125, "count": v_cursor, "type": "SCALAR"})
        meshes.append({"name": p["id"], "primitives": [{"attributes": {"POSITION": ap, "NORMAL": an}, "indices": ai, "material": idx}]})
        nodes.append({"name": p["id"], "mesh": idx})

    _pad4(bin_buf)
    gltf = {
        "asset": {"version": "2.0", "generator": "gait-robot-3d-engineering-builds"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_buf)}],
    }
    json_bytes = bytearray(json.dumps(gltf, separators=(",", ":")).encode("utf-8"))
    _pad4(json_bytes, b" ")
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    glb = bytearray()
    glb.extend(struct.pack("<III", 0x46546C67, 2, total_len))
    glb.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))
    glb.extend(json_bytes)
    glb.extend(struct.pack("<II", len(bin_buf), 0x004E4942))
    glb.extend(bin_buf)
    Path(path).write_bytes(bytes(glb))
    return total_tris


def export_obj_mtl(parts: list[dict[str, Any]], obj_path: str | Path, mtl_path: str | Path) -> int:
    mtl_name = Path(mtl_path).name
    obj_lines = [f"# GaitExo 3D Engineering Builds OBJ (mm, Z-up)", f"mtllib {mtl_name}"]
    mtl_lines = ["# GaitExo PBR Material Library"]
    v_off = 1
    total_tris = 0
    for p in parts:
        hx = str(p.get("color_hex", "#38bdf8")).lstrip("#")
        if len(hx) < 6:
            hx = "38bdf8"
        r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
        mtl_lines += [f"newmtl {p['id']}", f"Kd {r:.4f} {g:.4f} {b:.4f}", "Ks 0.35 0.35 0.35", "Ns 42.0", ""]
        obj_lines += [f"o {p['id']}", f"usemtl {p['id']}"]
        for vx, vy, vz in p["vertices"]:
            obj_lines.append(f"v {vx:.3f} {vy:.3f} {vz:.3f}")
        for i0, i1, i2 in p["triangles"]:
            obj_lines.append(f"f {i0 + v_off} {i1 + v_off} {i2 + v_off}")
            total_tris += 1
        v_off += len(p["vertices"])
    Path(mtl_path).write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")
    Path(obj_path).write_text("\n".join(obj_lines) + "\n", encoding="utf-8")
    return total_tris


def export_bom_csv_and_guide(
    assembly: dict[str, Any], twin: dict[str, Any], csv_path: str | Path, md_path: str | Path
) -> None:
    md = [
        f"# {assembly['display_name']} — Assembly & Fabrication Guide",
        "",
        "> **CONCEPT — NOT FOR CONSTRUCTION / CLINICAL USE.** Verify all tolerances, fasteners, and loads in FreeCAD/CalculiX/Elmer/MuJoCo and accredited IEC 60601-1 / 80601-2-78 labs.",
        "",
        f"- **Parts:** `{assembly['part_count']}` (`structure: {assembly['layer_counts']['structure']}`, `outfitting: {assembly['layer_counts']['outfitting']}`, `interior: {assembly['layer_counts']['interior']}`, `cuff: {assembly['layer_counts']['cuff']}`)",
        f"- **Watertight Manifold:** `{assembly['all_watertight']}` · **Triangles:** `{assembly['total_triangles']}`",
        f"- **Patient / Total Mass:** `{twin['inputs']['patient_mass_kg']} kg` / `{twin['inputs']['total_mass_kg']} kg`",
        f"- **Static SF / Fatigue SF:** `{twin['component_fea']['sf_static']}` / `{twin['component_fea']['sf_fatigue_1e7']}`",
        f"- **Touch Temp / Limit:** `{twin['thermal_2d_section']['t_cuff_skin_c']} °C` / `41.0 °C`",
        "",
        "## Bill of Materials",
        "",
        "| Part ID | Layer | Material | Mass (kg) | Size X×Y×Z (mm) | Stress (MPa) | Temp (°C) | Fasteners |",
        "| :--- | :--- | :--- | ---: | :--- | ---: | ---: | :--- |",
    ]
    with Path(csv_path).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Part_ID", "Name", "Layer", "Category", "Material", "Mass_kg", "Size_X_mm", "Size_Y_mm", "Size_Z_mm", "Volume_cm3", "Watertight", "Stress_MPa", "Temp_C", "Contact_kPa", "Fasteners"])
        for p in assembly["parts"]:
            sz = p["metrics"]["size_mm"]
            w.writerow([
                p["id"], p["name"], p["layer"], p["category"], p["material"], p["mass_kg"],
                sz[0], sz[1], sz[2], p["metrics"]["volume_cm3"], p["metrics"]["watertight"],
                p["stress_mpa"], p["temp_c"], p["contact_kpa"], p["fasteners"],
            ])
            md.append(
                f"| `{p['id']}` | `{p['layer']}` | {p['material']} | {p['mass_kg']:.2f} | `{sz[0]:.0f}×{sz[1]:.0f}×{sz[2]:.0f}` | {p['stress_mpa']:.1f} | {p['temp_c']:.1f} | {p['fasteners']} |"
            )
    Path(md_path).write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build 3D digital-twin assembly & multi-physics summary JSON.")
    ap.add_argument("--profile", choices=list(PROFILES), default="complete_sci_12dof")
    ap.add_argument("--patient-mass-kg", type=float, default=100.0)
    ap.add_argument("--height-m", type=float, default=1.78)
    ap.add_argument("--terrain", choices=list(TERRAINS), default="stair_ascent")
    ap.add_argument("--ambient-c", type=float, default=25.0)
    ap.add_argument("--speed-ms", type=float, default=0.85)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    asm, twin = build_full_engineering_assembly(
        profile=args.profile,
        patient_mass_kg=args.patient_mass_kg,
        height_m=args.height_m,
        terrain=args.terrain,
        ambient_c=args.ambient_c,
        speed_ms=args.speed_ms,
    )
    export_binary_stl(asm["parts"], args.out_dir / "assembly.stl")
    export_3mf(asm["parts"], args.out_dir / "assembly.3mf")
    export_step_ap214(asm["parts"], args.out_dir / "assembly.step")
    export_glb(asm["parts"], args.out_dir / "assembly.glb")
    export_obj_mtl(asm["parts"], args.out_dir / "assembly.obj", args.out_dir / "assembly.mtl")
    export_bom_csv_and_guide(asm, twin, args.out_dir / "build_bom.csv", args.out_dir / "assembly_guide.md")
    (args.out_dir / "engineering_twin_report.json").write_text(json.dumps(twin, indent=2), encoding="utf-8")
    print(json.dumps({"part_count": asm["part_count"], "all_watertight": asm["all_watertight"], "total_triangles": asm["total_triangles"]}))


if __name__ == "__main__":
    main()
