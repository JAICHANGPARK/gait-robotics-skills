#!/usr/bin/env python3
"""Motor Angle Encoder Selector, 8-Rule Magnetic/EMI Linter & C99 Dual-Encoder Guard.

Covers Skill #5 (`gait-robot-electronics-firmware`) and canonical spec
`docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md`:
  - 12 curated encoders across On-Axis ICs (`AS5600`, `AS5047P`, `AS5048A`,
    `MT6835`, `MA732`, `TLE5012B`), industrial housed modules (`RLS_RM08`,
    `RLS_RM22`, `RLS_RM44`), and hollow-shaft / off-axis rings (`RLS_AKSIM2`,
    `IC_HAUS_ICMU`, `CELERA_INCODER`).
  - 8 hard engineering lint rules catching `AS5600`/`I2C` in high-speed FOC,
    on-axis magnets inside hollow-shaft joints, axial magnets, ferromagnetic
    holders, airgap/eccentricity violations, single-ended off-board cabling
    (`> 0.12 m`), and unshielded stray-field exposure (`>= 60 A` peak).
  - Strict zero-heap ISO C99 header (`gait_dual_encoder_guard.h`) with
    zero-homing startup alignment from the absolute output-shaft encoder,
    multi-turn unwrapping, gear-slip detection, and ROM safety latching.

Zero external Python dependencies (stdlib only).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from typing import Any

FERROMAGNETIC_HOLDERS = {"carbon_steel", "steel", "iron", "ferritic_ss"}
NON_FERROMAGNETIC_HOLDERS = {"aluminum", "brass", "plastic", "austenitic_ss304", "titanium"}

ENCODER_CATALOG: dict[str, dict[str, Any]] = {
    "AS5600": {
        "mpn": "AS5600-ASOM",
        "vendor": "ams OSRAM",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 12,
        "interfaces": ["I2C", "Analog", "PWM"],
        "primary_interface": "I2C",
        "max_rpm": 1000,
        "foc_safe": False,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "Low-speed potentiometer/gimbal IC; I2C latency & EMI block >=5 kHz FOC.",
    },
    "AS5047P": {
        "mpn": "AS5047P-ATSM",
        "vendor": "ams OSRAM",
        "technology": "Hall+DAEC",
        "mount_type": "on_axis",
        "resolution_bits": 14,
        "interfaces": ["SPI", "ABI", "UVW", "PWM"],
        "primary_interface": "SPI",
        "max_rpm": 28000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 3.0],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "Dynamic Angle Error Compensation (DAEC) for 20-40 kHz BLDC FOC.",
    },
    "AS5048A": {
        "mpn": "AS5048A-HTSP",
        "vendor": "ams OSRAM",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 14,
        "interfaces": ["SPI", "PWM"],
        "primary_interface": "SPI",
        "max_rpm": 10000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "Classic 14-bit SPI magnetic encoder; verify airgap carefully.",
    },
    "MT6835": {
        "mpn": "MT6835GT-STD",
        "vendor": "MagnTek",
        "technology": "TMR",
        "mount_type": "on_axis",
        "resolution_bits": 21,
        "interfaces": ["SPI", "ABI", "UVW", "SSI", "PWM"],
        "primary_interface": "SPI",
        "max_rpm": 120000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "Ultra-low-noise TMR magnetic encoder matching optical resolutions.",
    },
    "MA732": {
        "mpn": "MA732GQ-Z",
        "vendor": "Monolithic Power Systems",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 14,
        "interfaces": ["SPI", "ABZ", "PWM"],
        "primary_interface": "SPI",
        "max_rpm": 60000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 2.0],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "Compact QFN-16 MagAlpha sensor ideal for slim daily-wear joints.",
    },
    "TLE5012B": {
        "mpn": "TLE5012BE1000XUMA1",
        "vendor": "Infineon",
        "technology": "iGMR",
        "mount_type": "on_axis",
        "resolution_bits": 15,
        "interfaces": ["SPI", "IIF", "HSM", "PWM", "SPC"],
        "primary_interface": "SPI",
        "max_rpm": 25000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": True,
        "ip_rating": "IC",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.5,
        "magnet_radius_mm": 3.0,
        "notes": "AEC-Q100 automotive iGMR angle sensor with built-in diagnostics.",
    },
    "RLS_RM08": {
        "mpn": "RM08I0012B",
        "vendor": "RLS (Renishaw)",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 12,
        "interfaces": ["SSI", "ABI"],
        "primary_interface": "SSI",
        "max_rpm": 30000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IP68",
        "airgap_mm": [0.5, 2.0],
        "max_ecc_mm": 0.3,
        "magnet_radius_mm": 2.0,
        "notes": "Miniature 8 mm housed magnetic encoder module with IP68 sealing.",
    },
    "RLS_RM22": {
        "mpn": "RM22SC0013B",
        "vendor": "RLS (Renishaw)",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 13,
        "interfaces": ["BiSS-C", "SSI", "ABI", "SinCos"],
        "primary_interface": "BiSS-C",
        "max_rpm": 30000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IP68",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.4,
        "magnet_radius_mm": 3.0,
        "notes": "Compact 22 mm industrial magnetic encoder with BiSS-C/SSI differential output.",
    },
    "RLS_RM44": {
        "mpn": "RM44SI0013B",
        "vendor": "RLS (Renishaw)",
        "technology": "Hall",
        "mount_type": "on_axis",
        "resolution_bits": 13,
        "interfaces": ["SSI", "UVW", "ABI", "SinCos"],
        "primary_interface": "SSI",
        "max_rpm": 30000,
        "foc_safe": True,
        "hollow_shaft_ok": False,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IP68",
        "airgap_mm": [0.5, 2.5],
        "max_ecc_mm": 0.4,
        "magnet_radius_mm": 3.0,
        "notes": "Heavy-duty metal-housed magnetic encoder (NOT RJ45 Ethernet connector!).",
    },
    "RLS_AKSIM2": {
        "mpn": "MB053DCC18BENT00",
        "vendor": "RLS (Renishaw)",
        "technology": "MagneticRing",
        "mount_type": "off_axis",
        "resolution_bits": 20,
        "interfaces": ["BiSS-C", "SSI", "ABI"],
        "primary_interface": "BiSS-C",
        "max_rpm": 10000,
        "foc_safe": True,
        "hollow_shaft_ok": True,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IP64",
        "airgap_mm": [0.3, 1.0],
        "max_ecc_mm": 0.3,
        "magnet_radius_mm": 26.5,
        "notes": "Industry-standard hollow-shaft off-axis absolute magnetic ring for cobots/exoskeletons.",
    },
    "IC_HAUS_ICMU": {
        "mpn": "iC-MU150",
        "vendor": "iC-Haus",
        "technology": "MagneticRing",
        "mount_type": "off_axis",
        "resolution_bits": 18,
        "interfaces": ["SPI", "BiSS-C", "SSI"],
        "primary_interface": "BiSS-C",
        "max_rpm": 12000,
        "foc_safe": True,
        "hollow_shaft_ok": True,
        "stray_field_immune": False,
        "aec_q100": False,
        "ip_rating": "IC",
        "airgap_mm": [0.3, 0.8],
        "max_ecc_mm": 0.25,
        "magnet_radius_mm": 20.0,
        "notes": "OEM off-axis magnetic encoder signal-processing IC for custom joint PCBs.",
    },
    "CELERA_INCODER": {
        "mpn": "INC-4-75-211001-SSI",
        "vendor": "Celera Motion",
        "technology": "Inductive",
        "mount_type": "off_axis",
        "resolution_bits": 21,
        "interfaces": ["BiSS-C", "SSI", "SPI"],
        "primary_interface": "BiSS-C",
        "max_rpm": 10000,
        "foc_safe": True,
        "hollow_shaft_ok": True,
        "stray_field_immune": True,
        "aec_q100": False,
        "ip_rating": "IP67",
        "airgap_mm": [0.3, 1.2],
        "max_ecc_mm": 0.35,
        "magnet_radius_mm": 28.0,
        "notes": "PCB inductive coils; completely immune to stray magnetic fields from high-A motors.",
    },
}

PROFILE_DEFAULTS: dict[str, dict[str, Any]] = {
    "lightweight_hip_2dof": {
        "motor_encoder": "MA732",
        "output_encoder": "IC_HAUS_ICMU",
        "gear_ratio": 6.0,
        "f_foc_hz": 20000.0,
        "v_bus_v": 24.0,
        "peak_phase_current_a": 25.0,
        "hollow_shaft_motor": False,
        "hollow_shaft_output": True,
        "motor_cable_len_m": 0.04,
        "output_cable_len_m": 0.15,
        "motor_airgap_mm": 1.2,
        "output_airgap_mm": 0.55,
        "motor_ecc_mm": 0.2,
        "output_ecc_mm": 0.15,
        "magnetic_shield": True,
        "rom_min_rad": -0.52,
        "rom_max_rad": 1.75,
        "max_slip_rad": 0.04,
    },
    "incomplete_qdd_6dof": {
        "motor_encoder": "AS5047P",
        "output_encoder": "RLS_AKSIM2",
        "gear_ratio": 9.0,
        "f_foc_hz": 25000.0,
        "v_bus_v": 48.0,
        "peak_phase_current_a": 45.0,
        "hollow_shaft_motor": False,
        "hollow_shaft_output": True,
        "motor_cable_len_m": 0.04,
        "output_cable_len_m": 0.20,
        "motor_airgap_mm": 1.5,
        "output_airgap_mm": 0.65,
        "motor_ecc_mm": 0.25,
        "output_ecc_mm": 0.18,
        "magnetic_shield": True,
        "rom_min_rad": -0.52,
        "rom_max_rad": 2.09,
        "max_slip_rad": 0.035,
    },
    "complete_sci_12dof": {
        "motor_encoder": "TLE5012B",
        "output_encoder": "CELERA_INCODER",
        "gear_ratio": 16.0,
        "f_foc_hz": 40000.0,
        "v_bus_v": 48.0,
        "peak_phase_current_a": 65.0,
        "hollow_shaft_motor": False,
        "hollow_shaft_output": True,
        "motor_cable_len_m": 0.04,
        "output_cable_len_m": 0.25,
        "motor_airgap_mm": 1.4,
        "output_airgap_mm": 0.75,
        "motor_ecc_mm": 0.2,
        "output_ecc_mm": 0.18,
        "magnetic_shield": False,  # Inductive encoder is intrinsically stray-field immune
        "rom_min_rad": -0.45,
        "rom_max_rad": 2.00,
        "max_slip_rad": 0.025,
    },
}


def audit_encoder_design(
    encoder_id: str,
    *,
    interface: str | None = None,
    f_foc_hz: float = 20000.0,
    v_bus_v: float = 48.0,
    is_hollow_shaft: bool = False,
    magnet_polarization: str = "diametric",
    holder_material: str = "aluminum",
    airgap_mm: float = 1.2,
    eccentricity_mm: float = 0.2,
    cable_len_m: float = 0.05,
    peak_phase_current_a: float = 35.0,
    magnetic_shield: bool = True,
) -> dict[str, Any]:
    """Audit one encoder placement against 8 magnetic/mechanical/EMI rules."""
    if encoder_id not in ENCODER_CATALOG:
        raise KeyError(f"Unknown encoder '{encoder_id}'. Choose from: {sorted(ENCODER_CATALOG)}")

    spec = ENCODER_CATALOG[encoder_id]
    iface = (interface or spec["primary_interface"]).strip()
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def err(code: str, message: str) -> None:
        errors.append({"code": code, "message": message})

    # Rule 1: AS5600 / I2C in high-speed FOC or >=24 V motor bus
    if (not spec["foc_safe"] or iface.upper() == "I2C") and (f_foc_hz >= 5000.0 or v_bus_v >= 24.0):
        err(
            "AS5600_OR_I2C_IN_FOC",
            f"{encoder_id} ({iface}) cannot run safely in {v_bus_v:.0f} V / {f_foc_hz:.0f} Hz FOC; use AS5047P/MT6835/TLE5012B over SPI.",
        )

    # Rule 2: On-axis encoder placed in a hollow-shaft joint
    if is_hollow_shaft and not spec["hollow_shaft_ok"]:
        err(
            "ON_AXIS_IN_HOLLOW_SHAFT",
            f"{encoder_id} is on-axis and blocks central cable bore; switch to RLS_AKSIM2, IC_HAUS_ICMU, or CELERA_INCODER.",
        )

    # Rule 3: Axial magnet used with on-axis magnetic encoder
    if spec["mount_type"] == "on_axis" and not spec["stray_field_immune"]:
        if magnet_polarization.lower() != "diametric":
            err(
                "AXIAL_MAGNET_INVALID",
                f"Magnet polarization '{magnet_polarization}' invalid for {encoder_id}; diametrically magnetized magnet is required.",
            )

    # Rule 4: Ferromagnetic holder distorting magnetic field
    if not spec["stray_field_immune"] and holder_material.lower() in FERROMAGNETIC_HOLDERS:
        err(
            "FERROMAGNETIC_HOLDER_DISTORTION",
            f"Holder material '{holder_material}' distorts magnetic field; use one of {sorted(NON_FERROMAGNETIC_HOLDERS)}.",
        )

    # Rule 5: Airgap out of datasheet spec
    ag_min, ag_max = spec["airgap_mm"]
    if not (ag_min <= airgap_mm <= ag_max):
        err(
            "AIRGAP_OUT_OF_SPEC",
            f"Airgap {airgap_mm:.2f} mm outside {encoder_id} spec [{ag_min:.2f}, {ag_max:.2f}] mm.",
        )

    # Rule 6: Eccentricity exceeded + first-harmonic angular error estimate
    est_ecc_error_deg = math.degrees(math.atan2(max(0.0, eccentricity_mm), spec["magnet_radius_mm"])) * 0.5
    if eccentricity_mm > spec["max_ecc_mm"]:
        err(
            "ECCENTRICITY_EXCEEDED",
            f"Eccentricity {eccentricity_mm:.2f} mm exceeds {encoder_id} limit {spec['max_ecc_mm']:.2f} mm (est. ripple ±{est_ecc_error_deg:.2f} deg).",
        )

    # Rule 7: Single-ended SPI/I2C over off-board cable > 0.12 m (aligned with docs/10)
    if iface.upper() in {"SPI", "I2C"} and cable_len_m > 0.12:
        err(
            "SINGLE_ENDED_OFFBOARD_CABLE",
            f"{iface} run of {cable_len_m:.2f} m exceeds 0.12 m single-ended limit; use BiSS-C or RS-422 differential bus.",
        )

    # Rule 8: High-current motor stray field without shielding on magnetic off-axis encoder
    if (
        spec["mount_type"] == "off_axis"
        and not spec["stray_field_immune"]
        and peak_phase_current_a >= 60.0
        and not magnetic_shield
    ):
        err(
            "STRAY_FIELD_UNSHIELDED",
            f"Unshielded magnetic ring {encoder_id} exposed to {peak_phase_current_a:.0f} A peak phase current; add magnetic shield or use CELERA_INCODER.",
        )

    counts = 1 << int(spec["resolution_bits"])
    rad_per_lsb = (2.0 * math.pi) / counts
    deg_per_lsb = 360.0 / counts
    vel_quant_rad_s = rad_per_lsb * f_foc_hz

    if iface not in spec["interfaces"]:
        warnings.append(
            {
                "code": "INTERFACE_NOT_NATIVE",
                "message": f"Interface '{iface}' is not native on {encoder_id} ({spec['interfaces']}).",
            }
        )

    return {
        "ok": len(errors) == 0,
        "encoder_id": encoder_id,
        "mpn": spec["mpn"],
        "technology": spec["technology"],
        "interface": iface,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "resolution_bits": spec["resolution_bits"],
            "counts_per_rev": counts,
            "deg_per_lsb": round(deg_per_lsb, 6),
            "rad_per_lsb": round(rad_per_lsb, 8),
            "vel_quant_rad_s": round(vel_quant_rad_s, 4),
            "est_ecc_error_deg": round(est_ecc_error_deg, 4),
        },
    }


def design_dual_encoder_system(
    profile: str,
    *,
    motor_encoder: str | None = None,
    output_encoder: str | None = None,
    gear_ratio: float | None = None,
    f_foc_hz: float | None = None,
    v_bus_v: float | None = None,
    peak_phase_current_a: float | None = None,
    hollow_shaft_motor: bool | None = None,
    magnet_polarization: str = "diametric",
    holder_material: str = "aluminum",
    airgap_mm: float | None = None,
    eccentricity_mm: float | None = None,
    cable_len_m: float | None = None,
    magnetic_shield: bool | None = None,
) -> dict[str, Any]:
    """Build and audit a dual-encoder joint design (motor FOC + output absolute)."""
    if profile not in PROFILE_DEFAULTS:
        raise KeyError(f"Unknown profile '{profile}'. Choose from: {sorted(PROFILE_DEFAULTS)}")

    cfg = PROFILE_DEFAULTS[profile]
    m_id = motor_encoder or cfg["motor_encoder"]
    o_id = output_encoder or cfg["output_encoder"]
    gr = float(gear_ratio if gear_ratio is not None else cfg["gear_ratio"])
    foc = float(f_foc_hz if f_foc_hz is not None else cfg["f_foc_hz"])
    vbus = float(v_bus_v if v_bus_v is not None else cfg["v_bus_v"])
    ipk = float(peak_phase_current_a if peak_phase_current_a is not None else cfg["peak_phase_current_a"])
    h_motor = bool(hollow_shaft_motor if hollow_shaft_motor is not None else cfg["hollow_shaft_motor"])
    shield = bool(magnetic_shield if magnetic_shield is not None else cfg["magnetic_shield"])

    m_audit = audit_encoder_design(
        m_id,
        f_foc_hz=foc,
        v_bus_v=vbus,
        is_hollow_shaft=h_motor,
        magnet_polarization=magnet_polarization,
        holder_material=holder_material,
        airgap_mm=float(airgap_mm if airgap_mm is not None else cfg["motor_airgap_mm"]),
        eccentricity_mm=float(eccentricity_mm if eccentricity_mm is not None else cfg["motor_ecc_mm"]),
        cable_len_m=float(cable_len_m if cable_len_m is not None else cfg["motor_cable_len_m"]),
        peak_phase_current_a=ipk,
        magnetic_shield=shield,
    )
    o_audit = audit_encoder_design(
        o_id,
        f_foc_hz=1000.0,  # output joint angle loop runs at 1 kHz supervisory rate
        v_bus_v=vbus,
        is_hollow_shaft=bool(cfg["hollow_shaft_output"]),
        magnet_polarization="diametric",
        holder_material=holder_material,
        airgap_mm=float(cfg["output_airgap_mm"]),
        eccentricity_mm=float(cfg["output_ecc_mm"]),
        cable_len_m=float(cfg["output_cable_len_m"]),
        peak_phase_current_a=ipk,
        magnetic_shield=shield,
    )

    spec = {
        "profile": profile,
        "gear_ratio": gr,
        "f_foc_hz": foc,
        "v_bus_v": vbus,
        "peak_phase_current_a": ipk,
        "rom_min_rad": cfg["rom_min_rad"],
        "rom_max_rad": cfg["rom_max_rad"],
        "max_slip_rad": cfg["max_slip_rad"],
        "motor_encoder": {
            "id": m_id,
            **ENCODER_CATALOG[m_id],
        },
        "output_encoder": {
            "id": o_id,
            **ENCODER_CATALOG[o_id],
        },
    }
    audit = {
        "ok": m_audit["ok"] and o_audit["ok"],
        "profile": profile,
        "motor_audit": m_audit,
        "output_audit": o_audit,
        "total_errors": len(m_audit["errors"]) + len(o_audit["errors"]),
    }
    return {"spec": spec, "audit": audit}


def generate_dual_encoder_c99_header(spec: dict[str, Any]) -> str:
    """Generate strict zero-heap ISO C99 dual-encoder zero-homing & slip guard."""
    m_bits = int(spec["motor_encoder"]["resolution_bits"])
    o_bits = int(spec["output_encoder"]["resolution_bits"])
    gr = float(spec["gear_ratio"])
    rom_min = float(spec["rom_min_rad"])
    rom_max = float(spec["rom_max_rad"])
    max_slip = float(spec["max_slip_rad"])
    profile = spec["profile"]

    return f"""/* Auto-generated by motor_angle_encoder_designer.py (Skill #5, v1.40.0)
 * Profile: {profile}
 * Motor Encoder: {spec['motor_encoder']['id']} ({m_bits}-bit {spec['motor_encoder']['primary_interface']})
 * Output Encoder: {spec['output_encoder']['id']} ({o_bits}-bit {spec['output_encoder']['primary_interface']})
 * Strict ISO C99, zero heap allocation, compile with: -std=c99 -Wall -Wextra -Werror
 */
