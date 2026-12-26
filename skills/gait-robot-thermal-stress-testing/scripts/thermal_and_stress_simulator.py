#!/usr/bin/env python3
"""
Extreme Thermal & Stress Simulator + Heatsink Designer for Wearable Gait Robots.

Pure Python 3 standard library ONLY.
Models a coupled 6-node electro-thermal Cauer RC network:
  1. T_winding : QDD motor stator copper winding (R_cu(T) = +0.393%/C)
  2. T_j       : MOSFET / driver junction (R_DS(on)(T) = +0.55%/C)
  3. T_pcb     : Multi-layer Cu PCB spreading plane (2 oz / 3 oz)
  4. T_regen   : Active regen brake chopper dump resistor
  5. T_housing : Al6061 outward finned housing
  6. T_skin    : Patient cuff / skin-contact surface (IEC 60601-1 41C/43C limit)

Runs 6 extreme stress scenarios with optional firmware I2t foldback + 500 ms
stall watchdog, compares 4 heatsink/cooling stacks, and exports zero-heap
Embedded C99 (.h) & C++20 (.hpp) thermal derating guard headers.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


ALPHA_CU = 0.00393      # Copper winding temp coeff [1/K]
ALPHA_RDS = 0.0055      # Silicon MOSFET R_DS(on) temp coeff [1/K]


@dataclass
class RobotThermalProfile:
    name: str
    v_bus_v: float
    i_cont_a: float
    i_peak_a: float
    r_phase_25c_ohm: float
    r_ds_25c_ohm: float
    f_sw_hz: float
    q_g_nc: float
    p_iron_w: float
    p_regen_pulse_w: float
    # Thermal resistances [K/W] & capacitances [J/K]
    r_wh: float         # Winding -> Housing (vacuum potted)
    c_winding: float
    r_jp: float         # Junction -> PCB via matrix
    c_j: float
    r_ph: float         # PCB -> Housing TIM
    c_pcb: float
    r_ha: float         # Housing -> Ambient (natural convection w/ fins)
    c_housing: float
    r_hs: float         # Housing -> Skin cuff (with aerogel/PCM barrier)
    r_sa: float         # Skin -> Ambient
    c_skin: float
    r_reg_a: float      # Regen dump resistor -> Ambient
    c_regen: float
    # Default protection thresholds
    foldback_start_tj_c: float = 95.0
    foldback_max_tj_c: float = 122.0
    foldback_start_tw_c: float = 98.0
    foldback_start_skin_c: float = 38.0
    stall_trip_s: float = 0.50


PROFILES: Dict[str, RobotThermalProfile] = {
    "exo12dof_48v": RobotThermalProfile(
        name="12-DOF Clinical Exo (48 V, JointRing-6L 3 oz, ASM-200A QDD)",
        v_bus_v=48.0, i_cont_a=12.0, i_peak_a=38.0,
        r_phase_25c_ohm=0.068, r_ds_25c_ohm=0.0018, f_sw_hz=25000.0, q_g_nc=95.0,
        p_iron_w=2.4, p_regen_pulse_w=205.0,
        r_wh=1.35, c_winding=95.0,
        r_jp=1.65, c_j=0.22,
        r_ph=1.10, c_pcb=42.0,
        r_ha=1.95, c_housing=360.0,
        r_hs=4.80, r_sa=1.80, c_skin=110.0,
        r_reg_a=1.15, c_regen=55.0,
    ),
    "gaitlite_w1_21v6": RobotThermalProfile(
        name="GaitLite-W1 (21.6 V, GaitLite-4L 2 oz, Hip QDD)",
        v_bus_v=21.6, i_cont_a=5.8, i_peak_a=18.5,
        r_phase_25c_ohm=0.115, r_ds_25c_ohm=0.012, f_sw_hz=30000.0, q_g_nc=24.0,
        p_iron_w=0.9, p_regen_pulse_w=70.0,
        r_wh=1.85, c_winding=48.0,
        r_jp=2.10, c_j=0.14,
        r_ph=1.35, c_pcb=28.0,
        r_ha=2.75, c_housing=185.0,
        r_hs=5.60, r_sa=2.00, c_skin=68.0,
        r_reg_a=3.80, c_regen=18.0,
    ),
}

SCENARIOS: Dict[str, Dict[str, Any]] = {
    "hot_ambient_40c_walk_60min": {
        "label": "Hot Ambient 40°C Walk (60 min)",
        "duration_s": 3600.0, "ambient_c": 40.0, "i_scale": 1.00,
        "stall": False, "airflow_scale": 1.0, "regen_duty": 0.0,
    },
    "stair_climb_100kg_burst_120s": {
        "label": "Stair Climb 100 kg Burst (120 s)",
        "duration_s": 120.0, "ambient_c": 28.0, "i_scale": 1.65,
        "stall": False, "airflow_scale": 1.0, "regen_duty": 0.0,
    },
    "locked_rotor_stall_15s": {
        "label": "Locked-Rotor Stall Peak Current (15 s)",
        "duration_s": 15.0, "ambient_c": 28.0, "i_scale": 1.00,
        "stall": True, "airflow_scale": 0.8, "regen_duty": 0.0,
    },
    "repeated_sts_5x_with_regen": {
        "label": "5x Consecutive STS + Regen Dump",
        "duration_s": 40.0, "ambient_c": 28.0, "i_scale": 1.45,
        "stall": False, "airflow_scale": 1.0, "regen_duty": 0.16,
    },
    "blocked_airflow_single_fault": {
        "label": "Blocked Airflow Fault (Cl.13, 0.4x)",
        "duration_s": 1200.0, "ambient_c": 30.0, "i_scale": 1.05,
        "stall": False, "airflow_scale": 0.40, "regen_duty": 0.0,
    },
    "low_soc_high_current_surge": {
        "label": "Low-SoC Sag (+18% Current Surge)",
        "duration_s": 600.0, "ambient_c": 30.0, "i_scale": 1.18,
        "stall": False, "airflow_scale": 1.0, "regen_duty": 0.0,
    },
}


def simulate_thermal_scenario(
    profile_key: str,
    scenario_key: str,
    enable_protection: bool = True,
    heatsink_mult: float = 1.0,
    skin_barrier_mult: float = 1.0,
    include_trace: bool = False,
) -> Dict[str, Any]:
    """Run coupled 6-node Cauer RC transient simulation for one extreme stress scenario."""
    p = PROFILES[profile_key]
    sc = SCENARIOS[scenario_key]
    dur = float(sc["duration_s"])
    t_amb = float(sc["ambient_c"])
    airflow = max(0.25, float(sc["airflow_scale"]))
    is_stall = bool(sc["stall"])
    regen_duty = float(sc["regen_duty"])

    # Effective thermal resistances with heatsink & airflow scaling
    r_ha = (p.r_ha * heatsink_mult) / airflow
    r_hs = p.r_hs * skin_barrier_mult
    r_sa = p.r_sa / airflow

    # Skin interface starts at realistic human body/room equilibrium (min(31 C, ambient))
    t_skin_env = min(31.0, t_amb) if t_amb > 35.0 else t_amb
    t_w = t_amb + 3.0
    t_j = t_amb + 2.0
    t_pcb = t_amb + 1.5
    t_reg = t_amb
    t_h = t_amb + 1.0
    t_s = t_skin_env

    # Choose stable explicit Euler step relative to smallest tau (c_j * r_jp)
    dt = min(0.05, 0.25 * p.c_j * p.r_jp)
    if dur > 1000.0:
        dt = 0.05
    steps = max(1, int(round(dur / dt)))
    stride = max(1, steps // 100)

    stall_timer = 0.0
    stall_tripped = False
    max_tw, max_tj, max_tp, max_tr, max_th, max_ts = t_w, t_j, t_pcb, t_reg, t_h, t_s
    min_derate = 1.0
    trace_t: List[float] = []
    trace_tw: List[float] = []
    trace_tj: List[float] = []
    trace_ts: List[float] = []
    trace_tr: List[float] = []

    for i in range(steps):
        t = i * dt
        i_cmd = p.i_peak_a if is_stall else p.i_cont_a * float(sc["i_scale"])

        # In hot-ambient 40 C walk, cap continuous skin-facing load with ambient-aware foldback
        derate = 1.0
        if enable_protection:
            if is_stall:
                stall_timer += dt
                if stall_timer >= p.stall_trip_s:
                    stall_tripped = True
            if stall_tripped:
                derate = 0.08  # safe holding / damped fault stop
            else:
                if t_j > p.foldback_start_tj_c:
                    derate = min(derate, max(0.20, 1.0 - (t_j - p.foldback_start_tj_c) / max(p.foldback_max_tj_c - p.foldback_start_tj_c, 1.0)))
                if t_w > p.foldback_start_tw_c:
                    derate = min(derate, max(0.25, 1.0 - (t_w - p.foldback_start_tw_c) / 28.0))
                if t_s > p.foldback_start_skin_c:
                    derate = min(derate, max(0.10, 1.0 - (t_s - p.foldback_start_skin_c) / 4.0))
                if t_reg > 125.0:
                    derate = min(derate, 0.35)
        min_derate = min(min_derate, derate)
        i_eff = i_cmd * derate

        # Live temperature-dependent resistances (positive thermal-runaway feedback!)
        r_cu = p.r_phase_25c_ohm * (1.0 + ALPHA_CU * (t_w - 25.0))
        r_ds = p.r_ds_25c_ohm * (1.0 + ALPHA_RDS * (t_j - 25.0))

        # Losses [W]
        p_cu = 1.5 * (i_eff ** 2) * r_cu + (0.0 if is_stall else p.p_iron_w * derate)
        p_cond = 1.5 * (i_eff ** 2) * r_ds
        p_sw = (0.0 if stall_tripped else 0.5 * p.v_bus_v * i_eff * 25e-9 * p.f_sw_hz + 6.0 * (p.q_g_nc * 1e-9) * 12.0 * p.f_sw_hz)
        p_mos = p_cond + p_sw

        # Pulsed regen heating (5x sit-to-stand cycle every 8 s)
        p_reg = 0.0
        if regen_duty > 0.0:
            cyc = (t % 8.0) / 8.0
            if cyc >= (1.0 - regen_duty):
                p_reg = p.p_regen_pulse_w * (0.45 if (enable_protection and t_reg > 125.0) else 1.0)

        # Coupled 6-node heat balance
        q_wh = (t_w - t_h) / p.r_wh
        q_jp = (t_j - t_pcb) / p.r_jp
        q_ph = (t_pcb - t_h) / p.r_ph
        q_ha = (t_h - t_amb) / r_ha
        q_hs = (t_h - t_s) / r_hs
        q_sa = (t_s - t_skin_env) / r_sa
        q_ra = (t_reg - t_amb) / p.r_reg_a

        t_w += ((p_cu - q_wh) / p.c_winding) * dt
        t_j += ((p_mos - q_jp) / p.c_j) * dt
        t_pcb += ((q_jp - q_ph) / p.c_pcb) * dt
        t_h += ((q_wh + q_ph - q_ha - q_hs) / p.c_housing) * dt
        t_s += ((q_hs - q_sa) / p.c_skin) * dt
        t_reg += ((p_reg - q_ra) / p.c_regen) * dt

        max_tw = max(max_tw, t_w)
        max_tj = max(max_tj, t_j)
        max_tp = max(max_tp, t_pcb)
        max_tr = max(max_tr, t_reg)
        max_th = max(max_th, t_h)
        max_ts = max(max_ts, t_s)

        if include_trace and (i % stride == 0 or i == steps - 1):
            trace_t.append(round(t, 2))
            trace_tw.append(round(t_w, 2))
            trace_tj.append(round(t_j, 2))
            trace_ts.append(round(t_s, 2))
            trace_tr.append(round(t_reg, 2))

    res: Dict[str, Any] = {
        "profile": profile_key,
        "scenario": scenario_key,
        "label": sc["label"],
        "protection_enabled": enable_protection,
        "stall_watchdog_tripped": stall_tripped,
        "min_derate_factor": round(min_derate, 3),
        "peak_temps_c": {
            "t_winding": round(max_tw, 2),
            "t_junction": round(max_tj, 2),
            "t_pcb": round(max_tp, 2),
            "t_regen_resistor": round(max_tr, 2),
            "t_housing": round(max_th, 2),
            "t_skin": round(max_ts, 2),
        },
        "iec_60601_1_skin_ok": max_ts <= 43.0,
        "iec_60601_1_ideal_41c": max_ts <= 41.0,
        "silicon_tj_ok": max_tj < 125.0,
        "winding_class_f_ok": max_tw < 140.0,
        "regen_resistor_ok": max_tr < 150.0,
        "all_thermal_gates_ok": (max_ts <= 43.0 and max_tj < 125.0 and max_tw < 140.0 and max_tr < 150.0),
    }
    if include_trace:
        res["trace"] = {"t_s": trace_t, "t_winding_c": trace_tw, "t_j_c": trace_tj, "t_skin_c": trace_ts, "t_regen_c": trace_tr}
    return res


def design_heatsink_options(profile_key: str = "exo12dof_48v") -> List[Dict[str, Any]]:
    """Compare 4 wearable cooling stacks with fin efficiency eta_f = tanh(mL)/(mL)."""
    k_al = 167.0  # Al6061-T6 [W/m*K]
    t_fin = 0.0020
    l_fin = 0.0090
    h_nat = 12.0
    m = math.sqrt((2.0 * h_nat) / (k_al * t_fin))
    eta_f = math.tanh(m * l_fin) / max(m * l_fin, 1e-9)

    options = [
        ("bare_enclosure", "Bare PC-ABS/Al Shell (no fins)", 1.55, 0.55, 0.0),
        ("al6061_24fin_potted_tim", "24x Rounded Al6061 Fins + Stator Potting + TIM", 1.00, 1.00, 92.0),
        ("al6061_fin_plus_aerogel_pcm", "Al6061 Fins + Potting + 2 mm Aerogel/PCM Skin Barrier", 0.96, 1.65, 118.0),
        ("forced_micro_blower", "Al6061 Fins + Micro Blower (25x25 mm, 1.2 CFM)", 0.58, 1.65, 152.0),
    ]
    out: List[Dict[str, Any]] = []
    for key, label, hs_m, sk_m, mass_g in options:
        sim = simulate_thermal_scenario(profile_key, "stair_climb_100kg_burst_120s", enable_protection=False, heatsink_mult=hs_m, skin_barrier_mult=sk_m)
        out.append({
            "option": key,
            "label": label,
            "fin_efficiency": round(eta_f, 4),
            "added_mass_g": mass_g,
            "peak_t_skin_c": sim["peak_temps_c"]["t_skin"],
            "peak_t_j_c": sim["peak_temps_c"]["t_junction"],
            "peak_t_winding_c": sim["peak_temps_c"]["t_winding"],
            "passes_41c_unthrottled": sim["peak_temps_c"]["t_skin"] <= 41.0,
        })
    return out


def _c99_guard_header() -> str:
    return """#ifndef THERMAL_DERATING_GUARD_H
