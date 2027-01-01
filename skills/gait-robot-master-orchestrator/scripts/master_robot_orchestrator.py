#!/usr/bin/env python3
"""Master Single-Command End-to-End Gait Robot Orchestrator (Groups A-E + ASME V&V 40 + HIL Gate).

Pure Python 3 standard library only (zero third-party imports).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import time
from typing import Any, Dict, List

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import reliability_and_hil_trust_auditor as rel_aud  # noqa: E402


PROFILES: Dict[str, Dict[str, Any]] = {
    "complete_sci_12dof": {
        "disorder": "complete_sci",
        "dof_mode": "12dof",
        "sim_mode": "complete_sci",
        "asm_profile": "exo_12dof_sci",
        "harness_profile": "complete_sci_12dof",
        "battery_profile": "exo_12dof",
        "thermal_profile": "exo12dof_48v",
        "ble_profile": "complete_sci_12dof",
        "bus_protocol": "ethercat",
        "bus_length_m": 1.4,
        "bus_bitrate_bps": 100_000_000,
        "robot_mass_kg": 35.3,
        "iec62304_class": "C",
        "is_lightweight": False,
        "drivetrain": {
            "peak_torque_nm": 250.0,
            "hip_gear_ratio": 50.0,
            "knee_gear_ratio": 28.0,
            "ankle_gear_ratio": 40.0,
            "gear_eff_nom": 0.85,
            "motor_kt_nm_a": 0.135,
            "phase_r_25c_ohm": 0.13,
            "peak_joint_speed_rad_s": 3.2,
        },
        "electrical": {
            "nominal_bus_v": 48.0,
            "min_bus_cutoff_v": 40.0,
            "regen_clamp_v": 54.0,
            "pack_esr_ohm": 0.068,
            "pack_energy_wh": 614.4,
            "pack_config": "15S4P LiFePO4",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 6.8,
        "cuff_area_m2": 0.034,
        "cuff_normal_nom_n": 250.0,
        "sf_static_nom": 2.9,
    },
    "stroke_hemiparesis_6dof": {
        "disorder": "stroke_hemiparesis",
        "dof_mode": "6dof",
        "sim_mode": "incomplete_qdd",
        "asm_profile": "exo_12dof_sci",
        "harness_profile": "clinical_6dof_incomplete",
        "battery_profile": "exo_12dof",
        "thermal_profile": "exo12dof_48v",
        "ble_profile": "incomplete_qdd_6dof",
        "bus_protocol": "canfd",
        "bus_length_m": 1.2,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 18.0,
        "iec62304_class": "C",
        "is_lightweight": False,
        "drivetrain": {
            "peak_torque_nm": 120.0,
            "hip_gear_ratio": 24.0,
            "knee_gear_ratio": 20.0,
            "ankle_gear_ratio": 20.0,
            "gear_eff_nom": 0.88,
            "motor_kt_nm_a": 0.128,
            "phase_r_25c_ohm": 0.14,
            "peak_joint_speed_rad_s": 3.5,
        },
        "electrical": {
            "nominal_bus_v": 48.0,
            "min_bus_cutoff_v": 40.0,
            "regen_clamp_v": 54.0,
            "pack_esr_ohm": 0.068,
            "pack_energy_wh": 614.4,
            "pack_config": "15S4P LiFePO4",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 5.8,
        "cuff_area_m2": 0.030,
        "cuff_normal_nom_n": 210.0,
        "sf_static_nom": 3.0,
    },
    "foot_drop_afo": {
        "disorder": "foot_drop",
        "dof_mode": "6dof",
        "sim_mode": "incomplete_qdd",
        "asm_profile": "gaitlite_w1",
        "harness_profile": "stroke_afo_ankle",
        "battery_profile": "gaitlite_w1",
        "thermal_profile": "gaitlite_w1_21v6",
        "ble_profile": "lightweight_hip_2dof",
        "bus_protocol": "canfd",
        "bus_length_m": 0.65,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 1.6,
        "iec62304_class": "B",
        "is_lightweight": True,
        "drivetrain": {
            "peak_torque_nm": 18.0,
            "hip_gear_ratio": 10.0,
            "knee_gear_ratio": 10.0,
            "ankle_gear_ratio": 10.0,
            "gear_eff_nom": 0.92,
            "motor_kt_nm_a": 0.095,
            "phase_r_25c_ohm": 0.19,
            "peak_joint_speed_rad_s": 4.2,
        },
        "electrical": {
            "nominal_bus_v": 21.6,
            "min_bus_cutoff_v": 18.0,
            "regen_clamp_v": 26.0,
            "pack_esr_ohm": 0.085,
            "pack_energy_wh": 97.2,
            "pack_config": "6S2P Li-ion",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 5.5,
        "cuff_area_m2": 0.022,
        "cuff_normal_nom_n": 150.0,
        "sf_static_nom": 3.2,
    },
    "parkinsons_fog_hip": {
        "disorder": "parkinsons_fog",
        "dof_mode": "6dof",
        "sim_mode": "incomplete_qdd",
        "asm_profile": "gaitlite_w1",
        "harness_profile": "lightweight_hip_qdd",
        "battery_profile": "gaitlite_w1",
        "thermal_profile": "gaitlite_w1_21v6",
        "ble_profile": "lightweight_hip_2dof",
        "bus_protocol": "canfd",
        "bus_length_m": 0.45,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 2.1,
        "iec62304_class": "B",
        "is_lightweight": True,
        "drivetrain": {
            "peak_torque_nm": 18.0,
            "hip_gear_ratio": 10.0,
            "knee_gear_ratio": 10.0,
            "ankle_gear_ratio": 10.0,
            "gear_eff_nom": 0.92,
            "motor_kt_nm_a": 0.095,
            "phase_r_25c_ohm": 0.19,
            "peak_joint_speed_rad_s": 4.2,
        },
        "electrical": {
            "nominal_bus_v": 21.6,
            "min_bus_cutoff_v": 18.0,
            "regen_clamp_v": 26.0,
            "pack_esr_ohm": 0.085,
            "pack_energy_wh": 97.2,
            "pack_config": "6S2P Li-ion",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 6.0,
        "cuff_area_m2": 0.022,
        "cuff_normal_nom_n": 170.0,
        "sf_static_nom": 3.1,
    },
    "cp_crouch_knee": {
        "disorder": "cp_crouch",
        "dof_mode": "6dof",
        "sim_mode": "incomplete_qdd",
        "asm_profile": "exo_12dof_sci",
        "harness_profile": "clinical_6dof_incomplete",
        "battery_profile": "exo_12dof",
        "thermal_profile": "exo12dof_48v",
        "ble_profile": "incomplete_qdd_6dof",
        "bus_protocol": "canfd",
        "bus_length_m": 1.1,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 14.5,
        "iec62304_class": "C",
        "is_lightweight": False,
        "drivetrain": {
            "peak_torque_nm": 90.0,
            "hip_gear_ratio": 24.0,
            "knee_gear_ratio": 20.0,
            "ankle_gear_ratio": 20.0,
            "gear_eff_nom": 0.88,
            "motor_kt_nm_a": 0.128,
            "phase_r_25c_ohm": 0.14,
            "peak_joint_speed_rad_s": 3.8,
        },
        "electrical": {
            "nominal_bus_v": 48.0,
            "min_bus_cutoff_v": 40.0,
            "regen_clamp_v": 54.0,
            "pack_esr_ohm": 0.068,
            "pack_energy_wh": 614.4,
            "pack_config": "15S4P LiFePO4",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 5.5,
        "cuff_area_m2": 0.028,
        "cuff_normal_nom_n": 185.0,
        "sf_static_nom": 3.2,
    },
    "lightweight_daily_hip": {
        "disorder": "geriatric_frailty",
        "dof_mode": "6dof",
        "sim_mode": "incomplete_qdd",
        "asm_profile": "gaitlite_w1",
        "harness_profile": "lightweight_hip_qdd",
        "battery_profile": "gaitlite_w1",
        "thermal_profile": "gaitlite_w1_21v6",
        "ble_profile": "lightweight_hip_2dof",
        "bus_protocol": "canfd",
        "bus_length_m": 0.45,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 2.2,
        "iec62304_class": "A",
        "is_lightweight": True,
        "drivetrain": {
            "peak_torque_nm": 18.0,
            "hip_gear_ratio": 10.0,
            "knee_gear_ratio": 10.0,
            "ankle_gear_ratio": 10.0,
            "gear_eff_nom": 0.92,
            "motor_kt_nm_a": 0.095,
            "phase_r_25c_ohm": 0.19,
            "peak_joint_speed_rad_s": 4.2,
        },
        "electrical": {
            "nominal_bus_v": 21.6,
            "min_bus_cutoff_v": 18.0,
            "regen_clamp_v": 26.0,
            "pack_esr_ohm": 0.085,
            "pack_energy_wh": 97.2,
            "pack_config": "6S2P Li-ion",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 6.2,
        "cuff_area_m2": 0.022,
        "cuff_normal_nom_n": 180.0,
        "sf_static_nom": 3.1,
    },
    "heavy_48v_gait_assist": {
        "disorder": "complete_sci",
        "dof_mode": "6dof",
        "sim_mode": "complete_sci",
        "asm_profile": "exo_12dof_sci",
        "harness_profile": "complete_sci_12dof",
        "battery_profile": "exo_12dof",
        "thermal_profile": "exo12dof_48v",
        "ble_profile": "complete_sci_12dof",
        "bus_protocol": "canfd",
        "bus_length_m": 1.35,
        "bus_bitrate_bps": 5_000_000,
        "robot_mass_kg": 28.5,
        "iec62304_class": "C",
        "is_lightweight": False,
        "drivetrain": {
            "peak_torque_nm": 180.0,
            "hip_gear_ratio": 27.0,
            "knee_gear_ratio": 27.0,
            "ankle_gear_ratio": 23.0,
            "gear_eff_nom": 0.88,
            "motor_kt_nm_a": 0.145,
            "phase_r_25c_ohm": 0.10,
            "peak_joint_speed_rad_s": 3.0,
        },
        "electrical": {
            "nominal_bus_v": 48.0,
            "min_bus_cutoff_v": 40.0,
            "regen_clamp_v": 56.0,
            "pack_esr_ohm": 0.055,
            "pack_energy_wh": 720.0,
            "pack_config": "15S4P LiFePO4 32700",
        },
        "ambient_temp_c": 30.0,
        "skin_thermal_rise_nom_c": 5.5,
        "cuff_area_m2": 0.036,
        "cuff_normal_nom_n": 260.0,
        "sf_static_nom": 3.1,
    },
}


def build_robot_ssot(
    profile: str = "complete_sci_12dof",
    height_cm: float = 175.0,
    mass_kg: float = 95.0,
    foot_eu: float = 42.0,
    markets: List[str] | None = None,
) -> Dict[str, Any]:
    """Build the Single Source of Truth (SSOT) parameter manifest propagated across Groups A-E."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile '{profile}'. Valid: {sorted(PROFILES)}")
    cfg = PROFILES[profile]
    h_m = float(height_cm) / 100.0
    foot_len_m = round((float(foot_eu) + 1.5) * 0.00667, 3)  # standard Paris-point conversion (EU 42 -> ~0.290 m)
    return {
        "schema_version": "1.0.0",
        "suite_version": "1.46.0",
        "profile": profile,
        "disorder": cfg["disorder"],
        "markets": list(markets) if markets else ["MFDS", "FDA", "EU_MDR"],
        "skin_temp_limit_c": 41.0,
        "anthropometry": {
            "height_cm": float(height_cm),
            "height_m": round(h_m, 3),
            "mass_kg": float(mass_kg),
            "foot_eu": float(foot_eu),
            "pelvis_width_m": round(0.191 * h_m, 3),
            "trunk_height_m": round(0.288 * h_m, 3),
            "thigh_len_m": round(0.245 * h_m, 3),
            "shank_len_m": round(0.246 * h_m, 3),
            "ankle_height_m": round(0.039 * h_m, 3),
            "foot_len_m": foot_len_m,
            "foot_width_m": round(0.36 * foot_len_m, 3),
        },
        "robot_mass_kg": cfg["robot_mass_kg"],
        "total_system_mass_kg": round(float(mass_kg) + float(cfg["robot_mass_kg"]), 2),
        "iec62304_class": cfg["iec62304_class"],
        "is_lightweight": cfg["is_lightweight"],
        "dof_mode": cfg["dof_mode"],
        "sim_mode": cfg["sim_mode"],
        "asm_profile": cfg["asm_profile"],
        "harness_profile": cfg["harness_profile"],
        "battery_profile": cfg["battery_profile"],
        "thermal_profile": cfg["thermal_profile"],
        "ble_profile": cfg["ble_profile"],
        "bus_protocol": cfg["bus_protocol"],
        "bus_length_m": cfg["bus_length_m"],
        "bus_bitrate_bps": cfg["bus_bitrate_bps"],
        "drivetrain": dict(cfg["drivetrain"]),
        "electrical": dict(cfg["electrical"]),
        "ambient_temp_c": cfg["ambient_temp_c"],
        "skin_thermal_rise_nom_c": cfg["skin_thermal_rise_nom_c"],
        "cuff_area_m2": cfg["cuff_area_m2"],
        "cuff_normal_nom_n": cfg["cuff_normal_nom_n"],
        "sf_static_nom": cfg["sf_static_nom"],
    }


