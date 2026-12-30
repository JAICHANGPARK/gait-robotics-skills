#!/usr/bin/env python3
"""Unit tests for electrical system, battery pack & wire harness designer."""

from __future__ import annotations

import csv
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import electrical_system_harness_designer as esh  # noqa: E402


class TestElectricalSystemHarness(unittest.TestCase):
    def test_all_profiles_pass_checks(self) -> None:
        self.assertEqual(len(esh.ELECTRICAL_SYSTEM_PROFILES), 5)
        for name in esh.ELECTRICAL_SYSTEM_PROFILES:
            spec = esh.design_electrical_system(name)
            self.assertTrue(spec["all_checks_ok"], f"Failed profile: {name}")
            self.assertLessEqual(spec["summary"]["max_power_vdrop_pct"], 2.5)
            bat = spec["battery_pack"]
            self.assertGreaterEqual(bat["est_runtime_h"], bat["target_runtime_h"])
            self.assertGreaterEqual(bat["recommended_main_fuse_a"], bat["i_pack_cont_a"])
            self.assertGreater(bat["pack_volume_l"], 0.2)
            self.assertTrue(bat["checks"]["volumetric_density_realistic_ok"])
        hv = esh.design_electrical_system("heavy_48v_150kg_titanstride")["battery_pack"]
        self.assertGreaterEqual(hv["pack_volume_l"], 10.0)
        self.assertEqual(hv["min_enclosure_mm"], [160, 240, 290])

    def test_awg_monotonicity_current_and_length(self) -> None:
        low_i = esh.select_awg_for_run(i_cont_a=3.0, length_m=0.5, v_bus_v=48.0, min_awg_floor=24)
        high_i = esh.select_awg_for_run(i_cont_a=18.0, length_m=0.5, v_bus_v=48.0, min_awg_floor=24)
        self.assertLess(high_i["awg"], low_i["awg"])

        short_l = esh.select_awg_for_run(i_cont_a=8.0, length_m=0.25, v_bus_v=24.0, min_awg_floor=24)
        long_l = esh.select_awg_for_run(i_cont_a=8.0, length_m=2.0, v_bus_v=24.0, min_awg_floor=24)
        self.assertLess(long_l["awg"], short_l["awg"])

    def test_complete_sci_vs_lightweight_scaling(self) -> None:
        lw = esh.design_electrical_system("lightweight_hip_qdd")
        sci = esh.design_electrical_system("complete_sci_12dof")
        self.assertGreater(sci["summary"]["total_electrical_system_mass_g"], lw["summary"]["total_electrical_system_mass_g"])
        self.assertTrue(sci["safety_chain"]["holding_brake_24v_rail"])
        self.assertFalse(lw["safety_chain"]["holding_brake_24v_rail"])
        brake_runs = [r for r in sci["harness_runs"] if r["signal_class"] == "brake"]
        self.assertEqual(len(brake_runs), 2)

    def test_runtime_override_autoscales_parallel_p(self) -> None:
        base = esh.design_electrical_system("clinical_6dof_incomplete")
        ext = esh.design_electrical_system("clinical_6dof_incomplete", target_runtime_h=4.5)
        self.assertTrue(ext["all_checks_ok"])
        self.assertGreater(ext["battery_pack"]["parallel_p"], base["battery_pack"]["parallel_p"])
        self.assertGreater(ext["battery_pack"]["energy_wh"], base["battery_pack"]["energy_wh"])

    def test_export_electrical_package_valid_files(self) -> None:
        spec = esh.design_electrical_system("complete_sci_12dof")
        with tempfile.TemporaryDirectory() as tmp:
            files = esh.export_electrical_package(spec, tmp)
            self.assertEqual(len(files), 4)
            root = pathlib.Path(tmp)

            loaded = json.loads((root / "electrical_system_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded["profile"], "complete_sci_12dof")

            with (root / "wire_harness_cutlist.csv").open(encoding="utf-8") as f:
                cut_rows = list(csv.reader(f))
            self.assertEqual(len(cut_rows), len(spec["harness_runs"]) + 1)

            with (root / "connector_pinout_table.csv").open(encoding="utf-8") as f:
                pin_rows = list(csv.reader(f))
            self.assertGreaterEqual(len(pin_rows), 8)

            mmd = (root / "electrical_block_diagram.mmd").read_text(encoding="utf-8")
            self.assertTrue(mmd.startswith("flowchart LR"))
            self.assertIn("STO", mmd)
            self.assertIn("BMS", mmd)


if __name__ == "__main__":
    unittest.main()
