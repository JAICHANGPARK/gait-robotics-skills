#!/usr/bin/env python3
"""Modular PCB, 3-phase BLDC motor-driver hardware & Ngspice netlist designer.

Zero-dependency (Python 3 stdlib only). Computes:
  - Modular PCB suite partitioning across 4 gait-robot architectures
  - MOSFET voltage derating, hot conduction & switching loss, junction temperature
  - Gate resistor / average gate current / bootstrap capacitor / dead-time
  - 4-wire Kelvin current-sense shunt resistor, wattage derating & INA gain
  - DC-link bulk capacitance & ripple current, active brake chopper max resistance
  - IPC-2221 external & internal trace widths (1/2/3 oz Cu, ΔT)
  - IEC 60601-1 2xMOPP isolation/creepage targets
  - Starter BOM CSV, KiCad DRC netclass JSON & runnable Ngspice .cir netlist
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
from dataclasses import asdict, dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class RobotPcbProfile:
    key: str
    title: str
    v_bus_v: float
    v_clamp_v: float
    i_cont_a: float
    i_peak_a: float
    f_sw_hz: float
    r_ds_25c_mohm: float
    q_g_nc: float
    t_r_plus_t_f_ns: float
    cu_oz: float
    layers: int
    peak_regen_w: float
    r_th_ja_single_c_w: float
    patient_contact_afe: bool
    regulatory_track: str
    boards: List[Dict[str, Any]]


STANDARD_MOSFET_VDS: List[int] = [40, 60, 80, 100, 120, 150, 200]
STANDARD_SHUNT_WATTS: List[float] = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0]
STANDARD_SHUNT_MOHM: List[float] = [0.5, 1.0, 2.0, 3.0, 5.0, 10.0]

ROBOT_PCB_PROFILES: Dict[str, RobotPcbProfile] = {
    "lightweight_hip_qdd": RobotPcbProfile(
        key="lightweight_hip_qdd",
        title="Lightweight Daily Hip QDD (<3 kg, ISO 13482)",
        v_bus_v=24.0,
        v_clamp_v=29.0,
        i_cont_a=8.0,
        i_peak_a=22.0,
        f_sw_hz=30000.0,
        r_ds_25c_mohm=4.0,
        q_g_nc=35.0,
        t_r_plus_t_f_ns=50.0,
        cu_oz=2.0,
        layers=6,
        peak_regen_w=120.0,
        r_th_ja_single_c_w=24.0,
        patient_contact_afe=False,
        regulatory_track="ISO 13482 (Personal Care Robot)",
        boards=[
            {"module": "A", "name": "Integrated Waist Dual-QDD & MCU PCB", "qty": 1, "layers": 6, "cu_oz": 2.0, "est_mass_g": 42.0},
            {"module": "E", "name": "Magnetic Encoder Carrier PCB", "qty": 2, "layers": 2, "cu_oz": 1.0, "est_mass_g": 4.0},
        ],
    ),
    "stroke_afo_ankle": RobotPcbProfile(
        key="stroke_afo_ankle",
        title="Unilateral Stroke AFO / Ankle-Assist Robot",
        v_bus_v=24.0,
        v_clamp_v=29.0,
        i_cont_a=10.0,
        i_peak_a=28.0,
        f_sw_hz=25000.0,
        r_ds_25c_mohm=3.5,
        q_g_nc=40.0,
        t_r_plus_t_f_ns=55.0,
        cu_oz=2.0,
        layers=6,
        peak_regen_w=160.0,
        r_th_ja_single_c_w=22.0,
        patient_contact_afe=True,
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (Type BF)",
        boards=[
            {"module": "B", "name": "Compact Ankle BLDC Motor-Driver PCB", "qty": 1, "layers": 6, "cu_oz": 2.0, "est_mass_g": 28.0},
            {"module": "C", "name": "Compact BMS/Pre-Charge/STO PCB", "qty": 1, "layers": 4, "cu_oz": 2.0, "est_mass_g": 26.0},
            {"module": "D", "name": "Isolated Type-BF sEMG AFE PCB", "qty": 1, "layers": 4, "cu_oz": 1.0, "est_mass_g": 14.0},
            {"module": "E", "name": "Foot Insole FSR + IMU Rigid-Flex PCB", "qty": 1, "layers": 4, "cu_oz": 1.0, "est_mass_g": 9.0},
        ],
    ),
    "clinical_6dof_incomplete": RobotPcbProfile(
        key="clinical_6dof_incomplete",
        title="Clinical 6-DOF Incomplete-SCI / Stroke Rehab Exoskeleton",
        v_bus_v=48.0,
        v_clamp_v=56.0,
        i_cont_a=14.0,
        i_peak_a=35.0,
        f_sw_hz=25000.0,
        r_ds_25c_mohm=3.2,
        q_g_nc=52.0,
        t_r_plus_t_f_ns=55.0,
        cu_oz=2.0,
        layers=6,
        peak_regen_w=320.0,
        r_th_ja_single_c_w=20.0,
        patient_contact_afe=True,
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (2xMOPP, Type BF)",
        boards=[
            {"module": "B", "name": "Annular Joint BLDC Motor-Driver PCB", "qty": 6, "layers": 6, "cu_oz": 2.0, "est_mass_g": 30.0},
            {"module": "C", "name": "Central Power/BMS/Chopper/STO Backplane PCB", "qty": 1, "layers": 6, "cu_oz": 3.0, "est_mass_g": 95.0},
            {"module": "D", "name": "Isolated Type-BF sEMG AFE PCB", "qty": 1, "layers": 4, "cu_oz": 1.0, "est_mass_g": 16.0},
            {"module": "E", "name": "Foot FSR + IMU Rigid-Flex PCB", "qty": 2, "layers": 4, "cu_oz": 1.0, "est_mass_g": 9.0},
        ],
    ),
    "complete_sci_12dof": RobotPcbProfile(
        key="complete_sci_12dof",
        title="12-DOF Complete-SCI Whole-Body Exoskeleton (Waist/Pelvis/Hip/Knee/Ankle)",
        v_bus_v=48.0,
        v_clamp_v=56.0,
        i_cont_a=18.0,
        i_peak_a=50.0,
        f_sw_hz=20000.0,
        r_ds_25c_mohm=2.5,
        q_g_nc=65.0,
        t_r_plus_t_f_ns=60.0,
        cu_oz=3.0,
        layers=6,
        peak_regen_w=550.0,
        r_th_ja_single_c_w=18.0,
        patient_contact_afe=False,
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (2xMOPP Charger Isolation)",
        boards=[
            {"module": "B", "name": "Annular Joint BLDC Motor-Driver PCB (EtherCAT)", "qty": 12, "layers": 6, "cu_oz": 3.0, "est_mass_g": 34.0},
            {"module": "C", "name": "Central 48V Power/BMS/STO/Holding-Brake Backplane PCB", "qty": 1, "layers": 6, "cu_oz": 3.0, "est_mass_g": 135.0},
            {"module": "E", "name": "Bilateral Foot Load-Cell & IMU Rigid-Flex PCB", "qty": 2, "layers": 4, "cu_oz": 1.0, "est_mass_g": 12.0},
        ],
    ),
}


def ipc2221_trace_width_mm(
    current_a: float,
    cu_oz: float,
    temp_rise_c: float = 20.0,
    internal: bool = False,
) -> float:
    """Calculate minimum trace width (mm) per IPC-2221 equation."""
    if current_a <= 0.0:
        raise ValueError("current_a must be > 0")
    if cu_oz <= 0.0:
        raise ValueError("cu_oz must be > 0")
    if temp_rise_c <= 0.0:
        raise ValueError("temp_rise_c must be > 0")
    k = 0.024 if internal else 0.048
    area_mil2 = (current_a / (k * (temp_rise_c ** 0.44))) ** (1.0 / 0.725)
    thickness_mil = cu_oz * 1.378
    width_mil = area_mil2 / thickness_mil
    return width_mil * 0.0254


def _pick_standard_at_least(value: float, choices: List[Any]) -> Any:
    for c in choices:
        if c >= value:
            return c
    return choices[-1]


def _pick_shunt_mohm(i_cont_a: float, i_peak_a: float, v_adc: float = 3.3) -> float:
    # Target <= 0.15 V drop at peak so INA gain stays moderate (>= 10 V/V) and watts stay low
    target_mohm = min((150.0 / max(i_peak_a, 1e-6)), (600.0 / max(i_cont_a * i_cont_a, 1e-6)))
    best = STANDARD_SHUNT_MOHM[0]
    for m in STANDARD_SHUNT_MOHM:
        if m <= target_mohm:
            best = m
    return best


def size_motor_driver_circuit(
    v_bus_v: float,
    v_clamp_v: float,
    i_cont_a: float,
    i_peak_a: float,
    f_sw_hz: float,
    r_ds_25c_mohm: float,
    q_g_nc: float,
    t_r_plus_t_f_ns: float,
    cu_oz: float,
    peak_regen_w: float,
    r_th_ja_single_c_w: float,
    temp_rise_c: float = 20.0,
    t_amb_c: float = 25.0,
    v_drv_v: float = 12.0,
    delta_v_boot_v: float = 0.5,
) -> Dict[str, Any]:
    """Compute 3-phase BLDC motor-driver electrical, thermal, and IPC-2221 specs."""
    min_v_ds = 1.5 * v_clamp_v
    rec_v_ds = _pick_standard_at_least(min_v_ds, STANDARD_MOSFET_VDS)

    # Hot R_DS(on) factor (~1.45x at Tj ~ 100 C)
    r_ds_hot_ohm = (r_ds_25c_mohm * 1e-3) * 1.45
    # 3-phase bridge conduction loss (total across 6 FETs)
    p_cond_6fet_w = 3.0 * (i_cont_a ** 2) * r_ds_hot_ohm
    # Effective switching current approximated at 0.707 * i_cont for sinusoidal RMS phase current
    i_sw_eff = i_cont_a * 0.707
    t_sw_s = t_r_plus_t_f_ns * 1e-9
    p_sw_6fet_w = 3.0 * (0.5 * v_bus_v * i_sw_eff * f_sw_hz * t_sw_s)
    p_total_6fet_w = p_cond_6fet_w + p_sw_6fet_w
    p_single_fet_w = p_total_6fet_w / 6.0
    t_junction_c = t_amb_c + p_single_fet_w * r_th_ja_single_c_w

    # Gate drive & bootstrap sizing
    i_gate_avg_ma = 6.0 * (q_g_nc * 1e-9) * f_sw_hz * 1000.0
    i_gate_peak_a = 1.0  # typical external sink/source target
    r_gate_ohm = max(2.2, round((v_drv_v / i_gate_peak_a) - 2.0, 1))
    c_boot_min_nf = (10.0 * q_g_nc) / max(delta_v_boot_v, 0.1)

    # Kelvin shunt & INA gain (ADC 3.3 V, +/-10% headroom around mid-scale)
    r_shunt_mohm = _pick_shunt_mohm(i_cont_a, i_peak_a)
    p_shunt_cont_w = (i_cont_a ** 2) * (r_shunt_mohm * 1e-3)
    rec_shunt_w = _pick_standard_at_least(2.0 * p_shunt_cont_w, STANDARD_SHUNT_WATTS)
    raw_ina_gain = (0.9 * (3.3 / 2.0)) / max(i_peak_a * r_shunt_mohm * 1e-3, 1e-6)
    ina_gain_v_v = max(5, min(50, int(round(raw_ina_gain / 5.0) * 5) or 5))

    # DC-link bulk capacitor & ripple current
    i_ripple_rms_a = 0.55 * i_cont_a
    delta_v_ripple = max(0.05 * v_bus_v, 1.0)
    c_dclink_min_uf = (i_cont_a * 0.25) / (f_sw_hz * delta_v_ripple) * 1e6

    # Active brake chopper max resistance
    r_chopper_max_ohm = (v_clamp_v ** 2) / max(peak_regen_w, 1e-6)

    # IPC-2221 trace widths
    w_ext_mm = ipc2221_trace_width_mm(i_cont_a, cu_oz, temp_rise_c=temp_rise_c, internal=False)
    w_int_mm = ipc2221_trace_width_mm(i_cont_a, cu_oz, temp_rise_c=temp_rise_c, internal=True)

    # Checks
    vds_ok = rec_v_ds >= min_v_ds
    shunt_ok = rec_shunt_w >= 2.0 * p_shunt_cont_w
    junction_ok = t_junction_c <= 125.0

    return {
        "mosfet_min_vds_v": round(min_v_ds, 1),
        "recommended_mosfet_vds_v": rec_v_ds,
        "p_cond_6fet_w": round(p_cond_6fet_w, 3),
        "p_sw_6fet_w": round(p_sw_6fet_w, 3),
        "p_total_6fet_w": round(p_total_6fet_w, 3),
        "p_single_fet_w": round(p_single_fet_w, 3),
        "t_junction_c": round(t_junction_c, 2),
        "r_gate_ohm": r_gate_ohm,
        "i_gate_avg_ma": round(i_gate_avg_ma, 2),
        "c_boot_min_nf": round(c_boot_min_nf, 1),
        "dead_time_ns": 200,
        "r_shunt_mohm": r_shunt_mohm,
        "shunt_power_cont_w": round(p_shunt_cont_w, 3),
        "recommended_shunt_rating_w": rec_shunt_w,
        "ina_gain_v_v": ina_gain_v_v,
        "i_dclink_ripple_rms_a": round(i_ripple_rms_a, 2),
        "c_dclink_min_uf": round(c_dclink_min_uf, 1),
        "r_chopper_max_ohm": round(r_chopper_max_ohm, 2),
        "ipc2221_ext_trace_mm": round(w_ext_mm, 3),
        "ipc2221_int_trace_mm": round(w_int_mm, 3),
        "use_copper_pour_or_busbar": w_ext_mm > 8.0 or w_int_mm > 8.0,
        "checks": {
            "vds_derating_ok": vds_ok,
            "shunt_derating_ok": shunt_ok,
            "junction_temp_ok": junction_ok,
        },
    }


def design_robot_pcb_suite(
    profile_name: str,
    v_bus_v: float | None = None,
    i_cont_a: float | None = None,
    i_peak_a: float | None = None,
    f_sw_khz: float | None = None,
    r_ds_mohm: float | None = None,
    cu_oz: float | None = None,
    temp_rise_c: float = 20.0,
) -> Dict[str, Any]:
    """Generate complete modular PCB & motor-driver hardware specification."""
    if profile_name not in ROBOT_PCB_PROFILES:
        raise ValueError(f"Unknown profile '{profile_name}'. Choose from: {list(ROBOT_PCB_PROFILES.keys())}")
    prof = ROBOT_PCB_PROFILES[profile_name]

    v_bus = prof.v_bus_v if v_bus_v is None else v_bus_v
    v_clamp = prof.v_clamp_v if v_bus_v is None else round(v_bus_v * 1.18, 1)
    i_cont = prof.i_cont_a if i_cont_a is None else i_cont_a
    i_peak = prof.i_peak_a if i_peak_a is None else i_peak_a
    f_sw = prof.f_sw_hz if f_sw_khz is None else f_sw_khz * 1000.0
    r_ds = prof.r_ds_25c_mohm if r_ds_mohm is None else r_ds_mohm
    copper = prof.cu_oz if cu_oz is None else cu_oz

    driver = size_motor_driver_circuit(
        v_bus_v=v_bus,
        v_clamp_v=v_clamp,
        i_cont_a=i_cont,
        i_peak_a=i_peak,
        f_sw_hz=f_sw,
        r_ds_25c_mohm=r_ds,
        q_g_nc=prof.q_g_nc,
        t_r_plus_t_f_ns=prof.t_r_plus_t_f_ns,
        cu_oz=copper,
        peak_regen_w=prof.peak_regen_w,
        r_th_ja_single_c_w=prof.r_th_ja_single_c_w,
        temp_rise_c=temp_rise_c,
    )

    total_pcb_count = sum(b["qty"] for b in prof.boards)
    total_pcb_mass_g = sum(b["qty"] * b["est_mass_g"] for b in prof.boards)

    isolation = {
        "charger_interface": "2xMOPP medical-grade isolated charger or interlock-disable during use",
        "applied_part_type_bf": prof.patient_contact_afe,
        "lv_non_patient_clearance_mm": 0.8 if v_bus > 30.0 else 0.5,
        "mopp_creepage_target_mm": 8.0 if prof.patient_contact_afe else 4.0,
        "milled_isolation_slot_mm": 1.5 if prof.patient_contact_afe else 0.0,
    }

    checks = driver["checks"]
    all_checks_ok = bool(checks["vds_derating_ok"] and checks["shunt_derating_ok"] and checks["junction_temp_ok"])

    return {
        "profile": prof.key,
        "title": prof.title,
        "regulatory_track": prof.regulatory_track,
        "bus_inputs": {
            "v_bus_v": v_bus,
            "v_clamp_v": v_clamp,
            "i_cont_a": i_cont,
            "i_peak_a": i_peak,
            "f_sw_khz": round(f_sw / 1000.0, 2),
            "r_ds_25c_mohm": r_ds,
            "cu_oz": copper,
            "layers": prof.layers,
            "temp_rise_c": temp_rise_c,
        },
        "modular_pcbs": prof.boards,
        "total_pcb_count": total_pcb_count,
        "total_est_pcb_mass_g": round(total_pcb_mass_g, 1),
        "driver_circuit": driver,
        "isolation_iec60601_1": isolation,
        "all_checks_ok": all_checks_ok,
    }


def render_ngspice_halfbridge_netlist(spec: Dict[str, Any]) -> str:
    """Emit a runnable Ngspice transient netlist for one motor-driver half-bridge leg."""
    inp = spec["bus_inputs"]
    drv = spec["driver_circuit"]
    v_bus = inp["v_bus_v"]
    f_sw_hz = inp["f_sw_khz"] * 1000.0
    period_us = 1e6 / f_sw_hz
    dt_ns = drv["dead_time_ns"]
    on_us = max(1.0, (period_us * 0.5) - (dt_ns * 1e-3))
    r_shunt_ohm = drv["r_shunt_mohm"] * 1e-3
    r_ds_hot_ohm = (inp["r_ds_25c_mohm"] * 1e-3) * 1.45
    c_bulk_uf = max(100.0, drv["c_dclink_min_uf"] * 4.0)
    sim_end_us = period_us * 6.0

    return "\n".join([
        f".title Gait Robot Half-Bridge Motor Driver ({spec['profile']})",
        f"* Generated for prototyping/education; verify with official Ngspice & lab tests.",
        f"V_BUS vbus_src 0 DC {v_bus:.2f}",
        f"L_PAR vbus_src vbus 50n",
        f"C_BUS vbus vbus_esr {c_bulk_uf:.1f}u",
        f"R_ESR vbus_esr 0 0.03",
        f"C_MLCC vbus 0 22u",
        "* Gate PWM sources with non-overlapping dead-time",
        f"V_HS gh 0 PULSE(0 12 0 15n 15n {on_us:.3f}u {period_us:.3f}u)",
        f"V_LS gl 0 PULSE(0 12 {(period_us * 0.5):.3f}u 15n 15n {on_us:.3f}u {period_us:.3f}u)",
        "* Voltage-controlled switch models representing hot MOSFET legs",
        f".model SW_FET SW(Ron={r_ds_hot_ohm:.5f} Roff=1e6 Vt=6 Vh=0.5)",
        "S_HS vbus sw gh 0 SW_FET",
        "S_LS sw sh gl 0 SW_FET",
        "* RC snubber across switch node",
        "R_SNUB sw snub_mid 4.7",
        "C_SNUB snub_mid 0 2.2n",
        "* 4-wire Kelvin low-side current sense shunt",
        f"R_SHUNT sh 0 {r_shunt_ohm:.5f}",
        "* Representative RL motor phase winding load",
        "L_PHASE sw ph_mid 180u",
        "R_PHASE ph_mid 0 0.35",
        f".tran 100n {sim_end_us:.1f}u uic",
        ".control",
        "  run",
        "  meas tran vsw_max MAX v(sw)",
        "  meas tran ishunt_pk MAX i(V_BUS)",
        "  quit",
        ".endc",
        ".end",
        "",
    ])


def export_hardware_package(spec: Dict[str, Any], out_dir: str | pathlib.Path) -> List[str]:
    """Write hardware spec JSON, starter BOM CSV, KiCad DRC JSON, and Ngspice .cir."""
    root = pathlib.Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    drv = spec["driver_circuit"]
    inp = spec["bus_inputs"]
    iso = spec["isolation_iec60601_1"]
    written: List[str] = []

    spec_path = root / "pcb_hardware_spec.json"
    spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    written.append(str(spec_path))

    drc_rules = {
        "schema": "gait-robot-kicad-drc-v1",
        "profile": spec["profile"],
        "layers": inp["layers"],
        "copper_weight_oz": inp["cu_oz"],
        "netclasses": {
            "Default": {"track_width_mm": 0.25, "clearance_mm": 0.2, "via_drill_mm": 0.3},
            "Power_Bus_Phase": {
                "track_width_mm": drv["ipc2221_ext_trace_mm"],
                "internal_track_width_mm": drv["ipc2221_int_trace_mm"],
                "use_copper_pour_or_busbar": drv["use_copper_pour_or_busbar"],
                "clearance_mm": iso["lv_non_patient_clearance_mm"],
            },
            "Diff_CANFD_120": {"track_width_mm": 0.22, "gap_mm": 0.18, "target_ohm": 120},
            "Diff_EtherCAT_100": {"track_width_mm": 0.20, "gap_mm": 0.15, "target_ohm": 100},
            "Patient_TypeBF_Iso": {
                "creepage_target_mm": iso["mopp_creepage_target_mm"],
                "milled_slot_mm": iso["milled_isolation_slot_mm"],
            },
        },
    }
    drc_path = root / "kicad_drc_rules.json"
    drc_path.write_text(json.dumps(drc_rules, indent=2), encoding="utf-8")
    written.append(str(drc_path))

    bom_path = root / "bom_starter.csv"
    bom_rows = [
        ["Designator", "Category", "Value_Or_Spec", "Qty_Per_Driver", "Notes"],
        ["Q1-Q6", "N-MOSFET", f"{drv['recommended_mosfet_vds_v']}V <= {inp['r_ds_25c_mohm']}mOhm", "6", "Hot 1.45x derated"],
        ["U_DRV", "3-Ph Gate Driver", f"Vbus>={inp['v_clamp_v']}V, HW STO EN_GATE", "1", f"Dead-time {drv['dead_time_ns']} ns"],
        ["R_G1-6", "Gate Resistor", f"{drv['r_gate_ohm']} ohm 0603", "6", "Tune for EMI vs P_sw"],
        ["C_B1-3", "Bootstrap Cap", f">={drv['c_boot_min_nf']} nF X7R 25V", "3", "Low-ESR ceramic"],
        ["R_S1-3", "Kelvin Shunt", f"{drv['r_shunt_mohm']} mOhm {drv['recommended_shunt_rating_w']}W", "3", "4-wire Kelvin 2512"],
        ["U_INA", "Current Sense Amp", f"Gain {drv['ina_gain_v_v']} V/V", "3", "Inline high-CMRR"],
        ["C_BUS", "DC-Link Bulk Cap", f">={drv['c_dclink_min_uf']} uF >= {drv['i_dclink_ripple_rms_a']}Arms", "2", "Low-ESR electrolytic + MLCC"],
        ["R_CHOP", "Brake Chopper Res", f"<={drv['r_chopper_max_ohm']} ohm power res", "1", "Central backplane / regen clamp"],
        ["D_TVS", "Bus TVS Clamp", f"Standoff {inp['v_bus_v']}V / Clamp {inp['v_clamp_v']}V", "1", "Surge protection"],
    ]
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(bom_rows)
    written.append(str(bom_path))

    cir_path = root / "motor_driver_halfbridge.cir"
    cir_path.write_text(render_ngspice_halfbridge_netlist(spec), encoding="utf-8")
    written.append(str(cir_path))

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Modular PCB & BLDC motor-driver hardware designer")
    parser.add_argument("--list-profiles", action="store_true", help="List available robot PCB profiles")
    parser.add_argument("--profile", type=str, default=None, choices=list(ROBOT_PCB_PROFILES.keys()))
    parser.add_argument("--v-bus", type=float, default=None)
    parser.add_argument("--i-cont", type=float, default=None)
    parser.add_argument("--i-peak", type=float, default=None)
    parser.add_argument("--f-sw-khz", type=float, default=None)
    parser.add_argument("--r-ds-mohm", type=float, default=None)
    parser.add_argument("--cu-oz", type=float, default=None)
    parser.add_argument("--temp-rise-c", type=float, default=20.0)
    parser.add_argument("--out-dir", type=str, default=None, help="Export JSON, BOM CSV, KiCad DRC & Ngspice .cir")
    parser.add_argument("--demo", action="store_true", help="Print comparison summary for all 4 profiles")
    args = parser.parse_args()

    if args.list_profiles:
        out = {k: {"title": v.title, "v_bus_v": v.v_bus_v, "i_cont_a": v.i_cont_a, "cu_oz": v.cu_oz}
               for k, v in ROBOT_PCB_PROFILES.items()}
        print(json.dumps(out, indent=2))
        return

    if args.demo:
        out = {k: design_robot_pcb_suite(k) for k in ROBOT_PCB_PROFILES}
        print(json.dumps(out, indent=2))
        return

    if args.profile:
        spec = design_robot_pcb_suite(
            args.profile,
            v_bus_v=args.v_bus,
            i_cont_a=args.i_cont,
            i_peak_a=args.i_peak,
            f_sw_khz=args.f_sw_khz,
            r_ds_mohm=args.r_ds_mohm,
            cu_oz=args.cu_oz,
            temp_rise_c=args.temp_rise_c,
        )
        if args.out_dir:
            files = export_hardware_package(spec, args.out_dir)
            print(json.dumps({"profile": args.profile, "all_checks_ok": spec["all_checks_ok"], "exported_files": files}, indent=2))
        else:
            print(json.dumps(spec, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
