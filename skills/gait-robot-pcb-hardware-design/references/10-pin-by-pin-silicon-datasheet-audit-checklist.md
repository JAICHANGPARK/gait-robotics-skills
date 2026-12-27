# 10. Pin-by-Pin Silicon Datasheet Audit & Modular Zoning Checklist (`Rev 4.5`)

> **Research & Prototyping Disclaimer:** This checklist enforces electrical, schematic, MCU-debugger, noise-suppression, and physical-port completeness for research and prototype wearable gait-robot PCBs. It does **not** replace formal **IEC 60601-1 / IEC 60601-1-2 / IEC 80601-2-78** (or **ISO 13482**) accredited lab certification prior to human clinical trials.

---

## 0. Mandatory Web-Search-First Official Datasheet Verification Protocol

**NEVER rely on memory** for pinouts, bias resistor tolerances, `VCAP` capacitance, boot/SWD strapping, or reduced-cell wiring rules. Before editing any schematic/PCB or signing off a board:

1. Search and verify the **exact official vendor datasheet & hardware-getting-started AppNote** via live web search:
   - STMicroelectronics: **`DS12110` / `AN4938`** (`STM32H743`), **`DS12288` / `AN5093`** (`STM32G474`), **`DS12589`** (`STM32G431`), **`DS12992`** (`STM32G031`)
   - Microchip: **`DS00001909`** (`LAN9252` EtherCAT slave + SII EEPROM + `12.1 kΩ` `R_BIAS`)
   - Texas Instruments: **`DRV8353RS`**, **`DRV8316CR`**, **`SLUSDE9`** (`BQ76942`), **`BQ76952`**, **`BQ25756`**, **`BQ34Z100-R2`**, **`LM5164`**, **`TPS54331`**, **`TCAN1044V`**, **`ADS1256`**
2. Record exact verified pin numbers, passive values, and tolerances directly in code comments and automated gates inside `pcb_passive_protection_auditor.py`.
3. Re-run `kicad10_schematic_generator.py` (`15-zone` modular schematic), `kicad-cli pcb drc --severity-all` (`0/0`), `kicad-cli sch erc --severity-error` (`0`), and `verify_all_skills_reliability.py`.

---

## 1. Why `DRC 0 / ERC 0` Alone Is Never Enough

Passing KiCad `pcb drc --severity-all` (`0 errors, 0 unconnected`) and `sch erc` (`0 errors`) **only proves that the nets you actually drew are routed cleanly without shorts or unrouted airwires.** It does **not** detect:

1. **Omitted mandatory IC subsystems** (e.g., an EtherCAT slave IC wired without its SII boot EEPROM, or a smart gate driver missing its phase-node `SHx` / low-side `SLx` / current-sense `SOx` feedback).
2. **Wrong MCU peripheral families** (e.g., assigning `STM32G031` — which has **no FDCAN peripheral** — to a CAN-FD board).
3. **Missing clock-accuracy requirements** (e.g., running `ISO 11898-1` 5 Mbps CAN-FD on internal `±1%` HSI instead of an external `±20–50 ppm` HSE crystal).
4. **Dangling high-power rails** (e.g., a `58.4 V` charge-dock rail left on a single pad without fuse, TVS, or outward output connector).
5. **Reduced-cell BMS pin-strapping mistakes** (e.g., connecting a `6S` pack straight to `VC1..VC6` on a `10S` `BQ76942` IC instead of placing the top cell on `VC10–VC9`).
6. **Missing real-world physical ports** (e.g., routing `PH_A/B/C` internally without an outward `J_PHASE_UVW` motor terminal, `J_BRAKE` coil connector, or `J_ENC_EXT` shaft-encoder port).

---

## 2. Ten Verified Silicon, Debugger, Noise & Zoning Failure Classes (`Rev 4.5` Production Audit)

