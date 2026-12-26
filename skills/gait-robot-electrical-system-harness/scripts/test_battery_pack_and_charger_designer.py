#!/usr/bin/env python3
"""Unit tests for battery_pack_and_charger_designer.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battery_pack_and_charger_designer as bpc  # noqa: E402


class TestBatteryPackAndChargerDesigner(unittest.TestCase):
    def test_gaitlite_w1_profile_passes_and_un38_3(self) -> None:
        r = bpc.design_battery_and_charger("gaitlite_w1")
        self.assertTrue(r["all_checks_ok"], f"Failed checks: {r['checks']}")
        self.assertEqual(r["pack"]["config"], "6S1P")
        self.assertLess(r["pack"]["energy_wh"], 100.0)
        self.assertGreaterEqual(r["pack"]["runtime_nom_h"], 2.0)
        self.assertGreaterEqual(r["pack"]["cdr_safety_margin_x"], 3.0)
        # BQ25756 FB bottom resistor for 25.2 V (~16.2 kOhm E96)
        self.assertAlmostEqual(r["charger_and_bms"]["bq25756_fb_divider"]["r_bot_e96_ohm"], 16200.0, delta=200.0)
        # BQ34Z100-R2 6S divider (~442 kOhm)
        self.assertAlmostEqual(r["charger_and_bms"]["bq34z100_voltage_divider"]["r_series_std_ohm"], 442000.0, delta=10000.0)
        self.assertTrue(r["charger_and_bms"]["bq34z100_voltage_divider"]["pin_under_1v_ok"])

    def test_exo_12dof_profile_passes_and_15s_dividers(self) -> None:
        r = bpc.design_battery_and_charger("exo_12dof")
        self.assertTrue(r["all_checks_ok"], f"Failed checks: {r['checks']}")
        self.assertEqual(r["pack"]["config"], "15S2P")
        self.assertAlmostEqual(r["pack"]["energy_wh"], 576.0, delta=1.0)
        self.assertGreaterEqual(r["pack"]["runtime_nom_h"], 2.5)
        self.assertEqual(r["charger_and_bms"]["bq25756_btst_diode"]["vrrm_v"], 100.0)
        # BQ25756 FB bottom resistor for 54.0 V (~7.32 kOhm E96)
        self.assertAlmostEqual(r["charger_and_bms"]["bq25756_fb_divider"]["r_bot_e96_ohm"], 7320.0, delta=200.0)
        # BQ34Z100-R2 15S divider (1.0 MOhm)
        self.assertEqual(r["charger_and_bms"]["bq34z100_voltage_divider"]["r_series_std_ohm"], 1000000.0)
        self.assertTrue(r["charger_and_bms"]["bq34z100_voltage_divider"]["pin_under_1v_ok"])
        self.assertLess(r["charger_and_bms"]["precharge_network"]["inrush_with_pchg_a"], 5.0)

    def test_bq25756_fb_formula_matches_ti_4s_example(self) -> None:
        # TI datasheet example: 4S Li-ion 16.8V -> R_BOT ~ 25.09 kOhm (E96 24.9k)
        fb = bpc.calc_bq25756_fb(16.8)
        self.assertAlmostEqual(fb["r_bot_exact_ohm"], 25090.0, delta=100.0)

    def test_bq34z100_divider_13s_matches_ti_trm(self) -> None:
        # 13S Li-ion 54.6V -> R_SERIES ~ 984.5 kOhm (std 1.0 MOhm)
        dv = bpc.calc_bq34z100_divider(54.6)
        self.assertAlmostEqual(dv["r_series_exact_ohm"], 984500.0, delta=2000.0)
        self.assertTrue(dv["pin_under_1v_ok"])


if __name__ == "__main__":
    unittest.main()
