#!/usr/bin/env python3
"""Unit tests for asymmetric_load_support_controller.py (+ live C99/C++20 compile)."""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asymmetric_load_support_controller as als


class TestAsymmetricLoadSupport(unittest.TestCase):
    def _run_ticks(self, ctrl, n, *args, **kwargs):
        out = None
        for _ in range(n):
            out = ctrl.step(*args, **kwargs)
        return out

    def test_01_balanced_50_50_is_symmetric_and_low_assist(self):
        c = als.AsymmetricLoadSupportController()
        bw = 75.0 * 9.81
        r = self._run_ticks(c, 200, 0.5 * bw, 0.5 * bw, 0.05, 0.05, 0.0, 0.0, weak_side="none")
        self.assertEqual(r["overload_side"], "balanced")
        self.assertAlmostEqual(r["tau_knee_ext_left_nm"], r["tau_knee_ext_right_nm"], places=2)
        self.assertFalse(r["buckle_left"] or r["buckle_right"])

    def test_02_75_25_right_overload_boosts_right_torque(self):
        c = als.AsymmetricLoadSupportController()
        bw = 75.0 * 9.81
        r = self._run_ticks(c, 250, 0.25 * bw, 0.75 * bw, 0.05, 0.05, -0.02, 0.0, weak_side="right")
        self.assertEqual(r["overload_side"], "right")
        self.assertGreater(r["tau_knee_ext_right_nm"], r["tau_knee_ext_left_nm"] + 6.0)
        self.assertGreater(r["aan_gain_right"], r["aan_gain_left"])

    def test_03_stance_knee_buckle_triggers_anti_buckle_support(self):
        c = als.AsymmetricLoadSupportController()
        bw = 75.0 * 9.81
        r = self._run_ticks(c, 250, 0.25 * bw, 0.75 * bw, 0.05, 1.4, 0.0, 0.0, weak_side="right")
        self.assertTrue(r["buckle_right"])
        self.assertGreater(r["tau_knee_ext_right_nm"], 45.0)

    def test_04_trendelenburg_pelvic_drop_triggers_hip_abd_support(self):
        c = als.AsymmetricLoadSupportController()
        bw = 75.0 * 9.81
        r = self._run_ticks(c, 250, 0.25 * bw, 0.75 * bw, 0.0, 0.0, -math.radians(9.0), -0.5, weak_side="right")
        self.assertTrue(r["trendelenburg_active"])
        self.assertGreater(r["tau_hip_abd_right_nm"], r["tau_hip_abd_left_nm"] + 10.0)

    def test_05_nan_guard_clamps_safely_to_zero(self):
        c = als.AsymmetricLoadSupportController()
        r = c.step(float("nan"), 400.0, 0.0, 0.0, 0.0, 0.0)
        self.assertTrue(r["nan_fault_clamped"])
        self.assertEqual(r["tau_knee_ext_right_nm"], 0.0)

    def test_06_live_c99_and_cpp20_compile_and_run(self):
        cc = shutil.which("clang")
        cxx = shutil.which("clang++")
        if not cc or not cxx:
            self.skipTest("clang/clang++ not available")
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            als.export_codegen(tdp)
            main_c = tdp / "t.c"
            main_c.write_text(
                '#include <stdio.h>\n#include "asymmetric_load_support.h"\n'
                'int main(void){ AsymLoadSupport s={75,95,65,450,0.62f,0.65f,0.087f,18,180,22,0.001f,0,0,0,0};'
                ' AsymLoadOutput o={0}; for(int i=0;i<220;i++) o=als_step(&s,180,550,0,1.4f,-0.15f,-0.3f,2);'
                ' return (o.buckle_r && o.tau_knee_ext_r>45.0f && o.tau_hip_abd_r>o.tau_hip_abd_l) ? 0 : 1; }\n',
                encoding="utf-8",
            )
            subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-lm", str(main_c), "-o", str(tdp / "tc")], check=True)
            subprocess.run([str(tdp / "tc")], check=True)

            main_cpp = tdp / "t.cpp"
            main_cpp.write_text(
                '#include "asymmetric_load_support.hpp"\n'
                'int main(){ gait::control::AsymmetricLoadSupportNode n(75.0f,0.001f);'
                ' AsymLoadOutput o{}; for(int i=0;i<220;i++) o=n.step(180,550,0,1.4f,-0.15f,-0.3f,2);'
                ' return (o.buckle_r && o.trendelenburg && o.tau_knee_ext_r>45.0f) ? 0 : 1; }\n',
                encoding="utf-8",
            )
            subprocess.run([cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(main_cpp), "-o", str(tdp / "tcpp")], check=True)
            subprocess.run([str(tdp / "tcpp")], check=True)


if __name__ == "__main__":
    unittest.main()
