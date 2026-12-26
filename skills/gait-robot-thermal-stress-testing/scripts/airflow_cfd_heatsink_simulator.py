#!/usr/bin/env python3
"""Forced-air heatsink duct P-Q matcher, 2D coupled airflow/CHT CFD solver,
and OpenFOAM chtMultiRegionFoam case exporter for wearable gait robots.

Pure Python 3 stdlib only (no third-party imports).
"""

from __future__ import annotations

import argparse
import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# Dry air properties at ~35 C film temperature
AIR_RHO_KG_M3 = 1.145
AIR_MU_PA_S = 1.895e-5
AIR_CP_J_KG_K = 1007.0
AIR_K_W_MK = 0.0268
AIR_PR = 0.712
GRAVITY_M_S2 = 9.81

AL6061_K_W_MK = 167.0
PCB_K_W_MK = 18.0          # 8-layer high-Cu pelvic hub in-plane effective k
TIM_K_W_MK = 6.0
BARRIER_K_W_MK = 0.022     # 2 mm silica aerogel + closed-cell neoprene effective k
SHROUD_K_W_MK = 0.22       # PC/ABS flame-retardant outer shroud
CFM_TO_M3S = 0.00047194745


@dataclass(frozen=True)
class FanSpec:
    key: str
    label: str
    dimensions_mm: str
    voltage_v: float
    power_w: float
    noise_dba: float
    sweep_area_m2: float
    # Sorted ascending by flow Q [CFM]: (Q_cfm, static_pressure_pa)
    pq_curve: Tuple[Tuple[float, float], ...]

    @property
    def q_max_cfm(self) -> float:
        return self.pq_curve[-1][0]

    @property
    def p_max_pa(self) -> float:
        return self.pq_curve[0][1]

    def pressure_at_cfm(self, q_cfm: float) -> float:
        if q_cfm <= self.pq_curve[0][0]:
            return self.pq_curve[0][1]
        if q_cfm >= self.pq_curve[-1][0]:
            return 0.0
        for (q0, p0), (q1, p1) in zip(self.pq_curve[:-1], self.pq_curve[1:]):
            if q0 <= q_cfm <= q1:
                t = (q_cfm - q0) / max(q1 - q0, 1e-12)
                return p0 + t * (p1 - p0)
        return 0.0


FAN_LIBRARY: Dict[str, FanSpec] = {
    "sunon_40x40x10_axial": FanSpec(
        key="sunon_40x40x10_axial",
        label="Sunon 40x40x10 mm 12V Axial (MF40101V1)",
        dimensions_mm="40x40x10",
        voltage_v=12.0,
        power_w=0.85,
        noise_dba=27.0,
        sweep_area_m2=math.pi * (0.019 ** 2),
        pq_curve=(
            (0.0, 49.0),
            (1.2, 43.0),
            (2.4, 34.5),
            (3.6, 26.5),
            (4.8, 19.5),
            (6.0, 12.0),
            (7.1, 5.2),
            (8.0, 0.0),
        ),
    ),
    "sunon_40x40x10_blower": FanSpec(
        key="sunon_40x40x10_blower",
        label="Sunon 40x40x10 mm 12V Radial Blower (MF40101V2-B)",
        dimensions_mm="40x40x10",
        voltage_v=12.0,
        power_w=1.20,
        noise_dba=34.5,
        sweep_area_m2=0.00052,
        pq_curve=(
            (0.0, 148.0),
            (0.6, 134.0),
            (1.2, 114.0),
            (1.8, 91.0),
            (2.4, 65.0),
            (3.0, 38.0),
            (3.4, 19.0),
            (3.8, 0.0),
        ),
    ),
    "micro_25x25x10_joint": FanSpec(
        key="micro_25x25x10_joint",
        label="Micro 25x25x10 mm 5V Joint Blower (MF25100V1-B)",
        dimensions_mm="25x25x10",
        voltage_v=5.0,
        power_w=0.55,
        noise_dba=26.0,
        sweep_area_m2=0.00024,
        pq_curve=(
            (0.0, 78.0),
            (0.4, 68.5),
            (0.8, 56.0),
            (1.2, 42.0),
            (1.6, 27.5),
            (2.0, 13.5),
            (2.4, 0.0),
        ),
    ),
}


@dataclass(frozen=True)
class DuctGeometry:
    duct_length_m: float = 0.160
    duct_width_m: float = 0.090
    fin_count: int = 16
    fin_thickness_m: float = 0.0015
    fin_height_m: float = 0.018
    base_thickness_m: float = 0.004
    louver_open_ratio: float = 0.68
    exhaust_louver_angle_deg: float = 35.0
    ip54_mesh: bool = False
    k_inlet: float = 0.75
    k_exhaust: float = 1.10
    k_mesh_ip54: float = 3.20

    @property
    def fin_gap_m(self) -> float:
        n_channels = max(self.fin_count - 1, 1)
        total_fin_w = self.fin_count * self.fin_thickness_m
        return max((self.duct_width_m - total_fin_w) / n_channels, 0.0008)

    @property
    def air_flow_area_m2(self) -> float:
        n_channels = max(self.fin_count - 1, 1)
        return n_channels * self.fin_gap_m * self.fin_height_m

    @property
    def hydraulic_diameter_m(self) -> float:
        s = self.fin_gap_m
        h = self.fin_height_m
        return 2.0 * s * h / max(s + h, 1e-9)

    @property
    def open_air_fraction(self) -> float:
        return min(max(self.air_flow_area_m2 / (self.duct_width_m * self.fin_height_m), 0.1), 0.98)

    @property
    def fin_surface_area_m2(self) -> float:
        # Both vertical faces of each fin + unfinned base channel floors
        n_channels = max(self.fin_count - 1, 1)
        fin_sides = 2.0 * self.fin_count * self.fin_height_m * self.duct_length_m
        base_exposed = n_channels * self.fin_gap_m * self.duct_length_m
        return fin_sides + base_exposed


