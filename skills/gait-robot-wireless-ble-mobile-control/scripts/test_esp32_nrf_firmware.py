#!/usr/bin/env python3
"""10 unit tests for gait-robot-esp32-nrf-firmware (Skill #20, v1.35.0).

Includes live ISO C99 compilation (`-std=c99 -Wall -Wextra -Werror`) and
behavioral execution of the generated `common/gait_ble_protocol.h` header.
"""

from __future__ import annotations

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

import esp32_nrf_firmware_generator as gen  # noqa: E402


class TestEsp32NrfFirmware(unittest.TestCase):
    def test_01_all_targets_and_profiles_pass_default_budgets(self) -> None:
        for tg in gen.TARGETS:
            for pf in gen.PROFILES:
                b = gen.compute_firmware_budget(target=tg, profile=pf)
                self.assertTrue(b["ok"], f"{tg}/{pf} failed: {b['warnings']}")
                self.assertTrue(b["ota_partitions"]["flash_ok"])
                self.assertTrue(b["ram_budget"]["ram_ok"])
                self.assertTrue(b["ble_link_budget"]["supervision_ok"])
                self.assertTrue(b["ble_link_budget"]["mtu_ok"])

    def test_02_rejects_flash_overflow_and_bad_supervision(self) -> None:
        b_flash = gen.compute_firmware_budget(target="nrf52840", ota_app_kb=6000)
        self.assertFalse(b_flash["ota_partitions"]["flash_ok"])
        self.assertFalse(b_flash["ok"])

        b_sup = gen.compute_firmware_budget(target="nrf54l15", conn_interval_ms=20.0, supervision_timeout_ms=30)
        self.assertFalse(b_sup["ble_link_budget"]["supervision_ok"])
        self.assertFalse(b_sup["ok"])

        b_mtu = gen.compute_firmware_budget(target="esp32_c5", mtu=700)
        self.assertFalse(b_mtu["ble_link_budget"]["mtu_ok"])
        self.assertFalse(b_mtu["ok"])

    def test_03_exact_uuid_parity_with_skill16(self) -> None:
        b = gen.compute_firmware_budget("nrf54l15", "complete_sci_12dof")
        prof = gen.build_gatt_profile_json(b)
        uuids = {c["uuid"] for s in prof["services"] for c in s["characteristics"]}
        svc_uuids = {s["uuid"] for s in prof["services"]}
        for expected_svc in (
            "0x180F",
            "0x180A",
            "7a400001-5b1e-4c9a-9f10-000000000001",
            "7a400101-5b1e-4c9a-9f10-000000000001",
            "7a400201-5b1e-4c9a-9f10-000000000001",
        ):
            self.assertIn(expected_svc, svc_uuids)
        for expected_chr in (
            "0x2A19",
            "0x2A26",
            "7a400002-5b1e-4c9a-9f10-000000000001",
            "7a400003-5b1e-4c9a-9f10-000000000001",
            "7a400004-5b1e-4c9a-9f10-000000000001",
            "7a400102-5b1e-4c9a-9f10-000000000001",
            "7a400103-5b1e-4c9a-9f10-000000000001",
            "7a400202-5b1e-4c9a-9f10-000000000001",
        ):
            self.assertIn(expected_chr, uuids)

    def test_04_nrf_zephyr_scaffold_completeness(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = gen.export_firmware_project(td, target="nrf54l15", profile="complete_sci_12dof")
            self.assertTrue(res["budget_ok"])
            prj = (Path(td) / "nrf_zephyr/prj.conf").read_text(encoding="utf-8")
            gatt_c = (Path(td) / "nrf_zephyr/src/gait_gatt_service.c").read_text(encoding="utf-8")
            main_c = (Path(td) / "nrf_zephyr/src/main.c").read_text(encoding="utf-8")
            self.assertIn("CONFIG_BT_SMP_ENFORCE_MITM=y", prj)
            self.assertIn("CONFIG_BOOTLOADER_MCUBOOT=y", prj)
            self.assertIn("CONFIG_MCUBOOT_BOOTUTIL_LIB=y", prj)
            self.assertNotIn("CONFIG_MCUBOOT_IMG_MANAGER=y", prj)
            self.assertIn("CONFIG_HEAP_MEM_POOL_SIZE=0", prj)
            self.assertIn("BT_GATT_SERVICE_DEFINE", gatt_c)
            self.assertIn("BT_GATT_PERM_WRITE_AUTHEN", gatt_c)
            self.assertIn("g_mcu_is_standing", gatt_c)
            self.assertIn("gait_gatt_set_mcu_state", gatt_c)
            self.assertIn("0x000000000001ULL", gatt_c)
            self.assertIn("boot_write_img_confirmed", main_c)
            self.assertFalse((Path(td) / "esp_idf").exists())

    def test_05_esp_idf_nimble_scaffold_completeness(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = gen.export_firmware_project(td, target="esp32_c5", profile="lightweight_hip_2dof")
            self.assertTrue(res["budget_ok"])
            part = (Path(td) / "esp_idf/partitions_ota.csv").read_text(encoding="utf-8")
            sdk = (Path(td) / "esp_idf/sdkconfig.defaults").read_text(encoding="utf-8")
            nimble = (Path(td) / "esp_idf/main/gait_nimble_gatt.c").read_text(encoding="utf-8")
            app_main = (Path(td) / "esp_idf/main/app_main.c").read_text(encoding="utf-8")
            self.assertIn("ota_0", part)
            self.assertIn("ota_1", part)
            self.assertIn("CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y", sdk)
            self.assertIn("CONFIG_BT_NIMBLE_SM_SC=y", sdk)
            self.assertIn("BLE_GATT_CHR_F_WRITE_AUTHEN", nimble)
            self.assertIn("on_mode_access", nimble)
            self.assertIn("on_assist_access", nimble)
            self.assertIn("OS_MBUF_PKTLEN", nimble)
            self.assertIn("os_mbuf_copydata", nimble)
            self.assertIn("g_mcu_is_standing", nimble)
            self.assertIn("esp_task_wdt_add(NULL)", app_main)
            self.assertIn("esp_ota_mark_app_valid_cancel_rollback", app_main)
            self.assertFalse((Path(td) / "nrf_zephyr").exists())

    def test_06_emit_both_and_custom_service_injection(self) -> None:
        custom = [{
            "name": "Clinic Calibration Service",
            "uuid": "7a409901-5b1e-4c9a-9f10-000000000001",
            "characteristics": [{"name": "IMU_Bias", "uuid": "7a409902-5b1e-4c9a-9f10-000000000001", "props": ["read"]}],
        }]
        with tempfile.TemporaryDirectory() as td:
            gen.export_firmware_project(td, target="nrf54l15", emit_both=True, custom_services=custom)
            self.assertTrue((Path(td) / "nrf_zephyr/prj.conf").exists())
            self.assertTrue((Path(td) / "esp_idf/sdkconfig.defaults").exists())
            prof = json.loads((Path(td) / "common/ble_gatt_profile.json").read_text(encoding="utf-8"))
            self.assertIn("Clinic Calibration Service", [s["name"] for s in prof["services"]])

    def test_07_flutter_dart_client_matches_uuids_and_crc(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            gen.export_firmware_project(td, target="nrf54l15")
            dart = (Path(td) / "mobile/gait_ble_client.dart").read_text(encoding="utf-8")
            self.assertIn(gen.UUID_CTRL_SVC, dart)
            self.assertIn(gen.UUID_TELEM_LIVE, dart)
            self.assertIn(gen.UUID_OTA_IMAGE, dart)
            self.assertIn("crc16Ccitt", dart)
            self.assertIn("encodeGaitCommand", dart)
            self.assertIn("decodeGaitTelemetry", dart)

    def _compile_and_run_c99_harness(self, profile: str, c_body: str) -> None:
        cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
        if not cc:
            self.skipTest("No C compiler available")
        with tempfile.TemporaryDirectory() as td:
            gen.export_firmware_project(td, target="nrf54l15", profile=profile)
            harness = Path(td) / "harness.c"
            exe = Path(td) / "harness"
            harness.write_text(
                '#include <assert.h>\n#include <stdint.h>\n#include "common/gait_ble_protocol.h"\n'
                "int main(void) {\n" + c_body + "\nreturn 0;\n}\n",
                encoding="utf-8",
            )
            r = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", f"-I{td}", str(harness), "-o", str(exe)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, f"C99 compile failed:\n{r.stderr}")
            r2 = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, f"C99 runtime assert failed:\n{r2.stderr}")

    def test_08_c99_crc16_and_binary_codecs_roundtrip(self) -> None:
        self._compile_and_run_c99_harness(
            "complete_sci_12dof",
            r"""
            const uint8_t test_vec[9] = {'1','2','3','4','5','6','7','8','9'};
            assert(gait_crc16_ccitt(test_vec, 9U) == 0x29B1U);

            gait_fw_cmd_t cmd_in = {7U, 2U, 85U, 0x01U};
            gait_fw_cmd_t cmd_out = {0};
            uint8_t cbuf[GAIT_BLE_CMD_FRAME_LEN];
            assert(gait_fw_cmd_encode(&cmd_in, cbuf) == 8);
            assert(gait_fw_cmd_decode(cbuf, &cmd_out) == 0);
            assert(cmd_out.seq == 7U && cmd_out.mode_req == 2U && cmd_out.assist_pct == 85U);
            cbuf[4] ^= 0xFFU;
            assert(gait_fw_cmd_decode(cbuf, &cmd_out) == -3);

            gait_fw_telem_t t_in = {3U, 1U, 120U, 110U, -125, 430, 980U, 67U, 2U, 0U, 412U};
            gait_fw_telem_t t_out = {0};
            uint8_t tbuf[GAIT_BLE_TELEM_FRAME_LEN];
            assert(gait_fw_telem_encode(&t_in, tbuf) == 20);
            assert(gait_fw_telem_decode(tbuf, &t_out) == 0);
            assert(t_out.assist_pct == 100U && t_out.soc_pct == 100U);
            assert(t_out.hip_deg_x10 == -125 && t_out.knee_deg_x10 == 430);
            assert(t_out.grf_n == 980U && t_out.step_cnt == 412U);
            tbuf[10] ^= 0x01U;
            assert(gait_fw_telem_decode(tbuf, &t_out) == -3);
            """,
        )

    def test_09_c99_clamping_standing_lock_and_estop(self) -> None:
        self._compile_and_run_c99_harness(
            "complete_sci_12dof",
            r"""
            gait_fw_safety_state_t st = { GAIT_MODE_STAND, 0U, 0U, 0U, 0U };
            gait_fw_cmd_t walk_cmd = { 1U, (uint8_t)GAIT_MODE_LEVEL_WALK, 180U, 0U };
            /* Mode switch rejected when NOT standing, assist clamped to 100. */
            assert(gait_fw_apply_cmd(&st, &walk_cmd, 100U, 0U, 0U) == 0);
            assert(st.assist_pct == 100U);
            assert(st.active_mode == GAIT_MODE_STAND);
            /* Mode switch allowed when standing. */
            assert(gait_fw_apply_cmd(&st, &walk_cmd, 200U, 1U, 0U) == 0);
            assert(st.active_mode == GAIT_MODE_LEVEL_WALK);
            /* SAFE_HOLD must ALWAYS be accepted immediately even when NOT standing! */
            gait_fw_cmd_t hold_cmd = { 2U, (uint8_t)GAIT_MODE_SAFE_HOLD, 80U, 0U };
            assert(gait_fw_apply_cmd(&st, &hold_cmd, 250U, 0U, 0U) == 0);
            assert(st.active_mode == GAIT_MODE_SAFE_HOLD);
            /* E-Stop overrides everything. */
            assert(gait_fw_apply_cmd(&st, &walk_cmd, 300U, 1U, 1U) == -2);
            assert(st.assist_pct == 0U && st.active_mode == GAIT_MODE_SAFE_HOLD);
            """,
        )

    def test_10_c99_ota_gate_and_disconnect_policies(self) -> None:
        self._compile_and_run_c99_harness(
            "complete_sci_12dof",
            r"""
            /* OTA Gate */
            assert(gait_fw_ota_gate_check(1U, 0U, 1U, 1U) == -1); /* estop */
            assert(gait_fw_ota_gate_check(1U, 1U, 0U, 1U) == -2); /* worn */
            assert(gait_fw_ota_gate_check(0U, 0U, 0U, 1U) == -3); /* not standing */
            assert(gait_fw_ota_gate_check(1U, 0U, 0U, 0U) == -4); /* unsigned */
            assert(gait_fw_ota_gate_check(1U, 0U, 0U, 1U) == 0);  /* allowed */

            /* Complete-SCI disconnect: MUST enter SAFE_HOLD without dropping assist to 0 */
            gait_fw_safety_state_t sci = { GAIT_MODE_LEVEL_WALK, 80U, 100U, 1U, 1U };
            gait_fw_disconnect_policy(&sci, 1U);
            assert(sci.link_alive == 0U && sci.active_mode == GAIT_MODE_SAFE_HOLD && sci.assist_pct == 80U);

            /* Lightweight/incomplete disconnect: compliant ramp down */
            gait_fw_safety_state_t lw = { GAIT_MODE_LEVEL_WALK, 10U, 100U, 1U, 1U };
            gait_fw_disconnect_policy(&lw, 0U);
            assert(lw.link_alive == 0U && lw.assist_pct == 8U);
            """,
        )


if __name__ == "__main__":
    unittest.main()
