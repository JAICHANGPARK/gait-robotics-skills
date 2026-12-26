#!/usr/bin/env python3
"""Unit tests for Cauer RC PCB thermal simulator & AI-assisted PCB artwork planner."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ai_pcb_artwork_planner as ai_pcb  # noqa: E402
import pcb_and_driver_designer as pcb  # noqa: E402
import pcb_thermal_simulator as th  # noqa: E402


class TestPcbThermalSimulator(unittest.TestCase):
    def test_thermal_via_monotonicity_and_ipc2152(self) -> None:
        r4 = th.thermal_via_array_rth(n_vias=4)
        r16 = th.thermal_via_array_rth(n_vias=16)
        r36 = th.thermal_via_array_rth(n_vias=36)
        self.assertGreater(r4, r16)
        self.assertGreater(r16, r36)

        w_2221 = pcb.ipc2221_trace_width_mm(18.0, cu_oz=3.0, temp_rise_c=20.0)
        w_2152 = th.ipc2152_plane_assisted_width_mm(18.0, cu_oz=3.0, temp_rise_c=20.0)
        self.assertLess(w_2152, w_2221)

    def test_all_profiles_nominal_and_throttled_safe(self) -> None:
        for profile in pcb.ROBOT_PCB_PROFILES:
            for sc in ("level_walk_30min", "stair_climb_burst_60s", "motor_stall_10s", "high_ambient_35c_walk"):
                res = th.simulate_cauer_thermal(profile, sc, enable_thermal_throttle=True)
                self.assertTrue(res["silicon_ok"], f"Silicon failed: {profile}/{sc} -> {res}")
                self.assertGreater(res["t_j_peak_c"], res["ambient_c"])
                self.assertLessEqual(res["t_skin_peak_c"], 43.0, f"Skin limit exceeded: {profile}/{sc} -> {res}")

    def test_unthrottled_high_ambient_detects_hotter_temp(self) -> None:
        hot_no_throt = th.simulate_cauer_thermal(
            "complete_sci_12dof", "stair_climb_burst_60s", ambient_c=38.0, heatsink_rth_ca=6.5, enable_thermal_throttle=False
        )
        hot_throt = th.simulate_cauer_thermal(
            "complete_sci_12dof", "stair_climb_burst_60s", ambient_c=38.0, heatsink_rth_ca=6.5, enable_thermal_throttle=True
        )
        self.assertGreater(hot_no_throt["t_skin_peak_c"], hot_throt["t_skin_peak_c"])
        self.assertIn(hot_no_throt["iec60601_skin_status"], ("DISCLOSURE_REQUIRED_41_43C", "FAIL_EXCEEDS_43C"))

    def test_ngspice_cauer_netlist_valid(self) -> None:
        cir = th.render_ngspice_cauer_netlist("complete_sci_12dof")
        for token in (".title", "R_JC", "C_J", "R_CB", "R_SKIN", ".tran", ".end"):
            self.assertIn(token, cir)


class TestAiPcbArtworkPlanner(unittest.TestCase):
    def test_profile_eligibility_and_export(self) -> None:
        lw = ai_pcb.build_ai_artwork_plan("lightweight_hip_qdd")
        sci = ai_pcb.build_ai_artwork_plan("complete_sci_12dof")
        afo = ai_pcb.build_ai_artwork_plan("stroke_afo_ankle")

        self.assertTrue(lw["full_ai_eligible"])
        self.assertFalse(sci["full_ai_eligible"])
        self.assertEqual(sci["layout_mode"], "hybrid_power_locked_required")
        self.assertIn("Power_Bus_Phase", sci["ignored_net_classes"])
        self.assertIn("Patient_TypeBF_Iso", afo["ignored_net_classes"])

        with tempfile.TemporaryDirectory() as tmp:
            files = ai_pcb.export_ai_artwork_package("clinical_6dof_incomplete", tmp)
            self.assertEqual(len(files), 4)
            root = pathlib.Path(tmp)
            constraints = json.loads((root / "ai_layout_constraints.json").read_text(encoding="utf-8"))
            self.assertIn("Patient_TypeBF_Iso", constraints["ignored_net_classes"])
            ato = (root / "board_constraints.ato").read_text(encoding="utf-8")
            self.assertIn("module GaitExoDriverBoard:", ato)
            self.assertIn("2xMOPP", ato)


if __name__ == "__main__":
    unittest.main()
