#!/usr/bin/env python3
"""Unit tests for airflow_cfd_heatsink_simulator.py (pure Python 3 stdlib)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import airflow_cfd_heatsink_simulator as sim  # noqa: E402


class TestAirflowCFDHeatsinkSimulator(unittest.TestCase):
    def test_pq_operating_point_converges_and_ip54_reduces_flow(self) -> None:
        geom_open = sim.DuctGeometry(ip54_mesh=False)
        geom_ip54 = sim.DuctGeometry(ip54_mesh=True)
        op_open = sim.solve_pq_operating_point("sunon_40x40x10_blower", geom_open)
        op_ip54 = sim.solve_pq_operating_point("sunon_40x40x10_blower", geom_ip54)

        fan = sim.FAN_LIBRARY["sunon_40x40x10_blower"]
        dp_open, _, _, _ = sim.system_pressure_drop_pa(op_open.q_cfm, geom_open)
        dp_ip54, _, _, _ = sim.system_pressure_drop_pa(op_ip54.q_cfm, geom_ip54)

        self.assertGreater(op_open.q_cfm, 0.5)
        self.assertAlmostEqual(fan.pressure_at_cfm(op_open.q_cfm), dp_open, delta=0.5)
        self.assertAlmostEqual(fan.pressure_at_cfm(op_ip54.q_cfm), dp_ip54, delta=0.5)
        self.assertGreater(op_ip54.dp_pa, op_open.dp_pa)
        self.assertLess(op_ip54.q_cfm, op_open.q_cfm)

    def test_radial_blower_handles_high_resistance_better(self) -> None:
        tight_geom = sim.DuctGeometry(
            fin_count=32,
            fin_height_m=0.010,
            ip54_mesh=True,
            louver_open_ratio=0.38,
            k_mesh_ip54=8.0,
        )
        op_axial = sim.solve_pq_operating_point("sunon_40x40x10_axial", tight_geom)
        op_blower = sim.solve_pq_operating_point("sunon_40x40x10_blower", tight_geom)
        self.assertGreater(op_blower.dp_pa, op_axial.dp_pa)
        self.assertGreater(op_blower.q_cfm, op_axial.q_cfm)

    def test_2d_cht_forced_air_drastically_cools_vs_passive(self) -> None:
        geom = sim.DuctGeometry(ip54_mesh=True)
        passive = sim.solve_2d_cht_duct(mode="passive", fan_key="sunon_40x40x10_blower", ambient_c=25.0, geom=geom)
        forced = sim.solve_2d_cht_duct(mode="forced", fan_key="sunon_40x40x10_blower", ambient_c=25.0, geom=geom)

        self.assertTrue(passive["converged"])
        self.assertTrue(forced["converged"])
        pm = passive["metrics"]
        fm = forced["metrics"]
        self.assertGreater(pm["t_mosfet_max_c"] - fm["t_mosfet_max_c"], 20.0)
        self.assertGreater(pm["t_regen_max_c"] - fm["t_regen_max_c"], 20.0)
        self.assertLess(fm["t_skin_max_c"], pm["t_skin_max_c"])

    def test_skin_contact_stays_safe_iec60601(self) -> None:
        geom = sim.DuctGeometry(ip54_mesh=True)
        forced = sim.solve_2d_cht_duct(mode="forced", fan_key="sunon_40x40x10_blower", ambient_c=25.0, geom=geom)
        fm = forced["metrics"]
        self.assertLessEqual(fm["t_skin_max_c"], 41.0)
        self.assertTrue(fm["iec_60601_skin_pass"])

    def test_hot_ambient_40c_stays_under_limits(self) -> None:
        geom = sim.DuctGeometry(ip54_mesh=True)
        forced = sim.solve_2d_cht_duct(mode="forced", fan_key="sunon_40x40x10_blower", ambient_c=40.0, geom=geom)
        fm = forced["metrics"]
        self.assertTrue(forced["converged"])
        self.assertLess(fm["t_mosfet_max_c"], 110.0)
        self.assertLess(fm["t_regen_max_c"], 140.0)

    def test_openfoam_cht_export_creates_complete_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            created = sim.export_openfoam_cht_case(tmp, fan_key="sunon_40x40x10_blower", ambient_c=25.0, ip54_mesh=True)
            self.assertGreaterEqual(len(created), 10)
            root = Path(tmp)
            for rel in (
                "system/controlDict",
                "system/fvSchemes",
                "system/fvSolution",
                "constant/regionProperties",
                "0/air/p_rgh",
                "0/air/U",
                "0/air/T",
                "constant/solid/pcb_housing/fvOptions",
                "Allrun",
            ):
                self.assertTrue((root / rel).is_file(), f"Missing {rel}")
            p_rgh = (root / "0/air/p_rgh").read_text(encoding="utf-8")
            self.assertIn("type            fan;", p_rgh)
            self.assertIn("jumpTable       table", p_rgh)
            ctrl = (root / "system/controlDict").read_text(encoding="utf-8")
            self.assertIn("chtMultiRegionFoam", ctrl)

    def test_cli_demo_exits_zero(self) -> None:
        script = SCRIPT_DIR / "airflow_cfd_heatsink_simulator.py"
        proc = subprocess.run(
            [sys.executable, str(script), "--demo", "--ip54-mesh"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Operating Point:", proc.stdout)
        self.assertIn("Patient Skin (Cl.11)", proc.stdout)


if __name__ == "__main__":
    unittest.main()
