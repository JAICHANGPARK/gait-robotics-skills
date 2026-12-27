#!/usr/bin/env python3
"""Unit tests for PrimePCB 20-gate PCB auditor extensions & 2026 AI-PCB ecosystem."""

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

import ai_pcb_artwork_planner as planner  # noqa: E402
import full_eda_board_generator as eda  # noqa: E402
import pcb_14point_preorder_auditor as aud  # noqa: E402


def _clean_4l_board() -> dict:
    vias = []
    for x in (3.0, 15.0, 27.0, 39.0, 51.0, 57.0):
        vias.append({"x": x, "y": 3.0, "size": 0.44, "drill": 0.22, "net": "GND"})
        vias.append({"x": x, "y": 37.0, "size": 0.44, "drill": 0.22, "net": "GND"})
    for y in (13.0, 25.0):
        vias.append({"x": 3.0, "y": y, "size": 0.44, "drill": 0.22, "net": "GND"})
        vias.append({"x": 57.0, "y": y, "size": 0.44, "drill": 0.22, "net": "GND"})
    return {
        "name": "SyntheticPrime4L",
        "shape": "rect",
        "w_mm": 60.0,
        "h_mm": 40.0,
        "stackup": [("F.Cu",), ("In1.Cu",), ("In2.Cu",), ("B.Cu",)],
        "mopp_slot": None,
        "rf_keepout": None,
        "footprints": [
            {
                "ref": "U1", "value": "STM32G474", "footprint": "LQFP-48", "category": "lqfp",
                "x": 30.0, "y": 20.0, "rot": 0.0,
                "pads": [
                    {"num": "1", "rx": -2.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "3V3", "pad_type": "smd"},
                    {"num": "2", "rx": 2.0, "ry": 0.0, "w": 0.6, "h": 0.6, "net": "SIG_A", "pad_type": "smd"},
                ],
            },
            {
                "ref": "J_SWD", "value": "TC2030_SWD", "footprint": "TC2030", "category": "conn",
                "x": 45.0, "y": 20.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 0.7, "h": 0.7, "net": "3V3", "pad_type": "smd"}],
            },
            {
                "ref": "J_SIG", "value": "HDR", "footprint": "HDR_1P", "category": "conn",
                "x": 36.0, "y": 20.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 0.7, "h": 0.7, "net": "SIG_A", "pad_type": "smd"}],
            },
            {
                "ref": "TP1", "value": "TP_3V3", "footprint": "TP", "category": "tp",
                "x": 20.0, "y": 15.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 1.0, "h": 1.0, "net": "3V3", "pad_type": "smd"}],
            },
            {
                "ref": "TP2", "value": "TP_GND", "footprint": "TP", "category": "tp",
                "x": 20.0, "y": 18.0, "rot": 0.0,
                "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 1.0, "h": 1.0, "net": "GND", "pad_type": "smd"}],
            },
        ],
        "segments": [
            {"layer": "F.Cu", "x1": 28.0, "y1": 20.0, "x2": 45.0, "y2": 20.0, "width": 0.20, "net": "3V3"},
            {"layer": "F.Cu", "x1": 32.0, "y1": 20.0, "x2": 36.0, "y2": 20.0, "width": 0.20, "net": "SIG_A"},
        ],
        "vias": vias,
        "zones": [{"layer": "In1.Cu", "net": "GND", "kind": "rect", "x0": 1.0, "y0": 1.0, "x1": 59.0, "y1": 39.0}],
    }


