#!/usr/bin/env python3
"""11 unit tests for joint_central_bus_architect.py (v1.38.0).

Covers per-protocol distance & I2C 400 pF capacitance limits, 7-rule topology
linter, 5-file export, and live ISO C99 compilation (`-std=c99 -Wall -Wextra -Werror`)
of `gait_joint_bus_protocol.h` including central aggregator & local watchdogs.
"""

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

import joint_central_bus_architect as jba  # noqa: E402


class TestJointCentralBus(unittest.TestCase):
    def test_01_all_profiles_pass_7rule_audit_and_50pct_util(self) -> None:
        for prof in ("lightweight_hip_2dof", "incomplete_qdd_6dof", "complete_sci_12dof"):
            arch = jba.build_joint_bus_architecture(prof)
            audit = jba.audit_bus_topology(arch)
            self.assertTrue(audit["ok"], f"{prof}: {audit['violations']}")
            self.assertLessEqual(arch["budget"]["utilization_pct"], 50.0)

    def test_02_catches_i2c_distance_and_400pf_capacitance(self) -> None:
        arch = copy.deepcopy(jba.build_joint_bus_architecture("lightweight_hip_2dof"))
        arch["links"].append({"id": "BAD_I2C", "src": "A", "dst": "B", "protocol": "i2c", "length_m": 4.2, "nodes": 4, "crosses_moving_joint": False, "tier": 1})
        rules = [v["rule"] for v in jba.audit_bus_topology(arch)["violations"]]
        self.assertIn("PROTOCOL_DISTANCE_EXCEEDED", rules)
        msgs = " ".join(v["msg"] for v in jba.audit_bus_topology(arch)["violations"])
        self.assertIn("pF", msgs)

    def test_03_catches_uart_ttl_over_distance_hi_baud(self) -> None:
        arch = copy.deepcopy(jba.build_joint_bus_architecture("lightweight_hip_2dof"))
        arch["links"].append({"id": "BAD_UART", "src": "HUB", "dst": "BLE", "protocol": "uart_ttl", "length_m": 0.80, "baud_bps": 1_000_000, "crosses_moving_joint": False, "tier": 3})
        rules = [v["rule"] for v in jba.audit_bus_topology(arch)["violations"]]
        self.assertIn("PROTOCOL_DISTANCE_EXCEEDED", rules)

    def test_04_catches_spi_and_analog_crossing_moving_joint(self) -> None:
        arch = copy.deepcopy(jba.build_joint_bus_architecture("incomplete_qdd_6dof"))
        arch["links"].append({"id": "BAD_SPI", "src": "ENC", "dst": "HUB", "protocol": "spi", "length_m": 0.35, "crosses_moving_joint": True, "tier": 1})
        arch["links"].append({"id": "BAD_ANA", "src": "FSR", "dst": "HUB", "protocol": "analog_raw", "length_m": 0.50, "crosses_moving_joint": True, "tier": 1})
        rules = [v["rule"] for v in jba.audit_bus_topology(arch)["violations"]]
        self.assertIn("SINGLE_ENDED_CROSSING_MOVING_JOINT", rules)
        self.assertIn("PROTOCOL_DISTANCE_EXCEEDED", rules)

    def test_05_catches_bus_overload_and_missing_termination(self) -> None:
        arch = copy.deepcopy(jba.build_joint_bus_architecture("lightweight_hip_2dof"))
        arch["budget"]["utilization_pct"] = 81.5
        for lk in arch["links"]:
            if lk["protocol"] == "can_fd":
                lk["termination_ohm"] = None
                break
        rules = [v["rule"] for v in jba.audit_bus_topology(arch)["violations"]]
        self.assertIn("BUS_UTILIZATION_OVER_50PCT", rules)
        self.assertIn("MISSING_TERMINATION", rules)

    def test_06_catches_rf_in_realtime_slow_wdog_and_id_collision(self) -> None:
        arch = copy.deepcopy(jba.build_joint_bus_architecture("lightweight_hip_2dof"))
        arch["links"].append({"id": "BAD_RF", "src": "J1", "dst": "HUB", "protocol": "ble_wifi", "length_m": 1.0, "realtime": True, "tier": 2})
        arch["watchdog_timeout_ms"] = 25.0
        arch["node_map"].append(copy.deepcopy(arch["node_map"][1]))
        rules = [v["rule"] for v in jba.audit_bus_topology(arch)["violations"]]
        self.assertIn("RF_IN_REALTIME_LOOP", rules)
        self.assertIn("WATCHDOG_TOO_SLOW", rules)
        self.assertIn("ID_COLLISION", rules)

    def test_07_exports_5_synchronized_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = jba.export_joint_bus_architecture(td, profile="incomplete_qdd_6dof")
            self.assertTrue(res["audit_ok"])
            self.assertEqual(res["file_count"], 5)
            for name in (
                "joint_bus_architecture.json",
                "gait_joint_bus_protocol.h",
                "canfd_id_and_pdo_map.csv",
                "joint_bus_topology.mmd",
                "JOINT_SENSOR_BUS_SPEC.md",
            ):
                p = Path(td) / name
                self.assertTrue(p.exists(), name)
                self.assertGreater(p.stat().st_size, 80, name)
            loaded = json.loads((Path(td) / "joint_bus_architecture.json").read_text(encoding="utf-8"))
            self.assertTrue(loaded["audit"]["ok"])
            self.assertIn("flowchart LR", (Path(td) / "joint_bus_topology.mmd").read_text(encoding="utf-8"))

    def _run_c99_test(self, profile: str, body: str) -> None:
        cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
        if not cc:
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory() as td:
            jba.export_joint_bus_architecture(td, profile=profile)
            cfile = Path(td) / "t.c"
            exe = Path(td) / "t"
            cfile.write_text(
                '#include <assert.h>\n#include <string.h>\n#include "gait_joint_bus_protocol.h"\n'
                "int main(void) {\n" + body + "\nreturn 0;\n}\n",
                encoding="utf-8",
            )
            r = subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{td}", str(cfile), "-o", str(exe)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            r2 = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stderr)

    def test_08_c99_cmd_and_joint_fb_roundtrip_and_bad_crc(self) -> None:
        self._run_c99_test(
            "complete_sci_12dof",
            r"""
            gait_joint_cmd_t cin = { GAIT_JMODE_IMPEDANCE, 5U, 1024U, 128U, -450, 32500 };
            gait_joint_cmd_t cout = { 0 };
            uint8_t cbuf[GAIT_BUS_CMD_LEN];
            assert(gait_joint_cmd_encode(&cin, cbuf) == 16);
            assert(gait_joint_cmd_decode(cbuf, &cout) == 0);
            assert(cout.mode == GAIT_JMODE_IMPEDANCE && cout.seq == 5U && cout.q_ref_mrad == -450 && cout.tau_ff_mnm == 32500);
            cbuf[6] ^= 0x10U;
            assert(gait_joint_cmd_decode(cbuf, &cout) == -2);

            gait_joint_fb_t fin = { 0x0003U, 9U, 37, -320, 1200, -14500, 48100U, -85, 0U };
            gait_joint_fb_t fout = { 0 };
            uint8_t fbuf[GAIT_BUS_FB_LEN];
            assert(gait_joint_fb_encode(&fin, fbuf) == 24);
            assert(gait_joint_fb_decode(fbuf, &fout) == 0);
            assert(fout.seq_echo == 9U && fout.q_mrad == -320 && fout.tau_mnm == -14500 && fout.v_bus_mv == 48100U && fout.imu_pitch_ddeg == -85);
            fbuf[12] ^= 0x04U;
            assert(gait_joint_fb_decode(fbuf, &fout) == -2);
            """,
        )

    def test_09_c99_foot_grf_roundtrip(self) -> None:
        self._run_c99_test(
            "incomplete_qdd_6dof",
            r"""
            gait_foot_grf_t gin = { 1U, 12U, 0x07U, 31U, 420U, 180U, 510U, 45, -12, -30, 0U };
            gait_foot_grf_t gout = { 0 };
            uint8_t gbuf[GAIT_BUS_FOOT_LEN];
            assert(gait_foot_grf_encode(&gin, gbuf) == 20);
            assert(gait_foot_grf_decode(gbuf, &gout) == 0);
            assert(gout.foot_id == 1U && gout.heel_n == 420U && gout.forefoot_n == 510U && gout.cop_y_mm == -12);
            gbuf[4] ^= 0xFFU;
            assert(gait_foot_grf_decode(gbuf, &gout) == -2);
            """,
        )

    def test_10_c99_central_aggregator_freshness_and_seq_gaps(self) -> None:
        self._run_c99_test(
            "lightweight_hip_2dof",
            r"""
            gait_central_aggregator_t agg;
            memset(&agg, 0, sizeof(agg));
            uint8_t fbuf[GAIT_BUS_FB_LEN], gbuf[GAIT_BUS_FOOT_LEN];
            gait_joint_fb_t f = { 0U, 1U, 30, 100, 0, 0, 24000U, 0, 0U };
            gait_foot_grf_t g = { 0U, 1U, 1U, 28U, 200U, 0U, 0U, 0, 0, 0, 0U };
            gait_joint_fb_encode(&f, fbuf);
            assert(gait_central_ingest_joint_fb(&agg, 0U, fbuf, 100U) == 0);
            assert(gait_central_ingest_joint_fb(&agg, 1U, fbuf, 100U) == 0);
            gait_foot_grf_encode(&g, gbuf);
            assert(gait_central_ingest_foot_grf(&agg, gbuf, 100U) == 0);
            g.foot_id = 1U;
            gait_foot_grf_encode(&g, gbuf);
            assert(gait_central_ingest_foot_grf(&agg, gbuf, 100U) == 0);
            assert(gait_central_all_nodes_fresh(&agg, 2U, 2U, 105U) == 1);
            assert(gait_central_all_nodes_fresh(&agg, 2U, 2U, 115U) == 0);
            /* Trigger sequence gap (1 -> 4) */
            f.seq_echo = 4U;
            gait_joint_fb_encode(&f, fbuf);
            assert(gait_central_ingest_joint_fb(&agg, 0U, fbuf, 116U) == 0);
            assert(agg.seq_gap_count == 1U);
            """,
        )

    def test_11_c99_local_watchdog_sci_hold_vs_compliant_release(self) -> None:
        self._run_c99_test(
            "complete_sci_12dof",
            r"""
            assert(gait_joint_local_watchdog_step(100U, 104U, GAIT_JMODE_IMPEDANCE, 1U) == GAIT_JMODE_IMPEDANCE);
            assert(gait_joint_local_watchdog_step(100U, 110U, GAIT_JMODE_IMPEDANCE, 1U) == GAIT_JMODE_SAFE_HOLD);
            assert(gait_joint_local_watchdog_step(100U, 110U, GAIT_JMODE_IMPEDANCE, 0U) == GAIT_JMODE_COMPLIANT_REL);
            """,
        )


if __name__ == "__main__":
    unittest.main()
