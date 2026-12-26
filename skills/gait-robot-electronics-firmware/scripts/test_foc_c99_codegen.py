#!/usr/bin/env python3
"""Unit tests for foc_driver_c99_codegen.py (incl. live clang -std=c99 -Werror compile & run)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foc_driver_c99_codegen as codegen


class TestFocC99Codegen(unittest.TestCase):
    def test_header_generation_contains_safety_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hp = codegen.export_foc_c99_header(tmp, v_bus_nom_v=48.0, i_max_a=50.0)
            txt = hp.read_text(encoding="utf-8")
            for sym in ("GAIT_FAULT_STO_OPEN", "GAIT_FAULT_OCP", "GAIT_FAULT_OVP", "gait_foc_svpwm", "gait_foc_step"):
                self.assertIn(sym, txt)

    def test_live_c99_compile_and_fault_matrix(self) -> None:
        if not shutil.which("clang"):
            self.skipTest("clang not available")
        with tempfile.TemporaryDirectory() as tmp:
            codegen.export_foc_c99_header(tmp, v_bus_nom_v=48.0, i_max_a=50.0, v_clamp_v=54.5, v_ovp_v=58.0)
            src = Path(tmp) / "test_foc.c"
            bin_path = Path(tmp) / "test_foc"
            src.write_text(
                """
#include <assert.h>
#include <math.h>
#include "foc_motor_driver.h"

int main(void) {
    GaitFocState st;
    gait_foc_init(&st);

    /* 1. Nominal step: PWM enabled & bootstrap-safe duties */
    GaitFocOut o = gait_foc_step(&st, 0.0f, 5.0f, 0.2f, 48.0f, 45.0f, true, 12.0f, 0.00005f);
    assert(o.pwm_enabled);
    assert(o.fault_flags == GAIT_FAULT_NONE);
    assert(!o.brake_chopper_on);
    assert(o.duty_a >= 0.03f && o.duty_a <= 0.97f);
    assert(o.duty_b >= 0.03f && o.duty_b <= 0.97f);
    assert(o.duty_c >= 0.03f && o.duty_c <= 0.97f);

    /* 2. Hardware STO open -> immediate PWM shutoff AND persistent latch */
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 48.0f, 45.0f, false, 12.0f, 0.00005f);
    assert(!o.pwm_enabled);
    assert((o.fault_flags & GAIT_FAULT_STO_OPEN) != 0u);
    assert(o.duty_a == 0.0f && o.duty_b == 0.0f && o.duty_c == 0.0f);
    /* Still latched even after STO closes until explicit clear_faults! */
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 48.0f, 45.0f, true, 0.0f, 0.00005f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_STO_OPEN) != 0u);
    assert(!gait_foc_clear_faults(&st, false, 0.0f));
    assert(!gait_foc_clear_faults(&st, true, 5.0f));
    assert(gait_foc_clear_faults(&st, true, 0.0f));

    /* 3. Regen voltage above clamp activates chopper; above OVP latches PWM off */
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 55.5f, 45.0f, true, 0.0f, 0.00005f);
    assert(o.brake_chopper_on && o.pwm_enabled);
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 60.0f, 45.0f, true, 0.0f, 0.00005f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_OVP) != 0u);
    assert(gait_foc_clear_faults(&st, true, 0.0f));

    /* 4. OCP trip persists across zero-current tick; dt_max & NaN guard latch */
    o = gait_foc_step(&st, 55.0f, -20.0f, 0.0f, 48.0f, 45.0f, true, 10.0f, 0.00005f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_OCP) != 0u);
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 48.0f, 45.0f, true, 0.0f, 0.00005f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_OCP) != 0u);
    assert(gait_foc_clear_faults(&st, true, 0.0f));

    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 48.0f, 45.0f, true, 10.0f, 0.05f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_NAN) != 0u);
    assert(gait_foc_clear_faults(&st, true, 0.0f));

    o = gait_foc_step(&st, NAN, 0.0f, 0.0f, 48.0f, 45.0f, true, 10.0f, 0.00005f);
    assert(!o.pwm_enabled && (o.fault_flags & GAIT_FAULT_NAN) != 0u);
    assert(gait_foc_clear_faults(&st, true, 0.0f));

    /* 5. Excessive iq_ref clamped cleanly to i_max_a (no fault) */
    o = gait_foc_step(&st, 0.0f, 0.0f, 0.0f, 48.0f, 45.0f, true, 999.0f, 0.00005f);
    assert(o.pwm_enabled && o.fault_flags == GAIT_FAULT_NONE);
    return 0;
}
""",
                encoding="utf-8",
            )
            subprocess.run(["clang", "-std=c99", "-Wall", "-Wextra", "-Werror", str(src), "-lm", "-o", str(bin_path)], check=True)
            subprocess.run([str(bin_path)], check=True)


if __name__ == "__main__":
    unittest.main()