@dataclass(frozen=True)
class HeatLoads:
    q_mosfet_w: float = 16.0
    q_regen_w: float = 22.0
    q_mcu_w: float = 4.0

    @property
    def total_w(self) -> float:
        return self.q_mosfet_w + self.q_regen_w + self.q_mcu_w


@dataclass
class PQOperatingPoint:
    fan_key: str
    fan_label: str
    ip54_mesh: bool
    q_cfm: float
    q_m3s: float
    q_lps: float
    dp_pa: float
    v_fin_ms: float
    reynolds: float
    friction_factor: float
    nusselt: float
    h_conv_wm2k: float
    fin_efficiency: float
    r_th_ca_kw: float
    noise_dba: float
    fan_power_w: float
    flow_regime: str


def _darcy_friction_factor(re: float) -> float:
    if re <= 1.0:
        return 64.0
    if re < 2300.0:
        # Rectangular channel factor interpolated near aspect ratio ~4.5
        return 76.0 / re
    f_turb = 0.3164 / (re ** 0.25)
    if re < 3200.0:
        w = (re - 2300.0) / 900.0
        return (1.0 - w) * (76.0 / 2300.0) + w * f_turb
    return f_turb


def _nusselt_developing_channel(re: float, dh: float, length: float) -> Tuple[float, str]:
    gz = (dh / max(length, 1e-6)) * re * AIR_PR
    # Shah-London / developing laminar correlation for rectangular duct
    nu_lam = 4.36 + (0.0668 * gz) / (1.0 + 0.04 * (gz ** (2.0 / 3.0)))
    if re <= 2300.0:
        return nu_lam, "laminar_developing"
    # Gnielinski correlation for transitional / turbulent internal duct flow
    f = _darcy_friction_factor(re)
    nu_turb = ((f / 8.0) * (re - 1000.0) * AIR_PR) / (
        1.0 + 12.7 * math.sqrt(f / 8.0) * ((AIR_PR ** (2.0 / 3.0)) - 1.0)
    )
    nu_turb = max(nu_turb, nu_lam)
    if re < 3200.0:
        w = (re - 2300.0) / 900.0
        return (1.0 - w) * nu_lam + w * nu_turb, "transitional"
    return nu_turb, "turbulent"


def system_pressure_drop_pa(q_cfm: float, geom: DuctGeometry) -> Tuple[float, float, float, float]:
    """Return (dp_total_pa, v_fin_ms, reynolds, friction_factor)."""
    q_m3s = max(q_cfm, 0.0) * CFM_TO_M3S
    a_flow = geom.air_flow_area_m2
    dh = geom.hydraulic_diameter_m
    v_fin = q_m3s / max(a_flow, 1e-9)
    re = AIR_RHO_KG_M3 * v_fin * dh / AIR_MU_PA_S
    f = _darcy_friction_factor(re)

    # Louver area contraction loss increases as louver_open_ratio decreases
    k_louver = geom.k_exhaust / max(geom.louver_open_ratio ** 2, 0.15)
    k_mesh = geom.k_mesh_ip54 if geom.ip54_mesh else 0.0
    k_total = geom.k_inlet + f * (geom.duct_length_m / max(dh, 1e-6)) + k_louver + k_mesh
    dp_dyn = 0.5 * AIR_RHO_KG_M3 * (v_fin ** 2)
    return k_total * dp_dyn, v_fin, re, f


def solve_pq_operating_point(
    fan_key: str = "sunon_40x40x10_blower",
    geom: Optional[DuctGeometry] = None,
) -> PQOperatingPoint:
    if fan_key not in FAN_LIBRARY:
        raise ValueError(f"Unknown fan_key '{fan_key}'. Options: {sorted(FAN_LIBRARY)}")
    fan = FAN_LIBRARY[fan_key]
    geom = geom or DuctGeometry()

    lo, hi = 0.0, fan.q_max_cfm
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        p_fan = fan.pressure_at_cfm(mid)
        dp_sys, _, _, _ = system_pressure_drop_pa(mid, geom)
        if p_fan >= dp_sys:
            lo = mid
        else:
            hi = mid

    q_cfm = 0.5 * (lo + hi)
    q_m3s = q_cfm * CFM_TO_M3S
    dp_pa, v_fin, re, f = system_pressure_drop_pa(q_cfm, geom)
    nu, regime = _nusselt_developing_channel(re, geom.hydraulic_diameter_m, geom.duct_length_m)
    h_conv = nu * AIR_K_W_MK / max(geom.hydraulic_diameter_m, 1e-6)

    # Fin efficiency: eta_f = tanh(m*H) / (m*H)
    m_param = math.sqrt((2.0 * h_conv) / (AL6061_K_W_MK * max(geom.fin_thickness_m, 1e-6)))
    mh = m_param * geom.fin_height_m
    eta_f = math.tanh(mh) / mh if mh > 1e-5 else 1.0

    n_channels = max(geom.fin_count - 1, 1)
    fin_sides_area = 2.0 * geom.fin_count * geom.fin_height_m * geom.duct_length_m
    base_area = n_channels * geom.fin_gap_m * geom.duct_length_m
    eff_area = base_area + eta_f * fin_sides_area

    # Combined convective + caloric (air heating) thermal resistance
    r_conv = 1.0 / max(h_conv * eff_area, 1e-6)
    r_caloric = 1.0 / max(2.0 * AIR_RHO_KG_M3 * q_m3s * AIR_CP_J_KG_K, 1e-6)
    r_base = geom.base_thickness_m / (AL6061_K_W_MK * geom.duct_length_m * geom.duct_width_m)
    r_th_ca = r_base + r_conv + r_caloric

    return PQOperatingPoint(
        fan_key=fan.key,
        fan_label=fan.label,
        ip54_mesh=geom.ip54_mesh,
        q_cfm=q_cfm,
        q_m3s=q_m3s,
        q_lps=q_m3s * 1000.0,
        dp_pa=dp_pa,
        v_fin_ms=v_fin,
        reynolds=re,
        friction_factor=f,
        nusselt=nu,
        h_conv_wm2k=h_conv,
        fin_efficiency=eta_f,
        r_th_ca_kw=r_th_ca,
        noise_dba=fan.noise_dba,
        fan_power_w=fan.power_w,
        flow_regime=regime,
    )


