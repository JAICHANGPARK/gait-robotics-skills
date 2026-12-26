#!/usr/bin/env python3
"""Unit tests for gait-robot-rl-sim2real skill scripts."""

from __future__ import annotations

import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rl_env_and_dr_builder import RL_PROFILES, build_rl_config, sample_dr_episodes
from rl_policy_shield_and_export import (
    FLAG_NAN_GUARD,
    ShieldedRLController,
    export_c99_header,
    export_cpp20_header,
    run_safety_stress_suite,
)


class TestRLEnvAndDR(unittest.TestCase):
    def test_all_profiles_and_dr_ranges(self) -> None:
        for profile in RL_PROFILES:
            cfg = build_rl_config(profile)
            self.assertEqual(cfg["obs_dim"], 12)
            self.assertEqual(cfg["clinical_weight_policy"], "locked_frozen_weights_only")
            for k, (lo, hi) in cfg["domain_randomization"].items():
                self.assertLess(lo, hi, f"Invalid DR range {k} for {profile}")
            ep_a = sample_dr_episodes(profile, count=3, seed=7)
            ep_b = sample_dr_episodes(profile, count=3, seed=7)
            self.assertEqual(ep_a, ep_b)
            self.assertEqual(len(ep_a), 3)


class TestRLPolicyShieldAndExport(unittest.TestCase):
    def test_all_profiles_stress_suites_pass(self) -> None:
        for profile in RL_PROFILES:
            res = run_safety_stress_suite(profile)
            self.assertTrue(res["all_passed"], f"Stress suite failed for {profile}: {json.dumps(res)}")
            adv = res["scenarios"]["adversarial_rl_spike"]
            self.assertGreater(adv["shield_interventions"], 0)
            self.assertGreater(adv["nan_fallbacks"], 0)
            self.assertEqual(adv["nan_outputs"], 0)
            self.assertEqual(adv["rom_violations"], 0)

    def test_cpp20_and_c99_compile_and_parity(self) -> None:
        ctrl = ShieldedRLController("complete_sci_12dof")
        obs = [0.2, 0.9, -0.01, 0.03, 0.25, 0.1, 0.4, -0.05, -0.02, 0.0, 0.65, 0.0]
        py_tau, py_flags = ctrl.step(obs, 10.0, 0.25, 0.1, dt_s=0.001, policy_age_ms=5.0)
        py_nan_tau, py_nan_flags = ctrl.step([float("nan")] * 12, 10.0, 0.25, 0.1, dt_s=0.001, policy_age_ms=5.0)
        self.assertTrue(py_nan_flags & FLAG_NAN_GUARD)
        self.assertTrue(math.isfinite(py_nan_tau))

        with tempfile.TemporaryDirectory() as tmp:
            td = pathlib.Path(tmp)
            (td / "rl_shielded_policy.hpp").write_text(export_cpp20_header(ctrl), encoding="utf-8")
            (td / "rl_shielded_policy.h").write_text(export_c99_header(ctrl), encoding="utf-8")

            cpp_bin = shutil.which("clang++") or shutil.which("g++")
            if cpp_bin:
                src = td / "t.cpp"
                exe = td / "t_cpp"
                src.write_text(
                    '#include <cmath>\n#include <cstdio>\n#include "rl_shielded_policy.hpp"\n'
                    'int main(){\n'
                    '  gait_rl::ShieldedRLPolicy p; p.reset();\n'
                    f'  std::array<double,12> obs = {{{", ".join(str(x) for x in obs)}}};\n'
                    '  uint32_t f=0; double t = p.step(obs, 10.0, 0.25, 0.1, 0.001, 5.0, f);\n'
                    '  std::printf("%.8f %u\\n", t, f);\n'
                    '  obs[0] = NAN; double tn = p.step(obs, 10.0, 0.25, 0.1, 0.001, 5.0, f);\n'
                    '  return (std::isfinite(tn) && (f & 1u)) ? 0 : 1;\n'
                    '}\n',
                    encoding="utf-8",
                )
                subprocess.run([cpp_bin, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(exe)], check=True)
                out = subprocess.check_output([str(exe)], text=True).strip().split()
                self.assertAlmostEqual(float(out[0]), py_tau, delta=1e-5)
                self.assertEqual(int(out[1]), py_flags)

            c_bin = shutil.which("clang") or shutil.which("gcc")
            if c_bin:
                src = td / "t.c"
                exe = td / "t_c"
                src.write_text(
                    '#include <math.h>\n#include <stdio.h>\n#include "rl_shielded_policy.h"\n'
                    'int main(void){\n'
                    '  gait_rl_state_t st; gait_rl_reset(&st);\n'
                    f'  double obs[12] = {{{", ".join(str(x) for x in obs)}}};\n'
                    '  uint32_t f=0u; double t = gait_rl_step(&st, obs, 10.0, 0.25, 0.1, 0.001, 5.0, &f);\n'
                    '  printf("%.8f %u\\n", t, f);\n'
                    '  obs[0] = NAN; double tn = gait_rl_step(&st, obs, 10.0, 0.25, 0.1, 0.001, 5.0, &f);\n'
                    '  return (isfinite(tn) && (f & 1u)) ? 0 : 1;\n'
                    '}\n',
                    encoding="utf-8",
                )
                subprocess.run([c_bin, "-std=c99", "-Wall", "-Wextra", "-Werror", str(src), "-lm", "-o", str(exe)], check=True)
                out = subprocess.check_output([str(exe)], text=True).strip().split()
                self.assertAlmostEqual(float(out[0]), py_tau, delta=1e-5)
                self.assertEqual(int(out[1]), py_flags)


if __name__ == "__main__":
    unittest.main()
