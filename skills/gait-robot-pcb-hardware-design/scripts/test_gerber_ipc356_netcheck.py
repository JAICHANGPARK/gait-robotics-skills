#!/usr/bin/env python3
"""Synthetic Fault-Injection Unit Tests for gerber_ipc356_netcheck.py."""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import tempfile
import unittest

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import gerber_ipc356_netcheck as gn  # noqa: E402

HAS_RASTER = all(importlib.util.find_spec(m) is not None for m in ("numpy", "scipy", "PIL"))


def _write_synthetic_board(root: pathlib.Path, bridge: bool = False, break_trace: bool = False, omit_drill: bool = False, bad_silk: bool = False) -> pathlib.Path:
    root.mkdir(parents=True, exist_ok=True)
    # 20 x 10 mm outline
    outline = (
        "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n%ADD10C,0.100*%\nD10*\n"
        "X0Y0D02*\nX20000000Y0D01*\nX20000000Y10000000D01*\nX0Y10000000D01*\nX0Y0D01*\nM02*\n"
    )
    # Net A: (2,5) THT -> F.Cu trace to (10,5) via -> B.Cu trace to (18,5) SMD
    # Net B: (2,2) SMD -> F.Cu trace to (10,2) SMD
    f_cu_parts = [
        "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n",
        "%ADD10C,1.600*%\n%ADD11C,0.400*%\n%ADD12R,1.200X1.200*%\n",
        "D10*\nX2000000Y5000000D03*\nX10000000Y5000000D03*\n",
        "D12*\nX2000000Y2000000D03*\nX10000000Y2000000D03*\n",
        "D11*\n",
    ]
    if not break_trace:
        f_cu_parts.append("X2000000Y5000000D02*\nX10000000Y5000000D01*\n")
    f_cu_parts.append("X2000000Y2000000D02*\nX10000000Y2000000D01*\n")
    if bridge:
        f_cu_parts.append("X10000000Y5000000D02*\nX10000000Y2000000D01*\n")
    f_cu_parts.append("M02*\n")

    b_cu = (
        "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n"
        "%ADD10C,1.600*%\n%ADD11C,0.400*%\n%ADD12R,1.200X1.200*%\n"
        "D10*\nX2000000Y5000000D03*\nX10000000Y5000000D03*\n"
        "D12*\nX18000000Y5000000D03*\n"
        "D11*\nX10000000Y5000000D02*\nX18000000Y5000000D01*\nM02*\n"
    )
    f_mask = "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n%ADD10C,1.700*%\nD10*\nX2000000Y5000000D03*\nM02*\n"
    b_mask = f_mask
    f_silk = (
        "%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n%ADD10C,0.300*%\nD10*\n"
        + ("X25000000Y5000000D02*\nX28000000Y5000000D01*\n" if bad_silk else "X5000000Y8000000D02*\nX8000000Y8000000D01*\n")
        + "M02*\n"
    )
    drl_lines = ["M48", "FMAT,2", "METRIC", "T1C0.400", "%", "T1", "X2.000Y5.000"]
    if not omit_drill:
        drl_lines.append("X10.000Y5.000")
    drl_lines.append("M30")

    (root / "brd-Edge_Cuts.gm1").write_text(outline, encoding="utf-8")
    (root / "brd-F_Cu.gtl").write_text("".join(f_cu_parts), encoding="utf-8")
    (root / "brd-B_Cu.gbl").write_text(b_cu, encoding="utf-8")
    (root / "brd-F_Mask.gts").write_text(f_mask, encoding="utf-8")
    (root / "brd-B_Mask.gbs").write_text(b_mask, encoding="utf-8")
    (root / "brd-F_Silkscreen.gto").write_text(f_silk, encoding="utf-8")
    (root / "brd.drl").write_text("\n".join(drl_lines) + "\n", encoding="utf-8")

    def _rec(code: str, net: str, ref: str, pin: str, access: str, xmm: float, ymm: float) -> str:
        xi = int(round(xmm * 1000))
        yi = int(round(ymm * 1000))
        return f"{code}{net:<14s}   {ref:<6s}-{pin:<4s}   {access}X{xi:+07d}Y{yi:+07d}X0400Y0000R000 S2"

    ipc = "\n".join([
        "P  UNITS CUST 1",
        _rec("317", "NET_A", "J1", "1", "A00", 2.0, 5.0),
        _rec("317", "NET_A", "VIA", "1", "A00", 10.0, 5.0),
        _rec("327", "NET_A", "U1", "1", "A02", 18.0, 5.0),
        _rec("327", "NET_B", "R1", "1", "A01", 2.0, 2.0),
        _rec("327", "NET_B", "R2", "1", "A01", 10.0, 2.0),
    ]) + "\n"
    ipc_path = root.parent / f"{root.name}.d356"
    ipc_path.write_text(ipc, encoding="utf-8")
    return ipc_path


class TestGerberIpc356Netcheck(unittest.TestCase):
    def test_classify_layers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td) / "ok"
            _write_synthetic_board(d)
            roles = gn.classify_release(gn.read_release(d))
            self.assertTrue(roles["complete"])
            self.assertEqual(len(roles["copper"]), 2)
            self.assertEqual(len(roles["drill"]), 1)

    @unittest.skipUnless(HAS_RASTER, "numpy/scipy/PIL not installed in this interpreter")
    def test_good_board_passes_netcheck(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td) / "good"
            ipc = _write_synthetic_board(d)
            res = gn.run_netcheck(d, ipc, px_per_mm=30.0)
            self.assertTrue(res["ok"], f"Expected clean board, got: {res}")
            self.assertEqual(res["shorts_count"], 0)
            self.assertEqual(res["opens_count"], 0)
            self.assertEqual(res["undrilled_count"], 0)
            ren = gn.run_render_audit(d, px_per_mm=20.0)
            self.assertEqual(ren["sides"]["top"]["silk_outside_outline_mm2"], 0.0)

    @unittest.skipUnless(HAS_RASTER, "numpy/scipy/PIL not installed in this interpreter")
    def test_bad_board_catches_short_open_nodrill_and_silk(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            dg = pathlib.Path(td) / "good"
            db = pathlib.Path(td) / "bad"
            _write_synthetic_board(dg)
            ipc_bad = _write_synthetic_board(db, bridge=True, break_trace=True, omit_drill=True, bad_silk=True)
            res = gn.run_netcheck(db, ipc_bad, px_per_mm=30.0)
            self.assertFalse(res["ok"])
            self.assertGreaterEqual(res["shorts_count"], 1)
            self.assertGreaterEqual(res["opens_count"], 1)
            self.assertGreaterEqual(res["undrilled_count"], 1)
            ren = gn.run_render_audit(db, px_per_mm=20.0)
            self.assertGreater(ren["sides"]["top"]["silk_outside_outline_mm2"], 0.5)
            dif = gn.run_diff(dg, db, px_per_mm=20.0)
            self.assertFalse(dif["identical"])
            self.assertGreater(dif["layers"]["cu_1"]["changed_mm2"], 0.5)
            self.assertEqual(dif["layers"]["cu_99"]["changed_mm2"], 0.0)


if __name__ == "__main__":
    unittest.main()
