#!/usr/bin/env python3
"""Open-Source RF / Electromagnetic (EM) Simulation Suite Exporter.

Pure Python 3 standard library only — zero external dependencies.

Bridges gait-robot BLE/Wi-Fi PCB hardware directly to real open-source RF/EM solvers
(NO fabricated full-wave FDTD/FEM numbers — exports executable solver decks):
  1. openEMS + CSXCAD  (3D FDTD PCB antenna S11, NF2FF pattern & body-phantom SAR voxel box)
  2. gerber2ems        (Antmicro KiCad Gerber/Drill -> openEMS automated FDTD bridge)
  3. AWS Palace        (Parallel 3D FEM cavity / RF shield-can / enclosure coupling)
  4. scikit-rf (skrf)  (Python Touchstone .s1p/.s2p post-processing, Smith chart & VNA overlay)
  5. Ngspice RF        (AC sweep of 3-element pi-match + 5th-order Chebyshev harmonic LPF)
  6. Elmer FEM         (Multiphysics eddy-current / enclosure loss / RF thermal heating)
  7. ParaView/Fairbeam (3D E/H-field & surface-current visualization + openEMS GUI)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List

C_LIGHT = 2.99792458e8

OPENSOURCE_RF_EM_TOOLS: List[Dict[str, str]] = [
    {
        "id": "openems",
        "name": "openEMS + CSXCAD",
        "method": "3D FDTD (full-wave)",
        "repo": "https://github.com/thliebig/openEMS-Project",
        "use_case": "PCB monopole/MIFA S11, NF2FF 3D radiation pattern, body-phantom SAR voxel slab",
    },
    {
        "id": "gerber2ems",
        "name": "gerber2ems (Antmicro)",
        "method": "KiCad Gerber/Drill -> openEMS bridge",
        "repo": "https://github.com/antmicro/gerber2ems",
        "use_case": "Automated 3D EM mesh generation directly from KiCad Gerber + Excellon exports",
    },
    {
        "id": "palace",
        "name": "AWS Palace",
        "method": "3D FEM (parallel full-wave)",
        "repo": "https://github.com/awslabs/palace",
        "use_case": "RF shield-can cavity resonance, metallic enclosure coupling & driven S-parameters",
    },
    {
        "id": "scikit_rf",
        "name": "scikit-rf (skrf)",
        "method": "RF network / Touchstone analysis",
        "repo": "https://github.com/scikit-rf/scikit-rf",
        "use_case": "Post-process .s1p/.s2p, -10 dB BW, VSWR, Smith charts & real VNA overlays",
    },
    {
        "id": "ngspice_rf",
        "name": "Ngspice (RF Circuit)",
        "method": "SPICE AC / Harmonic LPF",
        "repo": "https://ngspice.sourceforge.io/",
        "use_case": "Pi-match tuning, 2nd/3rd harmonic LPF attenuation & TX burst PDN impedance",
    },
    {
        "id": "elmer_fem",
        "name": "Elmer FEM",
        "method": "Multiphysics FEM",
        "repo": "https://github.com/ElmerCSC/elmerfem",
        "use_case": "Eddy currents, inductive motor-to-RF coupling & thermal steady-state/transient",
    },
    {
        "id": "paraview_fairbeam",
        "name": "ParaView + Fairbeam",
        "method": "3D Field Viz / openEMS GUI",
        "repo": "https://www.paraview.org/",
        "use_case": "Visualize E/H fields, surface currents & interactive antenna geometry tuning",
    },
]

# Dielectric properties of human muscle/skin equivalent phantom (IT'IS / FCC OET)
TISSUE_PHANTOM: Dict[str, Dict[str, float]] = {
    "2.45": {"er": 52.7, "sigma_s_m": 1.74, "rho_kg_m3": 1040.0},
    "5.5": {"er": 48.9, "sigma_s_m": 4.61, "rho_kg_m3": 1040.0},
}


def _microstrip_50ohm_w_mm(er: float, h_mm: float, z0: float = 50.0) -> float:
    a = (z0 / 60.0) * math.sqrt((er + 1.0) / 2.0) + ((er - 1.0) / (er + 1.0)) * (0.23 + 0.11 / er)
    wh = (8.0 * math.exp(a)) / (math.exp(2.0 * a) - 2.0)
    if wh <= 2.0:
        return wh * h_mm
    b = (377.0 * math.pi) / (2.0 * z0 * math.sqrt(er))
    wh = (2.0 / math.pi) * (b - 1.0 - math.log(2.0 * b - 1.0) + ((er - 1.0) / (2.0 * er)) * (math.log(b - 1.0) + 0.39 - 0.61 / er))
    return wh * h_mm


def compute_analytical_rf_seed(
    band_ghz: float = 2.45,
    er_fr4: float = 4.2,
    h_mm: float = 0.21,
) -> Dict[str, Any]:
    """Analytical RF pre-check & starter geometry seed (NOT a full-wave FDTD/FEM solve)."""
    f_hz = band_ghz * 1e9
    lambda0_mm = (C_LIGHT / f_hz) * 1e3
    w50_mm = _microstrip_50ohm_w_mm(er_fr4, h_mm, 50.0)
    er_eff = (er_fr4 + 1.0) / 2.0 + ((er_fr4 - 1.0) / 2.0) * (1.0 / math.sqrt(1.0 + 12.0 * (h_mm / w50_mm)))
    lambda_g_mm = lambda0_mm / math.sqrt(er_eff)
    quarter_wave_mm = 0.25 * lambda_g_mm
    via_fence_mm = lambda_g_mm / 20.0

    # Nominal 50-ohm 5th-order Chebyshev / Butterworth LPF seed (~10% above band)
    fc_hz = f_hz * 1.12
    w_c = 2.0 * math.pi * fc_hz
    c_shunt_pf = (1.0 / (50.0 * w_c)) * 1e12 * 1.0
    l_series_nh = (50.0 / w_c) * 1e9 * 1.618

    tissue_key = "5.5" if band_ghz >= 4.0 else "2.45"
    return {
        "analysis_mode": "analytical_precheck_not_fullwave",
        "band_ghz": band_ghz,
        "harmonic_2nd_ghz": round(band_ghz * 2.0, 2),
        "harmonic_3rd_ghz": round(band_ghz * 3.0, 2),
        "lambda0_mm": round(lambda0_mm, 2),
        "lambda_g_fr4_mm": round(lambda_g_mm, 2),
        "er_eff_fr4": round(er_eff, 3),
        "quarter_wave_pcb_monopole_mm": round(quarter_wave_mm, 2),
        "microstrip_50ohm_w_mm": round(w50_mm, 3),
        "via_fence_lambda20_mm": round(via_fence_mm, 2),
        "lpf_cutoff_ghz": round(fc_hz / 1e9, 2),
        "lpf_c_shunt_pf_seed": round(c_shunt_pf, 3),
        "lpf_l_series_nh_seed": round(l_series_nh, 3),
        "tissue_phantom": TISSUE_PHANTOM[tissue_key],
    }


def _openems_script(seed: Dict[str, Any], enclosure: str, body_separation_mm: float, tx_power_dbm: float) -> str:
    f_ghz = seed["band_ghz"]
    f0 = f_ghz * 1e9
    fc = 0.5 * f0
    t = seed["tissue_phantom"]
    enc_block = (
        '    enclosure = CSX.AddMetal("enclosure_shield")\n'
        '    enclosure.AddBox([-22, -25, -4], [22, 25, 10], priority=15)\n'
        if enclosure in ("aluminum", "cfrp")
        else '    # PC/ABS low-loss radome (er ~ 2.9)\n'
        '    radome = CSX.AddMaterial("pc_abs_radome", epsilon=2.9, kappa=0.002)\n'
        '    radome.AddBox([-22, -25, 4], [22, 25, 6], priority=5)\n'
    )
    return f'''#!/usr/bin/env python3
"""Auto-generated openEMS / CSXCAD 3D FDTD script for gait-robot RF antenna & SAR pre-check.
Band: {f_ghz:.2f} GHz | Enclosure: {enclosure} | Body separation: {body_separation_mm:.1f} mm
Requires: python3-openems / CSXCAD installed locally (run on host with openEMS).
"""

import os
import math
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, EPS0


def run_simulation(sim_path: str = "./openems_out") -> None:
    os.makedirs(sim_path, exist_ok=True)
    f0 = {f0:.3e}
    fc = {fc:.3e}
    tx_power_w = (10.0 ** ({tx_power_dbm:.2f} / 10.0)) * 1e-3

    FDTD = openEMS(NrTS=30000, EndCriteria=1e-4)
    FDTD.SetGaussExcite(f0, fc)
    FDTD.SetBoundaryCond(["PML_8"] * 6)

    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1e-3)

    # FR-4 substrate (h = 0.21 mm RF top dielectric coupon)
    fr4 = CSX.AddMaterial("FR4", epsilon=4.2, kappa=0.02 * 2 * math.pi * f0 * EPS0 * 4.2)
    fr4.AddBox([-18, -20, -1.6], [18, 20, 0.0], priority=1)

    # Solid reference ground plane (leave antenna keepout area x > 6 mm clear)
    gnd = CSX.AddMetal("GND")
    gnd.AddBox([-18, -20, -0.21], [6, 20, -0.21], priority=10)

    # Quarter-wave PCB monopole radiator seed
    ant_len_mm = {seed["quarter_wave_pcb_monopole_mm"]:.2f}
    feed_w_mm = {seed["microstrip_50ohm_w_mm"]:.3f}
    ant = CSX.AddMetal("PCB_MONOPOLE")
    ant.AddBox([0.0, -0.5 * feed_w_mm, 0.0], [6.0 + ant_len_mm, 0.5 * feed_w_mm, 0.0], priority=10)

    # Human muscle/skin equivalent phantom slab (body-worn SAR proximity)
    z_phantom = -{body_separation_mm:.2f} - 1.6
    phantom = CSX.AddMaterial("body_phantom", epsilon={t["er"]}, kappa={t["sigma_s_m"]})
    phantom.AddBox([-35, -35, z_phantom - 20.0], [35, 35, z_phantom], priority=2)

{enc_block}
    # 50-ohm lumped feed port
    port = FDTD.AddLumpedPort(1, 50.0, [0.0, -0.5 * feed_w_mm, -0.21], [0.0, 0.5 * feed_w_mm, 0.0], "z", 1.0, priority=20)
    nf2ff = FDTD.CreateNF2FFBox()

    mesh.AddLine("x", np.linspace(-45, 45, 41))
    mesh.AddLine("y", np.linspace(-45, 45, 41))
    mesh.AddLine("z", np.linspace(z_phantom - 30.0, 35.0, 41))
    mesh.SmoothMeshLines("all", max_res=(C0 / (f0 + fc)) * 1e3 / 15.0, ratio=1.4)

    FDTD.Run(sim_path, cleanup=True)

    freq = np.linspace(max(0.5e9, f0 - fc), f0 + fc, 401)
    port.CalcPort(sim_path, freq)
    s11 = port.uf_ref / port.uf_inc
    s11_db = 20.0 * np.log10(np.maximum(np.abs(s11), 1e-12))
    idx_min = int(np.argmin(s11_db))
    print(f"Min S11 = {{s11_db[idx_min]:.2f}} dB @ {{freq[idx_min]/1e9:.3f}} GHz (tx={{tx_power_w*1e3:.2f}} mW)")

    # Write Touchstone .s1p for scikit-rf post-processing
    s1p_path = os.path.join(sim_path, "antenna_s11.s1p")
    with open(s1p_path, "w", encoding="utf-8") as fh:
        fh.write("# GHz S RI R 50\\n")
        for fq, sv in zip(freq, s11):
            fh.write(f"{{fq/1e9:.6f}} {{sv.real:.6e}} {{sv.imag:.6e}}\\n")
    print(f"Wrote {{s1p_path}}")
    _ = nf2ff


if __name__ == "__main__":
    run_simulation()
'''


def _gerber2ems_stackup(seed: Dict[str, Any], board_name: str, h_mm: float, er_fr4: float) -> Dict[str, Any]:
    return {
        "board_name": board_name,
        "format_version": "gerber2ems-1.0",
        "frequency": {
            "start_hz": max(500e6, (seed["band_ghz"] - 1.0) * 1e9),
            "stop_hz": min(12e9, (seed["band_ghz"] * 3.0 + 0.5) * 1e9),
            "center_hz": seed["band_ghz"] * 1e9,
        },
        "layers": [
            {"name": "F.Cu", "type": "conductor", "thickness_um": 35.0, "gerber": f"{board_name}-F_Cu.gbr"},
            {"name": "dielectric_rf", "type": "substrate", "thickness_um": round(h_mm * 1000.0, 1), "epsilon_r": er_fr4, "loss_tangent": 0.02},
            {"name": "In1.Cu", "type": "conductor", "thickness_um": 35.0, "gerber": f"{board_name}-In1_Cu.gbr"},
            {"name": "core", "type": "substrate", "thickness_um": 1100.0, "epsilon_r": er_fr4, "loss_tangent": 0.02},
            {"name": "B.Cu", "type": "conductor", "thickness_um": 35.0, "gerber": f"{board_name}-B_Cu.gbr"},
        ],
        "ports": [
            {
                "id": 1,
                "name": "RF_FEED_50OHM",
                "impedance_ohm": 50.0,
                "width_mm": seed["microstrip_50ohm_w_mm"],
                "layer": "F.Cu",
                "reference_layer": "In1.Cu",
            }
        ],
        "via_fence_target_pitch_mm": seed["via_fence_lambda20_mm"],
    }


def _palace_config(seed: Dict[str, Any], board_name: str, enclosure: str) -> Dict[str, Any]:
    return {
        "Problem": {"Type": "Driven", "Verbose": 2, "Output": f"palace_out_{board_name}"},
        "Model": {
            "Mesh": f"{board_name}_rf_enclosure.msh",
            "L0": 1e-3,
            "Refinement": {"UniformLevels": 0},
        },
        "Domains": {
            "Materials": [
                {"Attributes": [1], "Permittivity": 1.0, "Permeability": 1.0},
                {"Attributes": [2], "Permittivity": 4.2, "LossTan": 0.02},
                {"Attributes": [3], "Permittivity": seed["tissue_phantom"]["er"], "Conductivity": seed["tissue_phantom"]["sigma_s_m"]},
            ]
        },
        "Boundaries": {
            "PEC": {"Attributes": [10]} if enclosure in ("aluminum", "cfrp") else {"Attributes": []},
            "Absorbing": {"Attributes": [20], "Order": 2},
            "LumpedPort": [{"Index": 1, "R": 50.0, "Excitation": True, "Elements": [{"Attributes": [30], "Direction": "+Z"}]}],
        },
        "Solver": {
            "Order": 2,
            "Driven": {
                "MinFreq": max(0.5, seed["band_ghz"] - 0.8),
                "MaxFreq": seed["band_ghz"] * 3.0 + 0.5,
                "FreqStep": 0.05,
                "SaveStep": 5,
            },
        },
    }


def _ngspice_rf_cir(seed: Dict[str, Any]) -> str:
    c_pf = seed["lpf_c_shunt_pf_seed"]
    l_nh = seed["lpf_l_series_nh_seed"]
    f2 = seed["harmonic_2nd_ghz"] * 1e9
    f3 = seed["harmonic_3rd_ghz"] * 1e9
    return f"""* Auto-generated Ngspice RF Pi-Match + 5th-Order Harmonic LPF Deck
