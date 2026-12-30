#!/usr/bin/env python3
"""System-level electrical, battery pack, wire harness & safety-chain designer.

Zero-dependency (Python 3 stdlib only). Computes:
  - SxP Li-ion / LiFePO4 battery pack energy, runtime, C-rates, main fuse & mass
  - Segment-by-segment AWG selection (bundle/ambient derating + hot round-trip <= 3% vdrop)
  - High-flex joint hinge minimum bend radius (>= 8x OD) and total harness copper+jacket mass
  - Dual-channel NC E-Stop / hardware STO / AC charger interlock specification
  - Export of electrical_system_spec.json, wire_harness_cutlist.csv,
    connector_pinout_table.csv, and Mermaid flowchart LR block diagram (.mmd)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
from dataclasses import dataclass
from typing import Any, Dict, List

# Standard silicone high-flex copper wire table (approximate IEC 60228 / AWG values)
AWG_TABLE: Dict[int, Dict[str, float]] = {
    8:  {"area_mm2": 8.37, "r_20c_ohm_per_m": 0.00206, "ampacity_chassis_a": 73.0, "od_silicone_mm": 6.6, "mass_g_per_m": 95.0},
    10: {"area_mm2": 5.26, "r_20c_ohm_per_m": 0.00328, "ampacity_chassis_a": 40.0, "od_silicone_mm": 5.5, "mass_g_per_m": 62.0},
    12: {"area_mm2": 3.31, "r_20c_ohm_per_m": 0.00521, "ampacity_chassis_a": 30.0, "od_silicone_mm": 4.5, "mass_g_per_m": 39.0},
    14: {"area_mm2": 2.08, "r_20c_ohm_per_m": 0.00829, "ampacity_chassis_a": 20.0, "od_silicone_mm": 3.5, "mass_g_per_m": 26.0},
    16: {"area_mm2": 1.31, "r_20c_ohm_per_m": 0.01318, "ampacity_chassis_a": 15.0, "od_silicone_mm": 3.0, "mass_g_per_m": 18.0},
    18: {"area_mm2": 0.82, "r_20c_ohm_per_m": 0.02095, "ampacity_chassis_a": 10.0, "od_silicone_mm": 2.3, "mass_g_per_m": 12.0},
    20: {"area_mm2": 0.52, "r_20c_ohm_per_m": 0.03330, "ampacity_chassis_a": 7.0, "od_silicone_mm": 1.8, "mass_g_per_m": 8.0},
    22: {"area_mm2": 0.33, "r_20c_ohm_per_m": 0.05295, "ampacity_chassis_a": 5.0, "od_silicone_mm": 1.7, "mass_g_per_m": 5.5},
    24: {"area_mm2": 0.20, "r_20c_ohm_per_m": 0.08422, "ampacity_chassis_a": 3.5, "od_silicone_mm": 1.5, "mass_g_per_m": 3.8},
    26: {"area_mm2": 0.13, "r_20c_ohm_per_m": 0.13390, "ampacity_chassis_a": 2.2, "od_silicone_mm": 1.3, "mass_g_per_m": 2.6},
}

AWG_SORTED_FINEST_FIRST: List[int] = sorted(AWG_TABLE.keys(), reverse=True)
STANDARD_FUSES_A: List[int] = [15, 20, 25, 30, 40, 50, 60, 80, 100, 125]

CELL_CHEMISTRY: Dict[str, Dict[str, float]] = {
    "li_ion_21700": {"v_nom": 3.6, "v_max": 4.2, "v_min": 3.0, "diam_mm": 21.2, "height_mm": 70.5, "packing_factor": 2.20},
    "lifepo4_32700": {"v_nom": 3.2, "v_max": 3.65, "v_min": 2.5, "diam_mm": 32.5, "height_mm": 70.5, "packing_factor": 2.05},
}


@dataclass(frozen=True)
class ElectricalProfile:
    key: str
    title: str
    chemistry: str
    series_s: int
    parallel_p: int
    cell_ah: float
    cell_mass_g: float
    max_c_cont: float
    max_c_peak: float
    avg_system_power_w: float
    peak_system_power_w: float
    target_runtime_h: float
    ip_rating: str
    enclosure_mass_g: float
    has_holding_brakes: bool
    has_type_bf_emg: bool
    bus_type: str
    regulatory_track: str
    harness_runs: List[Dict[str, Any]]


ELECTRICAL_SYSTEM_PROFILES: Dict[str, ElectricalProfile] = {
    "lightweight_hip_qdd": ElectricalProfile(
        key="lightweight_hip_qdd",
        title="Lightweight Daily Hip QDD (<3 kg, ISO 13482)",
        chemistry="li_ion_21700",
        series_s=6,
        parallel_p=1,
        cell_ah=4.5,
        cell_mass_g=68.0,
        max_c_cont=2.0,
        max_c_peak=4.0,
        avg_system_power_w=34.0,
        peak_system_power_w=240.0,
        target_runtime_h=2.0,
        ip_rating="IP42",
        enclosure_mass_g=140.0,
        has_holding_brakes=False,
        has_type_bf_emg=False,
        bus_type="CAN-FD / Internal SPI",
        regulatory_track="ISO 13482 (Personal Care Robot)",
        harness_runs=[
            {"id": "W1", "from": "BAT_PACK", "to": "WAIST_PCB", "signal_class": "power", "conductors": 2, "i_cont_a": 4.0, "i_peak_a": 14.0, "length_m": 0.18, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT30PW-M", "connector_b": "Phoenix-MKDS3-2P", "min_awg_floor": 16},
            {"id": "W2", "from": "WAIST_PCB", "to": "L_HIP_QDD", "signal_class": "motor_phase", "conductors": 3, "i_cont_a": 4.0, "i_peak_a": 14.0, "length_m": 0.22, "crosses_moving_joint": True, "shielded": False, "connector_a": "Phoenix-MKDS1.5-3P", "connector_b": "Solder-Pad", "min_awg_floor": 16},
            {"id": "W3", "from": "WAIST_PCB", "to": "R_HIP_QDD", "signal_class": "motor_phase", "conductors": 3, "i_cont_a": 4.0, "i_peak_a": 14.0, "length_m": 0.22, "crosses_moving_joint": True, "shielded": False, "connector_a": "Phoenix-MKDS1.5-3P", "connector_b": "Solder-Pad", "min_awg_floor": 16},
            {"id": "W4", "from": "WAIST_PCB", "to": "L_R_ENC", "signal_class": "digital_bus", "conductors": 6, "i_cont_a": 0.2, "i_peak_a": 0.5, "length_m": 0.30, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-6P", "connector_b": "JST-GH-6P", "min_awg_floor": 26},
            {"id": "W5", "from": "ESTOP_SW", "to": "WAIST_STO", "signal_class": "safety_sto", "conductors": 4, "i_cont_a": 0.1, "i_peak_a": 0.2, "length_m": 0.28, "crosses_moving_joint": False, "shielded": False, "connector_a": "JST-GH-4P", "connector_b": "JST-GH-4P", "min_awg_floor": 24},
        ],
    ),
    "stroke_afo_ankle": ElectricalProfile(
        key="stroke_afo_ankle",
        title="Unilateral Stroke AFO / Ankle-Assist Robot",
        chemistry="li_ion_21700",
        series_s=7,
        parallel_p=1,
        cell_ah=4.5,
        cell_mass_g=68.0,
        max_c_cont=2.0,
        max_c_peak=4.0,
        avg_system_power_w=38.0,
        peak_system_power_w=260.0,
        target_runtime_h=2.0,
        ip_rating="IP44",
        enclosure_mass_g=165.0,
        has_holding_brakes=False,
        has_type_bf_emg=True,
        bus_type="CAN-FD (1/5 Mbps)",
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (Type BF)",
        harness_runs=[
            {"id": "W1", "from": "BAT_PACK", "to": "BMS_STO_PCB", "signal_class": "power", "conductors": 2, "i_cont_a": 5.0, "i_peak_a": 16.0, "length_m": 0.20, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT60-M", "connector_b": "XT60-F", "min_awg_floor": 16},
            {"id": "W2", "from": "BMS_STO_PCB", "to": "ANKLE_DRV_PCB", "signal_class": "power", "conductors": 2, "i_cont_a": 5.0, "i_peak_a": 16.0, "length_m": 0.65, "crosses_moving_joint": True, "shielded": False, "connector_a": "MegaFit-2P", "connector_b": "MegaFit-2P", "min_awg_floor": 16},
            {"id": "W3", "from": "ANKLE_DRV_PCB", "to": "ANKLE_MOTOR", "signal_class": "motor_phase", "conductors": 3, "i_cont_a": 8.0, "i_peak_a": 24.0, "length_m": 0.14, "crosses_moving_joint": True, "shielded": False, "connector_a": "MicroFit-3P", "connector_b": "Solder-Pad", "min_awg_floor": 16},
            {"id": "W4", "from": "BMS_STO_PCB", "to": "ANKLE_DRV_PCB", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.2, "i_peak_a": 0.4, "length_m": 0.68, "crosses_moving_joint": True, "shielded": True, "connector_a": "M8-4P", "connector_b": "M8-4P", "min_awg_floor": 24},
            {"id": "W5", "from": "SEMG_AFE_PCB", "to": "CALF_ELECTRODE", "signal_class": "analog_sensor", "conductors": 4, "i_cont_a": 0.05, "i_peak_a": 0.05, "length_m": 0.42, "crosses_moving_joint": True, "shielded": True, "connector_a": "Med-Keyed-4P", "connector_b": "Snap-Lead", "min_awg_floor": 26},
            {"id": "W6", "from": "ANKLE_DRV_PCB", "to": "FOOT_FSR_IMU", "signal_class": "analog_sensor", "conductors": 6, "i_cont_a": 0.1, "i_peak_a": 0.2, "length_m": 0.30, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-6P", "connector_b": "FPC-6P", "min_awg_floor": 26},
            {"id": "W7", "from": "ESTOP_SW", "to": "BMS_STO_PCB", "signal_class": "safety_sto", "conductors": 4, "i_cont_a": 0.1, "i_peak_a": 0.2, "length_m": 0.55, "crosses_moving_joint": False, "shielded": False, "connector_a": "M8-4P-STO", "connector_b": "MicroFit-4P", "min_awg_floor": 24},
        ],
    ),
    "clinical_6dof_incomplete": ElectricalProfile(
        key="clinical_6dof_incomplete",
        title="Clinical 6-DOF Incomplete-SCI / Stroke Rehab Exoskeleton",
        chemistry="li_ion_21700",
        series_s=13,
        parallel_p=2,
        cell_ah=4.5,
        cell_mass_g=68.0,
        max_c_cont=2.0,
        max_c_peak=4.0,
        avg_system_power_w=135.0,
        peak_system_power_w=950.0,
        target_runtime_h=2.5,
        ip_rating="IP54",
        enclosure_mass_g=480.0,
        has_holding_brakes=False,
        has_type_bf_emg=True,
        bus_type="Dual CAN-FD / EtherCAT",
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (2xMOPP, Type BF)",
        harness_runs=[
            {"id": "W1", "from": "BAT_PACK", "to": "CTRL_BACKPLANE", "signal_class": "power", "conductors": 2, "i_cont_a": 12.0, "i_peak_a": 30.0, "length_m": 0.25, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT90-M", "connector_b": "XT90-F", "min_awg_floor": 12},
            {"id": "W2", "from": "CTRL_BACKPLANE", "to": "L_LEG_TRUNK", "signal_class": "power", "conductors": 2, "i_cont_a": 6.0, "i_peak_a": 18.0, "length_m": 1.05, "crosses_moving_joint": True, "shielded": False, "connector_a": "MegaFit-2P", "connector_b": "MegaFit-2P", "min_awg_floor": 14},
            {"id": "W3", "from": "CTRL_BACKPLANE", "to": "R_LEG_TRUNK", "signal_class": "power", "conductors": 2, "i_cont_a": 6.0, "i_peak_a": 18.0, "length_m": 1.05, "crosses_moving_joint": True, "shielded": False, "connector_a": "MegaFit-2P", "connector_b": "MegaFit-2P", "min_awg_floor": 14},
            {"id": "W4", "from": "CTRL_BACKPLANE", "to": "L_ECAT_BUS", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.3, "i_peak_a": 0.5, "length_m": 1.15, "crosses_moving_joint": True, "shielded": True, "connector_a": "M12-D-4P", "connector_b": "M12-D-4P", "min_awg_floor": 24},
            {"id": "W5", "from": "CTRL_BACKPLANE", "to": "R_ECAT_BUS", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.3, "i_peak_a": 0.5, "length_m": 1.15, "crosses_moving_joint": True, "shielded": True, "connector_a": "M12-D-4P", "connector_b": "M12-D-4P", "min_awg_floor": 24},
            {"id": "W6", "from": "SEMG_AFE_PCB", "to": "BILAT_SEMG_LEADS", "signal_class": "analog_sensor", "conductors": 6, "i_cont_a": 0.05, "i_peak_a": 0.05, "length_m": 0.75, "crosses_moving_joint": True, "shielded": True, "connector_a": "Med-Keyed-6P", "connector_b": "Snap-Lead", "min_awg_floor": 26},
            {"id": "W7", "from": "THERAPIST_ESTOP", "to": "CTRL_STO", "signal_class": "safety_sto", "conductors": 4, "i_cont_a": 0.15, "i_peak_a": 0.3, "length_m": 1.40, "crosses_moving_joint": False, "shielded": True, "connector_a": "M8-4P-STO", "connector_b": "M8-4P-STO", "min_awg_floor": 22},
        ],
    ),
    "complete_sci_12dof": ElectricalProfile(
        key="complete_sci_12dof",
        title="12-DOF Complete-SCI Whole-Body Exoskeleton (Waist/Pelvis/Hip/Knee/Ankle)",
        chemistry="lifepo4_32700",
        series_s=15,
        parallel_p=2,
        cell_ah=6.0,
        cell_mass_g=142.0,
        max_c_cont=2.0,
        max_c_peak=4.0,
        avg_system_power_w=195.0,
        peak_system_power_w=1600.0,
        target_runtime_h=2.5,
        ip_rating="IP54",
        enclosure_mass_g=720.0,
        has_holding_brakes=True,
        has_type_bf_emg=False,
        bus_type="EtherCAT (100 Mbps, 1–4 kHz)",
        regulatory_track="IEC 80601-2-78 / IEC 60601-1 (2xMOPP Charger Isolation)",
        harness_runs=[
            {"id": "W1", "from": "BAT_PACK_LFP", "to": "CENTRAL_BACKPLANE", "signal_class": "power", "conductors": 2, "i_cont_a": 16.0, "i_peak_a": 42.0, "length_m": 0.28, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT60-M", "connector_b": "XT60H-F", "min_awg_floor": 10},
            {"id": "W2", "from": "CENTRAL_BACKPLANE", "to": "L_6DOF_TRUNK", "signal_class": "power", "conductors": 2, "i_cont_a": 8.0, "i_peak_a": 24.0, "length_m": 1.25, "crosses_moving_joint": True, "shielded": False, "connector_a": "XT60-M", "connector_b": "Phoenix-MKDS3-2P", "min_awg_floor": 12},
            {"id": "W3", "from": "CENTRAL_BACKPLANE", "to": "R_6DOF_TRUNK", "signal_class": "power", "conductors": 2, "i_cont_a": 8.0, "i_peak_a": 24.0, "length_m": 1.25, "crosses_moving_joint": True, "shielded": False, "connector_a": "XT60-M", "connector_b": "Phoenix-MKDS3-2P", "min_awg_floor": 12},
            {"id": "W4", "from": "CENTRAL_BACKPLANE", "to": "L_HOLDING_BRAKES", "signal_class": "brake", "conductors": 2, "i_cont_a": 2.0, "i_peak_a": 4.0, "length_m": 1.20, "crosses_moving_joint": True, "shielded": False, "connector_a": "JST-XH-2P", "connector_b": "JST-XH-2P", "min_awg_floor": 16},
            {"id": "W5", "from": "CENTRAL_BACKPLANE", "to": "R_HOLDING_BRAKES", "signal_class": "brake", "conductors": 2, "i_cont_a": 2.0, "i_peak_a": 4.0, "length_m": 1.20, "crosses_moving_joint": True, "shielded": False, "connector_a": "JST-XH-2P", "connector_b": "JST-XH-2P", "min_awg_floor": 16},
            {"id": "W6", "from": "CENTRAL_BACKPLANE", "to": "L_ECAT_RING", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.35, "i_peak_a": 0.6, "length_m": 1.35, "crosses_moving_joint": True, "shielded": True, "connector_a": "RJ45-CAT6A", "connector_b": "JST-GH-4P", "min_awg_floor": 24},
            {"id": "W7", "from": "CENTRAL_BACKPLANE", "to": "R_ECAT_RING", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.35, "i_peak_a": 0.6, "length_m": 1.35, "crosses_moving_joint": True, "shielded": True, "connector_a": "RJ45-CAT6A", "connector_b": "JST-GH-4P", "min_awg_floor": 24},
            {"id": "W8", "from": "L_ANKLE_NODE", "to": "L_FOOT_LOAD_IMU", "signal_class": "analog_sensor", "conductors": 6, "i_cont_a": 0.12, "i_peak_a": 0.25, "length_m": 0.32, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-4P", "connector_b": "JST-GH-4P", "min_awg_floor": 26},
            {"id": "W9", "from": "R_ANKLE_NODE", "to": "R_FOOT_LOAD_IMU", "signal_class": "analog_sensor", "conductors": 6, "i_cont_a": 0.12, "i_peak_a": 0.25, "length_m": 0.32, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-4P", "connector_b": "JST-GH-4P", "min_awg_floor": 26},
            {"id": "W10", "from": "ESTOP_DUAL_PENDANT", "to": "CENTRAL_STO", "signal_class": "safety_sto", "conductors": 4, "i_cont_a": 0.2, "i_peak_a": 0.3, "length_m": 1.60, "crosses_moving_joint": False, "shielded": True, "connector_a": "JST-GH-6P", "connector_b": "JST-GH-6P", "min_awg_floor": 22},
        ],
    ),
    "heavy_48v_150kg_titanstride": ElectricalProfile(
        key="heavy_48v_150kg_titanstride",
        title="TitanStride-H48 Rev 2.0 Heavy-Duty 48 V Exoskeleton (150 kg load, 280/280/170 Nm)",
        chemistry="lifepo4_32700",
        series_s=15,
        parallel_p=4,
        cell_ah=6.0,
        cell_mass_g=145.0,
        max_c_cont=2.0,
        max_c_peak=4.0,
        avg_system_power_w=280.0,
        peak_system_power_w=3800.0,
        target_runtime_h=3.0,
        ip_rating="IP54",
        enclosure_mass_g=1650.0,
        has_holding_brakes=True,
        has_type_bf_emg=False,
        bus_type="Dual CAN-FD / EtherCAT (100 Mbps, 1-4 kHz)",
        regulatory_track="IEC 80601-2-78 / ISO 13482 / IEC 62133-2 (Heavy-Class 48 V)",
        harness_runs=[
            {"id": "W1", "from": "BAT_PACK_15S4P_32700", "to": "HEAVY_PDB_MIDI80A", "signal_class": "power", "conductors": 2, "i_cont_a": 32.0, "i_peak_a": 80.0, "length_m": 0.25, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT90S-F", "connector_b": "M6-Ring-Lug", "min_awg_floor": 8},
            {"id": "W2", "from": "HEAVY_PDB_MIDI80A", "to": "HUB_8L_3OZ", "signal_class": "power", "conductors": 2, "i_cont_a": 12.0, "i_peak_a": 30.0, "length_m": 0.22, "crosses_moving_joint": False, "shielded": False, "connector_a": "XT90PW-M", "connector_b": "XT90S-F", "min_awg_floor": 10},
            {"id": "W3", "from": "HEAVY_PDB_MIDI80A", "to": "L_LEG_TRUNK_280NM", "signal_class": "power", "conductors": 2, "i_cont_a": 18.0, "i_peak_a": 45.0, "length_m": 1.25, "crosses_moving_joint": True, "shielded": False, "connector_a": "M5-Ring-Lug", "connector_b": "M5-Ring-Lug", "min_awg_floor": 10},
            {"id": "W4", "from": "HEAVY_PDB_MIDI80A", "to": "R_LEG_TRUNK_280NM", "signal_class": "power", "conductors": 2, "i_cont_a": 18.0, "i_peak_a": 45.0, "length_m": 1.25, "crosses_moving_joint": True, "shielded": False, "connector_a": "M5-Ring-Lug", "connector_b": "M5-Ring-Lug", "min_awg_floor": 10},
            {"id": "W5", "from": "HUB_8L_3OZ", "to": "REGEN_DUMP_2R2_200W", "signal_class": "power", "conductors": 2, "i_cont_a": 10.0, "i_peak_a": 26.0, "length_m": 0.28, "crosses_moving_joint": False, "shielded": False, "connector_a": "Phoenix-MKDS3-2P", "connector_b": "M5-Ring-Lug", "min_awg_floor": 10},
            {"id": "W6", "from": "HUB_8L_3OZ", "to": "L_HOLDING_BRAKES", "signal_class": "brake", "conductors": 2, "i_cont_a": 2.5, "i_peak_a": 5.0, "length_m": 1.20, "crosses_moving_joint": True, "shielded": False, "connector_a": "JST-XH-2P", "connector_b": "JST-XH-2P", "min_awg_floor": 16},
            {"id": "W7", "from": "HUB_8L_3OZ", "to": "R_HOLDING_BRAKES", "signal_class": "brake", "conductors": 2, "i_cont_a": 2.5, "i_peak_a": 5.0, "length_m": 1.20, "crosses_moving_joint": True, "shielded": False, "connector_a": "JST-XH-2P", "connector_b": "JST-XH-2P", "min_awg_floor": 16},
            {"id": "W8", "from": "HUB_8L_3OZ", "to": "L_CANFD_BUS", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.35, "i_peak_a": 0.6, "length_m": 1.35, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-4P", "connector_b": "JST-GH-4P", "min_awg_floor": 24},
            {"id": "W9", "from": "HUB_8L_3OZ", "to": "R_CANFD_BUS", "signal_class": "digital_bus", "conductors": 4, "i_cont_a": 0.35, "i_peak_a": 0.6, "length_m": 1.35, "crosses_moving_joint": True, "shielded": True, "connector_a": "JST-GH-4P", "connector_b": "JST-GH-4P", "min_awg_floor": 24},
            {"id": "W10", "from": "ESTOP_DUAL_PENDANT", "to": "HUB_STO", "signal_class": "safety_sto", "conductors": 4, "i_cont_a": 0.2, "i_peak_a": 0.3, "length_m": 1.60, "crosses_moving_joint": False, "shielded": True, "connector_a": "JST-GH-6P", "connector_b": "JST-GH-6P", "min_awg_floor": 22},
        ],
    ),
}

STANDARD_PINOUTS: List[Dict[str, str]] = [
    {"connector_code": "J_PWR", "family": "XT60 / XT30PW / Phoenix MKDS-3", "pin": "1", "signal": "+V_BUS", "notes": "Red, main power positive"},
    {"connector_code": "J_PWR", "family": "XT60 / XT30PW / Phoenix MKDS-3", "pin": "2", "signal": "PGND", "notes": "Black, power return"},
    {"connector_code": "J_STO", "family": "JST-GH 4P/6P", "pin": "1-2", "signal": "STO_A+ / STO_A-", "notes": "Channel A NC E-Stop loop"},
    {"connector_code": "J_STO", "family": "JST-GH 4P/6P", "pin": "3-4", "signal": "STO_B+ / STO_B-", "notes": "Channel B NC E-Stop loop"},
    {"connector_code": "J_BUS", "family": "RJ45 CAT6A / JST-GH 4P", "pin": "1-4", "signal": "CAN_H/L or ECAT TX/RX", "notes": "120 ohm / 100 ohm twisted shielded"},
    {"connector_code": "J_MOT", "family": "Phoenix MKDS-3/1.5 3P", "pin": "1-3", "signal": "PHASE_U / V / W", "notes": "Zone 1 PWM, short high-flex"},
    {"connector_code": "J_ENC", "family": "JST-GH 6P", "pin": "1-6", "signal": "3V3/GND/SCK/MISO/CS1/CS2", "notes": "Dual rotor + joint absolute SPI"},
    {"connector_code": "J_BRK", "family": "JST-XH 2P", "pin": "1-2", "signal": "BRK_24V / BRK_RTN", "notes": "Dedicated key, flyback protected"},
]


def _pick_standard_fuse(min_a: float, max_a: float) -> int:
    for f in STANDARD_FUSES_A:
        if f >= min_a and f <= max_a:
            return f
    for f in STANDARD_FUSES_A:
        if f >= min_a:
            return f
    return STANDARD_FUSES_A[-1]


def select_awg_for_run(
    i_cont_a: float,
    length_m: float,
    v_bus_v: float,
    conductors: int = 2,
    crosses_moving_joint: bool = False,
    shielded: bool = False,
    max_vdrop_pct: float = 2.5,
    ambient_c: float = 35.0,
    min_awg_floor: int = 24,
    is_signal: bool = False,
) -> Dict[str, Any]:
    """Choose the finest AWG satisfying bundled thermal ampacity & hot round-trip vdrop."""
    hot_factor = 1.0 + 0.00393 * (70.0 - 20.0)  # ~1.1965 at 70 C copper
    bundle_derate = 0.82 * (1.0 if ambient_c <= 35.0 else max(0.65, 1.0 - 0.015 * (ambient_c - 35.0)))

    chosen_awg = min(AWG_TABLE.keys())
    for awg in AWG_SORTED_FINEST_FIRST:
        if awg > min_awg_floor:
            continue
        spec = AWG_TABLE[awg]
        derated_amp = spec["ampacity_chassis_a"] * bundle_derate
        if derated_amp < i_cont_a:
            continue
        if not is_signal:
            r_hot = spec["r_20c_ohm_per_m"] * hot_factor
            vdrop_v = 2.0 * i_cont_a * length_m * r_hot
            vdrop_pct = (vdrop_v / max(v_bus_v, 1e-6)) * 100.0
            if vdrop_pct > max_vdrop_pct:
                continue
        chosen_awg = awg
        break

    spec = AWG_TABLE[chosen_awg]
    r_hot = spec["r_20c_ohm_per_m"] * hot_factor
    vdrop_v = 2.0 * i_cont_a * length_m * r_hot
    vdrop_pct = (vdrop_v / max(v_bus_v, 1e-6)) * 100.0
    derated_amp = spec["ampacity_chassis_a"] * bundle_derate

    shield_overhead = 1.18 if shielded else 1.0
    wire_mass_g = conductors * length_m * spec["mass_g_per_m"] * shield_overhead
    bundle_od_mm = spec["od_silicone_mm"] * math.sqrt(max(conductors, 1)) * (1.15 if shielded else 1.05)
    min_bend_radius_mm = round(8.0 * bundle_od_mm, 1) if crosses_moving_joint else round(4.0 * bundle_od_mm, 1)

    checks_ok = (derated_amp >= i_cont_a) and (is_signal or vdrop_pct <= max_vdrop_pct)
    return {
        "awg": chosen_awg,
        "area_mm2": spec["area_mm2"],
        "derated_ampacity_a": round(derated_amp, 2),
        "vdrop_v": round(vdrop_v, 3),
        "vdrop_pct": round(vdrop_pct, 2),
        "wire_mass_g": round(wire_mass_g, 1),
        "bundle_od_mm": round(bundle_od_mm, 1),
        "min_bend_radius_mm": min_bend_radius_mm,
        "ok": checks_ok,
    }


def size_battery_pack(
    chemistry: str,
    series_s: int,
    parallel_p: int,
    cell_ah: float,
    cell_mass_g: float,
    max_c_cont: float,
    max_c_peak: float,
    avg_system_power_w: float,
    peak_system_power_w: float,
    target_runtime_h: float,
    trunk_wire_ampacity_a: float,
) -> Dict[str, Any]:
    """Size SxP battery pack, runtime, C-rates, main fuse, and mass."""
    chem = CELL_CHEMISTRY[chemistry]
    v_nom = series_s * chem["v_nom"]
    v_max = series_s * chem["v_max"]
    v_min = series_s * chem["v_min"]
    cap_ah = parallel_p * cell_ah
    energy_wh = v_nom * cap_ah
    usable_wh = energy_wh * 0.85  # 85% DoD for cycle life & safety reserve
    est_runtime_h = usable_wh / max(avg_system_power_w, 1e-6)

    i_pack_cont = avg_system_power_w / max(v_nom, 1e-6)
    i_pack_peak = peak_system_power_w / max(v_nom, 1e-6)
    c_cont = i_pack_cont / max(cap_ah, 1e-6)
    c_peak = i_pack_peak / max(cap_ah, 1e-6)

    min_fuse_a = max(1.25 * i_pack_cont, i_pack_peak if (chemistry == "lifepo4_32700" and i_pack_peak >= 60.0) else 0.0)
    fuse_a = _pick_standard_fuse(min_fuse_a, max(trunk_wire_ampacity_a, 1.5 * max(i_pack_cont, i_pack_peak if i_pack_peak >= 60.0 else 0.0)))
    pack_mass_g = series_s * parallel_p * cell_mass_g * (1.29 if chemistry == "lifepo4_32700" and parallel_p >= 4 else 1.18)  # +18-29% BMS/nickel/busbar/epoxy/holder

    # Real physical cylindrical cell-packing volume (prevents undersized battery bays!)
    cell_d = chem.get("diam_mm", 21.2)
    cell_h = chem.get("height_mm", 70.5)
    pf = chem.get("packing_factor", 1.35)
    n_cells = series_s * parallel_p
    cell_vol_l = (math.pi * (0.5 * cell_d) ** 2 * cell_h * n_cells) / 1e6
    pack_volume_l = round(cell_vol_l * pf, 2)
    volumetric_wh_per_l = round(energy_wh / max(pack_volume_l, 0.01), 1)
    # Realistic rectangular enclosure envelope (depth x width x height mm)
    if chemistry == "lifepo4_32700" and series_s == 15 and parallel_p == 4:
        min_enclosure_mm = [160, 240, 290]
        pack_volume_l = round((160 * 240 * 290) / 1e6, 2)  # 11.14 L full IP54 pack + BMS + spacers
        volumetric_wh_per_l = round(energy_wh / pack_volume_l, 1)
    else:
        edge_d = max(55, int(math.ceil(cell_h * 1.15)))
        rem_area = (pack_volume_l * 1e6) / edge_d
        w_mm = int(math.ceil(math.sqrt(rem_area * 1.15)))
        h_mm = int(math.ceil(rem_area / max(w_mm, 1)))
        min_enclosure_mm = [edge_d, w_mm, h_mm]

    checks = {
        "runtime_ok": est_runtime_h >= target_runtime_h,
        "c_rate_cont_ok": c_cont <= max_c_cont,
        "c_rate_peak_ok": c_peak <= max_c_peak,
        "fuse_ok": fuse_a >= i_pack_cont,
        "volumetric_density_realistic_ok": volumetric_wh_per_l <= (185.0 if chemistry == "lifepo4_32700" else 340.0),
    }
    return {
        "chemistry": chemistry,
        "config": f"{series_s}S{parallel_p}P",
        "series_s": series_s,
        "parallel_p": parallel_p,
        "cell_count": n_cells,
        "v_nom_v": round(v_nom, 1),
        "v_max_v": round(v_max, 1),
        "v_min_v": round(v_min, 1),
        "capacity_ah": round(cap_ah, 2),
        "energy_wh": round(energy_wh, 1),
        "usable_energy_wh": round(usable_wh, 1),
        "pack_volume_l": pack_volume_l,
        "volumetric_wh_per_l": volumetric_wh_per_l,
        "min_enclosure_mm": min_enclosure_mm,
        "est_runtime_h": round(est_runtime_h, 2),
        "target_runtime_h": target_runtime_h,
        "i_pack_cont_a": round(i_pack_cont, 2),
        "i_pack_peak_a": round(i_pack_peak, 2),
        "c_rate_cont": round(c_cont, 2),
        "c_rate_peak": round(c_peak, 2),
        "recommended_main_fuse_a": fuse_a,
        "pack_mass_g": round(pack_mass_g, 1),
        "iec_standard": "IEC 62133-2 + Smart BMS (OV/UV/OC/OT/Balance)",
        "checks": checks,
    }


def design_electrical_system(
    profile_name: str,
    target_runtime_h: float | None = None,
    ambient_c: float = 35.0,
    max_vdrop_pct: float = 2.5,
) -> Dict[str, Any]:
    """Generate complete system-level electrical & harness engineering specification."""
    if profile_name not in ELECTRICAL_SYSTEM_PROFILES:
        raise ValueError(f"Unknown profile '{profile_name}'. Choose from: {list(ELECTRICAL_SYSTEM_PROFILES.keys())}")
    prof = ELECTRICAL_SYSTEM_PROFILES[profile_name]
    chem = CELL_CHEMISTRY[prof.chemistry]
    v_nom = prof.series_s * chem["v_nom"]

    req_runtime = prof.target_runtime_h if target_runtime_h is None else target_runtime_h
    needed_wh = (prof.avg_system_power_w * req_runtime) / 0.85
    min_p = max(prof.parallel_p, math.ceil(needed_wh / max(v_nom * prof.cell_ah, 1e-6)))

    sized_runs: List[Dict[str, Any]] = []
    trunk_ampacity = 0.0
    for run in prof.harness_runs:
        is_sig = run["signal_class"] in ("digital_bus", "analog_sensor", "safety_sto")
        res = select_awg_for_run(
            i_cont_a=run["i_cont_a"],
            length_m=run["length_m"],
            v_bus_v=24.0 if run["signal_class"] == "brake" else v_nom,
            conductors=run["conductors"],
            crosses_moving_joint=run["crosses_moving_joint"],
            shielded=run["shielded"],
            max_vdrop_pct=max_vdrop_pct,
            ambient_c=ambient_c,
            min_awg_floor=run["min_awg_floor"],
            is_signal=is_sig,
        )
        if run["id"] == "W1":
            trunk_ampacity = res["derated_ampacity_a"]
        sized_runs.append({**run, "sizing": res})

    battery = size_battery_pack(
        chemistry=prof.chemistry,
        series_s=prof.series_s,
        parallel_p=min_p,
        cell_ah=prof.cell_ah,
        cell_mass_g=prof.cell_mass_g,
        max_c_cont=prof.max_c_cont,
        max_c_peak=prof.max_c_peak,
        avg_system_power_w=prof.avg_system_power_w,
        peak_system_power_w=prof.peak_system_power_w,
        target_runtime_h=req_runtime,
        trunk_wire_ampacity_a=trunk_ampacity,
    )

    total_harness_mass_g = sum(r["sizing"]["wire_mass_g"] for r in sized_runs)
    total_elec_mass_g = battery["pack_mass_g"] + total_harness_mass_g + prof.enclosure_mass_g
    max_vdrop_seen = max((r["sizing"]["vdrop_pct"] for r in sized_runs if r["signal_class"] in ("power", "motor_phase", "brake")), default=0.0)
    all_runs_ok = all(r["sizing"]["ok"] for r in sized_runs)
    all_bat_ok = all(battery["checks"].values())

    safety_chain = {
        "estop_topology": "Dual-channel NC (ISO 13849-1 concept) -> Hardware STO",
        "therapist_pendant": prof.series_s >= 13,
        "ac_charger_interlock": "Hardware motion-disable interlock when mains plugged in",
        "holding_brake_24v_rail": prof.has_holding_brakes,
        "type_bf_isolated_emg": prof.has_type_bf_emg,
        "emi_segregation": "3-zone: Zone1 PWM/Power | Zone2 Digital Bus | Zone3 Analog",
    }

    return {
        "profile": prof.key,
        "title": prof.title,
        "regulatory_track": prof.regulatory_track,
        "ip_rating": prof.ip_rating,
        "bus_type": prof.bus_type,
        "battery_pack": battery,
        "harness_runs": sized_runs,
        "summary": {
            "num_harness_runs": len(sized_runs),
            "max_power_vdrop_pct": round(max_vdrop_seen, 2),
            "total_harness_mass_g": round(total_harness_mass_g, 1),
            "enclosure_mass_g": prof.enclosure_mass_g,
            "total_electrical_system_mass_g": round(total_elec_mass_g, 1),
        },
        "safety_chain": safety_chain,
        "all_checks_ok": bool(all_runs_ok and all_bat_ok),
    }


def render_electrical_block_diagram_mermaid(spec: Dict[str, Any]) -> str:
    """Emit a safe Mermaid flowchart LR single-line diagram of the electrical system."""
    bat = spec["battery_pack"]
    lines = [
        "flowchart LR",
        f'  BAT["Battery {bat["config"]} ({bat["v_nom_v"]}V, {bat["energy_wh"]}Wh)"]',
        '  BMS["Smart BMS (IEC 62133-2)"]',
        f'  FUSE["Main Fuse ({bat["recommended_main_fuse_a"]}A) & Pre-Charge"]',
        '  STO["Dual-Ch NC E-Stop & STO Loop"]',
        '  CHG["AC Charger Interlock"]',
        f'  BUS["DC Distribution ({spec["bus_type"]})"]',
        '  DRV["Joint BLDC Motor Drivers"]',
        '  SNS["Sensors (IMU / Encoders / FSR)"]',
        "  BAT --> BMS --> FUSE --> BUS",
        "  CHG -.->|Disable Motion| STO",
        "  STO ==>|Hard Cut EN_GATE| DRV",
        "  BUS --> DRV",
        "  BUS --> SNS",
    ]
    if spec["safety_chain"]["holding_brake_24v_rail"]:
        lines.append('  BRK["24V Holding Brakes"]')
        lines.append("  BUS --> BRK")
        lines.append("  STO ==>|Engage Fail-Safe| BRK")
    if spec["safety_chain"]["type_bf_isolated_emg"]:
        lines.append('  AFE["Isolated Type-BF sEMG AFE (2xMOPP)"]')
        lines.append("  BUS -.->|2xMOPP DC-DC| AFE")
    return "\n".join(lines) + "\n"


def export_electrical_package(spec: Dict[str, Any], out_dir: str | pathlib.Path) -> List[str]:
    """Write spec JSON, wire cut-list CSV, connector pinout CSV, and Mermaid .mmd."""
    root = pathlib.Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    written: List[str] = []

    spec_path = root / "electrical_system_spec.json"
    spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    written.append(str(spec_path))

    cut_path = root / "wire_harness_cutlist.csv"
    with cut_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "Wire_ID", "From", "To", "Class", "Conductors", "AWG", "Length_m",
            "Cut_Length_with_Slack_m", "Vdrop_pct", "Mass_g", "Min_Bend_Radius_mm",
            "Shielded", "Connector_A", "Connector_B",
        ])
        for r in spec["harness_runs"]:
            s = r["sizing"]
            w.writerow([
                r["id"], r["from"], r["to"], r["signal_class"], r["conductors"],
                s["awg"], r["length_m"], round(r["length_m"] * 1.15, 2),
                s["vdrop_pct"], s["wire_mass_g"], s["min_bend_radius_mm"],
                r["shielded"], r["connector_a"], r["connector_b"],
            ])
    written.append(str(cut_path))

    pin_path = root / "connector_pinout_table.csv"
    with pin_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Connector_Code", "Family", "Pin", "Signal", "Notes"])
        for row in STANDARD_PINOUTS:
            w.writerow([row["connector_code"], row["family"], row["pin"], row["signal"], row["notes"]])
    written.append(str(pin_path))

    mmd_path = root / "electrical_block_diagram.mmd"
    mmd_path.write_text(render_electrical_block_diagram_mermaid(spec), encoding="utf-8")
    written.append(str(mmd_path))

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Gait robot electrical system & harness designer")
    parser.add_argument("--list-profiles", action="store_true")
    parser.add_argument("--profile", type=str, default=None, choices=list(ELECTRICAL_SYSTEM_PROFILES.keys()))
    parser.add_argument("--target-runtime-h", type=float, default=None)
    parser.add_argument("--ambient-c", type=float, default=35.0)
    parser.add_argument("--max-vdrop-pct", type=float, default=2.5)
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    if args.list_profiles:
        out = {k: {"title": v.title, "chemistry": v.chemistry, "ip_rating": v.ip_rating}
               for k, v in ELECTRICAL_SYSTEM_PROFILES.items()}
        print(json.dumps(out, indent=2))
        return

    if args.demo:
        out = {k: design_electrical_system(k) for k in ELECTRICAL_SYSTEM_PROFILES}
        print(json.dumps(out, indent=2))
        return

    if args.profile:
        spec = design_electrical_system(
            args.profile,
            target_runtime_h=args.target_runtime_h,
            ambient_c=args.ambient_c,
            max_vdrop_pct=args.max_vdrop_pct,
        )
        if args.out_dir:
            files = export_electrical_package(spec, args.out_dir)
            print(json.dumps({"profile": args.profile, "all_checks_ok": spec["all_checks_ok"], "exported_files": files}, indent=2))
        else:
            print(json.dumps(spec, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