All ten failure classes below were discovered through live datasheet web-search & production audits across the 7 PCBs (`PelvicHub-8L`, `JointRing-6L`, `FootGRF-4L`, `Exo-BMS-Charger-4L`, `GaitLite-4L`, `GaitLite-BMS-6S-4L`, `CrutchUI-2L`) and are permanently guarded by `scripts/pcb_passive_protection_auditor.py`, `scripts/kicad10_schematic_generator.py`, and repo CI (`verify_all_skills_reliability.py`):

| # | Failure Class / Silicon Rule | Affected Board(s) | Mandatory Fix & Datasheet Basis | Automated Gate Name |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **`LAN9252` EtherCAT Slave Missing SII EEPROM & Reset RC** | `PelvicHub-8L` | Add mandatory `24AA16T-I/SN` SII EEPROM (`U_EE`) + `4.7 kΩ` I2C pull-ups (`R_EESDA`, `R_EESCL`) + `R_E2PSIZE` (`4.7 kΩ`) + `RST#` RC filter (`R_ECAT_RST`, `C_ECAT_RST`). Without SII EEPROM, EtherCAT master enumeration fails immediately. | `lan9252_has_sii_eeprom_and_rst` |
| **2** | **Dangling High-Power Charge-Dock Rail (`V58_CHG_DOCK`)** | `PelvicHub-8L` | Terminate every external charge input with a protected pass-through: `F_CHG` (`15 A`) + `D_CHG_TVS` (`SMDJ60A`) + outward `J_CHG_OUT` (`Phoenix MKDS-1,5-2-5.08`, `180°` TOP) + ADC voltage divider (`R_CHG_V1/V2`, `C_CHG_V`). Enforce **zero single-pin signal/power nets**. | `no_single_pad_signal_nets`, `lan9252_has_sii_eeprom_and_rst` |
| **3** | **`DRV8353RS` Missing Phase/Shunt Feedback, `VREF`, & 3-ch CSA** | `JointRing-6L` | Wire `VDRAIN` (`V48_BUS`), `SHA/SHB/SHC` (`PH_A/B/C`), `SLA/SLB/SLC` (`SH_A/B/C`), `VREF` bypass (`C_DRV_VREF`, `1 µF`), and all 3 CSA outputs `SOA/SOB/SOC` through anti-aliasing RC filters (`R_SO_A/B/C`, `C_SO_A/B/C`) into MCU ADC inputs (`STM32G474`). | `drv8353_has_phase_feedback_vref_and_3ch_csa` |
| **4** | **`DRV8316CR` Missing 2-ch FOC CSA, `VREF` Cap, & `FB_BK`** | `GaitLite-4L` | Wire minimum 2-channel FOC current sense (`SOA` + `SOB` via `R_CS_*` + `C_CS_*` into MCU ADC pins; free unused optional UART RTS/CTS pins if needed), `VREF` decoupling (`C_VREF_L/R`), and buck feedback `FB_BK` back to `BK_L/R` output. | `drv8316_has_2ch_foc_csa_vref_and_bkfb` |
| **5** | **CAN-FD 5 Mbps Using Non-FDCAN MCU or Missing HSE Crystal** | `FootGRF-4L`, `Exo-BMS-Charger-4L` | Per `ISO 11898-1`, NEVER pair a CAN-FD transceiver with `STM32G031` (no FDCAN peripheral!). Use `STM32G431`/`G474`/`G0B1`/`H7` **plus** an external `±20–50 ppm` HSE crystal (`Y_MCU` `8 MHz` + load caps `C_MX1/2`); internal HSI `±1%` breaks 5 Mbps data-phase timing. | `canfd_board_has_hse_crystal_and_fdcan_mcu` |
| **6** | **`BQ76942PFBR` Reduced-Cell (`6S`) Top-Cell `VC10–VC9` Rule** | `GaitLite-BMS-6S-4L` | Per TI `SLUSDE9` reduced-cell table, the highest cell of a `6S` pack **must** land on `VC10–VC9` (`VC6_TOP` on pins `1/48`). Unused middle inputs (`VC6..VC9`) **must** tie together to `VC5` — never leave `VC10` unpowered or unused cell taps floating. | `bq76942_6s_top_cell_on_vc10` |
| **7** | **Missing Physical Motor-Driver / HMI Ports & Outward Orientation** | `JointRing-6L`, `PelvicHub-8L`, `GaitLite-4L` | Expose outward `J_PHASE_UVW` (`Phoenix MKDS-1,5-3-5.08`, 24 A), `J_BRAKE` (`JST_XH_S2B-XH-A` + `Q_BRK` `100 V` MOSFET + `D_BRK_FW` `SS310`), and `J_ENC_EXT` (`JST_GH_SM06B` + `USBLC6` ESD + pull-ups) on joint drivers; expose motherboard `F_PANEL`-style `J_HMI_PANEL` (ESD + pull-ups + series R + debounce RC) on mainboards. All horizontal edge connectors face outward (`dot >= 0.5`). | `has_3phase_motor_output_port`, `has_failsafe_brake_driver_and_port`, `has_external_output_encoder_port`, `has_dual_3phase_motor_output_ports`, `has_external_hmi_panel_breakout`, `connectors_face_outward` |
| **8** | **Unprotected MCU Debugger (`SWD`) & Single-Cap `VDDA` Analog Supply** | All 6 MCU Boards | Per ST `AN4938`/`AN5093`, protect every `ARM_SWD_10P` port with **`D_SWD_ESD` (`USBLC6-4SC6`)**, **`33 Ω` series damping (`R_SWDIO`, `R_SWCLK`)**, **`10 kΩ` pull-up (`R_SWD_PU` on `SWDIO`)**, **`10 kΩ` pull-down (`R_SWD_PD` on `SWCLK`, or shared `R_BOOT0` on `STM32G031`)**, `NRST` RC (`10 kΩ + 100 nF`), `BOOT0` pull-down, and **dual-cap `VDDA` decoupling (`1 µF + 100 nF`)** behind a `600 Ω` ferrite bead. | `swd_debugger_protection_and_conditioning`, `vdda_dual_cap_decoupling`, `has_dedicated_swd_and_boot0` |
| **9** | **`STM32H743` (`LQFP-100`) `VBAT`/`VSSA`/`VREF+`/`VDDA`/`VCAP` & `LAN9252` `12.1 kΩ` `R_BIAS`** | `PelvicHub-8L` | Per ST **`DS12110`/`AN4938`**: `C_VCAP1/2` must be **`2.2 µF`** each (`4.4 µF` total, NOT `4.7 µF`!), `Pin 6 (VBAT)=3V3_DIG`, `Pin 10 (VSS)=GND`, `Pin 15 (VDD)=3V3_DIG`, `Pin 19 (VSSA)=GND`, `Pin 20 (VREF+)=VDDA`, `Pin 21 (VDDA)=VDDA`. Per Microchip **`DS00001909`**: `LAN9252` `R_BIAS` must be **`12.1 kΩ ±1%`** (NOT `12.4 kΩ`!). | `stm32h7_vcap_vref_vbat_and_lan9252_rbias_12k1` |
| **10** | **Flat / Misclassified Schematic Zones (Mixed Noise & Power Islands)** | All 7 Boards | Partition every `.kicad_sch` (and physical PCB islands) into **15 clean modular functional zones** (`POWER_PROT`, `REG_CHARGER`, `REGEN_EMI`, `BMS_MONITOR`, `MCU_CORE`, `SWD_FLASH`, `BLE_RF`, `SENSORS`, `THERMAL_MON`, `STORAGE_MEM`, `MOTOR_DRV`, `COMM_PHY`, `HMI_UI`, `CONNECTORS`, `MTG`). Enforce **`0` non-`J_` parts dumped into `CONNECTORS`**. | `schematic_zoning_clean` (CI) |