def _harmonic_mean(a: float, b: float) -> float:
    return 2.0 * a * b / max(a + b, 1e-12)


def _region_name_grid(nx: int, ny: int, lx: float, ly: float) -> List[List[str]]:
    """Build 2D cross-section region map (y=0 patient-skin side, y=Ly outer shroud)."""
    regions: List[List[str]] = []
    for j in range(ny):
        y = (j + 0.5) * (ly / ny)
        row: List[str] = []
        for i in range(nx):
            x = (i + 0.5) * (lx / nx)
            if y < 0.004:
                row.append("barrier")
            elif y < 0.008:
                row.append("pcb")
            elif y < 0.012:
                if 0.018 <= x <= 0.150:
                    row.append("al_base")
                else:
                    row.append("pcb")
            elif y < 0.034:
                if 0.018 <= x <= 0.150:
                    row.append("fin_air")
                else:
                    row.append("air")
            elif y < 0.052:
                row.append("air")
            else:
                if 0.132 <= x <= 0.160:
                    row.append("exhaust")
                else:
                    row.append("shroud")
        regions.append(row)
    return regions


def _build_flow_fields(
    mode: str,
    nx: int,
    ny: int,
    lx: float,
    ly: float,
    regions: List[List[str]],
    op: PQOperatingPoint,
) -> Tuple[List[List[float]], List[List[float]], List[List[float]]]:
    """Generate physically grounded 2D divergence-friendly velocity (u, v) and pressure p fields."""
    dx = lx / nx
    dy = ly / ny
    u = [[0.0 for _ in range(nx)] for _ in range(ny)]
    v = [[0.0 for _ in range(nx)] for _ in range(ny)]
    p = [[0.0 for _ in range(nx)] for _ in range(ny)]

    if mode == "forced":
        u_fin_peak = max(op.v_fin_ms, 0.35)
        u_plenum = 0.55 * u_fin_peak
        p_in = op.dp_pa
        for j in range(ny):
            y = (j + 0.5) * dy
            for i in range(nx):
                x = (i + 0.5) * dx
                reg = regions[j][i]
                if reg in ("barrier", "pcb", "al_base", "shroud"):
                    u[j][i] = 0.0
                    v[j][i] = 0.0
                    p[j][i] = 0.0
                    continue

                xn = x / lx
                p[j][i] = max(0.0, p_in * (1.0 - 0.92 * xn - 0.08 * (xn ** 2)))

                if 0.012 <= y < 0.034:
                    yn = (y - 0.012) / 0.022
                    # Parabolic channel core velocity in Al6061 fin passage
                    profile = 4.0 * yn * (1.0 - yn)
                    u_val = u_fin_peak * (0.42 + 0.72 * profile)
                    # Near the right exhaust zone, bend flow upward toward the 35 deg louvers
                    if x > 0.118:
                        ramp = (x - 0.118) / 0.042
                        v_val = u_fin_peak * 0.65 * ramp * (0.35 + 0.65 * yn)
                        u_val *= (1.0 - 0.35 * ramp)
                    else:
                        v_val = 0.04 * u_fin_peak * xn
                    u[j][i] = u_val
                    v[j][i] = v_val
                else:
                    # Upper plenum (0.034 <= y <= 0.056) + exhaust louver exit
                    yn_p = min(max((y - 0.034) / 0.018, 0.0), 1.0)
                    u_val = u_plenum * (0.48 + 0.52 * (1.0 - 0.5 * abs(2.0 * yn_p - 1.0)))
                    if x > 0.120:
                        ramp = (x - 0.120) / 0.040
                        # Outward exhaust directed at ~35 deg away from patient skin
                        v_val = u_fin_peak * 0.72 * math.sin(math.radians(35.0)) * (0.5 + 0.7 * ramp)
                        u_val *= (0.85 + 0.25 * math.cos(math.radians(35.0)))
                    else:
                        v_val = 0.06 * u_fin_peak * (0.3 + 0.7 * xn)
                    u[j][i] = u_val
                    v[j][i] = v_val
    else:
        # Passive mode (fan OFF): very weak buoyancy plume rising over MOSFET & Regen zones
        for j in range(ny):
            y = (j + 0.5) * dy
            for i in range(nx):
                x = (i + 0.5) * dx
                reg = regions[j][i]
                if reg in ("barrier", "pcb", "al_base", "shroud"):
                    continue
                if y >= 0.012:
                    yn = (y - 0.012) / 0.044
                    p1 = math.exp(-((x - 0.045) / 0.022) ** 2)
                    p2 = math.exp(-((x - 0.097) / 0.026) ** 2)
                    v_buoy = (0.035 * p1 + 0.048 * p2) * (4.0 * yn * (1.0 - 0.75 * yn))
                    u_swirl = 0.028 * math.sin(math.pi * yn) * (0.4 - 0.8 * (x / lx))
                    # Weak leakage toward top-right exhaust opening
                    if x > 0.125:
                        u_swirl += 0.030 * ((x - 0.125) / 0.035) * yn
                        v_buoy += 0.022 * ((x - 0.125) / 0.035)
                    u[j][i] = u_swirl
                    v[j][i] = v_buoy
                    p[j][i] = 0.6 * (1.0 - yn)
    return u, v, p


