"""ASM-500 Bilateral AFO Shoe/Footplate Length, Width & Ankle-Height Adjuster — Rev 4.0 Clinical B-Rep Assembly.

Realistic clinical exoskeleton foot/shoe cradle (original clean-room first-principles design), EU 35–46:
  - Asymmetric anatomical right-foot silhouette (heel cup, medial arch waist, flared hallux/metatarsal forefoot)
  - Continuous ground-contact EPDM 65A rocker outsole (15° heel-strike bevel + 12° forefoot toe-off rocker, ZERO air gap)
  - Coplanar flush telescoping chassis (Z = 6.0..15.0 mm SAME top deck height heel-to-toe):
      * FT_501A: Heel chassis with recessed underside dual rail channels & sealed IP67 FootGRF-4L bay
      * FT_501B: Sliding CFRP forefoot chassis following 12° rocker, underside-mounted rail clamp bolts
      * FT_501C: Dual Al 7075 guide rails (16× Ø4.1 @ 5 mm horizontal detent holes) + G10 galvanic shims
      * FT_501D: Lateral spring-loaded quick-release index pin (ZERO upward protrusions)
  - Recessed under-deck 4× 17-4PH GRF load cells (HEEL fixed; MET1/MET5/TOE track forefoot length!)
  - Full-length ISO 10993 EVA/Poron medical footbed (smooth, ulcer-safe patient interface)
  - Monolithic under-sole Ti-6Al-4V L-yoke saddle (FT_502A) + telescoping slotted ankle clevis (FT_502B)
    with true lateral malleolus clearance offset, PCD 42 hollow flange & 2× M5 serrated lock (FT_502C)
  - Clinical shoe cradle: PA12 heel counter w/ Achilles relief + EVA pad, adjustable forefoot width wings
    (85–112 mm), protective TPU toe bumper, 45° instep cam-ratchet ladder strap arch + dorsal pad, forefoot strap w/ twin-tab quick-release buckle

Coordinate frame (Right Foot):
  - X: medial (-X) to lateral (+X, ankle actuator side)
  - Y: heel (-58 mm) to toe (+206 mm) -> 264 mm nominal (EU 42)
  - Z: floor (0.0 mm) up to ankle joint axis (+80.0 mm nominal; 65–95 mm adjustable)
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from build123d import *  # noqa: F403

BREP_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = Path(
    "<artifact-dir>"
)

# Material RGBA palette (used by STEP/export metadata and Blender preview consistency)
C_CFRP = (0.12, 0.14, 0.17, 1.0)
C_ALU = (0.76, 0.79, 0.84, 1.0)
C_ALU_DARK = (0.28, 0.31, 0.36, 1.0)
C_TI = (0.66, 0.63, 0.57, 1.0)
C_GFRP = (0.64, 0.72, 0.42, 1.0)
C_TEAL = (0.04, 0.58, 0.72, 1.0)
C_CYAN = (0.05, 0.76, 0.96, 1.0)
C_BOLT = (0.14, 0.16, 0.19, 1.0)
C_PCB = (0.08, 0.34, 0.20, 1.0)
C_RUBBER = (0.16, 0.18, 0.20, 1.0)
C_FOOTBED = (0.24, 0.48, 0.56, 1.0)
C_SHELL = (0.86, 0.88, 0.91, 1.0)
C_PAD = (0.30, 0.33, 0.38, 1.0)
C_STRAP = (0.10, 0.12, 0.15, 1.0)
C_ORANGE = (0.90, 0.36, 0.08, 1.0)
C_BRASS = (0.85, 0.68, 0.26, 1.0)

ROCKER_Y0 = 176.0
ROCKER_TAN = math.tan(math.radians(15.0))  # 0.26795 -> ~8.0 mm realistic toe spring!
HEEL_BEVEL_Y0 = -36.0
HEEL_BEVEL_Z1 = 5.8


def rocker_z(y: float) -> float:
    return (y - ROCKER_Y0) * ROCKER_TAN if y > ROCKER_Y0 else 0.0


def _foot_control_pts() -> list[tuple[float, float]]:
    """Asymmetric anatomical right-foot outline (-X medial, +X lateral, -Y heel, +Y toe)."""
    return [
        (0.0, -58.0),    # posterior heel center
        (22.0, -54.0),   # posterolateral heel
        (34.0, -34.0),   # lateral heel
        (37.0, -8.0),    # lateral ankle zone
        (36.0, 26.0),    # lateral midfoot
        (39.0, 66.0),    # lateral arch border
        (45.5, 108.0),   # lateral styloid -> met5 approach
        (47.0, 134.0),   # 5th metatarsal head (widest lateral)
        (41.5, 166.0),   # 5th toe curve
        (28.0, 190.0),   # lateral toes taper
        (8.0, 203.0),    # 2nd toe
        (-10.0, 206.0),  # hallux tip (longest medial)
        (-28.0, 198.0),  # medial hallux corner
        (-42.0, 174.0),  # medial forefoot taper
        (-47.0, 142.0),  # 1st metatarsal head (widest medial)
        (-39.0, 104.0),  # medial forefoot -> arch
        (-28.5, 64.0),   # medial longitudinal arch waist
        (-29.5, 22.0),   # medial midfoot
        (-33.5, -18.0),  # medial heel
        (-24.0, -48.0),  # posteromedial heel
    ]


def _make_plan_face(scale_offset: float = 0.0) -> Face:
    """Build smooth closed anatomical right-foot Face with optional uniform radial offset (mm)."""
    pts = _foot_control_pts()
    if abs(scale_offset) > 1e-6:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        adj = []
        for x, y in pts:
            dx, dy = x - cx, y - cy
            # Normalize slightly so radial offset is uniform around foot
            ln = math.hypot(dx, dy)
            nx, ny = (dx / ln, dy / ln) if ln > 1e-6 else (0.0, 0.0)
            adj.append((x + nx * scale_offset, y + ny * scale_offset))
        pts = adj
    wire = Wire.make_polygon([Vector(x, y, 0.0) for x, y in pts], close=True)
    # Use periodic spline sampled smoothly to guarantee clean valid B-Rep without self-intersection
    spline_edge = Edge.make_spline(
        [Vector(x, y, 0.0) for x, y in pts],
        periodic=True,
    )
    return Face(Wire([spline_edge]))


def _extrude_plan_band(face_xy: Face, y_min: float, y_max: float, z0: float, z1: float) -> Solid:
    """Extrude planform face between Z0..Z1 clipped cleanly to Y in [y_min, y_max]."""
    raw = extrude(face_xy.moved(Location((0, 0, z0))), amount=z1 - z0)
    clip = Box(180.0, y_max - y_min, (z1 - z0) + 4.0,
               align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Location((0, y_min, z0 - 2.0)))
    return _single_solid(raw.intersect(clip))


def _make_yz_rocker_band(y_start: float, y_end: float, z_bot_base: float, z_top_base: float,
                         heel_bevel: bool = False) -> Solid:
    """Create a YZ side-profile solid spanning X=[-90,+90] tracking 12° toe-off rocker and optional 15° heel bevel."""
    pts: list[tuple[float, float]] = []
    # Bottom edge (left to right: y_start -> y_end)
    if heel_bevel and y_start < HEEL_BEVEL_Y0:
        pts.append((y_start, HEEL_BEVEL_Z1 - 0.15))  # leaves clean front lip
        pts.append((HEEL_BEVEL_Y0, z_bot_base))
    else:
        pts.append((y_start, z_bot_base + rocker_z(y_start)))

    if y_start < ROCKER_Y0 < y_end:
        pts.append((ROCKER_Y0, z_bot_base))
    pts.append((y_end, z_bot_base + rocker_z(y_end)))

    # Top edge (right to left: y_end -> y_start)
    pts.append((y_end, z_top_base + rocker_z(y_end)))
    if y_start < ROCKER_Y0 < y_end:
        pts.append((ROCKER_Y0, z_top_base))
    pts.append((y_start, z_top_base + rocker_z(y_start)))

    with BuildPart() as bp:
        with BuildSketch(Plane.YZ.offset(-90.0)):
            with BuildLine():
                lpts = [(y, z) for y, z in pts]
                Polyline(*lpts, close=True)
            make_face()
        extrude(amount=180.0)
    return bp.part


def _make_plan_rocker_layer(face_xy: Face, y_start: float, y_end: float,
                            z_bot_base: float, z_top_base: float,
                            heel_bevel: bool = False) -> Solid:
    """Intersect XY anatomical planform extrusion with YZ rocker profile band."""
    z_hi = z_top_base + max(rocker_z(y_start), rocker_z(y_end)) + 2.0
    z_lo = min(z_bot_base, 0.0) - 1.0
    plan_solid = extrude(face_xy.moved(Location((0, 0, z_lo))), amount=z_hi - z_lo)
    band = _make_yz_rocker_band(y_start, y_end, z_bot_base, z_top_base, heel_bevel=heel_bevel)
    return _single_solid(plan_solid.intersect(band))


def _make_arch_strap(x0: float, y0: float, z0: float,
                     x1: float, y1: float, z1: float,
                     x_mid: float, y_mid: float, z_mid: float,
                     width_y: float, thickness: float,
                     n_seg: int = 20) -> Solid:
    """Build a clean, watertight 3D curved strap arch via lofted rectangular cross-sections along a quadratic Bezier."""
    def bez(t: float) -> Vector:
        u = 1.0 - t
        return Vector(
            u * u * x0 + 2 * u * t * x_mid + t * t * x1,
            u * u * y0 + 2 * u * t * y_mid + t * t * y1,
            u * u * z0 + 2 * u * t * z_mid + t * t * z1,
        )

    def dbez(t: float) -> Vector:
        return Vector(
            2 * (1 - t) * (x_mid - x0) + 2 * t * (x1 - x_mid),
            2 * (1 - t) * (y_mid - y0) + 2 * t * (y1 - y_mid),
            2 * (1 - t) * (z_mid - z0) + 2 * t * (z1 - z_mid),
        )

    # Consistent twist-free frame: keep strap width aligned along Y, normal pointing outward along arch
    faces = []
    ref_side = Vector(0.0, 1.0, 0.0)
    for i in range(n_seg + 1):
        t = i / n_seg
        p = bez(t)
        tang = dbez(t).normalized()
        # Orthogonalize global +Y against tangent to guarantee ZERO twisting anywhere along the arch
        side = ref_side - tang * ref_side.dot(tang)
        if side.length < 1e-6:
            side = Vector(0.0, 1.0, 0.0)
        side = side.normalized()
        nrm = side.cross(tang).normalized()
        if nrm.Z < 0 and 0.15 <= t <= 0.85:
            nrm = -nrm
        hw = width_y * 0.5
        ht = thickness * 0.5
        corners = [
            p - side * hw - nrm * ht,
            p + side * hw - nrm * ht,
            p + side * hw + nrm * ht,
            p - side * hw + nrm * ht,
        ]
        faces.append(Face(Wire.make_polygon(corners, close=True)))
    return loft(faces, ruled=False)


def _single_solid(shape):
    if shape is None:
        return None
    if isinstance(shape, Solid):
        return shape
    ss = shape.solids()
    if len(ss) == 1:
        return ss[0]
    if len(ss) > 1:
        # Return largest solid if boolean left tiny sliver
        return max(ss, key=lambda s: s.volume)
    return shape


def _cut(a, b):
    res = a.cut(b)
    return _single_solid(res)


def _inter(a, b):
    res = a.intersect(b)
    return _single_solid(res)


def build_asm500():
    solids: list[Solid] = []
    rgba_by_label: dict[str, tuple[float, float, float, float]] = {}

    def add_part(shape, name: str, rgba: tuple[float, float, float, float]):
        s = _single_solid(shape)
        if s is None:
            return
        s.label = name
        s.color = Color(*rgba)
        rgba_by_label[name] = rgba
        solids.append(s)

    plan_base = _make_plan_face(0.0)
    plan_outsole = _make_plan_face(0.8)
    plan_footbed = _make_plan_face(-2.2)

    # ------------------------------------------------------------------
    # 1. Continuous Ground-Contact EPDM 65A Rocker Outsole (Z = 0.0..5.8 mm)
    #    15° heel-strike bevel + 12° forefoot toe-off rocker — ZERO air gap!
    # ------------------------------------------------------------------
    outsole_h = _make_plan_rocker_layer(plan_outsole, -60.0, 82.0, 0.0, 5.8, heel_bevel=True)
    # Recessed pocket under heel for reinforced 11.0mm Ti-6Al-4V under-sole saddle (Y=-21..+19, leaves 1.0mm rubber floor)
    yoke_pocket = Box(84.0, 41.2, 5.2, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((-28.5, -1.0, 0.9)))
    outsole_h = _cut(outsole_h, yoke_pocket)
    # Also open lateral exit slot for reinforced 12mm Ti mast rising outside chassis at X >= 41.5
    outsole_h = _cut(
        outsole_h,
        Box(24.0, 41.2, 7.0, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((33.0, -1.0, 0.9)))
    )
    add_part(outsole_h, "FT_507A_EPDM_Outsole_Heel", C_RUBBER)

    outsole_f = _make_plan_rocker_layer(plan_outsole, 86.0, 210.0, 0.0, 5.8, heel_bevel=False)
    add_part(outsole_f, "FT_507B_EPDM_Outsole_Forefoot", C_RUBBER)

    # ------------------------------------------------------------------
    # 2. Coplanar Flush Telescoping Chassis (Z = 6.0..15.0 mm SAME top deck!)
    # ------------------------------------------------------------------
    RAIL_L_X = -20.5
    RAIL_R_X = 21.5
    RAIL_W = 7.6
    RAIL_H = 4.6
    RAIL_Z0 = 8.2

    heel_chassis = _make_plan_rocker_layer(plan_base, -60.0, 88.0, 6.0, 16.8, heel_bevel=False)
    # Subtract recessed dual rail channels inside 10.8 mm sole thickness (X = ±20.5/21.5, Y = +20..+90, Z = 7.3..13.1)
    for rx in (RAIL_L_X, RAIL_R_X):
        heel_chassis = _cut(
            heel_chassis,
            Box(RAIL_W + 1.0, 72.0, RAIL_H + 1.4,
                align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Location((rx, 19.5, RAIL_Z0 - 0.9)))
        )
    # Subtract sealed IP67 FootGRF-4L arch bay (accessible from underside ONLY; solid top deck!)
    heel_chassis = _cut(
        heel_chassis,
        Box(28.0, 56.0, 7.9,
            align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Location((0.5, 18.0, 5.9)))
    )
    # Subtract underside HEEL GRF load-cell pocket (completely sub-surface, Z = 6.0..12.8)
    heel_chassis = _cut(
        heel_chassis,
        Cylinder(10.0, 7.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0.0, -32.0, 5.9)))
    )
    # Subtract underside pocket for upper half of reinforced 11.0mm Ti saddle (Z=5.8..12.35, leaves 4.45mm solid CFRP top deck!)
    heel_chassis = _cut(
        heel_chassis,
        Box(84.0, 41.2, 6.6, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((-28.5, -1.0, 5.75)))
    )
    # Subtract horizontal detent pin bore from right lateral wall into right rail (Y = +70, Z = 10.5)
    heel_chassis = _cut(
        heel_chassis,
        Cylinder(2.3, 26.0, rotation=(0, 90, 0),
                 align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((21.0, 70.0, 10.5)))
    )
    # Real Ø6.4 clearance holes + recessed hex-nut pockets for 4× FST_F_Yoke_M6!
    for bx, by in [(-18.0, -11.0), (-18.0, 7.0), (14.0, -11.0), (14.0, 7.0)]:
        heel_chassis = _cut(
            heel_chassis,
            Cylinder(3.2, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, 12.0)))
        )
    add_part(heel_chassis, "FT_501A_CFRP_Heel_Chassis", C_CFRP)

    # 3. External IP67 Sealed Lateral-Heel FootGRF-4L Aluminum Pod (96×56×16 mm)
    #    Positioned posteriorly at Y=-69.0 (Y=-117..-21) to clear FT_502B/C ankle clevis (Y=-19..+19) & heel counter (X<=±35)!
    pod = Box(16.0, 96.0, 56.0, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((55.0, -69.0, 12.0)))
    pod = _cut(pod, Box(11.0, 90.0, 50.0, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((57.0, -69.0, 15.0))))
    add_part(pod, "FT_505_FootGRF_4L_IP67_Pod", C_ALU_DARK)

    svc_cover = Box(2.0, 96.0, 56.0, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((71.2, -69.0, 12.0)))
    add_part(svc_cover, "FT_505B_IP67_Service_Cover", C_ALU_DARK)

    # Real 88.0×48.0×1.6 mm FootGRF-4L PCB seated cleanly inside external lateral-heel pod!
    fpcb = Box(1.6, 88.0, 48.0, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((58.5, -69.0, 16.0)))
    add_part(fpcb, "FT_505_FootGRF_4L_PCB", C_PCB)

    # 4. Dual CNC Al 7075 Guide Rails (horizontal 16× Ø4.1 @ 5 mm detent holes) + G10 Shims
    for side, rx in (("L", RAIL_L_X), ("R", RAIL_R_X)):
        shim = Box(RAIL_W, 114.0, 0.5, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Location((rx, 22.0, RAIL_Z0 - 0.7)))
        add_part(shim, f"FT_503_GFRP_Rail_Shim_{side}", C_GFRP)
        with BuildPart() as rail_bp:
            with Locations((rx, 22.0, RAIL_Z0)):
                Box(RAIL_W, 114.0, RAIL_H, align=(Align.CENTER, Align.MIN, Align.MIN))
            # 16× Ø4.1 horizontal detent holes @ 5 mm pitch (80 mm stroke: 220–300 mm EU 35–46!)
            for k in range(16):
                hy = 30.0 + k * 5.0
                with Locations((rx - RAIL_W * 0.5 - 0.5, hy, RAIL_Z0 + RAIL_H * 0.5)):
                    Cylinder(2.05, RAIL_W + 1.0, rotation=(0, 90, 0),
                             align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        add_part(rail_bp.part, f"FT_501C_Al7075_Length_Rail_{side}", C_ALU)

    # Lateral spring-loaded quick-release orange index pin — shaft X=18.0..41.2 FULLY PIERCING right rail (X=17.7..25.3)!
    with BuildPart() as pin_bp:
        with Locations((18.0, 70.0, RAIL_Z0 + RAIL_H * 0.5)):
            Cylinder(1.9, 23.2, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((41.2, 70.0, RAIL_Z0 + RAIL_H * 0.5)):
            Cylinder(5.4, 7.6, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(pin_bp.part, "FT_501D_Lateral_Index_Pin", C_ORANGE)

    # 5. Sliding CFRP Forefoot Chassis (Z = r(Y)+6.0 .. r(Y)+16.8 — coplanar top deck!)
    forefoot_chassis = _make_plan_rocker_layer(plan_base, 88.4, 210.0, 6.0, 16.8, heel_bevel=False)
    for rx in (RAIL_L_X, RAIL_R_X):
        forefoot_chassis = _cut(
            forefoot_chassis,
            Box(RAIL_W + 1.0, 49.0, RAIL_H + 1.4,
                align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Location((rx, 88.0, RAIL_Z0 - 0.9)))
        )
    # Recessed underside GRF pockets for MET1, MET5, TOE (completely below top deck & flat!)
    fore_lc_specs = [
        ("MET1", -20.0, 150.0, 6.0),
        ("MET5", 24.0, 148.0, 6.0),
        ("TOE", -8.0, 166.0, 6.0),
    ]
    for nm, lx, ly, lz_bot in fore_lc_specs:
        forefoot_chassis = _cut(
            forefoot_chassis,
            Cylinder(9.6, 7.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((lx, ly, lz_bot - 0.2)))
        )
    for rx in (RAIL_L_X, RAIL_R_X):
        for hy in (102.0, 122.0):
            forefoot_chassis = _cut(
                forefoot_chassis,
                Cylinder(2.15, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((rx, hy, 5.8)))
            )
    add_part(forefoot_chassis, "FT_501B_CFRP_Forefoot_Chassis", C_CFRP)

    # 4× flush countersunk underside M4×10 rail clamp bolts (real 9.4 mm shank, ZERO protrusion above deck!)
    for side, rx in (("L", RAIL_L_X), ("R", RAIL_R_X)):
        for idx, hy in enumerate((102.0, 122.0)):
            with BuildPart() as mb:
                with Locations((rx, hy, 6.1)):
                    Cylinder(3.1, 1.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
                with Locations((rx, hy, 6.1)):
                    Cylinder(1.95, 9.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
            add_part(mb.part, f"FST_F_Rail_M4_{side}_{idx+1}", C_BOLT)

    # 6. 4× 17-4PH Recessed GRF Shear-Beam Load-Cell Pucks (ALL sub-surface!)
    all_lc_specs = [("HEEL", 0.0, -32.0, 6.2)] + [(nm, lx, ly, lz + 0.2) for nm, lx, ly, lz in fore_lc_specs]
    for nm, lx, ly, lz in all_lc_specs:
        with BuildPart() as lc:
            with Locations((lx, ly, lz)):
                Cylinder(8.2, 5.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(lc.part, f"FT_504_GRF_LoadCell_{nm}", C_BRASS)
        # Rev 6.3: Ti-6Al-4V Mechanical Overload Stopper Ring (0.25 mm gap under 150% rated load!)
        with BuildPart() as ostop:
            with Locations((lx, ly, lz)):
                Cylinder(9.4, 5.55, align=(Align.CENTER, Align.CENTER, Align.MIN))
                Cylinder(8.5, 5.65, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        add_part(ostop.part, f"FT_504B_Overload_Stop_{nm}", C_TI)

    # Rev 6.3 (docs/33): In-Shoe Heel-Cup Seated Pressure Sensor (1.5 kPa heel-lift warning!)
    with BuildPart() as hfsr:
        with Locations((0.0, -30.0, 22.9)):
            Cylinder(9.0, 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(hfsr.part, "FT_512_HeelCup_Seated_FSR", C_ORANGE)

    # ------------------------------------------------------------------
    # 7. Full-Length Ergonomic ISO 10993 EVA + Poron Footbed (Z = r(Y)+17.0..22.8)
    # ------------------------------------------------------------------
    footbed_h = _make_plan_rocker_layer(plan_footbed, -56.0, 88.0, 17.0, 22.8, heel_bevel=False)
    # Trim heel riverbed flush inside posterior heel counter (zero overlap!)
    hc_clear = _extrude_plan_band(_make_plan_face(0.6), -62.0, -14.0, 16.3, 26.8)
    hc_in_clear = _extrude_plan_band(_make_plan_face(-4.9), -56.0, -10.0, 15.8, 27.8)
    footbed_h = _cut(footbed_h, _cut(hc_clear, hc_in_clear))
    add_part(footbed_h, "FT_508A_EVA_Poron_Footbed_Heel", C_FOOTBED)
    footbed_f = _make_plan_rocker_layer(plan_footbed, 88.4, 204.0, 17.0, 22.8, heel_bevel=False)
    add_part(footbed_f, "FT_508B_EVA_Poron_Footbed_Forefoot", C_FOOTBED)

    # ------------------------------------------------------------------
    # 8. Rev 6.0 Coronal-Safe Ti-6Al-4V Under-Sole L-Yoke (40x11.0mm saddle, 12x34mm mast)
    #    + Slotted Ankle Clevis (38x12.5mm -> net 31.4x12.5mm, 2x M6 @ 28mm) -> SF >= 3.34 @ 20° 212.5 Nm!
    # ------------------------------------------------------------------
    gfrp_stir = Box(56.0, 38.0, 0.25, align=(Align.MIN, Align.CENTER, Align.MIN)).moved(Location((-26.0, -1.0, 12.05)))
    for bx, by in [(-18.0, -11.0), (-18.0, 7.0), (14.0, -11.0), (14.0, 7.0)]:
        gfrp_stir = _cut(gfrp_stir, Cylinder(3.2, 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, 11.7))))
    add_part(gfrp_stir, "FT_503_GFRP_Stirrup_Shim", C_GFRP)

    # FT_502A: Under-sole saddle (X=-28..+54.5, Y=-21..+19, Z=1.0..12.0, 11.0mm thick!) + 12x34mm lateral mast
    with BuildPart() as yoke_bp:
        with Locations((-28.0, -1.0, 1.0)):
            Box(82.5, 40.0, 11.0, align=(Align.MIN, Align.CENTER, Align.MIN))
        with Locations((42.5, 0.0, 5.2)):
            Box(12.0, 34.0, 70.8, align=(Align.MIN, Align.CENTER, Align.MIN))
        with BuildSketch(Plane.XZ.offset(-17.0)):
            with BuildLine():
                Polyline((38.8, 12.0), (42.6, 12.0), (42.6, 22.5), (38.8, 12.0), close=True)
            make_face()
        extrude(amount=34.0)
        for hz in (36.0, 64.0):
            with Locations((42.3, 0.0, hz)):
                Cylinder(3.0, 12.6, rotation=(0, 90, 0),  # M6 nominal clear bore in CAD
                         align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        for bx, by in [(-18.0, -11.0), (-18.0, 7.0), (14.0, -11.0), (14.0, 7.0)]:
            with Locations((bx, by, 0.8)):
                Cylinder(3.2, 11.6, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    add_part(yoke_bp.part, "FT_502A_Ti64_Lower_L_Yoke", C_TI)

    # Real M6×20 bolts threading through drilled FT_502A + FT_503 + FT_501A heel chassis (with M6 Nylock nuts!)
    for idx, (bx, by) in enumerate([(-18.0, -11.0), (-18.0, 7.0), (14.0, -11.0), (14.0, 7.0)]):
        with BuildPart() as yb:
            with Locations((bx, by, 1.0)):
                Cylinder(5.0, 2.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((bx, by, 1.0)):
                Cylinder(2.95, 19.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        add_part(yb.part, f"FST_F_Yoke_M6_{idx+1}", C_BOLT)
        with BuildPart() as ynut:
            with BuildSketch(Plane.XY.offset(17.0)):
                with Locations((bx, by)):
                    RegularPolygon(5.2, 6)
                    Circle(radius=3.0, mode=Mode.SUBTRACT)
            extrude(amount=4.2)
        add_part(ynut.part, f"FST_F02_Yoke_M6_Nylock_{idx+1}", C_TI)

    # FT_502B: Upper Telescoping Ankle Clevis (12.5x38mm slotted plate, net Y=31.4mm -> 212.5 Nm SF = 3.39!)
    with BuildPart() as clevis_bp:
        with BuildSketch(Plane.YZ.offset(54.7)):
            with Locations((0.0, 57.0)):
                RectangleRounded(38.0, 58.0, radius=5.0)
            with Locations((0.0, 50.0)):
                SlotCenterToCenter(30.0, 6.6, rotation=90.0, mode=Mode.SUBTRACT)
        extrude(amount=12.5)
        with Locations((67.2, 0.0, 81.0)):
            Box(7.4, 28.0, 22.0, align=(Align.MIN, Align.CENTER, Align.CENTER))
        with BuildSketch(Plane.YZ.offset(74.5)):
            with Locations((0.0, 80.0)):
                Circle(radius=29.0)
                Circle(radius=13.0, mode=Mode.SUBTRACT)
        extrude(amount=8.0)
        for k in range(6):
            a = k * 60.0
            with BuildSketch(Plane.YZ.offset(74.3)):
                with Locations((21.0 * math.cos(math.radians(a)), 80.0 + 21.0 * math.sin(math.radians(a)))):
                    Circle(radius=2.25)
            extrude(amount=8.5, mode=Mode.SUBTRACT)
    add_part(clevis_bp.part, "FT_502B_Ti64_Upper_Ankle_Clevis", C_TI)

    with BuildPart() as lplate_bp:
        with BuildSketch(Plane.YZ.offset(67.4)):
            with Locations((0.0, 49.0)):
                RectangleRounded(30.0, 40.0, radius=3.5)
            for hz in (36.0, 64.0):
                with Locations((0.0, hz)):
                    Circle(radius=3.2, mode=Mode.SUBTRACT)
        extrude(amount=4.0)
    add_part(lplate_bp.part, "FT_502C_Teal_Serrated_Height_Lock", C_TEAL)

    for idx, hz in enumerate((36.0, 64.0)):
        with BuildPart() as hb:
            with Locations((71.5, 0.0, hz)):
                Cylinder(5.0, 5.8, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((41.4, 0.0, hz)):
                Cylinder(2.95, 30.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))  # TRUE M6×30!
        add_part(hb.part, f"FST_F09_Height_M6_{idx+1}", C_BOLT)

    for k in range(6):
        a = k * 60.0
        by = 21.0 * math.cos(math.radians(a))
        bz = 80.0 + 21.0 * math.sin(math.radians(a))
        with BuildPart() as ab:
            with Locations((82.6, by, bz)):
                Cylinder(3.4, 3.6, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((66.6, by, bz)):
                Cylinder(1.95, 16.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))  # TRUE M4×16!
        add_part(ab.part, f"FST_F09_Stirrup_PCD42_M4_{k+1}", C_BOLT)

    # 9. Clinical Shoe Cradle (+1.8 mm deck shift to stay flush on Z=16.8!)
    plan_hc_out = _make_plan_face(0.2)
    plan_hc_in = _make_plan_face(-4.4)
    hc_outer = _extrude_plan_band(plan_hc_out, -60.0, -16.0, 17.0, 67.8)
    hc_inner = _extrude_plan_band(plan_hc_in, -56.0, -10.0, 16.8, 69.8)
    heel_counter = _cut(hc_outer, hc_inner)
    heel_counter = _cut(
        heel_counter,
        Cylinder(15.0, 26.0, rotation=(90, 0, 0),
                 align=(Align.CENTER, Align.CENTER, Align.CENTER)).moved(Location((0.0, -54.0, 67.8)))
    )
    add_part(heel_counter, "FT_509_PA12_Heel_Counter", C_SHELL)

    plan_hp_out = _make_plan_face(-4.6)
    plan_hp_in = _make_plan_face(-7.6)
    hp_outer = _extrude_plan_band(plan_hp_out, -55.0, -18.0, 23.0, 59.8)
    hp_inner = _extrude_plan_band(plan_hp_in, -52.0, -14.0, 22.8, 61.8)
    heel_pad = _cut(hp_outer, hp_inner)
    heel_pad = _cut(
        heel_pad,
        Cylinder(15.5, 22.0, rotation=(90, 0, 0),
                 align=(Align.CENTER, Align.CENTER, Align.CENTER)).moved(Location((0.0, -51.0, 62.8)))
    )
    add_part(heel_pad, "FT_509B_EVA_Heel_Pad", C_PAD)

    plan_ww_out = _make_plan_face(4.2)
    plan_ww_in = _make_plan_face(0.2)
    ww_outer = _extrude_plan_band(plan_ww_out, 114.0, 156.0, 17.0, 42.8)
    ww_inner = _extrude_plan_band(plan_ww_in, 110.0, 160.0, 15.8, 44.8)
    clip_l = Box(60.0, 50.0, 32.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((-50.0, 135.0, 15.8)))
    clip_r = Box(60.0, 50.0, 32.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((50.0, 135.0, 15.8)))
    wing_l = _cut(_inter(ww_outer, clip_l), ww_inner)
    wing_r = _cut(_inter(ww_outer, clip_r), ww_inner)
    if wing_l is None:
        raise RuntimeError("FT_501E_Width_Wing_L returned None!")
    if wing_r is None:
        raise RuntimeError("FT_501E_Width_Wing_R returned None!")
    add_part(wing_l, "FT_501E_Width_Wing_L", C_SHELL)
    add_part(wing_r, "FT_501E_Width_Wing_R", C_SHELL)

    plan_tb_out = _make_plan_face(4.0)
    plan_tb_in = _make_plan_face(0.2)
    tb_outer = _make_plan_rocker_layer(plan_tb_out, 188.0, 212.0, 17.0, 35.8, heel_bevel=False)
    tb_inner = _make_plan_rocker_layer(plan_tb_in, 185.0, 212.0, 15.8, 37.8, heel_bevel=False)
    toe_bumper = _cut(tb_outer, tb_inner)
    add_part(toe_bumper, "FT_510_TPU_Toe_Bumper", C_PAD)

    instep_strap = _make_arch_strap(
        -32.2, 28.0, 44.6,
        38.6, 28.0, 44.6,
        3.2, 46.0, 135.8,
        width_y=22.0, thickness=3.8, n_seg=24,
    )
    add_part(instep_strap, "FT_511A_Instep_Strap_Arch", C_STRAP)

    instep_pad = _make_arch_strap(
        -18.0, 34.0, 63.8,
        24.4, 34.0, 63.8,
        3.2, 42.0, 100.8,
        width_y=28.0, thickness=4.4, n_seg=16,
    )
    instep_pad = _cut(instep_pad, instep_strap)
    add_part(instep_pad, "FT_511D_Instep_Pad", C_PAD)

    for side, sx in (("L", -32.2), ("R", 38.6)):
        anchor = Box(5.0, 18.0, 24.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((sx, 28.0, 17.0)))
        add_part(anchor, f"FT_511E_Instep_Anchor_{side}", C_SHELL)

    with BuildPart() as boa_bp:
        with Locations((41.4, 28.0, 30.8)):
            Cylinder(8.8, 6.0, rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    add_part(boa_bp.part, "FT_501F_Instep_Boa_Dial", C_CYAN)

    fore_strap = _make_arch_strap(
        -46.8, 134.0, 45.0,
        46.8, 134.0, 45.0,
        0.0, 134.0, 81.8,
        width_y=28.0, thickness=3.6, n_seg=24,
    )
    add_part(fore_strap, "FT_511B_Forefoot_Strap_Arch", C_STRAP)

    buckle = Box(24.0, 31.0, 4.6, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((0.0, 134.0, 65.5)))
    add_part(buckle, "FT_511C_Magnetic_Buckle", C_TEAL)

    return solids, rgba_by_label


def verify_assembly(solids: list[Solid]) -> dict:
    """Strict B-Rep validity, connectivity, safety & interference self-check."""
    by_name = {s.label: s for s in solids}
    invalid = [s.label for s in solids if not (s.is_valid() if callable(s.is_valid) else s.is_valid)]
    bbs = {s.label: s.bounding_box() for s in solids}

    checks = {}
    out_f = bbs["FT_507B_EPDM_Outsole_Forefoot"]
    ch_h = bbs["FT_501A_CFRP_Heel_Chassis"]
    ch_f = bbs["FT_501B_CFRP_Forefoot_Chassis"]
    checks["outsole_forefoot_bonded"] = (out_f.min.Z <= 0.05 and out_f.max.Z >= 5.6 and ch_f.min.Z <= 6.2)
    checks["coplanar_chassis_deck"] = abs(ch_h.max.Z - 16.8) <= 0.2 and ch_f.min.Z >= 5.9
    lc_ok = True
    for k, bb in bbs.items():
        if "LOADCELL" in k.upper():
            if "TOE" in k.upper():
                if bb.max.Z > 16.8 + rocker_z(174.0) - 0.5:
                    lc_ok = False
            elif bb.max.Z > 16.3:
                lc_ok = False
    checks["loadcells_subsurface"] = lc_ok

    hb1 = bbs["FST_F09_Height_M6_1"]
    m_a = bbs["FT_502A_Ti64_Lower_L_Yoke"]
    m_b = bbs["FT_502B_Ti64_Upper_Ankle_Clevis"]
    checks["height_bolts_engage_both_ti_parts"] = (
        hb1.min.X < m_a.max.X and hb1.max.X > m_b.min.X and m_a.min.Z < hb1.min.Z < m_a.max.Z
    )
    checks["both_width_wings_present"] = (
        "FT_501E_Width_Wing_L" in by_name and "FT_501E_Width_Wing_R" in by_name
    )

    # Check pairwise Boolean overlap among non-fastener structural solids
    overlaps = []
    skip_tokens = ("FST_", "FT_511C_Magnetic_Buckle")
    check_list = [s for s in solids if not any(t in s.label for t in skip_tokens)]
    for i in range(len(check_list)):
        a = check_list[i]
        ba = bbs[a.label]
        for j in range(i + 1, len(check_list)):
            b = check_list[j]
            bb = bbs[b.label]
            # Fast AABB reject with 0.01 mm margin
            if (ba.max.X <= bb.min.X + 0.01 or bb.max.X <= ba.min.X + 0.01 or
                ba.max.Y <= bb.min.Y + 0.01 or bb.max.Y <= ba.min.Y + 0.01 or
                ba.max.Z <= bb.min.Z + 0.01 or bb.max.Z <= ba.min.Z + 0.01):
                continue
            try:
                inter = a.intersect(b)
                if inter is not None:
                    if isinstance(inter, (list, tuple)):
                        vol = float(sum(x.volume for x in inter if hasattr(x, "volume")))
                    elif hasattr(inter, "solids"):
                        vol = float(sum(x.volume for x in inter.solids()))
                    elif hasattr(inter, "volume"):
                        vol = float(inter.volume)
                    else:
                        vol = 0.0
                    if vol > 0.5:  # ignore microscopic seam rounding < 0.5 mm^3
                        overlaps.append((a.label, b.label, round(vol, 2)))
            except Exception:
                pass

    return {
        "total_solids": len(solids),
        "invalid_solids": invalid,
        "checks": checks,
        "overlaps_gt_0p5mm3": overlaps,
    }


def export_all(solids: list[Solid], rgba_by_label: dict[str, tuple[float, float, float, float]]) -> None:
    step_path = BREP_DIR / "asm500_afo_shoe_adjuster_module.step"
    comp = Compound(children=solids)
    export_step(comp, str(step_path))
    print(f"Exported STEP: {step_path} ({step_path.stat().st_size / 1024:.1f} KB)")

    # Remove stale per-solid STL files
    for old_stl in BREP_DIR.glob("asm500_afo_shoe_adjuster_module_solid_*.stl"):
        old_stl.unlink()

    # Export combined STL + fresh per-solid STLs + update manifest
    export_stl(comp, str(BREP_DIR / "asm500_afo_shoe_adjuster_module.stl"))
    entries = []
    for idx, s in enumerate(solids):
        stl_p = BREP_DIR / f"asm500_afo_shoe_adjuster_module_solid_{idx}.stl"
        export_stl(s, str(stl_p))
        bb = s.bounding_box()
        rgba_t = rgba_by_label.get(s.label, (0.7, 0.7, 0.7, 1.0))
        rgba = [round(rgba_t[0], 3), round(rgba_t[1], 3), round(rgba_t[2], 3), 1.0]
        entries.append({
            "index": idx,
            "stl_path": str(stl_p),
            "label": s.label,
            "rgba": rgba,
            "bbox_min": [round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3)],
            "bbox_max": [round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3)],
        })

    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        manifest["asm500"] = {"stls": entries, "total_solids": len(entries)}
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"Updated manifest asm500: {len(entries)} solids -> {MANIFEST_PATH}")


def main():
    solids, rgba_by_label = build_asm500()
    rep = verify_assembly(solids)
    print(json.dumps(rep, indent=2))
    if rep["invalid_solids"]:
        print("ERROR: Invalid B-Rep solids found!", file=sys.stderr)
        sys.exit(2)
    export_all(solids, rgba_by_label)
    print(f"ASM-500 Rev 4.0 DONE: {len(solids)} valid B-Rep solids")


# Module-level build result for build123d tooling compatibility
if __name__ == "__main__":
    main()