---

## 3. Exact Verification Commands (Pre-Fab Mandatory Sequence)

Run all five checks after **every** schematic, footprint, or layout revision:

```bash
# 1) Unit tests for all datasheet, SWD debugger, protection, connector & motor-port gates (16/16 OK)
uv run python -m unittest -v \
  skills/gait-robot-pcb-hardware-design/scripts/test_pcb_passive_protection_auditor.py

# 2) Audit any single .kicad_pcb (including outward connector orientation)
uv run python skills/gait-robot-pcb-hardware-design/scripts/pcb_passive_protection_auditor.py \
  --pcb <board.kicad_pcb> --profile <profile>

# 3) Regenerate 1:1 synchronized .kicad_sch from finalized .kicad_pcb
uv run python skills/gait-robot-pcb-hardware-design/scripts/kicad10_schematic_generator.py \
  --pcb <board.kicad_pcb> --out-sch <board.kicad_sch>

# 4) Official KiCad 10 DRC & ERC sign-off (0 errors, 0 unconnected)
kicad-cli pcb drc --severity-all --refill-zones <board.kicad_pcb>
kicad-cli sch erc --severity-error <board.kicad_sch>

# 5) Repo-wide CI certification gate (audits ALL 7 production PCBs, 7/7 PCB↔SCH parity,
#    inter-board power parity, zero stale Rev 4.0 dossier SVGs, Rules 1-15 & 28 skills)
uv run python skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py
```