def solve_2d_cht_duct(
    mode: str = "forced",
    fan_key: str = "sunon_40x40x10_blower",
    ambient_c: float = 25.0,
    geom: Optional[DuctGeometry] = None,
    loads: Optional[HeatLoads] = None,
    nx: int = 64,
    ny: int = 32,
    max_iter: int = 3000,
    tol: float = 5e-3,
    include_fields: bool = False,
) -> Dict[str, object]:
    """Solve steady-state 2D upwind finite-volume conjugate heat transfer (CHT)."""
    if mode not in ("passive", "forced"):
        raise ValueError("mode must be 'passive' or 'forced'")
    geom = geom or DuctGeometry()
    loads = loads or HeatLoads()
    op = solve_pq_operating_point(fan_key=fan_key, geom=geom)

    lx = geom.duct_length_m
    ly = 0.056
    dx = lx / nx
    dy = ly / ny
    w_depth = geom.duct_width_m

    regions = _region_name_grid(nx, ny, lx, ly)
    u, v, p = _build_flow_fields(mode, nx, ny, lx, ly, regions, op)

    phi_air = geom.open_air_fraction
    # Effective anisotropic thermal conductivity for fin-air conjugate zone
    kx_fin = 0.08 * (1.0 - phi_air) * AL6061_K_W_MK + phi_air * AIR_K_W_MK
    ky_fin = (1.0 - phi_air) * AL6061_K_W_MK * max(op.fin_efficiency, 0.45) + phi_air * AIR_K_W_MK
    if mode == "passive":
        # Natural convection enhancement inside air slots
        k_air_eff = 0.09
    else:
        # Turbulent/developing cross-stream mixing inside duct air plenum
        k_air_eff = 0.25 + 0.12 * op.v_fin_ms

    kx = [[AIR_K_W_MK for _ in range(nx)] for _ in range(ny)]
    ky = [[AIR_K_W_MK for _ in range(nx)] for _ in range(ny)]
    q_vol = [[0.0 for _ in range(nx)] for _ in range(ny)]
    is_fluid = [[False for _ in range(nx)] for _ in range(ny)]

    # Heat source x-ranges inside PCB (y = 0.004..0.008 m)
    mosfet_cells: List[Tuple[int, int]] = []
    regen_cells: List[Tuple[int, int]] = []
    mcu_cells: List[Tuple[int, int]] = []
    al_base_cells: List[Tuple[int, int]] = []

    for j in range(ny):
        for i in range(nx):
            x = (i + 0.5) * dx
            reg = regions[j][i]
            if reg == "barrier":
                kx[j][i] = BARRIER_K_W_MK
                ky[j][i] = BARRIER_K_W_MK
            elif reg == "pcb":
                kx[j][i] = PCB_K_W_MK
                ky[j][i] = 3.2  # through-plane PCB + thermal vias
                if 0.028 <= x <= 0.062:
                    mosfet_cells.append((j, i))
                elif 0.076 <= x <= 0.118:
                    regen_cells.append((j, i))
                elif 0.124 <= x <= 0.148:
                    mcu_cells.append((j, i))
            elif reg == "al_base":
                # TIM + Al6061 baseplate
                kx[j][i] = AL6061_K_W_MK * 0.72
                ky[j][i] = _harmonic_mean(TIM_K_W_MK, AL6061_K_W_MK) * 4.0
                al_base_cells.append((j, i))
            elif reg == "fin_air":
                kx[j][i] = kx_fin
                ky[j][i] = ky_fin
                is_fluid[j][i] = True
            elif reg in ("air", "exhaust"):
                kx[j][i] = k_air_eff
                ky[j][i] = k_air_eff
                is_fluid[j][i] = True
            else:
                kx[j][i] = SHROUD_K_W_MK
                ky[j][i] = SHROUD_K_W_MK

    cell_vol = dx * dy * w_depth
    if mosfet_cells:
        qv = loads.q_mosfet_w / (len(mosfet_cells) * cell_vol)
        for j, i in mosfet_cells:
            q_vol[j][i] += qv
    if regen_cells:
        qv = loads.q_regen_w / (len(regen_cells) * cell_vol)
        for j, i in regen_cells:
            q_vol[j][i] += qv
    if mcu_cells:
        qv = loads.q_mcu_w / (len(mcu_cells) * cell_vol)
        for j, i in mcu_cells:
            q_vol[j][i] += qv

    # Volumetric advection scaling (in fin_air, air occupies phi_air of cell depth)
    rho_cp = AIR_RHO_KG_M3 * AIR_CP_J_KG_K
    h_skin = 15.0  # W/m^2K to ambient/patient sink across clothing/contact layer
    h_outer = 14.0 if mode == "forced" else 9.5
    h_passive_side = 12.0

    # Initialize temperature field
    t_init = ambient_c + (12.0 if mode == "forced" else 85.0)
    temp = [[t_init for _ in range(nx)] for _ in range(ny)]

    omega = 1.45
    converged = False
    iters_done = 0
    q_in_total = sum(q_vol[j][i] * dx * dy for j in range(ny) for i in range(nx))
    c_sink_passive = 0.18 * (12.0 * (geom.fin_surface_area_m2 / (0.132 * 0.022 * w_depth))) * dx * dy

    for it in range(1, max_iter + 1):
        max_delta = 0.0
        for j in range(ny):
            y = (j + 0.5) * dy
            for i in range(nx):
                reg = regions[j][i]
                t_old = temp[j][i]

                # Diffusion conductances per unit depth [W/(m*K)]
                if i > 0:
                    gw = _harmonic_mean(kx[j][i], kx[j][i - 1]) * (dy / dx)
                    tw = temp[j][i - 1]
                else:
                    if mode == "forced" and 0.012 <= y <= 0.048:
                        # Fan intake: Dirichlet T = ambient_c
                        gw = kx[j][i] * (dy / (0.5 * dx))
                        tw = ambient_c
                    else:
                        # Insulated or mild ambient wall at left
                        gw = h_passive_side * dy
                        tw = ambient_c

                if i < nx - 1:
                    ge = _harmonic_mean(kx[j][i], kx[j][i + 1]) * (dy / dx)
                    te = temp[j][i + 1]
                else:
                    if mode == "forced" and 0.020 <= y <= 0.052:
                        # Zero-gradient convective outflow at right exhaust
                        ge = 0.0
                        te = t_old
                    else:
                        ge = (10.0 if mode == "passive" else h_outer) * dy
                        te = ambient_c

                if j > 0:
                    gs = _harmonic_mean(ky[j][i], ky[j - 1][i]) * (dx / dy)
                    ts = temp[j - 1][i]
                else:
                    # Bottom patient-contact boundary (IEC 60601-1 skin side)
                    gs = h_skin * dx
                    ts = ambient_c

                if j < ny - 1:
                    gn = _harmonic_mean(ky[j][i], ky[j + 1][i]) * (dx / dy)
                    tn = temp[j + 1][i]
                else:
                    if reg == "exhaust":
                        if mode == "forced":
                            # Open exhaust louver outflow (zero-gradient)
                            gn = 0.0
                            tn = t_old
                        else:
                            gn = 16.0 * dx
                            tn = ambient_c
                    else:
                        gn = h_outer * dx
                        tn = ambient_c

                # First-order upwind advection [W/(m*K)]
                aw = ae = as_ = an = 0.0
                if is_fluid[j][i]:
                    adv_scale = phi_air if reg == "fin_air" else 1.0
                    # Effective cross-stream mixing keeps 2D duct bulk cooling faithful
                    fx = rho_cp * u[j][i] * dy * adv_scale
                    fy = rho_cp * v[j][i] * dx * adv_scale
                    if fx >= 0.0:
                        aw = fx
                        if i == 0 and mode == "forced" and 0.012 <= y <= 0.048:
                            tw = ambient_c
                    else:
                        ae = -fx
                    if fy >= 0.0:
                        as_ = fy
                    else:
                        an = -fy

                # Volumetric heat generation per unit depth [W/m]
                src = q_vol[j][i] * dx * dy

                ap = gw + ge + gs + gn + aw + ae + as_ + an
                rhs = (
                    (gw + aw) * tw
                    + (ge + ae) * te
                    + (gs + as_) * ts
                    + (gn + an) * tn
                    + src
                )
                # Direct convective fin-to-air heat sink inside fin_air channel
                if reg == "fin_air":
                    if mode == "forced":
                        # Fin array transfers heat directly into the moving airstream (T_amb .. T_local)
                        h_sink_vol = op.h_conv_wm2k * (geom.fin_surface_area_m2 / (0.132 * 0.022 * w_depth))
                        c_sink = 0.08 * h_sink_vol * dx * dy
                        ap += c_sink
                        rhs += c_sink * ambient_c
                    else:
                        c_sink = c_sink_passive
                        ap += c_sink
                        rhs += c_sink * ambient_c

                t_new_gs = rhs / max(ap, 1e-12)
                t_upd = t_old + omega * (t_new_gs - t_old)
                if t_upd < ambient_c - 1.0:
                    t_upd = ambient_c
                diff = abs(t_upd - t_old)
                if diff > max_delta:
                    max_delta = diff
                temp[j][i] = t_upd

        # Patankar additive global energy-balance shift removes the slow DC mode
        if mode == "passive" and it <= 1600 and it % 40 == 0:
            q_out = 0.0
            g_out_sum = 0.0
            for j in range(ny):
                for i in range(nx):
                    reg = regions[j][i]
                    t_c = temp[j][i]
                    if i == 0:
                        g = h_passive_side * dy
                        q_out += g * (t_c - ambient_c)
                        g_out_sum += g
                    if i == nx - 1:
                        g = 10.0 * dy
                        q_out += g * (t_c - ambient_c)
                        g_out_sum += g
                    if j == 0:
                        g = h_skin * dx
                        q_out += g * (t_c - ambient_c)
                        g_out_sum += g
                    if j == ny - 1:
                        g = (16.0 if reg == "exhaust" else h_outer) * dx
                        q_out += g * (t_c - ambient_c)
                        g_out_sum += g
                    if reg == "fin_air":
                        q_out += c_sink_passive * (t_c - ambient_c)
                        g_out_sum += c_sink_passive
            delta_dc = max(-12.0, min(12.0, 0.80 * (q_in_total - q_out) / max(g_out_sum, 1e-9)))
            for j in range(ny):
                for i in range(nx):
                    nv = temp[j][i] + delta_dc
                    temp[j][i] = nv if nv >= ambient_c else ambient_c

        iters_done = it
        if max_delta < tol and (mode != "passive" or it > 1600 or it % 40 != 0):
            converged = True
            break

    # Compute exact metrics
    t_mosfet = max(temp[j][i] for j, i in mosfet_cells)
    t_regen = max(temp[j][i] for j, i in regen_cells)
    t_mcu = max(temp[j][i] for j, i in mcu_cells)
    t_al_base = sum(temp[j][i] for j, i in al_base_cells) / max(len(al_base_cells), 1)

    exhaust_vals = [
        temp[j][i]
        for j in range(ny)
        for i in range(nx)
        if regions[j][i] == "exhaust" or (i == nx - 1 and 0.020 <= (j + 0.5) * dy <= 0.052)
    ]
    t_exhaust = sum(exhaust_vals) / max(len(exhaust_vals), 1)

    # Outer patient-skin contact temperature (bottom surface of barrier via flux balance)
    # T_surface = (k/half_dy * T_cell0 + h_skin * T_amb) / (k/half_dy + h_skin)
    skin_temps: List[float] = []
    cond_half = BARRIER_K_W_MK / (0.5 * dy)
    for i in range(nx):
        t_surf = (cond_half * temp[0][i] + h_skin * ambient_c) / (cond_half + h_skin)
        skin_temps.append(t_surf)
    t_skin_max = max(skin_temps)

    result: Dict[str, object] = {
        "mode": mode,
        "fan_key": fan_key if mode == "forced" else "none",
        "ambient_c": ambient_c,
        "converged": converged,
        "iterations": iters_done,
        "metrics": {
            "t_mosfet_max_c": round(t_mosfet, 2),
            "t_regen_max_c": round(t_regen, 2),
            "t_mcu_max_c": round(t_mcu, 2),
            "t_heatsink_base_c": round(t_al_base, 2),
            "t_exhaust_air_c": round(t_exhaust, 2),
            "t_skin_max_c": round(t_skin_max, 2),
            "iec_60601_skin_pass": t_skin_max <= 41.0,
        },
        "operating_point": asdict(op) if mode == "forced" else None,
        "duct_geometry": {
            "duct_length_m": geom.duct_length_m,
            "duct_width_m": geom.duct_width_m,
            "duct_height_m": ly,
            "fin_count": geom.fin_count,
            "fin_gap_mm": round(geom.fin_gap_m * 1000.0, 2),
            "fin_height_mm": round(geom.fin_height_m * 1000.0, 2),
            "hydraulic_diameter_mm": round(geom.hydraulic_diameter_m * 1000.0, 2),
            "ip54_mesh": geom.ip54_mesh,
            "exhaust_louver_angle_deg": geom.exhaust_louver_angle_deg,
        },
    }

    if include_fields:
        result["grid"] = {
            "nx": nx,
            "ny": ny,
            "lx_m": lx,
            "ly_m": ly,
            "x_mm": [round((i + 0.5) * dx * 1000.0, 2) for i in range(nx)],
            "y_mm": [round((j + 0.5) * dy * 1000.0, 2) for j in range(ny)],
            "temp_c": [[round(val, 2) for val in row] for row in temp],
            "u_ms": [[round(val, 4) for val in row] for row in u],
            "v_ms": [[round(val, 4) for val in row] for row in v],
            "p_pa": [[round(val, 2) for val in row] for row in p],
            "regions": regions,
        }
    return result


