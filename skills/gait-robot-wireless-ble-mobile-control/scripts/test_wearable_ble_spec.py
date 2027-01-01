#!/usr/bin/env python3
"""8 unit tests for wearable_ble_spec_generator.py (v1.36.0)."""

from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import wearable_ble_spec_generator as bspec  # noqa: E402


class TestWearableBleSpec(unittest.TestCase):
    def test_01_all_profiles_pass_linter(self) -> None:
        for prof in bspec.PROFILES:
            spec = bspec.build_wearable_ble_spec(profile=prof)
            audit = bspec.validate_ble_spec(spec)
            self.assertTrue(audit["ok"], f"{prof}: {audit['errors']}")
            self.assertGreaterEqual(audit["uuid_count"], 35)

    def test_02_advertising_and_scan_rsp_within_31_bytes(self) -> None:
        for prof in bspec.PROFILES:
            spec = bspec.build_wearable_ble_spec(profile=prof)
            adv = spec["advertising"]
            self.assertEqual(adv["adv_payload_bytes"], sum(a["bytes"] for a in adv["adv_structures"]))
            self.assertLessEqual(adv["adv_payload_bytes"], 31)
            self.assertLessEqual(adv["scan_rsp_bytes"], 31)

    def test_03_superset_parity_with_skill16_and_skill20(self) -> None:
        spec = bspec.build_wearable_ble_spec("complete_sci_12dof")
        all_uuids = set()
        for svc in spec["services"]:
            all_uuids.add(svc["uuid"].lower())
            for ch in svc["characteristics"]:
                all_uuids.add(ch["uuid"].lower())
        for u in bspec.BASELINE_UUIDS:
            self.assertIn(u.lower(), all_uuids, f"Missing baseline UUID {u}")
        for pub in (
            "0x1805", "0x181c", "0x183e", "0x2b29", "0x2b2a", "0x2bed",
            "8d53dc1d-1db7-4cd3-868b-8a527460aa84",
            "da2e7828-fbce-4e01-ae9e-261174997c48",
            "6e400001-b5a3-f393-e0a9-e50e24dcca9e",
        ):
            self.assertIn(pub, all_uuids, f"Missing public standard UUID {pub}")

    def test_04_custom_writeables_require_auth_and_enc(self) -> None:
        spec = bspec.build_wearable_ble_spec("complete_sci_12dof")
        for svc in spec["services"]:
            if svc["standard"]:
                continue
            for ch in svc["characteristics"]:
                if any(p.startswith("write") for p in ch["props"]):
                    self.assertTrue(ch["auth"], ch["id"])
                    self.assertTrue(ch["enc"], ch["id"])

    def test_05_linter_catches_duplicate_uuid_and_adv_overflow(self) -> None:
        bad = copy.deepcopy(bspec.build_wearable_ble_spec("complete_sci_12dof"))
        bad["services"][-1]["characteristics"][0]["uuid"] = "7a400002-5b1e-4c9a-9f10-000000000001"
        bad["advertising"]["adv_payload_bytes"] = 35
        audit = bspec.validate_ble_spec(bad)
        self.assertFalse(audit["ok"])
        joined = " ".join(audit["errors"])
        self.assertIn("Duplicate UUID", joined)
        self.assertIn("exceeds 31 B", joined)

    def test_06_export_all_6_multiplatform_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = bspec.export_wearable_ble_spec(td, profile="complete_sci_12dof")
            self.assertTrue(res["audit"]["ok"])
            self.assertEqual(res["file_count"], 6)
            for name in (
                "wearable_ble_gatt_spec.md",
                "wearable_ble_gatt_spec.json",
                "gait_ble_uuids.h",
                "gait_ble_uuids.dart",
                "GaitBleUuids.swift",
                "GaitBleUuids.kt",
            ):
                p = Path(td) / name
                self.assertTrue(p.exists(), name)
                self.assertGreater(p.stat().st_size, 200, name)
            loaded = json.loads((Path(td) / "wearable_ble_gatt_spec.json").read_text(encoding="utf-8"))
            self.assertTrue(loaded["audit"]["ok"])

    def test_07_c99_uuids_header_compiles_strict(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
        if not cc:
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory() as td:
            bspec.export_wearable_ble_spec(td, profile="complete_sci_12dof")
            cfile = Path(td) / "chk.c"
            exe = Path(td) / "chk"
            hdr = (Path(td) / "gait_ble_uuids.h").read_text(encoding="utf-8")
            self.assertIn("0x000000000001ULL", hdr)
            cfile.write_text(
                '#include <assert.h>\n#include "gait_ble_uuids.h"\n'
                "int main(void) {\n"
                "  assert(GAIT_FAULT_ESTOP_STO == 0x0001UL);\n"
                "  assert(GAIT_FAULT_SKIN_TEMP_GT_41C == 0x0010UL);\n"
                "  assert(GAIT_FAULT_MCU_WDT_RESET == 0x0800UL);\n"
                "  assert(GAIT_UUID16_BAS_SVC == 0x180FU);\n"
                "  return 0;\n}\n",
                encoding="utf-8",
            )
            r = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{td}", str(cfile), "-o", str(exe)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            r2 = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stderr)

    def test_08_dart_swift_kotlin_tokens_consistent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bspec.export_wearable_ble_spec(td, profile="lightweight_hip_2dof")
            dart = (Path(td) / "gait_ble_uuids.dart").read_text(encoding="utf-8")
            swift = (Path(td) / "GaitBleUuids.swift").read_text(encoding="utf-8")
            kt = (Path(td) / "GaitBleUuids.kt").read_text(encoding="utf-8")
            self.assertIn("7a400302-5b1e-4c9a-9f10-000000000001", dart)
            self.assertIn("CBUUID(string: \"7A400302-5B1E-4C9A-9F10-000000000001\")", swift)
            self.assertIn('UUID.fromString("7a400302-5b1e-4c9a-9f10-000000000001")', kt)
            self.assertIn('UUID.fromString("0000180f-0000-1000-8000-00805f9b34fb")', kt)


if __name__ == "__main__":
    unittest.main()
