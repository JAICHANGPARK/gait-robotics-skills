#!/usr/bin/env python3
"""End-to-end verification tests for generate_gait_software.py across all 6 disorders."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from generate_gait_software import DISORDERS, generate_bundle

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPTS_DIR.parent.parent


def _load_validator() -> object:
    path = SKILLS_ROOT / "gait-robot-ros2-integration/scripts/ros2_qos_and_urdf_validator.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("ros2_qos_and_urdf_validator", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ros2_qos_and_urdf_validator"] = mod
    spec.loader.exec_module(mod)
    return mod


class TestNormalGaitSoftwareGenerator(unittest.TestCase):
    def test_all_six_disorders_generate_simulate_and_compile(self) -> None:
        clangpp = shutil.which("clang++")
        clang = shutil.which("clang")
        validator_mod = _load_validator()

        for disorder_key, prof in DISORDERS.items():
            include_ros2 = disorder_key in ("complete_sci", "stroke_hemiparesis")
            with tempfile.TemporaryDirectory() as tmp:
                out = pathlib.Path(tmp) / disorder_key
                info = generate_bundle(disorder_key, out, height_m=1.72, mass_kg=68.0, include_ros2=include_ros2)
                ctrl_name = info["ctrl_name"]
                prefix = ctrl_name.lower()

                # 1. Required files and spec JSON
                spec_path = out / "config/robot_and_patient_spec.json"
                py_path = out / "python/normal_gait_controller.py"
                cpp_path = out / "cpp/active_joint_controller.hpp"
                c_path = out / "c/stm32_joint_controller.h"
                for p in (spec_path, py_path, cpp_path, c_path, out / "README.md"):
                    self.assertTrue(p.exists(), f"Missing {p} for {disorder_key}")
                spec_data = json.loads(spec_path.read_text(encoding="utf-8"))
                self.assertEqual(spec_data["disorder_profile"]["key"], disorder_key)

                # 2. Run generated standalone Python normal-gait simulator
                proc = subprocess.run(
                    [sys.executable, str(py_path), "--simulate"],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                sim = json.loads(proc.stdout)
                self.assertTrue(sim["converged_toward_normal_gait"], f"{disorder_key}: {sim}")
                self.assertLess(sim["assisted_rmse_deg"], sim["unassisted_rmse_deg"], f"{disorder_key}: {sim}")
                self.assertGreaterEqual(sim["tracking_improvement_pct"], 30.0, f"{disorder_key}: {sim}")
                self.assertEqual(sim["rom_violations"], 0, f"{disorder_key}: {sim}")
                self.assertLessEqual(sim["peak_assist_torque_nm"], prof.max_torque_nm + 1e-3)

                # 3. Compile & execute generated C++20 and C99 headers
                if clangpp:
                    drv_cpp = out / "test_cpp.cpp"
                    drv_cpp.write_text(
                        f"""
#include <cassert>
#include "cpp/active_joint_controller.hpp"
int main() {{
  gait_ctrl::{ctrl_name}Controller c;
  c.reset();
  uint32_t f = 0;
  double u = c.step(0.1, 0.0, 0.3, 0.0, 0.0, 0.01, 0.0, f);
  assert(u <= {prof.max_torque_nm} && u >= {-prof.max_torque_nm});
  c.reset();
  double wd = c.step(0.1, 2.0, 0.3, 0.0, 0.0, 0.01, 0.05, f);
  assert((f & gait_ctrl::{ctrl_name}Flags::kWatchdogFallback) != 0u);
  assert(wd < 0.0);
  return 0;
}}
""",
                        encoding="utf-8",
                    )
                    bin_cpp = out / "test_cpp"
                    subprocess.run(
                        [clangpp, "-std=c++20", "-Wall", "-Wextra", "-Werror", f"-I{out}", str(drv_cpp), "-o", str(bin_cpp)],
                        check=True,
                    )
                    subprocess.run([str(bin_cpp)], check=True)

                if clang:
                    drv_c = out / "test_c.c"
                    drv_c.write_text(
                        f"""
#include <assert.h>
#include "c/stm32_joint_controller.h"
int main(void) {{
  {prefix}_state_t st;
  {prefix}_reset(&st);
  uint32_t f = 0;
  double u = {prefix}_step(&st, 0.1, 0.0, 0.3, 0.0, 0.0, 0.01, 0.0, &f);
  assert(u <= {prof.max_torque_nm} && u >= {-prof.max_torque_nm});
  return 0;
}}
""",
                        encoding="utf-8",
                    )
                    bin_c = out / "test_c"
                    subprocess.run(
                        [clang, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{out}", str(drv_c), "-lm", "-o", str(bin_c)],
                        check=True,
                    )
                    subprocess.run([str(bin_c)], check=True)

                # 4. Validate optional ROS 2 package
                if include_ros2:
                    val = validator_mod.validate_ros2_package(out / "ros2/gait_exo_ros2_control")
                    self.assertTrue(val["all_ok"], f"ROS 2 validation failed for {disorder_key}: {val}")

                # 5. For complete_sci, verify 12-DOF anthropometric script runs
                if disorder_key == "complete_sci":
                    p12 = out / "python/complete_sci_12dof_controller.py"
                    self.assertTrue(p12.exists())
                    r12 = subprocess.run([sys.executable, str(p12)], check=True, capture_output=True, text=True)
                    d12 = json.loads(r12.stdout)
                    self.assertIn("hip_roll", d12["torque_12dof_nm"])
                    self.assertIn("ankle_roll", d12["torque_12dof_nm"])

    def test_custom_anthropometry_propagation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "custom_sci"
            generate_bundle(
                "complete_sci", out, height_m=1.80, mass_kg=88.0,
                pelvis_width_m=0.39, thigh_len_m=0.46, shank_len_m=0.43,
                foot_len_m=0.285, foot_width_m=0.11, ankle_height_m=0.075,
            )
            spec = json.loads((out / "config/robot_and_patient_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["patient"]["pelvis_width_m"], 0.39)
            self.assertEqual(spec["patient"]["thigh_len_m"], 0.46)
            self.assertEqual(spec["patient"]["foot_width_m"], 0.11)


if __name__ == "__main__":
    unittest.main()