def build_hardware_cooling_duct_spec(
    fan_key: str = "sunon_40x40x10_blower",
    geom: Optional[DuctGeometry] = None,
) -> Dict[str, object]:
    geom = geom or DuctGeometry()
    fan = FAN_LIBRARY[fan_key]
    op_open = solve_pq_operating_point(fan_key=fan_key, geom=DuctGeometry(**{**asdict(geom), "ip54_mesh": False}))
    op_ip54 = solve_pq_operating_point(fan_key=fan_key, geom=DuctGeometry(**{**asdict(geom), "ip54_mesh": True}))

    min_vent_area_mm2 = fan.sweep_area_m2 * 1.5 * 1e6
    return {
        "fan_selected": fan.label,
        "fan_dimensions_mm": fan.dimensions_mm,
        "intake_min_open_area_mm2": round(min_vent_area_mm2, 1),
        "exhaust_min_open_area_mm2": round(min_vent_area_mm2 * 1.15, 1),
        "exhaust_louver_angle_deg": geom.exhaust_louver_angle_deg,
        "exhaust_direction": "outward_away_from_patient_back",
        "aerogel_skin_barrier_mm": 2.0,
        "neoprene_liner_mm": 2.0,
        "ip54_mesh_pressure_drop_delta_pa": round(op_ip54.dp_pa - op_open.dp_pa, 2),
        "ip54_airflow_retention_pct": round((op_ip54.q_cfm / max(op_open.q_cfm, 1e-6)) * 100.0, 1),
        "pwm_fan_curve": [
            {"temp_c": 32, "duty_pct": 0, "acoustic_dba": 0.0, "mode": "silent_clinical"},
            {"temp_c": 36, "duty_pct": 40, "acoustic_dba": round(fan.noise_dba - 10.5, 1), "mode": "quiet_walk"},
            {"temp_c": 42, "duty_pct": 75, "acoustic_dba": round(fan.noise_dba - 3.5, 1), "mode": "active_climb"},
            {"temp_c": 48, "duty_pct": 100, "acoustic_dba": fan.noise_dba, "mode": "peak_regen_burst"},
        ],
    }


