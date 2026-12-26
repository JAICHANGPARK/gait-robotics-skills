#!/usr/bin/env python3
"""One-command Normal-Gait Correction Software Generator.

Synthesizes a complete, runnable, multi-language software bundle designed to
help patients with gait disorders walk closer to the normative healthy
Rancho Los Amigos 8-phase sagittal gait pattern:
  - config/robot_and_patient_spec.json
  - python/normal_gait_controller.py (zero-dep Before-vs-After closed-loop sim)
  - cpp/active_joint_controller.hpp    (zero-heap C++20 ros2_control header)
  - c/stm32_joint_controller.h         (zero-heap Embedded C99 STM32 ISR header)
  - ros2/gait_exo_ros2_control/        (optional full 13-file ROS 2 package)
  - README.md                          (tailored build/run instructions)

Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import sys
import tempfile
from dataclasses import asdict, dataclass
from typing import Any, Dict, List

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPTS_DIR.parent.parent


def _load_sibling_module(module_name: str, file_path: pathlib.Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module {module_name} from {file_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


@dataclass(frozen=True)
class DisorderProfile:
    key: str
    title_ko: str
    title_en: str
    target_joint: str  # "hip" | "knee" | "ankle"
    ros2_mode: str     # "complete_sci" | "incomplete_qdd"
    actuator_topology: str
    control_law: str
    regulatory_track: str
    safety_fallback: str
    j_nom: float
    b_nom: float
    m_l_g: float
    coulomb_nm: float
    dob_cutoff_hz: float
    kp_base: float
    kd_base: float
    rom_min_rad: float
    rom_max_rad: float
    max_torque_nm: float
    max_rate_nm_s: float
    safe_damping: float
    watchdog_s: float
    # Pathological simulation parameters
    voluntary_gain: float
    deficit_bias_nm: float
    freeze_window: bool
    evidence_note: str


DISORDERS: Dict[str, DisorderProfile] = {
    "complete_sci": DisorderProfile(
        key="complete_sci",
        title_ko="완전마비 척수손상 (SCI AIS A/B)",
        title_en="Complete Spinal Cord Injury (AIS A/B)",
        target_joint="hip",
        ros2_mode="complete_sci",
        actuator_topology="High-ratio Harmonic / Planetary (60:1) + NC Holding Brake",
        control_law="HZD/CTC Full Trajectory + Velocity-Form DOB + Ames HOCBF",
        regulatory_track="IEC 80601-2-78:2019+AMD1:2024 / IEC 60601-1 / ISO 14971",
        safety_fallback="holding_brake_damped",
        j_nom=0.25, b_nom=0.80, m_l_g=6.5, coulomb_nm=0.45,
        dob_cutoff_hz=12.0, kp_base=65.0, kd_base=9.0,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=70.0, max_rate_nm_s=350.0,
        safe_damping=5.0, watchdog_s=0.008,
        voluntary_gain=0.0, deficit_bias_nm=-4.0, freeze_window=False,
        evidence_note="Miller et al. (2016): 76% unassisted ambulation post-training.",
    ),
    "stroke_hemiparesis": DisorderProfile(
        key="stroke_hemiparesis",
        title_ko="뇌졸중 편마비 (불완전마비)",
        title_en="Post-Stroke Hemiparesis",
        target_joint="knee",
        ros2_mode="incomplete_qdd",
        actuator_topology="Lightweight QDD (9:1) with High Backdrivability",
        control_law="Contralateral Phase Fusion + Emken AAN + Velocity-Form DOB + HOCBF",
        regulatory_track="IEC 80601-2-78:2019+AMD1:2024 / IEC 62304 / ISO 14971",
        safety_fallback="compliant_release",
        j_nom=0.14, b_nom=0.25, m_l_g=3.2, coulomb_nm=0.20,
        dob_cutoff_hz=15.0, kp_base=34.0, kd_base=5.2,
        rom_min_rad=-0.05, rom_max_rad=1.65,
        max_torque_nm=35.0, max_rate_nm_s=240.0,
        safe_damping=2.2, watchdog_s=0.008,
        voluntary_gain=0.32, deficit_bias_nm=-3.0, freeze_window=False,
        evidence_note="Mehrholz et al. (2020) Cochrane: active AAN avoids passive slacking.",
    ),
    "foot_drop": DisorderProfile(
        key="foot_drop",
        title_ko="족하수 / 계족 보행 (Foot Drop)",
        title_en="Peroneal / Post-Stroke Foot Drop",
        target_joint="ankle",
        ros2_mode="incomplete_qdd",
        actuator_topology="Waist-Mounted BLDC + Bowden Cable Soft Exosuit",
        control_law="Fast Phase + MSw Dorsiflexion Clearance Boost + PSw Push-Off + HOCBF",
        regulatory_track="IEC 80601-2-78 / Soft Exosuit Class",
        safety_fallback="zero_tension_release",
        j_nom=0.06, b_nom=0.12, m_l_g=0.9, coulomb_nm=0.10,
        dob_cutoff_hz=18.0, kp_base=22.0, kd_base=2.8,
        rom_min_rad=-0.50, rom_max_rad=0.40,
        max_torque_nm=25.0, max_rate_nm_s=200.0,
        safe_damping=1.2, watchdog_s=0.010,
        voluntary_gain=0.25, deficit_bias_nm=-2.2, freeze_window=False,
        evidence_note="Asbeck & Walsh (2013/2015); Yandell (2017) interface compliance.",
    ),
    "parkinsons_fog": DisorderProfile(
        key="parkinsons_fog",
        title_ko="파킨슨 보행동결 (FOG)",
        title_en="Parkinson's Disease Freezing of Gait",
        target_joint="hip",
        ros2_mode="incomplete_qdd",
        actuator_topology="Ultra-Light Soft Hip Apparel / Compact QDD",
        control_law="Freeze Index (3-8 Hz) + Rhythmic Hip-Flexion Cueing + DOB + HOCBF",
        regulatory_track="IEC 80601-2-78 / Wearable Assist",
        safety_fallback="compliant_release",
        j_nom=0.14, b_nom=0.22, m_l_g=4.5, coulomb_nm=0.15,
        dob_cutoff_hz=16.0, kp_base=30.0, kd_base=4.5,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=28.0, max_rate_nm_s=200.0,
        safe_damping=2.0, watchdog_s=0.010,
        voluntary_gain=0.35, deficit_bias_nm=-2.5, freeze_window=True,
        evidence_note="Kim et al. (2024, Nature Medicine): indoor FOG 39% -> 0%.",
    ),
    "cp_crouch": DisorderProfile(
        key="cp_crouch",
        title_ko="소아 뇌성마비 웅크림 보행 (Crouch Gait)",
        title_en="Pediatric Cerebral Palsy Crouch Gait",
        target_joint="knee",
        ros2_mode="incomplete_qdd",
        actuator_topology="Compact Pediatric QDD / Miniature SEA",
        control_law="Stance Knee-Extension Assist + AAN Impedance + HOCBF",
        regulatory_track="IEC 80601-2-78 (Pediatric) / ISO 14971",
        safety_fallback="compliant_damped",
        j_nom=0.09, b_nom=0.18, m_l_g=2.1, coulomb_nm=0.12,
        dob_cutoff_hz=16.0, kp_base=28.0, kd_base=3.8,
        rom_min_rad=-0.05, rom_max_rad=1.65,
        max_torque_nm=22.0, max_rate_nm_s=180.0,
        safe_damping=1.8, watchdog_s=0.008,
        voluntary_gain=0.40, deficit_bias_nm=3.2, freeze_window=False,
        evidence_note="Lerner et al. (2017, Sci. Transl. Med.): 6/7 surgical-level extension gain.",
    ),
    "geriatric_frailty": DisorderProfile(
        key="geriatric_frailty",
        title_ko="노인/일상 보행보조 초경량형 (<2.5 kg)",
        title_en="Daily-Life Mobility Weakness / Aging Assist",
        target_joint="hip",
        ros2_mode="incomplete_qdd",
        actuator_topology="Waist-Integrated Bilateral QDD (<2.5 kg, <50 dBA)",
        control_law="Minimal-Sensor 5-Mode Classifier + Phase-Lead Hip Assist + DOB + HOCBF",
        regulatory_track="ISO 13482 (Personal Care Assistant Robot)",
        safety_fallback="compliant_release",
        j_nom=0.08, b_nom=0.15, m_l_g=3.0, coulomb_nm=0.10,
        dob_cutoff_hz=18.0, kp_base=22.0, kd_base=3.4,
        rom_min_rad=-0.45, rom_max_rad=1.20,
        max_torque_nm=18.0, max_rate_nm_s=160.0,
        safe_damping=1.5, watchdog_s=0.010,
        voluntary_gain=0.48, deficit_bias_nm=-2.0, freeze_window=False,
        evidence_note="Perera (2006) MCID 0.05/0.10 m/s; Mooney (2014) AF mass placement.",
    ),
}


def _render_standalone_python(prof: DisorderProfile) -> str:
    return f'''#!/usr/bin/env python3
"""Standalone Normal-Gait Correction Controller & Before-vs-After Simulator.

