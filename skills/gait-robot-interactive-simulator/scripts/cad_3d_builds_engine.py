#!/usr/bin/env python3
"""Parametric 3D Solid Mesh & Multi-Format Fabrication Exporter Engine.

Provides full "Build It" fabrication parity with Claude 3D Builds using
Python 3 standard library only (zero external packages):
  - Watertight closed-manifold solid primitives (mm, outward-oriented normals)
  - Parametric multi-part gait exoskeleton assemblies (12-DOF / 6-DOF / 2-DOF)
  - Live numeric spec overrides (pelvis width, tube OD, wall thickness, bore ID)
  - Real exporters:
      * Binary .STL (84 + 50 * N bytes)
      * Multi-color .3MF (Core Spec ZIP + XML, unit="millimeter")
      * ISO-10303-21 .STEP (AP214 faceted B-Rep closed shells)
      * Wavefront .OBJ + .MTL (named objects & materials)
      * Companion parametric CadQuery / build123d Python script
      * Printable scaled cutting & drilling template .SVG (100 mm ruler bar)
      * Step-by-step assembly_guide.md & build_bom.csv
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import struct
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


@dataclass
class PartMesh:
    id: str
    name: str
    category: str
    material: str
    color_hex: str
    mass_kg: float
    explode_vec_mm: Vec3
    stress_mpa: float
    temp_c: float
    fasteners: str
    vertices: list[Vec3]
    triangles: list[Tri]
    metrics: dict[str, Any] = field(default_factory=dict)


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _tri_normal(v0: Vec3, v1: Vec3, v2: Vec3) -> Vec3:
    n = _cross(_sub(v1, v0), _sub(v2, v0))
    mag = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    if mag <= 1e-12:
        return (0.0, 0.0, 1.0)
    return (n[0] / mag, n[1] / mag, n[2] / mag)


def _rotate_axis(x: float, y: float, z: float, axis: str) -> Vec3:
    """Right-handed det=+1 rotation mapping local Z onto target axis."""
    if axis == "z":
        return (x, y, z)
    if axis == "y":
        return (x, z, -y)
    if axis == "x":
        return (z, y, -x)
    raise ValueError(f"Unsupported axis '{axis}'; expected 'x', 'y', or 'z'.")


def _ensure_outward_winding(vertices: list[Vec3], triangles: list[Tri]) -> list[Tri]:
    vol6 = 0.0
    for i0, i1, i2 in triangles:
        vol6 += _dot(vertices[i0], _cross(vertices[i1], vertices[i2]))
    if vol6 < 0.0:
        return [(i0, i2, i1) for i0, i1, i2 in triangles]
    return triangles


def compute_mesh_metrics(vertices: list[Vec3], triangles: list[Tri]) -> dict[str, Any]:
    """Compute bounding box, signed volume (cm^3), and exact manifold edge check."""
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]
    mn = [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)]
    mx = [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)]
    sz = [round(mx[i] - mn[i], 2) for i in range(3)]
    vol6 = 0.0
    directed: dict[tuple[int, int], int] = {}
    for i0, i1, i2 in triangles:
        vol6 += _dot(vertices[i0], _cross(vertices[i1], vertices[i2]))
        for a, b in ((i0, i1), (i1, i2), (i2, i0)):
            directed[(a, b)] = directed.get((a, b), 0) + 1
    non_manifold = 0
    for (a, b), cnt in directed.items():
        if cnt != 1 or directed.get((b, a), 0) != 1:
            non_manifold += 1
    vol_mm3 = vol6 / 6.0
    return {
        "vertex_count": len(vertices),
        "triangle_count": len(triangles),
        "min_mm": mn,
        "max_mm": mx,
        "size_mm": sz,
        "center_mm": [round(0.5 * (mn[i] + mx[i]), 2) for i in range(3)],
        "volume_cm3": round(vol_mm3 / 1000.0, 3),
        "non_manifold_edges": non_manifold,
        "watertight": (non_manifold == 0 and vol_mm3 > 0.0),
    }


def make_box_mesh(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> tuple[list[Vec3], list[Tri]]:
    """Closed manifold axis-aligned rectangular box centered at (cx, cy, cz) in mm."""
    hx, hy, hz = abs(sx) * 0.5, abs(sy) * 0.5, abs(sz) * 0.5
    verts: list[Vec3] = [
        (round(cx - hx, 3), round(cy - hy, 3), round(cz - hz, 3)),  # 0
        (round(cx + hx, 3), round(cy - hy, 3), round(cz - hz, 3)),  # 1
        (round(cx + hx, 3), round(cy + hy, 3), round(cz - hz, 3)),  # 2
        (round(cx - hx, 3), round(cy + hy, 3), round(cz - hz, 3)),  # 3
        (round(cx - hx, 3), round(cy - hy, 3), round(cz + hz, 3)),  # 4
        (round(cx + hx, 3), round(cy - hy, 3), round(cz + hz, 3)),  # 5
        (round(cx + hx, 3), round(cy + hy, 3), round(cz + hz, 3)),  # 6
        (round(cx - hx, 3), round(cy + hy, 3), round(cz + hz, 3)),  # 7
    ]
    tris: list[Tri] = [
        (0, 2, 1), (0, 3, 2),  # -Z
        (4, 5, 6), (4, 6, 7),  # +Z
        (0, 1, 5), (0, 5, 4),  # -Y
        (2, 3, 7), (2, 7, 6),  # +Y
        (0, 4, 7), (0, 7, 3),  # -X
        (1, 2, 6), (1, 6, 5),  # +X
    ]
    tris = _ensure_outward_winding(verts, tris)
    return verts, tris


def make_cylinder_mesh(
    cx: float, cy: float, cz: float, radius: float, length: float, axis: str = "z", segments: int = 18
) -> tuple[list[Vec3], list[Tri]]:
    """Closed manifold solid cylinder centered at (cx, cy, cz) in mm."""
    r = max(0.5, float(radius))
    hl = max(0.5, float(length)) * 0.5
    n = max(8, int(segments))
    verts: list[Vec3] = []
    # Bottom ring: 0..n-1, Top ring: n..2n-1, Bottom center: 2n, Top center: 2n+1
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        rx, ry, rz = _rotate_axis(r * math.cos(ang), r * math.sin(ang), -hl, axis)
        verts.append((round(cx + rx, 3), round(cy + ry, 3), round(cz + rz, 3)))
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        rx, ry, rz = _rotate_axis(r * math.cos(ang), r * math.sin(ang), hl, axis)
        verts.append((round(cx + rx, 3), round(cy + ry, 3), round(cz + rz, 3)))
    bc_x, bc_y, bc_z = _rotate_axis(0.0, 0.0, -hl, axis)
    tc_x, tc_y, tc_z = _rotate_axis(0.0, 0.0, hl, axis)
    bc = len(verts)
    verts.append((round(cx + bc_x, 3), round(cy + bc_y, 3), round(cz + bc_z, 3)))
    tc = len(verts)
    verts.append((round(cx + tc_x, 3), round(cy + tc_y, 3), round(cz + tc_z, 3)))

    tris: list[Tri] = []
    for i in range(n):
        j = (i + 1) % n
        # Outer wall
        tris.append((i, j, n + j))
        tris.append((i, n + j, n + i))
        # Bottom cap (-z local)
        tris.append((bc, j, i))
        # Top cap (+z local)
        tris.append((tc, n + i, n + j))
    tris = _ensure_outward_winding(verts, tris)
    return verts, tris


def make_hollow_cylinder_mesh(
    cx: float, cy: float, cz: float, r_out: float, r_in: float, length: float, axis: str = "z", segments: int = 20
) -> tuple[list[Vec3], list[Tri]]:
    """Closed manifold hollow tube / bearing / annular PCB ring centered at (cx, cy, cz) in mm."""
    ro = max(1.0, float(r_out))
    ri = max(0.4, min(ro - 0.5, float(r_in)))
    hl = max(0.5, float(length)) * 0.5
    n = max(8, int(segments))
    verts: list[Vec3] = []
    # Rings: bo (0..n-1), to (n..2n-1), bi (2n..3n-1), ti (3n..4n-1)
    for z_loc, rad in ((-hl, ro), (hl, ro), (-hl, ri), (hl, ri)):
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            rx, ry, rz = _rotate_axis(rad * math.cos(ang), rad * math.sin(ang), z_loc, axis)
            verts.append((round(cx + rx, 3), round(cy + ry, 3), round(cz + rz, 3)))

    tris: list[Tri] = []
    for i in range(n):
        j = (i + 1) % n
        bo_i, bo_j = i, j
        to_i, to_j = n + i, n + j
        bi_i, bi_j = 2 * n + i, 2 * n + j
        ti_i, ti_j = 3 * n + i, 3 * n + j
        # Outer wall
        tris.append((bo_i, bo_j, to_j))
        tris.append((bo_i, to_j, to_i))
        # Inner wall (facing inward)
        tris.append((bi_i, ti_j, bi_j))
        tris.append((bi_i, ti_i, ti_j))
        # Top annulus
        tris.append((to_i, to_j, ti_j))
        tris.append((to_i, ti_j, ti_i))
        # Bottom annulus
        tris.append((bo_i, bi_j, bo_j))
        tris.append((bo_i, bi_i, bi_j))
    tris = _ensure_outward_winding(verts, tris)
    return verts, tris


def _make_part(
    pid: str,
    name: str,
    category: str,
    material: str,
    color_hex: str,
    mass_kg: float,
    explode_vec_mm: Vec3,
    stress_mpa: float,
    temp_c: float,
    fasteners: str,
    mesh: tuple[list[Vec3], list[Tri]],
) -> PartMesh:
    verts, tris = mesh
    return PartMesh(
        id=pid,
        name=name,
        category=category,
        material=material,
        color_hex=color_hex,
        mass_kg=round(mass_kg, 3),
        explode_vec_mm=explode_vec_mm,
        stress_mpa=round(stress_mpa, 1),
        temp_c=round(temp_c, 1),
        fasteners=fasteners,
        vertices=verts,
        triangles=tris,
        metrics=compute_mesh_metrics(verts, tris),
    )


def build_exoskeleton_assembly(
    profile: str = "complete_sci_12dof",
    patient_mass_kg: float = 100.0,
    height_m: float = 1.78,
    terrain: str = "stair_ascent",
    custom_specs: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Build a watertight multi-part solid CAD assembly (right-handed mm, Y-up vertical).

    Coordinate convention inside the 3D CAD viewer & exports:
      X: lateral (-Left / +Right)
      Y: vertical (0 = ground plane, +Y = upward toward pelvis)
      Z: anterior-posterior (+Z = forward walking direction)
    """
    cs = dict(custom_specs or {})
    h_mm = max(1400.0, min(2050.0, float(height_m) * 1000.0))
    mass = max(40.0, min(140.0, float(patient_mass_kg)))
    is_light = (profile == "lightweight_hip_2dof")
    is_full = (profile == "complete_sci_12dof")

    # Editable millimeter specs (Claude 3D Builds numeric editing)
    pelvis_w_mm = float(cs.get("pelvis_width_mm", round(0.195 * h_mm if not is_light else 0.175 * h_mm, 1)))
    thigh_l_mm = float(cs.get("thigh_length_mm", round(0.245 * h_mm if not is_light else 0.155 * h_mm, 1)))
    shank_l_mm = float(cs.get("shank_length_mm", round(0.246 * h_mm, 1)))
    foot_l_mm = float(cs.get("foot_length_mm", round(0.152 * h_mm, 1)))
    thigh_od_mm = float(cs.get("thigh_tube_od_mm", 38.0 if is_full else (34.0 if not is_light else 24.0)))
    wall_mm = float(cs.get("wall_thickness_mm", 3.0 if is_full else (2.5 if not is_light else 2.0)))
    bore_id_mm = float(cs.get("hollow_bore_id_mm", 26.0 if is_full else (22.0 if not is_light else 16.0)))
    thigh_id_mm = max(8.0, thigh_od_mm - 2.0 * wall_mm)
    shank_od_mm = max(16.0, thigh_od_mm - 4.0)
    shank_id_mm = max(6.0, shank_od_mm - 2.0 * max(1.8, wall_mm - 0.5))

    # Ground-referenced vertical heights (mm)
    foot_h_mm = 18.0
    ankle_y = foot_h_mm + 68.0
    knee_y = ankle_y + shank_l_mm
    hip_y = knee_y + thigh_l_mm
    half_pw = pelvis_w_mm * 0.5

    # Analytical stress & temperature scale factors (strictly tagged as pre-checks!)
    load_mult = (mass / 100.0) * (1.35 if terrain == "stair_ascent" else (1.18 if terrain == "ramp_10deg" else 1.0))
    od_m, id_m = thigh_od_mm * 1e-3, thigh_id_mm * 1e-3
    i_m4 = max(1e-12, math.pi * (od_m**4 - id_m**4) / 64.0)
    tube_stress_mpa = round((mass * 9.81 * 0.28 * 0.42 * (od_m * 0.5) / i_m4) * 1e-6 * 1.45 * (1.3 if terrain == "stair_ascent" else 1.0), 1)
    act_temp_c = round((25.0 + (11.2 if is_full else (8.8 if not is_light else 5.4)) * (load_mult**1.12)) + 26.0, 1)
    pcb_temp_c = round(act_temp_c - 7.5, 1)
    skin_temp_c = round(25.0 + (7.4 if is_full else (5.5 if not is_light else 3.4)) * ((mass / 100.0) ** 1.15) * (1.18 if is_full else 1.32), 1)

    parts: list[PartMesh] = []

    # 1. Central Pelvis Frame, Battery & PelvicHub-8L PCB
    parts.append(_make_part(
        "pelvis_frame", "Pelvis Structural Bridge", "frame",
        "Al 7075-T651 / CFRP", "#38bdf8",
        2.8 if is_full else (1.9 if not is_light else 0.72),
        (0.0, 45.0, -40.0), tube_stress_mpa * 0.72, 28.5, "8x M6 ISO 4762 (10 Nm, Loctite 243)",
        make_box_mesh(0.0, hip_y + 12.0, -48.0, pelvis_w_mm + 46.0, 56.0, 74.0),
    ))
    parts.append(_make_part(
        "battery_pack", "Battery Pack (LiFePO4/Li-Ion)", "power",
        "48V 15S4P LiFePO4" if not is_light else "24V 7S2P Li-Ion",
        "#ef4444",
        3.85 if is_full else (2.45 if not is_light else 0.58),
        (0.0, 75.0, -155.0), 18.0, 31.2, "4x M5 Captive Thumb-Lock + XT90-S",
        make_box_mesh(0.0, hip_y + 92.0, -118.0, min(260.0, pelvis_w_mm * 0.80), 158.0 if not is_light else 76.0, 72.0 if not is_light else 48.0),
    ))
    parts.append(_make_part(
        "pelvic_hub_pcb", "PelvicHub-8L Main PCB (2xMOPP)", "electronics",
        "FR-4 8L 2oz Cu" if is_full else ("FR-4 6L 2oz Cu" if not is_light else "FR-4 4L 2oz Cu"),
        "#22c55e",
        0.34 if is_full else (0.24 if not is_light else 0.09),
        (0.0, 55.0, -95.0), 12.0, pcb_temp_c, "6x M3 Hex Standoffs (5 mm hex, 2.89 mm keepout)",
        make_box_mesh(0.0, hip_y + 84.0, -72.0, min(132.0, pelvis_w_mm * 0.55), 92.0 if not is_light else 46.0, 14.0),
    ))

    # 2. Bilateral Legs
    for side, sgn in (("l", -1.0), ("r", 1.0)):
        sx = sgn * (half_pw + 26.0)
        tag = "L" if side == "l" else "R"

        # Hip QDD Actuator + THK Bearing + Annular JointRing-6L PCB
        act_ro = 54.0 if is_full else (46.0 if not is_light else 36.0)
        act_ri = bore_id_mm * 0.5
        parts.append(_make_part(
            f"hip_actuator_{side}", f"{tag} Hip QDD Actuator", "actuator",
            "Al 7075 + NdFeB N42SH", "#f59e0b",
            1.65 if is_full else (1.15 if not is_light else 0.38),
            (sgn * 95.0, 10.0, 0.0), tube_stress_mpa * 0.85, act_temp_c, "6x M5 SHCS (6.0 Nm)",
            make_hollow_cylinder_mesh(sx, hip_y, 0.0, act_ro, act_ri, 46.0 if not is_light else 34.0, axis="x", segments=20),
        ))
        parts.append(_make_part(
            f"hip_bearing_thk_{side}", f"{tag} Hip THK RB Crossed-Roller", "bearing",
            "SUJ2 Bearing Steel (ISO 281)", "#cbd5e1",
            0.38 if not is_light else 0.12,
            (sgn * 145.0, 10.0, 0.0), tube_stress_mpa * 0.65, skin_temp_c + 4.0, "Precision Clamp Ring (H7/g6)",
            make_hollow_cylinder_mesh(sx + sgn * 28.0, hip_y, 0.0, act_ro * 0.82, act_ri + 2.0, 14.0, axis="x", segments=20),
        ))
        parts.append(_make_part(
            f"hip_jointring_pcb_{side}", f"{tag} Hip JointRing-6L PCB", "electronics",
            "FR-4 6L 3oz Cu (OD86/ID26)", "#10b981",
            0.09,
            (sgn * 190.0, 10.0, 0.0), 10.0, pcb_temp_c, "6x M3 Brass Standoffs",
            make_hollow_cylinder_mesh(sx + sgn * 42.0, hip_y, 0.0, min(43.0, act_ro * 0.80), act_ri, 6.0, axis="x", segments=20),
        ))

        # Thigh tube + pHRI cuff
        thigh_cy = hip_y - thigh_l_mm * 0.5
        parts.append(_make_part(
            f"thigh_tube_{side}", f"{tag} Thigh Structural Tube", "structure",
            "T700 CFRP Hollow Tube" if not is_light else "Al 7075-T6 Tube",
            "#0ea5e9",
            0.52 if not is_light else 0.18,
            (sgn * 65.0, 0.0, 18.0), tube_stress_mpa, skin_temp_c, "2x Split-Collar M5 Clamp (5.5 Nm)",
            make_hollow_cylinder_mesh(sx, thigh_cy, 0.0, thigh_od_mm * 0.5, thigh_id_mm * 0.5, thigh_l_mm - 36.0, axis="y", segments=16),
        ))
        parts.append(_make_part(
            f"thigh_cuff_{side}", f"{tag} Thigh pHRI Interface Cuff", "cuff",
            "PA12 MJF + Medical EVA", "#64748b",
            0.34 if not is_light else 0.16,
            (sgn * 35.0, -10.0, 75.0), 14.0, skin_temp_c, "Cam-Ratchet / Twin-Tab Quick-Release Strap",
            make_box_mesh(sx * 0.82, thigh_cy - 18.0, 26.0, 72.0, 68.0, 92.0),
        ))

        if not is_light:
            # Knee QDD + Annular PCB
            k_ro = 49.0 if is_full else 42.0
            parts.append(_make_part(
                f"knee_actuator_{side}", f"{tag} Knee QDD Actuator", "actuator",
                "Al 7075 + NdFeB N42SH", "#f59e0b",
                1.48 if is_full else 1.05,
                (sgn * 100.0, -25.0, 0.0), tube_stress_mpa * 0.92, act_temp_c + 2.0, "6x M5 SHCS (6.0 Nm)",
                make_hollow_cylinder_mesh(sx, knee_y, 8.0, k_ro, act_ri, 42.0, axis="x", segments=20),
            ))
            parts.append(_make_part(
                f"knee_jointring_pcb_{side}", f"{tag} Knee JointRing-6L PCB", "electronics",
                "FR-4 6L 3oz Cu", "#10b981",
                0.085,
                (sgn * 165.0, -25.0, 0.0), 10.0, pcb_temp_c + 1.5, "6x M3 Brass Standoffs",
                make_hollow_cylinder_mesh(sx + sgn * 32.0, knee_y, 8.0, min(43.0, k_ro * 0.86), act_ri, 6.0, axis="x", segments=20),
            ))
            # Shank tube + pHRI cuff
            shank_cy = knee_y - shank_l_mm * 0.5
            parts.append(_make_part(
                f"shank_tube_{side}", f"{tag} Shank Structural Tube", "structure",
                "T700 CFRP Hollow Tube", "#0ea5e9",
                0.44,
                (sgn * 65.0, -45.0, 18.0), tube_stress_mpa * 0.78, skin_temp_c - 1.5, "2x Split-Collar M5 Clamp (5.5 Nm)",
                make_hollow_cylinder_mesh(sx, shank_cy, 4.0, shank_od_mm * 0.5, shank_id_mm * 0.5, shank_l_mm - 36.0, axis="y", segments=16),
            ))
            parts.append(_make_part(
                f"shank_cuff_{side}", f"{tag} Shank pHRI Interface Cuff", "cuff",
                "PA12 MJF + Medical EVA", "#64748b",
                0.28,
                (sgn * 35.0, -50.0, 70.0), 11.0, skin_temp_c - 2.0, "Cam-Ratchet / Quick-Release Strap",
                make_box_mesh(sx * 0.84, shank_cy - 10.0, 22.0, 66.0, 60.0, 82.0),
            ))
            # Ankle actuator (12-DOF active) & Foot GRF insole plate
            if is_full:
                parts.append(_make_part(
                    f"ankle_actuator_{side}", f"{tag} Ankle QDD Actuator", "actuator",
                    "Al 7075 + NdFeB N42SH", "#f59e0b",
                    0.92,
                    (sgn * 95.0, -65.0, 0.0), tube_stress_mpa * 0.62, act_temp_c - 4.0, "6x M4 SHCS (3.0 Nm)",
                    make_hollow_cylinder_mesh(sx, ankle_y, 0.0, 38.0, 10.0, 36.0, axis="x", segments=18),
                ))
            parts.append(_make_part(
                f"foot_grf_insole_{side}", f"{tag} Foot Plate & 4-Ch GRF PCB", "electronics",
                "CFRP Sole + FR-4 4L Load Bridge", "#22c55e",
                0.56,
                (sgn * 45.0, -90.0, 25.0), 42.0, 27.5, "4x M4 Countersunk Ti Screws",
                make_box_mesh(sx * 0.90, foot_h_mm * 0.5, foot_l_mm * 0.28, 96.0, foot_h_mm, foot_l_mm),
            ))

    total_mass = round(sum(p.mass_kg for p in parts), 2)
    total_tris = sum(p.metrics["triangle_count"] for p in parts)
    all_watertight = all(p.metrics["watertight"] for p in parts)

    return {
        "engine_version": "1.31.0",
        "profile": profile,
        "terrain": terrain,
        "patient_mass_kg": round(mass, 1),
        "height_mm": round(h_mm, 1),
        "specs_mm": {
            "pelvis_width_mm": round(pelvis_w_mm, 1),
            "thigh_length_mm": round(thigh_l_mm, 1),
            "shank_length_mm": round(shank_l_mm, 1),
            "foot_length_mm": round(foot_l_mm, 1),
            "thigh_tube_od_mm": round(thigh_od_mm, 1),
            "thigh_tube_id_mm": round(thigh_id_mm, 1),
            "wall_thickness_mm": round(wall_mm, 2),
            "hollow_bore_id_mm": round(bore_id_mm, 1),
            "shank_tube_od_mm": round(shank_od_mm, 1),
        },
        "total_parts": len(parts),
        "total_triangles": total_tris,
        "total_mass_kg": total_mass,
        "all_watertight": all_watertight,
        "verification_status": "concept_parametric_solid_precheck_verify_in_freecad_calculix_and_lab",
        "parts": [asdict(p) for p in parts],
    }


