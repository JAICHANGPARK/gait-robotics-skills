#!/usr/bin/env python3
"""Unit tests for mold_and_3dp_dfm_audit.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mold_and_3dp_dfm_audit import (
    _unit_box_mesh,
    evaluate_3dp_dfm,
    evaluate_injection_mold_dfm,
    write_3mf_from_meshes,
)


class TestMoldAnd3dpDfmAudit(unittest.TestCase):
    def _good_mold(self) -> dict:
        return {
            "part_id": "LW_104_Clamshell",
            "resin": "PC_ABS_FR",
            "nominal_wall_mm": 2.5,
            "draft_ext_deg": 2.0,
            "draft_rib_deg": 1.0,
            "rib_thickness_mm": 1.5,
            "internal_fillet_mm": 1.0,
            "undercut_count": 0,
            "boss_od_mm": 6.4,
            "boss_id_mm": 3.2,
            "has_oring_gland": True,
            "oring_squeeze_pct": 21.5,
        }

    def _good_3dp(self) -> dict:
        return {
            "part_id": "LW_104_Clamshell",
            "process": "FDM_PETG_CF",
            "bbox_size_mm": [108.0, 62.0, 26.0],
            "z_min_mm": 0.0,
            "min_wall_mm": 2.2,
            "max_overhang_deg": 38.0,
            "is_watertight": True,
            "triangle_count": 3200,
            "has_heatset_insert": True,
            "insert_boss_wall_mm": 2.0,
        }

    def test_valid_mold_spec_passes(self) -> None:
        res = evaluate_injection_mold_dfm(self._good_mold())
        self.assertTrue(res["mold_checks_ok"], res["failed_checks"])
        self.assertEqual(res["failed_checks"], [])

    def test_mold_flags_sink_rib_low_draft_and_undercut(self) -> None:
        bad = self._good_mold()
        bad["draft_ext_deg"] = 0.5
        bad["rib_thickness_mm"] = 2.2  # 0.88x wall -> sink marks!
        bad["undercut_count"] = 2
        res = evaluate_injection_mold_dfm(bad)
        self.assertFalse(res["mold_checks_ok"])
        self.assertIn("draft_exterior", res["failed_checks"])
        self.assertIn("rib_to_wall_ratio", res["failed_checks"])
        self.assertIn("undercuts_zero_or_sliders", res["failed_checks"])

    def test_valid_3dp_spec_passes(self) -> None:
        res = evaluate_3dp_dfm(self._good_3dp())
        self.assertTrue(res["print_checks_ok"], res["failed_checks"])

    def test_3dp_flags_floating_z_nonwatertight_and_oversize(self) -> None:
        bad = self._good_3dp()
        bad["z_min_mm"] = 1.4
        bad["is_watertight"] = False
        bad["bbox_size_mm"] = [310.0, 60.0, 25.0]
        res = evaluate_3dp_dfm(bad)
        self.assertFalse(res["print_checks_ok"])
        self.assertIn("bed_seated_z0", res["failed_checks"])
        self.assertIn("watertight_manifold", res["failed_checks"])
        self.assertIn("fits_build_volume", res["failed_checks"])

    def test_3dp_fdm_vs_mjf_overhang_rule(self) -> None:
        s = self._good_3dp()
        s["max_overhang_deg"] = 65.0
        s["process"] = "FDM_PETG_CF"
        self.assertFalse(evaluate_3dp_dfm(s)["print_checks_ok"])
        s["process"] = "PA12_MJF"
        self.assertTrue(evaluate_3dp_dfm(s)["print_checks_ok"])

    def test_write_3mf_creates_valid_opc_archive_and_xml(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "test_plate.3mf"
            write_3mf_from_meshes(
                out,
                [
                    {**_unit_box_mesh("PartA", 10, 20, 5), "translation": (0, 0, 0)},
                    {**_unit_box_mesh("PartB", 15, 15, 8), "translation": (25, 0, 0)},
                ],
                title="UnitTest Plate",
            )
            self.assertTrue(out.exists())
            with zipfile.ZipFile(out, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("[Content_Types].xml", names)
                self.assertIn("_rels/.rels", names)
                self.assertIn("3D/3dmodel.model", names)
                root = ET.fromstring(zf.read("3D/3dmodel.model"))
                ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
                objs = root.findall(".//m:object", ns)
                items = root.findall(".//m:item", ns)
                self.assertEqual(len(objs), 2)
                self.assertEqual(len(items), 2)


if __name__ == "__main__":
    unittest.main()
