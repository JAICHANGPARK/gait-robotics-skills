#!/usr/bin/env python3
"""Pure-stdlib unit tests for cad_interface_clearance_auditor.py (incl. negative tests)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cad_interface_clearance_auditor as aud  # noqa: E402


class TestCadInterfaceClearanceAuditor(unittest.TestCase):
    def test_01_valid_qdd_contract_passes(self) -> None:
        rep = aud.run_audit(aud._demo_contract())
        self.assertTrue(rep["all_checks_ok"], rep)
        self.assertEqual(rep["interfaces"]["failed_pairs"], 0)
        self.assertEqual(rep["axial_retention"]["failed_members"], 0)
        self.assertTrue(rep["parameter_expectations"]["ok"])

    def test_02_rejects_zero_mm_rotating_clearance_seizure(self) -> None:
        res = aud.evaluate_interface_contract([
            {
                "a": "QDD_Housing",
                "b": "Output_Carrier",
                "kind": "CLEAR",
                "min_gap_mm": 1.5,
                "measured_dist_mm": 0.0,
            }
        ])
        self.assertFalse(res["ok"])
        self.assertIn("zero_clearance_seizure", res["failures"][0])

    def test_03_rejects_rub_without_declared_bearing_surface(self) -> None:
        res = aud.evaluate_interface_contract([
            {
                "a": "Rotor_Hub",
                "b": "Housing_Face",
                "kind": "RUB",
                "bearing_element": "",
                "measured_dist_mm": 0.0,
            }
        ])
        self.assertFalse(res["ok"])
        self.assertIn("rub_missing_bearing_element", res["failures"][0])

    def test_04_rejects_spacer_only_or_single_side_axial_retention(self) -> None:
        res = aud.audit_axial_retention_chains([
            {
                "member": "Planet_Carrier",
                "plus_stop_chain": ["washer", "spacer"],
                "minus_stop_chain": ["shoulder"],
            },
            {
                "member": "Input_Shaft",
                "plus_stop_chain": ["circlip"],
                "minus_stop_chain": [],
            },
        ])
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_members"], 2)
        self.assertIn("terminal_is_floating_element:spacer", res["failures"][0])
        self.assertIn("empty_stop_chain", res["failures"][1])

    def test_05_rejects_invalid_planetary_assembly_and_mass_drift(self) -> None:
        res = aud.audit_parameter_expectations({
            "planetary_stages": [
                {
                    "name": "bad_stage",
                    "z_sun": 19,
                    "z_planet": 20,
                    "z_ring": 60,
                    "n_planets": 3,
                    "module_mm": 1.0,
                }
            ],
            "expected_envelope": {
                "mass_kg_min": 1.0,
                "mass_kg_max": 2.0,
                "actual_mass_kg": 2.75,
            },
        })
        self.assertFalse(res["ok"])
        joined = " | ".join(res["failures"])
        self.assertIn("center_distance_mismatch", joined)
        self.assertIn("assembly_condition_fail", joined)
        self.assertIn("mass_out_of_expected_band", joined)

    def test_06_cli_demo_exits_zero(self) -> None:
        rc = aud.main(["--demo"])
        self.assertEqual(rc, 0)

    def test_07_wolfrom_exact_kinematics_960_frames(self) -> None:
        ok_res = aud.verify_wolfrom_kinematics_960_frames(
            z_sun=18, z_p1=21, z_p2=18, z_r1=60, z_r2=57, n_frames=960, n_planets=3
        )
        self.assertTrue(ok_res["ok"], ok_res)
        self.assertEqual(ok_res["frames_verified"], 960)
        self.assertLess(ok_res["max_velocity_error_rad_s"], 1e-10)
        self.assertGreater(ok_res["reduction_ratio"], 15.0)
        bad_res = aud.verify_wolfrom_kinematics_960_frames(
            z_sun=18, z_p1=20, z_p2=18, z_r1=60, z_r2=57, n_frames=960, n_planets=3
        )
        self.assertFalse(bad_res["ok"])
        self.assertIn("stage1_center_mismatch", " | ".join(bad_res["issues"]))

    def test_08_planetary_exact_kinematics_960_frames(self) -> None:
        ok_res = aud.verify_planetary_kinematics_960_frames(
            z_sun=12, z_planet=24, z_ring=60, n_frames=960, n_planets=3
        )
        self.assertTrue(ok_res["ok"], ok_res)
        self.assertEqual(ok_res["frames_verified"], 960)
        self.assertEqual(ok_res["reduction_ratio"], 6.0)
        self.assertEqual(ok_res["output_over_input_exact"], "1/6")
        self.assertLess(ok_res["max_velocity_error_rad_s"], 1e-10)
        bad_res = aud.verify_planetary_kinematics_960_frames(
            z_sun=18, z_planet=12, z_ring=42, n_frames=960, n_planets=3
        )
        self.assertTrue(bad_res["ok"])
        self.assertAlmostEqual(bad_res["reduction_ratio"], 3.3333, places=3)
        bad_geo = aud.verify_planetary_kinematics_960_frames(
            z_sun=12, z_planet=20, z_ring=60, n_frames=960, n_planets=3
        )
        self.assertFalse(bad_geo["ok"])
        self.assertIn("center_distance_mismatch", " | ".join(bad_geo["issues"]))


if __name__ == "__main__":
    unittest.main()