def export_binary_stl(parts: list[dict[str, Any]], path: str | Path) -> int:
    """Write standard watertight binary STL (80-byte header + uint32 count + 50 B/tri)."""
    all_tris: list[tuple[Vec3, Vec3, Vec3, Vec3]] = []
    for p in parts:
        vs = p["vertices"]
        for i0, i1, i2 in p["triangles"]:
            v0, v1, v2 = vs[i0], vs[i1], vs[i2]
            all_tris.append((_tri_normal(v0, v1, v2), v0, v1, v2))
    header = b"GaitExo 3D Builds Binary STL (mm) - CONCEPT NOT FOR CLINICAL USE".ljust(80, b" ")
    buf = bytearray(header)
    buf += struct.pack("<I", len(all_tris))
    for n, v0, v1, v2 in all_tris:
        buf += struct.pack(
            "<12fH",
            n[0], n[1], n[2],
            v0[0], v0[1], v0[2],
            v1[0], v1[1], v1[2],
            v2[0], v2[1], v2[2],
            0,
        )
    Path(path).write_bytes(bytes(buf))
    return len(all_tris)


def export_3mf(parts: list[dict[str, Any]], path: str | Path) -> None:
    """Write valid multi-color 3MF Core Specification ZIP archive (unit='millimeter')."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>\n'
    )
    base_mats = []
    objects_xml = []
    build_items = []
    for idx, p in enumerate(parts):
        col = p["color_hex"].upper()
        if not col.startswith("#"):
            col = "#" + col
        if len(col) == 7:
            col = col + "FF"
        base_mats.append(f'      <base name="{html.escape(p["id"])}" displaycolor="{col}"/>')
        oid = idx + 2
        v_lines = [f'          <vertex x="{v[0]:.3f}" y="{v[1]:.3f}" z="{v[2]:.3f}"/>' for v in p["vertices"]]
        t_lines = [f'          <triangle v1="{t[0]}" v2="{t[1]}" v3="{t[2]}"/>' for t in p["triangles"]]
        objects_xml.append(
            f'    <object id="{oid}" name="{html.escape(p["name"])}" type="model" pid="1" pindex="{idx}">\n'
            f'      <mesh>\n        <vertices>\n' + "\n".join(v_lines) + "\n        </vertices>\n"
            f'        <triangles>\n' + "\n".join(t_lines) + "\n        </triangles>\n      </mesh>\n    </object>"
        )
        build_items.append(f'    <item objectid="{oid}"/>')

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '  <metadata name="Title">GaitExo 3D Builds Concept Assembly</metadata>\n'
        '  <resources>\n'
        '    <basematerials id="1">\n' + "\n".join(base_mats) + '\n    </basematerials>\n'
        + "\n".join(objects_xml) + '\n'
        '  </resources>\n'
        '  <build>\n' + "\n".join(build_items) + '\n  </build>\n'
        '</model>\n'
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)


def export_obj_and_mtl(parts: list[dict[str, Any]], obj_path: str | Path, mtl_path: str | Path) -> None:
    """Write Wavefront .OBJ with named objects/materials and matching .MTL."""
    mtl_p = Path(mtl_path)
    mtl_lines = ["# GaitExo 3D Builds Material Library (mm)"]
    obj_lines = [
        "# GaitExo 3D Builds Assembly (millimeters, right-handed Y-up)",
        f"mtllib {mtl_p.name}",
    ]
    v_offset = 1
    for p in parts:
        hx = p["color_hex"].lstrip("#")
        r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
        mtl_lines.append(f"newmtl {p['id']}")
        mtl_lines.append(f"Kd {r:.4f} {g:.4f} {b:.4f}")
        mtl_lines.append("Ks 0.25 0.25 0.25")
        mtl_lines.append("Ns 32.0")
        obj_lines.append(f"o {p['id']}")
        obj_lines.append(f"usemtl {p['id']}")
        for v in p["vertices"]:
            obj_lines.append(f"v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}")
        for i0, i1, i2 in p["triangles"]:
            obj_lines.append(f"f {i0 + v_offset} {i1 + v_offset} {i2 + v_offset}")
        v_offset += len(p["vertices"])
    mtl_p.write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")
    Path(obj_path).write_text("\n".join(obj_lines) + "\n", encoding="utf-8")


def export_step_ap214(parts: list[dict[str, Any]], path: str | Path) -> None:
    """Write valid ISO-10303-21 AP214 STEP assembly with per-part CLOSED_SHELL / FACETED_BREP."""
    entities: list[str] = []
    eid = 1

    def add(expr: str) -> int:
        nonlocal eid
        cur = eid
        entities.append(f"#{cur}={expr};")
        eid += 1
        return cur

    # Minimal valid AP214 product & unit context
    u_len = add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    u_ang = add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    u_sol = add("(NAMED_UNIT(*)SOLID_ANGLE_UNIT()SI_UNIT($,.STERADIAN.))")
    unc = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-03),#{u_len},'DISTANCE_ACCURACY_VALUE','mm')")
    ctx = add(
        f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{u_len},#{u_ang},#{u_sol}))REPRESENTATION_CONTEXT('Context','3D'))"
    )
    app = add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{app})")
    pctx = add(f"PRODUCT_CONTEXT('',#{app},'mechanical')")
    prod = add(f"PRODUCT('GaitExo_3D_Builds','GaitExo_3D_Builds','Concept Exoskeleton Assembly',(#{pctx}))")
    pdf = add(f"PRODUCT_DEFINITION_FORMATION('1.31.0','',#{prod})")
    pdctx = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{app},'design')")
    pdef = add(f"PRODUCT_DEFINITION('design','',#{pdf},#{pdctx})")
    pds = add(f"PRODUCT_DEFINITION_SHAPE('','',#{pdef})")

    brep_ids: list[int] = []
    for p in parts:
        pt_ids = [add(f"CARTESIAN_POINT('',({v[0]:.3f},{v[1]:.3f},{v[2]:.3f}))") for v in p["vertices"]]
        vp_ids = [add(f"VERTEX_POINT('',#{pid})") for pid in pt_ids]
        face_ids: list[int] = []
        edge_cache: dict[tuple[int, int], int] = {}
        for i0, i1, i2 in p["triangles"]:
            # Create closed poly loop -> face bound -> advanced face via planar faceted brep
            lp = add(f"POLY_LOOP('',(#{pt_ids[i0]},#{pt_ids[i1]},#{pt_ids[i2]}))")
            fb = add(f"FACE_OUTER_BOUND('',#{lp},.T.)")
            face_ids.append(add(f"FACE_SURFACE('',(#{fb}),#{vp_ids[i0]},.T.)"))
        shell = add(f"CLOSED_SHELL('{p['id']}',({','.join('#' + str(f) for f in face_ids)}))")
        brep_ids.append(add(f"FACETED_BREP('{p['id']}',#{shell})"))
        del edge_cache  # kept minimal & fast

    sr = add(f"SHAPE_REPRESENTATION('GaitExo_Assembly',({','.join('#' + str(b) for b in brep_ids)}),#{ctx})")
    add(f"SHAPE_DEFINITION_REPRESENTATION(#{pds},#{sr})")

    step_txt = (
        "ISO-10303-21;\n"
        "HEADER;\n"
        "FILE_DESCRIPTION(('GaitExo 3D Builds Concept Faceted B-Rep Assembly (mm)'),'2;1');\n"
        "FILE_NAME('assembly.step','2026-12-26T00:00:00',('gait-robotics-skills'),(''),'','','');\n"
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\n"
        "ENDSEC;\n"
        "DATA;\n"
        + "\n".join(entities)
        + "\nENDSEC;\n"
        "END-ISO-10303-21;\n"
    )
    Path(path).write_text(step_txt, encoding="utf-8")


def export_parametric_cad_script(assembly: dict[str, Any], path: str | Path) -> None:
    """Emit companion parametric CadQuery/build123d script matching the exact edited specs."""
    sp = assembly["specs_mm"]
    code = f'''#!/usr/bin/env python3
"""Parametric NURBS CAD Companion Script (CadQuery / build123d) — CONCEPT.

