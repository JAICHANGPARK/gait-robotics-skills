#!/usr/bin/env python3
"""Unit tests for motor_ic_mcu_and_flashing_selector.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import motor_ic_mcu_and_flashing_selector as sel


class TestMotorIcMcuAndFlashingSelector(unittest.TestCase):
    def test_drv8323_fails_48v_clamp_but_passes_24v(self) -> None:
        r48 = sel.analyze_driver_ic_datasheet("ti_drv8323rs", v_clamp_v=56.0)
        self.assertFalse(r48["voltage_ok"])
        self.assertFalse(r48["compatible"])

        r8353 = sel.analyze_driver_ic_datasheet("ti_drv8353rs", v_clamp_v=56.0)
        self.assertTrue(r8353["voltage_ok"])
        self.assertTrue(r8353["compatible"])

        r24 = sel.analyze_driver_ic_datasheet("ti_drv8323rs", v_clamp_v=28.0)
        self.assertTrue(r24["voltage_ok"])
        self.assertTrue(r24["compatible"])

    def test_gan_selects_lmg1210_and_rejects_si_driver(self) -> None:
        si_check = sel.analyze_driver_ic_datasheet("ti_drv8353rs", v_clamp_v=56.0, use_gan=True)
        self.assertFalse(si_check["gan_ok"])

        plan = sel.select_motor_compute_and_flash_plan("complete_sci_12dof", 48.0, 56.0, use_gan=True, bus="ethercat", has_vision_rl=True)
        self.assertEqual(plan["recommended_driver_ic"]["key"], "ti_lmg1210_gan")
        self.assertTrue(plan["recommended_driver_ic"]["datasheet_check"]["compatible"])

    def test_native_ethercat_selects_c2000_f28388d(self) -> None:
        plan_ti = sel.select_motor_compute_and_flash_plan("complete_sci_12dof", prefer_native_ethercat=True)
        self.assertEqual(plan_ti["recommended_motor_mcu"]["key"], "ti_f28388d_ethercat")
        self.assertIn("dslite.sh", plan_ti["recommended_motor_mcu"]["flash_commands"][0])
        self.assertIn("FoE", plan_ti["recommended_motor_mcu"]["field_ota"])

        plan_st = sel.select_motor_compute_and_flash_plan("complete_sci_12dof", prefer_native_ethercat=False)
        self.assertEqual(plan_st["recommended_motor_mcu"]["key"], "stm32g474")
        self.assertIn("STM32_Programmer_CLI", plan_st["recommended_motor_mcu"]["flash_commands"][0])

    def test_host_cpu_routing(self) -> None:
        p_sci = sel.select_motor_compute_and_flash_plan("complete_sci_12dof", has_vision_rl=True)
        self.assertEqual(p_sci["recommended_host_cpu"]["key"], "jetson_orin_nx")

        p_light = sel.select_motor_compute_and_flash_plan("lightweight_hip_qdd", 24.0, 28.0, has_vision_rl=False, bus="can_fd")
        self.assertEqual(p_light["recommended_host_cpu"]["key"], "none_mcu_only")
        self.assertEqual(p_light["recommended_motor_mcu"]["key"], "stspin32g4_sip")

    def test_export_flash_and_bringup_guide(self) -> None:
        plan = sel.select_motor_compute_and_flash_plan("complete_sci_12dof", 48.0, 56.0, False, "ethercat", True, False)
        with tempfile.TemporaryDirectory() as tmp:
            files = sel.export_flash_and_bringup_scripts(tmp, plan)
            self.assertEqual(len(files), 2)
            j = json.loads((Path(tmp) / "mcu_ic_selection_report.json").read_text(encoding="utf-8"))
            self.assertEqual(j["schema"], "motor_ic_mcu_cpu_flash_plan_v1")
            md = (Path(tmp) / "flash_and_bringup_guide.md").read_text(encoding="utf-8")
            self.assertIn("openocd", md)
            self.assertIn("0.5-1.0 A", md)
            self.assertIn("6-Step Safe Bench Bring-Up", md)


if __name__ == "__main__":
    unittest.main()
