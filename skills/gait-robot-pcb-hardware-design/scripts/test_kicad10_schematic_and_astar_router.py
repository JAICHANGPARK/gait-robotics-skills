#!/usr/bin/env python3
"""Unit tests for kicad10_schematic_generator.py and octilinear_astar_router.py (pure stdlib)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import kicad10_schematic_generator as sch_gen  # noqa: E402
import octilinear_astar_router as router_mod  # noqa: E402


SYNTHETIC_PCB = """\
(kicad_pcb (version 20241229) (generator "unit_test")
  (layers (0 "F.Cu" signal) (31 "B.Cu" signal))
  (footprint "Resistor_SMD:R_0603"
    (at 10 10 0)
    (property "Reference" "R1")
    (property "Value" "10k")
    (pad "1" smd rect (at -0.8 0) (size 0.8 0.9) (layers "F.Cu") (net "3V3"))
    (pad "2" smd rect (at 0.8 0) (size 0.8 0.9) (layers "F.Cu") (net "SIG_A"))
  )
  (footprint "Capacitor_SMD:C_0603"
    (at 14 10 0)
    (property "Reference" "C_MCU1")
    (property "Value" "100nF")
    (pad "1" smd rect (at -0.8 0) (size 0.8 0.9) (layers "F.Cu") (net "3V3"))
    (pad "2" smd rect (at 0.8 0) (size 0.8 0.9) (layers "F.Cu") (net "GND"))
  )
  (footprint "Connector_JST:SM04B"
    (at 20 10 0)
    (property "Reference" "J_CAN1")
    (property "Value" "CAN_4P")
    (pad "1" smd rect (at -1.5 0) (size 0.6 1.2) (layers "F.Cu") (net "CAN_H"))
    (pad "2" smd rect (at -0.5 0) (size 0.6 1.2) (layers "F.Cu") (net "CAN_L"))
    (pad "3" smd rect (at 0.5 0) (size 0.6 1.2) (layers "F.Cu") (net "3V3"))
    (pad "4" smd rect (at 1.5 0) (size 0.6 1.2) (layers "F.Cu") (net "GND"))
  )
  (footprint "MountingHole:MountingHole_3.2mm_M3"
    (at 4 4 0)
    (property "Reference" "H1")
    (property "Value" "M3")
    (pad "1" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu"))
  )
)
"""


class TestKicad10SchematicGenerator(unittest.TestCase):
    def test_extract_netlist_and_generate_sch_from_synthetic_pcb(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pcb_p = pathlib.Path(td) / "demo.kicad_pcb"
            sch_p = pathlib.Path(td) / "demo.kicad_sch"
            pcb_p.write_text(SYNTHETIC_PCB, encoding="utf-8")

            comps = sch_gen.extract_pcb_netlist(pcb_p)
            refs = {c["ref"] for c in comps}
            self.assertEqual(refs, {"R1", "C_MCU1", "J_CAN1", "H1"})
            by_ref = {c["ref"]: c for c in comps}
            self.assertEqual(by_ref["R1"]["pins"]["2"], "SIG_A")
            self.assertEqual(by_ref["J_CAN1"]["pins"]["1"], "CAN_H")

            stats = sch_gen.generate_kicad_sch(pcb_p, sch_p, title="Unit Test Demo")
            self.assertTrue(sch_p.exists())
            sch_txt = sch_p.read_text(encoding="utf-8")
            self.assertIn("(kicad_sch", sch_txt)
            self.assertIn("Unit Test Demo", sch_txt)
            for ref in ("R1", "C_MCU1", "J_CAN1", "H1"):
                self.assertIn(f'"{ref}"', sch_txt)
            self.assertGreaterEqual(stats["components_synced"], 4)

    def test_classify_block_no_non_j_in_connectors_on_production_sample(self) -> None:
        sample_pcb = (
            REPO_ROOT
            / "samples/heavy-48v-gait-assist/pcb_eda/titanstride_h48_bms_4l.kicad_pcb"
        )
        self.assertTrue(sample_pcb.exists(), f"Missing sample PCB: {sample_pcb}")
        comps = sch_gen.extract_pcb_netlist(sample_pcb)
        self.assertGreater(len(comps), 10)
        misplaced = [
            c["ref"]
            for c in comps
            if sch_gen.classify_block(c) == "CONNECTORS" and not c["ref"].startswith("J_")
        ]
        self.assertEqual(misplaced, [], f"Non-J parts misclassified in CONNECTORS: {misplaced}")


class TestOctilinearAStarRouter(unittest.TestCase):
    def test_segments_intersect_cross_and_parallel(self) -> None:
        a = {"x1": 0.0, "y1": 0.0, "x2": 10.0, "y2": 10.0}
        b = {"x1": 0.0, "y1": 10.0, "x2": 10.0, "y2": 0.0}
        c = {"x1": 0.0, "y1": 2.0, "x2": 10.0, "y2": 12.0}
        d = {"x1": 12.0, "y1": 0.0, "x2": 20.0, "y2": 0.0}
        self.assertTrue(router_mod.segments_intersect(a, b))
        self.assertFalse(router_mod.segments_intersect(a, c))
        self.assertFalse(router_mod.segments_intersect(a, d))

    def test_count_same_layer_shorts(self) -> None:
        segs = [
            {"layer": "F.Cu", "x1": 0.0, "y1": 5.0, "x2": 10.0, "y2": 5.0, "net": "N1"},
            {"layer": "F.Cu", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 10.0, "net": "N2"},
            {"layer": "B.Cu", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 10.0, "net": "N3"},
            {"layer": "F.Cu", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 10.0, "net": "N1"},
        ]
        shorts, samples = router_mod.count_same_layer_shorts(segs)
        # Both F.Cu N1 segments cross F.Cu N2 (B.Cu N3 is on a different layer).
        self.assertEqual(shorts, 2)
        self.assertIn("N1<->N2", samples[0][2])

    def test_astar_routes_around_mopp_keepout_with_zero_shorts(self) -> None:
        r = router_mod.OctilinearAStarRouter(
            shape="rect",
            w_mm=40.0,
            h_mm=30.0,
            mopp_slot={"x": 20.0, "y": 15.0, "w": 4.0, "h": 12.0},
            grid_mm=1.0,
            margin_mm=1.5,
        )
        ok1 = r.route_net(6.0, 15.0, 34.0, 15.0, ["F.Cu", "B.Cu"], 0.25, "SIG_1")
        ok2 = r.route_net(6.0, 12.0, 34.0, 18.0, ["F.Cu", "B.Cu"], 0.25, "SIG_2")
        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertGreater(len(r.committed_segs), 2)
        shorts, samples = router_mod.count_same_layer_shorts(r.committed_segs)
        self.assertEqual(shorts, 0, f"Unexpected shorts: {samples}")
        # Verify no segment midpoint falls inside the milled MOPP slot
        for seg in r.committed_segs:
            mx = 0.5 * (seg["x1"] + seg["x2"])
            my = 0.5 * (seg["y1"] + seg["y2"])
            inside_slot = (18.0 <= mx <= 22.0) and (9.0 <= my <= 21.0)
            self.assertFalse(inside_slot, f"Segment crossed MOPP slot: {seg}")


if __name__ == "__main__":
    unittest.main()