Generated by gait-robot-interactive-simulator/scripts/cad_3d_builds_engine.py v{assembly["engine_version"]}.
Profile: {assembly["profile"]} | Patient Mass: {assembly["patient_mass_kg"]} kg | Terrain: {assembly["terrain"]}
"""

# Parametric dimensions (mm) — edit and re-run inside FreeCAD / CadQuery / build123d
PELVIS_WIDTH_MM = {sp["pelvis_width_mm"]}
THIGH_LENGTH_MM = {sp["thigh_length_mm"]}
SHANK_LENGTH_MM = {sp["shank_length_mm"]}
FOOT_LENGTH_MM = {sp["foot_length_mm"]}
THIGH_TUBE_OD_MM = {sp["thigh_tube_od_mm"]}
THIGH_TUBE_ID_MM = {sp["thigh_tube_id_mm"]}
WALL_THICKNESS_MM = {sp["wall_thickness_mm"]}
HOLLOW_BORE_ID_MM = {sp["hollow_bore_id_mm"]}


def build_with_cadquery():
    import cadquery as cq  # type: ignore

    pelvis = cq.Workplane("XY").box(PELVIS_WIDTH_MM + 46.0, 74.0, 56.0)
    thigh_tube = (
        cq.Workplane("XY")
        .circle(THIGH_TUBE_OD_MM * 0.5)
        .circle(THIGH_TUBE_ID_MM * 0.5)
        .extrude(THIGH_LENGTH_MM - 36.0)
    )
    joint_ring_pcb = (
        cq.Workplane("YZ")
        .circle(43.0)
        .circle(HOLLOW_BORE_ID_MM * 0.5)
        .extrude(1.6)
    )
    return {{"pelvis": pelvis, "thigh_tube": thigh_tube, "joint_ring_pcb": joint_ring_pcb}}


if __name__ == "__main__":
    print("Run inside a CadQuery/FreeCAD environment to export true NURBS AP242 STEP solids.")
'''
    Path(path).write_text(code, encoding="utf-8")


def export_cutting_drilling_template_svg(assembly: dict[str, Any], path: str | Path) -> str:
    """Write printable scaled cutting & drilling template SVG with 100 mm verification ruler."""
    sp = assembly["specs_mm"]
    px_per_mm = 2.0  # 100 mm bar = 200 SVG px
    thigh_cut = max(80.0, sp["thigh_length_mm"] - 36.0)
    shank_cut = max(80.0, sp["shank_length_mm"] - 36.0)
    ring_od = 86.0
    ring_id = sp["hollow_bore_id_mm"]

    drill_holes = []
    for k in range(6):
        ang = math.radians(k * 60.0)
        hx = 300.0 + (39.5 * px_per_mm) * math.cos(ang)
        hy = 340.0 + (39.5 * px_per_mm) * math.sin(ang)
        drill_holes.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="3.4" fill="#07111f" stroke="#22d3ee" stroke-width="1.5"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 720" width="1200" height="720">
  <rect width="1200" height="720" fill="#ffffff"/>
  <rect x="18" y="18" width="1164" height="684" fill="none" stroke="#0f172a" stroke-width="2"/>
  <text x="40" y="54" fill="#0f172a" font-size="22" font-weight="bold" font-family="sans-serif">PRINTABLE CUTTING &amp; DRILLING TEMPLATES — {html.escape(assembly['profile'])}</text>
  <text x="40" y="78" fill="#b45309" font-size="13" font-weight="bold" font-family="monospace">CONCEPT — VERIFY 100 mm SCALE BAR WITH CALIPER BEFORE CUTTING OR DRILLING</text>

  <!-- 100 mm Calibration Ruler Bar -->
  <rect x="40" y="102" width="200" height="16" fill="#0f172a"/>
  <line x1="40" y1="98" x2="40" y2="128" stroke="#0f172a" stroke-width="2"/>
  <line x1="140" y1="102" x2="140" y2="124" stroke="#ffffff" stroke-width="1.5"/>
  <line x1="240" y1="98" x2="240" y2="128" stroke="#0f172a" stroke-width="2"/>
  <text x="140" y="142" fill="#0f172a" font-size="12" text-anchor="middle" font-family="monospace">100 mm REFERENCE BAR (2 px/mm)</text>

  <!-- Annular JointRing-6L Drill Template -->
  <text x="300" y="210" fill="#0f172a" font-size="15" font-weight="bold" text-anchor="middle" font-family="monospace">JointRing-6L / Actuator Flange (Ø{ring_od:.0f} / ID Ø{ring_id:.0f} mm)</text>
  <circle cx="300" cy="340" r="{ring_od * px_per_mm * 0.5:.1f}" fill="#f1f5f9" stroke="#0f172a" stroke-width="2"/>
  <circle cx="300" cy="340" r="{ring_id * px_per_mm * 0.5:.1f}" fill="#ffffff" stroke="#0284c7" stroke-width="2" stroke-dasharray="6,3"/>
  <circle cx="300" cy="340" r="{39.5 * px_per_mm:.1f}" fill="none" stroke="#64748b" stroke-width="1" stroke-dasharray="4,4"/>
  {''.join(drill_holes)}
  <text x="300" y="458" fill="#334155" font-size="12" text-anchor="middle" font-family="monospace">6× M3 (Ø3.2 mm) on PCD Ø79 mm</text>

  <!-- CFRP Tube Cut-Length Guides -->
  <text x="580" y="210" fill="#0f172a" font-size="15" font-weight="bold" font-family="monospace">TUBE CUT-LENGTH &amp; CLAMP TEMPLATES</text>
  <rect x="580" y="240" width="{min(540.0, thigh_cut * 1.1):.1f}" height="46" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
  <text x="595" y="268" fill="#0f172a" font-size="13" font-family="monospace">THIGH TUBE (×2): L = {thigh_cut:.1f} mm · OD {sp['thigh_tube_od_mm']:.1f} / ID {sp['thigh_tube_id_mm']:.1f} mm</text>
  <rect x="580" y="314" width="{min(540.0, shank_cut * 1.1):.1f}" height="42" fill="#e0f2fe" stroke="#0284c7" stroke-width="2"/>
  <text x="595" y="340" fill="#0f172a" font-size="13" font-family="monospace">SHANK TUBE (×2): L = {shank_cut:.1f} mm · OD {sp['shank_tube_od_mm']:.1f} mm</text>

  <!-- Pelvis Bracket Hole Pattern -->
  <text x="580" y="420" fill="#0f172a" font-size="15" font-weight="bold" font-family="monospace">PELVIS BRIDGE HOLE PATTERN (W = {sp['pelvis_width_mm']:.1f} mm)</text>
  <rect x="580" y="440" width="520" height="120" rx="10" fill="#f8fafc" stroke="#0f172a" stroke-width="2"/>
  <circle cx="630" cy="470" r="6" fill="#0f172a"/>
  <circle cx="630" cy="530" r="6" fill="#0f172a"/>
  <circle cx="1050" cy="470" r="6" fill="#0f172a"/>
  <circle cx="1050" cy="530" r="6" fill="#0f172a"/>
  <text x="840" y="505" fill="#334155" font-size="13" text-anchor="middle" font-family="monospace">4× M6 ISO 4762 (10.0 Nm + Loctite 243)</text>

  <text x="40" y="666" fill="#475569" font-size="12" font-family="monospace">Print at 100% scale ("Actual Size") — Do NOT select "Fit to Page".</text>
</svg>
"""
    Path(path).write_text(svg, encoding="utf-8")
    return svg