Disorder: {prof.title_en} ({prof.title_ko})
Target Joint: {prof.target_joint}
Control Law: {prof.control_law}
Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict, List

# Normative healthy Rancho Los Amigos 8-phase sagittal angles (degrees, ISB flexion positive)
NORMATIVE_DEG: Dict[str, List[tuple[float, float]]] = {{
    "hip": [(0.0, 25.0), (0.10, 22.0), (0.25, 5.0), (0.42, -10.0), (0.55, -5.0), (0.68, 15.0), (0.80, 28.0), (0.95, 27.0), (1.0, 25.0)],
    "knee": [(0.0, 5.0), (0.10, 15.0), (0.25, 5.0), (0.42, 5.0), (0.55, 35.0), (0.68, 60.0), (0.80, 50.0), (0.95, 8.0), (1.0, 5.0)],
    "ankle": [(0.0, 0.0), (0.10, -8.0), (0.25, 5.0), (0.42, 10.0), (0.55, -15.0), (0.68, -5.0), (0.80, 2.0), (0.95, 0.0), (1.0, 0.0)],
}}

JOINT = "{prof.target_joint}"
J_NOM = {prof.j_nom}
B_NOM = {prof.b_nom}
M_L_G = {prof.m_l_g}
OMEGA_Q = 2.0 * math.pi * {prof.dob_cutoff_hz}
KP_BASE = {prof.kp_base}
KD_BASE = {prof.kd_base}
ROM_MIN = {prof.rom_min_rad}
ROM_MAX = {prof.rom_max_rad}
MAX_TORQUE = {prof.max_torque_nm}
MAX_RATE = {prof.max_rate_nm_s}
VOL_GAIN = {prof.voluntary_gain}
DEFICIT_BIAS_NM = {prof.deficit_bias_nm}
FREEZE_WINDOW = {prof.freeze_window!r}


