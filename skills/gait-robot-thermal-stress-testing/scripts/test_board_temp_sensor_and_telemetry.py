#!/usr/bin/env python3
"""Unit tests for per-board temperature sensing, NTC diagnostics & CAN-FD telemetry."""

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

import board_temp_sensor_and_telemetry as btm  # noqa: E402


class TestBoardTempSensorAndTelemetry(unittest.TestCase):
    def test_ntc_beta_conversion_accuracy(self) -> None:
        for target_c in (25.0, 85.0, 115.0):
            v = btm.celsius_to_ntc_voltage(target_c, v_ref=3.3, r_pullup_ohm=10000.0, r25_ohm=10000.0, beta_k=3950.0)
            res = btm.ntc_voltage_to_celsius(v, v_ref=3.3, r_pullup_ohm=10000.0, r25_ohm=10000.0, beta_k=3950.0)
            self.assertEqual(res["fault"], "OK")
            self.assertAlmostEqual(res["temp_c"], target_c, delta=0.2)

    def test_ntc_open_and_short_diagnostics(self) -> None:
        short_res = btm.ntc_voltage_to_celsius(0.05)
        self.assertEqual(short_res["fault"], "NTC_SHORT_GND")
        self.assertIsNone(short_res["temp_c"])

        open_res = btm.ntc_voltage_to_celsius(3.22)
        self.assertEqual(open_res["fault"], "NTC_OPEN_CIRCUIT")
        self.assertIsNone(open_res["temp_c"])

    def test_tmp117_and_tmp1075_alert_register_roundtrip(self) -> None:
        r117 = btm.encode_i2c_alert_registers(41.0, 39.5, sensor="TMP117")
        self.assertAlmostEqual(r117["decoded_t_high_c"], 41.0, delta=0.01)
        self.assertAlmostEqual(r117["decoded_t_low_c"], 39.5, delta=0.01)
        self.assertAlmostEqual(
            btm.decode_i2c_alert_register(bytes.fromhex(r117["t_high_bytes_be"]), "TMP117"),
            41.0,
            delta=0.01,
        )

        r1075 = btm.encode_i2c_alert_registers(85.0, 70.0, sensor="TMP1075")
        self.assertAlmostEqual(r1075["decoded_t_high_c"], 85.0, delta=0.07)
        self.assertAlmostEqual(r1075["decoded_t_low_c"], 70.0, delta=0.07)
        self.assertAlmostEqual(
            btm.decode_i2c_alert_register(bytes.fromhex(r1075["t_high_bytes_be"]), "TMP1075"),
            85.0,
            delta=0.07,
        )
        # Negative temperature check for TMP1075
        r_neg = btm.encode_i2c_alert_registers(45.0, -5.0, sensor="TMP1075")
        self.assertAlmostEqual(r_neg["decoded_t_low_c"], -5.0, delta=0.07)

        with self.assertRaises(ValueError):
            btm.encode_i2c_alert_registers(40.0, 41.0, sensor="TMP117")

    def test_linear_foldback_and_iec60601_skin_hard_trip(self) -> None:
        ok = btm.aggregate_robot_thermal_telemetry(
            [{"board": "GaitExo-JointRing-6L", "ref": "RT_FET", "temp_c": 96.5}],
            profile="exo12dof",
        )
        # Midpoint between 85.0 and 108.0 is 96.5 -> 0.50 foldback
        self.assertAlmostEqual(ok["derate_scale"], 0.5, delta=0.01)
        self.assertFalse(ok["sto_trip"])

        skin_trip = btm.aggregate_robot_thermal_telemetry(
            [{"board": "GaitExo-PelvicHub-8L", "ref": "U_TEMP_SKIN_L", "temp_c": 41.2}],
            profile="exo12dof",
        )
        self.assertTrue(skin_trip["sto_trip"])
        self.assertEqual(skin_trip["derate_scale"], 0.0)
        self.assertTrue(skin_trip["fault_mask"] & btm.FAULT_SKIN_OVERTEMP)
        self.assertTrue(skin_trip["fault_mask"] & btm.FAULT_STO_TRIP)

    def test_single_fault_cap_multi_fault_sto_and_bms_trip(self) -> None:
        single = btm.aggregate_robot_thermal_telemetry(
            [
                {"board": "GaitExo-JointRing-6L", "ref": "RT_FET", "temp_c": None, "fault": "NTC_OPEN_CIRCUIT"},
                {"board": "GaitExo-JointRing-6L", "ref": "RT_STATOR", "temp_c": 65.0, "fault": "OK"},
            ],
            profile="exo12dof",
        )
        self.assertEqual(single["derate_scale"], 0.25)
        self.assertFalse(single["sto_trip"])
        self.assertTrue(single["fault_mask"] & btm.FAULT_NTC_OPEN)

        dual = btm.aggregate_robot_thermal_telemetry(
            [
                {"board": "GaitExo-JointRing-6L", "ref": "RT_FET", "temp_c": None, "fault": "NTC_OPEN_CIRCUIT"},
                {"board": "GaitExo-JointRing-6L", "ref": "RT_STATOR", "temp_c": None, "fault": "NTC_SHORT_GND"},
            ],
            profile="exo12dof",
        )
        self.assertTrue(dual["sto_trip"])
        self.assertEqual(dual["derate_scale"], 0.0)
        self.assertTrue(dual["fault_mask"] & btm.FAULT_MULTI_SENSOR)

        bms_trip = btm.aggregate_robot_thermal_telemetry(
            [{"board": "Exo-BMS-Charger-4L", "ref": "RT_CELL_1", "temp_c": 60.5}],
            profile="exo12dof",
        )
        self.assertTrue(bms_trip["sto_trip"])
        self.assertTrue(bms_trip["fault_mask"] & btm.FAULT_BMS_TRIP)

    def test_canfd_8byte_frame_roundtrip(self) -> None:
        frame = btm.pack_canfd_thermal_frame(
            board_id=7, t_fet_c=88.0, t_stator_c=97.0, t_pcb_c=62.0, t_skin_c=39.0,
            derate_scale=0.64, fault_mask=btm.FAULT_WARN | btm.FAULT_NTC_OPEN,
        )
        self.assertEqual(len(frame), 8)
        dec = btm.unpack_canfd_thermal_frame(frame)
        self.assertEqual(dec["board_id"], 7)
        self.assertEqual(dec["t_fet_c"], 88.0)
        self.assertEqual(dec["t_stator_c"], 97.0)
        self.assertEqual(dec["t_pcb_c"], 62.0)
        self.assertEqual(dec["t_skin_c"], 39.0)
        self.assertAlmostEqual(dec["derate_scale"], 0.64, delta=0.01)
        self.assertEqual(dec["fault_mask"], btm.FAULT_WARN | btm.FAULT_NTC_OPEN)

    def test_all_7_boards_coverage(self) -> None:
        expected = {
            "GaitExo-JointRing-6L",
            "GaitExo-PelvicHub-8L",
            "Exo-BMS-Charger-4L",
            "GaitExo-FootGRF-4L",
            "GaitExo-CrutchUI-2L",
            "GaitLite-4L",
            "GaitLite-BMS-6S",
        }
        self.assertEqual(set(btm.BOARD_TEMP_ARCHITECTURE.keys()), expected)
        for name, cfg in btm.BOARD_TEMP_ARCHITECTURE.items():
            self.assertGreaterEqual(len(cfg["sensors"]), 1, name)
            self.assertTrue(cfg["interlock"], name)

    def test_c99_and_cpp20_headers_compile_and_match_python(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        cxx = shutil.which("clang++") or shutil.which("g++")
        if not cc or not cxx:
            self.skipTest("No C/C++ compiler available")

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            h_path = tdir / "board_temp_monitor.h"
            hpp_path = tdir / "board_temp_monitor.hpp"
            btm.emit_c99_header(h_path)
            btm.emit_cpp20_header(hpp_path)

            c_src = tdir / "check.c"
            c_src.write_text(
                r"""#include <assert.h>
#include <math.h>
#include "board_temp_monitor.h"
int main(void) {
    btm_ntc_sample_t s25 = btm_ntc_v_to_c(1.65f, 3.3f, 10000.0f, 10000.0f, 3950.0f, 0.08f, 3.15f);
    assert(s25.fault == BTM_FAULT_NONE && fabsf(s25.temp_c - 25.0f) < 0.2f);
    btm_ntc_sample_t sop = btm_ntc_v_to_c(3.25f, 3.3f, 10000.0f, 10000.0f, 3950.0f, 0.08f, 3.15f);
    assert(sop.fault == BTM_FAULT_NTC_OPEN);
    btm_channel_state_t chs[2] = {
        { BTM_CH_FET, 85.0f, 108.0f, 96.5f, BTM_FAULT_NONE },
        { BTM_CH_SKIN, 39.5f, 41.0f, 38.0f, BTM_FAULT_NONE }
    };
    btm_aggregate_t a = btm_reduce_boards(chs, 2U);
    assert(!a.sto_trip && fabsf(a.derate_scale - 0.5f) < 0.02f);
    chs[1].temp_c = 41.3f;
    btm_aggregate_t b = btm_reduce_boards(chs, 2U);
    assert(b.sto_trip && b.derate_scale == 0.0f && (b.fault_mask & BTM_FAULT_SKIN_OVERTEMP));
    return 0;
}
""",
                encoding="utf-8",
            )
            c_bin = tdir / "check_c"
            subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_src), "-lm", "-o", str(c_bin)], check=True)
            subprocess.run([str(c_bin)], check=True)

            cpp_src = tdir / "check.cpp"
            cpp_src.write_text(
                r"""#include <array>
#include <cassert>
#include <cmath>
#include "board_temp_monitor.hpp"
int main() {
    auto s25 = gait_thermal::ntc_voltage_to_celsius(1.65f);
    assert(s25.fault == gait_thermal::kFaultNone && std::fabs(s25.temp_c - 25.0f) < 0.2f);
    auto sf = gait_thermal::ntc_voltage_to_celsius(0.05f);
    assert(sf.fault == gait_thermal::kFaultNtcShort);
    std::array<gait_thermal::ChannelState, 2> chs{{
        {gait_thermal::ChannelKind::Fet, 85.0f, 108.0f, 0.0f, gait_thermal::kFaultNtcOpen},
        {gait_thermal::ChannelKind::Stator, 90.0f, 115.0f, 70.0f, gait_thermal::kFaultNone},
    }};
    auto a = gait_thermal::reduce_boards(chs);
    assert(!a.sto_trip && std::fabs(a.derate_scale - 0.25f) < 0.01f);
    chs[1].temp_c = 115.5f;
    auto b = gait_thermal::reduce_boards(chs);
    assert(b.sto_trip && b.derate_scale == 0.0f && (b.fault_mask & gait_thermal::kFaultStatorTrip));
    return 0;
}
""",
                encoding="utf-8",
            )
            cpp_bin = tdir / "check_cpp"
            subprocess.run([cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_src), "-lm", "-o", str(cpp_bin)], check=True)
            subprocess.run([str(cpp_bin)], check=True)


if __name__ == "__main__":
    unittest.main()
