#!/usr/bin/env python3
"""Unit tests for the 14-point pre-order PCB DFM & sanity auditor."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import full_eda_board_generator as eda  # noqa: E402
import pcb_14point_preorder_auditor as aud  # noqa: E402


def _minimal_clean_rect_board() -> dict:
    """Minimal synthetic 60x40 mm board passing all 14 critical gates."""
    vias = []
    # Perimeter GND stitching every 10 mm along all 4 edges
    for x in (3.0, 15.0, 27.0, 39.0, 51.0, 57.0):
        vias.append({"x": x, "y": 3.0, "size": 0.44, "drill": 0.22, "net": "GND"})
        vias.append({"x": x, "y": 37.0, "size": 0.44, "drill": 0.22, "net": "GND"})
    for y in (13.0, 25.0):
        vias.append({"x": 3.0, "y": y, "size": 0.44, "drill": 0.22, "net": "GND"})
        vias.append({"x": 57.0, "y": y, "size": 0.44, "drill": 0.22, "net": "GND"})
    return {
        "name": "SyntheticClean-4L",
        "shape": "rect",
        "w_mm": 60.0,
        "h_mm": 40.0,
        "stackup": [("F.Cu",), ("In1.Cu",), ("In2.Cu",), ("B.Cu",)],
        "footprints": [
            {
                "ref": "H1", "value": "M3", "footprint": "MountingHole:M3", "category": "mh",
                "x": 5.0, "y": 5.0, "rot": 0.0, "pads": [],
            },
            {
                "ref": "U1", "value": "STM32G474", "footprint": "LQFP-48", "category": "lqfp",
                "x": 30.0, "y": 20.0, "rot": 0.0,
                "pads": [
                    {"num": "1", "rx": -2.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "3V3", "pad_type": "smd"},
                    {"num": "2", "rx": 2.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "GND", "pad_type": "smd"},
                ],
            },
            {
                "ref": "J_SWD", "value": "TC2030_SWD", "footprint": "Tag-Connect:TC2030", "category": "conn",
                "x": 45.0, "y": 20.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 0.7, "h": 0.7, "net": "3V3", "pad_type": "smd"}],
            },
            {
                "ref": "C1", "value": "10uF", "footprint": "C_0603", "category": "c0402",
                "x": 26.5, "y": 20.0, "rot": 0.0,
                "pads": [
                    {"num": "1", "rx": 1.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "3V3", "pad_type": "smd"},
                    {"num": "2", "rx": -1.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "GND", "pad_type": "smd"},
                ],
            },
            {
                "ref": "TP1", "value": "TP_3V3", "footprint": "TestPoint", "category": "tp",
                "x": 20.0, "y": 15.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 1.0, "h": 1.0, "net": "3V3", "pad_type": "smd"}],
            },
            {
                "ref": "TP2", "value": "TP_GND", "footprint": "TestPoint", "category": "tp",
                "x": 20.0, "y": 18.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 1.0, "h": 1.0, "net": "GND", "pad_type": "smd"}],
            },
        ],
        "segments": [
            {"layer": "F.Cu", "x1": 27.5, "y1": 20.0, "x2": 28.0, "y2": 20.0, "width": 0.25, "net": "3V3"},
        ],
        "vias": vias,
        "zones": [{"layer": "In1.Cu", "net": "GND", "shape": "rect", "x1": 1.0, "y1": 1.0, "x2": 59.0, "y2": 39.0}],
    }


class TestPcb14PointPreorderAuditor(unittest.TestCase):
    def test_full_eda_suite_passes_all_critical_gates(self) -> None:
        model = eda.build_full_model(hub_layers=8, wireless_ic="nrf54l15")
        audit = aud.audit_suite_14_gates(model)
        self.assertEqual(audit["boards_audited"], 4)
        for bk, br in audit["boards"].items():
            self.assertEqual(len(br["gates"]), 14, f"{bk} missing gates")
            failed = [f"G{g['gate']}:{g['slug']}: {g['summary']}" for g in br["gates"] if g["status"] == "FAIL"]
            self.assertEqual(br["critical_failures"], 0, f"{bk} critical failures: {failed}")
        self.assertTrue(audit["ready_for_cam_review"])

    def test_fault_g4_excessive_dnp_bulk_cap(self) -> None:
        b = _minimal_clean_rect_board()
        res = aud.audit_board_14_gates(b, dnp_caps_uf={"3V3": 300.0})
        g4 = next(g for g in res["gates"] if g["gate"] == 4)
        self.assertEqual(g4["status"], "FAIL")

    def test_fault_g5_same_net_via_sliver_under_009mm(self) -> None:
        b = _minimal_clean_rect_board()
        # Two same-net vias with diameter 0.44 mm placed 0.49 mm apart -> gap = 0.05 mm (< 0.09 mm!)
        b["vias"].append({"x": 30.0, "y": 30.0, "size": 0.44, "drill": 0.22, "net": "3V3"})
        b["vias"].append({"x": 30.49, "y": 30.0, "size": 0.44, "drill": 0.22, "net": "3V3"})
        res = aud.audit_board_14_gates(b)
        g5 = next(g for g in res["gates"] if g["gate"] == 5)
        self.assertEqual(g5["status"], "FAIL")
        self.assertGreaterEqual(g5["metrics"]["sliver_count"], 1)

    def test_fault_g7_mlcc_within_25mm_edge(self) -> None:
        b = _minimal_clean_rect_board()
        b["footprints"].append({
            "ref": "C_BAD", "value": "100nF", "footprint": "C_0402", "category": "c0402",
            "x": 1.75, "y": 20.0, "rot": 0.0,
            "pads": [
                {"num": "1", "rx": -0.5, "ry": 0.0, "w": 0.4, "h": 0.4, "net": "3V3", "pad_type": "smd"},
                {"num": "2", "rx": 0.5, "ry": 0.0, "w": 0.4, "h": 0.4, "net": "GND", "pad_type": "smd"},
            ],
        })
        res = aud.audit_board_14_gates(b)
        g7 = next(g for g in res["gates"] if g["gate"] == 7)
        self.assertEqual(g7["status"], "FAIL")

    def test_fault_g10_standoff_trace_intrusion(self) -> None:
        b = _minimal_clean_rect_board()
        # H1 is at (5.0, 5.0); trace at x=7.95 with width 0.20 -> clearance = 2.85 mm (< 2.89 mm!)
        b["segments"].append({"layer": "F.Cu", "x1": 7.95, "y1": 2.0, "x2": 7.95, "y2": 8.0, "width": 0.20, "net": "48V"})
        res = aud.audit_board_14_gates(b)
        g10 = next(g for g in res["gates"] if g["gate"] == 10)
        self.assertEqual(g10["status"], "FAIL")

    def test_fault_g11_duplicate_and_dangling_stub(self) -> None:
        b = _minimal_clean_rect_board()
        # Exact duplicate segment
        b["segments"].append(copy.deepcopy(b["segments"][0]))
        # Isolated dangling floating stub
        b["segments"].append({"layer": "In2.Cu", "x1": 10.0, "y1": 10.0, "x2": 14.0, "y2": 10.0, "width": 0.15, "net": "ORPHAN"})
        res = aud.audit_board_14_gates(b)
        g11 = next(g for g in res["gates"] if g["gate"] == 11)
        self.assertEqual(g11["status"], "FAIL")
        self.assertEqual(g11["metrics"]["duplicate_segments"], 1)
        self.assertGreaterEqual(g11["metrics"]["dangling_stub_endpoints"], 2)

    def test_fault_g12_perimeter_gap_over_25mm(self) -> None:
        b = _minimal_clean_rect_board()
        b["vias"] = [{"x": 3.0, "y": 3.0, "size": 0.44, "drill": 0.22, "net": "GND"},
                     {"x": 57.0, "y": 3.0, "size": 0.44, "drill": 0.22, "net": "GND"}]
        res = aud.audit_board_14_gates(b)
        g12 = next(g for g in res["gates"] if g["gate"] == 12)
        self.assertEqual(g12["status"], "FAIL")
        self.assertGreater(g12["metrics"]["max_perimeter_gap_mm"], 25.0)

    def test_fault_g13_rule_drift_and_report_export(self) -> None:
        b = _minimal_clean_rect_board()
        b["drc_rules"] = {"min_clearance_mm": 0.09}
        res = aud.audit_board_14_gates(b)
        g13 = next(g for g in res["gates"] if g["gate"] == 13)
        self.assertEqual(g13["status"], "FAIL")
        # Export check
        suite = {"suite_name": "TestSuite", "boards_audited": 1, "critical_failures": res["critical_failures"],
                 "advisories": res["advisories"], "ready_for_cam_review": False, "boards": {"syn": res}}
        with tempfile.TemporaryDirectory() as td:
            paths = aud.export_14point_audit_report(suite, td)
            self.assertEqual(len(paths), 3)
            for p_str in paths.values():
                self.assertTrue(Path(p_str).exists())
            parsed = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
            self.assertEqual(parsed["boards"]["syn"]["gates"][12]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