class TestPrimePcb20GateAuditor(unittest.TestCase):
    def test_full_eda_suite_passes_all_20_gates_and_4_pillars(self) -> None:
        model = eda.build_full_model(hub_layers=8, wireless_ic="nrf54l15")
        audit = aud.audit_suite_20_gates(model)
        self.assertEqual(audit["audit_mode"], "primepcb_20gate")
        self.assertEqual(audit["boards_audited"], 4)
        for bk, br in audit["boards"].items():
            self.assertEqual(len(br["gates"]), 20, f"{bk} missing gates")
            self.assertEqual(set(br["primepcb_pillars"].keys()), {"Builds", "Works", "Fits", "Craft"})
            failed = [f"G{g['gate']}:{g['slug']}: {g['summary']}" for g in br["gates"] if g["status"] == "FAIL"]
            self.assertEqual(br["critical_failures"], 0, f"{bk} failures: {failed}")
        self.assertTrue(audit["ready_for_cam_review"])

    def test_fault_g15_empty_internal_plane_0pct_gerber(self) -> None:
        b = _clean_4l_board()
        b["zones"] = []
        res = aud.audit_board_primepcb_20_gates(b)
        g15 = next(g for g in res["gates"] if g["gate"] == 15)
        self.assertEqual(g15["status"], "FAIL")

    def test_fault_g16_ffc_contact_side_mismatch(self) -> None:
        b = _clean_4l_board()
        b["footprints"].append({
            "ref": "J_EINK", "value": "FPC_24P", "footprint": "FPC_24P", "category": "ffc",
            "x": 12.0, "y": 20.0, "rot": 0.0,
            "cable_contact_side": "top", "connector_contact_side": "bottom",
            "pads": [{"num": "1", "rx": 0.0, "ry": 0.0, "w": 0.5, "h": 0.8, "net": "SIG_A", "pad_type": "smd"}],
        })
        res = aud.audit_board_primepcb_20_gates(b)
        g16 = next(g for g in res["gates"] if g["gate"] == 16)
        self.assertEqual(g16["status"], "FAIL")

    def test_fault_g17_unintended_signal_via_in_pad(self) -> None:
        b = _clean_4l_board()
        # Foreign-net non-VIPPO via colliding inside SIG_A pad at (32.0, 20.0)
        b["vias"].append({"x": 32.0, "y": 20.0, "size": 0.40, "drill": 0.20, "net": "GND", "vippo": False})
        res = aud.audit_board_primepcb_20_gates(b)
        g17 = next(g for g in res["gates"] if g["gate"] == 17)
        self.assertEqual(g17["status"], "FAIL")

    def test_fault_g18_unconnected_fine_pitch_pin(self) -> None:
        b = _clean_4l_board()
        b["footprints"][0]["pads"].append({"num": "3", "rx": 0.0, "ry": 2.0, "w": 0.4, "h": 0.6, "net": "STRANDED", "pad_type": "smd"})
        res = aud.audit_board_primepcb_20_gates(b)
        g18 = next(g for g in res["gates"] if g["gate"] == 18)
        self.assertEqual(g18["status"], "FAIL")
        self.assertEqual(g18["metrics"]["unconnected_pins"], 1)

    def test_fault_g19_protected_geometry_tampering(self) -> None:
        b = _clean_4l_board()
        baseline = aud.compute_protected_geometry_digest(b)
        tampered = copy.deepcopy(b)
        tampered["footprints"][0]["pads"][0]["w"] = 0.25  # secretly shrunk pad to dodge DRC!
        res = aud.audit_board_primepcb_20_gates(tampered, protected_baseline=baseline)
        g19 = next(g for g in res["gates"] if g["gate"] == 19)
        self.assertEqual(g19["status"], "FAIL")
        self.assertGreaterEqual(g19["metrics"]["mutations_detected"], 1)

    def test_g20_and_20gate_export(self) -> None:
        b = _clean_4l_board()
        res = aud.audit_board_primepcb_20_gates(b)
        suite = {"suite_name": "PrimeTest", "boards_audited": 1, "critical_failures": res["critical_failures"],
                 "advisories": res["advisories"], "ready_for_cam_review": res["ready_for_cam_review"], "boards": {"syn": res}}
        with tempfile.TemporaryDirectory() as td:
            paths = aud.export_20gate_audit_report(suite, td)
            self.assertEqual(len(paths), 3)
            for p_str in paths.values():
                self.assertTrue(Path(p_str).exists())
            gem_txt = Path(paths["gemini_review_prompt_pack"]).read_text(encoding="utf-8")
            self.assertIn("Gemini", gem_txt)
            self.assertIn("0.0%", gem_txt)
            self.assertIn("FFC/FPC", gem_txt)
            parsed = json.loads(Path(paths["json"]).read_text(encoding="utf-8"))
            self.assertEqual(len(parsed["boards"]["syn"]["gates"]), 20)

    def test_ai_pcb_artwork_planner_ecosystem_section(self) -> None:
        plan = planner.build_ai_artwork_plan("complete_sci_12dof")
        eco = plan["recommended_ai_pcb_ecosystem"]
        for key in ("gemini_multimodal_review", "kicad_mcp_servers", "github_pcb_skills", "hardware_as_code", "primepcb_acceptance_gates"):
            self.assertIn(key, eco)
        self.assertEqual(eco["primepcb_acceptance_gates"], ["Builds", "Works", "Fits", "Craft"])

    def test_rf_cert_hardware_audit_catches_trace_in_rf_keepout_and_90deg_rf_bend(self) -> None:
        b = _clean_4l_board()
        b["rf_keepout"] = (10.0, 10.0, 25.0, 20.0)
        b["footprints"].append({"ref": "U_RF", "value": "NORA-B206-10B", "x": 15.0, "y": 15.0, "pads": []})
        b["segments"].append({"layer": "F.Cu", "x1": 5.0, "y1": 15.0, "x2": 15.0, "y2": 15.0, "width": 0.35, "net": "RF_ANT"})
        b["segments"].append({"layer": "F.Cu", "x1": 15.0, "y1": 15.0, "x2": 15.0, "y2": 19.0, "width": 0.35, "net": "RF_ANT"})
        rf = aud.audit_board_rf_cert_hardware(b, max_freq_ghz=2.45)
        self.assertTrue(rf["applicable"])
        self.assertEqual(rf["status"], "FAIL")
        self.assertFalse(rf["checks"]["rf_keepout_clear_of_signal_traces"])
        self.assertFalse(rf["checks"]["rf_90deg_bends_on_rf_nets"])

    def test_rf_cert_hardware_audit_passes_clean_rf_board_and_skips_non_rf_board(self) -> None:
        non_rf = _clean_4l_board()
        na = aud.audit_board_rf_cert_hardware(non_rf)
        self.assertFalse(na["applicable"])
        self.assertEqual(na["status"], "PASS")

        rf_b = _clean_4l_board()
        rf_b["rf_keepout"] = (40.0, 30.0, 55.0, 38.0)
        rf_b["vias"] = [{"x": i * 2.5, "y": 5.0, "size": 0.44, "drill": 0.22, "net": "GND"} for i in range(16)]
        rf_b["footprints"].extend([
            {"ref": "U_RF", "value": "NORA-B206-10B", "x": 20.0, "y": 20.0, "pads": []},
            {"ref": "FL_RF1", "value": "2450LP14A100", "x": 30.0, "y": 20.0, "pads": []},
            {"ref": "J_SWF1", "value": "MM8130-2600", "x": 35.0, "y": 20.0, "pads": []},
        ])
        rf_b["segments"].append({"layer": "F.Cu", "x1": 20.0, "y1": 10.0, "x2": 28.0, "y2": 10.0, "width": 0.35, "net": "RF_ANT"})
        rf_b["segments"].append({"layer": "F.Cu", "x1": 28.0, "y1": 10.0, "x2": 32.0, "y2": 14.0, "width": 0.35, "net": "RF_ANT"})
        rf = aud.audit_board_rf_cert_hardware(rf_b, max_freq_ghz=2.45)
        self.assertTrue(rf["applicable"])
        self.assertEqual(rf["status"], "PASS", f"Unexpected RF audit failure: {rf}")


if __name__ == "__main__":
    unittest.main()
