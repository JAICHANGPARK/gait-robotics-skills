#!/usr/bin/env python3
"""Unit test compiling & executing the real C99 HIL bridge library (pure stdlib + clang)."""
from __future__ import annotations

import pathlib
import shutil
import sys
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import mujoco_c99_closed_loop_hil as hil  # noqa: E402


class TestMuJoCoC99ClosedLoopHil(unittest.TestCase):
    def test_native_c99_hil_library_compiles_and_runs(self) -> None:
        if not (shutil.which("clang") or shutil.which("gcc")):
            self.skipTest("No C compiler available")
        res = hil.verify_c99_hil_library_standalone()
        self.assertTrue(res["passed"], res)
        self.assertEqual(res["tlm_frame_bytes"], 436)
        self.assertEqual(res["post_ok"], 0)
        self.assertTrue(res["post_bad_caught"])
        self.assertEqual(res["crc16_ok"], 1)
        self.assertEqual(res["seen_fault_bits_hex"], "0x3F")
        self.assertGreaterEqual(res["blocked_cnt"], 1)


if __name__ == "__main__":
    unittest.main()
