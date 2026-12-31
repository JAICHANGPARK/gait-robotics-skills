#!/usr/bin/env python3
"""Unit tests for clean-room step_hardware_fit_validator.py.

Pure Python 3 stdlib at module top-level. OCCT tests run when build123d is
installed (e.g. `uv run --no-project --offline --with build123d python3 -m unittest ...`)
and skip gracefully under plain stdlib Python.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPT = SCRIPT_DIR / "step_hardware_fit_validator.py"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import step_hardware_fit_validator as val  # noqa: E402

HAS_BUILD123D = importlib.util.find_spec("build123d") is not None


class TestStdlibInterface(unittest.TestCase):
    def test_fdm_defaults_and_cli_help(self) -> None:
        r = subprocess.run([sys.executable, str(SCRIPT), "fdm-defaults"], check=True, capture_output=True, text=True)
        data = json.loads(r.stdout)
        self.assertAlmostEqual(data["slip_fit_clearance_mm"], 0.35)
        self.assertAlmostEqual(data["snap_bead_interference_mm"], 0.35)
        self.assertAlmostEqual(data["lead_in_chamfer_mm"], 0.9)
        self.assertAlmostEqual(data["pcb_radial_clearance_mm"], 0.7)
        self.assertIn("rectangular_cells_and_pcbs", data["pocket_rules"])
        h = subprocess.run([sys.executable, str(SCRIPT), "--help"], check=True, capture_output=True, text=True)
        self.assertIn("probe", h.stdout)
        self.assertIn("validate", h.stdout)


@unittest.skipUnless(HAS_BUILD123D, "build123d not installed in this Python interpreter")
class TestOcctStepFitValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import build123d as bd

        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)

        # Synthetic PCB: 80x50x1.6 mm slab (X:[0,80], Y:[0,50], Z:[0,1.6])
        pcb_slab = bd.Solid.make_box(80.0, 50.0, 1.6)
        # Tall capacitor on top: X:[20,30], Y:[20,30], Z:[1.6,15.6] -> H=14.0 mm
        tall_cap = bd.Solid.make_box(10.0, 10.0, 14.0).moved(bd.Location((20.0, 20.0, 1.6)))
        # Bottom SMD part: X:[40,46], Y:[20,26], Z:[-2.0,0.0] -> depth=2.0 mm
        bot_smd = bd.Solid.make_box(6.0, 6.0, 2.0).moved(bd.Location((40.0, 20.0, -2.0)))
        # Right-angle edge-overhanging connector on X+: X:[76,85], Y:[18,32], Z:[1.6,11.6]
        edge_conn = bd.Solid.make_box(9.0, 14.0, 10.0).moved(bd.Location((76.0, 18.0, 1.6)))

        board = bd.Compound(children=[pcb_slab, tall_cap, bot_smd, edge_conn])
        cls.board_step = cls.tmp / "synth_board.step"
        bd.export_step(board, str(cls.board_step))

        # Clean hollow 1-solid enclosure with 2.5 mm walls, 0.7 mm radial clearance, open X+ port
        outer = bd.Solid.make_box(90.0, 56.4, 24.0).moved(bd.Location((-3.2, -3.2, -5.5)))
        inner = bd.Solid.make_box(81.4, 51.4, 19.0).moved(bd.Location((-0.7, -0.7, -3.0)))
        port_cut = bd.Solid.make_box(12.0, 16.0, 12.0).moved(bd.Location((79.0, 17.0, 0.6)))
        enc_clean = (outer - inner) - port_cut
        cls.enc_clean_step = cls.tmp / "enc_clean.step"
        bd.export_step(enc_clean, str(cls.enc_clean_step))

        # Colliding enclosure: add internal boss penetrating tall capacitor X:[22,28], Y:[22,28], Z:[10,18.5]
        boss = bd.Solid.make_box(6.0, 6.0, 8.5).moved(bd.Location((22.0, 22.0, 10.0)))
        enc_collide = enc_clean + boss
        cls.enc_collide_step = cls.tmp / "enc_collide.step"
        bd.export_step(enc_collide, str(cls.enc_collide_step))

        # Stray-sliver enclosure: detached 1x1x1 mm cube -> 2 solids
        sliver = bd.Solid.make_box(1.0, 1.0, 1.0).moved(bd.Location((100.0, 0.0, 0.0)))
        enc_sliver = bd.Compound(children=[enc_clean, sliver])
        cls.enc_sliver_step = cls.tmp / "enc_sliver.step"
        bd.export_step(enc_sliver, str(cls.enc_sliver_step))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_probe_synthetic_pcb_step(self) -> None:
        rep = val.probe_board_step(self.board_step)
        self.assertEqual(rep["solid_count"], 4)
        self.assertEqual(rep["invalid_solids"], 0)
        self.assertAlmostEqual(rep["detected_pcb_slab"]["thickness_mm"], 1.6, places=2)
        self.assertAlmostEqual(rep["max_top_height_mm"], 14.0, places=2)
        self.assertAlmostEqual(rep["max_bottom_depth_mm"], 2.0, places=2)
        self.assertGreaterEqual(rep["edge_connectors_count"], 1)
        x_plus = [c for c in rep["edge_connectors"] if "X+" in c["edges"]]
        self.assertTrue(len(x_plus) >= 1)
        self.assertAlmostEqual(x_plus[0]["overhang_mm"]["X+"], 5.0, places=2)

    def test_validate_clean_enclosure_and_aligned_port(self) -> None:
        port = {"name": "X_CONN", "x0": 79.0, "y0": 17.0, "z0": 0.6, "x1": 90.0, "y1": 33.0, "z1": 12.6}
        rep = val.validate_enclosure_vs_board(
            self.enc_clean_step,
            self.board_step,
            expected_solids=1,
            locate=True,
            port_boxes=[port],
            check_port_clear=True,
        )
        self.assertTrue(rep["ok"], msg=json.dumps(rep, indent=2))
        self.assertTrue(rep["enclosure_hygiene"]["solid_count_ok"])
        self.assertEqual(rep["interference_vol_mm3"], 0.0)
        self.assertEqual(rep["port_checks"][0]["status"], "ALIGNED")
        self.assertEqual(rep["port_checks"][0]["enclosure_blocked_mm3"], 0.0)

    def test_validate_catches_collision_sliver_and_port_miss(self) -> None:
        # 1) Collision with exact bbox check
        rep_col = val.validate_enclosure_vs_board(
            self.enc_collide_step,
            self.board_step,
            expected_solids=1,
            locate=True,
        )
        self.assertFalse(rep_col["ok"])
        self.assertFalse(rep_col["interference_ok"])
        # Expected overlap: 6x6x(15.6-10.0) = 201.6 mm3
        self.assertAlmostEqual(rep_col["interference_vol_mm3"], 201.6, delta=0.5)
        self.assertGreaterEqual(len(rep_col["collision_chunks"]), 1)
        c0 = rep_col["collision_chunks"][0]["bbox"]
        self.assertAlmostEqual(c0["x0"], 22.0, delta=0.1)
        self.assertAlmostEqual(c0["x1"], 28.0, delta=0.1)
        self.assertAlmostEqual(c0["z1"], 15.6, delta=0.1)

        # 2) Stray sliver (2 solids instead of 1)
        rep_slv = val.validate_enclosure_vs_board(
            self.enc_sliver_step,
            self.board_step,
            expected_solids=1,
        )
        self.assertFalse(rep_slv["ok"])
        self.assertEqual(rep_slv["enclosure_hygiene"]["solid_count"], 2)
        self.assertFalse(rep_slv["enclosure_hygiene"]["solid_count_ok"])

        # 3) Misaligned port box (MISS — above PCB slab Z>1.6, far from connector Y:[18,32])
        bad_port = {"name": "BAD_PORT", "x0": 79.0, "y0": 40.0, "z0": 3.0, "x1": 90.0, "y1": 49.0, "z1": 10.0}
        rep_miss = val.validate_enclosure_vs_board(
            self.enc_clean_step,
            self.board_step,
            port_boxes=[bad_port],
        )
        self.assertFalse(rep_miss["ok"])
        self.assertEqual(rep_miss["port_checks"][0]["status"], "MISS")
        self.assertEqual(rep_miss["port_checks"][0]["board_overlap_mm3"], 0.0)


if __name__ == "__main__":
    unittest.main()