def export_assembly_guide_and_bom(assembly: dict[str, Any], md_path: str | Path, csv_path: str | Path) -> None:
    """Write step-by-step mechanical/electrical/safety assembly guide + BOM CSV."""
    sp = assembly["specs_mm"]
    md_lines = [
        f"# Assembly Guide — `{assembly['profile']}` (`v{assembly['engine_version']}`)",
        "",
        "> **CONCEPT PROTOTYPE GUIDE — NOT CERTIFIED FOR CLINICAL/HUMAN USE.** Complete CalculiX FEA, HIL dynamometer testing, and accredited `IEC 60601-1 / 80601-2-78` checks before human wear.",
        "",
        f"- **Patient Load Design Point:** `{assembly['patient_mass_kg']} kg` · **Height:** `{assembly['height_m'] if 'height_m' in assembly else assembly['height_mm']/1000:.2f} m` · **Terrain:** `{assembly['terrain']}`",
        f"- **Total Parts:** `{assembly['total_parts']}` · **Watertight Manifold:** `{assembly['all_watertight']}` · **Total Exo Mass:** `{assembly['total_mass_kg']} kg`",
        f"- **Key Specs:** Pelvis `{sp['pelvis_width_mm']} mm`, Thigh Tube `OD {sp['thigh_tube_od_mm']} / ID {sp['thigh_tube_id_mm']} mm`, Hollow Bore `Ø{sp['hollow_bore_id_mm']} mm`",
        "",
        "## Step-by-Step Build Instructions",
        "",
        "1. **Cut & Deburr Structural Tubes:** Verify `100 mm` ruler bar on `cutting_drilling_templates.svg`. Cut CFRP/Al tubes squarely and seal CFRP cut ends with epoxy resin (wear PPE/respirator for carbon dust).",
        "2. **Mount Pelvis Frame & Battery Cradle:** Fasten `pelvis_frame` using `8× M6 ISO 4762` bolts torqued to **`10.0 Nm`** with **Loctite 243**.",
        "3. **Install PelvicHub-8L PCB:** Mount on `6× M3` (`5 mm` hex) standoffs verifying **`>= 2.89 mm`** corner keepout from live traces. Check `2×MOPP` milled isolation slot is clean and dry.",
        "4. **Press & Bolt QDD Actuators + THK Crossed-Roller Bearings:** Check H7/g6 bearing seats cleanly; torque `6× M5 SHCS` to **`6.0 Nm`** in a star pattern. Confirm hollow bore (`Ø{:.0f} mm`) has zero burrs.".format(sp["hollow_bore_id_mm"]),
        "5. **Mount Annular JointRing-6L PCBs:** Secure with `6× M3` brass standoffs; route phase/CAN/EtherCAT harness cleanly through the hollow bore with PTFE sleeve chafing protection.",
        "6. **Clamp Thigh/Shank Tubes & pHRI Cuffs:** Align left/right joint axes within `±0.5°`; torque split-collar M5 clamps to **`5.5 Nm`** and install cam-ratchet/EVA patient cuffs.",
        "7. **Install Foot GRF Load Plates & Check Polarity:** Secure `4× M4` countersunk Ti screws; verify 4-channel Wheatstone bridge polarity and zero-offset before energizing.",
        "8. **First Power-On & Hardware STO Safety Test:** Power via current-limited bench PSU FIRST (`48 V / 2 A`). Confirm dual-channel Hardware E-Stop/STO immediately cuts gate drive power independent of MCU firmware (`<= 5 ms`).",
        "",
        "## Fastener & Subsystem Table",
        "",
        "| Part ID | Material | Mass (kg) | Size (mm) | Fasteners / Torque |",
        "| :--- | :--- | :---: | :---: | :--- |",
    ]
    with Path(csv_path).open("w", newline="", encoding="utf-8") as cf:
        w = csv.writer(cf)
        w.writerow(["Part_ID", "Name", "Category", "Material", "Mass_kg", "Size_X_mm", "Size_Y_mm", "Size_Z_mm", "Volume_cm3", "Watertight", "Est_Stress_MPa", "Est_Temp_C", "Fasteners"])
        for p in assembly["parts"]:
            sz = p["metrics"]["size_mm"]
            w.writerow([
                p["id"], p["name"], p["category"], p["material"], p["mass_kg"],
                sz[0], sz[1], sz[2], p["metrics"]["volume_cm3"], p["metrics"]["watertight"],
                p["stress_mpa"], p["temp_c"], p["fasteners"],
            ])
            md_lines.append(
                f"| `{p['id']}` | {p['material']} | {p['mass_kg']:.2f} | `{sz[0]}×{sz[1]}×{sz[2]}` | {p['fasteners']} |"
            )
    Path(md_path).write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def export_glb(parts: list[dict[str, Any]], path: str | Path) -> int:
    """Write valid binary glTF 2.0 (.glb) with per-part PBR materials (mm -> meters)."""
    bin_buf = bytearray()
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    meshes: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []
    total_tris = 0

    def _pad4(b: bytearray, fill: bytes = b"\x00") -> None:
        rem = len(b) % 4
        if rem:
            b += fill * (4 - rem)

    def _append_bv(raw: bytes, target: int) -> int:
        nonlocal bin_buf
        _pad4(bin_buf)
        off = len(bin_buf)
        bin_buf += raw
        bv_idx = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": off,
            "byteLength": len(raw),
            "target": target,
        })
        return bv_idx

    for idx, p in enumerate(parts):
        hx = str(p.get("color_hex", "#38bdf8")).lstrip("#")
        if len(hx) < 6:
            hx = "38bdf8"
        r, g, b = int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0
        cat = str(p.get("category", "")).lower()
        metallic = 0.78 if cat in ("actuator", "bearing", "frame") else (0.18 if cat in ("electronics",) else 0.08)
        roughness = 0.28 if cat in ("bearing", "actuator") else (0.42 if cat in ("frame", "structure") else 0.68)
        materials.append({
            "name": p["id"],
            "pbrMetallicRoughness": {
                "baseColorFactor": [round(r, 4), round(g, 4), round(b, 4), 1.0],
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
        })

        # Unroll triangles so every face has crisp CAD normal lighting
        pos_bytes = bytearray()
        nrm_bytes = bytearray()
        idx_bytes = bytearray()
        min_v = [float("inf"), float("inf"), float("inf")]
        max_v = [float("-inf"), float("-inf"), float("-inf")]
        vs = p["vertices"]
        v_cursor = 0
        for i0, i1, i2 in p["triangles"]:
            v0, v1, v2 = vs[i0], vs[i1], vs[i2]
            n = _tri_normal(v0, v1, v2)
            for vx, vy, vz in (v0, v1, v2):
                mx, my, mz = vx * 0.001, vy * 0.001, vz * 0.001
                pos_bytes += struct.pack("<3f", mx, my, mz)
                nrm_bytes += struct.pack("<3f", n[0], n[1], n[2])
                idx_bytes += struct.pack("<I", v_cursor)
                v_cursor += 1
                if mx < min_v[0]: min_v[0] = mx
                if my < min_v[1]: min_v[1] = my
                if mz < min_v[2]: min_v[2] = mz
                if mx > max_v[0]: max_v[0] = mx
                if my > max_v[1]: max_v[1] = my
                if mz > max_v[2]: max_v[2] = mz
            total_tris += 1

        if v_cursor == 0:
            continue
        bv_pos = _append_bv(bytes(pos_bytes), 34962)  # ARRAY_BUFFER
        bv_nrm = _append_bv(bytes(nrm_bytes), 34962)
        bv_idx = _append_bv(bytes(idx_bytes), 34963)  # ELEMENT_ARRAY_BUFFER

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": v_cursor, "type": "VEC3",
            "min": [round(x, 6) for x in min_v], "max": [round(x, 6) for x in max_v],
        })
        acc_nrm = len(accessors)
        accessors.append({"bufferView": bv_nrm, "componentType": 5126, "count": v_cursor, "type": "VEC3"})
        acc_idx = len(accessors)
        accessors.append({"bufferView": bv_idx, "componentType": 5125, "count": v_cursor, "type": "SCALAR"})

        m_idx = len(meshes)
        meshes.append({
            "name": p["id"],
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                "indices": acc_idx,
                "material": idx,
            }],
        })
        nodes.append({"name": p["id"], "mesh": m_idx})

    _pad4(bin_buf)
    gltf = {
        "asset": {"version": "2.0", "generator": "gait-robotics-skills cad_3d_builds_engine v1.33.0"},
        "scene": 0,
        "scenes": [{"name": "GaitExo_Assembly", "nodes": list(range(len(nodes)))}],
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
    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, total_len)
    out += struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    out += struct.pack("<II", len(bin_buf), 0x004E4942) + bin_buf
    Path(path).write_bytes(bytes(out))
    return total_tris