* Target Band: {seed["band_ghz"]:.2f} GHz | 2nd harm: {seed["harmonic_2nd_ghz"]:.2f} GHz | 3rd harm: {seed["harmonic_3rd_ghz"]:.2f} GHz
* Note: Ideal lumped-element starter; replace with vendor Touchstone/Murata ESR models for final sign-off.

V_RF in_src 0 AC 2.0
R_SRC in_src n0 50

* 3-element Pi-match placeholder (tune against openEMS S11 / VNA)
C_PI1 n0 0 0.5p
L_PI1 n0 n1 0.8n
C_PI2 n1 0 0.5p

* 5th-order Chebyshev/Butterworth Low-Pass Filter (fc ~ {seed["lpf_cutoff_ghz"]:.2f} GHz)
C_LPF1 n1 0 {c_pf:.3f}p
L_LPF1 n1 n2 {l_nh:.3f}n
C_LPF2 n2 0 {c_pf * 2.0:.3f}p
L_LPF2 n2 out_rf {l_nh:.3f}n
C_LPF3 out_rf 0 {c_pf:.3f}p

* 50-ohm antenna load
R_LOAD out_rf 0 50

.ac dec 200 100MEG 10G
.control
  run
  meas ac s21_fund find vdb(out_rf) at={seed["band_ghz"] * 1e9:.3e}
  meas ac s21_h2 find vdb(out_rf) at={f2:.3e}
  meas ac s21_h3 find vdb(out_rf) at={f3:.3e}
  print s21_fund s21_h2 s21_h3
