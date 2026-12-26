#!/usr/bin/env python3
"""Unit tests for imu_attitude_and_motion_compensator.py (incl. live C++20/C99 compile)."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import imu_attitude_and_motion_compensator as imu


class TestImuAttitudeAndMotionCompensator(unittest.TestCase):
    def test_pcb_mounting_calibration_orthonormal_and_accurate(self) -> None:
        r_b_to_s = imu._transpose3(imu._rot_matrix_from_rpy(math.radians(-8.0), math.radians(12.0), 0.0))
        acc_samples = [imu.apply_rotation_3x3(r_b_to_s, (0.0, 0.0, imu.G_ACCEL)) for _ in range(30)]
        gyro_samples = [imu.apply_rotation_3x3(r_b_to_s, (0.0, 1.0, 0.0)) for _ in range(15)]
        r_sb, info = imu.calibrate_sensor_to_body(acc_samples, gyro_samples)

        self.assertAlmostEqual(info["det_r_sb"], 1.0, places=5)
        aligned = imu.apply_rotation_3x3(r_sb, acc_samples[0])
        self.assertAlmostEqual(aligned[0], 0.0, places=4)
        self.assertAlmostEqual(aligned[1], 0.0, places=4)
        self.assertAlmostEqual(aligned[2], imu.G_ACCEL, places=4)

    def test_shock_gated_beats_ungated_during_heel_strikes(self) -> None:
        demo = imu.run_simulation_demo()
        self.assertTrue(demo["all_checks_ok"])
        self.assertGreater(demo["shock_gating"]["shock_events_gated"], 0)
        self.assertLess(demo["shock_gating"]["rmse_shock_gated_deg"], demo["shock_gating"]["rmse_ungated_deg"])
        self.assertLess(demo["calibration"]["residual_tilt_deg"], 0.5)

    def test_gyro_bias_zupt_converges_and_zeros_velocity(self) -> None:
        flt = imu.ShockGatedMadgwickFilter(bias_alpha=0.08)
        for _ in range(120):
            out = flt.update(0.0, 0.0, imu.G_ACCEL, 0.0, 0.05, 0.0, 0.01, stance_zupt=True)
        self.assertTrue(out["zupt_active"])
        self.assertAlmostEqual(out["gyro_bias_rad_s"][1], 0.05, delta=0.005)
        self.assertEqual(out["velocity_m_s"], [0.0, 0.0, 0.0])

    def test_nan_input_rejected_safely(self) -> None:
        flt = imu.ShockGatedMadgwickFilter()
        out = flt.update(float("nan"), 0.0, imu.G_ACCEL, 0.0, 0.0, 0.0, 0.005)
        self.assertTrue(out["rejected_invalid"])
        self.assertTrue(all(math.isfinite(x) for x in out["quat"]))

    def test_trunk_tilt_deadband_restore_and_clamp(self) -> None:
        comp = imu.TrunkTiltCompensator(max_torque_nm=35.0, max_slew_nm_s=1000.0)
        tp0, tr0 = comp.compute(math.radians(0.8), math.radians(-0.5), 0.0, 0.0, 0.01)
        self.assertEqual(tp0, 0.0)
        self.assertEqual(tr0, 0.0)

        for _ in range(20):
            tp, tr = comp.compute(math.radians(15.0), 0.0, 0.5, 0.0, 0.01)
        self.assertLess(tp, 0.0)
        self.assertGreaterEqual(tp, -35.0)
        self.assertEqual(tr, 0.0)

    def test_cpp20_and_c99_headers_compile_and_run_clean(self) -> None:
        demo = imu.run_simulation_demo()
        with tempfile.TemporaryDirectory() as tmp:
            paths = imu.export_cpp20_and_c99_headers(tmp, demo["calibration"]["r_sb"], max_torque_nm=35.0)
            self.assertEqual(len(paths), 2)

            if shutil.which("clang++"):
                cpp_src = Path(tmp) / "test_imu.cpp"
                cpp_bin = Path(tmp) / "test_imu_cpp"
                cpp_src.write_text(
                    """
#include <cassert>
#include <cmath>
#include "imu_motion_compensator.hpp"
int main() {
    gait::imu::ImuMotionCompensator c;
    auto o = c.update(30.0f, 0.0f, 25.0f, 0.0f, 0.0f, 0.0f, 0.005f, false);
    assert(o.shock_gated);
    float qn = std::sqrt(c.q[0]*c.q[0] + c.q[1]*c.q[1] + c.q[2]*c.q[2] + c.q[3]*c.q[3]);
    assert(std::fabs(qn - 1.0f) < 1e-4f);
    assert(std::fabs(o.tau_hip_pitch_nm) <= 35.001f);
    return 0;
}
""",
                    encoding="utf-8",
                )
                subprocess.run(
                    ["clang++", "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_src), "-o", str(cpp_bin)],
                    check=True,
                )
                subprocess.run([str(cpp_bin)], check=True)

            if shutil.which("clang"):
                c_src = Path(tmp) / "test_imu.c"
                c_bin = Path(tmp) / "test_imu_c"
                c_src.write_text(
                    """
#include <assert.h>
#include <math.h>
#include "imu_motion_compensator.h"
int main(void) {
    GaitImuCompensator st;
    gait_imu_init(&st);
    GaitImuOutput o = gait_imu_update(&st, 30.0f, 0.0f, 25.0f, 0.0f, 0.0f, 0.0f, 0.005f, false);
    assert(o.shock_gated);
    float qn = sqrtf(st.q[0]*st.q[0] + st.q[1]*st.q[1] + st.q[2]*st.q[2] + st.q[3]*st.q[3]);
    assert(fabsf(qn - 1.0f) < 1e-4f);
    assert(fabsf(o.tau_hip_pitch_nm) <= 35.001f);
    return 0;
}
""",
                    encoding="utf-8",
                )
                subprocess.run(
                    ["clang", "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_src), "-lm", "-o", str(c_bin)],
                    check=True,
                )
                subprocess.run([str(c_bin)], check=True)


if __name__ == "__main__":
    unittest.main()
