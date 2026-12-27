# 04 — RF Certification Hardware Circuit & Open-Source EM Simulation Toolchain

Covers the `v1.43.0` RF-certification circuit additions in [`wireless_ble_circuit_and_app_designer.py`](../scripts/wireless_ble_circuit_and_app_designer.py) and the open-source EM solver exporter [`rf_opensource_em_sim_exporter.py`](../scripts/rf_opensource_em_sim_exporter.py).

## 1. Certification-Ready RF Front-End (`B7_RF_CERT_TEST`)
Every exported KiCad schematic & BOM now includes:
- **`FL_RF` Harmonic Low-Pass Filter:** `Johanson 2450LP14A100` (`2.4 GHz` BLE) or `TDK DEA165950LT-5040A1` (`2.4/5 GHz` dual-band Wi-Fi 6) to attenuate 2nd/3rd harmonics.
- **`J_SWF` + `R_RF_JMP` Conducted Test Port:** Murata `MM8130-2600` switch/probe port + `0 Ω` jumper for conducted power/spurious testing in KC/FCC/CE RED labs.
- **`J_DTM` 4-Pin RF Test UART:** Exposes Bluetooth DTM / Espressif RF Test Mode pins.
- **`SH_RF` EMI Shield Can & `±10 ppm` Crystal:** Keeps carrier frequency drift within KC/FCC/RED limits across operating temperature.
- **`RP-SMA` Enforcement (`FCC 15.203`):** External antennas default to `rp_sma` (standard `sma_standard` triggers a modular-approval failure).

## 2. Open-Source EM Simulation Workflow (`rf_opensource_em_sim_exporter.py`)
```bash
python3 scripts/rf_opensource_em_sim_exporter.py \
  --band-ghz 2.45 --enclosure aluminum --body-sep-mm 12 --tx-dbm 8 --out-dir ./em_sim_out
```
Exports 6 ready-to-run files (analytical pre-check strictly separated from full-wave FDTD/FEM):
1. `rf_em_sim_manifest.json` — 7-tool catalog, analytical seed, tissue phantom constants & CLI commands
2. `openems_pcb_antenna_and_sar.py` — `openEMS` / `CSXCAD` 3D FDTD PCB monopole + body-phantom SAR slab
3. `gerber2ems_stackup.json` — Antmicro `gerber2ems` KiCad Gerber/Drill → openEMS bridge
4. `palace_rf_enclosure_fem.json` — AWS `Palace` 3D FEM cavity / shield-can config
5. `ngspice_rf_pi_match_and_lpf.cir` — Ngspice AC sweep (`100 MHz – 10 GHz`) for `π`-match + harmonic LPF
6. `skrf_postprocess_vna_and_s11.py` — `scikit-rf` Touchstone `.s1p`/`.s2p` VSWR & `-10 dB` bandwidth analyzer
