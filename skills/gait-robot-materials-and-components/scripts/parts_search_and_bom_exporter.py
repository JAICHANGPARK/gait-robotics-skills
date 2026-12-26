#!/usr/bin/env python3
"""Parts search URL builder and PCB/Mechanical BOM exporter for Korea & global vendors.

Supports official zero-scraping search URL generation and upload-ready BOM CSV export
for:
  - MISUMI Korea (kr.misumi-ec.com) — hardware, bearings, shafts, fasteners, metals
  - Mouser Korea (mouser.kr) — authorized electronic components with CoC traceability
  - DeviceMart (devicemart.co.kr) — Korea domestic rapid prototyping & modules
  - Eleparts (eleparts.co.kr) — Korea domestic passives, connectors & tools
  - DigiKey Korea (digikey.kr) — secondary authorized electronic backup
  - LCSC / JLCPCB SMT (lcsc.com) — automated PCBA assembly BOM export

Standard library only. Never scrapes distributor sites or bypasses CAPTCHAs.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus


VENDOR_TEMPLATES: dict[str, str] = {
    "misumi_kr": "https://kr.misumi-ec.com/vona2/result/?Keyword={q}",
    "mouser_kr": "https://www.mouser.kr/c/?q={q}",
    "devicemart": "https://www.devicemart.co.kr/goods/search?keyword_log_flag=Y&search_text={q}",
    "eleparts": "https://www.eleparts.co.kr/goods/search?search_text={q}",
    "digikey_kr": "https://www.digikey.kr/ko/products/result?keywords={q}",
    "lcsc": "https://www.lcsc.com/search?q={q}",
}

VENDOR_LABELS: dict[str, str] = {
    "misumi_kr": "MISUMI Korea",
    "mouser_kr": "Mouser Korea",
    "devicemart": "DeviceMart",
    "eleparts": "Eleparts",
    "digikey_kr": "DigiKey Korea",
    "lcsc": "LCSC / JLCPCB",
}


@dataclass(frozen=True)
class PartItem:
    part_id: str
    mpn: str
    manufacturer: str
    domain: str  # "electronic" or "mechanical"
    category: str
    subsystem: str
    package_or_spec: str
    description: str
    designator_prefix: str
    qty_basis: str  # "per_joint", "per_controller", "per_wireless", "per_foot_sensor", "per_psu", "per_tube", "fixed"
    base_qty: int
    primary_vendors: tuple[str, ...]
    kr_proto_vendor: str
    medical_coc_required: bool
    ref_unit_krw: int  # Indicative reference estimate only (verify live pricing)
    search_query: str
    keywords: tuple[str, ...]
    inspection_note: str
    lcsc_part: str = "VERIFY-ON-LCSC"


# 32 curated parts: 20 electronic PCB parts + 12 mechanical hardware parts
CATALOG: tuple[PartItem, ...] = (
    # --- Electronic / PCB Parts (20) ---
    PartItem(
        part_id="EL-MCU-01",
        mpn="STM32G474RET6",
        manufacturer="STMicroelectronics",
        domain="electronic",
        category="MCU",
        subsystem="FOC Joint Controller",
        package_or_spec="LQFP-64",
        description="170 MHz Cortex-M4F MCU with HRTIM & dual op-amp for dual-shunt FOC",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=11500,
        search_query="STM32G474RET6",
        keywords=("stm32", "g474", "mcu", "foc", "cortex", "controller", "ic"),
        inspection_note="Verify ST lot/date-code CoC and silicon revision",
    ),
    PartItem(
        part_id="EL-DRV-01",
        mpn="DRV8353RSRGZR",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="Gate Driver",
        subsystem="FOC Motor Driver",
        package_or_spec="VQFN-48 (7x7 mm)",
        description="100 V 3-phase smart gate driver with integrated buck & 3x CSA",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=13800,
        search_query="DRV8353RSRGZR",
        keywords=("drv8353", "gate", "driver", "bldc", "motor", "100v", "ti"),
        inspection_note="Verify authorized TI CoC & ESD dry-pack MSL status",
    ),
    PartItem(
        part_id="EL-FET-01",
        mpn="IPT015N10N5",
        manufacturer="Infineon",
        domain="electronic",
        category="Power MOSFET",
        subsystem="48 V 3-Phase Inverter",
        package_or_spec="PG-HSOF-8 (TOLL)",
        description="100 V 1.5 mOhm OptiMOS 5 power MOSFET for high-current hip/knee joints",
        designator_prefix="Q",
        qty_basis="per_joint",
        base_qty=6,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=6800,
        search_query="IPT015N10N5",
        keywords=("mosfet", "optimos", "100v", "infineon", "inverter", "power", "toll"),
        inspection_note="Verify hot Rds(on) bin & authorized Infineon lot cert",
    ),
    PartItem(
        part_id="EL-FET-02",
        mpn="EPC2302",
        manufacturer="EPC",
        domain="electronic",
        category="eGaN FET",
        subsystem="Compact Annular Inverter",
        package_or_spec="QFN-11 (3x5 mm)",
        description="100 V 1.8 mOhm eGaN FET (Qrr=0) for ultra-low-mass distal ankle drives",
        designator_prefix="Q",
        qty_basis="per_controller",
        base_qty=6,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=False,
        ref_unit_krw=8900,
        search_query="EPC2302",
        keywords=("gan", "egan", "epc2302", "fet", "100v", "lightweight", "ankle"),
        inspection_note="Optional lightweight upgrade; requires strict 5 V gate clamp",
    ),
    PartItem(
        part_id="EL-CSA-01",
        mpn="INA240A2DR",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="Current Sense Amp",
        subsystem="FOC Phase Current",
        package_or_spec="SOIC-8",
        description="80 V enhanced PWM-rejection current-sense amplifier (50 V/V gain)",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=3,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=4200,
        search_query="INA240A2DR",
        keywords=("ina240", "current", "sense", "csa", "pwm", "shunt", "ti"),
        inspection_note="Mandatory safety-loop current feedback CoC",
    ),
    PartItem(
        part_id="EL-SHUNT-01",
        mpn="WSLP2512R0020FEA",
        manufacturer="Vishay",
        domain="electronic",
        category="Shunt Resistor",
        subsystem="FOC Phase Current",
        package_or_spec="2512 (3 W)",
        description="2 mOhm 1% 3 W low-TCR metal-strip current sense resistor",
        designator_prefix="R",
        qty_basis="per_joint",
        base_qty=3,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=1100,
        search_query="WSLP2512R0020FEA",
        keywords=("shunt", "resistor", "2mohm", "2512", "vishay", "current"),
        inspection_note="Use Kelvin 4-wire PCB pads; check TCR <= 75 ppm/C",
    ),
    PartItem(
        part_id="EL-ENC-01",
        mpn="MA732GQ-Z",
        manufacturer="Monolithic Power Systems",
        domain="electronic",
        category="Magnetic Encoder",
        subsystem="Joint Angle Feedback",
        package_or_spec="QFN-16 (3x3 mm)",
        description="14-bit contactless magnetic rotary encoder with SPI & ABZ",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=6400,
        search_query="MA732GQ-Z",
        keywords=("encoder", "ma732", "magnetic", "angle", "spi", "mps"),
        inspection_note="Verify diametric magnet airgap 0.5-2.0 mm on assembly",
    ),
    PartItem(
        part_id="EL-ENC-02",
        mpn="AS5047P-ATSM",
        manufacturer="ams OSRAM",
        domain="electronic",
        category="Magnetic Encoder",
        subsystem="Joint Angle Feedback (Optional Alt)",
        package_or_spec="TSSOP-14",
        description="14-bit Hall+DAEC magnetic rotary encoder (SPI/ABI/UVW, up to 28,000 RPM)",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=7200,
        search_query="AS5047P-ATSM",
        keywords=("encoder", "as5047p", "as5047", "magnetic", "daec", "spi", "ams"),
        inspection_note="Use diametric magnet (0.5-3.0 mm airgap) and non-ferromagnetic holder",
    ),
    PartItem(
        part_id="EL-ENC-03",
        mpn="MT6835GT-STD",
        manufacturer="MagnTek",
        domain="electronic",
        category="Magnetic Encoder",
        subsystem="Joint Angle Feedback (Optional Alt)",
        package_or_spec="TSSOP-16",
        description="21-bit TMR ultra-low-noise magnetic rotary encoder (SPI/ABI/UVW/SSI)",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=False,
        ref_unit_krw=8500,
        search_query="MT6835GT-STD",
        keywords=("encoder", "mt6835", "tmr", "magnetic", "21-bit", "spi", "magntek"),
        inspection_note="Confirm TMR diametric magnet alignment within +-0.5 mm eccentricity",
    ),
    PartItem(
        part_id="EL-ENC-04",
        mpn="TLE5012BE1000XUMA1",
        manufacturer="Infineon Technologies",
        domain="electronic",
        category="Magnetic Encoder",
        subsystem="Joint Angle Feedback (Optional Alt)",
        package_or_spec="PG-DSO-8",
        description="15-bit AEC-Q100 iGMR angle sensor with built-in SIL diagnostics",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=6800,
        search_query="TLE5012BE1000XUMA1",
        keywords=("encoder", "tle5012b", "tle5012", "igmr", "aec-q100", "infineon", "spi"),
        inspection_note="Verify AEC-Q100 lot CoC and 0.5-2.5 mm diametric airgap",
    ),
    PartItem(
        part_id="EL-ENC-05",
        mpn="RM44SI0013B",
        manufacturer="RLS (Renishaw)",
        domain="electronic",
        category="Magnetic Encoder",
        subsystem="Joint Angle Feedback (Optional Alt)",
        package_or_spec="Ø44 mm IP68 Module",
        description="Heavy-duty metal-housed 13-bit magnetic rotary encoder (SSI/UVW/ABI)",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=165000,
        search_query="RM44SI0013B",
        keywords=("encoder", "rm44", "rls", "renishaw", "ip68", "ssi", "uvw", "magnetic"),
        inspection_note="RLS RM44 encoder module (not RJ45 Ethernet connector); non-magnetic shaft mount",
    ),
    PartItem(
        part_id="EL-ENC-06",
        mpn="MB053DCC18BENT00",
        manufacturer="RLS (Renishaw)",
        domain="electronic",
        category="Off-Axis Encoder",
        subsystem="Hollow-Shaft Output Angle (Optional Alt)",
        package_or_spec="Ø53 mm Off-Axis Ring",
        description="AksIM-2 18-20-bit hollow-shaft absolute magnetic ring encoder (BiSS-C/SSI)",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=285000,
        search_query="MB053DCC18BENT00",
        keywords=("encoder", "aksim-2", "aksim2", "off-axis", "hollow-shaft", "biss-c", "rls"),
        inspection_note="Route differential BiSS-C away from 48 V PWM; verify 0.3-1.0 mm ride height",
    ),
    PartItem(
        part_id="EL-ENC-07",
        mpn="iC-MU150",
        manufacturer="iC-Haus",
        domain="electronic",
        category="Off-Axis Encoder",
        subsystem="Hollow-Shaft Output Angle (Optional Alt)",
        package_or_spec="DFN16 (4x4 mm)",
        description="18-bit OEM off-axis magnetic encoder IC for custom hollow-shaft joint PCBs",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=18500,
        search_query="iC-MU150",
        keywords=("encoder", "ic-mu", "ic-mu150", "ic-haus", "off-axis", "biss-c", "magnetic"),
        inspection_note="Pair with matched nonius pole ring; shield against motor stray flux",
    ),
    PartItem(
        part_id="EL-ENC-08",
        mpn="INC-4-75-211001-SSI",
        manufacturer="Celera Motion",
        domain="electronic",
        category="Inductive Encoder",
        subsystem="Hollow-Shaft Output Angle (Optional Alt)",
        package_or_spec="Ø75 mm Inductive Ring",
        description="IncOder 21-bit hollow-shaft inductive encoder (immune to stray magnetic fields)",
        designator_prefix="U",
        qty_basis="optional_alt",
        base_qty=0,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=420000,
        search_query="INC-4-75-211001-SSI",
        keywords=("encoder", "incoder", "celera", "inductive", "hollow-shaft", "biss-c", "ssi"),
        inspection_note="Check axial gap 0.3-1.2 mm; immune to high-current BLDC stray magnetic fields",
    ),
    PartItem(
        part_id="EL-IMU-01",
        mpn="BMI088",
        manufacturer="Bosch Sensortec",
        domain="electronic",
        category="IMU Sensor",
        subsystem="Trunk & Limb Attitude",
        package_or_spec="LGA-16 (3x4.5 mm)",
        description="Low-noise vibration-robust 6-axis industrial IMU (accel + gyro)",
        designator_prefix="U",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=7200,
        search_query="BMI088",
        keywords=("imu", "bmi088", "gyro", "accel", "bosch", "balance", "sensor"),
        inspection_note="Dual-redundant trunk orientation check for fall safety",
    ),
    PartItem(
        part_id="EL-FSR-01",
        mpn="FSR402",
        manufacturer="Interlink Electronics",
        domain="electronic",
        category="Foot Pressure Sensor",
        subsystem="Heel/Toe Contact Fusion",
        package_or_spec="12.7 mm round film",
        description="Force-sensing resistor for insole ground-contact phase detection",
        designator_prefix="S",
        qty_basis="per_foot_sensor",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "devicemart"),
        kr_proto_vendor="devicemart",
        medical_coc_required=False,
        ref_unit_krw=9500,
        search_query="FSR402",
        keywords=("fsr", "fsr402", "foot", "pressure", "force", "insole", "sensor"),
        inspection_note="Pair with silicone load-distribution puck; calibrate per user",
    ),
    PartItem(
        part_id="EL-WLS-01",
        mpn="nRF5340-QKAA-R",
        manufacturer="Nordic Semiconductor",
        domain="electronic",
        category="BLE Wireless SoC",
        subsystem="Mobile App Control (Medical)",
        package_or_spec="aQFN-94 (7x7 mm)",
        description="Dual-core BLE 5.3/5.4 medical-grade SoC with PSA isolation",
        designator_prefix="U",
        qty_basis="per_wireless",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=9800,
        search_query="nRF5340-QKAA-R",
        keywords=("nrf5340", "ble", "bluetooth", "wireless", "nordic", "soc", "app"),
        inspection_note="50 Ohm RF match + KC/FCC modular certification check",
    ),
    PartItem(
        part_id="EL-WLS-02",
        mpn="ESP32-S3-DevKitC-1",
        manufacturer="Espressif Systems",
        domain="electronic",
        category="BLE/Wi-Fi Dev Kit",
        subsystem="Rapid Prototyping Wireless",
        package_or_spec="DevKit Module",
        description="BLE 5.0 + Wi-Fi prototyping board for bench UI & telemetry",
        designator_prefix="MOD",
        qty_basis="per_wireless",
        base_qty=1,
        primary_vendors=("mouser_kr", "devicemart", "eleparts"),
        kr_proto_vendor="devicemart",
        medical_coc_required=False,
        ref_unit_krw=16500,
        search_query="ESP32-S3-DevKitC-1",
        keywords=("esp32", "esp32-s3", "wifi", "ble", "devkit", "prototype", "wireless"),
        inspection_note="Bench/prototype only; migrate to certified module for clinical",
    ),
    PartItem(
        part_id="EL-CAN-01",
        mpn="ISO1044BDR",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="Isolated CAN-FD",
        subsystem="Safety Communication Bus",
        package_or_spec="SOIC-8",
        description="5000 Vrms reinforced isolated 5 Mbps CAN-FD transceiver",
        designator_prefix="U",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=5900,
        search_query="ISO1044BDR",
        keywords=("can", "can-fd", "iso1044", "isolated", "transceiver", "ti"),
        inspection_note="Maintain >= 8 mm creepage across isolation moat",
    ),
    PartItem(
        part_id="EL-CAN-02",
        mpn="TJA1051T/3",
        manufacturer="NXP",
        domain="electronic",
        category="CAN-FD Transceiver",
        subsystem="Joint Local Bus",
        package_or_spec="SO-8",
        description="High-speed CAN-FD transceiver with 3.3 V VIO logic interface",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=1900,
        search_query="TJA1051T/3",
        keywords=("can", "tja1051", "nxp", "transceiver", "bus"),
        inspection_note="Add 120 Ohm split termination only at bus ends",
    ),
    PartItem(
        part_id="EL-PWR-01",
        mpn="LM5164DDAR",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="HV Buck Converter",
        subsystem="48 V to 12 V Aux Rail",
        package_or_spec="SO PowerPAD-8",
        description="100 V wide-Vin synchronous buck regulator (1 A)",
        designator_prefix="U",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=3600,
        search_query="LM5164DDAR",
        keywords=("buck", "lm5164", "100v", "48v", "regulator", "power", "ti"),
        inspection_note="Thermal pad vias to GND plane; verify 100 V Vin margin",
    ),
    PartItem(
        part_id="EL-PWR-02",
        mpn="TPS563201DDCR",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="3A Buck Converter",
        subsystem="12 V to 3.3 V Logic Rail",
        package_or_spec="SOT-23-6",
        description="4.5-17 V input, 3 A synchronous buck regulator for MCU/BLE rail",
        designator_prefix="U",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=False,
        ref_unit_krw=1350,
        search_query="TPS563201DDCR",
        keywords=("tps563201", "buck", "3a", "3.3v", "regulator", "ti"),
        inspection_note="Short SW node loop; place Cin/Cout < 2 mm from pins",
    ),
    PartItem(
        part_id="EL-PWR-03",
        mpn="TPS7A4701RGWT",
        manufacturer="Texas Instruments",
        domain="electronic",
        category="Low-Noise LDO",
        subsystem="5 V Analog Sensor Rail",
        package_or_spec="VQFN-20 (5x5 mm)",
        description="36 V, 1 A ultra-low-noise (4 uVrms) LDO for IMU & ADC rails",
        designator_prefix="U",
        qty_basis="per_controller",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="eleparts",
        medical_coc_required=False,
        ref_unit_krw=7100,
        search_query="TPS7A4701RGWT",
        keywords=("ldo", "tps7a47", "5v", "low-noise", "analog", "sensor", "ti"),
        inspection_note="Dedicated AGND return tied at single star point NT1",
    ),
    PartItem(
        part_id="EL-PSU-01",
        mpn="RPS-300-48",
        manufacturer="Mean Well",
        domain="electronic",
        category="Medical AC/DC PSU",
        subsystem="220/110 VAC Bench & Charger",
        package_or_spec="Open-Frame 5x3 in (300 W)",
        description="48 V 300 W medical-grade AC/DC PSU (IEC 60601-1 2xMOPP, <100 uA)",
        designator_prefix="PS",
        qty_basis="per_psu",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=135000,
        search_query="RPS-300-48 Mean Well",
        keywords=("psu", "mean well", "rps-300", "48v", "220v", "110v", "2xmopp", "medical", "acdc"),
        inspection_note="Mandatory IEC 60601-1 CB cert + leakage current hi-pot check",
    ),
    PartItem(
        part_id="EL-TVS-01",
        mpn="SMBJ58A",
        manufacturer="Littelfuse",
        domain="electronic",
        category="TVS Protection Diode",
        subsystem="48 V Regen Bus Clamp",
        package_or_spec="DO-214AA (SMB)",
        description="58 V standoff 600 W TVS diode clamping inductive/regen spikes",
        designator_prefix="D",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=True,
        ref_unit_krw=650,
        search_query="SMBJ58A",
        keywords=("tvs", "smbj58a", "diode", "clamp", "esd", "protection", "48v"),
        inspection_note="Place directly at 48 V DC-link entry pad",
    ),
    PartItem(
        part_id="EL-CAP-01",
        mpn="GRM32ER72A225KA35L",
        manufacturer="Murata",
        domain="electronic",
        category="MLCC Capacitor",
        subsystem="48 V DC-Link Decoupling",
        package_or_spec="1210 (100 V X7R)",
        description="2.2 uF 100 V X7R ceramic capacitor (>2x voltage derating at 48 V)",
        designator_prefix="C",
        qty_basis="per_joint",
        base_qty=8,
        primary_vendors=("mouser_kr", "digikey_kr", "lcsc"),
        kr_proto_vendor="eleparts",
        medical_coc_required=False,
        ref_unit_krw=420,
        search_query="GRM32ER72A225KA35L",
        keywords=("mlcc", "capacitor", "murata", "100v", "x7r", "1210", "decoupling"),
        inspection_note="Check DC-bias capacitance loss curve at 48 V",
    ),
    PartItem(
        part_id="EL-CON-01",
        mpn="XT90S-F",
        manufacturer="Amass",
        domain="electronic",
        category="Power Connector",
        subsystem="Battery Main Input",
        package_or_spec="Anti-Spark 90 A Peak",
        description="Genuine Amass anti-spark XT90S female high-current battery plug",
        designator_prefix="J",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("devicemart", "eleparts", "mouser_kr"),
        kr_proto_vendor="devicemart",
        medical_coc_required=True,
        ref_unit_krw=5500,
        search_query="XT90S Amass",
        keywords=("xt90", "xt90s", "connector", "battery", "anti-spark", "amass", "power"),
        inspection_note="Reject counterfeit plugs; verify pull-force & crimp heat-shrink",
    ),
    # --- Mechanical / Hardware Parts for MISUMI Korea (12) ---
    PartItem(
        part_id="ME-BRG-01",
        mpn="RB6013UUCC0",
        manufacturer="THK",
        domain="mechanical",
        category="Crossed-Roller Bearing",
        subsystem="Hip & Knee Joint",
        package_or_spec="ID 65 / OD 90 / W 13 mm",
        description="High moment-rigidity crossed-roller bearing (sealed, zero preload play)",
        designator_prefix="BRG",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=168000,
        search_query="RB6013UU",
        keywords=("bearing", "thk", "rb6013", "crossed-roller", "hip", "knee", "misumi"),
        inspection_note="Inspect radial/axial play and h6/H7 housing fit before press",
    ),
    PartItem(
        part_id="ME-BRG-02",
        mpn="RU66UUCC0",
        manufacturer="THK",
        domain="mechanical",
        category="Mounting-Hole Bearing",
        subsystem="Compact Joint Hub",
        package_or_spec="ID 35 / OD 95 / W 15 mm",
        description="Bolt-on inner/outer ring crossed-roller bearing (no housing clamp needed)",
        designator_prefix="BRG",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=195000,
        search_query="RU66UU",
        keywords=("bearing", "thk", "ru66", "crossed-roller", "mounting-hole", "misumi"),
        inspection_note="Cross-pattern torque sequence with Grade 12.9 M4/M5 bolts",
    ),
    PartItem(
        part_id="ME-BRG-03",
        mpn="6806-2RS",
        manufacturer="MISUMI / NSK / SKF",
        domain="mechanical",
        category="Thin-Section Ball Bearing",
        subsystem="Hollow-Shaft Rotor Support",
        package_or_spec="ID 30 / OD 42 / W 7 mm",
        description="Lightweight rubber-sealed deep-groove thin-section ball bearing",
        designator_prefix="BRG",
        qty_basis="per_joint",
        base_qty=2,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=False,
        ref_unit_krw=14500,
        search_query="6806-2RS",
        keywords=("bearing", "6806", "thin-section", "ball", "hollow", "shaft", "misumi"),
        inspection_note="Check axial preload spring washer and seal drag torque",
    ),
    PartItem(
        part_id="ME-BRG-04",
        mpn="6808-2RS",
        manufacturer="MISUMI / NSK / SKF",
        domain="mechanical",
        category="Thin-Section Ball Bearing",
        subsystem="Large-Bore Hip Output",
        package_or_spec="ID 40 / OD 52 / W 7 mm",
        description="Sealed thin-section ball bearing for large hollow cable pass-through",
        designator_prefix="BRG",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=False,
        ref_unit_krw=18500,
        search_query="6808-2RS",
        keywords=("bearing", "6808", "thin-section", "ball", "large-bore", "misumi"),
        inspection_note="Verify concentricity <= 0.02 mm with stator bore",
    ),
    PartItem(
        part_id="ME-SHF-01",
        mpn="SSFH-D20-L120",
        manufacturer="MISUMI Configurable",
        domain="mechanical",
        category="Precision Hollow Shaft",
        subsystem="Actuator Through-Bore Axis",
        package_or_spec="OD 20 mm h6 / Bore 12 mm / SUS440C",
        description="Configurable hardened hollow shaft for internal cable routing",
        designator_prefix="SHF",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=42000,
        search_query="hollow shaft h6",
        keywords=("shaft", "hollow", "h6", "sus440c", "precision", "misumi", "axis"),
        inspection_note="Micrometer check OD h6 tolerance + EN 10204 3.1 cert",
    ),
    PartItem(
        part_id="ME-FST-01",
        mpn="ISO4762-M6x25-12.9",
        manufacturer="MISUMI / Unbrako",
        domain="mechanical",
        category="High-Tensile Bolt",
        subsystem="Structural Joint Clamping",
        package_or_spec="M6 x 25 mm Class 12.9",
        description="High-fatigue alloy steel socket head cap screw (1220 MPa tensile)",
        designator_prefix="HW",
        qty_basis="per_joint",
        base_qty=8,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=450,
        search_query="M6x25 12.9 socket bolt",
        keywords=("bolt", "m6", "12.9", "iso4762", "screw", "fastener", "misumi"),
        inspection_note="Torque to 14.5 N·m (dry) + Loctite 243 + witness paint mark",
    ),
    PartItem(
        part_id="ME-FST-02",
        mpn="ISO4762-M4x12-12.9",
        manufacturer="MISUMI",
        domain="mechanical",
        category="Housing Bolt",
        subsystem="PCB Cover & Encoder Mount",
        package_or_spec="M4 x 12 mm Class 12.9",
        description="Socket head cap screw for joint covers, stator caps & PCB mounts",
        designator_prefix="HW",
        qty_basis="per_joint",
        base_qty=12,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=False,
        ref_unit_krw=220,
        search_query="M4x12 12.9 socket bolt",
        keywords=("bolt", "m4", "12.9", "iso4762", "cover", "pcb", "misumi"),
        inspection_note="Apply medium threadlocker; avoid stripping Al bosses",
    ),
    PartItem(
        part_id="ME-WSH-01",
        mpn="NL6SP",
        manufacturer="Nord-Lock",
        domain="mechanical",
        category="Wedge-Lock Washer",
        subsystem="Vibration Bolt Retention",
        package_or_spec="M6 Pair (Steel/Zinc)",
        description="Wedge-locking washer pair preventing cyclic gait loosening",
        designator_prefix="HW",
        qty_basis="per_joint",
        base_qty=8,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=1600,
        search_query="Nord-Lock M6",
        keywords=("nord-lock", "washer", "m6", "lock", "vibration", "misumi"),
        inspection_note="Verify serrated teeth engage cam-side inward (pair intact)",
    ),
    PartItem(
        part_id="ME-PIN-01",
        mpn="MS-D6-L20-m6",
        manufacturer="MISUMI",
        domain="mechanical",
        category="Dowel Pin",
        subsystem="Shear Load Alignment",
        package_or_spec="OD 6 mm m6 x 20 mm Hardened",
        description="Precision hardened dowel pin absorbing cyclic stair-climb shear",
        designator_prefix="PIN",
        qty_basis="per_joint",
        base_qty=2,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=False,
        ref_unit_krw=1100,
        search_query="dowel pin 6x20 m6",
        keywords=("dowel", "pin", "m6", "shear", "alignment", "misumi"),
        inspection_note="Press into H7 reamed holes prior to torquing M6 bolts",
    ),
    PartItem(
        part_id="ME-MAT-01",
        mpn="CFRP-T700-OD32-ID26",
        manufacturer="MISUMI / Specialty CFRP",
        domain="mechanical",
        category="Carbon Fiber Tube",
        subsystem="Thigh & Shank Structural Link",
        package_or_spec="OD 32 / ID 26 / L 420 mm",
        description="Quasi-isotropic T700 CFRP structural link minimizing distal mass",
        designator_prefix="STR",
        qty_basis="per_tube",
        base_qty=1,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=92000,
        search_query="CFRP carbon tube 32",
        keywords=("cfrp", "carbon", "tube", "t700", "thigh", "shank", "lightweight", "misumi"),
        inspection_note="Insert GFRP barrier ply against aluminum (galvanic safety!)",
    ),
    PartItem(
        part_id="ME-MAT-02",
        mpn="AL7075-T651-T15",
        manufacturer="MISUMI Korea",
        domain="mechanical",
        category="CNC Aluminum Plate",
        subsystem="Joint Housing & Bracket",
        package_or_spec="15 mm Thick A7075-T651",
        description="High-strength aerospace aluminum plate for CNC bearing housings",
        designator_prefix="STR",
        qty_basis="per_controller",
        base_qty=2,
        primary_vendors=("misumi_kr",),
        kr_proto_vendor="misumi_kr",
        medical_coc_required=True,
        ref_unit_krw=54000,
        search_query="A7075 plate 15mm",
        keywords=("al7075", "a7075", "aluminum", "plate", "cnc", "housing", "misumi"),
        inspection_note="Request mill cert; hard-anodize MIL-A-8625 Type III",
    ),
    PartItem(
        part_id="ME-CBL-01",
        mpn="CF9-4C-1.5SQ",
        manufacturer="igus / MISUMI",
        domain="mechanical",
        category="High-Flex Robot Cable",
        subsystem="Through-Bore Joint Harness",
        package_or_spec="4-Core x 1.5 mm2 TPE",
        description="Continuous-flex torsion-rated power/motor cable for joint routing",
        designator_prefix="CBL",
        qty_basis="per_joint",
        base_qty=1,
        primary_vendors=("misumi_kr", "eleparts"),
        kr_proto_vendor="eleparts",
        medical_coc_required=False,
        ref_unit_krw=18500,
        search_query="high flex robot cable 4 core",
        keywords=("cable", "harness", "flex", "igus", "silicone", "wire", "misumi"),
        inspection_note="Confirm bend radius >= 6x OD inside hollow-shaft bore",
    ),
)

PROFILE_CONFIGS: dict[str, dict[str, int]] = {
    "unilateral_ankle_1dof": {
        "joint": 1,
        "controller": 1,
        "wireless": 1,
        "foot_sensor": 2,
        "psu": 1,
        "tube": 1,
    },
    "bilateral_hip_2dof": {
        "joint": 2,
        "controller": 1,
        "wireless": 1,
        "foot_sensor": 2,
        "psu": 1,
        "tube": 2,
    },
    "bilateral_hip_knee_4dof": {
        "joint": 4,
        "controller": 1,
        "wireless": 1,
        "foot_sensor": 4,
        "psu": 1,
        "tube": 4,
    },
    "complete_sci_12dof": {
        "joint": 12,
        "controller": 2,
        "wireless": 1,
        "foot_sensor": 8,
        "psu": 2,
        "tube": 6,
    },
}


def build_vendor_urls(query: str) -> dict[str, str]:
    """Build verified official search URLs for any part number or keyword (no scraping)."""
    encoded = quote_plus(query.strip())
    return {vendor: tpl.format(q=encoded) for vendor, tpl in VENDOR_TEMPLATES.items()}


def search_parts(
    query: str = "",
    domain: str = "all",
    vendor: str = "all",
    medical_only: bool = False,
) -> list[dict[str, Any]]:
    """Search the curated catalog and attach live official vendor search URLs."""
    tokens = [t.lower() for t in query.strip().split() if t.strip()]
    results: list[dict[str, Any]] = []

    for item in CATALOG:
        if domain != "all" and item.domain != domain:
            continue
        if vendor != "all":
            in_primary = vendor in item.primary_vendors
            in_proto = vendor == item.kr_proto_vendor
            if not (in_primary or in_proto):
                continue
        if medical_only and not item.medical_coc_required:
            continue

        if tokens:
            haystack = " ".join(
                [
                    item.part_id,
                    item.mpn,
                    item.manufacturer,
                    item.category,
                    item.subsystem,
                    item.description,
                    " ".join(item.keywords),
                ]
            ).lower()
            if not all(tok in haystack for tok in tokens):
                continue

        entry = asdict(item)
        entry["urls"] = build_vendor_urls(item.search_query)
        results.append(entry)

    return results


def _compute_qty(item: PartItem, cfg: dict[str, int]) -> int:
    basis_map = {
        "per_joint": cfg["joint"],
        "per_controller": cfg["controller"],
        "per_wireless": cfg["wireless"],
        "per_foot_sensor": cfg["foot_sensor"],
        "per_psu": cfg["psu"],
        "per_tube": cfg["tube"],
        "fixed": 1,
        "optional_alt": 0,
    }
    mult = basis_map.get(item.qty_basis, 1)
    return item.base_qty * mult


def build_profile_bom(profile: str = "complete_sci_12dof") -> dict[str, Any]:
    """Compute scaled electronic + mechanical BOM for a gait exoskeleton profile."""
    if profile not in PROFILE_CONFIGS:
        raise ValueError(f"Unknown profile '{profile}'. Valid: {sorted(PROFILE_CONFIGS)}")

    cfg = PROFILE_CONFIGS[profile]
    electronic_items: list[dict[str, Any]] = []
    mechanical_items: list[dict[str, Any]] = []

    el_total_krw = 0
    me_total_krw = 0
    coc_item_count = 0

    for item in CATALOG:
        qty = _compute_qty(item, cfg)
        if qty == 0:
            continue
        subtotal_krw = qty * item.ref_unit_krw
        urls = build_vendor_urls(item.search_query)
        row = {
            **asdict(item),
            "qty": qty,
            "subtotal_krw": subtotal_krw,
            "urls": urls,
        }
        if item.medical_coc_required:
            coc_item_count += 1
        if item.domain == "electronic":
            el_total_krw += subtotal_krw
            electronic_items.append(row)
        else:
            me_total_krw += subtotal_krw
            mechanical_items.append(row)

    return {
        "profile": profile,
        "profile_multipliers": cfg,
        "summary": {
            "electronic_line_items": len(electronic_items),
            "mechanical_line_items": len(mechanical_items),
            "total_line_items": len(electronic_items) + len(mechanical_items),
            "medical_coc_line_items": coc_item_count,
            "electronic_ref_total_krw": el_total_krw,
            "mechanical_ref_total_krw": me_total_krw,
            "grand_ref_total_krw": el_total_krw + me_total_krw,
            "pricing_disclaimer": (
                "Reference KRW estimates for early budgeting only. Confirm live price, "
                "stock, MOQ, and CoC availability directly on official distributor URLs."
            ),
        },
        "electronic_items": electronic_items,
        "mechanical_items": mechanical_items,
    }


def export_sourcing_bom_package(profile: str, out_dir: str | Path) -> dict[str, Any]:
    """Export 6 upload-ready sourcing files (Mouser, KR proto, JLCPCB SMT, MISUMI, JSON, MD)."""
    bom = build_profile_bom(profile)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 1. Mouser Korea CSV
    mouser_path = out / "pcb_bom_mouser_kr.csv"
    with mouser_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "MPN",
                "Manufacturer",
                "Qty",
                "Description",
                "Subsystem",
                "Package",
                "Medical_CoC_Required",
                "Ref_Unit_KRW",
                "Subtotal_KRW",
                "Mouser_KR_URL",
                "DigiKey_KR_URL",
            ]
        )
        for r in bom["electronic_items"]:
            w.writerow(
                [
                    r["mpn"],
                    r["manufacturer"],
                    r["qty"],
                    r["description"],
                    r["subsystem"],
                    r["package_or_spec"],
                    "YES" if r["medical_coc_required"] else "NO",
                    r["ref_unit_krw"],
                    r["subtotal_krw"],
                    r["urls"]["mouser_kr"],
                    r["urls"]["digikey_kr"],
                ]
            )

    # 2. Korea Domestic Prototype CSV (DeviceMart & Eleparts)
    kr_proto_path = out / "pcb_bom_kr_devicemart_eleparts.csv"
    with kr_proto_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "MPN",
                "Category",
                "Qty",
                "Description",
                "Primary_KR_Vendor",
                "Ref_Unit_KRW",
                "Subtotal_KRW",
                "DeviceMart_URL",
                "Eleparts_URL",
                "CoC_Note",
            ]
        )
        for r in bom["electronic_items"]:
            w.writerow(
                [
                    r["mpn"],
                    r["category"],
                    r["qty"],
                    r["description"],
                    VENDOR_LABELS.get(r["kr_proto_vendor"], r["kr_proto_vendor"]),
                    r["ref_unit_krw"],
                    r["subtotal_krw"],
                    r["urls"]["devicemart"],
                    r["urls"]["eleparts"],
                    "Authorized CoC required for clinical" if r["medical_coc_required"] else "Proto OK",
                ]
            )

    # 3. JLCPCB / LCSC SMT Assembly CSV
    jlcpcb_path = out / "pcb_bom_jlcpcb_smt.csv"
    with jlcpcb_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Comment",
                "Designator",
                "Footprint",
                "LCSC Part #",
                "Qty",
                "MPN",
                "LCSC_Search_URL",
            ]
        )
        for r in bom["electronic_items"]:
            prefix = r["designator_prefix"]
            designators = ",".join(f"{prefix}{i}" for i in range(1, r["qty"] + 1))
            w.writerow(
                [
                    r["mpn"],
                    designators,
                    r["package_or_spec"],
                    r["lcsc_part"],
                    r["qty"],
                    r["mpn"],
                    r["urls"]["lcsc"],
                ]
            )

    # 4. MISUMI Korea Mechanical Hardware CSV
    misumi_path = out / "mechanical_bom_misumi_kr.csv"
    with misumi_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Part_ID",
                "MPN_or_Spec",
                "Category",
                "Qty",
                "Material_or_Grade",
                "Description",
                "Medical_CoC_Required",
                "Ref_Unit_KRW",
                "Subtotal_KRW",
                "MISUMI_KR_URL",
                "Inspection_Note",
            ]
        )
        for r in bom["mechanical_items"]:
            w.writerow(
                [
                    r["part_id"],
                    r["mpn"],
                    r["category"],
                    r["qty"],
                    r["package_or_spec"],
                    r["description"],
                    "YES" if r["medical_coc_required"] else "NO",
                    r["ref_unit_krw"],
                    r["subtotal_krw"],
                    r["urls"]["misumi_kr"],
                    r["inspection_note"],
                ]
            )

    # 5. Master JSON report
    json_path = out / "master_sourcing_report.json"
    json_path.write_text(json.dumps(bom, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 6. Human-readable order guide Markdown
    guide_path = out / "SOURCING_ORDER_GUIDE.md"
    s = bom["summary"]
    cfg = bom["profile_multipliers"]
    lines = [
        f"# Sourcing Order Guide — `{profile}`",
        "",
        "> **Reference Notice:** Indicative KRW budget estimates only. Always confirm live pricing, stock, MOQ, and Certificate of Conformance (CoC) on official vendor pages before ordering.",
        "",
        "## Profile Multipliers",
        "",
        "| Axis | Count |",
        "| :--- | ---: |",
    ]
    for k, v in cfg.items():
        lines.append(f"| `{k}` | {v} |")

    lines.extend(
        [
            "",
            "## Summary Budget (Reference KRW)",
            "",
            "| Category | Line Items | Ref. Subtotal (KRW) | Primary Vendor Split |",
            "| :--- | ---: | ---: | :--- |",
            f"| PCB / Electronics | {s['electronic_line_items']} | {s['electronic_ref_total_krw']:,} | Mouser KR (clinical CoC) / DeviceMart & Eleparts (proto) / LCSC SMT |",
            f"| Mechanical / Hardware | {s['mechanical_line_items']} | {s['mechanical_ref_total_krw']:,} | MISUMI Korea (`kr.misumi-ec.com`) |",
            f"| **Total** | **{s['total_line_items']}** | **{s['grand_ref_total_krw']:,}** | **{s['medical_coc_line_items']} CoC-flagged critical lines** |",
            "",
            "## Exported Files",
            "",
            "- `pcb_bom_mouser_kr.csv` — Direct upload to Mouser Korea BOM Tool",
            "- `pcb_bom_kr_devicemart_eleparts.csv` — Korea domestic rapid prototype ordering",
            "- `pcb_bom_jlcpcb_smt.csv` — JLCPCB / LCSC SMT assembly CSV (verify `LCSC Part #` via search URL)",
            "- `mechanical_bom_misumi_kr.csv` — MISUMI Korea bearings, shafts, CFRP/Al7075, Class 12.9 fasteners",
            "- `master_sourcing_report.json` — Complete machine-readable sourcing dataset",
            "",
            "## Mandatory Medical/Clinical Gate (`ISO 13485` / `MFDS` / `FDA` / `EU MDR`)",
            "",
            "- Order every `Medical_CoC_Required = YES` line from an **authorized distributor** (Mouser KR, DigiKey KR, MISUMI Korea) with **lot/date-code CoC** or **EN 10204 3.1 mill certificate**.",
            "- Do **not** use unverified counterfeit `XT90` plugs or consumer dev kits (`ESP32-S3-DevKitC-1`) inside patient-worn clinical builds.",
        ]
    )
    guide_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    files = [
        str(mouser_path),
        str(kr_proto_path),
        str(jlcpcb_path),
        str(misumi_path),
        str(json_path),
        str(guide_path),
    ]
    return {"profile": profile, "out_dir": str(out), "files": files, "summary": s}


def _print_search_results(results: list[dict[str, Any]], as_json: bool) -> None:
    if as_json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return
    if not results:
        print("No curated catalog match. Use --lookup-urls <query> to generate official vendor search URLs.")
        return
    print(f"Found {len(results)} part(s):")
    for r in results:
        coc = "CoC-REQ" if r["medical_coc_required"] else "PROTO"
        print(
            f"  [{r['part_id']}] {r['mpn']} ({r['domain']}/{r['category']}, {coc}) "
            f"— ref ~{r['ref_unit_krw']:,} KRW"
        )
        print(f"      {r['description']}")
        if r["domain"] == "mechanical":
            print(f"      MISUMI KR:  {r['urls']['misumi_kr']}")
        else:
            print(f"      Mouser KR:  {r['urls']['mouser_kr']}")
            print(f"      DeviceMart: {r['urls']['devicemart']}")
            print(f"      Eleparts:   {r['urls']['eleparts']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="MISUMI Korea, Mouser KR, DeviceMart & Eleparts parts search + PCB/HW BOM exporter"
    )
    parser.add_argument("--demo", action="store_true", help="Run built-in demo search and BOM summary")
    parser.add_argument("--search", type=str, default=None, help="Search curated parts by keyword/MPN")
    parser.add_argument(
        "--domain",
        choices=("all", "electronic", "mechanical"),
        default="all",
        help="Filter by part domain",
    )
    parser.add_argument(
        "--vendor",
        choices=("all", *VENDOR_TEMPLATES.keys()),
        default="all",
        help="Filter by vendor",
    )
    parser.add_argument("--medical-only", action="store_true", help="Show only CoC-required clinical parts")
    parser.add_argument(
        "--lookup-urls",
        type=str,
        default=None,
        help="Generate official vendor search URLs for any arbitrary part number/query",
    )
    parser.add_argument("--export-bom", action="store_true", help="Export 6-file PCB + mechanical BOM package")
    parser.add_argument(
        "--profile",
        choices=tuple(PROFILE_CONFIGS.keys()),
        default="complete_sci_12dof",
        help="Exoskeleton profile for BOM scaling",
    )
    parser.add_argument("--out-dir", type=str, default="./sourcing_bom_out", help="Output directory for --export-bom")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    if args.lookup_urls is not None:
        urls = build_vendor_urls(args.lookup_urls)
        if args.json:
            print(json.dumps({"query": args.lookup_urls, "urls": urls}, indent=2, ensure_ascii=False))
        else:
            print(f"Official search URLs for '{args.lookup_urls}':")
            for k, u in urls.items():
                print(f"  {VENDOR_LABELS[k]:15s}: {u}")
        return 0

    if args.export_bom:
        res = export_sourcing_bom_package(args.profile, args.out_dir)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            s = res["summary"]
            print(f"Exported {len(res['files'])} files for profile '{args.profile}' -> {res['out_dir']}")
            print(
                f"  Electronic: {s['electronic_line_items']} lines (~{s['electronic_ref_total_krw']:,} KRW) | "
                f"Mechanical: {s['mechanical_line_items']} lines (~{s['mechanical_ref_total_krw']:,} KRW) | "
                f"Total: ~{s['grand_ref_total_krw']:,} KRW ({s['medical_coc_line_items']} CoC-required)"
            )
            for fp in res["files"]:
                print(f"  - {fp}")
        return 0

    if args.search is not None or args.domain != "all" or args.vendor != "all" or args.medical_only:
        res = search_parts(
            query=args.search or "",
            domain=args.domain,
            vendor=args.vendor,
            medical_only=args.medical_only,
        )
        _print_search_results(res, args.json)
        return 0

    # Default / --demo summary
    bom = build_profile_bom(args.profile)
    s = bom["summary"]
    payload = {
        "catalog_size": len(CATALOG),
        "vendors": VENDOR_LABELS,
        "demo_profile": args.profile,
        "summary": s,
        "sample_lookup_stm32": build_vendor_urls("STM32G474RET6"),
        "sample_lookup_bearing": build_vendor_urls("RB6013UU"),
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"=== Gait Robot Korea/Global Sourcing Catalog ({len(CATALOG)} parts) ===")
        print("Vendors:", ", ".join(VENDOR_LABELS.values()))
        print(
            f"Demo Profile '{args.profile}': "
            f"{s['electronic_line_items']} PCB lines (~{s['electronic_ref_total_krw']:,} KRW) + "
            f"{s['mechanical_line_items']} MISUMI HW lines (~{s['mechanical_ref_total_krw']:,} KRW) = "
            f"~{s['grand_ref_total_krw']:,} KRW ({s['medical_coc_line_items']} CoC-required lines)"
        )
        print(f"  Sample Mouser KR : {payload['sample_lookup_stm32']['mouser_kr']}")
        print(f"  Sample DeviceMart: {payload['sample_lookup_stm32']['devicemart']}")
        print(f"  Sample Eleparts  : {payload['sample_lookup_stm32']['eleparts']}")
        print(f"  Sample MISUMI KR : {payload['sample_lookup_bearing']['misumi_kr']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
