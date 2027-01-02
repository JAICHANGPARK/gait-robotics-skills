#!/usr/bin/env python3
"""Unit tests for pcb_passive_protection_auditor.py (pure Python 3 stdlib)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pcb_passive_protection_auditor as aud  # noqa: E402


def _make_pcb(fps: list[tuple[str, str, str, list[str]]]) -> str:
    blocks = ["(kicad_pcb (version 20240108)"]
    for idx, (fp, ref, val, nets) in enumerate(fps, 1):
        pad_lines = " ".join(
            f'(pad "{p_i}" smd rect (net {p_i} "{nn}"))' for p_i, nn in enumerate(nets, 1)
        )
        blocks.append(
            f'\t(footprint "{fp}" (layer "F.Cu")\n'
            f'\t\t(property "Reference" "{ref}")\n'
            f'\t\t(property "Value" "{val}")\n'
            f'\t\t{pad_lines}\n'
            f'\t)'
        )
    blocks.append(")")
    return "\n".join(blocks)


class TestPassiveProtectionAuditor(unittest.TestCase):
    def _audit_tmp(self, text: str, profile: str) -> dict:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.kicad_pcb"
            p.write_text(text, encoding="utf-8")
            return aud.audit_board(p, profile)

    def test_01_catches_floating_regulator_fb(self) -> None:
        pcb = _make_pcb([
            ("Package_SO:SOIC-8", "U_5V", "TPS54331", ["BUCK_FB", "BUCK_COMP", "BUCK_SS", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "gaitlite_4l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["no_floating_ctrl_nets"])
        self.assertIn("BUCK_FB (pads=1)", rep["details"]["floating_ctrl_nets"])

    def test_02_catches_sparse_joint_ring_3_mosfets(self) -> None:
        pcb = _make_pcb([
            ("MOSFET", "Q_A", "IPT015", ["V48", "PH_A"]),
            ("MOSFET", "Q_B", "IPT015", ["V48", "PH_B"]),
            ("MOSFET", "Q_C", "IPT015", ["V48", "PH_C"]),
            ("Res", "R_SH_A", "1mOhm", ["PH_A", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "joint_ring_6l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["six_mosfets_3phase"])
        self.assertFalse(rep["checks"]["six_gate_resistors"])
        self.assertFalse(rep["checks"]["has_fuse_48v_and_tvs"])

    def test_03_passes_complete_crutch_ui_2l(self) -> None:
        fps = [
            ("Package_DFN_QFN:UFQFPN-28", "U_MCU", "STM32G031G8U6", ["3V3", "GND", "NRST", "SWDIO", "SWCLK", "IO_1", "IO_2", "IO_3", "IO_4", "RS485_TX", "RS485_RX", "DE_485"]),
            ("Package_SO:SOIC-8", "U_RS485", "THVD1450", ["3V3", "GND", "RS485_TX", "RS485_RX", "DE_485", "RS485_A", "RS485_B"]),
            ("Resistor_SMD:R_0402", "R_485_DE", "10k", ["DE_485", "GND"]),
            ("Diode_SMD:D_SMA", "D_PWR_TVS", "SMAJ5.0A", ["5V_IN", "GND"]),
            ("Package_TO_SOT_SMD:SOT-23-5", "U_3V3", "TPS7A2033", ["5V_IN", "GND", "3V3"]),
            ("Resistor_SMD:R_0402", "R_485_T", "120R", ["RS485_A", "RS485_B"]),
            ("Resistor_SMD:R_0402", "R_485_PU", "470R", ["3V3", "RS485_A"]),
            ("Resistor_SMD:R_0402", "R_485_PD", "470R", ["RS485_B", "GND"]),
            ("Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", ["3V3", "SWDIO", "GND", "SWCLK", "NRST"]),
            ("Resistor_SMD:R_0402", "R_NRST", "10k", ["3V3", "NRST"]),
            ("Capacitor_SMD:C_0402", "C_NRST", "100nF", ["NRST", "GND"]),
            ("Resistor_SMD:R_0402", "R_BOOT0", "10k", ["SWCLK", "GND"]),
            ("Package_TO_SOT_SMD:SOT-23-6", "D_SWD_ESD", "USBLC6-4SC6", ["SWDIO_HDR", "GND", "SWCLK_HDR", "NRST", "3V3", "NRST"]),
            ("Resistor_SMD:R_0402", "R_SWDIO", "33R", ["SWDIO_HDR", "SWDIO"]),
            ("Resistor_SMD:R_0402", "R_SWCLK", "33R", ["SWCLK_HDR", "SWCLK"]),
            ("Resistor_SMD:R_0402", "R_SWD_PU", "10k", ["3V3", "SWDIO"]),
            ("Capacitor_SMD:C_0402", "C_VDDA", "100nF", ["3V3", "GND"]),
            ("Capacitor_SMD:C_0402", "C_VDDA2", "1uF", ["3V3", "GND"]),
        ]
        for i, name in enumerate(["STAND", "WALK", "SIT", "PAUSE"], 1):
            fps.append(("Button_Switch_SMD:SW_SPST_B3U-1000P", f"SW_{name}", name, [f"NET_{i}", "GND"]))
            fps.append(("Resistor_SMD:R_0402", f"R_PU{i}", "10k", ["3V3", f"NET_{i}"]))
            fps.append(("Resistor_SMD:R_0402", f"R_SR{i}", "1k", [f"NET_{i}", f"IO_{i}"]))
            fps.append(("Capacitor_SMD:C_0402", f"C_DB{i}", "100nF", [f"NET_{i}", "GND"]))
            fps.append(("Diode_SMD:D_SOD-323", f"D_ESD{i}", "TVS", [f"NET_{i}", "GND"]))
        for i in range(1, 4):
            fps.append(("LED_SMD:LED_0603", f"D_LED{i}", "LED", [f"LA_{i}", "GND"]))
            fps.append(("Resistor_SMD:R_0402", f"R_LED{i}", "330R", ["3V3", f"LA_{i}"]))
        fps.append(("Capacitor_SMD:C_0603", "C_3V3_1", "10uF", ["3V3", "GND"]))
        fps.append(("Capacitor_SMD:C_0402", "C_3V3_2", "100nF", ["3V3", "GND"]))
        rep = self._audit_tmp(_make_pcb(fps), "crutch_ui_2l")
        self.assertTrue(rep["all_checks_ok"], f"Failed: {rep}")

    def test_04_catches_missing_pelvic_hub_vcap_and_bias(self) -> None:
        pcb = _make_pcb([
            ("LQFP-100", "U_H7", "STM32H743", ["VCAP1", "VCAP2", "GND"]),
            ("TQFP-64", "U_ECAT", "LAN9252", ["ETH_BIAS", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "pelvic_hub_8l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["stm32h7_vcap_and_boot"])
        self.assertFalse(rep["checks"]["lan9252_bias_and_term"])
        self.assertFalse(rep["checks"]["has_fuse_48v"])

    def test_05_catches_missing_foot_grf_vref_and_filters(self) -> None:
        pcb = _make_pcb([
            ("SSOP-28", "U_ADC", "ADS1256", ["3V3", "GND"]),
            ("C_0402", "C_1", "100nF", ["3V3", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "foot_grf_4l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["has_vref_ref5025"])
        self.assertFalse(rep["checks"]["has_adc_crystal_and_load"])
        self.assertFalse(rep["checks"]["load_cell_rc_filters"])

    def test_06_passes_complete_joint_ring_6l(self) -> None:
        fps = [
            ("TerminalBlock_Phoenix:MKDS-1,5-2-5.08", "J_PWR_48V", "48V_IN_24A", ["V48_RAW", "GND"]),
            ("Fuse:Fuse_2512", "F_48V", "30A", ["V48_RAW", "V48"]),
            ("Diode_SMD:D_SMC", "D_TVS48", "SMDJ58CA", ["V48", "GND"]),
            ("Package_DFN_QFN:QFN-56", "U_DRV", "DRV8353RS", [
                "GND", "VGLS", "CPL", "CPH", "V48", "V48", "VCP",
                "GHA_D", "PH_A", "GLA_D", "SP_A", "SN_A",
                "SN_B", "SP_B", "GLB_D", "PH_B", "GHB_D",
                "GHC_D", "PH_C", "GLC_D", "SP_C", "SN_C",
                "SOC_R", "SOB_R", "SOA_R", "3V3", "GND",
                "DRV_NFLT", "DRV_MISO", "DRV_MOSI", "DRV_SCK", "DRV_CS",
                "DRV_EN",
                "PWM_HA", "PWM_LA", "PWM_HB", "PWM_LB", "PWM_HC", "PWM_LC",
                "DVDD", "GND",
                "SH_A", "SH_B", "SH_C",
            ]),
            ("Resistor_SMD:R_0402", "R_DRV_SDO", "10k", ["3V3", "DRV_MISO"]),
            ("Capacitor_SMD:C_0402", "C_DVDD", "1uF", ["DVDD", "GND"]),
            ("Capacitor_SMD:C_0402", "C_DRV_VREF", "100nF", ["3V3", "GND"]),
            ("Res", "R_SO_A", "100R", ["SOA_R", "SOA_ADC"]),
            ("Cap", "C_SO_A", "1nF", ["SOA_ADC", "GND"]),
            ("Res", "R_SO_B", "100R", ["SOB_R", "SOB_ADC"]),
            ("Cap", "C_SO_B", "1nF", ["SOB_ADC", "GND"]),
            ("Res", "R_SO_C", "100R", ["SOC_R", "SOC_ADC"]),
            ("Cap", "C_SO_C", "1nF", ["SOC_ADC", "GND"]),
            ("Crystal:Crystal_SMD_3225", "Y_8MHz", "8MHz", ["OSC_IN", "OSC_OUT", "GND"]),
            ("Package_DFN_QFN:UFQFPN-48", "U_MCU", "STM32G474CEU6", [
                "3V3", "GND", "NRST", "SWDIO", "SWCLK", "BOOT0",
                "ENC_CLK", "ENC_MISO", "ENC_MOSI", "ENC_EXT_CS",
                "SOA_ADC", "SOB_ADC", "SOC_ADC", "OSC_IN", "OSC_OUT",
                "DRV_NFLT", "DRV_MISO", "DRV_MOSI", "DRV_SCK", "DRV_CS", "DRV_EN",
                "PWM_HA", "PWM_LA", "PWM_HB", "PWM_LB", "PWM_HC", "PWM_LC",
            ]),
            ("Package_SO:SOIC-8", "U_CAN", "TCAN1044V", ["5V", "3V3", "GND", "CAN_H", "CAN_L", "CAN_STB"]),
            ("Capacitor_SMD:C_0402", "C_CAN_VIO", "100nF", ["3V3", "GND"]),
            ("Resistor_SMD:R_0402", "R_CAN_STB", "10k", ["CAN_STB", "GND"]),
            ("Package_SO:SOIC-8-1EP", "U_5V", "LM5164DDAR", ["V48", "GND", "5V_RAW"]),
            ("Inductor_SMD:L_4x4", "L_5V", "47uH", ["V48", "5V_RAW"]),
            ("Capacitor_SMD:C_0603", "C_ENC_3V3", "1uF", ["ENC_3V3", "GND"]),
            ("Package_SO:TSSOP-14", "U_ENC", "AS5047P", ["3V3", "ENC_3V3", "GND"]),
            ("Capacitor_SMD:C_0603", "C_VM_DRV", "100nF_100V", ["V48", "GND"]),
            ("Inductor_SMD:L_CommonMode", "L_CAN_CMC", "ACM2012", ["CAN_H", "CAN_L", "CAN_HB", "CAN_LB"]),
            ("Connector:JST_GH_4P", "J_BUS_IN", "CAN_IN", ["CAN_HB", "CAN_LB", "GND", "3V3"]),
            ("Connector:JST_GH_4P", "J_BUS_OUT", "CAN_OUT", ["CAN_HB", "CAN_LB", "GND", "3V3"]),
            ("TerminalBlock_Phoenix:MKDS_3P", "J_PHASE_UVW", "MOTOR_UVW_24A", ["PH_A", "PH_B", "PH_C"]),
            ("Connector_JST:JST_XH_S2B", "J_BRAKE", "BRAKE_48V_2P", ["V48_BUS", "BRK_SW"]),
            ("SOT-23", "Q_BRK", "DMN10H220L_100V", ["BRK_G", "GND", "BRK_SW"]),
            ("Res", "R_BRK_G", "100R", ["BRK_G", "GND"]),
            ("D_SMA", "D_BRK_FW", "SS310", ["V48_BUS", "BRK_SW"]),
            ("Connector_JST:JST_GH_6P", "J_ENC_EXT", "ENC_OUT_6P", ["3V3", "GND", "ENC_CLK", "ENC_MISO", "ENC_MOSI", "ENC_EXT_CS"]),
            ("Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", "J_SWD_MCU", "ARM_SWD_10P", ["3V3", "SWDIO", "GND", "SWCLK", "NRST"]),
            ("Resistor_SMD:R_0402", "R_NRST", "10k", ["3V3", "NRST"]),
            ("Capacitor_SMD:C_0402", "C_NRST", "100nF", ["NRST", "GND"]),
            ("Resistor_SMD:R_0402", "R_BOOT0", "10k", ["BOOT0", "GND"]),
            ("Package_TO_SOT_SMD:SOT-23-6", "D_SWD_ESD", "USBLC6-4SC6", ["SWDIO_HDR", "GND", "SWCLK_HDR", "NRST", "3V3", "NRST"]),
            ("Resistor_SMD:R_0402", "R_SWDIO", "33R", ["SWDIO_HDR", "SWDIO"]),
            ("Resistor_SMD:R_0402", "R_SWCLK", "33R", ["SWCLK_HDR", "SWCLK"]),
            ("Resistor_SMD:R_0402", "R_SWD_PU", "10k", ["3V3", "SWDIO"]),
            ("Resistor_SMD:R_0402", "R_SWD_PD", "10k", ["SWCLK", "GND"]),
            ("Capacitor_SMD:C_0402", "C_VDDA1", "1uF", ["VDDA", "GND"]),
            ("Capacitor_SMD:C_0402", "C_VDDA2", "100nF", ["VDDA", "GND"]),
            ("Capacitor_SMD:C_0603", "C_CP", "47nF", ["CPH", "CPL"]),
            ("Capacitor_SMD:C_0603", "C_VCP", "1uF", ["VCP", "V48"]),
            ("Capacitor_SMD:C_0603", "C_VGLS", "1uF", ["VGLS", "GND"]),
        ]
        for i in range(1, 5):
            fps.append(("Capacitor_SMD:C_1210", f"C_48_{i}", "10uF_100V", ["V48", "GND"]))
        for i in (1, 2):
            fps.append(("Capacitor_SMD:CP_Elec_10x10.5", f"C_48_BULK{i}", "100uF_100V", ["V48", "GND"]))
        for ph in ("A", "B", "C"):
            for side in ("H", "L"):
                gs_ret = f"PH_{ph}" if side == "H" else f"SH_{ph}"
                fps.append(("MOSFET", f"Q_{side}{ph}", "IPT015", ["V48", f"G_{side}{ph}", f"PH_{ph}"]))
                fps.append(("Res", f"R_G{side}{ph}", "10R", [f"G{side}{ph}_D", f"G_{side}{ph}"]))
                fps.append(("Res", f"R_GS{side}{ph}", "10k", [f"G_{side}{ph}", gs_ret]))
            fps.append(("Res", f"R_SH_{ph}", "1mOhm", [f"SH_{ph}", "GND"]))
            fps.append(("Res", f"R_CS_{ph}P", "100R", [f"PH_{ph}", f"SP_{ph}"]))
            fps.append(("Res", f"R_CS_{ph}N", "100R", ["GND", f"SN_{ph}"]))
            fps.append(("Res", f"R_SNUB_{ph}", "4.7R", [f"PH_{ph}", f"SNUB_{ph}"]))
            fps.append(("Cap", f"C_SNUB_{ph}", "1nF_100V", [f"SNUB_{ph}", "GND"]))
        fps.append(("Inductor_SMD:L_0603", "FB_5V_PI", "600R@100M", ["5V_RAW", "5V"]))
        rep = self._audit_tmp(_make_pcb(fps), "joint_ring_6l")
        self.assertTrue(rep["all_checks_ok"], f"Failed: {rep}")

    def test_09_catches_missing_bms_precharge_and_bat46w(self) -> None:
        pcb = _make_pcb([
            ("QFN-36", "U_CHG", "BQ25756RRVR", ["V58_IN", "GND"]),
            ("TQFP-48", "U_BMS", "BQ76952PFBR", ["VC0", "GND"]),
            ("D_SOD-323", "D_BTST1", "BAT54WS", ["CHG_BTST1", "CHG_REGN"]),
        ])
        rep = self._audit_tmp(pcb, "exo_bms_charger_4l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["bq25756_15s_charger_stage"])
        self.assertFalse(rep["checks"]["bq76952_15s_bms_and_precharge"])

    def test_07_parses_kicad10_pad_net_without_id(self) -> None:
        pcb = (
            '(kicad_pcb (version 20260101)\n'
            '\t(footprint "Connector:PinHeader_2x05" (layer "F.Cu")\n'
            '\t\t(property "Reference" "J_SWD_RF")\n'
            '\t\t(property "Value" "RF_SWD")\n'
            '\t\t(pad "1" smd rect\n\t\t\t(net "RF_SWDIO")\n\t\t)\n'
            '\t\t(pad "2" smd rect\n\t\t\t(net "RF_SWCLK")\n\t\t)\n'
            '\t)\n'
            '\t(footprint "RF:NORA-B206" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_RF")\n'
            '\t\t(property "Value" "NORA-B206")\n'
            '\t\t(pad "1" smd rect\n\t\t\t(net "RF_SWDIO")\n\t\t)\n'
            '\t\t(pad "2" smd rect\n\t\t\t(net "RF_SWCLK")\n\t\t)\n'
            '\t)\n'
            '\t(segment (start 0 0) (end 1 1) (net "ORPHAN_SEG"))\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "k10.kicad_pcb"
            p.write_text(pcb, encoding="utf-8")
            parsed = aud.parse_kicad_pcb(p)
        self.assertEqual(parsed["net_pad_counts"].get("RF_SWDIO"), 2)
        self.assertEqual(parsed["net_pad_counts"].get("RF_SWCLK"), 2)
        self.assertNotIn("ORPHAN_SEG", parsed["net_pad_counts"])

    def test_08_catches_6v_ldo_directly_on_48v_bus(self) -> None:
        pcb = _make_pcb([
            ("Package_TO_SOT_SMD:SOT-23-5", "U_3V3", "TPS7A2033", ["V48_BUS", "GND", "3V3_DIG"]),
        ])
        rep = self._audit_tmp(pcb, "joint_ring_6l")
        self.assertFalse(rep["checks"]["no_overvoltage_ldo_on_48v"])
        self.assertIn("U_3V3 (TPS7A2033)", rep["details"]["overvoltage_ldo_violations"])

    def test_10_catches_led_mcu_short_and_dumb_status_led(self) -> None:
        pcb = _make_pcb([
            ("QFN-28", "U_MCU", "STM32G031G8U6", ["3V3_DIG", "GND", "LK_1"]),
            ("LED_SMD:LED_0603_1608Metric", "D_LED_PWR", "GRN", ["LK_1", "3V3_DIG"]),
            ("LED_SMD:LED_0603_1608Metric", "D_LED_STAT", "CYA", ["LED_K", "3V3_DIG"]),
            ("Resistor_SMD:R_0402", "R_LED1", "330R", ["LED_K", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "crutch_ui_2l")
        self.assertFalse(rep["all_checks_ok"])
        self.assertFalse(rep["checks"]["led_series_current_limit_no_mcu_short"])
        self.assertFalse(rep["checks"]["status_fault_leds_mcu_driven"])

    def test_11_connector_orientation_rect_and_circle(self) -> None:
        rect_pcb = (
            '(kicad_pcb (version 20240108)\n'
            '\t(gr_rect (start 0 0) (end 100 60) (stroke (width 0.12)) (layer "Edge.Cuts"))\n'
            '\t(footprint "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 30 4 0)\n'
            '\t\t(property "Reference" "J_TOP_BAD")\n'
            '\t\t(property "Value" "BAD_INWARD")\n'
            '\t)\n'
            '\t(footprint "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 60 4 180)\n'
            '\t\t(property "Reference" "J_TOP_OK")\n'
            '\t\t(property "Value" "OK_OUTWARD")\n'
            '\t)\n'
            '\t(footprint "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 30 54 180)\n'
            '\t\t(property "Reference" "J_BOT_BAD")\n'
            '\t\t(property "Value" "BAD_INWARD")\n'
            '\t)\n'
            '\t(footprint "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 60 54 0)\n'
            '\t\t(property "Reference" "J_BOT_OK")\n'
            '\t\t(property "Value" "OK_OUTWARD")\n'
            '\t)\n'
            '\t(footprint "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 10 30 -90)\n'
            '\t\t(property "Reference" "J_XT_BAD")\n'
            '\t\t(property "Value" "BAD_INWARD")\n'
            '\t)\n'
            '\t(footprint "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 90 30 -90)\n'
            '\t\t(property "Reference" "J_XT_OK")\n'
            '\t\t(property "Value" "OK_OUTWARD")\n'
            '\t)\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "rect.kicad_pcb"
            p.write_text(rect_pcb, encoding="utf-8")
            rep = aud.audit_kicad_connector_orientations(p)
        self.assertFalse(rep["all_outward_ok"])
        failed_refs = {c["ref"] for c in rep["failures"]}
        self.assertEqual(failed_refs, {"J_TOP_BAD", "J_BOT_BAD", "J_XT_BAD"})
        recs = {c["ref"]: c["recommended_rot_deg"] for c in rep["failures"]}
        self.assertEqual(recs["J_TOP_BAD"], 180.0)
        self.assertEqual(recs["J_BOT_BAD"], 0.0)
        self.assertEqual(recs["J_XT_BAD"], 90.0)

        circ_pcb = (
            '(kicad_pcb (version 20240108)\n'
            '\t(gr_circle (center 47 47) (end 60 47) (stroke (width 0.12)) (fill no) (layer "Edge.Cuts"))\n'
            '\t(gr_circle (center 47 47) (end 94 47) (stroke (width 0.12)) (fill no) (layer "Edge.Cuts"))\n'
            '\t(footprint "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 28.5 13.0 0)\n'
            '\t\t(property "Reference" "J_STATOR_BAD")\n'
            '\t\t(property "Value" "NTC")\n'
            '\t)\n'
            '\t(footprint "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 84.5 39.5 90)\n'
            '\t\t(property "Reference" "J_BUS_OK")\n'
            '\t\t(property "Value" "CAN")\n'
            '\t)\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "circ.kicad_pcb"
            p.write_text(circ_pcb, encoding="utf-8")
            rep_c = aud.audit_kicad_connector_orientations(p)
        self.assertEqual(rep_c["board_shape"], "circle")
        self.assertEqual([c["ref"] for c in rep_c["failures"]], ["J_STATOR_BAD"])
        self.assertEqual(rep_c["failures"][0]["recommended_rot_deg"], 180.0)

        # Deep-body XT30PW-M anchored inward on an 80x42 board with mating face flush with RIGHT(+X)
        deep_pcb = (
            '(kicad_pcb (version 20240108)\n'
            '\t(gr_rect (start 0 0) (end 80 42) (stroke (width 0.12)) (layer "Edge.Cuts"))\n'
            '\t(footprint "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal" (layer "F.Cu")\n'
            '\t\t(at 64.5 28.7 -90)\n'
            '\t\t(property "Reference" "J_PACK_OUT_OK")\n'
            '\t\t(property "Value" "XT30_21V6")\n'
            '\t)\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "deep.kicad_pcb"
            p.write_text(deep_pcb, encoding="utf-8")
            rep_d = aud.audit_kicad_connector_orientations(p)
        self.assertTrue(rep_d["all_outward_ok"])
        self.assertEqual(rep_d["connectors"][0]["nearest_edge"], "RIGHT(+X)")

    def test_12_exo_interboard_power_parity_catches_and_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "gait_exo_pelvic_hub_8l.kicad_pcb").write_text(_make_pcb([
                ("JST", "J_CRUTCH", "5V", ["5V", "GND", "RS485_A", "RS485_B"]),
                ("JST", "J_CAN_L", "CANL", ["CANL_HX", "CANL_LX", "STO_A_IN", "GND"]),
                ("JST", "J_CAN_R", "CANR", ["CANR_HX", "CANR_LX", "STO_A_IN", "GND"]),
            ]), encoding="utf-8")
            (d / "gait_exo_crutch_ui_2l.kicad_pcb").write_text(_make_pcb([
                ("JST", "J_UI", "5V", ["5V_IN", "GND", "RS485_A", "RS485_B"]),
            ]), encoding="utf-8")
            (d / "gait_exo_joint_ring_6l.kicad_pcb").write_text(_make_pcb([
                ("MKDS", "J_PWR_48V", "48V", ["V48_RAW", "GND"]),
                ("JST", "J_BUS_IN", "IN", ["CANH_EXT", "CANL_EXT", "DRV_EN", "GND"]),
                ("JST", "J_BUS_OUT", "OUT", ["CANH_EXT", "CANL_EXT", "DRV_EN", "GND"]),
            ]), encoding="utf-8")
            (d / "gait_exo_foot_grf_4l.kicad_pcb").write_text(_make_pcb([
                ("MKDS", "J_PWR_48V", "48V", ["V48_RAW", "GND"]),
                ("SOIC", "U_5V5", "LM5164DDAR", ["V48_BUS", "GND"]),
                ("SOT23", "U_3V3", "TPS7A2033", ["5V", "GND"]),
                ("JST", "J_BUS", "CAN", ["CANH_EXT", "CANL_EXT", "STO_MON", "GND"]),
            ]), encoding="utf-8")
            rep = aud.audit_exo_interboard_power_parity(d)
            self.assertTrue(rep["all_parity_ok"], f"Unexpected fail: {rep}")

            # Now inject the old 3.3V Crutch mismatch bug & verify caught
            (d / "gait_exo_pelvic_hub_8l.kicad_pcb").write_text(_make_pcb([
                ("JST", "J_CRUTCH", "BAD", ["3V3_DIG", "GND", "RS485_A", "RS485_B"]),
                ("JST", "J_CAN_L", "CANL", ["CANL_HX", "CANL_LX", "STO_A_IN", "GND"]),
                ("JST", "J_CAN_R", "CANR", ["CANR_HX", "CANR_LX", "STO_A_IN", "GND"]),
            ]), encoding="utf-8")
            rep_bad = aud.audit_exo_interboard_power_parity(d)
            self.assertFalse(rep_bad["all_parity_ok"])
            self.assertFalse(rep_bad["checks"]["pelvic_crutch_5v_matches_crutch_ui_5v_in"])

    def test_13_catches_missing_external_hmi_panel_breakout(self) -> None:
        pcb = _make_pcb([
            ("Button_Switch_SMD:SW_SPST_B3U-1000P", "SW_PWR", "PWR", ["SW_PWR_R", "GND"]),
            ("Button_Switch_SMD:SW_SPST_B3U-1000P", "SW_MODE", "MODE", ["SW_MODE_R", "GND"]),
            ("Button_Switch_SMD:SW_SPST_B3U-1000P", "SW_ARM", "ARM", ["SW_ARM_R", "GND"]),
        ])
        rep = self._audit_tmp(pcb, "pelvic_hub_8l")
        self.assertFalse(rep["checks"]["has_external_hmi_panel_breakout"])

    def test_14_motor_driver_ports_gate(self) -> None:
        # Missing J_PHASE_UVW, J_BRAKE, J_ENC_EXT on JointRing-6L must fail
        pcb_bad = _make_pcb([
            ("TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J_PWR_48V", "48V", ["V48_RAW", "GND"]),
        ])
        rep_bad = self._audit_tmp(pcb_bad, "joint_ring_6l")
        self.assertFalse(rep_bad["checks"]["has_3phase_motor_output_port"])
        self.assertFalse(rep_bad["checks"]["has_failsafe_brake_driver_and_port"])
        self.assertFalse(rep_bad["checks"]["has_external_output_encoder_port"])

        # Complete JointRing-6L port set must pass all 3 new gates
        pcb_ok = _make_pcb([
            ("TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J_PWR_48V", "48V", ["V48_RAW", "GND"]),
            ("TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "J_PHASE_UVW", "UVW", ["PH_A", "PH_B", "PH_C"]),
            ("Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal", "J_BRAKE", "BRK", ["V48_BUS", "BRK_SW"]),
            ("Package_TO_SOT_SMD:SOT-23", "Q_BRK", "DMN10H220L_100V", ["BRK_G", "GND", "BRK_SW"]),
            ("Diode_SMD:D_SMA", "D_BRK_FW", "SS310", ["V48_BUS", "BRK_SW"]),
            ("Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", "J_ENC_EXT", "ENC", ["3V3_DIG", "GND", "ENC_CLK", "ENC_MISO", "ENC_MOSI", "ENC_EXT_CS"]),
        ])
        rep_ok = self._audit_tmp(pcb_ok, "joint_ring_6l")
        self.assertTrue(rep_ok["checks"]["has_3phase_motor_output_port"])
        self.assertTrue(rep_ok["checks"]["has_failsafe_brake_driver_and_port"])
        self.assertTrue(rep_ok["checks"]["has_external_output_encoder_port"])

    def test_15_datasheet_completeness_gates(self) -> None:
        pcb_g031_can = _make_pcb([
            ("QFN-28", "U_MCU", "STM32G031G8U6", ["3V3_DIG", "GND"]),
            ("SOIC-8", "U_CAN", "TCAN1044VDRQ1", ["3V3_DIG", "GND"]),
        ])
        rep_can = self._audit_tmp(pcb_g031_can, "exo_bms_charger_4l")
        self.assertFalse(rep_can["checks"]["canfd_board_has_hse_crystal_and_fdcan_mcu"])

        pcb_ecat = _make_pcb([
            ("TQFP-64", "U_ECAT", "LAN9252", ["3V3_DIG", "GND"]),
        ])
        rep_ecat = self._audit_tmp(pcb_ecat, "pelvic_hub_8l")
        self.assertFalse(rep_ecat["checks"]["lan9252_has_sii_eeprom_and_rst"])

        pcb_bms = _make_pcb([
            ("TQFP-48", "U_BMS", "BQ76942PFBR", ["VC0", "VC1", "VC2", "VC3", "VC4", "VC5", "VC6"]),
        ])
        rep_bms = self._audit_tmp(pcb_bms, "gaitlite_bms_6s")
        self.assertFalse(rep_bms["checks"]["bq76942_6s_top_cell_on_vc10"])

        pcb_drv = _make_pcb([
            ("VQFN-48", "U_DRV", "DRV8353RS", ["V48_BUS", "GND"]),
        ])
        rep_drv = self._audit_tmp(pcb_drv, "joint_ring_6l")
        self.assertFalse(rep_drv["checks"]["drv8353_has_phase_feedback_vref_and_3ch_csa"])

    def test_16_swd_debugger_vdda_and_h7_lan9252_datasheet_gates(self) -> None:
        # Missing SWD ESD/33R/PU/PD and missing second VDDA cap must fail
        pcb_swd_bad = _make_pcb([
            ("LQFP-64", "U_MCU", "STM32G474RET6", ["3V3_DIG", "GND"]),
            ("Capacitor_SMD:C_0402", "C_VDDA", "1uF", ["VDDA", "GND"]),
        ])
        rep_swd = self._audit_tmp(pcb_swd_bad, "gaitlite_4l")
        self.assertFalse(rep_swd["checks"]["swd_debugger_protection_and_conditioning"])
        self.assertFalse(rep_swd["checks"]["vdda_dual_cap_decoupling"])

        # Wrong LAN9252 R_BIAS (12.4k instead of 12.1k), wrong VCAP (4.7uF instead of 2.2uF), wrong H7 pins
        pcb_h7_bad = _make_pcb([
            ("LQFP-100", "U_H7", "STM32H743VIT6", ["GND"] * 21),
            ("Resistor_SMD:R_0402", "R_BIAS", "12.4k_1%", ["ECAT_BIAS", "GND"]),
            ("Capacitor_SMD:C_0603", "C_VCAP1", "4.7uF", ["VCAP1", "GND"]),
            ("Capacitor_SMD:C_0603", "C_VCAP2", "4.7uF", ["VCAP2", "GND"]),
        ])
        rep_h7_bad = self._audit_tmp(pcb_h7_bad, "pelvic_hub_8l")
        self.assertFalse(rep_h7_bad["checks"]["stm32h7_vcap_vref_vbat_and_lan9252_rbias_12k1"])

        # Exact DS12110/AN4938 + DS00001909 values must pass
        h7_nets = ["NC"] * 75
        h7_nets[5] = "3V3_DIG"   # pin 6 VBAT
        h7_nets[9] = "GND"       # pin 10 VSS
        h7_nets[10] = "3V3_DIG"  # pin 11 VDD
        h7_nets[18] = "GND"      # pin 19 VSSA
        h7_nets[19] = "VDDA"     # pin 20 VREF+
        h7_nets[20] = "VDDA"     # pin 21 VDDA
        h7_nets[47] = "VCAP1"    # pin 48 VCAP1
        h7_nets[72] = "VCAP2"    # pin 73 VCAP2
        pcb_h7_ok = _make_pcb([
            ("LQFP-100", "U_H7", "STM32H743VIT6", h7_nets),
            ("Resistor_SMD:R_0402", "R_BIAS", "12.1k_1%", ["ECAT_BIAS", "GND"]),
            ("Capacitor_SMD:C_0603", "C_VCAP1", "2.2uF", ["VCAP1", "GND"]),
            ("Capacitor_SMD:C_0603", "C_VCAP2", "2.2uF", ["VCAP2", "GND"]),
        ])
        rep_h7_ok = self._audit_tmp(pcb_h7_ok, "pelvic_hub_8l")
        self.assertTrue(rep_h7_ok["checks"]["stm32h7_vcap_vref_vbat_and_lan9252_rbias_12k1"])

        # Unconnected pad "1" (no net) before connected pad "6" ("3V3_DIG") must NOT steal pad "6"'s net
        unconn_pcb = (
            '(kicad_pcb (version 20240108)\n'
            '\t(footprint "LQFP-100" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_H7")\n'
            '\t\t(property "Value" "STM32H743VIT6")\n'
            '\t\t(pad "1" smd rect (at 0 0) (size 0.3 1.0))\n'
            '\t\t(pad "6" smd rect (at 1 0) (size 0.3 1.0) (net 1 "3V3_DIG"))\n'
            '\t)\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "unconn.kicad_pcb"
            p.write_text(unconn_pcb, encoding="utf-8")
            pm = aud._parse_fp_pin_nets(p)
        self.assertNotIn("1", pm["U_H7"])
        self.assertEqual(pm["U_H7"]["6"], "3V3_DIG")


    def test_17_official_silicon_pinouts_lan9252_bq76952_drv8353(self) -> None:
        # LAN9252 with wrong PHY/RBIAS pins (old 10/12/13/61/62) must fail
        ec_bad = (
            '(kicad_pcb (version 20240108)\n'
            '\t(footprint "TQFP-64" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_ECAT")\n'
            '\t\t(property "Value" "LAN9252")\n'
            '\t\t(pad "1" smd rect (net 1 "EXI"))\n'
            '\t\t(pad "2" smd rect (net 2 "EXO_IC"))\n'
            '\t\t(pad "10" smd rect (net 3 "ETH_TXP"))\n'
            '\t\t(pad "11" smd rect (net 4 "ECAT_RST_N"))\n'
            '\t\t(pad "61" smd rect (net 5 "ETH_TXN"))\n'
            '\t\t(pad "62" smd rect (net 6 "ECAT_BIAS"))\n'
            '\t)\n)'
        )
        rep_ec_bad = self._audit_tmp(ec_bad, "pelvic_hub_8l")
        self.assertFalse(rep_ec_bad["checks"]["lan9252_official_phy_and_rbias_pins"])

        # BQ76952 with shifted pins (old 19=SRN, 23=SDA, 24=SCL) must fail
        bms_bad = (
            '(kicad_pcb (version 20240108)\n'
            '\t(footprint "TQFP-48" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_BMS")\n'
            '\t\t(property "Value" "BQ76952PFBR")\n'
            '\t\t(pad "18" smd rect (net 1 "BMS_SRP"))\n'
            '\t\t(pad "19" smd rect (net 2 "BMS_SRN"))\n'
            '\t\t(pad "23" smd rect (net 3 "I2C_SDA"))\n'
            '\t\t(pad "24" smd rect (net 4 "I2C_SCL"))\n'
            '\t)\n)'
        )
        rep_bms_bad = self._audit_tmp(bms_bad, "exo_bms_charger_4l")
        self.assertFalse(rep_bms_bad["checks"]["bq76952_official_tqfp48_pins"])

        # DRV8353RS missing SDO pull-up must fail
        drv_bad = (
            '(kicad_pcb (version 20240108)\n'
            '\t(footprint "VQFN-48" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_DRV")\n'
            '\t\t(property "Value" "DRV8353RS")\n'
            '\t\t(pad "29" smd rect (net 1 "DRV_MISO"))\n'
            '\t)\n)'
        )
        rep_drv_bad = self._audit_tmp(drv_bad, "joint_ring_6l")
        self.assertFalse(rep_drv_bad["checks"]["drv8353_official_rgz48_pins_and_sdo_pullup"])

    def test_18_catches_usblc6_tlv431_package_mismatch_and_estop_polarity(self) -> None:
        bad = (
            '(kicad_pcb (version 20240108)\n'
            '\t(footprint "SOT-23-6" (layer "F.Cu")\n'
            '\t\t(property "Reference" "D_ESD")\n'
            '\t\t(property "Value" "USBLC6-2SC6")\n'
            '\t\t(pad "1" smd rect (net 1 "A"))\n'
            '\t\t(pad "3" smd rect (net 2 "B"))\n'
            '\t\t(pad "4" smd rect (net 3 "C"))\n'
            '\t\t(pad "5" smd rect (net 4 "VBUS_USBC"))\n'
            '\t\t(pad "6" smd rect (net 5 "D"))\n'
            '\t)\n'
            '\t(footprint "SOT-23" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_BRK_REF")\n'
            '\t\t(property "Value" "TLV431")\n'
            '\t\t(pad "1" smd rect (net 6 "BRK_REF"))\n'
            '\t\t(pad "2" smd rect (net 7 "GND"))\n'
            '\t\t(pad "3" smd rect (net 6 "BRK_REF"))\n'
            '\t)\n'
            '\t(footprint "TDSON-8-1" (layer "F.Cu")\n'
            '\t\t(property "Reference" "Q_CHG")\n'
            '\t\t(property "Value" "IPT015N10N5")\n'
            '\t)\n'
            '\t(footprint "Raytac_MDBT50Q" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_RF")\n'
            '\t\t(property "Value" "NORA-B206-10B")\n'
            '\t)\n'
            '\t(footprint "JST_GH" (layer "F.Cu")\n'
            '\t\t(property "Reference" "J_ESTOP")\n'
            '\t\t(property "Value" "ESTOP_NC_4P")\n'
            '\t\t(pad "1" smd rect (net 8 "3V3_DIG"))\n'
            '\t\t(pad "2" smd rect (net 9 "STO_RAW"))\n'
            '\t)\n'
            '\t(footprint "QFN-40" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_DRV_L")\n'
            '\t\t(property "Value" "DRV8316CR_L")\n'
            '\t\t(pad "21" smd rect (net 10 "STO_KILL"))\n'
            '\t)\n'
            ')'
        )
        rep = self._audit_tmp(bad, "gaitlite_4l")
        self.assertFalse(rep["checks"]["no_usblc6_2sc6_misuse_or_hv_vbus"])
        self.assertFalse(rep["checks"]["no_tlv431_cathode_to_gnd"])
        self.assertFalse(rep["checks"]["no_package_mismatch_or_generic_mpn"])
        self.assertFalse(rep["checks"]["gaitlite_estop_failsafe_polarity"])

    def test_19_catches_bat54a_chopper_latch_and_highside_rgs_to_gnd(self) -> None:
        gw_bad = _make_pcb([
            ("SOT-23", "D_STO_OR", "BAT54A", ["STO_KILL", "DRVOFF_MCU", "DRVOFF_SAFE"]),
            ("R_0402", "R_BRK_OV1", "200k", ["VBAT_21V6", "BRK_SNS"]),
            ("R_0402", "R_BRK_OV2", "10k", ["BRK_SNS", "GND"]),
            ("R_0402", "R_BRK_HYST", "330k", ["BRK_DRV", "BRK_SNS"]),
        ])
        rep_gw_bad = self._audit_tmp(gw_bad, "gaitlite_4l")
        self.assertFalse(rep_gw_bad["checks"]["gaitlite_estop_or_diode_bat54c"])
        self.assertFalse(rep_gw_bad["checks"]["gaitlite_chopper_voff_above_vbat_max"])

        gw_ok = _make_pcb([
            ("SOT-23", "D_STO_OR", "BAT54C", ["STO_KILL", "DRVOFF_MCU", "DRVOFF_SAFE"]),
            ("R_0402", "R_BRK_OV1", "205k", ["VBAT_21V6", "BRK_SNS"]),
            ("R_0402", "R_BRK_OV2", "10k", ["BRK_SNS", "GND"]),
            ("R_0402", "R_BRK_HYST", "1.0M", ["BRK_DRV", "BRK_SNS"]),
        ])
        rep_gw_ok = self._audit_tmp(gw_ok, "gaitlite_4l")
        self.assertTrue(rep_gw_ok["checks"]["gaitlite_estop_or_diode_bat54c"])
        self.assertTrue(rep_gw_ok["checks"]["gaitlite_chopper_voff_above_vbat_max"])

        ph_bad = _make_pcb([
            ("R_0402", "R_BRK_OV1", "442k", ["V48_BUS", "BRK_SNS"]),
            ("R_0402", "R_BRK_OV2", "10k", ["BRK_SNS", "GND"]),
            ("R_0402", "R_BRK_HYST", "680k", ["BRK_DRV", "BRK_SNS"]),
        ])
        self.assertFalse(self._audit_tmp(ph_bad, "pelvic_hub_8l")["checks"]["pelvic_chopper_voff_above_vbat_max"])

        ph_ok = _make_pcb([
            ("R_0402", "R_BRK_OV1", "442k", ["V48_BUS", "BRK_SNS"]),
            ("R_0402", "R_BRK_OV2", "10k", ["BRK_SNS", "GND"]),
            ("R_0402", "R_BRK_HYST", "1.5M", ["BRK_DRV", "BRK_SNS"]),
        ])
        self.assertTrue(self._audit_tmp(ph_ok, "pelvic_hub_8l")["checks"]["pelvic_chopper_voff_above_vbat_max"])

        jr_bad = _make_pcb([
            ("R_0402", "R_GSHA", "10k", ["G_HA", "GND"]),
            ("R_0402", "R_GSHB", "10k", ["G_HB", "GND"]),
            ("R_0402", "R_GSHC", "10k", ["G_HC", "GND"]),
        ])
        rep_jr_bad = self._audit_tmp(jr_bad, "joint_ring_6l")
        self.assertFalse(rep_jr_bad["checks"]["highside_rgs_tied_to_phase_not_gnd"])
        self.assertFalse(rep_jr_bad["checks"]["bulk_caps_ge_2"])

        jr_ok = _make_pcb([
            ("R_0402", "R_GSHA", "10k", ["G_HA", "PH_A"]),
            ("R_0402", "R_GSHB", "10k", ["G_HB", "PH_B"]),
            ("R_0402", "R_GSHC", "10k", ["G_HC", "PH_C"]),
            ("CP_Elec", "C_48_BULK1", "100uF_80V", ["V48_BUS", "GND"]),
            ("CP_Elec", "C_48_BULK2", "100uF_80V", ["V48_BUS", "GND"]),
        ])
        rep_jr_ok = self._audit_tmp(jr_ok, "joint_ring_6l")
        self.assertTrue(rep_jr_ok["checks"]["highside_rgs_tied_to_phase_not_gnd"])
        self.assertTrue(rep_jr_ok["checks"]["bulk_caps_ge_2"])

    def test_18_mdbt50q_pin40_reset_and_rf_swd_esd(self) -> None:
        # Wrong old nRF52832 reset pin 43 (P0.21) without ESD/damping must FAIL
        bad_pcb = (
            '(kicad_pcb (version 20260101)\n'
            '\t(footprint "RF_Module:Raytac_MDBT50Q" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_RF")\n'
            '\t\t(property "Value" "MDBT50Q-1MV2")\n'
            '\t\t(pad "43" smd rect (net "RF_NRST"))\n'
            '\t\t(pad "51" smd rect (net "RF_SWDIO"))\n'
            '\t\t(pad "53" smd rect (net "RF_SWCLK"))\n'
            '\t)\n'
            '\t(footprint "Package_QFP:LQFP-100" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_H7")\n'
            '\t\t(property "Value" "STM32H743VIT6")\n'
            '\t)\n'
            ')'
        )
        rep_bad = self._audit_tmp(bad_pcb, "pelvic_hub_8l")
        self.assertFalse(rep_bad["checks"]["nrf52840_mdbt50q_pin40_reset_and_swd_esd"])

        # Correct nRF52840 Pin 40 (P0.18) + D_RF_SWD_ESD + 33R damping + RC reset must PASS
        ok_pcb = (
            '(kicad_pcb (version 20260101)\n'
            '\t(footprint "RF_Module:Raytac_MDBT50Q" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_RF")\n'
            '\t\t(property "Value" "MDBT50Q-1MV2")\n'
            '\t\t(pad "40" smd rect (net "RF_NRST"))\n'
            '\t\t(pad "51" smd rect (net "RF_SWDIO"))\n'
            '\t\t(pad "53" smd rect (net "RF_SWCLK"))\n'
            '\t)\n'
            '\t(footprint "Package_QFP:LQFP-100" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_H7")\n'
            '\t\t(property "Value" "STM32H743VIT6")\n'
            '\t)\n'
            '\t(footprint "Package_TO_SOT_SMD:SOT-23-6" (layer "F.Cu") (property "Reference" "D_RF_SWD_ESD") (property "Value" "USBLC6-4SC6"))\n'
            '\t(footprint "Resistor_SMD:R_0402" (layer "F.Cu") (property "Reference" "R_RF_SWDIO") (property "Value" "33R"))\n'
            '\t(footprint "Resistor_SMD:R_0402" (layer "F.Cu") (property "Reference" "R_RF_SWCLK") (property "Value" "33R"))\n'
            '\t(footprint "Resistor_SMD:R_0402" (layer "F.Cu") (property "Reference" "R_RF_RST") (property "Value" "10k"))\n'
            '\t(footprint "Capacitor_SMD:C_0402" (layer "F.Cu") (property "Reference" "C_RF_RST") (property "Value" "100nF"))\n'
            ')'
        )
        rep_ok = self._audit_tmp(ok_pcb, "pelvic_hub_8l")
        self.assertTrue(rep_ok["checks"]["nrf52840_mdbt50q_pin40_reset_and_swd_esd"])

    def test_20_rev67_back_emf_power_safety(self) -> None:
        # Bad 48V BMS: 32V Fuse_2512, 63V bulk cap, BSS123 N-ch precharge w/ 20R
        bad_bms = (
            '(kicad_pcb (version 20260101)\n'
            '  (footprint "Fuse:Fuse_2512_6332Metric" (property "Reference" "F_PACK") (property "Value" "30A"))\n'
            '  (footprint "Capacitor_SMD:CP_Elec_10x10.5" (property "Reference" "C_IN_BLK") (property "Value" "100uF_63V"))\n'
            '  (footprint "Package_TO_SOT_SMD:SOT-23" (property "Reference" "Q_PCHG") (property "Value" "BSS123"))\n'
            '  (footprint "Resistor_SMD:R_2512_6332Metric" (property "Reference" "R_PCHG") (property "Value" "20R_5W"))\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_bms.kicad_pcb"
            p.write_text(bad_bms, encoding="utf-8")
            r = aud.audit_rev67_back_emf_power_safety(p, "exo_bms_charger_4l")
        self.assertFalse(r["all_rev67_ok"])
        self.assertFalse(r["checks"]["hv48_no_32v_fuse_2512"])
        self.assertFalse(r["checks"]["hv48_bulk_caps_100v_rated"])
        self.assertFalse(r["checks"]["bq76952_pch_precharge_safe"])

        # Bad GaitLite-4L: non-logic-level BSC016N06NS, 2.2R dump, SMA SS34, missing PTCs
        bad_gw = (
            '(kicad_pcb (version 20260101)\n'
            '  (footprint "Package_TO_SOT_SMD:TDSON-8-1" (property "Reference" "Q_BRK") (property "Value" "BSC016N06NS"))\n'
            '  (footprint "Resistor_SMD:R_2512_6332Metric" (property "Reference" "R_BRK_DUMP") (property "Value" "2.2R_5W"))\n'
            '  (footprint "Diode_SMD:D_SMA" (property "Reference" "D_BRK_FW") (property "Value" "SS34"))\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_gw.kicad_pcb"
            p.write_text(bad_gw, encoding="utf-8")
            r = aud.audit_rev67_back_emf_power_safety(p, "gaitlite_4l")
        self.assertFalse(r["all_rev67_ok"])
        self.assertFalse(r["checks"]["gaitlite_regen_logic_level_and_soa"])
        self.assertFalse(r["checks"]["external_port_ptc_polyfuses"])

        # Good 48V BMS passes all Rev 6.7 checks
        ok_bms = (
            '(kicad_pcb (version 20260101)\n'
            '  (footprint "Fuse:Fuse_Littelfuse-NANO2-451_453" (property "Reference" "F_PACK") (property "Value" "30A_125VDC_0456"))\n'
            '  (footprint "Capacitor_SMD:CP_Elec_10x10.5" (property "Reference" "C_IN_BLK") (property "Value" "100uF_100V"))\n'
            '  (footprint "Package_TO_SOT_SMD:SOT-223-3_TabPin2" (property "Reference" "Q_PCHG") (property "Value" "DMP10H400SE"))\n'
            '  (footprint "Resistor_SMD:R_0402_1005Metric" (property "Reference" "R_G_PCHG") (property "Value" "10k"))\n'
            '  (footprint "Resistor_SMD:R_0402_1005Metric" (property "Reference" "R_PCHG_PU") (property "Value" "1M"))\n'
            '  (footprint "Diode_SMD:D_SOD-123" (property "Reference" "D_Z_PCHG") (property "Value" "BZT52C15"))\n'
            '  (footprint "Resistor_SMD:R_2512_6332Metric" (property "Reference" "R_PCHG") (property "Value" "100R_2512_PULSE"))\n'
            ')'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ok_bms.kicad_pcb"
            p.write_text(ok_bms, encoding="utf-8")
            r = aud.audit_rev67_back_emf_power_safety(p, "exo_bms_charger_4l")
        self.assertTrue(r["all_rev67_ok"], f"Unexpected fail: {r}")

    def test_21_heavy_48v_class_scaling(self) -> None:
        # Cloned small 2 oz EXO joint board MUST fail heavy_joint scaling gate
        small_joint = (
            '(kicad_pcb (version 20260101)\n'
            '  (setup (stackup (layer "F.Cu" (type "copper") (thickness 0.07)) (layer "B.Cu" (type "copper") (thickness 0.07))))\n'
            '  (gr_circle (center 50 50) (end 97 50) (layer "Edge.Cuts"))\n'
            '  (footprint "Package_TO_SOT_SMD:TDSON-8-1" (property "Reference" "Q_HA") (property "Value" "ISC036N10NM6"))\n'
            '  (footprint "Fuse:Fuse_Littelfuse-NANO2-451_453" (property "Reference" "F_48V") (property "Value" "40A_72VDC_0456"))\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "small_joint.kicad_pcb"
            p.write_text(small_joint, encoding="utf-8")
            r = aud.audit_heavy_48v_class_scaling(p, "heavy_joint")
        self.assertFalse(r["all_heavy_ok"])
        self.assertFalse(r["checks"]["outer_copper_3oz"])
        self.assertFalse(r["checks"]["outer_diam_ge_110mm"])
        self.assertFalse(r["checks"]["parallel_12x_inverter_fets_and_gates"])
        self.assertFalse(r["checks"]["hv_fuse_ge_80a"])

        # True Heavy-Class 3 oz Ø114 mm 12-FET joint driver PASSES
        heavy_fps = [
            '(footprint "Fuse:Fuse_Littelfuse-NANO2-451_453" (property "Reference" "F_48V") (property "Value" "40A_72VDC_0456"))',
            '(footprint "Fuse:Fuse_Littelfuse-NANO2-451_453" (property "Reference" "F_48V_2") (property "Value" "40A_72VDC_0456"))',
        ]
        for ref in ("J_LUG_48V_P", "J_LUG_48V_N", "J_LUG_PH_A", "J_LUG_PH_B", "J_LUG_PH_C"):
            heavy_fps.append(f'(footprint "MountingHole:MountingHole_5.3mm_M5_Pad_TopBottom" (property "Reference" "{ref}") (property "Value" "M5_LUG"))')
        for i in range(1, 7):
            heavy_fps.append(f'(footprint "Capacitor_SMD:CP_Elec_10x10.5" (property "Reference" "C_48_BULK{i}") (property "Value" "100uF_100V"))')
        for ph in ("A", "B", "C"):
            heavy_fps.append(f'(footprint "Capacitor_SMD:C_1210_3225Metric" (property "Reference" "C_48_MLCC_{ph}") (property "Value" "4.7uF_100V"))')
        heavy_fps.append('(footprint "Diode_SMD:D_SMC" (property "Reference" "D_TVS48") (property "Value" "SMDJ58A"))')
        for ph in ("A", "B", "C"):
            for side in ("H", "L"):
                for suf in ("", "2"):
                    heavy_fps.append(f'(footprint "Package_TO_SOT_SMD:TDSON-8-1" (property "Reference" "Q_{side}{ph}{suf}") (property "Value" "ISC036N10NM6"))')
                    heavy_fps.append(f'(footprint "Resistor_SMD:R_0603" (property "Reference" "R_G{side}{ph}{suf}") (property "Value" "10R"))')
        ok_joint = (
            '(kicad_pcb (version 20260101)\n'
            '  (setup (stackup (layer "F.Cu" (type "copper") (thickness 0.105)) (layer "B.Cu" (type "copper") (thickness 0.105))))\n'
            '  (gr_circle (center 60 60) (end 117 60) (layer "Edge.Cuts"))\n'
            + "\n".join(heavy_fps) + "\n)\n"
        )
        # Under-via'd / no-F.Cu-pour board must be CAUGHT by IPC-2152 gate
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "undervia_joint.kicad_pcb"
            p.write_text(ok_joint, encoding="utf-8")
            r = aud.audit_heavy_48v_class_scaling(p, "heavy_joint")
        self.assertFalse(r["all_heavy_ok"])
        self.assertFalse(r["checks"]["hc_via_ampacity_ok"])
        self.assertFalse(r["checks"]["hc_fcu_copper_pours_ok"])

        # True Heavy-Class 3 oz Ø114 mm 12-FET joint driver WITH F.Cu pours, stitching vias & CHASSIS_PE ESD PASSES
        via_lines = []
        for net, cnt in (("V48_RAW", 20), ("V48_BUS", 30), ("PH_A", 20), ("PH_B", 20), ("PH_C", 20), ("GND", 40)):
            for k in range(cnt):
                via_lines.append(f'\t(via (at {k} 0) (size 0.7) (drill 0.35) (layers "F.Cu" "B.Cu") (net "{net}"))')
        zone_lines = [
            f'\n\t(zone (net 1) (net_name "{zn}") (layer "F.Cu") (fill yes))'
            for zn in ("V48_RAW", "V48_BUS", "PH_A", "PH_B", "PH_C")
        ]
        esd_lines = [
            '(footprint "Resistor_SMD:R_1206_3216Metric" (property "Reference" "R_PE_BLEED") (property "Value" "1M_1206_HV") (pad "1" smd rect (net "CHASSIS_PE")))',
            '(footprint "Capacitor_SMD:C_1206_3216Metric" (property "Reference" "C_PE_YCAP") (property "Value" "1nF_2kV_1206") (pad "1" smd rect (net "CHASSIS_PE")))',
            '(footprint "Diode_SMD:D_SMB" (property "Reference" "D_PE_TVS") (property "Value" "SMBJ58CA") (pad "1" smd rect (net "CHASSIS_PE")))',
        ]
        bmask_dnp_lines = [
            f'\t(gr_rect (start {10+k*6} 10) (end {14+k*6} 13) (layer "B.Mask") (fill yes))'
            for k in range(3)
        ]
        ok_joint_full = ok_joint[:-2] + "\n" + "\n".join(esd_lines) + "\n" + "\n".join(via_lines) + "\n" + "\n".join(zone_lines) + "\n" + "\n".join(bmask_dnp_lines) + "\n)\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ok_joint.kicad_pcb"
            p.write_text(ok_joint_full, encoding="utf-8")
            r = aud.audit_heavy_48v_class_scaling(p, "heavy_joint")
        self.assertTrue(r["all_heavy_ok"], f"Unexpected fail: {r}")

        # Missing CHASSIS_PE ESD bleed network must be CAUGHT
        ok_no_esd = ok_joint[:-2] + "\n" + "\n".join(via_lines) + "\n" + "\n".join(zone_lines) + "\n)\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "no_esd_joint.kicad_pcb"
            p.write_text(ok_no_esd, encoding="utf-8")
            r = aud.audit_heavy_48v_class_scaling(p, "heavy_joint")
        self.assertFalse(r["checks"]["chassis_pe_esd_bleed_network_ok"])

    def test_22_catches_undersized_hv_electrolytic_fp(self) -> None:
        bad_pcb = (
            '(kicad_pcb (version 20260101)\n'
            '\t(footprint "Capacitor_SMD:CP_Elec_6.3x9.9" (property "Reference" "C_48_BULK1") (property "Value" "100uF_100V") (pad "1" smd rect (net "V48_BUS")) (pad "2" smd rect (net "GND")))\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_cap.kicad_pcb"
            p.write_text(bad_pcb, encoding="utf-8")
            r = aud.audit_board(p, "joint_ring_6l")
        self.assertFalse(r["checks"]["no_undersized_hv_electrolytic_fp"])
        self.assertIn("C_48_BULK1", r["details"]["undersized_hv_caps"][0])

    def test_23_rev48_catches_drv8316cr_bms_fuse_drill_hv_and_sw_pour_defects(self) -> None:
        bad = (
            '(kicad_pcb (version 20260206)\n'
            '\t(footprint "QFN-40"\n\t\t(at 10 10)\n'
            '\t\t(property "Reference" "U_DRV_L")\n\t\t(property "Value" "DRV8316CR_L")\n'
            '\t\t(pad "1" smd rect (at -2 0) (size 0.5 0.5) (net "DRV_CS_L"))\n'
            '\t\t(pad "25" smd rect (at 2 0) (size 0.5 0.5) (net "GND"))\n'
            '\t\t(pad "26" smd rect (at 2 0.4) (size 0.5 0.5) (net "PWM_L_HA"))\n'
            '\t)\n'
            '\t(footprint "TDSON-8-1"\n\t\t(at 20 10)\n'
            '\t\t(property "Reference" "Q_CHG1")\n\t\t(property "Value" "ISC036N10NM6")\n'
            '\t\t(pad "1" smd rect (at 0 0) (size 1 1) (net "FET_MID"))\n'
            '\t\t(pad "4" smd rect (at 0 1) (size 1 1) (net "CHG_G"))\n'
            '\t\t(pad "5" smd rect (at 0 2) (size 1 1) (net "PACK_FUSED"))\n'
            '\t)\n'
            '\t(footprint "TDSON-8-1"\n\t\t(at 25 10)\n'
            '\t\t(property "Reference" "Q_CHG2")\n\t\t(property "Value" "ISC036N10NM6")\n'
            '\t\t(pad "1" smd rect (at 0 0) (size 1 1) (net "FET_MID"))\n'
            '\t\t(pad "4" smd rect (at 0 1) (size 1 1) (net "CHG_G"))\n'
            '\t\t(pad "5" smd rect (at 0 2) (size 1 1) (net "PACK_FUSED"))\n'
            '\t)\n'
            '\t(footprint "TDSON-8-1"\n\t\t(at 30 10)\n'
            '\t\t(property "Reference" "Q_DSG1")\n\t\t(property "Value" "ISC036N10NM6")\n'
            '\t\t(pad "1" smd rect (at 0 0) (size 1 1) (net "FET_MID"))\n'
            '\t\t(pad "4" smd rect (at 0 1) (size 1 1) (net "DSG_G"))\n'
            '\t\t(pad "5" smd rect (at 0 2) (size 1 1) (net "V48_OUT"))\n'
            '\t)\n'
            '\t(footprint "Fuse_Heavy:Fuse_Littelfuse-NANO2-451_453"\n\t\t(at 40 10)\n'
            '\t\t(property "Reference" "F_48V")\n\t\t(property "Value" "40A_72VDC_0456")\n'
            '\t\t(pad "1" smd rect (at -2.45 0) (size 1.5 2.0) (net "V48_RAW"))\n'
            '\t\t(pad "2" smd rect (at 2.45 0) (size 1.5 2.0) (net "V48_BUS"))\n'
            '\t)\n'
            '\t(footprint "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"\n\t\t(at 50 10)\n'
            '\t\t(property "Reference" "J_BRK_DUMP")\n\t\t(property "Value" "BRK_DUMP_2R2_200W")\n'
            '\t\t(pad "1" thru_hole circle (at 0 0) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask") (net "V48_BUS"))\n'
            '\t)\n'
            '\t(footprint "QFN-36"\n\t\t(at 60 10)\n'
            '\t\t(property "Reference" "U_CHG")\n\t\t(property "Value" "BQ25756RRVR")\n'
            '\t)\n'
            '\t(via (at 50 10) (size 0.5) (drill 0.25) (layers "F.Cu" "B.Cu") (net "V48_BUS"))\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad_rev48.kicad_pcb"
            pro = Path(td) / "bad_rev48.kicad_pro"
            p.write_text(bad, encoding="utf-8")
            pro.write_text('{"net_settings":{"classes":[{"name":"Power","clearance":0.16}]}}', encoding="utf-8")
            r = aud.audit_rev48_silicon_dfm_integrity(p, pro)
        self.assertFalse(r["all_rev48_ok"])
        for gate in (
            "drv8316cr_ti_pinout_valid",
            "bms_fet_body_diode_and_gate_resistors_valid",
            "fuse_footprint_matches_rating",
            "zero_drill_collisions_and_dangling",
            "hv_clearance_and_regen_power_valid",
            "charger_sw_nodes_have_copper_pours",
        ):
            self.assertFalse(r["checks"][gate], f"Expected {gate} to fail: {r}")

    def test_24_rev48_all_10_live_robot_boards_pass(self) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        for rel in aud._REV48_ALL_BOARDS:
            r = aud.audit_rev48_silicon_dfm_integrity(repo_root / rel)
            self.assertTrue(r["all_rev48_ok"], f"Rev 4.8 failed on {rel}: {r['errors']}")

    def test_25_rev48_catches_component_courtyard_overlap(self) -> None:
        bad = (
            '(kicad_pcb (version 20260206)\n'
            '\t(footprint "Fuse_BF1" (layer "F.Cu")\n'
            '\t\t(at 20 20 90)\n'
            '\t\t(property "Reference" "F_48V")\n\t\t(property "Value" "80A_70VDC_MIDI")\n'
            '\t\t(pad "1" smd rect (at -8 0) (size 4 6) (net "V48_RAW"))\n'
            '\t\t(pad "2" smd rect (at 8 0) (size 4 6) (net "V48_BUS"))\n'
            '\t)\n'
            '\t(footprint "D_SMC" (layer "F.Cu")\n'
            '\t\t(at 20 28 0)\n'
            '\t\t(property "Reference" "D_TVS48")\n\t\t(property "Value" "SMDJ58A")\n'
            '\t\t(pad "1" smd rect (at -3 0) (size 3 4) (net "V48_BUS"))\n'
            '\t\t(pad "2" smd rect (at 3 0) (size 3 4) (net "GND"))\n'
            '\t)\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "overlap.kicad_pcb"
            p.write_text(bad, encoding="utf-8")
            r = aud.audit_rev48_silicon_dfm_integrity(p)
        self.assertFalse(r["checks"]["zero_component_courtyard_overlaps"])
        self.assertTrue(any("F_48V" in e and "D_TVS48" in e for e in r["errors"]["zero_component_courtyard_overlaps"]))


if __name__ == "__main__":
    unittest.main()