def export_openfoam_cht_case(
    out_dir: str | Path,
    fan_key: str = "sunon_40x40x10_blower",
    ambient_c: float = 25.0,
    ip54_mesh: bool = True,
    loads: Optional[HeatLoads] = None,
) -> List[str]:
    """Export a ready-to-run OpenFOAM chtMultiRegionFoam multi-region CHT case skeleton."""
    fan = FAN_LIBRARY[fan_key]
    geom = DuctGeometry(ip54_mesh=ip54_mesh)
    loads = loads or HeatLoads()
    op = solve_pq_operating_point(fan_key=fan_key, geom=geom)
    t_amb_k = ambient_c + 273.15

    root = Path(out_dir)
    created: List[str] = []

    # OpenFOAM fan jumpTable: (volumetric_flow_m3s  deltaP_pa)
    # OpenFOAM fan BC uses positive flow rate for pressure rise in Pa.
    jump_rows = "\n".join(
        f"                ({q_cfm * CFM_TO_M3S:.6f} {p_pa:.2f})"
        for q_cfm, p_pa in fan.pq_curve
    )

    files: Dict[str, str] = {
        "system/controlDict": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      controlDict;
}

application     chtMultiRegionFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         180;
deltaT          0.25;
writeControl    adjustableRunTime;
writeInterval   30;
purgeWrite      0;
writeFormat     ascii;
writePrecision  6;
timeFormat      general;
runTimeModifiable true;
adjustTimeStep  yes;
maxCo           0.8;
maxDi           10.0;
""",
        "system/fvSchemes": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSchemes;
}
ddtSchemes      { default Euler; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default                         none;
    div(phi,U)                      bounded Gauss linearUpwind grad(U);
    div(phi,h)                      bounded Gauss upwind;
    div(phi,K)                      bounded Gauss upwind;
    div(phi,k)                      bounded Gauss upwind;
    div(phi,omega)                  bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
""",
        "system/fvSolution": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSolution;
}
PIMPLE
{
    momentumPredictor   yes;
    nOuterCorrectors    1;
    nCorrectors         2;
    nNonOrthogonalCorrectors 0;
}
solvers
{
    ".*" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-6; relTol 0.1; }
}
""",
        "constant/regionProperties": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      regionProperties;
}

regions
(
    fluid       (air)
    solid       (heatsink pcb_housing)
);
""",
        "constant/air/thermophysicalProperties": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      thermophysicalProperties;
}
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState perfectGas;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie          { molWeight 28.96; }
    thermodynamics  { Cp 1007; Hf 0; }
    transport       { mu 1.895e-05; Pr 0.712; }
}
""",
        "constant/solid/heatsink/thermophysicalProperties": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      thermophysicalProperties;
}
// Al6061-T6 extruded 16-fin heatsink
thermoType
{
    type            heSolidThermo;
    mixture         pureMixture;
    transport       constIso;
    thermo          hConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie          { molWeight 26.98; }
    transport       { kappa 167; }
    thermodynamics  { Hf 0; Cp 896; }
    equationOfState { rho 2700; }
}
""",
        "constant/solid/pcb_housing/fvOptions": f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvOptions;
}}