def normal_ref_rad(phase_0_1: float) -> float:
    p = phase_0_1 % 1.0
    pts = NORMATIVE_DEG[JOINT]
    for i in range(len(pts) - 1):
        p0, v0 = pts[i]
        p1, v1 = pts[i + 1]
        if p0 <= p <= p1:
            u = (p - p0) / max(p1 - p0, 1e-6)
            # Smooth cosine interpolation for C1 velocity
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            return math.radians(v0 + w * (v1 - v0))
    return math.radians(pts[0][1])


def simulate(assisted: bool, duration_s: float = 2.4, dt: float = 0.002) -> Dict[str, float]:
    stride_freq_hz = 0.85
    steps = int(round(duration_s / dt))
    q = normal_ref_rad(0.0)
    qd = 0.0
    dob_z = 0.0
    prev_tau = 0.0
    sq_err = 0.0
    eval_n = 0
    peak_tau = 0.0
    rom_violations = 0
    cbf_hits = 0

    for k in range(steps):
        t = k * dt
        phi = (stride_freq_hz * t) % 1.0
        q_ref = normal_ref_rad(phi)
        qd_ref = (normal_ref_rad(phi + 0.005) - normal_ref_rad(phi - 0.005)) / (0.01 / stride_freq_hz)

        # Patient voluntary torque + pathological deficit
        freeze_mult = 0.05 if (FREEZE_WINDOW and 0.6 <= t <= 1.2) else 1.0
        tau_vol = VOL_GAIN * freeze_mult * (12.0 * (q_ref - q) + 2.0 * (qd_ref - qd))
        tau_path = DEFICIT_BIAS_NM

        if assisted:
            dz = -OMEGA_Q * dob_z + OMEGA_Q * (prev_tau + OMEGA_Q * J_NOM * qd - B_NOM * qd)
            dob_z += dz * dt
            d_hat = OMEGA_Q * J_NOM * qd - dob_z

            g_ff = M_L_G * math.sin(q)
            f_ff = B_NOM * qd
            u = KP_BASE * (q_ref - q) + KD_BASE * (qd_ref - qd) + g_ff + f_ff - 0.4 * d_hat

            # 2nd-order Ames (2019) HOCBF ROM filter
            a1, a2 = 12.0, 8.0
            u_max_cbf = J_NOM * (a1 * a2 * (ROM_MAX - q) - (a1 + a2) * qd)
            u_min_cbf = J_NOM * (-(a1 + a2) * qd - a1 * a2 * (q - ROM_MIN))
            u_cbf = max(u_min_cbf, min(u_max_cbf, u))
            if abs(u_cbf - u) > 1e-9:
                cbf_hits += 1

            # IEC 80601-2-78 slew-rate & hard torque clamp
            max_step = MAX_RATE * dt
            delta = u_cbf - prev_tau
            if abs(delta) > max_step:
                u_cbf = prev_tau + math.copysign(max_step, delta)
            tau_assist = max(-MAX_TORQUE, min(MAX_TORQUE, u_cbf))
            prev_tau = tau_assist
        else:
            tau_assist = 0.0

        peak_tau = max(peak_tau, abs(tau_assist))
        qdd = (tau_assist + tau_vol + tau_path - M_L_G * math.sin(q) - B_NOM * qd) / J_NOM
        qd += qdd * dt
        q += qd * dt

        # Anatomical hard stop (for unassisted runaway protection)
        if q > ROM_MAX + 1e-4 or q < ROM_MIN - 1e-4:
            if assisted:
                rom_violations += 1
            q = max(ROM_MIN, min(ROM_MAX, q))
            qd = 0.0

        if t >= 0.4:
            sq_err += (q_ref - q) ** 2
            eval_n += 1

    rmse_deg = math.degrees(math.sqrt(sq_err / max(eval_n, 1)))
    return {{
        "rmse_deg": round(rmse_deg, 3),
        "peak_assist_torque_nm": round(peak_tau, 3),
        "rom_violations": rom_violations,
        "cbf_interventions": cbf_hits,
    }}


