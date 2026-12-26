#!/usr/bin/env python3
"""Multi-node Cauer RC transient PCB thermal simulator & Ngspice thermal netlist exporter.

Python 3 standard library only. Models:
  - Coupled MOSFET R_DS(on)(T_j) conduction + switching losses
  - Plated thermal via array vertical resistance (k_Cu = 385 W/m*K)
  - IPC-2152 plane-assisted copper spreading credit vs legacy IPC-2221
  - 4-node physical Cauer RC network: T_j -> T_c -> T_pcb -> T_skin -> T_amb
  - IEC 60601-1 Clause 11 Table 24 skin-contact thresholds (41 C disclosure / 43 C limit)
  - Optional closed-loop software thermal throttling
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from typing import Any, Dict, List

try:
    from pcb_and_driver_designer import ROBOT_PCB_PROFILES, design_robot_pcb_suite, ipc2221_trace_width_mm
except ImportError:
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from pcb_and_driver_designer import ROBOT_PCB_PROFILES, design_robot_pcb_suite, ipc2221_trace_width_mm

K_CU_W_MK = 385.0  # Copper thermal conductivity [W / (m * K)]
ALPHA_RDS_PER_C = 0.0055  # Typical silicon MOSFET R_DS(on) temperature coeff [1 / °C]

THERMAL_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "level_walk_30min": {"duration_s": 1800.0, "i_scale": 1.00, "stall": False, "ambient_override_c": None},
    "stair_climb_burst_60s": {"duration_s": 60.0, "i_scale": 1.65, "stall": False, "ambient_override_c": None},
    "motor_stall_10s": {"duration_s": 10.0, "i_scale": 1.00, "stall": True, "ambient_override_c": None},
    "high_ambient_35c_walk": {"duration_s": 600.0, "i_scale": 1.00, "stall": False, "ambient_override_c": 35.0},
}


def thermal_via_array_rth(
    n_vias: int = 16,
    board_thickness_mm: float = 1.6,
    drill_mm: float = 0.35,
    plating_um: float = 25.0,
) -> float:
    """Return parallel vertical thermal resistance [K/W] of plated Cu thermal vias."""
    if n_vias <= 0:
        raise ValueError("n_vias must be > 0")
    r_out = 0.5 * drill_mm * 1e-3
    t_plate = plating_um * 1e-6
    r_in = max(1e-6, r_out - t_plate)
    area_cu = math.pi * (r_out ** 2 - r_in ** 2)
    length_m = board_thickness_mm * 1e-3
    r_single = length_m / (K_CU_W_MK * area_cu)
    return r_single / n_vias


def ipc2152_plane_assisted_width_mm(
    current_a: float,
    cu_oz: float = 2.0,
    temp_rise_c: float = 20.0,
    plane_layers: int = 2,
) -> float:
    """Approximate IPC-2152 plane-assisted trace width [mm] relative to IPC-2221."""
    w_2221 = ipc2221_trace_width_mm(current_a, cu_oz=cu_oz, temp_rise_c=temp_rise_c, internal=False)
    # Multi-layer internal/ground planes provide lateral heat spreading (~0.68–0.82x width)
    credit = max(0.68, 0.85 - 0.06 * max(0, plane_layers))
    return round(w_2221 * credit, 3)


def _skin_status(t_skin_c: float) -> str:
    if t_skin_c <= 41.0:
        return "PASS_IDEAL_LE_41C"
    if t_skin_c <= 43.0:
        return "DISCLOSURE_REQUIRED_41_43C"
    return "FAIL_EXCEEDS_43C"


def simulate_cauer_thermal(
    profile: str = "complete_sci_12dof",
    scenario: str = "level_walk_30min",
    ambient_c: float = 25.0,
    n_vias: int = 16,
    heatsink_rth_ca: float = 3.2,
    enable_thermal_throttle: bool = True,
    include_trace: bool = False,
) -> Dict[str, Any]:
    """Run coupled electro-thermal 4-node Cauer RC transient simulation."""
    if profile not in ROBOT_PCB_PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Choices: {sorted(ROBOT_PCB_PROFILES)}")
    if scenario not in THERMAL_SCENARIOS:
        raise ValueError(f"Unknown scenario '{scenario}'. Choices: {sorted(THERMAL_SCENARIOS)}")

    spec = design_robot_pcb_suite(profile)
    bus = spec["bus_inputs"]
    v_bus = float(bus["v_bus_v"])
    i_cont = float(bus["i_cont_a"])
    i_peak = float(bus["i_peak_a"])
    f_sw_hz = float(bus["f_sw_khz"]) * 1000.0
    r_ds_25 = float(bus["r_ds_mohm"] if "r_ds_mohm" in bus else bus["r_ds_25c_mohm"]) * 1e-3
    cu_oz = float(bus["cu_oz"])

    sc = THERMAL_SCENARIOS[scenario]
    duration_s = float(sc["duration_s"])
    t_amb = float(sc["ambient_override_c"] if sc["ambient_override_c"] is not None else ambient_c)
    is_stall = bool(sc["stall"])
    i_base = i_peak if is_stall else i_cont * float(sc["i_scale"])

    # Physical 4-node Cauer parameters (Si die -> Case -> PCB plane -> Enclosure/Skin -> Ambient)
    r_via = thermal_via_array_rth(n_vias=n_vias)
    r_jc, c_j = 1.2, 0.14       # Die to LFPAK/PQFN exposed pad (tau_j = 0.168 s)
    r_cb, c_c = 0.9 + r_via, 0.85  # Solder + thermal via matrix to PCB plane
    r_bs, c_b = 1.1, 24.0 + 3.0 * cu_oz  # PCB copper spreading to housing/skin interface
    r_sa, c_s = heatsink_rth_ca * 0.56, 48.0  # Housing/skin convection to ambient

    # Start warm for stair-climb burst to emulate mid-session ascent
    t_init_offset = 6.0 if scenario == "stair_climb_burst_60s" else 0.0
    t_j = t_amb + t_init_offset + 3.0
    t_c = t_amb + t_init_offset + 1.5
    t_pcb = t_amb + t_init_offset
    t_skin = t_amb + 0.6 * t_init_offset

    # Guarantee numerical stability: dt <= 0.12 * fastest RC time constant
    dt = min(0.015, 0.10 * min(r_jc * c_j, r_cb * c_c))
    steps = int(math.ceil(duration_s / dt))
    sample_every = max(1, steps // 120)

    t_j_peak = t_j
    t_pcb_peak = t_pcb
    t_skin_peak = t_skin
    p_fet_peak = 0.0
    throttled = False
    thermal_runaway = False
    active_fets = 2.0 if is_stall else 6.0
    t_rf = 40e-9

    trace_t: List[float] = []
    trace_tj: List[float] = []
    trace_tpcb: List[float] = []
    trace_tskin: List[float] = []
    trace_p: List[float] = []

    for k in range(steps):
        sim_t = k * dt
        throttle_scale = 1.0
        if enable_thermal_throttle:
            if t_skin > 39.8:
                throttle_scale = min(throttle_scale, max(0.45, 1.0 - 0.35 * (t_skin - 39.8)))
            if t_j > 118.0:
                throttle_scale = min(throttle_scale, max(0.35, 1.0 - 0.03 * (t_j - 118.0)))
            if throttle_scale < 0.99:
                throttled = True

        i_eff = i_base * throttle_scale
        r_ds_hot = r_ds_25 * (1.0 + ALPHA_RDS_PER_C * max(0.0, t_j - 25.0))
        duty_eff = 1.0 if is_stall else 0.5
        p_cond = duty_eff * (i_eff ** 2) * r_ds_hot
        p_sw = 0.5 * v_bus * i_eff * t_rf * f_sw_hz
        p_fet = p_cond + p_sw
        p_total = active_fets * p_fet

        # Cauer RC ladder derivatives (RK1 sub-stepped well below fastest tau)
        q_jc = (t_j - t_c) / r_jc
        q_cb = (t_c - t_pcb) / r_cb
        q_bs = (t_pcb - t_skin) / r_bs
        q_sa = (t_skin - t_amb) / r_sa

        dt_j = (p_fet - q_jc) / c_j
        dt_c = (q_jc - q_cb) / c_c
        dt_pcb = (active_fets * q_cb - q_bs) / c_b
        dt_skin = (q_bs - q_sa) / c_s

        t_j += dt_j * dt
        t_c += dt_c * dt
        t_pcb += dt_pcb * dt
        t_skin += dt_skin * dt

        t_j_peak = max(t_j_peak, t_j)
        t_pcb_peak = max(t_pcb_peak, t_pcb)
        t_skin_peak = max(t_skin_peak, t_skin)
        p_fet_peak = max(p_fet_peak, p_fet)
        if t_j > 165.0:
            thermal_runaway = True

        if include_trace and (k % sample_every == 0 or k == steps - 1):
            trace_t.append(round(sim_t, 2))
            trace_tj.append(round(t_j, 2))
            trace_tpcb.append(round(t_pcb, 2))
            trace_tskin.append(round(t_skin, 2))
            trace_p.append(round(p_total, 2))

    w_2221 = ipc2221_trace_width_mm(i_cont, cu_oz=cu_oz, temp_rise_c=20.0)
    w_2152 = ipc2152_plane_assisted_width_mm(i_cont, cu_oz=cu_oz, temp_rise_c=20.0, plane_layers=2)
    result: Dict[str, Any] = {
        "profile": profile,
        "scenario": scenario,
        "ambient_c": t_amb,
        "n_vias": n_vias,
        "via_array_rth_kw": round(r_via, 3),
        "ipc2221_width_mm": round(w_2221, 3),
        "ipc2152_plane_assisted_width_mm": w_2152,
        "enable_thermal_throttle": enable_thermal_throttle,
        "throttled": throttled,
        "p_fet_peak_w": round(p_fet_peak, 2),
        "t_j_peak_c": round(t_j_peak, 2),
        "t_pcb_peak_c": round(t_pcb_peak, 2),
        "t_skin_peak_c": round(t_skin_peak, 2),
        "thermal_runaway_detected": thermal_runaway,
        "silicon_ok": t_j_peak <= 150.0 and not thermal_runaway,
        "iec60601_skin_status": _skin_status(t_skin_peak),
    }
    if include_trace:
        result["trace"] = {
            "time_s": trace_t,
            "t_j_c": trace_tj,
            "t_pcb_c": trace_tpcb,
            "t_skin_c": trace_tskin,
            "p_total_w": trace_p,
        }
    return result


def render_ngspice_cauer_netlist(
    profile: str = "complete_sci_12dof",
    ambient_c: float = 25.0,
    n_vias: int = 16,
) -> str:
    """Emit a runnable Ngspice 4-node Cauer electro-thermal RC netlist."""
    spec = design_robot_pcb_suite(profile)
    bus = spec["bus_inputs"]
    r_via = thermal_via_array_rth(n_vias=n_vias)
    r_cb = 0.9 + r_via
    c_b = 24.0 + 3.0 * float(bus["cu_oz"])
    # Analogy: 1 A = 1 W thermal dissipation, 1 V = 1 deg C
    return f"""* 4-Node Cauer RC Electro-Thermal PCB Network ({profile})