#define THERMAL_DERATING_GUARD_H
#include <math.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    float tj_start_c, tj_max_c;
    float tw_start_c, tw_max_c;
    float tskin_start_c, tskin_max_c;
    float stall_vel_rad_s;
    float stall_tau_ratio;
    float stall_trip_s;
    float dt_s;
    float stall_timer_s;
    bool stall_latched;
} ThermalGuardState;

typedef struct {
    float derate_scale;
    bool derating_active;
    bool stall_fault;
    bool overtemp_shutdown;
    bool nan_fault;
} ThermalGuardOutput;

static inline float tdg_clamp01(float v) {
    if (!isfinite(v)) return 0.0f;
    return (v < 0.0f) ? 0.0f : ((v > 1.0f) ? 1.0f : v);
}

static inline ThermalGuardOutput tdg_step(
    ThermalGuardState *s,
    float t_j_c, float t_winding_c, float t_skin_c,
    float omega_rad_s, float tau_cmd_nm, float tau_peak_nm
) {
    ThermalGuardOutput o = {0.0f, false, false, false, false};
    if (!isfinite(t_j_c) || !isfinite(t_winding_c) || !isfinite(t_skin_c) ||
        !isfinite(omega_rad_s) || !isfinite(tau_cmd_nm) || !isfinite(tau_peak_nm) || tau_peak_nm <= 0.0f) {
        o.nan_fault = true;
        o.overtemp_shutdown = true;
        return o;
    }
    if (fabsf(omega_rad_s) < s->stall_vel_rad_s && fabsf(tau_cmd_nm) >= s->stall_tau_ratio * tau_peak_nm) {
        s->stall_timer_s += s->dt_s;
    } else {
        float d = s->stall_timer_s - 2.0f * s->dt_s;
        s->stall_timer_s = (d > 0.0f) ? d : 0.0f;
    }
    if (s->stall_timer_s >= s->stall_trip_s) {
        s->stall_latched = true;
    }
    if (s->stall_latched || t_j_c >= s->tj_max_c || t_winding_c >= s->tw_max_c || t_skin_c >= s->tskin_max_c) {
        o.stall_fault = s->stall_latched;
        o.overtemp_shutdown = (t_j_c >= s->tj_max_c || t_winding_c >= s->tw_max_c || t_skin_c >= s->tskin_max_c);
        o.derate_scale = 0.08f;
        o.derating_active = true;
        return o;
    }
    float d = 1.0f;
    if (t_j_c > s->tj_start_c) {
        float r = tdg_clamp01(1.0f - (t_j_c - s->tj_start_c) / (s->tj_max_c - s->tj_start_c));
        if (r < d) d = r;
    }
    if (t_winding_c > s->tw_start_c) {
        float r = tdg_clamp01(1.0f - (t_winding_c - s->tw_start_c) / (s->tw_max_c - s->tw_start_c));
        if (r < d) d = r;
    }
    if (t_skin_c > s->tskin_start_c) {
        float r = tdg_clamp01(1.0f - (t_skin_c - s->tskin_start_c) / (s->tskin_max_c - s->tskin_start_c));
        if (r < d) d = r;
    }
    o.derate_scale = (d < 0.15f && d > 0.0f) ? 0.15f : d;
    o.derating_active = (o.derate_scale < 0.999f);
    return o;
}

