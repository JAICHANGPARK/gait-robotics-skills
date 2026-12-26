#!/usr/bin/env python3
"""Unit tests for modular PCB, BLDC motor-driver designer & Ngspice exporter."""

from __future__ import annotations

import csv
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pcb_and_driver_designer as pcb  # noqa: E402


class TestPcbHardwareDesigner(unittest.TestCase):
    def test_all_four_profiles_pass_checks(self) -> None:
        self.assertEqual(len(pcb.ROBOT_PCB_PROFILES), 4)
        for name in pcb.ROBOT_PCB_PROFILES:
            spec = pcb.design_robot_pcb_suite(name)
            self.assertTrue(spec["all_checks_ok"], f"Profile failed checks: {name}")
            drv = spec["driver_circuit"]
            self.assertGreaterEqual(drv["recommended_mosfet_vds_v"], 1.5 * spec["bus_inputs"]["v_clamp_v"])
            self.assertGreaterEqual(drv["recommended_shunt_rating_w"], 2.0 * drv["shunt_power_cont_w"])
            self.assertLessEqual(drv["t_junction_c"], 125.0)

    def test_board_scaling_lightweight_vs_complete_sci(self) -> None:
        lw = pcb.design_robot_pcb_suite("lightweight_hip_qdd")
        sci = pcb.design_robot_pcb_suite("complete_sci_12dof")
        self.assertGreater(sci["total_pcb_count"], lw["total_pcb_count"])
        self.assertGreater(sci["total_est_pcb_mass_g"], lw["total_est_pcb_mass_g"])
        joint_boards = [b for b in sci["modular_pcbs"] if b["module"] == "B"]
        self.assertEqual(joint_boards[0]["qty"], 12)
        self.assertEqual(lw["isolation_iec60601_1"]["applied_part_type_bf"], False)

    def test_ipc2221_monotonicity(self) -> None:
        w_low = pcb.ipc2221_trace_width_mm(5.0, cu_oz=2.0, temp_rise_c=20.0)
        w_high = pcb.ipc2221_trace_width_mm(20.0, cu_oz=2.0, temp_rise_c=20.0)
        self.assertGreater(w_high, w_low)

        w_1oz = pcb.ipc2221_trace_width_mm(12.0, cu_oz=1.0, temp_rise_c=20.0)
        w_2oz = pcb.ipc2221_trace_width_mm(12.0, cu_oz=2.0, temp_rise_c=20.0)
        w_3oz = pcb.ipc2221_trace_width_mm(12.0, cu_oz=3.0, temp_rise_c=20.0)
        self.assertGreater(w_1oz, w_2oz)
        self.assertGreater(w_2oz, w_3oz)

        w_int = pcb.ipc2221_trace_width_mm(12.0, cu_oz=2.0, temp_rise_c=20.0, internal=True)
        self.assertGreater(w_int, 2.0 * w_2oz)

    def test_export_hardware_package_valid_files(self) -> None:
        spec = pcb.design_robot_pcb_suite("clinical_6dof_incomplete")
        with tempfile.TemporaryDirectory() as tmp:
            files = pcb.export_hardware_package(spec, tmp)
            self.assertEqual(len(files), 4)
            root = pathlib.Path(tmp)

            loaded_spec = json.loads((root / "pcb_hardware_spec.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded_spec["profile"], "clinical_6dof_incomplete")

            drc = json.loads((root / "kicad_drc_rules.json").read_text(encoding="utf-8"))
            self.assertIn("Power_Bus_Phase", drc["netclasses"])
            self.assertEqual(drc["netclasses"]["Patient_TypeBF_Iso"]["milled_slot_mm"], 1.5)

            with (root / "bom_starter.csv").open(encoding="utf-8") as f:
                rows = list(csv.reader(f))
            self.assertGreaterEqual(len(rows), 8)

            cir = (root / "motor_driver_halfbridge.cir").read_text(encoding="utf-8")
            for token in (".title", ".tran", ".end", "R_SHUNT", "PULSE(", "SW_FET"):
                self.assertIn(token, cir)


if __name__ == "__main__":
    unittest.main()