.endc
.end
"""


def _skrf_script(seed: Dict[str, Any]) -> str:
    return f'''#!/usr/bin/env python3
"""Auto-generated scikit-rf Touchstone (.s1p/.s2p) post-processing & VNA comparison script.
Target Band: {seed["band_ghz"]:.2f} GHz
Requires: scikit-rf (pip install scikit-rf)
"""

import argparse
from pathlib import Path
import numpy as np
import skrf as rf


def analyze_s1p(s1p_path: Path, f_center_ghz: float = {seed["band_ghz"]:.2f}) -> dict:
    ntw = rf.Network(str(s1p_path))
    freq_ghz = ntw.f / 1e9
    s11_mag = np.abs(ntw.s[:, 0, 0])
    s11_db = 20.0 * np.log10(np.maximum(s11_mag, 1e-12))
    vswr = (1.0 + s11_mag) / np.maximum(1.0 - s11_mag, 1e-6)

    idx_min = int(np.argmin(s11_db))
    bw_mask = s11_db <= -10.0
    bw_ghz = float(freq_ghz[bw_mask][-1] - freq_ghz[bw_mask][0]) if np.any(bw_mask) else 0.0
    idx_c = int(np.argmin(np.abs(freq_ghz - f_center_ghz)))
    return {{
        "file": str(s1p_path),
        "f_res_ghz": round(float(freq_ghz[idx_min]), 4),
        "min_s11_db": round(float(s11_db[idx_min]), 2),
        "s11_at_target_db": round(float(s11_db[idx_c]), 2),
        "vswr_at_target": round(float(vswr[idx_c]), 2),
        "bw_10db_mhz": round(bw_ghz * 1000.0, 1),
    }}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("s1p", type=Path, help="Touchstone .s1p file from openEMS or VNA")
    args = ap.parse_args()
    print(analyze_s1p(args.s1p))


if __name__ == "__main__":
    main()
'''


def export_opensource_rf_sim_suite(
    out_dir: str | Path,
    band_ghz: float = 2.45,
    board_name: str = "gait_exo_rf_front_end",
    enclosure: str = "pc_abs",
    body_separation_mm: float = 15.0,
    tx_power_dbm: float = 8.0,
    er_fr4: float = 4.2,
    h_mm: float = 0.21,
) -> Dict[str, Any]:
    """Export 6 executable open-source RF/EM simulation files to out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    seed = compute_analytical_rf_seed(band_ghz=band_ghz, er_fr4=er_fr4, h_mm=h_mm)

    manifest = {
        "board_name": board_name,
        "enclosure": enclosure,
        "body_separation_mm": body_separation_mm,
        "tx_power_dbm": tx_power_dbm,
        "analytical_seed": seed,
        "open_source_tools": OPENSOURCE_RF_EM_TOOLS,
        "commercial_sar_reference_note": (
            "For accredited anatomical 1g/10g SAR certification (IEC/IEEE 62209-1528), "
            "commercial tools such as Sim4Life or accredited test labs are required."
        ),
        "workflow_commands": [
            "1. uv run python openems_pcb_antenna_and_sar.py  # FDTD full-wave S11 + phantom",
            "2. gerber2ems -c gerber2ems_stackup.json   # Direct KiCad Gerber -> openEMS",
            "3. palace palace_rf_enclosure_fem.json     # 3D FEM enclosure/shield cavity",
            "4. ngspice -b ngspice_rf_pi_match_and_lpf.cir  # Harmonic LPF attenuation",
            "5. uv run python skrf_postprocess_vna_and_s11.py openems_out/antenna_s11.s1p",
        ],
    }

    files = {
        out / "rf_em_sim_manifest.json": json.dumps(manifest, indent=2),
        out / "openems_pcb_antenna_and_sar.py": _openems_script(seed, enclosure, body_separation_mm, tx_power_dbm),
        out / "gerber2ems_stackup.json": json.dumps(_gerber2ems_stackup(seed, board_name, h_mm, er_fr4), indent=2),
        out / "palace_rf_enclosure_fem.json": json.dumps(_palace_config(seed, board_name, enclosure), indent=2),
        out / "ngspice_rf_pi_match_and_lpf.cir": _ngspice_rf_cir(seed),
        out / "skrf_postprocess_vna_and_s11.py": _skrf_script(seed),
    }
    for path, content in files.items():
        path.write_text(content, encoding="utf-8")

    return {
        "out_dir": str(out),
        "files_exported": len(files),
        "file_list": sorted(p.name for p in files),
        "analytical_seed": seed,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Open-source RF/EM simulation deck exporter (openEMS/gerber2ems/Palace/scikit-rf/Ngspice)")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--band-ghz", type=float, choices=[2.45, 5.5], default=2.45)
    ap.add_argument("--board-name", type=str, default="gait_exo_rf_front_end")
    ap.add_argument("--enclosure", choices=["pc_abs", "aluminum", "cfrp"], default="pc_abs")
    ap.add_argument("--body-sep-mm", type=float, default=15.0)
    ap.add_argument("--tx-dbm", type=float, default=8.0)
    ap.add_argument("--out-dir", type=str, default=None)
    args = ap.parse_args()

    if args.out_dir:
        res = export_opensource_rf_sim_suite(
            args.out_dir,
            band_ghz=args.band_ghz,
            board_name=args.board_name,
            enclosure=args.enclosure,
            body_separation_mm=args.body_sep_mm,
            tx_power_dbm=args.tx_dbm,
        )
        print(json.dumps(res, indent=2))
    elif args.demo:
        print(json.dumps({
            "tools_count": len(OPENSOURCE_RF_EM_TOOLS),
            "tools": [t["name"] for t in OPENSOURCE_RF_EM_TOOLS],
            "seed_2g45": compute_analytical_rf_seed(2.45),
            "seed_5g5": compute_analytical_rf_seed(5.5),
        }, indent=2))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