def _dedup_mesh_part(
    pid: str,
    name: str,
    raw_tris: list[tuple[Vec3, Vec3, Vec3]],
    color_hex: str = "#38bdf8",
    material: str = "Imported Mesh",
    category: str = "imported",
) -> dict[str, Any]:
    v_map: dict[tuple[float, float, float], int] = {}
    verts: list[Vec3] = []
    tris: list[Tri] = []
    for tri in raw_tris:
        idxs = []
        for x, y, z in tri:
            key = (round(float(x), 4), round(float(y), 4), round(float(z), 4))
            idx = v_map.get(key)
            if idx is None:
                idx = len(verts)
                v_map[key] = idx
                verts.append(key)
            idxs.append(idx)
        if len({idxs[0], idxs[1], idxs[2]}) == 3:
            tris.append((idxs[0], idxs[1], idxs[2]))
    metrics = compute_mesh_metrics(verts, tris) if verts and tris else {
        "vertex_count": 0, "triangle_count": 0, "min_mm": [0, 0, 0], "max_mm": [0, 0, 0],
        "size_mm": [0, 0, 0], "center_mm": [0, 0, 0], "volume_cm3": 0.0,
        "non_manifold_edges": 0, "watertight": False,
    }
    return {
        "id": pid,
        "name": name,
        "category": category,
        "material": material,
        "color_hex": color_hex,
        "mass_kg": round(max(0.01, abs(metrics["volume_cm3"]) * 0.0012), 3),
        "explode_vec_mm": (0.0, 0.0, 0.0),
        "stress_mpa": 25.0,
        "temp_c": 25.0,
        "fasteners": "Verify per CAD import",
        "vertices": verts,
        "triangles": tris,
        "metrics": metrics,
    }