#ifndef GAIT_DUAL_ENCODER_GUARD_H
#define GAIT_DUAL_ENCODER_GUARD_H

#include <math.h>
#include <stdint.h>

#define GAIT_ENC_MOTOR_BITS   ({m_bits}u)
#define GAIT_ENC_OUTPUT_BITS  ({o_bits}u)
#define GAIT_ENC_TWO_PI       (6.283185307179586f)
#define GAIT_ENC_PI           (3.141592653589793f)

#define GAIT_ENC_FAULT_NONE   (0u)
#define GAIT_ENC_FAULT_CRC    (1u << 0)
#define GAIT_ENC_FAULT_NAN    (1u << 1)
#define GAIT_ENC_FAULT_SLIP   (1u << 2)
#define GAIT_ENC_FAULT_ROM    (1u << 3)

typedef struct {{
    float gear_ratio;
    float rom_min_rad;
    float rom_max_rad;
    float max_slip_rad;
    float motor_zero_offset_rad;
    float prev_motor_rad;
    int32_t motor_turns;
    uint32_t fault_mask;
    uint8_t initialized;
}} gait_dual_enc_state_t;

static inline float gait_enc_wrap_pi(float rad) {{
    while (rad > GAIT_ENC_PI) {{
        rad -= GAIT_ENC_TWO_PI;
    }}
    while (rad < -GAIT_ENC_PI) {{
        rad += GAIT_ENC_TWO_PI;
    }}
    return rad;
}}