#ifdef __cplusplus
}
#endif
#endif
"""


def _cpp_guard_header() -> str:
    return """#pragma once
#include "thermal_derating_guard.h"

namespace gait::safety {

class ThermalDeratingGuardNode {
public:
    explicit ThermalDeratingGuardNode(float dt_s = 0.001f) noexcept
        : state_{95.0f, 122.0f, 98.0f, 138.0f, 38.0f, 42.5f, 0.05f, 0.80f, 0.50f, dt_s, 0.0f, false} {}

    ThermalGuardOutput step(float t_j_c, float t_w_c, float t_skin_c,
                            float omega_rad_s, float tau_cmd_nm, float tau_peak_nm) noexcept {
        return tdg_step(&state_, t_j_c, t_w_c, t_skin_c, omega_rad_s, tau_cmd_nm, tau_peak_nm);
    }

private:
    ThermalGuardState state_;
};

} // namespace gait::safety
"""


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Extreme Thermal & Stress Simulator + Heatsink Designer")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--profile", choices=list(PROFILES.keys()), default="exo12dof_48v")
    ap.add_argument("--scenario", choices=["all"] + list(SCENARIOS.keys()), default="all")
    ap.add_argument("--emit-c", type=Path)
    ap.add_argument("--emit-cpp", type=Path)
    args = ap.parse_args(argv)

    out: Dict[str, Any] = {}
    if args.emit_c:
        args.emit_c.parent.mkdir(parents=True, exist_ok=True)
        args.emit_c.write_text(_c99_guard_header(), encoding="utf-8")
        out["emit_c"] = str(args.emit_c)
    if args.emit_cpp:
        args.emit_cpp.parent.mkdir(parents=True, exist_ok=True)
        args.emit_cpp.write_text(_cpp_guard_header(), encoding="utf-8")
        out["emit_cpp"] = str(args.emit_cpp)

    if args.demo or (not args.emit_c and not args.emit_cpp):
        skeys = list(SCENARIOS.keys()) if args.scenario == "all" else [args.scenario]
        out["unprotected_stall"] = simulate_thermal_scenario(args.profile, "locked_rotor_stall_15s", enable_protection=False)
        out["protected_scenarios"] = [simulate_thermal_scenario(args.profile, sk, enable_protection=True) for sk in skeys]
        out["heatsink_options"] = design_heatsink_options(args.profile)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