def run_comparison() -> Dict:
    unassisted = simulate(assisted=False)
    assisted = simulate(assisted=True)
    improv = (unassisted["rmse_deg"] - assisted["rmse_deg"]) / max(unassisted["rmse_deg"], 1e-6) * 100.0
    return {{
        "disorder": "{prof.key}",
        "target_joint": JOINT,
        "unassisted_rmse_deg": unassisted["rmse_deg"],
        "assisted_rmse_deg": assisted["rmse_deg"],
        "tracking_improvement_pct": round(improv, 2),
        "peak_assist_torque_nm": assisted["peak_assist_torque_nm"],
        "max_torque_nm": MAX_TORQUE,
        "rom_violations": assisted["rom_violations"],
        "cbf_interventions": assisted["cbf_interventions"],
        "converged_toward_normal_gait": assisted["rmse_deg"] < unassisted["rmse_deg"] and assisted["rom_violations"] == 0,
    }}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    if args.simulate:
        print(json.dumps(run_comparison(), indent=2))
    else:
        parser.print_help()
'''


def generate_bundle(
    disorder: str,
    out_dir: str | pathlib.Path,
    height_m: float = 1.72,
    mass_kg: float = 68.0,
    include_ros2: bool = False,
    pelvis_width_m: float | None = None,
    trunk_height_m: float | None = None,
    thigh_len_m: float | None = None,
    shank_len_m: float | None = None,
    ankle_height_m: float | None = None,
    foot_len_m: float | None = None,
    foot_width_m: float | None = None,
) -> Dict[str, Any]:
    """Generate a complete normal-gait correction software bundle."""
    if disorder not in DISORDERS:
        raise ValueError(f"Unknown disorder '{disorder}'. Choose from: {list(DISORDERS.keys())}")
    prof = DISORDERS[disorder]

    codegen_mod = _load_sibling_module(
        "active_controller_codegen",
        SKILLS_ROOT / "gait-robot-active-control-software/scripts/active_controller_codegen.py",
    )
    sizing_mod = _load_sibling_module(
        "actuator_sizing",
        SKILLS_ROOT / "gait-robot-design-blender/scripts/actuator_sizing.py",
    )
    sys.path.insert(0, str(SCRIPTS_DIR))
    from complete_sci_fullbody_sim import (
        PatientAnthropometry,
        compute_12dof_torque_envelope,
        compute_support_polygon,
    )

    anthro = PatientAnthropometry(
        height_m=height_m,
        mass_kg=mass_kg,
        pelvis_width_m=pelvis_width_m,
        trunk_height_m=trunk_height_m,
        thigh_len_m=thigh_len_m,
        shank_len_m=shank_len_m,
        ankle_height_m=ankle_height_m,
        foot_len_m=foot_len_m,
        foot_width_m=foot_width_m,
    )
    torque_12dof = compute_12dof_torque_envelope(anthro)
    support_poly = compute_support_polygon(anthro)

    root = pathlib.Path(out_dir)
    for sub in ("config", "python", "cpp", "c"):
        (root / sub).mkdir(parents=True, exist_ok=True)

    # 1. Spec JSON (Explicit patient anthropometry + 12-DOF envelope + Mooney AF)
    af = sizing_mod.compute_augmentation_factor(
        pos_power_w=14.0 if prof.ros2_mode == "incomplete_qdd" else 28.0,
        interface_eff=0.75 if "Soft" in prof.actuator_topology or "Bowden" in prof.actuator_topology else 0.95,
        waist_kg=1.4 if prof.ros2_mode == "incomplete_qdd" else 5.0,
        thigh_kg=0.9 if prof.ros2_mode == "incomplete_qdd" else 3.0,
        shank_kg=0.4 if prof.ros2_mode == "incomplete_qdd" else 1.8,
        foot_kg=0.2 if prof.ros2_mode == "incomplete_qdd" else 0.8,
    )
    spec_data = {
        "patient": asdict(anthro),
        "support_polygon_m": support_poly,
        "torque_envelope_12dof": torque_12dof,
        "disorder_profile": asdict(prof),
        "mooney_augmentation_factor": af,
    }
    (root / "config/robot_and_patient_spec.json").write_text(
        json.dumps(spec_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 2. Standalone runnable Python normal-gait simulator
    py_code = _render_standalone_python(prof).replace('assisted["assisted_ok"] if False else ', "")
    (root / "python/normal_gait_controller.py").write_text(py_code, encoding="utf-8")

    # 2b. For complete_sci, also emit standalone 12-DOF anthropometric controller spec script
    has_12dof_script = False
    if disorder == "complete_sci":
        has_12dof_script = True
        fullbody_py = f'''#!/usr/bin/env python3