static inline float gait_enc_counts_to_rad(uint32_t raw, uint8_t bits) {{
    uint32_t mask = (bits >= 32u) ? 0xFFFFFFFFu : ((1u << bits) - 1u);
    float denom = (bits >= 32u) ? 4294967296.0f : (float)(1u << bits);
    return ((float)(raw & mask) / denom) * GAIT_ENC_TWO_PI;
}}

static inline void gait_dual_enc_init_from_output(
    gait_dual_enc_state_t *st,
    float q_motor_rad,
    float q_output_abs_rad
) {{
    st->gear_ratio = {gr:.4f}f;
    st->rom_min_rad = {rom_min:.4f}f;
    st->rom_max_rad = {rom_max:.4f}f;
    st->max_slip_rad = {max_slip:.4f}f;
    st->prev_motor_rad = q_motor_rad;
    st->motor_turns = 0;
    /* Anchor motor zero offset directly from absolute output shaft (zero-homing). */
    st->motor_zero_offset_rad = q_motor_rad - (q_output_abs_rad * st->gear_ratio);
    st->fault_mask = GAIT_ENC_FAULT_NONE;
    st->initialized = 1u;
}}

static inline uint32_t gait_dual_enc_step(
    gait_dual_enc_state_t *st,
    float q_motor_rad,
    float q_output_abs_rad,
    uint8_t crc_ok,
    float *out_q_motor_joint_rad,
    float *out_slip_err_rad
) {{
    float delta;
    float q_motor_total;
    float q_motor_out;
    float slip_err;

    if (!crc_ok) {{
        st->fault_mask |= GAIT_ENC_FAULT_CRC;
    }}
    if (!isfinite(q_motor_rad) || !isfinite(q_output_abs_rad) || !isfinite(st->gear_ratio) || st->gear_ratio <= 0.0f) {{
        st->fault_mask |= GAIT_ENC_FAULT_NAN;
        return st->fault_mask;
    }}
    if (!st->initialized) {{
        gait_dual_enc_init_from_output(st, q_motor_rad, q_output_abs_rad);
    }}

    delta = gait_enc_wrap_pi(q_motor_rad - st->prev_motor_rad);
    if ((st->prev_motor_rad + delta) > GAIT_ENC_TWO_PI) {{
        st->motor_turns += 1;
    }} else if ((st->prev_motor_rad + delta) < 0.0f) {{
        st->motor_turns -= 1;
    }}
    st->prev_motor_rad = q_motor_rad;

    q_motor_total = ((float)st->motor_turns * GAIT_ENC_TWO_PI) + q_motor_rad;
    q_motor_out = (q_motor_total - st->motor_zero_offset_rad) / st->gear_ratio;
    slip_err = fabsf(q_motor_out - q_output_abs_rad);

    if (out_q_motor_joint_rad != NULL) {{
        *out_q_motor_joint_rad = q_motor_out;
    }}
    if (out_slip_err_rad != NULL) {{
        *out_slip_err_rad = slip_err;
    }}
    if (slip_err > st->max_slip_rad) {{
        st->fault_mask |= GAIT_ENC_FAULT_SLIP;
    }}
    if (q_output_abs_rad < st->rom_min_rad || q_output_abs_rad > st->rom_max_rad) {{
        st->fault_mask |= GAIT_ENC_FAULT_ROM;
    }}
    return st->fault_mask;
}}