---

## 4. Per-Board `Rev 4.5` Reference Baseline (All 7 Production Boards, `993 FPs`)

| Board | Profile Key | FPs | Outward Ports | Special Mandatory Silicon & SWD Checks |
| :--- | :--- | :-: | :-: | :--- |
| `gait_exo_pelvic_hub_8l` | `pelvic_hub_8l` | `220` | `12/12` | `DS12110` `U_H7` `VBAT/VSSA/VREF+/VDDA` + `2× 2.2 µF VCAP`, `DS00001909` `LAN9252` `12.1 kΩ R_BIAS` + `24AA16T` SII, SWD ESD/33R/PU/PD, `J_CHG_OUT`/`F_CHG`, `J_HMI_PANEL`, `TMP1075`/`TMP117`, `Q_BRK` chopper |
| `gait_exo_joint_ring_6l` | `joint_ring_6l` | `138` | `7/7` | `DRV8353RS` `VDRAIN/SHx/SLx/VREF/3-ch CSA`, `J_PHASE_UVW`, `J_BRAKE`, `J_ENC_EXT`, SWD ESD/33R/PU/PD, dual-cap `VDDA` |
| `gait_exo_foot_grf_4l` | `foot_grf_4l` | `99` | `6/6` | `STM32G431` + `Y_MCU 8 MHz` HSE, local `48 V→5.48 V` buck, `REF5025` + RC load-cell filters, SWD ESD/33R/PU/PD, dual-cap `VDDA` |
| `gait_exo_bms_charger_4l` | `exo_bms_charger_4l` | `150` | `4/4` | `STM32G431` (NOT `G031`!) + `Y_MCU`, `BQ25756`, `BQ76952` `15S`, `BQ34Z100-R2`, `20 Ω` pre-charge, SWD ESD/33R/PU/PD, dual-cap `VDDA` |
| `gait_exo_crutch_ui_2l` | `crutch_ui_2l` | `59` | `1/1` | `STM32G031G8U6` RS-485 (`5 V_IN` dual-mode), ESD/debounce RC, SWD ESD/33R/PU (+ shared `R_BOOT0`), dual-cap `VDDA` |
| `gaitlite_4l_mainboard` | `gaitlite_4l` | `272` | `12/12` | Dual `DRV8316CR` 2-ch CSA/`VREF`/`FB_BK`, `J_MOT_L/R`, `J_HMI_PANEL`, `STUSB4500`, `BQ25756`, `Q_BRK`, SWD ESD/33R/PU/PD |
| `gaitlite_bms_6s_4l` | `gaitlite_bms_6s` | `55` | `5/5` | `BQ76942PFBR` `6S` `VC10–VC9` (`VC6_TOP`), `BQ34Z100-R2`, back-to-back N-FETs + fuse |