"""Complete-SCI 12-DOF patient-specific anthropometric & IK verification script."""
import json, math

PATIENT = {json.dumps(asdict(anthro), indent=2)}
TORQUE_12DOF_NM = {json.dumps(torque_12dof, indent=2)}
SUPPORT_POLYGON_M = {json.dumps(support_poly, indent=2)}

def ik_sagittal(dx, dz):
    lt, ls = PATIENT["thigh_len_m"], PATIENT["shank_len_m"]
    r = max(abs(lt - ls) + 1e-4, min(lt + ls - 1e-4, math.hypot(dx, dz)))
    ck = max(-1.0, min(1.0, (r*r - lt*lt - ls*ls) / (2.0 * lt * ls)))
    qk = math.acos(ck)
    qh = math.atan2(dx, -dz) + math.atan2(ls * math.sin(qk), lt + ls * math.cos(qk))
    qa = -(qh - qk)
    return round(qh, 5), round(qk, 5), round(qa, 5)

if __name__ == "__main__":
    qh, qk, qa = ik_sagittal(0.10, -(PATIENT["thigh_len_m"] + PATIENT["shank_len_m"] - 0.04))
    print(json.dumps({{
        "patient": PATIENT,
        "support_polygon_m": SUPPORT_POLYGON_M,
        "torque_12dof_nm": TORQUE_12DOF_NM,
        "sample_ik_rad": {{"hip_pitch": qh, "knee_pitch": qk, "ankle_pitch": qa}},
    }}, indent=2))