#endif /* GAIT_DUAL_ENCODER_GUARD_H */
"""


def _render_guide_md(bundle: dict[str, Any]) -> str:
    spec = bundle["spec"]
    audit = bundle["audit"]
    m = audit["motor_audit"]
    o = audit["output_audit"]
    return f"""# Motor Angle Encoder Selection & Dual-Encoder Safety Guide

- **Profile:** `{spec['profile']}`
- **Bus / FOC / Peak Current:** `{spec['v_bus_v']:.0f} V` · `{spec['f_foc_hz']:.0f} Hz` · `{spec['peak_phase_current_a']:.0f} A`
- **Gear Ratio:** `{spec['gear_ratio']:.2f}:1`
- **Audit Status:** `{'PASS' if audit['ok'] else 'FAIL'}` (`{audit['total_errors']}` errors)

| Role | Encoder | MPN | Tech | Bits | Interface | Resolution (`deg/LSB`) | Est. Ecc Ripple (`±deg`) |
| :--- | :--- | :--- | :--- | :---: | :--- | :---: | :---: |
| **Motor Shaft (FOC)** | `{m['encoder_id']}` | `{m['mpn']}` | {m['technology']} | `{m['metrics']['resolution_bits']}` | `{m['interface']}` | `{m['metrics']['deg_per_lsb']}` | `{m['metrics']['est_ecc_error_deg']}` |
| **Output Shaft (Absolute)** | `{o['encoder_id']}` | `{o['mpn']}` | {o['technology']} | `{o['metrics']['resolution_bits']}` | `{o['interface']}` | `{o['metrics']['deg_per_lsb']}` | `{o['metrics']['est_ecc_error_deg']}` |

