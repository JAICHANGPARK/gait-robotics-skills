#!/usr/bin/env python3
"""Pure-stdlib + optional clang unit tests for actuator_pendulum_bench_sim.py."""
from __future__ import annotations

import ast
import math
import pathlib
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import actuator_pendulum_bench_sim as bench  # noqa: E402


class TestActuatorPendulumBenchSim(unittest.TestCase):
    def test_zero_heavy_top_level_imports(self) -> None:
        src = (SCRIPT_DIR / "actuator_pendulum_bench_sim.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        forbidden = {"mujoco", "numpy", "matplotlib", "PIL", "scipy", "build123d"}
        found = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module.split(".")[0])
        self.assertEqual(found & forbidden, set(), f"Forbidden top-level imports: {found & forbidden}")

    def test_chopper_thresholds_exact(self) -> None:
        # LIGHT (GaitLite-W1 fixed): 205k / 10k / 1M -> 26.91 V / 25.89 V
        von_l, voff_l = bench.chopper_thresholds(205e3, 10e3, 1.0e6)
        self.assertAlmostEqual(von_l, 26.91, places=1)
        self.assertAlmostEqual(voff_l, 25.89, places=1)
        self.assertGreater(voff_l, 25.2)

        # NORMAL & HEAVY (48 V 15S4P): 442k / 10k / 1.5M -> 56.41 V / 54.94 V
        von_h, voff_h = bench.chopper_thresholds(442e3, 10e3, 1.5e6)
        self.assertAlmostEqual(von_h, 56.41, places=1)
        self.assertAlmostEqual(voff_h, 54.94, places=1)
        self.assertGreater(voff_h, 54.75)

    def test_live_pcb_audit_all_three_robots(self) -> None:
        live = bench.extract_live_pcb_params()
        self.assertTrue(live["all_ok"], f"Live PCB checks failed: {live['checks']}")
        for robot_key in ("gaitlite", "exo", "heavy"):
            self.assertIn(robot_key, live)
        self.assertGreaterEqual(live["heavy"]["joint_bulk_cap_count"], 6)
        self.assertGreaterEqual(live["heavy"]["joint_parallel_fet_count"], 12)
        self.assertGreaterEqual(live["heavy"]["joint_f48v_a"], 80.0)

    def test_heavy_wolfrom_qdd_parameters_and_torque_speed_envelope(self) -> None:
        cfgs = bench.build_three_robot_configs()
        for key, ratio, pk in [
            ("heavy_hip_fixed", 27.0, 180.0),
            ("heavy_ankle_fixed", 23.0, 125.0),
            ("exo_fixed", 50.0, 120.0),
            ("gaitlite_fixed_opt_a", 9.0, 9.5),
            ("gaitlite_fixed_opt_b", 10.0, 18.0),
        ]:
            cfg = cfgs[key]
            self.assertAlmostEqual(cfg.gear_ratio, ratio, places=2)
            env = bench.compute_torque_speed_envelope(cfg)
            self.assertTrue(env["pass"], f"{key} failed torque-speed envelope: {env}")
            self.assertGreaterEqual(env["voltage_headroom_pct"], 15.0, key)
            self.assertAlmostEqual(env["rated_peak_nm"], pk, places=1)

    def test_bode_chirp_extractor_first_order_accuracy(self) -> None:
        fc_true = 35.0
        wc = 2.0 * math.pi * fc_true
        t_end = 1.5
        dt = 0.001
        alpha = 1.0 - math.exp(-wc * dt)
        y = 0.0
        t_s, u_s, y_s = [], [], []
        for k in range(int(t_end / dt)):
            t = k * dt
            u = bench._chirp_torque_cmd(t, t_end, 10.0, f0=0.5, f1=60.0)
            y += alpha * (u - y)
            t_s.append(t)
            u_s.append(u)
            y_s.append(y)
        res = bench.compute_bode_from_chirp(t_s, u_s, y_s, f_min_hz=0.5, f_max_hz=60.0, n_bins=28)
        self.assertTrue(res["pass"], res)
        self.assertAlmostEqual(res["bw_minus3db_hz"], fc_true, delta=3.0)

    def test_stdlib_exp1_to_exp8_all_three_robots_pass(self) -> None:
        res = bench.run_stdlib_pendulum_verification()
        for fixed in (
            "heavy_hip_fixed",
            "heavy_ankle_fixed",
            "exo_fixed",
            "gaitlite_fixed_opt_a",
            "gaitlite_fixed_opt_b",
        ):
            self.assertTrue(res[fixed]["all_pass"], f"{fixed} failed: {res[fixed]}")
        for broken in ("heavy_hip_before", "exo_before", "gaitlite_before"):
            self.assertFalse(res[broken]["all_pass"], f"{broken} unexpectedly passed: {res[broken]}")

    def test_pendulum_mjcf_valid_xml_for_all_three_robots(self) -> None:
        cfgs = bench.build_three_robot_configs()
        for key in ("heavy_hip_fixed", "exo_fixed", "gaitlite_fixed_opt_a"):
            xml, assets = bench.build_pendulum_mjcf(cfgs[key], "0.15 0.78 0.48 1")
            root = ET.fromstring(xml)
            self.assertEqual(root.tag, "mujoco")
            self.assertGreater(len(assets), 0, f"Expected real CAD STL assets for {key}")

    def test_native_c99_foc_header_compiles_with_werror(self) -> None:
        if not (shutil.which("clang") or shutil.which("gcc")):
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory(prefix="foc_test_") as td:
            lib = bench.NativeFocLib(pathlib.Path(td))
            self.assertTrue(lib.lib_path.exists())


if __name__ == "__main__":
    unittest.main()
