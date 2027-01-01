#!/usr/bin/env python3
"""Quantitative one-stop safety standards compliance verifier for gait-robot designers.

Supports two regulatory tracks:
  - ``medical_raca``: Medical rehabilitation / compensation exoskeletons
    (IEC 80601-2-78:2019+AMD1:2024, ISO 5363:2024, IEC 60601-1 Ed 3.2,
     IEC 60601-1-2 Ed 4.1, ISO 13849-1:2023, ISO 13854, IEC 62133-2,
     UL 94 V-0, IEC 60529, ISO 10993, IEC 62304, ISO 14971:2019,
     FDA Section 524B / IEC 81001-5-1, IEC 62366-1)
  - ``personal_care_iso13482``: Non-medical wellness / daily mobility assist robots
    (ISO 13482:2014 restraint-type physical assistant robot, ASTM F48
     [F3323/F3427/F3517/F3771], ISO 13849-1:2023, ISO 13854, IEC 62133-2,
     UL 94 V-0, IEC 60529, IEC 62368-1, EMC/RF [KC/FCC/CE RED],
     EU Machinery Regulation (EU) 2023/1230)

Pure Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

DISCLAIMER = (
    "Pre-submission engineering compliance verification aid only. Does NOT certify any "
    "device, does NOT constitute legal/regulatory advice, and does NOT replace accredited "
    "testing laboratories (e.g., KTC/KTL/KTR, UL, TUV, SGS), IRB/ethics review, licensed "
    "RA specialists, or formal MFDS / US FDA / EU Notified Body conformity assessment."
)

VALID_TRACKS = ("medical_raca", "personal_care_iso13482")
VALID_USE_SETTINGS = ("hospital_rehab", "personal_home")
PL_RANK = {"none": 0, "a": 1, "b": 2, "c": 3, "d": 4, "e": 5}
IP_ORDER = {"IP00": 0, "IP20": 20, "IP40": 40, "IP42": 42, "IP44": 44, "IP52": 52, "IP54": 54, "IP55": 55, "IP65": 65, "IP67": 67}
SEVERITY_RANK = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2}
STATUS_SCORE = {"PASS": 1.0, "PARTIAL": 0.5, "FAIL": 0.0}
KPA_TO_MMHG = 7.50062
CAPILLARY_CLOSING_KPA = 4.27  # ~32.0 mmHg sustained capillary occlusion threshold

# Artifact names discovered by --project-dir
PROJECT_ARTIFACT_FILENAMES = {
    "fullstack_codesign": "fullstack_codesign_report.json",
    "electrical_spec": "electrical_system_spec.json",
    "pcb_spec": "pcb_hardware_spec.json",
    "pcb_thermal": "pcb_thermal_report.json",
    "vv_fmea": "vv_fmea_gate.json",
    "mujoco_3d": "mujoco_3d_verification.json",
    "rl_stress": "rl_shield_stress.json",
    "vision_design": "vision_camera_design.json",
    "biocompatibility": "biocompatibility_iso10993.json",
    "emc_lab": "iec60601_lab_report.json",
    "mech_fatigue": "mechanical_fatigue_report.json",
    "iso5363_tests": "iso5363_tests.json",
    "biomech_interface": "biomech_interface.json",
    "functional_safety_sto": "functional_safety_sto.json",
    "iec62304": "iec62304_traceability.json",
    "cyber_524b": "cybersecurity_524b.json",
    "sbom_cdx": "sbom.cdx.json",
    "sbom_spdx": "sbom.spdx.json",
    "ai_pccp": "ai_pccp_report.json",
    "usability": "usability_iec62366.json",
    "ifu": "ifu_labeling.json",
}


def _check(
    check_id: str,
    domain: str,
    standards: str,
    status: str,
    severity: str,
    computed_metrics: dict[str, Any],
    observed: str,
    gap: str,
    modifications: list[str],
) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "domain": domain,
        "standards": standards,
        "status": status,
        "severity": severity,
        "computed_metrics": computed_metrics,
        "observed_evidence": observed,
        "gap_description": gap,
        "required_design_modifications": modifications,
    }


def _parse_ip_code(rating: str | None) -> int:
    if not rating:
        return 0
    tok = str(rating).strip().upper()
    if tok in IP_ORDER:
        return IP_ORDER[tok]
    if len(tok) == 4 and tok.startswith("IP") and tok[2].isdigit() and tok[3].isdigit():
        return int(tok[2]) * 10 + int(tok[3])
    return 0


def _compute_cuff_pressure_from_torque(
    torque_nm: float | None,
    lever_arm_m: float | None,
    cuff_area_cm2: float | None,
) -> dict[str, float] | None:
    """Compute normal force (N) and average interface pressure (kPa, mmHg)."""
    if torque_nm is None or lever_arm_m is None or cuff_area_cm2 is None:
        return None
    if lever_arm_m <= 0.0 or cuff_area_cm2 <= 0.0:
        return None
    normal_force_n = abs(float(torque_nm)) / float(lever_arm_m)
    area_m2 = float(cuff_area_cm2) * 1e-4
    pressure_kpa = (normal_force_n / area_m2) / 1000.0
    return {
        "normal_force_n": round(normal_force_n, 2),
        "pressure_kpa": round(pressure_kpa, 2),
        "pressure_mmhg": round(pressure_kpa * KPA_TO_MMHG, 2),
    }


def _extract_worst_skin_temp(pcb_thermal: dict[str, Any] | None) -> float | None:
    if not isinstance(pcb_thermal, dict):
        return None
    if isinstance(pcb_thermal.get("t_skin_peak_c"), (int, float)):
        return float(pcb_thermal["t_skin_peak_c"])
    temps: list[float] = []
    for val in pcb_thermal.values():
        if isinstance(val, dict) and isinstance(val.get("t_skin_peak_c"), (int, float)):
            temps.append(float(val["t_skin_peak_c"]))
    return max(temps) if temps else None


def build_template_spec(track: str = "medical_raca") -> dict[str, Any]:
    """Return a clean designer input JSON template for either regulatory track."""
    if track not in VALID_TRACKS:
        raise ValueError(f"Unsupported track '{track}'. Choose from {VALID_TRACKS}.")

    if track == "medical_raca":
        return {
            "meta": {
                "robot_name": "Template-Medical-Exo-12DOF",
                "track": "medical_raca",
                "use_setting": "hospital_rehab",
                "impairment": "complete_sci",
                "insensate_user": True,
                "has_ai_or_rl": True,
                "has_wireless": False,
                "rated_patient_mass_kg": 100.0,
            },
            "kinematics_rom": {
                "hip_sw_min_deg": -15.0,
                "hip_sw_max_deg": 110.0,
                "knee_sw_min_deg": 0.0,
                "knee_sw_max_deg": 115.0,
                "ankle_sw_min_deg": -25.0,
                "ankle_sw_max_deg": 20.0,
                "hip_hard_stop_margin_deg": 4.0,
                "knee_hard_stop_min_deg": -2.0,
                "knee_hard_stop_margin_deg": 4.0,
                "ankle_hard_stop_margin_deg": 4.0,
                "peak_actuator_stall_torque_nm": 90.0,
                "hard_stop_torque_rating_nm": 220.0,
                "limb_eff_inertia_kgm2": 0.35,
                "omega_stop_rad_s": 2.5,
            },
            "biomech_interface": {
                "sustained_torque_nm": 8.0,
                "peak_torque_nm": 45.0,
                "lever_arm_m": 0.18,
                "cuff_area_cm2": 120.0,
                "sustained_cuff_pressure_kpa": None,
                "peak_cuff_pressure_kpa": None,
                "passive_alignment_dof": True,
                "compliant_cuff_liner": True,
            },
            "pinch_geometry": {
                "min_exposed_moving_gap_mm": 2.0,
                "rotating_joints_guarded": True,
                "telescoping_pinch_covers": True,
            },
            "structural_fatigue": {
                "uses_3dp_thermoplastic_load_bearing": False,
                "static_sf_at_2p5bw": 3.15,
                "fatigue_sf_1e7": 2.02,
                "fea_3d_completed": True,
                "dummy_static_2p5bw_passed": True,
            },
            "iso5363_and_f48": {
                "joint_positional_error_deg": 1.2,
                "actuated_part_durability_cycles": 1_000_000,
                "support_system_durability_cycles": 1_000_000,
                "astm_f48_dhm_and_maintenance_complete": False,
            },
            "functional_safety": {
                "max_joint_torque_nm": 90.0,
                "performance_level": "d",
                "iso13849_category": 3,
                "sto_channels": 2,
                "hardware_watchdog_ms": 5.0,
                "estop_latency_ms": 22.0,
                "single_fault_safe": True,
            },
            "power_loss_and_egress": {
                "backdrivable_qdd": False,
                "nc_holding_brake_present": True,
                "brake_engage_ms": 20.0,
                "damped_descent_verified": True,
                "unpowered_backdrive_torque_nm": 3.5,
                "manual_egress_time_s": 22.0,
            },
            "electrical_isolation": {
                "v_bus_max_charged_v": 54.8,
                "charging_motion_interlock": True,
                "charger_2xmopp": True,
                "mains_creepage_mm": 8.5,
                "mains_clearance_mm": 5.5,
                "dielectric_kvac": 4.0,
                "patient_leakage_nc_ua": 42.0,
                "patient_leakage_sfc_ua": 180.0,
            },
            "battery_and_enclosure": {
                "smart_bms_protections_complete": True,
                "iec62133_2_certified": True,
                "un38_3_certified": True,
                "enclosure_ul94_v0": True,
                "wire_fuse_i2t_verified": True,
                "ip_rating": "IP54",
            },
            "thermal_limits": {
                "skin_temp_35c_ambient_c": 39.8,
                "battery_peak_temp_c": 48.0,
                "thermal_sto_interlock_verified": True,
            },
            "acoustic": {
                "acoustic_noise_1m_dba": 58.0,
            },
            "emc_and_rf": {
                "emc_class": "Class A",
                "esd_contact_kv": 8.0,
                "esd_air_kv": 15.0,
                "radiated_immunity_v_m": 3.0,
                "wireless_rf_sar_certified": False,
            },
            "software_ai_cyber": {
                "control_jitter_p999_ms": 0.18,
                "torque_rmse_pct": 2.9,
                "layer0_zero_heap_deterministic": True,
                "iec62304_class": "Class C",
                "ai_weights_sha256_locked": True,
                "ood_stress_tested": True,
                "sbom_generated": True,
                "signed_ota": True,
            },
            "bio_usability_risk": {
                "iso10993_skin_passed": True,
                "fmea_hazard_count": 16,
                "fmea_all_residual_acceptable": True,
                "multimodal_situation_awareness": True,
                "usability_summative_n": 15,
                "ifu_dexa_mas_contraindications": True,
            },
        }

    # personal_care_iso13482 template
    return {
        "meta": {
            "robot_name": "Template-PersonalCare-HipExo",
            "track": "personal_care_iso13482",
            "use_setting": "personal_home",
            "impairment": "non_medical_wellness",
            "insensate_user": False,
            "has_ai_or_rl": False,
            "has_wireless": True,
            "rated_patient_mass_kg": 90.0,
        },
        "kinematics_rom": {
            "hip_sw_min_deg": -15.0,
            "hip_sw_max_deg": 100.0,
            "knee_sw_min_deg": 0.0,
            "knee_sw_max_deg": 120.0,
            "ankle_sw_min_deg": -25.0,
            "ankle_sw_max_deg": 20.0,
            "hip_hard_stop_margin_deg": 5.0,
            "knee_hard_stop_min_deg": -1.0,
            "knee_hard_stop_margin_deg": 5.0,
            "ankle_hard_stop_margin_deg": 5.0,
            "peak_actuator_stall_torque_nm": 18.0,
            "hard_stop_torque_rating_nm": 45.0,
            "limb_eff_inertia_kgm2": 0.25,
            "omega_stop_rad_s": 3.0,
        },
        "biomech_interface": {
            "sustained_torque_nm": 5.0,
            "peak_torque_nm": 14.0,
            "lever_arm_m": 0.16,
            "cuff_area_cm2": 100.0,
            "sustained_cuff_pressure_kpa": None,
            "peak_cuff_pressure_kpa": None,
            "passive_alignment_dof": True,
            "compliant_cuff_liner": True,
        },
        "pinch_geometry": {
            "min_exposed_moving_gap_mm": 2.5,
            "rotating_joints_guarded": True,
            "telescoping_pinch_covers": True,
        },
        "structural_fatigue": {
            "uses_3dp_thermoplastic_load_bearing": False,
            "static_sf_at_2p5bw": 2.9,
            "fatigue_sf_1e7": 1.85,
            "fea_3d_completed": True,
            "dummy_static_2p5bw_passed": True,
        },
        "iso5363_and_f48": {
            "joint_positional_error_deg": 2.2,
            "actuated_part_durability_cycles": 600_000,
            "support_system_durability_cycles": 600_000,
            "astm_f48_dhm_and_maintenance_complete": True,
        },
        "functional_safety": {
            "max_joint_torque_nm": 18.0,
            "performance_level": "c",
            "iso13849_category": 2,
            "sto_channels": 1,
            "hardware_watchdog_ms": 8.0,
            "estop_latency_ms": 30.0,
            "single_fault_safe": True,
        },
        "power_loss_and_egress": {
            "backdrivable_qdd": True,
            "nc_holding_brake_present": False,
            "brake_engage_ms": 0.0,
            "damped_descent_verified": True,
            "unpowered_backdrive_torque_nm": 0.35,
            "manual_egress_time_s": 35.0,
        },
        "electrical_isolation": {
            "v_bus_max_charged_v": 25.2,
            "charging_motion_interlock": True,
            "charger_2xmopp": False,
            "mains_creepage_mm": 6.4,
            "mains_clearance_mm": 4.0,
            "dielectric_kvac": 3.0,
            "patient_leakage_nc_ua": 80.0,
            "patient_leakage_sfc_ua": 250.0,
        },
        "battery_and_enclosure": {
            "smart_bms_protections_complete": True,
            "iec62133_2_certified": True,
            "un38_3_certified": True,
            "enclosure_ul94_v0": True,
            "wire_fuse_i2t_verified": True,
            "ip_rating": "IP54",
        },
        "thermal_limits": {
            "skin_temp_35c_ambient_c": 38.5,
            "battery_peak_temp_c": 45.0,
            "thermal_sto_interlock_verified": True,
        },
        "acoustic": {
            "acoustic_noise_1m_dba": 52.0,
        },
        "emc_and_rf": {
            "emc_class": "Class B",
            "esd_contact_kv": 8.0,
            "esd_air_kv": 15.0,
            "radiated_immunity_v_m": 10.0,
            "wireless_rf_sar_certified": True,
        },
        "software_ai_cyber": {
            "control_jitter_p999_ms": 0.25,
            "torque_rmse_pct": 3.5,
            "layer0_zero_heap_deterministic": True,
            "iec62304_class": "Class A",
            "ai_weights_sha256_locked": True,
            "ood_stress_tested": True,
            "sbom_generated": True,
            "signed_ota": True,
        },
        "bio_usability_risk": {
            "iso10993_skin_passed": True,
            "fmea_hazard_count": 10,
            "fmea_all_residual_acceptable": True,
            "multimodal_situation_awareness": True,
            "usability_summative_n": 10,
            "ifu_dexa_mas_contraindications": False,
        },
    }


def _safe_load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _sbom_component_count(sbom: dict[str, Any]) -> int:
    """Count what an SBOM lists: CycloneDX components, SPDX 2.x packages or SPDX 3.0 packages."""
    count = sum(len(sbom[key]) for key in ("components", "packages") if isinstance(sbom.get(key), list))
    graph = sbom.get("@graph")
    if isinstance(graph, list):
        count += sum(1 for item in graph if isinstance(item, dict) and item.get("type") == "software_Package")
    return count


def hydrate_spec_from_project_dir(
    project_dir: str | Path,
    track: str = "medical_raca",
    use_setting: str = "hospital_rehab",
) -> tuple[dict[str, Any], dict[str, str]]:
    """Map discovered project JSON artifacts into a safety verifier spec.

    Never fabricates unverified lab certificates: any missing evidence stays
    explicitly ``None`` or ``False`` so the verifier flags real gaps.
    """
    root = Path(project_dir)
    if not root.exists():
        raise FileNotFoundError(f"Project directory does not exist: {root}")

    name_to_key = {v: k for k, v in PROJECT_ARTIFACT_FILENAMES.items()}
    artifacts: dict[str, dict[str, Any]] = {}
    discovered: dict[str, str] = {}
    for jf in sorted(root.rglob("*.json")):
        key = name_to_key.get(jf.name)
        if key and key not in artifacts:
            parsed = _safe_load_json(jf)
            if parsed is not None:
                artifacts[key] = parsed
                discovered[key] = jf.relative_to(root).as_posix()

    elec = artifacts.get("electrical_spec") or {}
    pcb = artifacts.get("pcb_spec") or {}
    pcb_thermal = artifacts.get("pcb_thermal") or {}
    codesign = artifacts.get("fullstack_codesign") or {}
    vv = artifacts.get("vv_fmea") or {}
    rl = artifacts.get("rl_stress") or {}
    vision = artifacts.get("vision_design") or {}
    bio = artifacts.get("biocompatibility") or {}
    emc_lab = artifacts.get("emc_lab") or {}
    fatigue = artifacts.get("mech_fatigue") or {}
    iso5363 = artifacts.get("iso5363_tests") or {}
    biomech = artifacts.get("biomech_interface") or {}
    sto = artifacts.get("functional_safety_sto") or {}
    sw62304 = artifacts.get("iec62304") or {}
    cyber = artifacts.get("cyber_524b") or {}
    sbom = artifacts.get("sbom_cdx") or artifacts.get("sbom_spdx") or {}
    pccp = artifacts.get("ai_pccp") or {}
    usability = artifacts.get("usability") or {}
    ifu = artifacts.get("ifu") or {}

    bat = elec.get("battery_pack") or {}
    safety_chain = elec.get("safety_chain") or {}
    iso = pcb.get("isolation_iec60601_1") or {}
    hil = vv.get("hil_gate") or {}
    struct = vv.get("structural_gate") or {}
    fmea = vv.get("fmea") or {}

    v_bus = None
    if isinstance(pcb.get("bus_inputs"), dict):
        v_bus = pcb["bus_inputs"].get("v_bus_v")
    if v_bus is None and isinstance(codesign.get("pcb_and_driver"), dict):
        v_bus = codesign["pcb_and_driver"].get("v_bus_v")

    charger_text = str(iso.get("charger_interface", ""))
    has_2xmopp = "2xmopp" in charger_text.lower() or "2xmopp" in str(pcb.get("regulatory_track", "")).lower()
    worst_skin = _extract_worst_skin_temp(pcb_thermal)

    has_ai_or_rl = bool(rl or vision)
    fmea_items = fmea.get("items") or []
    cycles = fatigue.get("cycles_completed")
    bio_ok = all(bool(bio.get(k)) for k in ("iso_10993_5_cytotoxicity", "iso_10993_10_sensitization", "iso_10993_23_irritation")) if bio else False
    ifu_ok = all(bool(ifu.get(k)) for k in ("dexa_bmd_contraindication", "ashworth_spasticity_limit", "udi_assigned", "supervision_level_labeled")) if ifu else False

    spec: dict[str, Any] = {
        "meta": {
            "robot_name": root.name,
            "track": track,
            "use_setting": use_setting,
            "impairment": "complete_sci" if track == "medical_raca" else "non_medical_wellness",
            "insensate_user": track == "medical_raca",
            "has_ai_or_rl": has_ai_or_rl,
            "has_wireless": bool(emc_lab.get("has_wireless", False)),
            "rated_patient_mass_kg": (codesign.get("inputs") or {}).get("mass_kg"),
        },
        "kinematics_rom": {
            "hip_sw_min_deg": biomech.get("hip_sw_min_deg"),
            "hip_sw_max_deg": biomech.get("hip_sw_max_deg"),
            "knee_sw_min_deg": biomech.get("knee_sw_min_deg"),
            "knee_sw_max_deg": biomech.get("knee_sw_max_deg"),
            "ankle_sw_min_deg": biomech.get("ankle_sw_min_deg"),
            "ankle_sw_max_deg": biomech.get("ankle_sw_max_deg"),
            "hip_hard_stop_margin_deg": fatigue.get("hip_hard_stop_margin_deg"),
            "knee_hard_stop_min_deg": fatigue.get("knee_hard_stop_min_deg"),
            "knee_hard_stop_margin_deg": fatigue.get("knee_hard_stop_margin_deg"),
            "ankle_hard_stop_margin_deg": fatigue.get("ankle_hard_stop_margin_deg"),
            "peak_actuator_stall_torque_nm": fatigue.get("peak_actuator_stall_torque_nm"),
            "hard_stop_torque_rating_nm": fatigue.get("hard_stop_torque_rating_nm"),
            "limb_eff_inertia_kgm2": fatigue.get("limb_eff_inertia_kgm2"),
            "omega_stop_rad_s": fatigue.get("omega_stop_rad_s"),
        },
        "biomech_interface": {
            "sustained_torque_nm": biomech.get("sustained_torque_nm"),
            "peak_torque_nm": biomech.get("peak_torque_nm"),
            "lever_arm_m": biomech.get("lever_arm_m"),
            "cuff_area_cm2": biomech.get("cuff_area_cm2"),
            "sustained_cuff_pressure_kpa": biomech.get("sustained_cuff_pressure_kpa"),
            "peak_cuff_pressure_kpa": biomech.get("peak_cuff_pressure_kpa"),
            "passive_alignment_dof": biomech.get("passive_alignment_dof", False),
            "compliant_cuff_liner": biomech.get("compliant_cuff_liner", False),
        },
        "pinch_geometry": {
            "min_exposed_moving_gap_mm": biomech.get("min_exposed_moving_gap_mm"),
            "rotating_joints_guarded": biomech.get("rotating_joints_guarded", False),
            "telescoping_pinch_covers": biomech.get("telescoping_pinch_covers", False),
        },
        "structural_fatigue": {
            "uses_3dp_thermoplastic_load_bearing": fatigue.get("uses_3dp_thermoplastic_load_bearing", struct.get("uses_3dp_thermoplastic_load_bearing", False)),
            "static_sf_at_2p5bw": fatigue.get("static_sf_at_2p5bw", struct.get("min_static_sf")),
            "fatigue_sf_1e7": fatigue.get("fatigue_sf_1e7", struct.get("min_fatigue_1e7_sf")),
            "fea_3d_completed": bool(fatigue.get("fea_3d_completed") or (struct.get("checks") or {}).get("fea_3d_completed_ok")),
            "dummy_static_2p5bw_passed": bool(fatigue.get("dummy_static_2p5bw_passed") or (struct.get("checks") or {}).get("dummy_static_2p5bw_ok")),
        },
        "iso5363_and_f48": {
            "joint_positional_error_deg": iso5363.get("joint_positional_error_deg"),
            "actuated_part_durability_cycles": iso5363.get("actuated_part_durability_cycles", cycles),
            "support_system_durability_cycles": iso5363.get("support_system_durability_cycles", cycles),
            "astm_f48_dhm_and_maintenance_complete": bool(iso5363.get("astm_f48_dhm_and_maintenance_complete", False)),
        },
        "functional_safety": {
            "max_joint_torque_nm": sto.get("max_joint_torque_nm"),
            "performance_level": sto.get("performance_level"),
            "iso13849_category": sto.get("iso13849_category"),
            "sto_channels": sto.get("sto_channels"),
            "hardware_watchdog_ms": sto.get("hardware_watchdog_ms"),
            "estop_latency_ms": sto.get("estop_latency_ms"),
            "single_fault_safe": bool(sto.get("single_fault_safe", False)),
        },
        "power_loss_and_egress": {
            "backdrivable_qdd": bool(fatigue.get("backdrivable_qdd", False)),
            "nc_holding_brake_present": bool(fatigue.get("nc_holding_brake_present", False)),
            "brake_engage_ms": fatigue.get("brake_engage_ms"),
            "damped_descent_verified": bool(fatigue.get("damped_descent_verified", False)),
            "unpowered_backdrive_torque_nm": fatigue.get("unpowered_backdrive_torque_nm"),
            "manual_egress_time_s": fatigue.get("manual_egress_time_s"),
        },
        "electrical_isolation": {
            "v_bus_max_charged_v": v_bus,
            "charging_motion_interlock": bool(safety_chain.get("charger_interlock") or emc_lab.get("charger_interlock_verified")),
            "charger_2xmopp": has_2xmopp,
            "mains_creepage_mm": emc_lab.get("mains_creepage_mm"),
            "mains_clearance_mm": emc_lab.get("mains_clearance_mm"),
            "dielectric_kvac": 4.0 if emc_lab.get("iec60601_1_dielectric_passed") else emc_lab.get("dielectric_kvac"),
            "patient_leakage_nc_ua": emc_lab.get("patient_leakage_nc_ua"),
            "patient_leakage_sfc_ua": emc_lab.get("patient_leakage_sfc_ua"),
        },
        "battery_and_enclosure": {
            "smart_bms_protections_complete": "smart bms" in str(bat.get("iec_standard", "")).lower(),
            "iec62133_2_certified": bool(bat.get("iec62133_2_certified") or emc_lab.get("iec62133_2_report")),
            "un38_3_certified": bool(bat.get("un38_3_certified") or emc_lab.get("un38_3_report")),
            "enclosure_ul94_v0": bool(elec.get("enclosure_ul94_v0") or emc_lab.get("ul94_v0_certified")),
            "wire_fuse_i2t_verified": bool(safety_chain.get("wire_fuse_i2t_verified", False)),
            "ip_rating": elec.get("ip_rating"),
        },
        "thermal_limits": {
            "skin_temp_35c_ambient_c": worst_skin,
            "battery_peak_temp_c": (pcb_thermal.get("battery_peak_temp_c") if isinstance(pcb_thermal, dict) else None),
            "thermal_sto_interlock_verified": bool(safety_chain.get("thermal_sto_interlock_verified", False)),
        },
        "acoustic": {
            "acoustic_noise_1m_dba": biomech.get("acoustic_noise_dba"),
        },
        "emc_and_rf": {
            "emc_class": emc_lab.get("emission_class"),
            "esd_contact_kv": emc_lab.get("esd_contact_kv"),
            "esd_air_kv": emc_lab.get("esd_air_kv"),
            "radiated_immunity_v_m": emc_lab.get("radiated_immunity_v_m"),
            "wireless_rf_sar_certified": bool(emc_lab.get("wireless_rf_sar_certified", False)),
        },
        "software_ai_cyber": {
            "control_jitter_p999_ms": hil.get("jitter_p999_ms"),
            "torque_rmse_pct": hil.get("torque_rmse_pct"),
            "layer0_zero_heap_deterministic": bool((hil.get("checks") or {}).get("jitter_p999_ok", False)),
            "iec62304_class": sw62304.get("safety_class"),
            "ai_weights_sha256_locked": bool(pccp.get("weights_sha256_locked", False)),
            "ood_stress_tested": bool(pccp.get("ood_validation_complete", False)),
            "sbom_generated": _sbom_component_count(sbom) > 0,
            "signed_ota": bool(cyber.get("signed_ota", False)),
        },
        "bio_usability_risk": {
            "iso10993_skin_passed": bio_ok,
            "fmea_hazard_count": len(fmea_items),
            "fmea_all_residual_acceptable": bool(fmea.get("all_acceptable", False)),
            "multimodal_situation_awareness": bool(usability.get("situation_awareness_multimodal", False)),
            "usability_summative_n": usability.get("summative_n_per_group"),
            "ifu_dexa_mas_contraindications": ifu_ok,
        },
    }
    return spec, discovered


def verify_safety_standards(spec: dict[str, Any]) -> dict[str, Any]:
    """Run all 14 quantitative safety standards checks on a designer spec dict."""
    meta = spec.get("meta") or {}
    track = str(meta.get("track", "medical_raca"))
    if track not in VALID_TRACKS:
        raise ValueError(f"Unsupported track '{track}'. Expected {VALID_TRACKS}.")
    is_medical = track == "medical_raca"
    use_setting = str(meta.get("use_setting", "hospital_rehab" if is_medical else "personal_home"))
    impairment = str(meta.get("impairment", "complete_sci" if is_medical else "non_medical_wellness"))
    is_complete_sci = impairment == "complete_sci"
    insensate = bool(meta.get("insensate_user", is_medical))
    has_ai_or_rl = bool(meta.get("has_ai_or_rl", False))
    has_wireless = bool(meta.get("has_wireless", False))
    is_home_or_care = (not is_medical) or (use_setting == "personal_home")

    checks: list[dict[str, Any]] = []

    # 1. KINEMATIC_ROM_AND_HARDSTOP
    rom = spec.get("kinematics_rom") or {}
    hip_lo, hip_hi = rom.get("hip_sw_min_deg"), rom.get("hip_sw_max_deg")
    knee_lo, knee_hi = rom.get("knee_sw_min_deg"), rom.get("knee_sw_max_deg")
    ankle_lo, ankle_hi = rom.get("ankle_sw_min_deg"), rom.get("ankle_sw_max_deg")
    hs_margins = [rom.get("hip_hard_stop_margin_deg"), rom.get("knee_hard_stop_margin_deg"), rom.get("ankle_hard_stop_margin_deg")]
    knee_hs_min = rom.get("knee_hard_stop_min_deg")
    stall_tq = rom.get("peak_actuator_stall_torque_nm")
    hs_tq = rom.get("hard_stop_torque_rating_nm")
    j_eff = rom.get("limb_eff_inertia_kgm2")
    omega_stop = rom.get("omega_stop_rad_s")

    impact_j = None
    if isinstance(j_eff, (int, float)) and isinstance(omega_stop, (int, float)):
        impact_j = round(0.5 * float(j_eff) * (float(omega_stop) ** 2), 3)
    hs_ratio = None
    if isinstance(stall_tq, (int, float)) and float(stall_tq) > 0 and isinstance(hs_tq, (int, float)):
        hs_ratio = round(float(hs_tq) / float(stall_tq), 2)

    rom_issues: list[str] = []
    if None in (hip_lo, hip_hi, knee_lo, knee_hi, ankle_lo, ankle_hi, knee_hs_min) or any(m is None for m in hs_margins):
        rom_issues.append("missing ROM or hard-stop margin values")
    else:
        if not (float(hip_lo) >= -20.0 and float(hip_hi) <= 120.0 and float(hip_lo) < float(hip_hi)):
            rom_issues.append(f"hip SW ROM [{hip_lo}, {hip_hi}] outside [-20, 120] deg")
        if not (float(knee_lo) >= 0.0 and float(knee_hi) <= 130.0 and float(knee_lo) < float(knee_hi)):
            rom_issues.append(f"knee SW ROM [{knee_lo}, {knee_hi}] violates [0, 130] deg (no hyperextension)")
        if not (float(ankle_lo) >= -35.0 and float(ankle_hi) <= 25.0 and float(ankle_lo) < float(ankle_hi)):
            rom_issues.append(f"ankle SW ROM [{ankle_lo}, {ankle_hi}] outside [-35, 25] deg")
        if float(knee_hs_min) < -3.0:
            rom_issues.append(f"knee hard stop min {knee_hs_min} deg < -3.0 deg (hyperextension hazard)")
        for label, m in zip(("hip", "knee", "ankle"), hs_margins):
            if not (2.0 <= float(m) <= 8.0):
                rom_issues.append(f"{label} hard-stop margin {m} deg outside [2.0, 8.0] deg")
    if hs_ratio is None or hs_ratio < 2.0:
        rom_issues.append(f"hard-stop torque ratio {hs_ratio}x < 2.0x actuator stall")
    if impact_j is None or impact_j > 2.5:
        rom_issues.append(f"hard-stop impact energy {impact_j} J > 2.5 J")

    checks.append(_check(
        "KINEMATIC_ROM_AND_HARDSTOP",
        "Kinematics & ROM",
        "IEC 80601-2-78 / ISO 13482",
        "PASS" if not rom_issues else "FAIL",
        "CRITICAL",
        {"hard_stop_torque_ratio_x": hs_ratio, "hard_stop_impact_energy_j": impact_j, "knee_sw_min_deg": knee_lo, "knee_hard_stop_min_deg": knee_hs_min},
        "ROM walls, hard-stop margins (2–8 deg), torque ratio (>= 2.0x), and impact energy (<= 2.5 J) compliant." if not rom_issues else "; ".join(rom_issues),
        "None." if not rom_issues else "Kinematic ROM or mechanical hard-stop energy/torque limit violated.",
        [] if not rom_issues else [
            "Clamp SW ROM walls to hip [-20, 120], knee [0, 130], ankle [-35, 25] deg (zero knee hyperextension).",
            "Place mechanical hard stops 2–8 deg beyond SW limits with knee hard stop >= -3.0 deg, rated >= 2.0x stall torque.",
            "Enforce velocity damping near ROM boundaries so impact kinetic energy E = 0.5*J*omega^2 <= 2.5 J.",
        ],
    ))

    # 2. BIOMECH_CUFF_PRESSURE_AND_SHEAR
    bio_if = spec.get("biomech_interface") or {}
    sus_calc = _compute_cuff_pressure_from_torque(bio_if.get("sustained_torque_nm"), bio_if.get("lever_arm_m"), bio_if.get("cuff_area_cm2"))
    pk_calc = _compute_cuff_pressure_from_torque(bio_if.get("peak_torque_nm"), bio_if.get("lever_arm_m"), bio_if.get("cuff_area_cm2"))
    sus_kpa = bio_if.get("sustained_cuff_pressure_kpa")
    if sus_kpa is None and sus_calc is not None:
        sus_kpa = sus_calc["pressure_kpa"]
    pk_kpa = bio_if.get("peak_cuff_pressure_kpa")
    if pk_kpa is None and pk_calc is not None:
        pk_kpa = pk_calc["pressure_kpa"]
    align_ok = bool(bio_if.get("passive_alignment_dof") or bio_if.get("compliant_cuff_liner"))

    sus_mmhg = round(float(sus_kpa) * KPA_TO_MMHG, 2) if isinstance(sus_kpa, (int, float)) else None
    pk_mmhg = round(float(pk_kpa) * KPA_TO_MMHG, 2) if isinstance(pk_kpa, (int, float)) else None
    sus_fail_lim = 6.0 if (is_medical or insensate) else 10.0
    pk_pass_lim = 25.0 if (is_medical or insensate) else 40.0
    pk_fail_lim = 50.0 if (is_medical or insensate) else 60.0

    cuff_status = "PASS"
    cuff_notes: list[str] = []
    if not isinstance(sus_kpa, (int, float)) or not isinstance(pk_kpa, (int, float)):
        cuff_status = "FAIL"
        cuff_notes.append("missing cuff pressure or torque/lever/area inputs")
    else:
        if float(sus_kpa) > sus_fail_lim:
            cuff_status = "FAIL"
            cuff_notes.append(f"sustained {sus_kpa:.2f} kPa ({sus_mmhg:.1f} mmHg) > {sus_fail_lim:.1f} kPa FAIL")
        elif float(sus_kpa) > CAPILLARY_CLOSING_KPA:
            cuff_status = "PARTIAL"
            cuff_notes.append(f"sustained {sus_kpa:.2f} kPa ({sus_mmhg:.1f} mmHg) > 4.27 kPa (32 mmHg capillary closing)")
        if float(pk_kpa) > pk_fail_lim:
            cuff_status = "FAIL"
            cuff_notes.append(f"peak {pk_kpa:.2f} kPa ({pk_mmhg:.1f} mmHg) > {pk_fail_lim:.1f} kPa FAIL")
        elif float(pk_kpa) > pk_pass_lim and cuff_status != "FAIL":
            cuff_status = "PARTIAL"
            cuff_notes.append(f"peak {pk_kpa:.2f} kPa ({pk_mmhg:.1f} mmHg) > {pk_pass_lim:.1f} kPa target")
    if not align_ok:
        if cuff_status == "PASS":
            cuff_status = "PARTIAL"
        cuff_notes.append("missing passive alignment DOF or compliant cuff liner for shear mitigation")

    checks.append(_check(
        "BIOMECH_CUFF_PRESSURE_AND_SHEAR",
        "Biomechanics & Interface",
        "IEC 80601-2-78 / ISO 14971 / 32 mmHg Capillary Limit",
        cuff_status,
        "CRITICAL" if (is_medical or insensate) else "MAJOR",
        {
            "sustained_kpa": round(float(sus_kpa), 2) if isinstance(sus_kpa, (int, float)) else None,
            "sustained_mmhg": sus_mmhg,
            "peak_kpa": round(float(pk_kpa), 2) if isinstance(pk_kpa, (int, float)) else None,
            "peak_mmhg": pk_mmhg,
            "sustained_calc": sus_calc,
            "peak_calc": pk_calc,
            "shear_mitigation_ok": align_ok,
        },
        f"sustained={sus_kpa} kPa ({sus_mmhg} mmHg), peak={pk_kpa} kPa ({pk_mmhg} mmHg), shear_mitigation={align_ok}." if not cuff_notes else "; ".join(cuff_notes),
        "None." if cuff_status == "PASS" else "Sustained or peak interface pressure/shear may cause tissue ischemia or pressure ulcers.",
        [] if cuff_status == "PASS" else [
            "Enlarge contoured cuff contact area or increase lever arm so sustained interface pressure <= 4.27 kPa (32 mmHg).",
            f"Keep peak transient pressure <= {pk_pass_lim:.0f} kPa and add passive alignment DOF plus medical silicone/foam shear liners.",
        ],
    ))

    # 3. PINCH_CRUSH_AND_SHEAR_GEOMETRY
    pg = spec.get("pinch_geometry") or {}
    gap_mm = pg.get("min_exposed_moving_gap_mm")
    rot_guard = bool(pg.get("rotating_joints_guarded", False))
    tele_guard = bool(pg.get("telescoping_pinch_covers", False))
    gap_ok = isinstance(gap_mm, (int, float)) and (float(gap_mm) < 4.0 or float(gap_mm) >= 25.0)
    pinch_ok = gap_ok and rot_guard and tele_guard
    pinch_issues: list[str] = []
    if not isinstance(gap_mm, (int, float)):
        pinch_issues.append("missing min_exposed_moving_gap_mm")
    elif 4.0 <= float(gap_mm) < 25.0:
        pinch_issues.append(f"exposed moving gap {gap_mm} mm is inside ISO 13854 finger-crush zone [4.0, 25.0) mm")
    if not rot_guard:
        pinch_issues.append("rotating_joints_guarded=False")
    if not tele_guard:
        pinch_issues.append("telescoping_pinch_covers=False")

    checks.append(_check(
        "PINCH_CRUSH_AND_SHEAR_GEOMETRY",
        "Mechanical Guarding",
        "ISO 13854 / IEC 80601-2-78 / ISO 13482",
        "PASS" if pinch_ok else "FAIL",
        "CRITICAL",
        {"min_exposed_moving_gap_mm": gap_mm, "gap_safe_iso13854": gap_ok, "rotating_joints_guarded": rot_guard, "telescoping_pinch_covers": tele_guard},
        f"gap={gap_mm} mm, rotating_guarded={rot_guard}, telescoping_covers={tele_guard}." if pinch_ok else "; ".join(pinch_issues),
        "None." if pinch_ok else "Finger/skin pinch, shear, or crush hazard exposed near moving joints/rails.",
        [] if pinch_ok else [
            "Close exposed moving gaps to < 4.0 mm OR open clearances to >= 25.0 mm per ISO 13854.",
            "Install continuous shrouds over rotating joints/gears and telescoping rail pinch guards.",
        ],
    ))

    # 4. STRUCTURAL_FATIGUE_AND_ANTI_3DP
    sf_blk = spec.get("structural_fatigue") or {}
    uses_3dp = bool(sf_blk.get("uses_3dp_thermoplastic_load_bearing", False))
    sf_stat = sf_blk.get("static_sf_at_2p5bw")
    sf_fat = sf_blk.get("fatigue_sf_1e7")
    fea_ok = bool(sf_blk.get("fea_3d_completed", False))
    dummy_ok = bool(sf_blk.get("dummy_static_2p5bw_passed", False))
    struct_issues: list[str] = []
    if uses_3dp:
        struct_issues.append("3D-printed thermoplastic used in primary load-bearing path (banned)")
    if not isinstance(sf_stat, (int, float)) or float(sf_stat) < 2.5:
        struct_issues.append(f"static SF {sf_stat} < 2.5 at 2.5xBW")
    if not isinstance(sf_fat, (int, float)) or float(sf_fat) < 1.5:
        struct_issues.append(f"fatigue 10^7 SF {sf_fat} < 1.5")
    if not fea_ok:
        struct_issues.append("3D FEA incomplete")
    if not dummy_ok:
        struct_issues.append("2.5xBW dummy static bench test not passed")

    checks.append(_check(
        "STRUCTURAL_FATIGUE_AND_ANTI_3DP",
        "Structural Integrity",
        "IEC 80601-2-78 / ISO 5363:2024 / ISO 13482",
        "PASS" if not struct_issues else "FAIL",
        "CRITICAL",
        {"uses_3dp_load_bearing": uses_3dp, "static_sf_at_2p5bw": sf_stat, "fatigue_sf_1e7": sf_fat, "fea_3d_completed": fea_ok, "dummy_static_2p5bw_passed": dummy_ok},
        "Metallic/composite load path, SF_static >= 2.5, SF_fatigue >= 1.5, 3D FEA & dummy test PASS." if not struct_issues else "; ".join(struct_issues),
        "None." if not struct_issues else "Structural fracture or fatigue failure risk in load-bearing elements.",
        [] if not struct_issues else [
            "Replace any FDM/PLA/PETG/ABS load-bearing members with CNC 7075-T6 / Ti-6Al-4V / certified CF layup.",
            "Achieve static SF >= 2.5 (2.5xBW) and notched 10^7-cycle fatigue SF >= 1.5; complete 3D FEA and physical dummy proof test.",
        ],
    ))

    # 5. ISO5363_WALKING_RACA_TEST_METHODS
    t5363 = spec.get("iso5363_and_f48") or {}
    pos_err = t5363.get("joint_positional_error_deg")
    act_cyc = t5363.get("actuated_part_durability_cycles")
    sup_cyc = t5363.get("support_system_durability_cycles")
    f48_ok = bool(t5363.get("astm_f48_dhm_and_maintenance_complete", False))
    pos_lim = 2.0 if is_medical else 3.0
    cyc_lim = 1_000_000 if is_medical else 500_000
    t_issues: list[str] = []
    if not isinstance(pos_err, (int, float)) or float(pos_err) > pos_lim:
        t_issues.append(f"joint positional error {pos_err} deg > {pos_lim:.1f} deg")
    if not isinstance(act_cyc, (int, float)) or int(act_cyc) < cyc_lim:
        t_issues.append(f"actuated durability {act_cyc} < {cyc_lim:,} cycles")
    if not isinstance(sup_cyc, (int, float)) or int(sup_cyc) < cyc_lim:
        t_issues.append(f"support durability {sup_cyc} < {cyc_lim:,} cycles")
    if not is_medical and not f48_ok:
        t_issues.append("ASTM F48 DHM (F3771) / maintenance checklist incomplete")

    checks.append(_check(
        "ISO5363_WALKING_RACA_TEST_METHODS",
        "Durability & Accuracy Tests",
        "ISO 5363:2024" if is_medical else "ISO 13482 / ASTM F48 (F3323/F3427/F3517/F3771)",
        "PASS" if not t_issues else "FAIL",
        "MAJOR",
        {"joint_positional_error_deg": pos_err, "actuated_durability_cycles": act_cyc, "support_durability_cycles": sup_cyc, "astm_f48_complete": f48_ok},
        f"pos_err={pos_err} deg, actuated={act_cyc} cyc, support={sup_cyc} cyc." if not t_issues else "; ".join(t_issues),
        "None." if not t_issues else "Missing standardized walking exoskeleton accuracy or cyclic durability evidence.",
        [] if not t_issues else [
            f"Verify joint tracking accuracy <= {pos_lim:.1f} deg and complete >= {cyc_lim:,}-cycle durability tests on both actuated joints and support frames/straps.",
            *([] if is_medical else ["Complete ASTM F48 digital human modeling (F3771) and maintenance/inspection documentation."]),
        ],
    ))

    # 6. FUNCTIONAL_SAFETY_STO_AND_ESTOP
    fs = spec.get("functional_safety") or {}
    max_tq = fs.get("max_joint_torque_nm")
    high_tq = is_medical or (isinstance(max_tq, (int, float)) and float(max_tq) >= 40.0)
    req_pl = "d" if high_tq else "c"
    req_cat = 3 if high_tq else 2
    req_sto = 2 if high_tq else 1
    pl_tok = str(fs.get("performance_level") or "none").strip().lower().replace("pl", "").strip()
    cat_val = int(fs.get("iso13849_category") or 0)
    sto_ch = int(fs.get("sto_channels") or 0)
    wd_ms = fs.get("hardware_watchdog_ms")
    estop_ms = fs.get("estop_latency_ms")
    sfc_ok = bool(fs.get("single_fault_safe", False))

    fs_issues: list[str] = []
    if PL_RANK.get(pl_tok, 0) < PL_RANK[req_pl]:
        fs_issues.append(f"PL '{pl_tok}' < required PL '{req_pl}'")
    if cat_val < req_cat:
        fs_issues.append(f"ISO 13849 Cat. {cat_val} < required Cat. {req_cat}")
    if sto_ch < req_sto:
        fs_issues.append(f"STO channels {sto_ch} < required {req_sto}")
    if not isinstance(wd_ms, (int, float)) or float(wd_ms) > 10.0:
        fs_issues.append(f"hardware watchdog {wd_ms} ms > 10.0 ms")
    if not isinstance(estop_ms, (int, float)) or float(estop_ms) >= 50.0:
        fs_issues.append(f"E-Stop latency {estop_ms} ms >= 50.0 ms")
    if not sfc_ok:
        fs_issues.append("single_fault_safe=False")

    checks.append(_check(
        "FUNCTIONAL_SAFETY_STO_AND_ESTOP",
        "Functional Safety (SRP/CS)",
        "ISO 13849-1:2023 / IEC 61800-5-2",
        "PASS" if not fs_issues else "FAIL",
        "CRITICAL",
        {"required_pl": f"PL {req_pl}", "actual_pl": f"PL {pl_tok}", "category": cat_val, "sto_channels": sto_ch, "watchdog_ms": wd_ms, "estop_latency_ms": estop_ms},
        f"PL {pl_tok} / Cat. {cat_val}, {sto_ch}-ch STO, watchdog={wd_ms} ms, E-Stop={estop_ms} ms." if not fs_issues else "; ".join(fs_issues),
        "None." if not fs_issues else "Control safety-related parts do not meet required ISO 13849-1 Performance Level or STO latency.",
        [] if not fs_issues else [
            f"Upgrade SRP/CS architecture to ISO 13849-1 PL {req_pl} / Cat. {req_cat} with {req_sto}-channel independent hardware STO.",
            "Add external window watchdog (<= 10 ms) cutting gate-driver supply independently of MCU firmware; keep E-Stop latency < 50 ms.",
        ],
    ))

    # 7. POWER_LOSS_FAILSAFE_AND_EGRESS
    pl_eg = spec.get("power_loss_and_egress") or {}
    qdd = bool(pl_eg.get("backdrivable_qdd", False))
    nc_brake = bool(pl_eg.get("nc_holding_brake_present", False))
    brk_ms = pl_eg.get("brake_engage_ms")
    damp_ok = bool(pl_eg.get("damped_descent_verified", False))
    bd_tq = pl_eg.get("unpowered_backdrive_torque_nm")
    egress_s = pl_eg.get("manual_egress_time_s")
    egress_lim = 30.0 if (is_complete_sci or not qdd or use_setting == "hospital_rehab") else 60.0

    eg_issues: list[str] = []
    if is_complete_sci or not qdd:
        if not nc_brake:
            eg_issues.append("missing normally-closed (NC) holding brake for power-loss protection")
        if not isinstance(brk_ms, (int, float)) or float(brk_ms) >= 50.0:
            eg_issues.append(f"brake engage time {brk_ms} ms >= 50.0 ms")
        if not damp_ok:
            eg_issues.append("damped descent fallback not verified")
    else:
        if not ((isinstance(bd_tq, (int, float)) and float(bd_tq) <= 0.5) or (nc_brake and damp_ok)):
            eg_issues.append(f"unpowered backdrive torque {bd_tq} Nm > 0.5 Nm without NC brake")
    if not isinstance(egress_s, (int, float)) or float(egress_s) > egress_lim:
        eg_issues.append(f"manual egress time {egress_s} s > {egress_lim:.0f} s")

    checks.append(_check(
        "POWER_LOSS_FAILSAFE_AND_EGRESS",
        "Fail-Safe & Emergency Egress",
        "IEC 80601-2-78 / ISO 13482",
        "PASS" if not eg_issues else "FAIL",
        "CRITICAL",
        {"backdrivable_qdd": qdd, "nc_holding_brake": nc_brake, "brake_engage_ms": brk_ms, "unpowered_backdrive_nm": bd_tq, "manual_egress_s": egress_s, "egress_limit_s": egress_lim},
        f"Power-loss safe state and manual egress={egress_s} s (<= {egress_lim:.0f} s) verified." if not eg_issues else "; ".join(eg_issues),
        "None." if not eg_issues else "Inadequate power-loss collapse protection or excessive emergency doffing time.",
        [] if not eg_issues else [
            "Add NC electromagnetic holding brake (< 50 ms engage) + damped descent for complete-SCI or non-backdrivable actuators.",
            f"Redesign quick-release buckles for tool-free manual egress <= {egress_lim:.0f} s (unpowered).",
        ],
    ))

    # 8. ELECTRICAL_SELV_ISOLATION_LEAKAGE
    el = spec.get("electrical_isolation") or {}
    v_bus = el.get("v_bus_max_charged_v")
    interlock = bool(el.get("charging_motion_interlock", False))
    mopp = bool(el.get("charger_2xmopp", False))
    creep = el.get("mains_creepage_mm")
    clear = el.get("mains_clearance_mm")
    diel = el.get("dielectric_kvac")
    l_nc = el.get("patient_leakage_nc_ua")
    l_sfc = el.get("patient_leakage_sfc_ua")
    el_issues: list[str] = []
    if not isinstance(v_bus, (int, float)) or float(v_bus) >= 60.0:
        el_issues.append(f"DC bus max charged voltage {v_bus} V >= 60.0 V SELV")
    if not interlock:
        el_issues.append("missing hardware charging motion-disable interlock")
    if is_medical:
        if not mopp:
            el_issues.append("missing 2xMOPP medical charger isolation")
        if not isinstance(creep, (int, float)) or float(creep) < 8.0:
            el_issues.append(f"mains creepage {creep} mm < 8.0 mm")
        if not isinstance(clear, (int, float)) or float(clear) < 5.0:
            el_issues.append(f"mains clearance {clear} mm < 5.0 mm")
        if not isinstance(diel, (int, float)) or float(diel) < 4.0:
            el_issues.append(f"dielectric test {diel} kVAC < 4.0 kVAC")
        if not isinstance(l_nc, (int, float)) or float(l_nc) >= 100.0:
            el_issues.append(f"patient leakage NC {l_nc} uA >= 100 uA")
        if not isinstance(l_sfc, (int, float)) or float(l_sfc) >= 500.0:
            el_issues.append(f"patient leakage SFC {l_sfc} uA >= 500 uA")
    else:
        if not isinstance(l_sfc, (int, float)) or float(l_sfc) >= 500.0:
            el_issues.append(f"touch/leakage current {l_sfc} uA >= 500 uA (IEC 62368-1)")

    checks.append(_check(
        "ELECTRICAL_SELV_ISOLATION_LEAKAGE",
        "Electrical Safety",
        "IEC 60601-1 Ed 3.2" if is_medical else "IEC 62368-1 / ISO 13482",
        "PASS" if not el_issues else "FAIL",
        "CRITICAL",
        {"v_bus_max_charged_v": v_bus, "charging_interlock": interlock, "charger_2xmopp": mopp, "patient_leakage_nc_ua": l_nc, "patient_leakage_sfc_ua": l_sfc},
        f"v_bus={v_bus} V SELV, interlock=True, leakage OK." if not el_issues else "; ".join(el_issues),
        "None." if not el_issues else "Electrical shock, SELV, creepage/clearance, or leakage current requirement violated.",
        [] if not el_issues else [
            "Keep internal battery DC bus < 60 V DC SELV when fully charged and enforce hardware motion interlock while plugged in.",
            "Use certified 2xMOPP external charger (>= 8 mm creepage, >= 5 mm clearance, 4 kVAC) keeping leakage < 100 uA NC / < 500 uA SFC."
            if is_medical else "Use reinforced-isolation IEC 62368-1 charger and keep leakage current < 500 uA.",
        ],
    ))

    # 9. BATTERY_FIRE_AND_INGRESS
    bat = spec.get("battery_and_enclosure") or {}
    ip_str = str(bat.get("ip_rating") or "")
    ip_num = _parse_ip_code(ip_str)
    req_ip = 54 if is_home_or_care else 42
    bat_issues: list[str] = []
    for key, label in (
        ("smart_bms_protections_complete", "Smart BMS protections (OV/UV/OC/OT/balance)"),
        ("iec62133_2_certified", "IEC 62133-2 battery certificate"),
        ("un38_3_certified", "UN 38.3 transport test"),
        ("enclosure_ul94_v0", "UL 94 V-0 flame-retardant enclosure"),
        ("wire_fuse_i2t_verified", "AWG wire & fuse I^2t protection"),
    ):
        if not bool(bat.get(key, False)):
            bat_issues.append(f"missing {label}")
    if ip_num < req_ip:
        bat_issues.append(f"IP rating '{ip_str or 'none'}' below required IP{req_ip}")

    checks.append(_check(
        "BATTERY_FIRE_AND_INGRESS",
        "Battery, Fire & Ingress",
        "IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529",
        "PASS" if not bat_issues else "FAIL",
        "CRITICAL",
        {"ip_rating": ip_str, "required_ip": f"IP{req_ip}", "iec62133_2": bool(bat.get("iec62133_2_certified")), "ul94_v0": bool(bat.get("enclosure_ul94_v0"))},
        f"IEC 62133-2, UN 38.3, UL 94 V-0, wire/fuse I^2t, and {ip_str} (>= IP{req_ip}) verified." if not bat_issues else "; ".join(bat_issues),
        "None." if not bat_issues else "Battery thermal runaway, cable fire, or sweat/liquid ingress risk unmitigated.",
        [] if not bat_issues else [
            "Obtain IEC 62133-2 + UN 38.3 pack certification with Smart BMS and verify wire/fuse I^2t coordination.",
            f"Specify UL 94 V-0 enclosures sealed to at least IP{req_ip}.",
        ],
    ))

    # 10. THERMAL_SKIN_AND_BATTERY_LIMITS
    th = spec.get("thermal_limits") or {}
    t_skin = th.get("skin_temp_35c_ambient_c")
    t_bat = th.get("battery_peak_temp_c")
    t_sto = bool(th.get("thermal_sto_interlock_verified", False))
    th_status = "PASS"
    th_notes: list[str] = []
    if not isinstance(t_skin, (int, float)):
        th_status = "FAIL"
        th_notes.append("missing skin_temp_35c_ambient_c")
    elif float(t_skin) > 43.0:
        th_status = "FAIL"
        th_notes.append(f"skin temp {t_skin:.1f} C > 43.0 C Table 24 hard limit")
    elif float(t_skin) > 41.0:
        th_status = "PARTIAL"
        th_notes.append(f"skin temp {t_skin:.1f} C in 41.0–43.0 C warning band")
    if not isinstance(t_bat, (int, float)):
        th_status = "FAIL"
        th_notes.append("missing battery_peak_temp_c")
    elif float(t_bat) > 60.0:
        th_status = "FAIL"
        th_notes.append(f"battery temp {t_bat:.1f} C > 60.0 C IEC 62133-2 limit")
    elif float(t_bat) > 55.0 and th_status != "FAIL":
        th_status = "PARTIAL"
        th_notes.append(f"battery temp {t_bat:.1f} C in 55.0–60.0 C warning band")
    if not t_sto:
        th_status = "FAIL"
        th_notes.append("thermal_sto_interlock_verified=False")

    checks.append(_check(
        "THERMAL_SKIN_AND_BATTERY_LIMITS",
        "Thermal Safety",
        "IEC 60601-1 Cl. 11.1 Table 24 / IEC 62133-2",
        th_status,
        "CRITICAL",
        {"skin_temp_35c_ambient_c": t_skin, "battery_peak_temp_c": t_bat, "thermal_sto_interlock": t_sto},
        f"skin={t_skin} C (<= 41.0 C), battery={t_bat} C (<= 55.0 C), thermal STO=True." if th_status == "PASS" else "; ".join(th_notes),
        "None." if th_status == "PASS" else "Applied-part burn or battery over-temperature hazard.",
        [] if th_status == "PASS" else [
            "Derate actuator current or add thermal spreaders/air gap to hold applied-part surface <= 41.0 C at 35 C ambient.",
            "Enforce dual NTC/TMP117 ALERT -> STO thermal interlock and keep battery cells <= 55.0 C (hard limit 60.0 C).",
        ],
    ))

    # 11. ACOUSTIC_NOISE_EMISSION
    ac = spec.get("acoustic") or {}
    dba = ac.get("acoustic_noise_1m_dba")
    if not isinstance(dba, (int, float)):
        ac_status, ac_obs = "PARTIAL", "acoustic_noise_1m_dba not provided (target <= 65 dB(A) at 1 m)."
    elif float(dba) <= 65.0:
        ac_status, ac_obs = "PASS", f"Acoustic noise at 1 m = {dba:.1f} dB(A) (<= 65.0 dB(A))."
    elif float(dba) <= 80.0:
        ac_status, ac_obs = "PARTIAL", f"Acoustic noise at 1 m = {dba:.1f} dB(A) (65–80 dB(A) auditory fatigue band)."
    else:
        ac_status, ac_obs = "FAIL", f"Acoustic noise at 1 m = {dba:.1f} dB(A) (> 80.0 dB(A) hazard)."

    checks.append(_check(
        "ACOUSTIC_NOISE_EMISSION",
        "Acoustic Safety",
        "IEC 60601-1 Cl. 9.6.2 / ISO 11201",
        ac_status,
        "MAJOR" if ac_status == "FAIL" else "MINOR",
        {"acoustic_noise_1m_dba": dba},
        ac_obs,
        "None." if ac_status == "PASS" else "Gearbox/PWM noise exceeds comfortable clinical/daily emission target.",
        [] if ac_status == "PASS" else [
            "Measure A-weighted sound pressure per ISO 11201 at 1 m; raise PWM above audible band (> 20 kHz) or add acoustic enclosure damping to reach <= 65 dB(A).",
        ],
    ))

    # 12. EMC_AND_RF_WIRELESS_COMPLIANCE
    emc = spec.get("emc_and_rf") or {}
    emc_cls = str(emc.get("emc_class") or "").strip().upper()
    req_cls_ok = (emc_cls == "CLASS B") if is_home_or_care else (emc_cls in ("CLASS A", "CLASS B"))
    esd_c = emc.get("esd_contact_kv")
    esd_a = emc.get("esd_air_kv")
    rf_im = emc.get("radiated_immunity_v_m")
    req_rf = 10.0 if is_home_or_care else 3.0
    rf_cert = bool(emc.get("wireless_rf_sar_certified", False))

    emc_issues: list[str] = []
    if not req_cls_ok:
        emc_issues.append(f"emission class '{emc_cls or 'missing'}' (need {'Class B' if is_home_or_care else 'Class A/B'})")
    if not isinstance(esd_c, (int, float)) or float(esd_c) < 8.0:
        emc_issues.append(f"ESD contact {esd_c} kV < 8 kV")
    if not isinstance(esd_a, (int, float)) or float(esd_a) < 15.0:
        emc_issues.append(f"ESD air {esd_a} kV < 15 kV")
    if not isinstance(rf_im, (int, float)) or float(rf_im) < req_rf:
        emc_issues.append(f"radiated immunity {rf_im} V/m < {req_rf:.0f} V/m")
    if has_wireless and not rf_cert:
        emc_issues.append("wireless RF/SAR certification missing (KC/FCC/CE RED)")

    checks.append(_check(
        "EMC_AND_RF_WIRELESS_COMPLIANCE",
        "EMC & RF Wireless",
        "IEC 60601-1-2 Ed 4.1 / KC / FCC / CE RED",
        "PASS" if not emc_issues else "FAIL",
        "CRITICAL",
        {"emc_class": emc_cls, "required_class": "Class B" if is_home_or_care else "Class A/B", "esd_contact_kv": esd_c, "esd_air_kv": esd_a, "radiated_immunity_v_m": rf_im, "wireless_rf_sar_certified": rf_cert},
        f"EMC {emc_cls}, ESD {esd_c}/{esd_a} kV, RF immunity {rf_im} V/m OK." if not emc_issues else "; ".join(emc_issues),
        "None." if not emc_issues else "EMC emissions/immunity or wireless RF/SAR certification incomplete.",
        [] if not emc_issues else [
            f"Pass CISPR 11 {'Class B' if is_home_or_care else 'Class A'} emissions, ESD +/-8/15 kV, and {req_rf:.0f} V/m radiated immunity.",
            *(["Complete KC (KS X 3126) / FCC 15.247 / CE RED wireless & SAR compliance testing."] if has_wireless else []),
        ],
    ))

    # 13. REALTIME_SW_AI_AND_CYBERSECURITY
    sw = spec.get("software_ai_cyber") or {}
    jitter = sw.get("control_jitter_p999_ms")
    rmse = sw.get("torque_rmse_pct")
    zero_heap = bool(sw.get("layer0_zero_heap_deterministic", False))
    sw_cls = str(sw.get("iec62304_class") or "").strip().upper()
    ai_lock = bool(sw.get("ai_weights_sha256_locked", False))
    ood_ok = bool(sw.get("ood_stress_tested", False))
    sbom_ok = bool(sw.get("sbom_generated", False))
    ota_ok = bool(sw.get("signed_ota", False))

    sw_issues: list[str] = []
    if not isinstance(jitter, (int, float)) or float(jitter) >= 0.5:
        sw_issues.append(f"control jitter p99.9 {jitter} ms >= 0.5 ms")
    if not isinstance(rmse, (int, float)) or float(rmse) >= 5.0:
        sw_issues.append(f"torque RMSE {rmse}% >= 5.0%")
    if not zero_heap:
        sw_issues.append("Layer-0 loop not verified zero-heap deterministic")
    if is_medical:
        if is_complete_sci and sw_cls != "CLASS C":
            sw_issues.append(f"IEC 62304 class '{sw_cls or 'missing'}' (complete_sci requires Class C)")
        elif not is_complete_sci and sw_cls not in ("CLASS B", "CLASS C"):
            sw_issues.append(f"IEC 62304 class '{sw_cls or 'missing'}' (medical requires Class B or C)")
    if has_ai_or_rl and (not ai_lock or not ood_ok):
        sw_issues.append("AI/RL weights not SHA-256 locked or OOD stress tests incomplete")
    if (is_medical or has_wireless) and (not sbom_ok or not ota_ok):
        sw_issues.append("SBOM (CycloneDX/SPDX) or signed OTA missing (FDA 524B / IEC 81001-5-1)")

    checks.append(_check(
        "REALTIME_SW_AI_AND_CYBERSECURITY",
        "Software, AI & Cybersecurity",
        "IEC 62304 / FDA 524B / IEC 81001-5-1",
        "PASS" if not sw_issues else "FAIL",
        "CRITICAL",
        {"jitter_p999_ms": jitter, "torque_rmse_pct": rmse, "iec62304_class": sw_cls, "ai_locked": ai_lock, "sbom_generated": sbom_ok, "signed_ota": ota_ok},
        f"RT jitter={jitter} ms, RMSE={rmse}%, zero-heap, {sw_cls or 'N/A'}, cyber/AI OK." if not sw_issues else "; ".join(sw_issues),
        "None." if not sw_issues else "Real-time determinism, IEC 62304 class, AI freeze, or cybersecurity SBOM/OTA gap.",
        [] if not sw_issues else [
            "Enforce zero-heap Layer-0 control loop (< 0.5 ms p99.9 jitter, < 5% torque RMSE).",
            *(["Upgrade software lifecycle dossier to IEC 62304 Class C (complete_sci) / Class B+ (rehab)."] if is_medical else []),
            *(["Freeze AI/RL weights with SHA-256 checksums and complete OOD validation."] if has_ai_or_rl else []),
            *(["Generate CycloneDX 1.5/SPDX SBOM and enforce signed OTA updates (FDA 524B / IEC 81001-5-1)."] if (is_medical or has_wireless) else []),
        ],
    ))

    # 14. BIOCOMPATIBILITY_USABILITY_AND_RISK_FILE
    bu = spec.get("bio_usability_risk") or {}
    bio_ok = bool(bu.get("iso10993_skin_passed", False))
    n_haz = int(bu.get("fmea_hazard_count") or 0)
    req_haz = 12 if is_medical else 8
    fmea_ok = bool(bu.get("fmea_all_residual_acceptable", False)) and n_haz >= req_haz
    sa_ok = bool(bu.get("multimodal_situation_awareness", False))
    u_n = int(bu.get("usability_summative_n") or 0)
    ifu_ok = bool(bu.get("ifu_dexa_mas_contraindications", False))

    bu_status = "PASS"
    bu_notes: list[str] = []
    if not bio_ok:
        if is_medical:
            bu_status = "FAIL"
            bu_notes.append("ISO 10993-5/-10/-23 intact-skin biocompatibility missing")
        else:
            bu_status = "PARTIAL"
            bu_notes.append("ISO 10993 skin-contact check recommended for personal-care cuffs")
    if not fmea_ok:
        bu_status = "FAIL"
        bu_notes.append(f"FMEA hazards={n_haz} (need >= {req_haz}) or residual risks unmitigated")
    if not sa_ok:
        bu_status = "FAIL"
        bu_notes.append("multimodal situation awareness (visual+audio+haptic) missing")
    if is_medical:
        if u_n < 15:
            bu_status = "FAIL"
            bu_notes.append(f"summative usability n={u_n} < 15 per user group (IEC 62366-1)")
        if not ifu_ok:
            bu_status = "FAIL"
            bu_notes.append("IFU missing DEXA BMD / MAS spasticity contraindications & UDI")

    checks.append(_check(
        "BIOCOMPATIBILITY_USABILITY_AND_RISK_FILE",
        "Biocompatibility, Risk & Usability",
        "ISO 10993 / ISO 14971:2019 / IEC 62366-1 / AMD1:2024",
        bu_status,
        "CRITICAL" if is_medical else "MAJOR",
        {"iso10993_skin_passed": bio_ok, "fmea_hazard_count": n_haz, "required_hazards": req_haz, "summative_usability_n": u_n, "ifu_ok": ifu_ok},
        "Biocompatibility, ISO 14971 FMEA, multimodal awareness, usability & IFU OK." if bu_status == "PASS" else "; ".join(bu_notes),
        "None." if bu_status == "PASS" else "Incomplete biological evaluation, hazard register, usability study, or IFU contraindications.",
        [] if bu_status == "PASS" else [
            "Complete ISO 10993-5/-10/-23 for all skin-contacting cuffs, straps, and adhesives.",
            f"Document >= {req_haz} exoskeleton hazards in ISO 14971 RMF with verified residual risk controls.",
            "Implement multimodal mode/fault cues; for medical track finish IEC 62366-1 summative test (n >= 15/group) and controlled IFU (DEXA BMD, MAS, UDI).",
        ],
    ))

    pass_c = sum(1 for c in checks if c["status"] == "PASS")
    part_c = sum(1 for c in checks if c["status"] == "PARTIAL")
    fail_c = sum(1 for c in checks if c["status"] == "FAIL")
    score_pct = round(100.0 * sum(STATUS_SCORE[c["status"]] for c in checks) / len(checks), 1)
    open_items = [c for c in checks if c["status"] != "PASS"]
    open_items.sort(key=lambda c: (SEVERITY_RANK[c["severity"]], 0 if c["status"] == "FAIL" else 1, c["check_id"]))
    crit_open = sum(1 for c in open_items if c["severity"] == "CRITICAL")
    maj_open = sum(1 for c in open_items if c["severity"] == "MAJOR")
    min_open = sum(1 for c in open_items if c["severity"] == "MINOR")

    return {
        "schema": "gait_robot_safety_standards_verification_v1",
        "disclaimer": DISCLAIMER,
        "robot_name": str(meta.get("robot_name", "unnamed-gait-robot")),
        "track": track,
        "use_setting": use_setting,
        "summary": {
            "total_checks": len(checks),
            "pass_count": pass_c,
            "partial_count": part_c,
            "fail_count": fail_c,
            "compliance_score_pct": score_pct,
            "open_critical": crit_open,
            "open_major": maj_open,
            "open_minor": min_open,
            "compliant_for_pre_submission": (fail_c == 0 and crit_open == 0 and maj_open == 0),
        },
        "checks": checks,
        "prioritized_remediations": [
            {
                "priority_rank": idx + 1,
                "check_id": c["check_id"],
                "severity": c["severity"],
                "status": c["status"],
                "standards": c["standards"],
                "required_design_modifications": c["required_design_modifications"],
            }
            for idx, c in enumerate(open_items)
        ],
    }


def render_markdown_report(result: dict[str, Any], title: str | None = None) -> str:
    """Render a concise Markdown compliance verification report."""
    s = result["summary"]
    heading = title or f"Safety Standards Compliance Report — {result['robot_name']}"
    lines = [
        f"# {heading}",
        "",
        f"> **Disclaimer:** {result['disclaimer']}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| **Track** | `{result['track']}` (`{result['use_setting']}`) |",
        f"| **Compliance Score** | **`{s['compliance_score_pct']}%`** |",
        f"| **Checks** | PASS `{s['pass_count']}` · PARTIAL `{s['partial_count']}` · FAIL `{s['fail_count']}` (of `{s['total_checks']}`) |",
        f"| **Open Findings** | CRITICAL `{s['open_critical']}` · MAJOR `{s['open_major']}` · MINOR `{s['open_minor']}` |",
        f"| **Pre-Submission Ready?** | `{'YES' if s['compliant_for_pre_submission'] else 'NO — fix CRITICAL/MAJOR findings'}` |",
        "",
        f"## {s['total_checks']}-Check Quantitative Matrix",
        "",
        "| Check | Domain | Standards | Status | Severity | Evidence |",
        "| :--- | :--- | :--- | :---: | :---: | :--- |",
    ]
    for c in result["checks"]:
        ev = c["observed_evidence"].replace("|", "/")
        lines.append(
            f"| `{c['check_id']}` | {c['domain']} | {c['standards']} | **{c['status']}** | `{c['severity']}` | {ev} |"
        )

    lines.extend(["", "## Prioritized Remediations", ""])
    if not result["prioritized_remediations"]:
        lines.append(f"All {s['total_checks']} quantitative safety checks passed.")
    else:
        for item in result["prioritized_remediations"]:
            lines.append(
                f"### {item['priority_rank']}. [{item['severity']} / {item['status']}] `{item['check_id']}` ({item['standards']})"
            )
            for mod in item["required_design_modifications"]:
                lines.append(f"- {mod}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _demo_profiles() -> dict[str, dict[str, Any]]:
    med = build_template_spec("medical_raca")
    med["meta"]["robot_name"] = "EXO-12DOF-SCI-Compliant"

    care = build_template_spec("personal_care_iso13482")
    care["meta"]["robot_name"] = "GaitLite-W1-ISO13482-Compliant"

    unsafe = copy.deepcopy(med)
    unsafe["meta"]["robot_name"] = "Unsafe-Prototype-Violations"
    unsafe["meta"]["has_wireless"] = True
    unsafe["kinematics_rom"]["knee_sw_min_deg"] = -6.0
    unsafe["kinematics_rom"]["knee_hard_stop_min_deg"] = -8.0
    unsafe["kinematics_rom"]["hard_stop_torque_rating_nm"] = 120.0  # < 2 * 90 = 180
    unsafe["kinematics_rom"]["omega_stop_rad_s"] = 5.0  # 0.5*0.35*25 = 4.375 J > 2.5 J
    unsafe["biomech_interface"]["sustained_torque_nm"] = 18.0
    unsafe["biomech_interface"]["cuff_area_cm2"] = 60.0  # F=100 N / 0.006 m^2 = 16.67 kPa > 6 kPa
    unsafe["pinch_geometry"]["min_exposed_moving_gap_mm"] = 12.0  # inside [4, 25) mm danger zone
    unsafe["structural_fatigue"]["uses_3dp_thermoplastic_load_bearing"] = True
    unsafe["functional_safety"]["performance_level"] = "b"
    unsafe["functional_safety"]["sto_channels"] = 1
    unsafe["electrical_isolation"]["v_bus_max_charged_v"] = 72.0
    unsafe["thermal_limits"]["skin_temp_35c_ambient_c"] = 45.2
    unsafe["acoustic"]["acoustic_noise_1m_dba"] = 84.5
    unsafe["software_ai_cyber"]["sbom_generated"] = False
    unsafe["emc_and_rf"]["wireless_rf_sar_certified"] = False

    return {
        "compliant_medical_12dof_sci": verify_safety_standards(med),
        "compliant_personal_care_iso13482": verify_safety_standards(care),
        "unsafe_prototype_violations": verify_safety_standards(unsafe),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="One-stop quantitative safety standards compliance verifier for gait-robot designers."
    )
    p.add_argument("--init-template", default="", help="Write a clean designer input JSON template to this path")
    p.add_argument("--track", choices=VALID_TRACKS, default="medical_raca", help="Regulatory track")
    p.add_argument("--use-setting", choices=VALID_USE_SETTINGS, default="hospital_rehab")
    p.add_argument("--spec", default="", help="Path to designer input JSON spec")
    p.add_argument("--project-dir", default="", help="Path to a generated robot project directory to auto-hydrate")
    p.add_argument("--demo", action="store_true", help="Run 3 built-in demo profiles")
    p.add_argument("--out", default="", help="Optional output JSON report path")
    p.add_argument("--md-out", default="", help="Optional output Markdown report path")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.init_template:
        out = Path(args.init_template)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(build_template_spec(args.track), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {args.track} template spec to {out}")
        return

    if args.demo:
        demo = _demo_profiles()
        print(json.dumps({k: v["summary"] for k, v in demo.items()}, indent=2, ensure_ascii=False))
        if args.out:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(demo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if args.md_out:
            md = Path(args.md_out)
            md.parent.mkdir(parents=True, exist_ok=True)
            md.write_text(render_markdown_report(demo["unsafe_prototype_violations"]), encoding="utf-8")
        return

    if args.spec:
        loaded = _safe_load_json(Path(args.spec))
        if loaded is None:
            raise SystemExit(f"Failed to read JSON object from {args.spec}")
        result = verify_safety_standards(loaded)
    elif args.project_dir:
        spec, discovered = hydrate_spec_from_project_dir(args.project_dir, track=args.track, use_setting=args.use_setting)
        result = verify_safety_standards(spec)
        result["discovered_artifacts"] = discovered
    else:
        raise SystemExit("Provide --init-template, --spec, --project-dir, or --demo.")

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote compliance verification JSON to {out}")
    if args.md_out:
        md = Path(args.md_out)
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(render_markdown_report(result), encoding="utf-8")
        print(f"Wrote compliance verification Markdown to {md}")
    if not args.out and not args.md_out:
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
