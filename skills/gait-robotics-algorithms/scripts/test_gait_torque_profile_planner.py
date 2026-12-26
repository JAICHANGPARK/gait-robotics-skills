#!/usr/bin/env python3
"""Unit tests for gait-phase continuous support + burst torque profile planner."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from gait_torque_profile_planner import (
    export_c99_torque_lut,
    export_cpp20_torque_lut,
    plan_gait_torque_profile,
)


class TestGaitTorqueProfilePlanner(unittest.TestCase):
    def test_mass_and_terrain_scaling(self) -> None:
        p70 = plan_gait_torque_profile(70.0, 1.72, disorder="complete_sci", terrain="level_walk")
        p110 = plan_gait_torque_profile(110.0, 1.85, disorder="complete_sci", terrain="level_walk")
        for j in ("hip_pitch", "hip_roll", "knee_pitch", "ankle_pitch"):
            self.assertGreater(p110["joints"][j]["tau_peak_nm"], 1.45 * p70["joints"][j]["tau_peak_nm"])
            self.assertGreater(p110["joints"][j]["tau_rms_nm"], 1.45 * p70["joints"][j]["tau_rms_nm"])

        ramp = plan_gait_torque_profile(100.0, 1.80, disorder="complete_sci", terrain="ramp_ascent")
        stair = plan_gait_torque_profile(100.0, 1.80, disorder="complete_sci", terrain="stair_ascent")
        self.assertGreater(stair["joints"]["hip_pitch"]["tau_peak_nm"], ramp["joints"]["hip_pitch"]["tau_peak_nm"])
        self.assertGreater(ramp["joints"]["hip_pitch"]["tau_peak_nm"], p70["joints"]["hip_pitch"]["tau_peak_nm"])

    def test_continuous_support_and_biomechanical_timing(self) -> None:
        sci = plan_gait_torque_profile(100.0, 1.80, disorder="complete_sci", terrain="level_walk")
        for j in ("hip_pitch", "hip_roll", "knee_pitch", "ankle_pitch"):
            self.assertGreater(sci["joints"][j]["continuous_support_rms_nm"], 5.0)
        ap_peak_pct = sci["joints"]["ankle_pitch"]["peak_phase_pct"]
        self.assertTrue(35 <= ap_peak_pct <= 62, f"Unexpected ankle peak phase: {ap_peak_pct}%")

        fd = plan_gait_torque_profile(70.0, 1.72, disorder="foot_drop", terrain="level_walk")
        # Foot drop swing DF boost must be negative (dorsiflexion) around MSw (78%)
        self.assertLess(fd["curves_101"]["ankle_pitch"]["phase_burst_nm"][78], -5.0)

    def test_cpp20_and_c99_lut_compile_and_parity(self) -> None:
        prof = plan_gait_torque_profile(110.0, 1.85, disorder="complete_sci", terrain="stair_ascent")
        exp_val = prof["curves_101"]["ankle_pitch"]["total_nm"][49]
        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp)
            (td / "gait_torque_lut.hpp").write_text(export_cpp20_torque_lut(prof), encoding="utf-8")
            (td / "gait_torque_lut.h").write_text(export_c99_torque_lut(prof), encoding="utf-8")

            cpp_bin = shutil.which("clang++") or shutil.which("g++")
            if cpp_bin:
                src = td / "t.cpp"
                exe = td / "t_cpp"
                src.write_text(
                    '#include <cmath>\n#include <cstdio>\n#include "gait_torque_lut.hpp"\n'
                    'int main(){ double v = gait_lut::TorqueProfileLUT::sample_nm('
                    'gait_lut::TorqueProfileLUT::kAnklePitchNm, 0.49);'
                    'std::printf("%.4f\\n", v); return std::isfinite(v) ? 0 : 1; }\n',
                    encoding="utf-8",
                )
                subprocess.run([cpp_bin, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(exe)], check=True)
                out = float(subprocess.check_output([str(exe)], text=True).strip())
                self.assertAlmostEqual(out, exp_val, delta=0.02)

            c_bin = shutil.which("clang") or shutil.which("gcc")
            if c_bin:
                src = td / "t.c"
                exe = td / "t_c"
                src.write_text(
                    '#include <math.h>\n#include <stdio.h>\n#include "gait_torque_lut.h"\n'
                    'int main(void){ double v = gait_lut_sample_nm(gait_lut_ankle_pitch_nm, 0.49);'
                    'printf("%.4f\\n", v); return isfinite(v) ? 0 : 1; }\n',
                    encoding="utf-8",
                )
                subprocess.run([c_bin, "-std=c99", "-Wall", "-Wextra", "-Werror", str(src), "-lm", "-o", str(exe)], check=True)
                out = float(subprocess.check_output([str(exe)], text=True).strip())
                self.assertAlmostEqual(out, exp_val, delta=0.02)


if __name__ == "__main__":
    unittest.main()