def import_stl(path: str | Path, part_id: str | None = None, color_hex: str = "#38bdf8") -> dict[str, Any]:
    """Import a binary or ASCII .STL file into a studio-ready PartMesh dict."""
    p = Path(path)
    raw = p.read_bytes()
    pid = part_id or p.stem.replace(" ", "_")
    raw_tris: list[tuple[Vec3, Vec3, Vec3]] = []

    is_binary = False
    if len(raw) >= 84:
        n_tri = struct.unpack("<I", raw[80:84])[0]
        if len(raw) == 84 + 50 * n_tri:
            is_binary = True
            off = 84
            for _ in range(n_tri):
                vals = struct.unpack("<12fH", raw[off:off + 50])
                off += 50
                raw_tris.append(((vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]), (vals[9], vals[10], vals[11])))

    if not is_binary:
        cur: list[Vec3] = []
        for ln in raw.decode("utf-8", errors="ignore").splitlines():
            s = ln.strip()
            if s.lower().startswith("vertex "):
                parts = s.split()
                if len(parts) >= 4:
                    cur.append((float(parts[1]), float(parts[2]), float(parts[3])))
                    if len(cur) == 3:
                        raw_tris.append((cur[0], cur[1], cur[2]))
                        cur = []
    return _dedup_mesh_part(pid, p.stem, raw_tris, color_hex=color_hex, material="Imported STL")


