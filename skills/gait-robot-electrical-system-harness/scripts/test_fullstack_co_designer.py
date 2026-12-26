#!/usr/bin/env python3
"""Unit tests for full-stack heavy-duty (100 kg+) & multi-class gait robot co-designer."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fullstack_robot_co_designer as cd  # noqa: E402


class TestFullstackRobotCoDesigner(unittest.TestCase):
    def test_heavy_duty_70_to_120kg_all_pass_selv(self) -> None:
        results = {}
        for m, h in ((70.0, 1.72), (100.0, 1.80), (110.0, 1.85), (120.0, 1.88)):
            r = cd.co_design_gait_robot(m, h, disorder="complete_sci", terrain="stair_ascent", target_runtime_h=2.5)
            self.assertTrue(r["all_domains_ok"], f"Co-design failed at {m} kg: {r['checks']}")
            self.assertLess(r["electrical_and_battery"]["v_max_v"], 60.0)
            self.assertLessEqual(r["pcb_and_driver"]["t_junction_c"], 125.0)
            results[m] = r

        self.assertGreater(
            results[120.0]["torque_summary"]["max_joint_peak_nm"],
            results[70.0]["torque_summary"]["max_joint_peak_nm"],
        )
        self.assertGreater(
            results[120.0]["electrical_and_battery"]["energy_wh"],
            results[70.0]["electrical_and_battery"]["energy_wh"],
        )
        self.assertGreaterEqual(
            results[120.0]["electrical_and_battery"]["main_fuse_a"],
            results[70.0]["electrical_and_battery"]["main_fuse_a"],
        )

    def test_compare_four_robot_classes(self) -> None:
        cmp_map = cd.compare_robot_classes()
        self.assertEqual(len(cmp_map), 4)
        for name, r in cmp_map.items():
            self.assertTrue(r["all_domains_ok"], f"Class {name} failed: {r['checks']}")
        self.assertGreater(
            cmp_map["heavy_duty_sci_110kg"]["electrical_and_battery"]["energy_wh"],
            cmp_map["standard_sci_70kg"]["electrical_and_battery"]["energy_wh"],
        )
        self.assertGreater(
            cmp_map["standard_sci_70kg"]["electrical_and_battery"]["energy_wh"],
            cmp_map["stroke_afo_75kg"]["electrical_and_battery"]["energy_wh"],
        )

    def test_incomplete_uses_qdd_vs_sci_harmonic(self) -> None:
        sci = cd.co_design_gait_robot(105.0, 1.80, disorder="complete_sci", terrain="stair_ascent")
        inc = cd.co_design_gait_robot(105.0, 1.80, disorder="stroke_hemiparesis", terrain="stair_ascent")
        self.assertIn("Harmonic", sci["actuation"]["topology"])
        self.assertIn("QDD", inc["actuation"]["topology"])
        self.assertGreater(sci["actuation"]["holding_brake_min_nm"], 0.0)
        self.assertEqual(inc["actuation"]["holding_brake_min_nm"], 0.0)

    def test_json_and_lut_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            import subprocess
            subprocess.run(
                [sys.executable, str(pathlib.Path(__file__).with_name("fullstack_robot_co_designer.py")),
                 "--mass", "110", "--height", "1.85", "--out-dir", tmp],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            root = pathlib.Path(tmp)
            rep = json.loads((root / "fullstack_codesign_report.json").read_text(encoding="utf-8"))
            self.assertTrue(rep["all_domains_ok"])
            self.assertTrue((root / "gait_torque_lut.hpp").exists())
            self.assertTrue((root / "gait_torque_lut.h").exists())


if __name__ == "__main__":
    unittest.main()