'''
        (root / "python/complete_sci_12dof_controller.py").write_text(fullbody_py, encoding="utf-8")

    # 3. C++20 & C99 headers via Skill #2 codegen
    ctrl_name = "".join(part.capitalize() for part in prof.key.split("_"))
    c_spec = codegen_mod.ControllerSpec(
        name=ctrl_name,
        j_nom=prof.j_nom,
        b_nom=prof.b_nom,
        m_l_g=prof.m_l_g,
        coulomb_nm=prof.coulomb_nm,
        dob_cutoff_hz=prof.dob_cutoff_hz,
        kp_base=prof.kp_base,
        kd_base=prof.kd_base,
        rom_min_rad=prof.rom_min_rad,
        rom_max_rad=prof.rom_max_rad,
        max_torque_nm=prof.max_torque_nm,
        max_rate_nm_s=prof.max_rate_nm_s,
        safe_damping=prof.safe_damping,
        watchdog_s=prof.watchdog_s,
    )
    (root / "cpp/active_joint_controller.hpp").write_text(
        codegen_mod.generate_cpp20_header(c_spec), encoding="utf-8"
    )
    (root / "c/stm32_joint_controller.h").write_text(
        codegen_mod.generate_c99_header(c_spec), encoding="utf-8"
    )

    # 4. Optional full 13-file ROS 2 package
    ros2_info = None
    if include_ros2:
        ros2_mod = _load_sibling_module(
            "ros2_package_generator",
            SKILLS_ROOT / "gait-robot-ros2-integration/scripts/ros2_package_generator.py",
        )
        ros2_info = ros2_mod.generate_ros2_package(
            root / "ros2/gait_exo_ros2_control", mode=prof.ros2_mode
        )

    # 5. Tailored README
    readme = f"""# 정상 보행 교정 로봇 소프트웨어 — {prof.title_ko} ({prof.title_en})

- **타깃 관절:** `{prof.target_joint}`
- **권장 구동기:** {prof.actuator_topology}
- **합성 제어 법칙:** {prof.control_law}
- **안전 폴백:** `{prof.safety_fallback}`
- **규제 트랙:** {prof.regulatory_track}
- **근거:** {prof.evidence_note}

## 실행 방법

```bash
# 1. 정상 보행 교정 전/후(Unassisted vs Assisted) 시뮬레이션 검증
python3 python/normal_gait_controller.py --simulate

# 2. 생성된 C++20 / C99 헤더 사용 위치
#    cpp/active_joint_controller.hpp  (ros2_control 1 kHz loop, noexcept, zero-heap)
#    c/stm32_joint_controller.h       (STM32 1 kHz ISR)
{"# 3. ROS 2 워크스페이스 빌드: colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release" if include_ros2 else ""}
```

> **주의:** 본 생성 코드는 연구·교육·시뮬레이션·프로토타이핑 용도입니다. 실제 인체 적용 전 HIL 시험, **IEC 80601-2-78 / ISO 13482** 적합성 검증 및 규제 인허가가 필수입니다.
"""
    (root / "README.md").write_text(readme, encoding="utf-8")

    return {
        "disorder": disorder,
        "ctrl_name": ctrl_name,
        "out_dir": str(root),
        "included_ros2": bool(ros2_info),
        "included_12dof_controller": has_12dof_script,
        "ros2_files": ros2_info["files_generated"] if ros2_info else 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="One-command normal-gait correction software generator")
    parser.add_argument("--list-disorders", action="store_true")
    parser.add_argument("--disorder", choices=list(DISORDERS.keys()), default="stroke_hemiparesis")
    parser.add_argument("--height", type=float, default=1.72)
    parser.add_argument("--mass", type=float, default=68.0)
    parser.add_argument("--pelvis-width", type=float, default=None)
    parser.add_argument("--trunk-height", type=float, default=None)
    parser.add_argument("--thigh-len", type=float, default=None)
    parser.add_argument("--shank-len", type=float, default=None)
    parser.add_argument("--ankle-height", type=float, default=None)
    parser.add_argument("--foot-len", type=float, default=None)
    parser.add_argument("--foot-width", type=float, default=None)
    parser.add_argument("--include-ros2", action="store_true")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    overrides = dict(
        pelvis_width_m=args.pelvis_width,
        trunk_height_m=args.trunk_height,
        thigh_len_m=args.thigh_len,
        shank_len_m=args.shank_len,
        ankle_height_m=args.ankle_height,
        foot_len_m=args.foot_len,
        foot_width_m=args.foot_width,
    )

    if args.list_disorders:
        listing = [
            {
                "key": d.key,
                "title_ko": d.title_ko,
                "target_joint": d.target_joint,
                "control_law": d.control_law,
                "regulatory_track": d.regulatory_track,
            }
            for d in DISORDERS.values()
        ]
        print(json.dumps({"disorders": listing}, indent=2, ensure_ascii=False))
        return

    if args.out_dir:
        info = generate_bundle(args.disorder, args.out_dir, args.height, args.mass, args.include_ros2, **overrides)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp) / "demo_robot"
            info = generate_bundle(args.disorder, td, args.height, args.mass, include_ros2=args.include_ros2, **overrides)
            sim_mod = _load_sibling_module("normal_gait_sim", td / "python/normal_gait_controller.py")
            info["out_dir"] = "<tempdir>"
            info["simulation"] = sim_mod.run_comparison()
            print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