def import_obj(path: str | Path) -> list[dict[str, Any]]:
    """Import a multi-object Wavefront .OBJ file into named PartMesh dicts."""
    p = Path(path)
    palette = ["#38bdf8", "#f59e0b", "#22c55e", "#cbd5e1", "#ef4444", "#a855f7"]
    global_verts: list[Vec3] = []
    groups: dict[str, list[tuple[Vec3, Vec3, Vec3]]] = {}
    cur_name = p.stem.replace(" ", "_")
    groups[cur_name] = []

    for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith(("o ", "g ")):
            cur_name = s.split(None, 1)[1].strip().replace(" ", "_") or cur_name
            groups.setdefault(cur_name, [])
        elif s.startswith("v "):
            toks = s.split()
            if len(toks) >= 4:
                global_verts.append((float(toks[1]), float(toks[2]), float(toks[3])))
        elif s.startswith("f "):
            idxs = []
            for tok in s.split()[1:]:
                vi = int(tok.split("/")[0])
                idxs.append(vi - 1 if vi > 0 else len(global_verts) + vi)
            for k in range(1, len(idxs) - 1):
                groups[cur_name].append((global_verts[idxs[0]], global_verts[idxs[k]], global_verts[idxs[k + 1]]))

    out: list[dict[str, Any]] = []
    for i, (gname, rtris) in enumerate(groups.items()):
        if rtris:
            out.append(_dedup_mesh_part(gname, gname, rtris, color_hex=palette[i % len(palette)], material="Imported OBJ"))
    return out


