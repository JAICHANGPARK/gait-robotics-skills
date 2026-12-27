#!/usr/bin/env python3
"""Pure-stdlib unit tests + live C99 parity verification for paralytic_shoe_foot_contact.h."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
HEADER_DIR = REPO_ROOT / "samples" / "exo-12dof-sci-rehab" / "software"
ALGO_DIR = REPO_ROOT / "skills" / "gait-robotics-algorithms" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(ALGO_DIR))

import render_myosuite_paralytic_shoe_contact as psc  # noqa: E402
import ankle_foot_contact_fusion as afc  # noqa: E402


class TestMyoSuiteParalyticShoeContact(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_c99_header_compiles_and_matches_python_parity(self) -> None:
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("No C compiler available")

        geom = afc.FootGeometry(body_mass_kg=55.0, foot_len_m=0.255, foot_width_m=0.095)
        py = afc.AnkleFootTripleFusion(geom, paralytic_shoe_mode=True)
        tare_f = afc.AnkleSensorFrame(9.5, 9.5, 9.5, 9.5, 0.0, 9.81, 0.0, 0.0, 0.0, 0.0, toe_height_m=0.06)
        py.calibrate_lifted_shoe_tare([tare_f] * 5)

        py_swing = py.update(
            afc.AnkleSensorFrame(9.5, 9.5, 9.5, 9.5, 2.0, 9.81, 0.0, 0.0, 0.0, 0.0, toe_height_m=0.05, contralateral_grf_n=320.0, heel_cup_seated_kpa=5.0)
        )
        py_stance = py.update(
            afc.AnkleSensorFrame(99.5, 99.5, 99.5, 99.5, 0.1, 9.81, 0.0, 0.0, 0.0, 3.0, toe_height_m=0.0, contralateral_grf_n=40.0, heel_cup_seated_kpa=5.0)
        )
        py_preswing = py.update(
            afc.AnkleSensorFrame(24.5, 24.5, 39.5, 39.5, 0.2, 9.81, 0.02, 0.0, 0.0, 2.5, toe_height_m=0.0, contralateral_grf_n=320.0, heel_cup_seated_kpa=4.8)
        )
        py_heel = py.update(
            afc.AnkleSensorFrame(89.5, 89.5, 89.5, 89.5, 0.1, 9.81, 0.0, 0.0, 0.0, 2.5, toe_height_m=0.0, contralateral_grf_n=40.0, heel_cup_seated_kpa=0.8)
        )

        self.assertFalse(py_swing["in_contact"])
        self.assertTrue(py_stance["in_contact"])
        self.assertEqual(py_preswing["phase"], "PRE_SWING_TOE_OFF")
        self.assertTrue(py_heel["in_shoe_heel_lift_warn"])

        with tempfile.TemporaryDirectory() as td:
            c_src = pathlib.Path(td) / "harness.c"
            exe = pathlib.Path(td) / "harness"
            c_src.write_text(
                '#include <assert.h>\n'
                '#include <math.h>\n'
                '#include "paralytic_shoe_foot_contact.h"\n'
                'int main(void) {\n'
                '  ParalyticFootCtx ctx;\n'
                '  ParalyticFootInput in;\n'
                '  ParalyticFootOutput out;\n'
                '  paralytic_foot_init(&ctx, 55.0f, 0.255f, 0.095f);\n'
                '  for (int i = 0; i < 5; ++i) paralytic_foot_tare_sample(&ctx, 9.5f, 9.5f, 9.5f, 9.5f);\n'
                '  paralytic_foot_tare_finalize(&ctx);\n'
                '  assert(ctx.tare_applied == 1u);\n'
                '  /* Swing with 38 N preload -> must stay non-contact */\n'
                '  in = (ParalyticFootInput){9.5f, 9.5f, 9.5f, 9.5f, 320.0f, 5.0f, 2.0f, 9.81f, 0.0f, 0.0f, 0.0f, 0.0f, 0.12f, 16.0f, 0.05f, 5.0f, 4.0f, 1.5f, 0.06f, 0u};\n'
                '  paralytic_foot_step(&ctx, &in, &out);\n'
                '  assert(out.in_contact == 0u);\n'
                '  assert(fabsf(out.total_grf_n) < 1e-3f);\n'
                '  /* Stance under BWS */\n'
                '  in = (ParalyticFootInput){99.5f, 99.5f, 99.5f, 99.5f, 40.0f, 5.0f, 0.1f, 9.81f, 0.0f, 0.0f, 0.0f, 3.0f, 0.12f, 16.0f, 0.0f, 55.0f, 35.0f, 0.1f, 0.0f, 0u};\n'
                '  paralytic_foot_step(&ctx, &in, &out);\n'
                '  assert(out.in_contact == 1u);\n'
                '  assert(out.in_shoe_heel_lift_warn == 0u);\n'
                '  /* Bilateral weight shift with paralyzed ankle qd == 0 -> PRE_SWING_TOE_OFF */\n'
                '  in = (ParalyticFootInput){24.5f, 24.5f, 39.5f, 39.5f, 320.0f, 4.8f, 0.2f, 9.81f, 0.02f, 0.0f, 0.0f, 2.5f, 0.12f, 16.0f, 0.0f, 30.0f, 18.0f, 0.2f, 0.005f, 0u};\n'
                '  paralytic_foot_step(&ctx, &in, &out);\n'
                '  assert(out.in_contact == 1u);\n'
                '  assert(out.phase == PFOOT_PHASE_PRE_SWING_TOE_OFF);\n'
                '  /* In-shoe heel lift fault */\n'
                '  in = (ParalyticFootInput){89.5f, 89.5f, 89.5f, 89.5f, 40.0f, 0.8f, 0.1f, 9.81f, 0.0f, 0.0f, 0.0f, 2.5f, 0.12f, 16.0f, 0.0f, 50.0f, 30.0f, 0.1f, 0.0f, 0u};\n'
                '  paralytic_foot_step(&ctx, &in, &out);\n'
                '  assert(out.in_shoe_heel_lift_warn == 1u);\n'
                '  assert((out.fault_mask & PFOOT_WARN_HEEL_LIFT) != 0u);\n'
                '  /* Chatter fault -> sensorless upper-leg fallback + 0.75x speed scale */\n'
                '  for (int k = 0; k < 6; ++k) {\n'
                '    float gv = (k % 2 == 0) ? 90.0f : 0.0f;\n'
                '    in = (ParalyticFootInput){gv, gv, gv, gv, 40.0f, 5.0f, 0.1f, 9.81f, 0.0f, 0.0f, 0.0f, 0.0f, 0.12f, 16.0f, 0.0f, 65.0f, 38.0f, 0.1f, 0.0f, 0u};\n'
                '    paralytic_foot_step(&ctx, &in, &out);\n'
                '  }\n'
                '  assert(out.fsr_chatter_fault == 1u);\n'
                '  assert(out.sensorless_fallback_active == 1u);\n'
                '  assert(out.hmi_foot_fault_alert == 1u);\n'
                '  assert(fabsf(out.recommended_speed_scale - 0.75f) < 1e-4f);\n'
                '  assert(out.in_contact == 1u);\n'
                '  /* Zero-Foot-Sensor intentional swing check */\n'
                '  paralytic_foot_init(&ctx, 55.0f, 0.255f, 0.095f);\n'
                '  in = (ParalyticFootInput){0.0f, 0.0f, 0.0f, 0.0f, 300.0f, 0.0f, 1.5f, 9.81f, 0.0f, 0.0f, 0.0f, 0.0f, 0.12f, 16.0f, 0.07f, 6.0f, 4.0f, 1.4f, 0.075f, 1u};\n'
                '  paralytic_foot_step(&ctx, &in, &out);\n'
                '  assert(out.sensorless_fallback_active == 1u);\n'
                '  assert(out.hmi_foot_fault_alert == 0u);\n'
                '  assert(out.in_shoe_heel_lift_warn == 0u);\n'
                '  assert(out.in_contact == 0u);\n'
                '  return 0;\n'
                '}\n',
                encoding="utf-8",
            )
            subprocess.check_call([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{HEADER_DIR}", str(c_src), "-lm", "-o", str(exe)])
            subprocess.check_call([str(exe)])
        self.assertTrue(hasattr(psc, "HEEL_LIFT_WIN"))


if __name__ == "__main__":
    unittest.main()
