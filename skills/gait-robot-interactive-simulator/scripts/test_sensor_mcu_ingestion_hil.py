#!/usr/bin/env python3
"""Unit tests for wired sensor-to-MCU ingestion, 6-fault health gate & bench verifier."""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import sensor_mcu_ingestion_hil as shil  # noqa: E402


class TestSensorMcuIngestionHil(unittest.TestCase):
    def test_01_all_6_faults_isolated_zero_leaked(self) -> None:
        for prof in ("exo_12dof", "gaitlite_w1"):
            rep = shil.run_sensor_ingestion_fault_suite(prof)
            self.assertTrue(rep["passed"], f"{prof}: {rep['kpis']}")
            self.assertEqual(rep["kpis"]["faults_detected"], 6)
            self.assertEqual(rep["kpis"]["leaked_corrupt_samples_on"], 0)
            self.assertLessEqual(rep["kpis"]["max_tau_gate_on_nm"], 75.0)
            self.assertGreater(rep["kpis"]["max_tau_gate_off_nm"], 130.0)

    def test_02_cobs_crc16_loopback_pass_and_fault_reject(self) -> None:
        for prof, exp_bytes in (("exo_12dof", 436), ("gaitlite_w1", 112)):
            ok = shil.run_wired_bench_verification(prof, n_frames=120, inject_fault=False)
            self.assertTrue(ok["passed"], ok)
            self.assertEqual(ok["raw_frame_bytes"], exp_bytes)
            self.assertEqual(ok["crc_errors"], 0)
            self.assertEqual(ok["seq_drops"], 0)
            bad = shil.run_wired_bench_verification(prof, n_frames=150, inject_fault=True)
            self.assertFalse(bad["passed"], bad)
            self.assertGreater(bad["crc_errors"], 0)
            self.assertGreater(bad["seq_drops"], 0)

    def test_03_offline_html_zero_cdn_and_js_syntax(self) -> None:
        sim = shil.run_sensor_ingestion_fault_suite("exo_12dof")
        with tempfile.TemporaryDirectory() as td:
            hp = pathlib.Path(td) / "hil.html"
            shil.emit_sensor_hil_html(hp, sim)
            txt = hp.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"https?://", txt))
            self.assertIn("MCU Health Gate", txt)
            if shutil.which("node"):
                js = re.search(r"<script>([\s\S]*)</script>", txt).group(1)
                jp = pathlib.Path(td) / "hil.js"
                jp.write_text(js, encoding="utf-8")
                r = subprocess.run(["node", "--check", str(jp)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_04_c99_health_gate_compiles_and_executes_all_6_faults(self) -> None:
        cc = shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("No C compiler available")
        for prof in ("exo_12dof", "gaitlite_w1"):
            n_cells = shil.PROFILE_SPECS[prof]["n_cells"]
            cell_ok = shil.PROFILE_SPECS[prof]["cell_min_mv"] + 300
            mask = shil.PROFILE_SPECS[prof]["who_am_i_mask"]
            with tempfile.TemporaryDirectory() as td:
                hdr = pathlib.Path(td) / "gait_sensor_health_gate.h"
                shil.emit_c99_sensor_health_gate_header(hdr, prof)
                csrc = pathlib.Path(td) / "test_shg.c"
                exe = pathlib.Path(td) / "test_shg"
                csrc.write_text(
                    f"""
#include <stdio.h>
#include "gait_sensor_health_gate.h"

int main(void) {{
    int16_t temps_ok[2] = {{260, 340}};
    uint16_t cells[{n_cells}];
    for (int i = 0; i < {n_cells}; ++i) cells[i] = {cell_ok}u;
    if (gait_shg_run_post({mask}u, temps_ok, 2u, cells, {n_cells}u, 1u) != GAIT_SHG_FAULT_NONE) return 1;
    if (gait_shg_run_post(0u, temps_ok, 2u, cells, {n_cells}u, 1u) == GAIT_SHG_FAULT_NONE) return 2;

    gait_shg_joint_state_t st = {{0}};
    st.min_rom_mrad = -1200;
    st.max_rom_mrad = 1200;
    int16_t safe = 0;
    if (!gait_shg_ingest_joint(&st, 1000u, 100, 102, 1u, 1u, 0u, &safe) || safe != 100) return 3;
    /* 1. STALE (>2 ms) */
    if (gait_shg_ingest_joint(&st, 6000u, 120, 120, 1u, 1u, 0u, &safe)) return 4;
    if ((st.fault_mask & GAIT_SHG_FAULT_STALE) == 0u) return 5;
    /* Clean recovery refreshes timestamp */
    if (!gait_shg_ingest_joint(&st, 7000u, 130, 130, 1u, 1u, 0u, &safe) || safe != 130) return 6;
    /* 2. CRC latch after 3 consecutive fails */
    for (int i = 0; i < 3; ++i) gait_shg_ingest_joint(&st, (uint32_t)(8000 + i * 1000), 500, 500, 0u, 1u, 0u, &safe);
    if ((st.fault_mask & GAIT_SHG_FAULT_CRC) == 0u) return 7;
    /* 3. RANGE (ROM overflow) */
    gait_shg_ingest_joint(&st, 11000u, 2500, 2500, 1u, 1u, 0u, &safe);
    if ((st.fault_mask & GAIT_SHG_FAULT_RANGE) == 0u) return 8;
    /* 4. STUCK (20 identical raw samples during motion) */
    for (int i = 0; i < 21; ++i) gait_shg_ingest_joint(&st, (uint32_t)(12000 + i * 1000), 200, 200, 1u, 1u, 0u, &safe);
    if ((st.fault_mask & GAIT_SHG_FAULT_STUCK) == 0u) return 9;
    /* 5. XCHECK (dual-encoder slip > 80 mrad) */
    gait_shg_ingest_joint(&st, 34000u, 250, 420, 1u, 1u, 0u, &safe);
    if ((st.fault_mask & GAIT_SHG_FAULT_XCHECK) == 0u) return 10;
    /* 6. EMI burst (> 5 errors in 20 ms window) */
    st.emi_window_errs = 0u; st.emi_window_ticks = 0u;
    for (int i = 0; i < 6; ++i) gait_shg_ingest_joint(&st, (uint32_t)(35000 + i * 1000), 260 + i, 260 + i, 1u, 1u, 1u, &safe);
    if ((st.fault_mask & GAIT_SHG_FAULT_EMI_BURST) == 0u) return 11;
    /* Temp NTC open & skin STO */
    int16_t tsafe = 0;
    if (gait_shg_ingest_temp(-400, 0u, 300, &tsafe) != GAIT_SHG_FAULT_RANGE || tsafe != 300) return 12;
    if (gait_shg_ingest_temp(425, 1u, 360, &tsafe) != GAIT_SHG_FAULT_SKIN_STO) return 13;
    return 0;
}}
""",
                    encoding="utf-8",
                )
                rc = subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", str(csrc), "-I", td, "-o", str(exe)], capture_output=True, text=True)
                self.assertEqual(rc.returncode, 0, f"{prof} compile failed: {rc.stderr}")
                run = subprocess.run([str(exe)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, f"{prof} runtime check failed at code {run.returncode}")


if __name__ == "__main__":
    unittest.main()