def import_3mf(path: str | Path) -> list[dict[str, Any]]:
    """Import a multi-object colored .3MF ZIP archive into named PartMesh dicts."""
    palette = ["#38bdf8", "#f59e0b", "#22c55e", "#cbd5e1", "#ef4444", "#a855f7"]
    parts: list[dict[str, Any]] = []
    with zipfile.ZipFile(path, "r") as zf:
        model_name = next((n for n in zf.namelist() if n.lower().endswith(".model")), None)
        if model_name is None:
            raise ValueError(f"No .model XML found inside {path}")
        root = ET.fromstring(zf.read(model_name))
        ns = ""
        if root.tag.startswith("{"):
            ns = root.tag.split("}", 1)[0] + "}"
        mat_colors: dict[tuple[str, int], str] = {}
        for bm in root.iter(f"{ns}basematerials"):
            bid = bm.attrib.get("id", "")
            for idx, b in enumerate(bm.findall(f"{ns}base")):
                col = b.attrib.get("displaycolor", "")
                if col:
                    mat_colors[(bid, idx)] = col[:7]
        for idx, obj in enumerate(root.iter(f"{ns}object")):
            mesh = obj.find(f"{ns}mesh")
            if mesh is None:
                continue
            v_el = mesh.find(f"{ns}vertices")
            t_el = mesh.find(f"{ns}triangles")
            if v_el is None or t_el is None:
                continue
            verts: list[Vec3] = [
                (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
                for v in v_el.findall(f"{ns}vertex")
            ]
            tris: list[Tri] = [
                (int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"]))
                for t in t_el.findall(f"{ns}triangle")
            ]
            pid_attr = obj.attrib.get("pid", "")
            pidx_attr = int(obj.attrib.get("pindex", "0")) if obj.attrib.get("pindex", "").isdigit() else 0
            col = mat_colors.get((pid_attr, pidx_attr), palette[idx % len(palette)])
            oname = obj.attrib.get("name", f"part_{idx + 1}")
            oid = oname.lower().replace(" ", "_")
            metrics = compute_mesh_metrics(verts, tris)
            parts.append({
                "id": oid,
                "name": oname,
                "category": "imported",
                "material": "Imported 3MF",
                "color_hex": col,
                "mass_kg": round(max(0.01, abs(metrics["volume_cm3"]) * 0.0012), 3),
                "explode_vec_mm": (0.0, 0.0, 0.0),
                "stress_mpa": 25.0,
                "temp_c": 25.0,
                "fasteners": "Verify per 3MF import",
                "vertices": verts,
                "triangles": tris,
                "metrics": metrics,
            })
    return parts


def build_custom_assembly_from_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Compose any arbitrary custom robotics/enclosure assembly from a JSON spec."""
    name = str(spec.get("name", "custom_3d_build"))
    parts: list[PartMesh] = []
    for idx, ps in enumerate(spec.get("parts", [])):
        kind = str(ps.get("kind", "box"))
        cx, cy, cz = [float(v) for v in ps.get("center_mm", [0.0, 0.0, 0.0])]
        if kind == "box":
            sx, sy, sz = [float(v) for v in ps.get("size_mm", [40.0, 40.0, 40.0])]
            mesh = make_box_mesh(cx, cy, cz, sx, sy, sz)
        elif kind == "cylinder":
            mesh = make_cylinder_mesh(
                cx, cy, cz,
                float(ps.get("radius_mm", 20.0)),
                float(ps.get("length_mm", 30.0)),
                axis=str(ps.get("axis", "z")),
                segments=int(ps.get("segments", 20)),
            )
        elif kind == "hollow_cylinder":
            mesh = make_hollow_cylinder_mesh(
                cx, cy, cz,
                float(ps.get("r_out_mm", 30.0)),
                float(ps.get("r_in_mm", 18.0)),
                float(ps.get("length_mm", 25.0)),
                axis=str(ps.get("axis", "z")),
                segments=int(ps.get("segments", 20)),
            )
        else:
            raise ValueError(f"Unsupported custom part kind '{kind}'.")
        ev = tuple(float(v) for v in ps.get("explode_vec_mm", [0.0, 0.0, 0.0]))
        parts.append(_make_part(
            str(ps.get("id", f"part_{idx + 1}")),
            str(ps.get("name", f"Part {idx + 1}")),
            str(ps.get("category", "custom")),
            str(ps.get("material", "Al 7075-T6 / PA12-CF")),
            str(ps.get("color_hex", "#38bdf8")),
            float(ps.get("mass_kg", 0.25)),
            (ev[0], ev[1], ev[2]),
            float(ps.get("stress_mpa", 30.0)),
            float(ps.get("temp_c", 28.0)),
            str(ps.get("fasteners", "TBD")),
            mesh,
        ))
    total_mass = round(sum(p.mass_kg for p in parts), 2)
    return {
        "engine_version": "1.33.0",
        "profile": name,
        "terrain": "flat_walk",
        "patient_mass_kg": float(spec.get("patient_mass_kg", 80.0)),
        "height_mm": float(spec.get("height_mm", 1750.0)),
        "specs_mm": {
            "pelvis_width_mm": 340.0, "thigh_length_mm": 420.0, "shank_length_mm": 420.0,
            "foot_length_mm": 265.0, "thigh_tube_od_mm": 38.0, "thigh_tube_id_mm": 32.0,
            "wall_thickness_mm": 3.0, "hollow_bore_id_mm": 26.0, "shank_tube_od_mm": 34.0,
        },
        "total_parts": len(parts),
        "total_triangles": sum(p.metrics["triangle_count"] for p in parts),
        "total_mass_kg": total_mass,
        "all_watertight": all(p.metrics["watertight"] for p in parts),
        "verification_status": "custom_spec_concept_verify_in_cad_and_fea",
        "parts": [asdict(p) for p in parts],
    }


def build_assembly_from_imported_file(path: str | Path, profile_name: str = "imported_model") -> dict[str, Any]:
    """Dispatch .stl / .obj / .3mf / .json into a studio-ready assembly dict."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".json":
        return build_custom_assembly_from_spec(json.loads(p.read_text(encoding="utf-8")))
    if ext == ".stl":
        parts = [import_stl(p)]
    elif ext == ".obj":
        parts = import_obj(p)
    elif ext == ".3mf":
        parts = import_3mf(p)
    else:
        raise ValueError(f"Unsupported import format '{ext}'; expected .stl, .obj, .3mf, or .json")
    return {
        "engine_version": "1.33.0",
        "profile": profile_name or p.stem,
        "terrain": "flat_walk",
        "patient_mass_kg": 80.0,
        "height_mm": 1750.0,
        "specs_mm": {
            "pelvis_width_mm": 340.0, "thigh_length_mm": 420.0, "shank_length_mm": 420.0,
            "foot_length_mm": 265.0, "thigh_tube_od_mm": 38.0, "thigh_tube_id_mm": 32.0,
            "wall_thickness_mm": 3.0, "hollow_bore_id_mm": 26.0, "shank_tube_od_mm": 34.0,
        },
        "total_parts": len(parts),
        "total_triangles": sum(pt["metrics"]["triangle_count"] for pt in parts),
        "total_mass_kg": round(sum(pt["mass_kg"] for pt in parts), 2),
        "all_watertight": all(pt["metrics"]["watertight"] for pt in parts),
        "verification_status": "imported_mesh_verify_tolerances_and_fea",
        "parts": parts,
    }


def export_all_fabrication_files(assembly: dict[str, Any], out_dir: str | Path) -> dict[str, str]:
    """Export the full 10-file Build It fabrication package (incl. binary .GLB)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    parts = assembly["parts"]

    stl_p = out / "assembly.stl"
    mf3_p = out / "assembly.3mf"
    step_p = out / "assembly.step"
    glb_p = out / "assembly.glb"
    obj_p = out / "assembly.obj"
    mtl_p = out / "assembly.mtl"
    cad_py_p = out / "parametric_cadquery_build123d.py"
    tpl_p = out / "cutting_drilling_templates.svg"
    guide_p = out / "assembly_guide.md"
    bom_p = out / "build_bom.csv"

    export_binary_stl(parts, stl_p)
    export_3mf(parts, mf3_p)
    export_step_ap214(parts, step_p)
    export_glb(parts, glb_p)
    export_obj_and_mtl(parts, obj_p, mtl_p)
    export_parametric_cad_script(assembly, cad_py_p)
    export_cutting_drilling_template_svg(assembly, tpl_p)
    export_assembly_guide_and_bom(assembly, guide_p, bom_p)

    return {
        "stl": str(stl_p),
        "3mf": str(mf3_p),
        "step": str(step_p),
        "glb": str(glb_p),
        "obj": str(obj_p),
        "mtl": str(mtl_p),
        "cad_script_py": str(cad_py_p),
        "cutting_template_svg": str(tpl_p),
        "assembly_guide_md": str(guide_p),
        "bom_csv": str(bom_p),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Parametric 3D solid mesh & STL/3MF/STEP/GLB/OBJ exporter + importer.")
    ap.add_argument("--profile", choices=["complete_sci_12dof", "incomplete_qdd_6dof", "lightweight_hip_2dof"], default="complete_sci_12dof")
    ap.add_argument("--import-file", help="Import an existing .stl, .obj, .3mf, or custom .json assembly spec.")
    ap.add_argument("--patient-mass-kg", type=float, default=100.0)
    ap.add_argument("--height-m", type=float, default=1.78)
    ap.add_argument("--terrain", choices=["flat_walk", "ramp_10deg", "stair_ascent"], default="stair_ascent")
    ap.add_argument("--pelvis-width-mm", type=float)
    ap.add_argument("--thigh-od-mm", type=float)
    ap.add_argument("--wall-mm", type=float)
    ap.add_argument("--bore-id-mm", type=float)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    if args.import_file:
        asm = build_assembly_from_imported_file(args.import_file)
    else:
        custom: dict[str, float] = {}
        if args.pelvis_width_mm is not None:
            custom["pelvis_width_mm"] = args.pelvis_width_mm
        if args.thigh_od_mm is not None:
            custom["thigh_tube_od_mm"] = args.thigh_od_mm
        if args.wall_mm is not None:
            custom["wall_thickness_mm"] = args.wall_mm
        if args.bore_id_mm is not None:
            custom["hollow_bore_id_mm"] = args.bore_id_mm

        asm = build_exoskeleton_assembly(
            profile=args.profile,
            patient_mass_kg=args.patient_mass_kg,
            height_m=args.height_m,
            terrain=args.terrain,
            custom_specs=custom or None,
        )
    paths = export_all_fabrication_files(asm, args.out_dir)
    print(json.dumps({
        "profile": asm["profile"],
        "total_parts": asm["total_parts"],
        "total_triangles": asm["total_triangles"],
        "total_mass_kg": asm["total_mass_kg"],
        "all_watertight": asm["all_watertight"],
        "exported": paths,
    }, indent=2))


if __name__ == "__main__":
    main()