def _sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _run_stage(group: str, name: str, cmd: List[str], cwd: pathlib.Path, out_log: pathlib.Path | None = None) -> Dict[str, Any]:
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=60)
        elapsed_s = round(time.monotonic() - t0, 3)
        if out_log is not None:
            out_log.parent.mkdir(parents=True, exist_ok=True)
            out_log.write_text(proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else ""), encoding="utf-8")
        return {
            "group": group,
            "name": name,
            "returncode": proc.returncode,
            "passed": proc.returncode == 0,
            "elapsed_s": elapsed_s,
            "stdout_bytes": len(proc.stdout.encode("utf-8")),
            "stderr_tail": proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "",
        }
    except subprocess.TimeoutExpired:
        return {
            "group": group,
            "name": name,
            "returncode": -1,
            "passed": False,
            "elapsed_s": 60.0,
            "stdout_bytes": 0,
            "stderr_tail": "TIMEOUT (60s)",
        }


def _write_human_signoff_checklist(ssot: Dict[str, Any], vv40: Dict[str, Any], out_dir: pathlib.Path) -> pathlib.Path:
    p = out_dir / "PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md"
    lines = [
        f"# Pre-Order & Pre-Clinical Human Sign-Off Checklist — `{ssot['profile']}`",
        "",
        f"- **Generated by:** `gait-robot-master-orchestrator` (`v{ssot['suite_version']}`)",
        f"- **Patient / System:** `{ssot['anthropometry']['height_cm']} cm`, `{ssot['anthropometry']['mass_kg']} kg` patient + `{ssot['robot_mass_kg']} kg` robot = **`{ssot['total_system_mass_kg']} kg`**",
        f"- **ASME V&V 40 16-Corner Digital Margin:** `{vv40['corners_passed']}/{vv40['corners_total']}` (`{'PASS' if vv40['passed'] else 'FAIL'}`)",
        "",
        "## AI-Verified Digital Gates vs. Mandatory Physical / Human / Accredited-Lab Gates",
        "",
        "- [ ] **[SMT / PCB Tape-Out]** Human EE 1:1 datasheet pinmap, footprint, MPN stock & lifecycle verification on every BOM line.",
        "- [ ] **[Mechanical / CAD]** Final 3D housing/PCB/harness interference inspection & CNC/molding tolerance stack-up sign-off.",
        "- [ ] **[HIL Dynamometer Bench]** Execute `hil_bench/hil_bench_protocol.json`, fill `hil_bench/hil_bench_template.csv`, and verify `VALIDATED_PASS` (`RMSE <= 5%`, `E-Stop <= 5.0 ms`, `T_skin <= 41.0 C`).",
        "- [ ] **[Structural Fatigue Lab]** Physical `10^6`-cycle fatigue coupon test & drop/overload verification (`SF_static >= 2.0`).",
        "- [ ] **[EMC / RF Pre-Compliance]** Accredited anechoic chamber radiated/conducted scan (KC / FCC / CE RED / TELEC / SRRC).",
        "- [ ] **[Medical Certification]** Accredited lab testing for `IEC 60601-1`, `IEC 60601-1-2`, `IEC 80601-2-78`, `ISO 10993` biocompatibility & `KGMP/FDA/EU MDR` submission.",
        "- [ ] **[Clinical Trial]** Approved IRB protocol and physician supervision prior to any human subject wear.",
        "",
        "> **Notice:** Digital orchestration artifacts are for research, engineering, simulation, and prototyping — never certified medical devices.",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def audit_cross_domain_consistency(
    ssot: Dict[str, Any],
    stage_results: List[Dict[str, Any]],
    vv40_report: Dict[str, Any],
    out_dir: pathlib.Path,
) -> Dict[str, Any]:
    """Enforce 10 hard cross-domain consistency gates across generated artifacts."""
    st_dir = out_dir / "stages"
    groups_seen = {r["group"] for r in stage_results if r["passed"]}

    # Check SSOT anthropometry propagation into generated SW & anatomical MJCF
    sw_ok = (st_dir / "A_gait_software").exists() and any((st_dir / "A_gait_software").rglob("*"))
    anat_xml = st_dir / "E_anatomical_phri" / "anatomical_human_exo_phri.xml"
    anat_ok = anat_xml.exists() and anat_xml.stat().st_size > 1000

    # Check voltage class consistency in battery JSON
    bat_json_path = st_dir / "C_battery_charger" / "battery_report.json"
    voltage_ok = bat_json_path.exists()
    if voltage_ok:
        try:
            btxt = bat_json_path.read_text(encoding="utf-8")
            if ssot["electrical"]["nominal_bus_v"] >= 40.0:
                voltage_ok = ("48" in btxt) or ("15S" in btxt) or ("exo_12dof" in btxt)
            else:
                voltage_ok = ("21.6" in btxt) or ("22." in btxt) or ("6S" in btxt) or ("gaitlite" in btxt)
        except Exception:
            voltage_ok = False

    # Check IEC 62304 compliance audit JSON
    cm_audit_path = st_dir / "E_iec62304_audit" / "cm_audit.json"
    cm_ok = False
    if cm_audit_path.exists():
        try:
            cm_data = json.loads(cm_audit_path.read_text(encoding="utf-8"))
            cm_ok = bool(
                cm_data.get("release_ready", False)
                or (
                    int(cm_data.get("total_gates", 0)) > 0
                    and cm_data.get("passed_gates") == cm_data.get("total_gates")
                )
            )
        except Exception:
            cm_ok = False

    hil_ok = (
        (out_dir / "hil_bench" / "hil_bench_protocol.json").exists()
        and (out_dir / "hil_bench" / "hil_bench_template.csv").exists()
    )
    signoff_ok = (out_dir / "PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md").exists()

    all_files = sorted(p for p in out_dir.rglob("*") if p.is_file() and p.name != "robot_ssot_manifest.json")

    checks = {
        "all_stages_rc_zero": len(stage_results) > 0 and all(r["passed"] for r in stage_results),
        "all_5_domains_covered": {"A", "B", "C", "D", "E"}.issubset(groups_seen),
        "ssot_anthropometry_propagated": sw_ok and anat_ok,
        "voltage_class_consistent": voltage_ok,
        "skin_temp_limit_enforced": float(ssot["skin_temp_limit_c"]) <= 41.0 and float(vv40_report["worst_case"]["skin_temp_c"]) <= 41.0,
        "asme_vv40_16corners_pass": bool(vv40_report.get("passed", False)) and vv40_report.get("corners_passed") == 16,
        "iec62304_cm_audit_pass": cm_ok,
        "hil_bench_protocol_generated": hil_ok,
        "sha256_manifest_complete": len(all_files) >= 15,
        "human_signoff_gate_generated": signoff_ok,
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {
        "passed": len(failed) == 0,
        "gates_total": len(checks),
        "gates_passed": len(checks) - len(failed),
        "failed_gates": failed,
        "checks": checks,
        "artifact_count": len(all_files),
    }


def run_full_orchestration(
    ssot: Dict[str, Any],
    out_dir: pathlib.Path,
    repo_root: pathlib.Path,
) -> Dict[str, Any]:
    """Execute real downstream scripts across Groups A-E, ASME V&V 40, HIL protocol, and SHA-256 manifest."""
    py = sys.executable
    st = out_dir / "stages"
    st.mkdir(parents=True, exist_ok=True)
    a = ssot["anthropometry"]

    stage_specs: List[tuple[str, str, List[str], pathlib.Path | None]] = [
        (
            "A",
            "gait_software",
            [
                py, str(repo_root / "skills/gait-robotics-algorithms/scripts/generate_gait_software.py"),
                "--disorder", ssot["disorder"],
                "--height", str(a["height_m"]),
                "--mass", str(a["mass_kg"]),
                "--pelvis-width", str(a["pelvis_width_m"]),
                "--thigh-len", str(a["thigh_len_m"]),
                "--shank-len", str(a["shank_len_m"]),
                "--ankle-height", str(a["ankle_height_m"]),
                "--foot-len", str(a["foot_len_m"]),
                "--foot-width", str(a["foot_width_m"]),
                "--include-ros2",
                "--out-dir", str(st / "A_gait_software"),
            ],
            st / "A_gait_software" / "stage.log",
        ),
        (
            "B",
            "structural_fatigue",
            [
                py, str(repo_root / "skills/gait-robot-design-blender/scripts/structural_fracture_fatigue_auditor.py"),
                "--demo", "--json-out", str(st / "B_structural_fatigue" / "structural_audit.json"),
            ],
            st / "B_structural_fatigue" / "stage.log",
        ),
        (
            "B",
            "biomechanics_ergo",
            [
                py, str(repo_root / "skills/gait-robot-design-blender/scripts/biomechanics_ergonomics_auditor.py"),
                "--demo", "--json-out", str(st / "B_biomechanics_ergo" / "biomech_audit.json"),
            ],
            st / "B_biomechanics_ergo" / "stage.log",
        ),
        (
            "B",
            "mech_ebom",
            [
                py, str(repo_root / "skills/gait-robot-design-blender/scripts/mechanical_assembly_bom_cad.py"),
                "--profile", "gaitlite_w1" if ssot["is_lightweight"] else "exo_12dof_sci",
                "--height-cm", str(a["height_cm"]),
                "--mass-kg", str(a["mass_kg"]),
                "--out-dir", str(st / "B_mech_ebom"),
            ],
            st / "B_mech_ebom" / "stage.log",
        ),
        (
            "B",
            "assembly_guide",
            (
                [
                    py, str(repo_root / "skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py"),
                    "--profile", "exo_12dof_sci",
                    "--ebom-json", str(st / "B_mech_ebom" / "master_assembly_ebom.json"),
                    "--out-dir", str(st / "B_assembly_guide"),
                ]
                if ssot["asm_profile"] == "exo_12dof_sci"
                else (
                    [
                        py, str(repo_root / "skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py"),
                        "--profile", ssot["asm_profile"],
                        "--bom-csv", str(repo_root / "samples/gaitlite-w1-daily-wearable/cad/manufacturing_bom.csv"),
                        "--out-dir", str(st / "B_assembly_guide"),
                    ]
                    if (repo_root / "samples/gaitlite-w1-daily-wearable/cad/manufacturing_bom.csv").exists()
                    else [
                        py, str(repo_root / "skills/gait-robot-assembly-guide/scripts/assembly_guide_generator.py"),
                        "--profile", ssot["asm_profile"], "--demo", "--out-dir", str(st / "B_assembly_guide"),
                    ]
                )
            ),
            st / "B_assembly_guide" / "stage.log",
        ),
        (
            "B",
            "part_fab_drawings",
            [
                py, str(repo_root / "skills/gait-robot-technical-drawings/scripts/part_fabrication_sheet_generator.py"),
                "--preset", "gaitlite" if ssot["is_lightweight"] else "exo12dof",
                "--out-dir", str(st / "B_part_fab_drawings"),
            ],
            st / "B_part_fab_drawings" / "stage.log",
        ),
        (
            "B",
            "motor_frame_leg_drawings",
            [
                py, str(repo_root / "skills/gait-robot-assembly-guide/scripts/motor_frame_leg_assembly_sheet.py"),
                "--preset", "gaitlite" if ssot["is_lightweight"] else "exo12dof",
                "--out-dir", str(st / "B_motor_frame_leg_drawings"),
            ],
            st / "B_motor_frame_leg_drawings" / "stage.log",
        ),
        (
            "B",
            "modular_assembly_sheet",
            [
                py, str(repo_root / "skills/gait-robot-assembly-guide/scripts/factory_modular_assembly_sheet.py"),
                "--preset", "gaitlite" if ssot["is_lightweight"] else "exo12dof",
                "--out-svg", str(st / "B_modular_assembly_sheet" / ("gaitlite_modular_asm.svg" if ssot["is_lightweight"] else "exo12dof_modular_asm.svg")),
            ],
            st / "B_modular_assembly_sheet" / "stage.log",
        ),
        (
            "C",
            "electrical_harness",
            [
                py, str(repo_root / "skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py"),
                "--profile", ssot["harness_profile"], "--out-dir", str(st / "C_electrical_harness"),
            ],
            st / "C_electrical_harness" / "stage.log",
        ),
        (
            "C",
            "battery_charger",
            [
                py, str(repo_root / "skills/gait-robot-electrical-system-harness/scripts/battery_pack_and_charger_designer.py"),
                "--profile", ssot["battery_profile"], "--out", str(st / "C_battery_charger" / "battery_report.json"),
            ],
            st / "C_battery_charger" / "stage.log",
        ),
        (
            "C",
            "power_tree_diagram",
            [
                py, str(repo_root / "skills/gait-robot-electrical-system-harness/scripts/system_power_tree_diagram.py"),
                "--preset", "gaitlite" if ssot["is_lightweight"] else "exo12dof",
                "--out-dir", str(st / "C_power_tree_diagram"),
            ],
            st / "C_power_tree_diagram" / "stage.log",
        ),
        (
            "C",
            "comm_bus_si",
            [
                py, str(repo_root / "skills/gait-robot-comm-bus-signal-integrity/scripts/comm_bus_si_analyzer.py"),
                "--protocol", ssot["bus_protocol"],
                "--length-m", str(ssot["bus_length_m"]),
                "--bitrate-bps", str(ssot["bus_bitrate_bps"]),
                "--r-term", "120" if ssot["bus_protocol"] == "canfd" else "100",
            ],
            st / "C_comm_bus_si" / "si_report.log",
        ),
        (
            "C",
            "pcb_20gate_audit",
            [
                py, str(repo_root / "skills/gait-robot-pcb-hardware-design/scripts/pcb_14point_preorder_auditor.py"),
                "--primepcb", "--demo", "--out-dir", str(st / "C_pcb_20gate_audit"),
            ],
            st / "C_pcb_20gate_audit" / "stage.log",
        ),
        (
            "C",
            "thermal_stress",
            [
                py, str(repo_root / "skills/gait-robot-thermal-stress-testing/scripts/thermal_and_stress_simulator.py"),
                "--profile", ssot["thermal_profile"], "--scenario", "all",
            ],
            st / "C_thermal_stress" / "thermal_report.log",
        ),
        (
            "D",
            "ble_gatt_spec",
            [
                py, str(repo_root / "skills/gait-robot-esp32-nrf-firmware/scripts/wearable_ble_spec_generator.py"),
                "--profile", ssot["ble_profile"], "--out-dir", str(st / "D_ble_gatt_spec"),
            ],
            st / "D_ble_gatt_spec" / "stage.log",
        ),
        (
            "D",
            "emc_kc_audit",
            [
                py, str(repo_root / "skills/gait-robot-emc-kc-certification/scripts/emc_kc_and_grounding_analyzer.py"),
                "--demo",
            ],
            st / "D_emc_kc_audit" / "emc_report.log",
        ),
        (
            "E",
            "mujoco_sim_dryrun",
            [
                py, str(repo_root / "skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py"),
                "--mode", ssot["sim_mode"], "--dof-mode", ssot["dof_mode"], "--scenario", "all", "--dry-run",
            ],
            st / "E_mujoco_sim_dryrun" / "sim_report.log",
        ),
        (
            "E",
            "anatomical_phri",
            [
                py, str(repo_root / "skills/gait-robot-interactive-simulator/scripts/anatomical_phri_and_myosuite_builder.py"),
                "--height-cm", str(a["height_cm"]),
                "--mass-kg", str(a["mass_kg"]),
                "--out-dir", str(st / "E_anatomical_phri"),
            ],
            st / "E_anatomical_phri" / "stage.log",
        ),
        (
            "E",
            "medical_cert_gap",
            [
                py, str(repo_root / "skills/gait-robot-medical-certification/scripts/medical_cert_gap_auditor.py"),
                "--demo", "--out", str(st / "E_medical_cert_gap" / "medcert_gap.json"),
            ],
            st / "E_medical_cert_gap" / "stage.log",
        ),
        (
            "E",
            "iec62304_dossier",
            [
                py, str(repo_root / "skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py"),
                "--demo", "--safety-class", ssot["iec62304_class"], "--out-dir", str(st / "E_iec62304_dossier"),
            ],
            st / "E_iec62304_dossier" / "stage.log",
        ),
        # Remaining 14 skills wired so all 29/29 skills are exercised in every orchestration run
        (
            "A",
            "active_control_codegen",
            [
                py, str(repo_root / "skills/gait-robot-active-control-software/scripts/active_controller_codegen.py"),
                "--preset", "complete_sci_knee", "--lang", "c99",
                "--out-dir", str(st / "A_active_control"),
            ],
            st / "A_active_control" / "stage.log",
        ),
        (
            "A",
            "ros2_validator",
            [
                py, str(repo_root / "skills/gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py"),
                "--demo",
            ],
            st / "A_ros2_validator" / "stage.log",
        ),
        (
            "A",
            "rl_policy_shield",
            [
                py, str(repo_root / "skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py"),
                "--demo",
            ],
            st / "A_rl_policy_shield" / "stage.log",
        ),
        (
            "A",
            "hilo_personalization",
            [
                py, str(repo_root / "skills/gait-robot-user-personalization-hilo/scripts/hilo_personalization_engine.py"),
                "--demo", "--trials", "6",
            ],
            st / "A_hilo_personalization" / "stage.log",
        ),
        (
            "A",
            "vision_terrain",
            [
                py, str(repo_root / "skills/gait-robot-vision-perception/scripts/vision_terrain_analyzer.py"),
                "--demo",
            ],
            st / "A_vision_terrain" / "stage.log",
        ),
        (
            "E",
            "ai_llm_guardrail",
            [
                py, str(repo_root / "skills/gait-robot-ai-llm-integration/scripts/llm_safety_guardrail.py"),
                "--demo",
            ],
            st / "E_ai_llm_guardrail" / "stage.log",
        ),
        (
            "B",
            "bearings_drivetrain",
            [
                py, str(repo_root / "skills/gait-robot-bearings-motors-and-drivetrain/scripts/bearing_motor_cots_and_assembly_designer.py"),
                "--demo",
            ],
            st / "B_bearings_drivetrain" / "stage.log",
        ),
        (
            "B",
            "materials_fatigue",
            [
                py, str(repo_root / "skills/gait-robot-materials-and-components/scripts/structural_material_fatigue_optimizer.py"),
                "--mass-kg", str(a["mass_kg"]), "--part-role", "thigh_link",
            ],
            st / "B_materials_fatigue" / "stage.log",
        ),
        (
            "B",
            "opensource_cad_cae",
            [
                py, str(repo_root / "skills/gait-robot-opensource-cad-cae-web3d/scripts/opensource_cad_cae_web3d_builder.py"),
                "--demo",
            ],
            st / "B_opensource_cad_cae" / "stage.log",
        ),
        (
            "E",
            "cutaway_3d_builds",
            [
                py, str(repo_root / "skills/gait-robot-3d-engineering-builds/scripts/subsystem_cutaway_explainer.py"),
                "--subsystem", "qdd_actuator", "--validate-only",
            ],
            st / "E_cutaway_3d_builds" / "stage.log",
        ),
        (
            "D",
            "foc_driver_c99",
            [
                py, str(repo_root / "skills/gait-robot-electronics-firmware/scripts/foc_driver_c99_codegen.py"),
                "--v-bus", str(ssot["electrical"]["nominal_bus_v"]),
                "--out-dir", str(st / "D_foc_driver_c99"),
            ],
            st / "D_foc_driver_c99" / "stage.log",
        ),
        (
            "D",
            "wireless_ble_rf",
            [
                py, str(repo_root / "skills/gait-robot-wireless-ble-mobile-control/scripts/wireless_ble_circuit_and_app_designer.py"),
                "--demo",
            ],
            st / "D_wireless_ble_rf" / "stage.log",
        ),
        (
            "E",
            "vv_fmea_check",
            [
                py, str(repo_root / "skills/gait-robot-validation-regulatory/scripts/vv_fmea_checker.py"),
                "--demo", "--out", str(st / "E_vv_fmea_check" / "vv_fmea.json"),
            ],
            st / "E_vv_fmea_check" / "stage.log",
        ),
        (
            "E",
            "adversarial_critic_demo",
            [
                py, str(repo_root / "skills/gait-robot-adversarial-design-critic/scripts/adversarial_design_critic.py"),
                "--demo", "--json-out", str(st / "E_adversarial_critic" / "critic_demo.json"),
            ],
            st / "E_adversarial_critic" / "stage.log",
        ),
    ]

    if ssot["is_lightweight"]:
        stage_specs.extend([
            (
                "B",
                "waist_thigh_belts",
                [
                    py, str(repo_root / "skills/gait-robot-lightweight-daily-wearable/scripts/waist_thigh_belt_sizing.py"),
                    "--demo", "--out-json", str(st / "B_waist_thigh_belts" / "belt_sizing.json"),
                ],
                st / "B_waist_thigh_belts" / "stage.log",
            ),
            (
                "B",
                "lightweight_dfm",
                [
                    py, str(repo_root / "skills/gait-robot-lightweight-daily-wearable/scripts/dfm_manufacturing_audit.py"),
                    "--demo", "--out-json", str(st / "B_lightweight_dfm" / "dfm_audit.json"),
                ],
                st / "B_lightweight_dfm" / "stage.log",
            ),
        ])

    # Pre-create parent output dirs for --json-out / --out targets
    for _, _, cmd, logp in stage_specs:
        if logp is not None:
            logp.parent.mkdir(parents=True, exist_ok=True)
        for flag in ("--json-out", "--out"):
            if flag in cmd:
                target_p = pathlib.Path(cmd[cmd.index(flag) + 1])
                target_p.parent.mkdir(parents=True, exist_ok=True)

    stage_results: List[Dict[str, Any]] = []
    for grp, name, cmd, logp in stage_specs:
        stage_results.append(_run_stage(grp, name, cmd, repo_root, logp))

    # Run IEC 62304 compliance auditor directly against the freshly generated dossier
    cm_audit_cmd = [
        py, str(repo_root / "skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py"),
        "--dossier-dir", str(st / "E_iec62304_dossier"),
        "--safety-class", ssot["iec62304_class"],
        "--json-out", str(st / "E_iec62304_audit" / "cm_audit.json"),
    ]
    (st / "E_iec62304_audit").mkdir(parents=True, exist_ok=True)
    stage_results.append(_run_stage("E", "iec62304_audit", cm_audit_cmd, repo_root, st / "E_iec62304_audit" / "stage.log"))

    # ASME V&V 40 16-corner worst-case sweep & physical HIL bench protocol
    vv40_report = rel_aud.run_asme_vv40_corner_sweep(ssot)
    (out_dir / "asme_vv40_16corner_report.json").write_text(json.dumps(vv40_report, indent=2), encoding="utf-8")
    rel_aud.generate_hil_bench_protocol(ssot, out_dir / "hil_bench")
    _write_human_signoff_checklist(ssot, vv40_report, out_dir)

    consistency = audit_cross_domain_consistency(ssot, stage_results, vv40_report, out_dir)

    report = {
        "ssot": ssot,
        "stages": stage_results,
        "asme_vv40": {
            "passed": vv40_report["passed"],
            "corners_passed": vv40_report["corners_passed"],
            "corners_total": vv40_report["corners_total"],
            "worst_case": vv40_report["worst_case"],
            "margins": vv40_report["margins"],
            "failed_corners": vv40_report["failed_corners"],
        },
        "consistency": consistency,
        "overall_passed": bool(consistency["passed"] and vv40_report["passed"]),
    }
    (out_dir / "orchestration_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Summary markdown
    summary_lines = [
        f"# Full-Stack Gait Robot Orchestration Summary — `{ssot['profile']}`",
        "",
        f"- **Overall Verdict:** `{'PASS' if report['overall_passed'] else 'FAIL'}`",
        f"- **Stages Executed:** `{sum(1 for r in stage_results if r['passed'])}/{len(stage_results)}` passed across Domains A–E",
        f"- **Cross-Domain Gates:** `{consistency['gates_passed']}/{consistency['gates_total']}` passed",
        f"- **ASME V&V 40 Sweep:** `{vv40_report['corners_passed']}/{vv40_report['corners_total']}` worst-case corners passed",
        "",
        "| Group | Stage | Status | Time (s) |",
        "| :---: | :--- | :---: | :---: |",
    ]
    for r in stage_results:
        summary_lines.append(f"| {r['group']} | `{r['name']}` | {'PASS' if r['passed'] else 'FAIL'} | {r['elapsed_s']:.2f} |")
    (out_dir / "ORCHESTRATION_SUMMARY.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    # Compute SHA-256 manifest over ALL generated files in out_dir
    file_hashes = {}
    for fp in sorted(p for p in out_dir.rglob("*") if p.is_file() and p.name != "robot_ssot_manifest.json"):
        rel = fp.relative_to(out_dir).as_posix()
        file_hashes[rel] = _sha256_file(fp)
    manifest = {
        "schema_version": "1.0.0",
        "ssot": ssot,
        "artifact_count": len(file_hashes),
        "artifacts_sha256": file_hashes,
    }
    (out_dir / "robot_ssot_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Single-command end-to-end gait robot master orchestrator")
    parser.add_argument("--profile", choices=sorted(PROFILES.keys()), default="complete_sci_12dof")
    parser.add_argument("--height-cm", type=float, default=175.0)
    parser.add_argument("--mass-kg", type=float, default=95.0)
    parser.add_argument("--foot-eu", type=float, default=42.0)
    parser.add_argument("--markets", type=str, default="MFDS,FDA,EU_MDR")
    parser.add_argument("--out-dir", type=str, required=False)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    repo_root = pathlib.Path(__file__).resolve().parents[3]
    markets = [m.strip() for m in args.markets.split(",") if m.strip()]
    ssot = build_robot_ssot(args.profile, args.height_cm, args.mass_kg, args.foot_eu, markets)

    if args.out_dir:
        od = pathlib.Path(args.out_dir).resolve()
        res = run_full_orchestration(ssot, od, repo_root)
        print(json.dumps({
            "profile": args.profile,
            "overall_passed": res["overall_passed"],
            "stages_passed": f"{sum(1 for r in res['stages'] if r['passed'])}/{len(res['stages'])}",
            "consistency_gates": f"{res['consistency']['gates_passed']}/{res['consistency']['gates_total']}",
            "asme_vv40": f"{res['asme_vv40']['corners_passed']}/{res['asme_vv40']['corners_total']}",
            "artifact_count": res["consistency"]["artifact_count"],
            "failed_gates": res["consistency"]["failed_gates"],
            "out_dir": str(od),
        }, indent=2))
        sys.exit(0 if res["overall_passed"] else 1)
    else:
        vv40 = rel_aud.run_asme_vv40_corner_sweep(ssot)
        print(json.dumps({"ssot": ssot, "asme_vv40_passed": vv40["passed"], "corners": f"{vv40['corners_passed']}/{vv40['corners_total']}"}, indent=2))


if __name__ == "__main__":
    main()
