#!/usr/bin/env python3
"""Pure-stdlib unit tests + live C99 parity verification for cuff_fit_safety_interlock.h."""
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
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_cuff_slip_interlock as ci  # noqa: E402


class TestMyoSuiteCuffSlipInterlock(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_prewalk_gate_blocks_loose_overpressure_and_open_buckle(self) -> None:
        fsm = ci.CuffFitSafetyInterlock()
        self.assertFalse(fsm.try_start(2.1, True))
        self.assertEqual(fsm.state, ci.CUFF_STATE_BLOCKED_PREWALK)
        self.assertTrue(fsm.fault_mask & ci.CUFF_FAULT_LOOSE_PRELOAD)

        self.assertFalse(fsm.try_start(28.0, True))
        self.assertTrue(fsm.fault_mask & ci.CUFF_FAULT_OVERPRESSURE)

        self.assertFalse(fsm.try_start(3.8, False))
        self.assertTrue(fsm.fault_mask & ci.CUFF_FAULT_BUCKLE_OPEN)

        # Static standing fit target (2.5 - 4.2 kPa <= 32 mmHg Landis limit)
        self.assertTrue(fsm.try_start(3.6, True))
        self.assertEqual(fsm.state, ci.CUFF_STATE_READY_WALK)
        self.assertEqual(fsm.hmi_amber_alert, 0)

    def test_static_pressure_relief_alert_after_1800s(self) -> None:
        fsm = ci.CuffFitSafetyInterlock()
        self.assertTrue(fsm.try_start(3.6, True))
        for _ in range(180):
            fsm.step(10.0, 5.5, True, 10.0, 10.0, 5.0)
        self.assertTrue(fsm.fault_mask & ci.CUFF_WARN_PRESSURE_RELIEF)
        self.assertEqual(fsm.state, ci.CUFF_STATE_SOFT_WARN)
        self.assertLessEqual(fsm.torque_scale, 1.0)
        self.assertEqual(fsm.hmi_amber_alert, 1)

    def test_midwalk_slip_triggers_safe_hold_without_torque_boost(self) -> None:
        fsm = ci.CuffFitSafetyInterlock()
        self.assertTrue(fsm.try_start(5.2, True))
        # Mild warning band (7.0 deg) -> SOFT_WARN, torque_scale = 0.85 (never > 1.0)
        fsm.step(0.02, 5.0, True, 20.0, 13.0, 8.0)
        self.assertEqual(fsm.state, ci.CUFF_STATE_SOFT_WARN)
        self.assertLessEqual(fsm.torque_scale, 1.0)
        # Persistent loose preload (1.5 kPa) for 140 ms -> SAFE_HOLD
        for _ in range(7):
            fsm.step(0.02, 1.5, True, 20.0, 10.0, 20.0)
            self.assertLessEqual(fsm.torque_scale, 1.0)
        self.assertEqual(fsm.state, ci.CUFF_STATE_SAFE_HOLD)
        self.assertEqual(fsm.hmi_amber_alert, 1)
        # Ramp speed down to 0.0 over 0.60 s
        for _ in range(35):
            fsm.step(0.02, 1.5, True, 10.0, 10.0, 18.0)
        self.assertAlmostEqual(fsm.gait_speed_scale, 0.0, places=3)
        # Clear recovery after healthy refit for 0.50 s
        for _ in range(30):
            fsm.step(0.02, 5.2, True, 10.0, 11.0, 8.0)
        self.assertEqual(fsm.state, ci.CUFF_STATE_READY_WALK)
        self.assertEqual(fsm.hmi_amber_alert, 0)

    def test_c99_header_compiles_and_matches_python(self) -> None:
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory() as td:
            c_src = pathlib.Path(td) / "harness.c"
            exe = pathlib.Path(td) / "harness"
            c_src.write_text(
                '#include <assert.h>\n'
                '#include "cuff_fit_safety_interlock.h"\n'
                'int main(void) {\n'
                '  CuffInterlockCtx ctx;\n'
                '  cuff_interlock_init(&ctx);\n'
                '  assert(cuff_interlock_try_start(&ctx, 2.0f, 1u) == 0u);\n'
                '  assert(ctx.state == CUFF_STATE_BLOCKED_PREWALK);\n'
                '  assert(cuff_interlock_try_start(&ctx, 5.2f, 1u) == 1u);\n'
                '  for (int i = 0; i < 7; ++i) {\n'
                '    cuff_interlock_step(&ctx, 0.02f, 1.5f, 1u, 20.0f, 10.0f, 22.0f);\n'
                '    assert(ctx.torque_scale <= 1.0f);\n'
                '  }\n'
                '  assert(ctx.state == CUFF_STATE_SAFE_HOLD);\n'
                '  assert(ctx.hmi_amber_alert == 1u);\n'
                '  for (int i = 0; i < 35; ++i) cuff_interlock_step(&ctx, 0.02f, 1.5f, 1u, 10.0f, 10.0f, 18.0f);\n'
                '  assert(ctx.gait_speed_scale == 0.0f);\n'
                '  for (int i = 0; i < 30; ++i) cuff_interlock_step(&ctx, 0.02f, 5.2f, 1u, 10.0f, 11.0f, 8.0f);\n'
                '  assert(ctx.state == CUFF_STATE_READY_WALK);\n'
                '  return 0;\n'
                '}\n',
                encoding="utf-8",
            )
            subprocess.check_call([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{HEADER_DIR}", str(c_src), "-lm", "-o", str(exe)])
            subprocess.check_call([str(exe)])


if __name__ == "__main__":
    unittest.main()
