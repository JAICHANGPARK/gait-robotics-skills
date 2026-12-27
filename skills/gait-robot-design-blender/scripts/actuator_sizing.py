#!/usr/bin/env python3
"""BLDC / QDD / SEA / Harmonic actuator and battery pack sizing tool.

Zero-dependency (Python 3 stdlib only) engineering calculator for lower-limb
gait rehabilitation and assistive robots. References:
  - Pratt & Williamson (1995), Series Elastic Actuators, DOI: 10.1109/IROS.1995.525827
  - Wensing et al. (2017), Proprioceptive Actuator Design, DOI: 10.1109/TRO.2016.2640183
  - Yu et al. (2020), QDD Hip Exoskeleton, DOI: 10.1109/TMECH.2020.2995134
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass
class MotorSpec:
    name: str
    kt_nm_a: float
    r_ohm: float
    j_rotor_kg_m2: float
    mass_kg: float
    v_bus_v: float
    i_cont_a: float
    i_peak_a: float
    max_rpm: float
    l_ph_h: float = 0.0
    pole_pairs: int = 14


@dataclass
class GearboxSpec:
    ratio: float
    efficiency: float
    mass_kg: float
    backdrivable: bool
    topology: str  # "qdd" | "sea" | "harmonic" | "planetary" | "bowden"


@dataclass
class JointRequirement:
    joint_name: str
    peak_torque_nm: float
    rms_torque_nm: float
    peak_vel_rad_s: float
    rms_vel_rad_s: float
    peak_accel_rad_s2: float = 0.0


@dataclass
class ActuatorReport:
    joint_name: str
    motor_name: str
    topology: str
    gear_ratio: float
    motor_constant_nm_sqrt_w: float
    actuator_mass_kg: float
    required_motor_peak_torque_nm: float
    required_motor_rms_torque_nm: float
    required_i_peak_a: float
    required_i_rms_a: float
    peak_motor_rpm: float
    required_v_peak_v: float
    reflected_inertia_kg_m2: float
    copper_loss_cont_w: float
    copper_loss_peak_w: float
    torque_safety_factor: float
    speed_margin_ratio: float
    torque_ok: bool
    continuous_thermal_ok: bool
    voltage_ok: bool
    speed_ok: bool
    all_ok: bool
    rotor_accel_torque_nm: float = 0.0


def evaluate_regenerative_torque(
    joint_torque_nm: float,
    joint_vel_rad_s: float,
    ratio: float,
    efficiency: float,
) -> float:
    """Compute motor-side torque accounting for motoring (1/eta) vs regeneration (eta)."""
    if ratio <= 0.0 or not (0.0 < efficiency <= 1.0):
        raise ValueError("Gear ratio must be > 0 and efficiency in (0, 1]")
    if joint_torque_nm * joint_vel_rad_s >= 0.0:
        return joint_torque_nm / (ratio * efficiency)
    return (joint_torque_nm * efficiency) / ratio


def evaluate_actuator(
    motor: MotorSpec,
    gearbox: GearboxSpec,
    req: JointRequirement,
) -> ActuatorReport:
    """Evaluate motor + gearbox pairing against joint torque, speed, voltage, and thermal limits."""
    if gearbox.ratio <= 0.0 or not (0.0 < gearbox.efficiency <= 1.0):
        raise ValueError("Gear ratio must be > 0 and efficiency in (0, 1]")
    if motor.kt_nm_a <= 0.0 or motor.r_ohm <= 0.0:
        raise ValueError("Motor kt and resistance must be positive")

    n = gearbox.ratio
    eta = gearbox.efficiency
    km = motor.kt_nm_a / math.sqrt(motor.r_ohm)

    tau_m_accel = motor.j_rotor_kg_m2 * n * abs(req.peak_accel_rad_s2)
    tau_m_peak = req.peak_torque_nm / (n * eta) + tau_m_accel
    tau_m_rms = req.rms_torque_nm / (n * eta)

    i_peak = tau_m_peak / motor.kt_nm_a
    i_rms = tau_m_rms / motor.kt_nm_a

    omega_m_peak = req.peak_vel_rad_s * n
    rpm_peak = omega_m_peak * 60.0 / (2.0 * math.pi)

    # Use exact PMSM d-q voltage ellipse when phase inductance is specified; else DC approximation
    if motor.l_ph_h > 0.0:
        omega_e = motor.pole_pairs * omega_m_peak
        v_d = -omega_e * motor.l_ph_h * i_peak
        v_q = motor.r_ohm * i_peak + motor.kt_nm_a * omega_m_peak
        v_req_peak = math.hypot(v_d, v_q)
    else:
        v_req_peak = motor.kt_nm_a * omega_m_peak + i_peak * motor.r_ohm

    j_reflected = (n * n) * motor.j_rotor_kg_m2
    p_cu_cont = (i_rms * i_rms) * motor.r_ohm
    p_cu_peak = (i_peak * i_peak) * motor.r_ohm

    torque_sf = (motor.i_peak_a / max(i_peak, 1e-9))
    speed_margin = motor.max_rpm / max(rpm_peak, 1e-9)

    torque_ok = i_peak <= motor.i_peak_a
    continuous_thermal_ok = i_rms <= motor.i_cont_a
    voltage_ok = v_req_peak <= motor.v_bus_v
    speed_ok = rpm_peak <= motor.max_rpm

    return ActuatorReport(
        joint_name=req.joint_name,
        motor_name=motor.name,
        topology=gearbox.topology,
        gear_ratio=n,
        motor_constant_nm_sqrt_w=round(km, 4),
        actuator_mass_kg=round(motor.mass_kg + gearbox.mass_kg, 3),
        required_motor_peak_torque_nm=round(tau_m_peak, 3),
        required_motor_rms_torque_nm=round(tau_m_rms, 3),
        required_i_peak_a=round(i_peak, 3),
        required_i_rms_a=round(i_rms, 3),
        peak_motor_rpm=round(rpm_peak, 1),
        required_v_peak_v=round(v_req_peak, 2),
        reflected_inertia_kg_m2=round(j_reflected, 5),
        copper_loss_cont_w=round(p_cu_cont, 2),
        copper_loss_peak_w=round(p_cu_peak, 2),
        torque_safety_factor=round(torque_sf, 2),
        speed_margin_ratio=round(speed_margin, 2),
        torque_ok=torque_ok,
        continuous_thermal_ok=continuous_thermal_ok,
        voltage_ok=voltage_ok,
        speed_ok=speed_ok,
        all_ok=(torque_ok and continuous_thermal_ok and voltage_ok and speed_ok),
        rotor_accel_torque_nm=round(tau_m_accel, 4),
    )


def estimate_battery_pack(
    avg_elec_power_w: float,
    duration_hours: float,
    v_bus_v: float = 48.0,
    dod: float = 0.8,
    efficiency: float = 0.9,
    energy_density_wh_kg: float = 180.0,
) -> Dict[str, float]:
    """Estimate required Li-ion battery pack energy, capacity (Ah), and mass."""
    if avg_elec_power_w < 0.0 or duration_hours <= 0.0 or v_bus_v <= 0.0:
        raise ValueError("Power must be >= 0; duration and voltage must be > 0")
    if not (0.0 < dod <= 1.0) or not (0.0 < efficiency <= 1.0):
        raise ValueError("dod and efficiency must be in (0, 1]")

    pack_wh = (avg_elec_power_w * duration_hours) / (dod * efficiency)
    pack_ah = pack_wh / v_bus_v
    pack_mass_kg = pack_wh / energy_density_wh_kg
    return {
        "v_bus_v": v_bus_v,
        "duration_hours": duration_hours,
        "required_energy_wh": round(pack_wh, 2),
        "required_capacity_ah": round(pack_ah, 2),
        "estimated_pack_mass_kg": round(pack_mass_kg, 2),
    }


def compute_augmentation_factor(
    pos_power_w: float,
    dis_power_w: float = 0.0,
    eta_pos: float = 0.41,
    interface_eff: float = 1.0,
    waist_kg: float = 0.0,
    thigh_kg: float = 0.0,
    shank_kg: float = 0.0,
    foot_kg: float = 0.0,
) -> Dict[str, float]:
    """Compute Mooney (2014) Augmentation Factor (W) with optional Yandell (2017) interface loss.

    Positive AF predicts net metabolic power savings; negative AF predicts penalty.
    Location beta factors (W/kg): waist=3.3, thigh=5.6, shank=5.6, foot=14.8.
    """
    if eta_pos <= 0.0 or not (0.0 < interface_eff <= 1.0):
        raise ValueError("eta_pos must be > 0 and interface_eff in (0, 1]")
    delivered_pos_w = pos_power_w * interface_eff
    benefit_w = (delivered_pos_w + dis_power_w) / eta_pos
    mass_penalty_w = 3.3 * waist_kg + 5.6 * thigh_kg + 5.6 * shank_kg + 14.8 * foot_kg
    af_w = benefit_w - mass_penalty_w
    return {
        "delivered_pos_power_w": round(delivered_pos_w, 2),
        "metabolic_benefit_w": round(benefit_w, 2),
        "mass_penalty_w": round(mass_penalty_w, 2),
        "augmentation_factor_w": round(af_w, 2),
    }


def _demo_presets() -> dict:
    # Preset 1: Incomplete paralysis QDD hip/knee actuator (high backdrivability)
    qdd_motor = MotorSpec(
        name="QDD-Outrunner-90mm",
        kt_nm_a=0.14,
        r_ohm=0.22,
        j_rotor_kg_m2=6.0e-5,
        mass_kg=0.52,
        v_bus_v=48.0,
        i_cont_a=12.0,
        i_peak_a=32.0,
        max_rpm=3500.0,
    )
    qdd_gear = GearboxSpec(ratio=9.0, efficiency=0.90, mass_kg=0.28, backdrivable=True, topology="qdd")
    qdd_hip_req = JointRequirement("hip_pitch_incomplete", peak_torque_nm=30.0, rms_torque_nm=10.0, peak_vel_rad_s=3.5, rms_vel_rad_s=1.4)

    # Preset 2: Complete paralysis (SCI AIS A/B) harmonic hip actuator
    sci_motor = MotorSpec(
        name="Frameless-BLDC-68mm",
        kt_nm_a=0.11,
        r_ohm=0.18,
        j_rotor_kg_m2=4.5e-5,
        mass_kg=0.45,
        v_bus_v=48.0,
        i_cont_a=10.0,
        i_peak_a=22.0,
        max_rpm=5000.0,
    )
    sci_gear = GearboxSpec(ratio=60.0, efficiency=0.80, mass_kg=0.68, backdrivable=False, topology="harmonic")
    sci_hip_req = JointRequirement("hip_pitch_complete_sci", peak_torque_nm=70.0, rms_torque_nm=25.0, peak_vel_rad_s=3.0, rms_vel_rad_s=1.2)

    qdd_report = evaluate_actuator(qdd_motor, qdd_gear, qdd_hip_req)
    sci_report = evaluate_actuator(sci_motor, sci_gear, sci_hip_req)

    # Rough bilateral average electrical power (4 actuated joints + electronics)
    qdd_avg_power = 4.0 * (qdd_report.copper_loss_cont_w + 10.0 * 1.4) + 15.0
    sci_avg_power = 4.0 * (sci_report.copper_loss_cont_w + 25.0 * 1.2) + 25.0

    return {
        "incomplete_qdd": {
            "actuator": asdict(qdd_report),
            "battery_2h": estimate_battery_pack(qdd_avg_power, duration_hours=2.0, v_bus_v=48.0),
            "augmentation_factor_rigid": compute_augmentation_factor(
                pos_power_w=16.0, interface_eff=0.95, waist_kg=1.2, thigh_kg=1.0
            ),
            "augmentation_factor_soft_exosuit": compute_augmentation_factor(
                pos_power_w=16.0, interface_eff=0.75, waist_kg=1.6, shank_kg=0.25, foot_kg=0.25
            ),
        },
        "complete_sci_harmonic": {
            "actuator": asdict(sci_report),
            "battery_2h": estimate_battery_pack(sci_avg_power, duration_hours=2.0, v_bus_v=48.0),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Gait-robot actuator and battery sizing tool")
    parser.add_argument("--demo", action="store_true", help="Run QDD vs complete-SCI harmonic sizing demo")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_demo_presets(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