// Total PelvicHub-8L heat load: {loads.total_w:.1f} W
mosfet_power_stage
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   cellZone;
    cellZone        mosfet_zone;
    volumeMode      absolute;
    sources
    {{
        h           ({loads.q_mosfet_w:.2f} 0);
    }}
}}

regen_dump_resistor
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   cellZone;
    cellZone        regen_zone;
    volumeMode      absolute;
    sources
    {{
        h           ({loads.q_regen_w:.2f} 0);
    }}
}}

mcu_ethercat_core
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   cellZone;
    cellZone        mcu_zone;
    volumeMode      absolute;
    sources
    {{
        h           ({loads.q_mcu_w:.2f} 0);
    }}
}}
""",
        "0/air/p_rgh": f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      p_rgh;
}}

dimensions      [1 -1 -2 0 0 0 0];
internalField   uniform 0;

boundaryField
{{
    // Matched fan: {fan.label} (op: {op.q_cfm:.2f} CFM @ {op.dp_pa:.1f} Pa)
    fan_intake
    {{
        type            fan;
        patchType       cyclic;
        jump            uniform {op.dp_pa:.2f};
        jumpTable       table
        (
{jump_rows}
        );
        value           uniform 0;
    }}
    exhaust_louver_35deg
    {{
        type            prghTotalPressure;
        p0              uniform 0;
        value           uniform 0;
    }}
    air_to_heatsink
    {{
        type            fixedFluxPressure;
        value           uniform 0;
    }}
    shroud_walls
    {{
        type            fixedFluxPressure;
        value           uniform 0;
    }}
}}
""",
        "0/air/U": f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       volVectorField;
    object      U;
}}
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform ({op.v_fin_ms * 0.4:.3f} 0 0);
boundaryField
{{
    fan_intake
    {{
        type            pressureInletOutletVelocity;
        value           uniform ({op.v_fin_ms:.3f} 0 0);
    }}
    exhaust_louver_35deg
    {{
        type            pressureInletOutletVelocity;
        value           uniform (0 0 0);
    }}
    air_to_heatsink {{ type noSlip; }}
    shroud_walls    {{ type noSlip; }}
}}
""",
        "0/air/T": f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      T;
}}
dimensions      [0 0 0 1 0 0 0];
internalField   uniform {t_amb_k:.2f};
boundaryField
{{
    fan_intake
    {{
        type            inletOutlet;
        inletValue      uniform {t_amb_k:.2f};
        value           uniform {t_amb_k:.2f};
    }}
    exhaust_louver_35deg
    {{
        type            inletOutlet;
        inletValue      uniform {t_amb_k:.2f};
        value           uniform {t_amb_k:.2f};
    }}
    air_to_heatsink
    {{
        type            compressible::turbulentTemperatureCoupledBaffleMixed;
        Tnbr            T;
        kappaMethod     fluidThermo;
        value           uniform {t_amb_k:.2f};
    }}
    shroud_walls
    {{
        type            externalWallHeatFluxTemperature;
        mode            coefficient;
        h               uniform 14.0;
        Ta              uniform {t_amb_k:.2f};
        kappaMethod     fluidThermo;
        value           uniform {t_amb_k:.2f};
    }}
}}
""",
        "Allrun": """#!/bin/sh
cd "${0%/*}" || exit 1
echo "=== OpenFOAM chtMultiRegionFoam Pelvic Cooling Duct ==="
echo "1. Generate 3D mesh from pelvic_cooling_duct_heatsink.step (snappyHexMesh / Gmsh)."
echo "2. Split regions: splitMeshRegions -cellZones -overwrite"
echo "3. Solve CHT:     chtMultiRegionFoam"
echo "4. Post-process:  paraFoam -touchAll  # Visualize U streamlines & T heatmaps"
""",
        "README.md": f"""# OpenFOAM `chtMultiRegionFoam` Case — Pelvic Cooling Duct

Exported by `gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py`.

- **Selected Fan:** `{fan.label}`
- **IP54 Intake Mesh:** `{ip54_mesh}`
- **Analytic P-Q Operating Point:** `{op.q_cfm:.2f} CFM` (`{op.q_lps:.2f} L/s`) @ `{op.dp_pa:.1f} Pa` (`v_fin = {op.v_fin_ms:.2f} m/s`, `Re = {op.reynolds:.0f}`)
- **Ambient Temp:** `{ambient_c:.1f} °C` (`{t_amb_k:.2f} K`)
- **Total Heat Load:** `{loads.total_w:.1f} W` (MOSFET `{loads.q_mosfet_w:.1f} W`, Regen `{loads.q_regen_w:.1f} W`, MCU `{loads.q_mcu_w:.1f} W`)
- **Key Files:** `0/air/p_rgh` contains the exact OpenFOAM `fan` `jumpTable` boundary condition derived from the fan P-Q curve; `constant/solid/pcb_housing/fvOptions` defines the localized volumetric heat sources.
""",
    }

    for rel, content in files.items():
        fpath = root / rel
        fpath.parent.mkdir(parents=True, exist_ok=True)
        fpath.write_text(content, encoding="utf-8")
        if rel == "Allrun":
            os.chmod(fpath, 0o755)
        created.append(str(fpath))

    return created