## Key Safety Rules Applied
1. Never place `AS5600` (`I2C`) inside high-rate (`>= 5 kHz`) or `>= 24 V` BLDC FOC loops.
2. Hollow-shaft through-bore joints require off-axis rings (`RLS_AKSIM2`, `IC_HAUS_ICMU`, or inductive `CELERA_INCODER`).
3. Keep magnetic encoder holders strictly non-ferromagnetic (`aluminum`, `brass`, `plastic`, `austenitic_ss304`, `titanium`).
4. Route `SPI` strictly within `<= 0.12 m` inside the joint housing; cross moving joints only over differential `BiSS-C` / `RS-422`.
5. Anchor motor zero-offset from the absolute output encoder at boot (`gait_dual_enc_init_from_output`) — zero homing motion on standing patients.
"""


def export_encoder_bundle(bundle: dict[str, Any], out_dir: pathlib.Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    p_spec = out_dir / "encoder_design_spec.json"
    p_audit = out_dir / "encoder_audit_report.json"
    p_hdr = out_dir / "gait_dual_encoder_guard.h"
    p_md = out_dir / "ENCODER_SELECTION_GUIDE.md"

    p_spec.write_text(json.dumps(bundle["spec"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_audit.write_text(json.dumps(bundle["audit"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_hdr.write_text(generate_dual_encoder_c99_header(bundle["spec"]), encoding="utf-8")
    p_md.write_text(_render_guide_md(bundle), encoding="utf-8")
    return [str(p_spec), str(p_audit), str(p_hdr), str(p_md)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Motor angle encoder selector, 8-rule linter & C99 dual-encoder guard")
    parser.add_argument("--profile", choices=sorted(PROFILE_DEFAULTS), default="incomplete_qdd_6dof")
    parser.add_argument("--motor-encoder", choices=sorted(ENCODER_CATALOG))
    parser.add_argument("--output-encoder", choices=sorted(ENCODER_CATALOG))
    parser.add_argument("--gear-ratio", type=float)
    parser.add_argument("--f-foc-hz", type=float)
    parser.add_argument("--v-bus-v", type=float)
    parser.add_argument("--peak-current-a", type=float)
    parser.add_argument("--hollow-shaft-motor", action="store_true", default=None)
    parser.add_argument("--magnet-polarization", default="diametric")
    parser.add_argument("--holder-material", default="aluminum")
    parser.add_argument("--airgap-mm", type=float)
    parser.add_argument("--eccentricity-mm", type=float)
    parser.add_argument("--cable-len-m", type=float)
    parser.add_argument("--out-dir", type=pathlib.Path)
    args = parser.parse_args(argv)

    bundle = design_dual_encoder_system(
        args.profile,
        motor_encoder=args.motor_encoder,
        output_encoder=args.output_encoder,
        gear_ratio=args.gear_ratio,
        f_foc_hz=args.f_foc_hz,
        v_bus_v=args.v_bus_v,
        peak_phase_current_a=args.peak_current_a,
        hollow_shaft_motor=args.hollow_shaft_motor,
        magnet_polarization=args.magnet_polarization,
        holder_material=args.holder_material,
        airgap_mm=args.airgap_mm,
        eccentricity_mm=args.eccentricity_mm,
        cable_len_m=args.cable_len_m,
    )
    files: list[str] = []
    if args.out_dir:
        files = export_encoder_bundle(bundle, args.out_dir)

    print(json.dumps({"ok": bundle["audit"]["ok"], "audit": bundle["audit"], "files": files}, indent=2, ensure_ascii=False))
    return 0 if bundle["audit"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
