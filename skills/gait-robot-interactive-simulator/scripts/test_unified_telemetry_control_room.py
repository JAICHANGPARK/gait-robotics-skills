#!/usr/bin/env python3
"""Unit tests for unified_telemetry_control_room.py (pure Python 3 stdlib)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import unified_telemetry_control_room as utc  # noqa: E402


class TestUnifiedTelemetryControlRoom(unittest.TestCase):
    def test_01_exo_12dof_and_gaitlite_safety_and_monotonic_latency(self) -> None:
        for prof in ("exo_12dof", "gaitlite_w1"):
            rep = utc.analyze_telemetry_architecture(prof, rate_hz=1000)
            self.assertTrue(rep["all_safety_ok"], f"Failed for {prof}: {rep}")
            self.assertTrue(rep["forbid_swd_halt_live"])
            self.assertTrue(rep["latency_monotonic_ok"])
            by_k = {t["key"]: t for t in rep["transports"]}
            self.assertFalse(by_k["swd_halt_debug"]["live_safe"])
            self.assertTrue(by_k["segger_rtt_swd"]["fits_full_rate_1khz"])
            self.assertTrue(by_k["ethercat_udp_rj45"]["fits_full_rate_1khz"])
            self.assertTrue(by_k["usbc_cdc_bulk"]["fits_full_rate_1khz"])
            self.assertFalse(by_k["ble6_ui"]["fits_full_rate_1khz"])

    def test_02_rejects_live_swd_halt(self) -> None:
        rep = utc.analyze_telemetry_architecture("exo_12dof", allow_swd_halt=True)
        self.assertFalse(rep["forbid_swd_halt_live"])
        self.assertFalse(rep["all_safety_ok"])

    def test_03_emits_compilable_c99_header_and_offline_html(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        for prof, exp_bytes, exp_temps in (("exo_12dof", 436, 20), ("gaitlite_w1", 112, 7)):
            with tempfile.TemporaryDirectory() as td:
                hdr = Path(td) / "gait_telemetry_hub.h"
                htm = Path(td) / "monitor.html"
                utc.emit_c99_telemetry_header(hdr, profile=prof)
                utc.emit_control_room_html(htm, profile=prof)
                hdr_txt = hdr.read_text(encoding="utf-8")
                self.assertIn("GAIT_TLM_FORBID_SWD_HALT_LIVE (1u)", hdr_txt)
                self.assertIn("gait_tlm_size_assert_", hdr_txt)
                self.assertIn("gait_tlm_dblbuf_t", hdr_txt)
                self.assertIn(f"GAIT_TEMP_COUNT = {exp_temps}", hdr_txt)
                self.assertNotIn("https://", htm.read_text(encoding="utf-8"))
                self.assertIn("SEGGER RTT", htm.read_text(encoding="utf-8"))
                pipe = utc.get_sensor_aggregation_pipeline(prof)
                self.assertGreaterEqual(len(pipe), 5)
                if cc:
                    cfile = Path(td) / "t.c"
                    cfile.write_text(
                        '#include "gait_telemetry_hub.h"\n'
                        f'int main(void){{return (sizeof(gait_tlm_frame_t)=={exp_bytes}u && '
                        f'GAIT_TEMP_COUNT=={exp_temps} && gait_tlm_should_send(0,50,1000)==1)?0:1;}}\n',
                        encoding="utf-8",
                    )
                    r = subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(cfile), "-I", td, "-o", str(Path(td) / "t")], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, f"{prof}: {r.stderr}")


if __name__ == "__main__":
    unittest.main()
