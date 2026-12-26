#!/usr/bin/env python3
"""Unit tests for motor_angle_encoder_designer.py (Skill #5, v1.40.0)."""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import motor_angle_encoder_designer as enc  # noqa: E402


class TestMotorAngleEncoderDesigner(unittest.TestCase):
    def test_01_all_three_profiles_pass(self) -> None:
        for profile in ("lightweight_hip_2dof", "incomplete_qdd_6dof", "complete_sci_12dof"):
            res = enc.design_dual_encoder_system(profile)
            self.assertTrue(res["audit"]["ok"], f"{profile} failed: {res['audit']}")
            self.assertEqual(res["audit"]["total_errors"], 0)

    def test_02_as5600_rejected_in_high_speed_foc(self) -> None:
        rep = enc.audit_encoder_design("AS5600", f_foc_hz=20000.0, v_bus_v=48.0)
        self.assertFalse(rep["ok"])
        self.assertIn("AS5600_OR_I2C_IN_FOC", {e["code"] for e in rep["errors"]})

    def test_03_on_axis_rejected_on_hollow_shaft(self) -> None:
        rep = enc.audit_encoder_design("AS5047P", is_hollow_shaft=True)
        self.assertFalse(rep["ok"])
        self.assertIn("ON_AXIS_IN_HOLLOW_SHAFT", {e["code"] for e in rep["errors"]})

    def test_04_axial_magnet_rejected(self) -> None:
        rep = enc.audit_encoder_design("MT6835", magnet_polarization="axial")
        self.assertFalse(rep["ok"])
        self.assertIn("AXIAL_MAGNET_INVALID", {e["code"] for e in rep["errors"]})

    def test_05_ferromagnetic_holder_rejected(self) -> None:
        rep = enc.audit_encoder_design("TLE5012B", holder_material="carbon_steel")
        self.assertFalse(rep["ok"])
        self.assertIn("FERROMAGNETIC_HOLDER_DISTORTION", {e["code"] for e in rep["errors"]})

    def test_06_airgap_and_eccentricity_violations(self) -> None:
        rep = enc.audit_encoder_design("AS5047P", airgap_mm=4.5, eccentricity_mm=0.9)
        self.assertFalse(rep["ok"])
        codes = {e["code"] for e in rep["errors"]}
        self.assertIn("AIRGAP_OUT_OF_SPEC", codes)
        self.assertIn("ECCENTRICITY_EXCEEDED", codes)
        self.assertGreater(rep["metrics"]["est_ecc_error_deg"], 1.0)

    def test_07_single_ended_spi_over_offboard_cable_rejected(self) -> None:
        rep = enc.audit_encoder_design("AS5047P", interface="SPI", cable_len_m=0.35)
        self.assertFalse(rep["ok"])
        self.assertIn("SINGLE_ENDED_OFFBOARD_CABLE", {e["code"] for e in rep["errors"]})

    def test_08_stray_field_unshielded_vs_inductive(self) -> None:
        mag_rep = enc.audit_encoder_design(
            "RLS_AKSIM2",
            is_hollow_shaft=True,
            cable_len_m=0.25,
            airgap_mm=0.6,
            eccentricity_mm=0.15,
            peak_phase_current_a=70.0,
            magnetic_shield=False,
        )
        self.assertFalse(mag_rep["ok"])
        self.assertIn("STRAY_FIELD_UNSHIELDED", {e["code"] for e in mag_rep["errors"]})

        ind_rep = enc.audit_encoder_design(
            "CELERA_INCODER",
            is_hollow_shaft=True,
            cable_len_m=0.25,
            airgap_mm=0.7,
            eccentricity_mm=0.15,
            peak_phase_current_a=70.0,
            magnetic_shield=False,
        )
        self.assertTrue(ind_rep["ok"], ind_rep["errors"])

    def test_09_cli_exports_four_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dir = pathlib.Path(td) / "enc_out"
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "motor_angle_encoder_designer.py"), "--profile", "incomplete_qdd_6dof", "--out-dir", str(out_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(len(payload["files"]), 4)
            for name in (
                "encoder_design_spec.json",
                "encoder_audit_report.json",
                "gait_dual_encoder_guard.h",
                "ENCODER_SELECTION_GUIDE.md",
            ):
                self.assertTrue((out_dir / name).is_file(), f"Missing {name}")

    def test_10_live_c99_compile_and_dual_encoder_guard(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("No C compiler available")
        res = enc.design_dual_encoder_system("incomplete_qdd_6dof")
        hdr = enc.generate_dual_encoder_c99_header(res["spec"])

        c_src = r"""
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "gait_dual_encoder_guard.h"

int main(void) {
    gait_dual_enc_state_t st;
    float q_m_joint = 0.0f;
    float slip = 0.0f;
    uint32_t f = 0u;

    /* 1. Zero-homing init at arbitrary startup angle 0.42 rad */
    gait_dual_enc_init_from_output(&st, 1.10f, 0.42f);
    f = gait_dual_enc_step(&st, 1.10f, 0.42f, 1u, &q_m_joint, &slip);
    assert(f == GAIT_ENC_FAULT_NONE);
    assert(fabsf(q_m_joint - 0.42f) < 1e-4f);
    assert(slip < 1e-4f);

    /* 2. Multi-turn tracking across +2*pi wrap (gear_ratio = 9.0, < pi rad/step) */
    f = gait_dual_enc_step(&st, 3.50f, 0.42f + (2.40f / 9.0f), 1u, &q_m_joint, &slip);
    assert(f == GAIT_ENC_FAULT_NONE);
    f = gait_dual_enc_step(&st, 5.50f, 0.42f + (4.40f / 9.0f), 1u, &q_m_joint, &slip);
    assert(f == GAIT_ENC_FAULT_NONE);
    f = gait_dual_enc_step(&st, 0.50f, 0.42f + ((5.50f - 1.10f + (6.2831853f - 5.50f + 0.50f)) / 9.0f), 1u, &q_m_joint, &slip);
    assert(f == GAIT_ENC_FAULT_NONE);
    assert(st.motor_turns == 1);

    /* 3. Gear-slip / broken coupling fault latch */
    f = gait_dual_enc_step(&st, 0.50f, 0.10f, 1u, &q_m_joint, &slip);
    assert((f & GAIT_ENC_FAULT_SLIP) != 0u);

    /* 4. ROM limit trip */
    f = gait_dual_enc_step(&st, 0.50f, 2.50f, 1u, &q_m_joint, &slip);
    assert((f & GAIT_ENC_FAULT_ROM) != 0u);

    printf("C99_DUAL_ENC_OK\n");
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            tp = pathlib.Path(td)
            (tp / "gait_dual_encoder_guard.h").write_text(hdr, encoding="utf-8")
            (tp / "test_enc.c").write_text(c_src, encoding="utf-8")
            bin_path = tp / "test_enc"
            comp = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(tp / "test_enc.c"), "-lm", "-o", str(bin_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(comp.returncode, 0, comp.stderr)
            run = subprocess.run([str(bin_path)], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("C99_DUAL_ENC_OK", run.stdout)


if __name__ == "__main__":
    unittest.main()
