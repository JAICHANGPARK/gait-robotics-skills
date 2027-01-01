#!/usr/bin/env python3
"""Medical device certification gap auditor for gait-robotics projects.

Inspects an existing robot project directory (outputs from Skills #1-#13 plus
optional certification artifacts) or a JSON spec dict across 20 gates covering:
  - IEC 60601-1 (SELV, 2xMOPP, Table 24 <= 41/43 C skin temperature)
  - IEC 62133-2 battery, UL 94 V-0, IEC 60529 IP rating
  - ISO 13485 configuration/BOM consistency (catches cross-file mismatches!)
  - IEC 60601-1-2 Ed 4.1 EMC accredited lab evidence
  - IEC 80601-2-78:2019+AMD1:2024 mechanical hard stops, 10^6 fatigue, < 30 s egress
  - ISO 10993-1/-5/-10/-23 intact-skin biocompatibility
  - Layer 0 deterministic safety, HOCBF, MuJoCo 3D fall-free verification
  - IEC 62304 Class B/C software lifecycle, SOUP, MISRA/CERT static analysis
  - AI/RL/vision locked weights, checksums, privacy-by-design, FDA PCCP
  - FDA Section 524B / IEC 81001-5-1 cybersecurity & CycloneDX/SPDX SBOM
  - ISO 14971:2019 full exoskeleton hazard register
  - IEC 62366-1 summative usability & AMD1:2024 situation awareness
  - ISO 13485 / KGMP / FDA QMSR & DHF/STED/GSPR
  - IFU patient-selection contraindications (DEXA BMD, MAS) & UDI
  - Clinical protocol (ISO 14155 / MFDS IND / FDA IDE / EU MDR CER)
  - ISO 5363:2024 exoskeleton walking accuracy & durability test methods
  - Biomechanical cuff pressure (<= 32 mmHg), ISO 13854 pinch gap & acoustic noise
  - ISO 13849-1:2023 / IEC 61800-5-2 PL d / Cat. 3 dual-channel STO & watchdog
  - Structural anti-3DP load-path, 2.5xBW static SF, 10^7 fatigue SF & 3D FEA

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DISCLAIMER = (
    "Engineering design-gap audit only. Does NOT certify any device, does NOT constitute "
    "legal/regulatory advice, and does NOT replace licensed RA specialists, accredited labs, "
    "IRB/ethics review, or MFDS / US FDA / EU Notified Body conformity assessment."
)

# File names auto-discovered recursively under --project-dir
ARTIFACT_FILENAMES = {
    "fullstack_codesign": "fullstack_codesign_report.json",
    "electrical_spec": "electrical_system_spec.json",
    "pcb_spec": "pcb_hardware_spec.json",
    "pcb_thermal": "pcb_thermal_report.json",
    "vision_design": "vision_camera_design.json",
    "rl_stress": "rl_shield_stress.json",
    "llm_guardrail": "llm_guardrail.json",
    "vv_fmea": "vv_fmea_gate.json",
    "mujoco_3d": "mujoco_3d_verification.json",
    "ros2_vision": "ros2_vision_validation.json",
    "robot_patient": "robot_and_patient_spec.json",
    "clinical_mcid": "clinical_mcid.json",
    # Optional certification evidence artifacts
    "biocompatibility": "biocompatibility_iso10993.json",
    "emc_lab": "iec60601_lab_report.json",
    "mech_fatigue": "mechanical_fatigue_report.json",
    "iec62304": "iec62304_traceability.json",
    "cyber_524b": "cybersecurity_524b.json",
    "sbom_cdx": "sbom.cdx.json",
    "sbom_spdx": "sbom.spdx.json",
    "ai_pccp": "ai_pccp_report.json",
    "usability": "usability_iec62366.json",
    "qms": "qms_iso13485.json",
    "ifu": "ifu_labeling.json",
    "clinical_protocol": "clinical_protocol.json",
    "iso5363_tests": "iso5363_tests.json",
    "biomech_interface": "biomech_interface.json",
    "functional_safety_sto": "functional_safety_sto.json",
}

SEVERITY_RANK = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2}
STATUS_SCORE = {"PASS": 1.0, "PARTIAL": 0.5, "FAIL": 0.0}


def _safe_load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _sbom_component_count(sbom: dict[str, Any]) -> int:
    """Count what an SBOM lists: CycloneDX components, SPDX 2.x packages or SPDX 3.0 packages."""
    count = sum(len(sbom[key]) for key in ("components", "packages") if isinstance(sbom.get(key), list))
    graph = sbom.get("@graph")
    if isinstance(graph, list):
        count += sum(1 for item in graph if isinstance(item, dict) and item.get("type") == "software_Package")
    return count


def collect_project_artifacts(project_dir: str | Path) -> tuple[dict[str, Any], dict[str, str]]:
    """Recursively discover known robot design & certification JSON files."""
    root = Path(project_dir)
    if not root.exists():
        raise FileNotFoundError(f"Project directory does not exist: {root}")

    filename_to_key = {v: k for k, v in ARTIFACT_FILENAMES.items()}
    data: dict[str, Any] = {}
    paths: dict[str, str] = {}

    for jf in sorted(root.rglob("*.json")):
        key = filename_to_key.get(jf.name)
        if key and key not in data:
            parsed = _safe_load_json(jf)
            if isinstance(parsed, dict):
                data[key] = parsed
                paths[key] = jf.relative_to(root).as_posix()
    return data, paths


def _gate(
    gate_id: str,
    domain: str,
    standard_clause: str,
    status: str,
    severity: str,
    observed: str,
    gap: str,
    modifications: list[str],
) -> dict[str, Any]:
    return {
        "gate_id": gate_id,
        "domain": domain,
        "standard_clause": standard_clause,
        "status": status,
        "severity": severity,
        "observed_evidence": observed,
        "gap_description": gap,
        "required_design_modifications": modifications,
    }


def _extract_worst_skin_temp(pcb_thermal: dict[str, Any] | None) -> tuple[float | None, str]:
    if not isinstance(pcb_thermal, dict):
        return None, "missing"
    worst_temp: float | None = None
    worst_name = "unknown"
    # Support both multi-scenario dict and single-scenario dict
    if "t_skin_peak_c" in pcb_thermal and isinstance(pcb_thermal["t_skin_peak_c"], (int, float)):
        return float(pcb_thermal["t_skin_peak_c"]), str(pcb_thermal.get("scenario", "single"))
    for name, val in pcb_thermal.items():
        if isinstance(val, dict) and isinstance(val.get("t_skin_peak_c"), (int, float)):
            t = float(val["t_skin_peak_c"])
            if worst_temp is None or t > worst_temp:
                worst_temp = t
                worst_name = name
    return worst_temp, worst_name


def audit_robot_design(
    artifacts: dict[str, Any],
    artifact_paths: dict[str, str] | None = None,
    markets: str = "all",
    use_setting: str = "hospital_rehab",
    impairment: str = "complete_sci",
) -> dict[str, Any]:
    """Run all 20 medical-device certification gates and return a prioritized remediation plan."""
    paths = artifact_paths or {}
    elec = artifacts.get("electrical_spec") or {}
    pcb = artifacts.get("pcb_spec") or {}
    pcb_thermal = artifacts.get("pcb_thermal") or {}
    codesign = artifacts.get("fullstack_codesign") or {}
    vision = artifacts.get("vision_design") or {}
    rl = artifacts.get("rl_stress") or {}
    llm = artifacts.get("llm_guardrail") or {}
    vv = artifacts.get("vv_fmea") or {}
    mujoco = artifacts.get("mujoco_3d") or {}
    ros2 = artifacts.get("ros2_vision") or {}
    robot_patient = artifacts.get("robot_patient") or {}
    clinical_mcid = artifacts.get("clinical_mcid") or {}

    bio = artifacts.get("biocompatibility") or {}
    emc_lab = artifacts.get("emc_lab") or {}
    fatigue = artifacts.get("mech_fatigue") or {}
    sw62304 = artifacts.get("iec62304") or {}
    cyber = artifacts.get("cyber_524b") or {}
    sbom = artifacts.get("sbom_cdx") or artifacts.get("sbom_spdx") or {}
    pccp = artifacts.get("ai_pccp") or {}
    usability = artifacts.get("usability") or {}
    qms = artifacts.get("qms") or {}
    ifu = artifacts.get("ifu") or {}
    clin_proto = artifacts.get("clinical_protocol") or {}
    iso5363 = artifacts.get("iso5363_tests") or {}
    biomech_if = artifacts.get("biomech_interface") or {}
    sto_spec = artifacts.get("functional_safety_sto") or {}

    has_ai_or_rl = bool(vision or rl or llm)
    gates: list[dict[str, Any]] = []

    # 1. ELEC_SELV_AND_2XMOPP
    v_bus = None
    if isinstance(pcb.get("bus_inputs"), dict):
        v_bus = pcb["bus_inputs"].get("v_bus_v")
    if v_bus is None and isinstance(codesign.get("pcb_and_driver"), dict):
        v_bus = codesign["pcb_and_driver"].get("v_bus_v")
    iso = pcb.get("isolation_iec60601_1") or {}
    charger_text = str(iso.get("charger_interface", ""))
    safety_chain = elec.get("safety_chain") or {}
    has_2xmopp_spec = "2xmopp" in charger_text.lower() or "2xmopp" in str(pcb.get("regulatory_track", "")).lower()
    has_interlock = bool(safety_chain.get("charger_interlock") or emc_lab.get("charger_interlock_verified"))
    has_dielectric_lab = bool(emc_lab.get("iec60601_1_dielectric_passed"))

    if v_bus is not None and float(v_bus) < 60.0 and has_2xmopp_spec and has_dielectric_lab and has_interlock:
        gates.append(_gate(
            "ELEC_SELV_AND_2XMOPP", "Electrical Safety", "IEC 60601-1 (SELV & 2xMOPP)",
            "PASS", "CRITICAL",
            f"v_bus={v_bus} V (< 60 V SELV), 2xMOPP charger, interlock & dielectric lab PASS.",
            "None.", [],
        ))
    elif v_bus is not None and float(v_bus) < 60.0 and has_2xmopp_spec:
        gates.append(_gate(
            "ELEC_SELV_AND_2XMOPP", "Electrical Safety", "IEC 60601-1 (SELV & 2xMOPP)",
            "PARTIAL", "CRITICAL",
            f"Design specifies v_bus={v_bus} V SELV and 2xMOPP charger ({charger_text}), but accredited dielectric/leakage test & physical interlock evidence are missing.",
            "Design spec meets SELV/2xMOPP intent, but lacks accredited IEC 60601-1 lab test report (4 kVAC dielectric, < 100 uA patient leakage) and verified charging motion-disable interlock.",
            [
                "Verify hardware motion-disable interlock physically cuts STO/motor enable whenever charger plug is inserted.",
                "Specify medical-grade 2xMOPP external AC charger (IEC 60601-1 certified) and >= 4 mm creepage + milled slot if adding conductive sEMG applied parts.",
                "Run accredited IEC 60601-1 dielectric & patient leakage tests (NC < 100 uA, SFC < 500 uA).",
            ],
        ))
    else:
        gates.append(_gate(
            "ELEC_SELV_AND_2XMOPP", "Electrical Safety", "IEC 60601-1 (SELV & 2xMOPP)",
            "FAIL", "CRITICAL",
            f"v_bus={v_bus}, 2xMOPP_spec={has_2xmopp_spec}.",
            "Missing < 60 V DC SELV confirmation or 2xMOPP charger isolation specification.",
            [
                "Keep internal wearable DC bus < 60 V DC SELV (e.g., 48 V LiFePO4 15S max 54.8 V).",
                "Add 2xMOPP medical-grade isolated charger interface plus hardware charging motion-disable interlock.",
            ],
        ))

    # 2. THERMAL_SKIN_LIMIT (checks ALL scenarios, including 35 C high ambient!)
    worst_skin, worst_scen = _extract_worst_skin_temp(pcb_thermal)
    if worst_skin is None:
        gates.append(_gate(
            "THERMAL_SKIN_LIMIT", "Thermal Safety", "IEC 60601-1 Clause 11.1 Table 24",
            "FAIL", "CRITICAL",
            "No pcb_thermal_report.json skin temperature simulation found.",
            "Missing worst-case applied-part skin contact temperature evaluation (including 35 C ambient).",
            [
                "Run Cauer RC thermal simulation across 25 C walk, stair burst, stall, and 35 C high ambient.",
                "Target steady-state applied-part surface temp <= 41.0 C (mandatory best practice for insensate SCI skin).",
            ],
        ))
    elif worst_skin <= 41.0:
        gates.append(_gate(
            "THERMAL_SKIN_LIMIT", "Thermal Safety", "IEC 60601-1 Clause 11.1 Table 24",
            "PASS", "CRITICAL",
            f"Max applied-part skin temp = {worst_skin:.2f} C in '{worst_scen}' (<= 41.0 C ideal limit).",
            "Simulation passes <= 41.0 C across all scenarios; confirm on physical hardware thermocouple test during IEC 60601-1 lab run.",
            [],
        ))
    elif worst_skin <= 43.0:
        gates.append(_gate(
            "THERMAL_SKIN_LIMIT", "Thermal Safety", "IEC 60601-1 Clause 11.1 Table 24",
            "PARTIAL", "MAJOR",
            f"Max applied-part skin temp = {worst_skin:.2f} C in '{worst_scen}' (between 41.0 C and 43.0 C).",
            "Exceeds 41.0 C ideal threshold (risky for insensate SCI patients); requires IFU disclosure + ISO 14971 clinical burn justification or thermal throttling.",
            [
                "Tighten firmware thermal throttle or add aluminum spreader/thermal vias to push steady-state skin contact <= 41.0 C.",
                "If operating in 41–43 C band, disclose max temperature & continuous wear limit in IFU and add clinical burn analysis to ISO 14971 RMF.",
            ],
        ))
    else:
        gates.append(_gate(
            "THERMAL_SKIN_LIMIT", "Thermal Safety", "IEC 60601-1 Clause 11.1 Table 24",
            "FAIL", "CRITICAL",
            f"Max applied-part skin temp = {worst_skin:.2f} C in '{worst_scen}' (> 43.0 C Table 24 limit!).",
            "Applied-part surface temperature exceeds IEC 60601-1 Table 24 43.0 C threshold for prolonged intact-skin contact.",
            [
                "Redesign thermal path (copper pour/spreader, thermal vias, air gap/insulating liner) and relocate driver PCB away from skin.",
                "Enforce active firmware current derating tied to NTC sensors to hold skin temp <= 41.0 C at 35 C ambient.",
            ],
        ))

    # 3. BATTERY_AND_IP_SAFETY
    bat = elec.get("battery_pack") or {}
    bat_std = str(bat.get("iec_standard", ""))
    ip_rating = str(elec.get("ip_rating", ""))
    has_ul94 = bool(elec.get("enclosure_ul94_v0") or emc_lab.get("ul94_v0_certified"))
    has_bat_cert = bool(bat.get("iec62133_2_certified") or emc_lab.get("iec62133_2_report"))
    has_un383 = bool(bat.get("un38_3_certified") or emc_lab.get("un38_3_report"))
    target_ip_ok = ip_rating in ("IP54", "IP55", "IP65", "IP67") or (use_setting == "hospital_rehab" and ip_rating in ("IP42", "IP44", "IP52"))

    if "62133" in bat_std and target_ip_ok and has_ul94 and has_bat_cert and has_un383:
        gates.append(_gate(
            "BATTERY_AND_IP_SAFETY", "Battery & Enclosure", "IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529",
            "PASS", "CRITICAL",
            f"IEC 62133-2 + UN 38.3 certified, UL 94 V-0 enclosure, {ip_rating}.",
            "None.", [],
        ))
    elif "62133" in bat_std and target_ip_ok:
        gates.append(_gate(
            "BATTERY_AND_IP_SAFETY", "Battery & Enclosure", "IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529",
            "PARTIAL", "MAJOR",
            f"Design specifies {bat_std} and {ip_rating}, but certified pack reports (IEC 62133-2 / UN 38.3) and UL 94 V-0 enclosure rating are not attached.",
            "Battery safety standard and IP rating are defined in design spec, but physical cell/pack certificates and flame-retardancy compliance are unverified.",
            [
                "Procure or certify battery cells & pack to IEC 62133-2 plus UN 38.3 transport test.",
                "Specify UL 94 V-0 flame-retardant PC/ABS or composite battery/driver enclosure (FDA Special Control #4).",
                f"Perform IEC 60529 {ip_rating} dust/sweat/splash ingress test on production-equivalent gaskets.",
            ],
        ))
    else:
        gates.append(_gate(
            "BATTERY_AND_IP_SAFETY", "Battery & Enclosure", "IEC 62133-2 / UN 38.3 / UL 94 V-0 / IEC 60529",
            "FAIL", "CRITICAL",
            f"bat_std='{bat_std}', ip_rating='{ip_rating}'.",
            "Missing IEC 62133-2 BMS specification or adequate IP42–IP54 enclosure rating.",
            [
                "Add Smart BMS (OV/UV/OC/OT/cell balancing) and IEC 62133-2 + UN 38.3 battery pack.",
                "Seal housings to IP42 (clinic) or IP54 (home/outdoor) with UL 94 V-0 flame-retardant plastics.",
            ],
        ))

    # 4. CONFIG_BOM_CONSISTENCY (catches real 15S2P vs 15S4P discrepancies!)
    elec_cfg = bat.get("config")
    codesign_cfg = (codesign.get("electrical_and_battery") or {}).get("pack_config")
    elec_fuse = bat.get("recommended_main_fuse_a")
    codesign_fuse = (codesign.get("electrical_and_battery") or {}).get("main_fuse_a")
    mismatches: list[str] = []
    if elec_cfg and codesign_cfg and str(elec_cfg) != str(codesign_cfg):
        mismatches.append(f"Battery pack config mismatch: electrical_system_spec={elec_cfg} vs fullstack_codesign_report={codesign_cfg}")
    if elec_fuse is not None and codesign_fuse is not None and float(elec_fuse) != float(codesign_fuse):
        mismatches.append(f"Main fuse mismatch: electrical={elec_fuse} A vs codesign={codesign_fuse} A")

    if mismatches:
        gates.append(_gate(
            "CONFIG_BOM_CONSISTENCY", "Configuration Control", "ISO 13485 Clause 7.3.8 (Design Transfer)",
            "FAIL", "CRITICAL",
            "; ".join(mismatches),
            "Cross-document hardware specification mismatch detected! Regulatory submissions (STED / 510(k) / EU MDR Technical File) will be rejected or placed on hold if BOM/electrical specs disagree across files.",
            [
                "Freeze a single canonical Design Master BOM and reconcile battery pack configuration (e.g., standardize on 15S4P for 100 kg stair-climb margin or re-verify 15S2P runtime/C-rate).",
                "Re-generate PCB, electrical harness, mass budget, CAD, and thermal reports from that single frozen configuration before lab testing.",
            ],
        ))
    elif elec_cfg or codesign_cfg:
        gates.append(_gate(
            "CONFIG_BOM_CONSISTENCY", "Configuration Control", "ISO 13485 Clause 7.3.8 (Design Transfer)",
            "PASS", "CRITICAL",
            f"Consistent pack configuration ({elec_cfg or codesign_cfg}).",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "CONFIG_BOM_CONSISTENCY", "Configuration Control", "ISO 13485 Clause 7.3.8 (Design Transfer)",
            "PARTIAL", "MAJOR",
            "Battery configuration files incomplete for cross-checking.",
            "Could not cross-check electrical_system_spec vs fullstack_codesign_report.",
            ["Export both electrical_system_spec.json and fullstack_codesign_report.json from a single BOM baseline."],
        ))

    # 5. EMC_ACCREDITED_LAB
    emc_ok = bool(emc_lab.get("iec60601_1_2_passed"))
    emc_class_needed = "Class B" if use_setting == "personal_home" else "Class A"
    if emc_ok:
        gates.append(_gate(
            "EMC_ACCREDITED_LAB", "EMC Safety", f"IEC 60601-1-2 Ed 4.1 ({emc_class_needed})",
            "PASS", "CRITICAL",
            f"Accredited IEC 60601-1-2 Ed 4.1 lab report PASS ({emc_lab.get('emission_class', emc_class_needed)}).",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "EMC_ACCREDITED_LAB", "EMC Safety", f"IEC 60601-1-2 Ed 4.1 ({emc_class_needed})",
            "FAIL", "CRITICAL",
            "No accredited IEC 60601-1-2 EMC lab test report found (12x BLDC inverters + compute/vision electronics create high radiated EMI risk).",
            f"Missing CISPR 11 {emc_class_needed} emissions, ESD (+/-8/15 kV), and radiated RF immunity lab test evidence.",
            [
                "Add common-mode chokes on 48 V DC bus & EtherCAT/CAN-FD lines, TVS ESD protection on all external ports, and solid 4/6-layer GND reference planes.",
                "Use shielded twisted-pair cables with 3-zone harness segregation (PWM/power vs digital vs analog).",
                f"Run pre-compliance CISPR 11 {emc_class_needed} scan before scheduling accredited IEC 60601-1-2 Ed 4.1 lab testing.",
            ],
        ))

    # 6. MECH_HARDSTOP_FATIGUE_EGRESS
    max_mass_kg = (codesign.get("inputs") or {}).get("mass_kg") or (robot_patient.get("patient") or {}).get("mass_kg") or 0
    cycles_tested = int(fatigue.get("cycles_completed", 0) or 0)
    has_hard_stops = bool(fatigue.get("mechanical_hard_stops_verified"))
    egress_s = fatigue.get("manual_egress_time_s")
    egress_ok = isinstance(egress_s, (int, float)) and float(egress_s) <= 30.0
    if cycles_tested >= 1_000_000 and has_hard_stops and egress_ok:
        gates.append(_gate(
            "MECH_HARDSTOP_FATIGUE_EGRESS", "Mechanical Safety", "IEC 80601-2-78 / EU Machinery Reg Art 1(6)",
            "PASS", "CRITICAL",
            f"{cycles_tested:,} cycles verified, hard ROM stops verified, manual egress={egress_s} s (<= 30 s).",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "MECH_HARDSTOP_FATIGUE_EGRESS", "Mechanical Safety", "IEC 80601-2-78 / EU Machinery Reg Art 1(6)",
            "FAIL", "CRITICAL",
            f"Rated mass={max_mass_kg} kg; fatigue cycles_completed={cycles_tested}; hard_stops={has_hard_stops}; manual_egress_s={egress_s}.",
            "Missing 10^6-cycle structural fatigue validation, verified mechanical hard ROM stops, pinch/shear guards, and timed power-off manual patient egress (<= 30 s).",
            [
                f"Execute B-Rep nonlinear + cyclic fatigue FEA and bench durability (>= 1,000,000 cycles) for {max_mass_kg or 'max rated'} kg mass + stair-climb shock factor.",
                "Install independent mechanical hard ROM stops sized >= 2.0x actuator stall torque plus pinch/shear covers over rotating joints/linkages.",
                "Add tool-free quick-release buckles and verify unpowered patient egress time < 30 s (rehab) / < 60 s (daily wear).",
            ],
        ))

    # 7. BIOCOMPATIBILITY_ISO10993
    bio_ok = all(bool(bio.get(k)) for k in ("iso_10993_5_cytotoxicity", "iso_10993_10_sensitization", "iso_10993_23_irritation"))
    if bio_ok:
        gates.append(_gate(
            "BIOCOMPATIBILITY_ISO10993", "Biocompatibility", "ISO 10993-1 / -5 / -10 / -23 (Intact Skin)",
            "PASS", "CRITICAL",
            "Cytotoxicity (-5), Sensitization (-10), and Irritation (-23 RhE) verified for all skin-contacting cuffs/straps/pads.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "BIOCOMPATIBILITY_ISO10993", "Biocompatibility", "ISO 10993-1 / -5 / -10 / -23 (Intact Skin)",
            "FAIL", "CRITICAL",
            "No biocompatibility_iso10993.json evidence found for skin-contacting cuffs, straps, liners, or adhesives.",
            "FDA Special Control #1, MFDS STED, and EU MDR GSPR require intact-skin biological evaluation for all prolonged/long-term wearable interface materials.",
            [
                "Replace consumer foam/neoprene/Velcro glues with medical-grade platinum-cured silicone, USP Class VI TPU, or ISO 10993-backed breathable textiles.",
                "Compile Biological Evaluation Plan (ISO 10993-1) + chemical screen (ISO 10993-18) and pass Cytotoxicity (-5), Sensitization (-10), and RhE Irritation (-23).",
            ],
        ))

    # 8. LAYER0_DETERMINISTIC_SAFETY
    mj_ok = bool(mujoco.get("all_scenarios_ok"))
    hil_ok = bool((vv.get("hil_gate") or {}).get("gate_passed"))
    rl_ok = True if not rl else bool((rl.get("stress_suite") or {}).get("all_passed"))
    if mj_ok and hil_ok and rl_ok:
        gates.append(_gate(
            "LAYER0_DETERMINISTIC_SAFETY", "Essential Performance", "IEC 80601-2-78 (Stop-and-Hold / ROM / E-Stop)",
            "PASS", "CRITICAL",
            "MuJoCo 3D 4/4 scenarios PASS, HIL gate PASS, RL HOCBF stress suite PASS.",
            "Simulation & logic-level gates pass; confirm with physical dynamometer HIL bench prior to clinical trial.",
            [],
        ))
    elif mj_ok or hil_ok:
        gates.append(_gate(
            "LAYER0_DETERMINISTIC_SAFETY", "Essential Performance", "IEC 80601-2-78 (Stop-and-Hold / ROM / E-Stop)",
            "PARTIAL", "MAJOR",
            f"mujoco_all_ok={mj_ok}, hil_gate_ok={hil_ok}, rl_stress_ok={rl_ok}.",
            "Some deterministic safety verification evidence is missing or failing.",
            ["Complete and pass MuJoCo 3D 4-scenario verification, HIL bench gate, and RL HOCBF stress tests."],
        ))
    else:
        gates.append(_gate(
            "LAYER0_DETERMINISTIC_SAFETY", "Essential Performance", "IEC 80601-2-78 (Stop-and-Hold / ROM / E-Stop)",
            "FAIL", "CRITICAL",
            "No MuJoCo 3D or HIL deterministic safety verification evidence found.",
            "Missing Layer 0 safety verification (ROM walls, torque clamp, E-Stop holding brake, push recovery).",
            ["Implement deterministic 1 kHz SafetySupervisor + HOCBF ROM clamp + hardware STO and pass all 4 MuJoCo/HIL fault scenarios."],
        ))

    # 9. SW_LIFECYCLE_IEC62304
    sw_class = "Class C" if impairment == "complete_sci" else "Class B"
    sw_ok = all(bool(sw62304.get(k)) for k in ("sdp_complete", "traceability_matrix_complete", "soup_list_complete", "static_analysis_passed"))
    if sw_ok:
        gates.append(_gate(
            "SW_LIFECYCLE_IEC62304", "Software Lifecycle", f"IEC 62304 ({sw_class})",
            "PASS", "CRITICAL",
            f"SDP, SRS->Test traceability, SOUP inventory, and static analysis complete ({sw_class}).",
            "None.", [],
        ))
    else:
        cpp_ok = bool((ros2.get("checks") or {}).get("cpp20_core_compile_and_run_ok"))
        gates.append(_gate(
            "SW_LIFECYCLE_IEC62304", "Software Lifecycle", f"IEC 62304 ({sw_class})",
            "PARTIAL" if cpp_ok else "FAIL", "CRITICAL",
            f"ros2_cpp20_compile_ok={cpp_ok}; iec62304_traceability.json={'present' if sw62304 else 'missing'}.",
            f"Missing formal IEC 62304 {sw_class} lifecycle documentation (SDP, bidirectional SRS->SDS->Test traceability, SOUP risk evaluation for ROS 2/Linux/Jetson/ONNX, and MISRA-C/CERT C++ static analysis).",
            [
                f"Create IEC 62304 {sw_class} Software Development Plan (SDP) and bidirectional SRS->SDS->Unit/Integration/System test traceability matrix.",
                "Pin exact versions & document known anomalies for all SOUP (ROS 2, Linux kernel, JetPack/CUDA, TensorRT/ONNX, FreeRTOS).",
                "Run MISRA-C:2012 (C99 firmware) / CERT C++ (C++20) static analysis and enforce zero heap allocation in Layer 0 1 kHz loop.",
            ],
        ))

    # 10. AI_RL_VISION_LOCK_PCCP
    if not has_ai_or_rl:
        gates.append(_gate(
            "AI_RL_VISION_LOCK_PCCP", "AI / ML Governance", "FDA AI/ML PCCP / IEC 62304",
            "PASS", "MINOR",
            "No AI/RL/vision modules detected in project artifacts.",
            "Not applicable unless AI/ML features are added.", [],
        ))
    else:
        privacy_ok = bool(vision.get("bystander_face_privacy_ok", True)) if vision else True
        rl_passed = bool((rl.get("stress_suite") or {}).get("all_passed", False)) if rl else True
        llm_guard_ok = bool(llm.get("results")) if llm else True
        frozen_sha = bool(pccp.get("weights_sha256_locked"))
        ood_ok = bool(pccp.get("ood_validation_complete"))
        if privacy_ok and rl_passed and llm_guard_ok and frozen_sha and ood_ok:
            gates.append(_gate(
                "AI_RL_VISION_LOCK_PCCP", "AI / ML Governance", "FDA AI/ML PCCP / IEC 62304",
                "PASS", "MAJOR",
                "AI/RL/vision guardrails, privacy-by-design FOV, SHA-256 frozen weights, and OOD validation complete.",
                "None.", [],
            ))
        else:
            gates.append(_gate(
                "AI_RL_VISION_LOCK_PCCP", "AI / ML Governance", "FDA AI/ML PCCP / IEC 62304",
                "PARTIAL", "MAJOR",
                f"privacy_ok={privacy_ok}, rl_shield_ok={rl_passed}, llm_guardrail={llm_guard_ok}, weights_sha256_locked={frozen_sha}, ood_validation={ood_ok}.",
                "Runtime safety guardrails (HOCBF/privacy/LLM blocks) are designed, but formal regulatory AI/ML freeze artifacts (SHA-256 weight lock, demographic/OOD test report, FDA PCCP) are missing.",
                [
                    "Lock/freeze all deployed RL and vision model weights with cryptographic SHA-256 checksums inside the DHF (zero online learning during human wear).",
                    "Document training/validation dataset demographics and OOD stress tests (glare, glass stairs, occlusion, low light, sensor dropout fallback).",
                    "Draft an FDA Predetermined Change Control Plan (PCCP) if post-market model updates are planned.",
                ],
            ))

    # 11. CYBERSECURITY_524B_SBOM
    n_sbom_components = _sbom_component_count(sbom)
    cyber_ok = n_sbom_components > 0 and all(bool(cyber.get(k)) for k in ("stride_threat_model", "signed_ota", "pen_test_passed"))
    if cyber_ok:
        gates.append(_gate(
            "CYBERSECURITY_524B_SBOM", "Cybersecurity", "FDA Section 524B / IEC 81001-5-1",
            "PASS", "CRITICAL",
            "SBOM, STRIDE threat model, signed OTA, and independent pen-test complete.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "CYBERSECURITY_524B_SBOM", "Cybersecurity", "FDA Section 524B / IEC 81001-5-1",
            "FAIL", "CRITICAL",
            f"sbom_present={bool(sbom)}, sbom_components={n_sbom_components}, cybersecurity_524b.json={'present' if cyber else 'missing'}.",
            "Under FDORA Section 524B, any software-enabled exoskeleton is a 'cyber device' — omitting SBOM & SPDF triggers automatic FDA Refuse-to-Accept (RTA).",
            [
                "Generate machine-readable CycloneDX or SPDX SBOM covering all OS, ROS 2, firmware, and open-source libraries with End-of-Life tracking.",
                "Implement IEC 81001-5-1 SPDF: STRIDE threat model, hardware secure boot, ECDSA/Ed25519 signed OTA, disabled JTAG/SWD debug ports, and encrypted telemetry.",
                "Run SAST/DAST scanning and independent third-party penetration testing before submission.",
            ],
        ))

    # 12. RISK_MGMT_ISO14971
    fmea_items = (vv.get("fmea") or {}).get("items") or []
    n_hazards = len(fmea_items)
    all_acc = bool((vv.get("fmea") or {}).get("all_acceptable", False))
    if n_hazards >= 12 and all_acc:
        gates.append(_gate(
            "RISK_MGMT_ISO14971", "Risk Management", "ISO 14971:2019",
            "PASS", "MAJOR",
            f"{n_hazards} hazards documented and all post-mitigation residual risks acceptable.",
            "None.", [],
        ))
    elif n_hazards > 0:
        gates.append(_gate(
            "RISK_MGMT_ISO14971", "Risk Management", "ISO 14971:2019",
            "PARTIAL", "MAJOR",
            f"Starter FMEA has only {n_hazards} hazards (all_acceptable={all_acc}).",
            "Starter FMEA is insufficient for medical certification; complete-SCI exoskeleton RMF must cover >= 12–20 device- and clinic-specific hazards.",
            [
                "Expand ISO 14971 RMF to >= 12–20 hazards including: osteoporotic fragility fracture, insensate pressure ulcer, low-temp burn, stair fall, crutch slip, involuntary mode switch, spasticity fight, battery thermal runaway, EMI false trigger, pinch/shear, power-loss collapse, and cyber hijack.",
                "Trace every residual risk control to objective verification evidence and sign off overall residual risk benefit-risk analysis.",
            ],
        ))
    else:
        gates.append(_gate(
            "RISK_MGMT_ISO14971", "Risk Management", "ISO 14971:2019",
            "FAIL", "CRITICAL",
            "No FMEA / ISO 14971 hazard register found.",
            "Missing mandatory ISO 14971 Risk Management File.",
            ["Create ISO 14971:2019 Risk Management Plan, full exoskeleton FMEA (>= 12 hazards), and Risk Management Report."],
        ))

    # 13. USABILITY_IEC62366
    n_users = int(usability.get("summative_n_per_group", 0) or 0)
    sa_ok = bool(usability.get("situation_awareness_multimodal"))
    if n_users >= 15 and sa_ok and bool(usability.get("zero_critical_use_errors")):
        gates.append(_gate(
            "USABILITY_IEC62366", "Usability & Human Factors", "IEC 62366-1 / IEC 80601-2-78 AMD1:2024",
            "PASS", "MAJOR",
            f"Summative usability PASS (n={n_users}/group, multimodal situation awareness, 0 critical errors).",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "USABILITY_IEC62366", "Usability & Human Factors", "IEC 62366-1 / IEC 80601-2-78 AMD1:2024",
            "FAIL", "MAJOR",
            f"summative_n_per_group={n_users}, multimodal_situation_awareness={sa_ok}.",
            "Missing AMD1:2024 situation-awareness verification and IEC 62366-1 summative human-factors validation (n >= 15 per user group).",
            [
                "Add distinct visual (LED/screen) + audio + haptic alerts for gait mode, stair confirmation, vision fallback, low battery, and faults.",
                "Conduct uFMEA and formative + summative usability study (n >= 15 per group: PT clinicians, patients, caregivers) covering donning, emergency doffing, and stair confirmation.",
            ],
        ))

    # 14. QMS_ISO13485_KGMP
    qms_ok = bool(qms.get("iso_13485_certified")) and bool(qms.get("dhf_sted_gspr_complete"))
    if qms_ok:
        gates.append(_gate(
            "QMS_ISO13485_KGMP", "Quality Management System", "ISO 13485:2016 / KGMP / FDA QMSR",
            "PASS", "CRITICAL",
            "ISO 13485 / KGMP certificate & DHF/STED/GSPR Technical File ready.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "QMS_ISO13485_KGMP", "Quality Management System", "ISO 13485:2016 / KGMP / FDA QMSR",
            "FAIL", "CRITICAL",
            "No qms_iso13485.json certificate or compiled DHF/STED/GSPR dossier found.",
            "Commercial medical device submissions require certified QMS (KGMP in Korea, FDA QMSR / 21 CFR 820 in US, ISO 13485 + PRRC in EU).",
            [
                "Establish ISO 13485:2016 QMS (document control, design reviews, CAPA, supplier qualification) or partner with an ISO 13485 / KGMP-certified contract manufacturer.",
                "Compile formal DHF / STED (MFDS) / eSTAR 510(k) (FDA) / Annex II-III GSPR Technical File (EU MDR).",
            ],
        ))

    # 15. IFU_LABELING_UDI
    ifu_ok = all(bool(ifu.get(k)) for k in ("dexa_bmd_contraindication", "ashworth_spasticity_limit", "udi_assigned", "supervision_level_labeled"))
    if ifu_ok:
        gates.append(_gate(
            "IFU_LABELING_UDI", "Labeling & IFU", "FDA 21 CFR 801 / EU MDR GSPR §23 / MFDS IFU",
            "PASS", "MAJOR",
            "IFU includes DEXA BMD exclusion, MAS spasticity limit, supervision level, and UDI.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "IFU_LABELING_UDI", "Labeling & IFU", "FDA 21 CFR 801 / EU MDR GSPR §23 / MFDS IFU",
            "FAIL", "MAJOR",
            "No controlled ifu_labeling.json found.",
            "Missing mandatory clinical contraindications (DEXA bone mineral density against osteoporotic fractures, spasticity limit), supervision claims, cleaning instructions, and UDI.",
            [
                "Author controlled IFU specifying DEXA BMD exclusion threshold, Modified Ashworth Scale limit, mass/height/limb envelope, skin-check schedule, and clinic vs home supervision level.",
                "Validate cleaning/disinfection instructions for reusable cuffs/liners and assign UDI / Basic UDI-DI barcode labels.",
            ],
        ))

    # 16. CLINICAL_EVIDENCE_IND
    clin_ok = bool(clin_proto.get("irb_ind_ide_approved")) and bool(clin_proto.get("endpoints_defined"))
    has_mcid_sim = bool(clinical_mcid)
    if clin_ok:
        gates.append(_gate(
            "CLINICAL_EVIDENCE_IND", "Clinical Evidence", "ISO 14155 / MFDS IND / FDA IDE / EU MDR CER",
            "PASS", "MAJOR",
            "Approved clinical protocol (IRB/IND/IDE) with primary endpoints and AE monitoring.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "CLINICAL_EVIDENCE_IND", "Clinical Evidence", "ISO 14155 / MFDS IND / FDA IDE / EU MDR CER",
            "PARTIAL" if has_mcid_sim else "FAIL", "MAJOR",
            f"clinical_mcid_demo={'present' if has_mcid_sim else 'missing'}; clinical_protocol.json={'present' if clin_proto else 'missing'}.",
            "Preliminary MCID analytics exist, but no formal ISO 14155 / MFDS IND / FDA IDE clinical protocol or EU MDR CER is attached.",
            [
                "Draft clinical investigation protocol (ISO 14155 GCP) with inclusion/exclusion criteria, safety stopping rules, primary endpoints (10MWT, 6MWT, FAC, TUG, WISCI II), and AE tracking (falls, skin injury, fractures).",
                "Obtain IRB approval + MFDS IND (for Class 3 SCI robot) or FDA IDE (if Significant Risk) / EU MDR competent authority clearance before enrolling patients.",
            ],
        ))

    # 17. ISO5363_WALKING_RACA_TESTS
    pos_err = iso5363.get("joint_positional_error_deg")
    act_cyc = int(iso5363.get("actuated_part_durability_cycles", 0) or 0)
    sup_cyc = int(iso5363.get("support_system_durability_cycles", 0) or 0)
    pos_ok = isinstance(pos_err, (int, float)) and float(pos_err) <= 2.0
    if pos_ok and act_cyc >= 1_000_000 and sup_cyc >= 1_000_000:
        gates.append(_gate(
            "ISO5363_WALKING_RACA_TESTS", "Walking RACA Test Methods", "ISO 5363:2024",
            "PASS", "MAJOR",
            f"pos_err={pos_err} deg (<= 2.0), actuated={act_cyc:,} cyc, support={sup_cyc:,} cyc.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "ISO5363_WALKING_RACA_TESTS", "Walking RACA Test Methods", "ISO 5363:2024",
            "FAIL", "MAJOR",
            f"joint_positional_error_deg={pos_err}, actuated_cycles={act_cyc}, support_cycles={sup_cyc}.",
            "Missing ISO 5363:2024 joint positional accuracy (<= 2.0 deg) or 10^6-cycle actuated/support durability evidence.",
            [
                "Execute ISO 5363:2024 positional accuracy test verifying joint tracking error <= 2.0 deg.",
                "Complete >= 1,000,000-cycle durability tests for both actuated applied parts and human support frames/straps.",
            ],
        ))

    # 18. BIOMECH_CUFF_PINCH_ACOUSTIC
    sus_kpa = biomech_if.get("sustained_cuff_pressure_kpa")
    gap_mm = biomech_if.get("min_exposed_moving_gap_mm")
    rot_guarded = bool(biomech_if.get("rotating_joints_guarded", False))
    noise_dba = biomech_if.get("acoustic_noise_dba")
    cuff_ok = isinstance(sus_kpa, (int, float)) and float(sus_kpa) <= 4.27
    gap_ok = isinstance(gap_mm, (int, float)) and (float(gap_mm) < 4.0 or float(gap_mm) >= 25.0)
    noise_pass = isinstance(noise_dba, (int, float)) and float(noise_dba) <= 65.0
    noise_warn = isinstance(noise_dba, (int, float)) and 65.0 < float(noise_dba) <= 80.0
    if cuff_ok and gap_ok and rot_guarded and noise_pass:
        gates.append(_gate(
            "BIOMECH_CUFF_PINCH_ACOUSTIC", "Biomechanical & Acoustic Safety", "IEC 80601-2-78 / ISO 13854 / IEC 60601-1 Cl. 9.6.2",
            "PASS", "CRITICAL",
            f"cuff={sus_kpa} kPa (<= 4.27), gap={gap_mm} mm, guarded={rot_guarded}, noise={noise_dba} dB(A).",
            "None.", [],
        ))
    elif cuff_ok and gap_ok and rot_guarded and noise_warn:
        gates.append(_gate(
            "BIOMECH_CUFF_PINCH_ACOUSTIC", "Biomechanical & Acoustic Safety", "IEC 80601-2-78 / ISO 13854 / IEC 60601-1 Cl. 9.6.2",
            "PARTIAL", "MAJOR",
            f"cuff={sus_kpa} kPa, gap={gap_mm} mm, guarded={rot_guarded}, noise={noise_dba} dB(A) (65–80 dB(A) warning band).",
            "Acoustic emission exceeds comfortable 65 dB(A) target.",
            ["Reduce gearbox/PWM acoustic noise below 65 dB(A) at 1 m (e.g., > 20 kHz PWM, acoustic damping)."],
        ))
    else:
        gates.append(_gate(
            "BIOMECH_CUFF_PINCH_ACOUSTIC", "Biomechanical & Acoustic Safety", "IEC 80601-2-78 / ISO 13854 / IEC 60601-1 Cl. 9.6.2",
            "FAIL", "CRITICAL",
            f"sustained_cuff_kpa={sus_kpa}, min_exposed_gap_mm={gap_mm}, rotating_joints_guarded={rot_guarded}, acoustic_noise_dba={noise_dba}.",
            "Missing or violated cuff capillary-closing limit (<= 4.27 kPa / 32 mmHg), ISO 13854 finger-crush gap safety, or acoustic limit.",
            [
                "Enlarge cuff contact area to keep sustained skin interface pressure <= 4.27 kPa (32 mmHg).",
                "Eliminate exposed moving gaps in the ISO 13854 [4.0, 25.0) mm crush zone and guard all rotating joints.",
                "Verify acoustic noise emission <= 65 dB(A) at 1 m (fail above 80 dB(A)).",
            ],
        ))

    # 19. FUNC_SAFETY_ISO13849_STO
    pl_rank = {"none": 0, "a": 1, "b": 2, "c": 3, "d": 4, "e": 5}
    pl_tok = str(sto_spec.get("performance_level") or "none").strip().lower().replace("pl", "").strip()
    cat_num = int(sto_spec.get("iso13849_category") or 0)
    sto_ch = int(sto_spec.get("sto_channels") or 0)
    wd_ms = sto_spec.get("hardware_watchdog_ms")
    es_ms = sto_spec.get("estop_latency_ms")
    sto_ok = (
        pl_rank.get(pl_tok, 0) >= pl_rank["d"]
        and cat_num >= 3
        and sto_ch >= 2
        and isinstance(wd_ms, (int, float)) and float(wd_ms) <= 10.0
        and isinstance(es_ms, (int, float)) and float(es_ms) < 50.0
    )
    if sto_ok:
        gates.append(_gate(
            "FUNC_SAFETY_ISO13849_STO", "Functional Safety (SRP/CS)", "ISO 13849-1:2023 / IEC 61800-5-2",
            "PASS", "CRITICAL",
            f"PL {pl_tok} / Cat. {cat_num}, {sto_ch}-ch STO, watchdog={wd_ms} ms, E-Stop={es_ms} ms.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "FUNC_SAFETY_ISO13849_STO", "Functional Safety (SRP/CS)", "ISO 13849-1:2023 / IEC 61800-5-2",
            "FAIL", "CRITICAL",
            f"PL={pl_tok}, Cat={cat_num}, sto_channels={sto_ch}, watchdog_ms={wd_ms}, estop_latency_ms={es_ms}.",
            "Missing ISO 13849-1 PL d / Cat. 3 dual-channel hardware STO, independent watchdog (<= 10 ms), or E-Stop (< 50 ms) evidence.",
            [
                "Implement dual-channel hardware STO meeting ISO 13849-1:2023 PL d / Cat. 3 independent of MCU firmware.",
                "Add hardware watchdog (<= 10 ms) and verify dual-channel NC E-Stop de-energization < 50 ms.",
            ],
        ))

    # 20. STRUCTURAL_ANTI3DP_PREHUMAN
    sg = vv.get("structural_gate") or {}
    sg_checks = sg.get("checks") or {}
    uses_3dp = bool(fatigue.get("uses_3dp_thermoplastic_load_bearing", sg.get("uses_3dp_thermoplastic_load_bearing", False)))
    sf_static = fatigue.get("static_sf_at_2p5bw", sg.get("min_static_sf"))
    sf_fat = fatigue.get("fatigue_sf_1e7", sg.get("min_fatigue_1e7_sf"))
    fea_done = bool(fatigue.get("fea_3d_completed") or sg_checks.get("fea_3d_completed_ok"))
    dummy_done = bool(fatigue.get("dummy_static_2p5bw_passed") or sg_checks.get("dummy_static_2p5bw_ok"))
    sg_ok = (
        not uses_3dp
        and isinstance(sf_static, (int, float)) and float(sf_static) >= 2.5
        and isinstance(sf_fat, (int, float)) and float(sf_fat) >= 1.5
        and fea_done
        and dummy_done
    )
    if sg_ok:
        gates.append(_gate(
            "STRUCTURAL_ANTI3DP_PREHUMAN", "Structural Pre-Human Gate", "IEC 80601-2-78 / ISO 5363:2024",
            "PASS", "CRITICAL",
            f"no_3dp=True, static_sf={sf_static} (>= 2.5), fatigue_1e7_sf={sf_fat} (>= 1.5), 3D FEA & 2.5xBW dummy PASS.",
            "None.", [],
        ))
    else:
        gates.append(_gate(
            "STRUCTURAL_ANTI3DP_PREHUMAN", "Structural Pre-Human Gate", "IEC 80601-2-78 / ISO 5363:2024",
            "FAIL", "CRITICAL",
            f"uses_3dp={uses_3dp}, static_sf={sf_static}, fatigue_1e7_sf={sf_fat}, fea_3d={fea_done}, dummy_2p5bw={dummy_done}.",
            "Primary load-bearing structural gate failed or lacks 3D FEA / 2.5xBW dummy proof-load verification (3DP thermoplastics banned in load paths).",
            [
                "Eliminate any 3D-printed thermoplastic (PLA/PETG/ABS/FDM) from primary load-bearing frames and brackets.",
                "Verify SF_static >= 2.5 at 2.5xBW, notched 10^7-cycle SF_fatigue >= 1.5, native 3D FEA, and physical 2.5xBW dummy test.",
            ],
        ))

    pass_count = sum(1 for g in gates if g["status"] == "PASS")
    partial_count = sum(1 for g in gates if g["status"] == "PARTIAL")
    fail_count = sum(1 for g in gates if g["status"] == "FAIL")
    score_sum = sum(STATUS_SCORE[g["status"]] for g in gates)
    readiness_pct = round(100.0 * score_sum / len(gates), 1)

    open_gaps = [g for g in gates if g["status"] != "PASS"]
    open_gaps.sort(key=lambda g: (SEVERITY_RANK[g["severity"]], 0 if g["status"] == "FAIL" else 1, g["gate_id"]))

    critical_open = sum(1 for g in open_gaps if g["severity"] == "CRITICAL")
    major_open = sum(1 for g in open_gaps if g["severity"] == "MAJOR")
    minor_open = sum(1 for g in open_gaps if g["severity"] == "MINOR")

    return {
        "schema": "gait_robot_medical_cert_gap_audit_v1",
        "disclaimer": DISCLAIMER,
        "audit_context": {
            "markets": markets,
            "use_setting": use_setting,
            "impairment": impairment,
            "discovered_artifacts": paths,
        },
        "summary": {
            "total_gates": len(gates),
            "pass_count": pass_count,
            "partial_count": partial_count,
            "fail_count": fail_count,
            "readiness_score_pct": readiness_pct,
            "open_critical_gaps": critical_open,
            "open_major_gaps": major_open,
            "open_minor_gaps": minor_open,
            "submission_ready": (critical_open == 0 and major_open == 0 and fail_count == 0),
        },
        "gates": gates,
        "prioritized_remediation_plan": [
            {
                "priority_rank": idx + 1,
                "gate_id": g["gate_id"],
                "severity": g["severity"],
                "status": g["status"],
                "domain": g["domain"],
                "standard_clause": g["standard_clause"],
                "exact_design_changes": g["required_design_modifications"],
            }
            for idx, g in enumerate(open_gaps)
        ],
    }


def render_markdown_report(audit: dict[str, Any], title: str = "Medical Device Certification Gap Audit Report") -> str:
    """Render an executive-friendly Markdown report from audit JSON."""
    s = audit["summary"]
    ctx = audit["audit_context"]
    lines = [
        f"# {title}",
        "",
        f"> **Disclaimer:** {audit['disclaimer']}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| **Target Markets** | `{ctx['markets']}` |",
        f"| **Use Setting / Impairment** | `{ctx['use_setting']}` / `{ctx['impairment']}` |",
        f"| **Certification Readiness Score** | **`{s['readiness_score_pct']}%`** |",
        f"| **Gate Breakdown** | PASS `{s['pass_count']}` · PARTIAL `{s['partial_count']}` · FAIL `{s['fail_count']}` (of `{s['total_gates']}`) |",
        f"| **Open Gaps by Severity** | CRITICAL `{s['open_critical_gaps']}` · MAJOR `{s['open_major_gaps']}` · MINOR `{s['open_minor_gaps']}` |",
        f"| **Submission Ready?** | `{'YES' if s['submission_ready'] else 'NO — remediate CRITICAL/MAJOR gaps first'}` |",
        "",
        f"## {s['total_gates']}-Gate Compliance Matrix",
        "",
        "| Gate | Domain | Standard | Status | Severity | Observed Evidence |",
        "| :--- | :--- | :--- | :---: | :---: | :--- |",
    ]
    for g in audit["gates"]:
        ev = g["observed_evidence"].replace("|", "/")
        lines.append(
            f"| `{g['gate_id']}` | {g['domain']} | {g['standard_clause']} | **{g['status']}** | `{g['severity']}` | {ev} |"
        )

    lines.extend(["", "## Prioritized Design Modification Plan", ""])
    if not audit["prioritized_remediation_plan"]:
        lines.append(f"All {s['total_gates']} gates passed.")
    else:
        for item in audit["prioritized_remediation_plan"]:
            lines.append(
                f"### {item['priority_rank']}. [{item['severity']} / {item['status']}] `{item['gate_id']}` — {item['domain']} ({item['standard_clause']})"
            )
            for mod in item["exact_design_changes"]:
                lines.append(f"- {mod}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _demo_profiles() -> dict[str, Any]:
    prototype = {
        "electrical_spec": {
            "ip_rating": "IP54",
            "battery_pack": {"config": "15S2P", "iec_standard": "IEC 62133-2 + Smart BMS", "recommended_main_fuse_a": 15},
        },
        "fullstack_codesign": {
            "inputs": {"mass_kg": 100.0},
            "electrical_and_battery": {"pack_config": "15S4P", "main_fuse_a": 15},
            "pcb_and_driver": {"v_bus_v": 48.0},
        },
        "pcb_spec": {
            "bus_inputs": {"v_bus_v": 48.0},
            "isolation_iec60601_1": {"charger_interface": "2xMOPP medical-grade isolated charger"},
        },
        "pcb_thermal": {
            "level_walk_30min": {"t_skin_peak_c": 33.64},
            "high_ambient_35c_walk": {"t_skin_peak_c": 40.67},
        },
        "mujoco_3d": {"all_scenarios_ok": True},
        "vv_fmea": {"fmea": {"all_acceptable": True, "items": [{"hazard_id": f"H-0{i}"} for i in range(1, 5)]}, "hil_gate": {"gate_passed": True}},
        "rl_stress": {"stress_suite": {"all_passed": True}},
        "vision_design": {"bystander_face_privacy_ok": True},
        "ros2_vision": {"checks": {"cpp20_core_compile_and_run_ok": True}},
        "clinical_mcid": {"speed_10mwt": {"gain_m_s": 0.14}},
    }

    cert_ready = {
        **prototype,
        "electrical_spec": {
            "ip_rating": "IP54",
            "enclosure_ul94_v0": True,
            "battery_pack": {
                "config": "15S4P",
                "iec_standard": "IEC 62133-2 + Smart BMS",
                "recommended_main_fuse_a": 15,
                "iec62133_2_certified": True,
                "un38_3_certified": True,
            },
            "safety_chain": {"charger_interlock": True},
        },
        "vv_fmea": {
            "fmea": {"all_acceptable": True, "items": [{"hazard_id": f"H-{i:02d}"} for i in range(1, 17)]},
            "hil_gate": {"gate_passed": True},
        },
        "biocompatibility": {
            "iso_10993_5_cytotoxicity": True,
            "iso_10993_10_sensitization": True,
            "iso_10993_23_irritation": True,
        },
        "emc_lab": {
            "iec60601_1_dielectric_passed": True,
            "iec60601_1_2_passed": True,
            "emission_class": "Class B",
            "ul94_v0_certified": True,
        },
        "iec62304": {
            "sdp_complete": True,
            "traceability_matrix_complete": True,
            "soup_list_complete": True,
            "static_analysis_passed": True,
        },
        "cyber_524b": {"stride_threat_model": True, "signed_ota": True, "pen_test_passed": True},
        "sbom_cdx": {
            "bomFormat": "CycloneDX",
            "specVersion": "1.5",
            "components": [{"type": "library", "name": "FreeRTOS-Kernel", "version": "11.1.0"}],
        },
        "ai_pccp": {"weights_sha256_locked": True, "ood_validation_complete": True},
        "usability": {"summative_n_per_group": 15, "situation_awareness_multimodal": True, "zero_critical_use_errors": True},
        "qms": {"iso_13485_certified": True, "dhf_sted_gspr_complete": True},
        "ifu": {
            "dexa_bmd_contraindication": True,
            "ashworth_spasticity_limit": True,
            "udi_assigned": True,
            "supervision_level_labeled": True,
        },
        "clinical_protocol": {"irb_ind_ide_approved": True, "endpoints_defined": True},
        "iso5363_tests": {
            "joint_positional_error_deg": 1.2,
            "actuated_part_durability_cycles": 1_200_000,
            "support_system_durability_cycles": 1_200_000,
        },
        "biomech_interface": {
            "sustained_cuff_pressure_kpa": 3.4,
            "min_exposed_moving_gap_mm": 2.0,
            "rotating_joints_guarded": True,
            "acoustic_noise_dba": 58.0,
        },
        "functional_safety_sto": {
            "performance_level": "d",
            "iso13849_category": 3,
            "sto_channels": 2,
            "hardware_watchdog_ms": 5.0,
            "estop_latency_ms": 22.0,
        },
        "mech_fatigue": {
            "cycles_completed": 1_200_000,
            "mechanical_hard_stops_verified": True,
            "manual_egress_time_s": 22.0,
            "uses_3dp_thermoplastic_load_bearing": False,
            "static_sf_at_2p5bw": 3.15,
            "fatigue_sf_1e7": 2.02,
            "fea_3d_completed": True,
            "dummy_static_2p5bw_passed": True,
        },
    }

    return {
        "prototype_100kg_sci": audit_robot_design(prototype, markets="all", use_setting="hospital_rehab", impairment="complete_sci"),
        "cert_ready_submission_candidate": audit_robot_design(cert_ready, markets="all", use_setting="personal_home", impairment="complete_sci"),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Audit a gait-robot project directory or JSON spec for medical certification gaps.")
    p.add_argument("--project-dir", default="", help="Path to generated robot project directory")
    p.add_argument("--spec-json", default="", help="Optional standalone JSON dict mapping artifact keys to payloads")
    p.add_argument("--markets", default="all", help="MFDS, FDA, EU_MDR, comma-separated, or 'all'")
    p.add_argument("--use-setting", choices=("hospital_rehab", "personal_home"), default="hospital_rehab")
    p.add_argument("--impairment", choices=("complete_sci", "incomplete_qdd", "soft_exosuit"), default="complete_sci")
    p.add_argument("--demo", action="store_true", help="Run built-in prototype vs cert-ready comparison")
    p.add_argument("--out", default="", help="Optional output JSON report path")
    p.add_argument("--md-out", default="", help="Optional output Markdown report path")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        result = _demo_profiles()
        print(json.dumps({
            k: v["summary"] for k, v in result.items()
        }, indent=2, ensure_ascii=False))
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return

    if args.project_dir:
        artifacts, paths = collect_project_artifacts(args.project_dir)
        title = f"Medical Device Certification Gap Audit — {Path(args.project_dir).name}"
    elif args.spec_json:
        loaded = _safe_load_json(Path(args.spec_json))
        if not isinstance(loaded, dict):
            raise SystemExit(f"Failed to load JSON object from {args.spec_json}")
        artifacts, paths = loaded, {k: args.spec_json for k in loaded}
        title = f"Medical Device Certification Gap Audit — {Path(args.spec_json).name}"
    else:
        raise SystemExit("Provide --project-dir, --spec-json, or --demo.")

    audit = audit_robot_design(
        artifacts,
        artifact_paths=paths,
        markets=args.markets,
        use_setting=args.use_setting,
        impairment=args.impairment,
    )

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote gap audit JSON to {out_path}")

    if args.md_out:
        md_path = Path(args.md_out)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_markdown_report(audit, title=title), encoding="utf-8")
        print(f"Wrote gap audit Markdown report to {md_path}")

    if not args.out and not args.md_out:
        print(json.dumps(audit, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
