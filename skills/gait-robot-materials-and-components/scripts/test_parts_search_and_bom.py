#!/usr/bin/env python3
"""Unit tests for MISUMI KR, Mouser KR, DeviceMart & Eleparts sourcing and BOM exporter."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import parts_search_and_bom_exporter as exporter  # noqa: E402


class TestPartsSearchAndBomExporter(unittest.TestCase):
    def test_keyword_search_electronics_and_mechanical(self) -> None:
        drv = exporter.search_parts(query="DRV8353", domain="electronic")
        self.assertGreaterEqual(len(drv), 1)
        self.assertEqual(drv[0]["mpn"], "DRV8353RSRGZR")
        self.assertIn("mouser_kr", drv[0]["urls"])
        self.assertIn("devicemart", drv[0]["urls"])
        self.assertIn("eleparts", drv[0]["urls"])

        brg = exporter.search_parts(query="RB6013", domain="mechanical", vendor="misumi_kr")
        self.assertEqual(len(brg), 1)
        self.assertEqual(brg[0]["mpn"], "RB6013UUCC0")
        self.assertIn("kr.misumi-ec.com", brg[0]["urls"]["misumi_kr"])

    def test_vendor_url_encoding_special_chars(self) -> None:
        urls = exporter.build_vendor_urls("M6x25 12.9+bolt")
        self.assertEqual(set(urls.keys()), set(exporter.VENDOR_TEMPLATES.keys()))
        self.assertIn("M6x25+12.9%2Bbolt", urls["misumi_kr"])
        self.assertIn("M6x25+12.9%2Bbolt", urls["mouser_kr"])
        self.assertIn("M6x25+12.9%2Bbolt", urls["devicemart"])
        self.assertIn("M6x25+12.9%2Bbolt", urls["eleparts"])
        self.assertIn("M6x25+12.9%2Bbolt", urls["digikey_kr"])
        self.assertIn("M6x25+12.9%2Bbolt", urls["lcsc"])

    def test_profile_6x_scaling_sci_12dof_vs_hip_2dof(self) -> None:
        bom_2 = exporter.build_profile_bom("bilateral_hip_2dof")
        bom_12 = exporter.build_profile_bom("complete_sci_12dof")

        def qty_by_id(bom: dict, part_id: str) -> int:
            for grp in ("electronic_items", "mechanical_items"):
                for item in bom[grp]:
                    if item["part_id"] == part_id:
                        return item["qty"]
            raise KeyError(part_id)

        # per_joint items scale exactly 12 / 2 = 6x
        for pid in ("EL-MCU-01", "EL-DRV-01", "EL-FET-01", "EL-ENC-01", "ME-BRG-01", "ME-FST-01"):
            self.assertEqual(qty_by_id(bom_12, pid), 6 * qty_by_id(bom_2, pid), f"6x mismatch for {pid}")

    def test_lookup_urls_arbitrary_custom_part(self) -> None:
        urls = exporter.build_vendor_urls("STM32H743VIT6")
        self.assertTrue(urls["mouser_kr"].startswith("https://www.mouser.kr/c/?q=STM32H743VIT6"))
        self.assertTrue(urls["devicemart"].startswith("https://www.devicemart.co.kr/goods/search?"))
        self.assertTrue(urls["eleparts"].startswith("https://www.eleparts.co.kr/goods/search?"))
        self.assertTrue(urls["misumi_kr"].startswith("https://kr.misumi-ec.com/vona2/result/?Keyword="))

    def test_export_6_files_csv_headers_and_quantities(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = exporter.export_sourcing_bom_package("complete_sci_12dof", td)
            self.assertEqual(len(res["files"]), 6)

            expected_headers = {
                "pcb_bom_mouser_kr.csv": ["MPN", "Manufacturer", "Qty", "Mouser_KR_URL"],
                "pcb_bom_kr_devicemart_eleparts.csv": ["MPN", "Qty", "DeviceMart_URL", "Eleparts_URL"],
                "pcb_bom_jlcpcb_smt.csv": ["Comment", "Designator", "Footprint", "LCSC Part #", "Qty"],
                "mechanical_bom_misumi_kr.csv": ["Part_ID", "MPN_or_Spec", "Qty", "MISUMI_KR_URL"],
            }
            for fname, required_cols in expected_headers.items():
                p = Path(td) / fname
                self.assertTrue(p.is_file(), f"Missing {fname}")
                with p.open("r", encoding="utf-8", newline="") as f:
                    rows = list(csv.DictReader(f))
                self.assertGreater(len(rows), 0, f"Empty CSV {fname}")
                for col in required_cols:
                    self.assertIn(col, rows[0], f"Missing col {col} in {fname}")
                for row in rows:
                    self.assertGreater(int(row["Qty"]), 0)

            report = json.loads((Path(td) / "master_sourcing_report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["profile"], "complete_sci_12dof")
            self.assertGreater(report["summary"]["grand_ref_total_krw"], 0)
            self.assertTrue((Path(td) / "SOURCING_ORDER_GUIDE.md").is_file())

    def test_medical_coc_required_on_critical_ics_and_psu(self) -> None:
        med_items = exporter.search_parts(medical_only=True)
        mpns = {item["mpn"] for item in med_items}
        for critical in (
            "STM32G474RET6",
            "DRV8353RSRGZR",
            "ISO1044BDR",
            "RPS-300-48",
            "nRF5340-QKAA-R",
            "RB6013UUCC0",
            "ISO4762-M6x25-12.9",
        ):
            self.assertIn(critical, mpns, f"Expected medical_coc_required=True on {critical}")

        # Consumer prototyping board must NOT be marked as clinical CoC part
        self.assertNotIn("ESP32-S3-DevKitC-1", mpns)

    def test_new_magnetic_offaxis_inductive_encoders_searchable(self) -> None:
        expected = {
            "AS5047P": "AS5047P-ATSM",
            "MT6835": "MT6835GT-STD",
            "TLE5012B": "TLE5012BE1000XUMA1",
            "RM44": "RM44SI0013B",
            "AksIM-2": "MB053DCC18BENT00",
            "iC-MU": "iC-MU150",
            "IncOder": "INC-4-75-211001-SSI",
        }
        for kw, mpn in expected.items():
            hits = exporter.search_parts(query=kw, domain="electronic")
            self.assertIn(mpn, {h["mpn"] for h in hits}, f"Missing encoder {mpn} for query '{kw}'")

        bom = exporter.build_profile_bom("complete_sci_12dof")
        bom_mpns = {item["mpn"] for item in bom["electronic_items"]}
        for mpn in expected.values():
            self.assertNotIn(mpn, bom_mpns, f"Optional alt encoder {mpn} should not inflate default BOM")


if __name__ == "__main__":
    unittest.main()