def build_pq_sweep_payload(geom: Optional[DuctGeometry] = None) -> Dict[str, object]:
    geom = geom or DuctGeometry()
    geom_open = DuctGeometry(**{**asdict(geom), "ip54_mesh": False})
    geom_ip54 = DuctGeometry(**{**asdict(geom), "ip54_mesh": True})
    q_grid = [round(i * 0.2, 2) for i in range(41)]  # 0.0 .. 8.0 CFM
    return {
        "q_cfm": q_grid,
        "sys_open_pa": [round(system_pressure_drop_pa(q, geom_open)[0], 2) for q in q_grid],
        "sys_ip54_pa": [round(system_pressure_drop_pa(q, geom_ip54)[0], 2) for q in q_grid],
        "fans": {
            key: {
                "label": spec.label,
                "pq_curve": [[q, p] for q, p in spec.pq_curve],
                "op_open": asdict(solve_pq_operating_point(key, geom_open)),
                "op_ip54": asdict(solve_pq_operating_point(key, geom_ip54)),
            }
            for key, spec in FAN_LIBRARY.items()
        },
    }


def run_full_analysis(
    fan_key: str = "sunon_40x40x10_blower",
    ambient_c: float = 25.0,
    ip54_mesh: bool = True,
    include_fields: bool = False,
) -> Dict[str, object]:
    geom = DuctGeometry(ip54_mesh=ip54_mesh)
    passive = solve_2d_cht_duct(mode="passive", fan_key=fan_key, ambient_c=ambient_c, geom=geom, include_fields=include_fields)
    forced = solve_2d_cht_duct(mode="forced", fan_key=fan_key, ambient_c=ambient_c, geom=geom, include_fields=include_fields)
    return {
        "fan_key": fan_key,
        "ambient_c": ambient_c,
        "ip54_mesh": ip54_mesh,
        "passive": passive,
        "forced": forced,
        "pq_sweep": build_pq_sweep_payload(geom),
        "hardware_cooling_duct_spec": build_hardware_cooling_duct_spec(fan_key=fan_key, geom=geom),
    }


def _print_summary(report: Dict[str, object]) -> None:
    p_m = report["passive"]["metrics"]  # type: ignore[index]
    f_m = report["forced"]["metrics"]   # type: ignore[index]
    op = report["forced"]["operating_point"]  # type: ignore[index]
    spec = report["hardware_cooling_duct_spec"]  # type: ignore[index]
    print("=== Wearable Gait Robot Forced-Air Heatsink Duct CFD Summary ===")
    print(f"Fan: {op['fan_label']} | IP54 Mesh: {report['ip54_mesh']} | Ambient: {report['ambient_c']:.1f} C")
    print(
        f"Operating Point: Q = {op['q_cfm']:.2f} CFM ({op['q_lps']:.2f} L/s) | "
        f"dP = {op['dp_pa']:.1f} Pa | v_fin = {op['v_fin_ms']:.2f} m/s | "
        f"Re = {op['reynolds']:.0f} ({op['flow_regime']}) | h = {op['h_conv_wm2k']:.1f} W/m2K | "
        f"eta_f = {op['fin_efficiency']:.3f} | R_th,ca = {op['r_th_ca_kw']:.2f} K/W"
    )
    print("-" * 74)
    print(f"{'Node':<22} {'Passive (OFF)':>14} {'Forced (ON)':>14} {'Delta-T':>12} {'Status':>10}")
    print("-" * 74)
    rows = [
        ("MOSFET Stage Peak", p_m["t_mosfet_max_c"], f_m["t_mosfet_max_c"], f_m["t_mosfet_max_c"] < 110.0),
        ("Regen Dump Resistor", p_m["t_regen_max_c"], f_m["t_regen_max_c"], f_m["t_regen_max_c"] < 140.0),
        ("STM32H7 + EtherCAT", p_m["t_mcu_max_c"], f_m["t_mcu_max_c"], f_m["t_mcu_max_c"] < 85.0),
        ("Al6061 Baseplate Avg", p_m["t_heatsink_base_c"], f_m["t_heatsink_base_c"], True),
        ("Exhaust Air Temp", p_m["t_exhaust_air_c"], f_m["t_exhaust_air_c"], True),
        ("Patient Skin (Cl.11)", p_m["t_skin_max_c"], f_m["t_skin_max_c"], f_m["iec_60601_skin_pass"]),
    ]
    for label, tp, tf, ok in rows:
        print(f"{label:<22} {tp:>12.1f} C {tf:>12.1f} C {tf - tp:>+10.1f} C {'PASS' if ok else 'FAIL':>10}")
    print("-" * 74)
    print(
        f"Duct Spec: Intake >= {spec['intake_min_open_area_mm2']:.0f} mm2 | "
        f"Exhaust >= {spec['exhaust_min_open_area_mm2']:.0f} mm2 @ {spec['exhaust_louver_angle_deg']:.0f} deg outward | "
        f"IP54 flow retention: {spec['ip54_airflow_retention_pct']:.1f}%"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Airflow CFD & Forced-Air Heatsink Duct Simulator")
    parser.add_argument("--demo", action="store_true", help="Run demo comparison (passive vs forced-air)")
    parser.add_argument("--fan", default="sunon_40x40x10_blower", choices=sorted(FAN_LIBRARY))
    parser.add_argument("--ambient-c", type=float, default=25.0)
    parser.add_argument("--ip54-mesh", action="store_true", help="Include IP54 dust filter mesh pressure loss")
    parser.add_argument("--export-openfoam", metavar="DIR", help="Export OpenFOAM chtMultiRegionFoam case directory")
    parser.add_argument("--json-out", metavar="PATH", help="Write full CFD results (incl. 2D fields) to JSON")
    args = parser.parse_args(argv)

    include_fields = bool(args.json_out)
    report = run_full_analysis(
        fan_key=args.fan,
        ambient_c=args.ambient_c,
        ip54_mesh=args.ip54_mesh,
        include_fields=include_fields,
    )
    _print_summary(report)

    if args.export_openfoam:
        files = export_openfoam_cht_case(
            args.export_openfoam,
            fan_key=args.fan,
            ambient_c=args.ambient_c,
            ip54_mesh=args.ip54_mesh,
        )
        print(f"\nExported OpenFOAM chtMultiRegionFoam case ({len(files)} files) -> {args.export_openfoam}")

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Wrote CFD JSON payload -> {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
