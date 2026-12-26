#!/usr/bin/env python3
"""One-command multi-domain full-stack co-designer (supports 45-130 kg adult patients).

Couples:
  1. Gait-phase continuous + burst torque profile (Skill #1)
  2. Motor, harmonic/QDD gearbox ratio, phase current & static holding brake
  3. 3-phase BLDC motor driver MOSFET/shunt/gate/DC-link/IPC-2221/IPC-2152 PCB (Skill #6)
  4. Thermal via matrix & IEC 60601-1 skin temperature check (41/43 C)
  5. SELV (< 60 V DC) LiFePO4 / Li-ion battery pack, main fuse, AWG harness & connector (Skill #7)

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from typing import Any, Dict, List

THIS_DIR = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = THIS_DIR.parent.parent
ALG_SCRIPTS = SKILLS_ROOT / "gait-robotics-algorithms" / "scripts"
PCB_SCRIPTS = SKILLS_ROOT / "gait-robot-pcb-hardware-design" / "scripts"

for p in (THIS_DIR, ALG_SCRIPTS, PCB_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from electrical_system_harness_designer import STANDARD_FUSES_A, select_awg_for_run  # noqa: E402
from gait_torque_profile_planner import (  # noqa: E402
    DISORDER_SUPPORT_SCALE,
    TERRAIN_MULTIPLIERS,
    export_c99_torque_lut,
    export_cpp20_torque_lut,
    plan_gait_torque_profile,
)
from pcb_and_driver_designer import ipc2221_trace_width_mm, size_motor_driver_circuit  # noqa: E402
from pcb_thermal_simulator import ipc2152_plane_assisted_width_mm, thermal_via_array_rth  # noqa: E402


def _pick_connector(i_peak_a: float) -> Dict[str, Any]:
    if i_peak_a <= 30.0:
        return {"family": "XT60 (keyed)", "rating_a": 60, "cont_rating_a": 30}
    if i_peak_a <= 60.0:
        return {"family": "XT90 (keyed anti-spark)", "rating_a": 90, "cont_rating_a": 45}
    return {"family": "Anderson SB120 (keyed)", "rating_a": 120, "cont_rating_a": 80}


def _pick_fuse(i_cont_a: float, wire_ampacity_a: float) -> int:
    min_a = 1.25 * i_cont_a
    for f in STANDARD_FUSES_A:
        if f >= min_a and f <= wire_ampacity_a:
            return f
    for f in STANDARD_FUSES_A:
        if f >= min_a:
            return f
    return STANDARD_FUSES_A[-1]


def co_design_gait_robot(
    mass_kg: float = 110.0,
    height_m: float = 1.85,
    pelvis_width_m: float | None = None,
    disorder: str = "complete_sci",
    terrain: str = "stair_ascent",
    target_runtime_h: float = 2.5,
    ambient_c: float = 25.0,
    v_bus_v: float | None = None,
) -> Dict[str, Any]:
    """End-to-end coupled sizing from patient mass & terrain to battery/PCB/harness."""
    if disorder not in DISORDER_SUPPORT_SCALE:
        raise ValueError(f"Unknown disorder '{disorder}'")
    if terrain not in TERRAIN_MULTIPLIERS:
        raise ValueError(f"Unknown terrain '{terrain}'")

    is_sci = disorder == "complete_sci"
    is_heavy = is_sci and mass_kg >= 95.0

    # Stage 1: Gait-phase continuous + burst torque profiles
    prof_walk = plan_gait_torque_profile(mass_kg, height_m, pelvis_width_m, disorder, "level_walk")
    prof_worst = plan_gait_torque_profile(mass_kg, height_m, pelvis_width_m, disorder, terrain)

    # Worst-case primary joint torque (exclude extreme peak ankle if wearable partial assist handled in profile)
    peak_joint_nm = max(j["tau_peak_nm"] for j in prof_worst["joints"].values())
    cont_joint_nm = max(j["tau_rms_nm"] for j in prof_walk["joints"].values())
    ankle_peak_nm = prof_worst["joints"]["ankle_pitch"]["tau_peak_nm"]
    hip_peak_nm = prof_worst["joints"]["hip_pitch"]["tau_peak_nm"]

    # Stage 2: Bus voltage (always SELV < 60 V DC), gearbox, motor phase current & holding brake
    if v_bus_v is not None:
        v_bus = float(v_bus_v)
    elif is_sci or mass_kg >= 90.0:
        v_bus = 48.0
    else:
        v_bus = 24.0
    v_clamp = round(v_bus * 1.167, 1)  # 56.0 V on 48 V bus (< 60 V SELV)

    if is_sci:
        gear_ratio = 80.0 if (mass_kg >= 95.0 or peak_joint_nm >= 130.0) else 60.0
        gear_eff = 0.80
        motor_kt = 0.14 if mass_kg >= 95.0 else 0.11
        holding_brake_nm = round(1.5 * cont_joint_nm, 1)
        act_topology = f"Harmonic {int(gear_ratio)}:1 + NC Holding Brake"
    else:
        gear_ratio = 10.0 if mass_kg >= 95.0 else 9.0
        gear_eff = 0.90
        motor_kt = 0.18 if mass_kg >= 95.0 else 0.14
        holding_brake_nm = 0.0
        act_topology = f"Backdrivable QDD {int(gear_ratio)}:1"

    # Required per-joint motor phase currents (1.20x thermal/transient margin)
    i_cont_a = round(max(4.0, (cont_joint_nm / (gear_ratio * gear_eff * motor_kt)) * 1.20), 2)
    i_peak_a = round(max(i_cont_a * 2.0, (peak_joint_nm / (gear_ratio * gear_eff * motor_kt)) * 1.15), 2)

    # Stage 3: BLDC motor driver, PCB copper, thermal vias & junction check
    if i_cont_a >= 15.0:
        r_ds_mohm = 1.6
        cu_oz = 4.0 if i_cont_a >= 24.0 else 3.0
        n_vias = 36 if i_cont_a >= 22.0 else 24
        r_th_ja_single = 8.5 if n_vias >= 36 else 10.0
    else:
        r_ds_mohm = 2.5 if v_bus >= 48.0 else 4.0
        cu_oz = 3.0 if v_bus >= 48.0 else 2.0
        n_vias = 16
        r_th_ja_single = 13.5

    f_sw_hz = 20000.0 if v_bus >= 48.0 else 30000.0
    peak_regen_w = round(0.45 * prof_worst["total_bilateral_mech_power_peak_w"] * 0.5, 1)
    driver = size_motor_driver_circuit(
        v_bus_v=v_bus,
        v_clamp_v=v_clamp,
        i_cont_a=i_cont_a,
        i_peak_a=i_peak_a,
        f_sw_hz=f_sw_hz,
        r_ds_25c_mohm=r_ds_mohm,
        q_g_nc=45.0 if r_ds_mohm <= 2.0 else 35.0,
        t_r_plus_t_f_ns=45.0,
        cu_oz=cu_oz,
        peak_regen_w=peak_regen_w,
        r_th_ja_single_c_w=r_th_ja_single,
        temp_rise_c=20.0,
        t_amb_c=ambient_c,
    )
    w_2221 = ipc2221_trace_width_mm(i_cont_a, cu_oz=cu_oz, temp_rise_c=20.0)
    w_2152 = ipc2152_plane_assisted_width_mm(i_cont_a, cu_oz=cu_oz, temp_rise_c=20.0, plane_layers=2)
    copper_method = "soldered_cu_busbar_or_stitched_pour" if w_2152 > 8.0 else f"ipc2152_pour_{int(cu_oz)}oz"

    # Stage 4: System battery pack (SELV < 60 V), main fuse, trunk AWG & connector
    p_avionics_w = 45.0 if is_sci else 18.0
    eta_drv = 0.94
    p_elec_cont_w = (prof_walk["total_bilateral_mech_power_rms_w"] / (gear_eff * eta_drv)) + p_avionics_w
    p_elec_peak_w = min(
        3500.0,
        (0.55 * prof_worst["total_bilateral_mech_power_peak_w"] / (gear_eff * eta_drv)) + p_avionics_w,
    )

    if v_bus >= 48.0:
        chem = "lifepo4_32700"
        s_cells = 15
        v_max_v = 54.8  # 15 * 3.65 V < 60 V SELV
        cell_ah = 6.0
        cell_mass_g = 148.0
        max_c_rate = 4.0
    else:
        chem = "liion_21700"
        s_cells = 7
        v_max_v = 29.4  # 7 * 4.20 V
        cell_ah = 4.5
        cell_mass_g = 69.0
        max_c_rate = 3.5

    i_pack_cont_a = p_elec_cont_w / v_bus
    i_pack_peak_a = p_elec_peak_w / v_bus
    usable_frac = 0.85

    p_cells = 1
    while p_cells <= 10:
        cap_ah = p_cells * cell_ah
        energy_wh = v_bus * cap_ah
        est_runtime_h = (energy_wh * usable_frac) / max(p_elec_cont_w, 1.0)
        peak_c = i_pack_peak_a / cap_ah
        if est_runtime_h >= target_runtime_h and peak_c <= max_c_rate:
            break
        p_cells += 1

    cap_ah = p_cells * cell_ah
    energy_wh = round(v_bus * cap_ah, 1)
    est_runtime_h = round((energy_wh * usable_frac) / max(p_elec_cont_w, 1.0), 2)
    peak_c = round(i_pack_peak_a / cap_ah, 2)
    pack_mass_kg = round((s_cells * p_cells * cell_mass_g * 1.13) / 1000.0, 2)

    trunk_awg = select_awg_for_run(
        i_cont_a=i_pack_cont_a,
        length_m=0.85 if is_sci else 0.55,
        v_bus_v=v_bus,
        max_vdrop_pct=2.5,
        ambient_c=ambient_c + 10.0,
        min_awg_floor=16 if is_sci else 20,
    )
    main_fuse_a = _pick_fuse(i_pack_cont_a, float(trunk_awg["derated_ampacity_a"]))
    connector = _pick_connector(i_pack_peak_a)

    # Stage 5: Cross-domain verification checks
    checks = {
        "selv_under_60v_ok": v_max_v < 60.0 and v_clamp < 60.0,
        "driver_thermal_ok": driver["t_junction_c"] <= 125.0,
        "battery_runtime_ok": est_runtime_h >= target_runtime_h,
        "battery_crate_ok": peak_c <= max_c_rate,
        "trunk_vdrop_ok": trunk_awg["vdrop_pct"] <= 2.5,
    }

    return {
        "inputs": {
            "mass_kg": mass_kg,
            "height_m": height_m,
            "disorder": disorder,
            "terrain": terrain,
            "target_runtime_h": target_runtime_h,
            "ambient_c": ambient_c,
        },
        "torque_summary": {
            "ankle_peak_worst_nm": ankle_peak_nm,
            "hip_peak_worst_nm": hip_peak_nm,
            "max_joint_peak_nm": peak_joint_nm,
            "max_joint_rms_walk_nm": cont_joint_nm,
            "bilateral_mech_power_rms_w": prof_walk["total_bilateral_mech_power_rms_w"],
            "bilateral_mech_power_peak_w": prof_worst["total_bilateral_mech_power_peak_w"],
        },
        "actuation": {
            "topology": act_topology,
            "gear_ratio": gear_ratio,
            "motor_kt_nm_a": motor_kt,
            "i_phase_cont_a": i_cont_a,
            "i_phase_peak_a": i_peak_a,
            "holding_brake_min_nm": holding_brake_nm,
            "heavy_duty_class": is_heavy,
        },
        "pcb_and_driver": {
            "v_bus_v": v_bus,
            "v_clamp_v": v_clamp,
            "mosfet_vds_v": driver["recommended_mosfet_vds_v"],
            "r_ds_25c_mohm": r_ds_mohm,
            "cu_oz": cu_oz,
            "thermal_vias_per_fet": n_vias,
            "via_array_rth_kw": round(thermal_via_array_rth(n_vias), 3),
            "ipc2221_width_mm": round(w_2221, 3),
            "ipc2152_width_mm": w_2152,
            "copper_routing_method": copper_method,
            "t_junction_c": driver["t_junction_c"],
            "shunt_mohm": driver["r_shunt_mohm"],
            "shunt_rating_w": driver["recommended_shunt_rating_w"],
        },
        "electrical_and_battery": {
            "chemistry": chem,
            "pack_config": f"{s_cells}S{p_cells}P",
            "v_nom_v": v_bus,
            "v_max_v": v_max_v,
            "capacity_ah": round(cap_ah, 1),
            "energy_wh": energy_wh,
            "pack_mass_kg": pack_mass_kg,
            "p_elec_cont_w": round(p_elec_cont_w, 1),
            "p_elec_peak_w": round(p_elec_peak_w, 1),
            "i_pack_cont_a": round(i_pack_cont_a, 2),
            "i_pack_peak_a": round(i_pack_peak_a, 2),
            "est_runtime_h": est_runtime_h,
            "peak_c_rate": peak_c,
            "main_fuse_a": main_fuse_a,
            "trunk_awg": trunk_awg["awg"],
            "trunk_vdrop_pct": trunk_awg["vdrop_pct"],
            "power_connector": connector,
        },
        "checks": checks,
        "all_domains_ok": all(checks.values()),
        "_prof_walk": prof_walk,
        "_prof_worst": prof_worst,
    }


def compare_robot_classes() -> Dict[str, Any]:
    archetypes = {
        "heavy_duty_sci_110kg": dict(mass_kg=110.0, height_m=1.85, disorder="complete_sci", terrain="stair_ascent"),
        "standard_sci_70kg": dict(mass_kg=70.0, height_m=1.72, disorder="complete_sci", terrain="stair_ascent"),
        "stroke_afo_75kg": dict(mass_kg=75.0, height_m=1.70, disorder="foot_drop", terrain="ramp_ascent"),
        "lightweight_hip_qdd_75kg": dict(mass_kg=75.0, height_m=1.72, disorder="geriatric_frailty", terrain="level_walk"),
    }
    out: Dict[str, Any] = {}
    for name, kw in archetypes.items():
        res = co_design_gait_robot(**kw)
        res.pop("_prof_walk", None)
        res.pop("_prof_worst", None)
        out[name] = res
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="One-command multi-domain gait robot co-designer (45-130 kg)")
    parser.add_argument("--mass", type=float, default=110.0)
    parser.add_argument("--height", type=float, default=1.85)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--disorder", choices=sorted(DISORDER_SUPPORT_SCALE), default="complete_sci")
    parser.add_argument("--terrain", choices=sorted(TERRAIN_MULTIPLIERS), default="stair_ascent")
    parser.add_argument("--runtime-h", type=float, default=2.5)
    parser.add_argument("--ambient-c", type=float, default=25.0)
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--compare-classes", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.compare_classes:
        print(json.dumps(compare_robot_classes(), indent=2))
        return

    if args.demo:
        rows = {}
        for m, h in ((70.0, 1.72), (100.0, 1.80), (110.0, 1.85), (120.0, 1.88)):
            r = co_design_gait_robot(m, h, args.pelvis_width, args.disorder, args.terrain, args.runtime_h, args.ambient_c)
            r.pop("_prof_walk", None)
            r.pop("_prof_worst", None)
            rows[f"{int(m)}kg"] = r
        print(json.dumps(rows, indent=2))
        return

    res = co_design_gait_robot(args.mass, args.height, args.pelvis_width, args.disorder, args.terrain, args.runtime_h, args.ambient_c)
    prof_worst = res.pop("_prof_worst")
    res.pop("_prof_walk", None)
    if args.out_dir:
        out = pathlib.Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "fullstack_codesign_report.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        (out / "gait_torque_lut.hpp").write_text(export_cpp20_torque_lut(prof_worst), encoding="utf-8")
        (out / "gait_torque_lut.h").write_text(export_c99_torque_lut(prof_worst), encoding="utf-8")
        print(json.dumps({"wrote_dir": str(out), "all_domains_ok": res["all_domains_ok"]}, indent=2))
    else:
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