* Electrical-Thermal Analogy: 1 A = 1 W, 1 V = 1 degC, Ohm = K/W, F = J/K
.title {profile}_pcb_cauer_thermal

* Pulsed heat input: nominal walk -> stair-climb burst (10s-40s) -> cooldown
I_LOSS 0 tj PULSE(1.0 2.6 10 0.2 0.2 30 90)

* Physical Cauer Ladder: Die (tj) -> Pad/Case (tc) -> PCB Plane (tpcb) -> Skin/Enclosure (tskin) -> Ambient
R_JC   tj   tc    1.20
C_J    tj   0     0.14
R_CB   tc   tpcb  {r_cb:.3f}
C_C    tc   0     0.85
R_BS   tpcb tskin 1.10
C_B    tpcb 0     {c_b:.1f}
R_SKIN tskin tamb 1.80
C_S    tskin 0    48.0
V_AMB  tamb 0     DC {ambient_c:.1f}

.ic V(tj)={ambient_c:.1f} V(tc)={ambient_c:.1f} V(tpcb)={ambient_c:.1f} V(tskin)={ambient_c:.1f}
.tran 0.2 120
.control
  run
  meas tran tj_max MAX V(tj)
  meas tran tskin_max MAX V(tskin)
.endc
.end
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Transient Cauer RC PCB thermal simulator")
    parser.add_argument("--profile", choices=sorted(ROBOT_PCB_PROFILES), default="complete_sci_12dof")
    parser.add_argument("--scenario", choices=[*THERMAL_SCENARIOS.keys(), "all"], default="all")
    parser.add_argument("--ambient-c", type=float, default=25.0)
    parser.add_argument("--n-vias", type=int, default=16)
    parser.add_argument("--no-throttle", action="store_true")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.out_dir:
        out = pathlib.Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        scenarios = list(THERMAL_SCENARIOS) if args.scenario == "all" else [args.scenario]
        report = {
            sc: simulate_cauer_thermal(
                args.profile, sc, args.ambient_c, args.n_vias,
                enable_thermal_throttle=not args.no_throttle,
            )
            for sc in scenarios
        }
        (out / "pcb_thermal_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (out / "pcb_thermal_cauer.cir").write_text(
            render_ngspice_cauer_netlist(args.profile, args.ambient_c, args.n_vias), encoding="utf-8"
        )
        print(json.dumps({"profile": args.profile, "exported": [str(out / "pcb_thermal_report.json"), str(out / "pcb_thermal_cauer.cir")], "scenarios": report}, indent=2))
    elif args.demo:
        out_map = {
            p: simulate_cauer_thermal(p, "level_walk_30min", args.ambient_c, args.n_vias)
            for p in ROBOT_PCB_PROFILES
        }
        print(json.dumps(out_map, indent=2))
    else:
        scenarios = list(THERMAL_SCENARIOS) if args.scenario == "all" else [args.scenario]
        print(json.dumps({
            sc: simulate_cauer_thermal(
                args.profile, sc, args.ambient_c, args.n_vias,
                enable_thermal_throttle=not args.no_throttle,
            )
            for sc in scenarios
        }, indent=2))


if __name__ == "__main__":
    main()
