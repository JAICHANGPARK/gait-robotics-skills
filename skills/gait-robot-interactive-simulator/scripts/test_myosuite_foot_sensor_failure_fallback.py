#!/usr/bin/env python3
"""Pure-stdlib unit test for foot-sensor cable-snap & upper-leg sensorless fallback simulator."""
from __future__ import annotations

import pathlib
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import render_myosuite_foot_sensor_failure_fallback as fbf  # noqa: E402


class TestFootSensorFailureFallback(unittest.TestCase):
    def test_pure_stdlib_top_level(self) -> None:
        for heavy in ("mujoco", "numpy", "PIL", "matplotlib"):
            self.assertNotIn(heavy, sys.modules, f"{heavy} leaked at top level")

    def test_fault_timeline_windows(self) -> None:
        self.assertLess(fbf.CHATTER_START_S, fbf.SNAP_START_S)
        self.assertGreater(fbf.TRUE_CONTACT_THR_N, 0.0)


if __name__ == "__main__":
    unittest.main()
